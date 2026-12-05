"""ORCH-357: the route's row 13 asks a person only for the ``[commands]``
keys the approved toolchain file's pending plan does not supply, and only
while the plan row answers next; a refused file is named with the plan's
own error, whichever row would answer next. The maintain survey reads
alike, without the bound.

Every case runs the real commands (``vsdd status``, ``vsdd survey``) in
this process, through the survey-plan project builder. The plan's read is
counted directly on :func:`vsdd.state.toolchain.toolchain_plan`.

Known and placed, not this round's: while a pending plan supplies the keys
the status problem ``commands_unset`` still lists beside
``next: workflow plan`` — fix-packet-sections moves that reading into
``toolchain.commands_problem``; the landed tie test of
tests/unit/test_status_checks.py holds on a project with no toolchain file.
"""

from __future__ import annotations

import json
import tomllib

from tests.unit import survey_plan_project as spp
from tests.unit._repo import set_keys
from tests.unit.state_fixtures import spec_file

OPENING = "the lines to add to factory.toml: [commands] "

VALID = (
    '[commands]\ntest = "pytest -q"\ntest_report = "junit:build/junit.xml"\n'
    "\n[paths]\ntests = [\"tests/**\"]\n"
)
TEST_ONLY = '[commands]\ntest = "pytest -q"\n'
ENV_TEST = '[commands]\ntest_report = "junit:build/junit.xml"\n\n[commands.env]\ntest = "1"\n'
REFUSED = (
    '[commands]\ntest_report = "python -m pytest --tb=short"\n'
    "\n[paths]\npackage = \"tally\"\ntests = \"tests\"\n"
)


def _project(tmp_path, toolchain_text):
    """One open product cycle, the specification approved, both command
    keys unset; the architect's file written when ``toolchain_text`` is
    given, before the approval that takes it in."""
    root = spp.make(tmp_path)
    set_keys(root, "commands", test="", test_report="")
    if toolchain_text:
        spec_file(root, "specs/architecture/toolchain.toml", toolchain_text)
    spp.approve_spec(root)
    return root


def _status(root, tmp_path):
    code, out, err = spp.vsdd(root, "status", "--json", tmp=tmp_path)
    assert code == 0, err
    return json.loads(out)


def _reason(data):
    answer = data.get("next") or data.get("route") or {}
    return answer, answer.get("args", {}).get("reason", "")


def test_valid_file_the_plan_row_answers_and_its_survey_applies(tmp_path):
    """A valid approved toolchain file that supplies both keys: row 13 is
    passed over, the plan row answers, and the plan survey's settle step
    writes the file's values — no person's line, no hand."""
    root = _project(tmp_path, VALID)
    from vsdd.state import toolchain

    assert toolchain.toolchain_plan(root)["state"] == "pending"
    answer, reason = _reason(_status(root, tmp_path))
    assert answer.get("kind") == "workflow" and answer.get("command") == "plan", (
        answer,
        reason,
    )
    code, out, err = spp.vsdd(root, "survey", "plan", "--json",
                              key=spp.caller_key(root), tmp=tmp_path)
    assert code == 0, err
    config = tomllib.loads((root / ".factory" / "factory.toml").read_text())
    assert config["commands"]["test"] == "pytest -q"
    assert config["commands"]["test_report"] == "junit:build/junit.xml"
    assert toolchain.toolchain_plan(root)["state"] == "current"
    _again, reason_after = _reason(_status(root, tmp_path))
    assert "lines to add to factory.toml" not in reason_after


def test_the_file_that_supplies_test_alone_names_the_rest(tmp_path):
    """The plan supplies ``test`` only: the person is asked for
    ``test_report`` alone, in the row's own words."""
    root = _project(tmp_path, TEST_ONLY)
    answer, reason = _reason(_status(root, tmp_path))
    assert answer.get("kind") == "human", answer
    assert reason == OPENING + "test_report = <the project's test_report command>"
    assert "test = <the project's test command>" not in reason


def test_an_env_line_supplies_no_command(tmp_path):
    """A ``[commands.env]`` line of the same name supplies no command: the
    person is still asked for the key."""
    root = _project(tmp_path, ENV_TEST)
    answer, reason = _reason(_status(root, tmp_path))
    assert answer.get("kind") == "human", answer
    assert reason == OPENING + "test = <the project's test command>"
    assert "test_report = <the project's test_report command>" not in reason


