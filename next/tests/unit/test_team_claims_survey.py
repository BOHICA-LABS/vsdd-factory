"""Claims in the frames (plan widen/wave-4/team-claims.md 3.3, 3.4; the
``sv`` row of section 7): the batch's claim state read before the
admission (D2, the P10 promise), a free story listed and not admitted, a
story another clone holds out of the units, the admission's refusal, and
the rows' D3 gates. Team-on paths run through the real ``claims.take`` on
a pair; the real ``survey wave`` run over the whole frame is the
orchestrating session's real story run (rule 3)."""

from __future__ import annotations

import json
import time
import pytest
from pathlib import Path

from tests.unit._team_claims import pair, take, wave_story
from tests.unit.story_progress import CYCLE  # the project's own cycle
from tests.unit._team_repo import set_keys
from tests.unit.survey_build_project import make, plan_waves
from vsdd.state import claims
from vsdd.state.surveys import units as units_module
from vsdd.state.surveys.row_team_claims import starts as _starts

PROJECT_STORY = "S-9.01"


@pytest.fixture(autouse=True)
def _fresh_budget(monkeypatch):
    # T-FRESH's budget is per process; every test is a new one.
    monkeypatch.setattr(claims, "_budget_until", 0.0)


def _mounted(clone):
    """Mount clone B by the real vsdd init, then make sure the join's
    record is there (T-SOLO's join writes it at the mount; whatever the
    init's own path left, the record is what B's syncs read)."""
    from vsdd.cli import dispatch
    import io

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(clone), "init"], stdout=out, stderr=err,
                         stdin_tty=True, environ={"HOME": str(clone)})
    assert code == 0, err.getvalue()
    from vsdd.state.clone import clone_new, clone_read
    from vsdd.state.store import StoreRefused

    if clone_read(clone) is None:
        try:
            clone_new(clone, how="joined", label="clone-b",
                      remote_head="0" * 64)
        except StoreRefused as exc:
            if exc.code != "clone_exists":
                raise


def _run(root, run_id, workflow="story", subject=None):
    """A real run record under the wanted id, since admission requires
    one and the story belongs to the run the claim names."""
    from vsdd.state.runs import run_open, run_path
    from vsdd.state.store import write_record

    record = run_open(root, workflow=workflow, cycle=CYCLE, session="s1",
                      subject=subject or "W-01", stories=[PROJECT_STORY])
    record["id"] = run_id
    write_record(run_path(root, run_id), record, cap=2000, schema="run-record")
    # the admission requires its run to hold the lock
    from vsdd.state.locks import _write_entries, lock_entries
    from vsdd.state.store import now as now_stamp

    entries = [entry for entry in lock_entries(root)
               if entry.get("run") != run_id]
    entries.append({"scope": "repo:develop", "run": run_id,
                    "workflow": workflow, "subject": record["subject"],
                    "session": "s1", "taken": now_stamp(),
                    "seen": now_stamp()})
    _write_entries(root, entries)
    return record


def test_free_story_is_listed_and_not_admitted(tmp_path):
    # D2: a story left free is a unit and is not admitted, so the script
    # starts nothing unclaimed.
    root = make(tmp_path, story=PROJECT_STORY)
    plan_waves(root, {"W-01": [PROJECT_STORY]})
    set_keys(root, "team", enabled=True)
    answer = units_module.admit_units(root, CYCLE, [PROJECT_STORY], "r-1",
                                      wait=0)
    assert [unit["id"] for unit in answer["units"]] == [PROJECT_STORY]
    closure = _closure(root, CYCLE, PROJECT_STORY)
    assert not closure.get("admitted_by"), "the free story's admission waited"


def _closure(root, cycle, story):
    from vsdd.state.cycles import closure_read

    return closure_read(root, cycle, "story", story) or {}


def test_elsewhere_story_leaves_the_units_and_names_its_holder(tmp_path):
    ns = pair(tmp_path)
    _mounted(ns.clone)
    for root in (ns.origin, ns.clone):
        wave_story(root, PROJECT_STORY, wave="W-01", cycle=CYCLE)
        set_keys(root, "team", enabled=True)
        from tests.unit._team_claims import _commit_state

        _commit_state(root, "story file")
    taken = take(ns.origin, [(f"story.{PROJECT_STORY}", CYCLE)],
                        run="r-A", workflow="story", subject=PROJECT_STORY)
    assert taken["ok"] is True, taken
    from vsdd.state.sync import sync as run_sync

    run_sync(ns.clone, "sync")
    # B's admit_units: the story is elsewhere — no unit, no admission, no
    # pending measure
    _run(ns.clone, "r-B")
    answer = units_module.admit_units(ns.clone, CYCLE, [PROJECT_STORY], "r-B",
                                      wait=0)
    assert answer["units"] == []
    assert answer["pending"] == []
    # no note either: the elsewhere story never reaches the admission,
    # whose failure is the note a later read would name (D2, plan 3.3)
    assert answer["notes"] == []
    assert not _closure(ns.clone, CYCLE, PROJECT_STORY).get("admitted_by")
    claim = claims.read(ns.clone, CYCLE, f"story.{PROJECT_STORY}")
    assert claim["holder"]["clone"] != claims.clone_id(ns.clone)


def test_here_story_is_admitted(tmp_path):
    ns = pair(tmp_path)
    wave_story(ns.origin, PROJECT_STORY, wave="W-01", cycle=CYCLE)
    set_keys(ns.origin, "team", enabled=True)
    taken = take(ns.origin, [(f"story.{PROJECT_STORY}", CYCLE)],
                        run="r-A", workflow="story", subject=PROJECT_STORY)
    assert taken["ok"] is True, taken
    _run(ns.origin, "r-A")
    answer = units_module.admit_units(ns.origin, CYCLE, [PROJECT_STORY],
                                      "r-A", wait=0)
    # admitted: a unit, or the re-measure's pending answer for it
    assert ([unit["id"] for unit in answer["units"]] == [PROJECT_STORY]
            or answer["pending"] == [PROJECT_STORY])
    assert _closure(ns.origin, CYCLE, PROJECT_STORY).get("admitted_by")


