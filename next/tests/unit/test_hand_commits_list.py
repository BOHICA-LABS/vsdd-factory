"""The listing library: what a hand commit is, where the range starts, and
when it cannot be measured at all (plan widen/wave-6/hand-commits-1.md 3.2,
5.1, 5.4; T7's worked examples; the oracle's differential)."""

from __future__ import annotations

import ast
import shutil
from pathlib import Path

import pytest

from tests.unit import hand_commits_oracle as oracle
from tests.unit import hand_commits_project as hp
from tests.unit.state_fixtures import CYCLE

from vsdd.config import ConfigError
from vsdd.state import handcommits as HC
from vsdd.state.gitrun import GitError
from vsdd.state.store import StoreError

LISTED_KEYS = {"commit", "author", "subject"}


def _listing(h, **kw):
    kw.setdefault("branch", "develop")
    kw.setdefault("head", h.head)
    return HC.listing(h.root, h.cycle, **kw)


def _past_the_store(h, story: str, **payload) -> None:
    """Change the story's closure past the store: the record is read,
    changed and written as bytes, never by ``write_record``. A deliberately
    wrong delivery shape is the library's fault to answer — the tightened
    schema would refuse the write before the library is asked (ORCH-639).
    The read is of the bytes alone: a record already carrying a shape the
    schema refuses is read back the same way."""
    import json

    from vsdd.state.cycles import closure_path

    path = closure_path(h.root, h.cycle, "story", story)
    if path.is_file():
        record = json.loads(path.read_text(encoding="utf-8"))
    else:
        record = {
            "schema": 1,
            "workflow": "story",
            "subject": story,
            "cycle": h.cycle,
            "state": "open",
            "stages": {},
        }
    record.setdefault("delivery", {}).update(payload)
    record["position"] = "delivered"
    path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")


# ------------------------------------------------------------- 3.2's table --


def test_paths(tmp_path):
    """Row 3, both cases: the remote gone, and no cycle at all — the
    answer is ``off`` with nothing listed."""
    h = hp.make(tmp_path)
    hp._git(h.root, "remote", "remove", "origin")
    hp._git(h.root, "config", "branch.develop.remote", "gone-remote")
    off = _listing(h)
    assert (off.state, off.error, off.commits, off.more) == ("off", "", (), 0)

    h2 = hp.make(tmp_path / "acyclic")
    off = HC.listing(h2.root, "", branch="develop", head=h2.head)
    assert (off.state, off.commits) == ("off", ())


def test_listed_entries_are_whole_commits_oldest_first(tmp_path):
    """Row 1: a teammate's commit on the target: ``listed``, the entries'
    keys, oldest first."""
    h = hp.make(tmp_path)
    hp.close_wave(h, "w1")
    one = hp.commit(h, {"notes/one.txt": "1\n"}, "teammate one")
    two = hp.commit(h, {"notes/two.txt": "2\n"}, "teammate two")
    listed = _listing(h)
    assert listed.state == "listed"
    assert listed.error == ""
    assert [row["commit"] for row in listed.commits] == [one, two]
    assert set(listed.commits[0]) == LISTED_KEYS
    assert listed.more == 0


def test_team_off(tmp_path):
    """D33-23, part 6: the listing runs with team use off and the answer is
    the same one the teammate's commit gets on a team — and with team use
    on, the same again: T-NOTICE never reads ``team.enabled``."""
    h = hp.make(tmp_path, team=True)
    hp.close_wave(h, "w1")
    one = hp.commit(h, {"notes/one.txt": "1\n"}, "teammate one")
    on = _listing(h)
    assert on.state == "listed" and [r["commit"] for r in on.commits] == [one]

    from tests.unit._repo import set_keys

    set_keys(h.root, "team", enabled=False)
    off = _listing(h)
    assert off.state == "listed"
    assert [r["commit"] for r in off.commits] == [one]
    assert (off.start, off.more) == (on.start, on.more)


# --------------------------------------------------------- T7's examples --


def test_examples(tmp_path):
    """What is a hand commit, from TDC's head and T-NOTICE: each example a
    case, the count the listing names."""
    h = hp.make(tmp_path)
    start = hp.close_wave(h, "w1")

    def counted(**kw):
        answer = _listing(h, **kw)
        assert answer.state == "listed", answer.error
        return len(answer.commits) + answer.more

    # A --no-ff delivery, recorded: 0.
    side = oracle._side(h, 1, 1)
    hp.commit(h, {"feat.txt": "x\n"}, "the story's work", repo=side)
    merged = hp.merge(h, oracle._branch(1, 1), "merge S-1")
    hp.delivery(h, "S-1", merged_sha=merged, landed=[merged])
    assert counted() == 0
    # A squash delivery, recorded: 0.
    squash = hp.commit(h, {"sq.txt": "x\n"}, "a squash delivery")
    hp.delivery(h, "S-2", merged_sha=squash, landed=[squash])
    assert counted() == 0
    # A teammate's commit: 1.
    hand = hp.commit(h, {"hand.txt": "x\n"}, "a teammate's commit")
    assert counted() == 1
    # A hand merge of three side commits: 1.
    side = oracle._side(h, 1, 2)
    for number in range(3):
        hp.commit(h, {f"side{number}.txt": "x\n"}, f"side {number}", repo=side)
    hand_m = hp.merge(h, oracle._branch(1, 2), "a hand merge")
    assert counted(head=hand_m) == 2  # the teammate's and the merge
    _ = hand
    # A pr delivery whose landed holds its three ids: 0; one id missing: 1.
    hp._git(h.root, "reset", "-q", "--hard", f"{hand}~1")
    landed = hp.commit(h, {"pr1.txt": "x\n"}, "pr one")
    second = hp.commit(h, {"pr2.txt": "x\n"}, "pr two")
    third = hp.commit(h, {"pr3.txt": "x\n"}, "pr three")
    hp.delivery(h, "S-3", merged_sha=landed, landed=[landed, second, third])
    assert counted() == 0
    hp.delivery(h, "S-3", merged_sha=landed,
                landed=[landed, second], base=start)  # one id missing
    assert counted() == 1  # the third commit is in no record
    missing = third
    # An unreviewed adoption: 1.
    unrev_side = oracle._side(h, 1, 3)
    landed_u = hp.commit(h, {"u.txt": "x\n"}, "the outside work",
                         repo=unrev_side)
    u_merged = hp.merge(h, oracle._branch(1, 3), "merged outside")
    hp.delivery(h, "S-4", merged_sha=u_merged,
                merged_by={"person": "Ada", "clone": "l1", "how": "unreviewed"},
                landed=[u_merged])
    assert counted() == 2  # what the unreviewed delivery landed, and the miss
    _ = landed_u
    # A release commit and its recorded merge back: 0.
    rc = hp.commit(h, {"rel.txt": "x\n"}, "a release commit")
    back = hp.commit(h, {"back.txt": "x\n"}, "the recorded merge back")
    hp.release(h, commit=rc, landed=[{"branch": "develop", "commit": rc, "pr": ""},
                                     {"branch": "develop", "commit": back, "pr": ""}])
    assert counted() == 2  # the miss, and the unreviewed adoption's merge
    _ = missing
    # The commit at the start: 0; the head: 1. The residuals of the cases
    # above (the pr id miss and the unreviewed adoption's merge) stay listed.
    assert counted(head=start, before="") == 0
    head_sha = hp.commit(h, {"head.txt": "x\n"}, "at the head")
    listed = _listing(h)
    assert [row["commit"] for row in listed.commits] == [
        missing, u_merged, head_sha]
    # An empty range: 0.
    assert counted(head=start) == 0


