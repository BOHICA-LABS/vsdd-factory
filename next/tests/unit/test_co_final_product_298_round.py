"""The round co-final-product-298 (ORCH-1473's (N2), ORCH-1567, ORCH-1600,
ORCH-1474's (N3), ORCH-1454's sentence): at a hub behind the round
co-final-product-278's cure, a member's run that cannot end is refused
before any agent starts; at a hub whose specification is approved the
hub-level ingest survey is refused before a run opens, the heal standing
before the refusal; the healing checkpoint says what it closed; the
member's run is told its member. The hub worlds are played through the
real survey, checkpoint, gate and status, as the round 278 tests play
them."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from tests.unit.hub_project import caller, clone_member, make_hub
from tests.unit.story_ready import run_vsdd

NEXT = Path(__file__).resolve().parents[2]

_MAP = ("The blade: `repos/api/app.py` and `repos/api/readme.md`.\n"
        "The other: `repos/web é/app.py` and `repos/web é/readme.md`.\n")


@pytest.fixture()
def plan_review_ok_local(monkeypatch):
    """Module-local twin of survey_plan_project.plan_review_ok (the suite's
    device, as round 278's file holds it): the close mechanics are what the
    tests exercise, and the review verdict stands in converged."""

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
    state_pkg.__dict__.pop("verdict", None)


def _configure(hub, tmp_path) -> None:
    for key, value in (("commands.test", "echo '<testsuite/>' > report.xml"),
                       ("commands.test_report", "junit:report.xml")):
        code, out, err = run_vsdd(hub, "config", "set", key, value,
                                  environ={"HOME": str(tmp_path / "home")})
        assert code == 0, (out, err)


def _survey(hub, key, tmp_path, *args: str):
    environ = {"HOME": str(tmp_path / "home"), "VSDD_CALLER": key}
    return run_vsdd(hub, "survey", "ingest", "--wait", "180",
                    "--json", *args, environ=environ)


def _checkpoint(hub, key, tmp_path, run_id: str):
    environ = {"HOME": str(tmp_path / "home"), "VSDD_CALLER": key}
    return run_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                    "--wait", "180", "--json", environ=environ)


def _decide(hub, tmp_path, *tokens: str):
    return run_vsdd(hub, "decide", *tokens, "--json",
                    environ={"HOME": str(tmp_path / "home")})


def _status_next(hub, tmp_path) -> dict:
    code, out, err = run_vsdd(hub, "status", "--json",
                              environ={"HOME": str(tmp_path / "home")})
    assert code == 0, (out, err)
    return json.loads(out)["next"]


def _analyse(hub, text: str = _MAP) -> None:
    analysis = hub / ".factory" / "analysis" / "codebase"
    analysis.mkdir(parents=True, exist_ok=True)
    (analysis / "map.md").write_text(text, encoding="utf-8")


def _plant_review(hub, run_id: str, head: str) -> None:
    from tests.unit.caller_markers import shipped
    from vsdd.state import steps as steps_store

    steps_store.store_step(
        hub,
        {"step": {"run": run_id, "workflow": "ingest", "name": "review",
                  "subject": "", "method": "port-analysis", "attempt": 1},
         "status": "done", "summary": "", "head": head,
         "artifacts": [], "gates": [], "data": {}},
        "vsdd-factory:codebase-analyzer", head, origin=shipped(),
    )


def _heads(hub) -> dict:
    from vsdd.state import hub as SH

    return SH.hub_heads(hub)


def _closure(hub, subject: str) -> dict | None:
    from vsdd.state.cycles import STANDING, closure_read

    return closure_read(hub, STANDING, "ingest", subject)


def _closed_hub(tmp_path, name: str, approve: bool = True):
    """A hub whose hub-level close baselined both members, the
    specification's decision open, or approved when ``approve``."""
    hub = make_hub(tmp_path / name)
    _configure(hub, tmp_path)
    key = caller(hub)
    code, out, err = _survey(hub, key, tmp_path)
    assert code == 0, (out, err)
    run_id = json.loads(out)["run_id"]
    _analyse(hub)
    _plant_review(hub, run_id, _heads(hub)["api"])
    code, out, err = _checkpoint(hub, key, tmp_path, run_id)
    assert code == 0, (out, err)
    assert json.loads(out)["status"] == "needs_human", out
    if approve:
        code, out, err = _decide(hub, tmp_path, "spec", "approve")
        assert code == 0, (out, err)
    return hub, key, run_id


def _add_member(tmp_path, hub, name: str) -> None:
    # the seed is made under the hub's own name, so two hubs of one test
    # each take their member without a collision (clone_member makes the
    # seed under the path it is given)
    clone_member(tmp_path / hub.parent.name, hub, name, f"repos/{name}")
    config_path = hub / ".factory" / "factory.toml"
    text = config_path.read_text(encoding="utf-8")
    text = (text.rstrip("\n")
            + f"\n\n[[repo]]\nname = \"{name}\"\npath = \"repos/{name}\"\nurl = "
            + json.dumps(str(tmp_path / f"seed-{name}.git"))
            + "\nbranches = {integration = \"main\", protected = [\"main\"], "
              "release = \"main\"}\n\n")
    config_path.write_text(text, encoding="utf-8")


def test_the_hubs_ingest_is_refused_and_the_member_named(tmp_path, plan_review_ok_local):
    """ORCH-1567: at a hub whose specification is approved the hub-level
    ingest survey is refused before a run is opened — no run id, the
    sentence naming `vsdd survey ingest --repo <member>` for each member
    that holds no baseline — and the route names the member, whatever the
    walk's own row answered. The bound's cells: a hub whose specification
    is not approved answers as today, and the steady hub's refusal names
    no member."""
    hub, key, _run = _closed_hub(tmp_path, "n07")
    _add_member(tmp_path, hub, "db")
    code, out, err = _survey(hub, key, tmp_path)
    answer = json.loads(out)
    assert code == 1, (out, err)
    assert answer["ok"] is False and answer["run_id"] == "", answer
    assert ("the specification is approved: a hub-level ingest cannot be "
            "measured now" in answer["error"]), answer
    assert "vsdd survey ingest --repo db" in answer["error"], answer
    # the status's own answer names the member
    assert _status_next(hub, tmp_path) == {"kind": "workflow", "command": "ingest",
                                           "args": {"repo": "db"}}
    # the walk's own ingest row answered: the member is named all the same
    from vsdd.config import load
    from vsdd.state import hub as SH

    walked = SH.route(hub, load(hub / ".factory" / "factory.toml"),
                      lambda: {"kind": "workflow", "command": "ingest", "args": {}})
    assert walked == {"kind": "workflow", "command": "ingest",
                      "args": {"repo": "db"}}, walked

    # the bound: a hub whose specification is not approved answers as today
    hub2, key2, _run2 = _closed_hub(tmp_path, "notapproved", approve=False)
    code, out, err = _decide(hub2, tmp_path, "spec", "revise", "--",
                             "redo the recovery")
    assert code == 0, (out, err)
    assert _status_next(hub2, tmp_path)["args"] == {}, _status_next(hub2, tmp_path)
    code, out, err = _survey(hub2, key2, tmp_path)
    assert code == 0, (out, err)
    assert json.loads(out)["run_id"], out

    # the steady hub: every member holds its baseline, the sentence names
    # no member, and the answer's next is the route's multi
    hub3, key3, _r3 = _closed_hub(tmp_path, "steady")
    code, out, err = _survey(hub3, key3, tmp_path)
    answer = json.loads(out)
    assert code == 1 and answer["ok"] is False, (out, err)
    assert "every member holds its baseline" in answer["error"], answer
    assert "--repo" not in answer["error"], answer
    assert answer["next"]["command"] == "multi", answer


def test_the_survey_heals_the_half_closed_hub(tmp_path, plan_review_ok_local):
    """ORCH-1600's rule (1): where the refusal would stand, the survey
    first calls the hook's close — the hub's own unit closed, each member's
    open closure closed where its record stands whole at the member's
    present head — names the members it closed, and the healed hub answers
    where its route stands, not the refusal. No run is opened. Beside it,
    C1-5: the freed death world's status names the hub-level ingest — the
    one run whose survey heals — and never a member's own run."""
    hub = make_hub(tmp_path / "death")
    _configure(hub, tmp_path)
    key = caller(hub)
    _analyse(hub)
    from tests.unit.hub_project import SESSION
    from vsdd.gates import gate_ingest
    from vsdd.state import hub as SH
    from vsdd.state import locks
    from vsdd.state.cycles import STANDING

    site = SH.site(hub, "")
    run_id = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="ingest", subject="",
        session=SESSION, cycle=STANDING, repository="", stories=[],
    )["run"]["id"]
    measured = gate_ingest.measure(hub, "", run_id, wait=180)
    assert measured["ok"] is True and measured["passed"] is True, measured
    _plant_review(hub, run_id, _heads(hub)["api"])
    _die_at_the_hook(tmp_path, hub, run_id)
    assert _closure(hub, "")["state"] == "closed"
    assert _closure(hub, "api")["state"] != "closed"
    code, out, err = _decide(hub, tmp_path, "spec", "approve")
    assert code == 0, (out, err)
    # the dead run's lock is the route's first word while it stands; freed,
    # the healed hub's answer names the route's multi (the base's own
    # lock-line cell, unchanged by this round)
    code, out, err = run_vsdd(hub, "lock", "release", "--json",
                              environ={"HOME": str(tmp_path / "home"),
                                       "VSDD_CALLER": key})
    assert code in (0, 1), (out, err)

    # C1-5: the route names the hub-level ingest in the heal's world — the
    # hub's own closure reads closed and each member's open closure holds a
    # record the heal would take — so the member's own run never opens
    assert _status_next(hub, tmp_path) == {"kind": "workflow", "command": "ingest",
                                           "args": {}}
    code, out, err = _survey(hub, key, tmp_path)
    answer = json.loads(out)
    # the healed answer: no run opened, the sentence names the members, and
    # the hub answers where its route stands — `multi` after the approval —
    # not the refusal (ORCH-1600's rule (1), the shipped script ends a run
    # on exactly this shape with nothing opened); the shape the script's
    # early return reads: ok false at exit 1
    assert code == 1 and answer["ok"] is False, (out, err)
    assert answer["run_id"] == "", answer  # no run opened: the hub is healed
    assert ("the members api, web are baselined by the records this run took"
            in answer["error"]), answer
    assert answer["next"]["command"] == "multi", answer
    assert answer["next"]["args"] == {"stage": "synthesize"}, answer
    assert _closure(hub, "api")["state"] == "closed"
    assert _closure(hub, "web")["state"] == "closed"
    # the healed hub's route stands at the synthesis
    assert _status_next(hub, tmp_path)["command"] == "multi"