def test_admission_of_a_story_another_clone_holds_refuses(tmp_path):
    ns = pair(tmp_path)
    _mounted(ns.clone)
    for root in (ns.origin, ns.clone):
        wave_story(root, PROJECT_STORY, wave="W-01", cycle=CYCLE)
        set_keys(root, "team", enabled=True)
        from tests.unit._team_claims import _commit_state

        _commit_state(root, "story file")
    taken = take(ns.origin, [(f"story.{PROJECT_STORY}", CYCLE)],
                        run="r-A", workflow="story", subject=PROJECT_STORY)
    assert taken["ok"] is True, taken
    from vsdd.state.sync import sync as run_sync

    run_sync(ns.clone, "sync")
    from vsdd.state.admission import AdmissionError, admit

    _run(ns.clone, "r-B")
    # the admission requires its run to hold the lock
    from vsdd.state.locks import _write_entries, lock_entries
    from vsdd.state.store import now as now_stamp

    entries = [entry for entry in lock_entries(ns.clone)
               if entry.get("run") != "r-B"]
    entries.append({"scope": "repo:develop", "run": "r-B", "workflow": "story",
                    "subject": PROJECT_STORY, "session": "s2",
                    "taken": now_stamp(), "seen": now_stamp()})
    _write_entries(ns.clone, entries)
    with pytest.raises(AdmissionError) as excinfo:
        admit(ns.clone, cycle=CYCLE, story=PROJECT_STORY, run="r-B",
              admitted_by="plan")
    assert excinfo.value.reason == "claim_held"
    assert "vsdd claim take" in str(excinfo.value)
    # M-HELD names all three ways on (TC-1, finding WR-team-claims-18):
    # wait, ask a release, or take — the WAYS tuple, in its own words
    message = str(excinfo.value).lower()
    for way in claims.WAYS:
        assert way in message, way


def test_the_claim_precedes_the_admission_sv_wave(tmp_path, monkeypatch):
    # P10's promise, held at the admit_units seam: the claim's state is
    # read BEFORE admit runs, so a held story never reaches admission.
    # The order is what is asserted: every state read is stamped with the
    # story's position in the sequence, and the admission's own act is
    # stamped after it.
    events = []
    real_state_of = claims.state_of

    def spying_state_of(root, cycle, story):
        events.append(("state", story))
        return real_state_of(root, cycle, story)

    from vsdd.state import admission

    real_admit = admission.admit

    def spying_admit(*a, **kw):
        events.append(("admit", kw.get("story") or (a[2] if len(a) > 2 else "")))
        return real_admit(*a, **kw)


    ns = pair(tmp_path)
    wave_story(ns.origin, PROJECT_STORY, wave="W-01", cycle=CYCLE)
    set_keys(ns.origin, "team", enabled=True)
    taken = take(ns.origin, [(f"story.{PROJECT_STORY}", CYCLE)],
                        run="r-A", workflow="story", subject=PROJECT_STORY)
    assert taken["ok"] is True, taken
    monkeypatch.setattr(claims, "state_of", spying_state_of)
    monkeypatch.setattr(admission, "admit", spying_admit)
    from vsdd.state.surveys import units as units_mod

    units_mod.admit_units(ns.origin, CYCLE, [PROJECT_STORY], "r-A", wait=0)
    reads = [story for kind, story in events if kind == "state"]
    admits = [story for kind, story in events if kind == "admit"]
    assert PROJECT_STORY in reads
    if admits:
        assert ("state", PROJECT_STORY) in events, events
        assert events.index(("state", PROJECT_STORY)) < events.index(
            ("admit", PROJECT_STORY)), events


def test_sv_adopt_rules_skip_until_survey_upkeep(tmp_path):
    # The launch notes' sv:adopt seam: the adoption's `here` and
    # `elsewhere` rules (wave-4 team-claims plan hunk 7, survey-upkeep.md
    # 3.4's RULES with the one key "none"). vsdd/state/adoption.py is
    # survey-upkeep's file and is not on this tree: the test skips, and
    # holds at the meeting with survey-upkeep.
    try:
        import vsdd.state.adoption as adoption_module
    except ImportError:
        pytest.skip("survey-upkeep's vsdd/state/adoption.py is not on this "
                    "tree; sv:adopt holds at the meeting with survey-upkeep")
        return
    rules = getattr(adoption_module, "RULES", None)
    if rules is None:
        pytest.skip("survey-upkeep's adoption.RULES is not on this tree; "
                    "sv:adopt holds at the meeting with survey-upkeep")
        return
    assert "here" in rules
    assert "elsewhere" in rules


def test_starts_matches_the_scripts_filter():
    # the promise to the Workflows group, spelled once here too
    assert _starts({"position": "ready"}) is True
    assert _starts({"position": "delivered"}) is False
    assert _starts({"position": "ready", "blocked": {"open": True}}) is False
    assert _starts({"position": "ready", "blocked": {"open": False}}) is True


def test_row_gates_return_quietly_off_or_unlocked(tmp_path):
    # D3: team use off, or no lock entry naming the run — the rows return
    # at once.
    from vsdd.state.surveys.row_team_claims import (checkpoint_bind,
                                                    checkpoint_release,
                                                    survey_claim)

    root = make(tmp_path, story=PROJECT_STORY)
    from vsdd.state.surveys import FRAMES

    ctx = _ctx(root)
    _ = FRAMES
    survey_claim(ctx)  # team off: quiet, no error
    checkpoint_bind(ctx)
    checkpoint_release(ctx)
    assert ctx.errors == []


def test_admit_refuses_claim_held_only_for_elsewhere(tmp_path, monkeypatch):
    # finding WR-team-claims-6: a failed sync, the budget and an unpushed
    # commit are no held claim — the take's own error is raised; only a
    # claim another clone holds is `claim_held` with M-HELD.
    from vsdd.state.admission import AdmissionError

    root = make(tmp_path, story=PROJECT_STORY)
    set_keys(root, "team", enabled=True)

    def failing(root, wants, **kw):
        return {"ok": False, "state": "failed", "error": "the sync went dark",
                "remedy": "vsdd sync"}

    monkeypatch.setattr(claims, "take", failing)
    with pytest.raises(AdmissionError) as excinfo:
        claims.admit_claim(root, CYCLE, PROJECT_STORY, "r-1")
    assert excinfo.value.reason != "claim_held"
    assert "the sync went dark" in str(excinfo.value)

    def elsewhere(root, wants, **kw):
        return {"ok": False, "state": "elsewhere", "error": "held elsewhere",
                "remedy": ""}

    monkeypatch.setattr(claims, "take", elsewhere)
    with pytest.raises(AdmissionError) as excinfo:
        claims.admit_claim(root, CYCLE, PROJECT_STORY, "r-1")
    assert excinfo.value.reason == "claim_held"
    assert "vsdd claim take" in str(excinfo.value)


