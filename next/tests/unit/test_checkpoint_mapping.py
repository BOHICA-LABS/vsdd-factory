"""The checkpoint's mapping of records and evidence to closures and
decisions (plan survey-2.md 3.2, section 7; D4, D5, P3COV-06, VSA-09)."""

from __future__ import annotations

import json
from pathlib import Path

from . import story_progress, story_ready
from .story_ready import make_project as make_story_project

from vsdd.state.cycles import closure_read
from vsdd.state.gate_evidence import evidence_dir
from vsdd.state.runs import run_read

STORY = story_progress.STORY
CYCLE = story_progress.CYCLE


def _survey(root, *extra):
    key = story_ready.write_caller(root)
    environ = {"HOME": str(Path(root).parent), "VSDD_CALLER": key}
    code, out, err = story_ready.run_vsdd(
        root, "survey", "story", "--subject", STORY, "--json", *extra, environ=environ
    )
    assert code == 0, (out, err)
    return json.loads(out)


def _checkpoint(root, run_id, *extra):
    key = story_ready.write_caller(root)
    environ = {"HOME": str(Path(root).parent), "VSDD_CALLER": key}
    code, out, err = story_ready.run_vsdd(
        root, "checkpoint", "story", "--run", run_id, *extra, "--json", environ=environ
    )
    return code, (json.loads(out) if out.strip() else {}), err


def _events(root) -> list[str]:
    directory = root / ".factory" / "local" / "events"
    if not directory.is_dir():
        return []
    return [
        line
        for path in sorted(directory.glob("*.jsonl"))
        for line in path.read_text(encoding="utf-8").splitlines()
    ]


def test_checkpoint_opens_finding_and_reports_it(tmp_path):
    root = make_story_project(tmp_path)
    survey = _survey(root)
    run_id = survey["run_id"]
    story_progress.step(
        root, run_id, "review-a", method="review-story-diff",
        agent_type="vsdd-factory:adversary", loop_no=1, pass_no=1,
        data={"reviewed_sha": story_progress.head(root), "findings": [],
              "claim_checks": [], "coverage": []},
    )
    # The verdict at the cap: the mapping's row 3 opens `finding`.
    from vsdd.state import story_unit

    verdict = {"outcome": "blocked", "reason": "cap", "passes": 0, "rounds_used": 1}
    original = story_unit.tool_verdict
    story_unit.tool_verdict = lambda root_, story_: dict(verdict)
    try:
        code, data, _err = _checkpoint(root, run_id)
    finally:
        story_unit.tool_verdict = original
    assert code == 0 and data["ok"] is True, data
    assert data["decisions"] == [
        {
            "id": f"finding.{STORY}",
            "kind": "finding",
            "summary": "the review loop ended blocked at the cap",
        }
    ]
    closure = closure_read(root, CYCLE, "story", STORY)
    assert closure["decision"] == f"finding.{STORY}"
    assert (root / ".factory" / "cycles" / CYCLE / "decisions" / f"finding.{STORY}.md").is_file()
    # The survey now refuses the story until the decision is settled.
    after = _survey_after_refusal(root)
    assert after["ok"] is False and f"finding.{STORY}" in after["error"]


def _survey_after_refusal(root):
    key = story_ready.write_caller(root)
    environ = {"HOME": str(Path(root).parent), "VSDD_CALLER": key}
    code, out, _err = story_ready.run_vsdd(
        root, "survey", "story", "--subject", STORY, "--json", environ=environ
    )
    return json.loads(out)


def test_checkpoint_set_notify_channel_is_logged_not_sent(tmp_path):
    """P3COV-06 at slice depth: a set channel is logged as `notify.failed`,
    never silent, and nothing is sent."""
    root = make_story_project(tmp_path)
    from ._repo import set_keys

    set_keys(root, "notify", channel="github-issue")
    survey = _survey(root)
    run_id = survey["run_id"]
    story_progress.step(
        root, run_id, "implement", status="blocked",
        blocked={"kind": "environment", "reason": "no credentials"},
    )
    code, data, _err = _checkpoint(root, run_id)
    assert code == 0, data
    assert data["decisions"][0]["id"] == f"blocked.{STORY}"
    logged = [line for line in _events(root) if '"notify.failed"' in line]
    assert logged, "a set channel must be logged, not silent"
    assert f"blocked.{STORY}" in logged[0]


