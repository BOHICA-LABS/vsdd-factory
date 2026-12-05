"""The driver's tests (plan origin-proof.md 7, ``od``): the verdict's
table, keys and types on each path (3.1), the attempt's rule by the
examples, the stored verdict through ``run_attempt`` (RP 2.4), the tier's
and the smoke tier's check, the cause's new text, and the differential
against a second judge written from the sentences (5.4)."""

from __future__ import annotations

import json
import os
import random
import time
from pathlib import Path

import pytest

from tests.e2e import legs as story_legs
from tests.e2e import origin_driver as od
from tests.e2e import probe as pb
from tests.unit.test_e2e_probe import BASE_RESULT, Run, _attempt_dirs
from vsdd.hooks import workflow_manifest as wm

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

#: A passing stand-in session's plan, as the story tests' own: the session
#: id is BASE_RESULT's own, so the attempt's folder and its result agree.
_GOOD = {
    "session_id": "sess-driver-1",
    "result": BASE_RESULT,
    "record_id": "wf_od_good",
}


def _reference() -> od.Reference:
    return od.before(PLUGIN, {})


def _shipped_text() -> str:
    return (PLUGIN / "workflows" / "story.js").read_text(encoding="utf-8")


def _record(text: str, run: str = "wf_1", **extra) -> dict:
    out = {"runId": run, "script": text, "scriptPath": "", "status": "completed"}
    out.update(extra)
    return out


def _verdict_of(records, **kwargs) -> dict:
    reference = kwargs.pop("reference", None) or _reference()
    return od.after(reference, records, killed=kwargs.pop("killed", False),
                    expects_run=kwargs.pop("expects_run", True),
                    result=kwargs.pop("result", None))


def _api_result(name: str) -> dict:
    """One stand-in result of the real leg's shapes (ORCH-370 part 4): the
    fixtures hold the session id, the token counts and the error's words,
    no secret."""
    return json.loads((NEXT / "tests" / "unit" / "fixtures" / "origin_proof" / name)
                      .read_text(encoding="utf-8"))


# ------------------------------------------------------------------ paths


def test_before_freezes_the_digests_without_problem():
    reference = _reference()
    manifest = wm.read(PLUGIN)
    assert reference.problem == ""
    assert reference.digests == {entry.sha256: name for name, entry in manifest.scripts.items()}
    assert all(isinstance(key, str) and len(key) == 64 for key in reference.digests)


def test_each_path_of_the_table():
    text = _shipped_text()
    # passed: every record held.
    verdict = _verdict_of([_record(text)])
    assert verdict["state"] == "passed" and verdict["reason"] == "held"
    assert verdict["records"] == [{"run": "wf_1", "held": True, "workflow": "story"}]
    assert set(verdict) == {"state", "reason", "records", "text"}
    # failed/not_held: a record whose digest is not a key.
    verdict = _verdict_of([_record(text + "\n// improvised\n")])
    assert verdict["state"] == "failed" and verdict["reason"] == "not_held"
    assert "improvised launch" in verdict["text"]
    # the reference's problem: unmeasured, the problem.
    reference = od.Reference(plugin=PLUGIN, digests={}, problem="manifest_missing")
    verdict = od.after(reference, [_record(text)], killed=False, expects_run=True)
    assert verdict["state"] == "unmeasured" and verdict["reason"] == "manifest_missing"
    # killed: unmeasured, its records still listed.
    verdict = _verdict_of([_record(text)], killed=True)
    assert verdict["state"] == "unmeasured" and verdict["reason"] == "killed"
    assert verdict["records"][0]["held"] is True
    # no record: failed when a run is expected, not_applicable when not.
    verdict = _verdict_of([])
    assert verdict["state"] == "failed" and verdict["reason"] == "no_record"
    verdict = _verdict_of([], expects_run=False)
    assert verdict["state"] == "not_applicable" and verdict["reason"] == "no_run"


def test_unexpected_inputs_answer_unmeasured():
    # a record that is no object, and one without a string script.
    for record in ([], {"runId": "x"}, {"script": 3}):
        verdict = _verdict_of([record])
        assert verdict["state"] == "unmeasured"
        assert verdict["reason"] == "record_unreadable"
    # a lone surrogate is judged by its digest (surrogatepass), never an error.
    verdict = _verdict_of([_record("\ud800Improvised")])
    assert verdict["state"] == "failed" and verdict["reason"] == "not_held"
    # a record of 2 MB is judged by its digest, not read as a file.
    big = _shipped_text() + ("x" * (2 * 1024 * 1024))
    verdict = _verdict_of([_record(big)])
    assert verdict["state"] == "failed" and verdict["reason"] == "not_held"


