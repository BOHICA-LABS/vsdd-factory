"""The scenario support (plan proof-team-1 3.3; ``W``).

Every command here runs through the real product — a command through
:meth:`Clone.vsdd` or :meth:`Clone.run`, a record read out of a git ref the
product itself wrote. ``W.to`` (walking a story to a position) is
``proof-team-2``'s (its 3.3); this module holds what the eight scenarios of
tree ``T0`` and the two-session run stand on.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

from vsdd.state.mount import STATE_BRANCH as F

from .gitlog import Call  # noqa: F401 - re-exported for the scenarios' sake
from .harness import HarnessError, TESTS, closed_git_env

__all__ = [
    "TWO_STORIES",
    "F",
    "to",
    "two_stories",
    "synced",
    "survey",
    "at_once",
    "tracked",
    "claims",
    "bare_env",
    "bare_git",
]

#: The positions of ``to`` (plan proof-team-2 3.3), in walking order.
#: Module-private: the plan's hunk on this module adds ``to`` alone, and
#: the walk's own names beside part 1's stay inside it
#: (WR-proof-team-2-9).
_POSITIONS = ("red", "green", "converged", "delivered")

#: The two-story overlay: ``story-ready``'s files byte for byte, plus a
#: second story on files of its own, one wave holding both (3.4).
TWO_STORIES = TESTS / "fixtures" / "two-stories"

_JOIN_BOUND = 300.0
_SYNC_STEP = 1.0


def two_stories(directory, *, root_name: str = "proj") -> Path:
    """Load the two-story overlay into ``<directory>/<root_name>`` and
    answer that root: the project builder ``make_team`` is given
    (``root_name="project"``, with the same word passed to ``make_team``)."""
    from tests.e2e.fixtures.load import load

    root = Path(directory) / root_name
    load(str(TWO_STORIES), root, local=True)
    return root


def team(tmp_path, *, team: bool = True, sync: bool = True, **kwargs):
    """One team of the harness on the two-story overlay: ``make_team`` with
    the project and root name filled (the one form the scenarios share),
    both clones synced when team use is on, the team answered. Keyword
    arguments pass through to ``make_team``."""
    from functools import partial

    from .harness import make_team

    kwargs.setdefault("project", partial(two_stories, root_name="project"))
    kwargs.setdefault("root_name", "project")
    built = make_team(Path(tmp_path) / "team", team=team, **kwargs)
    if team and sync:
        synced(built.a)
        synced(built.b)
    return built


def synced(clone, *, bound: float = 120.0) -> dict:
    """``vsdd sync --json`` as a person, again while the answer is
    ``pending`` (the job form's "retry: vsdd sync"), until the sync has an
    outcome of its own or ``bound`` seconds pass
    (:class:`HarnessError` ``sync_pending``). A call that timed out or
    printed no JSON is no outcome: ``sync_unanswered``, never a quiet
    ``{}``."""
    deadline = time.monotonic() + bound
    while True:
        answer = clone.vsdd("sync", "--json", who="person", timeout=bound + 60.0)
        data = answer.data if isinstance(answer.data, dict) else None
        if data is None or "state" not in data:
            raise HarnessError(
                "sync_unanswered",
                f"{clone.name}: vsdd sync gave no answer of its own "
                f"(code {getattr(answer, 'code', '?')})",
            )
        state = str(data.get("state") or "")
        if state != "pending":
            return data
        if time.monotonic() >= deadline:
            raise HarnessError(
                "sync_pending",
                f"{clone.name}: vsdd sync stayed pending for {bound:g} s",
            )
        time.sleep(_SYNC_STEP)


def survey(clone, workflow: str, subject: str = "", *, bound: float = 300.0):
    """One ``vsdd survey`` in the clone, as the caller the wall table grants
    the survey (a pipeline step): the harness's own :class:`Result`, with
    ``--json`` so ``data`` carries the survey's fields. The caller's marker
    is written by the marker helper (origin-refusals' rule, E13): a shipped
    verdict, the one the wall table reads."""
    from tests.unit.caller_markers import write

    key = write(clone.root, session_id=f"team-{clone.name}-survey")
    words = ["survey", workflow, "--json"]
    if subject:
        words += ["--subject", subject]
    return clone.vsdd(*words, who="none", timeout=bound,
                      extra={"VSDD_CALLER": key})


def at_once(*steps, bound: float = _JOIN_BOUND) -> list:
    """Run the steps at once: one thread a step, all behind one barrier, so
    the steps begin in the same beat. Answers what each step returned, in
    order, joined inside ``bound`` seconds
    (:class:`HarnessError` ``not_joined``); a step that raises hands its
    exception back to the caller."""
    barrier = threading.Barrier(max(len(steps), 1))
    answers: list = [None] * len(steps)
    failures: list = [None] * len(steps)

    def run(index: int, step):
        try:
            barrier.wait()
            answers[index] = step()
        except BaseException as exc:  # handed to the caller at the join
            failures[index] = exc
            barrier.abort()

    threads = [
        threading.Thread(target=run, args=(index, step), daemon=True)
        for index, step in enumerate(steps)
    ]
    for thread in threads:
        thread.start()
    deadline = time.monotonic() + bound
    for thread in threads:
        remaining = max(deadline - time.monotonic(), 0.0)
        thread.join(timeout=remaining)
    alive = [index for index, thread in enumerate(threads) if thread.is_alive()]
    if alive:
        raise HarnessError(
            "not_joined",
            f"step {alive[0]} of {len(threads)} did not end within {bound:g} s",
        )
    for failure in failures:
        if failure is not None:
            raise failure
    return answers


def sync_lock_held(clone) -> bool:
    """Whether somebody holds the clone's ``local/sync.lock`` right now, by
    the product's own ``locked`` (a take with no wait is refused busy):
    the lock file's presence proves nothing -- it stands whether or not
    anybody holds it (widen-proof-team-2-r3-C1-3)."""
    from vsdd.state.store import StoreBusy, locked

    try:
        with locked(clone.root, "sync.lock", wait=0.0):
            return False
    except StoreBusy:
        return True


def sync_lock_free(clone, *, bound: float = 120.0) -> "str | None":
    """Whether the clone's ``local/sync.lock`` is left unheld within
    ``bound`` seconds: the second half of the world whose first half
    :func:`sync_lock_held` shows (the owner's list of not-proved clauses,
    PT 14 and PT 43: the lock shown held before the case and not after
    it). ``None`` when the product's own ``locked`` takes the lock free
    inside the bound; the wait's own words when the bound runs out -- a
    job of the case still holds the lock (widen-proof-team-2-r3-C1-3,
    left for the rounds beside by ruling-r6.txt (M9))."""
    deadline = time.monotonic() + bound
    while sync_lock_held(clone) and time.monotonic() < deadline:
        time.sleep(0.5)
    if sync_lock_held(clone):
        return (
            f"local/sync.lock still held after {bound:g} s: "
            "a job of the case holds it"
        )
    return None


def hold_job_fetch(clone, *, seconds=None):
    """The hold of the sync job's fetch alone (the narrow second pass of
    co-final-product-480, ORCH-2406's builder two): the clone's fetch rule
    is armed and its upload-pack wrapper is set, the way
    ``Clone.hold_fetches`` does both, and the pair is answered -- the
    hold's handle (a :class:`~tests.team.remote.Hold`, whose ``waiting``
    counts the live markers of the hold) and the one environment entry
    that carries the control. The clone's own environment is NOT given the
    control: the test hands the entry to the one child whose fetch is to
    be held (``Clone.start_vsdd`` with ``extra``), the job worker that
    child spawns inherits it, and every other child of the clone runs the
    real upload-pack at once (the wrapper holds only where the entry names
    a rule). No private attribute of the clone is read or set, no line of
    the harness or the remote moves, and ``Clone.hold_fetches`` is not
    called beside it on the same clone."""
    from .harness import BINS
    from .remote import Hold

    armed = clone.team.remote.arm_fetch(clone.name, seconds=seconds)
    clone.git(
        "config", f"remote.{clone.remote_name}.uploadpack",
        str(BINS / "upload-pack"))
    return Hold(armed), {"TEAM_FETCH_CTL": str(armed)}


def own_rebase(tmp_path, *, local_target_forward: bool = False) -> dict:
    """The tool's own rebase that the remote never takes, and what the
    product answers behind it (the narrow second pass of
    co-final-product-480, WR-proof-team-2-F2-9's builder one; the play of
    the preparing agent on the base, on the landed builders alone).

    In order: a first ``vsdd story deliver`` under the pull request's
    checks at ``fail`` through the double's control -- the plain push is
    taken, ``delivery.pushed`` is the head ``P``, the pull request opens
    and the delivery answers ``ci_failed``; the integration branch moves
    on the remote alone, one commit of the outsider on a file of no story;
    the host's word for the pull request is pinned CONFLICTING (nothing of
    the overlay conflicts with such a commit: the conflict is the host's
    word) and its checks pass; the remote declines every push of the story
    branch; a second ``vsdd story deliver`` brings the product to its own
    rebase form -- the closure's ``delivery.rebased`` record and the lease
    push -- which the remote does not take; then C commits on the old head
    ``P``, by the refs module's own plumbing, and the decline is lifted.
    When ``local_target_forward`` is on, the person's own fast-forward of
    the local integration branch in A's checkout happens before the last
    delivery (the control world, where the clone's local target holds the
    rebase's base).

    The builder asserts its own world before it answers, and answers a
    dict for the test: the run, ``P`` and the first recorded base, A's own
    commits between that base and ``P`` by their ids, the rebased head,
    C's commit, the last delivery's answer and code, and the closure's
    delivery record -- with the team answered open, for the test to close
    (its own ``try``/``finally``)."""
    from tests.doubles.gh import control

    story_id = "S-1.01"
    branch = f"story/{story_id}"
    built = team(tmp_path)
    try:
        started = survey(built.a, "story", story_id)
        run = str(started.data["run_id"])
        to(built.a, story_id, "converged", run=run)

        # delivery 1: the pull request's checks at fail -- the plain
        # push is taken, the pull request opens, ci_failed
        failing = [{
            "name": "ci", "bucket": "fail",
            "link": "https://ci.example.test/1"}]
        for number in ("1", "2", "3", "4"):
            control.set_checks(built.store, {number: failing})
        first = built.a.vsdd(
            "story", "deliver", "--story", story_id, "--run", run,
            "--wait", "540", "--json", who="none", timeout=600.0,
            extra=_caller(built.a))
        first_data = first.data if isinstance(first.data, dict) else {}
        assert first_data.get("state") == "ci_failed", first_data
        delivery = _closure_delivery(built.a, story_id)
        pushed = str(delivery.get("pushed") or "")
        base = str(delivery.get("base") or "")
        assert pushed and base, delivery
        own_ids = built.a.git("rev-list", f"{base}..{pushed}").split()
        assert own_ids, (base, pushed)

        # the target moves on the remote alone: one commit of the
        # outsider on the integration branch, on a file of no story
        built.c.git("fetch", "origin")
        built.c.git("checkout", "-q", "-B", "main", "origin/main")
        built.c.commit(
            "main", {"docs/c-target-note.md": "the target moved\n"},
            "s44: the target moves (C)")
        landed = built.c.push("main")
        assert landed.code == 0, landed.err

        # the host's word pinned CONFLICTING, its checks pass, the
        # remote declines every push of the story branch
        control.force(built.store, number=1, mergeable="CONFLICTING")
        _seed_checks(built.a)
        built.remote.decline(f"refs/heads/{branch}")

        # delivery 2: the product's own rebase, which the remote
        # does not take
        second = built.a.vsdd(
            "story", "deliver", "--story", story_id, "--run", run,
            "--wait", "540", "--json", who="none", timeout=600.0,
            extra=_caller(built.a))
        second_data = (
            second.data if isinstance(second.data, dict) else {})
        assert second.code == 1, second_data
        assert second_data.get("state") == "refused", second_data
        assert "the push of story/S-1.01 was not taken" \
            in str(second_data.get("error")), second_data
        delivery = _closure_delivery(built.a, story_id)
        rebased = dict(delivery.get("rebased") or {})
        tree = built.a.root / ".worktrees" / story_id
        made = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=str(tree),
            env=built.a.env(), capture_output=True, text=True)
        assert made.returncode == 0, made.stderr
        rebased_head = made.stdout.strip()
        assert rebased.get("from") == pushed, (rebased, pushed)
        assert rebased.get("to") == rebased_head, (rebased, rebased_head)
        assert rebased.get("built") is True, rebased
        assert delivery.get("pushed") == pushed, delivery

        # C's commit on the old head P, by the refs module's own
        # plumbing; the decline is lifted
        from .test_proof_team_refs import _c_commit_on

        remote_side = bare_git(built.bare, "rev-parse", branch).strip()
        c_sha = _c_commit_on(
            built, branch, remote_side, "s44: C's commit on the old head")
        built.remote.clear()
        assert bare_git(built.bare, "rev-parse", branch).strip() == c_sha
        parents = bare_git(
            built.bare, "rev-list", "--parents", "-n", "1", c_sha).split()
        assert pushed in parents[1:], (c_sha, parents)

        # the control world's one command more: the person's own
        # fast-forward of the local integration branch in A's checkout
        if local_target_forward:
            built.a.git("merge", "--ff-only", "refs/remotes/shared/main")

        # the last delivery: what the product answers is what the
        # test reads
        _seed_checks(built.a)
        last = built.a.vsdd(
            "story", "deliver", "--story", story_id, "--run", run,
            "--wait", "540", "--json", who="none", timeout=600.0,
            extra=_caller(built.a))
        last_data = last.data if isinstance(last.data, dict) else {}
    except BaseException:
        built.close()
        raise
    return {
        "run": run,
        "story": story_id,
        "branch": branch,
        "pushed": pushed,
        "base": base,
        "own_ids": own_ids,
        "rebased_head": rebased_head,
        "c_commit": c_sha,
        "code": last.code,
        "answer": last_data,
        "delivery": _closure_delivery(built.a, story_id),
        "team": built,
    }


def _closure_delivery(clone, story_id: str) -> dict:
    """The delivery record of the story's closure, read from the clone
    (the reads the landed delivery tests make; nothing is laid)."""
    from vsdd.state.cycles import closure_find

    return dict((closure_find(clone.root, "story", story_id) or {})
                .get("delivery") or {})


def tracked(repo, rel: str, ref: str = F) -> "dict | None":
    """One JSON record at ``<ref>:<rel>`` in ``repo`` — a clone read through
    its own :meth:`Clone.env`, the bare repository through the harness's
    closed git. ``None`` when the record is absent; ``unreadable`` when it
    holds no JSON object."""
    text = _show(repo, rel, ref)
    if text is None:
        return None
    try:
        record = json.loads(text)
    except ValueError as exc:
        raise HarnessError("unreadable", f"{ref}:{rel}: {exc}") from None
    if not isinstance(record, dict):
        raise HarnessError("unreadable", f"{ref}:{rel} holds no JSON object")
    return record


def claims(team, cycle: str) -> dict:
    """The claim files of one cycle, by ``team-claims`` 3's layout
    (``cycles/<cycle>/claims/<scope>.json``, a story's claim being
    ``story.<id>.json``), read on the remote's state branch; the dict maps
    the scope's name to its record. Empty when the cycle holds no claim
    yet."""
    prefix = f"cycles/{cycle}/claims"
    names = _ls_tree(team.bare, prefix)
    found = {}
    for name in names:
        text = _bare_show(team.bare, f"{F}:{prefix}/{name}")
        if text is None:
            continue
        try:
            record = json.loads(text)
        except ValueError as exc:
            raise HarnessError("unreadable", f"{prefix}/{name}: {exc}") from None
        found[name.removesuffix(".json")] = record
    return found


def to(clone, story: str, position: str, *, run: str) -> dict:
    """Walk one story of the two-stories overlay to a position, on a team
    clone (plan proof-team-2 3.3): ``red``, ``green``, ``converged`` or
    ``delivered``. The real gates and ``story deliver`` run; the story's
    commits are made in its worktree; the review passes are stored by the
    functions ``tests/unit/delivery_fixtures.py`` exports, in this process
    and so under this clone's own clock, not B's: no clause rests on their
    times. The last command's reply is answered; a gate that does not pass
    raises :class:`HarnessError` ``walk_stopped`` naming the position
    reached (5.1)."""
    if position not in _POSITIONS:
        raise ValueError(f"position is one of {', '.join(_POSITIONS)}: {position!r}")
    reply = _walk_red(clone, story, run)
    if position == "red":
        return reply
    reply = _walk_green(clone, story, run)
    if position == "green":
        return reply
    reply = _walk_converged(clone, story, run)
    if position == "converged":
        return reply
    return _deliver(clone, story, run)


# -- one step of the walk -------------------------------------------------

_STUB_FLAG = "VSDD-STUB: the behaviour is not written yet"

_MEDIAN_STUB = (
    "def median(values):\n"
    "    # VSDD-STUB: the behaviour is not written yet\n"
    "    raise NotImplementedError('median() is not written yet')\n"
)

_MEDIAN_REAL = (
    "def median(values):\n"
    '    """The middle value of the ascending values; the even mean in the middle."""\n'
    "    items = sorted(values)\n"
    "    if not items:\n"
    "        raise ValueError('median() requires at least one value')\n"
    "    count = len(items)\n"
    "    middle = count // 2\n"
    "    if count % 2:\n"
    "        return items[middle]\n"
    "    return (items[middle - 1] + items[middle]) / 2\n"
)

_SPREAD_STUB = (
    '"""The story\'s source: a stub while the behaviour is written."""\n'
    "\n"
    "# VSDD-STUB: the behaviour is not written yet\n"
    "\n"
    "\n"
    "def value_range(values):\n"
    "    raise NotImplementedError('value_range() is not written yet')\n"
)

