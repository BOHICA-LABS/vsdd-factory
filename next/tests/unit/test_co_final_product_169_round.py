"""The last close-out round of co-final-product-169, through the real
commands: the answers a person reads beside a fault and at the checkpoint.

- fix-review-data-C1-F1: a feature checkpoint whose last review pass is a
  reviewer's blocked answer lists the one blocked decision once, and the
  notify command runs once (co-final-product-169-C1-1: the class, not the
  answer's list alone).
- ORCH-734: a survey that ends on the fault path (the checked stop's
  release arm and the fault arm alike) answers the route read after the
  release, never the route answer taken before its run began, which named
  a lock nobody holds any more — and the checkpoint's own fault path,
  which shares ``_fault``, answers the same route read (measured before:
  the empty next the answer starts with on the base, the route after the
  release on the mark).

Each test's world is measured red on the base 36b89b3e (2026-12-07) with
its break row of next/tests/unit/co_final_product_169_breaks.json.
"""

from __future__ import annotations

import json
import time

from tests.unit import survey_build_project as sbp
from tests.unit.survey_plan_project import caller_key

CYCLE = sbp.CYCLE
WAVE = "W-01"
FIX = "S-0.03"


# ------------------------------------------------- fix-review-data-C1-F1 ---


def _feature_run_blocked_last_pass(root):
    """A feature run whose last review pass is a reviewer's blocked answer:
    one stored review record, status blocked, kind reviewer_blocked."""
    from tests.unit.caller_markers import shipped
    from vsdd.state import steps
    from vsdd.state.runs import run_open

    steps.store_step.__kwdefaults__["origin"] = shipped()
    run = run_open(root, workflow="feature", cycle=CYCLE,
                   session=sbp.SESSION, subject="")
    result = {
        "step": {"run": run["id"], "name": "review-product",
                 "workflow": "feature", "subject": "", "attempt": 1,
                 "pass": 1, "method": "review-specs"},
        "status": "blocked",
        "summary": "the reviewer refused",
        "head": "abc",
        "blocked": {"kind": "reviewer_blocked",
                    "reason": "the request file is missing"},
        "data": {},
    }
    steps.store_step(root, result, "vsdd-factory:adversary", "abc")
    return run["id"]


def test_the_feature_checkpoint_lists_a_blocked_decision_once(tmp_path):
    """The review verdict's row and the assess close both open the unit's
    blocked decision; ``decision_open`` keeps one record, and the answer's
    decisions list holds it once (fix-review-data-C1-F1)."""
    root = sbp.make(tmp_path / "once")
    run_id = _feature_run_blocked_last_pass(root)
    code, out, _err = sbp.vsdd(root, "checkpoint", "feature", "--run", run_id,
                               "--json", key=caller_key(root))
    data = json.loads(out)
    assert code == 0, data
    assert data["status"] == "blocked", data
    assert [row["id"] for row in data["decisions"]] == ["blocked.feature"], data


def test_the_blocked_decision_notifies_once(tmp_path):
    """The class, not the answer's list alone (co-final-product-169-C1-1):
    with notify.channel = 'command' the person's notify command runs once
    for the one blocked decision — the worker starts once per entry of
    ``ctx.opened``, and the doubled entry made it run twice."""
    from tests.unit._repo import set_keys

    root = sbp.make(tmp_path / "notifyonce")
    run_id = _feature_run_blocked_last_pass(root)
    out_path = tmp_path / "notify-lines.txt"
    script = tmp_path / "notify-probe.sh"
    script.write_text(
        'printf \'%s\\n\' "$VSDD_DECISION_ID" >> ' + str(out_path) + "\n",
        encoding="utf-8",
    )
    set_keys(root, "notify", channel="command", command="sh '%s'" % (script,))
    code, out, _err = sbp.vsdd(root, "checkpoint", "feature", "--run", run_id,
                               "--json", key=caller_key(root))
    data = json.loads(out)
    assert code == 0, data
    assert [row["id"] for row in data["decisions"]] == ["blocked.feature"], data
    deadline = time.monotonic() + 20.0
    while time.monotonic() < deadline and not out_path.exists():
        time.sleep(0.2)
    time.sleep(1.5)  # the workers are detached; let every spawn land
    lines = (out_path.read_text(encoding="utf-8").splitlines()
             if out_path.exists() else [])
    assert lines == ["blocked.feature"], lines


# ----------------------------------------------------------------- ORCH-734 ---


def _wave_world(tmp_path, name: str):
    """The played case's world (the W14 recipe of
    test_fix_wave_frame_fix_stories.py): a first wave survey whose run is
    live and holds the lock, a second wave run record that does not parse,
    and the wave's fix story waiting on it."""
    root = sbp.make(tmp_path / name)
    sbp.plan_waves(root, {WAVE: [sbp.STORY]})
    sbp.admit(root)
    sbp.deliver(root)
    code, data, err = sbp.vsdd(root, "survey", "wave", "--json",
                               key=caller_key(root))
    assert code == 0, (data, err)
    from vsdd.state.runs import run_open

    other = run_open(root, workflow="wave", cycle=CYCLE,
                     session=sbp.SESSION, subject=WAVE)["id"]
    sbp.admit(root, story=FIX, admitted_by=other)
    from vsdd.state.cycles import closure_update

    closure_update(root, CYCLE, "story", FIX,
                   lambda record: record.update({"position": "red"}))
    from vsdd.state.decisions import decision_open

    decision_open(root, cycle=CYCLE, kind="blocked", subject=FIX,
                  reason="environment", packet="# the packet\n")
    from vsdd.state.runs import run_path

    run_path(root, other).write_text("{ no json", encoding="utf-8")
    return root


