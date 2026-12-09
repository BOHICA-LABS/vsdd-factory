"""The wave gate: every due check on the integration head as one job
(command gate-wave.md; plan gate-wave.md, package G6a).

``measure`` is the command's path: it settles, refuses, serves a passing
record and attaches the job. ``work`` is the worker's path: under the local
delivery lock it forces ``.worktrees/_integration`` to the head, runs the
check table (:mod:`vsdd.gates.treejob`), and writes the diff patch, the
evidence record and the wave closure's gate round. The command validates the
worker's object and answers in the ``wave-gate-data`` shape: 23 keys on every
path, empty where the path has nothing to say.

The check rows are ``CHECKS``, between the ``# >>> wave checks`` and
``# <<< wave checks`` markers: one line a row, in report order. They load
lazily, at measure time, so a row that does not load is a loud gate failure
(path H) and never an import error of the command. The three rows built here
are ``suite``, ``lint`` and ``build``; ``wave-checks`` adds ``mutation``,
``fidelity`` and ``ui`` after them.
"""

from __future__ import annotations

import dataclasses
import hashlib
import re
import time
from contextlib import contextmanager
from pathlib import Path

from ..cli.dispatch import empty_of
from ..state import worktrees as _worktrees
from ..state.gate_evidence import evidence_dir, evidence_read, evidence_write, patch_id
from ..state.store import (
    StoreCorrupt,
    StoreRefused,
    now as now_stamp,
    root_of,
)
from . import gatelib, treejob
from .baseline import signal_ended
from .junit import JUnitError, read_report
from .jobs import JobSpec, attach
from .treejob import Ran
from ..state.gitrun import GitError

__all__ = [
    "CHECKS",
    "DESIGN_CHECKS",
    "LOCK_WAIT",
    "ROUND_FINDINGS",
    "USAGE_ERRORS",
    "integration_is_ours",
    "measure",
    "result",
    "review_rounds",
    "sample",
    "work",
]

#: Seconds the worker waits for the local delivery lock (D4), on top of what
#: is left of the run-time limit.
LOCK_WAIT = 120

#: Findings stored in a failed round (P7).
ROUND_FINDINGS = 8

#: The command words of the job (D2: the key is command, subject, commit).
COMMAND_WORDS = "gate wave"

#: Errors a caller can cause; the command answers them with exit 2 (5.1 a).
#: A missing ``commands.test`` or report path is not here: it is path B,
#: exit 1, with the green gate's line (5.1 a). ``--repo `` opens the hub
#: refusals of a wrong or unknown member (M1, M6); ``at a hub needs
#: --repo`` is ``repo_needed`` (M3's form, wave-5 ORDER.md 9.5). A member
#: that is not cloned is ``member_missing`` (M4): 5.1 answers it, as every
#: member-state refusal, with exit 1 — the code the gates carry and the
#: command maps through :func:`hubgate.exit_code` (the widening's
#: WR-hub-gates-12); no text match of this table turns it into a usage
#: error.
USAGE_ERRORS = (
    "the configuration could not be loaded:",
    "the project layout is a hub",
    "--repo ",
    "at a hub needs --repo",
)

#: The check rows, one line a row, in report order (P2). Loaded by
#: ``_table()`` at measure time, never at import.
CHECKS = (
    # >>> wave checks
    ("suite", "vsdd.gates.gate_wave:_SUITE"),
    ("lint", "vsdd.gates.gate_wave:_LINT"),
    ("build", "vsdd.gates.gate_wave:_BUILD"),
    ("mutation", "vsdd.gates.checks.mutation:CHECK"),
    ("fidelity", "vsdd.gates.checks.fidelity:CHECK"),
    ("ui", "vsdd.gates.checks.ui:CHECK"),
    ("flags", "vsdd.flags.tree_checks:CHECK"),
    # <<< wave checks
)

#: The checks the design names for the wave, in report order: every name of
#: topics/gates.md, plus the flags check of decision D31. A name with no row
#: is reported ``not built yet`` in ``metrics.skipped``.
DESIGN_CHECKS = ("suite", "lint", "build", "mutation", "fidelity", "ui", "flags")


def _table():
    """The loaded check table: the rows of ``CHECKS``, read afresh, so a
    broken row raises :class:`treejob.TreeJobError` here — a loud path H at
    measure time — and not at the import of this module."""
    return treejob.load(CHECKS)


# ---------------------------------------------------------------------------
# The result shapes (plan 3.2): one builder, A to C and E to H.


def result(subject: str = "", **fields) -> dict:
    """A wave-gate answer: the 23 required keys of ``wave-gate-data``, empty
    where the path names nothing, overruled by ``fields``. ``error`` and
    ``failures`` name each other when only one is given."""
    out = empty_of("wave-gate-data")
    out["gate"] = "wave"
    out["subject"] = subject
    out.update(fields)
    out["failures"] = gatelib.capped_failures(out["failures"])
    if out["error"] and not out["failures"]:
        out["failures"] = [out["error"]]
    if out["failures"] and not out["error"]:
        out["error"] = out["failures"][0]
    return out


def _not_attempted(subject: str, error: str, sha: str = "") -> dict:
    return result(
        subject,
        ok=False,
        passed=False,
        sha=sha,
        error=error,
        failures=[error],
        metrics={},
    )


class _Refused(Exception):
    """A not-attempted answer under construction (path B); the object rides
    out of ``measure`` as its ``output``."""

    def __init__(self, output: dict):
        super().__init__(str(output.get("error", "")))
        self.output = output


# ---------------------------------------------------------------------------
# measure: the command's path (plan 3.1).


def measure(
    project,
    subject: str,
    run: str,
    *,
    wait=None,
    retry: str = "",
    settle: bool = False,
    session_id=None,
    repo: str = "",
) -> dict:
    """The one path to a wave result: refuse what a caller causes (path B),
    move waiting stories when ``settle``, answer ``pending`` without
    measuring (path C), serve a passing record at the head (path F) and
    otherwise attach the gate's job (path D, then the worker's E, G or H).
    At a hub ``repo`` names the member (the widening's hub-gates): the part
    is measured in the member's integration worktree and recorded under D1's
    subject ``W-NN.<repo>``. Raises for nothing a caller causes."""
    root = root_of(project)
    try:
        return _measure(root, subject, run, wait=wait, retry=retry, settle=settle,
                        session_id=session_id, repo=str(repo or ""))
    except _Refused as exc:
        return exc.output


def _measure(root, subject, run, *, wait, retry, settle, session_id, repo="") -> dict:
    # the configuration is read first, with the base's refusal (the
    # widening's WR-hub-gates-7): the site reads no second one
    config = _configuration(root, subject)
    site = _site_of(root, run, repo, subject, config=config)
    if site.name:
        config = site.config  # the member's view governs the measurement (D3)
    part = _part_subject(subject, site)
    cycle = _run_cycle(root, part, run)
    _check_wave(root, cycle, subject)
    _require_commands(config, part)
    moved = _settle(root, cycle, subject, settle)
    pending = _pending(root, cycle, subject, repo=site.name)
    if pending:
        elsewhere = _elsewhere(root, cycle, pending)
        held = {str(one.get("story", "")): one for one in elsewhere}
        names = [
            (f"{one} (held by {held[one]['holder']})"
             if str(held[one]["holder"])
             # a claim whose file does not read: the holder's id is its
             # clone's alone, and an empty name names nobody (WR-3)
             else f"{one} (held by a claim that does not read)")
            if one in held else one
            for one in pending
        ]
        error = "stories not yet delivered: " + ", ".join(names)
        metrics = {"moved": moved}
        if elsewhere:
            metrics["elsewhere"] = elsewhere
        return result(
            part,
            ok=True,
            passed=False,
            error=error,
            failures=[error],
            pending=pending,
            metrics=metrics,
        )
    branch, head = _target(root, config, part, site)
    base = _wave_base(root, cycle, subject, head, part=part, site=site)
    git_at = site.git if (site is not None and site.name) else None
    hand = hand_of(
        root, run, cycle=cycle, branch=branch, head=head,
        before=subject, evidence=part, workflow="wave", subject=part,
        refusal=lambda part_, error: _Refused(
            _not_attempted(part_, error, sha=head)),
        git_at=git_at, member=site.name,
    )
    try:
        _table()  # a broken row is path H here, before anything is measured
        cached = _cached(root, cycle, part, run, head, base, moved)
    except treejob.TreeJobError as exc:  # a broken row: path H (5.1 h)
        raise _Refused(_not_attempted(part, str(exc), sha=head))
    if cached is not None:
        return hand_stamp(hand, cached)
    spec = JobSpec(
        command=COMMAND_WORDS,
        subject=part,
        commit=head,
        work="vsdd.gates.gate_wave:work",
        args={
            "wave": subject,
            "part": part,
            "cycle": cycle,
            "run": run,
            "head": head,
            "base": base,
            "branch": branch,
            "moved": moved,
            "repo": site.name,
        },
        error_shape={"gate": "wave"},
        session_id=session_id,
    )
    if not retry:
        retry = f"vsdd {COMMAND_WORDS} --wave {subject} --run {run}"
    try:
        outcome = attach(root, spec, wait=wait, retry=retry)
    except ValueError as exc:  # a malformed spec: nothing written (5.1 f)
        raise _Refused(_not_attempted(part, f"the gate job cannot start: {exc}", sha=head))
    if outcome.pending:
        return dict(outcome.output)
    output = gatelib.serve_own_run(root, spec, outcome.output, run, wait=wait, retry=retry)
    if isinstance(output, dict) and output.get("state") == "pending":
        return dict(output)
    if isinstance(output, dict) and output.get("ok") is False and "passed" not in output:
        # A job-layer failure (limit, crash, lost twice): the gate shape (H).
        error = str(output.get("error", "the gate job failed"))
        raise _Refused(_not_attempted(part, error, sha=head))
    return hand_stamp(hand, _finish(root, cycle, part, run, head, output))


@dataclasses.dataclass(frozen=True)
class HandListing:
    """The hand commits of one gate's range (plan
    widen/wave-6/hand-commits.md 3.3, H1): the listing's state and range
    with the whole entry of each listed commit, patch included."""

    state: str
    error: str
    start: str
    head: str
    entries: tuple
    more: int


