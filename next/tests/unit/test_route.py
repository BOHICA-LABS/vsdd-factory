"""One test per built route row, and the loud guard (plan survey.md D12,
section 7; rows 1, 2 and 12 to 16 of tables/routes.toml)."""

from __future__ import annotations

from . import story_ready
from . import survey_plan_project as spp
from ._repo import set_keys
from .story_ready import make_project as make_story_project

from vsdd.state.cycles import closure_update
from vsdd.state.decisions import decision_open
from vsdd.state.locks import lock_scope, run_begin
from vsdd.state.route import next_step

STORY = "S-9.01"
NOT_BUILT = "this project state needs a route row that is not built yet"




def test_row_not_initialised(tmp_path):
    bare = tmp_path / "empty"
    bare.mkdir()
    next_move = next_step(bare)
    assert next_move["kind"] == "human"
    assert next_move["command"] == "/vsdd-factory:setup"
    assert "not initialised" in next_move["args"]["reason"]


def test_row_live_lock(tmp_path):
    root = make_story_project(tmp_path)
    run_begin(
        root,
        scope=lock_scope(root),
        workflow="story",
        subject=STORY,
        session="sess-live-lock1",
        cycle="c-1",
    )
    next_move = next_step(root)
    assert next_move["kind"] == "human"
    assert next_move["command"] == ""
    assert "run lock" in next_move["args"]["reason"]


def test_row_spec(tmp_path):
    root = make_story_project(tmp_path)
    # The approval story_ready ran is dropped: an open spec decision replaces
    # the approved one. R3 (CL-R2): the spec row fires on the cycle's own
    # decision when it is absent or asked for revision — an open one waits
    # on the person at the last row (ORCH-107): its id is listed, and the
    # driver pauses at it.
    decision_open(root, cycle="c-1", kind="spec", packet="# Revised specification")
    next_move = next_step(root)
    assert next_move["kind"] == "human"
    assert next_move["args"]["reason"] == "the decisions: spec"
    assert next_move["args"]["decisions"] == ["spec"]
    # The revision: the row fires again (CL-R2's `revise` leg).
    from vsdd.state.decisions import settle_decision

    settle_decision(root, "spec@c-1", "revise", [("stage", "review")], "redo", "sess")
    next_move = next_step(root)
    assert next_move == {"kind": "workflow", "command": "spec", "args": {}}


def test_row_missing_commands(tmp_path):
    root = make_story_project(tmp_path)
    set_keys(root, "commands", test="")
    next_move = next_step(root)
    assert next_move["kind"] == "human"
    assert next_move["command"] == ""
    assert "factory.toml" in next_move["args"]["reason"]


def test_row_plan(tmp_path):
    root = make_story_project(tmp_path)
    # No plan closure yet: the plan unit is not closed.
    import shutil

    shutil.rmtree(root / ".factory" / "cycles" / "c-1" / "units")
    next_move = next_step(root)
    assert next_move == {"kind": "workflow", "command": "plan", "args": {}}


def test_row_waiting_on_decisions(tmp_path):
    root = make_story_project(tmp_path)
    decision_open(
        root,
        cycle="c-1",
        kind="blocked",
        subject=STORY,
        reason="environment",
        packet="# Blocked on the environment",
    )
    next_move = next_step(root)
    assert next_move["kind"] == "human"
    assert next_move["command"] == ""
    assert "blocked.S-9.01" in next_move["args"]["reason"]
    # D10: the ids are listed in args.decisions, not only in the reason text.
    ids = [qualified.split("@", 1)[0] for qualified in next_move["args"]["decisions"]]
    assert ids == ["blocked.S-9.01"]


def test_row_waiting_counts_only_runnable_stories_as_runnable(tmp_path):
    """A story whose dependency is undelivered is not 'could run': the
    runnable test is preconditions.check with hooks_alive=None, so the
    decisions row still fires while another story waits (S3R-survey-10)."""
    root = make_story_project(tmp_path)
    closure_update(root, "c-1", "plan", "", lambda record: record["waves"].update({"w1": [STORY, "S-9.02"]}))
    rel = story_ready._story_file(root, "S-9.02", cycle="c-1")
    text = (root / rel).read_text(encoding="utf-8").replace(
        "contracts: [BC-1.00.001]", "contracts: [BC-1.00.001]\ndepends_on: [S-9.99]"
    )
    (root / rel).write_text(text, encoding="utf-8")
    decision_open(
        root, cycle="c-1", kind="blocked", subject=STORY,
        reason="environment", packet="# Blocked on the environment",
    )
    next_move = next_step(root)
    assert next_move["kind"] == "human"
    assert "blocked.S-9.01" in next_move["args"]["reason"]