def test_a_state_commit_is_a_hand_commit(tmp_path):
    """The inverted sense of the tool's-own exclusion (F11): the factory
    never commits to a product branch of its own motion, so every
    first-parent commit is a hand commit — one under ``.factory/`` too,
    should a person make it, is listed."""
    h = hp.make(tmp_path)
    hp.close_wave(h, "w1")
    own = hp.commit(h, {".factory/local/notes/state.txt": "state\n"},
                    "the tool's own state commit", force=True)
    hand = hp.commit(h, {"hand.txt": "x\n"}, "a teammate's commit")
    assert [row["commit"] for row in _listing(h).commits] == [own, hand]


# ------------------------------------------------------------------ 3.2's start --


def test_start(tmp_path):
    """The start, by hand (T7): a baseline at B; none, base b1 under b2:
    b1; W-01 closed with done rounds at s1, s2, the gate of W-02: s2; W-02
    open with a done round: W-01's; no story: the head."""
    h = hp.make(tmp_path)
    base = hp.close_wave(h, "w1")  # a history with a closed wave at the base
    hand = hp.commit(h, {"hand.txt": "x\n"}, "a teammate's commit")
    listed = _listing(h)
    assert listed.start == base  # W-01 closed with one done round: the base

    # w1 with two done rounds: the highest numbered wins.
    from vsdd.state.cycles import closure_update

    _s1, s2 = base, hand
    closure_update(h.root, h.cycle, "wave", "w1",
                   lambda record: record["stages"].update(
                       {"gate-r2": {"state": "done", "sha": s2, "round": 2,
                                    "at": ""}}))
    assert _listing(h).start == s2
    # A wave surveyed at itself measures from the wave before it, not from
    # its own round (3.2, `before`): at before="w1" no wave qualifies, and
    # with no baseline and no stories the head in hand stands — the range
    # is empty, `listed` with nothing.
    before_w1 = _listing(h, before="w1")
    assert before_w1.start == h.head
    assert before_w1.commits == ()
    # A second CLOSED wave after w1: the gate of w2 asked, the start is
    # w1's round (the highest done round of the last closed wave before
    # it) — not w2's own.
    hp.commit(h, {"w2x.txt": "x\n"}, "w2's own work")
    w2x = hp._git(h.root, "rev-parse", "HEAD")
    from tests.unit.survey_build_project import plan_waves

    plan_waves(h.root, {"w1": ["S-9.01"], "w2": ["S-9.01"]}, cycle=h.cycle)
    closure_update(h.root, h.cycle, "wave", "w2",
                   lambda record: record["stages"].update(
                       {"gate-r1": {"state": "done", "sha": w2x, "round": 1,
                                    "at": ""}}))
    closure_update(h.root, h.cycle, "wave", "w2",
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-12-02T08:00:00Z"}))
    after = hp.commit(h, {"after w2.txt": "x\n"}, "after w2's round")
    at_w2 = _listing(h, before="w2")
    assert at_w2.start == s2
    assert at_w2.commits[-1]["commit"] == after
    assert _listing(h, before="w9").start == w2x

    # None of the waves: the stories' base under all the others.
    h2 = hp.make(tmp_path / "stories", cycle=CYCLE)
    b1 = hp.commit(h2, {"a.txt": "x\n"}, "b1")
    b2 = hp.commit(h2, {"b.txt": "x\n"}, "b2")
    hp.delivery(h2, "S-1", merged_sha="", base=b1)
    hp.delivery(h2, "S-2", merged_sha="", base=b2)
    listed = _listing(h2)
    assert listed.start == b1
    assert [row["commit"] for row in listed.commits] == [b2]

    # No story: the head (an empty range, listed with nothing).
    h3 = hp.make(tmp_path / "nostory", cycle=CYCLE)
    listed = _listing(h3)
    assert listed.start == h3.head and listed.commits == ()

    # A baseline at B: B.
    h4 = hp.make(tmp_path / "baselined", cycle=CYCLE)
    b = hp.commit(h4, {"c.txt": "x\n"}, "b")
    from vsdd.gates.baseline import create as create_baseline
    from vsdd.state.cycles import cycle_read, cycle_write

    create_baseline(h4.root, "ingest", head=b)
    record = cycle_read(h4.root, h4.cycle)
    record["baseline"] = "ingest"
    cycle_write(h4.root, record)
    hand4 = hp.commit(h4, {"d.txt": "x\n"}, "after the baseline")
    listed = _listing(h4)
    assert listed.start == b
    assert [row["commit"] for row in listed.commits] == [hand4]


# -------------------------------------------------------------------- ties --


def test_ties(tmp_path):
    """``hl::ties``: the branch ``HC.target_branch`` names is the branch
    ``WT.target_of`` acts on — the integration branch, and a hotfix's own;
    the stories' base is ``GR._base_of``'s answer."""
    from vsdd.config import load
    from vsdd.gates.gate_release import _base_of
    from vsdd.state import worktrees

    h = hp.make(tmp_path)
    config = load(h.root / ".factory" / "factory.toml")
    cycle = {"kind": "feature", "id": h.cycle}
    assert HC.target_branch(h.root, config, cycle) == worktrees.target_of(
        h.root, config, cycle)[0]

    hotfix = {"kind": "hotfix", "id": "hotfix-1.2.3", "baseline": "v1.2.3"}
    hp._git(h.root, "tag", "v1.2.3", h.head)
    assert HC.target_branch(h.root, config, hotfix) == worktrees.target_of(
        h.root, config, hotfix)[0] == "hotfix/1.2.3"

    b1 = hp.commit(h, {"a.txt": "x\n"}, "b1")
    b2 = hp.commit(h, {"b.txt": "x\n"}, "b2")
    head = hp.commit(h, {"c.txt": "x\n"}, "head")
    hp.delivery(h, "S-9.01", merged_sha=head, base=b1)
    hp.delivery(h, "S-9.02", merged_sha=head, base=b2)
    assert HC._stories_base(h.root, h.cycle) == _base_of(h.root, h.cycle, head)
    assert HC._stories_base(h.root, h.cycle) == b1


# ------------------------------------------------------------------- 5.1 --


def test_faults(tmp_path):
    """5.1: a shallow clone names `git fetch --unshallow`; an ancestry git
    cannot answer is git's line; a record that does not read names the file
    and the key; a head no answer names its fault; an evidence subject no
    path accepts names its fault; a closure another function reads names
    it; a hotfix id that spells no version is the typed refusal."""
    h = hp.make(tmp_path)
    start = hp.close_wave(h, "w1")
    hand = hp.commit(h, {"hand.txt": "x\n"}, "a teammate's commit")
    hp.delivery(h, "S-1", merged_sha="", base=start, hand_commits=[
        {"commit": hand, "author": "Bob Field <bob@example.test>"}])

    # A recorded id that is no 40/64-hex id: the key is named. Written past
    # the store — the tightened schema would refuse the whole record before
    # the library is asked, so `landed` rides valid and the wrong id reaches
    # the library's own grammar, which names the key.
    _past_the_store(h, "S-9", merged_sha="short", landed=["0" * 40])
    listed = _listing(h)
    assert listed.state == "unmeasured"
    assert "delivery.merged_sha" in listed.error
    _past_the_store(h, "S-9", merged_sha="0" * 40, landed=["0" * 40])

    # An ancestry git cannot answer (a round id of the wrong shape, no
    # shallow clone): git's own line, still history_unmeasured.
    from vsdd.state.cycles import closure_update

    closure_update(h.root, h.cycle, "wave", "w1",
                   lambda record: record["stages"].update(
                       {"gate-r1": {"state": "done", "sha": "f" * 40,
                                    "round": 1, "at": ""}}))
    listed = _listing(h)
    assert listed.state == "unmeasured"
    assert "merge-base" in listed.error or "ancestry" in listed.error
    closure_update(h.root, h.cycle, "wave", "w1",
                   lambda record: record["stages"].update(
                       {"gate-r1": {"state": "done", "sha": start,
                                    "round": 1, "at": ""}}))

    # An empty head is nothing measured (5.1 row 6): the branch's tip
    # cannot be read, and the answer says so instead of an empty `listed`.
    empty = HC.listing(h.root, h.cycle, branch="develop", head="")
    assert empty.state == "unmeasured"
    assert "head of develop" in empty.error

    # An evidence subject whose path is refused: unmeasured, the fault
    # named — never a listing whose patches are silently missing.
    listed = _listing(h, evidence="../climb")
    assert listed.state == "unmeasured"
    assert "../climb" in listed.error and "patches" in listed.error
    # A sane subject writes the patches.
    good = _listing(h, evidence="S-9.01")
    assert good.state == "listed" and good.commits

    # The walk (5.1): every public function, every store file it reads,
    # corrupted — the function's 5.1 answer comes back and nothing raises.
    # listing answers unmeasured, packet and changelog the one fault line,
    # review_items (None, why), unit_items [], failure_line its not
    # measurable line — each naming the file and the key.
    from vsdd.state import decisions as DC

    DC.decision_open(h.root, cycle=h.cycle, kind="spec-gap", subject="w1",
                     packet="the walk's gap")
    units = h.root / ".factory" / "cycles" / h.cycle / "units"
    spots = {
        "the plan closure": units / "plan.json",
        "the wave closure": units / "wave.w1.json",
        "the story closure": units / "story.S-1.json",
        "the verify closure": units / "verify.json",
        "the release closure": units / "release.json",
        "the decision record": (h.root / ".factory" / "cycles" / h.cycle
                                / "decisions" / "spec-gap.w1.json"),
        "the configuration": h.root / ".factory" / "factory.toml",
        "the cycle record": (h.root / ".factory" / "cycles" / h.cycle
                             / "cycle.json"),
    }
    closures = ("the plan closure", "the wave closure", "the story closure",
                "the verify closure", "the release closure")
    unmeasurable = ("the story closure", "the cycle record")
    for corrupt, path in spots.items():
        kept = path.read_text(encoding="utf-8") if path.exists() else None
        path.write_text("[[not a toml line" if corrupt == "the configuration"
                        else "{not json", encoding="utf-8")
        try:
            listed = _listing(h)
            if corrupt in closures:
                assert listed.state == "unmeasured", (corrupt, listed.error)
                assert listed.error.startswith("history_unmeasured:")
            else:
                assert listed.state == "listed", (corrupt, listed.error)
            marked = HC.packet(h.root, h.cycle, {"_kind": "release"})
            assert marked and all(one.startswith("- ") for one in marked), \
                (corrupt, marked)
            if corrupt == "the decision record":
                assert any("; spec-gap: not readable:" in one
                           for one in marked), marked
            else:
                assert len(marked) == 1, (corrupt, marked)
            waved = HC.packet(h.root, h.cycle,
                              {"_kind": "wave", "_unit": "w1"})
            assert all(one.startswith("- ") for one in waved), (corrupt, waved)
            logged = HC.changelog(h.root, h.cycle)
            assert logged and logged[0].startswith("- "), (corrupt, logged)
            items, why = HC.review_items(h.root, "story", "S-1", h.head)
            if corrupt in unmeasurable:
                assert items is None and why, (corrupt, items, why)
            else:
                assert (items, why) == ([HC.item(hand)], ""), (corrupt, items)
            items, why = HC.review_items(h.root, "wave", "w1", h.head)
            if corrupt != "the decision record":
                assert items is None and why, (corrupt, items, why)
            else:
                assert items == [HC.item(hand)], (corrupt, items)
            spare, why = HC.review_items(h.root, "plan", "", h.head)
            assert (spare, why) == ([], "")
            held = HC.unit_items(h.root, h.cycle, "S-1", h.head)
            assert held == ([] if corrupt in unmeasurable
                            else [HC.item(hand)]), (corrupt, held)
            line = HC.failure_line(h.root, h.cycle, "S-1", h.head)
            want = ("hand commits: not measurable:" if corrupt in unmeasurable
                    else "hand commits on this branch:")
            assert line.startswith(want), (corrupt, line)
        finally:
            if kept is None:
                path.unlink(missing_ok=True)
            else:
                path.write_text(kept, encoding="utf-8")

    # A hotfix id that spells no version (this cycle's own id is no
    # hotfix-<version>): the typed ValueError, mapped at the packet's and
    # the change log's edge to their one fault line.
    from vsdd.state.cycles import cycle_read, cycle_write

    record = cycle_read(h.root, h.cycle)
    truth, record["kind"] = record.get("kind", ""), "hotfix"
    cycle_write(h.root, record)
    try:
        lines = HC.changelog(h.root, h.cycle)
        assert len(lines) == 1 and lines[0].startswith("- ")
        assert "hotfix" in lines[0] or "version" in lines[0]
        marked = HC.packet(h.root, h.cycle, {"_kind": "release"})
        assert len(marked) == 1 and marked[0].startswith("- ")
    finally:
        record["kind"] = truth
        cycle_write(h.root, record)

    # ``entry``'s row (5.1): a configuration that cannot be read is
    # entry's to raise — never a classing of every path as `other`.
    from vsdd.config import ConfigError

    factory = h.root / ".factory" / "factory.toml"
    kept_config = factory.read_text(encoding="utf-8")
    factory.write_text("[[not a toml line", encoding="utf-8")
    try:
        with pytest.raises(ConfigError):
            HC.entry(h.root, hand)
    finally:
        factory.write_text(kept_config, encoding="utf-8")

    # ``refuse``'s row (WR-hand-commits-1-C2-2): the note's path a file,
    # the write fails — refuse raises (a gate must learn that its refusal
    # was not noted), and ``refused`` answers ''.
    hand_dir = h.root / ".factory" / "local" / "evidence" / "_hand"
    if hand_dir.is_dir():
        shutil.rmtree(hand_dir)
    hand_dir.parent.mkdir(parents=True, exist_ok=True)
    hand_dir.write_text("not a directory", encoding="utf-8")
    try:
        with pytest.raises(OSError):
            HC.refuse(h.root, "run-x", "wave", "w1", "an error")
        assert HC.refused(h.root, "run-x") == ""
    finally:
        hand_dir.unlink()

    _ = start


def test_refused_answers_every_fault_kind_of_the_read(tmp_path, monkeypatch):
    """``refused``'s row (5.1; widen-hand-commits-1-r2-C2-1): a fault of
    the read — the store's, the filesystem's or bytes that are not
    utf-8 — is ``''``, never a raise. Held kind by kind at the read seam,
    for through the store a filesystem fault arrives wrapped: the catch's
    members are pinned where the ordinary paths wrap them."""
    from vsdd.state.store import StoreCorrupt

    faults = (
        StoreCorrupt("refused.json: does not parse"),
        OSError("the record cannot be read"),
        UnicodeDecodeError("utf-8", b"", 0, 1, "not utf-8"),
    )
    for fault in faults:
        def _raising(root, name, _fault=fault):
            raise _fault

        monkeypatch.setattr(HC, "_read_hand_record", _raising)
        assert HC.refused(tmp_path, "run-x") == "", fault


# ----------------------------------------------- the 5.1 edges, by fault kind --

_EDGE_FAULTS = (
    ("StoreError", lambda: StoreError("the store refuses")),
    ("GitError", lambda: GitError("git answered oddly", 1, "")),
    ("ConfigError", lambda: ConfigError("the configuration is wrong")),
    ("OSError", lambda: OSError("the record cannot be read")),
    ("ValueError", lambda: ValueError("a bad value")),
    ("Fault", lambda: HC._Fault("the listing faults")),
)
_EDGE_IDS = [one[0] for one in _EDGE_FAULTS]


def _raises(fault):
    def raiser(*a, **k):
        raise fault
    return raiser


@pytest.mark.parametrize("label, make_fault", _EDGE_FAULTS, ids=_EDGE_IDS)
def test_edges_of_listing(tmp_path, monkeypatch, label, make_fault):
    """listing's edge (5.1): whatever ``_EDGES`` raises in the
    measurement, the answer is ``unmeasured`` with the fault's words,
    never a raise (WR-hand-commits-1-C2-3: the inner breaker by each fault
    kind)."""
    fault = make_fault()
    monkeypatch.setattr(HC, "_listing_of", _raises(fault))
    answer = HC.listing(tmp_path, "c1", branch="develop", head="e" * 40)
    assert answer.state == "unmeasured"
    assert answer.error == f"history_unmeasured: {fault}"


@pytest.mark.parametrize("label, make_fault", _EDGE_FAULTS, ids=_EDGE_IDS)
def test_edges_of_changelog(tmp_path, monkeypatch, label, make_fault):
    """changelog's edge (5.1): a fault of the measurement is the one
    fault line naming the fault, never a raise."""
    fault = make_fault()
    monkeypatch.setattr(HC, "_changelog_of", _raises(fault))
    assert HC.changelog(tmp_path, "c1") == [f"- {fault}"]


@pytest.mark.parametrize("label, make_fault", _EDGE_FAULTS, ids=_EDGE_IDS)
def test_edges_of_review_items(tmp_path, monkeypatch, label, make_fault):
    """review_items' edge (5.1): a fault of the measurement is
    ``(None, why)`` with the fault's words, never a raise."""
    fault = make_fault()
    monkeypatch.setattr(HC, "_review_items_of", _raises(fault))
    assert HC.review_items(tmp_path, "wave", "w1", "e" * 40) == (None, str(fault))


@pytest.mark.parametrize("label, make_fault", _EDGE_FAULTS, ids=_EDGE_IDS)
def test_edges_of_unit_items(tmp_path, monkeypatch, label, make_fault):
    """unit_items' edge (5.1): a fault of the measurement is ``[]`` — the
    verdict's other readers name the why — never a raise."""
    monkeypatch.setattr(HC, "_unit_items_of", _raises(make_fault()))
    assert HC.unit_items(tmp_path, "c1", "S-1", "e" * 40) == []


@pytest.mark.parametrize("label, make_fault", _EDGE_FAULTS, ids=_EDGE_IDS)
def test_edges_of_failure_line(tmp_path, monkeypatch, label, make_fault):
    """failure_line's edge (5.1): a fault of the measurement is the
    not-measurable line naming the fault, never a raise."""
    fault = make_fault()
    monkeypatch.setattr(HC, "_failure_line_of", _raises(fault))
    assert HC.failure_line(tmp_path, "c1", "S-1", "e" * 40) == (
        f"hand commits: not measurable: {fault}")


def test_spec_gaps_marks_a_status_it_cannot_read(tmp_path, monkeypatch):
    """The packet's mark beside the id (T-GAP): a ``decision_status`` that
    cannot read its record is the line's ``; spec-gap: not readable:``
    mark, never a faulted packet (5.1 row 6; WR-hand-commits-1-C2-3)."""
    from vsdd.state import decisions as DC
    from vsdd.state.store import StoreCorrupt

    h = hp.make(tmp_path)
    base = hp._git(h.root, "rev-parse", "HEAD")
    hp.delivery(h, "S-9.01", merged_sha="", base=base)
    first = hp.commit(h, {"hand.txt": "x\n"},
                      "the covered teammate's commit")
    hp.close_wave(h, "w1")  # w1's round covers `first`
    DC.decision_open(h.root, cycle=h.cycle, kind="spec-gap", subject="w1",
                     packet="the unreadable status's gap")

    def _unreadable(*a, **k):
        raise StoreCorrupt("decisions/spec-gap.w1.json: the status is no json")

    monkeypatch.setattr(DC, "decision_status", _unreadable)
    marked = HC._spec_gaps(h.root, h.cycle)
    assert marked == {"w1": "spec-gap: not readable: decisions/"
                            "spec-gap.w1.json: the status is no json"}, marked
    lines = HC.packet(h.root, h.cycle, {"_kind": "wave", "_unit": "w1"})
    assert len(lines) == 1, lines
    assert lines[0].startswith(
        f"- {first[:12]} Bob Field: the covered teammate's commit "
        "(w1; spec-gap: not readable: "), lines
    assert lines[0].endswith(")"), lines


def test_no_broad_except():
    """5.1's ruling in the module's own words: the one broad ``except``
    of the unit is the survey row's ``_notice`` — the library holds none
    (WR-hand-commits-1-6 part 4b; widen-hand-commits-1-r2-C1-2;
    widen-hand-commits-1-r2-C2-2): a broad handler here would swallow the
    unexpected errors that are a red to be read. The check resolves the
    names a handler's type stands for — the module's own assignments,
    such as the tuple ``_EDGES``, walked to their members, and an
    attribute spelling read by its attribute — so a broad member hidden
    in a tuple is caught as the plain ``except Exception`` spelling is."""
    source = Path(HC.__file__).resolve().read_text(encoding="utf-8")
    tree = ast.parse(source)
    tops: dict = {}
    for node in tree.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)):
            tops[node.targets[0].id] = node.value
        elif (isinstance(node, ast.AnnAssign)
              and isinstance(node.target, ast.Name)
              and node.value is not None):
            tops[node.target.id] = node.value

    def broad_members(expr, seen=frozenset()):
        found = set()
        for node in ast.walk(expr):
            if isinstance(node, ast.Name):
                if node.id in ("Exception", "BaseException"):
                    found.add(node.id)
                elif node.id in tops and node.id not in seen:
                    found |= broad_members(tops[node.id], seen | {node.id})
            elif (isinstance(node, ast.Attribute)
                  and node.attr in ("Exception", "BaseException")):
                found.add(node.attr)
        return found

    broad = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.ExceptHandler):
            continue
        if node.type is None:
            broad.append(f"line {node.lineno}: a bare except")
            continue
        caught = broad_members(node.type)
        if caught:
            broad.append(f"line {node.lineno}: except "
                         f"{ast.get_source_segment(source, node.type)}"
                         f" -> {sorted(caught)[0]}")
    assert not broad, (
        "the hand commits library holds a broad except: " + "; ".join(broad))


