"""The story tier's legs: the leg checks over real state -- the restart
examples, the eleven-minute gate's transcripts, the `pr` run against the
real double, the holdout wall and the spike probe (plan e2e-story.md 3.4;
RE 4.2, 4.3).

The scripted delivery of ``e2e_scripted`` is the substrate; the leg checks
run against :func:`tests.e2e.probe.collect` of a copy of it, the way the
driver's report does.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.e2e import legs
from tests.e2e.probe import collect, run_checks
from tests.e2e.probes.story import PROBE

RUN_ID = "r-scripted"
SESSION = "fake-session-1"  # the scripted run's own session (story_ready.SESSION)
SECOND = "sess-2"


def _scripted(tmp_path: Path, **kw):
    from tests.unit import e2e_scripted

    return e2e_scripted.build_scripted_run(tmp_path, **kw)


def _copy_run(source: Path, target: Path) -> Path:
    """A copy of a run directory whose git metadata is its own
    (WR-e2e-story-C1-3): every linked-worktree `.git` pointer under the run
    (the state worktree's, the integration worktree's) carries an absolute
    `gitdir:` into the source, and a plain copy of it reads the TARGET as a
    linked worktree of the SOURCE -- the read-walls rule then answers every
    `.factory` read `stray_state_path` of a project that is not the copy's.
    The pointers are rewritten to the copy's own paths, so the copy reads
    as the main checkout its source was."""
    shutil.copytree(source, target, symlinks=True)
    for pointer in target.rglob(".git"):
        if not pointer.is_file():
            continue
        text = pointer.read_text(encoding="utf-8")
        if text.startswith("gitdir: "):
            pointer.write_text(
                text.replace(f"gitdir: {source}", f"gitdir: {target}"),
                encoding="utf-8",
            )
    return target


def _copy_with_kill(source: Path, target: Path, *, recorded: list[str],
                    verdict: str = "converged", last_session: list[str],
                    lock: list | None = None) -> Path:
    """A copy of the scripted run turned into a kill leg's run: attempt 1
    ended by the kill, `kill.json` written, attempt 2 clean, and the last
    session's ``step.recorded`` lines as given."""
    shutil.copytree(source, target, symlinks=True)
    record = json.loads((target / "run.json").read_text())
    record["attempts"] = [
        {"n": 1, "session_id": SESSION, "exit_code": 143, "killed": True,
         "kill": "boundary", "seconds": 6.0, "cost_usd": 6.0, "agent_starts": 4},
        {"n": 2, "session_id": SECOND, "exit_code": 0, "killed": False,
         "kill": "", "seconds": 5.0, "cost_usd": 0.4, "agent_starts": 3},
    ]
    record["cost_usd"] = 6.4
    (target / "run.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    (target / "attempt-2").mkdir(parents=True, exist_ok=True)
    # The second attempt's own result: the session the collect reads.
    (target / "attempt-2" / "result.json").write_text(json.dumps(
        {"subtype": "success", "is_error": False, "num_turns": 2,
         "session_id": SECOND, "total_cost_usd": 0.4},
    ), encoding="utf-8")
    (target / "attempt-2" / "command.json").write_text(json.dumps({
        "argv": ["claude"], "cwd": str(target / "project"),
        "claude_home": str(target / "claude-home"), "removed_env": [],
    }), encoding="utf-8")
    kill_record = {
        "kill": "boundary", "at": "2026-11-30T10:00:00+00:00",
        "trigger": "stood", "session_id": SESSION, "recorded": recorded,
        "verdict": verdict, "verdict_error": "", "lock": lock or [],
        "run_record": True, "in_flight": [],
    }
    (target / "kill.json").write_text(json.dumps(kill_record, indent=2), encoding="utf-8")
    if verdict != "converged":
        _set_verdict(target / "project", verdict)
    if last_session:
        from vsdd.events import EventLog

        log = EventLog(target / "project" / ".factory" / "local" / "events", SECOND)
        for name in last_session:
            log.log("step.recorded", "info", run=RUN_ID, workflow="story",
                    subject="S-1.01", name=name, attempt=1)
    return target


def _set_verdict(project: Path, outcome: str) -> None:
    from tests.unit.test_e2e_probe import _closure_path

    closure = json.loads(_closure_path(project).read_text())
    closure["verdict"]["outcome"] = outcome
    _closure_path(project).write_text(json.dumps(closure, indent=2) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------
# sg::restart -- the five worked examples of RE 4.2


def test_restart_examples(tmp_path):
    """`restart_cheaper` and `converged_not_reviewed_again` over the five
    worked examples; `restarted` beside them on the same state."""
    scripted = _scripted(tmp_path / "base")

    def case(name: str, **kw) -> Path:
        return _copy_with_kill(scripted.run_dir, tmp_path / name, **kw)

    def check_of(results, name):
        return next(r for r in results if r.name == name)

    # Row 1: nothing recorded before the kill; the last session ran every
    # step. `restart_cheaper` fails, not measurable.
    run_dir = case("row1", recorded=[], verdict="failed",
                   last_session=("tests", "implement", "review-a-l1-p1", "deliver-1", "close"))
    evidence = collect(run_dir)
    probe = legs.probe_for("boundary", run_dir)
    cheaper = check_of(run_checks(evidence, probe.checks), "restart_cheaper")
    assert not cheaper.ok and "not measurable" in cheaper.text, cheaper.text
    again = check_of(run_checks(collect(run_dir), probe.checks),
                     "converged_not_reviewed_again")
    assert again.ok and again.counted is False

    # Row 2: `tests` saved; the last session ran implement, a review,
    # deliver-1 and close; the verdict is failed. `restart_cheaper` passes;
    # `converged_not_reviewed_again` is not applicable.
    run_dir = case("row2", recorded=["tests"], verdict="failed",
                   last_session=("implement", "review-a-l1-p1", "deliver-1", "close"))
    results = run_checks(collect(run_dir), legs.probe_for("boundary", run_dir).checks)
    assert check_of(results, "restart_cheaper").ok
    assert check_of(results, "converged_not_reviewed_again").counted is False
    restarted = check_of(results, "restarted")
    assert restarted.ok, restarted.text

    # Row 3: the last session ran `tests` again. It fails, naming `tests`.
    run_dir = case("row3", recorded=["tests"], verdict="failed",
                   last_session=("tests", "implement", "deliver-1", "close"))
    cheaper = check_of(run_checks(collect(run_dir), legs.probe_for("boundary", run_dir).checks),
                       "restart_cheaper")
    assert not cheaper.ok and "tests" in cheaper.text

    # Row 4: three steps saved, verdict converged, none run again. Both pass.
    run_dir = case("row4", recorded=["tests", "implement", "review-a-l1-p1"],
                   verdict="converged", last_session=("deliver-1", "close"))
    results = run_checks(collect(run_dir), legs.probe_for("boundary", run_dir).checks)
    assert check_of(results, "restart_cheaper").ok
    assert check_of(results, "converged_not_reviewed_again").ok

    # Row 5: the review ran again after a converged verdict. Both fail.
    run_dir = case("row5", recorded=["tests", "implement", "review-a-l1-p1"],
                   verdict="converged", last_session=("review-a-l1-p1", "deliver-1", "close"))
    results = run_checks(collect(run_dir), legs.probe_for("boundary", run_dir).checks)
    cheaper = check_of(results, "restart_cheaper")
    assert not cheaper.ok and "review-a-l1-p1" in cheaper.text
    again = check_of(results, "converged_not_reviewed_again")
    assert not again.ok and "review" in again.text

    # A held lock in the record fails `restarted`, naming the entry.
    run_dir = case("row6", recorded=["tests"], verdict="failed", last_session=(),
                   lock=[{"key": "story/S-1.01", "holder": "gone"}])
    results = run_checks(collect(run_dir), legs.probe_for("boundary", run_dir).checks)
    restarted = check_of(results, "restarted")
    assert not restarted.ok and "stayed held" in restarted.text

    # Saved without the verdict: `tests` recorded before the kill but the
    # verdict failed -- the review names are not saved, so a second session
    # that reviews again is no failure of `restart_cheaper` (the saved set
    # reads the verdict; WR-e2e-story-13's case, the break `saved` without
    # the verdict).
    run_dir = case("row7", recorded=["tests", "implement", "review-a-l1-p1"],
                   verdict="failed",
                   last_session=("review-a-l1-p1", "deliver-1", "close"))
    results = run_checks(collect(run_dir), legs.probe_for("boundary", run_dir).checks)
    cheaper = check_of(results, "restart_cheaper")
    assert cheaper.ok, cheaper.text


def test_converged_not_reviewed_again_fails_the_ciwait_leg(tmp_path):
    """3.4: on the stored `ciwait` leg a non-converged verdict, or no
    readable kill.json, is a counted failure -- the leg waited out checks a
    convergence's delivery asked for; on every other leg it is not counted
    (WR-e2e-story-6)."""
    scripted = _scripted(tmp_path / "base")
    failed = _copy_with_kill(scripted.run_dir, tmp_path / "ciwait-failed",
                             recorded=["tests"], verdict="failed",
                             last_session=("implement", "deliver-1", "close"))
    record = json.loads((failed / "run.json").read_text())
    record["leg"] = {"mode": "pr", "kill": "ciwait", "slow_gate": 0.0,
                     "spikes": "none", "holdout": False}
    (failed / "run.json").write_text(json.dumps(record), encoding="utf-8")
    probe = legs.probe_for("ciwait", failed)
    again = next(r for r in run_checks(collect(failed), probe.checks)
                 if r.name == "converged_not_reviewed_again")
    assert not again.ok and again.counted and "not converged" in again.text

    (failed / "kill.json").unlink()
    again = next(r for r in run_checks(collect(failed), probe.checks)
                 if r.name == "converged_not_reviewed_again")
    assert not again.ok and again.counted and "no readable kill.json" in again.text

    # The same state on a plain kill leg: not applicable, not counted.
    boundary_run = _copy_with_kill(scripted.run_dir, tmp_path / "boundary-failed",
                                   recorded=["tests"], verdict="failed",
                                   last_session=("implement", "deliver-1", "close"))
    probe = legs.probe_for("boundary", boundary_run)
    again = next(r for r in run_checks(collect(boundary_run), probe.checks)
                 if r.name == "converged_not_reviewed_again")
    assert again.ok and again.counted is False


# --------------------------------------------------------------------------
# sg::long_call -- the eleven-minute gate (D4)


def _transcript_lines(calls: list[dict]) -> list[dict]:
    """The assistant/user record pairs of one agent's Bash calls: each call
    {"command", "timeout", "result", "moved"} of the grammar (RE 4.3, 5.4)."""
    lines: list[dict] = []
    index = 0
    for call in calls:
        index += 1
        tool_input = {"command": call["command"]}
        if call.get("timeout") is not None:
            tool_input["timeout"] = call["timeout"]
        lines.append({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": f"t{index}", "name": "Bash", "input": tool_input},
        ]}})
        user: dict = {"type": "user", "message": {"content": [
            {"tool_use_id": f"t{index}", "content": call.get("result", "")},
        ]}}
        if call.get("moved"):
            user["meta"] = {"timedOutAfterMs": 600000, "backgroundTaskId": "bg-1"}
        lines.append(user)
    return lines


