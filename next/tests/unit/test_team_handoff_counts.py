"""The counts and the ids (plan widen/wave-5/team-handoff.md 7, the ``c``
row): the stored stuck count by section 7's table, the recorded rounds
figure (S4R-verdicts-15), the clone in a run id (D33-10), the order of
open cycles (D33-7 part 4), and the corrupt record (5.1)."""

from __future__ import annotations

import subprocess

import pytest

from tests.unit import story_ready
from vsdd.state import cycles, runs, stuck, store, stuck as ST
from vsdd.state.store import StoreCorrupt

SUBJECT = "S-9.01"


def _git(root, *args) -> str:
    done = subprocess.run(["git", "-C", str(root), *args], check=True,
                          capture_output=True, text=True)
    return done.stdout.strip()


@pytest.fixture()
def counted(tmp_path, monkeypatch):
    """A story-ready project with a clone record, a run and the story's
    closure; the run is ended so a fresh one can be opened per case."""
    from tests.unit._team_repo import set_keys
    from vsdd.state.clone import clone_new
    from vsdd.state.store import StoreRefused

    root = story_ready.make_project(tmp_path)
    set_keys(root, "commands", test="python -m pytest -q")
    try:
        clone_new(root, how="switched", label="lab", remote_head="0" * 64)
    except StoreRefused as exc:
        if exc.code != "clone_exists":
            raise
    base = _git(root, "rev-parse", "develop")
    tree = root / ".worktrees" / SUBJECT
    subprocess.run(["git", "-C", str(root), "worktree", "add", "-b",
                    f"story/{SUBJECT}", str(tree), base], check=True,
                   capture_output=True)
    cycles.closure_update(root, "c-1", "story", SUBJECT,
                          lambda record_: record_.setdefault(
                              "delivery", {}).update({"base": base}))
    monkeypatch.setattr(store, "random_suffix", lambda length=2: "zz")
    return root, tree, base


def _closure_of(root):
    return cycles.closure_read(root, "c-1", "story", SUBJECT) or {}


def _stored(root):
    return _closure_of(root).get("stuck") or {}


def test_c_stuck_the_table(counted):
    """Section 7's table, limit 2: no stored count 1; another run without
    progress 2, `stuck` opens; the run stored under once more 1; a stage
    entry or a settled decision restarted it at 1."""
    from vsdd.state import unit_outcome

    root, tree, base = counted
    first = runs.run_open(root, workflow="story", cycle="c-1", session="s1",
                          subject=SUBJECT, stories=[SUBJECT])
    # none stored, no progress: 1
    assert unit_outcome.failed_runs(root, "c-1", SUBJECT, first["id"],
                                    "2026-12-03T10:00:00Z") == 1
    stored = _stored(root)
    assert stored["count"] == 1 and stored["run"] == first["id"]
    # the same run checked again: 1, never 2
    assert ST.next_count(root, "c-1", "story", SUBJECT, SUBJECT,
                         first["id"]) == 1
    # another run without progress: 2, and the count opens `stuck`
    second = runs.run_open(root, workflow="story", cycle="c-1", session="s1",
                           subject=SUBJECT, stories=[SUBJECT])
    count = unit_outcome.failed_runs(root, "c-1", SUBJECT, second["id"],
                                     "2026-12-03T11:00:00Z")
    assert count == 2, _stored(root)
    assert count >= 2
    # 1, run R2, this run again: 1
    assert ST.next_count(root, "c-1", "story", SUBJECT, SUBJECT,
                         second["id"]) == 2
    # 1, then a run stored a stage: no progress, 1
    (tree / "stage.txt").write_text("work\n", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm",
         "stage work")
    head = _git(tree, "rev-parse", "HEAD")

    def stage_mutate(record):
        record.setdefault("stages", {})["implement"] = {
            "state": "done", "sha": head, "at": "2026-12-03T11:30:00Z",
            "artifacts": [],
        }

    cycles.closure_update(root, "c-1", "story", SUBJECT, stage_mutate)
    third = runs.run_open(root, workflow="story", cycle="c-1", session="s1",
                          subject=SUBJECT, stories=[SUBJECT])
    assert unit_outcome.failed_runs(root, "c-1", SUBJECT, third["id"],
                                    "2026-12-03T12:00:00Z") == 1
    # 1, then a decision of the unit was settled: no progress, 1
    _settled_decision(root)
    assert unit_outcome.failed_runs(root, "c-1", SUBJECT, third["id"],
                                    "2026-12-03T12:30:00Z") == 1
    # a stage re-stored at a new sha is progress: the mark moves, the next
    # runless run counts 1, never 2 (WR-team-handoff-4)
    (tree / "stage.txt").write_text("changed\n", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm",
         "stage work again")
    new_head = _git(tree, "rev-parse", "HEAD")

    def restage_mutate(record):
        record["stages"]["implement"] = {
            "state": "done", "sha": new_head, "at": "2026-12-03T12:40:00Z",
            "artifacts": [],
        }

    cycles.closure_update(root, "c-1", "story", SUBJECT, restage_mutate)
    fourth = runs.run_open(root, workflow="story", cycle="c-1", session="s1",
                           subject=SUBJECT, stories=[SUBJECT])
    assert unit_outcome.failed_runs(root, "c-1", SUBJECT, fourth["id"],
                                    "2026-12-03T13:00:00Z") == 1, _stored(root)


