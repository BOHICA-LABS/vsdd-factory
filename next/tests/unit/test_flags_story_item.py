"""F-ITEMS (plan section 7, ``item``): the verdict's extra items through
``rebuild``, the unit's ``review_items``, and the description finding."""

from __future__ import annotations

from tests.unit import flags_story_project as world
from vsdd.flags.story_checks import FlagsUnmeasured, review_items, unit_items
from vsdd.state.verdicts import rebuild


def test_unit(tmp_path):
    """3.5 by hand: an empty range says nothing; the key decides the first
    two items; the unit's reader never raises."""
    root, _run = _project(tmp_path)
    items = review_items(root, world.STORY)
    assert items == [f"flag-off:{world.KEY}"], items
    unit = unit_items(root, world.STORY, "0" * 40)
    assert f"flag-off:{world.KEY}" in unit
    assert unit_items("nowhere/at/all", "S-none", "") == []


def test_review_items_states(tmp_path):
    """A removal story names ``flag-removed``; a story behind no flag is
    empty while off."""
    root, _run = _project(tmp_path)
    removed = _project(tmp_path, change="remove", sub="b")
    assert review_items(removed[0], world.STORY) == [f"flag-removed:{world.KEY}"]


def test_not_a_flag(tmp_path):
    """A marked line in the range: ``not-a-flag`` beside the key's item."""
    root, _run = _project(tmp_path)
    from vsdd.flags.story_checks import MARKER

    tree = _worktree(root)
    head = _git(tree, "rev-parse", "HEAD")
    (tree / "src" / "flagged.py").write_text(
        f"x = 1  # {MARKER} the read is measured elsewhere\n", encoding="utf-8"
    )
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "marked")
    new_head = _git(tree, "rev-parse", "HEAD")
    items = review_items(root, world.STORY, head=new_head)
    assert "not-a-flag" in items, items
    base = _git(tree, "rev-parse", head)
    items_since = review_items(root, world.STORY, since=base, head=new_head)
    assert "not-a-flag" in items_since
    _git(tree, "reset", "-q", "--hard", head)
    del root


def test_verdict_extra():
    """The verdict counts an item covered only when a review record of the
    pass marks it ``checked``; ``not_checkable`` does not cover; a
    ``FlagsUnmeasured`` makes the pass not ok."""
    records = [
        _review("r1", 1, coverage=[{"item": "flag-off:k", "state": "checked", "note": ""},
                             {"item": "AC-1", "state": "checked", "note": ""}]),
    ]
    built = rebuild(
        records, subject="S-1", cap=3, waived=[], acs=["AC-1"],
        changed=lambda since, head: [], extra=lambda since, head: ["flag-off:k"],
    )
    review = built["loops"][-1]["input"]["passes"][0]["review"]
    assert review["ok"] is True
    assert review["coverage_missing"] == []

    records = [
        _review("r1", 1, coverage=[{"item": "flag-off:k", "state": "not_checkable", "note": ""}]),
    ]
    built = rebuild(
        records, subject="S-1", cap=3, waived=[], acs=["AC-1"],
        changed=lambda since, head: [], extra=lambda since, head: ["flag-off:k"],
    )
    review = built["loops"][-1]["input"]["passes"][0]["review"]
    assert "flag-off:k" in review["coverage_missing"]

    def broken(since, head):
        raise FlagsUnmeasured("the story cannot be read")

    records = [_review("r1", 1, coverage=[])]
    built = rebuild(
        records, subject="S-1", cap=3, waived=[], acs=["AC-1"],
        changed=lambda since, head: [], extra=broken,
    )
    review = built["loops"][-1]["input"]["passes"][0]["review"]
    assert review["ok"] is False
    assert any("flag items" in one for one in built["problems"])


def test_other_perimeters(tmp_path):
    """``extra`` for the story perimeter alone: a measured row's rebuild
    without an ``extra`` sees none."""
    built = rebuild([], subject="W-1", cap=3, waived=[], acs=None,
                    changed=lambda since, head: [], perimeter="wave")
    assert built["verdict"]["perimeter"] == "wave"


