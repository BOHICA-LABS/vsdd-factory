"""ORCH-1364 (the close-out's round co-final-product-457): a verification
after a close is a new loop with its own rounds, and a run on a unit closed
at the stored verdict's head does no work and writes nothing.

The world is the landed harness of test_fix_release_decision_ref.py: the
real ``vsdd survey verify`` and ``vsdd checkpoint verify`` of the dispatcher
over the real store, the release gate's standing stood in, the measured
rounds stood in through the rounds source. The release gate's own round
writer (:func:`gate_release.record_round`) and reader
(:func:`gate_release.review_rounds`) play real here. No test starts a
session of any kind.

Counts measured on the base (a3f89bf5, 2026-12-10): a second verification of
a cycle was handed the first verification's ``rounds_used`` (1, then 2, then
3 of the cap 3 over four verifications, each after a move of the target), and
a checkpoint on a closed unit whose target equals the stored verdict's head
re-opened the release decision (``follows`` 0 to 1) and rewrote the closure's
verdict.
"""

from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

from tests.unit import story_progress
from tests.unit import survey_build_project as sbp
from tests.unit import verdicts_rest_fixtures as support

STORY, CYCLE = story_progress.STORY, story_progress.CYCLE
PROP = "prop-1"

#: The verify workflow's shipped script, read inside the tree next/ (the
#: tree is promoted to the repository's root at the cutover).
VERIFY_SCRIPT = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "workflows" / "verify.js"


def _git(root, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(root), *args], check=True,
                          capture_output=True, text=True)
    return done.stdout.strip()


def _round(run: str, head: str, no: int = 1) -> dict:
    """One passed measured round at ``head`` (the release row's shape)."""
    return {"run": run, "round": no, "sha": head, "passed": True,
            "findings": [], "needs": {"security": False, "ui": False},
            "batches": 0, "holdout": {"seed": "", "contracts": {}}}


def _prepare(tmp_path) -> Path:
    """The verify-ready project of the landed frames tests: the plan closed,
    the wave closed, the story admitted, the release gate standing."""
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {"w1": [STORY]})
    sbp.admit(root, CYCLE, STORY)
    sbp.wave_closed(root, "w1")
    return root


def _stand(monkeypatch, head: str) -> None:
    sbp.gr_stand_in(monkeypatch, standing={
        "ok": True, "error": "", "cycle": CYCLE, "sha": head,
        "base": "", "route": "standard", "required": (), "checks": {},
        "out_of_date": [], "complete": True, "proven": [PROP], "flaky": [],
    })


def _survey(root):
    code, out, err = sbp.vsdd(root, "survey", "verify", "--json")
    return code, (json.loads(out) if out.strip() else {}), err


def _checkpoint(root, run: str):
    code, out, err = sbp.vsdd(root, "checkpoint", "verify", "--run", run,
                              "--json")
    return code, (json.loads(out) if out.strip() else {}), err


def _one_pass(root, run: str, head: str, *, loop: int = 1) -> None:
    support.store_pass(root, run, head, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       loop_=loop, name=f"review-adversary-l{loop}-p1",
                       findings=[])


def _close_once(root, monkeypatch, head: str) -> dict:
    """One verify close through the real dispatcher: survey, one counted
    review pass at ``head``, the round stood in, the checkpoint."""
    _stand(monkeypatch, head)
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    run = survey["run_id"]
    _one_pass(root, run, head)
    support.use_rounds(monkeypatch, [_round(run, head)], workflow="release")
    code, data, err = _checkpoint(root, run)
    assert code == 0, (err, data)
    return data


def _move_target(root) -> str:
    _git(root, "-c", "user.email=m@example.invalid", "-c", "user.name=M",
         "commit", "-q", "--allow-empty", "-m", "the target moved once more")
    return _git(root, "rev-parse", "HEAD")


def _closure(root) -> dict:
    from vsdd.state.cycles import closure_read

    return closure_read(root, CYCLE, "verify", "") or {}


def _decision(root) -> dict:
    from vsdd.state.decisions import decision_read

    record = decision_read(root, f"release@{CYCLE}")
    return dict(record) if record is not None else {}


def _person(root, *args: str):
    from tests.unit.story_ready import run_vsdd

    return run_vsdd(root, *args, environ={"HOME": str(Path(root).parent)})


def test_a_second_verification_begins_its_own_loop(tmp_path, monkeypatch):
    """The rider's red test: a second verification after the target moved
    has three rounds. The survey stamps the closure's loop and hands the
    script the new loop's own count, 0 — the cap of three is each loop's
    own — where the base handed it the first verification's count."""
    root = _prepare(tmp_path)
    head = sbp.head_of(root)
    _close_once(root, monkeypatch, head)

    moved = _move_target(root)
    assert moved != head
    monkeypatch.undo()
    _stand(monkeypatch, moved)
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    # the loop rides config.frame, the object the survey's schema names: the
    # answer's top keys the relay would lose
    frame = survey["config"]["frame"]
    assert frame["loop"] == 2, survey
    assert "loop" not in survey, survey
    assert survey["rounds_used"] == 0, survey

    from vsdd.state import verdicts

    assert _closure(root).get("loop") == 2, _closure(root)
    assert verdicts.cap_of(root, "verify") == 3
    assert verdicts.cap_of(root, "verify") - survey["rounds_used"] == 3


