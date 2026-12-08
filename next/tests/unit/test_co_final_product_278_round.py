"""The round co-final-product-278 (ORCH-1442, ORCH-1445).

ORCH-1442 (P3REQ-05's seam; the ruling of 2026-12-07 with its addition):
at a hub the one hub-level ingest run over every member baselines each
member — its checkpoint's close closes the standing ingest closure of every
member whose baseline record stands, reads whole by the record's own reader
and was taken at the member's present head — so after the recovered
baseline is approved the route answers `multi` (stage synthesize) and never
`ingest` again. ORCH-1445: the drive skill names the decision's own choices
as its packet lists them and no example of its own. The hub worlds are
played through the real survey, checkpoint and status (the review verdict
stands in converged by the suite's device, the module-local twin of
survey_plan_project.plan_review_ok: no agent runs); the judge's check of
the brownfield proof (B11, ``check_hub_ingested_both``) is called on the
world the product alone built.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import textwrap
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.unit.hub_project import caller, clone_member, make_hub
from tests.unit.story_ready import run_vsdd

NEXT = Path(__file__).resolve().parents[2]

_MAP = ("The blade: `repos/api/app.py` and `repos/api/readme.md`.\n"
        "The other: `repos/web é/app.py` and `repos/web é/readme.md`.\n")
_API_MAP = "The blade: `repos/api/app.py` and `repos/api/readme.md`.\n"


@pytest.fixture()
def plan_review_ok_local(monkeypatch):
    """Module-local twin of survey_plan_project.plan_review_ok
    (WR-survey-build-4): the close is the verdict's; the checkpoints here
    stand the ingest review verdict in converged so the close mechanics are
    what the tests exercise. "scenarios" keeps the real verdict."""

    import vsdd.state as state_pkg
    from vsdd.state import verdicts as _verdicts

    real = _verdicts.verdict
    converged = {"outcome": "converged", "reason": "clean", "head": "h0",
                 "blocking": [], "advisory": [], "deferred": [],
                 "dismissed": [], "coverage_missing": []}

    def fake(project, subject, workflow="story", **_waivers):
        if workflow in ("plan", "spec", "ingest", "feature") and subject != "scenarios":
            return dict(converged, subject=subject)
        return real(project, subject, workflow=workflow)

    _verdicts.verdict = fake
    yield
    _verdicts.verdict = real
    # ORCH-263: lift the fake from the package's flat name, so nothing of it
    # outlives the test.
    state_pkg.__dict__.pop("verdict", None)


def _configure(hub, tmp_path) -> None:
    for key, value in (("commands.test", "echo '<testsuite/>' > report.xml"),
                       ("commands.test_report", "junit:report.xml")):
        code, out, err = run_vsdd(hub, "config", "set", key, value,
                                  environ={"HOME": str(tmp_path / "home")})
        assert code == 0, (out, err)


def _survey(hub, key, tmp_path, *args: str) -> dict:
    environ = {"HOME": str(tmp_path / "home"), "VSDD_CALLER": key}
    code, out, err = run_vsdd(hub, "survey", "ingest", "--wait", "180",
                              "--json", *args, environ=environ)
    assert code == 0, f"the real survey failed: {out}\n{err}"
    return json.loads(out)


def _checkpoint(hub, key, tmp_path, run_id: str) -> dict:
    environ = {"HOME": str(tmp_path / "home"), "VSDD_CALLER": key}
    code, out, err = run_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "180", "--json", environ=environ)
    return code, json.loads(out)


def _analyse(hub, text: str = _MAP) -> None:
    analysis = hub / ".factory" / "analysis" / "codebase"
    analysis.mkdir(parents=True, exist_ok=True)
    (analysis / "map.md").write_text(text, encoding="utf-8")


def _plant_review(hub, run_id: str, head: str) -> None:
    """The review stage's done record, stored through the real store — the
    step the shipped script's review loop runs, replayed as the seam tests
    replay their steps."""
    from tests.unit.caller_markers import shipped
    from vsdd.state import steps as steps_store

    steps_store.store_step(
        hub,
        {"step": {"run": run_id, "workflow": "ingest", "name": "review",
                  "subject": "", "method": "port-analysis", "attempt": 1},
         "status": "done", "summary": "", "head": head,
         "artifacts": [], "gates": [], "data": {}},
        "vsdd-factory:codebase-analyzer", head, origin=shipped(),
    )


def _closure(hub, workflow: str, subject: str) -> dict | None:
    from vsdd.state.cycles import STANDING, closure_read

    return closure_read(hub, STANDING, "ingest", subject)


def _heads(hub) -> dict:
    from vsdd.state import hub as SH

    return SH.hub_heads(hub)


def _status_next(hub, tmp_path) -> dict:
    code, out, err = run_vsdd(hub, "status", "--json",
                              environ={"HOME": str(tmp_path / "home")})
    assert code == 0, (out, err)
    return json.loads(out)["next"]


def _decide(hub, tmp_path, *tokens: str) -> tuple[int, str, str]:
    return run_vsdd(hub, "decide", *tokens, "--json",
                    environ={"HOME": str(tmp_path / "home")})


def test_the_hub_level_close_baselines_the_members(tmp_path, plan_review_ok_local):
    """ORCH-1442, the close's own cells (J5, J6): the hub-level ingest's
    close closes every member's standing closure whose baseline the run's
    gate took — the same ``closed`` stamp and the decision pointer, no
    other word — so ``SH.baselined`` reads each member, the approved hub
    answers `multi` (stage synthesize) and never `ingest` again, a member's
    own run is refused ('its baseline stands'), and the judge's check of
    the proof (B11) passes on the world the product alone built. The
    guard's cells: a member's own run and a single project move not."""
    hub = make_hub(tmp_path)
    _configure(hub, tmp_path)
    key = caller(hub)
    survey = _survey(hub, key, tmp_path)
    assert survey["ok"] is True and survey["run_id"], survey
    _analyse(hub)  # after the survey's own flush: the gates read it
    _plant_review(hub, survey["run_id"], _heads(hub)["api"])
    code, closed = _checkpoint(hub, key, tmp_path, survey["run_id"])
    assert code == 0, closed
    assert closed["status"] == "needs_human", closed

    hub_closure = _closure(hub, "ingest", "")
    assert hub_closure is not None and hub_closure["state"] == "closed"
    stamp = hub_closure["closed"]
    pointer = hub_closure.get("decision", "")
    for name in ("api", "web"):
        record = _closure(hub, "ingest", name)
        assert record is not None and record["state"] == "closed", (name, record)
        assert record["closed"] == stamp, (name, record)  # the one close's stamp
        assert record.get("decision", "") == pointer, (name, record)
        assert record["baseline"]["head"] == _heads(hub)[name], name

    from vsdd.state import hub as SH

    assert all(SH.baselined(hub, name) for name in ("api", "web"))
    code, out, err = _decide(hub, tmp_path, "spec", "approve")
    assert code == 0, (out, err)
    answer = _status_next(hub, tmp_path)
    assert answer["kind"] == "workflow" and answer["command"] == "multi", answer
    assert answer["args"] == {"stage": "synthesize"}, answer

    # the member's own run is refused: its baseline stands
    code, out, err = run_vsdd(hub, "survey", "ingest", "--repo", "api", "--json",
                              environ={"HOME": str(tmp_path / "home"),
                                       "VSDD_CALLER": key})
    assert code == 2, (out, err)
    assert "its baseline stands" in out, (out, err)

    # the judge's check of the proof, on the world the product alone built
    from tests.e2e.proofs.brown_checks import check_hub_ingested_both

    result = check_hub_ingested_both(SimpleNamespace(project=hub))
    assert result.ok is True, result.text

    # the guard's cells: a member's own run (a subject) and a single
    # project write nothing
    from vsdd.state.surveys.ingest import close_members_baselines

    before = {name: _closure(hub, "ingest", name) for name in ("api", "web")}
    close_members_baselines(SimpleNamespace(root=hub, subject="api", errors=[]))
    assert {name: _closure(hub, "ingest", name) for name in ("api", "web")} == before
    from tests.unit._repo import make_project

    single = make_project(tmp_path / "single")
    close_members_baselines(SimpleNamespace(root=single, subject="", errors=[]))
    standing = single / ".factory" / "cycles" / "_standing" / "units"
    assert not any(standing.glob("ingest*.json")), list(standing.glob("*.json"))


def test_a_member_whose_record_fails_stays_open_and_is_named(
        tmp_path, plan_review_ok_local):
    """ORCH-1442's (J2): the member whose record does not stand stays open
    and is named by the close's answer, while the member whose record
    stands closes — the route then answers `ingest --repo <the open one>`
    once another member's baseline stands. The head condition and the
    record-reader's refusals, read directly off the guard. The world is a
    hand-world of the kind (J5) keeps — a state the product cannot write
    (co-final-product-278-C1-5): the run begun here carries the hub level's
    subject with the gate scoped to the one member, a shape
    ``survey_begin`` never makes — the gate takes that member's record
    alone, so the other member's standing closure holds no record at all,
    which no survey of the product leaves behind."""
    hub = make_hub(tmp_path)
    _configure(hub, tmp_path)
    key = caller(hub)
    _analyse(hub, _API_MAP)
    from vsdd.gates import gate_ingest
    from vsdd.state import hub as SH
    from vsdd.state import locks
    from vsdd.state.cycles import STANDING, closure_update

    site = SH.site(hub, "")
    run_id = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="ingest", subject="",
        session="hub-round", cycle=STANDING, repository="api", stories=[],
    )["run"]["id"]
    measured = gate_ingest.measure(hub, "", run_id, wait=180)
    assert measured["ok"] is True and measured["passed"] is True, measured
    _plant_review(hub, run_id, _heads(hub)["api"])
    code, closed = _checkpoint(hub, key, tmp_path, run_id)
    assert code == 1, closed
    assert "the member web stays open" in closed["error"], closed

    assert SH.baselined(hub, "api") is True
    assert SH.baselined(hub, "web") is False
    code, out, err = _decide(hub, tmp_path, "spec", "approve")
    assert code == 0, (out, err)
    # the route's `args.repo` cell (the table's row, hub.route's widening of
    # the walk's done answer): the member that owes its baseline is named
    from vsdd.config import load

    answer = SH.route(hub, load(hub / ".factory" / "factory.toml"),
                      lambda: {"kind": "done", "command": "", "args": {}})
    assert answer["command"] == "ingest" and answer["args"] == {"repo": "web"}, answer
    # the status's own walk answers the amendment's ingest line as the
    # base answered it there. Its `args` are the walk-cure's cell
    # (co-final-product-278-C1-4: the walk's ingest row answers with
    # args.repo of the first unbaselined member from
    # state/surveys/feature.py::_standing_baseline and
    # state/hub.py::route — off this round's lines): only the command is
    # held here, in both the cured and the uncured state.
    answer = _status_next(hub, tmp_path)
    assert answer["command"] == "ingest", answer

    # the head condition and the reader's refusals, on the guard itself
    from vsdd.state.surveys.ingest import _baseline_shortcoming

    assert "does not stand" in _baseline_shortcoming(hub, "web")
    (hub / "repos" / "api" / "moved.txt").write_text("moved\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(hub / "repos" / "api"), "add", "-A"],
                   check=True, capture_output=True, text=True)
    subprocess.run(
        ["git", "-C", str(hub / "repos" / "api"),
         "-c", "user.email=factory@example.test", "-c", "user.name=Factory Test",
         "commit", "-qm", "the member moved"],
        check=True, capture_output=True, text=True)
    assert "the member's head is" in _baseline_shortcoming(hub, "api")
    # a record that fails the record's own reader
    def _corrupt(record: dict) -> None:
        record["baseline"]["head"] = "nothex"

    closure_update(hub, STANDING, "ingest", "api", _corrupt)
    assert "does not read whole" in _baseline_shortcoming(hub, "api")


def test_a_member_added_after_the_close_is_asked_for_its_own_run(
        tmp_path, plan_review_ok_local):
    """ORCH-1442's later member: a member the hub's file names after the
    close is never counted baselined — its own `ingest --repo <it>` is
    accepted, under the amendment, as today."""
    hub = make_hub(tmp_path)
    _configure(hub, tmp_path)
    key = caller(hub)
    survey = _survey(hub, key, tmp_path)
    _analyse(hub)
    _plant_review(hub, survey["run_id"], _heads(hub)["api"])
    _checkpoint(hub, key, tmp_path, survey["run_id"])
    code, out, err = _decide(hub, tmp_path, "spec", "approve")
    assert code == 0, (out, err)

    from vsdd.state import hub as SH

    clone_member(tmp_path, hub, "db", "repos/db")
    config_path = hub / ".factory" / "factory.toml"
    text = config_path.read_text(encoding="utf-8")
    assert "[[repo]]" in text
    text = (text.rstrip("\n")
            + "\n\n[[repo]]\nname = \"db\"\npath = \"repos/db\"\nurl = "
            + json.dumps(str(tmp_path / "seed-db.git"))
            + "\nbranches = {integration = \"main\", protected = [\"main\"], "
              "release = \"main\"}\n\n")
    config_path.write_text(text, encoding="utf-8")
    assert SH.baselined(hub, "db") is False
    environ = {"HOME": str(tmp_path / "home"), "VSDD_CALLER": key}
    code, out, err = run_vsdd(hub, "survey", "ingest", "--repo", "db",
                              "--wait", "180", "--json", environ=environ)
    assert code == 0, f"the later member's survey failed: {out}\n{err}"
    answer = json.loads(out)
    assert answer["ok"] is True and answer["subject"] == "db", answer


def _commit_in_member(hub, name: str, what: str) -> None:
    """One commit in a member's checkout: the member's head moves after the
    gate's take and before the checkpoint."""
    member = hub / "repos" / name
    (member / "moved.txt").write_text("moved\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(member), "add", "-A"],
                   check=True, capture_output=True, text=True)
    subprocess.run(
        ["git", "-C", str(member),
         "-c", "user.email=factory@example.test", "-c", "user.name=Factory Test",
         "commit", "-qm", what],
        check=True, capture_output=True, text=True)


