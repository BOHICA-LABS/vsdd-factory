"""The terminal shim's state and installer (plan doctor.md 3.5, 5.2;
``terminal-shim.md``).

The shim is ``~/.local/bin/vsdd``, a few lines of ``sh`` whose bytes are
:func:`script_bytes`'s. ``state`` answers ``absent``, ``current``, ``old``
(the digest is in :data:`OLD_SHIMS`) or ``foreign`` — a file this plugin did
not write, a symlink or a directory. ``install`` writes, replaces or leaves
it, through a temporary file beside the target and ``os.replace`` (a kill
leaves the target whole); a foreign target and a missing ``HOME`` raise
:class:`~vsdd.cli.dispatch.Refuse`, the one way out of ``doctor``'s run.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

from ..cli.dispatch import Refuse
from .proc import pid_alive, shim_pid_of

__all__ = ["OLD_SHIMS", "SHIM_RELATIVE", "digest_of", "install", "path_of", "script_bytes",
           "state"]

#: Where the shim lives, under ``$HOME`` (3.5).
SHIM_RELATIVE = Path(".local") / "bin" / "vsdd"

#: Digests of shim texts earlier releases wrote; each is replaced on install.
OLD_SHIMS: tuple[str, ...] = ()

_FOREIGN = "{path} is not a shim this plugin wrote; move it aside and run again"

_NO_HOME = "no HOME is set: vsdd cannot tell where the shim would live"

#: The mode a written shim carries (3.5: executable).
SHIM_MODE = 0o755


def path_of(environ) -> Path | None:
    """The shim's path under the environment's ``HOME``; ``None`` without one."""
    home = str(environ.get("HOME", "") or "")
    if not home:
        return None
    return Path(home) / SHIM_RELATIVE


def digest_of(path) -> str | None:
    """The SHA-256 of ``path``'s bytes; ``None`` when unreadable."""
    try:
        with open(path, "rb") as handle:
            return hashlib.sha256(handle.read()).hexdigest()
    except OSError:
        return None


def script_bytes() -> bytes:
    """The shim's bytes, whose digest ``state`` compares against."""
    return (Path(__file__).resolve().parent / "shim.sh").read_bytes()


def _script_digest() -> str:
    return hashlib.sha256(script_bytes()).hexdigest()


def state(environ) -> str | None:
    """The state of the shim under ``environ``: ``absent``, ``current``,
    ``old`` or ``foreign``; ``None`` when no ``HOME`` is set. A symlink, a
    directory and any foreign file are ``foreign`` (3.5)."""
    target = path_of(environ)
    if target is None:
        return None
    if target.is_symlink():
        return "foreign"
    if not target.exists():
        return "absent"
    if not target.is_file():
        return "foreign"
    digest = digest_of(target)
    if digest is None:
        return "foreign"
    if digest == _script_digest():
        return "current"
    if digest in OLD_SHIMS:
        return "old"
    return "foreign"


def install(environ) -> tuple:
    """Write, replace or leave the shim (3.5). Answers ``(path, action)``:
    ``written``, ``replaced`` or ``unchanged``. Raises :class:`Refuse` for a
    foreign target and for no ``HOME``."""
    target = path_of(environ)
    if target is None:
        raise Refuse(_NO_HOME)
    current = state(environ)
    if current == "foreign":
        raise Refuse(_FOREIGN.format(path=target))
    if current == "current":
        _sweep_temporaries(target)
        return target, "unchanged"
    action = "replaced" if current == "old" else "written"
    _sweep_temporaries(target)  # our own pid's prefix leftover makes room (5.2)
    _write(target)
    _sweep_temporaries(target)
    return target, action


def _write(target: Path) -> None:
    text = script_bytes()
    scratch = target.parent / f".vsdd-{os.getpid()}.tmp"
    own = False  # true once this call's open(scratch, "xb") has succeeded
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(scratch, "xb") as handle:
            own = True
            handle.write(text)
        os.chmod(scratch, SHIM_MODE)
        os.replace(scratch, target)
    except OSError as exc:
        # only a file this call created — a partial copy of the shim — goes;
        # a temp that stood before the call, empty included, and a non-prefix
        # one keep the refusal (5.3, WR-doctor-C1-3)
        try:
            if own and scratch.is_file() and text.startswith(scratch.read_bytes()):
                scratch.unlink()
        except OSError:
            pass
        raise Refuse(f"the shim could not be written at {target}: {exc}") from exc


def _sweep_temporaries(target: Path) -> None:
    """A ``.vsdd-<pid>.tmp`` beside the target whose bytes are a prefix of
    the shim text is a kill's leftover and goes (5.2); a temp of a live
    other process is that install's and stays (WR-doctor-10), as does an
    empty file and anything else. A name carrying this process's own pid is
    not live (WR-doctor-C1-3): the prefix proof still decides."""
    try:
        candidates = sorted(target.parent.glob(".vsdd-*.tmp"))
    except OSError:
        return
    text = script_bytes()
    mine = os.getpid()
    for leftover in candidates:
        try:
            pid = shim_pid_of(leftover.name)
            if pid != mine and pid_alive(pid):
                continue
            data = leftover.read_bytes()
            if data and text.startswith(data):  # a kill's partial copy of the shim
                leftover.unlink()
        except OSError:
            continue
