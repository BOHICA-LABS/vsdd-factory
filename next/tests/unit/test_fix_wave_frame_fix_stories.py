"""ORCH-597 part (2), the survey half (fix-wave-frame-fix-stories): the wave
survey names the wave's own fix stories in ``config.frame.fix_stories``.

While a wave's own fix story waits on a person, every wave run measured the
gate again and recorded a round (the leg of rehearse-w-green-1: thirty-three
gate rounds at one head). The wave script's half of the repair (team-delivery)
reads ``config.frame.fix_stories``, a list of ``{id, decision}``, and stops
before the gate when a listed story's unit waits; it trusts the list. This
file holds the list to its rule, through the real ``vsdd survey wave --json``
(the dispatcher in process, HOME outside the project) on projects of the
landed builders:

- the key is always present: a list, empty where there is none, of objects
  with exactly the string keys ``id`` and ``decision``, in the order of the
  survey's own unit reader (``surveys/units.py::cycle_units``);
- listed: each open unit of the wave's survey whose story closure's
  ``admitted_by`` is a run of THIS wave by its run record (``workflow``
  ``wave``, ``subject`` the survey's subject, at a hub member the part
  ``W-NN.<repo>``), whatever the kind of its story file; and, where no
  run record stands for that id in this clone, one whose admitting run a
  recorded round of this subject's wave closure names (ORCH-597 part (2),
  the closure-rounds reading, ruled 2026-12-07 and built by
  co-final-product-180: W9b);
- never listed: a plan member, a story another workflow's run, another
  wave's run or another member's part admitted, a delivered or descoped
  story, a story whose admitting run has no run record in this clone and
  that no recorded round of the wave's closure names (W9a);
- ``decision``: the id of the unit's open blocking decision as its own
  ``blocked`` field reads it (``story_unit.unit_decisions``), any of its
  kinds, else ``""``;
- the new reading adds no refusal: an ``admitted_by`` that is no path segment
  names no run (exit 0), a run record that parses and fails its schema is
  read as the base reads every run record (exit 0, as on the base), and a run
  record that does not parse refuses the survey with the base's own words.

THE BOUND (``test_the_rest_is_the_bases``): in every world the survey is
asked twice in one process, once as built and once with
``vsdd.state.surveys.wave.frame_config`` set back to the base's two-key
answer, and the two answers are equal once ``config.frame.fix_stories`` is
taken out of the first and the run's own values (run ids, stamps) are made
level; the exit codes are equal too. Measured on the base 5c0c382c on
2026-12-05: every world test that reads the key is red there (the key is
absent) and every case of the bound is green.

W1 to W15 are the worlds of the round's entry, (f); W5b, W5c, W7d and W16
to W19 are this round's own (a maintain run and ``import``, another
workflow's run of the wave's subject, two members each with its own, a
settled blocking decision, an adoption conflict, a run record that fails
its schema, an empty subject and an empty ``admitted_by``). The table of
breaks beside this file is fix_wave_frame_fix_stories_breaks.json.
"""

from __future__ import annotations

import json
import re

import pytest

from tests.unit import survey_build_project as sbp
from tests.unit.story_ready import _story_file, run_vsdd
from tests.unit.survey_plan_project import caller_key

CYCLE = sbp.CYCLE
MEMBER = sbp.STORY
WAVE = "W-01"
FIX = "S-0.03"
SECOND = "S-0.04"
GHOST = "r-20261205-1411-80"  # a run id with no run record in this clone


# ------------------------------------------------------------- builders ---


def _ask(root, *extra):
    """The real ``vsdd survey wave --json``; the parsed answer."""
    code, out, err = sbp.vsdd(root, "survey", "wave", *extra, "--json",
                              key=caller_key(root))
    return code, (json.loads(out) if out.strip() else {}), err


