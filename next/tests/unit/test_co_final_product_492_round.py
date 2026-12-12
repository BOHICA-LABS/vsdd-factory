"""co-final-product-492: the close-out's round on the hotfix kind's lines.

ORCH-2358: on a cycle whose kind is hotfix the product's two lines said
that no step of the cycle takes the story out, where the frame's descope
with the next feature survey takes the stories out and, where none is kept
or merged, closes the cycle with no release — the words the two pages hold
since spec call 38. The cure names what works in the two lines
(:func:`vsdd.state.surveys.verify._story_way_out`'s hotfix limit and
:func:`vsdd.state.preconditions._open_story_clause`'s hotfix clause), the
pages brought level behind them. The round's narrow third pass
(co-final-product-492-r3) gave the sentence one form on every surface
that prints it, whatever decisions the store holds, and it names no
``vsdd decide`` command at all: the sentence's home reads no decision and
no store — and the release gate's refusal lists the open stories first and
says the sentence once behind them, so the line holds its whole words
under the 400-character cap with one, two and three open stories. Since
the round's narrow fourth pass (co-final-product-492-r4) that one form
(``NO_DECISION``) prints only while the cycle's route is ``trivial``,
``bugfix`` or ``hotfix``, the routes on which the feature survey builds
the story's unit and reads the frame's descope; on every other route, and
where no route is written, the surfaces print the base's sentence
(``NO_STEP``). The
round's measure: the kept play of ORCH-2197's rider (cell F, on the world
of tests/unit/test_co_final_product_41_round.py) and the landed worlds of
tests/unit/test_co_final_product_418_round.py and
tests/unit/test_co_final_product_428_round.py. The reds of the round are
held by next/tests/unit/co_final_product_492_breaks.json.
"""

from __future__ import annotations

import json

from types import SimpleNamespace

from tests.unit import test_co_final_product_299_round as r299
from tests.unit import test_co_final_product_418_round as r418
from tests.unit.story_ready import run_vsdd

CYCLE = r299.CYCLE
FIX = r299.FIX

#: The sentence's one form, word for word as the product prints it on a
#: cycle whose kind is hotfix while the cycle's route is ``trivial``,
#: ``bugfix`` or ``hotfix`` (co-final-product-492-r4), on every surface
#: that prints it and whatever decisions the store holds
#: (co-final-product-492-r3, (P1)); on every other route, and where no
#: route is written, ``NO_STEP`` prints. It names no ``vsdd decide``
#: command and no other command, and no decision id. The kept clauses the
#: pages hold stand in it: ``the hotfix cycle is not built yet`` and
#: ``where none is kept or merged``.
NO_DECISION = (
    "the hotfix cycle is not built yet, and the feature survey"
    " builds the story's unit; where the frame's decision stands,"
    " its descope with the next feature survey takes the stories"
    " out and, where none is kept or merged, closes the cycle with"
    " no release")
#: The base's sentence, word for word as the product printed it before the
#: round and still prints wherever the cycle's route is not one the
#: feature survey acts on (``trivial``, ``bugfix`` or ``hotfix``
#: co-final-product-492-r4): no step of the cycle takes the story out.
NO_STEP = ("the hotfix cycle is not built yet, and no step of it takes"
           " the story out; the story stands where it is")
GATE_HEAD = ("the cycle holds a story unit admitted and neither delivered "
             "nor descoped: ")
CLAUSE_HEAD = ("story {story} is admitted to the cycle and neither "
               "delivered nor descoped: ")


