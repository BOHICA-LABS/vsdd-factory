"""The walled seam through the real commands (plan widen/wave-3/spike-walled
7, ``s``): a product-owner's dispatch opened, recorded and validated through
the hook runner, the launcher and the real read-walls rule; the walled
runner's finish is held until it records. Paths are quoted, for a temporary
root holding a space and an é (O9)."""

from __future__ import annotations

import json
import shlex

from tests.hooks import test_spike_bounds_support as sup
from tests.unit import test_registers_spikes_support as rs_sup
from tests.unit.test_registers_spikes_support import promised_registry  # noqa: F401
from tests.unit.test_spike_walled_support import WALLED_REL
from vsdd.hooks import registry as _hook_registry

PO = "vsdd-factory:product-owner"
IMPL = "vsdd-factory:implementer"

WALLS = next(entry for entry in _hook_registry.RULES if entry.id == "read-walls")
ROWS = (WALLS, sup.ROW)

WAL_REL = WALLED_REL


def test_dispatch_walled(tmp_path):
    """O1, O5, B2 through the real ``SB``, ``admissions``, ``read-walls`` and
    launcher: the product-owner's dispatch opens a walled entry, the runner
    works and records, a flush and ``vsdd validate`` take the file, ``list
    spike-ledger-entry`` prints it by id and path, ``refs`` hides it without
    the flag, and an implementer is kept out of the worktree's file by
    read-walls."""
    root = sup.make_project(tmp_path / "proj é")
    code, _out, err = sup.fire(
        root,
        sup.payload(root, "Agent", {"subagent_type": sup.SPIKE, "prompt": "go"},
                    agent_id="a-po", agent_type=PO),
        entries=(sup.ROW,),
    )
    assert code == 0, err
    request = root / "question.json"
    request.write_text(json.dumps(rs_sup.spike_request("Dispatched walled seam")))
    from vsdd.hooks import admissions as admissions_lib

    real = admissions_lib.asker_types
    admissions_lib.asker_types = (
        lambda project, *, session_id, agent_id, now="": [PO]
    )
    try:
        code2, reply = sup.open_as(
            root,
            f"vsdd spike open --question-file {shlex.quote(str(request))} --json",
            agent_id="a-runner",
        )
    finally:
        admissions_lib.asker_types = real
    assert code2 == 0 and reply["state"] == "opened", reply
    entry_id = reply["entry"]["id"]
    entry_path = root / WAL_REL / f"{entry_id}.md"
    assert entry_path.is_file()
    # the sealed reply carries no question
    assert reply["entry"]["question"] == "" and reply["finding"] is None
    # the runner's guarded calls pass now
    code3, _out, err = sup.fire(root, sup.payload(root, "Bash", {"command": "ls"}))
    assert code3 == 0, err
    # the finish is refused until the record: once (O9)
    code4, _out, _err = sup.fire(
        root, sup.payload(root, "StructuredOutput", {"summary": "x"},
                          agent_id="a-runner"))
    assert code4 == 10
    finding = rs_sup.finding("Dispatched walled seam", ledger_id=entry_id)
    finding_path = root / "finding.json"
    finding_path.write_text(json.dumps(finding), encoding="utf-8")
    code5, recorded = sup.open_as(
        root,
        f"vsdd spike record --id {shlex.quote(entry_id)} "
        f"--json-file {shlex.quote(str(finding_path))} --json",
        agent_id="a-runner",
    )
    assert code5 == 0 and recorded["state"] == "recorded", recorded
    assert recorded["entry"]["question"] == "" and recorded["finding"] is None
    # the recorded finish passes
    code6, _out, err = sup.fire(root, sup.payload(root, "StructuredOutput",
                                                  {"summary": "x"}, agent_id="a-runner"))
    assert code6 == 0, err
    # O5: the views, through the launcher
    from vsdd.state import commits

    flushed = commits.flush(root, "test: the walled seam")
    # the flush takes the walled file: whatever else stays uncommitted is
    # not this unit's question
    assert flushed["state"] in ("committed", "clean", "partial"), flushed
    assert any("_spikes" in name for name in flushed.get("files", [])), flushed
    from tests.unit.test_registers_spikes_support import spike

    code7, listed = spike(root, "list", "spike-ledger-entry", "--json")
    assert code7 == 0, listed
    assert entry_id in json.dumps(listed)
    code8, validated = spike(root, "validate", "--json")
    problems = validated.get("problems", [])
    # exact: the support project's placeholder scenario has no id, and that
    # is the only fault — the walled entry itself validates clean
    assert code8 == 1, validated
    assert problems and all(p["path"] == ".factory/holdout/HS-001.md"
                            for p in problems), validated
    assert all("_spikes" not in p["path"] for p in problems), validated
    code9, refs_plain = spike(root, "refs", entry_id, "--json")
    assert refs_plain.get("targets") == [], refs_plain
    code10, refs_walled = spike(root, "refs", entry_id, "--include-walled", "--json")
    assert code10 == 0, refs_walled
    # B2: an implementer reads the walled file — read-walls blocks, the read
    # as a denied class, the flagged refs call as a denied reveal
    code11, _out, err = sup.fire(
        root,
        sup.payload(root, "Read", {"file_path": str(entry_path)}, agent_id="a-impl",
                    agent_type=IMPL),
        entries=ROWS,
    )
    assert code11 == 10, err
    assert "read-walls/class_denied" in err, err
    code12, _out, err = sup.fire(
        root,
        sup.payload(root, "Bash",
                    {"command": f"vsdd refs {shlex.quote(entry_id)} "
                                f"--include-walled --json"},
                    agent_id="a-impl", agent_type=IMPL),
        entries=ROWS,
    )
    assert code12 == 10, err
    assert "read-walls/reveal_denied" in err, err
    _ = code, code9, refs_plain