def hand_of(root, run: str, *, cycle: str, branch: str, head: str,
            before: str, evidence: str, workflow: str, subject: str,
            refusal, git_at=None, member: str = "") -> HandListing:
    """The hand commits one gate measures, both gates' one home (3.3, H1
    and H2; the widening's review WR-hand-commits-8). ``HC.listing`` with
    ``before`` the wave — the range's start is the last closed wave's done
    round before it, else the baseline's head, else the stories' base — or
    ``""`` for a release: the range starts at the last closed wave's
    highest done round, else the baseline's head, else the stories' base;
    and the patches written beside ``evidence`` — the subject's evidence
    folder, whose records stay at ``root`` while the git reads run in
    ``git_at`` (a member's own repository at a hub). ``member`` narrows the
    start's base to that member's stories at a hub part. A range that is
    ``rewritten`` or ``unmeasured`` is refused for the run — noted first,
    then the gate's ``_Refused`` through ``refusal`` — as is a listed
    commit whose entry cannot be read (5.1). A note the run carries from an
    earlier refused call of this subject is withdrawn here: once the
    subject's listing measures, the record's error is emptied by the same
    rename, so the run's checkpoint opens no blocked decision (3.3, RT P3);
    another subject's note stands."""
    from ..state import handcommits as HC

    listing = HC.listing(root, cycle, branch=branch, head=head,
                         before=before, evidence=evidence, git_at=git_at,
                         member=member)
    if listing.state in ("rewritten", "unmeasured"):
        HC.refuse(root, run, workflow, subject, listing.error)
        raise refusal(subject, listing.error)
    try:
        entries = tuple(
            HC.entry(root, one["commit"], evidence=evidence, git_at=git_at)
            for one in listing.commits
        )
    except HC.EDGES as exc:
        HC.refuse(root, run, workflow, subject, str(exc))
        raise refusal(subject, str(exc))
    if HC.refused(root, run, subject=subject):
        HC.refuse(root, run, workflow, subject, "")
    return HandListing(state=listing.state, error=listing.error,
                       start=listing.start, head=listing.head,
                       entries=entries, more=listing.more)


def hand_stamp(hand: HandListing, output: dict) -> dict:
    """The three metrics keys on a measured answer (3.3): the entries,
    the range's start and the count beyond the fifty listed — ``[]``, ``""``
    and 0 where the answer is the ``off`` state's. A result that did not
    pass and lists commits gains T6's line beside its failures, cut at
    400: the line is inserted second, inside the one cap, and a tail the
    answer's earlier cap hid is counted again — the line is never lost at
    the cap, and no ``and <n> more`` line stands twice. Only a dict with
    ``ok`` true and a ``metrics`` dict is changed: the other paths keep
    their bytes."""
    if not isinstance(output, dict) or output.get("ok") is not True:
        return output
    metrics = output.get("metrics")
    if not isinstance(metrics, dict):
        return output
    listed = hand.state == "listed"
    metrics["hand_commits"] = list(hand.entries) if listed else []
    metrics["hand_start"] = hand.start if listed else ""
    metrics["hand_more"] = hand.more if listed else 0
    if output.get("passed") is False and listed and hand.entries:
        line = "hand commits in {}..{}: {}".format(
            hand.start[:12], hand.head[:12],
            ", ".join("{} ({})".format(one["commit"][:12], one["author"])
                      for one in hand.entries),
        )[:400]
        failures = [str(one) for one in (output.get("failures") or [])]
        if not any(one.startswith("hand commits in ") for one in failures):
            # One cap: the tail an earlier cap hid (an ``and <n> more``
            # line) is stripped and counted again over the inserted line,
            # as _measured's H9 insertion is, built from the uncapped
            # failures.
            hidden = 0
            if failures:
                found = _MORE_LINE.fullmatch(failures[-1])
                if found:
                    hidden = int(found.group(1))
                    failures = failures[:-1]
            built = failures[:1] + [line] + failures[1:]
            if len(built) > gatelib.FAILURES_MAX - 1:
                hidden += len(built) - (gatelib.FAILURES_MAX - 1)
                built = built[:gatelib.FAILURES_MAX - 1]
            if hidden:
                built.append(f"and {hidden} more")
            output["failures"] = built
    return output


#: T6's tail line of :func:`capped_failures`, read for its count.
_MORE_LINE = re.compile(r"^and (\d+) more$")


def _part_repo(subject: str) -> str:
    """The site's name of the part subject (RESOLUTIONS-hub.md P8): the
    ``W-NN.<repo>`` tail — the member the fix story belongs to; ``""`` in a
    single project, where the frontmatter carries no ``repo`` line."""
    from ..hub import split_subject

    return split_subject(subject)[1]


def _finish(root, cycle, subject, run, head, output: dict) -> dict:
    """The command's part of a measured result (D1): it admits the fix units
    and draws the rotation, with the calling run — a worker that outlives its
    run admits nothing."""
    if not isinstance(output, dict) or "metrics" not in output:
        return output
    check_of = _check_carried(output)  # the private map, stripped either way
    checks = _table()
    metrics = output.get("metrics") or {}
    if output.get("passed") is True and metrics.get("cached") is not True:
        holdout, batches = _rotation(root, cycle, subject, head,
                                     int(metrics.get("round", 0)), part=subject)
        output["holdout"] = holdout
        output["holdout_batches"] = batches
        _store_holdout(root, cycle, subject, run, head, holdout, len(batches))
        return output
    if output.get("passed") is False and "findings" in output:
        groups = _fix_groups_of(checks, output, check_of)
        stories = [str(one.get("id", "")) for one in output.get("stories") or []]
        criticality = _highest_criticality(root, stories)
        from . import fixstories

        fix_units, lines = fixstories.fix_units(
            root, cycle=cycle, run=run, origin=subject, groups=groups,
            criticality=criticality, repo=_part_repo(subject))
        output["fix_units"] = fix_units
        if lines:
            output["failures"] = list(output.get("failures") or []) + lines
        holdout = dict(output.get("holdout") or {"seed": "", "contracts": {}})
        _store_holdout(root, cycle, subject, run, head, holdout,
                       len(output.get("holdout_batches") or []))
    return output


def _store_holdout(root, cycle: str, subject: str, run: str, head: str,
                   holdout: dict, batches: int) -> None:
    """The command's round write, answered as path H when the store refuses
    it (5.1 h): the gate shape with the reason, never a crash out of
    ``measure``."""
    with _round_refused_is_h(subject, head):
        _round_holdout_write(root, cycle, subject, run, head, holdout, batches)


@contextmanager
def _round_refused_is_h(subject: str, head: str):
    """One home of the round write's refusal on the command's paths (5.1 h,
    WR-gate-wave-7): the holdout write beside a measured round and the cached
    path's round are answered as path H — the gate shape with the reason,
    never a crash out of ``measure``. The worker answers the same line by
    returning it (``_measured``): the job layer, not ``measure``, awaits it."""
    try:
        yield
    except StoreRefused as exc:
        raise _Refused(_not_attempted(
            subject, f"the wave round was refused: {exc.code}", sha=head)) from exc


def _check_carried(output: dict) -> dict:
    """The finding key to check name map the worker carried beside the
    result, stripped from the served object."""
    check_of = output.pop("_check_of", None)
    return check_of if isinstance(check_of, dict) else {}


def _fix_groups_of(checks, output: dict, check_of: dict | None = None) -> dict:
    """The fix groups of a failed result: a group a ``fix_group``, its
    findings the ones of its failing checks (D8). The check name comes from
    the worker's carried map alone (C1-5: one home for the tie, no reader
    parses the key, whose tail a long path cuts); each finding of a group
    carries its check on the private ``_check`` field, which the story's
    body reads."""
    failed = {
        name
        for name, row in (output.get("metrics") or {}).get("checks", {}).items()
        if not row.get("passed", True)
    }
    group_of = {one.name: (one.fix_group or one.name) for one in checks}
    groups: dict[str, list[dict]] = {}
    for finding in output.get("findings") or []:
        check = (check_of or {}).get(str(finding.get("key", "")))
        if check is None or check not in failed:
            continue
        groups.setdefault(group_of.get(check, check), []).append(dict(finding, _check=check))
    return groups


def _configuration(root, subject: str):
    from ..config import ConfigError, load

    try:
        return load(root / ".factory" / "factory.toml")
    except ConfigError as exc:
        raise _Refused(_not_attempted(subject, f"the configuration could not be loaded: {exc}"))


def _site_of(root, run: str, repo: str, subject: str, config=None):
    """The site the run measures (the widening's hub-gates): the named
    member, else the run's repository, else the hub level. At a hub with
    neither, the ``repo_needed`` text names the command and the members
    (wave-5 ORDER.md 9.5); a wrong or unknown ``--repo`` and a single
    project's ``--repo`` are the M1 and M6 refusals. The refusal's hub code
    rides on the result under the private ``_hub`` key, for the command's
    exit mapping (the widening's WR-hub-gates-12). The resolution and its
    translation are :func:`hubgate.site_or_refusal`'s, one home beside the
    sweep gate's (the widening's WR-hub-gates-18)."""
    from . import hubgate

    try:
        site, refusal = hubgate.site_or_refusal(root, run, repo, COMMAND_WORDS,
                                                config=config)
    except StoreRefused as exc:
        # At a hub without --repo the site resolution reads the run itself
        # (hubgate.sites' run_require): its refusal is the run's answer, the
        # same sentence _run_cycle answers, not the dispatcher's internal
        # error (ORCH-1294). The site reads nothing else of the store, so no
        # other refusal of the store is swallowed here.
        raise _Refused(_not_attempted(subject, f"the run cannot be used: {exc}"))
    if refusal is not None:
        message, code = refusal
        raise _Refused(hubgate.carry(_not_attempted(subject, message), code))
    return site


def _part_subject(subject: str, site) -> str:
    """D1's subject of a wave's part: ``W-NN.<repo>`` at a member, the wave
    id at the hub level and in a single project."""
    if not site.name:
        return subject
    from ..hub import unit_subject

    return unit_subject(subject, site.name)


def _run_cycle(root, subject: str, run: str) -> str:
    from ..state.runs import run_require
    from ..state.store import StoreRefused

    try:
        record = run_require(root, run)
    except StoreRefused as exc:
        raise _Refused(_not_attempted(subject, f"the run cannot be used: {exc}"))
    return str(record.get("cycle", ""))


def _plan_closure(root, cycle: str, wave: str) -> dict:
    from ..state.cycles import closure_path, closure_read

    path = closure_path(root, cycle, "plan", "")
    try:
        record = closure_read(root, cycle, "plan", "")
    except StoreCorrupt as exc:
        raise _Refused(_not_attempted(wave, f"the plan closure {path.name} does not load: {exc}"))
    if record is None:
        raise _Refused(_not_attempted(wave, f"the plan closure {path.name} is absent"))
    return record


def _members_of(root, cycle: str, wave: str) -> list[str]:
    plan = _plan_closure(root, cycle, wave)
    waves = plan.get("waves")
    if not isinstance(waves, dict) or wave not in waves:
        raise _Refused(_not_attempted(
            wave, f"the plan closure of {cycle} places no wave {wave!r} "
            f"({closure_name(cycle, 'plan')} has no such key)"))
    members = waves[wave]
    if not isinstance(members, list):
        raise _Refused(_not_attempted(
            wave, f"the plan closure of {cycle} places no wave {wave!r} "
            f"({closure_name(cycle, 'plan')} has no such key)"))
    return [str(one) for one in members]


def closure_name(cycle: str, workflow: str, subject: str = "") -> str:
    """The state-relative name of a closure record, for refusals that name it.
    Built from the cycles module's own layout (one home)."""
    from ..state.cycles import closure_path

    return str(closure_path(Path(""), cycle, workflow, subject))


