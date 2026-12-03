"""T16 and T21 of the survey-plan build: the stale specification opened
again (D9), the idea selection applied at the settle step (RI-2), and the
toolchain applied only under the lock (T21)."""

from __future__ import annotations

import json

from . import survey_plan_project as spp
from .state_fixtures import CYCLE

from vsdd.state.decisions import decisions_list

TOOLCHAIN = """\
[commands]
test = "python -m pytest -q"
"""


def test_t16_stale_spec_reopened_once_with_the_files(tmp_path):
    root = spp.make(tmp_path)
    spp.approve_spec(root, CYCLE)
    # The record is committed: the state store flushes it.
    from tests.unit.state_fixtures import spec_file

    spec_file(root, ".factory/placeholder.txt", "settle the record's commit\n")
    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(root, "survey", "spec", "--json", key=key, tmp=tmp_path)
    assert code == 0, json.loads(out)

    # The hand edit: the approved digest no longer matches.
    spp.spec_file(root, ".factory/specs/product/extra.md",
                  "# an extra page\n\nadded by hand\n")
    _invalidate(root)
    code, out, _err = spp.vsdd(root, "survey", "spec", "--json", key=key, tmp=tmp_path)
    data = json.loads(out)
    assert code == 0, data
    _qualified, record = _latest_spec(root)
    assert record["status"] == "open"  # opened again, once
    packet = (root / ".factory" / "cycles" / CYCLE / "decisions" / "spec.md").read_text(
        encoding="utf-8")
    assert "extra.md" in packet  # the changed files are named

    # An uncommitted record is untouched: "flush first" (5.3). The guard is
    # the reopen helper's own: a survey's flush would commit the record
    # before its settle step, so the helper is called without one.
    spp.approve_spec(root, CYCLE)
    # The uncommitted record is made unlike every commit whatever the clock
    # (ORCH-146): the committed leg's digest is the sixteen zeros, this leg
    # writes a value no other leg writes, so the record cannot equal its
    # commit when both approvals fall inside one second.
    _invalidate(root, commit=False, digest="f" * 16)
    from tests.unit.state_fixtures import git_out

    status = git_out(
        root / ".factory", "status", "--porcelain=v1", "--",
        f"cycles/{CYCLE}/decisions/spec.json",
    )
    assert status.strip(), "the uncommitted record must differ from its commit"
    from types import SimpleNamespace

    import pytest

    from vsdd.state.surveys import Frame
    from vsdd.state.surveys.settle import reopen_stale_spec

    frame = Frame(workflow="spec", lock=True, options=(), preconditions=(),
                  gates=(), decision="spec", module=None)
    ctx = SimpleNamespace(root=root, frame=frame, cycle=CYCLE, subject="", errors=[])
    with pytest.raises(Exception, match="flush first"):
        reopen_stale_spec(ctx)
    _qualified, record = _latest_spec(root)
    assert record["status"] == "approved"  # untouched


def test_t16_an_edited_and_a_deleted_tracked_file_are_named(tmp_path):
    """An edited, approved, tracked file — and a deleted one — is named in
    the packet, not only an added one (WR-survey-plan-14)."""
    import json as _json

    root = spp.make(tmp_path)
    key = spp.caller_key(root)
    target = root / ".factory" / "specs" / "product" / "brief.md"
    spp.open_brief_file(root)

    # The edit leg: a tracked specification file edited after the approval.
    code, out, _err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                               tmp=tmp_path)
    assert code == 0, _json.loads(out)  # the flush tracks the brief file
    spp.approve_spec(root, CYCLE)
    target.write_text("---\ntitle: The brief\nstatus: draft\n---\n\nedited by hand\n",
                      encoding="utf-8")
    _invalidate(root)
    code, out, _err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                               tmp=tmp_path)
    assert code == 0, _json.loads(out)
    packet = (root / ".factory" / "cycles" / CYCLE / "decisions" / "spec.md").read_text(
        encoding="utf-8")
    assert "brief.md" in packet  # the edited file is named
    assert "extra.md" not in packet

    # The deletion leg: a tracked specification file removed.
    root = spp.make(tmp_path / "deleted")
    key = spp.caller_key(root)
    gone = root / ".factory" / "specs" / "product" / "doomed.md"
    gone.parent.mkdir(parents=True, exist_ok=True)
    gone.write_text("# doomed\n\ndeleted after the approval\n", encoding="utf-8")
    from tests.unit.state_fixtures import git

    git(root / ".factory", "add", "-A", "--", "specs/product/doomed.md")
    git(root / ".factory", "-c", "user.name=Factory Test",
        "-c", "user.email=factory@example.test", "commit", "-qm",
        "factory: the doomed page")
    spp.approve_spec(root, CYCLE)
    code, out, _err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                               tmp=tmp_path)
    assert code == 0, _json.loads(out)  # the flush commits the record
    gone.unlink()
    _invalidate(root)
    code, out, _err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                               tmp=tmp_path)
    assert code == 0, _json.loads(out)
    packet = (root / ".factory" / "cycles" / CYCLE / "decisions" / "spec.md").read_text(
        encoding="utf-8")
    assert "doomed.md" in packet  # the deleted file is named


