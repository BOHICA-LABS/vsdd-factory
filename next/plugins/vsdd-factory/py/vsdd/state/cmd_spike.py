"""``vsdd spike open`` / ``record`` / ``close`` (commands/spike-*.md; plan
widen/wave-1/registers-spikes.md section 3.1).

Every command takes its caller from the marker the hook rewrote onto the
command and every free-text input as a file the runner writes in the
temporary directory — never standard input — so each is one command the hook
can inspect and approve. One ``_reply`` builds every answer: the reply table's
``state``, ``ledger_id``, ``entry``, ``finding``, ``reason`` and ``error``,
exit 0 opened, exit 1 refused; usage and environment faults are ``Refuse``
and exit 2. A refusal of ``open`` carries a ``spike-finding`` with verdict
``refused`` for the runner to return.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ..cli.dispatch import Command, Reply, Refuse
from ..hooks.policy import PolicyInvalid
from . import spikes
from .callers import caller
from .spikes import SpikeRefused
from .store import StoreBusy, StoreCorrupt
from .worktrees import WorktreeError

_FILE_LIMIT = 64_000

_OpenOptions = ("--run <id> [--step <key>]", "--question-file <path>")


def _configure_open(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--run", metavar="ID", default="", help="the run that asks")
    parser.add_argument(
        "--step", metavar="KEY", default="", help="<workflow>/<subject>/<name>.<attempt>"
    )
    parser.add_argument(
        "--question-file", metavar="PATH", default=None, help="a spike-request JSON object"
    )
    parser.add_argument("--name", default="", help="open or attach to a named spike")
    parser.add_argument("--ref", default="", help="the commit the experiment starts from")
    parser.add_argument("--asker-type", default="", help="a cross-check on the established asker")


def _configure_record(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--id", metavar="LEDGER-ID", required=True, help="the ledger id")
    parser.add_argument(
        "--json-file", metavar="PATH", required=True, help="a spike-finding JSON object"
    )
    parser.add_argument(
        "--increment",
        action="store_true",
        help="record one session's progress of a named spike, without a verdict",
    )


def _configure_close(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--name", metavar="NAME", required=True, help="the named spike")
    parser.add_argument(
        "--json-file", metavar="PATH", required=True, help="the final spike-finding JSON object"
    )


# ------------------------------------------------------------ the inputs ----

def _read_object(path: str, what: str) -> dict:
    """The input file: present, a file, at most 64,000 bytes, one JSON object
    (section 3.1: an environment fault, exit 2)."""
    if not path:
        raise Refuse(f"spike: {what} needs a file")
    path_obj = Path(path)
    if not path_obj.exists():
        raise Refuse(f"spike: {what} {path} does not exist")
    if path_obj.is_dir():
        raise Refuse(f"spike: {what} {path} is a directory")
    try:
        size = path_obj.stat().st_size
    except OSError as exc:
        raise Refuse(f"spike: {what} {path} cannot be read: {exc}") from exc
    if size > _FILE_LIMIT:
        raise Refuse(f"spike: {what} {path} is {size} bytes; the limit is {_FILE_LIMIT}")
    try:
        text = path_obj.read_text(encoding="utf-8")
    except OSError as exc:
        raise Refuse(f"spike: {what} {path} cannot be read: {exc}") from exc
    try:
        value = json.loads(text)
    except json.JSONDecodeError as exc:
        raise Refuse(f"spike: {what} {path} does not parse: {exc}") from exc
    if not isinstance(value, dict):
        raise Refuse(f"spike: {what} {path} must hold one JSON object")
    return value


def _validate_request(request: dict) -> None:
    """The question file holds a ``spike-request`` object (decision D10); the
    one registry validates it — the store's cached load, not a fresh one
    (finding WR-registers-spikes-10)."""
    from ..schema import validate

    from .store import schema_of

    problems = validate(request, schema_of("spike-request"), spikes.registry())
    if problems:
        detail = "; ".join(str(problem) for problem in problems[:5])
        raise Refuse(f"spike: the question file fails spike-request: {detail}")


def _marker(inv) -> dict | None:
    return caller(inv.caller_key, project=inv.root)


# ------------------------------------------------------------- the reply ----

def _refused(reason: str, message: str, ledger_id: str = "") -> dict:
    return {
        "state": "refused",
        "ledger_id": ledger_id or "",
        "entry": None,
        "finding": None,
        "reason": reason,
        "error": message,
    }


def _reply(data: dict, *, command: str) -> Reply:
    """The one reply builder: exit 0 opened, exit 1 refused; a refusal of
    ``open`` carries the refused finding for the runner to return."""
    refused = data.get("state") == "refused"
    if refused and command == "open":
        data = {
            **data,
            "finding": {
                "ledger_id": data.get("ledger_id", ""),
                "question": "",
                "verdict": "refused",
                "answer": f"{data.get('reason', '')}: {data.get('error', '')}",
                "method": "",
                "evidence": [],
                "confidence": 0,
                "cached": False,
            },
        }
    return Reply(ok=not refused, data=data, code=1 if refused else 0)


def _guarded(command: str, run):
    """One guard for the three commands: a ``SpikeRefused`` is the exit-1
    reply, ``StoreBusy`` the refused ``busy``; the store's own failures, a
    bad wall table and a failing worktree creator are environment faults
    (exit 2, named), never internal errors."""

    def runner(inv, args: argparse.Namespace) -> Reply:
        ledger_id = getattr(args, "id", "") or ""
        try:
            return run(inv, args)
        except SpikeRefused as exc:
            return _reply(_refused(exc.code, str(exc), ledger_id), command=command)
        except StoreBusy as exc:
            return _reply(
                _refused("busy", f"{exc}; run the same command again", ledger_id),
                command=command,
            )
        except (StoreCorrupt, PolicyInvalid, WorktreeError) as exc:
            raise Refuse(f"spike: {exc}") from exc

    return runner


# ------------------------------------------------------------ the runs ------

def _run_open(inv, args: argparse.Namespace) -> Reply:
    if args.name and (args.step or args.question_file is not None):
        raise Refuse("spike open: --name takes --run alone")
    if args.step and not args.run:
        raise Refuse("spike open: --step needs --run")
    if args.question_file is not None and args.run:
        raise Refuse("spike open: --question-file takes no --run")
    if not args.run and args.question_file is None:
        raise Refuse("spike open: one of " + " | ".join(_OpenOptions))
    question_file = None
    if args.question_file is not None:
        question_file = _read_object(args.question_file, "the question file")
        _validate_request(question_file)
    data = spikes.spike_open(
        inv.root,
        run_id=args.run,
        step=args.step,
        question_file=question_file,
        name=args.name,
        ref=args.ref,
        asker_type=args.asker_type,
        config=inv.config,
        marker=_marker(inv),
    )
    if data.get("state") in ("opened", "attached", "cached") and "finding_file" not in data:
        # ORCH-311: the reopen row's reply leaves the store without the key,
        # whose attachment there moved a landed break row's anchor
        # (wb52-create-row-never-consults); the path's one home is still
        # spikes.finding_file_of.
        data = {
            **data,
            "finding_file": spikes.finding_file_of(inv.root, data["ledger_id"]),
        }
    return _reply(data, command="open")


def _run_record(inv, args: argparse.Namespace) -> Reply:
    finding = _read_object(args.json_file, "the finding file")
    data = spikes.spike_record(
        inv.root,
        ledger_id=args.id,
        finding=finding,
        increment=bool(args.increment),
        config=inv.config,
        marker=_marker(inv),
        json_file=args.json_file,
    )
    return _reply(data, command="record")


def _run_close(inv, args: argparse.Namespace) -> Reply:
    finding = _read_object(args.json_file, "the finding file")
    data = spikes.spike_close(
        inv.root,
        name=args.name,
        finding=finding,
        config=inv.config,
        marker=_marker(inv),
        json_file=args.json_file,
    )
    return _reply(data, command="close")


COMMANDS = (
    Command(
        words=("spike", "open"),
        summary="open a spike ledger entry, or return an earlier finding",
        run=_guarded("open", _run_open),
        needs="mounted",
        configure=_configure_open,
    ),
    Command(
        words=("spike", "record"),
        summary="record a spike finding, or one session of a named spike",
        run=_guarded("record", _run_record),
        needs="mounted",
        configure=_configure_record,
    ),
    Command(
        words=("spike", "close"),
        summary="record the final finding of a named spike and close it",
        run=_guarded("close", _run_close),
        needs="mounted",
        configure=_configure_close,
    ),
)
