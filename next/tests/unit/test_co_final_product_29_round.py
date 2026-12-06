"""The round's own file: the route's bound and the maintain resolution's
tie (fix-route-blocked-C1-1, the rider's parts).

The bound: with no decision open, every answer of the route is byte for
byte the base's d1413e4a — pinned word for word from the measurement of
2026-12-06 over the same twenty worlds the differential in
test_route_blocked_waiting.py walks, each named below.

The tie: the route's maintain resolution is the maintain survey's own
(the request step, surveys/maintain.py::survey_request, reads an open
maintenance cycle where one is open, else the standing cycle; the survey's
wait step reads that cycle). The survey's run records the cycle it read,
and the route holds what that cycle's decisions hold — and, when that
cycle holds no wait, the standing cycle's: the base's answer is kept.
"""

from __future__ import annotations

import json

from . import survey_build_project as sbp
from . import wf_maintain_project as wmp
from .state_fixtures import caller_marker
from .story_ready import run_vsdd
from .test_route_blocked_waiting import WORLDS

from vsdd.state.cycles import STANDING
from vsdd.state.decisions import decision_open
from vsdd.state.route import next_step
from vsdd.state.runs import runs_list

#: The base's answers, word for word (measured on d1413e4a, 2026-12-06,
#: over one project per world; the two hotfix tags are the fixture's own,
#: sbp.open_hotfix's cut).
_BASE_ANSWERS = {
    "revise-state-1": {"kind": "workflow", "command": "feature", "args": {}},
    "revise-state-4": {"kind": "workflow", "command": "feature", "args": {}},
    "revise-state-5-unit-open": {"kind": "workflow", "command": "feature",
                                 "args": {}},
    "revise-brownfield": {"kind": "workflow", "command": "feature",
                          "args": {}},
    "revise-state-3-plan": {"kind": "workflow", "command": "plan", "args": {}},
    "product-cycle-revise-spec": {"kind": "workflow", "command": "spec",
                                  "args": {}},
    "revise-state-1b": {"kind": "workflow", "command": "feature", "args": {}},
    "row12-bugfix-closed": {"kind": "workflow", "command": "verify",
                            "args": {}},
    "row12-hotfix-route-closed": {"kind": "workflow", "command": "verify",
                                  "args": {}},
    "row12-trivial-closed": {"kind": "workflow", "command": "verify",
                             "args": {}},
    "row12-fast-route-open": {"kind": "workflow", "command": "feature",
                              "args": {}},
    "row12-hotfix-kind": {"kind": "workflow", "command": "verify",
                          "args": {"cycle": "hotfix-1.2.1"}},
    "fast-route-closed-own-cycle": {"kind": "workflow", "command": "verify",
                                    "args": {}},
    "tail-approved-wave": {"kind": "workflow", "command": "wave", "args": {}},
    "tail-between-brief-and-spec": {"kind": "workflow", "command": "spec",
                                    "args": {}},
    "tail-fast-route-verify": {"kind": "workflow", "command": "verify",
                               "args": {}},
    "tail-hotfix-verify": {"kind": "workflow", "command": "verify",
                           "args": {"cycle": "hotfix-1.2.1"}},
    "blocked-A-ingest": {"kind": "workflow", "command": "ingest", "args": {}},
    "blocked-C-settled": {"kind": "workflow", "command": "ingest",
                          "args": {}},
    "maintain-world": {"kind": "workflow", "command": "maintain", "args": {}},
}


def test_route_answers_word_for_word_the_bases_answers_without_a_decision(
        tmp_path):
    """(the bound) No decision open: every answer of the route is byte for
    byte the base's. Twenty worlds are compared, the named rows of
    _BASE_ANSWERS; the hold legs walk beside them in
    test_route_blocked_waiting.py::test_g_no_named_survey_refuses_for_a_
    waiting_decision."""
    seen = []
    for index, (name, build, _command, _unit) in enumerate(WORLDS):
        root = build(tmp_path / f"bound-{index}-{name}")
        answer = next_step(root)
        assert answer == _BASE_ANSWERS[name], (name, answer)
        seen.append(name)
    assert sorted(seen) == sorted(_BASE_ANSWERS), (seen, sorted(_BASE_ANSWERS))
    assert seen, "the compared worlds are empty"


