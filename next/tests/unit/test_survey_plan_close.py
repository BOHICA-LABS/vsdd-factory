"""T17 to T20 of the survey-plan build: the close rules (D8), the plan
ceiling, the faults of a checkpoint, and the frame outcome."""

from __future__ import annotations

import pytest

import json
import time


from . import survey_plan_project as spp
from .state_fixtures import CYCLE

from vsdd.state import gate_evidence
from vsdd.state.locks import lock_entries

PACKET_HEAD = "# spec\n"


def _spec_run(tmp_path, name: str):
    root = spp.make(tmp_path / name)
    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(root, "survey", "spec", "--json", key=key, tmp=tmp_path)
    return root, json.loads(out)["run_id"], key


def _stage_step(root, run_id, stage: str):
    spp.step_record(root, run_id, stage, workflow="spec", subject="")


def test_t17_plan_ceiling_decision(tmp_path, monkeypatch):
    def gate(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": True, "state": "ok", "error": "",
                "metrics": {"estimate": {"stories": 3, "waves": 1,
                                         "agents": _AGENTS[0]}}}

    monkeypatch.setitem(gate_evidence._REGISTERED, "plan", gate)
    for name, agents, opens in (("under", 599, False), ("edge", 600, False),
                                ("over", 601, True)):
        _AGENTS[0] = agents
        root, run_id, _key = _spec_plan_ready(tmp_path, name, monkeypatch)
        code, out, _err = spp.vsdd(root, "checkpoint", "plan", "--run", run_id,
                                   "--json", key=spp.caller_key(root), tmp=tmp_path)
        data = json.loads(out)
        assert code == 0, data
        assert data["status"] == "needs_human" if opens else "done", data
        ids = [row["id"] for row in data["decisions"]]
        if opens:
            assert "plan" in ids
            _packet_holds(root, "plan")
        else:
            assert "plan" not in ids


_AGENTS = [599]


