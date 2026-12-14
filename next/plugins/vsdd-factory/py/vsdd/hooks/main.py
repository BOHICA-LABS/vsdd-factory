"""The runner's main: read one call, build the context, run the rules selected
for its event and tool under the deadline, and turn their outcomes into the
exit code, stdout and stderr Claude Code sees (plan 3.1; HD3, HD5, HD6, HD11).

Two ways in: :func:`main` reads the payload from stdin (``hook.py``'s call),
and :func:`run` takes the payload text and environment, which is what the
tests drive. Both return the exit code: 0, or 10 when a rule blocked.
"""

from __future__ import annotations

import json
import os
import signal
import sys
import time
from pathlib import Path

from .. import events as _events
from . import caller, emit, fingerprint, registry
from .model import (
    Advise,
    Block,
    Context,
    Ctx,
    Rewrite,
    RuleConfig,
    RuleEntry,
    EVENT_CONFIG_CHANGED,
    EVENT_CONFIG_INVALID,
    EVENT_POLICY_INVALID,
    EVENT_RULE_BLOCK,
    EVENT_RULE_ERROR,
    EVENT_RULE_TIMEOUT,
    EVENT_RULE_WOULD_BLOCK,
    EVENT_RUNNER_CALL,
    EVENT_RUNNER_LATE,
    EVENT_RUNNER_SLOW,
)

__all__ = ["main", "run", "events_dir_of", "applies", "rule_config", "LOCKED_STRENGTH",
           "quarantine_fix"]

#: The fixed fallback briefing of brief mode (HD3): a crash, the deadline or
#: unreadable input never silences the session start.
FALLBACK_TEXT = "vsdd-factory: the session briefing could not run; the gates still run."
FALLBACK_SYSTEM = "vsdd-factory: the session briefing failed"

#: The strength the runner forces on a row a configuration cannot relax —
#: locked, or declared with ``tunable=False`` (D2). Its own name, beside the
#: configuration default (:data:`model.DEFAULT_STRENGTH`): the two hold the
#: same value today, but a rule the runner forces is not a rule defaulting.
LOCKED_STRENGTH = "block"

_QUARANTINE_ENV = "VSDD_FACTORY_HOOKS_QUARANTINE"
_DEBUG_ENV = "VSDD_FACTORY_HOOKS_DEBUG"
_CAPTURE_ENV = "VSDD_FACTORY_HOOKS_CAPTURE"

_SLOW_MS = 300

#: The launch stamp (ORCH-161): the launcher exports its start in epoch
#: milliseconds under this name, over whatever value the environment held, and
#: the runner reads it here before the alarm, the selection and every rule.
_STARTED_MS_ENV = "VSDD_FACTORY_HOOK_STARTED_MS"
#: More than this much lateness writes the one ``runner.late`` event, and
#: makes a deadline's cause load (ORCH-168); exactly this much writes nothing.
_LATE_MS = 2000
#: A ``runner.slow`` of another call stamped within this span of the clock
#: makes a deadline's cause load (ORCH-168).
_LOAD_WINDOW_MS = 60_000
#: The read behind that check is bounded: the newest daily file's last 64 KiB,
#: inside a try that answers not-load on any fault — the deadline has already
#: passed and the platform's limit runs beside the read.
_LOAD_LOG_BYTES = 65_536

#: The busy-machine remedy of a deadline whose cause is load (ORCH-168): the
#: quarantine is named only when the machine was not the cause. The script
#: file's sentence stands behind it (ORCH-2777): a long command that is
#: refused here again is to be put into a script file.
_LOAD_FIX = (
    "The machine is busy and the checks did not finish in time; call again. "
    "If the command is very long or nests command strings deeply and is "
    "refused again, put the commands into a script file and run that file."
)

#: The deadline's remedy where the cause is not the machine (ORCH-2777): the
#: command's size and its remedy stand first, and the quarantine is named
#: only for a reported fault of the rule, set by a person. The runner does
#: not know why the time ran out: no sentence judges the command or the rule
#: as a fact.
_DEADLINE_FIX = (
    "If the command is very long or nests command strings deeply, it was not "
    "judged in time: put the commands into a script file and run that file, or "
    "type them with fewer levels of nesting. The quarantine is not set for a "
    "long or deeply nested command: only a person sets it, and only for a "
    "reported fault of the rule, by restarting Claude Code with "
    "VSDD_FACTORY_HOOKS_QUARANTINE={rule} set."
)


class _Deadline(BaseException):
    """Raised by the alarm inside whatever rule is running (HD4: a
    ``BaseException``, so a rule's ``except Exception`` cannot swallow it)."""


def main(argv: list[str]) -> int:
    """``argv[0]`` is the mode; the payload arrives on stdin."""
    mode = argv[0] if argv else "gate"
    raw = sys.stdin.read()
    return run(mode, raw, dict(os.environ))


def run(
    mode: str,
    payload_text: str,
    env: dict,
    *,
    entries: list[RuleEntry] | tuple[RuleEntry, ...] | None = None,
    stdout=None,
    stderr=None,
) -> int:
    """One hook call, in process. Returns 0, or 10 when something blocked."""
    with _streams(stdout, stderr):
        return _run_guarded(mode, payload_text, env, entries)


