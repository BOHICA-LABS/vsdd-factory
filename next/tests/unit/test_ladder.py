"""The ladder over evidence and the tool's verdict (plan survey-2.md 3.3,
section 7). The re-measure's own tests are test_remeasure.py; the real gates
answer in ``test_real_gates_move_position``."""

from __future__ import annotations

from pathlib import Path

from . import gate_project, story_progress, story_ready
from .story_ready import make_project as make_story_project

from vsdd.state.story_unit import STAGES, ladder, position, tool_verdict

STORY = story_progress.STORY
CYCLE = story_progress.CYCLE
ADVERSARY = "vsdd-factory:adversary"
REVIEW = "review-story-diff"


def _survey(root, *extra):
    key = story_ready.write_caller(root)
    environ = {"HOME": str(Path(root).parent), "VSDD_CALLER": key}
    code, out, err = story_ready.run_vsdd(
        root, "survey", "story", "--subject", STORY, "--json", *extra, environ=environ
    )
    assert code == 0, err
    import json

    return json.loads(out)


def test_ladder_rungs_and_shas(tmp_path):
    root = make_story_project(tmp_path)
    _survey(root)
    head = story_progress.head(root)
    story_progress.evidence(root, "red", patch_id="p" * 40)
    story_progress.evidence(root, "green", patch_id="p" * 40)

    rungs = ladder(root, CYCLE, STORY)
    assert [(rung["position"], rung["stage"], rung["gate"]) for rung in rungs] == [
        (pos, stage, gate) for pos, stage, gate in STAGES
    ]
    by_position = {rung["position"]: rung for rung in rungs}
    # red: needed and holding, at the head the record was written for
    assert by_position["red"]["needed"] is True
    assert by_position["red"]["holds"] is True
    assert by_position["red"]["sha"] == head
    assert by_position["red"]["record"]["gate"] == "red"
    # green holds by patch id; its sha is the record's
    assert by_position["green"]["holds"] is True
    assert by_position["green"]["sha"] == head
    # review: nothing covers yet
    assert by_position["reviewed"]["holds"] is False
    assert by_position["reviewed"]["sha"] == ""
    # evidenced: the sample story needs no demo, so the rung holds
    assert by_position["evidenced"]["needed"] is False
    assert by_position["evidenced"]["holds"] is True
    # delivered: read from the closure alone
    assert by_position["delivered"]["gate"] is None
    assert by_position["delivered"]["holds"] is False
    assert position(root, CYCLE, STORY) == "green"


def test_reviewed_from_stored_passes(tmp_path):
    """The review rung is G3's covering over the passes of ANY run (P3OPS-08):
    the pass here is stored under an earlier run, ended before the ladder is
    read, so the current run carries no record at all. A commit added later
    moves the story back to green."""
    root = make_story_project(tmp_path)
    past = _survey(root)["run_id"]
    head = story_progress.head(root)
    story_progress.evidence(root, "red", patch_id="p" * 40)
    story_progress.evidence(root, "green", patch_id="p" * 40)
    story_progress.step(
        root, past, "review-a-l1-p1", method=REVIEW, agent_type=ADVERSARY,
        loop_no=1, pass_no=1,
        data={
            "reviewed_sha": head,
            "findings": [],
            "claim_checks": [],
            "coverage": [{"item": "AC-1", "state": "checked", "note": "n"}],
        },
    )

    from vsdd.state.cycles import closure_update
    from vsdd.state.gate_evidence import evidence
    from vsdd.state.locks import lock_release
    from vsdd.state.runs import run_end, run_open

    # The pass's run ends; a later run, the current one, stores nothing.
    run_end(root, past)
    lock_release(root, force=True)
    current = run_open(root, workflow="story", cycle=CYCLE, session="sess-later-ab",
                       subject=STORY, stories=[STORY])["id"]
    assert current != past

    closure_update(
        root, CYCLE, "story", STORY,
        lambda record: record.setdefault("delivery", {}).update(
            {"base": _base_of(root)}
        ),
    )
    rungs = {rung["position"]: rung for rung in ladder(root, CYCLE, STORY)}
    # The computed verdict is converged with one clean pass and covers the head.
    assert rungs["reviewed"]["holds"] is True
    assert rungs["reviewed"]["sha"] == head
    assert evidence(root, "review", STORY) is not None
    assert position(root, CYCLE, STORY) == "evidenced"

    # A commit the verdict never saw: the review rung drops; the green gate
    # measures again (the re-measure) and the story gives green.
    story_progress.commit(root, {"notes/late.txt": "late"}, "a later commit")
    rungs = {rung["position"]: rung for rung in ladder(root, CYCLE, STORY)}
    assert rungs["reviewed"]["holds"] is False
    assert position(root, CYCLE, STORY) == "red"
    story_progress.evidence(root, "green", patch_id="q" * 40)  # the new head
    rungs = {rung["position"]: rung for rung in ladder(root, CYCLE, STORY)}
    assert rungs["reviewed"]["holds"] is False
    assert position(root, CYCLE, STORY) == "green"


def _base_of(root) -> str:
    from vsdd.state.store import git as run_git

    return run_git(root, "rev-parse", "develop")


def test_real_gates_move_position(tmp_path):
    """G2's registered functions move the position: red, then green, over the
    tally sample (the gates write their own evidence)."""
    root, run_id = gate_project.make_project(tmp_path)
    gate_project.red_commit(root)
    key_red = gate_project.write_caller(root, gate_project.TEST_WRITER)
    code, red, err = gate_project.run_gate(
        root, "gate", "red", "--story", STORY, "--run", run_id,
        env={"HOME": str(Path(root).parent), "VSDD_CALLER": key_red},
    )
    assert code == 0 and red["passed"], err
    assert position(root, CYCLE, STORY) == "red"
    assert tool_verdict(root, STORY)["outcome"]

    head = gate_project.commit_story(
        root, {"tally/blade.py": gate_project.BLADE_FIXED}, "implement the behaviour"
    )
    # The green gate measures the head the stage entries point at.
    from vsdd.state.cycles import closure_update

    closure_update(
        root, CYCLE, "story", STORY,
        lambda record: record.update(
            {"stages": {"tests": {"state": "done", "sha": head},
                        "implement": {"state": "done", "sha": head}}}
        ),
    )
    key_impl = gate_project.write_caller(root, gate_project.IMPLEMENTER)
    code, green, err = gate_project.run_gate(
        root, "gate", "green", "--story", STORY, "--run", run_id,
        env={"HOME": str(Path(root).parent), "VSDD_CALLER": key_impl},
    )
    assert code == 0 and green["passed"], err
    assert position(root, CYCLE, STORY) == "green"
    rungs = {rung["position"]: rung for rung in ladder(root, CYCLE, STORY)}
    assert rungs["red"]["holds"] is True  # red covers by ancestry
    assert rungs["green"]["sha"] == head
    assert tool_verdict(root, STORY)["outcome"] in ("converged", "failed", "pending")
