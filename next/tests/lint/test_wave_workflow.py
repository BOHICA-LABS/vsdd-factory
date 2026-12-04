"""The wave workflow's node scenarios and the verdict cross test (wave plan 7, rows of WL).

``test_wave_scenarios_pass_in_node`` runs the .mjs scenario suite, so a pytest run covers the
shipped ``plugins/vsdd-factory/workflows/wave.js`` on every path of the plan's 3.5.
``test_step_names`` (``lint::names``) holds every ``step(`` inside the script's ``converge(`` to
the three name forms. ``test_records_rebuild_to_the_script_verdict`` (``lint::rebuild``) dumps
six scenarios and rebuilds each verdict from the step records the way the tool does
(``vsdd.state.verdicts.rebuild`` with ``perimeter="wave"`` and the dumped gate rounds), which is
the meeting of the script's word and the stored records (D10). ``test_reads_are_required``
(``lint::reads``) holds each member the script reads off a relayed object to the schema's
``required``. ``test_directories_tie_to_the_artifact_policy`` (``lint::ties``) holds the three
directories of plan 3.4 to the globs of the artifact policy.
``test_close_lost_answer_word_ties_to_the_relay`` holds the script's ``RELAY_LOST`` constant to
the sentence the stamped prelude's ``relay()`` returns when the clerk invents nothing twice
(ORCH-116). Standard library only, plus the shipped package.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
SCENARIO = NEXT / "tests" / "workflows" / "wave_scenario.mjs"
SCRIPT = NEXT / "plugins" / "vsdd-factory" / "workflows" / "wave.js"
PLUGIN = NEXT / "plugins" / "vsdd-factory"

# The scenarios the rebuild test dumps (D10): the clean path, a gate-given fix, a gate that
# leaves the fix to new-fix, the cap, the measured-claim pair, resolved and raised again, and
# the disputed claim, where the reviewer's word stands over the measurement's resolved.
SCENARIOS = ["clean", "fixed", "gateFailed", "theCap", "holdoutFixed", "holdoutAgain", "measuredDisputed"]

FIELDS = ("outcome", "reason", "passes", "rounds_used", "head")


def _node() -> str:
    node = shutil.which("node")
    if not node:
        raise AssertionError("node is not on PATH; the wave scenarios cannot run")
    return node


def test_wave_scenarios_pass_in_node() -> None:
    proc = subprocess.run(
        ["node", "--test", "tests/workflows/wave.test.mjs"],
        cwd=NEXT,
        capture_output=True,
        text=True,
        timeout=600,
        stdin=subprocess.DEVNULL,
    )
    out = (proc.stdout + proc.stderr)[-8000:]
    assert proc.returncode == 0, f"node wave tests failed:\n{out}"


def test_step_names() -> None:
    """lint::names: every step( inside the script's converge( carries one of the three
    name forms, so the spec's step names and the script's cannot drift apart (D2)."""
    from tests.lint.shipped_lint import step_name_problems

    assert step_name_problems(SCRIPT.read_text(encoding="utf-8")) == []


def _dump(node: str, name: str) -> dict:
    proc = subprocess.run(
        ["node", str(SCENARIO), "dump", name],
        cwd=NEXT,
        capture_output=True,
        text=True,
        timeout=300,
        stdin=subprocess.DEVNULL,
    )
    assert proc.returncode == 0, f"dump {name} failed:\n{proc.stdout}\n{proc.stderr}"
    return json.loads(proc.stdout)


def _records(dumped: dict) -> list[dict]:
    """Each dumped result that carries a step identity, stored as the step-results rule stores
    it: the result plus the runner's own ``agent_type``, ``worktree_head`` and ``agent_id``
    (rules/step-results.md 2 and 5). A call that returned nothing (a dead agent) carries no
    result at all and is skipped (WR-story-rest-10)."""
    records = []
    for n, call in enumerate(dumped["calls"]):
        result = call["result"]
        if not isinstance(result, dict) or not (result.get("step") or {}).get("run"):
            continue
        record = dict(result)
        record["agent_type"] = call["agent_type"]
        record["worktree_head"] = result.get("head") or ""
        record["agent_id"] = f"ag-{n}"
        records.append(record)
    return records


@pytest.mark.parametrize("name", SCENARIOS)
def test_records_rebuild_to_the_script_verdict(name: str) -> None:
    from vsdd.state import verdicts

    dumped = _dump(_node(), name)
    rebuilt = verdicts.rebuild(
        _records(dumped),
        subject=dumped["subject"],
        cap=dumped["cap"],
        waived=dumped["waived"],
        acs=dumped["acs"],
        changed=lambda since, head: [],
        perimeter="wave",
        rounds=dumped["rounds"],
        holdout=dumped["holdout"],
    )
    assert rebuilt["skipped"] == [], f"{name}: records the tool skips: {rebuilt['skipped']}"
    verdict = rebuilt["verdict"]
    (entry,) = dumped["verdicts"]
    for field in FIELDS:
        assert verdict[field] == entry[field], (
            f"{name}: field {field}: rebuild {verdict[field]!r} != script {entry[field]!r}"
        )


def test_reads_are_required() -> None:
    """lint::reads: each member the script reads off a relayed object is ``required`` in the
    prelude's schema for it, but ``config.revise`` and ``holdout.{seed,contracts}``, which the
    tool may leave out (plan 5.1 and D8)."""
    prelude = (NEXT / "workflow-lib" / "prelude.js").read_text(encoding="utf-8")
    import re

    schemas: dict[str, dict] = {}
    for name in ("S_SURVEY", "S_WAVE_GATE", "S_CLOSE", "S_REVIEW_DATA", "S_HOLDOUT_DATA", "S_RULING_DATA"):
        start = prelude.index(f"const {name} = {{")
        end = prelude.index("\nconst ", start + 10)
        body = prelude[start + len(f"const {name} = "):end].rstrip().rstrip(";")
        schemas[name] = json.loads(body)
    source = SCRIPT.read_text(encoding="utf-8")
    reads = {
        "S_SURVEY": [
            "ok", "error", "run_id", "workflow", "subject", "preconditions", "project_dir",
            "plugin_root", "units", "limits", "rounds_used", "waived", "next",
        ],
        "S_WAVE_GATE": [
            "ok", "error", "passed", "sha", "findings", "pending", "worktree", "base",
            "stories", "needs", "fix_units", "holdout_batches", "holdout", "test_output",
            "diff_patch",
        ],
        "S_CLOSE": ["ok", "error", "status", "progress", "decisions", "next"],
        "S_REVIEW_DATA": ["reviewed_sha", "findings", "claim_checks"],
        "S_HOLDOUT_DATA": ["scores", "symptoms"],
        "S_RULING_DATA": ["rulings"],
    }
    for name, members in reads.items():
        required = schemas[name].get("required", [])
        for member in members:
            assert member in required, f"{name}: the script reads {member}, which is not required"
            assert member in schemas[name]["properties"], f"{name}: no property {member}"
    # Every member of the survey's config is required now (ORCH-205), revise
    # among them, so the wave's read is guaranteed; the gate holdout's seed and
    # contracts stay read-but-optional (the gate's own metric, D8).
    config = schemas["S_SURVEY"]["properties"]["config"]
    assert "revise" in config.get("required", [])
    gate_holdout = schemas["S_WAVE_GATE"]["properties"]["holdout"]
    for member in ("seed", "contracts"):
        assert member in gate_holdout["properties"]
    # And every key the script reads off config is a schema property, of which the typed
    # members the script depends on are required.
    for member in ("tier_override", "holdout", "review_rules"):
        assert member in config["properties"], f"config carries no {member}"
    assert re.search(r"config\.revise", source), "the script reads no revise note"
    assert re.search(r"holdoutCfg\.mean_min", source), "the thresholds are not named one by one (D8)"
    span = re.search(r"mean_min: holdoutCfg\.mean_min.*?stddev_max: holdoutCfg\.stddev_max", source, re.S).group(0)
    assert "..." not in span.split("must_pass_min")[0]
    # D8, no silent default (L2-catchup-fix-1): no threshold line carries a default operator,
    # `??` or `||` alike (WR-wf-wave-6 measured the `||` form past a `??`-only reading, and a
    # span that ends at stddev_max's read would cut the third member's tail off; the whole
    # named-thresholds line is held). The relay's schema requires all three members, so a run
    # can never reach the defaulting branch: this reading is the check that holds it.
    threshold_lines = [line for line in source.splitlines() if "mean_min: holdoutCfg.mean_min" in line]
    assert len(threshold_lines) == 1, "the named-thresholds line moved or multiplied"
    for operator in ("??", "||"):
        assert operator not in threshold_lines[0], f"a holdout threshold gained a {operator} default"


def test_close_lost_answer_word_ties_to_the_relay() -> None:
    """The close's silence has a word, and the script names it once (ORCH-116): the
    ``RELAY_LOST`` constant in wave.js's own region must spell, character for character, the
    sentence the stamped prelude's ``relay()`` returns when the clerk invents nothing twice."""
    import re

    prelude = (NEXT / "workflow-lib" / "prelude.js").read_text(encoding="utf-8")
    relayed = re.search(r"ok: false, error: '([^']*)'", prelude)
    assert relayed, "the prelude's relay lost-answer sentence moved"
    source = SCRIPT.read_text(encoding="utf-8")
    constant = re.search(r"const RELAY_LOST = '([^']*)'", source)
    assert constant, "wave.js names no RELAY_LOST constant"
    assert constant.group(1) == relayed.group(1), (
        "RELAY_LOST does not spell the relay's lost-answer sentence"
    )
    # The constant is read by the script's own classifier, below the stamped part: the span
    # opens at the closing marker's own comment, the stamp's last line.
    own = source[source.index("// generated from workflow-lib/prelude.js"):]
    assert "RELAY_LOST" in own, "the lost-answer word is not read in the script's own region"


def test_directories_tie_to_the_artifact_policy() -> None:
    """lint::ties: the three directories of plan 3.4 are the artifact policy's own trees."""
    import tomllib

    policy = tomllib.loads(
        (PLUGIN / "py" / "vsdd" / "policy" / "artifacts.toml").read_text(encoding="utf-8")
    )
    globs = [row["glob"] for row in policy.values() if isinstance(row, dict) and "glob" in row]
    source = SCRIPT.read_text(encoding="utf-8")
    directories = [
        ".factory/specs/ux",
        ".factory/specs/ux/design-system",
        ".factory/holdout",
    ]
    for directory in directories:
        assert directory in source, f"the script does not name {directory}"
        stem = directory.rstrip("/")
        covered = [
            pattern
            for pattern in globs
            if pattern.startswith(stem)
            and (len(pattern) == len(stem) or pattern[len(stem)] in "/.")
        ]
        assert covered, f"no artifact-policy glob covers {directory}"