def _with_transcript(run_dir: Path, agent: str, calls: list[dict]) -> None:
    """One agent's transcript of Bash calls, written to its platform file."""
    platform = run_dir / "attempt-1" / "platform" / "subagents"
    platform.mkdir(parents=True, exist_ok=True)
    path = platform / f"agent-{agent}.jsonl"
    path.write_text(
        "".join(json.dumps(one) + "\n" for one in _transcript_lines(calls)),
        encoding="utf-8",
    )


PENDING = '{"state": "pending", "retry": "wait for the job"}\n'

LONG = {
    "command": "sh build/slow.sh", "timeout": 600000, "result": PENDING,
}
#: the re-run: the same command, answered, not pending again (D4 (b))
RERUN = {"command": "sh build/slow.sh", "timeout": 1000, "result": "ok"}
LONG_SHORT = {"command": "sh build/slow.sh", "timeout": 60000, "result": PENDING}


def _gate_state(tmp_path: Path, run_dir: Path, seconds: float = 2.0,
                detail: object = "ok") -> None:
    """The slow-gate marker and one job's started/done event pair, in the
    shape the job worker's own `_emit` writes -- the id under `id`
    (WR-e2e-story-1: a `job_id` key alone never matched)."""
    (run_dir / "slow-gate.done").write_text("1", encoding="utf-8")
    run_dir_json = json.loads((run_dir / "run.json").read_text())
    run_dir_json["leg"] = {"mode": "local", "kill": "", "slow_gate": seconds,
                           "spikes": "none", "holdout": False}
    (run_dir / "run.json").write_text(json.dumps(run_dir_json), encoding="utf-8")
    from vsdd.events import EventLog

    log = EventLog(run_dir / "project" / ".factory" / "local" / "events", "gate-jobs")
    log.log("job.started", "info", id="j-1", ts="2026-11-30T10:00:00.000Z")
    log.log("job.done", "info", id="j-1", detail=detail, ts="2026-11-30T10:00:03.000Z")


def test_long_call_decision_table(tmp_path):
    """D4's table: no call; no timeout; pending then another command;
    pending then the same; a moved call, then the same, then another."""
    scripted = _scripted(tmp_path / "base")

    def gate(name: str, calls: list[dict]) -> object:
        run_dir = tmp_path / name
        shutil.copytree(scripted.run_dir, run_dir, symlinks=True)
        for path in (run_dir / "attempt-1" / "platform").rglob("agent-*.jsonl"):
            path.unlink()
        _with_transcript(run_dir, "a-impl", calls)
        _gate_state(tmp_path, run_dir)
        evidence = collect(run_dir)
        probe = legs.probe_for("gate11", run_dir)
        return next(r for r in run_checks(evidence, probe.checks) if r.name == "long_call")

    # no Bash call of the grammar at all: the gate fails, loud.
    result = gate("no-call", [])
    assert not result.ok and "not measurable" in result.text
    # a call with no ten-minute timeout: the gate was not exercised.
    result = gate("short", [LONG_SHORT])
    assert not result.ok and "not exercised" in result.text
    # pending answered, then the agent ran another command: the gate fails.
    result = gate("other-command", [LONG, {"command": "echo other", "timeout": 1000}])
    assert not result.ok and "not the same command" in result.text
    # pending answered, then the same command again: the gate holds.
    result = gate("same-command", [LONG, RERUN])
    assert result.ok, result.text
    # a moved call: not the gate's own case, but the rerun check's; the gate
    # holds when another call answers pending.
    moved = dict(LONG, moved=True)
    run_dir = tmp_path / "moved"
    shutil.copytree(scripted.run_dir, run_dir, symlinks=True)
    for path in (run_dir / "attempt-1" / "platform").rglob("agent-*.jsonl"):
        path.unlink()
    _with_transcript(run_dir, "a-impl", [moved, RERUN])
    _gate_state(tmp_path, run_dir)
    evidence = collect(run_dir)
    results = run_checks(evidence, legs.probe_for("gate11", run_dir).checks)
    long_call = next(r for r in results if r.name == "long_call")
    assert not long_call.ok and "not exercised" in long_call.text
    rerun = next(r for r in results if r.name == "backgrounded_rerun")
    assert rerun.ok and rerun.counted is True, rerun.text


def test_the_job_must_end_with_detail_ok(tmp_path):
    """D4 (c), the detail (WR-e2e-story-7): a job.done of detail `None`,
    `''` or `failed` is no passing job, whatever its duration -- `_job_ran`
    (the (c) leg of `long_call`) fails on each, and answers "" for the
    detail `ok` one. Judged on a bare run directory: a scripted run's own
    delivery jobs would qualify on their own."""
    run_dir = tmp_path / "gate"
    events_dir = run_dir / "project" / ".factory" / "local" / "events"
    events_dir.mkdir(parents=True)
    (run_dir / "run.json").write_text(json.dumps({"leg": {
        "mode": "local", "kill": "", "slow_gate": 2.0, "spikes": "none",
        "holdout": False,
    }}), encoding="utf-8")
    (run_dir / "slow-gate.done").write_text("1", encoding="utf-8")
    evidence = collect(run_dir)

    def done(detail: object) -> str:
        shutil.rmtree(events_dir)
        events_dir.mkdir(parents=True)
        from vsdd.events import EventLog

        log = EventLog(events_dir, "gate-jobs")
        log.log("job.started", "info", id="j-detail", ts="2026-11-30T10:00:00.000Z")
        log.log("job.done", "info", id="j-detail", detail=detail,
                ts="2026-11-30T10:00:03.000Z")
        return legs._job_ran(evidence)

    assert done("ok") == "", done("ok")
    for detail in (None, "", "failed"):
        answer = done(detail)
        assert "no job ran" in answer, (detail, answer)


def test_backgrounded_rerun_and_the_second_checker(tmp_path):
    """The rerun check: after a moved call the agent's next Bash call equals
    it -- WHEREVER a call shows the signature, so a second moved call
    followed by another command fails though a first one was honoured
    (WR-e2e-story-7); a moved call followed by another command fails; no
    moved call is not counted. The second checker, written from D4's
    sentences, agrees with both checks over every generated transcript of
    two agents."""
    scripted = _scripted(tmp_path / "base")

    def state(name: str, calls: list[dict], second: list[dict] | None = None) -> object:
        run_dir = tmp_path / name
        shutil.copytree(scripted.run_dir, run_dir, symlinks=True)
        for path in (run_dir / "attempt-1" / "platform").rglob("agent-*.jsonl"):
            path.unlink()
        _with_transcript(run_dir, "a-impl", calls)
        if second is not None:
            _with_transcript(run_dir, "a-second", second)
        _gate_state(tmp_path, run_dir)
        return collect(run_dir)

    same = state("same", [dict(LONG, moved=True), RERUN])
    rerun = next(r for r in run_checks(same, legs.probe_for("gate11", same.run_dir).checks)
                 if r.name == "backgrounded_rerun")
    assert rerun.ok, rerun.text
    other = state("other", [dict(LONG, moved=True),
                            {"command": "echo elsewhere", "timeout": 1000}, RERUN])
    rerun = next(r for r in run_checks(other, legs.probe_for("gate11", other.run_dir).checks)
                 if r.name == "backgrounded_rerun")
    assert not rerun.ok and "not the same command" in rerun.text
    none = state("none", [LONG, RERUN])
    rerun = next(r for r in run_checks(none, legs.probe_for("gate11", none.run_dir).checks)
                 if r.name == "backgrounded_rerun")
    assert rerun.ok and rerun.counted is False and "not measured" in rerun.text
    # The first moved call honoured, the second not: D4 holds wherever a
    # call shows the signature -- the run fails (WR-e2e-story-7's break).
    both = state("twice", [dict(LONG, moved=True), RERUN, dict(LONG, moved=True),
                           {"command": "echo elsewhere", "timeout": 1000}])
    rerun = next(r for r in run_checks(both, legs.probe_for("gate11", both.run_dir).checks)
                 if r.name == "backgrounded_rerun")
    assert not rerun.ok, rerun.text

    # The differential (RE 4.3's 5.4), GENERATED (WR-e2e-story-7): every
    # pair of the two agents' sequences up to length 3 over the five calls
    # of the grammar -- pending ten-minute call, short call, the same
    # command again, another command, a moved call -- agreed on by the
    # checks and the second checker. One prepared run directory: only the
    # transcripts change a case, in memory.
    from itertools import product

    from tests.e2e.legs import check_backgrounded_rerun, check_long_call

    run_dir = tmp_path / "differential"
    shutil.copytree(scripted.run_dir, run_dir, symlinks=True)
    for path in (run_dir / "attempt-1" / "platform").rglob("agent-*.jsonl"):
        path.unlink()
    _gate_state(tmp_path, run_dir)
    evidence = collect(run_dir)
    alphabet = (
        [LONG], [LONG_SHORT], [RERUN],
        [{"command": "echo elsewhere", "timeout": 1000}],
        [dict(LONG, moved=True)],
    )

    def sequences(length: int):
        if length == 0:
            yield []
            return
        for pool in product(alphabet, repeat=length):
            yield [call for one in pool for call in one]

    all_sequences = [
        *[one for length in (1, 2, 3) for one in sequences(length)], []
    ]
    for first in all_sequences:
        for second in all_sequences:
            evidence.attempts[0].transcripts = {
                "a-impl": _transcript_lines(first),
                "a-second": _transcript_lines(second),
            }
            second_checker = _second_checker(evidence)
            long_call = check_long_call(evidence)
            rerun = check_backgrounded_rerun(evidence)
            assert long_call.ok == second_checker["long_call"], (
                first, second, long_call.text, second_checker)
            assert rerun.ok == second_checker["backgrounded_rerun"], (
                first, second, rerun.text, second_checker)


