"""ORCH-1516, the close-out round co-final-product-294: the route names an
open blocked decision of any frame of the cycle.

Base truth, measured on b9678a87 by replaying the kept leg play of
co-final-product-266's report (world B, the landed verify world) through the
real ``survey``, ``checkpoint`` and ``status`` commands: with ``blocked.plan``
open on the open cycle, the checkpoint that opened it answered
``status blocked`` beside ``next {workflow verify}``, ``vsdd status`` named the
workflow and not the decision, and after ``release approve`` the route went on
to ``{workflow release}`` — a person asked a question nothing waited for, a
driver that reads ``status`` stopped where a session that reads ``next`` went
on, and a frame blocked for a reason was run past.

The rule (the orchestrating session's ruling on ORCH-1493 part (c)): before
any row answers a workflow, an open decision of kind blocked on a frame of the
open cycle — ``blocked.<frame>``, whatever frame the route is at — answers the
person's line ``the decisions: <ids>`` with the ids in ``args.decisions``. One
home, the route's wrap: the checkpoint's ``next`` asks the route
(``surveys/steps.py::route_next``) and the status's ``next`` asks the route
(``state/status_report.py``), so no second copy composes it. Bounds the base
lands and this round keeps: rows 15 and 16 (a story's or a wave's own
decision) answer as on the base; a decision of another cycle or of the
standing cycle holds nothing; a frame's own close decision of another kind
(the plan close's ``plan``, the ingest close's standing ``spec``) is the
landed design and does not move.

Red first on the base, through the real commands, in
:class:`test_blocked_plan_of_the_open_cycle_holds_the_route` (the leg's three
answers (i), (ii), (iii)); the runs' times are the store's own stamps, the
world the leg report played twice equal on base and mark.
"""

from __future__ import annotations

import json
import signal

import pytest

from tests.unit import story_progress
from tests.unit import survey_build_project as sbp
from tests.unit import survey_plan_project as spp
from tests.unit import verdicts_rest_fixtures as support
from tests.unit import wf_maintain_project as wfm

WAVE = "w1"
SESSION = "sess-co-final-product-294"

BLOCKED_PLAN = {"kind": "human", "command": "",
                "args": {"reason": "the decisions: blocked.plan",
                         "decisions": ["blocked.plan"]}}
VERIFY = {"kind": "workflow", "command": "verify", "args": {}}
SPEC = {"kind": "workflow", "command": "spec", "args": {}}
INGEST = {"kind": "workflow", "command": "ingest", "args": {}}


@pytest.fixture(autouse=True)
def _bounded():
    """The leg's bound: a world of this round runs under two minutes."""
    def _late(_signum, _frame):
        raise TimeoutError("the round's world ran past its bound")

    previous = signal.signal(signal.SIGALRM, _late)
    signal.alarm(120)
    yield
    signal.alarm(0)
    signal.signal(signal.SIGALRM, previous)


def _vsdd(root, key, *args):
    """One real ``vsdd`` dispatch, HOME outside the project, the caller's
    key carried (the tree's own tests' arrangement)."""
    return sbp.vsdd(root, *args, key=key, home=root.parent / "home")


def _world(tmp_path):
    """The leg's world B: the landed verify world — brief and spec approved,
    one open product cycle, the plan closed on one planned wave, the wave
    closed, the gate-release promise stood in."""
    from tests.unit.survey_plan_project import caller_key

    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [story_progress.STORY]})
    sbp.admit(root, story_progress.CYCLE, story_progress.STORY)
    sbp.wave_closed(root, WAVE)
    return root, caller_key(root)


def _standing_ok(root):
    """The gate-release stand-in's answer, the leg's own (full convergence)."""
    return {
        "ok": True, "error": "", "cycle": story_progress.CYCLE,
        "sha": sbp.head_of(root), "base": "", "route": "standard",
        "required": (), "checks": {}, "out_of_date": [], "complete": True,
        "proven": ["prop-1"], "flaky": [],
    }


def _stuck_plan(root, key, runs=6):
    """Plan runs in delta scope, each checkpointed, until the stuck rule
    opens a ``blocked`` decision or the runs are spent. The run records'
    stamps are the store's own; the count travels out of the clock."""
    for _ in range(1, runs + 1):
        _code, out, _err = _vsdd(root, key, "survey", "plan", "--json")
        run_id = json.loads(out).get("run_id")
        assert run_id, out
        _code, out, _err = _vsdd(root, key, "checkpoint", "plan",
                                 "--run", run_id, "--json")
        opened = json.loads(out)
        _code, out, _err = _vsdd(root, key, "status", "--json")
        seen = json.loads(out)
        if any(str(row.get("id", "")).startswith("blocked.")
               for row in opened.get("decisions") or []):
            return opened, seen
    raise AssertionError("the stuck rule opened no blocked decision")


class TestBlockedPlanOfTheOpenCycleHoldsTheRoute:
    """The leg's three answers, red first through the real commands."""

    def test_blocked_plan_of_the_open_cycle_holds_the_route(self, tmp_path,
                                                            monkeypatch):
        root, key = _world(tmp_path)
        sbp.gr_stand_in(monkeypatch, standing=_standing_ok(root))

        # The bound at the start: nothing open, the route answers verify.
        _code, out, _err = _vsdd(root, key, "status", "--json")
        assert json.loads(out)["next"] == VERIFY

        # The stuck rule opens blocked.plan (2 plan runs without a stage
        # entry and without a decision).
        opened, seen = _stuck_plan(root, key)

        # (i) the checkpoint: `blocked` stands beside the human line now.
        assert opened["status"] == "blocked"
        assert [row["id"] for row in opened["decisions"]] == ["blocked.plan"]
        assert opened["next"] == BLOCKED_PLAN

        # (ii) the status with blocked.plan open and nothing else names the
        # decision (the base named the workflow).
        assert [row["id"] for row in seen["decisions"]] == ["blocked.plan"]
        assert seen["next"] == BLOCKED_PLAN

        # The verify run to its close, which opens `release` for a person
        # over the open blocked.plan: the last row's list, the base's own.
        _code, out, _err = _vsdd(root, key, "survey", "verify", "--json")
        run_id = json.loads(out)["run_id"]
        support.store_pass(root, run_id, sbp.head_of(root), "",
                           workflow="verify", method="review-system",
                           agent_type="vsdd-factory:adversary", pass_=1,
                           name="review-adversary-l1-p1", findings=[])
        support.use_rounds(monkeypatch, [{
            "run": run_id, "round": 1, "sha": sbp.head_of(root),
            "passed": True, "findings": [],
            "needs": {"security": False, "ui": False}, "batches": 0,
            "holdout": {"seed": "", "contracts": {}},
        }], workflow="release")
        _code, out, _err = _vsdd(root, key, "checkpoint", "verify",
                                 "--run", run_id, "--json")
        closed = json.loads(out)
        assert closed["next"]["kind"] == "human"
        assert closed["next"]["args"]["decisions"] == ["blocked.plan",
                                                       "release"]

        # (iii) release settled approve, blocked.plan still open: the route
        # names the decision (the base named {workflow release}).
        from vsdd.state.decisions import settle_decision

        settle_decision(root, f"release@{story_progress.CYCLE}", "approve",
                        [], "", SESSION)
        _code, out, _err = _vsdd(root, key, "status", "--json")
        after = json.loads(out)
        assert [row["id"] for row in after["decisions"]] == ["blocked.plan"]
        assert after["next"] == BLOCKED_PLAN


