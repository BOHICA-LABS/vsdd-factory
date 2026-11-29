"""P3/P26 cross test (plan widen/wave-2/gate-plan.md 4): ``FR.read_delta``
holds the nine keys and their types, and the shipped ``delta-data`` schema
(the schemas unit's) agrees with it fixture by fixture."""

import json
from pathlib import Path

import pytest

from tests.unit import gate_plan_project as gp
from vsdd.gates import feature_route as FR

NEXT = Path(__file__).resolve().parents[2]
DELTA_FIXTURES = NEXT / "tests" / "unit" / "fixtures" / "schemas" / "delta-data"


def test_nine_keys_and_types():
    """5.4: exactly the nine keys; the lists capped at 200 strings of 1 to
    120 characters; ``files_estimate`` an integer from 0."""
    good = {
        "intent": "enhancement", "severity": "high",
        "contracts_changed": ["BC-1.01.001"], "contracts_added": [],
        "modules": ["app"], "critical_modules": ["app"],
        "ui": False, "cross_repo": [], "files_estimate": 3,
    }
    with gp.surveys_installed():
        assert FR.read_delta(json.dumps(good)) == good
        with pytest.raises(FR._Grammar) as missing:
            good.pop("ui")
            FR.read_delta(json.dumps(good))
        assert "nine keys" in "; ".join(missing.value.problems)
        good["ui"] = False
        good["surprise"] = 1
        with pytest.raises(FR._Grammar):
            FR.read_delta(json.dumps(good))
        many = dict(good, modules=[f"m{n}" for n in range(201)])
        with pytest.raises(FR._Grammar) as cap:
            FR.read_delta(json.dumps(many))
        assert any("at most 200" in one for one in cap.value.problems)


def test_delta_data_schema_agrees_with_the_grammar():
    """P26: every ``valid`` delta-data fixture the schemas unit ships passes
    ``read_delta``'s grammar, and every ``invalid`` one fails it — once the
    schemas unit is on the stack and its fixtures are there. Skipped, not
    silent, while the fixtures are not on the tree yet."""
    if not DELTA_FIXTURES.is_dir():
        pytest.skip("the schemas unit's delta-data fixtures are not on this stack")
    registry = json.loads((NEXT / "plugins" / "vsdd-factory" / "schemas" /
                           "delta-data.schema.json").read_text(encoding="utf-8"))
    assert "intent" in registry["properties"]
    assert set(registry["required"]) == {
        "intent", "severity", "contracts_changed", "contracts_added",
        "modules", "critical_modules", "ui", "cross_repo", "files_estimate",
    }
    with gp.surveys_installed():
        for path in sorted(DELTA_FIXTURES.glob("valid_*.json")):
            FR.read_delta(path.read_text(encoding="utf-8"))
        # and every invalid fixture fails the grammar (WR-gate-plan-19):
        # the schemas unit's refusal and the grammar's agree
        for path in sorted(DELTA_FIXTURES.glob("invalid_*.json")):
            with pytest.raises(ValueError) as excinfo:
                FR.read_delta(path.read_text(encoding="utf-8"))
            assert getattr(excinfo.value, "problems", None), path
