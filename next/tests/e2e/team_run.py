#!/usr/bin/env python3
"""The two-session run of the team proof (plan proof-team-1 3.5; spec
proof-team-run.md "One run through the platform"; RT 2.2).

    python -B tests/e2e/team_run.py --dir D [--tier T] [--timeout M]
        [--only stories] [--assert-only]

Three sessions on one team of two clones: A runs ``/vsdd-factory:story
S-1.01`` and B runs ``/vsdd-factory:story S-1.02`` at once, then B runs
``/vsdd-factory:wave`` (decision D2). ``--only stories`` runs the two story
sessions alone, which is what the rehearsal on a tree before the wave
workflow needs. ``--timeout M`` limits each session; the default is the
story probe's own limit for the tier. The session environment is built here
(O7 10.3), never read from another module: the double's directory first on
``PATH``, ``GH_DOUBLE_STATE`` at ``<dir>/remote/gh``, ``GH_DOUBLE_PYTHON``,
``GIT_CONFIG_GLOBAL=/dev/null``, ``GIT_CONFIG_NOSYSTEM=1``.

Endings: refused, exit 2, one line on standard error; a session failed or
killed, or a check failed or not measurable, exit 1; every counted check
passed, exit 0. ``<dir>/run.json`` carries the record of the run and
``<dir>/attempt-1/report.json`` the checks. It never resumes: a ``--dir``
that holds anything is refused, and after a kill ``--assert-only`` reports
what is there. The child form, ``--child <run directory> --which a|b|wave``,
is the one session of that directory; it is not a row of the plan's
ordinary use.

Imported as a module this starts no session: the tests run ``main`` and the
checks against directories of their own.
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

if __package__ in (None, ""):
    _NEXT = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(_NEXT))
    sys.path.insert(0, str(_NEXT / "plugins" / "vsdd-factory" / "py"))

from tests.e2e import run as RU  # process_sandboxed: R1, the one writer of it
from tests.e2e.fixtures.load import LoadFailed, LoadRefused
from tests.e2e.probe import Probe, Result, collect, run_attempt, run_record
from tests.e2e.probes import story as ST
from tests.team import walk as W
from tests.team.harness import HarnessError

NEXT = Path(__file__).resolve().parents[2]
DOUBLE = NEXT / "tests" / "doubles" / "gh"

_SESSION_ORDER = ("a", "b", "b-wave")
_STORY_RUNS = ("a", "b")
_WAVE_RUN = "b-wave"
_CLONES = ("a", "b")

#: Slack over a child's own limit, for its fixed steps: the plugin copy and
#: the collect. The parent kills by the child's pid past its own wait.
_CHILD_SLACK = 300.0

#: The tiers this driver books (plan 3.5: `--tier T` is cheap or roster;
#: the roster row is what `--tier roster` books, there is no other).
_TIERS = ("cheap", "roster")

#: The four codes of a refused write to another's unit (decision D8). The
#: list is tied to the literals of the claims code by part 2's ``g:codes``.
CLAIM_CODES = ("claim_not_held", "claim_held", "claim_lost", "claim_held_elsewhere")

_OVERLAY_CACHE: "dict | None" = None


# --------------------------------------------------------------------------
# The run context the checks read


@dataclass
class Run:
    """What one invocation of the driver made, and what the checks read:
    the ``--dir``, one evidence per session that ran, the team, the bare
    repository the claim history reads (``<dir>/remote/bare.git``, on the
    run's own path and on ``--assert-only``'s alike), and the answers of
    the ``vsdd status --json`` calls run after the sessions."""

    directory: Path
    tier: str
    sessions: dict = field(default_factory=dict)
    team: object = None
    statuses: dict = field(default_factory=dict)
    bare: "Path | None" = None

    @property
    def cycle(self) -> str:
        return _overlay()["cycle"]["id"]


def _overlay() -> dict:
    """The two-stories overlay's manifest, read once, the one home of the
    wave's stories and of the cycle's id."""
    import tomllib

    global _OVERLAY_CACHE
    if _OVERLAY_CACHE is None:
        _OVERLAY_CACHE = tomllib.loads(
            (W.TWO_STORIES / "overlay.toml").read_text(encoding="utf-8")
        )
    return _OVERLAY_CACHE


def _stories() -> list:
    return list(_overlay()["plan"]["waves"]["W-01"])


def _session_of(story: str) -> str:
    """The session the run's own map binds a story to (plan proof-team-1
    3.5: A runs the wave's first story, B the second): the overlay's wave
    paired with ``_STORY_RUNS``, in order. Empty for a story of no wave."""
    return dict(zip(_stories(), _STORY_RUNS)).get(story, "")


# --------------------------------------------------------------------------
# The checks: one table of (name, fn), the shape of the probe's own;
# part 2 extends it by rows (O7 10.1) and no test pins the count.


def _per_session(run: Run, fn, name: str) -> list:
    results = []
    for session, evidence in run.sessions.items():
        try:
            answer = fn(evidence)
        except Exception as exc:  # a check that crashes is a failed check
            results.append(Result(name, "", False, f"not measurable: {exc!r}"))
            continue
        results.append(
            Result(name, answer.group, answer.ok, f"{session}: {answer.text}", answer.counted)
        )
    return results


def _check_session_ended(run: Run) -> list:
    from tests.e2e.probe import check_session_ended

    return _per_session(run, check_session_ended, "session_ended")


def _check_named_workflow_ran(run: Run) -> list:
    from tests.e2e.probe import check_named_workflow_ran

    return _per_session(run, check_named_workflow_ran, "named_workflow_ran")


def _check_tier_applied(run: Run) -> list:
    from tests.e2e.probe import check_tier_applied

    return _per_session(run, check_tier_applied, "tier_applied")


def check_runs_overlapped(run: Run) -> list:
    """On the remote's state branch, the commit that added each story's
    claim is an ancestor of the one that removed the other's (RT row
    WG7-teamproof-18). The history is read oldest first: each story's
    first add is paired with every other story's first removal after it,
    so a claim taken again after the run does not hide the overlap. A
    claim never added or removed is not measurable: failed, counted
    (5.1)."""
    results = []
    stories = _stories()
    events_of: "dict[str, list]" = {}
    for story in stories:
        path = f"cycles/{_overlay()['cycle']['id']}/claims/story.{story}.json"
        events = _claim_events(run, path)
        added = [one for one in events if one[1] == "A"]
        removed = [one for one in events if one[1] == "D"]
        if not added:
            results.append(
                Result(
                    "runs_overlapped", "", False,
                    f"not measurable: no commit on the remote's {W.F} added the "
                    f"claim of {story} ({path})",
                )
            )
        elif not removed:
            results.append(
                Result(
                    "runs_overlapped", "", False,
                    f"not measurable: no commit on the remote's {W.F} removed the "
                    f"claim of {story} ({path})",
                )
            )
        else:
            events_of[story] = events
    for story, events in events_of.items():
        added_at, added = min(
            (index, commit) for index, state, commit in events if state == "A"
        )
        for other in stories:
            if other == story or other not in events_of:
                continue
            after = [
                commit
                for index, state, commit in events_of[other]
                if state == "D" and index > added_at
            ]
            if not after:
                results.append(
                    Result(
                        "runs_overlapped", "", False,
                        f"the claim of {other} was never removed after "
                        f"{story}'s claim was added: the story sessions did "
                        "not run at once",
                    )
                )
            elif not _is_ancestor(run, added, after[0]):
                results.append(
                    Result(
                        "runs_overlapped", "", False,
                        f"the commit that added {story}'s claim is no ancestor "
                        f"of the one that removed {other}'s: the story "
                        "sessions did not run at once",
                    )
                )
    if results:
        return results
    return [
        Result(
            "runs_overlapped", "", True,
            "each story's claim was added before the other's was removed",
        )
    ]


def _claim_events(run: Run, path: str) -> "list[tuple[int, str, str]]":
    """Every ``(index, state, commit)`` of ``path`` on the remote's state
    branch, oldest first: ``index`` is the event's place in the whole
    chronological history of the branch, so the events of two claim files
    interleave by it."""
    if run.bare is None:
        return []
    done = _commit_states(run.bare, W.F)
    return [
        (position, states[path], commit)
        for position, (commit, states) in enumerate(reversed(done))
        if path in states
    ]


def _commit_states(bare, ref: str) -> "list[tuple[str, dict]]":
    done = W.bare_git(bare, "log", "--format=%H", "--name-status", "--no-renames", ref)
    if not done:
        return []
    history: list = []
    commit: "str | None" = None
    states: dict = {}
    for line in done.splitlines():
        line = line.strip()
        if not line:
            continue
        if len(line) == 40 and all(one in "0123456789abcdef" for one in line):
            if commit is not None:
                history.append((commit, states))
            commit, states = line, {}
        elif commit is not None:
            parts = line.split("\t")
            if len(parts) >= 2:
                states[parts[-1]] = parts[0]
    if commit is not None:
        history.append((commit, states))
    return history


def _is_ancestor(run: Run, younger: str, older: str) -> bool:
    done = subprocess.run(
        ["git", "merge-base", "--is-ancestor", younger, older],
        cwd=str(run.bare),
        env=W.bare_env(run.bare),
        capture_output=True,
        text=True,
    )
    return done.returncode == 0


def _check_no_refused_write(run: Run) -> list:
    """D8: none of ``CLAIM_CODES`` in a line of a clone's event log, in a
    tool result of its sessions' transcripts, or among the ``problems`` of
    ``vsdd status --json`` run on the clone after the run. The sessions are
    grouped by clone (``b-wave``'s session ran in B's root, through the
    link); what cannot be read is not measurable: failed, counted."""
    results: list = []
    for clone in _CLONES:
        sessions = [one for one in run.sessions if _clone_of(one) == clone]
        project = run.directory / clone / "project"
        places: "list[str]" = []

        lines, problem = _event_log(project)
        if problem and sessions:
            results.append(
                Result(
                    "no_refused_write", "", False,
                    f"not measurable: {clone}: {problem}",
                )
            )
        for line in lines:
            body = json.dumps(line)
            for code in CLAIM_CODES:
                if code in body:
                    places.append(f"{code} in {clone}'s event log")

        for session in sessions:
            for attempt in run.sessions[session].attempts:
                for _agent, records in attempt.transcripts.items():
                    for text in _tool_results(records):
                        for code in CLAIM_CODES:
                            if code in text:
                                places.append(
                                    f"{code} in a tool result of {session}"
                                )

        seen = run.statuses.get(clone)
        if not isinstance(seen, dict) or not isinstance(seen.get("problems"), list):
            results.append(
                Result(
                    "no_refused_write", "", False,
                    f"not measurable: {clone}: vsdd status gave no problems list"
                    + ("" if seen is None else f" ({list(seen)})"),
                )
            )
        else:
            body = json.dumps(seen["problems"])
            for code in CLAIM_CODES:
                if code in body:
                    places.append(f"{code} in {clone}'s status problems")
        if places:
            results.append(
                Result(
                    "no_refused_write", "", False,
                    f"{places[0]} (D8: a refused write to the other's unit)",
                )
            )
    if results:
        return results
    return [
        Result(
            "no_refused_write", "", True,
            "no clone's event log, transcript or status names a refused write",
        )
    ]


def _clone_of(session: str) -> str:
    """The clone a session ran in: the wave session ran in B's root, so its
    records are B's."""
    return "b" if session == _WAVE_RUN else session


