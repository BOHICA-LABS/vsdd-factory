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
    from vsdd.flags import tree_checks as TC

    assert skipped["flags"] == TC.NOT_ON["off"]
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
    on its exit status alone; an unset command is skipped with the reason.
    With ``--only``, exactly that check is named — measured or skipped — and
    no other (WR-gate-sweep-14)."""
    checks = output["metrics"]["checks"]
    skipped = output["metrics"]["skipped"]
    wanted = [only] if only else ["audit", "bench"]
    if only:
        assert set(checks) | set(skipped) == {only}, (sorted(checks), sorted(skipped))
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


def test_cut_weight_generated():
    """WR-gate-sweep-C1-2, WR-gate-sweep-C2-1: one cutter serves both
    callers — the record's ``failed`` lines through ``_fit_failed`` and the
    reply's failure lines through ``_cut_reply`` — and a reference cutter
    written from the ruling's sentence holds both to the letter, a
    differential over generated sets of lines: ASCII, non-ASCII, mixed short
    and long, one-character multi-byte lines, a real failure line that reads
    ``and then some more``, an earlier cap's count line at the end and one
    in the middle, totals far above the lines, limits below the floor, and
    the shapes the two findings measured; seeded, and the case prints on
    failure. The ruled rule: try ``k`` from the number of real lines down to
    one, the first ``k - 1`` whole and the ``k``-th cut to every length from
    whole to one character, a line the count-reader reads tried whole only;
    a whole line counts its reading, a cut one counts one; the count line is
    added only when something is hidden; the first candidate within the
    limit wins; none fits, the ruled floor — and where even one character
    and the count line cannot fit, the result says so."""
    import random

    rng = random.Random(20261130)
    audit_line = "audit: commands.audit failed (exit 1)"

    # -- the reference, from the ruling's sentence -------------------------
    def ref_count(line):
        text = str(line)
        if text.startswith("and ") and text.endswith(" more"):
            digits = text[4:-5]
            if digits and not set(digits) - set("0123456789"):
                return int(digits)  # ASCII decimal only: the reader's rule
        return None

    def ref_more(line):
        count = ref_count(line)
        return count if count is not None else 1

    def reference_cut(lines, total, limit, weigh):
        shown = [str(one) for one in lines]
        if weigh(shown) <= limit:
            return shown
        real = shown[:-1] if shown and ref_count(shown[-1]) is not None else shown
        for k in range(len(real), 0, -1):
            prefix, line = real[:k - 1], real[k - 1]
            indivisible = ref_count(line) is not None
            kept = sum(ref_more(one) for one in prefix) + (
                ref_more(line) if indivisible else 1)
            tail = [f"and {total - kept} more"] if total - kept > 0 else []
            if indivisible:  # tried whole only, never shortened
                if weigh(prefix + [line] + tail) <= limit:
                    return prefix + [line] + tail
                continue
            for cut in range(len(line), 0, -1):  # whole down to one character
                if weigh(prefix + [line[:cut]] + tail) <= limit:
                    return prefix + [line[:cut]] + tail
        if not real:
            return [f"and {total} more"]
        floor_first = next((one for one in real if ref_count(one) is None), None)
        if floor_first is not None:
            candidate = [floor_first[:1]]
            if total - 1 > 0:
                candidate.append(f"and {total - 1} more")
        else:
            candidate = [f"and {total} more"]
        if weigh(candidate) <= limit:
            return candidate
        return None

    # -- the record caller --------------------------------------------------
    def record_of(lines):
        record = {"gate": "sweep", "subject": "sweep", "sha": "a" * 40,
                  "passed": False, "run": "r-maintain-1", "table": ["audit", "debt"]}
        record["failed"] = [str(one) for one in lines]
        return record

    def record_weight(record, lines):
        probe = dict(record)
        probe["failed"] = list(lines)
        return len(json.dumps(probe, separators=(",", ":"),
                              ensure_ascii=False).encode("utf-8"))

    def record_case(name, lines, total, limit):
        record = record_of(lines)
        weigh = lambda ls: record_weight(record, ls)  # noqa: E731
        ref = reference_cut(lines, total, limit, weigh)
        shown = gs._fit_failed(record, limit, total=total)
        assert shown == ref, (name, "the cutter left the ruling", shown, ref,
                              lines, total, limit)
        if shown is None:  # both say so: not a fitting case
            return
        told = sum(ref_more(one) for one in shown)  # a count line tells its n
        assert told == total, (name, shown, total)
        assert all(shown), (name, "no line shortened to nothing", shown)
        none_left = len(lines) == 1 and ref_count(lines[0]) is not None
        if none_left:  # nothing to show: the honest count line, over on purpose
            assert shown == [f"and {total} more"], (name, shown, total)
        elif ref is not None:  # None: the result says so instead of fitting
            assert record_weight(record, shown) <= limit, \
                (name, record_weight(record, shown), limit, shown)

    def unicode_pad():
        return "ü" * rng.randint(250, 350)

    # WR-gate-sweep-C1-2 measured: eleven lines with the sixth 'y', the limit
    # at six lines' weight — the wrong count showed ten of eleven.
    eleven = [f"aaaaay{index:03d}" + "y" * rng.randint(20, 90) for index in range(11)]
    record_case("eleven-y-six-lines", eleven, 11,
                record_weight(record_of(eleven), eleven[:6]))
    # WR-gate-sweep-C1-2 measured: twelve lines of 311 'ü' around the audit
    # line, at the real record limit of 7,744 bytes.
    umlaut = [audit_line] + ["ü" * 311 + str(index) for index in range(24)]
    record_case("umlaut-311-at-7744", umlaut, 25, 7_744)
    # short ASCII lines that fit: nothing hidden, nothing cut
    short = [f"warn: check {index} drifted ({rng.randint(1, 99)} rows)"
             for index in range(9)]
    record_case("ascii-short-fits", short, 9, 7_744)
    # an earlier cap's count line at the end, re-cut harder
    precap = [unicode_pad() + str(index) for index in range(19)] + ["and 6 more"]
    for tight in (900, 1_200, 2_000, 3_000):
        record_case(f"precap-19-plus-6-at-{tight}", precap, 25, tight)
    # a real line that reads 'and then some more', middle and last
    record_case("reads-like-a-count-middle",
                ["e" * 120, "and then some more", "e" * 120], 3, 500)
    record_case("reads-like-a-count-last",
                ["and then some more", "e" * 120, "e" * 120], 3, 500)
    # a real line that a sloppy reader would count: superscript, circled and
    # Arabic-Indic digits are characters, not a count (fix-gate-sweep-C1-2)
    record_case("reads-like-count-superscript",
                ["e" * 300, "and ² more", "e" * 300], 3, 500)
    record_case("reads-like-count-circled",
                ["and ③ more", "f" * 300, "g" * 300], 3, 500)
    record_case("reads-like-count-arabic",
                ["h" * 300, "i" * 300, "and ١ ٢ more", "j" * 300], 4, 700)
    # an earlier cap's count line in the middle: kept whole it counts its n,
    # the floor never shortens one (fix-gate-sweep-C1-1)
    record_case("count-line-mid-list",
                ["x" * 50, "and 5 more", "y" * 50], 8,
                record_weight(record_of(["x" * 50, "and 5 more", "y" * 50]),
                              ["x" * 50, "and 5 more", "and 2 more"]))
    record_case("count-line-as-k-th", ["x" * 100, "and 5 more", "y" * 100,
                                       "z" * 100], 8, 900)
    # the none-left return: a single earlier cap's count line, nothing to show
    single = ["and 6 more"]
    record_case("none-left-single-count", single, 25,
                record_weight(record_of(single), single) - 1)
    # limits below the floor: the result says so (None), it does not lie
    lone = ["x" * 400]
    record_case("below-the-floor-none", lone, 7,
                record_weight(record_of(lone), ["x", "and 6 more"]) - 1)
    # the floor skips a first line the count-reader reads, never shortens it
    record_case("floor-skips-count-first", ["and 0 more", "x" * 400], 1,
                record_weight(record_of(["and 0 more", "x" * 400]), ["x"]))
    record_case("floor-skips-count-first-two", ["and 22 more", "ü" * 400], 23,
                record_weight(record_of(["and 22 more", "ü" * 400]),
                              ["a", "and 22 more"]))
    # the first line itself must be cut, and cut to more than one character
    record_case("first-line-cut", ["x" * 1000] * 7, 7,
                record_weight(record_of(["x" * 1000] * 7), ["x" * 400, "and 6 more"]))
    # one-character multi-byte lines, whole or cut to themselves
    record_case("multi-byte-one-char", ["ü", "ß", "ÿ", "œ", "🙂"], 5,
                record_weight(record_of(["ü", "ß", "ÿ", "œ", "🙂"]),
                              ["ü", "ß", "and 3 more"]))
    # totals far above the lines given
    record_case("total-far-above", ["x" * 300] * 8, 4_021,
                record_weight(record_of(["x" * 300] * 8),
                              ["x" * 300, "x" * 300, "and 4019 more"]))
    # mixed short and long, ASCII and not, limits walked around the boundary
    mixed = [unicode_pad() if index % 2 else f"drift {index}: " + "x" * rng.randint(4, 400)
             for index in range(21)]
    base_weight = record_weight(record_of(mixed), mixed)
    for delta in (-40, -8, 0, 8, 40):
        record_case(f"mixed-at-{base_weight + delta}", mixed, 21, base_weight + delta)
    # drawn ASCII and non-ASCII sets, limits at a walking distance in
    for draw in range(6):
        drawn = [unicode_pad() if rng.random() < 0.5
                 else f"warn {index}: " + "x" * rng.randint(10, 300)
                 for index in range(rng.randint(8, 26))]
        weight = record_weight(record_of(drawn), drawn)
        record_case(f"drawn-{draw}-tight", drawn, len(drawn),
                    weight - rng.randint(1, 300))
        record_case(f"drawn-{draw}-loose", drawn, len(drawn), weight + 500)
    # drawn sets with a count line inside, at walking distances
    for draw in range(3):
        drawn = [unicode_pad() if index % 3 else f"and {rng.randint(0, 9)} more"
                 for index in range(rng.randint(5, 14))]
        drawn[-1] = "w" * rng.randint(60, 200)  # a real line: nothing peels
        weight = record_weight(record_of(drawn), drawn)
        total = sum(ref_more(one) for one in drawn) + rng.choice([0, 7, 900])
        record_case(f"drawn-counts-inside-{draw}", drawn, total,
                    weight - rng.randint(1, 200))

    # -- the reply caller ---------------------------------------------------
    def reply_of(lines, observed, findings=1):
        made = [{"key": f"k{index}", "title": f"t{index}", "observed": "ü" * observed}
                for index in range(findings)]
        return {"ok": True, "gate": "sweep", "subject": "sweep", "passed": False,
                "sha": "a" * 40, "evidence": "evidence", "failures": list(lines),
                "error": lines[0] if lines else "",
                "findings": made, "metrics": {"findings_total": 26}}

    def reply_case(name, lines, observed, findings=1):
        answer = reply_of(lines, observed, findings)
        total = sum(ref_more(one) for one in lines)
        # the ruled weigh: the reply as it stands when the lines are cut, the
        # findings already down to one — the pop ran before the cutter did
        base = reply_of(lines, observed, findings)
        base["findings"] = base["findings"][:1]
        weigh = lambda ls: gs._printed_length(dict(base, failures=list(ls)))  # noqa
        ref = reference_cut(lines, total, gs.RESULT_MAX, weigh)
        gs._cut_reply(answer)
        shown = answer["failures"]
        if ref is None:  # the result says so: the reply keeps its lines
            assert shown == [str(one) for one in lines], \
                (name, "the reply keeps its lines", shown)
            return
        assert shown == ref, (name, "the cutter left the ruling", shown, ref,
                              lines, observed)
        told = sum(ref_more(one) for one in shown)  # a count line tells its n
        assert told == total, (name, shown, total)
        assert all(shown), (name, "no line shortened to nothing", shown)
        none_left = len(lines) == 1 and ref_count(lines[0]) is not None
        if not none_left:  # the none-left count line may say so over the cap
            assert gs._printed_length(answer) <= gs.RESULT_MAX, \
                (name, gs._printed_length(answer), gs.RESULT_MAX)
            # the first line is whole unless it alone was cut, k = 1
            assert shown[0] == lines[0] or len(shown) == 2, \
                (name, "the first line stays")

    def reply_case_uncut(name, lines, observed, findings=1):
        """A reply whose failures stay untouched: the guard, or the None."""
        answer = reply_of(lines, observed, findings)
        before = [str(one) for one in lines]
        gs._cut_reply(answer)
        assert answer["failures"] == before, (name, answer["failures"])

    precut_reply = ["and then some more"] + ["e" * 380 for _ in range(19)] + ["and 6 more"]
    reply_case("reply-umlaut", ["ü" * 400 + str(index) for index in range(25)], 5_500)
    reply_case("reply-precut-deep", precut_reply, 7_000)
    reply_case("reply-ascii-long", [f"warn: {'x' * 400}{index}" for index in range(25)],
               5_000)
    # WR-gate-sweep-C2-1 measured: two findings, the first 47,100 escaped
    # bytes; the first failure line itself must be cut, 'and 4 more' telling
    reply_case("reply-first-line-cut",
               ["audit: " + "x" * 393, "bench: " + "x" * 393, "and 3 more"],
               7_850, findings=2)
    # WR-gate-sweep-C2-1: 'and then some more' among the lines cut, one line
    reply_case("reply-then-some-cut",
               ["x" * 600, "y" * 600, "z" * 600, "and then some more", "w" * 600],
               7_800)
    # below the reply's floor: the reply keeps its lines, first line whole
    reply_case("reply-below-the-floor", ["ü" * 100], 8_100)
    # a single earlier cap's count line: the honest count line replaces it
    reply_case("reply-none-left", ["and 6 more"], 8_100)
    # a passing reply with no failure lines: the guard keeps them empty
    reply_case_uncut("reply-no-failures-oversize", [], 8_100, findings=2)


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
