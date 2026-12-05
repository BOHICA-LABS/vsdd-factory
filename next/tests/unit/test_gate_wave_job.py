"""The wave gate's worker and its rounds (plan gate-wave.md 3.5, 5.1, 5.2;
D4, D7, D12): work in process, the record and the round, the seams with
``story deliver`` and the baseline stand-in."""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from tests.unit import gate_project, wave_project
from tests.unit.gate_project import STORY
from vsdd.gates import gate_wave, treejob

KEYS = dict(test=f"{sys.executable} tools/junit_runner.py",
            test_report="junit:build/junit.xml")

FAILING_TEST = '''import unittest


class TestBroken(unittest.TestCase):
    def test_breaks(self):
        self.fail("the wave must see this")
'''

GOOD_SOURCE = gate_project.BLADE_FIXED


def _set_commands(root, **keys):
    wave_project.set_keys(root, "commands", **keys)


def delivered(tmp_path, *, name="proj", failing=None, criticality=None,
              security=False, ui=False, test_cmd=None):
    """A project whose only story is delivered and whose commands are set:
    ready for ``work``."""
    ns = wave_project.make(tmp_path, [STORY], name=name)
    files = {"tally/blade.py": GOOD_SOURCE}
    if failing:
        files["tests/test_broken.py"] = failing
    _edit_frontmatter(ns, criticality=criticality, security=security, ui=ui)
    wave_project.deliver(ns, STORY, files)
    _set_commands(ns.root, build="true", lint="true", test_report="junit:build/junit.xml",
                  **({"test": test_cmd} if test_cmd else {}))
    return ns


def _edit_frontmatter(ns, *, criticality=None, security=False, ui=False):
    path = next((ns.root / ".factory" / "stories").glob(f"*/{STORY}.md"))
    text = path.read_text()
    if criticality:
        text = text.replace("criticality: medium", f"criticality: {criticality}")
    if security:
        text = text.replace("criticality:", "security: true\ncriticality:")
    if ui:
        text = text.replace("criticality:", "ui: true\ncriticality:")
    path.write_text(text)


