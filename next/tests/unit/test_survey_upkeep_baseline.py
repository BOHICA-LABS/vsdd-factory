"""The baseline's late measurements (plan widen/wave-3/survey-upkeep.md
3.2, D6, D7; P3REQ-04 part 2, S4B-survey-2-1 part 2; the bl tests)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from . import survey_upkeep_project as sup
from .delivery_fixtures import CYCLE, STORY

from vsdd.state.cycles import closure_update


def _survey_ctx(root, workflow="feature"):
    """A minimal ctx for the row: the frame machine's fields, no run."""
    from vsdd.state.surveys import FRAMES

    ctx = type("Ctx", (), {})()
    ctx.root = root
    ctx.frame = FRAMES[workflow]
    ctx.cycle = CYCLE
    ctx.subject = ""
    ctx.run_id = ""
    ctx.inv = None
    ctx.errors = []
    ctx.hold = []
    ctx.output = {"ok": False, "config": {"notes": []}}
    ctx.measured = {}
    return ctx


def _cycle_takes_ingest(root) -> None:
    """The open cycle's baseline is the ingest record (D6: a locked frame
    whose cycle names a baseline)."""
    from vsdd.state.cycles import cycle_read, cycle_write

    record = cycle_read(root, CYCLE)
    record["baseline"] = "ingest"
    cycle_write(root, record)


def _baseline_record(root, name="ingest", head=None):
    from vsdd.gates.baseline import create

    return create(root, name, head=head or sup.sb.head_of(root))


def test_take_runs_the_unset_parts(tmp_path, monkeypatch):
    """D6: a ``none`` part whose command is now set is taken at the record's
    head — the record's head, an earlier commit than the survey's — through
    the job layer, one take for every wanted part; a part whose command
    stays unset is not taken (WR-survey-upkeep-10, -15)."""
    root = sup.make(tmp_path)
    head = sup.sb.head_of(root)
    _baseline_record(root, head=head)
    _cycle_takes_ingest(root)
    from tests.unit._repo import set_keys

    (root / "LATE.md").write_text("late\n", encoding="utf-8")
    from vsdd.state.gitrun import git

    git(root, "add", "LATE.md")
    git(root, "commit", "-q", "-m", "a commit after the record")
    assert sup.sb.head_of(root) != head
    set_keys(root, "commands", test="uv run pytest -q", lint="")
    seen = {}

    def fake_take_job(project, name, commit, *, wait=None, retry="", session_id=None):
        seen.setdefault("calls", []).append((project, name, commit, wait))
        return {"ok": True, "state": "done"}

    from vsdd.gates import baseline as bl

    monkeypatch.setattr(bl, "take_job", fake_take_job)
    from vsdd.state.surveys.row_baseline import baseline_take

    baseline_take(_survey_ctx(root))
    assert len(seen["calls"]) == 1  # one take, not one a part
    assert seen["calls"][0][1] == "ingest" and seen["calls"][0][2] == head


def test_take_pending_answers_path_d(tmp_path, monkeypatch):
    """A take that has not answered: the row answers the bare path-D
    object, the pending keys alone — nothing of the survey's own output
    survives the replace (WR-survey-upkeep-C1-1)."""
    root = sup.make(tmp_path)
    _baseline_record(root)
    _cycle_takes_ingest(root)
    from tests.unit._repo import set_keys

    set_keys(root, "commands", test="uv run pytest -q")
    from vsdd.gates import baseline as bl

    monkeypatch.setattr(bl, "take_job", lambda *a, **k: {"ok": True, "state": "pending"})
    from vsdd.state.surveys import Stop
    from vsdd.state.surveys.row_baseline import baseline_take

    ctx = _survey_ctx(root)
    ctx.output["run_id"] = "r-pending"
    with pytest.raises(Stop) as pending:
        baseline_take(ctx)
    assert pending.value.code == 0
    assert set(ctx.output) == {"ok", "state", "retry"}, ctx.output
    assert ctx.output["ok"] is True and ctx.output["state"] == "pending"


def test_take_pending_through_a_real_survey(tmp_path, monkeypatch):
    """C1-1 through the dispatcher: a real ``survey story`` whose take is
    patched to pending answers exactly ``{ok, state, retry}`` — no run id
    rides on the path-D answer (WR-survey-upkeep-C1-1)."""
    root = sup.make(tmp_path)
    _baseline_record(root)
    _cycle_takes_ingest(root)
    from tests.unit._repo import set_keys

    set_keys(root, "commands", test="uv run pytest -q")
    from vsdd.gates import baseline as bl

    monkeypatch.setattr(bl, "take_job", lambda *a, **k: {"ok": True, "state": "pending"})
    key = sup.spp.caller_key(root)
    code, out, err = sup.vsdd(root, "survey", "story", "--subject", STORY,
                              "--json", key=key)
    assert code == 0, out or err
    data = json.loads(out)
    assert set(data) == {"ok", "state", "retry"}, data
    assert data["ok"] is True and data["state"] == "pending"


