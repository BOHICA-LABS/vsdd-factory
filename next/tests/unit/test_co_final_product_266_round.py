"""The close-out round of co-final-product-266: ORCH-1363, the remainder
of part (2) of ORCH-660 — the answer of a checkpoint names one next.

The frame machine composes a checkpoint's answer from two readings that do
not know each other: ``status`` and ``decisions`` from what the close
opened, ``next`` from the route. A decision can go stale — or be settled —
between its opening and the route's read, and the answer then says
``needs_human`` beside a ``next`` that is a workflow, with a decision the
route does not name. The rule of this round (ORCH-1363): in
``checkpoint_answer``, when the route answers a workflow and every decision
the close opened reads otherwise than open at that moment, the status is
the workflow's — ``done`` by a close, ``partial`` without one — and the
answer's ``summary`` names each opened decision and how it reads. Where one
opened decision still reads open, or the close opened none, the base's
answer stands byte for byte. A driver reads this answer: no key renamed or
dropped, and ``decisions`` still lists what the close opened.

A test per frame that opens a decision at its close, through the real
survey and the real checkpoint on a project of the landed builders (the
spec close, the plan close, the ingest close, the verify close, the feature
close, the discover close, the multi amendment close); the two boundaries
through the spec frame and the spike frame, whose close opens no decision.

The base's answer was measured red with this file on commit 7c3b2e05
(2026-12-07): the spec close's settled answer read ``needs_human`` with no
``summary`` key. Each break of the table beside this file
(``co_final_product_266_breaks.json``) is measured red on the mark.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from . import survey_plan_project as spp

SESSION = "sess-co-final-product-266"

#: The whole greenfield toolchain the landed close tests stand in (the
#: fixture ``tests/unit/fixtures/packet_sections/toolchain-r3-whole.toml``).
_TOOLCHAIN = Path(__file__).parent / "fixtures" / "packet_sections" / "toolchain-r3-whole.toml"


@pytest.fixture()
def review_ok():
    """The stand-in verdict the unit's convention gives the close
    mechanics (WR-survey-build-4, RS P9 a; ORCH-193): a frame whose project
    holds no review record is held, so the close tests stand the plan, spec,
    ingest and feature review verdict in converged. Its own patch and
    restore of ``vsdd.state.verdicts.verdict``, not the shared
    monkeypatch — a test's ``monkeypatch.undo()`` would undo this patch
    with its own — and with it the facade's flat name
    ``vsdd.state.verdict`` (WR-survey-upkeep-C2-F1)."""
    import vsdd.state
    from vsdd.state import verdicts

    real = verdicts.verdict
    converged = {"outcome": "converged", "reason": "clean", "head": "h0",
                 "blocking": [], "advisory": [], "deferred": [],
                 "dismissed": [], "coverage_missing": []}

    def fake(project, subject, workflow="story", **_waivers):
        # "scenarios" is the specification's second unit (RS P9 b): it keeps
        # the real verdict, so a test's exact stage list holds.
        if workflow in ("plan", "spec", "ingest", "feature") and subject != "scenarios":
            return dict(converged, subject=subject)
        return real(project, subject, workflow=workflow)

    verdicts.verdict = fake
    cached = "verdict" in vars(vsdd.state)
    previous = vars(vsdd.state).get("verdict")
    vsdd.state.verdict = fake
    yield
    verdicts.verdict = real
    if cached:
        vsdd.state.verdict = previous
    else:
        vars(vsdd.state).pop("verdict", None)


def _gate_stub():
    """The gate answer every stubbed gate returns: passed, with the
    estimate metrics the plan gate's close reads."""

    def gate(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": True, "state": "ok", "error": "",
                "metrics": {"estimate": {"stories": 3, "waves": 1,
                                         "agents": 2}}}

    return gate


@pytest.fixture()
def gates_ok(monkeypatch):
    """Every gated stage's gate stood in passing for the whole test: the
    close measures its frame's gates at the checkpoint (D2), so the stub
    must stand then too — not only at the survey."""
    from vsdd.state import gate_evidence

    for name in ("spec", "plan", "ingest"):
        monkeypatch.setitem(gate_evidence._REGISTERED, name, _gate_stub())


