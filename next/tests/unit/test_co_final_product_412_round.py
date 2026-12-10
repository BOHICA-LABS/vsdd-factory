"""The round's own tests (co-final-product-412, a last round of the
close-out, cut from 59f1523c): the scenario loop's owed pass survives the
grant being spent (co-final-product-374-r3-C1-1), the feature frame's
settlements of the scenarios owe the scenario review (ORCH-2177), and the
rounds counter reads the judged cycle's own records (ORCH-2018). Every
world runs the real survey and the real checkpoint through the shipped
launcher in a scratch project, as the landed builders of
``test_fix_spec_closes_on_failed_scenarios.py``,
``test_fix_feature_close_packet.py`` and ``test_wf_feature_close.py`` give
them. The base figures were measured on 2026-12-09 and are noted in each
docstring."""

from __future__ import annotations

import json
import re
import time
from types import SimpleNamespace

from tests.unit import survey_plan_project as spp
from tests.unit import test_fix_feature_close_packet as fpk
from tests.unit import test_fix_spec_closes_on_failed_scenarios as fsc
from tests.unit import test_wf_feature_close as wfc

CYCLE = fsc.CYCLE
HOLD_LINE = ("the scenario review has no pass on record since the "
             "person's revise")


def _ids(data) -> list:
    return [str((row or {}).get("id", "")) for row in (data.get("decisions") or [])
            if isinstance(row, dict)]


def _find(data, key):
    if isinstance(data, dict):
        if key in data:
            return data[key]
        for value in data.values():
            got = _find(value, key)
            if got is not None:
                return got
    elif isinstance(data, list):
        for value in data:
            got = _find(value, key)
            if got is not None:
                return got
    return None


def _store(root, run_id, *, review: bool, scenarios: bool,
           workflow: str = "spec", name: str = "", cycle: str = "") -> None:
    """The frame's own loop's pass and/or the scenario loop's pass of one
    run, stored as the review steps store them (the landed arrangement of
    ``test_fix_spec_closes_on_failed_scenarios._stored``, one run's own
    slice of it). ``name`` names the frame's own reviewer's record where
    the caller wants a specific one of the loop's reviewers. ``cycle``
    names the judged cycle the coverage items are read at (a hotfix cycle
    open beside it leaves the read without it unanswered)."""
    from vsdd.gates import gate_spec
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store

    head = head_sha(root)

    def cover(subject):
        try:
            live = gate_spec.items(root, workflow, subject, cycle=cycle) or []
        except Exception:
            live = []
        return [{"item": one, "state": "checked", "note": "shown"}
                for one in live if isinstance(one, str)]

    if review:
        own = name or ("review-adversary" if workflow == "spec"
                       else "review-architecture")
        steps_store.store_step(
            root, fsc._review(run_id, head, workflow=workflow, pass_=1,
                              findings=[], coverage=cover(""), name=own),
            "vsdd-factory:adversary", head)
    if scenarios:
        steps_store.store_step(
            root, fsc._review(run_id, head, workflow=workflow, pass_=1,
                              findings=[], coverage=cover("scenarios"),
                              method="review-scenarios", subject="scenarios",
                              name="review-scenarios"),
            "vsdd-factory:scenario-reviewer", head)