def test_the_healing_checkpoint_says_what_it_closed(tmp_path, plan_review_ok_local):
    """ORCH-1600's rule (2): a checkpoint that closes a member an earlier
    checkpoint of the hub's closed unit left open says it in its answer in
    one sentence; the ordinary hub-level close answers byte for byte as
    the base answered it."""
    hub = make_hub(tmp_path / "heal")
    _configure(hub, tmp_path)
    key = caller(hub)
    _analyse(hub)
    from tests.unit.hub_project import SESSION
    from vsdd.gates import gate_ingest
    from vsdd.state import hub as SH
    from vsdd.state import locks
    from vsdd.state.cycles import STANDING

    site = SH.site(hub, "")
    run_id = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="ingest", subject="",
        session=SESSION, cycle=STANDING, repository="", stories=[],
    )["run"]["id"]
    measured = gate_ingest.measure(hub, "", run_id, wait=180)
    assert measured["ok"] is True and measured["passed"] is True, measured
    _plant_review(hub, run_id, _heads(hub)["api"])
    _die_at_the_hook(tmp_path, hub, run_id)
    # the dead run's own checkpoint, typed by hand: the heal, said — in the
    # answer's `notes`, beside `ok` true and exit 0, composed as the base
    # composes them (C1, the confirm of ORCH-1600: the healing checkpoint
    # does not read as a failed run)
    code, out, err = _checkpoint(hub, key, tmp_path, run_id)
    answer = json.loads(out)
    assert code == 0 and answer["ok"] is True, (out, err)
    assert answer["status"] == "needs_human", answer
    assert answer["error"] == "", answer
    assert ("the members api, web are baselined by the records this run took"
            in answer["notes"]), answer
    assert _closure(hub, "api")["state"] == "closed"
    assert _closure(hub, "web")["state"] == "closed"

    # the ordinary close: no sentence, byte for byte as on the base — the
    # first close of a hub-level run the round's own helpers brought to
    # their close (a checkpoint of the open run, not of a closed one)
    hub2 = make_hub(tmp_path / "ordinary")
    _configure(hub2, tmp_path)
    key2 = caller(hub2)
    code, out, err = _survey(hub2, key2, tmp_path)
    assert code == 0, (out, err)
    run2 = json.loads(out)["run_id"]
    _analyse(hub2)
    _plant_review(hub2, run2, _heads(hub2)["api"])
    code, out, err = _checkpoint(hub2, key2, tmp_path, run2)
    answer = json.loads(out)
    assert code == 0 and answer["ok"] is True, (out, err)
    assert answer["error"] == "", answer
    # ORCH-1600's bound: the first answer of an ordinary close holds no
    # `notes`, and its key set is the base's
    assert "notes" not in answer, answer
    assert sorted(answer.keys()) == sorted(
        ("ok", "error", "status", "progress", "decisions", "next", "sync",
         "not_pushed", "uncommitted")), answer


