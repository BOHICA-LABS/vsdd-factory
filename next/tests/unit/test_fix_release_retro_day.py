"""The survey's release frame carries the release's day (fix-release-retro-day,
ORCH-1245): ``facts_row`` reads ``release@<cycle>``'s ``settled`` through the
release gate's one home of the day — the first ten characters of the stamp, its
UTC day — and answers it as ``frame.released.day``, ``''`` where the decision
holds none. The release workflow's task then names the day for the
retrospective's writer (the node test in tests/workflows/release.test.mjs).

Red first on the base ca58bdf1 (2026-12-07): on the base the frame carries no
``day`` key at all, so both child tests read red. The child that reads the row
runs with ``TZ=Etc/GMT+6`` in its own environment alone — no ``tzset`` in this
test process, the shape of ORCH-752: a release approved at 2026-12-06T03:58:39Z
is 21:58:39 on 2026-12-05 local, and the day the frame carries is still the
UTC day 2026-12-06.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from . import release_cmd_project as rcp

NEXT = Path(__file__).resolve().parents[2]
SETTLED = "2026-12-06T03:58:39Z"
UTC_DAY = "2026-12-06"

#: The child's work, one mode per run: ``plant`` wraps the gate's decision
#: reader with the finding's stamp (the shape of
#: test_co_final_product_179_round._plant_settled, inside the child, where the
#: zone is six hours west), ``unsettled`` takes ``settled`` out of the record,
#: and ``absent`` reads a cycle that holds no release decision at all. The row
#: is then run for real and the frame's ``released`` printed as JSON.
_CHILD = '''
import json
from pathlib import Path

from vsdd.gates import release as RL
from vsdd.state.surveys.row_release import facts_row

mode, root = %(mode)r, Path(%(root)r)
qualified = %(qualified)r
real_read = RL._decision_read


def read(inner):
    def wrapped(a_root, name):
        record = dict(inner(a_root, name) or {})
        if name == qualified:
            if mode == "plant":
                record["settled"] = %(settled)r
            elif mode == "unsettled":
                record.pop("settled", None)
        return record
    return wrapped


RL._decision_read = read(real_read)


class Frame:
    workflow = "release"


class Ctx:
    pass


ctx = Ctx()
ctx.root = root
ctx.cycle = %(cycle)r
ctx.frame = Frame()
ctx.output = {"ok": True, "config": {"tier_override": None, "frame": {}}}
facts_row(ctx)
print(json.dumps(ctx.output["config"]["frame"]["released"]))
'''


def _frame_released(root: Path, cycle: str, mode: str) -> dict:
    """The frame's ``released`` as a child six hours west reads it: ``TZ``
    rides the child's environment alone, and this test process never calls
    ``tzset``."""
    source = _CHILD % {"mode": mode, "root": str(root), "cycle": cycle,
                       "qualified": f"release@{cycle}", "settled": SETTLED}
    done = subprocess.run(
        [sys.executable, "-B", "-c", source],
        cwd=str(NEXT),
        capture_output=True, text=True, timeout=300,
        env=dict(os.environ, TZ="Etc/GMT+6", PYTHONDONTWRITEBYTECODE="1",
                 PYTHONPATH=str(NEXT / "plugins" / "vsdd-factory" / "py")),
    )
    assert done.returncode == 0, (done.stdout, done.stderr)
    return json.loads(done.stdout.strip().splitlines()[-1])


def test_the_frames_day_is_the_settled_stamps_utc_day(tmp_path):
    """ORCH-1245: a decision settled 2026-12-06T03:58:39Z read by a child at
    UTC-6 gives ``released.day`` '2026-12-06' — the UTC day, not the local
    one — through the one home the gate's ``Rel.day`` reads too."""
    from vsdd.gates.release import settled_day

    ns = rcp.make(tmp_path)
    released = _frame_released(ns.root, ns.cycle, "plant")
    assert released == {"version": "", "tag": "", "day": UTC_DAY}, released
    # the day is the gate's own reading of the same record: one home
    assert settled_day({"settled": SETTLED}) == UTC_DAY


def test_the_frames_day_is_empty_where_the_decision_holds_none(tmp_path):
    """No ``settled`` in the record, or no release decision at all: the frame
    carries '' — the gate's fallback to today's day is the gate's alone."""
    ns = rcp.make(tmp_path / "unsettled")
    released = _frame_released(ns.root, ns.cycle, "unsettled")
    assert released == {"version": "", "tag": "", "day": ""}, released
    absent = _frame_released(ns.root, "a-cycle-with-no-decision", "absent")
    assert absent == {"version": "", "tag": "", "day": ""}, absent


def test_the_gates_day_falls_back_to_today_without_settled(tmp_path):
    """fix-release-retro-day-C1-3: a record with no ``settled`` gives the
    gate's day today's day — the fallback ``Rel.day`` alone keeps, the shape
    the kept play evening.py builds — while ``settled_day`` of the same
    record is ''."""
    from vsdd.config import load as _load
    from vsdd.gates import release as gate
    from vsdd.gates.release import settled_day
    from vsdd.state import store

    ns = rcp.make(tmp_path / "fallback")
    real_read = gate._decision_read

    def read(inner):
        def wrapped(a_root, name):
            record = dict(inner(a_root, name) or {})
            if name == f"release@{ns.cycle}":
                record.pop("settled", None)
            return record
        return wrapped

    gate._decision_read = read(real_read)
    try:
        rel = gate.Rel(ctx=rcp.job_of(ns.root, ns.run, ns.cycle),
                       config=_load(ns.root / ".factory" / "factory.toml"),
                       cycle=ns.cycle, run_id=ns.run, session="s")
        # the clock is read once before and once after the gate's read: UTC
        # midnight may fall between the gate's own reading and any later
        # one, and the fallback's day is then tomorrow's (ORCH-1354)
        before = store.now()[:10]
        record = gate._decision_read(ns.root, f"release@{ns.cycle}")
        assert settled_day(record) == "", record
        day = rel.day
        after = store.now()[:10]
        assert day in {before, after}, (day, before, after)
    finally:
        gate._decision_read = real_read
