"""T12 to T14 of the survey-plan build: route rows 4, 11 and the stale
row, rows 6 to 9 with D13, and the guard. The route walk keeps every base
answer for a story-ready project."""

from __future__ import annotations


from . import survey_plan_project as spp
from .state_fixtures import CYCLE
from .story_ready import make_project as make_story_project

from vsdd.state.cycles import closure_update, cycle_write
from vsdd.state.requests import request_new
from vsdd.state.route import next_step


def _queued_brownfield(tmp_path, name: str):
    """The routes.toml fixture: a brownfield project (an import stood in)
    with a queued request gives ``feature`` with that request."""
    root = spp.make(tmp_path / name, brief=False, with_cycle=False)
    spp.approve_spec(root, standing=True)
    spp.release_baseline(root)
    request = request_new(root, title="The wish", body="the wish body")
    return root, request["id"]


def test_t12_row4_queued_request_needing_a_baseline(tmp_path):
    root, ident = _queued_brownfield(tmp_path, "brownfield")
    answer = next_step(root)
    assert answer == {"kind": "workflow", "command": "feature",
                      "args": {"request": ident}}

    # Without the baseline the row cannot name a command the survey would
    # refuse: the walk falls through to done (T12's `none` leg).
    no_baseline = spp.make(tmp_path / "green", brief=False, with_cycle=False)
    spp.approve_brief(no_baseline, "_standing")
    request_new(no_baseline, title="Another wish", body="wish two body")
    answer = next_step(no_baseline)
    assert answer["kind"] == "done", answer


