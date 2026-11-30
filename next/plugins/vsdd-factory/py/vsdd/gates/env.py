"""The handlers of ``vsdd env start`` and ``vsdd env stop`` (package G1).

Each handler returns ``(output: dict, code: int)`` with code 0 or 1 (D18); the
command module (``cmd_env.py``, built with the second part of this package)
wraps them in ``Command`` objects. A started product is a job record of kind
``product``, keyed by subject (D14) with the worktree's head commit in the
record: a second start at the same commit returns the first, at a new commit
replaces it. Nothing leaks and no demo runs old code.

``start`` is one loop under one rule (D1): the start calls of a subject run
one at a time under the per-key settle lock, so a product lock held while no
start is settling is a product's or a stranger's, and every decision is taken
on a record read after the lock probe it depends on. What the tool did not
record it waits on, then refuses; it never kills what it did not record (D2).

Readiness is ``curl``'s exit 0 on the product's url, asked through
:func:`probe_tool` and :func:`_answers` - shipped Python opens no socket
(D3). The watch after a launch ends on an event: the process's exit, curl's
answer, or the readiness window's end.

The port is chosen without a socket (D15): the lowest in 28100 to 28199 that
no live product record holds and nothing answers, chosen under
``ports.lock``. A product that exits is retried on the next port, three
launches in all; an ``ok: true`` answer is a product's record - launched now
or answered from the running one - whose ``ready`` carries the one look's
verdict on whether the product answers.

Without a caller marker a person's terminal is assumed: the product is
recorded with null ids, and ``env stop`` stops every product only from a
terminal (D16) - from a tool call it stops nothing and exits 1, naming the
single-segment form that works.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

from ..project import classify_worktree
from .jobs import (
    RECORD_CAP,
    RECORD_HEADROOM,
    _acquire,
    _append_line,
    _emit,
    _group_alive,
    _load_config_or_none,
    _lock_held,
    _minimal_record,
    _new_nonce,
    _now,
    _read_json,
    _truncate,
    _write_record,
    command_env,
    job_key,
    prune,
    root_of,
    stop_products,
    store_of,
    take_lock,
)

__all__ = ["READY_SECONDS", "SETTLE_SECONDS", "probe_tool", "start", "stop"]

#: A product that exits within this window (a taken port, a broken command)
#: is retried on the next port, three in all (D15). Without ``curl`` the
#: readiness watch ends here; with it, once ``READY_SECONDS`` has passed too.
SETTLE_SECONDS = 2.0

#: How long the watch waits for ``curl`` to answer before it reports
#: ``ready: false`` (D3). Not stored with the product: an answer from the
#: running record looks once, now.
READY_SECONDS = 15.0

#: The arguments of one readiness look (D3, fact 3): quiet, any status is an
#: answer, two seconds to answer, proxies never consulted.
PROBE_ARGS = ("-q", "-s", "-o", "/dev/null", "--max-time", "2", "--noproxy", "*")

_PORT_LOW = 28100
_PORT_HIGH = 28199
_SUBJECT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_START_ATTEMPTS = 3
_SETTLE_POLL = 0.05
_LOOK_EVERY = 0.25
_STARTING_WAIT = 5.0


def probe_tool() -> str | None:
    """The tool of one readiness look: ``curl``, or ``None`` without one (D3)."""
    return shutil.which("curl")


def _answers(tool: str, port: int) -> int | None:
    """The exit code of one readiness look against ``port`` (D3).

    Only 0 means the product answers. ``None`` when the look could not be run
    or passed its five-second limit. The child runs with standard input
    closed and the environment ``PATH`` and ``LC_ALL=C`` only (fact 3: a
    proxy variable must not answer for the product).
    """
    try:
        done = subprocess.run(
            [tool, *PROBE_ARGS, f"http://127.0.0.1:{port}/"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            env={"PATH": os.environ.get("PATH", ""), "LC_ALL": "C"},
            timeout=5.0,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.returncode


def _worktree_dir(root: Path, subject: str) -> Path:
    """Where the product runs (D17): the story worktree, else the integration one.

    Only a story id runs in its own worktree; anything else, a named spike
    included, runs in the integration worktree.
    """
    worktree = classify_worktree(subject)
    if worktree is None or worktree.kind != "story":
        worktree = classify_worktree("_integration")
    return root / worktree.path


def _head(worktree: Path) -> str:
    """The worktree's head commit; empty when git cannot tell (D17)."""
    try:
        result = subprocess.run(
            ["git", "-C", str(worktree), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    if result.returncode != 0:
        return ""
    return result.stdout.strip()


def _pick_port(store: Path, exclude: set[int]) -> int | None:
    """The lowest port in 28100-28199 neither a live product record nor
    ``exclude`` holds.

    The caller holds ``ports.lock`` around the scan and the record write that
    claims the port (D15); this function only scans.
    """
    taken: set[int] = set(exclude)
    for path in store.glob("*.json"):
        if path.name.endswith(".result.json"):
            continue
        record = _read_json(path)
        if (
            isinstance(record, dict)
            and record.get("kind") == "product"
            and isinstance(record.get("port"), int)
            and _lock_held(store / f"{record.get('key')}.lock")
        ):
            taken.add(record["port"])
    for port in range(_PORT_LOW, _PORT_HIGH + 1):
        if port not in taken:
            return port
    return None


def _record(store: Path, key: str) -> dict | None:
    """The product record of ``key``, valid and complete, else ``None`` (D1).

    The record must parse, validate against the shipped ``job-record``
    schema, name ``kind`` ``product``, carry a port and name this key. The
    schema import is in the function: the store module pulls half the state
    package with it, and a start must run on a broken mount. There is no
    broad ``except`` (5.1): a schema registry that is missing or broken
    raises, so the start fails loudly or refuses by name, never dressed up
    as refusal 8, an unrecorded holder (WR-jobs-rest-11).
    """
    from ..schema import is_valid
    from ..state.store import schema_of

    record = _read_json(store / f"{key}.json")
    if not isinstance(record, dict):
        return None
    schema = schema_of("job-record")
    if not is_valid(record, schema):
        return None
    if record.get("kind") != "product" or record.get("key") != key:
        return None
    if not isinstance(record.get("port"), int):
        return None
    return record


def _answer(record: dict, ready: bool, log_path: Path) -> tuple[dict, int]:
    """The ``ok`` answer for a launched or recorded product (3.1); validated."""
    result = {
        "ok": True,
        "url": record["url"],
        "port": record["port"],
        "pid": record["pid"],
        "ready": bool(ready),
        "log": str(log_path),
    }
    _validated(result, log_path)
    return result, 0


def _refusal(error: str, log_path: Path) -> tuple[dict, int]:
    """Every refused start (3.1); validated against the same schema."""
    result = {"ok": False, "error": error, "log": str(log_path)}
    _validated(result, log_path)
    return result, 1


def _validated(result: dict, log_path: Path) -> None:
    """Check one built result against ``env-result``; a broken build is a
    ``ValueError``, the one exception that leaves ``start`` (3.1). No broad
    ``except`` (5.1, WR-jobs-rest-11): the registry's own narrow failures are
    what this translates, and anything else raises as it is."""
    from ..schema import validate
    from ..state.store import StoreError, schema_of

    try:
        schema = schema_of("env-result")
    except (StoreError, OSError, ValueError) as exc:
        raise ValueError(f"the env-result schema is missing: {exc}") from exc
    errors = validate(result, schema)
    if errors:
        raise ValueError(
            f"the answer for {log_path} is not a valid env-result: "
            + "; ".join(str(e) for e in errors)
        )


def _clear(store: Path, key: str) -> None:
    """Drop a key's record and result (5.3). Called only while this call holds
    the product lock: whatever the record named is either this call's to
    replace or a stale one whose holder is gone."""
    _unlink(store / f"{key}.json")
    _unlink(store / f"{key}.result.json")


def _unlink(path: Path) -> None:
    try:
        path.unlink()
    except OSError:
        pass


def _log_tail(path: Path, lines: int = 5) -> str:
    try:
        return " | ".join(path.read_text(encoding="utf-8").splitlines()[-lines:])
    except OSError:
        return ""


def _product_record(
    subject: str, caller, port: int, worktree: Path, head: str, run_command: str, key: str
) -> dict:
    ids = caller or {}
    return {
        "v": 1,
        "key": key,
        "kind": "product",
        "command": run_command,
        "subject": subject,
        "commit": head,
        "state": "starting",
        "created": _now(),
        "started": None,
        "finished": None,
        "pid": None,
        "nonce": _new_nonce(),
        "session_id": ids.get("session_id"),
        "agent_id": ids.get("agent_id"),
        "port": port,
        "url": f"http://127.0.0.1:{port}",
        "cwd": str(worktree),
    }


def _choose_port(store: Path, key: str, tried: set[int], tool: str | None, log_path: Path):
    """Pick this attempt's port under ``ports.lock``, passing answering ones over (D4).

    The port is claimed by the starting record written before the lock is
    released, so a concurrent start scanning under the lock cannot pick it.
    A port that already answers is passed over and named in the log: it is
    no attempt of the three, and a stranger's listener never reads as this
    product's. ``None`` when the lock stayed held elsewhere.
    """
    ports_fd = os.open(store / "ports.lock", os.O_RDWR | os.O_CREAT, 0o644)
    try:
        deadline = time.monotonic() + _STARTING_WAIT
        while not _acquire(ports_fd):
            if time.monotonic() > deadline:
                return None, _refusal(
                    "another start is choosing a port; ports.lock stayed held", log_path
                )
            time.sleep(0.05)
        scan: set[int] = set(tried)
        while True:
            candidate = _pick_port(store, scan)
            if candidate is None:
                # Only the record and result go, never the log: it names the
                # ports passed over, and is the refusal's evidence
                # (WR-jobs-rest-12, D4).
                _clear(store, key)
                return None, _refusal("no port is free in 28100-28199", log_path)
            if tool is not None and _answers(tool, candidate) == 0:
                _append_line(log_path, f"# port {candidate} was already answering; passed over")
                scan.add(candidate)
                continue
            return candidate, None
    finally:
        os.close(ports_fd)  # the record naming the port is written


def _write_product_record(store: Path, key: str, record: dict, state: str) -> None:
    """Write the whole record in ``state``; the last resort carries it further (D14)."""
    record.update({"state": state})
    if state == "running":
        record.update({"started": _now()})
    try:
        _write_record(store, key, record)
    except ValueError:
        _write_record(store, key, _minimal_record(record, state))


def _launch_locked(
    root: Path,
    key: str,
    subject: str,
    caller,
    worktree: Path,
    head: str,
    lock_fd: int,
) -> tuple[dict, int]:
    """Start the product holding the product lock; hand the lock to it (D3).

    This call also holds the per-key settle lock, which is never passed to
    the product (S3R-jobs-C1-2): while it is held, a ``starting`` record
    means a live start call. The watch after the launch ends on an event
    (D3): the command's exit (the next port; three launches in all), curl's
    answer (``ready`` true), or the readiness window's end (``ready`` false).
    """
    store = store_of(root)
    log_path = store / f"{key}.log"
    config = _load_config_or_none(root)
    run_command = config.command("run") if config is not None else ""
    if not run_command:
        return _refusal("commands.run is empty: set it in factory.toml", log_path)
    tool = probe_tool()
    tried: set[int] = set()
    last_code = None
    _truncate(log_path)  # once for the call: every attempt's lines are kept
    for _attempt in range(_START_ATTEMPTS):
        port, refused = _choose_port(store, key, tried, tool, log_path)
        if refused is not None:
            return refused
        tried.add(port)
        record = _product_record(subject, caller, port, worktree, head, run_command, key)
        size = len(json.dumps(record, ensure_ascii=False, sort_keys=True).encode("utf-8"))
        # Measured with the running write in mind (S3R-jobs-C1-3): it adds
        # started and the pid to the starting record. The message names the
        # bar that was applied, not the cap (S3R-jobs-C2-2).
        if size > RECORD_CAP - RECORD_HEADROOM:
            # Only the record and result go, never the log: the refusal points
            # at it as the evidence (WR-jobs-rest-12).
            _clear(store, key)
            return _refusal(
                (
                    f"the product record would be {size} bytes, over the "
                    f"{RECORD_CAP - RECORD_HEADROOM}-byte limit "
                    f"(the {RECORD_CAP}-byte cap less {RECORD_HEADROOM} bytes kept for later writes)"
                ),
                log_path,
            )
        _write_record(store, key, record)
        command = run_command.replace("{port}", str(port))
        env = command_env(root, config)
        env["VSDD_PORT"] = str(port)
        with open(log_path, "ab") as log:
            process = subprocess.Popen(  # noqa: S603 - the configured command, by design
                ["/bin/sh", "-c", command],
                cwd=worktree,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=subprocess.STDOUT,
                env=env,
                start_new_session=True,
                pass_fds=(lock_fd,),
            )
        # The pid is written as a whole record before settling, so a start
        # call killed mid-settle leaves a record its product can be stopped
        # by (S3R-jobs-C1-2), and an unlink that lands after the first write
        # is healed by this second write of the whole record (JR-3).
        record.update({"pid": process.pid})
        try:
            _write_record(store, key, record)
        except ValueError:
            _write_record(store, key, _minimal_record(record, "starting"))
        ready, ended = _watch(process, record, tool, log_path)
        if ready is not None:
            _write_product_record(store, key, record, "running")
            _emit(
                root,
                record.get("session_id"),
                "env.started",
                id=key,
                command=run_command,
                detail=f"port {port}",
            )
            return _answer(record, ready, log_path)
        last_code = ended
        _append_line(log_path, f"# the run command exited with {ended} on port {port}")
        # The lock file itself stays: this call still holds it for the next
        # attempt, and a product must never run with an unlinked lock under
        # its feet.
        _unlink(store / f"{key}.json")
        _unlink(store / f"{key}.result.json")
    tail = _log_tail(log_path)
    # The record goes; the log stays: the error names it as the evidence, and a
    # later start truncates it when it writes its own.
    _unlink(store / f"{key}.json")
    _unlink(store / f"{key}.result.json")
    _unlink(store / f"{key}.lock")
    return _refusal(
        f"the run command exited with {last_code} on three ports; log tail: {tail}", log_path
    )


def _watch(process: subprocess.Popen, record: dict, tool: str | None, log_path: Path):
    """The readiness watch of one launch (D3); ``(ready, None)`` or ``(None, code)``.

    Polls the process every 0.05 s and looks every 0.25 s. Ends on the
    process's exit, on an answer of the look (``ready`` true), or, once
    ``SETTLE_SECONDS`` has passed and either no ``curl`` was found or
    ``READY_SECONDS`` has too, with ``ready`` false and the log line that
    says how the readiness was missed.
    """
    began = time.monotonic()
    next_look = began
    last_exit: int | None = None
    while True:
        code = process.poll()
        if code is not None:
            return None, code
        now = time.monotonic()
        if tool is not None and now >= next_look:
            next_look = now + _LOOK_EVERY
            looked = _answers(tool, record["port"])
            if looked == 0:
                return True, None
            last_exit = looked
        settled = now - began >= SETTLE_SECONDS
        window_over = tool is None or now - began >= READY_SECONDS
        if settled and window_over:
            if tool is None:
                _append_line(log_path, "# readiness not measured: curl was not found on PATH")
            else:
                shown = str(last_exit) if last_exit is not None else "unknown"
                _append_line(
                    log_path,
                    f"# not ready: {record['url']} did not answer in "
                    f"{int(READY_SECONDS)} s (last curl exit {shown})",
                )
            return False, None
        time.sleep(_SETTLE_POLL)


def start(root: object, subject: str, caller) -> tuple[dict, int]:
    """Handle ``vsdd env start --subject <id>``; return ``(output, exit code)``.

    One loop under one rule (D1): the start calls of a subject run one at a
    time under the settle lock, taken before the product lock is probed and
    held to the return. Under it, each round probes the product lock and then
    reads the record - never the snapshot of an earlier round. Raises
    ``ValueError`` for a subject outside the grammar, which the command
    module turns into exit 2.
    """
    root = root_of(root)
    if not isinstance(subject, str) or not _SUBJECT_RE.fullmatch(subject):
        raise ValueError(f"subject {subject!r} must match ^[A-Za-z0-9][A-Za-z0-9._-]{{0,63}}$")
    store = store_of(root)
    store.mkdir(parents=True, exist_ok=True)
    prune(root)
    worktree = _worktree_dir(root, subject)
    key = job_key("env", subject, "")
    lock_path = store / f"{key}.lock"
    log_path = store / f"{key}.log"
    if not worktree.is_dir():
        return _refusal(f"the worktree {worktree} does not exist", log_path)
    head = _head(worktree)
    settle_path = store / f"{key}.settle.lock"
    settle_fd = take_lock(settle_path, wait=_START_ATTEMPTS * READY_SECONDS + _STARTING_WAIT)
    if settle_fd is None:
        return _refusal("another start of this subject is still settling", log_path)
    try:
        stopped_once: set[str] = set()
        reference = time.monotonic()  # the start; refreshed at each stop (5.2)
        while True:
            lock_fd = take_lock(lock_path, wait=0.0)
            if lock_fd is not None:
                try:
                    # Row 1: the lock is this call's. Whatever the record
                    # named is stale or superseded: cleared, and the product
                    # launched in its place (5.2).
                    _clear(store, key)
                    return _launch_locked(root, key, subject, caller, worktree, head, lock_fd)
                finally:
                    os.close(lock_fd)
            # The lock is held: decide on a record read after this probe.
            record = _record(store, key)
            if record is not None:
                state = record.get("state")
                nonce = record.get("nonce")
                alive = _group_alive(record.get("pid"))
                if state == "running" and alive and record.get("commit") == head:
                    # Row 2: the holder's product is the answer. Readiness is
                    # not stored - one look now (D3).
                    tool = probe_tool()
                    ready = tool is not None and _answers(tool, record["port"]) == 0
                    return _answer(record, ready, log_path)
                if (
                    state in ("running", "starting")
                    and alive
                    and isinstance(nonce, str)
                    and nonce not in stopped_once
                ):
                    # Rows 3 and 4: the product must make way. Stopped by the
                    # nonce this read carried, once per nonce (D2); the settle
                    # lock is this call's, so the stop is not refused it.
                    stopped_once.add(nonce)
                    reference = time.monotonic()
                    stop_products(
                        root, subject=record.get("subject"), nonce=nonce, own_settle=True
                    )
                    continue
            # Row 5: a holder the record cannot resolve. Waited on; a stop
            # buys another five seconds; then the refusal (D2, 5.2).
            if time.monotonic() - reference > _STARTING_WAIT:
                return _refusal(
                    "the product lock stays held: "
                    f"{lock_path} is held by a process the tool did not record",
                    log_path,
                )
            time.sleep(_SETTLE_POLL)
    finally:
        os.close(settle_fd)  # this call's settle lock; its flocks die with it


def stop(root: object, caller, *, terminal: bool) -> tuple[dict, int]:
    """Handle ``vsdd env stop`` (no argument, D13); return ``(output, exit code)``.

    With a caller marker it stops that caller's products. Without one it stops
    every product only from a terminal; from a tool call it stops nothing and
    exits 1, naming the single-segment form that works (D16).
    """
    root = root_of(root)
    if caller is None:
        if not terminal:
            return {
                "ok": False,
                "stopped": [],
                "error": "no caller marker: only a terminal stops every product; "
                "run `vsdd -C <dir> env stop` as the whole command",
            }, 1
        stopped = stop_products(root)
    else:
        stopped = stop_products(
            root,
            agent_id=caller.get("agent_id"),
            session_id=caller.get("session_id"),
        )
    if not stopped:
        return {"ok": False, "stopped": [], "error": "no product was stopped"}, 1
    return {"ok": True, "stopped": stopped}, 0
