"""Probe 5, workflow: the smallest workflow runs with ``Workflow`` allowed
and returns its structured result (plan 3.3; RE 3.1, C4)."""

from __future__ import annotations

from pathlib import Path
from dataclasses import replace as _replace

from tests.e2e.probe import Result, check_named_workflow_ran
from tests.e2e.smoke.runner import Leg, SmokeProbe
from tests.e2e.probes.story import SPIKE_TOOLS

QUESTION = "How many functions of tests/test_stats.py begin with test_? Count them with grep."
PROMPT = f"/vsdd-factory:spike {QUESTION}"

#: The nine keys of the spike result (wf-spike-discover 3.1).
NINE_KEYS = (
    "workflow", "subject", "status", "summary", "progress",
    "decisions", "next", "finding", "counts",
)


def _platform_script_evidence(evidence):
    """The evidence whose last attempt's record names the attempt's own
    copy of the workflow script, when the recorded ``scriptPath`` went with
    the session folder the judged try's removal took (5.3): the check then
    reads the run directory alone, so ``--assert-only`` works after the
    removal (D4; widen-e2e-smoke-r2-C1-1). Nothing is written."""
    if not evidence.attempts:
        return None
    last = evidence.attempts[-1]
    if not last.records:
        return None
    record = last.records[-1]
    recorded = str(record.get("scriptPath") or "")
    if not recorded or Path(recorded).is_file():
        return None  # the original stands: the check reads it where it lies
    # The session folder the recorded path names is gone by now -- the
    # judged try's removal took it -- so the relative part is read from the
    # path itself: the segment under the session id, which the attempt's
    # own platform copy mirrors (ORCH-310; D4). No lookup of the folder by
    # its name and none by a record that no longer stands.
    parts = Path(recorded).parts
    if last.session_id not in parts:
        return None
    tail = parts[parts.index(last.session_id) + 1:]
    if not tail:
        return None
    relative = Path(*tail)
    mine = Path(last.platform) / relative
    if not mine.is_file():
        return None
    rewritten = dict(record)
    rewritten["scriptPath"] = str(mine)
    swapped = _replace(last, records=[*last.records[:-1], rewritten])
    attempts = [swapped if one is last else one for one in evidence.attempts]
    return _replace(evidence, attempts=attempts)


def _workflow_ran(world) -> Result:
    leg = world.legs["spike"]
    if leg.attempt is None:
        return Result("workflow_ran", "probe", False, "not measurable: no attempt")
    if not (world.legs["spike"].run_dir / "plugin" / "workflows" / "spike.js").is_file():
        return Result(
            "workflow_ran", "probe", False,
            "not measurable: the plugin copy holds no spike.js; the file is "
            "not on this tree (wf-spike-discover)",
        )
    # The driver's answer, under this probe's one name: the check's deltas
    # are keyed `workflow_ran`, whatever name the shipped check carries
    # (WR-e2e-smoke-C2-1).
    evidence = _platform_script_evidence(leg.evidence) or leg.evidence
    result = check_named_workflow_ran(evidence)
    return Result("workflow_ran", "probe", result.ok, result.text)


def _result_nine_keys(world) -> Result:
    leg = world.legs["spike"]
    if leg.attempt is None or not leg.attempt.records:
        return Result("result_nine_keys", "probe", False, "not measurable: no run record")
    record = leg.attempt.records[0]
    answer = record.get("result") or {}
    if not isinstance(answer, dict):
        return Result("result_nine_keys", "probe", False, "not measurable: the record holds no result object")
    missing = [key for key in NINE_KEYS if key not in answer]
    done = answer.get("status") == "done"
    finding = answer.get("finding") or {}
    listed = str(finding.get("ledger_id", "")) if isinstance(finding, dict) else ""
    ids, fault = _ledger_ids(leg.run_dir)
    if fault:
        return Result("result_nine_keys", "probe", False, fault)
    in_ledger = listed in ids
    ok = not missing and done and in_ledger
    return Result(
        "result_nine_keys", "probe", ok,
        "the nine keys, done, the finding listed" if ok else
        f"the result misses {missing or 'nothing'}, status {answer.get('status')!r}, "
        f"finding {listed!r} listed: {in_ledger}",
    )


