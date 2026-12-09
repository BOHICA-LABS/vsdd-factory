"""The round co-final-product-209's own tests (ORCH-903, way (A)).

At a hub the four places that read ``the run has a subject`` as ``the run
is a reference run`` ask the frame's mode instead, so a member's own
ingest (``survey ingest --repo <member>``) is what the frame and the
survey's precondition say it is: that member's project run. The rulings
this file holds (the orchestrating session's, 2026-12-07):

(a) way (A), one predicate: ``close_rule``, ``decision_kind``,
    ``close_detail`` and the review verdict row ask the frame's mode —
    ``state/surveys/ingest.py::reference_run`` — never the bare subject;
(b) the member's run ends at the hub's one ``spec`` decision: at its
    close the decision opens as the hub-level run's does, and on a hub
    whose specification is approved it opens again, the next approval
    approving the amended set;
(2a) the member's run's records carry the member's name: the shipped
    script stamps the member's name on every step of a run framed with a
    member (the frame's repo); a hub-level run and a single project's run
    keep ``''`` — a single project's run carries no ``--repo``, the
    survey refusing one at the door — and a reference run keeps its
    clone's name;
(3a) the gate measures a run that holds the amendment: the ingest gate's
    refusal on an approved specification is not asked of a run whose
    record holds the amendment — read from the run's own record, the
    store's own ``amendment`` true — and of no other.

Bound, measured on the base and kept: every hub-level run, every single
project's run and every reference run answers as the base answers; only
a member's project run moves.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

NEXT = Path(__file__).resolve().parents[2]
SCENARIO = NEXT / "tests" / "workflows" / "ingest_scenario.mjs"

_APPROVED_WORDS = "the specification is approved"


# ------------------------------------------------------------------ helpers


def _hub(tmp_path: Path, name: str) -> Path:
    from tests.unit.hub_project import make_hub

    return make_hub(tmp_path / name)


def _node() -> str:
    import shutil

    node = shutil.which("node")
    assert node, "node is not on PATH; the replay tests cannot run"
    return node


def _replay(tmp_path: Path, answers: list[dict], args: dict | None = None) -> dict:
    """One run of the shipped ingest.js through its scenario harness's
    replay form, every relay answered from the file (the seam test's
    form, tests/unit/test_wf_ingest_seam.py)."""
    payload = tmp_path / f"replay-{len(answers)}-{args is not None}.json"
    body: dict = {"answers": [
        {"command": a["command"], "result": a["result"]} for a in answers
    ]}
    if args is not None:
        body["args"] = args
    payload.write_text(json.dumps(body), encoding="utf-8")
    proc = subprocess.run(
        [_node(), str(SCENARIO), "replay", str(payload)],
        cwd=NEXT, capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 0, f"replay failed:\n{proc.stdout}\n{proc.stderr}"
    return json.loads(proc.stdout)


def _store_record(hub: Path, run_id: str, head: str, name: str, subject: str,
                  agent: str, *, method: str = "", data: dict | None = None,
                  summary: str = "", extra: dict | None = None) -> None:
    """One done record of the ingest, stored straight through the real
    store, as the shipped script's steps write it — at the subject the
    script stamps."""
    from vsdd.state import steps as steps_store

    step = {"run": run_id, "workflow": "ingest", "name": name,
            "subject": subject, "method": method or name, "attempt": 1}
    if extra:
        step.update(extra)
    steps_store.store_step(
        hub,
        {"step": step, "status": "done", "summary": summary, "head": head,
         "artifacts": [], "gates": [], "data": data if data is not None else {}},
        agent, head,
    )


def _cite(hub: Path, members: tuple[str, ...]) -> None:
    """Analysis citations in the member-path form (3.3), one file for all:
    a member's files are cited as `<member path>/<file>`, the path the
    hub's own ``[[repo]]`` entry carries."""
    from vsdd import hub as vh
    from vsdd.config import load

    config = load(hub / ".factory" / "factory.toml")
    analysis = hub / ".factory" / "analysis" / "codebase"
    analysis.mkdir(parents=True, exist_ok=True)
    lines = []
    for entry in vh.entries(config):
        name = str(entry.get("name", ""))
        if members and name not in members:
            continue
        path = str(entry.get("path", "")).rstrip("/")
        lines.append(f"The {name} blade: `{path}/app.py` and "
                     f"`{path}/readme.md`.\n")
    (analysis / "map.md").write_text("".join(lines), encoding="utf-8")


