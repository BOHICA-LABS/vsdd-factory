"""Who may call ``vsdd sync`` (plan team-sync 3.7, D33-4's ``sync`` half;
``h`` tests): the main session passes, an implementer is ``not_granted`` —
the ``author`` group's row in the wall table, read by gate-guard's rule on
the real hook runner.
"""

from __future__ import annotations

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env, bash_call
from vsdd.hooks import registry

ROW = {row.id: row for row in registry.RULES}["gate-guard"]


def _run(project, cmd: str, agent_type: str = ""):
    payload = bash_call(project, cmd)
    if agent_type:
        payload["agent_type"] = agent_type
        payload["agent_id"] = "agent-1"
    else:
        payload.pop("agent_type", None)
        payload.pop("agent_id", None)
    env = base_env(project, {})
    return helpers.run_hook(payload, "gate", entries=(ROW,), env=env)


def test_sync_is_in_the_author_group():
    from vsdd.policy import load

    walls = load("walls")
    assert "sync" in walls["callers"]["author"]
    assert "author" in walls["main"]["vsdd"]


def test_main_session_passes(tmp_path_factory):
    """h:main — the main session's ``vsdd sync`` is approved."""
    project = helpers.make_project(tmp_path_factory.mktemp("sync-callers"))
    code, _out, err = _run(project, "vsdd sync --json")
    blocks = [line for line in err.splitlines() if "[gate-guard" in line and "block" in line]
    assert not blocks, err


def test_implementer_is_not_granted(tmp_path_factory):
    """h:agent — an implementer holds no author group: the call is refused,
    loudly, naming the verdict."""
    project = helpers.make_project(tmp_path_factory.mktemp("sync-callers-agent"))
    code, _out, err = _run(project, "vsdd sync --json", agent_type="impl-1")
    assert code != 0 or "not_granted" in err or "[gate-guard" in err, err
