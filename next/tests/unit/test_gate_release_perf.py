"""The perf check (plan gate-release.md D13, 3.9, 5.1 i): the exact
regression rule over one reference run per command, the new and gone
benchmarks, and a reference run that fails."""

import json

import pytest

from tests.unit import release_project as rp
from tests.unit import wave_project
from vsdd.gates import treejob
from vsdd.gates.checks import bench, perf

BENCH = {"fast": 100.0}


def _report(ns, values, name="bench-head.json"):
    path = ns.root / ".factory" / "local" / "tmp" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(
        [{"name": key, "value": value} for key, value in values.items()]),
        encoding="utf-8")
    return path


def _run(ns, reference_values, head_values, *, code=0, key="perf0000tests000"):
    """The judge with a primed reference and a head command copying ``head_values``."""
    from vsdd.config import load
    from vsdd.state import worktrees

    reference = perf.Reference(values=bench_fraction(reference_values))
    head = _report(ns, head_values)
    wave_project.set_keys(ns.root, "commands", bench=f"cp {head} {{report}}")
    scope = treejob.Scope(root=ns.root, gate="release", subject=ns.cycle,
                          cycle=ns.cycle, base=ns.base, head=ns.head,
                          tree=worktrees.integration_path(ns.root),
                          config=load(ns.root / ".factory" / "factory.toml"),
                          stories=[], key=key)
    scope.bench_reference = reference
    _placed(ns, scope, head)
    built = treejob.load([("perf", "vsdd.gates.checks.perf:CHECK")])
    del built
    ran = {"perf": treejob.Ran(code, 0.1, "", str(scope.tree))}
    return _direct(scope, ran)


def _direct(scope, ran):
    from vsdd.gates.checks.perf import _judge

    return _judge(scope, ran)


def _placed(ns, scope, source):
    """The report the lanes' command would write at the placed path."""
    import shutil

    from vsdd.gates.checks.reports import path_of

    made = path_of(scope, "perf", "json")
    shutil.copy(source, made)
    return made


def bench_fraction(values):
    from fractions import Fraction

    return {key: Fraction(str(value)) for key, value in values.items()}


def test_worked_examples(tmp_path):
    """D13: 100 to 110 at 10 percent passes; 110.01 fails; 0.1 to 0.115 at
    15 passes; base 0, head 0 passes and head 1 fails; a new benchmark is
    recorded, not judged; a gone one fails with 3.9's line."""
    ns = rp.make(tmp_path, stories=None)
    answer = _run(ns, {"fast": 100.0}, {"fast": 110.0})
    assert not answer.failures, answer.failures
    answer = _run(ns, {"fast": 100.0}, {"fast": 110.01}, key="perf0010tests000")
    assert answer.failures, "a regression beyond the budget fails"
    answer = _run(ns, {"fast": 0.1}, {"fast": 0.115},
                  key="perf0020tests000")
    wave_project.set_keys(ns.root, "perf", regression_pct=15)
    answer = _run(ns, {"fast": 0.1}, {"fast": 0.115}, key="perf0021tests000")
    assert not answer.failures, answer.failures
    answer = _run(ns, {"fast": 0.0}, {"fast": 0.0}, key="perf0030tests000")
    wave_project.set_keys(ns.root, "perf", regression_pct=10)
    answer = _run(ns, {"fast": 0.0}, {"fast": 0.0}, key="perf0031tests000")
    assert not answer.failures, answer.failures
    answer = _run(ns, {"fast": 0.0}, {"fast": 1.0}, key="perf0032tests000")
    assert answer.failures, "0 base, 1 head fails"
    answer = _run(ns, {"fast": 100.0}, {"fast": 100.0, "wide": 5.0},
                  key="perf0040tests000")
    assert not answer.failures, answer.failures  # new: recorded, not judged
    assert answer.metrics["benchmarks"]["wide"]["verdict"] == "new"
    answer = _run(ns, {"fast": 100.0, "gone": 5.0}, {"fast": 100.0},
                  key="perf0050tests000")
    assert answer.failures, "a benchmark of the base alone fails"
    assert any("ran at the base and not at the head: keep it, or a person "
               "waives the finding" in one for one in answer.failures)


