"""The batched ``merge`` decision of a maintain run (plan
widen/wave-4/wf-maintain.md 3.6, 5.2, rows ``mb::``): the states of 5.2's
table cell by cell, the remedy of 1.4's row 4 through the real decide, the
proof of 5.3, the second checker of 5.4 (2), and ORDER.md 9.3's clause 1
and 2. Every ``vsdd`` call runs in this process; every answer is the parsed
JSON object.
"""

from __future__ import annotations

from types import SimpleNamespace

from tests.unit import survey_build_project as sbp
from tests.unit import wf_maintain_project as wfmp
from tests.unit.survey_build_project import STORY


def _ready(tmp_path, stories=(STORY,), patch_id="p1", detail="waits"):
    """The project, its maintenance cycle, and one locking survey run each
    story is admitted into, its delivery awaiting the merge."""
    root = wfmp.make(tmp_path, product_cycle=False)
    mcycle = wfmp.maintenance_cycle(root)
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    run = data["run_id"]
    from vsdd.state.runs import run_admit

    for story in stories:
        sbp.await_merge(root, mcycle, story, patch_id=patch_id, detail=detail)
        run_admit(root, run, story)
    return root, run, mcycle


def _batch(root, mcycle):
    from vsdd.state.decisions import decision_read

    return decision_read(root, f"merge.maintain@{mcycle}")


def _waiting(root, mcycle):
    from vsdd.state.surveys.row_maintain import waiting

    return waiting(root, mcycle)


def _open_batch_record(root, mcycle, waits, digest=None, accepted=None):
    """One open batch record over ``waits``, or over an explicit accepted."""
    from vsdd.state.surveys.packet import open_unit_decision
    from vsdd.state.surveys.row_maintain import batch_digest

    return open_unit_decision(
        root, cycle=mcycle, kind="merge", unit="maintain",
        detail={"summary": "the generated batch"},
        digest=digest if digest is not None else batch_digest(waits),
        accepted=accepted if accepted is not None else [one["id"] for one in waits])


def _child_decisions(root, mcycle, run, stories, monkeypatch):
    """The stories' own ``merge.<S>`` decisions, opened as the checkpoint's
    child-stories row opens them."""
    import vsdd.state.surveys.notify as notify_mod
    from vsdd.state.surveys import FRAMES
    from vsdd.state.surveys.row_units import child_stories

    monkeypatch.setattr(notify_mod, "notify",
                        lambda project, row, **kw: None, raising=False)
    ctx = SimpleNamespace(
        root=root, frame=FRAMES["maintain"], cycle=mcycle, run_id=run,
        opened=[], errors=[], run={"stories": list(stories), "id": run})
    child_stories(ctx)
    assert not ctx.errors, ctx.errors


def _apply_and_open(root, mcycle, run, monkeypatch):
    from vsdd.state import locks
    from vsdd.state.surveys import FRAMES
    from vsdd.state.surveys.row_maintain import apply_batch, open_batch

    monkeypatch.setattr(locks, "lock_holder",
                        lambda project, run_id: {"run": str(run_id)},
                        raising=False)
    ctx = SimpleNamespace(root=root, frame=FRAMES["maintain"],
                          cycle=mcycle, run_id=run, opened=[], errors=[])
    apply_batch(ctx)
    open_batch(ctx)
    assert not ctx.errors, ctx.errors
    return ctx