def _event_log(project: Path) -> "tuple[list, str | None]":
    """The clone's event lines, read here: ``_event_lines`` of the probe
    skips a line that is not JSON and a missing log, and the D8 check may
    not. A line that is not JSON, or no log at all, is the problem."""
    directory = Path(project) / ".factory" / "local" / "events"
    paths = sorted(directory.glob("*.jsonl")) if directory.is_dir() else []
    if not paths:
        return [], f"no event log under {directory}"
    lines = []
    for path in paths:
        for number, line in enumerate(
            path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1
        ):
            if not line.strip():
                continue
            try:
                lines.append(json.loads(line))
            except ValueError:
                return [], f"a line of {path.name} is not JSON (line {number})"
    return lines, None


def _tool_results(records) -> "list[str]":
    """The text of every ``tool_result`` item of one agent's transcript:
    the only place a refused-write answer is worded. Record types of
    another kind say nothing of the product's refusals."""
    texts: "list[str]" = []
    for record in records or []:
        if not isinstance(record, dict) or record.get("type") != "user":
            continue
        content = (record.get("message") or {}).get("content") or []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "tool_result":
                texts.append(json.dumps(item.get("content")))
    return texts


# Part 2's checks (plan proof-team-2 3.5): each of these returns one result
# a session or a clone, is counted, and is tested on an end state W.to made.


