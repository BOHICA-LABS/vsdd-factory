"""T13 :: ci::collect -- what pytest really collects in CI (WR-ci-8, lint-close).

``test_ci_workflow.pytest_calls`` reads the pytest calls of ci.yml as the
verdict counts them; this file runs each of them, once whatever its legs, as
its leg runs it: the directory words as written, a pattern word expanded as
bash's ``failglob`` expands it (a pattern matching nothing fails the leg, so
it cannot measure here), the ``--ignore-glob`` words kept, from the tree's
root, with ``--collect-only -q`` and a probe plugin that records every module
pytest collects. A module is what a job runs: a support module that holds no
test is collected too, and an item list would miss it.

Then every tracked or new ``test_*.py`` under a directory the verdict counts
-- the testpaths of pyproject.toml and every directory a call names, as
``tests/gitfloor`` and ``tests/team`` -- is collected by exactly one call. A
unit that adds a test file under a directory a job already runs therefore
needs no edit of ci.yml (U5); a file no call collects, or two do, is named,
with the calls. A ``tests/e2e/test_*.py`` stands under no counted directory:
the real runs are no job's.

The children run with ``-B`` and state no bound in seconds; a child that
fails to collect is ``cannot measure``, naming the call.
"""

from __future__ import annotations

import glob
import os
import subprocess
import sys
from pathlib import Path

import test_ci_workflow as CIW

NEXT = Path(__file__).resolve().parents[2]

#: The probe each child loads with ``-p``: one line a collected module, its
#: outcome and its node id (a module's node id is its path from the root).
PROBE_SOURCE = '''\
import os


def pytest_collectreport(report):
    nodeid = report.nodeid
    if nodeid.endswith(".py") and "::" not in nodeid:
        with open(os.environ["VSDD_COLLECT_PROBE_OUT"], "a", encoding="utf-8") as handle:
            handle.write(f"{report.outcome} {nodeid}\\n")
'''


def _is_pattern(word: str) -> bool:
    return any(char in word for char in "*?[")


def call_label(call: dict) -> str:
    """A call as the problems name it: its job and its words."""
    words = list(call["dirs"]) + [f"--ignore-glob={ignored}/*" for ignored in call["ignores"]]
    return f"{call['job']}: {' '.join(words) if words else '(testpaths)'}"


def unique_calls(calls: list[dict]) -> list[dict]:
    """Each call once, whatever its legs: a leg of another OS or Python runs
    the same words and collects the same modules."""
    seen: dict = {}
    for call in calls:
        seen.setdefault((call["job"], tuple(call["dirs"]), tuple(call["ignores"])), call)
    return list(seen.values())


def call_arguments(call: dict, root: Path) -> list[str]:
    """The words the leg hands pytest: a directory word as written, a pattern
    word as bash expands it, sorted. A pattern that matches nothing is a leg
    that fails on ``failglob``: cannot measure."""
    arguments: list[str] = []
    for word in call["dirs"]:
        if _is_pattern(word):
            matched = sorted(glob.glob(word, root_dir=str(root)))
            if not matched:
                raise AssertionError(
                    f"cannot measure: {call_label(call)}: the pattern {word} matches no file, "
                    "so the leg fails on failglob"
                )
            arguments.extend(matched)
        else:
            arguments.append(word)
    arguments.extend(f"--ignore-glob={ignored}/*" for ignored in call["ignores"])
    return arguments


