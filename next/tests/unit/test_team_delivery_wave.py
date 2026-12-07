"""The wave on a team (plan widen/wave-6/team-delivery.md 3.6, section 7,
``wv``; T-WAVE in [[table:team-delivery-more-checks]]; P5): the pending answer
names the holder and carries ``metrics.elsewhere`` (B2), ``--settle`` moves
no story another clone holds, and the checkpoint of a run whose story was
taken writes the others and answers ``partial`` (TC-2)."""

from __future__ import annotations

from pathlib import Path

import json
import subprocess

import pytest

from tests.unit import wave_project
from tests.unit.gate_project import STORY

OTHER = "b234567890abcdef"
SHA = "b" * 40


@pytest.fixture(autouse=True)
def _fresh_take_budget(monkeypatch):
    from vsdd.state import claims

    monkeypatch.setattr(claims, "_budget_until", 0.0)


def _case(tmp_path, stories, states=None, deps=None, name="proj"):
    import subprocess

    ns = wave_project.make(tmp_path, stories, deps=deps, name=name)
    from tests.unit import story_ready

    story_ready.write_caller(ns.root)
    wave_project.set_keys(ns.root, "team", enabled=True)
    wave_project.set_keys(ns.root, "delivery", mode="pr", ci="required")
    # The claim's take syncs the team's records and reads this clone's
    # identity from its record: make one, and keep its id.
    from vsdd.state.clone import clone_new, clone_read

    clone_head = subprocess.run(
        ["git", "-C", str(ns.root), "rev-parse", "factory-artifacts"],
        capture_output=True, text=True, check=True).stdout.strip()
    clone_new(ns.root, how="switched", label="wv test", remote_head=clone_head)
    # Stamp the clone's created time by hand, after every run's start: a
    # written-now stamp falls in the same second as a run's start, and
    # _guard_free would refuse the writes of the case, at random by the
    # machine's clock (WR-8).
    import vsdd.state.clone as clone_module

    clone_module.clone_update(ns.root, lambda record: record.update(
        {"created": "2099-01-01T00:00:00Z"}))
    ns.clone_id = str(clone_read(ns.root).get("id", ""))
    # The claim's take syncs the team's records: the state branch needs a
    # remote to push to, the way a clone of one has.
    import subprocess

    bare = Path(tmp_path) / "remote.git"
    subprocess.run(["git", "init", "--bare", "-q", str(bare)], check=True)
    state = "factory-artifacts"
    subprocess.run(["git", "-C", str(ns.root / ".factory"), "remote", "add", "up",
                    str(bare)], check=True)
    subprocess.run(["git", "-C", str(ns.root / ".factory"), "push", "-q", "-u", "up",
                    state], check=True)
    for story, state in (states or {}).items():
        if state == "w":
            from vsdd.state.decisions import BLOCKED_REASONS, decision_open

            decision_open(
                ns.root,
                cycle=ns.cycle,
                kind="blocked",
                packet=f"# blocked {story}\n\nWaiting.\n",
                subject=story,
                reason=BLOCKED_REASONS[0],
            )
    return ns


def _claim_as(other_clone, root, story, cycle, monkeypatch):
    """Take ``story``'s claim as another clone would hold it: the clone
    record's id is the one home of the holder's identity (P5). A claim this
    clone holds is given up first, the way T-RELEASE releases it."""
    import vsdd.state.clone as clone_mod
    from vsdd.state import claims

    real = clone_mod.clone_read

    def other_record(project):
        record = real(project)
        return {**record, "id": other_clone} if record else record

    mine = dict(real(root) or {})
    claim_file = (Path(root) / ".factory" / "cycles" / cycle / "claims"
                  / f"story.{story}.json")
    held = claims.read(root, cycle, f"story.{story}") or {}
    holder = dict(held.get("holder") or {})
    if holder.get("clone", "") and holder.get("clone", "") == mine.get("id", ""):
        claim_file.unlink()
    with monkeypatch.context() as m:
        m.setattr(clone_mod, "clone_read", other_record)
        answer = claims.take(root, [(f"story.{story}", cycle)],
                             run=f"r-{other_clone}", workflow="wave")
    assert answer.get("ok") is True, answer
    # The take's sync carries the patched record into the state commit: the
    # local clone record is put back, so this clone is this clone again.
    mine_id = str(mine.get("id", "")) if mine else ""
    if mine_id:
        clone_mod.clone_update(root, lambda record: record.update(
            {"id": mine_id, "label": mine.get("label", "")}))