def test_reference_is_taken_once_per_command(tmp_path, tmp_path_factory):
    """D13: one base run for two heads; another once ``commands.bench``
    changes. The kept report is named for the base and the command."""
    from fractions import Fraction
    from types import SimpleNamespace

    from vsdd.config import load
    from vsdd.state import worktrees

    ns = rp.make(tmp_path, stories=None)
    first = [{"name": "fast", "value": 100.0}]
    second = [{"name": "fast", "value": 120.0}]
    shell_a = f"echo '{json.dumps(first)}' > {{report}}"
    shell_b = f"echo '{json.dumps(second)}' > {{report}}"
    wave_project.set_keys(ns.root, "commands", bench=shell_a)
    runs = {"count": 0}

    class Ctx:
        root = ns.root

        def run(self, command, cwd, output):
            import subprocess

            done = subprocess.run(command, shell=True, cwd=cwd,
                                  stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL)
            runs["count"] += 1
            return SimpleNamespace(returncode=done.returncode, seconds=0.0)

    def scope_for(key):
        return treejob.Scope(root=ns.root, gate="release", subject=ns.cycle,
                             cycle=ns.cycle, base=ns.base, head=ns.head,
                             tree=worktrees.integration_path(ns.root),
                             config=load(ns.root / ".factory" / "factory.toml"),
                             stories=[], key=key)

    one = perf.reference(Ctx(), scope_for("perf0050headaa000"))
    assert one == {"fast": Fraction(100, 1)}, one
    # the same base and the same command: the kept report, no second run
    two = perf.reference(Ctx(), scope_for("perf0050headbb000"))
    assert runs["count"] == 1, runs
    assert two == one, two
    # a changed command measures again
    wave_project.set_keys(ns.root, "commands", bench=shell_b)
    three = perf.reference(Ctx(), scope_for("perf0050headcc000"))
    assert runs["count"] == 2, runs
    assert three == {"fast": Fraction(120, 1)}, three
    # the kept file is named for the base and the command
    from vsdd.state.gate_evidence import evidence_dir
    import hashlib

    digest = hashlib.sha256(shell_b.encode("utf-8")).hexdigest()[:16]
    stored = evidence_dir(ns.root, "_base") / f"{ns.base[:12]}.{digest}.bench"
    assert stored.is_file(), sorted(stored.parent.glob("*.bench"))


def bench_mod_read(stored):

    return bench.read(stored)


def test_no_reference(tmp_path):
    """D13, 5.1 i: a reference run that fails fails ``perf`` with the base's
    last output line and keeps nothing."""
    ns = rp.make(tmp_path, stories=None)
    head = _report(ns, {"fast": 100.0})
    wave_project.set_keys(ns.root, "commands",
                          bench=f"echo base-ran >&2; exit 3; cp {head} {{report}}")
    from vsdd.config import load
    from vsdd.state import worktrees

    scope = treejob.Scope(root=ns.root, gate="release", subject=ns.cycle,
                          cycle=ns.cycle, base=ns.base, head=ns.head,
                          tree=worktrees.integration_path(ns.root),
                          config=load(ns.root / ".factory" / "factory.toml"),
                          stories=[], key="perf0060tests000")
    log = ns.root / ".factory" / "local" / "tmp" / "ref.out"

    class Ctx:
        root = ns.root
        key = "perf0060tests000"

        def run(self, command, cwd, output):
            import subprocess

            done = subprocess.run(command, shell=True, cwd=cwd,
                                  stdout=open(output, "wb"), stderr=subprocess.STDOUT)
            return type("Done", (), {"returncode": done.returncode, "seconds": 0.0})

    log.parent.mkdir(parents=True, exist_ok=True)
    with pytest.raises(perf.ReferenceError) as excinfo:
        perf.reference(Ctx(), scope)
    assert "base-ran" in str(excinfo.value)
    kept = list((ns.root / ".factory" / "local" / "evidence" / "_base")
                .glob("*.bench")) if (ns.root / ".factory" / "local" /
                                      "evidence" / "_base").exists() else []
    assert kept == [], "nothing is kept from a failed reference run"


