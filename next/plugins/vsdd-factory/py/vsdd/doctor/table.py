"""The check table of ``vsdd doctor`` (plan doctor.md 3.2, D1, D2, 5.1).

A row is data: :class:`Check` names a module, a function and a need; the
function is imported when the row runs, and one that crashes is one fail
line while the rest of the table runs on (D2 — so ``doctor`` runs with the
manifest missing, and a later unit's row module never breaks the whole
report). :func:`run_checks` walks the rows in section order, then file
order; past the deadline the rows left answer ``unmeasured``.

A later unit adds its module and one row between the ``# >>> checks`` and
``# <<< checks`` markers (nothing else of this file); where its spec says
"does not change the exit status" its lines are never ``fail`` and its
function never raises for a missing input.
"""

from __future__ import annotations

import importlib
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Mapping

__all__ = ["CHECKS", "Check", "DEADLINE_SECONDS", "Env", "Line", "SECTIONS", "STATUSES",
           "ID_TAIL_RE", "environment", "run_checks"]

#: The section order of the report (3.2).
SECTIONS = ("machine", "project", "sandbox", "hooks", "delivery", "team", "origin")

#: The line statuses (D1). Only ``fail`` stops a factory run and gives exit 1.
STATUSES = ("ok", "warn", "fail", "unmeasured", "skipped")

#: The whole table's budget (3.2): past it, the rows left are unmeasured.
DEADLINE_SECONDS = 90.0

#: The ``<x>`` of a sub-line ``<row id>.<x>`` (3.2).
ID_TAIL_RE = re.compile(r"\A[a-z0-9][a-z0-9.-]*\Z")


@dataclass(frozen=True)
class Check:
    """One row of the table (3.2): ``run`` is ``pkg.module:function``;
    ``needs`` is ``none``, ``project``, ``config`` or ``ready``."""

    id: str
    section: str
    run: str
    needs: str = "none"


@dataclass(frozen=True)
class Line:
    """One answer of one row (3.1): what the report prints and counts."""

    id: str
    status: str
    summary: str
    fix: str = ""
    data: dict = field(default_factory=dict)


@dataclass
class Env:
    """Everything one ``doctor`` run's rows read (3.2). ``top`` is the root,
    else git's top level, else ``start``; ``config`` is ``None`` when it did
    not load, with the loader's text in ``config_error``; ``terminal`` is
    D4's test — no caller key and a terminal on input."""

    inv: object
    start: Path
    root: Path | None
    top: Path
    condition: str
    config: object | None
    config_error: str
    environ: Mapping[str, str]
    plugin_root: Path
    deadline: float
    cache: dict = field(default_factory=dict)
    terminal: bool = False


def environment(inv) -> Env:
    """The :class:`Env` of one invocation, built without raising: a
    configuration that does not load is ``config_error`` (D1: an invalid
    ``factory.toml`` is a line, never exit 2)."""
    start = Path(inv.start)
    root = inv.root if inv.root is not None and Path(inv.root).is_dir() else None
    config = None
    config_error = ""
    if root is not None:
        try:
            config = inv.config
        except (ValueError, OSError) as exc:  # ConfigError is a ValueError
            config_error = str(exc)
    return Env(
        inv=inv,
        start=start,
        root=root,
        top=_top_of(start, root),
        condition=inv.condition,
        config=config,
        config_error=config_error,
        environ=inv.environ,
        plugin_root=Path(inv.plugin_root),
        deadline=time.monotonic() + DEADLINE_SECONDS,
        terminal=inv.caller_key is None and inv.stdin_tty,
    )


def _top_of(start: Path, root: Path | None) -> Path:
    """``root``, else git's top level, else ``start`` (3.2)."""
    if root is not None:
        return root
    from ..state.gitrun import GitError, git

    try:
        found = git(start, "rev-parse", "--show-toplevel", timeout=5).strip()
        if found:
            return Path(found)
    except (GitError, OSError, ValueError):
        pass
    return start


def delivery_mode(env: Env) -> str:
    """The configured delivery mode (D9, D10), one home for the rows that
    grade by it: ``""`` when no configuration loaded — outside ``pr`` the
    host tool is a warn, not a fail (plan 3.2, WR-doctor-6)."""
    if env.config is None:
        return ""
    try:
        return str(env.config.get("delivery", "mode"))
    except (KeyError, TypeError, AttributeError):
        return ""


def _needs_met(env: Env, need: str) -> bool:
    if need == "none":
        return True
    if env.root is None:
        return False
    if need == "project":
        return True
    if need == "config":
        return env.config is not None
    if need == "ready":
        return env.condition == "ready"
    return False


def _import(pointer: str) -> Callable:
    module, _, function = pointer.partition(":")
    if not module or not function:
        raise ValueError(f"a check's run is 'pkg.module:function', got {pointer!r}")
    return getattr(importlib.import_module(module), function)


def _ordered(checks) -> list:
    rank = {name: number for number, name in enumerate(SECTIONS)}
    return sorted(enumerate(checks), key=lambda pair: (rank.get(pair[1].section, len(SECTIONS)),
                                                       pair[0]))


def _crashed(check: Check, error: BaseException) -> Line:
    return Line(
        check.id,
        "fail",
        f"the check crashed: {type(error).__name__}: {error}",
    )


