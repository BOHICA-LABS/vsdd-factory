"""The hand items of the verdict and of the story unit (T-ITEMS; plan
widen/wave-6/hand-commits.md 3.4, H3, H4; the matrix is ``RT`` T7), and the
commits on a story's branch that no step of the story recorded, written into
the closure's hand commits by the survey of the run that runs the story — its
own, or the wave's, the fast-route feature's or the maintain run's that
admitted it (ORCH-626)."""

from __future__ import annotations

import ast
import json
import subprocess
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.unit import story_ready
from tests.unit.test_verdicts import _ready as verdict_project
from tests.unit.test_verdicts import FINDING, _review_data
from vsdd.state import story_unit, verdicts
from vsdd.state.cycles import closure_update
from vsdd.state import handcommits as HC

SUBJECT = "S-9.01"
ADV = "vsdd-factory:adversary"
SEC = "vsdd-factory:security-reviewer"


def _git(tree, *args: str, author=("Bob Field", "bob@example.test")) -> str:
    done = subprocess.run(
        ["git", "-C", str(tree), "-c", f"user.name={author[0]}",
         "-c", f"user.email={author[1]}", *args],
        capture_output=True, text=True, check=True,
    )
    return done.stdout.strip()


def _hand_commit(tree, message="a commit by hand") -> str:
    target = tree / "by_hand.txt"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(f"written by hand: {message}\n", encoding="utf-8")
    _git(tree, "add", "by_hand.txt")
    _git(tree, "commit", "-qm", message)
    return _git(tree, "rev-parse", "HEAD")


def _hand_of(items, why="", row="story"):
    """A hand callable as ``_hand_source`` builds one, the row attached."""
    def hand(head):
        return items, why

    hand.row = row
    return hand


def _set_hand_commits(root, entries, *, cycle="c-1", story=SUBJECT):
    def mutate(record):
        delivery = record.setdefault("delivery", {})
        delivery["hand_commits"] = list(entries)

    closure_update(root, cycle, "story", story, mutate)


def _with_worktree(root):
    """The story's worktree, added when the project has none (the builder
    leaves the worktree to the caller, as ``test_verdicts._ready`` does)."""
    tree = root / ".worktrees" / SUBJECT
    if not (tree / ".git").exists():
        base = _git(root, "rev-parse", "develop")
        subprocess.run(
            ["git", "-C", str(root), "worktree", "add", "-b", f"story/{SUBJECT}",
             str(tree), base],
            check=True, capture_output=True,
        )
    return tree


def _tree(root):
    return root / ".worktrees" / SUBJECT


# ---------------------------------------------------------------- hi::unit --


def test_unit_items_held_undelivered_not_delivered(tmp_path):
    """Row 4 (H4): the story unit of a story not yet delivered carries the
    hand items its closure records, with each patch written; a delivered
    story (``merged_sha`` set) costs no git call and no file (D6)."""
    root = story_ready.make_project(tmp_path)
    tree = _with_worktree(root)
    hand = _hand_commit(tree)
    _set_hand_commits(root, [{"commit": hand, "author": "Bob Field <bob@example.test>"}])

    unit = story_unit.build(root, "c-1", SUBJECT)
    item = HC.item(hand)
    assert item in unit["review_items"]
    patch = root / ".factory" / "local" / "evidence" / SUBJECT / f"hand.{hand[:12]}.patch"
    assert patch.exists(), "the item's patch is beside the story's evidence"
    assert patch.read_text(encoding="utf-8").startswith("commit ")

    # Delivered: the guard on ``merged_sha`` — no hand items, no patch written.
    other = _hand_commit(tree, "a second by hand")
    patch_two = root / ".factory" / "local" / "evidence" / SUBJECT / f"hand.{other[:12]}.patch"

    def deliver(record):
        delivery = record.setdefault("delivery", {})
        delivery["merged_sha"] = _git(tree, "rev-parse", "HEAD")

    closure_update(root, "c-1", "story", SUBJECT, deliver)
    delivered = story_unit.build(root, "c-1", SUBJECT)
    assert not [one for one in delivered["review_items"]
                if isinstance(one, str) and HC.ITEM.match(one)], delivered["review_items"]
    assert not patch_two.exists()

    # The base unit, with no hand commits at all, is unchanged.
    base = story_unit.build(root, "c-1", SUBJECT)
    assert not [one for one in base["review_items"]
                if isinstance(one, str) and HC.ITEM.match(one)]


# ------------------------------------------------------------- hi::verdict --


def _review_record(run, head, *, name, method, agent, coverage, pass_=1):
    return {
        "step": {
            "run": run, "workflow": "story", "name": name, "subject": SUBJECT,
            "attempt": 1, "method": method, "loop": 1, "pass": pass_,
        },
        "agent_type": agent,
        "status": "done",
        "summary": "s",
        "head": head,
        "data": _review_data(head, coverage=coverage),
    }
    # (store_step is not used here: the pure rebuild reads the records as
    # the store writes them, and the walled test sets the same precedent.)


def test_verdict_items_checked_converges(tmp_path):
    """T7, ``checked``: a hand item the pass's reviewer marks ``checked``
    is accounted for, and the verdict is the one the base answers."""
    root, tree, base, run = verdict_project(tmp_path)
    head = _hand_commit(tree)
    item = HC.item(head)
    _set_hand_commits(root, [{"commit": head, "author": "Bob Field <bob@example.test>"}])
    records = [_review_record(run, head, name="review-a-l1-p1",
                              method="review-story-diff", agent=ADV,
                              coverage=[{"item": "AC-1", "state": "checked", "note": ""},
                                        {"item": item, "state": "checked", "note": ""}])]
    with_hand = verdicts.rebuild(records, subject=SUBJECT, cap=3, waived=[],
                                 acs=["AC-1"], changed=lambda a, b: None,
                                 hand=lambda h: ([item], ""))[ "verdict"]
    without = verdicts.rebuild(records, subject=SUBJECT, cap=3, waived=[],
                               acs=["AC-1"], changed=lambda a, b: None)["verdict"]
    assert with_hand["outcome"] == "converged"
    assert with_hand["coverage_missing"] == []
    assert without["outcome"] == with_hand["outcome"], "the checked item accounts"


def test_verdict_item_open_not_checkable_and_absent(tmp_path):
    """T7, ``not_checkable``, ``skipped`` and no entry: the pass stays open
    with ``coverage:<subject>:hand:<12>`` (the waiver's key)."""
    root, tree, base, run = verdict_project(tmp_path)
    head = _hand_commit(tree)
    item = HC.item(head)
    waiver = f"coverage:{SUBJECT}:{item}"

    for state in ("not_checkable", "skipped"):
        records = [_review_record(run, head, name="review-a-l1-p1",
                                  method="review-story-diff", agent=ADV,
                                  coverage=[{"item": "AC-1", "state": "checked", "note": ""},
                                            {"item": item, "state": state, "note": ""}])]
        result = verdicts.rebuild(records, subject=SUBJECT, cap=3, waived=[],
                                  acs=["AC-1"], changed=lambda a, b: None,
                                  hand=lambda h: ([item], ""))
        assert result["verdict"]["outcome"] != "converged", state
        assert item in result["verdict"]["coverage_missing"]

    # The waiver of the item by name converges the pass (the tool's door).
    records = [_review_record(run, head, name="review-a-l1-p1",
                              method="review-story-diff", agent=ADV,
                              coverage=[{"item": "AC-1", "state": "checked", "note": ""}])]
    result = verdicts.rebuild(records, subject=SUBJECT, cap=3, waived=[waiver],
                              acs=["AC-1"], changed=lambda a, b: None,
                              hand=lambda h: ([item], ""))
    assert result["verdict"]["outcome"] == "converged"


def test_verdict_security_reviewer_alone_accounts(tmp_path):
    """T7: ``checked`` by the security reviewer alone converges — any
    counted reviewer of the pass accounts (D5)."""
    root, tree, base, run = verdict_project(tmp_path)
    head = _hand_commit(tree)
    item = HC.item(head)
    _set_hand_commits(root, [{"commit": head, "author": "Bob Field <bob@example.test>"}])
    records = [
        _review_record(run, head, name="review-a-l1-p1", method="review-story-diff",
                       agent=ADV, coverage=[{"item": "AC-1", "state": "checked", "note": ""}]),
        _review_record(run, head, name="review-s-l1-p1", method="security-review",
                       agent=SEC, coverage=[{"item": "AC-1", "state": "checked", "note": ""},
                                            {"item": item, "state": "checked", "note": ""}]),
    ]
    result = verdicts.rebuild(records, subject=SUBJECT, cap=3, waived=[],
                              acs=["AC-1"], changed=lambda a, b: None,
                              hand=lambda h: ([item], ""))
    assert result["verdict"]["outcome"] == "converged"


def test_verdict_checked_in_pass_one_absent_in_pass_two(tmp_path):
    """T7: the item checked in pass 1 and absent in pass 2 keeps the verdict
    open: each pass is judged on its own."""
    root, tree, base, run = verdict_project(tmp_path)
    head = _hand_commit(tree)
    item = HC.item(head)

    def record(pass_, coverage):
        return {
            "step": {"run": run, "workflow": "story", "name": f"review-a-l1-p{pass_}",
                     "subject": SUBJECT, "attempt": 1, "method": "review-story-diff",
                     "loop": 1, "pass": pass_},
            "agent_type": ADV,
            "status": "done", "summary": "s", "head": head,
            "data": _review_data(head, coverage=coverage),
        }

    covered = [{"item": "AC-1", "state": "checked", "note": ""},
               {"item": item, "state": "checked", "note": ""}]
    bare = [{"item": "AC-1", "state": "checked", "note": ""}]
    records = [record(1, covered), record(2, bare)]
    result = verdicts.rebuild(records, subject=SUBJECT, cap=3, waived=[],
                              acs=["AC-1"], changed=lambda a, b: None,
                              hand=lambda h: ([item], ""))
    assert result["verdict"]["outcome"] != "converged"
    assert item in result["verdict"]["coverage_missing"]


def test_verdict_more_than_fifty_waits_for_its_waiver(tmp_path):
    """T7: 51 commits — the 50 listed all ``checked``, ``hand:more`` open;
    the waived ``hand:more`` converges."""
    root, tree, base, run = verdict_project(tmp_path)
    head = _hand_commit(tree)
    items = [f"hand:{n:012x}" for n in range(50)] + [HC.MORE]
    coverage = ([{"item": "AC-1", "state": "checked", "note": ""}]
                + [{"item": one, "state": "checked", "note": ""} for one in items[:-1]])
    records = [_review_record(run, head, name="review-a-l1-p1",
                              method="review-story-diff", agent=ADV,
                              coverage=coverage)]

    open_ = verdicts.rebuild(records, subject=SUBJECT, cap=3, waived=[],
                             acs=["AC-1"], changed=lambda a, b: None,
                             hand=lambda h: (items, ""))
    assert HC.MORE in open_["verdict"]["coverage_missing"]
    waived = verdicts.rebuild(records, subject=SUBJECT,
                              waived=[f"coverage:{SUBJECT}:{HC.MORE}"],
                              cap=3, acs=["AC-1"], changed=lambda a, b: None,
                              hand=lambda h: (items, ""))
    assert waived["verdict"]["outcome"] == "converged", waived["verdict"]


