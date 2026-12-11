"""The round co-final-product-471: the verify survey's close reads its
verdict at the judged cycle (ORCH-2311).

Measured on the base c1097616 (2026-12-11, the real survey of two cycles,
no stand-in round source — the rounds are the ones the real perimeter
gives, written by ``gate_release.record_round`` and read by the real
``gate_release.review_rounds``): the product cycle's verify run with one
clean pass and one passed round closes verified (exit 0, ``the cycle is
verified at``) while it is the only cycle; with a hotfix cycle opened
beside it — the product's own ``cycle_open`` — and the hotfix's verify run
begun a whole second later, holding one clean pass, the SAME close answered
exit 1, ``the review verdict is failed (no_result): the cycle is not
verified``, although the judged cycle's own scoped read converges clean:
the unscoped read at the close sweeps the other cycle's records in, a
second loop-1 entry of the merged records displaces the judged cycle's own
verdict, and the close's answer moves with the other cycle's run. The cure
names the judged cycle in the close's read (``cycle=ctx.cycle``, as the
packet's readers of the rounds of co-final-product-412, 446 and 453 do).

Worlds through the landed builders (``test_co_final_product_453_round``'s
verify world, the run opener and the pass store; ``record_round`` of the
real release gate; the real ``vsdd checkpoint verify``): the red world, the
played blocking world as the cure's guard, the one-cycle bound, and the
fallback loop choice of ``_earlier_pass_lines``
(co-final-product-453-C2-1), which stands in the world of the kept cell c8:
the closure carries no stamp, so the judged loop is the first, and the
second run's one pass of loop 2 stands beside the first run's two passes of
loop 1.

The second pass (co-final-product-471-r2) and its levelling mark: the
closure's stored verdict in the red world (the kept cell c3); the
two-closures world of the kept cells c5 and c6 (the red world with the
hotfix run's own measured round recorded by the real ``record_round`` under
the hotfix cycle), clean and with a blocking finding of the judged cycle;
the ordinary second verification (the cell c2 of the round
co-final-product-470, on the builders of the landed round
co-final-product-457), alone and, as the one composition of two kept
worlds, beside a hotfix cycle that holds a verify closure of its own
(ORCH-2414). No case starts a session, reaches a network or reads above the
``next/`` tree."""

from __future__ import annotations

import json
import time

from tests.unit import survey_build_project as sbp
from tests.unit import survey_plan_project as spp
from tests.unit.test_co_final_product_453_round import (
    _open_run,
    _store_verify_pass,
    _verify_finding,
    _verify_world,
)

CYCLE = sbp.CYCLE


def _world_with_real_rounds(tmp_path, monkeypatch):
    """The landed verify world, with the REAL round source standing: the
    landed ``_verify_world`` stands the release gate's promise in, and its
    ``review_rounds`` stand-in is put back to the real reader, so the
    measured rounds are the ones the real perimeter gives."""
    import vsdd.gates.gate_release as GR

    real_review_rounds = GR.review_rounds
    root = _verify_world(tmp_path, monkeypatch)
    monkeypatch.setattr(GR, "review_rounds", real_review_rounds)
    return root