class TestTheRulesBounds:
    """The cells that move are exactly the states with an open
    blocked.<frame> of the open cycle where the base answered a workflow."""

    def test_an_open_blocked_frame_holds(self, tmp_path):
        from vsdd.state.decisions import decision_open

        root, _key = _world(tmp_path)
        decision_open(root, cycle=story_progress.CYCLE, kind="blocked",
                      subject="plan", reason="environment",
                      packet="# the packet\n")
        assert _next(root) == BLOCKED_PLAN

    def test_a_close_kind_on_the_plan_frame_holds_not(self, tmp_path):
        """The rule's kind bound: an open ``spec-gap.plan`` or
        ``finding.plan`` of the open cycle holds not — the wrap takes the
        kind ``blocked`` alone (red under the break
        orch1516-kind-filter-off, where every kind's open decision of a
        frame answers the person's line)."""
        from vsdd.state.decisions import decision_open

        for kind in ("spec-gap", "finding"):
            root, _key = _world(tmp_path / kind)
            decision_open(root, cycle=story_progress.CYCLE, kind=kind,
                          subject="plan", reason="environment",
                          packet="# the packet\n")
            assert _next(root) == VERIFY, kind

    def test_two_frames_listed(self, tmp_path):
        """Two frames whose unit is the frame's own name are both listed. The
        wave is not one of them: its unit is the open wave, so
        ``blocked.wave`` holds nothing
        (test_blocked_wave_still_answers_the_wave_workflow) and the second
        frame here is the release's."""
        from vsdd.state.decisions import decision_open

        root, _key = _world(tmp_path)
        for subject in ("plan", "release"):
            decision_open(root, cycle=story_progress.CYCLE, kind="blocked",
                          subject=subject, reason="environment",
                          packet="# the packet\n")
        answer = _next(root)
        assert answer["args"]["decisions"] == ["blocked.plan",
                                               "blocked.release"]

    def test_a_non_frame_subject_holds_not(self, tmp_path):
        """A story's blocked decision stays with the rows that name it
        (rows 15 and 16 answer as on the base)."""
        from vsdd.state.decisions import decision_open

        root, _key = _world(tmp_path)
        decision_open(root, cycle=story_progress.CYCLE, kind="blocked",
                      subject=story_progress.STORY, reason="environment",
                      packet="# the packet\n")
        assert _next(root) == VERIFY

    def test_a_settled_blocked_holds_not(self, tmp_path):
        """No move where no blocked decision of the cycle reads open."""
        from vsdd.state.decisions import decision_open, settle_decision

        root, _key = _world(tmp_path)
        decision_open(root, cycle=story_progress.CYCLE, kind="blocked",
                      subject="plan", reason="environment",
                      packet="# the packet\n")
        settle_decision(root, f"blocked.plan@{story_progress.CYCLE}",
                        "retry", [], "", SESSION)
        assert _next(root) == VERIFY

    def test_the_standing_cycle_holds_not(self, tmp_path):
        from vsdd.state.decisions import decision_open

        root, _key = _world(tmp_path)
        decision_open(root, cycle="_standing", kind="blocked", subject="plan",
                      reason="environment", packet="# the packet\n")
        assert _next(root) == VERIFY

    def test_another_cycle_holds_not(self, tmp_path):
        from vsdd.state.decisions import decision_open
        from vsdd.state.route import _held_by_decision

        root, _key = _world(tmp_path)
        hotfix = sbp.open_hotfix(root)
        decision_open(root, cycle=hotfix, kind="blocked", subject="plan",
                      reason="environment", packet="# the packet\n")
        answer = {"kind": "workflow", "command": "verify", "args": {}}
        assert _held_by_decision(root, dict(answer)) == answer

    def test_the_ingest_answer_reads_the_standing_cycle_alone(self, tmp_path):
        """The standing cycle's route: the wrap adds no hold of its own —
        the open cycle's blocked decision holds not the standing cycle's
        ingest, whose survey reads the standing cycle (the base's read)."""
        from vsdd.state.decisions import decision_open
        from vsdd.state.route import _held_by_decision

        root, _key = _world(tmp_path)
        decision_open(root, cycle=story_progress.CYCLE, kind="blocked",
                      subject="plan", reason="environment",
                      packet="# the packet\n")
        answer = {"kind": "workflow", "command": "ingest", "args": {}}
        assert _held_by_decision(root, dict(answer)) == answer