def test_placeholer_refused(tmp_path):
    """Q5: ``commands.bench`` that names no report fails the row with the
    grammar's line."""
    ns = rp.make(tmp_path, stories=None)
    wave_project.set_keys(ns.root, "commands", bench="run-bench")
    from tests.unit.wave_project import job_context
    from vsdd.config import load
    from vsdd.state import worktrees

    scope = treejob.Scope(root=ns.root, gate="release", subject=ns.cycle,
                          cycle=ns.cycle, base=ns.base, head=ns.head,
                          tree=worktrees.integration_path(ns.root),
                          config=load(ns.root / ".factory" / "factory.toml"),
                          stories=[], key="perf0070tests000")
    built = treejob.load([("perf", "vsdd.gates.checks.perf:CHECK")])
    ctx = job_context(ns.root, key="perf0070tests000")
    answer = treejob.run_checks(ctx, scope, built)
    assert answer.failures
    assert "does not name {report}" in answer.failures[0]


# --------------------------------------------------------------------------
# The lanes (the review's finding 3) and the reference condition (the
# review's finding 17).

_PROBE = """import sys, time, pathlib
start, end, secs = sys.argv[1], sys.argv[2], float(sys.argv[3])
pathlib.Path(start).write_text(repr(time.time()))
time.sleep(secs)
pathlib.Path(end).write_text(repr(time.time()))
"""


def _interval_pair(ns, name):
    directory = ns.root / ".factory" / "local" / "tmp"
    start = directory / f"{name}-start"
    end = directory / f"{name}-end"
    return start, end


def _no_overlap(tmp_path, *, key):
    """One ``run_checks`` over ``proofs`` and ``perf``: the two commands'
    stamps never overlap — the shared lane runs them in table order (D3)."""
    import sys

    ns = rp.make(tmp_path, stories=None,
                 modules=[{"name": "core", "paths": ["tally/**"],
                           "criticality": "high"}])
    wave_project.deliver(ns, "S-9.01", {"tally/blade.py": "x = 1\n"})
    rp.stamp_property(ns.root, {"method": "proof", "module": "core"})
    ns.head = _head(ns.root)
    report = _report(ns, {"fast": 100.0})
    probe = ns.root / ".factory" / "local" / "tmp" / "probe.py"
    probe.parent.mkdir(parents=True, exist_ok=True)
    probe.write_text(_PROBE, encoding="utf-8")
    p_start, p_end = _interval_pair(ns, "proofs")
    b_start, b_end = _interval_pair(ns, "bench")
    wave_project.set_keys(
        ns.root, "commands",
        proofs=f"{sys.executable} {probe} {p_start} {p_end} 1",
        bench=(f"{sys.executable} {probe} {b_start} {b_end} 1"
               f" && cp {report} {{report}}"))
    from vsdd.config import load
    from vsdd.state import worktrees
    from tests.unit.wave_project import job_context

    scope = treejob.Scope(root=ns.root, gate="release", subject=ns.cycle,
                          cycle=ns.cycle, base=ns.base, head=ns.head,
                          tree=worktrees.integration_path(ns.root),
                          config=load(ns.root / ".factory" / "factory.toml"),
                          stories=[], key=key)
    scope.bench_reference = perf.Reference(values=bench_fraction({"fast": 100.0}))
    built = treejob.load([("proofs", "vsdd.gates.checks.formal:PROOFS"),
                          ("perf", "vsdd.gates.checks.perf:CHECK")])
    answer = treejob.run_checks(job_context(ns.root, key=key), scope, built)
    assert not answer.failures, answer.failures

    def stamp(path):
        return float(path.read_text())

    proofs = (stamp(p_start), stamp(p_end))
    bench = (stamp(b_start), stamp(b_end))
    assert bench[1] <= proofs[0] or proofs[1] <= bench[0], (proofs, bench)


def _head(root):
    import subprocess

    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=root,
                          capture_output=True, text=True).stdout.strip()


def test_no_overlap(tmp_path):
    _no_overlap(tmp_path, key="perf0100tests000")


