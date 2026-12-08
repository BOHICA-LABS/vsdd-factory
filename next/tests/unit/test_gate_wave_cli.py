"""The ``vsdd gate wave`` command (plan gate-wave.md 1.4, 3.1, 3.2; D2, D11):
shapes on every path, registration, the cached record, the route, refusals."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from tests.unit import gate_project, wave_project
from tests.unit.gate_project import STORY
from vsdd.cli import dispatch
from vsdd.gates import gate_wave, treejob

GOOD = gate_project.BLADE_FIXED
KEYS = dict(test=f"{sys.executable} tools/junit_runner.py",
            test_report="junit:build/junit.xml")

_FAILING = '''import unittest


class TestBroken(unittest.TestCase):
    def test_breaks(self):
        self.fail("no")
'''


def _ready(tmp_path, *, name="proj", delivered=True, test_cmd=None):
    ns = wave_project.make(tmp_path, [STORY], name=name)
    story_file = next((ns.root / ".factory" / "stories").glob(f"*/{STORY}.md"))
    story_file.write_text(story_file.read_text().replace("criticality: medium",
                                                         "criticality: high"))
    if delivered:
        wave_project.deliver(ns, STORY, {"tally/blade.py": GOOD})
    gate_project_set(ns, test_cmd)
    return ns


def gate_project_set(ns, test_cmd):
    wave_project.set_keys(ns.root, "commands", build="true", lint="true",
                          test_report="junit:build/junit.xml",
                          **({"test": test_cmd} if test_cmd else {}))


def _head(ns) -> str:
    return subprocess.run(["git", "rev-parse", "develop"], cwd=ns.root,
                          capture_output=True, text=True).stdout.strip()


def _base(ns) -> str:
    from vsdd.state.cycles import closure_read

    closure = closure_read(ns.root, ns.cycle, "story", STORY) or {}
    return (closure.get("delivery") or {}).get("base", "") or _head(ns)


def _work(ns, scenarios=None, **overrides):
    import time
    import types

    from vsdd.config import load
    from vsdd.gates.jobs import JobContext

    args = dict(wave=ns.wave, cycle=ns.cycle, run=ns.run, head=_head(ns),
                base=_base(ns), branch="develop", moved=[], **overrides)
    log = ns.root / ".factory" / "local" / "jobs" / "wave0000cliate0.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.touch()
    ctx = JobContext(
        root=ns.root, key="wave0000cliate0", args=args,
        config=load(ns.root / ".factory" / "factory.toml"),
        log=log, deadline=time.monotonic() + 3600.0, guard={"pgid": None},
        limit_seconds=3600,
    )
    schedule = types.ModuleType("vsdd.gates.schedule")
    schedule.wave_scenarios = lambda *a, **k: list(scenarios or [])
    schedule.move_stories = lambda *a, **k: "W-02"
    saved = sys.modules.get("vsdd.gates.schedule")
    sys.modules["vsdd.gates.schedule"] = schedule
    try:
        return gate_wave.work(ctx)
    finally:
        if saved is not None:
            sys.modules["vsdd.gates.schedule"] = saved
        else:
            sys.modules.pop("vsdd.gates.schedule", None)


def test_registers():
    commands = dispatch.commands()
    assert ("gate", "wave") in commands
    command = commands[("gate", "wave")]
    assert command.needs == "mounted"
    assert command.output == "wave-gate-data"
    assert dict(command.failure) == {"gate": "wave"}
    # a fresh interpreter: the registry finds the wave gate through the
    # gate_evidence loader alone
    py = str(Path(gate_wave.__file__).resolve().parents[2])
    done = subprocess.run(
        [sys.executable, "-B", "-c",
         "import sys; sys.path.insert(0, %r);" % py +
         "from vsdd.state.gate_evidence import registered_gate;"
         "fn = registered_gate('wave');"
         "print('registered' if fn is not None else 'missing')"],
        capture_output=True, text=True, timeout=60)
    assert "registered" in done.stdout, done.stderr


def test_paths_against_the_schema():
    """3.2: every path carries the 23 keys, empty where it names nothing."""
    from vsdd.schema import validate
    from vsdd.state.store import _registry, schema_of

    registry = _registry()
    schema = schema_of("wave-gate-data")
    empty = gate_wave.result("W-01")
    assert len(empty) == 23
    for fields in (
        {"ok": False, "passed": False, "error": "e", "failures": ["e"]},  # B
        {"ok": True, "passed": False, "pending": ["S-9.01"], "error": "e",
         "failures": ["e"], "metrics": {"moved": []}},  # C
        {"ok": True, "passed": True, "sha": "a" * 40, "metrics": {"round": 1}},  # E
        {"ok": True, "passed": False, "sha": "a" * 40, "findings": [],
         "fix_units": [], "error": "e", "failures": ["e"]},  # G
        {"ok": False, "passed": False, "sha": "a" * 40, "error": "e",
         "failures": ["e"]},  # H
    ):
        built = gate_wave.result("W-01", **fields)
        problems = validate(built, schema, registry)
        assert not problems, (fields, problems)
        assert built["gate"] == "wave"
    # D is the pending object alone
    assert set(gate_wave.result("W-01", state="pending", ok=True, retry="again")
               .keys()) >= {"ok", "state", "retry"} | set(empty.keys())


def test_pass_pending_then_result(tmp_path):
    """Rows 1 and 2: the first call starts the job and answers pending; the
    same command again answers the final result."""
    ns = _ready(tmp_path)
    from tests.unit import story_ready

    # A run command carries a fresh marker per call (the fence's form F2).
    env = {"HOME": str(tmp_path), "VSDD_CALLER": story_ready.write_caller(ns.root)}

    def run(*extra):
        import io

        o, e = io.StringIO(), io.StringIO()
        code = dispatch.main(["-C", str(ns.root), "gate", "wave", "--wave", ns.wave,
                              "--run", ns.run, "--json", *extra], stdout=o, stderr=e,
                             stdin_tty=True, environ=env)
        return code, (json.loads(o.getvalue()) if o.getvalue() else {}), e.getvalue()

    import types

    schedule = types.ModuleType("vsdd.gates.schedule")
    schedule.wave_scenarios = lambda *a, **k: []
    schedule.move_stories = lambda *a, **k: "W-02"
    import sys

    saved = sys.modules.get("vsdd.gates.schedule")
    sys.modules["vsdd.gates.schedule"] = schedule
    try:
        code, first, err = run("--wait", "0")
        if code == 2:
            pytest.fail(err)
        assert first.get("state") == "pending" and first["ok"] is True
        assert "gate wave" in first["retry"]
        assert code == 0
        # the same command again: the final object, whatever the worker answered
        deadline = __import__("time").monotonic() + 120
        final = {}
        while __import__("time").monotonic() < deadline:
            code, final, err = run("--wait", "20")
            if final.get("state") != "pending":
                break
            __import__("time").sleep(2)
        assert final and final.get("state") != "pending"
        assert set(final.keys()) >= set(_required_keys())
        assert code == 0 and final["passed"] is True, final
    finally:
        if saved is not None:
            sys.modules["vsdd.gates.schedule"] = saved
        else:
            sys.modules.pop("vsdd.gates.schedule", None)


def _required_keys():
    from vsdd.state.store import schema_of

    return schema_of("wave-gate-data")["required"]


def _measured_with_stub(tmp_path, ns, *, run=None):
    """A measure in this process, the schedule stood in, so the command can
    draw the rotation of a served record (D1)."""
    import types

    schedule = types.ModuleType("vsdd.gates.schedule")
    schedule.wave_scenarios = lambda *a, **k: []
    schedule.move_stories = lambda *a, **k: "W-02"
    import sys

    saved = sys.modules.get("vsdd.gates.schedule")
    sys.modules["vsdd.gates.schedule"] = schedule
    try:
        return gate_wave.measure(ns.root, ns.wave, run or ns.run)
    finally:
        if saved is not None:
            sys.modules["vsdd.gates.schedule"] = saved
        else:
            sys.modules.pop("vsdd.gates.schedule", None)


def test_cached_record_is_served(tmp_path):
    """Row 3 (D2): a passing record at the head whose table is today's is
    served without measuring again."""
    ns = _ready(tmp_path)
    output = _work(ns)  # measure once in process, with the stand-ins
    assert output["passed"] is True, output["failures"]
    result = _measured_with_stub(tmp_path, ns)
    assert result["passed"] is True and result["metrics"]["cached"] is True, result.get("error")
    assert result["sha"] == output["sha"]
    assert result["evidence"] == output["evidence"]


def test_cached_table_changed_measures_again(tmp_path):
    ns = _ready(tmp_path)
    _work(ns)
    record = json.loads(
        (ns.root / ".factory" / "local" / "evidence" / ns.wave / f"wave.{_head(ns)[:12]}.json"
         ).read_text())
    record["table"] = ["suite", "lint", "build", "mutation"]
    (ns.root / ".factory" / "local" / "evidence" / ns.wave / f"wave.{_head(ns)[:12]}.json"
     ).write_text(json.dumps(record))
    result = _measured_with_stub(tmp_path, ns)
    assert result.get("metrics", {}).get("cached") is not True or result.get("state") == "pending"


def _age_locks(ns) -> None:
    """Make the survey's lock entries stale, so the route reads past them."""
    from datetime import datetime, timedelta, timezone
    from vsdd.state.locks import _write_entries, lock_entries

    old = (datetime.now(timezone.utc) - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    aged = []
    for entry in lock_entries(ns.root):
        entry["taken"] = old
        entry["seen"] = old
        aged.append(entry)
    _write_entries(ns.root, aged)


def test_route_after_gate(tmp_path):
    """S3B-survey-1: with the gate round written, the route answers ``wave``
    while the closure is open, and the guard once it is closed."""
    ns = _ready(tmp_path)
    _work(ns)
    from vsdd.state import route
    from vsdd.state.cycles import closure_update

    _age_locks(ns)
    answer = route.next_step(ns.root)
    assert answer["kind"] == "workflow" and answer["command"] == "wave"

    def close(record):
        record["state"] = "closed"

    closure_update(ns.root, ns.cycle, "wave", ns.wave, close)
    answer = route.next_step(ns.root)
    assert not (answer.get("kind") == "workflow" and answer.get("command") == "wave")


def test_wave_and_run_refusals(tmp_path):
    ns = _ready(tmp_path)
    for unsafe in ("../x", "W 1", "W-9"):
        code, result, err = gate_project.run_gate(
            ns.root, "gate", "wave", "--wave", unsafe, "--run", ns.run,
            env=None)
        assert code == 1 and result["ok"] is False, unsafe
    code, result, _err = gate_project.run_gate(
        ns.root, "gate", "wave", "--wave", "W-05", "--run", ns.run,
        env=None)
    assert code == 1 and "places no wave" in result["error"]
    # a closed wave refuses too
    from vsdd.state.cycles import closure_update

    def close(record):
        record["state"] = "closed"

    closure_update(ns.root, ns.cycle, "wave", ns.wave, close)
    code, result, _err = gate_project.run_gate(
        ns.root, "gate", "wave", "--wave", ns.wave, "--run", ns.run,
        env=None)
    assert code == 1 and "closed" in result["error"]
    # an unknown run, an ended run
    code, result, _err = gate_project.run_gate(
        ns.root, "gate", "wave", "--wave", ns.wave, "--run", "r-nope",
        env=None)
    assert code == 1 and result["ok"] is False
    # an ended run is refused like an unknown one (WR-gate-wave-14, 3)
    from vsdd.state.runs import run_end

    run_end(ns.root, ns.run)
    code, result, _err = gate_project.run_gate(
        ns.root, "gate", "wave", "--wave", ns.wave, "--run", ns.run,
        env=None)
    assert code == 1 and result["ok"] is False
    assert "ended" in result["error"], result


def test_cached_keeps_skipped_reasons(tmp_path):
    """WR-gate-wave-17: path F reports a skipped row's own reason — 'not
    built yet' is only for a design name with no row at all."""
    ns = _ready(tmp_path)
    wave_project.set_keys(ns.root, "commands", build="", lint="")
    output = _work(ns)  # only the suite is due: the gate passes
    assert output["passed"] is True, output["failures"]
    assert output["metrics"]["skipped"]["build"] == "commands.build is not configured"
    assert output["metrics"]["skipped"]["lint"] == "commands.lint is not configured"
    result = _measured_with_stub(tmp_path, ns)  # path F: the served record
    assert result["passed"] is True and result["metrics"]["cached"] is True
    # the rows are built, so the record carries their own reasons, and
    # flags off is its own reason (WB-wave-checks-6, WR-wave-checks-9)
    from vsdd.flags import tree_checks as TC

    assert result["metrics"]["skipped"] == {
        "build": "commands.build is not configured",
        "lint": "commands.lint is not configured",
        "mutation": "commands.mutation is not configured",
        "fidelity": "commands.fidelity is not configured",
        "ui": "no story of the wave has ui",
        "flags": TC.NOT_ON["off"],
    }


def test_usage_refusals(tmp_path):
    ns = _ready(tmp_path, delivered=False)
    # no --only: the syntax gives none (D11, row 9); --repo is the hub's,
    # and in a single project the gate itself refuses it (M1)
    import io

    o, e = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(ns.root), "gate", "wave", "--wave", ns.wave,
                          "--run", ns.run, "--only", "suite", "--json"],
                         stdout=o, stderr=e, stdin_tty=True, environ={"HOME": str(tmp_path)})
    assert code == 2
    o.seek(0)
    payload = json.loads(o.getvalue())
    assert payload["ok"] is False and payload["gate"] == "wave" and payload["error"]
    # the --repo call carries a caller's key (widen-hub-gates-r3), so the
    # parser passes it and the script-origin door lets it through: what the
    # test holds is the wave gate's own refusal of a single project's
    # --repo, measured through the dispatcher (exit 2 and its sentence) —
    # neither the parser's usage error nor an origin refusal stands in for it
    from tests.unit import story_ready

    env = {"HOME": str(tmp_path), "VSDD_CALLER": story_ready.write_caller(ns.root)}
    o, e = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(ns.root), "gate", "wave", "--wave", ns.wave,
                          "--run", ns.run, "--repo", "x", "--json"],
                         stdout=o, stderr=e, stdin_tty=True, environ=env)
    assert code == 2
    payload = json.loads(o.getvalue())
    assert payload["ok"] is False and payload["gate"] == "wave"
    assert payload["error"].startswith("--repo ")
    assert "this project is not a hub" in payload["error"]

    def _origin_refusals(root):
        for path in root.rglob("*.jsonl"):
            try:
                lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            for line in lines:
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if isinstance(event, dict) and event.get("type") == "origin.refused":
                    yield path

    # the keyed call meets no door: the project holds no origin.refused
    # event (the same walk the teardown guard reads)
    assert not list(_origin_refusals(tmp_path))


