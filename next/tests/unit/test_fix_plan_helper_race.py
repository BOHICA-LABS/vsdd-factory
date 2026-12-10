"""ORCH-2238 (fix-plan-helper-race): the plan seam's helper types its checkpoint only behind the
schedule job it started.

``tests/unit/test_wf_plan_seam.py::dumped_plan_run`` types ``plan schedule --run <id> --wait 0``,
which starts the real detached schedule worker; that worker writes the project's store under the
store's lock. The helper went on to ``checkpoint plan`` without waiting for it: the plan gate's
evidence write waits two seconds for that lock, and where the worker held it longer the checkpoint
answered ``partial`` with the store's busy line and the clean run stayed open (one hosted leg of
check/21, run 48478930774). Here the worker's closure write is stalled as a slow disk would stall
it, the helper is played, and what the job store says at the moment the checkpoint is typed is
held: every job done (tests alone; the test starts no process of its own)."""
import json
import os
from pathlib import Path

from tests.unit.test_wf_plan_seam import dumped_plan_run

#: how long the detached worker's closure write is stalled: longer than the gate's two seconds
_STALL = 3.0
#: loaded at its start by every Python child of the test (each reads it from PYTHONPATH); it acts in
#: the detached worker alone, the one process whose arguments name job_worker: there the rename that
#: puts the plan unit's closure record in place, made under the store's lock, stalls
_WORKER_STALL = '''\
import os, sys, time
if os.environ.get("FIX_PLAN_HELPER_RACE_STALL_LOG") and any("job_worker" in a for a in sys.argv):
    _real = os.replace
    def _slow(src, dst, *a, **k):
        if "cycles" in str(dst) and str(dst).endswith("plan.json"):
            with open(os.environ["FIX_PLAN_HELPER_RACE_STALL_LOG"], "a") as h:
                h.write("stalled %s\\n" % dst)
            time.sleep(float(os.environ["FIX_PLAN_HELPER_RACE_STALL"]))
        return _real(src, dst, *a, **k)
    os.replace = _slow
'''


def _job_states(root) -> dict:
    """The state of every job record in the project's job store, by file name."""
    from vsdd.gates import jobs

    states = {}
    for path in sorted(jobs.store_of(root).glob("*.json")):
        if not path.name.endswith(".result.json"):
            states[path.name] = json.loads(path.read_text(encoding="utf-8")).get("state")
    return states


def test_the_helper_types_the_checkpoint_only_behind_the_job_it_started(tmp_path, monkeypatch) -> None:
    """With the worker's store write stalled for longer than the gate waits, the helper still
    types the checkpoint only when the job it started has ended, and the clean run closes."""
    from vsdd.cli import dispatch
    from vsdd.state import cycles

    stand_in = tmp_path / "worker-stall"
    stand_in.mkdir()
    (stand_in / "sitecustomize.py").write_text(_WORKER_STALL, encoding="utf-8")
    stall_log = tmp_path / "worker-stall.log"
    inherited = os.environ.get("PYTHONPATH")
    monkeypatch.setenv("PYTHONPATH", str(stand_in) + (os.pathsep + inherited if inherited else ""))
    monkeypatch.setenv("FIX_PLAN_HELPER_RACE_STALL_LOG", str(stall_log))
    monkeypatch.setenv("FIX_PLAN_HELPER_RACE_STALL", str(_STALL))

    at_the_checkpoint = []
    real_main = dispatch.main

    def main(argv, **kwargs):
        if "checkpoint" in argv:
            root = Path(argv[argv.index("-C") + 1])
            stalled = stall_log.read_text(encoding="utf-8") if stall_log.exists() else ""
            at_the_checkpoint.append((_job_states(root), stalled))
        return real_main(argv, **kwargs)

    monkeypatch.setattr(dispatch, "main", main)
    home = tmp_path / "run"
    home.mkdir()
    pieces = dumped_plan_run(home, "clean")

    assert len(at_the_checkpoint) == 1, at_the_checkpoint
    jobs_seen, stalled = at_the_checkpoint[0]
    # The job the helper started stands in the store, and it has ended.
    assert jobs_seen, "the helper typed the checkpoint and the job store holds no job"
    assert all(state == "done" for state in jobs_seen.values()), (
        f"the helper typed the checkpoint while a job it started still ran: {jobs_seen}")
    # The worker's write was the slow one, and the helper waited through it.
    assert "stalled " in stalled, "the worker's closure write was not stalled before the checkpoint"
    # The clean run closes, with no word of a busy store.
    answer = pieces["checkpoint"]
    assert "StoreBusy" not in json.dumps(answer), answer
    assert answer["status"] == "done", answer
    closure = cycles.closure_read(pieces["root"], pieces["cycle"], "plan", "") or {}
    assert closure.get("state") == "closed", closure
