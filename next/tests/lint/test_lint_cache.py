"""ORCH-19's session hook, as a fixture (WR-lint-2, WR-lint-C1-1): the
redirect in pytest_configure, the measuring in pytest_sessionfinish, and the
verdicts -- a write under the session cache passes, a foreign write passes, a
write mirroring this checkout or a temporary folder of pytest fails, an
unmeasurable (mode 000) mirroring folder fails, the launcher environments use
the test's own folder against a sentinel, the session's cache folder is
removed, a child session that leaks against its own temporary number fails,
one that leaks against another run's number passes (fix-lint-C1-1), one that
leaks nothing leaves one numbered folder (WR-lint-C2-1), and a getbasetemp
that raises is not swallowed."""

from __future__ import annotations

import getpass
import importlib.util
import os
import pytest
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


_CHILD_CONFTEST = '''\
"""Child session: the suite's own hook, loaded from the shipped file."""
import importlib.util

_spec = importlib.util.spec_from_file_location("child_vsdd_suite_conftest", {conftest!r})
_mod = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(_mod)

pytest_configure = _mod.pytest_configure
pytest_sessionfinish = _mod.pytest_sessionfinish
'''

_LEAK_TEST = '''\
import os
from pathlib import Path


def test_a_copy_compiles_against_the_real_cache(tmp_path):
    # The defeat of the redirect: the run's temporary plugin copy is
    # compiled where the real cache folder can see it, mirroring this very
    # tmp_path. The real cache root travels in a key the hook does not
    # point elsewhere.
    root = Path(os.environ["VSDD_TEST_REAL_CACHE"]) / "vsdd-factory" / "pycache"
    mirror = root.joinpath(*tmp_path.absolute().parts[1:], "plugin", "py", "vsdd")
    mirror.mkdir(parents=True, exist_ok=True)
    (mirror / "__init__.cpython-312.pyc").write_bytes(b"")
'''

_FOREIGN_LEAK_TEST = '''\
import os
from pathlib import Path


def test_another_runs_number_leaks(tmp_path_factory):
    # Another run's numbered basetemp, a sibling of this run's own under the
    # same pytest-of-<user> holder: a leak against it is not this run's to
    # answer for. The real cache root travels in a key the hook does not
    # point elsewhere.
    holder = tmp_path_factory.getbasetemp().parent
    root = Path(os.environ["VSDD_TEST_REAL_CACHE"]) / "vsdd-factory" / "pycache"
    mirror = root.joinpath(
        *(holder / "pytest-999999" / "test_x0" / "plugin" / "py" / "vsdd").absolute().parts[1:]
    )
    mirror.mkdir(parents=True, exist_ok=True)
    (mirror / "__init__.cpython-312.pyc").write_bytes(b"")
'''

_USER_TEST = '''\
def test_uses_the_tmp_path_fixture(tmp_path):
    (tmp_path / "keep.txt").write_text("")
'''


def _child_session(tmp_path: Path, files: dict[str, str], args: list[str] | None = None, **env_keys: str):
    """One child pytest session: the suite's own interpreter with -B, in a
    room of its own under tmp_path, carrying the suite's hook. ``args``
    carries extra pytest arguments, placed before ``.`` (fix-lint-C2-1).
    Nothing the child touches points at the person's real cache folder: the
    session's cache keys are given here, under tmp_path, and the hook's
    redirect keeps the child's own writes on top of that."""
    room = tmp_path / "room"
    room.mkdir()
    (room / "conftest.py").write_text(
        _CHILD_CONFTEST.format(conftest=str(NEXT / "tests" / "conftest.py")),
        encoding="utf-8",
    )
    for name, text in files.items():
        (room / name).write_text(text, encoding="utf-8")
    env = dict(os.environ)
    env.update(env_keys)
    return subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", *(args or []), "."],
        cwd=str(room), env=env, capture_output=True, text=True, timeout=300,
        stdin=subprocess.DEVNULL,
    )


def test_a_child_session_leaking_against_its_own_temp_number_fails(tmp_path):
    # WR-lint-2 (b) and ORCH-19, measured on a real run: the hook takes the
    # temporary root from pytest's own factory -- the numbered folder the
    # run's tmp_path fixtures really use -- so a leak that mirrors it is
    # seen and fails the child's run. With the hook's private TempPathFactory
    # back, the child measured a second, empty number and exited 0.
    temproot = tmp_path / "temproot"
    temproot.mkdir()
    scratch = tmp_path / "cache-home"
    result = _child_session(
        tmp_path,
        {"test_leak.py": _LEAK_TEST},
        XDG_CACHE_HOME=str(scratch),
        PYTEST_DEBUG_TEMPROOT=str(temproot),
        TMPDIR=str(tmp_path),
        VSDD_TEST_REAL_CACHE=str(scratch),
    )
    assert result.returncode == 1, result.stdout + result.stderr
    assert "FAIL cache-folder" in result.stdout, result.stdout
    # the leak the child saw is the one planted in the scratch stand-in:
    # nothing of the child reached for the person's own cache folder.
    leaked = list(scratch.rglob("*.pyc"))
    assert leaked and all(scratch in p.parents for p in leaked), leaked