def test_t12_row11_cr_cycle_in_flight(tmp_path):
    root = spp.make(tmp_path / "crcycle", brief=False, with_cycle=False)
    _cr_cycle(root)
    # Row 11 (CL-R5): the change request is in flight, its feature unit is
    # not closed and awaits no decision — `feature`.
    answer = next_step(root)
    assert answer == {"kind": "workflow", "command": "feature", "args": {}}

    # The unit closed and awaiting no decision: the row does not fire again.
    closure_update(root, "feature-1", "feature", "",
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-11-25T08:00:00Z"}))
    answer = next_step(root)
    assert answer["args"]["reason"].startswith("this project state needs a route row")

    # A unit whose own (bare) spec decision is open awaits it — with the
    # unit closed, and with it open: `feature` would be refused by M1. The
    # last row answers for the cycle's own open decision (ORCH-107): its id
    # is listed, and the driver pauses at it.
    from vsdd.state.decisions import decision_open

    decision_open(root, cycle="feature-1", kind="spec", packet="# delta spec")
    answer = next_step(root)
    assert answer["args"]["reason"] == "the decisions: spec"
    assert answer["args"]["decisions"] == ["spec"]
    closure_update(root, "feature-1", "feature", "",
                   lambda record: record.update({"state": "open",
                                                 "closed": ""}))
    answer = next_step(root)
    assert answer["args"]["reason"] == "the decisions: spec"
    assert answer["args"]["decisions"] == ["spec"]


def _cr_cycle(root):
    cycle_write(
        root,
        {
            "id": "feature-1",
            "kind": "feature",
            "title": "A change",
            "route": "",
            "opened": "2026-11-24T08:00:00Z",
            "baseline": "",
            "request": "CR-001",
        },
    )
    from vsdd.state.requests import request_read, request_set

    if request_read(root, "CR-001") is None:
        request_new(root, title="The change", body="change body")
    request_set(root, "CR-001", status="active", cycle="feature-1")


def test_t12_two_releases_answer_the_newest(tmp_path):
    """``baseline_of`` answers the newest closed release, not the first
    that ascending order would find (WR-survey-plan-10)."""
    from vsdd.state.cycles import cycle_write
    from vsdd.state.surveys.feature import baseline_of

    root = spp.make(tmp_path / "two", brief=False, with_cycle=False)
    cycle_write(root, {
        "id": "product-1", "kind": "product", "title": "First release",
        "route": "standard", "opened": "2026-11-01T08:00:00Z", "baseline": "",
        "request": "brief", "closed": "2026-11-02T08:00:00Z",
        "version": "v1.0.0",
    })
    cycle_write(root, {
        "id": "product-2", "kind": "product", "title": "Second release",
        "route": "standard", "opened": "2026-11-03T08:00:00Z", "baseline": "v1.0.0",
        "request": "brief", "closed": "2026-11-04T08:00:00Z",
        "version": "v1.1.0",
    })
    assert baseline_of(root) == "v1.1.0"


def test_t13_row6_ingest_decision_open(tmp_path):
    from vsdd.state.cycles import STANDING
    from vsdd.state.decisions import decision_open

    root = spp.make(tmp_path, brief=False, with_cycle=False)
    spp.release_baseline(root)
    decision_open(root, cycle=STANDING, kind="spec", packet="# recovered")
    answer = next_step(root)
    assert answer["kind"] == "human"
    assert "ingest" in answer["args"]["reason"]
    assert answer["args"]["decisions"] == ["spec"]


def test_t13_row7_no_baseline_source_no_brief(tmp_path):
    root = spp.make(tmp_path, brief=False, with_cycle=False)
    answer = next_step(root)
    assert answer == {"kind": "workflow", "command": "ingest", "args": {}}


def test_t13_row8_draft_brief_d13(tmp_path):
    root = spp.make(tmp_path, brief=False, with_cycle=False)
    spp.release_baseline(root)  # row 7's baseline exists: the draft is row 8
    spp.open_brief_file(root)
    answer = next_step(root)
    assert answer["kind"] == "human"
    assert answer["command"] == "/vsdd-factory:brief"

    # D13: a brief decision holding the digest is no draft — the walk ends
    # at done (the brief file is there, the decision settles it).
    spp.approve_brief(root, CYCLE)
    import shutil

    shutil.rmtree(root / ".factory" / "cycles" / CYCLE)
    spp.approve_brief(root, "_standing")
    answer = next_step(root)
    assert answer["kind"] == "done", answer


def test_t13_row9_done_steady_state(tmp_path):
    root = spp.make(tmp_path, brief=False, with_cycle=False)
    spp.approve_spec(root, standing=True)
    spp.release_baseline(root)
    answer = next_step(root)
    assert answer == {"kind": "done", "command": "", "args": {}}


def test_t14_the_guard_and_the_corrupt_line(tmp_path):
    # A story-ready project answers as at the base.
    root = make_story_project(tmp_path / "ready")
    assert next_step(root) == {"kind": "workflow", "command": "wave", "args": {}}

    # Two cycles open: the guard.
    two = make_story_project(tmp_path / "two")
    cycle_write(
        two,
        {
            "id": "hotfix-1",
            "kind": "hotfix",
            "title": "A hotfix",
            "route": "",
            "opened": "2026-11-24T09:00:00Z",
            "baseline": "v1.0.0",
            "request": "CR-099",
        },
    )
    answer = next_step(two)
    assert answer["args"]["reason"].startswith("this project state needs a route row")

    # The corrupt request file names itself (T14's corrupt line).
    corrupt = make_story_project(tmp_path / "corrupt")
    requests = corrupt / ".factory" / "requests"
    requests.mkdir(parents=True, exist_ok=True)
    (requests / "CR-001.md").write_text("A change request\n", encoding="utf-8")
    answer = next_step(corrupt)
    assert answer["kind"] == "human"
    assert "corrupt" in answer["args"]["reason"]
    assert "CR-001.md" in answer["args"]["reason"]

    # A corrupt cycle record answers a human line naming the file (5.1),
    # never a default row.
    broken = spp.make(tmp_path / "broken")
    path = broken / ".factory" / "cycles" / CYCLE / "cycle.json"
    path.write_text("{not json", encoding="utf-8")
    answer = next_step(broken)
    assert answer["kind"] == "human"
    assert "cannot read the store" in answer["args"]["reason"]
    assert "cycle.json" in answer["args"]["reason"]


def test_t14_stale_row_lists_the_decision(tmp_path):
    root = make_story_project(tmp_path / "stale")
    _spec_stale(root)
    answer = next_step(root)
    assert answer["kind"] == "human"
    assert "stale" in answer["args"]["reason"]
    assert answer["args"]["decisions"] == ["spec"]


def test_t14_one_corrupt_record_of_each_kind_names_itself(tmp_path):
    """5.1's corrupt-record row, table-driven (WR-survey-plan-19): one
    corrupt cycle, closure, run, step, decision and request record — the
    route answers a human line naming the file, the survey exits 1 naming
    it, and the checkpoint answers ok false with the lock released where
    its reads reach the record."""
    import json as _json

    def break_json(path) -> None:
        path.write_text("{not json", encoding="utf-8")

    def corrupt_cycle(root):
        break_json(root / ".factory" / "cycles" / CYCLE / "cycle.json")

    def corrupt_standing_closure(root):
        break_json(root / ".factory" / "cycles" / "_standing" / "units" /
                   "import.json")

    def corrupt_closure(root):
        break_json(root / ".factory" / "cycles" / CYCLE / "units" / "spec.json")

    def corrupt_run(root, run_id):
        from vsdd.state.runs import run_path

        break_json(run_path(root, run_id))

    def corrupt_step(root, run_id):
        steps = (root / ".factory" / "local" / "runs" / run_id / "steps")
        break_json(sorted(steps.rglob("*.json"))[0])

    def corrupt_decision(root):
        break_json(root / ".factory" / "cycles" / CYCLE / "decisions" / "spec.json")

    def corrupt_request(root):
        requests = root / ".factory" / "requests"
        requests.mkdir(parents=True, exist_ok=True)
        (requests / "CR-001.md").write_text("A change request\n", encoding="utf-8")

    # Cycle: the route's human line and the survey's checked stop.
    root = spp.make(tmp_path / "cycle")
    _end_run(root, _spec_running(root, tmp_path))
    corrupt_cycle(root)
    answer = next_step(root)
    assert answer["kind"] == "human" and "cycle.json" in answer["args"]["reason"]
    _survey_refused_naming(root, tmp_path, "cycle.json")

    # Closure: the route reads the standing import closure; the survey and
    # the checkpoint read the unit's own.
    root = spp.make(tmp_path / "closure")
    run_id = _spec_running(root, tmp_path)
    spp.stage_entry(root, CYCLE, "spec", "", "review", at="2026-11-24T08:00:00Z")
    corrupt_closure(root)
    _survey_refused_naming(root, tmp_path, "spec.json")
    _checkpoint_refused_releasing(root, tmp_path, run_id, "spec.json")
    roots = spp.make(tmp_path / "closure-standing", brief=False, with_cycle=False)
    (roots / ".factory" / "cycles" / "_standing" / "units").mkdir(parents=True)
    (roots / ".factory" / "cycles" / "_standing" / "units" / "import.json").write_text(
        "{not json", encoding="utf-8")
    answer = next_step(roots)
    assert answer["kind"] == "human" and "import.json" in answer["args"]["reason"]

    # Run record: the survey's done test reads every run of the cycle.
    root = spp.make(tmp_path / "run")
    run_id = _spec_running(root, tmp_path)
    _end_run(root, run_id)
    corrupt_run(root, run_id)
    _survey_refused_naming(root, tmp_path, "run.json")

    # Step record: the checkpoint of the live run; the next survey of the
    # ended run's project reads the same record.
    root = spp.make(tmp_path / "step")
    run_id = _spec_running(root, tmp_path)
    spp.step_record(root, run_id, "review", workflow="spec", subject="")
    corrupt_step(root, run_id)
    _checkpoint_refused_releasing(root, tmp_path, run_id, ".json")
    _end_run(root, run_id)
    _survey_refused_naming(root, tmp_path, ".json")

    # Decision record: the checkpoint's assess, then the route's stale-row
    # read (the fault released the run's lock) and the survey's waits.
    root = spp.make(tmp_path / "decision")
    run_id = _spec_running(root, tmp_path)
    corrupt_decision(root)
    _checkpoint_refused_releasing(root, tmp_path, run_id, "spec.json")
    answer = next_step(root)
    assert answer["kind"] == "human" and "spec.json" in answer["args"]["reason"]
    _survey_refused_naming(root, tmp_path, "spec.json")

    # Request record: the route's corrupt line and the feature request.
    root = spp.make(tmp_path / "request")
    corrupt_request(root)
    answer = next_step(root)
    assert answer["kind"] == "human" and "CR-001.md" in answer["args"]["reason"]
    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(root, "survey", "feature", "--request-uri",
                               spp.encode("a wish"), "--json", key=key,
                               tmp=tmp_path)
    data = _json.loads(out)
    assert code == 1 and "CR-001.md" in data["error"], data


def _spec_running(root, tmp_path) -> str:
    """One started spec survey: its run id, live, holding the lock."""
    import json as _json

    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                               tmp=tmp_path)
    data = _json.loads(out)
    assert code == 0, data
    return data["run_id"]


