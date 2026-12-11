"""The round's own cells for the cure of ORCH-2348 (the launch file's
(P2), (P3) and (P4)(c), each with its row in
``tests/unit/co_final_product_464_breaks.json``): the story survey of a
delivered story starts nothing for it where team use is on, the story's
claim is not this clone's and this clone holds no story run of its own on
the subject that would take the base's road — and every world around it
answers as the base answers. The worlds are the landed ones only: the
served pair (``tests/unit/test_team_claims_survey.py``'s helpers) and the
landed builders of a delivered and a descoped story."""

from __future__ import annotations

import pytest

from tests.unit.story_progress import CYCLE, STORY
from tests.unit.test_team_claims_survey import (
    _bare_log_subjects,
    _claims_on_bare,
    _real_command,
    _run,
    _served,
    _survey,
)

PROJECT_STORY = STORY
# the subject of a run on another story (the confirmer's own measure)
OTHER_STORY = "S-9.02"


@pytest.fixture(autouse=True)
def _fresh_take_budget(monkeypatch):
    """T-FRESH's budget is per process; every test is a new one (the
    landed pattern of tests/unit/test_team_claims_survey.py)."""
    from vsdd.state import claims

    monkeypatch.setattr(claims, "_budget_until", 0.0)


def _caller_survey(root, *args):
    from tests.unit.story_ready import write_caller

    return _real_command(root, *args,
                         env={"VSDD_CALLER": write_caller(root)})


def _deliver(root, story: str) -> None:
    """The landed builder of a delivered story
    (``tests/unit/test_survey.py::test_survey_delivered_story``): the
    closure's delivery record through ``closure_update``, and
    ``remove_story``."""
    from vsdd.state.cycles import closure_update
    from vsdd.state.worktrees import remove_story

    closure_update(
        root, CYCLE, "story", story,
        lambda record: record.setdefault("delivery", {}).update(
            {"merged_sha": "a" * 40}),
    )
    remove_story(root, story)


def test_team_off_the_delivered_world_answers_as_the_base(tmp_path):
    """(P3)'s cell: with team use off the story survey of a delivered
    story answers as the base answers — exit 0, ok true, a run id of its
    own, one lock entry, the run naming the story — at the guard's own
    place read first (the guard's first condition is team use on)."""
    from tests.unit._repo import set_keys
    from tests.unit.story_ready import make_project
    from vsdd.state.locks import lock_entries
    from vsdd.state.runs import run_read

    root = make_project(tmp_path)
    set_keys(root, "team", enabled=False)
    code, first, err = _caller_survey(root, "survey", "story", "--subject",
                                      PROJECT_STORY, "--json")
    assert code == 0, (code, err, first)
    _deliver(root, PROJECT_STORY)
    code, data, err = _caller_survey(root, "survey", "story", "--subject",
                                     PROJECT_STORY, "--json")
    assert code == 0, (code, err, data)
    assert data["ok"] is True, data
    assert data["run_id"] != "", data
    assert run_read(root, data["run_id"])["stories"] == [PROJECT_STORY], data
    assert data["units"][0]["position"] == "delivered", data
    entries = lock_entries(root)
    assert len(entries) == 1, entries


