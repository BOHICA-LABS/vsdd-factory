"""The round co-final-product-15: the close-out's entries in the status
report and the maintenance route, through the real commands and the real
store.

Entries here: ORCH-648 ruled way (B) — a maintenance cycle whose every
admitted story is descoped is a person's stop whose sentence names the next
maintain run and no command (the product's own close cannot take such a
cycle), the plan-less listing says ``descoped``, and the two readers of
``admitted`` say the same thing; co-final-product-15-C1-1 — the open wave's
counts and Stories block keep an admitted fix story after its delivery;
its C2-1 — the delivered ones alone: a descoped admission leaves the
open wave's counts and Stories block, and an admission whose admitting
run's record this clone does not hold is not the open wave's;
ORCH-600's point (3) — the plan-less listing of a fast-route cycle carries
the delivery's state and the pull request of a delivery that awaits a
merge; fix-route-blocked-fix-story C1-2 — the open wave's counts and
Stories block read the wave's own survey units beside the plan's members,
the class of ORCH-597 in the status.

Red on the base b2e87baa (measured 2026-12-06 by this round's scripts): the
guard answered ``this project state needs a route row that is not built
yet`` for the descoped-out maintenance cycle, the descoped story read
position ``red``, the awaiting-merge child carried no delivery state and no
pull request, and the wave's counts read ``1 of 1 stories delivered,
0 blocked`` beside the blocked fix story.

Red on the pass-1 mark 7e6d0961 (measured 2026-12-06 by the confirming
check): the stop still named ``vsdd cycle close``, which the close refuses
twice for such a cycle, and the wave's counts dropped an admitted story the
moment it was delivered.
"""

from __future__ import annotations


from vsdd.state.route import next_step
from vsdd.state.status_checks import brief as core_brief
from vsdd.state.status_report import status


def _wave_run_record(root, *, workflow: str = "wave",
                     subject: str | None = None) -> None:
    """The admitting run's record the leg's closures name (``admitted_by``
    ``r-20261205-1411-80``, a wave run of W-01), written where runs.py
    keeps it: run records are local and no fixture of the leg writes one
    (co-final-product-15-C2-1). ``workflow`` and ``subject`` stand for the
    readings the admission loop holds the record against (this round's
    C1-2a pins the workflow check)."""
    from tests.unit.test_fix_route_blocked_fix_story import CYCLE, RUN, WAVE
    from vsdd.state.runs import RUN_CAP, run_path
    from vsdd.state.store import write_record

    path = run_path(root, RUN)
    path.parent.mkdir(parents=True, exist_ok=True)
    write_record(path, {
        "id": RUN, "workflow": workflow, "subject": subject or WAVE,
        "repository": "",
        "cycle": CYCLE, "session": "sess-play",
        "start": "2026-12-05T14:11:00Z", "agents": 0, "parent": "",
        "stories": [], "request": "", "amendment": False, "ended": "",
    }, cap=RUN_CAP, schema="run-record")


def _descoped_out_maintenance(tmp_path):
    """ORCH-648's world: a maintenance cycle a maintain run opened, one fix
    story admitted by the real ``story new-fix --maintain``, its closure
    marked descoped — the words a person's ``descope`` on its blocked
    decision stores (surveys/units.py::descope, D2)."""
    from tests.unit.test_co_final_product_7_round import _maintenance_project
    from vsdd.state.cycles import closure_update

    ns, story = _maintenance_project(tmp_path, state="stopped")
    closure_update(ns, "maint-1", "story", story,
                   lambda record: record.update({
                       "state": "closed",
                       "closed": "2026-12-06T08:00:00Z",
                       "descoped": f"blocked.{story}@maint-1",
                   }))
    return ns, story