def _any_block(outcomes) -> bool:
    """Whether any recorded outcome is a Block — the ``blocked`` flag's loop.

    A function of its own so the loop stays out of _run_guarded's frame: the
    compiler that inlines it there (CPython 3.14, 3.15) can leave the loop's
    backward jump in a gap of the guard's exception table, where no handler
    runs (co-final-product-203-C2-1); the guard's table is measured for it.
    """
    return any(isinstance(o, Block) for _, o in outcomes)


def _run_guarded(mode, payload_text, env, entries) -> int:
    root = env.get("VSDD_FACTORY_ROOT") or None
    if not _root_usable(root, env):
        return 0  # the runner is inert outside a factory project

    payload = _parse_payload(payload_text)
    if payload is None:
        return _bad_input(mode, root, env)  # HD11: not a JSON object, or no event name

    ctx = Ctx(payload, env, mode, root)
    started = ctx.started

    spec = _event_spec(ctx.event)
    outcomes: list[tuple[str, object]] = []

    # The launch stamp, read directly after the event's row is known and
    # before the alarm, the selection and every rule (ORCH-161). A missing or
    # unreadable stamp is never a refusal: the runner then behaves as it does
    # without one, and writes no event for it.
    late = _late_ms(env)
    if late is not None and late > _LATE_MS:
        refused = _refuses_for_lateness(mode, spec, late)
        ctx.log(EVENT_RUNNER_LATE, "warn", mode=mode, ms=late, refused=refused)
        if refused:
            # Gate only, and only for a row with a platform timeout: the
            # launch left the runner's deadline of it unfilled, so no rule
            # could finish inside the limit. No rule is selected or run, no
            # caller marker is written, the liveness duty does not run,
            # nothing is stored and no fingerprint is committed; the capture
            # and the debug lines at the end stay, as on every path.
            code = _runner_late_block(ctx, late, mode)
            _debug(ctx, started, code, payload_text, env)
            return code

    if ctx.event == "SessionStart":
        outcomes.extend(_notices(ctx))

    # Outside a factory project the hooks are inert ([[topic:hooks-inert]]),
    # decided once here, before any rule is selected or loaded (ORCH-6): the
    # runner's own selection chooses nothing, so nothing blocks, nothing is
    # printed and nothing is logged. Explicit ``entries`` — the seam the
    # tests drive a rule's mechanics through — are honoured as given.
    governing = ctx.project

    timed_out_rule = None
    crashed = False
    running = None
    with _alarm(spec.deadline if spec else None) as alarm:
        chosen = _entries(entries)
        selected = (
            registry.select(ctx.event, ctx.tool, chosen)
            if (governing is not None or chosen is not None)
            else []
        )
        if spec is not None and spec.mode == "notify":
            # 3.5: on a notify event, gate rows run first, each group in row
            # order — a slow recorder must not starve a gate (D10). Stable, so
            # the order inside each group is the table's.
            selected = sorted(selected, key=lambda entry: entry.kind != "gate")
        # The selection a rule reads back through ``ctx.judges`` (3.5); the
        # ``blocked`` flag is kept current before each rule runs.
        ctx._cache["selection"] = tuple(selected)
        ctx._cache["blocked"] = False
        # One guard over the whole rule loop (HD4): the alarm raises wherever
        # the interpreter next runs its handler, and behind a rule's return
        # that step can sit outside the rule's own call — at the loop's
        # gathering of the results, behind _applies, behind the logging of a
        # crash. A strike this try catches is the timeout of the rule last
        # begun (``running``); with nothing selected none is named and the
        # strike is dropped. The ``blocked`` flag is read through _any_block:
        # inlined into this frame, the flag's loop can fall between this
        # try's exception-table entries, where no handler runs; the static
        # test beside the sweeps measures the guard's table.
        try:
            for entry in selected:
                running = entry
                ctx.git_budget_reset()
                ctx._cache["blocked"] = _any_block(outcomes)
                alarm.current = entry.id
                try:
                    if not _applies(entry, ctx):
                        continue
                    ctx.project  # the governing project, resolved once here
                    results, rule_crashed = _run_rule(entry, ctx, outcomes)
                    if rule_crashed:
                        crashed = True
                    if results is not None:
                        for single in results:
                            outcomes.append((entry.id, single))
                except Exception as exc:
                    # A deadline striking while the crash is logged reaches
                    # this same guard: the call is a timeout, never an
                    # escaped alarm (HD4).
                    crashed = True
                    _rule_crashed(entry, ctx, exc, outcomes)
                    continue
            # The deadline is wanted only while a rule may still be running:
            # it is taken down here, after the last rule has returned, and
            # never while one runs. A signal pending at the disarm's return
            # still raises inside this try and reaches the except; after it
            # none can fire.
            alarm.disarm()
        except _Deadline:
            timed_out_rule = running
        alarm.current = None

    timed_out = timed_out_rule is not None
    if timed_out:  # HD3: the deadline is a block in gate, a log everywhere
        seconds = spec.deadline if spec else 0
        # The remedy tells a busy machine from a slow rule (ORCH-168): a
        # launch that started late, or another call logged slow within the
        # last minute, is the machine's — the quarantine is named only
        # otherwise, and only for a reported fault of the rule (ORCH-2777:
        # the other remedy puts the command's size and its remedy first; the
        # runner does not know why the time ran out). The event carries the
        # cause in every mode; outside gate the deadline blocks nothing, as
        # before.
        cause = _deadline_cause(ctx, late)
        if mode == "gate":
            outcomes.append(
                (
                    timed_out_rule.id,
                    Block(
                        "runner_timeout",
                        f"the {timed_out_rule.id} rule was still running when its "
                        f"{seconds:g} s deadline passed; the rules after it did not run.",
                        _LOAD_FIX if cause == "load" else _DEADLINE_FIX.format(rule=timed_out_rule.id),
                    ),
                )
            )
        ctx.log(
            EVENT_RULE_TIMEOUT,
            "error",
            rule=timed_out_rule.id,
            error="deadline",
            fail="closed",
            cause=cause,
        )

    if mode == "brief" and (timed_out or crashed):
        # The fixed fallback: never a silent session start (HD3, HD6). Fired
        # by the crash and timeout flags themselves, not by outcome codes: in
        # brief a crash or deadline appends no Block of its own.
        outcomes.append(("runner", Context(FALLBACK_TEXT, FALLBACK_SYSTEM)))

    _refuse_rule_rewrites(ctx, selected, outcomes)
    if not any(isinstance(outcome, Block) for _, outcome in outcomes):
        marker_outcome = _marker_outcome(ctx, outcomes)
        if marker_outcome is not None:
            outcomes.append(marker_outcome)

    _liveness(ctx)

    code = emit.finish(ctx, outcomes, mode)
    if code == 0:
        # D2: the record moves only once the announcement has left the
        # process. The runner's stdout is a pipe, so a kill after the commit
        # but before the buffers drain would leave the record moved and the
        # announcement undelivered; flush first, and record only what got out
        # (WR-hook-core-5). A flush that faults costs the record, never the
        # call's own evidence: the debug events and the capture below run on
        # every path (WR-hook-core-C1-1).
        flushed = True
        try:
            sys.stdout.flush()
            sys.stderr.flush()
        except (OSError, ValueError):
            flushed = False  # no delivery, no record: the next start announces
        if flushed:
            _fingerprint_commit(ctx)
    _debug(
        ctx,
        started,
        code,
        payload_text,
        env,
        timed_out_rule.id if timed_out_rule is not None else None,
    )
    return code


