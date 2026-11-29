"""The release gate's repro lines (plan gate-release.md 3.6, the stack
round STACK-gate-release-1): every repro of the release gate goes through
the wave-checks builder (:func:`vsdd.gates.checks.repro`), so a project
whose path holds a space gets repro lines that hold the path as one quoted
word and run from any directory. One release project under a directory
named with a space; one repro of each kind pasted to ``sh`` from another
directory; and an ast reading of the unit's own modules that refuses an
f-string given as ``repro=`` that formats a path."""

from __future__ import annotations

import ast
import json
import os
import shlex
import subprocess
from pathlib import Path

from tests.unit import release_project as rp
from tests.unit import wave_project
from vsdd.gates import gate_release as gr
from vsdd.gates import treejob

KEYS = {"build": "true", "lint": "true"}

CONTRACT = "BC-1.01.001"

#: The unit's own modules the ast test reads (the checks package plus the
#: gate's two modules; ``mutation`` is the wave's, judged by its own round).
UNIT_MODULES = ("__init__", "formal", "perf", "scan", "release_rows",
                "traceability", "properties", "bench", "baseline_part",
                "reports")


def _work(ns, *, key="job00010repro0000"):
    """The release job over the sample, in process."""
    args = dict(cycle=ns.cycle, run=ns.run, head=ns.head, base=ns.base,
                only="")
    ctx = wave_project.job_context(ns.root, key=key, **args)
    return gr.work(ctx)


def _spaced_project(tmp_path):
    """The project under a directory whose name holds a space, with one
    failing check of every repro kind in its route: the ``at`` kind (docs,
    scan), the ``config`` kind (coverage floored, unmeasured) and the
    ``vsdd`` kind (contract uncovered)."""
    ns = rp.make(tmp_path, name="a project", stories=None,
                 commands={**KEYS, "docs_check": "exit 3", "scan": "exit 3"},
                 modules=[{"name": "core", "paths": ["tally/**"],
                           "criticality": "high"}])
    wave_project.set_keys(ns.root, "coverage", min={"high": 0.8})
    rp.write_contract(ns, CONTRACT)
    from tests.unit import wave_checks_project

    wave_checks_project.edit_story(ns, "S-9.01", contracts=f'["{CONTRACT}"]')
    return ns


def _holds_path_as_one_word(line: str, root: str) -> bool:
    """True when the line parses and one word of it carries the project
    root: a quoted path survives shlex as one word, an unquoted one is torn
    at the space."""
    try:
        words = shlex.split(line)
    except ValueError:
        return False
    return any(one == root or one.startswith(root + os.sep) for one in words)


def _kind_of(line: str) -> str:
    if line.startswith("cd "):
        return "at"
    if line.endswith("config --json"):
        return "config"
    if line.startswith("vsdd -C "):
        return "vsdd"
    return ""


def test_spaced_project_repros_hold_the_path(tmp_path):
    """Every finding of a gate run on a spaced root carries a repro whose
    path is one quoted word, and the run holds a repro of each kind."""
    ns = _spaced_project(tmp_path)
    output = _work(ns)
    made_of = [(one["spec_ref"], one["repro"]) for one in output["findings"]]
    assert made_of, "the spaced run fails checks"
    kinds = set()
    for _clause, line in made_of:
        assert _holds_path_as_one_word(line, str(ns.root)), (_clause, line)
        kind = _kind_of(line)
        if kind:
            kinds.add(kind)
    assert kinds == {"at", "config", "vsdd"}, kinds


def test_one_of_each_kind_runs_by_sh(tmp_path):
    """Pasted from another directory: the ``at`` repro exits as the check's
    command did (3), the ``config`` and ``coverage`` repros exit 0 — the cli
    answers at the project root. The launcher is on PATH for the line's
    bare ``vsdd`` word."""
    bin_dir = Path(__file__).parents[2] / "plugins" / "vsdd-factory" / "bin"
    env = dict(os.environ)
    env["PATH"] = f"{bin_dir}{os.pathsep}{env.get('PATH', '')}"

    def run(line):
        return subprocess.run(["sh", "-c", line], cwd=str(tmp_path), env=env,
                              capture_output=True, text=True)

    ns = _spaced_project(tmp_path)
    output = _work(ns, key="job00011repro0000")
    lines = [one["repro"] for one in output["findings"]]
    done = run(next(one for one in lines if _kind_of(one) == "at"))
    assert done.returncode == 3, done
    done = run(next(one for one in lines if _kind_of(one) == "config"))
    assert done.returncode == 0, done
    done = run(next(one for one in lines
                    if _kind_of(one) == "vsdd" and one.endswith("coverage --json")))
    assert done.returncode == 0, done


