"""The round co-final-product-447's own tests (the close-out's last round).

ORCH-2239's resolution, measured on the base fe66fd2c and pinned here
(2026-12-10): at a hub whose members hold their baselines and where no
specification decision stands, `vsdd repos split` names the brief flow while
`vsdd status` and the route name the multi workflow's ``synthesize`` stage,
and the two answers are ruled as designed — the split's mandate is an
approved `spec` decision choosing ``topology=split``, the brief flow is the
walk that builds one, and behind the settled approval the split runs. No
product line changed for it; the sentence that says the two answers' sense
stands on rewrite/spec/commands/repos-split.md (the page after the guard's
tail paragraph).

The world is the kept play's control world
(tests/unit/test_co_final_product_429_round.py::_hub_world, cell
``control``, rebuilt here on the shared helpers): both members baselined by
their own ingest closed with its record, one active subsystem, no `spec`
decision standing. Every step of the walk runs the real command surface
(:func:`tests.unit.hub_run_project.vsdd`), the decides as a person (no
session marker; the in-process dispatcher takes the person's terminal), a
session marker beside every read the workflow driver would carry. The walk's
own last mile is walked really, not stood in (co-final-product-447-C1-1):
the `spec` run's review and checks steps are recorded, the review verdict is
stood in as converged and the `spec` gate as passing, and the close's exit 0
opens the decision the split then names and the person settles typed.
"""

from __future__ import annotations

import json

from tests.unit.hub_project import make_hub
from tests.unit.hub_run_project import (
    SESSION,
    git_identity,  # noqa: F401  (autouse: the identity of every commit below)
    vsdd,
)
from tests.unit.survey_plan_project import (
    plan_review_ok,  # noqa: F401  (autouse: the review verdict stands in converged)
    step_record,
)
from tests.unit.state_fixtures import spec_file

_SUBSYSTEM = """\
---
id: SS-01
title: The api subsystem
status: active
depends_on: ""
repo: api
---

The api member's subsystem, active at the hub.
"""


def _close(hub, workflow: str, subject: str) -> None:
    from vsdd.state.cycles import STANDING, closure_update

    closure_update(hub, STANDING, workflow, subject,
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-12-10T00:00:00Z"}))


def _baseline(hub, name: str, how: str) -> None:
    from vsdd.gates.baseline import create as bl_create
    from vsdd.state import hub as SH

    heads = SH.hub_heads(hub)
    bl_create(hub, how, head=heads[name], repo=name)
    _close(hub, how, name)


def _hub_world(tmp_path) -> object:
    """The kept play's control world: a hub of two members, both baselined
    by their own ingest closed with its record, the hub's own ingest unit
    closed, one active subsystem owned by ``api``, and no `spec` decision
    standing — the state ORCH-2239's disagreement lives in."""
    hub = make_hub(tmp_path)
    code, out, err = vsdd(hub, "config", "set", "branches.integration",
                          "main", key="", tmp=tmp_path)
    assert code == 0, (out, err)
    _baseline(hub, "api", "ingest")
    _baseline(hub, "web", "ingest")
    _close(hub, "ingest", "")  # the hub's own ingest unit closed
    spec_file(hub, ".factory/specs/architecture/SS-01.md", _SUBSYSTEM)
    return hub


def test_the_brief_walk_leads_from_the_splits_refusal_to_the_split(
        tmp_path, monkeypatch):
    """ORCH-2239, the (b) ruling's measure: the split's refusal names the
    brief flow, the brief flow's walk is accepted step by step and names
    the walk's own next true step at the guard, and behind the settled
    ``topology=split`` approval the split runs — nobody is sent nowhere."""
    hub = _hub_world(tmp_path)

    # the disagreement as the finding states it: the route names the multi
    # synthesis while the split names the brief flow
    code, out, err = vsdd(hub, "status", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    assert json.loads(out)["next"] == {
        "kind": "workflow", "command": "multi",
        "args": {"stage": "synthesize"}}, out
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    error = json.loads(out)["error"]
    assert error.endswith("run /vsdd-factory:brief"), error

    # the brief flow's walk, every step accepted when typed
    code, out, err = vsdd(hub, "new", "brief", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    code, out, err = vsdd(hub, "checkpoint", "brief", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 0, (out, err)
    answer = json.loads(out)
    assert answer["ok"] is True, answer
    assert answer["cycle"] == "product-1", answer

    # while the brief decision stands open the guard names its settlement
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    error = json.loads(out)["error"]
    assert error.endswith("vsdd decide brief approve"), error

    # the person settles the brief at the checkpoint's own remedy (a
    # person's call: no session marker)
    code, out, err = vsdd(hub, "decide", "brief", "approve", tmp=tmp_path)
    assert code == 0, (out, err)

    # the walk's next true step is the spec survey, and the survey accepts
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    error = json.loads(out)["error"]
    assert error.endswith("run /vsdd-factory:spec"), error
    code, out, err = vsdd(hub, "survey", "spec", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 0, (out, err)
    run_id = json.loads(out)["run_id"]
    assert run_id, out

    # the walk's own last mile is the real close (co-final-product-447-C1-1,
    # part 3): the `spec` run's review and checks steps stand, the review
    # verdict is stood in as converged (the autouse ``plan_review_ok``) and
    # the `spec` gate answers passed, and the close exits 0 — its close rule
    # opens the `spec` decision, no stand-in of the store beneath it. The
    # steps are recorded while the run is live: a close, partial or whole,
    # ends the run, and an ended run stores nothing.
    step_record(hub, run_id, "review", workflow="spec", subject="")
    step_record(hub, run_id, "checks", workflow="spec", subject="")

    def passing(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": True, "state": "ok", "error": ""}

    from vsdd.state import gate_evidence

    monkeypatch.setitem(gate_evidence._REGISTERED, "spec", passing)
    code, out, err = vsdd(hub, "checkpoint", "spec", "--run", run_id,
                          key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    close_answer = json.loads(out)
    assert close_answer["status"] == "needs_human", close_answer
    assert [row["kind"] for row in close_answer["decisions"]] == ["spec"], \
        close_answer

    # the close ends the run, and the route's own step is now the open
    # decision, named for the person to settle
    code, out, err = vsdd(hub, "status", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    after = json.loads(out)
    assert after["locks"] == [], after
    assert after["next"]["kind"] == "human", after
    assert after["next"]["args"]["reason"].startswith("the decisions:"), after

    # the split names the decision the close opened, for the person to
    # settle at the guard's own remedy
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    error = json.loads(out)["error"]
    assert error.endswith("vsdd decide spec approve topology=split"), error

    # behind the settled mandate the split runs: the walk led somewhere
    code, out, err = vsdd(hub, "decide", "spec", "approve", "topology=split",
                          tmp=tmp_path)
    assert code == 0, (out, err)
    code, out, err = vsdd(hub, "status", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    settled = json.loads(out)
    assert settled["next"] == {
        "kind": "workflow", "command": "multi",
        "args": {"stage": "synthesize"}}, settled
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 0, (out, err)
    answer = json.loads(out)
    assert answer["ok"] is True, answer
    assert [row["name"] for row in answer["repos"]] == ["api", "web"], answer