def _entries(entries):
    return tuple(entries) if entries is not None else None


# --- one rule ---------------------------------------------------------------


def _rule_cfg(entry: RuleEntry, ctx: Ctx) -> RuleConfig:
    """The configuration of one rule, with the locked set enforced (plan 3.2:
    a locked rule always gets ``block``, whatever its table says). The same
    forcing holds for a row with ``tunable=False``, the rule table's
    "Relax: No" (D2). Of the two only the locked set is declared twice — here
    through the row, and in ``vsdd.config._LOCKED_HOOK_RULES`` for the loader's
    own validation — and tests/lint/test_hooks_wiring.py checks the two agree.
    Both branches read :data:`LOCKED_STRENGTH`, its one spelling
    (WR-session-rules-C2-1)."""
    cfg = ctx.project.rule_config(entry.id)
    if entry.locked and cfg.strength != LOCKED_STRENGTH:
        cfg = RuleConfig(LOCKED_STRENGTH, cfg.options)
    if not entry.tunable and cfg.strength != LOCKED_STRENGTH:
        cfg = RuleConfig(LOCKED_STRENGTH, cfg.options)
    return cfg


def _run_rule(entry: RuleEntry, ctx: Ctx, outcomes) -> tuple[list, bool]:
    """Load and run one rule; return its results and whether it crashed. A
    crash becomes its declared failure (HD1, HD3). At advise strength a block
    relaxes to advice, logged as ``rule.would_block`` — the gate advised, it
    did not switch off."""
    try:
        check = entry.load()
        cfg = _rule_cfg(entry, ctx)
        results = _as_list(check(ctx, cfg))
    except Exception as exc:
        _rule_crashed(entry, ctx, exc, outcomes)
        return [], True
    kept = []
    for item in results:
        if isinstance(item, Rewrite) and not entry.rewrites:
            # HD10, at every strength: a rule may return a rewrite only when
            # its row sets rewrites; otherwise it is that rule's crash.
            _rule_crashed(
                entry,
                ctx,
                RuntimeError("returned Rewrite but its row does not set rewrites"),
                outcomes,
            )
            continue
        kept.append(item)
    if cfg.strength != "advise":
        return kept, False
    relaxed = []
    for item in kept:
        if isinstance(item, Block):
            ctx.log(
                EVENT_RULE_WOULD_BLOCK,
                "warn",
                id=emit.new_block_id(),
                rule=entry.id,
                code=item.code,
                reason=item.reason,
                fix=item.fix,
                **emit.context_target_fields(ctx),
            )
            relaxed.append(Advise(item.code, item.reason))
        else:
            relaxed.append(item)
    return relaxed, False