def test_reference_only_when_perf_measured(tmp_path):
    """F17: the base benchmark runs only when perf itself is measured and
    due — ``--only formal`` primes nothing (break: the unconditional call)."""
    ns = rp.make(tmp_path, stories=None,
                 commands={"build": "true", "lint": "true"})
    report = _report(ns, {"fast": 1.0})
    marker = ns.root / ".factory" / "local" / "tmp" / "bench-marker"
    wave_project.set_keys(ns.root, "commands",
                          bench=f"touch {marker} && cp {report} {{report}}")
    ns.head = _head(ns.root)
    from vsdd.gates import gate_release as gr
    from tests.unit.wave_project import job_context

    def work(key, **only):
        ctx = job_context(ns.root, key=key, cycle=ns.cycle, run=ns.run,
                          head=ns.head, base=ns.base, **only)
        return gr.work(ctx)

    answer = work("perf0110tests000", only="formal")
    assert answer["passed"] is True, answer["failures"]
    assert not marker.exists(), "the base benchmark did not run for formal"
    answer = work("perf0111tests000")
    assert answer["passed"] is True, answer["failures"]
    assert marker.exists(), "the base benchmark ran for the perf row"


def test_reference_error_fails_perf(tmp_path):
    """5.1 i, the review's finding 7: a reference run that fails fails
    ``perf`` with the base run's last output line, and keeps nothing."""
    ns = rp.make(tmp_path, stories=None)
    wave_project.set_keys(
        ns.root, "commands",
        bench="echo the tool broke >&2; exit 3; cp /dev/null {report}")
    from vsdd.config import load
    from vsdd.state import worktrees
    from tests.unit.wave_project import job_context

    scope = treejob.Scope(root=ns.root, gate="release", subject=ns.cycle,
                          cycle=ns.cycle, base=ns.base, head=ns.head,
                          tree=worktrees.integration_path(ns.root),
                          config=load(ns.root / ".factory" / "factory.toml"),
                          stories=[], key="perf0120tests000")
    ctx = job_context(ns.root, key="perf0120tests000")
    try:
        perf.reference(ctx, scope)
        raise AssertionError("the failed reference run raises")
    except perf.ReferenceError as exc:
        assert "the tool broke" in str(exc), exc
        scope.bench_reference = perf.Reference(error=str(exc))
    answer = perf._judge(scope, {"perf": treejob.Ran(0, 0.1, "", str(scope.tree))})
    assert answer.failures, "the judge answers the primed fault"
    assert any("the tool broke" in one for one in answer.failures)


# --------------------------------------------------------------------------
# The bench report grammar and its differential (5.4, the review's findings
# 7 and 20).

import fractions  # noqa: E402


def test_grammar(tmp_path):
    """5.4 (1): the report is a JSON array of unique ``name`` and a number
    of 0 or more, nothing else; duplicate and unknown keys are refused, and
    :class:`BenchError` is a :class:`ValueError`."""
    path = tmp_path / "bench.json"

    def read(text):
        path.write_text(text, encoding="utf-8")
        try:
            return bench.read(path), None
        except bench.BenchError as exc:
            return None, str(exc)

    values, error = read('[{"name": "fast", "value": 1.5}]')
    assert error is None and values == {"fast": fractions.Fraction(3, 2)}
    assert isinstance(error, type(None))
    for text in (
        '{"name": "fast"}',                      # not an array
        '[{"value": 1}]',                        # no name
        '[{"name": "fast", "value": -1}]',       # under 0
        '[{"name": "fast", "value": NaN}]',      # not a number
        '[{"name": "fast", "value": true}]',     # a bool is no number
        '[{"name": "fast", "value": "1"}]',      # a string is no number
        '[{"name": "fast", "value": 1}, {"name": "fast", "value": 2}]',  # twice
        '[{"name": "fast", "value": 1, "note": "x"}]',   # unknown key
        '[{"name": "name", "name": "fast", "value": 1}]',  # duplicate key
        '[{"name": "fast", "value": 1, "value": 2}]',      # duplicate value key
        '[{"name": "fast"}]',                    # no value
    ):
        values, error = read(text)
        assert error is not None, text
    try:
        bench.read(path)
    except ValueError as exc:  # BenchError is a ValueError
        assert "holds" in str(exc) or "benchmark" in str(exc)
    else:
        raise AssertionError("the last text was still an error")