def _project(tmp_path, name, *, delivered=True):
    """The member planned in the open wave and admitted by the plan;
    delivered unless asked otherwise."""
    root = sbp.make(tmp_path / name)
    sbp.plan_waves(root, {WAVE: [MEMBER]})
    sbp.admit(root)
    if delivered:
        sbp.deliver(root)
    return root


def _wave_run(root, *extra):
    """A real run of the open wave: a first survey's own run record."""
    code, data, err = _ask(root, *extra)
    assert code == 0, (data, err)
    return data["run_id"]


def _other_run(root, workflow, subject):
    """A run of another workflow (or of another wave), by the run store."""
    from vsdd.state import runs

    return runs.run_open(root, workflow=workflow, cycle=CYCLE,
                         session=sbp.SESSION, subject=subject)["id"]


def _admitted(root, story, by, *, kind="fix"):
    """A story file of E-0 and its closure admitted by ``by``."""
    from vsdd.state.cycles import closure_update

    sbp.admit(root, story=story, admitted_by=by)
    closure_update(root, CYCLE, "story", story,
                   lambda record: record.update({"position": "red"}))
    rel = _story_file(root, story, cycle=CYCLE)
    if kind != "fix":
        path = root / rel
        path.write_text(path.read_text(encoding="utf-8").replace(
            "kind: fix", f"kind: {kind}"), encoding="utf-8")


def _waits(root, story, kind="blocked"):
    from vsdd.state.decisions import decision_open

    decision_open(root, cycle=CYCLE, kind=kind, subject=story,
                  reason="environment" if kind == "blocked" else "",
                  packet="# the packet\n")


def _round(root, run, wave=WAVE):
    """A recorded gate round of the wave's closure that names ``run``, as
    the wave gate's worker writes one."""
    from vsdd.state.cycles import closure_update

    entry = {"state": "done", "sha": sbp.head_of(root), "at": "2026-12-05T14:12:00Z",
             "run": run, "round": 1, "stories": [], "failed": [], "needs": {},
             "findings": []}
    closure_update(root, CYCLE, "wave", wave,
                   lambda record: record.setdefault("stages", {}).update({"gate-r1": entry}))


def _person(root, *args):
    """A person's call (no caller marker), through the real dispatcher."""
    return run_vsdd(root, *args, environ={"HOME": str(root.parent)})


def _fix_stories(data):
    frame = (data.get("config") or {}).get("frame") or {}
    assert "fix_stories" in frame, f"config.frame has no fix_stories: {frame}"
    listed = frame["fix_stories"]
    assert isinstance(listed, list), listed
    for entry in listed:
        assert isinstance(entry, dict) and sorted(entry) == ["decision", "id"], entry
        assert isinstance(entry["id"], str) and isinstance(entry["decision"], str), entry
    return listed


def _unit(data, story):
    found = [unit for unit in data.get("units") or [] if unit.get("id") == story]
    assert len(found) == 1, (story, [unit.get("id") for unit in data.get("units") or []])
    return found[0]


# --------------------------------------------------------------- worlds ---
# Each world builds its project and answers the asks it is judged by, as
# (label, ask) pairs; the world's test and the bound play the same asks.


def w1(tmp_path):
    """A run of this wave admitted a story and its blocked decision is open
    (the leg's case)."""
    root = _project(tmp_path, "w1")
    _admitted(root, FIX, _wave_run(root))
    _waits(root, FIX)
    return [("W1", lambda: _ask(root))]


def w2(tmp_path):
    """The same story delivered."""
    root = _project(tmp_path, "w2")
    _admitted(root, FIX, _wave_run(root))
    _waits(root, FIX)
    sbp.deliver(root, CYCLE, FIX)
    return [("W2", lambda: _ask(root))]


def w3a(tmp_path):
    """The same story descoped, by the closure's mark as the survey's
    descope writes it."""
    from vsdd.state.cycles import closure_update

    root = _project(tmp_path, "w3a")
    _admitted(root, FIX, _wave_run(root))
    closure_update(root, CYCLE, "story", FIX, lambda record: record.update(
        {"descoped": f"blocked.{FIX}@{CYCLE}", "state": "closed"}))
    return [("W3a", lambda: _ask(root))]