def test_the_hotfix_lines_name_the_frames_roads(tmp_path, monkeypatch):
    """(ORCH-2358) on the hotfix kind the lines say what works, in the
    words the two pages hold since spec call 38: the verify-ready refusal,
    the gate's whole line and the release frame's close's whole line carry
    the frame's two roads in words — the feature survey that opened the
    cycle builds the story's unit, and, where the frame's decision stands,
    its descope with the next feature survey — with the kept clause
    ``the hotfix cycle is not built yet`` and the condition ``where none
    is kept or merged``; the same one form stands where no decision of the
    frame stands open and where one does, and the lines name no ``vsdd
    decide`` command in any state (the story's own run and the verify step
    are named by no line: both are refused on a hotfix kind). Red on the
    mark ``since`` before the third pass: with a decision of the frame
    open the line named a command."""
    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    r418._flip_kind(root, "hotfix")
    # the one form prints on the routes the feature survey acts on, so this
    # world's record, whose builders leave the route `standard`, is flipped
    # to `hotfix` by the landed builder before the first read
    # (co-final-product-492-r4)
    r418._flip_route(root, "hotfix")

    from tests.unit._repo import set_keys
    from vsdd.gates import gate_release as GR
    from vsdd.state.packets import verify_stuck_lines
    from vsdd.state.preconditions import _open_story_clause
    from vsdd.state.runs import run_open
    from vsdd.state.surveys import release as release_frame
    from vsdd.state.surveys.verify import _story_way_out

    code, survey, err = r299._survey(root)
    assert code == 1, (code, survey, err)
    refusal = str(survey.get("error", ""))
    assert refusal.startswith("verify_ready: "), (code, survey, err)
    clause = f"story {FIX} is admitted to the cycle and neither delivered " \
        "nor descoped: "
    assert clause + NO_DECISION in refusal, refusal
    assert "the hotfix cycle is not built yet" in refusal, refusal
    assert "where none is kept or merged" in refusal, refusal
    assert "the feature survey builds the story's unit" in refusal, refusal
    assert "vsdd decide" not in refusal, refusal
    assert "/vsdd-factory:story" not in refusal, refusal
    assert "/vsdd-factory:verify" not in refusal, refusal

    # the way out is the same words, the story's decision state unasked:
    # the one form word for word, the clause of the close's own rule beside
    assert _story_way_out(root, CYCLE, FIX, opens=False) == NO_DECISION
    assert _story_way_out(root, CYCLE, FIX, opens=True) == NO_DECISION
    assert _open_story_clause(root, CYCLE, FIX) == clause + NO_DECISION

    # the gate's whole line and the release frame's close's whole line
    set_keys(root, "commands", test_report="junit:build/junit.xml")
    live = run_open(root, workflow="verify", cycle=CYCLE, session="sess-492",
                    subject="", request="").get("id", "")
    answer = GR.measure(root, "", live, wait=120, retry="")
    gate_line = " ".join(answer.get("failures") or [answer.get("error", "")])
    assert gate_line == (
        "the cycle holds a story unit admitted and neither delivered"
        f" nor descoped: story {FIX}; {NO_DECISION}, then measure"
        " again"), gate_line
    assert len(gate_line) <= 400, gate_line
    # failures holds the one line and error equals it
    # (co-final-product-492-C1-2, the levelling)
    assert answer.get("failures") == [gate_line], answer
    assert answer.get("error") == gate_line, answer
    ctx = SimpleNamespace(root=root, cycle=CYCLE, errors=[], hold=[])
    assert release_frame.close_rule(ctx) is False, ctx.errors
    assert [one for one in ctx.errors
            if f"story {FIX} is admitted to the cycle" in one] == [
        f"story {FIX} is admitted to the cycle and neither delivered"
        f" nor descoped: {NO_DECISION} before the cycle is closed"], \
        ctx.errors

    # the stuck packet reads the close's own rule asked once; in this
    # world the packet's own lines stand and the close's hold lines are
    # taken out whole (the flipped id refuses the worktree read), as the
    # measure of the round recorded
    packet = verify_stuck_lines(root, CYCLE, "")
    assert "The verify unit is not closed." in packet, packet

    # where the frame's decision stands open, the line is the one form
    # still, no command named; the descope, typed by the standing
    # decision's own id, answers 0, and behind it the line is the one form
    # again
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle=CYCLE, kind="blocked", unit="feature",
        detail={"reason": "stuck",
                "summary": "2 runs without a stage entry and without a"
                           " decision",
                "detail": "the feature unit is at 2 runs without progress"},
        run="",
    )
    assert _story_way_out(root, CYCLE, FIX, opens=False) == NO_DECISION
    assert _open_story_clause(root, CYCLE, FIX) == clause + NO_DECISION
    assert "vsdd decide" not in _story_way_out(
        root, CYCLE, FIX, opens=False)
    answered, out, aerr = run_vsdd(root, "decide", "blocked.feature",
                                   "descope", "--json",
                                   environ={"HOME": str(root.parent)})
    assert answered == 0, (out, aerr)
    assert _story_way_out(root, CYCLE, FIX, opens=False) == NO_DECISION


