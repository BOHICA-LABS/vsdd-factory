"""Suite-wide fixtures.

Bytecode: the tests import the shipped package in place, and the plugin tree
must stay free of generated files (tools/check.py enforces that), so this
file turns bytecode writing off before any ``vsdd`` import.

Cache folder (ORCH-19): the real launcher keeps its bytecode under the
person's cache folder, in a tree that mirrors each source path, and every
temporary copy of the plugin is a new path, so a run of the tests would fill
it. pytest_configure points ``XDG_CACHE_HOME`` at a folder of the session's
own, so every child of the run -- one that starts the launcher through
tests/hooks/runner_helpers.py, and one that copies ``os.environ`` and
launches directly -- inherits a private cache. The session-finish hook then
fails the run when a test wrote under the real cache folder anyway. What it
measures is only what a write of this run could have produced (WR-lint-2):
the mirrored subtrees of this checkout's ``next/`` and of pytest's
temporary folder, each in its given and resolved spelling -- a write by
another process, another worktree's run or the person's own commands,
mirrors neither and fails nothing. A cache folder that cannot be measured
fails the run too. The session's own cache folder is removed at the finish
(WR-lint-C1-1): nothing of the run is left behind.
"""

import getpass
import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

sys.dont_write_bytecode = True

NEXT = Path(__file__).resolve().parents[1]

_SESSION: dict = {}


def _cache_root(cache_home: str | None = None) -> Path:
    home = cache_home if cache_home is not None else os.environ.get("XDG_CACHE_HOME")
    base = Path(home) if home else Path.home() / ".cache"
    return base / "vsdd-factory" / "pycache"


def _temp_roots(config) -> list[Path]:
    """The folder whose mirror holds the temporary plugin copies this run
    makes (the very case ORCH-19 names): the given basetemp when one is,
    else the numbered basetemp of pytest's own factory -- the one the
    ``tmp_path`` fixtures reuse, so the measured root is the folder the
    run's temporary copies really live in. That factory hangs off
    ``config._tmp_path_factory``, a private name of the pinned pytest; it
    is read here and nowhere else, and an absent one (a run that has no
    tmpdir plugin) falls back to the pytest-of-<user> root, coarse but
    whole. A concurrent run reserves another number, so its leaks are not
    measured here: the verdict of a run is about the run."""
    basetemp = getattr(getattr(config, "option", None), "basetemp", None)
    if basetemp:
        return [Path(basetemp)]
    try:
        return [config._tmp_path_factory.getbasetemp()]
    except AttributeError:
        temproot = Path(os.environ.get("PYTEST_DEBUG_TEMPROOT") or tempfile.gettempdir())
        return [temproot / f"pytest-of-{getpass.getuser()}"]


def _measured_bases(config) -> list[Path]:
    """The source paths whose mirrors under the real cache are measured:
    this checkout's ``next/`` and pytest's temporary folder, in the given and
    the resolved spelling (macOS answers /var and means /private/var)."""
    bases = [NEXT, NEXT.resolve()]
    for temp in _temp_roots(config):
        bases.extend([temp, temp.resolve()])
    return list(dict.fromkeys(bases))


def _mirror(root: Path, base: Path) -> Path:
    """The place under ``root`` where bytecode of ``base``'s sources lands:
    the prefix joined with the absolute path, leading separator dropped."""
    return root.joinpath(*base.absolute().parts[1:])


def _raise(error: OSError) -> None:
    raise error


def _snapshot(roots) -> dict:
    """mtime and size of the files under the mirrored subtrees. Only the
    subtrees a write of this run could have produced are walked (WR-lint-2
    a): the walk costs what this run wrote, not what the cache holds. An
    entry that cannot be read raises: a cache folder that cannot be measured
    fails the run, loudly."""
    state: dict = {}
    for subtree in roots:
        if not subtree.is_dir():
            continue
        for dirpath, _dirnames, filenames in os.walk(subtree, onerror=_raise):
            for name in filenames:
                path = os.path.join(dirpath, name)
                stat = os.stat(path)
                state[path] = (stat.st_mtime_ns, stat.st_size)
    return state


@pytest.hookimpl(trylast=True)
def pytest_configure(config) -> None:
    """Record the real cache root, then point ``XDG_CACHE_HOME`` at a folder
    of the session's own, so every child inherits a private cache. The hook
    runs trylast so that pytest's own temporary factory already hangs off
    the config when the measurement reads it (WR-lint-2): no factory of the
    hook's own is built, so the session reserves no numbered basetemp
    besides the one the ``tmp_path`` fixtures use (WR-lint-C2-1)."""
    _SESSION["real_root"] = _cache_root()
    _SESSION["roots"] = tuple(
        _mirror(_SESSION["real_root"], base) for base in _measured_bases(config)
    )
    _SESSION["session"] = Path(tempfile.mkdtemp(prefix="vsdd-session-cache-"))
    os.environ["XDG_CACHE_HOME"] = str(_SESSION["session"])
    try:
        _SESSION["before"] = _snapshot(_SESSION["roots"])
        _SESSION["before_error"] = None
    except OSError as exc:
        _SESSION["before"] = {}
        _SESSION["before_error"] = exc


def pytest_sessionfinish(session, exitstatus) -> None:
    if _SESSION.get("real_root") is None:
        return
    try:
        after = _snapshot(_SESSION.get("roots") or ())
        error = None
    except OSError as exc:
        error = exc
    before = _SESSION.get("before") or {}
    before_error = _SESSION.get("before_error")
    grew = {}
    if error is not None:
        print(f"\nFAIL cache-folder: the cache folder {_SESSION['real_root']} "
              f"cannot be measured: {error}")
    elif before_error is not None:
        print(f"\nFAIL cache-folder: the cache folder {_SESSION['real_root']} "
              f"could not be measured at the start: {before_error}")
    else:
        grew = {path: state for path, state in after.items() if before.get(path) != state}
        if grew:
            sample = sorted(grew)[:5]
            print(
                f"\nFAIL cache-folder: the run wrote {len(grew)} entrie(s) under the real cache "
                f"folder {_SESSION['real_root']} (ORCH-19): {sample}; start the launcher with an "
                "XDG_CACHE_HOME under the test's own temporary folder."
            )
    if grew or error is not None or before_error is not None:
        if exitstatus == 0:
            session.exitstatus = 1
    # WR-lint-C1-1: the session's own cache folder is removed, so a run
    # leaves nothing behind wherever its TMPDIR points.
    folder = _SESSION.pop("session", None)
    if folder is not None:
        shutil.rmtree(folder, ignore_errors=True)
