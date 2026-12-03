"""ORCH-140: row 12 of the route serves a standard product cycle, not the
kind alone; a standard feature cycle's spec states are answered ``feature``
by the row ahead of it (ORCH-156). A change-request cycle of kind feature
whose route is bugfix, trivial or hotfix owes no specification (the table's
mapping: a bug fix ``feature`` -> ``verify`` -> ``release``; the fixture: a
fast route whose story is delivered gives ``verify``, not ``plan``), so
once its feature unit has closed the walk answers ``verify`` — on the base
64fdfe23 measured 2026-12-02, it answers ``spec``, whose own survey refuses
the state with "brief_approved: no brief decision is open for the cycle"
and names ``spec`` again, while the verify survey answers ready.

The revision leg of a product cycle on the standard route is held by
tests/unit/test_route.py::test_row_spec (named, not copied).
"""

from __future__ import annotations

import io
import json
from pathlib import Path

from . import survey_build_project as sbp
from .state_fixtures import caller_marker
from .story_ready import make_project as make_story_project

from vsdd.state.cycles import (
    cycle_close,
    cycle_open,
    cycle_read,
    cycle_write,
    closure_update,
)
from vsdd.state.preconditions import _row_verify_ready
from vsdd.state.requests import request_new
from vsdd.state.route import next_step

FAST_ROUTES = ("bugfix", "trivial", "hotfix")
CLOSED = "2026-11-25T08:00:00Z"
NOT_BUILT = "this project state needs a route row that is not built yet"
BRIEF_REFUSAL = "brief_approved: no brief decision is open for the cycle"


def _feature_cycle(root, route: str) -> str:
    """The change request's cycle, opened after the product cycle closed at
    1.0.0: kind feature, its route written."""
    cycle_close(root, "c-1", version="1.0.0")
    req = request_new(root, title="The change", body="A change request\n")
    record = cycle_open(root, kind="feature", title="The change",
                        request=str(req["id"]))
    cid = str(record["id"])
    written = dict(cycle_read(root, cid))
    written["route"] = route
    cycle_write(root, written)
    return cid


def _deliver(root, cid: str) -> None:
    """The feature unit's story admitted, its delivery's merged_sha
    written."""
    sbp.admit(root, cid, "S-9.01")
    closure_update(root, cid, "story", "S-9.01",
                   lambda rec: rec.update(
                       {"delivery": {"merged_sha": "a" * 40}}))


def _closed_state(route: str, tmp_path):
    """The measured state: the product cycle closed, the change-request
    feature cycle on ``route``, its story delivered, its feature unit
    closed."""
    root = make_story_project(tmp_path)
    cid = _feature_cycle(root, route)
    _deliver(root, cid)
    closure_update(root, cid, "feature", "",
                   lambda rec: rec.update({"state": "closed",
                                           "closed": CLOSED}))
    return root, cid


def test_fast_route_cycle_closed_answers_verify(tmp_path):
    """(a) The three fast routes, the feature unit closed: verify (red on
    the base, where the row answers spec)."""
    for route in FAST_ROUTES:
        root, cid = _closed_state(route, tmp_path / route)
        assert next_step(root) == {"kind": "workflow", "command": "verify",
                                   "args": {}}, (route, cid)


def test_fast_route_cycle_open_answers_feature(tmp_path):
    """(b) While the feature unit is open the answer does not move: the
    change-request row answers feature at the route-set, admitted and
    delivered points, on the fast routes."""
    for route in FAST_ROUTES:
        root = make_story_project(tmp_path / route)
        cid = _feature_cycle(root, route)
        assert next_step(root) == {"kind": "workflow", "command": "feature",
                                   "args": {}}, (route, "route set")
        sbp.admit(root, cid, "S-9.01")
        assert next_step(root) == {"kind": "workflow", "command": "feature",
                                   "args": {}}, (route, "admitted")
        closure_update(root, cid, "story", "S-9.01",
                       lambda rec: rec.update(
                           {"delivery": {"merged_sha": "a" * 40}}))
        assert next_step(root) == {"kind": "workflow", "command": "feature",
                                   "args": {}}, (route, "delivered")


def test_standard_route_cycle_no_own_decision_answers_feature(tmp_path):
    """(c) The same state on the standard route: with no spec decision of
    the cycle's own the answer is feature (ORCH-156's ruling: a standard
    feature cycle is never sent to spec, whose survey refuses a change
    request's cycle; on the base cecacd5f2 this state answered spec)."""
    root, cid = _closed_state("standard", tmp_path)
    assert _row_verify_ready(root, cid, "") == (False,
                                                "the plan is not closed")
    assert next_step(root) == {"kind": "workflow", "command": "feature",
                               "args": {}}


def test_unset_route_still_ends_at_the_guard(tmp_path):
    """(d) The unset route stays behind the gate: the guard, word for
    word."""
    root, cid = _closed_state("", tmp_path)
    assert next_step(root) == {"kind": "human", "command": "",
                               "args": {"reason": NOT_BUILT}}


def test_the_commands_answer_through_the_dispatcher(tmp_path):
    """(e) Through the real commands on the bugfix state: status names
    verify, and the command the route names is never one whose own survey
    refuses the state with the brief_approved sentence (red on the base:
    the route names spec, whose survey refuses with exactly that, while the
    verify survey answers ok)."""
    root, cid = _closed_state("bugfix", tmp_path)
    marker = caller_marker(root, "sess-row12")
    # The route's answer on the fresh state, before any survey opens: the
    # verify survey's opening moves the walk to the pausing row.
    answer = next_step(root)
    assert answer == {"kind": "workflow", "command": "verify",
                      "args": {}}, answer
    code, data, err = _cli(root, "status", "--json", marker=marker)
    assert code == 0, err
    assert data["next"] == {"kind": "workflow", "command": "verify",
                            "args": {}}, data.get("next")
    code, data, err = _cli(root, "survey", str(answer["command"]), "--json",
                           marker=marker)
    assert BRIEF_REFUSAL not in json.dumps(data), data
    assert code == 0, data
    assert data["ok"] is True, data


def test_hotfix_kind_cycle_keeps_its_base_answer(tmp_path):
    """(f) The kinds the row never served stay as they are: a hotfix cycle
    (kind hotfix, cut from its tag) answers what the base answers — verify
    with the hotfix's id in args.cycle — and the revision leg of a product
    cycle on the standard route answers spec, held by
    tests/unit/test_route.py::test_row_spec."""
    root = make_story_project(tmp_path / "hotfix-kind")
    hotfix = sbp.open_hotfix(root)
    sbp.admit(root, hotfix, "S-9.01")
    closure_update(root, hotfix, "story", "S-9.01",
                   lambda rec: rec.update(
                       {"delivery": {"merged_sha": "a" * 40}}))
    assert next_step(root) == {"kind": "workflow", "command": "verify",
                               "args": {"cycle": hotfix}}


def _cli(root, *args: str, marker: str = "") -> tuple[int, dict, str]:
    """One in-process run of ``vsdd`` through S1's dispatcher, HOME in the
    project's neighbourhood, never a person's."""
    from vsdd.cli.dispatch import main as dispatch_main

    out, err = io.StringIO(), io.StringIO()
    environ = {"HOME": str(Path(root).parent)}
    if marker:
        environ["VSDD_CALLER"] = marker
    code = dispatch_main(["-C", str(root), *args], stdout=out, stderr=err,
                         stdin_tty=True, environ=environ)
    data = json.loads(out.getvalue()) if out.getvalue().strip() else {}
    return code, data, err.getvalue()