def test_the_frame_roads_answer_on_a_real_hotfix_cycle(tmp_path):
    """(ORCH-2358, the measure's road) on the real hotfix cycle the
    critical request opens — the world of
    tests/unit/test_co_final_product_41_round.py, the kept play's cell F —
    the two lines say the frame's roads in words and each step the cell
    types, typed as printed, answers: the frame's run (the feature survey
    that opened the cycle, which builds the story's unit), the person's
    descope of ``blocked.feature``, and the next feature survey, which
    takes the story out and, where none is kept or merged, closes the
    cycle with no release. The lines are compared with the words, written
    here, never with the product's own constant or function. Red on the
    mark ``since`` before the third pass: with the decision of the frame
    open the line named a command."""
    from tests.unit import survey_build_project as sbp
    from tests.unit import survey_upkeep_project as sup
    from tests.unit import test_co_final_product_41_round as r41
    from vsdd.state.cycles import closure_read, cycle_read, cycle_write
    from vsdd.state.preconditions import _open_story_clause
    from vsdd.state.surveys.verify import _story_way_out

    root = sup.make(tmp_path)
    code, out, err = r41._critical(root, "the sign endpoint leaks memory")
    assert code == 0, (out, err)
    hot = str(json.loads(out)["cycle"])
    sbp.admit(root, hot, "S-9.01")

    # the route the build road reads, written as the round 41 writes it,
    # before the first read (co-final-product-492-r4): the one form prints
    # on the routes the feature survey acts on
    record = dict(cycle_read(root, hot) or {})
    record["route"] = "hotfix"
    cycle_write(root, record)

    # the line's words on the real hotfix cycle while no decision of the
    # frame stands open: no command named, no story run, no verify step
    line = _story_way_out(root, hot, "S-9.01", opens=False)
    assert line == NO_DECISION, line
    assert "vsdd decide" not in line, line
    assert "/vsdd-factory:story" not in line, line
    clause = ("story S-9.01 is admitted to the cycle and neither delivered "
              "nor descoped: ")
    assert _open_story_clause(root, hot, "S-9.01") == clause + NO_DECISION

    # the frame's run, typed, answers: the build road hands the story's
    # unit
    code, out, err = r41._resume(root, "the sign endpoint leaks memory")
    assert code == 0, (out, err)
    assert "S-9.01" in out, out

    # the frame's decision opened the way the landed tests open it (the
    # frame's own runs open none here — the kept play's cell F record)
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(root, cycle=hot, kind="blocked", unit="feature",
                       detail=dict(r41.BLOCK_DETAIL), run="")

    # the line is the one form while the decision stands open, no command
    # named, and the descope, typed by the standing decision's own id,
    # answers
    line = _story_way_out(root, hot, "S-9.01", opens=False)
    assert line == NO_DECISION, line
    assert "vsdd decide" not in line, line
    assert _open_story_clause(root, hot, "S-9.01") == clause + NO_DECISION
    answered, out, aerr = run_vsdd(root, "decide", "blocked.feature",
                                   "descope", "--json",
                                   environ={"HOME": str(root.parent)})
    assert answered == 0, (out, aerr)

    # the next feature survey takes the story out and closes the cycle
    # with no release, where none is kept or merged
    code, out, err = r41._resume(root, "the sign endpoint leaks memory")
    assert code == 1, (out, err)
    body = json.loads(out)
    assert "descoped" in str(body.get("error", "")), body
    assert "the cycle is closed with no release" \
        in str(body.get("error", "")), body
    record = cycle_read(root, hot) or {}
    assert record.get("closed"), record
    assert record.get("version", "") == "", record
    closure = closure_read(root, hot, "story", "S-9.01") or {}
    assert closure.get("descoped") == f"blocked.feature@{hot}", closure


