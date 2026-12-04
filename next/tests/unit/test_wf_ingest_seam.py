"""The ingest workflow's seam tests (plan widen/wave-3/wf-ingest.md 7, the
``seam::`` rows): N1 through the real ``vsdd survey`` replayed into the shipped
script, N5 through the real ``gate ingest``, and N6, the step table's methods
and agents read from the shipped files. The fixtures are the survey-plan and
baseline builders; standard library only, plus the shipped package."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
SCENARIO = NEXT / "tests" / "workflows" / "ingest_scenario.mjs"

from tests.unit import baseline_project, survey_plan_project  # noqa: E402
from tests.lint.test_ingest_workflow import DATA_FIELDS, TABLE  # noqa: E402

# The step table has one home, the scenario module's own rows (WR-wf-ingest-14); the lint
# module reads it through the table command, and the seam reads it from the lint module
# instead of writing a third copy.


@pytest.fixture(autouse=True)
def _plugin_on_path(monkeypatch: pytest.MonkeyPatch):
    """The shipped package's import root, restored after every test."""
    monkeypatch.syspath_prepend(str(NEXT / "plugins" / "vsdd-factory" / "py"))


def _node() -> str:
    import shutil

    node = shutil.which("node")
    assert node, "node is not on PATH; the ingest seam tests cannot run"
    return node