def test_a_maintenance_cycle_with_every_story_descoped_names_the_close(tmp_path):
    """ORCH-648, way (B): the cycle whose every admitted story is descoped
    is no row's — the route never closes it by itself. The stop names what
    the person can do, the next maintain run on schedule, which opens a new
    batch — and no command: the product's own close cannot take such a
    cycle. Measured on the mark 7e6d0961, typed as a person: without a
    version the close exits 2 asking the released version, with one it
    exits 1 on the missing approved release decision — a person who follows
    the stop the first cut wrote was refused twice."""
    ns, story = _descoped_out_maintenance(tmp_path)
    move = next_step(ns)
    assert move["kind"] == "human", move
    assert move["args"]["reason"] == (
        "every fix of the cycle was descoped: nothing is delivered to verify, "
        "and no command closes the cycle; the next maintain run on schedule "
        "opens a new batch in it"
    ), move
    # the close cannot take the cycle: the stop names no command
    assert "vsdd cycle close" not in move["args"]["reason"], move
    # the briefing's Next line carries the sentence whole: past the 200th
    # character it is cut, and the first cut's sentence lost its tail
    lines = dict(core_brief(status(ns), "sess"))
    assert f"Next: {move['args']['reason']}" in lines.values(), lines
    # the two readers of `admitted` say the same thing (ORCH-648): the
    # descoped closure is no admission to either
    from tests.unit.test_co_final_product_7_round import _maintenance_project
    from vsdd.state.preconditions import _admitted_units_of
    from vsdd.state.surveys.routes import _maintenance_admitted

    assert _maintenance_admitted(ns, "maint-1") == [], _maintenance_admitted(ns, "maint-1")
    assert _admitted_units_of(ns, "maint-1") == [], _admitted_units_of(ns, "maint-1")
    # an admitted story neither delivered nor descoped is still an admission
    # to both (the stopped world's maintain answer holds, ORCH-303's)
    ns2, story2 = _maintenance_project(tmp_path / "stopped", state="stopped")
    assert _maintenance_admitted(ns2, "maint-1") == [(story2, "")]
    assert _admitted_units_of(ns2, "maint-1") == [story2]


def test_the_plan_less_listing_reads_descoped_for_a_descoped_story(tmp_path):
    """ORCH-648: the status's plan-less listing says ``descoped`` for a
    descoped story — the closure's own word — where the ladder's position
    (story_unit's, read, not this round's) said nothing of it."""
    ns, story = _descoped_out_maintenance(tmp_path)
    obj = status(ns)
    # the closure's own word stands in the position, and the blocked step's
    # reason beside it: what blocked the story before the descope
    assert obj["stories"] == [{
        "id": story,
        "position": "descoped",
        "reason": "the delivery conflicts with the base: which side yields?",
    }], obj["stories"]


def test_a_fast_routes_awaiting_merge_child_names_its_pull_request(tmp_path):
    """ORCH-600, point (3): on a fast route the plan-less listing carries
    the delivery's state and the pull request of a delivery that awaits a
    merge, as the standard route's listing names the story at all — the
    person sees what the story waits on (measured on the base: position
    ``ready`` and nothing beside it)."""
    from tests.unit import survey_build_project as sbp
    from tests.unit.test_fix_feature_dead_end import _world

    root, cid = _world(tmp_path / "fast")
    sbp.admit(root, cid, story="S-9.02")
    sbp.deliver(root, cid, story="S-9.02")
    pr = ".factory/cycles/feature-1/pr-2.patch"
    sbp.await_merge(root, cid, "S-9.01", detail="protected path", pr=pr)
    obj = status(root)
    rows = {row["id"]: row for row in obj["stories"]}
    assert rows["S-9.01"] == {
        "id": "S-9.01", "position": "ready",
        "delivery": "awaiting_merge", "pr": pr,
    }, rows
    assert rows["S-9.02"]["position"] == "delivered", rows["S-9.02"]
    assert "delivery" not in rows["S-9.02"], rows["S-9.02"]