def test_skip_variable_problem_by_value():
    reference = od.before(PLUGIN, {"CLAUDE_CODE_SKIP_PROMPT_HISTORY": "1"})
    assert reference.problem == "records_off"
    reference = od.before(PLUGIN, {"CLAUDE_CODE_SKIP_PROMPT_HISTORY": "x"})
    assert reference.problem == "records_unmeasured"
    for value in (None, "0"):
        reference = od.before(PLUGIN, {} if value is None else {"CLAUDE_CODE_SKIP_PROMPT_HISTORY": value})
        assert reference.problem == ""


def test_pr7_2_sentence_is_whole():
    """PR7-2: the verdict's text is the whole ruled sentence, asserted
    word for word; its break (OD-PR7-TEXT) drops the resumed half."""
    verdict = _verdict_of([_record(_shipped_text() + "\n// improvised\n")])
    assert verdict["text"] == ("wf_1: an improvised launch, or a resumed run "
                               "whose saved copy was edited")


def test_script_field_and_surrogate():
    """D36-13 part 2: the script field is the only text judged; the file a
    scriptPath names is never read."""
    shipped = _shipped_text()
    path = PLUGIN / "workflows" / "story.js"
    record = _record(shipped + "\n// improvised\n", scriptPath=str(path))
    verdict = _verdict_of([record])
    assert verdict["state"] == "failed" and verdict["reason"] == "not_held"


def test_before_never_raises():
    reference = od.before(PLUGIN / "workflows", {})
    assert reference.problem.startswith("manifest_")


# ------------------------------------------------------- the attempt rule


def _verdict(state: str, reason: str) -> dict:
    return {"origin": {"state": state, "reason": reason, "records": [], "text": ""}}


def _example(states: list[tuple[str, str, ...]]) -> dict:
    verdicts = []
    for parts in states:
        if parts == ("unstored",):
            verdicts.append(None)
        else:
            verdicts.append(_verdict(*parts))
    return od.judge(verdicts)


def test_attempt_examples():
    """The attempt's rule, by hand from O-DRIVER's sentence (plan 7):
    K killed, N not applicable, P passed, F failed, U unmeasured."""
    K, N, P, F = ("unmeasured", "killed"), ("not_applicable", "no_run"), ("passed", "held"), ("failed", "not_held")
    assert _example([])["state"] == "unmeasured"
    assert _example([P])["state"] == "passed"
    assert _example([F])["state"] == "failed"
    assert _example([K])["state"] == "unmeasured"
    assert _example([K, P])["state"] == "passed"
    assert _example([K, K])["state"] == "unmeasured"
    assert _example([K, F])["state"] == "failed"
    assert _example([F, P])["state"] == "failed"
    assert _example([P, K])["state"] == "unmeasured"
    assert _example([P, K])["reason"] == "killed"
    # unstored,P U: an entry with no origin is unmeasured/not_stored.
    both = _example([("unstored",), P])
    assert both["state"] == "unmeasured" and both["reason"] == "not_stored"
    assert _example([N, N])["state"] == "not_applicable"
    assert _example([N, P])["state"] == "passed"


# ------------------------------------------------------------------ stored


@pytest.fixture(scope="module")
def fake_world(tmp_path_factory):
    """The pieces od::stored runs through: the plugin copy's stub that plays
    a session (fixtures/e2e/fake_claude.py), one root, nothing else."""
    root = tmp_path_factory.mktemp("od Stored")
    bin_dir = root / "bin"
    bin_dir.mkdir(exist_ok=True)
    stub = bin_dir / "fake-claude"
    stub.write_text("#!/bin/sh\nexec uv run --no-sync python -B "
                    f"{NEXT / 'tests' / 'unit' / 'fixtures' / 'e2e' / 'fake_claude.py'} \"$@\"\n")
    stub.chmod(0o755)
    return {"stub": str(stub), "root": root}


def _stored_run(root: Path, name: str, plan: dict) -> dict:
    """One run directory as the story tests' Run builds it: a project, a
    plugin copy, a claude home, and the plan piped through the options the
    driver's own flow keeps."""
    import shutil

    run_dir = root / name
    run_dir.mkdir()
    shutil.copytree(PLUGIN, run_dir / "plugin", symlinks=True,
                    ignore=shutil.ignore_patterns("__pycache__"))
    (run_dir / "project").mkdir()
    home = run_dir / "claude-home"
    home.mkdir()
    plan_file = root / f"{name}-plan.json"
    plan_file.write_text(json.dumps(plan), encoding="utf-8")
    options = {
        "claude_bin": str(root / "bin" / "fake-claude"),
        "claude_home": home,
        "plugin_source": str(run_dir / "plugin"),
        "timeout_seconds": 120,
        "budget_usd": 6.0,
        "plan_env": {"FAKE_CLAUDE_PLAN": str(plan_file),
                     "CLAUDE_CONFIG_DIR": str(home)},
    }
    return {"run_dir": run_dir, "options": options, "plan": plan_file}


