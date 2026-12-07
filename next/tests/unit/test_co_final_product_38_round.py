"""ORCH-654 (round co-final-product-38): the hub's ``wave`` answer names the
member that holds a unit that could run, not the member whose part of the
plan's wave is open alone.

The worlds are the reviewer's: H0 to H5 replay the play of the finding (two
members, ``api`` first in file order and ``web`` second; the plan's wave W-01
lists web's story; a run of the wave admitted fix stories), V2 is the
reviewer's own variant with both members' stories in the plan's wave.
Without the fix the widening by the part alone answers ``repo web`` in H4
and ``repo api`` in V2 — measured on the base
f0009f0ef08d600e185815cd9703f50b7b583322 on 2026-12-06 — and with it H4
names api and V2 names web. A single project's route answers are pinned
whole, four worlds measured on the same base: the change is hub-only.

Counts asserted, measured on the base with the commit above: wave_state is
``("W-01", ["blocked.S-1.03@c-1"], ["S-1.04"])`` in H4 and
``("W-01", ["blocked.S-1.03@c-1"], ["S-1.02"])`` in V2."""

# The second round (2026-12-06): a member whose part waits on an open
# decision is passed over in the first loop, asked of the survey's own
# search (waiting_decision, the wave frame's decision kind, subject
# W-NN.<repo>); the worlds (a) to (e) of the ruling pin it, and the part
# closure that stands open is pinned (co-final-product-38-C2-1).

from __future__ import annotations

RUN = "r-20261206-hub-wave-repo"


def _configure(hub, tmp_path) -> None:
    from tests.unit.story_ready import run_vsdd

    for key, value in (("commands.test", "true"),
                       ("commands.test_report", "junit:report.xml")):
        code, out, err = run_vsdd(hub, "config", "set", key, value,
                                  environ={"HOME": str(tmp_path)})
        assert code == 0, (out, err)


def _story(hub, story: str, repo: str, cycle: str = "c-1") -> None:
    """A fix-kind story file of ``repo``, flushed."""
    path = hub / ".factory" / "stories" / "E-1" / f"{story}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(
            [
                "---",
                f"id: {story}",
                "title: Member story",
                "status: draft",
                f"cycle: {cycle}",
                "kind: fix",
                "priority: P1",
                "criticality: medium",
                "contracts: [BC-1.00.001]",
                "demo: false",
                f"repo: {repo}",
                "---",
                "",
                "## Acceptance criteria",
                "",
                "### AC-1 (BC-1.00.001)",
                "",
                "The member story holds.",
                "",
            ]
        ),
        encoding="utf-8",
    )
    from vsdd.state.commits import flush

    assert flush(hub, "the wave's story file")["state"] in ("committed", "clean")


