"""T1 and T26 (plan widen/wave-2/gate-plan.md 7): the relayed shapes on
every path of the four commands, the refusal rows of 5.1, the registered
functions' P5 shape, the finding cap — and each remedy message, then its
remedy working."""

import io
import json

import pytest
from pathlib import Path


from tests.unit import gate_plan_project as gp
from tests.unit import story_ready
from vsdd.cli import dispatch
from vsdd.gates import gate_plan, gate_spec
from vsdd.gates import planlib as PL
from vsdd.schema import validate
from vsdd.state.store import StoreRefused, _registry, schema_of


def _run(root, *args, env=None):
    # A run command carries a fresh marker per call (the fence's form F2).
    environ = dict(env or _home(root))
    environ.setdefault("VSDD_CALLER", story_ready.write_caller(root))
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(root), *args, "--json"],
                         stdout=out, stderr=err, stdin_tty=True,
                         environ=environ)
    return code, (json.loads(out.getvalue()) if out.getvalue() else {}), err.getvalue()


def _home(root):
    return {"HOME": str(Path(root).parent)}


def test_t1_shapes_against_the_schemas(tmp_path):
    """T1: every path of 3.2 to 3.5 answers an object valid against its
    schema — the pass, the measured failure, the refusal, and the usage
    error's relay."""
    root = gp.project(tmp_path / "shapes")
    registry = _registry()
    for name, schema in (("gate-result", schema_of("gate-result")),
                         ("route-data", schema_of("route-data"))):
        assert schema, name
    code, result, err = _run(root, "gate", "spec")
    assert code == 0, err
    assert not validate(result, schema_of("gate-result"), registry)
    code, result, err = _run(root, "gate", "plan")
    assert code == 0, err
    assert not validate(result, schema_of("gate-result"), registry)
    code, result, err = _run(root, "gate", "spec", "--only", "wat")
    assert code == 2
    assert result.get("ok") is False  # the relay object, even for exit 2
    run = gp.feature_run(root, "standard", amendment=True)
    with gp.surveys_installed():
        code, result, err = _run(root, "feature", "route", "--run", run,
                                 "--delta-file", str(gp.delta_file(root)))
    assert code == 0, err
    assert not validate(result, schema_of("route-data"), registry)
    # a refused path keeps the shape and drops nothing (T1's break drops
    # ``findings`` on a refused path), names its gate and subject, and
    # validates against the schema (WR-gate-plan-7, WR-gate-plan-17)
    code, result, err = _run(root, "feature", "route", "--run", "r-nope",
                             "--delta-file", str(gp.delta_file(root)))
    assert code == 1
    assert "ok" in result and "failures" in result and "route" in result
    assert result["findings"] == [] and "findings_total" in result["metrics"]
    assert not validate(result, schema_of("route-data"), registry)
    assert result["gate"] == "route"
    # the run is unknown, so the subject cannot be its cycle: the caller's
    # subject echoes
    assert result["subject"] == ""
    assert result["error"], result
    # the whole-plan refusal names gate and subject ``plan`` (3.1); a
    # ``--story`` refusal names the story
    code, result, err = _run(root, "gate", "plan", "--story", "S-1.01",
                             "--run", "r-nope")
    assert code == 1
    assert result["gate"] == "plan" and result["subject"] == "S-1.01"
    assert not validate(result, schema_of("gate-result"), registry)


