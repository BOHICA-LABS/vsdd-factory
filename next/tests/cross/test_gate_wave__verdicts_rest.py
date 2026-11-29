"""P20 (RG) through both units' real entry points: the wave gate's
``review_rounds`` consumed by the verdict's measured rows. First runs on a
stack that holds ``gate-wave`` below ``verdicts-rest``; skips when the
provider is not there."""

import subprocess

import pytest

from tests.unit import story_ready
from vsdd.state import runs, verdicts


def _git(root, *args: str) -> str:
    proc = subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True)
    return proc.stdout.strip()


def _provider():
    try:
        from vsdd.gates import gate_wave
    except ImportError:
        return None
    return gate_wave if hasattr(gate_wave, "review_rounds") else None


def _walled_finding():
    return {
        "key": "wave:integration:open", "title": "t", "severity": "high",
        "category": "integration", "scope": "integration", "owner": "implementer",
        "location": {"path": "src/x.py"}, "spec_ref": "BC-1", "repro": "",
        "observed": "o", "expected": "e",
    }


def test_real_rounds_drive_the_wave_verdict(tmp_path):
    """A real round entry read by ``review_rounds`` drives
    ``verdict(root, wave, workflow="wave")``: a passed round with the row's
    review records converges; the failed round's findings ride the pass."""
    provider = _provider()
    if provider is None:
        pytest.skip("gate-wave is not on this stack yet")
    from vsdd.state import cycles

    root = story_ready.make_project(tmp_path)
    run = runs.run_open(root, workflow="wave", cycle="c-1", session="sess", subject="W-01")
    cycles.closure_update(
        root, "c-1", "wave", "W-01",
        lambda record: (record.setdefault("stages", {})).update(
            {
                "gate-r1": {
                    "run": run["id"], "round": 1, "sha": "", "state": "failed",
                    "findings": [_walled_finding()],
                    "needs": {"security": False, "ui": False},
                    "batches": 0, "holdout": {"seed": "", "contracts": {}},
                },
                "gate-r2": {
                    "run": run["id"], "round": 2, "sha": "", "state": "done",
                    "findings": [],
                    "needs": {"security": False, "ui": False},
                    "batches": 0, "holdout": {"seed": "", "contracts": {}},
                },
            }
        ),
    )
    rounds = provider.review_rounds(root, "W-01")
    assert [entry["round"] for entry in rounds] == [1, 2]
    assert rounds[0]["passed"] is False and rounds[1]["passed"] is True
    assert rounds[0]["findings"] == [_walled_finding()]

    # The verdict reads the same rounds through its ROUND_SOURCES row: the
    # failed round's pass rides the round's findings (R7), while the passed
    # round needs the row's review records to be ok, and none is stored yet.
    rebuilt = verdicts.rebuilt(root, "W-01", workflow="wave")
    assert rebuilt["verdict"]["outcome"] == "failed"
    passes = rebuilt["loops"][0]["input"]["passes"]
    assert passes[0]["review"]["ok"] is True
    assert passes[0]["review"]["findings"] == [_walled_finding()]
    assert passes[1]["review"]["ok"] is False
    assert rebuilt["problems"] == []

    # A stored review record of the row's first method makes the done round's
    # pass ok; when it checks the failed round's finding resolved, the verdict
    # converges (r32).
    from tests.unit import verdicts_rest_fixtures as support

    support.store_pass(
        root, run["id"], "", "W-01", workflow="wave", method="review-wave",
        agent_type="vsdd-factory:adversary", name="review-a-l1-p2", pass_=2,
        checks=[{"key": "wave:integration:open", "outcome": "resolved"}],
        coverage=[{"item": "", "state": "checked", "note": ""}],
    )
    rebuilt = verdicts.rebuilt(root, "W-01", workflow="wave")
    assert rebuilt["verdict"]["outcome"] == "converged"
    assert rebuilt["verdict"]["reason"] == "clean"
    assert rebuilt["loops"][0]["input"]["passes"][1]["review"]["ok"] is True
