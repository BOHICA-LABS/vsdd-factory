"""The cross test of ``gate-guard`` above ``session-rules`` (plan widen wave
1, gate-guard.md, x1 to x3; promise P10 of ``wave-1/ORDER.md`` 6.1).

Written against the promise, which the provider builds: ``vsdd explain <id>``
and ``--last`` answer for a block of the rule with the keys ``rule``, ``code``,
``reason`` and ``fix``; ``vsdd rules`` lists the rule with ``strength``
``locked``; ``vsdd hooks selftest`` runs each gate module's
``SELFTEST_CASES`` and reports the case ``blocked``. A block's ``More: vsdd
explain <id>`` line works for a caller whose row holds the group ``read``.

This file first runs when this unit is stacked above ``session-rules``: a
plain run here leaves ``tests/cross`` out.
"""

from __future__ import annotations

import io
import json
import os

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env, bash_call
from vsdd.hooks import registry
from vsdd.cli.dispatch import main as dispatch_main

ROW = {row.id: row for row in registry.RULES}["gate-guard"]

IMPLEMENTER = "vsdd-factory:implementer"


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    return helpers.make_project(tmp_path_factory.mktemp("gate-guard-cross"))


def _block_and_id(project):
    """One real block of the rule through the hook runner, with its block id
    from the ``More:`` line."""
    payload = bash_call(project, "vsdd decide D-1 yes", agent_type=IMPLEMENTER)
    payload["agent_id"] = "cross-1"
    code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=base_env(project))
    assert code == 10, err
    more = next(line for line in err.splitlines() if line.startswith("More: vsdd explain "))
    return code, more.removeprefix("More: vsdd explain ").strip()


def _dispatch(argv, project):
    out, err = io.StringIO(), io.StringIO()
    code = dispatch_main(
        argv,
        cwd=str(project),
        environ={
            # the process PATH beside the two: ``vsdd hooks selftest`` hands
            # the caller's environment to each case's launcher, which needs
            # an interpreter of the floor to start (session-rules 3.4)
            "PATH": os.environ.get("PATH") or "/usr/bin:/bin",
            "HOME": str(project.parent),
            "VSDD_EVENTS_DIR": str(project / "events"),
        },
        stdout=out,
        stderr=err,
        stdin_tty=True,
    )
    return code, out.getvalue(), err.getvalue()


def test_x1_more_line_explains_a_block(project):
    """x1: the More: line of a block works for a caller whose row holds the
    group ``read``: ``vsdd explain <id> --json`` answers with the block's four
    keys, as does ``--last``."""
    _code, block_id = _block_and_id(project)
    code, out, err = _dispatch(["explain", block_id, "--json"], project)
    assert code == 0, err
    answer = json.loads(out)
    assert answer["rule"] == "gate-guard"
    assert answer["code"] == "person_only"
    assert answer["reason"]
    assert answer["fix"]
    last_code, last_out, last_err = _dispatch(["explain", "--last", "--json"], project)
    assert last_code == 0, last_err
    last = json.loads(last_out)
    assert last["rule"] == "gate-guard"
    assert last["code"] == "person_only"


def test_x1b_explain_runs_through_the_hook(project):
    """x1, the read row: ``vsdd explain <id>`` is itself a read command, run
    by the implementer through the full registry."""
    _code, block_id = _block_and_id(project)
    payload = bash_call(project, f"vsdd explain {block_id}", agent_type=IMPLEMENTER)
    payload["agent_id"] = "cross-1"
    code, _out, err = helpers.run_hook(payload, "gate", env=base_env(project))
    assert code == 0, err


def test_x2_rules_lists_the_rule_locked(project):
    """x2: ``vsdd rules`` lists the rule, locked."""
    code, out, err = _dispatch(["rules", "--json"], project)
    assert code == 0, err
    rules = json.loads(out)
    entry = next(
        rule for rule in (rules if isinstance(rules, list) else rules.get("rules", []))
        if rule.get("id") == "gate-guard"
    )
    assert entry.get("strength") == "locked"


def test_x3_selftest_reports_the_case_blocked(project):
    """x3: ``vsdd hooks selftest`` runs the rule's SELFTEST_CASES and reports
    the case blocked."""
    from vsdd.rules.gate_guard import SELFTEST_CASES

    assert SELFTEST_CASES[0]["code"] == "person_only"
    code, out, err = _dispatch(["hooks", "selftest", "--json"], project)
    assert code == 0, err
    text = out or err
    assert "gate-guard" in text
    assert "blocked" in text