def _latest_spec(root):
    pairs = decisions_list(root, kind="spec")
    pairs.sort(key=lambda pair: str(pair[1].get("opened", "")))
    qualified, record = pairs[-1]
    return qualified, record


def _invalidate(root, commit: bool = True, digest: str = "0" * 16):
    import json as _json

    path = root / ".factory" / "cycles" / CYCLE / "decisions" / "spec.json"
    record = _json.loads(path.read_text(encoding="utf-8"))
    record["digest"] = digest
    path.write_text(_json.dumps(record, indent=1) + "\n", encoding="utf-8")
    if commit:
        from tests.unit.state_fixtures import git

        git(root / ".factory", "add", "-A", "--", f"cycles/{CYCLE}/decisions/spec.json")
        git(root / ".factory", "-c", "user.name=Factory Test",
            "-c", "user.email=factory@example.test", "commit", "-qm",
            f"factory: {CYCLE} spec stale")


def test_t21_ri2_the_selection_moves_the_ideas(tmp_path):
    from vsdd.state.decisions import decision_open, settle_decision

    root = spp.make(tmp_path, with_cycle=False)
    ideas = root / ".factory" / "ideas"
    ideas.mkdir(parents=True, exist_ok=True)
    (ideas / "ID-001.md").write_text(
        "---\nid: ID-001\ntitle: Queues are slow\nstatus: proposed\nscore: 7\n---\n"
        "\nThe queue depth hurts.\n",
        encoding="utf-8",
    )
    decision_open(root, cycle="_standing", kind="ideas", packet="# the ideas")
    settle_decision(
        root, "ideas@_standing", "select",
        [("pursue", "ID-001")], "", "s",
    )
    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(root, "survey", "discover", "--json", key=key,
                               tmp=tmp_path)
    data = json.loads(out)
    assert code == 0, data
    text = (ideas / "ID-001.md").read_text(encoding="utf-8")
    assert "status: proposed" not in text  # the idea left proposed (RI-2)


def test_t21_refusal_lands_in_notes(tmp_path):
    from vsdd.state.decisions import decision_open, settle_decision

    root = spp.make(tmp_path, with_cycle=False)
    decision_open(root, cycle="_standing", kind="ideas", packet="# the ideas")
    settle_decision(
        root, "ideas@_standing", "select",
        [("pursue", "ID-999")], "", "s",  # no such idea: the write refuses
    )
    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(root, "survey", "discover", "--json", key=key,
                               tmp=tmp_path)
    data = json.loads(out)
    assert code == 0, data  # the survey starts all the same
    assert any("idea selection" in note for note in data["config"]["notes"])