def test_the_open_waves_counts_and_stories_name_the_admitted_fix_story(tmp_path):
    """fix-route-blocked-fix-story-C1-2: the open wave's counts and Stories
    block read the wave's own survey units beside the plan's members — in
    the leg's state A the blocked fix story is counted under blocked and in
    the stories (the product's own rule: a blocked story counts as
    delivered), and it is listed, where the base counted ``1 of 1 stories
    delivered, 0 blocked`` and listed the member alone."""
    from tests.unit.test_fix_route_blocked_fix_story import _leg, FIX, MEMBER, WAVE

    root = _leg(tmp_path)
    obj = status(root)
    assert obj["cycle"]["wave"] == {
        "id": WAVE, "stories": 2, "delivered": 2, "blocked": 1,
    }, obj["cycle"]["wave"]
    assert [row["id"] for row in obj["stories"]] == [MEMBER, FIX], obj["stories"]
    assert obj["stories"][0]["position"] == "delivered", obj["stories"]
    # the briefing's Build line reads the same wave dict
    lines = dict(core_brief(obj, "sess"))
    assert "Build: wave W-01, 2 of 2 stories delivered, 1 blocked." in lines.values(), lines


def test_the_open_waves_counts_keep_a_delivered_admission(tmp_path):
    """co-final-product-15-C1-1: the wave's counts and Stories block keep
    an admitted fix story after its delivery. ``cycle_units`` answers the
    open units alone, so the first cut dropped the story from both the
    moment it was delivered: the leg's state A read ``{'stories': 2,
    'delivered': 2, 'blocked': 1}`` and, after the deliver, ``{'stories':
    1, 'delivered': 1, 'blocked': 0}`` with the Stories block listing the
    plan's member alone (measured on the mark 7e6d0961). The admission
    stands: the closure's ``admitted_by`` is read the way surveys/wave.py
    reads it, the delivered ones alone, and the leg's run record is
    written first — C2-1: a clone that does not hold the admitting run's
    record does not count that wave's delivered fix stories."""
    from tests.unit import survey_build_project as sbp
    from tests.unit.test_fix_route_blocked_fix_story import (
        CYCLE,
        FIX,
        MEMBER,
        WAVE,
        _leg,
    )

    root = _leg(tmp_path)
    _wave_run_record(root)
    sbp.deliver(root, CYCLE, FIX)
    obj = status(root)
    assert obj["cycle"]["wave"] == {
        "id": WAVE, "stories": 2, "delivered": 2, "blocked": 0,
    }, obj["cycle"]["wave"]
    assert [row["id"] for row in obj["stories"]] == [MEMBER, FIX], obj["stories"]
    assert obj["stories"][1]["position"] == "delivered", obj["stories"]
    # the briefing's Build line reads the same wave dict
    lines = dict(core_brief(obj, "sess"))
    assert "Build: wave W-01, 2 of 2 stories delivered, 0 blocked." in lines.values(), lines