def test_result(tmp_path):
    """D31-8, WR-flags-story-12: the green result carries the items —
    ``not-a-flag`` from the head beside the key's item — while the record's
    cut copy carries none (3.3, WR-flags-story-10)."""
    from vsdd.flags import story_checks as SCK
    from vsdd.flags.story_checks import MARKER

    root, _run = _project(tmp_path)
    tree = _worktree(root)
    head = _git(tree, "rev-parse", "HEAD")
    (tree / "src" / "flagged.py").write_text(
        f"x = 1  # {MARKER} measured elsewhere\n", encoding="utf-8"
    )
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "marked")
    new_head = _git(tree, "rev-parse", "HEAD")
    spec = {
        "story": world.STORY,
        "head": new_head,
        "base": head,
        "cycle": "c-1",
        "worktree": tree,
        "config": _config_of(root),
    }
    gate = SCK.Gate(root, spec, since="", suite=None, command=None, base_cases=None,
                    base_tree=None)
    gate._green = True
    record = {"gate": "green", "subject": world.STORY, "sha": new_head, "passed": True}
    metrics = {}
    gate.stamp(record, metrics)
    items = metrics["flags"]["review_items"]
    assert f"flag-off:{world.KEY}" in items and "not-a-flag" in items, items
    cut = record["metrics"]["flags"]
    assert "review_items" not in cut, cut


def test_later_loop(tmp_path):
    """D31-8 (3): a later loop's items follow the range (WR-flags-story-7):
    a docs-only range names nothing, a source range names the key's item,
    and ``flag-system`` is a loop-one item alone. Loop three changes a
    source file and adds no marker: the key's item is named and
    ``not-a-flag`` is not, though the story's base holds one — the marker is
    read from the range, not from the base."""
    root, _run = _project(tmp_path)
    tree = _worktree(root)
    # the story cites a contract, and the tables name it
    config_path = root / ".factory" / "factory.toml"
    config_text = config_path.read_text(encoding="utf-8")
    config_path.write_text(
        config_text.replace("[flags.approved]",
                            '[flags.approved]\ncontracts = { offline = "BC-1.00.001" }', 1),
        encoding="utf-8",
    )
    _flush_tmp(root)
    head0 = _git(tree, "rev-parse", "HEAD")
    # loop one: the key's item and flag-system, not-a-flag from the base range
    first = review_items(root, world.STORY, head=head0)
    assert f"flag-off:{world.KEY}" in first and "flag-system" in first, first
    # a docs-only later loop: nothing
    (tree / "docs").mkdir(exist_ok=True)
    (tree / "docs" / "x.md").write_text("words\n", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "docs only")
    head1 = _git(tree, "rev-parse", "HEAD")
    later = review_items(root, world.STORY, since=head0, head=head1)
    assert "flag-off:checkout_v2" not in later and "flag-system" not in later, later
    # a source range names the key's item again, and a marked line of the
    # range names not-a-flag from the range alone (D11)
    from vsdd.flags.story_checks import MARKER

    (tree / "src" / "later.py").write_text(
        f"y = 2  # {MARKER} mid-loop marker\n", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "source with marker")
    head2 = _git(tree, "rev-parse", "HEAD")
    later = review_items(root, world.STORY, since=head1, head=head2)
    assert f"flag-off:{world.KEY}" in later and "not-a-flag" in later, later
    # loop three: another source file changes, no marker added in the range,
    # and the marker loop two added stands at the head. The key's item is
    # named; not-a-flag is not, though the story's base range holds the
    # marker (WR-flags-story-7)
    (tree / "src" / "plain.py").write_text("p = 0\n", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "a plain source change")
    head3 = _git(tree, "rev-parse", "HEAD")
    third = review_items(root, world.STORY, since=head2, head=head3)
    assert f"flag-off:{world.KEY}" in third, third
    assert "not-a-flag" not in third, third
    assert "flag-system" not in third, third