def test_the_spec_gap_cell_types_the_gap_descope(tmp_path):
    """(co-final-product-492-r2, (P1) i, cell (b); the name brought level
    by the third pass: no line names that descope any more) where the
    frame's own gap ``spec-gap.feature`` stands open on the real hotfix
    cycle, the lines say the one form and name no command, and the cell
    types the person's descope by that decision's own id: the next feature
    survey takes the story out and, where none is kept or merged, closes
    the cycle with no release. Red on the mark ``since`` before the third
    pass: the line named ``vsdd decide spec-gap.feature descope`` there."""
    from tests.unit import survey_build_project as sbp
    from tests.unit import survey_upkeep_project as sup
    from tests.unit import test_co_final_product_41_round as r41
    from tests.unit import test_co_final_product_441_round as r441
    from vsdd.state.cycles import closure_read, cycle_read, cycle_write
    from vsdd.state.preconditions import _open_story_clause
    from vsdd.state.surveys.verify import _story_way_out

    root = sup.make(tmp_path)
    code, out, err = r41._critical(root, "the sign endpoint leaks memory")
    assert code == 0, (out, err)
    hot = str(json.loads(out)["cycle"])
    sbp.admit(root, hot, "S-9.01")
    record = dict(cycle_read(root, hot) or {})
    record["route"] = "hotfix"
    cycle_write(root, record)
    code, out, err = r41._resume(root, "the sign endpoint leaks memory")
    assert code == 0, (out, err)

    # the frame's own gap decision, laid as the round 441 lays it
    r441._gap(root, hot)

    line = _story_way_out(root, hot, "S-9.01", opens=False)
    assert line == NO_DECISION, line
    assert "vsdd decide" not in line, line
    assert "/vsdd-factory:story" not in line, line
    # the verify-ready refusal's clause is the one form too
    # (co-final-product-492-C1-1, the levelling: the clause is the line
    # the finding's reproduction read)
    clause = _open_story_clause(root, hot, "S-9.01")
    assert clause == ("story S-9.01 is admitted to the cycle and neither"
                      " delivered nor descoped: " + NO_DECISION), clause
    assert "vsdd decide" not in clause, clause
    answered, out, aerr = run_vsdd(root, "decide", "spec-gap.feature",
                                   "descope", "--json",
                                   environ={"HOME": str(root.parent)})
    assert answered == 0, (out, aerr)
    code, out, err = r41._resume(root, "the sign endpoint leaks memory")
    assert code == 1, (out, err)
    body = json.loads(out)
    assert "descoped" in str(body.get("error", "")), body
    assert "the cycle is closed with no release" \
        in str(body.get("error", "")), body
    record = cycle_read(root, hot) or {}
    assert record.get("closed"), record
    assert record.get("version", "") == "", record
    closure = closure_read(root, hot, "story", "S-9.01") or {}
    assert closure.get("descoped") == f"spec-gap.feature@{hot}", closure


def test_the_cell_without_a_frame_decision_names_no_command(tmp_path):
    """(co-final-product-492-r2, (P1) ii, cell (c)) where no decision of
    the frame stands open on the real hotfix cycle — the commonest state —
    the line names no ``vsdd decide`` command at all, and nothing is
    typed: the mark's line named ``vsdd decide blocked.feature descope``
    there, and typed as printed that command answered exit 1 ``unknown``.
    Red on the mark: the line named the one command in every state."""
    from tests.unit import survey_build_project as sbp
    from tests.unit import survey_upkeep_project as sup
    from tests.unit import test_co_final_product_41_round as r41
    from vsdd.state.cycles import cycle_read, cycle_write
    from vsdd.state.preconditions import _open_story_clause
    from vsdd.state.surveys.verify import _story_way_out

    root = sup.make(tmp_path)
    code, out, err = r41._critical(root, "the sign endpoint leaks memory")
    assert code == 0, (out, err)
    hot = str(json.loads(out)["cycle"])
    sbp.admit(root, hot, "S-9.01")

    # the route the build road reads, written as the round 41 writes it,
    # before the first read (co-final-product-492-r4): the one form prints
    # on the routes the feature survey acts on
    record = dict(cycle_read(root, hot) or {})
    record["route"] = "hotfix"
    cycle_write(root, record)

    line = _story_way_out(root, hot, "S-9.01", opens=False)
    assert line == NO_DECISION, line
    assert "vsdd decide" not in line, line
    clause = ("story S-9.01 is admitted to the cycle and neither delivered "
              "nor descoped: ")
    assert _open_story_clause(root, hot, "S-9.01") == clause + NO_DECISION