def test_the_open_wave_leaves_an_admission_without_its_run_record(tmp_path):
    """co-final-product-15-C2-1, part (1): an admission whose admitting
    run's record this clone does not hold is not the open wave's — the
    survey skips it (``if run is None: continue``), the status counted it.
    Run records are local (``.factory/local/runs/<id>/run.json``), so in a
    clone that did not run the wave a fix story delivered in an earlier
    wave was counted and listed as the open wave's: the plan
    {W-01: [S-9.01], W-02: [S-9.02]}, the fix story S-0.03 admitted by the
    run of W-01 and delivered, W-01 closed — without the record the base
    read ``{'id': 'W-02', 'stories': 2, 'delivered': 1, 'blocked': 0}`` and
    listed S-0.03 beside the member (measured 2026-12-06 on this round's
    base); with the record it reads the one story, and without it, after
    C2-1, it reads the same."""
    from tests.unit import survey_build_project as sbp
    from tests.unit.test_fix_route_blocked_fix_story import (
        CYCLE,
        FIX,
        MEMBER,
        WAVE,
        _admitted_fix,
    )

    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [MEMBER], "W-02": ["S-9.02"]})
    sbp.wave_closed(root, WAVE)
    sbp.admit(root)
    sbp.deliver(root)
    _admitted_fix(root, FIX)
    sbp.deliver(root, CYCLE, FIX)
    want = {"id": "W-02", "stories": 1, "delivered": 0, "blocked": 0}
    obj = status(root)
    assert obj["cycle"]["wave"] == want, obj["cycle"]["wave"]
    assert [row["id"] for row in obj["stories"]] == ["S-9.02"], obj["stories"]
    _wave_run_record(root)
    obj = status(root)
    assert obj["cycle"]["wave"] == want, obj["cycle"]["wave"]
    assert [row["id"] for row in obj["stories"]] == ["S-9.02"], obj["stories"]
    # the admitting run's own wave keeps its delivered admission: read as
    # the open wave W-01, the counts keep it (C1-1's promise, C2-1's
    # reading, the same record)
    sbp.wave_closed(root, WAVE, closed=False)
    obj = status(root)
    assert obj["cycle"]["wave"] == {
        "id": WAVE, "stories": 2, "delivered": 2, "blocked": 0,
    }, obj["cycle"]["wave"]
    assert [row["id"] for row in obj["stories"]] == [MEMBER, FIX], obj["stories"]


def test_a_descoped_admission_leaves_the_open_waves_counts(tmp_path):
    """co-final-product-15-C2-1, part (2): a descoped admission is no story
    still to deliver — the filter keeps the delivered ones alone, the
    docstring and the comment with it. On the leg's state A, after the
    person's ``vsdd decide blocked.S-0.03 descope`` and the wave's survey,
    the base read ``Build: wave W-01, 1 of 2 stories delivered,
    0 blocked.`` and listed the descoped story at ``ready``, where the
    tree before co-final-product-15 read ``1 of 1 stories delivered``
    (measured 2026-12-06 through the real commands); after C2-1 the
    story is out of the count and out of the list. The leg's run record is
    written first: the wave's run is this clone's own."""
    from tests.unit.test_fix_route_blocked_fix_story import (
        CYCLE,
        FIX,
        MEMBER,
        WAVE,
        _leg,
    )
    from vsdd.state.cycles import closure_update

    root = _leg(tmp_path)
    _wave_run_record(root)
    closure_update(root, CYCLE, "story", FIX,
                   lambda record: record.update({
                       "state": "closed", "closed": "2026-12-06T09:00:00Z",
                       "descoped": f"blocked.{FIX}@{CYCLE}"}))
    obj = status(root)
    assert obj["cycle"]["wave"] == {
        "id": WAVE, "stories": 1, "delivered": 1, "blocked": 0,
    }, obj["cycle"]["wave"]
    assert [row["id"] for row in obj["stories"]] == [MEMBER], obj["stories"]
    assert obj["stories"][0]["position"] == "delivered", obj["stories"]
    # the briefing's Build line reads the same wave dict
    lines = dict(core_brief(obj, "sess"))
    assert "Build: wave W-01, 1 of 1 stories delivered, 0 blocked." in lines.values(), lines