def _rule_crashed(entry: RuleEntry, ctx: Ctx, exc: Exception, outcomes) -> None:
    """One crash: logged in every mode; a fail-closed rule blocks the gate.
    A policy fault carries its own code: ``policy_invalid`` for the rules that
    read the table ([[topic:hook-failure]])."""
    fail = entry.fail
    ctx.log(EVENT_RULE_ERROR, "error", rule=entry.id, error=f"{type(exc).__name__}: {exc}", fail=fail)
    if ctx.mode == "gate" and fail == "closed":
        from .policy import PolicyInvalid

        code = "policy_invalid" if isinstance(exc, PolicyInvalid) else "rule_error"
        outcomes.append(
            (
                entry.id,
                Block(
                    code,
                    f"the {entry.id} rule crashed: {type(exc).__name__}: {exc}",
                    _QUARANTINE_FIX.format(rule=entry.id),
                ),
            )
        )


_QUARANTINE_FIX = (
    "Code with VSDD_FACTORY_HOOKS_QUARANTINE={rule} set and report the fault. "
    "Restart Claude Code afterwards."
)


def quarantine_fix(rule: str) -> str:
    """The ``rule_error`` block's Instead: line for ``rule`` — the one home
    of the person's remedy for a crashing rule (hook-failure.md): the
    session briefing and ``vsdd status`` print it for a rule whose
    ``rule.error`` events repeat (HC-3, WR-survey-story-5)."""
    return _QUARANTINE_FIX.format(rule=rule)


def _as_list(outcome) -> list:
    if outcome is None:
        return []
    return outcome if isinstance(outcome, list) else [outcome]


def _applies(entry: RuleEntry, ctx: Ctx) -> bool:
    """HD5, in order: the quarantine, then strength ``off``, then the spike
    exemption. Runs inside the rule's ``try``: a fault here is its crash. A
    locked rule is never off: :func:`_rule_cfg` forces ``block``."""
    if _quarantined(entry, ctx):
        return False
    cfg = _rule_cfg(entry, ctx)
    if cfg.strength == "off":
        return False
    if entry.spike_exempt and ctx.in_spike:
        return False
    return True


#: The public names ``Ctx.judges`` reads the two helpers through (3.5): the
#: rule-facing predicates of the runner, beside the private implementations.
applies = _applies
rule_config = _rule_cfg


def _quarantined(entry: RuleEntry, ctx: Ctx) -> bool:
    """HD5: the switch names the rule and the two newest daily log files show
    two or more ``rule.error`` or ``rule.timeout`` events for it."""
    wanted = ctx.env.get(_QUARANTINE_ENV) or ""
    if wanted != entry.id:
        return False
    return _recent_rule_faults(ctx) >= 2


def _events_dir(ctx: Ctx) -> Path:
    """The log directory of the call: the environment override wins, as the
    event reader itself honours it for tests."""
    return _events_dir_of(ctx.env, ctx.root)


def _recent_rule_faults(ctx: Ctx) -> int:
    try:
        directory = _events_dir(ctx)
        days = sorted(
            (path for path in directory.glob("*.jsonl") if path.is_file()),
            reverse=True,
        )[:2]
        count = 0
        for path in days:
            for line in path.read_text(encoding="utf-8").splitlines():
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(event, dict) or event.get("type") not in (
                    EVENT_RULE_ERROR,
                    EVENT_RULE_TIMEOUT,
                ):
                    continue
                if event.get("rule") != ctx.env.get(_QUARANTINE_ENV):
                    continue
                # A deadline whose cause was the machine counts for no rule
                # (ORCH-168); an event with no cause, written before the
                # distinction, counts as before, as every rule.error does.
                if event.get("type") == EVENT_RULE_TIMEOUT and event.get("cause") == "load":
                    continue
                count += 1
        return count
    except OSError:
        return 0


# --- session notices (HD6) ---------------------------------------------------