def test_a_run_on_a_closed_unit_writes_nothing(tmp_path, monkeypatch):
    """The rider's red test: a verify run on a closed unit at the stored
    verdict's head writes no closure field and no decision field. The survey
    answers ``verified_at``; the script's run ends done with the one
    sentence; the closure and the release decision read as before. The
    world: the unit closed at the stored verdict's head, the release
    decision settled ``revise`` — the one settlement the row 17 reads
    beside ``stale`` and ``absent`` — and the frame's replay of the revise
    found nothing to redo, so the closure stands closed as the run
    begins."""
    root = _prepare(tmp_path)
    head = sbp.head_of(root)
    _close_once(root, monkeypatch, head)
    code, _out, _err = _person(root, "decide", "release", "hold", "--",
                               "The verdict is read first.")
    assert code == 0, (_out, _err)

    # the frame's granted replay runs and leaves the closure open (5.2's
    # (closed, revise) to open); what this test plays is the run after it:
    # the unit closed at the stored verdict's head again, its stage entries
    # stamped after the settlement, so the replay's clearing passes them
    from datetime import datetime, timedelta, timezone

    from vsdd.state.cycles import closure_update

    stamp = (datetime.now(timezone.utc) + timedelta(seconds=1)).strftime(
        "%Y-%m-%dT%H:%M:%SZ")

    def _reclose(record: dict) -> None:
        record["state"] = "closed"
        record["closed"] = stamp
        for entry in (record.get("stages") or {}).values():
            if isinstance(entry, dict) and entry.get("state", "") == "done":
                entry["at"] = stamp
        record["verdict"] = {"perimeter": "release", "subject": "",
                             "head": head, "passes": 1, "rounds_used": 1,
                             "outcome": "converged", "reason": "clean"}

    closure_update(root, CYCLE, "verify", "", _reclose)
    monkeypatch.undo()
    _stand(monkeypatch, head)
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    frame = survey["config"]["frame"]
    assert frame["verified_at"] == head, survey
    assert "loop" not in frame, survey
    # the answer's top carries neither key any more: the relay would lose them
    assert "verified_at" not in survey, survey
    assert "loop" not in survey, survey
    # the no-work answer names what waits: the settled release decision is
    # named by ``decisions``, never by ``waits`` (co-final-product-457-C1-2)
    assert frame["waits"] == [], survey
    assert "release" in survey["decisions"], survey
    assert "brief" in survey["decisions"], survey

    # the run's own span now holds a stage stamp, as the rerun the frame's
    # replay measured leaves the closure's own entries standing
    from vsdd.state.runs import run_read

    moved_stamp = str((run_read(root, survey["run_id"]) or {}).get("start",
                                                                    ""))

    def _restamp(record: dict) -> None:
        for entry in (record.get("stages") or {}).values():
            if isinstance(entry, dict) and entry.get("state", "") == "done":
                entry["at"] = moved_stamp

    closure_update(root, CYCLE, "verify", "", _restamp)

    before_closure = _closure(root)
    before_decision = _decision(root)
    run = survey["run_id"]
    monkeypatch.undo()
    support.use_rounds(monkeypatch, [], workflow="release")
    code, answer, err = _checkpoint(root, run)
    assert code == 0, (err, answer)
    assert answer["status"] == "done", answer
    assert [row["id"] for row in answer["decisions"]] == [], answer

    after_closure = _closure(root)
    after_decision = _decision(root)
    assert after_closure == before_closure, (
        "the closure changed", before_closure, after_closure)
    for key in ("opened", "follows", "status", "choice"):
        assert after_decision.get(key) == before_decision.get(key), key


def test_a_first_verification_answers_as_on_the_base(tmp_path, monkeypatch):
    """The rider's identity: a first verification answers as on the base in
    every count — no ``loop``, no ``verified_at`` in the answer, and a
    closure that carries no loop key, no per-loop verdicts, and no loop
    stamp on its round entries. The answer's ``config.frame`` holds exactly
    the base's keys, ``route``, ``first_release`` and ``required`` — 124 of
    the base's verify surveys hold exactly these (the measure of term (1),
    a3f89bf5, 2026-12-10) — and no key beside them."""
    root = _prepare(tmp_path)
    head = sbp.head_of(root)
    _stand(monkeypatch, head)
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    assert "loop" not in survey, survey
    assert "verified_at" not in survey, survey
    assert survey["rounds_used"] == 0, survey
    frame = survey["config"]["frame"]
    assert set(frame.keys()) == {"route", "first_release", "required"}, \
        survey

    _close_once(root, monkeypatch, head)
    closure = _closure(root)
    assert "loop" not in closure, closure
    assert "verdicts" not in closure, closure
    for entry in closure["stages"].values():
        if isinstance(entry, dict):
            assert "loop" not in entry, entry