def _independent_bench_ok(text: str) -> bool:
    """The grammar's second reader, for the differential: a JSON array of
    objects with exactly ``name`` (a non-empty string) and ``value`` (a
    finite number of 0 or more), names unique."""
    import json
    import math

    def parse_constant(word):
        raise ValueError(word)

    try:
        data = json.loads(text, parse_float=float, parse_int=int,
                          parse_constant=parse_constant)
    except ValueError:
        return False
    if not isinstance(data, list):
        return False
    seen = set()
    for entry in data:
        if not isinstance(entry, dict) or set(entry) != {"name", "value"}:
            return False
        name, value = entry["name"], entry["value"]
        if not isinstance(name, str) or not name:
            return False
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return False
        if not math.isfinite(value) or value < 0:
            return False
        if name in seen:
            return False
        seen.add(name)
    return True


def test_differential(tmp_path):
    """5.4 (2): over 300 generated texts, :func:`bench.read` accepts exactly
    what the second reader accepts, with the same values."""
    import json
    import random

    rng = random.Random(20261129)
    names = ["fast", "slow", "mixed-2", "x", ""]
    path = tmp_path / "fuzz.json"
    for round_number in range(300):
        entries = []
        for _ in range(rng.randrange(0, 4)):
            entry = {}
            if rng.random() < 0.9:
                entry["name"] = rng.choice(names)
            if rng.random() < 0.9:
                value = rng.choice([
                    rng.randrange(0, 100), rng.random() * 10,
                    rng.choice([-1, True, False, "1", None, [1]]),
                ])
                entry["value"] = value
            if rng.random() < 0.15:
                entry["note"] = "extra"
            entries.append(entry)
        text = json.dumps(entries)
        if rng.random() < 0.1:
            text = text.replace('"name"', '"name"', 1)
        path.write_text(text, encoding="utf-8")
        try:
            values = bench.read(path)
            ok, error = True, None
        except bench.BenchError as exc:
            ok, error, values = False, str(exc), None
        expected = _independent_bench_ok(text)
        assert ok == expected, (text, error)
        if ok:
            source = json.loads(text)
            assert sorted(values) == sorted(one["name"] for one in source), text
            for one in source:
                assert values[one["name"]] == fractions.Fraction(str(one["value"]))


# --------------------------------------------------------------------------
# The kill inside the reference run (5.2, the review's finding 7 part 1):
# a real worker process killed at the base run, by its own PID.


def test_kill_in_reference(tmp_path):
    """5.2: killed inside the reference run, nothing is kept — no base
    report in ``evidence/_base`` — and the next run finds no
    ``.worktrees/_tmp-bench-<key>``: its detached run removes the leftover
    first, completes, and keeps its own report."""
    from tests.unit import test_gate_release_job as job_helpers

    ns = rp.make(tmp_path, stories=None,
                 commands={"build": "true", "lint": "true"})
    report = _report(ns, {"fast": 1.0})
    wave_project.set_keys(ns.root, "commands",
                          bench=f"sleep 60 && cp {report} {{report}}")
    ns.head = _head(ns.root)
    key = "perf0130tests000"
    args = dict(cycle=ns.cycle, run=ns.run, head=ns.head, base=ns.base, only="")
    ready = tmp_path / "ready-reference"
    process = job_helpers._spawned(ns.root, key, args, ready)
    try:
        job_helpers._await_ready(ready, process)
        leftover = ns.root / ".worktrees" / f"_tmp-bench-{key}"
        assert job_helpers._wait_until(lambda: leftover.exists()), \
            "the reference run never started its detached tree"
        process.kill()  # my own spawned PID, by PID only
        process.join(60)
    finally:
        if process.is_alive():
            process.kill()
            process.join(60)
    from vsdd.state.gate_evidence import evidence_dir

    base_dir = evidence_dir(ns.root, "_base")
    kept = list(base_dir.glob("*.bench")) if base_dir.exists() else []
    assert kept == [], "nothing is kept from a killed reference run"
    # the next run removes the leftover tree first and completes
    wave_project.set_keys(ns.root, "commands",
                          bench=f"cp {report} {{report}}")
    ctx = wave_project.job_context(ns.root, key=key, cycle=ns.cycle,
                                   run=ns.run, head=ns.head, base=ns.base,
                                   only="")
    from vsdd.gates import gate_release as gr

    output = gr.work(ctx)
    assert output["passed"] is True, output["failures"]
    assert not leftover.exists(), "the reference's detached tree is gone"
