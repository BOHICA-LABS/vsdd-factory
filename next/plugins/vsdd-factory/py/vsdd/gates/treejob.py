"""The check table of the wave gate (plan gate-wave.md 3.3; RESOLUTIONS-gates
P2, the promise to ``wave-checks``).

A check is one row of ``gate_wave.CHECKS``: a :class:`Check` whose ``due``
says whether it runs at all, whose ``commands`` run in the integration tree
(:const:`SHARED`) or in a detached tree of its own (:const:`OWN`), and whose
``judge`` reads what ran and answers an :class:`Outcome`. ``run_checks`` runs
every due check's commands as lanes of one child process (D3: checks in
different trees run at once, one tree's commands in table order), then judges
in table order, and answers one :class:`Measured`.

Nothing here is wave-specific: the rows make the job. ``finding`` is the one
builder of a check's finding, valid against ``finding.schema.json``.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import os
import re
import shlex
import sys
import traceback
from contextlib import ExitStack
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Mapping, Sequence

from ..state.artifacts import _FLAT_LINE_LIMIT
from ..state.store import root_of, safe_segment

__all__ = ["OWN", "SHARED", "Check", "Cmd", "Measured", "Outcome", "Ran", "Scope", "TreeJobError", "carried", "command_of", "finding", "load", "run_checks"]  # fmt: skip

#: The measured tree: the integration worktree itself.
SHARED = "shared"
#: One detached tree per check, ``.worktrees/_tmp-<check>-<job key>``.
OWN = "own"

_NAME_RE = re.compile(r"^[a-z][a-z0-9_.-]*$")

#: The configuration key of a check's command, when the check's name is not
#: the key itself (the suite runs ``commands.test``).
_COMMAND_KEYS = {"suite": "test"}


def command_of(check: str) -> str:
    """The configuration key of a check's command: ``suite`` runs
    ``commands.test``; every other check's key is its own name."""
    return _COMMAND_KEYS.get(check, check)

#: The most a finding key may hold (C2-1, one cutter; C1-1, flat-line safe by
#: construction): a fix story's flat frontmatter line must carry the key as
#: ``source: "<key>"``, so the key is cut to the artifacts rule's flat line
#: less that envelope — at most 190 characters, still within the finding
#: schema's 200.
KEY_LIMIT = _FLAT_LINE_LIMIT - len('source: ""')

#: The length of a finding key before the digest tail (``~`` and 16 hex of
#: the key's SHA-256).
KEY_BODY = KEY_LIMIT - 17


class TreeJobError(Exception):
    """The table is broken (a row does not load, ``only`` names no row); its
    text is the failure line."""


@dataclass(frozen=True)
class Cmd:
    """One command of a check: a name unique in the job, the shell line, and
    the tree it runs in."""

    name: str
    shell: str
    tree: str = SHARED

    def __post_init__(self) -> None:
        if not _NAME_RE.fullmatch(self.name):
            raise TreeJobError(f"check command name {self.name!r} is not a valid name")
        if self.tree not in (SHARED, OWN):
            raise TreeJobError(f"check command {self.name!r} runs in tree {self.tree!r}")


@dataclass(frozen=True)
class Ran:
    """How one command ended; ``code`` is -1 when the command did not run."""

    code: int
    seconds: float
    output: str
    cwd: str


@dataclass
class Scope:
    """What a check sees: the measured tree and the wave around it.

    ``stories`` are the wave's delivered members, as story units. ``run`` is
    filled in by :func:`run_checks` (or by the caller of a hand-built scope):
    a callable ``(command, name="rerun") -> Ran`` that runs one more command
    in the shared tree after the lanes.
    """

    root: object
    gate: str
    subject: str
    cycle: str
    base: str
    head: str
    tree: Path
    config: object
    stories: list = field(default_factory=list)
    key: str = ""
    run: Callable | None = None
    #: The member's name (G2): ``""`` in a single project and at the hub
    #: level; in a member's run ``root`` stays the hub's root.
    repo: str = ""


@dataclass(frozen=True)
class Check:
    """One row of the table; ``due`` answers ``""`` or why it is not due."""

    name: str
    due: Callable
    commands: Callable
    judge: Callable
    fix_group: str = ""

    def __post_init__(self) -> None:
        if not _NAME_RE.fullmatch(self.name):
            raise TreeJobError(f"check name {self.name!r} is not a valid name")


@dataclass(frozen=True)
class Outcome:
    """One check's verdict; the check passes when ``failures`` is empty."""

    failures: Sequence[str] = ()
    findings: Sequence[dict] = ()
    flaky: Sequence[str] = ()
    metrics: Mapping = field(default_factory=dict)