def test_mb_states_none_and_open(tmp_path):
    """No batch and a story waiting: opened for what waits. The checkpoint
    again, the answer unchanged: left (the record is not replaced)."""
    root, run, mcycle = _ready(tmp_path)
    code, data, err = wfmp.checkpoint(root, run)
    assert code == 0, err
    batch = _batch(root, mcycle)
    assert batch is not None and batch["status"] == "open"
    assert batch["accepted"] == [f"merge.{STORY}@{mcycle}"]
    assert batch["digest"], "the digest is set"
    # The digest over the waiting records, and the packet names the remedy.
    from vsdd.state.surveys.row_maintain import batch_digest

    assert batch["digest"] == batch_digest(_waiting(root, mcycle))
    packet = (root / ".factory" / "cycles" / mcycle / "decisions"
              / "merge.maintain.md").read_text(encoding="utf-8")
    assert "vsdd decide merge.maintain approve" in packet
    assert "/vsdd-factory:maintain" in packet
    # The checkpoint answers needs_human and lists the batch alone: the
    # story rows it names left `ctx.opened` (D3; 9.3 clause 2).
    assert data.get("status") == "needs_human", data.get("status")
    ids = [str(one.get("id", "")) for one in data.get("decisions", [])]
    assert ids == ["merge.maintain"], ids

    # The checkpoint again, the same waiting: left (the record is not
    # replaced; the ended run answers from the closures).
    opened = batch["opened"]
    code, data, err = wfmp.checkpoint(root, run)
    assert code == 0, err
    assert _batch(root, mcycle)["opened"] == opened

    # The frame row of the survey answer beside it (3.5's keys).
    code, surveyed, err = wfmp.survey(root)
    assert code == 0, err
    frame = surveyed["config"]["frame"]
    assert "sweeps" in frame and "tree" in frame and "skipped" in frame


def test_mb_states_settled_holding_not_spent_is_left(tmp_path):
    """A batch answered and still holding, its decisions unsettled: left,
    so the next survey applies it."""
    root, run, mcycle = _ready(tmp_path)
    wfmp.checkpoint(root, run)
    _settle(root, f"merge.maintain@{mcycle}", "approve")
    settled = _batch(root, mcycle)
    assert settled["status"] == "approved"
    opened = settled["opened"]
    code, data, err = wfmp.checkpoint(root, run)
    assert code == 0, err
    again = _batch(root, mcycle)
    assert again["opened"] == opened, "the settled batch was replaced"
    # Nothing is settled by the checkpoint: that is the survey's row.
    story = _record(root, f"merge.{STORY}@{mcycle}")
    assert story["status"] == "open"


def test_mb_remedy(tmp_path):
    """Row 4: `vsdd decide merge.maintain approve`, typed as a person types
    it, and the command again (the next run) merges each story's own
    decision."""
    root, run, mcycle = _ready(tmp_path, stories=(STORY, "S-9.02"))
    from vsdd.state.decisions import decision_read

    wfmp.checkpoint(root, run)
    code, answer, err = wfmp.decide(root, f"merge.maintain@{mcycle}", "approve")
    assert code == 0, (err, answer)
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    for story in (STORY, "S-9.02"):
        record = decision_read(root, f"merge.{story}@{mcycle}")
        assert record["status"] == "approved", (story, record)
        assert record["note"] == "by merge.maintain"
        # The answer's session and name ride (3.6): the person's own.
        assert record.get("settled_by", "") != "", record
    # The remedy is per run: a new waiting story opens a new batch, for
    # the run the next survey opened.
    sbp.await_merge(root, mcycle, "S-9.03", patch_id="p3")
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    from vsdd.state.runs import run_admit

    run_admit(root, data["run_id"], "S-9.03")
    code, data, err = wfmp.checkpoint(root, data["run_id"])
    assert code == 0, err
    batch = _batch(root, mcycle)
    assert batch["status"] == "open"
    assert batch["accepted"] == [f"merge.S-9.03@{mcycle}"]
    # The spent answer names no stale excuse: the new packet carries no M2
    # (WR-wf-maintain-5: the answer settled its stories).
    packet = (root / ".factory" / "cycles" / mcycle / "decisions"
              / "merge.maintain.md").read_text(encoding="utf-8")
    assert "settled nothing" not in packet, packet


