"""The verify workflow's lint: the node suite through pytest, the script's
ties to the shipped gate and verdict tables, and the step-name rule
(plan widen/wave-4/wf-verify.md 7, rows p1 and p2). Standard library only,
plus the shipped package and tools/build.py."""

from __future__ import annotations

import functools
import hashlib
import importlib.util
import json
import re
import subprocess
import tomllib
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
SCRIPT = NEXT / "plugins" / "vsdd-factory" / "workflows" / "verify.js"
SCENARIO = NEXT / "tests" / "workflows" / "verify_scenario.mjs"
MANIFEST = NEXT / "plugins" / "vsdd-factory" / "py" / "vsdd" / "hooks" / "workflow-scripts.toml"

_spec = importlib.util.spec_from_file_location("vsdd_build", NEXT / "tools" / "build.py")
_build = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(_build)

# The hand-written region of the script: everything outside the stamped prelude.
SOURCE = SCRIPT.read_text(encoding="utf-8")
_OPEN = ">" * 3 + " stamped:prelude"
_CLOSE = "<" * 3 + " stamped:prelude"
_START = SOURCE.index("// " + _OPEN)
_END = SOURCE.index("// " + _CLOSE)
HAND_WRITTEN = SOURCE[:_START] + SOURCE[_END + len("// " + _CLOSE):]


def test_lint_node() -> None:
    """The verify scenario suite passes in node (lint::node)."""
    proc = subprocess.run(
        ["node", "--test", "tests/workflows/verify.test.mjs"],
        cwd=NEXT,
        capture_output=True,
        text=True,
        timeout=600,
    )
    out = (proc.stdout + proc.stderr)[-8000:]
    assert proc.returncode == 0, f"node verify tests failed:\n{out}"