def _check_origin_driver(run: Run) -> list:
    """For each session, the origin driver's verdict on its evidence (plan
    origin-proof 3.1): the real function, imported here, at the call
    (one arm: the tree holds origin_driver; a verdict an attempt does not
    carry is a failed, counted row -- 5.1, "not measurable";
    WR-proof-team-2-5)."""
    from tests.e2e import origin_driver as _OD

    return _per_session(run, _OD.check_origin_driver, "origin_driver")


def _check_stories_merged(run: Run) -> list:
    """One pull request a story, MERGED on the double, its ``merged`` the
    closure's ``merged_sha`` (plan 3.5; PT 32): each story of the overlay
    holds exactly one ``story/<id>`` pull request, the double merged it,
    and what it merged is the head the closure records."""
    from tests.doubles.gh import control

    results = []
    store = run.directory / "remote" / "gh"
    try:
        state = control.read(store)
    except Exception as exc:  # an unreadable store of the double
        return [
            Result("stories_merged", "", False, f"not measurable: {exc!r}")
        ]
    if not state:
        # the double's read answers {} for a store that is absent,
        # unreadable or corrupt: not measurable, never a quiet pass
        return [
            Result(
                "stories_merged", "", False,
                f"not measurable: the double's store at {store} is empty "
                "or unreadable",
            )
        ]
    pulls = state.get("pulls") or []
    if not isinstance(pulls, list):
        return [
            Result(
                "stories_merged", "", False,
                "not measurable: the double's pulls are no list "
                f"({type(pulls).__name__})",
            )
        ]
    for story in _stories():
        wanted = [
            pull for pull in pulls
            if str(pull.get("branch", "")).rstrip("/") == f"story/{story}"
        ]
        if not wanted:
            results.append(
                Result(
                    "stories_merged", "", False,
                    f"the double holds no pull request of story/{story}: the "
                    "stories did not go through the host",
                )
            )
            continue
        if len(wanted) > 1:
            results.append(
                Result(
                    "stories_merged", "", False,
                    f"the double holds {len(wanted)} pull requests of "
                    f"story/{story}: the delivery opened more than one",
                )
            )
            continue
        pull = wanted[0]
        if str(pull.get("state", "")).upper() != "MERGED":
            results.append(
                Result(
                    "stories_merged", "", False,
                    f"the pull request of story/{story} is "
                    f"{pull.get('state')!r}, not MERGED",
                )
            )
            continue
        closure = _closure_on_remote(run, story)
        sha = str(((closure.get("delivery") or {}).get("merged_sha")) or "")
        if not sha:
            results.append(
                Result(
                    "stories_merged", "", False,
                    f"the closure of {story} names no merged_sha: it is not "
                    "recorded as delivered",
                )
            )
            continue
        if str(pull.get("merged", "")) != sha:
            results.append(
                Result(
                    "stories_merged", "", False,
                    f"the pull request of story/{story} merged "
                    f"{str(pull.get('merged', ''))[:12]}, not the closure's "
                    f"merged sha {sha[:12]}",
                )
            )
    if results:
        return results
    return [
        Result(
            "stories_merged", "", True,
            "each story's pull request is MERGED at its closure's merged_sha",
        )
    ]


def _closure_on_remote(run: Run, subject: str) -> dict:
    """One closure record of the run's cycle on the remote's state branch;
    empty when it is not there."""
    record = W.tracked(run.bare, f"cycles/{run.cycle}/units/story.{subject}.json")
    return record if isinstance(record, dict) else {}


def _clone_identity(run: Run, clone: str) -> str:
    """The ``id`` of a clone's own record: the record lives in the clone's
    mount under ``.factory/local/`` and never leaves it, so the check reads
    it there. Empty when it cannot be read."""
    path = run.directory / clone / "project" / ".factory" / "local" / "clone.json"
    if not path.is_file():
        return ""
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return ""
    return str(record.get("id", "")) if isinstance(record, dict) else ""


def _claim_holder(run: Run, story: str) -> str:
    """The clone record's id that took the story's claim: the ``clone`` of
    the claim file's ``holder`` at the commit that added it on the remote's
    state branch (team-claims 3). Empty when the history or the record
    cannot be read."""
    path = f"cycles/{run.cycle}/claims/story.{story}.json"
    added = [one for one in _claim_events(run, path) if one[1] == "A"]
    if not added:
        return ""
    done = subprocess.run(
        ["git", "show", f"{added[0][2]}:{path}"],
        cwd=str(run.bare), env=W.bare_env(run.bare), capture_output=True, text=True,
    )
    if done.returncode != 0:
        return ""
    try:
        record = json.loads(done.stdout)
    except ValueError:
        return ""
    holder = record.get("holder") if isinstance(record, dict) else None
    return str(holder.get("clone", "")) if isinstance(holder, dict) else ""


