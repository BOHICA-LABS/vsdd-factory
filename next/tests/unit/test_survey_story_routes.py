"""The route's rows 10, 12, 14 and the spike line (plan
widen/wave-2/survey-story.md 7; CL-R2 part 3, P3OPS-14 part 3, R2 to R4).

The fixtures are the states the shipped table's rows describe, built on the
first real run's project: the plan closure carries the open wave, the
stories are admitted by the plan, and every answer is typed in this file.
"""

from __future__ import annotations

import pytest


from . import story_ready
from . import survey_plan_project as spp
from .story_ready import make_project as make_story_project
from .state_fixtures import CYCLE, make_project
from vsdd.state.cycles import cycle_write
from vsdd.state.decisions import decision_open, settle_decision
from vsdd.state.route import next_step

STORY = "S-9.01"
STORY_CYCLE = "c-1"

# Stamps that fix the plan-closure comparison of row 14's clause: the
# request's received stamp is the settled stamp of the spec-gap decision,
# so the amended specification's approval is dated from it.
_PLAN_CLOSED = "2026-11-25T08:00:00Z"
_AMEND_EARLIER = "2026-11-20T08:00:00Z"
_AMEND_LATER = "2026-11-26T08:00:00Z"


def _survey_run(root) -> str:
    key = story_ready.write_caller(root, session_id=story_ready.SESSION)
    from pathlib import Path

    code, out, err = story_ready.run_vsdd(
        root, "survey", "story", "--subject", STORY, "--json",
        environ={"HOME": str(Path(root).parent), "VSDD_CALLER": key},
    )
    assert code == 0, err
    import json as json_module

    run_id = json_module.loads(out)["run_id"]
    # The run ends through its checkpoint, as in real use: the route's row 2
    # (a live lock) must not stand in front of the rows under test.
    code, out, err = story_ready.run_vsdd(
        root, "checkpoint", "story", "--run", run_id, "--json",
        environ={"HOME": str(Path(root).parent), "VSDD_CALLER": key},
    )
    assert code == 0, err
    return run_id


def _settle_amend(root, cycle: str, *, now: str | None = None) -> None:
    decision_open(root, cycle=cycle, kind="spec-gap", subject=STORY,
                  packet="Gap: the spec is silent on X.\n")
    settle_decision(
        root, f"spec-gap.{STORY}", "amend", [], "fix the gap",
        story_ready.SESSION, now=now,
    )


def _approve_spec(root, cycle: str, *, now: str) -> None:
    """The cycle's own spec decision, opened and approved at ``now`` — the
    amendment survey's work, at the store."""
    from vsdd.state.digests import spec_digest

    digest, files = spec_digest(root)
    decision_open(root, cycle=cycle, kind="spec",
                  packet="# the amended specification", digest=digest, files=files)
    settle_decision(root, f"spec@{cycle}", "approve", [], "the amended spec",
                    story_ready.SESSION, now=now)


def _stamp_plan_closure(root, closed: str) -> None:
    """The plan closure closed and stamped as the real frame's checkpoint
    stamps it (the fixture's carries no stamp)."""
    from vsdd.state.cycles import closure_read, closure_update

    closure_update(
        root, STORY_CYCLE, "plan", "",
        lambda record: record.update({"state": "closed", "closed": closed}),
    )
    plan = closure_read(root, STORY_CYCLE, "plan", "")
    assert plan["state"] == "closed" and plan["closed"] == closed


def _settle_spike(root, cycle: str, name: str, *, now: str | None = None) -> None:
    decision_open(root, cycle=cycle, kind="blocked", subject=STORY,
                  packet="# blocked: the spike limit\n", reason="spike_limit")
    settle_decision(
        root, f"blocked.{STORY}", "open-spike", [("name", name)],
        "one more spike", story_ready.SESSION, now=now,
    )


