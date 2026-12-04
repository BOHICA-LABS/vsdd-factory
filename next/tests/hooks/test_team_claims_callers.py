"""The caller rows the claims unit owns (D33-4's part by name; plan
widen/wave-4/team-claims.md 3.7, the ``g`` row of section 7):
``claim take`` is person-only for every caller, ``vsdd status`` passing
first; ``claim release`` passes the main session's author grant, not an
implementer. And the spec table's tie with the tool's rows."""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env, bash_call
from vsdd.hooks import registry

ROW = {row.id: row for row in registry.RULES}["gate-guard"]

SPEC_CALLERS = Path(__file__).resolve().parents[3] \
    / "rewrite" / "spec" / "tables" / "callers.toml"


@pytest.fixture()
def project(tmp_path_factory):
    """One factory project for the module's hook calls."""
    return helpers.make_project(tmp_path_factory.mktemp("claims-callers"))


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


def test_main_session_passes_status_before_the_person_only(project):
    code, err = run("vsdd status", project=project)
    assert code == 0, err


@pytest.mark.parametrize("agent_type", ["", "impl-1"])
def test_claim_take_is_person_only_for_every_caller(agent_type, project):
    # claim take is on the person-only list: refused from a tool call,
    # the main session's included, and vsdd status passing first
    code, err = run("vsdd status", agent_type, project=project)
    assert code == 0, err
    code, err = run("vsdd claim take spec -- note", agent_type, project=project)
    assert code != 0, err
    assert "person" in err.lower() or "human" in err.lower()


def test_claim_release_passes_main(project):
    # claim release is in the author row's list: the main session passes
    code, err = run("vsdd claim release spec", project=project)
    assert code == 0, err


def test_implementer_cannot_claim_release(project):
    code, err = run("vsdd claim release spec", "impl-1", project=project)
    assert code != 0, err


def test_callers_spec_table_holds_the_two_rows():
    # the spec's tables/callers.toml is the design copy of the shipped
    # rows, held equal here (the s4 tie of the gate-guard plan): the
    # person-only list names claim take; the author row of the wall table
    # names claim release
    with open(SPEC_CALLERS, "rb") as handle:
        spec = tomllib.load(handle)
    assert "claim take" in spec["HUMAN_ONLY"]
    from vsdd.policy import load as load_policy

    assert "claim release" in load_policy("walls")["callers"]["author"]
