"""The demo gate's report fallback (the widen plan's D12; finding
S4B-delivery-2): the record found by patch id carries a rebased-from commit,
whose report copy may be gone; the head's copy is read before the gate
fails as built."""

from tests.unit.gate_project import STORY, run_gate
from tests.unit.test_gate_demo import demo_ready
from vsdd.gates import gate_demo
from vsdd.state.gate_evidence import evidence_dir, evidence_read


def test_patch_id_report(tmp_path, monkeypatch):
    """D12: the record's `.xml` gone, the head's there; with neither, fails
    as built (`dem::patch_id_report`)."""
    root, run, env, _green = demo_ready(tmp_path)
    code, first, _err = run_gate(root, "gate", "demo", "--story", STORY, "--run", run, env=env)
    assert code == 0 and first["passed"] is True, first["failures"]
    head = first["sha"]
    head_xml = evidence_dir(root, STORY) / f"green.{head[:12]}.xml"
    assert head_xml.is_file()

    # a record found by patch id carries another commit's sha, and the demo
    # record for the head is gone: the gate measures again
    evidence_dir(root, STORY).joinpath(f"demo.{head[:12]}.json").unlink()
    rebased_from = "1" * 40
    real = evidence_read(root, STORY, "green", head)
    monkeypatch.setattr(gate_demo, "evidence", lambda *a, **k: dict(real, sha=rebased_from))

    code, second, _err = run_gate(root, "gate", "demo", "--story", STORY, "--run", run, env=env)
    assert code == 0 and second["passed"] is True, second["failures"]

    # with neither copy the gate fails as built
    evidence_dir(root, STORY).joinpath(f"demo.{head[:12]}.json").unlink()
    head_xml.unlink()
    code, third, _err = run_gate(root, "gate", "demo", "--story", STORY, "--run", run, env=env)
    assert code == 1 and third["passed"] is False
    assert any("the green report copy is missing" in one for one in third["failures"])
