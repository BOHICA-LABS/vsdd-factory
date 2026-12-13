"""The release gate (commands/gate-release.md): the verify workflow's
measured checks as one job over a table of rows (plan gate-release.md).

One measurement, one evidence record a commit, merged check by check (D8):
the baseline's rows first, alone (D3), then the measured checks the route
keeps. ``standing`` is the one reader for a grant (3.5); ``review_rounds``
answers the release perimeter's measured rounds (Q1), which the command —
never the worker — writes when it answers a measured or served call, by
``record_round``.
"""

from __future__ import annotations

import hashlib
import time
from pathlib import Path

from ..cli.dispatch import empty_of
from ..state.gate_evidence import evidence_read, evidence_write, register_gate
from ..state.store import locked, root_of
from . import gatelib, treejob
from .gate_wave import hand_of, hand_stamp
from .treejob import Scope

__all__ = [
    "CHECKS_TABLE",
    "COMMAND_WORDS",
    "DESIGN_CHECKS",
    "LOCK_WAIT",
    "ROUTES",
    "ROWS",
    "measure",
    "record_round",
    "required",
    "result",
    "review_rounds",
    "reviews",
    "standing",
    "work",
]

#: Seconds the worker waits for the local delivery lock (D1, gate-wave's
#: proof of the number).
LOCK_WAIT = 120

#: The command words of the job (D1: the key is command, subject, commit).
COMMAND_WORDS = "gate release"

#: The gate's name in the records.
GATE = "release"

#: Findings stored in the result, the rest counted (D6).
RESULT_FINDINGS = 12

#: The rows the job runs, one line a row, ``(<check>, <row>, <target>)`` in
#: run order (3.3), every row between the markers. The wave rows' targets
#: are ``gate_wave.CHECKS``' own, never retyped.
_WAVE = dict(__import__("vsdd.gates.gate_wave", fromlist=["CHECKS"]).CHECKS)

ROWS = (
    # >>> release checks
    ("baseline", "build", _WAVE["build"]),
    ("baseline", "suite", _WAVE["suite"]),
    ("baseline", "lint", _WAVE["lint"]),
    ("baseline", "traceability", "vsdd.gates.checks.traceability:CHECK"),
    ("baseline", "mutation", "vsdd.gates.checks.release_rows:MUTATION"),
    ("baseline", "coverage", "vsdd.gates.checks.release_rows:COVERAGE"),
    ("baseline", "scan", "vsdd.gates.checks.scan:CHECK"),
    ("baseline", "docs", "vsdd.gates.checks.release_rows:DOCS"),
    ("baseline", "runbook", "vsdd.flags.tree_checks:RUNBOOK"),
    ("formal", "harness", "vsdd.gates.checks.formal:HARNESS"),
    ("formal", "proofs", "vsdd.gates.checks.formal:PROOFS"),
    ("formal", "fuzz", "vsdd.gates.checks.formal:FUZZ"),
    ("perf", "perf", "vsdd.gates.checks.perf:CHECK"),
    ("ui", "ui", "vsdd.gates.checks.release_rows:UI"),
    ("flags", "flags", "vsdd.flags.tree_checks:CHECK"),
    # <<< release checks
)

#: The checks the design names for the release (3.3). A name with no row is
#: reported ``not built yet`` in ``metrics.skipped``.
DESIGN_CHECKS = ("baseline", "formal", "perf", "ui", "flags")

#: The rows of each check that has one, in table order (3.3), derived from
#: :data:`ROWS` — never retyped. A design check with no row (``flags``) is
#: not here.
def _checks_table() -> dict:
    built: dict = {}
    for check, row, _target in ROWS:
        built.setdefault(check, []).append(row)
    return {check: tuple(rows) for check, rows in built.items()}


CHECKS_TABLE = _checks_table()

# The checks a row exists for (3.3): ``--only`` refuses any other name.
_ROW_CHECKS = {row: check for check, row, _target in ROWS}
_ROWFUL = frozenset(_ROW_CHECKS.values())

#: What each route keeps (3.3, D2, D40 answer 3): named rows for ``trivial``,
#: named checks for ``hotfix`` and ``bugfix``, and the reviews the rounds
#: ask (Q3). Any other route runs every row.
ROUTES = {
    "trivial": {"rows": ("suite", "traceability"), "reviews": ()},
    "hotfix": {"checks": ("baseline",), "reviews": ()},
    "bugfix": {"checks": ("baseline", "formal"), "reviews": ("security", "scenarios")},
}

_ALL_REVIEWS = ("security", "ui", "scenarios")

#: Errors a caller causes; the command answers them with exit 2 (R2). A
#: member's own state (M4) is exit 1, mapped from the carried hub code (the
#: widening's WR-hub-gates-12); no text match here turns it into a usage
#: error.
USAGE_ERRORS = (
    "the configuration could not be loaded:",
    "the project layout is a hub",
    "is not a check of the release gate",
    "--repo ",
    "at a hub needs --repo",
)

def _table(route: str) -> tuple:
    """The loaded rows of one route's table: a broken row raises
    :class:`treejob.TreeJobError` here — a loud path H before anything is
    measured."""
    names = set(_route_rows(route))
    return treejob.load([(name, target) for _check, name, target in ROWS
                         if name in names])


def _route_rows(route: str) -> tuple:
    row = ROUTES.get(route)
    if row is None:
        return tuple(name for _check, name, _target in ROWS)
    if "rows" in row:
        return tuple(name for _check, name, _target in ROWS if name in row["rows"])
    return tuple(name for check, name, _target in ROWS if check in row["checks"])


def required(route: str) -> tuple:
    """The checks with a row left under the route (3.3, Q3): the one home of
    the gate's half of what a route requires."""
    names = set(_route_rows(route))
    return tuple(check for check in DESIGN_CHECKS
                 if check in CHECKS_TABLE and any(row in names for row in CHECKS_TABLE[check]))


def reviews(route: str) -> frozenset:
    """The reviews the rounds ask under the route (Q3): a subset of
    ``security``, ``ui``, ``scenarios``; a route without a row, all three."""
    row = ROUTES.get(route)
    return frozenset(row["reviews"]) if row and "reviews" in row else frozenset(_ALL_REVIEWS)


# ---------------------------------------------------------------------------
# The result shapes (3.2): one builder, A to H.


def result(subject: str = "", **fields) -> dict:
    """A release-gate answer: the ``gate-result`` shape, empty where the path
    names nothing, overruled by ``fields``. ``error`` and ``failures`` name
    each other when only one is given."""
    out = empty_of("gate-result")
    out["gate"] = GATE
    out["subject"] = subject
    out["ok"] = True
    out["passed"] = False
    out["sha"] = ""
    out["evidence"] = ""
    out["test_output"] = ""
    out["flaky"] = []
    out["findings"] = []
    out["failures"] = []
    out["metrics"] = {}
    out.update(fields)
    out["failures"] = gatelib.capped_failures(out["failures"])
    if out.get("error") and not out["failures"]:
        out["failures"] = [out["error"]]
    if out["failures"] and not out.get("error"):
        out["error"] = out["failures"][0]
    return out


def _not_attempted(subject: str, reason: str, sha: str = "") -> dict:
    return result(
        subject,
        ok=False,
        passed=False,
        sha=sha,
        error=reason,
        failures=[reason],
    )


class _Refused(Exception):
    """A not-attempted answer under construction (path B); the object rides
    out of :func:`measure` as the answer, its first argument."""


# ---------------------------------------------------------------------------
# Measurement


def measure(project, subject: str, run: str, *, wait=None, retry: str = "",
            only: str = "", session_id=None, repo: str = "") -> dict:
    """The one path to a release result: refuse what a caller causes (path
    B), serve a standing record at the head (path F) and otherwise attach
    the gate's job (path D, then the worker's E, G or H). ``subject`` is the
    caller's and is ignored (D1): the run's cycle is the subject. At a hub
    (the widening's hub-gates) ``repo`` may name one member; with neither,
    every member with a story in the cycle is measured, one after another,
    and the one joined answer is :func:`hubgate.joined` over them. Raises
    for nothing a caller causes."""
    root = root_of(project)
    try:
        return _measure(root, run, wait=wait, retry=retry, only=str(only or ""),
                        session_id=session_id, repo=str(repo or ""))
    except _Refused as exc:
        return exc.args[0]


def _measure(root, run: str, *, wait, retry, only, session_id, repo="") -> dict:
    from ..hub import HubError, is_hub
    from . import hubgate

    config = _configuration(root)
    at_hub = is_hub(config)
    if only and only not in _ROWFUL:
        # the base's guard, restored (the widening's WR-hub-gates-C2-1): a
        # caller's wrong --only is a usage error, exit 2 — never a
        # measurement that writes evidence under <cycle>.<no check>
        raise _Refused(_not_attempted(
            "", f"--only {only!r} is not a check of the release gate"))
    if not at_hub and repo:
        # a --repo in a single project is refused: M1, exit 2 (the widening's
        # WR-hub-gates-C1-4) — never a measurement that ignores the option
        raise _Refused(hubgate.carry(
            _not_attempted("", f"--repo {repo}: this project is not a hub"),
            "not_hub"))
    if at_hub:
        # one run over every member with a story in the cycle — one member
        # too, for the joined answer's sha is the hub head over every
        # member (wave-5 ORDER.md 9.5, RESOLUTIONS-hub.md P1); the sites are
        # resolved once, before anything is measured
        try:
            sites = hubgate.sites(root, run, repo=repo, every=True, config=config)
        except HubError as exc:
            if exc.code == "repo_needed":
                raise _Refused(hubgate.carry(_not_attempted(
                    "", hubgate.repo_refusal(COMMAND_WORDS, root)), exc.code)) from exc
            raise _Refused(hubgate.carry(
                _not_attempted("", exc.message), exc.code)) from exc
        if not repo:
            return _measure_joined(root, run, sites, wait=wait, retry=retry,
                                   only=only, session_id=session_id)
        repo = sites[0].name
    return _measure_one(root, run, wait=wait, retry=retry, only=only,
                        session_id=session_id, repo=repo)