def _aligned(check: Check, lines) -> list[Line]:
    """The lines of one row that speak this unit's grammar (5.1): a known
    status, and the row's id or ``<row id>.<x>``. Anything else is a crash
    the row did not admit to."""
    out = []
    for line in lines:
        status = getattr(line, "status", None)
        ident = getattr(line, "id", "")
        good_id = ident == check.id or (
            isinstance(ident, str)
            and ident.startswith(f"{check.id}.")
            and bool(ID_TAIL_RE.match(ident[len(check.id) + 1:]))
        )
        if status not in STATUSES or not good_id:
            raise ValueError(f"line {ident!r} of {check.id} is outside the table's grammar")
        out.append(line)
    return out


#: One row a line; between these markers a later unit adds its own (R6),
#: whole and never reordered: ``Check(id, section, run, needs="none")``.
CHECKS = (
    # >>> checks
    Check("machine.uv", "machine", "vsdd.doctor.checks_machine:uv"),
    Check("machine.python", "machine", "vsdd.doctor.checks_machine:python"),
    Check("machine.git", "machine", "vsdd.doctor.checks_machine:git_floor"),
    Check("machine.host-tool", "machine", "vsdd.doctor.checks_machine:host_tool"),
    Check("machine.claude", "machine", "vsdd.doctor.checks_machine:claude_floor"),
    Check("machine.node", "machine", "vsdd.doctor.checks_machine:node"),
    Check("machine.docker", "machine", "vsdd.doctor.checks_machine:docker"),
    Check("machine.shim", "machine", "vsdd.doctor.checks_machine:shim_row"),
    Check("machine.attribution", "machine", "vsdd.doctor.checks_machine:attribution"),
    Check("machine.curl", "machine", "vsdd.doctor.checks_jobs:curl"),
    Check("project.state", "project", "vsdd.doctor.checks_project:state"),
    Check("project.config", "project", "vsdd.doctor.checks_project:config_row",
          needs="project"),
    Check("project.events", "project", "vsdd.doctor.checks_project:events", needs="project"),
    Check("project.detect", "project", "vsdd.doctor.checks_project:detect", needs="config"),
    Check("project.test-report", "project", "vsdd.doctor.checks_project:test_report",
          needs="config"),
    Check("project.storybook", "project", "vsdd.doctor.checks_project:storybook",
          needs="config"),
    Check("sandbox.state-dir", "sandbox", "vsdd.doctor.checks_sandbox:state_dir",
          needs="project"),
    Check("sandbox.worktrees-dir", "sandbox", "vsdd.doctor.checks_sandbox:worktrees_dir",
          needs="project"),
    Check("sandbox.git-worktrees", "sandbox", "vsdd.doctor.checks_sandbox:git_worktrees",
          needs="ready"),
    Check("sandbox.signing", "sandbox", "vsdd.doctor.checks_sandbox:signing",
          needs="project"),
    Check("sandbox.uv-cache", "sandbox", "vsdd.doctor.checks_sandbox:uv_cache"),
    Check("sandbox.bytecode-cache", "sandbox", "vsdd.doctor.checks_sandbox:bytecode_cache"),
    Check("sandbox.git-remote", "sandbox", "vsdd.doctor.checks_sandbox:git_remote",
          needs="project"),
    Check("sandbox.host-api", "sandbox", "vsdd.doctor.checks_sandbox:host_api",
          needs="config"),
    Check("hooks.live", "hooks", "vsdd.doctor.checks_hooks:live", needs="project"),
    Check("hooks.selftest", "hooks", "vsdd.doctor.checks_hooks:selftest_row"),
    Check("delivery.mode", "delivery", "vsdd.doctor.checks_delivery:mode", needs="config"),
    Check("delivery.branches", "delivery", "vsdd.doctor.checks_delivery:branches",
          needs="config"),
    Check("delivery.hub", "delivery", "vsdd.doctor.checks_hub:members", needs="config"),
    Check("team.preflight", "team", "vsdd.doctor.checks_team:preflight", needs="config"),
    Check("team.addresses", "team", "vsdd.doctor.checks_team:addresses", needs="config"),
    Check("team.state-length", "team", "vsdd.doctor.checks_team:state_length", needs="config"),
    Check("team.rules", "team", "vsdd.doctor.checks_team:rules", needs="config"),
    Check("origin.install", "origin", "vsdd.doctor.checks_origin:install"),
    Check("origin.report", "origin", "vsdd.doctor.checks_origin_report:report", needs="project"),
    # <<< checks
)


def run_checks(env: Env, checks=CHECKS) -> list:
    """Every row, in section order then file order (3.2). Past the deadline
    the rows left answer ``unmeasured``; a row that crashes is one fail line
    and the rest runs (5.1)."""
    out: list = []
    for _position, check in _ordered(checks):
        if time.monotonic() > env.deadline:
            out.append(Line(
                check.id, "unmeasured",
                "the check ran out of time: run vsdd doctor again to measure it",
                fix="run vsdd doctor again when the machine is quieter",
            ))
            continue
        if not _needs_met(env, check.needs):
            out.append(_unmet(env, check))
            continue
        try:
            function = _import(check.run)
            produced = _aligned(check, tuple(function(env) or ()))
        except Exception as exc:  # noqa: BLE001 - the one broad except of 5.1
            out.append(_crashed(check, exc))
            continue
        out.extend(produced)
    return out


def _unmet(env: Env, check: Check) -> Line:
    if env.root is None:
        return Line(
            check.id, "skipped", "no project here: this check needs an initialised project"
        )
    if check.needs == "config":
        detail = f": {env.config_error}" if env.config_error else ""
        return Line(
            check.id, "unmeasured", f"the configuration did not load{detail}", fix=""
        )
    return Line(
        check.id, "unmeasured",
        f"the state directory is not mounted (condition {env.condition!r})",
        fix="/vsdd-factory:status --fix",
    )


# ------------------------------------------------------------- the table -----