@functools.lru_cache(maxsize=1)
def _dump(name: str) -> dict:
    proc = subprocess.run(
        ["node", str(SCENARIO), "dump", name],
        cwd=NEXT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def _dump_clean() -> dict:
    return _dump("clean")


def test_ties() -> None:
    """One home per fact (plan section 4): the agents and methods of the
    steps the script dispatches are the verdicts row's, read off a dumped due
    run; every .factory directory the script's tasks read is the artifacts
    registry's territory; the tree the product steps read is the integration
    worktree; and the gate's name and words are the release gate's own
    (p1, WR-wf-verify-11)."""
    import sys

    sys.path.insert(0, str(NEXT / "plugins" / "vsdd-factory" / "py"))
    from vsdd.gates import gate_release as gr
    from vsdd.state import artifacts, verdicts
    from vsdd.state import worktrees

    monkey_roster = tomllib.loads((NEXT / "tests" / "lint" / "roster.toml").read_text(encoding="utf-8"))
    assert "verify" in monkey_roster["workflows"] and "story" in monkey_roster["workflows"]["verify"]["calls"]

    row = verdicts.PERIMETERS["release"]
    assert "verify" in row.workflows
    # The perimeter's methods and agents, tied over a dumped run that dispatches every review
    # method the row names: every review step the script dispatched ran the verdict row's agent
    # for its method, and the evaluator ran the scores row's pair (method, agent).
    due = _dump("allReviewed")
    seen = set()
    for call in due["calls"]:
        agent = call["agent_type"].removeprefix("vsdd-factory:")
        match = re.search(r"^Method: (\S+)\.", call["prompt"], re.M)
        if not match:
            continue
        method = match.group(1)
        seen.add(method)
        if method in row.methods:
            assert row.methods[method][0] == agent, f"{method}: the dispatched agent {agent} is not the verdict row's"
        elif row.scores and method == row.scores[0]:
            assert agent == row.scores[1], f"{method}: the dispatched agent {agent} is not the scores row's"
    # The dump really dispatched the lot: every methods row, the scores pair beside them.
    assert set(row.methods) <= seen, f"the tie run dispatched only {sorted(seen)}"
    assert row.scores[0] in seen, f"the tie run dispatched only {sorted(seen)}"
    # The scores row names the evaluator twice (method and agent).
    assert row.scores == ("holdout-eval", "holdout-evaluator")
    assert row.scope == "system"
    assert row.cap == "rounds"
    # The relayed command's gate word and the --only names are the gate's own.
    assert gr.GATE == "release"
    for name in ("baseline", "formal", "perf", "ui"):
        assert name in gr.DESIGN_CHECKS
    # The dump's clerk lines carry the gate's command words and the wait.
    lines = [c["prompt"].split("\n").pop() for c in _dump_clean()["relays"]]
    gate_lines = [one for one in lines if "gate release" in one]
    assert gate_lines and all("--wait 540 --json" in one for one in gate_lines)
    # The tree the product steps read: the integration worktree, spelled once.
    assert worktrees.integration_path(NEXT) == Path(NEXT / ".worktrees" / "_integration")
    assert ".worktrees/_integration" in HAND_WRITTEN
    assert "integration_path" not in HAND_WRITTEN  # read, never retyped: the call site is GR's
    # Every .factory directory the script's tasks read is the artifacts registry's territory,
    # so the registry decides where the product inputs live (the .factory/ux spelling is not).
    territory = artifacts.registry().territory
    for chunk in HAND_WRITTEN.split(".factory/")[1:]:
        match = re.match(r"[A-Za-z0-9_-]+", chunk)
        assert match, f"an unreadable .factory path in the script: .factory/{chunk[:40]}"
        assert match.group(0) in territory, \
            f".factory/{match.group(0)} is not the registry's territory: {sorted(territory)}"


def test_step_names_inside_converge() -> None:
    """p2: shipped_lint.step_name_problems holds for the script; the review
    and arbitrate names stand inside converge(, and the script calls no
    workflow( — runStories is the one child launcher (RX P4, P3)."""
    import sys

    sys.path.insert(0, str(NEXT / "tests" / "lint"))
    from shipped_lint import step_name_problems

    assert step_name_problems(SOURCE) == []
    converge_at = HAND_WRITTEN.index("await converge({")
    body = HAND_WRITTEN[converge_at:]
    assert "review-${" in body, "the review step names are not built inside converge("
    assert "arbitrate-l${" in body, "the arbitrate name is not built inside converge("
    assert "workflow(" not in HAND_WRITTEN, "the script starts children only through runStories()"


def test_build_check_and_manifest() -> None:
    """build --check is clean, the manifest's verify row matches the shipped
    file, the script is ASCII, and no test file of the unit holds the stamped
    marker strings (lint::build)."""
    drifted, problems = _build.build(check_only=True)
    assert not drifted, f"build --check names drift: {drifted}"
    assert not problems, f"build --check names problems: {problems}"

    manifest = tomllib.loads(MANIFEST.read_text(encoding="utf-8"))["scripts"]
    row = manifest["verify"]
    data = SCRIPT.read_bytes()
    assert row["bytes"] == len(data), "the manifest's verify bytes do not match"
    assert row["sha256"] == hashlib.sha256(data).hexdigest(), "the manifest's verify sha256 does not match"

    # The hand-written body is ASCII; the stamped prelude's own comments are the stamp's.
    assert all(ord(ch) < 128 for ch in HAND_WRITTEN), "the verify script's body is not ASCII"
    assert len(data) <= 256 * 1024, "the verify script is over the 256 KB a shipped file holds"

    # No test file of the unit carries the two prelude marker strings.
    for path in [
        SCENARIO,
        NEXT / "tests" / "workflows" / "verify.test.mjs",
        Path(__file__),
        NEXT / "tests" / "unit" / "test_wf_verify_seam.py",
    ]:
        text = path.read_text(encoding="utf-8")
        assert (_OPEN) not in text, f"{path.name} holds the marker string"
        assert (_CLOSE) not in text, f"{path.name} holds the marker string"


# WR-wf-verify-C1-2: the script's INPUT_ROWS table -- one segment a method, each row a sentence
# of that method's review task. The fragments are the sentences (and the row identifiers the
# table composes them from); the method stems are the inputs the method's own `## Inputs` line
# names, so the table cannot drift from the method files without this test saying so.
_TABLE_HEAD = "const INPUT_ROWS = {"
_TABLE_TAIL = "const reviewStep"
_METHOD_STEMS = {
    "review-system": ["tree root", "subsystem's paths", "delta's patch", "architecture",
                      "contracts", "properties", "review rules", "items to account for",
                      "claims to verify"],
    "security-review": ["tree root", "diff patch", "scanner output", "test output", "story path",
                        "contract paths", "review rules", "items to account for",
                        "claims to verify"],
    "ui-review": ["lens", "subject", "ux spec and design system paths", "items to account for",
                  "claims to verify"],
    "holdout-eval": ["scenario ids", "subject"],
}
_TABLE_FRAGMENTS = {
    "review-system": ["[T, where,", "Architecture: ", "Contracts: none.", "Properties: none.",
                      "rulesLine,", "Account for each of: nothing.", "claimsLine]"],
    "security-review": ["[T, scope === 'full'", "Diff patch: none; commit range: none;",
                        "Story file: none.", "Contract paths (bc_paths): none.",
                        "rulesLine,", "Account for each of: nothing.", "Scanner and test output: ",
                        "claimsLine]"],
    "ui-review": ["[T,", "Lens: ui. Subject: ", "UX files: ", "startLine(b.sha)", "claimsLine]"],
    "holdout-eval": ["Evaluate the hidden scenarios ", "Scenario directory: ", "Subject: ",
                     "startLine(b.sha)"],
}


def _table_segments() -> dict:
    at = HAND_WRITTEN.index(_TABLE_HEAD)
    block = HAND_WRITTEN[at:HAND_WRITTEN.index(_TABLE_TAIL, at)]
    keys = list(_METHOD_STEMS)
    cuts = {key: block.index(f"'{key}':") for key in keys}
    bounds = sorted(cuts.values()) + [len(block)]
    return {key: block[cuts[key]:bounds[bounds.index(cuts[key]) + 1]]
            for key in keys}


def test_inputs_table() -> None:
    """C1-2: every review method's task rows state what the method's `## Inputs`
    names -- given in the task or named none -- and each row's sentence is
    grounded in that method's own Inputs line. Dropping a row of the table
    fails this test and the node suite's v-table with it."""
    for method, stems in _METHOD_STEMS.items():
        text = (NEXT / "plugins" / "vsdd-factory" / "methods" / f"{method}.md").read_text(encoding="utf-8")
        inputs = text.split("## Inputs", 2)[1].split("## ", 2)[0].lower()
        for stem in stems:
            assert stem in inputs, f"{method}: its Inputs line names no {stem!r}"
        segment = _table_segments()[method]
        for fragment in _TABLE_FRAGMENTS[method]:
            assert fragment in segment, \
                f"{method}: the INPUT_ROWS row lacks {fragment!r}"


def test_close_lost_answer_word_ties_to_the_relay() -> None:
    """ORCH-117: the silence classifier's lost-answer sentence is the stamped
    relay's own word -- the empty object the prelude's relay returns when the
    clerk printed nothing twice -- so the two cannot drift apart."""
    prelude = (NEXT / "workflow-lib" / "prelude.js").read_text(encoding="utf-8")
    match = re.search(r"error: '([^']*returned nothing, twice\.)'", prelude)
    assert match, "the prelude's relay states no lost-answer sentence"
    lost = match.group(1)
    mine = re.search(r"const RELAY_LOST = '([^']+)'", HAND_WRITTEN)
    assert mine, "verify.js names no RELAY_LOST constant"
    assert mine.group(1) == lost, \
        f"RELAY_LOST is not the relay's own word: {mine.group(1)!r} against {lost!r}"


def test_corpus_entries_are_named() -> None:
    """Row 9's corpus: the eight ordinary commands of the plan's 1.4 row 9
    are in the shared battery, by name (a test names the rows it means)."""
    rows = tomllib.loads(
        (NEXT / "tests" / "hooks" / "cases" / "ordinary-commands.toml").read_text(encoding="utf-8")
    )["entry"]
    names = {row["name"] for row in rows}
    for index in range(1, 9):
        assert f"wf-verify-{index}" in names, f"corpus entry wf-verify-{index} is missing"