def _check_merged_by(run: Run) -> list:
    """Each story's ``delivery.merged_by`` is the adoption's three-key
    answer — ``person``, ``clone``, ``how`` — with ``how`` ``gates`` and
    the person and the clone record id of the clone that merged (plan
    3.5; the adoption names its own merger: ``adopt.by_tool`` writes both
    keys, and no merged_by stands with person or clone empty). A merge is
    tied to the story's own claim: the merge was made by the clone whose
    record took the story's claim, and a merge by a stranger -- a clone
    record of the run that runs another story -- is named the same way
    (WR-proof-team-2-5). A merge the host made outside the tool is not
    ``gates`` here."""
    results = []
    ids = {clone: _clone_identity(run, clone) for clone in _CLONES}
    readable = True
    for clone, clone_id in ids.items():
        if not clone_id:
            readable = False
            results.append(
                Result(
                    "merged_by", "", False,
                    f"not measurable: {clone} holds no clone record with an id",
                )
            )
    for story in _stories():
        closure = _closure_on_remote(run, story)
        delivery = closure.get("delivery") or {}
        by = delivery.get("merged_by")
        if not isinstance(by, dict) or not by:
            results.append(
                Result(
                    "merged_by", "", False,
                    f"the closure of {story} names no merged_by",
                )
            )
            continue
        if not {"person", "clone", "how"} <= set(by):
            results.append(
                Result(
                    "merged_by", "", False,
                    f"{story}'s merged_by holds {sorted(by)}, not the three "
                    "keys person, clone, how",
                )
            )
            continue
        how = str(by.get("how", ""))
        if how != "gates":
            results.append(
                Result(
                    "merged_by", "", False,
                    f"{story}'s merged_by how is {how!r}, not gates",
                )
            )
            continue
        person = str(by.get("person", ""))
        clone_id = str(by.get("clone", ""))
        if not person or not clone_id:
            results.append(
                Result(
                    "merged_by", "", False,
                    f"{story}'s merged_by holds person {person!r} and clone "
                    f"{clone_id!r}: the tool's own merge names its person "
                    "and its clone",
                )
            )
            continue
        holder = _claim_holder(run, story)
        own = _clone_identity(run, _session_of(story))
        if not holder:
            results.append(
                Result(
                    "merged_by", "", False,
                    f"not measurable: no claim of {story} on the remote's "
                    "history names its holder",
                )
            )
        elif not own:
            results.append(
                Result(
                    "merged_by", "", False,
                    f"{story} is bound to no session of the run: its claim "
                    f"was taken by {holder!r} and no session of the run "
                    "holds its record",
                )
            )
        elif own and holder != own:
            results.append(
                Result(
                    "merged_by", "", False,
                    f"{story}'s claim was taken by {holder!r}, but "
                    f"{_session_of(story)!r} runs the story ({own!r} holds "
                    "its record)",
                )
            )
        elif clone_id != holder:
            results.append(
                Result(
                    "merged_by", "", False,
                    f"{story}'s merged_by names clone {clone_id!r}, but its "
                    f"claim was taken by {holder!r}",
                )
            )
    if results:
        return results
    if not readable:
        return results
    return [Result("merged_by", "", True,
                   "each closure's merged_by is the adoption's answer, "
                   "how gates")]


def _check_integration_holds(run: Run) -> list:
    """The overlay's oracle exits 0 in a checkout of the remote's
    integration head (plan 3.5): the wave, merged, does what its contracts
    say. The checkout is a fresh directory of this judge's own, removed
    after: no checkout of the run directory is read, and one a kill left
    behind blocks no next judge."""
    import shutil
    import tempfile

    oracle = W.TWO_STORIES / "oracle.py"
    if not oracle.is_file():
        return [Result("integration_holds", "", False,
                       "not measurable: the overlay holds no oracle")]
    branch = _integration_of(run)
    head = _remote_head(run, branch)
    if not head:
        return [Result("integration_holds", "", False,
                       "not measurable: the remote's integration head is unnamed")]
    checkout = tempfile.mkdtemp(prefix="team-integration-")
    try:
        done = subprocess.run(
            ["git", "clone", "-q", "--shared", str(run.bare), str(checkout), "-b",
             branch],
            cwd=str(run.directory),
            env=W.bare_env(run.bare),
            capture_output=True, text=True,
        )
        if done.returncode != 0:
            return [
                Result(
                    "integration_holds", "", False,
                    f"not measurable: no checkout of the integration head: "
                    f"{(done.stderr or done.stdout).strip()[:200]}",
                )
            ]
        answer = subprocess.run(
            [sys.executable, "-B", str(oracle)],
            cwd=str(checkout), capture_output=True, text=True, timeout=300,
            env={"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1"},
        )
        if answer.returncode != 0:
            return [
                Result(
                    "integration_holds", "", False,
                    f"the oracle does not hold at the integration head: "
                    f"{(answer.stdout or answer.stderr).strip()[:400]}",
                )
            ]
    finally:
        shutil.rmtree(checkout, ignore_errors=True)
    return [
        Result("integration_holds", "", True, "the oracle holds at the integration head")
    ]


def _integration_of(run: Run) -> str:
    """The name of the integration branch, from the one home: the sample
    project's own configuration, which the overlay loads unchanged."""
    import tomllib

    config = tomllib.loads(
        (NEXT / "tests" / "e2e" / "sample-project" / ".factory" / "factory.toml")
        .read_text(encoding="utf-8")
    )
    return str(config.get("branches", {}).get("integration") or "")


def _remote_head(run: Run, branch: str) -> str:
    done = subprocess.run(
        ["git", "rev-parse", "--verify", f"refs/heads/{branch}"],
        cwd=str(run.bare), env=W.bare_env(run.bare), capture_output=True, text=True,
    )
    return done.stdout.strip() if done.returncode == 0 else ""


def _check_no_claim_left(run: Run) -> list:
    """No claim file of the cycle is left on the remote (PT 32)."""
    left = W.claims(run, run.cycle)
    if left:
        return [
            Result(
                "no_claim_left", "", False,
                f"the cycle holds {', '.join(sorted(left))} claim(s) after the run",
            )
        ]
    return [Result("no_claim_left", "", True, "no claim of the cycle is left on the remote")]