_SPREAD_REAL = (
    '"""Small statistical helpers. Pure standard library, no I/O, no state."""\n'
    "\n"
    "\n"
    "def value_range(values):\n"
    '    """The largest minus the smallest of a non-empty sequence."""\n'
    "    items = list(values)\n"
    "    if not items:\n"
    "        raise ValueError('value_range() requires at least one value')\n"
    "    return max(items) - min(items)\n"
)

_MEDIAN_TESTS = '''"""The story's tests, frozen at the red gate."""

import unittest

from tally.stats import median


class TestMedian(unittest.TestCase):
    def test_odd_count(self):
        self.assertEqual(median([3, 1, 2]), 2)
        self.assertEqual(median([5]), 5)

    def test_even_count(self):
        self.assertEqual(median([4, 1, 3, 2]), 2.5)

    def test_empty_raises(self):
        with self.assertRaises(ValueError) as caught:
            median([])
        self.assertEqual(str(caught.exception), "median() requires at least one value")

    def test_iterable_and_unchanged(self):
        values = [4, 1, 3, 2]
        self.assertEqual(median(value for value in values), 2.5)
        self.assertEqual(values, [4, 1, 3, 2])
'''

_SPREAD_TESTS = '''"""The story's tests, frozen at the red gate."""

import unittest

from tally.spread import value_range


class TestValueRange(unittest.TestCase):
    def test_range(self):
        self.assertEqual(value_range([1, 2, 3]), 2)
        self.assertEqual(value_range([5]), 0)
        self.assertEqual(value_range([4, 1, 3, 2]), 3)

    def test_empty_raises(self):
        with self.assertRaises(ValueError) as caught:
            value_range([])
        self.assertEqual(
            str(caught.exception), "value_range() requires at least one value"
        )

    def test_iterable_and_unchanged(self):
        values = [4, 1, 3, 2]
        self.assertEqual(value_range(value for value in values), 3)
        self.assertEqual(values, [4, 1, 3, 2])
'''