def _check_wave(root, cycle: str, wave: str) -> None:
    from ..state.admission import open_wave
    from ..state.cycles import closure_read

    _members_of(root, cycle, wave)
    record = closure_read(root, cycle, "wave", wave) or {}
    if record.get("state", "open") == "closed":
        raise _Refused(_not_attempted(wave, f"the wave {wave} is closed"))
    open_name = open_wave(root, cycle)
    if open_name != wave:
        raise _Refused(_not_attempted(
            wave, f"the wave {wave} is not open"
            + (f" (the open wave is {open_name})" if open_name else " (every wave is closed)")))


def _require_commands(config, subject: str) -> None:
    if not config.command("test"):
        raise _Refused(_not_attempted(subject, "commands.test is not configured; the gate cannot measure"))
    if not gatelib.report_relative(config):
        raise _Refused(_not_attempted(subject, "commands.test_report must be junit:<path inside the worktree>"))


def _waiting_on_a_person(root, cycle: str, story: str) -> bool:
    from ..state.story_unit import unit_decisions

    blocking = unit_decisions(root, cycle, story)["blocking"]
    return blocking is not None and blocking.get("status") == "open"


def _descoped(root, cycle: str, story: str) -> bool:
    """Whether the story's closure of the cycle says ``descoped`` (the
    survey's descope, D2). The read may raise StoreCorrupt for a closure
    that does not parse; _pending's position read of the same closure
    raises it first, so the gate answers the dispatcher's internal error
    that names the path (exit 2), nothing measured, and this reader needs
    no answer of its own."""
    from ..state.cycles import closure_read

    closure = closure_read(root, cycle, "story", story)
    return bool((closure or {}).get("descoped"))


def _dependency_map(root, cycle: str, wave: str, members: list[str]) -> dict[str, list[str]]:
    """``{story: [stories of the wave it depends on, transitively]}`` from the
    story files' ``depends_on`` (D10). A member whose file does not load is
    refused, never silently without its edges (5.1 c)."""
    from ..state.artifacts import ArtifactError, load_artifact

    direct: dict[str, list[str]] = {}
    for story in members:
        deps: list[str] = []
        try:
            meta = load_artifact(root, story).frontmatter
            for ref in meta.get("depends_on") or []:
                text = str(getattr(ref, "id", ref))
                if text in members:
                    deps.append(text)
        except ArtifactError as exc:
            raise _Refused(_not_attempted(wave, f"the story {story} does not load: {exc}"))
        direct[story] = deps
    transitive: dict[str, list[str]] = {}
    for story in members:
        seen: set[str] = set()
        stack = list(direct.get(story, ()))
        while stack:
            one = stack.pop()
            if one in seen or one == story:
                continue
            seen.add(one)
            stack.extend(direct.get(one, ()))
        transitive[story] = sorted(seen)
    return transitive


def _settle(root, cycle: str, wave: str, settle: bool) -> list[str]:
    """With ``--settle``: the stories that wait on a person move to the next
    wave, with the undelivered stories that depend on them, unless a
    delivered story of the wave depends on them (D10). Answers the moved ids.
    A delivered story never moves, whatever its decisions say."""
    if not settle:
        return []
    from ..state.artifacts import ArtifactError
    from ..state.story_unit import position

    members = _members_of(root, cycle, wave)
    delivered: list[str] = []
    for story in members:
        try:
            if position(root, cycle, story) == "delivered":
                delivered.append(story)
        except ArtifactError as exc:
            raise _Refused(_not_attempted(wave, f"the story {story} does not load: {exc}"))
    undelivered = [one for one in members if one not in delivered]
    # no story another clone holds moves with --settle (T-WAVE, B1): not as
    # a waiting story and not as a dependent of one
    held = {str(one.get("story", "")) for one in _elsewhere(root, cycle, members)}
    # only an undelivered story waits: a delivered one stays where it is
    waiting = [one for one in undelivered
               if one not in held and _waiting_on_a_person(root, cycle, one)]
    if not waiting:
        return []
    transitive = _dependency_map(root, cycle, wave, members)
    movers: list[str] = []
    for story in waiting:
        dependents = [one for one in members if story in transitive.get(one, ())]
        if any(one in delivered or one in held for one in dependents):
            continue  # a delivered story depends on it: all stay
        movers.append(story)
        movers.extend(one for one in dependents
                      if one in undelivered and one not in held)
    movers = sorted(set(movers))
    if not movers:
        return []
    try:
        from .schedule import move_stories

        move_stories(root, cycle, wave, movers)
    except Exception as exc:  # N1 missing, or it refused (5.1 d)
        raise _Refused(_not_attempted(wave, f"the schedule is not built: {exc}"))
    return movers


def _elsewhere(root, cycle: str, pending) -> list:
    """The held stories of ``pending`` (B2, T-WAVE): ``[{story, holder,
    at}]``, one entry for every story the claim state reads ``elsewhere``
    — the claim held by another clone, or its file unreadable — as the
    survey's list reads them. A story this clone holds reads ``here``; a
    claim no clone holds reads ``free``; the list is empty unless team use
    is on."""
    from ..state import claims

    held: list = []
    for story in pending:
        if claims.state_of(root, cycle, story) != "elsewhere":
            continue
        claim = claims.read(root, cycle, f"story.{story}") or {}
        holder = dict(claim.get("holder") or {})
        held.append({"story": story, "holder": str(holder.get("clone", "") or ""),
                     "at": str(claim.get("at", ""))})
    return held


def _pending(root, cycle: str, wave: str, repo: str = "") -> list[str]:
    """Every member left whose position is not ``delivered`` (D10); at a
    member, that member's stories alone (the widening's WR-hub-gates-5)."""
    from ..state.artifacts import ArtifactError
    from ..state.story_unit import position

    answer = []
    for one in _member_filter(root, _members_of(root, cycle, wave), repo, wave):
        try:
            state = position(root, cycle, one)
        except ArtifactError as exc:
            raise _Refused(_not_attempted(wave, f"the story {one} does not load: {exc}"))
        if state != "delivered" and not _descoped(root, cycle, one):
            answer.append(one)
    return answer


def _member_filter(root, members: list[str], repo: str, wave: str) -> list[str]:
    """The stories of the wave a measurement judges (the widening's
    WR-hub-gates-5): at a member only that member's stories — the hub level
    and the single project keep every story. A story file that does not
    load is refused, never silently without its repo."""
    if not repo:
        return members
    from ..state.artifacts import ArtifactError

    kept = []
    for one in members:
        try:
            name = _story_repo(root, one)
        except ArtifactError as exc:
            raise _Refused(_not_attempted(wave, f"the story {one} does not load: {exc}"))
        if name == repo:
            kept.append(one)
    return kept


def _target(root, config, subject: str, site=None) -> tuple[str, str]:
    if site is not None and site.name:
        # a member's branch tip is read in the member's own repository (F2);
        # a git fault is a refusal, not a crash (the widening's
        # WR-hub-gates-18)
        from ..state.gitrun import GitError
        from . import hubgate

        try:
            return site.branch, hubgate.member_head(site)
        except GitError as exc:
            raise _Refused(_not_attempted(subject, str(exc)))
    try:
        return _worktrees.target_head(root, config)
    except _worktrees.WorktreeError as exc:
        raise _Refused(_not_attempted(subject, str(exc)))


def _wave_base(root, cycle: str, wave: str, head: str, part=None, site=None) -> str:
    """The wave's base (plan 3.5): the stored one; else the ``delivery.base``
    of the wave's stories that is an ancestor of all the others; with no
    story, the head. At a member (the widening's hub-gates) only that
    member's stories count, and the ancestry is read in the member's own
    repository (F2); the base read is the part's own closure's."""
    from ..state.cycles import closure_read

    part = part or wave
    wave_closure = closure_read(root, cycle, "wave", part) or {}
    stored = (wave_closure.get("delivery") or {}).get("base", "")
    git_at = site.git if (site is not None and site.name) else root
    at_member = site is not None and bool(site.name)
    stories = _member_filter(root, _members_of(root, cycle, wave),
                             site.name if site is not None else "", part)
    from ..state.gitrun import GitError

    try:
        if stored:
            base = stored
        else:
            bases = []
            for story in stories:
                closure = closure_read(root, cycle, "story", story) or {}
                value = (closure.get("delivery") or {}).get("base", "")
                if value:
                    bases.append(value)
            unique = sorted(set(bases))
            if not unique:
                return head
            base = ""
            for candidate in unique:
                if all(
                    one == candidate or _ancestor(git_at, candidate, one, at_member)
                    for one in unique
                ):
                    base = candidate
                    break
            if not base:
                raise _Refused(_not_attempted(
                    part, "no base of the wave's stories is an ancestor of the others: "
                    + ", ".join(one[:12] for one in unique)))
        if not _ancestor(git_at, base, head, at_member):
            raise _Refused(_not_attempted(
                part, f"the head {head[:12]} is not a descendant of the base {base[:12]}"))
        return base
    except GitError as exc:  # a git fault is a refusal, never a False (WR-hub-gates-18)
        raise _Refused(_not_attempted(part, str(exc)))


def _ancestor(git_at, a: str, b: str, member: bool = False) -> bool:
    """``is_ancestor`` in the repository the commits belong to: a member's
    commit is an invalid reference in the hub's own repository (F2), so at a
    member the read is :func:`hubgate.is_ancestor`, whose ``GitError`` rises
    to the caller's refusal — no broad except reads a fault as ``False``
    (the widening's WR-hub-gates-18). In a single project the read is the
    base's :func:`vsdd.state.worktrees.is_ancestor`, which answers a git
    fault with ``False`` (the widening's WR-hub-gates-C1-1)."""
    if member:
        from . import hubgate

        return hubgate.is_ancestor(git_at, a, b)
    from ..state import worktrees as _wt

    return _wt.is_ancestor(git_at, a, b)


def _story_repo(root, story: str) -> str:
    """The story's ``repo`` frontmatter; ``""`` without one. An unreadable
    story file raises: the caller refuses, and no filter drops a story
    silently (the widening's WR-hub-gates-18)."""
    from ..state.artifacts import load_artifact

    return str(load_artifact(root, story).frontmatter.get("repo", "") or "")


