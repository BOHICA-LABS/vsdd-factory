"""The close-out round co-late-hooks-gates: the holds its own changes stand
under, one per entry that asks for a guard, and one over the table of breaks
(``each break's ``old`` stands in its file exactly once``, the count the
breaks tool applies it by). The findings: WB-observe-2 (``vsdd explain``
reads ``vsdd.events.events_dir_of``, and the observe reader keeps its own
day walk, which refuses what it cannot read), ci2-tests-C1-3 (the gitfs
docstring names no one git version's sentence), co-gate-release-C1-1 (the
mutation part row has one home in every import order), fix-no-abbrev-C1-3
and ORCH-127 (the recorder knows the driver's launch shape)."""

from __future__ import annotations

import argparse
import inspect
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

NEXT = Path(__file__).resolve().parents[2]
ROOT = Path(__file__).resolve().parents[3]
PLUGIN_PY = NEXT / "plugins" / "vsdd-factory" / "py"
BREAKS = NEXT / "tests" / "unit" / "co_late_hooks_gates_breaks.json"


def test_readers_call_the_public_names(monkeypatch):
    """WB-observe-2, part 4: ``cmd_explain`` asks the public
    ``vsdd.events.events_dir_of`` — not the ``hooks.main`` indirection. The
    public name is spied while the indirection is poisoned: the runner
    import put back fails this test. It holds explain alone: the day walk
    is the reader's own on purpose — the writer's ``EventLog.days`` never
    raises and skips a non-regular entry, and this reader must refuse what
    it cannot read — held by ``test_day_walk_refuses_what_it_cannot_read``."""
    from vsdd.cli import cmd_explain
    import vsdd.events

    seen = {"dir_of": 0}
    real_dir_of = vsdd.events.events_dir_of

    def spy_dir_of(environ, project_root):
        seen["dir_of"] += 1
        return real_dir_of(environ, project_root)

    def poison(environ, project_root):
        raise AssertionError("the hooks.main indirection was read")

    monkeypatch.setattr(vsdd.events, "events_dir_of", spy_dir_of)
    monkeypatch.setattr("vsdd.hooks.main.events_dir_of", poison)

    reply = cmd_explain._run(
        SimpleNamespace(environ={}, root=""),
        argparse.Namespace(block_id=None, last=True),
    )
    assert reply.ok is False  # the negative answer, the public name asked
    assert seen["dir_of"] == 1, "the events directory did not come from vsdd.events"


def test_gitfs_docstring_names_no_version_sentence():
    """ci2-tests-C1-3: the docstring of ``gitfs.git_dir`` describes a pointer
    git refuses without quoting one git version's sentence — the words vary
    between versions (2.56.1's is not 2.48's), the reading does not."""
    from vsdd.hooks import gitfs

    doc = inspect.getdoc(gitfs.git_dir)
    assert doc is not None
    assert "not a git repository" not in doc
    assert "wording varies" in doc


def test_row_is_one_object_in_both_import_orders():
    """co-gate-release-C1-1: however the two modules are ordered, the
    mutation part row is one object — ``baseline.PARTS[-1]`` IS
    ``checks.baseline_part.ROW``, not the second ``PartRow`` the outer ask
    of the old order built over the re-entrant import's — and a fresh
    process importing ``checks.baseline_part`` first still exits 0."""
    environment = dict(
        os.environ,
        PYTHONPATH=str(PLUGIN_PY),
        PYTHONDONTWRITEBYTECODE="1",
    )
    orders = (
        (
            "baseline_part first",
            "import vsdd.gates.checks.baseline_part as bp; bp.ROW; "
            "from vsdd.gates import baseline; "
            "assert baseline.PARTS[-1] is bp.ROW",
        ),
        (
            "baseline first",
            "from vsdd.gates import baseline; "
            "import vsdd.gates.checks.baseline_part as bp; bp.ROW; "
            "assert baseline.PARTS[-1] is bp.ROW",
        ),
    )
    for name, code in orders:
        done = subprocess.run(
            [sys.executable, "-B", "-c", code],
            capture_output=True,
            text=True,
            env=environment,
            timeout=120,
        )
        assert done.returncode == 0, (name, done.stderr)


def test_each_break_old_stands_once_in_its_file():
    """The table of breaks is applicable: each break's ``old`` stands in its
    file exactly once, the count the breaks tool applies it by, and no
    break replaces its text with itself."""
    table = json.loads(BREAKS.read_text(encoding="utf-8"))
    assert len(table) > 0, "the table of breaks is empty"
    seen = set()
    for entry in table:
        identifier = entry["id"]
        assert identifier not in seen, f"two breaks are named {identifier}"
        seen.add(identifier)
        text = (ROOT / entry["file"]).read_text(encoding="utf-8")
        count = text.count(entry["old"])
        assert count == 1, (
            f"{identifier}: old stands {count} times in {entry['file']}, not once"
        )
        assert entry["old"] != entry["new"], f"{identifier}: old and new are the same"
        assert entry["tests"], f"{identifier}: names no test"


def test_day_walk_refuses_what_it_cannot_read(tmp_path):
    """WB-observe-2, the difference the reader's own walk holds, named in
    the outcome: a directory that cannot be listed raises
    ``LogUnreadable`` whose ``path`` is the directory, and a non-regular
    entry spelled like a daily file is refused by ``read`` — the writer's
    ``EventLog.days`` answers ``[]`` for the unlistable directory and skips
    the entry (that delegated body is the break
    ``wb-observe-days-delegated``). Case one alone is guarded for root, who
    skips only the mode-000 directory: a mode-000 directory is readable for
    the superuser, and case two, the sub-directory daily entry, needs no
    permission and runs for every user."""
    from vsdd.observe import log as obslog
    from vsdd.observe.log import LogUnreadable

    directory = tmp_path / "events"
    directory.mkdir()
    (directory / "2026-11-24.jsonl").write_text("{}\n", encoding="utf-8")

    if os.geteuid() != 0:
        directory.chmod(0o000)
        try:
            with pytest.raises(LogUnreadable) as unreadable:
                obslog.read(directory)
            assert unreadable.value.path == directory
        finally:
            directory.chmod(0o755)

    subdirectory = directory / "2026-11-25.jsonl"
    subdirectory.mkdir()
    with pytest.raises(LogUnreadable) as unreadable:
        obslog.read(directory)
    assert unreadable.value.path == subdirectory