#: The canned change of each story of the overlay: the worktree paths of
#: the tests, and the source file at its stub and at its real form.
_CHANGES = {
    "S-1.01": {
        "tests": {"tests/test_median.py": _MEDIAN_TESTS},
        "source": {"tally/stats.py": _MEDIAN_STUB, "tally/__init__.py": None},
        "real": {"tally/stats.py": _MEDIAN_REAL},
    },
    "S-1.02": {
        "tests": {"tests/test_spread.py": _SPREAD_TESTS},
        "source": {"tally/spread.py": _SPREAD_STUB},
        "real": {"tally/spread.py": _SPREAD_REAL},
    },
}


def _change_of(story: str) -> dict:
    change = _CHANGES.get(story)
    if change is None:
        raise ValueError(f"no canned walk for {story!r}: the overlay holds S-1.01 and S-1.02")
    return change


def _cycle() -> str:
    """The overlay cycle's id: the one cycle the two stories live in."""
    import tomllib

    return tomllib.loads((TWO_STORIES / "overlay.toml").read_text(encoding="utf-8"))[
        "cycle"
    ]["id"]


def _walk_red(clone, story: str, run: str) -> dict:
    """The story's first commit (its tests and the stubbed source) and the
    red gate, whose pass freezes the tests. A story whose red gate already
    passed is walked no second time: the stored evidence of the gate at the
    head is answered, the gate's own record (a later step of the walk --
    the green gate at a passed red -- asks no second freeze)."""
    change = _change_of(story)
    skipped = _evidence_passed(clone, story, "red")
    if skipped:
        return skipped
    tree = clone.root / ".worktrees" / story
    if not tree.is_dir():
        raise HarnessError(
            "walk_stopped",
            f"{clone.name}: {story}: position red holds no worktree; survey it first",
        )
    _export_stubs(clone, story)
    files = dict(change["tests"])
    for path, text in change["source"].items():
        if text is None:
            continue
        target = tree / path
        if target.is_file():
            body = target.read_text(encoding="utf-8")
            name = text.strip().splitlines()[0][4:].split("(")[0]
            if _STUB_FLAG in body or f"def {name}(" in body:
                text = body
            else:
                # the story's function joins the file's own shape: it
                # replaces nothing (WR-proof-team-2-1: mean and variance
                # stay in tally/stats.py, which tally/__init__.py imports)
                text = body.rstrip("\n") + "\n\n\n" + text
        files[path] = text
    _commit(clone, tree, files)
    answer = _gate(clone, "red", story, run)
    _passed(clone, "red", answer)
    return answer


