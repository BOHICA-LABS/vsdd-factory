"""The round co-final-product-125: the claims glob compiler and a path
whose name holds a line feed (ORCH-966), the story scope's standing
packet under the write guard (ORCH-924), and the spent take budget's
remedy (ORCH-824).

ORCH-966's bound, measured 2026-12-06 on this tree against its base
422fda17 through the two compilers (the base's words walked here, the
tree's own ``claims._compile`` beside them) over 23 compiled globs and
1,692 paths — every state-relative path of a built fixture tree and a
grid of shapes, line feeds among them: 38,916 comparisons, 0 moving cell
on a path without a line feed, 318 moving cells on paths with one, every
one in the two ``**`` globs (``demo/<cycle>/<id>/**``, ``specs/**``)
going from not covered to covered, none the other way. A path that ends
in a line feed is covered here where the base's readers (``fullmatch``
against ``$``) answered not covered; covered is the safe direction of a
claim's wall — the sync withholds the file under the other clone's claim
instead of publishing it.
"""

from __future__ import annotations

import re

import pytest

from tests.unit._team_claims import CYCLE, _commit_state, catch_up, stories, take
from tests.unit.test_team_claims_hold import _pair
from vsdd.state import claims
from vsdd.state.sync import sync as run_sync


@pytest.fixture(autouse=True)
def _fresh_budget(monkeypatch):
    """The take's budget is one deadline a process, started by the first
    take and never renewed (ORCH-159): every test of this file starts
    with the deadline unstarted, so a take an earlier test file of the
    same process made cannot spend this file's takes (finding
    co-final-product-125-C1-1), the way ``test_team_claims_hold``'s own
    ``_fresh_budget`` does for its file."""
    monkeypatch.setattr(claims, "_budget_until", 0.0)


# ----------------------------------------------------------- ORCH-966 -----
# The compiler: the `**` run matches every character and the pattern ends
# in \Z (state/claims.py::_compile, no other function).

def _compile_as_on_the_base(glob: str) -> "re.Pattern[str]":
    """The base's spelling of the one compiler (422fda17): the ``**`` run
    is ``.*`` and the pattern ends in ``$`` — the same walk, the older
    words, so the bound reads the base here."""
    out: list[str] = []
    index = 0
    while index < len(glob):
        if glob.startswith("**", index):
            out.append(".*")
            index += 2
            continue
        char = glob[index]
        if char == "*":
            out.append("[^./]*" if glob.startswith("*.<id>", index)
                       else "[^/]*")
        elif glob.startswith("<sid>", index):
            out.append("(?P<id>S-[0-9]+\\.[0-9]{2})")
            index += len("<sid>")
            continue
        elif glob.startswith("<n>", index):
            out.append("(?P<n>[0-9]+)")
            index += len("<n>")
            continue
        elif char == "<":
            end = glob.find(">", index)
            out.append(f"(?P<{glob[index + 1:end]}>[^/]+)")
            index = end + 1
            continue
        else:
            out.append(re.escape(char))
        index += 1
    return re.compile("".join(out) + r"$")


def _glob_pairs():
    """Every glob of every scope beside its base spelling, the tree's
    own ``_compile`` answering for the tree."""
    out: list[tuple[str, "re.Pattern[str]", "re.Pattern[str]"]] = []
    for scope in claims.SCOPES:
        for field in ("covers_paths", "not_paths", "covers_new", "not_new"):
            for glob in getattr(scope, field):
                out.append((glob, claims._compile(glob),
                            _compile_as_on_the_base(glob)))
    return out


def _shape_paths() -> list[str]:
    """A grid of path shapes over the scopes' real prefixes."""
    out = []
    for pre in ("demo/1.0/S-9.01/", "specs/", "specs/dir/",
                "cycles/1.0/decisions/", "cycles/1.0/units/",
                "cycles/1.0/red/", "holdout/evaluations/1.0/",
                "cycles/_standing/decisions/", "holdout/", ""):
        for seg in ("a", "x y", "x'y", 'x"y', "x\tz", "uni-u", "A.B", "sub"):
            for tail in ("", ".md", ".json"):
                out.append(f"{pre}{seg}{tail}")
                out.append(f"{pre}{seg}/leaf{tail}")
    return sorted(set(out))


