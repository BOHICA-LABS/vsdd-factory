"""The engine runner shared by ``vsdd export pdf`` and ``vsdd render diagram``
(package T5; plan ``rewrite/plans/widen/wave-1/export.md``, sections 3 and 5).

One call of either command writes, in order (plan 5.2): a private directory
under the system's temporary tree, holding the page, the engine's two output
streams (files, never pipes) and the engine's own file; a hidden copy
``.<name>.<pid>.<random>.tmp`` beside the target, flushed; the target itself,
by ``os.link`` without ``--replace`` (which fails when the target appeared
meanwhile) or ``os.replace`` with it; then the removal of the copy and of the
private directory. No record, no lock: nothing later reads or removes either
leftover, and a killed call leaves at most a hidden ``.tmp`` file beside the
target, or the private directory in the system's temporary tree.

Engines are never downloaded by a command (D2): every ``npx`` call is
``npx --no -- <pin> ...``, so a missing package or browser is the person's
one set-up command, printed with exit 2. Every call measures; nothing is
cached between calls.

Shipped Python: standard library only, and it never opens a network
connection (``tools/check.py``); the engines speak for it.
"""

from __future__ import annotations

import os
import re
import secrets
import shutil
import signal
import stat
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Callable, Mapping

from ..cli.dispatch import Refuse
from ..project import FACTORY_DIR

__all__ = [
    "ASSET_PATHS",
    "ENGINE_PINS",
    "MANAGED_DIRS",
    "MAX_SOURCE_BYTES",
    "NODE_CHECK_SECONDS",
    "NODE_FLOOR",
    "NOT_SET_UP",
    "SETTLE_SECONDS",
    "program_available",
    "SETUP_COMMANDS",
    "SETUP_LABELS",
    "TIMEOUT",
    "complete",
    "deliver",
    "no_exporter_result",
    "node_status",
    "place",
    "read_source",
    "require_node",
    "resolve_target",
    "result",
    "run_engine",
    "stop_group",
    "tmp_roots",
]

#: The pinned engine packages (D1). ``@playwright/mcp`` of ``.mcp.json`` has
#: no ``pdf`` command: the pin is Playwright's own.
PLAYWRIGHT_PIN = "playwright@1.65.1"
MERMAID_PIN = "@mermaid-js/mermaid-cli@12.2.0"

#: Pin per engine family: the PDF engine and the Mermaid engine.
ENGINE_PINS = {"pdf": PLAYWRIGHT_PIN, "mermaid": MERMAID_PIN}

#: One Node floor, the higher of the two engines' floors (D1; the Mermaid
#: package's ``engines.node`` is ``>=22.13.0``).
NODE_FLOOR = (22, 13, 0)

#: Seconds a ``node --version`` check may take before the version is unreadable.
NODE_CHECK_SECONDS = 10.0

#: One engine call's deadline, and the settle window of a running engine's file.
TIMEOUT = 90
SETTLE_SECONDS = 2.0

#: The largest source file either command reads.
MAX_SOURCE_BYTES = 5_000_000

#: Directories under the project root that no output enters (D5). The
#: ``.factory`` spelling is ``project.FACTORY_DIR``, its one home.
MANAGED_DIRS = (FACTORY_DIR, ".worktrees", ".git")

#: Phrases of an engine's standard error that mean "not set up" (plan 5.4,
#: item 3, from the trial's F1 and F3).
NOT_SET_UP = ("npx canceled due to missing packages", "Executable doesn't exist at")

#: The set-up commands a person runs once (D2), keyed like :data:`ENGINE_PINS`.
SETUP_COMMANDS = {
    "pdf": f"npx -y {PLAYWRIGHT_PIN} install --no-remove --only-shell chromium",
    "mermaid": f"npx -y {MERMAID_PIN} --version",
}

#: The engine's name and download size as the set-up message spells them
#: (the Mermaid trial measured about 1.3 GB on the first run).
SETUP_LABELS = {"pdf": ("PDF", "220 MB"), "mermaid": ("Mermaid", "1.3 GB")}

#: Seconds between SIGTERM and SIGKILL when an engine group is stopped (5.3).
STOP_GRACE_SECONDS = 2.0

