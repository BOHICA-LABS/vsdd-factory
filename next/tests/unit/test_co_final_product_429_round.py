"""The round co-final-product-429's own tests (the close-out's last round).

co-final-product-429-C1-1 (caused by the ORCH-2042 round's answer): the
split's guard reads each member's baseline record through the one reader,
:func:`vsdd.state.surveys.feature.members_without_baseline`, asked once,
so the gate answers what the survey, the route and the feature
precondition answer; a record that fails its shape, or a store fault of
the reader, is a typed refusal of the gate, never an internal error. Red
first through the real ``vsdd repos split`` at a hub of two members, in
the two cells the ORCH-2042 finding laid (the builders of
co-final-product-284's cells are the model): a member baselined by an
import closed with its record, and a member whose standing ingest
closure a hand closed with no record.

The synthesize row of gates/hubdue.py asks the same one reader since
ORCH-2206, as
test_the_synthesize_row_asks_the_one_reader_whether_a_member_holds_its_baseline
holds; :func:`vsdd.state.hub.baselined` stays the closure-alone read
the brown proof's judge asks (ruling H4)."""

from __future__ import annotations

import json
from pathlib import Path

from tests.unit.hub_run_project import (
    SESSION,
    git_identity,  # noqa: F401  (autouse: the identity of every commit below)
    vsdd,
)

_SUBSYSTEM = """\
---
id: {sid}
title: The {member} subsystem
status: active
depends_on: ""
repo: {member}
---

The {member} member's subsystem, active at the hub.
"""


