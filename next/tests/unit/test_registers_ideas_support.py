"""Helpers of the registers-ideas tests (plan section 2); no test of its own.

``project`` builds a factory project whose path holds a space and an ``é``;
``vsdd`` runs the dispatcher in process; ``launch`` runs ``bin/vsdd`` in the
template's environment with ``HOME=root.parent`` (``find_project_root`` stops
below ``HOME``); ``closure`` writes closure records through the real
``cycles.closure_update``; ``held_flush_lock`` holds ``flush.lock`` in a child
process the way ``test_state_cmds.py`` does; ``outside_inputs`` is the stand-in
of the plan's section 4 (b): ``artifacts.kind_of`` answers ``None`` under
``.factory/research/inputs/``.
"""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import subprocess
import sys
from pathlib import Path

from vsdd.cli import dispatch
from vsdd.state import cycles
from ._repo import make_project

BIN_VSDD = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "bin" / "vsdd"

ENV_PATH_PARTS = ["/usr/local/bin", "/usr/bin", "/bin"]


def project(tmp_path) -> Path:
    """A factory project, real ``init``, root path holding a space and ``é``."""
    return make_project(Path(tmp_path) / "pro jét")


def environ_for(root: Path) -> dict:
    """The template's environment: the interpreters on PATH, ``HOME`` beside
    the project so the root walk stops below it, and one fresh caller
    marker — a run command carries one per call (the fence's form F2)."""
    from tests.unit.story_ready import write_caller

    env = {"PATH": ":".join(ENV_PATH_PARTS), "HOME": str(root.parent),
           "VSDD_CALLER": write_caller(root)}
    for tool in (shutil.which("uv"), sys.executable):
        if tool:
            parent = str(Path(tool).parent)
            if parent not in env["PATH"].split(":"):
                env["PATH"] = f"{parent}:{env['PATH']}"
    return env


def vsdd(root, *words, wait=None):
    """One in-process run of ``vsdd`` with ``--json``; ``(code, payload, stderr)``."""
    out, err = io.StringIO(), io.StringIO()
    argv = ["-C", str(root), *words, "--json"]
    if wait is not None:
        argv += ["--wait", str(wait)]
    code = dispatch.main(
        argv,
        stdout=out,
        stderr=err,
        stdin_tty=True,
        environ=environ_for(root),
    )
    payload = json.loads(out.getvalue()) if out.getvalue().strip() else {}
    return code, payload, err.getvalue()


def launch(root, *words):
    """One run through ``bin/vsdd``, in the template's environment."""
    proc = subprocess.run(
        [str(BIN_VSDD), "-C", str(root), *[str(word) for word in words], "--json"],
        capture_output=True,
        text=True,
        env=environ_for(root),
    )
    payload = json.loads(proc.stdout) if proc.stdout.strip() else {}
    return proc.returncode, payload, proc.stderr


def enc(text: str) -> str:
    """The prelude's ``enc()``: percent-encoded UTF-8."""
    return "".join(f"%{byte:02X}" for byte in text.encode("utf-8"))


def enc_object(obj) -> str:
    return enc(json.dumps(obj))


def closure(root, cycle: str, workflow: str, subject: str, **fields) -> dict:
    """Write one closure record through the real ``closure_update``."""
    def mutate(record: dict) -> None:
        record.update(fields)

    return cycles.closure_update(root, cycle, workflow, subject, mutate)


_HOLD_PROGRAM = (
    "import fcntl, os, time\n"
    "fd = os.open({path!r}, os.O_RDWR | os.O_CREAT)\n"
    "fcntl.flock(fd, fcntl.LOCK_EX)\n"
    "print('held', flush=True)\n"
    "time.sleep({seconds})\n"
)


@contextlib.contextmanager
def held_flush_lock(root, seconds: float = 30.0):
    """Hold ``flush.lock`` of the project in a child process."""
    lock_file = Path(root) / ".factory" / "local" / "flush.lock"
    lock_file.parent.mkdir(parents=True, exist_ok=True)
    holder = subprocess.Popen(
        [
            sys.executable,
            "-I",
            "-c",
            _HOLD_PROGRAM.format(path=str(lock_file), seconds=seconds),
        ],
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        assert holder.stdout.readline().strip() == "held"
        yield holder
    finally:
        holder.kill()
        holder.wait()


def outside_inputs(monkeypatch) -> None:
    """The promise of `catalogue` (b), stood in: ``kind_of`` gives ``None``
    for a path under ``.factory/research/inputs/``, so ``check_text`` gives
    ``[]`` and flush commits the file."""
    from vsdd.state import artifacts

    real = artifacts.kind_of

    def patched(rel):
        text = Path(rel).as_posix()
        if ".factory/research/inputs/" in text:
            return None
        return real(rel)

    monkeypatch.setattr(artifacts, "kind_of", patched)


def seeded(seed: int, count: int, alphabet: str, length: int) -> list[str]:
    """Deterministic seeded strings over ``alphabet``."""
    import random

    rng = random.Random(seed)
    return [
        "".join(rng.choice(alphabet) for _ in range(rng.randrange(1, length)))
        for _ in range(count)
    ]