def test_wave_answer_names_the_member_that_holds_a_runnable_unit(tmp_path):
    """ORCH-654, worlds H0 to H5 in the play's sequence. In H4 web's every
    unit waits (its admitted fix story sits on an open blocked decision)
    while api's admitted fix story could run: the answer names api, whose
    member the plan's wave opens on no story. Without the fix the widening
    by the part alone answers web. H0 to H3 and H5 keep their answers."""
    from tests.e2e.fixtures.load import make_ready
    from tests.unit.hub_project import make_hub
    from tests.unit.survey_build_project import admit as admit_story
    from tests.unit.survey_build_project import deliver as deliver_story
    from vsdd.state import route
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_open

    hub = make_hub(tmp_path)
    _configure(hub, tmp_path)
    make_ready(hub, cycle="c-1", title="Hub cycle",
               waves={"W-01": ["S-1.02"]}, session="hub-route-654", flush=False)

    _story(hub, "S-1.02", "web")
    # H0: the wave's one member story (web's) not delivered — web holds the
    # runnable unit.
    answer = route.next_step(hub)
    assert answer == {"kind": "workflow", "command": "wave",
                      "args": {"repo": "web"}}, answer
    assert route._wave_state(hub, "c-1") == ("W-01", [], ["S-1.02"])

    deliver_story(hub, "c-1", "S-1.02")
    # H1: the member story delivered, no admission — nothing could run; the
    # answer stands on the part alone.
    answer = route.next_step(hub)
    assert answer == {"kind": "workflow", "command": "wave",
                      "args": {"repo": "web"}}, answer
    assert route._wave_state(hub, "c-1") == ("W-01", [], [])

    _story(hub, "S-1.03", "web")
    admit_story(hub, "c-1", "S-1.03", admitted_by=RUN)
    closure_update(hub, "c-1", "story", "S-1.03",
                   lambda record: record.update({"position": "red"}))
    # H2: a fix story of web admitted by a wave run — web still holds the
    # runnable unit.
    answer = route.next_step(hub)
    assert answer == {"kind": "workflow", "command": "wave",
                      "args": {"repo": "web"}}, answer
    assert route._wave_state(hub, "c-1") == ("W-01", [], ["S-1.03"])

    decision_open(hub, cycle="c-1", kind="blocked", subject="S-1.03",
                  reason="environment", packet="# the packet\n")
    # H3: that fix story waits on its blocked decision — the walk answers
    # the person's line, which the widening touches not.
    answer = route.next_step(hub)
    assert answer == {"kind": "human", "command": "",
                      "args": {"reason": "the decisions: blocked.S-1.03@c-1",
                               "decisions": ["blocked.S-1.03@c-1"]}}, answer

    _story(hub, "S-1.04", "api")
    admit_story(hub, "c-1", "S-1.04", admitted_by=RUN)
    closure_update(hub, "c-1", "story", "S-1.04",
                   lambda record: record.update({"position": "red"}))
    # H4, the finding's world: api holds the runnable unit and the answer
    # names it (ORCH-654).
    answer = route.next_step(hub)
    assert answer == {"kind": "workflow", "command": "wave",
                      "args": {"repo": "api"}}, answer
    assert route._wave_state(hub, "c-1") == ("W-01", ["blocked.S-1.03@c-1"],
                                             ["S-1.04"])

    decision_open(hub, cycle="c-1", kind="blocked", subject="W-01",
                  reason="environment", packet="# the packet\n")
    # H5: the wave's own blocked decision open — the person's line again.
    answer = route.next_step(hub)
    assert answer == {"kind": "human", "command": "",
                      "args": {"reason": "the wave's decision: blocked.W-01@c-1",
                               "decisions": ["blocked.W-01@c-1"]}}, answer


def test_wave_answer_names_the_runnable_member_when_both_parts_stand(tmp_path):
    """ORCH-654, the reviewer's world V2: both members owe parts and api's
    story stands first in file order, but api's only open unit waits on its
    blocked decision while web's story could run — the answer names web."""
    from tests.e2e.fixtures.load import make_ready
    from tests.unit.hub_project import make_hub
    from tests.unit.survey_build_project import admit as admit_story
    from tests.unit.survey_build_project import deliver as deliver_story
    from vsdd.state import route
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_open

    hub = make_hub(tmp_path)
    _configure(hub, tmp_path)
    make_ready(hub, cycle="c-1", title="Hub cycle",
               waves={"W-01": ["S-1.01", "S-1.02"]},
               session="hub-route-654-v2", flush=False)

    _story(hub, "S-1.01", "api")
    _story(hub, "S-1.02", "web")
    deliver_story(hub, "c-1", "S-1.01")
    _story(hub, "S-1.03", "api")
    admit_story(hub, "c-1", "S-1.03", admitted_by=RUN)
    closure_update(hub, "c-1", "story", "S-1.03",
                   lambda record: record.update({"position": "red"}))
    decision_open(hub, cycle="c-1", kind="blocked", subject="S-1.03",
                  reason="environment", packet="# the packet\n")

    assert route._wave_state(hub, "c-1") == ("W-01", ["blocked.S-1.03@c-1"],
                                             ["S-1.02"])
    answer = route.next_step(hub)
    assert answer == {"kind": "workflow", "command": "wave",
                      "args": {"repo": "web"}}, answer


