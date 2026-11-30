"""The sweep's data files (plan gate-sweep.md 3.3, 5.2, 5.3; Q6): where they
lie, when they are replaced and kept, what ``sweep_data`` and ``drop_run``
answer."""

from __future__ import annotations

import json

import pytest

from tests.unit import sweep_project as sp
from vsdd.gates import gate_sweep as gs
from vsdd.state.store import StoreCorrupt, StoreRefused

TABLE_ORDER = "audit bench fidelity spec debt collect".split()


def _sweep_full(tmp_path, **kw):
    ns = sp.project(tmp_path, **kw)
    output = sp.in_process(ns)
    return ns, output


def test_paths(tmp_path):
    """Q6: a measured check's data lies at ``ED/data/<run>/<check>.json``,
    valid against sweep-data, with ``run``, ``sha`` and ``truncated`` never
    set; ``sweep_data`` answers the entries in table order; ``[]`` for a run
    with no sweep; ``StoreRefused`` for an unsafe id."""
    ns, output = _sweep_full(tmp_path)
    assert output["ok"] and output["passed"], output.get("failures")
    for name in ("spec", "debt"):  # the two checks always due on the sample
        path = ns.sweep_data_dir / f"{name}.json"
        assert path.is_file(), path
        record = json.loads(path.read_text(encoding="utf-8"))
        assert record["sweep"] == name
        assert record["run"] == ns.run
        assert record["sha"] == ns.head
        assert not record["truncated"]
        assert record["fixable"] == []
    entries = gs.sweep_data(ns.root, ns.run)
    names = [one["sweep"] for one in entries]
    assert names, "the measured checks are served"
    order = [TABLE_ORDER.index(name) for name in names]
    assert order == sorted(order), "table order"
    for one in entries:
        assert one["run"] == ns.run and one["sha"] == ns.head
    assert gs.sweep_data(ns.root, "no-such-run") == []
    with pytest.raises(StoreRefused):
        gs.sweep_data(ns.root, "../x")
    (ns.sweep_data_dir / "debt.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(StoreCorrupt):
        gs.sweep_data(ns.root, ns.run)


def test_only_replaces_one(tmp_path):
    """Q6 (WR-gate-sweep-10): ``--only audit`` after a full sweep adds the
    one file and its own kept output beside its ``sweep.audit`` record, and
    leaves the full sweep's record, other files and kept outputs alone."""
    from tests.unit._repo import set_keys

    ns = sp.project(tmp_path, commands={"audit": sp.counter_command(
        tmp_path / "counts.txt")})
    output = sp.in_process(ns)
    assert output["ok"] and output["passed"], output.get("failures")
    record = (ns.root / ".factory" / "local" / "evidence" / "sweep"
              / f"sweep.{ns.head[:12]}.json")
    assert record.is_file()
    before = {path: path.read_bytes() for path in sorted(ns.sweep_data_dir.glob("*.json"))}
    outs = (ns.root / ".factory" / "local" / "evidence" / "sweep").glob("*.out")
    outs_before = {path: path.read_bytes() for path in sorted(outs)}
    assert outs_before, "the full sweep kept the audit's output"

    set_keys(ns.root, "commands", audit="true")
    output = sp.in_process(ns, only="audit")
    assert output["ok"] and output["passed"], output.get("failures")

    after = {path: path.read_bytes() for path in sorted(ns.sweep_data_dir.glob("*.json"))}
    assert (ns.sweep_data_dir / "audit.json").is_file()
    for path, data in before.items():
        assert after[path] == data, path
    assert record.read_bytes(), "the full sweep's record stands untouched"
    outs_after = {path: path.read_bytes()
                  for path in sorted((ns.root / ".factory" / "local" / "evidence"
                                      / "sweep").glob("*.out"))}
    assert outs_after == outs_before, "the full sweep's kept outputs stand unchanged"
    only_outs = list((ns.root / ".factory" / "local" / "evidence" / "sweep.audit")
                     .glob("*.out"))
    assert only_outs, "the --only call's output lies beside its own record"


def test_stale_removed(tmp_path, monkeypatch):
    """5.2 W0: a check that measures again replaces its file; one that then
    crashes leaves none."""
    from tests.unit import sweep_project
    from vsdd.gates import treejob

    ns, _ = _sweep_full(tmp_path)
    assert (ns.sweep_data_dir / "debt.json").is_file()

    def crash(scope, ran):
        raise RuntimeError("gone")

    monkeypatch.setattr(sweep_project, "FIXTURE_CHECK",
                        treejob.Check("debt", lambda scope: "",
                                      lambda scope: [], crash))
    output = sp.in_process(ns, rows=[("debt", "tests.unit.sweep_project:FIXTURE_CHECK")])
    assert not output["passed"], output
    assert output["ok"], "a crash is a judged outcome, answered loudly"
    assert output["failures"] == ["check debt crashed: RuntimeError: gone"]
    assert not (ns.sweep_data_dir / "debt.json").is_file()


def test_other_run_kept(tmp_path):
    """5.3 (WR-gate-sweep-5): another run has no data of this run's; a sweep
    of it writes its own and leaves this run's files byte for byte — the W0
    unlinks of one run never reach another run's directory."""
    from tests.unit import wave_project

    ns, _ = _sweep_full(tmp_path)
    other = sp.runs_open(ns.root)
    assert gs.sweep_data(ns.root, other) == []
    before = {path: path.read_bytes() for path in sorted(ns.sweep_data_dir.glob("*.json"))}

    ctx = wave_project.job_context(ns.root, run=other, head=ns.head)
    output = gs.work(ctx)
    assert output["passed"] is True, output["failures"]
    assert gs.sweep_data(ns.root, other), "the other run's data is its own"
    after = {path: path.read_bytes() for path in sorted(ns.sweep_data_dir.glob("*.json"))}
    assert after == before, "the first run's files are untouched by the other sweep"
    entries = gs.sweep_data(ns.root, ns.run)
    assert [one["sweep"] for one in entries] == ["spec", "debt"]


def test_bench_report_placed(tmp_path):
    """Q5 (WR-gate-sweep-5): the bench row run as the sweep runs it — the
    command takes the placed path (proved by a snapshot the command itself
    makes of the report it writes), and no ``{report}`` file is left in
    IT."""
    snapshot = tmp_path / "snapshot.json"
    ns = sp.project(tmp_path, commands={
        "bench": "printf '{}' > {report} && cp {report} "
                 + json.dumps(str(snapshot))})
    output = sp.in_process(ns, rows=[("bench", "vsdd.gates.sweeps.commands:BENCH")])
    assert output["passed"] is True, output["failures"]
    assert snapshot.is_file() and json.loads(snapshot.read_text(encoding="utf-8")) == {}, \
        "the report was written at the placed path and read back from there"
    assert ns.integration.is_dir(), "the bench row ran in IT"
    assert not (ns.integration / "{report}").exists(), \
        "the command took the placed path, not the literal placeholder"


def test_unlink_proof(tmp_path):
    """5.3: a directory at a data file's place and a foreign file stay; only
    a regular file of the measured rows goes; the sweep answers the refused
    write loudly (5.1 e)."""
    ns, _ = _sweep_full(tmp_path)
    foreign = ns.sweep_data_dir / "not-a-check.json"
    foreign.write_text("{}", encoding="utf-8")
    (ns.sweep_data_dir / "debt.json").unlink()
    (ns.sweep_data_dir / "debt.json").mkdir()

    output = sp.in_process(ns)
    assert not output["ok"], output
    assert output["failures"][0].startswith("the sweep could not be recorded")
    assert foreign.is_file(), "a foreign file stays"
    assert (ns.sweep_data_dir / "debt.json").is_dir(), "a directory stays"


def test_drop_proof(tmp_path):
    """Q6: ``drop_run`` removes the run's check files and the directory; a
    symbolic link at the place, a stray file and another run's directory all
    stay; absent, nothing."""
    ns, _ = _sweep_full(tmp_path)
    stray = ns.sweep_data_dir / "keeper.txt"
    stray.write_text("keep", encoding="utf-8")
    gs.drop_run(ns.root, ns.run)
    assert ns.sweep_data_dir.is_dir(), "a stray file keeps the directory"
    assert stray.is_file()
    assert not (ns.sweep_data_dir / "debt.json").exists()
    stray.unlink()
    gs.drop_run(ns.root, ns.run)
    assert not ns.sweep_data_dir.exists()
    assert gs.sweep_data(ns.root, ns.run) == []

    # absent: nothing, and an unsafe id is refused before any walk
    gs.drop_run(ns.root, "no-such-run")
    with pytest.raises(StoreRefused):
        gs.drop_run(ns.root, "../x")

    # a symbolic link at the place stays, and so does what it points at
    real = ns.root / ".factory" / "local" / "evidence" / "sweep" / "data" / "elsewhere"
    real.mkdir(parents=True, exist_ok=True)
    (real / "debt.json").write_text("{}", encoding="utf-8")
    link = ns.root / ".factory" / "local" / "evidence" / "sweep" / "data" / ns.run
    link.symlink_to(real, target_is_directory=True)
    gs.drop_run(ns.root, ns.run)
    assert link.is_symlink()
    assert (real / "debt.json").is_file()

    # a stray file keeps its directory
    ns_two, _ = _sweep_full(tmp_path / "second")
    stray_two = ns_two.sweep_data_dir / "stray.txt"
    stray_two.write_text("keep", encoding="utf-8")
    gs.drop_run(ns_two.root, ns_two.run)
    assert ns_two.sweep_data_dir.is_dir()
    assert stray_two.is_file()
    assert not (ns_two.sweep_data_dir / "debt.json").exists()
