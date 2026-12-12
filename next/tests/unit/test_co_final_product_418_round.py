"""co-final-product-418: the close-out's last round of the verify frame.

The fast routes' verify refusal names the story and the step that works
there (ORCH-1695, ruled way (a), words); on the fast routes the way-out
line names the story's own run (ORCH-1834); and the line for a settled
decision says what the verification's first step does
(co-final-product-299-r2-C1-2). The second pass of the round: where no
step works — a settled decision on a fast route, a hotfix kind — no line
names one, and the differential over the cycles and the decision states
types every named step through the real command. The third pass
(co-final-product-418-C2-1, C2-2, ruled by the orchestrating session's
Q1 to Q3): the story's own run takes a story out whose blocking decision
is stored rejected, so the settled cell's line on a fast route names that
run and what its first step does; with a decision of the story standing
open the refusal names that decision's own commands and no story run; and
on a hotfix kind the line offered no descope, whose close the measure of
tests/unit/test_co_final_product_428_round.py played — since ORCH-2358's
cure (co-final-product-492, its fourth pass co-final-product-492-r4) the
lines name the frame's two roads only while the cycle's route is
``trivial``, ``bugfix`` or ``hotfix``; this file's hotfix cells flip the
kind alone, stand on the route ``standard`` and hold the base's sentence
there (``the hotfix cycle is not built yet, and no step of it takes the
story out; the story stands where it is``). The r3 entry's
cells — the close reading the story's blocking decision alone
(co-final-product-299-r3-C2-1) — are measured in
tests/unit/test_co_final_product_299_round.py, the file the rider names.
The reds of these product lines are held by
next/tests/unit/co_final_product_418_breaks.json; the landed cells of the
round beside this one, whose lines moved with it, are held by
next/tests/unit/co_final_product_299_breaks.json.
"""

from __future__ import annotations

from types import SimpleNamespace

from tests.unit import test_co_final_product_299_round as r299

CYCLE = r299.CYCLE
FIX = r299.FIX


def _flip_route(root, route: str) -> None:
    """The cycle's route, as ``vsdd feature route`` writes it: the row's
    else-clause of the verify-ready precondition reads it from the cycle
    record."""
    from vsdd.state.cycles import cycle_read, cycle_write

    record = cycle_read(root, CYCLE) or {}
    record["route"] = route
    cycle_write(root, record)


def _flip_kind(root, kind: str) -> None:
    """The cycle's kind, as the cycle record carries it: the fast routes'
    clause and the way-out helper read the kinds ``maintenance`` and
    ``hotfix`` beside the routes."""
    from vsdd.state.cycles import cycle_read, cycle_write

    record = cycle_read(root, CYCLE) or {}
    record["kind"] = kind
    cycle_write(root, record)


_SHAPES = (
    ("bugfix", lambda root: _flip_route(root, "bugfix")),
    ("trivial", lambda root: _flip_route(root, "trivial")),
    ("maintenance", lambda root: _flip_kind(root, "maintenance")),
    ("hotfix", lambda root: _flip_kind(root, "hotfix")),
)

SETTLED_RUN_LINE = (f"run /vsdd-factory:story {FIX}: its first step takes"
                    " the story out")
# The hotfix kind's sentence on this file's hotfix cells — every one of
# them stands in the flipped world whose record holds the route
# `standard`, where the product prints the base's sentence again since the
# round's fourth pass (co-final-product-492-r4): the one form prints only
# on the routes the feature survey acts on (`trivial`, `bugfix`,
# `hotfix`); the sentence names no ``vsdd decide`` command and no decision
# id
HOTFIX_LIMIT = ("the hotfix cycle is not built yet, and no step of it"
                " takes the story out; the story stands where it is")


def _story_survey(root):
    """One ``vsdd survey story --subject S-9.02`` through the dispatcher."""
    from tests.unit import survey_build_project as sbp

    code, out, err = sbp.vsdd(root, "survey", "story", "--subject", FIX,
                              "--json")
    import json

    return code, (json.loads(out) if out.strip() else {}), err