def test_row_wave(tmp_path):
    root = make_story_project(tmp_path)
    next_move = next_step(root)
    assert next_move == {"kind": "workflow", "command": "wave", "args": {}}


def test_unbuilt_state_is_loud(tmp_path):
    import shutil

    # No cycle open: the walk ends at the steady state, done. An imported
    # project with its record is in steady state (routes.toml row 9).
    root = make_story_project(tmp_path / "no-cycle")
    shutil.rmtree(root / ".factory" / "cycles" / "c-1")
    # The record the importer writes (P6), by the importer's own path and
    # before the standing closure closes, as the round-three cross test
    # (STACK-baseline-1) writes it: with the baseline package on the stack
    # the route reads the record, and a closed standing closure without one
    # is sent to ingest — the test beside this one holds that side.
    from vsdd.config import load as load_config
    from vsdd.gates.baseline import create as bl_create
    from vsdd.state.worktrees import target_head

    config = load_config(root / ".factory" / "factory.toml")
    _branch, head = target_head(root, config)
    bl_create(root, "import", head=head)
    closure_update(root, "_standing", "import", "",
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-11-20T08:00:00Z"}))
    # The import's approved standing spec decision (P6's after-state).
    spp.approve_spec(root, standing=True)
    next_move = next_step(root)
    assert next_move == {"kind": "done", "command": "", "args": {}}

    # A bad request file names itself: the corrupt line, not the guard.
    root = make_story_project(tmp_path / "queued")
    requests = root / ".factory" / "requests"
    requests.mkdir(parents=True, exist_ok=True)
    (requests / "CR-001.md").write_text("A change request\n", encoding="utf-8")
    answer = next_step(root)
    assert answer["kind"] == "human"
    assert "corrupt" in answer["args"]["reason"]
    assert "CR-001.md" in answer["args"]["reason"]

    # A hub layout, the built answer: the walk's row stands — the wave is
    # closed and the cycle open, so no ingest widening (hub-state's 3.7).
    root = make_story_project(tmp_path / "hub")
    set_keys(root, "project", layout="hub")
    assert next_step(root) == {"kind": "workflow", "command": "verify", "args": {}}

    # Every wave closed: row 17, the verify survey.
    root = make_story_project(tmp_path / "closed")
    closure_update(root, "c-1", "wave", "w1", lambda record: record.update({"state": "closed"}))
    assert next_step(root) == {"kind": "workflow", "command": "verify", "args": {}}


def test_standing_import_without_a_record_routes_ingest(tmp_path):
    """The other side of the imported project (STACK-baseline-2): the same
    project whose standing import closure is hand-closed but carries no
    baseline record is not the steady state — the route reads the record
    and sends the project to ingest, whose gate measures it. The old
    stand-in, a closed standing closure accepted without a record, fails
    here."""
    import shutil

    root = make_story_project(tmp_path)
    shutil.rmtree(root / ".factory" / "cycles" / "c-1")
    closure_update(root, "_standing", "import", "",
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-11-20T08:00:00Z"}))
    spp.approve_spec(root, standing=True)
    next_move = next_step(root)
    assert next_move == {"kind": "workflow", "command": "ingest", "args": {}}


def test_row_configuration_does_not_load(tmp_path):
    """S3B-survey-2: a factory.toml that does not load is a configuration
    fault by name, not 'a route row that is not built yet'."""
    root = make_story_project(tmp_path)
    (root / ".factory" / "factory.toml").write_text("[commands\nbroken", encoding="utf-8")
    next_move = next_step(root)
    assert next_move["kind"] == "human"
    assert next_move["command"] == ""
    reason = next_move["args"]["reason"]
    assert "the configuration does not load" in reason
    assert ".factory/factory.toml" in reason
    assert NOT_BUILT not in reason
