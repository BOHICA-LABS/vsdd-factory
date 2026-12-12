"""co-final-product-428: the close-out's round on the typed descope.

On a fast route (a trivial, bugfix or hotfix route, or the maintenance
kind) a person who types the descope the product's own lines offer leaves
the story where no step takes it out (co-final-product-418-C2-1), and the
limit lines read wrong inside the sentences that carry them
(co-final-product-418-C2-2). The ruled way (Q1 way (i), T1): the story's
own run takes a story out whose blocking decision is stored rejected,
through the one taking-out rule the verification's admission uses
(:func:`vsdd.state.surveys.units.descope`, as the verify survey's
admission calls it), and answers the taking-out; the settled line on a
fast route names that run; with a decision of the story open the refusal
names that decision's own commands and no story run (Q2, T2); on a hotfix
kind the line names no ``vsdd decide`` command (Q3, T3;
co-final-product-492-r3).

The hotfix kind's line named no step when the close-out's ruler asked for
the measure first, and the measure (:func:`test_the_cycle_close_refuses_in_
the_hotfix_cell`) plays `vsdd cycle close` through the real command in the
cell's own world — the close refuses there (an open cycle not dropped
needs the released version), so the line named nothing and the page said
the limit in plain words; since ORCH-2358 (co-final-product-492) the line
names the frame's two roads in the words the pages hold, on the routes the
feature survey acts on, and off them says the base's sentence again
(co-final-product-492-r4).

The product lines' landed reds are held by
next/tests/unit/co_final_product_418_breaks.json beside the differential
that moved with them (tests/unit/test_co_final_product_418_round.py); the
reds of this file's own pins are held by
next/tests/unit/co_final_product_428_breaks.json.

The repair round (co-final-product-428-C1-1 to C1-4 and the parts of
co-final-product-418-C2-1 and C2-2 the confirm left): the taking-out's
answer is the base's own sentence (C1-1); the hold's words have one home
for the settlement row, the clause and the way-out line, a spike hold
worded as the spike's (C1-3); the amendment cell's gate and release-close
lines name the hold's step (418-C2-1) and the hotfix kind's line names the
limit before any decision-state branch (418-C2-2); and the stop of the
taking-out carries what it gathered — the removal's refusal, the
dependents' sentence and the kept answer's own sentence (C1-4).
"""

from __future__ import annotations

from types import SimpleNamespace

from tests.unit import test_co_final_product_299_round as r299
from tests.unit import test_co_final_product_418_round as r418

CYCLE = r299.CYCLE
FIX = r299.FIX

#: The one form of the hotfix kind's sentence, word for word as the
#: product prints it on a route the feature survey acts on (``trivial``,
#: ``bugfix`` or ``hotfix``; co-final-product-492-r4): the shapes test's
#: hotfix shape reads the way out on the route ``trivial``, which the
#: second shape wrote and the kind's own flip leaves standing, so this
#: one reading keeps the one form where the file's other hotfix cells —
#: built by the kind's flip alone, on the route ``standard`` — read the
#: base's sentence the 418 file's pin holds.
HOTFIX_FAST_ROUTE_LIMIT = (
    "the hotfix cycle is not built yet, and the feature survey"
    " builds the story's unit; where the frame's decision stands,"
    " its descope with the next feature survey takes the stories"
    " out and, where none is kept or merged, closes the cycle with"
    " no release")


def _flip_kind(root, kind: str) -> None:
    """The cycle's kind, as r418 flips it for its own shapes."""
    r418._flip_kind(root, kind)


def _settle_amend(root) -> None:
    """The story's spec-gap decision opened and settled ``amend`` by the
    person's own command — the settle road writes the amendment request
    that holds the story (the landed settle test's order, commands only)."""
    from tests.unit.story_ready import run_vsdd
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle=CYCLE, kind="spec-gap", unit=FIX,
        detail={"id": f"spec-gap.{FIX}", "reason": "gap",
                "summary": f"the spec is silent on {FIX}'s edge",
                "detail": f"the spec is silent on {FIX}'s edge"},
        run="",
    )
    settled, out, err = run_vsdd(root, "decide", f"spec-gap.{FIX}", "amend",
                                 "--json", environ={"HOME": str(root.parent)})
    assert settled == 0, (out, err)


