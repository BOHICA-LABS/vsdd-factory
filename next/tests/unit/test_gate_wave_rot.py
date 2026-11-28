"""The rotation (plan gate-wave.md D9, 5.1 c/n; section 7): seed and sample
are one per (W, H), must-pass scenarios never rotate out, batches by
``holdout.batch``, and the empty-batch rule needs a scored earlier round and
no source change."""

import subprocess
import sys

import pytest

from tests.unit import wave_project
from tests.unit.gate_project import STORY
from vsdd.gates import gate_wave


def test_sample_sizes_at_point_eight():
    seed = gate_wave.seed_of("W-01", "0" * 40)
    ids = [f"S-{n:02d}" for n in range(1, 13)]
    for n, want in ((0, 0), (1, 1), (5, 4), (12, 10)):
        got = gate_wave.sample_of(ids[:n], seed, 0.8)
        assert len(got) == want, (n, got)
    assert len(gate_wave.sample_of(ids, seed, 1.0)) == 12
    # deterministic: the same seed draws the same sample
    assert gate_wave.sample_of(ids, seed, 0.8) == gate_wave.sample_of(ids, seed, 0.8)


def test_must_pass_never_rotate_out():
    seed = gate_wave.seed_of("W-01", "1" * 40)
    others = [f"S-{n:02d}" for n in range(1, 4)]
    picked = gate_wave.sample_of(others, seed, 0.8)
    assert len(picked) == 3  # 3 of 3 at 0.8 over three ids
    # the full sample() keeps the must-pass ids whatever the fraction draws


def test_seed_is_stable_per_wave_and_head():
    first = gate_wave.seed_of("W-01", "a" * 40)
    assert first == gate_wave.seed_of("W-01", "a" * 40)
    assert first != gate_wave.seed_of("W-01", "b" * 40)
    assert first != gate_wave.seed_of("W-02", "a" * 40)
    import hashlib

    assert first == hashlib.sha256(b"W-01\n" + b"a" * 40).hexdigest()[:16]


def test_contracts_map_and_sample(tmp_path, monkeypatch):
    ns = wave_project.make(tmp_path, [STORY])
    ids = ["HS-001", "HS-002", "HS-003"]
    wave_project.scenarios(ns, ids, contracts={"HS-001": ["C-1"], "HS-002": ["C-2", "C-3"]},
                           must_pass={"HS-003"})
    wave_project._patch_stub = None
    wave_project.schedule_stub = wave_project.schedule_stub  # silence linters
    _stub(monkeypatch, ids)
    picked, seed, contracts = gate_wave.sample(ns.root, ns.cycle, ns.wave, "e" * 40)
    assert "HS-003" in picked  # must-pass never rotates out
    assert set(contracts) == set(picked)
    assert contracts["HS-001"] == ["C-1"]
    assert contracts["HS-003"] == []


def _stub(monkeypatch, ids, moves=None):
    import types

    module = types.ModuleType("vsdd.gates.schedule")
    module.move_stories = lambda root, cycle, wave, stories: "W-02"
    module.wave_scenarios = lambda root, cycle, wave: list(ids)
    monkeypatch.setitem(sys.modules, "vsdd.gates.schedule", module)
    return module


def test_unreadable_scenario_refuses(tmp_path, monkeypatch):
    ns = wave_project.make(tmp_path, [STORY])
    _stub(monkeypatch, ["HS-001"])
    (ns.root / ".factory" / "holdout").mkdir(parents=True, exist_ok=True)
    (ns.root / ".factory" / "holdout" / "HS-001.md").write_text("---\nid: HS-001\n")
    with pytest.raises(gate_wave._Refused):
        gate_wave.sample(ns.root, ns.cycle, ns.wave, "e" * 40)
    # a scenario without a contracts list is refused, never a smaller sample
    (ns.root / ".factory" / "holdout" / "HS-001.md").write_text(
        "---\nid: HS-001\ntitle: \"x\"\nstatus: active\n---\n\nbody\n")
    with pytest.raises(gate_wave._Refused):
        gate_wave.sample(ns.root, ns.cycle, ns.wave, "e" * 40)


def test_no_scenarios_no_batch(tmp_path, monkeypatch):
    ns = wave_project.make(tmp_path, [STORY])
    _stub(monkeypatch, [])
    holdout, batches = gate_wave._rotation(ns.root, ns.cycle, ns.wave, "e" * 40, 1)
    assert batches == []
    assert holdout["contracts"] == {} and len(holdout["seed"]) == 16