def _measure_joined(root, run: str, sites: list, *, wait, retry, only, session_id) -> dict:
    """One run over every member with one joined answer (the plan's 3.1):
    each member's single measurement in ``GH.sites``' order, one after
    another (5.2), then :func:`hubgate.joined_release` over their results at
    ``GI.head``'s hub head (RESOLUTIONS-hub.md P5). Before the first member
    is measured, ``GI.owed``: its text, when not empty, is the gate's
    not-attempted answer, with ``--only baseline`` too."""
    from . import gate_integration as GI
    from . import hubgate
    from ..config import ConfigError
    from ..hub import HubError
    from ..state.gitrun import GitError

    config = _configuration(root)
    owed = GI.owed(root, config)
    if owed:
        return _not_attempted("", owed, sha=_owed_sha(root, config))
    results = []
    for site in sites:
        try:
            answer = _measure_one(root, run, wait=wait, retry=retry, only=only,
                                  session_id=session_id, repo=site.name)
        except _Refused as exc:
            answer = exc.args[0]
        except Exception as exc:  # a member that raises: named, never a pass (5.1)
            answer = _not_attempted(site.name, str(exc))
        answer = dict(answer)
        answer["repo"] = site.name
        results.append(answer)
    try:
        head = GI.head(root, config)
    except (HubError, ConfigError, GitError) as exc:
        # the hub head cannot be read (a member's integration branch gone,
        # ORCH-606): the joined answer carries the fault as its own line,
        # every member's result kept, never a raise and never a pass
        joined = hubgate.joined_head_fault(
            hubgate.joined_release(sites, results, ""), exc)
    else:
        joined = hubgate.joined_release(sites, results, head)
        # the joined evidence names a record that stands: the first member's,
        # at the member's own head — until hub-deliver's GH.joined_release
        # writes the joined record at the hub head, a path named here and
        # written by nobody (the widening's WR-hub-gates-C1-5)
        joined["evidence"] = next((str(one.get("evidence") or "")
                                   for one in results if one.get("evidence")), "")
    joined["gate"] = "release"
    cycle = _cycle_of(root, run)
    joined["subject"] = cycle
    joined.setdefault("error", "")
    joined.setdefault("state", "")
    return joined


def _owed_sha(root, config) -> str:
    """The head M12's answer is carried at, empty when it cannot be read."""
    from ..config import ConfigError
    from ..hub import HubError
    from ..state.gitrun import GitError
    from . import gate_integration as GI

    try:
        return GI.head(root, config)
    except (HubError, ConfigError, GitError):  # GI.head's own leave (RH P5)
        return ""


def _measure_one(root, run: str, *, wait, retry, only, session_id, repo="") -> dict:
    """The single-project measurement (D3): at ``repo`` — the member's view
    governs, its integration worktree is the tree and its branch's tip the
    head; the member's head is read in the member's own repository (F2);
    only the member's stories are judged and the measurement stands under
    ``VH.unit_subject``'s name ``<cycle>.<repo>`` (the widening's
    WR-hub-gates-2)."""
    config = _configuration(root)
    cycle = _cycle_of(root, run)
    site = None
    if repo:
        from ..hub import unit_subject
        from ..state import hub as SH

        site = SH.site(root, repo)
        config = site.config
        cycle_for_subject = unit_subject(cycle, repo)
    else:
        cycle_for_subject = cycle
    record_cycles = _cycle_record(root, cycle)
    route = str(record_cycles.get("route", "") or "")
    require_commands(config)
    # (ORCH-1545 R3): the gate first refuses, with the story's id and the
    # way out, while a story unit the cycle admitted is open and not
    # descoped — the one reader the verification's start asks, asked here
    # where the gate's measurement would otherwise pass. The run's own
    # baseline is not refused for a story that same live run admitted (R4):
    # its fix round is the story's way back. The gate opens no decision: the
    # way out is the story's line from the one helper (ORCH-1694), which
    # names no command the same tree answers unknown or not_open.
    open_units = _open_admitted(root, cycle, repo=repo, run=run)
    if open_units:
        if str(record_cycles.get("kind", "") or "") == "hotfix":
            # on the hotfix kind the sentence is said once behind the list
            # of the open stories (co-final-product-492-r2, (P2)): the
            # cap's 400 characters hold every story's id and the last
            # words with one, two and three open stories, where one
            # sentence a story cut the line's end from two stories on; the
            # sentence — one of the two the record's route says — comes
            # from the home, handed this record (co-final-product-492-r4)
            from ..state.surveys.verify import _hotfix_limit

            raise _Refused(_not_attempted(
                cycle_for_subject,
                "the cycle holds a story unit admitted and neither delivered "
                "nor descoped: "
                + ", ".join(f"story {story}" for story in open_units)
                + "; " + _hotfix_limit(record_cycles)
                + ", then measure again"))
        from ..state.surveys.verify import _story_way_out

        raise _Refused(_not_attempted(
            cycle_for_subject,
            "the cycle holds a story unit admitted and neither delivered "
            "nor descoped: "
            + ", ".join(f"story {story}; "
                        + _story_way_out(root, cycle, story, opens=False)
                        for story in open_units)
            + ", then measure again"))
    branch, head = _target(root, config, record_cycles, site)
    base = _base_of(root, cycle, head, site, repo=repo)
    git_at = site.git if (site is not None and site.name) else None
    hand = hand_of(
        root, run, cycle=cycle, branch=branch, head=head,
        before="", evidence=cycle_for_subject, workflow="release",
        subject=cycle_for_subject,
        refusal=lambda cycle_, error: _Refused(
            _not_attempted(cycle_, error, sha=head)),
        git_at=git_at, member=repo,
    )
    stories = _delivered_units(root, cycle, repo=repo)
    scope = _scope(root, config, cycle, base, head, stories, repo=repo)
    selected = _selected(route, only)
    try:
        _table(route)  # a broken row is path H here (5.1 h)
    except treejob.TreeJobError as exc:
        raise _Refused(_not_attempted(cycle_for_subject, str(exc), sha=head))
    dues = _dues(scope, route)
    stamps = {check: _stamp(dues, route, check, scope) for check in selected}
    stored = _record_at(root, cycle_for_subject, head)
    stands = _stands_of(stored, selected, stamps)
    if all(stands.values()):
        output = _served(root, cycle_for_subject, route, head, base, selected, stored, only)
    else:
        spec = _spec(cycle_for_subject, run, head, base, only, session_id,
                     repo=repo, cycle=cycle)
        if not retry:
            retry = f"vsdd {COMMAND_WORDS}{' --only ' + only if only else ''} --run {run}"
        from .jobs import attach

        try:
            outcome = attach(root, spec, wait=wait, retry=retry)
        except ValueError as exc:  # a malformed spec: nothing written (5.1 f)
            raise _Refused(_not_attempted(
                cycle_for_subject, f"the gate job cannot start: {exc}", sha=head))
        if outcome.pending:
            return dict(outcome.output)
        output = gatelib.serve_own_run(root, spec, outcome.output, run, wait=wait,
                                       retry=retry)
        if isinstance(output, dict) and output.get("state") == "pending":
            return dict(output)
        if isinstance(output, dict) and output.get("ok") is False \
                and "passed" not in output:
            # A job-layer failure (limit, crash, lost twice): the gate shape (H).
            error = str(output.get("error", "the gate job failed"))
            raise _Refused(_not_attempted(cycle_for_subject, error, sha=head))
    return hand_stamp(hand, _finish(root, cycle, route, run, head, base,
                                    output, selected, only, site,
                                    part=cycle_for_subject))


def _cycle_of(root, run: str) -> str:
    from ..state.runs import run_require
    from ..state.store import StoreRefused

    try:
        record = run_require(root, run)
    except StoreRefused as exc:
        raise _Refused(_not_attempted("", f"the run cannot be used: {exc}"))
    return str(record.get("cycle", ""))


def _cycle_record(root, cycle: str) -> dict:
    from ..state.cycles import cycle_read

    try:
        record = cycle_read(root, cycle)
    except Exception as exc:  # a record that does not load: B naming it (5.1 b)
        raise _Refused(_not_attempted(
            cycle, f"the cycle record of {cycle} does not load: {exc}"))
    if record is None:
        raise _Refused(_not_attempted(cycle, f"the cycle record of {cycle} does not exist"))
    return record


def _configuration(root):
    from ..config import ConfigError, load

    try:
        return load(root / ".factory" / "factory.toml")
    except ConfigError as exc:
        raise _Refused(_not_attempted("", f"the configuration could not be loaded: {exc}"))


