"""The outcome mapping, by the row order of plan survey-2.md 3.5 (sections 5
and 7). Nothing in this module writes: ``assess`` is read-only."""

from __future__ import annotations

import json
from pathlib import Path

from . import story_progress, story_ready
from .story_ready import make_project as make_story_project

from vsdd.state import unit_outcome
from vsdd.state.cycles import closure_read, closure_update
from vsdd.state.runs import run_end, run_open
from vsdd.state.store import now as now_stamp

STORY = story_progress.STORY
CYCLE = story_progress.CYCLE
IMPL = "vsdd-factory:implementer"


def _ready(tmp_path):
    root = make_story_project(tmp_path)
    key = story_ready.write_caller(root)
    environ = {"HOME": str(Path(root).parent), "VSDD_CALLER": key}
    code, out, err = story_ready.run_vsdd(
        root, "survey", "story", "--subject", STORY, "--json", environ=environ
    )
    assert code == 0, err
    return root, json.loads(out)["run_id"]


def _assess(root, run_id, **kw):
    return unit_outcome.assess(root, run=run_id, cycle=CYCLE, story=STORY, **kw)


def _closure_pointer(root, ident):
    closure_update(
        root, CYCLE, "story", STORY,
        lambda record: record.update({"decision": ident}),
    )


def test_other_delivery_states_open_nothing(tmp_path):
    """VSA-09: a delivery state that is not `merged` opens nothing; the next
    run retries."""
    root, run_id = _ready(tmp_path)
    for state in ("checkout_dirty", "ci_failed", "review_stale", "conflict"):
        story_progress.delivery(root, state=state, detail="the repair step reads this")
        assessed = _assess(root, run_id)
        assert assessed["decision"] is None, state
        assert assessed["position"] == "ready"


def test_blocked_step_kinds(tmp_path):
    root, run_id = _ready(tmp_path)
    story_progress.step(
        root, run_id, "implement", status="blocked",
        blocked={"kind": "spec_gap", "reason": "the contract says otherwise"},
    )
    assessed = _assess(root, run_id)
    assert assessed["decision"]["kind"] == "spec-gap"
    assert assessed["decision"]["id"] == "spec-gap.S-9.01"

    root2, run2 = _ready(tmp_path / "b")
    story_progress.step(
        root2, run2, "implement", status="blocked",
        blocked={"kind": "reviewer_blocked", "reason": "declined the material"},
    )
    assert _assess(root2, run2)["decision"]["kind"] == "blocked"
    assert _assess(root2, run2)["decision"]["reason"] == "reviewer"

    root3, run3 = _ready(tmp_path / "c")
    story_progress.step(
        root3, run3, "implement", status="blocked",
        blocked={"kind": "environment", "reason": "no credentials"},
    )
    assert _assess(root3, run3)["decision"]["reason"] == "environment"

    root4, run4 = _ready(tmp_path / "d")
    story_progress.step(root4, run4, "explore", status="needs_spike", summary="needs an experiment")
    assessed = _assess(root4, run4)
    assert assessed["decision"]["kind"] == "blocked"
    assert assessed["decision"]["reason"] == "spike_limit"


def test_superseded_attempt_is_not_final(tmp_path):
    """A "final record" is the highest attempt per step name; the superseded
    one opens nothing (no name is parsed)."""
    root, run_id = _ready(tmp_path)
    story_progress.step(
        root, run_id, "implement", attempt=1, status="blocked",
        blocked={"kind": "spec_gap", "reason": "stale"},
    )
    story_progress.step(root, run_id, "implement", attempt=2, status="done")
    assessed = _assess(root, run_id)
    assert assessed["decision"] is None


def test_verdict_rows(tmp_path, monkeypatch):
    root, run_id = _ready(tmp_path)
    story_progress.fake_verdict(
        monkeypatch, verdict={"outcome": "blocked", "reason": "cap", "passes": 0}
    )
    assessed = _assess(root, run_id)
    assert assessed["decision"]["kind"] == "finding"
    assert assessed["decision"]["id"] == "finding.S-9.01"

    story_progress.fake_verdict(
        monkeypatch, verdict={"outcome": "blocked", "reason": "reviewer_blocked"}
    )
    assert _assess(root, run_id)["decision"]["reason"] == "reviewer"

    story_progress.fake_verdict(
        monkeypatch, verdict={"outcome": "blocked", "reason": "spec_gap"}
    )
    assert _assess(root, run_id)["decision"]["kind"] == "spec-gap"