def test_a_path_without_a_line_feed_is_covered_as_on_the_base(tmp_path):
    """The bound, held in the tree: over every compiled glob of every
    scope (covers and negations, ``paths`` and ``new`` alike) and every
    path of the shape grid and of a built fixture tree's state, a path
    WITHOUT a line feed is covered exactly as the base's compiler answers
    (between the trees, measured: 0 of the 38,916 comparisons differ)."""
    from tests.unit.story_ready import make_project

    paths = _shape_paths()
    root = make_project(tmp_path / "fixture-tree")
    walked = sorted(str(p.relative_to(root / ".factory"))
                    for p in (root / ".factory").rglob("*") if p.is_file())
    assert walked, "the walk of the fixture tree is not empty"
    paths += walked
    pairs = _glob_pairs()
    assert pairs, "the scopes table reads out whole"
    for _glob, tree_pattern, base_pattern in pairs:
        for p in paths:
            if "\n" in p:
                continue
            assert (tree_pattern.fullmatch(p) is not None) \
                == (base_pattern.fullmatch(p) is not None), \
                (tree_pattern.pattern, p)


def test_a_path_with_a_line_feed_is_covered_as_its_plain_twin():
    """The ``**`` families carry a line feed: for the two globs that
    spell the run — the story's ``demo/<cycle>/<id>/**`` and the spec
    claim's ``specs/**``, picked by their text out of every compiled glob
    of every scope — a path whose line feed falls in the stretch the glob
    spells with the run is covered exactly when its plain twin (the line
    feed taken out) is, and a path that ends in a line feed is covered
    too — where the base's readers answered not covered, and covered is
    the safe direction (the sync withholds the file under the other
    clone's claim instead of publishing it)."""
    familles = {
        "demo/<cycle>/<id>/**": [
            f"demo/1.0/S-9.01/{body}" for body in (
                "page.md", "x y.md", "nested/leaf.md", "A.B.json", "s.md")],
        "specs/**": [f"specs/{body}" for body in (
            "a.md", "x y.md", "dir/leaf.md", "bc-1.json", "s.md")],
    }
    compiled = {glob: tree for glob, tree, _base in _glob_pairs()}
    for glob, plains in familles.items():
        assert glob in compiled, (glob, sorted(compiled))
        tree_pattern = compiled[glob]
        for p in plains:
            stem, _, last = p.rpartition("/")
            broken = [f"{stem}/{last[:i]}\n{last[i:]}"
                      for i in range(1, len(last))] + [f"{p}\n"]
            for lf in broken:
                twin = lf.replace("\n", "")
                assert (tree_pattern.fullmatch(lf) is not None) \
                    == (tree_pattern.fullmatch(twin) is not None), \
                    (tree_pattern.pattern, lf)
                assert tree_pattern.fullmatch(lf) is not None, \
                    (tree_pattern.pattern, lf)


# real sync, real pair: the line-feed files are set aside like their twins

def _ready(tmp_path):
    """The pair, one story, both clones synced."""
    ns = _pair(tmp_path)
    made = stories(ns, 1)
    first = run_sync(ns.origin, "sync")
    assert first["ok"] is True, first["error"]
    caught = catch_up(ns.clone)
    assert caught["ok"] is True, caught["error"]
    return ns, made


def _remote_show(ns, path: str):
    from tests.unit._fresh_repo import F
    import subprocess as sp

    return sp.run(["git", "-C", str(ns.bare), "show", f"{F}:{path}"],
                  capture_output=True, text=True)


def test_line_feed_files_of_a_held_story_are_set_aside_like_their_twins(
        tmp_path):
    """Through the real sync on a real pair: the story's claim and the
    spec claim belong to another clone, and this clone has added files
    under the story's demo folder and under specs/ — the ones whose names
    hold a line feed are set aside ``claim_held_elsewhere`` beside their
    plain twins, and the remote holds none of them (ORCH-966, the sync's
    reading)."""
    ns, made = _ready(tmp_path)
    story = made[0]
    b_clone = claims.clone_id(ns.clone)
    taken = take(ns.clone, [(f"story.{story}", CYCLE)], run="r-B",
                 workflow="story", subject=story)
    assert taken["ok"] is True, taken["error"]
    taken_spec = claims.take(ns.clone, [("spec", claims.STANDING)],
                             run="r-B2", workflow="spec")
    assert taken_spec["ok"] is True, taken_spec["error"]

    demo = ns.origin / ".factory" / "demo" / CYCLE / story
    demo.mkdir(parents=True, exist_ok=True)
    specs = ns.origin / ".factory" / "specs"
    specs.mkdir(parents=True, exist_ok=True)
    (demo / "x\ny.md").write_text("the line feed's page\n", encoding="utf-8")
    (demo / "plain.md").write_text("the twin's page\n", encoding="utf-8")
    (specs / "x\ny.md").write_text("the line feed's spec\n", encoding="utf-8")
    (specs / "plain.md").write_text("the twin's spec\n", encoding="utf-8")
    lf_demo = f"demo/{CYCLE}/{story}/x\ny.md"
    twin_demo = f"demo/{CYCLE}/{story}/plain.md"
    lf_specs = "specs/x\ny.md"
    twin_specs = "specs/plain.md"
    # the pages enter the state tree committed, as the sync-holder round's
    # own tests write a demo page: the artifact gate is another wall
    _commit_state(ns.origin, "demo and specs pages, a line feed among them")

    answer = run_sync(ns.origin, "sync")
    # the sync's set-asides are the reading under test: each page this
    # clone added under the other clone's claim is withheld as its twin is
    asides = {entry.get("path"): entry for entry in answer.get("aside", [])}
    for path in (lf_demo, twin_demo, lf_specs, twin_specs):
        entry = asides.get(path)
        assert entry is not None, (path, answer.get("aside"))
        assert entry["reason"] == "claim_held_elsewhere", (path, entry)
        assert entry["theirs_by"] == b_clone, (path, entry)
    for path in (lf_demo, lf_specs, twin_demo, twin_specs):
        shown = _remote_show(ns, path)
        assert shown.returncode != 0, (path, shown.stdout)


