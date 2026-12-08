"""The close-out round co-final-product-8's own cases: ORCH-526's second
and third place, a story whose ``impl_method`` names no shipped method.

The first round put the method reader's call into
``state/artifacts.py::check_text`` — the one home the write-time rule,
``vsdd validate`` and the plan gate share (rider
rider-orch-526-validate-and-plan-gate.txt). The round's own cases live
here, not in ``test_artifacts.py``, which is not on the round's lines
(co-final-product-8-C1-1): the validate refusal, and the finding in both
scopes of the plan gate — the plan scope and the story scope — owned by
the story-writer.
"""

from __future__ import annotations

import io
import json
import subprocess
from pathlib import Path

from tests.unit import gate_plan_project as gp
from tests.unit._repo import make_project

from vsdd.cli import dispatch
from vsdd.config import loads
from vsdd.gates import gate_plan
from vsdd.gates import planlib as PL
from vsdd.state import artifacts
from vsdd.state import commits

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "artifacts"
STORY_REL = ".factory/stories/E-9/S-9.01.md"


def fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def test_a_story_whose_method_names_no_shipped_method_is_refused_by_validate(tmp_path):
    """ORCH-526's second and third place, through the one home: a story
    whose ``impl_method`` names no method of its kind's stage agent — the
    word the real legs invented — is ``frontmatter_invalid`` through
    ``check_paths``, which `vsdd validate` and the plan gate share with the
    write, and the launcher names the key; a story that names no method is
    not judged twice and not refused. Red with the reader's call out of
    ``check_text`` (the table's row)."""
    root = make_project(tmp_path / "m")
    state = root / ".factory"
    (state / "stories" / "E-9").mkdir(parents=True)
    # The contract the story names exists, so only the method key can speak.
    contract = state / "specs" / "product" / "contracts" / "2.03" / "BC-2.03.007.md"
    contract.parent.mkdir(parents=True)
    contract.write_text(fixture("valid_contract.md"), encoding="utf-8")
    text = fixture("valid_story.md").replace(
        "criticality: high\n", "criticality: high\nimpl_method: direct\n", 1
    )
    (state / "stories" / "E-9" / "S-9.01.md").write_text(text, encoding="utf-8")

    config = loads("schema = 1\n")
    found = artifacts.check_paths(root, [STORY_REL], config=config)
    assert any(
        p.code == "frontmatter_invalid" and "impl_method" in p.message
        and "direct" in p.message for p in found
    ), found

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), "validate", "--json", ".factory/stories/E-9/S-9.01.md"],
        stdout=out, stderr=err, stdin_tty=True,
    )
    payload = json.loads(out.getvalue())
    assert code == 1 and payload["ok"] is False, (payload, err.getvalue())
    assert any(
        p["code"] == "frontmatter_invalid" and "direct" in p["message"]
        for p in payload["problems"]
    ), payload

    # No invented word, no judgement: the valid story without the key
    # answers clean through the same home.
    (state / "stories" / "E-9" / "S-9.01.md").write_text(
        fixture("valid_story.md"), encoding="utf-8"
    )
    assert artifacts.check_paths(root, [STORY_REL], config=config) == []


