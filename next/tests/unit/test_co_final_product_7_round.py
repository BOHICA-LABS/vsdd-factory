"""The round co-final-product-7: the tests of its entries, through the real
commands and the real store (ORCH-303; widen-origin-report-r4-C1-1's listing
caps are held in test_status_report.py, ORCH-464's clauses in
test_packet_sections_units.py, the fix-hosted-9 guard in its own file, the
smoke tier's extents leg in test_e2e_smoke_probes.py, the covers scope of
fix-review-data-r2-C1-3 here)."""

from __future__ import annotations

import json


from vsdd.state.route import next_step
from vsdd.state.status_checks import brief as core_brief
from vsdd.state.status_report import status


def _maintenance_project(tmp_path, state: str):
    """ORCH-303's state through the real commands: a maintenance cycle a
    maintain run opened (its request written by code from the sweep
    findings), a story admitted by the real ``story new-fix --maintain`` —
    at position red with a blocked step record, or delivered by its story
    closure — or, for ``none``, no admitted story at all. The run is ended
    and its lock released, so the route is read from the cycle alone."""
    from tests.unit import delivery_governed_fixtures as gf
    from tests.unit import wf_maintain_project as wfmp
    from tests.unit.story_ready import run_vsdd, write_caller
    from vsdd.state.cycles import closure_update, closures_list
    from vsdd.state.locks import lock_release
    from vsdd.state.runs import run_end
    from vsdd.state import steps as steps_mod

    ns = wfmp.make(tmp_path, product_cycle=False)
    wfmp.maintenance_cycle(ns)
    story = ""
    if state != "none":
        run = gf.make_run(ns, workflow="maintain", cycle="maint-1")
        gf.store_sweep_step(ns, run, "sweep-a", "audit",
                            [gf.finding("audit:1", owner="devops")], ["audit:1"])
        code, out, err = run_vsdd(
            ns, "story", "new-fix", "--maintain", "--run", run, "--json",
            environ={"HOME": str(tmp_path.parent), "VSDD_CALLER": write_caller(ns)},
        )
        assert code == 0, err
        stories = [r.get("subject", "") for r in closures_list(ns, "maint-1")
                   if r.get("workflow") == "story"]
        assert stories, "the new-fix admitted no story"
        story = stories[0]
        if state == "delivered":
            closure_update(ns, "maint-1", "story", story,
                           lambda record: record.update(
                               {"delivery": {"merged_sha": "a" * 40}}))
        else:
            # the story's step record, blocked with a question, stored by
            # the real store (the suite's shipped verdict is the fixture's)
            steps_mod.store_step(ns, {
                "step": {"run": run, "workflow": "story", "subject": story,
                         "name": "implement", "attempt": 1, "method": "pair",
                         "loop": 1},
                "status": "blocked", "summary": "s", "head": "0" * 40,
                "data": {},
                "blocked": {"kind": "conflict",
                            "reason": "the delivery conflicts with the base",
                            "question": "the delivery conflicts with the base: "
                                        "which side yields?"},
            }, "vsdd-factory:clerk", "0" * 40)
        run_end(ns, run)
    lock_release(ns, force=True)
    return ns, story


def test_the_route_of_a_maintenance_cycle_in_its_three_states(tmp_path):
    """ORCH-303: a story admitted and neither delivered nor descoped gives
    ``maintain``; every admitted story delivered gives ``verify``; no
    admitted story, no row of the two — and never row 11's ``feature``, the
    answer the base gave in every state."""
    # a story admitted, its step blocked: the next run takes the story up
    ns, _story = _maintenance_project(tmp_path / "a", state="stopped")
    move = next_step(ns)
    assert move == {"kind": "workflow", "command": "maintain", "args": {}}, move
    # every admitted story delivered: the table's fixture, verify
    ns, _story = _maintenance_project(tmp_path / "b", state="delivered")
    move = next_step(ns)
    assert move == {"kind": "workflow", "command": "verify", "args": {}}, move
    # none admitted: the rows after answer — the loud guard, never feature
    ns, _story = _maintenance_project(tmp_path / "c", state="none")
    move = next_step(ns)
    assert move["kind"] == "human", move
    assert "route row" in move["args"]["reason"], move


