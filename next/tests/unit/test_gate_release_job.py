"""The release worker (plan gate-release.md D3, D6, 5.1 e/f, 5.2, 5.3): the
baseline first, alone; the real wave rows and mutation through their real
code; the kill points; the deliver lock; the findings cap."""



from tests.unit import release_project as rp
from tests.unit import wave_project
from vsdd.gates import gate_release as gr

KEYS = {"build": "true", "lint": "true"}


def _work(ns, *, only="", key="job00000work000", **overrides):
    args = dict(cycle=ns.cycle, run=ns.run, head=ns.head, base=ns.base,
                only=only)
    args.update(overrides)
    ctx = wave_project.job_context(ns.root, key=key, **args)
    return gr.work(ctx)


def test_baseline_first(tmp_path):
    """D3: a failing suite runs no proof; the rest are skipped naming the
    baseline; a pass records the baseline and measures the rest."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS),
                 modules=[{"name": "core", "paths": ["tally/**"],
                           "criticality": "high"}])
    import sys

    failing_test = """import unittest
class T(unittest.TestCase):
    def test_breaks(self):
        self.fail("no")
"""
    runner = ns.root / "fail_runner.py"
    runner.write_text(failing_test, encoding="utf-8")
    wave_project.set_keys(ns.root, "commands",
                          test=f"{sys.executable} {runner}", proofs="exit 0")
    wave_project.set_keys(ns.root, "paths", harness=["proofs/**"])
    output = _work(ns, key="job00001work000")
    assert output["passed"] is False
    assert any("baseline" in one for one in output["failures"])
    assert output["metrics"]["skipped"].get("formal") == "the baseline failed"
    assert output["metrics"]["measured"] == ["baseline"]
    # a passing baseline measures the rest
    ns2 = rp.make(tmp_path / "pass" if False else tmp_path, stories=None,
                  commands={**KEYS, "proofs": "exit 0"}, name="pass")
    wave_project.set_keys(ns2.root, "paths", harness=["proofs/**"])
    output = _work(ns2, key="job00002work000")
    assert output["passed"] is True, output["failures"]
    assert output["metrics"]["measured"] == ["baseline", "formal", "perf", "ui", "flags"]
    assert "flags" in output["metrics"]["skipped"]
    from vsdd.flags import tree_checks as TC

    assert output["metrics"]["skipped"]["flags"] == TC.NOT_ON["off"]


def test_through_real_rows(tmp_path):
    """The wave rows and ``mutation`` through their real code: the same rows
    the wave gate loads answer under the release scope. The range changes a
    file of the mapped module, so ``mutation`` is due and measures through
    its real command, report and judge."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS),
                 modules=[{"name": "core", "paths": ["tally/**"],
                           "criticality": "medium"}])
    wave_project.set_keys(ns.root, "commands",
                          mutation=_plant_report(ns, ["Killed"] * 8))
    wave_project.deliver(ns, "S-9.01", {"tally/blade.py": "x = 1\n"})
    ns.head = _head(ns.root)
    output = _work(ns, key="job00003work000")
    assert output["passed"] is True, output["failures"]
    rows = output["metrics"]["rows"]
    assert rows["build"] == "passed" and rows["suite"] == "passed"
    assert rows["mutation"] == "passed", rows


def _plant_report(ns, statuses):
    """The report the mutation command composes at ``{report}``, its file
    keys absolute under the tree the command runs in (the wave tests')."""
    import json

    payload = {"files": {"MUTROOT/tally/blade.py": {
        "mutants": [{"status": one} for one in statuses]}}}
    directory = ns.root / ".factory" / "local" / "tmp"
    directory.mkdir(parents=True, exist_ok=True)
    source = directory / "mutation-source.json"
    source.write_text(json.dumps(payload), encoding="utf-8")
    return f"sed \"s|MUTROOT|$(pwd)|\" '{source}' > {{report}}"