def _cached(root, cycle: str, wave: str, run: str, head: str, base: str, moved) -> dict | None:
    """A passing record at the head whose table is today's (D2, path F): the
    round written first when this run has none at the head. ``wave`` is the
    part's subject: the record read, the served subject and the round are
    the part's (D1); only the plan's story list reads the plain wave id."""
    from ..hub import split_subject

    plain, _repo = split_subject(wave)
    record = evidence_read(root, wave, "wave", head)
    if record is None or not record.get("passed"):
        return None
    table = record.get("table") or []
    names = [one.name for one in _table()]
    if sorted(str(one) for one in table) != sorted(names):
        return None
    stories = _delivered_units(root, cycle, plain, repo=_repo)
    needs = _needs_of(root, [one["id"] for one in stories])
    metrics_checks = dict(record.get("checks") or {})
    stored_skipped = dict(record.get("skipped") or {})
    skipped = {**stored_skipped, **_not_built(metrics_checks, stored_skipped)}
    # the served answer carries the moved stories of the call that started
    # the job, kept in the record (ORCH-581), with this poll's own moves
    # beside them; a record written without the list falls back to the
    # poll's own
    stored_moved = [str(one) for one in (record.get("moved") or [])]
    moved_all = list(dict.fromkeys([*stored_moved, *(moved or [])]))
    output = result(
        wave,
        ok=True,
        passed=True,
        sha=str(record.get("sha", head)),
        evidence=gatelib.record_path(root, wave, "wave", head),
        diff_patch=str(record.get("diff_patch", "") or ""),
        test_output=str(evidence_dir(root, wave) / f"wave.{str(head)[:12]}.log"),
        worktree=str(_worktrees.integration_path(root, repo=_repo)),
        base=str(record.get("base", "") or base),
        flaky=list(record.get("flaky") or []),
        stories=stories,
        needs=needs,
        holdout_batches=[],
        holdout={"seed": "", "contracts": {}},
        metrics={
            "checks": metrics_checks,
            "skipped": skipped,
            "round": 0,
            "seconds": 0.0,
            "baseline": "",
            "moved": moved_all,
            "cached": True,
        },
    )
    # Path F refuses loud, like path E, when the sample cannot be drawn
    # (5.1 d): a served record is not served mute. The rotation is drawn
    # first, so the round and its holdout go into the closure under one
    # closure_update and one trim (P7).
    holdout, batches = _rotation(root, cycle, plain, head, 0, part=wave)
    output["holdout"] = holdout
    output["holdout_batches"] = batches
    with _round_refused_is_h(wave, head):  # path F refuses loud, like path E
        output["metrics"]["round"] = _round_write(
            root, cycle, wave, run, head, "done", [one["id"] for one in stories],
            [], needs, [], list(record.get("flaky") or []),
            str(record.get("base", "") or base), "", 0.0,
            holdout=holdout, batches=len(batches))
    return output


# ---------------------------------------------------------------------------
# The worker (plan 3.1 items 10, 3.3-3.5, D4, D6, D7, D9, D12).


def work(ctx) -> dict:
    """The worker's body: measure the check table under the local delivery
    lock and record it (D1: the worker measures and records). ``StoreBusy``
    is answered only when it is the delivery lock that is busy; a busy
    ``flush.lock`` inside the measurement is the job layer's error. The lock,
    the proof of ``.worktrees/_integration`` and the forcing to the head are
    the shared home's (:func:`gatelib.integration_under_lock`), with the
    stale-tree drop carried as its ``prepare`` step (GR-5)."""
    subject = str(ctx.args.get("wave", ""))
    head = str(ctx.args.get("head", ""))
    try:
        wait = min(max(ctx.remaining(), 0.0), LOCK_WAIT)
    except AttributeError:
        wait = LOCK_WAIT
    with gatelib.integration_under_lock(
        ctx.root, head, wait=wait, repo=str(ctx.args.get("repo", "")),
        prepare=lambda: _drop_stale_trees(ctx.root, ctx.key),
    ) as (_tree, refused):
        if refused:
            return _not_attempted(subject, refused, sha=head)
        return _measured(ctx)


def _measured(ctx) -> dict:
    root, args = ctx.root, ctx.args
    subject = str(args.get("part") or args["wave"])
    head, base = str(args["head"]), str(args["base"])
    cycle, run = str(args["cycle"]), str(args["run"])
    repo = str(args.get("repo", ""))
    from ..config import load

    config = load(root / ".factory" / "factory.toml")
    tree = None
    if repo:
        # a member's part: the member's view governs and the tree is the
        # member's own integration worktree (D3). The member's path is the
        # one integration_path reads — at a hub the hub level names no
        # integration worktree of its own (the widening's F2).
        from ..state import hub as SH

        site = SH.site(root, repo)
        config = site.config
        tree = _worktrees.integration_path(root, repo)
    else:
        tree = _worktrees.integration_path(root)
    started = time.monotonic()
    try:
        checks = _table()
    except treejob.TreeJobError as exc:
        return _not_attempted(subject, str(exc), sha=head)
    stories = _delivered_units(root, cycle, str(args["wave"]), repo=repo)
    needs = _needs_of(root, [one["id"] for one in stories])
    scope = treejob.Scope(
        root=root,
        gate="wave",
        subject=subject,
        cycle=cycle,
        base=base,
        head=head,
        tree=tree,
        config=config,
        stories=stories,
        key=ctx.key,
        repo=repo,
    )
    scope.run = treejob._runner(ctx, scope)  # the baseline reference runs one
    _prime_baseline(ctx, scope)  # command in the shared tree before the lanes (P3)
    measured = treejob.run_checks(ctx, scope, checks)
    passed = measured.passed
    findings = _findings_of(scope, measured, run)
    seconds = round(time.monotonic() - started, 3)
    try:
        diff_patch = _write_patch(root, subject, base, head, tree)
    except GitError as exc:  # a refused patch is a refused measurement (5.1)
        return _not_attempted(subject, f"the diff patch cannot be written: {exc}", sha=head)
    failures = gatelib.capped_failures(measured.failures)
    record = {
        "gate": "wave",
        "subject": subject,
        "sha": head,
        "passed": passed,
        "patch_id": patch_id(tree, base, head),
        "flaky": sorted(set(measured.flaky)),
        "diff_patch": diff_patch,
        "base": base,
        "table": [one.name for one in checks],
        "checks": measured.metrics["checks"],
        "skipped": dict(measured.metrics["skipped"]),
        "failed": list(failures),
        # the moved stories of the call that started the job (ORCH-581):
        # path F serves the record, whose poll moved nothing itself
        "moved": list(args.get("moved", [])),
    }
    report = _report_of(config, tree)
    # ORCH-1730, ruling (T1), the wave record's bound (the rider of
    # co-final-product-314-C1-4, with the rider of this pass): the bound is
    # decided here, where the record is whole, against the store's own
    # measure: while the store refuses the whole record with ``over_cap``,
    # the named entries of the longest ``new`` list leave first (the count
    # line rewritten, as today), then every row's ``new`` list, each row
    # keeping ``passed``, ``seconds``, ``exit``, ``baseline`` and the rest,
    # and then, and only then, the lint row's sentences in ``failed`` take
    # their short forms. The green gate's last step, the map itself, is not
    # the wave gate's: nothing else of the record moves, and a record over
    # the cap with nothing left to shed is answered below in the base's
    # words. Another refusal code is answered as it is: nothing is shed for
    # it. The gate's own answer at the call keeps the whole sentences in
    # every world: the output's ``failures`` and ``error`` are rebuilt from
    # the measured failures, never from the record's ``failed`` list.
    while True:
        try:
            evidence_write(root, record, log=_log_of(ctx, measured), report=report)
            break
        except StoreRefused as exc:  # 5.1 h: no round follows
            if exc.code == "over_cap" and _shed_new_lists(
                record["checks"], record["failed"]
            ):
                continue
            return _not_attempted(
                subject, f"the evidence record was refused: {exc.code}", sha=head)
    _point("recorded")
    try:
        written = _round_write(
            root, cycle, subject, run, head, "done" if passed else "failed",
            [one["id"] for one in stories], failures, needs,
            _cut_findings(findings) if not passed else [],
            measured.flaky, base, str(args.get("branch", "")), seconds,
        )
        round_number = written
    except StoreRefused as exc:
        return _not_attempted(subject, f"the wave round was refused: {exc.code}", sha=head)
    metrics = dict(measured.metrics)
    metrics["skipped"].update(_not_built(metrics["checks"], metrics["skipped"]))
    metrics["round"] = round_number
    metrics["seconds"] = seconds
    metrics["baseline"] = getattr(scope, "baseline_state", "")
    metrics["moved"] = list(args.get("moved", []))
    final_failures = gatelib.capped_failures(measured.failures)
    output = result(
        subject,
        ok=True,
        passed=passed,
        sha=head,
        evidence=gatelib.record_path(root, subject, "wave", head),
        diff_patch=diff_patch,
        test_output=str(evidence_dir(root, subject) / f"wave.{head[:12]}.log"),
        worktree=str(tree),
        base=base,
        flaky=sorted(set(measured.flaky)),
        stories=stories,
        needs=needs,
        holdout_batches=[],
        holdout={"seed": "", "contracts": {}},
        findings=findings if not passed else [],
        fix_units=[],
        error=final_failures[0] if final_failures else "",
        failures=final_failures,
        metrics=metrics,
    )
    output["run"] = run  # private (D1): the command serves its own run only
    # private (the key's one cutter in treejob cuts its tail at 190): which
    # check a finding belongs to, carried out of the worker (D7, C1-5)
    output["_check_of"] = dict(measured.check_of)
    return output


def _shed_new_lists(checks: dict, failed: list[str] | None = None) -> bool:
    """The steps of the wave record's bound (ORCH-1730, ruling (T1), with
    the rider of this pass): the named entries of the longest ``new`` list
    leave first (the ``and <n> more`` count line rewritten, as today), then
    every row's ``new`` list — each row keeping ``passed``, ``seconds``,
    ``exit``, ``baseline`` and the rest — and then, and only then, the lint
    row's sentences in the record's ``failed`` list take their short forms
    (:func:`_shed_lint_words`). False when nothing is left to shed, so the
    caller answers the store's refusal in the base's words. The green
    gate's last step, the map itself, is not the wave gate's: nothing else
    of the record moves (the rider of co-final-product-314-C1-4)."""
    if not checks:
        return False
    if gatelib._drop_one_named(checks):
        return True
    if any("new" in row for row in checks.values()):
        for row in checks.values():
            row.pop("new", None)
        return True
    return _shed_lint_words(failed or [])


def _shed_lint_words(failed: list[str]) -> bool:
    """The bound's last step (the rider of this pass on ruling (T1)): the
    lint row's sentences in the record's ``failed`` list take their short
    forms — the excuse sentence without its tail, and where the count
    sentence stands beside it, the count sentence alone. No other line of
    ``failed`` moves. False when there is nothing left to shed, so the
    caller answers the store's refusal in the base's words."""
    excuse = "lint fails and the baseline does not excuse it"
    count = "lint fails on what the baseline does not list: "
    for index, line in enumerate(failed):
        if not line.startswith(f"{excuse}: "):
            continue
        if any(one.startswith(count) for one in failed):
            del failed[index]  # the count sentence stands beside it: alone
        else:
            failed[index] = excuse
        return True
    return False


def _point(mark: str) -> None:
    """The kill point between the record and the round (5.2): a no-op the
    tests replace."""


def _log_of(ctx, measured: treejob.Measured) -> str:
    lines = [measured.log, "# outputs in .factory/local/tmp/"]
    return "\n".join(lines)


def _report_of(config, tree: Path):
    relative = gatelib.report_relative(config)
    if not relative:
        return None
    candidate = Path(tree) / relative
    return candidate if candidate.is_file() else None


def _not_built(checks: dict, skipped: dict) -> dict:
    """``not built yet`` for a design name that has neither been judged nor
    skipped with a reason of its own (3.2 keeps a due reason's text)."""
    return {
        name: "not built yet"
        for name in DESIGN_CHECKS
        if name not in checks and name not in skipped
    }