def test_the_write_paths_reading_carries_a_line_feed(tmp_path):
    """The write path's own reading of a cover shares the compiler: a
    standing path under another clone's story claim is refused whether
    its name holds a line feed or not (ORCH-966, the guard's reading)."""
    from pathlib import Path

    from vsdd.state.store import StoreRefused

    ns, made = _ready(tmp_path)
    story = made[0]
    taken = take(ns.clone, [(f"story.{story}", CYCLE)], run="r-B",
                 workflow="story", subject=story)
    assert taken["ok"] is True, taken["error"]
    assert run_sync(ns.origin, "sync")["ok"] is True

    for name in ("x\ny.md", "plain.md"):
        target = Path(ns.origin) / ".factory" / "demo" / CYCLE / story / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("a write\n", encoding="utf-8")
        with pytest.raises(StoreRefused) as refused:
            claims.guard(target)
        assert refused.value.code == "claim_not_held", (name, refused.value)


# ----------------------------------------------------------- ORCH-824 -----
# the spent take budget's refusal names the next step, through the
# launcher (the dispatcher in process, as a person's command runs)

def test_the_spent_take_budgets_refusal_names_the_next_step(tmp_path,
                                                            monkeypatch):
    """A take made to spend its budget — the deadline set by the test, no
    sleep of thirty seconds — answers ``busy`` with the budget's error and
    a remedy that names the next step in one sentence; the take can be run
    again, and the run-again command answers with a real state (measured
    2026-12-06: a push is accepted only whole, so nothing was claimed or
    pushed half, and the retried take's own first sync brings any pushed
    claim in)."""
    import json as _json
    import time

    from tests.unit._fresh_repo import cli

    ns = _pair(tmp_path)
    # the claim stands for another clone, so the launcher's command runs
    # the take itself (this clone's own claim ends at the takeover's own
    # answer, before the budget is read)
    record = {
        "schema": 1, "scope": "spec", "cycle": claims.STANDING,
        "workflow": "spec", "subject": "",
        "holder": {"name": "B", "email": "b@x.invalid",
                   "clone": "ffffffffffffffff"},
        "run": "r-2", "at": "2026-11-26T14:02:11Z", "plugin": "1.0.0",
    }
    claim_file = claims.claim_path(ns.origin, claims.STANDING, "spec")
    claim_file.parent.mkdir(parents=True, exist_ok=True)
    claim_file.write_text(_json.dumps(record), encoding="utf-8")
    # the deadline spent: the launcher's command answers busy, the error
    # stays the budget's own, and the remedy names the next step (both
    # deadline values are set through monkeypatch: the process-wide
    # deadline must not outlive the test — finding
    # co-final-product-125-C1-1)
    monkeypatch.setattr(claims, "_budget_until", time.monotonic() - 5.0)
    code, data, err = cli(ns.origin, "claim", "take", "spec", "--json", "--")
    assert code == 1, (data, err)
    assert data["state"] == "busy", data
    assert data["error"] == "the take budget of 30 s is spent", data
    assert data["remedy"] == claims.SPENT_BUDGET_REMEDY, data
    assert "run the command again" in data["remedy"], data
    # measured: the take can be run again — with the deadline fresh, the
    # run-again command answers with a real state, not the budget's
    monkeypatch.setattr(claims, "_budget_until", 0.0)
    code, data, err = cli(ns.origin, "claim", "take", "spec", "--json", "--")
    assert data["state"] != "busy", (data, err)


