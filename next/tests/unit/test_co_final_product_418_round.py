"""co-final-product-418: the close-out's last round of the verify frame.

The fast routes' verify refusal names the story and the step that works
there (ORCH-1695, ruled way (a), words); on the fast routes the way-out
line names the story's own run (ORCH-1834); and the line for a settled
decision says what the verification's first step does
(co-final-product-299-r2-C1-2). The second pass of the round: where no
step works — a settled decision on a fast route, a hotfix kind — no line
names one, and the differential over the cycles and the decision states
types every named step through the real command. The r3 entry's cells —
the close reading the story's blocking decision alone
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

SETTLED_LIMIT = ("its decision blocked.S-9.02 is settled, and no step of"
                 " this cycle takes the story out")
HOTFIX_LIMIT = ("the hotfix cycle is not built yet, and no step of it"
                " takes the story out")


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
    assert "run /vsdd-factory:story S-9.02" in line2, line2
    assert "or descope it (vsdd decide blocked.S-9.02 descope)" in line2, line2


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
    — and the decision states — none, open, settled ``rejected`` — every
    step a line of the precondition or of the gate and the release frame's
    close names is typed through the real command and does not refuse; and
    where no step works — a settled decision on a fast route, a hotfix
    kind — the line names none and says so. Red before the round: the
    settled and the hotfix cells named the story's own run, whose survey
    refuses there (exit 1 ``was descoped``, exit 2 ``a hotfix cycle is not
    built yet``)."""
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
        assert "or descope it (vsdd decide blocked.S-9.02 descope)" in line, \
            (name, line)
        # the story run the open cell names answers the designed wait (D6):
        # its stop names the decision and the settle line
        if name != "hotfix":
            scode, sbody, serr = _story_survey(root)
            assert scode == 1, (name, scode, sbody, serr)
            assert f"story {FIX} waits on decision blocked.{FIX}" \
                in str(sbody.get("error", "")), sbody
        # the command the line names, typed as printed, exits 0 — and is
        # the way into the settled cell
        from tests.unit.story_ready import run_vsdd

        answered, out, aerr = run_vsdd(root, "decide", f"blocked.{FIX}",
                                       "descope", "--json",
                                       environ={"HOME": str(root.parent)})
        assert answered == 0, (name, out, aerr)

        # -- the decision settled `descope`: no step takes the story out
        code, survey, err = r299._survey(root)
        assert code == 1, (name, code, survey, err)
        line = str(survey.get("error", ""))
        assert "verify_ready: " in line, (name, line)
        assert SETTLED_LIMIT in line, (name, line)
        assert "run /vsdd-factory:story" not in line, (name, line)
        assert "/vsdd-factory:verify" not in line, (name, line)
        scode, sbody, serr = _story_survey(root)
        if name == "hotfix":
            # the hotfix refusal stands before the waits row: the run no
            # line may name answers on a hotfix kind
            assert scode == 2, (name, scode, sbody, serr)
        else:
            assert scode == 1, (name, scode, sbody, serr)
            assert f"story {FIX} was descoped by decision blocked.{FIX}" \
                in str(sbody.get("error", "")), (name, sbody)
        retried, rout, rerr = run_vsdd(root, "decide", f"blocked.{FIX}",
                                       "retry", "--json",
                                       environ={"HOME": str(root.parent)})
        assert retried == 1, (name, rout, rerr)  # nothing reopens the answer
        way = _story_way_out(root, CYCLE, FIX, opens=False)
        assert way == SETTLED_LIMIT, (name, way)


def test_the_open_merge_cell_names_no_descope_verb(tmp_path, monkeypatch):
    """(ORCH-1695, cell 3: the kind filter) on a bugfix route with the
    story's merge decision standing open, the refusal offers the story's
    run and no descope of the merge decision, whose verbs are approve and
    reject — typed as a descope the command answers ``bad_choice``. Red
    before the round: the filter taken out left both round files green."""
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
    assert "run /vsdd-factory:story S-9.02" in line, line
    assert f"vsdd decide merge.{FIX} descope" not in line, line
    # the story's own run answers the designed wait: its stop names the
    # open decision and the settle line (D6)
    scode, sbody, serr = _story_survey(root)
    assert scode == 1, (scode, sbody, serr)
    assert f"story {FIX} waits on decision merge.{FIX}" \
        in str(sbody.get("error", "")), sbody
