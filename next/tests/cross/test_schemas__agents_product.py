"""The shipped ``score-data`` schema against the Result section of
``methods/score-ideas.md`` (promise P26, wave-2/ORDER.md section 6; need N7
of the unit plan).

Every ``required`` name of the shipped schema -- at the root and in the
score item -- is named in backticks in the method's Result, so a step that
fills ``data`` from the method's words meets the schema the scripts check;
and ``value`` is the schema's number, a word the method's `Steps` pins too
(D12: 10 best on every dimension).

The provider is ``schemas`` (state group): while the shipped schema file is
not on the tree, the file skips, the reason naming the unit and the promise
(schemas P26).
"""

from __future__ import annotations

import json

import pytest

from tests.hooks.runner_helpers import PLUGIN
from tests.lint.test_agent_files import section

SCHEMA = PLUGIN / "schemas" / "score-data.schema.json"
METHOD = PLUGIN / "methods" / "score-ideas.md"

pytestmark = pytest.mark.skipif(
    not SCHEMA.is_file(),
    reason="schemas P26: the shipped score-data schema is not on this tree",
)


def _required_names() -> list[str]:
    """The required names of the schema: the root's, and the score item's."""
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    names = list(schema.get("required", []))
    item = schema.get("properties", {}).get("scores", {}).get("items", {})
    names.extend(item.get("required", []))
    assert names, "the schema carries no required names to check"
    return names


def test_result_names_every_required_field():
    """Each required name of the shipped schema is in backticks in the
    method's ## Result; renaming one is the failure the promise fears."""
    text = METHOD.read_text(encoding="utf-8")
    result = section(text, "## Result")
    missing = [name for name in _required_names() if f"`{name}`" not in result]
    assert missing == [], f"methods/score-ideas.md ## Result does not name {missing}"


def test_value_is_the_schemas_number():
    """The method words and the schema type agree: `value` a number from 1
    to 10, 10 best."""
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    value = schema["properties"]["scores"]["items"]["properties"]["value"]
    assert value["type"] == "number"
    assert value["minimum"] == 1 and value["maximum"] == 10
    text = METHOD.read_text(encoding="utf-8")
    assert "`value` a number from 1 to 10" in text