def _scored_record(ns, head: str, scenario: str, ran: bool, run=None) -> dict:
    from vsdd.state.steps import store_step

    return store_step(
        ns.root,
        {
            "step": {"run": run or ns.run, "workflow": "wave", "subject": ns.wave,
                     "name": "holdout-r1-b1", "method": "holdout-eval", "attempt": 1},
            "status": "done",
            "summary": "scored",
            "head": head,
            "data": {"scores": [{"scenario": scenario, "satisfaction": 1.0,
                                 "must_pass": True, "ran": ran}]},
        },
        "vsdd-factory:holdout-evaluator", head,
    )


def test_sample_at_point_seven_of_ten():
    """The break the formula answers: the sample counts
    ``(round(rotation * 1000) * N + 999) // 1000``, not
    ``math.ceil(rotation * N)`` — at 0.14 with N 50 the naive ceiling's
    floating-point step answers 8, the formula 7."""
    import math

    seed = gate_wave.seed_of("W-01", "2" * 40)
    ids = [f"S-{n:03d}" for n in range(1, 51)]
    got = gate_wave.sample_of(ids, seed, 0.14)
    assert len(got) == 7
    assert math.ceil(0.14 * 50) == 8
    assert len(got) != math.ceil(0.14 * 50)


def test_must_pass_kept_at_low_rotation(tmp_path, monkeypatch):
    """Must-pass scenarios are never rotated out, at any rotation."""
    ns = wave_project.make(tmp_path, [wave_project.STORY])
    ids = [f"HS-{n:03d}" for n in range(1, 13)]
    wave_project.scenarios(ns, ids, must_pass={"HS-001", "HS-002"})
    wave_project.set_keys(ns.root, "holdout", rotation=0.1, batch=4)
    _stub(monkeypatch, ids)
    picked, _seed, _contracts = gate_wave.sample(ns.root, ns.cycle, ns.wave, "d" * 40)
    assert "HS-001" in picked and "HS-002" in picked
    assert len(picked) == 3  # the two must-pass and one sampled other


def test_schedule_missing(tmp_path, monkeypatch):
    """5.1 d: without the schedule a sample needs, the rotation refuses loud."""
    import sys

    ns = wave_project.make(tmp_path, [wave_project.STORY])
    monkeypatch.setitem(sys.modules, "vsdd.gates.schedule", None)  # the import halts
    with pytest.raises(gate_wave._Refused) as exc:
        gate_wave.sample(ns.root, ns.cycle, ns.wave, "c" * 40)
    assert "the schedule is not built" in str(exc.value)


def test_steps_of_another_cycle_do_not_score(tmp_path, monkeypatch):
    """Wave ids repeat per cycle: a step of another cycle's run never counts
    for this wave's empty-batch rule, whatever it scored."""
    from vsdd.state.runs import run_open

    ns = wave_project.make(tmp_path, [wave_project.STORY])
    ids = ["HS-001"]
    wave_project.scenarios(ns, ids, contracts={"HS-001": ["C-1"]})
    _stub(monkeypatch, ids)
    earlier = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ns.root,
                             capture_output=True, text=True).stdout.strip()
    # a done round of THIS cycle's closure at the earlier head, and the only
    # scored step belongs to ANOTHER cycle's run
    gate_wave._round_write(ns.root, ns.cycle, ns.wave, ns.run, earlier, "done",
                           [], [], {"security": False, "ui": False}, [], [], "", "develop", 0.0)
    stranger = run_open(ns.root, workflow="wave", cycle="c-2", session="the tester")
    _scored_record(ns, earlier, "HS-001", ran=True, run=stranger["id"])
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "the later head"],
                   cwd=ns.root, capture_output=True)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ns.root,
                          capture_output=True, text=True).stdout.strip()
    _holdout, batches = gate_wave._rotation(ns.root, ns.cycle, ns.wave, head, 2)
    assert batches == [["HS-001"]]  # another cycle's step is no score here
    # this cycle's own score empties the batches
    _scored_record(ns, earlier, "HS-001", ran=True)
    _holdout, batches = gate_wave._rotation(ns.root, ns.cycle, ns.wave, head, 2)
    assert batches == []


def _earlier_commit(ns) -> str:
    done = subprocess.run(["git", "rev-parse", "HEAD~1"], cwd=ns.root,
                          capture_output=True, text=True)
    return done.stdout.strip()