def _drop_stale_trees(root, key: str) -> None:
    """The ``_tmp-<check>-<key>`` trees of this job key, gone before ``IT`` is
    forced (5.2); a tree of another key stays."""
    from ..state.store import git

    base = root / ".worktrees"
    if not base.is_dir():
        return
    for path in sorted(base.glob(f"_tmp-*-{key}")):
        try:
            git(root, "worktree", "remove", "--force", str(path))
        except StoreRefused:
            continue
    try:
        git(root, "worktree", "prune")
    except StoreRefused:
        pass


def integration_is_ours(root, repo: str = "") -> tuple[bool, str]:
    """D12: ``IT`` is the tool's when it is absent, or a registered worktree
    of this repository on a detached head. Otherwise ``(False, <what>)``,
    where ``what`` names the shape and carries the remedy that fits it
    (3.6): a directory that git does not register is moved out of
    ``.worktrees/`` (``git worktree remove`` would refuse it); a registered
    worktree is removed with ``git worktree remove --force``. With ``repo``
    (the widening's hub-gates), the worktree proved is the member's
    ``_integration/<repo>/``, and the registration is read in the member's
    own repository."""
    from ..state.store import git
    from . import hubgate

    path = _worktrees.integration_path(root, repo)
    if not (path / ".git").exists():
        if path.exists():
            return False, (
                "a directory that is not a worktree; a person moves it out of "
                ".worktrees/ and runs the gate again"
            )
        return True, ""
    git_at = hubgate.git_root(root, repo, path)
    try:
        listing = git(git_at, "worktree", "list", "--porcelain")
    except StoreRefused as exc:
        return False, f"git cannot list the worktrees ({exc})"
    for block in listing.split("\n\n"):
        lines = [one for one in block.split("\n") if one]
        if not lines or not lines[0].startswith("worktree "):
            continue
        registered = Path(lines[0][len("worktree "):])
        if registered.resolve() != path.resolve():
            continue
        for line in lines[1:]:
            if line == "detached":
                return True, ""
            if line.startswith("branch "):
                return False, _with_remove_remedy(
                    f"a worktree on branch {line[len('branch '):]}")
        return False, _with_remove_remedy("a worktree of unknown shape")
    return False, (
        "a directory that is not a registered worktree of this repository; "
        "a person moves it out of .worktrees/ and runs the gate again"
    )


def _with_remove_remedy(what: str) -> str:
    return (f"{what}; a person removes it (git worktree remove --force "
            ".worktrees/_integration) and runs the gate again")


def _delivered_units(root, cycle: str, wave: str, repo: str = "") -> list[dict]:
    """The wave's delivered stories as units; at a member, that member's
    stories alone (the widening's WR-hub-gates-5)."""
    from ..state.story_unit import build, position

    units = []
    for story in _member_filter(root, _members_of(root, cycle, wave), repo, wave):
        if position(root, cycle, story) == "delivered":
            units.append(build(root, cycle, story))
    return units


def _needs_of(root, stories: list[str]) -> dict:
    """The capability flags any delivered story of the wave set (3.2)."""
    from ..state.artifacts import ArtifactError, load_artifact

    security = False
    ui = False
    for story in stories:
        try:
            meta = load_artifact(root, story).frontmatter
        except ArtifactError:
            continue
        if str(meta.get("criticality", "")) in ("critical", "high") or meta.get("security") is True:
            security = True
        if meta.get("ui") is True:
            ui = True
    return {"security": security, "ui": ui}


def _criticality_order() -> tuple:
    """The criticality order, read from the policy table — never retyped
    (plan section 4: ``[story.frontmatter].criticality`` of
    ``V/policy/artifacts.toml``)."""
    from ..policy import load as load_policy

    return tuple(load_policy("artifacts")["story"]["frontmatter"]["criticality"])


def _highest_criticality(root, stories: list[str]) -> str:
    """The wave's highest criticality (D8), tied to
    ``[story.frontmatter].criticality`` of the policy table."""
    from ..state.artifacts import ArtifactError, load_artifact

    seen: list[str] = []
    for story in stories:
        try:
            seen.append(str(load_artifact(root, story).frontmatter.get("criticality", "")))
        except ArtifactError:
            continue
    for level in _criticality_order():
        if level in seen:
            return level
    return "medium"


def _findings_of(scope, measured: treejob.Measured, run: str) -> list[dict]:
    """The findings of a failed measurement (D7): every failing check that
    carries none of its own gains the default finding, and each default's
    observed text is the failing check's own lines. Which check a finding
    belongs to is read from the carried map alone (C1-5) — no reader parses
    the key, whose tail a long path cuts. The default's one home is
    :func:`default_findings`, the release gate's too
    (fix-measured-verdicts-C2-2)."""
    metrics = measured.metrics.get("checks", {})
    rows = [(one.name, metrics.get(one.name, {})) for one in _table()]
    defaults = default_findings(
        scope,
        rows,
        measured.failures,
        measured.check_of,
        {str(one.get("key", "")) for one in measured.findings},
        f"vsdd gate wave --wave {scope.subject} --run {run}",
    )
    return list(measured.findings) + defaults


def default_findings(scope, rows, failures, check_of, own_keys, command_words) -> list[dict]:
    """The default finding of every failing row that carries none of its own
    (D7, ORCH-38) — the one home the wave gate and the release gate share
    (fix-measured-verdicts-C2-2): the title, the observed lines cut to 600,
    the location from :func:`_place_of_failure`, and the key entered in
    ``check_of``. ``rows`` is the ``(name, row)`` pairs of the measurement in
    table order; ``failures`` the measured failure lines; ``check_of`` the
    key-to-check map carried out of the run; ``own_keys`` the keys of the
    findings the caller already carries; ``command_words`` the gate's own
    command line the repro names (``vsdd gate wave ...``), the one part in
    which the two gates' defaults differ."""
    named = {name for key, name in check_of.items() if key in own_keys}
    out: list = []
    for name, row in rows:
        if row.get("passed", True) or name in named:
            continue
        lines = _observed_lines(name, failures)
        made = treejob.finding(
            scope,
            name,
            title=f"{name} failed on the integration head",
            observed="; ".join(lines)[:600] or "the check failed",
            repro=f"the check's command in the integration tree; run: {command_words}",
            path=_place_of_failure(scope, name),
        )
        check_of[made["key"]] = name
        out.append(made)
    return out


def _observed_lines(check: str, failures: list) -> list[str]:
    """The failure lines of one check: the suite's ``failed:`` lines belong
    to the suite alone; no other check's finding quotes them."""
    prefixes = [f"commands.{treejob.command_of(check)} ", f"check {check} "]
    if check == "suite":
        prefixes.append("failed: ")
    return [
        one
        for one in failures
        if any(one.startswith(prefix) for prefix in prefixes)
    ]


def _place_of_failure(scope, check: str) -> str:
    """A location that exists (D7): the suite names the first failing test's
    file when the report gives one in the tree; anything else is at the
    project configuration."""
    if check != "suite":
        return ".factory/factory.toml"
    relative = gatelib.report_relative(scope.config)
    if not relative:
        return ".factory/factory.toml"
    try:
        cases = read_report(Path(scope.tree) / relative)
    except JUnitError:
        return ".factory/factory.toml"
    # Finding WB-gate-wave-3, as the review's finding 14 shapes it: a failing
    # case is located by the classname rule the red and green gates share
    # (gatelib.file_of); a case whose file cannot be found is skipped and the
    # next failing case is tried, as the base built.
    tests_files = gatelib.tracked_of_class(scope.tree, scope.config, "tests")
    for case in cases.values():
        if not (case.failed or case.harness_error):
            continue
        candidate = gatelib.file_of(case, Path(scope.tree), tests_files)
        if not candidate:
            continue
        if (Path(scope.tree) / candidate).is_file():
            return candidate
        return ".factory/factory.toml"
    return ".factory/factory.toml"


# ---------------------------------------------------------------------------
# Rounds (plan 3.5) and P7's read of them.


def _round_write(
    root,
    cycle: str,
    wave: str,
    run: str,
    head: str,
    state: str,
    stories: list[str],
    failed: list[str],
    needs: dict,
    findings: list[dict],
    flaky: list[str],
    base: str,
    branch: str,
    seconds: float = 0.0,
    holdout: dict | None = None,
    batches: int | None = None,
) -> int:
    """One ``closure_update`` a measurement (5.2): an entry of this ``run``
    with this ``sha`` is replaced under its number; else the key is one more
    and ``round`` one more than the run's entries. Answers the round. Past
    rounds shrink, oldest first, so the record always stays under the
    closure cap (P7); a holdout given is stored in the same update."""
    import json

    from ..state.cycles import CLOSURE_CAP, closure_update

    stamp = now_stamp()
    budget = CLOSURE_CAP - _CAP_MARGIN

    def _size(record: dict) -> int:
        return len(json.dumps(record, indent=2, ensure_ascii=False).encode("utf-8")) + 1

    def mutate(record: dict) -> None:
        stages = record.setdefault("stages", {})
        numbers = sorted(
            int(key[len("gate-r"):]) for key in stages if key.startswith("gate-r")
        )
        number = (numbers[-1] if numbers else 0) + 1
        run_entries = [
            entry
            for entry in stages.values()
            if isinstance(entry, dict) and entry.get("run") == run
        ]
        round_number = len(run_entries) + 1
        for key, entry in stages.items():
            if (
                isinstance(entry, dict)
                and entry.get("run") == run
                and entry.get("sha") == head
            ):
                number = int(key[len("gate-r"):])
                round_number = int(entry.get("round", round_number))
                break
        entry = stages[f"gate-r{number}"] = {
            "state": state,
            "sha": head,
            "at": stamp,
            "run": run,
            "round": round_number,
            "stories": list(stories),
            "failed": gatelib.capped_failures(failed),
            "needs": dict(needs),
            "findings": list(findings),
        }
        if holdout is not None:
            entry["batches"] = int(batches or 0)
            entry["holdout"] = {
                "seed": str(holdout.get("seed", "")),
                "contracts": dict(holdout.get("contracts") or {}),
            }
        union = set(record.get("flaky") or ()) | set(flaky)
        if union:
            record["flaky"] = sorted(union)
        delivery = record.setdefault("delivery", {})
        if base:
            delivery.setdefault("base", base)
        if branch:
            delivery.setdefault("branch", branch)
        _trim_rounds(record, stages, budget, _size)

    closure_update(root, cycle, "wave", wave, mutate)
    return _round_of(root, cycle, wave, run, head)


#: The safety margin under the closure cap the trim trims towards (P7).
_CAP_MARGIN = 512