class TestAFramesOwnCloseDecisionDoesNotMove:
    """The plan close's ``plan``, the ingest close's standing ``spec`` and
    the discover close's ``ideas`` read open beside a workflow next: the
    landed design, kinds other than blocked, and so not this rule's to
    move. The last two are the report's own cells, play of round
    co-final-product-266 (cells ingest__open, discover__open)."""

    def test_the_plan_decision_beside_the_verify_workflow(self, tmp_path):
        from vsdd.state.decisions import decision_open

        root, _key = _world(tmp_path)
        decision_open(root, cycle=story_progress.CYCLE, kind="plan",
                      packet="# the plan\n")
        assert _next(root) == VERIFY

    def test_the_ingest_close_standing_spec_holds_not(self, tmp_path):
        """The ingest close's standing ``spec`` (``spec@_standing``) beside
        the workflow spec: the brief is approved, the product cycle open and
        the standing decision of the ingest's own kind reads open — the
        route answers spec, as the cell answered before the rule."""
        from vsdd.state.decisions import decision_open

        root = spp.make(tmp_path / "ingest-spec", brief=False)
        spp.approve_brief(root)
        decision_open(root, cycle="_standing", kind="spec",
                      packet="# the recovered baseline\n")
        assert _next(root) == SPEC

    def test_the_discover_close_ideas_holds_not(self, tmp_path):
        """The discover close's ``ideas`` (``ideas@_standing``) beside the
        workflow ingest: no baseline and no brief, the standing decision of
        the discovery's own kind reads open — the route answers ingest, as
        the cell answered before the rule."""
        from vsdd.state.decisions import decision_open

        root = spp.make(tmp_path / "discover-ideas", brief=False,
                        with_cycle=False)
        decision_open(root, cycle="_standing", kind="ideas",
                      packet="# the ideas\n")
        assert _next(root) == INGEST

    def test_the_standing_cycle_holds_not_the_ingest(self, tmp_path):
        """The ingest survey reads the standing cycle, so the standing
        cycle's own predicate holds it there (the base's read); this
        round's rule adds no hold of its own on the standing cycle — an
        open blocked.<frame> of the standing cycle leaves the answer."""
        from vsdd.state.decisions import decision_open
        from vsdd.state.route import _held_by_decision

        root, _key = _world(tmp_path)
        decision_open(root, cycle="_standing", kind="blocked", subject="plan",
                      reason="environment", packet="# the packet\n")
        answer = {"kind": "workflow", "command": "ingest", "args": {}}
        assert _held_by_decision(root, dict(answer)) == answer


def _next(root):
    from vsdd.state.route import next_step

    return next_step(root)


class TestTheHoldsOwnBounds:
    """Two bounds of the hold that no test held (the report's repair, tests
    alone): a blocked decision that a person settled holds nothing after
    each of the five words the store takes (``retry`` in
    test_a_settled_blocked_holds_not; ``direct``, ``descope``, ``skip`` and
    ``open-spike`` here), and where the cycle the survey reads cannot be
    told the wrap reads no decision at all."""

    def test_a_blocked_frame_settled_direct_or_descope_holds_not(self,
                                                                 tmp_path):
        """No dead end: ``direct`` leaves the decision at ``revise`` and
        ``descope`` at ``rejected``; neither reads open, so the route goes
        on (red under the break orch1516-status-bound-off, where only an
        approved decision lets the route go and the person's line stands
        for ever). ``skip``, taken for a decision opened with ``skips``,
        and ``open-spike``, taken for one opened with the reason
        ``spike_limit``, leave it at ``approved`` and the route goes on as
        well (red under the breaks orch1516-skip-settlement-counted-open
        and orch1516-open-spike-settlement-counted-open)."""
        from vsdd.state.decisions import decision_open, settle_decision

        for verb, note, values, opening in (
                ("direct", "the plan stands as it is", [], {}),
                ("descope", "", [], {}),
                ("skip", "", [], {"skips": True}),
                ("open-spike", "", [("name", "sp-1")],
                 {"reason": "spike_limit"})):
            root, _key = _world(tmp_path / verb)
            decision_open(root, cycle=story_progress.CYCLE, kind="blocked",
                          subject="plan", packet="# the packet\n",
                          **{"reason": "environment", **opening})
            assert _next(root) == BLOCKED_PLAN, verb
            settle_decision(root, f"blocked.plan@{story_progress.CYCLE}",
                            verb, values, note, SESSION)
            assert _next(root) == VERIFY, verb

    def test_no_cycle_to_read_holds_nothing(self, tmp_path):
        """Where the survey's cycle cannot be told (no cycle open, or two
        open for a frame that reads the single one) the wrap reads no
        decision and the walk's answer stands (red under the break
        orch1516-empty-cycle-guard-off, where the read of an empty cycle
        name is refused by the store and the wrap answers its fault
        line)."""
        from vsdd.state.decisions import decision_open
        from vsdd.state.route import _decisions_first

        answer = {"kind": "workflow", "command": "feature", "args": {}}
        wrapped = _decisions_first(lambda root: dict(answer))
        none = spp.make(tmp_path / "none", brief=False, with_cycle=False)
        assert wrapped(none) == answer
        two, _key = _world(tmp_path / "two")
        sbp.open_hotfix(two)
        decision_open(two, cycle=story_progress.CYCLE, kind="blocked",
                      subject="plan", reason="environment",
                      packet="# the packet\n")
        assert wrapped(two) == answer


# ---------------------------------------------------------------------------
# The repair's second form (tests alone): the hold in every world the routes
# table answers a workflow in for an open cycle, for every frame name, and
# for every way the cycle the survey reads is told or is not.

#: The frame names whose open ``blocked.<name>`` of the cycle holds, and the
#: three whose unit is not the frame's name.
FRAMES_HELD = ("discover", "feature", "ingest", "maintain", "multi", "plan",
               "release", "spec", "verify")
FRAMES_NOT_HELD = ("story", "spike", "wave")


def _block(root, cycle, subject):
    """One open ``blocked.<subject>`` of the cycle, through the store's own
    opener."""
    from vsdd.state.decisions import decision_open

    decision_open(root, cycle=cycle, kind="blocked", subject=subject,
                  reason="environment", packet="# the packet\n")


def _line(*ids):
    """The person's line for the ids, whole."""
    return {"kind": "human", "command": "",
            "args": {"reason": "the decisions: " + ", ".join(ids),
                     "decisions": list(ids)}}


def _walked(command, **args):
    """A workflow answer as the walk gives it."""
    return {"kind": "workflow", "command": command, "args": dict(args)}


def _cycle_of(root, kind):
    """The id of the one open cycle of the kind."""
    from vsdd.state.cycles import cycles_open

    found = [str(one.get("id", "")) for one in cycles_open(root)
             if one.get("kind", "") == kind]
    assert len(found) == 1, (kind, found)
    return found[0]