def test_the_cycle_close_refuses_in_the_hotfix_cell(tmp_path, monkeypatch):
    """(Q3's measure) on a hotfix kind with a story admitted and neither
    delivered nor descoped, the command the page names for a person there —
    the cycle's own close, ``vsdd cycle close`` — is played through the
    real command in the cell's own world: it refuses (an open cycle not
    dropped needs the released version), so the product's hotfix line names
    no step and the page says the limit in plain words."""
    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    _flip_kind(root, "hotfix")

    from tests.unit.story_ready import run_vsdd

    code, out, err = run_vsdd(root, "cycle", "close", "--cycle", CYCLE,
                              "--json", environ={"HOME": str(root.parent)})
    assert code != 0, (code, out, err)
    answer = (out + err).lower()
    assert "version" in answer, (out, err)

    # the hotfix cell's verify-ready refusal says the limit in plain
    # words and names no ``vsdd decide`` command (T3; ORCH-2358;
    # co-final-product-492-r3): the
    # whole clause is asserted in the differential's hotfix leg beside
    # this file
    code, survey, err = r299._survey(root)
    assert code == 1, (code, survey, err)
    line = str(survey.get("error", ""))
    assert "verify_ready: " in line, line
    assert "vsdd decide" not in line, line
    assert "/vsdd-factory:story" not in line, line


def test_the_typed_descope_leaves_by_the_storys_run(tmp_path, monkeypatch):
    """(co-final-product-418-C2-1, T1) on a bugfix route, the person types
    the descope the refusal offered; the story's own run then takes the
    story out through the one taking-out rule the verification's admission
    uses, answers the taking-out, and the closure's ``descoped`` names the
    decision — whereupon the release frame's close passes. Red before the
    round: the run refused the story it was named for (exit 1 ``was
    descoped by decision``), the closure's ``descoped`` stayed empty and
    the close refused."""
    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    r418._flip_route(root, "bugfix")
    r299._settle_blocked_descope(root)

    # the settled cell's line names the story's own run and says what its
    # first step does
    code, survey, err = r299._survey(root)
    assert code == 1, (code, survey, err)
    line = str(survey.get("error", ""))
    assert "verify_ready: " in line, line
    assert f"run /vsdd-factory:story {FIX}: its first step takes the" \
        " story out" in line, line

    # the named run, typed, takes the story out and answers the descope in
    # the base's own words (co-final-product-428-C1-1)
    code, body, err = r418._story_survey(root)
    assert code == 1, (code, body, err)
    assert f"story {FIX} was descoped by decision " \
        f"blocked.{FIX}" in str(body.get("error", "")), (body, err)

    # the closure's `descoped` names the decision (the qualified id), and
    # the release frame's close passes: the road ends at the close
    from vsdd.state.cycles import closure_read
    from vsdd.state.surveys import release as release_frame

    closure = closure_read(root, CYCLE, "story", FIX) or {}
    assert closure.get("descoped") == f"blocked.{FIX}@{CYCLE}", closure
    assert closure.get("state", "") == "closed", closure
    ctx = SimpleNamespace(root=root, cycle=CYCLE, errors=[], hold=[])
    assert release_frame.close_rule(ctx) is False, ctx.errors
    assert not [one for one in ctx.errors
                if "story S-9.02 is admitted to the cycle" in one], ctx.errors
    # the close's remaining error is the release decision's own; the road
    # ends at the release close passing once the release decision stands
    assert ctx.errors == ["cycle c-1 is not released: run "
                          "/vsdd-factory:release again"], ctx.errors
    from vsdd.state.cycles import closure_update

    closure_update(root, CYCLE, "release", "",
                   lambda record: record.update({"version": "0.1.0",
                                                 "tag": "v0.1.0"}))
    ctx = SimpleNamespace(root=root, cycle=CYCLE, errors=[], hold=[])
    assert release_frame.close_rule(ctx) is True, ctx.errors
    assert ctx.errors == [], ctx.errors