def test_the_gate_line_holds_three_open_stories_under_the_cap(
        tmp_path, monkeypatch):
    """(co-final-product-492-r2, (P2)) on the hotfix kind the release
    gate's refusal lists the open stories first and says the sentence once
    behind them: with one, two and three open stories the failure line
    holds every story's id and its last words ``then measure again`` under
    the 400-character cap, and equals ``error``; the release frame's close
    prints one line a story, whole. Red on the mark: the sentence stood
    once a story and the cap cut the line's end from two stories on."""
    from tests.unit._repo import set_keys
    from vsdd.gates import gate_release as GR
    from vsdd.state.runs import run_open
    from vsdd.state.surveys import release as release_frame

    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    r299._write_fix_story(root, story="S-9.03")
    r299._write_fix_story(root, story="S-9.04")
    r418._flip_kind(root, "hotfix")
    # the one form prints on the routes the feature survey acts on, so this
    # world's record, whose builders leave the route `standard`, is flipped
    # to `hotfix` by the landed builder before the first read
    # (co-final-product-492-r4)
    r418._flip_route(root, "hotfix")

    set_keys(root, "commands", test_report="junit:build/junit.xml")
    live = run_open(root, workflow="verify", cycle=CYCLE, session="sess-492",
                    subject="", request="").get("id", "")

    def whole_line(limit: str) -> str:
        return (GATE_HEAD + "story S-9.02, story S-9.03, story S-9.04"
                f"; {limit}, then measure again")

    answer = GR.measure(root, "", live, wait=120, retry="")
    assert answer.get("failures") == [whole_line(NO_DECISION)], answer
    assert answer.get("error") == whole_line(NO_DECISION), answer
    assert len(whole_line(NO_DECISION)) <= 400, whole_line(NO_DECISION)

    ctx = SimpleNamespace(root=root, cycle=CYCLE, errors=[], hold=[])
    assert release_frame.close_rule(ctx) is False, ctx.errors
    assert [one for one in ctx.errors
            if "is admitted to the cycle" in one] == [
        f"story S-9.0{one} is admitted to the cycle and neither delivered"
        f" nor descoped: {NO_DECISION} before the cycle is closed"
        for one in (2, 3, 4)], ctx.errors

    # the frame's own gap open: the line still whole, the one form
    from tests.unit import test_co_final_product_441_round as r441

    r441._gap(root, CYCLE)
    answer = GR.measure(root, "", live, wait=120, retry="")
    assert answer.get("failures") == [whole_line(NO_DECISION)], answer
    assert answer.get("error") == whole_line(NO_DECISION), answer
    assert len(whole_line(NO_DECISION)) <= 400, whole_line(NO_DECISION)

    # the release frame's close there, one line a story, whole
    # (co-final-product-492-C1-2, the levelling: the round's own builders
    # reach the close in this same world)
    ctx = SimpleNamespace(root=root, cycle=CYCLE, errors=[], hold=[])
    assert release_frame.close_rule(ctx) is False, ctx.errors
    assert [one for one in ctx.errors
            if "is admitted to the cycle" in one] == [
        f"story S-9.0{one} is admitted to the cycle and neither delivered"
        f" nor descoped: {NO_DECISION} before the cycle is closed"
        for one in (2, 3, 4)], ctx.errors