def require_commands(config) -> None:
    """``commands.test`` and a ``junit:`` report path, as ``gate_wave``
    checks them (3.1 (3)): not a CLI usage error but path B."""
    if not config.command("test"):
        raise _Refused(_not_attempted(
            "", "commands.test is not configured; the gate cannot measure"))
    if not gatelib.report_relative(config):
        raise _Refused(_not_attempted(
            "", "commands.test_report must be junit:<path inside the worktree>"))


def _target(root, config, cycle_record: dict, site=None) -> tuple:
    """The branch and head a cycle's stories are delivered to (Q2): survey
    3.5's ``target_of`` when the state module has it; otherwise the
    integration branch's head, and for a hotfix cycle path B — the
    integration branch is never measured for one. At a member, the branch
    tip is read in the member's own repository (the widening's hub-gates)."""
    from ..state import worktrees

    if site is not None and site.name:
        from ..state.gitrun import GitError
        from . import hubgate

        try:
            return site.branch, hubgate.member_head(site)
        except GitError as exc:
            raise _Refused(_not_attempted(str(cycle_record.get("id", "")), str(exc)))
    ident = str(cycle_record.get("id", ""))
    target_of = getattr(worktrees, "target_of", None)
    if target_of is not None:
        try:
            return target_of(root, config, cycle_record)
        except worktrees.WorktreeError as exc:
            raise _Refused(_not_attempted(ident, str(exc)))
    if str(cycle_record.get("route", "")) == "hotfix" \
            or str(cycle_record.get("kind", "")) == "hotfix":
        raise _Refused(_not_attempted(ident, "worktrees.target_of is not built"))
    try:
        return worktrees.target_head(root, config)
    except worktrees.WorktreeError as exc:
        raise _Refused(_not_attempted(ident, str(exc)))


def _base_of(root, cycle: str, head: str, site=None, repo: str = "") -> str:
    """The cycle's base (D7): the ``delivery.base`` among the cycle's story
    closures with a ``merged_sha`` that is an ancestor of all the others;
    with none, the head. Two diverged bases are refused (5.1 c). At a
    member, only that member's stories' bases count, and the ancestry is
    read in the member's own repository (the widening's WR-hub-gates-2). It
    reads no closure twice: ``_delivered_closures`` reads them once each."""
    from ..state.gitrun import GitError

    bases = []
    for _story, closure in _delivered_closures(root, cycle, repo=repo):
        value = (closure.get("delivery") or {}).get("base", "")
        if value:
            bases.append(value)
    unique = sorted(set(bases))
    if not unique:
        return head
    git_at = site.git if (site is not None and site.name) else root
    at_member = site is not None and bool(site.name)
    try:
        base = ""
        for candidate in unique:
            if all(one == candidate or _ancestor(git_at, candidate, one, at_member)
                   for one in unique):
                base = candidate
                break
        if not base:
            raise _Refused(_not_attempted(
                cycle, "no base of the cycle's stories is an ancestor of the others: "
                + ", ".join(one[:12] for one in unique)))
        if not _ancestor(git_at, base, head, at_member):
            raise _Refused(_not_attempted(
                cycle, f"the head {head[:12]} is not a descendant of the base {base[:12]}"))
        return base
    except GitError as exc:  # a git fault is a refusal, never a False (WR-hub-gates-18)
        raise _Refused(_not_attempted(cycle, str(exc)))


def _ancestor(git_at, a: str, b: str, member: bool = False) -> bool:
    """``is_ancestor`` in the repository the commits belong to: a member's
    commit is an invalid reference in the hub's own repository (F2), so at a
    member the read is :func:`hubgate.is_ancestor`, one home beside the wave
    gate's; ``GitError`` rises and the caller answers it as a refusal (the
    widening's WR-hub-gates-18). In a single project the read is the base's
    :func:`vsdd.state.worktrees.is_ancestor`, which answers a git fault with
    ``False`` (the widening's WR-hub-gates-C1-1)."""
    if member:
        from . import hubgate

        return hubgate.is_ancestor(git_at, a, b)
    from ..state import worktrees as _wt

    return _wt.is_ancestor(git_at, a, b)


def _delivered_closures(root, cycle: str, repo: str = "") -> list:
    """The cycle's delivered stories as (id, closure) pairs: each story
    closure is read once, here and nowhere else. At a member, that member's
    stories alone, by the story file's ``repo`` frontmatter (the widening's
    WR-hub-gates-2). A closure file that does not load is refused naming the
    file the store names — never a raw StoreCorrupt through ``measure``
    (5.1 b)."""
    from ..state.cycles import closure_read
    from ..state.store import StoreCorrupt
    from .planlib import stories_of

    out = []
    for story in stories_of(root, cycle):
        if repo and str((story.get("meta") or {}).get("repo", "") or "") != repo:
            continue
        try:
            closure = closure_read(root, cycle, "story", story["id"]) or {}
        except StoreCorrupt as exc:
            raise _Refused(_not_attempted(
                cycle, f"a closure record does not load: {exc}"))
        if (closure.get("delivery") or {}).get("merged_sha", ""):
            out.append((story["id"], closure))
    return out


def _delivered_ids(root, cycle: str, repo: str = "") -> list:
    """The delivered stories' ids; a closure file that does not load is
    refused naming the file the store names — never a raw StoreCorrupt
    through ``measure`` (5.1 b)."""
    return [story for story, _closure in _delivered_closures(root, cycle, repo=repo)]


def _delivered_units(root, cycle: str, repo: str = "") -> list:
    """The delivered stories as units (3.1 (4)); at a member, that member's
    stories alone. A story file that does not load is refused with its
    name — a store fault is answered with the file the store names, a file
    fault with the story (5.1 b)."""
    from ..state import story_unit
    from ..state.store import StoreError

    units = []
    for story in _delivered_ids(root, cycle, repo=repo):
        try:
            units.append(story_unit.build(root, cycle, story))
        except StoreError as exc:
            raise _Refused(_not_attempted(
                cycle, f"a closure record does not load: {exc}"))
        except Exception as exc:
            raise _Refused(_not_attempted(cycle, f"the story {story} does not load: {exc}"))
    return units


def _open_admitted(root, cycle: str, repo: str = "", run: str = "") -> list:
    """The story units a run admitted to the cycle that are neither
    delivered nor descoped (ORCH-1545 R3), from the one reader the
    verification's start asks — ``state/surveys/verify.py``'s
    :func:`_open_admitted_units`, the single home of the reading, no second
    definition of closed or descoped. With ``run`` given, a story that live
    run admitted stands out of the answer while the run is live (R4): its
    own fix round may yet deliver it, and the refusal at its baseline would
    preempt the cap's route; the close, ``--only`` from another run and
    every other caller still refuse. At a member, that member's stories
    alone, by the story file's ``repo`` frontmatter."""
    from ..state.surveys.verify import _open_admitted_units as _open_of
    from ..state.store import StoreCorrupt

    def _refused(exc: StoreCorrupt):
        return _Refused(_not_attempted(
            cycle, f"a closure record does not load: {exc}"))

    try:
        open_units = _open_of(root, cycle)
        if run:
            open_units = [story for story in open_units
                          if not _owned_by_live_run(root, cycle, story, run)]
    except StoreCorrupt as exc:
        raise _refused(exc)
    if not (repo and open_units):
        return open_units
    from .planlib import stories_of

    members = {story["id"]: str((story.get("meta") or {}).get("repo", "") or "")
               for story in stories_of(root, cycle)}
    return [story for story in open_units if members.get(story, "") == repo]


def _owned_by_live_run(root, cycle: str, story: str, run: str) -> bool:
    """Whether the asking live run's own fix round admitted ``story`` (T2):
    the story closure's ``admitted_by`` is the asking run. A story an
    earlier run admitted, which the survey hands into this run, is refused
    for until it is delivered: the script's stories phase delivers it
    before any gate is asked, and a run with ``only=`` is refused over it
    (g03, g13). The dead arms are gone — ``_cycle_of`` refuses an ended run
    before this read is reached."""
    from ..state.cycles import closure_read

    closure = closure_read(root, cycle, "story", story) or {}
    return str(closure.get("admitted_by", "") or "") == run


def _scope(root, config, cycle: str, base: str, head: str, stories: list,
           repo: str = "") -> Scope:
    from ..state import worktrees

    return Scope(
        root=root,
        gate=GATE,
        subject=cycle,
        cycle=cycle,
        base=base,
        head=head,
        tree=worktrees.integration_path(root, repo),
        config=config,
        stories=stories,
        key="",
        repo=repo,
    )


def _dues(scope: Scope, route: str) -> dict:
    """Every row's due answer over the scope (D4's stamp reads them); a due
    rule that raises is a loud crash the frame answers (5.1 f)."""
    out = {}
    for check in treejob.load([(name, target) for _check, name, target in ROWS
                               if name in set(_route_rows(route))]):
        out[check.name] = check.due(scope) or ""
    return out


def _selected(route: str, only: str) -> tuple:
    """The checks the call measures, in design order (Q4): without ``--only``
    every check with a row in the route's table; with it, the one named."""
    if only:
        return (only,)
    names = set(_route_rows(route))
    return tuple(check for check in DESIGN_CHECKS
                 if check in CHECKS_TABLE and any(row in names for row in CHECKS_TABLE[check]))


