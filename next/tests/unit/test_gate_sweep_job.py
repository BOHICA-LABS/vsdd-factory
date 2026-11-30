"""The sweep's worker (plan gate-sweep.md 3.1, 3.4, 5.1 d to j, 5.2, 5.4):
the measurement in the integration tree, the refusals, the kill points and
the size caps."""

from __future__ import annotations

import json

import pytest

from tests.unit import sweep_project as sp
from vsdd.gates import gate_sweep as gs
from vsdd.gates import treejob
from vsdd.state.store import StoreBusy, StoreRefused


def _ctx(ns, only="", **extra):
    from tests.unit import wave_project

    return wave_project.job_context(ns.root, run=ns.run, head=ns.head,
                                    only=only, **extra)


def _audit_that_writes(note: str) -> str:
    """An audit command whose output holds the tree it ran in, resolved, and
    the head it ran at."""
    return f"pwd -P && git rev-parse HEAD && echo {json.dumps(note)}"


def test_commands_pass(tmp_path):
    """Row 3: a configured audit and bench, both exiting 0 — the sweep
    passes, both ran in IT at H, and the kept output says so (with the tool's
    path spelled as the disk spells it)."""
    source = tmp_path / "bench.json"
    source.write_text("{}", encoding="utf-8")
    ns = sp.project(tmp_path, commands={"audit": _audit_that_writes("a"),
                                        "bench": f"cp {json.dumps(str(source))} {{report}}"})
    output = sp.in_process(ns)
    assert output["ok"] and output["passed"], output["failures"]
    checks = output["metrics"]["checks"]
    assert set(checks) | set(output["metrics"]["skipped"]) == {
        "audit", "bench", "fidelity", "spec", "debt", "collect", "flags"}
    integration = ns.integration.resolve()
    head = ns.head
    for name in ("audit", "bench"):
        kept = checks[name]["output"]
        assert kept, f"{name} keeps its output"
        kept_path = Path_of(kept)
        assert str(kept_path.relative_to(ns.root)).startswith(
            ".factory/local/evidence/sweep/sweep.")
        assert f".{name}.out" in kept_path.name
    text = Path_of(checks["audit"]["output"]).read_text(encoding="utf-8")
    assert str(integration) in text, "the audit ran in IT, resolved"
    assert head in text, "the audit ran at H"


def Path_of(value):
    from pathlib import Path

    return Path(value)


def test_fidelity_when_set(tmp_path):
    """P3COV-04, WB-wave-checks-2 (WR-gate-sweep-7): the sweep runs
    ``commands.fidelity`` whenever it is set — measured in IT at ``H``; an
    exit 1 fails it; unset it is skipped with the not-configured reason."""
    ns = sp.project(tmp_path, commands={"fidelity": _audit_that_writes("f")})
    output = sp.in_process(ns)
    checks, skipped = output["metrics"]["checks"], output["metrics"]["skipped"]
    assert checks["fidelity"]["passed"] is True, (checks, skipped)
    text = Path_of(checks["fidelity"]["output"]).read_text(encoding="utf-8")
    assert str(ns.integration.resolve()) in text, "fidelity ran in IT, resolved"
    assert ns.head in text, "fidelity ran at H"

    ns_fail = sp.project(tmp_path / "fail", commands={"fidelity": "exit 1"})
    output = sp.in_process(ns_fail)
    assert output["passed"] is False
    assert "fidelity: commands.fidelity failed (exit 1)" in output["failures"]


def test_failing_reported(tmp_path):
    """Row 4: the audit exits 1 — exit answer at 1, one failure and its
    finding, the others reported, its output kept, and no finding decision
    opened (D4: the triage step and the checkpoint do that, not the gate)."""
    ns = sp.project(tmp_path, commands={"audit": "false"})
    output = sp.in_process(ns)
    assert output["ok"], "path G is an answered measurement"
    assert output["passed"] is False
    assert output["failures"] == ["audit: commands.audit failed (exit 1)"]
    assert output["findings"], "the audit's failure carries its finding"
    checks = output["metrics"]["checks"]
    assert checks["audit"]["passed"] is False
    assert checks["debt"]["passed"] is True, "the others are judged"
    assert checks["spec"]["passed"] is True
    assert checks["audit"]["output"], "the audit's output is kept"
    assert not list((ns.root / ".factory").rglob("*decision*.json")), \
        "the gate opens no decision"