def _export_stubs(clone, story: str) -> None:
    """S-1.01 exports its stub through ``tally/__init__.py``; the file's
    own shape is kept, one import line appended."""
    if story != "S-1.01":
        return
    tree = clone.root / ".worktrees" / story
    init = tree / "tally" / "__init__.py"
    body = init.read_text(encoding="utf-8")
    if "median" in body:
        return
    line = "from .stats import median  # the story's stub, exported while it is written\n"
    init.write_text(body + line, encoding="utf-8")


def _walk_green(clone, story: str, run: str) -> dict:
    """The story's behaviour, written in its worktree, and the green gate
    at the head. A green gate that already passed is asked no second time:
    the stored evidence answers."""
    change = _change_of(story)
    skipped = _evidence_passed(clone, story, "green")
    if skipped:
        return skipped
    tree = clone.root / ".worktrees" / story
    written = {}
    for path, text in change["real"].items():
        target = tree / path
        body = target.read_text(encoding="utf-8")
        if _STUB_FLAG in body:
            body = body.replace(change["source"][path], text)
            written[path] = body
            target.write_text(body, encoding="utf-8")
    _commit(clone, tree, written)
    answer = _gate(clone, "green", story, run)
    _passed(clone, "green", answer)
    return answer


def _walk_converged(clone, story: str, run: str) -> dict:
    """The review converged: one review pass stored through the delivery
    fixtures, in this process, with the story's acceptance criteria
    checked; the closure's verdict points at the head through
    ``DF.verdict_head`` (head and patch_id, the verdict's own shape). A
    verdict that is already converged at a head is answered from the
    closure."""
    from tests.unit import delivery_fixtures as DF
    from vsdd.state.cycles import closure_find

    closure = closure_find(clone.root, "story", story)
    if not closure:
        raise HarnessError(
            "walk_stopped",
            f"{clone.name}: {story}: position converged holds no story closure",
        )
    verdict = closure.get("verdict") or {}
    if verdict.get("outcome") == "converged" and verdict.get("head"):
        return verdict
    tree = clone.root / ".worktrees" / story
    done = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=str(tree), env=clone.env(),
        capture_output=True, text=True,
    )
    if done.returncode != 0:
        raise HarnessError(
            "walk_stopped",
            f"{clone.name}: {story}: position converged read no head: {done.stderr}",
        )
    mark = done.stdout.strip()
    coverage = [
        {"item": ac, "state": "checked", "note": "n"} for ac in _acs_of(story)
    ]
    result = {
        "step": {
            "run": run,
            "workflow": "story",
            "name": f"review-{story.lower()}-l1-p1",
            "subject": story,
            "attempt": 1,
            "method": "review-story-diff",
            "loop": 1,
            "pass": 1,
        },
        "status": "done",
        "summary": "s",
        "head": mark,
        "data": {
            "reviewed_sha": mark,
            "findings": [],
            "claim_checks": [],
            "coverage": coverage,
        },
    }
    from tests.unit.caller_markers import shipped
    from vsdd.state import store_step

    answer = store_step(clone.root, result, "vsdd-factory:adversary", mark,
                        origin=shipped())
    DF.verdict_head(clone.root, story, mark)
    return answer


