"""The narrow cure pass of the round co-final-product-470: the readers of
a verification loop's count outside the verify frame's own loop, behind
co-final-product-457 (a verification after a close that verified is a loop
of its own, ORCH-1364) — the two forms of ``vsdd review show`` agree
(ORCH-2413), a hub's stuck line says which verification it counts
(ORCH-2412), the retrospective at a release counts the cycle's rounds
(ORCH-2398), and the hub survey's count is told, not built (ORCH-2411).

Every world is the round's kept play's (K1 to K7 of the ruling) — and,
for one guard of the levelling tests at the file's end, the two runs of
K4 at a first verification, admitted by the orchestrating session —
built from the landed builders the kept files import
(``test_co_final_product_457_round``'s verify world, the run opener and
the pass store, the real ``gate_release.record_round``, the real
``cycles.closure_update`` and ``locks.run_begin``). The pause of 1.1
seconds between a close and a rerun stands (ORCH-2324: inside one second
the product answers failed, no_result, on every tree). No case starts a
session, reaches a network or reads above the ``next/`` tree."""

from __future__ import annotations

import json
import time

from tests.unit import survey_build_project as sbp
from tests.unit import test_co_final_product_457_round as r457
from tests.unit import verdicts_rest_fixtures as support
from tests.unit.hub_project import SESSION, make_hub

CYCLE = r457.CYCLE
PAUSE = 1.1


def _wait() -> None:
    time.sleep(PAUSE)


def _finding(key: str, severity: str, path: str, *, title: str) -> dict:
    """One review finding of the shape the verify survey's passes carry
    (the landed round world's factory, retyped with its arguments)."""
    return {"key": key, "title": title, "severity": severity,
            "category": "code", "scope": "unit", "owner": "implementer",
            "location": {"path": path, "line_start": 1, "line_end": 2,
                         "quote": "quoted"},
            "spec_ref": "VP-001", "repro": "", "observed": "observed",
            "expected": "expected"}


def _pass(root, run: str, head: str, findings: list, *, loop: int = 2,
          pass_no: int = 1) -> None:
    """One verify review pass stored as a run stores it, at the loop the
    pass runs in."""
    support.store_pass(root, run, head, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=pass_no,
                       loop_=loop, name=f"review-adversary-l{loop}-p{pass_no}",
                       findings=findings)


def _round(run: str, head: str, no: int) -> dict:
    one = r457._round(run, head)
    one["round"] = no
    return one


def _review_show(root, unit: str, *extra: str) -> dict:
    """The command through the real dispatcher, as a caller marker's holder
    sees it: exit, error, notice and the verdict's own fields."""
    from tests.unit.caller_markers import write as write_marker

    key = write_marker(root, session_id="sess-cfp470-show",
                       agent_type="vsdd-factory:implementer")
    code, out, err = sbp.vsdd(root, "review", "show", unit, *extra, "--json",
                              key=key)
    answer = json.loads(out) if out.strip() else {}
    return {"exit": code, "err": str(err), "answer": answer,
            "text": str(out)}


def _show_plain(root, unit: str) -> dict:
    """The same command as a person reads it (no ``--json``)."""
    from tests.unit.caller_markers import write as write_marker

    key = write_marker(root, session_id="sess-cfp470-show",
                       agent_type="vsdd-factory:adversary")
    code, out, err = sbp.vsdd(root, "review", "show", unit, key=key)
    return {"exit": code, "out": str(out), "err": str(err)}


def _release_row(root) -> dict:
    """The person's approval of the reopened decision, then the release
    survey's retro row of the perimeter release."""
    code, out, err = r457._person(root, "decide", "release", "approve",
                                  "--json")
    assert code == 0, (err, out)
    _wait()
    code, out, err = sbp.vsdd(root, "survey", "release", "--json")
    assert code == 0, (err, out)
    answer = json.loads(out) if out.strip() else {}
    retro = ((answer.get("config") or {}).get("frame") or {}).get("retro")\
        or {}
    rows = [one for one in (retro.get("perimeters") or [])
            if isinstance(one, dict) and one.get("perimeter") == "release"]
    assert rows, answer
    return rows[0]


