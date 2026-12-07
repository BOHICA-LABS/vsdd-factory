"""The round co-final-product-96's own cases (the close-out's last product
and tests round, 2026-12-06).

The entry here is ORCH-875: the status report's own walk over the runs'
folder (``_push_part``, the briefing's push source) asked ``run_read`` for
every entry by its name, so a plain file among the runs that does not begin
with a dot — a ``Thumbs.db``, a file named like a run id — came back as the
loud ``unreadable`` problem of ``vsdd status`` and a ``Problem:`` line of
the briefing, with the fix ``restore the record from git or repair it``,
sending a person to restore a record that never was one. Measured on this
round's base 163bb96f through the real ``vsdd status --json`` on
2026-12-06: three stray plain files named ``unreadable`` each, exit code 0,
a run directory's own damaged record loud beside them. After the walk's
guard — an entry that is neither a directory nor a symlink is passed over,
the rule co-final-product-49's fix dc5ed108 gives ``runs_list``, word for
word; the close's own walk passes a plain file over too — the plain files
are no runs for the status either, the damaged record stays loud, and a
symlinked entry is read through as before. The break row
or875-stray-file-guard-taken-out in co_final_product_96_breaks.json takes
the guard out.
"""

from __future__ import annotations

import json
import os
import subprocess

import pytest

from vsdd.state import status_report


def _world_with_runs(tmp_path):
    """A mounted project whose runs' folder holds the strays the finding
    measured: two plain files (one named like a run id) and one run
    directory whose record does not parse, beside one healthy run."""
    from tests.unit.test_status_report import _mounted

    root = _mounted(tmp_path)
    from vsdd.state import runs as runs_store

    runs_store.run_open(root, workflow="spec", cycle="c-1", session="sess-96")
    directory = runs_store.runs_dir(root)
    (directory / "Thumbs.db").write_text("stub", encoding="utf-8")
    (directory / "r-20261206-1200-aa").write_text("stub", encoding="utf-8")
    corrupt = directory / "r-20261206-1300-bb"
    corrupt.mkdir()
    (corrupt / "run.json").write_text("{not json", encoding="utf-8")
    return root


def _real_status_json(root):
    """``bin/vsdd status --json`` as a real child process, the ordinary use
    of the tool: a fresh caller marker for the call, a scratch ``HOME``,
    and bytecode off, so no ``__pycache__`` lands under the plugin."""
    from tests.unit import story_ready
    from tests.unit.flags_project import BIN

    env = dict(os.environ)
    env["HOME"] = str(root.parent)
    env["VSDD_CALLER"] = story_ready.write_caller(root)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    done = subprocess.run(
        [str(BIN), "-C", str(root), "status", "--json"],
        capture_output=True, text=True, timeout=180, env=env, check=False,
    )
    assert done.returncode == 0, (done.stdout, done.stderr)
    return json.loads(done.stdout)


def test_plain_files_among_the_runs_are_no_unreadable_record(tmp_path):
    """ORCH-875: a ``Thumbs.db`` and a plain file named like a run id among
    the runs are no runs for the status either — the real
    ``vsdd status --json`` and the briefing name no ``unreadable`` for
    them, and the one ``unreadable`` left names the run directory whose
    ``run.json`` does not parse (5.1, a damaged record stays loud). On the
    base 163bb96f the same world named both plain files ``unreadable``
    beside the damaged record, three in all, with the fix ``restore the
    record from git or repair it`` (measured 2026-12-06)."""
    root = _world_with_runs(tmp_path)
    obj = _real_status_json(root)
    named = [p["text"] for p in obj["problems"] if p["code"] == "unreadable"]
    assert len(named) == 1, obj["problems"]
    assert "r-20261206-1300-bb" in named[0], named
    assert "Thumbs.db" not in named[0] and "1200-aa" not in named[0], named
    # the briefing prints the same from the one walk: the damaged record's
    # Problem line stands, and no `unreadable` line names a plain file (the
    # survey section's own problem about a stray is the base's answer,
    # unchanged by this round)
    text = status_report.briefing(root, "sess-96", "startup")
    problem_lines = [ln for ln in text.splitlines() if ln.startswith("Problem:")]
    assert any("r-20261206-1300-bb" in ln for ln in problem_lines), problem_lines
    unreadable_lines = [ln for ln in problem_lines if "cannot read" in ln]
    assert not any(
        "Thumbs.db" in ln or "r-20261206-1200-aa" in ln for ln in unreadable_lines
    ), unreadable_lines


