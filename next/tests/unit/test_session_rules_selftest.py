"""``vsdd hooks selftest`` (plan 3.4, 3.6): the shipped cases block through
the real launcher, a case that does not block, an uncovered gate, the
environment faults, the temporary project's teardown, and a module's own
``SELFTEST_CASES``."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from tests.hooks import runner_helpers as helpers
from tests.unit._repo import make_project

PY = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py"


def _env(extra: dict | None = None) -> dict:
    """The caller's environment without the test run's PYTHONPATH: an
    installed plugin is imported from its own tree, and the launcher child
    must resolve its copy, not the module the test process imported."""
    environment = dict(os.environ)
    environment.pop("PYTHONPATH", None)
    environment.update(extra or {})
    return environment


def vsdd(*args, cwd, env=None):
    return subprocess.run(
        [sys.executable, "-B", str(PY / "cli.py"), *args],
        cwd=str(cwd), capture_output=True, text=True, env=_env(env), timeout=300,
    )


def _rules(*rows: dict):
    """The copy's rule table as the test told ``launch_copy``: the fixture
    rows beside the shipped ones, the same objects in both calls."""
    from vsdd.hooks import registry as _registry
    from vsdd.hooks.model import RuleEntry

    def build(spec):
        fields = dict(spec)
        module = fields.pop("module")
        fields["module"] = module.replace("vsdd.rules.", "vsdd.rules.")
        return RuleEntry(**fields)

    return tuple(_registry.RULES) + tuple(build(row) for row in rows)


def test_shipped_cases(tmp_path):
    """Outside a project: every shipped case is ``blocked``, no gate is
    uncovered, and the shipped case table ties each case's code to the rule's
    block. The break of the plan's row: change one case's code and the run
    fails."""
    result = vsdd("hooks", "selftest", "--json", cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["confirmed"] == data["gates"] > 0
    assert data["uncovered"] == []
    codes = {(case["rule"], case["code"]) for case in data["cases"]}
    assert ("merge-guard", "commit_on_guarded") in codes
    assert ("tests-first", "no_red_evidence") in codes
    assert ("step-results", "not_shipped_run") in codes
    assert all(case["status"] == "blocked" for case in data["cases"])

    # The case table of the unit (3.6) is what ran: the fenced slice rules'
    # three, held to the codes the plan names.
    from vsdd.hooks import registry

    shipped = {(case.rule, case.code) for case in registry.SELFTEST}
    assert shipped == {("merge-guard", "commit_on_guarded"),
                       ("tests-first", "no_red_evidence"),
                       ("step-results", "not_shipped_run")}


def test_not_blocked(tmp_path):
    """A gate whose case does not block (exit 0) fails the run and says so;
    with the emergency switch off, the detail names it."""
    project = make_project(tmp_path)
    helpers.rule_module("no_op", (
        "SELFTEST_CASES = ({'code': 'silent', 'payload': {\n"
        "    'hook_event_name': 'PreToolUse', 'tool_name': 'Bash',\n"
        "    'tool_input': {'command': 'echo hi'}, 'session_id': 'selftest',\n"
        "    'cwd': '{root}'}, },)\n\n"
        "def check(ctx, cfg):\n    return None\n"))
    launch, plugin = helpers.launch_copy(tmp_path / "copy", rules=[
        ({"id": "no-op", "on": (("PreToolUse", ("Bash",)),), "kind": "gate",
          "fail": "closed", "module": "vsdd.rules.no_op"},
         Path("tests/noop-placeholder").read_text() if False else
         "SELFTEST_CASES = ({'code': 'silent', 'payload': {\n"
         "    'hook_event_name': 'PreToolUse', 'tool_name': 'Bash',\n"
         "    'tool_input': {'command': 'echo hi'}, 'session_id': 'selftest',\n"
         "    'cwd': '{root}'}, },)\n\n"
         "def check(ctx, cfg):\n    return None\n"),
    ])

    from vsdd.cli import cmd_hooks

    result, code = cmd_hooks.selftest(
        plugin, _env(),
        rules=_rules({"id": "no-op", "on": (("PreToolUse", ("Bash",)),), "kind": "gate",
                      "fail": "closed", "module": "vsdd.rules.no_op"}))
    assert code == 1
    noop = [gate for gate in result["gates"] if gate["id"] == "no-op"]
    assert noop and noop[0]["status"] == "not_blocked"

    # The emergency switch: the case does not block and the detail says why —
    # in the case record and in the gate's FAIL line (WR-review 10.2).
    result, code = cmd_hooks.selftest(
        plugin, _env({"VSDD_FACTORY_HOOKS": "off"}),
        rules=_rules({"id": "no-op", "on": (("PreToolUse", ("Bash",)),), "kind": "gate",
                      "fail": "closed", "module": "vsdd.rules.no_op"}))
    assert code == 1
    cases = [case for case in result["cases"] if case["rule"] == "no-op"]
    assert cases and "VSDD_FACTORY_HOOKS=off" in cases[0]["detail"]
    noop_gate = [gate for gate in result["gates"] if gate["id"] == "no-op"]
    assert noop_gate and "VSDD_FACTORY_HOOKS=off" in noop_gate[0]["detail"]


def test_uncovered(tmp_path):
    """A gate row with neither module cases nor table rows is uncovered; exit
    1, the id named. A module's own ``SELFTEST_CASES`` is what runs (3.6)."""
    project = make_project(tmp_path)
    helpers.rule_module("bare_gate", "def check(ctx, cfg):\n    return None\n")
    launch, plugin = helpers.launch_copy(tmp_path / "copy", rules=[
        ({"id": "bare-gate", "on": (("PreToolUse", ("Bash",)),), "kind": "gate",
          "fail": "closed", "module": "vsdd.rules.bare_gate"},
         "def check(ctx, cfg):\n    return None\n"),
    ])
    from vsdd.cli import cmd_hooks

    result, code = cmd_hooks.selftest(
        plugin, _env(),
        rules=_rules({"id": "bare-gate", "on": (("PreToolUse", ("Bash",)),), "kind": "gate",
                      "fail": "closed", "module": "vsdd.rules.bare_gate"}))
    assert code == 1
    assert "bare-gate" in result["uncovered"]
    shipped_rules = {case["rule"] for case in result["cases"]}
    assert "bare-gate" not in shipped_rules

    # With the module carrying its own case, the gate is confirmed:
    _SRC = (
        "from vsdd.hooks.model import Block\n\n"
        "SELFTEST_CASES = ({'code': 'too_bare', 'payload': {\n"
        "    'hook_event_name': 'PreToolUse', 'tool_name': 'Bash',\n"
        "    'tool_input': {'command': 'echo hi'}, 'session_id': 'selftest',\n"
        "    'cwd': '{root}'}, },)\n\n"
        "def check(ctx, cfg):\n    return Block('too_bare', 'no', 'fix')\n"
    )
    helpers.rule_module("cased_gate", _SRC)
    launch2, plugin2 = helpers.launch_copy(tmp_path / "copy2", rules=[
        ({"id": "cased-gate", "on": (("PreToolUse", ("Bash",)),), "kind": "gate",
          "fail": "closed", "module": "vsdd.rules.cased_gate"}, _SRC),
    ])
    result, code = cmd_hooks.selftest(
        plugin2, _env(),
        rules=_rules({"id": "cased-gate", "on": (("PreToolUse", ("Bash",)),),
                      "kind": "gate", "fail": "closed",
                      "module": "vsdd.rules.cased_gate"}))
    assert code == 0, result
    cased = [gate for gate in result["gates"] if gate["id"] == "cased-gate"]
    assert cased and cased[0]["status"] == "blocked"


