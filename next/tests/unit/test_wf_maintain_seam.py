"""The seam the script keeps with the tool (plan widen/wave-4/wf-maintain.md
7, rows ``seam::``): the real survey's frame read by the shipped script (the
scenario module's ``dump``), the script's sweep records stored by
``steps.store_step``, and the real ``story new-fix --maintain`` and
``checkpoint`` that consume them (N1, N2). A seam test waits 120 s at most.
"""

from __future__ import annotations

import json
import shutil
import subprocess

from tests.unit import wf_maintain_project as wfmp
from tests.unit.survey_build_project import head_of


RUN = ""


def _node_dump(frame_extra: dict, tmp_dump: str, sweep_findings: dict,
               sweep_fixable: dict) -> dict:
    node = shutil.which("node")
    assert node, "node is not on PATH; the seam cannot run the script"
    scenario = wfmp.NEXT / "tests" / "workflows" / "maintain_scenario.mjs"
    frame_file = tmp_dump + "-frame.json"
    with open(frame_file, "w", encoding="utf-8") as handle:
        json.dump({"frame": frame_extra, "run": RUN, "sweepFindings": sweep_findings,
                   "sweepFixable": sweep_fixable}, handle)
    done = subprocess.run(
        [node, str(scenario), "seam", frame_file],
        cwd=wfmp.NEXT, capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, done.stdout + done.stderr
    return json.loads(done.stdout)


def test_seam_run_and_close(tmp_path):
    """The real survey's frame drives the script; its sweep records, stored
    by ``steps.store_step``, give the real new-fix one story a fixable
    finding and the real checkpoint its report and, for a critical triage
    finding outside `fixable`, `finding.maintain`."""
    root = wfmp.make(tmp_path, product_cycle=False)
    wfmp.maintenance_cycle(root)
    code, data, err = wfmp.survey(root)
    assert code == 0, err
    run = data["run_id"]
    cycle = data["cycle"]
    frame = data["config"]["frame"]
    assert frame["sweeps"], frame

    critical = {
        "key": "dep:danger:1", "title": "the dependency", "severity": "critical",
        "category": "code", "scope": "unit", "owner": "implementer",
        "location": {"path": "src/main.rs", "line_start": 1, "line_end": 2},
        "spec_ref": "", "repro": "r", "observed": "o", "expected": "e",
    }
    fixable = {
        "key": "docs:stale:1", "title": "the docs", "severity": "low",
        "category": "docs", "scope": "unit", "owner": "technical-writer",
        "location": {"path": "docs/INDEX.md", "line_start": 1, "line_end": 1},
        "spec_ref": "", "repro": "r", "observed": "o", "expected": "e",
    }
    global RUN
    RUN = run
    dump = _node_dump(
        frame, str(tmp_path / "seam"),
        {"dependency-triage": [critical], "docs-drift": [fixable]},
        {"docs-drift": ["docs:stale:1"]})
    assert dump["error"] is None, dump["error"]

    # The script's sweep records, stored by the real store.
    from vsdd.state import steps as steps_mod

    head = head_of(root)
    stored = 0
    for call in dump["results"]:
        result = call["result"]
        if not (isinstance(result, dict) and result.get("step")
                and result.get("status") == "done"):
            continue
        if not result["step"].get("run"):
            continue  # a record the stub's identity could not name
        record = {
            "step": result["step"], "status": "done", "summary": "",
            "head": head, "artifacts": [], "gates": [],
            "data": result.get("data") or {},
        }
        steps_mod.store_step(root, record, "clerk", head)
        stored += 1
    assert stored >= 6, stored
    # The triage step bears its sweep's name (3.3; the break
    # wm-triage-renamed of wf_maintain_breaks.json is measured by it).
    assert any(call["result"]["step"]["name"] == "dependency-triage"
               for call in dump["results"]), dump["results"]

    # The real new-fix: one story for the fixable finding.
    code, data, err = wfmp._sbp_vsdd(
        root, "story", "new-fix", "--maintain", "--run", run, "--json",
        key=wfmp.caller_key(root))
    data = json.loads(data) if data else {}
    assert code == 0, (err, data)
    units = data.get("units") or []
    assert len(units) >= 1, data
    assert all(one.get("id") for one in units)

    # The real checkpoint: the report, and finding.maintain for the
    # critical finding no fixable list holds.
    code, out, err = wfmp.checkpoint(root, run)
    assert code == 0, err
    assert out.get("status") == "needs_human", out
    ids = [str(one.get("id", "")) for one in out.get("decisions", [])]
    assert ids.count("finding.maintain") == 1, ids
    unit_json = (root / ".factory" / "cycles" / cycle / "units" / "maintain.json")
    assert unit_json.exists(), unit_json
    record = json.loads(unit_json.read_text(encoding="utf-8"))
    report = record.get("report") or []
    assert any("dep:danger:1" in one for one in report), report
    assert any("docs:stale:1" in one for one in report), report