def test_runner_held(tmp_path):
    """O9: a project path with a space and an é; an unrecorded walled
    runner's finish is refused, and the held finish names its remedy."""
    root = sup.make_project(tmp_path / "a proj é")
    code, _out, err = sup.fire(
        root,
        sup.payload(root, "Agent", {"subagent_type": sup.SPIKE, "prompt": "go"},
                    agent_id="a-po", agent_type=PO),
        entries=(sup.ROW,),
    )
    assert code == 0, err
    request = root / "question.json"
    request.write_text(json.dumps(rs_sup.spike_request("Held finish question")))
    from vsdd.hooks import admissions as admissions_lib

    real = admissions_lib.asker_types
    admissions_lib.asker_types = (
        lambda project, *, session_id, agent_id, now="": [PO]
    )
    try:
        code2, reply = sup.open_as(
            root,
            f"vsdd spike open --question-file {shlex.quote(str(request))} --json",
            agent_id="a-held-runner",
        )
    finally:
        admissions_lib.asker_types = real
    assert code2 == 0, reply
    entry_id = reply["entry"]["id"]
    assert reply["entry"]["path"].startswith(WAL_REL), reply["entry"]["path"]
    code3, out, err = sup.fire(root, sup.payload(root, "StructuredOutput",
                                                 {"summary": "x"},
                                                 agent_id="a-held-runner"))
    assert code3 == 10, err
    assert "finish_unrecorded" in err, err
    assert "spike record --id" in err, err
    # after the record the finish passes
    finding = rs_sup.finding("Held finish question", ledger_id=entry_id)
    finding_path = root / "finding.json"
    finding_path.write_text(json.dumps(finding), encoding="utf-8")
    code4, recorded = sup.open_as(
        root,
        f"vsdd spike record --id {shlex.quote(entry_id)} "
        f"--json-file {shlex.quote(str(finding_path))} --json",
        agent_id="a-held-runner",
    )
    assert code4 == 0, recorded
    code5, _out, err = sup.fire(root, sup.payload(root, "StructuredOutput",
                                                  {"summary": "x"},
                                                  agent_id="a-held-runner"))
    assert code5 == 0, err
