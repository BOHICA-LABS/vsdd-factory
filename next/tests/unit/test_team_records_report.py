"""The status section ``records`` (plan widen/wave-5/team-records.md 3.4,
findings D33-19 and D33-28): the settlements key, the problems and the
briefing lines, over a project with team use on and over one with team use
off. Everything is read from the mounted state and the clone record; the
section writes nothing.
"""

from __future__ import annotations

import json

from .test_team_records_decisions import _clone_with_list
from .state_fixtures import approve_spec, make_project, open_cycle
from vsdd.state import decisions, status_records
from vsdd.state.store import read_record, write_record


def _spec_path(root) -> str:
    return "cycles/product-1/decisions/spec.json"


def test_lines(tmp_path):
    """T-SETTLE: a settlement the remote does not hold yet is its own
    problem, whose remedy is ``vsdd sync``, and it is no waiting decision;
    the briefing carries it in the ``problems`` slot."""
    root = make_project(tmp_path)
    approve_spec(root)
    _clone_with_list(root, ["spec@product-1"])
    collected = status_records.collect(root, {})
    settlements = collected["settlements"]
    assert settlements["unpublished"] == ["spec@product-1"]

    problems = status_records.problems(root, {})
    codes = [one["code"] for one in problems]
    assert "decision_unpublished" in codes
    unpublished = next(one for one in problems if one["code"] == "decision_unpublished")
    assert "settled here and not yet published" in unpublished["text"]
    assert unpublished["fix"] == "vsdd sync"
    assert "spec@product-1" in unpublished["text"]

    # One line per settlement (WR-team-records-12): the problem line is the
    # section's one rendering, and its brief adds nothing of its own.
    assert status_records.brief({"settlements": settlements}, "sess-1") == []


def test_lines_order(tmp_path):
    """T-ORDER: two spec records at the greatest place are the
    ``decision_order`` problem, whose fix opens the kind again."""
    root = make_project(tmp_path)
    approve_spec(root)
    _clone_with_list(root, [])
    open_cycle(root, "product-2")
    path = root / ".factory" / "cycles" / "product-1" / "decisions" / "spec.json"
    record = read_record(path, "decision-record")
    second = dict(record, follows=5)
    record["follows"] = 5
    write_record(path, record, cap=decisions.RECORD_CAP, schema="decision-record")
    write_record(
        root / ".factory" / "cycles" / "product-2" / "decisions" / "spec.json",
        dict(second, id="spec"),
        cap=decisions.RECORD_CAP, schema="decision-record",
    )
    collected = status_records.collect(root, {})
    assert collected["settlements"]["order"] == [
        {"kind": "spec", "ids": ["spec@product-1", "spec@product-2"]}
    ]
    problems = status_records.problems(root, {})
    order = next(one for one in problems if one["code"] == "decision_order")
    assert "spec@product-1" in order["text"] and "spec@product-2" in order["text"]
    assert order["fix"] == "/vsdd-factory:status"


def test_settled_first_problem_carries_both_choices(tmp_path):
    """T-SETTLE: an aside entry of a decision record changed on both sides
    names the id, who stands, the clone, and both choices — this clone's
    from the kept file."""
    root = make_project(tmp_path)
    approve_spec(root)
    _clone_with_list(root, [])
    standing = read_record(
        root / ".factory" / "cycles" / "product-1" / "decisions" / "spec.json",
        "decision-record",
    )
    kept = dict(standing, choice="drop", note="typed here")
    kept_rel = "local/aside/kept-spec.json"
    write_record(root / ".factory" / kept_rel, kept, cap=decisions.RECORD_CAP,
                 schema="decision-record")
    from vsdd.state.clone import clone_update

    def mutate(record):
        record["aside"] = [{
            "path": _spec_path(root),
            "commit": "0" * 40,
            "who": "the remote's",
            "kept": kept_rel,
            "reason": "decision_settled_first",
            "theirs_by": "the remote's",
            "at": "2026-12-01T12:00:00Z",
        }]
        record["sync"]["state"] = "unpushed"

    clone_update(root, mutate)
    collected = status_records.collect(root, {})
    assert collected["settlements"]["set_aside"] == [
        {"id": "spec@product-1", "at": "2026-12-01T12:00:00Z"}
    ]
    problems = status_records.problems(root, {})
    first = next(one for one in problems if one["code"] == "decision_settled_first")
    assert "spec@product-1" in first["text"]
    assert standing["choice"] in first["text"]
    assert "drop" in first["text"]

    lines = status_records.brief(collected, "sess-1")
    assert all(slot == "problems" for slot, _text in lines)