def _probe_of(workflow: str = "spike") -> pb.Probe:
    return pb.Probe(name="od-store", prompt="/vsdd-factory:spike what?", overlay="",
                    workflow=workflow, allowed_tools="", budget_usd={"cheap": 1},
                    timeout_minutes={"cheap": 5}, agent_budget=1, env={}, checks=[])


_PASSING_PLAN = {
    "session_id": "od-stored-1",
    "result": {"session_id": "od-stored-1", "num_turns": 1, "subtype": "success",
               "total_cost_usd": 0.0},
    "plugin_script": True,
    "exit_code": 0,
    "version": "2.1.332",
}


def test_stored_verdict_after_a_passing_session(fake_world):
    """A passing plan's stored verdict is passed/held, exactly
    (WR-origin-proof-11): no other state is accepted."""
    run = _stored_run(fake_world["root"], "run-pass", _PASSING_PLAN)
    attempt = pb.run_attempt(_probe_of(), run["run_dir"], run["options"])
    record = pb.run_record(run["run_dir"])
    entry = [one for one in record["attempts"] if one["n"] == attempt.n][-1]
    assert (entry["origin"]["state"], entry["origin"]["reason"]) == ("passed", "held"), entry
    assert set(entry["origin"]) == {"state", "reason", "records", "text"}


def test_stored_verdict_survives_another_attempts_entry(fake_world, monkeypatch):
    """WG5-proof-8: the verdict goes to the entry of the attempt's own n,
    never [-1] -- another attempt's entry appended between the two writes
    stays without `origin`."""
    original = od.after
    run = _stored_run(fake_world["root"], "run-split", _PASSING_PLAN)
    run_dir = run["run_dir"]

    def spy(reference, records, *, killed, expects_run, result=None):
        run_json = run_dir / "run.json"
        if run_json.is_file() and calls == {"count": 0}:
            record = json.loads(run_json.read_text(encoding="utf-8"))
            record["attempts"].append({"n": 2, "session_id": "other", "cost_usd": 0.0})
            run_json.write_text(json.dumps(record), encoding="utf-8")
        calls["count"] += 1
        return original(reference, records, killed=killed, expects_run=expects_run,
                        result=result)

    calls = {"count": 0}
    monkeypatch.setattr(od, "after", spy)
    attempt = pb.run_attempt(_probe_of(), run_dir, run["options"])
    record = pb.run_record(run_dir)
    own = [one for one in record["attempts"] if one["n"] == attempt.n]
    other = [one for one in record["attempts"] if one["n"] == 2]
    assert own and "origin" in own[0]
    assert other and "origin" not in other[0]


def test_stored_verdict_of_a_killed_session(fake_world):
    """A killed session's stored verdict is unmeasured/killed, never a
    pass (D36-13 part 4): the entry of its own n carries it."""
    run = _stored_run(fake_world["root"], "run-killed", _PASSING_PLAN)
    stub = fake_world["root"] / "bin" / "sleeper"
    stub.write_text("#!/bin/sh\nsleep 5\n")
    stub.chmod(0o755)
    options = dict(run["options"], claude_bin=str(stub), timeout_seconds=0.5)
    pb.run_attempt(_probe_of(), run["run_dir"], options)
    record = pb.run_record(run["run_dir"])
    origin = [one for one in record["attempts"] if one.get("n") == 1][-1]["origin"]
    assert origin["state"] == "unmeasured" and origin["reason"] == "killed"


_IMPROVISED_PLAN = {
    "session_id": "od-imp-1",
    "result": {"session_id": "od-imp-1", "num_turns": 1, "subtype": "success",
               "total_cost_usd": 0.0},
    "script_override": "export const meta = {name: 'own'}\n// improvised\n",
    "exit_code": 0,
}