def test_the_clauses_amendment_cell_names_the_amendments_step(
        tmp_path, monkeypatch):
    """(T2) with the story's spec-gap decision settled ``amend`` under the
    closure's pointer, the story waits on the amendment request, and the
    verify_ready refusal names the amendment's step as the story survey
    words it — no story run, whose survey answers the wait. Red before the
    round: the clause named the story's own run."""
    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    r418._flip_route(root, "bugfix")
    _settle_amend(root)

    code, survey, err = r299._survey(root)
    assert code == 1, (code, survey, err)
    line = str(survey.get("error", ""))
    assert "verify_ready: " in line, line
    assert "waits on amendment CR-001: /vsdd-factory:feature --amend" \
        in line, line
    assert "/vsdd-factory:story" not in line, line

    # the story survey words the wait as the clause does
    code, body, err = r418._story_survey(root)
    assert code == 1, (code, body, err)
    assert f"story {FIX} waits on amendment CR-001: " \
        "/vsdd-factory:feature --amend" in str(body.get("error", "")), (body, err)


def test_the_open_cells_line_names_the_decisions_own_commands(
        tmp_path, monkeypatch):
    """(Q2, T2) with the story's blocked decision standing open on a fast
    route, the verify_ready refusal names that decision's own descope and
    no story run — a choice other than descope lets the run take the story
    up again. Red before the round: the clause named the run beside the
    descope."""
    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    r418._flip_route(root, "bugfix")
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
    assert code == 1, (code, survey, err)
    line = str(survey.get("error", ""))
    assert "verify_ready: " in line, line
    assert "descope it (vsdd decide blocked.S-9.02 descope)" in line, line
    assert "/vsdd-factory:story" not in line, line


def _whole_lines(root) -> tuple[str, str]:
    """The whole gate line and the whole release-close line of the cycle's
    story refusal, each read from the product that prints it (T4): the
    gate's measure driven through its one path, the close through its
    rule."""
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


def test_the_amendment_cells_lines_name_the_amendments_step(
        tmp_path, monkeypatch):
    """(co-final-product-418-C2-1, the part the confirm left) on a bugfix
    route with the story's spec-gap decision settled ``amend`` under the
    closure's pointer, the gate's line and the release frame's close's line
    name the amendment's step as the story survey words it — no story run,
    whose survey answers the wait. Red before this round: both lines named
    ``run /vsdd-factory:story S-9.02``, whose survey answers exit 1 ``waits
    on amendment CR-001``."""
    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    r418._flip_route(root, "bugfix")
    _settle_amend(root)

    # the story survey answers the wait, as the clause's cell words it
    code, body, err = r418._story_survey(root)
    assert code == 1, (code, body, err)
    assert f"story {FIX} waits on amendment CR-001: " \
        "/vsdd-factory:feature --amend" in str(body.get("error", "")), \
        (body, err)

    # the gate's whole line and the release frame's close's whole line:
    # the hold's step, no story run
    gate_line, close_line = _whole_lines(root)
    assert gate_line == (
        "the cycle holds a story unit admitted and neither delivered"
        f" nor descoped: story {FIX}; the story waits on amendment"
        " CR-001: /vsdd-factory:feature --amend, then measure again"), \
        gate_line
    assert close_line == (
        f"story {FIX} is admitted to the cycle and neither delivered"
        f" nor descoped: the story waits on amendment CR-001:"
        " /vsdd-factory:feature --amend before the cycle is closed"), \
        close_line
    assert "/vsdd-factory:story" not in gate_line, gate_line
    assert "/vsdd-factory:story" not in close_line, close_line