def test_a_faulted_survey_answers_the_route_read_after_the_release(tmp_path):
    """The fault arm: the first faulted ask's answer exits 1 with the true
    error and its `next` names no run lock — the lock was released by the
    very answer that kept the route reading taken before its run began
    (ORCH-734)."""
    from vsdd.state.locks import lock_entries

    root = _wave_world(tmp_path, "faultarm")
    code, out, _err = sbp.vsdd(root, "survey", "wave", "--json",
                               key=caller_key(root))
    data = json.loads(out)
    assert code == 1, data
    assert "the wave survey could not finish: " in data["error"], data
    assert "does not parse" in data["error"], data
    reason = str((data["next"] or {}).get("args", {}).get("reason", ""))
    assert "a run lock is held by a live run" not in reason, data
    assert "run lock" not in reason, data
    assert lock_entries(root) == [], data  # released: nobody waits


def test_a_checked_stop_answers_the_route_after_the_release(tmp_path):
    """The checked stop's arm: a stop with an error after the lock releases
    the lock and answers the route read after it, not the reading taken
    before the run began (ORCH-734)."""
    from tests.unit import survey_plan_project as spp_stop
    from vsdd.state.locks import lock_scope, run_begin
    from vsdd.state.surveys import Stop

    root = spp_stop.make(tmp_path / "stoparm")
    key = caller_key(root)
    begun = run_begin(root, scope=lock_scope(root), workflow="spec",
                      subject="", session=spp_stop.SESSION_ID, cycle=CYCLE,
                      repository="")
    assert begun.get("ok"), begun

    def stop_after_begin(ctx):
        raise Stop("a checked stop after the lock")

    with spp_stop.probe_row("survey", "begin", "stop_after_begin_169",
                            stop_after_begin):
        code, out, _err = spp_stop.vsdd(root, "survey", "spec", "--json",
                                        key=key, tmp=tmp_path)
    data = json.loads(out)
    assert code == 1, data
    assert "a checked stop after the lock" in data["error"], data
    assert data["run_id"] == "", data
    reason = str((data["next"] or {}).get("args", {}).get("reason", ""))
    assert "a run lock is held by a live run" not in reason, data


def test_a_faulted_checkpoint_answers_the_route_after_the_release(tmp_path):
    """The checkpoint's own fault path shares ``_fault`` (ORCH-734), so the
    route reading reached it too: a fault after the lock exits 1 with the
    error words the base answers and a `next` read after the release —
    kind workflow, command spec, not the empty next the answer starts
    with (measured on the base: next {'kind': '', 'command': '',
    'args': {}}; on the mark: the route)."""
    from tests.unit import survey_plan_project as spp
    from vsdd.state.locks import lock_entries, lock_scope, run_begin

    root = spp.make(tmp_path / "ckptfault")
    key = caller_key(root)
    begun = run_begin(root, scope=lock_scope(root), workflow="spec",
                      subject="", session=spp.SESSION_ID, cycle=CYCLE,
                      repository="")
    assert begun.get("ok"), begun
    run_id = begun["run"]["id"]

    def boom(ctx):
        raise RuntimeError("the closure probe explodes")

    with spp.probe_row("checkpoint", "closure", "fault_route_169", boom):
        code, out, _err = spp.vsdd(root, "checkpoint", "spec", "--run", run_id,
                                   "--json", key=key, tmp=tmp_path)
    data = json.loads(out)
    assert code == 1, data
    assert data["error"] == ("the spec checkpoint could not finish: "
                             "the closure probe explodes"), data
    assert data["run_id"] == "", data  # the release ran (path H)
    assert data["next"] == {"kind": "workflow", "command": "spec",
                            "args": {}}, data
    assert lock_entries(root) == [], data  # the lock the answer released


def test_a_checked_stop_at_a_checkpoint_answers_the_route_after_the_release(
        tmp_path):
    """The checkpoint's checked stop under the lock (ORCH-1186): the stop
    releases the lock and ends the run, and the answer's `next` is read
    after the release like the three other ends answer — not the empty
    next the answer starts with (measured on the base cbde78a2 through
    the dispatcher, the world p3 of round 169's report: exit 1, the
    stop's error, next {'kind': '', 'command': '', 'args': {}}; the
    stop's error, its exit code and the release do not move)."""
    from tests.unit import survey_plan_project as spp
    from vsdd.state.locks import lock_entries, lock_scope, run_begin
    from vsdd.state.surveys import Stop

    root = spp.make(tmp_path / "ckptstop")
    key = caller_key(root)
    begun = run_begin(root, scope=lock_scope(root), workflow="spec",
                      subject="", session=spp.SESSION_ID, cycle=CYCLE,
                      repository="")
    assert begun.get("ok"), begun
    run_id = begun["run"]["id"]

    def stop_now(ctx):
        raise Stop("a checked stop at the checkpoint")

    with spp.probe_row("checkpoint", "closure", "stop_route_405", stop_now):
        code, out, _err = spp.vsdd(root, "checkpoint", "spec", "--run", run_id,
                                   "--json", key=key, tmp=tmp_path)
    data = json.loads(out)
    assert code == 1, data
    assert "a checked stop at the checkpoint" in data["error"], data
    assert data["next"] == {"kind": "workflow", "command": "spec",
                            "args": {}}, data
    assert lock_entries(root) == [], data  # the lock the answer released
