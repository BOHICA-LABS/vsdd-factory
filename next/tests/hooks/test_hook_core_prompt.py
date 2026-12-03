"""The typed-command event (plan 3.3; tests/hook_core `tp`): the
`UserPromptExpansion` wire as built, the payload's command fields, the exit
table, and what the block head and the logged command carry."""

from __future__ import annotations

import json
import re

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from tests.tool_path import interpreter_env, with_uv
from vsdd.hooks import registry

DECIDE = "UserPromptExpansion/hook-core-decide.json"


def rows(blocking: bool, module: str = "fixture_decide"):
    """One gate row on the typed-command event, backed by a fixture module."""
    if blocking:
        source = (
            "from vsdd.hooks.model import Block\n"
            "def check(ctx, cfg):\n"
            "    return Block('no_decision', 'no context was given', 'give context')\n"
        )
    else:
        source = (
            "from vsdd.hooks.model import Context\n"
            "def check(ctx, cfg):\n"
            "    return Context('the decide context: ' + ctx.prompt_command + '|' + ctx.prompt_args,\n"
            "                   'the decide system line')\n"
        )
    helpers.rule_module(module, source)
    return helpers.entries_for(
        ("fixture-decide", module, {"on": (("UserPromptExpansion", ()),),
                                    "module": "vsdd.rules." + module}),
    )


def run(project, entries, **changes):
    payload = helpers.payload(DECIDE)
    payload["cwd"] = str(project)
    payload.update(changes)
    return helpers.run_hook(payload, "gate", entries=entries, env=base_env(project))


def test_tp_paths(tmp_path):
    """1.4 row 3: a typed `/vsdd-factory:decide <id> <choice>` reaches the
    rule as context or block; the payload's `command_name` and `command_args`
    ride `ctx.prompt_command` and `ctx.prompt_args`."""
    project = helpers.make_project(tmp_path)

    code, out, err = run(project, rows(False))
    assert code == 0 and err == ""
    document = json.loads(out)
    context = document["hookSpecificOutput"]
    assert context["hookEventName"] == "UserPromptExpansion"
    assert context["additionalContext"] == (
        "the decide context: vsdd-factory:decide|spec approve variant=B"
    )
    assert document["systemMessage"] == "the decide system line"

    code, out, err = run(project, rows(True))
    assert code == 10 and out == ""
    lines = err.splitlines()
    assert lines[0] == (
        "vsdd-factory blocked this /vsdd-factory:decide call. "
        "[fixture-decide/no_decision b-000000]"
    ) or re.match(
        r"^vsdd-factory blocked this /vsdd-factory:decide call\. "
        r"\[fixture-decide/no_decision b-[0-9a-f]{6}\]$",
        lines[0],
    )
    assert lines[1] == "Why: no context was given"
    assert lines[2] == "Instead: give context"
    assert lines[3].startswith("More: vsdd explain b-")


def test_tp_block_logged(tmp_path):
    """The block's log line carries `command` = `/<name> <args>`, with a
    secret-shaped argument redacted."""
    project = helpers.make_project(tmp_path)
    code, out, err = run(project, rows(True, module="fixture_decide_secret"),
                         command_args="spec approve token=averysequredvalue9")
    assert code == 10
    events = project / "events"
    day = sorted(events.glob("*.jsonl"))[-1]
    lines = [json.loads(x) for x in day.read_text().splitlines()]
    blocks = [line for line in lines if line.get("type") == "rule.block"]
    assert blocks and blocks[-1]["command"] == (
        "/vsdd-factory:decide spec approve token=<redacted>"
    )


def test_tp_unexpected(tmp_path):
    """5.1: a key absent or a number reads `""`; a name with a space or a
    newline prints as `typed-command` in the head."""
    project = helpers.make_project(tmp_path)
    blocking = rows(True)

    payload = helpers.payload(DECIDE)
    payload["cwd"] = str(project)
    del payload["command_name"]
    del payload["command_args"]
    code, out, err = helpers.run_hook(payload, "gate", entries=blocking,
                                      env=base_env(project))
    assert code == 10
    assert "blocked this typed-command call." in err

    code, out, err = run(project, blocking, command_name=7, command_args=None)
    assert code == 10
    assert "blocked this typed-command call." in err

    code, out, err = run(project, blocking, command_name="has spaces")
    assert code == 10
    assert "blocked this typed-command call." in err

    code, out, err = run(project, blocking, command_name="line\nbreak")
    assert code == 10
    assert "blocked this typed-command call." in err

    # A name at the pattern's edge is printed:
    code, out, err = run(project, blocking, command_name="a" * 80)
    assert code == 10
    assert "blocked this /" + "a" * 80 + " call." in err