def test_the_gate_line_holds_two_open_stories_under_the_cap(
        tmp_path, monkeypatch):
    """(co-final-product-492-C1-2, the levelling of the round's narrow
    second pass; (P2)) the count of two: on the hotfix kind, with two open
    stories — the builders of the three-story cell with one story fewer —
    the release gate's refusal names both stories' ids, says the sentence
    once behind them, ends in ``then measure again`` and stands whole
    under the 400-character cap; ``failures`` holds the one line and
    ``error`` equals it. Red under the row
    the-gate-says-the-sentence-once-a-story: with the sentence said once a
    story the cap cuts the line's end."""
    from tests.unit._repo import set_keys
    from vsdd.gates import gate_release as GR
    from vsdd.state.runs import run_open

    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    r299._write_fix_story(root, story="S-9.03")
    r418._flip_kind(root, "hotfix")
    # the one form prints on the routes the feature survey acts on, so this
    # world's record, whose builders leave the route `standard`, is flipped
    # to `hotfix` by the landed builder before the first read
    # (co-final-product-492-r4)
    r418._flip_route(root, "hotfix")

    set_keys(root, "commands", test_report="junit:build/junit.xml")
    live = run_open(root, workflow="verify", cycle=CYCLE, session="sess-492",
                    subject="", request="").get("id", "")

    answer = GR.measure(root, "", live, wait=120, retry="")
    failures = answer.get("failures") or []
    assert len(failures) == 1, answer
    said = failures[0]
    assert "story S-9.02" in said and "story S-9.03" in said, said
    assert said.count(NO_DECISION) == 1, said
    assert said.endswith(", then measure again"), said
    assert len(said) <= 400, said
    assert said == (GATE_HEAD + "story S-9.02, story S-9.03; " + NO_DECISION
                    + ", then measure again"), said
    assert answer.get("error") == said, answer


def test_the_home_answers_the_form_when_a_record_does_not_parse(
        tmp_path, monkeypatch):
    """(co-final-product-492-r3, (W3); the record's shape since the
    fourth pass) the sentence's home reads no store: with the store's
    reader of decisions made to raise the store's fault for a record that
    does not parse — ONE STUBBED CELL, IN PROCESS AND NO WORLD, admitted
    by the orchestrating session's word, laid by monkeypatch as the
    round's own helpers lay a fault — the cell hands the sentence's home
    a hotfix record whose route is ``hotfix`` (co-final-product-492-r4:
    the home takes the cycle's record and nothing else), catches whatever
    the call raises and asserts the one form word for word, so that it is
    red by an assertion and never by a raise. No record is damaged and no
    builder is written. The world of an unreadable decision record on a
    hotfix kind is built by no test, and the gate's answer there is held
    by the syntax trees. Red on the mark ``since`` under the row
    the-home-names-the-open-decisions-command: the read of the frame's
    decision and the command stood in the home there."""
    from vsdd.state import decisions
    from vsdd.state.store import StoreCorrupt
    from vsdd.state.surveys.verify import _hotfix_limit

    def unreadable(project, id):
        raise StoreCorrupt("corrupt", f"{id}: does not parse: the cell's"
                           " own fault, laid by monkeypatch")

    monkeypatch.setattr(decisions, "decision_read", unreadable)
    try:
        line = _hotfix_limit({"kind": "hotfix", "route": "hotfix"})
    except Exception as fault:  # the cell's own catch: red by assertion
        line = f"raised: {fault}"
    assert line == NO_DECISION, line
    assert "vsdd decide" not in line, line


