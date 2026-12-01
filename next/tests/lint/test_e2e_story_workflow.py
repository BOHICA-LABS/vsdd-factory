"""The e2e.yml workflow held to the tree (plan e2e-story.md 3.7; RE 3.4,
WG4-e2e-10).

The job `story` runs one leg of the story tier a matrix axis, under the
rules ``general_problems`` of ``test_ci_workflow`` already keep every
workflow to (G1 to G7). Later units append their jobs below the file's
marker line, one job each, as ``ci.yml``'s own marker has them: every core
assertion of this module runs against a copy of the file with a
well-formed job appended (WR-e2e-story-3), so no test of this module
breaks on a later unit's append -- and the copy is where a return to
``set(jobs) == {'story'}`` or a lost marker pin fails.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import yaml

from tests.lint.test_ci_workflow import general_problems, load_ci

NEXT = Path(__file__).resolve().parents[2]
WORKFLOW = NEXT / ".github" / "workflows" / "e2e.yml"
TIER = NEXT / "tests" / "e2e" / "tier.py"
MARKER = "# Jobs added by later units go below this line, one job each."
#: The job a later unit appends: a name of its own below the marker, the
#'story' job's shape (as e2e-smoke's smoke-macos is, WR-e2e-story-3).
EXTRA_JOB = {
    "name": "smoke (${{ matrix.leg }})",
    "runs-on": "ubuntu-latest",
    "timeout-minutes": 60,
    "strategy": {"fail-fast": False, "matrix": {"leg": ["plain"]}},
    "steps": [
        {"uses": "actions/checkout@v6"},
        {"name": "Smoke the tier", "run": "uv run --no-sync python -B tests/e2e/tier.py --legs plain"},
    ],
}


def _job(doc: dict) -> dict:
    """The story job, read by name from a parsed workflow: later units
    append their jobs below the marker and edit no job of this unit's
    (WR-e2e-story-3)."""
    jobs = doc["jobs"]
    assert "story" in jobs, sorted(jobs)
    return jobs["story"]


def _cores(workflow: Path) -> None:
    """Every assertion this module holds, read from the workflow file at
    `path` -- a parsed doc and the text (WR-e2e-story-3)."""
    doc = load_ci(workflow)
    assert doc is not None, workflow
    jobs = doc["jobs"]
    assert "story" in jobs, sorted(jobs)  # the break: set(jobs) == {'story'}

    # G1 to G7 hold for the whole file, as they do for ci.yml's.
    assert general_problems(doc) == []

    # The matrix of `story` is `--list-legs`' output: a leg dropped from
    # the workflow, or added to the tier without the job, fails here.
    matrix = _job(doc)["strategy"]["matrix"]["leg"]
    listed = subprocess.run(
        [sys.executable, "-B", str(TIER), "--list-legs"],
        capture_output=True, text=True, timeout=300,
    )
    assert listed.returncode == 0, listed.stderr
    assert matrix == listed.stdout.split(), (matrix, listed.stdout)

    # The triggers, the secret named at the top and received by a step,
    # and the step that fails when the secret is empty.
    on = doc["on"] if "on" in doc else doc[True]  # PyYAML's bare `on`
    assert set(on) == {"schedule", "workflow_dispatch", "workflow_call"}
    assert on["schedule"], on
    call = on["workflow_call"]
    assert "ANTHROPIC_API_KEY" in (call.get("secrets") or {}), call
    steps = _job(doc)["steps"]
    secret_steps = [step for step in steps
                    if "ANTHROPIC_API_KEY" in repr(step.get("env") or "")]
    assert secret_steps, "no step receives the secret"
    empty = [step for step in steps
             if "empty" in str(step.get("run", "")) and step.get("env")]
    assert empty, "no step fails when the secret is empty"

    # One job runs one leg through tier.py, with its artifact.
    runs = [step for step in steps if "tier.py" in str(step.get("run", ""))]
    assert len(runs) == 1
    run = runs[0]["run"]
    assert "--within 50" in run
    assert '--out "$HOME/vsdd-e2e"' in run
    assert "${{ matrix.leg }}" in run
    uploads = [step for step in steps
               if str(step.get("uses", "")).startswith("actions/upload-artifact")]
    assert len(uploads) == 1
    assert uploads[0].get("if") == "always()"
    assert uploads[0]["with"]["name"] == "e2e-story-${{ matrix.leg }}"

    # Later units append below the marker line, as in ci.yml: the marker
    # stands in the file and every job of this unit is above it.
    text = workflow.read_text(encoding="utf-8")
    assert MARKER in text
    above = text[: text.index(MARKER)]
    head = yaml.safe_load(above)
    above_jobs = head["jobs"] if isinstance(head, dict) and "jobs" in head else {}
    assert "story" in above_jobs, "the story job stands above the marker"


def test_the_workflow_holds_its_cores():
    """Every core assertion, over the file as it ships."""
    _cores(WORKFLOW)


def test_the_cores_hold_with_a_well_formed_job_appended(tmp_path):
    """U6, over the whole file, not one check (WR-e2e-story-3): a copy of
    e2e.yml with a well-formed job appended below the marker holds every
    core of this module -- a later unit's append breaks no test here, and
    a test restored to pinning the job set, or the marker as the file's
    end, fails on the copy."""
    dumped = yaml.safe_dump({"smoke": EXTRA_JOB}, sort_keys=False, default_flow_style=False)
    indented = "\n".join("  " + line if line.strip() else line
                         for line in dumped.splitlines())
    copy = tmp_path / "e2e.yml"
    copy.write_text(WORKFLOW.read_text(encoding="utf-8") + indented + "\n", encoding="utf-8")
    appended = load_ci(copy)
    assert appended is not None and "smoke" in appended["jobs"], appended
    _cores(copy)
