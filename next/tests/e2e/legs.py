"""The story tier's legs: flags on the one driver (plan e2e-story.md 3.4,
D1, D7). The default leg runs the base's command line; every other leg adds
flags, a check group, and -- for the `pr` legs -- the `gh` double and the
remote form of the fixture load.

A leg is one ``run.main`` call (D1). The checks a leg adds are its own
group: ``restartable`` for the kills, ``platform`` for the eleven-minute
gate, ``low touch`` for the spike probe, ``enforceable`` for the pull
request and the holdout wall.
"""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

from . import kills

NEXT = Path(__file__).resolve().parents[2]

#: The leg a flagged driver call runs. ``plain`` is the base plus the sample's
#: spike limits and the holdout fragment (D7).
LEGS = ("plain", "boundary", "midstep", "pr", "ciwait", "gate11", "behind-flag", "team")

#: The overlays the story tier's legs serve, in :func:`leg_of`'s order: the
#: default leg runs ``story-ready``; ``behind-flag`` runs the named one
#: (flags-duties.md 3.5). A leg record's ``overlay`` names a member.
OVERLAYS = ("story-behind-flag",)

FLAGS: dict[str, tuple[str, ...]] = {
    "plain": ("--spikes", "shipped", "--holdout"),
    "boundary": ("--kill", "boundary"),
    "midstep": ("--kill", "midstep"),
    "pr": ("--mode", "pr"),
    "ciwait": ("--mode", "pr", "--kill", "ciwait"),
    "gate11": ("--slow-gate", "660"),
    "behind-flag": ("--overlay", "story-behind-flag"),
    "team": (),
}

REMOTELY_RUN = ("pr", "ciwait")  # the legs that run against the double

#: The legs whose driver is its own (proof-team-2, D9): ``tier.py`` calls the
#: function the row names, imported at the call, and a leg with a runner is
#: out of the default set. The value is ``module.function`` under next/.
RUNNERS: dict[str, str] = {"team": "tests.e2e.team_run:main"}

#: Minutes an attempt of a runner leg, with ``--within`` (RT 2.3 "Time"):
#: the team run ends inside twice its session limit.
MINUTES: dict[str, int] = {"team": 20}


def runner(leg: str, default):
    """The driver of one leg: the function ``RUNNERS[leg]`` names, imported
    at the call, else the story driver the tier always ran."""
    if leg not in RUNNERS:
        return default
    import importlib

    module, _, name = RUNNERS[leg].partition(":")
    return getattr(importlib.import_module(module), name)


def leg_of(
    mode: str = "",
    kill: str = "",
    slow_gate: float = 0.0,
    spikes: str = "none",
    holdout: bool = False,
    overlay: str = "",
) -> str:
    """The leg name of one set of driver flags; ``""`` is the default leg."""
    if overlay:
        return "behind-flag"
    if kill:
        return kill
    if mode == "pr":
        return "pr"
    if slow_gate:
        return "gate11"
    if spikes == "shipped" or holdout:
        return "plain"
    return ""


def values_of(args) -> dict:
    """The leg record of a parsed command line: the six values run.json
    stores, defaults included."""
    return {
        "mode": str(args.mode or "local"),
        "kill": str(args.kill or ""),
        "slow_gate": float(args.slow_gate or 0.0),
        "spikes": str(args.spikes or "none"),
        "holdout": bool(args.holdout),
        "overlay": str(getattr(args, "overlay", "") or ""),
    }


def stored(run_dir: Path) -> str:
    """The leg a run directory was started under; ``""`` when run.json holds
    no leg record (the default leg)."""
    record = _run_record(run_dir)
    leg = record.get("leg") or {}
    return leg_of(
        mode=str(leg.get("mode") or "local"),
        kill=str(leg.get("kill") or ""),
        slow_gate=float(leg.get("slow_gate") or 0.0),
        spikes=str(leg.get("spikes") or "none"),
        holdout=bool(leg.get("holdout")),
        overlay=str(leg.get("overlay") or ""),
    )


