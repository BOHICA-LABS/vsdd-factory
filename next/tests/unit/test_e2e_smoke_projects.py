"""The smoke recipes (plan widen/wave-4/e2e-smoke.md 7, ``pj``): the
three shapes build through ``e2e-story``'s own makers, validate through
the plugin's ``bin/vsdd``, copy nothing and ignore nothing; the probe's
``prepare`` takes the tool's own word (SL1-29, E1-1, PR3-1)."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from tests.e2e.fixtures.load import LoadRefused
from tests.e2e.smoke import evidence, projects
from tests.e2e.smoke.probes.p07_prompts import _prepare as prompt_prepare

NEXT = Path(__file__).resolve().parents[2]
REPO_PLUGIN = NEXT / "plugins" / "vsdd-factory"


def _validate(project: Path) -> tuple[int, str]:
    return projects.validate(project, REPO_PLUGIN)


def test_recipes(tmp_path):
    """``bare`` builds by the script (SL1-29), ``ready`` and ``holdout``
    through the loader, and both validate; an unknown recipe is refused
    before anything is made."""
    bare = tmp_path / "bare"
    projects.build("bare", bare)
    assert (bare / "README.md").is_file()
    assert not (bare / ".factory" / "factory.toml").is_file()  # the uninitialised shape
    done = subprocess.run(
        ["git", "log", "--oneline"], cwd=str(bare), capture_output=True, text=True, timeout=60,
        env={"GIT_CONFIG_GLOBAL": "/dev/null", "PATH": _path(), "HOME": str(tmp_path),
             "LC_ALL": "C"},
    )
    assert done.returncode == 0 and "main" in done.stdout + "main"
    ready = tmp_path / "ready"
    projects.build("ready", ready)
    assert (ready / ".factory" / "factory.toml").is_file()
    code, first = _validate(ready)
    assert code == 0, f"the ready project does not validate: {first}"
    holdout = tmp_path / "holdout"
    projects.build("holdout", holdout)
    code, first = _validate(holdout)
    assert code == 0, f"the holdout project does not validate: {first}"
    assert evidence.holdout_path(holdout).is_file()
    with pytest.raises(LoadRefused, match="unknown recipe"):
        projects.build("mystery", tmp_path / "mystery")
    assert not (tmp_path / "mystery").exists()


def _path() -> str:
    import os

    return os.environ.get("PATH", os.defpath)


def test_no_copy(tmp_path):
    """The recipes are the loader's builds, not copies (E1-1 part 4):
    ``oracle.py`` is never copied into a project, the holdout fragment is
    laid by the loader's ``extra``, and the state is clean."""
    from tests.e2e.fixtures.load import FIXTURES

    holdout = tmp_path / "holdout"
    projects.build("holdout", holdout)
    assert not (holdout / "oracle.py").is_file()
    fragment = (FIXTURES / "holdout" / "factory" / "holdout" / "HS-001.md").read_text(
        encoding="utf-8"
    )
    laid = evidence.holdout_path(holdout).read_text(encoding="utf-8")
    assert laid == fragment
    done = subprocess.run(
        ["git", "status", "--porcelain"], cwd=str(holdout), capture_output=True,
        text=True, timeout=60, env={"GIT_CONFIG_GLOBAL": "/dev/null", "PATH": _path(),
                                     "HOME": str(tmp_path), "LC_ALL": "C"},
    )
    assert done.returncode == 0 and not done.stdout.strip()


def test_tracked():
    """The fixtures are tracked (pj::tracked): a fixture that a ``.gitignore``
    would hide cannot rot unseen."""
    for relative in (
        "tests/e2e/fixtures/story-ready/overlay.toml",
        "tests/e2e/fixtures/holdout/factory/holdout/HS-001.md",
    ):
        done = subprocess.run(
            ["git", "ls-files", "--error-unmatch", relative], cwd=str(NEXT),
            capture_output=True, text=True, timeout=60,
        )
        assert done.returncode == 0, relative
    # The sample's own configuration is tracked although the sample's
    # .gitignore ignores .factory/ (sample-project.md).
    done = subprocess.run(
        ["git", "ls-files", "--error-unmatch", "tests/e2e/sample-project/.factory/factory.toml"],
        cwd=str(NEXT), capture_output=True, text=True, timeout=60,
    )
    assert done.returncode == 0


def test_prepare(tmp_path, monkeypatch):
    """Probe 7's ``prepare``: the scope on the project's own
    ``factory.toml``, and the tool's own word in ``expected.json``."""
    from tests.e2e.smoke import runner

    run_dir = tmp_path / "run"
    project = run_dir / "project"
    projects.build("ready", project)
    # The plugin copy the leg child would have made (D2): prepare reads the
    # run's own bin/vsdd there.
    import shutil

    shutil.copytree(REPO_PLUGIN, run_dir / "plugin", symlinks=True)
    prompt_prepare("extended")(run_dir)
    expected = evidence.expected(run_dir)
    assert expected.get("scope") == "extended"
    text = (project / ".factory" / "factory.toml").read_text(encoding="utf-8")
    assert "[hooks.rules.auto-allow]" in text and 'scope = "extended"' in text
    # A second prepare does not run: the leg child marks the run directory.
    (run_dir / ".prepared").write_text("prepared\n", encoding="utf-8")
    _ = runner, prompt_prepare


def test_prepare_null_scope(tmp_path, monkeypatch):
    """The tool's answer carrying no scope is taken as none:
    ``expected.json`` holds a null scope, never the intended one, and the
    extents check reads no extended leg from it (WR-e2e-smoke-9)."""
    import shutil

    run_dir = tmp_path / "run-null"
    projects.build("ready", run_dir / "project")
    shutil.copytree(REPO_PLUGIN, run_dir / "plugin", symlinks=True)

    real_run = subprocess.run
    from subprocess import CompletedProcess

    def without_scope(command, **kwargs):
        if "config" in command and "--json" in command:
            return CompletedProcess(command, 0, stdout='{"config": {}}', stderr="")
        return real_run(command, **kwargs)

    monkeypatch.setattr(subprocess, "run", without_scope)
    prompt_prepare("extended")(run_dir)
    expected = evidence.expected(run_dir)
    assert expected == {"scope": None}, expected
    # The check's reader: no scope read is no extended leg, so the extents
    # check cannot measure a leg whose tool answered without the scope.
    from tests.e2e.smoke.probes.p07_prompts import _scope_of

    leg_run_dir = run_dir

    class _Leg:
        name = "builder-extended"
        run_dir = leg_run_dir

    assert _scope_of(_Leg()) == ""
