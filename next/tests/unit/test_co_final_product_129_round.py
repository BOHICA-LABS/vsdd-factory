"""The round co-final-product-129's own worlds: the plan gate's cover check
under a descope (ORCH-726), on the planning-gate project, through
``gate_plan.evaluate`` and through the real dispatcher.

The ruled shape of the change (the orchestrating session's words of
2026-12-06): a descoped story of the cycle — the mark read through the landed
reader ``catalogue.story_descoped``, a merged delivery winning (ORCH-921) —
never counts as cover; a contract of the cover set whose only cover by the
gate's own rule is such a story's criterion draws no finding and is named
under ``metrics.descoped``; the verdict and the findings are the base's in
every world, and the key stands only where a name stands.
"""
import io
import json
from pathlib import Path

import pytest

from tests.unit import gate_plan_project as gp
from tests.unit import story_ready
from tests.unit.state_fixtures import approve_spec, git as state_git, spec_file
from vsdd.cli import dispatch
from vsdd.gates import gate_plan
from vsdd.state.cycles import closure_path, closure_update, cycle_read, cycle_write
from vsdd.state.locks import run_begin
from vsdd.state.surveys.plan import plan_scope
from vsdd.state.store import StoreCorrupt

CONTRACT_REL = gp.CONTRACT_REL
COVER_KEY = f"P-COVER:uncovered:{CONTRACT_REL}"

LEG = "### BC-1.01.001: the contract is implemented, with the guard"

EDITED = gp.CONTRACT_MD.replace("None.", "None (see NFR-008).")


def _leg_md(story: str, contract: str = gp.CONTRACT) -> str:
    """A valid story that lists the contract and whose criteria no reader
    takes as citing it (the brownfield leg's form)."""
    return ("---\n"
            f"id: {story}\n"
            "title: The story as the leg wrote it\n"
            "status: draft\n"
            "cycle: c-1\n"
            "kind: feature\n"
            "priority: P1\n"
            "criticality: high\n"
            "points: 2\n"
            f"contracts: [{contract}]\n"
            "---\n"
            "## Acceptance criteria\n\n"
            f"{LEG}\n\n"
            "- AC1: The observable behaviour holds, and the case is covered.\n")


def _run(root) -> str:
    begun = run_begin(root, scope="plan", workflow="plan", subject="",
                      session=gp.SESSION, cycle="c-1")
    return str(begun["run"]["id"] if isinstance(begun["run"], dict) else begun["run"])


def _delta_scope(root) -> str:
    """The cycle record committed as the delta's base (D6, fact 1)."""
    record = dict(cycle_read(root, "c-1"))
    record["baseline"] = "v0.1.0"
    cycle_write(root, record)
    state_git(root / ".factory", "add", "--", "cycles/c-1/cycle.json")
    import subprocess
    done = subprocess.run(
        ["git", "-c", "user.name=Factory Test", "-c", "user.email=factory@example.test",
         "commit", "-qm", "factory: the cycle record"],
        cwd=str(root / ".factory"), capture_output=True)
    assert done.returncode in (0, 1), done.stderr
    return plan_scope(root, "c-1")


def _descope(root, story, closed="2026-01-02T00:00:00Z"):
    """The descope mark the survey's descope writes into the story closure."""
    closure_update(root, "c-1", "story", story,
                   lambda record: record.update({"descoped": f"blocked.{story}@c-1",
                                                 "state": "closed", "closed": closed}))


def _edited_contract(root):
    """The contract edited with no change of behaviour, the set approved."""
    spec_file(root, CONTRACT_REL, EDITED)
    approve_spec(root, "c-1")


def _gate_command(root):
    """The real dispatcher's `gate plan --cycle c-1 --json` answer."""
    environ = {"HOME": str(Path(root).parent), "VSDD_CALLER": story_ready.write_caller(root)}
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(root), "gate", "plan", "--cycle", "c-1", "--json"],
                         stdout=out, stderr=err, stdin_tty=True, environ=environ)
    data = json.loads(out.getvalue()) if out.getvalue().strip() else {}
    return code, data


def _cover(findings) -> list[str]:
    return [one["key"] for one in findings if one["key"].startswith("P-COVER:uncovered")]