def test_after_a_revise_the_hubs_survey_is_accepted(tmp_path, plan_review_ok_local):
    """(g): after a revise of the hub's specification the hub-level survey
    typed again is accepted — the refusal is for an approved specification
    and nowhere else — and its close opens the decision anew."""
    hub, key, _run = _closed_hub(tmp_path, "revise", approve=False)
    code, out, err = _decide(hub, tmp_path, "spec", "revise", "--",
                             "redo the recovery")
    assert code == 0, (out, err)
    assert _status_next(hub, tmp_path)["args"] == {}
    code, out, err = _survey(hub, key, tmp_path)
    answer = json.loads(out)
    assert code == 0 and answer["ok"] is True, (out, err)
    assert answer["run_id"], answer
    _analyse(hub)
    _plant_review(hub, answer["run_id"], _heads(hub)["api"])
    code, out, err = _checkpoint(hub, key, tmp_path, answer["run_id"])
    assert code == 0, (out, err)
    assert json.loads(out)["status"] == "needs_human", out
    code, out, err = _decide(hub, tmp_path, "spec", "approve")
    assert code == 0, (out, err)
    assert _status_next(hub, tmp_path)["args"] == {"stage": "synthesize"}


def test_a_members_run_that_cannot_end_is_refused(tmp_path, plan_review_ok_local):
    """(N2)'s three worlds, through the real commands: the member whose
    baseline stands (leveled under the approval: the remedy names the
    members that hold no baseline, not the hub-level run), the member the
    hub's file does not name, and — at the row — the run that would hold
    no amendment where one is owed. The can-end world beside them: a member
    added after the approval, under the amendment, is taken."""
    hub, key, _run = _closed_hub(tmp_path, "n2")
    _add_member(tmp_path, hub, "db")
    # can end: admitted as on the base
    code, out, err = _survey(hub, key, tmp_path, "--repo", "db")
    answer = json.loads(out)
    assert code == 0 and answer["ok"] is True, (out, err)
    assert answer["subject"] == "db", answer
    assert answer["config"]["frame"]["repo"] == "db", answer
    # world 1: the member is baselined — the remedy names the member's own
    # run for the members that hold no baseline, never the hub-level run
    code, out, err = _survey(hub, key, tmp_path, "--repo", "api")
    assert code == 2, (out, err)
    assert "--repo api: its baseline stands" in out, out
    assert "run survey ingest without --repo" not in out, out
    assert "vsdd survey ingest --repo db" in out, out
    # world 2: the member is unknown
    code, out, err = _survey(hub, key, tmp_path, "--repo", "nosuch")
    assert code == 2, (out, err)
    assert "--repo nosuch is no [[repo]] entry" in out, out


def test_no_amendment_where_one_is_owed_is_refused(tmp_path, monkeypatch):
    """(N2)'s third world at the row that grants the amendment
    (state/surveys/row_hub.py::_set_amendment): where the approved state
    cannot be read the run would hold no amendment where one is owed and
    could not end — refused before the run opens, the sentence saying
    which. Without the refusal the row stamps no amendment and the run
    opens (the base's cell, played beside it)."""
    hub = make_hub(tmp_path)
    from types import SimpleNamespace

    from vsdd.state import store
    from vsdd.state.surveys import Stop, row_hub

    class Boom(store.StoreError):
        pass

    import vsdd.state.decisions as dec
    real = dec.spec_approved

    def broken(root):
        raise Boom("the decision store does not read")

    ctx = SimpleNamespace(root=hub, amendment=None, site=None)
    monkeypatch.setattr(dec, "spec_approved", broken)
    with pytest.raises(Stop) as excinfo:
        row_hub._set_amendment(ctx)
    assert "no amendment where one is owed" in str(excinfo.value), excinfo.value
    monkeypatch.setattr(dec, "spec_approved", real)
    row_hub._set_amendment(ctx)
    assert ctx.amendment is False


def test_the_unreadable_approved_state_is_stood_up_for_every_reader(
        tmp_path, plan_review_ok_local, monkeypatch):
    """C1-4: each reader that stands in for a ``spec_approved`` that raises
    ``StoreError`` answers through the stand-in — the hub-level survey
    refuses before the run opens (the sentence family of row_hub's
    ``_set_amendment``), the route's reader reads no approval (the base's
    road, no member named), the checkpoint's discriminator reads nothing
    (no heal sentence on that reading), and the baselined member's refusal
    stands byte for byte as the base gave it."""
    hub, key, _run = _closed_hub(tmp_path, "c14")
    _add_member(tmp_path, hub, "db")
    from types import SimpleNamespace

    import vsdd.state.cycles as cycles_mod
    import vsdd.state.decisions as dec
    import vsdd.state.hub as hub_module
    from vsdd.config import load
    from vsdd.state import store
    from vsdd.state.surveys import Stop, ingest as ingest_module, row_hub

    class Boom(store.StoreError):
        pass

    def broken(root):
        raise Boom("the decision store does not read")

    def broken_read(*args, **kwargs):
        raise Boom("the closure store does not read")

    # 1. survey_flush: the hub-level survey is refused before the run opens
    with monkeypatch.context() as m:
        m.setattr(dec, "spec_approved", broken)
        with pytest.raises(Stop) as excinfo:
            ingest_module.survey_flush(SimpleNamespace(root=hub, subject=""))
    assert "the specification's approved state cannot be read" in str(excinfo.value), excinfo.value
    assert excinfo.value.code == 1, excinfo.value

    # 2. the route's reader: an unreadable answer is no approval — the
    # base's road, the ingest answer unnamed (no repo, no args)
    with monkeypatch.context() as m:
        m.setattr(dec, "spec_approved", broken)
        answer = hub_module.route(hub, load(hub / ".factory" / "factory.toml"),
                                  lambda: {"kind": "workflow", "command": "ingest", "args": {}})
    assert answer["command"] == "ingest" and answer["args"] == {}, answer

    # 3. the checkpoint's discriminator: the hub's closure unreadable —
    # nothing is read, no heal sentence is owed on that reading
    ctx2 = SimpleNamespace(root=hub, subject="")
    with monkeypatch.context() as m:
        m.setattr(cycles_mod, "closure_read", broken_read)
        ingest_module.checkpoint_run(ctx2)
    assert not hasattr(ctx2, "hub_closed_before"), ctx2

    # 4. the baselined member's refusal: byte for byte the base's sentence
    ctx3 = SimpleNamespace(root=hub)
    with monkeypatch.context() as m:
        m.setattr(dec, "spec_approved", broken)
        text = row_hub._baselined_refusal(ctx3, "api")
    assert text == ("--repo api: its baseline stands; ingest runs once at a "
                    "member: run survey ingest without --repo"), text