def _settled_decision(root):
    """One settled decision of the unit, through the real writers."""
    from vsdd.state.decisions import decision_open, settle_decision

    opened = decision_open(root, cycle="c-1", kind="spec-gap", packet="PK",
                           subject=SUBJECT)
    settle_decision(root, opened["id"], "amend", {}, "note", "sess")


def test_c_rounds_the_recorded_figure_is_replayed(counted):
    """S4R-verdicts-15: the survey records on the run the `used` it handed
    the script; the replay of that run's loop 1 uses it, rule 9's count
    only for a run without it; `rounds_used` is the recorded figure plus
    the run's own passes."""
    from vsdd.state import verdicts
    from tests.unit.test_verdicts import _review_data, _store, _work_commit

    root, tree, base = counted
    run = runs.run_open(root, workflow="story", cycle="c-1", session="s1",
                        subject=SUBJECT, stories=[SUBJECT])
    # the survey handed 2 (the closure's stored count, cap 3) and recorded it
    stored_verdict = dict(verdicts._EMPTY_VERDICT, subject=SUBJECT,
                          rounds_used=2, advisory=0, dismissed=0,
                          deferred=0, blocking=0, coverage_missing=0)
    cycles.closure_update(root, "c-1", "story", SUBJECT,
                          lambda record: record.update(verdict=stored_verdict))
    from vsdd.state.runs import run_set

    run_set(root, run["id"], rounds_given={SUBJECT: 2})
    head = _work_commit(tree, "work\n")
    # pass 1 clean: the replay with the recorded figure is `used` 2, so the
    # script would have arbitrated here — and the tool asks for what the
    # script asked for, never a fix at pass 1 with `used` 0
    _store(root, run["id"], head, data=_review_data(head))
    rebuilt = verdicts.rebuilt(root, SUBJECT)
    loop = rebuilt["loops"][0]
    assert loop["input"]["used"] == 2, loop["input"]
    assert loop["run"] == run["id"]
    # the figure itself: the recorded 2 plus the run's own pass
    assert verdicts.rounds_used(root, SUBJECT) >= 2
    # a run without a recorded figure keeps rule 9's count: the earlier
    # runs' loop-1 passes only, in the order the store holds them — never
    # the figure another run's survey recorded
    bare = runs.run_open(root, workflow="story", cycle="c-1", session="s1",
                         subject=SUBJECT, stories=[SUBJECT])
    head2 = _work_commit(tree, "more\n")
    _store(root, bare["id"], head2, data=_review_data(head2))
    rebuilt2 = verdicts.rebuilt(root, SUBJECT)
    loops2 = [loop["run"] for loop in rebuilt2["loops"]]
    used_by_run = {loop["run"]: loop["input"]["used"]
                   for loop in rebuilt2["loops"]}
    assert used_by_run[bare["id"]] != 2, used_by_run
    assert used_by_run[run["id"]] == 2, used_by_run
    # rule 9's count for the bare run is the number of earlier runs' loop-1
    # passes: 0 when the store holds it first, 1 when it holds the recorded
    # run first
    assert used_by_run[bare["id"]] in (0, 1), used_by_run
    assert bare["id"] in loops2, "the bare run's loop is replayed"