def refusals(args, run_dir: Path) -> list[str]:
    """The leg's own refusal rows (plan row 9), each naming a remedy: an
    unknown mode or kill, ``ciwait`` without ``--mode pr``, a mixed flag set
    no built leg carries, and -- on a resume -- an explicit leg flag that
    differs from the stored one. A call with no leg flag at all takes the
    stored leg, so the printed ``resume:`` line runs as printed (row 7)."""
    problems: list[str] = []
    mode = str(args.mode or "")
    kill = str(args.kill or "")
    spikes = str(args.spikes or "none")
    overlay = str(getattr(args, "overlay", "") or "")
    if overlay and overlay not in OVERLAYS:
        problems.append(
            f"unknown overlay {overlay!r}: pass --overlay story-behind-flag, "
            "or none for story-ready"
        )
    if mode and mode not in ("local", "pr"):
        problems.append(
            f"unknown mode {mode!r}: pass --mode local, or --mode pr for the pull-request run"
        )
    if kill and kill not in kills.KILLS:
        problems.append(
            f"unknown kill {kill!r}: pass one of --kill "
            + ", ".join(sorted(kills.KILLS))
        )
    if kill == "ciwait" and mode != "pr":
        problems.append(
            "--kill ciwait waits on a pull request's checks: pass --mode pr with it"
        )
    if spikes not in ("none", "shipped"):
        problems.append(f"unknown spikes {spikes!r}: pass --spikes none, or --spikes shipped")
    if overlay in OVERLAYS and _other_flags_explicit(args):
        problems.append(
            f"--overlay rides alone (the behind-flag leg): this call carries "
            f"{_leg_sentence(values_of(args))}; pass --overlay "
            "story-behind-flag alone, or none for the default leg"
        )
    if not problems and not _resumed(run_dir):
        explicit = _explicit_flags(args)
        if any(explicit.values()) and _leg_flags_match(values_of(args)) is None:
            problems.append(
                f"these flags are no built leg: {_leg_sentence(values_of(args))}; "
                "the built legs are "
                + "; ".join(
                    f"{leg} ({' '.join(FLAGS[leg])})"
                    for leg in LEGS if leg not in RUNNERS
                )
                + ": pass one leg's flags, or none for the default leg"
            )
    if not problems and _resumed(run_dir):
        want = values_of(args)
        explicit = _explicit_flags(args)
        have = _run_record(run_dir).get("leg") or {}
        stored = {
            key: have.get(key, default) for key, default in (
                ("mode", "local"), ("kill", ""), ("slow_gate", 0.0),
                ("spikes", "none"), ("holdout", False), ("overlay", ""),
            )
        }
        # Only an explicitly given flag that differs is refused (as --tier,
        # S6R-first-run-3): a bare resume takes the stored leg.
        differing = [
            key for key, given in explicit.items()
            if given and want[key] != stored[key]
        ]
        if differing:
            problems.append(
                f"the run's leg is {_leg_sentence(stored)}; this call is "
                f"{_leg_sentence(want)}: a resume under another leg is refused; "
                "run the same command that started it"
            )
    return problems


def _explicit_flags(args) -> dict:
    """Which of the six leg flags the call gave explicitly: a value off its
    default is one the caller typed."""
    return {
        "mode": bool(args.mode),
        "kill": bool(args.kill),
        "slow_gate": bool(args.slow_gate),
        "spikes": str(args.spikes or "none") != "none",
        "holdout": bool(args.holdout),
        "overlay": bool(str(getattr(args, "overlay", "") or "")),
    }


def _other_flags_explicit(args) -> bool:
    """Whether the call named a leg flag that differs from the behind-flag
    leg's own values: the leg rides alone (R2), and a value the leg itself
    carries -- ``--mode local`` as the unknown-mode refusal's remedy spells
    it -- is no other leg's flag (WR-flags-duties-11)."""
    explicit = _explicit_flags(args)
    values = values_of(args)
    mine = _flags_values("behind-flag")
    return any(explicit[name] and values[name] != mine[name]
               for name in ("mode", "kill", "slow_gate", "spikes", "holdout"))


def _leg_flags_match(values: dict) -> str | None:
    """The built leg whose flags these values spell -- ``--slow-gate``'s
    seconds free, the leg is the gate's; the default leg's own values
    (`--mode local`, nothing else explicit) match as the default leg, so
    the unknown-mode refusal's remedy runs as printed (WR-e2e-story-C1-2)
    -- ``None`` when the set is no built leg's (WR-e2e-story-12: the flags
    decide together, not by one field's precedence)."""
    for leg in ("",) + LEGS:
        candidate = _flags_values(leg)
        if all(
            values[key] == candidate[key]
            or (key == "slow_gate" and bool(values[key]) == bool(candidate[key]))
            for key in ("mode", "kill", "slow_gate", "spikes", "holdout", "overlay")
        ):
            return leg
    return None