def _store_pass(root, run, findings, *, loop=1, pass_no=1):
    """One verify review pass stored as a run stores it, at the loop the
    pass runs in (the prelude names each loop's adversary afresh)."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store

    head = head_sha(root)
    steps_store.store_step(root, {
        "step": {"run": run, "name": f"review-adversary-l1-p{pass_no}",
                 "workflow": "verify", "subject": "", "method": "review-system",
                 "loop": loop, "pass": pass_no, "attempt": 1},
        "status": "done", "summary": "", "head": head, "artifacts": [],
        "gates": [],
        "data": {"reviewed_sha": head, "findings": findings,
                 "claim_checks": [],
                 "coverage": [{"item": "AC-1", "state": "checked",
                               "note": ""}]}},
        "vsdd-factory:adversary", head)


def _record_round(root, run):
    """One passed measured round through the real writer of the release
    gate: the rounds the real perimeter gives, none stood in."""
    import vsdd.gates.gate_release as GR

    GR.record_round(root, CYCLE, run, sbp.head_of(root), state="done",
                    failed=[], needs={"security": False, "ui": False},
                    batches=0, holdout={"seed": "", "contracts": {}},
                    findings=[], proven=[])


def _open_hotfix_run(root):
    """A hotfix cycle opened by the product's own ``cycle_open``, and its
    verify run begun a whole second later (two runs begun in one second
    have no defined order: ORCH-993) holding one clean pass."""
    from vsdd.state import locks
    from vsdd.state.cycles import cycle_open
    from vsdd.state.requests import request_new

    request = request_new(root, title="the hotfix", body="a leak ships")
    opened = cycle_open(root, kind="hotfix", title="the hotfix",
                        request=str(request["id"]))
    hotfix = str(opened.get("id", ""))
    time.sleep(1.1)
    begun = locks.run_begin(root,
                            scope=locks.lock_scope(root, branch="hotfix-1"),
                            workflow="verify", subject="",
                            session=spp.SESSION_ID, cycle=hotfix)
    assert begun.get("ok"), begun
    run = begun.get("run")
    run_id = str(run["id"] if isinstance(run, dict) else run)
    _store_verify_pass(root, run_id, "review-system", 1, [])
    return hotfix, run_id


def _named_probe(root):
    """The verdict store asked at the judged cycle — the read the close's
    own answer is held against."""
    from vsdd.state import verdicts

    verdict = verdicts.verdict(root, "", workflow="verify", cycle=CYCLE)
    return {key: verdict.get(key) for key in
            ("outcome", "reason", "passes", "rounds_used")}


def _close_product_run(root, run):
    code, out, err = sbp.vsdd(root, "checkpoint", "verify", "--run", run,
                              "--json")
    data = json.loads(out) if out.strip() else {}
    packet = (root / ".factory" / "cycles" / CYCLE / "decisions"
              / "release.md")
    return {
        "exit": code,
        "data": data,
        "packet": packet.read_text(encoding="utf-8")
        if packet.exists() else "",
    }


def test_close_beside_a_later_clean_verify_run_reads_the_judged_cycle(
        tmp_path, monkeypatch):
    """ORCH-2311, the red world: the product cycle's verify run is clean
    and its measured round passed; a hotfix cycle is opened beside it and
    the hotfix's verify run, begun a whole second later, holds one clean
    pass; the PRODUCT run is closed. The close answers exit 0 and opens the
    release decision with ``the cycle is verified at`` — the judged cycle's
    own read, which converges clean. RED WITHOUT THE CURE: the close read
    the unscoped store, the merged loop entry displaced the judged cycle's
    verdict, and the close held ``failed (no_result)`` beside the hotfix
    while the same close verified with no second cycle."""
    root = _world_with_real_rounds(tmp_path, monkeypatch)
    run = _open_run(root)
    _store_pass(root, run, [])
    _record_round(root, run)
    _open_hotfix_run(root)
    assert _named_probe(root) == {"outcome": "converged", "reason": "clean",
                                  "passes": 1, "rounds_used": 1}
    closed = _close_product_run(root, run)
    assert closed["exit"] == 0, (closed, closed["data"])
    assert closed["data"]["ok"] is True, closed["data"]
    summaries = [row.get("summary", "")
                 for row in closed["data"].get("decisions", [])]
    assert any(str(one).startswith("the cycle is verified at")
               for one in summaries), closed["data"]
    assert "the cycle is verified at" in closed["packet"], closed["packet"]


def test_close_with_a_blocking_finding_holds_beside_a_later_clean_run(
        tmp_path, monkeypatch):
    """The played world as the cure's guard: pass 1 leaves one blocking
    finding of severity high with a spec reference and no later pass
    answers it; the hotfix cycle's later verify run holds one clean pass;
    the PRODUCT run is closed. The close holds — the cycle is NOT verified
    — whatever the other cycle's clean pass stands in the store with, and
    the release decision is not opened."""
    root = _world_with_real_rounds(tmp_path, monkeypatch)
    run = _open_run(root)
    blocking = _verify_finding("code:no-public-module", "high", "src/math.py",
                               spec_ref="VP-001")
    _store_pass(root, run, [blocking])
    _record_round(root, run)
    _open_hotfix_run(root)
    assert _named_probe(root)["outcome"] == "failed", _named_probe(root)
    closed = _close_product_run(root, run)
    assert closed["exit"] != 0, (closed, closed["data"])
    assert closed["data"]["ok"] is False, closed["data"]
    assert str(closed["data"].get("error", "")).startswith(
        "the review verdict is failed (no_result)"), closed["data"]
    assert closed["packet"] == "", closed["packet"]


def test_close_with_one_cycle_verifies_as_the_base(tmp_path, monkeypatch):
    """The bound: with one cycle open the close's answer is the base's —
    exit 0, the release decision ``the cycle is verified at``, no gate's
    answer moved. The cure names the cycle the close judges; a world with
    no second cycle reads byte for byte what the base reads."""
    root = _world_with_real_rounds(tmp_path, monkeypatch)
    run = _open_run(root)
    _store_pass(root, run, [])
    _record_round(root, run)
    closed = _close_product_run(root, run)
    assert closed["exit"] == 0, (closed, closed["data"])
    assert closed["data"]["ok"] is True, closed["data"]
    assert "the cycle is verified at" in closed["packet"], closed["packet"]


def test_the_earlier_pass_fallback_serves_the_unscoped_outcome(
        tmp_path, monkeypatch):
    """The fallback loop choice of ``_earlier_pass_lines``
    (co-final-product-453-C2-1), reachable after the cure: the closure
    carries NO stamp, so the judged loop is the first; the first run's two
    passes of loop 1 — the first with the advisory medium — take one
    measured round, so the second pass takes none and their loop ends
    failed; a whole second later (two runs begun in one second have no
    defined order, ORCH-993) the second run stores one clean pass at
    loop 2 beside its own round. The close's verdict is then the last
    group's (the second run's, converged), which names the outcome of no
    loop-1 entry: the fallback serves, and it chooses the last loop-1
    entry that holds an ok pass — the first run's — although a later
    loop-1 entry stands that holds none (the second run's round, with no
    counted record). The packet lists that pass's advisory medium under
    the verified close. The fallback branch is the packet's server here:
    without it the close answers a fault (the break row
    ``orch2311-earlier-pass-fallback-out``); with the choice replaced by
    the last entry alone the block is absent (the break row
    ``r2-fallback-chooses-the-last-ok-pass``)."""
    from vsdd.state.runs import run_open

    root = _world_with_real_rounds(tmp_path, monkeypatch)
    run = _open_run(root)
    medium = _verify_finding("code:kept-medium", "medium", "src/kept.py")
    _store_pass(root, run, [medium], loop=1)
    _store_pass(root, run, [], loop=1, pass_no=2)
    _record_round(root, run)
    time.sleep(1.1)  # a whole second between the two runs (ORCH-993)
    run2 = run_open(root, workflow="verify", cycle=CYCLE,
                    session="s-471-loop2", subject="", request="")
    run2_id = str(run2["id"])
    _store_pass(root, run2_id, [], loop=2)
    _record_round(root, run2_id)
    assert _named_probe(root) == {"outcome": "converged", "reason": "clean",
                                  "passes": 1, "rounds_used": 1}
    closed = _close_product_run(root, run)
    assert closed["exit"] == 0, (closed, closed["data"])
    assert closed["data"]["ok"] is True, closed["data"]
    packet = closed["packet"]
    assert "the cycle is verified at" in packet, packet
    assert "found in an earlier pass and not raised again:" in packet, packet
    assert "pass 1: code:kept-medium (medium): The code:kept-medium" in packet, \
        packet


def test_the_close_stores_the_judged_cycles_verdict(tmp_path, monkeypatch):
    """co-final-product-471-C1-2: the close's summary — the verdict the
    closure stores — names the judged cycle, as the close's own read does
    since ORCH-2311. In the red world the closure then stores the judged
    cycle's own read — converged, 1 pass, 1 round used, at the commit —
    and ``_closed_verified_head`` answers the commit, so the loop's readers
    (the survey's beginning of a loop, the close's stand-down, the
    checkpoint's done) see the verified close. RED on the round's mark: the
    summary read the unscoped store, and the closure stored the merged
    entry — failed, 1 pass, 2 rounds used at another head — with
    ``_closed_verified_head`` answering nothing."""
    from vsdd.state.cycles import closure_read
    from vsdd.state.surveys import verify

    root = _world_with_real_rounds(tmp_path, monkeypatch)
    run = _open_run(root)
    _store_pass(root, run, [])
    _record_round(root, run)
    _open_hotfix_run(root)
    closed = _close_product_run(root, run)
    assert closed["exit"] == 0, (closed, closed["data"])
    stored = (closure_read(root, CYCLE, "verify", "") or {}).get("verdict") or {}
    assert stored.get("outcome") == "converged", stored
    assert stored.get("passes") == 1, stored
    assert stored.get("rounds_used") == 1, stored
    assert stored.get("head") == sbp.head_of(root), stored
    assert verify._closed_verified_head(root, CYCLE) == sbp.head_of(root)


def test_the_release_round_source_reads_the_judged_cycles_closure(
        tmp_path, monkeypatch):
    """co-final-product-471-C1-3: the release perimeter's measured rounds
    and the hand items read the judged cycle's own closure —
    ``gate_release.review_rounds`` and ``handcommits._range_review_items``
    at the named cycle, through ``verdicts._rounds_from_sources`` and
    ``_hand_source``. In the two-closures world the checkpoint finishes
    and the clean product close verifies, each cycle judged by its own
    rounds; without the named cycle the source's ``closure_find`` meets
    the two closures and the checkpoint answers ``could not finish``.
    The kept cell c5, as (P6) words its answer: exit 0, the decision ``the
    cycle is verified at``, the closure's stored verdict converged, 1 pass,
    1 round used at the commit, ``_closed_verified_head`` the commit, and
    the verdict store asked at the hotfix cycle answers that cycle's own
    loop."""
    import vsdd.gates.gate_release as GR
    from vsdd.state import verdicts
    from vsdd.state.cycles import closure_read
    from vsdd.state.surveys import verify

    root = _world_with_real_rounds(tmp_path, monkeypatch)
    run = _open_run(root)
    _store_pass(root, run, [])
    _record_round(root, run)
    hotfix, hotfix_run = _open_hotfix_run(root)
    GR.record_round(root, hotfix, hotfix_run, sbp.head_of(root),
                    state="done", failed=[],
                    needs={"security": False, "ui": False}, batches=0,
                    holdout={"seed": "", "contracts": {}}, findings=[],
                    proven=[])
    closed = _close_product_run(root, run)
    assert closed["exit"] == 0, (closed, closed["data"])
    assert closed["data"]["ok"] is True, closed["data"]
    summaries = [row.get("summary", "")
                 for row in closed["data"].get("decisions", [])]
    assert any(str(one).startswith("the cycle is verified at")
               for one in summaries), closed["data"]
    assert "the cycle is verified at" in closed["packet"], closed["packet"]
    stored = (closure_read(root, CYCLE, "verify", "") or {}).get("verdict") or {}
    assert stored.get("outcome") == "converged", stored
    assert stored.get("passes") == 1, stored
    assert stored.get("rounds_used") == 1, stored
    assert stored.get("head") == sbp.head_of(root), stored
    assert verify._closed_verified_head(root, CYCLE) == sbp.head_of(root)
    assert _named_probe(root) == {"outcome": "converged", "reason": "clean",
                                  "passes": 1, "rounds_used": 1}
    hotfix_verdict = verdicts.verdict(root, "", workflow="verify",
                                      cycle=hotfix)
    hotfix_probe = {key: hotfix_verdict.get(key) for key in
                    ("outcome", "reason", "passes", "rounds_used")}
    assert hotfix_probe == {"outcome": "converged", "reason": "clean",
                            "passes": 1, "rounds_used": 1}, hotfix_probe


def test_the_two_closures_close_holds_on_a_blocking_finding_of_its_cycle(
        tmp_path, monkeypatch):
    """co-final-product-471-C1-3, the kept cell c6: the two-closures world
    where the product pass leaves a blocking finding of severity high with
    a spec reference. The checkpoint finishes and the close HOLDS on the
    judged cycle's own verdict, as (P6) words the answer: exit 1, ``the
    review verdict is failed (no_result): the cycle is not verified``, no
    packet, the closure open. The hotfix cycle's clean pass and its passed
    round, which stand under the hotfix cycle's own verify closure, verify
    nothing of the product cycle. On the round's mark and on the base the
    same close could not be judged at all: ``the verify checkpoint could
    not finish: verify. has closure records in c-1, hotfix-1``."""
    import vsdd.gates.gate_release as GR
    from vsdd.state.cycles import closure_read

    root = _world_with_real_rounds(tmp_path, monkeypatch)
    run = _open_run(root)
    blocking = _verify_finding("code:no-public-module", "high", "src/math.py",
                               spec_ref="VP-001")
    _store_pass(root, run, [blocking])
    _record_round(root, run)
    hotfix, hotfix_run = _open_hotfix_run(root)
    GR.record_round(root, hotfix, hotfix_run, sbp.head_of(root),
                    state="done", failed=[],
                    needs={"security": False, "ui": False}, batches=0,
                    holdout={"seed": "", "contracts": {}}, findings=[],
                    proven=[])
    closed = _close_product_run(root, run)
    assert closed["exit"] == 1, (closed, closed["data"])
    assert closed["data"]["ok"] is False, closed["data"]
    assert str(closed["data"].get("error", "")) == (
        "the review verdict is failed (no_result): the cycle is not "
        "verified"), closed["data"]
    assert closed["packet"] == "", closed["packet"]
    closure = closure_read(root, CYCLE, "verify", "") or {}
    assert closure.get("state") == "open", closure
    assert _named_probe(root)["outcome"] == "failed", _named_probe(root)


def test_the_packet_lists_an_earlier_pass_of_the_judged_loop(
        tmp_path, monkeypatch):
    """ORCH-2414: the packet's block of the earlier passes reads the loop
    the verdict store judges at the judged cycle. A first verification
    closes verified, the person approves the release, the target moves and
    the survey begins the cycle's second verification (the closure carries
    its loop); two passes of that loop — the first with two advisory
    mediums, the second clean — take a round a pass, and the close
    verifies. The packet lists the two mediums of the judged loop's first
    pass under ``found in an earlier pass and not raised again:``. RED on
    the round's mark: the block read loop 1 there, whose entries replay
    without their rounds, and the packet held no block."""
    from tests.unit import verdicts_rest_fixtures as support
    from tests.unit.test_co_final_product_457_round import (
        _close_once,
        _move_target,
        _person,
        _prepare,
        _round,
        _stand,
        _survey,
    )

    root = _prepare(tmp_path)
    head = sbp.head_of(root)
    first = _close_once(root, monkeypatch, head)
    assert first.get("status") == "needs_human", first
    approved, out, err = _person(root, "decide", "release", "approve",
                                 "--json")
    assert approved == 0, (err, out)
    moved = _move_target(root)
    assert moved != head
    monkeypatch.undo()
    _stand(monkeypatch, moved)
    begun, survey, err = _survey(root)
    assert begun == 0, (err, survey)
    run = survey["run_id"]
    assert survey["config"]["frame"]["loop"] == 2, survey
    one = _verify_finding("code:msg-prefix", "medium", "src/message.py",
                          title="Empty-sequence messages miss the prefix")
    two = _verify_finding("code:nan-member", "medium", "src/nan.py",
                          title="NaN member raises ValueError")
    _store_pass(root, run, [one, two], loop=2)
    _store_pass(root, run, [], loop=2, pass_no=2)
    support.use_rounds(monkeypatch, [_round(run, moved, 1),
                                     _round(run, moved, 2)],
                       workflow="release")
    closed = _close_product_run(root, run)
    assert closed["exit"] == 0, (closed, closed["data"])
    packet = closed["packet"]
    assert "found in an earlier pass and not raised again:" in packet, packet
    assert ("pass 1: code:msg-prefix (medium): Empty-sequence messages "
            "miss the prefix") in packet, packet
    assert ("pass 1: code:nan-member (medium): NaN member raises "
            "ValueError") in packet, packet


def test_the_packet_lists_the_judged_loops_earlier_pass_beside_a_second_cycle(
        tmp_path, monkeypatch):
    """ORCH-2414 beside a second cycle (co-final-product-471-r2-C1-4): the
    one composition of two kept worlds. The ordinary second verification
    of the test above (the cell c2 of the round co-final-product-470, on
    the builders of the landed round co-final-product-457) and, before the
    product's close, the second cycle of the kept cells c5 and c6: a hotfix
    cycle opened by the product's own ``cycle_open``, its verify run begun
    a whole second later with one clean pass, and that run's measured round
    recorded under the hotfix cycle by the real ``record_round``, so that
    the hotfix cycle holds a verify closure of its own (loop 1). The block
    of the earlier passes reads the loop the verdict store judges AT THE
    JUDGED CYCLE, the product cycle's loop 2: the packet lists the two
    mediums of that loop's first pass under ``found in an earlier pass and
    not raised again:``. With the cycle taken out of that one read (the
    break row ``r2l-earlier-passes-loop-read-names-the-judged-cycle``) the
    store meets two verify closures, answers loop 1, and the packet holds
    no block: the first loop is read again, as on the base."""
    import vsdd.gates.gate_release as GR
    from tests.unit import verdicts_rest_fixtures as support
    from tests.unit.test_co_final_product_457_round import (
        _close_once,
        _move_target,
        _person,
        _prepare,
        _round,
        _stand,
        _survey,
    )
    from vsdd.state.cycles import closure_read

    root = _prepare(tmp_path)
    head = sbp.head_of(root)
    first = _close_once(root, monkeypatch, head)
    assert first.get("status") == "needs_human", first
    approved, out, err = _person(root, "decide", "release", "approve",
                                 "--json")
    assert approved == 0, (err, out)
    moved = _move_target(root)
    assert moved != head
    monkeypatch.undo()
    _stand(monkeypatch, moved)
    begun, survey, err = _survey(root)
    assert begun == 0, (err, survey)
    run = survey["run_id"]
    assert survey["config"]["frame"]["loop"] == 2, survey
    one = _verify_finding("code:msg-prefix", "medium", "src/message.py",
                          title="Empty-sequence messages miss the prefix")
    two = _verify_finding("code:nan-member", "medium", "src/nan.py",
                          title="NaN member raises ValueError")
    _store_pass(root, run, [one, two], loop=2)
    _store_pass(root, run, [], loop=2, pass_no=2)
    support.use_rounds(monkeypatch, [_round(run, moved, 1),
                                     _round(run, moved, 2)],
                       workflow="release")
    hotfix, hotfix_run = _open_hotfix_run(root)
    GR.record_round(root, hotfix, hotfix_run, sbp.head_of(root),
                    state="done", failed=[],
                    needs={"security": False, "ui": False}, batches=0,
                    holdout={"seed": "", "contracts": {}}, findings=[],
                    proven=[])
    # two cycles each hold a verify closure: the product's carries loop 2,
    # the hotfix's none
    assert (closure_read(root, CYCLE, "verify", "") or {}).get("loop") == 2
    assert closure_read(root, hotfix, "verify", "") is not None
    closed = _close_product_run(root, run)
    assert closed["exit"] == 0, (closed, closed["data"])
    packet = closed["packet"]
    assert "the cycle is verified at" in packet, packet
    header = "found in an earlier pass and not raised again:"
    assert header in packet, packet
    block = packet[packet.index(header):]
    assert ("pass 1: code:msg-prefix (medium): Empty-sequence messages "
            "miss the prefix") in block, packet
    assert ("pass 1: code:nan-member (medium): NaN member raises "
            "ValueError") in block, packet