def test_bad_config_and_no_test_command(tmp_path):
    ns = _ready(tmp_path)
    (ns.root / ".factory" / "factory.toml").write_text("[commands\nbroken")
    code, result, _err = gate_project.run_gate(ns.root, "gate", "wave", "--wave", ns.wave,
                                               "--run", ns.run, env=None)
    assert code == 2
    assert "the configuration could not be loaded" in result["error"]

    ns2 = _ready(tmp_path / "two", name="two", delivered=False)
    wave_project.set_keys(ns2.root, "commands", test="")
    code, result, _err = gate_project.run_gate(ns2.root, "gate", "wave", "--wave", ns2.wave,
                                               "--run", ns2.run,
                                               env=None)
    # the green gate's line on path B (5.1 a): exit 1, not a usage error
    assert code == 1 and result["ok"] is False
    assert result["subject"] == ns2.wave
    assert "commands.test is not configured" in result["error"]


def test_cached_refuses_loud_without_the_schedule(tmp_path, monkeypatch):
    """Path F refuses like path E when the sample cannot be drawn (5.1 d):
    a served record is not served mute."""
    import types

    ns = _ready(tmp_path)
    _work(ns)  # a passing record at the head
    schedule = types.ModuleType("vsdd.gates.schedule")

    def refusing(*a, **k):
        raise RuntimeError("stood-in and broken")

    schedule.wave_scenarios = refusing
    schedule.move_stories = refusing
    monkeypatch.setitem(sys.modules, "vsdd.gates.schedule", schedule)
    result = gate_wave.measure(ns.root, ns.wave, ns.run)
    assert result["ok"] is False
    assert "the schedule is not built" in result["error"]


