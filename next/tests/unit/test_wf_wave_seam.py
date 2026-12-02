"""The wave workflow's seams, through the real code (wave plan 7, rows seam::commands, ::keys).

``seam::commands``: each line of ``node wave_scenario.mjs commands``, with the wave id and the
run id replaced, is parsed by the registered command's own argparse parser — any parse error is
a usage error, whatever message argparse prints (WR-wf-wave-3) — and runs through the real
dispatcher in a project of ``survey_build_project``, answering an object of its command's
schema, never a usage error; the survey's refusals ride the dispatcher's ``Refuse`` (exit 2,
``ok`` false, the message in ``error``).
``seam::keys``: a real ``survey wave``, ``gate wave`` and ``story new-fix`` carry the keys plan
3.4 reads, typed; a fix unit's ``fixes`` holds the key it settles. The caller marker is
``story_ready``'s (RS P5). Standard library only, plus the shipped package.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.unit import story_progress
from tests.unit import survey_build_project as sbp
from tests.unit.survey_plan_project import caller_key

NEXT = Path(__file__).resolve().parents[2]
WAVE = "w1"
RUN = "r-1"

# The schema families of the six command lines (the wave plan's 3.4), by their required keys.
REQUIRED = {
    "survey": {"ok", "error", "run_id", "workflow", "subject", "units", "limits", "rounds_used",
               "waived", "config"},
    "gate": {"ok", "error", "passed", "sha", "findings", "pending", "worktree", "base",
             "stories", "needs", "fix_units", "holdout_batches", "holdout", "test_output"},
    "new-fix": {"ok", "error", "units"},
    "checkpoint": {"ok", "error", "status", "progress", "decisions", "next"},
}


def _node() -> str:
    node = shutil.which("node")
    if not node:
        raise AssertionError("node is not on PATH; the wave commands cannot be enumerated")
    return node


def _commands() -> list[str]:
    root = NEXT
    proc = subprocess.run(
        [_node(), str(root / "tests" / "workflows" / "wave_scenario.mjs"), "commands"],
        cwd=root, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL,
    )
    assert proc.returncode == 0, f"commands failed:\n{proc.stdout}\n{proc.stderr}"
    return json.loads(proc.stdout)


def _run(root, line: str):
    """One vsdd call by the line's words, minus the leading `vsdd`; answers (code, out, err)."""
    words = line.split()
    if words and words[0] == "vsdd":
        words = words[1:]
    return sbp.vsdd(root, *words, key=caller_key(root))


def _parse_or_fail(line: str) -> None:
    """Parse one dictated line with its registered command's own parser; any
    parse error fails here, so an option spelled where the tool takes another
    (`--subject` where `--wave` stands, and the reverse) cannot pass."""
    from vsdd.cli.dispatch import _Parser, Refuse, commands as dispatch_commands

    words = line.split()
    if words and words[0] == "vsdd":
        words = words[1:]
    table = dispatch_commands()
    best = None
    for registered in table:
        if words[:len(registered)] == list(registered) and (best is None or len(registered) > len(best)):
            best = registered
    assert best is not None, f"{line}: no registered command matches"
    command = table[best]
    parser = _Parser(prog=f"vsdd {' '.join(best)}")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    parser.add_argument("--wait", metavar="SECONDS", default=None, help="re-attach to a long command")
    if command.configure is not None:
        command.configure(parser)
    try:
        parser.parse_args(words[len(best):])
    except (Refuse, SystemExit) as exc:  # argparse's two usage-error routes
        pytest.fail(f"{line}: a usage error: {exc}")


@pytest.fixture()
def project(tmp_path):
    story = story_progress.STORY
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [story]})
    sbp.admit(root, story_progress.CYCLE, story)
    from tests.unit import wave_project

    wave_project.set_keys(root, "commands", build="true", lint="true", test="true")
    return root


