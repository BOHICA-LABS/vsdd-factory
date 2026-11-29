"""The ``machine.*`` rows of ``vsdd doctor`` (plan doctor.md 3.2, D3, D6).

Every row takes the one :class:`~vsdd.doctor.table.Env` and gives one line
or more; every child is capped, every answer is grammared, nothing raises.
The rows read real tools only through :mod:`vsdd.doctor.proc`'s ``run``,
whose environment the caller owns — the tests stand stand-ins in on
``PATH`` and never run a real tool against a host.
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from . import proc
from .table import Line, delivery_mode

__all__ = ["attribution", "claude_floor", "claude_version", "docker", "git_floor", "node",
           "python", "shim_row", "uv"]

_FLOOR_RE = re.compile(r">=(\d+\.\d+\.\d+)\Z")

#: The version question of plan 3.3, one definition in :mod:`proc` and this
#: re-export as the name the plan promises — a later row (origin-manifest's)
#: reads ``checks_machine.claude_version(environ)["version"]``.
claude_version = proc.claude_version


def _text(done: proc.Ran) -> str:
    return (done.out or "").strip()


def uv(env) -> list:
    """``uv --version``: unmeasured when uv cannot be asked."""
    done = proc.run(["uv", "--version"], environ=env.environ,
                    timeout=proc.CHILD_TIMEOUT)
    if done.reason != "" or done.code != 0:
        why = "uv is not on PATH" if done.reason == "missing" else "uv did not answer"
        return [Line("machine.uv", "unmeasured", why,
                     fix="install uv: brew install uv, or see https://docs.astral.sh/uv/")]
    return [Line("machine.uv", "ok", f"uv at {_text(done) or 'an unreadable version'}")]


def python(env) -> list:
    """``uv python find --no-python-downloads '>=3.11'``: the launcher's own
    question, asked as its ``interpreter_ok`` asks it — with a probe cache of
    the launcher's own, so a broken session cache is not misreported as a
    missing Python. Fail carries the launcher's ``msg_py_floor``, read from
    ``launch.sh`` so the message has one home."""
    environment = dict(env.environ)
    cache_root = environment.get("XDG_CACHE_HOME") \
        or str(Path(environment.get("HOME", "")) / ".cache")
    environment["UV_CACHE_DIR"] = str(Path(cache_root) / "vsdd-factory" / "probe-cache")
    done = proc.run(
        ["uv", "python", "find", "--no-python-downloads", ">=3.11"],
        environ=environment, timeout=proc.CHILD_TIMEOUT,
    )
    if done.reason == "missing":
        return [Line("machine.python", "unmeasured", "uv is not on PATH",
                     fix="install uv: brew install uv")]
    if done.reason != "":
        return [Line("machine.python", "unmeasured", "uv did not answer inside 10 s")]
    if done.code != 0:
        return [Line("machine.python", "fail", _msg_py_floor(env.plugin_root))]
    return [Line("machine.python", "ok", f"uv finds {_text(done)}")]


def _msg_py_floor(plugin_root: Path) -> str:
    """The launcher's own ``msg_py_floor`` (one home: ``py/launch.sh``), read
    from the ``sh`` assignment line's value; a diagnostic when the file is
    unreadable, never a near-copy that claims a remedy was read
    (WR-doctor-11)."""
    source = Path(plugin_root) / "py" / "launch.sh"
    try:
        text = source.read_text(encoding="utf-8")
        for line in text.splitlines():
            if line.startswith("msg_py_floor="):
                value = line.split("=", 1)[1].strip()
                if len(value) >= 2 and value.startswith('"') and value.endswith('"'):
                    value = value[1:-1]
                if value:
                    return value
    except OSError:
        pass
    return f"the launcher's floor message could not be read from {source}"


def git_floor(env) -> list:
    """``git --version`` through the one git helper. No version floor is
    asked for while team use is off; a git that cannot run is a fail."""
    from ..state.gitrun import GitError, git

    try:
        version = git(env.start, "--version", timeout=proc.CHILD_TIMEOUT).strip()
    except GitError as exc:
        return [Line("machine.git", "fail", f"git did not run: {exc}")]
    except OSError as exc:
        return [Line("machine.git", "fail", f"git did not run: {exc}")]
    return [Line("machine.git", "ok", version or "git ran without a readable version")]


def host_tool(env) -> list:
    """The host tool's presence and login (3.2), asked once and kept in
    ``env.cache`` for ``sandbox.host-api``. This module never names the tool:
    the answer's ``tool`` or the error's message does (D33-18)."""
    status = tool_status(env)
    name = str(status.get("tool", "the host tool"))
    reason = str(status.get("reason", ""))
    if status.get("found") and status.get("login"):
        return [Line("machine.host-tool", "ok", f"{name} is on PATH and logged in")]
    if reason in ("no_answer", "answer_unreadable"):
        what = ("did not answer inside the limit" if reason == "no_answer"
                else "answered what could not be read")
        return [Line("machine.host-tool", "unmeasured", f"{name} {what}")]
    how = "is not on PATH" if not status.get("found") else "is not logged in"
    fix = (f"log in: {name} auth login in a terminal" if status.get("found")
           else f"install {name}")
    return [Line("machine.host-tool", _grade(env), f"{name} {how}", fix=fix)]


def _grade(env) -> str:
    """Fail in ``pr`` mode, warn otherwise (3.2's ``machine.host-tool``):
    with no configuration there is no delivery mode, so warn (WR-doctor-6)."""
    return "fail" if delivery_mode(env) == "pr" else "warn"


def tool_status(env) -> dict:
    """The host tool's status, asked once per run and kept in ``env.cache``
    — the one home the ``machine.host-tool``, ``sandbox.host-api`` and
    ``delivery.*`` rows read (:mod:`vsdd.delivery.host`'s ``tool_status``
    never raises, D33-18)."""
    if "tool_status" not in env.cache:
        from ..delivery import host

        env.cache["tool_status"] = host.tool_status(env.start, environ=dict(env.environ))
    return env.cache["tool_status"]


def claude_floor(env) -> list:
    """The session's or the PATH's Claude Code against the plugin manifest's
    floor (D3, fact 4)."""
    manifest = Path(env.plugin_root) / ".claude-plugin" / "plugin.json"
    try:
        floor_text = str(json.loads(manifest.read_text(encoding="utf-8"))
                         ["engines"]["claude-code"])
    except (OSError, KeyError, ValueError):
        return [Line("machine.claude", "unmeasured",
                     "the plugin manifest's engines.claude-code is not readable")]
    found = _FLOOR_RE.match(floor_text.strip())
    if not found:
        return [Line("machine.claude", "unmeasured",
                     f"the manifest's floor {floor_text!r} is not >=N.N.N")]
    floor = found.group(1)
    answer = proc.claude_version(dict(env.environ))
    version = answer["version"]
    if not version:
        detail = f": {answer['reason']}" if answer["reason"] else ""
        return [Line("machine.claude", "unmeasured", f"no Claude Code version to read{detail}")]
    below = _below(version, floor)
    if below is None:
        return [Line("machine.claude", "unmeasured",
                     f"the version {version!r} is not N.N.N")]
    if below:
        return [Line(
            "machine.claude", "fail",
            f"Claude Code {version} is below the floor {floor}"
            + (f"; {answer['reason']}" if answer["reason"] else ""),
            fix="update Claude Code, then restart it",
        )]
    return [Line(
        "machine.claude", "ok",
        f"Claude Code {version} meets the floor {floor}"
        + (f"; {answer['reason']}" if answer["reason"] else ""),
    )]


def _below(version: str, floor: str) -> bool | None:
    """Numeric triple comparison (never textual); ``None`` when either side
    is not three integers."""
    def parts(text: str):
        bits = text.split(".")
        if len(bits) != 3 or not all(bit.isdigit() for bit in bits):
            return None
        return tuple(int(bit) for bit in bits)

    mine, wanted = parts(version), parts(floor)
    if mine is None or wanted is None:
        return None
    return mine < wanted


def node(env) -> list:
    """Node readiness (export 3.3): warn, for the ``npx`` servers, the export
    engines and the preview server need it."""
    from ..export import engine as eng

    status = eng.node_status(dict(env.environ))
    if status.get("ok"):
        return [Line("machine.node", "ok",
                     f"node {status.get('version', '')} and npx are on PATH")]
    why = {
        "npx_missing": "npx is not on PATH",
        "node_missing": "node is not on PATH",
        "version_unreadable": "node's version is not readable",
        "below_floor": f"node is below the floor {status.get('floor', '')}",
    }.get(str(status.get("reason", "")), "node is not ready")
    floor = str(status.get("floor", ""))
    return [Line("machine.node", "warn", why,
                 fix=f"install Node.js {floor} or newer: the npx servers, the export "
                     "engines and the preview server need it")]


def docker(env) -> list:
    """Docker: only ``vsdd obs`` needs it, and not ``current`` (3.2)."""
    if shutil.which("docker", path=str(env.environ.get("PATH", ""))):
        return [Line("machine.docker", "ok", "docker is on PATH")]
    return [Line("machine.docker", "warn", "docker is not on PATH",
                 fix="install Docker Desktop or another daemon: only vsdd obs needs it")]


def shim_row(env) -> list:
    """The terminal shim's state (3.5): warn unless the file is current."""
    from . import shim

    path = shim.path_of(dict(env.environ))
    state = shim.state(dict(env.environ))
    if state is None:
        return [Line("machine.shim", "unmeasured",
                     "no HOME is set: the shim's place is unknown")]
    if state == "current":
        return [Line("machine.shim", "ok", f"the shim at {path} is this plugin's")]
    if state == "old":
        return [Line("machine.shim", "warn", f"the shim at {path} is an older one",
                     fix="vsdd doctor --install-shim")]
    return [Line(
        "machine.shim", "warn",
        f"no shim is installed at {path}" if state == "absent"
        else f"{path} is not a shim this plugin wrote",
        fix="vsdd doctor --install-shim",
    )]


# ------------------------------------------------------------ attribution ---

def attribution(env) -> list:
    """The attribution setting, D6. Highest first:
    ``<top>/.claude/settings.local.json``, ``<top>/.claude/settings.json``,
    ``${CLAUDE_CONFIG_DIR:-~/.claude}/settings.json``. Off when the first
    file with an ``attribution`` object holds ``commit`` and ``pr`` empty,
    or when none does and the first with ``includeCoAuthoredBy`` holds
    ``false``. Managed and command-line settings are not read."""
    files = [
        Path(env.top) / ".claude" / "settings.local.json",
        Path(env.top) / ".claude" / "settings.json",
        _person_settings(env),
    ]
    include_off = None
    present = False
    for path in files:
        if not path.is_file():
            continue
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return [Line(
                "machine.attribution", "unmeasured",
                f"{path} is there but is not a JSON object",
            )]
        if not isinstance(document, dict):
            return [Line(
                "machine.attribution", "unmeasured",
                f"{path} is there but is not a JSON object",
            )]
        present = True
        value = document.get("attribution")
        if isinstance(value, dict):
            off = value.get("commit", None) == "" and value.get("pr", None) == ""
            return [_judged(off, env)]
        if include_off is None and "includeCoAuthoredBy" in document:
            include_off = document["includeCoAuthoredBy"] is False
    if not present:
        return [_judged(False, env)]
    return [_judged(include_off is True, env)]


_NOT_READ = ("Managed settings and command-line flags are not read: a "
             "command-line override can still add the trailers, and a model "
             "may write its own 'Generated with Claude Code' line in a "
             "free-form commit.")


def _judged(off: bool, env) -> Line:
    if off:
        return Line(
            "machine.attribution", "ok",
            "commit and pull-request attribution is switched off in the "
            f"settings. {_NOT_READ}",
        )
    return Line(
        "machine.attribution", "warn",
        f"the settings do not switch commit and pull-request attribution off. {_NOT_READ}",
        fix='add "attribution": {"commit": "", "pr": ""} to '
            f'{env.top}/.claude/settings.json — '
            "managed settings and command-line flags are not read",
    )


def _person_settings(env) -> Path:
    base = env.environ.get("CLAUDE_CONFIG_DIR") or ""
    if not base:
        base = str(Path(env.environ.get("HOME", "")) / ".claude")
    return Path(base) / "settings.json"