def test_a_single_project_answers_as_today(tmp_path, plan_review_ok_local):
    """The bound's cell: a single project moves not — its ingest survey
    opens a run as on the base, and its route answers the walk's row."""
    from tests.unit._repo import make_project
    from vsdd.state.route import next_step

    single = make_project(tmp_path / "single")
    code, out, err = run_vsdd(single, "config", "set", "commands.test",
                              "echo '<testsuite/>' > report.xml",
                              environ={"HOME": str(tmp_path / "home")})
    assert code == 0, (out, err)
    code, out, err = _survey(single, caller(single), tmp_path)
    answer = json.loads(out)
    assert code == 0 and answer["ok"] is True and answer["run_id"], (out, err)
    assert "config" in answer and "frame" in answer["config"]
    assert "repo" not in answer["config"]["frame"], answer
    walked = next_step(single)
    assert walked.get("command") != "multi", walked


def test_a_failed_members_own_run_is_not_healed(tmp_path, plan_review_ok_local):
    """(C2-1, (K1)): the heal and the route's heal-first branch take a
    member only where a standing record of a hub-level run covers it and no
    standing run record has the member as its subject. A member whose own
    run opened and ended ``--outcome failed`` keeps ORCH-1567's rule (2)'s
    road: the status names ``ingest --repo <member>``, the hub-level survey
    answers exit 1 with the refusal that names ``vsdd survey ingest --repo
    <member>`` — never the healed sentence —, the member's closure stays
    open, the specification's decision reads approved as before, and the
    member's own run is accepted again."""
    hub, key, _run = _closed_hub(tmp_path, "failed-member")
    _add_member(tmp_path, hub, "db")
    code, out, err = _survey(hub, key, tmp_path, "--repo", "db")
    answer = json.loads(out)
    assert code == 0 and answer["ok"] is True, (out, err)
    code, out, err = run_vsdd(hub, "checkpoint", "ingest", "--run",
                              answer["run_id"], "--outcome", "failed",
                              "--wait", "180", "--json",
                              environ={"HOME": str(tmp_path / "home"),
                                       "VSDD_CALLER": key})
    assert json.loads(out)["status"] == "failed", (out, err)
    assert _closure(hub, "db")["state"] != "closed"
    # the member keeps its own run's road
    assert _status_next(hub, tmp_path) == {
        "kind": "workflow", "command": "ingest", "args": {"repo": "db"}}
    code, out, err = _survey(hub, key, tmp_path)
    healed = json.loads(out)
    assert code == 1 and healed["ok"] is False and healed["run_id"] == "", (out, err)
    assert "are baselined by the records this run took" not in healed["error"], healed
    assert "vsdd survey ingest --repo db" in healed["error"], healed
    assert _closure(hub, "db")["state"] != "closed"
    from vsdd.state.decisions import spec_approved

    approved, _detail = spec_approved(hub)
    assert approved is True
    # the member's own run is accepted again
    code, out, err = _survey(hub, key, tmp_path, "--repo", "db")
    again = json.loads(out)
    assert code == 0 and again["ok"] is True, (out, err)


def test_a_members_run_dead_after_its_gate_is_not_healed(tmp_path, plan_review_ok_local):
    """(C2-1, (K1)) the twin of the failed world: the member's own run dead
    after its gate, the lock freed by hand — the same road kept: the status
    names the member's own run and the hub-level survey refuses, never
    healing a member whose own run stands behind the record."""
    hub, key, _run = _closed_hub(tmp_path, "dead-member")
    _add_member(tmp_path, hub, "db")
    code, out, err = _survey(hub, key, tmp_path, "--repo", "db")
    answer = json.loads(out)
    assert code == 0 and answer["ok"] is True, (out, err)
    run_id = answer["run_id"]
    # the member's gate: its analysis map cites the member's files, so the
    # gate passes and the record the dead run took stands at its head
    _analyse(hub, "The blade: `repos/db/app.py` and `repos/db/readme.md`.\n")
    from vsdd.gates import gate_ingest

    measured = gate_ingest.measure(hub, "", run_id, wait=180, repo="db")
    assert measured["ok"] is True and measured["passed"] is True, measured
    code, out, err = run_vsdd(hub, "lock", "release", "--json",
                              environ={"HOME": str(tmp_path / "home"),
                                       "VSDD_CALLER": key})
    assert code in (0, 1), (out, err)
    assert _status_next(hub, tmp_path) == {
        "kind": "workflow", "command": "ingest", "args": {"repo": "db"}}
    code, out, err = _survey(hub, key, tmp_path)
    healed = json.loads(out)
    assert code == 1 and healed["ok"] is False and healed["run_id"] == "", (out, err)
    assert "are baselined by the records this run took" not in healed["error"], healed
    assert "vsdd survey ingest --repo db" in healed["error"], healed
    assert _closure(hub, "db")["state"] != "closed"


def test_the_one_reader_reads_the_import_cell_alike(tmp_path, plan_review_ok_local):
    """(K6): the unit's reader of ``a member that holds no baseline`` asks
    co-final-product-284's (``state/surveys/feature.py``) and keeps no rule
    of its own, and the seats that ask it read the member as the feature's
    precondition does. A member baselined by an ``import`` closure closed
    with its record is read baselined by the reader, by the route and by
    the hub-level survey's refusal, and ``vsdd survey ingest --repo
    <member>`` is refused with ``its baseline stands``; where a member's
    standing ``ingest`` closure is closed and its record is missing, the
    reader names it, the route names its own run and what the survey prints
    is accepted when typed."""
    from tests.unit.test_co_final_product_284_round import _hub_world
    from vsdd.config import load
    from vsdd.gates.baseline import create as bl_create
    from vsdd.state import hub as SH
    from vsdd.state.cycles import STANDING, closure_update
    from vsdd.state.surveys import ingest as ingest_module

    # the import cell
    hub = _hub_world(tmp_path, baselined=("api",))
    heads = SH.hub_heads(hub)
    bl_create(hub, "import", head=heads["web"], repo="web")
    closure_update(hub, STANDING, "import", "web",
                   lambda record: record.update(
                       {"state": "closed", "closed": "2026-12-07T23:00:00Z"}))
    config = load(hub / ".factory" / "factory.toml")
    assert ingest_module.members_without_baseline(hub, config) == []
    walked = SH.route(hub, config,
                      lambda: {"kind": "workflow", "command": "ingest", "args": {}})
    assert walked == {"kind": "workflow", "command": "ingest", "args": {}}, walked
    done = SH.route(hub, config, lambda: {"kind": "done", "command": "", "args": {}})
    assert done == {"kind": "done", "command": "", "args": {}}, done
    code, out, err = _survey(hub, caller(hub), tmp_path)
    refused = json.loads(out)
    assert code == 1 and refused["ok"] is False, (out, err)
    assert "vsdd survey ingest --repo web" not in refused["error"], refused
    code, out, err = _survey(hub, caller(hub), tmp_path, "--repo", "web")
    assert code == 2, (out, err)
    assert "--repo web: its baseline stands" in out, out

    # the ingest-closed-without-record cell
    hub2 = _hub_world(tmp_path / "norecord", baselined=("api",),
                      closed_without_record=("web",))
    config2 = load(hub2 / ".factory" / "factory.toml")
    assert ingest_module.members_without_baseline(hub2, config2) == ["web"]
    walked2 = SH.route(hub2, config2,
                       lambda: {"kind": "workflow", "command": "ingest", "args": {}})
    assert walked2 == {"kind": "workflow", "command": "ingest",
                       "args": {"repo": "web"}}, walked2
    code, out, err = _survey(hub2, caller(hub2), tmp_path, "--repo", "web")
    answer = json.loads(out)
    assert code == 0 and answer["ok"] is True, (out, err)