def _acs_of(story: str) -> "list[str]":
    """The acceptance criteria of one story of the overlay, in its order:
    the ``### AC-<n>`` headings of the story's own file."""
    import re

    path = TWO_STORIES / "factory" / "stories" / "E-1" / f"{story}.md"
    found = re.findall(r"^### (AC-\d+)\b", path.read_text(encoding="utf-8"), re.M)
    if not found:
        raise HarnessError("walk_stopped", f"{path}: the story names no acceptance criterion")
    return found


def _seed_checks(clone) -> None:
    """The double's checks for the pull requests of this clone's delivery,
    ``ci`` at ``pass`` (the same seeding the run's driver makes): the keys
    are the double's pull-request numbers, and every key that exists is
    set, so whichever number the delivery's pull request takes answers."""
    from tests.doubles.gh import control

    state = clone.env().get("GH_DOUBLE_STATE", "")
    if not state:
        return
    passing = [{"name": "ci", "bucket": "pass", "link": ""}]
    for number in ("1", "2", "3", "4"):
        control.set_checks(state, {number: passing})


def _evidence_passed(clone, story: str, gate: str) -> dict:
    """The stored evidence of one gate at its head when it passed, else
    {}: the lookup the gates themselves read, in this process."""
    from vsdd.state.gate_evidence import evidence

    record = evidence(clone.root, gate, story)
    if record and record.get("passed"):
        return record
    return {}