def test_failed_round_adds_nothing(tmp_path):
    """T7: a failed round adds nothing — the pass of a round that did not
    pass judges no hand item, whatever its review answered."""
    head = "a" * 40
    items = [HC.item(head)]
    records = [{
        "step": {"run": "r1", "workflow": "wave", "name": "review-wave",
                 "subject": "W-01", "attempt": 1, "method": "review-wave",
                 "loop": 1, "pass": 1},
        "agent_type": "vsdd-factory:adversary",
        "status": "done", "summary": "s", "head": head,
        "data": _review_data(head, coverage=[]),
    }]
    result = verdicts.rebuild(records, subject="W-01", cap=3, waived=[],
                              acs=[], changed=lambda a, b: None,
                              rounds=[{"run": "r1", "round": 1, "passed": False,
                                       "sha": head,
                                       "findings": [dict(FINDING)]}],
                              perimeter="wave", hand=lambda h: (items, ""))
    assert result["verdict"]["coverage_missing"] == []
    assert not [line for line in result["problems"] if "no hand items" in line]


def test_compute_release_row_names_the_row_in_the_problem(tmp_path, monkeypatch):
    """H3's one changed statement through ``_compute`` (the release row):
    a verify workflow whose hand source answers ``None`` fails the pass
    with the problems line naming the row the closure serves —
    ``release``, never the workflow ``verify`` (3.4)."""
    from tests.unit import verdicts_rest_fixtures as support
    from vsdd.state import runs

    root = story_ready.make_project(tmp_path)
    run = runs.run_open(root, workflow="verify", cycle="c-1", session="sess",
                        subject="V-01")
    head = "aaa000000011"
    support.store_pass(root, run["id"], head, "V-01", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary")
    support.use_rounds(monkeypatch, [{
        "run": run["id"], "round": 1, "sha": head, "passed": True,
        "findings": [], "needs": {"security": False, "ui": False},
        "batches": 0, "holdout": {"seed": "", "contracts": {}},
    }], workflow="verify")

    monkeypatch.setattr(HC, "review_items",
                        lambda *a, **k: (None, "the listing cannot be read"))
    rebuilt = verdicts.rebuilt(root, "V-01", workflow="verify")
    assert any(line == "no hand items for release: the listing cannot be read"
               for line in rebuilt["problems"]), rebuilt["problems"]


def test_compute_reads_the_story_closure_items(tmp_path):
    """H3's one changed statement: the verdict through ``verdict()`` —
    ``_compute``'s call of ``_rebuild`` — carries the hand source. The
    closure's hand commit, held by the pass's head and marked by nobody,
    keeps the verdict open; the record is the store's own."""
    from tests.unit.test_verdicts import _store as vstore
    from vsdd.state import runs, verdicts as verdicts_mod

    root, tree, base, run = verdict_project(tmp_path)
    head = _hand_commit(tree)
    item = HC.item(head)
    _set_hand_commits(root, [{"commit": head, "author": "Bob Field <bob@example.test>"}])
    vstore(root, run, head, data=_review_data(head, coverage=[
        {"item": "AC-1", "state": "checked", "note": ""}]))
    _ = runs
    verdict = verdicts_mod.verdict(root, SUBJECT)
    assert item in verdict["coverage_missing"], verdict["coverage_missing"]


# --------------------------------------------------------- hi::unmeasured --


def test_unmeasured_items_fail_the_pass_loudly(tmp_path):
    """5.1: a hand the items cannot be said for, and an entry with no
    commit id — the pass is not ok and the problems line names the row."""
    root, tree, base, run = verdict_project(tmp_path)
    head = _hand_commit(tree)
    records = [_review_record(run, head, name="review-a-l1-p1",
                              method="review-story-diff", agent=ADV,
                              coverage=[{"item": "AC-1", "state": "checked", "note": ""}])]
    result = verdicts.rebuild(records, subject=SUBJECT, cap=3, waived=[],
                              acs=["AC-1"], changed=lambda a, b: None,
                              hand=_hand_of(None, "the listing cannot be read"))
    assert result["verdict"]["outcome"] != "converged"
    assert any(line == "no hand items for story: the listing cannot be read"
               for line in result["problems"])

    # The row the problem line names is the perimeter, never the workflow
    # (3.4): the release row's verify workflow names ``release``.
    result = verdicts.rebuild(records, subject=SUBJECT, cap=3, waived=[],
                              acs=["AC-1"], changed=lambda a, b: None,
                              hand=_hand_of(None, "the listing cannot be read",
                                            row="release"))
    assert any(line == "no hand items for release: the listing cannot be read"
               for line in result["problems"])

    # An entry with no commit id: the store's schema refuses to write one,
    # so the record is written past the store (the meeting's ruling) and
    # the read answers None, naming the why.
    from vsdd.state.store import read_record, write_record

    path = root / ".factory" / "cycles" / "c-1" / "units" / f"story.{SUBJECT}.json"
    record = read_record(path, "closure-record")
    record["delivery"]["hand_commits"] = [{"author": "Bob Field <bob@example.test>"}]
    write_record(path, record, cap=100_000)
    items, why = HC.review_items(root, "story", SUBJECT, head)
    assert items is None, items
    assert why, "the why names the record and the key"


def test_gate_call_leaves_no_folder(tmp_path):
    """Reading the items never writes: the verdict's call for a story whose
    closure holds hand commits leaves no hand folder and no patch behind."""
    root = story_ready.make_project(tmp_path)
    tree = _with_worktree(root)
    head = _git(tree, "rev-parse", "HEAD")
    _set_hand_commits(root, [{"commit": head, "author": "Bob Field <bob@example.test>"}])
    items, _why = HC.review_items(root, "story", SUBJECT, head)
    assert items == [HC.item(head)]
    assert not (root / ".factory" / "local" / "evidence" / "_hand").exists()
    assert not (root / ".factory" / "local" / "evidence" / SUBJECT).exists()


# --------------------------------------------------------- hi::presented --


def test_presented(tmp_path, monkeypatch):
    """D5, ``PRESENTED``: the wave's and the release's items from the range
    at the head, and none for a workflow outside the tuple."""
    import tests.unit.survey_build_project as sbp
    from tests.unit import hand_commits_project as hp
    from tests.unit import story_progress

    h = hp.make(tmp_path)
    story_id = story_progress.STORY
    sbp.plan_waves(h.root, {"w0": [story_id], "w1": [story_id]}, cycle=h.cycle)
    hp.close_wave(h, "w0")
    hp.close_wave(h, "w1")
    by_hand = hp.commit(h, {"notes/hand.txt": "by hand\n"}, "a hand commit")

    def mutate(record):
        record["state"] = "closed"

    closure_update(h.root, h.cycle, "verify", "R-1", mutate)
    wave_items, wave_why = HC.review_items(h.root, "wave", "w1", h.head)
    verify_items, verify_why = HC.review_items(h.root, "verify", "R-1", h.head)
    assert wave_why == "" and verify_why == ""
    assert wave_items == [HC.item(by_hand)], wave_items
    assert HC.item(by_hand) in verify_items
    multi_items, multi_why = HC.review_items(h.root, "multi", "M-1", h.head)
    assert multi_items == [] and multi_why == ""

    # ``verify`` outside the tuple answers none, whatever the range holds
    # (HC.PRESENTED is narrowed through monkeypatch, never assigned).
    present = tuple(one for one in HC.PRESENTED if one != "verify")
    monkeypatch.setattr(HC, "PRESENTED", present)
    outside, why = HC.review_items(h.root, "verify", "R-1", h.head)
    assert outside == [] and why == ""


# ------------------------------------------------------------ hi::unrecorded --
#
# ORCH-626: a commit on the story's branch that no step of the story recorded
# is written once into the closure's hand commits by the survey of the run
# that runs the story — here the story run's own, ``surveys/story.py::units``
# passing the run's id: the whole range when that survey began the run (new
# or taken over), only the commits made before the run began when it
# re-entered it (widen-hand-commits-r1-C2-1, its second round).

STAGE = ("Stage Agent", "stage@example.test")
MAIN = ("Main Session", "main@example.test")
MATE = ("Tea Mate", "mate@example.test")
SESSION = "sess-626"


def _line(author) -> str:
    return f"{author[0]} <{author[1]}>"


def _commit(tree, message, *, author=MAIN, name="by_hand.txt") -> str:
    """One commit in ``tree`` by ``author``: a stage's, the session's or a
    teammate's."""
    target = Path(tree) / name
    target.write_text(f"{message}\n", encoding="utf-8")
    _git(tree, "add", name, author=author)
    _git(tree, "commit", "-qm", message, author=author)
    return _git(tree, "rev-parse", "HEAD")


def _step(root, run, head, *, name="implement", status="done", subject=SUBJECT):
    """A step record of the story whose result names ``head``, stored as
    the hook stores it. A pause first, so each record's own time is past
    the one before: the newest record is read by its time. ``run`` is the
    story run's own, or a parent's — a child's record is stored under the
    parent's run id with workflow ``story``, as a real run stores it."""
    from vsdd.state.steps import store_step

    time.sleep(0.02)
    result = {
        "step": {"run": run, "workflow": "story", "name": name,
                 "subject": subject, "attempt": 1, "method": name},
        "status": status, "summary": "s", "head": head, "data": {},
    }
    if status == "blocked":
        result["blocked"] = {"kind": "other", "reason": "r", "question": "q"}
    return store_step(root, result, "vsdd-factory:implementer", head)


def _ended(root, run) -> None:
    from vsdd.state import runs

    runs.run_end(root, run)


def _stamp(seconds=0) -> str:
    moment = datetime.now(timezone.utc) + timedelta(seconds=seconds)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def _begin(root, *, now=None) -> dict:
    """The story run's ``run_begin``, as the survey's begin step takes it."""
    from vsdd.state.locks import lock_scope, run_begin

    begun = run_begin(root, scope=lock_scope(root), workflow="story",
                      subject=SUBJECT, session=SESSION, cycle="c-1", now=now)
    assert begun["ok"], begun
    return begun


def _survey(root, begun) -> dict:
    """The story survey's ``units`` step for the run ``begun``: the one line
    that switches the writer on."""
    from vsdd.state.surveys import story as story_survey

    ctx = SimpleNamespace(root=root, cycle="c-1", subject=SUBJECT,
                          run_id=begun["run"]["id"], errors=[])
    return story_survey.units(ctx)[0]


def _closure_path(root) -> Path:
    return root / ".factory" / "cycles" / "c-1" / "units" / f"story.{SUBJECT}.json"


def _recorded(root):
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, "c-1", "story", SUBJECT) or {}
    return (closure.get("delivery") or {}).get("hand_commits")