def _second_open(tmp_path, monkeypatch):
    """The kept world up to the second verification's survey: a first
    verification closed verified, the person's approval, the target moved
    (the kept cells' ``_first_then_moved`` on the landed builders)."""
    root = r457._prepare(tmp_path)
    head = sbp.head_of(root)
    data = r457._close_once(root, monkeypatch, head)
    assert data.get("status") == "needs_human", data
    code, out, err = r457._person(root, "decide", "release", "approve",
                                  "--json")
    assert code == 0, (err, out)
    _wait()
    moved = r457._move_target(root)
    monkeypatch.undo()
    r457._stand(monkeypatch, moved)
    _wait()
    code, survey, err = r457._survey(root)
    assert code == 0, (err, survey)
    return root, head, moved, survey["run_id"]


def _hub(tmp_path, monkeypatch, *, first: int, stamp: bool):
    """The kept hub world: one multi run's rounds recorded at ``first``
    heads by the real ``record_round``, the loop-2 stamp laid or lifted
    (the confirmer's ``_hub`` on the landed builders)."""
    from tests.e2e.fixtures.load import make_ready
    from tests.unit.story_ready import write_caller
    from vsdd.gates.baseline import create as bl_create
    from vsdd.state import hub as state_hub
    from vsdd.state.cycles import STANDING, closure_update

    hub = make_hub(tmp_path)
    story = hub / ".factory" / "stories" / "E-1" / "S-1.01.md"
    story.parent.mkdir(parents=True, exist_ok=True)
    story.write_text("\n".join([
        "---", "id: S-1.01", "title: Member story", "status: draft",
        "cycle: c-1", "kind: fix", "priority: P1", "criticality: medium",
        "contracts: [BC-1.00.001]", "demo: false", "repo: api", "---", "",
        "## Behavior", "", "The member story holds.", "",
        "## Acceptance criteria", "", "### AC-1 (BC-1.00.001)", "",
        "The member's story holds.", "",
    ]), encoding="utf-8")
    make_ready(hub, cycle="c-1", title="Hub cycle",
               waves={"W-01": ["S-1.01"]}, session=SESSION, flush=True)
    for name, value in (("commands.test", "true"),
                        ("commands.test_report", "junit:report.xml")):
        code, out, err = r457._person(hub, "config", "set", name, value)
        assert code == 0, (out, err)
    for name in ("api", "web"):
        closure_update(hub, STANDING, "ingest", name,
                       lambda record: record.update(
                           {"state": "closed",
                            "closed": "2026-12-08T00:00:00Z"}))
    heads = state_hub.hub_heads(hub)
    for name in ("api", "web"):
        bl_create(hub, "ingest", head=heads[name], repo=name)
    write_caller(hub, session_id=SESSION)
    for number in range(first):
        if number:
            r457._git(hub, "-c", "user.email=m@example.invalid",
                      "-c", "user.name=M", "commit", "-q", "--allow-empty",
                      "-m", f"hub round {number + 1}")
        _hub_round(hub, "r-multi-l1")
    if stamp:
        closure_update(hub, "c-1", "verify", "",
                       lambda record: record.update({"loop": 2}))
    else:
        closure_update(hub, "c-1", "verify", "",
                       lambda record: record.pop("loop", None))
    r457._git(hub, "-c", "user.email=m@example.invalid", "-c", "user.name=M",
              "commit", "-q", "--allow-empty", "-m", "the hub moved")
    return hub


def _hub_round(hub, run: str) -> None:
    from vsdd.gates import gate_release as gr

    gr.record_round(hub, "c-1", run, r457._git(hub, "rev-parse", "HEAD"),
                    state="done", failed=[],
                    needs={"security": False, "ui": False}, batches=0,
                    holdout={"seed": "", "contracts": {}}, findings=[],
                    proven=[])


def _begin_multi_run(hub) -> str:
    """The hub's own multi run record, begun for the packet's reader."""
    from vsdd.state import locks

    begun = locks.run_begin(hub, scope=locks.lock_scope(hub),
                            workflow="multi", subject="", session=SESSION,
                            cycle="c-1")
    run = begun.get("run")
    return str(run["id"] if isinstance(run, dict) else run)


# ------------------------------------------------------- a FIRST verification


