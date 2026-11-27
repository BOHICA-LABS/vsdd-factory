"""``vsdd obs``: the observability stack's lifecycle commands
(commands/obs.md 3.3, D9 to D13).

Ten commands, a port of the old ``bin/factory-obs`` plus ``telemetry``. Only
``telemetry`` needs an initialised project; the rest work anywhere a person
runs them. Docker's output of ``up``, ``down`` and ``reset`` goes to
descriptor 2. Every refusal of 5.1 and 5.2 leaves as a :class:`StackError`
turned into the dispatcher's ``Refuse`` (exit 2); a differing telemetry
value is M4 and exit 1. One lock, one owner lookup, one record: 5.2.
"""

from __future__ import annotations

import argparse
import os
import shutil
from pathlib import Path

from ..observe import stack
from ..observe.stack import StackError
from ..project import find_project_root
from .dispatch import Command, Invocation, Refuse, Reply

__all__ = ["COMMANDS"]


# ---------------------------------------------------------------- helpers ---

def guarded(run):
    """The one failure boundary of the module: a :class:`StackError` or an
    :class:`OSError` leaves as the dispatcher's :class:`Refuse` (exit 2);
    nothing broader is caught."""

    def run_guarded(inv, args):
        try:
            return run(inv, args)
        except StackError as exc:
            raise Refuse(str(exc)) from exc
        except OSError as exc:
            raise Refuse(str(exc)) from exc

    return run_guarded


def _root_or_none(inv: Invocation):
    return inv.root


def _cfg(inv: Invocation):
    return stack.cfg_dir(inv.environ.get("HOME"))


def _base(inv: Invocation):
    return stack.compose_base(inv.plugin_root)


def _require_docker(inv: Invocation) -> None:
    """``docker`` on PATH and ``docker compose version`` working (5.1 h)."""
    path = inv.environ.get("PATH", "")
    if shutil.which("docker", path=path) is None:
        raise StackError(
            "no_docker",
            "docker is not on PATH; install Docker (Desktop) and the compose plugin",
        )
    stack.compose_version(inv.environ)


def _require_ports(inv: Invocation) -> None:
    """All five ``VSDD_OBS_*_PORT`` variables well-formed (5.1 g): compose
    interpolates all of them whatever the command does, so every command
    checks every variable before anything is written or run."""
    stack.ports(inv.environ)


def _listing(inv: Invocation):
    """One owner lookup decides the command (5.2)."""
    return stack.docker_compose_ls(_base(inv), stack.ovr_path(_cfg(inv)), inv.environ)


def _mounted(inv: Invocation):
    """The registry's entries classified against the disk."""
    lines = stack.read_registry(_cfg(inv))
    return stack.classify(stack.registry_entries(lines))


# ------------------------------------------------------------------- runs ---

def _run_up(inv: Invocation, args) -> Reply:
    if getattr(args, "adopt", False):
        # D13: the person check comes first, before docker is looked for.
        inv.require_person("obs up --adopt")
    _require_ports(inv)
    _require_docker(inv)
    cfg = _cfg(inv)
    with stack.obs_lock(cfg):
        # 5.2: the lookup, like every read, sits under the lock.
        listing = _listing(inv)
        record = stack.read_record(cfg)
        state = stack.owner(listing, record)
        if state == "foreign" and not getattr(args, "adopt", False):
            raise StackError("foreign", stack.foreign_message(listing))
        stack.clean_tmp(cfg)
        lines = stack.read_registry(cfg)
        registered_now = False
        if _root_or_none(inv) is not None:
            registered_now = stack.write_registry_line(
                cfg, lines, add=str(_root_or_none(inv)), drop=None
            )
        mounted, projects = _mounted(inv)
        if not mounted:
            raise StackError("no_project", stack.M3_NO_PROJECT)
        for root in mounted:  # a mount mints no root-owned directory
            stack.events_dir_of_project(root).mkdir(parents=True, exist_ok=True)
        ovr = stack.write_override(cfg, [{"root": root, "name": stack.safe_name(root)} for root in mounted])
        base = _base(inv)
        config_files = [str(base), str(ovr)]
        previous = list(record["config_files"]) if record else []
        stack.write_record(cfg, config_files, previous)
        compose_exit, _ = stack.run_compose(["up", "-d"], base, ovr, inv.environ)
    ok = compose_exit == 0
    return Reply(
        ok=ok,
        data={
            "registered": registered_now or _is_registered(cfg, inv),
            "projects": projects,
            "override": str(ovr),
            "owner": state,
            "compose_exit": compose_exit,
        },
        code=None if ok else 1,
    )


def _is_registered(cfg, inv) -> bool:
    if _root_or_none(inv) is None:
        return False
    return str(inv.root) in stack.registry_entries(stack.read_registry(cfg))