def test_take_faults_are_noted(tmp_path, monkeypatch):
    """5.1: a record that cannot serve is a line in ``config.notes`` — the
    fault the read raises, through the record's own stored object
    (WR-survey-upkeep-11: the fault is one ``BL.read`` raises)."""
    root = sup.make(tmp_path)
    _cycle_takes_ingest(root)
    from vsdd.state.cycles import closure_update

    closure_update(root, "_standing", "ingest", "", lambda record: record.update(
        {"baseline": {"parts": "junk"}}))
    from vsdd.state.surveys.row_baseline import baseline_take

    ctx = _survey_ctx(root)
    baseline_take(ctx)
    assert any("baseline" in note for note in ctx.output["config"]["notes"]), ctx.output


def test_contracts_renew_the_record(tmp_path, monkeypatch):
    """D7: at an ingest close whose recovered contract ids differ from the
    record's, the record is recreated with them (``replace=True``) and the
    parts read ``none`` again for D6 to take. The fixture's specification
    approval is settled to ``revise`` first: an approved specification
    refuses the renewal (the next test)."""
    root = sup.make(tmp_path)
    head = sup.sb.head_of(root)
    from vsdd.gates.baseline import create, read

    create(root, "ingest", head=head, contracts=["C-1"])
    from .survey_plan_project import revise_spec

    revise_spec(root, cycle=CYCLE)  # the fixture's approved spec@c-1
    from types import SimpleNamespace

    from vsdd.state import catalogue

    monkeypatch.setattr(
        catalogue, "entries",
        lambda root, kind, ctx=None: [SimpleNamespace(id="BC-1.00.002")])
    from vsdd.state.surveys.row_baseline import baseline_contracts

    ctx = _survey_ctx(root, workflow="ingest")
    baseline_contracts(ctx)
    record = read(root, "ingest")
    assert "BC-1.00.002" in record.contracts
    assert not ctx.errors


def test_contracts_skip_other_frames_and_equal_ids(tmp_path):
    """The row is the ingest close's own; equal ids renew nothing."""
    root = sup.make(tmp_path)
    head = sup.sb.head_of(root)
    from vsdd.gates.baseline import create

    create(root, "ingest", head=head, contracts=[])
    from vsdd.state.surveys.row_baseline import baseline_contracts

    feature_ctx = _survey_ctx(root, workflow="feature")
    baseline_contracts(feature_ctx)
    assert feature_ctx.errors == []


def test_red_at_through_a_passing_measurement(tmp_path, monkeypatch):
    """S4B-survey-2-1 part 2: a story whose red stage stands at an earlier
    commit has that commit measured; red that passes there restores the
    ladder, and the position is not ``unrestorable``."""
    from . import story_progress, story_ready
    from vsdd.state import remeasure

    root = story_ready.make_project(tmp_path, story=STORY, cycle=CYCLE)
    run_id = json.loads(story_ready.run_vsdd(
        root, "survey", "story", "--subject", STORY, "--json",
        environ={"HOME": str(tmp_path.parent), "VSDD_CALLER":
                 story_ready.write_caller(root)})[1])["run_id"]
    earlier = story_progress.head(root)
    closure_update(root, CYCLE, "story", STORY, lambda record: record.update(
        {"stages": {"tests": {"state": "done", "sha": earlier},
                    "implement": {"state": "done", "sha": earlier}}}))
    story_progress.commit(root, {"notes/one.txt": "one"}, "a later commit")
    seen = {}

    def red(root_, subject, run, *, wait=None, retry="", at=""):
        seen["at"] = at
        story_progress.evidence(root, "red")
        return {"ok": True, "passed": True, "state": "done"}

    story_progress.fake_gate(monkeypatch, red=red)
    result = remeasure.settle(root, cycle=CYCLE, story=STORY, run=run_id, wait=10)
    assert seen["at"] == earlier
    assert result["state"] == "ok"


