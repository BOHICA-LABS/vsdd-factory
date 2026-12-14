"""The words the hook runner shows where a rule meets its deadline
(ORCH-2777): the size's cause and its remedy stand first, the quarantine is
named only for a reported fault of the rule, and the busy machine's sentence
is kept with the script file's behind it. The crash's own line and the
status line keep every byte.

Nothing here spells a command: every refusal by time is built as the landed
deadline tests build one — the landed stand-in rule that sleeps under a
shortened deadline, a clock of the test's own, a launch stamp — and the
command handed is the landed tests' own short one. Every expected sentence
is spelled whole in this file and is never read from the product's
constants.

The landed deadline tests these words stand beside:
``tests/hooks/test_hook_limits_late.py`` (its fixtures and its
``_timeout_call`` are imported, never altered).
"""

from __future__ import annotations

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_hook_limits_late import (  # the landed fixtures and call
    _backdate_last,
    _events_of_type,
    _seed_slow,
    _timeout_call,
    clock,  # noqa: F401 -- pytest fixtures are collected from this module's names
    shortened_deadline,  # noqa: F401 -- as above
)
from tests.hooks.test_runner import base_env, bash_call, entry, read_events
from vsdd.hooks import main as hook_main
from vsdd.hooks import policy

FIXTURES = "tests.hooks.fixture_rules"

#: The rule of the landed deadline tests, in the rule's place of every
#: spelled sentence below.
RULE = "slowpoke"

#: The ``Why:`` line as on the base, byte for byte (P1): what the runner
#: knows, and no more.
WHY_LINE = (
    "Why: the slowpoke rule was still running when its 0.5 s deadline "
    "passed; the rules after it did not run."
)

#: The deadline's own remedy where the cause is not the machine (P2), one
#: line, two sentences, the size and its remedy first.
DEADLINE_INSTEAD = (
    "If the command is very long or nests command strings deeply, it was not "
    "judged in time: put the commands into a script file and run that file, or "
    "type them with fewer levels of nesting. The quarantine is not set for a "
    "long or deeply nested command: only a person sets it, and only for a "
    "reported fault of the rule, by restarting Claude Code with "
    "VSDD_FACTORY_HOOKS_QUARANTINE=slowpoke set."
)

#: The busy machine's remedy (P3): its sentence byte for byte and one
#: sentence behind it, which names no quarantine and no variable.
BUSY_INSTEAD = (
    "The machine is busy and the checks did not finish in time; call again. "
    "If the command is very long or nests command strings deeply and is "
    "refused again, put the commands into a script file and run that file."
)

#: The crash's own line and the status line (T4): the shared constant, kept
#: byte for byte.
CRASH_INSTEAD = (
    "Code with VSDD_FACTORY_HOOKS_QUARANTINE=slowpoke set and report the "
    "fault. Restart Claude Code afterwards."
)

CRASHING = entry("slowpoke", f"{FIXTURES}.crashing")

#: The landed stand-in rule that sleeps, under the landed tests' rule id.
SLEEPING = entry(RULE, f"{FIXTURES}.sleeping")

#: The head's tag of a deadline's refusal.
TAG = "slowpoke/runner_timeout"


def _instead_line(err: str) -> str:
    """The answer's one ``Instead:`` line, whole."""
    lines = [line for line in err.splitlines() if line.startswith("Instead: ")]
    assert len(lines) == 1, err
    return lines[0]


def _why_line(err: str) -> str:
    """The answer's one ``Why:`` line, whole."""
    lines = [line for line in err.splitlines() if line.startswith("Why: ")]
    assert len(lines) == 1, err
    return lines[0]


def _head(err: str) -> str:
    """The answer's head line: the tag stands in it."""
    lines = [line for line in err.splitlines() if "[slowpoke/" in line]
    assert len(lines) == 1, err
    return lines[0]


def _caller_without_explain() -> str:
    """A caller whose shipped wall row grants no ``explain``, found by the
    policy's own predicate — typed by nobody (ORCH-2777)."""
    tables = policy.tables()
    for name, data in tables.walls.items():
        if name == "callers" or not isinstance(data, dict):
            continue
        row = policy.PolicyRow(name, data, bool(data.get("spike")))
        if not tables.grants_tool_entry(row, "explain"):
            return name
    pytest.fail("no shipped caller row grants no explain")