def _spec_plan_ready(tmp_path, name: str, monkeypatch):
    """A plan run whose schedule and review steps are done, and whose spec
    gate passes: the plan close rule's inputs."""
    root = spp.make(tmp_path / name)
    spp.approve_spec(root)

    def spec_gate(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": True, "state": "ok", "error": ""}

    monkeypatch.setitem(gate_evidence._REGISTERED, "spec", spec_gate)
    key = spp.caller_key(root)
    _code, out, _err = spp.vsdd(root, "survey", "plan", "--json", key=key,
                                tmp=tmp_path)
    run_id = json.loads(out)["run_id"]
    _stage_step(root, run_id, "schedule")
    _stage_step(root, run_id, "review")
    return root, run_id, key


def _packet_holds(root, ident: str) -> None:
    from vsdd.state.decisions import decision_read

    record = decision_read(root, f"{ident}@{CYCLE}")
    packet = (root / ".factory" / "cycles" / CYCLE / "decisions" /
              f"{record['id']}.md").read_text(encoding="utf-8")
    assert len(packet.encode("utf-8")) <= 12000  # within PACKET_CAP
    assert packet.startswith(f"# {record['id']}\n\n")  # 3.5's head
    assert packet.splitlines()[2]


def test_t17_always_and_approved_plan(tmp_path, monkeypatch):
    def gate(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": True, "state": "ok", "error": "",
                "metrics": {"estimate": {"stories": 1, "waves": 1, "agents": 2}}}

    monkeypatch.setitem(gate_evidence._REGISTERED, "plan", gate)
    from tests.unit._repo import set_keys

    root, run_id, key = _spec_plan_ready(tmp_path, "always", monkeypatch)
    set_keys(root, "stops", plan="always")
    code, out, _err = spp.vsdd(root, "checkpoint", "plan", "--run", run_id,
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    data = json.loads(out)
    assert [row["id"] for row in data["decisions"]] == ["plan"]
    assert data["status"] == "needs_human"

    # An approved plan after the newest entry: no decision opens again —
    # read off a live successor run, not the ended one. The approval
    # settles a second after the entries' stamps, strictly after them.
    from vsdd.state.decisions import decision_read, settle_decision

    time.sleep(1.2)
    settle_decision(root, "plan@" + CYCLE, "approve", [], "", "s")
    code, out, _err = spp.vsdd(root, "survey", "plan", "--json", key=key,
                               tmp=tmp_path)
    successor = json.loads(out)["run_id"]
    assert successor and successor != run_id
    code, out, _err = spp.vsdd(root, "checkpoint", "plan", "--run", successor,
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    data = json.loads(out)
    assert data["status"] == "done" and data["decisions"] == [], data
    settled = decision_read(root, f"plan@{CYCLE}").get("settled", "")
    assert settled


def test_t17_no_estimate_opens_with_a_fault(tmp_path, monkeypatch):
    def gate(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": True, "state": "ok", "error": "",
                "metrics": {}}

    monkeypatch.setitem(gate_evidence._REGISTERED, "plan", gate)
    root, run_id, _key = _spec_plan_ready(tmp_path, "noest", monkeypatch)
    code, out, _err = spp.vsdd(root, "checkpoint", "plan", "--run", run_id,
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    data = json.loads(out)
    assert data["ok"] is False  # the fault is named
    assert "metrics.estimate.agents" in data["error"]
    assert data["status"] == "needs_human"  # plan open
    assert [row["id"] for row in data["decisions"]] == ["plan"]


def test_t17_evidence_dropped_on_close_kept_on_partial(tmp_path, monkeypatch):
    from vsdd.state.gate_evidence import evidence_dir

    def gate(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": True, "state": "ok", "error": "",
                "metrics": {"estimate": {"stories": 1, "waves": 1, "agents": 2}}}

    monkeypatch.setitem(gate_evidence._REGISTERED, "plan", gate)
    root, run_id, _key = _spec_plan_ready(tmp_path, "drop", monkeypatch)
    evidence_dir(root, "plan").mkdir(parents=True, exist_ok=True)
    code, out, _err = spp.vsdd(root, "checkpoint", "plan", "--run", run_id,
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    data = json.loads(out)
    assert data["status"] == "done", data  # the close rule held
    assert not evidence_dir(root, "plan").exists()  # dropped

    # Kept on partial: the plan gate unregistered, the schedule stage is
    # not done, and the close does not happen.
    root2, run2, _key = _spec_plan_ready(tmp_path / "keep", "keep", monkeypatch)
    evidence_dir(root2, "plan").mkdir(parents=True, exist_ok=True)
    monkeypatch.delitem(gate_evidence._REGISTERED, "plan")
    code, out, _err = spp.vsdd(root2, "checkpoint", "plan", "--run", run2,
                               "--json", key=spp.caller_key(root2), tmp=tmp_path)
    data = json.loads(out)
    assert data["status"] == "partial", data
    assert evidence_dir(root2, "plan").is_dir()


def test_t18_inventory_and_the_discover_rows(tmp_path):
    root = spp.make(tmp_path, with_cycle=False)
    import subprocess

    product = root / "a b"
    (product / "é").mkdir(parents=True)
    (product / "é" / "code.py").write_text("value = 1\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(root, "survey", "ingest", "--json", key=key,
                               tmp=tmp_path)
    data = json.loads(out)
    assert code == 0, data
    inventory = data["config"]["frame"]["inventory"]
    dirs = [row["dir"] for row in inventory]
    assert any(row.startswith("a b") for row in dirs), inventory
    assert all(set(row) == {"dir", "files", "languages"} for row in inventory)


def test_t18_the_assess_close_goes_through_open_brief(tmp_path):
    """Row 6, D8: a text assess closes through ``open_brief`` — the product
    cycle and the brief decision open with the brief file and its digest;
    a scan closes with the ``ideas`` decision as before."""
    import json as _json

    root = spp.make(tmp_path, with_cycle=False)
    spp.open_brief_file(root)
    key = spp.caller_key(root)
    text = "queues slow down under load"
    code, out, _err = spp.vsdd(root, "survey", "discover", "--request-uri",
                               spp.encode(text), "--json", key=key, tmp=tmp_path)
    data = _json.loads(out)
    assert code == 0, data
    assert data["config"]["frame"]["mode"] == "assess"
    run_id = data["run_id"]
    spp.step_record(root, run_id, "synthesize", workflow="discover", subject="")
    code, out, _err = spp.vsdd(root, "checkpoint", "discover", "--run", run_id,
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    data = _json.loads(out)
    assert code == 0, data
    assert data["status"] == "needs_human"
    assert [row["id"] for row in data["decisions"]] == ["brief"]
    from vsdd.state.cycles import cycles_open
    from vsdd.state.decisions import decision_read

    opened = [c for c in cycles_open(root) if c["kind"] == "product"]
    assert len(opened) == 1
    record = decision_read(root, f"brief@{opened[0]['id']}")
    assert record["files"] == [".factory/specs/product/brief.md"]
    assert record["digest"]

    # A scan closes with the ideas decision, no cycle opened.
    root2 = spp.make(tmp_path / "scan", with_cycle=False)
    key2 = spp.caller_key(root2)
    code, out, _err = spp.vsdd(root2, "survey", "discover", "--json",
                               key=key2, tmp=tmp_path)
    run2 = _json.loads(out)["run_id"]
    spp.step_record(root2, run2, "register", workflow="discover", subject="")
    code, out, _err = spp.vsdd(root2, "checkpoint", "discover", "--run", run2,
                               "--json", key=spp.caller_key(root2), tmp=tmp_path)
    data = _json.loads(out)
    assert [row["id"] for row in data["decisions"]] == ["ideas"], data


def test_t19_the_lock_released_on_a_fault_and_ctx_push(tmp_path, monkeypatch):
    """A row after ``push`` sees ``ctx.push``; the checkpoint ends with the
    lock free (T19; the probe row lands after the frame load,
    WR-survey-plan-C2-2)."""
    root, run_id, _key = _spec_plan_ready(tmp_path, "fault", monkeypatch)
    seen_push: list = []

    def row_fn(ctx):
        seen_push.append(dict(ctx.push))

    with spp.probe_row("checkpoint", "push", "push_probe", row_fn):
        code, out, _err = spp.vsdd(root, "checkpoint", "plan", "--run", run_id,
                                   "--json", key=spp.caller_key(root), tmp=tmp_path)
        assert code == 0, out  # the close rule holds: schedule and review done
        assert lock_entries(root) == [] or all(
            entry.get("run") != run_id for entry in lock_entries(root)
        )
        assert seen_push, "the push probe row ran"  # not `if seen_push:`
        assert seen_push[0].get("ok") is not None


def test_t19_a_release_fault_reaches_the_error(tmp_path, monkeypatch):
    """A fault of the checked end's release is the checkpoint's error, never
    silence (3.2's fault row; WR-survey-plan-15)."""
    from vsdd.state.store import StoreRefused

    def broken(project, run: str = "", wait: float = 3.0):
        raise StoreRefused("busy", "the flush lock is held by another process")

    monkeypatch.setattr("vsdd.state.locks.lock_release", broken)
    root, run_id, _key = _spec_run(tmp_path, "releasefault")
    spp.approve_spec(root)
    _invalidate_spec(root, commit=False)
    code, out, _err = spp.vsdd(root, "checkpoint", "spec", "--run", run_id,
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    data = json.loads(out)
    assert code == 1, data
    assert "flush first" in data["error"], data
    assert "the release left a fault" in data["error"], data
    assert "the lock could not be released" in data["error"], data
    from vsdd.state.runs import run_read

    assert run_read(root, run_id).get("ended"), data  # ended all the same


def _release_fault_broken(project, run: str = "", wait: float = 3.0):
    from vsdd.state.store import StoreRefused

    raise StoreRefused("busy", "the flush lock is held by another process")


def test_t19_a_release_fault_reaches_the_surveys_checked_stop(tmp_path, monkeypatch):
    """A fault of the survey's own release — the checked stop after the
    lock — is the survey's error, never silence (3.1 path H's stop;
    WR-survey-plan-15)."""
    from vsdd.state.surveys import Stop

    monkeypatch.setattr("vsdd.state.locks.lock_release", _release_fault_broken)

    def stop_after_begin(ctx):
        raise Stop("a checked stop after the lock")

    root = spp.make(tmp_path / "stopped")
    key = spp.caller_key(root)
    with spp.probe_row("survey", "begin", "stop_after_begin", stop_after_begin):
        code, out, _err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                                   tmp=tmp_path)
    data = json.loads(out)
    assert code == 1, data
    assert "a checked stop after the lock" in data["error"], data
    assert "the release left a fault" in data["error"], data
    assert "the lock could not be released" in data["error"], data
    assert data["run_id"] == "", data
    from vsdd.state.runs import run_read

    assert run_read(root, _last_run_id(root)).get("ended"), data


def test_t19_a_release_fault_reaches_the_surveys_fault(tmp_path, monkeypatch):
    """A fault of the survey's own release on the fault path — a row raising
    past the begin step — reaches the error, never silence (3.1 path H;
    WR-survey-plan-15)."""
    monkeypatch.setattr("vsdd.state.locks.lock_release", _release_fault_broken)

    def fault_after_begin(ctx):
        raise RuntimeError("a fault after the lock")

    root = spp.make(tmp_path / "faulted")
    key = spp.caller_key(root)
    with spp.probe_row("survey", "begin", "fault_after_begin", fault_after_begin):
        code, out, _err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                                   tmp=tmp_path)
    data = json.loads(out)
    assert code == 1, data
    assert "the spec survey could not finish" in data["error"], data
    assert "a fault after the lock" in data["error"], data
    assert "the release left a fault" in data["error"], data
    assert "the lock could not be released" in data["error"], data
    assert data["run_id"] == "", data
    from vsdd.state.runs import run_read

    assert run_read(root, _last_run_id(root)).get("ended"), data


def _last_run_id(root):
    from vsdd.state.runs import runs_list

    return list(runs_list(root, workflow="spec"))[-1]["id"]


def test_t17_closure_writes_only_measured_done_stages(tmp_path, monkeypatch):
    """D2 at the closure (WR-survey-plan-C2-1): a gated stage whose gate
    measured failed — or is not registered — is stored no entry, whatever
    the run's step records hold."""
    from vsdd.state.cycles import closure_read

    # No spec gate registered: checks is not done, the closure holds review
    # only — the raw done records would store checks too.
    monkeypatch.delitem(gate_evidence._REGISTERED, "spec", raising=False)
    root, run_id, _key = _spec_run(tmp_path, "closure")
    spp.step_record(root, run_id, "review", workflow="spec", subject="")
    spp.step_record(root, run_id, "checks", workflow="spec", subject="")
    code, out, _err = spp.vsdd(root, "checkpoint", "spec", "--run", run_id,
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    data = json.loads(out)
    assert code == 0, data
    assert data["status"] == "partial", data
    stages = (closure_read(root, CYCLE, "spec", "") or {}).get("stages", {})
    assert "checks" not in stages, stages
    assert "review" in stages, stages

    # A gate that measures and fails: the same.
    def failed_gate(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": False, "state": "ok", "error": ""}

    monkeypatch.setitem(gate_evidence._REGISTERED, "spec", failed_gate)
    root2, run2, _key = _spec_run(tmp_path / "failed", "failed")
    spp.step_record(root2, run2, "review", workflow="spec", subject="")
    spp.step_record(root2, run2, "checks", workflow="spec", subject="")
    code, out, _err = spp.vsdd(root2, "checkpoint", "spec", "--run", run2,
                               "--json", key=spp.caller_key(root2), tmp=tmp_path)
    data = json.loads(out)
    assert code == 0, data
    stages = (closure_read(root2, CYCLE, "spec", "") or {}).get("stages", {})
    assert "checks" not in stages, stages
    assert "review" in stages, stages


def test_t18_the_assess_close_notifies_the_right_packet(tmp_path, monkeypatch):
    """The assess close's answer names the summary, and the notification
    carries the packet of the cycle the decision opened in — the product
    cycle, not the ctx's standing one (WR-survey-plan-C1-3)."""
    import json as _json

    from tests.unit._repo import set_keys

    root = spp.make(tmp_path, with_cycle=False)
    spp.open_brief_file(root)
    script = root / "packet-probe.sh"
    out_path = root / "probe-packet.txt"
    script.write_text(
        'printf "%s" "$VSDD_DECISION_PACKET" > "$VSDD_PROBE_OUT"\n',
        encoding="utf-8",
    )
    set_keys(root, "notify", channel="command", command=f'sh "{script}"')
    monkeypatch.setenv("VSDD_PROBE_OUT", str(out_path))
    for name in ("VSDD_DECISION_ID", "VSDD_DECISION_SUMMARY",
                 "VSDD_DECISION_PACKET"):
        monkeypatch.delenv(name, raising=False)
    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(root, "survey", "discover", "--request-uri",
                               spp.encode("queues slow down"), "--json", key=key,
                               tmp=tmp_path)
    data = _json.loads(out)
    assert code == 0, data
    run_id = data["run_id"]
    spp.step_record(root, run_id, "synthesize", workflow="discover", subject="")
    code, out, _err = spp.vsdd(root, "checkpoint", "discover", "--run", run_id,
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    data = _json.loads(out)
    assert code == 0, data
    assert data["status"] == "needs_human", data
    # The summary is the packet's own question, non-empty.
    assert data["decisions"][0]["summary"], data
    # The notified packet is the product cycle's brief, not the standing
    # cycle's: reading it from ctx.cycle fails this leg.
    assert _wait_for_packet(out_path), data
    packet = out_path.read_text(encoding="utf-8")
    from vsdd.state.cycles import cycles_open

    opened = [c for c in cycles_open(root) if c["kind"] == "product"]
    assert opened, data
    assert packet.endswith(
        f"cycles/{opened[0]['id']}/decisions/brief.md"
    ), packet


def _wait_for_packet(out_path, seconds: float = 20.0) -> bool:
    import time

    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if out_path.exists():
            return True
        time.sleep(0.2)
    return False


def test_t20_blocked_kinds_and_stuck_count(tmp_path, monkeypatch):
    import json as _json

    # An environment block runs through the checkpoint: the decision opens
    # and the status is blocked (3.2's second row).
    root, run_id, _key = _spec_plan_ready(tmp_path, "outcome", monkeypatch)
    from vsdd.state import steps

    result = {
        "step": {"run": run_id, "name": "review", "workflow": "plan",
                 "subject": "", "attempt": 1, "method": "tdd"},
        "status": "blocked",
        "summary": "the reviewer refused",
        "head": "abc",
        "blocked": {"kind": "reviewer_blocked", "reason": "not good"},
        "data": {},
    }
    steps.store_step(root, result, "reviewer", "abc")
    code, out, _err = spp.vsdd(root, "checkpoint", "plan", "--run", run_id,
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    data = _json.loads(out)
    assert code == 0, data
    assert data["status"] == "blocked"
    assert [row["id"] for row in data["decisions"]] == ["blocked.plan"]

    # The stuck count over the frame's run set: two runs with progress,
    # then runs without. At the second runless one the checkpoint opens the
    # stuck decision (limits.failed_runs_before_stuck = 2). The sleep keeps
    # each next run's start in a later second than the last entry's at: a
    # run starting inside the stamp's second breaks the streak a run early
    # (WR-survey-plan-C1-4).
    # 3.8 (WR-survey-build-4): the gated row measures the check at the
    # survey now, so the first spec checkpoint holding done records closes
    # the unit. The stuck count needs the unit open: the gate measures and
    # fails - passed False, the stage is not done (D2) - and no close fires.
    def failing_spec_gate(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": False, "state": "ok", "error": ""}

    monkeypatch.setitem(gate_evidence._REGISTERED, "spec", failing_spec_gate)
    root2 = spp.make(tmp_path / "stuck")
    key2 = spp.caller_key(root2)
    for stage in ("review", "intake"):
        code, out, _err = spp.vsdd(root2, "survey", "spec", "--json", key=key2,
                                   tmp=tmp_path)
        run_id2 = _json.loads(out)["run_id"]
        spp.step_record(root2, run_id2, stage, workflow="spec", subject="")
        code, out, _err = spp.vsdd(root2, "checkpoint", "spec", "--run", run_id2,
                                   "--json", key=spp.caller_key(root2), tmp=tmp_path)
        assert code == 0, _json.loads(out)
        time.sleep(1.1)
    for expected in (1, 2):
        code, out, _err = spp.vsdd(root2, "survey", "spec", "--json", key=key2,
                                   tmp=tmp_path)
        empty = _json.loads(out)["run_id"]
        code, out, _err = spp.vsdd(root2, "checkpoint", "spec", "--run", empty,
                                   "--json", key=spp.caller_key(root2), tmp=tmp_path)
        data = _json.loads(out)
        assert code == 0, data
        if expected < 2:
            assert data["status"] == "partial" and data["decisions"] == [], data
        else:
            assert data["status"] == "blocked", data
            assert [row["id"] for row in data["decisions"]] == ["blocked.spec"]
        time.sleep(1.1)

    # The progress test (WR-survey-plan-2): one runless checkpoint answers
    # partial; then a run that adds a stage resets the streak — its
    # checkpoint answers partial again, not blocked.
    root3 = spp.make(tmp_path / "progress")
    key3 = spp.caller_key(root3)
    code, out, _err = spp.vsdd(root3, "survey", "spec", "--json", key=key3,
                               tmp=tmp_path)
    run3 = _json.loads(out)["run_id"]
    code, out, _err = spp.vsdd(root3, "checkpoint", "spec", "--run", run3,
                               "--json", key=spp.caller_key(root3), tmp=tmp_path)
    assert _json.loads(out)["status"] == "partial"
    code, out, _err = spp.vsdd(root3, "survey", "spec", "--json", key=key3,
                               tmp=tmp_path)
    run4 = _json.loads(out)["run_id"]
    spp.step_record(root3, run4, "delta", workflow="spec", subject="")
    code, out, _err = spp.vsdd(root3, "checkpoint", "spec", "--run", run4,
                               "--json", key=spp.caller_key(root3), tmp=tmp_path)
    data = _json.loads(out)
    assert code == 0, data
    assert data["status"] == "partial", data  # progress: the streak is 0
    assert data["decisions"] == [], data

    # A third runless one cannot even start: the stuck decision waits (M1).
    code, out, _err = spp.vsdd(root2, "survey", "spec", "--json", key=key2,
                               tmp=tmp_path)
    assert code == 1 and "blocked.spec" in _json.loads(out)["error"]

    # The tie with the story rule: the same counting over the same data.
    from types import SimpleNamespace

    from vsdd.state.runs import run_open
    from vsdd.state.surveys import Frame
    from vsdd.state.surveys import outcome as outcome_mod
    from vsdd.state.unit_outcome import failed_runs as story_failed_runs

    spp.stage_entry(root2, CYCLE, "plan", "", "blue", at="2026-01-01T08:00:00Z")
    frame = Frame(workflow="plan", lock=True, options=(), preconditions=(),
                  gates=(), decision="plan", module=None)
    now = "2026-11-27T12:00:00Z"
    third = ""
    for session in ("t1", "t2", "t3"):
        third = run_open(root2, workflow="plan", cycle=CYCLE, session=session,
                         stories=["plan"])["id"]
    mine = outcome_mod.failed_runs(root2, frame, CYCLE, "plan", third, now)
    story = story_failed_runs(root2, CYCLE, "plan", third, now)
    assert mine == story == 3
    del SimpleNamespace


def test_t20_discover_scan_blocked_environment(tmp_path):
    """A subjectless discover run stores its records under the empty
    subject: its blocked environment record checkpoints as blocked with
    blocked.discover, not partial (3.2's blocked row;
    WR-survey-plan-C1-2)."""
    import json as _json

    root = spp.make(tmp_path, with_cycle=False)
    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(root, "survey", "discover", "--json", key=key,
                               tmp=tmp_path)
    run_id = _json.loads(out)["run_id"]
    assert run_id
    from vsdd.state import steps

    result = {
        "step": {"run": run_id, "name": "scan", "workflow": "discover",
                 "subject": "", "attempt": 1, "method": "tdd"},
        "status": "blocked",
        "summary": "the source feed is unreachable",
        "head": "abc",
        "blocked": {"kind": "environment", "reason": "no network"},
        "data": {},
    }
    steps.store_step(root, result, "clerk", "abc")
    code, out, _err = spp.vsdd(root, "checkpoint", "discover", "--run", run_id,
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    data = _json.loads(out)
    assert code == 0, data
    assert data["status"] == "blocked", data
    assert [row["id"] for row in data["decisions"]] == ["blocked.discover"], data


def test_t19_flush_first_ends_the_run_and_releases_the_lock(tmp_path):
    """A checked end under the lock (3.2's last row): the checkpoint of a
    live run beside an approved, invalidated, uncommitted spec record exits
    1 'flush first', no lock entry of the run remains and the run is ended
    (WR-survey-plan-15)."""
    root, run_id, key = _spec_run(tmp_path, "flushfirst")
    spp.approve_spec(root)
    _invalidate_spec(root, commit=False)
    code, out, _err = spp.vsdd(root, "checkpoint", "spec", "--run", run_id,
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    data = json.loads(out)
    assert code == 1, data
    assert "flush first" in data["error"], data
    assert all(entry.get("run") != run_id for entry in lock_entries(root)), data
    from vsdd.state.runs import run_read

    assert run_read(root, run_id).get("ended"), data


def test_t19_a_reconcile_refusal_is_a_loud_note(tmp_path, monkeypatch):
    """The close's request reconciliation refusing is the checkpoint's
    error, never silence (5.1; WR-survey-plan-19)."""
    from vsdd.state.decisions import decision_read

    def spec_gate(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": True, "state": "ok", "error": ""}

    monkeypatch.setitem(gate_evidence._REGISTERED, "spec", spec_gate)
    root, run_id, _key = _spec_run(tmp_path, "reconcile")
    requests = root / ".factory" / "requests"
    requests.mkdir(parents=True, exist_ok=True)
    (requests / "CR-001.md").write_text("A change request\n", encoding="utf-8")
    spp.step_record(root, run_id, "review", workflow="spec", subject="")
    spp.step_record(root, run_id, "checks", workflow="spec", subject="")
    code, out, _err = spp.vsdd(root, "checkpoint", "spec", "--run", run_id,
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    data = json.loads(out)
    assert code == 1, data
    assert data["ok"] is False, data
    assert "CR-001.md" in data["error"], data
    record = decision_read(root, f"spec@{CYCLE}")
    assert record["status"] == "open"  # the close itself stands


def _invalidate_spec(root, *, commit: bool) -> None:
    """Mark the cycle's approved spec decision stale by its digest."""
    import json as _json

    path = root / ".factory" / "cycles" / CYCLE / "decisions" / "spec.json"
    record = _json.loads(path.read_text(encoding="utf-8"))
    record["digest"] = "0" * 16
    path.write_text(_json.dumps(record, indent=1) + "\n", encoding="utf-8")
    assert not commit


def test_t17_packet_budget_sections_and_accepted(tmp_path, monkeypatch):
    """Packets stay within PACKET_CAP with the head and the decide lines
    whole; the issues and recommended lines travel; an ingest close stores
    accepted (WR-survey-plan-17)."""
    from vsdd.state.decisions import decision_read

    def spec_gate(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": True, "state": "ok", "error": ""}

    monkeypatch.setitem(gate_evidence._REGISTERED, "spec", spec_gate)
    # The budget: 2,000 issues lines, the packet within the cap. Four
    # records carry them: one step record holds 64,000 bytes at most.
    root, run_id, _key = _spec_run(tmp_path, "budget")
    for chunk in range(4):
        flood = [
            f"the queue depth exceeds the budget on story "
            f"{chunk * 500 + index}"
            for index in range(500)
        ]
        spp.step_record(root, run_id, f"flood-{chunk}", workflow="spec",
                        subject="", data={"feasibility": {"issues": flood}})
    spp.step_record(root, run_id, "review", workflow="spec", subject="")
    spp.step_record(root, run_id, "checks", workflow="spec", subject="")
    code, out, _err = spp.vsdd(root, "checkpoint", "spec", "--run", run_id,
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    data = json.loads(out)
    assert code == 0, data
    _packet_holds(root, "spec")
    packet = (root / ".factory" / "cycles" / CYCLE / "decisions" /
              "spec.md").read_text(encoding="utf-8")
    assert "## How to decide" in packet  # the choice heading
    assert "vsdd decide spec" in packet  # the decide lines survive
    # The sections' lines travel when the budget lets them.
    root2, run2, _key = _spec_run(tmp_path / "lines", "lines")
    spp.step_record(root2, run2, "review", workflow="spec", subject="",
                    data={"feasibility": {"issues": ["the queue depth hurts"]},
                          "recommended": ["raise the budget"]})
    spp.step_record(root2, run2, "checks", workflow="spec", subject="")
    code, out, _err = spp.vsdd(root2, "checkpoint", "spec", "--run", run2,
                               "--json", key=spp.caller_key(root2), tmp=tmp_path)
    packet2 = (root2 / ".factory" / "cycles" / CYCLE / "decisions" /
               "spec.md").read_text(encoding="utf-8")
    assert "- the queue depth hurts" in packet2
    assert "- raise the budget" in packet2

    # The ingest close stores accepted: the ADR ids not rejected.
    def ingest_gate(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": True, "state": "ok", "error": ""}

    monkeypatch.setitem(gate_evidence._REGISTERED, "ingest", ingest_gate)
    root3 = spp.make(tmp_path / "accepted")
    adr = root3 / ".factory" / "specs" / "architecture" / "decisions"
    adr.mkdir(parents=True, exist_ok=True)
    (adr / "ADR-001.md").write_text(
        "---\nid: ADR-001\ntitle: The queue sizing\nstatus: proposed\n---\n\n"
        "The queue is sized.\n",
        encoding="utf-8",
    )
    key3 = spp.caller_key(root3)
    code, out, _err = spp.vsdd(root3, "survey", "ingest", "--json",
                               key=key3, tmp=tmp_path)
    run3 = json.loads(out)["run_id"]
    for stage in ("review", "coverage"):
        spp.step_record(root3, run3, stage, workflow="ingest", subject="")
    code, out, _err = spp.vsdd(root3, "checkpoint", "ingest", "--run", run3,
                               "--json", key=spp.caller_key(root3), tmp=tmp_path)
    data = json.loads(out)
    assert code == 0, data
    record = decision_read(root3, "spec@_standing")
    assert record["accepted"] == ["ADR-001"], record


def _FRAME():
    from vsdd.state.surveys import Frame

    return Frame(workflow="plan", lock=True, options=(), preconditions=(),
                 gates=(), decision="plan", module=None)

@pytest.fixture(autouse=True)
def plan_review_ok_local(monkeypatch):
    """Module-local twin of survey_plan_project.plan_review_ok
    (WR-survey-build-4): the close is the verdict's; these tests stand the
    plan/spec/feature review verdict in converged so the close mechanics are
    what each test exercises. "scenarios" keeps the real verdict (RS P9 b)."""

    import vsdd.state as state_pkg
    from vsdd.state import verdicts as _verdicts

    real = _verdicts.verdict
    converged = {"outcome": "converged", "reason": "clean", "head": "h0",
                 "blocking": [], "advisory": [], "deferred": [],
                 "dismissed": [], "coverage_missing": []}

    def fake(project, subject, workflow="story", **_waivers):
        if workflow in ("plan", "spec", "ingest", "feature") and subject != "scenarios":
            return dict(converged, subject=subject)
        return real(project, subject, workflow=workflow)

    _verdicts.verdict = fake
    yield
    _verdicts.verdict = real
    # ORCH-263: a read of ``vsdd.state.verdict`` while the fake stood
    # materialized the flat name from the module; the fake is lifted here, so
    # the cached flat name goes with it and the next read in this process
    # resolves the real function again — nothing of the fake outlives the
    # test on the package.
    state_pkg.__dict__.pop("verdict", None)



def test_an_ended_run_answers_what_its_close_said(tmp_path):
    """ORCH-164: a checkpoint on a run that ended blocked answers ``blocked``
    with the open decision of the unit and the time the run ended, the first
    close's own answer, and a second checkpoint answers the same; once the
    decision is settled the next checkpoint answers ``partial`` — a session
    that asks again is told the run is over, not sent to start the workflow."""
    root, run_id, _key = _spec_run(tmp_path, "endedblocked")
    from vsdd.state import steps
    from vsdd.state.runs import run_end, run_read

    result = {
        "step": {"run": run_id, "name": "review", "workflow": "spec",
                 "subject": "", "attempt": 1, "method": "tdd"},
        "status": "blocked",
        "summary": "the reviewer refused",
        "head": "abc",
        "blocked": {"kind": "reviewer_blocked", "reason": "not good"},
        "data": {},
    }
    steps.store_step(root, result, "reviewer", "abc")
    code, out, _err = spp.vsdd(root, "checkpoint", "spec", "--run", run_id,
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    data = json.loads(out)
    assert code == 0 and data["status"] == "blocked", data
    assert [row["id"] for row in data["decisions"]] == ["blocked.spec"], data
    if not run_read(root, run_id).get("ended"):
        run_end(root, run_id)
    ended = run_read(root, run_id).get("ended")
    assert ended, data

    # the session asks again on the ended run: the same word, the open
    # decision named, the end named
    for _ in (1, 2):
        code, out, _err = spp.vsdd(root, "checkpoint", "spec", "--run", run_id,
                                   "--json", key=spp.caller_key(root), tmp=tmp_path)
        again = json.loads(out)
        assert code == 0 and again["status"] == "blocked", again
        assert [row["id"] for row in again["decisions"]] == ["blocked.spec"], again
        assert again["ended"] == ended, again

    # the decision settled, the closure still not closed: partial, as before
    code, out, _err = spp.vsdd(root, "decide", "blocked.spec", "retry",
                               "--json", tmp=tmp_path)
    assert code == 0, out
    code, out, _err = spp.vsdd(root, "checkpoint", "spec", "--run", run_id,
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    settled = json.loads(out)
    assert code == 0 and settled["status"] == "partial", settled
    assert settled["decisions"] == [], settled
    assert settled["ended"] == ended, settled


def test_run_findings_answer_the_final_record_once(tmp_path, monkeypatch):
    """co-final-product-80-C1-2: each step counts once — the data of its
    final record, the highest attempt with the retry suffix cut — so an
    architecture attempt and its retry answer the item (and the run's
    issues) once, two different steps' distinct items both stand, and the
    ingest close's spec packet holds the line once."""
    from vsdd.state.surveys.steps import run_findings

    root, run_id, _key = _spec_run(tmp_path, "findings")
    spp.step_record(root, run_id, "architecture", workflow="spec", subject="",
                    data={"recommended": ["topology: single"],
                          "feasibility": {"issues": ["the queue blocks"]}},
                    attempt=1)
    spp.step_record(root, run_id, "architecture", workflow="spec", subject="",
                    data={"recommended": ["topology: single"],
                          "feasibility": {"issues": ["the queue blocks"]}},
                    attempt=2)
    spp.step_record(root, run_id, "review", workflow="spec", subject="",
                    data={"recommended": ["raise the budget"],
                          "feasibility": {"issues": ["distinct trouble"]}})
    spp.step_record(root, run_id, "checks", workflow="spec", subject="",
                    data={"recommended": ["first: cut"]})
    spp.step_record(root, run_id, "checks-retry1", workflow="spec", subject="",
                    data={"recommended": ["second: kept"]})
    issues, recommended = run_findings(root, run_id)
    assert issues == ["the queue blocks", "distinct trouble"], issues
    assert recommended == ["topology: single", "second: kept",
                           "raise the budget"], recommended

    # Through the spec frame's close the packet holds the line once.
    def spec_gate(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": True, "state": "ok", "error": ""}

    monkeypatch.setitem(gate_evidence._REGISTERED, "spec", spec_gate)
    root2 = spp.make(tmp_path / "findings-packet")
    toolchain = root2 / ".factory" / "specs" / "architecture" / "toolchain.toml"
    toolchain.parent.mkdir(parents=True, exist_ok=True)
    toolchain.write_text("[commands]\ntest = 'true'\n", encoding="utf-8")
    key2 = spp.caller_key(root2)
    code, out, _err = spp.vsdd(root2, "survey", "spec", "--json",
                               key=key2, tmp=tmp_path)
    run2 = json.loads(out)["run_id"]
    for attempt in (1, 2):
        spp.step_record(root2, run2, "architecture", workflow="spec",
                        subject="",
                        data={"recommended": ["topology: single"]},
                        attempt=attempt)
    for stage in ("review", "checks"):
        spp.step_record(root2, run2, stage, workflow="spec", subject="")
    code, out, _err = spp.vsdd(root2, "checkpoint", "spec", "--run", run2,
                               "--json", key=spp.caller_key(root2),
                               tmp=tmp_path)
    assert code == 0, json.loads(out)
    packet = (root2 / ".factory" / "cycles" / CYCLE / "decisions" /
              "spec.md").read_text(encoding="utf-8")
    assert packet.count("- topology: single") == 1, packet


def test_run_findings_order_is_the_steps_paths(tmp_path):
    """co-final-product-169-C1-3: the packet's order is the steps' path
    order, the order the base answered through ``steps_list`` — not the
    records' file times: two steps written in the reverse of their path
    order (review's record 50 ms before architecture's) answer
    architecture first."""
    from vsdd.state.surveys.steps import run_findings

    root, run_id, _key = _spec_run(tmp_path, "order")
    spp.step_record(root, run_id, "review", workflow="spec", subject="",
                    data={"recommended": ["from review"]})
    time.sleep(0.05)  # the file time must not order the answer
    spp.step_record(root, run_id, "architecture", workflow="spec", subject="",
                    data={"recommended": ["from architecture"]})
    _issues, recommended = run_findings(root, run_id)
    assert recommended == ["from architecture", "from review"], recommended


def _give_one_file_time(root, run_id):
    """Every record file of the run one file time, the kept play's
    ``same_time`` (the report of co-final-product-169)."""
    import os
    from vsdd.state.steps import steps_dir

    stamp = time.time_ns()
    for path in steps_dir(root, run_id).rglob("*.json"):
        os.utime(path, ns=(stamp, stamp))


def test_run_findings_rank_retries_above_the_file_times(tmp_path):
    """ORCH-1187: among a step and its retries the final record is told by
    what the names and the attempts say — the cut name, then the retry's
    number, then the attempt — never by the records' file times. The
    worlds are the kept play's cells c09, c10, c29 and c30 (the report of
    co-final-product-169): the retry's file written before the plain
    step's, every record file given one file time, the same with a later
    third step, and retry2 before the plain step before retry1; each
    answers the highest retry's items. Beside them the kept play's cell
    c14 — a first judgement that asked for a spike is stored at attempt 2
    and its retry at attempt 1 (spec.js names 'feasibility' and
    'feasibility-retry1'; the prelude raises the attempt once per spike) —
    and a run of more retries than nine (limits.step_attempts sets no
    cap): the retry's number is a number, not the name's text, so
    'checks-retry9' does not rank above 'checks-retry10'."""
    from vsdd.state.surveys.steps import run_findings

    # c09: the retry's file written before the plain step's
    root, run_id, _key = _spec_run(tmp_path, "retries-reverse")
    spp.step_record(root, run_id, "checks-retry1", workflow="spec", subject="",
                    data={"recommended": ["second"]})
    spp.step_record(root, run_id, "checks", workflow="spec", subject="",
                    data={"recommended": ["first"]})
    _issues, recommended = run_findings(root, run_id)
    assert recommended == ["second"], recommended

    # c10: 'checks' written, then 'checks-retry1', then every record file
    # given one file time — with equal times the path decided before
    # ('-' sorts before '.')
    root, run_id, _key = _spec_run(tmp_path, "retries-same-time")
    spp.step_record(root, run_id, "checks", workflow="spec", subject="",
                    data={"recommended": ["first"]})
    spp.step_record(root, run_id, "checks-retry1", workflow="spec", subject="",
                    data={"recommended": ["second"]})
    _give_one_file_time(root, run_id)
    _issues, recommended = run_findings(root, run_id)
    assert recommended == ["second"], recommended

    # c29: the same, with a later third step after the equalising
    root, run_id, _key = _spec_run(tmp_path, "retries-and-a-later-step")
    spp.step_record(root, run_id, "checks", workflow="spec", subject="",
                    data={"recommended": ["first"]})
    spp.step_record(root, run_id, "checks-retry1", workflow="spec", subject="",
                    data={"recommended": ["second"]})
    _give_one_file_time(root, run_id)
    time.sleep(0.05)
    spp.step_record(root, run_id, "zeta", workflow="spec", subject="",
                    data={"recommended": ["later"]})
    _issues, recommended = run_findings(root, run_id)
    assert recommended == ["second", "later"], recommended

    # c30: retry2 before the plain step before retry1
    root, run_id, _key = _spec_run(tmp_path, "retries-three")
    spp.step_record(root, run_id, "checks-retry2", workflow="spec", subject="",
                    data={"recommended": ["third"]})
    spp.step_record(root, run_id, "checks", workflow="spec", subject="",
                    data={"recommended": ["first"]})
    spp.step_record(root, run_id, "checks-retry1", workflow="spec", subject="",
                    data={"recommended": ["second"]})
    _issues, recommended = run_findings(root, run_id)
    assert recommended == ["third"], recommended

    # c14: the first attempt asked for a spike — stored at attempt 2 —
    # and the retry stands at attempt 1; the retry's number decides
    # before the attempt
    root, run_id, _key = _spec_run(tmp_path, "retries-spike-attempts")
    spp.step_record(root, run_id, "checks", workflow="spec", subject="",
                    attempt=1, data={"recommended": ["plain a1"]})
    spp.step_record(root, run_id, "checks", workflow="spec", subject="",
                    attempt=2, data={"recommended": ["plain a2"]})
    spp.step_record(root, run_id, "checks-retry1", workflow="spec", subject="",
                    attempt=1, data={"recommended": ["retry1 a1"]})
    _issues, recommended = run_findings(root, run_id)
    assert recommended == ["retry1 a1"], recommended

    # more retries than nine: the number is read as a number, not as the
    # name's text ('checks-retry9' must not rank above 'checks-retry10')
    root, run_id, _key = _spec_run(tmp_path, "retries-past-nine")
    spp.step_record(root, run_id, "checks", workflow="spec", subject="",
                    attempt=1, data={"recommended": ["plain"]})
    for number in range(1, 11):
        spp.step_record(root, run_id, "checks-retry%d" % number,
                        workflow="spec", subject="", attempt=1,
                        data={"recommended": ["r%d" % number]})
    _issues, recommended = run_findings(root, run_id)
    assert recommended == ["r10"], recommended


def test_run_findings_count_one_record_a_subject_and_cut_pair(tmp_path):
    """ORCH-1187: one record a (subject, cut name) pair — the same step
    name under two subjects of one run answers each subject's final record
    (the kept play's cell c15), not the one record the subject-blind map
    kept."""
    from vsdd.state.surveys.steps import run_findings

    root, run_id, _key = _spec_run(tmp_path, "retries-subjects")
    spp.step_record(root, run_id, "architecture", workflow="spec", subject="",
                    data={"recommended": ["subject empty a1"]})
    spp.step_record(root, run_id, "architecture", workflow="spec", subject="other",
                    data={"recommended": ["subject other a1"]})
    spp.step_record(root, run_id, "architecture", workflow="spec", subject="other",
                    attempt=2, data={"recommended": ["subject other a2"]})
    _issues, recommended = run_findings(root, run_id)
    assert recommended == ["subject empty a1", "subject other a2"], recommended



def test_run_findings_rank_the_attempt_within_one_name(tmp_path):
    """co-final-product-219, the report's tests-only repair: within one
    (subject, cut name) pair and one retry's number THE ATTEMPT DECIDES,
    read as a number. Attempts 9 and 10 of one step: the tenth is the final
    record, and its path sorts BEFORE the ninth's (``architecture.10.json``
    before ``architecture.9.json``), so the walk's path order does not
    stand in for the attempt — with the attempt taken out of the rank the
    two tie and the walk's last record, the ninth, answers. (Attempts 1
    and 2 do not show it: their paths sort as their numbers do.)"""
    from vsdd.state.surveys.steps import run_findings

    root, run_id, _key = _spec_run(tmp_path, "attempts-past-nine")
    for attempt in (9, 10):
        spp.step_record(root, run_id, "architecture", workflow="spec",
                        subject="", attempt=attempt,
                        data={"recommended": ["of attempt %d" % attempt]})
    _issues, recommended = run_findings(root, run_id)
    assert recommended == ["of attempt 10"], recommended