def test_checkpoint_first_failure_partial_second_stuck(tmp_path):
    """D5: the first run without progress opens nothing; the second opens
    `stuck`, and the status reads `blocked`."""
    root = make_story_project(tmp_path)
    first = _survey(root)
    code, data, _err = _checkpoint(root, first["run_id"])
    assert code == 0
    assert data["decisions"] == [] and data["status"] == "partial"
    second = _survey(root)
    story_progress.commit(root, {"notes/two.txt": "two"}, "a second run's commit")
    code, data, _err = _checkpoint(root, second["run_id"])
    assert code == 0
    assert data["status"] == "blocked"
    assert [row["id"] for row in data["decisions"]] == [f"blocked.{STORY}"]
    assert data["decisions"][0]["kind"] == "blocked"
    closure = closure_read(root, CYCLE, "story", STORY)
    assert closure["decision"] == f"blocked.{STORY}"
    packet = (root / ".factory" / "cycles" / CYCLE / "decisions" / f"blocked.{STORY}.md").read_text(
        encoding="utf-8"
    )
    assert "stuck" in packet


def test_checkpoint_delivered_closes_drops_evidence_keeps_verdict(tmp_path):
    root = make_story_project(tmp_path)
    survey = _survey(root)
    run_id = survey["run_id"]
    head = story_progress.head(root)
    stored = {"outcome": "converged", "passes": 2, "head": head, "rounds_used": 2}
    from vsdd.state.cycles import closure_update

    story_progress.evidence(root, "red")  # D35: the close reads these before
    story_progress.evidence(root, "green")  # it drops them
    closure_update(
        root, CYCLE, "story", STORY,
        lambda record: record.update(
            {
                "verdict": dict(stored),
                "delivery": {**(record.get("delivery") or {}),
                             "merged_sha": head, "head": head},
            }
        ),
    )
    code, data, _err = _checkpoint(root, run_id, "--subject", STORY)
    assert code == 0 and data["status"] == "done", data
    closure = closure_read(root, CYCLE, "story", STORY)
    assert closure["state"] == "closed" and closure["position"] == "delivered"
    assert closure["stages"]["deliver"]["sha"] == head
    assert closure["stages"]["tests"]["sha"] == head  # the D35 entries, written
    assert closure["stages"]["implement"]["sha"] == head  # from the dropped evidence
    assert closure["verdict"] == stored  # a stored verdict survives the close
    assert not evidence_dir(root, STORY).exists()  # the evidence drops


def test_checkpoint_ended_run_opens_nothing(tmp_path):
    root = make_story_project(tmp_path)
    survey = _survey(root)
    run_id = survey["run_id"]
    story_progress.step(
        root, run_id, "implement", status="blocked",
        blocked={"kind": "environment", "reason": "no credentials"},
    )
    from vsdd.state.locks import lock_release

    lock_release(root, force=True)
    from vsdd.state.runs import run_end

    run_end(root, run_id)
    code, data, _err = _checkpoint(root, run_id)
    assert code == 0 and data["ok"] is True
    assert data["decisions"] == []  # D8: an ended run is written nothing
    assert data["progress"] is False
    assert not (root / ".factory" / "cycles" / CYCLE / "decisions" / f"blocked.{STORY}.md").exists()