def test_stored_verdict_of_an_improvised_session(fake_world):
    """An improvised session's stored verdict is failed/not_held, exactly
    (WR-origin-proof-11): the entry of its own n carries it."""
    run = _stored_run(fake_world["root"], "run-imp", _IMPROVISED_PLAN)
    attempt = pb.run_attempt(_probe_of(), run["run_dir"], run["options"])
    record = pb.run_record(run["run_dir"])
    entry = [one for one in record["attempts"] if one["n"] == attempt.n][-1]
    assert entry["origin"]["state"] == "failed"
    assert entry["origin"]["reason"] == "not_held"


_EMPTY_PLAN = {
    "session_id": "od-empty-1",
    "result": {"session_id": "od-empty-1", "num_turns": 1, "subtype": "success",
               "total_cost_usd": 0.0},
    "num_records": 0,
    "exit_code": 0,
}


def test_stored_verdict_of_the_default_leg(fake_world):
    """The default leg's session (no workflow, nothing expected): the
    stored verdict is not_applicable/no_run, exactly."""
    run = _stored_run(fake_world["root"], "run-default", _EMPTY_PLAN)
    attempt = pb.run_attempt(_probe_of(workflow=""), run["run_dir"], run["options"])
    record = pb.run_record(run["run_dir"])
    entry = [one for one in record["attempts"] if one["n"] == attempt.n][-1]
    assert entry["origin"]["state"] == "not_applicable"
    assert entry["origin"]["reason"] == "no_run"


@pytest.fixture(scope="module")
def template(tmp_path_factory):
    """The loaded fixture, once; the tier-leg run takes a copy."""
    from tests.e2e.fixtures.load import load

    summary = load("story-ready", tmp_path_factory.mktemp("od-template") / "proj", local=True)
    return Path(summary["directory"])


def test_stored_verdict_of_an_interrupted_session(fake_world):
    """An interrupted session's stored verdict is unmeasured/killed: the
    driver writes it before the interrupt is re-raised (WR-origin-proof-11).
    The interrupt is sent from a thread of the test's that waits, with a
    bound, for the attempt's pid and for a ready file the stub writes, and
    run_attempt stands in the main thread (WR-origin-proof-C1-7); the
    whole flow runs ten times, so a chance landing shows."""
    stub = fake_world["root"] / "bin" / "waiter"
    stub.write_text('#!/bin/sh\n: > "$FAKE_READY"\nsleep 60\n')
    stub.chmod(0o755)
    import signal
    import threading

    def interrupt_when_ready(run_dir: Path, ready: Path) -> None:
        """Wait, at most 60 s, for the pid and the ready file; a miss sends
        nothing and the loud failure below names what never appeared."""
        deadline = time.monotonic() + 60.0
        pid_file = run_dir / "attempt-1" / "pid"
        while time.monotonic() < deadline:
            if pid_file.is_file() and ready.is_file():
                os.kill(os.getpid(), signal.SIGINT)
                return
            time.sleep(0.05)

    for attempt in range(10):
        run = _stored_run(fake_world["root"], f"run-interrupted-{attempt}", _PASSING_PLAN)
        ready = run["run_dir"] / "ready.flag"
        options = dict(run["options"], claude_bin=str(stub), timeout_seconds=120)
        options["plan_env"] = dict(options["plan_env"], FAKE_READY=str(ready))
        sender = threading.Thread(target=interrupt_when_ready,
                                  args=(run["run_dir"], ready))
        previous = signal.signal(signal.SIGINT, signal.default_int_handler)
        raised = False
        try:
            sender.start()
            try:
                pb.run_attempt(_probe_of(), run["run_dir"], options)
            except KeyboardInterrupt:
                raised = True
        finally:
            sender.join()
            signal.signal(signal.SIGINT, previous)
            pid_file = run["run_dir"] / "attempt-1" / "pid"
            if pid_file.is_file():
                try:
                    os.killpg(os.getpgid(int(pid_file.read_text(encoding="utf-8"))),
                              signal.SIGKILL)
                except (OSError, ValueError):
                    pass
        assert raised, f"attempt {attempt + 1}: the interrupt never surfaced"
        record = pb.run_record(run["run_dir"])
        attempts = [one for one in record["attempts"] if one.get("n") == 1]
        assert attempts, f"attempt {attempt + 1}: the interrupted attempt left no entry"
        assert attempts[-1]["origin"]["state"] == "unmeasured"
        assert attempts[-1]["origin"]["reason"] == "killed"