def test_k1_first_verification_closes_as_the_base(tmp_path, monkeypatch):
    """(K1) one clean pass, one round: the closure carries no loop stamp and
    no per-loop map, and the retro's release row reads passes 1, rounds 1 —
    every answer of a first verification is the base's."""
    root = r457._prepare(tmp_path)
    head = sbp.head_of(root)
    data = r457._close_once(root, monkeypatch, head)
    assert data.get("status") == "needs_human", data
    closure = r457._closure(root)
    assert "loop" not in closure, sorted(closure)
    assert "verdicts" not in closure, sorted(closure)
    _wait()
    row = _release_row(root)
    assert row["passes"] == 1, row
    assert row["rounds"] == 1, row


def test_k2_first_verification_two_passes_row_is_the_base(
        tmp_path, monkeypatch):
    """(K2) two passes at the first verification, a round for each: no
    per-loop map, the retro row as on the base (the top verdict's own
    counts)."""
    root = r457._prepare(tmp_path)
    head = sbp.head_of(root)
    r457._stand(monkeypatch, head)
    code, survey, err = r457._survey(root)
    assert code == 0, (err, survey)
    run = survey["run_id"]
    medium_one = _finding("code:msg-prefix", "medium", "src/message.py",
                          title="Empty-sequence messages miss the prefix")
    medium_two = _finding("code:nan-member", "medium", "src/nan.py",
                          title="NaN member raises ValueError")
    _pass(root, run, head, [medium_one, medium_two], loop=1, pass_no=1)
    support.use_rounds(monkeypatch, [_round(run, head, 1)],
                       workflow="release")
    _wait()
    _pass(root, run, head, [], loop=1, pass_no=2)
    support.use_rounds(monkeypatch, [_round(run, head, 1),
                                     _round(run, head, 2)],
                       workflow="release")
    _wait()
    code, data, err = r457._checkpoint(root, run)
    assert code == 0, (err, data)
    assert data.get("status") == "needs_human", data
    closure = r457._closure(root)
    assert "loop" not in closure, sorted(closure)
    assert "verdicts" not in closure, sorted(closure)
    top = closure.get("verdict") or {}
    assert top.get("passes") == 2, top
    assert top.get("rounds_used") == 2, top
    _wait()
    row = _release_row(root)
    assert row["passes"] == 2, row
    assert row["rounds"] == 2, row


# ------------------------------------------------ the SECOND verification


def test_k4_two_forms_of_review_show_agree(tmp_path, monkeypatch):
    """(K4) the second verification with two runs inside its loop, the
    first left unclosed with a high finding open, the second clean: the
    plain ``vsdd review show verify`` prints the verdict the form that
    shows the wall prints — outcome, reason, passes and rounds_used of the
    judged loop — and the stored summary and the closed verdict say the
    same (ORCH-2413)."""
    from vsdd.state import verdicts

    root, head, moved, first_run = _second_open(tmp_path, monkeypatch)
    high = _finding("code:no-public-module", "high", "src/math.py",
                    title="The public module is missing")
    _pass(root, first_run, moved, [high], loop=2, pass_no=1)
    support.use_rounds(monkeypatch, [_round(first_run, moved, 1)],
                       workflow="release")
    _wait()
    code, survey, err = r457._survey(root)
    assert code == 0, (err, survey)
    next_run = survey["run_id"]
    assert next_run != first_run, survey
    _pass(root, next_run, moved, [], loop=2, pass_no=1)
    support.use_rounds(monkeypatch, [_round(first_run, moved, 1),
                                     _round(next_run, moved, 1)],
                       workflow="release")
    _wait()
    rebuilt_ = verdicts.rebuilt(root, "", workflow="verify")
    stored = verdicts.summary(root, "", workflow="verify")
    public = verdicts.public_verdict(root, "", workflow="verify")
    assert rebuilt_["verdict"]["rounds_used"] == 2, rebuilt_["verdict"]
    assert rebuilt_["verdict"]["outcome"] == "converged", rebuilt_["verdict"]
    assert stored is not None and stored["rounds_used"] == 2, stored
    assert public["rounds_used"] == 2, public
    assert public["outcome"] == rebuilt_["verdict"]["outcome"], public
    assert public["passes"] == rebuilt_["verdict"]["passes"], public
    shown = _review_show(root, "verify")
    assert shown["exit"] == 0, shown
    assert shown["answer"]["verdict"]["rounds_used"] == 2, shown
    assert shown["answer"]["error"] in ("", None), shown
    # the close: the closed verdict and the per-loop map of the cycle
    code, data, err = r457._checkpoint(root, next_run)
    assert code == 0, (err, data)
    closure = r457._closure(root)
    assert closure["verdict"]["rounds_used"] == 2, closure["verdict"]
    assert sorted(closure.get("verdicts") or {}) == ["1", "2"], closure


