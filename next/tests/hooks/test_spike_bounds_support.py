"""Shared machinery for the spike-bounds tests (plan spike-bounds 2, last
block). Built on the unit project factory (``tests.unit._repo``) and on
registers-spikes' support (the real ``spike`` commands through the
dispatcher). :func:`open_as` runs an opening command through ``run_hook``,
then the rewritten one through the launcher, so a test's entry is opened the
way the ordinary use opens it."""

from __future__ import annotations

import json
import os
import shlex
import subprocess
from pathlib import Path

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.hooks import registry

SPIKE = "vsdd-factory:spike-runner"
IMPLEMENTER = "vsdd-factory:implementer"
SESSION = "sess-support"  # the marker support's session: the entry and the store share it

ROW = next(entry for entry in registry.RULES if entry.id == "spike-bounds")

BIN = helpers.NEXT / "plugins" / "vsdd-factory" / "bin"


def quoted(path) -> str:
    """One path as one shell word: every command a test builds from a
    temporary path goes through this, so a temporary root holding a space or
    an accent parses as its parts intend (finding WR-spike-bounds-C1-5; the
    class's break: this quoting dropped fails ``test_corpus_unopened`` under
    a spaced ``TMPDIR``)."""
    return shlex.quote(str(path))


def make_project(tmp) -> Path:
    """One factory project with source, tests and product classes."""
    import sys

    from tests.unit import _repo

    root = _repo.make_project(tmp)
    sys.path.insert(0, str(helpers.NEXT))
    from tests.unit._repo import set_keys

    set_keys(root, "paths", source=["src/**"], tests=["tests/**"])
    (root / "src").mkdir(exist_ok=True)
    (root / "src" / "lib.rs").write_text("fn main() {}\n", encoding="utf-8")
    (root / ".factory" / "holdout").mkdir(exist_ok=True)
    (root / ".factory" / "holdout" / "HS-001.md").write_text("scenario\n", encoding="utf-8")
    return root


def marker(root, *, agent_id="a-runner", session_id=SESSION, cwd=None) -> str:
    """One caller marker, written through the suite's one marker writer (the
    fence's form F1), the verdict shipped: a spike runner of a shipped run."""
    from tests.unit.caller_markers import write

    return write(root, session_id=session_id, agent_id=agent_id, agent_type=SPIKE,
                 cwd=cwd)


def payload(root, tool, tool_input, *, agent_id="a-runner", agent_type=SPIKE, event="PreToolUse"):
    """One guarded call of the runner."""
    value = {
        "hook_event_name": event,
        "tool_name": tool,
        "tool_input": tool_input,
        "session_id": SESSION,
        "cwd": str(root),
        "permission_mode": "default",
    }
    if agent_type is not None:
        value["agent_type"] = agent_type
    if agent_id is not None:
        value["agent_id"] = agent_id
    return value


def fire(root, value, *, entries=None, event="PreToolUse"):
    """One hook call in process with this unit's row; (code, out, err)."""
    env = base_env(root)
    env["CLAUDE_PLUGIN_ROOT"] = str(helpers.PLUGIN)
    env["HOME"] = str(root.parent)
    return helpers.run_hook(value, "gate" if event == "PreToolUse" else "notify", entries=entries, env=env)


def _launcher_env(root):
    env = dict(os.environ)
    env["PATH"] = f"{BIN}:{env.get('PATH', '')}"
    env["HOME"] = str(Path(root).parent)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.pop("VSDD_CALLER", None)
    return env


def open_as(root, command: str, *, agent_id="a-runner", cwd=None, entries=None,
            run: str = "", keys: dict | None = None) -> tuple[int, dict]:
    """One opening command as the ordinary use makes it: the guarded call
    through ``run_hook`` with this unit's row, then the rewritten command
    through the launcher. Returns the CLI's (code, reply). With ``run`` the
    payload gains the session keys of a step of that shipped run (the
    fence's form F4): the real judge reads the session records a step's
    session carries, so the verdict the rewrite carries is the shipped one.
    Prepared ``keys`` win over ``run`` — a caller that opens one run more
    than once hands the same keys back, so the record holds the launch once
    and the test's repeated opening is no second launch."""
    value = payload(root, "Bash", {"command": command}, agent_id=agent_id)
    if run:
        from tests.hooks import origin_steps

        value.update(origin_steps.session(
            Path(root).parent, root, session_id=value["session_id"],
            agent_id=agent_id, run=run))
    elif keys:
        value.update(keys)
    if cwd is not None:
        value["cwd"] = str(cwd)
    env = base_env(root)
    env["CLAUDE_PLUGIN_ROOT"] = str(helpers.PLUGIN)
    env["HOME"] = str(root.parent)
    code, out, err = helpers.run_hook(value, "gate", entries=entries, env=env)
    assert code == 0, err
    answer = json.loads(out) if out.strip() else {}
    rewritten = answer["hookSpecificOutput"]["updatedInput"]["command"]
    run = subprocess.run(
        ["/bin/sh", "-c", rewritten],
        cwd=str(cwd or root),
        capture_output=True,
        text=True,
        env=_launcher_env(root),
        timeout=120,
    )
    printed = run.stdout.strip()
    reply = json.loads(printed) if printed else {}
    return run.returncode, reply
