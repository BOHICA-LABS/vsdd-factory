"""The ``vsdd gate sweep`` command (plan gate-sweep.md 1.4, 3.1, 3.2, 3.5;
Q4): registration, the shape on every path, the refusals with their remedies,
the Q4 records and the relay through the real ``step-results`` rule."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from tests.unit import sweep_project as sp
from vsdd.cli import dispatch
from vsdd.gates import gate_sweep as gs


def _run(ns, *args, wait=120, caller="@"):
    words = ["gate", "sweep", *args]
    if wait is not None:
        words += ["--wait", str(wait)]
    # A run command carries a fresh marker per call (the fence's form F2);
    # a test that wants the refusal passes caller="".
    code, out, err = sp.run_vsdd(ns.root, *words, caller=caller)
    return code, out, err


def test_registered():
    """3.1: the command is registered with its shape, and a fresh interpreter
    finds ``measure`` registered as ``sweep``."""
    commands = dispatch.commands()
    command = commands[("gate", "sweep")]
    assert command.needs == "mounted"
    assert command.output == "gate-result"
    assert dict(command.failure) == {"gate": "sweep", "subject": "sweep"}
    py = Path(gs.__file__).resolve().parents[2]
    done = subprocess.run(
        [sys.executable, "-B", "-c",
         "import sys; sys.path.insert(0, %r);" % str(py) +
         "from vsdd.state.gate_evidence import registered_gate;"
         "print('registered' if registered_gate('sweep') is not None else 'missing')"],
        capture_output=True, text=True, timeout=120)
    assert "registered" in done.stdout, done.stderr


def test_paths(tmp_path):
    """3.2 on every path: A and B and D from the real command, E and G from
    the worker; all but A and D valid against ``gate-result``."""
    from vsdd.schema import validate
    from vsdd.state.store import _registry, schema_of

    registry, schema = _registry(), schema_of("gate-result")

    ns = sp.project(tmp_path)
    code, pending, err = _run(ns, "--run", ns.run, wait=0)
    assert code == 0, (pending, err)
    assert pending["state"] == "pending" and pending["ok"] is True
    assert set(pending) == {"ok", "state", "retry"}, "path D, the job's answer"

    ten = {"ok", "gate", "subject", "passed", "sha", "evidence", "failures",
           "error", "findings", "metrics"}
    code, answer, err = _run(ns, "--run", ns.run)
    assert code == 0 and answer["ok"] is True and answer["passed"] is True
    assert set(answer) == ten, "path E holds the ten keys"
    assert not validate(answer, schema, registry), "path E validates"

    code, answer, err = _run(ns, "--run", "no-such-run")
    assert code == 1 and answer["ok"] is False
    assert "the run cannot be used" in answer["error"]
    assert set(answer) == ten, "path B holds the ten keys"
    assert not validate(answer, schema, registry), "path B validates"

    ns_audit = sp.project(tmp_path / "audit", commands={"audit": "false"})
    code, answer, err = _run(ns_audit, "--run", ns_audit.run)
    assert code == 1 and answer["passed"] is False
    assert set(answer) == ten, "path G holds the ten keys"
    assert not validate(answer, schema, registry), "path G validates"

    code, refused, err = _run(ns, "--run", ns.run, "--only", "nosuch")
    assert code == 2, (refused, err)
    assert refused["ok"] is False
    assert "unknown check nosuch" in refused["error"]
    assert "findings" not in refused and "metrics" not in refused, "path A"


def test_default_project(tmp_path):
    """Row 1: exit 0, passed; spec and debt measured, the rest skipped; a
    record; IT not created."""
    from vsdd.state.gate_evidence import evidence_read

    ns = sp.project(tmp_path)
    handle = sp.hold_delivery_lock(ns.root)
    try:
        code, result, err = _run(ns, "--run", ns.run)
    finally:
        handle.close()
    assert code == 0, (result, err)
    assert result["ok"] is True and result["passed"] is True
    assert result["subject"] == "sweep" and result["gate"] == "sweep"
    checks, skipped = result["metrics"]["checks"], result["metrics"]["skipped"]
    assert set(checks) == {"spec", "debt"}
    from vsdd.flags import tree_checks as TC

    assert skipped["flags"] == TC.NOT_ON["off"]
    record = evidence_read(ns.root, "sweep", "sweep", result["sha"])
    assert record is not None, "the sweep records its evidence"
    assert record["passed"] is True and record["run"] == ns.run
    assert record["table"] == ["audit", "bench", "fidelity", "spec", "debt", "collect", "flags"]
    expected = ns.root / ".factory" / "local" / "evidence" / "sweep" / (
        f"sweep.{result['sha'][:12]}.json")
    assert result["evidence"] == str(expected)
    assert not (ns.root / ".worktrees" / "_integration").exists()


def test_pending_then_result(tmp_path):
    """Row 2 through ``bin/vsdd``: ``--wait 0`` answers pending; the same
    call again answers the measured result."""
    launch = (Path(gs.__file__).resolve().parents[3] / "bin" / "vsdd")
    ns = sp.project(tmp_path)
    env = dict(**__import__("os").environ)
    env.update({"HOME": str(ns.root.parent.parent), "PYTHONDONTWRITEBYTECODE": "1",
                "CLAUDE_PROJECT_DIR": str(ns.root)})
    # A run command carries a fresh marker per call (the fence's form F2):
    # the first read consumes the marker, so each call takes a new one.
    env.pop("VSDD_CALLER", None)
    env["VSDD_CALLER"] = ns.marker()
    done = subprocess.run(
        ["sh", str(launch), "-C", str(ns.root), "gate", "sweep",
         "--run", ns.run, "--wait", "0", "--json"],
        cwd=ns.root, capture_output=True, text=True, env=env, timeout=600)
    assert done.returncode == 0, done.stderr
    first = json.loads(done.stdout)
    assert first["state"] == "pending" and first["ok"] is True

    env["VSDD_CALLER"] = ns.marker()
    done = subprocess.run(
        ["sh", str(launch), "-C", str(ns.root), "gate", "sweep",
         "--run", ns.run, "--wait", "120", "--json"],
        cwd=ns.root, capture_output=True, text=True, env=env, timeout=600)
    assert done.returncode == 0, done.stderr
    second = json.loads(done.stdout)
    assert second.get("passed") is True, second
    assert second["metrics"]["run"] == ns.run


def test_measures_again(tmp_path):
    """Row 6: the same call again in the run measures again — the job's
    result is served once — and the counter the audit appends to grows."""
    counter = tmp_path / "counts.txt"
    counter.write_text("", encoding="utf-8")
    command = sp.counter_command(counter)
    ns = sp.project(tmp_path, commands={"audit": command})
    for _ in range(3):
        code, answer, err = _run(ns, "--run", ns.run, "--only", "audit")
        assert code == 0, (answer, err)
        assert answer["passed"] is True, answer["failures"]
    assert len(counter.read_text(encoding="utf-8").split()) == 3, \
        "three dispatcher calls, three measurements: no stored record is served"


def test_another_run(tmp_path):
    """Row 6: another run at the same head is a job of its own (the run is
    the job's subject), and it measures again."""
    counter = tmp_path / "counts.txt"
    counter.write_text("", encoding="utf-8")
    ns = sp.project(tmp_path, commands={"audit": sp.counter_command(counter)})
    code, pending, err = _run(ns, "--run", ns.run, "--only", "audit", wait=0)
    assert code == 0 and pending["state"] == "pending", (pending, err)
    other = sp.runs_open(ns.root)
    code, answer, err = _run(ns, "--run", other, "--only", "audit")
    assert code == 0 and answer["passed"] is True, (answer, err)
    assert answer["metrics"]["run"] == other, "run B's answer is run B's measurement"
    code, again, err = _run(ns, "--run", ns.run, "--only", "audit")
    assert code == 0 and again["metrics"]["run"] == ns.run, (again, err)
    assert len(counter.read_text(encoding="utf-8").split()) == 2


def test_only(tmp_path):
    """Row 5 and Q4 (2): an ``--only audit`` call answers and records under
    ``sweep.audit``; the full sweep's record is untouched; each remedy of
    3.5 is run."""
    from vsdd.state.gate_evidence import evidence_read

    ns = sp.project(tmp_path, commands={"audit": "true"})
    code, result, err = _run(ns, "--run", ns.run, "--only", "audit")
    assert code == 0, (result, err)
    assert result["subject"] == "sweep.audit"
    expected = ns.root / ".factory" / "local" / "evidence" / "sweep.audit" / (
        f"sweep.{result['sha'][:12]}.json")
    assert result["evidence"] == str(expected)
    record = evidence_read(ns.root, "sweep.audit", "sweep", result["sha"])
    assert record is not None and record["passed"] is True
    full = evidence_read(ns.root, "sweep", "sweep", result["sha"])
    assert full is None, "the full sweep's record is not written by --only"

    # --only flags: the row is built now; flags off, it is skipped with its
    # reason and the gate passes under the subject sweep.flags
    from vsdd.flags import tree_checks as TC

    code, result, err = _run(ns, "--run", ns.run, "--only", "flags")
    assert code == 0, (code, err)
    assert result["ok"] is True and result["passed"] is True
    assert result["subject"] == "sweep.flags"
    assert result["metrics"]["skipped"]["flags"] == TC.NOT_ON["off"]


def test_only_not_due(tmp_path):
    """Q4 (3): ``--only audit`` with the command unset measures nothing, exit
    0 with the reason, and records under ``sweep.audit``; a relayed pass of
    the whole gate is blocked, of ``sweep.audit`` passes."""
    from vsdd.state.gate_evidence import evidence_read
    from vsdd.rules.step_results import _gate_blocks

    ns = sp.project(tmp_path)
    code, result, err = _run(ns, "--run", ns.run, "--only", "audit")
    assert code == 0, (result, err)
    assert result["passed"] is True
    assert "commands.audit is not configured" in result["metrics"]["skipped"]["audit"]
    record = evidence_read(ns.root, "sweep.audit", "sweep", result["sha"])
    assert record is not None, "the not-due pass records (break: no record)"

    sha = result["sha"]
    blocked = {"gate": "sweep", "subject": "sweep", "sha": sha, "passed": True}
    assert _gate_blocks(ns.root, {"gates": [blocked]}), "the whole sweep never ran"
    keep = {"gate": "sweep", "subject": "sweep.audit", "sha": sha, "passed": True}
    assert not _gate_blocks(ns.root, {"gates": [keep]}), keep

    # the remedy, run as a person would type it: the key is set, and the
    # check measures
    from tests.unit._repo import set_keys

    set_keys(ns.root, "commands", audit="true")
    code, answer, err = _run(ns, "--run", ns.run, "--only", "audit")
    assert code == 0 and answer["passed"] is True, (answer, err)
    assert "audit" in answer["metrics"]["checks"], answer["metrics"]


def test_relayed_only(tmp_path):
    """Q4: a full sweep fails at H (the audit exits 1), ``--only spec``
    passes there; a relayed pass of ``sweep`` is blocked, of ``sweep.spec``
    passes; after a passing full sweep both pass."""
    from vsdd.rules.step_results import _gate_blocks

    ns = sp.project(tmp_path, commands={"audit": "false"})
    code, failed, err = _run(ns, "--run", ns.run)
    assert code == 1 and failed["passed"] is False
    sha = failed["sha"]
    blocked = {"gate": "sweep", "subject": "sweep", "sha": sha, "passed": True}
    assert _gate_blocks(ns.root, {"gates": [blocked]})

    code, only, err = _run(ns, "--run", ns.run, "--only", "spec")
    assert code == 0 and only["passed"] is True
    assert only["subject"] == "sweep.spec"
    keep = {"gate": "sweep", "subject": "sweep.spec", "sha": sha, "passed": True}
    assert not _gate_blocks(ns.root, {"gates": [keep]}), keep
    assert _gate_blocks(ns.root, {"gates": [blocked]}), "the sweep still failed"

    # the passing full sweep the docstring names: once it has passed, neither
    # subject blocks
    from tests.unit._repo import set_keys

    set_keys(ns.root, "commands", audit="true")
    code, passed, err = _run(ns, "--run", ns.run)
    assert code == 0 and passed["passed"] is True, (passed, err)
    passing = {"gate": "sweep", "subject": "sweep",
               "sha": passed["sha"], "passed": True}
    assert not _gate_blocks(ns.root, {"gates": [passing]}), passing
    assert not _gate_blocks(ns.root, {"gates": [dict(passing, subject="sweep.spec")]}), \
        "the --only pass stands with the sweep's"


def test_usage(tmp_path):
    """Rows 8 and 5.1 a: every caller-caused fault is exit 2 naming the key;
    each is first accepted with its cause absent."""
    ns = sp.project(tmp_path, commands={"audit": "true"})
    code, result, err = _run(ns, "--run", ns.run)
    assert code == 0, (result, err)

    code, result, err = _run(ns)  # no --run: argparse's usage
    assert code == 2
    code, result, err = _run(ns, "--run", ns.run, "--repo", "x")
    assert code == 2
    assert "--repo x: this project is not a hub" in result["error"]
    code, result, err = _run(ns, "--run", ns.run, "--only", "nosuch")
    assert code == 2
    assert result["error"] == ("unknown check nosuch; the checks of gate sweep "
                               "are " + ", ".join(gs.DESIGN_CHECKS))
    # the remedy: a check the sweep names
    code, result, err = _run(ns, "--run", ns.run, "--only", "audit")
    assert code == 0, (result, err)


def test_hub_refused(tmp_path):
    """Row 8: at a hub with no --repo and a run with no repository the sweep
    is refused, exit 2, naming the command and the members."""
    from tests.unit._repo import set_keys

    ns = sp.project(tmp_path)
    set_keys(ns.root, "project", layout="hub")
    code, result, err = _run(ns, "--run", ns.run)
    assert code == 2, (result, err)
    assert result["error"].startswith("gate sweep at a hub needs --repo <name>")
    assert result["gate"] == "sweep" and result["subject"] == "sweep"


def test_configuration_refused(tmp_path):
    """5.1 a: a ``factory.toml`` that does not load is exit 2 naming the key."""
    ns = sp.project(tmp_path)
    path = ns.root / ".factory" / "factory.toml"
    text = path.read_text(encoding="utf-8")
    path.write_text(text + "\n[commands]\ntest = 7\n", encoding="utf-8")
    code, result, err = _run(ns, "--run", ns.run)
    assert code == 2, (result, err)
    assert result["error"].startswith("the configuration could not be loaded:")
    assert "factory.toml" in result["error"], "the file and its fault are named"


def test_run_refusals(tmp_path):
    """5.1 b: a run unknown, ended, climbing, spaced or accented is path B,
    exit 1, the store's line, never a path; a good run is served first."""
    ns = sp.project(tmp_path)
    code, result, err = _run(ns, "--run", ns.run)
    assert code == 0, (result, err)
    sp.end_run(ns.root, ns.run)

    for run in ("no-such-run", ns.run, "../x", "r 1", "r-é"):
        code, result, err = _run(ns, "--run", run)
        assert code == 1, (run, result, err)
        assert result["ok"] is False
        assert result["error"].startswith(("the run cannot be used:", "no run")), \
            (run, result)


def test_no_head(tmp_path):
    """5.1 c: ``H`` unreadable — path B with the library's line; first
    accepted with the branch where it is."""
    from tests.unit._repo import set_keys

    ns = sp.project(tmp_path)
    code, result, err = _run(ns, "--run", ns.run)
    assert code == 0, (result, err)
    set_keys(ns.root, "branches", integration="no-such-branch")
    code, result, err = _run(ns, "--run", ns.run)
    assert code == 1, (result, err)
    assert result["ok"] is False
    assert result["failures"], "the library's line is the failure"


def test_printed_weight_is_the_dispatchers(tmp_path):
    """3.2 (WR-gate-sweep-C1-6): the sweep weighs its reply the way the
    dispatcher prints it — the bytes ``dispatch.main`` writes are the
    reply's own weight, the non-ASCII project path escaped and all."""
    import io

    ns = sp.project(tmp_path, commands={"audit": "true"})
    o, e = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(ns.root), "gate", "sweep", "--run", ns.run, "--wait", "120",
         "--json"],
        stdout=o, stderr=e, stdin_tty=True,
        # A run command carries a marker (the fence's form F2).
        environ={"HOME": str(ns.root.parents[1]), "PYTHONDONTWRITEBYTECODE": "1",
                 "VSDD_CALLER": ns.marker()})
    assert code == 0, (o.getvalue(), e.getvalue())
    raw = o.getvalue()
    assert "\\u00e9" in raw, "the reply carries the escaped project path"
    assert len(raw.encode("utf-8")) == gs._printed_length(json.loads(raw))
