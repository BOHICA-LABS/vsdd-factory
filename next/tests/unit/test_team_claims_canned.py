"""The node harness's table of the five team keys, held to the schemas
(finding ORCH-250).

The harness (``tests/workflows/harness.mjs``) fills a canned answer with
``TEAM_EMPTY_KEYS`` where the step's schema requires the key and the answer
does not set it — the way the unit's own fix passes gave the keys by hand to
the four scenario modules that stood on its base. This test holds that table
to the shipped schemas: every key of the table is a required property of
survey.schema.json or checkpoint-result.schema.json whose description says
it is empty or null with team use off, the empty value validates against the
property, the fill is the table's only reader, and every required property
of the two schemas that the scenario modules of the landed workflows do not
set is in the table — so the next schema hunk that adds a required key
without an empty form shows at its own unit, in this test. Standard library
only.

The break row ``tc-canned-table-empty`` empties the table and fails the node
line of a landed workflow.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from vsdd.schema import validate

NEXT = Path(__file__).resolve().parents[2]
HARNESS = NEXT / "tests" / "workflows" / "harness.mjs"
SCENARIOS = sorted((NEXT / "tests" / "workflows").glob("*_scenario.mjs"))
SCHEMAS = (
    NEXT / "plugins" / "vsdd-factory" / "schemas" / "survey.schema.json",
    NEXT / "plugins" / "vsdd-factory" / "schemas" / "checkpoint-result.schema.json",
)


def _table() -> dict:
    """The harness's ``TEAM_EMPTY_KEYS``, read by its exact layout: one
    ``key: value`` line a key, the value ``[]`` or ``null``."""
    text = HARNESS.read_text(encoding="utf-8")
    block = re.search(r"^export const TEAM_EMPTY_KEYS = \{\n(.*?)^\}", text, re.S | re.M)
    assert block, "harness.mjs lost the TEAM_EMPTY_KEYS table (ORCH-250)"
    rows = re.findall(r"^  (\w+): (null|\[\]),?$", block.group(1), re.M)
    assert rows, "the TEAM_EMPTY_KEYS table has no readable rows"
    assert len(rows) == len(dict(rows)), "a key stands twice in the table"
    return {key: (None if value == "null" else []) for key, value in rows}


def _required() -> dict:
    """Every required property of the two schemas: name -> (schema, property)."""
    out = {}
    for path in SCHEMAS:
        schema = json.loads(path.read_text(encoding="utf-8"))
        for name in schema.get("required", []):
            assert name in schema.get("properties", {}), (path.name, name)
            out.setdefault(name, (path.name, schema["properties"][name]))
    return out


def test_the_table_is_the_empty_five_of_the_schemas():
    """Every key of the table is a required property of one of the two
    schemas, described as empty or null with team use off, and the empty
    value validates against the property."""
    table = _table()
    assert table == {"elsewhere": [], "hand_commits": [], "sync": None,
                     "not_pushed": [], "uncommitted": []}
    required = _required()
    for key, empty in table.items():
        assert key in required, f"{key} is required by neither schema"
        _home, prop = required[key]
        description = str(prop.get("description", "")).lower()
        assert "team use" in description and "off" in description, (key, description)
        assert "empty" in description or "null" in description, (key, description)
        assert validate(empty, prop) == [], (key, empty, validate(empty, prop))


def test_the_fill_reads_the_table_once():
    """The fill is the table's only reader: the harness gives a canned
    answer a key of the table where the schema requires it and the answer
    does not set it — a scenario that sets one of the five keeps its
    value, and nothing else is ever filled."""
    text = HARNESS.read_text(encoding="utf-8")
    assert len(re.findall(r"\bTEAM_EMPTY_KEYS\b", text)) == 2  # export, the fill
    fill = re.search(
        r"for \(const \[key, empty\] of Object\.entries\(TEAM_EMPTY_KEYS\)\) \{\n"
        r"        if \(\(agentOpts\.schema\.required \|\| \[\]\)\.includes\(key\) "
        r"&& !\(key in answer\)\) \{",
        text,
    )
    assert fill, "harness.mjs's fill no longer reads TEAM_EMPTY_KEYS as written"


def test_every_unset_required_key_of_the_scenarios_is_in_the_table():
    """Every required property of the two schemas that the scenario modules
    of the landed workflows do not set is a key of the table — so a schema
    hunk that adds a required key shows here, at its own unit, before it
    turns the node line red."""
    table = _table()
    texts = "".join(path.read_text(encoding="utf-8") for path in SCENARIOS)
    assert SCENARIOS, "no scenario module: the scan is vacuous"
    unset = set()
    for name in _required():
        pattern = r"[{[(\s,]\s*" + re.escape(name) + r"\s*:"
        if not (re.search(pattern, texts) or re.search(r'"' + re.escape(name) + r'"\s*:', texts)):
            unset.add(name)
    assert unset <= set(table), unset