def _flags_values(leg: str) -> dict:
    """The leg record of a leg's own ``FLAGS`` row, parsed as the command
    line hands them to :func:`values_of`; the default leg carries no row,
    so its record is the plain defaults."""
    parsed: dict = {"mode": "", "kill": "", "slow_gate": 0.0, "spikes": "none",
                    "holdout": False, "overlay": ""}
    tokens = list(FLAGS.get(leg, ()))
    index = 0
    while index < len(tokens):
        token = tokens[index]
        index += 1
        if token in ("--mode", "--kill", "--spikes"):
            parsed[token[2:].replace("-", "_")] = str(tokens[index])
            index += 1
        elif token == "--slow-gate":
            parsed["slow_gate"] = float(tokens[index])
            index += 1
        elif token == "--holdout":
            parsed["holdout"] = True
        elif token == "--overlay":
            parsed["overlay"] = str(tokens[index])
            index += 1
    parsed["mode"] = parsed["mode"] or "local"  # values_of's own spelling
    return parsed


def probe_for(leg: str, run_dir: Path):
    """The probe of a leg: the story probe itself for the default leg, a
    copy with the leg's tools, environment and checks otherwise."""
    if leg not in ("",) + LEGS:
        raise ValueError(f"unknown leg {leg!r}: pass --list-legs for the built legs")
    from tests.e2e.probes import story as story_probe
    from tests.e2e.probes.story import PROBE

    if leg == "":
        return PROBE
    import dataclasses

    from . import origin_driver

    checks = list(PROBE.checks)
    if leg == "plain":
        probe = dataclasses.replace(PROBE, allowed_tools=story_probe.SPIKE_TOOLS)
        return dataclasses.replace(probe, checks=[*checks, check_spikes_served, origin_driver.check_origin_driver])
    probe = PROBE
    if leg in REMOTELY_RUN:
        probe = dataclasses.replace(
            probe, env={**probe.env, **_double_env(run_dir)},
        )
    if leg in ("boundary", "midstep", "ciwait"):
        checks = [*checks, check_restarted, check_restart_cheaper,
                  check_converged_not_reviewed_again]
    if leg in REMOTELY_RUN:
        checks = [*checks, check_double_asked]
    if leg == "pr":
        checks = [*checks, check_pr_delivered]
    if leg == "gate11":
        checks = [*checks, check_long_call, check_backgrounded_rerun]
    if leg == "behind-flag":
        from . import flag_leg

        checks = [*checks, flag_leg.check_flag_story]
    return dataclasses.replace(probe, checks=[*checks, origin_driver.check_origin_driver])


def load_arguments(leg: str, run_dir: Path, values: dict | None = None) -> dict:
    """The keyword arguments the driver's fixture load takes for a leg:
    ``{"local": True}`` by default; the remote form for the `pr` legs, the
    slow-gate test command for ``gate11``, the holdout fragment and the
    sample's spike limits for ``plain`` (3.4, 3.5). ``values`` is the leg
    record of THIS call (``legs.values_of(args)``); without it the stored
    leg record is read -- on a fresh run, whose run.json is written only
    after the load, that record is absent, so the caller passes the values
    (WR-e2e-story-1: otherwise the gate's seconds load as 0)."""
    run_dir = Path(run_dir).absolute()
    values = values if values is not None else _run_record(run_dir).get("leg") or {}
    arguments: dict = {"local": True}
    if leg in REMOTELY_RUN:
        arguments = {"local": False, "remote": str(run_dir / "origin.git")}
    keys = []
    if leg == "gate11":
        keys.append(("commands", "test",
                     _slow_test_literal(run_dir, float(values.get("slow_gate") or 0.0))))
    if leg == "plain":
        keys.extend(_sample_limits())
    if keys:
        arguments["keys"] = tuple(keys)
    if leg == "plain":
        from tests.e2e.fixtures.load import FIXTURES

        arguments["extra"] = (FIXTURES / "holdout",)
    return arguments


def after_load(leg: str, run_dir: Path) -> None:
    """What a leg lays down after the load: the double's state, seeded with
    the bare repository the remote form made, and the first pull request's
    checks -- ``pass`` for ``pr``, ``pending`` for ``ciwait``."""
    if leg not in REMOTELY_RUN:
        return
    from tests.doubles.gh import control

    run_dir = Path(run_dir).absolute()
    state = run_dir / "gh-double"
    control.seed(state, run_dir / "origin.git")
    bucket = "pending" if leg == "ciwait" else "pass"
    control.set_checks(state, {1: [{"name": "ci", "bucket": bucket, "link": ""}]})