def test_wave_answer_names_no_member_whose_unit_a_request_holds(tmp_path):
    """ORCH-654, the check's part 1: the walk's runnable list still holds
    the stories an active settlement request holds; the walk decides its
    wave row on the effective list instead (runnable minus held) and a held
    story alone makes the walk answer the spike line. The plan's W-01 lists
    web's S-1.02, undelivered and able to run; api's admitted S-1.04 waits
    on its active spike request CR-001: the answer names web, whose unit
    could run — not api, whose only unit waits on its spike. On the round's
    base the wrong answer was {wave, repo api}, measured 2026-12-06."""
    from tests.e2e.fixtures.load import make_ready
    from tests.unit.hub_project import make_hub
    from tests.unit.survey_build_project import admit as admit_story
    from vsdd.state import route
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_open, settle_decision
    from tests.unit.story_ready import SESSION

    hub = make_hub(tmp_path)
    _configure(hub, tmp_path)
    make_ready(hub, cycle="c-1", title="Hub cycle",
               waves={"W-01": ["S-1.02"]}, session="hub-route-654-held",
               flush=False)

    _story(hub, "S-1.02", "web")
    _story(hub, "S-1.04", "api")
    admit_story(hub, "c-1", "S-1.04", admitted_by=RUN)
    closure_update(hub, "c-1", "story", "S-1.04",
                   lambda record: record.update({"position": "red"}))
    decision_open(hub, cycle="c-1", kind="blocked", subject="S-1.04",
                  reason="spike_limit", packet="# blocked: the spike limit\n")
    settle_decision(hub, "blocked.S-1.04", "open-spike",
                    [("name", "cache-infra")],
                    "the step needs one more spike", SESSION)

    from vsdd.state.requests import requests_list

    active = requests_list(hub, cycle="c-1", status="active")
    assert [(row["id"], row["kind"], row["spike"]) for row in active] == [
        ("CR-001", "spike", "cache-infra")], active
    # The walk's own list: runnable, and effective minus the held story.
    assert route._wave_state(hub, "c-1") == ("W-01", [], ["S-1.02", "S-1.04"])
    assert route._wave_walk_state(hub, "c-1")[4] == ["S-1.02"]
    answer = route.next_step(hub)
    assert answer == {"kind": "workflow", "command": "wave",
                      "args": {"repo": "web"}}, answer


def test_wave_answer_takes_the_first_runnable_member_in_file_order(tmp_path):
    """ORCH-654, the check's part 2: the file order of the members that
    hold a runnable unit is pinned — both members' plan stories undelivered
    and able to run, the answer names api, the first member in file order
    (V2 pins the same order from the other side: there api's story waits
    and web's could run)."""
    from tests.e2e.fixtures.load import make_ready
    from tests.unit.hub_project import make_hub
    from vsdd.state import route

    hub = make_hub(tmp_path)
    _configure(hub, tmp_path)
    make_ready(hub, cycle="c-1", title="Hub cycle",
               waves={"W-01": ["S-1.01", "S-1.02"]},
               session="hub-route-654-order", flush=False)

    _story(hub, "S-1.01", "api")
    _story(hub, "S-1.02", "web")
    assert route._wave_state(hub, "c-1") == ("W-01", [], ["S-1.01", "S-1.02"])
    answer = route.next_step(hub)
    assert answer == {"kind": "workflow", "command": "wave",
                      "args": {"repo": "api"}}, answer


def test_wave_answer_skips_a_member_whose_part_is_closed(tmp_path):
    """co-final-product-38-C1-1: a member whose part of the wave is closed
    is not named even though its story could run. The plan's W-01 lists
    api's S-1.01 (delivered) and web's S-1.02 (undelivered, able to run),
    and the part closure W-01.web is closed: the answer falls to the first
    member whose part is not closed — api, as the base answered."""
    from tests.e2e.fixtures.load import make_ready
    from tests.unit.hub_project import make_hub
    from tests.unit.survey_build_project import deliver as deliver_story
    from vsdd.state import route
    from vsdd.state.cycles import closure_update

    hub = make_hub(tmp_path)
    _configure(hub, tmp_path)
    make_ready(hub, cycle="c-1", title="Hub cycle",
               waves={"W-01": ["S-1.01", "S-1.02"]},
               session="hub-route-654-part", flush=False)

    _story(hub, "S-1.01", "api")
    _story(hub, "S-1.02", "web")
    deliver_story(hub, "c-1", "S-1.01")
    closure_update(hub, "c-1", "wave", "W-01.web",
                   lambda record: record.update({"state": "closed"}))

    answer = route.next_step(hub)
    assert answer == {"kind": "workflow", "command": "wave",
                      "args": {"repo": "api"}}, answer