def test_a_refused_file_is_named_with_the_plans_error(tmp_path):
    """The real leg's file, refused whole: the line names both keys, the
    file's path once and the plan's own error."""
    root = _project(tmp_path, REFUSED)
    answer, reason = _reason(_status(root, tmp_path))
    assert answer.get("kind") == "human", answer
    assert reason.startswith(OPENING)
    assert "test = <the project's test command>" in reason
    assert "test_report = <the project's test_report command>" in reason
    assert reason.count("toolchain.toml") == 1
    assert "[paths].package is not a key of the project configuration" in reason


def test_without_a_file_the_line_is_the_base_s(tmp_path):
    """No toolchain file: the line is the base's, both keys and no clause."""
    root = _project(tmp_path, "")
    answer, reason = _reason(_status(root, tmp_path))
    assert answer.get("kind") == "human", answer
    assert reason == (
        OPENING
        + "test = <the project's test command>"
        + " and test_report = <the project's test_report command>"
    )


def test_the_bound_a_closed_plan_keeps_the_person_asked(tmp_path):
    """The plan unit closed, both keys unset, a valid file and the
    specification approved again: the plan row cannot answer, so the
    pending plan stands for nothing — row 13 asks, and the person is not
    sent to ``wave``, whose precondition refuses before any settle."""
    from tests.unit.story_ready import make_project as make_story_project

    from vsdd.state import toolchain
    from vsdd.state.route import next_step

    root = make_story_project(tmp_path)
    set_keys(root, "commands", test="", test_report="")
    spec_file(root, "specs/architecture/toolchain.toml", VALID)
    spp.approve_spec(root, "c-1")
    assert toolchain.toolchain_plan(root)["state"] == "pending"
    answer = next_step(root)
    assert answer.get("kind") == "human", answer
    assert "lines to add to factory.toml" in answer["args"]["reason"]
    assert not (answer.get("command") == "wave")


def test_maintain_runs_when_the_pending_plan_supplies(tmp_path, monkeypatch):
    """The maintain survey reads without the bound: a pending plan that
    supplies both keys is no report-only state at the begin — the run goes
    through the frame's own survey_begin, takes its lock, and its settle
    step applies the file, the plan coming out current. (At answer time the
    commands are already written, so the begin is the step that tells.)"""
    from tests.unit import wf_maintain_project as wfmp

    from vsdd.state import toolchain
    from vsdd.state.surveys import steps as survey_steps

    begins = {"n": 0}
    real_begin = survey_steps.survey_begin

    def counted_begin(ctx):
        begins["n"] += 1
        return real_begin(ctx)

    monkeypatch.setattr(survey_steps, "survey_begin", counted_begin)

    root = wfmp.make(tmp_path, product_cycle=False)
    set_keys(root, "commands", test="", test_report="")
    spec_file(root, "specs/architecture/toolchain.toml", VALID)
    spp.approve_spec(root, standing=True)
    assert toolchain.toolchain_plan(root)["state"] == "pending"
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    assert begins["n"] == 1, data["config"]["frame"]
    frame = data["config"]["frame"]
    assert frame["report_only"] is False, frame
    config = tomllib.loads((root / ".factory" / "factory.toml").read_text())
    assert config["commands"]["test"] == "pytest -q"
    assert config["commands"]["test_report"] == "junit:build/junit.xml"
    assert toolchain.toolchain_plan(root)["state"] == "current"