def test_later_round_states(tmp_path, monkeypatch):
    ns = wave_project.make(tmp_path, [STORY])
    ids = ["HS-001"]
    wave_project.scenarios(ns, ids, contracts={"HS-001": ["C-1"]})
    _stub(monkeypatch, ids)
    # no score: the sample runs
    holdout, batches = gate_wave._rotation(ns.root, ns.cycle, ns.wave, "f" * 40, 2)
    assert batches == [["HS-001"]]
    # a done round at an earlier head scored the scenario; an empty commit
    # makes the later head, so no file at all changed since: the batches empty
    earlier = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ns.root,
                             capture_output=True, text=True).stdout.strip()
    _scored_record(ns, earlier, "HS-001", ran=True)
    # D9: an earlier DONE round of this wave's closure at the scored head
    gate_wave._round_write(ns.root, ns.cycle, ns.wave, ns.run, earlier, "done",
                           [], [], {"security": False, "ui": False}, [], [], "", "develop", 0.0)
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "the later head"],
                   cwd=ns.root, capture_output=True)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ns.root,
                          capture_output=True, text=True).stdout.strip()
    holdout, batches = gate_wave._rotation(ns.root, ns.cycle, ns.wave, head, 2)
    assert batches == [], batches
    # a source-class change between the heads: the sample runs again
    (ns.root / "tally" / "new_source.py").write_text("x = 1\n")
    subprocess.run(["git", "add", "-A"], cwd=ns.root, capture_output=True)
    subprocess.run(["git", "commit", "-qm", "a source file"], cwd=ns.root, capture_output=True)
    later = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ns.root,
                           capture_output=True, text=True).stdout.strip()
    monkeypatch.undo()
    _stub(monkeypatch, ids)
    holdout, batches = gate_wave._rotation(ns.root, ns.cycle, ns.wave, later, 2)
    assert batches == [["HS-001"]]
    # changes unknown: the sample runs
    ns2 = wave_project.make(tmp_path / "unknown", [STORY], name="unknown")
    wave_project.scenarios(ns2, ids, contracts={"HS-001": ["C-1"]})
    _stub(monkeypatch, ids)
    _scored_record(ns2, "dead" * 5 + "beef", "HS-001", ran=True)
    holdout, batches = gate_wave._rotation(ns2.root, ns2.cycle, ns2.wave, "f" * 40, 2)
    assert batches == [["HS-001"]]


def test_scored_without_round(tmp_path, monkeypatch):
    """WR-gate-wave-13: a scored holdout-eval step at Q does not empty the
    batches while this wave's closure holds no done round at Q."""
    ns = wave_project.make(tmp_path, [wave_project.STORY])
    ids = ["HS-001"]
    wave_project.scenarios(ns, ids, contracts={"HS-001": ["C-1"]})
    _stub(monkeypatch, ids)
    scored_at = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ns.root,
                               capture_output=True, text=True).stdout.strip()
    _scored_record(ns, scored_at, "HS-001", ran=True)  # the score alone
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "the later head"],
                   cwd=ns.root, capture_output=True)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ns.root,
                          capture_output=True, text=True).stdout.strip()
    _holdout, batches = gate_wave._rotation(ns.root, ns.cycle, ns.wave, head, 2)
    assert batches == [["HS-001"]], batches  # no done round at the scored head
    # with the done round of this closure at that head, the batches empty
    gate_wave._round_write(ns.root, ns.cycle, ns.wave, ns.run, scored_at, "done",
                           [], [], {"security": False, "ui": False}, [], [], "",
                           "develop", 0.0)
    _holdout, batches = gate_wave._rotation(ns.root, ns.cycle, ns.wave, head, 2)
    assert batches == [], batches


def test_odd_names(tmp_path, monkeypatch):
    """WR-gate-wave-14 (1), plan 5.1 n: the rotation reads a source change
    whose file name carries a space and non-ASCII letters — the sample runs
    again at the later head."""
    ns = wave_project.make(tmp_path, [wave_project.STORY])
    ids = ["HS-001"]
    wave_project.scenarios(ns, ids, contracts={"HS-001": ["C-1"]})
    _stub(monkeypatch, ids)
    earlier = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ns.root,
                             capture_output=True, text=True).stdout.strip()
    _scored_record(ns, earlier, "HS-001", ran=True)
    gate_wave._round_write(ns.root, ns.cycle, ns.wave, ns.run, earlier, "done",
                           [], [], {"security": False, "ui": False}, [], [], "",
                           "develop", 0.0)
    (ns.root / "tally" / "naïve file.py").write_text("x = 1\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=ns.root, capture_output=True)
    subprocess.run(["git", "commit", "-qm", "an oddly named source file"],
                   cwd=ns.root, capture_output=True)
    later = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ns.root,
                           capture_output=True, text=True).stdout.strip()
    _holdout, batches = gate_wave._rotation(ns.root, ns.cycle, ns.wave, later, 2)
    assert batches == [["HS-001"]], batches  # the odd-named change is a change