def _stamp(dues: dict, route: str, check: str, scope: Scope | None = None) -> str:
    """D4's stamp: 16 hex of the SHA-256 of ``<row>\\t<due answer>`` over the
    check's rows, for ``formal`` ``<id>\\t<method>`` of the D12 set, and for
    ``baseline`` the served record's line of :func:`_baseline_stamp_line` —
    since ORCH-596 the suite and lint rows' verdict depends on the baseline
    record, so a check recorded as passed under one record is not served
    after the record changes at the same head
    (fix-release-gate-baseline-C1-5)."""
    lines = [f"{row}\t{dues.get(row, '')}" for row in CHECKS_TABLE.get(check, ())]
    if check == "formal" and scope is not None:
        for ident, method, _rel in _formal_set(scope):
            lines.append(f"{ident}\t{method}")
    if check == "baseline" and scope is not None:
        lines.append(_baseline_stamp_line(scope))
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()[:16]


def _served_baseline(scope) -> tuple:
    """The cycle's baseline record as the release gate reads it, one read
    for both callers (C1-1): the wave judge's priming
    (:func:`_prime_cycle_baseline`) and the stamp's line
    (:func:`_baseline_stamp_line`). The reader answers the record served, or
    ``None`` beside the state nothing is served in — ``none`` where the
    cycle names no baseline or the registry answers ``no_record``,
    ``unreadable`` on a store fault, ``corrupt`` on any other
    :class:`BaselineError` — and the registry's sentence for that state,
    ``''`` where the record stands."""
    from ..state.store import StoreError
    from . import baseline as bl

    try:
        record = (bl.load(scope.root, scope.cycle, repo=scope.repo) if scope.repo
                  else bl.load(scope.root, scope.cycle))
    except bl.BaselineError as exc:
        if exc.code == "no_record":
            return None, "none", str(exc)
        return None, "corrupt", str(exc)
    except (StoreError, OSError) as exc:
        return None, "unreadable", str(exc)
    if record is None:
        return None, "none", ""
    return record, "", ""


def _baseline_stamp_line(scope: Scope) -> str:
    """The served baseline record's line of D4's stamp (the rider of
    fix-release-gate-baseline-C1-5): the record's name, and each part's
    mode, exit and digest from the summary — one line per part the record
    holds, the parts the check's rows read (tests, lint, scan, mutation)
    among them, read through the one reader :func:`_served_baseline`, as
    the release gate reads it — and the digest of the cycle's own red tests
    as the suite's judge is handed it (ORCH-1440: the served pass stood for
    three inputs of the check's verdict the line did not carry, and the
    digest is the multiset's, that two records differing only in how often
    an identity stands tell apart). A record that changed at one head then
    stales the check's recorded pass and the row is measured again. Every
    state the wave gate's judge tells apart carries its own token (C1-1):
    ``none`` where nothing is served (the cycle names no baseline,
    ``no_record``), ``unreadable`` where the store cannot read the record
    at all, ``corrupt`` where the record stands and does not parse — a pass
    is never served across those boundaries."""
    from . import baseline as bl

    record, state, _refused = _served_baseline(scope)
    if state == "none":
        return "baseline\tnone"
    if state == "unreadable":
        return "baseline\tunreadable"
    if state == "corrupt":
        return "baseline\tcorrupt"
    lines = ["baseline\t" + record.name]
    for part_name in sorted(record.parts):
        part = record.parts[part_name]
        lines.append(f"{part_name}\t{part.mode}\t{part.exit}\t"
                     f"{bl.digest_of(sorted(part.ids.elements()))}")
    from . import gate_wave

    own = gate_wave.own_of(scope)
    lines.append(f"own\t{bl.digest_of(sorted(own))}")
    return "\n".join(lines)


def _formal_set(scope):
    from .checks.properties import due as formal_due

    return formal_due(scope).props


def _record_at(root, cycle, head) -> dict | None:
    """The record at the head; a corrupt one is path B or H (5.1 d)."""
    try:
        return evidence_read(root, cycle, GATE, head)
    except Exception as exc:
        raise _Refused(_not_attempted(
            cycle, f"the evidence record was refused: {_code_of(exc)}", sha=head))


def _code_of(exc) -> str:
    code = getattr(exc, "code", "")
    return str(code) if code else "corrupt"


def _stands_of(stored: dict | None, selected: tuple, stamps: dict) -> dict:
    """Which selected checks stand at the head (D4): recorded passed with
    today's stamp. A failure never stands (D5)."""
    out = {}
    entries = (stored or {}).get("checks") or {}
    for check in selected:
        entry = entries.get(check) or {}
        out[check] = bool(entry) and entry.get("passed") is True \
            and entry.get("stamp") == stamps[check]
    return out


def _served(root, cycle, route, head, base, selected, stored, only="") -> dict:
    """Path F: served from the record, every selected check standing. An
    ``--only`` call answers under ``<C>.<check>`` with that record's entry
    (Q4), the merged record's evidence beside it."""
    entries = (stored or {}).get("checks") or {}
    entry = (entries.get(only) or {}) if only else {}
    subject = f"{cycle}.{only}" if only else cycle
    skipped = {check: "not built yet" for check in DESIGN_CHECKS
               if check not in CHECKS_TABLE}
    for check in selected:  # the reasons the record's entries carry (D8)
        reasons = _skip_reasons((entries.get(check) or {}).get("rows"))
        if reasons:
            skipped[check] = "; ".join(reasons)
    metrics = {
        "only": only,
        "route": route,
        "required": list(required(route)),
        "measured": [],
        "out_of_date": [],
        "checks": {check: "passed" for check in selected},
        "rows": {},
        "skipped": skipped,
        "seconds": 0.0,
        "cached": True,
        "findings_total": 0,
    }
    del base
    return result(
        subject,
        ok=True,
        passed=bool(entry.get("passed", True)) if only else True,
        sha=head,
        evidence=gatelib.absolute(gatelib.record_path(root, subject, GATE, head)),
        test_output=_log_of(root, cycle, head),
        flaky=list((stored or {}).get("flaky") or []),
        findings=[],
        metrics=metrics,
    )


def _spec(subject, run, head, base, only, session_id, repo="", cycle=""):
    """The job: ``subject`` is the name the measurement stands under — the
    cycle in a single project, ``VH.unit_subject``'s ``<cycle>.<repo>`` at a
    member (the widening's WR-hub-gates-2) — while ``args.cycle`` keeps the
    cycle the worker reads the records of."""
    from .jobs import JobSpec

    words = COMMAND_WORDS + (f" --only {only}" if only else "")
    return JobSpec(
        command=words,
        subject=subject,
        commit=head,
        work="vsdd.gates.gate_release:work",
        args={"cycle": cycle or subject, "run": run, "head": head, "base": base,
              "only": only, "repo": repo},
        error_shape={"gate": GATE, "subject": subject},
        session_id=session_id,
    )


# ---------------------------------------------------------------------------
# The command's part: the Q4 record, the rotation and the round (Q1)


def _finish(root, cycle, route, run, head, base, output, selected, only,
            site=None, part=None) -> dict:
    """The command's part of a measured or served answer (Q4, Q1): the
    sub-record, the ``needs`` and holdout metrics, the round. ``part`` is
    the subject the measurement stands under (the widening's
    WR-hub-gates-2). An ok-false answer (paths B and H) is returned
    unchanged — the round speaks only of a call the gate answered."""
    if not isinstance(output, dict) or not output.get("ok") \
            or "metrics" not in output:
        return output
    check_of = output.pop("_check_of", None)  # the private map, stripped
    if not isinstance(check_of, dict):
        check_of = {}
    from ..state.store import StoreBusy, StoreCorrupt, StoreRefused

    subject = part or cycle
    repo = site.name if site is not None else ""
    try:
        _ensure_q4(root, subject, route, head, base, selected, only)
        st = standing(root, cycle, head=head, repo=repo)
        if not st.get("ok"):
            # the round cannot be judged where the gate cannot read the
            # cycle: the cannot-be-written case of Q1, path H
            raise _RotationBroken(st.get("error") or "the gate cannot read the cycle")
        needs = _needs_of(root, cycle, route,
                          repo=site.name if site is not None else "")
        if output.get("passed") is True:
            holdout, batches = _rotation(root, cycle, head)
        else:
            holdout, batches = {"seed": "", "contracts": {}}, []
        output["metrics"]["needs"] = needs
        output["metrics"]["holdout_batches"] = batches
        output["metrics"]["holdout"] = holdout
        output["metrics"]["proven"] = len(st.get("proven") or [])
        output["metrics"]["base"] = base
        output["diff_patch"] = _review_patch(root, cycle, base, head)
        failed_required = [one for one in st.get("checks", {})
                           if st["checks"][one] == "failed"]
        if st.get("ok") and (failed_required or st.get("complete")):
            # the gate's own table of rows turns the row a finding was raised
            # by into its design check, the name ``failed`` carries
            turned = {str(key): _ROW_CHECKS.get(str(value), str(value))
                      for key, value in check_of.items()}
            record_round(
                root, cycle, run, head,
                state="done" if st.get("complete") else "failed",
                failed=failed_required, needs=needs, batches=len(batches),
                holdout=holdout, findings=list(output.get("findings") or []),
                proven=list(st.get("proven", [])),
                check_of=turned,
                measured=[str(one) for one in
                          (output.get("metrics") or {}).get("measured") or []])
    except (_RotationBroken, StoreRefused, StoreBusy, StoreCorrupt) as exc:
        return _not_attempted(cycle, f"the round could not be recorded: {exc}", sha=head)
    return output