def _hand_items(unit) -> list:
    return [one for one in unit["review_items"]
            if isinstance(one, str) and HC.ITEM.match(one)]


def _recorded_stage(root, tree, run, *, end=True) -> str:
    """The stage's commit and the step record that names it as its head."""
    stage = _commit(tree, "the implement step's commit", author=STAGE, name="stage.txt")
    _step(root, run, stage)
    if end:
        _ended(root, run)
    return stage


def test_unrecorded_the_legs_shape(tmp_path):
    """The leg's shape (rehearse-x-brown-bare-1, S-1.01): a step record of
    the story names its head and ends blocked; the main session commits on
    the story's branch; the next run's own survey writes that commit once,
    with its author, into the closure's hand commits. The unit's items
    carry it, its patch stands beside the story's evidence, a second survey
    writes nothing, a later step record above it adds nothing and the item
    stays; the verdict's pass stays open until a reviewer marks it
    ``checked``."""
    from tests.unit.test_verdicts import _store as vstore

    root, tree, base, run0 = verdict_project(tmp_path)
    stage = _commit(tree, "the implement step's commit", author=STAGE, name="stage.txt")
    _step(root, run0, stage, status="blocked")
    _ended(root, run0)
    by_hand = _commit(tree, "Remove the unused import os")

    begun = _begin(root)
    assert begun["entered"] == "new"
    unit = _survey(root, begun)
    assert _recorded(root) == [{"commit": by_hand, "author": _line(MAIN)}]
    assert _hand_items(unit) == [HC.item(by_hand)], unit["review_items"]
    patch = root / ".factory" / "local" / "evidence" / SUBJECT / f"hand.{by_hand[:12]}.patch"
    assert patch.is_file(), "the patch stands beside the story's evidence"

    # A second survey writes nothing more: the closure is not even rewritten.
    path = _closure_path(root)
    before = (path.stat().st_ino, path.read_bytes())
    again = _survey(root, begun)
    assert (path.stat().st_ino, path.read_bytes()) == before
    assert _hand_items(again) == [HC.item(by_hand)]

    # A later step records a head above the commit: the further survey adds
    # nothing, and the item stays while the story is undelivered.
    later = _commit(tree, "the next step's commit", author=STAGE, name="stage.txt")
    _step(root, begun["run"]["id"], later)
    taken = _begin(root)
    assert taken["entered"] == "took_over"
    third = _survey(root, taken)
    assert _recorded(root) == [{"commit": by_hand, "author": _line(MAIN)}]
    assert _hand_items(third) == [HC.item(by_hand)]

    # The verdict: a pass that leaves the item unmarked stays open; the pass
    # whose reviewer marks it checked accounts for it.
    item = HC.item(by_hand)
    run = taken["run"]["id"]
    vstore(root, run, later, data=_review_data(later, coverage=[
        {"item": "AC-1", "state": "checked", "note": ""}]))
    assert item in verdicts.verdict(root, SUBJECT)["coverage_missing"]
    vstore(root, run, later, name="review-a-l1-p2", pass_=2,
           data=_review_data(later, coverage=[
               {"item": "AC-1", "state": "checked", "note": ""},
               {"item": item, "state": "checked", "note": ""}]))
    assert item not in verdicts.verdict(root, SUBJECT)["coverage_missing"]


def test_unrecorded_a_story_no_step_has_run_notes_nothing(tmp_path):
    """The bound: with no step record of the story naming a head, a commit
    in the worktree is the first step's own, made and not yet recorded:
    nothing is written."""
    root, tree, _base, _run0 = verdict_project(tmp_path)
    _commit(tree, "the tests step's commit, at work", author=STAGE)
    unit = _survey(root, _begin(root))
    assert _recorded(root) is None
    assert _hand_items(unit) == []


def test_unrecorded_a_recorded_commit_is_never_named(tmp_path):
    """The bound: a commit a step recorded is never named — the newest step
    record's head is the worktree's — and the unit, with the switch on,
    answers key for key as with it off."""
    root, tree, _base, run0 = verdict_project(tmp_path)
    first = _commit(tree, "the tests step's commit", author=STAGE)
    _step(root, run0, first, name="tests")
    _recorded_stage(root, tree, run0)
    begun = _begin(root)
    on = story_unit.build(root, "c-1", SUBJECT, note_unrecorded=begun["run"]["id"])
    assert _recorded(root) is None
    assert on == story_unit.build(root, "c-1", SUBJECT)
    assert _hand_items(_survey(root, begun)) == []


def test_unrecorded_off_by_default_names_nothing(tmp_path, monkeypatch):
    """The bound: ``build`` with the keyword off — a wave's survey after
    its re-measure, admission, the gates — writes nothing though the
    worktree is ahead of the newest recorded head (a stage's commit, made
    and not yet recorded, stands there), and answers as the build in which
    the writer cannot run, key for key: it calls neither the writer nor its
    switch (``HC.note_in_run``), so it reads no lock (D6: a gate's build
    costs no git call and no file of the writer)."""
    root, tree, _base, run0 = verdict_project(tmp_path)
    _recorded_stage(root, tree, run0, end=False)
    _commit(tree, "the fix step's commit, at work", author=STAGE)
    _begin(root)  # a fresh run stands: the keyword alone keeps the writer off
    unit = story_unit.build(root, "c-1", SUBJECT)
    assert _recorded(root) is None
    assert _hand_items(unit) == []
    # A run no lock entry names switches nothing on either.
    assert story_unit.build(root, "c-1", SUBJECT, note_unrecorded="r-no-such-run") == unit
    assert _recorded(root) is None
    assert HC.note_at_begin(root, "c-1", SUBJECT, "r-no-such-run") == []
    assert _recorded(root) is None

    def never(*args, **kwargs):
        raise AssertionError("the writer ran with the keyword off")

    monkeypatch.setattr(HC, "note_unrecorded", never)
    monkeypatch.setattr(HC, "note_in_run", never)
    assert story_unit.build(root, "c-1", SUBJECT) == unit


def test_unrecorded_switched_on_by_the_story_survey_alone():
    """The writer's callers, walked in the product's code (the name is the
    first round's; ORCH-626's second round widened what it pins). The calls
    that pass ``build``'s keyword ``note_unrecorded`` are exactly the units
    steps of the runs whose admission and build stand with no measure
    between — ``surveys/story.py::units``, ``surveys/feature.py::units`` (a
    fast route), ``surveys/maintain.py::units`` and
    ``surveys/verify.py::units`` (ORCH-1395: the verify run's take-up of an
    ended run's undelivered fix story) — each passing the run's
    own id, the maintain run's none when its survey is report-only; every
    other builder of the unit (``admission``'s two,
    ``surveys/units.py``'s two, ``gate_wave._delivered_units``,
    ``gate_release._delivered_units``) leaves it off. ``HC.note_at_begin``
    is called by ``surveys/units.py::admit_units`` alone, once, between its
    ``admit`` and its ``settle``, and by the story frame's row, which stands
    after ``begin`` behind the claim and T-BRANCH's bring-in rows and so
    before ``settle``. ``HC.note_unrecorded`` is called by the bodies of
    ``note_at_begin`` and ``note_in_run`` alone, each behind the one switch
    ``HC._switch``, and ``note_in_run`` by ``build`` alone. The walk is not
    empty."""
    import vsdd
    from vsdd.state.surveys import rows_after
    from vsdd.state.surveys import story as story_frame

    package = Path(vsdd.__file__).resolve().parent
    calls: list = []

    class Walk(ast.NodeVisitor):
        def __init__(self, rel):
            self.rel = rel
            self.where: list = []

        def visit_FunctionDef(self, node):
            self.where.append(node.name)
            self.generic_visit(node)
            self.where.pop()

        visit_AsyncFunctionDef = visit_FunctionDef

        def visit_Call(self, node):
            name = getattr(node.func, "id", "") or getattr(node.func, "attr", "")
            keyword = next((ast.unparse(one.value) for one in node.keywords
                            if one.arg == "note_unrecorded"), None)
            calls.append((self.rel, ".".join(self.where), name, keyword, node.lineno))
            self.generic_visit(node)

    for path in sorted(package.rglob("*.py")):
        Walk(path.relative_to(package).as_posix()).visit(
            ast.parse(path.read_text(encoding="utf-8")))
    builds = [(rel, where) for rel, where, name, keyword, _line in calls
              if name == "build" and keyword is None]
    assert builds, "the walk read the builders of the unit"
    for builder in (("state/admission.py", "admit"),
                    ("state/surveys/units.py", "admit_units"),
                    ("gates/gate_wave.py", "_delivered_units"),
                    ("gates/gate_release.py", "_delivered_units")):
        assert builder in builds, (builder, "builds the unit with the keyword off")
    keyed = [(rel, where, name, keyword)
             for rel, where, name, keyword, _line in calls if keyword is not None]
    assert keyed == [
        ("state/surveys/feature.py", "units", "build", "ctx.run_id"),
        ("state/surveys/maintain.py", "units", "build",
         "'' if ctx.texts.get('report_only') else ctx.run_id"),
        ("state/surveys/story.py", "units", "build", "ctx.run_id"),
        ("state/surveys/verify.py", "units", "build", "ctx.run_id"),
    ], keyed

    at_begin = [(rel, where) for rel, where, name, _keyword, _line in calls
                if name == "note_at_begin"]
    assert at_begin == [("state/surveys/story.py", "note_hand_commits"),
                        ("state/surveys/units.py", "admit_units")], at_begin

    def lines(name):
        return [line for rel, where, called, _keyword, line in calls
                if (rel, where, called) == ("state/surveys/units.py", "admit_units", name)]

    (written,) = lines("note_at_begin")
    admitted = [line for line in lines("admit") if line < written]
    measured = [line for line in lines("settle") if line > written]
    assert admitted and measured, "the wave's write stands between admit and settle"
    assert not [line for line in lines("settle") if line < written], (
        "no re-measure of the admitted story comes before the write")
    assert [(rel, where) for rel, where, name, _keyword, _line in calls
            if name == "note_unrecorded"] == [
        ("state/handcommits.py", "_note_at_begin_of"), ("state/handcommits.py", "note_in_run")]
    # ``build``'s keyword reaches the writer through its switch alone, and
    # the switch is read by the two writers' bodies alone (another module's
    # ``_switch`` is another function).
    assert [(rel, where) for rel, where, name, _keyword, _line in calls
            if name == "note_in_run"] == [("state/story_unit.py", "build")]
    assert [where for rel, where, name, _keyword, _line in calls
            if name == "_switch" and rel == "state/handcommits.py"] == [
        "_note_at_begin_of", "note_in_run"]

    # The story's row: after ``begin``, behind the claim and T-BRANCH's
    # bring-in (the rows of one step run in module name order), its function
    # the one that calls the helper; no such row after ``settle``.
    after_begin = rows_after("survey", "begin")
    names = [name for name, _fn in after_begin]
    assert ("unrecorded_hand_commits", story_frame.note_hand_commits) in after_begin
    row = names.index("unrecorded_hand_commits")
    assert names.index("team_claims_claim") < row, names
    assert names.index("team_delivery_branch") < row, names
    assert "unrecorded_hand_commits" not in [name for name, _fn in rows_after("survey", "settle")]


