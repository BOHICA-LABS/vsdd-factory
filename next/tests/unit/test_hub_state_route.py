"""The route, status and misc at a hub (plan widen/wave-4/hub-state.md 3.7,
3.9; the ``r`` and ``s`` rows of section 7, mostly by hand)."""

from __future__ import annotations

import json

import pytest

from tests.unit.hub_project import make_hub


@pytest.fixture(autouse=False)
def plan_review_ok_local(monkeypatch):
    """Module-local twin of survey_plan_project.plan_review_ok
    (WR-survey-build-4): the close is the verdict's; the checkpoint here
    stands the ingest review verdict in converged so the close mechanics are
    what the test exercises. "scenarios" keeps the real verdict."""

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
    # ORCH-263: a read of ``vsdd.state.verdict`` while the fake stood
    # materialized the flat name from the module; the fake is lifted here, so
    # the cached flat name goes with it and the next read in this process
    # resolves the real function again — nothing of the fake outlives the
    # test on the package.
    state_pkg.__dict__.pop("verdict", None)


def test_r_rows(tmp_path, plan_review_ok_local):
    """3.7 by hand (WR-hub-state-5): the walk through ``next_step`` answers
    `wave` and the hub widening names the member that owes its part — a
    member with no story in the wave is never named — and, every part
    closed, the wave answer widens nothing; with no cycle open, a member
    without its baseline answers `ingest` (with the member named once
    another member's baseline stands), and a second hub whose cycle opened
    and closed with no ingest run at all answers the base's cell, `ingest`
    with no member named (co-final-product-278-C1-5). The baselined member
    is made by the product (ORCH-1442, co-final-product-278-C1-5): the
    member's own run — the real ``survey ingest --repo api``, played to its
    close by the road the co-final-product-209 round's tests play it (the
    gate measured, a synthesis, a security record and two clean review
    passes, no hand) — takes api's baseline record and closes api's
    standing closure at the hub's one ``spec`` decision."""
    hub = make_hub(tmp_path)
    from tests.unit.story_ready import run_vsdd, write_caller

    marker = write_caller(hub, session_id="hub-route")

    for key, value in (("commands.test", "true"),
                       ("commands.test_report", "junit:report.xml")):
        code, out, err = run_vsdd(hub, "config", "set", key, value,
                                  environ={"HOME": str(tmp_path)})
        assert code == 0, (out, err)
    from vsdd.state import hub as SH

    # before any member's baseline stands (the hub is fresh, no cycle
    # record is there), the walk's done answers `ingest` with no member
    # named — the row's first cell
    answer = SH.route(hub, _config(hub), lambda: {"kind": "done", "command": "", "args": {}})
    assert answer["command"] == "ingest" and answer["args"] == {}
    # api's baseline stands the product's way (ORCH-1442, C1-5): the
    # member's own run — `survey ingest --repo api`, played to its close by
    # co-final-product-209's road, no hand; web's record was never taken.
    # The gate measures before any specification is approved, so the world
    # is built before the cycle below opens.
    from tests.unit.test_co_final_product_209_round import (
        _close_arrangement,
        _open_member,
    )
    from tests.unit.hub_project import vsdd as hub_vsdd

    key = marker
    run_id, head = _open_member(tmp_path, hub, key, "api")
    _close_arrangement(hub, run_id, head, "api", ("api",))
    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real member checkpoint failed: {out}\n{err}"
    closed = json.loads(out)
    assert closed["ok"] is True, closed
    assert closed["status"] == "needs_human", closed
    assert [one["id"] for one in closed["decisions"]] == ["spec"], closed
    from vsdd.state.cycles import closure_read

    record = closure_read(hub, "_standing", "ingest", "api")
    assert record is not None and record.get("state", "") == "closed", record
    assert record.get("baseline", {}).get("head"), record
    # the member's close ends at the hub's one `spec` decision: the pointer
    # the close wrote stands in the closure
    assert record.get("decision", ""), record
    # the member's own run measured api alone: web's record was never taken
    assert closure_read(hub, "_standing", "ingest", "web") is None
    # a person approves the recovered specification (K2), so the standing
    # decision does not stand open beside the cycle fixture's own
    from vsdd.state.decisions import settle_decision

    settle_decision(hub, "spec@_standing", "approve", [], "", "hub-route")

    from tests.e2e.fixtures.load import make_ready

    # the plan's wave lists only the web member's story: api owes no part
    make_ready(hub, cycle="c-1", title="Hub cycle",
               waves={"W-01": ["S-1.02"]}, session="hub-route", flush=False)
    _member_owes(hub, "S-1.02", "web")
    from vsdd.state.route import next_step

    answer = next_step(hub)
    assert answer["kind"] == "workflow" and answer["command"] == "wave", answer
    # web owes its part; api, with no story in the wave, is never named
    assert answer["args"].get("repo") == "web", answer
    assert answer["args"].get("repo") != "api"

    # every part closed: the wave answer widens nothing
    _register_wave_closure(hub, "c-1", "W-01", closed={"web": True, "api": True})
    from vsdd.state import hub as SH

    wave = {"kind": "workflow", "command": "wave", "args": {"cycle": "c-1"}}
    answer = SH.route(hub, _config(hub), lambda: dict(wave))
    assert "repo" not in answer.get("args", {}), answer

    # no baseline for one member and then for all: no cycle record stands,
    # the walk answers done, ingest follows (with args.repo once another
    # member stands)
    from tests.unit.hub_project import admitted_story

    admitted_story(hub, tmp_path, story="S-1.01", repo="api")
    admitted_story(hub, tmp_path, story="S-1.02", repo="web")
    from vsdd.state.cycles import cycle_close

    cycle_close(hub, "c-1", version="1")
    answer = SH.route(hub, _config(hub), lambda: {"kind": "done", "command": "", "args": {}})
    # api's baseline stands (the product closed it before the cycle opened),
    # web's does not: the row names the member that owes its baseline
    assert answer["command"] == "ingest" and answer["args"]["repo"] == "web"

    # the base's cell in a world the product reaches (C1-5): a second hub
    # whose cycle is opened and closed with no ingest run — no member
    # baselined, the route over a done walk answers `ingest` with no member
    # named, as the base answers it
    fresh = make_hub(tmp_path / "fresh")
    make_ready(fresh, cycle="c-1", title="Second hub",
               waves={"W-01": ["S-1.02"]}, session="hub-route", flush=False)
    _member_owes(fresh, "S-1.02", "web")
    admitted_story(fresh, tmp_path, story="S-1.01", repo="api")
    admitted_story(fresh, tmp_path, story="S-1.02", repo="web")
    cycle_close(fresh, "c-1", version="1")
    answer = SH.route(fresh, _config(fresh),
                      lambda: {"kind": "done", "command": "", "args": {}})
    # leveled with ORCH-1567 (the round co-final-product-298): the ready
    # fixture's specification stands approved, so the answer names the
    # first member in file order that holds no baseline, the walk's own
    # row answered or not; the base's cell — no member named — stands
    # where the specification is not approved
    assert answer["command"] == "ingest", answer
    assert answer["args"] == {"repo": "api"}, answer


