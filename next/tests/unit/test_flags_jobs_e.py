"""The evidence file `MEM` (plan 3.4, 5.2, 5.3; tests e::*): one write per
measurement under its lock, `last`'s paths, the busy and corrupt cases."""

import pytest

from tests.unit import flags_jobs_project as F
from vsdd.flags import tree_checks as TC
from vsdd.state.store import StoreCorrupt

# the unit's one fixture module, registered as a plugin, never imported by hand
# (WR-flags-jobs-15)
pytest_plugins = ["tests.unit.flags_jobs_project"]

#: The clean world: both planted keys recorded and their owner story
#: delivered, so the check passes and the entry is `passed`.
KEY = "checkout_v2"
LEGACY = F.LEGACY_KEY
CLEAN = {"records": {KEY: {"story": "S-9.01"}, LEGACY: {"story": "S-9.01"}},
         "stories": ["S-9.01"]}


def _judge(t):
    return TC.CHECK.judge(t.scope, {})


def test_last(tmp_path, pc_standin):
    """e::last — `last`'s three paths: none; the gate's entry; the newest
    with no gate named, by the order the entries were written (a
    re-measured gate is the newest, WR-flags-jobs-10), and the entry holds
    the promised keys, no key of the file's own."""
    t = F.tree(tmp_path, **CLEAN)
    assert TC.last(t.root) is None
    _judge(t)
    entry = TC.last(t.root, "wave")
    assert entry is not None and entry["gate"] == "wave"
    assert entry["subject"] == "W-01" and entry["sha"] == t.head
    assert entry["passed"] is True
    assert "rows" in entry["flags"]
    assert set(entry) == {"gate", "subject", "sha", "at", "passed", "flags"}
    assert TC.last(t.root) is not None
    # a second measurement of another gate: `last("release")` is its own
    scope_release = F.make_scope(t.root, gate="release", head=t.head)
    TC._judged(scope_release, {}, "flags")
    assert TC.last(t.root, "release")["gate"] == "release"
    assert TC.last(t.root, "wave")["gate"] == "wave"
    # the wave measured again at the same head: its entry is re-inserted at
    # the end, so it is the newest (the pop before the re-insert)
    TC._judged(F.make_scope(t.root, gate="wave", head=t.head), {}, "flags")
    newest = TC.last(t.root)
    assert newest["gate"] == "wave", newest["gate"]
    assert TC.last(t.root, "wave")["gate"] == "wave"
    assert TC.last(t.root, "release")["gate"] == "release"


def test_corrupt(tmp_path, pc_standin):
    """e::corrupt — a corrupt file is replaced whole (5.3), never served as
    `None` and never a crash."""
    t = F.tree(tmp_path)
    path = TC.mem_path(t.root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{not json", encoding="utf-8")
    _judge(t)
    entry = TC.last(t.root)
    assert entry is not None, "the corrupt file is replaced, not kept"
    # a file of the wrong shape: the reader refuses loud
    t2 = F.tree(tmp_path / "shape", **CLEAN)
    path2 = TC.mem_path(t2.root)
    path2.parent.mkdir(parents=True, exist_ok=True)
    path2.write_text('{"schema": 2, "checks": {}}', encoding="utf-8")
    with pytest.raises(StoreCorrupt):
        TC.last(t2.root)


def test_lock(tmp_path, monkeypatch, pc_standin):
    """e::two_writers, the lock (5.2): MEM is read, changed and written
    under `store.locked` — a write outside the lock is the defect
    (WR-flags-jobs-12)."""
    import vsdd.state.store as store

    t = F.tree(tmp_path, **CLEAN)
    calls = []
    real = store.locked

    def spy(root, name, **kwargs):
        calls.append(name)
        return real(root, name, **kwargs)

    monkeypatch.setattr(store, "locked", spy)
    _judge(t)
    assert "flags-checks.lock" in calls, calls
    entry = TC.last(t.root, "wave")
    assert entry is not None


def test_busy(tmp_path, monkeypatch, pc_standin):
    """e::busy — MEM busy through the real `_remember`: M4's line; its
    remedy is running the gate again, and the measurement's own answer
    stands."""
    import vsdd.state.store as store

    t = F.tree(tmp_path, **CLEAN)

    def busy(root, name, **kwargs):
        from vsdd.state.store import StoreBusy

        raise StoreBusy("busy", "the lock is held elsewhere")

    monkeypatch.setattr(store, "locked", busy)
    outcome = _judge(t)
    assert any("the evidence could not be kept" in f for f in outcome.failures), (
        outcome.failures)
    assert any("run the gate again" in f for f in outcome.failures)


def test_kill(tmp_path, monkeypatch, pc_standin):
    """e::kill — a raise before the write leaves the earlier entry standing,
    and the next run writes again."""
    t = F.tree(tmp_path, **CLEAN)
    _judge(t)
    first = TC.last(t.root, "wave")
    assert first is not None

    class Boom(Exception):
        pass

    from vsdd.state import store

    def explode(path, obj, *, cap, schema=None):
        raise Boom("killed before the write")

    monkeypatch.setattr(store, "write_record", explode)
    # the raise before the write is answered (M4): the earlier entry is
    # what a reader sees
    outcome = _judge(t)
    assert any("the evidence could not be kept" in f for f in outcome.failures)
    assert TC.last(t.root, "wave")["at"] == first["at"]
    # the next run writes after measuring
    t.commit({"src/again.py": "x = 1\n"})
    TC._judged(F.make_scope(t.root, gate="wave", head=t.head), {}, "flags")
    again = TC.last(t.root, "wave")
    assert again is not None and again["at"] >= first["at"]


def test_two_writers(tmp_path, pc_standin):
    """e::two_writers — two jobs keep both entries, under the one lock."""
    t = F.tree(tmp_path, **CLEAN)
    scope_release = F.make_scope(t.root, gate="release", head=t.head)
    _judge(t)
    TC._judged(scope_release, {}, "flags")
    entry_wave = TC.last(t.root, "wave")
    entry_release = TC.last(t.root, "release")
    assert entry_wave is not None and entry_release is not None
    assert entry_wave["gate"] == "wave" and entry_release["gate"] == "release"
