"""The sweep-data schema against the methods that return it (need N3 of
``rewrite/plans/widen/wave-2/agents-reviewers.md``; promise P26 of
``rewrite/plans/widen/wave-2/ORDER.md`` section 6).

x3: every property of ``sweep-data`` is in backticks in the ``## Result`` of
each of the four methods that return sweep data in a maintenance sweep
(``pattern-sweep``, ``review-scenarios``, ``ui-review``,
``security-review``), and the schema requires all three properties on every
path (P26: ``sweep-data`` (``sweep``, ``findings``, ``fixable``)). The
methods' file is the unit's; the schema is ``schemas``'. When the schema is
not on this tree the file skips, the reason naming the unit and the
promise."""

from __future__ import annotations

import json

import pytest

from tests.lint import test_agent_files as af
from tests.lint import test_agents_reviewers_files as unit

PLUGIN = af.PLUGIN
SCHEMA = PLUGIN / "schemas" / "sweep-data.schema.json"


def _provider_absent() -> str:
    if not SCHEMA.exists():
        return "schemas P26 (wave-2): the sweep-data schema is not on this tree"
    return ""


_ABSENT = _provider_absent()
pytestmark = pytest.mark.skipif(bool(_ABSENT), reason=_ABSENT or "schemas P26")


def _sweep_field_problems(methods: dict) -> list[str]:
    """The one sweep-field check both x3 tests run: every property of
    sweep-data is in backticks in the ## Result of each sweep method
    (finding WR-agents-reviewers-8)."""
    problems = []
    for name in unit.SWEEP_METHODS:
        result = af.section(methods[name], "## Result")
        for field in ("sweep", "findings", "fixable"):
            if f"`{field}`" not in result:
                problems.append(f"methods/{name}.md: ## Result does not name `{field}`")
    return problems


def test_sweep_data_requires_its_three_properties():
    data = json.loads(SCHEMA.read_text(encoding="utf-8"))
    assert data.get("required") == ["sweep", "findings", "fixable"], data.get("required")
    assert set(data.get("properties", {})) == {"sweep", "findings", "fixable"}


def test_each_sweep_method_names_the_properties():
    problems = _sweep_field_problems(unit._method_texts())
    assert problems == []


def test_a_method_without_the_sentence_is_named():
    """The check is loud: a Result stripped of the sweep-data sentence is
    reported by the method's name, by the one check both tests run (the
    break of the unit's t-row x3)."""
    methods = unit._method_texts()
    assert _sweep_field_problems(methods) == []
    stripped = dict(methods)
    stripped["review-scenarios"] = methods["review-scenarios"].replace(unit.R9, "").rstrip() + "\n"
    assert unit.R9 not in stripped["review-scenarios"]
    problems = _sweep_field_problems(stripped)
    assert problems, "the stripped Result passed, the check would be silent"
    assert problems[0].startswith("methods/review-scenarios.md")