@dataclass
class Measured:
    """The whole table's answer: every check judged, in table order.

    ``check_of`` maps a finding's key to the check that produced it — the
    one home of that tie, so a reader never parses the key's tail (which a
    long key cuts)."""

    passed: bool
    failures: list
    findings: list
    flaky: list
    metrics: dict
    log: str
    groups: dict
    times: dict = field(default_factory=dict)
    check_of: dict = field(default_factory=dict)


def load(rows: Sequence[tuple]) -> tuple:
    """Import each row's ``"<module>:<ATTR>"`` and return the checks. A row
    that does not load, an attribute that is no :class:`Check`, a repeated or
    invalid name: :class:`TreeJobError`, whose text is the failure line."""
    built: list[Check] = []
    for row in rows:
        name, dotted = row
        if not _NAME_RE.fullmatch(str(name)):
            raise TreeJobError(f"check name {name!r} is not a valid name")
        if any(one.name == name for one in built):
            raise TreeJobError(f"check {name!r} is in the table twice")
        module_part, _, attr = str(dotted).partition(":")
        if not module_part or not attr:
            raise TreeJobError(f"check {name!r} row {dotted!r} is not module:ATTR")
        try:
            module = importlib.import_module(module_part)
            check = getattr(module, attr)
        except Exception as exc:  # a broken row is a loud failure (5.1 h)
            raise TreeJobError(f"check {name} cannot be loaded: {exc}") from exc
        if not isinstance(check, Check):
            raise TreeJobError(f"check {name!r} row {dotted!r} is not a treejob.Check")
        if check.name != name:
            raise TreeJobError(f"check {name!r} row holds the name {check.name!r}")
        built.append(check)
    return tuple(built)


def _output_of(scope: Scope, name: str) -> Path:
    return root_of(scope.root) / ".factory" / "local" / "tmp" / f"{scope.key}.{name}.out"


def run_checks(ctx, scope: Scope, checks: Sequence[Check], *, only: str = "") -> Measured:
    """Run every due check's commands as lanes, then judge in table order.

    ``only`` narrows the table to one check by name (D11: ``gate wave`` has
    none; ``gate release`` does). ``JobTimeout`` from ``ctx.run`` passes; a
    row function that raises is the one broad except — the check fails with
    ``check <name> crashed: ...``, its traceback lands in the job log, the
    others are judged.
    """
    if only:
        picked = [one for one in checks if one.name == only]
        if not picked:
            raise TreeJobError(f"no check named {only!r} is in the table")
        checks = picked
    scope.run = _runner(ctx, scope)
    dues: dict[str, str] = {}
    commands: dict[str, list[Cmd]] = {}
    crashes: dict[str, Exception] = {}
    for check in checks:
        try:
            dues[check.name] = check.due(scope) or ""
        except Exception as exc:
            _crashed(ctx, check.name, exc)
            crashes[check.name] = exc
            dues[check.name] = ""
            commands[check.name] = []
            continue
        if dues[check.name]:
            continue
        try:
            commands[check.name] = [one for one in check.commands(scope) if isinstance(one, Cmd)]
        except Exception as exc:
            _crashed(ctx, check.name, exc)
            crashes[check.name] = exc
            commands[check.name] = []
    with ExitStack() as stack:
        plan_path, plan, cwds = _plan_of(stack, scope, checks, commands)
        times = _run_lanes(ctx, scope, plan_path, plan)
    return _judge_all(ctx, scope, checks, dues, commands, times, crashes, cwds)


def _crashed(ctx, name: str, exc: Exception) -> None:
    log = getattr(ctx, "log", None)
    if not log:
        return
    try:
        log = Path(log)
        log.parent.mkdir(parents=True, exist_ok=True)
        with open(log, "ab") as sink:
            sink.write(f"check {name} crashed:\n".encode("utf-8"))
            sink.write(traceback.format_exc().encode("utf-8"))
    except OSError:
        pass


def _runner(ctx, scope: Scope):
    """The ``Scope.run`` half (3.3): one more command in the shared tree."""

    def run(command: str, name: str = "rerun") -> Ran:
        output = _output_of(scope, name)
        done = ctx.run(command, cwd=Path(scope.tree), output=output)
        return Ran(done.returncode, done.seconds, str(output), str(scope.tree))

    return run