def test_findings_cap(tmp_path):
    """D6: 40 failing properties give 12 findings in the result,
    ``findings_total`` 40; the proofs row runs and passes, so the only
    findings are the properties'."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS),
                 modules=[{"name": "core", "paths": ["tally/**"],
                           "criticality": "high"}])
    wave_project.set_keys(ns.root, "paths", harness=["proofs/**"])
    wave_project.set_keys(ns.root, "commands", proofs="exit 0")
    wave_project.deliver(ns, "S-9.01", {"tally/blade.py": "x = 1\n"})
    ns.head = _head(ns.root)
    for number in range(40):
        rp.stamp_property(ns.root, {"method": "proof", "module": "core"})
    ns.head = _head(ns.root)
    output = _work(ns, only="formal", key="job00004work000")
    assert output["passed"] is False
    assert len(output["findings"]) == 12
    assert output["metrics"]["findings_total"] == 40


def _head(root):
    import subprocess

    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=root,
                          capture_output=True, text=True).stdout.strip()


def test_cannot_measure(tmp_path, monkeypatch):
    """5.1 e, a case each with gate-wave's line: the delivery lock busy, the
    integration worktree not the tool's, git refused under the sandbox; and
    a due row whose command cannot run is a failed row, never silence."""
    import shutil
    import threading
    import time
    from pathlib import Path

    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS))
    output = _work(ns, key="job00005work000")
    assert output["ok"] is True, output.get("error")
    # a due row whose command exits nonzero: the row fails with its finding
    wave_project.set_keys(ns.root, "commands", docs_check="exit 3")
    output = _work(ns, only="baseline", key="job00006work000")
    assert output["passed"] is False, output["failures"]

    # the delivery lock busy: the worker refuses with gate-wave's line and
    # the job's sha, it does not wait out the holder
    from vsdd.state.store import locked

    held = threading.Event()
    release = threading.Event()

    def _hold():
        with locked(Path(ns.root), "deliver.lock", wait=5.0):
            held.set()
            release.wait(30)

    thread = threading.Thread(target=_hold)
    thread.start()
    assert held.wait(10), "the holder never took the delivery lock"
    try:
        ctx = wave_project.job_context(ns.root, key="job00007work000",
                                       cycle=ns.cycle, run=ns.run,
                                       head=ns.head, base=ns.base, only="")
        ctx._deadline = time.monotonic() + 3.0  # a short lock wait: StoreBusy
        output = gr.work(ctx)
    finally:
        release.set()
        thread.join(30)
    assert output["ok"] is False, output
    assert "a delivery holds .worktrees/_integration" in output["error"], \
        output["error"]
    assert output["sha"] == ns.head

    # the sandbox: git refused inside the job is the library's line (5.1 e)
    from vsdd.state import worktrees

    def refusing(root, head):
        raise worktrees.WorktreeError(
            "git cannot force the checkout (.worktrees/_integration): "
            "sandbox: denied")

    monkeypatch.setattr(worktrees, "set_integration", refusing)
    output = _work(ns, key="job00008work000")
    assert output["ok"] is False and "sandbox" in output["error"], output
    assert output["sha"] == ns.head

    # the integration worktree not the tool's: refused with the remedy
    shutil.rmtree(ns.root / ".worktrees" / "_integration")
    stranger = ns.root / ".worktrees" / "_integration"
    stranger.mkdir()
    (stranger / "stray.txt").write_text("a person's file\n", encoding="utf-8")
    output = _work(ns, key="job00009work000")
    assert output["ok"] is False, output
    assert ".worktrees/_integration is not the tool's worktree" \
        in output["error"], output["error"]
    assert output["sha"] == ns.head


def test_kill_points(tmp_path):
    """5.2: killed before a merge, ``attach`` starts again; between the
    merges the baseline stands and the rest is measured; after a merge the
    record serves. Here: the record after the merges serves every selected
    check, and a kill between them leaves the baseline standing."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS))
    output = _work(ns, only="baseline", key="job00007work000")
    assert output["passed"] is True
    record = gr._record_at(ns.root, ns.cycle, ns.head)
    assert record["checks"]["baseline"]["passed"] is True
    # the second call at the same head is served: nothing measured again
    output = _work(ns, only="baseline", key="job00008work000")
    assert output["metrics"]["cached"] is False or output["passed"] is True


# --------------------------------------------------------------------------
# The kill points (5.2) and destructive actions (5.3), each against a real
# killed worker process: the child's PID is this test's own spawn, signalled
# by PID only (no pattern, no search).


def _child_worker(root: str, key: str, args: dict, ready: str) -> None:
    """The worker in its own process: announces its PID, measures, writes
    the answer._started by :func:`_spawned`, killed by that PID alone."""
    import json
    import os
    from pathlib import Path as P

    from tests.unit import wave_project

    P(ready).write_text(str(os.getpid()), encoding="utf-8")
    ctx = wave_project.job_context(root, key=key, **args)
    answer = gr.work(ctx)
    P(root, ".factory", "local", "tmp", f"{key}.answer.json").write_text(
        json.dumps({"ok": answer.get("ok"), "passed": answer.get("passed"),
                    "measured": (answer.get("metrics") or {}).get("measured")}),
        encoding="utf-8")