def test_the_gate_round_count_reads_the_judged_loop(tmp_path):
    """The release gate's round count reads the judged loop alone
    (ORCH-1364): a closure stamped loop 2 reads its own rounds; the rounds
    of the loop before it stand in the closure under their number and are
    not counted again; a closure written without the loop — every closure
    the base wrote — reads whole, as it always did. The entries are written
    through the real ``record_round``, the reader is the real
    ``review_rounds``; no stand-in plays here."""
    from vsdd.gates import gate_release as gr
    from vsdd.state.cycles import closure_update

    root = _prepare(tmp_path)
    head = sbp.head_of(root)
    run = "r-457-loop1"
    gr.record_round(root, CYCLE, run, head, state="done", failed=[],
                    needs={"security": False, "ui": False}, batches=0,
                    holdout={"seed": "", "contracts": {}}, findings=[],
                    proven=[])
    run1b = "r-457-loop1b"
    gr.record_round(root, CYCLE, run1b, head, state="done", failed=[],
                    needs={"security": False, "ui": False}, batches=0,
                    holdout={"seed": "", "contracts": {}}, findings=[],
                    proven=[])
    # a closure the base wrote: no loop anywhere, every round reads
    rounds = gr.review_rounds(root, "")
    assert len(rounds) == 2, rounds
    assert [one["run"] for one in rounds] == [run, run1b], rounds
    assert all("loop" not in one for one in rounds), rounds

    # the survey's beginning of the second loop, then the gate's round of
    # that loop: the writer stamps what the closure carries
    closure_update(root, CYCLE, "verify", "",
                   lambda record: record.update({"loop": 2}))
    run2 = "r-457-loop2"
    gr.record_round(root, CYCLE, run2, head, state="done", failed=[],
                    needs={"security": False, "ui": False}, batches=0,
                    holdout={"seed": "", "contracts": {}}, findings=[],
                    proven=[])
    stages = _closure(root)["stages"]
    assert [one.get("loop") for one in stages.values()] == [None, None, 2], \
        stages

    rounds = gr.review_rounds(root, "")
    assert len(rounds) == 1, rounds
    assert rounds[0]["run"] == run2, rounds
    assert rounds[0]["round"] == 1, rounds

    # the stages of the loop before stand under their number, untouched
    assert [one.get("loop") for one in _closure(root)["stages"].values()] == \
        [None, None, 2], _closure(root)["stages"]


def test_the_verdicts_counts_read_the_judged_loop(tmp_path):
    """The verdicts' counts read the judged loop alone (ORCH-1364): at a
    closure stamped loop 2 whose own verdict is not written yet, the count
    against the cap is the new loop's 0 — not the closed loop's 3 — and a
    pass of the judged loop counts alone; the counts at loop 1 are the
    counts the base always gave."""
    from vsdd.gates import gate_release as gr
    from vsdd.state import verdicts
    from vsdd.state.cycles import closure_update
    from vsdd.state.runs import run_open

    root = _prepare(tmp_path)
    head = sbp.head_of(root)
    # the closed first verification: three rounds used, the verdict stored
    first = run_open(root, workflow="verify", cycle=CYCLE, session="sess-457",
                     stories=[])
    _one_pass(root, first["id"], head)
    gr.record_round(root, CYCLE, first["id"], head, state="done", failed=[],
                    needs={"security": False, "ui": False}, batches=0,
                    holdout={"seed": "", "contracts": {}}, findings=[],
                    proven=[])
    closure_update(root, CYCLE, "verify", "", lambda record: record.update({
        "state": "closed",
        "verdict": {"perimeter": "release", "subject": "", "head": head,
                    "passes": 1, "rounds_used": 3, "outcome": "converged",
                    "reason": "clean"},
    }))
    assert verdicts.rounds_used(root, "", workflow="verify") == 3
    assert verdicts.passes_used(root, "", workflow="verify") == 1

    # the survey begins loop 2; nothing of the loop has run yet
    closure_update(root, CYCLE, "verify", "",
                   lambda record: record.update({"loop": 2}))
    assert verdicts.rounds_used(root, "", workflow="verify") == 0, (
        "the judged loop's own count is 0: the cap of three is each loop's "
        "own")
    assert verdicts.passes_used(root, "", workflow="verify") == 0

    # one pass of the judged loop: its own count is 1
    second = run_open(root, workflow="verify", cycle=CYCLE, session="sess-457b",
                      stories=[])
    _one_pass(root, second["id"], head, loop=2)
    assert verdicts.passes_used(root, "", workflow="verify") == 1
    assert verdicts.rounds_used(root, "", workflow="verify") == 1

    # the counts at loop 1 are the base's: the stamp gone, the closed
    # verification's three stand again
    closure_update(root, CYCLE, "verify", "",
                   lambda record: record.pop("loop", None))
    assert verdicts.rounds_used(root, "", workflow="verify") == 3
    assert verdicts.passes_used(root, "", workflow="verify") == 1


def test_the_verify_script_carries_the_loop_wiring():
    """The shipped script consumes the survey's loop and answers the
    verified-at survey: the loop the steps carry is the survey's, its
    default is 1, and the short-circuit that ends the run done before any
    step stands before the run's first gate round. The three ride
    ``config.frame`` — the object the survey's schema names — and nowhere
    else: the relay drops an answer's top key the schema does not name.
    The script's own behaviour tests are the node suite's (tests/workflows/
    verify.test.mjs); this pin holds the wiring beside them."""
    source = VERIFY_SCRIPT.read_text(encoding="utf-8")
    assert "let LOOP = 1" in source, "the loop's own default is 1"
    assert "Number(s.loop)" not in source, (
        "the answer's top key is read no more: the relay loses it")
    assert "Number(FRAME_VALUES.loop)" in source, \
        "the loop comes from config.frame"
    assert "if (FRAME_VALUES.verified_at) {" in source, \
        "the no-work short-circuit"
    short = source[source.index("if (FRAME_VALUES.verified_at) {"):]
    short = short[:short.index("return await end")]
    assert "FRAME_VALUES.waits" in short, \
        "the sentence names the waiting decisions config.frame names"
    assert "s.decisions" not in short, \
        "the settled decisions are not what the sentence names"
    assert source.index("let LOOP = 1") < source.index("await askSurvey()")
    # the short-circuit stands before the run's first measured round
    assert source.index("if (FRAME_VALUES.verified_at) {") < \
        source.index("baseline-r${k}")