def _notices(ctx: Ctx) -> list[tuple[str, object]]:
    """Until H9's briefing exists the core says six things on SessionStart,
    each a ``Context`` with ``system`` set: the invalid configuration, the
    invalid policy table, a quarantine in force, the rules below full
    strength, the strengths set for untunable rules, and the relaxed
    main-session wall. ``config.invalid`` and ``policy.invalid`` are logged
    here only."""
    notices: list[tuple[str, object]] = []
    project = ctx.project
    if project is None:
        return notices

    error = project.config_error
    problems = project.config.hook_problems
    try:
        rules_table = project.config.get("hooks", "rules") or {}
    except (KeyError, TypeError):
        rules_table = {}

    # Unknown rule ids are a configuration fault (rule-tuning.md): a typo must
    # not read as a working relaxation. Reported beside the loader's problems;
    # the loader itself leaves the check to the runner (config.py).
    registered = {entry.id for entry in registry.RULES}
    unknown = sorted(set(rules_table) - registered)

    if error is not None or problems or unknown:
        detail = f"{error}" if error is not None else ""
        for rule_id, rule_problems in sorted(problems.items()):
            detail += f"; [{rule_id}] { '; '.join(rule_problems)}"
        detail = detail.strip("; ")
        if unknown:
            detail = ", ".join(filter(None, (detail, "unknown rules: " + ", ".join(unknown))))
        notices.append(
            (
                "runner",
                Context(
                    "vsdd-factory: the project configuration is invalid "
                    f"({detail}) ; built-in defaults, the strictest "
                    "settings, are in force until it is fixed.",
                    "vsdd-factory: the project configuration is invalid",
                ),
            )
        )
        ctx.log(EVENT_CONFIG_INVALID, "warn", detail=detail)

    from .policy import PolicyInvalid

    try:
        project.policy
    except PolicyInvalid as exc:
        notices.append(
            (
                "runner",
                Context(
                    f"vsdd-factory: a policy table is invalid ({exc}); the rules "
                    "that need it fail closed until it is restored.",
                    "vsdd-factory: a policy table is invalid",
                ),
            )
        )
        ctx.log(EVENT_POLICY_INVALID, "warn", detail=str(exc))

    quarantined = ctx.env.get(_QUARANTINE_ENV) or ""
    if quarantined and _recent_rule_faults(ctx) >= 2:
        notices.append(
            (
                "runner",
                Context(
                    f"vsdd-factory: a quarantine is in force: the {quarantined} rule "
                    "is skipped this session (it has crashed repeatedly). The gates "
                    "still run; announce this to the person.",
                    "vsdd-factory: a rule is quarantined",
                ),
            )
        )

    relaxed = []
    untunable = []
    entries_by_id = {entry.id: entry for entry in registry.RULES}
    for rule_id, options in sorted(rules_table.items()):
        # Only registered rules are announced as relaxations; an unknown id is
        # the configuration fault above, never a working relaxation.
        if rule_id not in registered:
            continue
        entry = entries_by_id.get(rule_id)
        strength_set = isinstance(options, dict) and "strength" in options
        if entry is not None and not entry.tunable and not entry.locked:
            # "Relax: No" (D2): the strength is ignored — the rule runs at
            # block whatever the table says — and the setting is announced.
            if strength_set:
                untunable.append(rule_id)
            continue
        if isinstance(options, dict) and options.get("strength") in ("advise", "off"):
            relaxed.append(f"{rule_id} ({options.get('strength')})")
    if relaxed:
        notices.append(
            (
                "runner",
                Context(
                    "vsdd-factory: rules below full strength this session: "
                    + ", ".join(relaxed)
                    + ". Relaxations are announced at every session start.",
                    "vsdd-factory: rules are below full strength",
                ),
            )
        )
    if untunable:
        detail = ", ".join(untunable)
        notices.append(
            (
                "runner",
                Context(
                    f"vsdd-factory: a strength is set for {detail}, which "
                    "cannot be relaxed; it is ignored.",
                    "vsdd-factory: a rule's strength cannot be relaxed",
                ),
            )
        )
        ctx.log(EVENT_CONFIG_INVALID, "warn", detail=f"strength set for untunable rules: {detail}")

    if ctx.main_session_wall is False:
        notices.append(
            (
                "runner",
                Context(
                    "vsdd-factory: the main session's wall is relaxed "
                    "([hooks] main_session_wall = false).",
                    "vsdd-factory: the main session's wall is relaxed",
                ),
            )
        )
    notices.extend(_fingerprint_notices(ctx))
    return notices


# --- the configuration fingerprint (plan 3.2, D1 to D3) ------------------------


def _fingerprint_notices(ctx: Ctx) -> list[tuple[str, object]]:
    """The seventh notice (plan 3.2): a gate-bearing configuration section
    differs from the last session's fingerprint — said once, to the model and
    through ``systemMessage`` to the person, and logged as
    ``config.changed``. A record that cannot be compared is said too, never
    silent; ``first`` and ``same`` say nothing, and an unreadable
    ``factory.toml`` adds nothing, the invalid-configuration notice being in
    the same output. The comparison is cached for the commit after the
    output (D2)."""
    project = ctx.project
    if project is None:
        return []
    result = fingerprint.check(project)
    ctx._cache["fingerprint_result"] = result
    if result.state == "changed":
        labels = ", ".join(_label(name) for name in result.changed)
        text = (
            "vsdd-factory: the project configuration changed since the last "
            f"session in {labels}. These sections bear on the gates; tell the "
            "person."
        )
        ctx.log(
            EVENT_CONFIG_CHANGED,
            "warn",
            detail=", ".join(result.changed),
        )
        return [("runner", Context(text, f"vsdd-factory: gate-bearing configuration changed: {labels}"))]
    if result.state in ("record_corrupt", "error"):
        error = result.error
        ctx.log(EVENT_CONFIG_CHANGED, "warn", detail=f"unknown: {error}")
        if result.state == "error":
            ctx.log(
                EVENT_RULE_ERROR,
                "error",
                rule="runner",
                error=error,
                fail="open",
            )
        return [
            (
                "runner",
                Context(
                    "vsdd-factory: configuration changes since the last session "
                    f"cannot be shown ({error}).",
                    "vsdd-factory: configuration changes since the last session "
                    "cannot be shown.",
                ),
            )
        ]
    return []


def _label(name: str) -> str:
    """One section's label in the announcement: ``[[component]]`` for the
    array of component overrides, ``[<name>]`` elsewhere (plan 3.2)."""
    return "[[component]]" if name == "component" else f"[{name}]"


def _fingerprint_commit(ctx: Ctx) -> None:
    """Record the fingerprint after the output is printed (D2): a blocked
    start records nothing, and a kill before this line leaves the old record,
    so the next start announces either way (5.2)."""
    cached = ctx._cache.get("fingerprint_result")
    if cached is None:
        return  # not a session start, or no comparison was made
    project = ctx.project
    if project is None:
        return
    fingerprint.commit(project, cached, ctx.session_id or "unknown")


# --- the caller marker --------------------------------------------------------