# ----------------------------------------------- ORCH-1695 and ORCH-1834


def test_the_fast_route_refusal_names_the_story_and_its_run(tmp_path,
                                                            monkeypatch):
    """(ORCH-1695, ruled way (a), words) on a bugfix route an undelivered
    fix story stops the verify survey at its first row, and the refusal
    names the story and the step that works there — the story's own run;
    with a decision of the story standing open, the decision's own descope
    is named by its id. Red before the round: the refusal named no story
    and no step."""
    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    _flip_route(root, "bugfix")

    code, survey, err = r299._survey(root)
    assert code == 1, (code, survey, err)
    line = str(survey.get("error", ""))
    assert line.startswith("verify_ready: "), (code, survey, err)
    assert "story S-9.02 is admitted to the cycle and neither delivered" \
        in line, line
    assert "run /vsdd-factory:story S-9.02" in line, line

    # a decision of the story standing open: its own descope is named
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle=CYCLE, kind="blocked", unit=FIX,
        detail={"id": f"blocked.{FIX}", "reason": "stuck",
                "summary": f"story {FIX} stands undelivered",
                "detail": f"story {FIX} is admitted to the cycle and"
                          " neither delivered nor descoped"},
        run="",
    )
    code2, survey2, err2 = r299._survey(root)
    assert code2 == 1, (code2, survey2, err2)
    line2 = str(survey2.get("error", ""))
    # (Q2, co-final-product-418-C2-1): with a decision of the story open
    # the refusal names that decision's own commands and no story run,
    # which waits on the decision — the descope typed, the story's own run
    # takes the story out by the taking-out rule
    assert "descope it (vsdd decide blocked.S-9.02 descope)" in line2, line2
    assert "/vsdd-factory:story" not in line2, line2


def test_the_fast_routes_line_names_the_storys_own_run(tmp_path, monkeypatch):
    """(ORCH-1834) on a fast route the way-out line names the story's own
    run and not the verify step, whose survey is refused there; through the
    release frame's close, the gate's own composer, the refusal says
    ``run /vsdd-factory:story S-9.02`` and no verify step. Red before the
    round: the line named ``run /vsdd-factory:verify``, a step the product
    then refuses."""
    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    _flip_route(root, "bugfix")
    from vsdd.state.cycles import closure_update
    from vsdd.state.surveys import release as release_frame
    from vsdd.state.surveys.verify import _story_way_out

    line = _story_way_out(root, CYCLE, FIX, opens=False)
    assert line == "run /vsdd-factory:story S-9.02", line

    closure_update(root, CYCLE, "release", "",
                   lambda record: record.update({"version": "0.1.0",
                                                 "tag": "v0.1.0"}))
    ctx = SimpleNamespace(root=root, cycle=CYCLE, errors=[], hold=[])
    assert release_frame.close_rule(ctx) is False, ctx.errors
    lines = [one for one in ctx.errors
             if "story S-9.02 is admitted to the cycle" in one]
    assert len(lines) == 1, ctx.errors
    assert "run /vsdd-factory:story S-9.02" in lines[0], lines
    assert "/vsdd-factory:verify" not in lines[0], lines


# --------------------------------- co-final-product-299-r2-C1-2: the lines