def _w3b_project(tmp_path):
    """The same story's blocked decision settled ``descope`` by the person
    through the real ``vsdd decide`` (the kind blocked's rejecting choice;
    test_fix_wave_descoped_pending.py arranges it so): the survey's own
    descope takes it out before the frame is asked."""
    root = _project(tmp_path, "w3b")
    _admitted(root, FIX, _wave_run(root))
    _waits(root, FIX)
    code, out, err = _person(root, "decide", f"blocked.{FIX}", "descope",
                             "--", "not wanted", "--json")
    assert code == 0, (out, err)
    return root


def w3b(tmp_path):
    root = _w3b_project(tmp_path)
    return [("W3b", lambda: _ask(root))]


def w4(tmp_path):
    """A plan member that waits, and no other story."""
    root = _project(tmp_path, "w4", delivered=False)
    _wave_run(root)
    _waits(root, MEMBER)
    return [("W4", lambda: _ask(root))]


def w5(tmp_path):
    """A story a STORY run admitted, waiting."""
    root = _project(tmp_path, "w5")
    _wave_run(root)
    _admitted(root, FIX, _other_run(root, "story", MEMBER))
    _waits(root, FIX)
    return [("W5", lambda: _ask(root))]


def w5b(tmp_path):
    """A story a maintain run admitted, and one ``import`` admitted, both
    waiting."""
    root = _project(tmp_path, "w5b")
    _wave_run(root)
    _admitted(root, FIX, _other_run(root, "maintain", ""))
    _waits(root, FIX)
    _admitted(root, SECOND, "import")
    _waits(root, SECOND)
    return [("W5b", lambda: _ask(root))]


def w5c(tmp_path):
    """A run of another workflow whose record's subject is the wave's own
    id admitted a waiting story: the workflow alone keeps it out."""
    root = _project(tmp_path, "w5c")
    _wave_run(root)
    _admitted(root, FIX, _other_run(root, "story", WAVE))
    _waits(root, FIX)
    return [("W5c", lambda: _ask(root))]


def w6(tmp_path):
    """No such story: the member open and running."""
    root = _project(tmp_path, "w6", delivered=False)
    _wave_run(root)
    return [("W6", lambda: _ask(root))]


def w7(tmp_path):
    """A hub: the api part's run (``W-01.api``) admitted the api member's fix
    story and a fix story of the web member, both waiting: the api member's
    survey lists its own; the web member's survey lists nothing, its story
    being another member's part's admission."""
    hub, survey = _hub(tmp_path)
    code, data, err = survey("api")
    assert code == 0, (data, err)
    _hub_fix_story(hub, FIX, "api", data["run_id"])
    _hub_fix_story(hub, "S-0.05", "web", data["run_id"])
    return [("W7b", lambda: survey("api")), ("W7c", lambda: survey("web"))]


def w7d(tmp_path):
    """A hub whose two members each hold a waiting fix story their own
    part's run admitted: each member's survey lists its own alone."""
    hub, survey = _hub(tmp_path)
    runs = {}
    for name in ("api", "web"):
        code, data, err = survey(name)
        assert code == 0, (data, err)
        runs[name] = data["run_id"]
    _hub_fix_story(hub, FIX, "api", runs["api"])
    _hub_fix_story(hub, "S-0.05", "web", runs["web"])
    return [("W7d-api", lambda: survey("api")), ("W7d-web", lambda: survey("web"))]


def w8(tmp_path):
    """A story of kind docs that a run of this wave admitted, waiting
    (``vsdd story new-fix`` cuts a wave's fix story in its finding owner's
    kind)."""
    root = _project(tmp_path, "w8")
    _admitted(root, FIX, _wave_run(root), kind="docs")
    _waits(root, FIX)
    return [("W8", lambda: _ask(root))]