def test_answer_limit_caps_at_n_and_stops_before_a_foreign_unit(
        tmp_path, monkeypatch):
    # finding WR-team-claims-5: the answer row's limit is
    # min(N, the index of the first of the first N starting units that is
    # not here) — the script never starts more than N, and nothing
    # unclaimed.
    class Ctx:
        def __init__(self, root, output):
            self.root = root
            self.cycle = CYCLE
            self.output = output
            self.measured = {}

    from vsdd.state.surveys.row_team_claims import survey_answer

    root = make(tmp_path, story=PROJECT_STORY)
    set_keys(root, "team", enabled=True)
    limits = {"stories_per_run": 5, "agents": 900, "attempts": 40,
              "story_agents": 24}
    units = [
        {"id": "S-9.01", "position": "ready"},
        {"id": "S-9.02", "position": "ready"},
        {"id": "S-9.03", "position": "ready"},
    ]
    output = {"units": units, "limits": dict(limits)}
    ctx = Ctx(root, output)
    survey_answer(ctx)
    # no claim is this clone's: the first starting unit is not here, so
    # the limit answers 0 and the script starts nothing unclaimed
    assert output["limits"]["stories_per_run"] == 0
    # with the first two claims here, the limit answers 2. The claims are
    # written by hand: this project has no remote, and a take's own sync
    # would refuse the push a team-on take owes (T-PUBLISH) — the answer
    # row reads the tree, and the tree is what a take would have left.
    import json

    for scope in ("story.S-9.01", "story.S-9.02"):
        record = claims.build_record(root, scope=scope, cycle=CYCLE, run="r-1",
                                     workflow="wave", subject="W-01")
        path = claims.claim_path(root, CYCLE, scope)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    output = {"units": units, "limits": dict(limits)}
    ctx = Ctx(root, output)
    survey_answer(ctx)
    assert output["limits"]["stories_per_run"] == 2
    # and never more than N, whatever the units list holds
    record = claims.build_record(root, scope="story.S-9.03", cycle=CYCLE,
                                 run="r-1", workflow="wave", subject="W-01")
    path = claims.claim_path(root, CYCLE, "story.S-9.03")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    many = [{"id": f"S-9.{n:02d}", "position": "ready"} for n in (1, 2, 3)]
    many += [{"id": "S-9.04", "position": "ready"} for _ in range(8)]
    output = {"units": many, "limits": {**limits, "stories_per_run": 2}}
    ctx = Ctx(root, output)
    survey_answer(ctx)
    assert output["limits"]["stories_per_run"] == 2


def test_guard_case_two_stays_quiet_with_team_use_off(tmp_path, monkeypatch):
    # finding WR-team-claims-8: the guard's case 2 never fires with team
    # use off — after the switch, with team.enabled false, a bound wave
    # run's writes are this clone's own.
    from vsdd.state.store import StoreRefused

    root = make(tmp_path, story=PROJECT_STORY)
    set_keys(root, "team", enabled=False)
    from vsdd.state.clone import clone_new
    from vsdd.state.store import StoreRefused as SR

    try:
        clone_new(root, how="switched", label="lab", remote_head="0" * 64)
    except SR as exc:
        if exc.code != "clone_exists":
            raise
    monkeypatch.setattr(claims, "bound_run",
                        lambda root: {"run": "r-1", "workflow": "wave",
                                      "subject": "W-01", "stories": (),
                                      "start": "2030-01-01T00:00:00Z"})
    path = root / ".factory" / "cycles" / CYCLE / "units" / "wave.W-01.json"
    claims.guard(path)  # quiet: team use is off
    set_keys(root, "team", enabled=True)
    with pytest.raises(StoreRefused) as excinfo:
        claims.guard(path)
    assert excinfo.value.code == "claim_not_held"


def _ctx(root, run_id="r-1"):
    from vsdd.state.surveys import FRAMES

    return _make_ctx(root, FRAMES["wave"], run_id)


def _make_ctx(root, frame, run_id):
    from vsdd.state.surveys import Ctx

    return Ctx(root=root, frame=frame, cycle=CYCLE, subject="W-01",
               run_id=run_id)


def test_producers_carry_the_schema_shape(tmp_path):
    # finding WR-team-claims-1: every registered survey- and
    # checkpoint-result producer answers an object the schema takes — the
    # empty objects, the checkpoint brief's refusal paths AND its success
    # path, and the real `vsdd survey` and `vsdd checkpoint` answers with
    # team use on and off.

    from vsdd.schema import validate
    from vsdd.cli.dispatch import _PLUGIN_ROOT, empty_of
    from vsdd.state import surveys
    from vsdd.state import survey as survey_module
    from vsdd.state.surveys.brief import open_brief
    from tests.unit.story_ready import make_project

    def problems_of(name, obj):
        from vsdd.state.store import registry as shipped_registry, schema_of

        return validate(obj, schema_of(name), shipped_registry())

    root = make_project(tmp_path / "ready")

    empty_survey = survey_module._empty(
        _inv(Path(root), _PLUGIN_ROOT), "story", "S-9.01", CYCLE)
    assert not problems_of("survey", empty_survey)
    empty_frame = surveys._survey_empty(
        _inv(Path(root), _PLUGIN_ROOT), surveys.FRAMES["wave"], "W-01")
    assert not problems_of("survey", empty_frame)
    assert not problems_of("checkpoint-result", empty_of("checkpoint-result"))

    # the checkpoint brief producer: every refusal path and the success
    # path, each an object the schema takes whole
    empty = _brief_ready(tmp_path / "unbriefed")
    (empty / ".factory" / "specs" / "product" / "brief.md").unlink()
    refusals = [
        open_brief(root),  # a brief decision is already approved here
        open_brief(empty),  # the brief is not readable
    ]
    for built in refusals:
        assert built.get("ok") is False, built
        assert not problems_of("checkpoint-result", built), built
    # the success path: a project with the brief readable and no open
    # cycle, so the decision opens beside the cycle it opens
    fresh = _brief_ready(tmp_path / "fresh")
    success = open_brief(fresh)
    assert success.get("ok") is True, success
    assert not problems_of("checkpoint-result", success), success
    assert success["cycle"], success

    # the real commands: `vsdd checkpoint brief` on both shapes — the
    # unreadable-brief refusal and the success — each object the schema
    # takes whole
    from tests.unit._team_claims import served_pair

    for shape, want_ok in ((root, False), (fresh, True)):
        code, data, err = _real_command(shape, "checkpoint", "brief", "--json")
        assert data.get("ok") is want_ok, (code, err, data)
        assert not problems_of("checkpoint-result", data), data

    solo = make_project(tmp_path / "solo")
    set_keys(solo, "team", enabled=False)
    from tests.unit.story_ready import write_caller

    solo_key = write_caller(solo)
    code, data, err = _real_command(solo, "survey", "story",
                                    "--subject", "S-9.01", "--json",
                                    env={"VSDD_CALLER": solo_key})
    assert code == 0, (code, err, data)
    assert not problems_of("survey", data), data
    assert data["elsewhere"] == [], data  # empty with team use off
    assert data["units"], data  # the story is a unit: nothing was held

    pair_root = make_project(tmp_path / "paired")
    ns = served_pair(tmp_path / "pair", pair_root, caller_writer=write_caller)
    code, data, err = _real_command(
        pair_root, "survey", "story", "--subject", "S-9.01", "--json",
        env={"VSDD_CALLER": ns.key})
    assert code == 0, (code, err, data)
    assert not problems_of("survey", data), data
    claim = claims.read(pair_root, data["cycle"], "story.S-9.01")
    assert claim is not None and claim.get("holder"), (claim, data)