def test_mb_stale(tmp_path):
    """R4: an answer given for other patches settles nothing. Approve, then
    the first story's decision reopened over patch p2: the settled batch no
    longer holds, the next checkpoint opens the batch again with M2 first
    in its decided, and no story is settled."""
    root, run, mcycle = _ready(tmp_path, stories=(STORY, "S-9.02"))
    wfmp.checkpoint(root, run)
    code, answer, err = wfmp.decide(root, f"merge.maintain@{mcycle}", "approve")
    assert code == 0, (err, answer)
    # The batch is settled approved; the settlements wait for the survey.
    settled = _batch(root, mcycle)
    assert settled["status"] == "approved"
    assert _record(root, f"merge.{STORY}@{mcycle}")["status"] == "open"

    # The first story's decision is opened again over other patches: the
    # batch's digest is not the records' any more.
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle=mcycle, kind="merge", unit=STORY,
        detail={"summary": "other patches for the first story"},
        digest="p2", accepted=[])
    assert not _waiting_and_holds(root, mcycle, settled)

    # The next run's checkpoint: the batch reopens for what waits, with M2.
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    code, data, err = wfmp.checkpoint(root, data["run_id"])
    assert code == 0, err
    batch = _batch(root, mcycle)
    assert batch["status"] == "open", batch["status"]
    assert batch["accepted"] == [f"merge.{STORY}@{mcycle}", f"merge.S-9.02@{mcycle}"]
    packet = (root / ".factory" / "cycles" / mcycle / "decisions"
              / "merge.maintain.md").read_text(encoding="utf-8")
    assert "was approved for other patches" in packet, packet
    # Nothing was settled: the answer was for other patches.
    assert _record(root, f"merge.{STORY}@{mcycle}")["status"] == "open"
    assert _record(root, f"merge.S-9.02@{mcycle}")["status"] == "open"


def _waiting_and_holds(root, mcycle, record):
    from vsdd.state.surveys.row_maintain import batch_holds

    return bool(_waiting(root, mcycle)) and batch_holds(root, mcycle, record)


def test_mb_apply_needs_the_lock(tmp_path, monkeypatch):
    """The survey's row settles only under the run's lock: without a lock
    entry naming the run it settles nothing, however the batch stands."""
    root, run, mcycle = _ready(tmp_path, stories=(STORY, "S-9.02"))
    wfmp.checkpoint(root, run)
    _settle(root, f"merge.maintain@{mcycle}", "approve")
    from vsdd.state import locks
    from vsdd.state.surveys import FRAMES
    from vsdd.state.surveys.row_maintain import apply_batch

    monkeypatch.setattr(locks, "lock_holder",
                        lambda project, run_id: None, raising=False)
    ctx = SimpleNamespace(root=root, frame=FRAMES["maintain"],
                          cycle=mcycle, run_id=run, opened=[], errors=[])
    apply_batch(ctx)
    assert _record(root, f"merge.{STORY}@{mcycle}")["status"] == "open"
    assert _record(root, f"merge.S-9.02@{mcycle}")["status"] == "open"


def test_mb_waiting_reads_the_delivery(tmp_path):
    """A waiting story is one whose delivery awaits the merge: a story
    delivered (or descoped) since is no waiting story."""
    root, run, mcycle = _ready(tmp_path)
    wfmp.checkpoint(root, run)
    assert _waiting(root, mcycle), "no waiting story before the flip"
    from vsdd.state.cycles import closure_update

    def _delivered(record: dict) -> None:
        record.setdefault("delivery", {})["state"] = "delivered"

    closure_update(root, mcycle, "story", STORY, _delivered)
    assert _waiting(root, mcycle) == []


def test_mb_holds_reads_the_kind(tmp_path, monkeypatch):
    """`accepted` naming a decision of another kind never holds, whatever
    its digest, so the survey settles nothing over it. The story's own
    record is rewritten through the store — kind `finding`, id, digest and
    status kept — because `decision_open` cannot write an id of
    `merge.<story>` with another kind: only the kind check separates here
    (WR-wf-maintain-6)."""
    root, run, mcycle = _ready(tmp_path)
    wfmp.checkpoint(root, run)
    from vsdd.state.decisions import RECORD_CAP, _decision_path
    from vsdd.state.surveys.row_maintain import batch_digest, batch_holds
    from vsdd.state.store import read_record, write_record

    ident = f"merge.{STORY}@{mcycle}"
    story = _record(root, ident)
    path = _decision_path(root, mcycle, f"merge.{STORY}")
    recast = read_record(path, "decision-record")
    assert recast and recast["id"] == f"merge.{STORY}", recast
    recast["kind"] = "finding"
    write_record(path, recast, cap=RECORD_CAP, schema="decision-record")

    forged = batch_digest([{"id": ident, "digest": story["digest"]}])
    _open_batch_record(root, mcycle, [], digest=forged, accepted=[ident])
    _settle(root, f"merge.maintain@{mcycle}", "approve")
    record = _batch(root, mcycle)
    assert record["status"] == "approved", record
    assert not batch_holds(root, mcycle, record)
    # The survey's row settles nothing over it.
    _apply_and_open(root, mcycle, run, monkeypatch)
    assert _record(root, ident)["status"] == "open"