def test_a_shallow_clone_names_the_remedy(tmp_path):
    """M-SHALLOW, its remedy in the message (3.6): a ``--depth 1`` clone
    cannot be measured from the start."""
    h = hp.make(tmp_path)
    start = hp.close_wave(h, "w1")
    hp.commit(h, {"hand.txt": "x\n"}, "a teammate's commit")
    hp._git(h.root, "push", "-q", "origin", "develop")
    shallow = tmp_path / "shallow copy"
    hp._git(tmp_path, "clone", "-q", "--depth", "1", "--no-local",
            str(h.bare), str(shallow))
    shutil.copytree(h.root / ".factory", shallow / ".factory",
                    dirs_exist_ok=True)
    head = hp._git(shallow, "rev-parse", "HEAD")
    listed = HC.listing(shallow, h.cycle, branch="develop", head=head)
    assert listed.state == "unmeasured"
    assert listed.error.startswith("history_unmeasured:")
    assert "git fetch --unshallow" in listed.error
    assert start[:12] in listed.error
    _ = start


def test_rewritten_names_the_merge_remedy(tmp_path):
    """M-REWRITTEN (3.6): the start no longer an ancestor of the head."""
    h = hp.make(tmp_path)
    head = h.head
    # A start recorded on a line the branch never took: a rebase's fruit.
    side = tmp_path / "side wt"
    hp._git(h.root, "worktree", "add", "-q", str(side), "-b", "side-wt")
    stray = hp.commit(h, {"replacement.txt": "x\n"}, "the replacing work",
                      repo=side)
    hp.close_wave(h, "w1", sha=stray)
    listed = _listing(h)
    assert listed.state == "rewritten", listed.error
    assert listed.error.startswith("history_rewritten:")
    assert f"git merge {stray}" in listed.error
    assert stray[:12] in listed.error and head[:12] in listed.error