def test_wave_answer_passes_a_member_whose_part_waits_on_a_decision(tmp_path):
    """ORCH-654's second round, the ruling's worlds (a) and (e): a member
    that holds the runnable unit is passed over while a decision that makes
    its wave survey wait stands open on its part of the wave — the plan's
    W-01 lists api's S-1.01, delivered, and web's S-1.02, able to run;
    blocked.W-01.web open — and the answer falls to api, the base's answer
    (on the mark it named web, whose survey refuses; measured on
    1b89eef51518e05cd4630cd0b349bdcf8301a9fe, 2026-12-06). The survey's own
    predicate is asserted beside the answer; the decision settled, the
    member is named again (world (e)); a spec-gap decision on the part
    holds the member's wave survey the same way (world (d))."""
    from tests.e2e.fixtures.load import make_ready
    from tests.unit.hub_project import make_hub
    from tests.unit.story_ready import SESSION
    from tests.unit.survey_build_project import deliver as deliver_story
    from vsdd.state import route
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.surveys import FRAMES
    from vsdd.state.surveys.steps import waiting_decision

    hub = make_hub(tmp_path)
    _configure(hub, tmp_path)
    make_ready(hub, cycle="c-1", title="Hub cycle",
               waves={"W-01": ["S-1.01", "S-1.02"]},
               session="hub-route-654-r2-wait", flush=False)

    _story(hub, "S-1.01", "api")
    _story(hub, "S-1.02", "web")
    deliver_story(hub, "c-1", "S-1.01")
    decision_open(hub, cycle="c-1", kind="blocked", subject="W-01.web",
                  reason="environment", packet="# the packet\n")
    # (a): the survey's own predicate — the wave run at web waits on the
    # part's decision, so the route passes web over and answers the base's.
    assert waiting_decision(hub, FRAMES["wave"].decision, "c-1",
                            "W-01.web") == "blocked.W-01.web"
    answer = route.next_step(hub)
    assert answer == {"kind": "workflow", "command": "wave",
                      "args": {"repo": "api"}}, answer

    # (e): the decision settled, web is named again.
    settle_decision(hub, "blocked.W-01.web", "retry", [],
                    "run the step once more", SESSION)
    assert waiting_decision(hub, FRAMES["wave"].decision, "c-1",
                            "W-01.web") == ""
    answer = route.next_step(hub)
    assert answer == {"kind": "workflow", "command": "wave",
                      "args": {"repo": "web"}}, answer

    # (d): a spec-gap decision on the part holds the member's wave survey
    # the same way — web is passed over again.
    decision_open(hub, cycle="c-1", kind="spec-gap", subject="W-01.web",
                  packet="# the gap\n")
    assert waiting_decision(hub, FRAMES["wave"].decision, "c-1",
                            "W-01.web") == "spec-gap.W-01.web"
    answer = route.next_step(hub)
    assert answer == {"kind": "workflow", "command": "wave",
                      "args": {"repo": "api"}}, answer


def test_wave_answer_names_the_member_that_can_run_when_a_part_waits(tmp_path):
    """ORCH-654's second round, the ruling's world (b): both members hold
    units that could run and the open decision stands on the first member's
    part (blocked.W-01.api): the answer names web, which can run — the base
    and the mark named api, whose survey refuses (measured 2026-12-06).
    The survey's own predicate is asserted beside the answer."""
    from tests.e2e.fixtures.load import make_ready
    from tests.unit.hub_project import make_hub
    from vsdd.state import route
    from vsdd.state.decisions import decision_open
    from vsdd.state.surveys import FRAMES
    from vsdd.state.surveys.steps import waiting_decision

    hub = make_hub(tmp_path)
    _configure(hub, tmp_path)
    make_ready(hub, cycle="c-1", title="Hub cycle",
               waves={"W-01": ["S-1.01", "S-1.02"]},
               session="hub-route-654-r2-first-part", flush=False)

    _story(hub, "S-1.01", "api")
    _story(hub, "S-1.02", "web")
    decision_open(hub, cycle="c-1", kind="blocked", subject="W-01.api",
                  reason="environment", packet="# the packet\n")
    assert waiting_decision(hub, FRAMES["wave"].decision, "c-1",
                            "W-01.api") == "blocked.W-01.api"
    assert route._wave_state(hub, "c-1") == ("W-01", [], ["S-1.01", "S-1.02"])
    answer = route.next_step(hub)
    assert answer == {"kind": "workflow", "command": "wave",
                      "args": {"repo": "web"}}, answer


