"""ORCH-19's session hook, as a fixture (WR-lint-2, WR-lint-C1-1): the
redirect in pytest_configure, the measuring in pytest_sessionfinish, and the
verdicts -- a write under the session cache passes, a foreign write passes, a
write mirroring this checkout or a temporary folder of pytest fails, an
unmeasurable (mode 000) mirroring folder fails, the launcher environments use
the test's own folder against a sentinel, and the session's cache folder is
removed."""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]

_spec = importlib.util.spec_from_file_location("vsdd_conftest_module", NEXT / "tests" / "conftest.py")
CT = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(CT)

_ck_spec = importlib.util.spec_from_file_location("vsdd_check_cache", NEXT / "tools" / "check.py")
CK = importlib.util.module_from_spec(_ck_spec)
assert _ck_spec.loader is not None
_ck_spec.loader.exec_module(CK)

_rh_spec = importlib.util.spec_from_file_location(
    "vsdd_runner_helpers_cache", NEXT / "tests" / "hooks" / "runner_helpers.py"
)
RH = importlib.util.module_from_spec(_rh_spec)
assert _rh_spec.loader is not None
_rh_spec.loader.exec_module(RH)


class _FakeSession:
    def __init__(self):
        self.exitstatus = 0


def _configure(monkeypatch, tmp_path: Path) -> Path:
    """Configure the hook with the real cache under tmp_path/xdg; the session
    cache root comes back. Removing the hook's own session folder is the
    hook's job: every test here ends with pytest_sessionfinish."""
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg"))
    CT.pytest_configure(None)
    return Path(os.environ["XDG_CACHE_HOME"])


def _next_mirror_root() -> Path:
    """The walked subtree that mirrors this checkout's next/."""
    return CT._SESSION["roots"][0]


def _temp_mirror_root() -> Path:
    """The walked subtree that mirrors pytest's temporary folder."""
    for root in CT._SESSION["roots"]:
        if "pytest-of-" in str(root):
            return root
    raise AssertionError("no pytest temporary root among the measured subtrees")


def _plant(root: Path, *parts: str) -> Path:
    path = root
    for part in parts:
        path = path / part
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"")
    return path


def test_a_launch_into_the_session_cache_leaves_the_real_cache_unchanged(monkeypatch, tmp_path):
    session_cache = _configure(monkeypatch, tmp_path)
    # a launcher child honours the inherited XDG_CACHE_HOME: its bytecode
    # mirrors NEXT, under the session's folder.
    _plant(session_cache / "vsdd-factory" / "pycache", f"mirror-{NEXT}", "tests", "x.pyc")
    session = _FakeSession()
    CT.pytest_sessionfinish(session, 0)
    assert session.exitstatus == 0


def test_a_foreign_write_does_not_fail_the_run(monkeypatch, tmp_path):
    cache_home = tmp_path / "xdg"
    _configure(monkeypatch, tmp_path)
    # another process -- another worktree's run -- writes a path that mirrors
    # neither this checkout nor pytest's temporary folder.
    _plant(cache_home / "vsdd-factory" / "pycache", "someone", "elsewhere", "x.pyc")
    session = _FakeSession()
    CT.pytest_sessionfinish(session, 0)
    assert session.exitstatus == 0


def test_a_write_mirroring_this_checkout_fails_the_run(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path)
    _plant(_next_mirror_root(), "lost", "y.pyc")
    session = _FakeSession()
    CT.pytest_sessionfinish(session, 0)
    assert session.exitstatus == 1


def test_a_real_cache_entry_mirroring_a_pytest_temporary_folder_fails(monkeypatch, tmp_path):
    # WR-lint-2 (b): a temporary plugin copy -- the basetemp case ORCH-19
    # names -- mirrors into the real cache when a test defeats the redirect;
    # the run must measure it.
    _configure(monkeypatch, tmp_path)
    _plant(_temp_mirror_root(), "pytest-9", "test_copy0", "plugin", "py", "late.pyc")
    session = _FakeSession()
    CT.pytest_sessionfinish(session, 0)
    assert session.exitstatus == 1


def test_an_unreadable_mirroring_folder_fails_the_run(monkeypatch, tmp_path):
    # WR-lint-2 (d): a mirroring folder that cannot be read is measured
    # loudly; the old rglob swallowed the OSError and the run passed.
    _configure(monkeypatch, tmp_path)
    locked = _next_mirror_root() / "locked"
    locked.mkdir(parents=True)
    (locked / "secret.pyc").write_bytes(b"")
    locked.chmod(0o000)
    try:
        session = _FakeSession()
        CT.pytest_sessionfinish(session, 0)
    finally:
        locked.chmod(0o755)
    assert session.exitstatus == 1