def test_the_fold_of_a_server_error_session():
    """ORCH-370, parts (ii) and (4): a session the platform ended on a
    server error before its first model answer, with no run record, is
    ``unmeasured``, ``api_error``; the fold tolerates it before a session
    that holds and answers ``unmeasured`` when it is the last; a session
    with the error and a record is judged by its records as today; an
    error after the first answer (model usage present) with no record is
    ``failed``, ``no_record``, as today. The two shapes are the real leg's
    (rehearse-q-brown-ingest-1, attempts 4 and 5). The break OD-API-ERROR
    takes the branch out: this test fails."""
    held = _record(_shipped_text())
    # the error shape, no record: unmeasured/api_error, the two words read
    # by proof-green's checks and proof-brown's B0b.
    verdict = _verdict_of([], result=_api_result("api-error-no-record.json"))
    assert verdict["state"] == "unmeasured" and verdict["reason"] == "api_error", verdict
    assert verdict["records"] == []
    # the error with a record: judged by its records as today (turn 8).
    verdict = _verdict_of([held], result=_api_result("api-error-with-record.json"))
    assert verdict["state"] == "passed" and verdict["reason"] == "held", verdict
    # model usage present, no record: a genuine no_record, as today.
    verdict = _verdict_of([], result=_api_result("api-error-with-record.json"))
    assert verdict["state"] == "failed" and verdict["reason"] == "no_record", verdict
    # the caller's default keeps every present caller's answer.
    verdict = od.after(_reference(), [], killed=False, expects_run=True)
    assert verdict["state"] == "failed" and verdict["reason"] == "no_record", verdict
    verdict = _verdict_of([], expects_run=False)
    assert verdict["state"] == "not_applicable" and verdict["reason"] == "no_run", verdict

    dead = _verdict("unmeasured", "api_error")
    # dead session then one that holds: the fold reads passed.
    folded = od.judge([dead, _verdict("passed", "held")])
    assert folded["state"] == "passed", folded
    folded = od.judge([{"origin": _verdict_of([], result=_api_result("api-error-no-record.json"))},
                       {"origin": _verdict_of([held])}])
    assert folded["state"] == "passed" and folded["reason"] == "held", folded
    # the same with nothing after it: unmeasured, the reason api_error.
    folded = od.judge([dead])
    assert folded["state"] == "unmeasured" and folded["reason"] == "api_error", folded
    folded = od.judge([_verdict("passed", "held"), dead])
    assert folded["state"] == "unmeasured" and folded["reason"] == "api_error", folded


def test_the_api_error_shape_reads_the_status_by_value():
    """widen-origin-proof-r2-C1-2: the error branch reads the status by
    VALUE -- an error whose api_error_status is null carries no status,
    whatever key the object holds (the break OD-API-STATUS-PRESENCE keys
    on the presence)."""
    result = _api_result("api-error-no-record.json")
    result["terminal_reason"] = ""
    result["api_error_status"] = None
    verdict = _verdict_of([], result=result)
    assert verdict["state"] == "failed" and verdict["reason"] == "no_record", verdict
    # an empty string and a zero are no status either
    for value in ("", 0):
        result["api_error_status"] = value
        verdict = _verdict_of([], result=result)
        assert verdict["state"] == "failed" and verdict["reason"] == "no_record", (
            value, verdict)
    result["api_error_status"] = 502
    verdict = _verdict_of([], result=result)
    assert verdict["state"] == "unmeasured" and verdict["reason"] == "api_error", verdict


def test_run_attempt_stores_the_api_error_sessions_verdict(fake_world):
    """ORCH-370, the caller's part (od::stored): ``run_attempt`` hands the
    session's own result to ``after`` -- the fake claude prints the
    api-error-no-record shape (no run record) for the first attempt and a
    passing plan runs second; the stored origins read
    unmeasured/api_error then passed/held, and the attempt's check is ok.
    The keyword dropped from the call (the break OD-RESULT-KWARG) judges
    the first session failed/no_record, which sinks the attempt."""
    from types import SimpleNamespace

    error_result = _api_result("api-error-no-record.json")
    plan = dict(_PASSING_PLAN,
                attempts={"1": {"result": error_result, "num_records": 0}})
    run = _stored_run(fake_world["root"], "run-api-error", plan)
    pb.run_attempt(_probe_of(), run["run_dir"], run["options"])
    pb.run_attempt(_probe_of(), run["run_dir"], run["options"])
    record = pb.run_record(run["run_dir"])
    first = [one for one in record["attempts"] if one["n"] == 1][-1]
    second = [one for one in record["attempts"] if one["n"] == 2][-1]
    assert (first["origin"]["state"], first["origin"]["reason"]) == (
        "unmeasured", "api_error"), first["origin"]
    assert (second["origin"]["state"], second["origin"]["reason"]) == (
        "passed", "held"), second["origin"]
    check = od.check_origin_driver(SimpleNamespace(run_dir=run["run_dir"]))
    assert check.ok, check.text


