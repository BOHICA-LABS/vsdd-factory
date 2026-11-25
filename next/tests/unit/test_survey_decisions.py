"""The survey's decision check, the re-measure in the command, and the unit
fields that read decisions (plan survey-2.md 3.1, 3.3, section 7; D6, D8,
P3OPS-09, P3REQ-06, S5P-N1, S5P-N11)."""

from __future__ import annotations

import json
from pathlib import Path

from . import gate_project, story_progress, story_ready
from .story_ready import make_project as make_story_project

from vsdd.state.cycles import closure_update, closure_read
from vsdd.state.gate_evidence import evidence_dir
from vsdd.state.locks import lock_entries
from vsdd.state.runs import run_read
from vsdd.state.verdicts import summary as verdict_summary

STORY = story_progress.STORY
CYCLE = story_progress.CYCLE
ADVERSARY = "vsdd-factory:adversary"
REVIEW = "review-story-diff"


def _survey(root, *extra, expect=0):
    key = story_ready.write_caller(root)
    environ = {"HOME": str(Path(root).parent), "VSDD_CALLER": key}
    code, out, err = story_ready.run_vsdd(
        root, "survey", "story", "--subject", STORY, "--json", *extra, environ=environ
    )
    assert code == expect, (code, out, err)
    return json.loads(out) if out.strip() else {}


def _entries_at_head(root):
    sha = story_progress.head(root)
    closure_update(
        root,
        CYCLE,
        "story",
        STORY,
        lambda record: record.update(
            {
                "stages": {
                    "tests": {"state": "done", "sha": sha},
                    "implement": {"state": "done", "sha": sha},
                }
            }
        ),
    )
    return sha


# ---------------------------------------------------------- the decision check


def test_survey_refuses_open_decision(tmp_path):
    root = make_story_project(tmp_path)
    story_progress.decision_open(root, "finding")
    data = _survey(root, expect=1)
    assert data["ok"] is False
    assert "story S-9.01 waits on decision finding.S-9.01" in data["error"]
    assert "vsdd decide finding.S-9.01" in data["error"]
    assert ".factory/cycles/c-1/decisions/finding.S-9.01.md" in data["error"]
    assert data["run_id"] == "" and data["units"] == []
    assert lock_entries(root) == []  # refused before the lock, nothing written


def test_survey_refuses_descoped(tmp_path):
    root = make_story_project(tmp_path)
    story_progress.decision_open(root, "finding")
    story_progress.decide(root, "finding.S-9.01", "descope")
    data = _survey(root, expect=1)
    assert data["ok"] is False
    assert "story S-9.01 was descoped by decision finding.S-9.01" in data["error"]
    assert lock_entries(root) == []


def test_a_settled_decision_is_named_by_the_closure(tmp_path):
    """A revised (direct) decision does not wait: the closure names it and the
    unit carries its guidance (D4, P3OPS-09)."""
    root = make_story_project(tmp_path)
    story_progress.decision_open(root, "finding")
    story_progress.decide(root, "finding.S-9.01", "direct", note="trim the scope")
    closure_update(
        root, CYCLE, "story", STORY,
        lambda record: record.update({"decision": "finding.S-9.01"}),
    )
    data = _survey(root)
    unit = data["units"][0]
    assert unit["guidance"] == "trim the scope"
    assert unit["blocked"]["decision"] == "finding.S-9.01"
    assert unit["blocked"]["open"] is False


# ------------------------------------------------- the re-measure in the survey


def test_survey_pending_keeps_run_and_lock(tmp_path, monkeypatch):
    root = make_story_project(tmp_path)
    _survey(root)  # admits the story: branch, worktree, live run
    _entries_at_head(root)
    story_progress.evidence(root, "red")
    calls = []

    def green(root, subject, run, *, wait=None, retry=""):
        calls.append(run)
        return {"ok": True, "state": "pending", "retry": retry}

    story_progress.fake_gate(monkeypatch, green=green)
    first = _survey(root)
    assert first == {"ok": True, "state": "pending", "retry": first["retry"]}
    assert "survey story" in first["retry"] and STORY in first["retry"]
    assert len(calls) == 1
    entries = lock_entries(root)
    assert entries and entries[0]["run"]
    run_id = entries[0]["run"]  # the pending answer names no run; the lock does
    assert run_read(root, run_id)["ended"] == ""  # the run stands

    # The clerk re-runs the command: the job finished, the same run answers.
    story_progress.evidence(root, "green", patch_id="p" * 40)
    second = _survey(root)
    assert second["ok"] is True and second["run_id"] == run_id
    assert second["units"][0]["position"] == "green"


