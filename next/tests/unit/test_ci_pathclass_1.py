"""Every walk the hook runner drives with a tool call's path asks ``os.path``.

On Python 3.11 to 3.13 the pathlib predicates raise ``OSError``
``ENAMETOOLONG`` where Python 3.14 answers ``False``; the hook entry over
Read, Write, Edit, Grep and Glob of a path whose one component is past the
file-name limit exited 1 with a traceback before any rule ran (the findings
ci-longname-C1-1 and ci-longname-C1-2; the round ci-pathclass). Each
function this round repaired is held here twice: its answers under
predicates made to behave as 3.11's do (monkeypatched at
:class:`pathlib.Path`), and the hook entry as a child under a real Python
3.11, 3.12 or 3.13 when one is installed. One test holds the breaks table
of the round, whose ``old`` texts must stand in their files exactly once.
"""

from __future__ import annotations

import errno
import json
import os
import subprocess
from pathlib import Path

import pytest

from vsdd import project
from vsdd.hooks import edits, gitfs
from vsdd.hooks.edits import EditUnreadable
from vsdd.hooks.model import Ctx

from tests.tree import tree_path

NEXT = Path(__file__).resolve().parents[2]
HOOK_ENTRY = NEXT / "plugins" / "vsdd-factory" / "py" / "hook.py"
BREAKS_TABLE = NEXT / "tests" / "unit" / "ci_pathclass_breaks.json"

#: One component over every filesystem's file-name limit (255 bytes).
_LONG_WORD = "w" * 300

_REAL_EXISTS = Path.exists
_REAL_IS_FILE = Path.is_file
_REAL_IS_DIR = Path.is_dir
_REAL_IS_SYMLINK = Path.is_symlink
_REAL_STAT = Path.stat


def _over_the_name_limit(path) -> bool:
    """Whether a component of ``path`` is past the 255-byte file-name limit."""
    for part in Path(path).parts:
        if len(part.encode("utf-8", "surrogateescape")) > 255:
            return True
    return False