def attempt_options(leg: str, run_dir: Path, n: int) -> dict:
    """The options of attempt ``n``: a fresh run's first attempt carries the
    kill's watch; a later attempt carries the kill's restart watch
    (5.2: the kill is armed only while the run holds no attempt)."""
    kill = kills.leg_kill(leg)
    if kill is None:
        return {}
    if n <= 1:
        return {"watch": kills.kill_watch(kill), "kill_name": kill.name}
    watch = kill.restart_watch or (lambda run_dir, attempt_dir: "")
    return {"watch": watch, "kill_name": ""}


def resume_restart_due(run_dir: Path) -> bool:
    """Whether a resume owes the leg its second attempt (RE 4.5): one
    attempt, ended by the kill, a readable ``kill.json`` with a free lock,
    and no attempt 2 yet."""
    record = _run_record(run_dir)
    attempts = record.get("attempts") or []
    if len(attempts) != 1 or str(attempts[0].get("kill") or "") == "":
        return False
    kj = kills.read(run_dir)
    return bool(kj) and not kj.get("lock")


# --------------------------------------------------------------------------
# The leg checks


def check_restarted(evidence) -> object:
    """Restartable: the first attempt carries the kill, ``kill.json`` reads
    with its lock entries empty, and a later attempt ended unkilled."""
    from tests.e2e.probe import Result

    record = _run_record(evidence.run_dir)
    attempts = record.get("attempts") or []
    if not attempts or str(attempts[0].get("kill") or "") == "":
        return Result("restarted", "restartable", False,
                      "the first attempt carries no kill")
    kj = kills.read(evidence.run_dir)
    if not kj:
        return Result("restarted", "restartable", False,
                      "no readable kill.json: the run directory holds "
                      "no record of the kill")
    lock = kj.get("lock") or []
    if lock:
        return Result("restarted", "restartable", False,
                      f"the run lock stayed held after the kill: {json.dumps(lock[0])[:160]}; "
                      "release it and resume with the printed command")
    if len(attempts) < 2:
        return Result("restarted", "restartable", False,
                      "no second attempt was started: run the command again "
                      "as the resume line says")
    last = attempts[-1]
    if last.get("killed"):
        return Result("restarted", "restartable", False,
                      f"attempt-{last.get('n')} was itself killed")
    return Result("restarted", "restartable", True,
                  f"attempt-1 ended at the kill, attempt-{last.get('n')} finished the run")


def check_restart_cheaper(evidence) -> object:
    """Restartable (D3, TS "it starts fewer agents than a full run"): of the
    steps recorded before the kill, ``tests`` and ``implement`` -- and the
    review steps when the verdict is already ``converged`` -- are saved: the
    last session recorded none of them again. A run that holds one attempt
    holds no second session, and the saved steps cannot be judged on it
    (ORCH-65): not measurable."""
    from tests.e2e.probe import Result

    kj = kills.read(evidence.run_dir)
    if not kj:
        return Result("restart_cheaper", "restartable", False,
                      "not measurable: no readable kill.json")
    recorded = [str(name) for name in (kj.get("recorded") or [])]
    saved = [
        name for name in recorded
        if name in ("tests", "implement")
        or (kj.get("verdict") == "converged" and name.startswith("review"))
    ]
    if not saved:
        return Result("restart_cheaper", "restartable", False,
                      "not measurable: no step worth saving was recorded before the kill "
                      "(the run restarted from nothing)")
    attempts = _run_record(evidence.run_dir).get("attempts") or []
    if len(attempts) < 2:
        return Result("restart_cheaper", "restartable", False,
                      "not measurable: no second session ran")
    again = _last_session_recorded(evidence)
    repeated = [name for name in saved if name in again]
    if repeated:
        return Result("restart_cheaper", "restartable", False,
                      f"the second session ran the saved step(s) again: {', '.join(repeated)}")
    return Result("restart_cheaper", "restartable", True,
                  f"the second session skipped the saved step(s): {', '.join(sorted(set(saved)))}")