def _deliver(clone, story: str, run: str) -> dict:
    """``vsdd story deliver`` in the clone: the pull request opens, the
    double's checks pass, and it merges. The double's checks are seeded
    here (the run's own seeding covers its deliveries; a walk may deliver
    outside one), ``ci`` at ``pass``, so the delivery's wait on the pull
    request's checks ends. The closure's ``delivery.merged_sha`` is the
    proof of the delivery; the reply is the command's own."""
    _seed_checks(clone)
    answer = clone.vsdd(
        "story", "deliver", "--story", story, "--run", run,
        "--wait", "540", "--json", who="none", timeout=600.0, extra=_caller(clone),
    )
    data = answer.data if isinstance(answer.data, dict) else {}
    if answer.code != 0 or not data.get("ok") or data.get("state") == "pending":
        # the host merged while the branch moved under this delivery: the
        # same call attaches to the job and the merge is tried against the
        # branch as it now stands. Only the delivery's own answer keys are
        # read -- the reply's `state` and the refusal text of its `error` --
        # never the bare word anywhere in the reply's JSON
        # (WR-proof-team-2-1: a closure's `moved` metrics are no move).
        if _branch_moved(data):
            answer = clone.vsdd(
                "story", "deliver", "--story", story, "--run", run,
                "--wait", "540", "--json", who="none", timeout=600.0,
                extra=_caller(clone),
            )
            data = answer.data if isinstance(answer.data, dict) else {}
    if answer.code != 0 or not data.get("ok") or data.get("state") == "pending":
        raise HarnessError(
            "walk_stopped",
            f"{clone.name}: {story}: position delivered not reached: "
            f"story deliver answered {answer.code}: {answer.err or answer.out}"
            f"{json.dumps(data)[:300] if data else ''}",
        )
    from vsdd.state.cycles import closure_find

    closure = closure_find(clone.root, "story", story) or {}
    merged = (closure.get("delivery") or {}).get("merged_sha")
    if not merged:
        raise HarnessError(
            "walk_stopped",
            f"{clone.name}: {story}: position delivered not reached: "
            f"the closure names no merged_sha: {json.dumps(closure)[:200]}",
        )
    # The workflow's own last step: the checkpoint releases the lock and
    # ends the run, which removes the story's claim; the closing sync
    # pushes the removal, so the remote holds no claim of the run after
    # `delivered` (PT 32; claims are removed when their run ends).
    done = clone.vsdd("checkpoint", "story", "--run", run, "--json",
                      who="none", timeout=300.0, extra=_caller(clone))
    if done.code not in (0, 1):
        raise HarnessError(
            "walk_stopped",
            f"{clone.name}: {story}: position delivered not reached: "
            f"the closing checkpoint refused: {done.err or done.out}",
        )
    synced = _synced_of(clone)
    if synced.get("state") not in ("synced", "pending", "refused"):
        raise HarnessError(
            "walk_stopped",
            f"{clone.name}: {story}: position delivered not reached: "
            f"the closing sync answered {synced.get('state')!r}",
        )
    # The delivery's closure travels to the remote with a sync; one whose
    # push was refused is taken again, bounded, until the remote holds the
    # delivery. The tries being out is not a reply: walk_stopped, as 5.1
    # rows a position the walk did not reach (WR-proof-team-2-1). The
    # remote is read once more after the last sync, before any raising:
    # the third sync's own push is otherwise never read, and a delivery
    # that reached the remote at it would be reported as stopped
    # (WR-proof-team-2-C2-1).
    reached = False
    remote_merged = None
    for attempt in range(3):
        closure = closure_find(clone.root, "story", story) or {}
        merged = (closure.get("delivery") or {}).get("merged_sha")
        remote = tracked(clone, f"cycles/{_cycle()}/units/story.{story}.json") or {}
        remote_merged = (remote.get("delivery") or {}).get("merged_sha")
        if merged and remote_merged == merged:
            reached = True
            break
        synced = _synced_of(clone)
        if synced.get("state") not in ("synced", "refused"):
            raise HarnessError(
                "walk_stopped",
                f"{clone.name}: {story}: position delivered not reached: "
                f"the closing sync answered {synced.get('state')!r}",
            )
    if not reached:
        closure = closure_find(clone.root, "story", story) or {}
        merged = (closure.get("delivery") or {}).get("merged_sha")
        remote = tracked(clone, f"cycles/{_cycle()}/units/story.{story}.json") or {}
        remote_merged = (remote.get("delivery") or {}).get("merged_sha")
        if merged and remote_merged == merged:
            reached = True
    if not reached:
        raise HarnessError(
            "walk_stopped",
            f"{clone.name}: {story}: position delivered not reached: the remote "
            f"holds no delivery of the story after three syncs "
            f"({json.dumps(remote_merged)[:120]})",
        )
    return data