def test_the_holder_surveys_its_delivered_story_again_as_the_base(tmp_path):
    """(P4)(c)'s cell and (P2)(a)'s, the lock live: the clone that holds
    the delivered story's claim under its own unclosed run surveys it
    again and is answered as on the base — the first survey's own run
    entered again, its claim standing. The guard's third condition reads
    the claim's state first."""
    from tests.unit._team_claims import caller
    from vsdd.state import claims
    from vsdd.state.locks import lock_entries

    ns = _served(tmp_path)
    key = caller(ns.clone, session="sess-c464-holder")
    code, first, err = _real_command(ns.clone, "survey", "story", "--subject",
                                     PROJECT_STORY, "--json",
                                     env={"VSDD_CALLER": key})
    assert code == 0, (code, err, first)
    first_run = first["run_id"]
    _deliver(ns.clone, PROJECT_STORY)
    code, data, err = _real_command(ns.clone, "survey", "story", "--subject",
                                    PROJECT_STORY, "--json",
                                    env={"VSDD_CALLER": key})
    assert code == 0, (code, err, data)
    assert data["run_id"] != "", data
    assert data["run_id"] == first_run, (data, first_run)
    assert data["units"][0]["position"] == "delivered", data
    claim = claims.read(ns.clone, CYCLE, f"story.{PROJECT_STORY}")
    assert claim is not None, claim
    assert claim["holder"]["clone"] == claims.clone_id(ns.clone), claim
    entries = lock_entries(ns.clone)
    assert entries, "the holder's run lock stands"
    assert len(entries) == 1 and entries[0]["run"] == first_run, entries


def test_team_off_the_delivered_story_without_a_run_of_its_own(tmp_path):
    """The cell in which the guard's first condition alone decides (the
    row c464-r2-team-condition-out): team use off, the story delivered by
    the landed builder, and no story run of this clone on the subject —
    the survey answers exit 0 with a run of its own (the base's solo
    road); the first condition taken out, the guard fires here, for the
    run's readings come up empty-handed, and the answer is the checked
    end."""
    from tests.unit._repo import set_keys
    from tests.unit.story_ready import make_project
    from vsdd.state.runs import runs_list

    root = make_project(tmp_path)
    set_keys(root, "team", enabled=False)
    _deliver(root, PROJECT_STORY)
    code, first, err = _caller_survey(root, "survey", "story", "--subject",
                                      PROJECT_STORY, "--json")
    assert code == 0, (code, err, first)
    assert first["ok"] is True, first
    assert first["run_id"] != "", first
    assert runs_list(root, workflow="story",
                     subject=PROJECT_STORY), "the run record stands"


def test_the_descoped_story_answers_as_the_base_on_a_fast_route(tmp_path):
    """(P2)'s cell: a descoped story is out of the cure's window — the
    guard reads the delivered position alone — and the survey answers the
    base's descope on the fast route too, where the taking-out stands at
    the head of ``begin``, behind the guard: exit 1, the decision's
    sentence, an empty run id, no unit, no claim, no lock entry."""
    from tests.unit._repo import set_keys
    from tests.unit.story_ready import run_vsdd
    from vsdd.state.cycles import cycle_read, cycle_write
    from vsdd.state.locks import lock_entries
    from vsdd.state.runs import runs_list
    from vsdd.state.surveys.packet import open_unit_decision

    ns = _served(tmp_path)
    set_keys(ns.origin, "team", enabled=True)
    # the delivery is local on this clone, so the taking-out's close proof
    # (governed.close_pull) answers `none` and the descope completes: the
    # pair's own pr mode needs a stamped target branch, which this cell
    # does not build
    set_keys(ns.origin, "delivery", mode="local")
    record = dict(cycle_read(ns.origin, CYCLE) or {})
    record["route"] = "bugfix"  # a fast route: a route that is no standard
    cycle_write(ns.origin, record)
    open_unit_decision(
        ns.origin, cycle=CYCLE, kind="blocked", unit=PROJECT_STORY,
        detail={"id": f"blocked.{PROJECT_STORY}", "reason": "stuck",
                "summary": f"story {PROJECT_STORY} stands undelivered",
                "detail": f"story {PROJECT_STORY} is admitted to the cycle"
                          " and neither delivered nor descoped"},
        run="",
    )
    settled = run_vsdd(ns.origin, "decide", f"blocked.{PROJECT_STORY}",
                       "descope", "--json",
                       environ={"HOME": str(ns.origin.parent)})
    assert settled[0] == 0, (settled[1], settled[2])
    code, data, err = _survey(ns, "survey", "story", "--subject",
                              PROJECT_STORY, "--json", root=ns.origin)
    assert code == 1, (code, err, data)
    assert data["ok"] is False, data
    assert data["error"] == (
        f"story {PROJECT_STORY} was descoped by decision "
        f"blocked.{PROJECT_STORY}"
    ), data
    assert data["run_id"] == "", data
    assert data["units"] == [], data
    claims_on_bare = _claims_on_bare(ns)
    assert [path for path in claims_on_bare
            if PROJECT_STORY in path] == [], claims_on_bare
    assert lock_entries(ns.origin) == [], lock_entries(ns.origin)
    assert all(run.get("ended", "") for run in
               runs_list(ns.origin, workflow="story")), runs_list(ns.origin)


