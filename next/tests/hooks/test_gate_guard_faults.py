"""The fault side of the gate-guard rule (plan widen wave 1, gate-guard.md
section 7, f1 to f3): a wall table that does not read blocks loudly, the
shapes of :func:`check`'s answer, and the locked row."""

from __future__ import annotations

import json

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env, bash_call
from vsdd.hooks import policy, registry
from vsdd.hooks.model import Ctx
from vsdd.rules import gate_guard as gg

ROW = {row.id: row for row in registry.RULES}["gate-guard"]

VSDD_PAYLOAD = helpers.payload("PreToolUse/bash-main.json")


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    return helpers.make_project(tmp_path_factory.mktemp("gate-guard-faults"))


# --- f1: the wall table faults block --------------------------------------------------


def _copy_with_walls(tmp_path, walls_text):
    """A launch copy whose shipped walls.toml is replaced."""
    _launch, plugin = helpers.launch_copy(tmp_path)
    walls = plugin / "py" / "vsdd" / "policy" / "walls.toml"
    if walls_text is None:
        walls.unlink()
    else:
        walls.write_text(walls_text, encoding="utf-8")
    return plugin / "py" / "launch.sh"


def _launch(project, launch_sh, tmp_path, payload=None):
    from tests.hooks._helpers import INTERPRETERS

    if payload is None:
        payload = dict(VSDD_PAYLOAD)
        payload["tool_input"] = {"command": "vsdd status"}
    payload["cwd"] = str(project)
    return helpers.launch(
        INTERPRETERS["sh"], launch_sh, ["hook", "gate"], project,
        stdin_text=json.dumps(payload),
        env={"VSDD_EVENTS_DIR": str(project / ".factory" / "local" / "events")},
    )


def test_f1_policy_faults_block(tmp_path):
    """5.1's rows 1 and 2 through a launch copy: a wall table missing or
    malformed blocks the call, naming ``gate-guard/policy_invalid``."""
    project = helpers.make_project(tmp_path / "deleted")
    launch_sh = _copy_with_walls(tmp_path / "c1", None)
    result = _launch(project, launch_sh, tmp_path)
    assert result.returncode == 2, result.stderr
    assert "gate-guard/policy_invalid" in result.stderr, result.stderr

    project = helpers.make_project(tmp_path / "nocallers")
    launch_sh = _copy_with_walls(tmp_path / "c2", 'schema = 1\n[main]\nread_deny = []\n')
    result = _launch(project, launch_sh, tmp_path)
    assert result.returncode == 2, result.stderr
    assert "gate-guard/policy_invalid" in result.stderr, result.stderr

    project = helpers.make_project(tmp_path / "badentry")
    launch_sh = _copy_with_walls(
        tmp_path / "c3",
        'schema = 1\n[callers]\nread = [1]\n',
    )
    result = _launch(project, launch_sh, tmp_path)
    assert result.returncode == 2, result.stderr
    assert "gate-guard/policy_invalid" in result.stderr, result.stderr

    project = helpers.make_project(tmp_path / "absentgroup")
    launch_sh = _copy_with_walls(
        tmp_path / "c4",
        'schema = 1\n[main]\nvsdd = ["read", "nosuch"]\n'
        '[callers]\nread = ["status"]\n',
    )
    result = _launch(project, launch_sh, tmp_path)
    assert result.returncode == 2, result.stderr
    assert "gate-guard/policy_invalid" in result.stderr, result.stderr


def test_f1_file_tools_judge_without_the_table(tmp_path):
    """5.1's row 1, file-tool half: with ``walls.toml`` deleted, a file tool
    reads no table and is still judged — a write into the launched plugin and
    a settings write that switches the hooks off block; a project file meets
    no gate-guard tag."""
    project = helpers.make_project(tmp_path / "filetools")
    launch_sh = _copy_with_walls(tmp_path / "c5", None)
    launched_plugin = launch_sh.parent.parent
    write = helpers.payload("PreToolUse/gate-guard-write.json")

    result = _launch(project, launch_sh, tmp_path, dict(write, tool_input={
        "file_path": str(launched_plugin / "py" / "vsdd" / "zz.py"), "content": "x",
    }))
    assert result.returncode == 2, result.stderr
    assert "gate-guard/plugin_write" in result.stderr, result.stderr

    result = _launch(project, launch_sh, tmp_path, dict(write, tool_input={
        "file_path": str(project / ".claude" / "settings.json"),
        "content": '{"disableAllHooks": true}',
    }))
    assert result.returncode == 2, result.stderr
    assert "gate-guard/settings_disables" in result.stderr, result.stderr

    result = _launch(project, launch_sh, tmp_path, dict(write, tool_input={
        "file_path": str(project / "src" / "x.md"), "content": "x",
    }))
    # other rules crash on the missing table (fail closed); this rule, which
    # reads no table on a file tool, stays silent
    assert "gate-guard/" not in result.stderr, result.stderr