def _check_nothing_aside(run: Run) -> list:
    """Nothing set aside on either clone (PT 32): the aside directory a
    sync writes is empty, and no status problem names an aside record. A
    clone whose local state cannot be read is not measurable: failed,
    counted, never a quiet pass."""
    results = []
    for clone in _CLONES:
        local = run.directory / clone / "project" / ".factory" / "local"
        if not local.is_dir():
            results.append(
                Result(
                    "nothing_aside", "", False,
                    f"not measurable: {clone} holds no .factory/local to read",
                )
            )
            continue
        aside = local / "aside"
        if aside.is_dir() and any(aside.rglob("*.json")):
            results.append(
                Result(
                    "nothing_aside", "", False,
                    f"{clone} holds records set aside under .factory/local/aside",
                )
            )
    if results:
        return results
    return [Result("nothing_aside", "", True, "neither clone holds a set-aside record")]


def _check_wave_gate(run: Run) -> list:
    """The wave's closure, closed by a run of B (PT 33). Absent with
    ``--only stories``: said, and not counted, so no count is pinned. A
    wave session the run asked for but that attempted nothing is not
    measurable: failed, counted, whatever the ``--only`` was not."""
    if _WAVE_RUN not in run.sessions:
        asked = (run.directory / _WAVE_RUN / "run.json").is_file()
        if asked:
            return [
                Result(
                    "wave_gate", "", False,
                    "not measurable: the wave session holds no attempt "
                    "(<dir>/b-wave/run.json names it, no attempt ran)",
                    True,
                )
            ]
        return [
            Result(
                "wave_gate", "", True,
                "absent: the wave session did not run (--only stories)",
                False,
            )
        ]
    subject = _wave_subject()
    closure = W.tracked(run.bare, f"cycles/{run.cycle}/units/wave.{subject}.json")
    if not isinstance(closure, dict) or not closure:
        return [
            Result(
                "wave_gate", "", False,
                f"the remote holds no closure of the wave {subject}",
            )
        ]
    if str(closure.get("state", "")) != "closed":
        return [
            Result(
                "wave_gate", "", False,
                f"the wave's closure is {closure.get('state')!r}, not closed",
            )
        ]
    return [Result("wave_gate", "", True, "the wave's closure is closed")]


def _wave_subject() -> str:
    """The wave the overlay's plan holds: the run's one wave."""
    waves = list(_overlay()["plan"]["waves"].keys())
    return waves[0] if waves else "W-01"


CHECKS = (
    ("session_ended", _check_session_ended),
    ("named_workflow_ran", _check_named_workflow_ran),
    ("tier_applied", _check_tier_applied),
    ("runs_overlapped", check_runs_overlapped),
    ("no_refused_write", _check_no_refused_write),
    ("origin_driver", _check_origin_driver),
    ("stories_merged", _check_stories_merged),
    ("merged_by", _check_merged_by),
    ("integration_holds", _check_integration_holds),
    ("no_claim_left", _check_no_claim_left),
    ("nothing_aside", _check_nothing_aside),
    ("wave_gate", _check_wave_gate),
)


# --------------------------------------------------------------------------
# The driver


def main(argv: "list[str] | None" = None) -> int:
    args = _parse(list(sys.argv[1:] if argv is None else argv))
    if not args.claude and "PYTEST_CURRENT_TEST" in os.environ:
        # ORCH-490: a test never reaches the default claude of the PATH
        # (the class of ORCH-417 and ORCH-420), even on a call that would
        # be refused later or that starts no session at all.
        return _refused(
            "the default claude is not played under a test: "
            "a test passes --claude <a stand-in>"
        )
    if args.child:
        return _child(args)
    if args.first not in (None, "", "story"):
        return _refused(
            f"unknown command {args.first!r}: story is the leg this driver runs"
        )
    only = args.only or ""
    if only not in ("", "stories"):
        return _refused(f"unknown --only {only!r}: stories is what this driver runs")
    wave_runs = only == ""
    if args.tier and args.tier not in _TIERS:
        return _refused(
            f"unknown --tier {args.tier!r}: the roster's tiers are "
            f"{', '.join(_TIERS)}"
        )
    if args.timeout is not None and args.timeout <= 0:
        return _refused(
            f"--timeout {args.timeout:g} is not a limit in minutes above zero"
        )
    directory = Path(args.dir or "").absolute()
    if not args.assert_only:
        problem = _refuse_directory(directory)
        if problem:
            return _refused(problem)
        problems = _refuse_platform(args, wave_runs)
        if problems:
            return _refused(problems[0])
    if args.assert_only:
        return _assert_only(args, directory)
    try:
        team = _make_team(directory)
    except (HarnessError, LoadFailed, LoadRefused) as exc:
        return _refused(_team_problem(exc))
    _link_wave_root(directory / _WAVE_RUN)
    for session in _STORY_RUNS + ((_WAVE_RUN,) if wave_runs else ()):
        _write_run_record(args, directory / session, _workflow_of(session))
    _seed_double_checks(team)
    for session in _STORY_RUNS:
        problem = _refuse_late(directory / session)
        if problem:
            return _refused(problem)
    limit = _limit(args)
    running: "list[_Child]" = []
    _install_signals(running)
    # D2: the wave session starts when both story sessions have ended.
    # Each child's limit is counted from its own start (5.2).
    try:
        for session in _STORY_RUNS:
            running.append(_spawn(directory / session, session, args, limit))
        for child in list(running):
            child.wait()
        if wave_runs:
            running.append(_spawn(directory / _WAVE_RUN, _WAVE_RUN, args, limit))
            running[-1].wait()
    except _Interrupted:
        return _interrupted(args, directory, team, running, wave_runs)
    finally:
        _restore_signals()
    run = Run(directory=directory, tier=args.tier or "cheap", team=team, bare=team.bare)
    for session in _STORY_RUNS:
        run.statuses[session] = _status(directory / session)
        run.sessions[session] = collect(directory / session)
    if wave_runs:
        run.sessions[_WAVE_RUN] = collect(directory / _WAVE_RUN)
    return _finish(args, run, {child.which: child.killed for child in running})