def test_a_settled_descope_leaves_the_counts_before_the_survey(tmp_path):
    """co-final-product-69-C1-1: between the person's ``vsdd decide
    blocked.S-0.03 descope`` and the wave's next survey the story is out of
    the wave's counts and Stories block already — the decision's status
    ``rejected`` is the one the next survey's admit_units descopes on
    (P11), and until that survey the closure reads neither delivered nor
    descoped, so ``cycle_units`` kept answering it: on the mark c35741df
    the plain status printed ``Build: wave W-01, 1 of 2 stories delivered,
    0 blocked.`` and listed ``S-0.03: ready`` (measured 2026-12-06, this
    round's measure on the mark; the tree before co-final-product-15 read
    ``1 of 1``). The route and the surveys are unchanged: the next step
    stays ``workflow wave``."""
    from tests.unit import story_ready
    from tests.unit.test_fix_route_blocked_fix_story import (
        CYCLE,
        FIX,
        FIX_DECISION,
        MEMBER,
        WAVE,
        _leg,
    )

    root = _leg(tmp_path)
    _wave_run_record(root)
    # the person's terminal settle: no caller marker, HOME outside the
    # project (the way tests/unit/test_fix_persons_word.py plays it)
    code, out, err = story_ready.run_vsdd(
        root, "decide", FIX_DECISION, "descope", "--", "not wanted",
        environ={"HOME": str(root.parent)})
    assert code == 0, (out, err)
    from vsdd.state.story_unit import unit_decisions

    blocking = unit_decisions(root, CYCLE, FIX)["blocking"]
    assert blocking["status"] == "rejected", blocking
    # the survey has not run: the closure is not marked descoped yet, and
    # the wave's counts already leave the story out
    obj = status(root)
    assert obj["cycle"]["wave"] == {
        "id": WAVE, "stories": 1, "delivered": 1, "blocked": 0,
    }, obj["cycle"]["wave"]
    assert [row["id"] for row in obj["stories"]] == [MEMBER], obj["stories"]
    assert obj["stories"][0]["position"] == "delivered", obj["stories"]
    lines = dict(core_brief(obj, "sess"))
    assert "Build: wave W-01, 1 of 1 stories delivered, 0 blocked." in lines.values(), lines
    from vsdd.state.route import next_step

    assert next_step(root) == {
        "kind": "workflow", "command": "wave", "args": {},
    }, next_step(root)


def test_the_admitting_runs_workflow_is_the_waves(tmp_path):
    """co-final-product-69-C1-2, part (1): the admission loop holds the
    admitting run's record against the wave's own — a run record that says
    workflow ``story`` admits no wave's delivered fix story. Without the
    workflow check the delivered S-0.03 was counted and listed (measured on
    the mark c35741df: a break that removes the check read ``{'id': 'W-01',
    'stories': 2, 'delivered': 2, 'blocked': 0}`` with S-0.03 listed, where
    the mark reads ``1 of 1``). The subject check is held by
    test_the_open_wave_leaves_an_admission_without_its_run_record."""
    from tests.unit import survey_build_project as sbp
    from tests.unit.test_fix_route_blocked_fix_story import (
        CYCLE,
        FIX,
        MEMBER,
        WAVE,
        _leg,
    )

    root = _leg(tmp_path)
    _wave_run_record(root, workflow="story", subject=WAVE)
    sbp.deliver(root, CYCLE, FIX)
    obj = status(root)
    assert obj["cycle"]["wave"] == {
        "id": WAVE, "stories": 1, "delivered": 1, "blocked": 0,
    }, obj["cycle"]["wave"]
    assert [row["id"] for row in obj["stories"]] == [MEMBER], obj["stories"]


def test_a_descoped_admission_awaiting_merge_stays_out(tmp_path):
    """co-final-product-69-C1-2, part (2): the delivered-only filter holds
    a descoped closure whose delivery awaits a merge too — the closure
    carries a ``delivery``, but no ``merged_sha``, and the wave took the
    story out. Replacing the filter with one that keeps any delivery
    counted the story (measured on the mark c35741df: the break read
    ``{'id': 'W-01', 'stories': 2, 'delivered': 2, 'blocked': 1}`` with
    S-0.03 listed, where the mark reads ``1 of 1``)."""
    from tests.unit import survey_build_project as sbp
    from tests.unit.test_fix_route_blocked_fix_story import (
        CYCLE,
        FIX,
        MEMBER,
        WAVE,
        _leg,
    )
    from vsdd.state.cycles import closure_update

    root = _leg(tmp_path)
    _wave_run_record(root)
    sbp.await_merge(root, CYCLE, FIX, pr=".factory/cycles/feature-1/pr-2.patch")
    closure_update(root, CYCLE, "story", FIX,
                   lambda record: record.update({
                       "state": "closed", "closed": "2026-12-06T10:00:00Z",
                       "descoped": f"blocked.{FIX}@{CYCLE}"}))
    obj = status(root)
    assert obj["cycle"]["wave"] == {
        "id": WAVE, "stories": 1, "delivered": 1, "blocked": 0,
    }, obj["cycle"]["wave"]
    assert [row["id"] for row in obj["stories"]] == [MEMBER], obj["stories"]