def _later_run_stamp(root, workflow: str = "feature") -> str:
    """A whole-second stamp one second after the newest run of the workflow
    began (ORCH-993's later second): the stamp a caller hands ``run_open``'s
    ``now=`` so the run it opens begins in a later second without a sleep."""
    from datetime import datetime, timedelta
    from vsdd.state.runs import runs_list

    latest = max((str(record.get("start", "")) for record in
                  runs_list(root, workflow=workflow)), default="")
    if not latest:
        return ""
    return (datetime.fromisoformat(latest.replace("Z", "+00:00"))
            + timedelta(seconds=1)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _hotfix_with_pass_copies(root, passes=(2,)):
    """An open hotfix cycle whose new run holds copies of the judged
    cycle's first-pass review records at the later pass numbers, begun in a
    later whole second (ORCH-993, the stamp given to ``run_open``) — the
    arrangement the third report of co-final-product-326 measured the
    pooled counter in."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store
    from vsdd.state.cycles import cycle_open
    from vsdd.state.requests import request_new
    from vsdd.state.runs import run_open

    request = request_new(root, title="the hotfix", body="a leak ships")
    opened = cycle_open(root, kind="hotfix", title="the hotfix",
                        request=str(request["id"]))
    hotfix = str(opened.get("id", ""))
    run_h = run_open(root, workflow="feature", cycle=hotfix,
                     session="s-412-hotfix", subject="", request="",
                     now=_later_run_stamp(root) or None)
    head = head_sha(root)
    stored = []
    for record in steps_store.steps_list(root, workflow="feature", subject=""):
        step = dict(record.get("step") or {})
        name = str(step.get("name", ""))
        if not name.startswith("review-") or step.get("pass") != 1:
            continue
        for pass_no in passes:
            new = {"step": dict(step),
                   "data": json.loads(json.dumps(record.get("data") or {})),
                   "status": "done", "head": head, "summary": "", "gates": []}
            new["step"]["run"] = str(run_h.get("id", ""))
            new["step"]["pass"] = pass_no
            new["step"]["name"] = name.replace("-p1", f"-p{pass_no}")
            agent = str(record.get("agent_type") or "vsdd-factory:adversary")
            steps_store.store_step(root, new, agent, head)
            stored.append(new["step"]["name"])
    return hotfix, stored


def test_the_owed_scenario_loop_keeps_its_pass_after_the_grant_is_spent(
        tmp_path):
    """co-final-product-374-r3-C1-1, road 1 at the survey: the spec frame's
    scenario loop at its cap (three passes, a hidden finding open), the
    person settles ``spec revise stage=scenarios``; the next run plays the
    frame's own pass alone and is held with the hold line; the run after
    that reads ``config.frame.scenario_rounds_used`` at the cap less one
    although the person's grant is spent, so the written workflow plays the
    one pass the hold line names. Base (59f1523c, 2026-12-09): the count
    reads the raw 3 there and no run ever plays it — three hold lines in a
    row, then ``blocked.spec`` by the stuck rule."""
    from vsdd.state.decisions import settle_decision

    home = tmp_path
    root = fsc._spec_root(tmp_path)
    answer = fsc._survey(root, home)
    run_a = answer["run_id"]
    hid = fsc._hidden()
    fsc._stored(root, tmp_path, run_a, passes=[(1, [])],
                scenarios=[(1, [hid]), (2, [hid]), (3, [hid])])
    code, data, err = fsc._checkpoint(root, home, run_a)
    assert data.get("status") == "needs_human", data
    assert _ids(data) == ["spec"], data
    time.sleep(1.1)
    settle_decision(root, f"spec@{CYCLE}", "revise", [("stage", "scenarios")],
                    "redo the scenarios", "sess-settler-412")
    time.sleep(1.1)
    key_b = spp.caller_key(root, session="sess-b-412")
    code, out, err = fsc.real(root, home, "survey", "spec", "--json",
                              key=key_b)
    answer_b = fsc._answer(out)
    run_b = answer_b.get("run_id", "")
    assert run_b and run_b != run_a, answer_b
    _store(root, run_b, review=True, scenarios=False)
    code, data_b, err = fsc._checkpoint(root, home, run_b)
    assert data_b.get("status") == "partial", data_b
    assert HOLD_LINE in data_b.get("error", ""), data_b
    time.sleep(1.1)
    key_c = spp.caller_key(root, session="sess-c-412")
    code, out, err = fsc.real(root, home, "survey", "spec", "--json",
                              key=key_c)
    answer_c = fsc._answer(out)
    run_c = answer_c.get("run_id", "")
    assert "review" not in (answer_c.get("done") or []), answer_c
    # The cure: the owed loop keeps its one pass after the grant is spent.
    assert _find(answer_c, "scenario_rounds_used") == 2, answer_c
    # A run of the written workflow then plays the scenario pass, and the
    # played pass ends the owing: the hold line goes and blocked.spec never
    # opens.
    _store(root, run_c, review=False, scenarios=True)
    # The played pass ends the owing: the scenarios counter reads the raw
    # count again — four distinct (run, pass) pairs, at or past the cap 3 —
    # not the granted one (co-final-product-412-C1-2). With the owed half
    # pinned on the stamp alone (`or bool(stamp):`) the granted count stands
    # and this reads the granted 2.
    ctx = SimpleNamespace(root=root, subject="", cycle=CYCLE, run_id=run_c,
                          frame=SimpleNamespace(workflow="spec",
                                                decision="spec"))
    from vsdd.state.surveys import row_stages

    assert row_stages._scenario_rounds(ctx, "spec") == 4, (
        "the played pass ends the owing: the raw count, at or past the cap")
    code, data_c, err = fsc._checkpoint(root, home, run_c)
    assert HOLD_LINE not in str(data_c.get("error", "")), data_c
    assert "blocked.spec" not in _ids(data_c), data_c


def test_the_owed_loop_on_the_failed_road_keeps_its_pass(tmp_path):
    """co-final-product-374-r3-C1-1, road 2: the run behind the settle plays
    the ``scenarios`` step alone and ends failed (--outcome failed, as a
    failed check would end it) with the same hold line; the next survey
    still reads the granted count, the run behind it plays the scenario
    pass and blocked.spec never opens."""
    from vsdd.state.decisions import settle_decision

    home = tmp_path
    root = fsc._spec_root(tmp_path)
    answer = fsc._survey(root, home)
    run_a = answer["run_id"]
    hid = fsc._hidden()
    fsc._stored(root, tmp_path, run_a, passes=[(1, [])],
                scenarios=[(1, [hid]), (2, [hid]), (3, [hid])])
    code, data, err = fsc._checkpoint(root, home, run_a)
    assert data.get("status") == "needs_human", data
    time.sleep(1.1)
    settle_decision(root, f"spec@{CYCLE}", "revise", [("stage", "scenarios")],
                    "redo the scenarios", "sess-settler-412b")
    time.sleep(1.1)
    key_b = spp.caller_key(root, session="sess-b-412b")
    code, out, err = fsc.real(root, home, "survey", "spec", "--json",
                              key=key_b)
    answer_b = fsc._answer(out)
    run_b = answer_b.get("run_id", "")
    assert run_b and run_b != run_a, answer_b
    spp.step_record(root, run_b, "scenarios", workflow="spec", subject="")
    code, data_b, err = fsc._checkpoint(root, home, run_b, "--outcome",
                                        "failed")
    assert data_b.get("status") == "failed", data_b
    assert HOLD_LINE in data_b.get("error", ""), data_b
    time.sleep(1.1)
    key_c = spp.caller_key(root, session="sess-c-412b")
    code, out, err = fsc.real(root, home, "survey", "spec", "--json",
                              key=key_c)
    answer_c = fsc._answer(out)
    run_c = answer_c.get("run_id", "")
    assert _find(answer_c, "scenario_rounds_used") == 2, answer_c
    # The written workflow's script plays the frame's own pass (used 1 of
    # the cap 3), the scenario pass (the granted count 2 of 3) and the
    # stage the survey leaves to do.
    spp.step_record(root, run_c, "contracts", workflow="spec", subject="")
    _store(root, run_c, review=True, scenarios=True)
    code, data_c, err = fsc._checkpoint(root, home, run_c)
    assert HOLD_LINE not in str(data_c.get("error", "")), data_c
    assert _ids(data_c) == ["spec"], data_c


def test_feature_revise_of_the_scenarios_owes_the_scenario_review(tmp_path):
    """ORCH-2177: a feature cycle with both loops converged and the ``spec``
    decision open; the person settles ``spec revise stage=evolve-scenarios``;
    the next run stores the frame's own review pass alone and its
    checkpoint is held with the scenario hold line, the closure open and no
    ``spec`` decision — the feature frame's twin of the spec frame's hold.
    Base (59f1523c, 2026-12-09, four worlds alike): needs_human, ``spec``
    open again as ready to approve and the closure closed, over scenarios
    no review has read since the person's word."""
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import settle_decision

    root, code_a, data_a, cycle = fpk._feature_world(
        tmp_path, own_product=[], own_architecture=[], own_passes=1,
        scen_findings=[fpk._walled()], scen_passes=3)
    assert code_a == 0 and data_a.get("status") == "needs_human", data_a
    assert _ids(data_a) == ["spec"], data_a
    time.sleep(1.1)
    settle_decision(root, f"spec@{cycle}", "revise",
                    [("stage", "evolve-scenarios")], "redo the scenarios",
                    "sess-settler-412-feature")
    time.sleep(1.1)
    key_b = spp.caller_key(root, session="sess-b-412-feature")
    code, out, err = wfc._vsdd(root, key_b, "survey", "feature", "--wait",
                               "540", "--json", home=tmp_path)
    answer_b = fsc._answer(out)
    run_b = answer_b.get("run_id", "")
    assert run_b, answer_b
    _store(root, run_b, review=True, scenarios=False, workflow="feature",
           cycle=cycle)
    key_c = spp.caller_key(root, session="sess-c-412-feature")
    code, out, err = wfc._vsdd(root, key_c, "checkpoint", "feature",
                               "--run", run_b, "--json", home=tmp_path)
    data = fsc._answer(out)
    assert HOLD_LINE in data.get("error", ""), data
    assert "spec" not in _ids(data), data
    closure = closure_read(root, cycle, "feature", "") or {}
    assert closure.get("state") != "closed", closure


def test_feature_scenarios_redo_ties_the_workflow_stages():
    """The feature frame's stage set is the written feature workflow's
    ``todo`` stages at or before ``evolve-scenarios``; the table is a second
    home of that order and the tie fails when one of the two changes
    alone."""
    from vsdd.state.surveys.row_stages import FEATURE_SCENARIOS_REDO

    text = (fsc.NEXT / "plugins" / "vsdd-factory" / "workflows" /
            "feature.js").read_text(encoding="utf-8")
    stages: list[str] = []
    for name in re.findall(r"todo\('([^']+)'\)", text):
        if name not in stages:
            stages.append(name)
    assert "evolve-scenarios" in stages, stages
    owe = set(stages[:stages.index("evolve-scenarios") + 1])
    assert FEATURE_SCENARIOS_REDO == owe, sorted(FEATURE_SCENARIOS_REDO)


def test_the_counter_reads_the_judged_cycle_alone(tmp_path):
    """ORCH-2018: the judged feature cycle with one review pass stands
    beside an open hotfix cycle whose run holds a copied pass at the same
    workflow and subject. The counter with the judged cycle named reads the
    judged cycle's own 1 — the survey's ``rounds_used`` too — and the
    closure form stores it; the read with no cycle named is today's pooled
    2. Base (59f1523c, 2026-12-09): the judged cycle's read takes the
    hotfix's pass and answers 2."""
    from vsdd.state import verdicts

    def beside(root, cycle):
        _hotfix_with_pass_copies(root, passes=(2,))

    root, code_a, data_a, cycle = fpk._feature_world(
        tmp_path,
        own_product=[fpk._finding(fpk.PRODUCT_KEY, fpk.PRODUCT_TITLE)],
        own_architecture=[], own_passes=1, scen_findings=[], scen_passes=1,
        before_checkpoint=beside)
    assert code_a == 1, data_a
    assert verdicts.rounds_used(root, "", workflow="feature",
                                cycle=cycle) == 1
    assert verdicts.passes_used(root, "", workflow="feature",
                                cycle=cycle) == 1
    assert verdicts.rounds_used(root, "", workflow="feature") == 2
    form = verdicts.summary(root, "", workflow="feature", cycle=cycle)
    assert form is not None and form["rounds_used"] == 1, form
    time.sleep(1.1)
    key = spp.caller_key(root, session="sess-survey-412")
    code, out, err = wfc._vsdd(root, key, "survey", "feature", "--wait",
                               "540", "--json", home=tmp_path)
    answer = fsc._answer(out)
    assert answer.get("rounds_used") == 1, answer.get("rounds_used")


def test_the_scenario_counter_reads_the_judged_cycle_alone(tmp_path):
    """ORCH-2018 in the scenarios counter: the judged feature cycle holds one
    scenario pass; an open hotfix cycle's run holds a copied scenario pass
    at the same workflow and subject. The survey's
    ``config.frame.scenario_rounds_used`` reads the judged cycle's own 1.
    With the judged-cycle keyword dropped from the scenarios read the
    counter pools the hotfix's pass and answers 2."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store
    from vsdd.state.cycles import cycle_open
    from vsdd.state.requests import request_new
    from vsdd.state.runs import run_open

    root, code_a, data_a, cycle = fpk._feature_world(
        tmp_path,
        own_product=[fpk._finding(fpk.PRODUCT_KEY, fpk.PRODUCT_TITLE)],
        own_architecture=[], own_passes=1, scen_findings=[], scen_passes=1)
    assert code_a == 1, data_a
    request = request_new(root, title="the hotfix", body="a leak ships")
    opened = cycle_open(root, kind="hotfix", title="the hotfix",
                        request=str(request["id"]))
    run_h = run_open(root, workflow="feature", cycle=str(opened.get("id", "")),
                     session="s-412-hotfix-scen", subject="", request="",
                     now=_later_run_stamp(root) or None)
    head = head_sha(root)
    for record in steps_store.steps_list(root, workflow="feature",
                                         subject="scenarios"):
        step = dict(record.get("step") or {})
        if str(step.get("pass", 0)) != "1" and step.get("pass") != 1:
            continue
        new = {"step": step,
               "data": json.loads(json.dumps(record.get("data") or {})),
               "status": "done", "head": head, "summary": "", "gates": []}
        new["step"]["run"] = str(run_h.get("id", ""))
        new["step"]["pass"] = 2
        new["step"]["name"] = f"{str(step.get('name')).rstrip('0123456789')}2"
        steps_store.store_step(root, new,
                               str(record.get("agent_type")
                                   or "vsdd-factory:scenario-reviewer"), head)
    time.sleep(1.1)
    key = spp.caller_key(root, session="sess-scen-412")
    code, out, err = wfc._vsdd(root, key, "survey", "feature", "--wait",
                               "540", "--json", home=tmp_path)
    answer = fsc._answer(out)
    assert _find(answer, "scenario_rounds_used") == 1, answer


def test_the_own_loop_at_cap_reads_the_judged_cycle(tmp_path):
    """ORCH-2018 at the cap road, through the real survey: the judged feature
    cycle stands one clean pass of its own, the person settles ``spec revise
    stage=evolve-scenarios``, and the run behind the settle plays the
    scenario pass alone. The frame's own loop is UNDER its cap, so ``review``
    leaves the done set — the next run plays its pass. Beside them an open
    hotfix holds two copied passes at the same workflow and subject: the
    base's pooled read puts the pool at 3 of the cap 3, the cap exception of
    ``_review_record_stands`` opens on a loop that can still play a pass of
    its own, and ``review`` stays in the done set. The world reaches the
    real survey because the cap road is the survey's own answer: no direct
    call can pin it without rebuilding the frame's ``ctx`` whole."""
    from vsdd.state.decisions import settle_decision

    def beside(root, cycle):
        _hotfix_with_pass_copies(root, passes=(2, 3))

    root, code_a, data_a, cycle = fpk._feature_world(
        tmp_path, own_product=[], own_architecture=[], own_passes=1,
        scen_findings=[], scen_passes=1, before_checkpoint=beside)
    assert code_a == 0 and data_a.get("status") == "needs_human", data_a
    time.sleep(1.1)
    settle_decision(root, f"spec@{cycle}", "revise",
                    [("stage", "evolve-scenarios")], "redo the scenarios",
                    "sess-settler-412-cap")
    time.sleep(1.1)
    key_b = spp.caller_key(root, session="sess-b-412-cap")
    code, out, err = wfc._vsdd(root, key_b, "survey", "feature", "--wait",
                               "540", "--json", home=tmp_path)
    answer_b = fsc._answer(out)
    run_b = answer_b.get("run_id", "")
    assert run_b, answer_b
    _store(root, run_b, review=False, scenarios=True, workflow="feature",
           cycle=cycle)
    # The run's own stage record: the spender of the person's grant is the
    # run the survey after the settlement created, and the reader of the
    # spenders sees this run's record (the scenario record reads at the
    # scenario loop's subject).
    spp.step_record(root, run_b, "checks", workflow="feature", subject="")
    # The run ends at its checkpoint (both loops' verdicts read clean, the
    # person's revise outstanding); the next survey runs after it.
    code, data_b, err = wfc._vsdd(root, spp.caller_key(
        root, session="sess-bp-412-cap"), "checkpoint", "feature",
        "--run", run_b, "--json", home=tmp_path)
    data_bp = fsc._answer(out)
    assert code == 0, (data_bp, err[-300:])
    key_c = spp.caller_key(root, session="sess-c-412-cap")
    code, out, err = wfc._vsdd(root, key_c, "survey", "feature", "--wait",
                               "540", "--json", home=tmp_path)
    answer_c = fsc._answer(out)
    assert "review" not in (answer_c.get("done") or []), answer_c.get("done")


def test_the_closure_counts_the_judged_cycle_s_waivers(tmp_path):
    """ORCH-2018, the closure form's ``waived``: a waive approved on
    ``finding.S-9.01`` in an open hotfix cycle beside the judged one stays
    out of the judged cycle's stored form — the judged cycle's ``waived``
    counts its own and the closed cycles' decisions — and the read with no
    cycle named keeps it. Base (59f1523c): both reads count every cycle's
    waivers and the judged form carries the open hotfix's 1."""
    from tests.unit import test_verdicts as tv
    from vsdd.state import decisions as decisions_store
    from vsdd.state import verdicts
    from vsdd.state.cycles import cycle_open
    from vsdd.state.requests import request_new

    root, tree, _base, run1 = tv._ready(tmp_path)
    head = tv._work_commit(tree, "work\n")
    tv._clean_pass(root, run1, head)
    request = request_new(root, title="the hotfix", body="a leak ships")
    opened = cycle_open(root, kind="hotfix", title="the hotfix",
                        request=str(request["id"]))
    decisions_store.decision_open(root, cycle=str(opened["id"]),
                                  kind="finding", packet="# finding",
                                  subject=tv.SUBJECT)
    decisions_store.settle_decision(root, f"finding.{tv.SUBJECT}", "waive",
                                    [("key", "code:a")], "noisy",
                                    tv.story_ready.SESSION)
    assert len(verdicts.waivers(root, tv.SUBJECT)) == 1
    form = verdicts.summary(root, tv.SUBJECT, workflow="story", cycle="c-1")
    assert form is not None, form
    assert form["waived"] == 0, form


def test_the_stored_closure_figure_is_the_judged_cycle_s(tmp_path):
    """ORCH-2018, the stored figure: an open hotfix cycle beside the judged
    one holds a feature closure whose stored verdict says ``rounds_used 5``.
    The judged cycle's read — and the survey's ``rounds_used`` with it —
    takes the judged cycle's own stored figure (its clean pass, 1) and
    answers 1; base reads the closures of the open cycles together and
    refuses the read (``ambiguous_unit``), so the survey's answer carries
    no count at all."""
    from vsdd.state import verdicts
    from vsdd.state.cycles import closure_update, cycle_open
    from vsdd.state.requests import request_new

    root, code_a, data_a, cycle = fpk._feature_world(
        tmp_path, own_product=[], own_architecture=[], own_passes=1)
    assert code_a == 0 and data_a.get("status") == "needs_human", data_a
    assert verdicts.rounds_used(root, "", workflow="feature",
                                cycle=cycle) == 1
    request = request_new(root, title="the hotfix", body="a leak ships")
    opened = cycle_open(root, kind="hotfix", title="the hotfix",
                        request=str(request["id"]))
    closure_update(root, str(opened["id"]), "feature", "",
                   lambda rec: rec.update(
                       {"verdict": {"outcome": "converged", "passes": 5,
                                    "rounds_used": 5}}))
    assert verdicts.rounds_used(root, "", workflow="feature",
                                cycle=cycle) == 1
    # The unit's own spec decision stands open (`ready to approve`); a
    # settled revise reopens the unit's survey.
    time.sleep(1.1)
    from vsdd.state.decisions import settle_decision

    settle_decision(root, f"spec@{cycle}", "revise", [], "carry on",
                    "sess-settler-412-stored")
    time.sleep(1.1)
    key = spp.caller_key(root, session="sess-survey-412-stored")
    code, out, err = wfc._vsdd(root, key, "survey", "feature", "--wait",
                               "540", "--json", home=tmp_path)
    answer = fsc._answer(out)
    assert answer.get("rounds_used") == 1, answer.get("rounds_used")


def test_the_given_figure_is_the_judged_cycle_s(tmp_path):
    """ORCH-2018, the recorded figure: an open hotfix cycle's run record
    carries ``rounds_given`` 4 at the subject the verdicts read — the empty
    subject of a judged frame's project run. The judged cycle's read is its
    own, its clean pass's 1; base walks every run's record and answers the
    hotfix's 4."""
    from vsdd.state import runs
    from vsdd.state import verdicts
    from vsdd.state.cycles import cycle_open
    from vsdd.state.requests import request_new
    from vsdd.state.runs import run_open

    root, code_a, data_a, cycle = fpk._feature_world(
        tmp_path, own_product=[], own_architecture=[], own_passes=1)
    assert code_a == 0 and data_a.get("status") == "needs_human", data_a
    assert verdicts.rounds_used(root, "", workflow="feature",
                                cycle=cycle) == 1
    request = request_new(root, title="the hotfix", body="a leak ships")
    opened = cycle_open(root, kind="hotfix", title="the hotfix",
                        request=str(request["id"]))
    run_h = run_open(root, workflow="feature", cycle=str(opened["id"]),
                     session="s-412-hotfix-given", subject="", request="",
                     now=_later_run_stamp(root) or None)
    runs.run_set(root, str(run_h["id"]), rounds_given={"": 4})
    assert verdicts.rounds_used(root, "", workflow="feature",
                                cycle=cycle) == 1


def test_the_closing_cycle_s_verdict_stores_beside_an_open_hotfix(tmp_path):
    """co-final-product-412-C1-1, the closure form's base read: an open
    hotfix cycle that holds a feature closure of its own stands beside the
    standard cycle — the condition of the landed world (8) of
    ``test_fix_feature_close_packet.py``, built here without playing the
    hotfix's checkpoint: the test writes an empty feature closure into the
    hotfix cycle and opens a hotfix run; the person settles ``spec revise`` on the standard
    cycle and the next run plays the review pass. Its checkpoint stores the
    judged cycle's own verdict and answers exit 0. Base (59f1523c): the
    form's closure read walks every open cycle, finds both records and the
    checkpoint answers exit 1, 'the review verdict could not be stored in
    the closure: feature. has closure records in feature-1, hotfix-1',
    with the closure keeping its stale verdict."""
    from tests.unit import survey_build_project as sbp
    from vsdd.state.cycles import closure_read, closure_update, cycle_open, \
        cycle_read, cycle_write
    from vsdd.state.decisions import settle_decision
    from vsdd.state.requests import request_new
    from vsdd.state.runs import run_open

    root, code_a, data_a, standard = fpk._feature_world(
        tmp_path, own_product=[], own_architecture=[], own_passes=1)
    assert code_a == 0 and data_a.get("status") == "needs_human", data_a
    stored = (closure_read(root, standard, "feature", "") or {}).get("verdict")
    assert isinstance(stored, dict) and stored.get("rounds_used") == 1, stored

    request = request_new(root, title="The hotfix", body="A hotfix\n")
    opened = cycle_open(root, kind="hotfix", title="The hotfix",
                        request=str(request["id"]))
    cid = str(opened["id"])
    assert cid == "hotfix-1", cid  # the world the finding measured
    record = dict(cycle_read(root, cid))
    record["route"] = "hotfix"
    cycle_write(root, record)
    sbp.admit(root, cid, "S-9.01")
    closure_update(root, cid, "feature", "", lambda rec: rec.update({}))
    run_open(root, workflow="feature", cycle=cid,
             session="s-412-hotfix-close", subject="", request="")

    time.sleep(1.1)
    settle_decision(root, f"spec@{standard}", "revise", [], "carry on",
                    "sess-settler-412-close")
    time.sleep(1.1)
    key_b = spp.caller_key(root, session="sess-b-412-close")
    code, out, err = wfc._vsdd(root, key_b, "survey", "feature", "--wait",
                               "540", "--json", home=tmp_path)
    answer_b = fsc._answer(out)
    run_b = answer_b.get("run_id", "")
    assert run_b, answer_b
    _store(root, run_b, review=True, scenarios=False, workflow="feature",
           cycle=standard)
    _store(root, run_b, review=True, scenarios=False, workflow="feature",
           name="review-product", cycle=standard)
    key_c = spp.caller_key(root, session="sess-c-412-close")
    code, out, err = wfc._vsdd(root, key_c, "checkpoint", "feature",
                               "--run", run_b, "--json", home=tmp_path)
    data = fsc._answer(out)
    assert code == 0, (data, err[-400:])
    assert "could not be stored in the closure" not in json.dumps(data), data
    fresh = (closure_read(root, standard, "feature", "") or {}).get("verdict")
    assert isinstance(fresh, dict) and fresh.get("rounds_used") == 2, fresh