def _brief_ready(tmp_path):
    """A mounted project whose brief is readable and whose brief decision
    is unset: the one project shape on which ``open_brief`` succeeds."""
    import subprocess

    from tests.unit._repo import make_project, set_keys

    root = make_project(tmp_path, remote=False)
    set_keys(root, "commands", test="python -m pytest -q",
             test_report="report.xml")
    set_keys(root, "delivery", mode="local")
    brief = root / ".factory" / "specs" / "product" / "brief.md"
    brief.parent.mkdir(parents=True, exist_ok=True)
    brief.write_text(
        "---\nstatus: draft\ntitle: the brief\n---\n\nThe brief's body.\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "-C", str(root / ".factory"), "add", "-A"],
                   check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(root / ".factory"), "commit", "-qm", "the brief"],
        check=True, capture_output=True,
    )
    return root


def _real_command(root, *args, env=None):
    """One real `bin/vsdd` argv through the dispatcher, JSON out."""
    import io
    import json as _json

    from vsdd.cli import dispatch

    environ = {"HOME": str(root.parent)}
    if env:
        environ.update(env)
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(root), *args], stdout=out, stderr=err,
                         stdin_tty=True, environ=environ)
    raw = out.getvalue()
    return code, (_json.loads(raw) if raw.strip() else {}), err.getvalue()


def _inv(root, plugin_root):
    """The dispatcher's real Invocation for a producer test: only ``root``
    and ``plugin_root`` are read by the empty-object builders."""
    from vsdd.cli.dispatch import Invocation

    return Invocation(
        words=("survey",), argv=("survey", "story"), start=Path(root),
        root=Path(root), json=False, wait=None, caller_key=None,
        stdin_tty=False, plugin_root=Path(plugin_root), environ={},
    )


# --------------------------------------------------- the real entry point ---
#
# Rows 1 to 4, 6 and 8 of the plan's 1.4 through the real dispatcher: the
# surveys run on a served pair of story-ready projects, each with the one
# maker's caller marker (finding WR-team-claims-4).


def _served(tmp_path, name="pair"):
    """The story-ready pair: A mounted by its builder, B joined by the
    real init, one bare repository carrying the state branch."""
    from tests.unit._team_claims import served_pair
    from tests.unit.story_ready import write_caller

    root = make(tmp_path / "origin")
    ns = served_pair(tmp_path / name, root, caller_writer=write_caller)
    return ns


def _survey(ns, *args, root=None):
    """One real `vsdd survey ...` on the pair, with the caller marker."""
    code, data, err = _real_command(root or ns.origin, *args,
                                    env={"VSDD_CALLER": ns.key})
    return code, data, err


def _claims_on_bare(ns) -> list[str]:
    import subprocess

    out = subprocess.run(
        ["git", "-C", str(ns.bare), "ls-tree", "-r", "--name-only",
         "factory-artifacts"],
        capture_output=True, text=True, check=True).stdout
    return sorted(line for line in out.splitlines() if "/claims/" in line)


def test_sv_story_the_claim_reaches_the_remote(tmp_path):
    # row 1: A's survey story takes the claim and the remote holds it; B
    # sees it after its sync (finding WR-team-claims-4, sv:story).
    ns = _served(tmp_path)
    code, data, err = _survey(ns, "survey", "story", "--subject", "S-9.01",
                              "--json")
    assert code == 0, (code, err, data)
    remote_claims = _claims_on_bare(ns)
    assert any("story.S-9.01" in path for path in remote_claims), remote_claims
    # B's sync carries the claim in; it names A's clone, not B's
    from vsdd.state.sync import sync as run_sync

    answer = run_sync(ns.clone, "sync")
    assert answer["ok"] is True, answer["error"]
    claim = claims.read(ns.clone, CYCLE, "story.S-9.01")
    assert claim is not None, "B never saw the claim"
    assert claim["holder"]["clone"] != claims.clone_id(ns.clone), claim


def test_sv_wave_claims_the_batch_and_lists_elsewhere(tmp_path):
    # rows 2 and 4 (sv:wave, sv:elsewhere, sv:admit): the wave survey
    # takes the cycle claim, the batch's free stories are claimed, the
    # story another clone holds is in elsewhere with its holder, and the
    # story the run claims is admitted by the survey's admission.
    import subprocess

    ns = _served(tmp_path)
    # the wave holds both stories on both clones' mounts, under the wave
    # id the survey names
    plan_waves(ns.origin, {"W-01": ["S-9.01", "S-9.02"]})
    plan_waves(ns.clone, {"W-01": ["S-9.01", "S-9.02"]})
    wave_story(ns.origin, "S-9.02", cycle=CYCLE)
    wave_story(ns.clone, "S-9.02", cycle=CYCLE)
    for root in (ns.origin, ns.clone):
        subprocess.run(["git", "-C", str(root / ".factory"), "add", "-A"],
                       check=True, capture_output=True)
        subprocess.run(
            ["git", "-C", str(root / ".factory"), "commit", "-qm", "wave 2"],
            check=False, capture_output=True)
    # B holds the second story's claim first
    taken = take(ns.clone, [(f"story.{PROJECT_STORY}", CYCLE)],
                        run="r-B", workflow="story", subject=PROJECT_STORY)
    assert taken["ok"] is True, taken
    from vsdd.state.sync import sync as run_sync

    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, answer["error"]

    code, data, err = _survey(ns, "survey", "wave", "--subject", "W-01",
                              "--json")
    assert code == 0, (code, err, data)
    listed = {entry["story"]: entry["holder"] for entry in data["elsewhere"]}
    assert PROJECT_STORY in listed, data["elsewhere"]
    assert listed[PROJECT_STORY] == claims.clone_id(ns.clone), listed
    # the batch's claims stand: cycle and the story this clone ran for
    remote_claims = " ".join(_claims_on_bare(ns))
    assert "cycle.json" in remote_claims, remote_claims
    assert "story.S-9.02.json" in remote_claims, remote_claims
    # sv:admit: the claimed story is admitted by the survey's own act
    from vsdd.state.cycles import closure_read

    closure = closure_read(ns.origin, CYCLE, "story", "S-9.02") or {}
    assert closure.get("admitted_by"), closure