def test_tp_wiring():
    """A `UserPromptExpansion` row is selected for every call of the event,
    and the wire is the event row's, as built: the matcher, 10 s, onFailure."""
    document = registry.wiring(rows(False))["hooks"]["UserPromptExpansion"][0]
    assert document["matcher"] == "^vsdd-factory:decide$"
    handler = document["hooks"][0]
    assert handler["timeout"] == 10
    assert handler["onFailure"] == "block"
    assert registry.select("UserPromptExpansion", "", rows(False))


def test_tp_launcher(tmp_path):
    """Through the real launcher a fixture gate row exits 2 with the head, a
    context row 0 with the JSON. The typed command is a fixture one, so the
    shipped ``decisions`` rule — which the wave adds to this event — steps
    aside and the fixture answers (the finding WR-rules-order-8)."""
    project = helpers.make_project(tmp_path)
    launch_sh, plugin = helpers.launch_copy(tmp_path / "copy")
    payload = json.dumps(dict(
        helpers.payload(DECIDE),
        cwd=str(project),
        command_name="vsdd-factory:fixture-choose",
        prompt="/vsdd-factory:fixture-choose spec approve variant=B",
    ))

    blocking = (
        "from vsdd.hooks.model import Block\n"
        "def check(ctx, cfg):\n"
        "    return Block('no_decision', 'no context was given', 'give context')\n"
    )
    launch, _ = helpers.launch_copy(tmp_path / "blocking-copy", [
        (
            {
                "id": "fixture-decide",
                "on": (("UserPromptExpansion", ()),),
                "kind": "gate",
                "fail": "closed",
                "module": "vsdd.rules.fixture_decide",
            },
            blocking,
        )
    ])
    result = helpers.launch("sh", launch, ["hook", "gate"], project, stdin_text=payload)
    assert result.returncode == 2, result.stderr
    assert result.stderr.splitlines()[0].startswith(
        "vsdd-factory blocked this /vsdd-factory:fixture-choose call. [fixture-decide/no_decision b-"
    )

    contextual = (
        "from vsdd.hooks.model import Context\n"
        "def check(ctx, cfg):\n"
        "    return Context('decide context')\n"
    )
    launch2, _ = helpers.launch_copy(tmp_path / "context-copy", [
        (
            {
                "id": "fixture-decide",
                "on": (("UserPromptExpansion", ()),),
                "kind": "gate",
                "fail": "closed",
                "module": "vsdd.rules.fixture_decide",
            },
            contextual,
        )
    ])
    result = helpers.launch("sh", launch2, ["hook", "gate"], project, stdin_text=payload)
    assert result.returncode == 0, result.stderr
    document = json.loads(result.stdout)
    assert document["hookSpecificOutput"]["additionalContext"] == "decide context"
    assert document["hookSpecificOutput"]["hookEventName"] == "UserPromptExpansion"


def selftest_env() -> dict:
    """The environment the selftest's children run under: the session's uv
    link on the PATH, and beside it the interpreter folder, ``UV_PYTHON_INSTALL_DIR``
    as tests.tool_path answers it. A PATH alone left the launcher's floor
    check (`uv python find --no-python-downloads '>=3.11'`) with nothing to
    run on a hosted macOS runner, where setup-uv keeps the interpreters in a
    folder only that variable names, and every case read `launch_failed`
    (run 46950733850)."""
    return {"PATH": with_uv(), **interpreter_env()}


def test_tp_selftest(tmp_path):
    """`vsdd hooks selftest` reads a fixture gate's `SELFTEST_CASES` on this
    event and reports the case `blocked`."""
    from vsdd.cli import cmd_hooks

    source = (
        "from vsdd.hooks.model import Block\n"
        "SELFTEST_CASES = ({\n"
        "    'code': 'no_decision',\n"
        "    'payload': {\n"
        "        'hook_event_name': 'UserPromptExpansion',\n"
        "        'command_name': 'vsdd-factory:fixture-choose',\n"
        "        'command_args': 'spec approve variant=B',\n"
        "        'session_id': 'selftest',\n"
        "        'cwd': '{root}',\n"
        "    },\n"
        "    'files': {},\n"
        "},)\n"
        "def check(ctx, cfg):\n"
        "    return Block('no_decision', 'no context was given', 'give context')\n"
    )
    row = {
        "id": "fixture-decide",
        "on": (("UserPromptExpansion", ()),),
        "kind": "gate",
        "fail": "closed",
        "module": "vsdd.rules.fixture_decide_case",
    }
    # The selftest's children run the plugin the case names: a copy carrying
    # the fixture row and its module.
    launch, plugin_root = helpers.launch_copy(tmp_path / "copy", [(row, source)])
    helpers.rule_module("fixture_decide_case", source)
    entry = helpers.entries_for((row["id"], "fixture_decide_case", dict(row)))
    result, code = cmd_hooks.selftest(plugin_root, selftest_env(), rules=entry)
    cases = [case for case in result["cases"] if case["rule"] == "fixture-decide"]
    assert cases and cases[0]["status"] == "blocked", cases
    assert code == 0