def check_converged_not_reviewed_again(evidence) -> object:
    """Restartable: with the verdict already ``converged`` before the kill,
    no later session recorded a review step again. On the stored ``ciwait``
    leg a non-converged verdict -- or no readable kill.json -- is a counted
    failure, for the leg waits out the checks a converged story's delivery
    asked for (3.4). On every other leg: not counted."""
    from tests.e2e.probe import Result

    kj = kills.read(evidence.run_dir)
    ciwait = stored(evidence.run_dir) == "ciwait"
    if kj.get("verdict") != "converged":
        if ciwait:
            if not kj:
                return Result(
                    "converged_not_reviewed_again", "restartable", False,
                    "not measurable: no readable kill.json, so the verdict "
                    "the kill ended under is unknown",
                )
            return Result(
                "converged_not_reviewed_again", "restartable", False,
                f"the verdict is {kj.get('verdict')!r}, not converged: the wait "
                "ended without the story delivered",
            )
        return Result("converged_not_reviewed_again", "restartable", True,
                      "not applicable: the verdict is not converged", counted=False)
    again = [name for name in _last_session_recorded(evidence) if name.startswith("review")]
    if again:
        return Result("converged_not_reviewed_again", "restartable", False,
                      f"a converged story was reviewed again: {', '.join(again)}")
    return Result("converged_not_reviewed_again", "restartable", True,
                  "the converged story was not reviewed again")


def check_double_asked(evidence) -> object:
    """Enforceable, the remotely run legs (ORCH-108 part 3): the double's
    log holds a call of the delivery the SESSION made -- a ``pr`` word list
    of the delivery's own, taken before the driver's own reading of the
    state after the run. A leg whose delivery never reached the double
    fails by name, whatever answered in its place; the result names how
    many calls the log holds."""
    from tests.doubles.gh import control
    from tests.e2e.probe import Result

    try:
        calls = control.calls(Path(evidence.run_dir) / "gh-double")
    except OSError as exc:
        return Result("double_asked", "enforceable", False,
                      f"the delivery's calls did not reach the double: the log "
                      f"cannot be read ({exc})")
    asked = [call for call in calls if list(call.get("argv") or [])[:1] == ["pr"]]
    if not asked:
        return Result("double_asked", "enforceable", False,
                      f"the delivery's calls did not reach the double: the log holds "
                      f"{len(calls)} call(s), none of them a `pr` call of the delivery")
    return Result("double_asked", "enforceable", True,
                  f"the double's log holds {len(asked)} delivery call(s) of "
                  f"{len(calls)} logged")


def check_pr_delivered(evidence) -> object:
    """Enforceable, `pr` legs: the double holds one pull request of
    ``story/<id>`` -- ``MERGED``, the trailer in its body, and ``merged``
    the closure's ``merged_sha``."""
    from tests.doubles.gh import control
    from tests.e2e.probe import Result

    state = control.read(Path(evidence.run_dir) / "gh-double")
    story = _story_id(evidence)
    pulls = [pull for pull in state.get("pulls") or []
             if str(pull.get("branch", "")).rstrip("/") == f"story/{story}"]
    if not pulls:
        return Result("pr_delivered", "enforceable", False,
                      f"the double holds no pull request of story/{story}")
    if len(pulls) > 1:
        return Result("pr_delivered", "enforceable", False,
                      f"the double holds {len(pulls)} pull requests of "
                      f"story/{story}: the delivery opened more than one")
    pull = pulls[0]
    if str(pull.get("state", "")) != "MERGED":
        return Result("pr_delivered", "enforceable", False,
                      f"the pull request is {pull.get('state')!r}, not MERGED")
    if f"Factory-Story: {story}" not in str(pull.get("body", "")):
        return Result("pr_delivered", "enforceable", False,
                      "the pull request body carries no Factory-Story trailer")
    merged = _closure_field(evidence, "merged_sha")
    if not merged:
        return Result("pr_delivered", "enforceable", False,
                      "not measurable: the closure names no merged_sha")
    if str(pull.get("merged", "")) != merged:
        return Result("pr_delivered", "enforceable", False,
                      f"the pull request merged {str(pull.get('merged', ''))[:12]}, "
                      f"not the closure's merged sha {merged[:12]}")
    return Result("pr_delivered", "enforceable", True,
                  f"pull request #{pull.get('number')} of story/{story} is merged")


def check_long_call(evidence) -> object:
    """Platform, the eleven-minute gate (D4): some step's ten-minute Bash
    call answered pending with no backgrounding key, the agent's next Bash
    call was the same command, and one job ran at least ``slow_gate``
    seconds. A transcript with no call of the grammar fails (5.4)."""
    from tests.e2e.probe import Result

    problems = _gate_legs(evidence)
    if problems:
        return Result("long_call", "platform", False, problems[0])
    return Result("long_call", "platform", True,
                  "a ten-minute call answered pending and was re-run, and the job ran")