def test_sv_reenter_the_checkpoint_releases_and_the_survey_reenters(tmp_path):
    # row 3 (sv:reenter): the checkpoint of the run releases what it may
    # (the release row's own test is r:checkpoint), and the survey enters
    # again with the new run.
    ns = _served(tmp_path)
    code, data, err = _survey(ns, "survey", "story", "--subject", "S-9.01",
                              "--json")
    assert code == 0, (code, err, data)
    run_id = data["run_id"]
    claim = claims.read(ns.origin, CYCLE, "story.S-9.01")
    assert claim is not None and claim.get("run") == run_id, claim
    code, data, err = _survey(ns, "checkpoint", "story", "--run", run_id,
                              "--subject", "S-9.01", "--json")
    assert code == 0, (code, err, data)
    from vsdd.state.sync import sync as run_sync

    assert run_sync(ns.origin, "sync")["ok"] is True
    released = claims.read(ns.origin, CYCLE, "story.S-9.01")
    assert released is None, "the checkpoint left the run's claim standing"
    # the survey again, with the new run the second opening brings
    claims._budget_until = 0.0
    code, data, err = _survey(ns, "survey", "story", "--subject", "S-9.01",
                              "--json")
    assert code == 0, (code, err, data)
    again = claims.read(ns.origin, CYCLE, "story.S-9.01")
    assert again is not None, "the re-entering survey took no claim"
    assert again.get("run") != run_id, (again, run_id)


def test_sv_refused_a_held_scope_ends_the_survey_exit_one(tmp_path):
    # row 8 (sv:refused): B surveys the story A holds — exit 1, the
    # refusal names the holder and every way on (finding WR-team-claims-4;
    # break tc-sv-refused-quiet ends the survey quietly instead).
    from tests.unit._team_claims import caller

    ns = _served(tmp_path)
    taken = take(ns.origin, [("story." + PROJECT_STORY, CYCLE)],
                        run="r-A", workflow="story", subject=PROJECT_STORY)
    assert taken["ok"] is True, taken
    from vsdd.state.sync import sync as run_sync

    assert run_sync(ns.clone, "sync")["ok"] is True
    code, data, err = _real_command(
        ns.clone, "survey", "story", "--subject", PROJECT_STORY, "--json",
        env={"VSDD_CALLER": caller(ns.clone, session="sess-team-claims-b")})
    text = err + json_text(data)
    assert code == 1, (code, text)
    assert "held" in text.lower(), text
    for way in claims.WAYS:
        assert way.lower() in text.lower(), (way, text)


def test_sv_spent_take_budget_refusal_carries_the_remedy(tmp_path, monkeypatch):
    # T-FRESH, the spent take budget (ORCH-824's survey half, ORCH-1112):
    # the claim row joins the take's remedy to its error, as
    # claims.admit_claim and gates/feature_route.py do, so the exit-1
    # refusal carries the next step and not the bare error (the round's
    # break row drops the join again).
    import subprocess

    ns = _served(tmp_path)
    plan_waves(ns.origin, {"W-01": [PROJECT_STORY]})
    plan_waves(ns.clone, {"W-01": [PROJECT_STORY]})
    for root in (ns.origin, ns.clone):
        subprocess.run(["git", "-C", str(root / ".factory"), "add", "-A"],
                       check=True, capture_output=True)
        subprocess.run(
            ["git", "-C", str(root / ".factory"), "commit", "-qm", "wave"],
            check=False, capture_output=True)
    # The take's own budget is spent the moment the claim row takes: the
    # opening sync (T-FRESH) keeps the sync budget of a foreground command
    # and is not touched by this.
    monkeypatch.setattr(claims, "_budget_until", time.monotonic() - 1.0)
    code, data, err = _survey(ns, "survey", "wave", "--subject", "W-01",
                              "--json")
    text = err + json_text(data)
    assert code == 1, (code, text)
    assert "the take budget of 30 s is spent" in text, text
    assert data["error"].endswith(claims.SPENT_BUDGET_REMEDY), data["error"]


def test_sv_a_take_sync_unlisted_by_the_remedy_table_names_the_error_once(
        tmp_path, monkeypatch):
    # co-final-product-201-C2-1: the take's own sync answers with a state
    # the sync's remedy table does not list, so state/sync.py::remedy
    # falls back to the error itself; the claim row joins a remedy only
    # when it does not already stand in the error, so the survey says the
    # error once and not as 'E — E'. Through the real dispatcher on the
    # served pair, with the take's first sync answering (the opening sync
    # and every other mode go to the real sync).
    import subprocess

    ns = _served(tmp_path)
    plan_waves(ns.origin, {"W-01": [PROJECT_STORY]})
    plan_waves(ns.clone, {"W-01": [PROJECT_STORY]})
    for root in (ns.origin, ns.clone):
        subprocess.run(["git", "-C", str(root / ".factory"), "add", "-A"],
                       check=True, capture_output=True)
        subprocess.run(
            ["git", "-C", str(root / ".factory"), "commit", "-qm", "wave"],
            check=False, capture_output=True)
    from vsdd.state import sync as sync_module

    real_sync = sync_module.sync
    error = "the play's claim sync answered failed"

    def falling_back(root, mode, **kw):
        if mode == "claim":
            out = sync_module._result("failed", error=error)
            out["remedy"] = sync_module.remedy(out)
            return out
        return real_sync(root, mode, **kw)

    monkeypatch.setattr(sync_module, "sync", falling_back)
    code, data, err = _survey(ns, "survey", "wave", "--subject", "W-01",
                              "--json")
    text = err + json_text(data)
    assert code == 1, (code, text)
    assert data["error"] == error, data["error"]
    assert data["error"].count(error) == 1, data["error"]


def test_sv_a_listed_take_sync_keeps_its_next_step(tmp_path, monkeypatch):
    # co-final-product-201-C2-1, the kept half: a state the remedy table
    # lists joins the sync's own next step, once — the true next step the
    # plain error alone drops. Unreachable answers 'E — vsdd sync'.
    import subprocess

    ns = _served(tmp_path)
    plan_waves(ns.origin, {"W-01": [PROJECT_STORY]})
    plan_waves(ns.clone, {"W-01": [PROJECT_STORY]})
    for root in (ns.origin, ns.clone):
        subprocess.run(["git", "-C", str(root / ".factory"), "add", "-A"],
                       check=True, capture_output=True)
        subprocess.run(
            ["git", "-C", str(root / ".factory"), "commit", "-qm", "wave"],
            check=False, capture_output=True)
    from vsdd.state import sync as sync_module

    real_sync = sync_module.sync
    error = "the play's claim sync answered unreachable"

    def unreachable(root, mode, **kw):
        if mode == "claim":
            out = sync_module._result("unreachable", error=error)
            out["remedy"] = sync_module.remedy(out)
            return out
        return real_sync(root, mode, **kw)

    monkeypatch.setattr(sync_module, "sync", unreachable)
    code, data, err = _survey(ns, "survey", "wave", "--subject", "W-01",
                              "--json")
    text = err + json_text(data)
    assert code == 1, (code, text)
    assert data["error"] == error + " — vsdd sync", data["error"]
    assert data["error"].count("vsdd sync") == 1, data["error"]