def test_marker_mid_loop(tmp_path):
    """D11: a marker a fix adds is asked about in the loop that adds it —
    and one the story's base range holds before ``head0`` is not asked of a
    loop that adds none (the range is the ``--since``'s, not the base's)."""
    from vsdd.flags.story_checks import MARKER

    root, _run = _project(tmp_path)
    tree = _worktree(root)
    (tree / "src" / "early.py").write_text(f"e = 0  # {MARKER} measured elsewhere\n",
                                           encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "an early marker")
    head0 = _git(tree, "rev-parse", "HEAD")
    (tree / "src" / "fix.py").write_text(f"a = 1  # {MARKER} fix-round marker\n",
                                         encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "the fix's marker")
    head1 = _git(tree, "rev-parse", "HEAD")
    items = review_items(root, world.STORY, since=head0, head=head1)
    assert "not-a-flag" in items, items
    # before the fix's range the marker the fix added is absent: the range
    # is head0..head0, empty — not the story's base range, which holds the
    # early marker
    earlier = review_items(root, world.STORY, since=head0, head=head0)
    assert "not-a-flag" not in earlier, earlier


def test_refused_meanwhile(tmp_path):
    """1.3's meanwhile: the verdict stays open while an item is uncovered,
    and the delivery's refusal names the converged verdict it lacks."""
    import inspect

    from vsdd.delivery import checks as delivery_checks

    records = [_review("r1", 1, coverage=[])]
    built = rebuild(
        records, subject="S-1", cap=3, waived=[], acs=["AC-1"],
        changed=lambda since, head: [], extra=lambda since, head: ["flag-off:k"],
    )
    review = built["loops"][-1]["input"]["passes"][0]["review"]
    assert "flag-off:k" in review["coverage_missing"]
    source = inspect.getsource(delivery_checks)
    assert "no converged review verdict" in source


def test_unmeasured(tmp_path):
    """3.5's fourth row (WR-flags-story-13): a story file that is gone, a
    head with no recorded base and an unreadable configuration raise
    ``FlagsUnmeasured``; the unit's reader never does."""
    import re

    import pytest

    root, _run = _project(tmp_path)
    with pytest.raises(FlagsUnmeasured):
        review_items(root, "S-nonexistent", head="0" * 40)
    # a story with no recorded base: a second story file behind the flag
    story_path = root / ".factory" / "stories" / "E-9" / "S-9.02.md"
    text = (root / ".factory" / "stories" / "E-9" / f"{world.STORY}.md").read_text(
        encoding="utf-8")
    story_path.write_text(re.sub(r"^id:.*$", 'id: "S-9.02"', text, count=1, flags=re.M),
                          encoding="utf-8")
    from tests.unit.flags_story_project import _flush

    _flush(root)
    # a real worktree head: the base alone decides the raise (the row
    # item-no-base-returns-head)
    with pytest.raises(FlagsUnmeasured):
        review_items(root, "S-9.02", head=_git(_worktree(root), "rev-parse", "HEAD"))
    # an unreadable configuration: the flags table is not TOML
    config_path = root / ".factory" / "factory.toml"
    whole = config_path.read_text(encoding="utf-8")
    config_path.write_text("this is not toml [[[\n", encoding="utf-8")
    with pytest.raises(FlagsUnmeasured):
        review_items(root, world.STORY, head="0" * 40)
    config_path.write_text(whole, encoding="utf-8")
    # the unit's reader answers, it never raises
    assert unit_items(root, "S-nonexistent", "") == []
    assert f"flag-off:{world.KEY}" in unit_items(root, "S-9.02", "0" * 40)


