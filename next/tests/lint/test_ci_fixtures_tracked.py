"""A fixture git ignores and does not track fails CI: ORCH-9 (tests T18 to T21).

Every job of ``ci.yml`` starts from a fresh checkout, so a file under
``tests/`` that git ignores and does not track is absent from every CI run and
from every clone: the same failure this file raises before the push (the unit
plan's section 3.4 carries the message a person acts on).  The sample
project's own ``.gitignore`` ignores ``.factory/`` and ``build/``, which is
why its ``factory.toml`` needed a forced add (T21) and why these fixtures are
easy to stumble into.
"""

from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]

# The closed exemption list (plan D10): a file whose every suspect part is one
# of these is an artefact of a test run on this machine, not a fixture.
CACHES = {
    "segments": ("__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache", ".venv", "node_modules"),
    "names": (".DS_Store",),
    "suffixes": (".pyc", ".pyo"),
}

_NOT_A_CHECKOUT = "not a git checkout: tracking cannot be told"


def _git_env(root: Path) -> dict:
    return {
        "LC_ALL": "C",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_NOSYSTEM": "1",
        "HOME": str(root),
        "PATH": str(Path(shutil.which("git")).resolve().parent) + os.pathsep + "/usr/bin:/bin",
    }


def _git(root: Path, *arguments: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *arguments], cwd=root, env=_git_env(root), stdin=subprocess.DEVNULL,
                          timeout=120, capture_output=True, text=True)


def _require_checkout(root: Path) -> None:
    """Skip only a plain directory; any other git failure is a loud failure (5.1 row 7, WR-ci-5)."""
    done = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=root, env=_git_env(root),
                          stdin=subprocess.DEVNULL, timeout=120, capture_output=True, text=True)
    if done.returncode != 0:
        if "not a git repository" in done.stderr:
            pytest.skip(_NOT_A_CHECKOUT)
        pytest.fail(f"git cannot read {root}: {done.stderr.strip()}")


def _exempt(relpath: str) -> bool:
    parts = relpath.split("/")
    if any(part in CACHES["segments"] for part in parts[:-1]):
        return True
    if parts[-1] in CACHES["names"]:
        return True
    return any(relpath.endswith(suffix) for suffix in CACHES["suffixes"])


def ignored_untracked(root: Path, pathspec: str = "tests") -> list[str]:
    """The files git ignores AND does not track, NUL-read and reported whole (plan 5.4 item 3)."""
    _require_checkout(root)
    done = _git(root, "ls-files", "--others", "--ignored", "--exclude-standard", "-z", "--", pathspec)
    assert done.returncode == 0, f"git ls-files failed under {root}: {done.stderr.strip()}"
    return [name for name in done.stdout.split("\0") if name]


def tracking_problems(root: Path, pathspec: str = "tests") -> list[str]:
    """One loud line per file under <pathspec> that git ignores and does not track."""
    return [
        f"{name}: git ignores this file and does not track it, so a fresh clone and every CI job "
        f"lack it. If a test reads it: git add -f -- {shlex.quote(name)} "
        f"(from the directory that holds pyproject.toml). "
        f"If it is output, delete it: tests build under tmp_path."
        for name in ignored_untracked(root, pathspec)
        if not _exempt(name)
    ]


def test_tests_tree_is_tracked() -> None:
    """T18: the real tests tree carries no ignored untracked fixture."""
    assert tracking_problems(NEXT) == [], "the tree a clone gets is the tree the tests read"


def _scratch_checkout(tmp_path: Path, name: str = "checkout") -> Path:
    scratch = tmp_path / name
    (scratch / "tests").mkdir(parents=True)
    done = _git(scratch, "init", "-q")
    assert done.returncode == 0, done.stderr
    return scratch