def test_unrecorded_a_delivered_story_notes_nothing(tmp_path):
    """The bound: a delivered story (``merged_sha`` set) is written nothing,
    by the writer itself and through the survey."""
    root, tree, _base, run0 = verdict_project(tmp_path)
    _recorded_stage(root, tree, run0)
    by_hand = _commit(tree, "a commit by hand")

    def deliver(record):
        record.setdefault("delivery", {})["merged_sha"] = by_hand

    closure_update(root, "c-1", "story", SUBJECT, deliver)
    assert HC.note_unrecorded(root, "c-1", SUBJECT, by_hand) == []
    assert _recorded(root) is None
    assert _hand_items(_survey(root, _begin(root))) == []
    assert _recorded(root) is None


def test_unrecorded_no_closure_and_no_head_id_write_nothing(tmp_path):
    """A head that is no commit id is not read — here the story branch's
    name, which git would resolve to the head itself; a story whose closure
    is not there is written nothing — the writer makes no closure of its
    own."""
    root, tree, _base, run0 = verdict_project(tmp_path)
    _recorded_stage(root, tree, run0)
    by_hand = _commit(tree, "a commit by hand")
    assert HC.note_unrecorded(root, "c-1", SUBJECT, f"story/{SUBJECT}") == []
    assert _recorded(root) is None
    _closure_path(root).unlink()
    assert HC.note_unrecorded(root, "c-1", SUBJECT, by_hand) == []
    assert not _closure_path(root).exists()


def test_unrecorded_a_rewritten_branch_writes_nothing(tmp_path):
    """The bound: a reset or a rebase — the newest recorded head is no
    ancestor of the head — writes nothing and raises nothing; nor does a
    newest record whose head names a ref, not a commit id."""
    root, tree, base, run0 = verdict_project(tmp_path)
    _recorded_stage(root, tree, run0)
    _git(tree, "reset", "-q", "--hard", base)
    _commit(tree, "a commit after the reset")
    begun = _begin(root)
    assert _hand_items(_survey(root, begun)) == []
    assert _recorded(root) is None

    _step(root, begun["run"]["id"], "develop", name="note")
    taken = _begin(root)
    assert taken["entered"] == "took_over"
    assert _hand_items(_survey(root, taken)) == []
    assert _recorded(root) is None


def test_unrecorded_a_t_branch_commit_stands_once(tmp_path):
    """A commit T-BRANCH recorded already (``_record_hand_commits``, the one
    grammar of the entries) is not written twice; the commit by hand made
    after it is written after it, each id once."""
    from vsdd.delivery.branch import _record_hand_commits

    root, tree, _base, run0 = verdict_project(tmp_path)
    _recorded_stage(root, tree, run0)
    arrived = _commit(tree, "a teammate's commit", author=MATE, name="mate.txt")
    _record_hand_commits(root, "c-1", SUBJECT, [(arrived, _line(MATE))])
    by_hand = _commit(tree, "a commit by hand")
    _survey(root, _begin(root))
    assert _recorded(root) == [{"commit": arrived, "author": _line(MATE)},
                               {"commit": by_hand, "author": _line(MAIN)}]


def test_unrecorded_a_reentered_run_writes_nothing(tmp_path):
    """The switch: a re-entered run — the same session's second launch over
    a live run that holds no step record — may have its first step at
    work, so it writes only what stood before the run began; here the one
    commit above an earlier run's recorded head is that step's own, made
    after the begin, and nothing is written — not even an empty list into
    the closure (``run_begin`` refreshes ``seen`` alone on a re-entry)."""
    root, tree, _base, run0 = verdict_project(tmp_path)
    _recorded_stage(root, tree, run0)
    first = _begin(root, now=_stamp())
    _commit(tree, "the first step's commit, at work", author=STAGE)
    again = _begin(root, now=_stamp(61))
    assert again["entered"] == "reentered"
    assert again["run"]["id"] == first["run"]["id"]
    unit = _survey(root, again)
    assert _recorded(root) is None
    assert _hand_items(unit) == []
    assert HC.note_in_run(root, "c-1", SUBJECT, _git(_tree(root), "rev-parse", "HEAD"),
                          again["run"]["id"]) == []
    assert _recorded(root) is None


def test_unrecorded_a_reentered_run_with_an_empty_taken_writes_nothing(tmp_path):
    """An entry whose ``taken`` is the empty string (widen-hand-commits-r2-C2-2:
    the lock's schema types ``taken`` as a string with no pattern and no
    smallest length) names a re-entered run whose oldest stamp is no stamp:
    nothing stands before it, and the writer writes nothing — not the whole
    range, though ``""`` is the whole range's answer. The stage's commit
    made after the begin is not named, and the closure holds no hand
    commits."""
    root, tree, _base, _run0 = verdict_project(tmp_path)
    _recorded_stage(root, tree, _run0)
    first = _begin(root, now=_stamp())
    _commit(tree, "the first step's commit, at work", author=STAGE)
    again = _begin(root, now=_stamp(61))
    assert again["entered"] == "reentered"
    assert again["run"]["id"] == first["run"]["id"]
    from vsdd.state.store import write_record

    lock_path = root / ".factory" / "local" / "lock.json"
    record = json.loads(lock_path.read_text(encoding="utf-8"))
    named = [one for one in record.get("locks", [])
             if one.get("run", "") == again["run"]["id"]]
    assert named
    for one in named:
        one["taken"] = ""
    write_record(lock_path, {"locks": record.get("locks", [])},
                 cap=None, schema="lock")
    assert HC.note_in_run(root, "c-1", SUBJECT,
                          _git(_tree(root), "rev-parse", "HEAD"),
                          again["run"]["id"]) == []
    assert HC.note_at_begin(root, "c-1", SUBJECT, again["run"]["id"]) == []
    unit = _survey(root, again)
    assert _recorded(root) is None
    assert _hand_items(unit) == []


def test_unrecorded_a_killed_steps_commits_are_named(tmp_path):
    """A run that takes over a run whose step was still at work (the same
    session's launch over a run with step records: the old run is ended,
    so its step's record would be refused) finds that step's commits
    unrecorded: they are named, rightly — no step record covers them."""
    root, tree, _base, _run0 = verdict_project(tmp_path)
    first = _begin(root, now=_stamp())
    _recorded_stage(root, tree, first["run"]["id"], end=False)
    killed = _commit(tree, "the fix step's commit, killed", author=STAGE)
    taken = _begin(root, now=_stamp(61))
    assert taken["entered"] == "took_over"
    _survey(root, taken)
    assert _recorded(root) == [{"commit": killed, "author": _line(STAGE)}]


def test_unrecorded_an_empty_head_is_passed_over(tmp_path):
    """A step record whose head is empty (a step with no worktree) is
    passed over: the newest record that names a head bounds the range."""
    root, tree, _base, run0 = verdict_project(tmp_path)
    _recorded_stage(root, tree, run0, end=False)
    by_hand = _commit(tree, "a commit by hand")
    _step(root, run0, "", name="note")
    _ended(root, run0)
    _survey(root, _begin(root))
    assert _recorded(root) == [{"commit": by_hand, "author": _line(MAIN)}]


def test_unrecorded_the_tools_merges_are_not_named(tmp_path):
    """The range leaves out what the tool commits on the story's branch
    outside any step: T-BRANCH row 8's bring-in merge (``merge --no-ff``;
    the commits it brings T-BRANCH records itself) and the delivery's D10
    merge-in of the integration head (``merge --no-ff --no-commit``, then
    the commit with the story's trailer)."""
    from vsdd.delivery.branch import _record_hand_commits

    root, tree, _base, run0 = verdict_project(tmp_path)
    _recorded_stage(root, tree, run0)
    _git(tree, "checkout", "-q", "-b", "arrived")
    arrived = _commit(tree, "a teammate's commit", author=MATE, name="mate.txt")
    _git(tree, "checkout", "-q", f"story/{SUBJECT}")
    _record_hand_commits(root, "c-1", SUBJECT, [(arrived, _line(MATE))])
    _git(tree, "merge", "-q", "--no-ff", "-m", f"{SUBJECT}: bring in 1 commits", arrived)
    _commit(root, "another story's delivery", author=STAGE, name="delivered.txt")
    _git(tree, "merge", "-q", "--no-ff", "--no-commit", "develop")
    _git(tree, "commit", "-qm",
         f"{SUBJECT}: merge the integration head\n\nFactory-Story: {SUBJECT}")
    _survey(root, _begin(root))
    assert _recorded(root) == [{"commit": arrived, "author": _line(MATE)}]


def _target_merged_in(root, tree):
    """Two commits on the target branch, merged into the story's branch by
    hand; then a commit by hand on the story's branch."""
    _commit(root, "a delivery on the integration branch", author=STAGE, name="t1.txt")
    _commit(root, "a hand commit on the integration branch", name="t2.txt")
    _git(tree, "merge", "-q", "--no-ff", "-m", "merge develop by hand", "develop")
    return _commit(tree, "a commit by hand")


def test_unrecorded_the_target_merged_in_names_none_of_its_commits(tmp_path):
    """A merge of the target branch into the story's branch brings in
    commits no step recorded: none of the target's commits is named, nor
    the merge; the commit by hand beside them is."""
    root, tree, _base, run0 = verdict_project(tmp_path)
    _recorded_stage(root, tree, run0)
    by_hand = _target_merged_in(root, tree)
    _survey(root, _begin(root))
    assert _recorded(root) == [{"commit": by_hand, "author": _line(MAIN)}]


def test_unrecorded_the_remotes_target_merged_in_names_none(tmp_path):
    """A story that merged the remote's head of the target, ahead of the
    local branch, names none of the commits it brought: every remote's
    tracking ref of the target is left out too."""
    root, tree, base, run0 = verdict_project(tmp_path)
    _recorded_stage(root, tree, run0)
    _git(tree, "checkout", "-q", "-b", "fetched", base)
    fetched = _commit(tree, "a delivery the remote holds", author=STAGE, name="t1.txt")
    _git(tree, "checkout", "-q", f"story/{SUBJECT}")
    _git(tree, "branch", "-q", "-D", "fetched")
    _git(tree, "update-ref", "refs/remotes/origin/develop", fetched)
    _git(tree, "merge", "-q", "--no-ff", "-m", "merge origin/develop", "origin/develop")
    by_hand = _commit(tree, "a commit by hand")
    _survey(root, _begin(root))
    assert _recorded(root) == [{"commit": by_hand, "author": _line(MAIN)}]