def test_checkpoint_flush_failure_after_decision_is_loud(tmp_path, monkeypatch):
    """A decision opened and a flush that fails: exit 1, both named, the lock
    released, the decision kept."""
    root = make_story_project(tmp_path)
    survey = _survey(root)
    run_id = survey["run_id"]
    story_progress.step(
        root, run_id, "implement", status="blocked",
        blocked={"kind": "environment", "reason": "no credentials"},
    )
    from vsdd.state import commits

    def broken_flush(root_, reason, run=""):
        return {"ok": False, "state": "failed", "commit": "", "files": [],
                "rejected": [], "error": "disk full"}

    monkeypatch.setattr(commits, "flush", broken_flush)
    code, data, _err = _checkpoint(root, run_id)
    assert code == 1 and data["ok"] is False
    assert "disk full" in data["error"]
    assert data["decisions"][0]["id"] == f"blocked.{STORY}"  # the decision stands
    from vsdd.state.locks import lock_entries

    assert lock_entries(root) == []
    assert run_read(root, run_id)["ended"]


def test_cli_blocked_story_round_trip(tmp_path):
    """The whole circle through the CLI: survey, a blocked record, checkpoint,
    a refused survey, `retry`, survey."""
    root = make_story_project(tmp_path)
    first = _survey(root)
    run_id = first["run_id"]
    story_progress.step(
        root, run_id, "implement", status="blocked",
        blocked={"kind": "environment", "reason": "no credentials"},
    )
    code, data, _err = _checkpoint(root, run_id)
    assert code == 0 and data["decisions"][0]["kind"] == "blocked"

    refused = _survey_after_refusal(root)
    assert refused["ok"] is False and "waits on decision blocked.S-9.01" in refused["error"]

    story_progress.decide(root, f"blocked.{STORY}", "retry")
    again = _survey(root)
    assert again["ok"] is True and again["run_id"]
    unit = again["units"][0]
    assert unit["blocked"]["decision"] == f"blocked.{STORY}"
    assert unit["blocked"]["open"] is False  # settled: the survey runs on


def test_checkpoint_keeps_direct_without_pass(tmp_path, monkeypatch):
    """D4: after a person's direct, a later run that stored a fix record but
    no pass keeps the closure's pointer — the checkpoint neither clears it nor
    reopens `finding` before the granted pass has run."""
    root = make_story_project(tmp_path)
    survey = _survey(root)
    run_id = survey["run_id"]
    story_progress.step(
        root, run_id, "review-a", method="review-story-diff",
        agent_type="vsdd-factory:adversary", loop_no=1, pass_no=1,
        data={"reviewed_sha": story_progress.head(root), "findings": [],
              "claim_checks": [], "coverage": []},
    )
    story_progress.fake_verdict(monkeypatch, verdict={"outcome": "blocked", "reason": "cap"})
    code, data, _err = _checkpoint(root, run_id)
    assert code == 0 and data["decisions"][0]["id"] == f"finding.{STORY}"

    story_progress.decide(root, f"finding.{STORY}", "direct", note="one more round")
    second = _survey(root)  # the direct runs on: the closure names it
    story_progress.step(root, second["run_id"], "fix-findings")  # a record, no pass
    code, data, _err = _checkpoint(root, second["run_id"])
    assert code == 0 and data["decisions"] == []  # row 3 skipped: no pass ran
    closure = closure_read(root, CYCLE, "story", STORY)
    assert closure["decision"] == f"finding.{STORY}"  # the direct is kept (D4)


def test_checkpoint_leaves_pointer_without_records(tmp_path):
    """D4's other branch: a run that stored no step record at all leaves the
    closure's pointer as it stands — a run that died early undoes nothing."""
    root = make_story_project(tmp_path)
    story_progress.decision_open(root, "finding")
    story_progress.decide(root, f"finding.{STORY}", "direct", note="one more round")
    from vsdd.state.cycles import closure_update

    closure_update(
        root, CYCLE, "story", STORY,
        lambda record: record.update({"decision": f"finding.{STORY}"}),
    )
    survey = _survey(root)
    code, data, _err = _checkpoint(root, survey["run_id"])
    assert code == 0 and data["decisions"] == []
    closure = closure_read(root, CYCLE, "story", STORY)
    assert closure["decision"] == f"finding.{STORY}"