def _run_down(inv: Invocation, args) -> Reply:
    del args
    return _down_like(inv, ["down"])


def _run_reset(inv: Invocation, args) -> Reply:
    del args
    return _down_like(inv, ["down", "-v"])


def _down_like(inv: Invocation, words) -> Reply:
    _require_ports(inv)
    _require_docker(inv)
    cfg = _cfg(inv)
    with stack.obs_lock(cfg):
        # 5.2: from the first read to the last write, decisions included.
        listing = _listing(inv)
        record = stack.read_record(cfg)
        state = stack.owner(listing, record)
        if state == "foreign":
            raise StackError("foreign", stack.foreign_message(listing))
        if state == "absent" and words == ["down", "-v"] and not record:
            raise StackError("no_record", stack.M2_NO_RECORD)
        if state == "absent" and words == ["down"]:
            # Nothing ran, and the answer says so: ok, exit 0, compose_exit null.
            return Reply(ok=True, data={"owner": state, "compose_exit": None})
        stack.clean_tmp(cfg)
        compose_exit, _ = stack.run_compose(words, _base(inv), stack.ovr_path(cfg), inv.environ)
    ok = compose_exit == 0
    return Reply(ok=ok, data={"owner": state, "compose_exit": compose_exit}, code=None if ok else 1)


def _run_status(inv: Invocation, args) -> Reply:
    del args
    _require_ports(inv)
    _require_docker(inv)
    cfg = _cfg(inv)
    listing = _listing(inv)
    state = stack.owner(listing, stack.read_record(cfg))
    running = stack.compose_ps_running(_base(inv), stack.ovr_path(cfg), inv.environ)
    # The person-facing picture of the same project, off stdout like every
    # other compose output.
    stack.run_compose(["ps"], _base(inv), stack.ovr_path(cfg), inv.environ)
    ok = running > 0
    return Reply(ok=ok, data={"owner": state, "running": running}, code=None if ok else 1)


def _run_logs(inv: Invocation, args) -> Reply:
    _require_ports(inv)
    _require_docker(inv)
    cfg = _cfg(inv)
    # The one owner lookup every command shares (5.2): an unreadable
    # listing is exit 2 for `logs` too.
    _listing(inv)
    compose_exit, captured = stack.run_compose(
        ["logs", "--tail", str(args.tail), "otel-collector", "grafana"],
        _base(inv),
        stack.ovr_path(cfg),
        inv.environ,
        to_stderr=False,
    )
    ok = compose_exit == 0
    lines = len([line for line in captured.splitlines() if line.strip()])
    return Reply(
        ok=ok,
        data={"compose_exit": compose_exit, "lines": lines},
        text=captured or None,
        code=None if ok else 1,
    )


def _run_dashboard(inv: Invocation, args) -> Reply:
    del args
    port = stack.ports(inv.environ)["VSDD_OBS_GRAFANA_PORT"]
    url = f"http://localhost:{port}"
    return Reply(ok=True, data={"url": url}, text=url)


def _absolute_against_start(inv: Invocation, target: str) -> str:
    """PATH resolved against the invocation's start (the ``-C`` directory,
    else the working directory) — never against the process's own working
    directory, which a ``-C`` run must not consult."""
    path = Path(target)
    if not path.is_absolute():
        path = inv.start / path
    return os.path.normpath(str(path))


def _registration_target(inv: Invocation, target: str) -> str:
    """The registry line a ``register`` of PATH adds: an existing directory,
    resolved through ``find_project_root`` (D10). A PATH that does not exist
    is a refusal, never an ancestor's registration."""
    here = Path(_absolute_against_start(inv, target))
    if not here.is_dir():
        raise StackError("no_such_path", f"no such directory: {target}")
    found = find_project_root(here, home=inv.environ.get("HOME"))
    if found is None:
        raise StackError("not_a_project", f"no initialised vsdd-factory project at or above {target}")
    return str(found)


def _unregistration_target(inv: Invocation, target: str, entries) -> str:
    """The registry line an ``unregister`` of PATH drops: the PATH text
    itself when it is a line — a registry line need not be the normalised
    spelling of an existing project (an entry may be gone or not
    initialised, and an old registry may hold more) — else the absolute
    normalised form, else, for an existing directory, its project through
    ``find_project_root``."""
    if target in entries:
        return target
    literal = _absolute_against_start(inv, target)
    if literal in entries:
        return literal
    if Path(literal).is_dir():
        found = find_project_root(literal, home=inv.environ.get("HOME"))
        if found is not None:
            return str(found)
    raise StackError("not_a_project", f"no initialised vsdd-factory project at or above {target}")


def _run_register(inv: Invocation, args) -> Reply:
    target = args.path
    if target is None:
        if inv.root is None:
            raise Refuse(
                "no project at or above the working directory; pass a path: vsdd obs register <path>"
            )
        target = str(inv.root)
    return _register_change(inv, target, add=True)