def test_unrecorded_an_unreadable_target_writes_nothing(tmp_path, monkeypatch):
    """When the target branch resolves to no commit, its commits cannot be
    told apart from the story's: nothing is written."""
    root, tree, _base, run0 = verdict_project(tmp_path)
    _recorded_stage(root, tree, run0)
    _target_merged_in(root, tree)
    monkeypatch.setattr(HC, "target_branch", lambda *args, **kwargs: "no-such-branch")
    _survey(root, _begin(root))
    assert _recorded(root) is None


def test_unrecorded_a_fault_leaves_the_unit_as_off(tmp_path, monkeypatch):
    """5.1: a fault of git, a closure write the store refuses or a lock that
    does not read leaves the unit as the build with the writer off answers
    it, key for key; nothing is written and nothing raises."""
    from vsdd.state import cycles
    from vsdd.state.gitrun import GitError
    from vsdd.state.store import StoreBusy

    root, tree, _base, run0 = verdict_project(tmp_path)
    _recorded_stage(root, tree, run0)
    _commit(tree, "a commit by hand")
    run = _begin(root)["run"]["id"]

    real = HC.git

    def failing(where, *args, **kwargs):
        if "--no-merges" in args:
            raise GitError("git log cannot run", 128, "")
        return real(where, *args, **kwargs)

    monkeypatch.setattr(HC, "git", failing)
    on = story_unit.build(root, "c-1", SUBJECT, note_unrecorded=run)
    assert on == story_unit.build(root, "c-1", SUBJECT)
    assert _recorded(root) is None
    monkeypatch.setattr(HC, "git", real)

    # The closure's one writer refuses: its file lock stays busy.
    def busy(*args, **kwargs):
        raise StoreBusy("busy", "flush.lock is held")

    monkeypatch.setattr(cycles, "closure_update", busy)
    on = story_unit.build(root, "c-1", SUBJECT, note_unrecorded=run)
    assert on == story_unit.build(root, "c-1", SUBJECT)
    assert _recorded(root) is None
    monkeypatch.undo()

    # A lock that does not read switches nothing on, at the build and at the
    # begin's write alike.
    (root / ".factory" / "local" / "lock.json").write_text("{not json", encoding="utf-8")
    on = story_unit.build(root, "c-1", SUBJECT, note_unrecorded=run)
    assert on == story_unit.build(root, "c-1", SUBJECT)
    assert _recorded(root) is None
    assert HC.note_at_begin(root, "c-1", SUBJECT, run) == []
    assert _recorded(root) is None


def _shape_world(tmp_path):
    """A recorded stage's head, a commit by hand above it and a fresh story
    run: the writer would name the commit."""
    root, tree, _base, run0 = verdict_project(tmp_path)
    _recorded_stage(root, tree, run0)
    by_hand = _commit(tree, "a commit by hand")
    return root, by_hand, _begin(root)["run"]["id"]


def _log_answers(monkeypatch, raw: str) -> None:
    """``git log ... --no-merges``, the writer's range, answers ``raw``;
    every other git call is git's own."""
    real = HC.git

    def answer(where, *args, **kwargs):
        if "--no-merges" in args:
            return raw
        return real(where, *args, **kwargs)

    monkeypatch.setattr(HC, "git", answer)


def _shape_unread(root, by_hand, run, raw, monkeypatch) -> None:
    """5.4 (2): a record of the range in a shape the writer does not read is
    git's fault, never an entry: the reading raises, the writer answers
    ``[]``, the closure holds no hand commits, and ``build`` with the
    keyword answers as with it off."""
    from vsdd.state.gitrun import GitError

    _log_answers(monkeypatch, raw)
    with pytest.raises(GitError, match="a shape this tool does not read"):
        HC._unrecorded_rows(root, by_hand, by_hand, [by_hand])
    assert HC.note_unrecorded(root, "c-1", SUBJECT, by_hand) == []
    assert _recorded(root) is None
    on = story_unit.build(root, "c-1", SUBJECT, note_unrecorded=run)
    assert _recorded(root) is None
    assert on == story_unit.build(root, "c-1", SUBJECT)


def test_unrecorded_a_record_with_no_author_field_is_not_read(tmp_path, monkeypatch):
    """widen-hand-commits-r1-C2-2: a ``-z`` record of 40 hex with no
    ``\\x1f`` — no author field — is a shape the writer does not read.
    Without the check an entry with an empty author would stand: the
    closure's schema accepts one."""
    root, by_hand, run = _shape_world(tmp_path)
    _shape_unread(root, by_hand, run, by_hand + "\0", monkeypatch)


def test_unrecorded_a_record_that_names_no_commit_id_is_not_read(tmp_path, monkeypatch):
    """widen-hand-commits-r1-C2-2: a ``-z`` record whose first field is no
    commit id is a shape the writer does not read (the closure's schema,
    whose pattern is the same grammar, would refuse the entry too: the
    check is the first of the two walls)."""
    root, by_hand, run = _shape_world(tmp_path)
    _shape_unread(root, by_hand, run,
                  "not-a-commit\x1f" + _line(MAIN) + "\0", monkeypatch)


# ------------------------------------------------------------- hi::parents --
#
# ORCH-626, the open part: a story that runs as a child of a wave, of a
# fast-route feature or of a maintain run runs no survey of its own. The
# survey of the run that runs it writes, the parent's as the story's own,
# behind the same switch: the wave's in its admission, between ``admit`` and
# ``settle``; the fast route's and the maintain run's through ``build``'s
# keyword; the story's own in a row after ``begin``, before ``settle``
# measures the story again. Every parent's survey is played through the real
# ``vsdd`` commands; a child's step record is stored under the parent's run
# id with workflow ``story``, as a real run stores it; two calls that must
# read as a re-entry are real seconds apart (the lock's stamps are whole
# seconds).

WAVE = "w1"
FAST = "S-1.01"  # the leg's own story; a fast route's story file lives in E-1


def _cli(root, *args) -> tuple:
    """One real ``vsdd`` call with the session's caller marker; its JSON."""
    from tests.unit import survey_build_project as sbp
    from tests.unit.survey_plan_project import caller_key

    code, out, err = sbp.vsdd(root, *args, "--json", key=caller_key(root))
    return code, (json.loads(out) if out.strip() else {}), err


def _surveyed(root, *args) -> dict:
    code, data, err = _cli(root, "survey", *args)
    assert code == 0, (data, err)
    return data


def _unit_of(data, story=SUBJECT) -> dict:
    found = [unit for unit in data.get("units") or [] if unit.get("id") == story]
    assert found, data
    return found[0]


def _entries(root, cycle="c-1", story=SUBJECT):
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, cycle, "story", story) or {}
    return (closure.get("delivery") or {}).get("hand_commits")


def _childs_stage(root, run, *, story=SUBJECT, status="done") -> str:
    """A child's stage commits in the story's worktree, and its step record,
    stored under the parent's run id, names that commit as its head."""
    tree = root / ".worktrees" / story
    stage = _commit(tree, "the child's implement step's commit", author=STAGE,
                    name="stage.txt")
    _step(root, run, stage, status=status, subject=story)
    return stage


def _wave_world(tmp_path):
    """A wave whose one story runs as its child: the plan lists it and
    admitted it, and the first wave run's real survey admitted it into that
    run and cut its worktree. Answers the project and that run's id."""
    from tests.unit import survey_build_project as sbp

    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [SUBJECT]})
    sbp.admit(root, "c-1", SUBJECT)
    first = _surveyed(root, "wave")
    assert (_tree(root) / ".git").exists(), first
    return root, first["run_id"]


def _parent_ended(root, workflow, run) -> None:
    """The parent run ends: its real checkpoint, the outcome failed."""
    code, data, err = _cli(root, "checkpoint", workflow, "--run", run, "--outcome", "failed")
    assert code == 0, (data, err)


def _fast_route_world(tmp_path):
    """A fast route (D8) whose one story runs as its child, as in the leg:
    the first feature run's real survey opened the feature cycle; the
    cycle's route is ``trivial``; the story's file and its closure stand;
    the same session's survey again admitted the story into that run and
    cut its worktree. Answers the project, the cycle, the survey's request
    argument and the run's id."""
    from tests.unit import survey_plan_project as spp
    from tests.unit.test_survey_plan_request import _story_artifact
    from vsdd.state.cycles import cycle_read, cycle_write

    root = spp.make(tmp_path, with_cycle=False)
    spp.release_baseline(root)
    opened = _surveyed(root, "feature", "--request-uri", spp.encode("a fast wish"))
    cycle, run = opened["cycle"], opened["run_id"]
    request = spp.encode(opened["config"]["frame"]["request"])
    record = cycle_read(root, cycle)
    record["route"] = "trivial"
    cycle_write(root, record)
    _story_artifact(root, FAST, cycle)
    closure_update(root, cycle, "story", FAST,
                   lambda record: record.update({"position": "ready"}))
    admitted = _surveyed(root, "feature", "--request-uri", request)
    assert admitted["run_id"] == run, admitted
    assert [unit["id"] for unit in admitted["units"]] == [FAST], admitted
    assert (root / ".worktrees" / FAST / ".git").exists()
    return root, cycle, request, run


def _maintain_world(tmp_path):
    """A maintain run whose one story runs as its child: no cycle but the
    standing one is open (the product cycle removed), the first maintain
    run's real survey took the lock, and the story was admitted into that
    run by the real admission (closure, branch and worktree). Answers the
    project and that run's id."""
    import shutil

    from tests.unit import survey_build_project as sbp
    from vsdd.state.admission import admit
    from vsdd.state.cycles import STANDING

    root = sbp.make(tmp_path)
    shutil.rmtree(root / ".factory" / "cycles" / "c-1")
    first = _surveyed(root, "maintain")
    assert first["config"]["frame"]["report_only"] is False, first
    admit(root, cycle=STANDING, story=SUBJECT, run=first["run_id"],
          admitted_by=first["run_id"])
    assert (_tree(root) / ".git").exists()
    return root, first["run_id"]


def _tests_done_at(root, sha) -> None:
    """The closure's tests stage done at ``sha``, its red evidence absent:
    the re-measure measures red at that commit (D3)."""
    def mutate(record):
        record.setdefault("stages", {})["tests"] = {"state": "done", "sha": sha}

    closure_update(root, "c-1", "story", SUBJECT, mutate)