def test_the_clauses_spike_cell_words_the_spike(tmp_path, monkeypatch):
    """(co-final-product-428-C1-3) the hold's words at their one home
    (:func:`vsdd.state.surveys.story.hold_words`): with the story's blocked
    decision settled ``open-spike``, the verify_ready clause's tail is the
    story survey's own error — the spike's words and the spike's step, no
    amendment's. Red before this round: the clause worded every hold as an
    amendment (``waits on amendment CR-001:
    /vsdd-factory:feature --amend``)."""
    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    r418._flip_route(root, "bugfix")
    from tests.unit.story_ready import run_vsdd
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle=CYCLE, kind="blocked", unit=FIX,
        detail={"id": f"blocked.{FIX}", "reason": "spike_limit",
                "summary": f"story {FIX} spent its spikes",
                "detail": f"story {FIX} spent its spike budget"},
        run="",
    )
    settled, out, serr = run_vsdd(root, "decide", f"blocked.{FIX}",
                                  "open-spike", "name=probe-one", "--json",
                                  environ={"HOME": str(root.parent)})
    assert settled == 0, (out, serr)

    # the story survey words the spike hold
    code, body, err = r418._story_survey(root)
    assert code == 1, (code, body, err)
    spike_line = str(body.get("error", ""))
    assert f"story {FIX} waits on spike probe-one: " \
        "/vsdd-factory:spike open probe-one -- " in spike_line, spike_line
    assert "waits on amendment" not in spike_line, spike_line

    # the clause's tail is the story survey's error: the one home's words
    code, survey, err = r299._survey(root)
    assert code == 1, (code, survey, err)
    line = str(survey.get("error", ""))
    assert "verify_ready: " in line, line
    want = f"the story {spike_line[len(f'story {FIX} '):]}"
    assert line.endswith(want), line
    assert "waits on amendment" not in line, line


def test_a_worktree_the_removal_could_not_take_rides_the_stop(
        tmp_path, monkeypatch):
    """(co-final-product-428-C1-4 (1), WR-survey-build-14) on a bugfix
    route the story's own run takes a descoped story out through the one
    rule where the worktree's removal cannot take — uncommitted work, as
    the look played it: the stop's ``errors`` carry the removal's refusal,
    the worktree and its file stand, and the closure's ``descoped`` names
    the decision. Red before this round: the removal's refusal was silent —
    the answer read ``errors`` null."""
    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    r418._flip_route(root, "bugfix")
    from tests.unit import test_fix_frame_descope_pr as pr_world

    pr_world._worktree(root, FIX)
    r299._dirty_worktree(root)
    r299._settle_blocked_descope(root)
    code, body, err = r418._story_survey(root)
    assert code == 1, (code, body, err)
    assert f"story {FIX} was descoped by decision blocked.{FIX}" in \
        str(body.get("error", "")), (body, err)
    assert any("the worktree could not be removed" in str(one)
               for one in body.get("errors") or []), body
    from vsdd.state.cycles import closure_read
    from vsdd.state.worktrees import story_path

    assert story_path(root, FIX).exists(), "the worktree stands"
    assert (root / ".worktrees" / FIX / "by_hand.txt").exists(), "the file"
    closure = closure_read(root, CYCLE, "story", FIX) or {}
    assert closure.get("descoped") == f"blocked.{FIX}@{CYCLE}", closure


def test_the_dependents_sentence_rides_the_stop(tmp_path, monkeypatch):
    """(co-final-product-428-C1-4 (2), ORCH-1467 D2) a story of the cycle
    names the fix story in ``depends_on``; the story's own run takes the
    fix story out and the stop's ``errors`` carry the sentence
    :func:`vsdd.state.surveys.units.dependents_sentence` composes for the
    road ``survey`` — compared with the helper's own answer, never with a
    literal. Red before this round: the answer named no dependent, while
    the verify road's notes held the sentence."""
    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    r418._flip_route(root, "bugfix")
    r299._write_dependent_story(root)
    r299._settle_blocked_descope(root)
    code, body, err = r418._story_survey(root)
    assert code == 1, (code, body, err)
    from vsdd.state.surveys.units import dependents_sentence

    want = dependents_sentence(root, CYCLE, FIX, road="survey")
    assert want, "the helper composes no sentence here"
    assert want in [str(one) for one in body.get("errors") or []], body
    assert f"story {FIX} was descoped by decision blocked.{FIX}" in \
        str(body.get("error", "")), (body, err)


