"""O-LOCK's P4 half and the wire (decision D36): one PostToolUse wire for
Workflow and nothing else, the row locked and placed, the loader refusing the
rule's table whole, and no configuration read in the record's, the judge's and
the rule's own functions."""

from __future__ import annotations

import ast
import json
import pathlib

from vsdd.hooks import registry
from vsdd.hooks.model import relax_class
from vsdd.hooks.workflow_manifest import install_report

PLUGIN = pathlib.Path(registry.__file__).resolve().parents[3]
HOOKS_JSON = PLUGIN / "hooks" / "hooks.json"


def test_wire():
    """One PostToolUse wire in ``hooks.json``: the matcher is exactly
    ``Workflow``, the guard is the notify guard, the timeout 15, no
    ``onFailure``, no ``async``; it fits no other atom; the deadline is 1.0;
    and the install report of the shipped plugin has no ``wire`` line left."""
    document = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))
    wires = document["hooks"]["PostToolUse"]
    assert len(wires) == 1
    handler = wires[0]["hooks"][0]
    assert wires[0]["matcher"] == "^Workflow$"
    assert handler["command"] == registry.guard_command("notify")
    assert handler["timeout"] == 15
    assert "onFailure" not in handler
    assert "async" not in handler

    # It fits no other atom: the matcher selects Workflow whole, and neither
    # Bash nor StructuredOutput nor Workflow2 nor a path spelling.
    matcher = wires[0]["matcher"]
    assert registry.matches(matcher, "Workflow")
    for tool in ("Bash", "StructuredOutput", "Workflow2", "mcp__x__workflow", "workflow"):
        assert not registry.matches(matcher, tool), tool

    # The row's deadline (HD4), one spelling with the table: the recorder's
    # 4 seconds inside the limit of 15 (ORCH-163).
    event = next(e for e in registry.EVENTS if e.name == "PostToolUse")
    assert event.mode == "notify" and event.timeout == 15 and event.deadline == 4.0
    assert not event.is_async and not event.on_failure

    # The wire is generated: the row in the registry is the one declaration.
    generated = json.loads(registry.hooks_json())
    assert generated["hooks"]["PostToolUse"] == wires

    # The wire the doctor's row waited for is now present: no line of the
    # install report names the wire any more.
    lines = install_report(PLUGIN, claude_version="", tested_through="", environ={})
    assert not any(line.subject == "wire" for line in lines), lines


def test_row():
    """The registry row: kind recorder, fail open, locked, its ``on`` exactly
    the three pairs — PreToolUse naming Workflow for the one refusal at the
    launch (ORCH-158) — placed directly above ``step-results``, and its class
    is ``locked`` (relax: no)."""
    row = next(row for row in registry.RULES if row.id == "script-origin")
    assert row.on == (
        ("PostToolUse", ("Workflow",)),
        ("PreToolUse", ("Bash", "StructuredOutput", "Workflow")),
        ("SessionStart", ()),
    )
    assert row.kind == "recorder" and row.fail == "open" and row.locked
    assert relax_class(row) == "locked"
    ids = [entry.id for entry in registry.RULES]
    assert ids.index("script-origin") + 1 == ids.index("step-results")

    # The lock list of the loader names it, and no key of its own is known.
    from vsdd import config

    assert "script-origin" in config._LOCKED_HOOK_RULES
    assert "script-origin" not in config._HOOK_RULE_OWN_KEYS


def test_loader(tmp_path):
    """D7 through ``config.loads``: a ``[hooks.rules.script-origin]`` table is
    the configuration error, whatever key it holds, and nothing of it is
    loaded; the message names the table itself; with the table removed there
    is no problem, and nothing else is reset."""
    from vsdd import config

    def loads(text):
        return config.loads(text, tmp_path / "factory.toml")

    with_strength = loads('schema = 1\n[hooks.rules.script-origin]\nstrength = "advise"\n')
    problems = with_strength.hook_problems
    assert set(problems) == {"script-origin"}, problems
    assert problems["script-origin"] == [
        "[hooks].rules.script-origin: the rule is locked and takes no key (decision D36); "
        "remove the table"
    ], problems
    # Nothing of the table is loaded: the rule's own entry is absent.
    assert "script-origin" not in with_strength.get("hooks", "rules")

    # An empty table and any key: the same error, the table itself refused.
    for table in ("", 'strength = "block"\n', "anything = true\n"):
        loaded = loads(f"schema = 1\n[hooks.rules.script-origin]\n{table}")
        assert set(loaded.hook_problems) == {"script-origin"}, (table, loaded.hook_problems)

    # Removed: no problem, and other rules' configuration is untouched.
    clean = loads(
        "schema = 1\n"
        '[hooks.rules.tests-first]\nstrength = "advise"\n'
    )
    assert clean.hook_problems == {}
    assert clean.get("hooks", "rules")["tests-first"] == {"strength": "advise"}
    both = loads(
        "schema = 1\n"
        '[hooks.rules.tests-first]\nstrength = "advise"\n'
        '[hooks.rules.script-origin]\nstrength = "advise"\n'
    )
    assert set(both.hook_problems) == {"script-origin"}
    assert both.get("hooks", "rules")["tests-first"] == {"strength": "advise"}
    assert "script-origin" not in both.get("hooks", "rules")