def _refuse_rule_rewrites(ctx: Ctx, selected, outcomes) -> None:
    """D8 (finding S3B-hook-runner-4): the marker rewrite is the only rewrite
    of a ``vsdd`` call — two composed would send text no rule judged. A rule's
    ``Rewrite`` of a call the runner marks is that rule's crash: a fail-closed
    gate blocks ``rule_error`` and no marker is written; a fail-open rule's
    rewrite is dropped, and the marker is sent."""
    if ctx.event != "PreToolUse" or ctx.tool != "Bash":
        return
    command = ctx.command
    if command is None or not caller.is_vsdd_call(command):
        return
    if caller.forged(str(ctx.tool_input.get("command", ""))):  # decided by its own block
        return
    by_id = {entry.id: entry for entry in selected or ()}
    offenders = [
        (rule_id, outcome)
        for rule_id, outcome in outcomes
        if isinstance(outcome, Rewrite) and rule_id in by_id
    ]
    if not offenders:
        return
    outcomes[:] = [
        (rule_id, outcome)
        for rule_id, outcome in outcomes
        if not (isinstance(outcome, Rewrite) and rule_id in by_id)
    ]
    for rule_id, _outcome in offenders:
        _rule_crashed(
            by_id[rule_id],
            ctx,
            RuntimeError(
                "returned a Rewrite for a vsdd call; the marker is the only "
                "rewrite of one (the caller-identity design)"
            ),
            outcomes,
        )


def _marker_outcome(ctx: Ctx, outcomes) -> tuple[str, object] | None:
    """For a vsdd call no rule blocked: the marker and the rewrite (plan 3.5).
    A Bash command that types ``VSDD_CALLER=`` itself blocks (HD9), and so does
    a call whose marker cannot be written."""
    if ctx.event != "PreToolUse" or ctx.tool != "Bash":
        return None
    command = ctx.command
    if command is None:
        return None
    if caller.forged(str(ctx.tool_input.get("command", ""))):
        return (
            "runner",
            Block(
                "caller_forged",
                "this command sets VSDD_CALLER itself; the caller marker is the "
                "runner's to write, and a forged marker would impersonate a session.",
                "Run the vsdd command as typed; the runner adds the marker itself.",
            ),
        )
    if not caller.is_vsdd_call(command):
        return None
    try:
        return ("__runner__", caller.marker_rewrite(ctx, command))
    except caller.MarkerUnwritable as exc:
        return (
            "runner",
            Block(
                "caller_marker_unwritable",
                f"the caller marker could not be written ({exc}); a vsdd call that "
                "passes without it would report the hooks as dead.",
                "Make .factory/local writable for the session's user.",
            ),
        )


# --- lock liveness (hook-runner-b 3.2) ----------------------------------------


def _liveness(ctx: Ctx) -> None:
    """The lock liveness duties, wired with no rule (HD2, D1): the refresh on
    every ``PreToolUse`` call, after the rules and whatever they decided, and
    the release on ``SessionEnd``, whatever its reason. Neither can block a
    call or change its output: every fault is caught inside :mod:`liveness`
    and logged as ``runner.liveness_error`` (D5)."""
    from . import liveness

    if ctx.event == "PreToolUse":
        liveness.refresh(ctx)
    elif ctx.event == "SessionEnd":
        liveness.release(ctx)


# --- plumbing ------------------------------------------------------------------


def _root_usable(root: str | None, env: dict) -> bool:
    """The runner runs only inside a factory project whose root is not the
    home directory or ``/`` (plan 3.1: inert there)."""
    if not root:
        return False
    real = os.path.realpath(root)
    if real == "/" :
        return False
    home = env.get("HOME")
    if home and real == os.path.realpath(home):
        return False
    return True


def _parse_payload(payload_text: str) -> dict | None:
    try:
        payload = json.loads(payload_text)
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(payload, dict) or not payload.get("hook_event_name"):
        return None
    return payload


def _event_spec(event: str):
    for spec in registry.EVENTS:
        if spec.name == event:
            return spec
    return None


def _events_dir_of(env: dict, root: str | None) -> Path | None:
    """The events directory a call logs to; the one answer is
    :func:`vsdd.events.events_dir_of` (OBS-2: one home in ``V/events.py``)."""
    return _events.events_dir_of(env, root)


#: The readers that still take the events directory through this name are the
#: lifecycle rule (``rules/lifecycle_log.py``), the briefing rule
#: (``rules/session_briefing.py``) and doctor's project check
#: (``doctor/checks_project.py``) -- not the public name ``vsdd explain``,
#: which reads :func:`vsdd.events.events_dir_of` directly since
#: co-late-hooks-gates (3.1, 3.2; OBS-2 moved the answer to ``V/events.py`` in
#: wave 2).
events_dir_of = _events_dir_of