def test_the_settled_lines_say_what_the_first_step_does(tmp_path, monkeypatch):
    """(r2-C1-2, 3a) in a standard cycle, where the story's blocking
    decision is settled — a ``descope`` typed on the blocked decision, or a
    merge decision settled ``reject`` — the way-out line says what the
    step does, ``run /vsdd-factory:verify: its first step takes the story
    out``; where no decision of the story stands, the line is the close's
    own, byte for byte the landed cell's."""
    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    from vsdd.state.surveys.verify import _story_way_out

    # a blocked decision settled `descope` by the person's own command
    r299._settle_blocked_descope(root)
    line = _story_way_out(root, CYCLE, FIX, opens=False)
    assert line == "run /vsdd-factory:verify: its first step takes the" \
        " story out", line

    # a merge decision settled `reject`, the closure's pointer naming it
    from tests.unit.story_ready import run_vsdd
    from vsdd.state.cycles import closure_update
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle=CYCLE, kind="merge", unit=FIX,
        detail={"id": f"merge.{FIX}",
                "summary": f"story {FIX} awaits its merge",
                "detail": f"story {FIX}'s pull request awaits its merge"},
        run="",
    )
    rejected, out, err = run_vsdd(root, "decide", f"merge.{FIX}", "reject",
                                  "--json", environ={"HOME": str(root.parent)})
    assert rejected == 0, (out, err)
    closure_update(root, CYCLE, "story", FIX,
                   lambda record: record.update({"decision": f"merge.{FIX}"}))
    line2 = _story_way_out(root, CYCLE, FIX, opens=False)
    assert line2 == "run /vsdd-factory:verify: its first step takes the" \
        " story out", line2

    # no decision of the story stands: the close's own line, as landed
    root2 = r299._prepare(tmp_path / "fresh", monkeypatch)
    line3 = _story_way_out(root2, CYCLE, FIX, opens=False)
    assert line3 == "run /vsdd-factory:verify: its close asks you about" \
        " the story", line3


# ------------------------------------- ORCH-1834 and ORCH-1695: the cells