def test_k3_retro_sums_the_cycle_rounds(tmp_path, monkeypatch):
    """(K3) the second verification behind a verified close, the person's
    approval and a moved target, two passes and a round for each: the
    closure's per-loop map keeps the first loop's verdict under ``1``, the
    top verdict is the judged loop's, and the retro's release row rounds
    are the cycle's — 1 and 2, three — while the passes stay the top
    verdict's two (ORCH-2398)."""
    root, head, moved, first_run = _second_open(tmp_path, monkeypatch)
    medium_one = _finding("code:msg-prefix", "medium", "src/message.py",
                          title="Empty-sequence messages miss the prefix")
    medium_two = _finding("code:nan-member", "medium", "src/nan.py",
                          title="NaN member raises ValueError")
    _pass(root, first_run, moved, [medium_one, medium_two], loop=2,
          pass_no=1)
    support.use_rounds(monkeypatch, [_round(first_run, moved, 1)],
                       workflow="release")
    _wait()
    _pass(root, first_run, moved, [], loop=2, pass_no=2)
    support.use_rounds(monkeypatch, [_round(first_run, moved, 1),
                                     _round(first_run, moved, 2)],
                       workflow="release")
    _wait()
    code, data, err = r457._checkpoint(root, first_run)
    assert code == 0, (err, data)
    closure = r457._closure(root)
    per_loop = closure.get("verdicts") or {}
    assert sorted(per_loop) == ["1", "2"], sorted(per_loop)
    assert per_loop["1"]["rounds_used"] == 1, per_loop["1"]
    assert closure["verdict"]["rounds_used"] == 2, closure["verdict"]
    assert closure["verdict"]["passes"] == 2, closure["verdict"]
    _wait()
    row = _release_row(root)
    assert row["rounds"] == 3, row
    assert row["passes"] == 2, row


def test_k5_retro_one_pass_one_low_advisory(tmp_path, monkeypatch):
    """(K5) the second verification of one pass with one low advisory
    finding: the row's rounds are the cycle's — the first loop's one round
    and this loop's one, two — and the passes the top verdict's one."""
    root, head, moved, first_run = _second_open(tmp_path, monkeypatch)
    low = _finding("code:edge-note", "low", "src/edge.py",
                   title="Edge case is noted, not covered")
    _pass(root, first_run, moved, [low], loop=2, pass_no=1)
    support.use_rounds(monkeypatch, [_round(first_run, moved, 1)],
                       workflow="release")
    _wait()
    code, data, err = r457._checkpoint(root, first_run)
    assert code == 0, (err, data)
    closure = r457._closure(root)
    assert sorted(closure.get("verdicts") or {}) == ["1", "2"], closure
    _wait()
    row = _release_row(root)
    assert row["rounds"] == 2, row
    assert row["passes"] == 1, row


# ------------------------------------------------------------ a hub's levels


def test_k6_hub_first_verification_line_is_the_base(tmp_path, monkeypatch):
    """(K6) a hub whose hub-level verify closure holds three rounds of one
    run at three heads and carries no loop: the stuck line and the command
    answer as the base's, byte for byte."""
    from vsdd.state.surveys.packet import _stuck_lines

    hub = _hub(tmp_path, monkeypatch, first=3, stamp=False)
    run = _begin_multi_run(hub)
    _wait()
    lines = [str(one) for one in _stuck_lines(hub, run, "c-1")]
    loop_lines = [one for one in lines if one.startswith("- the multi loop")]
    assert loop_lines == [
        "- the multi loop at its cap: rounds used 3 of 3, passes counted 0",
    ], lines
    _wait()
    shown = _review_show(hub, "multi")
    assert shown["exit"] == 0, shown
    assert shown["answer"]["error"] in ("", None), shown
    assert shown["answer"]["notice"] in ("", None), shown
    assert shown["answer"]["verdict"]["passes"] == 3, shown
    assert shown["answer"]["verdict"]["rounds_used"] == 3, shown