def test_the_close_is_partial_while_a_members_head_is_off_its_record(
        tmp_path, plan_review_ok_local):
    """The close's own guard (co-final-product-278-C1-2): the members close
    only where the hub's own ``ingest`` unit reads closed after the
    built-in write. The gate's take has both records; the member's head
    moves before the checkpoint — the close's re-measure at the moved head
    does not count the coverage stage done, so the hub's own unit stays
    open, the close ends partial, and no member closes (a member counted
    baselined by a run that did not close is what (J6) forbids). Measured:
    the checkpoint answers ``partial`` with no error, and the status
    answers the hub-level `ingest`, never `multi`."""
    hub = make_hub(tmp_path)
    _configure(hub, tmp_path)
    key = caller(hub)
    survey = _survey(hub, key, tmp_path)
    _analyse(hub)
    from vsdd.gates import gate_ingest
    from vsdd.state import hub as SH

    measured = gate_ingest.measure(hub, "", survey["run_id"], wait=180)
    assert measured["ok"] is True and measured["passed"] is True, measured
    _commit_in_member(hub, "web é", "web moved after the take")
    _plant_review(hub, survey["run_id"], _heads(hub)["api"])
    code, closed = _checkpoint(hub, key, tmp_path, survey["run_id"])
    assert code == 0, closed
    assert closed["status"] == "partial", closed
    assert closed["error"] == "", closed

    hub_closure = _closure(hub, "ingest", "")
    assert hub_closure is not None and hub_closure["state"] != "closed", hub_closure
    for name in ("api", "web"):
        record = _closure(hub, "ingest", name)
        assert record is not None and record["state"] != "closed", (name, record)
        assert SH.baselined(hub, name) is False, name
    answer = _status_next(hub, tmp_path)
    assert answer["command"] != "multi", answer