def test_the_plan_gate_names_the_invented_method_in_both_scopes(tmp_path):
    """ORCH-526, the plan gate: a story with ``impl_method: direct`` on disk
    is the finding ``P-VALID:frontmatter_invalid`` in the plan scope
    (``evaluate``, the whole plan) and in the story scope
    (``_evaluate_story``, the one story a run is judged by), owned by the
    story-writer, and `vsdd validate` refuses the story with exit 1. Red
    with the method problems dropped from the one home (the round's table
    row): the gate passes the story and the refusal is gone."""
    root = gp.project(tmp_path)
    gp.write_story(root, "S-1.01", gp.story_md("S-1.01").replace(
        "criticality: medium", "criticality: medium\nimpl_method: direct"))

    passed, findings, failures, _metrics = gate_plan.evaluate(root, "c-1")
    assert not passed, findings
    assert any("direct" in str(one) for one in failures), failures
    mine = [one for one in findings
            if one["key"].startswith("P-VALID:frontmatter_invalid")]
    assert mine, findings
    assert any(one["location"]["path"].endswith("S-1.01.md") for one in mine), mine
    assert any("direct" in one["title"] for one in mine), mine
    assert all(one["owner"] == "story-writer" for one in mine), mine

    chosen = next(one for one in PL.stories_of(root, "c-1")
                  if one["id"] == "S-1.01")
    story_passed, story_findings, story_failures, _ = gate_plan._evaluate_story(
        root, "c-1", chosen, {"workflow": "feature"})
    assert not story_passed, story_findings
    assert any("direct" in str(one) for one in story_failures), story_failures
    assert any(one["key"].startswith("P-VALID:frontmatter_invalid")
               and one["location"]["path"].endswith("S-1.01.md")
               and one["owner"] == "story-writer"
               for one in story_findings), story_findings

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), "validate", "--json", ".factory/stories/E-1/S-1.01.md"],
        stdout=out, stderr=err, stdin_tty=True,
    )
    payload = json.loads(out.getvalue())
    assert code == 1 and payload["ok"] is False, (payload, err.getvalue())
    assert any(p["code"] == "frontmatter_invalid" and "direct" in p["message"]
               for p in payload["problems"]), payload


def test_the_flush_refuses_a_changed_story_of_an_unknown_method(tmp_path):
    """ORCH-688, the flush: the one home's reader reads at the flush too --
    ``state/commits.py`` asks ``check_paths`` (references off) of every
    changed file -- so a changed story whose ``impl_method`` names no method
    of its kind's stage agent is refused and named; the same story with the
    key empty is committed; and a story committed before the word was
    written into it by hand is not asked again by the flush, the flush
    judging changed files alone -- a clean tree is the plan gate's case,
    which the test above holds. Red with the reader's call out of
    ``check_text`` (the table's row)."""
    root = make_project(tmp_path / "m")
    state = root / ".factory"
    (state / "stories" / "E-9").mkdir(parents=True)
    # The contract the story names exists, so only the method key can speak.
    contract = state / "specs" / "product" / "contracts" / "2.03" / "BC-2.03.007.md"
    contract.parent.mkdir(parents=True)
    contract.write_text(fixture("valid_contract.md"), encoding="utf-8")

    def with_key(value: str) -> str:
        return fixture("valid_story.md").replace(
            "criticality: high\n", f"criticality: high\nimpl_method: {value}\n", 1
        )

    story = state / "stories" / "E-9" / "S-9.01.md"
    story.write_text(fixture("valid_story.md"), encoding="utf-8")
    first = commits.flush(root, "the test's flush")
    assert first["ok"] is True and first["state"] == "committed", first

    # the story's file changed by hand to carry an invented key
    story.write_text(with_key("direct"), encoding="utf-8")
    refused = commits.flush(root, "the test's flush")
    assert refused["ok"] is False and refused["state"] == "partial", refused
    assert refused["error"].startswith(
        "nothing committed; every changed file was refused; "
        + STORY_REL
        + ": frontmatter_invalid: impl_method `direct` is no method of the implementer"
    ), refused
    mine = [one for one in refused["rejected"] if one["path"] == STORY_REL]
    assert mine, refused
    assert any("frontmatter_invalid" in problem and "direct" in problem
               for one in mine for problem in one["problems"]), refused

    # the same story with the key empty is committed: the key emptied, not
    # dropped, so the file differs from its committed self and rides out
    story.write_text(with_key(""), encoding="utf-8")
    committed = commits.flush(root, "the test's flush")
    assert committed["ok"] is True and committed["state"] == "committed", committed
    assert "stories/E-9/S-9.01.md" in committed["files"], committed

    # a story committed before the word was written into it by hand: the
    # tree stands clean, the flush does not judge it again, the plan gate
    # does (the test above holds that half)
    story.write_text(with_key("direct"), encoding="utf-8")
    for argv in (["add", "-A"], ["commit", "-qm", "the hand write"]):
        subprocess.run(["git", "-C", str(state), "-c", "core.hooksPath=/dev/null", *argv],
                       check=True, capture_output=True)
    again = commits.flush(root, "the test's flush")
    assert again["ok"] is True and again["state"] == "clean", again