def test_k7_hub_later_verification_says_what_it_counts(
        tmp_path, monkeypatch):
    """(K7) the same hub with the closure stamped loop 2: right behind the
    stamp the stuck line carries the words that say which verification it
    counts, and it keeps them behind the next run's first round
    (ORCH-2412). The run the packet's reader names is begun as the kept
    cell c5 begins it; the survey and the command answer in the next
    test's world, where no run is held."""
    from vsdd.state.surveys.packet import _stuck_lines

    hub = _hub(tmp_path, monkeypatch, first=3, stamp=True)
    run = _begin_multi_run(hub)
    _wait()
    lines = [str(one) for one in _stuck_lines(hub, run, "c-1")]
    loop_lines = [one for one in lines if one.startswith("- the multi loop")]
    assert loop_lines == [
        "- the multi loop: rounds used 0 of 3, passes counted 0"
        " in verification 2 of the cycle (the rounds of the verifications"
        " before it are not counted)",
    ], lines
    _hub_round(hub, "r-multi-l2")
    lines = [str(one) for one in _stuck_lines(hub, run, "c-1")]
    loop_lines = [one for one in lines if one.startswith("- the multi loop")]
    assert loop_lines == [
        "- the multi loop: rounds used 1 of 3, passes counted 0"
        " in verification 2 of the cycle (the rounds of the verifications"
        " before it are not counted)",
    ], lines


def test_k7_survey_and_show_behind_a_later_loop(tmp_path, monkeypatch):
    """(K7) the hub behind the loop-2 stamp, the survey's and the command's
    answers with no run held (the kept cell c6's order): right behind the
    stamp ``vsdd review show multi`` answers exit 0 with the empty verdict
    and the one notice where the base answered exit 1, and behind the next
    run's first round every answer is the base's (ORCH-2413). The hub
    survey's own rounds_used stays the count of the verification now
    running, which no step reads back (ORCH-2411: told, not built)."""
    hub = _hub(tmp_path, monkeypatch, first=3, stamp=True)
    _wait()
    code, out, err = sbp.vsdd(hub, "survey", "multi", "--json")
    assert code == 0, (err, out)
    survey_answer = json.loads(out) if out.strip() else {}
    assert survey_answer.get("rounds_used") == 0, survey_answer
    _wait()
    shown = _review_show(hub, "multi")
    assert shown["exit"] == 0, shown
    answer = shown["answer"]
    assert answer["error"] in ("", None), shown
    assert answer["verdict"]["passes"] == 0, answer
    assert answer["verdict"]["rounds_used"] == 0, answer
    assert answer["verdict"]["outcome"] == "failed", answer
    assert answer["verdict"]["reason"] == "no_result", answer
    assert answer["notice"] == (
        "verification 2 of the cycle was begun and holds no round yet:"
        " the rounds of the verifications before it are not shown"), shown
    plain = _show_plain(hub, "multi")
    assert plain["exit"] == 0, plain
    assert plain["out"].strip().splitlines()[-1] == answer["notice"], plain
    _hub_round(hub, "r-multi-l2")
    _wait()
    code, out, err = sbp.vsdd(hub, "survey", "multi", "--json")
    assert code == 0, (err, out)
    survey_answer = json.loads(out) if out.strip() else {}
    assert survey_answer.get("rounds_used") == 1, survey_answer
    _wait()
    shown = _review_show(hub, "multi")
    assert shown["exit"] == 0, shown
    answer = shown["answer"]
    assert answer["error"] in ("", None), shown
    assert answer["notice"] in ("", None), shown
    assert answer["verdict"]["passes"] == 1, answer
    assert answer["verdict"]["rounds_used"] == 1, answer


