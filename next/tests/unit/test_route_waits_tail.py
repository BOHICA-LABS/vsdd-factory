"""ORCH-107: the route's last row, "A cycle is open: only open decisions
remain", answers for a product or feature cycle before its specification is
approved — the brief, the spec — so the driver pauses at them (a
change-request cycle whose own spec decision is open among them), and the
guard answers when no decision is open and no other row matches.

The answers' shape is held against the drive skill's own step-3 rows, read
out of the tree, and against the real ``vsdd status --json`` command.
"""

from __future__ import annotations

import json
from pathlib import Path

from . import survey_build_project as sbp
from . import survey_plan_project as spp
from .state_fixtures import CYCLE, caller_marker
from .story_ready import make_project as make_story_project

from vsdd.state.cycles import cycle_read, cycle_write, closure_update
from vsdd.state.decisions import decision_open, decision_status
from vsdd.state.digests import digest
from vsdd.state.driver import driver_read
from vsdd.state.route import next_step

SKILL = (Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory"
         / "skills" / "drive" / "SKILL.md")

# The drive skill's step-3 conditions, measured 2026-12-02: the driver pauses
# only when the answer is of kind human AND args.decisions lists ids; a human
# answer whose args carry no ids turns the driver off.


def _brief_open(root) -> None:
    """The brief file and its open decision — the state /vsdd-factory:brief
    leaves when it opens the product cycle and asks for the decision."""
    spp.open_brief_file(root)
    files = [".factory/specs/product/brief.md"]
    decision_open(root, cycle=CYCLE, kind="brief", packet="# the brief",
                  files=files, digest=digest(files, root=root))


def _cr_cycle(root, ident: str = "feature-1") -> None:
    """A change-request cycle: kind feature, route not yet set (the record
    the request's opening writes), its request active."""
    cycle_write(
        root,
        {
            "id": ident,
            "kind": "feature",
            "title": "A change",
            "route": "",
            "opened": "2026-11-24T08:00:00Z",
            "baseline": "",
            "request": "CR-001",
        },
    )
    from vsdd.state.requests import request_new, request_read, request_set

    if request_read(root, "CR-001") is None:
        request_new(root, title="The change", body="change body")
    request_set(root, "CR-001", status="active", cycle=ident)


def test_a_the_brief_open_lists_itself(tmp_path):
    root = spp.make(tmp_path / "briefopen", brief=False)
    _brief_open(root)
    answer = next_step(root)
    assert answer == {"kind": "human", "command": "",
                      "args": {"reason": "the decisions: brief",
                               "decisions": ["brief"]}}, answer


def test_b_the_own_spec_decision_lists_itself(tmp_path):
    root = spp.make(tmp_path / "specopen", brief=False)
    spp.approve_brief(root)
    decision_open(root, cycle=CYCLE, kind="spec", packet="# the specification")
    answer = next_step(root)
    assert answer == {"kind": "human", "command": "",
                      "args": {"reason": "the decisions: spec",
                               "decisions": ["spec"]}}, answer


def test_c_no_decision_open_is_the_guard_word_for_word(tmp_path):
    root = spp.make(tmp_path / "none", brief=False)
    assert next_step(root) == {"kind": "human", "command": "",
                               "args": {"reason": "this project state needs "
                                                  "a route row that is not "
                                                  "built yet"}}


def test_d_between_brief_and_spec_the_spec_row_answers(tmp_path):
    root = spp.make(tmp_path / "between", brief=False)
    spp.approve_brief(root)
    assert next_step(root) == {"kind": "workflow", "command": "spec",
                               "args": {}}


def test_d_an_approved_specification_answers_as_at_the_base(tmp_path):
    """Behind the approval the tail's answers are the base's: the
    story-ready project still answers ``wave``, and the rows verify and
    release stay beyond it."""
    root = make_story_project(tmp_path / "approved")
    assert next_step(root) == {"kind": "workflow", "command": "wave",
                               "args": {}}


