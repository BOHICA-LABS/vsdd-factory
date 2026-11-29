"""Cross test: ``schemas`` provides, ``agents-support`` consumes (promise P26
of wave-2 ORDER.md section 6.1; the plan's ``X::sweep_fields``).

The provider's entry point is the shipped schema
``plugins/vsdd-factory/schemas/sweep-data.schema.json``: ``sweep`` (a string),
``findings`` (an array of ``finding.schema.json``), ``fixable`` (an array of
strings), every property required. The consumer's entry point is the shipped
method file ``plugins/vsdd-factory/methods/docs-drift.md``, whose ``## Result``
names each property and each required name in backticks. The test first runs
once both units are on a stack; it never skips, so a missing schema is a
failure, not a silence.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

SCHEMA = PLUGIN / "schemas" / "sweep-data.schema.json"
METHOD = PLUGIN / "methods" / "docs-drift.md"

BACKTICK_RE = re.compile(r"`[^`]+`")


def _result(method_text: str) -> str:
    """The text of the method's ## Result, to the next heading."""
    part = method_text.split("\n## Result", 1)
    if len(part) != 2:
        return ""
    return part[1].split("\n## ", 1)[0]


def _result_problems(schema: dict, result_text: str) -> list:
    """The schema's properties and required names the Result text does not
    name in backticks."""
    return [
        name
        for name in sorted(set(schema["properties"]) | set(schema.get("required", [])))
        if f"`{name}`" not in result_text
    ]


class SweepFieldsAgree(unittest.TestCase):
    """X::sweep_fields: the shipped schema and the shipped method agree."""

    def test_the_shipped_schema_types_the_three_fields_every_one_required(self):
        self.assertTrue(SCHEMA.is_file(), f"{SCHEMA} is not shipped: the provider unit is not on the stack")
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        self.assertEqual(
            sorted(schema.get("required", [])),
            ["findings", "fixable", "sweep"],
            "every property of sweep-data is required (promise P26)",
        )
        properties = schema["properties"]
        self.assertEqual(sorted(properties), ["findings", "fixable", "sweep"])
        self.assertEqual(properties["sweep"].get("type"), "string")
        self.assertEqual(properties["findings"].get("type"), "array")
        self.assertEqual(properties["fixable"].get("type"), "array")
        items = properties["findings"].get("items", {})
        self.assertEqual(
            items.get("$ref", "").split("/")[-1],
            "finding.schema.json",
            "findings is an array of the finding schema",
        )
        self.assertEqual(
            properties["fixable"].get("items", {}).get("type"),
            "string",
            "fixable is an array of keys",
        )

    def test_the_method_result_names_each_property_and_required_name(self):
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        method = METHOD.read_text(encoding="utf-8")
        problems = _result_problems(schema, _result(method))
        self.assertEqual(problems, [], "the ## Result must name each field of the given schema in backticks")

    def test_break_renaming_fixable_in_the_method_is_reported(self):
        # Break (plan section 7): rename `fixable` in the method -- the same
        # check must fail loudly on the scratched ## Result.
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        method = METHOD.read_text(encoding="utf-8")
        broken = method.replace("`fixable`", "`fixable_keys`")
        self.assertNotIn("`fixable`", broken)
        result = _result(broken)
        self.assertNotIn("`fixable`", result, "the scratch copy renamed the field")
        self.assertIn("`fixable_keys`", result)
        self.assertIn("fixable", _result_problems(schema, result))


if __name__ == "__main__":
    unittest.main()
