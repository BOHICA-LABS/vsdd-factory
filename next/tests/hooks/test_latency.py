"""Gate latency: the median of twenty real launches stays under the bound
in force (120 ms on a person's machine, 400 ms on a hosted runner)
(hooks.md 2.4; the plan's test_gate_latency).

The measurement is sensitive to machine load: a failure while other builders
run is not a finding until it repeats on a quiet machine (ORDER.md 2). A
person's machine holds the bound of 120 ms, read alone on a quiet machine at
a wave's close; a GitHub hosted runner holds the ceiling of 400 ms instead
(CI-5, ruled by the orchestrating session 2026-12-02): its readings read 186
to 268 ms in run 46810807935 (ubuntu py3.11 186, ubuntu py3.15 268, macOS
py3.15 261)."""

from __future__ import annotations

import json
import os
import statistics
import time

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env, bash_call

LIMIT_MS = 120.0
HOSTED_LIMIT_MS = 400.0
RUNS = 20


def hosted(environ=os.environ) -> bool:
    """True exactly where the environment's ``GITHUB_ACTIONS`` carries
    ``true``: no other value and no other spelling counts (CI-5)."""
    return environ.get("GITHUB_ACTIONS") == "true"


def limit_ms(environ) -> float:
    """The bound in force for the environment ``environ``: the hosted
    ceiling of 400 ms exactly where its ``GITHUB_ACTIONS`` carries ``true``,
    the local bound of 120 ms on every other machine (CI-5)."""
    return HOSTED_LIMIT_MS if hosted(environ) else LIMIT_MS


def median_under(durations, bound_ms: float) -> tuple[float, bool]:
    """The verdict on a list of durations against a bound: their median, and
    whether the median holds under it."""
    median = statistics.median(durations)
    return median, median < bound_ms


def test_gate_latency(tmp_path):
    project = helpers.make_project(tmp_path)
    payload = json.dumps(bash_call(project, "echo hi"))

    from tests.hooks._helpers import LAUNCH_SH

    durations = []
    for _ in range(RUNS):
        started = time.perf_counter()
        result = helpers.launch(
            "sh", LAUNCH_SH, ["hook", "gate"], project,
            stdin_text=payload, env={"VSDD_EVENTS_DIR": str(project / "events")},
        )
        durations.append((time.perf_counter() - started) * 1000)
        assert result.returncode == 0, result.stderr

    bound = limit_ms(os.environ)
    median, under = median_under(durations, bound)
    assert under, (
        f"median gate launch {median:.0f} ms over {RUNS} runs, "
        f"bound {bound:.0f} ms"
    )