def test_stage_at_stands_until_progress_and_stuck_opens(tmp_path):
    """D5 on the written closure: the second checkpoint without progress
    leaves the stage entry's `at` alone, so the third finds two stalled runs
    and opens `stuck` — a mutate that re-stamped every entry would make every
    run look like progress, and stuck would never open (S4R-survey-2-2)."""
    root = make_story_project(tmp_path)
    first = _survey(root)  # admits the story: branch, worktree, live run
    story_progress.evidence(root, "red")  # the tests rung holds at the head
    code, data, _err = _checkpoint(root, first["run_id"])
    assert code == 0 and data["status"] == "partial"
    closure = closure_read(root, CYCLE, "story", STORY)
    first_at = closure["stages"]["tests"]["at"]
    assert first_at

    import time

    time.sleep(1.05)  # whole-second stamps: run 2 must begin after that `at`
    second = _survey(root)
    code, data, _err = _checkpoint(root, second["run_id"])
    assert code == 0 and data["progress"] is False
    closure = closure_read(root, CYCLE, "story", STORY)
    assert closure["stages"]["tests"]["at"] == first_at  # the entry keeps its at

    time.sleep(1.05)
    third = _survey(root)
    code, data, _err = _checkpoint(root, third["run_id"])
    assert code == 0
    assert [row["id"] for row in data["decisions"]] == [f"blocked.{STORY}"]
    assert data["status"] == "blocked"


def test_checkpoint_joins_flaky_over_two_checkpoints(tmp_path, monkeypatch):
    """The stored `flaky` list is kept and the new run's passing green entries
    are joined onto it: two checkpoints, two names, both survive (finding
    S4R-survey-2-9)."""
    root = make_story_project(tmp_path)
    survey = _survey(root)
    story_progress.evidence(root, "green", patch_id="p" * 40, flaky=["tests/test_a.py"])
    story_progress.step(
        root, survey["run_id"], "implement",
        gates=[story_progress.gate_entry("green", story_progress.head(root),
                                         flaky=["tests/test_a.py"])],
    )
    code, data, _err = _checkpoint(root, survey["run_id"])
    assert code == 0
    closure = closure_read(root, CYCLE, "story", STORY)
    assert closure["flaky"] == ["tests/test_a.py"]

    second = _survey(root)
    story_progress.evidence(root, "green", patch_id="q" * 40)
    story_progress.step(
        root, second["run_id"], "implement",
        gates=[story_progress.gate_entry("green", story_progress.head(root),
                                         flaky=["tests/test_b.py"])],
    )
    code, data, _err = _checkpoint(root, second["run_id"])
    assert code == 0
    closure = closure_read(root, CYCLE, "story", STORY)
    assert closure["flaky"] == ["tests/test_a.py", "tests/test_b.py"]


def test_checkpoint_leaves_pointer_after_settled_retry(tmp_path):
    """D4's no-records branch proper (finding S4R-survey-2-1): after a settled
    `retry` — not a `revise` — a run that stored no step record at all still
    leaves the closure's pointer; a checkpoint that cleared it would drop a
    person's answer. (The direct test above holds the revise branch.)"""
    root = make_story_project(tmp_path)
    first = _survey(root)
    run_id = first["run_id"]
    story_progress.step(
        root, run_id, "implement", status="blocked",
        blocked={"kind": "environment", "reason": "no credentials"},
    )
    code, data, _err = _checkpoint(root, run_id)
    assert code == 0
    assert [row["id"] for row in data["decisions"]] == [f"blocked.{STORY}"]

    story_progress.decide(root, f"blocked.{STORY}", "retry")
    again = _survey(root)  # the settled decision does not refuse the survey
    assert again["ok"] is True
    code, data, _err = _checkpoint(root, again["run_id"])
    assert code == 0 and data["decisions"] == []
    closure = closure_read(root, CYCLE, "story", STORY)
    assert closure["decision"] == f"blocked.{STORY}"  # the pointer stands