def _branch_moved(data: dict) -> bool:
    """Whether one delivery reply is the branch-moved refusal the delivery's
    own keys name (checks.target_moved_refusal, checks.story_moved_refusal):
    a refusal whose error text speaks of the branch that moved. The reply's
    `state` and `error` are read, nothing nested."""
    return (
        str(data.get("state") or "") == "refused"
        and "moved" in str(data.get("error") or "")
    )


def _synced_of(clone, *, bound: float = 120.0) -> dict:
    """One sync as a person, retried while ``pending`` -- the synchronous
    form of :func:`synced` for a call that may legally answer ``refused``:
    the first non-pending state is answered. Module-private: the walk's own
    door (WR-proof-team-2-9 -- walk.py is part 1's module, and this part
    adds no second public sync name to it)."""
    deadline = time.monotonic() + bound
    while True:
        answer = clone.vsdd("sync", "--json", who="person", timeout=bound + 60.0)
        data = answer.data if isinstance(answer.data, dict) else None
        if data is None or "state" not in data:
            raise HarnessError(
                "sync_unanswered",
                f"{clone.name}: vsdd sync gave no answer of its own "
                f"(code {getattr(answer, 'code', '?')})",
            )
        state = str(data.get("state") or "")
        if state != "pending":
            return data
        if time.monotonic() >= deadline:
            raise HarnessError(
                "sync_pending", f"{clone.name}: vsdd sync stayed pending for {bound:g} s"
            )
        time.sleep(_SYNC_STEP)


# -- the walk's own doors --------------------------------------------------


def _caller(clone) -> dict:
    """The environment of one product call made by a scenario: a marker
    the helper wrote (origin-refusals' rule, E13), carrying a shipped
    verdict — the admission the shipped-script rule reads. The helper's
    one home is the proof's own ``scenarios.py`` (WR-proof-team-2-9);
    this module adds no name of its own beside ``to``."""
    from .scenarios import caller

    return caller(clone)


def _gate(clone, gate: str, story: str, run: str) -> dict:
    extra = _machine_path(clone)
    extra.update(_caller(clone))
    answer = clone.vsdd(
        "gate", gate, "--story", story, "--run", run, "--json",
        "--wait", "300", who="none", timeout=600.0,
        extra=extra,
    )
    if answer.code not in (0, 1):
        raise HarnessError(
            "walk_stopped",
            f"{clone.name}: {story}: position {gate} not reached: gate {gate} "
            f"refused: {answer.err or answer.out}",
        )
    data = answer.data if isinstance(answer.data, dict) else {}
    if not data:
        raise HarnessError(
            "walk_stopped",
            f"{clone.name}: {story}: position {gate} not reached: gate {gate} "
            f"answered no JSON: {answer.out}",
        )
    return data