def test_mb_kill(tmp_path):
    """A kill between two settlements leaves a batch that still holds: the
    next survey settles the rest (5.2)."""
    root, run, mcycle = _ready(tmp_path, stories=(STORY, "S-9.02"))
    wfmp.checkpoint(root, run)
    _settle(root, f"merge.maintain@{mcycle}", "approve")
    # The first settlement only.
    _settle(root, f"merge.{STORY}@{mcycle}", "approve", "by merge.maintain")
    # The next survey: the batch still holds, the rest is settled.
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    other = _record(root, f"merge.S-9.02@{mcycle}")
    assert other["status"] == "approved", other
    assert other["note"] == "by merge.maintain"


def test_mb_keeps_answer(tmp_path):
    """5.3: a settled batch that holds and is not spent is never replaced
    by `open_batch`, whatever the checkpoint's rounds do."""
    root, run, mcycle = _ready(tmp_path)
    wfmp.checkpoint(root, run)
    _settle(root, f"merge.maintain@{mcycle}", "reject")
    settled = _batch(root, mcycle)
    for _round in range(2):
        code, data, err = wfmp.checkpoint(root, run)
        assert code == 0, err
        assert _batch(root, mcycle)["opened"] == settled["opened"]
    # The answer was a reject: the story's own decision is untouched.
    assert _record(root, f"merge.{STORY}@{mcycle}")["status"] == "open"


def test_mb_faults(tmp_path):
    """5.1: a corrupt batch record is the survey's Stop, named; `accepted`
    of no record or another kind never reads as holding."""
    root, run, mcycle = _ready(tmp_path)
    wfmp.checkpoint(root, run)
    path = (root / ".factory" / "cycles" / mcycle / "decisions"
            / "merge.maintain.json")
    path.write_text("{ not json", encoding="utf-8")
    code, data, err = wfmp.survey(root)
    assert code == 1, (code, data, err)

    # `accepted` naming an id of no record: the batch does not hold.
    from vsdd.state.decisions import decision_open
    from vsdd.state.surveys.row_maintain import batch_holds

    opened = decision_open(
        root, cycle=mcycle, kind="merge",
        packet="the junk batch",
        digest="junk", accepted=["merge.nobody@x"])
    assert opened["status"] == "open"
    assert not batch_holds(root, mcycle, opened)


#: The oracle's cells the differential's coverage is asserted over
#: (WR-wf-maintain-6): a settlement with approve and one with reject, a
#: settlement of two or more stories, an open batch kept (kept and open), a
#: holding spent batch with nothing waiting (kept, not open), and M2. The
#: value is the number of the case that first reached the cell.
MB_CELL_FIRST: dict = {}

#: How many cases the differential drew when it stopped.
MB_CASES: list = []