def test_every_named_step_answers(tmp_path, monkeypatch):
    """(ORCH-1834, ORCH-1695: the differential) over the cycles — the
    bugfix route, the trivial route, the maintenance kind, the hotfix kind
    — and the decision states — none, open, settled ``rejected``: where no
    decision stands the clause names the story's own run, typed, which
    opens; with a decision open the clause names that decision's own
    descope and no story run (Q2), whose survey answers the designed wait
    (D6, exit 1 ``waits on decision blocked.S-9.02``); with the decision
    settled ``descope`` the clause and the way-out name the story's own
    run on a fast route, typed, which takes the story out and answers the
    taking-out, the closure's ``descoped`` naming the decision and the
    release close passing (T1, T5); and on a hotfix kind every line of
    every state says the limit in plain words, naming no step and offering
    no descope (Q3), the gate's whole line and the release frame's close's
    whole line among them (T4): the hotfix shape flips the kind alone, so
    its cells stand on the route ``standard`` and hold the base's sentence
    (``the hotfix cycle is not built yet, and no step of it takes the
    story out; the story stands where it is``); since
    co-final-product-492-r4 (ORCH-2358) the frame's two roads — the
    feature survey that builds the story's unit and the frame's descope
    with the next feature survey behind it — print only while the cycle's
    route is ``trivial``, ``bugfix`` or ``hotfix``, which the cells of
    tests/unit/test_co_final_product_492_round.py hold. Red before the
    second round: the settled and the hotfix cells named the story's own
    run, whose survey refuses there (exit 1 ``was descoped``, exit 2 ``a
    hotfix cycle is not built yet``); red before the third: the open cell
    named the run beside the descope, and the settled cell named no
    step."""
    for name, flip in _SHAPES:
        root = r299._prepare(tmp_path / name, monkeypatch)
        r299._ended_verify_run(root)
        r299._write_fix_story(root)
        flip(root)

        # -- no decision stands
        code, survey, err = r299._survey(root)
        assert code == 1, (name, code, survey, err)
        line = str(survey.get("error", ""))
        assert "verify_ready: " in line, (name, line)
        if name == "hotfix":
            assert "run /vsdd-factory:story" not in line, line
            assert "/vsdd-factory:verify" not in line, line
            assert HOTFIX_LIMIT in line, line
        else:
            assert "run /vsdd-factory:story S-9.02" in line, (name, line)
            scode, sbody, serr = _story_survey(root)
            assert scode == 0, (name, scode, sbody, serr)
        from vsdd.state.surveys.verify import _story_way_out

        way = _story_way_out(root, CYCLE, FIX, opens=False)
        assert way == (HOTFIX_LIMIT if name == "hotfix"
                       else "run /vsdd-factory:story S-9.02"), (name, way)

        # -- the story's blocked decision stands open
        from vsdd.state.surveys.packet import open_unit_decision

        open_unit_decision(
            root, cycle=CYCLE, kind="blocked", unit=FIX,
            detail={"id": f"blocked.{FIX}", "reason": "stuck",
                    "summary": f"story {FIX} stands undelivered",
                    "detail": f"story {FIX} is admitted to the cycle and"
                              " neither delivered nor descoped"},
            run="",
        )
        code, survey, err = r299._survey(root)
        assert code == 1, (name, code, survey, err)
        line = str(survey.get("error", ""))
        # (Q2) the decision's own commands and no story run; on a hotfix
        # kind the clause says the limit and names no ``vsdd decide``
        # command (co-final-product-492-r3; Q3; ORCH-2358)
        if name == "hotfix":
            assert HOTFIX_LIMIT in line, (name, line)
            assert "vsdd decide" not in line, (name, line)
        else:
            assert "descope it (vsdd decide blocked.S-9.02 descope)" in line, \
                (name, line)
        assert "/vsdd-factory:story" not in line, (name, line)
        # the story run answers the designed wait (D6): its stop names the
        # decision and the settle line
        if name != "hotfix":
            scode, sbody, serr = _story_survey(root)
            assert scode == 1, (name, scode, sbody, serr)
            assert f"story {FIX} waits on decision blocked.{FIX}" \
                in str(sbody.get("error", "")), sbody
        else:
            # (co-final-product-418-C2-2, T4) the open cell's whole gate
            # line and whole release-close line: the limit, no commands,
            # no descope offered
            gate_line, close_line = _hotfix_whole_lines(root)
            assert gate_line == (
                "the cycle holds a story unit admitted and neither delivered"
                f" nor descoped: story {FIX}; {HOTFIX_LIMIT}, then measure"
                " again"), gate_line
            assert close_line == (
                f"story {FIX} is admitted to the cycle and neither delivered"
                f" nor descoped: {HOTFIX_LIMIT} before the cycle is closed"
            ), close_line
        # the command the line names, typed as printed, exits 0 — and is
        # the way into the settled cell
        from tests.unit.story_ready import run_vsdd

        answered, out, aerr = run_vsdd(root, "decide", f"blocked.{FIX}",
                                       "descope", "--json",
                                       environ={"HOME": str(root.parent)})
        assert answered == 0, (name, out, aerr)

        # -- the decision settled `descope`: on a fast route the story's
        # own run takes the story out (T1); on a hotfix kind every line
        # names nothing and offers nothing (Q3), the gate's whole line and
        # the release frame's close's whole line among them (T4)
        code, survey, err = r299._survey(root)
        assert code == 1, (name, code, survey, err)
        line = str(survey.get("error", ""))
        assert "verify_ready: " in line, (name, line)
        if name == "hotfix":
            assert line.endswith(HOTFIX_LIMIT), (name, line)
            assert "vsdd decide" not in line, (name, line)
            assert "/vsdd-factory:story" not in line, (name, line)
            way = _story_way_out(root, CYCLE, FIX, opens=False)
            assert way == HOTFIX_LIMIT, (name, way)
            gate_line, close_line = _hotfix_whole_lines(root)
            assert gate_line == (
                "the cycle holds a story unit admitted and neither delivered"
                f" nor descoped: story {FIX}; {HOTFIX_LIMIT}, then measure"
                " again"), gate_line
            assert close_line == (
                f"story {FIX} is admitted to the cycle and neither delivered"
                f" nor descoped: {HOTFIX_LIMIT} before the cycle is closed"
            ), close_line
            scode, sbody, serr = _story_survey(root)
            # the hotfix refusal stands before the waits row: the run no
            # line may name answers on a hotfix kind
            assert scode == 2, (name, scode, sbody, serr)
        else:
            assert SETTLED_RUN_LINE in line, (name, line)
            assert "/vsdd-factory:verify" not in line, (name, line)
            scode, sbody, serr = _story_survey(root)
            assert scode == 1, (name, scode, sbody, serr)
            assert f"story {FIX} was descoped by decision " \
                f"blocked.{FIX}" in str(sbody.get("error", "")), (name, sbody)
            # `descoped` written, and the release close passing (T5)
            from vsdd.state.cycles import closure_read, closure_update
            from vsdd.state.surveys import release as release_frame

            closure = closure_read(root, CYCLE, "story", FIX) or {}
            assert closure.get("descoped") == f"blocked.{FIX}@{CYCLE}", closure
            ctx = SimpleNamespace(root=root, cycle=CYCLE, errors=[], hold=[])
            assert release_frame.close_rule(ctx) is False, ctx.errors
            assert not [one for one in ctx.errors
                        if "story S-9.02 is admitted to the cycle" in one], \
                ctx.errors
            closure_update(root, CYCLE, "release", "",
                           lambda record: record.update({
                               "version": "0.1.0", "tag": "v0.1.0"}))
            ctx = SimpleNamespace(root=root, cycle=CYCLE, errors=[], hold=[])
            assert release_frame.close_rule(ctx) is True, ctx.errors
        retried, rout, rerr = run_vsdd(root, "decide", f"blocked.{FIX}",
                                       "retry", "--json",
                                       environ={"HOME": str(root.parent)})
        assert retried == 1, (name, rout, rerr)  # nothing reopens the answer
        way = _story_way_out(root, CYCLE, FIX, opens=False)
        assert way == (HOTFIX_LIMIT if name == "hotfix"
                       else SETTLED_RUN_LINE), (name, way)


