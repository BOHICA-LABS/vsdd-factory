"""The removal (3.3; D4, D6, D7; RR P6): the checkpoint's question and its
packet, the helper's ``reject until=``, the cleanup story and its readiness,
the paths of ``cleanup`` and the rows of 5.1. A refusal test first runs its
input accepted."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from tests.unit import flags_jobs_project as F
from tests.unit.test_flags_jobs_m import _enable
from vsdd.flags import tree_checks as TC

DAY = "2026-12-05"
STAMP = DAY + "T00:00:00Z"


def _ctx(root, run: str, cycle: str = "c-1", frame="maintain", **extra):
    if frame is not None:
        frame = SimpleNamespace(workflow=frame)
    return SimpleNamespace(root=root, run_id=run, cycle=cycle, errors=[],
                           opened=[], frame=frame, **extra)


def _lock(root, run: str) -> None:
    from tests.unit import flags_lifecycle_project as FL

    FL.lock(root, run)


def _removal(t, key="removeme", today=""):
    """The real flags check's ``remove-due`` finding: the due flag the
    measured sweep found. ``today`` is the sweep's day, given when the
    decision's ``until`` must be read against a day after it."""
    outcome = TC.measure(t.scope, today=today) if today else TC.measure(t.scope)
    due = [f for f in outcome.findings
           if str(f.get("spec_ref", "")).startswith("remove-due")]
    assert due, "the test's flag is not due: check the setup"
    return due[0]


def _due(t, *keys):
    """The flags due for removal: the delivered enable story each (its own
    story id, the epic the id names) and the definitions serving a value
    that differs from the record's default."""
    for number, key in enumerate(keys):
        _enable(t.root, key, story=f"S-9.{number + 2:02d}")
    t.commit({"defs/flags.toml": F.DEFS_BODY
              + "".join(f'{key} = "true"\n' for key in keys)})


def _store_sweep(root, run: str, findings, fixable=()) -> None:
    """The run's sweep data, as ``gate_sweep.work`` deposits it, through
    the project builder's public door."""
    from tests.unit import flags_lifecycle_project as FL

    FL.store_sweep(root, run, findings)


def _removal_flag_config(root, removal="human"):
    """The approved proposal the tree already carries, its decision and
    source pointed at this unit's fixture, `removal` at the given mode:
    the table's keys edited in place, never a second table appended."""
    path = root / ".factory" / "factory.toml"
    wanted = {"decision": '"ADR-007"', "source": '"named"',
              "removal": f'"{removal}"'}
    lines = path.read_text(encoding="utf-8").splitlines()
    inside = False
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("["):
            inside = stripped == "[flags.approved]"
            continue
        if inside:
            key = line.split("=", 1)[0].strip()
            if key in wanted:
                lines[index] = f"{key} = {wanted.pop(key)}"
    if wanted:
        lines.extend(f"{key} = {value}" for key, value in wanted.items())
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_human(tmp_path):
    """rm::human — row 7 through a real sweep, the checkpoint's question,
    ``decide`` and new-fix: the decision opened once, its packet the text
    L3 and TOP give — the story that turned it on and the version that
    shipped it named; approved, the next run asks nothing and the cleanup
    story is written and admitted (H3). A story frame's row asks nothing."""
    from vsdd.delivery import newfix
    from vsdd.flags import lifecycle as LC
    from vsdd.state import cycles
    from vsdd.state.decisions import decision_read

    t = F.tree(tmp_path, gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "human")
    # the cycle that delivered the enable story is closed with a version:
    # the packet's release line reads it
    record = cycles.cycle_read(t.root, "c-1") or {"id": "c-1"}
    record.update({"version": "2.0.1"})
    cycles.cycle_write(t.root, record)
    finding = _removal(t)
    _store_sweep(t.root, "run-1", [finding])

    # the same row in a story frame's context: nothing opens (a maintain
    # run asks; the other frames' checkpoints do not)
    ctx = _ctx(t.root, "run-1", frame="story")
    LC.open_removals(ctx)
    assert ctx.opened == [] and ctx.errors == []

    # a run no lock entry names: the row's gate holds, nothing opens,
    # though the run's own sweep stands stored
    _store_sweep(t.root, "run-unlocked", [finding])
    _lock(t.root, "run-1")
    ctx = _ctx(t.root, "run-unlocked")
    LC.open_removals(ctx)
    assert ctx.opened == [] and ctx.errors == []

    # the checkpoint's question: one decision, the packet's text
    ctx = _ctx(t.root, "run-1")
    LC.open_removals(ctx)
    assert ctx.errors == []
    assert len(ctx.opened) == 1
    opened = ctx.opened[0]
    assert opened["id"] == "merge.flag-removeme"
    assert opened["status"] == "open"
    packet = (t.root / ".factory/cycles/c-1/decisions"
              / "merge.flag-removeme.md").read_text(encoding="utf-8")
    assert "remove flag removeme: is it on for everyone?" in packet
    assert "the story that turned it on: S-9.02" in packet
    assert "the release that shipped that: 2.0.1" in packet
    assert ("until is for rejecting a flag's removal: the flag is not asked "
            "about again before that day.") in packet
    assert "merge.flag-removeme approve" in packet
    assert "reject until=" in packet
    assert "/vsdd-factory:author flag" in packet

    # again before an answer: no second question
    ctx = _ctx(t.root, "run-1")
    LC.open_removals(ctx)
    assert ctx.opened == []

    # approve: the next run asks nothing; new-fix serves the finding
    FL = _helper()
    settled = FL.settle(t.root, "merge.flag-removeme", "approve", {},
                        now=STAMP)
    assert settled["status"] == "approved"
    ctx = _ctx(t.root, "run-1")
    LC.open_removals(ctx)
    assert ctx.opened == []

    units, lines, _limit = newfix._serve(t.root, "c-1", "run-1", "origin",
                                         [finding], maintain=True)
    assert units and lines == []
    assert units[0]["fixes"] == [finding["key"]]
    assert LC.cleanup_ready(t.root, "removeme") is True
    # the landed store seeks a bare id in the open cycles; the project's
    # cycle is closed, so the read is the store's own qualified form
    assert decision_read(t.root, "merge.flag-removeme@c-1")["status"] == "approved"