def test_the_spike_cells_lines_name_the_holds_step(tmp_path, monkeypatch):
    """(co-final-product-428-C2-3, T3) on a bugfix route with the story's
    blocked decision settled ``open-spike``, the gate's whole line and the
    release frame's close's whole line name the hold's step as the story
    survey words it — no story run, whose survey answers the wait. Red
    before the row: both lines named ``run /vsdd-factory:story S-9.02``."""
    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    r418._flip_route(root, "bugfix")
    from tests.unit.story_ready import run_vsdd
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle=CYCLE, kind="blocked", unit=FIX,
        detail={"id": f"blocked.{FIX}", "reason": "spike_limit",
                "summary": f"story {FIX} spent its spikes",
                "detail": f"story {FIX} spent its spike budget"},
        run="",
    )
    settled, out, serr = run_vsdd(root, "decide", f"blocked.{FIX}",
                                  "open-spike", "name=probe-one", "--json",
                                  environ={"HOME": str(root.parent)})
    assert settled == 0, (out, serr)

    # the hold's words at their one home: the story survey's own answer
    code, body, err = r418._story_survey(root)
    assert code == 1, (code, body, err)
    hold = str(body.get("error", ""))
    assert hold.startswith(f"story {FIX} waits on spike probe-one: "), hold
    assert f"story {FIX} spent its spikes" in hold, hold
    hold = hold[len(f"story {FIX} "):]

    gate_line, close_line = _whole_lines(root)
    assert gate_line == (
        "the cycle holds a story unit admitted and neither delivered"
        f" nor descoped: story {FIX}; the story {hold}, then measure"
        " again"), gate_line
    assert close_line == (
        f"story {FIX} is admitted to the cycle and neither delivered"
        f" nor descoped: the story {hold} before the cycle is closed"), \
        close_line
    assert "/vsdd-factory:story" not in gate_line, gate_line
    assert "/vsdd-factory:story" not in close_line, close_line


def test_the_hotfix_merge_open_cell_names_no_step(tmp_path, monkeypatch):
    """(co-final-product-428-C2-3, T3) on the hotfix kind with the story's
    merge decision opened and pointed, the gate's whole line and the
    release frame's close's whole line are the hotfix limit — the lines
    name no ``vsdd decide`` command, the merge decision's own two verbs
    among them (co-final-product-492-r3; the words the limit holds since
    ORCH-2358). Red before the row: the lines offered the merge decision's
    own two verbs there."""
    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    _flip_kind(root, "hotfix")
    from vsdd.state.cycles import closure_update
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle=CYCLE, kind="merge", unit=FIX,
        detail={"id": f"merge.{FIX}", "summary": f"story {FIX} may merge",
                "detail": f"story {FIX} stands on its merge"},
        run="",
    )
    closure_update(root, CYCLE, "story", FIX,
                   lambda record: record.update({"decision": f"merge.{FIX}"}))

    gate_line, close_line = _whole_lines(root)
    assert gate_line == (
        "the cycle holds a story unit admitted and neither delivered"
        f" nor descoped: story {FIX}; {r418.HOTFIX_LIMIT}, then measure"
        " again"), gate_line
    assert close_line == (
        f"story {FIX} is admitted to the cycle and neither delivered"
        f" nor descoped: {r418.HOTFIX_LIMIT} before the cycle is closed"), \
        close_line
    assert "vsdd decide merge." not in gate_line, gate_line
    assert "vsdd decide merge." not in close_line, close_line
    assert "vsdd decide" not in gate_line, gate_line
    assert "vsdd decide" not in close_line, close_line
    assert "/vsdd-factory:story" not in gate_line, gate_line
    assert "/vsdd-factory:story" not in close_line, close_line