class _Interrupted(Exception):
    """A signal reached the driver while its children ran (5.2): the
    handler ended every live child by its pid."""


def _install_signals(running: "list[_Child]") -> None:
    """The parent's kill points (5.2): a signal ends each live child by its
    pid -- SIGTERM, then at most 30 s, then its group is killed -- the
    report is written and the driver exits 1. The children run in sessions
    of their own, so no signal reaches them but this one."""

    def on_signal(signum, _frame):
        for child in list(running):
            child.end()
        raise _Interrupted(f"signal {signum}")

    handlers: dict = {}
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        try:
            handlers[sig] = signal.signal(sig, on_signal)
        except (ValueError, OSError):
            pass
    globals()["_HANDLERS"] = handlers


def _restore_signals() -> None:
    for sig, handler in globals().get("_HANDLERS", {}).items():
        try:
            signal.signal(sig, handler)
        except (ValueError, OSError):
            pass


def _interrupted(args, directory: Path, team, running, wave_runs: bool) -> int:
    """The report of a signal: what the directory holds, the children the
    handler ended marked killed, exit 1 (5.2)."""
    run = Run(
        directory=directory,
        tier=args.tier or "cheap",
        team=team,
        bare=getattr(team, "bare", None),
    )
    for child in running:
        try:
            child.wait()
        except Exception:
            pass
        if child.which in _SESSION_ORDER:
            run.sessions[child.which] = collect(directory / child.which)
            try:
                run.statuses[child.which] = _status(directory / child.which)
            except Exception:
                run.statuses[child.which] = {}
    return _finish(args, run, {child.which: child.killed for child in running})


def _workflow_of(session: str) -> str:
    return "wave" if session == _WAVE_RUN else "story"


class _Child:
    """One child process, ended by its own pid at the limit (5.2). Its
    standard streams are kept in ``<dir>/.<run directory>-child.log`` for
    the report and the diagnosis."""

    def __init__(self, process: subprocess.Popen, which: str, limit: float, log: Path):
        self.process = process
        self.which = which
        self.limit = limit
        self.log = log
        # the child's own deadline, counted from its start (5.2), not from
        # the moment its parent comes to wait for it
        self.deadline = time.monotonic() + limit
        self.killed = False

    def wait(self) -> None:
        interrupted = False
        try:
            out, err = self.process.communicate(
                timeout=max(self.deadline - time.monotonic(), 1.0)
            )
        except subprocess.TimeoutExpired:
            self.killed = True
            _terminate(self.process)
            out, err = self._drained()
        except _Interrupted:
            # the signal handler already sent SIGTERM to this child's group
            out, err = self._drained()
            interrupted = True
        text = (out or "") + (err or "")
        try:
            self.log.write_text(text, encoding="utf-8")
        except OSError:
            pass
        if interrupted:
            # the signal must reach main, which writes the report and
            # returns 1 whatever the checks say (5.2); swallowing it here
            # would go on and spawn the next session
            raise _Interrupted(f"signal reached the driver at {self.which}")

    def end(self) -> None:
        """The parent's signal path (5.2): end this child by its pid. A
        child that ended on its own is left alone: it was not killed."""
        if self.killed:
            return
        if self.process.poll() is not None:
            return
        self.killed = True
        try:
            os.killpg(self.process.pid, signal.SIGTERM)
        except OSError:
            pass

    def _drained(self) -> "tuple[str, str]":
        """The streams of a child that was signalled: bounded, so a child
        that holds its pipes past its own end is killed, not waited out."""
        try:
            return self.process.communicate(timeout=30.0)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(self.process.pid, signal.SIGKILL)
            except OSError:
                pass
            try:
                return self.process.communicate(timeout=30.0)
            except (subprocess.TimeoutExpired, _Interrupted, OSError):
                return "", ""
        except (_Interrupted, OSError):
            return "", ""


def _terminate(process: subprocess.Popen) -> None:
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except OSError:
        return
    try:
        process.wait(timeout=30)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except OSError:
            pass
        process.wait(timeout=30)


def _spawn(run_dir: Path, which: str, args, limit: float) -> _Child:
    command = [
        sys.executable,
        "-B",
        str(Path(__file__).resolve()),
        "--child",
        str(run_dir),
        "--which",
        which,
        "--tier",
        args.tier or "cheap",
        "--claude",
        args.claude or "claude",
    ]
    if args.timeout:
        command += ["--timeout", str(args.timeout)]
    if args.claude_home:
        command += ["--claude-home", str(args.claude_home)]
    command += ["--plugin-source", str(RU.plugin_source())]
    process = subprocess.Popen(
        command,
        cwd=str(NEXT),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
        text=True,
    )
    return _Child(process, which, limit, run_dir.parent / f".{run_dir.name}-child.log")


def _child(args) -> int:
    """One session of one run directory: the driver's own form, in its main
    thread (``run_attempt`` sets a signal handler)."""
    run_dir = Path(args.child).absolute()
    record = run_record(run_dir)
    probe, options = _session_probe(args, run_dir, str(record.get("tier") or "cheap"))
    attempt = run_attempt(probe, run_dir, options)
    print(f"attempt-{attempt.n} of {run_dir.name} exited {attempt.exit_code}")
    return 0


def _session_probe(args, run_dir: Path, tier: str) -> "tuple[Probe, dict]":
    if args.which == _WAVE_RUN:
        prompt, workflow = "/vsdd-factory:wave", "wave"
    else:
        subjects = _stories()
        subject = subjects[0] if args.which == "a" else subjects[-1]
        prompt, workflow = f"/vsdd-factory:story {subject}", "story"
    probe = Probe(
        name=f"team-{workflow}",
        prompt=prompt,
        overlay="two-stories",
        workflow=workflow,
        allowed_tools=ST.ALLOWED_TOOLS,
        budget_usd=ST.BUDGET_USD,
        timeout_minutes=ST.TIMEOUT_MINUTES,
        agent_budget=ST.PROBE.agent_budget,
        env=_session_environment(run_dir),
        checks=[],
    )
    source = (
        Path(args.plugin_source).absolute() if args.plugin_source else RU.plugin_source()
    )
    options = {
        "claude_bin": args.claude or "claude",
        "claude_home": Path(args.claude_home).absolute() if args.claude_home else None,
        "plugin_source": source,
        "timeout_seconds": 60.0 * _minutes(args),
        "budget_usd": probe.for_tier(ST.BUDGET_USD, tier),
    }
    return probe, options


