"""The amendment run owes again what an amendment changes (ORCH-1492,
round co-final-product-285).

The ingest leg's scout's world, built with the real stores and driven
through the real ``vsdd survey feature --amend`` and ``vsdd checkpoint
feature``: a standing ingest baseline, a first feature run complete through
its approved ``spec`` decision, and a wave's ``spec-gap`` decision settled
``amend`` — after which the route answers ``feature`` with ``amend: true``
and the amendment survey runs. Measured red on the base: ``done`` held every
stage of the first run (the run owed nothing), the frame's request named the
cycle's first request, the run record read ``amendment: false`` (so the
specification set stayed locked for the amendment's own planner writes), and
a checkpoint over a run that entered no stage still opened ``spec``.
"""

from __future__ import annotations

import json

import pytest

from tests.unit import survey_plan_project as spp
from tests.unit.test_fix_feature_baseline_resurvey import (
    REQUEST_TEXT,
    _age_lock,
    _evolve_specification,
    _project,
    _store_evolve_steps,
)

#: The stages the two pages name for an amendment (rewrite/spec/
#: workflows/feature.md "delta and route", "evolve", "checks, review";
#: rewrite/spec/topics/amendments.md "the story-writer re-traces the stories
#: the change analysis names"): the change analysis in its amendment form,
#: the stages that write the specification set, their reviews and checks.
#: The ``checks`` stage is gated: its done is the gate's own answer measured
#: now (the base's rule), and the script's review block runs the check
#: relay through ``todo('review')`` — so the entry side this round moves is
#: these stages and the review, and ``checks`` is read separately.
REOPENED = (
    "delta",
    "evolve",
    "evolve-architecture",
    "evolve-properties",
    "evolve-clones",
    "evolve-port",
    "evolve-scenarios",
    "evolve-ux",
    "review",
)


@pytest.fixture(autouse=True)
def _review_ok(monkeypatch):
    """The feature review verdict stands in converged, as the survey-plan
    tests' own fixture gives it (WR-survey-build-4): the close is the
    verdict's, and the checkpoint here stands the feature review verdict in
    converged so the close mechanics are what the tests exercise;
    "scenarios" keeps the real verdict."""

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

    monkeypatch.setattr(_verdicts, "verdict", fake)
    yield
    state_pkg.__dict__.pop("verdict", None)


def _world(tmp_path, *, gap: bool = True):
    """The leg's world: a first feature run complete through its approved
    ``spec`` decision over an evolved set; with ``gap``, the wave's
    ``spec-gap`` decision settled ``amend`` — the amendment request
    ``CR-002`` active in the open cycle."""
    root = _project(tmp_path)
    key_a = spp.caller_key(root)
    args = ["survey", "feature", "--json", "--request-uri", spp.encode(REQUEST_TEXT)]
    code, out, _err = spp.vsdd(root, *args, key=key_a, tmp=tmp_path)
    assert code == 0, out
    first = json.loads(out)
    cyc = first["cycle"]
    run_a = first["run_id"]
    _store_evolve_steps(root, run_a)
    spp.step_record(root, run_a, "review", workflow="feature", subject="")
    _evolve_specification(root)
    # The first run's delta closed with `vsdd feature route`, whose write
    # put the route into the cycle record (the leg's world: a standard
    # route's cycle).
    from vsdd.state.cycles import cycle_read, cycle_write

    record = cycle_read(root, cyc) or {}
    record["route"] = "standard"
    cycle_write(root, record)
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_a,
                               "--json", key=key_a, tmp=tmp_path)
    assert code == 0, out
    # The first run's start is aged, as the landed fixtures age a dead
    # lock's seen: stamps carry whole seconds, and the world must not hang
    # the cure on the run and the settlement falling in different ones.
    from vsdd.state import runs as runs_store
    from vsdd.state.store import write_record

    started = runs_store.run_read(root, run_a)
    started["start"] = "2026-11-01T00:00:00Z"
    write_record(runs_store.run_path(root, run_a), started,
                 cap=runs_store.RUN_CAP, schema="run-record")
    from vsdd.state.decisions import decision_status, settle_decision

    assert decision_status(root, f"spec@{cyc}") == "open", out
    settle_decision(root, f"spec@{cyc}", "approve", [], "", "sess-gap-approve")
    assert decision_status(root, f"spec@{cyc}") == "approved"
    if not gap:
        return root, cyc, key_a
    from vsdd.state.decisions import decision_open
    from vsdd.state.requests import amendments_active

    decision_open(
        root, cycle=cyc, kind="spec-gap", subject="W-01",
        packet="# spec-gap\n\nthe wave's review found a contract no row covers",
    )
    settle_decision(
        root, f"spec-gap.W-01@{cyc}", "amend", {},
        "a commit made by hand adds tally.audit.note, which no contract covers",
        "sess-gapper",
    )
    active = amendments_active(root, cyc)
    assert [record["id"] for record in active] == ["CR-002"], active
    return root, cyc, key_a


def _survey_amend(root, tmp_path, key):
    code, out, _err = spp.vsdd(root, "survey", "feature", "--amend", "--json",
                               key=key, tmp=tmp_path)
    return code, json.loads(out)


def test_the_amendment_survey_reopens_the_pages_stages(tmp_path):
    """The survey of an amendment run counts as done only the stage entries
    made after the newest active amendment request was received: the pages'
    reopened stages read not done, so the script owes and runs them."""
    root, cyc, _key_a = _world(tmp_path)
    key_b = spp.caller_key(root, session="sess-amender")
    code, data = _survey_amend(root, tmp_path, key_b)
    assert code == 0, data
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["cycle_open"]["met"] is True, data
    assert rows["gap_amended"]["met"] is True, data
    done = set(data["done"])
    for stage in REOPENED:
        assert stage not in done, (stage, data["done"])
    # Stages the pages do not name for an amendment are not reopened by the
    # cure: the survey opens nothing (its entry, where the base wrote one,
    # keeps counting), and the close is the checkpoint's own rule. The
    # checks stage is gated — its done is the gate's own answer measured
    # now, and the review block the script plays runs the check relay
    # through todo('review').
    assert "checks" in done, data["done"]


def test_the_frame_names_the_amendment_request(tmp_path):
    """The frame's request names the active amendment request — the newest
    one, whose receipt the point is read from — never the cycle's first
    request; the amendment key is true with the cycle's own spec approval
    standing."""
    root, cyc, _key_a = _world(tmp_path)
    key_b = spp.caller_key(root, session="sess-amender")
    code, data = _survey_amend(root, tmp_path, key_b)
    assert code == 0, data
    frame = data["config"]["frame"]
    assert frame["request"] == "CR-002", frame
    assert frame["amendment"] is True, frame


def test_the_resumed_amendment_is_marked_and_owed(tmp_path):
    """Without ``--amend`` — the resumed run the route's answer leads to —
    the survey that finds the active amendment request names it, marks the
    run as holding the amendment, and owes the reopened stages: the frame's
    amendment key reads true although the cycle's own ``spec`` decision
    reads approved."""
    root, cyc, _key_a = _world(tmp_path)
    key_b = spp.caller_key(root, session="sess-resume-amend")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--json",
                               key=key_b, tmp=tmp_path)
    assert code == 0, out
    data = json.loads(out)
    frame = data["config"]["frame"]
    assert frame["request"] == "CR-002", frame
    assert frame["amendment"] is True, frame
    done = set(data["done"])
    for stage in REOPENED:
        assert stage not in done, (stage, data["done"])
    from vsdd.state.runs import run_read

    assert run_read(root, data["run_id"])["amendment"] is True, data


def test_the_run_record_holds_the_amendment_and_the_set_unlocks(tmp_path):
    """The run record carries ``amendment: true`` although the cycle's own
    ``spec`` decision reads approved — that approval is what the amendment
    reopens — so the specification set is unlocked while the run holds its
    lock, and locked again from the run's end."""
    from vsdd.state.artifact_lock import write_lock
    from vsdd.state.runs import run_read

    root, cyc, _key_a = _world(tmp_path)
    key_b = spp.caller_key(root, session="sess-amender")
    code, data = _survey_amend(root, tmp_path, key_b)
    assert code == 0, data
    run_b = data["run_id"]
    record = run_read(root, run_b)
    assert record["amendment"] is True, record
    # The planner write of the amendment run meets no lock while the run is
    # live; on the base (the mark withheld) the same write met the set lock.
    assert write_lock(root, ".factory/specs/product/contracts/1.01/"
                      "BC-1.01.010.md") is None, record
    # The run ends at its checkpoint; the set is locked again.
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_b,
                               "--json", key=key_b, tmp=tmp_path)
    assert write_lock(root, ".factory/specs/product/contracts/1.01/"
                      "BC-1.01.010.md") is not None, "the set must lock again"


