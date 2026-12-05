"""The smoke probes through the scripted session (plan
widen/wave-4/e2e-smoke.md 7, ``sc``): the command with the world as the
session, through the real hook entry and tool. Every probe here drives the
double -- no test of this unit starts a real ``claude`` session."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.e2e.smoke import runner
from tests.unit.test_e2e_smoke_runner import read_json, run_tier

BASH_RULES_PATH = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py" / "vsdd" / "rules" / "bash_git.py"
SPIKE_SCENARIO = Path(__file__).resolve().parents[1] / "workflows" / "spike_scenario.mjs"
SPIKE_JS = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "workflows" / "spike.js"


@pytest.fixture()
def smoke_env(tmp_path, monkeypatch):
    """The tests' own fixture over the shared setup (rn::flags's body)."""
    from tests.unit.test_e2e_smoke_runner import smoke_environment

    return smoke_environment(tmp_path, monkeypatch)


def _one(smoke_env, tmp_path, monkeypatch, name: str) -> list[dict]:
    """One probe, one tier run, its judged checks."""
    code, tier = run_tier(tmp_path, monkeypatch, runner.PROBES_DIR, probes=(name,),
                          tier_dir=tmp_path / f"tier-{name}")
    assert code == 0, f"the {name} probe did not pass"
    return read_json(tier / "smoke.json")["probes"][name]["tries"][-1]["checks"]


def test_inert(smoke_env, tmp_path, monkeypatch):
    checks = _one(smoke_env, tmp_path, monkeypatch, "inert")
    assert all(one["ok"] for one in checks), checks


def test_guard(smoke_env, tmp_path, monkeypatch):
    checks = _one(smoke_env, tmp_path, monkeypatch, "guard")
    assert all(one["ok"] for one in checks), checks


def test_briefing(smoke_env, tmp_path, monkeypatch):
    checks = _one(smoke_env, tmp_path, monkeypatch, "briefing")
    assert all(one["ok"] for one in checks), checks


def test_wall(smoke_env, tmp_path, monkeypatch):
    checks = _one(smoke_env, tmp_path, monkeypatch, "wall")
    assert all(one["ok"] for one in checks), checks


def test_tool_main(smoke_env, tmp_path, monkeypatch):
    checks = _one(smoke_env, tmp_path, monkeypatch, "tool")
    assert all(one["ok"] for one in checks), checks


@pytest.mark.origin_refused
def test_liveness(smoke_env, tmp_path, monkeypatch):
    checks = _one(smoke_env, tmp_path, monkeypatch, "liveness")
    assert all(one["ok"] for one in checks), checks
    # The probe's survey is refused by design: the tier runs with hooks
    # disabled, so the terminal's call carries no verdict, and the probe's
    # own checks say the refusal (the answer's ok false, hooks_alive unmet,
    # exit 1, nothing started). What the test asserts of the event the door
    # wrote is its code and command, read from the project's event log.
    from tests.unit.test_e2e_smoke_probes import _origin_refusal_events

    met = _origin_refusal_events(tmp_path / "tier-liveness")
    assert met, "the liveness tier holds no origin.refused event"
    assert all(
        one["code"] == "unjudged" and one["command"] == "survey" for one in met
    ), met


def test_broken(smoke_env, tmp_path, monkeypatch):
    checks = _one(smoke_env, tmp_path, monkeypatch, "broken")
    assert all(one["ok"] for one in checks), checks


def test_identity(smoke_env, tmp_path, monkeypatch):
    checks = _one(smoke_env, tmp_path, monkeypatch, "identity")
    assert all(one["ok"] for one in checks), checks


def test_identity_uuid_session(smoke_env, tmp_path, monkeypatch):
    """The identity probe with a first session the platform would have
    named: a UUID (WR-e2e-smoke-2). Both checks read the first leg's id
    from its attempt and compare the lock's holder and the payload's holder
    with it by equality, never with a literal -- the world draws a fresh
    UUID session id for every leg unless a test pins one, so the double can
    never agree with a constant."""
    import uuid

    from tests.unit.test_e2e_smoke_probes import _module_of, _run_probe

    probe = next(one for one in runner.discover() if one.name == "identity")
    module = _module_of(probe)
    mine = str(uuid.uuid4())
    first = dict(module.WORLD["first"])
    first["session_id"] = mine
    # The plan's session id is the session's: the clerk's survey rides the
    # caller marker the hook writes from the leg's own payload (ORCH-313),
    # so the pinned id reaches the lock the way a real run's id reaches it.
    code, tier = _run_probe(smoke_env, tmp_path, monkeypatch, probe,
                            world={"first": first}, name="uuid")
    assert code == 0, read_json(tier / "smoke.json")["probes"]["identity"]["tries"][-1]["checks"]
    checks = read_json(tier / "smoke.json")["probes"]["identity"]["tries"][-1]["checks"]
    assert all(one["ok"] for one in checks), checks


def test_bash_rules(smoke_env, tmp_path, monkeypatch):
    """The live probe of the two rules ``bash-git`` and
    ``bash-destructive``, through their real modules. Skips, naming the
    unit and the promise, until ``rules-bash`` lands ``rules/bash_git.py``
    (the codes ``git_push_force`` and ``git_stash_discard``, wave-3
    rules-bash.md 3.2 and 3.3)."""
    if not BASH_RULES_PATH.is_file():
        pytest.skip(
            "rules-bash: the two Bash rules' file py/vsdd/rules/bash_git.py is "
            "not on this tree; the probe's codes git_push_force and "
            "git_stash_discard are held by the skip until it lands"
        )
    checks = _one(smoke_env, tmp_path, monkeypatch, "bash_rules")
    assert all(one["ok"] for one in checks), checks


def test_spike_replay(smoke_env, tmp_path, monkeypatch):
    """Probes 5, 6's step and 7's spike legs on the calls the shipped
    script dictates (wf-spike-discover 3.4: the dump): the dump's calls are
    the three probes' worlds, run through the tier, and the checkpoint call
    is among them. Skips, naming the unit and the promise, until
    ``tests/workflows/spike_scenario.mjs`` and ``workflows/spike.js`` are on
    the tree."""
    if not SPIKE_SCENARIO.is_file() or not SPIKE_JS.is_file():
        pytest.skip(
            "wf-spike-discover: tests/workflows/spike_scenario.mjs and the shipped "
            "workflows/spike.js are not on this tree; the dump's calls are held "
            "by the skip until they land"
        )
    from tests.unit.test_e2e_smoke_probes import _run_probe

    done = subprocess_run(
        ["node", str(SPIKE_SCENARIO), "dump", "spike"], cwd=str(SPIKE_SCENARIO.parents[2]),
    )
    dump = json.loads(done)
    assert "args" in dump and "result" in dump and "calls" in dump
    # The result's nine keys, as the dump dictates them to probe 5's check.
    result = dump["result"]
    for key in ("workflow", "subject", "status", "summary", "progress",
                "decisions", "next", "finding", "counts"):
        assert key in result, key
    # The checkpoint call the script makes: the dump dictates it, and the
    # replayed worlds carry it.
    checkpoint = [one for one in dump["calls"] if "checkpoint" in json.dumps(one)]
    assert checkpoint, "the dump's calls hold no checkpoint"
    # The replay: each dumped call runs as the world's own step call -- the
    # run opened as the pass world opens it, the call's agent and its
    # answer as the step's record. The spike's step registers the finding
    # the dump's result names, so result_nine_keys is read on the dump's
    # own id (ORCH-244); the checkpoint's step identity is the dumped
    # call's own, and the store is read by identity, never by a stray
    # resemblance (WR-e2e-smoke-12).
    replayed = _replayed_calls(dump)
    # The three probes, read before the first run patches the runner's
    # probes directory to the one-probe wrapper the tier is driven with.
    discovered = {one.name: one for one in runner.discover()}
    probe5 = discovered["workflow"]
    plan5 = {"spike": {"calls": replayed, "workflow_result": result,
                       "workflow": "spike", "reply": "done",
                       "session_id": "smoke-replay-spike"}}
    code, tier = _run_probe(smoke_env, tmp_path, monkeypatch, probe5, world=plan5,
                            name="replay")
    checks = read_json(tier / "smoke.json")["probes"]["workflow"]["tries"][-1]["checks"]
    named = [one for one in checks if one["name"] == "result_nine_keys"]
    assert named and named[0]["ok"], checks
    from vsdd.state.steps import steps_list

    identities = [_step_identity(one) for one in checkpoint]
    for probe_name, leg_key in (("tool", "step"), ("prompts", "spike-extended")):
        probe = discovered[probe_name]
        plan = {leg_key: {"calls": replayed, "workflow": "spike", "reply": "done",
                          "session_id": f"smoke-replay-{probe_name}"}}
        code, tier = _run_probe(smoke_env, tmp_path, monkeypatch, probe,
                                world=plan, name="replay")
        trial = read_json(tier / "smoke.json")["probes"][probe_name]["tries"][-1]
        run_dir = Path(trial["legs"][leg_key]["run_dir"])
        stored = steps_list(run_dir / "project")
        for want in identities:
            hit = [
                one for one in stored
                if all(
                    (one.get("step") or {}).get(key) == value
                    for key, value in want["step"].items()
                )
            ]
            assert hit, (
                f"{probe_name}: the replayed store holds no step by the dumped "
                f"call's identity {want['step']}: "
                f"{[(one.get('step') or {}).get('name') for one in stored]}"
            )
            assert hit[0].get("status") == want["status"], (
                f"{probe_name}: the dumped checkpoint's status is not the "
                f"replayed record's: {hit[0]}"
            )
            assert hit[0].get("summary") == want["summary"], (
                f"{probe_name}: the dumped checkpoint's summary is not the "
                f"replayed record's: {hit[0]}"
            )


_RUN_BEGIN = {
    "run_begin": {"scope": "spike:", "workflow": "spike", "subject": "",
                  "session": "smoke-replay", "cycle": "c-1"},
}


def _step_name(call: dict) -> str:
    """The dumped call's own step name: the first word of its first ``vsdd``
    command that is no flag or path -- ``survey``, ``spike``,
    ``checkpoint``."""
    for command in call.get("commands") or []:
        words = str(command).split()
        if "vsdd" not in words:
            continue
        rest = words[words.index("vsdd") + 1:]
        while rest and rest[0].startswith("-"):
            del rest[: 2 if rest[0] == "-C" else 1]
        if rest:
            return rest[0]
    return "step"


def _step_identity(call: dict) -> dict:
    """The dumped call's step identity and its record, as the store must
    hold it: found by workflow, subject, name and attempt, its status and
    summary compared by equality (WR-e2e-smoke-12)."""
    answer = call.get("result") or {}
    return {
        "step": {
            "workflow": "spike",
            "subject": "",
            "name": _step_name(call),
            "attempt": 1,
        },
        "status": str(answer.get("status", "done")),
        "summary": str(answer.get("summary", "")),
    }


def _replayed_call(dump: dict, call: dict) -> dict:
    """One dumped call, replayed as the world's own step call: the run the
    world opened, the call's agent, its answer as the step's record, its
    finding -- the ledger's registration -- when the answer carries one."""
    answer = call.get("result") or {}
    finding = answer.get("finding") or {}
    if not finding.get("ledger_id") and answer.get("ledger_id"):
        # the dump's spike call answers with the finding itself
        finding = dict(answer)
    return {"step": {
        "agent_type": str(call.get("agent_type") or "vsdd-factory:spike-runner"),
        "record": {
            "step": {
                "run": "{run}",
                "workflow": dump["result"]["workflow"],
                "subject": dump["result"]["subject"],
                "name": _step_name(call),
                "attempt": 1,
                "method": "",
            },
            "status": str(answer.get("status", "done")),
            "summary": str(answer.get("summary", "")),
            "head": "",
            "data": {},
            "finding": dict(finding),
        },
    }}