def test_a_session_rewriting_the_manifest_is_judged_by_the_first(fake_world, monkeypatch):
    """D36-13 part 3: the reference is frozen before the session; a session
    that edits the copy mid-flight is judged by that first reference, so
    the edited record reads not_held where a reference taken afterwards
    would call the same record passed."""
    run = _stored_run(fake_world["root"], "run-frozen", _PASSING_PLAN)
    original = od.before

    def before_and_edit(plugin, environ):
        reference = original(plugin, environ)
        story = Path(reference.plugin) / "workflows" / "story.js"
        story.write_text(story.read_text(encoding="utf-8") + "\n// changed mid-flight\n")
        manifest = Path(reference.plugin) / wm.MANIFEST_REL
        entries, _problems = wm.entries_for(
            {path.stem: path.read_bytes() for path in sorted((Path(reference.plugin) / "workflows").glob("*.js"))})
        manifest.write_text(wm.render(entries), encoding="utf-8")
        return reference

    monkeypatch.setattr(od, "before", before_and_edit)
    pb.run_attempt(_probe_of(), run["run_dir"], run["options"])
    record = pb.run_record(run["run_dir"])
    origin = [one for one in record["attempts"] if one.get("n") == 1][-1]["origin"]
    assert origin["state"] == "failed" and origin["reason"] == "not_held"
    # The copy's manifest now rows the edited text: a later reference would
    # agree with the record -- the first one is what judged.
    monkeypatch.setattr(od, "before", original)  # the copy is edited no more
    later = od.before(run["run_dir"] / "plugin", {})
    edited = (run["run_dir"] / "plugin" / "workflows" / "story.js").read_text(encoding="utf-8")
    assert od.after(later, [_record(edited)], killed=False, expects_run=True)["state"] == "passed"


# ------------------------------------------------------ the tier and smoke


def _evidence_with(run_dir: Path, entries: list[dict]) -> pb.Evidence:
    return pb.Evidence(run_dir=run_dir, project=run_dir / "project",
                       plugin=PLUGIN, tier="cheap", attempts=[])


def test_check_origin_driver_on_each_state(tmp_path):
    # passed then killed: ok. improvised second: failed.
    for states, ok, counted in (
        ([("unmeasured", "killed"), ("passed", "held")], True, True),
        ([("passed", "held"), ("failed", "not_held")], False, True),
        ([("not_applicable", "no_run")], True, False),
        ([("passed", "held"), ("unmeasured", "not_stored")], False, True),
    ):
        run_dir = tmp_path / f"run-{ok}-{counted}"
        run_dir.mkdir(exist_ok=True)
        record = {"tier": "cheap", "attempts": [
            {"n": index + 1, "origin": {"state": state, "reason": reason, "records": [], "text": ""}}
            for index, (state, reason) in enumerate(states)
        ]}
        (run_dir / "run.json").write_text(json.dumps(record), encoding="utf-8")
        check = od.check_origin_driver(_evidence_with(run_dir, []))
        assert check.ok is ok and check.counted is counted, (states, check)


def test_default_leg_has_no_such_check():
    """The default leg still returns PROBE: the check rides the six named
    legs, not the base (plan 3.2, LG's hunk)."""
    probe = story_legs.probe_for("", NEXT)

    def names(checks):
        return [getattr(one, "name", getattr(one, "__name__", str(one))) for one in checks]

    named = [one for one in names(story_legs.probe_for("plain", NEXT).checks)
             if one == "check_origin_driver"]
    assert [one for one in names(probe.checks) if one == "check_origin_driver"] == []
    assert named == ["check_origin_driver"]