def test_the_kept_stop_carries_the_kept_answers_sentence(
        tmp_path, monkeypatch):
    """(co-final-product-428-C1-4 (3)) the kept branch of the story's own
    taking-out — the host refusing ``pr close``, as the look's cell plays
    it — has its test: the stop's error is the kept answer's own sentence,
    the decision reads ``rejected`` on and the closure is untouched. Red
    before this round: the branch had no test, and taken away every round
    test stood."""
    root, state_dir = r299._pr_fix_world(tmp_path, monkeypatch)
    # the taking-out by the story's own run is the fast routes' (N3): the
    # kept cell's world rides the bugfix route
    r418._flip_route(root, "bugfix")
    from tests.doubles.gh import control
    from tests.unit import test_fix_frame_descope_pr as pr_world

    control.fail(state_dir, ["pr", "close"], 1, "the host refused the close")
    code, body, err = r418._story_survey(root)
    assert code == 1, (code, body, err)
    assert body.get("error") == ("closing pull request 1: the host refused"
                                 " the close"), body
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_read

    closure = closure_read(root, CYCLE, "story", FIX) or {}
    assert closure.get("state", "open") == "open", closure
    assert closure.get("descoped", "") == "", closure
    settled = decision_read(root, f"blocked.{FIX}@{CYCLE}") or {}
    assert settled.get("status") == "rejected", settled
    assert pr_world._pull_states(state_dir).get("1") == "OPEN", body



def test_the_standard_cells_rejected_story_answers_as_the_base(
        tmp_path, monkeypatch):
    """(ORCH-2196 N3) on a standard product cycle the story survey answers
    a rejected blocking decision as the base answers it — the base's own
    sentence with exit 1 and nothing written: no ``errors`` key, the
    closure open and undescooped, the worktree standing, no lock taken and
    no story run, for the verification's first step takes the story out
    there. Red before the row ``standard-route-takes-the-story-out``: the
    fast-route guard dropped, this cell closed the closure and removed the
    worktree."""
    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    from tests.unit import test_fix_frame_descope_pr as pr_world

    pr_world._worktree(root, FIX)
    r299._settle_blocked_descope(root)
    code, body, err = r418._story_survey(root)
    assert code == 1, (code, body, err)
    assert body.get("error") == f"story {FIX} was descoped by decision " \
        f"blocked.{FIX}", (body, err)
    assert "errors" not in body, (body, err)
    from vsdd.state.cycles import closure_read
    from vsdd.state.locks import lock_entries
    from vsdd.state.runs import runs_list
    from vsdd.state.worktrees import story_path

    closure = closure_read(root, CYCLE, "story", FIX) or {}
    assert closure.get("state", "") == "open", closure
    assert closure.get("descoped", "") == "", closure
    assert story_path(root, FIX).exists(), "the worktree stands"
    assert lock_entries(root) == [], lock_entries(root)
    assert runs_list(root, workflow="story") == [], runs_list(root)


def test_a_held_lock_bars_the_taking_out(tmp_path, monkeypatch):
    """(ORCH-2196 N2) a live run holding the cycle's lock bars the
    taking-out: the story survey answers the held lock as the frame's other
    locked steps answer it and writes nothing — the closure open and
    undescooped, the worktree standing, the other run's entry the only
    lock; the run released, the next story survey takes the story out under
    its own lock and the lock is released at the checked end. Red before
    the row ``the-taking-out-runs-before-the-lock``: the taking-out written
    at ``waits``, before the lock."""
    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    r418._flip_route(root, "bugfix")
    from tests.unit import test_fix_frame_descope_pr as pr_world

    pr_world._worktree(root, FIX)
    r299._settle_blocked_descope(root)
    from vsdd.state import locks
    from vsdd.state.cycles import closure_read
    from vsdd.state.locks import lock_entries, lock_release, lock_scope
    from vsdd.state.runs import run_end
    from vsdd.state.worktrees import story_path

    held = locks.run_begin(root, scope=lock_scope(root), workflow="feature",
                           subject="", session="sess-other", cycle=CYCLE)
    other = str((held.get("run") or {}).get("id", ""))
    code, body, err = r418._story_survey(root)
    assert code == 1, (code, body, err)
    assert str(body.get("error", "")).startswith(
        "the lock is held by a live run:"), (body, err)
    closure = closure_read(root, CYCLE, "story", FIX) or {}
    assert closure.get("state", "") == "open", closure
    assert closure.get("descoped", "") == "", closure
    assert story_path(root, FIX).exists(), "the worktree stands"
    entries = lock_entries(root)
    assert len(entries) == 1, entries
    assert entries[0].get("session") == "sess-other", entries

    # the other run released: the story survey takes the story out, under
    # the run's own lock, and the lock is released at the checked end
    lock_release(root, run=other)
    run_end(root, other)
    code, body, err = r418._story_survey(root)
    assert code == 1, (code, body, err)
    assert f"story {FIX} was descoped by decision blocked.{FIX}" in \
        str(body.get("error", "")), (body, err)
    closure = closure_read(root, CYCLE, "story", FIX) or {}
    assert closure.get("descoped", "") == f"blocked.{FIX}@{CYCLE}", closure
    assert lock_entries(root) == [], lock_entries(root)