def test_t1_refusals_name_their_gate_and_subject(tmp_path, monkeypatch):
    """3.1 on the refused paths of the four commands (WR-gate-plan-7,
    WR-gate-plan-8): ``spec``/``spec``, ``plan``/``plan``, the story id,
    ``route``/the cycle once the run was read; the schedule command's reads
    are inside the guard, and a fast route is refused with the 3.4 row."""
    from vsdd.state import gate_evidence, store

    root = gp.project(tmp_path / "gates")
    # a store that refuses: gate and subject spec on the refused path
    def refusing(*args, **kwargs):
        raise store.StoreBusy("busy", "flush.lock is held forever")

    monkeypatch.setattr(gate_evidence, "evidence_write", refusing)
    result = gate_spec.measure(root, "", "")
    assert result["ok"] is False
    assert result["gate"] == "spec" and result["subject"] == "spec"
    assert "StoreBusy" in result["error"]
    assert result["findings"] == [] and "findings_total" in result["metrics"]
    result = gate_plan.measure(root, "", "")
    assert result["ok"] is False
    assert result["gate"] == "plan" and result["subject"] == "plan"
    assert result["findings"] == [] and "findings_total" in result["metrics"]
    result = gate_plan.measure_story(root, "S-1.01", "r-nope")
    assert result["ok"] is False
    assert result["gate"] == "plan" and result["subject"] == "S-1.01"
    assert result["findings"] == [] and "findings_total" in result["metrics"]
    # through the dispatcher: the relayed refusal carries the gate, so a
    # step-results reader can match it
    code, result, err = _run(root, "gate", "spec")
    assert code == 1
    assert result["gate"] == "spec" and result["subject"] == "spec"
    assert result["findings"] == [] and "findings_total" in result["metrics"]
    # the schedule command's own reads are guarded: an unknown run is
    # ``ok: false``, exit 1, with the class — never an internal error
    fresh = gp.project(tmp_path / "sched")
    code, result, err = _run(fresh, "plan", "schedule", "--run", "r-nope")
    assert code == 1, err
    assert result["ok"] is False
    assert result["gate"] == "plan" and result["subject"] == "plan"
    assert "StoreRefused" in result["error"], result
    assert result["findings"] == [] and "findings_total" in result["metrics"]
    # a cycle whose stored route is fast is refused (3.4's route row)
    from vsdd.state.cycles import cycle_read, cycle_write

    cycle = dict(cycle_read(fresh, "c-1"))
    cycle["route"] = "trivial"
    cycle_write(fresh, cycle)
    from vsdd.state.locks import run_begin

    begun = run_begin(fresh, scope="plan", workflow="plan", subject="",
                      session=gp.SESSION, cycle="c-1")
    begun_run = begun["run"]
    fast_run = str(begun_run["id"] if isinstance(begun_run, dict) else begun_run)
    code, result, err = _run(fresh, "plan", "schedule", "--run", fast_run)
    assert code == 1, err
    assert result["ok"] is False
    assert any("plan schedule runs on the standard route" in one
               for one in result["failures"]), result["failures"]


def test_t1_could_not_measure(tmp_path, monkeypatch):
    """5.1 rows 1 and 2: an invalid ``factory.toml`` is exit 2 with the
    relay object; a store that refuses is ``ok: false``, exit 1, naming the
    class and the message."""
    root = gp.project(tmp_path / "broken")
    (Path(root) / ".factory" / "factory.toml").write_text("[broken\n", encoding="utf-8")
    code, result, err = _run(root, "gate", "spec")
    assert code == 2
    assert result.get("ok") is False

    root = gp.project(tmp_path / "busy")
    from vsdd.state import gate_evidence, store

    def refusing(*args, **kwargs):
        raise store.StoreBusy("busy", "flush.lock is held forever")

    monkeypatch.setattr(gate_evidence, "evidence_write", refusing)
    result = gate_spec.measure(root, "", "")
    assert result["ok"] is False
    assert "StoreBusy" in result["error"]