def test_the_state_prints_the_bases_sentence_off_the_fast_routes(
        tmp_path, monkeypatch):
    """(co-final-product-492-r4, (P5) T2) THE STATE THE UNIT'S SECOND
    INDEPENDENT LOOK FOUND, in world F as its builders leave it: the kind
    flipped to hotfix and no route flipped — the cell asserts first that
    the cycle's record reads the route ``standard`` — with one, two and
    three open stories each of the four surfaces prints the base's
    sentence word for word and names no ``vsdd decide``: the story's way
    out; the clause and the verify-ready refusal; the gate's line, whole
    (210, 224 and 238 characters, every story's id and its end ``then
    measure again``, ``failures`` one line equal to ``error``); the
    release frame's close's lines, one a story. Red on the mark
    ``since``: the product printed the one form there, whose words are
    untrue on the route ``standard``."""
    from tests.unit._repo import set_keys
    from vsdd.gates import gate_release as GR
    from vsdd.state.cycles import cycle_read
    from vsdd.state.preconditions import _open_story_clause
    from vsdd.state.runs import run_open
    from vsdd.state.surveys import release as release_frame
    from vsdd.state.surveys.verify import _story_way_out

    clause = (f"story {FIX} is admitted to the cycle and neither delivered "
              "nor descoped: ")
    for count in (1, 2, 3):
        world = tmp_path / f"n{count}"
        world.mkdir()
        root = r299._prepare(world, monkeypatch)
        r299._ended_verify_run(root)
        r299._write_fix_story(root)
        for one in ("S-9.03", "S-9.04")[:count - 1]:
            r299._write_fix_story(root, story=one)
        r418._flip_kind(root, "hotfix")
        stories = ("S-9.02", "S-9.03", "S-9.04")[:count]

        record = cycle_read(root, CYCLE) or {}
        assert record.get("kind") == "hotfix", record
        assert str(record.get("route", "")) == "standard", record

        assert _story_way_out(root, CYCLE, FIX, opens=False) == NO_STEP
        assert "vsdd decide" not in _story_way_out(
            root, CYCLE, FIX, opens=False)
        assert _open_story_clause(root, CYCLE, FIX) == clause + NO_STEP

        code, survey, err = r299._survey(root)
        assert code == 1, (code, survey, err)
        refusal = str(survey.get("error", ""))
        assert refusal.startswith("verify_ready: "), (code, survey, err)
        assert clause + NO_STEP in refusal, refusal
        assert "vsdd decide" not in refusal, refusal

        set_keys(root, "commands", test_report="junit:build/junit.xml")
        live = run_open(root, workflow="verify", cycle=CYCLE,
                        session="sess-492", subject="",
                        request="").get("id", "")
        answer = GR.measure(root, "", live, wait=120, retry="")
        gate_line = (GATE_HEAD
                     + ", ".join(f"story {one}" for one in stories)
                     + f"; {NO_STEP}, then measure again")
        assert answer.get("failures") == [gate_line], answer
        assert answer.get("error") == gate_line, answer
        assert len(gate_line) <= 400, gate_line

        ctx = SimpleNamespace(root=root, cycle=CYCLE, errors=[], hold=[])
        assert release_frame.close_rule(ctx) is False, ctx.errors
        assert [one for one in ctx.errors
                if "is admitted to the cycle" in one] == [
            f"story {one} is admitted to the cycle and neither delivered"
            f" nor descoped: {NO_STEP} before the cycle is closed"
            for one in stories], ctx.errors