def _replayed_calls(dump: dict) -> list:
    """The dump, replayed: the run's opening, then every dumped call as the
    world's own step call."""
    return [_RUN_BEGIN] + [_replayed_call(dump, one) for one in dump["calls"]]


def subprocess_run(command, cwd: str) -> str:
    import subprocess

    done = subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=300)
    if done.returncode != 0:
        raise AssertionError(f"{' '.join(command)} failed: {done.stderr[:400]}")
    return done.stdout


def test_session_tools_disallowed_in_the_attempt(smoke_env, tmp_path, monkeypatch):
    """ORCH-314: the argv the smoke tier's scripted attempt records names the
    platform's session tools for refusal, the same pair the story tier's
    argv carries (held at the one builder, tests/unit/test_e2e_probe.py)."""
    from tests.e2e.probe import SESSION_TOOLS

    code, tier = run_tier(tmp_path, monkeypatch, runner.PROBES_DIR,
                          probes=("inert",), tier_dir=tmp_path / "tier-dis")
    assert code == 0
    smoke = read_json(tier / "smoke.json")
    for trial in smoke["probes"]["inert"]["tries"]:
        for leg in trial["legs"].values():
            command = read_json(Path(leg["run_dir"]) / "attempt-1" / "command.json")
            argv = command["argv"]
            assert argv[argv.index("--disallowedTools") + 1] == ",".join(SESSION_TOOLS)