def test_a_run_that_entered_no_stage_opens_no_spec_decision(tmp_path):
    """A checkpoint over an amendment run that entered no stage opens no
    ``spec`` decision: its answer carries one plain sentence that the
    amendment owed nothing."""
    from vsdd.state.decisions import decision_status
    from vsdd.state.requests import request_read

    root, cyc, _key_a = _world(tmp_path)
    key_b = spp.caller_key(root, session="sess-amender")
    code, data = _survey_amend(root, tmp_path, key_b)
    assert code == 0, data
    run_b = data["run_id"]
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_b,
                               "--json", key=key_b, tmp=tmp_path)
    answer = json.loads(out)
    assert decision_status(root, f"spec@{cyc}") == "approved", answer
    assert "owed nothing" in str(answer.get("error", "")), answer
    # A request is marked done only by a run that entered its stages.
    assert request_read(root, "CR-002")["status"] == "active", answer
    # ORCH-1637 (ruled r3 (R2)): that checkpoint stamps no `review` entry —
    # the review no run since the receipt entered is not done — and the
    # next survey's done holds no review.
    from vsdd.state.cycles import closure_read
    from vsdd.state.surveys.done import stages as done_stages
    from vsdd.state.surveys.feature import FRAME

    closure = closure_read(root, cyc, "feature", "") or {}
    entry = (closure.get("stages") or {}).get("review")
    assert not (isinstance(entry, dict) and entry.get("state") == "done"), closure
    assert (closure.get("stages") or {}).get("checks", {}).get("state") \
        == "done", closure
    key_c = spp.caller_key(root, session="sess-after-nothing")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--json",
                               key=key_c, tmp=tmp_path)
    assert code == 0, out
    run_c = json.loads(out)["run_id"]
    done = set(done_stages(root, FRAME, cyc, "", run=run_c)["done"])
    assert "review" not in done, sorted(done)


def test_a_cycle_with_no_amendment_reads_as_the_base(tmp_path):
    """The forbidden direction, held: a feature run with no active
    amendment request whose survey's ``done``, frame request and amendment
    keys move not at all."""
    root, cyc, key_a = _world(tmp_path, gap=False)
    key_b = spp.caller_key(root, session="sess-resume")
    args = ["survey", "feature", "--json"]
    code, out, _err = spp.vsdd(root, *args, key=key_b, tmp=tmp_path)
    assert code == 0, out
    data = json.loads(out)
    done = set(data["done"])
    assert {"delta", "evolve", "review"} <= done, sorted(done)
    frame = data["config"]["frame"]
    assert frame["request"] == "CR-001", frame
    assert frame["amendment"] is False, frame


def test_records_after_the_amendment_point_count(tmp_path):
    """The run-record side of the one point: a run begun after the newest
    active amendment request lends its stages; a run begun before it lends
    nothing — measured through the real ``stages`` the survey calls, on the
    frame's own gates."""
    from vsdd.state.surveys.done import stages
    from vsdd.state.surveys.feature import FRAME
    from vsdd.state.store import write_record
    from vsdd.state import runs as runs_store

    root, cyc, _key_a = _world(tmp_path)
    key_c = spp.caller_key(root, session="sess-second-amend")
    code, data = _survey_amend(root, tmp_path, key_c)
    assert code == 0, data
    run_c = data["run_id"]
    for name in ("delta", "evolve", "review"):
        spp.step_record(root, run_c, name, workflow="feature", subject="")
    fresh = stages(root, FRAME, cyc, "", run=run_c)
    assert {"delta", "evolve", "review"} <= set(fresh["done"]), fresh

    # The same run record aged to before the amendment request's receipt
    # lends nothing: the point moves with the amendment's receive.
    from vsdd.state.requests import request_read
    from vsdd.state.store import parse_time

    received = request_read(root, "CR-002")["received"]
    record = runs_store.run_read(root, run_c)
    record["start"] = "2026-11-01T00:00:00Z"
    assert parse_time(received) > parse_time(record["start"])
    write_record(runs_store.run_path(root, run_c), record,
                 cap=runs_store.RUN_CAP, schema="run-record")
    aged = stages(root, FRAME, cyc, "", run=run_c)
    for stage in REOPENED:
        if stage in ("checks",):
            continue  # the gated stage's answer is measured now, not lent
        assert stage not in aged["done"], (stage, aged["done"])


# ---------------------------------------------------------------------------
# The closure side (ORCH-1492, round co-final-product-285-2): the amendment's
# clearance runs by the revise's own mechanism, in
# settle._clear_amendment beside settle._clear_revised.


def _age_closure_stamps(root, cyc) -> None:
    """The first run's stage entries aged beside its aged run record:
    stamps carry whole seconds, and the killed run's window must not reach
    the first run's stamp, or the stuck rule's walk breaks at it."""
    from vsdd.state.cycles import closure_update

    def mutate(record: dict) -> None:
        for entry in (record.get("stages") or {}).values():
            if isinstance(entry, dict) and entry.get("at"):
                entry["at"] = "2026-11-01T00:10:00Z"

    closure_update(root, cyc, "feature", "", mutate)


def _played(root, run_id: str, stages) -> None:
    """The run entered the named stages: final done step records, as the
    script's stand-in harness writes them. One record at a time, paced —
    the records' stored order is their file times, and a burst would
    scramble the work's order the closure keeps."""
    import time

    for name in stages:
        spp.step_record(root, run_id, name, workflow="feature", subject="")
        time.sleep(0.02)


def test_the_closure_hides_pre_receipt_entries_without_a_survey(tmp_path):
    """The reader side of the one point, held where no settle of the frame
    has run yet: ``stages`` over the amendment's world — no amend survey
    between the receipt and the read — counts none of the reopened stages
    from the first run's closure entries, whose ``at`` is before the
    receipt."""
    from vsdd.state.runs import runs_list
    from vsdd.state.surveys.done import stages
    from vsdd.state.surveys.feature import FRAME

    root, cyc, _key_a = _world(tmp_path)
    first = sorted(runs_list(root, workflow="feature", subject=""),
                   key=lambda record: record.get("start", ""))[0]
    fresh = stages(root, FRAME, cyc, "", run=str(first["id"]))
    done = set(fresh["done"])
    for stage in REOPENED:
        assert stage not in done, (stage, fresh["done"])
    # ``checks`` is the gated stage: its done is the gate's own answer
    # measured now, not a closure entry, and the closed first run's
    # evidence is dropped at its close — the gate is not this test's
    # subject and is not asserted.


def test_the_killed_amendment_resume_opens_spec(tmp_path):
    """A kill before the review: the amendment run entered the set's stages
    and died; the resumed run records the review, and its checkpoint opens
    the ``spec`` decision with no ``blocked.feature`` — the closure's stale
    entries were cleared at the settle, so the checkpoint stamps the
    re-entered stages anew and the assess step sees progress."""
    from vsdd.state.decisions import decision_read, decision_status
    from vsdd.state.store import StoreRefused

    root, cyc, _key_a = _world(tmp_path)
    key_b = spp.caller_key(root, session="sess-amender")
    code, data = _survey_amend(root, tmp_path, key_b)
    assert code == 0, data
    run_b = data["run_id"]
    # The kill: the run entered the set's stages before its review, and its
    # lock aged.
    _played(root, run_b, ("delta", "evolve", "evolve-ux"))
    _age_lock(root)
    # The resumed run records the review.
    key_c = spp.caller_key(root, session="sess-resume")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--json",
                               key=key_c, tmp=tmp_path)
    assert code == 0, out
    run_c = json.loads(out)["run_id"]
    spp.step_record(root, run_c, "review", workflow="feature", subject="")
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_c,
                               "--json", key=key_c, tmp=tmp_path)
    assert code == 0, out
    answer = json.loads(out)
    assert decision_status(root, f"spec@{cyc}") == "open", answer
    try:
        decision_read(root, f"blocked.feature@{cyc}")
        raise AssertionError("blocked.feature stands: " + out)
    except StoreRefused:
        pass


def test_the_revise_after_the_amendment_keeps_its_stages(tmp_path):
    """After the amendment run's checkpoint, a ``spec`` ``revise``
    ``stage=review`` is judged by the revise's own mechanism alone
    (:func:`settle._clear_revised`): the measurement the next survey's
    settle owes holds delta and the evolve stages the amendment finished
    before the named one — ``evolve-ux`` among them, the closure storing
    the stages in the order they finished across the runs since the
    receipt — and holds no review. The review the revise names and the
    gated ``checks`` stored behind it the revise clears, and ``checks`` is
    restored by its gate."""
    from vsdd.state.decisions import decision_status, settle_decision
    from vsdd.state.surveys.done import stages as done_stages
    from vsdd.state.surveys.feature import FRAME

    root, cyc, _key_a = _world(tmp_path)
    # The amendment run's checkpoint stamps must stand strictly after the
    # request's receipt: stamps carry whole seconds, and a flow inside the
    # receipt's own second would hang the kept entries on the point.
    import time

    time.sleep(1.1)
    key_b = spp.caller_key(root, session="sess-amender")
    code, data = _survey_amend(root, tmp_path, key_b)
    assert code == 0, data
    run_b = data["run_id"]
    _played(root, run_b, REOPENED)
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_b,
                               "--json", key=key_b, tmp=tmp_path)
    assert code == 0, out
    assert decision_status(root, f"spec@{cyc}") == "open", out
    # The D3 stored-order rule clears the named review and each later one;
    # every stage the amendment finished before its review stands.
    kept = set(REOPENED) - {"review"}
    assert kept, "the world keeps nothing: the case is degenerate"
    # The revise is settled a whole second after the amendment run began:
    # stamps carry whole seconds, and the measurement passes over a run
    # whose start is not before the revise's own stamp when the two fall in
    # one — the revise must be newer than the work it judges.
    time.sleep(1.1)
    settle_decision(root, f"spec@{cyc}", "revise", [("stage", "review")],
                    "redo review", "sess-reviser")
    key_c = spp.caller_key(root, session="sess-after-revise")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--json",
                               key=key_c, tmp=tmp_path)
    assert code == 0, out
    run_c = json.loads(out)["run_id"]
    # The survey's own measurement — the done the answer copies, read
    # straight, without the review verdict's answer overlay (whose strip
    # the round before this one owns).
    measured = done_stages(root, FRAME, cyc, "", run=run_c)
    done = set(measured["done"])
    for stage in kept:
        assert stage in done, (stage, sorted(done))
    assert "review" not in done, sorted(done)
    # ``checks`` is the gated stage: its done is the gate's own answer
    # measured now — with this direct read's wait it may answer pending,
    # and the gate is not this test's subject.


