"""The close-out round co-final-product-63's own tests.

One entry, widen-survey-build-r6-C1-1: the ingest frame's gated stage
was measured for a reference ingest — the frame ``ingest`` with a
subject — though the script's ``coverage`` row is a project row
(workflows/ingest.js: ``modes: ['project']``) and the reference close
rule reads no gate. Two measured faces, both through the real commands
on a project of the shipped survey-plan fixtures with a clone under
``.reference/`` (scratch project, commit 09d01ebe, 2026-12-06):

--wait face  a reference run with both of its stages stored done,
            closed with ``--wait 0``, answered exit 1 over
            ``status: done`` with "the ingest gate has not answered:
            run `...` to measure it again" — the gate's line over a
            unit already closed. The row this round holds,
            ``state/surveys/row_stages.py::_gated_stages``, answers
            that line; with the row's skip the ``--wait 0`` checkpoint
            of the closed reference unit answers exit 0, ``ok: true``,
            an empty error and ``done``.
worse face  on a project whose specification is approved the reference
            survey is refused outright: exit 1, ``ok: false``, "the
            specification is approved: the ingest gate measures an
            existing codebase before its specification settles, not
            after". The refusal is measured before the fix and again
            after it: the gate's answer there is read by the frame's
            built-in stages reader, ``state/surveys/done.py::stages``
            (the survey's ``done`` step through
            ``state/surveys/steps.py::survey_done``).

The further pass (2026-12-06, the orchestrating session's rulings (V1)
to (V4)): the skip asks the frame's own mode, in one home —
``state/surveys/ingest.py::reference_run``, of the project root and the
subject, which ``_is_reference`` calls — at the head of the row and at
the done step (``done.stages``), which for a reference run answers the
done stages it gathered with state ``ok``, no gate measured and no
error; a hub member's project run, by ``--repo`` or by ``--subject``,
asks its gate exactly as on the base. The tests below play both faces
through the real ``bin/vsdd``: the approved-specification reference
world (red on the round's own mark, whose done step still measured the
gate), the reference run opened before the approval and closed after
it, the hub member's run whose checkpoint keeps the gate's answers, and
the reference run at a hub, beside the standing project-run bound.

The second pass (co-final-product-63-r2-C1-1): the two skip callers ask
``reference_run`` with ``unread=False``, so a run whose configuration does
not read is no reference to the skip and measures its gate as on the base
— the hub member's run whose ``factory.toml`` stops reading after the
survey keeps the gate's own line at its checkpoint.

The third pass (ORCH-967, co-final-product-63-r2-C2-1; the orchestrating
session's ruling of 16:01 on 2026-12-06, way (A) with (W7)): the skip is
a known reference's alone — one function,
``state/surveys/ingest.py::_reference_skip`` of the project root, the
subject and the run's id, which the row and the done step ask and nothing
else. A member's project run whose ``[[repo]]`` entry leaves the hub's
file after the run opened keeps its gate (by ``--repo``: the run record
names the member; by ``--subject``: no work tree stands under
``.reference/<subject>``), a link under ``.reference/`` to a member's own
folder — or to the project's own root — answers as the base asks its
gate, and the done step's half of the skip has a direct test of its own.

The confirm pass (2026-12-06, the confirm findings): the ``.git`` half of
the work-tree question has a test of its own — a plain folder under
``.reference/<subject>`` is no known reference; the arms of
``_reference_skip`` no command's answer reaches — a run record gone or
unreadable, the configuration stopping between the two reads, a member's
folder that cannot be resolved — have a direct test and a break row each;
and the (iii) leg outside ``.reference`` is pinned: a link whose real
path is a work tree under the hub's own root, under no member, asks the
gate as the base does.

The fourth round (ORCH-1046; the orchestrating session's ruling of 22:17
on 2026-12-06): the hub's ``.reference`` folder is read by its place —
the (iii) exemption compares with the hub's real root with the one name
``.reference`` behind it, never with the real path a link named
``.reference`` leads to — so a ``.reference`` that is itself a link into
the hub's own tree exempts nothing and its worlds answer as the base; a
link, or a chain of links, under ``.reference/`` to a real clone that
stands under the hub's own ``.reference/`` and in no member's tree stays
a known reference; condition (1)'s ``unread=False`` and the member loop's
comparison each have a direct test and a break row; and every return arm
of the skip is anchored in the table of breaks.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from tests.unit import state_fixtures, survey_plan_project as spp

_GATE_PENDING = "the ingest gate has not answered"
_APPROVED_WORDS = ("the specification is approved: the ingest gate measures "
                   "an existing codebase before its specification settles, not after")


def _reference_clone(root: Path) -> None:
    """The reference the frame's precondition asks for: one git worktree
    under ``.reference/libfoo``, as the script builds it."""
    subprocess.run(
        ["git", "-C", str(root), "worktree", "add", ".reference/libfoo", "HEAD"],
        check=True, capture_output=True, text=True, timeout=60,
        env=state_fixtures.git_env(),
    )


def _store_stage(root: Path, run_id: str, head: str, name: str, method: str) -> None:
    """One done record of the ingest, stored straight through the real
    store, as the shipped script's steps would write it."""
    from vsdd.state import steps as steps_store

    steps_store.store_step(
        root,
        {"step": {"run": run_id, "workflow": "ingest", "name": name,
                  "subject": "", "method": method, "attempt": 1},
         "status": "done", "summary": "", "head": head,
         "artifacts": [], "gates": [], "data": {}},
        "vsdd-factory:codebase-analyzer", head,
    )