def test_many(tmp_path):
    """More than ``LISTED`` commits: 50 listed, the rest counted."""
    h = hp.make(tmp_path)
    base = hp.close_wave(h, "w1")
    hp.delivery(h, "S-9.01", merged_sha="", base=base)  # the admission's base
    ids = [hp.commit(h, {f"m{i:03d}.txt": "x\n"}, f"teammate {i}")
           for i in range(55)]
    listed = _listing(h)
    assert listed.state == "listed"
    assert len(listed.commits) == HC.LISTED == 50
    assert listed.more == 5
    assert [row["commit"] for row in listed.commits] == ids[:50]
    items, why = HC.review_items(h.root, "wave", "w1", h.head)
    assert items[-1] == HC.MORE and why == ""
    assert len(items) == 51


def test_odd(tmp_path):
    """An author and a subject with ``é``, a path with a space, a
    300-character subject: whole, the subject cut at 120 — and a whole
    listing at a project whose own path carries a space and an accent."""
    h = hp.make(tmp_path)
    hp.close_wave(h, "w1")
    subject = "ä finish of the catalogue of the store " + "x" * 300
    hp.commit(h, {"rapports/dossier final.txt": "x\n"}, subject,
              author=("Zoé Lemaître", "zoe@example.test"))
    listed = _listing(h)
    assert listed.state == "listed" and listed.more == 0
    row = listed.commits[0]
    assert row["author"] == "Zoé Lemaître"
    assert len(row["subject"]) == HC.SUBJECT_CHARS
    assert row["subject"].startswith("ä finish of the catalogue")

    # The same at a root with a space and an accent — the paths the
    # listings are judged on (5.1; HP's own sample paths).
    h2 = hp.make(tmp_path / "scans dossier à part")
    hp.close_wave(h2, "w1")
    accent = hp.commit(h2, {"dossiers/fin à.txt": "x\n"},
                       "the accented project's commit")
    listed = _listing(h2)
    assert listed.state == "listed", listed.error
    assert [r["commit"] for r in listed.commits] == [accent]
    one = HC.entry(h2.root, accent)
    assert one["subject"] == "the accented project's commit"