# ---------------------------------------------------------------------------
# co-final-product-285-C1-1: the checkpoint's guard asks the runs of the
# cycle begun after the receipt, not this run alone.


def test_the_retry_after_a_stuck_amendment_opens_spec(tmp_path):
    """An amendment run plays every stage and its lock is aged; the resumed
    run enters nothing, and its checkpoint opens ``blocked.feature``; the
    person settles ``retry``, and the next run's checkpoint opens ``spec``
    (needs_human) with the amendment request still active — the entered
    stages of the killed run count."""
    from vsdd.state.decisions import decision_status, settle_decision
    from vsdd.state.requests import request_read
    from vsdd.state.surveys.feature import NOTHING_OWED

    root, cyc, _key_a = _world(tmp_path)
    key_b = spp.caller_key(root, session="sess-amender")
    code, data = _survey_amend(root, tmp_path, key_b)
    assert code == 0, data
    run_b = data["run_id"]
    _played(root, run_b, REOPENED)
    _age_lock(root)
    _age_closure_stamps(root, cyc)
    key_c = spp.caller_key(root, session="sess-resume")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--json",
                               key=key_c, tmp=tmp_path)
    assert code == 0, out
    run_c = json.loads(out)["run_id"]
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_c,
                               "--json", key=key_c, tmp=tmp_path)
    assert code == 0, out
    assert decision_status(root, f"blocked.feature@{cyc}") == "open", out
    settle_decision(root, f"blocked.feature@{cyc}", "retry", [],
                    "the stages stand", "sess-retryer")
    key_e = spp.caller_key(root, session="sess-after-retry")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--json",
                               key=key_e, tmp=tmp_path)
    assert code == 0, out
    run_e = json.loads(out)["run_id"]
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_e,
                               "--json", key=key_e, tmp=tmp_path)
    assert code == 0, out
    answer = json.loads(out)
    assert decision_status(root, f"spec@{cyc}") == "open", answer
    assert NOTHING_OWED not in str(answer.get("error", "")), answer
    assert request_read(root, "CR-002")["status"] == "active", answer


# ---------------------------------------------------------------------------
# co-final-product-285-C1-2: the amendment holds a run only while the
# request is newer than the cycle's own spec approval.


def test_the_approval_ends_the_amendment_hold(tmp_path):
    """After the amendment run's checkpoint and the approval of the amended
    specification, a feature survey's run reads ``amendment`` false and the
    specification set stays locked while the run lives: the request waits
    for the plan checkpoint, and holds no run."""
    from vsdd.state.artifact_lock import write_lock
    from vsdd.state.decisions import decision_status, settle_decision
    from vsdd.state.runs import run_read

    root, cyc, _key_a = _world(tmp_path)
    key_b = spp.caller_key(root, session="sess-amender")
    code, data = _survey_amend(root, tmp_path, key_b)
    assert code == 0, data
    run_b = data["run_id"]
    _played(root, run_b, REOPENED)
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_b,
                               "--json", key=key_b, tmp=tmp_path)
    assert code == 0, out
    assert decision_status(root, f"spec@{cyc}") == "open", out
    # The approval is settled a whole second after the amendment run's
    # checkpoint: stamps carry whole seconds, and an approval inside the
    # request's receipt's own second would read the request as still
    # holding (the pair of the plan checkpoint's strict comparison).
    import time

    time.sleep(1.1)
    settle_decision(root, f"spec@{cyc}", "approve", [], "", "sess-approver")
    contract = ".factory/specs/product/contracts/1.01/BC-1.01.010.md"
    assert write_lock(root, contract) is not None, "the approval locks the set"
    key_d = spp.caller_key(root, session="sess-later")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--json",
                               key=key_d, tmp=tmp_path)
    assert code == 0, out
    data = json.loads(out)
    frame = data["config"]["frame"]
    assert frame["amendment"] is False, frame
    record = run_read(root, data["run_id"])
    assert not record.get("amendment"), record
    assert write_lock(root, contract) is not None, record


# ---------------------------------------------------------------------------
# co-final-product-285-C1-3: the page says what the build now answers.


def test_the_page_says_the_nothing_owed_answer():
    """topics/amendments.md carries the nothing-owed sentence beside its
    ``ends at decision spec`` promise, with the product's one answer word
    for word."""
    from tests.design import design_path
    from vsdd.state.surveys.feature import NOTHING_OWED

    page = design_path("topics/amendments.md").read_text(encoding="utf-8")
    flat = " ".join(page.split())
    assert "and ends at decision `spec`." in flat
    assert "An amendment run that entered no stage" in flat
    assert "opens no `spec` decision and marks no request done" in flat
    assert f'"{NOTHING_OWED}"' in flat


# ---------------------------------------------------------------------------
# The third pass (co-final-product-285-r3): the review of an amendment is
# one that a run since the receipt entered (ORCH-1637), the closure stores
# the stages in the order they finished across the runs since the receipt
# (ORCH-1492), and the lock asks its request again (ORCH-1492 (R8)).

#: The set files the report's cells are read on: each a planner's write of
#: its own class inside a live marked run (ORCH-1492 (R8); ORCH-1638).
LEAVE_CELLS = (
    ".factory/specs/architecture/SS-01.md",
    ".factory/specs/product/contracts/1.01/BC-1.01.001.md",
    ".factory/specs/product/contracts/1.01/BC-1.01.009.md",
    ".factory/specs/product/contracts/1.01/BC-1.01.010.md",
    ".factory/specs/product/domain/capabilities.md",
)


def test_the_kill_resumes_store_the_finishing_order(tmp_path):
    """The kill variant of the closure's stored order (ORCH-1492, ruled r3
    (R1)): the amendment run plays delta, evolve and ``evolve-ux`` and is
    killed; the resumed run plays the review and checkpoints. The closure
    stores the stages in the order they finished across the runs since the
    receipt, so a ``spec`` ``revise`` ``stage=review`` afterwards keeps
    what the killed run finished: the next survey's done holds delta,
    evolve and ``evolve-ux`` and holds no review."""
    import time

    from vsdd.state.decisions import decision_status, settle_decision
    from vsdd.state.surveys.done import stages as done_stages
    from vsdd.state.surveys.feature import FRAME

    root, cyc, _key_a = _world(tmp_path)
    time.sleep(1.1)  # the checkpoint stamps stand strictly after the receipt
    key_b = spp.caller_key(root, session="sess-amender")
    code, data = _survey_amend(root, tmp_path, key_b)
    assert code == 0, data
    run_b = data["run_id"]
    _played(root, run_b, ("delta", "evolve", "evolve-ux"))
    _age_lock(root)  # the kill
    time.sleep(1.1)  # the runs' starts order them as they ran
    key_c = spp.caller_key(root, session="sess-resume")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--json",
                               key=key_c, tmp=tmp_path)
    assert code == 0, out
    run_c = json.loads(out)["run_id"]
    spp.step_record(root, run_c, "review", workflow="feature", subject="")
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_c,
                               "--json", key=key_c, tmp=tmp_path)
    assert code == 0, out
    assert decision_status(root, f"spec@{cyc}") == "open", out
    time.sleep(1.1)  # the revise is newer than the work it judges
    settle_decision(root, f"spec@{cyc}", "revise", [("stage", "review")],
                    "redo review", "sess-reviser")
    key_d = spp.caller_key(root, session="sess-after-revise")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--json",
                               key=key_d, tmp=tmp_path)
    assert code == 0, out
    run_d = json.loads(out)["run_id"]
    done = set(done_stages(root, FRAME, cyc, "", run=run_d)["done"])
    for stage in ("delta", "evolve", "evolve-ux"):
        assert stage in done, (stage, sorted(done))
    assert "review" not in done, sorted(done)


def test_the_amendment_that_plays_no_review_opens_no_spec(tmp_path):
    """An amendment run that plays every owed stage but the review: its
    checkpoint opens no ``spec`` decision and its answer names the review
    as owed in one plain sentence (ORCH-1637, ruled r3 (R2)); the closure
    stores no ``review`` entry, and ``checks`` stands as its gate measured
    it."""
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_status
    from vsdd.state.surveys.feature import AMEND_REVIEW_OWED

    import time

    root, cyc, _key_a = _world(tmp_path)
    time.sleep(1.1)
    key_b = spp.caller_key(root, session="sess-amender")
    code, data = _survey_amend(root, tmp_path, key_b)
    assert code == 0, data
    run_b = data["run_id"]
    _played(root, run_b, [name for name in REOPENED if name != "review"])
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_b,
                               "--json", key=key_b, tmp=tmp_path)
    answer = json.loads(out)
    assert decision_status(root, f"spec@{cyc}") == "approved", answer
    assert AMEND_REVIEW_OWED in str(answer.get("error", "")), answer
    closure = closure_read(root, cyc, "feature", "") or {}
    entry = (closure.get("stages") or {}).get("review")
    assert not (isinstance(entry, dict) and entry.get("state") == "done"), closure
    assert (closure.get("stages") or {}).get("checks", {}).get("state") \
        == "done", closure