def _trim_rounds(record: dict, stages: dict, budget: int, size_of) -> None:
    """Shrink the oldest gate rounds until the record fits ``budget``: a
    round's stored findings are emptied, its ``failed`` lines are cut to
    one, its holdout keeps the seed and the scenario ids, then the seed
    alone, and its ``stories`` are dropped — oldest round first (P7). The
    newest round's findings are never emptied."""
    keys = sorted(
        (key for key in stages if key.startswith("gate-r")),
        key=lambda key: int(key[len("gate-r"):]),
    )
    newest = keys[-1] if keys else ""
    for key in keys:
        if size_of(record) <= budget:
            return
        entry = stages.get(key)
        if not isinstance(entry, dict):
            continue
        if entry.get("findings") and key != newest:
            entry["findings"] = []
        while size_of(record) > budget and len(entry.get("failed") or ()) > 1:
            entry["failed"] = list(entry["failed"])[:1]
        if size_of(record) > budget and entry.get("failed"):
            entry["failed"] = [str(entry["failed"][0])[:80]]
        holdout = entry.get("holdout")
        if isinstance(holdout, dict) and size_of(record) > budget:
            contracts = holdout.get("contracts") or {}
            if any(isinstance(one, list) and one for one in contracts.values()):
                # the ids stay; the contract lists, the bulk, go
                entry["holdout"] = {
                    "seed": str(holdout.get("seed", "")),
                    "contracts": {name: [] for name in contracts},
                }
                holdout = entry["holdout"]
        if isinstance(holdout, dict) and size_of(record) > budget:
            entry["holdout"] = {"seed": str(holdout.get("seed", "")), "contracts": {}}
        if size_of(record) > budget and key != newest and entry.get("stories"):
            entry["stories"] = []


def _round_holdout_write(
    root, cycle: str, wave: str, run: str, head: str, holdout: dict, batches: int
) -> None:
    """Store what the command answered (P7) under the same trim: the batch
    count and the holdout object of the round, read back as stored by
    ``review_rounds``. The write carries the trim, so a fat holdout shrinks
    the older rounds instead of refusing the record."""
    import json

    from ..state.cycles import CLOSURE_CAP, closure_update

    budget = CLOSURE_CAP - _CAP_MARGIN

    def _size(record: dict) -> int:
        return len(json.dumps(record, indent=2, ensure_ascii=False).encode("utf-8")) + 1

    def mutate(record: dict) -> None:
        for entry in (record.get("stages") or {}).values():
            if (
                isinstance(entry, dict)
                and entry.get("run") == run
                and entry.get("sha") == head
            ):
                entry["batches"] = int(batches)
                entry["holdout"] = {
                    "seed": str(holdout.get("seed", "")),
                    "contracts": dict(holdout.get("contracts") or {}),
                }
        _trim_rounds(record, record.get("stages") or {}, budget, _size)

    closure_update(root, cycle, "wave", wave, mutate)


def _round_of(root, cycle: str, wave: str, run: str, head: str) -> int:
    from ..state.cycles import closure_read

    closure = closure_read(root, cycle, "wave", wave) or {}
    for entry in (closure.get("stages") or {}).values():
        if isinstance(entry, dict) and entry.get("run") == run and entry.get("sha") == head:
            return int(entry.get("round", 0))
    return 0


#: Characters of a cut finding's repro a stored round keeps (P7, ORCH-38):
#: what the judge reads must survive the cut, or a failed round replays as a
#: pass. Measured at the worst case — one round entry of eight findings, each
#: field at its cap — an entry of 13,636 bytes (wave) or 13,828 (release)
#: stands against the trim's budget of 15,488 (the closure cap minus its
#: margin), and 800 characters does not.
REPRO_KEPT = 512

#: The mark a kept repro ends in when the cut shortened it, so a reader knows
#: it was cut (the same habit as ``treejob.finding``'s).
_REPRO_CUT = f" [cut: stored at {REPRO_KEPT} characters]"


def _kept_repro(repro) -> str:
    """The repro a stored round keeps: the whole of it to
    :data:`REPRO_KEPT` characters, the mark of the cut past that."""
    text = str(repro)
    if len(text) > REPRO_KEPT:
        text = text[: REPRO_KEPT - len(_REPRO_CUT)] + _REPRO_CUT
    return text


def _cut_findings(findings: list[dict], count: int = ROUND_FINDINGS) -> list[dict]:
    """P7's cut of a stored finding: key, severity, category, scope, owner,
    location path and 80 characters of title; and, that the verdict's judge
    rates a stored finding as the gate raised it, what the judge reads — the
    ``spec_ref``, the repro kept to :data:`REPRO_KEPT` characters, and a
    ``grounded`` mark the finding carries (ORCH-38). The strings the judge
    does not read are empty."""
    cut = []
    for one in findings[:count]:
        location = one.get("location") or {}
        kept = {
            "key": str(one.get("key", "")),
            "title": str(one.get("title", ""))[:80],
            "severity": str(one.get("severity", "")),
            "category": str(one.get("category", "")),
            "scope": str(one.get("scope", "")),
            "owner": str(one.get("owner", "")),
            "location": {"path": str(location.get("path", "")) if isinstance(location, dict) else ""},
            "spec_ref": str(one.get("spec_ref", "")),
            "repro": _kept_repro(one.get("repro", "")),
            "observed": "",
            "expected": "",
        }
        if "grounded" in one:
            kept["grounded"] = one["grounded"]
        cut.append(kept)
    return cut


def review_rounds(project, subject: str) -> list[dict]:
    """The wave closure's round entries in order, as P7 promises them to
    ``verdicts-rest``; ``[]`` without the closure."""
    root = root_of(project)
    from ..state.cycles import closure_find

    closure = closure_find(root, "wave", subject)
    if closure is None:
        return []
    stages = closure.get("stages") or {}
    rounds = [
        (int(key[len("gate-r"):]), entry)
        for key, entry in stages.items()
        if key.startswith("gate-r") and isinstance(entry, dict)
    ]
    rounds.sort()
    out = []
    for _, entry in rounds:
        head = str(entry.get("sha", ""))
        holdout = entry.get("holdout")
        batches = entry.get("batches")
        if holdout is None or batches is None:
            # A legacy entry, written before the command stored its answer:
            # a failed round gave the empty holdout; a done one is recomputed.
            if entry.get("state") == "done":
                try:
                    holdout, drawn = _rotation(
                        root, str(closure.get("cycle", "")), subject, head,
                        int(entry.get("round", 0)),
                    )
                    batches = len(drawn)
                except _Refused:
                    holdout, batches = {"seed": seed_of(subject, head), "contracts": {}}, 0
                except (TypeError, ValueError):
                    holdout, batches = {"seed": seed_of(subject, head), "contracts": {}}, 0
            else:
                holdout, batches = {"seed": "", "contracts": {}}, 0
        out.append(
            {
                "run": str(entry.get("run", "")),
                "round": int(entry.get("round", 0)),
                "sha": head,
                "passed": entry.get("state") == "done",
                "findings": list(entry.get("findings") or []),
                "needs": dict(entry.get("needs") or {}),
                "batches": int(batches or 0),
                "holdout": dict(holdout or {}),
            }
        )
    return out


# ---------------------------------------------------------------------------
# The rotation (D9).


def seed_of(wave: str, head: str) -> str:
    """The rotation seed: the first 16 hex of the SHA-256 of ``W``, a
    newline, ``H``."""
    return hashlib.sha256(f"{wave}\n{head}".encode("utf-8")).hexdigest()[:16]


def sample_of(others: list[str], seed: str, rotation: float) -> list[str]:
    """The first ``n`` of the non-must-pass ids by SHA-256 of seed, newline,
    id; ``n = (round(rotation * 1000) * N + 999) // 1000`` (D9)."""
    ordered = sorted(others, key=lambda one: hashlib.sha256(f"{seed}\n{one}".encode("utf-8")).hexdigest())
    count = (round(rotation * 1000) * len(others) + 999) // 1000
    return ordered[:count]


def batches_of(ids: list[str], size: int) -> list[list[str]]:
    """The sample sorted by id, in runs of ``holdout.batch``."""
    ordered = sorted(ids)
    return [ordered[start:start + max(size, 1)] for start in range(0, len(ordered), max(size, 1))]


def sample(root, cycle: str, wave: str, head: str, config=None) -> tuple[list[str], str, dict]:
    """The rotation sample for one measurement: the ids (must-pass scenarios
    never rotated out), the seed, and the contract map of the sample."""
    from ..config import load

    if config is None:
        config = load(root / ".factory" / "factory.toml")
    seed = seed_of(wave, head)
    scenarios = _wave_scenarios(root, cycle, wave)
    from ..state.artifacts import ArtifactError, load_artifact

    must: list[str] = []
    others: list[str] = []
    contracts: dict[str, list[str]] = {}
    for scenario in scenarios:
        try:
            meta = load_artifact(root, scenario).frontmatter
        except ArtifactError as exc:
            raise _Refused(_not_attempted(wave, f"the scenario {scenario} does not load: {exc}"))
        if not isinstance(meta.get("contracts"), list):
            raise _Refused(_not_attempted(
                wave, f"the scenario {scenario} carries no contracts list"))
        listed = [str(one) for one in meta.get("contracts")]
        if meta.get("must_pass") is True:
            must.append(scenario)
        else:
            others.append(scenario)
        contracts[scenario] = listed
    rotation = float(config.get("holdout", "rotation"))
    picked = must + sample_of(others, seed, rotation)
    picked.sort()
    return picked, seed, {one: contracts[one] for one in picked}


def _wave_scenarios(root, cycle: str, wave: str) -> list[str]:
    """N1 (P4): the sorted ids of the wave's active scenarios."""
    try:
        from .schedule import wave_scenarios

        return list(wave_scenarios(root, cycle, wave))
    except Exception as exc:
        raise _Refused(_not_attempted(wave, f"the schedule is not built: {exc}"))


def _rotation(root, cycle: str, wave: str, head: str, round_number: int, part=None):
    """The holdout answer of one measurement (D9): batches of the sample and
    the ``holdout`` object. ``[]`` only when an earlier done round at another
    head scored every scenario of the sample and no source-class file changed
    since. ``wave`` is the plain wave id the sample reads; ``part`` — the
    part's subject ``W-NN.<repo>`` when given — owns the rounds and steps
    the covered-by-scores read (D1)."""
    part = part or wave
    from ..hub import split_subject

    plain, _unused = split_subject(wave)
    picked, seed, contracts = sample(root, cycle, plain, head)
    if not picked:
        return {"seed": seed, "contracts": {}}, []
    from ..config import load

    config = load(root / ".factory" / "factory.toml")
    size = int(config.get("holdout", "batch"))
    if _covered_by_scores(root, cycle, part, head, picked):
        return {"seed": seed, "contracts": contracts}, []
    return {"seed": seed, "contracts": contracts}, batches_of(picked, size)


def _covered_by_scores(root, cycle: str, wave: str, head: str, picked: list[str]) -> bool:
    from ..state import verdicts
    from ..state.steps import steps_list

    done_heads = _done_round_heads(root, cycle, wave, head)
    if not done_heads:
        return False
    runs = _cycle_runs(root, cycle)
    heads = []
    try:
        records = steps_list(root, subject=wave)
    except (StoreRefused, StoreCorrupt, OSError):  # no step store is no score
        return False
    for record in records:
        step = record.get("step") or {}
        # the wave script names the step holdout-r<k>-b<i>, method
        # holdout-eval (topics/wave-script.md); the name alone is not the key
        if str(step.get("method", "")) != "holdout-eval" or record.get("status") != "done":
            continue
        if str(step.get("workflow", "")) != "wave":
            continue
        if str(step.get("run", "")) not in runs:
            continue  # wave ids repeat per cycle: only this cycle's steps
        earlier = str(record.get("head", ""))
        if earlier and earlier != head and earlier in done_heads:
            heads.append(earlier)
    for earlier in dict.fromkeys(heads):
        scores = _scores_at(root, wave, earlier, runs)
        if not all(scores.get(one) is True for one in picked):
            continue
        changed = verdicts.changed_files(root, earlier, head)
        if changed is None:
            continue  # changes unknown: the sample runs
        if not any(_is_source(root, one) for one in changed):
            return True
    return False


