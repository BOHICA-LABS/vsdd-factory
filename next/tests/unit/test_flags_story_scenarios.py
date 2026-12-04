"""The canned story units of the workflow scenario modules (ORCH-202).

flags-story makes ``review_items`` a required key of
``story-unit.schema.json`` (F-ITEMS); a scenario module that lands beside the
unit and builds its own canned story unit must carry every required key, or
the node suites of its workflow fail with ``missing required property``. This
test is the one place that is felt first: it validates every canned story
unit of every ``*_scenario.mjs`` under ``next/tests/workflows`` — the modules
found by a walk of the folder, not by a list of names, so a module that lands
later (such as wf-maintain's) is read the day it stands there — against the
shipped schema with the product's own validator, and its failure names the
module.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
WORKFLOWS = NEXT / "tests" / "workflows"

#: The unit extractor: one process per module. It reads the module's exports
#: and builds the canned story unit of every exported factory (a factory's
#: body spreads ``...extra`` over a literal; its story unit is the object
#: with the story unit's keys). Plain objects are not read: the canned unit
#: of a module is what its factory builds.
EXTRACT = """
import { pathToFileURL } from 'node:url'
const file = process.env.SCENARIO_MODULE
const mod = await import(pathToFileURL(file).href)
// The arguments a canned-unit factory takes, from its parameters' names: the
// id is a story id, a list of keys (fixes) is empty, every other parameter
// is the empty overlay.
const argsFor = (source) => {
  const open = source.indexOf('(')
  const close = source.indexOf(')', open)
  if (open < 0 || close < 0) return []
  const names = source.slice(open + 1, close).split(',').map((one) => one.trim())
  if (names.some((one) => !one)) return []
  const taken = names.map((one) => one.split('=')[0].trim())
  return taken.map((name) => (name === 'id' ? 'S-1.01' : name.endsWith('s') ? [] : {}))
}
const out = []
for (const name of Object.getOwnPropertyNames(mod)) {
  const value = mod[name]
  if (typeof value !== 'function') continue
  const source = Function.prototype.toString.call(value)
  if (!source.includes('...extra')) continue
  let built = null
  try {
    const one = value(...argsFor(source))
    if (one && typeof one === 'object' && 'position' in one) built = one
  } catch {}
  if (built && typeof built.id === 'string' && built.id &&
      'position' in built && 'worktree' in built && Array.isArray(built.acs)) {
    out.push({ by: name, unit: built })
  }
}
process.stdout.write(JSON.stringify(out))
"""


def _canned_story_units(folder=WORKFLOWS):
    """Every scenario module's canned story units: ``(module, [{by, unit}])``
    for each ``*_scenario.mjs`` of ``folder``, yielded in the walk's order."""
    modules = sorted(folder.glob("*_scenario.mjs"))
    assert modules, "no scenario modules under the folder"
    for module in modules:
        # the module travels in an environment variable: as argv[1] it would
        # satisfy the module's own is-main check and run its dump form
        done = subprocess.run(
            ["node", "--input-type=module", "-e", EXTRACT],
            capture_output=True, text=True, timeout=120,
            env={**os.environ, "SCENARIO_MODULE": str(module)},
        )
        assert done.returncode == 0, f"{module.name}: node failed:\n{done.stderr[-2000:]}"
        rows = json.loads(done.stdout)
        if not rows and "tests_agent:" in module.read_text(encoding="utf-8") \
                and "review_rules:" in module.read_text(encoding="utf-8"):
            # WR-flags-story-r3-C1-1: the module holds a story-unit literal
            # the extractor found nothing of — it builds its unit a way the
            # walk does not read (a plain exported object, or a factory
            # without the spread). Named here, not felt first in the node
            # suite of its own workflow.
            raise AssertionError(
                f"{module.name}: holds a story-unit literal, but the extractor "
                "found no canned unit of it (a plain exported object, or a "
                "factory without the spread?): the walk cannot vouch for it"
            )
        if rows:
            yield module.name, rows


def test_scenario_story_units_match_schema():
    """ORCH-202: every canned story unit of every scenario module is valid
    against the shipped story-unit.schema.json, and at least the modules
    that build story units contribute one (today story_scenario, whose unit
    wave_scenario re-exports, feature_scenario and verify_scenario)."""
    from vsdd.schema import validate
    from vsdd.state.store import schema_of

    schema = schema_of("story-unit")
    checked = 0
    modules_with_units = []
    for module, rows in _canned_story_units():
        modules_with_units.append(module)
        for row in rows:
            problems = validate(row["unit"], schema)
            assert not problems, (
                f"{module} ({row['by']}): the canned story unit fails the "
                "shipped story-unit.schema.json: "
                + "; ".join(str(one) for one in problems[:5])
            )
            checked += 1
    for module in ("story_scenario.mjs", "feature_scenario.mjs", "verify_scenario.mjs"):
        assert module in modules_with_units, (module, modules_with_units)
    assert checked >= 3, checked


def test_plain_exported_unit_names_the_module(tmp_path):
    """WR-flags-story-r3-C1-1: a scenario module that builds its canned
    story unit another way — a plain exported object, no factory whose
    source spreads ``...extra`` — is named here, with its module, and not
    felt first in the node suite of its own workflow."""
    import pytest

    (tmp_path / "plain_scenario.mjs").write_text(
        "export const unit = {\n"
        "  id: 'S-plain',\n"
        "  position: 1,\n"
        "  worktree: 'wt',\n"
        "  acs: [],\n"
        "  tests_agent: {},\n"
        "  review_rules: [],\n"
        "}\n",
        encoding="utf-8",
    )
    with pytest.raises(AssertionError, match="holds a story-unit literal") as raised:
        list(_canned_story_units(folder=tmp_path))
    assert "plain_scenario.mjs" in str(raised.value), raised.value