def test_d_a_change_request_cycle_with_its_spec_open_lists_it(tmp_path):
    """The ruling, feature cycles among the standard route's: the design's
    feature row matches only a change request that awaits no decision, so a
    change-request cycle whose own spec decision is open comes to the last
    row too — its unit open or closed (the row cannot send a second
    survey)."""
    root = spp.make(tmp_path / "crspec", brief=False, with_cycle=False)
    _cr_cycle(root)
    closure_update(root, "feature-1", "feature", "",
                   lambda record: record.update({"state": "open",
                                                 "closed": ""}))
    decision_open(root, cycle="feature-1", kind="spec", packet="# delta spec")
    answer = next_step(root)
    assert answer == {"kind": "human", "command": "",
                      "args": {"reason": "the decisions: spec",
                               "decisions": ["spec"]}}, answer
    closure_update(root, "feature-1", "feature", "",
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-11-25T08:00:00Z"}))
    answer = next_step(root)
    assert answer["args"]["reason"] == "the decisions: spec"
    assert answer["args"]["decisions"] == ["spec"]


def test_d_a_change_request_cycle_without_a_decision_still_ends_at_the_guard(tmp_path):
    """The unit closed and awaiting no decision: no row of the cycle's own
    answers, and the guard answers as at the base."""
    root = spp.make(tmp_path / "crclosed", brief=False, with_cycle=False)
    _cr_cycle(root)
    closure_update(root, "feature-1", "feature", "",
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-11-25T08:00:00Z"}))
    answer = next_step(root)
    assert answer["kind"] == "human"
    assert answer["args"]["reason"].startswith(
        "this project state needs a route row")


def test_d_a_closed_cycle_s_decision_is_not_the_cycle_s_own(tmp_path):
    """The row lists the served cycle's own open decisions: the open
    decision of a closed cycle is not listed with them."""
    root = spp.make(tmp_path / "ghost", brief=False)
    _brief_open(root)
    cycle_write(root, {"id": "ghost-1", "kind": "product", "title": "Gone",
                       "route": "standard", "opened": "2026-11-01T08:00:00Z",
                       "baseline": "", "request": "brief",
                       "closed": "2026-11-02T08:00:00Z"})
    decision_open(root, cycle="ghost-1", kind="spec", packet="# ghost spec")
    answer = next_step(root)
    assert answer == {"kind": "human", "command": "",
                      "args": {"reason": "the decisions: brief",
                               "decisions": ["brief"]}}, answer


def test_d_behind_the_approval_verify_still_answers_first(tmp_path):
    """Once the specification is approved the tail's own order stands: row
    17 answers before the last row, and the last row does not preempt it."""
    root = make_story_project(tmp_path / "verifyfirst")
    closure_update(root, "c-1", "wave", "w1",
                   lambda record: record.update({"state": "closed"}))
    decision_open(root, cycle="c-1", kind="brief", packet="# reopened brief")
    assert next_step(root) == {"kind": "workflow", "command": "verify",
                               "args": {}}


def test_e_the_drive_skill_pauses_at_the_listed_ids(tmp_path):
    """The drive skill's step-3 rows, read from the tree: the answers of the
    brief-open and spec-open states carry ids, so the pausing row holds and
    the row that turns the driver off does not; and the first id is one the
    driver's pause takes, through the command's own check."""
    text = SKILL.read_text(encoding="utf-8")
    pausing = [line for line in text.splitlines()
               if line.startswith("| `kind` is `human`; "
                                  "`next.args.decisions` lists ids |")]
    turning_off = [line for line in text.splitlines()
                   if line.startswith("| `kind` is `human`; no ids |")]
    assert pausing, "the drive skill's pausing row moved; re-read it"
    assert turning_off, "the drive skill's driver-off row moved; re-read it"
    assert "vsdd driver pause <decision id>" in pausing[0]
    assert "vsdd driver off" in turning_off[0]

    from vsdd.state.cmd_driver import _open_or_raise

    for state in ("pausing_brief", "pausing_spec"):
        root = spp.make(tmp_path / state, brief=False)
        if state == "pausing_brief":
            _brief_open(root)
        else:
            spp.approve_brief(root)
            decision_open(root, cycle=CYCLE, kind="spec",
                          packet="# the specification")
        answer = next_step(root)
        assert answer["kind"] == "human"
        ids = answer["args"].get("decisions")
        assert isinstance(ids, list) and ids, answer  # the pausing row's shape
        # and not the row that turns the driver off — that one is a human
        # answer with no ids, and this answer lists them
        assert not (answer["kind"] == "human"
                    and not answer["args"].get("decisions"))
        _open_or_raise(root, ids[0])  # the pause command's own check takes it


def test_e_the_real_pause_and_decide_take_the_first_id(tmp_path):
    """Through the real commands, with the session marker the hooks write:
    ``vsdd driver pause <first id>`` exits 0 and the driver file reads
    paused at it, and ``vsdd decide <first id> approve`` settles the
    decision."""
    root = spp.make(tmp_path / "pause", brief=False)
    _brief_open(root)
    ids = next_step(root)["args"]["decisions"]
    marker = caller_marker(root, "sess_pause")
    code, data, err = _cli(root, "driver", "pause", ids[0], "--json",
                           marker=marker)
    assert code == 0, (data, err)
    assert data["driver"] == {"state": "paused", "at": ids[0],
                              "session": "sess_pause"}, data
    assert driver_read(root)["state"] == "paused"
    assert driver_read(root)["at"] == ids[0]
    # the person's route: a decide at the terminal, no caller marker
    code, data, err = _cli(root, "decide", ids[0], "approve", "--json")
    assert code == 0, (data, err)
    assert decision_status(root, f"{ids[0]}@{CYCLE}") == "approved"


def test_f_status_json_answers_next_and_lists_the_decision(tmp_path):
    """``vsdd status --json`` on the brief-open project: `next` is the last
    row's answer and `decisions` lists the open brief, as the drive skill's
    step 3 reads them."""
    root = spp.make(tmp_path / "statusjson", brief=False)
    _brief_open(root)
    marker = caller_marker(root, "sess_status")
    code, data, err = _cli(root, "status", "--json", marker=marker)
    assert code == 0, err
    assert data["next"] == {"kind": "human", "command": "",
                            "args": {"reason": "the decisions: brief",
                                     "decisions": ["brief"]}}, data.get("next")
    assert [row["id"] for row in data["decisions"]] == ["brief"]


def test_g_a_fast_route_feature_cycle_answers_verify_before_the_approval(tmp_path):
    """The gate's scope (fix-route-waits-C1-1): the last row answers before
    the specification's approval for the standard route and the unset one,
    and for no other. A feature cycle on a fast route owes no
    specification: with its story delivered and a spec decision of the
    cycle open, the tail's verify row answers, as at the base 17d8eaca
    (measured twice, 2026-12-02)."""
    for route in ("bugfix", "trivial"):
        root = make_story_project(tmp_path / f"fast-{route}")
        record = dict(cycle_read(root, "c-1"))
        record.update({"kind": "feature", "route": route, "request": "CR-001"})
        cycle_write(root, record)
        sbp.admit(root, "c-1", "S-9.01")
        closure_update(root, "c-1", "story", "S-9.01",
                       lambda rec: rec.update(
                           {"delivery": {"merged_sha": "a" * 40}}))
        decision_open(root, cycle="c-1", kind="spec",
                      packet="# the specification")
        answer = next_step(root)
        assert answer == {"kind": "workflow", "command": "verify",
                          "args": {}}, (route, answer)


def test_h_a_hotfix_cycle_answers_verify_while_a_spec_decision_is_open(tmp_path):
    """The gate's scope (fix-route-waits-C1-1): a hotfix cycle owes no
    specification of its own. With its story admitted and delivered, in a
    project whose latest spec decision is open, verify answers with the
    hotfix's id in args.cycle — a gate held for every kind would end the
    walk at the guard instead."""
    root = make_story_project(tmp_path / "hotfix")
    hotfix = sbp.open_hotfix(root)
    sbp.admit(root, hotfix, "S-9.01")
    closure_update(root, hotfix, "story", "S-9.01",
                   lambda rec: rec.update(
                       {"delivery": {"merged_sha": "a" * 40}}))
    decision_open(root, cycle="c-1", kind="spec", packet="# the specification")
    answer = next_step(root)
    assert answer == {"kind": "workflow", "command": "verify",
                      "args": {"cycle": hotfix}}, answer


def test_i_a_change_request_cycle_with_the_specification_approved_ends_at_the_guard(
        tmp_path):
    """The gate's scope (fix-route-waits-C1-1): the unset route stays in the
    gate. Behind the specification's approval, with nothing of the cycle's
    own open, no row of the tail answers, and the guard answers word for
    word as at the base."""
    root = spp.make(tmp_path / "crapproved", brief=False, with_cycle=False)
    _cr_cycle(root)
    spp.approve_spec(root, "feature-1")
    closure_update(root, "feature-1", "feature", "",
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-11-25T08:00:00Z"}))
    assert next_step(root) == {"kind": "human", "command": "",
                               "args": {"reason": "this project state needs "
                                                  "a route row that is not "
                                                  "built yet"}}


def _cli(root, *args: str, marker: str = "") -> tuple[int, dict, str]:
    """One in-process run of ``vsdd`` through S1's dispatcher, its own
    environment: HOME in the project's neighbourhood, never a person's."""
    from vsdd.cli.dispatch import main as dispatch_main
    import io

    out, err = io.StringIO(), io.StringIO()
    environ = {"HOME": str(Path(root).parent)}  # the walk stops below HOME
    if marker:
        environ["VSDD_CALLER"] = marker
    code = dispatch_main(["-C", str(root), *args], stdout=out, stderr=err,
                         stdin_tty=True, environ=environ)
    data = json.loads(out.getvalue()) if out.getvalue().strip() else {}
    return code, data, err.getvalue()