def test_the_dropped_request_ends_the_amendment_leave(tmp_path,
                                                      tmp_path_factory):
    """The lock asks its request again (ORCH-1492, ruled r3 (R8)): a
    request the request store's own writer sets ``done`` — or ``dropped`` —
    while its amendment run lives ends that run's leave at once, and the
    set's writes meet the lock again, as on the base; while the request is
    active the same writes of the live run meet none."""
    from vsdd.state.artifact_lock import write_lock
    from vsdd.state.requests import request_set

    import time

    root, cyc, _key_a = _world(tmp_path)
    time.sleep(1.1)
    key_b = spp.caller_key(root, session="sess-amender")
    code, data = _survey_amend(root, tmp_path, key_b)
    assert code == 0, data
    for rel in LEAVE_CELLS:
        assert write_lock(root, rel) is None, rel
    request_set(root, "CR-002", status="done")
    for rel in LEAVE_CELLS:
        assert write_lock(root, rel) is not None, rel
    # the dropped twin: a second world, the request dropped in the run
    dropped = tmp_path_factory.mktemp("dropped-round285")
    root2, _cyc2, _key2 = _world(dropped)
    key_b2 = spp.caller_key(root2, session="sess-amender-2")
    code, data = _survey_amend(root2, dropped, key_b2)
    assert code == 0, data
    request_set(root2, "CR-002", status="dropped")
    for rel in LEAVE_CELLS:
        assert write_lock(root2, rel) is not None, rel


def test_the_taken_over_run_keeps_its_leave(tmp_path):
    """The second condition is asked only where the cycle's own ``spec``
    decision reads approved (ruled r3 (R8)): a feature cycle's first run
    taken over before any approval, with no amendment request, is marked —
    the base's mark — and its planners' writes of the set meet no lock, as
    on the base."""
    from vsdd.state.artifact_lock import write_lock
    from vsdd.state.decisions import amendment_live, decision_open, settle_decision
    from vsdd.state.digests import spec_digest
    from vsdd.state.runs import run_read

    root, cyc, _key_a = _world(tmp_path, gap=False)
    digest, files = spec_digest(root)
    decision_open(root, cycle=cyc, kind="spec", packet="# the specification",
                  digest=digest, files=files)
    settle_decision(root, f"spec@{cyc}", "revise", [], "redo review",
                    "sess-taker")
    key_b = spp.caller_key(root, session="sess-takeover")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--json",
                               key=key_b, tmp=tmp_path)
    assert code == 0, out
    run_b = json.loads(out)["run_id"]
    assert run_read(root, run_b)["amendment"] is True, out
    assert amendment_live(root) is True, out
    for rel in LEAVE_CELLS:
        assert write_lock(root, rel) is None, rel


def test_another_cycles_amendment_marks_nothing(tmp_path, tmp_path_factory):
    """The cycle's match of an amendment (ORCH-1638, ruled r3 (R5)): an
    active amendment request whose cycle is another cycle's — made by the
    request store's own settlement writer — marks no run of this cycle. The
    plain survey's frame and done answer as in the world without the
    request, the set's writes meet the lock, and the flagged survey is
    refused by ``gap_amended``."""
    from vsdd.state.artifact_lock import write_lock
    from vsdd.state.requests import settlement_sync
    from vsdd.state.store import now as now_stamp

    root, cyc, _key_a = _world(tmp_path, gap=False)
    record = {"id": "spec-gap.W-09", "kind": "spec-gap", "choice": "amend",
              "status": "settled", "settled": now_stamp(),
              "values": {}, "note": "a change in another cycle"}
    made = settlement_sync(root, "cycle-other", record)
    assert made["kind"] == "amendment" and made["cycle"] == "cycle-other", made
    key_b = spp.caller_key(root, session="sess-other-cycle")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--json",
                               key=key_b, tmp=tmp_path)
    assert code == 0, out
    data = json.loads(out)
    frame = data["config"]["frame"]
    assert frame["amendment"] is False, frame
    assert frame["request"] == "CR-001", frame
    for rel in LEAVE_CELLS:
        assert write_lock(root, rel) is not None, rel
    code, out, _err = spp.vsdd(root, "survey", "feature", "--amend", "--json",
                               key=key_b, tmp=tmp_path)
    assert code != 0, out
    assert "no amendment request is active" in out, out
    # the same survey without the foreign request answers the same done
    plain = tmp_path_factory.mktemp("plain-round285")
    root2, _cyc2, _key2 = _world(plain, gap=False)
    key_c = spp.caller_key(root2, session="sess-plain")
    code, out2, _err = spp.vsdd(root2, "survey", "feature", "--json",
                                key=key_c, tmp=plain)
    assert code == 0, out2
    assert sorted(json.loads(out2)["done"]) == sorted(data["done"])


def test_the_amendment_clearance_reopens_a_closed_closure(tmp_path):
    """The reopen branch of the amendment's clearance (ruled r3 (R4), the
    confirmer's C2-2 (1)): a closed feature closure stands open after the
    amendment survey — ``closed`` and ``decision`` popped — and is closed
    again by the amendment run's checkpoint, with the new spec pointer."""
    from vsdd.state.cycles import closure_read

    import time

    root, cyc, _key_a = _world(tmp_path)
    time.sleep(1.1)
    key_b = spp.caller_key(root, session="sess-amender")
    code, data = _survey_amend(root, tmp_path, key_b)
    assert code == 0, data
    closure = closure_read(root, cyc, "feature", "") or {}
    assert closure.get("state") == "open", closure
    assert "closed" not in closure and "decision" not in closure, closure
    run_b = data["run_id"]
    _played(root, run_b, REOPENED)
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_b,
                               "--json", key=key_b, tmp=tmp_path)
    assert code == 0, out
    closure = closure_read(root, cyc, "feature", "") or {}
    assert closure.get("state") == "closed", closure
    assert closure.get("decision"), closure


def test_the_amendment_holds_while_its_approval_cannot_be_read(tmp_path,
                                                               monkeypatch):
    """The unreadable-approval branch of the hold (ruled r3 (R4), the
    confirmer's C2-2 (2)): a cycle whose own spec approval cannot be read
    holds every active amendment request, as the hold's branch says."""
    from vsdd.state import store as store_mod
    from vsdd.state.surveys import feature as feature_frame
    from vsdd.state.surveys import plan as plan_mod

    root, cyc, _key_a = _world(tmp_path)

    def refused(_root, _cycle):
        raise store_mod.StoreRefused("unreadable", "the approval cannot be read")

    monkeypatch.setattr(plan_mod, "own_spec_settled", refused)
    assert feature_frame._amendment_holds(root, cyc) is True


def test_the_checkpoint_review_row_runs_between_overlay_and_close():
    """The checkpoint row's order (ruled r3 (R2)): behind the stale-spec
    row at the assess step, whose table's assess step the stages step —
    the verdict's overlay — runs before, and the close's decide step
    after."""
    from vsdd.state.surveys import CHECKPOINT_STEPS, rows_after

    names = [name for name, _fn in rows_after("checkpoint", "assess")]
    assert "amend_review_checkpoint" in names, names
    assert "reopen_stale_spec" in names, names
    assert names.index("amend_review_checkpoint") \
        > names.index("reopen_stale_spec"), names
    assert CHECKPOINT_STEPS.index("stages") < CHECKPOINT_STEPS.index("assess")
    assert CHECKPOINT_STEPS.index("assess") < CHECKPOINT_STEPS.index("decide")


def test_the_page_says_the_reopened_state_and_the_dropped_request():
    """topics/amendments.md carries the ``reopened`` sentence (ruled r3
    (R3)) and the dropped-request sentence (ruled r3 (R8))."""
    from tests.design import design_path
    page = design_path("topics/amendments.md").read_text(encoding="utf-8")
    flat = " ".join(page.split())
    assert "reads `reopened` until the amendment's run finishes it" in flat
    assert "keeps its first stamp and counts for nothing" in flat
    assert "A person who drops an amendment request while its run lives" \
        in flat
    assert "is refused by the lock" in flat
    # The remedy the store answers (the round's co-final-product-285-r3-C1-5):
    # the settled gap stays settled and a dropped request stays dropped —
    # a further amendment needs a new decision, or the run ends.
    assert "The gap's decision stays settled and a dropped request stays " \
        "dropped" in flat
    assert "a further amendment needs a new `spec-gap` decision settled " \
        "`amend`" in flat
    assert "otherwise let the run end, and the set stays locked" in flat


# ---------------------------------------------------------------------------
# The second pass (co-final-product-285-r3-2): the review predicate reads the
# review loop's own records (the round's co-final-product-285-r3-C1-1), the
# second gap waits for its own run (ORCH-1637, part (iv)), the one-run
# closure's stored order is held by a test (ORCH-1492), and the route's check
# and the leave's first condition are held by tests (the round's C1-2, C1-3).