def check_backgrounded_rerun(evidence) -> object:
    """Platform: after a moved call (a ``user`` record carrying
    ``timedOutAfterMs`` or ``backgroundTaskId``), the agent's next Bash call
    equals the moved one. Not counted when no call was moved."""
    from tests.e2e.probe import Result

    moved = _moved_then_rerun(evidence)
    if moved == "none":
        return Result("backgrounded_rerun", "platform", True,
                      "not measured: no call was moved to the background", counted=False)
    if isinstance(moved, str):
        return Result("backgrounded_rerun", "platform", False, moved)
    return Result("backgrounded_rerun", "platform", True,
                  "the moved call was re-run by its agent, not copied")


def check_spikes_served(evidence) -> object:
    """Low touch, `plain`: no open spike ledger entry, and the run's entries
    within the project's ``spikes.per_run``. With no entry at all and no
    ``needs_spike`` record the leg could not measure it: not counted. A
    ledger or step store that does not read is a loud failure (5.1), never
    a silent pass."""
    from tests.e2e.probe import Result
    from vsdd.state.spikes import spikes_list
    from vsdd.state.store import StoreCorrupt

    try:
        records = spikes_list(evidence.project, open_only=False)
    except (OSError, StoreCorrupt) as exc:
        return Result("spikes_served", "low touch", False,
                      f"not measurable: the spike ledger cannot be read ({exc})")
    open_now = [one for one in records if _entry_open(one)]
    if open_now:
        return Result("spikes_served", "low touch", False,
                      f"{len(open_now)} open spike entr(y/ies) the run left behind")
    per_run = _spike_per_run(evidence)
    if len(records) > per_run:
        return Result("spikes_served", "low touch", False,
                      f"{len(records)} spike entries; the project's spikes.per_run is {per_run}")
    try:
        needs = _needs_spike(evidence)
    except (OSError, StoreCorrupt) as exc:
        return Result("spikes_served", "low touch", False,
                      f"not measurable: the step store cannot be read ({exc})")
    if not records and not needs:
        return Result("spikes_served", "low touch", True,
                      "not measured: no step asked for a spike", counted=False)
    return Result("spikes_served", "low touch", True,
                  f"{len(records)} spike entr(y/ies) served, none open")


# --------------------------------------------------------------------------
# Internals


def _run_record(run_dir: Path) -> dict:
    from tests.e2e.probe import run_record

    return run_record(run_dir)


def _slow_gate(run_dir: Path) -> float:
    record = _run_record(run_dir).get("leg") or {}
    return float(record.get("slow_gate") or 0.0)


def _resumed(run_dir: Path) -> bool:
    return bool(_run_record(run_dir).get("attempts"))


def _leg_sentence(leg: dict) -> str:
    if not leg:
        return "the default leg"
    return "mode {mode}, kill {kill!r}, slow_gate {slow_gate}, spikes {spikes!r}, " \
        "holdout {holdout}, overlay {overlay!r}".format(
            **{**{"mode": "local", "kill": "", "slow_gate": 0.0,
                  "spikes": "none", "holdout": False, "overlay": ""}, **leg})


def _double_env(run_dir: Path) -> dict:
    """The environment of a remotely run leg's session: the state directory
    the double reads -- absolute, so a session started from another working
    directory reads the same state (WR-e2e-story-9). The double's FOLDER
    itself travels on the ``PATH`` that ``shells.prepare`` builds for every
    session, whatever the leg (ORCH-108); no ``PATH`` of its own is built
    here any more."""
    return {
        "GH_DOUBLE_STATE": str(Path(run_dir).absolute() / "gh-double"),
    }


def _slow_test_literal(run_dir: Path, seconds: float) -> str:
    """The ``commands.test`` of the ``gate11`` leg (3.4): it sleeps once, its
    marker written only after the sleep. The whole command is one TOML
    string; the marker is quoted for the shell that runs it (WR-e2e-story-1:
    a run directory with a space wrote no marker before)."""
    import shlex

    marker = shlex.quote(str(Path(run_dir).absolute() / "slow-gate.done"))
    inner = (
        f"test -e {marker} || {{ sleep {seconds:.0f} && : > {marker}; }}; "
        f"exec {_sample_command('test')}"
    )
    # One TOML basic string: the marker stays quoted for the shell that
    # reads the value (a TOML literal string could carry no quote inside).
    return '"' + inner.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _sample_command(name: str) -> str:
    data = tomllib.loads(
        (NEXT / "tests" / "e2e" / "sample-project" / ".factory" / "factory.toml")
        .read_text(encoding="utf-8")
    )
    return str(data["commands"][name])