def test_an_unreadable_decision_store_keeps_the_open_waves_counts(tmp_path):
    """co-final-product-69-C2-1, its tests half: the read of a story's
    blocking decision in the open wave's units is guarded — a decision
    record of the cycle that does not parse is no rejection, and the wave
    keeps the answer the tree gave before that read was added. On the leg's
    state A with its run record, ``{not json`` in the fix story's decision
    record: the wave reads ``{'id': 'W-01', 'stories': 2, 'delivered': 1,
    'blocked': 0}`` and lists both stories (measured 2026-12-06 on the
    round's base d847f584 and on its last mark 903583ed, equal). With the
    guard taken out the whole cycle section fails (``cycle`` is None); with
    the guard answering a rejection the fix story leaves the counts: the
    two break rows cofp69-c2-1-*. Two shapes the pinned answer carries, as
    the independent reviewer asked it be said: the wave reads ``blocked:
    0`` with the unreadable store — the open blocked decision goes
    uncounted by ``_blocked``'s own catch-all, the base's answer — and the
    guard names the store's own errors (``StoreError``) and the file
    system's (``OSError``) and no more, so a fault of the code itself
    rises as every other fault of the status does."""
    from tests.unit.test_fix_route_blocked_fix_story import (
        CYCLE,
        FIX,
        MEMBER,
        WAVE,
        _leg,
    )
    from vsdd.state.decisions import _decisions_dir

    root = _leg(tmp_path)
    _wave_run_record(root)
    (_decisions_dir(root, CYCLE) / f"blocked.{FIX}.json").write_text(
        "{not json", encoding="utf-8")
    obj = status(root)
    assert obj["cycle"] is not None, obj
    assert obj["cycle"]["wave"] == {
        "id": WAVE, "stories": 2, "delivered": 1, "blocked": 0,
    }, obj["cycle"]["wave"]
    assert [row["id"] for row in obj["stories"]] == [MEMBER, FIX], obj["stories"]


def test_the_wave_counts_leave_a_position_fault_uncounted(tmp_path):
    """The independent reviewer's break O3 (co-final-product-69-C2-1's
    rider): the wave's counts hold a fault of the position's own read
    without counting the story delivered — the ``except`` of _wave_counts
    answers ``""``, and a story that is not delivered and not blocked is
    counted in neither figure. In the leg's state A the fix story's green
    evidence record does not parse (the story holds a worktree and a
    delivery base, so the lookup reads its evidence directory), the
    position raises, and the wave reads ``{'id': 'W-01', 'stories': 2,
    'delivered': 2, 'blocked': 1}`` — the blocked fix story counted as
    delivered by the product's own rule. With the except answering
    ``delivered`` the ``elif`` is skipped and the wave reads
    ``blocked: 0``: the break row cofp69-c2-1-o3-position-fault-reads-
    delivered."""
    import subprocess

    from tests.unit.test_fix_route_blocked_fix_story import (
        CYCLE,
        FIX,
        MEMBER,
        WAVE,
        _leg,
    )

    root = _leg(tmp_path)
    _wave_run_record(root)
    # the readings the green lookup needs before it reads the records: the
    # story's worktree holds a head, the closure's delivery a base
    tree = root / ".worktrees" / FIX
    tree.mkdir(parents=True)
    env = {
        "GIT_CONFIG_GLOBAL": str(tmp_path / "gitconfig"),
        "GIT_CONFIG_NOSYSTEM": "1",
        "HOME": str(tmp_path),
    }
    subprocess.run(["git", "init", "-q"], cwd=tree, check=True, env=env)
    (tree / "f.txt").write_text("x", encoding="utf-8")
    subprocess.run(["git", "add", "f.txt"], cwd=tree, check=True, env=env)
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@x", "commit", "-qm", "a"],
        cwd=tree, check=True, env=env,
    )
    from vsdd.state.cycles import closure_update

    closure_update(root, CYCLE, "story", FIX,
                   lambda record: record.setdefault("delivery", {}).update({"base": "0" * 40}))
    (root / ".factory" / "local" / "evidence" / FIX).mkdir(parents=True, exist_ok=True)
    (root / ".factory" / "local" / "evidence" / FIX / "green.000000000000.json").write_text(
        "{not json", encoding="utf-8")
    obj = status(root)
    assert obj["cycle"] is not None, obj
    assert obj["cycle"]["wave"] == {
        "id": WAVE, "stories": 2, "delivered": 2, "blocked": 1,
    }, obj["cycle"]["wave"]
    # the Stories block's own read answers the empty position for the story
    # whose position faulted (its own guard, unchanged)
    assert [row["id"] for row in obj["stories"]] == [MEMBER, FIX], obj["stories"]
    assert obj["stories"][1]["position"] == "", obj["stories"]