def _settle_opened_as(ctx, choice: str) -> None:
    """The probe row's work: every decision the close opened is settled
    through the real store, the way a person settles it — the decision
    stops reading open between its opening and the route's read. The
    ``ideas`` kind's one approved choice is ``select``, with a pursued
    idea's key."""
    from vsdd.state.decisions import settle_decision

    for record in ctx.opened:
        cycle = str(record.get("_cycle", "") or "") or ctx.cycle
        ident = f"{record.get('id', '')}@{cycle}"
        if str(record.get("kind", "") or "") == "ideas":
            settle_decision(ctx.root, ident, "select",
                            [("pursue", "ID-001")], "", SESSION)
            continue
        settle_decision(ctx.root, ident, choice, [], "", SESSION)


def _settling_probe(choice: str = "approve"):
    """One row after the checkpoint's notify step that settles every
    decision the close opened, removed at the end of the with block."""
    from tests.unit.survey_plan_project import probe_row

    def settle(ctx) -> None:
        _settle_opened_as(ctx, choice)

    return probe_row("checkpoint", "notify", "settle-opened-266", settle)


def _whole_toolchain(root, tmp_path):
    """The greenfield toolchain whole and every key it sets already set, so
    the route's missing-commands row does not answer between the spec and
    the plan (the landed close tests' arrangement in
    ``test_fix_spec_close_packet._spec_world``: no planned line, no
    absent-file hold)."""
    toolchain = root / ".factory" / "specs" / "architecture" / "toolchain.toml"
    toolchain.parent.mkdir(parents=True, exist_ok=True)
    toolchain.write_text(_TOOLCHAIN.read_text(encoding="utf-8"),
                         encoding="utf-8")
    for name, value in (("commands.test", "pytest"),
                        ("commands.test_report", "junit:build/junit.xml"),
                        ("paths.tests", '["tests/**"]'),
                        ("paths.repo_config", '[".gitignore"]'),
                        ("paths.manifests", '["pyproject.toml"]')):
        _code, out, err = spp.vsdd(root, "config", "set", name, value,
                                   tmp=tmp_path)
        assert _code == 0, (out, err)


def _spec_run(tmp_path, root):
    """A real spec survey over the fixture project, its ``review`` and
    ``checks`` stages done: the inputs of the spec close (the gated
    stage's gate is the ``gates_ok`` fixture's)."""
    _whole_toolchain(root, tmp_path)
    key = spp.caller_key(root)
    _code, out, _err = spp.vsdd(root, "survey", "spec", "--json",
                                key=key, tmp=tmp_path)
    assert out.strip(), (_code, out)
    run_id = json.loads(out)["run_id"]
    for stage in ("review", "checks"):
        spp.step_record(root, run_id, stage, workflow="spec", subject="")
    return key, run_id


def _checkpoint(root, key, run_id, tmp_path, probe=None, workflow="spec",
                extra=()):
    """The real checkpoint of the frame, with the probe's rows beside it,
    and the answer read back. ``extra`` carries further command-line
    arguments of the checkpoint (the ``--outcome`` of the fifth part)."""
    if probe is None:
        code, out, _err = spp.vsdd(root, "checkpoint", workflow, "--run",
                                   run_id, *extra, "--json", key=key,
                                   tmp=tmp_path)
        assert out.strip(), (code, out)
        return code, json.loads(out)
    with probe():
        code, out, _err = spp.vsdd(root, "checkpoint", workflow, "--run",
                                   run_id, *extra, "--json", key=key,
                                   tmp=tmp_path)
    assert out.strip(), (code, out)
    return code, json.loads(out)


def test_the_spec_close_answers_the_workflow_when_the_decision_settles(
        tmp_path, review_ok, gates_ok):
    """The spec frame's close opens the ``spec`` decision and the decision
    is settled before the answer is composed: the route answers a workflow
    (the plan row), and the answer says the workflow's ``done``, names the
    opened decision in its summary with its reading, and keeps the
    decision in ``decisions`` (ORCH-1363). Measured on the base: the same
    answer read ``needs_human`` with no ``summary`` — the contradiction
    the rule takes out."""
    root = spp.make(tmp_path / "spec")
    _key, run_id = _spec_run(tmp_path, root)
    code, data = _checkpoint(root, _key, run_id, tmp_path,
                             probe=_settling_probe)
    assert code == 0, data
    assert data["next"]["kind"] == "workflow", data
    assert data["next"]["command"] == "plan", data
    assert data["status"] == "done", data
    assert data["summary"] == "the close opened spec: it reads approved", data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    assert data["ok"] is True, data