def w9(tmp_path):
    """Admitted by a run id with no run record here (another clone's run,
    a cleaned local folder); then a recorded round of the wave's closure
    names that run."""
    root = _project(tmp_path, "w9")
    _wave_run(root)
    _admitted(root, FIX, GHOST)
    _waits(root, FIX)

    return [("W9a", lambda: _ask(root)),
            ("W9b", _then(lambda: _round(root, GHOST), lambda: _ask(root)))]


def w10(tmp_path):
    """A wave run of another subject admitted it."""
    root = _project(tmp_path, "w10")
    _wave_run(root)
    _admitted(root, FIX, _other_run(root, "wave", "W-02"))
    _waits(root, FIX)
    return [("W10", lambda: _ask(root))]


def w11(tmp_path):
    """The wave's own fix story open and not waiting; then a second one
    that waits."""
    root = _project(tmp_path, "w11")
    run = _wave_run(root)
    _admitted(root, FIX, run)

    def second():
        _admitted(root, SECOND, run)
        _waits(root, SECOND)

    return [("W11a", lambda: _ask(root)), ("W11b", _then(second, lambda: _ask(root)))]


def w12(tmp_path):
    """Waiting on a spec-gap decision."""
    root = _project(tmp_path, "w12")
    _admitted(root, FIX, _wave_run(root))
    _waits(root, FIX, kind="spec-gap")
    return [("W12", lambda: _ask(root))]


def w13(tmp_path):
    """A verify run and a feature run admitted two waiting stories."""
    root = _project(tmp_path, "w13")
    _wave_run(root)
    _admitted(root, FIX, _other_run(root, "verify", ""))
    _waits(root, FIX)
    _admitted(root, SECOND, _other_run(root, "feature", ""))
    _waits(root, SECOND)
    return [("W13", lambda: _ask(root))]


def w14(tmp_path):
    """The admitting run's record stands and does not parse."""
    from vsdd.state.runs import run_path

    root = _project(tmp_path, "w14")
    _wave_run(root)
    run = _other_run(root, "wave", WAVE)
    _admitted(root, FIX, run)
    _waits(root, FIX)
    run_path(root, run).write_text("{ no json", encoding="utf-8")
    return [("W14", lambda: _ask(root))]


def w15(tmp_path):
    """The closure's admitted_by is no path segment (a hand-written value)."""
    root = _project(tmp_path, "w15")
    _wave_run(root)
    _admitted(root, FIX, "not/a run")
    _waits(root, FIX)
    return [("W15", lambda: _ask(root))]


def w16(tmp_path):
    """The wave's own fix story whose closure names its blocked decision,
    settled ``retry`` (approved) by the person: the blocking decision is no
    longer open."""
    from vsdd.state.cycles import closure_update

    root = _project(tmp_path, "w16")
    _admitted(root, FIX, _wave_run(root))
    _waits(root, FIX)
    closure_update(root, CYCLE, "story", FIX,
                   lambda record: record.update({"decision": f"blocked.{FIX}"}))
    code, out, err = _person(root, "decide", f"blocked.{FIX}", "retry", "--json")
    assert code == 0, (out, err)
    return [("W16", lambda: _ask(root))]


def w17(tmp_path):
    """The wave's own fix story held by an adoption conflict (no decision)."""
    from vsdd.state.cycles import closure_update

    root = _project(tmp_path, "w17")
    _admitted(root, FIX, _wave_run(root))
    closure_update(root, CYCLE, "story", FIX, lambda record: record.update(
        {"adoption": {"kind": "conflict", "detail": "the branch moved elsewhere",
                      "at": "2026-12-05T14:12:00Z"}}))
    return [("W17", lambda: _ask(root))]