def test_sv_not_held_an_unreadable_claim_ends_the_survey(tmp_path):
    # row 8 (sv:not_held): the story's claim file does not read — held by
    # somebody else, the survey refuses with exit 1 (5.4 (1)).
    ns = _served(tmp_path)
    path = ns.origin / ".factory" / "cycles" / CYCLE / "claims" / \
        "story.S-9.01.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{ not json", encoding="utf-8")
    code, data, err = _survey(ns, "survey", "story", "--subject", "S-9.01",
                              "--json")
    text = err + json_text(data)
    assert code == 1, (code, text)
    assert "unreadable" in text.lower() or "cannot be read" in text.lower(), text


def test_sv_off_team_off_claims_nothing(tmp_path):
    # row 7 (sv:off): with team use off the survey runs as a solo run —
    # elsewhere is empty, nothing is claimed anywhere, and the story is a
    # unit just the same.
    root = make(tmp_path / "solo")
    set_keys(root, "team", enabled=False)
    from tests.unit.story_ready import write_caller

    code, data, err = _real_command(
        root, "survey", "story", "--subject", "S-9.01", "--json",
        env={"VSDD_CALLER": write_caller(root)})
    assert code == 0, (code, err, data)
    assert data["elsewhere"] == [], data
    assert [unit["id"] for unit in data["units"]] == ["S-9.01"], data
    from vsdd.state.claims import claims_all

    assert claims_all(root) == [], claims_all(root)


def test_sv_adopt_whole_against_survey_upkeep(tmp_path):
    # survey-upkeep 3.4, whole: the claim's state is a fact of the
    # adoption — RULES with the one key "none", decide(claim, facts) ->
    # Verdict(action, reason), and AdoptionError("claim_not_built") for a
    # claim that is no key. Skips until vsdd/state/adoption.py (that
    # unit's file) is on this tree, and holds at the meeting.
    try:
        from vsdd.state import adoption as adoption_module
    except ImportError:
        pytest.skip("survey-upkeep's vsdd/state/adoption.py is not on this "
                    "tree; sv:adopt holds at the meeting with survey-upkeep")
        return
    rules = getattr(adoption_module, "RULES", None)
    decide = getattr(adoption_module, "decide", None)
    error = getattr(adoption_module, "AdoptionError", None)
    verdict = getattr(adoption_module, "Verdict", None)
    if not (rules and decide and error and verdict):
        pytest.skip("survey-upkeep's adoption seams (RULES, decide, Verdict, "
                    "AdoptionError) are not on this tree; the meeting with "
                    "survey-upkeep holds them")
        return
    assert "none" in rules, rules
    assert "here" in rules, rules
    assert "elsewhere" in rules, rules  # one rule, always `none` (hunk 7)


def json_text(data) -> str:
    import json as _json

    if isinstance(data, str):
        return data
    return _json.dumps(data)


def test_the_batch_differential_over_every_unit_case(tmp_path, monkeypatch):
    # finding WR-team-claims-5: the real claim row and the real answer row
    # agree on one batch — the first N of the built units, in cycle_units'
    # order, that are not held elsewhere and start — over every unit case
    # of the consumers' fixture. The stories the script's first
    # runStories() call would start are runStories' filter over the
    # survey's units with the limit the answer row returned, and the run
    # starts nothing unclaimed (breaks tc-batch-no-starts and
    # tc-answer-uncapped hold them).
    import json as _json

    from tests.unit._team_claims import served_pair, wave_story
    from tests.unit.story_ready import write_caller
    from vsdd.state.cycles import closure_update
    from vsdd.state.surveys import Ctx, FRAMES
    from vsdd.state.surveys.row_team_claims import survey_answer, survey_claim

    fixture = json.loads(
        (Path(__file__).resolve().parent / "fixtures" / "team_claims" /
         "batch.json").read_text())
    from vsdd.state.surveys.row_team_claims import the_batch

    for case in fixture["unit_cases"]:
        if case["name"] == "delivered-blocked-free":
            # the delivered and blocked rungs are survey-build's records to
            # fabricate; the row function judges the case's own unit shapes
            solo = make(tmp_path / f"solo-{case['name']}")
            set_keys(solo, "team", enabled=True)
            chosen, _listed = the_batch(
                solo, CYCLE, [str(unit["id"]) for unit in case["units"]],
                case["units"], case["N"])
            assert [story for story, _state in chosen] == case["started"], \
                (case["name"], chosen)
            continue
        held = list(case.get("held") or [])
        free = [str(unit["id"]) for unit in case["units"]]
        all_ids = held + free
        ns = served_pair(tmp_path / f"pair-{case['name']}",
                         make(tmp_path / f"origin-{case['name']}"),
                         caller_writer=write_caller)
        for root in (ns.origin, ns.clone):
            plan_waves(root, {"W-01": all_ids})
            for story in free:
                wave_story(root, story, cycle=CYCLE)
            # the fixture's unit shape is the closure's: position and the
            # blocked mark are what `starts` judges (D2)
            for unit in case["units"]:
                shape = {"position": unit.get("position", "ready")}
                if unit.get("blocked"):
                    shape["blocked"] = unit["blocked"]

                def stamp(record, _shape=dict(shape)):
                    record.update(_shape)

                closure_update(root, CYCLE, "story", unit["id"], stamp)
            subprocess_run(["git", "-C", str(root / ".factory"), "add", "-A"])
            subprocess_run(["git", "-C", str(root / ".factory"),
                            "commit", "-qm", f"wave {case['name']}"])
        for story in held:
            taken = take(ns.origin, [(f"story.{story}", CYCLE)],
                                run="r-A", workflow="story", subject=story)
            assert taken["ok"] is True, (taken, case["name"])
        from vsdd.state.sync import sync as run_sync

        answer = run_sync(ns.clone, "sync")
        assert answer["ok"] is True, answer["error"]

        # B's run, its lock entry, and the real claim row
        from tests.unit._team_claims import _commit_state as commit_state
        from vsdd.state.locks import _write_entries, lock_entries
        from vsdd.state.runs import run_open, run_path
        from vsdd.state.store import now as now_stamp
        from vsdd.state.store import write_record

        record = run_open(ns.clone, workflow="wave", cycle=CYCLE, session="sb",
                          subject="W-01", stories=free)
        record["id"] = "r-Batch"
        write_record(run_path(ns.clone, "r-Batch"), record, cap=2000,
                     schema="run-record")
        entries = [entry for entry in lock_entries(ns.clone)
                   if entry.get("run") != "r-Batch"]
        entries.append({"scope": "repo:develop", "run": "r-Batch",
                        "workflow": "wave", "subject": "W-01",
                        "session": "sb", "taken": now_stamp(),
                        "seen": now_stamp()})
        _write_entries(ns.clone, entries)

        ctx = Ctx(root=ns.clone, frame=FRAMES["wave"], cycle=CYCLE,
                  subject="W-01", run_id="r-Batch")
        limits = {"stories_per_run": case["N"], "agents": 900, "attempts": 2,
                  "story_agents": 24}
        ctx.output = {"units": [_json.loads(_json.dumps(unit))
                                for unit in case["units"]],
                      "limits": dict(limits)}
        survey_claim(ctx)
        survey_answer(ctx)
        started = [unit["id"] for unit in ctx.output["units"]
                   if _starts(unit)][:ctx.output["limits"]["stories_per_run"]]
        assert started == case["started"], (case["name"], started, ctx.output)
        # the run starts nothing unclaimed: every started story's claim is
        # this clone's now
        for story in started:
            claim = claims.read(ns.clone, CYCLE, f"story.{story}")
            assert claim is not None and claim.get("holder"), (case["name"], story)
            assert claim["holder"]["clone"] == claims.clone_id(ns.clone), \
                (case["name"], story, claim)
        # and the batch is exactly the started set: no story outside it was
        # claimed — under a broken batch the delivered and blocked units
        # would carry claims of their own (finding WR-team-claims-5, B14)
        claimed_now = {
            entry["scope"].split(".", 1)[1]
            for entry in claims.claims_all(ns.clone)
            if entry.get("scope", "").startswith("story.") and entry.get("mine")
        }
        assert claimed_now == set(case["started"]), (case["name"], claimed_now)
        # the elsewhere list names the held stories with the other clone
        listed = {entry["story"]: entry["holder"] for entry in
                  ctx.output.get("elsewhere") or []}
        for story in held:
            assert listed.get(story) == claims.clone_id(ns.origin), \
                (case["name"], story, listed)
        commit_state(ns.clone, "batch case settled")  # keep mounts settled