def _bad_input(mode: str, root: str | None, env: dict) -> int:
    """HD11: not a JSON object, or no ``hook_event_name``. Under the session
    id ``unknown``, gate blocks loudly and logs the block; notify and brief
    block nothing, and log the fault as a ``rule.error`` of the runner (the
    failure table: logged in notify). The ``VSDD_EVENTS_DIR`` override is
    honoured, as the event reader itself does."""
    block_id = emit.new_block_id()
    message = Block(
        "runner_bad_input",
        "the hook payload could not be read: the runner needs one JSON object "
        "with hook_event_name on stdin.",
        "Re-run the command; if it repeats, reinstall the plugin.",
    )
    if mode == "gate":
        try:
            directory = _events_dir_of(env, root)
            if directory is not None:
                log = _events.EventLog(directory, "unknown")
                log.log(
                    EVENT_RULE_BLOCK,
                    "block",
                    id=block_id,
                    rule="runner",
                    code=message.code,
                    reason=message.reason,
                    fix=message.fix,
                )
        except Exception:
            pass  # the event log cannot take the decision down with it
        for line in emit.block_lines("", "runner", message.code, message.reason, message.fix, block_id):
            print(line, file=sys.stderr)
        return 10
    # Notify and brief: nothing blocks, but the fault is on the record (HD11).
    try:
        directory = _events_dir_of(env, root)
        if directory is not None:
            log = _events.EventLog(directory, "unknown")
            log.log(
                EVENT_RULE_ERROR,
                "error",
                rule="runner",
                code=message.code,
                error=message.reason,
                fail="open",
            )
    except Exception:
        pass  # the event log cannot take the call down with it
    if mode == "brief":
        print(
            json.dumps(
                {
                    "continue": True,
                    "hookSpecificOutput": {
                        "hookEventName": "SessionStart",
                        "additionalContext": FALLBACK_TEXT,
                    },
                    "systemMessage": FALLBACK_SYSTEM,
                },
                ensure_ascii=False,
            ),
            file=sys.stdout,
        )
    return 0


# --- the launch stamp (ORCH-161, ORCH-168) -------------------------------------


def _now_ms() -> int:
    """The wall clock in milliseconds, the stamp's own scale: a machine
    asleep between the launch and the runner counts as lateness. One seam the
    tests replace — the clock is given, never slept for."""
    return int(time.time() * 1000)


def _late_ms(env: dict) -> int | None:
    """How late this launch started, from the launcher's stamp of
    :data:`_STARTED_MS_ENV` (epoch milliseconds), or ``None`` when the stamp
    is missing or unreadable: unset, empty, not all digits, longer than a
    stamp of thirteen digits is, or later than the clock by more than a
    second. ``None`` is never a refusal, and the runner then writes no event
    for it."""
    raw = env.get(_STARTED_MS_ENV) or ""
    if not raw.isascii() or not raw.isdigit():
        return None
    if len(raw) > 16:
        # Thirteen digits is a stamp; a longer digit string is not ours, and
        # Python's own limit on int(string) conversions (4,300 digits)
        # would raise ValueError before it could be judged (C1-2).
        return None
    now = _now_ms()
    stamp = int(raw)
    if stamp - now > 1000:
        return None
    return now - stamp


def _refuses_for_lateness(mode: str, spec, late: int) -> bool:
    """Gate only, and only for an event whose row has a platform timeout: the
    launch left less of the limit than the row's own runner deadline, so no
    rule could finish inside it. The numbers are the row's; none is typed."""
    return (
        mode == "gate"
        and spec is not None
        and spec.timeout is not None
        and spec.timeout * 1000 - late < spec.deadline * 1000
    )


def _runner_late_block(ctx, late: int, mode: str) -> int:
    """The refusal of a launch too late to finish inside the platform's
    limit, before any rule runs and before anything is stored (ORCH-161): a
    block of the runner's own, under the rule id ``runner`` as
    :func:`_bad_input` raises one, emitted through the output step as every
    block of the call is — the head names the caller's tool and the ``More:``
    line follows the caller's wall row (fix-hook-limits-C1-1) — and logged as
    every block is."""
    reason = f"the machine is busy: this check started {late // 1000} s late"
    return emit.finish(ctx, [(emit.RUNNER, Block("runner_late", reason, "Call again."))], mode)


def _deadline_cause(ctx, late: int | None) -> str:
    """``load`` when this call's own launch was late, or when the log holds a
    ``runner.slow`` of another call stamped within the last minute; ``rule``
    otherwise (ORCH-168). A slow event that names a rule is the call whose
    deadline struck that rule, never another call's load: only a slow event
    without a rule is read here."""
    if late is not None and late > _LATE_MS:
        return "load"
    slow = _last_slow_ms(ctx)
    if slow is not None and _now_ms() - slow <= _LOAD_WINDOW_MS:
        return "load"
    return "rule"


def _last_slow_ms(ctx) -> int | None:
    """The epoch-millisecond stamp of the newest ``runner.slow`` in the log
    that carries no rule — the slow calls that did not themselves strike a
    deadline — read from the newest daily file's last :data:`_LOAD_LOG_BYTES`
    only, its ``ts`` through the events module's own reader of the stamp
    (ORCH-201). ``None`` on any fault and when the log holds none: a fault of
    the read is never load, and never a refusal."""
    try:
        directory = _events_dir_of(ctx.env, ctx.root)
        if directory is None:
            return None
        days = [path for path in directory.glob("*.jsonl") if path.is_file()]
        if not days:
            return None
        newest = None
        with max(days).open("rb") as handle:
            handle.seek(0, os.SEEK_END)
            size = handle.tell()
            handle.seek(max(0, size - _LOAD_LOG_BYTES))
            for line in handle.read().decode("utf-8", errors="replace").splitlines():
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if (
                    isinstance(event, dict)
                    and event.get("type") == EVENT_RUNNER_SLOW
                    and event.get("rule") is None
                ):
                    when = _events.stamp_ms(event.get("ts"))
                    if when is not None:
                        newest = when
        return newest
    except Exception:
        return None