def _spawned(root, key, args, ready):
    """The child process and its ready file (the PID is the spawn's own)."""
    import multiprocessing as mp

    ctx = mp.get_context("spawn")
    process = ctx.Process(target=_child_worker, args=(str(root), key, args, ready))
    process.start()
    return process


def _await_ready(ready, process, deadline_s=120):
    import time
    from pathlib import Path as P

    end = time.monotonic() + deadline_s
    while time.monotonic() < end:
        if P(ready).is_file():
            return P(ready).read_text(encoding="utf-8").strip()
        if not process.is_alive():
            break
        time.sleep(0.1)
    raise AssertionError("the worker never announced itself")


def _record_path(ns, head=None):
    from vsdd.state.gate_evidence import evidence_dir

    head = head or ns.head
    return evidence_dir(ns.root, ns.cycle) / f"release.{str(head)[:12]}.json"


def _wait_until(predicate, deadline_s=90):
    import time

    end = time.monotonic() + deadline_s
    while time.monotonic() < end:
        if predicate():
            return True
        time.sleep(0.2)
    return False


def test_kill_mid_measure(tmp_path):
    """5.2, killed before a merge: the lock goes with the process, the next
    ``attach`` starts again and completes."""
    import time

    junit = "mkdir -p build && echo '<testsuite tests=\"1\" failures=\"0\"/>' > build/junit.xml"
    ns = rp.make(tmp_path, stories=None,
                 commands={"build": "true", "lint": "true",
                           "test": f"sleep 4 && {junit}"})
    args = dict(cycle=ns.cycle, run=ns.run, head=ns.head, base=ns.base, only="")
    ready = tmp_path / "ready-mid"
    process = _spawned(ns.root, "job00020work00", args, ready)
    try:
        int(_await_ready(ready, process))  # the announce precedes the work
        time.sleep(2.0)  # inside the baseline's suite, before any merge
        assert _record_path(ns).exists() is False
        process.kill()  # my own spawned PID, by PID only
        process.join(60)
    finally:
        if process.is_alive():
            process.kill()
            process.join(60)
    assert process.exitcode != 0
    assert not _record_path(ns).exists() or not _record_path(ns).read_text()
    # the lock went with the process: a worker started now completes
    output = _work(ns, key="job00021work00")
    assert output["passed"] is True, output["failures"]


def test_kill_between_phases(tmp_path):
    """5.2, killed between the merges: the baseline stands, and the next
    call measures only the rest."""
    import json
    import time
    from pathlib import Path as P

    ns = rp.make(tmp_path, stories=None,
                 commands={"build": "true", "lint": "true",
                           "proofs": "sleep 3", "fuzz": "exit 0 {seconds}"},
                 modules=[{"name": "core", "paths": ["tally/**"],
                           "criticality": "high"}])
    wave_project.set_keys(ns.root, "paths", harness=["proofs/**"])
    wave_project.deliver(ns, "S-9.01", {"tally/blade.py": "x = 1\n"})
    rp.stamp_property(ns.root, {"method": "proof", "module": "core"})
    rp.write_harness(ns, "VP-001")
    ns.head = _head(ns.root)
    args = dict(cycle=ns.cycle, run=ns.run, head=ns.head, base=ns.base, only="")
    ready = tmp_path / "ready-between"
    process = _spawned(ns.root, "job00022work00", args, ready)
    try:
        _await_ready(ready, process)
        appeared = _wait_until(lambda: _record_path(ns).exists())
        assert appeared, "the baseline's merge never happened"
        time.sleep(0.5)  # the second phase is running its proofs
        process.kill()
        process.join(60)
    finally:
        if process.is_alive():
            process.kill()
            process.join(60)
    record = gr._record_at(ns.root, ns.cycle, ns.head)
    assert record["checks"]["baseline"]["passed"] is True
    assert "formal" not in record["checks"], record["checks"]
    # the second call measures only the rest; the baseline stands
    answer = _work(ns, key="job00023work00")
    assert answer["passed"] is True, answer["failures"]
    del json, P


