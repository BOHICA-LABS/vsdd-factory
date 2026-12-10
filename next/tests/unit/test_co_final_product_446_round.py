"""The round's own tests (co-final-product-446, a last round of the
close-out, cut from fe66fd2c): the stuck packet's loop counts read the
judged cycle (co-final-product-412-C1-5) and its left-open lines read the
judged cycle's own last pass (co-final-product-446-C1-1). The world is the
report's cell of co-final-product-412: a judged feature cycle with one
review pass of its own beside an open hotfix cycle whose run holds one
copied pass at the same workflow and subject, built with the landed helper
``test_co_final_product_412_round._hotfix_with_pass_copies`` (read and
called, never changed); the stuck packet read through the packet builder
the real chain opens a blocked decision with, over the store the real
survey wrote. Base measured on 2026-12-10 on fe66fd2c: the packet's line
states the pooled counts, ``rounds used 2 of 3, passes counted 2``."""

from __future__ import annotations

import json

from tests.unit import test_co_final_product_412_round as r412
from tests.unit import test_fix_feature_close_packet as fpk

STUCK_DETAIL = {"reason": "stuck", "detail": "no progress"}

#: The finding the open hotfix cycle's own pass carries (the finding's
#: world of co-final-product-446-C1-1): the packet must not read it as the
#: judged cycle's left-open one.
HOTFIX_ONLY_KEY = "code:specs:hotfix-only"


def _judged_world(tmp_path):
    """The report's cell: the judged feature cycle stands one review pass of
    its own, the open hotfix cycle's run holds one copied pass at the same
    workflow and subject; a feature run record of the judged cycle, the one
    a stuck packet names. Returns ``(root, cycle, run id, hotfix cycle)``
    — the hotfix cycle the helper returned, the ``cycle`` of the run its
    copies stand in."""
    made: list = []

    def beside(root, cycle):
        made.append(r412._hotfix_with_pass_copies(root, passes=(2,)))

    root, code_a, data_a, cycle = fpk._feature_world(
        tmp_path,
        own_product=[fpk._finding(fpk.PRODUCT_KEY, fpk.PRODUCT_TITLE)],
        own_architecture=[], own_passes=1, scen_findings=[], scen_passes=1,
        before_checkpoint=beside)
    assert code_a == 1, data_a
    from vsdd.state.runs import run_open

    run = str(run_open(root, workflow="feature", cycle=cycle,
                       session="s-446-packet", subject="",
                       request="")["id"])
    return root, cycle, run, (str(made[0][0]) if made else "")


def _hotfix_run_id(root, hotfix: str) -> str:
    """The id of the hotfix cycle's run, from the run records."""
    from vsdd.state.runs import runs_list

    for record in runs_list(root, workflow="feature"):
        if str(record.get("cycle", "")) == hotfix:
            return str(record.get("id", ""))
    raise AssertionError(f"no run of the hotfix cycle {hotfix}")