def _minutes(args) -> float:
    """The session's limit: ``--timeout M`` minutes, else the story probe's
    own for the tier (RT 2.2)."""
    if args.timeout:
        return float(args.timeout)
    return float(ST.PROBE.for_tier(ST.TIMEOUT_MINUTES, args.tier or "cheap"))


def _limit(args) -> float:
    """The parent's wait for one child: its own limit, plus slack for the
    child's fixed steps (the plugin copy, the collect)."""
    return 60.0 * _minutes(args) + _CHILD_SLACK


def _session_environment(run_dir: Path) -> dict:
    """The session environment, key by key (RT 2.2; O7 10.3), built here:
    the double's directory first on the caller's ``PATH``; the double's
    state at ``<dir>/remote/gh``, absolute; the double's Python as the
    harness's ``Clone.env()`` gives it; and git held to the files of the
    session. Nothing else of the clone's environment: no ``HOME`` (the
    session signs in from the caller's), no harness ``bin``, no
    ``PYTHONPATH``, no ``TEAM_*``; each clone's identity and its
    ``insteadOf`` lie in its local git configuration."""
    directory = Path(run_dir).absolute().parent
    return {
        "PATH": os.pathsep.join([str(DOUBLE), os.environ.get("PATH", os.defpath)]),
        "GH_DOUBLE_STATE": str(directory / "remote" / "gh"),
        "GH_DOUBLE_PYTHON": sys.executable,
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_NOSYSTEM": "1",
    }


# --------------------------------------------------------------------------
# Refusals


def _refused(problem: str) -> int:
    print(f"refused: {problem}", file=sys.stderr)
    return 2


def _refuse_directory(directory: Path) -> "str | None":
    """A ``--dir`` that holds anything, or that lies in a work tree: the
    driver never resumes (5.2)."""
    if directory.exists() and not directory.is_dir():
        return f"the run directory is not a directory: {directory} (pass a new --dir)"
    if directory.exists() and any(directory.iterdir()):
        return f"the run directory holds something: {directory} (pass a new --dir)"
    probe = directory
    while probe != probe.parent:
        if (probe / ".git").exists():
            return f"the run directory lies in a git work tree: {directory}"
        probe = probe.parent
    return None


def _refuse_platform(args, wave_runs: bool) -> "list[str]":
    """The rows of RT 2.2 that hold before anything is made, in order:
    the version, the floor, build drift, the workflows the sessions run."""
    problems: list = []
    binary = args.claude or "claude"
    version = RU.claude_version(binary)
    if version is None:
        return [f"{binary} --version printed no version"]
    floor = RU.MIN_CLAUDE_CODE
    if RU.version_tuple(version) < RU.version_tuple(floor):
        problems.append(f"claude {version} is below the roster's min_claude_code {floor}")
    drift = RU.build_drift()
    if drift:
        problems.append(f"tools/build.py --check reports drift: {drift}")
    source = RU.plugin_source()
    wanted = ["workflows/story.js"]
    if wave_runs:
        wanted.append("workflows/wave.js")
    for script in wanted:
        if not (source / script).is_file():
            problems.append(f"the plugin source holds no {script}: {source}")
    return problems


def _refuse_late(run_dir: Path) -> "str | None":
    """Once the team is made, for each story clone: the sandbox (item 41,
    through R1's one public binding) and the plugin's own validation."""
    sandboxed = RU.process_sandboxed(run_dir)
    if sandboxed:
        return sandboxed
    done = subprocess.run(
        [
            "sh",
            str(RU.plugin_source() / "bin" / "vsdd"),
            "-C",
            str(run_dir / "project"),
            "validate",
            "--json",
        ],
        capture_output=True,
        text=True,
        timeout=300,
    )
    if done.returncode != 0:
        detail = done.stderr.strip() or done.stdout.strip() or f"exit {done.returncode}"
        return f"the plugin refuses the loaded project: {detail[:400]}"
    return None


def _team_problem(exc: Exception) -> str:
    code = getattr(exc, "code", "")
    text = str(exc)
    return f"make_team: {code}: {text}" if code else f"make_team: {text}"


# --------------------------------------------------------------------------
# The world the sessions run in


def _make_team(directory: Path):
    from functools import partial

    from tests.team.harness import make_team

    return make_team(
        directory,
        project=partial(W.two_stories, root_name="project"),
        team=True,
        root_name="project",
    )


def _link_wave_root(wave_dir: Path) -> None:
    """``<dir>/b-wave`` with ``project`` a symbolic link to B's root (RT
    2.2): a run directory of its own for the wave session, sharing B's
    files."""
    wave_dir.mkdir(parents=True, exist_ok=True)
    link = wave_dir / "project"
    if not link.is_symlink():
        os.symlink(os.path.join("..", "b", "project"), link)


def _write_run_record(args, run_dir: Path, workflow: str) -> None:
    """The record a run directory holds before its first attempt, as
    ``RU::_save_run_record`` writes one for a fresh run: by a rename, with
    the tier, the budget, the limit and the version this call starts with
    (RT 2.2)."""
    tier = args.tier or "cheap"
    record = {
        "probe": "team",
        "tier": tier,
        "budget_usd": float(ST.PROBE.for_tier(ST.BUDGET_USD, tier)),
        "timeout_minutes": _minutes(args),
        "claude_version": RU.claude_version(args.claude or "claude") or "",
        "workflow": workflow,
        "attempts": [],
        "cost_usd": 0.0,
        "warnings": [],
    }
    _atomic_json(run_dir / "run.json", record)