def test_pending_names_the_holder_and_carries_elsewhere(tmp_path, monkeypatch):
    """Row 10 (B2, T-WAVE): the gate's ``pending`` answer names each holder
    in the error and lists them in ``metrics.elsewhere``, as the survey's;
    the pending ids stand unchanged."""
    ns = _case(tmp_path, [STORY, "S-9.02"], {STORY: "u", "S-9.02": "u"})
    _claim_as(OTHER, ns.root, STORY, ns.cycle, monkeypatch)
    from vsdd.gates import gate_wave

    result = gate_wave.measure(ns.root, ns.wave, ns.run)
    assert result["ok"] is True and result["passed"] is False
    assert sorted(result["pending"]) == sorted([STORY, "S-9.02"])
    assert "held by" in result["error"], result["error"]
    elsewhere = (result.get("metrics") or {}).get("elsewhere")
    assert elsewhere and elsewhere[0]["story"] == STORY, result.get("metrics")
    assert elsewhere[0]["holder"] == OTHER
    assert "at" in elsewhere[0]


def test_unreadable_claim_is_listed_and_never_moved(tmp_path, monkeypatch):
    """Row 10 (B2, WR-team-delivery-3): a pending story whose claim file
    does not read is a story held elsewhere — ``metrics.elsewhere`` lists it
    with the holder it cannot name, the error names the claim instead of an
    empty holder, and ``--settle`` moves it not at all."""
    ns = _case(tmp_path, [STORY, "S-9.02"], {STORY: "u", "S-9.02": "u"})
    _claim_as(OTHER, ns.root, STORY, ns.cycle, monkeypatch)
    claim_file = (ns.root / ".factory" / "cycles" / ns.cycle / "claims"
                  / f"story.{STORY}.json")
    claim_file.write_text("{not json", encoding="utf-8")
    from vsdd.gates import gate_wave

    result = gate_wave.measure(ns.root, ns.wave, ns.run)
    assert result["ok"] is True and result["passed"] is False
    elsewhere = (result.get("metrics") or {}).get("elsewhere") or []
    entries = [one for one in elsewhere if one["story"] == STORY]
    assert entries, result.get("metrics")
    assert entries[0]["holder"] == "", entries
    assert "held by a claim that does not read" in result["error"], result["error"]
    # --settle moves no story an unreadable claim holds: the stand-in goes
    # on the real schedule module, never a sys.modules replacement (E11)
    moves: list = []

    def move(root, cycle, wave, stories):
        moves.append(list(stories))

    monkeypatch.setattr("vsdd.gates.schedule.move_stories", move)
    moved = gate_wave._settle(ns.root, ns.cycle, ns.wave, True)
    assert STORY not in moved, moved
    assert all(STORY not in one for one in moves), moves