def test_a_refused_application_answers_report_only_at_the_frame(tmp_path, monkeypatch):
    """fix-route-toolchain-C2-2: the answer-time frame reads the keys
    without the supply. When the settle step's application of the pending
    plan is refused (the measurement raises), the plan still reads pending,
    and the frame answers report-only with the lines naming both keys,
    beside the settle step's note -- a fix story is written for no run
    whose green gate cannot stand."""
    from tests.unit import wf_maintain_project as wfmp

    from vsdd.state import toolchain

    root = wfmp.make(tmp_path, product_cycle=False)
    set_keys(root, "commands", test="", test_report="")
    spec_file(root, "specs/architecture/toolchain.toml", VALID)
    spp.approve_spec(root, standing=True)
    assert toolchain.toolchain_plan(root)["state"] == "pending"

    def refused(*args, **kwargs):
        raise toolchain._Refused("the measurement refused")

    monkeypatch.setattr(toolchain, "_measure", refused)
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    frame = data["config"]["frame"]
    assert frame["report_only"] is True, frame
    assert "[commands] holds no test or no test_report command" in frame["report_only_reason"], frame
    assert "test = <the project's test command>" in frame["report_only_lines"], frame
    assert "test_report = <the project's test_report command>" in frame["report_only_lines"], frame


def test_a_refused_file_is_named_whichever_row_answers(tmp_path):
    """The real leg's file with the plan unit closed: the plan is read
    whenever a key is missing, so the refusal is named with its error
    whichever row would answer next — not only under the plan-row bound
    (ORCH-357 part 1)."""
    from tests.unit.story_ready import make_project as make_story_project

    from vsdd.state import toolchain

    root = make_story_project(tmp_path)
    set_keys(root, "commands", test="", test_report="")
    spec_file(root, "specs/architecture/toolchain.toml", REFUSED)
    spp.approve_spec(root, "c-1")
    assert toolchain.toolchain_plan(root)["state"] == "refused"
    answer, reason = _reason(_status(root, tmp_path))
    assert answer.get("kind") == "human", answer
    assert reason.startswith(OPENING)
    assert "test = <the project's test command>" in reason
    assert "test_report = <the project's test_report command>" in reason
    assert reason.count("toolchain.toml") == 1
    assert "[paths].package is not a key of the project configuration" in reason


_STAMP = "2026-11-25T08:00:00Z"


def _closed_and_amended(tmp_path) -> "object":
    """The story-ready project with the story survey and checkpoint run,
    the plan closure stamped closed, both keys unset, a valid toolchain
    file approved, and a spec-gap amend settled — the amendment request in
    flight (row 10's state)."""
    from tests.unit.story_ready import make_project as make_story_project
    from tests.unit.test_survey_story_routes import (
        _settle_amend,
        _stamp_plan_closure,
        _survey_run,
    )

    from vsdd.state import toolchain

    root = make_story_project(tmp_path)
    _survey_run(root)
    _stamp_plan_closure(root, _STAMP)
    set_keys(root, "commands", test="", test_report="")
    spec_file(root, "specs/architecture/toolchain.toml", VALID)
    spp.approve_spec(root, "c-1")
    assert toolchain.toolchain_plan(root)["state"] == "pending"
    _settle_amend(root, "c-1")
    return root


_BOTH_KEYS = (
    OPENING
    + "test = <the project's test command>"
    + " and test_report = <the project's test_report command>"
)


def test_the_bound_row_10s_amend_survey_keeps_the_person_asked(tmp_path):
    """Row 10's amendment survey does not satisfy the plan-row bound: with
    the amendment in flight and the plan closed, row 13 asks for both keys
    as on the base — under the break that lets the amendment survey
    satisfy the bound, the walk answers ``feature --amend`` (ORCH-357,
    fix-route-toolchain-C1-1)."""
    root = _closed_and_amended(tmp_path)
    answer, reason = _reason(_status(root, tmp_path))
    assert answer.get("kind") == "human", answer
    assert reason == _BOTH_KEYS
    assert not (
        answer.get("command") == "feature"
        and answer.get("args", {}).get("amend")
    ), answer


def test_the_bound_clause_taken_off_reopened_plan_keeps_the_person_asked(tmp_path):
    """The plan closure reopened (state open, its waves kept) with the
    amendment in flight: the plan row's own condition holds while row 10
    answers, and still the bound is what keeps row 13 asking — under the
    break that takes the bound's first clause off, the pending plan stands
    for the person and the walk answers ``feature --amend``
    (fix-route-toolchain-C1-1)."""
    from vsdd.state.cycles import closure_update

    (tmp_path / "closed").mkdir()
    root = _closed_and_amended(tmp_path / "closed")
    closure_update(
        root, "c-1", "plan", "",
        lambda record: record.update({"state": "open"}),
    )
    answer, reason = _reason(_status(root, tmp_path))
    assert answer.get("kind") == "human", answer
    assert reason == _BOTH_KEYS
    assert not (
        answer.get("command") == "feature"
        and answer.get("args", {}).get("amend")
    ), answer