def test_survey_remeasure_failure_releases_lock(tmp_path, monkeypatch):
    """The loud one: exit 1, the gate named, no lock entry, the run ended."""
    root = make_story_project(tmp_path)
    _survey(root)  # admits the story
    _entries_at_head(root)
    story_progress.evidence(root, "red")
    story_progress.fake_gate(
        monkeypatch,
        green=lambda *a, **kw: {"ok": False, "error": "the suite would not start"},
    )
    data = _survey(root, expect=1)
    assert data["ok"] is False
    assert "green" in data["error"] and "the suite would not start" in data["error"]
    assert data["run_id"] == "" and data["units"] == []
    assert lock_entries(root) == []
    # The run the answer names is empty, so the run that was opened is read
    # from the lock's history: it ended.
    ended = [record for record in _all_runs(root) if record.get("ended")]
    assert ended


def _all_runs(root):
    from vsdd.state.runs import runs_list

    return runs_list(root)


def test_survey_wait_zero_is_pending_at_once(tmp_path):
    """The real green gate: ``--wait 0`` answers pending within seconds."""
    root, run_id = gate_project.make_project(tmp_path)
    head = _implemented(root, run_id)
    import time

    started = time.monotonic()
    data = _survey(root, "--wait", "0")
    elapsed = time.monotonic() - started
    assert data == {"ok": True, "state": "pending", "retry": data["retry"]}
    # The answer is at once, not a wait on the job: a regression that waits
    # would take the default 100 s (finding S4R-survey-2-9).
    assert elapsed < 30, f"--wait 0 answered after {elapsed:.1f}s"

    # The clerk's re-run waits for the job and returns the survey.
    data = _survey(root, "--wait", "120")
    assert data["ok"] is True
    unit = data["units"][0]
    assert unit["position"] == "green"
    green = evidence_dir(root, STORY) / f"green.{head[:12]}.json"
    assert green.is_file()


def test_survey_remeasures_with_real_green_gate(tmp_path):
    """The real green gate over the tally sample, one run: the survey attaches
    to the gate's own job and answers the survey once it passes."""
    root, run_id = gate_project.make_project(tmp_path)
    _implemented(root, run_id)
    data = _survey(root, "--wait", "120")
    assert data["ok"] is True
    assert data["units"][0]["position"] == "green"


def _implemented(root, run_id) -> str:
    """Red recorded, the stub implemented; the stage entries at the head the
    green gate will measure. Returns that head."""
    head = gate_project.red_commit(root)
    code, red, err = gate_project.run_gate(
        root, "gate", "red", "--story", STORY, "--run", run_id,
        env=gate_project.env_with(root, gate_project.TEST_WRITER),
    )
    assert code == 0 and red["passed"], err
    head = gate_project.commit_story(
        root, {"tally/blade.py": gate_project.BLADE_FIXED}, "implement the behaviour"
    )
    # The tests stage holds at the head: the red evidence covers the head by
    # ancestry, and the implement stage is done at it.
    closure_update(
        root,
        CYCLE,
        "story",
        STORY,
        lambda record: record.update(
            {
                "stages": {
                    "tests": {"state": "done", "sha": head},
                    "implement": {"state": "done", "sha": head},
                }
            }
        ),
    )
    return head


# ------------------------------------------------------------- the unit fields


def test_unit_waived_is_g3s_list(tmp_path):
    root = make_story_project(tmp_path)
    story_progress.decision_open(root, "finding")
    story_progress.decide(root, "finding.S-9.01", "waive", values=[("key", "F-1 F-2")],
                          note="accepted")
    data = _survey(root)
    assert data["units"][0]["waived"] == ["F-1", "F-2"]