def test_the_close_stands_down_only_at_the_stored_head(tmp_path,
                                                       monkeypatch):
    """The stand-down's own edge: a closed unit whose target has moved is
    closed by the second verification's own verdict — the close is the
    close's, the decision opens as on the base, and no stand-down takes
    it."""
    root = _prepare(tmp_path)
    head = sbp.head_of(root)
    _close_once(root, monkeypatch, head)

    moved = _move_target(root)
    monkeypatch.undo()
    _stand(monkeypatch, moved)
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    assert survey["config"]["frame"]["loop"] == 2, survey
    run = survey["run_id"]
    _one_pass(root, run, moved, loop=2)
    support.use_rounds(monkeypatch, [_round(run, moved)], workflow="release")
    code, data, err = _checkpoint(root, run)
    assert code == 0, (err, data)
    assert [row["id"] for row in data["decisions"]] == ["release"], data

    from vsdd.state.decisions import decision_read

    record = decision_read(root, f"release@{CYCLE}")
    assert record["status"] == "open", record
    assert record["digest"] == moved, record
    closure = _closure(root)
    assert closure.get("verdict", {}).get("head") == moved, closure


# --------------------------------------------------------------- the r2 worlds
#
# The two worlds of the round's confirmer (world `both` here, world `moves`
# below), played with the landed harness alone and paced one run a second
# where a figure of the stuck rule is read.


def _finding() -> dict:
    """The one blocking finding F-1, the shape the confirmer's play used."""
    return {"key": "F-1", "title": "the code is wrong (F-1)",
            "severity": "high", "category": "code", "scope": "system",
            "owner": "implementer",
            "location": {"path": "tally/spread.py", "line_start": 1,
                         "line_end": 2},
            "spec_ref": "SS-01.md (line 10)", "repro": "",
            "observed": "it fails", "expected": "it works"}


def _one_pass_finding(root, run: str, head: str, loop: int) -> None:
    """One review pass that raises F-1, stored at ``loop``."""
    support.store_pass(root, run, head, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       loop_=loop, name=f"review-adversary-l{loop}-p1",
                       findings=[_finding()])


def _failed_round(run: str, head: str) -> dict:
    """One failed measured round that raises F-1."""
    round_ = _round(run, head)
    round_["passed"] = False
    round_["findings"] = [_finding()]
    return round_


def test_a_loop_that_did_not_close_goes_on_with_its_own_count(tmp_path,
                                                              monkeypatch):
    """World `both`, the cure's own figures (r2 (f)(i)): behind a first
    close, a run of the continued loop whose round failed answers ``partial``
    with the base's error; the survey again at the head names no
    verified-at, names the loop and hands the failed round's own count; that
    run's checkpoint does not answer ``done``. On ``since`` every one of
    those figures answered the no-work answer and ``done``."""
    root = _prepare(tmp_path)
    head = sbp.head_of(root)
    _close_once(root, monkeypatch, head)

    moved = _move_target(root)
    monkeypatch.undo()
    _stand(monkeypatch, moved)
    time.sleep(1.1)
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    frame = survey["config"]["frame"]
    assert frame["loop"] == 2, survey
    assert survey["rounds_used"] == 0, survey
    run = survey["run_id"]
    _one_pass_finding(root, run, moved, 2)
    support.use_rounds(monkeypatch, [_failed_round(run, moved)],
                       workflow="release")
    code, data, err = _checkpoint(root, run)
    assert data["ok"] is False, data
    assert data["status"] == "partial", data
    assert data["error"] == ("the review verdict is failed (no_result): "
                             "the cycle is not verified"), data

    # the survey again at the head: the loop is continued under its number,
    # the failed round counts, no verified-at is named
    monkeypatch.undo()
    _stand(monkeypatch, moved)
    time.sleep(1.1)
    code, survey2, err = _survey(root)
    assert code == 0, (err, survey2)
    frame2 = survey2["config"]["frame"]
    assert "verified_at" not in frame2, survey2
    assert frame2["loop"] == 2, survey2
    assert survey2["rounds_used"] == 1, survey2
    support.use_rounds(monkeypatch, [], workflow="release")
    code, data2, err = _checkpoint(root, survey2["run_id"])
    assert data2["status"] != "done", data2