def test_the_takes_second_check_names_the_remedy_before_its_first_sync(
        tmp_path, monkeypatch):
    """ORCH-824's second busy answer (state/claims.py::take, the
    ``remaining`` check before the take's first sync): the deadline spent
    by the test after the loop's own check — the budget read as a
    sequence, no sleep of thirty seconds — answers ``busy`` with the
    budget's error and the remedy, and no commit: nothing was built or
    pushed yet."""

    ns = _pair(tmp_path)
    reads = iter([10.0, 10.0])
    monkeypatch.setattr(claims, "_budget", lambda: next(reads, 0.0))
    answer = claims.take(ns.origin, [("spec", claims.STANDING)],
                         run="r-B", workflow="spec")
    assert answer["state"] == "busy", answer
    assert answer["error"] == "the take budget of 30 s is spent", answer
    assert answer["remedy"] == claims.SPENT_BUDGET_REMEDY, answer
    assert answer["commit"] == "", answer


def test_the_take_answers_busy_with_the_remedy_once_the_push_returns(
        tmp_path, monkeypatch):
    """ORCH-824's busy answer after the claim's own push (the one that
    carries the commit, through the takeover the launched command runs):
    the real push runs, the deadline is spent the moment it returns, and
    the take answers ``busy`` with the commit named, the budget's error
    and the remedy — the pushed claim arrives whole with the next sync
    (measured 2026-12-06: a push is accepted only whole)."""
    import json as _json
    import time

    from vsdd.state import sync_push

    ns = _pair(tmp_path)
    record = {
        "schema": 1, "scope": "spec", "cycle": claims.STANDING,
        "workflow": "spec", "subject": "",
        "holder": {"name": "B", "email": "b@x.invalid",
                   "clone": "ffffffffffffffff"},
        "run": "r-2", "at": "2026-11-26T14:02:11Z", "plugin": "1.0.0",
    }
    claim_file = claims.claim_path(ns.origin, claims.STANDING, "spec")
    claim_file.parent.mkdir(parents=True, exist_ok=True)
    claim_file.write_text(_json.dumps(record), encoding="utf-8")
    real_push = sync_push.push_commit

    def spend_after_push(*args, **keyword):
        pushed = real_push(*args, **keyword)
        monkeypatch.setattr(claims, "_budget_until", time.monotonic() - 5.0)
        return pushed

    monkeypatch.setattr(sync_push, "push_commit", spend_after_push)
    answer = claims.takeover(ns.origin, "spec", claims.STANDING)
    assert answer["state"] == "busy", answer
    assert answer["commit"], answer
    assert answer["error"] == "the take budget of 30 s is spent", answer
    assert answer["remedy"] == claims.SPENT_BUDGET_REMEDY, answer


def test_an_opening_started_with_the_deadline_spent_refuses_with_the_remedy(
        tmp_path, monkeypatch):
    """ORCH-824's refusal at an opening's start (state/claims.py::
    _opening, the first check under the sync lock): team use on, the
    deadline spent by the test, ``cycles.cycle_open`` refuses the opening
    ``claim_held`` with the budget's error and the remedy, and no claim
    is written."""
    import time

    from vsdd.state.cycles import cycle_open
    from vsdd.state.store import StoreRefused

    ns = _pair(tmp_path)
    monkeypatch.setattr(claims, "_budget_until", time.monotonic() - 5.0)
    with pytest.raises(StoreRefused) as refused:
        cycle_open(ns.origin, kind="cycle", title="the spent budget's cycle",
                   request="brief")
    assert refused.value.code == "claim_held", str(refused.value)
    assert str(refused.value) == ("the take budget of 30 s is spent: "
                                  + claims.SPENT_BUDGET_REMEDY), \
        str(refused.value)
    assert claims.read(ns.origin, claims.STANDING, "open") is None


def test_the_openings_take_in_refusal_names_the_remedy(tmp_path, monkeypatch):
    """ORCH-824's refusal at the opening's take-in (the ``remaining``
    check after the claim's own push): the opening runs its real sync and
    push — the pair is quiet, the push is accepted — and the deadline the
    test spends as a budget sequence answers ``claim_held`` with the
    budget's error and the remedy."""
    from vsdd.state.cycles import cycle_open
    from vsdd.state.store import StoreRefused

    ns = _pair(tmp_path)
    assert run_sync(ns.origin, "sync")["ok"] is True
    reads = iter([10.0, 10.0, 10.0])
    monkeypatch.setattr(claims, "_budget", lambda: next(reads, 0.0))
    with pytest.raises(StoreRefused) as refused:
        cycle_open(ns.origin, kind="cycle", title="the spent budget's cycle",
                   request="brief")
    assert refused.value.code == "claim_held", str(refused.value)
    assert str(refused.value) == ("the take budget of 30 s is spent: "
                                  + claims.SPENT_BUDGET_REMEDY), \
        str(refused.value)