def _predicates_as_python_3_11(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make the pathlib predicates raise ``ENAMETOOLONG`` the way Python 3.11
    to 3.13 do for a component past the file-name limit; every other path is
    answered by the real predicate."""

    def as_3_11(predicate):
        def one(self, *args, **kwargs):
            if _over_the_name_limit(self):
                raise OSError(
                    errno.ENAMETOOLONG, os.strerror(errno.ENAMETOOLONG), str(self)
                )
            return predicate(self, *args, **kwargs)

        return one

    monkeypatch.setattr(Path, "exists", as_3_11(_REAL_EXISTS))
    monkeypatch.setattr(Path, "is_file", as_3_11(_REAL_IS_FILE))
    monkeypatch.setattr(Path, "is_dir", as_3_11(_REAL_IS_DIR))
    monkeypatch.setattr(Path, "is_symlink", as_3_11(_REAL_IS_SYMLINK))
    monkeypatch.setattr(Path, "stat", as_3_11(_REAL_STAT))


def _factory_project(tmp_path: Path) -> Path:
    """One factory project with a ``.git`` directory, file-backed."""
    root = tmp_path / "factory-project"
    (root / ".factory").mkdir(parents=True)
    (root / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    (root / ".git").mkdir()
    return root


def _linked_worktree_project(tmp_path: Path) -> tuple[Path, Path]:
    """A main checkout and a linked worktree of it, file-backed.

    The main holds the initialised ``.factory`` and a real-looking ``.git``
    directory; the worktree holds only the ``.git`` pointer file in the form
    git writes, so ``find_project_root`` of a path below the worktree is
    answered by the main checkout through ``_worktree_main``."""
    main = tmp_path / "main-checkout"
    (main / ".factory").mkdir(parents=True)
    (main / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    git_dir = main / ".git"
    git_dir.mkdir()
    (git_dir / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    (git_dir / "objects").mkdir()
    (git_dir / "refs").mkdir()
    (git_dir / "worktrees" / "S-9.01").mkdir(parents=True)
    worktree = main / ".worktrees" / "S-9.01"
    worktree.mkdir(parents=True)
    (worktree / ".git").write_text(
        f"gitdir: {git_dir / 'worktrees' / 'S-9.01'}\n", encoding="utf-8"
    )
    return main, worktree


def _git_project(tmp_path: Path) -> Path:
    """One project whose ``.git`` is a directory git's own test accepts."""
    root = tmp_path / "git-project"
    (root / ".git").mkdir(parents=True)
    (root / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    (root / ".git" / "objects").mkdir()
    (root / ".git" / "refs").mkdir()
    return root


# --- the repaired walks under predicates as 3.11's -------------------------------


def test_find_project_root_answers_when_predicates_raise(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """``find_project_root`` answers the project and does not raise for a
    word past the file-name limit: the runner reaches its walk with the
    call's own target (ci-longname-C1-1)."""
    _predicates_as_python_3_11(monkeypatch)
    root = _factory_project(tmp_path)
    main, worktree = _linked_worktree_project(tmp_path)

    word = root / _LONG_WORD / "note.md"
    assert project.find_project_root(word) == root
    below_worktree = worktree / _LONG_WORD / "note.md"
    assert project.find_project_root(below_worktree) == main


def test_find_state_dir_answers_when_predicates_raise(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """``find_state_dir`` answers the state directory and does not raise for
    the same word (ci-longname-C1-1)."""
    _predicates_as_python_3_11(monkeypatch)
    root = _factory_project(tmp_path)

    word = root / _LONG_WORD / "note.md"
    assert project.find_state_dir(word) == root / ".factory"


def test_is_initialised_answers_when_predicates_raise(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """``is_initialised`` answers False and does not raise for a state
    directory carrying the long word (ci-longname-C1-1)."""
    _predicates_as_python_3_11(monkeypatch)
    root = _factory_project(tmp_path)

    assert project.is_initialised(root / _LONG_WORD) is False
    assert project.is_initialised(root / ".factory") is True


def test_worktree_main_answers_when_predicates_raise(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """``_worktree_main`` answers None and does not raise for a word past
    the file-name limit: the walk of ``find_project_root`` asks it of every
    ancestor (ci-longname-C1-1)."""
    _predicates_as_python_3_11(monkeypatch)
    root = _factory_project(tmp_path)

    word = root / _LONG_WORD / "note.md"
    assert project._worktree_main(word) is None


def test_containing_worktree_answers_when_predicates_raise(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """``containing_worktree`` answers None and does not raise for the word:
    ``detect`` and ``Ctx``'s worktree facts reach it with the call's path
    (ci-longname-C1-1)."""
    _predicates_as_python_3_11(monkeypatch)
    root = _factory_project(tmp_path)

    word = root / _LONG_WORD / "note.md"
    assert project.containing_worktree(word, root=root) is None


def test_branch_home_answers_when_predicates_raise(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """``_branch_home`` answers None and does not raise for the word:
    ``detect`` reaches its walk with the call's path (ci-longname-C1-1)."""
    _predicates_as_python_3_11(monkeypatch)
    root = _factory_project(tmp_path)

    word = root / _LONG_WORD / "note.md"
    assert project._branch_home(word) is None


def test_detect_answers_when_predicates_raise(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """``detect`` answers the governing project and does not raise for the
    word: ``Ctx.story_at`` and ``Ctx.spike_at`` hand it the call's ``where``
    (ci-longname-C1-1)."""
    _predicates_as_python_3_11(monkeypatch)
    root = _factory_project(tmp_path)

    detected = project.detect(root / _LONG_WORD / "note.md")
    assert detected is not None and detected.root == root


def test_ctx_where_answers_when_predicates_raise(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """``Ctx.where`` answers the word's directory and does not raise: the
    property asks ``target.is_dir`` of the call's own target
    (ci-longname-C1-2)."""
    _predicates_as_python_3_11(monkeypatch)
    root = _factory_project(tmp_path)
    word = root / _LONG_WORD / "note.md"
    ctx = Ctx(
        {
            "hook_event_name": "PreToolUse",
            "tool_name": "Read",
            "tool_input": {"file_path": str(word)},
            "cwd": str(root),
        },
        env={},
        mode="gate",
        root=str(root),
    )

    assert ctx.where == str(root / _LONG_WORD)


def test_gitfs_worktree_root_answers_when_predicates_raise(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """``gitfs.worktree_root`` answers the nearest ``.git`` ancestor and
    does not raise for the word: ``Ctx.branch_at`` and the merge-guard and
    write-scope rules reach its walk with the call's path
    (ci-longname-C1-2)."""
    _predicates_as_python_3_11(monkeypatch)
    root = _git_project(tmp_path)

    word = root / _LONG_WORD / "note.md"
    assert gitfs.worktree_root(word) == root


def test_edits_result_answers_when_predicates_raise(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """``edits.result`` of an Edit on the word answers by refusing the call
    (``no_file``) instead of raising (ci-longname-C1-2)."""
    _predicates_as_python_3_11(monkeypatch)
    root = _factory_project(tmp_path)
    word = root / _LONG_WORD / "note.md"

    with pytest.raises(EditUnreadable) as raised:
        edits.result("Edit", {"old_string": "a", "new_string": "b"}, word)
    assert raised.value.code == "no_file"


def test_edits_result_kind_answer_when_exists_lies(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The file-kind row of ``_edit`` answers ``file_unreadable`` and does
    not raise when the existence row let a long word through
    (ci-longname-C1-2)."""
    _predicates_as_python_3_11(monkeypatch)
    root = _factory_project(tmp_path)
    word = root / _LONG_WORD / "note.md"
    monkeypatch.setattr(edits.os.path, "exists", lambda _path: True)

    with pytest.raises(EditUnreadable) as raised:
        edits.result("Edit", {"old_string": "a", "new_string": "b"}, word)
    assert raised.value.code == "file_unreadable"


# --- the hook entry under a real old Python --------------------------------------


def _installed_old_python() -> str | None:
    """A real Python 3.11, 3.12 or 3.13 on this machine, or ``None``."""
    for spec in ("3.11", "3.12", "3.13"):
        try:
            done = subprocess.run(
                ["uv", "python", "find", "--no-python-downloads", spec],
                capture_output=True,
                text=True,
                timeout=60,
            )
        except (OSError, subprocess.TimeoutExpired):
            return None
        if done.returncode == 0 and done.stdout.strip():
            return done.stdout.strip().splitlines()[-1]
    return None


def test_hook_entry_over_every_tool_under_old_python(tmp_path: Path) -> None:
    """Under a real Python 3.11, 3.12 or 3.13 the hook entry runs the whole
    registry over Read, Write, Edit, Grep, Glob and Bash calls naming
    ``<project>/<300 characters>/x`` and allows each (exit 0, no traceback
    on stderr): the runner itself never crashes on a path a file system
    cannot hold (ci-longname-C1-1, ci-longname-C1-2)."""
    child_python = _installed_old_python()
    if child_python is None:
        pytest.skip(
            "no Python 3.11, 3.12 or 3.13 on this machine "
            "(uv python find --no-python-downloads)"
        )
    root = _factory_project(tmp_path)
    word = root / _LONG_WORD / "note.md"
    tools = {
        "Read": {"file_path": str(word)},
        "Write": {"file_path": str(word), "content": "ci-pathclass\n"},
        "Edit": {"file_path": str(word), "old_string": "a", "new_string": "b"},
        "Grep": {"path": str(word), "pattern": "x"},
        "Glob": {"path": str(word), "pattern": "**/*"},
        "Bash": {"command": "ls " + str(word)},
    }
    home = tmp_path / "home"
    cache = tmp_path / "xdg-cache"
    events = tmp_path / "events"
    for folder in (home, cache, events):
        folder.mkdir()
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in ("PYTHONPATH", "PYTHONHOME", "UV_PYTHON")
    }
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONSAFEPATH"] = "1"
    env["VSDD_FACTORY_ROOT"] = str(root)
    env["VSDD_EVENTS_DIR"] = str(events)
    env["HOME"] = str(home)
    env["XDG_CACHE_HOME"] = str(cache)

    outcomes = {}
    for tool, tool_input in tools.items():
        payload = {
            "hook_event_name": "PreToolUse",
            "tool_name": tool,
            "session_id": "sess_ci_pathclass",
            "cwd": str(root),
            "permission_mode": "default",
            "tool_input": tool_input,
        }
        done = subprocess.run(
            [child_python, "-B", str(HOOK_ENTRY), "gate"],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            cwd=str(root),
            env=env,
            timeout=300,
        )
        outcomes[tool] = (done.returncode, done.stderr[-300:])

    for tool, (code, stderr) in outcomes.items():
        assert code == 0, f"{tool}: exit {code}: {stderr}"
        assert "Traceback" not in stderr, f"{tool}: {stderr}"


# --- the round's breaks table ----------------------------------------------------


def test_every_break_old_stands_once_in_its_file() -> None:
    """Each break of the round's table names an ``old`` that stands in its
    file exactly once, so the tool can apply the break and put the file
    back."""
    table = json.loads(BREAKS_TABLE.read_text(encoding="utf-8"))
    assert isinstance(table, list) and table
    for entry in table:
        text = tree_path(entry["file"]).read_text(encoding="utf-8")
        assert text.count(entry["old"]) == 1, entry["id"]


def test_breaks_table_shape() -> None:
    """Every break carries the fields the tool reads; none is a syntax
    error in disguise (``old`` and ``new`` differ, tests are named)."""
    table = json.loads(BREAKS_TABLE.read_text(encoding="utf-8"))
    seen = set()
    for entry in table:
        assert all(key in entry for key in ("id", "file", "old", "new", "tests")), entry
        assert entry["old"] != entry["new"], entry["id"]
        assert entry["tests"], entry["id"]
        assert entry["id"] not in seen, entry["id"]
        seen.add(entry["id"])
