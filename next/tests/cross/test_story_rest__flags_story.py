"""The pair ``story-rest`` x ``flags-story`` (promise 9 of the wave's ORDER,
RS P10 / RW S4): the story script seeds ``flagItems`` from the unit's
``review_items`` (this unit's ``S/story_unit.py`` statement), updates them
from each passing green entry's ``metrics.flags.review_items`` (this unit's
``Gate.stamp``), names them to the reviewers, and counts an item covered only
when a review record of the pass marks it ``checked``.

Runs on the stacked tree: the provider of the promise is ``story-rest``, the
consumer is this unit. Until one side is on the tree the test skips, naming
the unit and the promise.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
STORY_JS = NEXT / "plugins" / "vsdd-factory" / "workflows" / "story.js"

PROMISE = "RS P10 / RW S4 (wave-3 ORDER 6.1, promise 9): story-rest provides flagItems"

DRIVER = """
const { runStory, unit, SCENARIOS } = await import('file://' + process.env.SCENARIO)

const config = JSON.parse(process.argv[2])
const unitItems = config.unit_items
const metrics = config.metrics
const withMetrics = (r) => ({
  ...r, gates: r.gates.map((g) => ({ ...g, metrics })),
})
const mark = (state) => (item) => ({ item, state, note: '' })
const items = [...new Set(['AC-1', 'AC-2', ...unitItems,
  ...(metrics.flags ? metrics.flags.review_items : [])])]
const checked = (state) => items.map(mark(state))
const coverage = {
  'review-adversary-l1-p1': checked(state_of('p1', config)),
  'review-adversary-l1-p2': checked('checked'),
}
function state_of(_pass, _config) {
  return config.first_mark
}
const named = (run, name) =>
  run.calls.filter((c) => (c.label || '').includes(`\\u00b7 ${name} `)
    || (c.label || '').endsWith(`\\u00b7 ${name}`))

const first = await runStory({
  ...SCENARIOS.clean,
  unit: unit({ review_items: unitItems }),
  steps: { 'fix-test-writer-l1-p1': withMetrics },
  coverage,
})
const passOne = named(first, 'review-adversary-l1-p1')
const second = await runStory({
  ...SCENARIOS.clean,
  unit: unit({ review_items: unitItems }),
  steps: { 'fix-test-writer-l1-p1': withMetrics },
  coverage: {
    'review-adversary-l1-p1': checked('not_checkable'),
    'review-adversary-l1-p2': checked('checked'),
  },
})
const account = passOne.length ? passOne[0].prompt : ''
console.log(JSON.stringify({
  account: /Account for each of:(.*)/.exec(account)?.[1] || '',
  converged: first.result.status === 'done'
    && JSON.stringify(first.result.verdicts[0].coverage_missing) === '[]',
  secondPass: named(second, 'review-adversary-l1-p2').length > 0,
}))
"""


def _seeded() -> bool:
    return "u.review_items" in STORY_JS.read_text(encoding="utf-8")


def test_seed_and_update():
    """The script reads the unit's ``review_items`` and the green entries'
    ``metrics.flags.review_items``, and counts only ``checked``."""
    if not STORY_JS.is_file() or not _seeded():
        import pytest

        pytest.skip(f"story-rest is not on this tree with its reader: {PROMISE}")
    text = STORY_JS.read_text(encoding="utf-8")
    seed = re.search(r"Array\.isArray\(u\.review_items\)", text)
    update = re.search(r"g\.metrics && g\.metrics\.flags && Array\.isArray", text)
    checked = re.search(r"c\.item === item && c\.state === 'checked'", text)
    assert seed, "story.js does not seed flagItems from u.review_items"
    assert update, "story.js does not update flagItems from the passing green entry"
    assert checked, "story.js counts an item covered by a state other than checked"


def test_checked_converges_not_checkable_does_not(tmp_path):
    """A real green result of the flags world — ``Gate.stamp``'s
    ``metrics.flags`` with its ``review_items`` — and the unit's real items
    feed a scenario of the shipped story.js: the reviewers are named the
    items, ``checked`` converges and ``not_checkable`` does not
    (WR-flags-story-15)."""
    import pytest

    if not STORY_JS.is_file() or not _seeded():
        pytest.skip(f"story-rest is not on this tree with its reader: {PROMISE}")
    from tests.unit import flags_story_project as world
    from vsdd.flags import story_checks as SCK
    from vsdd.flags.story_checks import MARKER

    root, _run = world.make_project(tmp_path)
    tree = world.worktree_of(root)
    head = _git(tree, "rev-parse", "HEAD")
    (tree / "src" / "flagged_cross.py").write_text(
        f"x = 1  # {MARKER} the read is measured elsewhere\n", encoding="utf-8"
    )
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "a marked line")
    new_head = _git(tree, "rev-parse", "HEAD")
    spec = {
        "story": world.STORY,
        "head": new_head,
        "base": head,
        "cycle": "c-1",
        "worktree": tree,
        "config": _config(root),
    }
    gate = SCK.Gate(root, spec, since="", suite=None, command=None, base_cases=None,
                    base_tree=None)
    gate._green = True
    record = {"gate": "green", "subject": world.STORY, "sha": new_head, "passed": True}
    metrics = {}
    gate.stamp(record, metrics)
    real = metrics["flags"]
    assert real.get("review_items"), real
    from vsdd.flags.story_checks import unit_items

    unit_items_real = unit_items(root, world.STORY, new_head)
    assert unit_items_real, unit_items_real

    config = {
        "unit_items": unit_items_real,
        "metrics": {"flags": real},
        "first_mark": "checked",
    }
    done = _drive(tmp_path, config)
    assert f"flag-off:{world.KEY}" in done["account"], done
    assert "not-a-flag" in done["account"], done
    assert done["converged"], done
    # not_checkable does not account for one of these items: the loop's
    # first pass stays open and a second pass runs
    config["first_mark"] = "not_checkable"
    open_done = _drive(tmp_path, config)
    assert open_done["secondPass"], open_done


def _drive(tmp_path, config):
    """One node run of the shipped story.js with the real items and metrics."""
    import os

    driver = tmp_path / "flags_story_driver.mjs"
    driver.write_text(DRIVER, encoding="utf-8")
    config_path = tmp_path / "flags_story_config.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    env = {**os.environ, "SCENARIO": str(NEXT / "tests" / "workflows" / "story_scenario.mjs")}
    done = subprocess.run(
        ["node", str(driver), config_path.read_text(encoding="utf-8")],
        cwd=NEXT,
        capture_output=True,
        text=True,
        env=env,
    )
    assert done.returncode == 0, f"{PROMISE}: {done.stdout}{done.stderr}"
    return json.loads(done.stdout.strip().splitlines()[-1])


def _git(tree, *args):
    done = subprocess.run(["git", *args], cwd=tree, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def _config(root):
    from vsdd.config import load

    return load(root / ".factory" / "factory.toml")