def _status_next(root):
    """The ``next`` of one real ``vsdd status --json``."""
    from tests.unit.survey_plan_project import caller_key

    code, out, _err = _vsdd(root, caller_key(root), "status", "--json")
    assert code == 0, out
    return json.loads(out)["next"]


def _spec_world(tmp):
    """The brief approved, the product cycle's specification not approved."""
    root = spp.make(tmp / "p", brief=False)
    spp.approve_brief(root)
    return root


def _feature_world(tmp):
    """The greenfield change request's feature cycle, its unit open."""
    from tests.unit.test_route_revise_std import _greenfield

    return _greenfield(tmp)[0]


def _amend_world(tmp):
    """Row 10: the amendment request in flight over the open wave's story
    (tests/unit/test_survey_story_routes.py::test_rows_amend_and_spike)."""
    from tests.unit import test_survey_story_routes as rows
    from tests.unit.story_ready import make_project

    root = make_project(tmp)
    rows._survey_run(root)
    rows._settle_amend(root, rows.STORY_CYCLE)
    return root


def _plan_world(tmp):
    """State 3 of the revise table: the feature unit closed, the cycle's own
    specification approved."""
    from tests.unit.test_route_blocked_waiting import (
        _world_revise_state3_plan,
    )

    return _world_revise_state3_plan(tmp)


def _wave_world(tmp):
    """The story-ready project: the plan closed on an open wave."""
    from tests.unit.story_ready import make_project

    return make_project(tmp)


def _verify_world(tmp):
    return _world(tmp)[0]


def _hotfix_world(tmp):
    """A hotfix cycle beside the open product cycle, its story delivered:
    the route answers for the hotfix cycle and names it in ``args.cycle``."""
    from tests.unit.test_route_blocked_waiting import _world_hotfix_kind

    return _world_hotfix_kind(tmp)


def _hotfix_release_world(tmp):
    """The hotfix world with the hotfix cycle's release decision approved
    for the head: the route answers release and names the hotfix cycle."""
    from vsdd.state.decisions import decision_open, settle_decision

    root = _hotfix_world(tmp)
    hotfix = f"hotfix-{sbp.VERSION}"
    decision_open(root, cycle=hotfix, kind="release", packet="# release\n",
                  ref="refs/heads/develop", digest=sbp.head_of(root))
    settle_decision(root, f"release@{hotfix}", "approve", [], "", SESSION)
    return root


def _release_world(tmp):
    """World B with the release decision approved for the head."""
    from vsdd.state.decisions import decision_open, settle_decision

    root, _key = _world(tmp)
    decision_open(root, cycle=story_progress.CYCLE, kind="release",
                  packet="# release\n", ref="refs/heads/develop",
                  digest=sbp.head_of(root))
    settle_decision(root, f"release@{story_progress.CYCLE}", "approve", [],
                    "", SESSION)
    return root


def _maintain_world(tmp):
    """An open maintenance cycle, its admitted story not delivered."""
    from tests.unit.test_route_blocked_waiting import _world_maintain

    return _world_maintain(tmp)


def _maintenance_verify_world(tmp):
    """A maintenance cycle whose admitted story is delivered: the route
    answers verify (measured on the mark 525d47c6 by the reviewer's third
    look of 2026-12-08 and on this tree)."""
    root = wfm.make(tmp, product_cycle=False)
    cid = wfm.maintenance_cycle(root)
    sbp.admit(root, cid, "S-9.01", admitted_by="r-old")
    sbp.deliver(root, cid, "S-9.01")
    return root


def _fast_route_world(tmp):
    """The fast route's closed change-request cycle — kind feature, route
    bugfix; the routes hotfix and trivial answer the same (tests/unit/
    test_route_row12_fast.py::_closed_state)."""
    from tests.unit.test_route_row12_fast import _closed_state

    root, _cid = _closed_state("bugfix", tmp)
    return root


def _hub_wave_world(tmp):
    """The hub of tests/unit/test_hub_state_route.py::test_r_rows: its cycle
    open, the wave's one story the web member's."""
    from tests.e2e.fixtures.load import make_ready
    from tests.unit.hub_project import make_hub
    from tests.unit.story_ready import run_vsdd
    from tests.unit.test_hub_state_route import _member_owes

    hub = make_hub(tmp)
    for key, value in (("commands.test", "true"),
                       ("commands.test_report", "junit:report.xml")):
        code, out, err = run_vsdd(hub, "config", "set", key, value,
                                  environ={"HOME": str(tmp)})
        assert code == 0, (out, err)
    make_ready(hub, cycle="c-1", title="Hub cycle",
               waves={"W-01": ["S-1.02"]}, session="hub-route", flush=False)
    _member_owes(hub, "S-1.02", "web")
    return hub


def _hub_multi_world(tmp):
    """The hub of ::test_r_row3: the split run, the pair unsettled."""
    from tests.unit.hub_run_project import make_with_split
    from vsdd.gates import repos

    hub = make_with_split(tmp)
    assert repos.split(hub)["ok"] is True
    return hub


#: One world for each workflow answer found for an open cycle (a hotfix
#: cycle beside the product cycle is answered with verify and with release,
#: each naming its cycle; a maintenance cycle whose admitted story is
#: delivered and a fast route's closed change-request cycle are answered
#: with verify; no world was found where a wave answer names its cycle):
#: the builder, the kind of the cycle the route drives there, the walk's
#: answer as built, and the frame whose blocked decision is laid open.
HELD = {
    "spec": (_spec_world, "product", _walked("spec"), "plan"),
    "feature": (_feature_world, "feature", _walked("feature"), "plan"),
    "feature-amend": (_amend_world, "product",
                      _walked("feature", amend=True), "plan"),
    "plan": (_plan_world, "feature", _walked("plan"), "release"),
    "wave": (_wave_world, "product", _walked("wave"), "plan"),
    "verify": (_verify_world, "product", _walked("verify"), "plan"),
    "verify-of-a-named-cycle": (
        _hotfix_world, "hotfix",
        _walked("verify", cycle=f"hotfix-{sbp.VERSION}"), "plan"),
    "release": (_release_world, "product", _walked("release"), "plan"),
    "release-of-a-named-cycle": (
        _hotfix_release_world, "hotfix",
        _walked("release", cycle=f"hotfix-{sbp.VERSION}"), "verify"),
    "verify-of-a-maintenance": (
        _maintenance_verify_world, "maintenance", _walked("verify"),
        "maintain"),
    "verify-of-a-fast-route": (_fast_route_world, "feature",
                               _walked("verify"), "feature"),
    "maintain": (_maintain_world, "maintenance", _walked("maintain"),
                 "verify"),
    "hub-wave": (_hub_wave_world, "product", _walked("wave", repo="web"),
                 "plan"),
}