def w18(tmp_path):
    """The admitting wave run's record parses and fails its schema (no
    ``agents``): the base reads every run record without the schema and
    answers exit 0 here."""
    from vsdd.state.runs import run_path

    root = _project(tmp_path, "w18")
    _wave_run(root)
    run = _other_run(root, "wave", WAVE)
    _admitted(root, FIX, run)
    _waits(root, FIX)
    path = run_path(root, run)
    record = json.loads(path.read_text(encoding="utf-8"))
    record.pop("agents")
    path.write_text(json.dumps(record), encoding="utf-8")
    return [("W18", lambda: _ask(root))]


def w19(tmp_path):
    """A wave run whose record's subject is the empty string admitted one
    story; an open closure whose admitted_by is the empty string is the
    other."""
    from vsdd.state.cycles import closure_update

    root = _project(tmp_path, "w19")
    _wave_run(root)
    _admitted(root, FIX, _other_run(root, "wave", ""))
    _waits(root, FIX)
    _admitted(root, SECOND, "x")
    closure_update(root, CYCLE, "story", SECOND,
                   lambda record: record.update({"admitted_by": ""}))
    _waits(root, SECOND)
    return [("W19", lambda: _ask(root))]


def _hub(tmp_path):
    """The hub of test_hub_state_frames.py::test_f_wave: both members'
    stories in W-01; ``survey(<member>)`` asks the member's part."""
    from tests.unit import test_hub_state_frames as hf
    from tests.unit.hub_project import SESSION, make_hub, vsdd
    from tests.unit.story_ready import write_caller
    from vsdd.state.cycles import closure_update

    hub = make_hub(tmp_path)
    hf._hub_story_ready(hub, tmp_path)
    hf._second_story(hub)
    closure_update(hub, "c-1", "plan", "",
                   lambda record: record.update({"waves": {WAVE: ["S-1.01", "S-1.02"]}}))

    def survey(name):
        key = write_caller(hub, session_id=SESSION)
        code, out, err = vsdd(hub, "survey", "wave", "--repo", name, "--json",
                              key=key, tmp=tmp_path)
        return code, (json.loads(out) if out.strip() else {}), err

    return hub, survey


def _hub_fix_story(hub, story, repo, run):
    """A member's fix story file, flushed, its closure admitted by ``run``
    and its blocked decision open."""
    from vsdd.state.commits import flush
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_open

    path = hub / ".factory" / "stories" / "E-0" / f"{story}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join([
        "---", f"id: {story}", "title: Member fix story", "status: draft", "cycle: c-1",
        "kind: fix", "priority: P0", "criticality: medium", "contracts: []",
        f'source: "wave:{WAVE}.{repo}:check"', f"repo: {repo}", "---", "",
        "## Acceptance criteria", "", "### AC-1", "",
        "The check passes on the integration head.", ""]), encoding="utf-8")
    assert flush(hub, "the member's fix story").get("state") in ("committed", "clean")
    closure_update(hub, "c-1", "story", story,
                   lambda record: record.update({"admitted_by": run, "position": "red"}))
    decision_open(hub, cycle="c-1", kind="blocked", subject=story,
                  reason="environment", packet="# the packet\n")


def _then(prepare, ask):
    """An ask whose world changes first: ``prepare`` runs at its first call
    alone, so the bound's second ask meets the same world."""
    done: list = []

    def run():
        if not done:
            prepare()
            done.append(True)
        return ask()

    return run


def _one(world, tmp_path):
    (label, ask), = world(tmp_path)
    return ask()


# ---------------------------------------------------------- world tests ---


def test_w1_own_fix_story_waits_is_listed_with_the_units_decision(tmp_path):
    code, data, err = _one(w1, tmp_path)
    assert code == 0, (data, err)
    assert _fix_stories(data) == [{"id": FIX, "decision": f"blocked.{FIX}"}]
    # the entry and the unit of that id in the same answer cannot differ
    assert _unit(data, FIX)["blocked"] == {"kind": "blocked",
                                           "decision": f"blocked.{FIX}", "open": True}