def test_the_answer_is_the_bases_while_the_opened_decision_reads_open(
        tmp_path, review_ok, gates_ok):
    """Where one opened decision still reads open, the answer is the
    base's byte for byte: ``needs_human``, no ``summary`` key, the
    decision listed (ORCH-1363's boundary)."""
    root = spp.make(tmp_path / "open")
    _key, run_id = _spec_run(tmp_path, root)
    code, data = _checkpoint(root, _key, run_id, tmp_path)
    assert code == 0, data
    assert data["status"] == "needs_human", data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    assert "summary" not in data, data
    assert data["ok"] is True, data


def test_the_answer_is_the_bases_when_the_close_opened_nothing(
        tmp_path, review_ok):  # the spike opens no decision and measures no gate
    """Where the close opened none — the spike frame's close opens no
    decision — the answer is the base's byte for byte: ``done``, no
    ``summary`` key, no decisions (ORCH-1363's boundary)."""
    root = spp.make(tmp_path / "spike")
    key = spp.caller_key(root)
    _code, out, _err = spp.vsdd(root, "survey", "spike", "--json", key=key,
                                tmp=tmp_path)
    assert _code == 0, (out, _err)
    run_id = json.loads(out)["run_id"]
    spp.step_record(root, run_id, "conduct", workflow="spike", subject="")
    code, out, _err = spp.vsdd(root, "checkpoint", "spike", "--run", run_id,
                               "--json", key=key, tmp=tmp_path)
    assert code == 0, (out, _err)
    data = json.loads(out)
    assert data["status"] == "done", data
    assert data["decisions"] == [], data
    assert "summary" not in data, data


def test_the_plan_close_answers_the_workflow_when_the_decision_settles(
        tmp_path, review_ok, gates_ok):
    """The plan frame's close opens the ``plan`` decision (``stops.plan``
    ``always``) and the decision is settled before the answer is composed:
    the answer says the workflow's ``done``, the summary names the opened
    decision with its reading, and ``decisions`` still lists it
    (ORCH-1363). Measured on the base: the same answer read
    ``needs_human`` with no ``summary``."""
    from tests.unit._repo import set_keys

    root = spp.make(tmp_path / "plan")
    _whole_toolchain(root, tmp_path)  # the toolchain file is in the spec set
    spp.approve_spec(root)
    set_keys(root, "stops", plan="always")
    key = spp.caller_key(root)
    _code, out, _err = spp.vsdd(root, "survey", "plan", "--json", key=key,
                                tmp=tmp_path)
    assert _code == 0, (out, _err)
    run_id = json.loads(out)["run_id"]
    for stage in ("schedule", "review"):
        spp.step_record(root, run_id, stage, workflow="plan", subject="")
    code, data = _checkpoint(root, key, run_id, tmp_path,
                             probe=_settling_probe, workflow="plan")
    assert code == 0, data
    assert data["next"]["kind"] == "workflow", data
    assert data["status"] == "done", data
    assert data["summary"] == "the close opened plan: it reads approved", data
    assert [row["id"] for row in data["decisions"]] == ["plan"], data


def test_the_ingest_close_answers_the_workflow_when_the_decision_settles(
        tmp_path, review_ok, gates_ok):
    """The project ingest's close opens the ``spec`` decision and the
    decision is settled before the answer is composed: the route answers
    the plan workflow, and the answer says the workflow's ``done`` with the
    summary naming the opened decision and its reading (ORCH-1363).
    Measured on the base: the same answer read ``needs_human`` with no
    ``summary``."""
    root = spp.make(tmp_path / "ingest")
    _whole_toolchain(root, tmp_path)
    key = spp.caller_key(root)
    _code, out, _err = spp.vsdd(root, "survey", "ingest", "--wait", "60",
                                "--json", key=key, tmp=tmp_path)
    assert _code == 0, (out, _err)
    run_id = json.loads(out)["run_id"]
    for stage in ("review", "coverage"):
        spp.step_record(root, run_id, stage, workflow="ingest", subject="")
    code, data = _checkpoint(root, key, run_id, tmp_path,
                             probe=_settling_probe, workflow="ingest")
    assert code == 0, data
    assert data["next"]["kind"] == "workflow", data
    assert data["status"] == "done", data
    assert data["summary"] == "the close opened spec: it reads approved", data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data