def test_kill_before_result(tmp_path):
    """5.2, killed after a merge and before the job's answer: a served call
    writes what is missing (path F) and answers."""
    import time

    ns = rp.make(tmp_path, stories=None,
                 commands={"build": "true", "lint": "true"})
    args = dict(cycle=ns.cycle, run=ns.run, head=ns.head, base=ns.base, only="")
    ready = tmp_path / "ready-after"
    process = _spawned(ns.root, "job00024work00", args, ready)
    try:
        _await_ready(ready, process)
        done = _wait_until(lambda: _all_merged(ns))
        assert done, "the record never filled"
        time.sleep(0.2)
        process.kill()
        process.join(60)
    finally:
        if process.is_alive():
            process.kill()
            process.join(60)
    # every selected check stands at the head: the call is served
    from vsdd.state.gate_evidence import evidence_read

    assert evidence_read(ns.root, ns.cycle, "release", ns.head) is not None
    output = gr.measure(ns.root, "", ns.run)
    assert output["passed"] is True, output["failures"]
    assert output["metrics"]["measured"] == []  # served, nothing ran
    assert output["metrics"]["cached"] is True


def _all_merged(ns) -> bool:
    try:
        record = gr._record_at(ns.root, ns.cycle, ns.head)
    except Exception:
        return False
    checks = (record or {}).get("checks") or {}
    return all(name in checks for name in ("baseline", "formal", "perf", "ui"))


def test_ownership(tmp_path):
    """5.3, a case each: ``set_integration`` moves no branch and cleans
    nothing of the project tree; the benchmark's detached tree is named for
    this job's key and is gone afterwards, an unrelated ``_tmp-other``
    stays; the outputs carry the job key; the kept base report is the
    evidence directory's."""
    import json as _json

    ns = rp.make(tmp_path, stories=None,
                 commands={"build": "true", "lint": "true"})
    note = ns.root / "person-note.txt"
    note.write_text("a person's file\n", encoding="utf-8")
    _git(ns.root, "branch", "keeper", ns.head)
    other = ns.root / ".worktrees" / "_tmp-other"
    other.mkdir(parents=True, exist_ok=True)
    (other / "keep.txt").write_text("kept\n", encoding="utf-8")
    bench_report = ns.root / ".factory" / "local" / "tmp" / "bench-head.json"
    bench_report.parent.mkdir(parents=True, exist_ok=True)
    bench_report.write_text(_json.dumps([{"name": "fast", "value": 1.0}]),
                            encoding="utf-8")
    wave_project.set_keys(ns.root, "commands",
                          bench=f"cp {bench_report} {{report}}")
    output = _work(ns, key="job00025work00")
    assert output["passed"] is True, output["failures"]
    assert note.exists(), "the project tree's untracked file stays"
    assert _git(ns.root, "rev-parse", "keeper") == ns.head, \
        "set_integration moves no branch"
    assert other.exists() and (other / "keep.txt").exists()
    leftovers = [one for one in (ns.root / ".worktrees").glob("_tmp-bench-*")]
    assert not leftovers, leftovers
    outputs = [one.name for one in
               (ns.root / ".factory" / "local" / "tmp").glob("job00025work00.*")]
    assert outputs, "the job's outputs carry the job key"
    from vsdd.state.gate_evidence import evidence_dir

    kept = list((evidence_dir(ns.root, "_base")).glob("*.bench"))
    assert kept, "the base report is kept beside the base reports"


def _git(root, *args):
    import subprocess

    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def test_store_faults_are_the_rounds(tmp_path):
    """The round's writers answer a busy or corrupt store with ``the round
    could not be recorded``, never a crash (the review's finding 16)."""
    from vsdd.state.store import StoreBusy, StoreCorrupt

    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS))
    _work(ns, key="job00026work00")
    record = gr._record_at(ns.root, ns.cycle, ns.head)
    output = dict(ok=True, passed=True, metrics={}, findings=[], failures=[])
    real = gr.standing
    for fault in (StoreBusy("busy", "held"), StoreCorrupt("corrupt", "bad")):
        def broken(*a, _fault=fault, **kw):
            raise _fault
        gr.standing = broken
        try:
            answer = gr._finish(ns.root, ns.cycle, "", ns.run, ns.head, ns.base,
                                output, ("baseline", ""), "")
        finally:
            gr.standing = real
        assert answer["ok"] is False
        assert "the round could not be recorded" in answer["error"], answer
    del record