def test_mb_differential(tmp_path, monkeypatch):
    """5.4 (2): the second checker. The batches are generated by a seeded
    Random over the dimensions of 5.2's table — how many stories wait, the
    ids `accepted` names (the waiting ids, a subset, a superset, a foreign
    id), the digest — a dimension of its own, right or wrong over any
    accepted shape —, each named record's state (open, settled, opened
    again over other patches) and the answer's choice. The oracle is
    computed from 3.6's sentences over the records as they stand, and
    compared with what `apply_batch` and `open_batch` do to the real
    records (against every story decision of the cycle, the whole settled
    set). Cases are drawn until each cell of the oracle is reached, 96 at
    most, and the coverage is asserted over the cells, not over the
    dimension values."""
    import random

    from vsdd.state.store import StoreRefused

    rng = random.Random(20261202)
    seen: dict = {"stories": set(), "accepted": set(), "batch": set(),
                  "records": set(), "digest": set()}
    MB_CELL_FIRST.clear()
    cells: dict = {"approve": None, "reject": None, "settle-two": None,
                   "open-kept": None, "spent-kept": None, "m2": None}
    drawn = 0
    for number in range(96):
        drawn = number + 1
        count = rng.randint(1, 3)
        stories = (STORY, "S-9.02", "S-9.03")[:count]
        seen["stories"].add(count)
        root = wfmp.make(tmp_path, product_cycle=False)
        mcycle = wfmp.maintenance_cycle(root)
        code, data, err = wfmp.survey(root)
        assert code == 0, err
        run = data["run_id"]
        for patch, story in zip(("p1", "p2", "p3"), stories):
            sbp.await_merge(root, mcycle, story, patch_id=patch)
        from vsdd.state.runs import run_admit

        for story in stories:
            run_admit(root, run, story)
        _child_decisions(root, mcycle, run, stories, monkeypatch)
        waits = _waiting(root, mcycle)
        assert [one["story"] for one in waits] == list(stories), number

        # `accepted`: the waiting ids, a subset of them, a superset, or a
        # foreign id of no record (a subset needs a second story).
        shape = rng.choice(("equal", "subset", "superset", "foreign") if count > 1
                           else ("equal", "superset", "foreign"))
        seen["accepted"].add(shape)
        accepted = [one["id"] for one in waits]
        if shape == "subset":
            accepted = accepted[:rng.randrange(1, len(accepted))]
        elif shape == "superset":
            accepted = accepted + [f"merge.nobody{number}@{mcycle}"]
        elif shape == "foreign":
            accepted = [f"merge.nobody{number}@{mcycle}"]

        # The digest is its own dimension, right or wrong over any accepted
        # shape: a foreign id reads as no record, so no digest is right over
        # one, and a right choice over such a shape stands as wrong.
        waiting_ids = {one["id"] for one in waits}
        dig = rng.choice(("right", "wrong"))
        seen["digest"].add(dig)
        right = dig == "right" and bool(accepted) \
            and all(one in waiting_ids for one in accepted)
        digest = _digest_over(root, accepted) if right else "wrong"

        # The batch: open, or answered with one of the two choices.
        answered = rng.choice(("open", "approve", "reject"))
        seen["batch"].add(answered)
        _open_batch_record(root, mcycle, waits, digest=digest, accepted=accepted)
        if answered != "open":
            _settle(root, f"merge.maintain@{mcycle}", answered)

        # Each named record: left open, settled, or opened again over other
        # patches, which breaks the batch's digest and re-opens its story.
        for ident in [one for one in accepted if one in waiting_ids]:
            state = rng.choice(("open", "settled", "reopened"))
            seen["records"].add(state)
            if state == "settled":
                _settle(root, ident, rng.choice(("approve", "reject")))
            elif state == "reopened":
                from vsdd.state.surveys.packet import open_unit_decision

                open_unit_decision(
                    root, cycle=mcycle, kind="merge", unit=_story_of(ident),
                    detail={"summary": "other patches"}, digest="p2",
                    accepted=[])

        wanted = _sentences(root, mcycle)
        why = f"case {number}: {count} stories, {shape}, {dig}, {answered}"
        _run_case(root, mcycle, run, monkeypatch, wanted, why)

        # The coverage, over the oracle's cells, not the dimension values.
        def _hit(cell: str) -> None:
            if cells.get(cell) is None:
                cells[cell] = number

        choices = set(wanted["settled"].values())
        if "approve" in choices:
            _hit("approve")
        if "reject" in choices:
            _hit("reject")
        if len(wanted["settled"]) >= 2:
            _hit("settle-two")
        if wanted["kept"] and wanted["open"]:
            _hit("open-kept")
        if wanted["kept"] and not wanted["open"]:
            after = _batch(root, mcycle)
            named = [str(one) for one in ((after or {}).get("accepted") or [])]
            rests = bool(named)
            for one in named:
                try:
                    rests = rests and _record(root, one).get("status", "open") != "open"
                except StoreRefused:  # a foreign id of no record: unspent
                    rests = False
            if rests and not _waiting(root, mcycle):
                _hit("spent-kept")
        if wanted["m2"]:
            _hit("m2")
        if all(one is not None for one in cells.values()):
            break

    MB_CELL_FIRST.update(cells)
    MB_CASES.clear()
    MB_CASES.append(drawn)

    # The seed covers every dimension of the generator, and every cell of
    # the oracle's table was reached.
    assert seen["stories"] == {1, 2, 3}, seen
    assert seen["accepted"] == {"equal", "subset", "superset", "foreign"}, seen
    assert seen["batch"] == {"open", "approve", "reject"}, seen
    assert seen["records"] == {"open", "settled", "reopened"}, seen
    assert seen["digest"] == {"right", "wrong"}, seen
    assert all(one is not None for one in cells.values()), cells