def _plan_of(stack: ExitStack, scope: Scope, checks, commands):
    """Group every command into lanes — one shared lane in table order, one
    lane per own tree — make the own trees (living until the stack closes),
    and write the plan file. One OWN tree a check (D3, P2): the check's OWN
    commands share it and run in table order."""
    from ..state import worktrees
    from ..state.store import write_via_tmp

    shared: list[dict] = []
    own_lanes: list[list[dict]] = []
    cwds: dict[str, str] = {}
    for check in checks:
        check_commands = commands.get(check.name, ())
        own_commands = [one for one in check_commands if one.tree == OWN]
        if own_commands:
            name = f"{safe_segment(check.name)}-{scope.key}"
            tree = stack.enter_context(
                worktrees.detached(root_of(scope.root), scope.head, name,
                                   repo=scope.repo)
            )
            lane = [
                {
                    "name": command.name,
                    "shell": command.shell,
                    "cwd": str(tree),
                    "output": str(_output_of(scope, command.name)),
                }
                for command in own_commands
            ]
            own_lanes.append(lane)
            for entry in lane:
                cwds[entry["name"]] = entry["cwd"]
        for command in check_commands:
            if command.tree != OWN:
                cwds[command.name] = str(scope.tree)
        shared.extend(
            {
                "name": command.name,
                "shell": command.shell,
                "cwd": str(scope.tree),
                "output": str(_output_of(scope, command.name)),
            }
            for command in check_commands
            if command.tree != OWN
        )
    tmp_dir = root_of(scope.root) / ".factory" / "local" / "tmp"
    plan = {"lanes": [shared, *own_lanes], "result": str(tmp_dir / f"{scope.key}.lanes.json")}
    plan_path = tmp_dir / f"{scope.key}.lanes.plan"
    write_via_tmp(plan_path, json.dumps(plan).encode("utf-8"))
    return plan_path, plan, cwds