def test_tier_leg_judges_the_stored_verdicts_through_run_main(template, tmp_path, monkeypatch):
    """``od::tier_leg`` through ``run.main`` (plan 7): on the boundary leg,
    a killed first attempt then a passing resume is ok; an improvised
    second session fails the leg (WR-origin-proof-11)."""
    from tests.e2e import kills as kills_module
    from tests.unit.test_e2e_story_driver import _standalone_main, _stand_in_due

    monkeypatch.setattr(kills_module, "LOCK_WAIT", 5)
    _stand_in_due(monkeypatch, "boundary")
    # Scenario 1: the kill ends attempt 1 (its verdict unmeasured/killed,
    # stored on its own n); the resume's session passes (verdict passed).
    run = Run(tmp_path, template, with_run_json=False)
    fresh = tmp_path / "fresh-killed"
    code, out = _standalone_main(run, fresh, ["--kill", "boundary"],
                                 dict(_GOOD, attempts={"1": {"sleep": "3"}}))
    assert _attempt_dirs(fresh) == ["attempt-1", "attempt-2"], out
    record = json.loads((fresh / "run.json").read_text())
    states = [(one["origin"]["state"], one["origin"]["reason"])
              for one in record["attempts"] if "origin" in one]
    assert states == [("unmeasured", "killed"), ("passed", "held")], states
    report = json.loads((fresh / "attempt-2" / "report.json").read_text())
    check = next(one for one in report["checks"] if one["name"] == "origin_driver")
    child_err = (fresh / "attempt-2" / "stderr.txt")
    assert check["ok"] is True, (
        out + "\nCHILD STDERR: "
        + (child_err.read_text(encoding="utf-8")[:600]
           if child_err.is_file() else "(none)"))

    # Scenario 2: the resumed session improvises -- the attempt's stored
    # verdict is failed/not_held and the leg's check fails.
    improvised = Run(tmp_path / "improv", template, with_run_json=False)
    fresh2 = tmp_path / "fresh-improvised"
    code, out = _standalone_main(
        improvised, fresh2, ["--kill", "boundary"],
        dict(_GOOD, script_override="return {}  // improvised",
             attempts={"1": {"sleep": "3"}}))
    assert _attempt_dirs(fresh2) == ["attempt-1", "attempt-2"], out
    report = json.loads((fresh2 / "attempt-2" / "report.json").read_text())
    check = next(one for one in report["checks"] if one["name"] == "origin_driver")
    assert check["ok"] is False, out
    assert code == 1, out


def test_every_session_on_each_state(tmp_path):
    from tests.e2e.smoke import runner as smoke_runner

    class Holder:
        pass

    for state, reason, ok, counted in (
        ("passed", "held", True, True),
        ("failed", "not_held", False, True),
        ("unmeasured", "killed", True, False),
        ("unmeasured", "not_stored", False, True),
        ("not_applicable", "no_run", True, True),
    ):
        run_dir = tmp_path / f"smoke-{state}-{reason}"
        run_dir.mkdir()
        (run_dir / "run.json").write_text(json.dumps({"attempts": [
            {"n": 1, "origin": {"state": state, "reason": reason, "records": [], "text": ""}}]}),
            encoding="utf-8")
        leg = Holder()
        leg.name = "leg"
        leg.run_dir = run_dir
        leg.attempt = type("A", (), {"n": 1})()
        leg.evidence = None
        leg.state = "ended"
        world = Holder()
        world.legs = {"leg": leg}
        result = smoke_runner.EVERY_SESSION[0](world, "leg")
        assert result.ok is ok and result.counted is counted, (state, reason, result)


def test_every_session_over_two_legs(tmp_path):
    """WR-origin-proof-15: ``every_session`` over a world of two legs with
    no leg named -- passed plus not_applicable is ok, passed plus failed
    fails, and the texts name their legs."""
    from tests.e2e.smoke import runner as smoke_runner

    class Holder:
        pass

    def leg_with(name, state, reason):
        run_dir = tmp_path / f"smoke-{name}"
        run_dir.mkdir(exist_ok=True)
        (run_dir / "run.json").write_text(json.dumps({"attempts": [
            {"n": 1, "origin": {"state": state, "reason": reason,
                                "records": [], "text": ""}}]}),
            encoding="utf-8")
        leg = Holder()
        leg.name = name
        leg.run_dir = run_dir
        leg.attempt = type("A", (), {"n": 1})()
        leg.evidence = None
        leg.state = "ended"
        return leg

    world = Holder()
    world.legs = {"first": leg_with("first-passed", "passed", "held"),
                  "second": leg_with("second-na", "not_applicable", "no_run")}
    result = smoke_runner.EVERY_SESSION[0](world)
    assert result.ok is True and result.counted is True, result
    assert "first" in result.text and "second" in result.text, result
    # killed plus passed is ok and counted (WR-origin-proof-15): the
    # killed leg is reported, never a failure of the world.
    killed_world = Holder()
    killed_world.legs = {"first": leg_with("fifth-killed", "unmeasured", "killed"),
                         "second": leg_with("sixth-passed", "passed", "held")}
    result = smoke_runner.EVERY_SESSION[0](killed_world)
    assert result.ok is True and result.counted is True, result
    failing = Holder()
    failing.legs = {"first": leg_with("third-passed", "passed", "held"),
                    "second": leg_with("fourth-failed", "failed", "not_held")}
    result = smoke_runner.EVERY_SESSION[0](failing)
    assert result.ok is False, result
    # a failed leg first: the world is failed though the last leg passed
    # (WR-origin-proof-15: no leg alone decides).
    recovered = Holder()
    recovered.legs = {"first": leg_with("seventh-failed", "failed", "not_held"),
                      "second": leg_with("eighth-passed", "passed", "held")}
    result = smoke_runner.EVERY_SESSION[0](recovered)
    assert result.ok is False, result
    # one leg named: the per-leg call keeps its judgement
    single = Holder()
    single.legs = failing.legs
    result = smoke_runner.EVERY_SESSION[0](single, "second")
    assert result.ok is False and result.counted is True, result