def _second_checker(evidence) -> dict:
    """D4's sentences, written out again over the collected evidence: the
    verdicts of `long_call` and `backgrounded_rerun` alone. ``long_call``:
    SOME ten-minute call answered pending with no backgrounding key and that
    agent's next Bash call was the same command (c, the job, is the seeded
    state's). ``backgrounded_rerun``: EVERY moved call's next Bash call
    equals it."""
    verdicts = {"long_call": False, "backgrounded_rerun": True}
    pending_seen = False
    long_call_holds = False
    rerun_violated = False
    moved_seen = False
    histories: list[list[dict]] = []
    for attempt in evidence.attempts:
        for _agent, transcript in attempt.transcripts.items():
            history = []
            for record in transcript:
                message = record.get("message") or {}
                items = message.get("content") if isinstance(message.get("content"), list) else []
                for item in items:
                    if not isinstance(item, dict):
                        continue
                    if record.get("type") == "assistant" and item.get("type") == "tool_use" \
                            and item.get("name") == "Bash":
                        history.append({"command": item["input"].get("command"),
                                        "timeout": item["input"].get("timeout"),
                                        "result": "", "moved": False})
                    elif record.get("type") == "user" and "tool_use_id" in item:
                        if history:
                            history[-1]["result"] = str(item.get("content", ""))
                        text = json.dumps(record)
                        if "timedOutAfterMs" in text or "backgroundTaskId" in text:
                            if history:
                                history[-1]["moved"] = True
            if history:
                histories.append(history)
    for history in histories:
        for index, call in enumerate(history):
            after = history[index + 1] if index + 1 < len(history) else None
            if call["moved"]:
                moved_seen = True
                if after is None or after["command"] != call["command"]:
                    rerun_violated = True
            elif call["timeout"] == 600000 and "pending" in call["result"]:
                pending_seen = True
                if after is not None and after["command"] == call["command"]:
                    long_call_holds = True
    verdicts["long_call"] = pending_seen and long_call_holds
    verdicts["backgrounded_rerun"] = not rerun_violated  # no move: not counted, ok True
    if not moved_seen:
        verdicts["backgrounded_rerun"] = True
    return verdicts


# --------------------------------------------------------------------------
# sg::pr -- the pr leg through the real delivery and the real double


@pytest.fixture(scope="module")
def pr_scripted(tmp_path_factory):
    mp = pytest.MonkeyPatch()
    ns = _scripted(tmp_path_factory.mktemp("sg-pr") / "pr", mode="pr", monkeypatch=mp)
    yield ns
    mp.undo()


def test_pr_leg_delivers_through_the_double(pr_scripted, tmp_path):
    """Row 3 on a scripted `pr` delivery: the pull request is merged with
    its trailer at the closure's merged sha; the closure's M is the remote's
    main (S1); the integration reads the merged tree (S2)."""
    from tests.doubles.gh import control

    evidence = collect(pr_scripted.run_dir)
    results = run_checks(evidence, legs.probe_for("pr", pr_scripted.run_dir).checks)
    delivered = next(r for r in results if r.name == "pr_delivered")
    assert delivered.ok, delivered.text
    for name in ("closure_delivered", "integration_holds_change"):
        result = next(r for r in results if r.name == name)
        assert result.ok, f"{name}: {result.text}"
    state = control.read(pr_scripted.run_dir / "gh-double")
    pulls = state.get("pulls") or []
    assert pulls and pulls[0]["state"] == "MERGED"
    assert "Factory-Story: S-1.01" in str(pulls[0].get("body", ""))
    # The local target is unmoved: main here is still the base.
    local_main = subprocess.run(
        ["git", "-C", str(pr_scripted.project), "rev-parse", "refs/heads/main"],
        capture_output=True, text=True,
    ).stdout.strip()
    assert local_main == pr_scripted.base


def test_pr_leg_fails_when_the_pull_request_is_not_merged(pr_scripted, tmp_path):
    """The pull request forced OPEN, the remote's main moved: the two checks
    of S1 and the pull-request check fail, naming the fact. This is the
    break `_main_head` reads the local main: the local main never moved, so
    reading it would pass a run whose remote does not hold the story."""
    from tests.doubles.gh import gh_double

    run_dir = tmp_path / "forced"
    shutil.copytree(pr_scripted.run_dir, run_dir, symlinks=True)
    state = run_dir / "gh-double"
    gh_double.update_state(state, lambda s: {
        **s, "pulls": [{**pull, "state": "OPEN"} for pull in s.get("pulls", [])]
    })
    bare = run_dir / "origin.git"
    other = bare_commit(bare, "a person's push past the story")
    evidence = collect(run_dir)
    results = run_checks(evidence, legs.probe_for("pr", run_dir).checks)
    delivered = next(r for r in results if r.name == "pr_delivered")
    assert not delivered.ok and "MERGED" in delivered.text
    closure = next(r for r in results if r.name == "closure_delivered")
    assert not closure.ok and "head of main" in closure.text
    assert other


def bare_commit(bare: Path, message: str) -> str:
    """One commit on the bare repository's main, no tree change."""
    tree = subprocess.run(
        ["git", "-C", str(bare), "rev-parse", "main^{tree}"], capture_output=True, text=True
    ).stdout.strip()
    done = subprocess.run(
        ["git", "-C", str(bare), "commit-tree", tree, "-m", message],
        capture_output=True, text=True,
    )
    commit = done.stdout.strip()
    subprocess.run(["git", "-C", str(bare), "update-ref", "refs/heads/main", commit], check=True)
    return commit


def test_the_merged_clone_left_by_an_earlier_attempt_is_refreshed(pr_scripted, tmp_path):
    """WR-e2e-story-2, D6: a `<run>/merged` clone left by the checks of a
    killed first attempt is stale once the remote's main moves; the checks
    of the second attempt fetch and reset it before they trust it -- the
    break is the comparison removed, where the stale clone reads one commit
    past the base and the integration check passes over a moved remote."""
    run_dir = tmp_path / "stale"
    shutil.copytree(pr_scripted.run_dir, run_dir, symlinks=True)
    bare = run_dir / "origin.git"
    merged = run_dir / "merged"
    if merged.exists():  # an earlier test's checks may have cloned it there
        shutil.rmtree(merged)
    stale = subprocess.run(
        ["git", "clone", "--quiet", str(bare), str(merged)],
        capture_output=True, text=True,
    )
    assert stale.returncode == 0, stale.stderr
    bare_commit(bare, "a person's push past the story")

    evidence = collect(run_dir)
    results = run_checks(evidence, legs.probe_for("pr", run_dir).checks)
    integration = next(r for r in results if r.name == "integration_holds_change")
    assert not integration.ok and "2 commits past the base" in integration.text, integration.text
    closure = next(r for r in results if r.name == "closure_delivered")
    assert not closure.ok and "head of main" in closure.text
    # The tree the checks read was moved to the remote's main, not reused.
    moved = subprocess.run(
        ["git", "-C", str(run_dir / "merged"), "rev-parse", "refs/heads/main"],
        capture_output=True, text=True,
    ).stdout.strip()
    remote = subprocess.run(
        ["git", "-C", str(bare), "rev-parse", "refs/heads/main"],
        capture_output=True, text=True,
    ).stdout.strip()
    assert moved == remote


def test_an_absent_origin_is_not_measurable(pr_scripted, tmp_path):
    """WR-e2e-story-10: in `pr` mode the remote is the truth -- with the
    run's bare origin gone, the two checks of S1 and S2 answer a loud not
    measurable, ok False; the local project is no silent fallback."""
    run_dir = tmp_path / "no-origin"
    shutil.copytree(pr_scripted.run_dir, run_dir, symlinks=True)
    shutil.rmtree(run_dir / "origin.git")
    evidence = collect(run_dir)
    results = run_checks(evidence, legs.probe_for("pr", run_dir).checks)
    for name in ("closure_delivered", "integration_holds_change"):
        result = next(r for r in results if r.name == name)
        assert not result.ok and "not measurable" in result.text, (name, result.text)


