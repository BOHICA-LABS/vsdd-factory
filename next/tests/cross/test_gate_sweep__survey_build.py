"""The cross test of promise 6 (RG3 Q6; gate-sweep provides, survey-build
consumes): the ``maintain`` close reads ``gate_sweep.sweep_data`` and drops
the run. Skips, naming the unit and the promise, while ``gate-sweep`` is not
on the tree — the close itself works on a done record valid as sweep-data
(RS P9 c) and the unit's own tests hold that side.
"""

from __future__ import annotations

import pytest


def test_maintain_close_reads_the_real_sweep(tmp_path):
    try:
        from vsdd.gates import gate_sweep  # noqa: F401
    except ImportError:
        pytest.skip(
            "gate-sweep is not on the tree yet: the promise is RS P9 c "
            "(the maintain close's sweep_data and drop_run, RG3 Q6)"
        )

    from tests.unit import survey_build_project as sbp
    from tests.unit.survey_plan_project import caller_key

    root = sbp.make(tmp_path)
    import shutil

    shutil.rmtree(root / ".factory" / "cycles" / "c-1")
    # sbp.vsdd runs HOME outside the project (the state's git layer must not
    # read the home's configuration, and a HOME inside the project is the
    # dispatcher's un-initialised answer)
    code, out, err = sbp.vsdd(root, "survey", "maintain", "--json",
                              key=caller_key(root))
    assert code == 0, err
    import json

    data = json.loads(out)
    from vsdd.state import steps as steps_mod

    record = {
        "step": {"run": data["run_id"], "name": "triage", "workflow": "maintain",
                 "subject": "", "attempt": 1, "method": "tdd"},
        "status": "done", "summary": "sweep", "head": sbp.head_of(root),
        "artifacts": [], "gates": [],
        "data": {"sweep": "audit", "findings": [], "fixable": [],
                 "run": data["run_id"], "sha": sbp.head_of(root),
                 "truncated": False},
    }
    steps_mod.store_step(root, record, "clerk", record["head"])
    code, out, err = sbp.vsdd(root, "checkpoint", "maintain", "--run",
                              data["run_id"], "--json", key=caller_key(root))
    assert code == 0, out + err
    dropped = gate_sweep.sweep_data(root, data["run_id"])
    assert dropped == []