def _run_lanes(ctx, scope: Scope, plan_path: Path, plan: dict) -> dict:
    """One ``ctx.run`` of the lanes script; answers ``{name: timing}`` from
    the result file (empty when the lanes left none, 5.1 j)."""
    script = Path(__file__).resolve().parent / "treejob_lanes.py"
    command = (
        f"{shlex.quote(sys.executable)} -I -B {shlex.quote(str(script))} "
        f"{shlex.quote(str(plan_path))}"
    )
    output = root_of(scope.root) / ".factory" / "local" / "tmp" / f"{scope.key}.lanes.out"
    ctx.run(command, cwd=Path(scope.tree), output=output)
    result = Path(plan["result"])
    timings: dict = {}
    try:
        loaded = json.loads(result.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            timings = loaded
    except (OSError, ValueError):
        timings = {}
    finally:
        for path in (result, plan_path):
            try:
                os.unlink(path)
            except OSError:
                pass
    return timings


def _exit_of(ran: dict) -> int:
    """The row's exit: the first nonzero code of its commands, else 0."""
    codes = [one.code for one in ran.values()]
    return next((code for code in codes if code != 0), 0)


def _judge_all(ctx, scope: Scope, checks, dues, commands, times, crashes, cwds) -> Measured:
    """Judge in table order. Each ``Ran`` carries the cwd its lane recorded
    (WR-wave-checks-1: an OWN command's cwd is the detached tree it ran in,
    not the integration tree), so a check that reads a written file by an
    absolute key resolves it under the tree the command ran in."""
    failures: list[str] = []
    findings: list[dict] = []
    flaky: list[str] = []
    metrics: dict = {"checks": {}, "skipped": {}}
    groups: dict[str, list[str]] = {}
    check_of: dict[str, str] = {}
    log_parts: list[str] = []
    for check in checks:
        reason = dues.get(check.name, "")
        if reason:
            metrics["skipped"][check.name] = reason
            continue
        ran: dict[str, Ran] = {}
        for command in commands.get(check.name, ()):
            where = cwds.get(command.name, str(scope.tree))
            timing = times.get(command.name)
            if timing is None:
                # The lanes left no result for it: the command did not run.
                ran[command.name] = Ran(-1, 0.0, str(_output_of(scope, command.name)), where)
            else:
                ran[command.name] = Ran(
                    int(timing.get("code", -1)),
                    float(timing.get("seconds", 0.0)),
                    str(_output_of(scope, command.name)),
                    where,
                )
        crash = crashes.get(check.name)
        if crash is not None:
            # A due() or commands() that raised: the check fails with the
            # crash line (5.1 j), it is never reported as skipped.
            answer = Outcome(
                failures=[f"check {check.name} crashed: {type(crash).__name__}: {crash}"]
            )
        else:
            try:
                answer = check.judge(scope, ran)
                if not isinstance(answer, Outcome):
                    answer = Outcome(failures=[f"check {check.name} judged wrongly"])
            except Exception as exc:  # the one broad except (5.1 j)
                _crashed(ctx, check.name, exc)
                answer = Outcome(failures=[f"check {check.name} crashed: {type(exc).__name__}: {exc}"])
        failures.extend(answer.failures)
        findings.extend(answer.findings)
        flaky.extend(answer.flaky)
        row_seconds = round(sum(one.seconds for one in ran.values()), 3) if ran else 0.0
        row_exit = _exit_of(ran)
        passed = not answer.failures
        metrics["checks"][check.name] = {
            "passed": passed,
            "seconds": row_seconds,
            "exit": row_exit,
            **dict(answer.metrics),
        }
        if check.fix_group and answer.findings:
            groups.setdefault(check.fix_group, []).extend(
                str(one.get("key", "")) for one in answer.findings
            )
        for made in answer.findings:  # the tie a reader of the result needs
            check_of.setdefault(str(made.get("key", "")), check.name)
        log_parts.append(
            f"# {check.name}: {'passed' if passed else 'failed'}"
            + (f" ({'; '.join(answer.failures)})" if answer.failures else "")
        )
    return Measured(
        passed=not failures,
        failures=failures,
        findings=findings,
        flaky=flaky,
        metrics=metrics,
        log="\n".join(log_parts),
        groups=groups,
        times=dict(times),
        check_of=check_of,
    )


#: The finding schema's ``repro`` ``maxLength``; a longer repro is cut to
#: the cap and ends in ``REPRO_CUT``, so the reader knows it was cut and
#: that the whole command is in the check's log.
REPRO_MAX = 800
REPRO_CUT = " [cut: longer than 800 characters]"


def finding(
    scope: Scope,
    check: str,
    *,
    title: str,
    observed: str,
    repro: str,
    path: str = "",
    clause: str = "",
    category: str = "integration",
    level: str = "integration",
    owner: str = "implementer",
    expected: str = "",
    suggestion: str = "",
) -> dict:
    """The one builder of a check's finding (D7): valid against
    ``finding.schema.json``, the key stable per defect, the location pointing
    at a file of the measured tree (the default is the project
    configuration, which every tree has)."""
    if not repro:
        raise ValueError("a finding needs a repro")
    where = path or ".factory/factory.toml"
    key = f"{category}:{where}:{scope.subject}/{check}"
    if clause:
        key = f"{key}.{clause}"
    key = _key_of(key)
    stored_repro = str(repro)
    if len(stored_repro) > REPRO_MAX:
        stored_repro = stored_repro[: REPRO_MAX - len(REPRO_CUT)] + REPRO_CUT
    return {
        "key": key,
        "title": str(title)[:160],
        "severity": "high",
        "category": str(category),
        "scope": str(level),
        "owner": str(owner),
        "location": {"path": where},
        "spec_ref": str(clause),
        "repro": stored_repro,
        "observed": str(observed)[:600],
        "expected": str(expected)[:600],
        "suggestion": str(suggestion)[:600],
    }


def carried(key: str) -> bool:
    """The reader's own rule (C1-1): true only when ``source: "<key>"`` is
    one line by :meth:`str.splitlines`, within the artifacts rule's flat-line
    limit, and the frontmatter reader reads that line back as exactly the
    key. A key that is carried sits on a fix story's ``source:`` line
    verbatim; every other key takes the digest form of ``_key_of``."""
    line = f'source: "{key}"'
    if len(line) > _FLAT_LINE_LIMIT or len(line.splitlines()) != 1:
        return False
    from ..frontmatter import FrontmatterError, parse

    try:
        return parse(f"---\n{line}\n---\n").get("source") == key
    except FrontmatterError:
        return False


def _key_of(key: str) -> str:
    """The key within the flat frontmatter line that will carry it as a fix
    story's ``source`` (D7, C2-1, C1-1): a carried key as it is; any other
    key as its head — every character that is not printable, a quote or a
    backslash replaced by ``_`` — then a tilde and 16 hex of the SHA-256 of
    the whole key. The form is pure in the key, so the same key always takes
    the same shape and a story served once is found again by its source
    instead of being written twice."""
    if carried(key):
        return key
    body = "".join(
        character if character.isprintable() and character not in '"\\' else "_"
        for character in key[:KEY_BODY]
    )
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]
    return f"{body}~{digest}"