def test_e04_a_passing_plan_names_the_contract_its_only_citing_story_descoped(tmp_path):
    """e04: the gate passes, and after the cycle's only citing story is
    descoped with no merge it still passes — no finding, the contract named
    under ``metrics.descoped`` — through the measure and the command."""
    root = gp.project(tmp_path / "e04")
    passed, findings, _failures, metrics = gate_plan.evaluate(root, "c-1")
    assert passed is True and _cover(findings) == []
    assert "descoped" not in metrics, metrics
    code, data = _gate_command(root)
    assert code == 0 and data["passed"] is True
    assert "descoped" not in (data.get("metrics") or {})
    gp.admit_story(root, _run(root), "S-1.01", delivered=False, cycle="c-1")
    _descope(root, "S-1.01")
    passed, findings, _failures, metrics = gate_plan.evaluate(root, "c-1")
    assert passed is True and _cover(findings) == []
    assert metrics["descoped"] == ["BC-1.01.001"], metrics
    code, data = _gate_command(root)
    assert code == 0 and data["passed"] is True
    assert (data.get("metrics") or {}).get("descoped") == ["BC-1.01.001"]


def test_e02_a_descoped_story_cites_beside_a_draft_that_lists(tmp_path):
    """e02: the descoped story's criterion covers on the gate's own rule, so
    the draft that only lists leaves no finding either: the gate passes and
    names the contract."""
    root = gp.project(tmp_path / "e02")
    gp.admit_story(root, _run(root), "S-1.01", delivered=False, cycle="c-1")
    _descope(root, "S-1.01")
    gp.write_story(root, "S-1.02", _leg_md("S-1.02"))
    passed, findings, _failures, metrics = gate_plan.evaluate(root, "c-1")
    assert passed is True and _cover(findings) == []
    assert metrics["descoped"] == ["BC-1.01.001"], metrics
    code, data = _gate_command(root)
    assert code == 0 and data["passed"] is True
    assert (data.get("metrics") or {}).get("descoped") == ["BC-1.01.001"]


def test_e03_a_descoped_story_that_lists_and_cites_nothing(tmp_path):
    """e03: the finding stands — no criterion reached the contract — and
    nothing is named; the title names no file of the descoped story, says
    that a draft story of the cycle must cite the contract, and holds the
    form whole within 160 characters."""
    root = gp.project(tmp_path / "e03")
    gp.write_story(root, "S-1.01", _leg_md("S-1.01"))
    gp.admit_story(root, _run(root), "S-1.01", delivered=False, cycle="c-1")
    _descope(root, "S-1.01")
    passed, findings, _failures, metrics = gate_plan.evaluate(root, "c-1")
    assert passed is False
    assert _cover(findings) == [COVER_KEY], findings
    assert "descoped" not in metrics, metrics
    title = next(one["title"] for one in findings if one["key"] == COVER_KEY)
    assert "S-1.01" not in title, title
    assert ".md" not in title, title
    assert "draft story" in title, title
    assert "`### AC-<N> (BC-1.01.001)`" in title, title
    assert len(title) <= 160, title
    code, data = _gate_command(root)
    assert code == 1 and data["passed"] is False
    keys = [one["key"] for one in data["findings"] if one["key"] == COVER_KEY]
    assert keys == [COVER_KEY]
    assert "descoped" not in (data.get("metrics") or {})


def test_e01_merged_then_descoped_the_base_finding_stands(tmp_path):
    """e01: a story merged, closed and then descoped — a merged delivery wins
    (ORCH-921), the reader sets it apart not. With the contract edited after
    the closure the gate answers the base's finding and names nothing."""
    root = gp.project(tmp_path / "e01")
    gp.admit_story(root, _run(root), "S-1.01", delivered=True, cycle="c-1")
    _descope(root, "S-1.01", closed="2026-01-01T00:00:00Z")
    assert _delta_scope(root) == "delta"
    passed, findings, _failures, metrics = gate_plan.evaluate(root, "c-1")
    assert passed is True and _cover(findings) == []
    assert "descoped" not in metrics, metrics
    _edited_contract(root)
    passed, findings, _failures, metrics = gate_plan.evaluate(root, "c-1")
    assert passed is False
    assert _cover(findings) == [COVER_KEY], findings
    assert "descoped" not in metrics, metrics
    title = next(one["title"] for one in findings if one["key"] == COVER_KEY)
    assert "none can still cover it" in title, title
    code, data = _gate_command(root)
    assert code == 1 and data["passed"] is False
    keys = [one["key"] for one in data["findings"]]
    assert COVER_KEY in keys
    assert "descoped" not in (data.get("metrics") or {})
    # e01 3: with the closure closed after the contract's change the merged
    # delivery covers (a merged delivery wins, ORCH-921) and nothing is named
    closure_update(root, "c-1", "story", "S-1.01",
                   lambda record: record.update(closed="2099-01-01T00:00:00Z"))
    passed, findings, _failures, metrics = gate_plan.evaluate(root, "c-1")
    assert passed is True and _cover(findings) == [], findings
    assert "descoped" not in metrics, metrics