# -------------------------------------------------------- 5.4 (1): the oracle --


@pytest.mark.parametrize("seed", range(40))
def test_differential(seed, tmp_path):
    """40 seeded histories; the listing names exactly the commits that are
    in no record, judged by git itself."""
    history, start, recorded = oracle.seeded_history(seed, tmp_path)
    listed = HC.listing(history.root, oracle.CYCLE, branch="develop",
                        head=history.head)
    assert listed.state == "listed", listed.error
    named = {row["commit"] for row in listed.commits}
    assert named == oracle.expected_hand(history, start, recorded)


# ------------------------------------------------------------------ 3.1's calls --


def test_items(tmp_path, monkeypatch):
    """``review_items`` for each workflow of ``PRESENTED`` — the wave and
    the verify on closures that really hold them — and one outside; a
    malformed entry is ``None`` with its why. ``unit_items`` answers the
    :data:`ITEM` strings of the entries the head holds, with and without
    ``write``, leaving only an unreadable entry out."""
    h = hp.make(tmp_path)
    start = hp.close_wave(h, "w1")
    hand = hp.commit(h, {"hand.txt": "x\n"}, "a teammate's commit")
    hp.delivery(h, "S-1", merged_sha="", base=start, hand_commits=[
        {"commit": hand, "author": "Bob Field <bob@example.test>"}])
    from vsdd.state.cycles import closure_update

    # A verify run locks, and its subject is '': the closure the verdict
    # reads sits at '' (a verify run's own subject), never at a wave's
    # name.
    closure_update(h.root, h.cycle, "verify", "",
                   lambda record: record.update({"cycle": h.cycle}))
    items, why = HC.review_items(h.root, "story", "S-1", h.head)
    assert (items, why) == ([HC.item(hand)], ""), (items, why)
    items, why = HC.review_items(h.root, "wave", "w1", h.head)
    assert (items, why) == ([HC.item(hand)], ""), (items, why)

    # The verify listing is the cycle's, before no wave (3.4): with a
    # second closed wave whose round sits between the commits, it answers
    # unlike a wave-like listing at that wave — the commit after the round
    # is its, the ones the wave's round covers are not.
    between = hp.commit(h, {"between.txt": "x\n"}, "between the waves")
    from tests.unit.survey_build_project import plan_waves

    plan_waves(h.root, {"w1": ["S-9.01"], "w2": ["S-9.01"]}, cycle=h.cycle)
    closure_update(h.root, h.cycle, "wave", "w2",
                   lambda record: record["stages"].update(
                       {"gate-r1": {"state": "done", "sha": between,
                                    "round": 1, "at": ""}}))
    closure_update(h.root, h.cycle, "wave", "w2",
                   lambda record: record.update(
                       {"state": "closed",
                        "closed": "2026-12-02T08:00:00Z"}))
    after = hp.commit(h, {"after.txt": "x\n"}, "after the round")
    items, why = HC.review_items(h.root, "verify", "", h.head)
    assert (items, why) == ([HC.item(after)], ""), (items, why)
    waved, _why = HC.review_items(h.root, "wave", "w2", h.head)
    assert HC.item(hand) in waved and HC.item(between) in waved, waved
    items, why = HC.review_items(h.root, "plan", "", h.head)
    assert (items, why) == ([], "")

    # An entry with no commit id, in a record written past the store
    # (ORCH-639): the tightened closure-record schema refuses the whole
    # record at the read, and the refused answer is the store's — review
    # items (None, why naming the read and the entry's key), unit_items the
    # documented fault answer []. The record is asserted as it stands, never
    # repaired first.
    other = hp.commit(h, {"other.txt": "x\n"}, "a second teammate")
    _past_the_store(h, "S-2", merged_sha=other,
                    hand_commits=[{"author": "x"}, {"commit": other,
                                                    "author": "Bob"}])
    items, why = HC.review_items(h.root, "story", "S-2", h.head)
    assert items is None
    assert "cannot be read" in why and "hand_commits[0].commit" in why, why
    assert HC.unit_items(h.root, h.cycle, "S-2", h.head) == []

    # The library's own entry rule, where the store's schema does not stand
    # in the way (a record an older tool wrote past the store, handed to the
    # library directly): the entry with no commit id fails the verdict, and
    # only it is left out — the readable one stands (3.1, 3.4). The seam is
    # held to this leg alone, so the next record reads its own entries.
    def _entries(root, story):
        return ([{"author": "x"}, {"commit": other, "author": "Bob"}], "")

    with monkeypatch.context() as sealed:
        sealed.setattr(HC, "_hand_entries", _entries)
        items, why = HC.review_items(h.root, "story", "S-2", h.head)
        assert items is None and "has no commit id" in why, (items, why)
        assert HC.unit_items(h.root, h.cycle, "S-2", h.head) == [HC.item(other)]

    # A commit recorded that git cannot place is a fault at the verdict's
    # edge (5.1: ancestry unknown), never a silent drop.
    hp.delivery(h, "S-3", merged_sha=other, hand_commits=[
        {"commit": "f" * 40, "author": "Ghost"}])
    items, why = HC.review_items(h.root, "story", "S-3", h.head)
    assert items is None and why
    assert HC.unit_items(h.root, h.cycle, "S-3", h.head) == []