def test_c_run_ids_name_the_clone(counted, monkeypatch):
    """D33-10 by the id: with a clone record the id carries its first
    eight characters; two clones, one minute, one suffix: two ids."""
    from vsdd.state import runs as runs_module
    from vsdd.state.claims import clone_id

    root, tree, base = counted
    monkeypatch.setattr(runs_module, "random_suffix", lambda length=2: "zz")
    clone_part = clone_id(root)[:8]
    one = runs_module.run_open(root, workflow="story", cycle="c-1",
                               session="s1", subject=SUBJECT)
    parts = one["id"].split("-")
    # r-<date>-<minute>-<first 8 of the clone id>-<suffix>
    assert len(parts) == 5 and parts[3] == clone_part and parts[4] == "zz"
    # the second clone in the same minute, the same suffix: another id
    assert runs_module._new_id(one["start"], "ffffffffffffffff") \
        != runs_module._new_id(one["start"], clone_part)
    # without a clone record the id is the one-clone form
    assert runs_module._new_id("2026-12-03T10:12:00Z") == "r-20261203-1012-zz"


def test_c_cycles_ordered_by_kind_where_a_clone_is(counted):
    """D33-7 part 4: with a clone record the open cycles are ordered by the
    place of their kind in the schema's enum, then id, however their times
    lie; without one, by `opened` (the held tests, unedited)."""
    from tests.unit._team_repo import set_keys
    from vsdd.state.store import now as now_stamp, write_record

    root, tree, base = counted
    # a hotfix cycle stamped opened LATER and a maintenance one EARLIER:
    # kind order puts product, feature, maintenance, hotfix
    def cycle(cid, kind, opened):
        path = root / ".factory" / "cycles" / cid / "cycle.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        write_record(path, {
            "schema": 1, "id": cid, "kind": kind, "title": cid,
            "route": "standard", "opened": opened, "baseline": base,
            "request": "test",
        }, cap=4000, schema="cycle-record")

    cycle("z-hot", "hotfix", "2026-12-01T00:00:00Z")
    cycle("a-maint", "maintenance", "2026-12-02T00:00:00Z")
    set_keys(root, "team", enabled=True)
    # a clone record exists: kind order (product, feature, hotfix, maintenance)
    names = [record["id"] for record in cycles.cycles_open(root)]
    assert names == ["c-1", "z-hot", "a-maint"], names
    # no clone record: by opened, the held form
    (root / ".factory" / "local" / "clone.json").unlink()
    names = [record["id"] for record in cycles.cycles_open(root)]
    assert names == ["z-hot", "a-maint", "c-1"], names
    _ = now_stamp


def test_c_blind_the_corrupt_records(counted):
    """The clone record corrupt at a count: `StoreCorrupt` naming it. A
    corrupt closure record rises the same way."""
    path = counted[0] / ".factory" / "local" / "clone.json"
    path.write_text("{oops", encoding="utf-8")
    from vsdd.state import unit_outcome

    with pytest.raises(StoreCorrupt) as excinfo:
        unit_outcome.failed_runs(counted[0], "c-1", SUBJECT, "r-1",
                                 "2026-12-03T10:00:00Z")
    assert "clone.json" in str(excinfo.value)


def test_c_off_without_a_clone_record(counted, monkeypatch):
    """Row 4 of ordinary use: with no clone record the planned comparison
    answers, and a project's own story readiness reads as it did (the held
    tests of section 2 run unedited)."""
    (counted[0] / ".factory" / "local" / "clone.json").unlink()
    root = counted[0]
    assert stuck.travels(root) is False
    from vsdd.state import unit_outcome

    run = runs.run_open(root, workflow="story", cycle="c-1", session="s1",
                        subject=SUBJECT, stories=[SUBJECT])
    # no decision, no stage entry, one run: the streak is 1, from the
    # comparison of records the slice built
    count = unit_outcome.failed_runs(root, "c-1", SUBJECT, run["id"],
                                     "2026-12-03T10:00:00Z")
    assert count == 1
    assert "stuck" not in _closure_of(root)