# ------------------------------------------- the guards of the cure, held
#
# The levelling tests of the pass's report (the confirmer's entries
# co-final-product-470-r2-C1-1 and C1-2): a guard of the cure, or a
# defensive arm the ruling asks for, gets one assertion in a kept world
# and one row of the unit's table that holds the confirmer's own break.
# By the orchestrating session's word: one world more, for the fourth
# guard (the two runs of K4 at a first verification); one stood-in fault
# (the read of the judged loop, in the hub world); two records laid
# through the store's own mutation of the closure record, never a file
# typed by hand.


def _k3_passes(tmp_path, monkeypatch):
    """(K3) up to the close: the second verification's two passes, two
    medium advisory findings raised by pass 1 and a clean pass 2, a round
    for each (the world of ``test_k3_retro_sums_the_cycle_rounds``)."""
    root, head, moved, first_run = _second_open(tmp_path, monkeypatch)
    medium_one = _finding("code:msg-prefix", "medium", "src/message.py",
                          title="Empty-sequence messages miss the prefix")
    medium_two = _finding("code:nan-member", "medium", "src/nan.py",
                          title="NaN member raises ValueError")
    _pass(root, first_run, moved, [medium_one, medium_two], loop=2,
          pass_no=1)
    support.use_rounds(monkeypatch, [_round(first_run, moved, 1)],
                       workflow="release")
    _wait()
    _pass(root, first_run, moved, [], loop=2, pass_no=2)
    support.use_rounds(monkeypatch, [_round(first_run, moved, 1),
                                     _round(first_run, moved, 2)],
                       workflow="release")
    _wait()
    return root, head, moved, first_run


def _release_retro(root) -> tuple[dict, list]:
    """The person's approval of the reopened decision, then the release
    survey's retro whole and the notes of its config."""
    code, out, err = r457._person(root, "decide", "release", "approve",
                                  "--json")
    assert code == 0, (err, out)
    _wait()
    code, out, err = sbp.vsdd(root, "survey", "release", "--json")
    assert code == 0, (err, out)
    answer = json.loads(out) if out.strip() else {}
    config = answer.get("config") or {}
    retro = (config.get("frame") or {}).get("retro") or {}
    return retro, [str(one) for one in config.get("notes") or []]


def test_k7_a_story_with_no_pass_fails_as_the_base(tmp_path, monkeypatch):
    """(K7) right behind the loop-2 stamp, a unit of another perimeter: the
    member story S-1.01 holds no review pass, and ``vsdd review show
    S-1.01`` answers as the base — exit 1 with the refusal line and no
    notice. The notice of a verification begun is the release perimeter's
    alone (ORCH-2413, (P2)(b))."""
    hub = _hub(tmp_path, monkeypatch, first=3, stamp=True)
    _wait()
    shown = _review_show(hub, "S-1.01")
    assert shown["exit"] == 1, shown
    answer = shown["answer"]
    assert answer["error"] == (
        "vsdd review show: no review pass is stored here for S-1.01"
        " (a story id, or <workflow>[.<subject>])."), shown
    assert answer["notice"] == "", shown
    assert answer["verdict"]["passes"] == 0, answer
    assert answer["verdict"]["reason"] == "no_result", answer


def test_k3_the_verify_units_own_line_is_the_base(tmp_path, monkeypatch):
    """(K3) the verify unit's own stuck line behind a second verification
    is the base's to the letter, before the close and behind it: the words
    that say which verification is counted are the hub's line's alone
    (ORCH-2412, (P3))."""
    from vsdd.state.surveys.packet import _stuck_lines

    root, head, moved, first_run = _k3_passes(tmp_path, monkeypatch)
    lines = [str(one) for one in _stuck_lines(root, first_run, CYCLE,
                                              own_unit=True)]
    loop_lines = [one for one in lines if one.startswith("- the verify loop")]
    assert loop_lines == [
        "- the verify loop: rounds used 2 of 3, passes counted 2",
    ], lines
    code, data, err = r457._checkpoint(root, first_run)
    assert code == 0, (err, data)
    lines = [str(one) for one in _stuck_lines(root, first_run, CYCLE,
                                              own_unit=True)]
    loop_lines = [one for one in lines if one.startswith("- the verify loop")]
    assert loop_lines == [
        "- the verify loop: rounds used 2 of 3, passes counted 2",
    ], lines