def test_w2_delivered_is_not_listed(tmp_path):
    code, data, err = _one(w2, tmp_path)
    assert code == 0, (data, err)
    assert _fix_stories(data) == []


def test_w3a_descoped_by_the_closures_mark_is_not_listed(tmp_path):
    code, data, err = _one(w3a, tmp_path)
    assert code == 0, (data, err)
    assert _fix_stories(data) == []


def test_w3b_descoped_by_the_person_and_the_surveys_own_descope(tmp_path):
    from vsdd.state.cycles import closure_read

    root = _w3b_project(tmp_path)
    assert (closure_read(root, CYCLE, "story", FIX) or {}).get("descoped") is None
    code, data, err = _ask(root)
    assert code == 0, (data, err)
    # the frame is asked after the survey's own descope
    closure = closure_read(root, CYCLE, "story", FIX) or {}
    assert closure.get("descoped") == f"blocked.{FIX}@{CYCLE}", closure
    assert FIX not in [unit.get("id") for unit in data.get("units") or []]
    assert _fix_stories(data) == []


def test_w4_a_plan_member_that_waits_is_never_listed(tmp_path):
    code, data, err = _one(w4, tmp_path)
    assert code == 0, (data, err)
    assert _unit(data, MEMBER)["blocked"]["open"] is True
    assert _fix_stories(data) == []


def test_w5_a_story_runs_admission_is_not_listed(tmp_path):
    code, data, err = _one(w5, tmp_path)
    assert code == 0, (data, err)
    assert _unit(data, FIX)["blocked"]["open"] is True
    assert _fix_stories(data) == []


def test_w5b_a_maintain_runs_and_an_imports_admission_are_not_listed(tmp_path):
    code, data, err = _one(w5b, tmp_path)
    assert code == 0, (data, err)
    assert _fix_stories(data) == []


def test_w5c_another_workflows_run_of_the_waves_subject_is_not_listed(tmp_path):
    code, data, err = _one(w5c, tmp_path)
    assert code == 0, (data, err)
    assert _unit(data, FIX)["blocked"]["open"] is True
    assert _fix_stories(data) == []


def test_w6_no_such_story_the_key_is_present_and_empty(tmp_path):
    code, data, err = _one(w6, tmp_path)
    assert code == 0, (data, err)
    assert data["config"]["frame"] == {"wave": WAVE, "repo": "", "fix_stories": []}


def test_w7_hub_member_lists_its_own_parts_story_alone(tmp_path):
    (_, api), (_, web) = w7(tmp_path)
    code, data, err = api()
    assert code == 0, (data, err)
    assert data["config"]["frame"]["repo"] == "api"
    assert _fix_stories(data) == [{"id": FIX, "decision": f"blocked.{FIX}"}]
    assert _unit(data, FIX)["blocked"]["decision"] == f"blocked.{FIX}"
    assert "S-0.05" not in [unit.get("id") for unit in data.get("units") or []]
    code, data, err = web()
    assert code == 0, (data, err)
    assert data["config"]["frame"]["repo"] == "web"
    assert _unit(data, "S-0.05")["blocked"]["open"] is True
    assert FIX not in [unit.get("id") for unit in data.get("units") or []]
    assert _fix_stories(data) == []


def test_w7d_two_members_each_list_their_own(tmp_path):
    (_, api), (_, web) = w7d(tmp_path)
    code, data, err = api()
    assert code == 0, (data, err)
    assert _fix_stories(data) == [{"id": FIX, "decision": f"blocked.{FIX}"}]
    code, data, err = web()
    assert code == 0, (data, err)
    assert _fix_stories(data) == [{"id": "S-0.05", "decision": "blocked.S-0.05"}]