def test_worked_examples(tmp_path):
    """The worked examples (sentences 1, 2): the default; no specification
    file; the audit failing while the bench passes; both failing; ``--only
    audit`` with the command set and unset."""
    ns_default = sp.project(tmp_path / "dflt")
    output = sp.in_process(ns_default)
    assert output["passed"] is True, output["failures"]
    checks, skipped = output["metrics"]["checks"], output["metrics"]["skipped"]
    assert set(checks) == {"spec", "debt"}
    assert set(skipped) == {"audit", "bench", "fidelity", "collect", "flags"}
    assert skipped["flags"] == "not built yet"
    for name in ("audit", "bench", "fidelity"):
        assert "not configured" in skipped[name]
    assert "[[discover.source]]" in skipped["collect"]

    ns_plain = sp.project(tmp_path / "plain", spec=False)
    output = sp.in_process(ns_plain)
    checks, skipped = output["metrics"]["checks"], output["metrics"]["skipped"]
    assert set(checks) == {"debt"}
    assert output["passed"] is True
    assert "the project holds no specification file" in skipped["spec"]

    source = tmp_path / "b.json"
    source.write_text("{}", encoding="utf-8")
    bench_ok = f"cp {json.dumps(str(source))} {{report}}"
    ns_audit = sp.project(tmp_path / "audit", commands={"audit": "false",
                                                        "bench": bench_ok})
    output = sp.in_process(ns_audit)
    assert output["passed"] is False
    checks = output["metrics"]["checks"]
    assert checks["audit"]["passed"] is False and checks["bench"]["passed"] is True
    assert output["failures"] == ["audit: commands.audit failed (exit 1)"]
    assert len(output["findings"]) == 1

    ns_two = sp.project(tmp_path / "two", commands={"audit": "false",
                                                    "bench": "exit 2 # {report}"})
    output = sp.in_process(ns_two)
    assert output["passed"] is False
    assert len(output["failures"]) == 2
    assert output["metrics"]["checks"]["bench"]["passed"] is False

    ns_only = sp.project(tmp_path / "only", commands={"audit": "true"})
    output = sp.in_process(ns_only, only="audit")
    assert output["passed"] is True
    assert output["subject"] == "sweep.audit"
    assert set(output["metrics"]["checks"]) == {"audit"}

    ns_unset = sp.project(tmp_path / "unset")
    output = sp.in_process(ns_unset, only="audit")
    assert output["passed"] is True, "a check that is not due passes (Q4)"
    assert output["metrics"]["skipped"]["audit"] == (
        "commands.audit is not configured (set it and the check measures)")
    assert output["metrics"]["only"] == "audit"


def test_differential(tmp_path):
    """5.4 (1): the grammar over its whole domain: {unset, exit 0, 1, 2,
    127} for audit and for bench, with and without ``--only``, agrees with
    what the worker answers."""
    from tests.unit._repo import set_keys

    ns = sp.project(tmp_path)
    rows = [("audit", "vsdd.gates.sweeps.commands:AUDIT"),
            ("bench", "vsdd.gates.sweeps.commands:BENCH")]
    cases = ("", "exit 0", "exit 1", "exit 2", "exit 127")
    for audit in cases:
        for bench in cases:
            # "" is unset: every key is written, since set_keys only updates
            set_keys(ns.root, "commands",
                     audit=audit,
                     bench=(f"{bench} # {{report}}" if bench else bench))
            commands = {"audit": audit, "bench": bench}
            for only in ("", "audit", "bench"):
                output = sp.in_process(ns, rows=rows, only=only)
                _agrees_with_the_grammar(commands, only, output)


def _agrees_with_the_grammar(commands: dict, only: str, output: dict) -> None:
    """Sentences 1 to 3 of the spec's "How it measures": a check whose
    command is set is measured and passes on exit 0; a command check passes
    on its exit status alone; an unset command is skipped with the reason."""
    checks = output["metrics"]["checks"]
    skipped = output["metrics"]["skipped"]
    wanted = [only] if only else ["audit", "bench"]
    for name in wanted:
        text = commands[name]
        if not text:
            assert name in skipped and name not in checks, (name, output)
            assert "not configured" in skipped[name], (name, skipped)
            continue
        row = checks[name]
        code = int(text.split()[1])
        if code == 0:
            assert row["passed"] is True, name
        else:
            assert row["passed"] is False, name
            assert row["exit"] == code, name


def test_source_timeout(tmp_path, monkeypatch):
    """5.1 h (WR-gate-sweep-14): a source that does not finish inside the
    collect budget fails the check with the collection's line."""
    from vsdd.state import registers

    ns = sp.project(tmp_path, sources=(("slow", "sleep 30"),), spec=False)
    monkeypatch.setattr(registers, "COLLECT_BUDGET", 1)
    output = sp.in_process(ns, rows=[("collect", "vsdd.gates.sweeps.collect:COLLECT")])
    assert output["passed"] is False
    assert output["failures"] and output["failures"][0].startswith("collect: "), \
        output["failures"]


def test_output_kept_as_bytes(tmp_path):
    """5.1 j (WR-gate-sweep-14): an output that is not UTF-8 is kept as
    bytes — the sweep passes and the kept file carries the raw bytes."""
    ns = sp.project(tmp_path, commands={"audit": "printf '\\377\\376\\375'"})
    output = sp.in_process(ns)
    assert output["ok"] and output["passed"], output["failures"]
    kept = Path_of(output["metrics"]["checks"]["audit"]["output"])
    assert kept.read_bytes() == b"\xff\xfe\xfd"