def test_the_subject_guard_leaves_a_members_closure_to_the_hubs_checkpoint(
        tmp_path, plan_review_ok_local):
    """The hook's subject guard (co-final-product-278-C1-2): with a member's
    subject the hook writes nothing, even where that member's record stands
    at the member's present head; the hub-level checkpoint (subject ````,
    the frame's subject) is what closes the member. The open member closure
    is a state the product cannot write back to (the hand (J5) keeps):
    ``closure_update`` reopens web's closed closure, record standing."""
    hub = make_hub(tmp_path)
    _configure(hub, tmp_path)
    key = caller(hub)
    survey = _survey(hub, key, tmp_path)
    _analyse(hub)
    _plant_review(hub, survey["run_id"], _heads(hub)["api"])
    code, closed = _checkpoint(hub, key, tmp_path, survey["run_id"])
    assert code == 0, closed
    from vsdd.state.cycles import STANDING, closure_update
    from vsdd.state.surveys.ingest import close_members_baselines

    def reopen(record: dict) -> None:
        record["state"] = "open"
        record.pop("closed", None)
        record.pop("decision", None)

    closure_update(hub, STANDING, "ingest", "web", reopen)
    assert _closure(hub, "ingest", "web")["state"] == "open"

    def hook(subject: str) -> None:
        close_members_baselines(SimpleNamespace(root=hub, subject=subject,
                                                errors=[]))

    hook("web")
    assert _closure(hub, "ingest", "web")["state"] == "open"
    hook("api")
    assert _closure(hub, "ingest", "web")["state"] == "open"
    hook("")  # the frame's subject: the hub
    closed_again = _closure(hub, "ingest", "web")
    assert closed_again["state"] == "closed", closed_again
    assert closed_again.get("decision", ""), closed_again