def _open_member(tmp_path: Path, hub: Path, key: str,
                 member: str = "api") -> tuple[str, str]:
    """A member's own ingest, opened by the real survey with ``--repo``:
    ``(run id, head)``."""
    from tests.unit.hub_project import vsdd as hub_vsdd

    code, out, err = hub_vsdd(hub, "survey", "ingest", "--repo", member,
                              "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real member survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["ok"] is True, opened
    assert opened["config"]["frame"]["mode"] == "project", opened
    assert opened["subject"] == member, opened
    return opened["run_id"], opened.get("head") or ""


def _close_arrangement(hub: Path, run_id: str, head: str, subject: str,
                       members: tuple[str, ...]) -> None:
    """The landed arrangement of
    ``tests/unit/test_packet_sections_units.py::_ingest_closed_packet``,
    at the subject the script stamps: the gate measured (its citations in
    the member-path form), a synthesis, a security record and two clean
    review passes."""
    from vsdd.gates import gate_ingest

    _cite(hub, members)
    measured = gate_ingest.measure(hub, "", run_id, wait=180)
    assert measured["ok"] is True and measured["passed"] is True, measured
    _store_record(hub, run_id, head, "synthesis", subject,
                  "vsdd-factory:codebase-analyzer", summary="the recovered shape")
    _store_record(hub, run_id, head, "security", subject,
                  "vsdd-factory:security-reviewer",
                  data={"reviewed_sha": head, "findings": []})
    for number in (1, 2):
        _store_record(hub, run_id, head, f"review-adversary-l1-p{number}",
                      subject, "vsdd-factory:adversary", method="review-specs",
                      data={"reviewed_sha": head, "findings": [],
                            "claim_checks": [], "coverage": []},
                      extra={"loop": 1, "pass": number})


def _ctx(hub: Path, subject: str, done: tuple[str, ...]) -> SimpleNamespace:
    """The close context the frame's own functions read: the hub root, the
    run's subject, the measured done set, the ingest frame."""
    from vsdd.state.surveys import ingest as ingest_frame

    return SimpleNamespace(root=hub, subject=subject,
                           measured={"done": list(done)},
                           frame=ingest_frame.FRAME, errors=[])


# ----------------------------------------------- the frame's four places (a)


def test_close_rule_closes_a_member_run_by_the_project_rule(tmp_path: Path) -> None:
    """A member's project run closes by the project rule — its review done
    and its gated stage done — and never by the two reference stages; the
    member's name is no reference."""
    from vsdd.state.surveys import ingest as ingest_frame

    hub = _hub(tmp_path, "close-rule")
    member = _ctx(hub, "api", ("review", "coverage"))
    assert ingest_frame.close_rule(member) is True, member
    stages = _ctx(hub, "api", ("port-analysis", "disposition"))
    assert ingest_frame.close_rule(stages) is False, stages


def test_decision_kind_opens_the_spec_decision_for_a_member_run(
        tmp_path: Path) -> None:
    """The member's run ends at the hub's one ``spec`` decision: the kind
    answers ``spec`` for a member's project run as for the hub-level run."""
    from vsdd.state.surveys import ingest as ingest_frame

    hub = _hub(tmp_path, "decision-kind")
    assert ingest_frame.decision_kind(_ctx(hub, "api", ())) == "spec"


def test_close_detail_carries_the_digest_for_a_member_run(tmp_path: Path) -> None:
    """The member's close detail is the spec packet: the digest and files
    of the hub's specification set and the accepted ADR ids."""
    from vsdd.state.surveys import ingest as ingest_frame

    hub = _hub(tmp_path, "close-detail")
    detail = ingest_frame.close_detail(_ctx(hub, "api", ()))
    assert "digest" in detail, sorted(detail)
    assert "files" in detail, sorted(detail)
    assert "accepted" in detail, sorted(detail)


def test_the_review_verdict_row_judges_a_member_run(tmp_path: Path) -> None:
    """The review verdict row judges a member's project run: the row's
    ``_runs_no_review`` answers False for a subject that names a member."""
    from vsdd.state.surveys import row_stages

    hub = _hub(tmp_path, "verdict-row")
    member = _ctx(hub, "api", ())
    assert row_stages._runs_no_review(member) is False


def test_reference_places_answer_as_before(tmp_path: Path) -> None:
    """The control, direct: at a hub a subject that names no member is a
    reference run, and every place answers the base's reference reading —
    the two reference stages close it, no decision, no digest, no review
    judged."""
    from vsdd.state.surveys import ingest as ingest_frame
    from vsdd.state.surveys import row_stages

    hub = _hub(tmp_path, "reference-control")
    reference = _ctx(hub, "libfoo", ("port-analysis", "disposition"))
    assert ingest_frame.close_rule(reference) is True
    assert ingest_frame.decision_kind(reference) == ""
    detail = ingest_frame.close_detail(_ctx(hub, "libfoo", ()))
    assert "digest" not in detail, sorted(detail)
    assert row_stages._runs_no_review(_ctx(hub, "libfoo", ())) is True


# --------------------------------------- the member's close, real commands (b)


def test_a_members_project_run_closes_at_the_spec_decision(
        tmp_path: Path) -> None:
    """Worlds (i) and (ii) of the ruling: a hub that is not approved and
    holds no open spec decision; the member's run, played to its close by
    the real commands, closes by the project rule and the hub's one
    ``spec`` decision opens. While that decision stands open and waiting a
    second member's survey waits on it — the tool's one refusal, no second
    record beside the first; once a person approves, the next member's run
    closes at the same decision and the record is refreshed in its one
    place."""
    from vsdd.state.cycles import STANDING, closure_read
    from vsdd.state.decisions import decision_status, spec_approved
    from vsdd.state.runs import run_read
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    hub = _hub(tmp_path, "member-close")
    key = hub_caller(hub, session="co-final-product-209-member-close")
    run_id, head = _open_member(tmp_path, hub, key, "api")
    _close_arrangement(hub, run_id, head, "api", ("api",))

    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real checkpoint failed: {out}\n{err}"
    closed = json.loads(out)
    assert closed["ok"] is True, closed
    assert closed["status"] == "needs_human", closed
    # The decision the script's summary promises ("approve the spec
    # decision") exists at this close.
    assert [one["id"] for one in closed["decisions"]] == ["spec"], closed
    assert "its spec decision waits" in json.dumps(closed.get("next")), closed

    closure = closure_read(hub, STANDING, "ingest", "api")
    assert closure is not None and closure.get("state", "") == "closed", closure
    assert closure.get("decision", ""), closure
    decision_path = (hub / ".factory" / "cycles" / STANDING / "decisions"
                     / "spec.json")
    record = json.loads(decision_path.read_text(encoding="utf-8"))
    assert record.get("kind", "") == "spec", record
    assert int(record.get("follows", 0)) == 0, record
    assert decision_status(hub, "spec@_standing") == "open"
    # (K2) the member's close does not approve the specification: a person
    # approves the amended set.
    approved, _detail = spec_approved(hub)
    assert approved is False
    # The run's own record: a member's project run, and — the specification
    # not approved when it opened — no amendment on it.
    record_run = run_read(hub, run_id)
    assert record_run is not None
    assert record_run.get("amendment") is not True, record_run

    # World (ii): a second member, the decision open and waiting — its
    # survey waits on the decision, the tool refusing the run until a
    # person settles it; one decision, no second record beside it.
    code, out, err = hub_vsdd(hub, "survey", "ingest", "--repo", "web",
                              "--json", key=key, tmp=tmp_path)
    assert code != 0, out
    waited = json.loads(out)
    assert waited["ok"] is False, waited
    assert "waits on decision spec" in waited["error"], waited
    assert decision_status(hub, "spec@_standing") == "open"

    # The person approves; the next member's run then opens, closes at the
    # same decision, and the record is refreshed in its one place.
    from vsdd.state.decisions import settle_decision

    settle_decision(hub, "spec@_standing", "approve", [], "", "session-209")
    run_web, head_web = _open_member(tmp_path, hub, key, "web")
    _close_arrangement(hub, run_web, head_web, "web", ("api", "web"))
    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_web,
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real checkpoint of web failed: {out}\n{err}"
    closed_web = json.loads(out)
    assert closed_web["status"] == "needs_human", closed_web
    assert [one["id"] for one in closed_web["decisions"]] == ["spec"], closed_web
    record = json.loads(decision_path.read_text(encoding="utf-8"))
    assert record.get("kind", "") == "spec", record
    assert int(record.get("follows", 0)) == 1, record
    assert decision_status(hub, "spec@_standing") == "open"


def test_a_later_member_on_an_approved_hub_measures_and_reopens_the_decision(
        tmp_path: Path) -> None:
    """World (iii): the hub-level run closed at ``spec`` and a person
    approved it; a later member's own run opens — the plan's way in by
    ``--repo`` — its record holds the amendment, and the ingest gate
    measures it where the base refused every measurement. Its close
    reopens the decision, the specification reads NOT approved until the
    person approves the amended set, and the approval holds again from
    then (K2)."""
    from vsdd.state.cycles import STANDING
    from vsdd.state.decisions import settle_decision, spec_approved
    from vsdd.state.runs import run_read
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    hub = _hub(tmp_path, "approved-hub")
    key = hub_caller(hub, session="co-final-product-209-approved")

    # The hub-level run closes at the one decision; a person approves it.
    code, out, err = hub_vsdd(hub, "survey", "ingest", "--json",
                              key=key, tmp=tmp_path)
    assert code == 0, f"the real hub-level survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["ok"] is True and opened["subject"] == "", opened
    hub_run, hub_head = opened["run_id"], opened.get("head") or ""
    _close_arrangement(hub, hub_run, hub_head, "", ("api", "web"))
    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", hub_run,
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real hub-level checkpoint failed: {out}\n{err}"
    assert json.loads(out)["status"] == "needs_human", out
    settle_decision(hub, "spec@_standing", "approve", [], "", "session-209")
    approved, _detail = spec_approved(hub)
    assert approved is True

    # A later member, by --repo: the run holds the amendment. The member is
    # one ADDED AFTER the hub-level run — a member the run measured is
    # baselined by its close (co-final-product-278) — so the world is one
    # the product reaches.
    _later_member(tmp_path, hub)
    run_id, head = _open_member(tmp_path, hub, key, "db")
    record_run = run_read(hub, run_id)
    assert record_run is not None
    assert record_run.get("amendment") is True, record_run

    # The gate measures the amendment's run where the base refused.
    from vsdd.gates import gate_ingest

    _cite(hub, ("db",))
    measured = gate_ingest.measure(hub, "", run_id, wait=180)
    assert measured["ok"] is True, measured
    assert _APPROVED_WORDS not in str(measured.get("error", "")), measured

    _close_arrangement(hub, run_id, head, "db", ("db",))
    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real checkpoint failed: {out}\n{err}"
    closed = json.loads(out)
    assert closed["status"] == "needs_human", closed
    assert [one["id"] for one in closed["decisions"]] == ["spec"], closed
    decision_path = (hub / ".factory" / "cycles" / STANDING / "decisions"
                     / "spec.json")
    record = json.loads(decision_path.read_text(encoding="utf-8"))
    assert record.get("kind", "") == "spec", record
    assert int(record.get("follows", 0)) == 1, record
    # (K2) the amended set stands NOT approved until a person approves it.
    approved, _detail = spec_approved(hub)
    assert approved is False
    settle_decision(hub, "spec@_standing", "approve", [], "", "session-209")
    approved, _detail = spec_approved(hub)
    assert approved is True


def test_the_amendment_is_read_as_the_survey_wrote_it(tmp_path: Path) -> None:
    """(K1) the amendment is read from the run's own record, the store's
    own true, and from nowhere else: a word, a number, a list, a mapping
    or an absent key is no amendment — the record does not read as the
    store's own run record, and the gate refuses or the store refuses,
    as on the base; the store's own false reads whole and reaches
    ``measure()``, whose condition refuses it with the approval words; with
    the store's own true the run is measured."""
    from vsdd.gates import gate_ingest
    from vsdd.state.decisions import settle_decision
    from vsdd.state.runs import run_path
    from vsdd.state.store import StoreCorrupt
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    hub = _hub(tmp_path, "amendment-shape")
    key = hub_caller(hub, session="co-final-product-209-amendment")
    code, out, err = hub_vsdd(hub, "survey", "ingest", "--json",
                              key=key, tmp=tmp_path)
    assert code == 0, f"the real hub-level survey failed: {out}\n{err}"
    opened = json.loads(out)
    hub_run = opened["run_id"]
    _close_arrangement(hub, hub_run, opened.get("head") or "", "",
                       ("api", "web"))
    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", hub_run,
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real hub-level checkpoint failed: {out}\n{err}"
    settle_decision(hub, "spec@_standing", "approve", [], "", "session-209")

    _later_member(tmp_path, hub)
    run_id, _head = _open_member(tmp_path, hub, key, "db")
    path = run_path(hub, run_id)
    original = path.read_text(encoding="utf-8")
    for shape in ("true", 1, ["true"], {"amendment": True}, None):
        record = json.loads(original)
        record.pop("amendment", None)
        if shape is not None:
            record["amendment"] = shape
        path.write_text(json.dumps(record), encoding="utf-8")
        try:
            measured = gate_ingest.measure(hub, "", run_id, wait=0)
        except StoreCorrupt:
            continue  # the store refuses the record: no exemption either
        assert measured["ok"] is False, (shape, measured)
        assert _APPROVED_WORDS in str(measured.get("error", "")), (shape,
                                                                   measured)
    # The store's own false: the one readable record without an amendment.
    # The store takes the boolean, so this shape reaches measure() — the
    # gate's own condition refuses it, word for word.
    record = json.loads(original)
    record["amendment"] = False
    path.write_text(json.dumps(record), encoding="utf-8")
    measured = gate_ingest.measure(hub, "", run_id, wait=0)
    assert measured["ok"] is False, measured
    assert measured["error"] == (
        "the specification is approved: the ingest gate measures an existing "
        "codebase before its specification settles, not after"
    ), measured
    # The store's own true measures: no refusal, the baseline job pending.
    path.write_text(original, encoding="utf-8")
    measured = gate_ingest.measure(hub, "", run_id, wait=0)
    assert _APPROVED_WORDS not in json.dumps(measured), measured


def _later_member(tmp_path: Path, hub: Path, name: str = "db") -> None:
    """A member ADDED AFTER the hub-level run (world (iii)'s way in, as
    co-final-product-278's own later-member test makes it): the member
    cloned and written into the hub's file. A member the hub-level run
    measured is baselined by its close — co-final-product-278 — so the
    member whose own run a test opens is a member added after it: a world
    the product reaches."""
    from tests.unit.hub_project import clone_member

    clone_member(tmp_path, hub, name, f"repos/{name}")
    config_path = hub / ".factory" / "factory.toml"
    text = config_path.read_text(encoding="utf-8")
    assert "[[repo]]" in text
    text = (text.rstrip("\n")
            + '\n\n[[repo]]\nname = "' + name + '"\npath = "repos/' + name
            + '"\nurl = '
            + json.dumps(str(tmp_path / f"seed-{name}.git"))
            + "\nbranches = {integration = \"main\", protected = [\"main\"], "
              "release = \"main\"}\n\n")
    config_path.write_text(text, encoding="utf-8")


def _approved_hub(tmp_path: Path, name: str, session: str) -> tuple[Path, str]:
    """A hub whose specification is approved: the hub-level run opened,
    played to its close, and the one ``spec`` decision approved by a
    person. Answers ``(hub, key)``."""
    from vsdd.state.decisions import settle_decision
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    hub = _hub(tmp_path, name)
    key = hub_caller(hub, session=session)
    code, out, err = hub_vsdd(hub, "survey", "ingest", "--json",
                              key=key, tmp=tmp_path)
    assert code == 0, f"the real hub-level survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["ok"] is True and opened["subject"] == "", opened
    hub_run, hub_head = opened["run_id"], opened.get("head") or ""
    _close_arrangement(hub, hub_run, hub_head, "", ("api", "web"))
    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", hub_run,
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real hub-level checkpoint failed: {out}\n{err}"
    assert json.loads(out)["status"] == "needs_human", out
    settle_decision(hub, "spec@_standing", "approve", [], "", "session-209")
    return hub, key


def test_a_reference_run_beside_a_members_repo_is_refused(tmp_path: Path) -> None:
    """(ORCH-1377, red first) the reference run opened beside a member's
    ``--repo`` carries the amendment in its record — the survey's stamp,
    the base's own — and the gate typed for that run is refused all the
    same: on a hub whose specification is approved, the real
    ``survey ingest --subject <a clone under .reference/> --repo <member>``
    opens a reference run whose record reads the amendment true,
    repository the member and subject the clone, and both the in-process
    measurement and the real ``gate ingest --run <id>`` answer the base's
    approval words word for word, exit 1, leaving the closure the refusal
    found whole — no baseline recorded (co-final-product-209-r2-C1-2) — a
    run that is no member's own project run is no amendment's."""
    from vsdd.gates import gate_ingest
    from vsdd.state.cycles import STANDING, closure_read
    from vsdd.state.runs import run_read
    from tests.unit import state_fixtures
    from tests.unit.hub_project import vsdd as hub_vsdd

    hub, key = _approved_hub(tmp_path, "reference-beside-repo",
                             "co-final-product-209-r2-reference")
    _later_member(tmp_path, hub)
    subprocess.run(
        ["git", "-C", str(hub), "worktree", "add", ".reference/libfoo", "HEAD"],
        check=True, capture_output=True, text=True, timeout=60,
        env=state_fixtures.git_env(),
    )
    code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject", "libfoo",
                              "--repo", "db", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["ok"] is True, opened
    assert opened["config"]["frame"]["mode"] == "reference", opened
    run_id = opened["run_id"]

    # The cell's stamp, held first: the amendment on a run that is no
    # member's own — its subject is the clone's name.
    record_run = run_read(hub, run_id)
    assert record_run is not None
    assert record_run.get("amendment") is True, record_run
    assert record_run.get("repository") == "db", record_run
    assert record_run.get("subject") == "libfoo", record_run

    expected = ("the specification is approved: the ingest gate measures an "
                "existing codebase before its specification settles, not after")
    # The closure the approved hub's own arrangement holds — state open,
    # its baseline the hub-level measure's — must be left whole: the
    # refusal records nothing, no baseline of its own added (the check of
    # co-final-product-209-r2-C1-2). The later member holds no standing
    # closure record at all: the refusal adds none.
    untouched = closure_read(hub, STANDING, "ingest", "db")
    measured = gate_ingest.measure(hub, "", run_id, wait=0)
    assert measured["ok"] is False, measured
    assert measured["error"] == expected, measured

    code, out, err = hub_vsdd(hub, "gate", "ingest", "--run", run_id,
                              "--wait", "0", "--json", key=key, tmp=tmp_path)
    assert code == 1, out
    held = json.loads(out)
    assert held["ok"] is False, held
    assert held["error"] == expected, held
    closure = closure_read(hub, STANDING, "ingest", "db")
    assert closure == untouched, closure


def test_the_members_own_run_measures_at_that_member_alone(
        tmp_path: Path) -> None:
    """(co-final-product-209-r2-C1-1, red first) the amendment's run is
    measured at that member alone: on a hub whose specification is
    approved, the member's own run opened by ``survey ingest --repo api``
    and typed to the gate beside another member's ``--repo web`` answers
    the base's approval words word for word, exit 1, and every closure is
    left as the refusal found it; typed beside its own ``--repo api`` it
    still measures."""
    from vsdd.gates import gate_ingest
    from vsdd.state.cycles import STANDING, closure_read
    from tests.unit.hub_project import vsdd as hub_vsdd

    hub, key = _approved_hub(tmp_path, "member-alone",
                             "co-final-product-209-r2-member-alone")
    _later_member(tmp_path, hub)
    code, out, err = hub_vsdd(hub, "survey", "ingest", "--repo", "db",
                              "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real member survey failed: {out}\n{err}"
    opened = json.loads(out)
    run_id = opened["run_id"]

    untouched = {name: closure_read(hub, STANDING, "ingest", name)
                 for name in ("api", "web", "db")}
    expected = ("the specification is approved: the ingest gate measures an "
                "existing codebase before its specification settles, not after")

    measured = gate_ingest.measure(hub, "", run_id, wait=0, repo="web")
    assert measured["ok"] is False, measured
    assert measured["error"] == expected, measured

    code, out, err = hub_vsdd(hub, "gate", "ingest", "--run", run_id,
                              "--repo", "web", "--wait", "0", "--json",
                              key=key, tmp=tmp_path)
    assert code == 1, out
    held = json.loads(out)
    assert held["ok"] is False, held
    assert held["error"] == expected, held
    for name in ("api", "web", "db"):
        closure = closure_read(hub, STANDING, "ingest", name)
        assert closure == untouched[name], (name, closure)

    # Its own member's ``--repo`` measures still: the wait-zero answer of
    # the pending baseline names no approval refusal.
    own = gate_ingest.measure(hub, "", run_id, wait=0, repo="db")
    assert own["ok"] is True, own
    assert _APPROVED_WORDS not in json.dumps(own), own


def test_records_forged_to_the_amendment_are_refused(tmp_path: Path) -> None:
    """(G5, red first) a record written to the amendment true by no writer
    of the product is no amendment's run: a by-subject run's record (its
    record names no repository), a hub-level run's and a reference run's —
    each forged by the test's own write of the record file, which the
    write walls refuse every caller — are refused by the gate with the
    approval words word for word; the store's own true in the member's own
    record measures, as today."""
    from vsdd.gates import gate_ingest
    from vsdd.state.runs import run_end, run_path, run_read
    from tests.unit import state_fixtures
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    hub, key = _approved_hub(tmp_path, "forged-amendments",
                             "co-final-product-209-r2-forged")

    def _forged(root: Path, run_id: str) -> None:
        """The test's own write of the record file: the amendment true."""
        path = run_path(root, run_id)
        record = json.loads(path.read_text(encoding="utf-8"))
        record["amendment"] = True
        path.write_text(json.dumps(record), encoding="utf-8")
        written = run_read(root, run_id)
        assert written is not None and written.get("amendment") is True

    expected = ("the specification is approved: the ingest gate measures an "
                "existing codebase before its specification settles, not after")
    for name, args in (
        ("by-subject", ("--subject", "api")),
        ("reference", ("--subject", "libfoo")),
    ):
        # A hub of its own for every kind, so no run's live lock stands in
        # the next kind's way; the by-subject and reference runs of the
        # same kinds in other tests here open on fresh hubs as well.
        one, one_key = _approved_hub(tmp_path, f"forged-{name}",
                                     f"co-final-product-209-r2-forged-{name}")
        if name == "reference":
            subprocess.run(
                ["git", "-C", str(one), "worktree", "add",
                 ".reference/libfoo", "HEAD"],
                check=True, capture_output=True, text=True, timeout=60,
                env=state_fixtures.git_env(),
            )
        code, out, err = hub_vsdd(one, "survey", "ingest", *args, "--json",
                                  key=hub_caller(one, session=key),
                                  tmp=tmp_path)
        assert code == 0, f"the real {name} survey failed: {out}\n{err}"
        opened = json.loads(out)
        assert opened["ok"] is True, opened
        run_id = opened["run_id"]
        record_run = run_read(one, run_id)
        assert record_run is not None
        assert not record_run.get("repository"), (name, record_run)
        _forged(one, run_id)
        measured = gate_ingest.measure(one, "", run_id, wait=0)
        assert measured["ok"] is False, (name, measured)
        assert measured["error"] == expected, (name, measured)
        ended = run_end(one, run_id)
        assert ended.get("ended"), (name, ended)

    # The hub-level kind: on a hub whose specification is approved the
    # hub-level survey itself is refused before a run opens (the round
    # co-final-product-298's ORCH-1567 refusal — exit 1, ok false, no run
    # id, the sentence); what this test held of the GATE — a hub-level
    # run's record forged to the amendment refused with the approval words
    # — is held through a run opened by ``vsdd.state.locks.run_begin``,
    # as the death world of the round opens one.
    one, one_key = _approved_hub(tmp_path, "forged-hub-level",
                                 "co-final-product-209-r2-forged-hub-level")
    code, out, err = hub_vsdd(one, "survey", "ingest", "--json",
                              key=hub_caller(one, session=one_key),
                              tmp=tmp_path)
    assert code == 1, f"the hub-level survey after the approval: {out}\n{err}"
    refused = json.loads(out)
    assert refused["ok"] is False, refused
    assert refused["run_id"] == "", refused
    assert ("the specification is approved: a hub-level ingest cannot be "
            "measured now" in refused["error"]), refused
    from tests.unit.hub_project import SESSION
    from vsdd.state import hub as SH
    from vsdd.state import locks
    from vsdd.state.cycles import STANDING

    site = SH.site(one, "")
    hub_run_id = locks.run_begin(
        one, scope=SH.scopes(one, site)[0], workflow="ingest", subject="",
        session=SESSION, cycle=STANDING, repository="", stories=[],
    )["run"]["id"]
    record_run = run_read(one, hub_run_id)
    assert record_run is not None
    assert not record_run.get("repository"), record_run
    _forged(one, hub_run_id)
    measured = gate_ingest.measure(one, "", hub_run_id, wait=0)
    assert measured["ok"] is False, measured
    assert measured["error"] == expected, measured
    # the opened run is ended, as the other kinds' runs are (the pass
    # co-final-product-298-r2-2: the hub-level kind left the loop and lost
    # its end)
    ended = run_end(one, hub_run_id)
    assert ended.get("ended"), ended

    # The control: the store's own true in the member's own record — the
    # record the script frames for a member's own ingest — measures, as
    # today: the pending answer of the wait-zero call names no refusal.
    # The member whose own run it opens is a member added after the
    # hub-level run (a member the run measured is baselined by its close,
    # co-final-product-278).
    _later_member(tmp_path, hub)
    code, out, err = hub_vsdd(hub, "survey", "ingest", "--repo", "db",
                              "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real member survey failed: {out}\n{err}"
    opened = json.loads(out)
    record_run = run_read(hub, opened["run_id"])
    assert record_run is not None
    assert record_run.get("amendment") is True, record_run
    assert record_run.get("repository") == "db", record_run
    measured = gate_ingest.measure(hub, "", opened["run_id"], wait=0)
    assert _APPROVED_WORDS not in json.dumps(measured), measured


def test_the_hub_level_run_after_the_approval_is_refused(tmp_path: Path) -> None:
    """(3a) 'and of no other': on a hub whose specification is approved the
    hub-level survey is refused before a run opens (the round
    co-final-product-298's ORCH-1567 refusal: exit 1, ok false, no run id,
    the sentence); what this test held of the GATE — a hub-level run's
    record, its amendment the store's own false, refused by
    ``gate_ingest.measure`` with the approval words, and its checkpoint
    answering exit 1 with them — is held through a run opened by
    ``vsdd.state.locks.run_begin``, as the death world of the round opens
    one; the amendment's exemption is a member's run's alone."""
    from vsdd.gates import gate_ingest
    from vsdd.state.decisions import settle_decision
    from vsdd.state.runs import run_read
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    hub = _hub(tmp_path, "approved-hub-level-refusal")
    key = hub_caller(hub, session="co-final-product-209-hub-level-refusal")
    code, out, err = hub_vsdd(hub, "survey", "ingest", "--json",
                              key=key, tmp=tmp_path)
    assert code == 0, f"the real hub-level survey failed: {out}\n{err}"
    opened = json.loads(out)
    hub_run = opened["run_id"]
    _close_arrangement(hub, hub_run, opened.get("head") or "", "",
                       ("api", "web"))
    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", hub_run,
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real hub-level checkpoint failed: {out}\n{err}"
    settle_decision(hub, "spec@_standing", "approve", [], "", "session-209")

    # The next hub-level survey is refused before a run is opened
    # (ORCH-1567's rule (1)).
    code, out, err = hub_vsdd(hub, "survey", "ingest", "--json",
                              key=key, tmp=tmp_path)
    assert code == 1, f"the second hub-level survey: {out}\n{err}"
    second = json.loads(out)
    assert second["ok"] is False, second
    assert second["run_id"] == "", second
    assert ("the specification is approved: a hub-level ingest cannot be "
            "measured now" in second["error"]), second

    # The gate's own refusal of a hub-level run stands: the run opened by
    # the locks' ``run_begin`` — the death world's way in — carries the
    # store's own amendment false (the survey stamps the amendment on a
    # member's run alone), and the gate asks its refusal of it as on the
    # base.
    from tests.unit.hub_project import SESSION
    from vsdd.state import hub as SH
    from vsdd.state import locks
    from vsdd.state.cycles import STANDING

    site = SH.site(hub, "")
    run_id = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="ingest", subject="",
        session=SESSION, cycle=STANDING, repository="", stories=[],
    )["run"]["id"]
    record_run = run_read(hub, run_id)
    assert record_run is not None
    assert record_run.get("amendment") is False, record_run

    measured = gate_ingest.measure(hub, "", run_id, wait=0)
    assert measured["ok"] is False, measured
    assert _APPROVED_WORDS in str(measured.get("error", "")), measured

    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                              "--json", key=key, tmp=tmp_path)
    assert code != 0, out
    held = json.loads(out)
    assert held["ok"] is False, held
    assert _APPROVED_WORDS in held["error"], held


def test_the_hub_level_run_keeps_its_close(tmp_path: Path) -> None:
    """The control, real commands: the hub-level run closes as on the
    base — after the records ``needs_human``, the one ``spec`` decision."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    hub = _hub(tmp_path, "hub-level-control")
    key = hub_caller(hub, session="co-final-product-209-hub-level")
    code, out, err = hub_vsdd(hub, "survey", "ingest", "--json",
                              key=key, tmp=tmp_path)
    assert code == 0, f"the real hub-level survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["config"]["frame"]["mode"] == "project", opened
    hub_run, hub_head = opened["run_id"], opened.get("head") or ""
    _close_arrangement(hub, hub_run, hub_head, "", ("api", "web"))
    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", hub_run,
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real hub-level checkpoint failed: {out}\n{err}"
    closed = json.loads(out)
    assert closed["status"] == "needs_human", closed
    assert [one["id"] for one in closed["decisions"]] == ["spec"], closed


# ----------------------------------------------------- the script's subject (2a)


def _member_answers(tmp_path: Path, hub: Path, key: str) -> list[dict]:
    """The real member survey's answer, with the gate and the close
    answers beside it: one replay's relays."""
    from tests.unit.hub_project import vsdd as hub_vsdd

    code, out, err = hub_vsdd(hub, "survey", "ingest", "--repo", "api",
                              "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real member survey failed: {out}\n{err}"
    survey = json.loads(out)
    assert survey["ok"] is True, survey
    gate = {
        "ok": True, "error": "", "gate": "ingest", "subject": "ingest",
        "passed": True, "sha": survey.get("head") or "", "evidence": "round",
        "failures": [],
        "metrics": {"share": 1.0, "threshold": 0.8, "uncited": [],
                    "uncited_total": 0, "baseline": {"parts": {}}},
    }
    given = {"ok": True, "error": "", "status": "needs_human",
             "progress": True, "decisions": ["spec"], "next": {"kind": ""}}
    return [{"command": "survey ingest", "result": survey},
            {"command": "gate ingest", "result": gate},
            {"command": "checkpoint ingest", "result": given}]


def test_the_scripts_steps_carry_the_member_name(tmp_path: Path) -> None:
    """(2a) through the shipped script, replayed by its own scenario
    harness with the real member survey's answer: every step the script
    makes carries the member's name as its subject, and the run's own
    result answers it."""
    from tests.unit.hub_project import caller as hub_caller

    hub = _hub(tmp_path, "replay-member")
    key = hub_caller(hub, session="co-final-product-209-replay")
    answers = _member_answers(tmp_path, hub, key)
    dumped = _replay(tmp_path, answers, {"guidance": "w", "repo": "api"})
    assert dumped["error"] is None, str(dumped["error"])
    assert dumped["result"]["subject"] == "api", dumped["result"]
    steps = [c["result"]["step"] for c in dumped["calls"] if "step" in c["result"]]
    assert steps, "the replay made no step records"
    for step in steps:
        assert step["subject"] == "api", (step["name"], step["subject"])


def test_the_script_keeps_the_other_subjects(tmp_path: Path) -> None:
    """The bound, through the shipped script: a hub-level run's steps keep
    ``''`` and a reference run's keep the clone's name."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    hub = _hub(tmp_path, "replay-bound")
    key = hub_caller(hub, session="co-final-product-209-bound")

    code, out, err = hub_vsdd(hub, "survey", "ingest", "--json",
                              key=key, tmp=tmp_path)
    assert code == 0, f"the real hub-level survey failed: {out}\n{err}"
    survey = json.loads(out)
    gate = {
        "ok": True, "error": "", "gate": "ingest", "subject": "ingest",
        "passed": True, "sha": survey.get("head") or "", "evidence": "round",
        "failures": [],
        "metrics": {"share": 1.0, "threshold": 0.8, "uncited": [],
                    "uncited_total": 0, "baseline": {"parts": {}}},
    }
    given = {"ok": True, "error": "", "status": "needs_human",
             "progress": True, "decisions": ["spec"], "next": {"kind": ""}}
    dumped = _replay(tmp_path, [
        {"command": "survey ingest", "result": survey},
        {"command": "gate ingest", "result": gate},
        {"command": "checkpoint ingest", "result": given},
    ], {"guidance": "w"})
    steps = [c["result"]["step"] for c in dumped["calls"] if "step" in c["result"]]
    assert steps, "the hub-level replay made no step records"
    for step in steps:
        assert step["subject"] == "", (step["name"], step["subject"])

    # A reference run keeps its clone's name — on a hub of its own, the
    # replayed run's real survey leaving its run live.
    from tests.unit import state_fixtures

    reference_hub = _hub(tmp_path, "replay-reference")
    subprocess.run(
        ["git", "-C", str(reference_hub), "worktree", "add",
         ".reference/libfoo", "HEAD"],
        check=True, capture_output=True, text=True, timeout=60,
        env=state_fixtures.git_env(),
    )
    reference_key = hub_caller(reference_hub,
                               session="co-final-product-209-reference")
    code, out, err = hub_vsdd(reference_hub, "survey", "ingest", "--subject",
                              "libfoo", "--json", key=reference_key,
                              tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    reference = json.loads(out)
    assert reference["config"]["frame"]["mode"] == "reference", reference
    # A reference run asks no gate relay: the survey's answer, then the
    # close's.
    dumped = _replay(tmp_path, [
        {"command": "survey ingest", "result": reference},
        {"command": "checkpoint ingest", "result": given},
    ], {"guidance": "w", "as": "reference", "source": "libfoo"})
    assert dumped["error"] is None, str(dumped["error"])
    assert dumped["result"]["subject"] == "libfoo", dumped["result"]
    steps = [c["result"]["step"] for c in dumped["calls"] if "step" in c["result"]]
    assert steps, "the reference replay made no step records"
    for step in steps:
        assert step["subject"] == "libfoo", (step["name"], step["subject"])
