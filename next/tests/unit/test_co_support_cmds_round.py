"""The close-out batch co-support-cmds: the support commands' findings, each
held by a test — the selftest reply's text naming the emergency switch and
surviving a case fault (WR-session-rules-10), an empty own-pid shim temporary
surviving a refused install (WR-doctor-C1-3), the shim's write fault taking
away the partial copy the call itself created (co-support-cmds-C1-2), the
case root reaching a case at the value level, quote and backslash included
(co-support-cmds-C1-3), and the registry taking a comma in a path, whose
refusal was this batch's regression (WB-observe-6, co-support-cmds-C1-1) —
with the batch's table of breaks held honest.

The explain entries of the round (WR-session-rules-C1-1) are held by
``test_session_rules_explain.py::test_unreadable``, the selftest's already
built halves by ``test_session_rules_selftest.py``, and the doctor package's
import blessing by the spec; this file adds what no existing test guards.
"""

from __future__ import annotations

import argparse
import json
import os
import tempfile
from pathlib import Path

import pytest

from tests.hooks import runner_helpers as helpers
from tests.unit import _doctor_support as sup
from vsdd.doctor import shim
from vsdd.observe import stack

BREAKS = Path(__file__).resolve().parent / "co_support_cmds_breaks.json"

#: Measured on the round's base (df1669a32, 2026-12-01): the registry's
#: shipped gate rows the launcher case tests run beside.
_OFF_SOURCE = (
    "SELFTEST_CASES = ({'code': 'silent', 'payload': {\n"
    "    'hook_event_name': 'PreToolUse', 'tool_name': 'Bash',\n"
    "    'tool_input': {'command': 'echo hi'}, 'session_id': 'selftest',\n"
    "    'cwd': '{root}'}, },)\n\n"
    "def check(ctx, cfg):\n    return None\n"
)

_NUL_SOURCE = (
    "SELFTEST_CASES = ({'code': 'no_red_evidence', 'payload': {\n"
    "    'hook_event_name': 'PreToolUse', 'tool_name': 'Bash',\n"
    "    'tool_input': {'command': 'echo hi'}, 'session_id': 'selftest',\n"
    "    'cwd': '{root}'},\n"
    "    'files': {'a\\0b.txt': 'hello'}},)\n\n"
    "def check(ctx, cfg):\n    return None\n"
)

_NOT_A_DICT_SOURCE = "SELFTEST_CASES = (42,)\n\n" "def check(ctx, cfg):\n    return None\n"

_QUOTED_ROOT_SOURCE = (
    "SELFTEST_CASES = ({'code': 'silent', 'payload': {\n"
    "    'hook_event_name': 'PreToolUse', 'tool_name': 'Bash',\n"
    "    'tool_input': {'command': 'echo hi'}, 'session_id': 'selftest',\n"
    "    'cwd': '{root}'}, },)\n\n"
    "def check(ctx, cfg):\n    return None\n"
)


def _env(extra: dict | None = None) -> dict:
    """The caller's environment without the test run's PYTHONPATH: the
    launcher child must resolve the plugin copy, not this process's modules."""
    environment = dict(os.environ)
    environment.pop("PYTHONPATH", None)
    environment.update(extra or {})
    return environment


def _row(rule_id: str, module: str) -> object:
    from vsdd.hooks.model import RuleEntry

    return RuleEntry(
        id=rule_id,
        on=(("PreToolUse", ("Bash",)),),
        kind="gate",
        fail="closed",
        module=module,
    )


class _Inv:
    """The slice of the dispatcher's invocation ``cmd_hooks._run`` reads."""

    def __init__(self, plugin_root, environ):
        self.plugin_root = plugin_root
        self.environ = environ