def test_f1_row_faults_raise_naming_the_key():
    """5.1's row 2, decided in-process: each fault raises PolicyInvalid
    naming the key."""
    callers = {
        "callers": {
            "read": ["status"],
            "pipeline": ["survey"],
        }
    }
    row = policy.PolicyRow("probe", {"vsdd": ["read"]}, False)
    call = gg.ToolCall(("status",), (), "", False)
    # a group the row names absent
    with pytest.raises(policy.PolicyInvalid, match="nosuch"):
        gg.decide_tool_call(
            call, policy.PolicyRow("probe", {"vsdd": ["nosuch"]}, False), callers
        )
    # the vsdd key of the row no list of strings
    with pytest.raises(policy.PolicyInvalid, match="vsdd"):
        gg.decide_tool_call(
            call, policy.PolicyRow("probe", {"vsdd": "read"}, False), callers
        )
    # an entry that is not a non-empty string
    with pytest.raises(policy.PolicyInvalid, match="read"):
        gg.decide_tool_call(
            call, row, {"callers": {"read": ["status", ""]}}
        )
    # no [callers] table, or no table at all: the message names the missing
    # table, exactly — a missing table read as {} would raise the group
    # fault instead, whose text this match does not accept
    with pytest.raises(policy.PolicyInvalid, match=r"has no \[callers\] table"):
        gg.decide_tool_call(call, row, {})
    with pytest.raises(policy.PolicyInvalid, match=r"has no \[callers\] table"):
        gg.decide_tool_call(call, row, {"callers": ["read"]})


def test_f1_tool_only_flag_validated():
    with pytest.raises(policy.PolicyInvalid, match="tool_only"):
        gg._tool_only_flag(policy.PolicyRow("probe", {"tool_only": "yes"}, False))
    assert gg._tool_only_flag(policy.PolicyRow("probe", {}, False)) is False
    assert gg._tool_only_flag(policy.PolicyRow("probe", {"tool_only": True}, False)) is True


# --- f2: the shapes of the answer ---------------------------------------------------------


def test_f2_check_paths(project, tmp_path):
    """3.1: ``None`` when nothing blocks, also for 5.1's row 3; and one
    block per code at most, in ``CODES`` order."""
    ctx = Ctx({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {}},
              base_env(project), "gate", str(project))
    assert gg.check(ctx, None) is None  # a Bash call with no string command

    ctx = Ctx({"hook_event_name": "PreToolUse", "tool_name": "Write", "tool_input": {"content": "x"}},
              base_env(project), "gate", str(project))
    assert gg.check(ctx, None) is None  # a file tool with no path

    # one of CODES each, in order
    plugin_py = helpers.PLUGIN / "py"
    cmd = (
        "VSDD_A=1 true"
        " && bash -c 'vsdd decide D-1 yes'"
        " && python3 -c \"import vsdd\""
        " && claude config set k v"
        f" && echo hi > {plugin_py / 'vsdd' / 'zz.py'}"
    )
    payload = bash_call(project, cmd)
    code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=base_env(project))
    assert code == 10, err
    found = re_findall_codes(err)
    assert found == [
        "gate-guard/person_only",
        "gate-guard/vsdd_variable",
        "gate-guard/tool_bypass",
        "gate-guard/claude_cli",
        "gate-guard/plugin_write",
    ], err

    # a Bash call nothing applies to: no block at all
    code, _out, err = helpers.run_hook(
        bash_call(project, "grep -rn 'vsdd decide' docs"), "gate", entries=(ROW,),
        env=base_env(project),
    )
    assert code == 0, err


def re_findall_codes(err: str) -> list[str]:
    import re

    return re.findall(r"\[(gate-guard/[a-z_]+) b-", err)


# --- f3: the row, locked and not spike-exempt ------------------------------------------------


def test_f3_row_locked_not_spike_exempt(tmp_path):
    assert ROW.id == "gate-guard"
    assert ROW.kind == "gate" and ROW.fail == "closed" and ROW.locked is True
    assert ROW.spike_exempt is False
    assert ROW.on == (("PreToolUse", ("Edit", "Write", "MultiEdit", "Bash")),)

    # strength advise leaves R1 as it is: the row is locked
    p = helpers.make_project(tmp_path / "locked")
    (p / ".factory" / "factory.toml").write_text(
        'schema = 1\n[hooks.rules.gate-guard]\nstrength = "advise"\n', encoding="utf-8"
    )
    payload = bash_call(p, "vsdd decide D-1 yes")
    code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=base_env(p))
    assert code == 10, err
    assert "gate-guard/person_only" in err, err

    # a spike worktree leaves R1 as it is
    p = helpers.make_project(tmp_path / "spiked", story="spike-probe1")
    worktree = p / ".worktrees" / "spike-probe1"
    payload = bash_call(p, "vsdd decide D-1 yes")
    payload["cwd"] = str(worktree)
    payload["agent_type"] = "vsdd-factory:spike-runner"
    payload["agent_id"] = "spike-1"
    code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=base_env(p))
    assert code == 10, err
    assert "gate-guard/person_only" in err, err
