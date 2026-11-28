"""The clone record: paths, refusals, the label (plan 3.2, 5.1 row 2)."""

from __future__ import annotations

import json
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

from vsdd.state import clone
from vsdd.state.store import StoreBusy, StoreCorrupt, StoreRefused, locked


def _write_record(project, record, *, raw: bytes | None = None):
    path = Path(project) / ".factory" / "local" / "clone.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    if raw is not None:
        path.write_bytes(raw)
    else:
        path.write_text(json.dumps(record), encoding="utf-8")
    return path


def _record(**over):
    base = {
        "schema": 1,
        "id": "5f0c2a9d81b3e746",
        "label": "ada laptop",
        "created": "2026-11-27T09:12:40Z",
        "how": "joined",
        "sync": {
            "state": "never",
            "at": "2026-11-27T09:12:40Z",
            "remote_head": "9" * 40,
            "ahead": 0,
            "unpublished": [],
            "unknown": [],
            "error": "",
        },
        "aside": [],
        "settled": [],
    }
    base.update(over)
    return base


class TestPaths:
    def test_absent_is_none(self, tmp_path):
        assert clone.clone_read(tmp_path) is None

    def test_new_then_read_round_trip(self, tmp_path):
        record = clone.clone_new(
            tmp_path, how="joined", label="ada laptop", remote_head="9" * 40
        )
        assert record["label"] == "ada laptop"
        again = clone.clone_read(tmp_path)
        assert again == record

    def test_shape_of_a_new_record(self, tmp_path):
        record = clone.clone_new(
            tmp_path, how="joined", label="x", remote_head="a" * 40
        )
        assert set(record) == {
            "schema", "id", "label", "created", "how", "sync", "aside", "settled"
        }
        assert record["schema"] == 1
        assert len(record["id"]) == 16
        int(record["id"], 16)
        sync = record["sync"]
        assert set(sync) == {
            "state", "at", "remote_head", "ahead", "unpublished", "unknown", "error"
        }
        assert sync["state"] == clone.SYNC_NEVER == "never"
        assert sync["remote_head"] == "a" * 40
        assert sync["ahead"] == 0
        assert sync["unpublished"] == [] and sync["unknown"] == [] and sync["error"] == ""
        assert record["aside"] == [] and record["settled"] == []

    def test_valid_record_by_the_shipped_schema(self, tmp_path):
        _write_record(tmp_path, _record(settled=[]))
        record = clone.clone_read(tmp_path)
        assert record["id"] == "5f0c2a9d81b3e746"

    def test_corrupt_no_json(self, tmp_path):
        _write_record(tmp_path, None, raw=b"{not json")
        with pytest.raises(StoreCorrupt, match="clone.json"):
            clone.clone_read(tmp_path)

    def test_corrupt_a_list(self, tmp_path):
        _write_record(tmp_path, None, raw=b"[]")
        with pytest.raises(StoreCorrupt, match="clone.json"):
            clone.clone_read(tmp_path)

    def test_corrupt_key_missing(self, tmp_path):
        record = _record()
        del record["label"]
        _write_record(tmp_path, record)
        with pytest.raises(StoreCorrupt, match="label"):
            clone.clone_read(tmp_path)

    def test_corrupt_id_short(self, tmp_path):
        _write_record(tmp_path, _record(id="5f0c2a9d81b3e74"))
        with pytest.raises(StoreCorrupt, match="clone.json"):
            clone.clone_read(tmp_path)

    def test_corrupt_id_capitals(self, tmp_path):
        _write_record(tmp_path, _record(id="5F0C2A9D81B3E746"))
        with pytest.raises(StoreCorrupt, match="clone.json"):
            clone.clone_read(tmp_path)

    def test_corrupt_names_the_path(self, tmp_path):
        _write_record(tmp_path, None, raw=b"nope")
        with pytest.raises(StoreCorrupt) as caught:
            clone.clone_read(tmp_path)
        assert "clone.json" in str(caught.value)