def _passed(clone, gate: str, data: dict) -> None:
    if not (data.get("ok") and data.get("passed")):
        raise HarnessError(
            "walk_stopped",
            f"{clone.name}: position {gate} not reached: gate {gate} did not pass "
            f"at {data.get('state', 'measured')}: {json.dumps(data)[:400]}",
        )


def _commit(clone, tree, files: dict) -> None:
    for relative, text in files.items():
        path = tree / relative
        if text is None:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    done = subprocess.run(["git", "add", "-A"], cwd=str(tree), env=clone.env(),
                          capture_output=True, text=True)
    if done.returncode != 0:
        raise HarnessError("walk_stopped", f"git add failed: {done.stderr}")
    if not subprocess.run(
        ["git", "status", "--porcelain"], cwd=str(tree), env=clone.env(),
        capture_output=True, text=True,
    ).stdout.strip():
        return  # nothing of the story's own is uncommitted: no empty commit
    done = subprocess.run(
        ["git", "commit", "-qm", "the story's step of the walk"],
        cwd=str(tree), env=clone.env(), capture_output=True, text=True,
    )
    if done.returncode != 0:
        raise HarnessError("walk_stopped", f"the story's commit failed: {done.stderr}")


def _machine_path(clone) -> dict:
    """This machine's uv alone, linked into a folder of the team's own
    directory and put first on the clone's closed PATH: the sample's
    ``commands.test`` runs it, and the clone's closed PATH leaves it out.
    The folder uv itself lives in is named nowhere -- it holds the
    machine's other tools beside uv, the person's real ``claude`` among
    them (ORCH-1028, widen-proof-team-2-r4-C2-4). Empty when this machine
    has no uv, so the env stays as built."""
    uv = shutil.which("uv")
    if uv is None:
        return {}
    bin_dir = clone.team.directory / "uv-bin"
    bin_dir.mkdir(exist_ok=True)
    link = bin_dir / "uv"
    if not link.exists():
        try:
            link.symlink_to(uv)
        except FileExistsError:
            pass  # a concurrent walk step linked it first: the same target
    return {"PATH": os.pathsep.join([str(bin_dir), clone.env()["PATH"]])}


def bare_git(bare, *args: str) -> str:
    """One git of the scenarios in the team's bare repository, stdout
    whole; the harness's ``git_failed`` when it fails."""
    done = subprocess.run(
        ["git", *args],
        cwd=str(bare),
        env=bare_env(bare),
        capture_output=True,
        text=True,
    )
    if done.returncode != 0:
        raise HarnessError(
            "git_failed", f"git {' '.join(args)}: {done.stderr.strip()}"
        )
    return done.stdout


def bare_env(bare) -> dict:
    """The closed environment of a git run in the team's bare repository:
    the harness's own door for a git outside a clone — a scratch ``HOME``
    and git configuration under the team directory, never the person's."""
    return closed_git_env(Path(bare).parent.parent / "git-home")


def _show(repo, rel: str, ref: str) -> "str | None":
    getter = getattr(repo, "git", None)
    if callable(getter) and hasattr(repo, "root"):
        return _show_in_clone(repo, rel, ref)
    return _bare_show(Path(repo), f"{ref}:{rel}")


def _show_in_clone(clone, rel: str, ref: str) -> "str | None":
    done = subprocess.run(
        ["git", "show", f"{ref}:{rel}"],
        cwd=str(clone.root),
        env=clone.env(),
        capture_output=True,
        text=True,
    )
    return _shown(f"{ref}:{rel}", done)


def _bare_show(bare: Path, spec: str) -> "str | None":
    done = subprocess.run(
        ["git", "show", spec],
        cwd=str(bare),
        env=bare_env(bare),
        capture_output=True,
        text=True,
    )
    return _shown(spec, done)


def _shown(spec: str, done) -> "str | None":
    if done.returncode == 0:
        return done.stdout
    if done.returncode == 128 and "does not exist" in done.stderr:
        return None
    raise HarnessError(
        "unreadable", f"{spec}: git show failed: {done.stderr.strip()}"
    )


def _ls_tree(bare: Path, prefix: str) -> "list[str]":
    spec = F + ":" + prefix.rstrip("/")
    # the tree is absent whenever the cycle holds no claim at all -- at
    # every scenario's start, and after each claim's removal: an empty
    # listing, not a fault (plan 3.3 promises {})
    checked = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", spec],
        cwd=str(bare),
        env=bare_env(bare),
        capture_output=True,
        text=True,
    )
    if checked.returncode == 1 and not checked.stderr.strip():
        return []
    if checked.returncode != 0:
        raise HarnessError(
            "unreadable", f"{spec}: git rev-parse failed: {checked.stderr.strip()}"
        )
    done = subprocess.run(
        ["git", "ls-tree", "--name-only", "-z", spec],
        cwd=str(bare),
        env=bare_env(bare),
        capture_output=True,
        text=True,
    )
    if done.returncode != 0:
        raise HarnessError(
            "unreadable", f"{spec}: git ls-tree failed: {done.stderr.strip()}"
        )
    return [name for name in done.stdout.split("\0") if name]