class TestTheHoldInEveryWorld:
    """The hold in the worlds of ``HELD``, whose answers carry no ``args``,
    ``amend``, ``repo`` or the name of their cycle; and a hub's ``multi``
    answer in the one world played here."""

    @pytest.mark.parametrize("name", sorted(HELD))
    def test_every_workflow_of_an_open_cycle_is_held(self, name, tmp_path):
        """As built the route answers the world's workflow; with a blocked
        frame of the cycle the route drives laid open, the route and the
        real ``vsdd status`` answer the person's line naming it (red under
        the breaks orch1516-hold-skipped-for-<command>, one a command,
        orch1516-hold-skipped-for-a-named-cycle and
        orch1516-hold-skipped-for-a-named-release)."""
        build, kind, walked, subject = HELD[name]
        root = build(tmp_path)
        assert _next(root) == walked, name
        _block(root, _cycle_of(root, kind), subject)
        line = _line(f"blocked.{subject}")
        assert _next(root) == line, name
        assert _status_next(root) == line, name

    def test_a_named_cycle_is_the_one_read(self, tmp_path):
        """Where the route names the hotfix cycle in its answer, a blocked
        frame of the product cycle beside it holds nothing: the answer
        stands in the route and in the status (red under the break
        orch1516-first-open-cycle-read, where the first open cycle is read
        whatever the answer names)."""
        root = _hotfix_world(tmp_path)
        walked = HELD["verify-of-a-named-cycle"][2]
        _block(root, _cycle_of(root, "product"), "plan")
        assert _next(root) == walked
        assert _status_next(root) == walked

    def test_a_hubs_multi_answer_stands_where_the_walk_names_no_workflow(
            self, tmp_path):
        """In the hub of the split run the single-project walk answers a
        person's line with no decision and the hub answers ``multi``: an
        open blocked frame of the hub's open cycle leaves that answer, in
        the route and in the status (red under the break
        orch1516-standing-read-falls-to-the-open-cycle). The hub whose walk
        answers a workflow while a stage is due is not played here."""
        hub = _hub_multi_world(tmp_path)
        walked = _walked("multi", stage="contracts")
        assert _next(hub) == walked
        _block(hub, _cycle_of(hub, "product"), "plan")
        assert _next(hub) == walked
        assert _status_next(hub) == walked

    def test_the_three_fast_routes_hold(self, tmp_path):
        """The fast route's closed change-request cycle answers verify for
        the routes bugfix, hotfix and trivial alike, and an open
        ``blocked.feature`` of the cycle holds each answer in the route
        and in the status (red under the break
        orch1707-g-hold-skipped-for-a-fast-routes-verify)."""
        from tests.unit.test_route_row12_fast import _closed_state

        line = _line("blocked.feature")
        for route in ("bugfix", "hotfix", "trivial"):
            root, cid = _closed_state(route, tmp_path / route)
            assert _next(root) == _walked("verify"), route
            _block(root, cid, "feature")
            assert _next(root) == line, route
            assert _status_next(root) == line, route


class TestTheFramesTheHoldCovers:
    """Every frame name, each open alone in world B."""

    def test_the_two_lists_are_the_frames_table(self):
        """The names this class walks are the frames table's, all of them."""
        from vsdd.state.surveys import FRAMES

        assert sorted(FRAMES) == sorted(FRAMES_HELD + FRAMES_NOT_HELD)

    @pytest.mark.parametrize("subject", FRAMES_NOT_HELD)
    def test_a_frame_whose_unit_is_not_its_name_holds_nothing(self, subject,
                                                               tmp_path):
        """``blocked.story``, ``blocked.spike`` and ``blocked.wave`` of the
        open cycle each leave the workflow answer (red under the breaks
        orch1516-story-hold-back, orch1516-spike-hold-back and
        orch1516-wave-hold-back)."""
        root, _key = _world(tmp_path)
        _block(root, story_progress.CYCLE, subject)
        assert _next(root) == VERIFY, subject

    @pytest.mark.parametrize("subject", FRAMES_HELD)
    def test_each_frame_of_its_own_name_holds(self, subject, tmp_path):
        """Each of the nine names answers the person's line naming it (red
        under the breaks orch1516-<name>-hold-dropped; ``blocked.verify`` in
        world B is answered by the survey's own predicate with the same
        line, so its break is red in the maintenance world of
        test_every_workflow_of_an_open_cycle_is_held)."""
        root, _key = _world(tmp_path)
        _block(root, story_progress.CYCLE, subject)
        assert _next(root) == _line(f"blocked.{subject}"), subject

    def test_two_open_frames_the_line_names_both(self, tmp_path):
        """The reason and ``args.decisions`` both name every open frame (red
        under the break orch1516-reason-names-the-first-alone)."""
        root, _key = _world(tmp_path)
        for subject in ("plan", "release"):
            _block(root, story_progress.CYCLE, subject)
        assert _next(root) == _line("blocked.plan", "blocked.release")