def test_the_cap_bounds_a_loop_that_never_closed_verified(tmp_path,
                                                          monkeypatch):
    """World `moves`, the cure's own figures (r2 (f)(ii)): every run behind
    the first close is named loop 2 — a loop that does not converge is
    continued, never begun again — the counts handed are 0, 1 and 2, no
    checkpoint answers ``done``, the stuck rule's ``blocked.verify`` stands
    open behind the third run and the fourth survey is refused with it."""
    root = _prepare(tmp_path)
    head = sbp.head_of(root)
    _close_once(root, monkeypatch, head)

    counts: list = []
    for n in range(1, 5):
        moved = _move_target(root)
        monkeypatch.undo()
        _stand(monkeypatch, moved)
        time.sleep(1.1)
        code, survey, err = _survey(root)
        if n == 4:
            assert code == 1, (err, survey)
            assert "blocked.verify" in survey.get("error", ""), survey
            break
        assert code == 0, (err, survey)
        frame = survey["config"]["frame"]
        assert frame["loop"] == 2, (n, survey)
        counts.append(survey["rounds_used"])
        run = survey["run_id"]
        _one_pass_finding(root, run, moved, 2)
        support.use_rounds(monkeypatch, [_failed_round(run, moved)],
                           workflow="release")
        time.sleep(1.1)
        code, data, err = _checkpoint(root, run)
        assert data["status"] != "done", (n, data)
        if n == 3:
            assert [row["id"] for row in data["decisions"]] == \
                ["blocked.verify"], data
    assert counts == [0, 1, 2], counts


def test_a_loop_that_closed_verified_begins_the_next_one(tmp_path,
                                                         monkeypatch):
    """(r2 (f)(iii)): behind a first close and a move, a run of loop 2 that
    converges closes at its own head — the close's own fact stands there —
    and one more move begins loop 3 with its own count, 0, the beginning a
    closed loop earns."""
    root = _prepare(tmp_path)
    head = sbp.head_of(root)
    _close_once(root, monkeypatch, head)

    moved = _move_target(root)
    monkeypatch.undo()
    _stand(monkeypatch, moved)
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    run = survey["run_id"]
    support.store_pass(root, run, moved, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       loop_=2, name="review-adversary-l2-p1", findings=[])
    support.use_rounds(monkeypatch, [_round(run, moved)], workflow="release")
    code, data, err = _checkpoint(root, run)
    assert [row["id"] for row in data["decisions"]] == ["release"], data

    moved2 = _move_target(root)
    monkeypatch.undo()
    _stand(monkeypatch, moved2)
    code, survey2, err = _survey(root)
    assert code == 0, (err, survey2)
    frame2 = survey2["config"]["frame"]
    assert frame2["loop"] == 3, survey2
    assert survey2["rounds_used"] == 0, survey2


def test_a_rerun_after_a_failed_round_at_the_closed_head(tmp_path,
                                                         monkeypatch):
    """C1-1's own case, cured: a close at the head, then a run at that very
    head whose measured round fails — the checkpoint writes the failed
    verdict at the head the close bound and closes nothing — then a rerun:
    no verified-at, the loop continued under its number, as the base
    answers. The verdict a run wrote without closing is no close, whatever
    head it carries."""
    root = _prepare(tmp_path)
    head = sbp.head_of(root)
    _close_once(root, monkeypatch, head)

    moved = _move_target(root)
    monkeypatch.undo()
    _stand(monkeypatch, moved)
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    run = survey["run_id"]
    support.store_pass(root, run, moved, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       loop_=2, name="review-adversary-l2-p1", findings=[])
    support.use_rounds(monkeypatch, [_round(run, moved)], workflow="release")
    code, data, err = _checkpoint(root, run)
    assert [row["id"] for row in data["decisions"]] == ["release"], data
    # the person settles the fresh decision: an open one at the head sends
    # the survey to the person's answer first (row 17's last clause). The
    # frame's granted replay leaves the closure open (5.2's (closed, revise)
    # to open); the unit is closed again at the stored verdict's head, the
    # means of the unit's own test_a_run_on_a_closed_unit_writes_nothing
    code, _out, _err = _person(root, "decide", "release", "hold", "--",
                               "The verdict is read first.")
    assert code == 0, (_out, _err)
    from datetime import datetime, timedelta, timezone

    from vsdd.state.cycles import closure_update

    stamp = (datetime.now(timezone.utc) + timedelta(seconds=1)).strftime(
        "%Y-%m-%dT%H:%M:%SZ")

    def _reclose(record: dict) -> None:
        record["state"] = "closed"
        record["closed"] = stamp
        own = {"perimeter": "release", "subject": "", "head": moved,
               "passes": 1, "rounds_used": 1, "outcome": "converged",
               "reason": "clean"}
        record["verdict"] = dict(own)
        per_loop = record.setdefault("verdicts", {})
        if isinstance(per_loop, dict):
            per_loop["2"] = dict(own)
        for entry in (record.get("stages") or {}).values():
            if isinstance(entry, dict) and entry.get("state", "") == "done":
                entry["at"] = stamp

    closure_update(root, CYCLE, "verify", "", _reclose)

    # the no-work run at the closed head
    monkeypatch.undo()
    _stand(monkeypatch, moved)
    code, survey2, err = _survey(root)
    assert code == 0, (err, survey2)
    frame2 = survey2["config"]["frame"]
    assert frame2["verified_at"] == moved, survey2
    assert "loop" not in frame2, survey2

    # its measured round fails: the stand-down protects the close and the
    # hook writes the failed verdict at the head the close bound — laid here
    # as the hook leaves it (the run whose measured round failed opens the
    # stuck rule's decision in this spare world, whose settlement is the
    # person's, and the rerun answers the same beside it)
    failed = {"perimeter": "release", "subject": "", "head": moved,
              "passes": 1, "rounds_used": 2, "outcome": "failed",
              "reason": "no_result"}
    closure_update(root, CYCLE, "verify", "", lambda record: record.update({
        "verdict": dict(failed),
        "verdicts": {"2": dict(failed)},
    }))

    # the rerun: the failed verdict is no close, whatever head it carries
    monkeypatch.undo()
    _stand(monkeypatch, moved)
    time.sleep(1.1)
    code, survey3, err = _survey(root)
    assert code == 0, (err, survey3)
    frame3 = survey3["config"]["frame"]
    assert "verified_at" not in frame3, survey3
    assert frame3["loop"] == 2, survey3
    assert survey3["rounds_used"] == 2, survey3