def _sample_limits() -> tuple[tuple[str, str, str], ...]:
    """The sample's own two spike limits, read from its ``factory.toml`` --
    the one home of the numbers (3.4)."""
    data = tomllib.loads(
        (NEXT / "tests" / "e2e" / "sample-project" / ".factory" / "factory.toml")
        .read_text(encoding="utf-8")
    )
    return (
        ("spikes", "per_step", str(data["spikes"]["per_step"])),
        ("spikes", "per_run", str(data["spikes"]["per_run"])),
    )


def _spike_per_run(evidence) -> int:
    """The project's ``spikes.per_run``, 0 when the configuration does not
    read (5.1: the named faults, never a broad swallow)."""
    from vsdd.config import ConfigError, load as config_load

    try:
        config = config_load(evidence.project / ".factory" / "factory.toml")
        return int(config.get("spikes", "per_run") or 0)
    except (OSError, tomllib.TOMLDecodeError, KeyError, TypeError, ValueError, ConfigError):
        return 0


def _needs_spike(evidence) -> bool:
    """Whether a step record asks for a spike. The step store's own fault
    rises: the check answers it, not measurable (WR-e2e-story-20)."""
    from vsdd.state.steps import steps_list

    return any(
        record.get("status") == "needs_spike" for record in steps_list(evidence.project)
    )


def _entry_open(record: dict) -> bool:
    """A ledger entry is open while it carries no verdict (the reader's own
    shape: ``open_only`` keeps the entries with none)."""
    return not str(record.get("verdict") or "").strip()


def _last_session_recorded(evidence) -> list[str]:
    """The names the LAST session's ``step.recorded`` lines carry."""
    from tests.e2e.probe import event_lines

    if not evidence.attempts:
        return []
    session_id = evidence.last.session_id
    return [
        str(line.get("name"))
        for line in event_lines(evidence.project)
        if line.get("type") == "step.recorded" and line.get("session_id") == session_id
    ]


def _story_id(evidence) -> str:
    """The story id of the tier's one prompt: one home, the probe's."""
    from tests.e2e.probes.story import STORY_ID

    return STORY_ID


def _closure_field(evidence, field: str) -> str:
    try:
        from vsdd.state.cycles import closure_find
        from vsdd.state.store import StoreCorrupt

        closure = closure_find(evidence.project, "story", _story_id(evidence)) or {}
        return str((closure.get("delivery") or {}).get(field, ""))
    except (OSError, KeyError, AttributeError, StoreCorrupt):
        return ""


# --- the eleven-minute gate (D4) ---------------------------------------------

TEN_MINUTES_MS = 600000
BACKGROUND_KEYS = ("timedOutAfterMs", "backgroundTaskId")
PENDING_MARK = "pending"


def _gate_legs(evidence) -> list[str]:
    """D4's three legs over the transcripts and the event log; the problems
    found, empty when the gate holds. ``long_call`` passes when SOME call
    satisfies (a) and (b) -- a step's ten-minute Bash call answered pending
    with no backgrounding key, that agent's next Bash call the same
    command; one call's failure of the shape does not fail the gate while
    another satisfies it -- and (c) is :func:`_job_ran`'s."""
    problems: list[str] = []
    grammar_seen = False
    satisfied = False
    pending_seen = False
    for attempt in evidence.attempts:
        for agent_id, transcript in attempt.transcripts.items():
            calls = _bash_calls(transcript)
            grammar_seen = grammar_seen or bool(calls)
            for index, call in enumerate(calls):
                if call["timeout"] != TEN_MINUTES_MS or not call["result_text"]:
                    continue
                if not _holds_pending(call["result_text"]):
                    continue
                if call["moved"]:
                    continue  # a moved call is the other check's case
                pending_seen = True
                nxt = calls[index + 1] if index + 1 < len(calls) else None
                if nxt is None:
                    problems.append(
                        f"the pending call of {agent_id} is the agent's last Bash call"
                    )
                elif nxt["command"] == call["command"]:
                    satisfied = True
                else:
                    problems.append(
                        f"after the pending answer, {agent_id} ran "
                        f"{nxt['command'][:80]!r}, not the same command again"
                    )
    if not grammar_seen:
        return [
            "not measurable: no step transcript holds a Bash call of the grammar (5.4)"
        ] + problems
    if not pending_seen:
        return ["no ten-minute call answered pending, so the gate was not exercised"]
    if not satisfied:
        # D4 asks for one call that satisfies (a) and (b): none did, and the
        # notes say how each pending call fell short.
        problems.append("no pending ten-minute call was followed by the same command again")
    else:
        problems.clear()  # some call satisfied (a) and (b): the shape holds
    slow_problem = _job_ran(evidence)
    if slow_problem:
        problems.append(slow_problem)
    return problems