def test_t1_git_that_fails_is_ok_false(tmp_path):
    """5.1 row 2 (WR-gate-plan-22): a state repository git cannot read makes
    the gate answer ``ok: false`` naming the class — a git failure is not a
    scope, a delta of nothing, or a 'changed now'. The plan gate reads git
    for the delta and the lacks; the spec gate in delta scope reads it for
    the base."""
    from vsdd.gates import gate_plan, gate_spec
    from tests.unit._repo import set_keys

    root = gp.project(tmp_path / "gitless")
    set_keys(root, "commands", test="true", test_report="junit:build/junit.xml")
    pointer = (root / ".factory" / ".git").read_text(encoding="utf-8").strip()
    gitdir = Path(pointer[8:])
    (gitdir / "HEAD").write_text("not-a-ref", encoding="utf-8")
    # the plan gate reads git for the delta's contracts (D6, delta scope):
    # the read rises out of cover_contracts, and the caller inside guarded
    # turns it into ok: false naming the class
    with gp.surveys_installed("delta"):
        result = gate_plan.measure(root, "", "")
    assert result["ok"] is False, result
    assert "StoreRefused" in result["error"], result
    with gp.surveys_installed("delta"):
        result = gate_spec.measure(root, "", "")
    assert result["ok"] is False, result
    assert "StoreRefused" in result["error"], result
    # the plan's delta answers no contracts rather than every contract: the
    # read rises out of ``cover_contracts`` (delta scope), and the caller
    # inside ``guarded`` turns it into ``ok: false``
    with gp.surveys_installed("delta"):
        with pytest.raises(StoreRefused):
            _cover_contracts(root)


def _cover_contracts(root):
    from vsdd.gates.gate_plan import cover_contracts

    return cover_contracts(root, "c-1")


def test_t1_registered_functions_ignore_the_subject(tmp_path):
    """P5: the registered functions are called ``(root, subject, run,
    wait=, retry=)`` with the subject given, and answer as ``spec`` and
    ``plan`` regardless (the subject is ignored)."""
    root = gp.project(tmp_path / "registered")
    from vsdd.state.gate_evidence import registered_gate

    spec_fn = registered_gate("spec")
    plan_fn = registered_gate("plan")
    assert spec_fn is not None and plan_fn is not None
    answer = spec_fn(root, "ignored-subject", "", wait=None, retry="")
    assert answer["gate"] == "spec" and answer["subject"] == "spec"
    answer = plan_fn(root, "ignored-subject", "")
    assert answer["gate"] == "plan" and answer["subject"] == "plan"
    assert "estimate" in answer["metrics"]


def test_t1_registry_error_is_a_refusal(tmp_path, monkeypatch):
    """5.1 row 2 (WR-gate-plan-8): a registry that does not load is
    ``ok: false``, exit 1, naming the class — the real
    ``artifacts.RegistryError`` is one of ``guarded``'s refusals (the break
    drops it from ``PL.REFUSALS``)."""
    from vsdd.state import artifacts

    root = gp.project(tmp_path / "registry")

    def broken(*args, **kwargs):
        raise artifacts.RegistryError("artifacts.toml does not load")

    monkeypatch.setattr(artifacts, "check_paths", broken)
    code, result, err = _run(root, "gate", "spec")
    assert code == 1, err
    assert result["ok"] is False
    assert result["error"].startswith("RegistryError:"), result
    assert "artifacts.toml does not load" in result["error"]
    assert result["findings"] == [] and "findings_total" in result["metrics"]


def test_t1_registered_spec_measures_the_runs_cycle(tmp_path):
    """P5's resolver (WR-gate-plan-15): with two cycles open, the registered
    ``spec`` gate measures the run's cycle and does not refuse — the break
    drops ``run=`` from the ``cycle_of`` call and two open cycles refuse."""
    from vsdd.state.cycles import cycle_write
    from vsdd.state.gate_evidence import registered_gate
    from vsdd.state.locks import run_begin

    root = gp.project(tmp_path / "two")
    cycle_write(root, {"id": "c-2", "kind": "product", "title": "Second",
                       "route": "standard", "opened": "2026-11-25T08:00:00Z",
                       "baseline": "", "request": "brief"})
    record = run_begin(root, scope="plan", workflow="plan", subject="",
                       session=gp.SESSION, cycle="c-1")
    begun_run = record["run"]
    run = str(begun_run["id"] if isinstance(begun_run, dict) else begun_run)
    spec_fn = registered_gate("spec")
    assert spec_fn is not None
    answer = spec_fn(root, "spec", run, wait=None, retry="")
    assert answer["ok"] is True, answer
    assert answer["gate"] == "spec" and answer["subject"] == "spec"
    assert answer["passed"] is True, answer["failures"]