def test_cause_text_of_inline_script(capsys, tmp_path):
    """The changed statement of run.py: the refusal's text names the
    survey's answer and the command."""
    from tests.e2e import run as story_run

    report = {"probe": "story", "tier": "cheap", "ok": False, "failed": [],
              "checks": [], "left_outside": [], "slow_hook_lines": [],
              "attempts": [{"n": 1, "exit_code": 0, "num_turns": 2,
                            "cause": "inline_script"}]}
    evidence = pb.Evidence(run_dir=tmp_path, project=tmp_path, plugin=PLUGIN, tier="cheap")
    story_run._print_report(evidence, report)
    out = capsys.readouterr().out
    assert "the survey refused the main session's own script ([origin/not_shipped])" \
        ": start the workflow by its command" in out


# ----------------------------------------------------------- differential


def _second_judge(records, digests, *, killed, expects_run):
    """A second comparison, written from 3.1's sentences alone (5.4 (1));
    the table's first row that applies wins, as the driver judges."""
    import hashlib

    readable = [one for one in records
                if isinstance(one, dict) and isinstance(one.get("script"), str)]
    if any(not isinstance(one, dict) or not isinstance(one.get("script"), str) for one in records):
        pass  # a record unreadable, judged below the not-held row
    if any(hashlib.sha256(one["script"].encode("utf-8", "surrogatepass")).hexdigest()
           not in digests for one in readable):
        return "failed"
    if any(not isinstance(one, dict) or not isinstance(one.get("script"), str) for one in records):
        return "unmeasured"
    if killed:
        return "unmeasured"
    if not records:
        return "failed" if expects_run else "not_applicable"
    return "passed"


def test_a_null_record_is_unreadable():
    """A None record is judged, not skipped (WR-origin-proof-19): it reads
    record_unreadable, and a stored verdict with no reason never spells
    the string ``None``."""
    verdict = _verdict_of([None])
    assert verdict["state"] == "unmeasured" and verdict["reason"] == "record_unreadable"
    verdict = od.after(_reference(), [None, _record(_shipped_text())],
                       killed=False, expects_run=True)
    assert verdict["state"] == "unmeasured" and verdict["reason"] == "record_unreadable"
    folded = od.judge([{"origin": {"state": "passed"}}])
    assert folded["reason"] == "held" and "None" not in folded["text"]
    missing = od._entry_verdict({"origin": {"state": "passed", "reason": None}})
    assert missing["reason"] == "" and missing["state"] == "passed"


def test_differential_against_a_second_judge():
    """500 generated sessions, judged by both: the verdicts agree on the
    state (the texts are worded freely). The generator makes null records
    and reference problems too (WR-origin-proof-11)."""
    rng = random.Random(63)
    shipped = _shipped_text()
    impro = shipped + "\n// improvised\n"
    words = [None, "wf_a", "wf_b"]
    agreements = 0
    null_seen = problem_seen = False
    for _ in range(500):
        records = []
        for _ in range(rng.randint(0, 3)):
            pick = rng.random()
            record = _record(rng.choice([shipped, impro]),
                             run=rng.choice(words) or "wf_x")
            if pick < 0.1:
                record = []  # unreadable
            elif pick < 0.2:
                record = None  # a null record, judged like any other
                null_seen = True
            records.append(record)
        killed = rng.random() < 0.25
        expects = rng.random() < 0.5
        reference = _reference()
        if rng.random() < 0.1:
            reference = od.Reference(plugin=reference.plugin, digests={}, problem="manifest_missing")
            problem_seen = True
        first = od.after(reference, records, killed=killed, expects_run=expects)
        if reference.problem:
            assert first["state"] == "unmeasured" and first["reason"] == reference.problem
            continue  # the problem's row is this driver's own, no second judge
        second = _second_judge(records, dict(reference.digests), killed=killed,
                               expects_run=expects)
        assert first["state"] == second, (first, second, killed, expects)
        agreements += 1
    assert agreements > 400
    assert null_seen and problem_seen