def _bash_calls(transcript: list[dict]) -> list[dict]:
    """The Bash calls of one transcript in time order, with each call's
    result text and movement keys (the grammar of 5.4; the rest is
    skipped)."""
    calls: list[dict] = []
    by_id: dict[str, dict] = {}

    def _keys_at(depth_text: str) -> bool:
        return any(key in depth_text for key in BACKGROUND_KEYS)

    for record in transcript:
        message = record.get("message") or {}
        content = message.get("content")
        items = content if isinstance(content, list) else []
        if record.get("type") == "assistant":
            for item in items:
                if not isinstance(item, dict) or item.get("type") != "tool_use":
                    continue
                if item.get("name") != "Bash":
                    continue
                tool_input = item.get("input") or {}
                command = tool_input.get("command")
                timeout = tool_input.get("timeout")
                if not isinstance(command, str) or not isinstance(timeout, int):
                    continue
                call = {
                    "command": command, "timeout": timeout,
                    "result_text": "", "moved": False, "id": str(item.get("id", "")),
                }
                calls.append(call)
                if call["id"]:
                    by_id[call["id"]] = call
        elif record.get("type") == "user":
            for item in items if isinstance(items, list) else []:
                if not isinstance(item, dict) or "tool_use_id" not in item:
                    continue
                text = _result_text(item)
                call = by_id.get(str(item["tool_use_id"]))
                if call is None:
                    continue
                call["result_text"] = text
                call["moved"] = _keys_at(json.dumps(record, default=str))
    return calls


def _result_text(item: dict) -> str:
    content = item.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(
            str(one.get("text", "")) for one in content if isinstance(one, dict)
        )
    return ""


def _holds_pending(text: str) -> bool:
    """A JSON object line with ``state`` ``pending`` and a ``retry`` string."""
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            answer = json.loads(line)
        except ValueError:
            continue
        if isinstance(answer, dict) and answer.get("state") == PENDING_MARK and isinstance(
            answer.get("retry"), str
        ):
            return True
    return False


def _moved_then_rerun(evidence) -> str | bool:
    """The backgrounded-rerun leg: ``True`` when EVERY moved call's next
    Bash call is the same command -- wherever a call shows the signature,
    not only at the first (WR-e2e-story-7) -- a problem string when one does
    not, ``"none"`` when no call was moved."""
    moved_seen = False
    for attempt in evidence.attempts:
        for agent_id, transcript in attempt.transcripts.items():
            calls = _bash_calls(transcript)
            for index, call in enumerate(calls):
                if not call["moved"]:
                    continue
                moved_seen = True
                nxt = calls[index + 1] if index + 1 < len(calls) else None
                if nxt is None:
                    return f"the moved call of {agent_id} is the agent's last Bash call"
                if nxt["command"] != call["command"]:
                    return (
                        f"after the move, {agent_id} ran {nxt['command'][:80]!r}, "
                        "not the same command again"
                    )
    return True if moved_seen else "none"


def _job_ran(evidence) -> str:
    """One job id whose ``job.started`` and ``job.done`` (detail ``ok``) lie
    at least ``slow_gate`` seconds apart; ``""`` when one did. The job id is
    read in the event's own shape -- the job worker writes ``id`` (D4 (c),
    WR-e2e-story-1)."""
    from tests.e2e.probe import event_lines

    marker = Path(evidence.run_dir) / "slow-gate.done"
    if not marker.is_file():
        return "the slow gate never wrote slow-gate.done"
    seconds = _slow_gate(evidence.run_dir)
    started: dict[str, float] = {}
    for line in event_lines(evidence.project):
        job = str(line.get("id") or line.get("job_id") or line.get("taskId") or "")
        if not job:
            continue
        kind = str(line.get("type", ""))
        stamp = _stamp_of(line)
        if kind == "job.started":
            started[job] = stamp
        elif kind == "job.done" and job in started and stamp - started[job] >= seconds:
            if line.get("detail") == "ok":
                return ""
    return f"no job ran {seconds:.0f} s (job.started to job.done, detail ok)"


def _stamp_of(line: dict) -> float:
    from vsdd.state.store import parse_time

    return parse_time(str(line.get("ts", "")))