@pytest.mark.parametrize("agent_type", [None, "vsdd-factory:implementer"])
def test_the_deadline_words_size_and_script_file_first(agent_type, clock, tmp_path, shortened_deadline):  # noqa: F811 -- the fixtures stand here by name
    """(T1) A call refused by time, cause rule, for the main session and for
    the implementer: exit 10, the head with the rule's tag, the ``Why:`` line
    as on the base byte for byte, and the ``Instead:`` line equal as a whole
    line to the deadline's own remedy, the script file's sentence before the
    quarantine's. The answer holds no word of the command handed."""
    project = helpers.make_project(tmp_path)
    env = base_env(project, {"VSDD_FACTORY_HOOK_STARTED_MS": str(clock["now"])})
    if agent_type is None:
        code, out, err = _timeout_call(project, env)
    else:
        payload = bash_call(project, "echo", tool_input={"command": "echo", "sleep": "3"})
        payload["agent_type"] = agent_type
        payload["agent_id"] = "agent-or-2777"
        code, out, err = helpers.run_hook(payload, "gate", entries=(SLEEPING,), env=env)
    assert code == 10, err
    assert TAG in _head(err), err
    assert _why_line(err) == WHY_LINE, err
    assert _instead_line(err) == f"Instead: {DEADLINE_INSTEAD}", err
    # the size's remedy stands before the quarantine's (term (3))
    whole = _instead_line(err)
    assert "put the commands into a script file and run that file" in whole, err
    assert whole.index("script file") < whole.index("VSDD_FACTORY_HOOKS_QUARANTINE=slowpoke"), err
    # no word of the command handed is in the answer
    assert "echo" not in err, err
    # the event carries the cause, and its reason and fix read back whole
    timeouts = _events_of_type(read_events(project), "rule.timeout")
    assert len(timeouts) == 1, timeouts
    assert timeouts[0]["cause"] == "rule", timeouts
    blocks = _events_of_type(read_events(project), "rule.block")
    assert blocks, timeouts
    assert blocks[-1]["reason"] == WHY_LINE[len("Why: "):], blocks
    assert blocks[-1]["fix"] == DEADLINE_INSTEAD, blocks


@pytest.mark.parametrize("how", ["late-stamp", "recent-slow"])
def test_the_busy_machines_words_keep_their_sentence(how, clock, tmp_path, shortened_deadline):  # noqa: F811 -- as above
    """(T2) A refusal by time whose cause is load — by a late launch stamp or
    by another call's slow event within the minute: the ``Instead:`` line
    equal as a whole line to the busy machine's remedy with the script file's
    sentence behind it; no quarantine and no variable named."""
    project = helpers.make_project(tmp_path)
    if how == "late-stamp":
        late = 3000
        env = base_env(project, {"VSDD_FACTORY_HOOK_STARTED_MS": str(clock["now"] - late)})
    else:
        _seed_slow(project)
        _backdate_last(project, "runner.slow", 30)
        env = base_env(project, {"VSDD_FACTORY_HOOK_STARTED_MS": str(clock["now"])})
    code, out, err = _timeout_call(project, env)
    assert code == 10, err
    assert TAG in _head(err), err
    assert _instead_line(err) == f"Instead: {BUSY_INSTEAD}", err
    assert "VSDD_FACTORY_HOOKS_QUARANTINE" not in err, err
    timeouts = _events_of_type(read_events(project), "rule.timeout")
    assert timeouts and all(event.get("cause") == "load" for event in timeouts), timeouts


def test_a_caller_whose_row_grants_no_explain(clock, tmp_path, shortened_deadline):  # noqa: F811 -- as above
    """(T3) The holdout caller, found by the policy's own predicate: the same
    ``Why:`` and ``Instead:`` lines and no ``More:`` line."""
    project = helpers.make_project(tmp_path)
    payload = bash_call(project, "echo", tool_input={"command": "echo", "sleep": "3"})
    payload["agent_type"] = _caller_without_explain()
    payload["agent_id"] = "agent-or-2777"
    env = base_env(project, {"VSDD_FACTORY_HOOK_STARTED_MS": str(clock["now"])})
    code, out, err = helpers.run_hook(payload, "gate", entries=(SLEEPING,), env=env)
    assert code == 10, err
    assert _why_line(err) == WHY_LINE, err
    assert _instead_line(err) == f"Instead: {DEADLINE_INSTEAD}", err
    assert "More:" not in err, err


def test_the_crash_line_and_the_status_line_keep_every_byte(tmp_path):
    """(T4) The controls that must not move: a crashing stand-in rule's
    ``Instead:`` line and the status line's reader both answer with the shared
    constant's text, byte for byte."""
    project = helpers.make_project(tmp_path)
    payload = bash_call(project, "echo")
    env = base_env(project)
    code, out, err = helpers.run_hook(payload, "gate", entries=(CRASHING,), env=env)
    assert code == 10, err
    assert "slowpoke/rule_error" in err, err
    assert _instead_line(err) == f"Instead: {CRASH_INSTEAD}", err
    # the status line reads the same text for the rule's id
    assert hook_main.quarantine_fix("slowpoke") == CRASH_INSTEAD, err


def test_the_bounds_of_the_deadline_words():
    """(T5) No sentence of the runner's remedies holds a line break or the
    block's tag, and the answer's own lines stand as single lines: the
    event's fields are never the dropped ones."""
    for name, value in sorted(vars(hook_main).items()):
        if not isinstance(value, str):
            continue
        if not ("FIX" in name.upper() or "REMEDY" in name.upper()):
            continue
        assert "\n" not in value, (name, value)
        assert "runner_timeout" not in value, (name, value)
    # the answers of both remedies' callers stand as single lines and far
    # inside the event writer's cap (4,096 bytes, the longest optional field
    # dropped first)
    assert len(DEADLINE_INSTEAD) < 600, len(DEADLINE_INSTEAD)
    assert len(BUSY_INSTEAD) < 600, len(BUSY_INSTEAD)
    assert "\n" not in DEADLINE_INSTEAD and "\n" not in BUSY_INSTEAD