def test_the_verify_close_answers_the_workflow_when_the_decision_settles(
        tmp_path, monkeypatch):
    """The verify frame's close opens the ``release`` decision and the
    decision is settled before the answer is composed: the answer says the
    workflow's ``done``, the summary names the opened decision with its
    reading, and ``decisions`` still lists it (ORCH-1363). Measured on the
    base: the same answer read ``needs_human`` with no ``summary``."""
    from tests.unit import story_progress
    from tests.unit import survey_build_project as sbp
    from tests.unit import verdicts_rest_fixtures as support
    from tests.unit.survey_plan_project import caller_key

    story, cycle, wave = (story_progress.STORY, story_progress.CYCLE, "w1")
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {wave: [story]})
    sbp.admit(root, cycle, story)
    sbp.wave_closed(root, wave)
    sbp.gr_stand_in(monkeypatch, standing={
        "ok": True, "error": "", "cycle": cycle, "sha": sbp.head_of(root),
        "base": "", "route": "standard", "required": (), "checks": {},
        "out_of_date": [], "complete": True, "proven": ["prop-1"],
        "flaky": [],
    })
    key = caller_key(root)
    _code, out, _err = sbp.vsdd(root, "survey", "verify", "--json", key=key)
    assert _code == 0, (out, _err)
    run_id = json.loads(out)["run_id"]
    support.store_pass(root, run_id, sbp.head_of(root), "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       name="review-adversary-l1-p1", findings=[])
    support.use_rounds(monkeypatch, [{
        "run": run_id, "round": 1, "sha": sbp.head_of(root), "passed": True,
        "findings": [], "needs": {"security": False, "ui": False},
        "batches": 0, "holdout": {"seed": "", "contracts": {}},
    }], workflow="release")
    code, data = _checkpoint(root, key, run_id, tmp_path,
                             probe=_settling_probe, workflow="verify")
    assert code == 0, data
    assert data["next"]["kind"] == "workflow", data
    assert data["status"] == "done", data
    assert data["summary"] == "the close opened release: it reads approved", data
    assert [row["id"] for row in data["decisions"]] == ["release"], data


def test_the_feature_close_answers_the_workflow_when_the_decision_settles(
        tmp_path, review_ok, gates_ok):
    """The feature frame's close opens the cycle's ``spec`` decision and
    the decision is settled before the answer is composed: the answer says
    the workflow's ``done``, the summary names the opened decision with
    its reading, and ``decisions`` still lists it (ORCH-1363). Measured on
    the base: the same answer read ``needs_human`` with no ``summary``."""
    from tests.unit.test_fix_feature_baseline_resurvey import _open_feature_cycle

    root, key, data, cycle = _open_feature_cycle(tmp_path, release=True)
    _whole_toolchain(root, tmp_path)
    spp.approve_brief(root, data["cycle"])
    from vsdd.state.cycles import cycle_read, cycle_write

    record = cycle_read(root, data["cycle"]) or {}
    record["route"] = "standard"  # the cycle's route, voted
    cycle_write(root, record)
    run_id = data["run_id"]
    for stage in ("review", "checks"):
        spp.step_record(root, run_id, stage, workflow="feature", subject="")
    code, answer = _checkpoint(root, key, run_id, tmp_path,
                               probe=_settling_probe, workflow="feature")
    assert code == 0, answer
    assert answer["next"]["kind"] == "workflow", answer
    assert answer["status"] == "done", answer
    assert answer["summary"] == "the close opened spec: it reads approved", answer
    assert [row["id"] for row in answer["decisions"]] == ["spec"], answer


def test_the_discover_close_answers_the_workflow_when_the_decision_settles(
        tmp_path, review_ok):
    """The discover frame's scan close opens the ``ideas`` decision and the
    decision is settled before the answer is composed (the ``select``
    choice, one idea pursued): the answer says the workflow's ``done``, the
    summary names the opened decision with its reading, and ``decisions``
    still lists it (ORCH-1363). Measured on the base: the same answer read
    ``needs_human`` with no ``summary``."""
    root = spp.make(tmp_path / "scan", with_cycle=False)
    ideas = root / ".factory" / "ideas"
    ideas.mkdir(parents=True, exist_ok=True)
    (ideas / "ID-001.md").write_text(
        "---\nid: ID-001\ntitle: Queues are slow\nstatus: proposed\n"
        "score: 7\n---\n\nThe queue depth hurts.\n",
        encoding="utf-8",
    )
    key = spp.caller_key(root)
    _code, out, _err = spp.vsdd(root, "survey", "discover", "--json",
                                key=key, tmp=tmp_path)
    assert _code == 0, (out, _err)
    run_id = json.loads(out)["run_id"]
    spp.step_record(root, run_id, "register", workflow="discover", subject="")
    code, data = _checkpoint(root, key, run_id, tmp_path,
                             probe=_settling_probe, workflow="discover")
    assert code == 0, data
    assert data["next"]["kind"] == "workflow", data
    assert data["status"] == "done", data
    assert data["summary"] == "the close opened ideas: it reads approved", data
    assert [row["id"] for row in data["decisions"]] == ["ideas"], data


def test_the_multi_amendment_close_answers_the_workflow_when_it_settles(
        tmp_path, review_ok):
    """The hub's ``multi`` close — the run that holds the amendment (RH P7,
    the standing ``spec`` decision approved at the begin step while
    ``synthesize`` is due) — opens the standing ``spec`` decision, and the
    decision is settled before the answer is composed: the answer says the
    workflow's ``done``, the summary names the opened decision with its
    reading, and ``decisions`` still lists it (ORCH-1363). Measured on the
    base: the same answer read ``needs_human`` with no ``summary``. The
    members' baselines stand when the survey runs and the split's own work
    (the subsystems of both members) lands before the close measures, as
    the run's own work does."""
    from tests.e2e.fixtures.load import make_ready
    from tests.unit.hub_project import make_hub
    from tests.unit.hub_run_project import subsystem_and_contract_files
    from tests.unit.story_ready import write_caller
    from vsdd.state.cycles import STANDING, closure_update

    hub = make_hub(tmp_path)
    story = hub / ".factory" / "stories" / "E-1" / "S-1.01.md"
    story.parent.mkdir(parents=True, exist_ok=True)
    story.write_text(
        "\n".join([
            "---", "id: S-1.01", "title: Member story", "status: draft",
            "cycle: c-1", "kind: fix", "priority: P1", "criticality: medium",
            "contracts: [BC-1.00.001]", "demo: false", "repo: api", "---",
            "", "## Behavior", "", "The member story holds.", "",
            "## Acceptance criteria", "", "### AC-1 (BC-1.00.001)", "",
            "The member's story holds.", "",
        ]),
        encoding="utf-8",
    )
    make_ready(hub, cycle="c-1", title="Hub cycle",
               waves={"W-01": ["S-1.01"]}, session=SESSION, flush=True)
    for name, value in (("commands.test", "true"),
                        ("commands.test_report", "junit:report.xml")):
        _code2, out2, _err2 = spp.vsdd(hub, "config", "set", name, value,
                                       tmp=tmp_path)
        assert _code2 == 0, (out2, _err2)
    for name in ("api", "web"):
        closure_update(
            hub, STANDING, "ingest", name,
            lambda record: record.update({"state": "closed",
                                          "closed": "2026-12-08T00:00:00Z"}))
    # each member's baseline record lands beside its closed standing
    # closure — the state the one reader of a member's baseline reads
    # (:func:`vsdd.state.surveys.feature.members_without_baseline`; the
    # model is ``test_hub_run_repos._baseline_records``): a hand-closed
    # closure alone is read unbaselined there (co-final-product-429-C2)
    from vsdd.gates.baseline import create as bl_create
    from vsdd.state import hub as state_hub
    from vsdd.state.surveys.feature import members_without_baseline

    heads = state_hub.hub_heads(hub)
    for name in ("api", "web"):
        bl_create(hub, "ingest", head=heads[name], repo=name)
    waiting = members_without_baseline(hub)
    assert waiting == (), waiting
    key = write_caller(hub, session_id=SESSION)
    _code, out, _err = spp.vsdd(hub, "survey", "multi", "--json", key=key,
                                tmp=tmp_path)
    assert _code == 0, (out, _err)
    run_id = json.loads(out)["run_id"]
    from vsdd.state.runs import run_read

    assert (run_read(hub, run_id) or {}).get("amendment") is True, out

    def split_lands(ctx) -> None:
        subsystem_and_contract_files(ctx.root)
        # the contracts stage's own product: the pair digests of the set as
        # it stands, stored as the standing reference the pairs are read
        # against (a later subsystem stales the approved digest by design)
        from vsdd.gates import gate_contracts
        from vsdd.state.cycles import STANDING, closure_update

        measured = gate_contracts._interfaces(ctx.root, ["api", "web"])
        pairs_map = {row["key"]: {"digest": row["digest"]}
                     for row in measured["rows"]}

        def mutate(record) -> None:
            record["pairs"] = pairs_map

        closure_update(ctx.root, STANDING, gate_contracts.GATE, "", mutate)


    def planting():
        from contextlib import ExitStack

        from tests.unit.survey_plan_project import probe_row

        stack = ExitStack()
        stack.enter_context(_settling_probe())
        stack.enter_context(probe_row("checkpoint", "stages",
                                      "split-lands-266", split_lands))
        return stack

    code, data = _checkpoint(hub, key, run_id, tmp_path,
                             probe=planting, workflow="multi")
    assert code == 0, data
    assert data["next"]["kind"] == "workflow", data
    assert data["status"] == "done", data
    assert data["summary"] == "the close opened spec: it reads approved", data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data


def _blocked_review_run(tmp_path, root):
    """A real spec survey whose ``review`` step record stands blocked with a
    kind an agent set (the outcome's row 2, kind ``reviewer_blocked``): the
    assess step answers the blocked decision, ``checkpoint_decide`` opens
    ``blocked.spec`` and holds the close, and the base's answer is
    ``blocked`` — the rule of this round then judges the opened decision's
    reading at the answer."""
    from vsdd.state import steps as steps_store

    _whole_toolchain(root, tmp_path)
    key = spp.caller_key(root)
    _code, out, _err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                                tmp=tmp_path)
    assert _code == 0, (out, _err)
    run_id = json.loads(out)["run_id"]
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root,
                          capture_output=True, text=True).stdout.strip()
    result = {
        "step": {"run": run_id, "name": "review", "workflow": "spec",
                 "subject": "", "attempt": 1, "method": "tdd"},
        "status": "blocked",
        "summary": "the reviewer held the review",
        "head": head,
        "artifacts": [],
        "gates": [],
        "data": {},
        "blocked": {"kind": "reviewer_blocked",
                    "reason": "the reviewer returned blocked"},
    }
    steps_store.store_step(root, result, "clerk", head)
    return key, run_id