def test_direct_kept_when_no_pass_ran(tmp_path, monkeypatch):
    """D4: while the unit holds a decision settled `revise` and the run stored
    no record carrying a pass, the verdict rows are skipped."""
    root, run_id = _ready(tmp_path)
    story_progress.decision_open(root, "finding")
    story_progress.decide(root, "finding.S-9.01", "direct", note="try once more")
    _closure_pointer(root, "finding.S-9.01")
    story_progress.fake_verdict(
        monkeypatch, verdict={"outcome": "blocked", "reason": "cap"}
    )
    assessed = _assess(root, run_id)
    assert assessed["decision"] is None
    assert assessed["pointer"] == "finding.S-9.01"

    # A pass ran in this run: the verdict row applies again.
    story_progress.step(root, run_id, "review-a", method="review-story-diff",
                        agent_type="vsdd-factory:adversary", loop_no=2, pass_no=1)
    assert _assess(root, run_id)["decision"]["kind"] == "finding"


def test_one_decision_by_row_order(tmp_path, monkeypatch):
    """A blocked step outranks the verdict's row: one decision per story."""
    root, run_id = _ready(tmp_path)
    story_progress.step(
        root, run_id, "implement", status="blocked",
        blocked={"kind": "environment", "reason": "no credentials"},
    )
    story_progress.fake_verdict(
        monkeypatch, verdict={"outcome": "blocked", "reason": "cap"}
    )
    assessed = _assess(root, run_id)
    assert assessed["decision"]["kind"] == "blocked"
    assert assessed["decision"]["reason"] == "environment"
    assert assessed["failed_runs"] == 0  # a decision from row 2 resets the count


def test_stuck_on_second_run_without_progress(tmp_path):
    root, run1 = _ready(tmp_path)
    assert _assess(root, run1)["decision"] is None  # the first run only retries
    run2 = run_open(root, workflow="story", cycle=CYCLE, session="sess-second-aa",
                    subject=STORY, stories=[STORY])["id"]
    assessed = _assess(root, run2)
    assert assessed["decision"]["reason"] == "stuck"
    assert assessed["failed_runs"] == 2

    # Progress in the second run: a new commit, its red evidence, and the
    # stage entry recording the OLDER commit — the new sha is progress.
    old = story_progress.head(root)
    story_progress.commit(root, {"notes/second.txt": "work"}, "a second commit")
    stamp = now_stamp()
    story_progress.evidence(root, "red")  # the tests rung holds at the new head
    closure_update(
        root, CYCLE, "story", STORY,
        lambda record: record.setdefault("stages", {}).update(
            {"tests": {"state": "done", "sha": old, "at": stamp}}
        ),
    )
    assessed = _assess(root, run2)
    assert assessed["decision"] is None
    assert assessed["failed_runs"] == 0
    assert assessed["progress"] is True


def test_failed_runs_reset_by_progress_and_settlement(tmp_path):
    root, run1 = _ready(tmp_path)
    # Progress: a stage entry stamped inside run1's window; the streak is 0.
    stamp = now_stamp()
    closure_update(
        root, CYCLE, "story", STORY,
        lambda record: record.setdefault("stages", {}).update(
            {"tests": {"state": "done", "sha": story_progress.head(root), "at": stamp}}
        ),
    )
    run_end(root, run1)
    run2 = run_open(root, workflow="story", cycle=CYCLE, session="sess-second-bb",
                    subject=STORY, stories=[STORY])["id"]
    assert unit_outcome.failed_runs(root, CYCLE, STORY, run2, now_stamp()) == 0

    # Without the entry both runs would count as failed.
    closure_update(
        root, CYCLE, "story", STORY,
        lambda record: record["stages"]["tests"].pop("at"),
    )
    assert unit_outcome.failed_runs(root, CYCLE, STORY, run2, now_stamp()) == 2

    # Settlement: runs begun before the newest settled time are not counted.
    story_progress.decision_open(root, "blocked", reason="environment")
    settled = story_progress.decide(root, "blocked.S-9.01", "retry")
    assert run_started(root, run1) <= settled["settled"]
    assert unit_outcome.failed_runs(root, CYCLE, STORY, run2, now_stamp()) == 1