def _review_patch(root, cycle: str, base: str, head: str) -> str:
    """H1 (WG4-workflows-18): the patch a delta review reads, written by the
    one patch writer over the integration worktree. Empty when git, the store
    or the worktree reader refuses — a hub raises ``WorktreeError`` there —
    and a release result without a patch refuses the delta review (M5), so
    nothing is substituted."""
    from ..state import worktrees
    from ..state.gitrun import GitError
    from ..state.store import StoreError
    from ..state.worktrees import WorktreeError

    try:
        from .diffpatch import write_patch

        return write_patch(root, cycle, base, head,
                           tree=worktrees.integration_path(root))
    except (GitError, StoreError, WorktreeError):
        return ""


def _ensure_q4(root, cycle, route, head, base, selected, only) -> None:
    """Q4 (2): the record of an ``--only`` call under ``<C>.<check>``, from
    the merged record; the worker wrote it at the merge, and a served call
    writes it when it is missing."""
    if not only:
        return
    from ..state.store import StoreRefused

    with locked(root, "gate-release.lock", wait=30.0):
        record = _record_at(root, cycle, head) or {}
        entry = (record.get("checks") or {}).get(only)
        if entry is None:
            return
        subject = f"{cycle}.{only}"
        if evidence_read(root, subject, GATE, head) is not None:
            return
        sub = {
            "gate": GATE,
            "subject": subject,
            "sha": head,
            "passed": entry.get("passed") is True,
            "patch_id": record.get("patch_id", ""),
            "base": base,
            "route": route,
            "flaky": list(record.get("flaky") or []),
            "checks": {only: dict(entry)},
        }
        try:
            evidence_write(root, sub)
        except StoreRefused:
            pass  # the sub-record is a convenience; the merged record stands


class _RotationBroken(Exception):
    """The rotation cannot be drawn (Q1's cannot-be-written cases)."""


def _rotation(root, cycle, head):
    """The sample drawn through ``gate-wave``'s own rotation, called with the
    cycle as its subject (Q1)."""
    from . import gate_wave

    try:
        return gate_wave.rotation(root, cycle, cycle, head, 0)
    except gate_wave.Refused as exc:
        inner = exc.args[0] if exc.args else {}
        raise _RotationBroken(str(inner.get("error", "the rotation cannot be drawn")))
    except Exception as exc:
        raise _RotationBroken(str(exc))


def _needs_of(root, cycle: str, route: str, repo: str = "") -> dict:
    """Q1's ``needs``: the reviews the route asks, and for ``security`` on
    ``bugfix`` gate-wave's rule (a story is critical, high or security).
    ``ui`` is the ``ui`` row's own due rule (3.6) — one predicate, never
    two."""
    rev = reviews(route)
    security = "security" in rev
    if security and route == "bugfix":
        security = any(unit.get("criticality") in ("critical", "high")
                       or unit.get("security") is True
                       for unit in _delivered_units(root, cycle, repo=repo))
    ui = "ui" in rev and _ui_due(root, cycle, repo=repo)
    return {"security": security, "ui": ui}


def _ui_due(root, cycle: str, repo: str = "") -> bool:
    """The ``ui`` row's due rule over a scope of the cycle (F1: the row of
    ``ROWS``, ``release_rows.UI``, is the one predicate)."""
    from ..config import ConfigError, load
    from ..state import worktrees
    from .checks import release_rows

    try:
        config = load(root / ".factory" / "factory.toml")
    except ConfigError:
        return False
    try:
        stories = _delivered_units(root, cycle, repo=repo)
    except _Refused:
        return False
    tree = worktrees.integration_path(root, repo)
    if repo:  # the member's view governs the ui row's due rule
        from ..state import hub as SH

        config = SH.site(root, repo).config
    scope = Scope(
        root=root, gate=GATE, subject=cycle, cycle=cycle, base="", head="",
        tree=tree, config=config, stories=stories,
        key="", repo=repo,
    )
    return not release_rows.UI.due(scope)


# ---------------------------------------------------------------------------
# The worker


def work(ctx) -> dict:
    """The worker's body: measure the check table in the integration worktree
    under the local delivery lock (D1), the baseline's rows first, alone
    (D3), and record it. ``StoreBusy`` is answered only when it is the
    delivery lock that is busy; a busy ``flush.lock`` inside the measurement
    is the job layer's error. The lock, the proof of
    ``.worktrees/_integration`` and the forcing to the head are the shared
    home's (:func:`gatelib.integration_under_lock`, GR-5)."""
    try:
        wait = min(max(ctx.remaining(), 0.0), LOCK_WAIT)
    except AttributeError:
        wait = LOCK_WAIT
    with gatelib.integration_under_lock(
        ctx.root, str(ctx.args.get("head", "")), wait=wait,
        repo=str(ctx.args.get("repo", "")),
    ) as (_tree, refused):
        if refused:
            return _not_attempted(
                str(ctx.args.get("cycle", "")), refused,
                sha=str(ctx.args.get("head", "")))
        try:
            return _measured(ctx)
        except _Refused as exc:
            return exc.args[0]


def _measured(ctx) -> dict:
    root, args = ctx.root, ctx.args
    cycle, run = str(args["cycle"]), str(args["run"])
    head, base = str(args["head"]), str(args["base"])
    only = str(args.get("only", ""))
    repo = str(args.get("repo", ""))
    from ..state.cycles import cycle_read
    from . import gate_wave

    record_cycles = cycle_read(root, cycle) or {}
    route = str(record_cycles.get("route", "") or "")
    started = time.monotonic()
    try:
        table = _table(route)
    except treejob.TreeJobError as exc:
        return _not_attempted(cycle, str(exc), sha=head)
    stories = _delivered_units(root, cycle, repo=repo)
    config = ctx.config
    subject_record = cycle
    if repo:  # the member's view governs the rows (the widening's D3)
        from ..hub import unit_subject
        from ..state import hub as SH

        site = SH.site(root, repo)
        config = site.config
        # the member's records stand under unit_subject's name (the
        # widening's WR-hub-gates-2)
        subject_record = unit_subject(cycle, repo)
    scope = _scope(root, config, cycle, base, head, stories, repo=repo)
    scope.key = ctx.key
    dues = _dues(scope, route)
    selected = _selected(route, only)
    stamps = {check: _stamp(dues, route, check, scope) for check in selected}
    record = _record_at(root, subject_record, head)
    to_measure = [check for check in selected
                  if not _stands_of(record, (check,), stamps)[check]]
    findings: list = []
    failures: list = []
    flaky: list = []
    rows: dict = {}
    check_of: dict = {}  # a finding's key -> the row that raised it (D7)
    skipped: dict = {check: "not built yet" for check in DESIGN_CHECKS
                     if check not in CHECKS_TABLE}
    # a check the route keeps no row of (D8): skipped naming the route, its
    # reason standing in every row of the entry, so the served repeat
    # answers it once
    route_rows = set(_route_rows(route))

    def _in_route(check: str) -> bool:
        return any(row in route_rows for row in CHECKS_TABLE.get(check, ()))

    def _defaults(answer) -> None:
        # the phase's failing rows that carry no finding of their own gain
        # the default finding, from the one home both gates share
        # (fix-measured-verdicts-C2-2)
        findings.extend(gate_wave.default_findings(
            scope,
            list((answer.metrics or {}).get("checks", {}).items()),
            answer.failures,
            check_of,
            {str(one.get("key", "")) for one in findings},
            f"vsdd {COMMAND_WORDS} --run {run}",
        ))

    for check in [one for one in to_measure if not _in_route(one)]:
        reason = f"the route {route or 'standard'} keeps no row of it"
        skipped[check] = reason
        # D8: the reason stands in the entry's rows, so the served repeat
        # answers it and the record shows why no row ran
        _merge(ctx, subject_record, run, head, base, route, check, None,
               dues, scope,
               rows_extra={row: reason for row in CHECKS_TABLE.get(check, ())})
    to_measure = [one for one in to_measure if _in_route(one)]
    measured: list = []
    baseline_failed = False
    if "baseline" in to_measure:
        _prime_cycle_baseline(ctx, scope)
        answer = _phase(ctx, scope, table, "baseline", None)
        _collect(answer, findings, failures, flaky, rows)
        check_of.update(answer.check_of)
        _defaults(answer)
        measured.append("baseline")
        _merge(ctx, subject_record, run, head, base, route, "baseline", answer,
               dues, scope)
        baseline_failed = not answer.passed
        to_measure = [one for one in to_measure if one != "baseline"]
    if "baseline" in selected and baseline_failed:
        for check in to_measure:
            skipped[check] = "the baseline failed"
        to_measure = []
    if to_measure:
        from .checks import perf

        # the reference runs only when perf itself is measured and due
        # (D3, D13): no base benchmark beside or before other checks' work
        if "perf" in to_measure and perf.CHECK.due(scope) == "":
            try:
                scope.bench_reference = perf.Reference(
                    values=perf.reference(ctx, scope))
            except perf.ReferenceError as exc:
                scope.bench_reference = perf.Reference(error=str(exc))
        answer = _phase(ctx, scope, table, None, to_measure)
        _collect(answer, findings, failures, flaky, rows)
        check_of.update(answer.check_of)
        _defaults(answer)
        measured.extend(to_measure)
        for index, check in enumerate(to_measure):
            # the phase's log is appended once, with its first merge: the
            # same answer merges once per check (the confirmation's finding
            # C1-2), and a merge that appends nothing writes the log kept
            _merge(ctx, subject_record, run, head, base, route, check, answer,
                           dues,
                   scope, append_log=index == 0)
    for check in selected:
        reasons = _skip_reasons({row: value for row, value in rows.items()
                                 if _ROW_CHECKS.get(row) == check})
        if reasons:
            skipped[check] = "; ".join(reasons)
    st = standing(root, cycle, head=head, repo=repo)
    passed_complete = bool(st.get("ok") and st.get("complete"))
    seconds = round(time.monotonic() - started, 3)
    record = _record_at(root, subject_record, head) or {}
    if only:
        _write_sub_record(root, subject_record, head, only, route, base, record)
        entries = (record or {}).get("checks") or {}
        passed = (entries.get(only) or {}).get("passed") is True
        subject = f"{subject_record}.{only}"
    else:
        passed = passed_complete
        subject = subject_record
    out = result(
        subject,
        ok=True,
        passed=passed,
        sha=head,
        evidence=gatelib.absolute(gatelib.record_path(root, subject, GATE, head)),
        test_output=_log_of(root, subject_record, head),
        flaky=sorted(set(flaky)),
        findings=findings[:RESULT_FINDINGS],
        error=failures[0] if failures else "",
        failures=failures,
        metrics={
            "only": only,
            "route": route,
            "required": list(required(route)),
            "measured": measured,
            "out_of_date": [one for one in st.get("required", [])
                            if st.get("checks", {}).get(one) != "passed"],
            "checks": _outcome_words(record, selected),
            "rows": rows,
            "skipped": skipped,
            "seconds": seconds,
            "cached": False,
            "findings_total": len(findings),
            "proven": len(st.get("proven") or []),
        },
    )
    # private (D7, C1-5), the wave gate's own carry: which check raised each
    # finding. The round's merge reads it (:func:`_finish`); it never prints
    # — watched by the `_check_of` assertions of ::_gate and ::_whole in
    # tests/unit/test_co_final_product_516_round.py, which every cell of
    # that file passes through.
    out["_check_of"] = dict(check_of)
    return out