def test_maintain_resolution_ties_the_surveys_own(tmp_path):
    """(the tie) The route resolves maintain's cycle as the maintain
    survey's request step does (surveys/maintain.py::survey_request): an
    open maintenance cycle where one is open, else the standing cycle, and
    the survey's wait step reads that cycle. The maintain survey's run
    records the cycle it read, and the route holds what that cycle's
    decisions hold — and, when that cycle holds no wait, the standing
    cycle's: the base's answer is kept (co-final-product-29-C1-1).

    This world is where the two reads meet: a maintenance cycle open and
    ``blocked.maintain`` open in the STANDING cycle. On the base d1413e4a
    the route answered

    ``{'kind': 'human', 'command': '', 'args': {'reason':
       'the decisions: blocked.maintain', 'decisions':
       ['blocked.maintain']}}``

    and the tree answers the same human line (both measured, 2026-12-06;
    the intermediate mark 98254179 answered ``{'kind': 'workflow',
    'command': 'maintain', 'args': {}}``, which moved an answer from the
    human line to the workflow, the direction the rider's bound does not
    license — the standing read is kept beside the maintenance cycle's).
    Beside it the tie stands: the survey of the same state answers ok true
    and records the maintenance cycle, for its own wait predicate reads
    the maintenance cycle only (ORCH-165) — the route answers the human
    line where the survey would run, as on the base. The world is not on
    the ordinary path: only delivery/newfix.py::_maintain_cycle opens a
    maintenance cycle, inside a maintain run, and that run cannot start
    while a standing decision on maintain is open."""
    root = wmp.make(tmp_path / "route", product_cycle=False)
    cid = wmp.maintenance_cycle(root)
    sbp.admit(root, cid, "S-9.01", admitted_by="r-old")
    decision_open(root, cycle=STANDING, kind="blocked", subject="maintain",
                  reason="environment", packet="# the packet\n")
    assert next_step(root) == {
        "kind": "human", "command": "",
        "args": {"reason": "the decisions: blocked.maintain",
                 "decisions": ["blocked.maintain"]}}, root
    twin = wmp.make(tmp_path / "survey", product_cycle=False)
    twin_cid = wmp.maintenance_cycle(twin)
    sbp.admit(twin, twin_cid, "S-9.01", admitted_by="r-old")
    decision_open(twin, cycle=STANDING, kind="blocked", subject="maintain",
                  reason="environment", packet="# the packet\n")
    code, out, err = run_vsdd(
        twin, "survey", "maintain", "--json",
        environ={"HOME": str(twin.parent),
                 "VSDD_CALLER": caller_marker(twin, "sess-round")})
    data = {} if not out.strip() else json.loads(out)
    assert code == 0, (data, err)
    assert data["ok"] is True, data
    rows = [row for row in runs_list(twin)
            if row.get("workflow") == "maintain"]
    assert rows, data
    assert str(rows[-1].get("cycle", "")) == twin_cid, rows


def test_standing_read_is_maintains_alone(tmp_path):
    """The standing cycle's second read is the maintain command's alone
    (co-final-product-29-r2-C1-1): in a world the route answers another
    workflow, a decision on that workflow's own unit open in the STANDING
    cycle holds nothing — the answer stays the base's, word for word. The
    base d1413e4a answered so and the survey of the same state runs, exit
    0, ok true (measured on d1413e4a, 2026-12-06). The condition's
    ``command == "maintain"`` conjunct scopes the read: read without it
    (``if not waiting and cycle and cycle != STANDING:``) these worlds are
    held — nine route movers outside the ruling, each from the workflow to
    the human line while the survey runs — and this test fails."""
    wanted = ("revise-state-1", "row12-bugfix-closed",
              "product-cycle-revise-spec")
    rows = [row for row in WORLDS if row[0] in wanted]
    assert len(rows) == len(wanted), rows
    for index, (name, build, _command, unit) in enumerate(rows):
        root = build(tmp_path / f"standing-{index}-{name}")
        decision_open(root, cycle=STANDING, kind="blocked", subject=unit,
                      reason="environment", packet="# the packet\n")
        assert next_step(root) == _BASE_ANSWERS[name], (name, root)


def test_maintain_names_the_maintenance_cycles_wait_first(tmp_path):
    """A decision on the maintain unit open in BOTH cycles: the
    maintenance cycle's id is named first, as the survey's own refusal
    names it — the standing cycle's wait is read only when the
    maintenance cycle holds none (co-final-product-29-C1-1). Here the
    maintenance cycle holds ``blocked.maintain`` and the standing cycle
    ``finding.maintain``, so the answer names the maintenance cycle's
    decision and the survey refuses on the same id."""
    def build(tmp):
        root = wmp.make(tmp, product_cycle=False)
        cid = wmp.maintenance_cycle(root)
        sbp.admit(root, cid, "S-9.01", admitted_by="r-old")
        decision_open(root, cycle=cid, kind="blocked", subject="maintain",
                      reason="environment", packet="# the packet\n")
        decision_open(root, cycle=STANDING, kind="finding",
                      subject="maintain", packet="# the packet\n")
        return root, cid

    root, _cid = build(tmp_path / "route")
    assert next_step(root) == {
        "kind": "human", "command": "",
        "args": {"reason": "the decisions: blocked.maintain",
                 "decisions": ["blocked.maintain"]}}, root
    twin, _twin_cid = build(tmp_path / "survey")
    code, out, err = run_vsdd(
        twin, "survey", "maintain", "--json",
        environ={"HOME": str(twin.parent),
                 "VSDD_CALLER": caller_marker(twin, "sess-round-both")})
    data = {} if not out.strip() else json.loads(out)
    assert code == 1, (data, err)
    error = str(data.get("error", ""))
    assert "waits on decision blocked.maintain" in error, (data, err)