def test_unit_items_and_patches(tmp_path):
    """``unit_items`` with and without ``write``: the entries the head
    holds, as items, the patches in the story's evidence folder."""
    h = hp.make(tmp_path)
    hp.close_wave(h, "w1")
    one = hp.commit(h, {"one.txt": "x\n"}, "teammate one")
    two = hp.commit(h, {"two.txt": "x\n"}, "teammate two")
    hp.delivery(h, "S-1", merged_sha=two, hand_commits=[
        {"commit": one, "author": "Bob"},
        {"commit": two, "author": "Bob"},
    ])
    held = HC.unit_items(h.root, h.cycle, "S-1", two)
    assert held == [HC.item(one), HC.item(two)]
    # The head holds one alone: the other is left out.
    earlier = HC.unit_items(h.root, h.cycle, "S-1", one)
    assert earlier == [HC.item(one)]
    # With write the patches land beside the story's diff patch.
    written = HC.unit_items(h.root, h.cycle, "S-1", two, write=True)
    assert written == [HC.item(one), HC.item(two)]
    from vsdd.state.gate_evidence import evidence_dir

    folder = evidence_dir(h.root, "S-1")
    names = sorted(p.name for p in folder.glob("hand.*.patch"))
    assert names == sorted(["hand." + one[:12] + ".patch",
                            "hand." + two[:12] + ".patch"])
    # Without write no folder is made.
    h2 = hp.make(tmp_path / "unwritten")
    hp.close_wave(h2, "w1")
    solo = hp.commit(h2, {"solo.txt": "x\n"}, "teammate solo")
    hp.delivery(h2, "S-1", merged_sha=solo, hand_commits=[
        {"commit": solo, "author": "Bob"}])
    HC.unit_items(h2.root, h2.cycle, "S-1", solo)
    assert not evidence_dir(h2.root, "S-1").exists()


