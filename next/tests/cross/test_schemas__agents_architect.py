"""X1 cross test: the ``delta-data`` and ``outline-data`` schemas against
the methods that promise them (promise P26; plan
``rewrite/plans/widen/wave-2/agents-architect.md`` section 7).

Checked here, both sides of the shipped pair: every required name of each
shipped schema sits in the owning method's ``## Result`` in backticks -- in
the data clause itself, where the method promises its data fields -- and
every property of the schema is named there too -- so a renamed field fails
from either side, as the required name goes missing and the renamed token is
named by the method but carried by no property. The method may name more
besides (a fix step's ``resolutions``): the clause is the method's promise,
not a closed set. The schemas are the ``schemas`` unit's files; the methods
are this unit's. When the provider is not on the tree the file skips, the
reason naming the unit and the promise.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

#: The promise: the shipped schema, its owning method, and the field the
#: break renames.
PROMISES = (
    ("delta-data", "delta-analysis", "ui"),
    ("outline-data", "decompose", "epics"),
)


def _provider_absent() -> str:
    for schema_name, _method, _field in PROMISES:
        if not (PLUGIN / "schemas" / f"{schema_name}.schema.json").is_file():
            return "schemas P26"
    return ""


_ABSENT = _provider_absent()
pytestmark = pytest.mark.skipif(
    bool(_ABSENT),
    reason=f"{_ABSENT or 'schemas P26'}: the provider of the cross promise is not on this tree",
)


def _schema(name: str) -> dict:
    return json.loads((PLUGIN / "schemas" / f"{name}.schema.json").read_text(encoding="utf-8"))


def _method(name: str) -> str:
    return (PLUGIN / "methods" / f"{name}.md").read_text(encoding="utf-8")


def _section(text: str, heading: str) -> str:
    part = text.split(heading, 1)
    if len(part) != 2:
        return ""
    return part[1].split("\n## ", 1)[0]


def _named_fields(text: str) -> list[str]:
    import re

    return re.findall(r"`([a-z_]+)`", text)


def _data_clause(method_text: str) -> str:
    """The ``## Result``'s data clause: from ``data`` holds to the stop
    sentence, where the method names its own fields."""
    result = _section(method_text, "## Result")
    start = result.find("`data` holds")
    end = result.find("On a stop", start)
    return result[start:end if end > start else len(result)]


def schema_method_problems(schema_name: str, method_text: str) -> list[str]:
    """X1 as one predicate (WR-agents-architect-7, part 8), shared by the
    guard and the break: every required name of the shipped schema sits in
    the data clause of the method's ``## Result``, where the method promises
    its data fields; and every property of the schema is named in the
    ``## Result`` too. Two judges over two checks, each held by a test of
    its own: renaming a field fails the data-clause judge, and a property
    the method never names fails the property judge. (A ``## Result``
    lacks-judge would be implied by the data-clause judge -- the clause is
    a part of the section -- and is not repeated: WR-lint-first-16.)"""
    schema = _schema(schema_name)
    required = schema.get("required", [])
    assert required, f"{schema_name} carries no required names: the check is vacuous"
    properties = set(schema.get("properties", {}))
    result = _section(method_text, "## Result")
    named = set(_named_fields(result))
    clause = _data_clause(method_text)
    problems = []
    for field in required:
        if f"`{field}`" not in clause:
            problems.append(f"{schema_name}: the data clause lacks `{field}`")
    for missing in sorted(properties - named):
        problems.append(f"{schema_name}: the ## Result names no `{missing}`")
    return problems


def test_schemas_and_methods_agree():
    for schema_name, method_name, _field in PROMISES:
        problems = schema_method_problems(schema_name, _method(method_name))
        assert not problems, problems


def test_a_renamed_field_is_named():
    """The break of X1: `ui` renamed in the method is named by the shared
    predicate through the data clause; every problem it raises names the
    field."""
    schema_name, method_name, field = PROMISES[0]
    broken = _method(method_name).replace("`ui`", "`interface`")
    assert "`ui`" not in broken
    problems = schema_method_problems(schema_name, broken)
    assert problems, "the rename passed vacuously"
    assert all(f"`{field}`" in p for p in problems), problems


def test_a_required_name_outside_the_data_clause_is_named():
    """Loudness (WR-agents-architect-7): `ui` moved out of the data clause
    into a sentence after the clause's stop, still in ## Result -- the
    required-name judge passes (the name is named in ## Result) and the
    data-clause judge names the clause that lost it. Gutting the clause
    check fails this test alone."""
    schema_name, method_name, field = PROMISES[0]
    stop = 'empty (`[]`, `""`).'
    moved = _method(method_name).replace("`ui`, ", "").replace(
        stop, stop + " Mentioned late: `ui`.")
    assert "`ui`" in moved and "Mentioned late: `ui`." in moved
    problems = schema_method_problems(schema_name, moved)
    assert any(f"the data clause lacks `{field}`" in p for p in problems), problems


def test_an_optional_property_the_result_never_names_is_named():
    """Loudness (WR-agents-architect-7): the schema gains an optional
    property the method's ## Result does not name -- the property judge
    names it. The judge is its own: gutting the property loop fails this
    test alone."""
    import unittest.mock

    schema_name, method_name, _field = PROMISES[0]
    schema = _schema(schema_name)
    widened = dict(schema)
    widened["properties"] = dict(schema.get("properties", {}))
    widened["properties"]["extra-field"] = {"type": "string"}
    original = _schema

    def patched(name, _widened=widened, _original=original):
        return _widened if name == schema_name else _original(name)

    with unittest.mock.patch(f"{__name__}._schema", patched):
        problems = schema_method_problems(schema_name, _method(method_name))
    assert any("the ## Result names no `extra-field`" in p for p in problems), problems