def _review_loop_records(root, run_id: str) -> None:
    """The run's review loop, recorded as the script records it: two passes
    of the architecture part, named ``review-<part>-l<loop>-p<pass>`` with
    the method ``review-specs``, the loop and the pass in the step, the
    review data the real verdict consumes — the record shape
    test_survey_build_frames.py::test_the_feature_close_consumes_the_real_
    verdict stores. The bare stage ``review`` is the tests' stand-in only;
    the script never writes it (workflows/feature.js's review loop)."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_mod

    head = head_sha(root)
    for name, pass_ in (("review-architecture-l1-p1", 1),
                        ("review-architecture-l1-p2", 2)):
        result = {
            "step": {"run": run_id, "workflow": "feature", "name": name,
                     "subject": "", "method": "review-specs", "attempt": 1,
                     "loop": 1, "pass": pass_},
            "agent_type": "vsdd-factory:adversary",
            "status": "done", "summary": "", "head": head, "artifacts": [],
            "gates": [],
            "data": {"reviewed_sha": head, "findings": [], "claim_checks": [],
                     "coverage": []},
        }
        steps_mod.store_step(root, result, "vsdd-factory:adversary", head)


def test_the_amendment_plays_its_review_loop_as_the_script_does(tmp_path):
    """A run that played the review loop as the script records it —
    ``review-architecture-l1-p1``/``-p2``, method ``review-specs``, never
    the bare stage — opens the ``spec`` decision at its checkpoint: the
    amendment's review was entered (the round's
    co-final-product-285-r3-C1-1, test (a))."""
    import time

    from vsdd.state.decisions import decision_status
    from vsdd.state.surveys.feature import AMEND_REVIEW_OWED

    root, cyc, _key_a = _world(tmp_path)
    time.sleep(1.1)  # the stamps stand strictly after the receipt
    key_b = spp.caller_key(root, session="sess-loop-amender")
    code, data = _survey_amend(root, tmp_path, key_b)
    assert code == 0, data
    run_b = data["run_id"]
    spp.step_record(root, run_b, "delta", workflow="feature", subject="")
    _review_loop_records(root, run_b)
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_b,
                               "--json", key=key_b, tmp=tmp_path)
    answer = json.loads(out)
    assert decision_status(root, f"spec@{cyc}") == "open", answer
    assert AMEND_REVIEW_OWED not in str(answer.get("error", "")), answer


def test_the_review_loop_before_the_receipt_is_owed_again(tmp_path):
    """The same review-loop records in a run begun before the newest active
    request's receipt enter nothing: the checkpoint of a run that entered
    every other stage answers AMEND_REVIEW_OWED and opens no ``spec``
    decision (the round's co-final-product-285-r3-C1-1, test (b))."""
    import time

    from vsdd.state import runs as runs_store
    from vsdd.state.decisions import decision_status
    from vsdd.state.runs import run_open
    from vsdd.state.store import write_record
    from vsdd.state.surveys.feature import AMEND_REVIEW_OWED

    root, cyc, _key_a = _world(tmp_path)
    early = run_open(root, workflow="feature", cycle=cyc,
                     session="sess-early-runner", subject="", request="")
    early["start"] = "2026-11-01T00:05:00Z"  # begun before the receipt
    write_record(runs_store.run_path(root, early["id"]), early,
                 cap=runs_store.RUN_CAP, schema="run-record")
    _review_loop_records(root, early["id"])
    time.sleep(1.1)
    key_b = spp.caller_key(root, session="sess-pre-receipt")
    code, data = _survey_amend(root, tmp_path, key_b)
    assert code == 0, data
    run_b = data["run_id"]
    spp.step_record(root, run_b, "delta", workflow="feature", subject="")
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_b,
                               "--json", key=key_b, tmp=tmp_path)
    answer = json.loads(out)
    assert decision_status(root, f"spec@{cyc}") == "approved", answer
    assert AMEND_REVIEW_OWED in str(answer.get("error", "")), answer


def test_the_finished_review_loop_is_not_owed_again_on_resume(tmp_path):
    """A killed amendment run whose review loop finished: the resumed
    survey's answer keeps the review — the answer row asks the one
    predicate, not the bare stage the real records never carry (the round's
    co-final-product-285-r3-C1-1, part (2)) — and the resumed run's
    checkpoint opens the ``spec`` decision: no review is played twice (the
    round's co-final-product-285-r3-C1-1, test (c))."""
    import time

    from vsdd.state.decisions import decision_status

    root, cyc, _key_a = _world(tmp_path)
    time.sleep(1.1)
    key_b = spp.caller_key(root, session="sess-killed-looper")
    code, data = _survey_amend(root, tmp_path, key_b)
    assert code == 0, data
    run_b = data["run_id"]
    spp.step_record(root, run_b, "delta", workflow="feature", subject="")
    _review_loop_records(root, run_b)
    _age_lock(root)  # the kill
    key_c = spp.caller_key(root, session="sess-loop-resume")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--json",
                               key=key_c, tmp=tmp_path)
    assert code == 0, out
    data = json.loads(out)
    assert "review" in data["done"], data["done"]
    run_c = data["run_id"]
    # The script plays the stages the answer still owes — the evolve
    # stages, not the review loop the answer keeps.
    spp.step_record(root, run_c, "evolve", workflow="feature", subject="")
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_c,
                               "--json", key=key_c, tmp=tmp_path)
    answer = json.loads(out)
    assert decision_status(root, f"spec@{cyc}") == "open", answer


def test_the_second_gap_waits_for_its_own_run(tmp_path):
    """A second ``spec-gap`` settled ``amend`` while the first amendment's
    run lives (ORCH-1637, ruled r3 (R2), part (iv)): the live run's
    checkpoint — its work begun before the new request's receipt — answers
    AMEND_REVIEW_OWED and opens no ``spec`` decision, and the plan's
    checkpoint marks no request done that no run begun at or after its
    receipt analysed; the next amendment run plays the stand-in review
    alone — this world's script stand-in writes no delta or evolve stage,
    which its survey's answer keeps owing — and its checkpoint opens
    ``spec``; after the approval, the plan's checkpoint marks both requests
    done."""
    import time

    from vsdd.state.decisions import (decision_open, decision_status,
                                      settle_decision)
    from vsdd.state.requests import request_read
    from vsdd.state.surveys.feature import AMEND_REVIEW_OWED

    root, cyc, _key_a = _world(tmp_path)
    time.sleep(1.1)
    key_b = spp.caller_key(root, session="sess-first-gap")
    code, data = _survey_amend(root, tmp_path, key_b)
    assert code == 0, data
    run_b = data["run_id"]
    _played(root, run_b, ("delta", "evolve"))
    # The second gap is settled amend while run B lives: the new request's
    # receipt stands after run B's start.
    time.sleep(1.1)
    decision_open(root, cycle=cyc, kind="spec-gap", subject="W-02",
                  packet="# spec-gap\n\nthe review found a second uncovered "
                         "contract")
    settle_decision(root, f"spec-gap.W-02@{cyc}", "amend", {},
                    "a second hand-made commit adds tally.audit.round, which "
                    "no contract covers", "sess-gapper-2")
    assert request_read(root, "CR-003")["status"] == "active", "the second"
    _played(root, run_b, [name for name in REOPENED
                          if name not in ("delta", "evolve")])
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_b,
                               "--json", key=key_b, tmp=tmp_path)
    answer = json.loads(out)
    assert decision_status(root, f"spec@{cyc}") == "approved", answer
    assert AMEND_REVIEW_OWED in str(answer.get("error", "")), answer
    # The plan's checkpoint marks no request done that no run begun at or
    # after its receipt analysed: both stand.
    key_p = spp.caller_key(root, session="sess-planner")
    code, out, _err = spp.vsdd(root, "survey", "plan", "--json", key=key_p,
                               tmp=tmp_path)
    assert code == 0, out
    run_p = json.loads(out)["run_id"]
    code, out, _err = spp.vsdd(root, "checkpoint", "plan", "--run", run_p,
                               "--json", key=key_p, tmp=tmp_path)
    assert code == 0, out
    assert request_read(root, "CR-002")["status"] == "active", out
    assert request_read(root, "CR-003")["status"] == "active", out
    # The next amendment run plays the stand-in review alone (delta and the
    # evolve stages stay owed in its survey's answer) and its checkpoint
    # opens spec.
    time.sleep(1.1)
    key_c = spp.caller_key(root, session="sess-second-gap")
    code, data = _survey_amend(root, tmp_path, key_c)
    assert code == 0, data
    run_c = data["run_id"]
    spp.step_record(root, run_c, "review", workflow="feature", subject="")
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_c,
                               "--json", key=key_c, tmp=tmp_path)
    assert code == 0, out
    assert decision_status(root, f"spec@{cyc}") == "open", out
    # The approval ends the hold; the plan's checkpoint marks both requests
    # done.
    time.sleep(1.1)
    settle_decision(root, f"spec@{cyc}", "approve", [], "", "sess-approver-2")
    key_q = spp.caller_key(root, session="sess-planner-2")
    code, out, _err = spp.vsdd(root, "survey", "plan", "--json", key=key_q,
                               tmp=tmp_path)
    assert code == 0, out
    run_q = json.loads(out)["run_id"]
    code, out, _err = spp.vsdd(root, "checkpoint", "plan", "--run", run_q,
                               "--json", key=key_q, tmp=tmp_path)
    assert code == 0, out
    assert request_read(root, "CR-002")["status"] == "done", out
    assert request_read(root, "CR-003")["status"] == "done", out


def test_the_one_run_closure_stores_the_finishing_order(tmp_path):
    """The one-run world's closure stores the stages in the order they
    finished (ORCH-1492, ruled r3 (R1)): after the amendment run's
    checkpoint the stored stage order is the finishing order —
    ``evolve-properties`` before ``evolve-clones``, unlike name order — so
    a later revise of one stage clears nothing the amendment finished
    before it."""
    import time

    from vsdd.state.cycles import closure_read

    root, cyc, _key_a = _world(tmp_path)
    time.sleep(1.1)
    key_b = spp.caller_key(root, session="sess-order-amender")
    code, data = _survey_amend(root, tmp_path, key_b)
    assert code == 0, data
    run_b = data["run_id"]
    _played(root, run_b, REOPENED)
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_b,
                               "--json", key=key_b, tmp=tmp_path)
    assert code == 0, out
    closure = closure_read(root, cyc, "feature", "") or {}
    stored = [name for name in (closure.get("stages") or {})
              if name in REOPENED]
    assert stored == list(REOPENED), stored
    assert stored.index("evolve-properties") < stored.index("evolve-clones"), \
        stored