def test_a_symlinked_run_entry_is_read_through(tmp_path):
    """ORCH-875's second shape: a symlinked entry among the runs is read as
    today — the guard passes it, and a damaged record behind the link is
    the loud ``unreadable`` naming the link's path, not a silence."""
    from vsdd.state import runs as runs_store

    root = _world_with_runs(tmp_path)
    record = runs_store.run_open(root, workflow="spec", cycle="c-1",
                                 session="sess-96")
    directory = runs_store.runs_dir(root)
    (directory / "r-linked-run").symlink_to(
        directory / record["id"], target_is_directory=True)
    (directory / record["id"] / "run.json").write_text("{not json", encoding="utf-8")
    obj = status_report.status(root)
    named = [p["text"] for p in obj["problems"] if p["code"] == "unreadable"]
    assert any("r-linked-run" in text for text in named), obj["problems"]


def test_a_symlink_to_a_plain_file_among_the_runs_is_read_through(tmp_path):
    """ORCH-875's third shape: a symlinked entry whose target is no
    directory is read through as today — an entry's own lstat answers
    S_ISDIR false for every link, so the guard's S_ISLNK operand is what
    keeps the walk from passing the entry over in silence. On the base
    163bb96f and on the mark alike, a link named like a run id that points
    at a plain file is the loud ``unreadable`` naming the link's path
    (measured 2026-12-06); the break row
    or875-symlink-to-plain-file-passed-over drops the operand."""
    from vsdd.state import runs as runs_store

    root = _world_with_runs(tmp_path)
    directory = runs_store.runs_dir(root)
    plain = tmp_path / "just.a.plain.file"
    plain.write_text("stub", encoding="utf-8")
    (directory / "r-20261206-1400-cc").symlink_to(plain)
    obj = status_report.status(root)
    named = [p["text"] for p in obj["problems"] if p["code"] == "unreadable"]
    assert any("r-20261206-1400-cc" in text for text in named), obj["problems"]


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads any mode")
def test_a_runs_folder_that_cannot_be_searched_keeps_its_records_loud(tmp_path):
    """co-final-product-96-C2-1: a runs' folder that can be listed and not
    searched (mode 0o600, and again 0o444) keeps every record loud, as the
    base answers: ``status`` does not raise and names an ``unreadable`` for
    the damaged run directory and for the healthy run, the briefing holds a
    ``Problem: cannot read`` line, and the real ``bin/vsdd status --json``
    exits 0. The sealed guard asked pathlib outside the walk's ``try``: an
    entry that cannot be told is read as before, so the read's own fault
    rises — under the suite's 3.14 pathlib answers silence, under the
    hosted leg's 3.11 it raises."""
    from vsdd.state import runs as runs_store

    root = _world_with_runs(tmp_path)
    healthy = runs_store.run_open(
        root, workflow="spec", cycle="c-1", session="sess-96")["id"]
    directory = runs_store.runs_dir(root)
    saved = os.stat(directory).st_mode & 0o7777
    try:
        for mode in (0o600, 0o444):
            os.chmod(directory, mode)
            obj = status_report.status(root)  # does not raise
            named = [p["text"] for p in obj["problems"]
                     if p["code"] == "unreadable"]
            assert any(
                "r-20261206-1300-bb" in text for text in named
            ), obj["problems"]
            assert any(healthy in text for text in named), obj["problems"]
            # the briefing prints the same walk: a Problem: cannot read line
            # for the records the folder's mode hid, never silence
            text = status_report.briefing(root, "sess-96", "startup")
            assert any(
                "Problem: cannot read" in line for line in text.splitlines()
            ), text
            # the real command answers as the base: exit 0, every record loud
            real = _real_status_json(root)
            real_named = [p["text"] for p in real["problems"]
                          if p["code"] == "unreadable"]
            assert any(
                "r-20261206-1300-bb" in text for text in real_named
            ), real["problems"]
            assert any(
                healthy in text for text in real_named
            ), real["problems"]
    finally:
        os.chmod(directory, saved)