def _head(root) -> str:
    done = subprocess.run(["git", "rev-parse", "develop"], cwd=root,
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def _base(ns) -> str:
    from vsdd.state.cycles import closure_read

    closure = closure_read(ns.root, ns.cycle, "story", STORY) or {}
    return (closure.get("delivery") or {}).get("base", "") or _head(ns.root)


def _work(ns, *, scenarios=None, **overrides):
    """``gate_wave.work`` in process. N1 is stood in (P4): the wave's
    scenarios are the ``scenarios`` list, empty unless given."""
    import types

    schedule = types.ModuleType("vsdd.gates.schedule")
    schedule.move_stories = lambda root, cycle, wave, stories: (_ for _ in ()).throw(
        AssertionError("move_stories is not expected here"))
    schedule.wave_scenarios = lambda root, cycle, wave: list(scenarios or [])
    import sys

    monkey_saved = sys.modules.get("vsdd.gates.schedule")
    sys.modules["vsdd.gates.schedule"] = schedule
    try:
        args = dict(wave=ns.wave, cycle=ns.cycle, head=_head(ns.root),
                    base=_base(ns), branch="develop", moved=[], **overrides)
        args.setdefault("run", ns.run)
        ctx = wave_project.job_context(ns.root, **args)
        return gate_wave.work(ctx), ctx
    finally:
        if monkey_saved is not None:
            sys.modules["vsdd.gates.schedule"] = monkey_saved
        else:
            sys.modules.pop("vsdd.gates.schedule", None)


def test_pass_records_everything(tmp_path):
    ns = delivered(tmp_path)
    output, _ctx = _work(ns)
    assert output["ok"] is True and output["passed"] is True, output["failures"]
    for key in ("sha", "evidence", "diff_patch", "test_output", "worktree", "base",
                "flaky", "stories", "needs", "holdout_batches", "holdout", "metrics"):
        assert key in output and output[key] is not None, key
    assert output["worktree"] == str(ns.root / ".worktrees" / "_integration")
    record = json.loads(Path(output["evidence"]).read_text())
    assert record["gate"] == "wave" and record["passed"] is True
    assert record["table"] == [name for name, _row in gate_wave.CHECKS]
    assert Path(record["diff_patch"]).is_file()
    assert Path(output["test_output"]).is_file()
    assert Path(output["evidence"]).with_suffix(".xml").is_file()
    checks = record["checks"]
    assert checks["suite"]["passed"] is True
    assert checks["build"]["passed"] is True
    assert output["metrics"]["checks"] == checks
    built = set(checks) | set(output["metrics"]["skipped"])
    from vsdd.flags import tree_checks as TC

    assert output["metrics"]["skipped"] == {
        "mutation": "commands.mutation is not configured",
        "fidelity": "commands.fidelity is not configured",
        "ui": "no story of the wave has ui",
        "flags": TC.NOT_ON["off"],
    }
    assert set(gate_wave.DESIGN_CHECKS) - built == set()
    assert output["metrics"]["round"] == 1
    from vsdd.state.cycles import closure_read

    closure = closure_read(ns.root, ns.cycle, "wave", ns.wave)
    entry = closure["stages"]["gate-r1"]
    assert entry["state"] == "done" and entry["sha"] == output["sha"]
    assert entry["run"] == ns.run and entry["round"] == 1
    assert (closure.get("delivery") or {}).get("base", "") == _base(ns)
    assert output["holdout_batches"] == []
    assert output["holdout"]["contracts"] == {}


def test_failing_gate_names_failing_checks(tmp_path):
    ns = delivered(tmp_path, failing=FAILING_TEST)
    output, _ctx = _work(ns)
    assert output["ok"] is True and output["passed"] is False
    assert any("failed: " in one for one in output["failures"])
    assert output["error"] == output["failures"][0]
    assert len(output["findings"]) >= 1  # D7: one finding per failing check
    for finding in output["findings"]:
        assert (ns.root / finding["location"]["path"]).exists()
    record = json.loads(Path(output["evidence"]).read_text())
    assert record["passed"] is False and record["failed"] == output["failures"]
    closure = json.loads(
        (ns.root / ".factory" / "cycles" / ns.cycle / "units" / f"wave.{ns.wave}.json"
         ).read_text())
    entry = closure["stages"]["gate-r1"]
    assert entry["state"] == "failed" and entry["findings"]


def test_rounds_and_review_rounds(tmp_path):
    ns = delivered(tmp_path)
    first, _ = _work(ns)
    _work(ns)  # the same head measured twice: one entry
    from vsdd.state.cycles import closure_read

    closure = closure_read(ns.root, ns.cycle, "wave", ns.wave)
    assert list(closure["stages"]) == ["gate-r1"]
    # a new head: the next entry, the run's round one more
    wave_project.deliver(ns, STORY, {"tally/blade2.py": GOOD_SOURCE}, message="more")
    third, _ = _work(ns)
    closure = closure_read(ns.root, ns.cycle, "wave", ns.wave)
    assert sorted(closure["stages"]) == ["gate-r1", "gate-r2"]
    assert closure["stages"]["gate-r2"]["sha"] == third["sha"]
    assert closure["stages"]["gate-r2"]["round"] == 2  # the run's second round
    # another run at that head: its own entry, round 1
    fourth, _ = _work(ns, run="r-two")
    closure = closure_read(ns.root, ns.cycle, "wave", ns.wave)
    assert sorted(closure["stages"]) == ["gate-r1", "gate-r2", "gate-r3"]
    assert closure["stages"]["gate-r3"]["round"] == 1
    assert closure["stages"]["gate-r3"]["run"] == "r-two"
    rounds = gate_wave.review_rounds(ns.root, ns.wave)
    assert [one["round"] for one in rounds] == [1, 2, 1]
    assert [one["sha"] for one in rounds][0] == first["sha"]
    assert rounds[0]["passed"] is True and rounds[1]["passed"] is True
    assert rounds[0]["needs"] == {"security": False, "ui": False}
    assert rounds[0]["batches"] == 0 and rounds[0]["holdout"]["seed"]


def test_review_rounds_cuts_findings(tmp_path):
    ns = delivered(tmp_path, failing=FAILING_TEST)
    _work(ns)
    rounds = gate_wave.review_rounds(ns.root, ns.wave)
    assert rounds and rounds[0]["passed"] is False
    stored = rounds[0]["findings"]
    assert 0 < len(stored) <= gate_wave.ROUND_FINDINGS
    for one in stored:
        assert len(one["title"]) <= 80
        # ORCH-38: the cut keeps what the judge reads — the repro, to 512
        # characters — and empties only what it does not read (observed).
        assert 0 < len(one["repro"]) <= gate_wave.REPRO_KEPT
        assert one["observed"] == ""
        assert "path" in one["location"]


def test_kill_between_record_and_round(tmp_path, monkeypatch):
    ns = delivered(tmp_path)
    calls = {"n": 0}

    def once(mark):
        calls["n"] += 1
        if calls["n"] == 1:
            raise KeyboardInterrupt  # the worker dies with the record written

    monkeypatch.setattr(gate_wave, "_point", once)
    with pytest.raises(KeyboardInterrupt):
        _work(ns)
    monkeypatch.undo()
    from vsdd.state.cycles import closure_read

    closure = closure_read(ns.root, ns.cycle, "wave", ns.wave) or {}
    assert not [k for k in closure.get("stages", {}) if k.startswith("gate-r")]
    output, _ = _work(ns)  # measured again: the record replaced, the round written
    assert output["passed"] is True
    closure = closure_read(ns.root, ns.cycle, "wave", ns.wave)
    assert closure["stages"]["gate-r1"]["state"] == "done"


def test_lock_busy(tmp_path):
    ns = delivered(tmp_path)
    import threading

    from vsdd.delivery.local import LOCK
    from vsdd.state.store import locked

    holding = threading.Event()
    release = threading.Event()

    def hold():
        with locked(ns.root, LOCK):  # the lock is re-entrant per thread only
            holding.set()
            release.wait(20)

    thread = threading.Thread(target=hold)
    thread.start()
    holding.wait(5)
    try:
        ctx = wave_project.job_context(
            ns.root, wave=ns.wave, cycle=ns.cycle, run=ns.run, head=_head(ns.root),
            base=_base(ns), branch="develop", moved=[])
        ctx._deadline = time.monotonic() + 1.0  # do not wait: refuse
        output = gate_wave.work(ctx)
    finally:
        release.set()
        thread.join(5)
    assert output["ok"] is False
    assert "a delivery holds .worktrees/_integration" in output["error"]
    assert "run the same command again" in output["error"]


def test_integration_not_ours(tmp_path):
    """A plain directory in the way: the remedy is the one that works for a
    plain directory (3.6), and the test runs it."""
    ns = delivered(tmp_path)
    integration = ns.root / ".worktrees" / "_integration"
    integration.mkdir(parents=True, exist_ok=True)
    (integration / "stray.txt").write_text("x")
    output, _ = _work(ns)
    assert "not the tool's worktree" in output["error"]
    # a plain directory: moved out of .worktrees/, not git-removed
    assert "moves it out of .worktrees/" in output["error"]
    assert (integration / "stray.txt").exists()  # 5.3: the person removes it
    remedy_target = tmp_path / "moved"  # the remedy as written: out of .worktrees/
    integration.rename(remedy_target)
    output, _ = _work(ns)
    assert output["passed"] is True, output["failures"]
    assert (remedy_target / "stray.txt").exists()  # the person's files survive


def test_integration_on_a_branch_is_refused(tmp_path):
    ns = delivered(tmp_path)
    integration = ns.root / ".worktrees" / "_integration"
    subprocess.run(["git", "worktree", "add", str(integration), "-b", "hand-made",
                    "develop"], cwd=ns.root, capture_output=True, text=True)
    output, _ = _work(ns)
    assert "not the tool's worktree (a worktree on branch refs/heads/hand-made" in output["error"]
    # a worktree on a branch: the git removal is the remedy, and it works
    assert "git worktree remove --force .worktrees/_integration" in output["error"]
    subprocess.run(["git", "worktree", "remove", "--force", ".worktrees/_integration"],
                   cwd=ns.root, capture_output=True, text=True)
    assert not integration.exists()
    output, _ = _work(ns)
    assert output["passed"] is True, output["failures"]


def test_stale_report_is_deleted_not_read(tmp_path):
    """F2: the suite deletes the old report before it runs — a second
    measurement whose command writes no report is not rescued by the first
    measurement's report."""
    ns = delivered(tmp_path)
    first, _ = _work(ns)
    assert first["passed"] is True
    wave_project.set_keys(ns.root, "commands", test="true")
    output, _ = _work(ns)
    assert output["passed"] is False
    assert any("wrote no JUnit report" in one for one in output["failures"])


def test_no_report_when_command_writes_nothing(tmp_path):
    ns = delivered(tmp_path, test_cmd="mkdir -p build")
    output, _ = _work(ns)
    assert output["passed"] is False
    assert any("wrote no JUnit report" in one for one in output["failures"])


def test_baseline_not_built_line(tmp_path, monkeypatch):
    ns = delivered(tmp_path)
    import vsdd.gates
    from vsdd.state.cycles import cycle_read, cycle_write

    record = cycle_read(ns.root, ns.cycle)
    record["baseline"] = "led"
    cycle_write(ns.root, record)
    # The provider is stood out on both roads (the review's finding 21
    # part 1): the real module is on this tree, so the package attribute goes
    # and an import blocker stands in sys.modules.
    monkeypatch.delattr(vsdd.gates, "baseline", raising=False)
    monkeypatch.setitem(sys.modules, "vsdd.gates.baseline", None)
    output, _ = _work(ns)  # N2 absent in this tree: the green gate's line
    assert output["passed"] is False  # loud: a named comparison that is absent
    assert any(
        "the cycle has a baseline, and the comparison is not built" in one
        for one in output["failures"])
    assert output["metrics"]["baseline"] == "not applied"


def test_baseline_stand_in(tmp_path, monkeypatch):
    """P3's terms through N2's stand-in: an inherited failure passes, a new
    one fails, ``flaky`` is the result's, ``BaselineError`` is strict."""
    ns = delivered(tmp_path, failing=FAILING_TEST)
    from vsdd.state.cycles import cycle_read, cycle_write

    record = cycle_read(ns.root, ns.cycle)
    record["baseline"] = "led"
    cycle_write(ns.root, record)
    broken = "tests/test_broken.py::TestBroken::test_breaks"

    def inherited(part, first, second=None, *, reference=None, own=frozenset()):
        return wave_project.Verdict(inherited=[broken], flaky=[])

    wave_project.baseline_stub(monkeypatch, judge_tests=inherited)
    output, _ = _work(ns)
    assert output["passed"] is True, output["failures"]
    assert output["metrics"]["baseline"] == "applied"

    monkeypatch.undo()

    def strict(part, first, second=None, *, reference=None, own=frozenset()):
        import vsdd.gates.baseline as stub

        raise stub.BaselineError("led is broken")

    wave_project.baseline_stub(monkeypatch, judge_tests=strict)
    output, _ = _work(ns)
    assert output["passed"] is False  # BaselineError is strict, never ignored
    assert "baseline_error" in output["metrics"]["checks"]["suite"]


def test_needs_examples(tmp_path):
    ns = delivered(tmp_path)
    output, _ = _work(ns)
    assert output["needs"] == {"security": False, "ui": False}

    for name, kwargs, want in (
        ("high", dict(criticality="high"), {"security": True, "ui": False}),
        ("sec", dict(security=True), {"security": True, "ui": False}),
        ("ui", dict(ui=True), {"security": False, "ui": True}),
    ):
        one = wave_project.make(tmp_path / name, [STORY], name=name)
        _edit_frontmatter(one, **kwargs)
        wave_project.deliver(one, STORY, {"tally/blade.py": GOOD_SOURCE})
        _set_commands(one.root, build="true", lint="true", **KEYS)
        answer, _ = _work(one)
        assert answer["needs"] == want, name


def test_after_real_delivery(tmp_path):
    """The seam with ``story deliver``: a story the real command delivered is
    a member of the wave the gate measures. The story's own gates run first,
    because ``deliver`` refuses a story without them: the story carries a new
    test that is red at the story head, and the delivered state passes. A
    refusal is a failure, never a skip."""
    ns = wave_project.make(tmp_path, [STORY])
    red_test = (
        "import tally.blade\n\n\ndef test_the_behaviour():\n"
        "    assert tally.blade.sharpen(3) == 4\n"
    )
    # The red source differs in length from gate_project.BLADE_FIXED (this
    # one 109 bytes, that 105): two sources of one length, both gate runs
    # inside one second, let Python trust the bytecode the red gate's test
    # run wrote and the green gate then runs the old behaviour — so the
    # lengths never agree, whatever the environment (CI-9).
    unbuilt = '"""The story\'s source: the behaviour, not yet written."""\n\n\ndef sharpen(teeth: int) -> int:\n    return teeth\n'
    gate_project.commit_story(
        ns.root,
        {"tally/blade.py": unbuilt, "tests/test_blade.py": red_test},
        "the story's work, test red at the story head")
    import io

    from vsdd.cli import dispatch

    key = wave_project.gate_project.write_caller(ns.root, gate_project.IMPLEMENTER)
    env = {"HOME": str(tmp_path), "VSDD_CALLER": key}

    def run(*words):
        out, err = io.StringIO(), io.StringIO()
        code = dispatch.main(
            ["-C", str(ns.root), *words, "--json"], stdout=out, stderr=err,
            stdin_tty=True, environ=env)
        import json as _json

        payload = _json.loads(out.getvalue()) if out.getvalue().strip() else {}
        return code, payload, err.getvalue()

    for gate in ("red",):
        code, payload, err = run("gate", gate, "--story", STORY, "--run", ns.run)
        if code != 0:
            pytest.fail(f"gate {gate} refused here: {payload or err}")
    # the behaviour is written on the story branch; the frozen test passes
    gate_project.commit_story(ns.root, {"tally/blade.py": GOOD_SOURCE}, "the behaviour")
    for gate in ("green",):
        code, payload, err = run("gate", gate, "--story", STORY, "--run", ns.run)
        if code != 0:
            pytest.fail(f"gate {gate} refused here: {payload or err}")
    # the reviewer's converged verdict, stored by the real write path at the
    # story head the green gate measured
    from vsdd.state.cycles import closure_update
    from vsdd.state.store import git as run_git

    story_head = run_git(ns.root / ".worktrees" / STORY, "rev-parse", "HEAD").strip()

    def reviewed(record: dict) -> None:
        record["verdict"] = {"outcome": "converged", "head": story_head, "reason": "clean"}

    closure_update(ns.root, ns.cycle, "story", STORY, reviewed)
    code, _payload, err = run("story", "deliver", "--story", STORY, "--run", ns.run)
    if code != 0:
        pytest.fail(f"story deliver refused here: {err} {payload}")
    # the delivery merged the story branch: fixed source and the red test,
    # so the wave's suite passes
    _set_commands(ns.root, build="true", lint="true", **KEYS)
    output, _ = _work(ns)
    assert output["passed"] is True, output["failures"]
    assert [one["id"] for one in output["stories"]] == [STORY]


def test_kill_mid_measure_is_bounded(tmp_path):
    """A worker killed while its lane commands run is restarted by the next
    call, and the whole run stays inside its bound (5.2). The gate fails (a
    delivered failing test) because the pass path needs the schedule unit,
    which is another unit's file. Two lanes run: the shared one and the
    wave-checks' mutation row in its own tree (WR-gate-wave-C2-2) — the next
    attach kills both command groups, removes the key's ``_tmp-*`` trees,
    forces ``.worktrees/_integration`` and finishes within 60 s."""
    from tests.unit import wave_checks_project

    ns = delivered(tmp_path, failing=FAILING_TEST)
    # WR-wave-checks-6: the mutation command runs only when the module map is
    # readable, so the two-lane shape of this test rests on writing one
    wave_checks_project.write_modules(
        ns.root, [{"name": "tally", "paths": ["tally/*"], "criticality": "medium"}])
    # the first attempt sleeps long, each command on its own number, so the
    # orphans cannot end by themselves before the assertions look
    _set_commands(ns.root, build="sleep 31", lint="true",
                  test=f"sleep 32 && {sys.executable} tools/junit_runner.py",
                  test_report="junit:build/junit.xml", mutation="sleep 33; : {report}")
    py = str(Path(gate_wave.__file__).resolve().parents[2])
    argv = ["-C", str(ns.root), "gate", "wave", "--wave", ns.wave,
            "--run", ns.run, "--json"]
    env = {"HOME": str(tmp_path), "PATH": os.environ["PATH"], "PYTHONPATH": py}
    from tests.unit.story_ready import write_caller

    # A run command carries a fresh marker per call (the fence's form F2);
    # each gate wave here is its own subprocess.
    env["VSDD_CALLER"] = write_caller(ns.root)
    first = subprocess.Popen(
        [sys.executable, "-B", "-c",
         "import sys; from vsdd.cli.dispatch import main; "
         "raise SystemExit(main(sys.argv[1:]))", *argv],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
    store = ns.root / ".factory" / "local" / "jobs"
    pid = None
    pgid = None
    # WR-survey-build-F1-3: the wait is bound to the event it waits for --
    # the job's own record offering a running process -- and to the event's
    # impossibility: a worker that has already exited can never offer one,
    # so the wait fails at once with rc/out/err. The clock is only the
    # outer cap that fails loudly, set to the file's subprocess timeout,
    # not the bound itself.
    started = time.monotonic()
    while pid is None:
        for path in sorted(store.glob("*.json")) if store.is_dir() else []:
            try:
                record = json.loads(path.read_text())
            except (OSError, ValueError):
                continue
            if record.get("state") == "running" and record.get("pid"):
                pid = record["pid"]
                pgid = record.get("command_pgid")
        if pid:
            break
        if first.poll() is not None:
            pytest.fail(
                "the worker exited before it ran: "
                + f"rc={first.poll()} out={first.stdout.read()!r} err={first.stderr.read()!r}")
        if time.monotonic() - started >= 300:
            pytest.fail(
                "the worker never ran: "
                + (f"rc={first.poll()} out={first.stdout.read()!r} err={first.stderr.read()!r}"
                   if first.poll() is not None else "still running"))
        time.sleep(0.4)
    # both lanes must be under way before the kill: wait until the unique
    # long sleeps of the shared lane and of the mutation lane run at once,
    # by the same event-and-cap shape (WR-survey-build-F1-3): the wait ends
    # on the event, and fails at once when the worker is gone -- the lanes
    # can then never both run
    seen_shared = seen_own = False
    started_scan = time.monotonic()
    while not (seen_shared and seen_own):
        scan = subprocess.run(["ps", "-axo", "command="], capture_output=True)
        text = scan.stdout.decode("utf-8", "replace")
        seen_shared = "sleep 32" in text
        seen_own = "sleep 33" in text
        if seen_shared and seen_own:
            break
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            pytest.fail(f"the worker's process is gone: {(seen_shared, seen_own)}")
        if first.poll() is not None:
            pytest.fail(f"the worker exited before the lanes ran: {(seen_shared, seen_own)}")
        if time.monotonic() - started_scan >= 300:
            pytest.fail(f"the lanes never ran together: {(seen_shared, seen_own)}")
        time.sleep(0.5)
    assert seen_shared and seen_own, (seen_shared, seen_own)  # the second lane ran
    time.sleep(1.0)  # the lane commands are under way
    # WR-gate-wave-C2-2: the record carries the command's process group, and
    # the own tree of the mutation row stands
    for path in sorted(store.glob("*.json")) if store.is_dir() else []:
        try:
            record = json.loads(path.read_text())
        except (OSError, ValueError):
            continue
        if record.get("state") == "running" and record.get("pid"):
            pid = record["pid"]
            pgid = record.get("command_pgid")
    assert isinstance(pgid, int) and pgid > 0, pgid
    assert list((ns.root / ".worktrees").glob("_tmp-mutation-*")), "no own tree"
    subprocess.run(["kill", "-9", str(pid)], capture_output=True)
    first.kill()
    first.wait(timeout=10)
    # the retry runs short commands, so the bound measures the restart, not
    # the sleeps of the killed attempt
    _set_commands(ns.root, build="true", lint="true",
                  test=f"{sys.executable} tools/junit_runner.py",
                  test_report="junit:build/junit.xml", mutation="true; : {report}")
    began = time.monotonic()
    env["VSDD_CALLER"] = write_caller(ns.root)  # a fresh marker for this round
    retried = subprocess.run(
        [sys.executable, "-B", "-c",
         "import sys; from vsdd.cli.dispatch import main; "
         "raise SystemExit(main(sys.argv[1:]))", *argv],
        capture_output=True, text=True, env=env, timeout=120)
    assert time.monotonic() - began < 60
    result = json.loads(retried.stdout)
    assert result["ok"] is True and result["passed"] is False, result.get("error")
    assert any("failed: " in one for one in result["failures"])
    # WR-gate-wave-C2-2: the killed worker's command group is dead — no
    # command of the job outlives the attach — and no ``_tmp-mutation-*``
    # tree of this job key is left; ``.worktrees/_integration`` is the
    # tool's again.
    with pytest.raises(ProcessLookupError):
        os.killpg(pgid, 0)  # WR-wave-checks-7: the group is gone, probed, not scanned
    assert not list((ns.root / ".worktrees").glob("_tmp-mutation-*"))
    own, what = gate_wave.integration_is_ours(ns.root)
    assert own is True, what


# ------------------------------------------------------------ the cap (P7) ---


def test_round_cap(tmp_path):
    """P7's cap: twelve failed rounds of thirty failures, stored as the
    round's cut carries them, all write — the oldest rounds shrink, the
    record never passes the closure cap, so a stuck wave heals itself.
    Without the trim the third round is refused over the cap."""
    import json as _json

    from vsdd.state.cycles import CLOSURE_CAP, closure_read

    ns = wave_project.make(tmp_path, [STORY])
    scope = treejob.Scope(root=ns.root, gate="wave", subject=ns.wave, cycle=ns.cycle,
                          base="", head="0" * 40, tree=ns.root, config=None, key="cap000000000")
    findings = [
        treejob.finding(scope, "suite", title=f"suite failed ({one})",
                        observed="failed: a test", repro="the suite; run: vsdd gate wave",
                        path="tests/test_broken.py")
        for one in range(9)
    ]
    for round_number in range(1, 13):
        head = f"{round_number:04d}" + "a" * 36
        failed = [
            f"failed: tests/test_broken_{round_number}_{one}.py::TestBroken::test_breaks"
            for one in range(30)
        ]
        # the round stores P7's cut, like the worker does
        gate_wave._round_write(
            ns.root, ns.cycle, ns.wave, ns.run, head, "failed", [], failed,
            {"security": False, "ui": False}, gate_wave._cut_findings(findings),
            [], "", "develop", 0.0)
    closure = closure_read(ns.root, ns.cycle, "wave", ns.wave)
    written = sorted(one for one in closure["stages"] if one.startswith("gate-r"))
    assert len(written) == 12, written
    size = len(_json.dumps(closure, indent=2, ensure_ascii=False).encode("utf-8"))
    assert size <= CLOSURE_CAP, size
    # the newest round keeps its findings; the oldest are shrunk
    assert closure["stages"]["gate-r12"]["findings"]
    assert len(closure["stages"]["gate-r1"]["failed"]) <= 1
    assert closure["stages"]["gate-r1"]["findings"] == []


# ----------------------------------------------------- P7's round reading ---


def test_review_rounds_reads_what_the_command_answered(tmp_path):
    """P7: ``batches`` is an int and the holdout is the command's, stored
    with the round — a later step record does not change a stored round."""
    ns = delivered(tmp_path, failing=FAILING_TEST)
    output, _ctx = _work(ns)
    assert output["passed"] is False
    rounds = gate_wave.review_rounds(ns.root, ns.wave)
    assert rounds and rounds[0]["passed"] is False
    # a failed round: the command answered no rotation
    assert isinstance(rounds[0]["batches"], int) and rounds[0]["batches"] == 0
    assert rounds[0]["holdout"] == {"seed": "", "contracts": {}}
    # a step record scored later changes nothing: the round reads as stored
    from vsdd.state.steps import store_step

    store_step(
        ns.root,
        {"step": {"run": ns.run, "workflow": "wave", "subject": ns.wave,
                  "name": "holdout-r1-b1", "method": "holdout-eval", "attempt": 1},
         "status": "done", "summary": "s", "head": output["sha"],
         "data": {"scores": [{"scenario": "HS-1", "satisfaction": 1.0,
                              "must_pass": True, "ran": True}]}},
        "vsdd-factory:holdout-evaluator", output["sha"])
    again = gate_wave.review_rounds(ns.root, ns.wave)
    assert again[0]["batches"] == 0 and again[0]["holdout"] == {"seed": "", "contracts": {}}


def test_cut_findings_nine_to_eight(tmp_path):
    """P7's cut: nine findings are stored as eight."""
    from vsdd.gates.treejob import Scope

    scope = Scope(root=tmp_path, gate="wave", subject="W-01", cycle="c-1", base="",
                  head="0" * 40, tree=tmp_path, config=None, key="cut0000000000")
    findings = [treejob.finding(scope, "suite", title=f"t{one}", observed="o", repro="r")
                for one in range(9)]
    cut = gate_wave._cut_findings(findings)
    assert len(cut) == gate_wave.ROUND_FINDINGS == 8
    assert [one["key"] for one in cut] == [one["key"] for one in findings[:8]]


def test_flaky_union_across_rounds(tmp_path):
    from vsdd.state.cycles import closure_read

    ns = wave_project.make(tmp_path, [STORY])
    head = "b" * 40
    gate_wave._round_write(ns.root, ns.cycle, ns.wave, ns.run, head, "failed",
                           [], ["failed: one"], {"security": False, "ui": False},
                           [], ["test_a::flaky"], "", "develop", 0.0)
    gate_wave._round_write(ns.root, ns.cycle, ns.wave, ns.run, head, "failed",
                           [], ["failed: two"], {"security": False, "ui": False},
                           [], ["test_b::flaky"], "", "develop", 0.0)
    closure = closure_read(ns.root, ns.cycle, "wave", ns.wave)
    assert closure["flaky"] == ["test_a::flaky", "test_b::flaky"]


# ------------------------------------------------------- the wave's base ---


def _set_story_base(ns, story: str, base: str) -> None:
    from vsdd.state.cycles import closure_update

    def mutate(record: dict) -> None:
        record.setdefault("delivery", {})["base"] = base

    closure_update(ns.root, ns.cycle, "story", story, mutate)


def _git_commit(ns, message: str) -> str:
    done = subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", message],
                          cwd=ns.root, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ns.root,
                          capture_output=True, text=True).stdout.strip()


def test_wave_base_rules(tmp_path):
    """3.5: with no story, the head; one story's base; the base that is an
    ancestor of all the others; two diverged bases refuse; the stored base
    wins."""
    from vsdd.state.cycles import closure_update

    empty = wave_project.make(tmp_path, [], name="empty")
    head = _head(empty.root)
    assert gate_wave._wave_base(empty.root, empty.cycle, empty.wave, head) == head

    one = wave_project.make(tmp_path / "one", [STORY], name="one")
    first = _head(one.root)
    wave_project.deliver(one, STORY, {"tally/one.py": GOOD_SOURCE}, message="one")
    second = _head(one.root)
    _set_story_base(one, STORY, first)
    assert gate_wave._wave_base(one.root, one.cycle, one.wave, second) == first

    two = wave_project.make(tmp_path / "two", [STORY, "S-9.02"], name="two")
    base_two = _head(two.root)
    later_two = _git_commit(two, "advance develop")
    _set_story_base(two, STORY, base_two)
    _set_story_base(two, "S-9.02", later_two)
    assert gate_wave._wave_base(two.root, two.cycle, two.wave, later_two) == base_two

    diverged = wave_project.make(tmp_path / "div", [STORY, "S-9.02"], name="div")
    sibling = _git_commit(diverged, "a sibling on develop")  # the second base
    empty_tree = subprocess.run(["git", "mktree"], cwd=diverged.root,
                                capture_output=True, text=True, input="").stdout.strip()
    orphan = subprocess.run(["git", "commit-tree", empty_tree, "-m", "orphan"],
                            cwd=diverged.root, capture_output=True, text=True).stdout.strip()
    _set_story_base(diverged, STORY, orphan)
    _set_story_base(diverged, "S-9.02", sibling)
    with pytest.raises(gate_wave._Refused):
        gate_wave._wave_base(diverged.root, diverged.cycle, diverged.wave, sibling)

    stored = wave_project.make(tmp_path / "stored", [STORY], name="stored")
    stored_base = _head(stored.root)
    stored_head = _git_commit(stored, "advance develop")

    def keep(record: dict) -> None:
        record.setdefault("delivery", {})["base"] = stored_base

    closure_update(stored.root, stored.cycle, "wave", stored.wave, keep)
    assert gate_wave._wave_base(stored.root, stored.cycle, stored.wave, stored_head) == stored_base


# ------------------------------------------- refusals of the measure path ---


def test_spec_refused(tmp_path, monkeypatch):
    """5.1 f: a spec ``attach`` refuses answers path B, the gate job cannot
    start, with nothing written."""
    ns = delivered(tmp_path)

    def refusing_attach(root, spec, *, wait, retry):
        raise ValueError("the spec is malformed")

    monkeypatch.setattr(gate_wave, "attach", refusing_attach)
    result = gate_wave.measure(ns.root, ns.wave, ns.run)
    assert result["ok"] is False and result["subject"] == ns.wave
    assert "the gate job cannot start" in result["error"]
    assert "the spec is malformed" in result["error"]


def test_limit_shape(tmp_path, monkeypatch):
    """5.1 i: the job layer's line comes back in the gate shape (H), with the
    subject and the sha, exit 1."""
    ns = delivered(tmp_path)
    import types

    limited = types.SimpleNamespace(
        pending=False,
        output={"ok": False, "gate": "wave", "error":
                "the run-time limit ended gate wave; the limit is 600s"},
    )
    monkeypatch.setattr(gate_wave, "attach", lambda *a, **k: limited)
    result = gate_wave.measure(ns.root, ns.wave, ns.run)
    assert result["ok"] is False and result["passed"] is False
    assert result["subject"] == ns.wave and result["sha"] == _head(ns.root)
    assert "the run-time limit" in result["error"]


def test_sandbox(tmp_path, monkeypatch):
    """5.1 g: git refused under the sandbox is path H, the library's line."""
    ns = delivered(tmp_path)
    from vsdd.state import worktrees

    def refusing(root, head):
        raise worktrees.WorktreeError(
            "git cannot force the checkout (.worktrees/_integration): "
            "sandbox: denied")

    monkeypatch.setattr(gate_wave._worktrees, "set_integration", refusing)
    output, _ctx = _work(ns)
    assert output["ok"] is False and "sandbox" in output["error"]
    assert output["sha"] == _head(ns.root)


def test_evidence_refused(tmp_path, monkeypatch):
    """5.1 h: a refused evidence record is path H and no round follows."""
    from vsdd.state.cycles import closure_read
    from vsdd.state.store import StoreRefused

    ns = delivered(tmp_path)

    def refusing(*a, **k):
        raise StoreRefused("refused_code", "the record is not wanted")

    monkeypatch.setattr(gate_wave, "evidence_write", refusing)
    output, _ctx = _work(ns)
    assert output["ok"] is False
    assert "the evidence record was refused: refused_code" in output["error"]
    closure = closure_read(ns.root, ns.cycle, "wave", ns.wave) or {}
    assert not [one for one in (closure.get("stages") or {}) if one.startswith("gate-r")]


def test_cached_round_refused(tmp_path, monkeypatch):
    """5.1 h on the cached path (WR-gate-wave-7): a passing record at the
    head is served with the round written first, and a store that refuses
    that write answers path H — the gate shape with the reason — instead of
    crashing out of ``measure`` with an internal error."""
    from vsdd.state import cycles as cycles_mod
    from vsdd.state.store import StoreRefused

    ns = delivered(tmp_path)
    head = _head(ns.root)
    output, _ctx = _work(ns)
    assert output["passed"] is True, output["failures"]

    def refusing(*a, **k):
        raise StoreRefused("over_cap", "wave.W-01.json is over its cap")

    monkeypatch.setattr(cycles_mod, "closure_update", refusing)
    served = _measure(ns, scenarios=[])
    assert served["ok"] is False and served["passed"] is False, served
    assert served["error"] == "the wave round was refused: over_cap"
    assert served["failures"] == [served["error"]]
    assert served["sha"] == head


# ---------------------------------------------------- the base reference ---


def test_baseline_reference(tmp_path, monkeypatch):
    """P3: the reference — the report at the wave's base — is measured once
    and handed to the comparison; a reference that cannot be measured fails
    the suite loud, never silently as an empty set, and the result says the
    baseline was not applied (C1-2)."""
    from vsdd.state.cycles import cycle_read, cycle_write

    ns = delivered(tmp_path, failing=FAILING_TEST)
    record = cycle_read(ns.root, ns.cycle)
    record["baseline"] = "led"
    cycle_write(ns.root, record)

    seen = {}

    def spy(part, first, second=None, *, reference=None, own=frozenset()):
        seen["reference"] = dict(reference or {})
        seen["own"] = set(own)
        return wave_project.Verdict(inherited=list(first), flaky=[])

    wave_project.baseline_stub(monkeypatch, judge_tests=spy)
    output, _ctx = _work(ns)
    assert output["passed"] is True, output["failures"]
    assert len(seen["reference"]) > 0, "the base report is the reference (P3)"

    # a reference that cannot be measured: the suite fails loud, with it
    def broken(*a, **k):
        raise RuntimeError("the base cannot be checked out")

    monkeypatch.undo()
    wave_project.baseline_stub(monkeypatch, judge_tests=spy)
    import vsdd.gates.gatelib as gatelib_module

    monkeypatch.setattr(gatelib_module, "_base_cases", broken)
    output, _ctx = _work(ns)
    assert output["passed"] is False
    assert any("the baseline could not be applied: the base cannot be checked out"
               in one for one in output["failures"])
    # the worker's own answer agrees with the suite row: not applied (C1-2)
    assert output["metrics"]["baseline"] == "not applied"


def test_baseline_reference_none_when_the_base_wrote_no_report(tmp_path):
    """widen-baseline-r3-C1-1: when the wave's base test command writes no
    report, the comparison's reference is None — D4's 'None when the base has
    none', what the green gate passes at an empty base set — so a failure the
    ingest record lists is judged inherited and the suite passes. Judged
    against an empty reference, the same record and the same failure come out
    new, and the suite fails on what the baseline does list."""
    from vsdd.gates import baseline as BL
    from vsdd.state.cycles import cycle_read, cycle_write

    # the base has no tests/test_broken.py to deliver: the command writes no
    # report there, while the head's run does
    test_cmd = f"if [ -f tests/test_broken.py ]; then {sys.executable} tools/junit_runner.py; fi"
    ns = delivered(tmp_path, failing=FAILING_TEST, test_cmd=test_cmd)
    record = cycle_read(ns.root, ns.cycle)
    record["baseline"] = "ingest"
    cycle_write(ns.root, record)
    head = _head(ns.root)
    BL.create(ns.root, "ingest", head=head)
    taken = BL.take_job(ns.root, "ingest", head, wait=180)
    assert taken.get("ok") is True, taken.get("error")

    output, _ctx = _work(ns)
    assert output["passed"] is True, output["failures"]
    suite = output["metrics"]["checks"]["suite"]
    assert suite["baseline"] == "applied", suite
    assert suite["inherited"] == 1, suite
    assert not any("new" in one for one in output["failures"]), output["failures"]


ONCE_TEST = '''import os
import unittest


class TestOnce(unittest.TestCase):
    def test_once(self):
        marker = os.path.join("build", "once")
        if os.path.exists(marker):
            return
        os.makedirs("build", exist_ok=True)
        with open(marker, "w", encoding="utf-8"):
            pass
        self.fail("the first run in a tree fails, the rerun does not")
'''


def test_baseline_reference_none_reruns_an_unrecorded_case_at_the_second_call(tmp_path):
    """widen-baseline-r3-C1-1, the second ``judge_tests`` call (the one with
    ``second=failing_second``): with the no-report base and an ingest record
    that lists case A alone, a second failing case B the record does not list
    — and no red record does — is rerun, and its verdict is judged at the
    second call, where the reference is None as at the first (D4). B fails on
    the first run and passes on the rerun (a marker file, as
    ``test_rerun_report``'s build/once), so the suite passes with A inherited
    and B flaky. Judged against an empty reference, the same run comes out
    new — A beside B — and the suite fails on what the baseline does not
    list."""
    from vsdd.gates import baseline as BL
    from vsdd.state.cycles import cycle_read, cycle_write

    test_cmd = f"if [ -f tests/test_broken.py ]; then {sys.executable} tools/junit_runner.py; fi"
    ns = wave_project.make(tmp_path, [STORY, "S-9.02"])
    wave_project.deliver(ns, STORY, {"tally/blade.py": GOOD_SOURCE,
                                     "tests/test_broken.py": FAILING_TEST})
    _set_commands(ns.root, build="true", lint="true", test=test_cmd,
                  test_report="junit:build/junit.xml")
    record = cycle_read(ns.root, ns.cycle)
    record["baseline"] = "ingest"
    cycle_write(ns.root, record)
    head = _head(ns.root)
    BL.create(ns.root, "ingest", head=head)
    taken = BL.take_job(ns.root, "ingest", head, wait=180)
    assert taken.get("ok") is True, taken.get("error")

    # B is delivered after the record is taken, so the record cannot list it
    wave_project.deliver(ns, "S-9.02", {"tests/test_once.py": ONCE_TEST},
                         message="the second delivery")

    output, _ctx = _work(ns)
    assert output["passed"] is True, output["failures"]
    suite = output["metrics"]["checks"]["suite"]
    assert suite["baseline"] == "applied", suite
    assert suite["inherited"] == 1, suite
    assert "tests.test_once.TestOnce::test_once" in output["flaky"], output["flaky"]
    assert not any("new" in one for one in output["failures"]), output["failures"]


def test_place_of_failure_locates_by_classname(tmp_path):
    """WB-gate-wave-3 as finding 14 shapes it: a failing case without a file
    attribute is located by the classname rule the red and green gates share
    (gatelib.file_of), and a case whose file cannot be found is skipped for
    the next failing one — the wave's suite finding is not the
    configuration's but a test file's."""
    import types

    from vsdd.config import load
    from vsdd.gates.gate_wave import _place_of_failure

    ns = delivered(tmp_path, failing=FAILING_TEST)
    report = ns.root / "build" / "junit.xml"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(
        "<testsuite name='suite'>"
        "<testcase classname='nothing.maps.here' name='lost'>"
        "<failure message='x'/></testcase>"
        "<testcase classname='tests.test_broken' name='found'>"
        "<failure message='x'/></testcase>"
        "</testsuite>",
        encoding="utf-8",
    )
    scope = types.SimpleNamespace(
        tree=str(ns.root), config=load(ns.root / ".factory" / "factory.toml"))
    # the first failing case's file cannot be found: skipped, the next speaks
    assert _place_of_failure(scope, "suite") == "tests/test_broken.py"

    report.write_text(
        "<testsuite name='suite'>"
        "<testcase classname='tests.test_broken' name='found'>"
        "<failure message='x'/></testcase>"
        "</testsuite>",
        encoding="utf-8",
    )
    assert _place_of_failure(scope, "suite") == "tests/test_broken.py"
    assert _place_of_failure(scope, "build") == ".factory/factory.toml"


def test_default_findings_per_failing_check(tmp_path, monkeypatch):
    """D7: a row's own finding does not starve the failing suite — each
    failing check without one of its own gains the default finding, and the
    suite's 'failed:' lines stay out of the other check's observed text."""
    ns = delivered(tmp_path, failing=FAILING_TEST)
    own = treejob.finding(
        treejob.Scope(root=ns.root, gate="wave", subject=ns.wave, cycle=ns.cycle,
                      base="", head="0" * 40, tree=ns.root, config=None,
                      key="ownrow0000000"),
        "extra", title="the extra row saw it", observed="its own observation",
        repro="run the extra check", path=".factory/factory.toml",
    )

    def extra_commands(scope):
        return []

    def extra_judge(scope, ran):
        return treejob.Outcome(failures=["the extra check is unhappy"], findings=[own])

    monkeypatch.setattr(
        gate_wave, "CHECKS",
        (("suite", "vsdd.gates.gate_wave:_SUITE"),
         ("lint", "vsdd.gates.gate_wave:_LINT"),
         ("build", "vsdd.gates.gate_wave:_BUILD"),
         ("extra", "tests.unit.test_gate_wave_job:_EXTRA_CHECK")),
    )
    globals()["_EXTRA_CHECK"] = treejob.Check(
        "extra", lambda scope: "", extra_commands, extra_judge)
    output, _ctx = _work(ns)
    assert output["passed"] is False
    keys = [one["key"] for one in output["findings"]]
    assert len(keys) == 2, keys  # the row's own finding and the suite's default
    assert any("/extra" in key for key in keys) and any("/suite" in key for key in keys)
    suite_finding = next(one for one in output["findings"] if one["key"].endswith("/suite"))
    assert "failed: " in suite_finding["observed"]
    lint_finding = next((one for one in output["findings"] if one["key"].endswith("/lint")), None)
    assert lint_finding is None  # lint passed: no default finding for it


def test_diff_patch_refused(tmp_path, monkeypatch):
    """5.1's refused-patch row: a patch that cannot be written is path H with
    the reason, and nothing is recorded."""
    from vsdd.state.cycles import closure_read
    from vsdd.state.gitrun import GitError

    ns = delivered(tmp_path)

    def refusing(root, subject, base, head, tree):
        raise GitError("git diff failed: sandbox denied", 128, "")

    monkeypatch.setattr(gate_wave, "_write_patch", refusing)
    output, _ctx = _work(ns)
    assert output["ok"] is False
    assert "the diff patch cannot be written" in output["error"]
    closure = closure_read(ns.root, ns.cycle, "wave", ns.wave) or {}
    assert not [one for one in (closure.get("stages") or {}) if one.startswith("gate-r")]


def test_build_finding_keeps_the_suite_lines_out(tmp_path):
    """WR-gate-wave-5: the default finding's observed text per check. A
    failing build's finding reads the build's own failure line and never
    the suite's 'failed: ' lines; the suite's finding carries them."""
    ns = delivered(tmp_path, failing=FAILING_TEST)
    _set_commands(ns.root, build="false")
    output, _ctx = _work(ns)
    assert output["ok"] is True and output["passed"] is False
    keys = [one["key"] for one in output["findings"]]
    assert any(key.endswith("/build") for key in keys), keys
    assert any(key.endswith("/suite") for key in keys), keys
    build_finding = next(one for one in output["findings"]
                         if one["key"].endswith("/build"))
    assert "commands.build failed" in build_finding["observed"]
    assert "failed: " not in build_finding["observed"], build_finding
    suite_finding = next(one for one in output["findings"]
                         if one["key"].endswith("/suite"))
    assert "failed: " in suite_finding["observed"]


def _measure(ns, *, scenarios):
    """``gate_wave.measure`` with the schedule stood in, the way the command
    is called; the worker runs in its own process."""
    import types

    module = types.ModuleType("vsdd.gates.schedule")
    module.wave_scenarios = lambda *a, **k: list(scenarios)
    module.move_stories = lambda *a, **k: "W-02"
    saved = sys.modules.get("vsdd.gates.schedule")
    sys.modules["vsdd.gates.schedule"] = module
    try:
        return gate_wave.measure(ns.root, ns.wave, ns.run)
    finally:
        if saved is not None:
            sys.modules["vsdd.gates.schedule"] = saved
        else:
            sys.modules.pop("vsdd.gates.schedule", None)


def test_review_rounds_served_answer_is_stored(tmp_path, monkeypatch):
    """WR-gate-wave-8: a passing round's batches and holdout are read back
    as stored. Round 1 answers a batch; after a scored step and a done
    round 2 at a head with no source change, round 1 keeps its answer even
    though a recomputation would now answer none."""
    from vsdd.state.steps import store_step

    ns = delivered(tmp_path)
    ids = ["HS-001"]
    wave_project.scenarios(ns, ids, contracts={"HS-001": ["C-1"]})
    first = _measure(ns, scenarios=ids)
    assert first["passed"] is True, first.get("failures")
    assert first["holdout_batches"] == [["HS-001"]]
    # a scored holdout-eval step at the first head, and a second head with
    # no source change behind it
    store_step(
        ns.root,
        {"step": {"run": ns.run, "workflow": "wave", "subject": ns.wave,
                  "name": "holdout-r1-b1", "method": "holdout-eval", "attempt": 1},
         "status": "done", "summary": "s", "head": first["sha"],
         "data": {"scores": [{"scenario": "HS-001", "satisfaction": 1.0,
                              "must_pass": False, "ran": True}]}},
        "vsdd-factory:holdout-evaluator", first["sha"])
    wave_project.deliver(ns, STORY, {}, message="no source change")
    second = _measure(ns, scenarios=ids)
    assert second["passed"] is True, second.get("failures")
    assert second["metrics"]["round"] == 2
    assert second["holdout_batches"] == []  # covered by the scores
    # the stub forgets the scenario: only the stored answers survive
    rounds = _measure_stored_again(ns, [])
    assert [one["round"] for one in rounds] == [1, 2]
    assert rounds[0]["batches"] == 1, rounds
    assert rounds[0]["holdout"] == {"seed": gate_wave.seed_of(ns.wave, first["sha"]),
                                    "contracts": {"HS-001": ["C-1"]}}
    assert rounds[1]["batches"] == 0


def _measure_stored_again(ns, scenarios):
    """``review_rounds`` with a schedule stub that answers ``scenarios``:
    a recomputed round would follow the stub, a stored one does not."""
    import types

    module = types.ModuleType("vsdd.gates.schedule")
    module.wave_scenarios = lambda *a, **k: list(scenarios)
    module.move_stories = lambda *a, **k: "W-02"
    saved = sys.modules.get("vsdd.gates.schedule")
    sys.modules["vsdd.gates.schedule"] = module
    try:
        return gate_wave.review_rounds(ns.root, ns.wave)
    finally:
        if saved is not None:
            sys.modules["vsdd.gates.schedule"] = saved
        else:
            sys.modules.pop("vsdd.gates.schedule", None)


def test_rerun_report(tmp_path, monkeypatch):
    """WR-gate-wave-11: the rerun's report is measured afresh. The old
    report is deleted before the suite reruns, so a second run that writes
    no report is not judged from the first run's report."""
    from vsdd.state.cycles import cycle_read, cycle_write

    ns = delivered(tmp_path, failing=FAILING_TEST)
    record = cycle_read(ns.root, ns.cycle)
    record["baseline"] = "led"
    cycle_write(ns.root, record)
    calls = []

    def judge(part, first, second=None, *, reference=None, own=frozenset()):
        calls.append(None if second is None else sorted(second))
        return wave_project.Verdict(inherited=list(first),
                                    rerun=["tests/test_broken.py::TestBroken::test_breaks"])

    wave_project.baseline_stub(monkeypatch, judge_tests=judge)
    _set_commands(
        ns.root, build="true", lint="true",
        test=f"mkdir -p build; if [ -f build/once ]; then :; else "
             f"touch build/once; {sys.executable} tools/junit_runner.py; fi",
        test_report="junit:build/junit.xml")
    output, _ctx = _work(ns)
    assert output["passed"] is True, output["failures"]
    assert output["metrics"]["checks"]["suite"]["baseline"] == "applied"
    # the rerun ran, and the judge never saw a second report: the first
    # report was deleted, and the rerun wrote none
    rerun_out = ns.root / ".factory" / "local" / "tmp" / "wave0000testing00.suite-rerun.out"
    assert rerun_out.is_file(), sorted(
        one.name for one in (ns.root / ".factory" / "local" / "tmp").glob("*"))
    assert calls == [None], calls


def test_stale_own_tree_dropped(tmp_path):
    """WR-gate-wave-14 (2): a stale ``_tmp-<check>-<key>`` worktree of this
    job key is removed before the measurement; a tree of another key and
    name stays."""
    ns = delivered(tmp_path)
    stale = ns.root / ".worktrees" / "_tmp-mutation-wave0000testing00"
    done = subprocess.run(
        ["git", "worktree", "add", "--detach", str(stale), "HEAD"],
        cwd=ns.root, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    other = ns.root / ".worktrees" / "_tmp-other"
    other.mkdir(exist_ok=True)
    output, _ctx = _work(ns)
    assert output["passed"] is True, output["failures"]
    assert not stale.exists()
    assert other.exists()


def test_needs_from_any_story(tmp_path):
    """WR-gate-wave-14 (6): the needs flags are the union over every
    delivered story — a flag only the second story carries shows."""
    ns = wave_project.make(tmp_path, [STORY, "S-9.02"])
    second = next((ns.root / ".factory" / "stories").glob("*/S-9.02.md"))
    second.write_text(second.read_text().replace("criticality: medium",
                                                 "criticality: high"))
    wave_project.deliver(ns, STORY, {"tally/blade.py": GOOD_SOURCE})
    wave_project.deliver(ns, "S-9.02", {"tally/second.py": GOOD_SOURCE},
                         message="the second story")
    _set_commands(ns.root, build="true", lint="true", **KEYS)
    output, _ctx = _work(ns)
    assert output["passed"] is True, output["failures"]
    assert output["needs"] == {"security": True, "ui": False}


def test_round_cap_holdout(tmp_path):
    """WR-gate-wave-7: the closure cap covers the holdout too. Twenty
    passing rounds of a thirty-scenario sample with four contracts each all
    write: the older rounds' holdouts shrink under the same trim, the record
    stays under the cap, and the newest round keeps what the command
    answered."""
    import json as _json

    from vsdd.state.cycles import CLOSURE_CAP, closure_read

    ns = wave_project.make(tmp_path, [STORY])
    contracts = {f"HS-{n:03d}": [f"C-{c}" for c in range(4)] for n in range(1, 31)}
    holdout = {"seed": "0123456789abcdef", "contracts": contracts}
    for number in range(1, 21):
        head = f"{number:04d}" + "b" * 36
        gate_wave._round_write(
            ns.root, ns.cycle, ns.wave, ns.run, head, "done", [], [],
            {"security": False, "ui": False}, [], [], "", "develop", 0.0)
        gate_wave._round_holdout_write(ns.root, ns.cycle, ns.wave, ns.run, head,
                                       holdout, 3)
    closure = closure_read(ns.root, ns.cycle, "wave", ns.wave)
    size = len(_json.dumps(closure, indent=2, ensure_ascii=False).encode("utf-8"))
    assert size <= CLOSURE_CAP, size
    keys = sorted((k for k in closure["stages"] if k.startswith("gate-r")),
                  key=lambda k: int(k[len("gate-r"):]))
    assert len(keys) == 20, keys
    newest = closure["stages"][keys[-1]]
    assert newest["batches"] == 3
    assert newest["holdout"]["contracts"]["HS-001"] == ["C-0", "C-1", "C-2", "C-3"]
    oldest = closure["stages"][keys[0]]
    trimmed = oldest["holdout"]["contracts"]
    assert all(not one for one in trimmed.values()) or not trimmed, trimmed


def test_busy_inside(tmp_path, monkeypatch):
    """WR-gate-wave-19 (2): a StoreBusy raised inside the measurement is not
    answered as a busy delivery lock — it rises to the job layer, whose
    error line carries it."""
    from vsdd.state.store import StoreBusy

    ns = delivered(tmp_path)

    def busy_inside(root, head):
        raise StoreBusy("busy", "flush.lock is held elsewhere")

    monkeypatch.setattr(gate_wave._worktrees, "set_integration", busy_inside)
    with pytest.raises(StoreBusy):
        _work(ns)


def test_integration_unregistered_with_git(tmp_path):
    """WR-gate-wave-16: a directory holding a .git of its own that git does
    not register is offered the move-out remedy — `git worktree remove`
    would refuse it — and the remedy, run, frees the gate."""
    ns = delivered(tmp_path)
    integration = ns.root / ".worktrees" / "_integration"
    integration.mkdir(parents=True, exist_ok=True)
    (integration / ".git").mkdir()
    (integration / "keep.txt").write_text("mine")
    output, _ = _work(ns)
    assert output["ok"] is False and "not the tool's worktree" in output["error"]
    assert "moves it out of .worktrees/" in output["error"]
    assert "git worktree remove" not in output["error"]
    remedy_target = tmp_path / "moved"  # the remedy as written: out of .worktrees/
    integration.rename(remedy_target)
    output, _ = _work(ns)
    assert output["passed"] is True, output["failures"]
    assert (remedy_target / "keep.txt").exists()