def _stand_clock_back(root, seconds: int) -> None:
    """The kept play's lever (the preparing agent's
    test_play_464_r3_resume.py::_stand_clock_back, after
    test_play_464_m2.py's): the lock entry's ``seen`` and ``taken`` go
    back by ``seconds`` through the product's own store writer, so the
    entry stands past ``lock_stale_minutes`` (20 by default)."""
    from datetime import datetime, timedelta

    from vsdd.state.locks import _write_entries, lock_entries

    entries = lock_entries(root)
    for entry in entries:
        for field in ("seen", "taken"):
            stamp = str(entry.get(field, ""))
            if not stamp:
                continue
            entry[field] = (
                datetime.fromisoformat(stamp)
                - timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")
    _write_entries(root, entries)


def _holder_world(tmp_path):
    """The round's holder world: the landed served pair, the clone's own
    caller marker, the clone's first story survey (run R, the claim this
    clone's) and the landed builder of a delivered story. Answers the
    first survey's run id."""
    from tests.unit._team_claims import caller

    ns = _served(tmp_path)
    key = caller(ns.clone, session="sess-c464-holder")
    code, first, err = _real_command(ns.clone, "survey", "story", "--subject",
                                     PROJECT_STORY, "--json",
                                     env={"VSDD_CALLER": key})
    assert code == 0, (code, err, first)
    _deliver(ns.clone, PROJECT_STORY)
    return ns, key, first["run_id"]


def _the_survey(ns, key):
    return _real_command(ns.clone, "survey", "story", "--subject",
                         PROJECT_STORY, "--json", env={"VSDD_CALLER": key})


def test_the_holder_with_a_stale_lock_takes_its_run_over(tmp_path):
    """(P2)(b)'s cell, the lock stale: the lock entry's stamps stood back
    1,800 s, the survey typed again with the same marker answers exit 0
    with a new run — the first run taken over and ended, the claim this
    clone's and standing on the remote, one lock entry naming the new
    run, the unit at the position delivered."""
    from vsdd.state import claims
    from vsdd.state.locks import lock_entries
    from vsdd.state.runs import run_read

    ns, key, first_run = _holder_world(tmp_path)
    _stand_clock_back(ns.clone, 1800)
    code, data, err = _the_survey(ns, key)
    assert code == 0, (code, err, data)
    assert data["ok"] is True, data
    assert data["run_id"] != first_run, (data, first_run)
    ended = run_read(ns.clone, first_run)
    assert ended is not None and ended["ended"] != "", (ended, first_run)
    claim = claims.read(ns.clone, CYCLE, f"story.{PROJECT_STORY}")
    assert claim is not None, claim
    assert claim["holder"]["clone"] == claims.clone_id(ns.clone), claim
    assert any(PROJECT_STORY in path for path in _claims_on_bare(ns)), \
        _claims_on_bare(ns)
    entries = lock_entries(ns.clone)
    assert len(entries) == 1 and entries[0]["run"] == data["run_id"], entries
    assert data["units"][0]["position"] == "delivered", data


def test_the_holder_behind_a_lock_freed_by_hand(tmp_path):
    """(P2)(c)'s cell, the lock freed by hand: the person's
    ``vsdd lock release --force`` — the command the status names — ends
    run R and frees its entry, and the survey typed again answers exit 0
    with a new run, the claim this clone's and standing on the remote,
    one lock entry."""
    from vsdd.state import claims
    from vsdd.state.locks import lock_entries

    ns, key, first_run = _holder_world(tmp_path)
    code, released, err = _real_command(ns.clone, "lock", "release", "--force",
                                        "--json")
    assert code == 0, (code, err, released)
    code, data, err = _the_survey(ns, key)
    assert code == 0, (code, err, data)
    assert data["ok"] is True, data
    assert data["run_id"] != first_run, (data, first_run)
    claim = claims.read(ns.clone, CYCLE, f"story.{PROJECT_STORY}")
    assert claim is not None, claim
    assert claim["holder"]["clone"] == claims.clone_id(ns.clone), claim
    assert any(PROJECT_STORY in path for path in _claims_on_bare(ns)), \
        _claims_on_bare(ns)
    entries = lock_entries(ns.clone)
    assert len(entries) == 1 and entries[0]["run"] == data["run_id"], entries


def _clause_world(tmp_path):
    """The clause's world, as
    ``tests/unit/test_team_claims_survey.py``'s
    ``test_sv_delivered_story_a_stale_clone_starts_nothing`` builds it: the
    landed served pair, the clone's story delivered by the landed builder,
    the clone's state pushed by its sync — the origin, which has not
    fetched since, is the stale clone of the clause."""
    from vsdd.state.sync import sync as run_sync

    ns = _served(tmp_path)
    _deliver(ns.clone, PROJECT_STORY)
    pushed = run_sync(ns.clone, "sync")
    assert pushed["ok"] is True, pushed["error"]
    return ns


def _release_by_hand(root) -> None:
    """The person's ``vsdd lock release --force``, typed as the freed
    lock's cell types it."""
    code, released, err = _real_command(root, "lock", "release", "--force",
                                        "--json")
    assert code == 0, (code, err, released)


def _work_claims_commits(ns) -> int:
    return sum(1 for subject in _bare_log_subjects(ns)
               if "work claims" in subject)


def _the_stale_clone_starts_nothing(ns) -> None:
    """The stale origin's survey of the delivered story and what stands
    behind it: exit 1, the delivered sentence, an empty run id, no claim
    of the story on the remote, no lock entry on the origin and no added
    ``factory: work claims`` commit on the remote."""
    from vsdd.state.locks import lock_entries

    work_claims_before = _work_claims_commits(ns)
    code, data, err = _survey(ns, "survey", "story", "--subject",
                              PROJECT_STORY, "--json")
    assert code == 1, (code, err, data)
    assert data["ok"] is False, data
    assert data["error"] == (
        f"story {PROJECT_STORY} is delivered: nothing is started for it"
    ), data
    assert data["run_id"] == "", data
    claims_on_bare = _claims_on_bare(ns)
    assert [path for path in claims_on_bare
            if PROJECT_STORY in path] == [], claims_on_bare
    assert lock_entries(ns.origin) == [], lock_entries(ns.origin)
    work_claims_after = _work_claims_commits(ns)
    assert work_claims_after == work_claims_before, (
        work_claims_before, work_claims_after, _bare_log_subjects(ns))


def test_the_stale_clone_with_a_story_run_on_another_story_starts_nothing(
        tmp_path):
    """The subject's filter of the third condition's run reading (the
    confirmer's co-final-product-464-r3-C1-1, the row
    c464-r3-run-reading-subject-out): in the clause's world the stale
    clone holds a story run of its own on ANOTHER story, its lock then
    released by hand — and its survey of the delivered story starts
    nothing all the same, for only a story run on the subject takes the
    base's road. The filter dropped, a clone that has worked any other
    story is given a run and the claim: ORCH-2348's own defect."""
    from vsdd.state.runs import runs_list

    ns = _clause_world(tmp_path)
    _run(ns.origin, "r-other", workflow="story", subject=OTHER_STORY)
    _release_by_hand(ns.origin)
    assert runs_list(ns.origin, workflow="story"), "the other story's run"
    assert runs_list(ns.origin, workflow="story",
                     subject=PROJECT_STORY) == [], runs_list(ns.origin)
    _the_stale_clone_starts_nothing(ns)


def test_the_stale_clone_with_a_wave_run_on_the_subject_starts_nothing(
        tmp_path):
    """The workflow's filter of the same reading (the confirmer's
    co-final-product-464-r3-C1-1, the row
    c464-r3-run-reading-workflow-out): in the clause's world the stale
    clone holds a WAVE run of its own on the subject, its lock then
    released by hand — and its survey of the delivered story starts
    nothing all the same, for only a run of the workflow story takes the
    base's road."""
    from vsdd.state.runs import runs_list

    ns = _clause_world(tmp_path)
    _run(ns.origin, "r-wave", workflow="wave", subject=PROJECT_STORY)
    _release_by_hand(ns.origin)
    assert runs_list(ns.origin, subject=PROJECT_STORY), "the wave's run"
    assert runs_list(ns.origin, workflow="story",
                     subject=PROJECT_STORY) == [], runs_list(ns.origin)
    _the_stale_clone_starts_nothing(ns)


def test_the_run_closed_by_its_checkpoint_starts_nothing(tmp_path):
    """(P2)(d)'s cell, the build pass's: the run closed by its checkpoint
    behind the delivery, and the survey typed again starts nothing —
    exit 1, the sentence, an empty run id, no claim on the remote, no
    lock entry."""
    from vsdd.state.cycles import closure_read
    from vsdd.state.locks import lock_entries

    ns, key, first_run = _holder_world(tmp_path)
    code, closed, err = _real_command(
        ns.clone, "checkpoint", "story", "--run", first_run, "--subject",
        PROJECT_STORY, "--json", env={"VSDD_CALLER": key})
    assert code == 0, (code, err, closed)
    assert closed.get("status") == "done", closed
    closure = closure_read(ns.clone, CYCLE, "story", PROJECT_STORY) or {}
    assert closure.get("state", "") == "closed", closure
    code, data, err = _the_survey(ns, key)
    assert code == 1, (code, err, data)
    assert data["ok"] is False, data
    assert data["error"] == (
        f"story {PROJECT_STORY} is delivered: nothing is started for it"
    ), data
    assert data["run_id"] == "", data
    assert [path for path in _claims_on_bare(ns)
            if PROJECT_STORY in path] == [], _claims_on_bare(ns)
    assert lock_entries(ns.clone) == [], lock_entries(ns.clone)


def test_the_claim_alone_decides_under_a_live_wave_run(tmp_path):
    """(P2)(e)'s cell, the claim alone: the claim this clone's by the
    landed builder ``take`` under a live run of another workflow whose
    lock entry the landed helper ``_run`` writes — no story run of this
    clone on the subject — and the story delivered: the survey answers
    exit 0 with a new story run and the claim this clone's, as the base
    answers, for the claim's line alone holds the cell."""
    from tests.unit._team_claims import caller, take
    from vsdd.state import claims

    ns = _served(tmp_path)
    _run(ns.clone, "r-W", workflow="wave")
    taken = take(ns.clone, [(f"story.{PROJECT_STORY}", CYCLE)], run="r-W",
                 workflow="wave", subject="W-01")
    assert taken["ok"] is True, taken
    _deliver(ns.clone, PROJECT_STORY)
    assert claims.state_of(ns.clone, CYCLE, PROJECT_STORY) == "here", \
        claims.read(ns.clone, CYCLE, f"story.{PROJECT_STORY}")
    key = caller(ns.clone, session="sess-c464-holder")
    code, data, err = _the_survey(ns, key)
    assert code == 0, (code, err, data)
    assert data["ok"] is True, data
    assert data["run_id"] != "", data
    claim = claims.read(ns.clone, CYCLE, f"story.{PROJECT_STORY}")
    assert claim is not None, claim
    assert claim["holder"]["clone"] == claims.clone_id(ns.clone), claim