def _done_round_heads(root, cycle: str, wave: str, head: str) -> set:
    """The heads of this wave closure's done gate rounds other than ``H``:
    an earlier scored round at ``Q`` counts only when this wave's closure
    holds a done round at ``Q`` (D9)."""
    from ..state.cycles import closure_read

    closure = closure_read(root, cycle, "wave", wave) or {}
    return {
        str(entry.get("sha", ""))
        for entry in (closure.get("stages") or {}).values()
        if isinstance(entry, dict)
        and entry.get("state") == "done"
        and entry.get("sha")
        and entry.get("sha") != head
    }


def _cycle_runs(root, cycle: str) -> set:
    """The run ids of one cycle: wave ids repeat per cycle, so a step of
    another cycle never scores this one's sample."""
    from ..state.runs import runs_list

    return {str(one.get("id", "")) for one in runs_list(root) if one.get("cycle") == cycle}


def _scores_at(root, wave: str, head: str, runs) -> dict:
    """``{scenario: ran}`` of the done ``holdout-eval`` step records for the
    wave whose head is this one."""
    from ..state.steps import steps_list

    answered: dict[str, bool] = {}
    try:
        records = steps_list(root, subject=wave)
    except (StoreRefused, StoreCorrupt, OSError):  # no step store is no score
        return answered
    for record in records:
        step = record.get("step") or {}
        if str(step.get("method", "")) != "holdout-eval":
            continue
        if str(step.get("run", "")) not in runs:
            continue
        if str(record.get("head", "")) != head or record.get("status") != "done":
            continue
        data = record.get("data") or {}
        for score in data.get("scores") or []:
            scenario = str(score.get("scenario", ""))
            if scenario:
                answered[scenario] = bool(score.get("ran"))
    return answered


def _is_source(root, relative: str) -> bool:
    from .. import project as project_mod
    from ..config import ConfigError, load

    try:
        config = load(root / ".factory" / "factory.toml")
    except ConfigError:
        return False
    try:
        return project_mod.path_class(root / relative, root=root, config=config) == "source"
    except (ValueError, KeyError, OSError):
        return False


# ---------------------------------------------------------------------------
# The built checks (plan 3.3): suite, lint, build; wave-checks adds the rest.


def _due_when_configured(key: str):
    def due(scope) -> str:
        return "" if scope.config.command(key) else f"commands.{key} is not configured"

    return due


def _simple_commands(key: str, name: str):
    def commands(scope) -> list:
        shell = scope.config.command(key)
        if not shell:
            return []
        return [treejob.Cmd(name, shell)]

    return commands


def _build_judge(scope, ran) -> treejob.Outcome:
    return _command_judge("build", ran)


def _lint_judge(scope, ran) -> treejob.Outcome:
    failures = []
    outcome = _command_judge("lint", ran)
    failures.extend(outcome.failures)
    metrics = dict(outcome.metrics)
    code = _lint_exit(ran)
    flaky: list[str] = []
    named = getattr(scope, "baseline_name", "")
    if named:
        state, baseline_failures, part, now = _lint_baseline(scope, ran, metrics)
        if state == "applied":
            # W1 (way (a), the round of co-final-product-249): the row keeps
            # the command's own exit line under a baseline too, in the order
            # of the release gate's page's clause. A lint whose run is
            # absent or ended at the did-not-run sentinel has compared
            # nothing: its row's failures are exactly the base's own line,
            # `lint did not run`, in every mode of the part — this stands
            # before the judge's own sentences, which speak of a comparison
            # nothing measured (h4). Then the row the judge passes keeps
            # the exit line where the report accounts for the exit by
            # nothing: a death by signal (a status no report can name) in
            # mode ids, and a lint part in mode ids whose report names no
            # finding at all. A part in mode exit that ran is the judge's
            # alone; what the judge failed, the judge's line stands.
            if code == -1:
                return treejob.Outcome(
                    failures=["lint did not run"], flaky=flaky, metrics=metrics)
            if not baseline_failures and code != 0:
                if signal_ended(code) and part.mode == "ids":
                    return treejob.Outcome(
                        failures=[f"commands.lint failed (exit {code})"],
                        flaky=flaky, metrics=metrics)
                if part.mode != "ids" or now:
                    return treejob.Outcome(
                        failures=baseline_failures, flaky=flaky, metrics=metrics)
                return treejob.Outcome(
                    failures=[f"commands.lint failed (exit {code})"],
                    flaky=flaky, metrics=metrics)
            return treejob.Outcome(
                failures=baseline_failures, flaky=flaky, metrics=metrics)
        if state == "absent":
            failures.extend(baseline_failures)  # the not-built line rides too
        metrics["baseline"] = "not applied"
        return treejob.Outcome(failures=failures, flaky=flaky, metrics=metrics)
    return treejob.Outcome(failures=failures, flaky=flaky, metrics=metrics)


def _command_judge(key: str, ran: dict) -> treejob.Outcome:
    outcome = ran.get(key) or Ran(-1, 0.0, "", "")
    if outcome.code == -1:
        return treejob.Outcome(failures=[f"{key} did not run"])
    if outcome.code != 0:
        return treejob.Outcome(failures=[f"commands.{key} failed (exit {outcome.code})"])
    return treejob.Outcome()


def _suite_commands(scope) -> list:
    """The suite's command; the old report is deleted first (F2, D7)."""
    from ..state.store import write_via_tmp  # noqa: F401 - clarity

    report = gatelib.report_relative(scope.config)
    shell = scope.config.command("test")
    if not report or not shell:
        return []
    try:
        (Path(scope.tree) / report).unlink()
    except FileNotFoundError:
        pass
    except OSError:
        pass
    return [treejob.Cmd("suite", shell)]


def _suite_due(scope) -> str:
    return ""  # always due


def _suite_judge(scope, ran) -> treejob.Outcome:
    failures: list[str] = []
    metrics: dict = {"tests": 0, "failed": 0}
    outcome = ran.get("suite") or Ran(-1, 0.0, "", "")
    if outcome.code == -1:
        return treejob.Outcome(failures=["suite did not run"])
    exit_failures = (
        [f"commands.test failed (exit {outcome.code})"] if outcome.code != 0 else [])
    relative = gatelib.report_relative(scope.config)
    report = Path(scope.tree) / relative if relative else None
    cases = None
    if report is not None:
        try:
            cases = read_report(report)
        except JUnitError as exc:
            failures.append(f"the test command wrote no JUnit report at {relative} ({exc})")
    case_failures: list[str] = []
    if cases is not None:
        failed = [one for one in cases.values() if one.failed or one.harness_error]
        metrics["tests"] = len(cases)
        metrics["failed"] = len(failed)
        case_failures = [f"failed: {one.identity}" for one in failed]
    flaky: list[str] = []
    named = getattr(scope, "baseline_name", "")
    if named:
        state, baseline_failures, baseline_flaky, tests_part = _suite_terms(
            scope, ran, cases or {}, metrics)
        if state == "applied":
            # P3: with the baseline, only the verdict's new and failed stand;
            # what it inherited or marked flaky does not fail the check, and
            # an inherited failure's nonzero exit does not either — and, W1
            # (way (a), the round of co-final-product-249), the row keeps
            # the command's own exit line where the report accounts for the
            # exit by nothing, in the order of the release gate's page's
            # clause: a death by signal (a status no report can name, the
            # runner's negative value or the lane's shell's 128 above the
            # signal's number, ORCH-1803) in every mode but exit first
            # (ORCH-1596, mode none too — a part in mode exit keeps the
            # judge's refusal, which already fails a signal), then the suite
            # whose report names no failed case, its excuse at the record's
            # own status (R3's, P4 and S4) beside it. What the judge failed,
            # the judge's line stands.
            #
            # The applied record's part is never None here — the judge read
            # it out of the record a moment ago (judge_tests, and
            # judge_findings for the lint row) — so the arms read the part
            # directly, each arm's part-free conditions first (the round's
            # C1-2, C1-6), and the record's own status excuses only where it
            # is a plain exit: a record that holds a death by signal in
            # either shape — a negative value, or the shell's 129 up to
            # 128 + the highest signal's number — excuses nothing at any
            # gate ([[record:baseline]], R3's Y1) (C1-7).
            failures.extend(baseline_failures)
            if not failures and outcome.code not in (0, -1):
                if signal_ended(outcome.code) and tests_part.mode != "exit":
                    failures.append(f"commands.test failed (exit {outcome.code})")
                elif int(metrics.get("failed", -1)) == 0 and not (
                        tests_part.mode == "exit"
                        and (tests_part.exit or 0) > 0
                        and not signal_ended(tests_part.exit or 0)
                        and outcome.code == tests_part.exit):
                    failures.append(f"commands.test failed (exit {outcome.code})")
            return treejob.Outcome(failures=failures, flaky=baseline_flaky, metrics=metrics)
        failures.extend(exit_failures)
        failures.extend(case_failures)
        metrics["baseline"] = "not applied"
        failures.extend(baseline_failures)  # the not-built line, when N2 is absent
        return treejob.Outcome(failures=failures, flaky=flaky, metrics=metrics)
    failures.extend(exit_failures)
    failures.extend(case_failures)
    return treejob.Outcome(failures=failures, flaky=flaky, metrics=metrics)


def _baseline_named(scope) -> str:
    name = getattr(scope, "baseline_name", None)
    if name is None:
        from ..state.cycles import cycle_read

        try:
            name = str((cycle_read(scope.root, scope.cycle) or {}).get("baseline", "") or "")
        except StoreCorrupt:
            name = ""
        scope.baseline_name = name
    return name


def _prime_baseline(ctx, scope) -> None:
    """The baseline terms of the wave (P3), once, while the worker's ``ctx``
    is at hand: the report at the base as the reference, the union of the
    wave's stories' red tests as ``own``. An error of the reference
    measurement is kept, and the suite fails with it loud — it is never
    read as an empty reference."""
    name = _baseline_named(scope)
    scope.baseline_state = "" if not name else "not applied"
    scope.reference = {}
    scope.own: frozenset = frozenset()
    scope.reference_error = ""
    scope.reference_code = ""
    if not name:
        return
    try:
        from . import baseline as bl
    except ImportError:
        return  # the judge answers absent
    try:
        record = (bl.load(scope.root, scope.cycle, repo=getattr(scope, "repo", ""))
                  if getattr(scope, "repo", "")
                  else bl.load(scope.root, scope.cycle))  # the base shape (WR-hub-gates-8)
        if record is None:
            return
        scope.own = _own_of(scope)
        scope.reference = _reference_of(ctx, scope)
        scope.baseline_state = "applied"  # only when the reference is in hand (C1-2)
    except Exception as exc:  # the reference fails the suite, with the reason
        scope.reference_error = str(exc)
        # the error's code beside its sentence (ORCH-605): no_record is
        # judged strict without the baseline, the rest stays loud. The code
        # kept is a BaselineError's alone (C1-1): another raiser's ``code``
        # attribute says nothing of the registry's serving.
        scope.reference_code = ""
        if isinstance(exc, bl.BaselineError):
            scope.reference_code = str(getattr(exc, "code", ""))