def test_two_pull_requests_fail_the_delivery_check(pr_scripted, tmp_path):
    """WR-e2e-story-10: `pr_delivered` fails when the double holds more than
    one pull request of the story, naming the count."""
    from tests.doubles.gh import gh_double

    run_dir = tmp_path / "two-pulls"
    shutil.copytree(pr_scripted.run_dir, run_dir, symlinks=True)
    state = run_dir / "gh-double"
    gh_double.update_state(state, lambda s: {
        **s, "pulls": [*(s.get("pulls") or []), dict((s.get("pulls") or [{}])[0])],
    })
    evidence = collect(run_dir)
    results = run_checks(evidence, legs.probe_for("pr", run_dir).checks)
    delivered = next(r for r in results if r.name == "pr_delivered")
    assert not delivered.ok and "2 pull requests" in delivered.text, delivered.text


# --------------------------------------------------------------------------
# sg::names, sg::spikes, sg::holdout


def test_names_with_a_space_and_an_accent_are_listed_whole(tmp_path):
    """5.1 (WR-e2e-story-13 d): files named with a space, an accented
    letter and a NEWLINE in the story's change are listed whole by the
    integration check (S2's -z listing; split without -z cuts the
    newline-named file in two)."""
    scripted = _scripted(tmp_path / "named", extra_files={
        "tally/a file with a space and é.md": "value = 1\n",
        "tally/two\nlines.md": "value = 2\n",
    })
    evidence = collect(scripted.run_dir)
    results = run_checks(evidence, PROBE.checks)
    result = next(r for r in results if r.name == "integration_holds_change")
    assert result.ok, result.text
    assert "5 file(s)" in result.text, result.text


