"""Package K1 support: the unit's own reader of its four skill files and the
runner of a skill line as the main session (plan
``rewrite/plans/widen/wave-3/skills-control.md`` section 2, F-i); no test of
its own.

- ``skill`` splits a ``SKILL.md`` with the base's frontmatter reader;
- ``blocks`` and ``spans`` read the fenced blocks (taken out first) and the
  backticked spans of what remains;
- ``SAMPLES`` and ``fill`` fill a line's ``<lower-case words>`` placeholders;
- ``as_main`` is ``M(line)``: the hook's gate answer to the line as the main
 session, then the line run by ``sh`` in the project with the plugin's
 ``bin`` first on ``PATH``;
- ``row_of`` is ``drive``'s 3.5 table by its conditions;
- ``NOT_BUILT`` names the one ``vsdd`` command the files may name before its
 package registers it.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.frontmatter import split as frontmatter_split

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
SKILLS = PLUGIN / "skills"

#: The unit's four skill names.
NAMES = ("status", "setup", "decide", "drive")

#: No not-yet-registered command is left: hub-run registered `repos scan`.
NOT_BUILT = {}

#: A value for each placeholder the four files use. ``<project dir>`` is the
#: project and is filled by ``fill`` from its argument.
SAMPLES = {
    "scope": "core",
    "members": "--member api=repos/api --member 'web=repos/web é'",
    "label": "Ada laptop",
    "remote": "origin",
    "decision id": "spec.S-9.01",
    "note": "Keep reviews under 400 lines, é included.",
}

#: The clause a step whose line the hook answers ``ask`` carries.
ASK_CLAUSE = "asks for the person's approval"


# --------------------------------------------------------------- the reader --


def skill_text(name: str, skills: Path | None = None) -> str:
    return ((skills or SKILLS) / name / "SKILL.md").read_text(encoding="utf-8")


def skill(name: str, skills: Path | None = None) -> tuple[dict, str]:
    """The frontmatter object and the body below the fence."""
    front, body = frontmatter_split(skill_text(name, skills))
    return front, body


def blocks(body: str, kind: str | None = None) -> list[str]:
    """The lines of the fenced blocks; with ``kind``, of that kind only.
    The reader takes the fenced blocks out first (F-i): a line beginning
    with three backticks opens, the next such line closes."""
    found: list[tuple[str, list[str]]] = []
    lines = body.split("\n")
    i = 0
    while i < len(lines):
        opening = lines[i].lstrip().startswith("```")
        if opening:
            name = lines[i].lstrip()[3:].strip()
            i += 1
            inner: list[str] = []
            while i < len(lines) and not lines[i].lstrip().startswith("```"):
                inner.append(lines[i])
                i += 1
            found.append((name, inner))
        i += 1
    if kind is not None:
        return [line for name, inner in found if name == kind for line in inner if line.strip()]
    return [line for _name, inner in found for line in inner if line.strip()]


def body_less_blocks(body: str) -> str:
    """The body with every fenced block taken out (F-i)."""
    out: list[str] = []
    inside = False
    for line in body.split("\n"):
        if inside:
            inside = False if line.lstrip().startswith("```") else True
            continue
        if line.lstrip().startswith("```"):
            inside = True
            continue
        out.append(line)
    return "\n".join(out)


def spans(body: str) -> list[str]:
    """The backticked spans of the body less its blocks."""
    return re.findall(r"`([^`]+)`", body_less_blocks(body))


def fold(text: str) -> str:
    """Every run of white space folded to one space (F-i)."""
    return re.sub(r"\s+", " ", text).strip()


def fill(line: str, root: str | Path = "") -> str:
    """One line with its placeholders filled from ``SAMPLES``."""
    samples = dict(SAMPLES)
    if root:
        samples["project dir"] = str(root)
    return re.sub(r"<([a-z0-9 ]+)>", lambda m: samples.get(m.group(1), m.group(0)), line)


# ----------------------------------------------------------------- the M() ----


def as_main(root: Path, line: str, *, entries=(), session: str = "s-1") -> tuple:
    """``M(line)``: the line as the main session. One ``PreToolUse`` Bash
    payload through the real hook entry (the full registry unless
    ``entries`` is given), then the command the runner returned run by
    ``sh`` in the project with the plugin's ``bin`` first on ``PATH`` — the
    runner's rewrite carries the caller marker. Returns
    ``(hook_code, hook_err, code, out, verdict)``: the hook's exit and
    stderr, the command's exit and stdout (``None`` when the hook denied
    the call), and the hook's verdict (``allow``, ``ask`` or ``deny``)."""
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(root)
    payload["session_id"] = session
    payload["tool_input"] = {"command": line}
    hook_code, out_text, hook_err = helpers.run_hook(
        payload, "gate", entries=entries or None, env=_environment(root)
    )
    verdict = _verdict_of(hook_code, out_text)
    code, stdout = None, ""
    if verdict != "deny":
        rewritten = line
        if out_text.strip():
            document = json.loads(out_text).get("hookSpecificOutput", {})
            updated = document.get("updatedInput") or {}
            rewritten = str(updated.get("command") or line)
        proc = subprocess.run(
            ["sh", "-c", rewritten], cwd=str(root), env=_environment(root),
            capture_output=True, text=True, timeout=300,
        )
        code, stdout = proc.returncode, proc.stdout
    return hook_code, hook_err, code, stdout, verdict


def run_sh(root: Path, line: str) -> subprocess.CompletedProcess:
    """The line alone, by ``sh``, in the plugin's environment."""
    return subprocess.run(
        ["sh", "-c", line], cwd=str(root), env=_environment(root),
        capture_output=True, text=True, timeout=300,
    )


def _environment(root: Path) -> dict:
    env = base_env(root)
    parts = [str(PLUGIN / "bin"), "/usr/local/bin", "/usr/bin", "/bin"]
    for tool in (shutil.which("uv"), sys.executable):
        if tool:
            parent = str(Path(tool).parent)
            if parent not in parts:
                parts.append(parent)
    env["PATH"] = ":".join(parts)
    env["HOME"] = str(root.parent)
    return env


def _verdict_of(hook_code: int, out_text: str) -> str:
    if hook_code != 0:
        return "deny"
    if out_text.strip():
        decision = json.loads(out_text).get("hookSpecificOutput", {}).get("permissionDecision")
        if decision:
            return str(decision)
    return "ask"


def answers(root: Path, lines: list[str]) -> dict[str, str]:
    """The hook's verdict for each line, one payload each, nothing run."""
    out: dict[str, str] = {}
    for line in lines:
        payload = helpers.payload("PreToolUse/bash-main.json")
        payload["cwd"] = str(root)
        payload["tool_input"] = {"command": line}
        hook_code, out_text, _err = helpers.run_hook(
            payload, "gate", env=base_env(root)
        )
        out[line] = _verdict_of(hook_code, out_text)
    return out


# ------------------------------------------------------- drive's 3.5 table ----


def row_of(next_step: dict) -> int:
    """``drive``'s 3.5 table by its conditions: the one-based number of the
    first row that fits the route's ``next`` object. The workflow row fits
    only a bare command name, in lower-case letters, digits and hyphens, as
    N16 rules; any other shape of a workflow ``next`` falls to the last row."""
    kind = str(next_step.get("kind", ""))
    command = re.sub("^/vsdd-factory:", "", str(next_step.get("command", "")))
    args = next_step.get("args") or {}
    if kind == "workflow":
        return 1 if re.fullmatch(r"[a-z0-9-]+", command) else 5
    if kind == "human":
        return 2 if args.get("decisions") else 3
    if kind == "done":
        return 4
    return 5