def test_off_switch_named_in_the_reply_text(tmp_path, monkeypatch):
    """WR-session-rules-10.2: with ``VSDD_FACTORY_HOOKS=off`` the text
    answer's FAIL line names the switch — each case's own detail rides the
    gate's FAIL line — and does not stay a JSON-only fact."""
    helpers.rule_module("co_off_switch", _OFF_SOURCE)
    launch, plugin = helpers.launch_copy(tmp_path / "copy", rules=[
        ({"id": "co-off", "on": (("PreToolUse", ("Bash",)),), "kind": "gate",
          "fail": "closed", "module": "vsdd.rules.co_off_switch"}, _OFF_SOURCE),
    ])

    from vsdd.cli import cmd_hooks
    from vsdd.hooks import registry

    # ``_run`` runs the process's own registry: one fixture gate is the run.
    monkeypatch.setattr(registry, "RULES", (_row("co-off", "vsdd.rules.co_off_switch"),))
    inv = _Inv(plugin, _env({"VSDD_FACTORY_HOOKS": "off"}))
    reply = cmd_hooks._run(inv, argparse.Namespace())
    assert reply.ok is False
    assert reply.code == 1
    line = next(one for one in reply.text.splitlines() if one.startswith("co-off: "))
    assert line.startswith("co-off: FAIL not_blocked")
    assert "VSDD_FACTORY_HOOKS=off" in line, reply.text


def test_module_case_that_is_no_dict(tmp_path):
    """WR-session-rules-10.3: a fixture module whose case is no mapping is
    that gate's one ``launch_failed`` case with the mapping check's word,
    not a crash of the command."""
    helpers.rule_module("co_not_a_dict", _NOT_A_DICT_SOURCE)
    launch, plugin = helpers.launch_copy(tmp_path / "copy", rules=[
        ({"id": "co-dict", "on": (("PreToolUse", ("Bash",)),), "kind": "gate",
          "fail": "closed", "module": "vsdd.rules.co_not_a_dict"}, _NOT_A_DICT_SOURCE),
    ])

    from vsdd.cli import cmd_hooks

    result, code = cmd_hooks.selftest(
        plugin, _env(), rules=(_row("co-dict", "vsdd.rules.co_not_a_dict"),)
    )
    assert code == 1
    gate = [one for one in result["gates"] if one["id"] == "co-dict"]
    assert gate and gate[0]["status"] == "launch_failed"
    assert "a case must be a mapping" in gate[0]["detail"]
    case = [one for one in result["cases"] if one["rule"] == "co-dict"]
    assert case and case[0]["status"] == "launch_failed" and case[0]["code"] == "launch_failed"


def test_case_prepare_fault_is_one_launch_failed(tmp_path):
    """WR-session-rules-10.3: a case that passes the module's own check but
    whose project cannot be prepared — a NUL byte in a file path, which the
    check lets through and the filesystem refuses — is one
    ``launch_failed`` case carrying the error, never a crash (5.1)."""
    helpers.rule_module("co_nul_path", _NUL_SOURCE)
    launch, plugin = helpers.launch_copy(tmp_path / "copy", rules=[
        ({"id": "co-nul", "on": (("PreToolUse", ("Bash",)),), "kind": "gate",
          "fail": "closed", "module": "vsdd.rules.co_nul_path"}, _NUL_SOURCE),
    ])

    from vsdd.cli import cmd_hooks

    result, code = cmd_hooks.selftest(
        plugin, _env(), rules=(_row("co-nul", "vsdd.rules.co_nul_path"),)
    )
    assert code == 1
    case = [one for one in result["cases"] if one["rule"] == "co-nul"]
    assert case and case[0]["status"] == "launch_failed"
    assert "cannot prepare the case project" in case[0]["detail"]
    gate = [one for one in result["gates"] if one["id"] == "co-nul"]
    assert gate and gate[0]["status"] == "launch_failed"


def test_empty_own_pid_tmp_survives_a_refused_install(tmp_path):
    """WR-doctor-C1-3: an empty ``.vsdd-<own pid>.tmp`` that stood before the
    install is not the install's file — the install refuses (Errno 17) and
    the empty file stays; the sweep of 5.2 takes only a non-empty prefix."""
    home = sup.make_home(tmp_path)
    target = shim.path_of({"HOME": str(home)})
    scratch = target.parent / f".vsdd-{os.getpid()}.tmp"
    scratch.write_bytes(b"")
    with pytest.raises(shim.Refuse):
        shim.install({"HOME": str(home)})
    assert not target.exists(), "no shim went in place under a refusal"
    assert scratch.exists(), "the empty temp this call did not create stays"