def run_started(root, run_id) -> str:
    from vsdd.state.runs import run_read

    return str(run_read(root, run_id)["start"])


def test_stage_entries_carry_commit_and_artifacts(tmp_path):
    root, run_id = _ready(tmp_path)
    head = story_progress.head(root)
    story_progress.evidence(root, "green", patch_id="p" * 40)  # the rung holds
    story_progress.step(
        root, run_id, "implement", artifacts=["build/report.xml"],
        gates=[story_progress.gate_entry("green", head)],
    )
    assessed = _assess(root, run_id)
    entry = assessed["stages"]["implement"]
    assert entry["sha"] == head
    assert entry["artifacts"] == ["build/report.xml"]
    assert entry["state"] == "done"


def test_verdict_and_flaky_copied(tmp_path, monkeypatch):
    root, run_id = _ready(tmp_path)
    story_progress.evidence(root, "green", patch_id="p" * 40, flaky=["tests/test_b.py"])
    story_progress.step(
        root, run_id, "implement",
        gates=[story_progress.gate_entry("green", story_progress.head(root),
                                         flaky=["tests/test_a.py"])],
    )
    closure_form = {"outcome": "converged", "passes": 2, "head": "h", "rounds_used": 2}
    story_progress.fake_verdict(monkeypatch, summary=closure_form)
    assessed = _assess(root, run_id)
    assert assessed["flaky"] == ["tests/test_b.py", "tests/test_a.py"]
    assert assessed["verdict"] == closure_form


def test_entry_untouched_when_sha_unchanged(tmp_path):
    """Progress is False while the stage entry names the commit it already
    recorded — the checkpoint leaves such an entry (and its `at`) alone."""
    root, run_id = _ready(tmp_path)
    head = story_progress.head(root)
    closure_update(
        root, CYCLE, "story", STORY,
        lambda record: record.setdefault("stages", {}).update(
            {"tests": {"state": "done", "sha": head, "at": "2026-01-01T00:00:00Z"}}
        ),
    )
    story_progress.evidence(root, "red")
    assessed = _assess(root, run_id)
    assert assessed["stages"]["tests"]["sha"] == head
    assert assessed["progress"] is False


def test_closure_verdict_kept_without_passes(tmp_path, monkeypatch):
    """A fresh clone with no run records must not hand the checkpoint a
    verdict: `summary` is None and the stored one stays (PL4-4)."""
    root, run_id = _ready(tmp_path)
    stored = {"outcome": "converged", "passes": 2, "head": "h", "rounds_used": 3}
    closure_update(
        root, CYCLE, "story", STORY,
        lambda record: record.update({"verdict": dict(stored)}),
    )
    assessed = _assess(root, run_id)
    assert assessed["verdict"] is None
    assert closure_read(root, CYCLE, "story", STORY)["verdict"] == stored


def test_delivered_assessment(tmp_path, monkeypatch):
    """Delivered: `deliver` at the merged sha, `review` at the verdict's head
    when the tool verdict is converged, no decision, and no evidence read
    (the worktree may be gone)."""
    root, run_id = _ready(tmp_path)
    head = "a" * 40
    closure_update(
        root, CYCLE, "story", STORY,
        lambda record: record.setdefault("delivery", {}).update({"merged_sha": head}),
    )
    story_progress.fake_verdict(
        monkeypatch, verdict={"outcome": "converged", "head": "b" * 40}
    )
    assessed = _assess(root, run_id)
    assert assessed["decision"] is None
    assert assessed["stages"]["deliver"]["sha"] == head
    assert assessed["stages"]["review"]["sha"] == "b" * 40
    assert assessed["position"] == "delivered"
    assert assessed["progress"] is True  # the deliver entry is new

    # Without a converged verdict the review entry is not written.
    root2, run2 = _ready(tmp_path / "plain")
    closure_update(
        root2, CYCLE, "story", STORY,
        lambda record: record.setdefault("delivery", {}).update({"merged_sha": head}),
    )
    story_progress.fake_verdict(monkeypatch, verdict={"outcome": "failed", "head": ""})
    assessed = _assess(root2, run2)
    assert list(assessed["stages"]) == ["deliver"]