def _seed_double_checks(team) -> None:
    """The checks of pull requests 1 and 2 set to ``pass`` in the double's
    state, so a delivery's pull request merges."""
    from tests.doubles.gh import control

    control.set_checks(team.store, {"1": [{"name": "ci", "bucket": "pass", "link": ""}]})
    control.set_checks(team.store, {"2": [{"name": "ci", "bucket": "pass", "link": ""}]})


def _status(run_dir: Path) -> dict:
    """``vsdd status --json`` on a clone after the sessions, through that
    run directory's plugin copy, in the session environment (RT 2.2) --
    never under a clone's shifted clock. A status that cannot be had is an
    empty answer: the D8 check reads it as not measurable, and the driver
    still writes its report."""
    try:
        done = subprocess.run(
            [
                "sh",
                str(run_dir / "plugin" / "bin" / "vsdd"),
                "-C",
                str(run_dir / "project"),
                "status",
                "--json",
            ],
            capture_output=True,
            text=True,
            env=_session_environment(run_dir),
            timeout=300,
        )
    except (subprocess.TimeoutExpired, OSError):
        return {}
    try:
        return json.loads(done.stdout or "{}")
    except ValueError:
        return {}


# --------------------------------------------------------------------------
# The endings


def _finish(args, run: Run, killed: "dict[str, bool] | None" = None) -> int:
    ended = killed or {}
    attempts = []
    causes = []
    for index, session in enumerate(run.sessions, start=1):
        record = run_record(run.directory / session)
        entry = (record.get("attempts") or [{}])[-1]
        died = bool(entry.get("killed")) or bool(ended.get(session))
        attempts.append(
            {
                "n": index,
                "clone": session,
                "session_id": _last_session_id(run.sessions[session]),
                "exit_code": entry.get("exit_code"),
                "killed": died,
                "seconds": entry.get("seconds"),
                "cost_usd": entry.get("cost_usd"),
                "agent_starts": entry.get("agent_starts"),
            }
        )
        if died:
            causes.append({"n": index, "cause": "killed"})
        else:
            causes.append({"n": index, "cause": f"exit {entry.get('exit_code')}"})
    checks = _run_checks(run)
    failed: list = []
    for result in checks:
        if result.counted and not result.ok and result.name not in failed:
            failed.append(result.name)
    report = {
        "ok": not failed,
        "failed": failed,
        "checks": [result._asdict() for result in checks],
        "attempts": causes,
    }
    if getattr(args, "assert_only", False) and not getattr(args, "claude", None):
        version = ""  # ORCH-490: --assert-only reads no default claude
    else:
        version = RU.claude_version(getattr(args, "claude", None) or "claude") or ""
    record = {
        "leg": "team",
        "tier": run.tier,
        "claude_version": version,
        "cost_usd": round(sum(float(one.get("cost_usd") or 0.0) for one in attempts), 4),
        "attempts": attempts,
    }
    _atomic_json(run.directory / "attempt-1" / "report.json", report)
    _atomic_json(run.directory / "run.json", record)
    _print_report(record, report)
    return 0 if not failed else 1


def _assert_only(args, directory: Path) -> int:
    """Judge what the directory holds (5.2): a kept directory, read the
    same way the run would read it -- the bare repository under ``remote/``
    for the claim history, a status call per clone that ran, and only the
    directories that hold an attempt."""
    run = Run(
        directory=directory,
        tier=args.tier or "cheap",
        bare=directory / "remote" / "bare.git",
    )
    for session in _SESSION_ORDER:
        run_dir = directory / session
        if not (run_dir / "run.json").is_file():
            continue
        record = run_record(run_dir)
        if not (record.get("attempts") or []):
            continue
        run.sessions[session] = collect(run_dir)
        if _clone_of(session) == session:
            run.statuses[session] = _status(run_dir)
    return _finish(args, run)


def _last_session_id(evidence) -> str:
    return evidence.attempts[-1].session_id if evidence.attempts else ""


def _run_checks(run: Run) -> "list[Result]":
    """Every check of the table over the run; a raising check is failed,
    counted, the fault's repr -- around each check, and nowhere else."""
    results = []
    for name, fn in CHECKS:
        try:
            answers = fn(run)
        except Exception as exc:
            results.append(Result(name, "", False, f"not measurable: {exc!r}"))
            continue
        for answer in answers:
            if not answer.name:
                answer = answer._replace(name=name)
            results.append(answer)
    return results


def _print_report(record: dict, report: dict) -> None:
    print(
        json.dumps(
            {
                "leg": record["leg"],
                "tier": record["tier"],
                "ok": report["ok"],
                "failed": report["failed"],
                "attempts": record["attempts"],
            },
            indent=2,
        )
    )


def _atomic_json(path: Path, data) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def _parse(argv: list) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="team_run.py",
        description="the two-session run of the team proof (plan proof-team-1 3.5)",
    )
    parser.add_argument("first", nargs="?", help="a first word, ignored: a leg's argv")
    parser.add_argument("--dir", help="the run directory, made fresh")
    parser.add_argument("--tier", help="cheap or roster; cheap by default")
    parser.add_argument("--timeout", type=float, help="each session's limit, in minutes")
    parser.add_argument("--claude", help="the claude binary; claude by default")
    parser.add_argument(
        "--claude-home", help="the config directory a session signs in from"
    )
    parser.add_argument(
        "--only", help="restrict the run: stories runs the two story sessions"
    )
    parser.add_argument(
        "--assert-only",
        action="store_true",
        help="judge what the directory holds; start no session",
    )
    parser.add_argument("--child", help="internal: run one session of this run directory")
    parser.add_argument("--which", help="internal: a, b or b-wave")
    parser.add_argument(
        "--plugin-source",
        help="internal: the plugin source the session's copy is made from",
    )
    return parser.parse_args(argv)


if __name__ == "__main__":
    sys.exit(main())