def test_r_row3_merge_first(tmp_path):
    """WR-hub-state-26 (ORCH-43): the walk's story-less merge decision passes
    unchanged before any due stage; a due stage answers `multi` when the
    walk names no decision. The stand-in DUE is monkeypatched."""
    hub = make_hub(tmp_path)
    from vsdd.state import hub as SH

    def merge_answer():
        return {"kind": "human", "command": "", "args": {
            "reason": "the decisions: merge.maintain",
            "decisions": ["merge.maintain"]}}

    def wave_answer():
        return {"kind": "workflow", "command": "wave", "args": {}}

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(SH, "DUE", ("collect",))
        # a due judge that would fire: the ordering is what the test holds
        mp.setattr(SH, "_due", lambda stage: (lambda root: True))
        # the walk's decision row: unchanged, DUE never answers
        answer = SH.route(hub, _config(hub), merge_answer)
        assert answer["args"]["decisions"] == ["merge.maintain"]
        assert answer["command"] == ""
        # the walk's other answer: the due stage answers multi
        answer = SH.route(hub, _config(hub), wave_answer)
        assert answer == {"kind": "workflow", "command": "multi",
                          "args": {"stage": "collect"}}


def _config(hub):
    from vsdd.config import load

    return load(hub / ".factory" / "factory.toml")