class TestRefusals:
    def test_exists_over_a_valid_file(self, tmp_path):
        clone.clone_new(tmp_path, how="joined", label="x", remote_head="9" * 40)
        path = _write_record(tmp_path, _record())
        before = path.read_bytes()
        with pytest.raises(StoreRefused) as caught:
            clone.clone_new(tmp_path, how="joined", label="y", remote_head="8" * 40)
        assert caught.value.code == "clone_exists"
        assert path.read_bytes() == before  # bytes unchanged

    def test_exists_over_a_corrupt_file(self, tmp_path):
        path = _write_record(tmp_path, None, raw=b"garbage{")
        with pytest.raises(StoreRefused) as caught:
            clone.clone_new(tmp_path, how="joined", label="y", remote_head="8" * 40)
        assert caught.value.code == "clone_exists"
        assert path.read_bytes() == b"garbage{"

    def test_exists_over_an_empty_file(self, tmp_path):
        path = _write_record(tmp_path, None, raw=b"")
        with pytest.raises(StoreRefused) as caught:
            clone.clone_new(tmp_path, how="joined", label="y", remote_head="8" * 40)
        assert caught.value.code == "clone_exists"
        assert path.read_bytes() == b""

    def test_bad_how(self, tmp_path):
        with pytest.raises(StoreRefused) as caught:
            clone.clone_new(tmp_path, how="cloned", label="x", remote_head="9" * 40)
        assert caught.value.code == "bad_how"
        assert clone.clone_read(tmp_path) is None

    def test_bad_head(self, tmp_path):
        for head in ("9" * 39, "z" * 40):
            with pytest.raises(StoreRefused) as caught:
                clone.clone_new(tmp_path, how="joined", label="x", remote_head=head)
            assert caught.value.code == "bad_head"
        assert clone.clone_read(tmp_path) is None

    def test_bad_label(self, tmp_path):
        with pytest.raises(StoreRefused) as caught:
            clone.clone_new(tmp_path, how="joined", label="", remote_head="9" * 40)
        assert caught.value.code == "bad_label"
        assert clone.clone_read(tmp_path) is None

    def test_lock_held_six_seconds_is_busy(self, tmp_path):
        import time

        started = threading.Event()

        def hold():
            with locked(tmp_path, "flush.lock", wait=10.0):
                started.set()
                time.sleep(6)

        holder = threading.Thread(target=hold)
        holder.start()
        try:
            assert started.wait(5.0)
            with pytest.raises(StoreBusy):
                clone.clone_new(tmp_path, how="joined", label="x", remote_head="9" * 40)
        finally:
            holder.join()
        clone.clone_new(tmp_path, how="joined", label="x", remote_head="9" * 40)
        assert clone.clone_read(tmp_path)["label"] == "x"


class TestLabel:
    def test_refused(self):
        for label in ("", " ", "a" * 41, "a\nb", "a\x07b"):
            with pytest.raises(StoreRefused) as caught:
                clone.clean_label(label)
            assert caught.value.code == "bad_label"

    def test_kept(self):
        assert clone.clean_label("a") == "a"
        assert clone.clean_label("a" * 40) == "a" * 40
        assert clone.clean_label("ada laptop") == "ada laptop"
        assert clone.clean_label("ädä") == "ädä"

    def test_stripped(self):
        assert clone.clean_label(" x ") == "x"

    def test_host_cut_to_forty(self, monkeypatch):
        monkeypatch.setattr(
            clone.os, "uname", lambda: SimpleNamespace(nodename="x" * 60)
        )
        assert clone.default_label() == "x" * 40

    def test_host_with_control_character_is_clone(self, monkeypatch):
        monkeypatch.setattr(
            clone.os, "uname", lambda: SimpleNamespace(nodename="mach\x00ine")
        )
        assert clone.default_label() == "clone"