def test_k4_the_first_storing_alone_keeps_the_first_verdict(
        tmp_path, monkeypatch):
    """(K4) with the first run's checkpoint before the second survey: the
    run is left unclosed with its high finding open, and its checkpoint is
    the loop's first storing — the first verification's verdict goes under
    ``1``. The second run's checkpoint stores the loop's summary again and
    leaves ``1`` as it stands: the first verification's verdict at the
    first head, never the later loop's own earlier summary (ORCH-2398,
    (P4)(a)); the retro's rounds are the cycle's three."""
    root, head, moved, first_run = _second_open(tmp_path, monkeypatch)
    first_top = dict(r457._closure(root).get("verdict") or {})
    assert first_top.get("head") == head, first_top
    assert first_top.get("rounds_used") == 1, first_top
    high = _finding("code:no-public-module", "high", "src/math.py",
                    title="The public module is missing")
    _pass(root, first_run, moved, [high], loop=2, pass_no=1)
    support.use_rounds(monkeypatch, [_round(first_run, moved, 1)],
                       workflow="release")
    _wait()
    code, data, err = r457._checkpoint(root, first_run)
    assert code == 1, (err, data)
    assert data.get("status") == "partial", data
    per_loop = r457._closure(root).get("verdicts") or {}
    assert sorted(per_loop) == ["1", "2"], per_loop
    assert per_loop["1"] == first_top, per_loop
    _wait()
    code, survey, err = r457._survey(root)
    assert code == 0, (err, survey)
    next_run = survey["run_id"]
    assert next_run != first_run, survey
    _pass(root, next_run, moved, [], loop=2, pass_no=1)
    support.use_rounds(monkeypatch, [_round(first_run, moved, 1),
                                     _round(next_run, moved, 1)],
                       workflow="release")
    _wait()
    code, data, err = r457._checkpoint(root, next_run)
    assert code == 0, (err, data)
    closure = r457._closure(root)
    per_loop = closure.get("verdicts") or {}
    assert sorted(per_loop) == ["1", "2"], per_loop
    assert per_loop["1"]["head"] == head, per_loop["1"]
    assert per_loop["1"]["rounds_used"] == 1, per_loop["1"]
    assert per_loop["1"] == first_top, per_loop
    assert closure["verdict"]["rounds_used"] == 2, closure["verdict"]
    _wait()
    row = _release_row(root)
    assert row["rounds"] == 3, row


def test_a_first_verification_of_two_runs_keeps_no_map(
        tmp_path, monkeypatch):
    """The two runs of (K4) at a FIRST verification — the one world more
    the orchestrating session admitted for this guard, on the landed
    builders (K4) uses: a first run with one high finding, whose
    checkpoint leaves the cycle unverified and stores its summary, then a
    second run with a clean pass, whose checkpoint stores a summary again
    and closes. The closure carries no loop stamp and no per-loop map — a
    first verification's closure is the base's — and the retro's row is
    the top verdict's (ORCH-2398, (P4)(a))."""
    root = r457._prepare(tmp_path)
    head = sbp.head_of(root)
    r457._stand(monkeypatch, head)
    code, survey, err = r457._survey(root)
    assert code == 0, (err, survey)
    first_run = survey["run_id"]
    high = _finding("code:no-public-module", "high", "src/math.py",
                    title="The public module is missing")
    _pass(root, first_run, head, [high], loop=1, pass_no=1)
    support.use_rounds(monkeypatch, [_round(first_run, head, 1)],
                       workflow="release")
    _wait()
    code, data, err = r457._checkpoint(root, first_run)
    assert code == 1, (err, data)
    assert data.get("status") == "partial", data
    closure = r457._closure(root)
    assert (closure.get("verdict") or {}).get("rounds_used") == 1, closure
    assert "verdicts" not in closure, closure.get("verdicts")
    _wait()
    code, survey, err = r457._survey(root)
    assert code == 0, (err, survey)
    next_run = survey["run_id"]
    assert next_run != first_run, survey
    _pass(root, next_run, head, [], loop=1, pass_no=1)
    support.use_rounds(monkeypatch, [_round(first_run, head, 1),
                                     _round(next_run, head, 1)],
                       workflow="release")
    _wait()
    code, data, err = r457._checkpoint(root, next_run)
    assert code == 0, (err, data)
    assert data.get("status") == "needs_human", data
    closure = r457._closure(root)
    assert "loop" not in closure, sorted(closure)
    assert "verdicts" not in closure, closure.get("verdicts")
    top = closure.get("verdict") or {}
    assert top.get("passes") == 1, top
    assert top.get("rounds_used") == 2, top
    _wait()
    row = _release_row(root)
    assert row["passes"] == 1, row
    assert row["rounds"] == 2, row