def subprocess_run(argv, **kwargs):
    import subprocess

    return subprocess.run(argv, check=True, capture_output=True, **kwargs)


def test_the_race_loss_joins_elsewhere(tmp_path, monkeypatch):
    # finding WR-team-claims-5, B15: a story the take lost in the race
    # joins `elsewhere` — the answer row writes it with the listed ones,
    # and its unit leaves the batch (break tc-batch-lost-not-joining).
    root = make(tmp_path, story=PROJECT_STORY)
    set_keys(root, "team", enabled=True)

    def losing_take(root, wants, **kw):
        return {
            "ok": True, "state": "held", "held": ["cycle"], "lost": [
                {"scope": "story.S-9.07", "cycle": CYCLE,
                 "holder": {"name": "x", "clone": "another"}},
            ], "error": "", "remedy": "", "commit": "c", "holder": {},
        }

    monkeypatch.setattr(claims, "take", losing_take)

    from vsdd.state.surveys import Ctx as RealCtx, FRAMES

    ctx = RealCtx(root=root, frame=FRAMES["wave"], cycle=CYCLE,
                  subject="W-01", run_id="r-1")
    from vsdd.state.locks import _write_entries
    from vsdd.state.store import now as now_stamp

    _write_entries(root, [{"scope": "repo:develop", "run": "r-1",
                           "workflow": "wave", "subject": "W-01",
                           "session": "s", "taken": now_stamp(),
                           "seen": now_stamp()}])
    ctx.output = {"units": [{"id": PROJECT_STORY, "position": "ready"}],
                  "limits": {"stories_per_run": 2, "agents": 900,
                             "attempts": 2, "story_agents": 24}}
    from vsdd.state.surveys.row_team_claims import survey_answer, survey_claim

    survey_claim(ctx)
    survey_answer(ctx)
    listed = {entry["story"]: entry["holder"] for entry in
              ctx.output.get("elsewhere") or []}
    assert "S-9.07" in listed, ctx.output
    assert listed["S-9.07"] == "another", listed


def test_sv_route_feature_route_claims_spec(tmp_path, monkeypatch):
    # rows 4 and 8 (sv:route; finding WR-team-claims-6): the standard
    # feature route takes the spec claim. When another clone holds it the
    # gate refuses `claim_held` with M-HELD naming the holder; when the
    # take's sync fails the refusal is `claim_not_taken` and carries the
    # take's own remedy (breaks tc-route-no-claim and
    # tc-route-remedy-missing hold it).
    from tests.unit import gate_plan_project as gp
    from tests.unit._team_claims import served_pair
    from tests.unit.story_ready import write_caller
    from vsdd.gates import feature_route as FR

    delta_path = gp.delta_file(tmp_path, intent="enhancement", files_estimate=40,
                               contracts_changed=[], contracts_added=[])

    def measure(root, run_id):
        with gp.modules_installed([("app", ["app/**"], "low")]):
            with gp.surveys_installed():
                return FR.measure(root, "", run_id, delta_file=str(delta_path))

    # the held half, on the pair of planning-gate projects: A holds the
    # spec claim, B's standard route refuses
    from vsdd.state.sync import sync as run_sync

    origin = gp.project(tmp_path / "origin")
    ns = served_pair(tmp_path / "pair", origin, caller_writer=write_caller)
    taken = take(ns.origin, [("spec", claims.STANDING)], run="r-A",
                        workflow="spec")
    assert taken["ok"] is True, taken
    answer = run_sync(ns.clone, "sync")
    assert answer["ok"] is True, answer["error"]
    run_b = gp.feature_run(ns.clone, "standard")
    # the survey's own claim row ran before the gate in life: B holds the
    # run's cycle claim (the guard reads it for the route's writes)
    cycle_taken = take(ns.clone, [("cycle", "c-feat-1")],
                              run=run_b, workflow="feature")
    assert cycle_taken["ok"] is True, cycle_taken
    result = measure(ns.clone, run_b)
    assert result.get("passed") is False, result
    message = " ".join(str(one) for one in result.get("failures", []))
    assert "held on another clone" in message, message
    for way in claims.WAYS:
        assert way.lower() in message.lower(), (way, message)
    assert claims.clone_id(ns.origin) in message, message

    # the failed-sync half: team on, no remote — the take's sync answers
    # `missing`, and the refusal carries the take's own error, the sync's
    # remedy words in it (the take's answer is `claim_not_taken`'s body)
    solo = gp.project(tmp_path / "solo-route")
    set_keys(solo, "team", enabled=True)
    run_solo = gp.feature_run(solo, "standard")
    result = measure(solo, run_solo)
    assert result.get("passed") is False, result
    message = " ".join(str(one) for one in result.get("failures", []))
    assert "held on another clone" not in message, message
    assert "upstream" in message, message
    # the take's own remedy is joined to the message when it has one
    # (break tc-route-remedy-missing drops the join)
    stub = {"ok": False, "state": "failed", "error": "the sync went dark",
            "remedy": "vsdd sync"}
    monkeypatch.setattr(claims, "take", lambda *a, **kw: dict(stub))
    run_stub = gp.feature_run(solo, "standard")
    result = measure(solo, run_stub)
    assert result.get("passed") is False, result
    message = " ".join(str(one) for one in result.get("failures", []))
    assert "the sync went dark — vsdd sync" in message, message