def test_the_stored_head_answers_only_where_the_close_bound_it(tmp_path,
                                                               monkeypatch):
    """(r2 (f)(iv)): behind a first close, a run of loop 2 whose verdict
    converges while the close holds — a tag named as the integration
    branch, the means of
    test_fix_release_decision_ref.py::test_the_close_holds_when_the_ref_does_not_name_the_commit —
    has no release decision bound to its head: the survey again at that
    head names no verified-at and continues the loop. The verdict alone,
    converged at the head, is not the close's own fact."""
    root = _prepare(tmp_path)
    head = sbp.head_of(root)
    _close_once(root, monkeypatch, head)

    tagged = _move_target(root)
    moved2 = _move_target(root)
    # the tag shadows the branch: the target reads the tagged commit, the
    # binding ref names the branch's tip — the close holds
    _git(root, "tag", "-f", "develop", tagged)
    monkeypatch.undo()
    _stand(monkeypatch, moved2)
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    frame = survey["config"]["frame"]
    assert frame["loop"] == 2, survey
    run = survey["run_id"]
    support.store_pass(root, run, moved2, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       loop_=2, name="review-adversary-l2-p1", findings=[])
    support.use_rounds(monkeypatch, [_round(run, moved2)], workflow="release")
    code, data, err = _checkpoint(root, run)
    assert data["status"] == "partial", data
    assert "the release decision is not opened" in data["error"], data
    assert [row["id"] for row in data["decisions"]] == [], data

    # the survey again at the tagged head: the verdict converged at it, no
    # release decision binds it — no verified-at, the loop goes on
    monkeypatch.undo()
    _stand(monkeypatch, moved2)
    code, survey2, err = _survey(root)
    assert code == 0, (err, survey2)
    frame2 = survey2["config"]["frame"]
    assert "verified_at" not in frame2, survey2
    assert frame2["loop"] == 2, survey2
    assert survey2["rounds_used"] == 1, survey2


def test_a_later_loops_checkpoint_writes_that_loops_verdict(tmp_path,
                                                            monkeypatch):
    """(r2 (P3)(a)): a later loop's checkpoint writes that loop's verdict
    under its number — the closure's ``verdicts`` entry for the loop equals
    the closure's own ``verdict`` — so the counts of the loop now judged
    read the judged loop's own verdict alone."""
    root = _prepare(tmp_path)
    head = sbp.head_of(root)
    _close_once(root, monkeypatch, head)

    moved = _move_target(root)
    monkeypatch.undo()
    _stand(monkeypatch, moved)
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    assert survey["config"]["frame"]["loop"] == 2, survey
    run = survey["run_id"]
    support.store_pass(root, run, moved, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       loop_=2, name="review-adversary-l2-p1", findings=[])
    support.use_rounds(monkeypatch, [_round(run, moved)], workflow="release")
    code, data, err = _checkpoint(root, run)
    assert code == 0, (err, data)
    closure = _closure(root)
    assert closure["verdict"]["head"] == moved, closure
    assert closure["verdicts"]["2"] == closure["verdict"], closure


def test_a_failed_round_without_a_review_record_counts(tmp_path, monkeypatch):
    """(r2 (P3)(b)): a loop-2 run whose measured round failed with no
    review record counts against that loop's cap:
    :func:`verdicts.rounds_used` reads 1 at loop 2, and the survey the run's
    checkpoint follows at the head hands that loop's own count, 1, and names
    the loop it continues in ``config.frame`` (the base hands the same 1 and
    names no loop: a3f89bf5, measured 2026-12-11)."""
    from vsdd.state import verdicts

    root = _prepare(tmp_path)
    head = sbp.head_of(root)
    _close_once(root, monkeypatch, head)

    moved = _move_target(root)
    monkeypatch.undo()
    _stand(monkeypatch, moved)
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    assert survey["config"]["frame"]["loop"] == 2, survey
    run = survey["run_id"]
    support.use_rounds(monkeypatch, [_failed_round(run, moved)],
                       workflow="release")
    assert verdicts.rounds_used(root, "", workflow="verify",
                                cycle=CYCLE) == 1
    code, data, err = _checkpoint(root, run)
    assert data["status"] == "partial", data
    assert "the review verdict is failed" in data["error"], data
    assert [row["id"] for row in data["decisions"]] == [], data

    # the next survey at the head: the failed round without a review record
    # is the loop's own count, and the loop goes on under its number
    monkeypatch.undo()
    _stand(monkeypatch, moved)
    time.sleep(1.1)
    code, survey2, err = _survey(root)
    assert code == 0, (err, survey2)
    frame2 = survey2["config"]["frame"]
    assert frame2["loop"] == 2, survey2
    assert survey2["rounds_used"] == 1, survey2