def test_settle_moves_no_story_another_clone_holds(tmp_path, monkeypatch):
    """Row 10 (B1): a waiting story whose dependent is held elsewhere does
    not move with ``--settle``, and the held story never moves either."""
    ns = _case(tmp_path, [STORY, "S-9.02"], deps={"S-9.02": [STORY]})
    _claim_as(OTHER, ns.root, "S-9.02", ns.cycle, monkeypatch)
    from vsdd.state import claims
    from vsdd.state.decisions import BLOCKED_REASONS, decision_open

    answer = claims.take(ns.root, [(f"story.{STORY}", ns.cycle)],
                         run=ns.run, workflow="wave")
    assert answer.get("ok") is True, answer
    # This clone opens the decision of the story it holds; the store
    # refuses a decision write for a story another clone holds (the line's
    # rule, T-PUBLISH), so the held story's decision is opened as the other
    # clone here — the settle reads both decisions.
    decision_open(
        ns.root,
        cycle=ns.cycle,
        kind="blocked",
        packet=f"# blocked {STORY}\n\nWaiting.\n",
        subject=STORY,
        reason=BLOCKED_REASONS[0],
    )
    import vsdd.state.clone as clone_mod

    _real_clone_read = clone_mod.clone_read

    def _other_record(project):
        record = _real_clone_read(project)
        return {**record, "id": OTHER} if record else record

    with monkeypatch.context() as m:
        m.setattr(clone_mod, "clone_read", _other_record)
        decision_open(
            ns.root,
            cycle=ns.cycle,
            kind="blocked",
            packet="# blocked S-9.02\n\nWaiting.\n",
            subject="S-9.02",
            reason=BLOCKED_REASONS[0],
        )
    from vsdd.gates import gate_wave

    moves: list = []

    def move(root, cycle, wave, stories):
        moves.append(list(stories))

    # the stand-in goes on the real schedule module, never a whole-module
    # replacement in sys.modules (E11)
    monkeypatch.setattr("vsdd.gates.schedule.move_stories", move)
    moved = gate_wave._settle(ns.root, ns.cycle, ns.wave, True)
    assert moved == [], moved
    # The counterfactual: with the claim gone, the settle moves the waiting
    # story and its dependent.
    claim = (ns.root / ".factory" / "cycles" / ns.cycle / "claims"
             / "story.S-9.02.json")
    claim.unlink()
    moved = gate_wave._settle(ns.root, ns.cycle, ns.wave, True)
    assert sorted(moved) == sorted([STORY, "S-9.02"]), moved


def test_lost_story_is_not_assessed(tmp_path, monkeypatch):
    """TC-2 (D8, wv:lost): the checkpoint's assessment asks the claim before
    any write; a story another clone holds is assessed not at all, the
    others stand, and the run answers ``partial`` through the row."""
    from vsdd.state import claims
    from vsdd.state.checkpoint import apply_assessment

    ns = _case(tmp_path, [STORY, "S-9.02"])
    # The claim of S-9.02 crosses to the other clone; this clone holds its
    # own story still.
    _claim_as(OTHER, ns.root, "S-9.02", ns.cycle, monkeypatch)
    answer = claims.take(ns.root, [(f"story.{STORY}", ns.cycle)], run=ns.run,
                         workflow="wave")
    assert answer.get("ok") is True, answer
    import vsdd.state.clone as clone_mod

    clone_mod.clone_update(ns.root, lambda record: record.update(
        {"id": ns.clone_id}))
    changed, opened, notes = apply_assessment(ns.root, ns.cycle, "S-9.02", ns.run)
    assert (changed, opened, notes) == (False, None, [])

    # The story this clone holds is assessed as ever: a plain story's
    # assessment opens nothing and answers quietly.
    changed, opened, notes = apply_assessment(ns.root, ns.cycle, STORY, ns.run)
    assert (changed, opened, notes)[0] is False