def test_command_row_repro_carries_the_command_text(tmp_path):
    """The two repro lines of :func:`vsdd.gates.checks.command_row`'s judge
    carry the command text the row ran, never the row's ``shell`` argument,
    which on the merged signature is the callable or ``None``
    (STACK-gate-release-1). On a spaced root: the failed-command line of a
    plain ``commands.<key>`` row and of the shell-callable row each ends
    with ``&&`` and the text, ``{seconds}`` filled, and pasted from another
    directory exits as the command did; the not-run line, judged with
    ``ran={}``, ends with the text too."""
    bin_dir = Path(__file__).parents[2] / "plugins" / "vsdd-factory" / "bin"
    env = dict(os.environ)
    env["PATH"] = f"{bin_dir}{os.pathsep}{env.get('PATH', '')}"

    def run(line):
        return subprocess.run(["sh", "-c", line], cwd=str(tmp_path), env=env,
                              capture_output=True, text=True)

    ns = _spaced_project(tmp_path)
    rp.stamp_property(ns.root, {"method": "fuzz", "module": "core"})
    wave_project.set_keys(ns.root, "commands",
                          fuzz="test {seconds} -eq 999 || exit 5")
    wave_project.set_keys(ns.root, "limits", fuzz_seconds=30)
    from vsdd.config import load
    from vsdd.gates.checks.formal import FUZZ
    from vsdd.gates.checks.release_rows import DOCS
    from vsdd.state import worktrees

    scope = treejob.Scope(root=ns.root, gate="release", subject=ns.cycle,
                          cycle=ns.cycle, base=ns.base, head=ns.head,
                          tree=worktrees.integration_path(ns.root),
                          config=load(ns.root / ".factory" / "factory.toml"),
                          stories=[], key="cmd00000repro0000")

    docs = DOCS.judge(scope, {"docs": treejob.Ran(3, 0.1, "", str(ns.root))})
    assert docs.failures, docs
    line = docs.findings[0]["repro"]
    assert line.endswith(" && exit 3"), line
    assert _holds_path_as_one_word(line, str(ns.root)), line
    assert run(line).returncode == 3, line

    fuzz = FUZZ.judge(scope, {"fuzz": treejob.Ran(5, 30.0, "", str(ns.root))})
    assert fuzz.failures, fuzz
    line = fuzz.findings[0]["repro"]
    assert line.endswith(" && test 30 -eq 999 || exit 5"), line
    assert run(line).returncode == 5, line

    not_run = DOCS.judge(scope, {})
    assert not_run.failures, not_run
    line = not_run.findings[0]["repro"]
    assert line.endswith(" && exit 3"), line
    assert _holds_path_as_one_word(line, str(ns.root)), line


def test_harness_repro_spaced_root(tmp_path):
    """The harness judge on a spaced root, driven directly (its row is the
    formal group's, skipped when the baseline fails): the ``vsdd`` repro
    holds the root as one word, and the line pasted from another directory
    names the registry's kind (``verification-property``, singular, as
    walls.toml grants it), exits 0 and lists the property."""
    bin_dir = Path(__file__).parents[2] / "plugins" / "vsdd-factory" / "bin"
    env = dict(os.environ)
    env["PATH"] = f"{bin_dir}{os.pathsep}{env.get('PATH', '')}"
    ns = _spaced_project(tmp_path)
    rp.stamp_property(ns.root, {"method": "proof", "module": "core"})
    wave_project.deliver(ns, "S-9.01", {"tally/blade.py": "x = 1\n"})
    ns.head = rp._head(ns.root)
    from vsdd.config import load
    from vsdd.gates.checks.formal import HARNESS
    from vsdd.state import worktrees

    scope = treejob.Scope(root=ns.root, gate="release", subject=ns.cycle,
                          cycle=ns.cycle, base=ns.base, head=ns.head,
                          tree=worktrees.integration_path(ns.root),
                          config=load(ns.root / ".factory" / "factory.toml"),
                          stories=[], key="hrn00000repro0000")
    answer = HARNESS.judge(scope, {})
    assert answer.failures, answer
    line = answer.findings[0]["repro"]
    assert "list verification-property" in line, line
    assert "verification-properties" not in line, line
    assert _holds_path_as_one_word(line, str(ns.root)), line
    done = subprocess.run(["sh", "-c", line], cwd=str(tmp_path), env=env,
                          capture_output=True, text=True)
    assert done.returncode == 0, (line, done)
    assert "VP-001" in done.stdout, (line, done)