def test_the_taken_run_reopens_the_member_closure(tmp_path, plan_review_ok_local):
    """(the pass co-final-product-298-r2-2, the cell ``ingest closed
    without its record``): where a member's standing ``ingest`` closure
    reads closed with no record behind it, the take ``survey ingest --repo
    <member>`` is accepted and reopens that closure once the run is open,
    before the take writes its record,
    so that only the member's own close baselines it. The run ended
    ``--outcome failed`` leaves the member unbaselined: the one reader
    names it, the status names its own run, and ``survey feature`` is
    refused with ``no baseline exists`` — never a member counted baselined
    without its review."""
    from tests.unit.test_co_final_product_284_round import (_hub_world,
                                                            _survey_feature)
    from vsdd.config import load
    from vsdd.state.surveys.ingest import members_without_baseline

    hub = _hub_world(tmp_path, baselined=("api",), closed_without_record=("web",))
    key = caller(hub)
    code, out, err = _survey(hub, key, tmp_path, "--repo", "web")
    answer = json.loads(out)
    assert code == 0 and answer["ok"] is True, (out, err)
    code, out, err = run_vsdd(hub, "checkpoint", "ingest", "--run",
                              answer["run_id"], "--outcome", "failed",
                              "--wait", "180", "--json",
                              environ={"HOME": str(tmp_path / "home"),
                                       "VSDD_CALLER": key})
    assert json.loads(out)["status"] == "failed", (out, err)
    # the take took the record under a closure the take itself reopened:
    # the member is not counted baselined without its review
    assert _closure(hub, "web")["state"] != "closed"
    config = load(hub / ".factory" / "factory.toml")
    named = members_without_baseline(hub, config)
    assert named == ["web"], named
    assert _status_next(hub, tmp_path) == {
        "kind": "workflow", "command": "ingest", "args": {"repo": "web"}}
    code, data = _survey_feature(hub, tmp_path)
    assert code == 1, data
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["baseline_exists"]["met"] is False, data
    assert "no baseline exists" in rows["baseline_exists"]["detail"], data

    # the killed twin (the r3 ruling (T2)): the take's reopen stands behind
    # a run that was opened, its gate measured, and freed by hand — the
    # member is counted baselined by no run of its own all the same
    hub2 = _hub_world(tmp_path / "taken-killed", baselined=("api",),
                      closed_without_record=("web",))
    key2 = caller(hub2)
    code, out, err = _survey(hub2, key2, tmp_path, "--repo", "web")
    answer = json.loads(out)
    assert code == 0 and answer["ok"] is True, (out, err)
    _analyse(hub2, "The other: `repos/web é/app.py` and"
             " `repos/web é/readme.md`.\n")
    from vsdd.gates import gate_ingest

    measured = gate_ingest.measure(hub2, "", answer["run_id"], wait=180,
                                   repo="web")
    assert measured["ok"] is True and measured["passed"] is True, measured
    code, out, err = run_vsdd(hub2, "lock", "release", "--json",
                              environ={"HOME": str(tmp_path / "home"),
                                       "VSDD_CALLER": key2})
    assert code in (0, 1), (out, err)
    assert _closure(hub2, "web")["state"] != "closed"
    config2 = load(hub2 / ".factory" / "factory.toml")
    assert members_without_baseline(hub2, config2) == ["web"]


def test_the_ordinary_close_baselines_whose_record_stands(tmp_path,
                                                          plan_review_ok_local):
    """(the pass co-final-product-298-r2-2, C2-1's part (1)): the one
    predicate gates the survey's heal alone; no checkpoint asks it. The
    ordinary close, where the hub's own unit closes in that same
    checkpoint, is ungated. A member whose record its own failed run took
    is closed by the hub-level run's ordinary close, as ``since`` answers,
    and the status after the approval answers the route's ``multi``, not
    the member's own run again; the member left without a record is
    named."""
    hub = make_hub(tmp_path / "ordinary")
    _configure(hub, tmp_path)
    key = caller(hub)
    # api's own run: opened (the take writes its record at the open) and
    # ended --outcome failed — a record at api's head with api's own run
    # behind it. Its close opens no decision: the hub-level survey can
    # still open.
    code, out, err = _survey(hub, key, tmp_path, "--repo", "api")
    answer = json.loads(out)
    assert code == 0 and answer["ok"] is True, (out, err)
    code, out, err = run_vsdd(hub, "checkpoint", "ingest", "--run",
                              answer["run_id"], "--outcome", "failed",
                              "--wait", "180", "--json",
                              environ={"HOME": str(tmp_path / "home"),
                                       "VSDD_CALLER": key})
    assert json.loads(out)["status"] == "failed", (out, err)
    from vsdd.gates.baseline import read as bl_read
    from vsdd.state.runs import run_read

    ended = run_read(hub, answer["run_id"])
    assert ended is not None and ended.get("ended"), (out, err)
    # the record api's own run took stands whole at api's head
    assert bl_read(hub, "ingest", repo="api") is not None
    # the hub-level run's ordinary close: the hub's unit closes in this
    # same checkpoint, and the members whose records stand are closed
    # beside it, ungated
    code, out, err = _survey(hub, key, tmp_path)
    assert code == 0, (out, err)
    run_id = json.loads(out)["run_id"]
    _analyse(hub)
    _plant_review(hub, run_id, _heads(hub)["api"])
    code, out, err = _checkpoint(hub, key, tmp_path, run_id)
    answer = json.loads(out)
    assert answer["status"] == "needs_human", (out, err)
    # api is closed by the ordinary close, ungated — its record the
    # hub-level run's gate took, though api's own failed run stands behind
    # it; web, whose record the same gate took, is closed beside the hub
    assert _closure(hub, "api")["state"] == "closed"
    assert _closure(hub, "web")["state"] == "closed"
    code, out, err = _decide(hub, tmp_path, "spec", "approve")
    assert code == 0, (out, err)
    assert _status_next(hub, tmp_path) == {
        "kind": "workflow", "command": "multi", "args": {"stage": "synthesize"}}