def test_wave_answer_names_a_third_member_when_a_part_waits(tmp_path):
    """ORCH-654's second round, the ruling's world (c), three members and
    one of them with the wait on a part that is not the third's: api
    delivered, web able to run with blocked.W-01.web open, ops able to run
    — the answer names ops, the entry's own aim, which the mark missed (it
    named web). The survey's own predicate is asserted beside the answer."""
    from tests.e2e.fixtures.load import make_ready
    from tests.unit.hub_project import make_hub
    from tests.unit.survey_build_project import deliver as deliver_story
    from vsdd.state import route
    from vsdd.state.decisions import decision_open
    from vsdd.state.surveys import FRAMES
    from vsdd.state.surveys.steps import waiting_decision

    hub = make_hub(tmp_path, members=(("api", "repos/api"),
                                      ("web", "repos/web"),
                                      ("ops", "repos/ops")))
    _configure(hub, tmp_path)
    make_ready(hub, cycle="c-1", title="Hub cycle",
               waves={"W-01": ["S-1.01", "S-1.02", "S-1.03"]},
               session="hub-route-654-r2-three", flush=False)

    _story(hub, "S-1.01", "api")
    _story(hub, "S-1.02", "web")
    _story(hub, "S-1.03", "ops")
    deliver_story(hub, "c-1", "S-1.01")
    decision_open(hub, cycle="c-1", kind="blocked", subject="W-01.web",
                  reason="environment", packet="# the packet\n")
    assert waiting_decision(hub, FRAMES["wave"].decision, "c-1",
                            "W-01.web") == "blocked.W-01.web"
    assert route._wave_state(hub, "c-1") == ("W-01", [],
                                             ["S-1.02", "S-1.03"])
    answer = route.next_step(hub)
    assert answer == {"kind": "workflow", "command": "wave",
                      "args": {"repo": "ops"}}, answer


def test_wave_answer_names_a_runnable_member_whose_part_is_open(tmp_path):
    """co-final-product-38-C2-1: the part check's second case, a part
    closure that exists and is not closed, keeps the runnable member named.
    The reviewer's world V2 — the plan's W-01 lists api's S-1.01,
    delivered, and web's S-1.02, undelivered; api's admitted fix story
    S-1.03 waits on blocked.S-1.03 — with web's part closure standing open
    (every checkpoint of a wave run writes W-01.<repo> open first): the
    answer names web. With the check narrowed to ``part is None`` it
    answers api, the base's own, whose survey refuses (measured
    2026-12-06)."""
    from tests.e2e.fixtures.load import make_ready
    from tests.unit.hub_project import make_hub
    from tests.unit.survey_build_project import admit as admit_story
    from tests.unit.survey_build_project import deliver as deliver_story
    from vsdd.state import route
    from vsdd.state.cycles import closure_read, closure_update
    from vsdd.state.decisions import decision_open

    hub = make_hub(tmp_path)
    _configure(hub, tmp_path)
    make_ready(hub, cycle="c-1", title="Hub cycle",
               waves={"W-01": ["S-1.01", "S-1.02"]},
               session="hub-route-654-part-open", flush=False)

    _story(hub, "S-1.01", "api")
    _story(hub, "S-1.02", "web")
    deliver_story(hub, "c-1", "S-1.01")
    _story(hub, "S-1.03", "api")
    admit_story(hub, "c-1", "S-1.03", admitted_by=RUN)
    closure_update(hub, "c-1", "story", "S-1.03",
                   lambda record: record.update({"position": "red"}))
    decision_open(hub, cycle="c-1", kind="blocked", subject="S-1.03",
                  reason="environment", packet="# the packet\n")
    # a wave run's first checkpoint wrote the part closure, and it stands
    # open: not closed, not absent.
    closure_update(hub, "c-1", "wave", "W-01.web", lambda record: None)
    assert closure_read(hub, "c-1", "wave", "W-01.web")["state"] == "open"
    assert route._wave_state(hub, "c-1") == ("W-01", ["blocked.S-1.03@c-1"],
                                             ["S-1.02"])
    answer = route.next_step(hub)
    assert answer == {"kind": "workflow", "command": "wave",
                      "args": {"repo": "web"}}, answer