def _replay(tmp_path: Path, answers: list[dict], args: dict | None = None) -> dict:
    """One run of the shipped ingest.js with every relay answered from the
    file, through the scenario module's replay form (the plan's 2)."""
    payload = tmp_path / "replay.json"
    body: dict = {"answers": [
        {"command": a["command"], "result": a["result"]} for a in answers
    ]}
    if args is not None:
        body["args"] = args
    payload.write_text(json.dumps(body), encoding="utf-8")
    proc = subprocess.run(
        [_node(), str(SCENARIO), "replay", str(payload)],
        cwd=NEXT, capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, f"replay failed:\n{proc.stdout}\n{proc.stderr}"
    return json.loads(proc.stdout)


def _survey_answer(root: Path, run_id: str, *, head: str, done: list[str] | None = None,
                   gate_metrics: dict | None = None) -> dict:
    """The survey answer a replayed run starts from, shaped as the tool's."""
    config = {
        "tier_override": None,
        "review_rules": "",
        "holdout": {"mean_min": 0.85, "must_pass_min": 0.6, "stddev_max": 0.15},
        "notes": [],
        "revise": {},
        "guidance": "",
        "frame": {"mode": "project", "source": str(root), "inventory": []},
    }
    return {
        "ok": True, "error": "", "run_id": run_id, "workflow": "ingest", "subject": "",
        "cycle": "_standing", "scope": "", "project_dir": str(root), "plugin_root": str(NEXT),
        "head": head, "preconditions": [], "done": done or [], "units": [],
        "config": config, "limits": {}, "leftovers": [], "spikes_used": 0, "rounds_used": 0,
        "decisions": [], "waived": [], "next": {"kind": "workflow", "command": "vsdd-factory:ingest", "args": {}},
    }


# ---------------------------------------------------------------- N1, seam::survey

# Every real survey and checkpoint below types --wait 60, not 0, as the
# unit's cross test does and for its reason: the gate's measurement is
# asynchronous, and a wait-less survey answers the gates' pending object
# with no run id.


def test_seam_survey(tmp_path: Path) -> None:
    """N1: the real survey of the ingest frame, replayed into the shipped
    script, reaches the map with the project as the codebase root; the
    replayed step results stored through the real store put the stages in the
    next survey's done; and the checkpoint's word is the word the run returns."""
    root = survey_plan_project.make(tmp_path)
    key = survey_plan_project.caller_key(root)

    code, out, err = survey_plan_project.vsdd(
        root, "survey", "ingest", "--guidance-uri", "read%20the%20codebase", "--wait", "60", "--json",
        key=key, tmp=tmp_path,
    )
    assert code == 0, f"the real survey failed: {out}\n{err}"
    first = json.loads(out)
    assert first["ok"] is True and first["run_id"], first
    run_id = first["run_id"]

    # A gate answer shaped to the promise: the replayed coverage passes once.
    gate = {
        "ok": True, "error": "", "gate": "ingest", "subject": "ingest", "passed": True,
        "sha": first.get("head") or "", "evidence": "seam", "failures": [],
        "metrics": {"share": 1.0, "threshold": 0.8, "uncited": [], "uncited_total": 0, "baseline": {"parts": {}}},
    }

    # The real checkpoint of the recordless run answers a word of its own.
    # A project run with no counted pass is HELD (RS P15, ORCH-173's
    # unchanged half): the hold is the tool's whole answer.
    code, out, err = survey_plan_project.vsdd(
        root, "checkpoint", "ingest", "--run", run_id, "--wait", "60", "--json", key=key, tmp=tmp_path,
    )
    assert code == 1, f"the held checkpoint answered: {out}\n{err}"
    closed = json.loads(out)
    assert closed["ok"] is False, closed
    assert "the review verdict is failed (no_result)" in closed["error"], closed
    assert closed["status"] == "partial", closed

    # A second survey opens a fresh run, and the replay answers from the file. The canned close
    # answers 'partial', a word unlike the script's own judgment for a clean run ('done'): from
    # the first open on, the run returns the checkpoint's word, not the script's (3.2 E to G).
    code, out, err = survey_plan_project.vsdd(
        root, "survey", "ingest", "--guidance-uri", "read%20the%20codebase", "--wait", "60", "--json",
        key=key, tmp=tmp_path,
    )
    assert code == 0, f"the second real survey failed: {out}\n{err}"
    second = json.loads(out)
    assert second["ok"] is True and second["run_id"] != run_id, second
    second_run_id = second["run_id"]

    given = {"ok": True, "error": "", "status": "partial", "progress": True, "decisions": [], "next": {"kind": ""}}
    dumped = _replay(tmp_path, [
        {"command": "survey ingest", "result": second},
        {"command": "gate ingest", "result": gate},
        {"command": "checkpoint ingest", "result": given},
    ])
    assert dumped["error"] is None, str(dumped["error"])

    # The map ran with the project as the codebase root, and its task names the method.
    names = [c["result"]["step"]["name"] for c in dumped["calls"]]
    assert "map" in names, names
    map_call = next(c for c in dumped["calls"] if c["result"]["step"]["name"] == "map")
    assert "Method: ingest-broad." in map_call["prompt"]
    assert f"Codebase root: {root}." in map_call["prompt"], map_call["prompt"][:400]

    # The run returned the close's word, the 'partial' it was given, not the script's own 'done'.
    assert dumped["result"]["status"] == "partial", dumped["result"]

    # The replayed results, stored by the real store, put the stages in the next survey's done.
    from vsdd.state import steps as steps_store

    for c in dumped["calls"]:
        result = c["result"]
        if "step" not in result:
            continue
        stored = steps_store.store_step(root, result, c["agent_type"], result.get("head") or "")
        assert stored["step"]["run"] == second_run_id

    # The real checkpoint of the replayed run, asked over the stored records: the fixture's
    # source files are cited by no analysis, so the coverage gate measured now does not pass and
    # the run stays open — 'partial' as built, never 'done' (promise 7, RS P9: until the
    # review-by-verdict lands, a finished run ends partial).
    code, out, err = survey_plan_project.vsdd(
        root, "checkpoint", "ingest", "--run", second_run_id, "--wait", "60", "--json", key=key, tmp=tmp_path,
    )
    assert code == 0, f"the real checkpoint of the replayed run failed: {out}\n{err}"
    closed_second = json.loads(out)
    assert closed_second["status"] == "partial", closed_second

    code, out, err = survey_plan_project.vsdd(
        root, "survey", "ingest", "--guidance-uri", "read%20the%20codebase", "--wait", "60", "--json",
        key=key, tmp=tmp_path,
    )
    assert code == 0, f"the third real survey failed: {out}\n{err}"
    third = json.loads(out)
    for stage in ("map", "synthesis", "synthesize"):
        assert stage in third["done"], f"{stage} is not done after the stored records: {third['done']}"


def test_seam_survey_reference(tmp_path: Path) -> None:
    """N1, the reference form: the real survey of a reference run answers the
    frame's ``source`` as the clone's absolute root under ``.reference/``
    (WB-wf-ingest-3), and the shipped script reads the clone under
    ``.reference/`` as the codebase root (WR-wf-ingest-1)."""
    root = survey_plan_project.make(tmp_path)
    key = survey_plan_project.caller_key(root, session="ingest-ref")

    # A real clone of the project under .reference/, as a person would bring one.
    subprocess.run(
        ["git", "-C", str(root), "worktree", "add", ".reference/libfoo", "HEAD"],
        check=True, capture_output=True, text=True, timeout=60,
    )
    assert (root / ".reference" / "libfoo").is_dir()

    code, out, err = survey_plan_project.vsdd(
        root, "survey", "ingest", "--subject", "libfoo", "--wait", "60", "--json",
        key=key, tmp=tmp_path,
    )
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    first = json.loads(out)
    assert first["ok"] is True, first
    assert first["subject"] == "libfoo", first
    frame = first["config"]["frame"]
    # The source is the clone's absolute root as the tool spells it
    # (WB-wf-ingest-3); the temp root here is a real directory, so the tool
    # spells it without resolving a symlink.
    assert frame["mode"] == "reference" and frame["source"] == str(root / ".reference" / "libfoo"), frame

    gate = {
        "ok": True, "error": "", "gate": "ingest", "subject": "ingest", "passed": True,
        "sha": first.get("head") or "", "evidence": "seam", "failures": [],
        "metrics": {"share": 1.0, "threshold": 0.8, "uncited": [], "uncited_total": 0, "baseline": {"parts": {}}},
    }
    dumped = _replay(tmp_path, [
        {"command": "survey ingest", "result": first},
        {"command": "gate ingest", "result": gate},
        {"command": "checkpoint ingest", "result": {
            "ok": True, "error": "", "status": "done", "progress": True, "decisions": [], "next": {"kind": "done"},
        }},
    ], args={"as": "reference", "source": "libfoo", "guidance": "Bring the codebase in."})
    assert dumped["error"] is None, str(dumped["error"])
    assert dumped["result"]["subject"] == "libfoo", dumped["result"]
    map_calls = [c for c in dumped["calls"] if c["result"]["step"]["name"] == "map"]
    assert map_calls, [c["label"] for c in dumped["calls"]]
    assert f"Codebase root: {root}/.reference/libfoo." in map_calls[0]["prompt"], map_calls[0]["prompt"][:400]


# --------------------------------------------- the close rule of the reference (C1-1)


def _store_record(root, run_id, head, name, method, agent) -> None:
    """One done record of the ingest, stored straight through the real store."""
    from vsdd.state import steps as steps_store

    steps_store.store_step(
        root,
        {"step": {"run": run_id, "workflow": "ingest", "name": name, "subject": "",
                  "method": method, "attempt": 1},
         "status": "done", "summary": "", "head": head,
         "artifacts": [], "gates": [], "data": {}},
        agent, head,
    )


def test_reference_close_with_disposition_owed(tmp_path: Path) -> None:
    """The reference run whose first stage is done and whose disposition is owed
    must not close ``done``: a port-analysis alone answers ``partial`` while the
    disposition record is missing (WR-wf-ingest-C1-1, shown on the real tool)."""
    root = survey_plan_project.make(tmp_path)
    key = survey_plan_project.caller_key(root, session="ingest-ref-close")

    subprocess.run(
        ["git", "-C", str(root), "worktree", "add", ".reference/libfoo", "HEAD"],
        check=True, capture_output=True, text=True, timeout=60,
    )
    code, out, err = survey_plan_project.vsdd(
        root, "survey", "ingest", "--subject", "libfoo", "--wait", "60", "--json",
        key=key, tmp=tmp_path,
    )
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    survey = json.loads(out)
    assert survey["ok"] is True, survey
    run_id = survey["run_id"]
    head = survey.get("head") or ""

    _store_record(root, run_id, head, "port-analysis", "port-analysis",
                  "vsdd-factory:codebase-analyzer")

    code, out, err = survey_plan_project.vsdd(
        root, "checkpoint", "ingest", "--run", run_id, "--wait", "60", "--json", key=key, tmp=tmp_path,
    )
    assert code == 0, f"the real checkpoint failed: {out}\n{err}"
    closed = json.loads(out)
    # The disposition is owed: the run may not be closed, so no route reaches
    # the spec decision over a missing disposition.md.
    assert closed["status"] != "done", closed
    assert closed["status"] in ("partial", "blocked", "needs_human", "failed"), closed


# ---------------------------------------------------------------- N5, seam::gate


def test_seam_gate(tmp_path: Path) -> None:
    """N5: a real ``gate ingest`` under the share gives a gap chain whose first
    prompt carries the gate's first uncited paths; over the share no gap step
    runs."""
    root = baseline_project.make(tmp_path)
    run_id = baseline_project.make_ingest_run(root)

    from vsdd.gates import gate_ingest as gi

    coverage = gi.coverage(root, baseline_project.head_of(root))
    assert coverage["total"], "the fixture has no source file"

    # Under the share: the first 40 uncited files reach one gap chain's prompt.
    head = baseline_project.head_of(root)
    measured = gi.measure(root, "ingest", run_id, wait=60)
    assert measured["ok"] is True and measured["passed"] is False, measured["failures"]
    uncited = measured["metrics"]["uncited"]

    survey = _survey_answer(root, run_id, head=head)
    dumped = _replay(tmp_path, [
        {"command": "survey ingest", "result": survey},
        {"command": "gate ingest", "result": measured},
        {"command": "checkpoint ingest", "result": {
            "ok": True, "error": "", "status": "blocked", "progress": True, "decisions": [], "next": {"kind": ""},
        }},
    ])
    assert dumped["error"] is None, str(dumped["error"])
    gap_prompts = [
        c["prompt"] for c in dumped["calls"]
        if c["agent_type"] == "vsdd-factory:codebase-analyzer"
        and "analyze-g-r" in (c["label"] or "")
    ]
    chunk_count = (min(len(uncited), 200) + 39) // 40
    assert len(gap_prompts) == chunk_count, (len(gap_prompts), chunk_count)
    first_chunk = uncited[:40]
    for path in first_chunk:
        assert any(path in prompt for prompt in gap_prompts), f"{path} is in no gap prompt"

    # Over the share: every file cited, the gate passes, and no gap step runs.
    root2 = baseline_project.make(tmp_path / "over")
    run2 = baseline_project.make_ingest_run(root2)
    from vsdd.gates import gate_ingest as gi2

    head2 = baseline_project.head_of(root2)
    for path in gi2.coverage(root2, head2)["uncited"]:
        analysis = root2 / ".factory" / "analysis" / "codebase" / "codebase.md"
        analysis.parent.mkdir(parents=True, exist_ok=True)
        with analysis.open("a", encoding="utf-8") as handle:
            handle.write(f"Cites `{path}` on a line of its own.\n")
    measured2 = gi2.measure(root2, "ingest", run2, wait=60)
    assert measured2["ok"] is True and measured2["passed"] is True, measured2["failures"]
    survey2 = _survey_answer(root2, run2, head=baseline_project.head_of(root2))
    dumped2 = _replay(tmp_path, [
        {"command": "survey ingest", "result": survey2},
        {"command": "gate ingest", "result": measured2},
        {"command": "checkpoint ingest", "result": {
            "ok": True, "error": "", "status": "needs_human", "progress": True,
            "decisions": [], "next": {"kind": "human", "command": "vsdd decide", "args": {}},
        }},
    ])
    assert dumped2["error"] is None, str(dumped2["error"])
    gap_steps = [c for c in dumped2["calls"] if "analyze-g-r" in (c["label"] or "")]
    assert gap_steps == [], "a gap chain ran though the share was met"
    assert dumped2["result"]["status"] == "needs_human"


# ---------------------------------------------------------------- N6, seam::agents

# The rows are the lint module's TABLE with the data fields resolved: one table
# on the Python side (WR-wf-ingest-14).
SEAM_ROWS = [
    (name, agent, method, DATA_FIELDS.get(kind, ()) if kind else ())
    for name, (agent, method, kind) in TABLE.items()
    if agent is not None and method is not None and method != "FIXERS"
]


@pytest.mark.parametrize("row", SEAM_ROWS)
def test_seam_agents(row) -> None:
    """N6: every agent of the step table ships the file that lists its method,
    every method file exists, and the method's Result names the data fields the
    step's schema requires. The break swaps the verification's method."""
    name, agent, method, fields = row
    agents = NEXT / "plugins" / "vsdd-factory" / "agents"
    methods = NEXT / "plugins" / "vsdd-factory" / "methods"
    method_file = methods / f"{method}.md"
    assert method_file.is_file(), f"{name}: methods/{method}.md is missing"
    text = (agents / f"{agent}.md").read_text(encoding="utf-8")
    section = text.split("## Method", 2)[1].split("\n## ", 1)[0] if "## Method" in text else ""
    assert f"`{method}`" in section, f"{name}: agents/{agent}.md does not list `{method}`"
    result_section = method_file.read_text(encoding="utf-8").split("## Result", 2)[1]
    for field in fields:
        assert f"`{field}`" in result_section, f"{name}: methods/{method}.md lacks `{field}` in its Result"


def test_seam_agents_break() -> None:
    """The break of seam::agents: the security step running the architecture's
    method is caught by the Result check."""
    methods = NEXT / "plugins" / "vsdd-factory" / "methods"
    architecture = (methods / "architecture.md").read_text(encoding="utf-8").split("## Result", 2)[1]
    with pytest.raises(AssertionError):
        for field in ("reviewed_sha", "findings", "claim_checks", "coverage"):
            assert f"`{field}`" in architecture, f"security: methods/architecture.md lacks `{field}`"