def test_registry_registers_a_comma(tmp_path):
    """WB-observe-6, co-support-cmds-C1-1: a path with a comma registers —
    a registered path never enters the ownership lookup's comma-joined join
    (D11's list is the plugin's compose base and the override under ``$HOME``)
    — and the entry classifies ``mounted`` like any other; a legacy entry
    that carries one keeps its right to be dropped."""
    cfg = tmp_path
    registry = stack.registry_path(cfg)
    registry.write_bytes(b"")
    project = tmp_path / "a,b" / "project"
    (project / ".factory").mkdir(parents=True)
    (project / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    line = str(project)
    assert stack.write_registry_line(cfg, [], add=line, drop=None) is True
    entries = stack.registry_entries(stack.read_registry(cfg))
    assert entries == [line], entries
    mounted, rows = stack.classify(entries)
    assert mounted == [project], mounted
    assert rows == [{"path": line, "name": stack.safe_name(project), "state": "mounted"}], rows
    assert stack.write_registry_line(
        cfg, stack.read_registry(cfg), add=None, drop=line
    ) is True, "a legacy comma entry keeps its right to be dropped"
    assert stack.registry_entries(stack.read_registry(cfg)) == []


def test_write_fault_takes_the_partial_copy(tmp_path, monkeypatch):
    """co-support-cmds-C1-2: a write fault takes away the partial copy the
    call itself created — the ``own = True`` mark — so no
    ``.vsdd-<own pid>.tmp`` stands beside the target and the target is
    absent; a later install's sweep is not what reclaims it here."""
    home = sup.make_home(tmp_path)
    target = shim.path_of({"HOME": str(home)})

    def raise_replace(source, destination):
        raise OSError("the replacement fails")

    monkeypatch.setattr(os, "replace", raise_replace)
    with pytest.raises(shim.Refuse):
        shim.install({"HOME": str(home)})
    scratch = target.parent / f".vsdd-{os.getpid()}.tmp"
    assert not scratch.exists(), "the partial copy this call created goes"
    assert not target.exists(), "no shim went in place under a refusal"


def test_case_prepares_under_a_quoted_root(tmp_path, monkeypatch):
    """co-support-cmds-C1-3: the case root reaches a case at the value level
    — a temporary directory whose name holds a double quote and a backslash
    prepares the case project, and the case is judged, never reported as a
    prepare fault of the project."""
    helpers.rule_module("co_quoted_root", _QUOTED_ROOT_SOURCE)
    launch, plugin = helpers.launch_copy(tmp_path / "copy", rules=[
        ({"id": "co-quota", "on": (("PreToolUse", ("Bash",)),), "kind": "gate",
          "fail": "closed", "module": "vsdd.rules.co_quoted_root"}, _QUOTED_ROOT_SOURCE),
    ])

    quoted = tmp_path / 'di"r\\tmp'  # a double quote and a backslash in the name
    quoted.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(quoted))

    from vsdd.cli import cmd_hooks

    result, code = cmd_hooks.selftest(
        plugin, _env(), rules=(_row("co-quota", "vsdd.rules.co_quoted_root"),)
    )
    case = [one for one in result["cases"] if one["rule"] == "co-quota"]
    assert case, "the rule's own case ran"
    assert case[0]["status"] == "not_blocked", case[0]
    assert "cannot prepare the case project" not in case[0]["detail"], case[0]


def test_breaks_table_holds_its_old_texts():
    """Every break of the round's table names a file of this tree, an ``old``
    that stands in it exactly once and differs from the break, and tests it
    names by id — so the round's measure (rewrite/tools/run_breaks.py) can
    apply, judge and revert each entry."""
    root = Path(__file__).resolve().parents[3]
    for entry in json.loads(BREAKS.read_text(encoding="utf-8")):
        source = (root / entry["file"]).read_text(encoding="utf-8")
        assert source.count(entry["old"]) == 1, f"{entry['id']}: old stands once"
        assert entry["old"] != entry["new"], entry["id"]
        assert entry["tests"], f"{entry['id']}: names tests"