def _red_pending_once(monkeypatch) -> list:
    """The red gate as a job that has not answered at its first call
    (pending), passing at the commit it is measured at after; every other
    gate unregistered. Answers the commits red was measured at."""
    from tests.unit import story_progress

    measured: list = []

    def red(root, subject, run, *, wait=None, retry="", at=""):
        measured.append(at)
        if len(measured) == 1:
            return {"ok": True, "state": "pending", "retry": retry}
        return {"ok": True, "gate": "red", "subject": subject, "passed": True,
                "sha": at, "evidence": "", "failures": []}

    story_progress.fake_gate(monkeypatch, red=red)
    return measured


def _spied(monkeypatch) -> dict:
    """The writer's answers, and every call that reaches T-BRANCH's writer."""
    from vsdd.delivery import branch

    seen: dict = {"answers": [], "writes": []}
    note, record = HC.note_unrecorded, branch._record_hand_commits

    def noting(*args, **kwargs):
        answer = note(*args, **kwargs)
        seen["answers"].append(answer)
        return answer

    def recording(*args, **kwargs):
        seen["writes"].append(args)
        return record(*args, **kwargs)

    monkeypatch.setattr(HC, "note_unrecorded", noting)
    monkeypatch.setattr(branch, "_record_hand_commits", recording)
    return seen


def _as_built(unit, root, cycle, story) -> None:
    """The unit of a survey's answer equals, key for key, the unit
    ``story_unit.build`` answers with the keyword off."""
    built = json.loads(json.dumps(story_unit.build(root, cycle, story)))
    assert {key: unit.get(key) for key in built} == built


def test_unrecorded_a_new_wave_run_names_the_childs_hand_commit(tmp_path):
    """ORCH-626, the wave: a child's step record names a stage's commit, the
    wave run ends, the main session commits on the story's branch: a new
    wave run's survey writes that commit once, with its author, into the
    closure's hand commits, and the unit of its answer carries the item.
    The same run surveyed again writes no second entry; the same session
    surveying again while the child's first step works (a commit, no step
    record in the run: re-entered) names nothing; a takeover (the run holds
    a step record, a second step works) names that step's commit, as a
    story run of its own does."""
    root, run1 = _wave_world(tmp_path)
    tree = _tree(root)
    _childs_stage(root, run1)
    _parent_ended(root, "wave", run1)
    by_hand = _commit(tree, "Remove the unused import os")
    hand = {"commit": by_hand, "author": _line(MAIN)}

    first = _surveyed(root, "wave")
    run2 = first["run_id"]
    assert run2 not in ("", run1), first
    assert _entries(root) == [hand]
    assert _hand_items(_unit_of(first)) == [HC.item(by_hand)]

    again = _surveyed(root, "wave")
    assert again["run_id"] == run2, again
    assert _entries(root) == [hand]
    assert _hand_items(_unit_of(again)) == [HC.item(by_hand)]

    at_work = _commit(tree, "the child's first step, at work", author=STAGE, name="stage.txt")
    time.sleep(1.1)
    third = _surveyed(root, "wave")
    assert third["run_id"] == run2 and not HC.run_begun(root, run2), third
    assert _entries(root) == [hand]
    assert _hand_items(_unit_of(third)) == [HC.item(by_hand)]

    _step(root, run2, at_work, name="tests")
    second = _commit(tree, "the child's second step, at work", author=STAGE, name="stage.txt")
    fourth = _surveyed(root, "wave")
    assert fourth["run_id"] not in (run1, run2), fourth
    assert _entries(root) == [hand, {"commit": second, "author": _line(STAGE)}]
    assert _hand_items(_unit_of(fourth)) == [HC.item(by_hand), HC.item(second)]


def test_unrecorded_a_free_story_is_never_written(tmp_path):
    """The bound: a story the claims leave free (team use on, no claim) is
    listed and not admitted, and its build names nothing, though the run
    that lists it was begun new and a commit by hand stands above the
    child's recorded head (the landed form of the free story's test: the
    parent's admission called with the run)."""
    from tests.unit._team_repo import set_keys
    from vsdd.state.locks import lock_scope, run_begin
    from vsdd.state.surveys import units as units_module

    root, run1 = _wave_world(tmp_path)
    _childs_stage(root, run1)
    _parent_ended(root, "wave", run1)
    _commit(_tree(root), "a commit by the main session's hand")
    set_keys(root, "team", enabled=True)
    begun = run_begin(root, scope=lock_scope(root), workflow="wave", subject=WAVE,
                      session=SESSION, cycle="c-1")
    run = begun["run"]["id"]
    assert begun["entered"] == "new" and HC.run_begun(root, run), begun
    answer = units_module.admit_units(root, "c-1", [SUBJECT], run, wait=0)
    assert [unit["id"] for unit in answer["units"]] == [SUBJECT], answer
    assert _entries(root) is None
    assert _hand_items(answer["units"][0]) == []


def test_unrecorded_a_pending_first_call_still_names(tmp_path, monkeypatch):
    """widen-hand-commits-r1-C2-1, the story's own survey: the write stands
    in the call that begins the run — a row after ``begin`` — before
    ``settle`` measures the story again. A first call whose re-measure
    answers pending (red measured again at the recorded commit, the job not
    answered) has written the commit by hand; the same command run again
    re-enters the run, writes nothing, and its unit carries the item."""
    from tests.unit import survey_build_project as sbp

    root = sbp.make(tmp_path)
    run0 = _surveyed(root, "story", "--subject", SUBJECT)["run_id"]
    tree = _tree(root)
    stage = _commit(tree, "the tests step's commit", author=STAGE, name="stage.txt")
    _step(root, run0, stage, name="tests")
    _tests_done_at(root, stage)
    by_hand = _commit(tree, "a commit by the main session's hand")
    hand = {"commit": by_hand, "author": _line(MAIN)}
    measured = _red_pending_once(monkeypatch)

    first = _surveyed(root, "story", "--subject", SUBJECT)
    assert first.get("state") == "pending", first
    assert measured == [stage]
    assert _entries(root) == [hand]

    time.sleep(1.1)
    second = _surveyed(root, "story", "--subject", SUBJECT)
    assert second.get("ok") is True and second["run_id"] not in ("", run0), second
    assert not HC.run_begun(root, second["run_id"]), "the second call re-entered the run"
    assert _entries(root) == [hand]
    assert _hand_items(_unit_of(second)) == [HC.item(by_hand)]


def test_unrecorded_a_pending_first_wave_call_still_names(tmp_path, monkeypatch):
    """widen-hand-commits-r1-C2-1, the wave: the write stands in the wave's
    admission, between ``admit`` and ``settle``. A first call whose
    re-measure of the child answers pending has written the commit by
    hand; the same command run again re-enters the wave run, writes
    nothing, and the child's unit carries the item."""
    root, run1 = _wave_world(tmp_path)
    tree = _tree(root)
    stage = _childs_stage(root, run1)
    _parent_ended(root, "wave", run1)
    _tests_done_at(root, stage)
    by_hand = _commit(tree, "a commit by the main session's hand")
    hand = {"commit": by_hand, "author": _line(MAIN)}
    measured = _red_pending_once(monkeypatch)

    first = _surveyed(root, "wave")
    assert first.get("state") == "pending", first
    assert measured == [stage]
    assert _entries(root) == [hand]

    time.sleep(1.1)
    second = _surveyed(root, "wave")
    assert second.get("ok") is True and second["run_id"] not in ("", run1), second
    assert not HC.run_begun(root, second["run_id"]), "the second call re-entered the run"
    assert _entries(root) == [hand]
    assert _hand_items(_unit_of(second)) == [HC.item(by_hand)]


def test_unrecorded_bound_the_wave_survey_writes_nothing(tmp_path, monkeypatch):
    """The bound: with no commit outside the steps (the child's step record
    names the worktree's head), a new wave run's survey runs the writer,
    which answers ``[]``: T-BRANCH's writer is not reached, the closure
    holds no hand commits, and the unit of the answer equals, key for key,
    the unit ``build`` answers with the keyword off."""
    root, run1 = _wave_world(tmp_path)
    _childs_stage(root, run1)
    _parent_ended(root, "wave", run1)
    seen = _spied(monkeypatch)
    data = _surveyed(root, "wave")
    assert seen == {"answers": [[]], "writes": []}, seen
    assert _entries(root) is None
    _as_built(_unit_of(data), root, "c-1", SUBJECT)


def test_unrecorded_bound_the_fast_route_survey_writes_nothing(tmp_path, monkeypatch):
    """The bound, the fast route: the second feature run's survey runs the
    writer through ``build``'s keyword; with no commit outside the steps it
    answers ``[]``, T-BRANCH's writer is not reached, the closure holds no
    hand commits and the unit equals ``build``'s with the keyword off."""
    root, cycle, request, run1 = _fast_route_world(tmp_path)
    _childs_stage(root, run1, story=FAST)
    seen = _spied(monkeypatch)
    data = _surveyed(root, "feature", "--request-uri", request)
    assert data["run_id"] not in ("", run1), data
    assert seen == {"answers": [[]], "writes": []}, seen
    assert _entries(root, cycle, FAST) is None
    _as_built(_unit_of(data, FAST), root, cycle, FAST)


def test_unrecorded_bound_the_maintain_survey_writes_nothing(tmp_path, monkeypatch):
    """The bound, the maintain run: a new maintain run's survey runs the
    writer through ``build``'s keyword; with no commit outside the steps it
    answers ``[]``, T-BRANCH's writer is not reached, the closure holds no
    hand commits and the unit equals ``build``'s with the keyword off."""
    from vsdd.state.cycles import STANDING

    root, run1 = _maintain_world(tmp_path)
    _childs_stage(root, run1)
    _parent_ended(root, "maintain", run1)
    seen = _spied(monkeypatch)
    data = _surveyed(root, "maintain")
    assert data["run_id"] not in ("", run1), data
    assert seen == {"answers": [[]], "writes": []}, seen
    assert _entries(root, STANDING) is None
    _as_built(_unit_of(data), root, STANDING, SUBJECT)


def test_unrecorded_bound_the_story_survey_writes_nothing(tmp_path, monkeypatch):
    """The bound, the story's own survey: the row after ``begin`` and the
    units step both run the writer; with no commit outside the steps each
    answers ``[]``, T-BRANCH's writer is not reached, the closure holds no
    hand commits and the unit equals ``build``'s with the keyword off, key
    for key (the survey adds the open findings beside them)."""
    from tests.unit import survey_build_project as sbp

    root = sbp.make(tmp_path)
    run0 = _surveyed(root, "story", "--subject", SUBJECT)["run_id"]
    _childs_stage(root, run0)
    seen = _spied(monkeypatch)
    data = _surveyed(root, "story", "--subject", SUBJECT)
    assert data["run_id"] not in ("", run0), data
    assert seen == {"answers": [[], []], "writes": []}, seen
    assert _entries(root) is None
    _as_built(_unit_of(data), root, "c-1", SUBJECT)