def test_module_cases(tmp_path):
    """A module case whose payload blocks with another rule's tag is
    ``wrong_block`` (exit 2, another tag)."""
    helpers.rule_module("mislag", (
        "from vsdd.hooks.model import Block\n\n"
        "SELFTEST_CASES = ({'code': 'want_me', 'payload': {\n"
        "    'hook_event_name': 'PreToolUse', 'tool_name': 'Bash',\n"
        "    'tool_input': {'command': 'echo hi'}, 'session_id': 'selftest',\n"
        "    'cwd': '{root}'}, },)\n\n"
        "def check(ctx, cfg):\n    return Block('got_me', 'no')\n"))
    launch, plugin = helpers.launch_copy(tmp_path / "copy", rules=[
        ({"id": "mislag", "on": (("PreToolUse", ("Bash",)),), "kind": "gate",
          "fail": "closed", "module": "vsdd.rules.mislag"},
         "from vsdd.hooks.model import Block\n\n"
         "SELFTEST_CASES = ({'code': 'want_me', 'payload': {\n"
         "    'hook_event_name': 'PreToolUse', 'tool_name': 'Bash',\n"
         "    'tool_input': {'command': 'echo hi'}, 'session_id': 'selftest',\n"
         "    'cwd': '{root}'}, },)\n\n"
         "def check(ctx, cfg):\n    return Block('got_me', 'no')\n"),
    ])
    from vsdd.cli import cmd_hooks

    result, code = cmd_hooks.selftest(
        plugin, _env(),
        rules=_rules({"id": "mislag", "on": (("PreToolUse", ("Bash",)),), "kind": "gate",
                      "fail": "closed", "module": "vsdd.rules.mislag"}))
    assert code == 1
    case = [c for c in result["cases"] if c["rule"] == "mislag"][0]
    assert case["status"] == "wrong_block"