def test_the_death_between_the_writes_heals_at_the_next_checkpoint(
        tmp_path, plan_review_ok_local):
    """ORCH-1442's heal, (J3) as the addition replaced it: a death between
    the built-in closure write and the hook leaves the hub's unit closed
    and its members open; the next checkpoint of the ingest frame — one
    that closes nothing, the specification being approved — closes them.
    The route's answer is read before and after."""
    hub = make_hub(tmp_path)
    _configure(hub, tmp_path)
    key = caller(hub)
    _analyse(hub)
    from vsdd.gates import gate_ingest
    from vsdd.state import hub as SH
    from vsdd.state import locks
    from vsdd.state.cycles import STANDING

    site = SH.site(hub, "")
    run_id = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="ingest", subject="",
        session="hub-round", cycle=STANDING, repository="", stories=[],
    )["run"]["id"]
    measured = gate_ingest.measure(hub, "", run_id, wait=180)
    assert measured["ok"] is True and measured["passed"] is True, measured
    _plant_review(hub, run_id, _heads(hub)["api"])

    # the child that dies between the built-in closure write and the hook:
    # the machine's own closure step runs, the frame's hook never returns
    child = tmp_path / "dying_checkpoint.py"
    child.write_text(textwrap.dedent("""
        import os
        import sys

        sys.path.insert(0, sys.argv[4])
        import vsdd.state as state_pkg
        from vsdd.state import verdicts as _verdicts

        _real = _verdicts.verdict

        def _fake(project, subject, workflow="story", **_waivers):
            if workflow in ("plan", "spec", "ingest", "feature"):
                return {"outcome": "converged", "reason": "clean", "head": "h0",
                        "blocking": [], "advisory": [], "deferred": [],
                        "dismissed": [], "coverage_missing": [],
                        "subject": subject}
            return _real(project, subject, workflow=workflow)

        _verdicts.verdict = _fake
        state_pkg.__dict__["verdict"] = _fake
        from vsdd.state.surveys import ingest as ingest_module

        def _die(ctx):
            os._exit(9)

        ingest_module.checkpoint_closure = _die
        from vsdd.cli import dispatch

        code = dispatch.main(
            ["-C", sys.argv[1], "checkpoint", "ingest", "--run", sys.argv[2],
             "--wait", "180", "--json"],
            stdout=sys.stdout, stderr=sys.stderr, stdin_tty=True,
            environ={"HOME": sys.argv[3], "VSDD_CALLER": sys.argv[5]},
        )
        sys.exit(code)
    """).lstrip(), encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, "-B", str(child), str(hub), run_id,
         str(tmp_path / "home"), str(NEXT / "plugins" / "vsdd-factory" / "py"),
         caller(hub)],
        capture_output=True, text=True, timeout=120,
        env={**dict(os.environ), "PYTHONDONTWRITEBYTECODE": "1",
             "HOME": str(tmp_path / "home")},
    )
    assert proc.returncode == 9, (proc.returncode, proc.stdout, proc.stderr)

    # the built-in write stands, the hook never ran: the hub's unit closed,
    # the members' closures open, the spec decision open; the route waits
    # at the decision, at `multi` never
    hub_closure = _closure(hub, "ingest", "")
    assert hub_closure is not None and hub_closure["state"] == "closed"
    stamp = hub_closure["closed"]
    from vsdd.state import hub as SH

    assert not any(SH.baselined(hub, name) for name in ("api", "web"))
    before = _status_next(hub, tmp_path)
    assert before["command"] != "multi", before
    # the dead run's lock is the walk's first word; behind it the decision
    # waits (both lines name the person)
    assert before["kind"] == "human", before

    # the next checkpoint closes nothing — the specification is approved,
    # the ingest gate measures no more — and heals the members all the same
    code, out, err = _decide(hub, tmp_path, "spec", "approve")
    assert code == 0, (out, err)
    # a fresh marker: the dying child took the one the world began with
    key = caller(hub)
    code, closed = _checkpoint(hub, key, tmp_path, run_id)
    assert code == 1, closed
    assert "the specification is approved" in closed["error"], closed
    healed = _closure(hub, "ingest", "")
    assert healed["closed"] == stamp, healed  # the hub's unit was not rewritten
    for name in ("api", "web"):
        record = _closure(hub, "ingest", name)
        assert record is not None and record["state"] == "closed", (name, record)
        assert record["closed"] == stamp, (name, record)
    assert all(SH.baselined(hub, name) for name in ("api", "web"))
    answer = _status_next(hub, tmp_path)
    assert answer["command"] == "multi" and answer["args"] == {"stage": "synthesize"}, answer