def _copy_judged_pass(root, hotfix_run: str, *, subject: str,
                      findings=None) -> int:
    """Copies of the judged cycle's pass-1 review records of ``subject``,
    stored into the hotfix cycle's run at pass 2 through the real store,
    each name's ``-p1`` changed to ``-p2`` — the arrangement the reports
    measured. The copy stands at the name's next attempt, so where the
    helper's own copy of the name stands the copy is its latest attempt
    (the readers' own rule). ``findings`` replaces the copy's findings
    where given. Returns the count of the copies."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store

    head = head_sha(root)
    stored = 0
    for record in steps_store.steps_list(root, workflow="feature",
                                         subject=subject):
        step = record.get("step") or {}
        name = str(step.get("name", ""))
        if not name.startswith("review-") or step.get("pass") != 1:
            continue
        new = {"step": dict(step),
               "data": json.loads(json.dumps(record.get("data") or {})),
               "status": "done", "head": head, "summary": "", "gates": []}
        new["step"]["run"] = hotfix_run
        new["step"]["pass"] = 2
        new["step"]["attempt"] = int(step.get("attempt", 0) or 0) + 1
        new["step"]["name"] = name.replace("-p1", "-p2")
        if findings is not None:
            new["data"]["findings"] = list(findings)
        steps_store.store_step(
            root, new,
            str(record.get("agent_type") or "vsdd-factory:adversary"), head)
        stored += 1
    return stored


def _own_loop_line(lines, workflow: str = "feature") -> str:
    got = [line for line in lines
           if line.startswith(f"- the {workflow} loop")]
    assert len(got) == 1, lines
    return got[0]


def test_the_stuck_packet_states_the_judged_cycle_s_counts(tmp_path):
    """co-final-product-412-C1-5: the stuck packet's loop line states the
    judged cycle's own counts. With the judged cycle named, and with none
    named (the run record's own cycle stands in), the line reads rounds 1,
    passes 1 — the base's pooled 2, 2 named the open hotfix cycle's copied
    pass. The scenario loop's line, whose subject holds no copied pass,
    reads 1, 1 either way."""
    from vsdd.state import verdicts
    from vsdd.state.surveys import packet as packet_module

    root, cycle, run, _hotfix = _judged_world(tmp_path)
    # the counters' two answers on this world, as the report measured them
    assert verdicts.rounds_used(root, "", workflow="feature") == 2
    assert verdicts.rounds_used(root, "", workflow="feature",
                                cycle=cycle) == 1
    assert verdicts.passes_used(root, "", workflow="feature") == 2
    assert verdicts.passes_used(root, "", workflow="feature",
                                cycle=cycle) == 1
    # the packet of a stuck unit, the judged cycle named: its own counts
    lines = packet_module._blocked_lines(root, run, dict(STUCK_DETAIL), cycle)
    assert _own_loop_line(lines) == (
        "- the feature loop: rounds used 1 of 3, passes counted 1"), lines
    assert ("- the scenario loop: rounds used 1 of 3, passes counted 1"
            ) in lines, lines
    # no cycle named: the run record's own cycle stands in
    lines = packet_module._blocked_lines(root, run, dict(STUCK_DETAIL))
    assert _own_loop_line(lines) == (
        "- the feature loop: rounds used 1 of 3, passes counted 1"), lines
    assert ("- the scenario loop: rounds used 1 of 3, passes counted 1"
            ) in lines, lines


def test_the_scenario_loop_s_counts_name_the_judged_cycle(tmp_path):
    """co-final-product-412-C1-5, the scenario loop's two counter calls
    (``loop_used`` and ``loop_passes`` at the ``scenarios`` subject): the
    world of the report's cell, built by the landed helper unchanged, with
    the judged cycle's scenario-review pass-1 record copied into the hotfix
    run at pass 2. The scenario loop's line states the judged cycle's own
    counts, with the cycle named and with none named (the run record's own
    cycle stands in); measured on the fix: ``rounds used 1 of 3, passes
    counted 1``. With the ``cycle=judged`` keyword dropped (the break row)
    the two calls pool the hotfix run's copied pass and the line reads
    ``rounds used 2 of 3, passes counted 2``. Base (fe66fd2c, 2026-12-10):
    the round's world copied only subject-'' records into the hotfix run,
    so no test failed for this pair."""
    from vsdd.state.surveys import packet as packet_module

    root, cycle, run, hotfix = _judged_world(tmp_path)
    hotfix_run = _hotfix_run_id(root, hotfix)
    stored = _copy_judged_pass(root, hotfix_run, subject="scenarios")
    assert stored == 1, stored
    want = "- the scenario loop: rounds used 1 of 3, passes counted 1"
    lines = packet_module._blocked_lines(root, run, dict(STUCK_DETAIL), cycle)
    assert want in lines, lines
    lines = packet_module._blocked_lines(root, run, dict(STUCK_DETAIL))
    assert want in lines, lines


def test_the_left_open_lines_read_the_judged_cycle_s_last_pass(tmp_path):
    """co-final-product-446-C1-1: the judged feature cycle's own pass 1
    leaves ``code:specs:f1`` open, beside an open hotfix cycle whose run
    holds pass 2 at feature/'' with the finding ``code:specs:hotfix-only``
    and a scenario pass of its own. The packet's left-open lines read the
    judged cycle's own last pass — ``code:specs:f1``, and the scenario
    review's ``none`` — with the cycle named and with none named (the run
    record's own cycle stands in). Base (fe66fd2c, 2026-12-10): the two
    readers picked the highest pass, and the latest attempt of each name,
    over every run of the workflow and subject with no cycle scope, and the
    line read ``code:specs:hotfix-only`` — another cycle's finding — while
    the scenario line read the hotfix finding's walled key."""
    from vsdd.state.surveys import packet as packet_module

    root, cycle, run, hotfix = _judged_world(tmp_path)
    hotfix_run = _hotfix_run_id(root, hotfix)
    stored = _copy_judged_pass(
        root, hotfix_run, subject="",
        findings=[fpk._finding(HOTFIX_ONLY_KEY, "the hotfix's own finding")])
    assert stored == 2, stored
    stored = _copy_judged_pass(
        root, hotfix_run, subject="scenarios",
        findings=[fpk._finding("code:specs:hotfix-scen",
                               "the hotfix's scenario finding")])
    assert stored == 1, stored
    lines = packet_module._blocked_lines(root, run, dict(STUCK_DETAIL), cycle)
    assert "- the last review pass left open: code:specs:f1" in lines, lines
    assert "- the scenario review's last pass left open: none" in lines, lines
    # no cycle named: the run record's own cycle stands in, the same reads
    lines = packet_module._blocked_lines(root, run, dict(STUCK_DETAIL))
    assert "- the last review pass left open: code:specs:f1" in lines, lines
    assert "- the scenario review's last pass left open: none" in lines, lines


def test_a_key_walled_only_in_another_cycle_s_record_stays_walled_on_the_own_line(
        tmp_path):
    """co-final-product-446-C1-1, the walled-key walk: the judged cycle's
    own pass 1 leaves ``code:specs:f1`` open at a place in clear, and the
    open hotfix cycle's run holds a scenario-review record that carries the
    same key: a walled occurrence in a record of another cycle's run alone.
    The scope keeps that record out of the line's gathering and never out
    of the walk (the wall fails closed; ORCH-992): the own line prints the
    key's walled key alone, with the cycle named and with none named (the
    run record's own cycle stands in), and the key stands in clear on no
    line of the packet. With the scope's check moved above the walk (the
    break row ``cfp446-walled-walk-scoped-to-the-judged-cycle``) the record
    feeds no walled key and the line reads ``code:specs:f1`` (measured by
    the report on the mark 9d1b147b, 2026-12-10); no test of the round
    failed for it."""
    from vsdd.state import verdicts
    from vsdd.state.surveys import packet as packet_module

    root, cycle, run, hotfix = _judged_world(tmp_path)
    hotfix_run = _hotfix_run_id(root, hotfix)
    stored = _copy_judged_pass(
        root, hotfix_run, subject="scenarios",
        findings=[fpk._finding(fpk.PRODUCT_KEY,
                               "the same key in the hotfix's scenario review")])
    assert stored == 1, stored
    want = ("- the last review pass left open: "
            f"{verdicts.walled_key(fpk.PRODUCT_KEY)}")
    for named in (cycle, ""):
        lines = packet_module._blocked_lines(root, run, dict(STUCK_DETAIL),
                                             named)
        assert want in lines, lines
        assert not [line for line in lines if fpk.PRODUCT_KEY in line], lines