def test_environment(tmp_path, monkeypatch):
    """3.4: the launcher unreadable is exit 2; a case over the time limit is
    ``timeout`` (WR-review 5.6, reached here through a shortened limit), and
    no ``sh`` or no usable temporary directory refuses the whole call."""
    from vsdd.cli import cmd_hooks
    from vsdd.hooks.model import SelfCase

    with pytest.raises(cmd_hooks.Refuse):
        cmd_hooks.selftest(tmp_path / "no-plugin-here", _env())

    plugin = tmp_path / "plugin"
    (plugin / "py").mkdir(parents=True)
    launch = plugin / "py" / "launch.sh"
    launch.write_text("#!/bin/sh\nexit 0\n")
    launch.chmod(0o755)
    case = SelfCase(rule="slow-gate", code="never",
                    payload={"hook_event_name": "PreToolUse"}, files={})
    status, detail = cmd_hooks._run_case(launch, case, _env())
    assert status == "not_blocked"

    # A case over the time limit: ``timeout``, bounded by a shortened
    # CASE_TIMEOUT so the suite never waits out the minute.
    monkeypatch.setattr(cmd_hooks, "CASE_TIMEOUT", 1)
    sleeper = tmp_path / "slow-plugin"
    (sleeper / "py").mkdir(parents=True)
    slow = sleeper / "py" / "launch.sh"
    slow.write_text("#!/bin/sh\nsleep 5\n")
    slow.chmod(0o755)
    status, detail = cmd_hooks._run_case(slow, case, _env())
    assert status == "timeout", detail
    assert "1" in detail

    # No sh on the path: the whole call refuses (WR-review 5.6).
    monkeypatch.setattr(cmd_hooks.shutil, "which", lambda name: None)
    with pytest.raises(cmd_hooks.Refuse) as refused:
        cmd_hooks.selftest(plugin, _env())
    assert "no sh" in str(refused.value)
    monkeypatch.undo()

    # No usable temporary directory: refused as well.
    def _no_dir(*args, **kwargs):
        raise OSError("no space left")

    monkeypatch.setattr(cmd_hooks.tempfile, "TemporaryDirectory", _no_dir)
    with pytest.raises(cmd_hooks.Refuse) as refused_dir:
        cmd_hooks.selftest(plugin, _env())
    assert "temporary directory" in str(refused_dir.value)
    monkeypatch.undo()

    # The judge's statuses, unit-tested apart from the launcher:
    assert cmd_hooks._judge(case, 0, "", _env())[0] == "not_blocked"
    assert cmd_hooks._judge(case, 7, "", _env())[0] == "launch_failed"
    assert cmd_hooks._judge(case, 2, "", _env())[0] == "launch_failed"


