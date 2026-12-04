"""The finish: the result call and the stop (plan spike-bounds 7, ``fi``;
D4). The entry comes from the real ``spike open``; the finding from the real
``spike record``."""

from __future__ import annotations

import json

from tests.hooks import test_spike_bounds_rule as ru
from tests.hooks import test_spike_bounds_support as sup
from tests.unit.test_registers_spikes_support import promised_registry  # noqa: F401
from tests.unit import test_registers_spikes_support as rs_sup
from vsdd.hooks import admissions

FINDING = {
    "question": "Does the fold hold?",
    "verdict": "confirmed",
    "answer": "it holds",
    "method": "read the source",
    "evidence": ["one line"],
    "confidence": 0.9,
}


def result(root):
    return sup.payload(root, "StructuredOutput", {"summary": "the spike is done"})


def stop(root, **extra):
    value = sup.payload(
        root,
        "SubagentStop",
        {},
        agent_id="a-runner",
        event="SubagentStop",
    )
    value.update(extra)
    return value


def record_finding(root, entry):
    finding = rs_sup.finding(entry["question"], ledger_id=entry["id"])
    path = root / "finding.json"
    path.write_text(json.dumps(finding), encoding="utf-8")
    env = rs_sup.marker_for(root, agent_id="a-runner", cwd=root)
    code, reply = rs_sup.spike(
        root, "spike", "record", "--id", entry["id"], "--json-file", str(path), "--json", environ=env
    )
    assert code == 0, reply


def seed_first_sight(root, when="2026-11-01T00:00:00.000Z"):
    admissions.note_runner(root, session_id=sup.SESSION, agent_id="a-runner", now=when)


def dispatch_entry(root) -> dict:
    """A dispatch-asked entry: main's dispatch is recorded by the rule, and
    the runner's ``spike open --question-file`` pairs it (asker dispatch)."""
    sup.fire(
        root,
        sup.payload(root, "Agent", {"subagent_type": sup.SPIKE, "prompt": "go"}, agent_id=None, agent_type=None),
        entries=(sup.ROW,),
    )
    request = root / "request.json"
    request.write_text(json.dumps(rs_sup.spike_request("Dispatched question")), encoding="utf-8")
    env = rs_sup.marker_for(root, agent_id="a-runner", cwd=root)
    code, reply = rs_sup.spike(
        root, "spike", "open", "--question-file", str(request), "--json", environ=env
    )
    assert code == 0 and reply["state"] == "opened", reply
    assert reply["entry"]["asker"] == "dispatch", reply["entry"]
    return reply["entry"]


def events_text(root) -> str:
    """Every event line the calls wrote (a pass prints nothing; the event
    log is the evidence of the let-through finishes)."""
    lines = []
    for path in sorted((root / "events").glob("**/*.jsonl")):
        lines.append(path.read_text(encoding="utf-8"))
    return "\n".join(lines)


def test_result_once(tmp_path):
    """B2: a runner with an unrecorded entry is refused once on the result
    call; the second is let through (fi::result_once)."""
    root = sup.make_project(tmp_path)
    entry = ru.open_entry(root)
    err = ru.blocked(root, result(root), "finish_unrecorded")
    assert entry["id"] in err
    code, _out, err2 = sup.fire(root, result(root))
    assert code == 0, err2
    assert 'spike.stop_unrecorded' in events_text(root)


def test_recorded_passes(tmp_path):
    """A recorded entry passes the result call at once (fi::recorded)."""
    root = sup.make_project(tmp_path)
    record_finding(root, ru.open_entry(root))
    sup.fire(root, result(root))  # the first result call is measured too
    code, _out, err = sup.fire(root, result(root))
    assert code == 0, err


def test_stop_once(tmp_path):
    """B2: a dispatched runner's stop is refused once, then let through with
    ``spike.stop_unrecorded`` (fi::stop_once)."""
    root = sup.make_project(tmp_path)
    dispatch_entry(root)
    err = ru.blocked(root, stop(root), "finish_unrecorded")
    assert "has no recorded finding" in err
    code, _out, err2 = sup.fire(root, stop(root, stop_hook_active=True))
    assert code == 0, err2
    assert "spike.stop_unrecorded" in events_text(root), events_text(root)


def test_no_entry_result(tmp_path):
    """O3: a runner whose open was refused or answered cached passes its
    result call (the no-entry result cell)."""
    root = sup.make_project(tmp_path)
    code, _out, err = sup.fire(root, result(root))
    assert code == 0, err