def test_checkpoint_leaves_a_closed_closure_alone(tmp_path):
    """The closed-closure skip (finding S4R-survey-2-4): a checkpoint that
    runs again after a kill does not re-assess a closed closure — the closed
    stamp stands, and only the evidence drop is retried."""
    root = make_story_project(tmp_path)
    survey = _survey(root)
    run_id = survey["run_id"]
    head = "a" * 40
    closed_stamp = "2000-01-01T00:00:00Z"
    from vsdd.state.cycles import closure_update

    closure_update(
        root, CYCLE, "story", STORY,
        lambda record: record.update(
            {
                "state": "closed",
                "closed": closed_stamp,
                "delivery": {**(record.get("delivery") or {}), "merged_sha": head},
            }
        ),
    )
    evidence_dir(root, STORY).mkdir(parents=True, exist_ok=True)
    story_progress.evidence(root, "green", sha=head)  # a real record, then the drop
    code, data, _err = _checkpoint(root, run_id, "--subject", STORY)
    assert code == 0 and data["ok"] is True, data
    closure = closure_read(root, CYCLE, "story", STORY)
    assert closure["state"] == "closed"
    assert closure["closed"] == closed_stamp  # the stamp is not moved again
    assert not evidence_dir(root, STORY).exists()  # the retried drop ran


def test_checkpoint_delivered_writes_tests_and_implement_entries(tmp_path, monkeypatch):
    """D35 (finding PL6-16): the checkpoint that closes a delivered story
    writes the tests and implement entries at the red and green commits —
    the red commit an ancestor of the green one — before review, and a second
    checkpoint leaves the closure file byte for byte the same."""
    root = make_story_project(tmp_path)
    survey = _survey(root)
    run_id = survey["run_id"]
    red_sha = story_progress.commit(root, {"tests/helpers.py": "x"}, "the tests commit")
    story_progress.evidence(root, "red")
    green_sha = story_progress.commit(root, {"src/one.py": "x"}, "the implement commit")
    story_progress.evidence(root, "green")

    from vsdd.state.store import git as run_git
    from vsdd.state.worktrees import story_path

    run_git(story_path(root, STORY), "merge-base", "--is-ancestor", red_sha, green_sha)
    from vsdd.state.cycles import closure_update

    closure_update(
        root, CYCLE, "story", STORY,
        lambda record: record.setdefault("delivery", {}).update(
            {"merged_sha": green_sha, "head": green_sha}
        ),
    )
    import shutil

    shutil.rmtree(story_path(root, STORY))  # delivery removed the worktree
    from vsdd.state import story_unit

    monkeypatch.setattr(
        story_unit, "tool_verdict",
        lambda root_, story_: {"outcome": "converged", "head": "c" * 40},
    )
    code, data, _err = _checkpoint(root, run_id, "--subject", STORY)
    assert code == 0 and data["status"] == "done", data
    closure = closure_read(root, CYCLE, "story", STORY)
    stages = closure["stages"]
    assert list(stages) == ["tests", "implement", "review", "deliver"]
    assert stages["tests"]["sha"] == red_sha
    assert stages["implement"]["sha"] == green_sha
    assert stages["review"]["sha"] == "c" * 40
    assert stages["deliver"]["sha"] == green_sha
    assert stages["tests"]["at"] and stages["implement"]["at"]

    record_path = root / ".factory" / "cycles" / CYCLE / "units" / f"story.{STORY}.json"
    before = record_path.read_bytes()
    second = _survey(root)
    code, data, _err = _checkpoint(root, second["run_id"], "--subject", STORY)
    assert code == 0 and data["ok"] is True, data
    assert record_path.read_bytes() == before  # a second checkpoint changes nothing