def test_the_heal_names_the_member_whose_checkout_is_gone(
        tmp_path, plan_review_ok_local):
    """ORCH-1599: at the healing checkpoint — the hub's own ingest unit
    closed by an earlier checkpoint, a member still open — a member whose
    checkout is gone raises the hub's own error at ``SH.site``; the hook
    catches it beside the git error and answers the member's sentence, so
    the member stays open and is named by the checkpoint's own error, the
    member before it in the hub's order is still healed, and the
    checkpoint's status is what the built-in step wrote (`partial`), as on
    the base."""
    import shutil

    hub = make_hub(tmp_path)
    _configure(hub, tmp_path)
    key = caller(hub)
    survey = _survey(hub, key, tmp_path)
    _analyse(hub)
    _plant_review(hub, survey["run_id"], _heads(hub)["api"])

    # the child that dies between the built-in closure write and the hook:
    # the machine's own closure step runs, the frame's hook never returns
    child = tmp_path / "dying_checkpoint.py"
    child.write_text(textwrap.dedent("""
        import os
        import sys

        sys.path.insert(0, sys.argv[4])
        import vsdd.state as state_pkg
        from vsdd.state import verdicts as _verdicts

        _real = _verdicts.verdict

        def _fake(project, subject, workflow="story", **_waivers):
            if workflow in ("plan", "spec", "ingest", "feature"):
                return {"outcome": "converged", "reason": "clean", "head": "h0",
                        "blocking": [], "advisory": [], "deferred": [],
                        "dismissed": [], "coverage_missing": [],
                        "subject": subject}
            return _real(project, subject, workflow=workflow)

        _verdicts.verdict = _fake
        state_pkg.__dict__["verdict"] = _fake
        from vsdd.state.surveys import ingest as ingest_module

        def _die(ctx):
            os._exit(9)

        ingest_module.checkpoint_closure = _die
        from vsdd.cli import dispatch

        code = dispatch.main(
            ["-C", sys.argv[1], "checkpoint", "ingest", "--run", sys.argv[2],
             "--wait", "180", "--json"],
            stdout=sys.stdout, stderr=sys.stderr, stdin_tty=True,
            environ={"HOME": sys.argv[3], "VSDD_CALLER": sys.argv[5]},
        )
        sys.exit(code)
    """).lstrip(), encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, "-B", str(child), str(hub), survey["run_id"],
         str(tmp_path / "home"), str(NEXT / "plugins" / "vsdd-factory" / "py"),
         caller(hub)],
        capture_output=True, text=True, timeout=120,
        env={**dict(os.environ), "PYTHONDONTWRITEBYTECODE": "1",
             "HOME": str(tmp_path / "home")},
    )
    assert proc.returncode == 9, (proc.returncode, proc.stdout, proc.stderr)

    # the built-in write stands, the hook never ran: the hub's unit closed,
    # the members' closures open
    from vsdd.state import hub as SH

    hub_closure = _closure(hub, "ingest", "")
    assert hub_closure is not None and hub_closure["state"] == "closed"
    assert not any(SH.baselined(hub, name) for name in ("api", "web"))

    # the member's checkout is taken away; the healing checkpoint of the
    # dead run is typed again after the approval. A pause first: the hub's
    # stamp was written by the earlier checkpoint, and the healed members'
    # stamp must be readable as the one close's — the later minute of a
    # stamp made at the heal would be caught (ORCH-1601's second break)
    time.sleep(1.05)
    shutil.rmtree(hub / "repos" / "web é")
    code, out, err = _decide(hub, tmp_path, "spec", "approve")
    assert code == 0, (out, err)
    key = caller(hub)  # a fresh marker: the dying child took the first
    code, closed = _checkpoint(hub, key, tmp_path, survey["run_id"])
    assert code == 1, closed
    assert "the specification is approved" in closed["error"], closed
    # the hook's own sentence names the member whose checkout is gone, and
    # the status is the built-in step's, as on the base
    assert "the member web stays open" in closed["error"], closed
    assert "the member's checkout could not be read" in closed["error"], closed
    assert closed["status"] == "partial", closed
    assert _closure(hub, "ingest", "web")["state"] != "closed", closed
    healed = _closure(hub, "ingest", "api")
    assert healed["state"] == "closed", healed
    assert healed["closed"] == hub_closure["closed"], healed
    assert healed.get("decision", "") == hub_closure.get("decision", ""), healed
    assert SH.baselined(hub, "api") is True