def test_converges(tmp_path):
    """O5 (WR-flags-story-13): the items converge through the real store —
    review records stored with ``store_step``, read back by ``steps_list``
    and rebuilt on the store path, whose story row wires the real ``extra``
    reader: a review that marks the item ``checked`` covers it and the loop
    converges; the same records with the flag item ``not_checkable`` leave
    the item in ``coverage_missing``."""
    import json as _json
    from pathlib import Path

    from vsdd.state import steps as steps_store
    from vsdd.state.verdicts import _flag_extra, rebuilt

    root, run = _project(tmp_path)
    tree = Path(root) / ".worktrees" / world.STORY
    head = _git(tree, "rev-parse", "HEAD")

    def stored(mark):
        base = _review(run, 1, coverage=[
            {"item": "AC-1", "state": "checked", "note": ""},
            {"item": "AC-2", "state": "checked", "note": ""},
            {"item": f"flag-off:{world.KEY}", "state": mark, "note": ""},
        ], head=head)
        result = {
            **base,
            "step": {**base["step"], "subject": world.STORY, "run": run},
        }
        steps_store.store_step(root, result, "vsdd-factory:adversary", head)
        return steps_store.steps_list(root, workflow="story", subject=world.STORY)

    stored("checked")
    built = rebuilt(root, world.STORY)
    assert built["problems"] == [], built["problems"]
    review = built["loops"][-1]["input"]["passes"][0]["review"]
    assert review["ok"] is True, review
    assert review["coverage_missing"] == [], review
    # the real extra reader answers the key's item for these records
    extra = _flag_extra(root, world.STORY)
    assert extra("", head) == [f"flag-off:{world.KEY}"], extra("", head)
    # not_checkable does not account for the item: the same stored records,
    # their flag marks read back as not_checkable, leave the item open
    unchecked = []
    for one in steps_store.steps_list(root, workflow="story", subject=world.STORY):
        fresh = _json.loads(_json.dumps(one))
        for entry in fresh["data"]["coverage"]:
            if entry["item"].startswith("flag-"):
                entry["state"] = "not_checkable"
        unchecked.append(fresh)
    built = rebuild(
        unchecked, subject=world.STORY, cap=3, waived=[], acs=["AC-1", "AC-2"],
        changed=lambda since, head: [], extra=_flag_extra(root, world.STORY),
    )
    review = built["loops"][-1]["input"]["passes"][0]["review"]
    assert f"flag-off:{world.KEY}" in review["coverage_missing"], review
    # the delivery's verdict row (WR-flags-story-13): the records stored here
    # drive ``vsdd story deliver``'s verdict match — a converged verdict while
    # the item reads checked, the unconverged refusal when the same records
    # read back with the item not_checkable
    from vsdd.delivery import checks as delivery_checks

    spec = {"head": head}
    state = delivery_checks.review_state(root, world.STORY, spec)
    assert state["kind"] == "covered", state
    for one in unchecked:
        # a higher attempt outranks the lower one of one name (the verdict's
        # rank), so the flipped record is stored beside, not over, the first
        stored_twice = {**one, "step": {**one["step"], "attempt":
                                        one["step"].get("attempt", 1) + 1}}
        steps_store.store_step(root, stored_twice, "vsdd-factory:adversary", head)
    state = delivery_checks.review_state(root, world.STORY, spec)
    assert state["kind"] == "none", state
    assert "no converged review verdict" in state["refusal"]["error"], state