def test_unrecorded_bound_a_report_only_maintain_run_writes_nothing(tmp_path, monkeypatch):
    """The bound: a report-only maintain run takes no lock — no lock entry
    names its run, so ``run_begun`` answers False — and its survey writes
    nothing though a commit by hand stands above the child's recorded
    head."""
    from vsdd.state.cycles import STANDING
    from vsdd.state.locks import lock_entries

    root, run1 = _maintain_world(tmp_path)
    _childs_stage(root, run1)
    _parent_ended(root, "maintain", run1)
    _commit(_tree(root), "a commit by the main session's hand")
    seen = _spied(monkeypatch)
    data = _surveyed(root, "maintain", "--report-only")
    assert data["config"]["frame"]["report_only"] is True, data
    assert data["run_id"] not in ("", run1), data
    assert not [one for one in lock_entries(root) if one.get("run") == data["run_id"]]
    assert not HC.run_begun(root, data["run_id"])
    assert seen == {"answers": [], "writes": []}, seen
    assert _entries(root, STANDING) is None
    assert _hand_items(_unit_of(data)) == []


def test_unrecorded_bound_a_report_only_survey_resuming_a_locking_run_writes_nothing(tmp_path):
    """The bound: a report-only maintain survey resumes the same session's
    live run that holds no step record (D11) — here the locking run a
    maintain survey began a moment before, whose child's first step is at
    work (a commit, no record) — and refreshes no ``seen``, so
    ``run_begun`` reads that run as begun; the survey passes no run to
    ``build`` and names nothing, as a report-only run never writes."""
    from vsdd.state.cycles import STANDING

    root, run1 = _maintain_world(tmp_path)
    tree = _tree(root)
    _childs_stage(root, run1)
    _parent_ended(root, "maintain", run1)
    run2 = _surveyed(root, "maintain")["run_id"]
    _commit(tree, "the child's first step, at work", author=STAGE, name="stage.txt")
    time.sleep(1.1)
    data = _surveyed(root, "maintain", "--report-only")
    assert data["config"]["frame"]["report_only"] is True, data
    assert data["run_id"] == run2 and HC.run_begun(root, run2), data
    assert _entries(root, STANDING) is None
    assert _hand_items(_unit_of(data)) == []


def test_unrecorded_a_fast_route_names_at_a_new_run_not_at_a_reentry(tmp_path):
    """ORCH-626, the fast route: the admission and the build stand with no
    measure between, so the write is ``build``'s keyword. A new run — the
    same session's survey taking over the run whose child's record stands —
    names the main session's commit; the same session surveying again while
    the child's first step of that run works (re-entered) names nothing."""
    root, cycle, request, run1 = _fast_route_world(tmp_path)
    tree = root / ".worktrees" / FAST
    _childs_stage(root, run1, story=FAST)
    by_hand = _commit(tree, "a commit by the main session's hand")
    hand = {"commit": by_hand, "author": _line(MAIN)}

    taken = _surveyed(root, "feature", "--request-uri", request)
    run2 = taken["run_id"]
    assert run2 not in ("", run1), taken
    assert _entries(root, cycle, FAST) == [hand]
    assert _hand_items(_unit_of(taken, FAST)) == [HC.item(by_hand)]

    _commit(tree, "the child's first step, at work", author=STAGE, name="stage.txt")
    time.sleep(1.1)
    again = _surveyed(root, "feature", "--request-uri", request)
    assert again["run_id"] == run2 and not HC.run_begun(root, run2), again
    assert _entries(root, cycle, FAST) == [hand]
    assert _hand_items(_unit_of(again, FAST)) == [HC.item(by_hand)]


def test_unrecorded_a_maintain_run_names_at_a_new_run_not_at_a_reentry(tmp_path):
    """ORCH-626, the maintain run: the units step builds the run's stories
    with no measure between, so the write is ``build``'s keyword. A new
    maintain run after an ended one names the main session's commit; the
    same session surveying again while the child's first step of that run
    works (re-entered) names nothing."""
    from vsdd.state.cycles import STANDING

    root, run1 = _maintain_world(tmp_path)
    tree = _tree(root)
    _childs_stage(root, run1)
    _parent_ended(root, "maintain", run1)
    by_hand = _commit(tree, "a commit by the main session's hand")
    hand = {"commit": by_hand, "author": _line(MAIN)}

    first = _surveyed(root, "maintain")
    run2 = first["run_id"]
    assert run2 not in ("", run1), first
    assert _entries(root, STANDING) == [hand]
    assert _hand_items(_unit_of(first)) == [HC.item(by_hand)]

    _commit(tree, "the child's first step, at work", author=STAGE, name="stage.txt")
    time.sleep(1.1)
    again = _surveyed(root, "maintain")
    assert again["run_id"] == run2 and not HC.run_begun(root, run2), again
    assert _entries(root, STANDING) == [hand]
    assert _hand_items(_unit_of(again)) == [HC.item(by_hand)]


def test_unrecorded_the_legs_shape_as_a_child_of_a_fast_route(tmp_path):
    """The leg's own shape (rehearse-x-brown-bare-1, S-1.01): the story ran
    as a child of feature runs on a fast route, and no story run of its own
    stands. The first feature run's child's implement step ends blocked at
    a stage's commit; the main session commits above it on the story's
    branch (the history is git's own: ``git log --no-merges`` holds that one
    commit); the second feature run's survey names the main session's
    commit once, with its author, before the child's next step records it
    as its own head. After that record a further run adds nothing, and the
    item stays while the story is undelivered."""
    root, cycle, request, run1 = _fast_route_world(tmp_path)
    tree = root / ".worktrees" / FAST
    stage = _childs_stage(root, run1, story=FAST, status="blocked")
    by_hand = _commit(tree, "Remove the unused import os from tally/units.py")
    assert _git(tree, "log", "--no-merges", "--format=%H", f"{stage}..{by_hand}") == by_hand
    hand = {"commit": by_hand, "author": _line(MAIN)}

    second = _surveyed(root, "feature", "--request-uri", request)
    run2 = second["run_id"]
    assert run2 not in ("", run1), second
    assert _entries(root, cycle, FAST) == [hand]
    assert _hand_items(_unit_of(second, FAST)) == [HC.item(by_hand)]

    # The child's next step ends done with the main session's commit as its
    # head, having committed nothing itself: the leg's next implement record.
    _step(root, run2, by_hand, subject=FAST)
    third = _surveyed(root, "feature", "--request-uri", request)
    assert third["run_id"] not in ("", run1, run2), third
    assert _entries(root, cycle, FAST) == [hand]
    assert _hand_items(_unit_of(third, FAST)) == [HC.item(by_hand)]


# ------------------------------------------------------- hi::re-entered --
#
# widen-hand-commits-r1-C2-1, its second round: the writer's one switch. A
# run the survey began (new or taken over) writes the whole range; a run it
# re-entered writes the commits made before the run began — no step of the
# run can have made one, its steps starting only after a call of the run has
# answered its units — and none made since. So a first call that stops or
# dies before its write leaves the commit by hand to the call that re-enters
# the run: a baseline take that answers pending before the units step, where
# the wave and the fast route write; a call killed before its write. Every
# parent's survey is played through the real ``vsdd`` commands, the calls
# real seconds apart.


class _Killed(BaseException):
    """A call that dies where it stands: no ``except Exception`` of the
    survey catches it, so the run and the lock stay as a killed process
    leaves them."""


def _commit_at(tree, message, seconds, *, author=MAIN, name="by_hand.txt") -> str:
    """One commit whose committer time is ``seconds`` (epoch), the input the
    re-entered run's switch reads."""
    import os

    target = Path(tree) / name
    target.write_text(f"{message}\n", encoding="utf-8")
    environ = dict(os.environ, GIT_COMMITTER_DATE=f"@{int(seconds)} +0000")
    for args in (("add", name), ("commit", "-qm", message)):
        subprocess.run(["git", "-C", str(tree), "-c", f"user.name={author[0]}",
                        "-c", f"user.email={author[1]}", *args],
                       env=environ, check=True, capture_output=True, text=True)
    return _git(tree, "rev-parse", "HEAD")


def _lock_run(root, workflow) -> str:
    """The run the one lock entry of ``workflow`` names."""
    from vsdd.state.locks import lock_entries

    (entry,) = [one for one in lock_entries(root) if one.get("workflow") == workflow]
    return str(entry["run"])


def _baseline_take_pending_once(root, cycle, monkeypatch) -> list:
    """D6's take as the leg's shape gives it: the cycle names the ``ingest``
    baseline, whose record reads ``none`` in a part whose command is set
    now; the take's job has not answered at its first call (pending) and is
    done after (the landed form: ``test_survey_upkeep_baseline``). Answers
    the commits the take was asked for."""
    from tests.unit._repo import set_keys
    from vsdd.gates import baseline as bl
    from vsdd.state.cycles import cycle_read, cycle_write

    bl.create(root, "ingest", head=_git(root, "rev-parse", "HEAD"))
    record = cycle_read(root, cycle)
    record["baseline"] = "ingest"
    cycle_write(root, record)
    set_keys(root, "commands", test="uv run pytest -q")
    taken: list = []

    def take_job(project, name, commit, *, wait=None, retry="", session_id=None):
        taken.append(commit)
        if len(taken) == 1:
            return {"ok": True, "state": "pending", "retry": retry}
        return {"ok": True, "state": "done"}

    monkeypatch.setattr(bl, "take_job", take_job)
    return taken


def _dies_once(monkeypatch) -> list:
    """``HC.note_at_begin`` dies at its first call, before it writes; it is
    itself after that. Answers the calls."""
    real, calls = HC.note_at_begin, []

    def dying(*args, **kwargs):
        calls.append(args)
        if len(calls) == 1:
            raise _Killed()
        return real(*args, **kwargs)

    monkeypatch.setattr(HC, "note_at_begin", dying)
    return calls


def test_unrecorded_a_reentered_run_names_what_stood_before_it_began(tmp_path):
    """The switch's second half: a re-entered run writes the commits on the
    story's branch committed before the second the run began (its lock
    entry's ``taken``) and none committed since — the run's first second is
    the run's own, the stamps being whole seconds — so the commit by hand
    is named and the first step's commits at work are not; a further call
    rewrites nothing."""
    from vsdd.state.store import parse_time

    root, tree, _base, run0 = verdict_project(tmp_path)
    _recorded_stage(root, tree, run0)
    start = _stamp(-30)
    began = int(parse_time(start))
    by_hand = _commit_at(tree, "a commit by hand before the run", began - 1)
    first = _begin(root, now=start)
    assert first["entered"] == "new"
    _commit_at(tree, "the first step's commit, in the run's first second", began,
               author=STAGE, name="stage.txt")
    _commit_at(tree, "the first step's next commit", began + 5, author=STAGE, name="stage.txt")
    again = _begin(root, now=_stamp(31))
    run = again["run"]["id"]
    assert again["entered"] == "reentered" and run == first["run"]["id"]
    assert not HC.run_begun(root, run)

    unit = _survey(root, again)
    assert _recorded(root) == [{"commit": by_hand, "author": _line(MAIN)}]
    assert _hand_items(unit) == [HC.item(by_hand)]
    path = _closure_path(root)
    kept = (path.stat().st_ino, path.read_bytes())
    assert _hand_items(_survey(root, again)) == [HC.item(by_hand)]
    assert (path.stat().st_ino, path.read_bytes()) == kept