def _debug(
    ctx: Ctx,
    started: float,
    code: int,
    payload_text: str,
    env: dict,
    rule: str | None = None,
) -> None:
    """The environment switches (plan 3.2 of the design's table; the
    environment table): ``VSDD_FACTORY_HOOKS_DEBUG`` logs ``runner.call``, and
    ``VSDD_FACTORY_HOOKS_CAPTURE`` stores the payload for the test suite. A
    call over 300 ms is logged as ``runner.slow`` whatever the DEBUG switch
    says (tables/event-types.toml), naming under ``rule`` the rule whose
    deadline struck this call — a deadline's own slowness is no other call's
    load (ORCH-168)."""
    if env.get(_CAPTURE_ENV):
        try:
            _capture(payload_text, env)
        except OSError:
            pass  # a capture failure is diagnostic, never behavioural
    ms = int((time.monotonic() - started) * 1000)
    if ms > _SLOW_MS:
        slow = {"code": f"exit_{code}", "mode": ctx.mode, "ms": ms}
        if rule is not None:
            slow["rule"] = rule
        ctx.log(EVENT_RUNNER_SLOW, "warn", **slow)
    if env.get(_DEBUG_ENV) != "1":
        return
    fields = {"code": f"exit_{code}", "mode": ctx.mode, "ms": ms}
    ctx.log(EVENT_RUNNER_CALL, "info", **fields)


def _capture(payload_text: str, env: dict) -> None:
    import secrets

    directory = Path(env[_CAPTURE_ENV])
    root = env.get("VSDD_FACTORY_ROOT", "")
    home = env.get("HOME", "")
    here = caller.PLUGIN_ROOT  # one home of the plugin root (WR-hook-core-9)
    text = payload_text.replace(root, "{root}").replace(home, "{home}").replace(str(here), "{plugin}")
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        return
    event = payload.get("hook_event_name", "Unknown") if isinstance(payload, dict) else "Unknown"
    tool = payload.get("tool_name", "") if isinstance(payload, dict) else ""
    target = directory / str(event)
    target.mkdir(parents=True, exist_ok=True)
    # Unique per capture: two calls of one tool must not overwrite each other.
    stamp = f"{int(time.time() * 1000):013d}-{secrets.token_hex(4)}"
    name = f"{tool or 'call'}-{stamp}.json"
    (target / name).write_text(text, encoding="utf-8")
    meta = directory / "_meta.json"
    if not meta.exists():
        meta.write_text(
            json.dumps(
                {
                    "captured_by": "vsdd-factory hook runner",
                    "version": _version(),
                    "captured_at": _timestamp(),
                    "substitutions": ["{root}", "{home}", "{plugin}"],
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )


def _version() -> str:
    """The plugin's version, from its manifest; ``unknown`` when absent."""
    manifest = caller.PLUGIN_ROOT / ".claude-plugin" / "plugin.json"
    try:
        return str(json.loads(manifest.read_text(encoding="utf-8")).get("version", "unknown"))
    except (OSError, ValueError):
        return "unknown"


def _timestamp() -> str:
    """The capture's stamp, from the one home of the form (OV-5,
    co-hook-core-C1-4): :func:`vsdd.events.stamp`."""
    return _events.stamp()


class _Alarm:
    """One alarm per call (HD4): the deadline values are the event row's."""

    def __init__(self, seconds: float | None):
        self.seconds = seconds
        self.current: str | None = None
        self._previous = None

    def __enter__(self) -> "_Alarm":
        if self.seconds:
            self._previous = signal.getsignal(signal.SIGALRM)
            signal.signal(signal.SIGALRM, _raise_deadline)
            signal.setitimer(signal.ITIMER_REAL, self.seconds)
        return self

    def disarm(self) -> None:
        """Stops the timer, so no deadline can fire from here on (HD4). Taken
        down only once the last rule has returned, never while one runs;
        ``__exit__`` takes the same way, so a deadline installed for the call
        cannot outlive the ``with``. A signal already pending at the disarm's
        return still raises, inside the caller's guard."""
        if self.seconds:
            signal.setitimer(signal.ITIMER_REAL, 0.0)

    def __exit__(self, *exc_info) -> bool:
        if self.seconds:
            self.disarm()
            if self._previous is not None:
                signal.signal(signal.SIGALRM, self._previous)
        return False


def _raise_deadline(signum, frame) -> None:
    raise _Deadline()


def _alarm(seconds: float | None) -> _Alarm:
    return _Alarm(seconds)


class _Streams:
    def __init__(self, stdout, stderr):
        self.stdout = stdout
        self.stderr = stderr

    def __enter__(self):
        self.saved = (sys.stdout, sys.stderr)
        if self.stdout is not None:
            sys.stdout = self.stdout
        if self.stderr is not None:
            sys.stderr = self.stderr
        return self

    def __exit__(self, *exc_info) -> bool:
        sys.stdout, sys.stderr = self.saved
        return False


def _streams(stdout, stderr) -> _Streams:
    return _Streams(stdout, stderr)