def test_the_heal_names_the_member_whose_branch_is_gone(
        tmp_path, plan_review_ok_local):
    """ORCH-1745: the git half of the hook's catch, through the real
    commands. At the healing checkpoint of the dead run — the death in a
    child between the built-in closure write and the hook — a member whose
    integration branch is renamed away (its checkout stands) raises
    ``gitrun.GitError`` where the member's head is asked; the hook catches
    it beside the hub's own error and answers the member's sentence with
    git's own words in it, the checkpoint keeps the built-in step's
    ``partial`` status, and the other member is healed with the hub's stamp
    and decision pointer."""
    hub = make_hub(tmp_path)
    _configure(hub, tmp_path)
    key = caller(hub)
    survey = _survey(hub, key, tmp_path)
    _analyse(hub)
    _plant_review(hub, survey["run_id"], _heads(hub)["api"])

    # the child that dies between the built-in closure write and the hook:
    # the machine's own closure step runs, the frame's hook never returns
    child = tmp_path / "dying_checkpoint.py"
    child.write_text(textwrap.dedent("""
        import os
        import sys

        sys.path.insert(0, sys.argv[4])
        import vsdd.state as state_pkg
        from vsdd.state import verdicts as _verdicts

        _real = _verdicts.verdict

        def _fake(project, subject, workflow="story", **_waivers):
            if workflow in ("plan", "spec", "ingest", "feature"):
                return {"outcome": "converged", "reason": "clean", "head": "h0",
                        "blocking": [], "advisory": [], "deferred": [],
                        "dismissed": [], "coverage_missing": [],
                        "subject": subject}
            return _real(project, subject, workflow=workflow)

        _verdicts.verdict = _fake
        state_pkg.__dict__["verdict"] = _fake
        from vsdd.state.surveys import ingest as ingest_module

        def _die(ctx):
            os._exit(9)

        ingest_module.checkpoint_closure = _die
        from vsdd.cli import dispatch

        code = dispatch.main(
            ["-C", sys.argv[1], "checkpoint", "ingest", "--run", sys.argv[2],
             "--wait", "180", "--json"],
            stdout=sys.stdout, stderr=sys.stderr, stdin_tty=True,
            environ={"HOME": sys.argv[3], "VSDD_CALLER": sys.argv[5]},
        )
        sys.exit(code)
    """).lstrip(), encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, "-B", str(child), str(hub), survey["run_id"],
         str(tmp_path / "home"), str(NEXT / "plugins" / "vsdd-factory" / "py"),
         caller(hub)],
        capture_output=True, text=True, timeout=120,
        env={**dict(os.environ), "PYTHONDONTWRITEBYTECODE": "1",
             "HOME": str(tmp_path / "home")},
    )
    assert proc.returncode == 9, (proc.returncode, proc.stdout, proc.stderr)

    # the built-in write stands, the hook never ran: the hub's unit closed,
    # the members' closures open
    from vsdd.state import hub as SH

    hub_closure = _closure(hub, "ingest", "")
    assert hub_closure is not None and hub_closure["state"] == "closed"
    assert not any(SH.baselined(hub, name) for name in ("api", "web"))

    # the member's integration branch is renamed away; the healing
    # checkpoint of the dead run is typed again after the approval. A pause
    # first: the hub's stamp was written by the earlier checkpoint, and the
    # healed member's stamp must be readable as the one close's
    time.sleep(1.05)
    subprocess.run(["git", "-C", str(hub / "repos" / "web é"),
                    "branch", "-m", "main", "hidden-main"],
                   check=True, capture_output=True, text=True)
    code, out, err = _decide(hub, tmp_path, "spec", "approve")
    assert code == 0, (out, err)
    key = caller(hub)  # a fresh marker: the dying child took the first
    code, closed = _checkpoint(hub, key, tmp_path, survey["run_id"])
    assert code == 1, closed
    assert "the specification is approved" in closed["error"], closed
    # the hook's own sentence names the member whose branch is gone, with
    # git's own words in it, and the status is the built-in step's
    assert "the member web stays open" in closed["error"], closed
    assert "the member's checkout could not be read" in closed["error"], closed
    assert "git rev-parse" in closed["error"], closed
    assert "128" in closed["error"], closed
    assert closed["status"] == "partial", closed
    assert _closure(hub, "ingest", "web")["state"] != "closed", closed
    healed = _closure(hub, "ingest", "api")
    assert healed["state"] == "closed", healed
    assert healed["closed"] == hub_closure["closed"], healed
    assert healed.get("decision", "") == hub_closure.get("decision", ""), healed
    assert SH.baselined(hub, "api") is True


def test_a_fault_of_the_code_is_not_answered_as_a_members_sentence(
        tmp_path, monkeypatch):
    """ORCH-1745's second half: a fault of the code where the member's head
    is asked — neither a git error nor the hub's — is not swallowed into
    the member's sentence: ``_baseline_shortcoming`` raises it, where a
    catch widened to every error would answer the member's checkout as
    unreadable. The world is the gate's own take at a hub-level run: the
    members' baselines stand behind open closures, no checkpoint."""
    hub = make_hub(tmp_path)
    _configure(hub, tmp_path)
    from vsdd.gates import gate_ingest
    from vsdd.state import hub as SH
    from vsdd.state import locks
    from vsdd.state.cycles import STANDING

    site = SH.site(hub, "")
    run_id = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="ingest", subject="",
        session="round-1745", cycle=STANDING, repository="", stories=[],
    )["run"]["id"]
    measured = gate_ingest.measure(hub, "", run_id, wait=180)
    assert measured["ok"] is True, measured

    from vsdd.gates import hubgate
    from vsdd.state.surveys.ingest import _baseline_shortcoming

    # the world reaches the member's head: the record stands and reads
    # whole, the head is equal — no shortcoming on the base
    assert _baseline_shortcoming(hub, "api") == ""

    def blows(_site):
        raise RuntimeError("the planted fault of the code")

    monkeypatch.setattr(hubgate, "member_head", blows)
    with pytest.raises(RuntimeError):
        _baseline_shortcoming(hub, "api")