def test_a_code_fault_in_the_decision_read_fails_the_cycle_section(
        tmp_path, monkeypatch):
    """co-final-product-69-C2-1, the narrowing held: the guard around the
    read of a story's blocking decision names the store's errors
    (``StoreError``) and the file system's (``OSError``), and a fault of the
    code itself rises as every other fault of the status does — a
    ``TypeError`` from that read fails the whole cycle section (``cycle``
    is None, one ``section_failed`` problem carries the fault's text), where
    the first cut's wide ``except Exception`` swallowed it and kept the
    section standing. _wave_stories imports the read at call time, so the
    patch on the module reaches it."""
    import vsdd.state.story_unit as story_unit

    from tests.unit.test_fix_route_blocked_fix_story import _leg

    root = _leg(tmp_path)
    _wave_run_record(root)

    def _broken_read(*args, **kwargs):
        raise TypeError("a fault of the code itself")

    monkeypatch.setattr(story_unit, "unit_decisions", _broken_read)
    obj = status(root)
    assert obj["cycle"] is None, obj["cycle"]
    named = [p for p in obj["problems"] if p["code"] == "section_failed"]
    assert any("a fault of the code itself" in p["text"] for p in named), \
        obj["problems"]


def test_an_os_error_of_the_decision_read_keeps_the_open_waves_counts(
        tmp_path, monkeypatch):
    """co-final-product-69-C2-1, the narrowing held: the file system's own
    error is one the guard catches by name — a ``PermissionError`` from the
    read of a story's blocking decision keeps the open wave's counts and its
    Stories block, where an except narrowed to ``StoreError`` alone (the
    break row cofp69-c2-1-os-error-arm-dropped) fails the whole cycle
    section. On the mark's code the wave read ``{'id': 'W-01',
    'stories': 2, 'delivered': 2, 'blocked': 1}`` — the stand-in also
    reaches the position's read, whose own except answers ``''`` — so only
    the stories' presence is pinned here, not the delivered figure."""
    import vsdd.state.story_unit as story_unit

    from tests.unit.test_fix_route_blocked_fix_story import FIX, MEMBER, _leg

    root = _leg(tmp_path)
    _wave_run_record(root)

    def _denied_read(*args, **kwargs):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(story_unit, "unit_decisions", _denied_read)
    obj = status(root)
    assert obj["cycle"] is not None, obj
    wave = obj["cycle"]["wave"]
    assert wave is not None and wave["stories"] == 2, wave
    assert [row["id"] for row in obj["stories"]] == [MEMBER, FIX], obj["stories"]
