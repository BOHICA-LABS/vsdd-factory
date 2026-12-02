"""The close-out round co-hook-core: the tests its entries ask for.

OV-5 — one home of the event line's millisecond UTC stamp, on
``vsdd.events``, with the hooks-side copies importing it, the hook runner's
capture stamp included (second round, co-hook-core-C1-4); and the shape of
the round's table of breaks. The first round's refusal of the wall-table
keys in ``Policy.row`` (WB-walls-read-5) is back with the read-walls rule,
where its own test keeps it.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

from vsdd.events import EventLog, _TS_RE, stamp
from vsdd.hooks import launches, policy

HOOKS_PY = Path(policy.__file__).resolve().parent
BREAKS = Path(__file__).resolve().parents[2] / "tests" / "unit" / "co_hook_core_breaks.json"


# --- OV-5: one home of the event stamp ----------------------------------------


def test_ov5_one_home_of_the_event_stamp(monkeypatch, tmp_path):
    """The writer's ``ts``, the caller marker's, the launch record's stamp —
    every event-line stamp comes from :func:`vsdd.events.stamp`: the clock is
    stamped once here, and the spellings compared."""
    from vsdd import events as events_module
    from vsdd.hooks import caller

    # The form, on the real clock: millisecond UTC, ``Z``-suffixed.
    assert _TS_RE.fullmatch(stamp())

    fixed_instant = datetime(2026, 12, 1, 2, 3, 4, 567000, tzinfo=timezone.utc)

    class _StampedOnce(datetime):
        @classmethod
        def now(cls, tz=None):
            return fixed_instant

    monkeypatch.setattr(events_module, "datetime", _StampedOnce)
    one = events_module.stamp()
    assert one == "2026-12-01T02:03:04.567Z"

    # The event log's writer:
    event = EventLog(tmp_path, "sess-closeout").build("closeout.stamp")
    assert event["ts"] == one

    # The caller marker:
    ctx = SimpleNamespace(
        session_id="sess-closeout", agent_id="", agent_type="", cwd=str(tmp_path)
    )
    marker = caller.write_marker(ctx, "closeout000", tmp_path)
    assert json.loads(marker.read_text(encoding="utf-8"))["ts"] == one

    # The launch record's stamp:
    assert launches.stamp() == one

    # The hook runner's capture record (_meta.json), stamped through the
    # same home (co-hook-core-C1-4):
    from vsdd.hooks import main as hook_main

    captured = tmp_path / "captured"
    hook_main._capture(
        '{"hook_event_name": "SessionStart", "tool_name": "Probe"}',
        {
            "VSDD_FACTORY_HOOKS_CAPTURE": str(captured),
            "VSDD_FACTORY_ROOT": str(tmp_path),
            "HOME": "/nonexistent-home-for-the-test",
        },
    )
    meta = json.loads((captured / "_meta.json").read_text(encoding="utf-8"))
    assert meta["captured_at"] == one


def test_hooks_side_carry_no_private_stamp_copy():
    """No ``isoformat`` spelling of the stamp is left in the hooks-side
    copies: the one home is :func:`vsdd.events.stamp` (OV-5, and the second
    round's co-hook-core-C1-4 read the hook runner's ``main.py`` in)."""
    for name in ("caller.py", "launches.py", "main.py"):
        text = (HOOKS_PY / name).read_text(encoding="utf-8")
        assert "isoformat" not in text, name


# --- the round's table of breaks -----------------------------------------------


def test_breaks_table_old_texts_stand_once():
    """Every break's ``old`` stands in its file exactly once, so the break
    applies cleanly and measures the line it names."""
    table = json.loads(BREAKS.read_text(encoding="utf-8"))
    assert isinstance(table, list) and table
    identifiers = [entry["id"] for entry in table]
    assert len(identifiers) == len(set(identifiers)), "duplicate break ids"
    repo = Path(__file__).resolve().parents[3]
    for entry in table:
        text = (repo / entry["file"]).read_text(encoding="utf-8")
        count = text.count(entry["old"])
        assert count == 1, (
            f"{entry['id']}: the break's old text stands {count} times in {entry['file']}"
        )