def test_ignored_fixture_and_remedy(tmp_path: Path) -> None:
    """T19: R1 and 3.4, with sample pröject/.factory/factory.toml; the remedy is a forced add."""
    scratch = _scratch_checkout(tmp_path)
    fixture = scratch / "tests" / "sample pröject" / ".factory"
    (fixture / "nested").mkdir(parents=True)
    # The nested ignore file, as the sample project's own is.
    (scratch / "tests" / "sample pröject" / ".gitignore").write_text(".factory/\n", encoding="utf-8")

    # The same input accepted first: nothing to report.
    assert tracking_problems(scratch) == []

    (fixture / "factory.toml").write_text("[plugin]\nname = \"vsdd-factory\"\n", encoding="utf-8")
    problems = tracking_problems(scratch)
    assert problems == [
        "tests/sample pröject/.factory/factory.toml: git ignores this file and does not track it, "
        "so a fresh clone and every CI job lack it. If a test reads it: "
        f"git add -f -- {shlex.quote('tests/sample pröject/.factory/factory.toml')} "
        "(from the directory that holds pyproject.toml). "
        "If it is output, delete it: tests build under tmp_path."
    ], problems

    # The remedy of the message: the forced add. A tracked file is not listed,
    # although it stays ignored (this is how the sample's factory.toml is kept).
    done = _git(scratch, "add", "-f", "--", "tests/sample pröject/.factory/factory.toml")
    assert done.returncode == 0, done.stderr
    assert tracking_problems(scratch) == []

    # WR-ci-13: a name with a quote gets a command that still parses and works.
    quoted_fixture = scratch / "tests" / "owen's.toml"
    quoted_fixture.write_text("fixture\n", encoding="utf-8")
    (scratch / "tests" / ".gitignore").write_text("owen's.toml\n", encoding="utf-8")
    problems = [line for line in tracking_problems(scratch) if "owen's" in line]
    assert len(problems) == 1, problems
    remedy = re.search(r"git add -f -- (.+?) \(from", problems[0]).group(1)
    done = subprocess.run(["sh", "-c", f"git add -f -- {remedy}"], cwd=scratch, env=_git_env(scratch),
                          stdin=subprocess.DEVNULL, timeout=120, capture_output=True, text=True)
    assert done.returncode == 0, f"the printed remedy does not parse: {remedy} ({done.stderr})"
    assert not any("owen's" in line for line in tracking_problems(scratch)), "the remedy tracked the file"

    # WR-ci-5: a plain directory is the one skip; git failing otherwise fails loudly.
    plain = tmp_path / "no-repository-here"
    plain.mkdir()
    with pytest.raises(pytest.skip.Exception):
        tracking_problems(plain)

    broken = _scratch_checkout(tmp_path, name="broken")
    (broken / ".git" / "index").write_bytes(b"abcd")  # shorter than a header: git cannot read it
    with pytest.raises((AssertionError, pytest.skip.Exception)) as taken:
        tracking_problems(broken)
    assert "index file smaller than expected" in str(taken.value), \
        "git failing otherwise is a loud failure, not the plain-directory skip"

    # WR-ci-C1-2: git failing before it ever reads the index -- a config it cannot
    # parse -- is the loud-failure branch of _require_checkout itself: a check
    # that passes because it could not measure is no check.
    broken_config = _scratch_checkout(tmp_path, name="broken-config")
    (broken_config / ".git" / "config").write_text("[core\nbad", encoding="utf-8")
    # Failed is caught to be distinguished: a skip here is the regression, and
    # the case must fail red, not ride green on a skipped outcome (WR-ci-C1-2).
    with pytest.raises((AssertionError, pytest.skip.Exception, pytest.fail.Exception)) as taken_config:
        tracking_problems(broken_config)
    assert taken_config.errisinstance(pytest.fail.Exception), \
        f"the bad-config git failure became {type(taken_config.value).__name__}: {taken_config.value!r}"
    assert "bad config line" in str(taken_config.value), str(taken_config.value)


def test_caches_exempt(tmp_path: Path) -> None:
    """T20: cache segments and bytecode suffixes are exempt; another ignored file is not."""
    scratch = _scratch_checkout(tmp_path)
    (scratch / ".gitignore").write_text("__pycache__/\n*.pyc\nbuild/\n", encoding="utf-8")
    (scratch / "tests" / "__pycache__").mkdir(parents=True)
    (scratch / "tests" / "__pycache__" / "a.pyc").write_bytes(b"\x00bytecode\x00")
    (scratch / "tests" / "build").mkdir(parents=True)
    (scratch / "tests" / "build" / "junit.xml").write_text("<testsuite/>\n", encoding="utf-8")

    problems = tracking_problems(scratch)
    assert problems == [
        "tests/build/junit.xml: git ignores this file and does not track it, so a fresh clone and "
        "every CI job lack it. If a test reads it: "
        f"git add -f -- {shlex.quote('tests/build/junit.xml')} "
        "(from the directory that holds pyproject.toml). "
        "If it is output, delete it: tests build under tmp_path."
    ], problems
    assert not any("__pycache__" in problem for problem in problems), "the pycache file is exempt"


def test_sample_config_tracked() -> None:
    """T21: ORCH-9 part 1. The sample's factory.toml is tracked (a forced add: CI-F5)."""
    _require_checkout(NEXT)
    done = _git(NEXT, "ls-files", "--error-unmatch", "tests/e2e/sample-project/.factory/factory.toml")
    assert done.returncode == 0, f"the sample's factory.toml is not tracked: {done.stderr.strip()}"