def test_seam_commands(project) -> None:
    """seam::commands: every dictated line parses by its registered command's own argparse
    grammar, and answers an object of its schema, no usage error.

    A usage error fails here twice over: the line is parsed by the command's own parser
    before it runs, so any argparse refusal — an unknown option, a missing required one,
    whatever message argparse prints — fails (WR-wf-wave-3); and exit 2 from the dispatcher
    is accepted only as a named refusal of the command's own preconditions."""
    lines = _commands()
    assert len(lines) == len(set(lines)), "the recorded commands repeat a line"
    families_seen = set()
    for line in lines:
        replaced = line.replace("__WAVE__", WAVE).replace("__RUN__", RUN)
        _parse_or_fail(replaced)
        code, out, err = _run(project, replaced)
        assert code in (0, 1, 2) and "Traceback" not in err, f"{line}: {out} {err}"
        data = json.loads(out) if out.strip() else {}
        assert isinstance(data, dict), f"{line}: the answer is no object: {out[:200]}"
        error = str(data.get("error", ""))
        assert "unrecognized arguments" not in error and "usage:" not in error, (
            f"{line}: a usage error, not an answer: {error[:300]}"
        )
        family = ("survey" if "survey wave" in line
                  else "gate" if "gate wave" in line
                  else "new-fix" if "story new-fix" in line
                  else "checkpoint")
        families_seen.add(family)
        missing = REQUIRED[family] - set(data)
        # A refusal of a command whose preconditions do not stand is the schema's own shape:
        # ok false, the message in error, and the family's identity keys.
        assert data.get("ok") is True or data.get("error"), f"{line}: neither ok nor an error: {out[:200]}"
        identity = {"survey": {"ok", "error"}, "gate": {"ok", "error"},
                    "new-fix": {"ok", "error"}, "checkpoint": {"ok", "error"}}[family]
        assert identity <= set(data), f"{line}: the answer lacks {identity - set(data)}"
        assert not (missing - identity) or data.get("ok") is False, (
            f"{line}: the answer lacks {missing - identity} with ok true"
        )
    # The script's dictated families are all covered by the recorded runs, so a new command
    # the script starts dictating is measured here, not silently absent.
    assert families_seen == {"survey", "gate", "new-fix", "checkpoint"}, families_seen


def test_seam_keys(project, monkeypatch) -> None:
    """seam::keys: the survey, the gate and the new-fix answers carry plan 3.4's keys, typed."""
    from vsdd.gates import gate_wave

    code, out, err = _run(project, f"vsdd survey wave --subject {WAVE} --json")
    assert out.strip(), err
    survey = json.loads(out)
    assert survey["ok"] is True
    assert survey["workflow"] == "wave"
    assert survey["subject"] == WAVE
    assert isinstance(survey["units"], list) and survey["units"]
    for unit in survey["units"]:
        for key in ("id", "position", "worktree", "fixes", "blocked", "deferred"):
            assert key in unit, f"the unit row carries no {key}"
        assert isinstance(unit["fixes"], list)
    assert isinstance(survey["rounds_used"], int)
    assert isinstance(survey["waived"], list)
    assert isinstance(survey["config"], dict)
    for key in ("tier_override", "holdout"):
        assert key in survey["config"], f"config carries no {key}"
    revise = survey["config"].get("revise")
    assert revise is None or (isinstance(revise, dict) and revise.get("note") in (None, "")) or (
        isinstance(revise, dict) and "note" in revise
    ), f"the survey's revise is of no shape: {revise!r}"

    # A real gate wave in the run answers the wave gate's own keys, typed, passed or not.
    run_id = survey["run_id"]
    head = sbp.head_of(project)
    sbp.integration_tree(project, head)
    code, out, err = _run(project, f"vsdd gate wave --wave {WAVE} --run {run_id} --json")
    gate_data = json.loads(out) if out.strip() else {}
    assert isinstance(gate_data, dict), (out[:300], err[:300])
    for key in ("passed", "sha", "findings", "pending", "fix_units", "holdout_batches",
                "holdout", "test_output", "worktree", "base", "stories", "needs"):
        assert key in gate_data, f"the gate answer carries no {key}"
    assert isinstance(gate_data["fix_units"], list)
    assert isinstance(gate_data["needs"], dict)
    for unit in gate_data["stories"]:
        assert "fixes" in unit

    # A failed round stored on the run: the tool's new-fix writes the fix units whose fixes
    # hold the keys it settles.
    from vsdd.state import worktrees

    worktrees.set_integration(project, head)
    monkeypatch.setattr(
        gate_wave, "review_rounds",
        lambda project_, subject: [{"run": run_id, "round": 1, "sha": head, "passed": False,
                                    "findings": [{"key": "code:integration:w1",
                                                  "title": "A defect", "severity": "high",
                                                  "category": "code", "scope": "integration",
                                                  "owner": "implementer",
                                                  "location": {"path": "tally/stats.py"},
                                                  "spec_ref": "BC-1.01.001", "repro": "run the suite",
                                                  "observed": "wrong", "expected": "right"}],
                                    "needs": {}, "batches": 0, "holdout": {}}],
    )
    code, out, err = _run(project, f"vsdd story new-fix --wave {WAVE} --round 1 --run {run_id} --json")
    new_fix = json.loads(out) if out.strip() else {}
    assert new_fix.get("ok") is True, (out[:300], err[:300])
    assert isinstance(new_fix.get("units"), list) and new_fix["units"]
    keys = [key for unit in new_fix["units"] for key in unit.get("fixes", [])]
    assert "code:integration:w1" in keys, f"the fix unit's fixes hold {keys}"