def test_lock_busy(tmp_path, monkeypatch):
    """5.1 d: the delivery lock held elsewhere — the busy line, H, and the
    sweep never touches the tree."""
    from vsdd.gates import gate_wave

    ns = sp.project(tmp_path, commands={"audit": "true"})
    monkeypatch.setattr(gate_wave, "LOCK_WAIT", 1)
    handle = sp.hold_delivery_lock(ns.root)
    try:
        output = sp.in_process(ns)
        assert output["ok"] is False
        assert output["failures"][0].startswith(
            "a delivery holds .worktrees/_integration")
        assert not ns.integration.exists()
    finally:
        handle.close()


def test_not_ours(tmp_path):
    """5.1 d, 5.3: IT is a directory that is not a worktree — H with the
    proof's line; an untracked file beside it stays. The remedy, run as a
    person would type it: the directory moved out of .worktrees/, the sweep
    answers."""
    ns = sp.project(tmp_path, commands={"audit": "true"})
    integration = ns.integration
    integration.mkdir(parents=True, exist_ok=True)
    keeper = integration / "somebody.file"
    keeper.write_text("not mine\n", encoding="utf-8")
    output = sp.in_process(ns)
    assert output["ok"] is False
    assert ".worktrees/_integration is not the tool's worktree" in output["failures"][0]
    assert "moves it out of .worktrees/" in output["failures"][0]
    assert keeper.read_text(encoding="utf-8") == "not mine\n"

    moved_away = integration.with_name("_integration.moved-out")
    integration.rename(moved_away)
    output = sp.in_process(ns)
    assert output["ok"] is True and output["passed"] is True, output["failures"]
    moved_away.joinpath("somebody.file").unlink()
    moved_away.rmdir()