def test_contracts_equal_ids_call_no_create(tmp_path, monkeypatch):
    """D7: equal contract ids renew nothing — ``BL.create`` is not called
    (WR-survey-upkeep-11: the equal-ids guard)."""
    root = sup.make(tmp_path)
    head = sup.sb.head_of(root)
    from vsdd.gates.baseline import create

    create(root, "ingest", head=head, contracts=["BC-1.00.002"])
    from types import SimpleNamespace

    from vsdd.state import catalogue

    monkeypatch.setattr(
        catalogue, "entries",
        lambda root, kind, ctx=None: [SimpleNamespace(id="BC-1.00.002")])
    from vsdd.gates import baseline as bl

    def refused(*_a, **_k):
        raise AssertionError("BL.create ran over equal contract ids")

    monkeypatch.setattr(bl, "create", refused)
    from vsdd.state.surveys.row_baseline import baseline_contracts

    ctx = _survey_ctx(root, workflow="ingest")
    baseline_contracts(ctx)
    assert ctx.errors == []


def test_contracts_renewal_survives_a_refusal(tmp_path, monkeypatch):
    """WR-survey-upkeep-5: the renewal is one write — with the
    specification approved, ``BL.create`` refuses ``baseline_approved``
    loudly in ``ctx.errors``, and the stored record stands (a kill inside
    the renewal lost nothing, the closure's baseline key untouched)."""
    root = sup.make(tmp_path)
    head = sup.sb.head_of(root)
    from vsdd.gates.baseline import create, read

    create(root, "ingest", head=head, contracts=["C-1"])
    from types import SimpleNamespace

    from vsdd.state import catalogue

    monkeypatch.setattr(
        catalogue, "entries",
        lambda root, kind, ctx=None: [SimpleNamespace(id="BC-1.00.002")])
    from vsdd.state.surveys.row_baseline import baseline_contracts

    ctx = _survey_ctx(root, workflow="ingest")
    baseline_contracts(ctx)
    assert any("approved" in str(error) for error in ctx.errors), ctx.errors
    record = read(root, "ingest")
    assert "C-1" in record.contracts  # the stored record stands, kill-safe


# ------------- D6 and D7 through the real tool (ORCH-181, its part 3) -------


def _ingest_upto_the_close(tmp_path, name):
    """A real project ingest up to its close: the baseline fixture taken in
    by a real ``survey ingest``, the gate measured passing, the synthesis
    and security records and the review's two converged passes stored —
    the arrangement of the unit's stage test and of the cross test. Returns
    ``(root, run_id, key, head)`` with the close not yet typed."""
    from tests.unit import baseline_project
    from vsdd.gates import gate_ingest as gi
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store

    root = baseline_project.make(tmp_path / name)
    key = sup.spp.caller_key(root)
    code, out, err = sup.spp.vsdd(
        root, "survey", "ingest", "--guidance-uri", "packet", "--wait", "60",
        "--json", key=key, tmp=tmp_path,
    )
    assert code == 0, f"the real survey failed: {out}\n{err}"
    run_id = json.loads(out)["run_id"]

    head = head_sha(root)
    analysis = root / ".factory" / "analysis" / "codebase" / "codebase.md"
    analysis.parent.mkdir(parents=True, exist_ok=True)
    for path in gi.coverage(root, head)["uncited"]:
        with analysis.open("a", encoding="utf-8") as handle:
            handle.write(f"Cites `{path}` on a line of its own.\n")
    measured = gi.measure(root, "ingest", run_id, wait=60)
    assert measured["ok"] is True and measured["passed"] is True, measured["failures"]

    store = steps_store.store_step

    def _store(step_name, method, agent, data, summary=""):
        store(root, {"step": {"run": run_id, "workflow": "ingest",
                              "name": step_name, "subject": "",
                              "method": method, "attempt": 1},
                     "status": "done", "summary": summary, "head": head,
                     "artifacts": [], "gates": [], "data": data},
              agent, head)

    _store("synthesis", "ingest-synthesis", "vsdd-factory:codebase-analyzer",
           {}, summary="the recovered shape\nLow confidence: the portal module")
    _store("security", "security-review", "vsdd-factory:security-reviewer",
           {"reviewed_sha": head, "findings": [], "claim_checks": [],
            "coverage": []})
    for pass_ in (1, 2):
        store(root, {"step": {"run": run_id, "workflow": "ingest",
                              "name": f"review-adversary-l1-p{pass_}",
                              "subject": "", "method": "review-specs",
                              "loop": 1, "pass": pass_, "attempt": 1},
                     "status": "done", "summary": "", "head": head,
                     "artifacts": [], "gates": [],
                     "data": {"reviewed_sha": head, "findings": [],
                              "claim_checks": [], "coverage": []}},
              "vsdd-factory:adversary", head)
    return root, run_id, key, head


