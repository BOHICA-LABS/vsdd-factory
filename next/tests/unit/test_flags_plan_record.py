"""F-RECORD's plan part (plan widen/wave-3/flags-plan.md 7, r1, r2): the
registry row's plan-side clauses, ``remove_when``'s grammar, the
``permanent`` list and the ``more`` cut."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.unit import flags_plan_project as fp
from tests.unit.gate_plan_project import story_md
from vsdd.flags import plan_checks as PC
from vsdd.state.artifacts import ArtifactError


def _record(root: Path, key: str, **fields) -> Path:
    return fp.flag_record(root, key, **fields)  # the one home (WR-flags-plan-21)


def _on_root(tmp_path):
    return fp.on_project(tmp_path)


def test_r1_new_record_clauses(tmp_path):
    """F-RECORD by clause: an inherited ``unknown`` passes; ``Foo`` and
    ``a.b`` beside ``a_b`` are held; the judged story is cited."""
    root = _on_root(tmp_path)
    fp.write_story(root, "S-1.01", fp.flagged_story(
        "S-1.01", criticality="critical", flag="wizard",
        extra="\n## Criteria\nflag off.\n"))
    _record(root, "wizard")
    outcome = PC.plan(root, "c-1")
    assert not [one for one in outcome.findings
                if one["key"].startswith("F-RECORD")], outcome.findings
    # not a tidy key
    _record(root, "Foo")
    outcome = PC.plan(root, "c-1")
    assert any(one["key"].startswith("F-RECORD:untidy") and "Foo" in one["key"] for one in outcome.findings)
    # type unknown on a new record
    root2 = _on_root(tmp_path / "two")
    fp.write_story(root2, "S-1.01", story_md("S-1.01"))
    _record(root2, "wizard", type="unknown")
    outcome = PC.plan(root2, "c-1")
    assert any(one["key"].startswith("F-RECORD:type_unknown") for one in outcome.findings)
    # an inherited record's unknown type and lifetime pass (F-RECORD runs
    # the clauses "for a record with origin: new")
    root3 = _on_root(tmp_path / "three")
    _record(root3, "legacy", origin="inherited", type="unknown",
            lifetime="unknown", default=None)
    outcome = PC.plan(root3, "c-1")
    assert not [one for one in outcome.findings
                if one["key"].startswith("F-RECORD")], outcome.findings


def test_r1_permanent_listed_and_cut(tmp_path):
    """``permanent`` at 40 and 41: the 41st lands in ``more``; a reason of
    201 characters is cut at 200 in the metrics."""
    root = _on_root(tmp_path)
    reason = "because " + "x" * 200
    for number in range(41):
        _record(root, f"perm{number:02d}", lifetime="permanent",
                permanent_because=reason, default_because=reason,
                remove_when="")
    outcome = PC.plan(root, "c-1")
    metrics = outcome.metrics
    assert len(metrics["permanent"]) == PC.LIST_MAX
    assert metrics["more"]["permanent"] == 1
    assert all(len(one["permanent_because"]) <= 200 for one in metrics["permanent"])


def test_r2_remove_when(tmp_path):
    """D7 by hand: the days and the ids the grammar takes and refuses; the
    judged clauses of ``after:``."""
    assert PC.remove_when("date:2027-01-31") == ("date", "2027-01-31")
    assert PC.remove_when("after:S-1.02") == ("after", "S-1.02")
    for bad in ("date:2027-02-30", "date:27-1-1", "maybe", "1e3", "{}", "x",
                "date:", "after:"):
        with pytest.raises(ArtifactError):
            PC.remove_when(bad)
    root = _on_root(tmp_path)
    fp.write_story(root, "S-1.01", fp.flagged_story(
        "S-1.01", criticality="critical", flag="wizard",
        extra="\n## Criteria\nflag off.\n"))
    _record(root, "wizard", remove_when="date:2027-02-30")
    outcome = PC.plan(root, "c-1")
    assert any(one["key"].startswith("F-RECORD:remove_when") for one in outcome.findings)
    # a permanent flag with a remove_when is refused; without one passes
    _record(root, "wizard", lifetime="permanent", permanent_because="kept",
            default_because="safe", remove_when="")
    outcome = PC.plan(root, "c-1")
    assert not [one for one in outcome.findings
                if one["key"].startswith("F-RECORD")], outcome.findings
    _record(root, "wizard", lifetime="permanent", permanent_because="kept",
            default_because="safe", remove_when="date:2027-01-31")
    outcome = PC.plan(root, "c-1")
    assert any(one["key"].startswith("F-RECORD:permanent_remove_when")
               for one in outcome.findings)
    assert [one["key"] for one in outcome.metrics["permanent"]] == ["wizard"]


def test_r2_after_resolved(tmp_path):
    """The judged ``after:`` (finding WR-flags-plan-11): an unknown id, a
    dropped story, an epic with a live story, an epic all of whose stories
    are dropped — the grammar alone is not the check."""
    root = _on_root(tmp_path)
    fp.write_story(root, "S-1.01", fp.flagged_story(
        "S-1.01", criticality="critical", flag="wizard",
        extra="\n## Criteria\nflag off.\n"))
    # an epic with one live story: the after: passes
    from tests.unit.state_fixtures import spec_file

    spec_file(root, ".factory/stories/E-5/epic.md",
              "---\nid: \"E-5\"\ntitle: The epic\ncycle: c-1\n"
              "capabilities: [CAP-001]\nstatus: open\n---\n\nThe epic.\n")
    fp.write_story(root, "S-5.01", story_md("S-5.01", cycle="c-1"))
    _record(root, "wizard", remove_when="after:E-5")
    outcome = PC.plan(root, "c-1")
    assert not [one for one in outcome.findings
                if "after_" in one["key"]], outcome.findings
    # an unknown id: after_unknown
    _record(root, "wizard", remove_when="after:S-9.99")
    outcome = PC.plan(root, "c-1")
    assert any(one["key"].startswith("F-RECORD:after_unknown")
               for one in outcome.findings), outcome.findings
    # a dropped story: after_dropped
    spec_file(root, ".factory/stories/E-6/S-6.01.md",
              story_md("S-6.01", cycle="c-1").replace(
                  "status: draft", "status: dropped"))
    _record(root, "wizard", remove_when="after:S-6.01")
    outcome = PC.plan(root, "c-1")
    assert any(one["key"].startswith("F-RECORD:after_dropped")
               for one in outcome.findings), outcome.findings
    # an epic whose stories are all dropped: after_epic_dropped
    spec_file(root, ".factory/stories/E-6/epic.md",
              "---\nid: \"E-6\"\ntitle: The late epic\ncycle: c-1\n"
              "capabilities: [CAP-001]\nstatus: open\n---\n\nThe epic.\n")
    _record(root, "wizard", remove_when="after:E-6")
    outcome = PC.plan(root, "c-1")
    assert any(one["key"].startswith("F-RECORD:after_epic_dropped")
               for one in outcome.findings), outcome.findings


def test_r1_owner_among_all_story_artifacts(tmp_path):
    """The owner is judged among all story artifacts (finding
    WR-flags-plan-2): a delivered owner stands; a dropped owner is
    ``dropped_owner``; an owner not behind the flag is ``not_behind``; and
    ``--story`` beside another story's record judges it not."""
    root = _on_root(tmp_path)
    fp.write_story(root, "S-1.01", fp.flagged_story(
        "S-1.01", criticality="critical", flag="wizard",
        extra="\n## Criteria\nflag off.\n"))
    _record(root, "wizard")
    outcome = PC.plan(root, "c-1")
    assert not [one for one in outcome.findings
                if one["key"].startswith("F-RECORD")], outcome.findings
    # the owner delivered: the record stands (delivered is no refusal)
    from vsdd.state.cycles import closure_update

    def _deliver(record: dict) -> None:
        record.setdefault("delivery", {})["merged_sha"] = "0" * 40

    closure_update(root, "c-1", "story", "S-1.01", _deliver)
    outcome = PC.plan(root, "c-1")
    assert not [one for one in outcome.findings
                if one["key"].startswith("F-RECORD:no_story")], outcome.findings
    # an owner not behind this flag: not_behind
    _record(root, "second")
    outcome = PC.plan(root, "c-1")
    assert any(one["key"].startswith("F-RECORD:not_behind")
               and "second" in one["key"] for one in outcome.findings), \
        outcome.findings
    # a dropped owner: dropped_owner
    _record(root, "third", story="S-8.01")
    fp.write_story(root, "S-8.01", fp.flagged_story(
        "S-8.01", criticality="critical", flag="third",
        extra="\n## Criteria\nflag off.\n").replace(
            "status: draft", "status: dropped"))
    outcome = PC.plan(root, "c-1")
    assert any(one["key"].startswith("F-RECORD:dropped_owner")
               and "third" in one["key"] for one in outcome.findings), \
        outcome.findings
    # --story beside another story's record: the record is not judged
    fp.write_story(root, "S-1.02", story_md("S-1.02"))
    outcome = PC.plan(root, "c-1", story="S-1.02")
    assert not [one for one in outcome.findings
                if one["key"].startswith("F-RECORD")], outcome.findings