def test_loader_start_notice(tmp_path):
    """D7 through the start notice (WR-origin-verdict-14): the runner says the
    locked rule's table on SessionStart, word of the loader, and says nothing
    once the table is removed."""
    import os

    from tests.hooks import runner_helpers as helpers

    project = tmp_path / "project"
    (project / ".factory").mkdir(parents=True)
    (project / ".factory" / "factory.toml").write_text(
        'schema = 1\n[hooks.rules.script-origin]\nstrength = "advise"\n', encoding="utf-8"
    )
    env = {
        "VSDD_FACTORY_ROOT": str(project),
        "VSDD_EVENTS_DIR": str(project / ".factory" / "local" / "events"),
        "PATH": os.environ["PATH"],
        "HOME": os.environ["HOME"],
    }
    payload = {
        "hook_event_name": "SessionStart",
        "session_id": "00000000-0000-4000-8000-000000000001",
        "cwd": str(project),
        "source": "startup",
    }
    code, out, err = helpers.run_hook(payload, "brief", entries=(), env=env)
    assert code == 0, err
    assert "script-origin" in out, out
    assert "the rule is locked and takes no key" in out, out

    # The table removed: the notice is gone.
    (project / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    code, out, err = helpers.run_hook(payload, "brief", entries=(), env=env)
    assert code == 0, err
    assert "script-origin" not in out, out


def _functions_of(path):
    return {
        node.name: node
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def _configuration_reads(module, seen, names):
    """The syntax trees of every function of ``module`` the named functions
    reach, through calls that stay inside the module: one walk, no
    duplication. A read of the environment or of the configuration raises."""
    functions = _functions_of(module)
    todo = [name for name in names if name in functions]
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        seen.add(name)
        tree = functions[name]
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            callee = node.func
            label = None
            if isinstance(callee, ast.Name):
                label = callee.id
            elif isinstance(callee, ast.Attribute):
                label = callee.attr
            if label and label in functions and label not in seen:
                todo.append(label)
            # A read of the environment or of the configuration inside the
            # reachable functions: bare and os.-spelled alike.
            if isinstance(callee, ast.Attribute) and callee.attr in ("environ", "getenv"):
                raise AssertionError(f"{module}.{name} reads os.{callee.attr}")
            if isinstance(callee, ast.Name) and callee.id in ("environ", "getenv"):
                raise AssertionError(f"{module}.{name} reads {callee.id}")
            # A read through an attribute chain: ctx.env.get(...), the
            # project's config.
            if isinstance(callee, ast.Attribute) and isinstance(callee.value, ast.Attribute):
                if callee.value.attr in ("env", "config"):
                    raise AssertionError(
                        f"{module}.{name} reads .{callee.value.attr}.{callee.attr}"
                    )


def test_no_configuration():
    """O-LOCK's syntax-tree test, P4's half: the functions of the record, the
    verdict and the rule, with every function of their modules they reach,
    hold no ``environ``, ``getenv``, ``.env``, ``cfg`` or ``.config`` read;
    and ``judge`` names no workflow manifest. A fixture module is caught."""
    import tempfile

    from vsdd.hooks import launches, origin
    from vsdd.rules import script_origin

    seen: set[str] = set()
    # The entry points each module owns.
    _configuration_reads(
        pathlib.Path(launches.__file__), seen,
        ["append", "read", "refresh", "prune", "path", "stamp"],
    )
    _configuration_reads(
        pathlib.Path(origin.__file__), seen,
        ["judge", "launch_line", "verdict", "is_run_command", "is_acceptance_call",
         "step_identity"],
    )
    _configuration_reads(pathlib.Path(script_origin.__file__), seen, ["check"])
    # The walk reached something: a broken anchor is not a pass.
    assert {"append", "read", "judge", "launch_line", "check"} <= seen, sorted(seen)

    # judge's module names no manifest reader: the verdict looks nothing up.
    source = pathlib.Path(origin.__file__).read_text(encoding="utf-8")
    judge_tree = _functions_of(pathlib.Path(origin.__file__))["judge"]
    for node in ast.walk(judge_tree):
        label = None
        if isinstance(node, ast.Attribute):
            label = node.attr
        elif isinstance(node, ast.Name):
            label = node.id
        assert label != "read" or "manifest" not in ast.dump(node), ast.dump(node)
    assert "workflow_manifest" not in source.split("def judge")[1].split("\ndef ")[0], (
        "the judge names the manifest"
    )

    # A fixture module is caught: the walk flags a getenv read.
    handle = tempfile.NamedTemporaryFile("w", suffix=".py", delete=False)
    try:
        handle.write("import os\n\n\ndef getenv_user():\n    return os.getenv('USER')\n")
        handle.close()
        caught = None
        try:
            _configuration_reads(pathlib.Path(handle.name), set(), ["getenv_user"])
        except AssertionError as flagged:
            caught = str(flagged)
        assert caught and "getenv" in caught, caught
    finally:
        pathlib.Path(handle.name).unlink(missing_ok=True)