def test_unrecorded_a_reentered_run_reads_no_times_of_another_shape(tmp_path, monkeypatch):
    """5.4 (2): a re-entered run's committer times are read one a commit of
    the range, in its order; an answer of another length, or a time that
    is no number, is git's fault: nothing is written and the writer answers
    ``[]``. Read as git answers, both commits made before the run are
    written."""
    from vsdd.state.store import parse_time

    root, tree, _base, run0 = verdict_project(tmp_path)
    _recorded_stage(root, tree, run0)
    start = _stamp(-30)
    began = int(parse_time(start))
    _commit_at(tree, "a commit by hand before the run", began - 2)
    _commit_at(tree, "another commit by hand before the run", began - 1, name="more.txt")
    run = _begin(root, now=start)["run"]["id"]
    assert _begin(root, now=_stamp(31))["entered"] == "reentered"
    head = _git(tree, "rev-parse", "HEAD")
    real = HC.git
    for raw in ("1\n", "1\nlater\n"):
        def times(where, *args, raw=raw, **kwargs):
            if "--no-walk=unsorted" in args:
                return raw
            return real(where, *args, **kwargs)

        monkeypatch.setattr(HC, "git", times)
        assert HC.note_in_run(root, "c-1", SUBJECT, head, run) == [], raw
        assert _recorded(root) is None
    monkeypatch.setattr(HC, "git", real)
    assert len(HC.note_in_run(root, "c-1", SUBJECT, head, run)) == 2
    assert len(_recorded(root)) == 2


def test_unrecorded_a_pending_baseline_take_first_call_still_names_on_the_fast_route(
        tmp_path, monkeypatch):
    """widen-hand-commits-r1-C2-1 (1), the fast route: the baseline take (D6,
    a row after ``settle``) answers pending before the units step, where the
    fast route admits and builds the story, so the first call of the new run
    hands no unit over and writes nothing; the same command run again
    re-enters that run and writes the main session's commit, made before the
    run began, and the unit carries the item. The child's next step records
    the commit as its own head; a further run keeps the entry, once."""
    root, cycle, request, run1 = _fast_route_world(tmp_path)
    tree = root / ".worktrees" / FAST
    _childs_stage(root, run1, story=FAST, status="blocked")
    by_hand = _commit(tree, "Remove the unused import os from tally/units.py")
    hand = {"commit": by_hand, "author": _line(MAIN)}
    taken = _baseline_take_pending_once(root, cycle, monkeypatch)
    time.sleep(1.1)  # the run begins in a later second than the commit

    first = _surveyed(root, "feature", "--request-uri", request)
    assert first.get("state") == "pending" and len(taken) == 1, first
    run2 = _lock_run(root, "feature")
    assert run2 != run1
    assert _entries(root, cycle, FAST) is None

    time.sleep(1.1)
    second = _surveyed(root, "feature", "--request-uri", request)
    assert second["run_id"] == run2 and not HC.run_begun(root, run2), second
    assert _entries(root, cycle, FAST) == [hand]
    assert _hand_items(_unit_of(second, FAST)) == [HC.item(by_hand)]

    _step(root, run2, by_hand, subject=FAST)
    third = _surveyed(root, "feature", "--request-uri", request)
    assert third["run_id"] not in ("", run1, run2), third
    assert _entries(root, cycle, FAST) == [hand]
    assert _hand_items(_unit_of(third, FAST)) == [HC.item(by_hand)]


def test_unrecorded_a_pending_baseline_take_first_call_still_names_on_the_wave(
        tmp_path, monkeypatch):
    """widen-hand-commits-r1-C2-1 (1), the wave: the baseline take answers
    pending before the units step, where the wave admits its story and
    writes, so the first call of the new wave run writes nothing; the same
    command run again re-enters that run, writes the main session's commit,
    made before the run began, and the child's unit carries the item."""
    root, run1 = _wave_world(tmp_path)
    tree = _tree(root)
    _childs_stage(root, run1)
    _parent_ended(root, "wave", run1)
    by_hand = _commit(tree, "a commit by the main session's hand")
    hand = {"commit": by_hand, "author": _line(MAIN)}
    taken = _baseline_take_pending_once(root, "c-1", monkeypatch)
    time.sleep(1.1)

    first = _surveyed(root, "wave")
    assert first.get("state") == "pending" and len(taken) == 1, first
    run2 = _lock_run(root, "wave")
    assert run2 != run1
    assert _entries(root) is None

    time.sleep(1.1)
    second = _surveyed(root, "wave")
    assert second["run_id"] == run2 and not HC.run_begun(root, run2), second
    assert _entries(root) == [hand]
    assert _hand_items(_unit_of(second)) == [HC.item(by_hand)]


def test_unrecorded_a_first_wave_call_killed_before_its_write_still_names(tmp_path, monkeypatch):
    """widen-hand-commits-r1-C2-1 (2), the wave: the first call of a new wave
    run dies after the story's admission and before its write (as a call
    killed while the wave re-measures an earlier story would); the run and
    the lock stay. The same command run again re-enters the run and writes
    the main session's commit, made before the run began; the unit carries
    the item."""
    root, run1 = _wave_world(tmp_path)
    tree = _tree(root)
    _childs_stage(root, run1)
    _parent_ended(root, "wave", run1)
    by_hand = _commit(tree, "a commit by the main session's hand")
    hand = {"commit": by_hand, "author": _line(MAIN)}
    calls = _dies_once(monkeypatch)
    time.sleep(1.1)

    with pytest.raises(_Killed):
        _cli(root, "survey", "wave")
    assert len(calls) == 1
    run2 = _lock_run(root, "wave")
    assert run2 != run1
    assert _entries(root) is None

    time.sleep(1.1)
    second = _surveyed(root, "wave")
    assert second["run_id"] == run2 and not HC.run_begun(root, run2), second
    assert _entries(root) == [hand]
    assert _hand_items(_unit_of(second)) == [HC.item(by_hand)]


def test_unrecorded_a_first_story_call_killed_before_its_write_still_names(tmp_path, monkeypatch):
    """widen-hand-commits-r1-C2-1 (2), the story's own survey: the first call
    of a new story run dies after ``begin`` and before its row writes (as a
    call killed in the claim's or T-BRANCH's row would); the same command
    run again re-enters the run, writes the main session's commit, made
    before the run began, and the unit carries the item."""
    from tests.unit import survey_build_project as sbp

    root = sbp.make(tmp_path)
    run0 = _surveyed(root, "story", "--subject", SUBJECT)["run_id"]
    tree = _tree(root)
    stage = _commit(tree, "the tests step's commit", author=STAGE, name="stage.txt")
    _step(root, run0, stage, name="tests")
    by_hand = _commit(tree, "a commit by the main session's hand")
    hand = {"commit": by_hand, "author": _line(MAIN)}
    calls = _dies_once(monkeypatch)
    time.sleep(1.1)

    with pytest.raises(_Killed):
        _cli(root, "survey", "story", "--subject", SUBJECT)
    assert len(calls) == 1
    run1 = _lock_run(root, "story")
    assert run1 != run0
    assert _entries(root) is None

    time.sleep(1.1)
    second = _surveyed(root, "story", "--subject", SUBJECT)
    assert second["run_id"] == run1 and not HC.run_begun(root, run1), second
    assert _entries(root) == [hand]
    assert _hand_items(_unit_of(second)) == [HC.item(by_hand)]


# ------------------------------------------------------ hi::begin guards --
#
# widen-hand-commits-r2-C1-1: the guards of the begin's write, each turned.


def test_unrecorded_the_story_row_writes_in_the_story_frame_alone(tmp_path):
    """(1) A row after ``begin`` runs in every frame's survey; the story's
    writes in the story frame alone. Called in a wave's frame with the
    story's id as its subject and a run begun new, it writes nothing; in the
    story's frame the same call writes the commit by hand."""
    from vsdd.state.surveys import story as story_frame

    root, tree, _base, run0 = verdict_project(tmp_path)
    _recorded_stage(root, tree, run0)
    by_hand = _commit(tree, "a commit by hand")
    run = _begin(root)["run"]["id"]
    assert HC.run_begun(root, run)

    def ctx(workflow):
        return SimpleNamespace(frame=SimpleNamespace(workflow=workflow), root=root,
                               cycle="c-1", subject=SUBJECT, run_id=run)

    story_frame.note_hand_commits(ctx("wave"))
    assert _recorded(root) is None
    story_frame.note_hand_commits(ctx("story"))
    assert _recorded(root) == [{"commit": by_hand, "author": _line(MAIN)}]


def test_unrecorded_at_begin_reads_no_folder_that_is_not_a_worktree(tmp_path, monkeypatch):
    """(2) The begin's write reads the story's head where the worktree's
    ``.git`` stands and nowhere else: the worktree removed, an empty folder
    left at its path (where git would read the project's own head), the
    story's branch holding a commit by hand, the write answers ``[]`` and
    runs no git in that folder."""
    root, tree, _base, run0 = verdict_project(tmp_path)
    _recorded_stage(root, tree, run0)
    _commit(tree, "a commit by hand")
    run = _begin(root)["run"]["id"]
    _git(root, "worktree", "remove", "--force", str(tree))
    tree.mkdir(parents=True)
    real, places = HC.git, []

    def spied(where, *args, **kwargs):
        places.append(Path(where).resolve())
        return real(where, *args, **kwargs)

    monkeypatch.setattr(HC, "git", spied)
    assert HC.note_at_begin(root, "c-1", SUBJECT, run) == []
    assert tree.resolve() not in places, places
    assert _recorded(root) is None


def test_unrecorded_at_begin_a_story_id_the_worktrees_refuse_writes_nothing(tmp_path):
    """(3) A story id outside the worktrees' grammar (``worktrees.story_path``
    refuses it with ``WorktreeError``) is the begin's edge, never a raise out
    of the survey: the write answers ``[]``. The id holds no space: one with
    a space is refused before, as no safe path segment, by the store's own
    error."""
    root, tree, _base, run0 = verdict_project(tmp_path)
    _recorded_stage(root, tree, run0)
    _commit(tree, "a commit by hand")
    run = _begin(root)["run"]["id"]
    assert HC.run_begun(root, run)
    assert HC.note_at_begin(root, "c-1", "not-a-story", run) == []
    assert HC.note_at_begin(root, "c-1", "not a story", run) == []
    assert _recorded(root) is None