#: Every shipped asset path, relative to the plugin root (plan section 2;
#: ``packaging/plugin-assets.md``). Twenty-seven files, no others.
ASSET_PATHS = tuple(
    [
        *(
            f"assets/design-system/{name}"
            for name in (
                "components/component-registry.yaml",
                "components/contracts/alert.yaml",
                "components/contracts/button.yaml",
                "components/contracts/card.yaml",
                "components/contracts/data-table.yaml",
                "components/contracts/dropdown.yaml",
                "components/contracts/form-field.yaml",
                "components/contracts/list.yaml",
                "components/contracts/modal.yaml",
                "components/contracts/navigation.yaml",
                "components/contracts/tabs.yaml",
                "components/contracts/toast.yaml",
                "constraints.yaml",
                "patterns/form-patterns.yaml",
                "patterns/layout-patterns.yaml",
                "patterns/navigation-patterns.yaml",
                "tokens/accessibility.json",
                "tokens/colors.json",
                "tokens/elevation.json",
                "tokens/motion.json",
                "tokens/sizing.json",
                "tokens/spacing.json",
                "tokens/typography.json",
            )
        ),
        "assets/demo/AC.tape",
        "assets/demo/AC.spec.ts",
        "assets/demo/demo-ci.yml",
        "assets/scaffold/justfile",
    ]
)

_POLL_SECONDS = 0.05

# The engine process of the call in flight, for the signal handlers. One CLI
# process runs one engine at a time.
_RUNNING: "subprocess.Popen | None" = None

# The engine's start window: from the entering of ``Popen`` to the setting of
# ``_RUNNING``, a signal finds no registered engine. The handlers park such a
# signal in ``_PENDING`` while ``_STARTING`` is set, and ``run_engine``
# delivers it itself the moment the registration is done — or takes it, when
# the start has failed. Without the park, a signal in this window took the
# process out and left the freshly forked engine running on (plan 5.2;
# widen-export-r3-C1-2).
_STARTING = False
_PENDING: "int | None" = None


# ---------------------------------------------------------------- statuses ---


def _floor_text() -> str:
    return ".".join(str(part) for part in NODE_FLOOR)