def _member_owes(hub, story: str, repo: str) -> None:
    """A story file of the wave naming its member, flushed."""
    epic = "E-1"
    path = hub / ".factory" / "stories" / epic / f"{story}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(
            [
                "---",
                f"id: {story}",
                "title: Member story",
                "status: draft",
                "cycle: c-1",
                "kind: fix",
                "priority: P1",
                "criticality: medium",
                "contracts: [BC-1.00.001]",
                "demo: false",
                f"repo: {repo}",
                "---",
                "",
                "## Acceptance criteria",
                "",
                "### AC-1 (BC-1.00.001)",
                "",
                "The member story holds.",
                "",
            ]
        ),
        encoding="utf-8",
    )
    from vsdd.state.commits import flush

    result = flush(hub, "the wave's story file")
    assert result["state"] in ("committed", "clean"), result


def test_r_row3(tmp_path):
    """Row 3 answers the filled ``SH.DUE`` table (hub-run's): a ``multi``
    answer names a due stage of the table, unconditionally — on the hub with
    the split run and the pair unsettled, `contracts` (WR-hub-run-10)."""
    from tests.unit.hub_run_project import make_with_split
    from vsdd.gates import repos as RP
    from vsdd.state import hub as SH
    from vsdd.state.route import next_step

    hub = make_with_split(tmp_path)
    assert SH.DUE == ("split", "synthesize", "contracts", "integrate")
    answer = RP.split(hub)
    assert answer["ok"] is True, answer
    answer = next_step(hub)
    assert answer.get("command") == "multi", answer
    assert answer.get("args") == {"stage": "contracts"}, answer


def test_r_single(tmp_path):
    """Row 14 of 1.4: every row of the base in a single project unchanged."""
    from tests.unit._repo import make_project
    from vsdd.state.route import next_step

    single = make_project(tmp_path)
    answer = next_step(single)
    assert answer["kind"] in ("done", "human", "workflow")
    assert answer.get("command") != "multi"


def _register_wave_closure(hub, cycle: str, wave: str, *, closed: dict) -> None:
    """One part closure per member, `closed` by name."""
    from vsdd.state.cycles import closure_update

    for name, state in closed.items():
        def mutate(record: dict, state=state) -> None:
            if state:
                record["state"] = "closed"
                record["closed"] = "2026-12-02T00:00:00Z"

        closure_update(hub, cycle, "wave", f"{wave}.{name}", mutate)


_SUBSYSTEM = """\
---
id: {sid}
title: The {member} subsystem
status: active
depends_on: ""
repo: {member}
---

The {member} member's subsystem, active at the hub.
"""


