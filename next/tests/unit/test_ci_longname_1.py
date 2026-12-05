"""A word of a tool call past the file-name limit is not a crash (CI-1).

On Python 3.11 to 3.13 the pathlib predicates raise ``OSError``
``ENAMETOOLONG`` where Python 3.14 answers ``False``; the walk upward in
``vsdd.project`` must therefore ask ``os.path``, which answers ``False``
for every ``OSError`` on every Python the plugin supports, so that a long
word in an ordinary Bash call is classified by its place below the project
instead of refusing it ``policy_invalid`` (the hosted run 46810807935 of
the root workflow, 35 tests red on ubuntu py3.11 alone).

Three layers, as the launch entry orders them: the two project answers
under predicates made to behave as 3.11's do (monkeypatched at
:class:`pathlib.Path`), the hook entry as a child under a real Python
3.11, 3.12 or 3.13 when one is installed, and the breaks table of the
round, whose ``old`` texts must stand in their files exactly once.
"""

from __future__ import annotations

import errno
import json
import os
import subprocess
from pathlib import Path

import pytest

from vsdd import project

from tests.tree import tree_path

NEXT = Path(__file__).resolve().parents[2]
HOOK_ENTRY = NEXT / "plugins" / "vsdd-factory" / "py" / "hook.py"
BREAKS_TABLE = NEXT / "tests" / "unit" / "ci_longname_breaks.json"

#: One component over every filesystem's file-name limit (255 bytes).
_LONG_WORD = "w" * 300

_REAL_EXISTS = Path.exists
_REAL_IS_FILE = Path.is_file


def _over_the_name_limit(path) -> bool:
    """Whether a component of ``path`` is past the 255-byte file-name limit."""
    for part in Path(path).parts:
        if len(part.encode("utf-8", "surrogateescape")) > 255:
            return True
    return False


def _predicates_as_python_3_11(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make ``Path.exists``/``Path.is_file`` raise ``ENAMETOOLONG`` the way
    Python 3.11 to 3.13 do for a component past the file-name limit; every
    other path is answered by the real predicate."""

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


def _factory_project(tmp_path: Path) -> Path:
    """One factory project with a ``.git`` directory, file-backed."""
    root = tmp_path / "factory-project"
    (root / ".factory").mkdir(parents=True)
    (root / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    (root / ".git").mkdir()
    return root


# --- the project answers under predicates as 3.11's -----------------------------


def test_holding_worktree_root_answers_when_predicates_raise(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The walk upward answers the nearest ``.git`` ancestor and does not
    raise when the predicates behave as 3.11's do: a path that cannot be
    asked about is a path that is not there (CI-1)."""
    _predicates_as_python_3_11(monkeypatch)
    root = _factory_project(tmp_path)
    word = root / _LONG_WORD / "note.md"

    holding = project._holding_worktree_root(word)

    assert holding == root


def test_path_class_answers_when_predicates_raise(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """``path_class`` answers (a class name or ``None``) and does not raise
    for the same word under the same predicates: the read-walls rule takes
    the class of a long word instead of refusing it ``policy_invalid``
    (CI-1)."""
    _predicates_as_python_3_11(monkeypatch)
    root = _factory_project(tmp_path)
    word = root / _LONG_WORD / "note.md"

    answer = project.path_class(word, root=root)

    assert answer is None or isinstance(answer, str)


# --- the hook entry under a real old Python -------------------------------------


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


def test_hook_entry_allows_a_word_past_the_name_limit_under_old_python(
    tmp_path: Path,
) -> None:
    """Under a real Python 3.11, 3.12 or 3.13 the hook entry runs the whole
    registry over a Bash call whose word is 300 characters long and allows
    it (exit 0) — the shape of the twelve plus twelve parameters that ended
    red on ubuntu py3.11 in the hosted run."""
    child_python = _installed_old_python()
    if child_python is None:
        pytest.skip(
            "no Python 3.11, 3.12 or 3.13 on this machine "
            "(uv python find --no-python-downloads)"
        )
    root = _factory_project(tmp_path)
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "session_id": "sess_ci_longname",
        "cwd": str(root),
        "permission_mode": "default",
        "tool_input": {"command": "echo " + _LONG_WORD},
    }
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in ("PYTHONPATH", "PYTHONHOME", "UV_PYTHON")
    }
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONSAFEPATH"] = "1"
    env["VSDD_FACTORY_ROOT"] = str(root)
    env["VSDD_EVENTS_DIR"] = str(root / "events")

    done = subprocess.run(
        [child_python, "-B", str(HOOK_ENTRY), "gate"],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        cwd=str(root),
        env=env,
        timeout=300,
    )

    assert done.returncode == 0, done.stderr
    assert "policy_invalid" not in done.stderr, done.stderr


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