def test_maintain_a_refused_file_is_not_called_approved(tmp_path):
    """A file the plan refuses with no approval at all: the maintain
    frame's clause names the file's path and the plan's error without
    calling the file approved (fix-route-toolchain-C1-2)."""
    from tests.unit import wf_maintain_project as wfmp

    root = wfmp.make(tmp_path, product_cycle=False)
    set_keys(root, "commands", test="", test_report="")
    spec_file(root, "specs/architecture/toolchain.toml", REFUSED)
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    frame = data["config"]["frame"]
    assert frame["report_only"] is True, frame
    lines = frame["report_only_lines"]
    assert lines.startswith(OPENING), lines
    assert ".factory/specs/architecture/toolchain.toml is refused:" in lines
    assert "[paths].package is not a key of the project configuration" in lines
    assert "the toolchain file supplies none of them" in lines
    assert "approved" not in lines, lines


def test_the_plan_is_read_once_and_only_when_a_key_is_missing(tmp_path, monkeypatch):
    """One walk of next_step reads the plan at most once, and not at all
    when both keys are set (the count measured, not a table's)."""
    from vsdd.state import toolchain
    from vsdd.state.route import next_step

    calls = {"n": 0}
    real = toolchain.toolchain_plan

    def counted(project):
        calls["n"] += 1
        return real(project)

    monkeypatch.setattr(toolchain, "toolchain_plan", counted)

    both = _project(tmp_path / "both", VALID)
    set_keys(both, "commands", test="pytest -q", test_report="junit:build/junit.xml")
    answer = next_step(both)
    assert calls["n"] == 0, answer

    calls["n"] = 0
    one = _project(tmp_path / "one", VALID)
    set_keys(one, "commands", test="pytest -q", test_report="")
    answer = next_step(one)
    assert calls["n"] == 1, answer
    assert answer.get("kind") == "workflow" and answer.get("command") == "plan", answer


# --------------------------------------------------------------------------
# The differential test of the plan-row bound (fix-route-toolchain-C2-1):
# row 13's pending lines stand for the person exactly when the plan row is
# what the walk answers with the keys set.


def _story_state(tmp_path, keys_set, *, closed=True, amend=False, reopen=False,
                 approved=False):
    """The story-ready project with the story survey and checkpoint run, a
    valid toolchain file approved, and the state's plan closure and
    amendment stamps as the keywords ask."""
    from tests.unit.story_ready import make_project as make_story_project
    from tests.unit.test_survey_story_routes import (
        _settle_amend,
        _stamp_plan_closure,
        _survey_run,
    )

    root = make_story_project(tmp_path)
    _survey_run(root)
    if closed:
        _stamp_plan_closure(root, _STAMP)
    if keys_set:
        set_keys(root, "commands", test="pytest -q",
                 test_report="junit:build/junit.xml")
    else:
        set_keys(root, "commands", test="", test_report="")
    spec_file(root, "specs/architecture/toolchain.toml", VALID)
    spp.approve_spec(root, "c-1")
    if amend:
        _settle_amend(root, "c-1")
    if reopen:
        from vsdd.state.cycles import closure_update

        closure_update(
            root, "c-1", "plan", "",
            lambda record: record.update({"state": "open"}),
        )
    if approved:
        from tests.unit.test_survey_story_routes import (
            _an_hour_after,
            _approve_spec,
        )

        _approve_spec(root, "c-1", now=_an_hour_after(root, "CR-001"))
    return root


def _fast_state(route):
    """The product cycle of the survey-plan fixture, its route set through
    cycle_write, both keys as the build asks, a valid toolchain file
    approved."""
    def build(tmp_path, keys_set):
        from vsdd.state.cycles import cycle_read, cycle_write

        root = spp.make(tmp_path)
        if keys_set:
            set_keys(root, "commands", test="pytest -q",
                     test_report="junit:build/junit.xml")
        else:
            set_keys(root, "commands", test="", test_report="")
        spec_file(root, "specs/architecture/toolchain.toml", VALID)
        spp.approve_spec(root)
        record = cycle_read(root, spp.CYCLE)
        record["route"] = route
        cycle_write(root, record)
        return root

    return build