def collect(calls: list[dict], scratch: Path, root: Path = NEXT) -> dict[str, set[str]]:
    """The modules each call collects, by label: every child started at once,
    then each read. A child that exits other than 0 (collected) or 5
    (nothing collected), or a module that fails to collect: cannot measure,
    naming the call."""
    probe_dir = scratch / "probe"
    probe_dir.mkdir()
    (probe_dir / "vsdd_collect_probe.py").write_text(PROBE_SOURCE, encoding="utf-8")
    started = []
    for index, call in enumerate(calls):
        out = scratch / f"call-{index}.txt"
        out.write_text("", encoding="utf-8")
        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["VSDD_COLLECT_PROBE_OUT"] = str(out)
        env["PYTHONPATH"] = os.pathsep.join(
            part for part in (str(probe_dir), env.get("PYTHONPATH", "")) if part
        )
        argv = [
            sys.executable, "-B", "-m", "pytest", "--collect-only", "-q",
            "-p", "no:cacheprovider", "-p", "vsdd_collect_probe",
        ] + call_arguments(call, root)
        child = subprocess.Popen(
            argv, cwd=str(root), env=env, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        )
        started.append((call, out, child))
    collected: dict[str, set[str]] = {}
    failures: list[str] = []
    for call, out, child in started:
        output, _ = child.communicate()
        label = call_label(call)
        lines = out.read_text(encoding="utf-8").splitlines()
        broken = [line.split(" ", 1)[1] for line in lines if line.startswith("failed ")]
        if child.returncode not in (0, 5) or broken:
            tail = "\n".join(output.strip().splitlines()[-12:])
            failures.append(
                f"cannot measure: {label}: pytest --collect-only exited {child.returncode}"
                + (f", failing to collect {', '.join(broken)}" if broken else "")
                + f":\n{tail}"
            )
            continue
        collected[label] = {line.split(" ", 1)[1] for line in lines if " " in line}
    if failures:
        raise AssertionError("\n".join(failures))
    return collected


def counted_directories(calls: list[dict], testpaths: list[str]) -> list[str]:
    """The directories the verdict counts: the testpaths, and every directory
    a call names -- a directory word, or the directory of a pattern word."""
    counted = list(dict.fromkeys(testpaths))
    for call in calls:
        for word in call["dirs"]:
            directory = word.rpartition("/")[0] if _is_pattern(word) else word
            if directory and directory not in counted:
                counted.append(directory)
    return counted


def tracked_test_files(root: Path = NEXT) -> list[str]:
    """Every ``test_*.py`` of the tree under ``tests/``, tracked or new (not
    ignored), as git lists them from the root. Outside a work tree: cannot
    measure."""
    listing = subprocess.run(
        ["git", "-C", str(root), "ls-files", "--cached", "--others", "--exclude-standard", "--", "tests"],
        capture_output=True, text=True, check=False, stdin=subprocess.DEVNULL,
    )
    if listing.returncode != 0:
        raise AssertionError(f"cannot measure: git ls-files failed in {root}: {listing.stderr.strip()}")
    return sorted(
        path for path in listing.stdout.splitlines()
        if Path(path).name.startswith("test_") and path.endswith(".py")
    )


def collect_problems(collected: dict[str, set[str]], files: list[str], counted: list[str]) -> list[str]:
    """Each test file under a counted directory is collected by exactly one
    call; a call that collects no module is named too. No call, or no file
    under a counted directory: cannot measure."""
    if not collected:
        return ["cannot measure: no pytest call of ci.yml was collected"]
    problems: list[str] = []
    for label, modules in sorted(collected.items()):
        if not modules:
            problems.append(f"{label} collects no module")
    held = [path for path in files if any(path.startswith(d.rstrip("/") + "/") for d in counted)]
    if not held:
        return problems + ["cannot measure: no test file stands under a directory ci.yml counts"]
    for path in held:
        by = sorted(label for label, modules in collected.items() if path in modules)
        if not by:
            problems.append(
                f"{path} is collected by no pytest call of ci.yml: put it under a directory a job "
                "runs, named so that one leg's pattern holds it"
            )
        elif len(by) > 1:
            problems.append(f"{path} is collected by {len(by)} pytest calls of ci.yml: {'; '.join(by)}")
    return problems