def test_the_release_decision_binds_the_verdicts_head(tmp_path, monkeypatch):
    """(r2 (f)(iv)'s state, realized where the hook writes it: the close's
    binding slip (a tag named as the integration branch) stands BEFORE the
    close reads the verdict, so a slipped run leaves no verdict of its own;
    the state the digest guards — a later loop's verdict converged in the
    closure while the release decision still binds the head it opened at —
    is laid as a hold the close's story line left behind, through the
    landed closure updater the unit's own tests use. The survey again at
    the head names no verified-at and continues the loop: the verdict is
    not the close's own fact until a release decision binds its head."""
    from vsdd.state.cycles import closure_update

    root = _prepare(tmp_path)
    head = sbp.head_of(root)
    _close_once(root, monkeypatch, head)

    moved = _move_target(root)
    monkeypatch.undo()
    _stand(monkeypatch, moved)
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    assert survey["config"]["frame"]["loop"] == 2, survey
    # the story the close refuses on: admitted by a run, neither delivered
    # nor descoped — the close reads the verdict, then holds on the story
    sbp.admit(root, CYCLE, STORY, admitted_by=survey["run_id"])
    run = survey["run_id"]
    support.store_pass(root, run, moved, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       loop_=2, name="review-adversary-l2-p1", findings=[])
    support.use_rounds(monkeypatch, [_round(run, moved)], workflow="release")
    code, data, err = _checkpoint(root, run)
    assert data["status"] in ("partial", "blocked"), data
    assert "release" not in [row["id"] for row in data["decisions"]], data
    closure = _closure(root)
    assert closure["verdicts"]["2"]["head"] == moved, closure
    assert closure["verdicts"]["2"]["outcome"] == "converged", closure

    # the survey again at the head: the verdict converged at it, the release
    # decision still binds the first head — no verified-at, the loop goes on
    monkeypatch.undo()
    _stand(monkeypatch, moved)
    code, survey2, err = _survey(root)
    assert code == 0, (err, survey2)
    frame2 = survey2["config"]["frame"]
    assert "verified_at" not in frame2, survey2
    assert frame2["loop"] == 2, survey2
    assert survey2["rounds_used"] == 1, survey2

    # and where the release decision is the stale first close's — the same
    # state laid for a head the decision never bound — the verified-at
    # answer is not given either: the digest, not the head, decides
    closure_update(root, CYCLE, "verify", "", lambda record: record.update({
        "verdict": dict(record["verdicts"]["2"]),
    }))
    moved2 = _move_target(root)
    monkeypatch.undo()
    _stand(monkeypatch, moved2)
    code, survey3, err = _survey(root)
    assert code == 0, (err, survey3)
    frame3 = survey3["config"]["frame"]
    assert "verified_at" not in frame3, survey3
    assert frame3["loop"] == 2, survey3


# --------------------------------------------------------- the r3 pass worlds
#
# The frame's guard and the readings' tests, on the landed harness alone.


def _cap_finding() -> dict:
    """The anchored finding of the code raised to the cap, the shape the
    landed test_the_cap_names_the_owner_and_no_page plays."""
    return {"key": "code:tally/spread.py:still-raises-the-builtin-message",
            "title": "spread still raises the builtin message",
            "severity": "high", "category": "code", "scope": "system",
            "owner": "implementer",
            "location": {"path": "tally/spread.py", "line_start": 1,
                         "line_end": 2},
            "spec_ref": "BC-1.01.003", "repro": "",
            "observed": "the code raises its own message",
            "expected": "the builtin message is kept"}


def _close_with(root, monkeypatch, findings, *, head: str, cap: bool = False):
    """One verify close through the real dispatcher at ``head``: the landed
    builder of test_fix_release_decision_ref.py, written again here (that
    file's own line stands untouched). With ``cap`` a pass is stored for
    every round the loop may use and one more, so the tool's verdict reads
    the cap."""
    _stand(monkeypatch, head)
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    run = survey["run_id"]
    passes = 1
    if cap:
        from vsdd.state import verdicts

        passes = int(verdicts.cap_of(root, "verify") or 3) + 1
    rounds = []
    for one in range(1, passes + 1):
        support.store_pass(root, run, head, "", workflow="verify",
                           method="review-system",
                           agent_type="vsdd-factory:adversary", pass_=one,
                           name=f"review-adversary-l1-p{one}",
                           findings=[dict(finding) for finding in findings])
        rounds.append(dict(_round(run, head), round=one))
    support.use_rounds(monkeypatch, rounds, workflow="release")
    return _checkpoint(root, run)