def node_status(environ: Mapping[str, str]) -> dict:
    """One Node readiness report, for both commands and for ``doctor`` (3.3).

    Never raises. Keys, always all: ``ok``, ``npx``, ``node``, ``version``,
    ``floor``, ``reason`` — the reason one of ``npx_missing``,
    ``node_missing``, ``version_unreadable`` or ``below_floor``, and ``""``
    exactly when ``ok`` is true.
    """
    status = {
        "ok": False,
        "npx": "",
        "node": "",
        "version": "",
        "floor": _floor_text(),
        "reason": "",
    }
    path = environ.get("PATH") or ""
    npx = shutil.which("npx", path=path) if path else None
    if npx is None:
        status["reason"] = "npx_missing"
        return status
    status["npx"] = npx
    node = shutil.which("node", path=path) if path else None
    if node is None:
        status["reason"] = "node_missing"
        return status
    status["node"] = node
    try:
        done = subprocess.run(
            [node, "--version"],
            capture_output=True,
            timeout=NODE_CHECK_SECONDS,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        status["reason"] = "version_unreadable"
        return status
    text = done.stdout.decode("utf-8", errors="replace").strip()
    version = _version_tuple(text) if done.returncode == 0 else None
    if version is None:
        status["reason"] = "version_unreadable"
        return status
    status["version"] = text
    if version < NODE_FLOOR:
        status["reason"] = "below_floor"
        return status
    status["ok"] = True
    return status


_VERSION_LINE = re.compile(r"v([0-9]+)\.([0-9]+)\.([0-9]+)", re.ASCII)


def _version_tuple(text: str) -> tuple[int, int, int] | None:
    """``(major, minor, patch)`` of ``v<n>.<n>.<n>``, else ``None``.

    ASCII digits only: ``str.isdigit`` answers true for superscripts
    (``v²2.13.0`` would raise) and for non-ASCII decimals alike.
    """
    match = _VERSION_LINE.fullmatch(text)
    if match is None:
        return None
    return (int(match.group(1)), int(match.group(2)), int(match.group(3)))


def require_node(environ: Mapping[str, str]) -> None:
    """Refuse unless Node is ready, with the message of plan 3.5."""
    status = node_status(environ)
    if not status["ok"]:
        raise Refuse(
            f"needs Node.js {_floor_text()} or later with npx on PATH ({status['reason']})"
        )


# ----------------------------------------------------------------- sources ---


def read_source(path: Path, *, suffixes: tuple[str, ...], decode: bool) -> str:
    """Read a source file, refusing every row of plan 5.1's first table.

    The file is statted before anything is read: only a regular file is read
    (never a FIFO or a device), the size is refused before the bytes are, and
    one byte past the cap is read at most, so no input can block the call or
    read without bound. ``decode`` is Markdown's rule: the bytes must be
    UTF-8. A diagram goes to its engine unread, so a render source is
    checked, never decoded.
    """
    name = str(path)
    if not path.exists():
        raise Refuse(f"{name} does not exist")
    if path.is_dir():
        raise Refuse(f"{name} is a directory")
    if path.suffix not in suffixes:
        raise Refuse(f"{name} does not end in {' or '.join(sorted(suffixes))}")
    try:
        st = path.stat()
    except OSError as exc:
        raise Refuse(f"{name} cannot be read: {exc}") from exc
    if not stat.S_ISREG(st.st_mode):
        raise Refuse(f"{name} is not a regular file")
    if st.st_size > MAX_SOURCE_BYTES:
        raise Refuse(f"{name} is over {MAX_SOURCE_BYTES} bytes")
    try:
        with open(path, "rb") as handle:
            data = handle.read(MAX_SOURCE_BYTES + 1)
    except OSError as exc:
        raise Refuse(f"{name} cannot be read: {exc}") from exc
    if len(data) == 0:
        raise Refuse(f"{name} is empty")
    if len(data) > MAX_SOURCE_BYTES:
        raise Refuse(f"{name} is over {MAX_SOURCE_BYTES} bytes")
    if decode:
        try:
            return data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise Refuse(f"{name} is not valid UTF-8: {exc.reason}") from exc
    return ""


# ----------------------------------------------------------------- targets ---


def _resolved(path: Path) -> Path:
    return Path(os.path.abspath(path)).resolve()


def _under(child: Path, parent: Path) -> bool:
    try:
        child.relative_to(parent)
    except ValueError:
        return False
    return True


def tmp_roots() -> tuple[Path, ...]:
    """The temporary roots of D5: the resolved ``gettempdir()`` and ``/tmp``.

    (The one public home of this fact is wave 2's ``paths.tmp_roots()``,
    finding XF6; until then each surface defines its own.)
    """
    seen: list[Path] = []
    for raw in (tempfile.gettempdir(), "/tmp"):
        root = _resolved(Path(raw))
        if root not in seen:
            seen.append(root)
    return tuple(seen)


def _managed_ancestor(target: Path, root: Path) -> str | None:
    """The managed directory the target sits in, or ``None``.

    Each managed directory that exists under ``root`` is compared with the
    target's existing ancestors by inode, so a path spelled ``.FACTORY`` on a
    case-folding filesystem is classed as ``.factory``.
    """
    for name in MANAGED_DIRS:
        managed = Path(root) / name
        try:
            if not managed.is_dir():
                continue
            for ancestor in (target, *target.parents):
                try:
                    if os.path.samefile(ancestor, managed):
                        return name
                except OSError:
                    continue
        except OSError:
            continue
    return None


def resolve_target(
    source: Path,
    *,
    fmt: str,
    out: Path | None,
    replace: bool,
    root: Path | None,
    check_exists: bool = True,
) -> Path:
    """The target of one call, refusing every row of plan 5.1's third table.

    Without ``--out`` the target is the source with its suffix replaced by the
    format, beside the source (plan 3.1). Both sides are compared resolved
    (D5): the target lies under the project root or the temporary directory,
    and under the root never inside ``.factory``, ``.worktrees`` or ``.git``.
    An existing target is replaced only with ``--replace``, and only a regular
    file that is no symlink; a symlink or a directory gets its own refusal,
    whatever the flag, whose remedy is not ``--replace``. ``check_exists``
    False skips only the existence checks — the call of ``render diagram``
    with no exporter, which writes nothing but must still refuse a target it
    could not use.
    """
    suffix = "." + fmt
    if out is None:
        target = source.with_suffix(suffix)
    else:
        target = out
        if target.suffix != suffix:
            raise Refuse(f"{out} does not end in {suffix}")
    resolved = _resolved(target)
    roots = [] if root is None else [_resolved(Path(root))]
    roots.extend(tmp_roots())
    if not any(_under(resolved, holder) for holder in roots):
        raise Refuse(
            f"{target} is outside the project; nothing was written. "
            "Name a file inside it with --out"
        )
    if root is not None and _under(resolved, _resolved(Path(root))):
        managed = _managed_ancestor(resolved, Path(root))
        if managed is not None:
            raise Refuse(
                f"{target} is inside {managed}, where this command writes nothing. "
                "Name a file elsewhere with --out"
            )
    if out is not None:
        if target.is_dir():
            raise Refuse(f"{out} is a directory")
        if not target.parent.is_dir():
            raise Refuse(f"{out}'s directory does not exist")
    if not check_exists:
        return target
    try:
        st = target.lstat()
    except OSError:
        st = None
    if st is not None and not stat.S_ISREG(st.st_mode):
        if stat.S_ISLNK(st.st_mode):
            shape = "a symlink"
        elif stat.S_ISDIR(st.st_mode):
            shape = "a directory"
        else:
            shape = "not a regular file"
        raise Refuse(
            f"{target} exists and is {shape}, which --replace does not replace; "
            "nothing was written. Name another file with --out"
        )
    if st is not None and not replace:
        raise Refuse(
            f"{target} exists; nothing was written. "
            "Run the command again with --replace to replace it"
        )
    return target


# ----------------------------------------------------------------- placing ---


def place(source: Path, target: Path, *, replace: bool) -> Path:
    """Put ``source`` in place at ``target`` (plan 5.2, steps b and c).

    The bytes travel through a hidden copy ``.name.pid.random.tmp`` beside the
    target, flushed; without ``--replace`` the copy is hard-linked onto the
    target (a link fails when the target appeared meanwhile), with ``--replace``
    the copy replaces it. Returns the hidden copy's path; it exists after a
    link, and the caller removes it. Raises ``OSError`` when the target is not
    a replaceable regular file or the placement fails, leaving the old target
    exactly as it was.
    """
    hidden = target.parent / f".{target.name}.{os.getpid()}.{secrets.token_hex(4)}.tmp"
    try:
        data = source.read_bytes()
        with open(hidden, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            st = target.lstat()
        except OSError:
            st = None
        if st is not None and (stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode)):
            raise FileExistsError(f"{target} is not a regular file")
        if replace:
            os.replace(hidden, target)
        else:
            os.link(hidden, target)
    except OSError:
        _quiet_unlink(hidden)
        raise
    return hidden


def _quiet_unlink(path: Path) -> None:
    try:
        path.unlink()
    except OSError:
        pass


# ---------------------------------------------------------------- wholeness ---


def complete(path: Path, fmt: str) -> bool:
    """Whether ``path`` holds a whole file of the format (plan 5.4, item 4)."""
    try:
        data = path.read_bytes()
    except OSError:
        return False
    if not data:
        return False
    if fmt == "pdf":
        return data.startswith(b"%PDF-") and b"%%EOF" in data[-1024:]
    if fmt == "svg":
        if b"<svg" not in data[:4096]:
            return False
        return data.rstrip().endswith(b"</svg>")
    if fmt == "png":
        # The last 12 bytes are the whole IEND chunk: length 0, the type, and
        # the CRC every IEND chunk carries.
        return data.startswith(b"\x89PNG\r\n\x1a\n") and data[-12:] == (
            b"\x00\x00\x00\x00IEND\xaeB`\x82"
        )
    return False


# ---------------------------------------------------------------- the run ----


def run_engine(
    argv: list[str],
    *,
    outfile: Path,
    stdout_path: Path,
    stderr_path: Path,
    timeout: float = TIMEOUT,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
    cwd: Path | None = None,
    env: Mapping[str, str] | None = None,
) -> dict:
    """One engine call, run through the table of plan 5.2.

    Starts ``argv`` in its own process group with both streams in files, then
    loops. An engine that exits 0 over a whole file renders. An engine that
    exits 0 without one, or exits non-zero, is ``engine_failed`` (its standard
    error scanned for a :data:`NOT_SET_UP` phrase). A still-running engine
    whose file settled — whole, size and modification time unchanged for
    :data:`SETTLE_SECONDS` — is stopped and its whole file renders,
    ``stopped``. A running engine at the deadline is stopped: its file whole
    renders, ``stopped``; else ``engine_timeout``. Raises ``OSError`` only
    when the program cannot be started. ``clock`` and ``sleep`` are the
    test seams; every wait is theirs. ``env`` is the child's environment
    (the process's own when ``None``).

    A signal raised while the start is in flight — the engine forked, not yet
    registered — is parked by the handler and delivered here, once the
    registration is done, so it stops the engine on the way out (plan 5.2;
    widen-export-r3-C1-2); a start that failed takes the parked signal itself.
    """
    global _RUNNING, _STARTING
    # The one rule of gates/jobs.py is loaded here, before any handler can
    # reach stop_group: on the handler's path (_stop_current, registered for
    # SIGINT, SIGTERM and SIGHUP) the local import inside stop_group is then
    # a sys.modules lookup, not an import of thirteen modules inside a
    # running signal handler (co-final-product-208-C1-2). The engine's own
    # import stays gates-free (held by the round's import test).
    from ..gates.jobs import _may_signal  # noqa: F401 - loaded before a handler may stop
    out_f = open(stdout_path, "wb")  # noqa: SIM115 - the child holds the fd; closed below
    err_f = open(stderr_path, "wb")  # noqa: SIM115
    _STARTING = True
    try:
        try:
            proc = subprocess.Popen(  # noqa: S603 - argv is the command's own
                argv,
                stdout=out_f,
                stderr=err_f,
                start_new_session=True,
                cwd=str(cwd) if cwd is not None else None,
                env=env,
            )
        finally:
            # The child owns duplicates of both streams; the parent needs none.
            out_f.close()
            err_f.close()
    except BaseException:
        # The start failed and the engine never ran (deliver turns the start's
        # OSError into its refusal): a signal parked in the window is taken
        # here, on the way out.
        _STARTING = False
        _deliver_pending()
        raise
    _RUNNING = proc
    _STARTING = False
    _deliver_pending()
    outcome = {
        "rendered": False,
        "stopped": False,
        "timed_out": False,
        "whole": False,
        "returncode": None,
        "not_set_up": False,
        "stderr": "",
    }
    try:
        deadline = clock() + timeout
        signature = None
        settled_at = 0.0
        while True:
            now = clock()
            rc = proc.poll()
            if rc is not None:
                outcome["returncode"] = rc
                outcome["whole"] = complete(outfile, _fmt_of(outfile))
                outcome["rendered"] = rc == 0 and outcome["whole"]
                if not outcome["rendered"]:
                    # Every engine_failed path carries the standard error's
                    # tail: exit 0 with no whole file is diagnosed the same
                    # way as a non-zero exit. The NOT_SET_UP scan reads the
                    # whole file — a phrase buried above the last 2,000
                    # characters is still the set-up remedy (plan 5.4, item 3).
                    stderr_text = _stderr_text(stderr_path)
                    outcome["stderr"] = _stderr_tail(stderr_path)
                    outcome["not_set_up"] = any(
                        phrase in stderr_text for phrase in NOT_SET_UP
                    )
                return outcome
            whole = complete(outfile, _fmt_of(outfile))
            if now >= deadline:
                stop_group(proc.pid)
                proc.wait()
                outcome["returncode"] = proc.returncode
                # Fresh check at the deadline: a file that turned whole in the
                # last poll window still renders.
                whole_now = complete(outfile, _fmt_of(outfile))
                outcome["whole"] = whole_now
                outcome["rendered"] = whole_now
                outcome["stopped"] = True
                outcome["timed_out"] = not whole_now
                if not whole_now:
                    outcome["stderr"] = _stderr_tail(stderr_path)
                return outcome
            if whole:
                mark = _fingerprint(outfile)
                if mark != signature:
                    signature, settled_at = mark, now
                elif now - settled_at >= SETTLE_SECONDS:
                    stop_group(proc.pid)
                    proc.wait()
                    outcome["returncode"] = proc.returncode
                    outcome["whole"] = True
                    outcome["rendered"] = complete(outfile, _fmt_of(outfile))
                    outcome["stopped"] = True
                    return outcome
            sleep(_POLL_SECONDS)
    finally:
        _RUNNING = None


_FMT_SUFFIXES = ("pdf", "svg", "png")


def _fmt_of(outfile: Path) -> str:
    suffix = outfile.suffix.lstrip(".")
    return suffix if suffix in _FMT_SUFFIXES else "pdf"


def _fingerprint(path: Path) -> tuple[int, int] | None:
    try:
        st = path.stat()
    except OSError:
        return None
    return (st.st_size, st.st_mtime_ns)


def _stderr_text(stderr_path: Path) -> str:
    """The engine's whole standard error, decoded with replacement."""
    try:
        data = stderr_path.read_bytes()
    except OSError:
        return ""
    return data.decode("utf-8", errors="replace")


def _stderr_tail(stderr_path: Path, limit: int = 2000) -> str:
    """The standard error's tail, decoded first and counted in characters:
    the spec promises the last 2,000 characters, not bytes. The one tailer
    of both engine_failed and engine_timeout (WR-export-C2-5)."""
    return _stderr_text(stderr_path)[-limit:]


def _still_ours(pid: int) -> bool:
    """Whether ``pid`` is still a child of this process, running or a zombie
    — observed, never reaped: a leader left unreaped keeps its pid, and with
    it the process group the ``killpg`` calls aim at.

    Where ``os.waitid`` exists the observation is ``WNOWAIT``, which answers
    a zombie too; where it does not — macOS CPython before 3.13 — a plain
    ``kill(pid, 0)`` is the same answer by the same means, no reaping. Neither
    call ever reaps, so a caller that stopped mid-way leaves the leader for
    ``stop_group``'s own final ``waitpid``.
    """
    if hasattr(os, "waitid"):
        try:
            os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
        except ChildProcessError:
            return False  # reaped elsewhere, or not our child any more
        except OSError:  # EINTR and friends: still ours until proved otherwise
            return True
    else:
        try:
            os.kill(pid, 0)
        except OSError:
            return False  # gone, zombie and all
    return True


def stop_group(pid: int) -> None:
    """SIGTERM the engine's group, SIGKILL after the grace (plan 5.3).

    One rule: the whole grace is waited out before the SIGKILL, dead leader
    or not. The grace is bought for the members — a TERM trap that tidies
    and leaves gets its two seconds whatever the leader did — and the
    leader, observed but never reaped while it dies, holds the group id all
    the same, so the wait is safe: the ``killpg`` of the SIGKILL cannot
    reach a group that reused the pid. Where ``os.waitid`` is missing
    (macOS CPython before 3.13) nothing is waited on at all — the leader
    stays unreaped through the slept-out grace. The reaping happens after
    the SIGKILL.
    """
    # The one rule of gates/jobs.py, imported here and now: the engine's own
    # import loads no gates module (held by the round's import test), and a
    # local import keeps it that way (ORCH-1138).
    from ..gates.jobs import _may_signal

    if not _may_signal(pid):
        return
    try:
        os.killpg(pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError):
        return
    deadline = time.monotonic() + STOP_GRACE_SECONDS
    while time.monotonic() < deadline:
        # Still ours, dead or alive? The observation reaps nothing: the
        # grace runs out in full before the SIGKILL either way.
        if not _still_ours(pid):
            break  # not our child any more, or already reaped elsewhere
        time.sleep(_POLL_SECONDS)
    try:
        os.killpg(pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass
    try:
        os.waitpid(pid, 0)
    except ChildProcessError:
        pass


_SIGNALS = ()
if hasattr(signal, "SIGINT") and hasattr(signal, "SIGTERM") and hasattr(signal, "SIGHUP"):
    _SIGNALS = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)


def _stop_current(signum, frame):  # noqa: ARG001 - signal handler shape
    """The way out: stop the engine's whole group — SIGTERM, then SIGKILL
    after the grace, so a member that ignores SIGTERM goes too — then take
    the signal oneself (5.2, 5.3). The stop is not gated on the leader's
    aliveness: a leader that exited but is not reaped yet keeps the group
    alive, and its members go with it, so the gate is only whether the
    leader still counts as ours — observed without reaping, which
    ``poll()`` would do (WR-export-C2-3). While the engine's own start is in
    flight there is no registered engine to stop; the signal is parked for
    :func:`run_engine` to deliver, against the moment the registration is
    done (widen-export-r3-C1-2)."""
    del frame
    proc = _RUNNING
    if proc is not None and _still_ours(proc.pid):
        try:
            stop_group(proc.pid)
        except OSError:
            pass
    elif _RUNNING is None and _STARTING:
        global _PENDING
        _PENDING = signum
        return
    signal.signal(signum, signal.SIG_DFL)
    os.kill(os.getpid(), signum)


def _deliver_pending() -> None:
    """Deliver the signal the handler parked while the engine's start was in
    flight (widen-export-r3-C1-2), through :func:`_stop_current` itself: the
    registered engine, if there is one, is stopped, and the signal is taken
    — here, on the same path any other signal takes. When the start failed
    there is nothing to stop and the signal is simply taken."""
    global _PENDING
    pending, _PENDING = _PENDING, None
    if pending is not None:
        _stop_current(pending, None)


#: The handlers a call found installed, restored when it ends. A signal the
#: caller ignores (``SIG_IGN``, as under ``nohup``) stays ignored.
_PREVIOUS_HANDLERS: dict[int, object] = {}


def _install_handlers() -> None:
    for num in _SIGNALS:
        try:
            previous = signal.getsignal(num)
            # A handler not installed from Python reads back as None; leave it
            # alone, as a caller's SIG_IGN is left alone — restoring it with
            # signal.signal(num, None) would raise.
            if previous is None or previous == signal.SIG_IGN:
                continue
            signal.signal(num, _stop_current)
            _PREVIOUS_HANDLERS[num] = previous
        except (OSError, ValueError):
            pass


def _restore_handlers() -> None:
    for num, previous in list(_PREVIOUS_HANDLERS.items()):
        try:
            signal.signal(num, previous)
        except (OSError, ValueError):
            pass
    _PREVIOUS_HANDLERS.clear()


# --------------------------------------------------------------- delivery ----


def result(
    *,
    ok: bool,
    rendered: bool,
    source: Path | str,
    output: Path | str,
    deliverable: Path | str,
    fmt: str,
    engine: str,
    reason: str = "",
    detail: str = "",
    warnings: tuple[str, ...] | list[str] = (),
    stopped: bool = False,
) -> dict:
    """The one result object of plan 3.2: every key, on every path.

    ``bytes`` is the output file's size when rendered, else 0.
    """
    output_path = Path(output) if output else None
    size = 0
    if rendered and output_path is not None:
        try:
            size = output_path.stat().st_size
        except OSError:
            size = 0
    return {
        "ok": bool(ok),
        "rendered": bool(rendered),
        "source": str(source),
        "output": str(output),
        "deliverable": str(deliverable),
        "format": fmt,
        "engine": engine,
        "reason": reason,
        "detail": detail,
        "warnings": list(warnings),
        "bytes": size,
        "stopped": bool(stopped),
    }


def program_available(program: str, environ: Mapping[str, str]) -> bool:
    """Whether ``program`` is on the ``PATH`` of ``environ`` — the one lookup
    of an exporter's name, made by the command before it calls
    :func:`deliver`; ``deliver`` itself looks no program up
    (WR-export-C2-4)."""
    return shutil.which(program, path=environ.get("PATH") or "") is not None


def no_exporter_result(
    *,
    source: Path | str,
    fmt: str,
    engine_name: str,
    program: str,
    warnings: tuple[str, ...] | list[str] = (),
) -> dict:
    """The ``no_exporter`` answer of D6, answered by the command after the
    target's other refusals, and never handed ``deliver`` the source as a
    target: with no exporter no engine runs, and ``deliver`` is not called
    (WR-export-C2-4)."""
    return result(
        ok=True,
        rendered=False,
        source=source,
        output="",
        deliverable=source,
        fmt=fmt,
        engine=engine_name,
        reason="no_exporter",
        detail=(
            f"no program named {program} is on PATH; "
            "the source file is the deliverable"
        ),
        warnings=warnings,
    )


def deliver(
    build: "Callable[[Path], list[str]]",
    *,
    source: Path,
    target: Path,
    fmt: str,
    engine: str,
    setup_kind: str | None = None,
    replace: bool = False,
    warnings: tuple[str, ...] | list[str] = (),
    timeout: float = TIMEOUT,
    clock: "Callable[[], float]" = time.monotonic,
    sleep: "Callable[[float], None]" = time.sleep,
    environ: Mapping[str, str] | None = None,
) -> tuple[dict, int]:
    """The one tail of both commands (plan 5.2): private directory, run,
    the table of 5.2, place, result, clean-up.

    ``build(private)`` returns the engine's argv; the engine's file is then
    ``private / ("out." + fmt)``. The command has looked the exporter up in
    the ``PATH`` of ``environ`` and answered ``no_exporter`` (D6) before ever
    calling this — ``deliver`` itself runs no lookup, and always runs an
    engine. ``environ`` is also the engine's environment (the
    process's own when ``None``): the engine is run in the
    environment of the invocation, not the dispatcher's. A run of the table
    marked 2 raises ``Refuse``; every other path returns ``(result, code)``.
    An engine that cannot be started (an ``OSError`` from the program's own
    start) is refused likewise.
    """
    if environ is None:
        environ = os.environ
    private = Path(tempfile.mkdtemp(prefix="vsdd-export-"))
    outfile = private / f"out.{fmt}"
    stdout_path = private / "engine.out"
    stderr_path = private / "engine.err"
    try:
        _install_handlers()
        try:
            argv = build(private)
            outcome = run_engine(
                argv,
                outfile=outfile,
                stdout_path=stdout_path,
                stderr_path=stderr_path,
                timeout=timeout,
                clock=clock,
                sleep=sleep,
                env=environ,
            )
        except OSError as exc:
            # The program could not be started (3.6); deliver refuses.
            raise Refuse(f"the engine could not be started: {exc}") from exc
        if not outcome["rendered"]:
            if outcome["not_set_up"] and setup_kind is not None:
                raise Refuse(_setup_message(setup_kind))
            if outcome["timed_out"]:
                reason = "engine_timeout"
                detail = f"the engine ran past {int(timeout)} seconds without a whole file"
            else:
                reason = "engine_failed"
                detail = f"the engine failed (exit {outcome['returncode']}, no whole file)"
                if outcome["stderr"]:
                    detail = f"{detail}\n{outcome['stderr']}"
            return (
                result(
                    ok=False,
                    rendered=False,
                    source=source,
                    output="",
                    deliverable="",
                    fmt=fmt,
                    engine=engine,
                    reason=reason,
                    detail=detail,
                    warnings=warnings,
                    stopped=bool(outcome["stopped"]),
                ),
                1,
            )
        hidden: Path | None = None
        try:
            hidden = place(outfile, target, replace=replace)
        except OSError as exc:
            return (
                result(
                    ok=False,
                    rendered=False,
                    source=source,
                    output="",
                    deliverable="",
                    fmt=fmt,
                    engine=engine,
                    reason="write_failed",
                    detail=f"the file could not be put in place: {exc}",
                    warnings=warnings,
                    stopped=bool(outcome["stopped"]),
                ),
                1,
            )
        finally:
            # Step (d): the hidden copy goes first. After a link it still
            # exists; after a replace it is already the target's former name
            # gone, and the unlink is quiet either way.
            if hidden is not None:
                _quiet_unlink(hidden)
        return (
            result(
                ok=True,
                rendered=True,
                source=source,
                output=target,
                deliverable=target,
                fmt=fmt,
                engine=engine,
                warnings=warnings,
                stopped=bool(outcome["stopped"]),
            ),
            0,
        )
    finally:
        try:
            _restore_handlers()
        finally:
            # The private directory goes even if a handler's restoration
            # raised: no leftover of this call survives its own error.
            shutil.rmtree(private, ignore_errors=True)


def _setup_message(kind: str) -> str:
    label, size = SETUP_LABELS[kind]
    return (
        f"the {label} engine is not set up on this machine; nothing was written. "
        f"Run this once (it downloads about {size}), "
        f"then the same command again: {SETUP_COMMANDS[kind]}"
    )