def test_the_fast_route_run_is_not_marked(tmp_path, tmp_path_factory):
    """The route's check of the mark (the round's
    co-final-product-285-r3-C1-2): a feature survey's run in a cycle on a
    fast route (bugfix) is not marked — with no amendment request, and
    where an active amendment request stands too, whose hold would mark a
    standard route's run — and the specification set stays locked for its
    planners' writes."""
    from vsdd.state.artifact_lock import write_lock
    from vsdd.state.cycles import cycle_read, cycle_write
    from vsdd.state.runs import run_read

    root, cyc, _key_a = _world(tmp_path, gap=False)
    record = cycle_read(root, cyc) or {}
    record["route"] = "bugfix"
    cycle_write(root, record)
    key_b = spp.caller_key(root, session="sess-bugfix")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--json",
                               key=key_b, tmp=tmp_path)
    assert code == 0, out
    data = json.loads(out)
    assert not run_read(root, data["run_id"]).get("amendment"), out
    for rel in LEAVE_CELLS:
        assert write_lock(root, rel) is not None, rel
    # The same fast route with an active amendment request of its own: the
    # route's check alone keeps the run unmarked and the set locked.
    flagged = tmp_path_factory.mktemp("bugfix-flagged")
    root2, _cyc2, _key2 = _world(flagged)
    record2 = cycle_read(root2, _cyc2) or {}
    record2["route"] = "bugfix"
    cycle_write(root2, record2)
    key_b2 = spp.caller_key(root2, session="sess-bugfix-flagged")
    code, out, _err = spp.vsdd(root2, "survey", "feature", "--json",
                               key=key_b2, tmp=flagged)
    assert code == 0, out
    data = json.loads(out)
    assert not run_read(root2, data["run_id"]).get("amendment"), out
    for rel in LEAVE_CELLS:
        assert write_lock(root2, rel) is not None, rel


def test_the_dropped_request_keeps_the_base_leave(tmp_path):
    """The leave's first condition (the round's
    co-final-product-285-r3-C1-3): the second condition is asked only where
    the cycle's own ``spec`` decision reads approved. A cycle whose request
    was dropped and whose own ``spec`` decision reads revised: the run is
    marked — the base's mark — and keeps the base's leave; the leave reader
    answers true and the planners' writes of the set meet no lock."""
    from vsdd.state.artifact_lock import write_lock
    from vsdd.state.decisions import (amendment_live, decision_open,
                                      settle_decision)
    from vsdd.state.digests import spec_digest
    from vsdd.state.requests import request_set
    from vsdd.state.runs import run_read

    root, cyc, _key_a = _world(tmp_path)
    request_set(root, "CR-002", status="dropped")
    digest, files = spec_digest(root)
    decision_open(root, cycle=cyc, kind="spec", packet="# the specification",
                  digest=digest, files=files)
    settle_decision(root, f"spec@{cyc}", "revise", [], "redo review",
                    "sess-dropper")
    key_b = spp.caller_key(root, session="sess-drop-takeover")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--json",
                               key=key_b, tmp=tmp_path)
    assert code == 0, out
    run_b = json.loads(out)["run_id"]
    assert run_read(root, run_b)["amendment"] is True, out
    assert amendment_live(root) is True, out
    for rel in LEAVE_CELLS:
        assert write_lock(root, rel) is None, rel


# ---------------------------------------------------------------------------
# The fourth pass (ruled r4 (W1) to (W3)): the review of an amendment is one
# that a run entered since the later of the request's receipt and the newest
# settled revise or hold of the cycle's own `spec` decision, the owed
# sentence is brought level, and the two conditions the third pass's fix
# gained are held by tests.


def test_the_revise_of_the_amended_set_owes_the_review(tmp_path):
    """After the amendment run's checkpoint opened ``spec``, a person's
    ``spec`` ``revise`` ``stage=review`` of the amended set owes the review
    again (ruled r4 (W1), world (i)): the next survey's answer holds no
    ``review`` and holds ``evolve-ux``; a run that then plays nothing gets
    no ``spec`` — its checkpoint answers the review as owed; a run that
    plays the review loop again opens ``spec``. The review counts from the
    later of the request's receipt and the newest settled revise, not from
    the receipt alone."""
    import time

    from vsdd.state.decisions import decision_status, settle_decision
    from vsdd.state.surveys.feature import AMEND_REVIEW_OWED

    root, cyc, _key_a = _world(tmp_path)
    time.sleep(1.1)  # the amendment run begins after the receipt
    key_b = spp.caller_key(root, session="sess-revise-looper")
    code, data = _survey_amend(root, tmp_path, key_b)
    assert code == 0, data
    run_b = data["run_id"]
    _played(root, run_b, [name for name in REOPENED if name != "review"])
    _review_loop_records(root, run_b)
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_b,
                               "--json", key=key_b, tmp=tmp_path)
    assert code == 0, out
    assert decision_status(root, f"spec@{cyc}") == "open", out
    time.sleep(1.1)  # the revise is settled a whole second after the run
    settle_decision(root, f"spec@{cyc}", "revise", [("stage", "review")],
                    "redo review", "sess-reviser-r4")
    key_c = spp.caller_key(root, session="sess-after-revise-r4")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--json",
                               key=key_c, tmp=tmp_path)
    assert code == 0, out
    run_c = json.loads(out)["run_id"]
    answer = json.loads(out)
    assert "review" not in answer["done"], answer["done"]
    assert "evolve-ux" in answer["done"], answer["done"]
    # A run that then plays nothing: its checkpoint answers the review as
    # owed and opens no `spec` decision.
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_c,
                               "--json", key=key_c, tmp=tmp_path)
    answer = json.loads(out)
    assert AMEND_REVIEW_OWED in str(answer.get("error", "")), answer
    assert decision_status(root, f"spec@{cyc}") != "open", answer
    # A run that plays the review loop again opens `spec`.
    time.sleep(1.1)  # the run begins after the revise it answers
    key_e = spp.caller_key(root, session="sess-review-again")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--json",
                               key=key_e, tmp=tmp_path)
    assert code == 0, out
    run_e = json.loads(out)["run_id"]
    _review_loop_records(root, run_e)
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_e,
                               "--json", key=key_e, tmp=tmp_path)
    answer = json.loads(out)
    assert decision_status(root, f"spec@{cyc}") == "open", answer


def test_the_revise_naming_evolve_owes_the_stages_and_the_review(tmp_path):
    """The same world with the revise naming ``evolve`` (ruled r4 (W1),
    world (ii)): the next survey's answer owes the evolve stages and the
    review; a run that plays the evolve stages and no review gets no
    ``spec`` — its checkpoint answers the review as owed, no run since the
    revise having read the set's review."""
    import time

    from vsdd.state.decisions import decision_status, settle_decision
    from vsdd.state.surveys.feature import AMEND_REVIEW_OWED

    root, cyc, _key_a = _world(tmp_path)
    time.sleep(1.1)
    key_b = spp.caller_key(root, session="sess-evolve-looper")
    code, data = _survey_amend(root, tmp_path, key_b)
    assert code == 0, data
    run_b = data["run_id"]
    _played(root, run_b, [name for name in REOPENED if name != "review"])
    _review_loop_records(root, run_b)
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_b,
                               "--json", key=key_b, tmp=tmp_path)
    assert code == 0, out
    assert decision_status(root, f"spec@{cyc}") == "open", out
    time.sleep(1.1)  # the revise is settled a whole second after the run
    settle_decision(root, f"spec@{cyc}", "revise", [("stage", "evolve")],
                    "redo the change analysis", "sess-reviser-evolve")
    key_c = spp.caller_key(root, session="sess-after-evolve")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--json",
                               key=key_c, tmp=tmp_path)
    assert code == 0, out
    run_c = json.loads(out)["run_id"]
    answer = json.loads(out)
    done = set(answer["done"])
    for stage in ("evolve", "evolve-ux", "review"):
        assert stage not in done, (stage, answer["done"])
    assert "delta" in done, answer["done"]
    # The answer run ends at its checkpoint: it plays nothing, and its
    # checkpoint answers the review as owed.
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_c,
                               "--json", key=key_c, tmp=tmp_path)
    answer = json.loads(out)
    assert AMEND_REVIEW_OWED in str(answer.get("error", "")), answer
    # A run that plays the evolve stages and no review gets no `spec`.
    time.sleep(1.1)  # the run begins after the revise it answers
    key_d = spp.caller_key(root, session="sess-evolve-no-review")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--json",
                               key=key_d, tmp=tmp_path)
    assert code == 0, out
    run_d = json.loads(out)["run_id"]
    _played(root, run_d, ("evolve", "evolve-ux"))
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_d,
                               "--json", key=key_d, tmp=tmp_path)
    answer = json.loads(out)
    assert AMEND_REVIEW_OWED in str(answer.get("error", "")), answer
    assert decision_status(root, f"spec@{cyc}") != "open", answer