def test_perf_repro_spaced_root(tmp_path):
    """The perf judge's failing finding on a spaced root: the repro's
    ``cd`` carries the check's tree as one word (D13)."""
    from vsdd.config import load
    from vsdd.gates.checks import perf
    from vsdd.state import worktrees

    ns = rp.make(tmp_path / "a project", stories=None,
                 modules=[{"name": "core", "paths": ["tally/**"],
                           "criticality": "high"}])

    def bench_fraction(values):
        from fractions import Fraction

        return {key: Fraction(str(value)) for key, value in values.items()}

    head = ns.root / ".factory" / "local" / "tmp" / "bench-head.json"
    head.parent.mkdir(parents=True, exist_ok=True)
    head.write_text(json.dumps([{"name": "fast", "value": 200.0}]),
                    encoding="utf-8")
    wave_project.set_keys(ns.root, "commands",
                          bench=f"cp {shlex.quote(str(head))} {{report}}")
    scope = treejob.Scope(root=ns.root, gate="release", subject=ns.cycle,
                          cycle=ns.cycle, base=ns.base, head=ns.head,
                          tree=worktrees.integration_path(ns.root),
                          config=load(ns.root / ".factory" / "factory.toml"),
                          stories=[], key="prf00000repro000")
    scope.bench_reference = perf.Reference(values=bench_fraction({"fast": 100.0}))
    from vsdd.gates.checks.reports import path_of

    placed = path_of(scope, "perf", "json")
    placed.write_text(head.read_text(encoding="utf-8"), encoding="utf-8")
    from vsdd.gates.checks.perf import _judge

    ran = {"perf": treejob.Ran(0, 0.1, "", str(scope.tree))}
    answer = _judge(scope, ran)
    assert answer.failures, answer
    line = answer.findings[0]["repro"]
    words = shlex.split(line)
    assert str(scope.tree) in words, (line, words)


def _bad_fstring(node) -> bool:
    """Whether a ``repro=`` value is (or holds, through a conditional) an
    f-string that formats a path: a FormattedValue naming root, cwd, tree
    or path — the builder's job, not a literal's."""
    if isinstance(node, ast.JoinedStr):
        for part in node.values:
            if isinstance(part, ast.FormattedValue) and any(
                    word in ast.unparse(part.value)
                    for word in ("root", "cwd", "tree", "path")):
                return True
        return False
    if isinstance(node, ast.IfExp):
        return _bad_fstring(node.body) or _bad_fstring(node.orelse)
    return False


def test_no_fstring_repro_formats_a_path():
    """The unit's own modules, read with ast: every ``repro=`` goes through
    the builder (or holds a constant), none formats a path by hand."""
    import vsdd.gates.checks

    package = Path(vsdd.gates.checks.__file__).parent
    seen = 0
    through_builder = 0
    for name in UNIT_MODULES:
        tree = ast.parse((package / f"{name}.py").read_text(encoding="utf-8"))
        for made in ast.walk(tree):
            if not isinstance(made, ast.Call):
                continue
            for keyword in made.keywords:
                if keyword.arg != "repro":
                    continue
                seen += 1
                if isinstance(keyword.value, ast.Call) \
                        and isinstance(keyword.value.func, ast.Name) \
                        and keyword.value.func.id == "repro":
                    through_builder += 1
                assert not _bad_fstring(keyword.value), (
                    name, ast.dump(keyword.value))
    assert seen >= 10, seen
    assert through_builder >= 8, through_builder