def test_rows_amend_and_spike(tmp_path):
    """Row 10 and the spike line: the story the amendment holds, and the
    story a spike request holds, with nothing else in the wave able to run."""
    root = make_story_project(tmp_path)
    _survey_run(root)
    # Row 10: the amendment request is in flight and the wave's story is
    # held by it — `feature` with amend. The amend settles at the real
    # clock, after the fixture's own spec approval, so the request's
    # received (the settled stamp) is later than it.
    _settle_amend(root, STORY_CYCLE)
    from vsdd.state.requests import request_set

    answer = next_step(root)
    assert answer == {"kind": "workflow", "command": "feature",
                      "args": {"amend": True}}
    # The spike line: the wave's runnable story is held by its active spike
    # request; the answer names the story and the spike.
    request_set(root, "CR-001", status="done")  # the plan re-traced: row 10 quiets
    _settle_spike(root, STORY_CYCLE, "cache-infra")
    answer = next_step(root)
    assert answer["kind"] == "human" and answer["command"] == ""
    assert answer["args"]["reason"] == (
        "the stories wait on their settlement requests: S-9.01 on spike cache-infra"
    )
    assert answer["args"]["spikes"] == ["cache-infra"]


def _plan_checkpoint(root) -> None:
    """The plan frame's survey and checkpoint over the project, through the
    real commands: the checkpoint's closure step runs the plan frame's own
    D10 (surveys.plan.checkpoint_closure)."""
    import json

    environ = {
        "HOME": _home_of(root),
        "VSDD_CALLER": story_ready.write_caller(root, session_id=story_ready.SESSION),
    }
    code, out, err = story_ready.run_vsdd(root, "survey", "plan", "--json", environ=environ)
    assert code == 0, err or out
    run_id = json.loads(out)["run_id"]
    code, out, err = story_ready.run_vsdd(
        root, "checkpoint", "plan", "--run", run_id, "--json", environ=environ
    )
    assert code == 0, err or out


def _home_of(root) -> str:
    from pathlib import Path

    return str(Path(root).parent)


def test_amendment_rows_over_a_stamped_plan_closure(tmp_path):
    """Rows 10 and 14 in the table's order, over a plan closure stamped as
    the real frame stamps it (WR-survey-story-1): right after the amend the
    route answers feature --amend; after the amended specification is
    approved, plan; after checkpoint plan's own D10 has marked the request
    done, wave. Keying the clause on the spec-gap settlement again fails
    the first and the third answer; the early return for the cycle's brief
    request in the checkpoint's closure fails the third."""
    root = make_story_project(tmp_path)
    _survey_run(root)
    _stamp_plan_closure(root, _PLAN_CLOSED)
    # Right after the amend: the request is in flight, the cycle's own
    # specification is not approved again after it — row 10.
    _settle_amend(root, STORY_CYCLE)
    assert next_step(root) == {"kind": "workflow", "command": "feature",
                               "args": {"amend": True}}
    # The amended specification approved, an hour after the request's
    # received and after the plan's closed stamp: row 14's second clause —
    # the plan has not been re-traced.
    _approve_spec(root, STORY_CYCLE, now=_an_hour_after(root, "CR-001"))
    assert next_step(root) == {"kind": "workflow", "command": "plan", "args": {}}
    # Checkpoint plan's D10 marked the request done: the wave answers.
    _plan_checkpoint(root)
    assert next_step(root) == {"kind": "workflow", "command": "wave", "args": {}}
    from vsdd.state.requests import request_read

    assert request_read(root, "CR-001")["status"] == "done"