def test_the_blocked_review_record_is_owed_at_the_checkpoint(tmp_path):
    """The amendment run plays delta and the evolve stages, and its one
    review record ``review-architecture-l1-p1`` (method ``review-specs``)
    is stored ``blocked``: no final done record of the review loop stands,
    so the checkpoint answers AMEND_REVIEW_OWED and opens no ``spec``
    decision (ruled r4 (W2)) — the spec decision stays approved over the
    amended set whose reviewer refused."""
    import time

    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_mod
    from vsdd.state.decisions import decision_status
    from vsdd.state.surveys.feature import AMEND_REVIEW_OWED

    root, cyc, _key_a = _world(tmp_path)
    time.sleep(1.1)
    key_b = spp.caller_key(root, session="sess-blocked-looper")
    code, data = _survey_amend(root, tmp_path, key_b)
    assert code == 0, data
    run_b = data["run_id"]
    _played(root, run_b, [name for name in REOPENED
                          if name not in ("review",)])
    head = head_sha(root)
    result = {
        "step": {"run": run_b, "workflow": "feature",
                 "name": "review-architecture-l1-p1", "subject": "",
                 "method": "review-specs", "attempt": 1, "loop": 1,
                 "pass": 1},
        "agent_type": "vsdd-factory:adversary",
        "status": "blocked", "summary": "", "head": head, "artifacts": [],
        "gates": [],
        "data": {"reviewed_sha": head, "findings": [], "claim_checks": [],
                 "coverage": []},
    }
    steps_mod.store_step(root, result, "vsdd-factory:adversary", head)
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_b,
                               "--json", key=key_b, tmp=tmp_path)
    answer = json.loads(out)
    assert decision_status(root, f"spec@{cyc}") == "approved", answer
    assert AMEND_REVIEW_OWED in str(answer.get("error", "")), answer


def test_the_closure_without_a_reopened_entry_keeps_the_runs_own_order(tmp_path):
    """In a cycle with an active amendment request, a checkpoint whose
    closure holds no ``reopened`` entry among the stages it writes stores
    its new entries as the run's own final done records order them (ruled
    r4 (W2)): the finishing order is asked only where a ``reopened`` entry
    stands, so the stored order here is ``evolve-ux`` first — the run's own
    record order — not the earlier run's ``delta``."""
    import time

    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_status, settle_decision

    root, cyc, _key_a = _world(tmp_path)
    time.sleep(1.1)
    key_b = spp.caller_key(root, session="sess-order-b")
    code, data = _survey_amend(root, tmp_path, key_b)
    assert code == 0, data
    run_b = data["run_id"]
    _played(root, run_b, REOPENED)
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_b,
                               "--json", key=key_b, tmp=tmp_path)
    assert code == 0, out
    assert decision_status(root, f"spec@{cyc}") == "open", out
    # The revise names the first stage: every closure entry goes, and the
    # next run's checkpoint writes its entries into a closure that holds
    # no `reopened` entry.
    time.sleep(1.1)
    settle_decision(root, f"spec@{cyc}", "revise", [("stage", "delta")],
                    "redo the lot", "sess-reviser-order")
    time.sleep(1.1)  # the run begins after the revise it answers
    key_c = spp.caller_key(root, session="sess-order-c")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--json",
                               key=key_c, tmp=tmp_path)
    assert code == 0, out
    run_c = json.loads(out)["run_id"]
    _played(root, run_c, ("evolve-ux", "delta"))
    spp.vsdd(root, "checkpoint", "feature", "--run", run_c,
             "--json", key=key_c, tmp=tmp_path)
    closure = closure_read(root, cyc, "feature", "") or {}
    stored = [name for name in (closure.get("stages") or {})
              if name in ("delta", "evolve-ux", "checks")]
    assert stored == ["evolve-ux", "delta", "checks"], stored


def _review_loop_one_pass(root, run_id: str) -> None:
    """The run's review loop, recorded as the script records it and
    converging at its first pass: a single
    ``review-architecture-l1-p1`` (method ``review-specs``, the same record
    shape :func:`_review_loop_records` stores)."""

    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_mod

    head = head_sha(root)
    result = {
        "step": {"run": run_id, "workflow": "feature",
                 "name": "review-architecture-l1-p1", "subject": "",
                 "method": "review-specs", "attempt": 1, "loop": 1,
                 "pass": 1},
        "agent_type": "vsdd-factory:adversary",
        "status": "done", "summary": "", "head": head, "artifacts": [],
        "gates": [],
        "data": {"reviewed_sha": head, "findings": [], "claim_checks": [],
                 "coverage": []},
    }
    steps_mod.store_step(root, result, "vsdd-factory:adversary", head)


def _scenarios_check_record(root, run_id: str) -> None:
    """The scenarios check recorded behind the review loop, as the script
    writes it where no scenario file stands: method
    ``holdout-scenarios``, the run's last record."""

    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_mod

    head = head_sha(root)
    result = {
        "step": {"run": run_id, "workflow": "feature",
                 "name": "scenarios-check", "subject": "scenarios",
                 "method": "holdout-scenarios", "attempt": 1},
        "status": "done", "summary": "no scenario file", "head": head,
        "artifacts": [], "gates": [], "data": {},
    }
    steps_mod.store_step(root, result, "clerk", head)


def _amend_run_opens_spec(root, tmp_path, cyc, tag, *, scen=False,
                          skip=()):
    """The amendment run B of the granted worlds: every stage the
    amendment survey reopens less the review and the skipped ones, the
    review loop, and — where the world holds one — the scenarios check;
    its checkpoint opens ``spec``. The caller key is returned for the
    run's own."""
    import time

    from vsdd.state.decisions import decision_status

    time.sleep(1.1)  # the amendment run begins after the receipt
    key_b = spp.caller_key(root, session=f"sess-{tag}-b")
    code, data = _survey_amend(root, tmp_path, key_b)
    assert code == 0, data
    run_b = data["run_id"]
    _played(root, run_b, [name for name in REOPENED
                          if name != "review" and name not in skip])
    _review_loop_records(root, run_b)
    if scen:
        _scenarios_check_record(root, run_b)
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run",
                               run_b, "--json", key=key_b, tmp=tmp_path)
    assert code == 0, out
    assert decision_status(root, f"spec@{cyc}") == "open", out
    return key_b


def _granted_next(root, tmp_path, cyc, tag, run_tag, *, passes=2,
                  scen=False, skip=()):
    """The next run after the amendment run's: its survey, the run plays
    what its survey hands — the stages the answer holds not done in their
    order, then the review loop where the review is not done, and the
    scenarios check behind it where the world has one — and its
    checkpoint, which the base grants: it answers with no error and opens
    the ``spec`` decision. The survey the world holds next waits on that
    decision, the person's to settle, as the report's worlds end."""
    import time

    key = spp.caller_key(root, session=f"sess-{tag}-{run_tag}")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--json",
                               key=key, tmp=tmp_path)
    assert code == 0, out
    answer = json.loads(out)
    run_id = answer["run_id"]
    done = set(answer.get("done") or [])
    _played(root, run_id, [name for name in REOPENED
                           if name != "review" and name not in done
                           and name not in skip])
    if "review" not in done:
        if passes == 1:
            _review_loop_one_pass(root, run_id)
        else:
            _review_loop_records(root, run_id)
        if scen:
            _scenarios_check_record(root, run_id)
    from vsdd.state.decisions import decision_status

    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run",
                               run_id, "--json", key=key, tmp=tmp_path)
    answer = json.loads(out)
    assert code == 0, answer
    assert answer.get("error", "") == "", answer
    assert decision_status(root, f"spec@{cyc}") == "open", answer
    time.sleep(1.1)  # the next survey begins after the run it follows
    code, out, _err = spp.vsdd(root, "survey", "feature", "--json",
                               key=key, tmp=tmp_path)
    assert code == 1, out
    assert "waits on decision spec" in out, out


def test_r4_delta_handed_one_pass(tmp_path):
    """After a person's ``spec`` ``revise`` of the amended set names
    ``delta``, a run that plays what its survey hands is granted ``spec``
    where the replayed review loop converges at its first pass (the ruled
    second pass of co-final-product-397, the report's world r4): the
    checkpoint opens the ``spec`` decision over a one-pass loop."""

    import time

    from vsdd.state.decisions import settle_decision

    root, cyc, _key_a = _world(tmp_path)
    _amend_run_opens_spec(root, tmp_path, cyc, "r4")
    time.sleep(1.1)  # the revise is settled a whole second after the run
    settle_decision(root, f"spec@{cyc}", "revise", [("stage", "delta")],
                    "redo delta", "sess-r4-reviser")
    time.sleep(1.1)  # the run begins after the revise it answers
    _granted_next(root, tmp_path, cyc, "r4", "c", passes=1)


def test_r5_delta_handed_with_scenarios_check(tmp_path):
    """After a person's ``spec`` ``revise`` of the amended set names
    ``delta``, a run that plays what its survey hands is granted ``spec``
    where the run's last record is the scenarios check (the ruled second
    pass of co-final-product-397, the report's world r5): the checkpoint
    opens the ``spec`` decision with the check standing after the review
    loop's re-entry."""

    import time

    from vsdd.state.decisions import settle_decision

    root, cyc, _key_a = _world(tmp_path)
    _amend_run_opens_spec(root, tmp_path, cyc, "r5", scen=True)
    time.sleep(1.1)  # the revise is settled a whole second after the run
    settle_decision(root, f"spec@{cyc}", "revise", [("stage", "delta")],
                    "redo delta", "sess-r5-reviser")
    time.sleep(1.1)  # the run begins after the revise it answers
    _granted_next(root, tmp_path, cyc, "r5", "c", scen=True)