def test_the_taken_out_story_admits_nothing(tmp_path, monkeypatch):
    """(co-final-product-428-r2-C1-1) the taking-out stands at the head of
    ``begin``, before the admission: a story whose branch is absent leaves
    no ref behind — the admission never runs for a story the taking-out
    removes, so ``refs/heads/story/`` is unchanged after the story's run
    and the closure reads descoped. Red before the row
    ``the-taking-out-back-below-the-admission``: the block stood below the
    admission, which created the branch the taking-out's removal left."""
    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    r418._flip_route(root, "bugfix")
    r299._settle_blocked_descope(root)
    import subprocess

    def story_refs():
        proc = subprocess.run(
            ["git", "-C", str(root), "for-each-ref", "refs/heads/story/",
             "--format=%(refname)"],
            capture_output=True, text=True, check=True)
        return proc.stdout

    before = story_refs()
    code, body, err = r418._story_survey(root)
    assert code == 1, (code, body, err)
    assert f"story {FIX} was descoped by decision blocked.{FIX}" in \
        str(body.get("error", "")), (body, err)
    assert story_refs() == before, (before, story_refs())
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, CYCLE, "story", FIX) or {}
    assert closure.get("descoped", "") == f"blocked.{FIX}@{CYCLE}", closure
    assert closure.get("state", "") == "closed", closure


def test_the_fast_route_readings_agree_on_the_five_shapes(
        tmp_path, monkeypatch):
    """(co-final-product-428-r2-C1-2) the one fast-route predicate: the
    shared :func:`vsdd.state.surveys.verify.fast_route`, the story survey's
    own guard and the verify-ready row read the five shapes alike — the
    standard product cycle reads standard, the bugfix and trivial routes
    and the maintenance and hotfix kinds read fast. Red before the row
    ``the-shared-fast-route-tuple``: three spellings of the predicate
    agreed by luck, and a change of one spelling moved no other."""
    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    r299._settle_blocked_descope(root)
    from vsdd.state.cycles import cycle_read
    from vsdd.state.preconditions import _row_verify_ready
    from vsdd.state.surveys import story as story_frame
    from vsdd.state.surveys import verify as verify_frame

    shapes = (
        ("standard", lambda: None),
        ("bugfix", lambda: r418._flip_route(root, "bugfix")),
        ("trivial", lambda: r418._flip_route(root, "trivial")),
        ("maintenance", lambda: r418._flip_kind(root, "maintenance")),
        ("hotfix", lambda: r418._flip_kind(root, "hotfix")),
    )
    for name, flip in shapes:
        flip()
        record = cycle_read(root, CYCLE) or {}
        want = name != "standard"
        assert verify_frame.fast_route(record) is want, (name, record)
        guard = story_frame._fast_route(
            SimpleNamespace(root=root, cycle=CYCLE))
        assert guard is want, name
        # the verify-ready row: the standard branch (the plan's and the
        # waves' closure) reads on the standard shape alone; the fast
        # shapes read the admitted units, the fix story undelivered there
        met, detail = _row_verify_ready(root, CYCLE, FIX)
        assert met is not want, (name, met, detail)
        if want:
            assert FIX in detail, (name, detail)
        else:
            assert detail == "", (name, detail)
        # the way-out helper's answer: the story's own run on the fast
        # shapes (the hotfix kind its one form on the route `trivial` the
        # second shape wrote — the kind's own flip moves no route,
        # co-final-product-492-r4), the verification's first step on the
        # standard one
        line = verify_frame._story_way_out(root, CYCLE, FIX, opens=False)
        if not want:
            assert "/vsdd-factory:story" not in line, (name, line)
        elif name == "hotfix":
            assert line == HOTFIX_FAST_ROUTE_LIMIT, (name, line)
        else:
            assert line == (f"run /vsdd-factory:story {FIX}: its first step"
                            " takes the story out"), (name, line)


