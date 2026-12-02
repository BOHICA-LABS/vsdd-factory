"""The hub-state seam (RX P8; plan wf-feature.md 4, N3; ORDER.md 9.7):
``survey feature`` refuses ``--repo`` at a hub (M9) and in a single project
(M1), each a dispatcher refusal — exit 2, and with ``--json`` the survey's
failure object, ``ok`` false, the M-text in ``error`` — and the script
relays the refusal as the run's: ``blocked``, the M-text in its summary,
``next`` as the answer gave it, and one clerk step and no other.

Skips, naming the unit and the promise, until ``tests/unit/hub_project.py``
(the hub with the members ``api`` and ``web``) is on the tree.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
SCENARIO = NEXT / "tests" / "workflows" / "feature_scenario.mjs"
M1 = "--repo api: this project is not a hub"
M9 = "survey feature runs once at the hub: run it without --repo"


def _skip_reason() -> str:
    return (
        "hub-state is not on this tree yet: the promise (ORDER.md 6.1 row 6, RX P8, "
        "9.7) is that survey feature refuses --repo at a hub with M9 and in a single "
        "project with M1, and hub-state builds tests/unit/hub_project.py"
    )


def _survey_refusal(root, key, home) -> dict:
    from tests.unit.story_ready import run_vsdd

    environ = {"VSDD_CALLER": key, "HOME": str(home)}
    code, out, err = run_vsdd(root, "survey", "feature", "--repo", "api",
                              "--wait", "540", "--json", environ=environ)
    assert code == 2, f"the refusal is the dispatcher's, exit 2: {code} {out[:300]} {err[:200]}"
    answer = json.loads(out)
    assert answer["ok"] is False, answer
    return answer


def _dump_refused(tmp_path: Path, answer: dict) -> dict:
    answers = tmp_path / "refused.json"
    answers.write_text(json.dumps({"survey": answer}), encoding="utf-8")
    proc = subprocess.run(
        ["node", str(SCENARIO), "dump", "refused", str(answers)],
        capture_output=True, text=True, timeout=300, cwd=NEXT,
    )
    assert proc.returncode == 0, f"the dump failed:\n{proc.stdout[-800:]}\n{proc.stderr[-800:]}"
    return json.loads(proc.stdout)


def _assert_relayed(dumped: dict, answer: dict, m_text: str) -> None:
    result = dumped["result"]
    assert result["status"] == "blocked", result["summary"]
    assert m_text in result["summary"], result["summary"]
    assert result["next"] == answer.get("next"), result
    steps = [one for one in dumped["calls"] if (one["result"] or {}).get("step")]
    assert steps == [], "no step ran on a refused survey"
    clerks = [one for one in dumped["calls"] if one["agent_type"] == "vsdd-factory:clerk"]
    assert clerks and all("survey feature" in (one["prompt"] or "").split("\n")[-1]
                          for one in clerks), "the survey relay alone ran"


def test_single_project_refuses_repo_with_m1(tmp_path: Path) -> None:
    if not (NEXT / "tests" / "unit" / "hub_project.py").is_file():
        pytest.skip(_skip_reason())
    from tests.unit import hub_project
    from tests.unit.survey_plan_project import caller_key

    root = hub_project.single(tmp_path)
    key = caller_key(root, session="sess-hub-feature")
    answer = _survey_refusal(root, key, tmp_path)
    assert answer["error"] == M1, answer
    _assert_relayed(_dump_refused(tmp_path, answer), answer, M1)


def test_hub_refuses_repo_with_m9(tmp_path: Path) -> None:
    if not (NEXT / "tests" / "unit" / "hub_project.py").is_file():
        pytest.skip(_skip_reason())
    from tests.unit import hub_project
    from tests.unit.survey_plan_project import caller_key

    root = hub_project.hub(tmp_path)
    key = caller_key(root, session="sess-hub-feature")
    answer = _survey_refusal(root, key, tmp_path)
    assert answer["error"] == M9, answer
    _assert_relayed(_dump_refused(tmp_path, answer), answer, M9)