def test_t1_finding_cap(tmp_path):
    """5.1 row 9: over 40 findings the answer is capped at
    ``PL.FINDINGS_MAX``, and the true count stands in
    ``metrics.findings_total`` (WR-gate-plan-17: the count is not measured
    against itself)."""
    root = gp.project(tmp_path / "cap")
    from tests.unit.state_fixtures import spec_file

    for n in range(1, 45):
        spec_file(root, f".factory/specs/architecture/SS-{n + 10:02d}.md",
                  f"---\nid: SS-{n + 10:02d}\nstatus: ancient\n---\n\n## X\n")
    result = gate_spec.measure(root, "", "", full=True)
    assert len(result["findings"]) == PL.FINDINGS_MAX
    assert result["metrics"]["findings_total"] == 44
    assert result["metrics"]["findings_total"] > len(result["findings"])


def test_t4_relayed_result_through_the_step_results_rule(tmp_path):
    """1.4 row 1's step-results half through the real rule (plan: 'through
    the real thing'): a relayed gate entry is stored when the evidence store
    holds its sha, and blocked when the sha is changed (WR-gate-plan-17)."""
    import io

    from tests.hooks import rule_projects
    from tests.hooks.runner_helpers import run_hook
    from tests.hooks.test_step_results import ROW
    from vsdd.cli import dispatch
    from vsdd.state.cycles import cycles_open

    p = rule_projects.story_project(tmp_path)
    # a specification set the spec gate passes, in the story project itself
    from tests.unit.state_fixtures import approve_spec, open_cycle, spec_file

    open_cycles = cycles_open(p.root)
    cycle_id = str(open_cycles[0]["id"]) if open_cycles else None
    if cycle_id is None:
        open_cycle(p.root, "c-1")
        cycle_id = "c-1"
    spec_file(p.root, gp.SUBSYSTEM_REL, gp.SUBSYSTEM)
    spec_file(p.root, gp.DOMAIN_REL, gp.DOMAIN)
    spec_file(p.root, gp.CONTRACT_REL, gp.CONTRACT_MD)
    approve_spec(p.root, cycle_id)
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(p.root), "gate", "spec", "--json"],
                         stdout=out, stderr=err, stdin_tty=True,
                         environ={"HOME": str(tmp_path),
                                  "VSDD_CALLER": story_ready.write_caller(p.root)})
    assert code == 0, err.getvalue()
    relayed = json.loads(out.getvalue())
    assert relayed["passed"] is True and relayed["sha"]

    def call(result):
        from tests.hooks.origin_steps import SHIPPED_ROW, session
        from tests.hooks.test_runner import base_env

        # Form F3 + F4 (the fence): a step identity is sent with the
        # stand-in verdict row and the session keys of a shipped run.
        keys = session(tmp_path, p.root, session_id="sess-t4",
                       agent_id="agent-7", run=p.run)
        payload = {
            "hook_event_name": "PreToolUse",
            "tool_name": "StructuredOutput",
            "session_id": "sess-t4",
            "agent_type": "vsdd-factory:implementer",
            "agent_id": "agent-7",
            "cwd": str(p.root),
            "tool_input": result,
            **keys,
        }
        code_, out_, err_ = run_hook(payload, "gate", entries=(SHIPPED_ROW, ROW),
                                     env=base_env(p.root))
        return code_, err_

    # the relayed result itself is the gate entry: the rule grounds it by
    # gate, subject and sha against the evidence store
    result = rule_projects.step_result(p, gates=[relayed])
    code, herr = call(result)
    assert code == 0, herr
    # a changed sha is blocked: no record sits at that commit
    result = rule_projects.step_result(
        p, step={"attempt": 2}, gates=[dict(relayed, sha="0" * 16)])
    code, herr = call(result)
    assert code == 10, herr
    assert "gate_result_mismatch" in herr