def test_the_no_cycle_seat_asks_the_one_reader(tmp_path):
    """(the pass co-final-product-298-r2-2, C2-1's part (2)): the route's
    last branch — a hub with no cycle open whose walk answers done — asks
    the one reader at its seat. A member baselined by an ``import`` alone
    is read baselined there too, and the seat names the member that owes;
    a member whose standing ``ingest`` closure reads closed without its
    record is read unbaselined, and where every member then owes the
    unapproved seat names nobody."""
    from tests.unit.test_co_final_product_284_round import _hub_world
    from vsdd.config import load
    from vsdd.gates.baseline import create as bl_create
    from vsdd.state import hub as SH
    from vsdd.state.cycles import STANDING, closure_update

    def done():
        return {"kind": "done", "command": "", "args": {}}

    hub = _hub_world(tmp_path / "import", baselined=(), spec_approved=False)
    heads = SH.hub_heads(hub)
    bl_create(hub, "import", head=heads["api"], repo="api")
    closure_update(hub, STANDING, "import", "api",
                   lambda record: record.update(
                       {"state": "closed", "closed": "2026-12-07T23:00:00Z"}))
    config = load(hub / ".factory" / "factory.toml")
    walked = SH.route(hub, config, done)
    assert walked == {"kind": "workflow", "command": "ingest",
                      "args": {"repo": "web"}}, walked

    hub2 = _hub_world(tmp_path / "norecord", baselined=(), spec_approved=False,
                      closed_without_record=("api",))
    config2 = load(hub2 / ".factory" / "factory.toml")
    walked2 = SH.route(hub2, config2, done)
    assert walked2 == {"kind": "workflow", "command": "ingest",
                       "args": {}}, walked2


def test_a_run_record_that_does_not_parse_is_not_taken(tmp_path,
                                                       plan_review_ok_local):
    """(the pass co-final-product-298-r2-2, C2-1's part (3)): the heal's
    world, a run record that does not parse — the member whose record the
    dead hub-level run took is not taken: the predicate answers no from a
    run store it cannot read whole, and the route names the member's own
    run, never the hub-level heal."""
    hub = make_hub(tmp_path / "parse")
    _configure(hub, tmp_path)
    key = caller(hub)
    _analyse(hub)
    from tests.unit.hub_project import SESSION
    from vsdd.config import load
    from vsdd.gates import gate_ingest
    from vsdd.state import hub as SH
    from vsdd.state import locks
    from vsdd.state.cycles import STANDING
    from vsdd.state.surveys.ingest import _heal_takes

    site = SH.site(hub, "")
    run_id = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="ingest", subject="",
        session=SESSION, cycle=STANDING, repository="", stories=[],
    )["run"]["id"]
    measured = gate_ingest.measure(hub, "", run_id, wait=180)
    assert measured["ok"] is True and measured["passed"] is True, measured
    _plant_review(hub, run_id, _heads(hub)["api"])
    _die_at_the_hook(tmp_path, hub, run_id)
    assert _closure(hub, "")["state"] == "closed"
    code, out, err = _decide(hub, tmp_path, "spec", "approve")
    assert code == 0, (out, err)
    code, out, err = run_vsdd(hub, "lock", "release", "--json",
                              environ={"HOME": str(tmp_path / "home"),
                                       "VSDD_CALLER": key})
    assert code in (0, 1), (out, err)
    # the world heals while every record reads
    assert _heal_takes(hub, "api") is True
    assert _heal_takes(hub, "web") is True
    broken = hub / ".factory" / "local" / "runs" / "r-broken0"
    broken.mkdir(parents=True)
    (broken / "run.json").write_text("{ not a run record", encoding="utf-8")
    assert _heal_takes(hub, "api") is False
    assert _heal_takes(hub, "web") is False
    config = load(hub / ".factory" / "factory.toml")
    walked = SH.route(hub, config,
                      lambda: {"kind": "workflow", "command": "ingest",
                               "args": {}})
    assert walked["args"] == {"repo": "api"}, walked


def test_the_heal_names_the_member_it_declines(tmp_path, plan_review_ok_local):
    """(C2-1's naming, re-ruled by the r3 ruling (T1)): the survey's heal
    names the member the predicate declines — ``the member <m> stays open:
    its own run stands behind its record; run survey ingest --repo <m>`` —
    beside the healed sentence for the members it took; the checkpoint's
    own close, which asks no predicate and closes the member as the base
    does, is seated in
    test_the_checkpoint_beside_a_failed_run_closes_the_member."""
    hub = make_hub(tmp_path / "declined")
    _configure(hub, tmp_path)
    key = caller(hub)
    _add_member(tmp_path, hub, "db")
    code, out, err = _survey(hub, key, tmp_path, "--repo", "db")
    answer = json.loads(out)
    assert code == 0 and answer["ok"] is True, (out, err)
    code, out, err = run_vsdd(hub, "checkpoint", "ingest", "--run",
                              answer["run_id"], "--outcome", "failed",
                              "--wait", "180", "--json",
                              environ={"HOME": str(tmp_path / "home"),
                                       "VSDD_CALLER": key})
    assert json.loads(out)["status"] == "failed", (out, err)
    # the hub-level run dead at the hook, its records taken: the world of
    # ORCH-1600, beside db's own failed run
    from tests.unit.hub_project import SESSION
    from vsdd.state import hub as SH
    from vsdd.state import locks
    from vsdd.state.cycles import STANDING
    from vsdd.gates import gate_ingest

    _analyse(hub, _MAP + "The third: `repos/db/app.py` and `repos/db/readme.md`.\n")
    site = SH.site(hub, "")
    run_id = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="ingest", subject="",
        session=SESSION, cycle=STANDING, repository="", stories=[],
    )["run"]["id"]
    measured = gate_ingest.measure(hub, "", run_id, wait=180)
    assert measured["ok"] is True and measured["passed"] is True, measured
    _plant_review(hub, run_id, _heads(hub)["api"])
    _die_at_the_hook(tmp_path, hub, run_id)
    assert _closure(hub, "")["state"] == "closed"
    # the specification approved, the survey typed (the dead run's lock
    # stands; the heal stops before any run opens): the heal takes api
    # and web and declines db, named in the answer's error beside the
    # healed sentence (the r3 ruling (T1): the naming's seat is the
    # survey's heal; this test types db's own failed checkpoint and the
    # dying run's, and never the dead hub-level run's checkpoint by hand
    # after the heal: that close is held by
    # test_the_checkpoint_beside_a_failed_run_closes_the_member)
    code, out, err = _decide(hub, tmp_path, "spec", "approve")
    assert code == 0, (out, err)
    code, out, err = _survey(hub, key, tmp_path)
    healed = json.loads(out)
    assert code == 1 and healed["ok"] is False and healed["run_id"] == "", (out, err)
    assert ("the members api, web are baselined by the records this run took"
            in healed["error"]), healed
    assert ("the member db stays open: its own run stands behind its record"
            in healed["error"]), healed
    assert "run survey ingest --repo db" in healed["error"], healed
    assert _closure(hub, "api")["state"] == "closed"
    assert _closure(hub, "web")["state"] == "closed"
    assert _closure(hub, "db")["state"] != "closed"