def _outcome_words(record: dict, selected: tuple) -> dict:
    entries = (record or {}).get("checks") or {}
    words = {}
    for check in selected:
        entry = entries.get(check) or {}
        if not entry:
            words[check] = "not measured"
        else:
            words[check] = "passed" if entry.get("passed") is True else "failed"
    return words


#: The wave rows the cycle's baseline reaches, and the record's part each is
#: judged by (ORCH-596): a part in mode ``none`` — no take has measured it —
#: leaves the row judged as the row judges without a baseline.
_BASELINE_PARTS = {"suite": "tests", "lint": "lint"}


def _prime_cycle_baseline(ctx, scope) -> None:
    """The cycle's baseline for the two wave rows, by the wave gate's own
    reader and no second one (ORCH-596): the name from the cycle, the
    reference at the cycle's base, ``own`` the union of the cycle's
    delivered stories' red tests. A part no take has measured is judged as
    the row judges today; a baseline nothing is served of (the state
    ``none`` of :func:`_served_baseline`) leaves the rows judged as today,
    its sentence kept for the rows' metrics; a record the store cannot read
    at all, or one that is served and cannot be applied, is the wave gate's
    judge's to answer, loud."""
    from . import gate_wave

    scope.baseline_as_today = frozenset()
    scope.baseline_refused = ""
    record, state, refused = _served_baseline(scope)
    if state == "none":
        scope.baseline_name = ""  # nothing is served: judged as today
        scope.baseline_refused = refused
        return
    if state:
        # a record that cannot be read at all (a closure that does not
        # parse, a file that is gone) is not 'no baseline': the wave gate's
        # reader keeps the fault and answers it loud (R4), the suite with
        # 'the baseline could not be applied'
        record = None
    gate_wave.prime_baseline(ctx, scope)
    if record is not None:
        scope.baseline_as_today = frozenset(
            row for row, part in _BASELINE_PARTS.items()
            if record.parts[part].mode == "none")


def _as_today(check):
    """The wave gate's own judge, wrapped: for a row whose part no take has
    measured the judge sees the baseline out of view (a scope of its own
    whose ``baseline_name`` is empty); where the registry served nothing the
    row's metrics say why. The command's own exit line is the judge's to
    keep since the round of co-final-product-249 (W1, way (a)): the gate
    asks the judge alone and adds no rule of its own."""
    import copy
    import dataclasses

    def judged(scope, ran):
        if check.name in getattr(scope, "baseline_as_today", ()):
            view = copy.copy(scope)
            view.baseline_name = ""
            return check.judge(view, ran)
        outcome = check.judge(scope, ran)
        refused = getattr(scope, "baseline_refused", "")
        if refused:
            outcome = dataclasses.replace(outcome, metrics={
                **dict(outcome.metrics), "baseline": "not applied",
                "baseline_error": refused})
        return outcome

    return dataclasses.replace(check, judge=judged)


def _phase(ctx, scope, table, check: str | None, leave=None):
    """One ``run_checks`` over the phase's rows (D3): the baseline check's
    rows first, alone, then the rest — no benchmark runs beside another
    command."""
    if check is not None:
        wanted = [one for one in table if _ROW_CHECKS[one.name] == check]
    else:
        wanted = [one for one in table if _ROW_CHECKS[one.name] in (leave or [])]
    wanted = [_as_today(one) if one.name in _BASELINE_PARTS else one
              for one in wanted]
    return treejob.run_checks(ctx, scope, wanted)


def _collect(answer, findings, failures, flaky, rows) -> None:
    findings.extend(answer.findings)
    failures.extend(answer.failures)
    flaky.extend(answer.flaky)
    for name, row in (answer.metrics or {}).get("checks", {}).items():
        rows[name] = "passed" if row.get("passed") else "failed"
    for name, reason in (answer.metrics or {}).get("skipped", {}).items():
        rows[name] = reason


def _merge(ctx, cycle, run, head, base, route, check, answer, dues, scope,
           rows_extra: dict | None = None, append_log: bool = True) -> None:
    """Read the record, merge one check's entry, write it back (3.4), all
    under ``gate-release.lock``; worker and command meet there (5.2). The
    full record's ``passed`` is ``standing``'s complete (Q4 (1)). The log is
    appended, never overwritten; a phase's log is appended once, with the
    phase's first merge (``append_log`` false for the others — the same
    answer merges once per check), and the suite's JUnit report is kept
    beside the record (3.4). ``rows_extra`` carries the reasons a check was
    not measured by a row — a route that keeps no row of it (D8) — into the
    entry's ``rows``."""
    from ..state.store import StoreRefused

    with locked(ctx.root, "gate-release.lock", wait=30.0):
        record = _record_at(ctx.root, cycle, head) or {}
        rows_map = _rows_of_answer(answer, check) if answer is not None else {}
        if rows_extra:
            rows_map.update(rows_extra)
        entry = {
            # a not-due reason is not a failure (D8): only a failed row is
            "passed": "failed" not in rows_map.values(),
            "stamp": _stamp(dues, route, check, scope),
            "run": run,
            "rows": rows_map,
        }
        checks = dict(record.get("checks") or {})
        checks[check] = entry
        stamps = {name: (one.get("stamp", "") if isinstance(one, dict) else "")
                  for name, one in checks.items()}
        built = {
            "gate": GATE,
            "subject": cycle,
            "sha": head,
            "passed": _complete(dues, route, checks, stamps, scope, ctx),
            "patch_id": _patch_of(scope, base, head),
            "base": base,
            "route": route,
            "flaky": sorted(set(record.get("flaky") or ())
                            | set(answer.flaky if answer is not None else ())),
            "checks": checks,
        }
        kept = _kept_log(ctx.root, cycle, head)
        added = _worker_log(answer) if append_log else ""
        log = (kept.rstrip("\n") + "\n" + added) if kept else added
        try:
            evidence_write(ctx.root, built, log=log,
                           report=_junit_report(scope))
        except StoreRefused as exc:
            raise _Refused(_not_attempted(
                cycle, f"the evidence record was refused: {_code_of(exc)}", sha=head))


def _write_sub_record(root, cycle, head, check, route, base, record) -> None:
    """Q4 (2): an ``--only`` call also records under ``<C>.<check>``: the
    record of one check never stands for the whole gate. The worker writes
    it after the merges; a served call writes it when it is missing
    (:func:`_ensure_q4`)."""
    from ..state.store import StoreRefused

    entry = ((record or {}).get("checks") or {}).get(check)
    if entry is None:
        return
    sub = {
        "gate": GATE,
        "subject": f"{cycle}.{check}",
        "sha": head,
        "passed": entry.get("passed") is True,
        "patch_id": record.get("patch_id", ""),
        "base": base,
        "route": route,
        "flaky": list(record.get("flaky") or []),
        "checks": {check: dict(entry)},
    }
    try:
        evidence_write(root, sub)
    except StoreRefused:
        pass  # the sub-record is a relay's convenience; the merged record stands