@pytest.mark.parametrize(
    "label, source",
    [
        ("not_a_mapping", "SELFTEST_CASES = ('a string is not a case',)\n"),
        (
            "file_text_not_a_string",
            "SELFTEST_CASES = ({'code': 'x', 'payload': {\n"
            "    'hook_event_name': 'PreToolUse', 'tool_name': 'Bash',\n"
            "    'tool_input': {'command': 'echo hi'}, 'session_id': 'selftest',\n"
            "    'cwd': '{root}'}, 'files': {'a.txt': 5}},)\n",
        ),
        (
            "payload_json_cannot_carry_it",
            "SELFTEST_CASES = ({'code': 'x', 'payload': {'k': {1, 2}}},)\n",
        ),
    ],
)
def test_malformed_module_cases(tmp_path, label, source):
    """A module whose ``SELFTEST_CASES`` is malformed — a case that is no
    mapping, a file table whose text is no string, a payload JSON cannot
    carry — or that fails to import at all, is that gate's one
    ``launch_failed`` case, not a crash of the command (WR-review 10.3, 5.6
    and the fix round's three malformations)."""
    from vsdd.cli import cmd_hooks
    from vsdd.hooks.model import RuleEntry

    helpers.rule_module(f"mad_{label.replace('-', '_')}", source + "\ndef check(ctx, cfg):\n    return None\n")
    launch, plugin = helpers.launch_copy(tmp_path / "copy")
    row = RuleEntry(id=f"mad-{label}", on=(("PreToolUse", ("Bash",)),), kind="gate",
                    fail="closed", module=f"vsdd.rules.mad_{label.replace('-', '_')}")
    missing = RuleEntry(id="ghost-gate", on=(("PreToolUse", ("Bash",)),), kind="gate",
                        fail="closed", module="vsdd.rules.ghost_gate_no_such")
    result, code = cmd_hooks.selftest(plugin, _env(), rules=(missing, row))
    assert code == 1
    assert result["uncovered"] == []
    ghost = [gate for gate in result["gates"] if gate["id"] == "ghost-gate"]
    assert ghost and ghost[0]["status"] == "launch_failed"
    assert "ModuleNotFoundError" in ghost[0]["detail"]
    mad = [gate for gate in result["gates"] if gate["id"] == f"mad-{label}"]
    assert mad and mad[0]["status"] == "launch_failed"
    assert "malformed" in mad[0]["detail"]
    case = [c for c in result["cases"] if c["rule"] == f"mad-{label}"]
    assert case and case[0]["status"] == "launch_failed"


def test_clean(tmp_path, monkeypatch):
    """5.3: the case projects are the TemporaryDirectory objects of the call —
    nothing is left behind under a fixed name. The temporary root is pointed
    at a watched directory, so the teardown itself is what the assertion
    reads (WR-review 5.4: the case projects are made in the system temporary
    directory, which a comparison of ``tmp_path`` never saw)."""
    import tempfile as tempfile_module

    from vsdd.cli import cmd_hooks

    watch = tmp_path / "watch"
    watch.mkdir()
    monkeypatch.setattr(tempfile_module, "tempdir", str(watch))
    launch, plugin = helpers.launch_copy(tmp_path / "copy")
    result, code = cmd_hooks.selftest(plugin, _env())
    assert list(watch.iterdir()) == []  # the temporary case projects are gone
    assert code == 0, result


def test_case_events_land_under_the_default_directory(tmp_path, monkeypatch):
    """The case environment's ``VSDD_EVENTS_DIR`` is ``events_dir_default``
    of the case project (widen-survey-plan-r3-C2-2, WR-survey-story-7 part
    3): the launcher child the case drives reads its events directory from
    the environment, so a case's events land under the project's one
    default directory, whatever literal another line would type."""
    from vsdd.cli import cmd_hooks
    from vsdd.events import events_dir_default
    from vsdd.hooks import registry

    roots: list[Path] = []
    real_default = cmd_hooks.events_dir_default

    def recording(root):
        roots.append(Path(root))
        return real_default(root)

    environments: list[str] = []
    real_run = cmd_hooks.subprocess.run

    def run(*args, **kwargs):
        environments.append((kwargs.get("env") or {}).get("VSDD_EVENTS_DIR", ""))
        return real_run(*args, **kwargs)

    monkeypatch.setattr(cmd_hooks, "events_dir_default", recording)
    monkeypatch.setattr(cmd_hooks.subprocess, "run", run)
    launch, _plugin = helpers.launch_copy(tmp_path / "copy")
    status, detail = cmd_hooks._run_case(launch, registry.SELFTEST[0], _env())
    assert status in ("blocked", "not_blocked"), detail
    assert roots, "the case environment never asked for the default directory"
    assert environments, "the case never drove the launcher"
    assert environments[0] == str(events_dir_default(roots[0]))