def test_the_release_survey_behind_a_verified_close_answers_as_the_base(
        tmp_path, monkeypatch):
    """The frame's guard, cell (a) of the r3 pass's (P1): behind the kept
    first close and the person's approval, with the target unmoved, the
    RELEASE survey answers as the base answers it in the same world
    (a3f89bf5, played 2026-12-11: the answer's ``config.frame`` holds
    exactly ``commit``, ``ref``, ``released`` and ``retro``, the rounds used
    are the base's 0, the verify closure's bytes are the same behind the
    survey as before it) — the verify loop's row writes nothing in a frame
    that is not the verify's. On ``since``, before the guard, the row wrote
    ``verified_at`` and ``waits`` into the release survey's frame beside
    them."""
    root = _prepare(tmp_path)
    head = sbp.head_of(root)
    _close_once(root, monkeypatch, head)
    code, _out, _err = _person(root, "decide", "release", "approve",
                               "--json")
    assert code == 0, (_out, _err)
    before = _closure(root)
    closure = Path(root) / ".factory" / "cycles" / CYCLE / "units" \
        / "verify.json"
    before_bytes = closure.read_bytes()

    code, out, err = sbp.vsdd(root, "survey", "release", "--json")
    assert code == 0, (err, out)
    survey = json.loads(out)
    frame = survey["config"]["frame"]
    assert set(frame.keys()) == {"commit", "ref", "released", "retro"}, \
        survey
    assert survey["rounds_used"] == 0, survey
    after_bytes = closure.read_bytes()
    assert after_bytes == before_bytes, (before_bytes, after_bytes)
    from vsdd.state.cycles import closure_read

    after = closure_read(root, CYCLE, "verify", "") or {}
    assert after == before, (before, after)


def test_a_blocked_close_at_the_cap_is_no_verified_close(tmp_path,
                                                         monkeypatch):
    """A blocked verdict is no verified close (the r3 pass's (P2)(1)): loop
    1 run to the cap with failed rounds, the blocked verdict closes with the
    release decision bound to that head — and the survey behind a move of
    the target begins no second loop and hands the first loop's own count,
    4, as the base hands it in the same world (a3f89bf5, played
    2026-12-11); at that head the survey is answered by its precondition
    while the release decision reads open, on every tree. Under the row that
    widens the outcome's condition, the blocked close reads as a verified
    one and the survey behind the move begins loop 2 at nought."""
    root = _prepare(tmp_path)
    head = sbp.head_of(root)
    code, data, err = _close_with(root, monkeypatch, [_cap_finding()],
                                  head=head, cap=True)
    assert code == 0, (err, data)
    from vsdd.state import verdicts

    tool = verdicts.verdict(root, "", workflow="verify")
    assert (tool["outcome"], tool["reason"]) == ("blocked", "cap"), tool

    # the survey at the closed head: the base's answer is the precondition's
    # refusal, the release decision reads open, no run begins
    _stand(monkeypatch, head)
    code, survey, err = _survey(root)
    assert code == 1, (err, survey)
    assert survey["error"] == "verify_ready: the release decision is open", \
        survey

    # behind the move: no second loop, the first loop's own count
    moved = _move_target(root)
    monkeypatch.undo()
    _stand(monkeypatch, moved)
    time.sleep(1.1)
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    frame = survey["config"]["frame"]
    assert "loop" not in frame, survey
    assert "verified_at" not in frame, survey
    assert set(frame.keys()) == {"route", "first_release", "required"}, \
        survey
    assert survey["rounds_used"] == 4, survey
    closure = _closure(root)
    assert "loop" not in closure, closure


def test_a_reopened_closure_closes_again_as_the_base(tmp_path, monkeypatch):
    """The closure's state condition (the r3 pass's (P2)(2)): the world of
    the unit's own test_a_run_on_a_closed_unit_writes_nothing without its
    hand re-close — the first close, the person's hold, and the run the
    frame's replay leaves with the closure open — closes again as on the
    base (a3f89bf5, played 2026-12-11): the survey answers as the base's, no
    verified-at and no loop, and the checkpoint does not answer ``done``:
    the close runs, the release decision is opened again and its ``follows``
    moves. Under the row that asks no state, the rerun answers the no-work
    verified-at and ``done`` on a closure the person's hold reopened.

    The world is paced as the unit's kept play is paced: 1.1 seconds
    between the close, the hold and the rerun, and nowhere else. The store
    stamps to the second: unpaced, the rerun can begin in the second of
    the hold, and the product then answers its checkpoint ``failed
    (no_result)``, on the base and on this tree alike (the class ORCH-2324
    holds; measured 2026-12-11: unpaced, 7 of 20 plays red on this tree
    and 5 of 20 on the base, a3f89bf5). The pauses move when the test's two
    runs fall and nothing it asserts."""
    root = _prepare(tmp_path)
    head = sbp.head_of(root)
    _close_once(root, monkeypatch, head)
    time.sleep(1.1)
    code, _out, _err = _person(root, "decide", "release", "hold", "--",
                               "The verdict is read first.")
    assert code == 0, (_out, _err)

    # the frame's granted replay runs and leaves the closure open (5.2's
    # (closed, revise) to open): the run after it answers as the base's
    monkeypatch.undo()
    _stand(monkeypatch, head)
    time.sleep(1.1)
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    frame = survey["config"]["frame"]
    assert set(frame.keys()) == {"route", "first_release", "required"}, \
        survey
    assert "verified_at" not in frame, survey
    assert "loop" not in frame, survey
    before = _decision(root)

    run = survey["run_id"]
    _one_pass(root, run, head)
    support.use_rounds(monkeypatch, [_round(run, head)], workflow="release")
    code, answer, err = _checkpoint(root, run)
    assert code == 0, (err, answer)
    assert answer["status"] == "needs_human", answer
    assert [row["id"] for row in answer["decisions"]] == ["release"], answer
    after = _decision(root)
    assert after["status"] == "open", after
    assert after["follows"] == before["follows"] + 1, (before, after)
    assert _closure(root).get("state") == "closed", _closure(root)
