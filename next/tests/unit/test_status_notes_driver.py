"""The note and driver stores and their commands (plan
widen/wave-2/status.md 3.4, 3.5). tn."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _fresh_repo import cli, repo  # noqa: E402
from vsdd.state import driver as driver_store  # noqa: E402
from vsdd.state import notes as notes_store  # noqa: E402
from vsdd.state.store import StoreCorrupt, StoreRefused  # noqa: E402


def _mounted(tmp_path, name="proj"):
    root = repo(tmp_path, name)
    from _repo import run_init

    run_init(root, "init")
    return root


# ---------------------------------------------------------------------- tn --

def test_note_add_and_list(tmp_path):
    root = _mounted(tmp_path)
    stored = notes_store.note_add(root, "first note", now="2026-11-26T10:00:00Z")
    assert stored == {"at": "2026-11-26T10:00:00Z", "text": "first note"}
    listed = notes_store.notes_list(root)
    assert listed == [{"at": "2026-11-26T10:00:00Z", "text": "first note"}]
    # a plain string init stored reads back with at empty
    path = root / ".factory" / "notes.json"
    path.write_text(json.dumps({"notes": ["an old one"]}), encoding="utf-8")
    assert notes_store.notes_list(root)[-1]["text"] == "an old one"
    assert notes_store.notes_list(root)[-1]["at"] == ""


def test_note_six_keep_five_newest(tmp_path):
    root = _mounted(tmp_path)
    for index in range(6):
        notes_store.note_add(root, f"note {index}", now=f"2026-11-2{index}T10:00:00Z")
    listed = notes_store.notes_list(root)
    assert len(listed) == 5
    assert listed[0]["text"] == "note 1"  # the oldest dropped
    assert listed[-1]["text"] == "note 5"


def test_note_length_and_secret_refused(tmp_path):
    root = _mounted(tmp_path)
    stored = notes_store.note_add(root, "x" * 200, now="2026-11-26T10:00:00Z")
    assert len(stored["text"]) == 200  # 200 stored
    with pytest.raises(StoreRefused):
        notes_store.note_add(root, "x" * 201)  # 201 refused
    with pytest.raises(StoreRefused):
        notes_store.note_add(root, "token ghp_0123456789abcdefghij0123456789abcd")
    assert len(notes_store.notes_list(root)) == 1


def test_note_display_cut_199_plus_ellipsis(tmp_path):
    root = _mounted(tmp_path)
    # note_add refuses over 200; a longer text arrives only from an old file.
    (root / ".factory" / "notes.json").write_text(
        json.dumps({"notes": ["z" * 250]}), encoding="utf-8"
    )
    shown = notes_store.notes_list(root)[0]["text"]
    assert len(shown) == 200 and shown.endswith("…") and shown[:199] == "z" * 199


def test_note_corrupt_raises_store_corrupt(tmp_path):
    root = _mounted(tmp_path)
    (root / ".factory" / "notes.json").write_text("{ nope", encoding="utf-8")
    with pytest.raises(StoreCorrupt):
        notes_store.notes_list(root)


def test_note_command_paths(tmp_path):
    root = _mounted(tmp_path)
    code, data, err = cli(root, "note", "a real note", "--json")
    assert code == 0, err
    assert data["note"]["text"] == "a real note"
    assert data["kept"] == 1 and data["dropped"] == 0 and data["error"] == ""
    code, data, err = cli(root, "note", "w" * 201, "--json")
    assert code == 1
    assert data["note"] is None and data["kept"] == 1 and data["dropped"] == 0
    assert "200" in data["error"] and "201" in data["error"]
    code, data, err = cli(root, "note", "--json")
    assert code == 2  # no text: Refuse
    (root / ".factory" / "notes.json").write_text("{ broken", encoding="utf-8")
    code, data, err = cli(root, "note", "again", "--json")
    assert code == 2  # corrupt store: Refuse


def test_note_two_processes_each_keep_theirs(tmp_path):
    root = _mounted(tmp_path)
    program = (
        "import sys;"
        f"sys.path.insert(0, {str(NEXT_PLUGINS)!r});"
        "from vsdd.state import notes;"
        f"notes.note_add({str(root)!r}, sys.argv[1])"
    )
    processes = [
        subprocess.Popen(
            [sys.executable, "-B", "-c", program, f"from process {index}"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        for index in range(2)
    ]
    for process in processes:
        _raise_stderr(process)
    listed = notes_store.notes_list(root)
    assert sorted(entry["text"] for entry in listed) == [
        "from process 0",
        "from process 1",
    ]


def _raise_stderr(process):
    _stdout, stderr = process.communicate(timeout=120)
    assert process.returncode == 0, stderr


NEXT_PLUGINS = str(Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py")


# ------------------------------------------------------------------- driver --

def test_driver_read_absent_and_written(tmp_path):
    root = _mounted(tmp_path)
    assert driver_store.driver_read(root) == {"state": "off", "at": "", "session": ""}
    flag = driver_store.driver_set(root, "on", session="s1", now="2026-11-26T10:00:00Z")
    assert flag == {"state": "on", "at": "", "session": "s1"}
    assert driver_store.driver_read(root)["state"] == "on"
    paused = driver_store.driver_set(root, "paused", session="s1", at="finding.S-7.04")
    assert paused == {"state": "paused", "at": "finding.S-7.04", "session": "s1"}
    assert driver_store.driver_clear(root) is True
    assert driver_store.driver_clear(root) is False  # absent: off
    assert driver_store.driver_read(root)["state"] == "off"


def test_driver_corrupt_reads_and_clears(tmp_path):
    root = _mounted(tmp_path)
    path = root / ".factory" / "local" / "driver.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{ nope", encoding="utf-8")
    with pytest.raises(StoreCorrupt):
        driver_store.driver_read(root)
    assert driver_store.driver_clear(root) is True  # off removes a corrupt flag
    assert not path.exists()


def test_driver_command_paths(tmp_path):
    root = _mounted(tmp_path)
    from .state_fixtures import caller_marker

    marker = caller_marker(root, "sess_1")
    code, data, err = cli(root, "driver", "on", "--json", caller=marker)
    assert code == 0, err
    assert data == {"driver": {"state": "on", "at": "", "session": "sess_1"},
                    "changed": True, "error": "", "ok": True}
    code, data, err = cli(root, "driver", "on", "--json", caller=marker)
    assert code == 0 and data["changed"] is False  # the same again
    code, data, err = cli(root, "driver", "pause", "finding.S-7.04", "--json", caller=marker)
    assert code == 1  # pause of an unknown decision: the exact refusal (WR-status-13)
    assert data["error"] == "no open decision finding.S-7.04; vsdd status lists them"
    code, data, err = cli(root, "driver", "off", "--json")
    assert code == 0 and data["driver"]["state"] == "off"
    code, data, err = cli(root, "driver", "off", "--json")
    assert code == 0 and data["changed"] is False  # off again
    (root / ".factory" / "local" / "driver.json").write_text("{ nope", encoding="utf-8")
    code, data, err = cli(root, "driver", "off", "--json")
    assert code == 0 and data["changed"] is True  # a corrupt file removed


def test_driver_needs_the_marker(tmp_path):
    root = _mounted(tmp_path)
    code, data, err = cli(root, "driver", "on", "--json")
    assert code == 2  # no marker: Refuse


def test_driver_file_writes_schema_shape(tmp_path):
    root = _mounted(tmp_path)
    driver_store.driver_set(root, "paused", session="s9", at="spec.convergence")
    raw = json.loads((root / ".factory" / "local" / "driver.json").read_text())
    assert set(raw) == {"state", "at", "session", "since"}
    assert raw["at"] == "spec.convergence"