def test_the_status_lists_the_admitted_stories_of_a_plan_less_cycle(tmp_path):
    """ORCH-303: the report of a cycle with no plan lists its admitted
    stories, each with its position and, where its last step is blocked,
    the step's reason."""
    from tests.unit import delivery_governed_fixtures as gf  # noqa: F401
    ns, _story = _maintenance_project(tmp_path, state="stopped")
    obj = status(ns)
    assert obj["stories"] == [{
        "id": "S-0.01",
        "position": "red",
        "reason": "the delivery conflicts with the base: which side yields?",
    },], obj["stories"]


def test_a_maintenance_cycle_says_nothing_of_a_specification(tmp_path):
    """ORCH-303: a maintenance cycle owes no specification, and the
    briefing's position says nothing of one."""
    from tests.hooks import rule_projects  # noqa: F401 - the store's floors
    ns, _story = _maintenance_project(tmp_path, state="stopped")
    obj = status(ns)
    lines = dict(core_brief(obj, "sess"))
    assert "Specification is open." not in lines.get("position", ""), lines
    assert "The plan is open." not in lines.get("position", ""), lines


def test_a_finding_packet_carries_the_title_and_the_review_show_line(
        tmp_path, monkeypatch):
    """ORCH-560: a finding packet's evidence line carries the finding's
    title after its key and place, a walled finding's keeps key and severity
    only, and one line after the evidence names ``vsdd review show``, the
    command that reads a finding whole."""
    from tests.unit import test_packets
    from vsdd.state import verdicts
    from vsdd.state.packets import render

    root, _run = test_packets._ready(tmp_path)
    monkeypatch.setattr(verdicts, "public_verdict", lambda project, subject: {
        "blocking": [{"key": "F-1", "severity": "high",
                      "title": "the lockout counter races the flush",
                      "location": {"path": "src/a.py", "line_start": 3}}],
        "coverage_missing": [], "advisory": [], "dismissed": [], "deferred": [],
    })
    _summary, packet = render("finding", test_packets.STORY,
                              test_packets._row(), root=root)
    assert "- F-1 [high] at src/a.py:3: the lockout counter races the flush" \
        in packet, packet
    assert (f"Read each finding whole with: vsdd review show "
            f"{test_packets.STORY}") in packet, packet

    monkeypatch.setattr(verdicts, "public_verdict", lambda project, subject: {
        "blocking": [{"key": "F-9", "severity": "high", "walled": True}],
        "coverage_missing": [], "advisory": [], "dismissed": [], "deferred": [],
    })
    _summary, packet = render("finding", test_packets.STORY,
                              test_packets._row(), root=root)
    assert "- F-9 [high] (walled)" in packet, packet
    assert "- F-9 [high] (walled): " not in packet, packet
    assert (f"Read each finding whole with: vsdd review show "
            f"{test_packets.STORY}") in packet, packet


def test_intake_covers_in_the_done_list_stay_within_the_scope(tmp_path):
    """fix-review-data-r2-C1-3: the done list the real ``vsdd survey spec``
    answers keeps a covers claim within the claiming agent's scope — the
    product-owner's intake claiming the architect's architecture, the
    resumed survey's done list leaves it out, as ``_intake_covers`` does
    since co-spec-late-C1-8."""
    from tests.unit import survey_plan_project as spp
    from tests.unit.test_fix_review_data import _store_record

    root = spp.make(tmp_path / "covers-scope")
    key = spp.caller_key(root)
    head = spp._head(root)
    code, out, err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                              tmp=tmp_path)
    assert code == 0, f"the survey refused: {code} {err} {out[:400]}"
    run_id = json.loads(out)["run_id"]
    record = {
        "step": {"run": run_id, "workflow": "spec", "name": "intake",
                 "subject": "", "attempt": 1, "method": "intake", "loop": 1,
                 "pass": 1},
        "status": "done", "summary": "took in the sources", "head": head,
        "data": {"covers": ["domain", "contracts", "architecture"]},
        "gates": [],
    }
    code, out, err = _store_record(
        root, record, "vsdd-factory:product-owner", "agent-po-cofp7")
    assert code == 0, f"the store refused: {out[:400]} {err[:200]}"
    from vsdd.state.locks import lock_release
    from vsdd.state.runs import run_end

    run_end(root, run_id)
    lock_release(root, force=True)
    code, out, err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                              tmp=tmp_path)
    assert code == 0, f"the resumed survey refused: {code} {err} {out[:400]}"
    done = json.loads(out)["done"]
    assert "domain" in done and "contracts" in done, done
    assert "architecture" not in done, done
    # the covers of the stored record, as the done list's own reader
    # (:func:`done.final_stages`) serves them, stay within the scope too —
    # the two readers of a covers claim agree
    from vsdd.state.steps import final_records
    from vsdd.state.surveys.done import final_stages

    names = final_stages(root, run_id, final_records(root, run_id))
    assert "domain" in names and "contracts" in names, names
    assert "architecture" not in names, names


