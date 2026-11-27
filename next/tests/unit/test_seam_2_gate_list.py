"""The public gate list (wave-2 ORDER.md section 3, item 4): every name of
``gate_evidence.GATES`` writes an evidence record that reads back, a name
outside the list and the empty name are refused ``schema_invalid`` with
nothing written, and the lookup for a gate whose module is not built stays
loud."""

from __future__ import annotations

import pytest

from .state_fixtures import make_project
from vsdd.state import gate_evidence
from vsdd.state.store import StoreRefused

SHA = "1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b"  # 40 hex


def test_gates_is_the_designs_list():
    assert gate_evidence.GATES == (
        "red",
        "green",
        "demo",
        "spec",
        "plan",
        "wave",
        "release",
        "ingest",
        "contracts",
        "integration",
        "sweep",
        "review",
        "route",
    )


def test_every_gate_writes_a_record_that_reads_back(tmp_path):
    root = make_project(tmp_path)
    for gate in gate_evidence.GATES:
        record = {"gate": gate, "subject": "S-1.01", "sha": SHA, "passed": True}
        if gate == "red":
            # A passing red record carries the complete frozen set (records/evidence.md).
            record["frozen"] = [{"file": "tests/x.py", "sha": "aa"}]
            record["tests"] = ["tests/x.py::t"]
            record["criteria"] = {"AC-1": ["tests/x.py::t"]}
        written = gate_evidence.evidence_write(root, record)
        assert written["seq"] >= 1
        read_back = gate_evidence.evidence_read(root, "S-1.01", gate, SHA)
        assert read_back is not None, gate
        assert read_back["gate"] == gate and read_back["passed"] is True


def test_an_unknown_gate_and_the_empty_gate_are_refused(tmp_path):
    root = make_project(tmp_path)
    for gate in ("nope", ""):
        with pytest.raises(StoreRefused) as exc:
            gate_evidence.evidence_write(
                root, {"gate": gate, "subject": "S-1.01", "sha": SHA, "passed": True}
            )
        assert exc.value.code == "schema_invalid"
    assert list((root / ".factory" / "local" / "evidence" / "S-1.01").glob("*.json")) == []


def test_the_lookup_of_a_gate_with_no_built_module_is_loud(tmp_path):
    root = make_project(tmp_path)
    with pytest.raises(StoreRefused) as exc:
        gate_evidence.evidence(root, "spec", "S-1.01")
    assert exc.value.code == "gate_lookup_not_built"