def test_k7_a_faulting_loop_read_leaves_the_base_line(tmp_path, monkeypatch):
    """(K7) right behind the loop-2 stamp, with the read of the judged loop
    stood in to fault: the hub's loop line is the base's bare line, with no
    words on a verification (ORCH-2412, (P3): a read of it that faults
    leaves the base's line). The stand-in faults the packet's own read,
    which names the verify closure, and hands every other read on: the
    three count reads of the same function go through the same reader with
    the run's own workflow."""
    from vsdd.state import verdicts
    from vsdd.state.surveys.packet import _stuck_lines

    hub = _hub(tmp_path, monkeypatch, first=3, stamp=True)
    run = _begin_multi_run(hub)
    _wait()
    real = verdicts._judged_loop
    faulted = []

    def faulting(project, workflow, cycle=""):
        if workflow == "verify":
            faulted.append(workflow)
            raise OSError("the closure read faults (a stand-in)")
        return real(project, workflow, cycle)

    monkeypatch.setattr(verdicts, "_judged_loop", faulting)
    lines = [str(one) for one in _stuck_lines(hub, run, "c-1")]
    assert faulted == ["verify"], faulted
    loop_lines = [one for one in lines if one.startswith("- the multi loop")]
    assert loop_lines == [
        "- the multi loop: rounds used 0 of 3, passes counted 0",
    ], lines


def test_k3_a_top_verdict_that_is_no_object_is_not_kept(
        tmp_path, monkeypatch):
    """(K3) before the loop's first checkpoint the closure's top verdict is
    taken out through the store's own mutation of the closure record, so
    the write reads no object where the first verification's verdict
    stood: nothing is kept under ``1``, and the map holds the judged
    loop's key alone (ORCH-2398, (P4)(a): a top verdict that is no object
    is not kept)."""
    from vsdd.state.cycles import closure_update

    root, head, moved, first_run = _k3_passes(tmp_path, monkeypatch)
    closure_update(root, CYCLE, "verify", "",
                   lambda record: record.pop("verdict", None))
    assert "verdict" not in r457._closure(root), r457._closure(root)
    code, data, err = r457._checkpoint(root, first_run)
    assert code == 0, (err, data)
    closure = r457._closure(root)
    per_loop = closure.get("verdicts") or {}
    assert sorted(per_loop) == ["2"], per_loop
    assert closure["verdict"]["rounds_used"] == 2, closure["verdict"]


def test_k3_an_unusable_kept_count_is_not_measured(tmp_path, monkeypatch):
    """(K3) behind the close the kept first verdict's count is made
    unusable through the store's own mutation of the closure record: the
    release survey's retro holds no perimeter row and names the source not
    measured, with the reason in the notes — as an unusable count of the
    top verdict is treated (ORCH-2398, (P4)(b))."""
    from vsdd.state.cycles import closure_update

    root, head, moved, first_run = _k3_passes(tmp_path, monkeypatch)
    code, data, err = r457._checkpoint(root, first_run)
    assert code == 0, (err, data)

    def unusable(record: dict) -> None:
        kept = dict(record["verdicts"]["1"])
        kept["rounds_used"] = "x"
        record["verdicts"]["1"] = kept

    closure_update(root, CYCLE, "verify", "", unusable)
    _wait()
    retro, notes = _release_retro(root)
    assert retro.get("perimeters") == [], retro
    assert "perimeters" in (retro.get("not_measured") or []), retro
    assert ("the release facts: perimeters did not read: a closure verdict"
            " count is unusable: rounds") in notes, notes
