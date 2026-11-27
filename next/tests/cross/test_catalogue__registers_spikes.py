"""The cross test of promise P4 (``catalogue`` -> ``registers-spikes``),
X::open_entry_is_valid (plan section 7).

First runs when ``registers-spikes`` is stacked above ``catalogue`` on the
stack: the real ``[spike-ledger-entry]`` row then carries the promise —
``verdict`` gains a last value ``""``, which makes the key optional, and the
row's ``id`` cell is ``^SP-(\\d{3,})$`` — so what ``vsdd spike open`` writes
passes ``check_text`` on the real table and a flush commits it. Every
assertion here is read against that promise.
"""

from __future__ import annotations

import json
from pathlib import Path

from tests.unit import _repo
from tests.unit import test_registers_spikes_support as sup
from vsdd.state import commits, spikes


def test_open_entry_is_valid(tmp_path):
    """An opened entry — no ``verdict`` key — passes ``check_text`` on the
    real table, and ``commits.flush`` commits it (N1)."""
    root = _repo.make_project(tmp_path)
    # The promise's identifier cell is the ledger's own grammar:
    from vsdd.state.artifacts import check_text, registry

    kind = registry().kinds["spike-ledger-entry"]
    assert kind.id_re is not None
    assert kind.id_re.pattern == spikes.ID_RE.pattern

    code, reply, _ = sup.open_step(root)
    assert code == 0, reply
    entry = reply["entry"]
    rel = entry["path"]
    assert rel == ".factory/spikes/SP-001.md"
    problems = [
        p
        for p in check_text(rel, (root / rel).read_text(encoding="utf-8"), config=project_config(root))
        if p.severity == "error"
    ]
    assert problems == [], [str(p.message) for p in problems]

    # A fourth-digit identifier validates at its own path, and the file the
    # tool wrote is committed by a flush on the real table.
    fourth = dict(entry)
    fourth["id"] = "SP-1000"
    fourth["path"] = ".factory/spikes/SP-1000.md"
    sup.write_entry(root, fourth)
    problems = [
        p
        for p in check_text(
            fourth["path"],
            (root / fourth["path"]).read_text(encoding="utf-8"),
            config=project_config(root),
        )
        if p.severity == "error"
    ]
    assert problems == [], [str(p.message) for p in problems]
    result = commits.flush(root, "the spike ledger's cross test")
    assert result["ok"] is True, result
    assert any(str(f).endswith("spikes/SP-1000.md") for f in result.get("files", [])), result
    _ = json


def project_config(root):
    """The project configuration the row is judged beside."""
    from vsdd.config import load

    return load(Path(root) / ".factory" / "factory.toml")


def test_real_table_accepts_and_flows(tmp_path):
    """The full walk: open through the dispatcher, then flush — on the real
    table, with no stand-in in sight."""
    root = _repo.make_project(tmp_path / "nest")
    code, reply, _ = sup.open_step(root)
    assert code == 0, reply
    stored = spikes.spikes_list(root)[0]
    assert stored["verdict"] == "" and stored["recorded"] == ""
    finding_path = tmp_path / "the finding.json"
    finding_path.write_text(json.dumps(sup.finding(stored["question"], ledger_id=stored["id"])))
    code2, reply2 = sup.spike(
        root, "spike", "record", "--id", stored["id"], "--json-file", str(finding_path),
        "--json", environ=sup.marker_for(root),
    )
    assert code2 == 0 and reply2["state"] == "recorded", reply2
    result = commits.flush(root, "the recorded spike entry")
    assert result["ok"] is True, result