def _closed_hub(tmp_path, name: str) -> tuple[Path, str]:
    """The round's own road to a closed hub-level run: the real survey, the
    analysis, the review step's record and the checkpoint — which answers
    ``needs_human`` with the hub's and every member's standing closure
    closed and the specification's decision open."""
    hub = make_hub(tmp_path / name)
    _configure(hub, tmp_path)
    key = caller(hub)
    survey = _survey(hub, key, tmp_path)
    assert survey["ok"] is True and survey["run_id"], survey
    _analyse(hub)  # after the survey's own flush: the gates read it
    _plant_review(hub, survey["run_id"], _heads(hub)["api"])
    code, closed = _checkpoint(hub, key, tmp_path, survey["run_id"])
    assert code == 0, closed
    assert closed["status"] == "needs_human", closed
    return hub, key


def test_a_revise_or_a_drop_of_the_spec_returns_the_hub_to_its_ingest(
        tmp_path, plan_review_ok_local):
    """co-final-product-278-C1-1 (the ruling's (R2)), five worlds through
    the real survey, checkpoint, decide and status. After the hub-level
    close, (1) a settled `revise` of the specification or (2) a settled
    `drop` sends the hub to the walk's own answer — `status` next answers
    `ingest` with args {}, as the base and a single project do, never
    `multi {stage synthesize}` over a baseline the person did not approve.
    (3) An approval answers `multi {stage synthesize}`. (4) After the
    revise the ingest typed again — the hub-level survey, its analysis and
    review step, its checkpoint — and the approval: `multi {stage
    synthesize}`. (5) A synthesis stopped halfway after an approval — one
    subsystem written and committed under `.factory/specs/architecture`, no
    checkpoint, the decision reads `stale` — is still named: the stage is
    due unless the latest standing spec decision is settled `revise` or
    `rejected`."""
    # worlds (1) and (2): a revise and a drop of the specification
    for name, choice in (("revise", "revise"), ("drop", "drop")):
        hub, key = _closed_hub(tmp_path, name)
        if choice == "revise":
            code, out, err = _decide(hub, tmp_path, "spec", "revise", "--",
                                     "redo the recovery")
        else:
            code, out, err = _decide(hub, tmp_path, "spec", "drop")
        assert code == 0, (out, err)
        answer = _status_next(hub, tmp_path)
        assert answer["kind"] == "workflow" and answer["command"] == "ingest", (name, answer)
        assert answer["args"] == {}, (name, answer)

    # world (3): the approval keeps the synthesis due
    hub, key = _closed_hub(tmp_path, "approve")
    code, out, err = _decide(hub, tmp_path, "spec", "approve")
    assert code == 0, (out, err)
    answer = _status_next(hub, tmp_path)
    assert answer["command"] == "multi", answer
    assert answer["args"] == {"stage": "synthesize"}, answer

    # world (4): after the revise the ingest is typed again at the hub
    # level, its close opens the decision, and the approval is answered
    hub, key = _closed_hub(tmp_path, "retyped")
    code, out, err = _decide(hub, tmp_path, "spec", "revise", "--",
                             "redo the recovery")
    assert code == 0, (out, err)
    assert _status_next(hub, tmp_path)["command"] == "ingest"
    survey = _survey(hub, key, tmp_path)
    assert survey["ok"] is True and survey["subject"] == "", survey
    _analyse(hub)
    _plant_review(hub, survey["run_id"], _heads(hub)["api"])
    code, closed = _checkpoint(hub, key, tmp_path, survey["run_id"])
    assert code == 0, closed
    assert closed["status"] == "needs_human", closed
    code, out, err = _decide(hub, tmp_path, "spec", "approve")
    assert code == 0, (out, err)
    answer = _status_next(hub, tmp_path)
    assert answer["command"] == "multi", answer
    assert answer["args"] == {"stage": "synthesize"}, answer

    # world (5): the synthesis stopped halfway — one subsystem written and
    # committed, no checkpoint, the approval's decision reads `stale` — the
    # stage stays due (`stale` is no settled `revise` or `rejected`)
    hub, key = _closed_hub(tmp_path, "halfway")
    code, out, err = _decide(hub, tmp_path, "spec", "approve")
    assert code == 0, (out, err)
    architecture = hub / ".factory" / "specs" / "architecture"
    architecture.mkdir(parents=True, exist_ok=True)
    (architecture / "SS-06.md").write_text(
        "---\nid: SS-06\ntitle: \"The halfway synthesis\"\n"
        "status: active\nrepo: api\n---\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(hub), "add", "-A", "-f"],
                   check=True, capture_output=True, text=True)
    subprocess.run(
        ["git", "-C", str(hub), "commit", "-qm", "the synthesis's first subsystem"],
        check=True, capture_output=True, text=True)
    answer = _status_next(hub, tmp_path)
    assert answer["command"] == "multi", answer
    assert answer["args"] == {"stage": "synthesize"}, answer