def test_the_pending_lines_stand_for_the_person_exactly_when_the_plan_row_answers(tmp_path):
    """One differential test over a table of states named by row (the
    plan-row bound held as one rule, fix-route-toolchain-C2-1): each state
    built twice with a valid toolchain file approved -- once with both
    command keys set, the reference answer, and once with both keys unset.
    The unset build answers {kind: workflow, command: plan} exactly when
    the reference does, and the human line naming both keys otherwise:
    with the plan closed, with the amendment in flight, and on a fast
    route, the pending plan stands for nothing, while an amendment approved
    after the closed stamp and the open plan of a standard route ask the
    plan row to answer for the person. Held by name after the walk: the
    rows whose reference is the plan row are plan-open and
    amendment-approved, and the rest of the table answers the person."""
    def plan_open(tmp_path, keys_set):
        # The product cycle of the survey-plan fixture with the
        # specification approved, as _project builds it: the plan unit
        # stands open with no closure stamped, and only the keys decide --
        # a story-ready project with no closure stamp is still a wave in
        # effect, and answers the plan row never (fix-route-toolchain-C2-1).
        root = spp.make(tmp_path)
        if keys_set:
            set_keys(root, "commands", test="pytest -q",
                     test_report="junit:build/junit.xml")
        else:
            set_keys(root, "commands", test="", test_report="")
        spec_file(root, "specs/architecture/toolchain.toml", VALID)
        spp.approve_spec(root)
        return root

    def plan_closed(tmp_path, keys_set):
        return _story_state(tmp_path, keys_set)

    def amendment_in_flight(tmp_path, keys_set):
        return _story_state(tmp_path, keys_set, amend=True)

    def closure_reopened(tmp_path, keys_set):
        return _story_state(tmp_path, keys_set, amend=True, reopen=True)

    def amendment_approved(tmp_path, keys_set):
        return _story_state(tmp_path, keys_set, amend=True, approved=True)

    states = [
        ("plan-open", plan_open),
        ("plan-closed", plan_closed),
        ("amendment-in-flight", amendment_in_flight),
        ("closure-reopened", closure_reopened),
        ("amendment-approved", amendment_approved),
        ("bugfix-route", _fast_state("bugfix")),
        ("hotfix-route", _fast_state("hotfix")),
    ]
    answers: dict[tuple, dict] = {}
    reasons: dict[tuple, str] = {}
    for name, build in states:
        for keys_set in (True, False):
            root = build(tmp_path / f"{name}-{int(keys_set)}", keys_set)
            answer, reason = _reason(_status(root, tmp_path))
            answers[(name, keys_set)] = answer
            reasons[(name, keys_set)] = reason
    for name, _build in states:
        reference = answers[(name, True)]
        unset = answers[(name, False)]
        if reference.get("kind") == "workflow" and reference.get("command") == "plan":
            assert (unset.get("kind"), unset.get("command")) == ("workflow", "plan"), (
                name, unset, reasons[(name, False)])
        else:
            assert unset.get("kind") == "human", (name, unset, reasons[(name, False)])
            assert reasons[(name, False)] == _BOTH_KEYS, (name, reasons[(name, False)])
    # Held by name, so a state whose reference stops answering the plan row
    # is read and not slept through (fix-route-toolchain-C2-1): the
    # open-plan disjunct of the bound is reached by the table, the
    # approved-amendment disjunct too, and the fast routes and the closed
    # and amended states answer the person.
    reference_is_plan = [
        name for name, _build in states
        if answers[(name, True)].get("kind") == "workflow"
        and answers[(name, True)].get("command") == "plan"
    ]
    assert reference_is_plan == ["plan-open", "amendment-approved"], reference_is_plan
    assert [name for name, _build in states if name not in reference_is_plan] == [
        "plan-closed", "amendment-in-flight", "closure-reopened",
        "bugfix-route", "hotfix-route",
    ], [name for name, _build in states]