def test_sv_refused_a_held_cycle_claim_ends_the_wave(tmp_path):
    # row 8 (sv:refused), the claim row's own stop: A holds the cycle
    # claim, so B's wave survey cannot take its run's own scope at all —
    # exit 1, M-HELD named, no unit admitted (the admission's story half
    # is sv:refused's other test; the row's Stop is what this one holds,
    # and break tc-sv-refused-quiet ends the survey quietly instead).
    from tests.unit._team_claims import caller, served_pair as _served_pair
    from tests.unit.story_ready import write_caller

    root = make(tmp_path / "origin")
    plan_waves(root, {"W-01": [PROJECT_STORY]})
    from tests.unit._team_claims import _commit_state

    _commit_state(root, "the wave the survey names")
    ns = _served_pair(tmp_path / "pair", root, caller_writer=write_caller)
    taken = take(ns.origin, [("cycle", CYCLE)], run="r-A",
                        workflow="wave", subject="W-01")
    assert taken["ok"] is True, taken
    from vsdd.state.sync import sync as run_sync

    assert run_sync(ns.clone, "sync")["ok"] is True
    code, data, err = _real_command(
        ns.clone, "survey", "wave", "--subject", "W-01", "--json",
        env={"VSDD_CALLER": caller(ns.clone, session="sess-team-claims-c")})
    text = err + json_text(data)
    assert code == 1, (code, text)
    assert "held" in text.lower(), text
    for way in claims.WAYS:
        assert way.lower() in text.lower(), (way, text)
    assert data.get("units", data) == [] or "units" not in data, data


def test_sv_held_refusal_raises_the_take_error_alone(tmp_path):
    # row 8 (sv:refused), the models' whole form (the check of ORCH-1112's
    # fix, co-final-product-201-C1-1): the claim row's held refusal raises
    # the take's own error alone — M-HELD, whose third way already frames
    # the take as a person's ('a person runs:') — so the remedy joined for
    # the busy answers adds nothing here and the take command is named
    # once. Through the real dispatcher, in the held-cycle world above.
    from tests.unit._team_claims import _commit_state, caller
    from tests.unit._team_claims import served_pair as _served_pair
    from tests.unit.story_ready import write_caller

    root = make(tmp_path / "origin")
    plan_waves(root, {"W-01": [PROJECT_STORY]})
    _commit_state(root, "the wave the survey names")
    ns = _served_pair(tmp_path / "pair", root, caller_writer=write_caller)
    taken = take(ns.origin, [("cycle", CYCLE)], run="r-A",
                 workflow="wave", subject="W-01")
    assert taken["ok"] is True, taken
    from vsdd.state.sync import sync as run_sync

    assert run_sync(ns.clone, "sync")["ok"] is True
    code, data, err = _real_command(
        ns.clone, "survey", "wave", "--subject", "W-01", "--json",
        env={"VSDD_CALLER": caller(ns.clone, session="sess-team-claims-d")})
    text = err + json_text(data)
    assert code == 1, (code, text)
    error = data["error"]
    assert error.endswith("a person runs: vsdd claim take cycle --cycle "
                          + CYCLE), error
    assert error.count("vsdd claim take cycle --cycle") == 1, error


def _bare_log_subjects(ns) -> list:
    """The subjects of the bare's state branch, newest first."""
    import subprocess

    out = subprocess.run(
        ["git", "-C", str(ns.bare), "log", "--format=%s", "factory-artifacts"],
        capture_output=True, text=True, check=True).stdout
    return [line for line in out.splitlines() if line]


def test_sv_delivered_story_a_stale_clone_starts_nothing(tmp_path):
    # the clause of the team proof's scenario 6 (ORCH-2348): A checkpoints
    # a delivered story; B, which has not fetched since, surveys and
    # starts nothing for it. On the landed served pair, with the landed
    # builder of a delivered story, the pair's roles as its landed rows
    # hold them: the pair's one caller marker is the origin's, so the
    # clone's story stands delivered by the builder alone and the clone's
    # state is pushed (the sync), and the origin, which has not fetched
    # since, is the stale clone of the clause. Behind the stale clone's
    # survey the remote holds no claim of the story, the answer carries no
    # run id, the surveying clone holds no lock entry, and nothing of the
    # survey beyond its opening was pushed: the remote's log gains no
    # commit `factory: work claims` behind the survey. The survey answers
    # the delivered position — and its checked end's answer keys (the
    # confirmer's co-final-product-464-r2-C1-1): done, the closure's done
    # stages' sorted names, and next, the route the same world answers
    # before the survey.
    from vsdd.state.cycles import closure_update
    from vsdd.state.locks import lock_entries
    from vsdd.state.worktrees import remove_story

    ns = _served(tmp_path)

    def _delivered(record):
        record.setdefault("delivery", {}).update({"merged_sha": "a" * 40})
        record["stages"] = {"deliver": {"state": "done"},
                            "implement": {"state": "done"}}

    closure_update(ns.clone, CYCLE, "story", PROJECT_STORY, _delivered)
    remove_story(ns.clone, PROJECT_STORY)
    from vsdd.state.surveys.steps import route_next
    from vsdd.state.sync import sync as run_sync

    pushed = run_sync(ns.clone, "sync")
    assert pushed["ok"] is True, pushed["error"]
    route_before = route_next(ns.origin)
    work_claims_before = sum(
        1 for subject in _bare_log_subjects(ns) if "work claims" in subject)
    # the stale origin surveys the delivered story
    code, data, err = _survey(ns, "survey", "story", "--subject",
                              PROJECT_STORY, "--json")
    assert code == 1, (code, err, data)
    assert data["ok"] is False, data
    assert data["error"] == (
        f"story {PROJECT_STORY} is delivered: nothing is started for it"
    ), data
    assert data["run_id"] == "", data
    assert [unit["position"] for unit in data["units"]] == ["delivered"], data
    assert data["done"] == ["deliver", "implement"], data
    assert data["next"] == route_before, (data["next"], route_before)
    claims_on_bare = _claims_on_bare(ns)
    assert [path for path in claims_on_bare
            if PROJECT_STORY in path] == [], claims_on_bare
    assert lock_entries(ns.origin) == [], lock_entries(ns.origin)
    work_claims_after = sum(
        1 for subject in _bare_log_subjects(ns) if "work claims" in subject)
    assert work_claims_after == work_claims_before, (
        work_claims_before, work_claims_after, _bare_log_subjects(ns))