def test_not_ours_branch_worktree(tmp_path):
    """5.3: IT is a branch worktree with an untracked file — not the tool's,
    H with the proof's line, and the untracked file survives the sweep. The
    refusal's remedy, run as a person would type it: the worktree removed,
    the sweep answers (WR-gate-sweep-14)."""
    ns = sp.project(tmp_path, commands={"audit": "true"})
    integration = ns.integration
    integration.parent.mkdir(parents=True, exist_ok=True)
    import subprocess

    done = subprocess.run(
        ["git", "worktree", "add", str(integration), "-b", "someone-elses"],
        cwd=ns.root, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    keeper = integration / "keeps.txt"
    keeper.write_text("not mine\n", encoding="utf-8")
    output = sp.in_process(ns)
    assert output["ok"] is False
    assert ".worktrees/_integration is not the tool's worktree" in output["failures"][0]
    assert "someone-elses" in output["failures"][0]
    assert keeper.read_text(encoding="utf-8") == "not mine\n", \
        "the branch worktree's untracked file stays"

    done = subprocess.run(
        ["git", "worktree", "remove", "--force", ".worktrees/_integration"],
        cwd=ns.root, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    output = sp.in_process(ns)
    assert output["ok"] is True and output["passed"] is True, output["failures"]


def test_tree_refused(tmp_path):
    """5.1 d: git refuses the preparation — the worktree error's text, path H
    with the sha."""
    ns = sp.project(tmp_path, commands={"audit": "true"})
    from tests.unit import wave_project

    ctx = wave_project.job_context(ns.root, run=ns.run, head="0" * 40, only="")
    output = gs.work(ctx)
    assert output["ok"] is False, output
    assert output["failures"], "the worktree error's text is the failure"
    assert output["sha"] == "0" * 40


def test_bad_row(tmp_path, monkeypatch):
    """5.1 d: a row that does not load is a loud H, naming the row."""
    ns = sp.project(tmp_path)
    monkeypatch.setattr(gs, "CHECKS", gs.CHECKS + (
        ("ghost", "vsdd.gates.no_such_module:CHECK"),))
    output = sp.in_process(ns, rows=gs.CHECKS)
    assert output["ok"] is False
    assert output["failures"] == [
        "check ghost cannot be loaded: No module named "
        "'vsdd.gates.no_such_module'"]


def test_record_refused(tmp_path, monkeypatch):
    """5.1 e: the record cannot be written — H, ``the sweep could not be
    recorded``, never a half answer."""
    ns = sp.project(tmp_path)

    def refused(*args, **kw):
        raise StoreRefused("over_cap", "the record is over the cap")

    monkeypatch.setattr(gs, "evidence_write", refused)
    output = sp.in_process(ns)
    assert output["ok"] is False
    assert output["failures"][0].startswith("the sweep could not be recorded: ")


def test_spec_measures_this_run(tmp_path):
    """Plan N3 (WR-gate-sweep-1): the spec row measures with the sweep's run,
    so it answers however many cycles stand — none open, or several. The
    run's cycle, not the open cycles', is the row's."""
    from vsdd.state import cycles, requests as requests_mod

    ns = sp.project(tmp_path)
    cycles.cycle_close(ns.root, "c-1", version="1.0.0")
    output = sp.in_process(ns)
    assert output["passed"] is True, output["failures"]
    assert output["metrics"]["checks"]["spec"]["passed"] is True
    assert "no open cycle" not in " ".join(output["failures"])

    two = sp.project(tmp_path / "two")
    cr = requests_mod.request_new(two.root, title="A change", body="The body.")
    cycles.cycle_open(two.root, kind="hotfix", title="Hotfix", request=str(cr["id"]))
    output = sp.in_process(two)
    assert output["passed"] is True, output["failures"]
    assert output["metrics"]["checks"]["spec"]["passed"] is True
    assert not any("several cycles are open" in one for one in output["failures"])


def test_spec_refused(tmp_path, monkeypatch):
    """5.1 c: ``attach`` refuses the spec — B, ``the gate job cannot start``."""
    ns = sp.project(tmp_path)
    from vsdd.gates import jobs

    def refused(root, spec, *, wait, retry):
        raise ValueError("the run id is not a safe segment")

    monkeypatch.setattr(jobs, "attach", refused)
    output = gs.measure(ns.root, "", ns.run, wait=5)
    assert output["ok"] is False
    assert output["failures"] == [
        "the gate job cannot start: the run id is not a safe segment"]


def test_row_crash(tmp_path, monkeypatch):
    """5.1 f: a row that raises — the crash is the failure, the others are
    judged, and the crashed check leaves no data file."""
    from tests.unit import sweep_project

    ns = sp.project(tmp_path)

    def crash(scope, ran):
        raise RuntimeError("the module map exploded")

    monkeypatch.setattr(sweep_project, "FIXTURE_CHECK",
                        treejob.Check("audit", lambda scope: "",
                                      lambda scope: [], crash))
    rows = [("audit", "tests.unit.sweep_project:FIXTURE_CHECK")] + [
        row for row in gs.CHECKS if row[0] != "audit"]
    output = sp.in_process(ns, rows=rows)
    assert output["passed"] is False
    assert output["failures"] == [
        "check audit crashed: RuntimeError: the module map exploded"]
    assert output["metrics"]["checks"]["audit"]["passed"] is False
    assert output["metrics"]["checks"]["debt"]["passed"] is True, "the others are judged"
    entries = gs.sweep_data(ns.root, ns.run)
    assert [one["sweep"] for one in entries] == ["spec", "debt"], "no data file"


def test_invalid_finding(tmp_path, monkeypatch):
    """5.1 f: a finding that fails its schema — the unmeasured outcome, the
    check failed, no data file."""
    from tests.unit import sweep_project

    ns = sp.project(tmp_path)

    def judge(scope, ran):
        return treejob.Outcome(findings=[{"key": "not-a-finding"}])

    monkeypatch.setattr(sweep_project, "FIXTURE_CHECK",
                        treejob.Check("debt", lambda scope: "",
                                      lambda scope: [], judge))
    rows = [("debt", "tests.unit.sweep_project:FIXTURE_CHECK")] + [
        row for row in gs.CHECKS if row[0] != "debt"]
    output = sp.in_process(ns, rows=rows)
    assert output["passed"] is False
    assert output["failures"] == ["debt: returned an invalid finding"]
    assert output["findings"], "the unmeasured finding is carried"
    finding = output["findings"][0]
    assert finding["owner"] == "devops" and finding["scope"] == "system"
    entries = gs.sweep_data(ns.root, ns.run)
    assert [one["sweep"] for one in entries] == ["spec"], "no data file"


def test_fixable_row(tmp_path, monkeypatch):
    """3.4: a fixture row with findings k1, k2 and fixable [k1, ghost] gives
    [k1] and passes; the data file keeps the surviving keys."""
    from tests.unit import sweep_project

    ns = sp.project(tmp_path, commands={"audit": "true"})
    scope = _scope_of(ns)

    def judge(scope_, ran):
        made = [
            treejob.finding(scope, "audit", title="one", observed="o",
                            repro="r", clause="one"),
            treejob.finding(scope, "audit", title="two", observed="o",
                            repro="r", clause="two"),
        ]
        keys = [one["key"] for one in made]
        return treejob.Outcome(findings=made,
                               metrics={"fixable": [*keys, "ghost-key"]})

    monkeypatch.setattr(sweep_project, "FIXTURE_CHECK",
                        treejob.Check("audit", lambda scope_: "",
                                      lambda scope_: [], judge))
    rows = [("audit", "tests.unit.sweep_project:FIXTURE_CHECK")] + [
        row for row in gs.CHECKS if row[0] != "audit"]
    output = sp.in_process(ns, rows=rows)
    assert output["passed"] is True, output["failures"]
    keys = [one["key"] for one in output["findings"]]
    assert len(keys) == 2
    assert output["metrics"]["fixable"] == keys, "the ghost key is dropped"
    data = [one for one in gs.sweep_data(ns.root, ns.run) if one["sweep"] == "audit"]
    assert data and data[0]["fixable"] == keys


def _scope_of(ns):
    from vsdd.gates.treejob import Scope

    return Scope(root=ns.root, gate="sweep", subject="sweep", cycle="",
                 base=ns.head, head=ns.head, tree=ns.integration, config=None,
                 key="job0000testing00")


def test_size_caps(tmp_path, monkeypatch):
    """5.1 j: a result over RESULT_MAX is cut from the end with
    ``findings_total`` counting all; data over DATA_MAX is cut with
    ``truncated`` counting the cut."""
    from tests.unit import sweep_project

    ns = sp.project(tmp_path)
    scope = _scope_of(ns)
    filler = "x" * 2_000

    def judge(scope_, ran):
        made = [treejob.finding(scope, "debt", title=f"f{index}",
                                observed=filler, repro="r", clause=f"k{index}",
                                expected="e" * 600, suggestion="s" * 600)
                for index in range(45)]
        return treejob.Outcome(findings=made, metrics={})

    monkeypatch.setattr(sweep_project, "FIXTURE_CHECK",
                        treejob.Check("debt", lambda scope: "",
                                      lambda scope: [], judge))
    output = sp.in_process(ns, rows=[("debt", "tests.unit.sweep_project:FIXTURE_CHECK")])
    assert output["metrics"]["findings_total"] == 45
    kept_weight = sum(len(json.dumps(one, ensure_ascii=False).encode())
                      for one in output["findings"])
    assert kept_weight <= gs.RESULT_MAX
    assert len(output["findings"]) < 45, "the findings are cut from the end"

    big = "y" * 4_000

    def judge_big(scope_, ran):
        made = [treejob.finding(scope, "debt", title=f"b{index}",
                                observed=big, repro="r", clause=f"b{index}",
                                expected="e" * 600, suggestion="s" * 600)
                for index in range(200)]
        return treejob.Outcome(findings=made, metrics={})

    monkeypatch.setattr(sweep_project, "FIXTURE_CHECK",
                        treejob.Check("debt", lambda scope: "",
                                      lambda scope: [], judge_big))
    output = sp.in_process(ns, rows=[("debt", "tests.unit.sweep_project:FIXTURE_CHECK")])
    record = json.loads((ns.sweep_data_dir / "debt.json").read_text(encoding="utf-8"))
    weight = len(json.dumps(record, separators=(",", ":"),
                            ensure_ascii=False).encode("utf-8"))
    assert weight <= gs.DATA_MAX
    assert record["truncated"] == output["metrics"]["findings_total"] - len(record["findings"])
    assert record["truncated"] > 0


def test_size_caps_printed_reply(tmp_path, monkeypatch):
    """5.1 j (WR-gate-sweep-2): the reply weighed as the dispatcher prints it
    — every non-ASCII character escaped, the failure lines and metrics
    aboard — stays within RESULT_MAX, with ``findings_total`` counting all."""
    from tests.unit import sweep_project

    ns = sp.project(tmp_path)
    scope = _scope_of(ns)
    filler = "ü" * 1_500  # one character becomes six bytes in the printed reply

    def judge(scope_, ran):
        made = [treejob.finding(scope, "debt", title=f"f{index}", observed=filler,
                                repro="r", clause=f"k{index}") for index in range(40)]
        lines = [f"line {index}: {'x' * 400}" for index in range(25)]
        return treejob.Outcome(failures=lines, findings=made, metrics={})

    monkeypatch.setattr(sweep_project, "FIXTURE_CHECK",
                        treejob.Check("debt", lambda scope_: "",
                                      lambda scope_: [], judge))
    output = sp.in_process(ns, rows=[("debt", "tests.unit.sweep_project:FIXTURE_CHECK")])
    printed = len(json.dumps(output).encode("utf-8")) + 1  # _json_line's newline
    assert printed <= gs.RESULT_MAX, printed
    assert output["metrics"]["findings_total"] == 40
    assert len(output["findings"]) < 40, "the findings are cut from the end"


def test_long_failures_fit_the_record(tmp_path, monkeypatch):
    """5.1 e (WR-gate-sweep-3): capped failure lines that would push the
    record past the evidence cap are fitted — cut from the end, ``and <n>
    more`` — and the sweep still records; path G is answered."""
    from tests.unit import sweep_project
    from vsdd.state.gate_evidence import evidence_read

    ns = sp.project(tmp_path)
    line = "öhnlich " * 50  # 400 characters, non-ASCII

    def judge(scope_, ran):
        lines = [f"{line}{index}" for index in range(25)]
        return treejob.Outcome(failures=lines, metrics={})

    monkeypatch.setattr(sweep_project, "FIXTURE_CHECK",
                        treejob.Check("debt", lambda scope_: "",
                                      lambda scope_: [], judge))
    output = sp.in_process(ns, rows=[("debt", "tests.unit.sweep_project:FIXTURE_CHECK")])
    assert output["ok"] is True and output["passed"] is False, "path G"
    record = evidence_read(ns.root, "sweep", "sweep", ns.head)
    assert record is not None, "the record is written, not thrown away"
    assert len(record["failed"]) < 25
    assert record["failed"][-1].endswith("more"), record["failed"][-1]


def test_recording_errors_are_loud(tmp_path, monkeypatch):
    """5.1 e (WR-gate-sweep-9): an OSError at W0 and at W4, and a busy
    ``flush.lock`` at the record write, answer H — ``the sweep could not be
    recorded`` — each patched at its own seam."""
    from pathlib import Path

    ns = sp.project(tmp_path)
    record = (ns.sweep_data_dir / "debt.json")
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text("{}", encoding="utf-8")

    real_unlink = Path.unlink

    def busy_unlink(self, *args, **kwargs):
        if self.name == "debt.json" and self.parent == ns.sweep_data_dir:
            raise OSError("the stale file cannot go")
        return real_unlink(self, *args, **kwargs)

    monkeypatch.setattr(Path, "unlink", busy_unlink)
    output = sp.in_process(ns)
    monkeypatch.undo()
    assert output["ok"] is False, output
    assert output["failures"][0].startswith("the sweep could not be recorded: ")

    ns_keep = sp.project(tmp_path / "keep", commands={"audit": "echo output"})
    monkeypatch.setattr(gs, "write_via_tmp",
                        lambda *args, **kwargs: (_ for _ in ()).throw(OSError("disk gone")))
    output = sp.in_process(ns_keep)
    monkeypatch.undo()
    assert output["ok"] is False, output
    assert output["failures"][0].startswith("the sweep could not be recorded: ")

    ns_busy = sp.project(tmp_path / "busy")

    def busy(*args, **kwargs):
        raise StoreBusy("busy", "flush.lock was not had in time")

    monkeypatch.setattr(gs, "evidence_write", busy)
    output = sp.in_process(ns_busy)
    assert output["ok"] is False, output
    assert output["failures"][0].startswith("the sweep could not be recorded: ")


def test_kill_before_record(tmp_path, monkeypatch):
    """5.2: a kill between the data files and the record — the next call
    measures again and the record follows; the data files left behind are
    whole."""
    ns = sp.project(tmp_path)
    points = {"hit": False}

    def point(mark):
        if mark == "data":
            points["hit"] = True
            raise KeyboardInterrupt("killed before the record")

    monkeypatch.setattr(gs, "_point", point)
    with pytest.raises(KeyboardInterrupt):
        sp.in_process(ns)
    assert points["hit"]
    kept = gs.sweep_data(ns.root, ns.run)
    for one in kept:  # whole files, each with its run and sha
        assert one["run"] == ns.run and one["sha"] == ns.head
    record = (ns.root / ".factory" / "local" / "evidence" / "sweep"
              / f"sweep.{ns.head[:12]}.json")
    assert not record.exists(), "the record follows the data, never precedes it"

    monkeypatch.setattr(gs, "_point", lambda mark: None)
    output = sp.in_process(ns)
    assert output["passed"] is True, output["failures"]
    record = (ns.root / ".factory" / "local" / "evidence" / "sweep"
              / f"sweep.{ns.head[:12]}.json")
    assert record.is_file()
    second = [one for one in gs.sweep_data(ns.root, ns.run)]
    assert second, "the data files are there again"


def test_kill_after_record(tmp_path, monkeypatch):
    """5.2: a kill between the record and the result — the next call measures
    again and replaces the record."""
    ns = sp.project(tmp_path)
    points = {"hit": False}

    def point(mark):
        if mark == "recorded":
            points["hit"] = True
            raise KeyboardInterrupt("killed after the record")

    monkeypatch.setattr(gs, "_point", point)
    with pytest.raises(KeyboardInterrupt):
        sp.in_process(ns)
    assert points["hit"]
    record = (ns.root / ".factory" / "local" / "evidence" / "sweep"
              / f"sweep.{ns.head[:12]}.json")
    assert record.is_file(), "the record stands"
    seq = json.loads(record.read_text(encoding="utf-8"))["seq"]

    monkeypatch.setattr(gs, "_point", lambda mark: None)
    output = sp.in_process(ns)
    assert output["passed"] is True, output["failures"]
    written = json.loads(record.read_text(encoding="utf-8"))
    assert written["seq"] == seq + 1, "the record is replaced by the next sweep"
    assert written["passed"] is True


def test_limit_shape(tmp_path, monkeypatch):
    """5.1 e: a job that went past its run-time limit — the job layer's line
    answered as H, the gate shape, exit 1."""
    from vsdd.gates import jobs

    ns = sp.project(tmp_path)

    def limited(root, spec, *, wait, retry):
        return jobs.Outcome(False, {"ok": False,
                                    "error": "the job went past its limit of 3,600s"})

    monkeypatch.setattr(jobs, "attach", limited)
    output = gs.measure(ns.root, "", ns.run, wait=5)
    assert output["ok"] is False
    assert output["passed"] is False
    assert output["failures"] == ["the job went past its limit of 3,600s"]
    assert output["error"] == output["failures"][0]


_MORE = "and \\d+ more"


def test_due_crash_is_a_measured_failure(tmp_path, monkeypatch):
    """5.1 f (WR-gate-sweep-C1-1): a tree row whose ``due`` raises is a
    measured crash, not a job crash — the sweep answers ``check <name>
    crashed``, the others are judged and the record is written."""
    from tests.unit import sweep_project
    from vsdd.state.gate_evidence import evidence_read

    ns = sp.project(tmp_path)

    def due_broke(scope):
        raise RuntimeError("due broke")

    monkeypatch.setattr(sweep_project, "FIXTURE_CHECK",
                        treejob.Check("audit", due_broke, lambda scope: [],
                                      lambda scope, ran: treejob.Outcome()))
    rows = [("audit", "tests.unit.sweep_project:FIXTURE_CHECK"),
            ("debt", "vsdd.gates.sweeps.debt:DEBT")]
    output = sp.in_process(ns, rows=rows)
    assert output["ok"] is True, output
    assert output["passed"] is False
    assert output["failures"] == ["check audit crashed: RuntimeError: due broke"]
    assert output["metrics"]["checks"]["debt"]["passed"] is True, "the others judged"
    record = evidence_read(ns.root, "sweep", "sweep", ns.head)
    assert record is not None, "the record is written"


def test_failed_count_counts_the_hidden(tmp_path, monkeypatch):
    """5.1 e (WR-gate-sweep-C1-2): the record's ``and <n> more`` counts every
    line the record does not show — the lines the cut popped and the lines a
    cap had cut before — so 25 lines in, the lines shown plus ``n`` are 25."""
    import re

    from tests.unit import sweep_project
    from vsdd.state.gate_evidence import evidence_read

    ns = sp.project(tmp_path)
    line = "öhnlich " * 50  # 400 characters, non-ASCII

    def judge(scope_, ran):
        lines = [f"{line}{index}" for index in range(25)]
        return treejob.Outcome(failures=lines, metrics={})

    monkeypatch.setattr(sweep_project, "FIXTURE_CHECK",
                        treejob.Check("debt", lambda scope_: "",
                                      lambda scope_: [], judge))
    output = sp.in_process(ns, rows=[("debt", "tests.unit.sweep_project:FIXTURE_CHECK")])
    assert output["ok"] is True, output
    record = evidence_read(ns.root, "sweep", "sweep", ns.head)
    shown = record["failed"]
    assert len(shown) < 25, "the record is fitted"
    assert re.fullmatch(_MORE, shown[-1]), shown[-1]
    assert len(shown) - 1 + int(shown[-1][4:-5]) == 25, shown[-1]


def test_failures_capped_once(tmp_path, monkeypatch):
    """Sentence 6 (WR-gate-sweep-C1-3): the reply's failures are capped once
    — 25 lines answer 19 lines and ``and 6 more``, never a second cap taken
    to the capped list."""
    from tests.unit import sweep_project

    ns = sp.project(tmp_path)
    line = "x" * 100  # short: the record fits, the reply is far under its cap

    def judge(scope_, ran):
        lines = [f"{line}{index}" for index in range(25)]
        return treejob.Outcome(failures=lines, metrics={})

    monkeypatch.setattr(sweep_project, "FIXTURE_CHECK",
                        treejob.Check("debt", lambda scope_: "",
                                      lambda scope_: [], judge))
    output = sp.in_process(ns, rows=[("debt", "tests.unit.sweep_project:FIXTURE_CHECK")])
    assert output["failures"] == [*(f"{line}{index}" for index in range(19)),
                                  "and 6 more"]


def test_reply_trims_its_failure_lines(tmp_path, monkeypatch):
    """Sentence 6 (WR-gate-sweep-C1-4): non-ASCII failure lines print six
    bytes a character — findings down to one and the reply still over
    RESULT_MAX, the failure lines are cut from the end, one ``and <n> more``
    line counting what went, and the record stands as the sweep wrote it."""
    import re

    from tests.unit import sweep_project
    from vsdd.state.gate_evidence import evidence_read

    ns = sp.project(tmp_path)
    line = "ü" * 400
    filler = "ü" * 100

    def judge(scope_, ran):
        lines = [f"{line}{index}" for index in range(25)]
        made = [treejob.finding(scope_, "debt", title=f"f{index}", observed=filler,
                                repro="r", clause=f"k{index}") for index in range(5)]
        return treejob.Outcome(failures=lines, findings=made, metrics={})

    monkeypatch.setattr(sweep_project, "FIXTURE_CHECK",
                        treejob.Check("debt", lambda scope_: "",
                                      lambda scope_: [], judge))
    output = sp.in_process(ns, rows=[("debt", "tests.unit.sweep_project:FIXTURE_CHECK")])
    assert gs._printed_length(output) <= gs.RESULT_MAX, gs._printed_length(output)
    assert output["error"] == output["failures"][0]
    mark = output["failures"][-1]
    assert re.fullmatch(_MORE, mark), mark
    real = [one for one in output["failures"] if not re.fullmatch(_MORE, one)]
    assert len(real) + int(mark[4:-5]) == 25, (len(real), mark)
    record = evidence_read(ns.root, "sweep", "sweep", ns.head)
    rmark = record["failed"][-1]
    rreal = [one for one in record["failed"] if not re.fullmatch(_MORE, one)]
    assert len(rreal) + int(rmark[4:-5]) == 25, "the record keeps its own count"


# --------------------------------------------------------------------------
# The shared home in gatelib (GR-5, WR-gate-sweep-8): the context manager
# proves what the wave gate's sequence proves, on the same projects.


def _not_ours(root, shape: str):
    """The integration path put into the shape named, on a fresh project."""
    import subprocess

    integration = root / ".worktrees" / "_integration"
    integration.parent.mkdir(parents=True, exist_ok=True)
    if shape == "plain directory":
        integration.mkdir()
        (integration / "somebody.file").write_text("not mine\n", encoding="utf-8")
    elif shape == "branch worktree":
        done = subprocess.run(
            ["git", "worktree", "add", str(integration), "-b", "someone-elses"],
            cwd=root, capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
    elif shape == "unregistered .git":
        integration.mkdir()
        (integration / ".git").write_text("gitdir: nowhere\n", encoding="utf-8")
    else:
        raise AssertionError(shape)
    return integration


def _wave_ctx(ns):
    """A wave job context over the sample project, for the refusal paths."""
    from tests.unit import wave_project

    return wave_project.job_context(ns.root, wave="w", cycle="", run=ns.run,
                                    head=ns.head, base=ns.head, branch="",
                                    moved=[])


@pytest.mark.parametrize("shape", ["plain directory", "branch worktree",
                                   "unregistered .git", "git list refused"])
def test_cm_refusal_matches_the_proof(tmp_path, monkeypatch, shape):
    """WR-gate-sweep-8 (3): the context manager refuses where
    ``gate_wave.integration_is_ours`` refuses, in the wave gate's words —
    the same line the wave gate answers on the same project."""
    from vsdd.gates import gate_wave, gatelib
    from vsdd.state import store

    ns = sp.project(tmp_path, commands={"audit": "true"})
    if shape == "git list refused":
        _not_ours(ns.root, "unregistered .git")

        def deaf(*args, **kwargs):
            raise StoreRefused("refused", "git is not available")

        monkeypatch.setattr(store, "git", deaf)
    else:
        _not_ours(ns.root, shape)
    own, what = gate_wave.integration_is_ours(ns.root)
    assert own is False
    with gatelib.integration_under_lock(ns.root, ns.head, wait=5) as (_tree, refused):
        cm_refused = refused
    assert cm_refused == ".worktrees/_integration is not the tool's worktree (" + what + ")"
    output = gate_wave.work(_wave_ctx(ns))
    assert output["ok"] is False
    assert output["failures"][0] == cm_refused, "the wave gate answers the same words"


def test_cm_busy_matches_the_wave_answer(tmp_path):
    """WR-gate-sweep-8 (3): a held delivery lock — the context manager's busy
    line is the wave gate's answer under the same held lock."""
    import time as _time

    from vsdd.gates import gate_wave, gatelib

    ns = sp.project(tmp_path, commands={"audit": "true"})
    handle = sp.hold_delivery_lock(ns.root)
    try:
        with gatelib.integration_under_lock(ns.root, ns.head, wait=1) as (_tree, refused):
            cm_refused = refused
        assert cm_refused.startswith("a delivery holds .worktrees/_integration")
        ctx = _wave_ctx(ns)
        ctx._deadline = _time.monotonic() + 1.0  # do not wait: refuse
        output = gate_wave.work(ctx)
    finally:
        handle.close()
    assert output["ok"] is False
    assert output["failures"][0] == cm_refused, "the wave gate answers the same words"


def test_cm_yields_the_worktree_error(tmp_path):
    """WR-gate-sweep-8 (1): git refuses the preparation — the context
    manager yields the worktree error's text, it does not raise it."""
    from vsdd.gates import gatelib
    from vsdd.state import worktrees as ws

    ns = sp.project(tmp_path, commands={"audit": "true"})
    with gatelib.integration_under_lock(ns.root, "0" * 40, wait=5) as (_tree, refused):
        yielded = refused
    with pytest.raises(ws.WorktreeError) as err:
        ws.set_integration(ns.root, "0" * 40)
    assert yielded == str(err.value), "the yielded text is the error's"


def test_cm_prepares_the_tree(tmp_path):
    """WR-gate-sweep-8: no refusal on a project that is ours — the tree
    stands at the head when the body runs."""
    import subprocess

    from vsdd.gates import gatelib

    ns = sp.project(tmp_path, commands={"audit": "true"})
    with gatelib.integration_under_lock(ns.root, ns.head, wait=5) as (tree, refused):
        assert refused == ""
        assert tree == ns.integration
        assert (ns.integration / ".git").exists()
        done = subprocess.run(["git", "rev-parse", "HEAD"], cwd=tree,
                              capture_output=True, text=True)
        assert done.stdout.strip() == ns.head