def test_bytes(tmp_path, monkeypatch):
    """The settlements key's compact JSON stays under its bound, cut per
    list with the ``_more`` counters (RS P7's convention); the bound is
    shrunk so the first five listed entries overflow it and the cut is the
    test's subject."""
    monkeypatch.setattr(status_records, "RECORDS_BYTES", 300)
    root = make_project(tmp_path)
    approve_spec(root)
    many = [f"spec{'x' * 40}{index}@product-1" for index in range(40)]
    _clone_with_list(root, many)
    collected = status_records.collect(root, {})
    settlements = collected["settlements"]
    size = len(json.dumps(settlements, separators=(",", ":"),
                          ensure_ascii=False).encode("utf-8"))
    assert size <= status_records.RECORDS_BYTES
    assert len(settlements["unpublished"]) < len(many)
    assert settlements["unpublished_more"] == len(many) - len(settlements["unpublished"])


def test_off_answers_the_order_alone(tmp_path):
    """Team use off: no unpublished, no asides — the order still answers,
    for the links are written with team use on or off (D5)."""
    root = make_project(tmp_path)
    approve_spec(root)
    collected = status_records.collect(root, {})
    settlements = collected["settlements"]
    assert settlements["unpublished"] == [] and settlements["set_aside"] == []
    assert settlements["order"] == []
    assert status_records.problems(root, {}) == []
    assert status_records.brief(settlements, "sess-1") == []


def test_render_tells_one_settlement_once(tmp_path):
    """The briefing tells one unpublished settlement once (WR-team-records-12):
    the records section's problem line names the id; the order problem is
    rendered once, never again in a briefing line of its own; status_team's
    count line carries no id, and its fix is the sync."""
    from vsdd.state.status_report import SECTIONS, render, status, verbs_of

    root = make_project(tmp_path)
    approve_spec(root)
    _clone_with_list(root, ["spec@product-1"])
    # Two spec records at the greatest place: the decision_order problem.
    open_cycle(root, "product-2")
    path = root / ".factory" / "cycles" / "product-1" / "decisions" / "spec.json"
    record = read_record(path, "decision-record")
    record["follows"] = 5
    write_record(path, record, cap=decisions.RECORD_CAP, schema="decision-record")
    write_record(
        root / ".factory" / "cycles" / "product-2" / "decisions" / "spec.json",
        dict(record, id="spec"),
        cap=decisions.RECORD_CAP, schema="decision-record",
    )
    obj = status(root)
    text = render(obj, "sess-1", "")
    # The unpublished settlement: one line, the sync named with the id.
    unpublished = [line for line in text.splitlines()
                   if "settled here and not yet published" in line]
    assert len(unpublished) == 1, unpublished
    assert "spec@product-1" in unpublished[0], unpublished
    assert "vsdd sync" in unpublished[0], unpublished
    # The two heads are named in ONE rendered line and no second one.
    both = [line for line in text.splitlines()
            if "spec@product-1" in line and "spec@product-2" in line]
    assert len(both) == 1, both
    assert "two decisions share the newest place" in both[0], both
    # The team section's own count line: no ids of its own, the sync named.
    team = verbs_of(next(one for one in SECTIONS if one.id == "team"))
    lines = team.problems(root, {"sync": obj["sync"]})
    counted = next(one for one in lines if one["code"] == "sync_unpublished")
    assert "spec@product-1" not in counted["text"], counted
    assert counted["fix"] == "vsdd sync"


def test_waiting_decisions_exclude_unpublished(tmp_path):
    """The first statement of ``_decisions_part``'s loop: a settlement this
    clone has not published is no waiting decision (T-SETTLE)."""
    from .test_team_records_decisions import _clone_with_list
    from vsdd.state.status_report import _decisions_part

    root = make_project(tmp_path)
    approve_spec(root)
    _clone_with_list(root, ["spec@product-1"])
    obj: dict = {}
    problems: list = []
    _decisions_part(obj, root, "product-1", problems)
    ids = [row["id"] for row in obj.get("decisions", [])]
    assert ids == [], ids
    assert problems == []