def test_failure_line(tmp_path):
    """``failure_line``: none, one, three authors, cut at 400, a closure
    that does not load, and a commit git cannot place. It never raises."""
    h = hp.make(tmp_path)
    hp.close_wave(h, "w1")
    one = hp.commit(h, {"one.txt": "x\n"}, "one", author=("A", "a@x"))
    two = hp.commit(h, {"two.txt": "x\n"}, "two", author=("B", "b@x"))
    three = hp.commit(h, {"three.txt": "x\n"}, "three", author=("C", "c@x"))
    assert HC.failure_line(h.root, h.cycle, "S-1", h.head) == ""

    hp.delivery(h, "S-1", merged_sha=two, hand_commits=[
        {"commit": one, "author": "A <a@x>"}])
    assert HC.failure_line(h.root, h.cycle, "S-1", h.head) == (
        f"hand commits on this branch: {one[:12]} (A <a@x>)")

    hp.delivery(h, "S-1", merged_sha=three, hand_commits=[
        {"commit": one, "author": "A <a@x>"},
        {"commit": two, "author": "B <b@x>"},
        {"commit": three, "author": "C <c@x>"},
    ])
    line = HC.failure_line(h.root, h.cycle, "S-1", h.head)
    assert line.count(",") == 2 and line.startswith("hand commits on this branch:")

    many = [{"commit": hp.commit(h, {f"f{n}.txt": "x\n"}, f"c{n}",
                                  author=(f"N{n}", f"n{n}@very.long.host.example")),
             "author": f"N{n} <n{n}@very.long.host.example>"}
            for n in range(20)]
    hp.delivery(h, "S-1", merged_sha=many[-1]["commit"],
                hand_commits=many)
    long_line = HC.failure_line(h.root, h.cycle, "S-1", h.head)
    assert len(long_line) == 400

    (h.root / ".factory" / "cycles" / h.cycle / "units" / "story.S-1.json"
     ).write_text("{not json", encoding="utf-8")
    broken = HC.failure_line(h.root, h.cycle, "S-1", h.head)
    assert broken.startswith("hand commits: not measurable:")


def test_patch(tmp_path):
    """The patch's bytes (3.1, T5): the commit, author, date and subject
    lines, then the first-parent diff; ``entry`` maps the file classes,
    cuts the subject at 120 and the paths of a class at 20; a commit with
    no parent is diffed by ``diff-tree --root`` (F13: no SHA-1 constant)."""
    h = hp.make(tmp_path)
    hp.close_wave(h, "w1")
    files = {f"tally/blade {n}.py": "x\n" for n in range(25)}
    files["dossier final.txt"] = "y\n"
    long_subject = "a finish " + "of the catalogue " * 20
    sha = hp.commit(h, files, long_subject)
    entry = HC.entry(h.root, sha, evidence="w1")
    assert entry["commit"] == sha
    assert entry["author"] == "Bob Field <bob@example.test>"
    assert len(entry["subject"]) == HC.SUBJECT_CHARS
    assert entry["files"]["other"] and entry["patch"].endswith(
        f"hand.{sha[:12]}.patch")
    assert len(entry["files"]["other"]) == HC._FILES_LISTED == 20
    patch = open(entry["patch"], "rb").read().decode("utf-8")
    parent = hp._git(h.root, "rev-parse", f"{sha}^1")
    assert patch.startswith(f"commit {sha}\nauthor Bob Field <bob@example.test>\n")
    assert "\ndate " in patch and "\nsubject a finish " in patch
    wanted = hp._git(h.root, "diff", "--no-color", "--no-ext-diff",
                     parent, sha)
    assert wanted in patch
    # Without evidence: no patch, no file.
    bare = HC.entry(h.root, sha)
    assert bare["patch"] == ""

    # A commit with no parent: the root diff, by diff-tree --root.
    hp._git(h.root, "checkout", "-q", "--orphan", "sprout")
    root_sha = hp.commit(h, {"first.txt": "root\n"}, "the branch's root")
    root_entry = HC.entry(h.root, root_sha, evidence="w1")
    assert root_entry["files"] and root_entry["patch"].endswith(
        f"hand.{root_sha[:12]}.patch")
    root_patch = open(root_entry["patch"], "rb").read().decode("utf-8")
    assert "first.txt" in root_patch and "+root" in root_patch
    hp._git(h.root, "checkout", "-q", "develop")
    hp._git(h.root, "branch", "-D", "sprout")