def test_checkpoint_delivered_keeps_a_written_entry_at(tmp_path):
    """D35: an entry already written keeps its commit and its at — the close
    of a story whose tests entry an earlier checkpoint stored re-stamps only
    the entries that are new (implement here), never the kept one."""
    root = make_story_project(tmp_path)
    first = _survey(root)
    story_progress.commit(root, {"tests/helpers.py": "x"}, "the tests commit")
    story_progress.evidence(root, "red")
    code, data, _err = _checkpoint(root, first["run_id"])
    assert code == 0 and data["status"] == "partial", data
    closure = closure_read(root, CYCLE, "story", STORY)
    at1 = closure["stages"]["tests"]["at"]
    sha1 = closure["stages"]["tests"]["sha"]
    assert at1

    green_sha = story_progress.commit(root, {"src/one.py": "x"}, "the implement commit")
    story_progress.evidence(root, "green")
    from vsdd.state.cycles import closure_update

    closure_update(
        root, CYCLE, "story", STORY,
        lambda record: record.setdefault("delivery", {}).update(
            {"merged_sha": green_sha, "head": green_sha}
        ),
    )
    import time

    time.sleep(1.05)  # whole-second stamps: a re-stamp would move the at
    second = _survey(root)
    code, data, _err = _checkpoint(root, second["run_id"], "--subject", STORY)
    assert code == 0, data
    closure = closure_read(root, CYCLE, "story", STORY)
    assert closure["state"] == "closed"
    assert closure["stages"]["tests"]["at"] == at1  # kept: the entry stands
    assert closure["stages"]["tests"]["sha"] == sha1
    assert closure["stages"]["implement"]["sha"] == green_sha
    assert closure["stages"]["implement"]["at"]


def test_checkpoint_delivered_without_green_record_says_so(tmp_path):
    """D35: no green record for a delivered story, no invented implement
    entry — the checkpoint's answer says so loudly, and the close stands."""
    root = make_story_project(tmp_path)
    survey = _survey(root)
    run_id = survey["run_id"]
    red_sha = story_progress.head(root)
    story_progress.evidence(root, "red")
    green_sha = story_progress.commit(root, {"src/one.py": "x"}, "the implement commit")
    story_progress.evidence(root, "green")
    (evidence_dir(root, STORY) / f"green.{green_sha[:12]}.json").unlink()
    from vsdd.state.cycles import closure_update

    closure_update(
        root, CYCLE, "story", STORY,
        lambda record: record.setdefault("delivery", {}).update(
            {"merged_sha": green_sha, "head": green_sha}
        ),
    )
    code, data, _err = _checkpoint(root, run_id, "--subject", STORY)
    assert code == 1 and data["ok"] is False, data
    assert "LOUD" in data["error"] and "implement entry" in data["error"]
    assert data["status"] == "done"
    closure = closure_read(root, CYCLE, "story", STORY)
    assert closure["state"] == "closed"  # the close still happened
    assert closure["stages"]["tests"]["sha"] == red_sha  # the red record was there
    assert "implement" not in closure["stages"]  # nothing is invented
    assert closure["stages"]["deliver"]["sha"] == green_sha


def test_checkpoint_delivered_older_green_record_is_not_taken(tmp_path):
    """step4-survey-2-fix-3-C2-1: an older passing green record at another
    commit with another patch id is quietly not the delivered work — no
    implement entry, and the answer names the miss."""
    root = make_story_project(tmp_path)
    survey = _survey(root)
    run_id = survey["run_id"]
    story_progress.evidence(root, "red")
    story_progress.evidence(root, "green", patch_id="e" * 40)
    merged = "f" * 40  # a head no stored green record names
    from vsdd.state.cycles import closure_update

    closure_update(
        root, CYCLE, "story", STORY,
        lambda record: record.setdefault("delivery", {}).update(
            {"merged_sha": merged, "head": merged, "patch_id": "p" * 40}
        ),
    )
    code, data, _err = _checkpoint(root, run_id, "--subject", STORY)
    assert code == 1 and data["ok"] is False, data
    assert "LOUD" in data["error"] and "implement entry" in data["error"]
    closure = closure_read(root, CYCLE, "story", STORY)
    assert "implement" not in closure["stages"]  # the older record is not it
    assert closure["stages"]["deliver"]["sha"] == merged