def test_a_single_projects_route_answers_stay_the_base_s(tmp_path):
    """A single project's every route answer is byte for byte the base's
    (four worlds measured on f0009f0ef08d600e185815cd9703f50b7b583322,
    2026-12-06): the widened answer lives at the hub alone."""
    from tests.unit.survey_build_project import deliver as deliver_story
    from tests.unit.survey_build_project import make, plan_waves, wave_closed
    from vsdd.state import route
    from vsdd.state.decisions import decision_open

    # world 1: the story-ready project — the open wave answers, no repo arg
    root = make(tmp_path / "w1", story="S-1.01", cycle="c-1")
    plan_waves(root, {"W-01": ["S-1.01"]})
    assert route.next_step(root) == {"kind": "workflow", "command": "wave",
                                     "args": {}}
    assert route._wave_state(root, "c-1") == ("W-01", [], ["S-1.01"])

    # world 2: the story waits on an open blocked decision
    root_blocked = make(tmp_path / "w2", story="S-1.01", cycle="c-1")
    plan_waves(root_blocked, {"W-01": ["S-1.01"]})
    decision_open(root_blocked, cycle="c-1", kind="blocked", subject="S-1.01",
                  reason="environment", packet="# the packet\n")
    assert route.next_step(root_blocked) == {
        "kind": "human", "command": "",
        "args": {"reason": "the decisions: blocked.S-1.01@c-1",
                 "decisions": ["blocked.S-1.01@c-1"]}}

    # world 3: the story delivered and the wave closed — the walk walks on
    root_done = make(tmp_path / "w3", story="S-1.01", cycle="c-1")
    plan_waves(root_done, {"W-01": ["S-1.01"]})
    deliver_story(root_done, "c-1", "S-1.01")
    wave_closed(root_done, "W-01")
    assert route.next_step(root_done) == {"kind": "workflow",
                                          "command": "verify", "args": {}}

    # world 4: no waves in the plan's closure at all
    root_bare = make(tmp_path / "w4", story="S-1.01", cycle="c-1")
    answer = route.next_step(root_bare)
    assert answer == {"kind": "workflow", "command": "wave", "args": {}}


def _part_search_fault_world(tmp_path, monkeypatch, fault, session):
    """The ruling's world (b) with the survey's own search made to raise for
    the first member's part subject alone: both members hold a story that
    could run, a blocked decision stands open on api's part (W-01.api), and
    ``waiting_decision`` raises ``fault`` when it is asked of that part's
    subject — every other asking (the walk's own question of the wave among
    them) is answered by the real search. Returns the hub; the caller reads
    ``route.next_step``'s answer."""
    from tests.e2e.fixtures.load import make_ready
    from tests.unit.hub_project import make_hub
    from vsdd.state.decisions import decision_open
    from vsdd.state.surveys import steps as survey_steps

    hub = make_hub(tmp_path)
    _configure(hub, tmp_path)
    make_ready(hub, cycle="c-1", title="Hub cycle",
               waves={"W-01": ["S-1.01", "S-1.02"]},
               session=session, flush=False)

    _story(hub, "S-1.01", "api")
    _story(hub, "S-1.02", "web")
    decision_open(hub, cycle="c-1", kind="blocked", subject="W-01.api",
                  reason="environment", packet="# the packet\n")

    real_search = survey_steps.waiting_decision

    def raising(root, decision_kind, cycle, subject, *args, **kwargs):
        if subject == "W-01.api":
            raise fault("the decisions cannot be read")
        return real_search(root, decision_kind, cycle, subject, *args, **kwargs)

    monkeypatch.setattr(survey_steps, "waiting_decision", raising)
    return hub


def test_a_store_corrupt_of_the_search_answers_the_walk_s_wave_alone(
    tmp_path, monkeypatch
):
    """ORCH-932, the second round's ruling (T2): the survey's own search
    faulting inside ``state/hub.py::_part_waits`` with the class the wide
    handler names (``StoreCorrupt``) is answered by
    ``_answer_wave_repo``'s own handler — ``route.next_step`` answers the
    walk's ``wave`` answer with no member named and raises nothing. The
    base answers the same way when its own read in that function faults;
    measured on the stack's top 4b3f6845 with the helper made to swallow
    every fault and answer False, co-final-product-113, 2026-12-06: no
    test turned (66 passed)."""
    from vsdd.state import route
    from vsdd.state.store import StoreCorrupt

    hub = _part_search_fault_world(
        tmp_path, monkeypatch, StoreCorrupt, "hub-route-654-r2-fault-sc")
    answer = route.next_step(hub)
    assert answer == {"kind": "workflow", "command": "wave", "args": {}}, answer


def test_an_os_error_of_the_search_answers_the_walk_s_wave_alone(
    tmp_path, monkeypatch
):
    """ORCH-932, the second round's ruling (T2): the survey's own search
    faulting inside ``state/hub.py::_part_waits`` with ``OSError`` — the
    other class the wide handler names that a reader of the store raises —
    is answered by ``_answer_wave_repo``'s own handler: the walk's ``wave``
    answer stands with no member named, and no new exception leaves the
    route (measured with the helper made to answer False,
    co-final-product-113, 2026-12-06)."""
    from vsdd.state import route

    hub = _part_search_fault_world(
        tmp_path, monkeypatch, OSError, "hub-route-654-r2-fault-os")
    answer = route.next_step(hub)
    assert answer == {"kind": "workflow", "command": "wave", "args": {}}, answer