def test_paths_subject_and_exit_codes(tmp_path):
    """3.2 B holds the subject: every not-attempted answer names the wave."""
    ns = _ready(tmp_path)
    code, result, _err = gate_project.run_gate(
        ns.root, "gate", "wave", "--wave", ns.wave, "--run", "r-nope",
        env=None)
    assert code == 1 and result["ok"] is False
    assert result["subject"] == ns.wave, result
    code, result, _err = gate_project.run_gate(
        ns.root, "gate", "wave", "--wave", "W-07", "--run", ns.run,
        env=None)
    assert code == 1 and result["subject"] == "W-07", result


def test_gatelib_exposes_base_cases():
    """The wave's reference is the green gate's base-case runner; gatelib
    exposes it publicly (finding WR-gate-wave-F1-1)."""
    from vsdd.gates import gatelib

    assert hasattr(gatelib, "base_cases")


def test_hub_refused(tmp_path):
    ns = _ready(tmp_path)
    wave_project.set_keys(ns.root, "project", layout="hub")
    code, result, _err = gate_project.run_gate(ns.root, "gate", "wave", "--wave", ns.wave,
                                               "--run", ns.run, env=None)
    assert code == 2
    assert "hub" in result["error"]


def test_no_target_and_base_refusals(tmp_path):
    ns = _ready(tmp_path)
    wave_project.set_keys(ns.root, "branches", integration="no-such-branch")
    code, result, _err = gate_project.run_gate(ns.root, "gate", "wave", "--wave", ns.wave,
                                               "--run", ns.run, env=None)
    assert code == 1 and result["ok"] is False, result
    ns2 = _ready(tmp_path / "two", name="two")
    from vsdd.state.cycles import closure_update

    # an orphan commit: no relation to the integration head
    empty_tree = subprocess.run(["git", "mktree"], cwd=ns2.root, capture_output=True,
                                text=True, input="").stdout.strip()
    orphan = subprocess.run(["git", "commit-tree", empty_tree, "-m", "orphan"],
                            cwd=ns2.root, capture_output=True, text=True).stdout.strip()

    def stored(record):
        record.setdefault("delivery", {})["base"] = orphan

    closure_update(ns2.root, ns2.cycle, "wave", ns2.wave, stored)
    code, result, _err = gate_project.run_gate(ns2.root, "gate", "wave", "--wave", ns2.wave,
                                               "--run", ns2.run, env=None)
    assert code == 1 and "not a descendant" in result["error"], result
    assert orphan[:12] in result["error"] and _head(ns2)[:12] in result["error"]