def _skip_reasons(rows: dict | None) -> list:
    """A check's not-passed, not-failed row reasons, de-duplicated in row
    order (the confirmation's finding C2-1): a route-skip reason stands in
    every row of the entry and is answered once."""
    return list(dict.fromkeys(value for value in (rows or {}).values()
                              if value not in ("passed", "failed")))


def _rows_of_answer(answer, check: str) -> dict:
    rows_map: dict = {}
    for name, row in (answer.metrics or {}).get("checks", {}).items():
        if _ROW_CHECKS.get(name) == check:
            rows_map[name] = "passed" if row.get("passed") else "failed"
    for name, reason in (answer.metrics or {}).get("skipped", {}).items():
        if _ROW_CHECKS.get(name) == check:
            rows_map[name] = reason
    return rows_map


def _complete(dues, route, checks: dict, stamps: dict, scope, ctx) -> bool:
    """Every required check stands (Q4 (1)): recorded passed with its
    current stamp."""
    for check in required(route):
        entry = checks.get(check) or {}
        if not entry or entry.get("passed") is not True:
            return False
        if entry.get("stamp") != _stamp(dues, route, check, scope):
            return False
    return True


def _patch_of(scope, base, head) -> str:
    from ..state.gate_evidence import patch_id
    from ..state.store import StoreRefused

    try:
        return patch_id(scope.tree, base, head)
    except (StoreRefused, OSError, ValueError):
        return ""  # no patch id is a cosmetic loss, never a silent gate


def _worker_log(answer) -> str:
    log = answer.log if answer is not None else ""
    lines = [line for line in (log, "# outputs in .factory/local/tmp/") if line]
    return "\n".join(lines)


def _kept_log(root, cycle: str, head: str) -> str:
    """The record's log so far (3.4): a merge appends its phase's lines, so
    the baseline phase's log survives the second phase's merge."""
    try:
        return Path(_log_of(root, cycle, head)).read_text(encoding="utf-8",
                                                          errors="replace")
    except OSError:
        return ""


def _junit_report(scope):
    """The suite's JUnit report at the measured tree (3.4): kept beside the
    record as its ``.xml``; ``None`` when there is none yet."""
    relative = gatelib.report_relative(scope.config)
    if not relative:
        return None
    candidate = Path(str(scope.tree)) / relative
    return candidate if candidate.is_file() else None


def _log_of(root, cycle, head) -> str:
    from ..state.gate_evidence import evidence_dir

    return str(evidence_dir(root, cycle) / f"{GATE}.{str(head)[:12]}.log")


# ---------------------------------------------------------------------------
# Standing (3.5), and the rounds (Q1)


def standing(project, cycle: str, *, head: str = "", repo: str = "") -> dict:
    """The one reader for a grant (3.5): what is out of date at the cycle's
    head. It runs no project command and never raises; ``head=''`` reads
    ``_target``. At a member, ``repo`` scopes the read to the member's site;
    at a hub with no ``repo``, the answer is the join over every member with
    a story in the cycle, at the hub head ``SH.head`` gives (the widening's
    hub-gates, RESOLUTIONS-hub.md P1: the caller passes that hub head as
    ``head``)."""
    if not repo:
        from ..hub import is_hub
        from ..state.store import root_of as _root

        try:
            if is_hub(_configuration(_root(project))):
                return _standing_joined(project, cycle, head)
        except _Refused:
            pass
        except Exception as exc:  # a grant reader is never crashed by the gate
            return dict(_EMPTY_STANDING, error=str(exc), cycle=cycle)
    out = dict(_EMPTY_STANDING, cycle=cycle)  # one shape, filled here too
    try:
        return _standing(project, cycle, head, out, repo=repo)
    except _Refused as exc:
        refused = exc.args[0]
        out["error"] = str(refused.get("error", "the gate cannot answer"))
        out["sha"] = str(refused.get("sha", ""))
        out["complete"] = False
        return out
    except Exception as exc:  # a grant reader is never crashed by the gate
        out["error"] = str(exc)
        return out


# The blank answer of the reader (one shape, filled in on every path).
_EMPTY_STANDING = {
    "ok": False, "error": "", "cycle": "", "sha": "", "base": "", "route": "",
    "required": [], "checks": {}, "out_of_date": [], "complete": False,
    "proven": [], "flaky": [],
}


def _standing_joined(project, cycle: str, head: str) -> dict:
    """The standing answer at a hub (the widening's hub-gates): one entry a
    member with a story in the cycle under ``metrics.repos``, the checks'
    states joined — a check reads ``passed`` only where every member's
    does — and ``complete`` when no member owes anything. Each member is
    read at its own head, its records standing there (the widening's
    WR-hub-gates-6); the ``head`` argument stays the hub head the caller
    passes (P1), and without one it is ``SH.head`` over the members read
    here. The top level is ok false, naming the member, when a member's
    read fails."""
    from . import hubgate

    members = hubgate.members_of_cycle(project, cycle)
    if not members:
        raise _Refused(_not_attempted(
            cycle, hubgate.repo_refusal(f"the release standing of {cycle}", project)))
    sites = []
    for name in members:
        from ..state import hub as SH

        sites.append(SH.site(project, name))
    if not head:
        head = hubgate.hub_head(project)
    rows = []
    out_of_date: list[str] = []
    flaky: list[str] = []
    broken: list[str] = []
    for site in sites:
        one = standing(project, cycle, repo=site.name)
        ok = one.get("ok") is True
        if not ok:
            broken.append(f"{site.name}: {one.get('error', 'the gate cannot answer')}")
        rows.append({"repo": site.name, "ok": ok,
                     "checks": one.get("checks", {}),
                     "out_of_date": one.get("out_of_date", []),
                     "complete": one.get("complete")})
        out_of_date.extend(one.get("out_of_date") or [])
        flaky.extend(one.get("flaky") or [])
    checks: dict = {}
    for row in rows:
        for check, state in (row["checks"] or {}).items():
            held = checks.setdefault(check, state)
            if held != state:
                checks[check] = "due" if "due" in (held, state) else held
    complete = all(row["complete"] for row in rows) and not broken
    return {
        "ok": not broken, "error": "; ".join(broken), "cycle": cycle,
        "sha": head, "base": "", "route": "",
        "required": sorted(checks), "checks": checks,
        "out_of_date": sorted(set(out_of_date)), "complete": complete,
        "proven": [], "flaky": sorted(set(flaky)),
        "metrics": {"repos": rows},
    }


def _standing(project, cycle, head, out, repo: str = "") -> dict:
    from ..config import load
    from ..state.cycles import cycle_read

    root = root_of(project)
    record_cycles = cycle_read(root, cycle)
    if record_cycles is None:
        raise _Refused(_not_attempted(cycle, f"the cycle {cycle!r} is unknown"))
    route = str(record_cycles.get("route", "") or "")
    config = load(root / ".factory" / "factory.toml")
    site = None
    subject = cycle
    if repo:
        from ..hub import unit_subject
        from ..state import hub as SH

        site = SH.site(root, repo)
        config = site.config
        subject = unit_subject(cycle, repo)
    if head:
        sha = head
    else:
        _branch, sha = _target(root, config, record_cycles, site)
    base = _base_of(root, cycle, sha, site, repo=repo)
    stories = _delivered_units(root, cycle, repo=repo)
    scope = _scope(root, config, cycle, base, sha, stories, repo=repo)
    dues = _dues(scope, route)
    required_checks = required(route)
    # the member's records stand under unit_subject's name (the widening's
    # WR-hub-gates-2); the member is read at its own head (WR-hub-gates-6)
    stored = _record_at(root, subject, sha)
    entries = (stored or {}).get("checks") or {}
    statuses: dict = {}
    for check in required_checks:
        entry = entries.get(check) or {}
        stamp = _stamp(dues, route, check, scope)
        if not entry:
            # never measured at this head: the release waits for the
            # measurement, whether or not a row is due today (3.5)
            statuses[check] = "due"
        elif entry.get("stamp") != stamp:
            statuses[check] = "due"  # what is due has moved since the record
        else:
            statuses[check] = "passed" if entry.get("passed") is True else "failed"
    out["ok"] = True
    out["sha"] = sha
    out["base"] = base
    out["route"] = route
    out["required"] = list(required_checks)
    out["checks"] = statuses
    out["out_of_date"] = [one for one in required_checks if statuses[one] == "due"]
    out["complete"] = all(state not in ("due", "failed")
                          for state in statuses.values())
    out["proven"] = _proven(scope, statuses) if out["complete"] else []
    out["flaky"] = list((stored or {}).get("flaky") or [])
    return out


def _proven(scope, statuses: dict) -> list:
    """D12's set, when the formal check stands (3.5)."""
    if statuses.get("formal") != "passed":
        return []
    props = _formal_set(scope)
    return [one[0] for one in props] if props else []