def test_the_checkpoint_beside_a_failed_run_closes_the_member(
        tmp_path, plan_review_ok_local):
    """(the r3 ruling (T1), world (2)): the dead hub-level run's checkpoint
    typed by hand beside a member whose own run ended ``--outcome failed``
    — the close asks no predicate and closes the member as the base does:
    exit 0, ok true, ``needs_human``, no error, the healed sentence in
    `notes` (the hub's unit read closed before)."""
    hub = make_hub(tmp_path / "ckpt-declined")
    _configure(hub, tmp_path)
    key = caller(hub)
    _add_member(tmp_path, hub, "db")
    code, out, err = _survey(hub, key, tmp_path, "--repo", "db")
    answer = json.loads(out)
    assert code == 0 and answer["ok"] is True, (out, err)
    code, out, err = run_vsdd(hub, "checkpoint", "ingest", "--run",
                              answer["run_id"], "--outcome", "failed",
                              "--wait", "180", "--json",
                              environ={"HOME": str(tmp_path / "home"),
                                       "VSDD_CALLER": key})
    assert json.loads(out)["status"] == "failed", (out, err)
    # the hub-level run dead at the hook, its records taken: the world of
    # ORCH-1600, beside db's own failed run
    from tests.unit.hub_project import SESSION
    from vsdd.state import hub as SH
    from vsdd.state import locks
    from vsdd.state.cycles import STANDING
    from vsdd.gates import gate_ingest

    _analyse(hub, _MAP + "The third: `repos/db/app.py` and `repos/db/readme.md`.\n")
    site = SH.site(hub, "")
    run_id = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="ingest", subject="",
        session=SESSION, cycle=STANDING, repository="", stories=[],
    )["run"]["id"]
    measured = gate_ingest.measure(hub, "", run_id, wait=180)
    assert measured["ok"] is True and measured["passed"] is True, measured
    _plant_review(hub, run_id, _heads(hub)["api"])
    _die_at_the_hook(tmp_path, hub, run_id)
    assert _closure(hub, "")["state"] == "closed"
    # the dead run's own checkpoint, typed by hand: no predicate asked —
    # db is closed as the base closes it, the healed sentence in `notes`,
    # no error, ok true
    code, out, err = _checkpoint(hub, key, tmp_path, run_id)
    answer = json.loads(out)
    assert code == 0 and answer["ok"] is True, (out, err)
    assert answer["status"] == "needs_human", answer
    assert answer["error"] == "", answer
    assert _closure(hub, "db")["state"] == "closed"
    assert ("the members api, web, db are baselined by the records this run"
            " took" in str(answer.get("notes") or "")), answer


_DYING_CHILD = """
import os
import sys

sys.path.insert(0, sys.argv[4])
import vsdd.state as state_pkg
from vsdd.state import verdicts as _verdicts

_real = _verdicts.verdict

def _fake(project, subject, workflow="story", **_waivers):
    if workflow in ("plan", "spec", "ingest", "feature"):
        return {"outcome": "converged", "reason": "clean", "head": "h0",
                "blocking": [], "advisory": [], "deferred": [],
                "dismissed": [], "coverage_missing": [],
                "subject": subject}
    return _real(project, subject, workflow=workflow)

_verdicts.verdict = _fake
state_pkg.__dict__["verdict"] = _fake
from vsdd.state.surveys import ingest as ingest_module

def _die(ctx):
    os._exit(9)

ingest_module.checkpoint_closure = _die
from vsdd.cli import dispatch

code = dispatch.main(
    ["-C", sys.argv[1], "checkpoint", "ingest", "--run", sys.argv[2],
     "--wait", "180", "--json"],
    stdout=sys.stdout, stderr=sys.stderr, stdin_tty=True,
    environ={"HOME": sys.argv[3], "VSDD_CALLER": sys.argv[5]},
)
sys.exit(code)
"""


def _die_at_the_hook(tmp_path, hub, run_id: str) -> None:
    """A child whose checkpoint dies between the built-in closure write and
    the hook (exit 9), the round 278 play: the hub's own unit closed, the
    members' closures open."""
    child = tmp_path / "dying_checkpoint.py"
    child.write_text(textwrap.dedent(_DYING_CHILD), encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, "-B", str(child), str(hub), run_id,
         str(tmp_path / "home"), str(NEXT / "plugins" / "vsdd-factory" / "py"),
         caller(hub)],
        capture_output=True, text=True, timeout=120,
        env={**dict(os.environ), "PYTHONDONTWRITEBYTECODE": "1",
             "HOME": str(tmp_path / "home")},
    )
    assert proc.returncode == 9, (proc.returncode, proc.stdout, proc.stderr)


def test_the_rerun_after_a_drop_closes_the_member(tmp_path, plan_review_ok_local):
    """(the r3 ruling (T1), world (1)): a hub closed once, the
    specification dropped, a member added whose own run ended
    ``--outcome failed`` — the hub-level survey typed again is accepted,
    and its checkpoint closes the member as the base closes it: exit 0,
    ok true, ``needs_human``, no error, the healed sentence in `notes`
    (the hub's unit read closed before and the close asks no predicate);
    after the approval the route answers `multi` at `synthesize` and
    `survey feature` passes the baseline precondition."""
    hub, key, _run = _closed_hub(tmp_path, "rerun-drop", approve=False)
    code, out, err = _decide(hub, tmp_path, "spec", "drop")
    assert code == 0, (out, err)
    _add_member(tmp_path, hub, "db")
    code, out, err = _survey(hub, key, tmp_path, "--repo", "db")
    answer = json.loads(out)
    assert code == 0 and answer["ok"] is True, (out, err)
    code, out, err = run_vsdd(hub, "checkpoint", "ingest", "--run",
                              answer["run_id"], "--outcome", "failed",
                              "--wait", "180", "--json",
                              environ={"HOME": str(tmp_path / "home"),
                                       "VSDD_CALLER": key})
    assert json.loads(out)["status"] == "failed", (out, err)
    # the hub-level survey typed again after the drop: accepted
    code, out, err = _survey(hub, key, tmp_path)
    answer = json.loads(out)
    assert code == 0 and answer["ok"] is True and answer["run_id"], (out, err)
    _analyse(hub, _MAP
             + "The third: `repos/db/app.py` and `repos/db/readme.md`.\n")
    _plant_review(hub, answer["run_id"], _heads(hub)["api"])
    code, out, err = _checkpoint(hub, key, tmp_path, answer["run_id"])
    answer = json.loads(out)
    # the ordinary close: db is closed as the base closes it, ungated
    assert code == 0 and answer["ok"] is True, (out, err)
    assert answer["status"] == "needs_human", answer
    assert answer["error"] == "", answer
    assert _closure(hub, "db")["state"] == "closed"
    assert ("the members db are baselined by the records this run took"
            in str(answer.get("notes") or "")), answer
    code, out, err = _decide(hub, tmp_path, "spec", "approve")
    assert code == 0, (out, err)
    assert _status_next(hub, tmp_path) == {
        "kind": "workflow", "command": "multi", "args": {"stage": "synthesize"}}
    from tests.unit.test_co_final_product_284_round import _survey_feature

    _code, data = _survey_feature(hub, tmp_path)
    assert _code == 0, data
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["baseline_exists"]["met"] is True, data