def _end_run(root, run_id: str) -> None:
    """End a live run and release its lock, the way a fault path does."""
    from vsdd.state.locks import lock_release
    from vsdd.state.runs import run_end

    lock_release(root, run=run_id)
    run_end(root, run_id)


def _survey_refused_naming(root, tmp_path, fragment: str) -> None:
    """The next survey exits 1 naming the corrupt file."""
    import json as _json

    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                               tmp=tmp_path)
    data = _json.loads(out)
    assert code == 1, data
    assert fragment in _json.dumps(data), data


def _checkpoint_refused_releasing(root, tmp_path, run_id: str, fragment: str) -> None:
    """The checkpoint answers ok false, exit 1, the file named, the run's
    lock released and the run ended."""
    import json as _json

    from vsdd.state.locks import lock_entries
    from vsdd.state.runs import run_read

    code, out, _err = spp.vsdd(root, "checkpoint", "spec", "--run", run_id,
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    data = _json.loads(out)
    assert code == 1, data
    assert data["ok"] is False, data
    assert fragment in data["error"], data
    assert all(entry.get("run") != run_id for entry in lock_entries(root))
    assert run_read(root, run_id).get("ended"), data


def _spec_stale(root):
    """The approved spec decision of the ready project, then a hand edit."""
    import json as _json

    decision_path = root / ".factory" / "cycles" / "c-1" / "decisions" / "spec.json"
    record = _json.loads(decision_path.read_text(encoding="utf-8"))
    record["digest"] = "0" * 16
    decision_path.write_text(_json.dumps(record, indent=1) + "\n", encoding="utf-8")
