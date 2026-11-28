"""T15 of the survey-plan build: `checkpoint brief` in each state of the
plan's 3.3 — through the dispatcher, so the command's own object is
exercised."""

from __future__ import annotations


from . import survey_plan_project as spp
from .state_fixtures import CYCLE

from vsdd.state.cycles import cycles_open
from vsdd.state.decisions import decisions_list

BRIEF = ".factory/specs/product/brief.md"

RESULT_KEYS = {"ok", "error", "status", "progress", "decisions", "next"}


def _checkpoint_brief(root, tmp_path):
    code, out, _err = spp.vsdd(root, "checkpoint", "brief", "--json", tmp=tmp_path)
    data = _eval(out) if out.strip().startswith("{") else _json_fail(out)
    return code, data


def _json_fail(out: str):
    raise AssertionError(f"not json: {out[:200]}")


def _eval(out: str):
    import json

    return json.loads(out)


def test_t15_no_cycle_opens_cycle_and_decision(tmp_path):
    root = spp.make(tmp_path, with_cycle=False)
    spp.open_brief_file(root)
    code, result = _checkpoint_brief(root, tmp_path)
    assert code == 0, result
    assert RESULT_KEYS <= set(result)
    assert result["ok"] is True
    assert result["status"] == "needs_human"
    assert result["progress"] is True
    rows = result["decisions"]
    # The row is the schema's three keys, no internal ones
    # (WR-survey-plan-C2-6); the cycle rides beside the rows.
    assert rows and set(rows[0]) == {"id", "kind", "summary"}, rows
    assert result["cycle"] == opened_cycle_id(root), result
    assert rows[0]["id"] == "brief" and rows[0]["kind"] == "brief"
    assert rows[0]["summary"]  # the packet's one-line question
    opened = cycles_open(root)
    assert len(opened) == 1 and opened[0]["kind"] == "product"
    qualified, record = _brief_decision(root, opened[0]["id"])
    assert record["status"] == "open"
    assert record["files"] == [BRIEF]
    assert record["digest"]
    flushed = root / ".factory"
    assert flushed.is_dir()


def test_t15_same_or_other_digest_reopens(tmp_path):
    root = spp.make(tmp_path, with_cycle=False)
    spp.open_brief_file(root)
    code, first = _checkpoint_brief(root, tmp_path)
    assert first["progress"] is True
    # Open with the same digest: the decision is opened again, progress false.
    code, again = _checkpoint_brief(root, tmp_path)
    assert again["ok"] is True
    assert again["status"] == "needs_human"
    assert again["progress"] is False
    # Open with another digest (the brief changed): opened again.
    spp.open_brief_file(root, "# the brief, revised\n")
    code, other = _checkpoint_brief(root, tmp_path)
    assert other["ok"] is True and other["progress"] is False
    _qualified, record = _brief_decision(root, cycles_open(root)[0]["id"])
    assert record["status"] == "open"

    # A kill left no brief decision: it is opened again (progress false).
    root2 = spp.make(tmp_path / "kill", with_cycle=False)
    spp.open_brief_file(root2)
    code, result = _checkpoint_brief(root2, tmp_path)
    assert result["ok"] is True and result["progress"] is True

    # A revise: opened again.
    root3 = spp.make(tmp_path / "revise", with_cycle=False)
    spp.open_brief_file(root3)
    _checkpoint_brief(root3, tmp_path)
    from vsdd.state.decisions import settle_decision

    settle_decision(root3, f"brief@{cycles_open(root3)[0]['id']}", "revise", [],
                    "redo it", "s")
    code, revived = _checkpoint_brief(root3, tmp_path)
    assert revived["ok"] is True and revived["progress"] is False


def test_t15_a_hotfix_cycle_is_no_refusal(tmp_path):
    """3.3 row 1: the product cycle opens beside a hotfix one."""
    root = spp.make(tmp_path, with_cycle=False)
    spp.release_baseline(root, cycle="hotfix-holder")
    from vsdd.state.cycles import cycle_open
    from vsdd.state.requests import request_new

    request = request_new(root, title="A hotfix", body="hotfix body")
    cycle_open(root, kind="hotfix", title="A hotfix", request=request["id"],
               id="hotfix-1")
    spp.open_brief_file(root)
    code, result = _checkpoint_brief(root, tmp_path)
    assert result["ok"] is True, result
    kinds = [c["kind"] for c in cycles_open(root)]
    assert "product" in kinds and "hotfix" in kinds


def test_t15_refusals(tmp_path):
    # No brief file.
    root = spp.make(tmp_path, with_cycle=False)
    code, result = _checkpoint_brief(root, tmp_path)
    assert result["ok"] is False and result["status"] == ""
    assert code == 1

    # The brief approved: nothing to do.
    approved = spp.make(tmp_path / "approved")
    spp.open_brief_file(approved)
    code, result = _checkpoint_brief(approved, tmp_path)
    assert result["ok"] is False
    assert "already approved" in result["error"]

    # Another (non-product, non-hotfix) cycle open: names the cycle.
    other = spp.make(tmp_path / "other", with_cycle=False)
    spp.release_baseline(other)
    from vsdd.state.requests import request_new
    from vsdd.state.cycles import cycle_open

    request = request_new(other, title="A change", body="change body")
    cycle_open(other, kind="feature", title="A change", request=request["id"])
    code, result = _checkpoint_brief(other, tmp_path)
    assert result["ok"] is False
    assert "cycle feature-1 is open" in result["error"]

    # Dropped: M4's remedy.
    dropped = spp.make(tmp_path / "dropped")
    from vsdd.state.decisions import decision_open, settle_decision

    spp.open_brief_file(dropped)
    decision_open(dropped, cycle=CYCLE, kind="brief", packet="# the brief")
    settle_decision(dropped, f"brief@{CYCLE}", "drop", [], "gone", "s")
    code, result = _checkpoint_brief(dropped, tmp_path)
    assert result["ok"] is False
    assert "the brief was dropped" in result["error"]
    assert f"vsdd cycle close --cycle {CYCLE}" in result["error"]


def _brief_decision(root, cycle: str):
    pairs = [pair for pair in decisions_list(root, cycle=cycle, kind="brief")]
    assert pairs
    qualified, record = pairs[-1]
    return qualified, record


def opened_cycle_id(root) -> str:
    """The one open product cycle's id."""
    opened = [c for c in cycles_open(root) if c["kind"] == "product"]
    assert len(opened) == 1
    return opened[0]["id"]