def test_patch_of_a_diff_that_is_not_utf8(tmp_path):
    """A hand commit whose diff adds a file that is not UTF-8
    (co-final-product-47-C1-1): through ``listing`` with ``evidence``,
    ``entry`` and ``unit_items(write=True)`` the answer is the one a
    UTF-8 commit gets — listed, the patch written, git's bytes undecoded
    in it. For a commit whose diff is UTF-8 the patch file is byte for
    byte the strict encode's: the head lines, the diff, the final
    newline. A UTF-8 diff that carries carriage returns is the text
    reader's answer again — every \\r\\n and lone \\r a \\n, no CR byte
    left in the file (co-final-product-232-C1-1). The ``listing`` writes
    S-9.02's folder and ``unit_items(write=True)`` writes S-9.01's, so
    each of the two writes is exercised on a folder no earlier call
    wrote."""
    from vsdd.state.gitrun import git as git_text
    from vsdd.state.gitrun import git_bytes

    for world, data in (("utf8", "héllo\n".encode("utf-8")),
                        ("crlf", b"one\r\ntwo\r\nlone\rcr\n"),
                        ("latin1", b"caf\xe9 cr\xe8me\n")):
        h = hp.make(tmp_path / world)
        hp.close_wave(h, "w1")
        path = h.root / "notes" / "hand.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        hp._git(h.root, "add", "-A")
        hp._git(h.root, "-c", "user.name=Bob Field",
                "-c", "user.email=bob@example.test",
                "commit", "-qm", f"a teammate's commit ({world})")
        sha = hp._git(h.root, "rev-parse", "HEAD")
        parent = hp._git(h.root, "rev-parse", f"{sha}^1")

        # listing with evidence: listed, and the patch file holds the
        # commit's diff exactly as git gave it to the writer. S-9.02, so
        # S-9.01's folder below is written by unit_items alone.
        listed = _listing(h, evidence="S-9.02")
        assert listed.state == "listed", (world, listed.error)
        assert [row["commit"] for row in listed.commits] == [sha]
        target = (Path(h.root) / ".factory" / "local" / "evidence"
                  / "S-9.02" / f"hand.{sha[:12]}.patch")
        raw = target.read_bytes()
        head_lines = git_text(
            h.root, "show", "-s",
            "--format=commit %H%nauthor %an <%ae>%ndate %aI%nsubject %s",
            sha)
        diff_raw = git_bytes(h.root, "diff", "--no-color", "--no-ext-diff",
                             parent, sha)
        diff_text = git_text(h.root, "diff", "--no-color", "--no-ext-diff",
                             parent, sha)
        if world != "latin1":
            # Today's writer, byte for byte (the strict encode's file):
            # the text reader's rule again, every \r\n and lone \r a \n.
            assert raw == (head_lines + "\n" + diff_text + "\n").encode(
                "utf-8"), world
            assert b"\r" not in raw, world
        else:
            # git's bytes, undecoded: one final newline off, the file's
            # trailing newline back.
            body = diff_raw[:-1] if diff_raw.endswith(b"\n") else diff_raw
            assert raw == (head_lines.encode("utf-8", "surrogateescape")
                           + b"\n" + body + b"\n"), world
            assert b"caf\xe9 cr\xe8me" in raw, world

        # entry with evidence: the same patch, under the entry's subject.
        one = HC.entry(h.root, sha, evidence="w1")
        assert one["patch"].endswith(f"hand.{sha[:12]}.patch"), world
        assert Path(one["patch"]).read_bytes() == raw, world

        # unit_items(write=True): the item stands and the story's evidence
        # folder holds the patch. No earlier call wrote S-9.01's folder
        # (the listing wrote S-9.02's, the entry w1's), so this leg is the
        # write's own holder: with _write_patch out of _unit_items_of the
        # patch never appears and the leg fails (co-final-product-232-C1-1).
        hp.delivery(h, "S-9.01", merged_sha="",
                    hand_commits=[{"commit": sha, "author": "Bob"}])
        story_patch = (Path(h.root) / ".factory" / "local" / "evidence"
                       / "S-9.01" / f"hand.{sha[:12]}.patch")
        assert not story_patch.exists(), world
        held = HC.unit_items(h.root, h.cycle, "S-9.01", sha, write=True)
        assert held == [HC.item(sha)], (world, held)
        assert story_patch.read_bytes() == raw, world


def test_patch_head_lines_in_the_log_output_encoding(tmp_path):
    """The repository tells git to answer its log in an encoding that is
    not UTF-8 — ``i18n.logOutputEncoding=ISO-8859-1`` — and the hand
    commit's author is not ASCII (co-final-product-232-C1-1): the head
    lines reach the writer through the text reader's surrogate escape, so
    the listing with evidence answers ``listed`` and the patch holds the
    author's bytes as git gave them."""
    h = hp.make(tmp_path)
    hp.close_wave(h, "w1")
    hp._git(h.root, "config", "i18n.logOutputEncoding", "ISO-8859-1")
    path = h.root / "notes" / "log.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("plain\n", encoding="utf-8")
    hp._git(h.root, "add", "-A")
    hp._git(h.root, "-c", "user.name=José Field",
            "-c", "user.email=jose@example.test",
            "commit", "-qm", "a teammate's commit (iso-8859-1)")
    sha = hp._git(h.root, "rev-parse", "HEAD")

    listed = _listing(h, evidence="S-9.03")
    assert listed.state == "listed", (listed.state, listed.error)
    assert [row["commit"] for row in listed.commits] == [sha]
    target = (Path(h.root) / ".factory" / "local" / "evidence"
              / "S-9.03" / f"hand.{sha[:12]}.patch")
    raw = target.read_bytes()
    assert b"author Jos\xe9 Field <jose@example.test>" in raw, raw