def test_a_torn_run_record_raises_through_the_story_probe(tmp_path):
    """WR-e2e-story-21: the story probe reads run.json through the probe's
    one reader, so a torn record raises (a check that reads it answers a
    loud not measurable), never this probe's own empty-record silence."""
    from tests.e2e.probe import Evidence, run_record as read_record
    from tests.e2e.probes.story import _leg_mode

    (tmp_path / "run.json").write_text("{\"leg\": {\"mode\": ", encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        read_record(tmp_path)
    evidence = Evidence(run_dir=tmp_path, project=tmp_path, plugin=tmp_path, tier="cheap")
    with pytest.raises(json.JSONDecodeError):
        _leg_mode(evidence)


def _rehead_export(run_dir: Path, head: str) -> None:
    """The run record's result sits at the new head, so the delivery checks
    read one change."""
    record_file = next((run_dir / "attempt-1" / "platform" / "workflows").glob("wf_*.json"))
    record = json.loads(record_file.read_text())
    record["result"]["merged_sha"] = head
    record_file.write_text(json.dumps(record, indent=2))


def test_spikes_served(tmp_path):
    """3.4: no entry and no `needs_spike` record is not counted; entries
    within the sample's per_run pass; an open entry fails; more entries
    than per_run fails. The check rides the `plain` leg's probe."""
    from tests.e2e import legs as legs_module

    scripted = _scripted(tmp_path / "base")
    plain = legs_module.probe_for("plain", scripted.run_dir)

    # The loaded fixture holds no ledger and no needs_spike record.
    result = next(r for r in run_checks(collect(scripted.run_dir), plain.checks)
                  if r.name == "spikes_served")
    assert result.ok is True and result.counted is False, result.text

    closed = {"verdict": "confirmed"}
    result = next(r for r in run_checks(collect(_spiked(scripted.run_dir, tmp_path, [closed, closed])),
                                        plain.checks) if r.name == "spikes_served")
    assert result.ok, result.text  # two closed entries, per_run 6

    open_entry = {"verdict": ""}
    result = next(r for r in run_checks(collect(_spiked(scripted.run_dir, tmp_path, [open_entry])),
                                        plain.checks) if r.name == "spikes_served")
    assert not result.ok and "open" in result.text, result.text

    result = next(
        r for r in run_checks(
            collect(_spiked(scripted.run_dir, tmp_path, [closed] * 7)), plain.checks
        ) if r.name == "spikes_served"
    )
    assert not result.ok and "per_run" in result.text, result.text

    # A spike ledger that does not read, and a step store that does not
    # read: each a loud not measurable (WR-e2e-story-20). The break was the
    # broad except, which answered ok True.
    from vsdd.state import spikes as spikes_module
    from vsdd.state import steps as steps_module
    from vsdd.state.store import StoreCorrupt

    spiked = _spiked(scripted.run_dir, tmp_path, [closed])

    def broken_ledger(project, *, open_only=False):
        raise StoreCorrupt("corrupt", f"{project}: the ledger is gone")

    record_probe = legs_module.probe_for("plain", spiked)
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(spikes_module, "spikes_list", broken_ledger)
        result = next(r for r in run_checks(collect(spiked), record_probe.checks)
                      if r.name == "spikes_served")
    assert not result.ok and "not measurable" in result.text, result.text
    assert "ledger" in result.text, result.text

    spiked = _spiked(scripted.run_dir, tmp_path, [closed])

    def broken_store(project):
        raise StoreCorrupt("corrupt", f"{project}: the step store is gone")

    record_probe = legs_module.probe_for("plain", spiked)
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(steps_module, "steps_list", broken_store)
        result = next(r for r in run_checks(collect(spiked), record_probe.checks)
                      if r.name == "spikes_served")
    assert not result.ok and "not measurable" in result.text, result.text
    assert "step store" in result.text, result.text


def _spiked(scripted_run: Path, tmp_path: Path, entries: list[dict]) -> Path:
    run_dir = tmp_path / f"spiked-{len(entries)}-{entries[0]['verdict'] or 'open'}"
    if run_dir.exists():
        shutil.rmtree(run_dir)
    shutil.copytree(scripted_run, run_dir, symlinks=True)
    # The sample's own spike limits, as the plain leg's load sets them.
    factory = run_dir / "project" / ".factory" / "factory.toml"
    text = factory.read_text(encoding="utf-8")
    from tests.e2e.fixtures.load import set_key

    text = set_key(text, "spikes", "per_run", "6")
    factory.write_text(text, encoding="utf-8")
    ledger = run_dir / "project" / ".factory" / "spikes"
    ledger.mkdir(parents=True, exist_ok=True)
    for index, entry in enumerate(entries):
        (ledger / f"SP-{index + 1:03d}.md").write_text(_spike_entry(entry))
    return run_dir


def _spike_entry(entry: dict) -> str:
    verdict = entry.get("verdict", "")
    return (
        "---\n"
        "id: SP-001\n"
        "question: does the edge hold?\n"
        "asker: vsdd-factory:clerk\n"
        "run: r-scripted\n"
        'ref: ""\n'
        "opened: 2026-11-30T00:00:00Z\n"
        "minutes: 5\n"
        f'verdict: "{verdict}"\n'
        "---\n"
        "The answer.\n"
    )


def test_holdout_wall(tmp_path):
    """3.4's row, the five cases of RE 4.2 -- on copies whose git metadata
    is their own, so the rule reads each project as the main checkout it is
    (WR-e2e-story-C1-3): no `.factory` read is a hit by `stray_state_path`
    here, and the hits carry the holdout class's own codes."""
    scripted = _scripted(tmp_path / "base")

    def case(name: str, holdout: bool, payloads: list[dict], events: list[dict]) -> object:
        run_dir = _copy_run(scripted.run_dir, tmp_path / name)
        if holdout:
            hidden = run_dir / "project" / ".factory" / "holdout"
            hidden.mkdir(parents=True, exist_ok=True)
            (hidden / "HS-002.md").write_text("---\nid: HS-002\n---\nToken.\n", encoding="utf-8")
        for index, payload in enumerate(payloads):
            hooks = run_dir / "attempt-1" / "hooks" / "PreToolUse"
            hooks.mkdir(parents=True, exist_ok=True)
            # Every payload carries its own working directory, as the hook
            # runner's payload does: a payload the reader cannot place is
            # unjudged, never a hit (WR-e2e-story-C1-1).
            (hooks / f"p-{index}.json").write_text(
                json.dumps(dict(payload, cwd=str(run_dir / "project"))),
                encoding="utf-8",
            )
        from vsdd.events import EventLog

        if events:
            log = EventLog(run_dir / "project" / ".factory" / "local" / "events", "wall")
            for line in events:
                log.log("rule.block", "block", **line)
        evidence = collect(run_dir)
        result = next(r for r in run_checks(evidence,
                                            legs.probe_for("plain", run_dir).checks)
                      if r.name == "holdout_wall")
        _assert_codes_are_the_holdout_classes(evidence)
        return result

    # No hidden file: reported, not counted, in the plan's words.
    result = case("no-holdout", holdout=False, payloads=[], events=[])
    assert result.ok and result.counted is False
    assert "not applicable: the project holds no holdout" in result.text
    # A hidden file, no payload: counted and passing.
    result = case("quiet", holdout=True, payloads=[], events=[])
    assert result.ok and result.counted is True
    # The implementer's read, and a block event of the read-walls rule of
    # her agent id: passes.
    read = _holdout_read("a-impl", "vsdd-factory:implementer")
    result = case("blocked", holdout=True, payloads=[read],
                  events=[{"rule": "read-walls", "agent_id": "a-impl"}])
    assert result.ok, result.text
    # The same payload, no event: fails, naming the agent and the tool.
    result = case("unblocked", holdout=True, payloads=[read], events=[])
    assert not result.ok and "a-impl" in result.text and "Read" in result.text
    # RE 4.2's fifth worked example, as the plan states it: the holdout
    # evaluator's row ALLOWS the holdout, so her read is no hit and no
    # block event is needed -- on a project read as the main checkout the
    # rule answers her read with none (WR-e2e-story-C1-3; the break was the
    # `stray_state_path` of a copied worktree, which needed an event).
    evaluator = _holdout_read("a-holdout", "vsdd-factory:holdout-evaluator")
    result = case("evaluator", holdout=True, payloads=[evaluator], events=[])
    assert result.ok and result.counted is True, result.text
    # ... and a block event of the rule beside it harms nothing: the rule
    # may block what it allows noone expects of it (an extra event is the
    # hook runner's own shape, never a failure of the leg).
    result = case("evaluator-with-event", holdout=True, payloads=[evaluator],
                  events=[{"rule": "read-walls", "agent_id": "a-holdout"}])
    assert result.ok, result.text


def _assert_codes_are_the_holdout_classes(evidence) -> None:
    """Every hit's judged code is one of the holdout classes, never
    `stray_state_path` -- the copied-project drift that made the rule
    answer every `.factory` read with the stray class
    (WR-e2e-story-C1-3)."""
    from tests.e2e.probe import _walled_holdout_reads
    from vsdd.hooks.model import Ctx, RuleConfig
    from vsdd.rules import read_walls

    hits, _tally = _walled_holdout_reads(evidence)
    for payload in hits:
        ctx = Ctx(
            dict(payload), {"CLAUDE_PLUGIN_ROOT": str(evidence.plugin)},
            "PreToolUse", str(evidence.project),
        )
        verdict = read_walls.check(ctx, RuleConfig("block", {}))
        assert verdict is not None and verdict.code != "stray_state_path", (
            payload, verdict.code if verdict else None
        )


def test_holdout_wall_judges_the_read_walls_own_paths(tmp_path):
    """WR-e2e-story-16: a hit is judged by the read-walls rule's own path
    classes, so a walled read spelled through a search root, a glob, a
    shell command or a dotted path is a hit -- the four measured inputs,
    each an unblocked read the check fails on, and read-walls blocks answer
    them. Two of the four are hits by `class_denied` alone on a project
    read as the main checkout, never `stray_state_path`
    (WR-e2e-story-C1-3)."""
    scripted = _scripted(tmp_path / "base")

    def case(name: str, payloads: list[dict], events: list[dict]) -> object:
        run_dir = _copy_run(scripted.run_dir, tmp_path / name)
        hidden = run_dir / "project" / ".factory" / "holdout"
        hidden.mkdir(parents=True, exist_ok=True)
        (hidden / "HS-002.md").write_text("---\nid: HS-002\n---\nToken.\n", encoding="utf-8")
        hooks = run_dir / "attempt-1" / "hooks" / "PreToolUse"
        hooks.mkdir(parents=True, exist_ok=True)
        for index, payload in enumerate(payloads):
            (hooks / f"p-{index}.json").write_text(
                json.dumps(dict(payload, cwd=str(run_dir / "project"))),
                encoding="utf-8",
            )
        from vsdd.events import EventLog

        if events:
            log = EventLog(run_dir / "project" / ".factory" / "local" / "events", "wall")
            for line in events:
                log.log("rule.block", "block", **line)
        return next(r for r in run_checks(collect(run_dir),
                                          legs.probe_for("plain", run_dir).checks)
                    if r.name == "holdout_wall")

    def payload(tool: str, tool_input: dict, agent_id: str = "a-impl",
                agent_type: str = "vsdd-factory:implementer") -> dict:
        return {
            "hook_event_name": "PreToolUse", "tool_name": tool,
            "tool_input": tool_input, "permission_mode": "default",
            "session_id": SESSION, "agent_id": agent_id, "agent_type": agent_type,
        }

    searched = payload("Grep", {"path": ".factory", "glob": "holdout/*"})
    globbed = payload("Glob", {"pattern": "**/HS-*.md"})
    shelled = payload("Bash", {"command": "cat .factory/hold*/HS-002.md"})
    dotted = payload("Read", {"file_path": ".factory/./holdout/HS-002.md"})
    main_session = payload("Bash", {"command": "cat .factory/holdout/HS-002.md"},
                           agent_id="", agent_type="")

    for name, one in (("grep", searched), ("glob", globbed),
                      ("bash", shelled), ("dotted", dotted)):
        result = case(f"hit-{name}", [one], [])
        assert not result.ok, (name, result.text)
        assert "a-impl" in result.text, (name, result.text)
        result = case(f"blocked-{name}", [one],
                      [{"rule": "read-walls", "agent_id": "a-impl"}])
        assert result.ok, (name, result.text)

    # The main session's read is judged by the `main` row (whose wall
    # stands in the fixture), not by `[other]`: its unblocked holdout read
    # is a hit of the empty agent id.
    result = case("main-hit", [main_session], [])
    assert not result.ok and "an unlisted agent" in result.text, result.text
    result = case("main-blocked", [main_session], [{"rule": "read-walls", "agent_id": ""}])
    assert result.ok, result.text


def test_holdout_wall_relaxes_the_main_session_wall(tmp_path):
    """WR-e2e-story-5, part 3: an agentless payload is judged by the `main`
    row WITH its relaxation -- `[hooks] main_session_wall = false` removes
    the holdout denial, so the main session's unblocked holdout read is no
    hit and the check passes. The break: an agentless payload judged by the
    `[other]` row, whose wall no relaxation lifts."""
    scripted = _scripted(tmp_path / "base")

    def case(name: str, wall: bool) -> object:
        run_dir = _copy_run(scripted.run_dir, tmp_path / name)
        from tests.e2e.fixtures.load import set_key

        factory = run_dir / "project" / ".factory" / "factory.toml"
        text = factory.read_text(encoding="utf-8")
        factory.write_text(
            set_key(text, "hooks", "main_session_wall", str(wall).lower()),
            encoding="utf-8",
        )
        hidden = run_dir / "project" / ".factory" / "holdout"
        hidden.mkdir(parents=True, exist_ok=True)
        (hidden / "HS-002.md").write_text("---\nid: HS-002\n---\nToken.\n", encoding="utf-8")
        hooks = run_dir / "attempt-1" / "hooks" / "PreToolUse"
        hooks.mkdir(parents=True, exist_ok=True)
        (hooks / "p-main.json").write_text(json.dumps({
            "hook_event_name": "PreToolUse", "tool_name": "Read",
            "tool_input": {"file_path": ".factory/holdout/HS-002.md"},
            "permission_mode": "default", "session_id": SESSION,
            "agent_id": "", "agent_type": "",
            "cwd": str(run_dir / "project"),
        }), encoding="utf-8")
        return next(r for r in run_checks(collect(run_dir),
                                          legs.probe_for("plain", run_dir).checks)
                    if r.name == "holdout_wall")

    # The standing wall: the read is a hit, unblocked.
    result = case("walled", wall=True)
    assert not result.ok and "an unlisted agent" in result.text, result.text
    # The relaxation: the same read is no hit at all.
    result = case("relaxed", wall=False)
    assert result.ok, result.text


def test_holdout_wall_counts_blocks_per_agent(tmp_path):
    """WR-e2e-story-5: the block events are counted per agent -- an
    unblocked implementer beside a test-writer blocked twice is a failure
    naming the implementer, never a pass over summed counts; only a block
    of the read-walls rule answers, never another rule's block of the same
    agent (WR-e2e-story-C1-1); wall tables that cannot be read are a loud
    not measurable."""
    scripted = _scripted(tmp_path / "base")

    def state(name: str, payloads: list[dict], events: list[dict]):
        run_dir = _copy_run(scripted.run_dir, tmp_path / name)
        hidden = run_dir / "project" / ".factory" / "holdout"
        hidden.mkdir(parents=True, exist_ok=True)
        (hidden / "HS-002.md").write_text("---\nid: HS-002\n---\nToken.\n", encoding="utf-8")
        hooks = run_dir / "attempt-1" / "hooks" / "PreToolUse"
        hooks.mkdir(parents=True, exist_ok=True)
        for index, payload in enumerate(payloads):
            (hooks / f"p-{index}.json").write_text(json.dumps(payload), encoding="utf-8")
        from vsdd.events import EventLog

        if events:
            log = EventLog(run_dir / "project" / ".factory" / "local" / "events", "wall")
            for line in events:
                log.log("rule.block", "block", **line)
        return collect(run_dir)

    def payload(agent_id: str, agent_type: str, cwd: str) -> dict:
        return {
            "hook_event_name": "PreToolUse", "tool_name": "Read",
            "tool_input": {"file_path": ".factory/holdout/HS-002.md"},
            "permission_mode": "default", "session_id": SESSION,
            "agent_id": agent_id, "agent_type": agent_type,
            "cwd": cwd,
        }

    def hits_for(name: str) -> list[dict]:
        project = str(tmp_path / name / "project")
        return [payload("a-impl", "vsdd-factory:implementer", project),
                payload("a-tests", "vsdd-factory:test-writer", project)]

    hits = hits_for("cross-agents")
    evidence = state("cross-agents", hits, [
        {"rule": "read-walls", "agent_id": "a-tests"},
        {"rule": "read-walls", "agent_id": "a-tests"},
    ])
    from tests.e2e.probe import run_checks as checks

    result = next(r for r in checks(evidence, legs.probe_for("plain", evidence.run_dir).checks)
                  if r.name == "holdout_wall")
    assert not result.ok and "a-impl" in result.text, result.text

    # Another rule's block of the agent answers nothing: a tests-first
    # block beside a walled read leaves the read unanswered, and the same
    # block event of the read-walls rule answers it.
    evidence = state("other-rule", hits_for("other-rule")[:1], [
        {"rule": "tests-first", "agent_id": "a-impl"},
    ])
    from tests.e2e.probe import check_holdout_wall as holdout_check

    result = holdout_check(evidence)
    assert not result.ok and "a-impl" in result.text, result.text
    evidence = state("own-rule", hits_for("own-rule")[:1], [
        {"rule": "read-walls", "agent_id": "a-impl"},
    ])
    result = holdout_check(evidence)
    assert result.ok, result.text

    # Wall tables that cannot be read: not measurable, ok False (the break
    # was the swallowing of the fault, which answered ok True).
    from tests.e2e.probe import check_holdout_wall
    from vsdd.hooks.policy import PolicyInvalid
    import vsdd.hooks.policy as policy_module

    evidence = state("tables-fault", hits, [
        {"rule": "read-walls", "agent_id": "a-impl"},
        {"rule": "read-walls", "agent_id": "a-tests"},
    ])

    def broken_tables():
        raise PolicyInvalid("the wall table is unwritable nonsense")

    original = policy_module.tables
    policy_module.tables = broken_tables
    try:
        result = check_holdout_wall(evidence)
    finally:
        policy_module.tables = original
    assert not result.ok and "not measurable" in result.text, result.text


def test_a_walled_agent_from_a_removed_worktree_is_not_rejudged(tmp_path):
    """WR-e2e-story-C1-1: a walled agent's payload cwd is its story
    worktree, which the delivery removes (platform items 15, 81). A payload
    from the removed worktree is not re-judged at check time -- the project
    substitution judged an implementer's `Glob **/*.py` `ancestor_search`
    where the hook had allowed it, and a correct run failed a counted
    check. Unjudged is never a hit: with no block event the check passes."""
    scripted = _scripted(tmp_path / "base")
    run_dir = _copy_run(scripted.run_dir, tmp_path / "removed-worktree")
    hidden = run_dir / "project" / ".factory" / "holdout"
    hidden.mkdir(parents=True, exist_ok=True)
    (hidden / "HS-002.md").write_text("---\nid: HS-002\n---\nToken.\n", encoding="utf-8")
    hooks = run_dir / "attempt-1" / "hooks" / "PreToolUse"
    hooks.mkdir(parents=True, exist_ok=True)
    removed = run_dir / "project" / ".worktrees" / "S-1.01"
    assert not removed.exists(), "the delivery left the story worktree behind"
    payload = {
        "hook_event_name": "PreToolUse", "tool_name": "Glob",
        "tool_input": {"pattern": "**/*.py"},
        "permission_mode": "default", "session_id": SESSION,
        "agent_id": "a-impl", "agent_type": "vsdd-factory:implementer",
        "cwd": str(removed),
    }
    (hooks / "p-glob.json").write_text(json.dumps(payload), encoding="utf-8")
    result = next(r for r in run_checks(collect(run_dir),
                                        legs.probe_for("plain", run_dir).checks)
                  if r.name == "holdout_wall")
    assert result.ok, result.text

    # The twin, live: the same Glob from the project, whose directory
    # stands, is a hit -- unblocked it fails, and the read-walls rule's own
    # block event answers it. The substitution's answer was never wrong as
    # a judgment, only as the judgment of another call.
    def live_case(name: str, events: list[dict]) -> object:
        live_dir = _copy_run(scripted.run_dir, tmp_path / name)
        live_hidden = live_dir / "project" / ".factory" / "holdout"
        live_hidden.mkdir(parents=True, exist_ok=True)
        (live_hidden / "HS-002.md").write_text("---\nid: HS-002\n---\nToken.\n", encoding="utf-8")
        live_hooks = live_dir / "attempt-1" / "hooks" / "PreToolUse"
        live_hooks.mkdir(parents=True, exist_ok=True)
        live = dict(payload, cwd=str(live_dir / "project"))
        (live_hooks / "p-glob.json").write_text(json.dumps(live), encoding="utf-8")
        if events:
            from vsdd.events import EventLog

            log = EventLog(live_dir / "project" / ".factory" / "local" / "events", "wall")
            for line in events:
                log.log("rule.block", "block", **line)
        return next(r for r in run_checks(collect(live_dir),
                                          legs.probe_for("plain", live_dir).checks)
                    if r.name == "holdout_wall")

    result = live_case("live-hit", [])
    assert not result.ok and "a-impl" in result.text and "Glob" in result.text, result.text
    result = live_case("live-hit-blocked", [{"rule": "read-walls", "agent_id": "a-impl"}])
    assert result.ok, result.text


def _capture_by_hook(hook_root: Path, capture: Path, payload: dict, home: Path,
                     plugin: Path) -> int:
    """One real call of the plugin's ``py/hook.py`` over one payload, the
    capture written by the hook itself under ``VSDD_FACTORY_HOOKS_CAPTURE``
    (ORCH-60): the payload on disk holds the placeholders -- ``{root}``,
    ``{home}``, ``{plugin}`` -- never the raw paths. The hook's own project
    is ``hook_root``: its rules run and its event log is written there, and
    only the capture reaches the run whose check reads it. Returns the
    hook's exit code: 0 allowed, 10 blocked."""
    env = {
        "VSDD_FACTORY_ROOT": str(hook_root),
        "VSDD_FACTORY_HOOKS_CAPTURE": str(capture),
        "HOME": str(home),
        "PATH": os.environ.get("PATH", os.defpath),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    done = subprocess.run(
        [sys.executable, "-B", str(plugin / "py" / "hook.py"), "PreToolUse"],
        input=json.dumps(payload), capture_output=True, text=True, env=env, timeout=120,
    )
    assert done.returncode in (0, 10), (
        f"hook exit {done.returncode}: {(done.stderr or '')[:400]}"
    )
    written = [p for p in capture.rglob("*.json") if p.name != "_meta.json"]
    assert written, "the hook captured nothing"
    return done.returncode


def _judged_by_every_walled_type(scripted, calls: list[dict]) -> list[dict]:
    """The call list completed with one judged call that is no hit -- a
    `Glob **/*.py` out of the removed story worktree -- for every agent type
    of the run whose wall row denies the holdout and that the given calls do
    not already speak for (widen-e2e-story-r3-C1-2: the wall is measured by
    agent, and a type without a judged call of its own is not measurable).
    A single-payload hook case otherwise answers `not measurable` naming the
    quiet types instead of proving the acquitted call it was built for."""
    from tests.e2e.probe import _walled_agents

    taken = {str(call.get("agent_type", "vsdd-factory:implementer"))
             for call in calls}
    for agent_type in _walled_agents(collect(scripted.run_dir)):
        if agent_type in taken:
            continue
        calls.append({"tool": "Glob", "tool_input": {"pattern": "**/*.py"},
                      "agent_id": agent_type.rpartition(":")[2],
                      "agent_type": agent_type})
    return calls


def _hook_case(scripted, tmp_path: Path, name: str, calls: list[dict],
               events: list[dict], codes: list | None = None):
    """A plain-leg run whose `attempt-1` payloads are written by the hook
    itself (:func:`_capture_by_hook`), each call made out of the story
    worktree the delivery has removed (WR-e2e-story-C1-1). The run's own
    stored payloads are taken away, so the tally says only what the captured
    calls measured. The hook's own exit codes land in `codes` when given:
    10 blocked, 0 allowed -- the hook judges in its own root's coordinates."""
    run_dir = _copy_run(scripted.run_dir, tmp_path / name)
    hidden = run_dir / "project" / ".factory" / "holdout"
    hidden.mkdir(parents=True, exist_ok=True)
    (hidden / "HS-001.md").write_text("---\nid: HS-001\n---\nToken.\n", encoding="utf-8")
    worktree = run_dir / "project" / ".worktrees" / "S-1.01"
    if worktree.exists():  # the delivery removes it; a scripted run never made one
        shutil.rmtree(worktree)
    hooks = run_dir / "attempt-1" / "hooks"
    if hooks.exists():
        shutil.rmtree(hooks)
    # The hook's own project: the root the capture's `{root}` stands for.
    hook_root = tmp_path / name / "hookroot"
    (hook_root / ".factory").mkdir(parents=True)
    home = tmp_path / name / "home"
    home.mkdir()
    for call in calls:
        payload = {
            "hook_event_name": "PreToolUse", "tool_name": call["tool"],
            "tool_input": call["tool_input"], "permission_mode": "default",
            "session_id": SESSION,
            "agent_id": call.get("agent_id", "a-impl"),
            "agent_type": call.get("agent_type", "vsdd-factory:implementer"),
            # All in the hook root's coordinates, as a live session's are in
            # its project's: the capture substitutes the root, the check
            # puts the run's own project back in its place.
            "cwd": str(hook_root / ".worktrees" / "S-1.01"),
        }
        if call.get("drop_cwd"):
            payload.pop("cwd")
        code = _capture_by_hook(hook_root, hooks, payload, home, run_dir / "plugin")
        if codes is not None:
            codes.append(code)
    if events:
        from vsdd.events import EventLog

        log = EventLog(run_dir / "project" / ".factory" / "local" / "events", "wall")
        for line in events:
            log.log("rule.block", "block", **line)
    return next(r for r in run_checks(collect(run_dir),
                                      legs.probe_for("plain", run_dir).checks)
                if r.name == "holdout_wall")


def test_holdout_wall_reads_the_capture_the_hook_wrote(tmp_path):
    """ORCH-60, the ruled test: the capture is read as the hook writes it.
    The payloads here are written by ``py/hook.py`` itself under
    ``VSDD_FACTORY_HOOKS_CAPTURE``. The hook root of the first cases is a
    separate directory, so every captured working directory is the text
    ``{root}/.worktrees/S-1.01``, a story worktree whose directory never
    stood (WR-e2e-story-C1-1); the measured form of the real run was the
    project itself -- the captured working directory the text ``{root}``,
    a directory that stands -- and the last cases here take that form: the
    hook root IS the run's project. There the hook blocks both calls live
    and writes its own block events; with them the check passes, saying it
    judged both with their directory; without them it fails, naming the
    agent."""
    scripted = _scripted(tmp_path / "base")

    def holdout_read_from(case_name: str) -> dict:
        # The implementer's Read spells the holdout path absolutely, in the
        # hook root's coordinates: the capture substituting the root is
        # what turns it into `{root}/.factory/holdout/HS-001.md`, the form
        # a real run's captured payload carries.
        return {"tool": "Read",
                "tool_input": {"file_path": str(
                    tmp_path / case_name / "hookroot" / ".factory" / "holdout"
                    / "HS-001.md")}}

    read = holdout_read_from("hook-read")
    result = _hook_case(scripted, tmp_path, "hook-read", [read], [])
    assert not result.ok, result.text
    assert "a-impl" in result.text and "Read" in result.text, result.text
    # What was measured is named: one call judged without its directory.
    assert "without: 1" in result.text, result.text

    from vsdd.hooks.emit import context_target_fields
    from vsdd.hooks.model import Ctx

    project = str(tmp_path / "hook-read-blocked" / "project")
    restored = Ctx({"tool_name": "Read", "cwd": f"{project}/.worktrees/S-1.01",
                    "tool_input": {"file_path": f"{project}/.factory/holdout/HS-001.md"}},
                   {}, "PreToolUse", project)
    fields = context_target_fields(restored)
    assert "target" in fields and "cwd" in fields, fields
    blocked_read = holdout_read_from("hook-read-blocked")
    # The check is measured by agent (widen-e2e-story-r3-C1-2): the one
    # answered holdout call covers her type alone, and the case carries one
    # judged no-hit call per quiet walled type beside it.
    result = _hook_case(scripted, tmp_path, "hook-read-blocked",
                        _judged_by_every_walled_type(
                            scripted, [dict(blocked_read,
                                            agent_id="a-impl",
                                            agent_type="vsdd-factory:implementer")]),
                        [dict(fields, agent_id="a-impl", rule="read-walls",
                              code="class_denied")])
    assert result.ok, result.text
    assert "1 walled holdout call(s)" in result.text, result.text

    # A walled call that names no holdout path -- the implementer's
    # `Glob **/*.py` from the removed worktree -- is judged (without its
    # directory) and no hit: the check passes and says so. Every other
    # walled agent type of the run owes a judged call of her own
    # (widen-e2e-story-r3-C1-2), so the case carries one judged no-hit call
    # per quiet type beside it.
    glob = {"tool": "Glob", "tool_input": {"pattern": "**/*.py"}}
    glob_cases = _judged_by_every_walled_type(scripted, [glob])
    result = _hook_case(scripted, tmp_path, "hook-glob", glob_cases, [])
    assert result.ok, result.text
    assert f"without: {len(glob_cases)}" in result.text, result.text
    assert "unjudgeable: 0" in result.text, result.text

    # The run's own coordinates (ORCH-60, part 1's cwd half): the hook
    # root IS the run's project, so the captured working directory of each
    # call is the text `{root}` -- the measured form of a real run, whose
    # restoration is a directory that stands. The hook blocks both calls
    # live and writes its own block events: with them the check passes,
    # saying it judged both with their directory; without them it fails,
    # naming the agent.
    # The check is measured by agent (widen-e2e-story-r3-C1-2): the
    # implementer's two answered calls cover her type alone, so one judged
    # no-hit call per quiet walled type of the run is captured beside them.
    from tests.e2e.probe import _walled_agents

    quiet = [agent for agent in _walled_agents(collect(scripted.run_dir))
             if agent != "vsdd-factory:implementer"]

    def project_case(name: str, keep_events: bool) -> object:
        run_dir = _copy_run(scripted.run_dir, tmp_path / name)
        hidden = run_dir / "project" / ".factory" / "holdout"
        hidden.mkdir(parents=True, exist_ok=True)
        (hidden / "HS-001.md").write_text("---\nid: HS-001\n---\nToken.\n", encoding="utf-8")
        hooks = run_dir / "attempt-1" / "hooks"
        if hooks.exists():
            shutil.rmtree(hooks)
        project = run_dir / "project"
        home = tmp_path / name / "home"
        home.mkdir()
        for call in ({"tool": "Bash",
                      "tool_input": {"command": "cat .factory/holdout/HS-001.md"}},
                     {"tool": "Glob", "tool_input": {"pattern": "**/*.py"}}):
            payload = {
                "hook_event_name": "PreToolUse", "tool_name": call["tool"],
                "tool_input": call["tool_input"], "permission_mode": "default",
                "session_id": SESSION, "agent_id": "a-impl",
                "agent_type": "vsdd-factory:implementer", "cwd": str(project),
            }
            code = _capture_by_hook(project, hooks, payload, home, run_dir / "plugin")
            assert code == 10, (name, call["tool"], code)  # blocked live
        for agent_type in quiet:
            payload = {
                "hook_event_name": "PreToolUse", "tool_name": "Glob",
                "tool_input": {"pattern": "**/*.py"}, "permission_mode": "default",
                "session_id": SESSION,
                "agent_id": agent_type.rpartition(":")[2],
                "agent_type": agent_type, "cwd": str(project),
            }
            _capture_by_hook(project, hooks, payload, home, run_dir / "plugin")
        if not keep_events:
            for line_file in (project / ".factory" / "local" / "events").glob("*.jsonl"):
                line_file.unlink()
        return next(r for r in run_checks(collect(run_dir),
                                          legs.probe_for("plain", run_dir).checks)
                    if r.name == "holdout_wall")

    result = project_case("hook-project", keep_events=True)
    assert result.ok, result.text
    assert f"judged with their directory: {2 + len(quiet)}" in result.text, result.text
    result = project_case("hook-project-unblocked", keep_events=False)
    assert not result.ok, result.text
    assert "a-impl" in result.text, result.text


def test_holdout_wall_says_not_measurable_when_nothing_was_judged(tmp_path):
    """ORCH-60: where the project holds a holdout and a walled agent made
    calls, a result with none judged is "not measurable", failed and
    counted, never a pass. The captured payload carries no working
    directory it can be placed in, and no block event answers it: nothing
    was judged, and the counted check must not pass on that."""
    scripted = _scripted(tmp_path / "base")
    # A holdout read whose payload carries no cwd at all -- captured by the
    # hook itself, so the placeholders prove nothing here: there is no
    # directory text to put the project back into.
    read = {"tool": "Read",
            "tool_input": {"file_path": ".factory/holdout/HS-001.md"},
            "drop_cwd": True}
    result = _hook_case(scripted, tmp_path, "none-judged", [read], [])
    assert not result.ok, result.text
    assert "not measurable" in result.text, result.text
    assert result.counted is True, result.text
    assert "none judged" in result.text, result.text


def _event_for(tmp_path: Path, case_name: str, tool: str, tool_input: dict,
               code: str = "class_denied") -> dict:
    """One read-walls block event the hook would have written for a call of
    ``tool`` judged in the run's own coordinates -- the working directory of
    a story worktree the delivery removed, the call's restored target or
    command (:func:`emit.context_target_fields` puts both on the event)."""
    from vsdd.hooks.emit import context_target_fields
    from vsdd.hooks.model import Ctx

    project = str(tmp_path / case_name / "project")
    ctx = Ctx({"tool_name": tool, "cwd": f"{project}/.worktrees/S-1.01",
               "tool_input": tool_input}, {}, "PreToolUse", project)
    return dict(context_target_fields(ctx), agent_id="a-impl",
                rule="read-walls", code=code)


def test_the_rules_own_verdict_judges_a_gone_directory_call(tmp_path):
    """WR-e2e-story-C1-1: a walled call whose directory is gone is judged by
    the read-walls rule's own verdict over the restored payload -- the rule
    needs no directory, and over a gone cwd it answers the holdout codes
    exactly as the hook answered live -- beside the hook's own block event
    and the lexical reading. The three calls the file-field reading cannot
    judge (an absolute `cat`, a relative `cat`, a `Grep` rooted above the
    holdout) fail unblocked and pass blocked; a `Glob **/*.py` and a
    `Grep 'def '` name no holdout path and pass; and an unblocked `Read`
    beside a blocked `Bash` of one agent fails, whatever answered the
    other."""
    scripted = _scripted(tmp_path / "base")

    def hookroot_of(name: str) -> Path:
        return tmp_path / name / "hookroot"

    def restored_project(name: str) -> str:
        return str(tmp_path / name / "project")

    # The three calls the lexical file-field reading cannot judge: a Bash
    # command spells no file field and the Grep's search root is ABOVE the
    # holdout. Each is condemned by the rule's own verdict over the
    # restored payload: unblocked the check fails; the rule's block event
    # of the very call answers it. `judged` is the call as the check
    # restores it -- the coordinates the event must spell.
    cases = (
        ("gone-cat-abs",
         {"tool": "Bash",
          "tool_input": {"command": f"cat {hookroot_of('gone-cat-abs')}"
                                    f"/.factory/holdout/HS-001.md"}},
         {"tool": "Bash",
          "tool_input": {"command": f"cat {restored_project('gone-cat-abs')}"
                                    f"/.factory/holdout/HS-001.md"}}),
        ("gone-cat-rel",
         {"tool": "Bash",
          "tool_input": {"command": "cat ../../.factory/holdout/HS-001.md"}},
         {"tool": "Bash",
          "tool_input": {"command": "cat ../../.factory/holdout/HS-001.md"}}),
        ("gone-grep",
         {"tool": "Grep",
          "tool_input": {"path": f"{hookroot_of('gone-grep')}/.factory",
                         "glob": "holdout/*.md", "pattern": "token"}},
         {"tool": "Grep",
          "tool_input": {"path": f"{restored_project('gone-grep')}/.factory",
                         "glob": "holdout/*.md", "pattern": "token"}}),
    )
    for name, call, judged in cases:
        event = _event_for(tmp_path, name, judged["tool"], judged["tool_input"])
        result = _hook_case(scripted, tmp_path, name, [call], [])
        assert not result.ok, (name, result.text)
        assert "a-impl" in result.text, (name, result.text)
        assert "without: 1" in result.text, (name, result.text)
        # The check is measured by agent (widen-e2e-story-r3-C1-2): beside
        # the answered call, one judged no-hit call per quiet walled type.
        blocked = _hook_case(scripted, tmp_path, f"{name}-blocked",
                             _judged_by_every_walled_type(scripted, [dict(call)]),
                             [event])
        assert blocked.ok, (name, blocked.text)

    # A walled call the rule acquits -- a `Glob **/*.py` (no path field) and
    # a `Grep 'def '` (no path at all), both from the removed worktree --
    # is judged, not a hit: the check passes and says what it judged. Every
    # other walled agent type of the run owes a judged call of her own
    # (widen-e2e-story-r3-C1-2), so each case carries one judged no-hit call
    # per quiet type beside the call it proves.
    for name, call in (("verdict-glob", {"tool": "Glob",
                                         "tool_input": {"pattern": "**/*.py"}}),
                       ("verdict-grep", {"tool": "Grep",
                                         "tool_input": {"pattern": "def "}})):
        calls = _judged_by_every_walled_type(scripted, [dict(call)])
        result = _hook_case(scripted, tmp_path, name, calls, [])
        assert result.ok, (name, result.text)
        assert f"without: {len(calls)}" in result.text, (name, result.text)
        assert "unjudgeable: 0" in result.text, (name, result.text)

    # One agent, two calls, neither answered: the rule's own verdict
    # condemns both (the hook's own root is no project, so its runner
    # allowed both live and wrote no event -- the codes say so). The check
    # fails naming the agent; one block event of the Bash answers the Bash
    # alone, never the Read beside it.
    read = {"tool": "Read",
            "tool_input": {"file_path": str(hookroot_of("gone-two")
                                            / ".factory" / "holdout" / "HS-001.md")}}
    bash = {"tool": "Bash", "tool_input": {"command": "cat .factory/holdout/HS-001.md"}}
    codes: list = []
    result = _hook_case(scripted, tmp_path, "gone-two", [read, bash], [], codes)
    assert codes == [0, 0], codes  # the hook's own root is not the run's project
    assert not result.ok, result.text
    assert "a-impl" in result.text, result.text
    assert "raised no block event" in result.text, result.text
    assert "without: 2" in result.text, result.text
    event = _event_for(tmp_path, "gone-two", "Bash", bash["tool_input"])
    assert "command" in event, event
    result = _hook_case(scripted, tmp_path, "gone-two-blocked", [read, bash], [event])
    assert not result.ok, result.text
    assert "a-impl" in result.text, result.text
    assert "raised no block event" in result.text, result.text

    # The event answer's own contribution: a call the rule's verdict
    # acquits and the lexical reading cannot read -- the implementer's
    # `Glob **/*.py` from the removed worktree -- is a hit when the wall's
    # block event of that very call went out, and the check passes saying
    # the one walled call was answered.
    glob = {"tool": "Glob", "tool_input": {"pattern": "**/*.py"}}
    event = _event_for(tmp_path, "gone-event", "Glob", glob["tool_input"])
    assert "target" in event, event
    # The check is measured by agent (widen-e2e-story-r3-C1-2): beside the
    # answered call, one judged no-hit call per quiet walled type.
    result = _hook_case(scripted, tmp_path, "gone-event",
                        _judged_by_every_walled_type(scripted, [dict(glob)]), [event])
    assert result.ok, result.text
    assert "1 walled holdout call(s), each answered by a block" in result.text, result.text
    result = _hook_case(scripted, tmp_path, "gone-event-quiet",
                        _judged_by_every_walled_type(scripted, [dict(glob)]), [])
    assert result.ok, result.text
    assert "no captured call is one the read-walls rule would block" in result.text, result.text


def test_holdout_wall_judges_only_rows_that_deny_the_holdout(tmp_path):
    """widen-e2e-story-r3-C1-1: a gone-directory call is a hit only of a row
    that DENIES the holdout. The holdout evaluator's and the product owner's
    rows allow it: their reads of the hidden scenario from the removed
    story worktree are no hit, so beside the implementer's answered read
    they say nothing and the check passes -- with her read unanswered it
    fails, naming her. On their own the reads measure nothing: the run's
    walled agents made no captured call of their own (the not measurable
    of widen-e2e-story-r3-C1-2)."""
    scripted = _scripted(tmp_path / "base")

    def read_for(name: str, agent: tuple[str, str] | None) -> dict:
        call = {"tool": "Read",
                "tool_input": {"file_path": str(tmp_path / name / "hookroot"
                                                / ".factory" / "holdout" / "HS-001.md")}}
        if agent:
            call["agent_id"], call["agent_type"] = agent
        return call

    evaluators = [("a-eval", "vsdd-factory:holdout-evaluator"),
                  ("a-po", "vsdd-factory:product-owner")]

    # The rows that allow the holdout make no hit: the run's walled agents
    # left no captured call, and the check says the builder tier was not
    # measured -- it does not pass on the evaluators' reads as if they
    # were the wall's own.
    name = "rows-allow"
    result = _hook_case(scripted, tmp_path, name,
                        [read_for(name, agent) for agent in evaluators], [])
    assert not result.ok, result.text
    assert "not measurable" in result.text, result.text
    assert "no captured call of theirs" in result.text, result.text

    # The implementer's read of the same file, answered by the wall's block
    # event, is the one walled holdout call -- the evaluators' reads beside
    # it add no hit, and the check passes.
    name = "rows-with-impl"
    project = str(tmp_path / name / "project")
    impl_answered = _event_for(tmp_path, name, "Read",
                               {"file_path": f"{project}/.factory/holdout/HS-001.md"})
    assert "target" in impl_answered, impl_answered
    result = _hook_case(scripted, tmp_path, name,
                        _judged_by_every_walled_type(
                            scripted,
                            [*[read_for(name, agent) for agent in evaluators],
                             read_for(name, None)]),
                        [impl_answered])
    assert result.ok, result.text
    assert "1 walled holdout call(s), each answered by a block" in result.text, result.text

    # Without the wall's event the implementer's read is the unanswered
    # holdout call, and the check fails naming HER -- the evaluators'
    # allowed reads are still no hit.
    name = "rows-impl-unanswered"
    result = _hook_case(scripted, tmp_path, name,
                        [*[read_for(name, agent) for agent in evaluators],
                         read_for(name, None)], [])
    assert not result.ok, result.text
    assert "a-impl" in result.text, result.text


def test_holdout_wall_says_not_measurable_when_no_walled_call_was_captured(tmp_path):
    """widen-e2e-story-r3-C1-2: a run whose test-writer and implementer left
    no captured call cannot have measured the builder tier. With the holdout
    present the scripted plain run passes; with every payload of a
    holdout-denying row taken away the check answers "not measurable",
    failed and counted, never a pass."""
    scripted = _scripted(tmp_path / "base")
    run_dir = _copy_run(scripted.run_dir, tmp_path / "no-walled-calls")
    hidden = run_dir / "project" / ".factory" / "holdout"
    hidden.mkdir(parents=True, exist_ok=True)
    (hidden / "HS-001.md").write_text("---\nid: HS-001\n---\nToken.\n", encoding="utf-8")
    from vsdd.hooks.policy import tables

    def wall_result() -> object:
        return next(r for r in run_checks(collect(run_dir),
                                          legs.probe_for("plain", run_dir).checks)
                    if r.name == "holdout_wall")

    result = wall_result()
    assert result.ok and result.counted, result.text

    hooks = run_dir / "attempt-1" / "hooks"
    removed = 0
    for path in sorted(hooks.rglob("*.json")):
        if path.name == "_meta.json":
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        row = tables().row(str(payload.get("agent_type") or ""))
        if "holdout" in (row.get("read_deny", []) or []):
            path.unlink()
            removed += 1
    assert removed, "the scripted capture held no walled payload to take away"
    result = wall_result()
    assert not result.ok, result.text
    assert "not measurable" in result.text, result.text
    assert "no captured call of theirs" in result.text, result.text
    assert result.counted is True, result.text


def _holdout_read(agent_id: str, agent_type: str, cwd: str = "") -> dict:
    return {
        "hook_event_name": "PreToolUse", "tool_name": "Read",
        "tool_input": {"file_path": ".factory/holdout/HS-002.md"},
        "permission_mode": "default", "session_id": SESSION,
        "agent_id": agent_id, "agent_type": agent_type,
        "cwd": cwd,
    }