def _an_hour_after(root, request_id: str) -> str:
    """One hour after the request's received stamp: a stamp the amended
    specification's approval can carry on either side of the plan's."""
    from datetime import datetime, timedelta, timezone

    from vsdd.state.requests import request_read

    received = request_read(root, request_id)["received"]
    moment = datetime.strptime(received, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    return (moment + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")


def test_amendment_approved_before_the_plans_closed_stamp(tmp_path):
    """Row 14's second clause compares the approval with the plan's
    ``closed`` stamp: an amended specification approved before the stamp is
    a plan already re-traced — the active request answers row 10."""
    root = make_story_project(tmp_path)
    _survey_run(root)
    _stamp_plan_closure(root, "2040-01-01T00:00:00Z")
    _settle_amend(root, STORY_CYCLE, now=_AMEND_EARLIER)
    _approve_spec(root, STORY_CYCLE, now=_AMEND_LATER)
    assert next_step(root) == {"kind": "workflow", "command": "feature",
                               "args": {"amend": True}}


def test_route_reads_the_hold_without_writing(tmp_path, monkeypatch):
    """The route's hold is read-only (WR-survey-story-2): a lost request
    write stays lost after ``status``, the route never runs the reconcile,
    and with ``flush.lock`` held elsewhere the walk answers at once."""
    import subprocess
    import sys

    from vsdd.state import requests
    from vsdd.state.status_report import status
    from vsdd.state.store import StoreError

    root = make_story_project(tmp_path)
    _survey_run(root)
    decision_open(root, cycle=STORY_CYCLE, kind="blocked", subject=STORY,
                  packet="# blocked\n", reason="spike_limit")

    def killed_sync(project, cycle, record):
        raise StoreError("killed", "the process died between the two writes")

    monkeypatch.setattr(requests, "settlement_sync", killed_sync)
    settle_decision(
        root, f"blocked.{STORY}", "open-spike", [("name", "cache")], "",
        story_ready.SESSION,
    )
    monkeypatch.undo()

    def request_names():
        directory = root / ".factory" / "requests"
        return sorted(entry.name for entry in directory.iterdir()) if directory.is_dir() else []

    before = request_names()
    status(root)  # the report writes nothing (commands/status.md)
    assert request_names() == before == []

    def boom(*args, **kwargs):
        raise AssertionError("the route reconciles")

    monkeypatch.setattr(requests, "requests_reconcile", boom)
    assert next_step(root) == {"kind": "workflow", "command": "wave", "args": {}}
    monkeypatch.undo()

    # With flush.lock held by another process, the route answers the step,
    # never the lock's refusal.
    lock = root / ".factory" / "local" / "flush.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    holder = subprocess.Popen(
        [sys.executable, "-c",
         "import fcntl, sys, time; f = open(sys.argv[1], 'a+'); "
         "fcntl.flock(f, fcntl.LOCK_EX); print('held', flush=True); time.sleep(30)",
         str(lock)],
        stdout=subprocess.PIPE, text=True,
    )
    try:
        assert holder.stdout.readline().strip() == "held"
        assert next_step(root) == {"kind": "workflow", "command": "wave", "args": {}}
    finally:
        holder.kill()
        holder.wait()


def test_feature_delta_spec_answers_plan(tmp_path):
    """A standard-route feature cycle whose delta specification is approved
    answers plan (R2; the table's named fixture) — the kind test is not the
    product's alone (WR-survey-story-7 part 1)."""
    from vsdd.state.cycles import closure_update, cycle_read, cycle_write

    root = make_story_project(tmp_path)
    closure_update(
        root, STORY_CYCLE, "plan", "",
        lambda record: record.update({"state": "open", "closed": "", "decision": ""}),
    )
    record = cycle_read(root, STORY_CYCLE)
    record["kind"] = "feature"
    record["route"] = "standard"
    cycle_write(root, record)
    assert next_step(root) == {"kind": "workflow", "command": "plan", "args": {}}


def test_own_spec_corrupt_names_the_file(tmp_path, monkeypatch):
    """5.1 (WR-survey-story-13): a spec decision the row cannot read is the
    human line naming the file; no row is skipped without a word. (A corrupt
    record file before_rows names already; this arm holds the row's own
    read, so the broad handler is what the break is.)"""
    from vsdd.state import cycles as cycles_module
    from vsdd.state.store import StoreCorrupt

    root = make_project(tmp_path)
    from .survey_plan_project import approve_brief

    approve_brief(root, CYCLE)

    def corrupt(project, cycle):
        raise StoreCorrupt(
            "corrupt",
            f"{project}/.factory/cycles/{cycle}/decisions/spec.json: does not parse",
        )

    monkeypatch.setattr(cycles_module, "own_spec_status", corrupt)
    answer = next_step(root)
    assert answer["kind"] == "human"
    assert "spec.json" in answer["args"]["reason"]


def test_row12_own_spec(tmp_path):
    """Row 12 (CL-R2): the cycle's own spec decision decides — none, or one
    that asked for revision, sends the cycle to spec; its own approval does
    not send it again."""
    from .survey_plan_project import approve_spec, revise_spec

    root = make_project(tmp_path)
    spp.approve_brief(root, CYCLE)
    # The brief approved and no spec decision of the cycle's own: spec.
    assert next_step(root) == {"kind": "workflow", "command": "spec", "args": {}}
    # The cycle's own decision asked for revision: spec again.
    revise_spec(root, CYCLE)
    assert next_step(root) == {"kind": "workflow", "command": "spec", "args": {}}
    # The cycle's own decision approved: the row does not fire twice.
    approve_spec(root, CYCLE)
    answer = next_step(root)
    assert answer["command"] != "spec"


def test_story_ready(tmp_path):
    """Row 8: the story-ready project of the first real run answers as at
    the base, and a feature cycle that is not on the standard route meets
    the guard (R2)."""
    root = make_story_project(tmp_path)
    assert next_step(root) == {"kind": "workflow", "command": "wave", "args": {}}
    # R2's feature leg: the cycle's route not being standard is the guard's
    # answer, as at the base — the cycle record read back, its kind made
    # `feature` and its route emptied, written through the real store.
    from vsdd.state.cycles import cycle_read

    record = cycle_read(root, STORY_CYCLE)
    record["kind"] = "feature"
    record["route"] = ""
    cycle_write(root, record)
    answer = next_step(root)
    assert answer["kind"] == "human"
    assert answer["args"]["reason"].startswith("this project state needs a route row")


def test_story_ready_each_step(tmp_path):
    """Row 8 (WR-survey-story-7 part 5): the story-ready project answers the
    base's answer at each step of the first real run's flow — the fresh
    wave, the live lock of a survey in flight, and the wave again once the
    run is over — each typed here."""
    from vsdd.state import decisions as decisions_module
    from vsdd.state.decisions import settle_decision
    from vsdd.state.locks import lock_release, lock_scope, run_begin

    root = make_story_project(tmp_path)
    assert next_step(root) == {"kind": "workflow", "command": "wave", "args": {}}
    # The survey in flight: its live lock answers before the wave row.
    begun = run_begin(
        root, scope=lock_scope(root), workflow="story", subject=STORY,
        session=story_ready.SESSION, cycle=STORY_CYCLE,
    )
    answer = next_step(root)
    assert answer["kind"] == "human"
    assert "a run lock is held by a live run" in answer["args"]["reason"]
    lock_release(root, run=begun["run"]["id"])
    # The run is over, the story not delivered: the wave row again.
    _survey_run(root)
    try:
        decision = decisions_module.decision_read(root, f"blocked.{STORY}")
    except Exception:
        decision = None
    if decision and decision["status"] == "open":
        settle_decision(root, f"blocked.{STORY}", "retry", [], "", story_ready.SESSION)
    assert next_step(root) == {"kind": "workflow", "command": "wave", "args": {}}


def test_corrupt(tmp_path):
    """5.1: a corrupt request or closure file is a human line naming the
    file, never a raise."""
    root = make_story_project(tmp_path)
    _survey_run(root)
    request = root / ".factory" / "requests" / "CR-001.md"
    if request.exists():
        request.write_text("---\nid: \"CR-001\"\nstatus: \"nope\"\n---\n\nbody\n",
                           encoding="utf-8")
        answer = next_step(root)
        assert answer["kind"] == "human"
        assert "CR-001.md" in answer["args"]["reason"]
        request.unlink()
    closure = root / ".factory" / "cycles" / STORY_CYCLE / "units" / "plan.json"
    closure.write_text("{ not json", encoding="utf-8")
    answer = next_step(root)
    assert answer["kind"] == "human"
    assert "plan.json" in answer["args"]["reason"]

@pytest.fixture(autouse=True)
def plan_review_ok_local(monkeypatch):
    """Module-local twin of survey_plan_project.plan_review_ok
    (WR-survey-build-4): the close is the verdict's; these tests stand the
    plan/spec/ingest/feature review verdict in converged so the close
    mechanics are what each test exercises. "scenarios" keeps the real
    verdict (RS P9 b)."""
    import vsdd.state as state_pkg
    from vsdd.state import verdicts as _verdicts

    real = _verdicts.verdict
    converged = {"outcome": "converged", "reason": "clean", "head": "h0",
                 "blocking": [], "advisory": [], "deferred": [],
                 "dismissed": [], "coverage_missing": []}

    def fake(project, subject, workflow="story", **_waivers):
        if workflow in ("plan", "spec", "ingest", "feature") and subject != "scenarios":
            return dict(converged, subject=subject)
        return real(project, subject, workflow=workflow)

    _verdicts.verdict = fake
    yield
    _verdicts.verdict = real
    # ORCH-263, the form the seven repairs of widen-origin-refusals-r4
    # gave the copies on that unit's lines: a read of
    # ``vsdd.state.verdict`` while the fake stood materialized the flat
    # name on the package, where it would outlive the test and stand for
    # a later test of another file in the same process; the fake is
    # lifted here (WB-origin-refusals-r4-1).
    state_pkg.__dict__.pop("verdict", None)