class TestCollectProblems:
    """The verdict on fixtures: a file in no call, a file in two, a call that
    collects nothing, and the cannot-measure inputs."""

    COUNTED = ["tests/unit", "tests/lint"]

    def test_clean(self):
        collected = {"unit: tests/unit": {"tests/unit/test_a.py"}, "static: tests/lint": {"tests/lint/test_b.py"}}
        files = ["tests/unit/test_a.py", "tests/lint/test_b.py", "tests/e2e/test_real.py"]
        assert collect_problems(collected, files, self.COUNTED) == []

    def test_a_file_in_no_call_is_named(self):
        collected = {"unit: tests/unit/test_[a-m]*.py": {"tests/unit/test_a.py"}}
        files = ["tests/unit/test_a.py", "tests/unit/test_z.py"]
        problems = collect_problems(collected, files, self.COUNTED)
        assert len(problems) == 1 and "tests/unit/test_z.py is collected by no pytest call" in problems[0], problems

    def test_a_file_in_two_calls_is_named_with_both(self):
        collected = {
            "unit: tests/unit/test_[a-m]*.py": {"tests/unit/test_a.py"},
            "unit: tests/unit/test_[a-z]*.py": {"tests/unit/test_a.py"},
        }
        problems = collect_problems(collected, ["tests/unit/test_a.py"], self.COUNTED)
        assert len(problems) == 1 and "by 2 pytest calls" in problems[0], problems
        assert "test_[a-m]" in problems[0] and "test_[a-z]" in problems[0], problems

    def test_a_call_that_collects_nothing_is_named(self):
        collected = {"unit: tests/unit": {"tests/unit/test_a.py"}, "team: tests/team": set()}
        problems = collect_problems(collected, ["tests/unit/test_a.py"], self.COUNTED)
        assert problems == ["team: tests/team collects no module"], problems

    def test_a_file_outside_the_counted_directories_is_not_held(self):
        collected = {"unit: tests/unit": {"tests/unit/test_a.py"}}
        files = ["tests/unit/test_a.py", "tests/e2e/test_real.py"]
        assert collect_problems(collected, files, self.COUNTED) == []

    def test_no_call_cannot_measure(self):
        problems = collect_problems({}, ["tests/unit/test_a.py"], self.COUNTED)
        assert len(problems) == 1 and problems[0].startswith("cannot measure"), problems

    def test_no_held_file_cannot_measure(self):
        problems = collect_problems({"unit: tests/unit": {"x.py"}}, ["tests/e2e/test_real.py"], self.COUNTED)
        assert problems[-1].startswith("cannot measure"), problems


def test_a_module_with_no_test_is_collected(tmp_path):
    """The probe reads modules, not items: on a scratch project a support
    module that holds no test is collected by the call over its directory,
    as a job collects it, and a pattern word is expanded as failglob does."""
    project = tmp_path / "project"
    (project / "tests" / "a").mkdir(parents=True)
    (project / "tests" / "a" / "test_one.py").write_text("def test_one():\n    pass\n", encoding="utf-8")
    (project / "tests" / "a" / "test_one_support.py").write_text("HELPER = 1\n", encoding="utf-8")
    (project / "tests" / "a" / "test_zed.py").write_text("def test_zed():\n    pass\n", encoding="utf-8")
    calls = [
        {"job": "unit", "dirs": ["tests/a/test_[a-o]*.py"], "ignores": []},
        {"job": "unit", "dirs": ["tests/a/test_[p-z]*.py"], "ignores": []},
    ]
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    collected = collect(calls, scratch, root=project)
    assert collected == {
        "unit: tests/a/test_[a-o]*.py": {"tests/a/test_one.py", "tests/a/test_one_support.py"},
        "unit: tests/a/test_[p-z]*.py": {"tests/a/test_zed.py"},
    }, collected


def test_a_pattern_that_matches_nothing_cannot_measure(tmp_path):
    call = {"job": "unit", "dirs": ["tests/none/test_[a-z]*.py"], "ignores": []}
    try:
        call_arguments(call, tmp_path)
    except AssertionError as exc:
        assert str(exc).startswith("cannot measure") and "failglob" in str(exc), exc
    else:
        raise AssertionError("a pattern that matches nothing passed")


def test_collect(tmp_path):
    """The live verdict: every test file of the tree under a directory ci.yml
    counts is collected by exactly one of its pytest calls."""
    doc = CIW.load_ci()
    testpaths = CIW.pyproject_testpaths()
    calls = unique_calls(CIW.pytest_calls(doc, testpaths))
    assert calls, "ci.yml has no pytest call: cannot measure"
    collected = collect(calls, tmp_path)
    counted = counted_directories(calls, testpaths)
    problems = collect_problems(collected, tracked_test_files(), counted)
    assert problems == [], "\n".join(problems)
    own = "tests/lint/test_lint_close_ci.py"
    assert [label for label, modules in collected.items() if own in modules] == [
        label for label in collected if label.startswith("static:")
    ], "this file is collected by the static job's call alone"