def _hotfix_whole_lines(root) -> tuple[str, str]:
    """The whole gate line and the whole release-close line of the hotfix
    cell, each read from the product that prints it (T4): the gate's
    measure driven through its one path, the close through its rule."""
    from tests.unit._repo import set_keys
    from vsdd.gates import gate_release as GR
    from vsdd.state.runs import run_open

    set_keys(root, "commands", test_report="junit:build/junit.xml")
    live = run_open(root, workflow="verify", cycle=CYCLE,
                    session="sess-428", subject="", request="").get("id", "")
    answer = GR.measure(root, "", live, wait=120, retry="")
    gate_line = " ".join(answer.get("failures") or [answer.get("error", "")])
    from vsdd.state.surveys import release as release_frame

    ctx = SimpleNamespace(root=root, cycle=CYCLE, errors=[], hold=[])
    assert release_frame.close_rule(ctx) is False, ctx.errors
    close_lines = [one for one in ctx.errors
                   if "story S-9.02 is admitted to the cycle" in one]
    assert len(close_lines) == 1, ctx.errors
    return gate_line, close_lines[0]


def test_the_open_merge_cell_names_no_descope_verb(tmp_path, monkeypatch):
    """(ORCH-1695, cell 3: the kind filter; Q2) on a bugfix route with the
    story's merge decision standing open, the refusal names that decision's
    own two verbs and no descope of the merge decision — typed as a descope
    the command answers ``bad_choice`` — and no story run, which waits on
    the decision. Red before the third round: the refusal offered the
    story's run beside no verb of the merge decision."""
    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    _flip_route(root, "bugfix")
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle=CYCLE, kind="merge", unit=FIX,
        detail={"id": f"merge.{FIX}",
                "summary": f"story {FIX} awaits its merge",
                "detail": f"story {FIX}'s pull request awaits its merge"},
        run="",
    )
    code, survey, err = r299._survey(root)
    assert code == 1, (code, survey, err)
    line = str(survey.get("error", ""))
    assert f"merge it (vsdd decide merge.{FIX} approve)" in line, line
    assert f"descope it (vsdd decide merge.{FIX} reject)" in line, line
    assert f"vsdd decide merge.{FIX} descope" not in line, line
    assert "/vsdd-factory:story" not in line, line
    # the story's own run answers the designed wait: its stop names the
    # open decision and the settle line (D6)
    scode, sbody, serr = _story_survey(root)
    assert scode == 1, (scode, sbody, serr)
    assert f"story {FIX} waits on decision merge.{FIX}" \
        in str(sbody.get("error", "")), sbody