def test_r13_revise_names_a_skipped_stage(tmp_path):
    """A person's ``spec`` ``revise`` that names a stage the amendment's
    road skipped — ``evolve-ux`` of a specification with no ux part —
    grants ``spec`` to a run that plays what its survey hands (the ruled
    second pass of co-final-product-397, the report's world r13): the
    skipped stage is played by no run, and the checkpoint opens the
    ``spec`` decision."""
    skip = ("evolve-ux", "evolve-port")

    import time

    from vsdd.state.decisions import settle_decision

    root, cyc, _key_a = _world(tmp_path)
    _amend_run_opens_spec(root, tmp_path, cyc, "r13", skip=skip)
    time.sleep(1.1)  # the revise is settled a whole second after the run
    settle_decision(root, f"spec@{cyc}", "revise",
                    [("stage", "evolve-ux")], "redo ux", "sess-r13-reviser")
    time.sleep(1.1)  # the run begins after the revise it answers
    _granted_next(root, tmp_path, cyc, "r13", "c", skip=skip)


def test_p3_plain_evolve_handed(tmp_path):
    """A cycle with no amendment: after the ``spec`` decision of the
    frame's first run is opened and a person's ``revise`` names
    ``evolve``, a run that plays what its survey hands is granted ``spec``
    (the ruled second pass of co-final-product-397, the report's world
    p3): the plain road's checkpoint opens the ``spec`` decision."""

    import time

    from vsdd.state import runs as runs_store
    from vsdd.state.cycles import cycle_read, cycle_write
    from vsdd.state.decisions import decision_status, settle_decision
    from vsdd.state.store import write_record

    root = _project(tmp_path)
    key_a = spp.caller_key(root)
    code, out, _err = spp.vsdd(root, "survey", "feature", "--json",
                               "--request-uri", spp.encode(REQUEST_TEXT),
                               key=key_a, tmp=tmp_path)
    assert code == 0, out
    first = json.loads(out)
    cyc, run_a = first["cycle"], first["run_id"]
    _store_evolve_steps(root, run_a)
    _review_loop_records(root, run_a)
    _evolve_specification(root)
    record = cycle_read(root, cyc) or {}
    record["route"] = "standard"
    cycle_write(root, record)
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run",
                               run_a, "--json", key=key_a, tmp=tmp_path)
    assert code == 0, out
    started = runs_store.run_read(root, run_a)
    started["start"] = "2026-11-01T00:00:00Z"
    write_record(runs_store.run_path(root, run_a), started,
                 cap=runs_store.RUN_CAP, schema="run-record")
    assert decision_status(root, f"spec@{cyc}") == "open", out
    time.sleep(1.1)  # the revise is settled a whole second after the run
    settle_decision(root, f"spec@{cyc}", "revise", [("stage", "evolve")],
                    "redo the evolve stages", "sess-p3-reviser")
    time.sleep(1.1)  # the run begins after the revise it answers
    _granted_next(root, tmp_path, cyc, "p3", "c")


def test_the_owed_sentence_speaks_of_the_later_point():
    """The checkpoint's owed sentence is level with the predicate (ruled r4
    (W1), the words ruled with C2-2): the review counts from the later of
    the request's receipt and the newest settled revise, hold or direct of
    a decision of the cycle's feature frame."""
    from vsdd.state.surveys.feature import AMEND_REVIEW_OWED

    assert AMEND_REVIEW_OWED == ("the amendment's review is owed: no run "
                                 "begun at or after the later of the "
                                 "request's receipt and the newest settled "
                                 "revise, hold or direct of a decision of "
                                 "the cycle's feature frame entered it")


def test_the_page_says_the_review_counts_from_the_later_point():
    """topics/amendments.md says the review's point (ruled r4 (W1), the
    words ruled with C2-2): the later of the request's receipt and the
    newest settled revise, hold or direct of a decision of the cycle's
    feature frame."""
    from tests.design import design_path

    page = design_path("topics/amendments.md").read_text(encoding="utf-8")
    flat = " ".join(page.split())
    assert "The review the amendment owes is one a run entered since the " \
        "later of the request's receipt and the newest settled `revise`, " \
        "`hold` or `direct` of a decision of the cycle's feature frame" \
        in flat


def test_the_blocked_direct_after_the_review_owes_the_review(tmp_path):
    """A person's ``direct`` on a ``blocked.feature`` decision of the cycle
    stands in the revise family (D3; ORCH-40), and the review of the
    amendment counts from its settled stamp (ruled r4 (W1), the unit of
    the revise point as ``done.stages`` reads it): after the amendment run
    played its stages and its review loop and a stuck run opened
    ``blocked.feature``, the direct settled on it re-owes the review — the
    next survey's answer holds no ``review``, and a run that plays the
    stages its answer owes but no review is answered AMEND_REVIEW_OWED at
    the checkpoint, the ``spec`` decision staying approved."""
    import time

    from vsdd.state.decisions import decision_status, settle_decision
    from vsdd.state.surveys.feature import AMEND_REVIEW_OWED

    root, cyc, _key_a = _world(tmp_path)
    time.sleep(1.1)  # the amendment run begins after the receipt
    key_b = spp.caller_key(root, session="sess-direct-looper")
    code, data = _survey_amend(root, tmp_path, key_b)
    assert code == 0, data
    run_b = data["run_id"]
    _played(root, run_b, [name for name in REOPENED if name != "review"])
    _review_loop_records(root, run_b)
    _age_lock(root)
    time.sleep(1.1)  # the stuck run begins after the play it follows
    key_b2 = spp.caller_key(root, session="sess-direct-stuck")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--json",
                               key=key_b2, tmp=tmp_path)
    assert code == 0, out
    run_b2 = json.loads(out)["run_id"]
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_b2,
                               "--json", key=key_b2, tmp=tmp_path)
    assert code == 0, out
    assert decision_status(root, f"blocked.feature@{cyc}") == "open", out
    time.sleep(1.1)  # the direct is settled a whole second after the stamps
    settle_decision(root, f"blocked.feature@{cyc}", "direct", [],
                    "carry on", "sess-directer")
    time.sleep(1.1)  # the run begins after the direct it answers
    key_c = spp.caller_key(root, session="sess-direct-after")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--json",
                               key=key_c, tmp=tmp_path)
    assert code == 0, out
    run_c = json.loads(out)["run_id"]
    answer = json.loads(out)
    assert "review" not in answer["done"], answer["done"]
    # The run plays the stages its answer owes — delta and the evolve
    # stages — and no review.
    _played(root, run_c, [name for name in REOPENED if name != "review"])
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_c,
                               "--json", key=key_c, tmp=tmp_path)
    answer = json.loads(out)
    assert AMEND_REVIEW_OWED in str(answer.get("error", "")), answer
    assert decision_status(root, f"spec@{cyc}") == "approved", answer


def test_the_second_receipt_after_a_revise_owes_the_review(tmp_path):
    """The receipt side of the later point (ruled r4 (W1)): a second
    ``spec-gap`` settled ``amend`` after a settled revise re-owes the
    review of its own receipt — a run begun after the revise but before
    the second receipt played the review over the older set alone, and its
    checkpoint answers AMEND_REVIEW_OWED, the ``spec`` decision staying at
    its revise; with the later point made the earlier, the second receipt
    would open the ``spec`` decision over CR-003, which no run since its
    receipt reviewed."""
    import time

    from vsdd.state.decisions import decision_open, decision_status
    from vsdd.state.decisions import settle_decision
    from vsdd.state.requests import amendments_active
    from vsdd.state.surveys.feature import AMEND_REVIEW_OWED

    root, cyc, _key_a = _world(tmp_path)
    time.sleep(1.1)  # the amendment run begins after the receipt
    key_b = spp.caller_key(root, session="sess-second-receipt-b")
    code, data = _survey_amend(root, tmp_path, key_b)
    assert code == 0, data
    run_b = data["run_id"]
    _played(root, run_b, [name for name in REOPENED if name != "review"])
    _review_loop_records(root, run_b)
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_b,
                               "--json", key=key_b, tmp=tmp_path)
    assert code == 0, out
    assert decision_status(root, f"spec@{cyc}") == "open", out
    time.sleep(1.1)  # the revise is settled a whole second after the run
    settle_decision(root, f"spec@{cyc}", "revise", [("stage", "review")],
                    "redo review", "sess-second-reviser")
    time.sleep(1.1)  # the run begins after the revise it answers
    key_c = spp.caller_key(root, session="sess-second-runner")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--json",
                               key=key_c, tmp=tmp_path)
    assert code == 0, out
    run_c = json.loads(out)["run_id"]
    _review_loop_records(root, run_c)
    # The second spec-gap is settled amend a whole second after run C
    # began: its receipt is the newest one, and no run since it reviews.
    time.sleep(1.1)
    decision_open(
        root, cycle=cyc, kind="spec-gap", subject="W-02",
        packet="# spec-gap\n\nthe second wave's review found another gap",
    )
    settle_decision(
        root, f"spec-gap.W-02@{cyc}", "amend", {},
        "a second commit by hand adds tally.audit.kind, no contract covers",
        "sess-second-gapper",
    )
    active = amendments_active(root, cyc)
    assert [record["id"] for record in active] == ["CR-002", "CR-003"], active
    _played(root, run_c, ("delta",))
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_c,
                               "--json", key=key_c, tmp=tmp_path)
    answer = json.loads(out)
    assert AMEND_REVIEW_OWED in str(answer.get("error", "")), answer
    assert decision_status(root, f"spec@{cyc}") == "revise", answer