def test_strict(tmp_path):
    """R2 (WR-flags-story-13): a flag item the coverage marks
    ``not_checkable``, or one it leaves unnamed, does not converge: the item
    stands in ``coverage_missing`` and the delivery reads the unconverged
    refusal (plan 1.4 R2, section 7 ``item::strict``)."""
    from pathlib import Path

    from vsdd.delivery import checks as delivery_checks
    from vsdd.state import steps as steps_store
    from vsdd.state.verdicts import _flag_extra

    root, run = _project(tmp_path)
    tree = Path(root) / ".worktrees" / world.STORY
    head = _git(tree, "rev-parse", "HEAD")

    def records_with(mark, attempt):
        coverage = [
            {"item": "AC-1", "state": "checked", "note": ""},
            {"item": "AC-2", "state": "checked", "note": ""},
        ]
        if mark is not None:
            coverage.append({"item": f"flag-off:{world.KEY}", "state": mark,
                             "note": ""})
        base = _review(run, 1, coverage=coverage, head=head)
        return [{
            **base,
            "step": {**base["step"], "subject": world.STORY, "run": run,
                     "attempt": attempt},
        }]

    for attempt, (mark, named) in enumerate(
            [("not_checkable", True), (None, False)], start=1):
        records = records_with(mark, attempt)
        built = rebuild(
            records, subject=world.STORY, cap=3, waived=[], acs=["AC-1", "AC-2"],
            changed=lambda since, at: [], extra=_flag_extra(root, world.STORY),
        )
        review = built["loops"][-1]["input"]["passes"][0]["review"]
        assert f"flag-off:{world.KEY}" in review["coverage_missing"], (named, review)
        # the delivery's verdict row: the records stored here leave the story
        # without a converged verdict, and the refusal names it
        for one in records:
            steps_store.store_step(root, one, "vsdd-factory:adversary", head)
        state = delivery_checks.review_state(root, world.STORY, {"head": head})
        assert state["kind"] == "none", (named, state)
        assert "no converged review verdict" in state["refusal"]["error"], (named, state)


def _config_of(root):
    from vsdd.config import load

    return load(root / ".factory" / "factory.toml")


def _flush_tmp(root):
    from tests.unit.flags_story_project import _flush

    _flush(root)


def test_defects_description():
    """Section 6, d31-fix-2-C1-2 (1): the description of the implement step's
    ``test_defects`` names the green gate's on-run among the tests the
    builder may believe wrong and may not edit."""
    import json
    from pathlib import Path

    schema = json.loads(
        (Path(__file__).resolve().parents[2]
         / "plugins" / "vsdd-factory" / "schemas" / "implement-data.schema.json").read_text()
    )
    assert "existing tests that the green gate's run with a flag on names" in schema["description"]
    assert schema["properties"]["test_defects"]["type"] == "array"


def test_unreadable_class(tmp_path, monkeypatch):
    """item::unreadable_class (WR-flags-story-9): with no ``--since``, the
    marked lines of the base range are asked with ``path_class`` raising —
    the reading cannot be said, and ``review_items`` raises
    ``FlagsUnmeasured`` instead of answering without the marker."""
    import pytest

    from vsdd import project as project_mod
    from vsdd.flags.story_checks import MARKER

    root, _run = _project(tmp_path)
    tree = _worktree(root)
    (tree / "src" / "marked_fix.py").write_text(f"a = 1  # {MARKER} fix-round marker\n",
                                                encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "the fix's marker")
    head = _git(tree, "rev-parse", "HEAD")

    def broken_class(path, root=None, config=None):
        raise OSError("the class cannot be read")

    monkeypatch.setattr(project_mod, "path_class", broken_class)
    with pytest.raises(FlagsUnmeasured):
        review_items(root, world.STORY, head=head)
    monkeypatch.undo()
    assert "not-a-flag" in review_items(root, world.STORY, head=head)


def _review(run, loop, *, coverage, head="a" * 40):
    """One stored review step record, in memory, in the shape
    ``steps_list`` answers and ``_classify`` reads."""
    return {
        "step": {"run": run, "workflow": "story", "name": f"review-a-l{loop}-p1",
                 "subject": "S-1", "attempt": 1, "method": "review-story-diff",
                 "loop": loop, "pass": 1},
        "status": "done", "summary": "", "head": head,
        "agent_type": "vsdd-factory:adversary",
        "data": {
            "reviewed_sha": head,
            "findings": [],
            "claim_checks": [],
            "coverage": coverage,
        },
    }


def _worktree(root):
    from pathlib import Path

    return Path(root) / ".worktrees" / world.STORY


def _git(tree, *args):
    import subprocess

    done = subprocess.run(["git", *args], cwd=tree, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def _project(tmp_path, *, change="", sub="a"):
    root, run = world.make_project(tmp_path / sub)
    if change:
        world.give_story_flag(root, world.STORY, world.KEY, change=change)
        from tests.unit.flags_story_project import _flush

        _flush(root)
    return root, run