def test_a_child_session_ignores_a_leak_against_another_runs_number(tmp_path):
    # fix-lint-C1-1: what the trylast order buys is the precise number. A
    # leak against ANOTHER run's number -- a sibling of this run's basetemp
    # under the same pytest-of-<user> holder -- mirrors outside this run's
    # measured subtrees and passes. With the trylast order gone, the hook
    # reads no factory and falls back to the coarse holder, the sibling
    # lands inside the measured mirror and the child exits 1.
    temproot = tmp_path / "temproot"
    temproot.mkdir()
    scratch = tmp_path / "cache-home"
    result = _child_session(
        tmp_path,
        {"test_foreign_leak.py": _FOREIGN_LEAK_TEST},
        XDG_CACHE_HOME=str(scratch),
        PYTEST_DEBUG_TEMPROOT=str(temproot),
        TMPDIR=str(tmp_path),
        VSDD_TEST_REAL_CACHE=str(scratch),
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "FAIL cache-folder" not in result.stdout, result.stdout
    # the leak the child planted is the one in the scratch stand-in: nothing
    # of the child reached for the person's own cache folder.
    leaked = list(scratch.rglob("*.pyc"))
    assert leaked and all(scratch in p.parents for p in leaked), leaked


def test_a_raising_getbasetemp_takes_no_silent_fallback():
    # fix-lint-C1-1 (2): only an ABSENT factory falls back to the coarse
    # pytest-of-<user> root, as _temp_roots's docstring says; a factory that
    # raises -- an OSError from getbasetemp, say -- fails loudly. With the
    # except back at Exception, the OSError is swallowed and the coarse
    # fallback answers.
    class _RaisingFactory:
        def getbasetemp(self):
            raise OSError("denied")

    class _Config:
        option = None
        _tmp_path_factory = _RaisingFactory()

    with pytest.raises(OSError):
        CT._temp_roots(_Config())


def test_a_child_session_reserves_one_numbered_temp_folder(tmp_path):
    # WR-lint-C2-1: the hook reads pytest's own factory instead of building
    # one, so the child reserves no second, empty numbered basetemp beside
    # the one its tmp_path fixtures use. With the private factory back, the
    # temproot holds two numbered folders when the run is done.
    temproot = tmp_path / "temproot"
    temproot.mkdir()
    result = _child_session(
        tmp_path,
        {"test_user.py": _USER_TEST},
        PYTEST_DEBUG_TEMPROOT=str(temproot),
        TMPDIR=str(tmp_path),
    )
    assert result.returncode == 0, result.stdout + result.stderr
    holder = temproot / f"pytest-of-{getpass.getuser()}"
    # pytest 8.4 lays a pytest-current symlink beside the numbered folders;
    # the count is of the numbered folders themselves.
    numbered = sorted(p.name for p in holder.iterdir() if p.is_dir() and not p.is_symlink())
    assert len(numbered) == 1, numbered


def test_a_child_session_with_a_given_basetemp_leaking_against_its_tmp_path_fails(tmp_path):
    # fix-lint-C2-1: a session given --basetemp is measured by its own given
    # folder. The child plants a .pyc mirroring the tmp_path the run was
    # given; the guard fails the run with FAIL cache-folder. With
    # conftest._temp_roots' first branch gutted ('return [Path(basetemp)]'
    # made 'return []'), the given folder is not measured, the child exits 0
    # and this test fails.
    scratch = tmp_path / "cache-home"
    temproot = tmp_path / "temproot"
    temproot.mkdir()
    basetemp = tmp_path / "bt"
    result = _child_session(
        tmp_path,
        {"test_leak.py": _LEAK_TEST},
        args=[f"--basetemp={basetemp}"],
        XDG_CACHE_HOME=str(scratch),
        VSDD_TEST_REAL_CACHE=str(scratch),
        PYTEST_DEBUG_TEMPROOT=str(temproot),
        TMPDIR=str(tmp_path),
    )
    assert result.returncode == 1, result.stdout + result.stderr
    assert "FAIL cache-folder" in result.stdout, result.stdout
    # every planted .pyc lies in the scratch stand-in, none in the person's
    # own cache folder
    leaked = list(scratch.rglob("*.pyc"))
    assert leaked and all(scratch in p.parents for p in leaked), leaked