def test_an_unmeasurable_cache_fails_the_run(monkeypatch, tmp_path):
    _configure(monkeypatch, tmp_path)
    original = CT._snapshot

    def broken(*args, **kwargs):
        raise OSError("denied")

    monkeypatch.setattr(CT, "_snapshot", broken)
    session = _FakeSession()
    CT.pytest_sessionfinish(session, 0)
    assert session.exitstatus == 1
    monkeypatch.setattr(CT, "_snapshot", original)


def test_launcher_env_uses_the_tests_own_folder_against_a_sentinel(monkeypatch, tmp_path):
    # WR-lint-2 (c): the assignment, not setdefault -- an inherited
    # XDG_CACHE_HOME must not win.
    monkeypatch.setenv("XDG_CACHE_HOME", "vsdd-sentinel-not-a-folder")
    env = CK.launcher_env(tmp_path)
    assert env["XDG_CACHE_HOME"] == str(tmp_path / ".cache")


_LAUNCH_CALLS: list = []


def _recording_fake_run(command, **kwargs):
    import subprocess

    _LAUNCH_CALLS.append(kwargs)
    return subprocess.CompletedProcess(command, 0, stdout="", stderr="")


def test_runner_helpers_launch_uses_the_tests_own_folder_against_a_sentinel(monkeypatch, tmp_path):
    # WR-lint-2 (c), the launch environment of tests/hooks/runner_helpers.py:
    # an inherited XDG_CACHE_HOME does not win; the test's own folder does --
    # and a key given in env wins over the helper's in the default mode too,
    # as the docstring's 'all three' says (widen-lint-r3-C1-2).
    monkeypatch.setattr(RH.subprocess, "run", _recording_fake_run)
    monkeypatch.setenv("XDG_CACHE_HOME", "vsdd-sentinel-not-a-folder")
    RH.launch("sh", tmp_path / "launch.sh", [], tmp_path)
    assert _LAUNCH_CALLS, "the launcher child was started"
    recorded = _LAUNCH_CALLS[-1]["env"]["XDG_CACHE_HOME"]
    assert recorded == str(tmp_path / ".factory" / "local" / "cache")

    RH.launch(
        "sh",
        tmp_path / "launch.sh",
        [],
        tmp_path,
        env={"XDG_CACHE_HOME": str(tmp_path / "named")},
    )
    named = _LAUNCH_CALLS[-1]["env"]["XDG_CACHE_HOME"]
    assert named == str(tmp_path / "named"), _LAUNCH_CALLS[-1]["env"]


def test_runner_helpers_launch_env_only_still_points_the_cache_at_the_project(
    monkeypatch, tmp_path
):
    # STACK-lint-1: with `env_only` the ORCH-19 key is set even though the
    # child inherits nothing -- no write into the person's cache -- and a key
    # given in ``env`` keeps its place over the helper's.
    monkeypatch.setattr(RH.subprocess, "run", _recording_fake_run)
    monkeypatch.setenv("XDG_CACHE_HOME", "vsdd-sentinel-not-a-folder")

    RH.launch("sh", tmp_path / "launch.sh", [], tmp_path, env_only=True)
    set_anyway = _LAUNCH_CALLS[-1]["env"]["XDG_CACHE_HOME"]
    assert set_anyway == str(tmp_path / ".factory" / "local" / "cache")

    RH.launch(
        "sh",
        tmp_path / "launch.sh",
        [],
        tmp_path,
        env={"XDG_CACHE_HOME": str(tmp_path / "named")},
        env_only=True,
    )
    named = _LAUNCH_CALLS[-1]["env"]["XDG_CACHE_HOME"]
    assert named == str(tmp_path / "named"), _LAUNCH_CALLS[-1]["env"]


def test_the_session_folder_is_removed_at_the_finish(monkeypatch, tmp_path):
    # WR-lint-C1-1: nothing of the session is left where its TMPDIR points.
    _configure(monkeypatch, tmp_path)
    folder = CT._SESSION["session"]
    assert folder.is_dir()
    session = _FakeSession()
    CT.pytest_sessionfinish(session, 0)
    assert not folder.exists()


def test_a_child_pytest_session_leaves_no_folder_behind(tmp_path):
    # WR-lint-C1-1, on the path of ordinary use: a real pytest run's session
    # folder is gone when the run is.
    scratch = tmp_path / "tmpdir"
    scratch.mkdir()
    env = dict(os.environ, TMPDIR=str(scratch))
    result = subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
         "--collect-only", "tests/lint/test_lint_homes.py"],
        cwd=str(NEXT), env=env, capture_output=True, text=True, timeout=300,
        stdin=subprocess.DEVNULL,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    left = list(scratch.glob("vsdd-session-cache-*"))
    assert not left, "the child's session cache folder is still there"