def test_t26_remedy_messages(tmp_path):
    """T26: each message of section 3 with its remedy working afterwards."""
    root = gp.project(tmp_path / "remedy")
    from vsdd.state.cycles import cycle_write

    # the readiness lack names the E-0 chore, and the remedy works
    # (WR-gate-plan-1): a chore story of the cycle with the lack's
    # impl_method clears the P-READY finding
    from tests.unit._repo import set_keys

    set_keys(root, "commands", test="", test_report="")
    code, result, err = _run(root, "gate", "plan", "--cycle", "c-1")
    assert code == 1
    assert any("the project lacks harness" in one for one in result["failures"]), \
        result["failures"]
    gp.write_story(root, "S-0.01", gp.story_md(
        "S-0.01", kind="chore").replace(
        "kind: chore", "kind: chore\nimpl_method: toolchain"))
    code, result, err = _run(root, "gate", "plan", "--cycle", "c-1")
    assert code == 0, err
    assert not [one for one in result["findings"]
                if one["key"].startswith("P-READY")], result["findings"]
    set_keys(root, "commands", test="true", test_report="junit:build/junit.xml")

    # several open cycles: the message names --cycle, and the remedy works
    cycle_write(root, {"id": "c-2", "kind": "product", "title": "Second",
                       "route": "standard", "opened": "2026-11-25T08:00:00Z",
                       "baseline": "", "request": "brief"})
    code, result, err = _run(root, "gate", "spec")
    assert code == 2
    assert "several cycles are open" in err and "--cycle" in err
    code, result, err = _run(root, "gate", "spec", "--cycle", "c-1")
    assert code == 0, err

    # no stored change analysis: the message names --delta-file, and the
    # remedy (giving one) stores it
    from vsdd.state.cycles import closure_read

    run = gp.feature_run(root, "trivial", run_session="session-route")
    from vsdd.state.cycles import closure_update

    closure_update(root, "c-feat-1", "feature", "",
                   lambda record: record.pop("delta", None))
    code, result, err = _run(root, "feature", "route", "--run", run)
    assert code == 1
    assert f"no stored change analysis for run {run}" in json.dumps(result)
    with gp.surveys_installed():
        code, result, err = _run(root, "feature", "route", "--run", run,
                                 "--delta-file", str(gp.delta_file(root)))
    assert code == 0, err
    assert closure_read(root, "c-feat-1", "feature", "")["delta"]["intent"] == "feature"

    # a stale schedule is named and the remedy is the schedule run: the
    # wave limit drops after the schedule, so the layout layers apart. A
    # second contract and scenario give the second wave a scenario of its
    # own (D13), so the remedied plan is green
    from tests.unit._repo import set_keys as _keys
    from tests.unit.state_fixtures import approve_spec, spec_file as _spec_file

    _spec_file(root, gp.CONTRACT_REL.replace("1.01.001", "1.01.002"),
               gp.CONTRACT_MD.replace("BC-1.01.001", "BC-1.01.002"))
    approve_spec(root, "c-1")
    _spec_file(root, ".factory/holdout/HS-001.md",
               "---\nid: HS-001\ntitle: The scenario\nstatus: active\n"
               "contracts: [BC-1.01.001]\ncategory: ui\nmust_pass: true\n---\n\n"
               "## The scenario\nIt holds.\n")
    _spec_file(root, ".factory/holdout/HS-002.md",
               "---\nid: HS-002\ntitle: The second\nstatus: active\n"
               "contracts: [BC-1.01.001, BC-1.01.002]\ncategory: ui\n"
               "must_pass: true\n---\n\n## The second\nIt holds.\n")
    gp.write_story(root, "S-1.02", gp.story_md(
        "S-1.02", contracts=[gp.CONTRACT, "BC-1.01.002"]))
    from tests.unit.test_gate_plan_schedule import _work as _run_schedule

    _run_schedule(root)
    _keys(root, "limits", stories_per_wave_run=1)
    code, result, err = _run(root, "gate", "plan", "--cycle", "c-1")
    assert code == 1
    assert any("stale" in one for one in result["failures"])
    output = _run_schedule_quiet(root)
    assert output["passed"] is True, output["failures"]
    code, result, err = _run(root, "gate", "plan", "--cycle", "c-1")
    assert code == 0, err


def _run_schedule_quiet(root):
    from tests.unit.test_gate_plan_schedule import _work

    return _work(root, "r-9")


def schema_of_(name):
    return schema_of(name)