class TestTheCycleTheHoldReads:
    """The ways the cycle is told or is not: none open, two open with the
    decision on either, the answer naming its cycle or not."""

    def test_no_cycle_open_no_command_is_held(self, tmp_path):
        """No cycle open and ``blocked.plan`` open in the standing cycle:
        the wrap leaves the answer of each of these commands (red under
        the breaks orch1516-empty-cycle-guard-off and
        orch1516-standing-cycle-guard-off). The wave command is not in the
        loop: asked with a wave answer while no cycle is open, the wrap
        answers the store's fault line for an empty cycle name, on the
        round's base as on this tree and with or without the standing
        ``blocked.plan``; the route itself answers ingest in this world."""
        from vsdd.state.route import _decisions_first

        none = spp.make(tmp_path, brief=False, with_cycle=False)
        _block(none, "_standing", "plan")
        for command in ("spec", "plan", "feature", "verify", "release",
                        "maintain", "ingest", "multi"):
            answer = _walked(command)
            wrapped = _decisions_first(lambda root, answer=answer:
                                       dict(answer))
            assert wrapped(none) == answer, command

    @pytest.mark.parametrize("where", ("product", "hotfix"))
    def test_two_cycles_open_a_single_cycle_frame_is_not_held(self, where,
                                                               tmp_path):
        """The twin of test_no_cycle_to_read_holds_nothing: with the product
        cycle and a hotfix cycle open and no cycle named, ``blocked.plan``
        of either cycle leaves the spec, plan and feature answers (red
        under the breaks orch1516-first-open-cycle-read-untold, the
        product cycle's decision, and orch1516-last-open-cycle-read-untold,
        the hotfix cycle's)."""
        from vsdd.state.route import _decisions_first

        root, _key = _world(tmp_path)
        sbp.open_hotfix(root)
        _block(root, _cycle_of(root, where), "plan")
        for command in ("spec", "plan", "feature"):
            answer = _walked(command)
            wrapped = _decisions_first(lambda root, answer=answer:
                                       dict(answer))
            assert wrapped(root) == answer, (where, command)

    @pytest.mark.parametrize("where", ("product", "hotfix"))
    def test_two_cycles_open_an_unnamed_answer_reads_the_plain_cycle(
            self, where, tmp_path):
        """With both cycles open and no cycle named, the wave, verify and
        release answers are held by ``blocked.plan`` of the product cycle
        and left by the hotfix cycle's (red under the break
        orch1516-last-open-cycle-read-of-two)."""
        from vsdd.state.route import _held_by_decision

        root, _key = _world(tmp_path)
        sbp.open_hotfix(root)
        _block(root, _cycle_of(root, where), "plan")
        for command in ("wave", "verify", "release"):
            answer = _walked(command)
            want = BLOCKED_PLAN if where == "product" else answer
            assert _held_by_decision(root, dict(answer)) == want, (where,
                                                                   command)


# ---------------------------------------------------------------------------
# The repair's third form (tests alone): every state a blocked decision of
# the cycle the route drives, and of the cycle beside it, can stand in, in
# the world of every workflow answer; and the walk's own person's lines.
# The close-out round co-final-product-339 (ORCH-1707, tests alone) adds
# every pair of the two decisions' states where the cycle beside is another
# open cycle, the standing cycle's own decision of another id, and a
# maintenance cycle's and a fast route's verify among the rows.

#: The five words the store takes for a blocked decision: the word, what
#: the opening must carry for the word to be taken, its values, its note.
WORDS = (
    ("retry", {}, [], ""),
    ("direct", {}, [], "the frame stands as it is"),
    ("descope", {}, [], ""),
    ("skip", {"skips": True}, [], ""),
    ("open-spike", {"reason": "spike_limit"}, [("name", "sp-1")], ""),
)


def _open(root, cycle, subject, reason="environment", skips=False):
    """``blocked.<subject>`` of the cycle written open, replacing the id's
    record (the store's own opener)."""
    from vsdd.state.decisions import decision_open

    decision_open(root, cycle=cycle, kind="blocked", subject=subject,
                  reason=reason, skips=skips, packet="# the packet\n")


def _settle(root, cycle, subject, word, values, note):
    from vsdd.state.decisions import settle_decision

    settle_decision(root, f"blocked.{subject}@{cycle}", word, values, note,
                    SESSION)


def _cycle_named(root, kind):
    """The standing cycle by its name, an open cycle by its kind."""
    return kind if kind == "_standing" else _cycle_of(root, kind)


def _no_cycle_world(tmp):
    """No baseline, no brief, no cycle open: the route answers ingest."""
    return spp.make(tmp, brief=False, with_cycle=False)


def _hub_no_cycle_world(tmp):
    """A hub with no cycle open: the route answers ingest."""
    from tests.unit import hub_run_project

    return hub_run_project.make(tmp, cycles=False)


#: The walk's rows: the world of each workflow answer, the cycle the answer
#: is for, the cycle beside it (the other open cycle, or the standing one),
#: the frame whose blocked decision is walked through its states, the
#: walk's answer as built, and whether the hold answers for that world.
WALKS = {}
for _name, (_build, _kind, _answer, _subject) in HELD.items():
    for _beside in (("product", "_standing") if _kind == "hotfix"
                    else ("_standing",)):
        WALKS[f"{_name}+{_beside}"] = (_build, _kind, _beside, _subject,
                                       _answer, True)
WALKS["ingest"] = (_no_cycle_world, "_standing", "", "plan",
                   _walked("ingest"), False)
WALKS["hub-ingest"] = (_hub_no_cycle_world, "_standing", "", "plan",
                       _walked("ingest"), False)
WALKS["hub-multi+product"] = (_hub_multi_world, "_standing", "product",
                              "plan", _walked("multi", stage="contracts"),
                              False)


def _commands_line_world(tmp):
    """The specification approved, no test command configured."""
    root = spp.make(tmp / "p")
    spp.approve_spec(root)
    return root


def _waves_own_decision_world(tmp):
    """The story-ready project with the open wave's own blocked decision."""
    root = _wave_world(tmp)
    _open(root, story_progress.CYCLE, WAVE)
    return root


def _run_lock_world(tmp):
    """World B with a verify run begun: its lock is held."""
    root, key = _world(tmp)
    code, out, _err = _vsdd(root, key, "survey", "verify", "--json")
    assert code == 0, out
    return root


def _spikes_line_world(tmp):
    """The wave's story held by its active spike request
    (tests/unit/test_survey_story_routes.py::test_rows_amend_and_spike)."""
    from tests.unit import test_survey_story_routes as rows
    from vsdd.state.requests import request_set

    root = _amend_world(tmp)
    request_set(root, "CR-001", status="done")
    rows._settle_spike(root, rows.STORY_CYCLE, "cache-infra")
    return root


def _guard_world(tmp):
    """World B with a hotfix cycle opened beside it and nothing delivered
    there: no built row answers."""
    root, _key = _world(tmp)
    sbp.open_hotfix(root)
    return root