def test_w8_the_kind_is_not_read_a_docs_story_is_listed(tmp_path):
    code, data, err = _one(w8, tmp_path)
    assert code == 0, (data, err)
    assert _unit(data, FIX)["kind"] == "docs"
    assert _fix_stories(data) == [{"id": FIX, "decision": f"blocked.{FIX}"}]


def test_w9_no_run_record_is_listed_once_a_round_of_the_wave_names_the_run(
        tmp_path):
    # Turned by co-final-product-180 (ORCH-597 part (2), the closure-rounds
    # reading, ruled 2026-12-07). OLD, for both arms, under the name
    # test_w9_no_run_record_is_not_listed_with_or_without_a_round:
    # ``assert _fix_stories(data) == []``. NEW: W9a, no round names the
    # run, keeps the empty list; W9b, a recorded round of the wave's
    # closure names the run, lists the story with its open decision.
    (_, bare), (_, with_round) = w9(tmp_path)
    code, data, err = bare()
    assert code == 0, (data, err)
    assert _unit(data, FIX)["blocked"]["open"] is True
    assert _fix_stories(data) == []
    code, data, err = with_round()
    assert code == 0, (data, err)
    assert _unit(data, FIX)["blocked"]["open"] is True
    assert _fix_stories(data) == [{"id": FIX, "decision": f"blocked.{FIX}"}]


def test_w10_another_waves_run_is_not_listed(tmp_path):
    code, data, err = _one(w10, tmp_path)
    assert code == 0, (data, err)
    assert _unit(data, FIX)["blocked"]["open"] is True
    assert _fix_stories(data) == []


def test_w11_open_and_not_waiting_is_listed_with_the_empty_decision(tmp_path):
    (_, one), (_, two) = w11(tmp_path)
    code, data, err = one()
    assert code == 0, (data, err)
    assert _fix_stories(data) == [{"id": FIX, "decision": ""}]
    code, data, err = two()
    assert code == 0, (data, err)
    order = [unit["id"] for unit in data["units"] if unit["id"] in (FIX, SECOND)]
    assert order == [FIX, SECOND], order
    assert _fix_stories(data) == [{"id": FIX, "decision": ""},
                                  {"id": SECOND, "decision": f"blocked.{SECOND}"}]


def test_w12_a_spec_gap_decision_is_named(tmp_path):
    code, data, err = _one(w12, tmp_path)
    assert code == 0, (data, err)
    assert _unit(data, FIX)["blocked"]["decision"] == f"spec-gap.{FIX}"
    assert _fix_stories(data) == [{"id": FIX, "decision": f"spec-gap.{FIX}"}]


def test_w13_verify_and_feature_runs_are_not_listed(tmp_path):
    code, data, err = _one(w13, tmp_path)
    assert code == 0, (data, err)
    assert _fix_stories(data) == []


def test_w14_a_run_record_that_does_not_parse_refuses_as_on_the_base(tmp_path):
    code, data, err = _one(w14, tmp_path)
    assert code == 1, (data, err)
    error = str(data.get("error", ""))
    assert error.startswith("the wave survey could not finish: "), error
    assert "run.json: does not parse" in error, error
    assert data["config"]["frame"] == {}


def test_w15_an_admitted_by_that_is_no_path_segment_names_no_run(tmp_path):
    code, data, err = _one(w15, tmp_path)
    assert code == 0, (data, err)
    assert _fix_stories(data) == []


def test_w16_a_settled_blocking_decision_is_not_named(tmp_path):
    code, data, err = _one(w16, tmp_path)
    assert code == 0, (data, err)
    blocked = _unit(data, FIX)["blocked"]
    assert blocked["decision"] == f"blocked.{FIX}" and blocked["open"] is False, blocked
    assert _fix_stories(data) == [{"id": FIX, "decision": ""}]


def test_w17_an_adoption_conflict_has_no_decision(tmp_path):
    code, data, err = _one(w17, tmp_path)
    assert code == 0, (data, err)
    assert _unit(data, FIX)["blocked"] == {"kind": "conflict", "decision": "", "open": True}
    assert _fix_stories(data) == [{"id": FIX, "decision": ""}]