def _reference_of(ctx, scope):
    """The report of the wave's base, measured once (P3: ``reference``), by
    the green gate's base-case runner with the worker's own context and the
    report relative of the measured configuration."""
    base_cases = gatelib.base_cases  # the public name (WR-gate-wave-F1-1)
    spec = {
        "story": scope.subject,
        "base": scope.base,
        "config": scope.config,
        "worktree": str(scope.tree),
        # the base-case read at a member runs the member's own git: without
        # it the hub-level delivery promise answers the reference (the
        # widening's WR-hub-gates-5)
        "repo": getattr(scope, "repo", ""),
    }
    outputs: list[str] = []
    relative = gatelib.report_relative(scope.config)
    return base_cases(ctx, spec, relative, outputs)


def _own_of(scope) -> frozenset:
    """The union of the ``tests`` of the wave's stories' red records."""
    from ..state.gate_evidence import evidence as evidence_of

    own: set[str] = set()
    for unit in scope.stories:
        try:
            record = evidence_of(scope.root, "red", unit["id"])
        except (StoreRefused, StoreCorrupt, OSError, KeyError):
            record = None
        if record:
            own.update(str(one) for one in record.get("tests") or [])
    return frozenset(own)


def _baseline_errors(bl) -> tuple:
    """The strict error classes of the baseline unit (P3: a BaselineError is
    strict, never ignored)."""
    candidate = getattr(bl, "BaselineError", None)
    return (candidate,) if isinstance(candidate, type) and issubclass(candidate, BaseException) else ()


def _suite_terms(scope, ran, cases: dict, metrics: dict) -> tuple:
    """P3's terms of a wave for the suite. Answers ``(state, failures,
    flaky, part)``: ``applied``, ``absent`` (N2 is not built), ``no-record``
    or ``error``; the part is the record's tests part, for the judge's
    exit-line rule."""
    try:
        from . import baseline as bl
    except ImportError:
        return "absent", [
            "the cycle has a baseline, and the comparison is not built: every failure counts"
        ], [], None
    reference_error = getattr(scope, "reference_error", "")
    if reference_error:
        metrics["baseline_error"] = reference_error
        if getattr(scope, "reference_code", "") == "no_record":
            # the registry serves nothing of the baseline (ORCH-605): the
            # row is judged strict without it and adds no failure line of
            # its own — the lint row's and the green gate's answer
            return "error", [], [], None
        return "error", [f"the baseline could not be applied: {reference_error}"], [], None
    try:
        record = (bl.load(scope.root, scope.cycle, repo=getattr(scope, "repo", ""))
                  if getattr(scope, "repo", "")
                  else bl.load(scope.root, scope.cycle))  # the base shape (WR-hub-gates-8)
        if record is None:
            return "no-record", [], [], None
        # P3's terms: judge_tests takes the identities of the failing cases
        # (plan 3.3's examples), and the reference is a read_report dict —
        # None when the base wrote no report (D4, widen-baseline-r3-C1-1),
        # never an empty set a recorded failure would look new against.
        failing = [one.identity for one in cases.values() if one.failed or one.harness_error]
        # (Y3) of the fourth round: the suite's own status is handed, so the
        # tests part's excuse holds for the recorded status alone here too.
        verdict = bl.judge_tests(
            record.parts["tests"], failing, reference=getattr(scope, "reference", None) or None, own=scope.own,
            exit_code=(ran.get("suite") or Ran(-1, 0.0, "", "")).code,
        )
        if verdict.rerun and scope.run is not None:
            relative = gatelib.report_relative(scope.config)
            if relative:
                # the rerun's report, never the first run's (F2): the old
                # report is deleted before the test command runs again
                try:
                    (Path(scope.tree) / relative).unlink()
                except OSError:
                    pass
                second_ran = scope.run(scope.config.command("test"), name="suite-rerun")
                if second_ran.code != -1:
                    try:
                        second = read_report(Path(scope.tree) / relative)
                        failing_second = [
                            one.identity for one in second.values()
                            if one.failed or one.harness_error
                        ]
                        verdict = bl.judge_tests(
                            record.parts["tests"], failing, second=failing_second,
                            reference=getattr(scope, "reference", None) or None, own=scope.own,
                            exit_code=(ran.get("suite") or Ran(-1, 0.0, "", "")).code,
                        )
                    except JUnitError:
                        pass
        failures: list[str] = []
        if verdict.new:  # a TestVerdict has no failed: the cases spoke (finding 10)
            failures.append(
                f"the suite fails on what the baseline does not list: "
                f"{len(verdict.new)} new"
            )
        metrics["baseline"] = "applied"
        metrics["inherited"] = len(verdict.inherited)
        metrics["baseline_note"] = str(verdict.note or "")
        return "applied", failures, [str(one) for one in verdict.flaky], record.parts["tests"]
    except _baseline_errors(bl) as exc:  # a BaselineError is strict (P3)
        metrics["baseline_error"] = str(exc)
        if isinstance(exc, bl.BaselineError) and getattr(exc, "code", "") == "no_record":
            # ORCH-605: strict, no own line (C1-1: a BaselineError's code)
            return "error", [], [], None
        return "error", [f"the baseline could not be applied: {exc}"], [], None


def _suite_baseline(scope, ran, cases: dict, metrics: dict) -> tuple:
    """The suite's terms without the record's tests part, as the landed
    readers of the terms read them: ``(state, failures, flaky)``, the
    states ``applied``, ``absent``, ``no-record`` and ``error``. The judge's
    exit-line rule reads the part through :func:`_suite_terms`."""
    return _suite_terms(scope, ran, cases, metrics)[:3]


def _lint_baseline(scope, ran, metrics: dict) -> tuple:
    """Answers ``(state, failures, part, now)``: ``applied``, ``absent``,
    ``no-record`` or ``error``; the part and the report's identities are the
    judge's exit-line rule's inputs. With the baseline, only its new and
    failed findings stand."""
    try:
        from . import baseline as bl
    except ImportError:
        return "absent", [
            "the cycle has a baseline, and the comparison is not built: every failure counts"
        ], None, None
    try:
        record = (bl.load(scope.root, scope.cycle, repo=getattr(scope, "repo", ""))
                  if getattr(scope, "repo", "")
                  else bl.load(scope.root, scope.cycle))  # the base shape (WR-hub-gates-8)
        if record is None:
            return "no-record", [], None, None
        findings = _lint_findings(scope)
        now = None if findings is None else [one.identity for one in findings]
        verdict = bl.judge_findings(record.parts["lint"], exit_code=_lint_exit(ran), now=now)
        code = _lint_exit(ran)
        failures: list[str] = []
        if verdict.new:
            # co-final-product-314-C1-4: the failed row names what the
            # baseline does not list, the green rows' wording and byte bound
            # (ORCH-1620, gatelib._bounded_row_items), riding into the
            # record's lint row through treejob._judge_all's metrics. A
            # verdict with new findings fails the row, so no passing record
            # carries the key. The names are this run's own: at the
            # did-not-run sentinel no report of this run stands (one an
            # earlier round left in the tree is not this run's), so the row
            # names nothing (co-final-product-392-C1-1).
            failures.append(
                f"lint fails on what the baseline does not list: "
                f"{len(verdict.new)} new finding(s)"
            )
            if code != -1:
                spoken = {one.identity: one for one in (findings or ())}
                metrics["new"] = gatelib._bounded_row_items(
                    f"{spoken[one].tool} {spoken[one].rule} "
                    f"{spoken[one].path}:{spoken[one].line}"
                    for one in verdict.new if one in spoken)
        if verdict.failed:  # ORCH-1918: never a truth value in the line
            note = str(verdict.note or "").strip()
            if not note:
                note = ("commands.lint did not run" if code == -1
                        else f"commands.lint failed (exit {code})")
            failures.append(f"lint fails and the baseline does not excuse it: {note}")
        metrics["baseline"] = "applied"
        metrics["baseline_note"] = str(verdict.note or "")
        return "applied", failures, record.parts["lint"], now
    except _baseline_errors(bl) as exc:  # a BaselineError is strict (P3)
        metrics["baseline_error"] = str(exc)
        return "error", [f"the baseline could not be applied: {exc}"], None, None


def _lint_exit(ran: dict) -> int:
    outcome = ran.get("lint")
    return outcome.code if outcome is not None else -1


def _lint_identities(scope) -> list[str] | None:
    """The identities of the SARIF file ``commands.lint_report`` names, read
    in the measured tree; ``None`` without one, or without a readable one —
    judge_findings answers failed for that (P3, the review's finding 10)."""
    findings = _lint_findings(scope)
    return None if findings is None else [one.identity for one in findings]


def _lint_findings(scope) -> list | None:
    """The findings of the SARIF file ``commands.lint_report`` names, read
    in the measured tree; ``None`` without one, or without a readable one —
    judge_findings answers failed for that (P3, the review's finding 10)."""
    from . import baseline as bl

    relative = bl.sarif_relative(scope.config, "lint_report")
    if not relative:
        return None
    try:
        return bl.read_sarif(Path(scope.tree) / relative, scope.tree)
    except bl.ReportError:
        return None


_SUITE = treejob.Check(
    "suite",
    _suite_due,
    _suite_commands,
    _suite_judge,
    fix_group="integration",
)
_LINT = treejob.Check(
    "lint",
    _due_when_configured("lint"),
    _simple_commands("lint", "lint"),
    _lint_judge,
    fix_group="integration",
)
_BUILD = treejob.Check(
    "build",
    _due_when_configured("build"),
    _simple_commands("build", "build"),
    _build_judge,
    fix_group="integration",
)


def _write_patch(root, subject: str, base: str, head: str, tree) -> str:
    from .diffpatch import write_patch

    return write_patch(root, subject, base, head, tree=tree)


from ..state.gate_evidence import register_gate  # noqa: E402 - the module's registration

register_gate("wave", measure)


# ---------------------------------------------------------------------------
# The public names of the private implementations (the gatelib.py pattern:
# ``coded_command = _coded_command``): the rotation, the refusal shell, the
# rounds trim, the kept repro and the cycle's baseline reader, under their
# public spellings (WR-gate-release-F1-1, WR-gate-release-F2-1; ORCH-596).
# The release gate imports these; a private name of this module stands in no
# other module's import.

rotation = _rotation
Refused = _Refused
trim_rounds = _trim_rounds
kept_repro = _kept_repro
prime_baseline = _prime_baseline
own_of = _own_of

__all__ += ["rotation", "Refused", "trim_rounds", "kept_repro", "prime_baseline",
            "own_of"]