def test_bad_row_refuses_loud(tmp_path, monkeypatch):
    """5.1 h: a row that does not load is path H through the command, raised
    at measure time and never an import error of the command module."""
    ns = _ready(tmp_path)

    def broken_table():
        raise treejob.TreeJobError(
            "check suite cannot be loaded: no module named vsdd.gates.ghosts")

    monkeypatch.setattr(gate_wave, "_table", broken_table)
    result = gate_wave.measure(ns.root, ns.wave, ns.run)
    assert result["ok"] is False and result["passed"] is False
    assert "check suite cannot be loaded" in result["error"], result["error"]
    assert result["subject"] == ns.wave
    # the command module is importable and registered all the same
    assert ("gate", "wave") in dispatch.commands()
    # CHECKS is the rows, not a loaded table (the break is loading at import)
    assert all(isinstance(one, tuple) for one in gate_wave.CHECKS)
    assert all(isinstance(field, str) for row in gate_wave.CHECKS for field in row)


def test_ended_run_at_a_hub_answers_the_run_sentence(tmp_path):
    """ORCH-1294: the gate asked on an ended run at a hub answers the run's
    own sentence with exit 1, nothing attempted, with and without
    --settle, at the hub level and at a member — never the dispatcher's
    internal error."""
    from tests.unit import hub_project, story_ready
    from vsdd.state.runs import run_end

    hub = hub_project.make_hub(tmp_path / "hub")
    run = hub_project.admitted_story(hub, tmp_path)
    run_end(hub, run)

    def play(label, *extra):
        import io

        o, e = io.StringIO(), io.StringIO()
        env = {"HOME": str(tmp_path), "VSDD_CALLER": story_ready.write_caller(hub)}
        code = dispatch.main(["-C", str(hub), "gate", "wave", "--wave", "w1",
                              "--run", run, "--json", *extra],
                             stdout=o, stderr=e, stdin_tty=True, environ=env)
        answer = json.loads(o.getvalue().strip()) if o.getvalue().strip() else {}
        assert answer, (label, e.getvalue())
        return code, answer, e.getvalue()

    for extra in ([], ["--settle"]):
        code, answer, err = play(" ".join(extra) or "plain", *extra)
        assert code == 1, (code, answer, err)
        assert answer["ok"] is False
        assert answer["subject"] == "w1"
        assert answer["error"].startswith("the run cannot be used: "), answer["error"]
        assert "ended" in answer["error"]
        assert "internal error" not in answer["error"], answer["error"]

    # the member's own road (its part named with --repo) answers the same
    # sentence through the run's reading
    code, answer, err = play("--repo api", "--repo", "api")
    assert code == 1 and answer["ok"] is False, (code, answer, err)
    assert answer["error"].startswith("the run cannot be used: "), answer["error"]