def test_auto(tmp_path):
    """rm::auto — ``removal = "auto"``: no question, the story at once."""
    from vsdd.delivery import newfix
    from vsdd.flags import lifecycle as LC

    t = F.tree(tmp_path, gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "auto")
    finding = _removal(t)
    _store_sweep(t.root, "run-1", [finding])

    ctx = _ctx(t.root, "run-1")
    LC.open_removals(ctx)
    assert ctx.opened == [] and ctx.errors == []

    units, lines, _limit = newfix._serve(t.root, "c-1", "run-1", "origin",
                                         [finding], maintain=True)
    assert units and lines == []


def test_auto_unaskable(tmp_path):
    """rm::auto_unaskable — a key whose percent stem gives no decision id
    (an upper-case letter is one) still gets its cleanup story under
    ``removal = "auto"``: the story at once is row 7's answer, and D4's
    line is the ``human`` answer alone."""
    from vsdd.delivery import newfix
    from vsdd.flags import lifecycle as LC

    t = F.tree(tmp_path, gate="sweep", records={
        "newCheckout": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "newCheckout")
    _removal_flag_config(t.root, "auto")
    finding = _removal(t)
    _store_sweep(t.root, "run-1", [finding])
    assert LC.unit_of("newCheckout") is None

    ctx = _ctx(t.root, "run-1")
    LC.open_removals(ctx)
    assert ctx.opened == [] and ctx.errors == []

    units, lines, _limit = newfix._serve(t.root, "c-1", "run-1", "origin",
                                         [finding], maintain=True)
    assert units and lines == []
    # the human mode names the ways out instead
    t2 = F.tree(tmp_path / "human", gate="sweep", records={
        "newCheckout": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _enable(t2.root, "newCheckout")
    _removal_flag_config(t2.root, "human")
    finding2 = _removal(t2)
    _store_sweep(t2.root, "run-1", [finding2])
    units, lines, _limit = newfix._serve(t2.root, "c-1", "run-1", "origin",
                                         [finding2], maintain=True)
    assert units == [] and len(lines) == 1
    assert "No decision can ask about this flag" in lines[0]


def test_until(tmp_path):
    """rm::until — row 7's ``reject until=<day>`` by the helper: no question
    before the day; after it, the question is asked again (5.3: the
    replacement)."""
    from vsdd.flags import lifecycle as LC

    t = F.tree(tmp_path, gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "human")
    finding = _removal(t)
    _store_sweep(t.root, "run-1", [finding])
    ctx = _ctx(t.root, "run-1")
    LC.open_removals(ctx)
    assert len(ctx.opened) == 1

    FL = _helper()
    settled = FL.settle(t.root, "merge.flag-removeme", "reject",
                        {"until": "2026-12-10"}, now=STAMP)
    assert settled["status"] == "rejected"
    # held: not asked again before the day, whatever the wall clock says
    # (the leg is frozen, the suite red from 2026-12-10 otherwise)
    with _frozen_today("2026-12-06"):
        ctx = _ctx(t.root, "run-1")
        LC.open_removals(ctx)
    assert ctx.opened == []

    # after the day: the record replaced, one question again (the sweep's
    # finding stands; the day the row reads is the checkpoint's now)
    t.reload()
    with _frozen_today("2026-12-11"):
        ctx = _ctx(t.root, "run-1")
        LC.open_removals(ctx)
    assert len(ctx.opened) == 1


def test_removing(tmp_path):
    """rm::removing — part 4 of D31-4: no wait at ``story deliver``, no
    decision after a change request: with an open removal story planted,
    the flag reads ``removing``, the sweep finds no ``remove-due``, and no
    question opens."""
    from pathlib import Path

    from vsdd.flags import lifecycle as LC

    from .flags_project import TEXT_STORY

    t = F.tree(tmp_path, gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "human")
    # the change request's story: it names the flag with flag_change
    # remove, still open (the epic the id names, not delivered)
    story = Path(t.root) / ".factory/stories/E-9/S-9.09.md"
    story.parent.mkdir(parents=True, exist_ok=True)
    story.write_text(
        TEXT_STORY.format(sid="S-9.09", flag='"removeme"',
                          flag_change="remove").replace("cycle: c1",
                                                        "cycle: c-1"),
        encoding="utf-8")
    t.reload()

    # the tree check reads `removing` (its guard, here exercised), and the
    # sweep measures no remove-due finding for the flag
    rows = {row["key"]: row for row in TC.removal(
        t.root, t.scope.config, t.scope.tree, today=DAY)}
    assert rows["removeme"]["state"] == "removing", rows["removeme"]
    outcome = TC.measure(t.scope)
    assert not [f for f in outcome.findings
                if str(f.get("spec_ref", "")).startswith("remove-due")]

    _store_sweep(t.root, "run-1", list(outcome.findings))
    ctx = _ctx(t.root, "run-1")
    LC.open_removals(ctx)
    assert ctx.opened == [] and ctx.errors == []


def _frozen_today(day: str):
    """The checkpoint's ``now``, as the row reads it, frozen for a leg."""
    import unittest.mock

    return unittest.mock.patch("vsdd.state.store.now", return_value=f"{day}T00:00:00Z")


def _helper():
    from . import flags_lifecycle_project

    return flags_lifecycle_project


# --------------------------------------------------------- ready_examples --


def test_ready_examples(tmp_path):
    """rm::ready_examples — ``cleanup_ready`` and ``decision_of`` by hand,
    RR P6's worked examples, each with ``opened`` times that say the
    opposite; the break orders by ``opened``."""
    from vsdd.flags.lifecycle import cleanup_ready, decision_of

    t = F.tree(tmp_path, gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "human")
    key = "removeme"

    # (a) a rejection until 2027-01-10 in m-2, opened before a rejection
    # until 2026-12-20 in m-1: the pick is m-2's, and the flag is held
    _open_rejection(t.root, key, "m-2", "2027-01-10", opened="2026-12-01T00:00:00Z")
    _open_rejection(t.root, key, "m-1", "2026-12-20", opened="2026-12-02T00:00:00Z")
    pick = decision_of(t.root, key)
    assert pick["values"]["until"] == "2027-01-10"
    assert cleanup_ready(t.root, key) is False

    # (b) an approval in m-1 and a rejection in m-2 opened later: the
    # approval; ready
    from vsdd.state.decisions import decision_open

    from .state_fixtures import open_cycle

    open_cycle(t.root, "m-0")
    decision_open(t.root, cycle="m-0", kind="merge", subject="flag-removeme",
                  packet="# merge.flag-removeme\n\nremove?\n")
    FL = _helper()
    FL.settle(t.root, "merge.flag-removeme@m-0", "approve", {}, now=STAMP)
    assert decision_of(t.root, key)["status"] == "approved"
    assert cleanup_ready(t.root, key) is True

    # (c) a rejection whose day has passed in m-1 and an open record in
    # m-2: the open one; not ready, and none is opened
    t2 = F.tree(tmp_path / "c", gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _enable(t2.root, "removeme")
    _removal_flag_config(t2.root, "human")
    _open_rejection(t2.root, key, "m-1", "2026-11-30", opened="2026-11-20T00:00:00Z")
    from vsdd.state.decisions import decision_open as dop

    from .state_fixtures import open_cycle as _ocy

    _ocy(t2.root, "m-2")
    dop(t2.root, cycle="m-2", kind="merge", subject="flag-removeme",
        packet="# merge.flag-removeme\n\nremove?\n")
    pick = decision_of(t2.root, key)
    assert pick["status"] == "open"  # the open record, not the passed day
    assert cleanup_ready(t2.root, key) is False

    # (d) with team use on, an approval settled here and not yet published:
    # it reads open; not ready (a team clone's view is flags-approve's:
    # stage 1 answers from the doors the base holds)
    t3 = F.tree(tmp_path / "d", gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _enable(t3.root, "removeme")
    _removal_flag_config(t3.root, "human")
    from .state_fixtures import open_cycle

    open_cycle(t3.root, "m-1")
    dop(t3.root, cycle="m-1", kind="merge", subject="flag-removeme",
        packet="# merge.flag-removeme\n\nremove?\n")
    FL.settle(t3.root, "merge.flag-removeme@m-1", "approve", {}, now=STAMP)
    assert decision_of(t3.root, key)["status"] == "approved"
    assert cleanup_ready(t3.root, key) is True

    # (e) an unreadable until is the earliest: beside a real day, the real
    # day's record is the pick
    t4 = F.tree(tmp_path / "e", gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _enable(t4.root, "removeme")
    _removal_flag_config(t4.root, "human")
    _open_rejection(t4.root, key, "m-1", "2099-01-01", opened="2026-11-20T00:00:00Z")
    _replant_until(t4.root, "m-1", "merge.flag-removeme", "never")
    _open_rejection(t4.root, key, "m-2", "2027-03-01", opened="2026-11-21T00:00:00Z")
    pick = decision_of(t4.root, key)
    assert pick["values"]["until"] == "2027-03-01"

    # (f) an open record in m-10 (lexically before m-9) and a rejection
    # until ahead in m-9: the open record is the pick — P6's open first
    t5 = F.tree(tmp_path / "f", gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _enable(t5.root, "removeme")
    _removal_flag_config(t5.root, "human")
    _open_rejection(t5.root, key, "m-9", "2099-01-01", opened="2026-11-20T00:00:00Z")
    _ocy(t5.root, "m-10")
    dop(t5.root, cycle="m-10", kind="merge", subject="flag-removeme",
        packet="# merge.flag-removeme\n\nremove?\n")
    pick = decision_of(t5.root, key)
    assert pick["status"] == "open"
    assert cleanup_ready(t5.root, key) is False


def _open_rejection(root, key: str, cycle: str, until: str, opened: str) -> None:
    from vsdd.state.decisions import decision_open

    from .state_fixtures import open_cycle

    open_cycle(root, cycle)  # a cycle record, so the readers list it
    decision_open(root, cycle=cycle, kind="merge", subject=f"flag-{key}",
                  packet=f"# merge.flag-{key}\n\nremove?\n", now=opened)
    from . import flags_lifecycle_project as FL

    FL.settle(root, f"merge.flag-{key}@{cycle}", "reject", {"until": until},
              now=opened)


def _replant_until(root, cycle: str, bare: str, until: str) -> None:
    """The stored record's ``until`` replaced by a day the grammar refuses:
    an unreadable until a leg of RR P6 needs, planted through the store's
    own doors (the settle path takes real days alone)."""
    from vsdd.state.cycles import cycle_dir
    from vsdd.state.store import read_record, write_record

    path = cycle_dir(root, cycle) / "decisions" / f"{bare}.json"
    record = read_record(path, "decision-record")
    record["values"]["until"] = until
    write_record(path, record, cap=2000, schema="decision-record")


def test_one_answer(tmp_path):
    """rm::one_answer — ``TC.removal``'s ``held`` is given exactly when the
    pick is ``rejected`` with ``until`` ahead, over RR P6's examples (a),
    (c) and (e) (FL-6's proof); example (b) is
    :func:`test_one_answer_approval_b`."""
    from vsdd.config import load
    from vsdd.flags.lifecycle import decision_of

    # (a): two rejections, the greater day ahead — both readers hold
    t = F.tree(tmp_path / "a", gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "human")
    _open_rejection(t.root, "removeme", "m-1", "2099-01-10",
                    opened="2026-12-01T00:00:00Z")
    config = load(t.root / ".factory" / "factory.toml")
    tree = t.root  # the test hands the tree it built
    rows = TC.removal(t.root, config.data["flags"], tree, today=DAY)
    held = [row for row in rows if row["key"] == "removeme"]
    assert held and held[0]["state"] == "held"
    pick = decision_of(t.root, "removeme")
    assert pick["status"] == "rejected" and pick["values"]["until"] > DAY

    # (c): a passed rejection and an open record — neither reader holds
    t = F.tree(tmp_path / "c", gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "human")
    _open_rejection(t.root, "removeme", "m-1", "2026-11-30",
                    opened="2026-11-15T00:00:00Z")
    from .state_fixtures import open_cycle as _ocy

    from vsdd.state.decisions import decision_open as dop

    _ocy(t.root, "m-2")
    dop(t.root, cycle="m-2", kind="merge", subject="flag-removeme",
        packet="# merge.flag-removeme\n\nremove?\n")
    config = load(t.root / ".factory" / "factory.toml")
    tree = t.root  # the test hands the tree it built
    rows = TC.removal(t.root, config.data["flags"], tree, today=DAY)
    pick = decision_of(t.root, "removeme")
    tc_held = [row for row in rows if row["key"] == "removeme"
               and row["state"] == "held"]
    assert pick["status"] == "open"
    assert not tc_held, rows

    # (e): an unreadable until beside a real day — the real day is the
    # pick, and the reader holds by it
    t = F.tree(tmp_path / "e", gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "human")
    _open_rejection(t.root, "removeme", "m-1", "2099-01-01",
                    opened="2026-12-01T00:00:00Z")
    _replant_until(t.root, "m-1", "merge.flag-removeme", "never")
    _open_rejection(t.root, "removeme", "m-2", "2099-03-01",
                    opened="2026-12-02T00:00:00Z")
    config = load(t.root / ".factory" / "factory.toml")
    tree = t.root  # the test hands the tree it built
    rows = TC.removal(t.root, config.data["flags"], tree, today=DAY)
    held = [row for row in rows if row["key"] == "removeme"]
    assert held and held[0]["state"] == "held"
    pick = decision_of(t.root, "removeme")
    assert pick["values"]["until"] == "2099-03-01"


def test_one_answer_approval_b(tmp_path):
    """rm::one_answer, example (b): an approval in m-1 and a rejection
    until ahead in m-2 — the pick is ``approved``, so no flag is held; the
    two readers agree (FL-6's hunk of ``TC.removal`` stands)."""
    from vsdd.config import load
    from vsdd.flags.lifecycle import decision_of

    t = F.tree(tmp_path, gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "human")
    _open_rejection(t.root, "removeme", "m-2", "2099-01-10",
                    opened="2026-12-01T00:00:00Z")
    from vsdd.state.decisions import decision_open

    from .state_fixtures import open_cycle

    open_cycle(t.root, "m-1")
    decision_open(t.root, cycle="m-1", kind="merge", subject="flag-removeme",
                  packet="# merge.flag-removeme\n\nremove?\n")
    _helper().settle(t.root, "merge.flag-removeme@m-1", "approve", {},
                     now=STAMP)
    config = load(t.root / ".factory" / "factory.toml")
    tree = t.root  # the test hands the tree it built
    rows = TC.removal(t.root, config.data["flags"], tree, today=DAY)
    pick = decision_of(t.root, "removeme")
    tc_held = [row for row in rows if row["key"] == "removeme"
               and row["state"] == "held"]
    lc_held = pick["status"] == "rejected" and pick["values"]["until"] > DAY
    assert pick["status"] == "approved"
    assert bool(tc_held) == bool(lc_held), (
        "TC's held and the pick disagree: FL-6 (WR-flags-lifecycle-6)")


def test_cleanup_fixes_array(tmp_path):
    """rm — WR-flags-duties-b-C1-2: the cleanup unit's ``fixes`` is an
    array of the finding's key, the cell the shipped story-unit schema
    wants, so a real ``story new-fix --maintain`` answer is a unit the
    schema takes and the maintain relay delivers."""
    import json
    from pathlib import Path

    from vsdd.delivery import newfix
    from vsdd.flags import lifecycle as LC
    from vsdd.schema import validate
    from vsdd.state.store import schema_of

    t = F.tree(tmp_path, gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "auto")
    finding = _removal(t)
    _store_sweep(t.root, "run-1", [finding])
    units, lines, _limit = newfix._serve(t.root, "c-1", "run-1", "origin",
                                         [finding], maintain=True)
    assert units and lines == []
    # the array and its one key, read from the real answer's unit
    assert units[0]["fixes"] == [finding["key"]]
    # the whole unit validates against the shipped schema
    schema = schema_of("story-unit")
    problems = validate(units[0], schema)
    assert not problems, "; ".join(str(one) for one in problems[:5])
    # the schema's own cell is the array the answer carries
    cell = json.loads(
        (Path(LC.__file__).parents[3] / "schemas" /
         "story-unit.schema.json").read_text(encoding="utf-8"))
    assert cell["properties"]["fixes"]["type"] == "array"


def test_removal_detail_catalogue_fault(tmp_path, monkeypatch):
    """rm — WR-flags-lifecycle-8's second part: the catalogue cannot be
    read at the removal packet's enable story, and one ``merge.flag-``
    decision opens whose packet names the fault in the not-measured line,
    no raise out of the row."""
    import vsdd.state.catalogue as catalogue
    from vsdd.flags import lifecycle as LC

    t = F.tree(tmp_path, gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "human")
    finding = _removal(t)
    _store_sweep(t.root, "run-1", [finding])

    def boom(root):
        raise OSError("the catalogue is unreadable")

    monkeypatch.setattr(catalogue, "index", boom)
    ctx = _ctx(t.root, "run-1")
    LC.open_removals(ctx)
    assert ctx.errors == []
    assert len(ctx.opened) == 1, ctx.opened
    packet = (t.root / ".factory" / "cycles" / ctx.cycle / "decisions"
              / "merge.flag-removeme.md").read_text(encoding="utf-8")
    assert ("not measured: the story that turned flag removeme on "
            "cannot be read: the catalogue is unreadable") in packet, packet


def test_not_ready_and_remedy(tmp_path):
    """rm::not_ready, ::remedies — R3 and M4: not ready, the line; the
    refused act then passes (the remedy run as a person types it)."""
    from vsdd.delivery import newfix
    from vsdd.flags import lifecycle as LC

    t = F.tree(tmp_path, gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "human")
    finding = _removal(t)
    _store_sweep(t.root, "run-1", [finding])
    ctx = _ctx(t.root, "run-1")
    LC.open_removals(ctx)  # the question, then the answer to it
    assert len(ctx.opened) == 1

    units, lines, _limit = newfix._serve(t.root, "c-1", "run-1", "origin",
                                         [finding], maintain=True)
    assert units == []
    assert len(lines) == 1 and lines[0].startswith(f"finding {finding['key']}:")
    assert "removing flag removeme waits for a person" in lines[0]
    assert "vsdd decide merge.flag-removeme approve" in lines[0]

    # the remedy: approve, then the same act passes
    FL = _helper()
    FL.settle(t.root, "merge.flag-removeme", "approve", {}, now=STAMP)
    units, lines, _limit = newfix._serve(t.root, "c-1", "run-1", "origin",
                                         [finding], maintain=True)
    assert units and lines == []


def test_unmeasured_due(tmp_path):
    """rm::unmeasured_due — R3: a due flag whose finding is another run's
    is not served by this run."""
    from vsdd.delivery import newfix

    t = F.tree(tmp_path, gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "auto")
    finding = _removal(t)
    _store_sweep(t.root, "another-run", [finding])
    units, lines, _limit = newfix._serve(t.root, "c-1", "run-1", "origin",
                                         [finding], maintain=True)
    assert units == []
    assert lines == [f"finding {finding['key']}: no measured sweep of this "
                     "run found flag removeme due"]


def test_story_and_tie(tmp_path):
    """rm::story, ::tie — D7: the story's frontmatter keys in a fix story's
    order, then ``flag`` and ``flag_change: remove``; ``source`` the
    finding's key; the four criteria; the paths of ``cleanup``."""
    from vsdd.delivery import newfix
    from vsdd.flags import lifecycle as LC

    t = F.tree(tmp_path, gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "auto")
    finding = _removal(t)
    _store_sweep(t.root, "run-1", [finding])
    # an undelivered enable story of the flag: never the draft (the break
    # drops the draft's flag_change and serves this story instead)
    from pathlib import Path

    from .flags_project import TEXT_STORY

    enable = Path(t.root) / ".factory" / "stories/E-8/S-8.01.md"
    enable.parent.mkdir(parents=True, exist_ok=True)
    enable.write_text(
        TEXT_STORY.format(sid="S-8.01", flag='"removeme"',
                          flag_change="enable").replace("cycle: c1", "cycle: c-1"),
        encoding="utf-8")
    units, lines, _limit = newfix._serve(t.root, "c-1", "run-1", "origin",
                                         [finding], maintain=True)
    assert units and lines == []
    text = _story_path(t.root, "removeme").read_text(encoding="utf-8")
    keys = _front_keys(text)
    flag_at = keys.index("flag")
    assert keys[:flag_at] == ["id", "title", "status", "cycle", "kind",
                              "priority", "criticality", "contracts", "source"]
    assert keys[flag_at:] == ["flag", "flag_change"]
    assert "kind: fix" in text
    assert f'source: "{finding["key"]}"' in text
    assert "flag_change: remove" in text
    for criterion in ("no read of the key remains",
                      "no test sets the key",
                      "the flag's definition is gone",
                      "a regression test shows the on behaviour"):
        assert criterion in text

    # rm::paths: a finding whose path is no flag record's: None, not a story
    other = dict(finding, location={"path": "src/thing.py"})
    assert LC.cleanup(t.root, cycle="c-1", run="run-1", finding=other) is None
    assert LC.cleanup(t.root, cycle="c-1", run="run-1",
                      finding={"spec_ref": "F-USED", "key": "k",
                               "location": {"path": "x"}}) is None


def _story_path(root, key: str):
    from pathlib import Path

    hits = sorted(Path(root, ".factory", "stories").rglob("*.md"))
    return next(path for path in hits
                if f"Remove flag {key}" in path.read_text(encoding="utf-8"))


def _front_keys(text: str) -> list:
    lines = text.splitlines()
    assert lines[0] == "---"
    keys = []
    for line in lines[1:]:
        if line == "---":
            break
        keys.append(line.split(":", 1)[0].strip())
    return keys


def test_no_replace(tmp_path):
    """rm::no_replace — 5.3: an approved record is never replaced; only a
    ``rejected`` one whose ``until`` passed is, and an open record in
    another cycle keeps its ``opened`` (the pick, then the cycle's own
    record, read under the lock)."""
    from vsdd.flags import lifecycle as LC

    t = F.tree(tmp_path, gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "human")
    finding = _removal(t)
    _store_sweep(t.root, "run-1", [finding])
    ctx = _ctx(t.root, "run-1")
    LC.open_removals(ctx)
    assert len(ctx.opened) == 1
    FL = _helper()
    FL.settle(t.root, "merge.flag-removeme", "approve", {}, now=STAMP)
    ctx = _ctx(t.root, "run-1")
    LC.open_removals(ctx)
    assert ctx.opened == []

    # an open record in this cycle and a passed rejection in another: the
    # open record stands — none is opened again, the cycle's own record
    # is not a passed rejection (5.3, read under the lock)
    from vsdd.state.decisions import decision_open, decisions_list

    from .state_fixtures import open_cycle

    t2 = F.tree(tmp_path / "open", gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _enable(t2.root, "removeme")
    _removal_flag_config(t2.root, "human")
    _open_rejection(t2.root, "removeme", "m-2", "2026-11-30",
                    opened="2026-11-20T00:00:00Z")
    open_cycle(t2.root, "c-1")
    decision_open(t2.root, cycle="c-1", kind="merge", subject="flag-removeme",
                  packet="# merge.flag-removeme\n\nremove?\n")
    _store_sweep(t2.root, "run-1", [finding])
    opened_before = next(record for _q, record in
                         decisions_list(t2.root, kind="merge")
                         if record.get("id") == "merge.flag-removeme"
                         and record.get("status") == "open")
    ctx = _ctx(t2.root, "run-1")
    LC.open_removals(ctx)
    assert ctx.opened == []
    opened_after = next(record for _q, record in
                        decisions_list(t2.root, kind="merge")
                        if record.get("id") == "merge.flag-removeme"
                        and record.get("status") == "open")
    assert opened_after["opened"] == opened_before["opened"]


def test_many(tmp_path):
    """rm::many — 30 due flags: 30 decisions, one each."""
    from vsdd.flags import lifecycle as LC

    records = {f"flag{i:02d}": {"story": "S-9.01",
                                "remove_when": "date:2026-01-01"}
               for i in range(30)}
    t = F.tree(tmp_path, gate="sweep", records=records)
    _due(t, *(f"flag{i:02d}" for i in range(30)))
    _removal_flag_config(t.root, "human")
    outcome = TC.measure(t.scope)
    due = [f for f in outcome.findings
           if str(f.get("spec_ref", "")).startswith("remove-due")]
    assert due, outcome.findings
    # the sweep caps its findings; the run's data carries all thirty, the
    # rest shaped as the measured ones are
    model = dict(due[0])
    for i in range(len(due), 30):
        due.append(dict(model, key=model["key"].replace("flag00", f"flag{i:02d}"),
                        location={"path": f".factory/stories/flags/flag{i:02d}.md"}))
    _store_sweep(t.root, "run-1", due)
    ctx = _ctx(t.root, "run-1")
    LC.open_removals(ctx)
    assert ctx.errors == []
    assert len(ctx.opened) == 30


def test_admit_refused(tmp_path, monkeypatch):
    """rm::admit_refused — RR L2: the admission faults are the line, the
    draft found again; the same input is accepted first."""
    from vsdd.delivery import newfix
    from vsdd.state import admission

    t = F.tree(tmp_path, gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "auto")
    finding = _removal(t)
    _store_sweep(t.root, "run-1", [finding])
    units, lines, _limit = newfix._serve(t.root, "c-1", "run-1", "origin",
                                         [finding], maintain=True)
    assert units and lines == []

    # the next run: admission refused, the line, no traceback
    from vsdd.state.admission import AdmissionError

    def refuse(*a, **kw):
        raise AdmissionError("claim_held", "the story's claim is held")

    monkeypatch.setattr(admission, "admit", refuse)
    finding_again = dict(finding)
    units, lines, _limit = newfix._serve(t.root, "c-1", "run-1", "origin",
                                         [finding_again], maintain=True)
    assert units == []
    assert len(lines) == 1 and "the story's claim is held" in lines[0]


def test_faults_and_killed(tmp_path):
    """rm::faults, ::killed — 5.1's rows and 5.2: a fault of the sweep's
    data is a line of ``ctx.errors``; a corrupt record is the finding's
    line, never the base's writer serving it; the draft a kill left is
    admitted by the next serve, no second story, its id the draft's."""
    from vsdd.delivery import newfix
    from vsdd.flags import lifecycle as LC

    t = F.tree(tmp_path, gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "human")
    finding = _removal(t)
    _lock(t.root, "run-1")

    # faults: the sweep's data file does not parse
    from vsdd.state.gate_evidence import evidence_dir
    from vsdd.state.store import safe_segment

    directory = evidence_dir(t.root, "sweep") / "data" / safe_segment("run-1")
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "flags.json").write_text("{broken", encoding="utf-8")
    ctx = _ctx(t.root, "run-1")
    LC.open_removals(ctx)
    assert ctx.opened == [] and ctx.errors, "the corrupt data is named"
    units, lines, _limit = newfix._serve(t.root, "c-1", "run-1", "origin",
                                         [finding], maintain=True)
    assert units == [] and len(lines) == 1

    # a corrupt record: the flag's own line, never a silent fall-through
    from pathlib import Path

    broken = Path(t.root) / ".factory" / "stories/flags/removeme.md"
    keep = broken.read_text(encoding="utf-8")
    broken.write_text("---\nnope\n", encoding="utf-8")
    units, lines, _limit = newfix._serve(t.root, "c-1", "run-1", "origin",
                                         [finding], maintain=True)
    assert units == [] and len(lines) == 1
    assert "cannot be read" in lines[0]
    broken.write_text(keep, encoding="utf-8")

    # killed: the story written, the admission missed; the next serve
    # admits the draft and writes no second one, the draft's id served
    FL = _helper()
    FL.removal_decision(t.root, "removeme", cycle="c-1")
    FL.settle(t.root, "merge.flag-removeme", "approve", {}, now=STAMP)
    ident = LC._write_cleanup(t.root, cycle="c-1", run="run-1", key="removeme",
                              finding=finding, repo="")
    assert ident, "the draft has an id the next serve must admit again"
    _store_sweep(t.root, "run-1", [finding])
    units, lines, _limit = newfix._serve(t.root, "c-1", "run-1", "origin",
                                         [finding], maintain=True)
    assert units and lines == []
    assert len(units) == 1
    assert units[0]["id"] == ident


def test_mint_race(tmp_path, monkeypatch):
    """rm::mint_race — another writer minted the id in between: the write
    refuses the existing path and the line answers the finding, no story
    is silently overwritten (RR P3; 5.2's one lock)."""
    from pathlib import Path

    from vsdd.delivery import newfix
    from vsdd.flags import lifecycle as LC
    from vsdd.state import artifacts

    t = F.tree(tmp_path, gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "auto")
    finding = _removal(t)
    _store_sweep(t.root, "run-1", [finding])

    # another writer mints the id behind this mint's back: the id the
    # mint takes is occupied before its write
    real_next_id = artifacts.next_id
    occupied = {}

    def conflicting_next_id(root, kind, default):
        ident = real_next_id(root, kind, default)
        _kind, rel = artifacts.path_for(ident)
        target = Path(root) / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            f"---\nid: {ident}\ntitle: Another writer's\nstatus: draft\n"
            "cycle: c-1\nkind: fix\npriority: P0\ncriticality: medium\n"
            "contracts: []\n---\n\nAnother writer got there first.\n",
            encoding="utf-8")
        occupied["ident"] = ident
        occupied["path"] = target
        return ident

    monkeypatch.setattr(artifacts, "next_id", conflicting_next_id)
    units, lines, _limit = newfix._serve(t.root, "c-1", "run-1", "origin",
                                         [finding], maintain=True)
    assert occupied, "the race is set up"
    assert units == []
    assert len(lines) == 1 and "exists" in lines[0]
    text = occupied["path"].read_text(encoding="utf-8")
    assert "Another writer got there first." in text
    # the refusal answers through cleanup, whose one except carries
    # ArtifactError (5.1): no traceback, the finding served the line
    assert LC.cleanup(t.root, cycle="c-1", run="run-1", finding=finding)[1]


def test_busy(tmp_path, monkeypatch):
    """rm::busy — 5.2: the row reads, decides and writes under
    ``flush.lock``: while another process holds the lock, the question is
    not asked, the busy fault is a line of ``ctx.errors``, and no decision
    opens; the lock free again, it is; and a writer who wants the lock
    between the row's pick and its open is refused the whole window, probed
    at the pick and again at the open itself, so the pick and the open are
    one answer under one lock (WR-flags-lifecycle-5;
    widen-flags-approve-r2-C1-4, the rows wl-rm-drop-flush-lock and
    wl-rm-split-flush-lock-window)."""
    import threading

    from vsdd.flags import lifecycle as LC
    from vsdd.state.store import StoreBusy, locked

    t = F.tree(tmp_path, gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "human")
    finding = _removal(t)
    _store_sweep(t.root, "run-1", [finding])

    held = threading.Event()
    release = threading.Event()

    def second_process():
        with locked(t.root, "flush.lock", 60):
            held.set()
            release.wait(60)

    thread = threading.Thread(target=second_process)
    thread.start()
    assert held.wait(60), "the second process never held the lock"
    try:
        ctx = _ctx(t.root, "run-1")
        LC.open_removals(ctx)
    finally:
        release.set()
        thread.join(60)
    assert ctx.opened == []
    assert ctx.errors, "the busy lock is named"
    assert "busy" in ctx.errors[0] or "held" in ctx.errors[0]

    # the lock free again: the question opens, no error
    ctx = _ctx(t.root, "run-1")
    LC.open_removals(ctx)
    assert len(ctx.opened) == 1 and ctx.errors == []

    # the window the row guards (widen-flags-approve-r2-C1-4): a second
    # writer wants ``flush.lock`` while the row stands between its pick
    # (the due read) and its open. With the row's lock standing, the
    # takeover answers busy — the writer cannot slip between the pick and
    # the open — and the question opens once on the pick. With the lock
    # dropped the writer steps into the window, opens the question first,
    # and the row answers nothing: the leg fails under
    # wl-rm-drop-flush-lock, which is what holds the row.
    tw = F.tree(tmp_path / "window", gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(tw, "removeme")
    _removal_flag_config(tw.root, "human")
    window_finding = _removal(tw)
    _store_sweep(tw.root, "run-1", [window_finding])

    real_due = LC.due
    writer = {}
    window_done = threading.Event()

    def second_writer():
        try:
            with locked(tw.root, "flush.lock", 0):
                writer["took"] = True
                _helper().removal_decision(tw.root, "removeme")
                writer["opened"] = True
        except StoreBusy:
            writer["busy"] = True
        finally:
            window_done.set()

    def picking_due(root, run, repo=""):
        rows = real_due(root, run, repo=repo)
        threading.Thread(target=second_writer).start()
        window_done.wait(60)
        return rows

    # the probe at the open (widen-flags-approve-r2-C1-4, the split row):
    # a second writer who wants ``flush.lock`` when the row OPENS the
    # question is refused while the row's lock stands, and opens no
    # question of its own; with the lock taken around the due read alone
    # it is released before the open, the writer steps in there, opens the
    # question first and the row's open is a second one. The try waits
    # 0 s, so the probe costs the row nothing and answers at once.
    import vsdd.state.surveys.packet as packet

    real_open_unit = packet.open_unit_decision
    opener = {}
    open_window_done = threading.Event()

    def second_opener():
        try:
            with locked(tw.root, "flush.lock", 0):
                opener["took"] = True
                _helper().removal_decision(tw.root, "removeme")
                opener["opened"] = True
        except StoreBusy:
            opener["busy"] = True
        finally:
            open_window_done.set()

    def probing_open(*args, **kwargs):
        threading.Thread(target=second_opener).start()
        open_window_done.wait(60)
        return real_open_unit(*args, **kwargs)

    monkeypatch.setattr(LC, "due", picking_due)
    monkeypatch.setattr(packet, "open_unit_decision", probing_open)
    window_ctx = _ctx(tw.root, "run-1")
    try:
        LC.open_removals(window_ctx)
    finally:
        monkeypatch.undo()
    assert writer.get("busy") and "took" not in writer, writer
    assert opener.get("busy") and "took" not in opener, opener
    assert len(window_ctx.opened) == 1 and window_ctx.errors == [], (
        window_ctx.opened, window_ctx.errors, writer, opener)
    # exactly one question stands open afterwards: the opener that answered
    # busy opened none, so the row's own open is the one record
    from vsdd.state.decisions import decisions_list

    questions = [record for _qualified, record
                 in decisions_list(tw.root, kind="merge")
                 if str(record.get("id", "")) == "merge.flag-removeme"
                 and str(record.get("status", "")) == "open"]
    assert len(questions) == 1, (questions, writer, opener)


def test_cycle_own_empty_until(tmp_path):
    """rm — 5.3's refusing branch: the cycle's own record is a rejected one
    whose ``until`` is unreadable — planted through the store's own record
    writer, which the settle alone does not refuse, after the sweep has
    measured the flag due — so no second question opens beside it
    (WR-flags-lifecycle-5)."""
    from vsdd.flags import lifecycle as LC

    t = F.tree(tmp_path, gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "human")
    _open_rejection(t.root, "removeme", "c-1", "2026-11-30",
                    opened="2026-11-20T00:00:00Z")
    # the rejection's cycle record reopened c-1; the sweep's on-read needs
    # the released enable story: the cycle closed with a version again
    F.close_cycle(t.root, "c-1")
    finding = _removal(t)
    _store_sweep(t.root, "run-1", [finding])
    # the record is rewritten only after the measurement: the empty until
    # is 5.3's refusing branch, not the sweep's (the landed
    # _hold_until refuses an unreadable until of the picked record)
    _replant_until(t.root, "c-1", "merge.flag-removeme", "")
    ctx = _ctx(t.root, "run-1")
    LC.open_removals(ctx)
    assert ctx.opened == [] and ctx.errors == []


def test_unreadable_lock(tmp_path):
    """rm — a lock file that cannot be read: the line of ``ctx.errors``,
    never a silent nothing (WR-flags-lifecycle-8)."""
    from vsdd.flags import lifecycle as LC

    t = F.tree(tmp_path, gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "human")
    local = t.root / ".factory" / "local"
    local.mkdir(parents=True, exist_ok=True)
    (local / "lock.json").write_text("{broken", encoding="utf-8")
    ctx = _ctx(t.root, "run-1")
    LC.open_removals(ctx)
    assert ctx.opened == []
    assert ctx.errors and "lock" in ctx.errors[0]


def test_mint_second_process(tmp_path, monkeypatch):
    """rm — two compliant writers: while the first writer's mint spans the
    lock (its ``next_id`` in flight, the lock held), the second writer
    tries ``flush.lock`` once without waiting and answers ``StoreBusy``,
    mints nothing, and no story is written twice — the lock around
    ``next_id`` is what keeps the first writer's mint from spanning the
    second's (WR-flags-lifecycle-11, its break still fails this test)."""
    import threading

    from vsdd.delivery import newfix
    from vsdd.state.artifacts import next_id as real_next_id
    from vsdd.state.artifacts import path_for
    from vsdd.state.store import StoreBusy, locked

    t = F.tree(tmp_path, gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "auto")
    finding = _removal(t)
    _store_sweep(t.root, "run-1", [finding])

    gap_started = threading.Event()
    second_done = threading.Event()
    minted = {}
    busy = {}
    real_path_for = path_for

    def spying_next_id(root, kind, default):
        ident = real_next_id(root, kind, default)
        # the mint is in flight: let a compliant second writer take its
        # try, and wait until it has answered on its path — the hold the
        # first writer keeps is never waited out (C2-4)
        gap_started.set()
        second_done.wait(10)
        return ident

    monkeypatch.setattr(__import__("vsdd.state.artifacts",
                                   fromlist=["next_id"]), "next_id",
                        spying_next_id)

    def second_process():
        gap_started.wait(60)
        try:
            with locked(t.root, "flush.lock", 0):
                ident = real_next_id(t.root, "story", "0")
                _kind, rel = real_path_for(ident)
                (t.root / rel).parent.mkdir(parents=True, exist_ok=True)
                (t.root / rel).write_text(
                    f"---\nid: \"{ident}\"\ntitle: Second\nstatus: draft\n"
                    "cycle: c-1\nkind: fix\npriority: P0\ncriticality: "
                    "medium\ncontracts: []\n---\n\nThe second writer's "
                    "story.\n", encoding="utf-8")
                minted["ident"] = ident
        except StoreBusy as exc:
            busy["held"] = str(exc)
        finally:
            second_done.set()

    thread = threading.Thread(target=second_process)
    thread.start()
    units, lines, _limit = newfix._serve(t.root, "c-1", "run-1", "origin",
                                         [finding], maintain=True)
    thread.join(60)
    monkeypatch.undo()
    # the fixed code: the first writer holds flush.lock across its mint, so
    # the second writer's instant try answers busy and mints nothing
    assert busy.get("held"), "the second writer took the lock or waited it out"
    assert "ident" not in minted
    assert units and lines == []
    written = sorted(path.name for path in
                     (t.root / ".factory" / "stories").rglob("*.md"))
    assert len(written) == len(set(written)), written
    assert not list((t.root / ".factory" / "stories").rglob("*.tmp")), written


def test_mint_write_under_lock(tmp_path, monkeypatch):
    """rm — the stage-1 mint's write stands inside the one ``locked(root)``
    that holds the id, the render, the check and the exists refusal: the
    ``next_id`` call that mints the story's id and the ``write_via_tmp``
    call for the story's path are both held, and in the SAME outermost
    ``flush.lock`` span, so a story another writer minted between the
    spans cannot be overwritten — the break that dedents the write out of
    the with and the break that splits the span at the exists refusal (a
    second ``locked(root)`` opened around the write alone) both fail here
    (RR P3, 5.2; widen-flags-approve-r2-confirm-2-lifecycle-1; the rows
    wl-mint-write-outside-the-lock and wl-mint-split-lock-span)."""
    import contextlib
    from pathlib import Path

    import vsdd.state.artifacts as artifacts
    import vsdd.state.store as store

    from vsdd.flags import lifecycle as LC

    t = F.tree(tmp_path, gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "auto")
    finding = _removal(t)
    _store_sweep(t.root, "run-1", [finding])

    real_locked = store.locked
    real_write = store.write_via_tmp
    real_next_id = artifacts.next_id
    depth = {}
    spans = {}
    mints = {}
    writes = []

    @contextlib.contextmanager
    def counting_locked(project, name="flush.lock", wait=3.0):
        with real_locked(project, name, wait):
            held = depth.get(name, 0)
            if held == 0:  # an outermost span: its ordinal rises once
                spans[name] = spans.get(name, 0) + 1
            depth[name] = held + 1
            try:
                yield
            finally:
                depth[name] -= 1

    def minting(root, kind, default):
        ident = real_next_id(root, kind, default)
        mints[str(ident)] = (spans.get("flush.lock", 0),
                             depth.get("flush.lock", 0))
        return ident

    def writing(path, data):
        writes.append((str(path), spans.get("flush.lock", 0),
                       depth.get("flush.lock", 0)))
        return real_write(path, data)

    monkeypatch.setattr(store, "locked", counting_locked)
    monkeypatch.setattr(store, "write_via_tmp", writing)
    monkeypatch.setattr(artifacts, "next_id", minting)
    units, lines = LC.cleanup(t.root, cycle="c-1", run="run-1", finding=finding)
    assert units and lines == []
    # the story's own write — the first write to the path the story stands
    # at — shares the id mint's ONE outermost lock span: the break that
    # dedents the write out of the with leaves the write with no lock held,
    # and the break that splits the span in two at the exists refusal
    # answers a depth probe at the write but not the span probe — both
    # break rows fail here
    story = _story_path(t.root, "removeme")
    story_writes = [(span, held) for path, span, held in writes
                    if Path(path).resolve() == Path(story).resolve()]
    assert story_writes, writes
    write_span, write_held = story_writes[0]
    assert write_held > 0, (writes, "the write was outside the lock")
    text = Path(story).read_text(encoding="utf-8")
    ident = next(line.split(":", 1)[1].strip()
                 for line in text.splitlines() if line.startswith("id: "))
    assert ident in mints, (sorted(mints), ident)
    id_span, id_held = mints[ident]
    assert id_held > 0, (mints, "the id was minted outside the lock")
    assert id_span == write_span, (
        (mints, writes), "the write's lock span is not the id's")


def test_no_stray_tmp(tmp_path, monkeypatch):
    """rm — a kill between the staging write and the replace: no stray
    file is left under the stories, the write having gone through the
    store's ``write_via_tmp``, whose stage lives under
    ``.factory/local/tmp/`` (WR-flags-lifecycle-11)."""
    import os

    from vsdd.flags import lifecycle as LC

    t = F.tree(tmp_path, gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "auto")
    finding = _removal(t)
    _store_sweep(t.root, "run-1", [finding])

    def die_between_staging_and_replace(src, dst):
        raise KeyboardInterrupt

    monkeypatch.setattr(os, "replace", die_between_staging_and_replace)
    with pytest.raises(KeyboardInterrupt):
        LC.cleanup(t.root, cycle="c-1", run="run-1", finding=finding)
    monkeypatch.undo()
    stories = t.root / ".factory" / "stories"
    assert not list(stories.rglob("*.tmp")), list(stories.rglob("*"))
    assert LC.cleanup(t.root, cycle="c-1", run="run-1",
                      finding=finding)[0], "the next serve mints the story"