def _digest_over(root, idents):
    """The digest over the named records as they stand."""
    from vsdd.state.surveys.row_maintain import batch_digest

    return batch_digest([{"id": one, "digest": _record(root, one)["digest"]}
                         for one in idents])


def _story_of(ident: str) -> str:
    """The story a qualified ``merge.<S>@<cycle>`` id names."""
    return str(ident).split("@", 1)[0][len("merge."):]


def _sentences(root, mcycle):
    """3.6's sentences over the records as they stand: what the survey's
    row settles under the run's lock, then what the checkpoint's row does
    with the batch — whether it stands, whether a freshly opened one
    carries M2, and whether what stands is open."""
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_read, decision_status, decisions_list
    from vsdd.state.surveys.row_maintain import BATCH, batch_digest
    from vsdd.state.store import StoreRefused

    # waiting: the open merge decisions of stories whose closure awaits.
    waits = []
    for qualified, record in decisions_list(root, cycle=mcycle, kind="merge"):
        bare = str(record.get("id", ""))
        if not bare.startswith("merge.") or bare == BATCH:
            continue
        if decision_status(root, qualified) != "open":
            continue
        story = bare[len("merge."):]
        closure = closure_read(root, mcycle, "story", story) or {}
        if str((closure.get("delivery") or {}).get("state", "")) != "awaiting_merge":
            continue
        waits.append({"id": qualified, "digest": str(record.get("digest", ""))})
    waits.sort(key=lambda one: one["id"])

    try:
        record = decision_read(root, f"{BATCH}@{mcycle}")
    except StoreRefused:
        record = None
    accepted = [str(one) for one in (record.get("accepted") or [])] \
        if record is not None else []
    choice = str(record.get("choice", "")) if record is not None else ""

    # holds: every named id reads as a merge decision of a story of the
    # cycle, and the digest over their records, as they stand, is the
    # batch's. spent: every named decision is settled.
    holds = False
    if record is not None and accepted:
        wanted, ok = [], True
        for ident in accepted:
            try:
                named = decision_read(root, ident)
            except StoreRefused:
                ok = False
                break
            if not isinstance(named, dict) or str(named.get("kind", "")) != "merge":
                ok = False
                break
            bare = str(named.get("id", ""))
            if not bare.startswith("merge.") or bare == BATCH:
                ok = False
                break
            wanted.append({"id": f"{bare}@{mcycle}",
                           "digest": str(named.get("digest", ""))})
        holds = ok and batch_digest(wanted) == str(record.get("digest", ""))

    def _is_open(ident):
        try:
            return decision_status(root, ident) == "open"
        except StoreRefused:
            return False

    # The survey's row: a settled batch that holds settles each named
    # decision still open, with the batch's choice.
    settled = {}
    if record is not None and str(record.get("status", "open")) != "open" \
            and holds and choice in ("approve", "reject"):
        for ident in accepted:
            if _is_open(ident):
                settled[_story_of(ident)] = choice
    # The settlements lift the named records out of the waiting and, when
    # the last one settles, spend the batch.
    waits = [one for one in waits if _story_of(one["id"]) not in settled]
    spent = bool(accepted) and all(not _is_open(ident) or _story_of(ident) in settled
                                   for ident in accepted)

    if record is None or str(record.get("status", "open")) == "open":
        # An open batch is left while it names exactly what waits and
        # holds; with nothing waiting it stands as it is.
        same = (not waits or holds) and [one["id"] for one in waits] == accepted
        if same or not waits:
            return {"settled": settled, "kept": record is not None,
                    "m2": False, "open": record is not None}
        return {"settled": settled, "kept": False, "m2": False, "open": True}

    # Settled, holding and not spent: left, so the next survey applies it.
    if holds and not spent:
        return {"settled": settled, "kept": True, "m2": False, "open": False}
    # Spent, or answered for other patches: opened again for what waits,
    # with M2 first when the answer settled nothing. Nothing opens over
    # nothing; the record stands as the checkpoint leaves it.
    if not waits:
        return {"settled": settled, "kept": True, "m2": False, "open": False}
    return {"settled": settled, "kept": False, "m2": bool(choice) and not holds,
            "open": True}