def test_the_rerun_after_a_drop_closes_behind_a_killed_run(tmp_path,
                                                           plan_review_ok_local):
    """(the r3 ruling (T1), world (1)'s twin): the member's own run
    opened, its gate measured, the lock freed by hand — a killed run stands
    behind its record. The re-run after the drop closes the member all the
    same, the ordinary close asking no predicate."""
    hub, key, _run = _closed_hub(tmp_path, "rerun-killed", approve=False)
    code, out, err = _decide(hub, tmp_path, "spec", "drop")
    assert code == 0, (out, err)
    _add_member(tmp_path, hub, "db")
    code, out, err = _survey(hub, key, tmp_path, "--repo", "db")
    answer = json.loads(out)
    assert code == 0 and answer["ok"] is True, (out, err)
    _analyse(hub, "The third: `repos/db/app.py` and `repos/db/readme.md`.\n")
    from vsdd.gates import gate_ingest

    measured = gate_ingest.measure(hub, "", answer["run_id"], wait=180,
                                   repo="db")
    assert measured["ok"] is True and measured["passed"] is True, measured
    code, out, err = run_vsdd(hub, "lock", "release", "--json",
                              environ={"HOME": str(tmp_path / "home"),
                                       "VSDD_CALLER": key})
    assert code in (0, 1), (out, err)
    assert _closure(hub, "db")["state"] != "closed"
    code, out, err = _survey(hub, key, tmp_path)
    assert code == 0, (out, err)
    run_id = json.loads(out)["run_id"]
    _analyse(hub, _MAP
             + "The third: `repos/db/app.py` and `repos/db/readme.md`.\n")
    _plant_review(hub, run_id, _heads(hub)["api"])
    code, out, err = _checkpoint(hub, key, tmp_path, run_id)
    answer = json.loads(out)
    assert code == 0 and answer["ok"] is True, (out, err)
    assert answer["status"] == "needs_human", answer
    assert answer["error"] == "", answer
    assert _closure(hub, "db")["state"] == "closed"


def test_the_refused_survey_leaves_the_member_closure(tmp_path,
                                                      plan_review_ok_local):
    """(the r3 ruling (T2)): a survey that opens no run writes nothing.
    Where the member's checkout has moved away the survey
    `ingest --repo <member>` stops after the marker — `member web is not
    cloned ...` — and the member's standing closure, closed with its stamp
    by a hand, stays byte for byte the file it was, still closed: the
    take's reopen is made once the run is open, never in the usage row."""
    import shutil

    from tests.unit.test_co_final_product_284_round import _hub_world
    from vsdd.config import load
    from vsdd.state.cycles import STANDING, closure_path
    from vsdd.state.surveys.ingest import members_without_baseline

    hub = _hub_world(tmp_path, baselined=("api",), closed_without_record=("web",))
    stamped = _closure(hub, "web")
    assert stamped["state"] == "closed" and stamped["closed"], stamped
    path = closure_path(hub, STANDING, "ingest", "web")
    before = path.read_bytes()
    shutil.move(str(hub / "repos" / "web é"), str(tmp_path / "web-away"))
    code, out, err = _survey(hub, caller(hub), tmp_path, "--repo", "web")
    answer = json.loads(out)
    assert code == 1 and answer["ok"] is False, (out, err)
    assert answer["run_id"] == "", answer
    assert "member web is not cloned" in answer["error"], answer
    assert path.read_bytes() == before
    # the one reader reads web as owing: the closure closed, its record
    # missing, nothing written by the refused survey
    config = load(hub / ".factory" / "factory.toml")
    assert members_without_baseline(hub, config) == ["web"]


def test_the_reopen_keeps_an_unreadable_stores_road(tmp_path):
    """(the r3 ruling (T2), the ``StoreError`` branch): a member closure
    file that does not parse is no crash and no flip — the reopen keeps
    today's road and the file lies as it lay."""
    from types import SimpleNamespace

    from tests.unit.test_co_final_product_284_round import _hub_world
    from vsdd.state.cycles import STANDING, closure_path
    from vsdd.state.surveys.row_hub import _reopen_taken_closure

    hub = _hub_world(tmp_path, baselined=("api",), closed_without_record=("web",))
    path = closure_path(hub, STANDING, "ingest", "web")
    broken = b"{ not a closure record"
    path.write_bytes(broken)
    _reopen_taken_closure(SimpleNamespace(root=hub), "web")
    assert path.read_bytes() == broken


def test_other_frames_leave_the_member_closure_unwritten(tmp_path):
    """(the r3 confirmation's C1-2): ``hub_reopen_taken``'s frame condition
    keeps the take's reopen at the ``ingest`` frame alone. In the cell
    ``ingest closed without its record`` the frames ``multi`` and
    ``maintain`` typed with ``--repo web`` answer with a run of their own,
    and web's standing ``ingest`` closure stays byte for byte, each time —
    no frame without the take rewrites the member's standing closure."""
    from tests.unit.test_co_final_product_284_round import _hub_world
    from vsdd.state.cycles import STANDING, closure_path

    hub = _hub_world(tmp_path, baselined=("api",), closed_without_record=("web",))
    path = closure_path(hub, STANDING, "ingest", "web")
    key = caller(hub)
    home = tmp_path / "home"
    home.mkdir(exist_ok=True)
    for frame in ("multi", "maintain"):
        before = path.read_bytes()
        code, out, err = run_vsdd(hub, "survey", frame, "--repo", "web",
                                  "--wait", "180", "--json",
                                  environ={"HOME": str(home),
                                           "VSDD_CALLER": key})
        answer = json.loads(out)
        assert code == 0 and answer["ok"] is True, (out, err)
        assert answer["run_id"], answer
        assert path.read_bytes() == before, frame