def _run_unregister(inv: Invocation, args) -> Reply:
    target = args.path
    if target is None:
        if inv.root is None:
            raise Refuse(
                "no project at or above the working directory;"
                " pass a path: vsdd obs unregister <path>"
            )
        target = str(inv.root)
    return _register_change(inv, target, add=False)


def _register_change(inv: Invocation, target: str, *, add: bool) -> Reply:
    # The line-break refusal of 5.1 l lives in the registry writer, so `up`
    # and `register` share it. The resolution of PATH is theirs to differ
    # on: register needs an existing project, unregister drops the entry
    # itself when the PATH is one.
    cfg = _cfg(inv)
    with stack.obs_lock(cfg):  # from the first read to the last write (5.2)
        lines = stack.read_registry(cfg)
        entries = stack.registry_entries(lines)
        if add:
            path = _registration_target(inv, target)
        else:
            path = _unregistration_target(inv, target, entries)
        changed = stack.write_registry_line(
            cfg, lines, add=path if add else None, drop=None if add else path
        )
    key = "added" if add else "removed"
    return Reply(ok=True, data={"path": path, key: changed})


def _run_list(inv: Invocation, args) -> Reply:
    del args
    cfg = _cfg(inv)
    lines = stack.read_registry(cfg)
    _mounted, projects = stack.classify(stack.registry_entries(lines))
    text_lines = [f"  [{row['state']}] {row['path']}  (name: {row['name']})" for row in projects]
    return Reply(
        ok=True,
        data={"registry": str(stack.registry_path(cfg)), "projects": projects},
        text="\n".join([f"registry: {stack.registry_path(cfg)}", *text_lines]),
    )


def _run_telemetry(inv: Invocation, args) -> Reply:
    _require_ports(inv)  # the endpoint names one of the five variables (5.1 g)
    settings = inv.root / ".claude" / "settings.local.json"
    path, changed, conflicts = stack.telemetry_edit(
        settings, inv.environ, off=args.off, replace=args.replace
    )
    if conflicts:
        first = conflicts[0]
        message = stack.M4_TEMPLATE.format(
            KEY=first["key"], FOUND=first["found"], FILE=path
        )
        return Reply(
            ok=False,
            data={"file": str(path), "changed": changed, "conflicts": conflicts},
            text=message,
            code=1,
        )
    return Reply(ok=True, data={"file": str(path), "changed": changed, "conflicts": []})


# ---------------------------------------------------------------- commands ---

def _up_configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--adopt", action="store_true", default=False)


def _non_negative(text: str) -> int:
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a non-negative integer") from None
    if value < 0:
        raise argparse.ArgumentTypeError(f"needs a non-negative integer, got {value}")
    return value


def _logs_configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--tail", type=_non_negative, default=50, metavar="N")


def _path_configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("path", nargs="?", default=None)


def _telemetry_configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--off", action="store_true", default=False)
    parser.add_argument("--replace", action="store_true", default=False)


COMMANDS = (
    Command(
        words=("obs", "up"),
        summary="start the stack: register this project, mount every registered one, run compose up -d",
        run=guarded(_run_up),
        configure=_up_configure,
        needs="none",
    ),
    Command(
        words=("obs", "down"),
        summary="stop the stack, keeping the data volumes",
        run=guarded(_run_down),
        needs="none",
    ),
    Command(
        words=("obs", "reset"),
        summary="stop the stack and remove its data volumes",
        run=guarded(_run_reset),
        needs="none",
    ),
    Command(
        words=("obs", "status"),
        summary="whether the stack runs, and what the owner record says",
        run=guarded(_run_status),
        needs="none",
    ),
    Command(
        words=("obs", "logs"),
        summary="tail the collector's and Grafana's logs",
        run=guarded(_run_logs),
        configure=_logs_configure,
        needs="none",
    ),
    Command(
        words=("obs", "dashboard"),
        summary="print the Grafana URL",
        run=guarded(_run_dashboard),
        needs="none",
    ),
    Command(
        words=("obs", "register"),
        summary="add a project (default: this one) to the watched-factories registry",
        run=guarded(_run_register),
        configure=_path_configure,
        needs="none",
    ),
    Command(
        words=("obs", "unregister"),
        summary="remove a project (default: this one) from the registry",
        run=guarded(_run_unregister),
        configure=_path_configure,
        needs="none",
    ),
    Command(
        words=("obs", "list"),
        summary="the registered projects and each one's state",
        run=guarded(_run_list),
        needs="none",
    ),
    Command(
        words=("obs", "telemetry"),
        summary="write (or with --off remove) the five telemetry settings in this project's settings.local.json",
        run=guarded(_run_telemetry),
        configure=_telemetry_configure,
        needs="initialised",
    ),
)
