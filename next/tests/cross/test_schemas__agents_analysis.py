"""X3: the shipped ``module-map-data`` schema against the Result section of
``methods/ingest-broad.md`` (promise P26, wave-2/ORDER.md section 6; need
N4 of the unit plan).

Every ``required`` name of the shipped schema -- at the root and in the
module item -- is named in backticks in the method's Result, so a step that
fills ``data`` from the method's words meets the schema the scripts check.

Skips, decided by what the provider provides, while ``schemas`` is not on
the stack: the schema file is not shipped yet.
"""

from __future__ import annotations

import json

import pytest

from tests.hooks.runner_helpers import PLUGIN
from tests.lint.test_agent_files import section

SCHEMA = PLUGIN / "schemas" / "module-map-data.schema.json"
METHOD = PLUGIN / "methods" / "ingest-broad.md"

pytestmark = pytest.mark.skipif(
    not SCHEMA.is_file(),
    reason="schemas is not on the stack: module-map-data.schema.json is not "
    "shipped yet (promise P26, need N4 of widen/wave-2/agents-analysis.md)",
)


def _required_names() -> list[str]:
    """The required names of the schema: the root's, and the module item's.
    A ``$ref`` item is resolved into the schema's own definitions, so the
    check cannot pass vacuously through an indirect item."""
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))

    def resolve(node, depth=0):
        if depth > 8 or not isinstance(node, dict):
            return {}
        ref = node.get("$ref")
        if isinstance(ref, str) and ref.startswith("#/"):
            target = schema
            for part in ref[2:].split("/"):
                target = target.get(part, {}) if isinstance(target, dict) else {}
            return resolve(target, depth + 1)
        return node

    names = list(resolve(schema).get("required", []))
    modules = resolve(schema).get("properties", {}).get("modules", {})
    modules = resolve(modules) if isinstance(modules, dict) else {}
    item = modules.get("items", {}) if isinstance(modules, dict) else {}
    item = resolve(item) if isinstance(item, dict) else {}
    item_required = item.get("required", []) if isinstance(item, dict) else []
    assert item_required, "the schema's modules item carries no required names to check"
    names.extend(item_required)
    return names


def test_x3_result_names_every_required_field():
    """Each required name of the shipped schema is in backticks in the
    method's ## Result; renaming one is the failure the promise fears."""
    text = METHOD.read_text(encoding="utf-8")
    result = section(text, "## Result")
    assert "`modules`" in result
    missing = [name for name in _required_names() if f"`{name}`" not in result]
    assert missing == [], f"methods/ingest-broad.md ## Result does not name {missing}"