def test_the_answer_is_the_bases_when_the_route_answers_a_person(
        tmp_path, review_ok, gates_ok, monkeypatch):
    """The rule's first guard (ORCH-1363 B1): the rule stands only beside a
    ``next`` that is a workflow. The spec close's decision is settled, and
    the route answers a person ({kind: human}) — the answer is the base's
    ``needs_human`` with no ``summary``, though every opened decision reads
    otherwise than open. Measured on the mark of the rule: the same
    answer."""
    import vsdd.state.surveys.steps as steps_mod

    root = spp.make(tmp_path / "person")
    _key, run_id = _spec_run(tmp_path, root)
    monkeypatch.setattr(
        steps_mod, "route_next",
        lambda root: {"kind": "human", "command": "", "args": {
            "reason": "the route could not be computed"}})
    code, data = _checkpoint(root, _key, run_id, tmp_path,
                             probe=_settling_probe)
    assert code == 0, data
    assert data["next"]["kind"] == "human", data
    assert data["status"] == "needs_human", data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    assert "summary" not in data, data


def test_the_discover_close_is_the_bases_while_ideas_reads_open(
        tmp_path, review_ok):
    """The rule's second guard (ORCH-1363 B2), on the real discover close:
    the scan close opens the ``ideas`` decision and leaves it open, and the
    real route answers a workflow ({kind: workflow, command: ingest}) — so
    the rule reads the decision, reads ``open``, and the answer is the
    base's byte for byte: ``needs_human``, no ``summary``. On the spec
    frame this boundary hides behind the first guard (the route holds on
    the open decision); here it does not."""
    root = spp.make(tmp_path / "scan-open", with_cycle=False)
    ideas = root / ".factory" / "ideas"
    ideas.mkdir(parents=True, exist_ok=True)
    (ideas / "ID-001.md").write_text(
        "---\nid: ID-001\ntitle: Queues are slow\nstatus: proposed\n"
        "score: 7\n---\n\nThe queue depth hurts.\n",
        encoding="utf-8",
    )
    key = spp.caller_key(root)
    _code, out, _err = spp.vsdd(root, "survey", "discover", "--json",
                                key=key, tmp=tmp_path)
    assert _code == 0, (out, _err)
    run_id = json.loads(out)["run_id"]
    spp.step_record(root, run_id, "register", workflow="discover", subject="")
    code, data = _checkpoint(root, key, run_id, tmp_path, workflow="discover")
    assert code == 0, data
    assert data["next"]["kind"] == "workflow", data
    assert data["status"] == "needs_human", data
    assert [row["id"] for row in data["decisions"]] == ["ideas"], data
    assert "summary" not in data, data


