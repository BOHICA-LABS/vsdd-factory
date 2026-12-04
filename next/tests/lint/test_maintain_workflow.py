"""The maintain workflow's lint ties (plan widen/wave-4/wf-maintain.md 7,
rows ``lint::``): the node scenarios pass, ``tools/build.py --check`` is
clean with the manifest's ``maintain`` row matching the shipped script, and
the sweep names and step ties hold between the script, the frame row and
the specification. The two design files it reads, the workflow's page and
the `step-methods` table, are read through ``design_path`` (tools/check.py's
one resolver, by way of tests/lint/shipped_lint.py), so the test reads the
same file in the staging tree, in the tree as cutover step X3 leaves it and
in the copies of step X8. Standard library only, plus the shipped package.
"""

from __future__ import annotations

import importlib.util
import re
import shutil
import subprocess
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

_spec = importlib.util.spec_from_file_location(
    "vsdd_sl_maintain", NEXT / "tests" / "lint" / "shipped_lint.py")
SL = importlib.util.module_from_spec(_spec)
assert _spec is not None and _spec.loader is not None
_spec.loader.exec_module(SL)

SWEEPS = [
    "measured-sweeps", "dependency-triage", "docs-drift",
    "pattern-consistency", "scenario-freshness", "accessibility",
    "design-drift", "risks-and-assumptions", "post-release-signals",
]

TIES = [
    ("dependency-triage", "security-reviewer", "security-review"),
    ("docs-drift", "technical-writer", "docs-drift"),
    ("pattern-consistency", "code-reviewer", "pattern-sweep"),
    ("scenario-freshness", "holdout-evaluator", "holdout-eval"),
    ("scenario-freshness", "scenario-reviewer", "review-scenarios"),
    ("accessibility", "ui-reviewer", "ui-review"),
    ("design-drift", "ui-reviewer", "ui-review"),
    ("risks-and-assumptions", "researcher", "risk-sweep"),
    ("post-release-signals", "researcher", "discovery"),
]


def test_lint_node() -> None:
    """The node scenarios pass (the script's own suite, from pytest)."""
    node = shutil.which("node")
    assert node, "node is not on PATH"
    done = subprocess.run(
        ["node", "--test", "tests/workflows/maintain.test.mjs"],
        cwd=NEXT, capture_output=True, text=True, timeout=600)
    out = (done.stdout + done.stderr)[-4000:]
    assert done.returncode == 0, f"node maintain tests failed:\n{out}"


def test_lint_build() -> None:
    """`build(check_only=True)` is clean, and the manifest's `maintain` row
    matches the shipped file."""
    import sys

    sys.path.insert(0, str(NEXT / "tools"))
    try:
        import build as build_mod

        problems = build_mod.main(["--check"]) if hasattr(build_mod, "main") else []
    finally:
        sys.path.pop(0)
    assert not problems, problems

    import tomllib

    from vsdd.hooks import workflow_manifest as manifest_rules

    manifest_rel = "py/vsdd/hooks/workflow-scripts.toml"
    table = (PLUGIN / manifest_rel).read_text(encoding="utf-8")
    scripts = tomllib.loads(table)["scripts"]
    assert "maintain" in scripts, sorted(scripts)
    script = PLUGIN / "workflows" / "maintain.js"
    digest, size = manifest_rules.text_digest(script.read_text(encoding="utf-8"))
    assert scripts["maintain"]["sha256"] == digest
    assert scripts["maintain"]["bytes"] == size


def test_close_lost_answer_word_ties_to_the_relay() -> None:
    """The close's silence has a word, and the script names it once (ORCH-118): the
    ``RELAY_LOST`` constant in maintain.js's own region must spell, character for
    character, the sentence the stamped prelude's ``relay()`` returns when the clerk
    invents nothing twice."""
    prelude = (NEXT / "workflow-lib" / "prelude.js").read_text(encoding="utf-8")
    relayed = re.search(r"ok: false, error: '([^']*)'", prelude)
    assert relayed, "the prelude's relay lost-answer sentence moved"
    source = (PLUGIN / "workflows" / "maintain.js").read_text(encoding="utf-8")
    constant = re.search(r"const RELAY_LOST = '([^']*)'", source)
    assert constant, "maintain.js names no RELAY_LOST constant"
    assert constant.group(1) == relayed.group(1), (
        "RELAY_LOST does not spell the relay's lost-answer sentence"
    )
    # The constant is read by the script's own classifier, below the stamped part.
    own = source[source.index("// generated from workflow-lib/prelude.js"):]
    assert "RELAY_LOST" in own, "the lost-answer word is not read in the script's own region"


def test_lint_ties() -> None:
    """The sweep names are one set in the script, the frame row and the
    specification's headings; the agents and methods are the
    `step-methods` table's maintain rows."""
    script = (PLUGIN / "workflows" / "maintain.js").read_text(encoding="utf-8")
    block = re.search(
        r"const SWEEP_NAMES = \[([^]]*)\]", script, flags=re.S)
    assert block, "the script names no sweep list"
    named = re.findall(r"'([a-z-]+)'", block.group(1))
    assert named == SWEEPS, named

    row_mod = (PLUGIN / "py" / "vsdd" / "state" / "surveys"
               / "row_maintain.py").read_text(encoding="utf-8")
    row_named = re.findall(r'\("([a-z-]+)", _due_', row_mod)
    assert row_named == SWEEPS, row_named

    headings = [
        line[len("### "):].strip().lower().replace(" ", "-")
        for line in SL._check.design_path(
            "workflows/maintain.md").read_text(encoding="utf-8").splitlines()
        if line.startswith("### ")
    ]
    heads = [one for one in headings if one in set(SWEEPS)]
    assert heads == SWEEPS, headings

    table = (NEXT / "tests" / "lint" / "roster.toml").read_text(encoding="utf-8")
    assert "maintain" in table
    methods = SL._check.design_path(
        "tables/step-methods.toml").read_text(encoding="utf-8")
    sections = methods.split("[[step]]")
    for sweep, agent, method in TIES:
        tied = [
            one for one in sections
            if 'workflow = "maintain"' in one and f'"{agent}"' in one
            and f'"{method}"' in one
        ]
        assert tied, f"{sweep}: no maintain row ties {agent} to {method}"

    # Per call: every `sweepStep` site in the script is one row of the
    # table, naming its own sweep's agent and method at the site (the
    # evaluator's site carries the batch step's name variable).
    sites = [
        (sweep or "scenario-freshness", agent, method)
        for sweep, agent, method in re.findall(
            r"sweepStep\((?:'([a-z0-9-]+)'|name),[\s\S]*?'([a-z-]+)', '([a-z-]+)'",
            script)
    ]
    assert sorted(sites) == sorted(TIES), sites