def test_w18_a_run_record_that_fails_its_schema_is_read_as_the_base_reads_it(tmp_path):
    code, data, err = _one(w18, tmp_path)
    assert code == 0, (data, err)
    assert _fix_stories(data) == [{"id": FIX, "decision": f"blocked.{FIX}"}]


def test_w19_an_empty_subject_or_an_empty_admitted_by_is_not_listed(tmp_path):
    code, data, err = _one(w19, tmp_path)
    assert code == 0, (data, err)
    assert _fix_stories(data) == []


# ------------------------------------------------------------- the bound ---

WORLDS = {
    "W1": w1, "W2": w2, "W3a": w3a, "W3b": w3b, "W4": w4, "W5": w5, "W5b": w5b,
    "W5c": w5c, "W6": w6, "W7": w7, "W7d": w7d, "W8": w8, "W9": w9, "W10": w10, "W11": w11,
    "W12": w12, "W13": w13, "W14": w14, "W15": w15, "W16": w16, "W17": w17,
    "W18": w18, "W19": w19,
}

#: The worlds built afresh for the base's ask. In W14 the base's own first
#: answer differs from its later ones in the same project (measured on
#: 5c0c382c, 2026-12-05: the first ``next`` names the run lock its faulted
#: run held, the later ones the decision), so the base's ask is played on
#: the same world built again at the same path; the commit ids of the two
#: builds are made level there too.
FRESH = frozenset({"W14"})

_RUN = re.compile(r"r-\d{8}-\d{4}-[0-9a-z-]+")
_STAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
_SHA = re.compile(r"\b[0-9a-f]{40}\b")


def _base_frame_config(ctx) -> dict:
    """The base's frame_config (5c0c382c), word for word."""
    from vsdd.hub import split_subject

    wave_id, repo = split_subject(str(ctx.subject or ""))
    return {"wave": wave_id, "repo": repo}


def _level(data, *, drop: bool, shas: bool = False) -> str:
    copy = json.loads(json.dumps(data))
    frame = (copy.get("config") or {}).get("frame")
    if drop and isinstance(frame, dict):
        frame.pop("fix_stories", None)
    text = json.dumps(copy, sort_keys=True, indent=1, ensure_ascii=False)
    text = _STAMP.sub("STAMP", _RUN.sub("r-RUN", text))
    return _SHA.sub("SHA", text) if shas else text


@pytest.mark.parametrize("name", sorted(WORLDS))
def test_the_rest_is_the_bases(tmp_path, monkeypatch, name):
    """Every other key of the answer, and the exit, as on the base."""
    import shutil

    import vsdd.state.surveys.wave as wave_survey

    place = tmp_path / "world"
    pairs = []
    if name in FRESH:
        built = [(label, ask()) for label, ask in WORLDS[name](place)]
        shutil.rmtree(place)
        with monkeypatch.context() as patched:
            patched.setattr(wave_survey, "frame_config", _base_frame_config)
            base = [(label, ask()) for label, ask in WORLDS[name](place)]
        pairs = [(label, one, other) for (label, one), (_, other) in zip(built, base)]
    else:
        for label, ask in WORLDS[name](place):
            one = ask()
            with monkeypatch.context() as patched:
                patched.setattr(wave_survey, "frame_config", _base_frame_config)
                other = ask()
            pairs.append((label, one, other))
    assert pairs, name
    for label, built, base in pairs:
        assert built[0] == base[0], (label, built[0], base[0], built[2], base[2])
        shas = name in FRESH
        assert _level(base[1], drop=False, shas=shas) == _level(built[1], drop=True, shas=shas), label
        frame = (base[1].get("config") or {}).get("frame") or {}
        assert "fix_stories" not in frame, (label, frame)