def _close(hub: Path, workflow: str, subject: str) -> None:
    from vsdd.state.cycles import STANDING, closure_update

    closure_update(hub, STANDING, workflow, subject,
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-12-07T23:00:00Z"}))


def _baseline_by_run(hub: Path, name: str, head: str) -> None:
    from vsdd.gates.baseline import create as bl_create

    bl_create(hub, "ingest", head=head, repo=name)
    _close(hub, "ingest", name)


def _baseline_by_import(hub: Path, name: str, head: str) -> None:
    from vsdd.gates.baseline import create as bl_create

    bl_create(hub, "import", head=head, repo=name)
    _close(hub, "import", name)


def _hub_world(tmp_path: Path, cell: str) -> Path:
    """A hub of two members, api baselined by its own run everywhere, web
    baselined per the cell, only api named by an active subsystem (web is
    the member no active subsystem owns, so the synthesize row's baseline
    clause alone moves between the cells), and no ``spec`` decision
    standing — the repos gate's own ingest row is consulted."""
    from tests.unit.hub_project import make_hub
    from tests.unit.state_fixtures import spec_file
    from vsdd.state import hub as SH

    hub = make_hub(tmp_path)
    code, out, err = vsdd(hub, "config", "set", "branches.integration",
                          "main", key="", tmp=tmp_path)
    assert code == 0, (out, err)
    heads = SH.hub_heads(hub)
    _baseline_by_run(hub, "api", heads["api"])
    if cell == "control":
        _baseline_by_run(hub, "web", heads["web"])
    elif cell == "import-baselined":
        _baseline_by_import(hub, "web", heads["web"])
    elif cell == "hand-closed":
        _close(hub, "ingest", "web")  # a hand's close, no record
    _close(hub, "ingest", "")  # the hub's own ingest unit closed
    spec_file(hub, ".factory/specs/architecture/SS-01.md",
              _SUBSYSTEM.format(sid="SS-01", member="api"))
    return hub


def test_the_repos_gate_asks_the_one_reader_whether_a_member_holds_its_baseline(tmp_path):
    """The split's guard asks the one reader
    (co-final-product-429-C1-1; the reader since co-final-product-298),
    through the real ``vsdd repos split``: where web holds its baseline by
    an IMPORT closed with its record, the guard passes the ingest row —
    the same answer a hub whose member holds its baseline by its own run
    gets; where web's standing ingest closure a hand closed with no
    record, the guard names the member's own run
    (``run /vsdd-factory:ingest``). The one reader's answers both."""
    from vsdd.state.surveys.feature import members_without_baseline

    # the control first: web baselined by its own run, the split past the
    # ingest row
    hub = _hub_world(tmp_path / "control", "control")
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    error = json.loads(out)["error"]
    assert error.endswith("run /vsdd-factory:brief"), error
    assert members_without_baseline(hub) == ()

    # cell (1): web baselined by an import closed with its record — the
    # one reader, the route (K6) and the feature precondition hold the
    # member baselined, and the split's guard reads it the same way
    hub = _hub_world(tmp_path / "cell1", "import-baselined")
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    error = json.loads(out)["error"]
    assert error.endswith("run /vsdd-factory:brief"), error
    assert "run /vsdd-factory:ingest" not in error, error
    assert members_without_baseline(hub) == ()

    # cell (2): web's standing ingest closure a hand closed, no record —
    # the one reader names the member's own run, and the guard reads it
    hub = _hub_world(tmp_path / "cell2", "hand-closed")
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    error = json.loads(out)["error"]
    assert error.endswith("run /vsdd-factory:ingest"), error
    assert members_without_baseline(hub) == ("web",)


def test_the_synthesize_row_asks_the_one_reader_whether_a_member_holds_its_baseline(tmp_path):
    """ORCH-2206, the synthesize row's half: the route's ``synthesize`` row
    and ``vsdd status`` with it ask the one reader
    (:func:`vsdd.state.surveys.feature.members_without_baseline`), through
    the real ``vsdd status --json`` and ``vsdd survey multi --stage
    synthesize --json`` in the round's two cells: a member baselined by an
    import closed with its record holds the row (the answer the control's
    own-run baseline gets), and a member whose standing ingest closure a
    hand closed with no record owes its own run."""
    # the control: web baselined by its own run, the row and status read
    # the multi synthesis
    hub = _hub_world(tmp_path / "row-control", "control")
    code, out, err = vsdd(hub, "status", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    assert json.loads(out)["next"] == {
        "kind": "workflow", "command": "multi",
        "args": {"stage": "synthesize"}}, out

    # cell (1): web baselined by an import closed with its record — the
    # one reader holds the member, and the row with status read it (red
    # on `since`, where they answer a hub-level ingest)
    hub = _hub_world(tmp_path / "row-cell1", "import-baselined")
    code, out, err = vsdd(hub, "status", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    assert json.loads(out)["next"] == {
        "kind": "workflow", "command": "multi",
        "args": {"stage": "synthesize"}}, out
    code, out, err = vsdd(hub, "survey", "multi", "--stage", "synthesize",
                          "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    assert json.loads(out)["next"] == {
        "kind": "workflow", "command": "multi",
        "args": {"stage": "synthesize"}}, out

    # cell (2): web's standing ingest closure a hand closed, no record —
    # the one reader names the member's own run, and the row with status
    # read it (red on `since`, where they answer the multi synthesis)
    hub = _hub_world(tmp_path / "row-cell2", "hand-closed")
    code, out, err = vsdd(hub, "status", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    assert json.loads(out)["next"] == {
        "kind": "workflow", "command": "ingest", "args": {}}, out


def test_a_corrupt_member_closure_is_a_typed_refusal(tmp_path):
    """A member's closure file that does not parse is the gate's typed
    refusal (co-final-product-429-C2-1): exit 1, ok false, the sentence
    that names the store's fault and no flow — never ``internal error``."""
    from vsdd.state.cycles import STANDING, closure_path

    hub = _hub_world(tmp_path / "corrupt-closure", "control")
    Path(closure_path(hub, STANDING, "ingest", "web")).write_text(
        "{", encoding="utf-8")
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    error = data["error"]
    assert error.startswith(
        "repos split: no approved spec decision chose topology=split:"
        " the members' baselines cannot be read:"
    ), error
    assert "ingest.web.json" in error, error
    assert "/vsdd-factory" not in error, error
    assert "internal error" not in error, error


def test_a_corrupt_baseline_record_is_a_typed_refusal(tmp_path):
    """A member's baseline record that fails its shape is the gate's typed
    refusal (co-final-product-429-C1-1): exit 1, ok false, the sentence
    that names no flow — never ``internal error``, the raw fault the
    guard's one reader raises past a gate that catches only its own
    refusals."""
    from vsdd.state.cycles import STANDING, closure_update

    hub = _hub_world(tmp_path / "corrupt", "control")
    closure_update(hub, STANDING, "ingest", "web",
                   lambda record: record.update({"baseline": {"kind": "summary"}}))
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION,
                          tmp=tmp_path)
    assert code == 1, (out, err)
    data = json.loads(out)
    assert data["ok"] is False, data
    error = data["error"]
    assert error.startswith(
        "repos split: no approved spec decision chose topology=split:"
        " the members' baselines cannot be read:"
    ), error
    assert "/vsdd-factory" not in error, error
    assert "internal error" not in error, error