def test_the_close_skips_a_member_closed_by_its_own_run(
        tmp_path, plan_review_ok_local):
    """ORCH-1601: the hook's skip of a member whose standing closure is
    closed already and the one close's stamp, held through the real
    commands on the top — the member closed by its own run (the road the
    co-final-product-209 round's tests play) keeps the close's own fields
    (state, the one `closed` stamp, the decision pointer) and is named by
    no error, its head moved by a commit since its baseline: the gate's
    take at the hub-level checkpoint refreshes its `baseline` to the
    member's present head, every other key of the closure equal; the other
    member is closed with the hub's `closed` stamp and decision pointer."""
    hub = make_hub(tmp_path)
    _configure(hub, tmp_path)
    key = caller(hub)
    _analyse(hub, _API_MAP)
    from vsdd.state.cycles import STANDING, closure_read
    from vsdd.state.decisions import settle_decision
    from tests.unit.test_co_final_product_209_round import (
        _close_arrangement,
        _open_member,
    )
    from tests.unit.hub_project import vsdd as hub_vsdd

    run_id, head = _open_member(tmp_path, hub, key, "api")
    _close_arrangement(hub, run_id, head, "api", ("api",))
    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real member checkpoint failed: {out}\n{err}"
    closed = json.loads(out)
    assert closed["status"] == "needs_human", closed
    own = closure_read(hub, STANDING, "ingest", "api")
    assert own is not None and own["state"] == "closed", own

    # a person's drop settles the decision the member's close opened (a
    # revise would open its successor, and the hub-level survey would wait
    # on it); the hub-level run then measures (not open, not approved) and
    # the member's head moves after its baseline — a commit that changes
    # `app.py`'s content, so the cited share stands (both members' files
    # cited)
    settle_decision(hub, "spec@_standing", "drop", [], "", "session-1601")
    member = hub / "repos" / "api"
    (member / "app.py").write_text("VALUE = 'api moved'\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(member), "add", "-A"],
                   check=True, capture_output=True, text=True)
    subprocess.run(
        ["git", "-C", str(member),
         "-c", "user.email=factory@example.test", "-c", "user.name=Factory Test",
         "commit", "-qm", "api moved after its close"],
        check=True, capture_output=True, text=True)
    _analyse(hub)
    hub_survey = _survey(hub, key, tmp_path)
    assert hub_survey["ok"] is True and hub_survey["subject"] == "", hub_survey
    _close_arrangement(hub, hub_survey["run_id"], hub_survey.get("head") or "",
                       "", ("api", "web"))
    code, out, err = hub_vsdd(hub, "checkpoint", "ingest",
                              "--run", hub_survey["run_id"], "--wait", "60",
                              "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real hub-level checkpoint failed: {out}\n{err}"
    # the hub-level checkpoint's own answer: the close's skip of the member
    # its own run closed is read here (co-final-product-278-r3-C1-3)
    hub_closed = json.loads(out)

    hub_closure = _closure(hub, "ingest", "")
    assert hub_closure is not None and hub_closure["state"] == "closed"
    # the member closed by its own run keeps the close's own fields byte
    # for byte — state, the one `closed` stamp and the decision pointer —
    # and is named by no error: the skip of a closed member and no second
    # stamp. (The gate's re-take at the hub-level checkpoint refreshes the
    # closure's `baseline` head to the member's moved head; the close's own
    # fields are what the hook may not rewrite.)
    after = closure_read(hub, STANDING, "ingest", "api")
    assert after is not None and after["state"] == "closed", after
    assert after["closed"] == own["closed"], after
    assert after.get("decision", "") == own.get("decision", ""), after
    # the sentence held key for key: of the closure's keys exactly
    # `baseline` differs — the gate's take wrote the member's moved head
    assert {key: value for key, value in after.items() if key != "baseline"} == (
        {key: value for key, value in own.items() if key != "baseline"}), after
    # the hub-level checkpoint's answer names no member and waits at the
    # decision: the closed member is said by no error of the hub's own
    # close
    assert hub_closed["status"] == "needs_human", hub_closed
    assert "the member api stays open" not in hub_closed["error"], hub_closed
    # the other member is closed with the hub's stamp and decision pointer
    record = closure_read(hub, STANDING, "ingest", "web")
    assert record is not None and record["state"] == "closed", record
    assert record["closed"] == hub_closure["closed"], record
    assert record.get("decision", "") == hub_closure.get("decision", ""), record
    from vsdd.state import hub as SH

    assert SH.baselined(hub, "api") is True
    assert SH.baselined(hub, "web") is True


def test_the_drive_skill_names_the_packets_choices_alone():
    """ORCH-1445: where the next step is a person's decision, the drive
    skill names the decision's own choices as its packet lists them — the
    lines under `How to decide` — and gives no example choice of its own;
    no choice word stands in the decisions row or in step 4 but as the
    packet's own heading. The choice words are the product's own, read from
    ``vsdd.state.decisions.KINDS`` — the first token of every choice's verb
    text, with `close` (the leg's word) — and matched whole and
    case-insensitively over the row and step 4 with the quoted heading
    `How to decide` taken out, so an unquoted example (“for example close,
    if the work is done”) is caught as well as a backticked one, and so is
    a product choice a hand-typed list would forget (`reject`, `open-spike`,
    `not-a-gap`)."""
    from vsdd.state.decisions import KINDS

    words = {"close"}  # the leg's own word: the driver stops on the leg
    for groups in KINDS.values():
        for groups_choices in groups.values():
            for choice in groups_choices:
                words.add(str(choice.verb).split()[0])
    # the walk is held by name, not by a count: later kinds join KINDS
    assert words, "the product's table named no choice word"
    for named in ("retry", "direct", "descope", "open-spike", "reject",
                  "not-a-gap"):
        assert named in words, named
    choices = re.compile(
        r"\b(" + "|".join(re.escape(word) for word in sorted(words)) + r")\b",
        re.IGNORECASE)
    text = (NEXT / "plugins" / "vsdd-factory" / "skills" / "drive"
            / "SKILL.md").read_text(encoding="utf-8")
    row = next(line for line in text.splitlines()
               if line.startswith("| `kind` is `human`; `next.args.decisions`"))
    step4 = next(line for line in text.splitlines() if line.startswith("4. "))
    for spot, label in ((row, "the decisions row"), (step4, "step 4")):
        assert "How to decide" in spot, (label, spot)
        assert "no example choice" in spot, (label, spot)
        body = spot.replace("`How to decide`", "")
        found = choices.search(body)
        assert found is None, (label, found.group(0) if found else "", spot)