def test_step_stop_passes(tmp_path):
    """D4: the stop acts only when the entry's asker is ``dispatch``; a
    step-asked runner is held by its result call alone (fi::step_stop)."""
    root = sup.make_project(tmp_path)
    run_id, key = rs_sup.prepare(root, "Step asked spike")
    env = rs_sup.marker_for(root, agent_id="a-runner", cwd=root)
    code, reply = rs_sup.spike(
        root, "spike", "open", "--run", run_id, "--step", key, "--json", environ=env
    )
    assert code == 0 and reply["state"] == "opened", reply
    code, _out, err = sup.fire(root, stop(root))
    assert code == 0, err


def test_named_increment(tmp_path):
    """O5: a named entry is recorded when this agent's ``sessions`` line is
    one ``spike record --increment`` wrote; the named remedy says
    ``--increment``."""
    root = sup.make_project(tmp_path)
    env = rs_sup.marker_for(root, agent_id="a-runner", cwd=root)
    run_id = rs_sup.open_run(root, request="Named spike")["id"]
    import subprocess

    made = subprocess.run(
        ["git", "-C", str(root), "worktree", "add", "-q", "-b", "spike/bounds-x",
         ".worktrees/spike-bounds-x", "HEAD"],
        capture_output=True, text=True,
    )
    assert made.returncode == 0, made.stderr
    code, reply = rs_sup.spike(
        root, "spike", "open", "--name", "bounds-x", "--run", run_id, "--json", environ=env
    )
    assert code == 0, reply
    entry_id = reply["entry"]["id"]
    seed_first_sight(root)
    err = ru.blocked(root, ru.table_case(root, "open"), "time_box_over")
    assert "--increment" in err, err
    # the open wrote this agent's sessions line, and the line is no
    # increment: the finish is refused until the command records one
    # (ORCH-87, way A)
    err = ru.blocked(root, result(root), "finish_unrecorded")
    assert "--increment" in err, err
    finding = {"ledger_id": entry_id, "answer": "one increment done"}
    path = root / "increment.json"
    path.write_text(json.dumps(finding), encoding="utf-8")
    code, reply = rs_sup.spike(
        root, "spike", "record", "--increment", "--id", entry_id,
        "--json-file", str(path), "--json", environ=env,
    )
    assert code == 0, reply
    # the refusal above wrote the one refusal's note: it is cleared, so
    # this pass is earned by the mark, not by the once-refusal rule
    noted = json.loads(admissions.session_path(root, sup.SESSION).read_text(encoding="utf-8"))
    noted["runners"]["a-runner"]["finish_refused"] = False
    admissions.session_path(root, sup.SESSION).write_text(json.dumps(noted), encoding="utf-8")
    code, _out, err = sup.fire(root, result(root))
    assert code == 0, err


def test_hook_active(tmp_path):
    """A refused stop holds an agent that returns text: with
    ``stop_hook_active`` the first stop is let through and logged (D4)."""
    root = sup.make_project(tmp_path)
    dispatch_entry(root)
    code, _out, err = sup.fire(root, stop(root, stop_hook_active=True))
    assert code == 0, err
    assert "spike.stop_unrecorded" in events_text(root), events_text(root)


def test_kill_mark(tmp_path):
    """5.2: a kill after the note and before the block leaves the next
    finish passing and logged (fi::kill_mark)."""
    root = sup.make_project(tmp_path)
    dispatch_entry(root)
    admissions.mark_runner(root, session_id=sup.SESSION, agent_id="a-runner", finish_refused=True)
    code, _out, err = sup.fire(root, result(root))
    assert code == 0, err
    assert "spike.stop_unrecorded" in events_text(root), events_text(root)


def test_stop_unmeasured(tmp_path, monkeypatch):
    """5.1: any fault at a stop is the one broad ``except``: pass, with
    ``spike.stop_unrecorded`` naming the error (fi::stop_unmeasured)."""
    root = sup.make_project(tmp_path)
    dispatch_entry(root)
    monkeypatch.setattr(admissions, "runner_entry", lambda ctx: (_ for _ in ()).throw(RuntimeError("boom")))
    code, _out, err = sup.fire(root, stop(root))
    assert code == 0, err
    text = events_text(root)
    assert "spike.stop_unrecorded" in text and "boom" in text, text


def test_mark_fails(tmp_path, monkeypatch):
    """5.1: a fault of the note at the stop is the pass and the event, never
    a crash (fi::mark_fails)."""

    class Broken(Exception):
        pass

    def broken(*a, **kw):
        raise Broken("the note cannot be written")

    root = sup.make_project(tmp_path)
    dispatch_entry(root)
    monkeypatch.setattr(admissions, "note_runner", broken)
    code, _out, err = sup.fire(root, stop(root))
    assert code == 0, err
    text = events_text(root)
    assert "spike.stop_unrecorded" in text and "the note cannot be written" in text, text