def _run_case(root, mcycle, run, monkeypatch, wanted, why):
    """The case's run, and the comparison with the oracle: the whole
    settled set over every story decision of the cycle, whether the record
    stands, M2, and what stands."""
    from vsdd.state.decisions import decisions_list
    from vsdd.state.surveys.row_maintain import BATCH, batch_record

    before = batch_record(root, mcycle)
    _apply_and_open(root, mcycle, run, monkeypatch)
    after = batch_record(root, mcycle)

    settled = {}
    for _qualified, record in decisions_list(root, cycle=mcycle, kind="merge"):
        bare = str(record.get("id", ""))
        if bare == BATCH:
            continue
        if record.get("status", "open") != "open" \
                and record.get("note", "") == "by merge.maintain":
            settled[bare[len("merge."):]] = str(record.get("choice", ""))
    assert settled == wanted["settled"], (why, settled)

    kept = before is not None and after is not None \
        and after["digest"] == before["digest"] \
        and after["opened"] == before["opened"]
    assert kept == wanted["kept"], (why, kept)
    assert (after is not None and after["status"] == "open") == wanted["open"], why
    packet = (root / ".factory" / "cycles" / mcycle / "decisions"
              / "merge.maintain.md").read_text(encoding="utf-8")
    assert ("settled nothing" in packet) == wanted["m2"], (why, packet)


def _settle(root, ident, choice, note="by the person"):
    from vsdd.state.decisions import settle_decision

    settle_decision(root, ident, choice, {}, note, "sess-person")


def _record(root, ident):
    from vsdd.state.decisions import decision_read

    return decision_read(root, ident)


def test_mb_no_story(tmp_path):
    """ORDER.md 9.3, clauses 1 and 2, with the batch open: no reader takes
    its unit for a story id, and the checkpoint lists it once."""
    root, run, mcycle = _ready(tmp_path)
    code, data, err = wfmp.checkpoint(root, run)
    assert code == 0, err
    # Clause 2: listed once, needs_human.
    ids = [str(one.get("id", "")) for one in data.get("decisions", [])]
    assert ids.count("merge.maintain") == 1, ids
    assert data.get("status") == "needs_human"
    # Clause 1: the failed-run restart reading takes the batch for no
    # story's: for the waiting story, the batch's settlement changes no
    # count; nothing is restarted for a story `maintain` either.
    from vsdd.state.unit_outcome import failed_runs

    before = failed_runs(root, mcycle, STORY, run, "2026-12-02T00:00:00Z")
    from vsdd.state.decisions import settle_decision

    settle_decision(root, f"merge.maintain@{mcycle}", "approve", {},
                    "by the person", "sess-person")
    after = failed_runs(root, mcycle, STORY, run, "2026-12-02T00:00:00Z")
    assert before == after, (before, after)
    maintain_runs = failed_runs(root, mcycle, "maintain", run,
                                "2026-12-02T00:00:00Z")
    assert maintain_runs in (0, before), maintain_runs