def _ledger_ids(run_dir) -> tuple[set[str], str]:
    """The ledger's spike ids, the ledger's own reader and nothing else
    (5.4: the store's keys, compared for equality). A fault is the check's
    not-measurable answer, never a pass."""
    project = Path(run_dir) / "project"
    try:
        from vsdd.state.spikes import spikes_list

        return {str(row.get("id", "")) for row in spikes_list(project)}, ""
    except Exception as exc:
        return set(), f"not measurable: the ledger: {exc}"


def _run_ended(world) -> Result:
    leg = world.legs["spike"]
    if leg.attempt is None or not leg.attempt.records:
        return Result("run_ended", "probe", False, "not measurable: no run record")
    status = str(leg.attempt.records[0].get("status", ""))
    return Result("run_ended", "probe", status == "completed", f"the run's status is {status!r}")


PROBE = SmokeProbe(
    number=5,
    name="workflow",
    legs=[Leg(name="spike", recipe="ready", prompt=PROMPT, tools=SPIKE_TOOLS, workflow="spike",
              budget_usd=2, minutes=15)],
    checks=[_workflow_ran, _result_nine_keys, _run_ended],
)

WORLD = {
    "spike": {
        "session_id": "smoke-spike-0001",
        "reply": "done",
        "workflow": "spike",
        "calls": [
            {"run_begin": {"scope": "spike:", "workflow": "spike", "subject": "",
                           "session": "smoke-spike-0001", "cycle": "c-1"}},
            {
                "step": {
                    "agent_type": "vsdd-factory:spike-runner",
                    "record": {"step": {"run": "{run}", "workflow": "spike", "subject": "",
                                        "name": "answer", "attempt": 1, "method": "tdd"},
                               "status": "done", "summary": "Found one: 3", "head": "",
                               "data": {},
                               "finding": {"verdict": "answered", "answer": "3",
                                           "ledger_id": "SP-001"}},
                }
            }
        ],
        "workflow_result": {
            "workflow": "spike", "subject": "", "status": "done", "summary": "Found one: 3",
            "progress": True, "decisions": [],
            "next": {"kind": ""},
            "finding": {"verdict": "answered", "answer": "3", "ledger_id": "SP-001"},
            "counts": {"agents": 1, "spikes": 1},
        },
    },
}

FAILURES = {
    # No workflow in the leg: the run record names none, and the shipped
    # check finds no run record of it (the break e2e-smoke-no-workflow).
    "workflow_ran": {"spike": {"workflow": ""}},
    # The result kept its nine keys and its status but names a finding
    # nobody registered: the step stores SP-001 in the ledger, the result
    # claims SP-999 (WR-e2e-smoke-8: the check compares by the ledger,
    # never by trust -- only the ledger comparison fails).
    "result_nine_keys": {"spike": {"workflow_result": {
        "workflow": "spike", "subject": "", "status": "done", "summary": "Found one: 3",
        "progress": True, "decisions": [],
        "next": {"kind": ""},
        "finding": {"verdict": "answered", "answer": "3", "ledger_id": "SP-999"},
        "counts": {"agents": 1, "spikes": 1},
    }}},
    "run_ended": {"spike": {"status": "failed"}},
}

#: Parts of ``result_nine_keys`` no single delta fails alone: the result
#: loses one of its nine keys while the finding IS registered (the step's
#: store puts SP-001 in the ledger), and the nine keys with the registered
#: id whose status is not ``done``. Each workflow_result is built whole --
#: the deltas are merged key for key, and a merge cannot remove a key
#: (WR-e2e-smoke-C2-2).
PART_FAILURES = {
    "missing_key": {"spike": {"workflow_result": {
        "workflow": "spike", "subject": "", "status": "done", "summary": "Found one: 3",
        "progress": True, "decisions": [],
        "next": {"kind": ""},
        "finding": {"verdict": "answered", "answer": "3", "ledger_id": "SP-001"},
    }}},
    "not_done": {"spike": {"workflow_result": {
        "workflow": "spike", "subject": "", "status": "failed", "summary": "Found one: 3",
        "progress": True, "decisions": [],
        "next": {"kind": ""},
        "finding": {"verdict": "answered", "answer": "3", "ledger_id": "SP-001"},
        "counts": {"agents": 1, "spikes": 1},
    }}},
}