def test_the_second_typing_of_an_out_story_writes_nothing_again(
        tmp_path, monkeypatch):
    """(ORCH-2259) the story's own run typed again after the story is out
    answers the same sentence and writes nothing again: the closure's
    ``closed`` time and its bytes stay as the first typing left them, no
    second run begins and no lock is taken. Measured on b80b9669 before the
    cure (the three fast shapes alike): the second typing rewrote the
    closure with a later ``closed`` and left one more ended story run, for
    the taking-out at ``begin`` ran again under the new run's lock. Red
    before the row ``the-second-typing-runs-the-taking-out-again``: the
    check at the head of the story's begin step dropped. The 1.1 s wait
    gives the rewrite room: the stamp's resolution is a second."""
    import time

    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    r418._flip_route(root, "bugfix")
    r299._settle_blocked_descope(root)

    code, body, err = r418._story_survey(root)
    assert code == 1, (code, body, err)
    assert f"story {FIX} was descoped by decision blocked.{FIX}" in \
        str(body.get("error", "")), (body, err)

    from vsdd.state.cycles import closure_path, closure_read
    from vsdd.state.locks import lock_entries
    from vsdd.state.runs import runs_list

    closure = closure_read(root, CYCLE, "story", FIX) or {}
    assert closure.get("descoped") == f"blocked.{FIX}@{CYCLE}", closure
    path = closure_path(root, CYCLE, "story", FIX)
    bytes_after_first = path.read_bytes()
    runs_after_first = [r.get("id", "") for r in runs_list(root,
                                                           workflow="story")]

    time.sleep(1.1)
    code, body, err = r418._story_survey(root)
    assert code == 1, (code, body, err)
    assert f"story {FIX} was descoped by decision blocked.{FIX}" in \
        str(body.get("error", "")), (body, err)

    closure_again = closure_read(root, CYCLE, "story", FIX) or {}
    assert closure_again.get("closed", "") == closure.get("closed", ""), \
        (closure, closure_again)
    assert path.read_bytes() == bytes_after_first, "the closure was rewritten"
    assert [r.get("id", "") for r in runs_list(root, workflow="story")] == \
        runs_after_first, "a second run began"
    assert lock_entries(root) == [], lock_entries(root)


def test_the_second_typing_asks_the_host_nothing(tmp_path, monkeypatch):
    """(ORCH-2259) in a project that delivers by pull request the second
    typing of a story the first typing took out asks the host's stand-in
    nothing: no listing of the story's pull request again, no second
    close. Measured on b80b9669 before the cure: the second typing asked
    the stand-in ``pr list`` for the story's pull request again (the close
    itself did not repeat — the request reads back closed). Red before the
    row ``the-second-typing-runs-the-taking-out-again``: the head check
    dropped, the taking-out ran again and the host was asked."""
    root, state_dir = r299._pr_fix_world(tmp_path, monkeypatch)
    r418._flip_route(root, "bugfix")
    from tests.doubles.gh import control

    code, body, err = r418._story_survey(root)
    assert code == 1, (code, body, err)
    assert f"story {FIX} was descoped by decision blocked.{FIX}" in \
        str(body.get("error", "")), (body, err)
    calls_after_first = control.calls(state_dir)
    assert calls_after_first, "the stand-in saw no host call at all"

    code, body, err = r418._story_survey(root)
    assert code == 1, (code, body, err)
    assert f"story {FIX} was descoped by decision blocked.{FIX}" in \
        str(body.get("error", "")), (body, err)
    assert control.calls(state_dir) == calls_after_first, \
        (calls_after_first, control.calls(state_dir))