def _close(root, run_id, key, tmp_path):
    """The real checkpoint: the project ingest's close."""
    code, out, err = sup.spp.vsdd(
        root, "checkpoint", "ingest", "--run", run_id, "--wait", "60",
        "--json", key=key, tmp=tmp_path,
    )
    assert code == 0, f"the real checkpoint failed: {out}\n{err}"
    return json.loads(out)


def test_a_taken_cycle_takes_the_risen_part_through_a_real_survey(tmp_path):
    """D6 through the dispatcher: the ingest's record reads ``format: none``
    (the baseline fixture leaves ``format_check`` unset); the standing
    closure is closed by the real checkpoint, the standing spec decision the
    close opened is settled ``approve`` by the state's own
    ``settle_decision``, and the real ``config set`` command, typed as a
    person types it, sets the two keys; then a real ``vsdd survey feature``
    with a request opens the cycle and the FEATURE survey that opens it
    takes the part: the cycle's record names ``ingest`` by the tool's own
    write, the part's mode has risen from ``none``, and the survey's own
    answer is not the pending object (ORCH-181, its part 3)."""
    root, run_id, key, _head = _ingest_upto_the_close(tmp_path, "d6")
    closed = _close(root, run_id, key, tmp_path)
    assert closed["status"] == "needs_human", closed
    from vsdd.gates.baseline import read
    from vsdd.state.cycles import cycle_read
    from vsdd.state.decisions import settle_decision

    record = read(root, "ingest")
    assert record.parts["format"].mode == "none", record.parts

    # The spec decision the close opened, settled the way the tool settles
    # it (the state function the decide command serves).
    settle_decision(root, "spec@_standing", "approve", [], "", "s-d6")

    # The real command sets the two keys, as a person types them — no
    # test-helper re-dump of factory.toml (widen-survey-upkeep-r3-C1-3).
    for name, value in (
        ("commands.format_check",
         f"{sys_executable()} tools/fake_lint.py build/format.sarif"),
        ("commands.format_report", "sarif:build/format.sarif"),
    ):
        set_code, set_out, set_err = sup.spp.vsdd(
            root, "config", "set", name, value, "--json", tmp=tmp_path)
        assert set_code == 0, f"config set {name} failed: {set_out}\n{set_err}"
        assert json.loads(set_out)["state"] == "set", set_out
    # the sets move no record part: the take rises at the survey
    assert read(root, "ingest").parts["format"].mode == "none", record.parts

    code, out, err = sup.spp.vsdd(
        root, "survey", "feature", "--request-uri",
        sup.spp.encode("adopt the recovered toolchain"), "--wait", "60",
        "--json", key=key, tmp=tmp_path,
    )
    assert code == 0, f"the real feature survey failed: {out}\n{err}"
    answer = json.loads(out)
    # not the pending object {ok, state, retry}: the take answered inside
    # the call and the survey ran to its own answer
    assert set(answer) != {"ok", "state", "retry"}, answer
    assert answer["ok"] is True and answer["cycle"], answer
    feature_cycle = answer["cycle"]
    assert feature_cycle, answer

    cycle = cycle_read(root, feature_cycle)
    assert cycle["baseline"] == "ingest"  # written by the tool, not the test
    risen = read(root, "ingest").parts["format"].mode
    assert risen != "none", (risen, record.parts)


def test_contracts_renew_through_the_real_checkpoint(tmp_path):
    """D7 through the dispatcher: a real ingest close over a project whose
    specs hold two recovered contracts — files of the catalogue's own
    kind, read by the catalogue itself (no patched ``catalogue.entries``).
    The stored record's contracts are those ids, their count 2 and not 0,
    after the close (ORCH-181, its part 3)."""
    root, run_id, key, _head = _ingest_upto_the_close(tmp_path, "d7")
    from vsdd.gates.baseline import read

    assert not read(root, "ingest").contracts  # the survey's record: none yet

    # The recovered contracts land during the run, before the close: two
    # files of the catalogue's contract kind, shaped like the tests'
    # fixture, the frontmatter id matching the path.
    fixture = (Path(__file__).resolve().parent / "fixtures" / "artifacts"
               / "valid_contract.md")
    text = fixture.read_text(encoding="utf-8")
    ids = ("BC-2.03.007", "BC-2.03.008")
    for cid in ids:
        path = root / ".factory" / "specs" / "product" / "contracts" / "2.03" / f"{cid}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text.replace("BC-2.03.007", cid), encoding="utf-8")

    closed = _close(root, run_id, key, tmp_path)
    assert closed["status"] == "needs_human", closed

    record = read(root, "ingest")
    assert set(record.contracts) == set(ids), record.contracts
    assert len(record.contracts) == 2, record.contracts


def sys_executable() -> str:
    import sys

    return sys.executable