def test_the_held_close_answers_the_workflow_when_the_blocked_decision_settles(
        tmp_path, review_ok, gates_ok):
    """The not-closed branch (ORCH-1363 B3): the close is held by a blocked
    review record and the assess step opens ``blocked.spec``; the decision
    is settled (the kind's ``retry`` choice, status ``approved``) before
    the answer is composed: the route answers a workflow, and the answer
    reads the not-closed workflow's ``partial`` with the summary naming the
    opened decision and its reading. Measured on the mark: the same answer
    read ``blocked`` with no ``summary``."""
    root = spp.make(tmp_path / "held")
    _key, run_id = _blocked_review_run(tmp_path, root)
    code, data = _checkpoint(root, _key, run_id, tmp_path,
                             probe=lambda: _settling_probe("retry"))
    assert code == 0, data
    assert data["next"]["kind"] == "workflow", data
    assert data["status"] == "partial", data
    assert data["summary"] == "the close opened blocked.spec: it reads approved", data
    assert [row["id"] for row in data["decisions"]] == ["blocked.spec"], data


def test_the_failed_outcome_names_the_held_close(tmp_path, review_ok,
                                                 gates_ok):
    """The not-closed branch under ``--outcome failed`` (ORCH-1363's fifth
    part): the status is the base's own composition for a run with no
    decision opened — ``failed`` — with the summary of the rule. Measured
    on the mark before the fifth part: the status read ``partial`` while
    the base answers a close-less run ``failed`` here."""
    root = spp.make(tmp_path / "failed")
    _key, run_id = _blocked_review_run(tmp_path, root)
    code, data = _checkpoint(root, _key, run_id, tmp_path,
                             probe=lambda: _settling_probe("retry"),
                             extra=("--outcome", "failed"))
    assert code == 0, data
    assert data["next"]["kind"] == "workflow", data
    assert data["status"] == "failed", data
    assert data["summary"] == "the close opened blocked.spec: it reads approved", data
    assert [row["id"] for row in data["decisions"]] == ["blocked.spec"], data


def test_a_reading_that_cannot_be_taken_keeps_the_bases_answer(
        tmp_path, review_ok, gates_ok):
    """The reading's courtesy (ORCH-1363 B4): the opened decision's record
    is gone between the opening and the answer, ``decision_status``
    raises, and the rule counts the reading as ``open`` — the answer is
    the base's byte for byte: ``needs_human``, no ``summary``, the decision
    still listed. On the mark the same answer; the break that answers
    ``approved`` for a raising read is caught here."""
    root = spp.make(tmp_path / "gone")
    _key, run_id = _spec_run(tmp_path, root)

    def drop_record(ctx) -> None:
        (ctx.root / ".factory" / "cycles" / ctx.cycle / "decisions"
         / "spec.json").unlink(missing_ok=True)

    from tests.unit.survey_plan_project import probe_row

    with probe_row("checkpoint", "notify", "drop-record-266", drop_record):
        code, data = _checkpoint(root, _key, run_id, tmp_path)
    assert code == 0, data
    assert data["next"]["kind"] == "workflow", data
    assert data["status"] == "needs_human", data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    assert "summary" not in data, data