def test_unit_guidance_and_owed_pass(tmp_path):
    root = make_story_project(tmp_path)
    story_progress.decision_open(root, "finding")
    story_progress.decide(root, "finding.S-9.01", "direct", note="trim the scope")
    closure_update(
        root, CYCLE, "story", STORY,
        lambda record: record.update({"decision": "finding.S-9.01"}),
    )
    data = _survey(root)
    unit = data["units"][0]
    assert unit["guidance"] == "trim the scope"
    # A direct grants exactly one more round, so the counter is capped at
    # cap - 1 whatever the runs used (P3OPS-09): the closure verdict says 9.
    closure_update(
        root, CYCLE, "story", STORY,
        lambda record: record.setdefault(
            "verdict", {"outcome": "converged", "passes": 1}
        ).update({"rounds_used": 9}),
    )
    unit = _survey(root)["units"][0]
    assert unit["rounds_used"] == 2  # convergence.passes is 3 in the sample


def test_rounds_used_after_a_later_loop(tmp_path):
    """Loop 1 used three passes and a later loop one: the unit and the
    closure verdict both say 3 (the count never shrinks)."""
    root = make_story_project(tmp_path)
    run_id = _survey(root)["run_id"]
    head = story_progress.head(root)
    for pass_no in (1, 2, 3):
        story_progress.step(
            root, run_id, "review-a-l1-p", method=REVIEW, agent_type=ADVERSARY,
            loop_no=1, pass_no=pass_no, attempt=pass_no,
            data=_review_data(head),
        )
    story_progress.step(
        root, run_id, "review-a-l2-p1", method=REVIEW, agent_type=ADVERSARY,
        loop_no=2, pass_no=1,
        data=_review_data(head),
    )
    unit = _survey(root)["units"][0]
    assert unit["rounds_used"] == 3
    assert verdict_summary(root, STORY)["rounds_used"] == 3


def _review_data(head_sha):
    return {
        "reviewed_sha": head_sha,
        "findings": [],
        "claim_checks": [],
        "coverage": [{"item": "AC-1", "state": "checked", "note": "n"}],
    }


def test_unit_paths(tmp_path):
    """S5P-N1, S5P-N11: the tool owns the paths the methods need."""
    root = make_story_project(tmp_path)
    (root / ".factory" / "specs" / "architecture").mkdir(parents=True, exist_ok=True)
    (root / ".factory" / "specs" / "architecture" / "conventions.md").write_text(
        "# Conventions\n", encoding="utf-8"
    )
    from vsdd.state.artifacts import path_for
    from vsdd.state.story_unit import build

    data = _survey(root)
    unit = data["units"][0]
    _kind, rel = path_for("BC-1.00.001")
    assert unit["bc_paths"] == [str(Path(root) / rel)]
    assert unit["bcs"] == ["BC-1.00.001"]  # the order of one, kept
    assert unit["conventions"] == str(
        root / ".factory" / "specs" / "architecture" / "conventions.md"
    )
    assert unit["demo_dir"] == str(root / ".factory" / "demo" / CYCLE / STORY)
    assert not (root / ".factory" / "demo").exists()  # not created by the survey

    # A project without conventions carries the empty path, like review_rules.
    (root / ".factory" / "specs" / "architecture" / "conventions.md").unlink()
    unit = build(root, CYCLE, STORY)
    assert unit["conventions"] == ""

    # An id of a shape no kind derives leaves an empty path in its place, in
    # order (finding S4R-survey-2-9).
    story_rel = Path(".factory") / "stories" / "E-9" / f"{STORY}.md"
    text = (root / story_rel).read_text(encoding="utf-8")
    assert path_for("SHAPELESS") is None
    (root / story_rel).write_text(
        text.replace("contracts: [BC-1.00.001]", "contracts: [BC-1.00.001, SHAPELESS]"),
        encoding="utf-8",
    )
    unit = build(root, CYCLE, STORY)
    assert unit["bc_paths"] == [str(Path(root) / path_for("BC-1.00.001")[1]), ""]
    assert unit["bcs"] == ["BC-1.00.001", "SHAPELESS"]