def test_a_typed_settlement_commits_its_record(tmp_path):
    """ORCH-184: a typed settlement commits its own record through the flush
    every other writer uses — the state directory is clean after the typed
    decide and after the terminal one, status's uncommitted check is
    silent, and where the only change is a decision record the check's
    remedy is the repair alone, no halfway command."""
    from tests.hooks import rule_projects
    from tests.hooks.test_rules_order_decisions import call
    from tests.unit import story_progress
    from tests.unit.story_ready import run_vsdd
    from vsdd.state.status_checks import _check_uncommitted

    p = rule_projects.story_project(tmp_path)
    story_progress.decision_open(p.root, "plan")
    code, err, rendered = call(str(p.root), "plan.S-9.01 approve -- ship it")
    assert code == 0, err
    from vsdd.state.gitrun import git

    dirty = git(p.root / ".factory", "status", "--porcelain", check=True,
                timeout=10)
    assert not dirty.strip(), dirty
    assert _check_uncommitted(p.root, {}, None) == []

    # a change that is only decision records: the remedy loses its second
    # half — no command stopped midway
    record = p.root / ".factory" / "cycles" / "c-1" / "decisions" / "plan.S-9.01.json"
    record.write_text(record.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    found = _check_uncommitted(p.root, {}, None)
    assert found, "the uncommitted check is silent over a decision record"
    assert found[0]["fix"] == "run /vsdd-factory:status --fix", found[0]
    # a change outside the decision records keeps the halfway command
    notes = p.root / ".factory" / "notes.json"
    previous = notes.read_text(encoding="utf-8")
    notes.write_text(previous + "\n", encoding="utf-8")
    found = _check_uncommitted(p.root, {}, None)
    assert found, "the uncommitted check is silent"
    assert "finish the command that stopped midway" in found[0]["fix"], found[0]
    notes.write_text(previous, encoding="utf-8")

    # the terminal settle commits its record too
    story_progress.decision_open(p.root, "plan", story="S-9.02")
    code, out, err = run_vsdd(p.root, "decide", "plan.S-9.02", "approve",
                              environ={"HOME": str(tmp_path)})
    assert code == 0, f"the terminal settle refused: {out[:200]} {err[:200]}"
    dirty = git(p.root / ".factory", "status", "--porcelain", check=True,
                timeout=10)
    decision_dirty = [one for one in dirty.splitlines()
                      if "/decisions/" in one]
    assert not decision_dirty, dirty
    assert _check_uncommitted(p.root, {}, None) == []


def test_a_product_cycle_whose_only_wave_is_closed_lists_no_stories(tmp_path):
    """co-final-product-7-C1-1: the plan-less branch is for a cycle with no
    plan, or one whose plan has no waves. A product cycle whose only wave
    is closed has an open wave no more and lists [] as on the base, its
    overflow 0 — not every story closure of the cycle (measured on the
    base be9b305e3 with 35 closures in the wave: 35 listed)."""
    from tests.unit import state_fixtures as sf
    from vsdd.state.cycles import closure_update

    root = sf.make_project(tmp_path)
    waves = {"W-01": [f"S-{n:02d}" for n in range(1, 36)]}
    closure_update(root, "product-1", "plan", "",
                   lambda record: record.update({"waves": waves}))
    for n in range(1, 36):
        closure_update(root, "product-1", "story", f"S-{n:02d}",
                       lambda record: None)
    closure_update(root, "product-1", "wave", "W-01",
                   lambda record: record.update({"state": "closed"}))
    obj = status(root)
    assert obj["stories"] == [], obj["stories"]
    assert obj["stories_more"] == 0, obj["stories_more"]


def test_the_plan_less_listing_keeps_thirty_and_counts_the_rest(tmp_path):
    """co-final-product-7-C1-1: the plan-less listing is capped at the
    schema's 30 like the open wave's, its overflow in ``stories_more``
    (measured on the base be9b305e3 with 31 story closures: 31 listed and
    no count)."""
    from tests.unit import wf_maintain_project as wfmp
    from vsdd.state.cycles import closure_update
    from vsdd.state.locks import lock_release

    ns = wfmp.make(tmp_path, product_cycle=False)
    wfmp.maintenance_cycle(ns)
    for n in range(1, 32):
        closure_update(ns, "maint-1", "story", f"S-{n:02d}",
                       lambda record: None)
    lock_release(ns, force=True)
    obj = status(ns)
    assert len(obj["stories"]) == 30, len(obj["stories"])
    assert obj["stories_more"] == 1, obj["stories_more"]


def test_a_maintenance_cycle_with_its_release_approved_answers_release(
        tmp_path):
    """co-final-product-7-C1-2: the route's fourth state — every admitted
    story delivered and the release decision approved, the row's own guard
    answered behind it — the table's next row answers ``release`` (measured
    on the base), never ``verify`` again: the guard ``if met:`` is what
    keeps the delivered cycle from verifying twice."""
    ns, _story = _maintenance_project(tmp_path / "d", state="delivered")
    from tests.unit.state_fixtures import open_release
    from vsdd.state.decisions import settle_decision

    open_release(ns, "maint-1")
    settle_decision(ns, "release@maint-1", "approve", [], "", session_id="s")
    move = next_step(ns)
    assert move == {"kind": "workflow", "command": "release", "args": {}}, move
    assert move["command"] != "verify", move


def test_a_maintenance_cycles_delivered_fix_answers_verify_over_the_stale_row(
        tmp_path):
    """co-final-product-7-C2-1: the maintenance branch's verify return is
    the table's order, not a twin of row 17 — it answers before the stale
    row, where routes.toml puts the two maintenance rows ahead of P3OPS-10's.
    Measured (this test, on the base b2e87baa, 2026-12-06): after the fix is
    delivered, the latest approved ``spec`` decision reads stale once the
    fix's landed commit has changed a covered file (the spec digest is read
    fresh on every decision_status), and the cycle still answers ``verify``,
    never the stale row's human line."""
    from tests.unit import state_fixtures
    from tests.unit.survey_plan_project import approve_spec
    from vsdd.state.decisions import decision_status

    ns, _story = _maintenance_project(tmp_path / "e", state="delivered")
    approve_spec(ns, "maint-1")
    assert decision_status(ns, "spec@maint-1") == "approved"
    # the fix's commit lands: a covered file of the spec set changes on disk
    state_fixtures.spec_file(ns, ".factory/specs/product/domain/assumptions.md",
                             "---\nid: DOM-1\ntitle: Assumptions and risks\n"
                             "---\n\nChanged by the delivered fix's commit.\n")
    assert decision_status(ns, "spec@maint-1") == "stale"
    move = next_step(ns)
    assert move == {"kind": "workflow", "command": "verify", "args": {}}, move
    assert "reads stale" not in move.get("args", {}).get("reason", ""), move


def test_a_hotfix_cycle_says_nothing_of_a_specification(tmp_path):
    """co-final-product-7-C1-2: a hotfix cycle owes no specification, and
    the briefing's position says nothing of one — the kind test in
    status_checks._position covers it beside the maintenance cycle."""
    from tests.unit import wf_maintain_project as wfmp
    from vsdd.state.cycles import cycle_open
    from vsdd.state.locks import lock_release
    from vsdd.state.requests import request_new

    ns = wfmp.make(tmp_path, product_cycle=False)
    queued = request_new(ns, title="the hotfix request",
                         body="A change request\n")
    cycle_open(ns, kind="hotfix", title="the hotfix",
               request=queued.get("id", "CR-001"), id="hotfix-1")
    lock_release(ns, force=True)
    obj = status(ns)
    lines = dict(core_brief(obj, "sess"))
    assert "Specification is open." not in lines.get("position", ""), lines
    assert "The plan is open." not in lines.get("position", ""), lines