#: Worlds whose walk answers a person's line of its own, and words of it.
LINES = {
    "commands": (_commands_line_world, "the lines to add to factory.toml"),
    "guard": (_guard_world, "a route row that is not built yet"),
    "the-waves-own-decision": (_waves_own_decision_world,
                               "the wave's decision: blocked.w1"),
    "run-lock": (_run_lock_world, "a run lock is held by a live run"),
    "spikes": (_spikes_line_world,
               "the stories wait on their settlement requests"),
}


class TestTheStatesOfADecision:
    """Each state a decision of the answer's cycle can stand in, and each
    state a decision of the cycle beside can stand in, against each answer;
    every pair of the two decisions' states for the two answers that name
    the hotfix cycle with the product cycle beside, and the standing
    cycle's own decision of another id beside the answer's own; all 49
    pairs for the hub's ``multi`` row, whose answer reads the standing
    cycle beside the product cycle."""

    def test_a_named_cycles_settled_frame_beside_the_others_open_one(
            self, tmp_path):
        """The twin of test_a_named_cycle_is_the_one_read: the route names
        the hotfix cycle, whose ``blocked.verify`` is settled ``retry``,
        while the product cycle's ``blocked.verify`` is open: the answer
        stands in the route and in the status (red under the break
        orch1516-status-read-by-the-bare-id, where the settled decision's
        status is read by its bare id and the product cycle's open one
        answers for it)."""
        root = _hotfix_world(tmp_path)
        walked = HELD["verify-of-a-named-cycle"][2]
        hotfix = _cycle_of(root, "hotfix")
        _open(root, hotfix, "verify")
        _settle(root, hotfix, "verify", "retry", [], "")
        _open(root, _cycle_of(root, "product"), "verify")
        assert _next(root) == walked
        assert _status_next(root) == walked

    @pytest.mark.parametrize("row", sorted(WALKS))
    def test_every_state_of_a_decision_in_every_world(self, row, tmp_path):
        """One world a row, the decision's record written again for each
        state. With no decision the walk's answer stands. A decision of the
        cycle beside, open and then settled by each of the five words,
        leaves it while the answer's own cycle holds none. With the one
        beside left settled ``open-spike``, a decision of the cycle the
        answer is for holds while it is open, with each of the three
        openings the words need, and lets the answer stand once it is
        settled by each of the five words; settled ``open-spike``, it stays
        so while the cycle beside holds the same id open; open, it holds
        beside an open one. In the three rows whose answer reads the
        standing cycle (ingest, a hub's ingest, a hub's ``multi``) nothing
        holds in any of these states.

        That is 15 of the 49 pairs of the two decisions' states for a row
        with a cycle beside. The rows whose cycle beside is the standing
        one add its own decision of another id, ``blocked.ingest``, open
        and settled by each word beside the answer's own decision open and
        settled by each word: the standing one changes nothing in any of
        those pairs (red under the breaks
        orch1707-d-standing-settled-retry-passes-the-hold and
        orch1707-e-standing-open-holds-a-settled-retry). The maintenance
        cycle whose admitted story is delivered and the fast route's
        closed cycle walk their verify answers among the rows (HELD's
        verify-of-a-maintenance and verify-of-a-fast-route).

        The other 34 pairs are passed for the two rows whose answer names
        the hotfix cycle with the product cycle beside, by
        test_every_pair_of_the_states_of_the_two_decisions, which passes
        all 49 in worlds of its own; the hub's ``multi`` row, whose
        answer reads the standing cycle, is walked in its 15 pairs here
        and in all 49 of its pairs by
        test_the_hubs_multi_row_in_all_49_pairs_of_the_two_decisions.
        The P2 family is among the pairs:
        the answer's own decision open beside the same id settled
        ``retry``, ``direct``, ``descope`` or ``skip`` answers the
        person's line in each; no product flow was found that writes
        those worlds (the reviewer's third look of 2026-12-08), and none
        is built here."""
        build, kind, beside_kind, subject, walked, held = WALKS[row]
        root = build(tmp_path)
        driven = _cycle_named(root, kind)
        beside = _cycle_named(root, beside_kind) if beside_kind else ""
        line = _line(f"blocked.{subject}") if held else walked

        def at(decision, other, want):
            assert _next(root) == want, (row, decision, other)

        at("none", "none", walked)
        other = "none"
        if beside:
            for word, opening, values, note in WORDS:
                _open(root, beside, subject, **opening)
                at("none", "open", walked)
                _settle(root, beside, subject, word, values, note)
                at("none", word, walked)
                other = word
        for word, opening, values, note in WORDS:
            _open(root, driven, subject, **opening)
            at("open", other, line)
            _settle(root, driven, subject, word, values, note)
            at(word, other, walked)
        if beside:
            _open(root, beside, subject)
            other = "open"
            at(WORDS[-1][0], other, walked)
        _open(root, driven, subject)
        at("open", other, line)
        if beside_kind == "_standing":
            # The standing cycle's own decision of another id: open and
            # settled by each word beside the answer's own decision open
            # and settled by each word — it changes nothing in any pair
            # (the reviewer's P6 and P7, ORCH-1707).
            states = (("open", {}, [], ""),) + WORDS
            for own_word, own_opening, own_values, own_note in states:
                _open(root, driven, subject, **own_opening)
                if own_word != "open":
                    _settle(root, driven, subject, own_word, own_values,
                            own_note)
                for word, opening, values, note in states:
                    _open(root, beside, "ingest", **opening)
                    if word != "open":
                        _settle(root, beside, "ingest", word, values, note)
                    at(own_word, f"standing-ingest-{word}",
                       line if own_word == "open" else walked)

    @pytest.mark.parametrize("name", ("release-of-a-named-cycle",
                                      "verify-of-a-named-cycle"))
    def test_every_pair_of_the_states_of_the_two_decisions(self, name,
                                                           tmp_path):
        """All 49 pairs of the two decisions' states for the rows whose
        answer names the hotfix cycle and whose cycle beside is the
        product's. In the first world the decision beside is taken
        through its seven states while the answer's own stays absent,
        then the answer's own through its six written states against
        each written state of the one beside (a record is written again
        for each state: the store's opener replaces the id's record); a
        second world takes the answer's own through its six written
        states with nothing beside. The rule in every pair: the answer
        is the person's line exactly while the answer's own cycle's
        decision reads open — the state of the decision beside moves
        nothing (red under the breaks
        orch1707-a-direct-settlement-beside-the-same-id-open,
        orch1707-b-skip-settlement-beside-the-same-id-open and
        orch1707-c-descope-settlement-beside-the-same-id-open, each at
        its own pair)."""
        build, _kind, walked, subject = HELD[name]
        line = _line(f"blocked.{subject}")
        states = ("open",) + tuple(word for word, _o, _v, _n in WORDS)

        def put(root, cycle, state):
            if state == "open":
                _open(root, cycle, subject)
                return
            opening, values, note = next(
                (o, v, n) for w, o, v, n in WORDS if w == state)
            _open(root, cycle, subject, **opening)
            _settle(root, cycle, subject, state, values, note)

        root = build(tmp_path)
        own = _cycle_of(root, "hotfix")
        other = _cycle_of(root, "product")

        def at(own_state, other_state, want):
            assert _next(root) == want, (name, own_state, other_state)

        at("none", "none", walked)
        for other_state in states:
            put(root, other, other_state)
            at("none", other_state, walked)
        for other_state in states:
            put(root, other, other_state)
            for own_state in states:
                put(root, own, own_state)
                at(own_state, other_state,
                   line if own_state == "open" else walked)
        root = build(tmp_path / "own-alone")
        own = _cycle_of(root, "hotfix")
        for own_state in states:
            put(root, own, own_state)
            at(own_state, "none", line if own_state == "open" else walked)

    def test_the_hubs_multi_row_in_all_49_pairs_of_the_two_decisions(
            self, tmp_path):
        """All 49 pairs of the two decisions' states for the hub's
        ``multi`` row, taken as
        test_every_pair_of_the_states_of_the_two_decisions takes the two
        named-cycle rows: the decision beside (the product cycle's
        ``blocked.plan``, the hub's one open cycle) through its seven
        states against each state of the answer's own, whose survey the
        multi answer reads — the standing cycle's. A second world of its
        own takes the answer's own through its six written states with
        the decision beside never written — a record written is never
        absent again, so the six pairs (open and each word, ``none``)
        need a world where the product cycle's ``blocked.plan`` is never
        written. Measured on the base 5e7c3563 on 2026-12-08, one world
        and fresh worlds alike: the answer is the walk's own
        ``{workflow multi, stage contracts}`` in every one of the 49
        pairs — the row holds no person's line, and the state of the
        decision beside moves nothing; the states walk held 15 of the
        pairs, this holds the row's 49 (red under the breaks
        orch1821-a-standing-settlement-beside-the-same-id-open, at its
        own pair (retry, open), and
        orch1821-b-standing-record-while-the-beside-holds-none, at its
        own pair (open, none))."""
        row = WALKS["hub-multi+product"]
        build, kind, beside_kind, subject, walked, held = row
        root = build(tmp_path)
        own = _cycle_named(root, kind)
        other = _cycle_named(root, beside_kind)
        line = _line(f"blocked.{subject}") if held else walked
        states = ("open",) + tuple(word for word, _o, _v, _n in WORDS)

        def put(root, cycle, state):
            if state == "open":
                _open(root, cycle, subject)
                return
            opening, values, note = next(
                (o, v, n) for w, o, v, n in WORDS if w == state)
            _open(root, cycle, subject, **opening)
            _settle(root, cycle, subject, state, values, note)

        def at(own_state, other_state, want):
            assert _next(root) == want, (own_state, other_state)

        at("none", "none", walked)
        for other_state in states:
            put(root, other, other_state)
            at("none", other_state, walked)
        for other_state in states:
            put(root, other, other_state)
            for own_state in states:
                put(root, own, own_state)
                at(own_state, other_state,
                   line if own_state == "open" else walked)
        root = build(tmp_path / "own-alone")
        own = _cycle_named(root, kind)
        for own_state in states:
            put(root, own, own_state)
            at(own_state, "none", line if own_state == "open" else walked)

    def test_a_settled_named_verify_beside_the_same_id_open(self, tmp_path):
        """The rider's own cells: the route names the hotfix cycle, whose
        ``blocked.verify`` a person settled ``direct`` (with the
        opening's ``skips`` for ``skip``; ``descope`` beside it), while
        the product cycle's ``blocked.verify`` is open: the mark answers
        {workflow verify, cycle hotfix-1.2.1} and, with the hotfix
        cycle's release approved, {workflow release, cycle
        hotfix-1.2.1}, in the route and in the real ``vsdd status``
        — the answer is the person's line exactly while the cycle's own
        decision reads open (red under the breaks
        orch1707-a-direct-settlement-beside-the-same-id-open,
        orch1707-b-skip-settlement-beside-the-same-id-open and
        orch1707-c-descope-settlement-beside-the-same-id-open)."""
        for row in ("verify-of-a-named-cycle", "release-of-a-named-cycle"):
            build, _kind, walked, _subject = HELD[row]
            for word, opening, values, note in WORDS:
                if word not in ("direct", "skip", "descope"):
                    continue
                root = build(tmp_path / f"{row}-{word}")
                hotfix = _cycle_of(root, "hotfix")
                _open(root, _cycle_of(root, "product"), "verify")
                _open(root, hotfix, "verify", **opening)
                _settle(root, hotfix, "verify", word, values, note)
                assert _next(root) == walked, (row, word)
                assert _status_next(root) == walked, (row, word)

    @pytest.mark.parametrize("name", sorted(LINES))
    def test_a_persons_line_of_the_walk_is_left(self, name, tmp_path):
        """Where the walk answers a person's line of its own, an open
        ``blocked.plan`` of the product cycle and of the standing cycle
        leaves that answer as it was (red under the break
        orch1516-the-hold-answers-for-a-persons-line)."""
        build, words = LINES[name]
        root = build(tmp_path)
        before = _next(root)
        assert before["kind"] == "human", name
        assert words in before["args"]["reason"], name
        for cycle in (_cycle_of(root, "product"), "_standing"):
            _open(root, cycle, "plan")
        assert _next(root) == before, name