def _open_reference_world(tmp_path: Path, name: str, *, approved: bool) -> tuple:
    """One project — its specification approved when ``approved`` — with a
    clone under ``.reference/libfoo`` and a reference run opened: answers
    ``(root, run id, head, key)``."""
    root = spp.make(tmp_path / name)
    if approved:
        spp.approve_spec(root)
    _reference_clone(root)
    key = spp.caller_key(root, session=f"co-final-product-63-{name}")

    code, out, err = spp.vsdd(root, "survey", "ingest", "--subject", "libfoo",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    survey = json.loads(out)
    assert survey["ok"] is True, survey
    run_id = survey["run_id"]
    assert run_id, survey
    assert survey["config"]["frame"]["mode"] == "reference", survey
    return root, run_id, survey.get("head") or "", key


@pytest.mark.parametrize("extra", [("0", ["--wait", "0"]),
                                   ("default", [])], ids=["wait-zero", "default-wait"])
def test_reference_checkpoint_closes_on_an_approved_specification(
        tmp_path: Path, extra: tuple) -> None:
    """The worse face, closed: on a project whose specification is
    approved the reference survey opens (exit 0, ``ok: true``, a run id,
    the frame's mode ``reference``), where the round's own mark refused
    with the gate's line; with a done port-analysis and a done
    disposition stored its checkpoint answers exit 0, ``ok: true``, an
    empty error, ``status: done`` and no decision — with ``--wait 0`` and
    with the default wait alike."""
    wait, wait_args = extra
    root, run_id, head, key = _open_reference_world(tmp_path, f"approved-{wait}",
                                                    approved=True)
    _store_stage(root, run_id, head, "port-analysis", "port-analysis")
    _store_stage(root, run_id, head, "disposition", "disposition")

    code, out, err = spp.vsdd(root, "checkpoint", "ingest", "--run", run_id,
                              *wait_args, "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real checkpoint failed: {out}\n{err}"
    closed = json.loads(out)
    assert closed["ok"] is True, closed
    assert closed["error"] == "", closed
    assert closed["status"] == "done", closed
    assert closed["decisions"] == [], closed
    answer = json.dumps(closed)
    assert _GATE_PENDING not in answer, closed
    assert _APPROVED_WORDS not in answer, closed


@pytest.mark.parametrize("extra", [("0", ["--wait", "0"]),
                                   ("default", [])], ids=["wait-zero", "default-wait"])
def test_reference_run_opened_before_the_approval_closes_after_it(
        tmp_path: Path, extra: tuple) -> None:
    """The reference run opened while the specification is unset and
    closed after the approval answers the approved world's checkpoint:
    exit 0, ``ok: true``, an empty error, ``status: done`` and no
    decision."""
    wait, wait_args = extra
    root = spp.make(tmp_path / f"opened-{wait}")
    _reference_clone(root)
    key = spp.caller_key(root, session=f"co-final-product-63-opened-{wait}")

    code, out, err = spp.vsdd(root, "survey", "ingest", "--subject", "libfoo",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    survey = json.loads(out)
    assert survey["ok"] is True, survey
    run_id = survey["run_id"]
    assert run_id, survey
    head = survey.get("head") or ""

    spp.approve_spec(root)
    _store_stage(root, run_id, head, "port-analysis", "port-analysis")
    _store_stage(root, run_id, head, "disposition", "disposition")

    code, out, err = spp.vsdd(root, "checkpoint", "ingest", "--run", run_id,
                              *wait_args, "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real checkpoint failed: {out}\n{err}"
    closed = json.loads(out)
    assert closed["ok"] is True, closed
    assert closed["error"] == "", closed
    assert closed["status"] == "done", closed
    assert closed["decisions"] == [], closed


def _hub_with_command_keys(tmp_path: Path, name: str) -> Path:
    """The hub with the two ``[commands]`` keys set as
    ``tests/unit/test_hub_state_frames.py`` sets them."""
    from tests.unit.hub_project import make_hub
    from tests.unit.story_ready import run_vsdd

    hub = make_hub(tmp_path / name)
    for key_, value in (("commands.test", "true"),
                        ("commands.test_report", "junit:report.xml")):
        code, out, err = run_vsdd(hub, "config", "set", key_, value,
                                  environ={"HOME": str(tmp_path)})
        assert code == 0, (out, err)
    return hub


def test_hub_member_run_answers_its_gate_at_the_checkpoint(
        tmp_path: Path) -> None:
    """A hub member's project run, by ``--repo`` and by ``--subject``,
    keeps the gate's answers at its checkpoint (ORCH-902): nothing
    stored, ``checkpoint ingest --run <id> --wait 0 --json`` answers exit
    1, ``ok: false`` and the pending gate's line with its retry — the
    base's answer, which the round's own mark lost (there the checkpoint
    answered exit 0, ``ok: true``, an empty error)."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    for spelling in (("--repo", "web"), ("--subject", "web")):
        hub = _hub_with_command_keys(tmp_path, "hub-" + "-".join(spelling))
        key = hub_caller(hub, session="co-final-product-63-hub-member")
        code, out, err = hub_vsdd(hub, "survey", "ingest", *spelling, "--json",
                                  key=key, tmp=tmp_path)
        assert code == 0, f"the real member survey failed: {out}\n{err}"
        opened = json.loads(out)
        assert opened["config"]["frame"]["mode"] == "project", opened
        assert opened["subject"] == "web", opened
        run_id = opened["run_id"]
        assert run_id, opened

        code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                                  "--wait", "0", "--json", key=key, tmp=tmp_path)
        assert code != 0, out
        held_ = json.loads(out)
        assert held_["ok"] is False, held_
        assert _GATE_PENDING in held_["error"], held_
        assert "checkpoint ingest" in held_["error"], held_


def test_hub_member_run_with_a_config_gone_invalid_answers_its_gate(
        tmp_path: Path) -> None:
    """A hub member's project run whose configuration stops reading after
    the survey keeps the gate's own answer at its checkpoint
    (co-final-product-63-r2-C1-1): ``factory.toml`` made invalid once the
    run is open, ``checkpoint ingest --run <id> --wait 0 --json`` answers
    exit 1, ``ok: false`` and an error that begins with the gate's own
    "the configuration is invalid" line — the base's answer, which the
    skip's fallback (``reference_run`` answering a reference for a
    configuration that does not read) lost: there the error began with the
    config reader's own line and the gate's was gone."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    hub = _hub_with_command_keys(tmp_path, "hub-config-gone")
    key = hub_caller(hub, session="co-final-product-63-unread")

    code, out, err = hub_vsdd(hub, "survey", "ingest", "--repo", "web", "--json",
                              key=key, tmp=tmp_path)
    assert code == 0, f"the real member survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["config"]["frame"]["mode"] == "project", opened
    run_id = opened["run_id"]
    assert run_id, opened

    (hub / ".factory" / "factory.toml").write_text("invalid toml [(",
                                                   encoding="utf-8")

    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "0", "--json", key=key, tmp=tmp_path)
    assert code != 0, out
    held_ = json.loads(out)
    assert held_["ok"] is False, held_
    assert held_["error"].startswith("the configuration is invalid"), held_
    assert held_["status"] == "partial", held_


def test_hub_member_run_on_an_approved_hub_answers_its_gate(
        tmp_path: Path) -> None:
    """On a hub whose specification is approved, a member's own run by
    ``--repo`` holds the amendment (ORCH-903, the ruling's (3a)): the gate
    measures it where the base refused every measurement, and its
    checkpoint answers exit 1 and ``ok: false`` with the review verdict's
    hold — no counted pass stands where the judge reads — and no longer
    with the gate's approval refusal."""
    from vsdd.state.runs import run_read
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd
    from tests.unit.test_hub_state_misc import _approve_spec

    hub = _hub_with_command_keys(tmp_path, "hub-approved")
    _approve_spec(hub)
    key = hub_caller(hub, session="co-final-product-63-hub-approved")

    code, out, err = hub_vsdd(hub, "survey", "ingest", "--repo", "web", "--json",
                              key=key, tmp=tmp_path)
    assert code == 0, f"the real member survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["config"]["frame"]["mode"] == "project", opened
    run_id = opened["run_id"]
    assert run_id, opened
    record_run = run_read(hub, run_id)
    assert record_run is not None
    assert record_run.get("amendment") is True, record_run

    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                              "--json", key=key, tmp=tmp_path)
    assert code != 0, out
    held_ = json.loads(out)
    assert held_["ok"] is False, held_
    assert "the review verdict is failed (no_result)" in held_["error"], held_
    assert _APPROVED_WORDS not in held_["error"], held_


def test_hub_reference_run_closes_without_the_gate(tmp_path: Path) -> None:
    """A reference run at a hub — a work tree under the hub's
    ``.reference/``, its subject no member — closes without the gate: the
    survey opens (exit 0, ``ok: true``, a run id) and, both stages stored
    done, the ``--wait 0`` checkpoint answers exit 0, ``ok: true``, an
    empty error, ``status: done`` and no decision."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    hub = _hub_with_command_keys(tmp_path, "hub-reference")
    _reference_clone(hub)
    key = hub_caller(hub, session="co-final-product-63-hub-reference")

    code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject", "libfoo",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    survey = json.loads(out)
    assert survey["ok"] is True, survey
    run_id = survey["run_id"]
    assert run_id, survey
    assert survey["config"]["frame"]["mode"] == "reference", survey
    head = survey.get("head") or ""

    _store_stage(hub, run_id, head, "port-analysis", "port-analysis")
    _store_stage(hub, run_id, head, "disposition", "disposition")

    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "0", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real checkpoint failed: {out}\n{err}"
    closed = json.loads(out)
    assert closed["ok"] is True, closed
    assert closed["error"] == "", closed
    assert closed["status"] == "done", closed
    assert closed["decisions"] == [], closed
    answer = json.dumps(closed)
    assert _GATE_PENDING not in answer, closed
    assert _APPROVED_WORDS not in answer, closed


def test_reference_close_answers_wait_zero_without_the_gate(tmp_path: Path) -> None:
    """The entry's own face, red first: a reference run with both stages
    stored done, closed with ``--wait 0``, answers exit 0, ``ok: true``,
    an empty error and ``status: done``, with no gate line (on the base
    the row's own checkpoint answer was "the ingest gate has not
    answered: run `...` to measure it again")."""
    root = spp.make(tmp_path)
    _reference_clone(root)
    key = spp.caller_key(root, session="co-final-product-63")

    code, out, err = spp.vsdd(root, "survey", "ingest", "--subject", "libfoo",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    survey = json.loads(out)
    assert survey["ok"] is True, survey
    run_id = survey["run_id"]
    assert run_id, survey
    head = survey.get("head") or ""

    _store_stage(root, run_id, head, "port-analysis", "port-analysis")
    _store_stage(root, run_id, head, "disposition", "disposition")

    code, out, err = spp.vsdd(root, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "0", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real checkpoint failed: {out}\n{err}"
    closed = json.loads(out)
    assert closed["ok"] is True, closed
    assert closed["error"] == "", closed
    assert closed["status"] == "done", closed
    assert closed["decisions"] == [], closed
    assert _GATE_PENDING not in json.dumps(closed), closed


def test_reference_survey_opens_while_the_specification_is_unset(
        tmp_path: Path) -> None:
    """The base's own reference face, held over the fix: with no approved
    specification the reference survey opens the run — exit 0, ``ok:
    true``, a run id, the reference source in the frame, the done list
    the project stages leave."""
    root = spp.make(tmp_path)
    _reference_clone(root)
    key = spp.caller_key(root, session="co-final-product-63-unset")

    code, out, err = spp.vsdd(root, "survey", "ingest", "--subject", "libfoo",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    survey = json.loads(out)
    assert survey["ok"] is True, survey
    assert survey["run_id"], survey
    assert survey["subject"] == "libfoo", survey
    assert survey["config"]["frame"]["mode"] == "reference", survey
    assert survey["config"]["frame"]["source"] == str(root / ".reference" / "libfoo")
    assert survey["done"] == [], survey


def test_project_run_still_meets_the_ingest_gate(tmp_path: Path) -> None:
    """The bound: the project run's answers are the base's, word for word.
    On a project whose specification is approved the project survey is
    refused with the gate's own line; on a fresh project a project survey
    whose gate has not answered answers the gate's pending object, and its
    ``--wait 0`` checkpoint names the pending gate and the retry."""
    root = spp.make(tmp_path)
    spp.approve_spec(root)
    key = spp.caller_key(root, session="co-final-product-63-project")

    code, out, err = spp.vsdd(root, "survey", "ingest", "--wait", "60",
                              "--json", key=key, tmp=tmp_path)
    assert code != 0, out
    refused = json.loads(out)
    assert refused["ok"] is False, refused
    assert refused["error"] == _APPROVED_WORDS, refused

    (tmp_path / "pending").mkdir()
    fresh = spp.make(tmp_path / "pending")
    key = spp.caller_key(fresh, session="co-final-product-63-project")
    code, out, err = spp.vsdd(fresh, "survey", "ingest", "--wait", "0",
                              "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real project survey failed: {out}\n{err}"
    pending = json.loads(out)
    assert pending == {"ok": True, "state": "pending", "retry": pending["retry"]}
    assert "--wait 0" in pending["retry"], pending

    from vsdd.state import runs as runs_store

    made = runs_store.runs_list(fresh, workflow="ingest")
    run_id = str(made[-1]["id"]) if made else ""
    assert run_id, "the project survey opened no run"
    code, out, err = spp.vsdd(fresh, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "0", "--json", key=key, tmp=tmp_path)
    assert code != 0, out
    held_ = json.loads(out)
    assert held_["ok"] is False, held_
    assert _GATE_PENDING in held_["error"], held_
    assert "checkpoint ingest" in held_["error"], held_


def _worktree_add(root: Path, where: str) -> None:
    """One git work tree of ``root`` at ``where``, as the reference clone
    of the survey's own precondition row is made."""
    subprocess.run(
        ["git", "-C", str(root), "worktree", "add", where, "HEAD"],
        check=True, capture_output=True, text=True, timeout=60,
        env=state_fixtures.git_env(),
    )


def _drop_entry(hub: Path, name: str) -> None:
    """The member ``name``'s ``[[repo]]`` entry taken out of the hub's
    file, the other entries left as they stand."""
    path = hub / ".factory" / "factory.toml"
    blocks = path.read_text(encoding="utf-8").split("[[repo]]")
    kept = ["" if f'name = "{name}"' in block else "[[repo]]" + block
            for block in blocks[1:]]
    path.write_text(blocks[0] + "".join(kept), encoding="utf-8")


def _open_member_run(tmp_path: Path, hub: Path, key: str, *spelling: str) -> str:
    """The member's project run opened through the real command: the run
    id of a survey that answered ``ok`` in project mode."""
    from tests.unit.hub_project import vsdd as hub_vsdd

    code, out, err = hub_vsdd(hub, "survey", "ingest", *spelling, "--json",
                              key=key, tmp=tmp_path)
    assert code == 0, f"the real member survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["config"]["frame"]["mode"] == "project", opened
    run_id = opened["run_id"]
    assert run_id, opened
    return run_id


def test_removed_member_run_by_repo_answers_its_gate(tmp_path: Path) -> None:
    """A member's project run whose ``[[repo]]`` entry leaves the hub's
    file after the run opened asks its gate at its checkpoint (ORCH-967,
    the base's answer the second round's narrowing lost): the entry of
    ``api`` taken out while the run by ``--repo api`` stands, the
    checkpoint — with ``--wait 0`` and with the default wait — answers
    exit 1, ``ok: false`` and the gate's own line naming the entry."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    for wait, wait_args in (("0", ["--wait", "0"]), ("default", [])):
        hub = _hub_with_command_keys(tmp_path, f"hub-repo-gone-{wait}")
        key = hub_caller(hub, session="co-final-product-63-repo-gone")
        run_id = _open_member_run(tmp_path, hub, key, "--repo", "api")
        _drop_entry(hub, "api")

        code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                                  *wait_args, "--json", key=key, tmp=tmp_path)
        assert code != 0, out
        held_ = json.loads(out)
        assert held_["ok"] is False, held_
        assert "is no [[repo]] entry" in held_["error"], held_


def test_removed_member_run_on_an_approved_hub_answers_its_gate(
        tmp_path: Path) -> None:
    """A member's run by ``--repo`` whose entry leaves the hub's file after
    it opened, on a hub whose specification is approved, answers the
    approval words at its checkpoint with ``--wait 0`` and with the
    default wait: the gate measures a member's own project run that holds
    the amendment only while the hub's file names its repository
    (ORCH-903, (3a) as narrowed by ORCH-1377), so with the entry gone the
    run's record names no member and the base's refusal stands (the
    approval words, not the ``[[repo]]`` refusal of a member the file
    names); the amendment its survey took stays on the record, and no
    closure closes."""
    from vsdd.state.cycles import STANDING, closure_read
    from vsdd.state.runs import run_read
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd
    from tests.unit.test_hub_state_misc import _approve_spec

    for wait, wait_args in (("0", ["--wait", "0"]), ("default", [])):
        hub = _hub_with_command_keys(tmp_path, f"hub-approved-gone-{wait}")
        _approve_spec(hub)
        key = hub_caller(hub, session="co-final-product-63-approved-gone")
        run_id = _open_member_run(tmp_path, hub, key, "--repo", "api")
        record_run = run_read(hub, run_id)
        assert record_run is not None
        assert record_run.get("amendment") is True, record_run
        _drop_entry(hub, "api")

        code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                                  *wait_args, "--json", key=key, tmp=tmp_path)
        assert code != 0, out
        held_ = json.loads(out)
        assert held_["ok"] is False, held_
        assert _APPROVED_WORDS in held_["error"], held_
        closure = closure_read(hub, STANDING, "ingest", "api")
        assert closure is None or closure.get("state", "") != "closed", closure


def test_removed_member_run_by_subject_answers_its_gate(tmp_path: Path) -> None:
    """A member's project run opened by ``--subject api``, its entry taken
    out after the survey, answers the pending gate's line at its
    ``--wait 0`` checkpoint (ORCH-967): no work tree stands under
    ``.reference/api``, so the run is no known reference."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    hub = _hub_with_command_keys(tmp_path, "hub-subject-gone")
    key = hub_caller(hub, session="co-final-product-63-subject-gone")
    run_id = _open_member_run(tmp_path, hub, key, "--subject", "api")
    _drop_entry(hub, "api")

    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "0", "--json", key=key, tmp=tmp_path)
    assert code != 0, out
    held_ = json.loads(out)
    assert held_["ok"] is False, held_
    assert _GATE_PENDING in held_["error"], held_
    assert "checkpoint ingest" in held_["error"], held_


def test_every_entry_removed_answers_its_gate(tmp_path: Path) -> None:
    """Every ``[[repo]]`` entry taken out of the hub's file while a
    member's run by ``--repo`` stands: the checkpoint answers exit 1 and
    ``ok: false`` with the gate's own answer (ORCH-967) — the project is
    no hub any more, and the run is no reference for all that."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    hub = _hub_with_command_keys(tmp_path, "hub-all-gone")
    key = hub_caller(hub, session="co-final-product-63-all-gone")
    run_id = _open_member_run(tmp_path, hub, key, "--repo", "api")
    _drop_entry(hub, "api")
    _drop_entry(hub, "web é")

    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "0", "--json", key=key, tmp=tmp_path)
    assert code != 0, out
    held_ = json.loads(out)
    assert held_["ok"] is False, held_
    assert "[[repo]]" in held_["error"] or "needs --repo" in held_["error"], held_


def test_removed_member_run_with_a_reference_folder_answers_its_gate(
        tmp_path: Path) -> None:
    """Way (A)'s own world: a run by ``--repo api`` whose entry is taken
    out while a work tree stands under ``.reference/api`` still answers
    the gate (ORCH-967) — the run's own record names the member, whatever
    the hub's file says at the checkpoint."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    hub = _hub_with_command_keys(tmp_path, "hub-repo-gone-folder")
    key = hub_caller(hub, session="co-final-product-63-repo-gone-folder")
    run_id = _open_member_run(tmp_path, hub, key, "--repo", "api")
    _worktree_add(hub, ".reference/api")
    _drop_entry(hub, "api")

    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "0", "--json", key=key, tmp=tmp_path)
    assert code != 0, out
    held_ = json.loads(out)
    assert held_["ok"] is False, held_
    assert "is no [[repo]] entry" in held_["error"], held_


def test_member_subject_run_with_a_reference_folder_closes_as_a_reference(
        tmp_path: Path) -> None:
    """What way (A) leaves, ruled in (W1): a run opened by ``--subject
    api`` — its record names no repository — whose entry is removed while
    a work tree stands under ``.reference/api`` reads as a reference run:
    with both stages stored, its ``--wait 0`` checkpoint closes with no
    gate measured."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    hub = _hub_with_command_keys(tmp_path, "hub-subject-gone-folder")
    key = hub_caller(hub, session="co-final-product-63-subject-gone-f")
    run_id = _open_member_run(tmp_path, hub, key, "--subject", "api")
    _drop_entry(hub, "api")
    _worktree_add(hub, ".reference/api")
    head = subprocess.run(
        ["git", "-C", str(hub), "rev-parse", "HEAD"], check=True,
        capture_output=True, text=True, env=state_fixtures.git_env(),
    ).stdout.strip()
    _store_stage(hub, run_id, head, "port-analysis", "port-analysis")
    _store_stage(hub, run_id, head, "disposition", "disposition")

    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "0", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real checkpoint failed: {out}\n{err}"
    closed = json.loads(out)
    assert closed["ok"] is True, closed
    assert closed["error"] == "", closed
    assert closed["status"] == "done", closed


def test_reference_link_to_a_member_folder_answers_its_gate(
        tmp_path: Path) -> None:
    """(W7): a link under ``.reference/`` to a member's own folder — under
    the member's name and under a name that differs by case — opens as the
    reference-mode run it always was (the frame's mode does not move) and
    answers the gate at its checkpoint, as the base's checkpoint did: the
    pending line at a fresh hub, the gate's refusal on an approved hub,
    with ``--wait 0`` and with the default wait."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd
    from tests.unit.test_hub_state_misc import _approve_spec

    for name, link in (("hub-link-member", "apilink"), ("hub-link-case", "API")):
        hub = _hub_with_command_keys(tmp_path, name)
        key = hub_caller(hub, session=f"co-final-product-63-{name}")
        (hub / ".reference").mkdir(exist_ok=True)
        (hub / ".reference" / link).symlink_to("../repos/api")

        code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject", link,
                                  "--wait", "60", "--json", key=key, tmp=tmp_path)
        assert code == 0, f"the real reference survey failed: {out}\n{err}"
        opened = json.loads(out)
        assert opened["ok"] is True, opened
        assert opened["config"]["frame"]["mode"] == "reference", opened
        run_id = opened["run_id"]
        assert run_id, opened

        code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                                  "--wait", "0", "--json", key=key, tmp=tmp_path)
        assert code != 0, out
        held_ = json.loads(out)
        assert held_["ok"] is False, held_
        assert _GATE_PENDING in held_["error"], held_

    for wait, wait_args in (("0", ["--wait", "0"]), ("default", [])):
        hub = _hub_with_command_keys(tmp_path, f"hub-link-approved-{wait}")
        _approve_spec(hub)
        key = hub_caller(hub, session="co-final-product-63-link-approved")
        (hub / ".reference").mkdir(exist_ok=True)
        (hub / ".reference" / "apilink").symlink_to("../repos/api")

        code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject", "apilink",
                                  "--wait", "60", "--json", key=key, tmp=tmp_path)
        assert code == 0, f"the real reference survey failed: {out}\n{err}"
        opened = json.loads(out)
        run_id = opened["run_id"]
        assert run_id, opened

        code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                                  *wait_args, "--json", key=key, tmp=tmp_path)
        assert code != 0, out
        held_ = json.loads(out)
        assert held_["ok"] is False, held_
        assert _APPROVED_WORDS in held_["error"], held_


def test_reference_link_under_a_member_folder_answers_its_gate(
        tmp_path: Path) -> None:
    """(W7), under the member's folder: a git work tree that stands under
    ``repos/api`` with ``.reference/hsub`` a link to it is no known
    reference — the real path of the link lies under a member's folder —
    and its checkpoint answers the pending gate's line, as the base's
    did."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    hub = _hub_with_command_keys(tmp_path, "hub-link-under")
    key = hub_caller(hub, session="co-final-product-63-link-under")
    _worktree_add(hub / "repos" / "api", "sub")
    (hub / ".reference").mkdir(exist_ok=True)
    (hub / ".reference" / "hsub").symlink_to("../repos/api/sub")

    code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject", "hsub",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["ok"] is True, opened
    assert opened["config"]["frame"]["mode"] == "reference", opened
    run_id = opened["run_id"]
    assert run_id, opened

    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "0", "--json", key=key, tmp=tmp_path)
    assert code != 0, out
    held_ = json.loads(out)
    assert held_["ok"] is False, held_
    assert _GATE_PENDING in held_["error"], held_


def test_reference_link_beside_the_members_closes_without_the_gate(
        tmp_path: Path) -> None:
    """The control of (W7): a link under ``.reference/`` to a real clone
    that stands under ``.reference/`` itself — no member's folder, and
    none of the project's own — closes without the gate, as on the second
    round's mark: both stages stored, the ``--wait 0`` checkpoint answers
    exit 0, ``ok: true`` and ``status: done``. The chain of two links to
    the same clone reads as the one known reference too (the ruling's
    (X2): the real path, every link followed, is under the hub's own
    ``.reference/`` and in no member's tree)."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    hub = _hub_with_command_keys(tmp_path, "hub-link-beside")
    key = hub_caller(hub, session="co-final-product-63-link-beside")
    _worktree_add(hub, ".reference/plain")
    (hub / ".reference" / "extlink").symlink_to("plain")

    code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject", "extlink",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["ok"] is True, opened
    run_id = opened["run_id"]
    assert run_id, opened
    head = opened.get("head") or ""
    _store_stage(hub, run_id, head, "port-analysis", "port-analysis")
    _store_stage(hub, run_id, head, "disposition", "disposition")

    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "0", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real checkpoint failed: {out}\n{err}"
    closed = json.loads(out)
    assert closed["ok"] is True, closed
    assert closed["status"] == "done", closed
    assert _GATE_PENDING not in json.dumps(closed), closed

    chain = _hub_with_command_keys(tmp_path, "hub-link-chain")
    key = hub_caller(chain, session="co-final-product-63-link-chain")
    _worktree_add(chain, ".reference/plain")
    (chain / ".reference" / "c1").symlink_to("plain")
    (chain / ".reference" / "c2").symlink_to("c1")

    code, out, err = hub_vsdd(chain, "survey", "ingest", "--subject", "c2",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["ok"] is True, opened
    run_id = opened["run_id"]
    assert run_id, opened
    head = opened.get("head") or ""
    _store_stage(chain, run_id, head, "port-analysis", "port-analysis")
    _store_stage(chain, run_id, head, "disposition", "disposition")

    code, out, err = hub_vsdd(chain, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "0", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real checkpoint failed: {out}\n{err}"
    closed = json.loads(out)
    assert closed["ok"] is True, closed
    assert closed["status"] == "done", closed
    assert _GATE_PENDING not in json.dumps(closed), closed


def test_reference_link_to_the_projects_own_root_answers_its_gate(
        tmp_path: Path) -> None:
    """The ruling's (iii): a link under ``.reference/`` whose real path is
    the project's own root answers as the base in every answer — the
    survey opens the reference-mode run the frame's mode always gave it,
    and the checkpoint asks the gate: the pending line at ``--wait 0``."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    hub = _hub_with_command_keys(tmp_path, "hub-link-root")
    key = hub_caller(hub, session="co-final-product-63-link-root")
    (hub / ".reference").mkdir(exist_ok=True)
    (hub / ".reference" / "hublink").symlink_to("..")

    code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject", "hublink",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["ok"] is True, opened
    assert opened["config"]["frame"]["mode"] == "reference", opened
    run_id = opened["run_id"]
    assert run_id, opened

    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "0", "--json", key=key, tmp=tmp_path)
    assert code != 0, out
    held_ = json.loads(out)
    assert held_["ok"] is False, held_
    assert _GATE_PENDING in held_["error"], held_


def test_done_stages_directly_keeps_the_gate_on_an_invalid_configuration(
        tmp_path: Path) -> None:
    """The done step's half of the skip has a test of its own
    (co-final-product-63-r2-C2-1): ``factory.toml`` made invalid after the
    survey, ``done.stages`` for the member's run answers state ``failed``,
    the ``ingest`` gate among its gates, and an error that begins with the
    gate's own "the configuration is invalid" line — the row's half asked
    alone would answer ``ok`` with no gate, because the fallback the mode's
    own reader keeps reads the unreadable configuration as a reference."""
    from tests.unit.hub_project import caller as hub_caller

    hub = _hub_with_command_keys(tmp_path, "hub-done-direct")
    key = hub_caller(hub, session="co-final-product-63-done-direct")
    run_id = _open_member_run(tmp_path, hub, key, "--repo", "web")
    (hub / ".factory" / "factory.toml").write_text("invalid toml [(",
                                                   encoding="utf-8")

    import vsdd.state.surveys.done as done_mod
    import vsdd.state.surveys.ingest as ingest_mod
    from vsdd.state.store import root_of

    answer = done_mod.stages(root_of(hub), ingest_mod.FRAME,
                             _survey_cycle(hub, run_id), "web", run=run_id,
                             wait=0)
    assert answer["state"] == "failed", answer
    assert "ingest" in answer["gates"], answer
    assert answer["error"].startswith("the configuration is invalid"), answer


def _survey_cycle(hub, run_id: str) -> str:
    """The cycle the run record carries (the survey's own)."""
    from vsdd.state.runs import run_read
    from vsdd.state.store import root_of

    record = run_read(root_of(hub), run_id)
    assert record is not None, run_id
    return str(record.get("cycle", ""))


def test_done_stages_directly_keeps_the_gate_with_a_reference_folder(
        tmp_path: Path) -> None:
    """An unreadable configuration is no known reference even while a work
    tree stands under ``.reference/<subject>`` (the r2 fallback's own
    world, third round): ``factory.toml`` made invalid and the work tree
    added after the survey, ``done.stages`` for the member's run answers
    state ``failed`` with the ``ingest`` gate and the configuration's own
    line — the fallback of ``reference_run`` (which the mode's own reader
    keeps) answering a reference would answer ``ok`` with no gate."""
    from tests.unit.hub_project import caller as hub_caller

    hub = _hub_with_command_keys(tmp_path, "hub-done-folder")
    key = hub_caller(hub, session="co-final-product-63-done-folder")
    run_id = _open_member_run(tmp_path, hub, key, "--subject", "web")
    _worktree_add(hub, ".reference/web")
    (hub / ".factory" / "factory.toml").write_text("invalid toml [(",
                                                   encoding="utf-8")

    import vsdd.state.surveys.done as done_mod
    import vsdd.state.surveys.ingest as ingest_mod
    from vsdd.state.store import root_of

    answer = done_mod.stages(root_of(hub), ingest_mod.FRAME,
                             _survey_cycle(hub, run_id), "web", run=run_id,
                             wait=0)
    assert answer["state"] == "failed", answer
    assert "ingest" in answer["gates"], answer
    assert answer["error"].startswith("the configuration is invalid"), answer


def _open_single_reference(tmp_path: Path, name: str) -> tuple:
    """One project with a work tree under ``.reference/libfoo`` and its
    reference run open: answers ``(root, run id)`` — the world the
    direct tests of ``_reference_skip`` stand in."""
    root = spp.make(tmp_path / name)
    _reference_clone(root)
    key = spp.caller_key(root, session=f"co-final-product-63-{name}")
    code, out, err = spp.vsdd(root, "survey", "ingest", "--subject", "libfoo",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    survey = json.loads(out)
    assert survey["ok"] is True, survey
    run_id = survey["run_id"]
    assert run_id, survey
    assert survey["config"]["frame"]["mode"] == "reference", survey
    return root, run_id


def test_removed_member_run_with_a_plain_reference_folder_answers_its_gate(
        tmp_path: Path) -> None:
    """The ``.git`` half of the work-tree condition (confirm C1-1): a
    member's project run opened by ``--subject api``, its entry taken
    out after the survey, and ``.reference/api`` a plain folder — one
    file, no ``.git`` — is no known reference: the checkpoint answers
    exit 1, ``ok: false`` and the pending gate's line (a skip that asked
    only for a directory would answer exit 0, ``ok: true`` there)."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    hub = _hub_with_command_keys(tmp_path, "hub-subject-gone-plain")
    key = hub_caller(hub, session="co-final-product-63-subject-plain")
    run_id = _open_member_run(tmp_path, hub, key, "--subject", "api")
    _drop_entry(hub, "api")
    (hub / ".reference").mkdir(exist_ok=True)
    (hub / ".reference" / "api").mkdir()
    (hub / ".reference" / "api" / "x.py").write_text("# no .git here\n",
                                                     encoding="utf-8")

    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "0", "--json", key=key, tmp=tmp_path)
    assert code != 0, out
    held_ = json.loads(out)
    assert held_["ok"] is False, held_
    assert _GATE_PENDING in held_["error"], held_


def test_reference_skip_answers_false_when_the_run_record_is_gone(
        tmp_path: Path) -> None:
    """A run record that is not there is no known reference (confirm
    C1-2, part 2): with the work tree standing and the reference run
    open, ``_reference_skip`` answers ``True`` while the record stands
    and ``False`` once it is taken away — an arm of ``record is None``
    that answered ``True`` would take the skip without knowing the run's
    repository."""
    root, run_id = _open_single_reference(tmp_path, "skip-record-gone")
    import vsdd.state.surveys.ingest as ingest_mod
    from vsdd.state.runs import run_path
    from vsdd.state.store import root_of

    project = root_of(root)
    assert ingest_mod._reference_skip(project, "libfoo", run_id) is True
    run_path(project, run_id).unlink()
    assert ingest_mod._reference_skip(project, "libfoo", run_id) is False


def test_reference_skip_answers_false_when_the_run_record_does_not_parse(
        tmp_path: Path) -> None:
    """A run record that cannot be read is no known reference (confirm
    C1-2, part 3): with the work tree standing and the reference run
    open, a garbage record under the run's path answers ``False`` — an
    ``except StoreError`` arm that answered ``True`` would take the skip
    without knowing the run's repository."""
    root, run_id = _open_single_reference(tmp_path, "skip-record-bad")
    import vsdd.state.surveys.ingest as ingest_mod
    from vsdd.state.runs import run_path
    from vsdd.state.store import root_of

    project = root_of(root)
    assert ingest_mod._reference_skip(project, "libfoo", run_id) is True
    run_path(project, run_id).write_bytes(b"\xff\xfe not utf-8\n")
    assert ingest_mod._reference_skip(project, "libfoo", run_id) is False


def test_reference_skip_answers_false_when_the_configuration_stops_reading(
        tmp_path: Path, monkeypatch) -> None:
    """The configuration stopping between the two reads leaves the skip
    unable to know and the answer is ``False`` (confirm C1-2, part 4):
    ``config_of`` is read for ``reference_run`` and read again for the
    function's own hub question; when the second read answers nothing,
    the merged ``if config is None or not vh.is_hub(config)`` line
    answered ``True`` — the skip taken where the ruling (i) asks the
    gate."""
    root, run_id = _open_single_reference(tmp_path, "skip-config-none")
    import vsdd.state.surveys.ingest as ingest_mod
    import vsdd.state.surveys.steps as steps_mod
    from vsdd.state.store import root_of

    real = steps_mod.config_of
    calls: list = []

    def second_read_none(target):
        calls.append(target)
        return real(target) if len(calls) == 1 else None

    monkeypatch.setattr(steps_mod, "config_of", second_read_none)
    assert ingest_mod._reference_skip(root_of(root), "libfoo", run_id) is False
    assert len(calls) == 2, calls


def test_reference_skip_answers_false_when_a_members_folder_cannot_be_resolved(
        tmp_path: Path, monkeypatch) -> None:
    """A member's folder that cannot be resolved leaves the skip unable
    to know and the answer is ``False`` (confirm C1-2, part 1): at a hub
    with a real clone under ``.reference/`` and a reference run open,
    ``hub.member_dir`` made to raise ``HubError`` turns the ``True`` the
    control answers into a ``False`` — a ``HubError`` arm that answered
    ``True`` would take the skip without knowing the reference's
    place."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    import vsdd.hub as hub_mod
    import vsdd.state.surveys.ingest as ingest_mod
    from vsdd.state.store import root_of

    hub = _hub_with_command_keys(tmp_path, "hub-skip-huberror")
    _reference_clone(hub)
    key = hub_caller(hub, session="co-final-product-63-skip-huberror")
    code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject", "libfoo",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["ok"] is True, opened
    run_id = opened["run_id"]
    assert run_id, opened

    project = root_of(hub)
    assert ingest_mod._reference_skip(project, "libfoo", run_id) is True

    def raise_bad_path(target, entry):
        raise hub_mod.HubError(
            "bad_path", f"the member path cannot be resolved: {entry}")

    monkeypatch.setattr(hub_mod, "member_dir", raise_bad_path)
    assert ingest_mod._reference_skip(project, "libfoo", run_id) is False


def test_reference_link_to_a_work_tree_outside_reference_answers_its_gate(
        tmp_path: Path) -> None:
    """The ruling's (iii), the leg outside ``.reference`` (confirm C1-4):
    a link under ``.reference/`` whose real path is a git work tree that
    lies under the hub's own root, under no member and outside
    ``.reference``, answers as the base — the survey opens the
    reference-mode run the frame's mode always gave it, and the
    checkpoint asks the gate: the pending line at ``--wait 0``."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    hub = _hub_with_command_keys(tmp_path, "hub-link-outside")
    key = hub_caller(hub, session="co-final-product-63-link-outside")
    _worktree_add(hub, "deploy")
    (hub / ".reference").mkdir(exist_ok=True)
    (hub / ".reference" / "tooly").symlink_to("../deploy")

    code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject", "tooly",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["ok"] is True, opened
    assert opened["config"]["frame"]["mode"] == "reference", opened
    run_id = opened["run_id"]
    assert run_id, opened

    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "0", "--json", key=key, tmp=tmp_path)
    assert code != 0, out
    held_ = json.loads(out)
    assert held_["ok"] is False, held_
    assert _GATE_PENDING in held_["error"], held_


def test_reference_itself_a_link_to_the_hub_root_answers_its_gate(
        tmp_path: Path) -> None:
    """(ORCH-1046, the ruling's (X1) and (iii)): ``.reference`` itself a
    link to the hub's own root, a work tree at ``<hub>/tools``,
    ``--subject tools`` opens the reference-mode run the frame's mode
    always gave it — and its checkpoint answers the gate, as the base
    09d01ebe asked it: the pending line at a fresh hub, the gate's own
    refusal on an approved hub. The exemption compares with the hub's own
    ``.reference`` folder by its place, so the hub's root answers as the
    base whatever ``.reference`` is a link to."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd
    from tests.unit.test_hub_state_misc import _approve_spec

    hub = _hub_with_command_keys(tmp_path, "hub-self-link-root")
    key = hub_caller(hub, session="co-final-product-63-self-link-root")
    _worktree_add(hub, "tools")
    (hub / ".reference").symlink_to(".")

    code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject", "tools",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["ok"] is True, opened
    assert opened["config"]["frame"]["mode"] == "reference", opened
    run_id = opened["run_id"]
    assert run_id, opened

    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "0", "--json", key=key, tmp=tmp_path)
    assert code != 0, out
    held_ = json.loads(out)
    assert held_["ok"] is False, held_
    assert _GATE_PENDING in held_["error"], held_

    approved = _hub_with_command_keys(tmp_path, "hub-self-link-approved")
    _approve_spec(approved)
    key = hub_caller(approved, session="co-final-product-63-self-link-appr")
    _worktree_add(approved, "tools")
    (approved / ".reference").symlink_to(".")

    code, out, err = hub_vsdd(approved, "survey", "ingest", "--subject", "tools",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["ok"] is True, opened
    run_id = opened["run_id"]
    assert run_id, opened

    code, out, err = hub_vsdd(approved, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "0", "--json", key=key, tmp=tmp_path)
    assert code != 0, out
    held_ = json.loads(out)
    assert held_["ok"] is False, held_
    assert _APPROVED_WORDS in held_["error"], held_


def test_reference_itself_a_link_to_a_hub_folder_answers_its_gate(
        tmp_path: Path) -> None:
    """(ORCH-1046, the ruling's (X1) and (iii)): ``.reference`` itself a
    link to a folder of the hub that holds a work tree, ``--subject wt``
    against the work tree at ``kept/wt`` opens the reference-mode run and
    its checkpoint answers the gate's pending line, as the base asked it —
    the real path of ``.reference/wt`` lies under the hub's root and
    outside the hub's own ``.reference`` folder."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    hub = _hub_with_command_keys(tmp_path, "hub-self-link-kept")
    key = hub_caller(hub, session="co-final-product-63-self-link-kept")
    _worktree_add(hub, "kept/wt")
    (hub / ".reference").symlink_to("kept")

    code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject", "wt",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["ok"] is True, opened
    assert opened["config"]["frame"]["mode"] == "reference", opened
    run_id = opened["run_id"]
    assert run_id, opened

    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "0", "--json", key=key, tmp=tmp_path)
    assert code != 0, out
    held_ = json.loads(out)
    assert held_["ok"] is False, held_
    assert _GATE_PENDING in held_["error"], held_


def test_reference_itself_a_link_outside_the_hub_closes_without_the_gate(
        tmp_path: Path) -> None:
    """The control that must not move ((X7) (iii); the report's e14):
    ``.reference`` itself a link to a folder outside the hub that holds a
    real clone — a git work tree of the hub under ``tmp``, beside the hub
    — is the known reference the skip was made for: both stages stored,
    the ``--wait 0`` checkpoint answers exit 0, ``ok: true`` and
    ``status: done``, on the sealed tree and on the fixed tree alike."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    hub = _hub_with_command_keys(tmp_path, "hub-self-link-out")
    key = hub_caller(hub, session="co-final-product-63-self-link-out")
    vault = hub.parent / "vault"
    vault.mkdir()
    subprocess.run(
        ["git", "-C", str(hub), "worktree", "add", str(vault / "libfoo"), "HEAD"],
        check=True, capture_output=True, text=True, timeout=60,
        env=state_fixtures.git_env(),
    )
    (hub / ".reference").symlink_to("../vault")

    code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject", "libfoo",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["ok"] is True, opened
    assert opened["config"]["frame"]["mode"] == "reference", opened
    run_id = opened["run_id"]
    assert run_id, opened
    head = opened.get("head") or ""
    _store_stage(hub, run_id, head, "port-analysis", "port-analysis")
    _store_stage(hub, run_id, head, "disposition", "disposition")

    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "0", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real checkpoint failed: {out}\n{err}"
    closed = json.loads(out)
    assert closed["ok"] is True, closed
    assert closed["status"] == "done", closed
    assert _GATE_PENDING not in json.dumps(closed), closed


def test_reference_at_a_hub_reached_through_a_link_closes_without_the_gate(
        tmp_path: Path) -> None:
    """The real-root half of the (X1) line (the confirm's r4-C1-1): the
    hub's own root reached through a symbolic link, the commands given the
    link's path, a real clone under ``.reference/plain`` — the reference
    folder read by its place, ``home / ".reference"``, never by the real
    path a link named ``.reference`` leads to — is the known reference the
    grid's class A is: the survey opens the reference-mode run, and with
    both stages stored the ``--wait 0`` checkpoint answers exit 0, ``ok:
    true`` and ``status: done`` with no gate's pending line, while
    ``_reference_skip`` answers ``True`` with the root spelled through the
    link; with the folder anchored at the root as the caller spelled it,
    the skip answers ``False`` and the survey fails (the row
    cfp63-r4-skip-reference-real-root)."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    import vsdd.state.surveys.ingest as ingest_mod

    hub = _hub_with_command_keys(tmp_path, "hub-by-link")
    key = hub_caller(hub, session="co-final-product-63-hub-by-link")
    _worktree_add(hub, ".reference/plain")
    link = tmp_path / "hub-by-link-link"
    link.symlink_to(hub)

    code, out, err = hub_vsdd(link, "survey", "ingest", "--subject", "plain",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["ok"] is True, opened
    assert opened["config"]["frame"]["mode"] == "reference", opened
    run_id = opened["run_id"]
    assert run_id, opened
    head = opened.get("head") or ""
    _store_stage(hub, run_id, head, "port-analysis", "port-analysis")
    _store_stage(hub, run_id, head, "disposition", "disposition")

    code, out, err = hub_vsdd(link, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "0", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real checkpoint failed: {out}\n{err}"
    closed = json.loads(out)
    assert closed["ok"] is True, closed
    assert closed["status"] == "done", closed
    assert _GATE_PENDING not in json.dumps(closed), closed

    assert ingest_mod._reference_skip(link, "plain", run_id) is True


def test_reference_link_into_the_hub_at_a_hub_reached_through_a_link_answers_its_gate(
        tmp_path: Path) -> None:
    """The other half of the real root (the second confirm's r4-C2-1): the
    hub's own root reached through a symbolic link, and a reference that
    leads into the hub's own tree — ``.reference/tooly -> ../deploy`` in
    one world, ``.reference`` itself a link to the hub's root with a work
    tree at ``<hub>/tools`` in another, and ``.reference/hublink -> ..``,
    a reference whose real path is the hub's own root, in the third —
    answers as the base however the root is spelled. The run is opened
    through the hub's real path (the
    survey through the link stops at the gate side's own defect, r4-O1),
    both stages are stored, and ``_reference_skip`` answers ``False`` with
    the root spelled through the link as it does by the real path; the
    checkpoint through the link closes nothing — exit not 0 and ``ok:
    false``, its words the gate side's and not pinned here. With ``home``
    read as the caller spelled the root, the (iii) comparison finds the
    real path under no ``home`` and the skip answers ``True`` (the row
    cfp63-r4-skip-home-real-root)."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    import vsdd.state.surveys.ingest as ingest_mod

    for name, subject in (("hub-by-link-in", "tooly"),
                          ("hub-by-link-self", "tools"),
                          ("hub-by-link-root", "hublink")):
        hub = _hub_with_command_keys(tmp_path, name)
        key = hub_caller(hub, session=f"co-final-product-63-{name}")
        if subject == "tooly":
            _worktree_add(hub, "deploy")
            (hub / ".reference").mkdir(exist_ok=True)
            (hub / ".reference" / "tooly").symlink_to("../deploy")
        elif subject == "hublink":
            (hub / ".reference").mkdir(exist_ok=True)
            (hub / ".reference" / "hublink").symlink_to("..")
        else:
            _worktree_add(hub, "tools")
            (hub / ".reference").symlink_to(".")
        link = tmp_path / f"{name}-link"
        link.symlink_to(hub)

        code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject", subject,
                                  "--wait", "60", "--json", key=key, tmp=tmp_path)
        assert code == 0, f"the real reference survey failed: {out}\n{err}"
        opened = json.loads(out)
        assert opened["ok"] is True, opened
        assert opened["config"]["frame"]["mode"] == "reference", opened
        run_id = opened["run_id"]
        assert run_id, opened
        head = opened.get("head") or ""
        _store_stage(hub, run_id, head, "port-analysis", "port-analysis")
        _store_stage(hub, run_id, head, "disposition", "disposition")

        assert ingest_mod._reference_skip(hub, subject, run_id) is False, name
        assert ingest_mod._reference_skip(link, subject, run_id) is False, name

        code, out, err = hub_vsdd(link, "checkpoint", "ingest", "--run", run_id,
                                  "--wait", "0", "--json", key=key, tmp=tmp_path)
        assert code != 0, (name, out)
        held_ = json.loads(out)
        assert held_["ok"] is False, (name, held_)


def test_reference_skip_answers_false_when_the_configuration_reads_only_the_second_time(
        tmp_path: Path, monkeypatch) -> None:
    """Condition (1)'s own ``unread=False`` (confirm C2-1, ruling (X3)):
    when the configuration reads nothing at ``reference_run``'s read and
    reads at the function's own, the answer is ``False`` — the strict
    first read decides, and the fallback a ``True`` would take the skip
    on a configuration that does not read, where ruling (i) asks the
    gate."""
    root, run_id = _open_single_reference(tmp_path, "skip-unread-first")
    import vsdd.state.surveys.ingest as ingest_mod
    import vsdd.state.surveys.steps as steps_mod
    from vsdd.state.store import root_of

    project = root_of(root)
    assert ingest_mod._reference_skip(project, "libfoo", run_id) is True

    real = steps_mod.config_of
    calls: list = []

    def first_read_none(target):
        calls.append(target)
        return real(target) if len(calls) > 1 else None

    monkeypatch.setattr(steps_mod, "config_of", first_read_none)
    assert ingest_mod._reference_skip(project, "libfoo", run_id) is False


def test_reference_skip_answers_false_when_a_members_folder_is_the_reference(
        tmp_path: Path, monkeypatch) -> None:
    """The member loop's comparison (confirm C1-2's open half, ruling
    (X4)): at a hub with a real clone under ``.reference/`` and a
    reference run open, ``_reference_skip`` answers ``True``; with
    ``hub.member_dir`` made to answer the clone's real path for one
    member's entry it answers ``False`` — the reference's real path is
    that member's folder, a member's project run's world. With
    ``hub.member_dir`` answering the hub's own ``.reference`` folder the
    answer is ``False`` too: the loop's question is asked of the real
    path's parents as well, and not of the real path alone (Y7c, by an
    answer and not by the source's text)."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    import vsdd.hub as hub_mod
    import vsdd.state.surveys.ingest as ingest_mod
    from vsdd.state.store import root_of

    hub = _hub_with_command_keys(tmp_path, "hub-skip-member")
    _reference_clone(hub)
    key = hub_caller(hub, session="co-final-product-63-skip-member")
    code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject", "libfoo",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["ok"] is True, opened
    run_id = opened["run_id"]
    assert run_id, opened

    project = root_of(hub)
    assert ingest_mod._reference_skip(project, "libfoo", run_id) is True

    def at_reference(target, entry):
        return (hub / ".reference" / "libfoo").resolve()

    monkeypatch.setattr(hub_mod, "member_dir", at_reference)
    assert ingest_mod._reference_skip(project, "libfoo", run_id) is False

    def above_reference(target, entry):
        return (hub / ".reference").resolve()

    monkeypatch.setattr(hub_mod, "member_dir", above_reference)
    assert ingest_mod._reference_skip(project, "libfoo", run_id) is False


def test_reference_skip_return_arms_are_anchored_in_break_rows() -> None:
    """The class of the confirm pass closed (C1-2, C2-1): every return arm
    of ``_reference_skip`` is anchored — the line before each ``return``
    of the function stands in the ``old`` text of a row of the round's
    table of breaks; that each row stands once is
    tests/lint/test_breaks_rows_stand.py's to check, and that it holds
    under its tests is the breaks tool's."""
    import ast as ast_lib

    import vsdd.state.surveys.ingest as ingest_mod

    source = Path(ingest_mod.__file__).read_text(encoding="utf-8")
    module = ast_lib.parse(source)
    function = next(node for node in ast_lib.walk(module)
                    if isinstance(node, ast_lib.FunctionDef)
                    and node.name == "_reference_skip")
    lines = source.splitlines()
    arms = [lines[node.lineno - 2]
            for node in ast_lib.walk(function)
            if isinstance(node, ast_lib.Return)]
    assert arms, "the function read with no return arms"
    rows = json.loads(
        Path(__file__).with_name("co_final_product_63_breaks.json")
        .read_text(encoding="utf-8"))
    assert rows, "the table of breaks read empty"
    for arm in arms:
        assert any(arm in row["old"] for row in rows), (
            f"no break row anchors the line before a return: {arm!r}")


def _folded_reader(sibling: Path, twin: Path):
    """The stand-in for the comparison's reader (ORCH-1135's world, made
    real on this disk): the ``sibling`` folder is the second spelling of
    the ``twin`` folder, as a disk that folds case reads two spellings of
    one folder. Answers the real ``os.path.samefile`` over the spellings
    mapped onto the twin. Planted on ``ingest._samefile`` — the helper's
    own name — for the span of a direct call of ``_reference_skip`` alone
    and never while a real command runs in process."""
    def folded(first, second) -> bool:
        first = str(first).replace(str(sibling), str(twin))
        second = str(second).replace(str(sibling), str(twin))
        try:
            return os.path.samefile(first, second)
        except OSError:
            return False
    return folded


def _sibling_reference_world(tmp_path: Path, name: str, inside: str) -> tuple:
    """One hub whose ``.reference/<name>`` is a link whose ABSOLUTE target
    is spelled through the sibling folder ``<tmp>/<sibling>`` — a second
    spelling of the hub's own root, as a folding disk reads it — ending
    at ``inside`` under it. Answers ``(hub, key, run id, sibling)``."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    hub = _hub_with_command_keys(tmp_path, f"sib-{name}")
    key = hub_caller(hub, session=f"co-final-product-63-sib-{name}")
    sibling = tmp_path / "HUB-SIBLING"
    sibling.mkdir()
    _worktree_add(hub, str(sibling / inside))
    (hub / ".reference").mkdir(exist_ok=True)
    (hub / ".reference" / name).symlink_to(str(sibling / inside))

    code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject", name,
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["ok"] is True, opened
    assert opened["config"]["frame"]["mode"] == "reference", opened
    return hub, key, opened["run_id"], sibling


def test_reference_skip_place_one_by_identity_at_a_root_spelled_as_a_sibling(
        tmp_path, monkeypatch) -> None:
    """The first place of condition (4) asked by identity (ORCH-1135): a
    link under ``.reference/`` to a work tree of the hub outside
    ``.reference``, its absolute target spelled through the sibling — the
    stand-in's second spelling of the hub's root — lies under the hub's
    root by identity and by no spelling, so the (iii) block is entered
    and the gate is asked. On the spelling comparison of ``since`` the
    skip answered ``True`` (red first, kept by the rows
    cfp63-r4-skip-home-real-root and cfp63-r4-skip-home-root-spelled)."""
    import vsdd.state.surveys.ingest as ingest_mod
    from vsdd.state.store import root_of

    hub, key, run_id, sibling = _sibling_reference_world(
        tmp_path, "tooly", "deploy")

    with monkeypatch.context() as planting:
        planting.setattr(ingest_mod, "_samefile",
                         _folded_reader(sibling, hub), raising=False)
        assert ingest_mod._reference_skip(
            root_of(hub), "tooly", run_id) is False


def test_reference_skip_place_two_by_identity_at_a_reference_spelled_as_a_sibling(
        tmp_path, monkeypatch) -> None:
    """The second place of condition (4) asked by identity (ORCH-1135):
    the reference's real path lies under the hub's own ``.reference``
    folder by identity — its absolute target spelled through
    ``.REF-STORE``, the stand-in's second spelling of that folder standing
    inside the hub — and under no member, so the skip answers ``True``: a
    known reference under the hub's own ``.reference`` folder, reached by
    a spelling the folder's spelling does not carry. On the spelling
    comparison of ``since`` the (iii) block's second place refused: the
    skip answered ``False`` there (red first, kept by the row
    cfp63-r5-skip-under-reference-by-identity)."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    import vsdd.state.surveys.ingest as ingest_mod
    from vsdd.state.store import root_of

    hub = _hub_with_command_keys(tmp_path, "sib-place-two")
    key = hub_caller(hub, session="co-final-product-63-sib-place-two")
    sibling = hub / ".REF-STORE"
    sibling.mkdir()
    _worktree_add(hub, str(sibling / "libfoo"))
    (hub / ".reference").mkdir(exist_ok=True)
    (hub / ".reference" / "sub").symlink_to(str(sibling / "libfoo"))

    code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject", "sub",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["ok"] is True, opened
    run_id = opened["run_id"]

    with monkeypatch.context() as planting:
        planting.setattr(ingest_mod, "_samefile",
                         _folded_reader(sibling, hub / ".reference"),
                         raising=False)
        assert ingest_mod._reference_skip(root_of(hub), "sub", run_id) is True


def test_reference_skip_member_loop_by_identity_at_a_member_spelled_as_a_sibling(
        tmp_path, monkeypatch) -> None:
    """The member loop's comparison asked by identity (ORCH-1135, (W7)): a
    link under ``.reference/`` to a member's own folder, its absolute
    target spelled through the sibling — the stand-in's second spelling
    of the hub's root — is that member's project run and the gate is
    asked. On the spelling comparison of ``since`` the loop passed the
    link by (red first, kept by the row cfp63-r3-skip-member-compare in
    the pass's form)."""
    import vsdd.state.surveys.ingest as ingest_mod
    from vsdd.state.store import root_of

    hub, key, run_id, sibling = _sibling_reference_world(
        tmp_path, "tooly", "repos/api")

    with monkeypatch.context() as planting:
        planting.setattr(ingest_mod, "_samefile",
                         _folded_reader(sibling, hub), raising=False)
        assert ingest_mod._reference_skip(
            root_of(hub), "tooly", run_id) is False


def test_reference_skip_member_loop_alone_by_identity_at_a_member_behind_a_link(
        tmp_path, monkeypatch) -> None:
    """The member loop's comparison asked by identity where the loop
    alone decides (ORCH-1135, the check's part (a)): a real clone at
    ``.reference/libfoo`` whose real path is that clone — strictly under
    the hub's own ``.reference`` folder, so the (iii) block's
    under-answer passes it on — and ``hub.member_dir`` planted, for the
    direct call alone, to answer the same folder spelled through a link
    beside the hub. The skip answers ``False`` by identity: the member is
    the reference (W7), whichever spelling names it. Under the loop put
    back to its comparison by spelling (row cfp63-r3-skip-member-compare)
    the link's spelling is no spelling-match of the real path and the
    skip answers ``True``: red."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    import vsdd.hub as hub_mod
    import vsdd.state.surveys.ingest as ingest_mod
    from vsdd.state.store import root_of

    hub = _hub_with_command_keys(tmp_path, "hub-member-loop-alone")
    _reference_clone(hub)
    key = hub_caller(hub, session="co-final-product-63-member-loop-alone")
    code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject", "libfoo",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["ok"] is True, opened
    run_id = opened["run_id"]

    project = root_of(hub)
    assert ingest_mod._reference_skip(project, "libfoo", run_id) is True

    link = tmp_path / "hublink"
    link.symlink_to(hub)
    member_behind_link = (link / ".reference" / "libfoo")

    def at_member_behind_link(target, entry):
        return member_behind_link

    with monkeypatch.context() as planting:
        planting.setattr(hub_mod, "member_dir", at_member_behind_link)
        assert ingest_mod._reference_skip(project, "libfoo", run_id) is False


def test_reference_skip_answers_false_when_a_read_errors_other_than_absence(
        tmp_path, monkeypatch) -> None:
    """The helper's rule for what it cannot know (ORCH-1135): an error of
    a read other than the asked folder's own absence answers unknowable
    in each of the three places and the gate is asked. A reader planted
    to raise for one folder at a time: at the hub's root the first place
    cannot know; at the hub's own ``.reference`` folder the second place
    cannot know; with ``hub.member_dir`` answering a folder strictly
    under the hub's own ``.reference`` folder — other than the
    reference's own real path, so the (iii) block passes it on — the
    member loop cannot know. A helper that read the error as a plain
    ``no`` would answer ``True`` at the first place and at the member
    loop, where the loop would go on and the known reference close
    (red first, kept by the rows cfp63-r5-skip-cannot-know-asks-gate and
    cfp63-r5-skip-member-unknown-continues); at the second place a ``no``
    and an unknowable both refuse, and the place's decision is anchored
    by its spelling row."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    import vsdd.hub as hub_mod
    import vsdd.state.surveys.ingest as ingest_mod
    from vsdd.state.store import root_of

    hub = _hub_with_command_keys(tmp_path, "hub-error-places")
    _reference_clone(hub)
    key = hub_caller(hub, session="co-final-product-63-error-places")
    code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject", "libfoo",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["ok"] is True, opened
    run_id = opened["run_id"]
    project = root_of(hub)
    assert ingest_mod._reference_skip(project, "libfoo", run_id) is True

    reference = (hub / ".reference").resolve()

    def raiser_on(target: Path):
        def raising(first, second) -> bool:
            if str(first) == str(target):
                raise PermissionError(13, "the comparison cannot read")
            return os.path.samefile(first, second)
        return raising

    with monkeypatch.context() as planting:
        planting.setattr(ingest_mod, "_samefile", raiser_on(hub),
                         raising=False)
        assert ingest_mod._reference_skip(project, "libfoo", run_id) is False

    with monkeypatch.context() as planting:
        planting.setattr(ingest_mod, "_samefile", raiser_on(reference),
                         raising=False)
        assert ingest_mod._reference_skip(project, "libfoo", run_id) is False

    # The member loop's block, reaching the loop: the planted member's
    # folder lies strictly under the hub's own ``.reference`` folder,
    # other than the reference's own real path, so the (iii) block
    # answers under and the loop is the place that cannot know.
    under = hub / ".reference" / "other"
    under.mkdir(exist_ok=True)

    def under_reference_folder(target, entry):
        return under

    with monkeypatch.context() as planting:
        planting.setattr(hub_mod, "member_dir", under_reference_folder)
        planting.setattr(ingest_mod, "_samefile", raiser_on(under),
                         raising=False)
        assert ingest_mod._reference_skip(project, "libfoo", run_id) is False


def test_reference_skip_answers_false_when_a_members_folder_stat_cannot_be_read(
        tmp_path, monkeypatch) -> None:
    """The helper's folder read is what cannot know too (ORCH-1135, the
    check's part (d)): one member's folder whose own read raises — not
    absence, a read that fails — leaves the loop unknowable and the gate
    is asked. The read is the module's own ``_stat``, planted to raise
    for one member's folder only. Red on a helper that answered a plain
    ``no`` there: the loop would go on to the next member and the known
    reference close without the gate (row
    cfp63-r5-skip-stat-error-asks-gate)."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    import vsdd.state.surveys.ingest as ingest_mod
    from vsdd.state.store import root_of

    hub = _hub_with_command_keys(tmp_path, "hub-stat-error")
    _reference_clone(hub)
    key = hub_caller(hub, session="co-final-product-63-stat-error")
    code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject", "libfoo",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["ok"] is True, opened
    run_id = opened["run_id"]

    project = root_of(hub)
    assert ingest_mod._reference_skip(project, "libfoo", run_id) is True

    member = os.path.realpath(hub / "repos" / "api")

    def failing_stat(target, *args, **kwargs):
        if os.path.realpath(target) == member:
            raise PermissionError(13, "the folder cannot be read")
        return os.stat(target, *args, **kwargs)

    with monkeypatch.context() as planting:
        planting.setattr(ingest_mod, "_stat", failing_stat, raising=False)
        assert ingest_mod._reference_skip(project, "libfoo", run_id) is False


def test_reference_skip_answers_false_when_a_compared_folders_stat_cannot_be_read(
        tmp_path, monkeypatch) -> None:
    """The helper's folder read cannot know at every place of condition
    (4), under one rule (co-final-product-63-r5-C2-1): a read of the
    compared folder that fails for a reason other than absence leaves the
    answer unknowable and the gate is asked — at the first place (the
    hub's own root), at the second (the hub's own ``.reference`` folder)
    and at the member loop (a member's folder). The world is the known
    reference, where the skip answers ``True`` before any plant and after
    the last; the read is the module's own ``_stat``, planted to raise
    for one folder at a time for the span of one direct call. Red on a
    helper whose failed read answered ``yes``: at the first and at the
    second place the skip would be taken where the function's own rule
    asks the gate (row cfp63-r5-skip-stat-error-yes)."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    import vsdd.state.surveys.ingest as ingest_mod
    from vsdd.state.store import root_of

    hub = _hub_with_command_keys(tmp_path, "hub-stat-error-each-place")
    _reference_clone(hub)
    key = hub_caller(hub, session="co-final-product-63-stat-error-each-place")
    code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject", "libfoo",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["ok"] is True, opened
    run_id = opened["run_id"]

    project = root_of(hub)
    assert ingest_mod._reference_skip(project, "libfoo", run_id) is True

    home = os.path.realpath(project)
    places = {
        "the hub's own root": home,
        "the hub's own .reference folder": os.path.join(home, ".reference"),
        "a member's folder": os.path.realpath(hub / "repos" / "api"),
    }
    for place, folder in places.items():
        asked = []

        def failing_stat(target, *args, _folder=folder, _asked=asked,
                         **kwargs):
            if os.path.realpath(target) == _folder:
                _asked.append(str(target))
                raise PermissionError(13, "the folder cannot be read")
            return os.stat(target, *args, **kwargs)

        with monkeypatch.context() as planting:
            planting.setattr(ingest_mod, "_stat", failing_stat, raising=False)
            answer = ingest_mod._reference_skip(project, "libfoo", run_id)
        assert asked, f"{place}: the planted read was never asked"
        assert answer is False, (
            f"{place}: a read that fails asks the gate, got {answer!r}")
    assert ingest_mod._reference_skip(project, "libfoo", run_id) is True


def test_reference_skip_true_when_a_members_folder_is_gone(
        tmp_path: Path, monkeypatch) -> None:
    """A folder that is not there is no parent (Y1): a member of the
    hub's file whose folder is moved out of the hub after the run opened
    leaves the member loop unanswered for it and the known reference
    still closes without the gate — the skip answers ``True``, by the
    hub's real path and through a link beside it. Red on a helper that
    read the folder's absence as an error to ask the gate on."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    import vsdd.state.surveys.ingest as ingest_mod
    from vsdd.state.store import root_of

    hub = _hub_with_command_keys(tmp_path, "hub-member-gone")
    _reference_clone(hub)
    key = hub_caller(hub, session="co-final-product-63-member-gone")
    code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject", "libfoo",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["ok"] is True, opened
    run_id = opened["run_id"]

    import shutil
    shutil.move(str(hub / "repos" / "api"),
                str(tmp_path / "api-moved-away"))
    assert not (hub / "repos" / "api").exists()

    project = root_of(hub)
    link = tmp_path / "hub-member-gone-link"
    link.symlink_to(hub)
    assert ingest_mod._reference_skip(project, "libfoo", run_id) is True
    assert ingest_mod._reference_skip(link, "libfoo", run_id) is True


def test_reference_skip_on_a_disk_that_folds_case(
        tmp_path: Path) -> None:
    """The real-disk leg of ORCH-1135, run only where the temporary
    directory folds case (rules/auto_allow.py's measure): an absolute
    link target spelled in capitals to a member's folder and to a work
    tree of the hub outside ``.reference`` — the survey opens the
    reference-mode run and the checkpoint asks the gate. On a
    case-sensitive worker this reads skipped; the hosted macOS leg is its
    real measure."""
    from vsdd.rules.auto_allow import _tmp_folds
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    if not _tmp_folds(str(tmp_path)):
        pytest.skip("the temporary folder does not fold case on this disk")

    hub = _hub_with_command_keys(tmp_path, "hub-folded")
    key = hub_caller(hub, session="co-final-product-63-folded")
    _worktree_add(hub, "deploy")
    (hub / ".reference").mkdir(exist_ok=True)
    (hub / ".reference" / "tooly").symlink_to(str(hub).upper() + "/deploy")
    (hub / ".reference" / "apilink").symlink_to(
        str(hub).upper() + "/repos/api")

    for subject in ("tooly", "apilink"):
        code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject", subject,
                                  "--wait", "60", "--json", key=key,
                                  tmp=tmp_path)
        assert code == 0, f"the real reference survey failed: {out}\n{err}"
        opened = json.loads(out)
        assert opened["ok"] is True, opened
        assert opened["config"]["frame"]["mode"] == "reference", opened
        run_id = opened["run_id"]
        head = opened.get("head") or ""
        _store_stage(hub, run_id, head, "port-analysis", "port-analysis")
        _store_stage(hub, run_id, head, "disposition", "disposition")

        code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                                  "--wait", "0", "--json", key=key,
                                  tmp=tmp_path)
        assert code != 0, (subject, out)
        held_ = json.loads(out)
        assert held_["ok"] is False, (subject, held_)


def test_reference_skip_when_the_references_real_path_is_the_hubs_own_reference_folder(
        tmp_path: Path) -> None:
    """The clause ``real != reference`` answered (Y7d): the world of a
    reference whose real path is the hub's own ``.reference`` folder —
    ``.reference`` a work tree, ``.reference/self -> .`` — is the base's
    world: the base's checkpoint asks the gate there, measured by the
    real command by the hub's real path, so the skip answers ``False`` by
    the hub's real path and through a link beside it, and the checkpoint
    by the real path refuses (exit not 0, ``ok: false``, its words not
    pinned). Through the link the checkpoint is the gate side's own
    answer — in this world it answers and the run closes, as the base's
    own through-the-link checkpoint does (measured on the base; the rider
    r4-O1's, no line of this pass's) — and is not pinned. On ``since``
    the skip answered ``True`` there; the row
    cfp63-r5-skip-y7d-folder-itself keeps the narrowed place."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    import vsdd.state.surveys.ingest as ingest_mod

    hub = _hub_with_command_keys(tmp_path, "hub-y7d-reference")
    key = hub_caller(hub, session="co-final-product-63-y7d-reference")
    _worktree_add(hub, ".reference")
    (hub / ".reference" / "self").symlink_to(".")
    link = tmp_path / "hub-y7d-reference-link"
    link.symlink_to(hub)

    code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject", "self",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["ok"] is True, opened
    assert opened["config"]["frame"]["mode"] == "reference", opened
    run_id = opened["run_id"]
    head = opened.get("head") or ""
    _store_stage(hub, run_id, head, "port-analysis", "port-analysis")
    _store_stage(hub, run_id, head, "disposition", "disposition")

    assert ingest_mod._reference_skip(hub, "self", run_id) is False
    assert ingest_mod._reference_skip(link, "self", run_id) is False

    code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "0", "--json", key=key, tmp=tmp_path)
    assert code != 0, out
    held_ = json.loads(out)
    assert held_["ok"] is False, held_

    # Through the link the checkpoint is played and its answer left to the
    # gate side: in this world the gate through the link answers and the
    # run closes, as the base's own through-the-link checkpoint does (the
    # rider r4-O1's spelling sensitivity, no line of this pass's).
    hub_vsdd(link, "checkpoint", "ingest", "--run", run_id, "--wait", "0",
             "--json", key=key, tmp=tmp_path)


def test_reference_skip_answers_false_when_the_strict_samefile_read_errors(
        tmp_path, monkeypatch) -> None:
    """The (Y7d) clause's own read is what cannot know too (ORCH-1135, the
    check's part (e)): in the world of a reference whose real path is the
    hub's own ``.reference`` folder, the strict pair's comparison —
    ``_samefile(real, reference)``, asked after the helper answered
    under — planted to raise, and the clause answers ``False``: the gate
    is asked. The plant raises for the strict pair alone, the calls
    inside the helper having answered already. Red on a clause that read
    the error as ``yes``: the folder itself would lie under itself and
    take the skip (row cfp63-r5-skip-strict-pair-error-asks-gate)."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    import vsdd.state.surveys.ingest as ingest_mod
    from vsdd.state.store import root_of

    hub = _hub_with_command_keys(tmp_path, "hub-strict-pair-error")
    key = hub_caller(hub, session="co-final-product-63-strict-pair")
    _worktree_add(hub, ".reference")
    (hub / ".reference" / "self").symlink_to(".")

    code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject", "self",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    opened = json.loads(out)
    assert opened["ok"] is True, opened
    run_id = opened["run_id"]

    project = root_of(hub)
    assert ingest_mod._reference_skip(project, "self", run_id) is False

    real = (Path(project) / ".reference" / "self").resolve()
    reference = Path(project).resolve() / ".reference"
    assert real == reference
    strict_pairs: list[bool] = []

    def strict_pair_raises(first, second) -> bool:
        if (os.path.realpath(first) == str(real)
                and os.path.realpath(second) == str(reference)):
            strict_pairs.append(True)
            if len(strict_pairs) > 1:
                raise PermissionError(13, "the comparison cannot read")
        return os.path.samefile(first, second)

    with monkeypatch.context() as planting:
        planting.setattr(ingest_mod, "_samefile", strict_pair_raises,
                         raising=False)
        assert ingest_mod._reference_skip(project, "self", run_id) is False
    assert len(strict_pairs) == 2, strict_pairs


def test_reference_skip_and_checkpoint_equal_however_the_root_is_spelled(
        tmp_path: Path) -> None:
    """The class of the second confirm's entry closed (Y7b): in every
    world the round's file builds for a direct call of
    ``_reference_skip`` or for a checkpoint of an ingest at a hub, the
    skip's answer and the checkpoint's answer are equal for the hub's
    real path and for its linked spelling — equal in whether the run
    closes: the skip the same boolean, and the checkpoint either closing
    (exit 0, ``ok: true``, ``status: done``) or not, by each spelling on
    a hub of its own build, the words of a refusal not compared. The
    worlds compared: plain, in, self, root, kept, vault and y7d — whose
    checkpoint half is compared too, the link asked first on a hub of its
    own build, where it refuses as the real path does — the single
    project's world (there the skip answers ``True`` for both spellings,
    V8, and the comparison pins it), the hub member's run, the (W7)
    links to and under a member's folder, the link beside the members
    and its chain of two, the removed-member runs (by ``--repo``, by
    ``--repo`` with a reference folder standing, by ``--subject``), the
    member-subject run with a reference folder, and the member-gone
    world. Red under a one-token break that makes a spelling count at
    the first place — asked by spelling against the root as the caller
    gave it: in the world ``in`` under the break of row
    cfp63-r4-skip-home-real-root (both halves) and in the world ``root``
    under the break of row cfp63-r4-skip-home-root-spelled (the equality
    alone) — and at the second place, in the world ``plain``. The
    member loop's spelling break cannot show in
    a world this test builds through the real commands (every link to or
    under a member's folder is answered at the (iii) block before the
    loop is asked): the direct call of
    test_reference_skip_member_loop_alone_by_identity_at_a_member_behind_a_link
    holds it (row cfp63-r3-skip-member-compare)."""
    from tests.unit.hub_project import caller as hub_caller, vsdd as hub_vsdd

    import vsdd.state.surveys.ingest as ingest_mod

    def world_plain(hub):
        _worktree_add(hub, ".reference/plain")
        return "plain", {}

    def world_in(hub):
        _worktree_add(hub, "deploy")
        (hub / ".reference").mkdir(exist_ok=True)
        (hub / ".reference" / "tooly").symlink_to("../deploy")
        return "tooly", {}

    def world_self(hub):
        _worktree_add(hub, "tools")
        (hub / ".reference").symlink_to(".")
        return "tools", {}

    def world_root(hub):
        (hub / ".reference").mkdir(exist_ok=True)
        (hub / ".reference" / "hublink").symlink_to("..")
        return "hublink", {}

    def world_kept(hub):
        _worktree_add(hub, "kept/wt")
        (hub / ".reference").symlink_to("kept")
        return "wt", {}

    def world_vault(hub):
        vault = hub.parent / "vault"
        vault.mkdir()
        subprocess.run(
            ["git", "-C", str(hub), "worktree", "add",
             str(vault / "libfoo"), "HEAD"],
            check=True, capture_output=True, text=True, timeout=60,
            env=state_fixtures.git_env())
        (hub / ".reference").symlink_to("../vault")
        return "libfoo", {}

    def world_member(hub, key):
        run_id = _open_member_run(tmp_path, hub, key, "--repo", "api")
        return "api", {"run_id": run_id}

    def world_y7d(hub):
        _worktree_add(hub, ".reference")
        (hub / ".reference" / "self").symlink_to(".")
        return "self", {}

    def world_member_link(hub):
        (hub / ".reference").mkdir(exist_ok=True)
        (hub / ".reference" / "apilink").symlink_to("../repos/api")
        return "apilink", {}

    def world_member_under(hub):
        _worktree_add(hub / "repos" / "api", "sub")
        (hub / ".reference").mkdir(exist_ok=True)
        (hub / ".reference" / "hsub").symlink_to("../repos/api/sub")
        return "hsub", {}

    def world_beside(hub):
        _worktree_add(hub, ".reference/plain")
        (hub / ".reference" / "extlink").symlink_to("plain")
        return "extlink", {}

    def world_chain(hub):
        _worktree_add(hub, ".reference/plain")
        (hub / ".reference" / "c1").symlink_to("plain")
        (hub / ".reference" / "c2").symlink_to("c1")
        return "c2", {}

    worlds = (("plain", world_plain, True), ("in", world_in, True),
              ("self", world_self, True), ("root", world_root, True),
              ("kept", world_kept, True), ("vault", world_vault, True),
              ("y7d", world_y7d, True),
              ("member-link", world_member_link, True),
              ("member-under", world_member_under, True),
              ("beside", world_beside, True), ("chain", world_chain, True))
    answers = {}
    for name, build, checkpoints in worlds:
        hub = _hub_with_command_keys(tmp_path, f"eq-{name}-a")
        key = hub_caller(hub, session=f"co-final-product-63-eq-{name}-a")
        subject, state = build(hub)
        code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject", subject,
                                  "--wait", "60", "--json", key=key,
                                  tmp=tmp_path)
        assert code == 0, f"the real reference survey failed: {out}\n{err}"
        opened = json.loads(out)
        assert opened["ok"] is True, (name, opened)
        run_id = opened["run_id"]
        head = opened.get("head") or ""
        _store_stage(hub, run_id, head, "port-analysis", "port-analysis")
        _store_stage(hub, run_id, head, "disposition", "disposition")
        link = tmp_path / f"eq-{name}-a-link"
        link.symlink_to(hub)
        by_real = ingest_mod._reference_skip(hub, subject, run_id)
        by_link = ingest_mod._reference_skip(link, subject, run_id)
        assert by_real is by_link, (name, by_real, by_link)
        code, out, err = hub_vsdd(hub, "checkpoint", "ingest", "--run", run_id,
                                  "--wait", "0", "--json", key=key,
                                  tmp=tmp_path)
        closed_real = json.loads(out)
        answer_real = (code == 0 and closed_real.get("ok") is True
                       and closed_real.get("status") == "done")

        if not checkpoints:
            answers[name] = (by_real, None)
            continue

        hub_b = _hub_with_command_keys(tmp_path, f"eq-{name}-b")
        key_b = hub_caller(hub_b, session=f"co-final-product-63-eq-{name}-b")
        subject_b, _ = build(hub_b)
        code, out, err = hub_vsdd(hub_b, "survey", "ingest", "--subject",
                                  subject_b, "--wait", "60", "--json",
                                  key=key_b, tmp=tmp_path)
        assert code == 0, f"the real reference survey failed: {out}\n{err}"
        opened_b = json.loads(out)
        assert opened_b["ok"] is True, (name, opened_b)
        run_id_b = opened_b["run_id"]
        head_b = opened_b.get("head") or ""
        _store_stage(hub_b, run_id_b, head_b, "port-analysis", "port-analysis")
        _store_stage(hub_b, run_id_b, head_b, "disposition", "disposition")
        link_b = tmp_path / f"eq-{name}-b-link"
        link_b.symlink_to(hub_b)
        code, out, err = hub_vsdd(link_b, "checkpoint", "ingest",
                                  "--run", run_id_b, "--wait", "0", "--json",
                                  key=key_b, tmp=tmp_path)
        closed_link = json.loads(out)
        answer_link = (code == 0 and closed_link.get("ok") is True
                       and closed_link.get("status") == "done")
        assert answer_real == answer_link, (
            name, code, closed_real, closed_link)
        answers[name] = (by_real, answer_real)

    member_hub = _hub_with_command_keys(tmp_path, "eq-member-a")
    member_key = hub_caller(member_hub,
                            session="co-final-product-63-eq-member-a")
    subject, state = world_member(member_hub, member_key)
    run_id = state["run_id"]
    link = tmp_path / "eq-member-a-link"
    link.symlink_to(member_hub)
    by_real = ingest_mod._reference_skip(member_hub, subject, run_id)
    by_link = ingest_mod._reference_skip(link, subject, run_id)
    assert by_real is by_link, ("member", by_real, by_link)
    code, out, err = hub_vsdd(member_hub, "checkpoint", "ingest",
                              "--run", run_id, "--wait", "0", "--json",
                              key=member_key, tmp=tmp_path)
    closed_real = json.loads(out)
    answer_real = (code == 0 and closed_real.get("ok") is True
                   and closed_real.get("status") == "done")
    member_hub_b = _hub_with_command_keys(tmp_path, "eq-member-b")
    member_key_b = hub_caller(member_hub_b,
                              session="co-final-product-63-eq-member-b")
    subject_b, state_b = world_member(member_hub_b, member_key_b)
    run_id_b = state_b["run_id"]
    link_b = tmp_path / "eq-member-b-link"
    link_b.symlink_to(member_hub_b)
    code, out, err = hub_vsdd(link_b, "checkpoint", "ingest", "--run", run_id_b,
                              "--wait", "0", "--json", key=member_key_b,
                              tmp=tmp_path)
    closed_link = json.loads(out)
    answer_link = (code == 0 and closed_link.get("ok") is True
                   and closed_link.get("status") == "done")
    assert answer_real == answer_link, ("member", closed_real, closed_link)
    answers["member"] = (by_real, answer_real)

    import shutil

    def world_removed_repo(hub, tag):
        key = hub_caller(hub, session=f"co-final-product-63-eq-{tag}")
        run = _open_member_run(tmp_path, hub, key, "--repo", "api")
        _drop_entry(hub, "api")
        return key, run

    def world_removed_repo_folder(hub, tag):
        key = hub_caller(hub, session=f"co-final-product-63-eq-{tag}")
        run = _open_member_run(tmp_path, hub, key, "--repo", "api")
        _worktree_add(hub, ".reference/api")
        _drop_entry(hub, "api")
        return key, run

    def world_removed_subject(hub, tag):
        key = hub_caller(hub, session=f"co-final-product-63-eq-{tag}")
        run = _open_member_run(tmp_path, hub, key, "--subject", "api")
        _drop_entry(hub, "api")
        return key, run

    def world_member_subject_reference(hub, tag):
        key = hub_caller(hub, session=f"co-final-product-63-eq-{tag}")
        run = _open_member_run(tmp_path, hub, key, "--subject", "api")
        _drop_entry(hub, "api")
        _worktree_add(hub, ".reference/api")
        head = subprocess.run(
            ["git", "-C", str(hub), "rev-parse", "HEAD"], check=True,
            capture_output=True, text=True, timeout=60,
            env=state_fixtures.git_env()).stdout.strip()
        _store_stage(hub, run, head, "port-analysis", "port-analysis")
        _store_stage(hub, run, head, "disposition", "disposition")
        return key, run

    def world_member_gone(hub, tag):
        key = hub_caller(hub, session=f"co-final-product-63-eq-{tag}")
        _reference_clone(hub)
        code, out, err = hub_vsdd(hub, "survey", "ingest", "--subject",
                                  "libfoo", "--wait", "60", "--json",
                                  key=key, tmp=tmp_path)
        assert code == 0, f"the real reference survey failed: {out}\n{err}"
        opened = json.loads(out)
        assert opened["ok"] is True, opened
        run = opened["run_id"]
        head = opened.get("head") or ""
        _store_stage(hub, run, head, "port-analysis", "port-analysis")
        _store_stage(hub, run, head, "disposition", "disposition")
        shutil.move(str(hub / "repos" / "api"),
                    str(tmp_path / f"api-moved-{tag}"))
        return key, run

    for name, build_world in (
            ("removed-repo", world_removed_repo),
            ("removed-repo-folder", world_removed_repo_folder),
            ("removed-subject", world_removed_subject),
            ("member-subject-reference", world_member_subject_reference),
            ("member-gone", world_member_gone)):
        subject_a = "libfoo" if name == "member-gone" else "api"
        hub_a = _hub_with_command_keys(tmp_path, f"eq-{name}-a")
        key_a, run_a = build_world(hub_a, f"eq-{name}-a")
        link_a = tmp_path / f"eq-{name}-a-link"
        link_a.symlink_to(hub_a)
        by_real = ingest_mod._reference_skip(hub_a, subject_a, run_a)
        by_link = ingest_mod._reference_skip(link_a, subject_a, run_a)
        assert by_real is by_link, (name, by_real, by_link)
        code, out, err = hub_vsdd(hub_a, "checkpoint", "ingest", "--run",
                                  run_a, "--wait", "0", "--json", key=key_a,
                                  tmp=tmp_path)
        closed_a = json.loads(out)
        answer_a = (code == 0 and closed_a.get("ok") is True
                    and closed_a.get("status") == "done")

        hub_b = _hub_with_command_keys(tmp_path, f"eq-{name}-b")
        key_b, run_b = build_world(hub_b, f"eq-{name}-b")
        link_b = tmp_path / f"eq-{name}-b-link"
        link_b.symlink_to(hub_b)
        code, out, err = hub_vsdd(link_b, "checkpoint", "ingest", "--run",
                                  run_b, "--wait", "0", "--json", key=key_b,
                                  tmp=tmp_path)
        closed_b = json.loads(out)
        answer_b = (code == 0 and closed_b.get("ok") is True
                    and closed_b.get("status") == "done")
        assert answer_a == answer_b, (name, closed_a, closed_b)
        answers[name] = (by_real, answer_a)

    project, project_run = _open_single_reference(tmp_path, "eq-single")
    project_link = tmp_path / "eq-single-link"
    project_link.symlink_to(project)
    assert ingest_mod._reference_skip(
        project, "libfoo", project_run) is True
    assert ingest_mod._reference_skip(
        project_link, "libfoo", project_run) is True