def test_t21_toolchain_applied_under_the_lock(tmp_path):
    root = spp.make(tmp_path)
    # The toolchain file is part of the specification set: it is written
    # before the approval binds the digest.
    (root / ".factory" / "specs" / "architecture").mkdir(parents=True, exist_ok=True)
    (root / ".factory" / "specs" / "architecture" / "toolchain.toml").write_text(
        TOOLCHAIN, encoding="utf-8",
    )
    spp.approve_spec(root, CYCLE)
    from tests.unit._repo import set_keys

    set_keys(root, "commands", test="")
    key = spp.caller_key(root)

    # Under the lock: at the settle step a lock entry names this run. The
    # probe observes it through the ordered steps of the machine; the row
    # lands after the frame load (WR-survey-plan-C2-2).
    from vsdd.state.locks import lock_entries

    observed: list[bool] = []

    def probe(ctx):
        observed.append(bool(lock_entries(ctx.root)))

    with spp.probe_row("survey", "settle", "lock_probe", probe):
        code, out, _err = spp.vsdd(root, "survey", "plan", "--json", key=key,
                                   tmp=tmp_path)
        data = json.loads(out)
        assert code == 0, data
        assert observed == [True]  # the settle step ran under the lock
        from tomllib import loads

        config = loads((root / ".factory" / "factory.toml").read_text("utf-8"))
        assert config["commands"]["test"] == "python -m pytest -q"


def test_t21_a_busy_registry_is_a_note(tmp_path):
    """``apply_selection`` answering ``busy`` — the flush lock held by
    another process — is the survey's note, never silence
    (WR-survey-plan-19, part 1)."""
    import subprocess
    import sys
    import time

    root = spp.make(tmp_path, with_cycle=False)
    ideas = root / ".factory" / "ideas"
    ideas.mkdir(parents=True, exist_ok=True)
    (ideas / "ID-001.md").write_text(
        "---\nid: ID-001\ntitle: Queues are slow\nstatus: proposed\nscore: 7\n---\n"
        "\nThe queue depth hurts.\n",
        encoding="utf-8",
    )
    from vsdd.state.decisions import decision_open, settle_decision

    decision_open(root, cycle="_standing", kind="ideas", packet="# the ideas")
    settle_decision(root, "ideas@_standing", "select",
                    [("pursue", "ID-001")], "", "s")

    # Another process holds flush.lock while the survey runs.
    lock_path = root / ".factory" / "local" / "flush.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    holder_ready = root / "holder-ready"
    holder = subprocess.Popen(
        [sys.executable, "-B", "-c",
         "import fcntl, sys, time\n"
         "handle = open(sys.argv[1], 'a+')\n"
         "fcntl.flock(handle.fileno(), fcntl.LOCK_EX)\n"
         "open(sys.argv[2], 'w').write('held')\n"
         "time.sleep(30)\n",
         str(lock_path), str(holder_ready)],
    )
    try:
        deadline = time.monotonic() + 10
        while not holder_ready.exists() and time.monotonic() < deadline:
            time.sleep(0.1)
        assert holder_ready.exists()
        key = spp.caller_key(root)
        code, out, _err = spp.vsdd(root, "survey", "discover", "--json", key=key,
                                   tmp=tmp_path)
        data = json.loads(out)
        assert code == 0, data  # the survey starts all the same
        notes = [note for note in data["config"]["notes"]
                 if "idea selection" in note]
        assert notes, data
        assert "could not be applied" in notes[0], notes
    finally:
        holder.terminate()
        holder.wait(timeout=10)


def test_t21_any_result_code_is_a_note(tmp_path, monkeypatch):
    """Any non-empty result code of ``apply_selection`` is noted; a mutant
    keeping only the two known codes stays silent on a third
    (WR-survey-plan-19, part 2)."""
    from vsdd.state import registers
    from vsdd.state.decisions import decision_open, settle_decision

    root = spp.make(tmp_path, with_cycle=False)
    decision_open(root, cycle="_standing", kind="ideas", packet="# the ideas")
    settle_decision(root, "ideas@_standing", "select",
                    [("pursue", "ID-001")], "", "s")

    def mystery(root, values, decided, *, config, wait=3.0):
        return {"code": "quarantined", "error": "the proofs quarantine the file",
                "changed": 0, "unchanged": 0}

    monkeypatch.setattr(registers, "apply_selection", mystery)
    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(root, "survey", "discover", "--json", key=key,
                               tmp=tmp_path)
    data = json.loads(out)
    assert code == 0, data  # the survey starts all the same
    notes = [note for note in data["config"]["notes"]
             if "idea selection" in note]
    assert notes, data
    assert "quarantined" in notes[0] or "the proofs quarantine" in notes[0], notes
