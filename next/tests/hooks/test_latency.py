"""Gate latency: what a tool call pays for the launch, the median of twenty
warm launches under the bound in force (120 ms on macOS, 250 ms on Linux,
400 ms on a hosted runner of either system) (hooks.md 2.4; the plan's
test_gate_latency).

The measurement is sensitive to machine load: a failure while other builders
run is not a finding until it repeats on a quiet machine (ORDER.md 2). A
person's machine holds the bound of its system, read alone on a quiet
machine at a wave's close: 120 ms on macOS, where the bound was first
measured, and 250 ms on Linux (ruled by the orchestrating session
2026-12-04: on the widening's Linux worker of 128 threads, the median of
twenty warm launches read 162 to 178 ms in eight rounds at half load, and
the quickest single launch of 160 read 145 ms, so that machine never
reaches 120 ms). A GitHub hosted runner of either system holds the ceiling
of 400 ms instead (CI-5, ruled by the orchestrating session 2026-12-02).

What is measured is the warm launch, the cost a session pays per call
(ORCH-151): the launcher's bytecode cache is written (``PYTHONPYCACHEPREFIX``
under the project's cache folder), so a launch imports the runner from the
cache and not as a fresh compilation of the whole package. One launch runs
first, unwritten into the readings, to fill the cache. Readings by kind —
uncached, the older arrangement with the bytecode switch forced on:
186 ms (ubuntu py3.11), 268 ms (ubuntu py3.15) and 261 ms (macOS py3.15) in
run 46810807935, then 456 ms (macOS py3.11 of run 46950733850, over the
ceiling then); measured on the widening's machine at a load average of 427,
the uncached median 1183 ms against the cached median 287 ms. The warm
readings of the hosted run of the commit that lands are its measurement."""

from __future__ import annotations

import json
import os
import statistics
import sys
import time
from pathlib import Path

from tests.hooks import runner_helpers as helpers
from tests.hooks._helpers import PLUGIN
from tests.hooks.test_runner import bash_call

LIMIT_MS = 120.0
LINUX_LIMIT_MS = 250.0
HOSTED_LIMIT_MS = 400.0
RUNS = 20

# The shipped tree the post-run walk of test_gate_latency sweeps for
# bytecode (ORCH-151): the plugin tree under next/, one module-level name so
# the round's test in tests/unit holds the same two facts of the same
# directory — that it exists, and that the launcher stands under it.
SHIPPED_PLUGIN_TREE = PLUGIN


def launch_environment(project: Path) -> dict:
    """The environment of this test's launches (ORCH-151): the bytecode
    switch carried empty — which a child reads as unset, so the launcher's
    own cache (``PYTHONPYCACHEPREFIX`` under the project's cache folder) is
    written and a launch imports from it — and the launcher keeps every
    file under that folder, so no bytecode stands beside a source."""
    return {
        "PYTHONDONTWRITEBYTECODE": "",
        "VSDD_EVENTS_DIR": str(project / "events"),
    }


def hosted(environ=os.environ) -> bool:
    """True exactly where the environment's ``GITHUB_ACTIONS`` carries
    ``true``: no other value and no other spelling counts (CI-5)."""
    return environ.get("GITHUB_ACTIONS") == "true"


def on_linux(platform) -> bool:
    """True exactly where ``platform``, a value of ``sys.platform``, is
    ``linux``: no other value and no other spelling counts (the ruling of
    2026-12-04)."""
    return platform == "linux"


def local_limit_ms(platform) -> float:
    """The bound of a person's machine on the system ``platform`` (a value
    of ``sys.platform``): 250 ms on Linux, 120 ms on every other system
    (the ruling of 2026-12-04)."""
    return LINUX_LIMIT_MS if on_linux(platform) else LIMIT_MS


def limit_ms(environ, platform) -> float:
    """The bound in force for the environment ``environ`` on the system
    ``platform``: the hosted ceiling of 400 ms exactly where the
    environment's ``GITHUB_ACTIONS`` carries ``true``, on either system
    (CI-5); on every other machine the bound of its system."""
    return HOSTED_LIMIT_MS if hosted(environ) else local_limit_ms(platform)


def median_under(durations, bound_ms: float) -> tuple[float, bool]:
    """The verdict on a list of durations against a bound: their median, and
    whether the median holds under it."""
    median = statistics.median(durations)
    return median, median < bound_ms


def test_gate_latency(tmp_path):
    project = helpers.make_project(tmp_path)
    payload = json.dumps(bash_call(project, "echo hi"))

    from tests.hooks._helpers import LAUNCH_SH

    environment = launch_environment(project)
    # the cache is filled first: the launches measured are warm, the cost a
    # tool call pays, not a first compilation of the package (ORCH-151)
    warm = helpers.launch(
        "sh", LAUNCH_SH, ["hook", "gate"], project,
        stdin_text=payload, env=environment,
    )
    assert warm.returncode == 0, warm.stderr

    durations = []
    for _ in range(RUNS):
        started = time.perf_counter()
        result = helpers.launch(
            "sh", LAUNCH_SH, ["hook", "gate"], project,
            stdin_text=payload, env=environment,
        )
        durations.append((time.perf_counter() - started) * 1000)
        assert result.returncode == 0, result.stderr

    # the launcher's cache took the tree: no bytecode stands beside a source
    assert not list(project.rglob("__pycache__")), "bytecode beside a source"
    assert SHIPPED_PLUGIN_TREE.is_dir(), (
        "the shipped plugin tree of the bytecode walk is missing")
    # the launcher must stand UNDER the walked tree, not merely exist:
    # checking existence alone made the message name a place it never
    # verified (ci2-tests-r2-C1-1)
    assert SHIPPED_PLUGIN_TREE in LAUNCH_SH.parents and LAUNCH_SH.is_file(), \
        "no launcher under the shipped plugin tree"
    assert not list(SHIPPED_PLUGIN_TREE.rglob("__pycache__")), (
        "bytecode beside a source")

    bound = limit_ms(os.environ, sys.platform)
    median, under = median_under(durations, bound)
    assert under, (
        f"median gate launch {median:.0f} ms over {RUNS} runs, "
        f"bound {bound:.0f} ms"
    )
