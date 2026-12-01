"""The floor run's own rule (D6, finder WR-team-sync-14): under
``VSDD_GIT_FLOOR=1`` a skip is a failure — every fact must run in the
git-floor job, the sshd leg included, so the job cannot go green over a
fact that quietly did not run."""

from __future__ import annotations

import os

import pytest


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """A skip is failed before the session counts it (finding
    WR-team-sync-14: the old ``logreport`` rewrite came after the
    counters, and the run still ended ``1 skipped``, exit 0)."""
    outcome = yield
    if os.environ.get("VSDD_GIT_FLOOR") != "1":
        return
    report = outcome.get_result()
    if report.skipped and report.when in ("call", "setup"):
        report.longrepr = (
            "a skip is a failure under the git floor: "
            f"{item.nodeid} did not run"
        )
        report.outcome = "failed"