def test_checkpoint_wave_delivered_done_and_held_partial(tmp_path, monkeypatch):
    """WR-team-delivery-1, wv:lost through the real commands, team on: the
    checkpoint of a one-story wave whose story is delivered and whose claim
    this clone still holds answers ``done`` (WR-team-delivery-20: the real
    command, in the real order); while another clone holds a story of the
    run, the checkpoint answers ``partial`` and ends the run. Once that
    claim is released the real command answers ``partial`` again, as an
    ended run's answer (widen-team-delivery-r1-C1-1): steps.checkpoint_run
    stops on the run's ``ended`` field and answers from the closures
    (_closed_status), measures nothing and runs no row, and the wave's
    closure is open. The held row itself, called directly, keeps the
    checkpoint's own status; exit 0 throughout."""
    from tests.unit import story_progress
    from vsdd.state import claims

    # The done half, a one-story wave: the story delivered, its claim kept
    # held by this clone — a state the held row does not hold a run for.
    ns = _case(tmp_path / "done", [STORY], name="proj")
    answer = claims.take(ns.root, [(f"story.{STORY}", ns.cycle)], run=ns.run,
                         workflow="story")
    assert answer.get("ok") is True, answer
    story_progress.delivery(ns.root, STORY, state="merged", sha=SHA,
                            run=ns.run, merged=True)
    from tests.unit import story_ready

    def _vsdd(root, *words: str) -> tuple[int, dict]:
        code, out, err = story_ready.run_vsdd(
            root, *words, "--json",
            environ={"HOME": str(root.parent),
                     "VSDD_CALLER": story_ready.write_caller(root)})
        return code, (json.loads(out) if out.strip() else {})

    code, answer = _vsdd(ns.root, "checkpoint", "story", "--run", ns.run)
    assert code == 0, answer
    assert answer.get("status") == "done", answer

    # The held half: a wave of two, the second held by the other clone.
    ns = _case(tmp_path / "held", [STORY, "S-9.02"], name="proj")
    answer = claims.take(ns.root, [(f"story.{STORY}", ns.cycle)], run=ns.run,
                         workflow="story")
    assert answer.get("ok") is True, answer
    story_progress.delivery(ns.root, STORY, state="merged", sha=SHA,
                            run=ns.run, merged=True)
    claim_file = (ns.root / ".factory" / "cycles" / ns.cycle / "claims"
                  / f"story.{STORY}.json")
    claim_file.unlink()
    assert claims.state_of(ns.root, ns.cycle, STORY) == "free"

    # The story's own checkpoint settles the story run (its lock) before the
    # wave survey begins; exit 0.
    code, answer = _vsdd(ns.root, "checkpoint", "story", "--run", ns.run)
    assert code == 0, answer

    # A wave run of both stories, the second held by the other clone.
    code, answer = _vsdd(ns.root, "survey", "wave", "--subject", ns.wave)
    assert code == 0, answer
    wave_run = answer.get("run_id", "")
    assert wave_run, answer
    # the second story is delivered by this clone, whose claim holds it,
    # and the claim is then released the way T-RELEASE releases it
    story_progress.delivery(ns.root, "S-9.02", state="merged", sha=SHA,
                            run=wave_run, merged=True)
    claim_file = (ns.root / ".factory" / "cycles" / ns.cycle / "claims"
                  / "story.S-9.02.json")
    claim_file.unlink()
    _claim_as(OTHER, ns.root, "S-9.02", ns.cycle, monkeypatch)
    code, answer = _vsdd(ns.root, "checkpoint", "wave", "--run", wave_run)
    assert code == 0, answer
    assert answer.get("status") == "partial", answer
    # That checkpoint ended the run (checkpoint_release: locks.lock_release
    # ends the run; the run_end after it is the fallback): every later
    # `checkpoint wave --run <wave run>` is an ended run's answer.
    from vsdd.state.cycles import closure_read
    from vsdd.state.runs import run_read

    assert (run_read(ns.root, wave_run) or {}).get("ended"), \
        run_read(ns.root, wave_run)
    # The claim is released and the release is published to the state
    # branch, the way the release's sync publishes it. The real command
    # answers `partial`, error '' (WR-team-delivery-20, measured on b07d25c2
    # on 270dd6d6, 2026-12-05), and the cause is the ended run, not the
    # claim and not the gate (widen-team-delivery-r1-C1-1, traced on
    # 2a8b637e): steps.checkpoint_run reads the run's `ended` field and
    # stops with _closed_status, read from the wave's closure, which is
    # open — so `partial`; it measures nothing and runs no row (the held
    # row among them), and a gate round recorded here would not make it
    # `done`.
    claim_file = (ns.root / ".factory" / "cycles" / ns.cycle / "claims"
                  / "story.S-9.02.json")
    claim_file.unlink()
    subprocess.run(["git", "-C", str(ns.root / ".factory"), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(ns.root / ".factory"), "commit",
                    "-qm", "the claim is released"], check=True)
    subprocess.run(["git", "-C", str(ns.root / ".factory"), "push", "-q", "up",
                    "factory-artifacts"], check=True)
    assert (closure_read(ns.root, ns.cycle, "wave", ns.wave) or {}).get("state") \
        != "closed", closure_read(ns.root, ns.cycle, "wave", ns.wave)
    code, answer = _vsdd(ns.root, "checkpoint", "wave", "--run", wave_run)
    assert code == 0, answer
    assert answer.get("status") == "partial", answer
    assert not answer.get("error"), answer
    # Stated facts of this world, not the cause: both claims of the run read
    # `free`, and no round of `vsdd gate wave` is recorded for the wave.
    from vsdd.gates.gate_wave import review_rounds

    assert [claims.state_of(ns.root, ns.cycle, one) for one in (STORY, "S-9.02")] \
        == ["free", "free"]
    assert review_rounds(ns.root, ns.wave) == []
    # The flip (WR-team-delivery-1): with every claim of the run free, the
    # held row keeps the checkpoint's own status — a delivered story reads
    # `free` after T-RELEASE released it, and does not force `partial` the
    # way the old `TM.lost` answer did.
    from vsdd.state.surveys import Ctx, Frame
    from vsdd.state.surveys.row_team_delivery import checkpoint_held

    frame = Frame(workflow="wave", lock=True, options=(), preconditions=(),
                  gates=(), decision="merge")
    ctx = Ctx(root=ns.root, frame=frame, cycle=ns.cycle, subject=ns.wave,
              run_id=wave_run)
    ctx.run = {"stories": [STORY, "S-9.02"]}
    ctx.output = {"status": "needs_human"}
    checkpoint_held(ctx)
    assert ctx.output["status"] == "needs_human", ctx.output