def test_the_products_own_route_command_reaches_the_state(tmp_path):
    """(co-final-product-492-r4, (P5) T3; the one admitted cell of the
    ruling) in world H, the real hotfix cycle, the route written
    ``hotfix`` and the story's unit handed by the first resume, the route
    is derived again by the product's own command as the plan gate's line
    names it, `vsdd feature route --run <run> --delta-file <path>`, typed
    through the real launcher with the caller marker of the architect as
    the landed tests write it and an analysis that adds a contract: the
    command answers 0, the cycle's record reads the route ``standard``,
    and the story's way out and the verify-ready clause print the base's
    sentence word for word and name no ``vsdd decide``. Then
    ``blocked.feature`` opened as the round's second test opens it, the
    person's descope typed as that test types it answers 0, and the next
    feature survey typed as ``_resume`` types it: the cycle stands open
    and the story's closure is not descoped — the descope is read by
    nobody on this route. Red on the mark ``since``: the product printed
    the one form in this state."""
    from tests.unit import survey_build_project as sbp
    from tests.unit import survey_upkeep_project as sup
    from tests.unit import test_co_final_product_41_round as r41
    from tests.unit import test_fix_fast_route_story_contracts as contracts
    from vsdd.state.cycles import closure_read, cycle_read, cycle_write
    from vsdd.state.preconditions import _open_story_clause
    from vsdd.state.runs import runs_list
    from vsdd.state.surveys.verify import _story_way_out

    root = sup.make(tmp_path)
    code, out, err = r41._critical(root, "the sign endpoint leaks memory")
    assert code == 0, (out, err)
    hot = str(json.loads(out)["cycle"])
    sbp.admit(root, hot, "S-9.01")
    record = dict(cycle_read(root, hot) or {})
    record["route"] = "hotfix"
    cycle_write(root, record)
    code, out, err = r41._resume(root, "the sign endpoint leaks memory")
    assert code == 0, (out, err)
    assert "S-9.01" in out, out

    # the feature run that opened the cycle, read from the store
    runs = [one for one in runs_list(root, workflow="feature")
            if str(one.get("cycle", "")) == hot]
    assert runs, runs
    run = str(runs[0].get("id", ""))

    # the route derived again by the product's own command, through the
    # real launcher with the architect's caller marker, an analysis that
    # adds a contract (the landed form of the round 325's file)
    code, answer = contracts.launched_analysis(
        root, run, tmp_path / "deltas", contracts_added=["BC-1.01.010"])
    assert code == 0, answer
    record = cycle_read(root, hot) or {}
    assert str(record.get("route", "")) == "standard", record

    # the two surfaces print the base's sentence in this state
    line = _story_way_out(root, hot, "S-9.01", opens=False)
    assert line == NO_STEP, line
    assert "vsdd decide" not in line, line
    clause = ("story S-9.01 is admitted to the cycle and neither delivered "
              "nor descoped: ")
    assert _open_story_clause(root, hot, "S-9.01") == clause + NO_STEP

    # the frame's decision opened as the round's second test opens it; the
    # person's descope typed as that test types it answers 0, and the next
    # feature survey typed as _resume types it takes nothing out: the
    # cycle stands open and the story's closure is not descoped
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(root, cycle=hot, kind="blocked", unit="feature",
                       detail=dict(r41.BLOCK_DETAIL), run="")
    answered, out, aerr = run_vsdd(root, "decide", "blocked.feature",
                                   "descope", "--json",
                                   environ={"HOME": str(root.parent)})
    assert answered == 0, (out, aerr)
    code, out, err = r41._resume(root, "the sign endpoint leaks memory")
    assert code == 0, (out, err)
    record = cycle_read(root, hot) or {}
    assert not record.get("closed"), record
    closure = closure_read(root, hot, "story", "S-9.01") or {}
    assert not closure.get("descoped"), closure


def test_the_surveys_other_routes_print_the_one_form(tmp_path, monkeypatch):
    """(co-final-product-492-r4, (P5) T5) the feature survey's two other
    routes in world F: with the landed flip of the route to ``bugfix`` and
    to ``trivial`` under the hotfix kind the story's way out and the
    verify-ready clause print the one form word for word."""
    from vsdd.state.preconditions import _open_story_clause
    from vsdd.state.surveys.verify import _story_way_out

    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    r418._flip_kind(root, "hotfix")
    clause = (f"story {FIX} is admitted to the cycle and neither delivered "
              "nor descoped: ")
    for route in ("bugfix", "trivial"):
        r418._flip_route(root, route)
        assert _story_way_out(root, CYCLE, FIX, opens=False) == NO_DECISION
        assert _open_story_clause(root, CYCLE, FIX) == clause + NO_DECISION


def test_the_home_answers_by_the_records_route():
    """(co-final-product-492-r4, (P5) T4) the sentence's home at the
    function: handed a record whose route is ``trivial``, ``bugfix`` or
    ``hotfix`` it answers the one form; handed ``standard``, the empty
    text, no route key at all, or a value that is no text of the three
    routes, it answers the base's sentence — the direction is one: where
    the home cannot tell, the base's words. The cell catches whatever the
    call raises, as the stubbed cell does: red by an assertion and never
    by a raise. Red on the mark ``since``: the home took two arguments
    and answered the one form whatever the record's route."""
    from vsdd.state.surveys.verify import _hotfix_limit

    def line_of(record):
        try:
            return _hotfix_limit(record)
        except Exception as fault:  # the cell's own catch: red by assertion
            return f"raised: {fault}"

    for route in ("trivial", "bugfix", "hotfix"):
        assert line_of({"kind": "hotfix", "route": route}) == NO_DECISION
    for route in ("standard", "", None, 7, ["hotfix"], "HOTFIX", "hotfix "):
        assert line_of({"kind": "hotfix", "route": route}) == NO_STEP
    assert line_of({"kind": "hotfix"}) == NO_STEP
    assert line_of({}) == NO_STEP