def _baseline_member(hub, name: str, head: str) -> None:
    """Member ``name``'s baseline: the record under the member's subject and
    the member's standing ingest closure closed, by this test's hand — a
    stand-in for ORCH-1442's cure (round co-final-product-278: the
    hub-level ingest's close closes its members) and for nothing else."""
    from vsdd.gates.baseline import create as bl_create
    from vsdd.state.cycles import STANDING, closure_update

    bl_create(hub, "ingest", head=head, repo=name)
    closure_update(hub, STANDING, "ingest", name,
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-12-07T23:00:00Z"}))


def _multi_done_world(tmp_path, *, baselined: tuple) -> object:
    """The hub after `multi` has done its stages: the hub's own ingest unit
    closed (no baseline summary in it — a hub never holds one), the named
    members' baselines standing, the members owned by active subsystems and
    the standing ``spec`` decision approved, so no stage of the DUE table
    is due."""
    hub = make_hub(tmp_path)
    from tests.unit import survey_plan_project as spp
    from tests.unit.state_fixtures import spec_file
    from vsdd.state import hub as SH
    from vsdd.state.cycles import STANDING, closure_update

    code, out, err = spp.vsdd(hub, "config", "set", "branches.integration",
                              "main", key="", tmp=tmp_path)
    assert code == 0, (out, err)
    heads = SH.hub_heads(hub)
    for name in baselined:
        _baseline_member(hub, name, heads[name])
    closure_update(hub, STANDING, "ingest", "",
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-12-07T23:00:00Z"}))
    for sid, member in (("SS-01", "api"), ("SS-02", "web")):
        spec_file(hub, f".factory/specs/architecture/{sid}.md",
                  _SUBSYSTEM.format(sid=sid, member=member))
    spp.approve_spec(hub, standing=True)
    return hub


def test_r_real_walk_over_the_members_baseline(tmp_path):
    """ORCH-1472 (M3): the hub's route asked over the REAL walk. With every
    member baselined, the specification approved and no stage of `multi`
    due, the route answers what a single project's walk answers with a
    baseline standing — done, never `ingest` (on the base it answered
    `ingest` again after `multi`). With a member without its baseline the
    walk answers `ingest` as the base does; with the brief approved and one
    member's baseline standing the hub's branch names the member that owes
    (`args.repo`, the routes table's `once another member's baseline
    stands`)."""
    hub = _multi_done_world(tmp_path, baselined=("api", "web"))
    from vsdd.state.route import next_step
    from vsdd.state.surveys.feature import baseline_of

    assert baseline_of(hub) == "ingest"
    answer = next_step(hub)
    assert answer["kind"] == "done" and answer["command"] == "", answer

    # one member without its baseline: the walk's own ingest row answers
    # first; the route's `args` name the first member in file order that
    # holds no baseline (ORCH-1567's rule (2), the round
    # co-final-product-298's — where the base pinned the empty `args`)
    lone = _multi_done_world(tmp_path / "lone", baselined=("api",))
    assert baseline_of(lone) == ""
    answer = next_step(lone)
    assert answer["kind"] == "workflow" and answer["command"] == "ingest", answer
    assert answer["args"] == {"repo": "web"}, answer

    # the brief approved beside one member standing: the hub's branch names
    # the member that owes, over the real walk — the same answer the base
    # gives there
    owing = _multi_done_world(tmp_path / "owing", baselined=("web",))
    from vsdd.state.decisions import decision_open, settle_decision

    decision_open(owing, cycle="_standing", kind="brief",
                  packet="# the brief of record")
    settle_decision(owing, "brief@_standing", "approve", [], "", "hub-session")
    answer = next_step(owing)
    assert answer["kind"] == "workflow" and answer["command"] == "ingest", answer
    assert answer["args"].get("repo") == "api", answer


def test_r_ingest_names_the_member_once_the_specification_is_approved(
        tmp_path, plan_review_ok_local):
    """ORCH-1567's rule (2), the route's cells: wherever the specification
    is approved and a member holds no baseline, the `ingest` answer names
    the first member in file order that holds no baseline, whatever the
    walk's own row answered — the walk's own ingest row among them, which
    the base passed untouched. Where the specification is not approved the
    hub answers as today: the walk's row with no member, the done walk
    with the member named once another member's baseline stands."""
    from tests.unit.test_co_final_product_298_round import _add_member, _closed_hub, _decide
    from vsdd.state import hub as SH

    hub, key, _run = _closed_hub(tmp_path, "rule2")
    _add_member(tmp_path, hub, "db")
    def walk_ingest():
        return {"kind": "workflow", "command": "ingest", "args": {}}

    answer = SH.route(hub, _config(hub), walk_ingest)
    assert answer["command"] == "ingest" and answer["args"] == {"repo": "db"}, answer
    answer = SH.route(hub, _config(hub), lambda: {"kind": "done", "command": "", "args": {}})
    assert answer["args"] == {"repo": "db"}, answer

    # not approved: a second hub whose standing decision is settled
    # revise — the walk's own row answers with no member, as today
    hub2, key2, _run2 = _closed_hub(tmp_path, "rule2open", approve=False)
    code, out, err = _decide(hub2, tmp_path, "spec", "revise", "--",
                             "redo the recovery")
    assert code == 0, (out, err)
    _add_member(tmp_path, hub2, "db")
    answer = SH.route(hub2, _config(hub2), walk_ingest)
    assert answer["command"] == "ingest" and answer["args"] == {}, answer
    # the done walk names the member once another member's baseline stands,
    # the base's cell unchanged
    answer = SH.route(hub2, _config(hub2),
                      lambda: {"kind": "done", "command": "", "args": {}})
    assert answer["args"] == {"repo": "db"}, answer
