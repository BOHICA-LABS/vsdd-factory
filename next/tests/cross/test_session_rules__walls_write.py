"""The cross test of wave-1 ORDER P8 and P10 (consumer ``walls-write``,
provider ``session-rules``): the write-scopes rule through the real
main-session switch, ``vsdd explain --last --json`` after a block,
``vsdd rules --json`` with the row strength-locked, and ``vsdd hooks
selftest --json`` over the rule's own case.

It first runs when ``walls-write`` stands on ``session-rules`` on the stack
(``Ctx.main_session_wall``, the ``explain``, ``rules`` and ``hooks selftest``
commands are the provider's); the reviewer reads it against the promise
until then. The event directory the hook logs to (``VSDD_EVENTS_DIR`` of
``base_env``) is the one the commands read, set beside ``HOME`` for every
invocation below."""

from __future__ import annotations

import io
import json
import os

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.cli import dispatch

ARCHITECTURE = ".factory/specs/architecture/x.md"


def _run_vsdd(root, *args, environ=None):
    out, err = io.StringIO(), io.StringIO()
    environment = {
        # HOME beside the project, never the project root itself: the root
        # walk stops below home and never uses home as a root, so a HOME of
        # the root leaves every command projectless (the fixture the survey
        # builds sets HOME the same way). PATH carried, because the selftest
        # hands the caller's environment to the launcher it runs, and the
        # launcher needs uv and a Python on the path (session-rules 3.4).
        "HOME": str(root.parent),
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "VSDD_EVENTS_DIR": str(root / "events"),
    }
    environment.update(environ or {})
    code = dispatch.main(
        ["-C", str(root), *args],
        stdout=out,
        stderr=err,
        stdin_tty=True,
        environ=environment,
    )
    return code, out.getvalue(), err.getvalue()


def _payload(root, tool_input):
    payload = helpers.payload("PreToolUse/walls-write-write.json")
    payload["cwd"] = str(root)
    payload["tool_input"] = dict(tool_input)
    payload.pop("agent_type", None)
    payload.pop("agent_id", None)
    return payload


def _write_architecture(root, entries):
    code, _out, err = helpers.run_hook(
        _payload(root, {"file_path": f"{root}/{ARCHITECTURE}", "content": "x\n"}),
        "gate",
        entries=entries,
        env=base_env(root),
    )
    return code, err


def _write_hooks_table(root):
    """Rewrite ``[hooks]`` in factory.toml without the wall key: the absent
    leg of the P8 promise (finding WR-walls-write-6, part 3)."""
    path = root / ".factory" / "factory.toml"
    lines = [
        line
        for line in path.read_text(encoding="utf-8").splitlines()
        if not line.startswith("main_session_wall =")
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_scopes():
    from vsdd.hooks import registry

    return tuple(entry for entry in registry.RULES if entry.id == "write-scopes")


def test_w11_wall_off_passes_through_the_real_switch(tmp_path):
    """With ``[hooks] main_session_wall = false`` the main session's spec
    write passes; with the key true, with the key absent, or with the file
    invalid it blocks (P8)."""
    p = rule_projects.story_project(tmp_path)
    entries = _write_scopes()
    from tests.unit._repo import set_keys

    set_keys(p.root, "hooks", main_session_wall=False)
    code, err = _write_architecture(p.root, entries)
    assert code == 0, err

    set_keys(p.root, "hooks", main_session_wall=True)
    code, err = _write_architecture(p.root, entries)
    assert code == 10, err
    assert "write-scopes/class_not_granted" in err, err

    # the key absent: the wall holds, the relaxation is off
    _write_hooks_table(p.root)
    code, err = _write_architecture(p.root, entries)
    assert code == 10, err
    assert "write-scopes/class_not_granted" in err, err

    (p.root / ".factory" / "factory.toml").write_text("= broken[\n", encoding="utf-8")
    code, err = _write_architecture(p.root, entries)
    assert code == 10, err
    assert "write-scopes/" in err, err


def test_b1_blocks_and_explain_last_answers(tmp_path):
    """The implementer's test write blocks, and ``vsdd explain --last
    --json`` names the rule, the code, the reason and the fix (session-rules
    3.2)."""
    p = rule_projects.story_project(tmp_path)
    rule_projects.red(p)
    payload = helpers.payload("PreToolUse/edit-agent.json")
    payload["cwd"] = str(p.worktree)
    payload["tool_input"] = {"file_path": f"{p.worktree}/tests/test_x.py"}
    code, _out, err = helpers.run_hook(
        payload, "gate", entries=_write_scopes(), env=base_env(p.root)
    )
    assert code == 10, err

    code, out, err = _run_vsdd(p.root, "explain", "--last", "--json")
    assert code == 0, err
    answer = json.loads(out)
    assert answer.get("rule") == "write-scopes", (out, err)
    assert answer.get("code") == "class_not_granted", (out, err)
    assert answer.get("reason") and answer.get("fix"), (out, err)


def test_rules_lists_the_row_strength_locked(tmp_path):
    """``vsdd rules --json`` lists the row, with the strength locked (P10,
    session-rules 3.3)."""
    p = rule_projects.story_project(tmp_path)
    code, out, err = _run_vsdd(p.root, "rules", "--json")
    assert code == 0, err
    answer = json.loads(out)
    rows = {row["id"]: row for row in answer["rules"]}
    assert rows["write-scopes"]["strength"] == "locked", answer


def test_selftest_reports_this_rules_case(tmp_path):
    """``vsdd hooks selftest --json`` runs each gate module's
    ``SELFTEST_CASES``; this rule's case is the write-scopes shell write,
    blocked (session-rules 3.4). The overall exit is not asserted: it
    depends on every gate of the whole stack."""
    p = rule_projects.story_project(tmp_path)
    code, out, err = _run_vsdd(p.root, "hooks", "selftest", "--json")
    answer = json.loads(out)
    cases = [
        case
        for case in answer.get("cases", [])
        if case.get("rule") == "write-scopes"
    ]
    assert cases, (out, err)
    shell_case = next(
        case for case in cases if case.get("code") == "shell_state_write"
    )
    assert shell_case["status"] == "blocked", (shell_case, err)