def review_rounds(project, subject: str, cycle: str = "") -> list:
    """The release perimeter's measured rounds (Q1), in number order, as
    ``verdicts-rest``'s ``ROUND_SOURCES["release"]`` reads them. ``[]``
    without the closure; what ``closure_find`` raises leaves it.

    ``cycle`` names the cycle the verdict judges (co-final-product-471-C1-3):
    at a named cycle the closure read is that cycle's own
    (``closure_read``), so that a verify closure of another open cycle
    stands not in the way of the judged cycle's rounds; with none named the
    read is the one open cycle's, as it always was.

    The rounds of the loop the closure judges alone (ORCH-1364): the
    closure's ``loop`` — the verification the survey is running now — and
    every entry stamped with it. Entries without the stamp are the first
    loop's, as every closure written before the loop was carried is; a
    closure without a ``loop`` key is judged at loop 1 and reads whole, as
    it always did."""
    from ..state.cycles import closure_find, closure_read

    closure = (closure_read(project, cycle, "verify", subject) if cycle
               else closure_find(project, "verify", subject))
    if closure is None:
        return []
    stages = closure.get("stages") or {}
    try:
        judged = int(closure.get("loop", 1) or 1)
    except (TypeError, ValueError):
        judged = 1
    out = []

    def number(key: str) -> int:
        try:
            return int(key[len("gate-r"):])
        except ValueError:
            return 0

    for key in sorted((k for k in stages if k.startswith("gate-r")), key=number):
        entry = stages[key]
        if not isinstance(entry, dict):
            continue
        try:
            loop = int(entry.get("loop", 1) or 1)
        except (TypeError, ValueError):
            loop = 1
        if loop != judged:
            continue
        out.append({
            "run": str(entry.get("run", "")),
            "round": int(entry.get("round", 0)),
            "sha": str(entry.get("sha", "")),
            "passed": entry.get("state", "") == "done",
            "findings": list(entry.get("findings") or []),
            "needs": dict(entry.get("needs") or {}),
            "batches": int(entry.get("batches", 0)),
            "holdout": dict(entry.get("holdout") or {"seed": "", "contracts": {}}),
            "proven": list(entry.get("proven") or []),
        })
    return out


def record_round(root, cycle: str, run: str, head: str, *, state: str, failed: list,
                 needs: dict, batches: int, holdout: dict, findings: list,
                 proven: list, check_of: dict | None = None,
                 measured: list | None = None) -> int:
    """One ``closure_update`` a measurement (Q1): an entry of this ``run``
    with this ``sha`` is merged under its number, its findings kept check by
    check (fix-measured-verdicts-C2-1); else the key is one more and
    ``round`` one more than the run's entries; another run's entry is never
    rewritten. Past rounds shrink, oldest first, so the record stays under
    the closure cap (P7). The write carries ``proven`` in the round's own
    entry; it freezes nothing (plan 1.3 leaves the closure's ``proven`` to
    survey-build) — the closure's frozen key is never written here.

    The merge (fix-measured-verdicts-C2-1): the entry of the same run and
    sha keeps each stored finding whose check stands failed and was not
    measured by this call, so no later ``--only`` call at the same head
    empties a failed round of a check it did not measure; the findings of
    the checks this call measured are this call's own. The result is
    deduplicated by key, this call's findings first, and cut as today. One
    place of the cut is held for each failed, unmeasured check that has a
    kept finding, and one for the kept findings that carry no check taken
    together (co-final-product-516-r2): nine findings of one check cannot
    cut the kept finding of another failed check away. The check of a
    finding is carried, never parsed from its key: ``check_of`` is the
    worker's own map, and the stored finding keeps its ``check`` so the next
    call can merge again. An entry stored before the round carries no
    check; it is kept whole while a failed check went unmeasured — the safe
    side, no finding lost.

    The entry is stamped with the closure's own loop when that is not the
    first (ORCH-1364): the round belongs to the verification the survey
    started, and :func:`review_rounds` reads the judged loop alone. A
    closure at loop 1 — every closure the survey stamps not, and every
    closure written before the loop was carried — takes no stamp and reads
    as it always did."""
    import json

    from ..state.cycles import CLOSURE_CAP, closure_update
    stamp = _now_stamp()
    budget = CLOSURE_CAP - 512

    def _size(record: dict) -> int:
        return len(json.dumps(record, indent=2, ensure_ascii=False).encode("utf-8")) + 1

    def _merged(previous) -> tuple[list, dict]:
        """The call's findings beside the stored ones this call did not
        measure (the docstring's merge), and the check of each finding. One
        place of the cut is held for each failed, unmeasured check that has
        a kept finding, and one for the kept findings that carry no check
        taken together (co-final-product-516-r2): nine findings of this call
        cannot cut the kept finding of another failed check away."""
        left = [one for one in failed if one not in set(measured or ())]
        call = []
        for one in findings:
            if not isinstance(one, dict):
                continue
            made = dict(one)
            check = str((check_of or {}).get(str(one.get("key", "")), ""))
            if check:
                made["check"] = check
            call.append(made)
        kept = []
        seen = {str(one.get("key", "")) for one in call}
        for one in (previous.get("findings") or []) \
                if isinstance(previous, dict) else []:
            if not isinstance(one, dict):
                continue
            check = str(one.get("check", ""))
            if check and check not in left:
                continue
            if not check and not left:
                continue
            if str(one.get("key", "")) in seen:
                continue
            seen.add(str(one.get("key", "")))
            kept.append(one)
        # The held places: the first kept finding of each failed, unmeasured
        # check, gathered in the order `failed` names the checks, and the
        # first kept finding that carries no check. Behind this call's
        # findings the kept findings stand in their stored order
        # (co-final-product-516-r3): the held ones among them, the others as
        # far as places are left, and no held finding moved in front of a
        # kept finding that stood before it. The count comes from the cut's
        # one home, ::_cut_findings — no second figure stands here.
        held: set = set()
        for check in left:
            for i, one in enumerate(kept):
                if str(one.get("check", "")) == check:
                    held.add(i)
                    break
        for i, one in enumerate(kept):
            if not str(one.get("check", "")):
                held.add(i)
                break
        own = call[:ROUND_FINDINGS - len(held)]
        chosen = set(held)
        for i, one in enumerate(kept):
            if len(chosen) >= ROUND_FINDINGS - len(own):
                break
            chosen.add(i)
        ordered = own + [one for i, one in enumerate(kept) if i in chosen]
        return ordered, {str(one.get("key", "")): str(one.get("check", ""))
                         for one in ordered if one.get("check")}

    def mutate(record: dict) -> None:
        stages = record.setdefault("stages", {})
        numbers = sorted(
            int(key[len("gate-r"):]) for key in stages if key.startswith("gate-r")
            and key[len("gate-r"):].isdigit())
        number = (numbers[-1] if numbers else 0) + 1
        run_entries = [
            entry for entry in stages.values()
            if isinstance(entry, dict) and entry.get("run") == run
        ]
        round_number = len(run_entries) + 1
        previous = None
        for key, entry in stages.items():
            if (isinstance(entry, dict) and entry.get("run") == run
                    and entry.get("sha") == head):
                number = int(key[len("gate-r"):])
                round_number = int(entry.get("round", round_number))
                previous = entry
                break
        try:
            loop = int(record.get("loop", 1) or 1)
        except (TypeError, ValueError):
            loop = 1
        merged, checks_of = _merged(previous)
        cut = _cut_findings(merged)
        for one in cut:  # the stored finding keeps its check, the tie's one home
            check = checks_of.get(str(one.get("key", "")), "")
            if check:
                one["check"] = check
        entry = {
            "state": state,
            "sha": head,
            "at": stamp,
            "run": run,
            "round": round_number,
            "failed": list(failed),
            "needs": dict(needs),
            "batches": int(batches),
            "holdout": {"seed": str(holdout.get("seed", "")),
                        "contracts": dict(holdout.get("contracts") or {})},
            "findings": cut,
            "proven": list(proven),
        }
        if loop != 1:
            entry["loop"] = loop
        stages[f"gate-r{number}"] = entry
        from .gate_wave import trim_rounds

        trim_rounds(record, stages, budget, _size)

    closure_update(root, cycle, "verify", "", mutate)
    return _round_of(root, cycle, run, head)


#: The cut of a stored round: the count of findings the cut keeps, its one
#: home (P7); the merge of ::record_round reads the same name — no second
#: figure stands in this file for it.
ROUND_FINDINGS = 8


def _cut_findings(findings: list, count: int = ROUND_FINDINGS) -> list:
    """P7's cut of a stored finding: key, severity, category, scope, owner,
    location path and 80 characters of title; and, that the verdict's judge
    rates a stored finding as the gate raised it, what the judge reads — the
    ``spec_ref``, the repro kept to ``gate_wave.REPRO_KEPT`` characters, and
    a ``grounded`` mark the finding carries (ORCH-38). The strings the judge
    does not read are empty."""
    from .gate_wave import kept_repro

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
            "location": {"path": str(location.get("path", ""))
                         if isinstance(location, dict) else ""},
            "spec_ref": str(one.get("spec_ref", "")),
            "repro": kept_repro(one.get("repro", "")),
            "observed": "",
            "expected": "",
            "suggestion": "",
        }
        if "grounded" in one:
            kept["grounded"] = one["grounded"]
        cut.append(kept)
    return cut


def _round_of(root, cycle: str, run: str, head: str) -> int:
    from ..state.cycles import closure_read

    closure = closure_read(root, cycle, "verify", "") or {}
    for entry in (closure.get("stages") or {}).values():
        if isinstance(entry, dict) and entry.get("run") == run and entry.get("sha") == head:
            return int(entry.get("round", 0))
    return 0


def _now_stamp() -> str:
    from ..state.store import now as stamp

    return stamp()


register_gate(GATE, measure)