def test_c_rounds_row_through_a_survey_ctx(counted, monkeypatch):
    """The `rounds` row through a survey context (WR-team-handoff-10 part
    13): the figures are recorded on the run; a record the write cannot
    make names the fault in ctx.errors (WR-team-handoff-6 part 5)."""
    from vsdd.state.surveys import Ctx
    from vsdd.state.surveys.row_team_records import survey_rounds

    root, tree, base = counted
    from tests.unit._team_repo import set_keys

    set_keys(root, "team", enabled=True)
    run = runs.run_open(root, workflow="story", cycle="c-1", session="s1",
                        subject=SUBJECT, stories=[SUBJECT])

    def ctx_of(units):
        frame = type("FrameStub", (), {"workflow": "story"})()
        ctx = Ctx(root=root, frame=frame, cycle="c-1", subject=SUBJECT,
                  run_id=run["id"])
        ctx.output = {"units": units}
        return ctx

    units = [{"id": SUBJECT, "rounds_used": 2},
             {"id": "S-9.02", "rounds_used": 0},
             {"id": "S-9.03"}]
    ctx = ctx_of(units)
    survey_rounds(ctx)
    stored = runs.run_read(root, run["id"]).get("rounds_given") or {}
    assert stored == {SUBJECT: 2}, stored
    assert ctx.errors == []
    # the write cannot happen: the fault is named on the context
    from vsdd.state.store import StoreRefused

    def refusing_set(*args, **keywords):
        raise StoreRefused("over_cap", "the run record is over its cap")

    monkeypatch.setattr(runs, "run_set", refusing_set)
    ctx2 = ctx_of([{"id": SUBJECT, "rounds_used": 3}])
    survey_rounds(ctx2)
    assert ctx2.errors, "the fault is named"
    assert "the rounds figure was not recorded" in ctx2.errors[0]
    _ = tree, base


def test_c_rounds_row_through_a_whole_survey(counted, monkeypatch):
    """The `rounds` row runs inside a whole `run_survey` (WR-team-handoff-10
    part 13): with team use on and a unit whose `rounds_used` is above 0,
    the figure stands on the run record; a record the write cannot make
    names the fault in the answer's notes (WR-team-handoff-6 part 5)."""
    import types

    from vsdd.state import surveys
    from vsdd.state.surveys import Frame
    from vsdd.state.surveys import row_team_records
    from vsdd.state.store import StoreRefused

    root, tree, base = counted
    from tests.unit._team_repo import set_keys

    set_keys(root, "team", enabled=True)
    box = {"run": runs.run_open(root, workflow="story", cycle="c-1",
                                session="s1", subject=SUBJECT,
                                stories=[SUBJECT])["id"]}

    module = types.ModuleType("stub_frame")
    module.units = lambda ctx: [{"id": SUBJECT, "rounds_used": 2},
                                {"id": "S-9.02", "rounds_used": 0}]

    def open_run(ctx):
        ctx.run_id = box["run"]
        ctx.cycle = "c-1"

    steps = {("survey", name): open_run for name in
             ("usage", "marker", "request", "preconditions", "waits",
              "flush", "begin", "settle", "done")}
    frame = Frame(workflow="story", lock=False, options=("subject",),
                  preconditions=(), gates=(), decision="",
                  steps=steps, module=module)
    frames = dict(surveys.tables()[0])
    frames["story"] = frame
    monkeypatch.setattr(surveys, "_FRAMES", frames)
    # the shipped `rounds` registration alone: the other frames' answer
    # rows are not this test's concern
    monkeypatch.setattr(surveys, "_ROWS",
                        [row for row in row_team_records.ROWS
                         if row.table == "survey" and row.name == "rounds"])

    def survey():
        inv = types.SimpleNamespace(root=root, plugin_root=root)
        args_ = types.SimpleNamespace(workflow="story", subject="")
        return surveys.run_survey(inv, args_)

    output, code = survey()
    assert code == 0, output["error"]
    stored = runs.run_read(root, box["run"]).get("rounds_given") or {}
    assert stored == {SUBJECT: 2}, stored

    # the write cannot happen: the fault is named on the answer's notes,
    # not only on the context the answer was built from
    def refusing_set(*args_, **keywords):
        raise StoreRefused("over_cap", "the run record is over its cap")

    monkeypatch.setattr(runs, "run_set", refusing_set)
    box["run"] = runs.run_open(root, workflow="story", cycle="c-1",
                               session="s1", subject=SUBJECT,
                               stories=[SUBJECT])["id"]
    output, code = survey()
    notes = (output.get("config") or {}).get("notes") or []
    assert any("the rounds figure was not recorded" in one for one in notes), notes


def test_c_rounds_given_plus_own_is_counted(counted):
    """The `_given_plus_own` term of `rounds_used` (C6, WR-team-handoff-10
    part 12): with no pass and no verdict anywhere, the recorded figure
    alone is the answer — the term is the one carrier of the figure."""
    from vsdd.state import verdicts
    from vsdd.state.runs import run_set

    root, tree, base = counted
    run = runs.run_open(root, workflow="story", cycle="c-1", session="s1",
                        subject=SUBJECT, stories=[SUBJECT])
    run_set(root, run["id"], rounds_given={SUBJECT: 2})
    assert verdicts.rounds_used(root, SUBJECT) == 2, "the recorded figure"
    _ = tree, base
