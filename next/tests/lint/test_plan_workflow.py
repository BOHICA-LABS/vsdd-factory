"""The plan workflow's node scenarios and the registry's path globs (plan
widen/wave-3 wf-plan.md 7, rows p1 and p2).

``test_plan_scenarios_pass_in_node`` runs the .mjs scenario suite, so a pytest
run covers the shipped ``plugins/vsdd-factory/workflows/plan.js`` on every
path of the plan's 3.5. ``test_where_paths_are_the_registry_globs`` holds the
paths of ``where`` and the plan's other prompts to the globs of ``story``,
``epic``, ``contract`` and ``module-map`` in ``artifacts.registry()`` (p2). A
spelling the registry does not carry (``.factory/story``) fails it. Standard
library only, plus the shipped package.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
SCENARIO = NEXT / "tests" / "workflows" / "plan_scenario.mjs"


def _node() -> str:
    node = shutil.which("node")
    if not node:
        raise AssertionError("node is not on PATH; the plan scenarios cannot run")
    return node


def test_plan_scenarios_pass_in_node() -> None:
    proc = subprocess.run(
        ["node", "--test", "tests/workflows/plan.test.mjs"],
        cwd=NEXT,
        capture_output=True,
        text=True,
        timeout=600,
    )
    out = (proc.stdout + proc.stderr)[-8000:]
    assert proc.returncode == 0, f"node plan tests failed:\n{out}"


def _dump(node: str, name: str) -> dict:
    proc = subprocess.run(
        ["node", str(SCENARIO), "dump", name],
        cwd=NEXT,
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert proc.returncode == 0, f"dump {name} failed:\n{proc.stdout}\n{proc.stderr}"
    return json.loads(proc.stdout)


def _glob_pattern(raw: str) -> re.Pattern:
    """The registry's glob cell, as a regular expression over a prompt: the
    one wildcard of a path segment is ``.*``, everything else literal."""
    parts = raw.split("*")
    return re.compile(".*".join(re.escape(part) for part in parts))


def test_where_paths_are_the_registry_globs() -> None:
    from vsdd.state.artifacts import registry

    registry_obj = registry()
    wanted = []
    for kind in ("story", "epic", "contract", "module-map"):
        entry = registry_obj.kinds[kind]
        raw = entry.raw_glob
        assert raw, f"{kind}: the registry row carries no glob"
        wanted.append((kind, _glob_pattern(raw.split(",")[0].strip())))

    dumped = _dump(_node(), "clean")
    assert dumped["error"] is None, dumped["error"]
    prompts = dumped["prompts"]

    # The `where` sentences alone: the part of the outline prompt before its
    # task text, which is where the story and epic paths live (WR-wf-plan-5).
    outline = next(p for p in prompts if "Decompose the approved specification" in p)
    where = outline.split("Decompose the approved specification", 1)[0]
    # The module map's sentence alone: the review prompt names the map's path.
    review = next(p for p in prompts if "The module map is at" in p)
    module_sentence = re.search(r"The module map is at \S+", review).group(0)
    # The contracts sentence alone: the outline prompt traces criteria to them.
    contract_sentence = re.search(
        r"every criterion traced to the contract it realizes at \S+", outline
    ).group(0)

    homes = {
        "story": where,
        "epic": where,
        "contract": contract_sentence,
        "module-map": module_sentence,
    }
    for kind, pattern in wanted:
        assert pattern.search(homes[kind]), (
            f"{kind}: its sentence does not spell the registry glob "
            f"{pattern.pattern!r}; the paths of `where` drifted"
        )

    # The break: a `where` sentence spelling the stories directory
    # ``.factory/story`` (singular, as a person might) matches none of the
    # story and epic globs (WR-wf-plan-5). No code change edits every prompt
    # at once: the break is confined to the sentences the paths live in.
    broken_where = where.replace(".factory/stories", ".factory/story")
    for kind in ("story", "epic"):
        pattern = dict(wanted)[kind]
        assert not pattern.search(broken_where), (
            f"{kind}: the singular spelling still matches the registry glob"
        )