def test_joint_the_real_surveys_answer_stops_the_wave_script(tmp_path):
    """ORCH-597 part (2), the joint test (the rider's point 1): the real
    ``vsdd survey wave --json`` of the leg's world -- a run of this wave
    admitted a fix story whose blocked decision is open -- handed whole to
    the wave script's scenario harness: no gate is measured, no round is
    recorded, the run answers ``blocked``, and the decision stands in the
    outcome's decisions."""
    from tests.unit.test_fix_wave_frame_fix_stories import (
        FIX,
        _one,
        w1,
    )

    code, data, err = _one(w1, tmp_path)
    assert code == 0, (data, err)
    assert data["config"]["frame"]["fix_stories"] == [
        {"id": FIX, "decision": f"blocked.{FIX}"}], data["config"]

    answer_file = tmp_path / "survey-answer.json"
    answer_file.write_text(json.dumps(data), encoding="utf-8")
    scenario = Path(__file__).resolve().parents[1] / "workflows" / "wave_scenario.mjs"
    driver = "\n".join([
        "import assert from 'node:assert/strict'",
        "import fs from 'node:fs'",
        "import { pathToFileURL } from 'node:url'",
        "const { runWave } = await import(pathToFileURL(process.argv[3]))",
        "const answer = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'))",
        # The real answer of the leg's world, handed whole: the script reads
        # exactly what the survey handed (the rider's point 2).
        "const close = [{ ok: true, error: '', status: 'partial', progress: true,"
        " decisions: [], next: { kind: '' }, sync: null, not_pushed: [],"
        " uncommitted: [] }]",
        "const run = await runWave({ surveyOverride: () => answer, close })",
        "const gateCalls = (run.calls || [])",
        "  .filter((c) => /gate wave/.test(String(c.prompt).split('\\n').pop()))",
        "assert.deepEqual(gateCalls.map((c) => c.label), [], 'the gate was measured: '",
        "  + JSON.stringify(run.result))",
        "assert.equal(run.result.verdicts.length, 0, 'a gate loop ran')",
        "assert.equal(run.result.status, 'blocked', run.result.summary)",
        "const id = answer.config.frame.fix_stories[0].id",
        "assert.match(run.result.summary, new RegExp('the fix story ' + id +"
        " ' waits on blocked\\.'))",
        "assert.ok(run.result.decisions.some((d) => d && d.id === 'blocked.' + id),",
        "  JSON.stringify(run.result.decisions))",
        "console.log('JOINT-OK')",
    ]) + "\n"
    done = subprocess.run(["node", "-", str(answer_file), str(scenario)],
                          input=driver, text=True, capture_output=True,
                          cwd=Path(__file__).resolve().parents[1])
    assert done.returncode == 0, (done.stdout, done.stderr)
    assert "JOINT-OK" in done.stdout, done.stdout