def test_e05_descoped_and_delivered_both_cite(tmp_path):
    """e05: a descoped story and a delivered story closed before the edit both
    cite the contract; after the edit the gate draws no finding — the
    descoped story's criterion covers on the base — and names the
    contract."""
    root = gp.project(tmp_path / "e05")
    run = _run(root)
    gp.write_story(root, "S-1.02", gp.story_md("S-1.02"))
    gp.admit_story(root, run, "S-1.01", delivered=False, cycle="c-1")
    _descope(root, "S-1.01")
    gp.admit_story(root, run, "S-1.02", delivered=True, cycle="c-1")
    closure_update(root, "c-1", "story", "S-1.02",
                   lambda record: record.update(closed="2026-01-01T00:00:00Z"))
    assert _delta_scope(root) == "delta"
    passed, findings, _failures, metrics = gate_plan.evaluate(root, "c-1")
    assert passed is True and _cover(findings) == []
    assert "descoped" not in metrics, metrics
    _edited_contract(root)
    passed, findings, _failures, metrics = gate_plan.evaluate(root, "c-1")
    assert passed is True and _cover(findings) == []
    assert metrics["descoped"] == ["BC-1.01.001"], metrics
    code, data = _gate_command(root)
    assert code == 0 and data["passed"] is True
    assert (data.get("metrics") or {}).get("descoped") == ["BC-1.01.001"]


def test_e07_the_live_cover_stands_out_of_the_named_list(tmp_path):
    """e07: a second contract cited by a live draft beside the descoped
    S-1.01. The names are the base's cover less the cover without the
    descoped stories' citations, so the contract the live draft covers is
    named by no list: `metrics.descoped` is `['BC-1.01.001']` exactly, through
    the measure and the command."""
    root = gp.project(tmp_path / "e07")
    spec_file(root, ".factory/specs/product/contracts/1.01/BC-1.01.002.md",
              gp.CONTRACT_MD.replace(gp.CONTRACT, "BC-1.01.002"))
    gp.write_story(root, "S-1.02", gp.story_md("S-1.02", contracts=["BC-1.01.002"]))
    approve_spec(root, "c-1")
    gp.admit_story(root, _run(root), "S-1.01", delivered=False, cycle="c-1")
    _descope(root, "S-1.01")
    passed, findings, _failures, metrics = gate_plan.evaluate(root, "c-1")
    assert passed is True and _cover(findings) == [], findings
    assert metrics["descoped"] == ["BC-1.01.001"], metrics
    code, data = _gate_command(root)
    assert code == 0 and data["passed"] is True
    assert (data.get("metrics") or {}).get("descoped") == ["BC-1.01.001"]


def test_a_closure_that_does_not_parse_answers_as_the_base_answered(tmp_path):
    """A story whose closure does not parse is not descoped for this rule —
    the landed reader takes any fault of the read as no — and the gate
    answers there what the base answered: the measure raises the corrupt
    record of the base's own reads, the command refuses."""
    root = gp.project(tmp_path / "e06")
    closure_update(root, "c-1", "story", "S-1.01", lambda record: record.update({"state": "open"}))
    closure_path(root, "c-1", "story", "S-1.01").write_text("{ not json", encoding="utf-8")
    with pytest.raises(StoreCorrupt):
        gate_plan.evaluate(root, "c-1")
    code, data = _gate_command(root)
    assert code == 1 and data["passed"] is False
