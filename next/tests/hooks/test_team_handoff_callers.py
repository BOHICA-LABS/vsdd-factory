"""The caller row the hand-off unit owns (D33-4's part by name; plan
widen/wave-5/team-handoff.md 7, ``g:release``): ``vsdd claim release``
passes the main session's author grant, an implementer and a reviewer do
not, and ``vsdd status`` passing first is the blocked twin. And the spec
table's tie with the tool's row. The claims unit's file holds the
``claim take`` rows alone."""

from __future__ import annotations

import pytest

from tests.design import design_path
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env, bash_call
from vsdd.hooks import registry

ROW = {row.id: row for row in registry.RULES}["gate-guard"]


@pytest.fixture()
def project(tmp_path_factory):
    """One factory project for the module's hook calls."""
    return helpers.make_project(tmp_path_factory.mktemp("handoff-callers"))


def run(cmd: str, agent_type: str = "", project=None):
    """One gate call of the unit's row in a factory project."""
    payload = bash_call(project, cmd)
    if agent_type:
        payload["agent_type"] = agent_type
        payload["agent_id"] = "agent-1"
    else:
        payload.pop("agent_type", None)
        payload.pop("agent_id", None)
    code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,),
                                       env=base_env(project))
    return code, err


@pytest.mark.parametrize("agent_type", ["", "impl-1", "review-1"])
def test_status_passes_before_the_release_call(agent_type, project):
    # the blocked twin first: vsdd status passes for every caller
    code, err = run("vsdd status", agent_type, project=project)
    assert code == 0, err


@pytest.mark.parametrize("agent_type", ["", "impl-1", "review-1"])
def test_claim_release_by_caller(agent_type, project):
    # claim release is in the author row's list: the main session passes,
    # an implementer or a reviewer does not (the main call is last, after
    # the status twin ran)
    code, err = run("vsdd claim release spec", agent_type, project=project)
    if agent_type == "":
        assert code == 0, err
    else:
        assert code != 0, err


def test_callers_spec_table_holds_the_row():
    # the spec's tables/callers.toml is the design copy of the shipped
    # rows, held equal here: the author row of the wall table names
    # claim release, and the design's person-only list does not hold it
    import tomllib

    with open(design_path("tables/callers.toml"), "rb") as handle:
        spec = tomllib.load(handle)
    from vsdd.policy import load as load_policy

    assert "claim release" in load_policy("walls")["callers"]["author"]
    assert "claim release" not in spec["HUMAN_ONLY"]
