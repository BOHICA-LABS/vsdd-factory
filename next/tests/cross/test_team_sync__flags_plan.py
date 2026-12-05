"""The team-sync <-> flags-plan cross test (ORDER.md 6.1, promise 10, RS
P8): each section bounds the compact JSON of its own key —
``status_team.SYNC_BYTES`` and ``status_flags.FLAGS_BYTES``, 1,500 each —
and ``bin/vsdd status --json`` prints one object that holds both keys, in
two shapes (finding ORCH-415):

- with the sections alone pressing the object (no open unit decisions) the
  whole sits under the 8,192-byte bound as built, so each section's own
  bound is what cuts: the flags key at its maxima with ``stories_more`` 13,
  and no entry of the core dropped;
- with the core pressed too (the 24 open unit decisions) the whole is over
  the bound, and a section's counted list gives first — longest first,
  beside its own counter — before ``stories``, ``problems`` or
  ``decisions`` lose an entry, and the printed object (the command's own
  keys included) is the fitted one, under the bound.

Runs on a tree that holds both units; while team-sync is absent the tests
skip, naming the unit and the promise (x2)."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest


def _team_section_absent() -> bool:
    try:
        from vsdd.state import status_report

        return not any(section.id == "team" for section in status_report.SECTIONS)
    except Exception:  # noqa: BLE001 - the module is absent on an old tree
        return True


def _compact(payload) -> int:
    """The payload's compact JSON size in bytes (RS P8's measure)."""
    return len(json.dumps(payload, separators=(",", ":"),
                          ensure_ascii=False).encode("utf-8"))


def _section_lists_still_hold(obj: dict) -> bool:
    """Whether a counted list of ``flags`` or ``sync`` still holds an
    entry: a list beside its own ``<name>_more`` counter, inside the
    section's object (the fitter's food, RS P7)."""
    return any(
        isinstance(value, list) and value and f"{key}_more" in holder
        for holder in (obj["flags"], obj["sync"])
        for key, value in holder.items()
    )


@pytest.mark.skipif(
    _team_section_absent(),
    reason="the team-sync unit is not on this tree (RS P8: SYNC_BYTES and "
    "FLAGS_BYTES bound their own keys in one status object); the team "
    "section is missing",
)
def test_x2_one_object_both_keys_under_the_budget(tmp_path):
    """Without the open unit decisions the whole is under its bound as
    built, so the sections' own bounds are what cut (measured on
    bd0c8e0e, 2026-12-04: flags keeps 7 stories with ``stories_more`` 13,
    sync its four lists at 2 kept and 6 more): the exempt departures sit at
    the section's maxima, the overflow counted in ``stories_more``, every
    story cut carrying the 80-character reason, and nothing of the core is
    dropped (finding ORCH-415)."""
    from vsdd.state.status_flags import FLAGS_BYTES
    from vsdd.state.status_team import SYNC_BYTES

    assert SYNC_BYTES == 1500 and FLAGS_BYTES == 1500
    root = _status_project(tmp_path, decisions=0)
    obj = _status_json(tmp_path, root)
    assert "sync" in obj and "flags" in obj
    flags = obj["flags"]
    assert flags and flags["state"] == "on"
    # cut by FLAGS_BYTES alone: 21 written, 7 kept, the overflow counted
    # (measured: 7 kept, 13 more; the finding's 'stories_more == 1' does
    # not hold at the 80-character reason)
    assert flags.get("stories_more", 0) == 13, flags.get("stories_more")
    assert len(flags.get("stories") or []) == 7
    assert all(len(one.get("reason", "")) == 80
               for one in flags.get("stories") or [])
    # the whole is under its bound: the core is listed whole
    assert obj.get("decisions_more", 0) == 0, obj.get("decisions_more")
    assert obj.get("problems_more", 0) == 0, obj.get("problems_more")
    # each section's key is at most its own bound
    for name, bound in (("sync", SYNC_BYTES), ("flags", FLAGS_BYTES)):
        assert _compact(obj[name]) <= bound, (name, _compact(obj[name]))
    # RS P8's bound is the object's compact size: the printed form carries
    # its own spacing
    assert _compact(obj) < 8192, _compact(obj)


@pytest.mark.skipif(
    _team_section_absent(),
    reason="the team-sync unit is not on this tree (RS P8: SYNC_BYTES and "
    "FLAGS_BYTES bound their own keys in one status object); the team "
    "section is missing",
)
def test_x2_over_the_bound_a_sections_counted_list_gives_first(tmp_path):
    """With the core pressed too (the 24 open unit decisions, whose
    listing keeps 12 and counts 12) the whole is over the bound: a
    section's counted list gives first — the fit empties the sections'
    counted lists, each accounted kept plus counted, before it counts the
    core's problems — and the listing's overflow is the listing's own,
    nothing of the fit's; the command's own keys are in the object when it
    is fitted the last time, so the printed object is under the bound
    (measured on be9b305e3, 2026-12-05, with the listing caps built
    (widen-origin-report-r4-C1-1) and the project pressed by 22
    ``cap_raised`` problems of the `[caps] story` row: flags 0 kept and 20
    counted, the four sync lists 0 and 8, 23 problems kept and 5 counted,
    the 12 decisions listed and none dropped, the printed whole 8,042
    bytes; the shape before the caps, on bd0c8e0e, 2026-12-04, was 1 story
    kept and ``stories_more`` 19, all 24 decisions listed, 8,122 bytes;
    finding ORCH-415)."""
    from vsdd.state.status_flags import FLAGS_BYTES
    from vsdd.state.status_team import SYNC_BYTES

    assert SYNC_BYTES == 1500 and FLAGS_BYTES == 1500
    root = _status_project(tmp_path)
    obj = _status_json(tmp_path, root)
    assert "sync" in obj and "flags" in obj
    flags = obj["flags"]
    assert flags and flags["state"] == "on"
    # the section gave first: the 21 exempt departures stand as kept plus
    # counted, counted harder than the section's own bound alone would
    # leave them (its own maximum is 7 kept and 13 more). The former
    # assertion was `assert kept >= 1` — with the caps built the measured
    # state is flags 0 kept and 20 counted, and every section list is
    # emptied before the core's problems are counted.
    kept, more = len(flags.get("stories") or []), flags.get("stories_more", 0)
    assert kept + more == 20 and more > 13, (kept, more)
    assert not _section_lists_still_hold(obj), obj["flags"]
    assert all(len(one.get("reason", "")) == 80
               for one in flags.get("stories") or [])
    sync = obj["sync"]
    for name, value in sync.items():
        if isinstance(value, list):
            assert len(value) + sync.get(f"{name}_more", 0) == 8, (name, more)
    # the core's problems are counted, after the sections' lists, and the
    # decisions listing stands whole: the fit cut nothing of the listing
    assert obj.get("problems_more", 0) > 0, obj.get("problems_more")
    assert obj.get("decisions_more", 0) == 12, obj.get("decisions_more")
    assert len(obj.get("decisions") or []) == 12
    # each section's key is at most its own bound
    for name, bound in (("sync", SYNC_BYTES), ("flags", FLAGS_BYTES)):
        assert _compact(obj[name]) <= bound, (name, _compact(obj[name]))
    # the bound is the printed object's: the command's keys joined it
    # before the last fit
    assert _compact(obj) < 8192, _compact(obj)


def _status_json(tmp_path: Path, root: Path) -> dict:
    """``bin/vsdd status --json`` over the project, its object parsed."""
    bin_vsdd = Path(__file__).resolve().parents[2] / "plugins/vsdd-factory/bin/vsdd"
    proc = subprocess.run(
        [str(bin_vsdd), "-C", str(root), "status", "--json"],
        capture_output=True, text=True, timeout=120,
        env={**os.environ, "HOME": str(tmp_path)},
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def _status_project(tmp_path: Path, decisions: int = 24) -> Path:
    """The flags project with both sections at their maxima: 21 exempt
    stories in the frontmatter, each reason 80 characters, a clone record
    whose sync view is full, and — ``decisions`` open unit decisions, the
    24 its default, whose listing keeps 12 and counts 12
    (widen-origin-report-r4-C1-1) — the core pressed so the whole is over
    the 8,192-byte bound: the `[caps] story` row of the test's own
    configuration raises the story kind's cap and every story file past it
    answers one real ``cap_raised`` problem, the press that stands for what
    the design lists (measured on be9b305e3, 2026-12-05, the pressed whole
    8,042 bytes before the last fit; finding WR-flags-plan-16; finding
    ORCH-415 splits the shapes: with ``decisions=0`` the whole sits under
    the bound as built and each section's own bound is what cuts). The x2
    assertions are bounds and state them alone: over the bound, a section's
    counted list gives first — the sections' lists are emptied, accounted
    kept plus counted, before the core's problems are counted, and the
    decisions listing stands whole; under it, the section's own maxima hold
    (7 kept, 13 more). The cycle's baseline stands, so ``flags.require``
    asks and the exemptions are listed."""
    from tests.unit import flags_plan_project as fp
    from tests.unit.gate_plan_project import write_story
    from tests.unit.state_fixtures import integration_branch
    from vsdd.state import cycles as _cycles
    from vsdd.state.cycles import cycle_dir
    from vsdd.state.store import write_record
    from vsdd.state.surveys.packet import open_unit_decision

    root = fp_project(tmp_path)
    record = _cycles.cycle_read(root, "c-1") or {}
    record["baseline"] = integration_branch(root)
    write_record(cycle_dir(root, "c-1") / "cycle.json", record,
                 cap=None, schema="cycle-record")
    reason = "r" * 80
    for number in range(1, 22):
        write_story(root, f"S-{number}.02", fp.flagged_story(
            f"S-{number}.02", criticality="critical",
            flag_exempt=reason))
    # the core pressed: decisions opened past the twelve the listing
    # keeps, so the whole is over the bound and the fitter's order shows
    for number in range(1, decisions + 1):
        open_unit_decision(
            root, cycle="c-1", kind="blocked", unit=f"S-2{number:02d}.02",
            detail={"summary": "blocked in review: the depot is "
                    "unreachable until the thaw",
                    "reason": "stuck"})
    _clone_at_maxima(root)
    if decisions:
        # the press that stands for what the design lists (problems): every
        # story file past the kind's cap answers one real cap_raised
        # problem of the core, so the whole is over the bound and the fit's
        # order is exercised
        from tests.unit._repo import set_keys

        set_keys(root, "caps", story=10)
    return root


def _clone_at_maxima(root: Path) -> None:
    """The clone record's sync view at the key's maxima: full lists beside
    the scalars (finding WR-flags-plan-16)."""
    from vsdd.state.clone import clone_new, clone_update

    clone_new(root, how="joined", label="the lab clone",
              remote_head="a" * 40)

    def fill(record: dict) -> None:
        record["sync"] = {
            "state": "synced",
            "at": "2026-12-02T00:00:00Z",
            "remote_head": "a" * 40,
            "ahead": 3,
            "error": "e" * 120,
            "unpublished": [f"unpublished/{number:02d}" + "u" * 30
                            for number in range(8)],
            "unknown": [{"commit": f"unknown/{number:02d}" + "x" * 30,
                         "request": "r" * 20} for number in range(8)],
        }
        record["aside"] = [{
            "path": f"aside/{number:02d}" + "a" * 30,
            "kept": f"local/aside/{number:02d}.json",
            "reason": "record_changed_on_both",
            "theirs_by": "2026-12-09",
            "at": "2026-12-02T00:00:00Z",
        } for number in range(8)]
        record["settled"] = [{
            "commit": f"settled/{number:02d}" + "s" * 30,
            "carried": [f"claims/decision-{number:02d}.json"],
            "request": "r" * 20,
            "accepted": True,
            "at": "2026-12-02T00:00:00Z",
        } for number in range(8)]

    clone_update(root, fill)


def fp_project(tmp_path: Path) -> Path:
    from tests.unit import flags_plan_project as fp

    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.approve(root, flags="named")
    from vsdd.flags import fill as FL

    FL.fill(root)
    return root
