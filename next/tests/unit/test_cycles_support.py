"""Fixtures for the cycles unit's tests: the three promise stand-ins the
plan's section 2 names — ``request_row`` (catalogue P3), ``approved_release``
(records-locks P1) and ``spikes_stub`` (registers-spikes P6) — and the helper
that runs one snippet in a second process (T1, T8).

The promises are stood in only here, never in product code."""

from __future__ import annotations

import contextlib
import inspect
import os
import re
import subprocess
import sys
import types
from pathlib import Path

_PY = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py"

_SPIKE_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,47}$")


@contextlib.contextmanager
def request_row(*, with_d3: bool):
    """The shipped ``change-request`` row, built both ways around the D3
    keys ``decision`` and ``spike``: ``with_d3`` makes sure the two keys
    are there, ``not with_d3`` takes them out of a copy of the row's
    frontmatter. Each branch states its own fact on every tree, whichever
    keys the shipped row itself carries. The loader swap is undone and the
    registry cache cleared on exit, so readers outside the block — a later
    assertion in the same test, say — see the shipped registry again."""
    from vsdd import policy
    from vsdd.state import artifacts

    table = policy.load("artifacts")
    row = dict(table["change-request"])
    frontmatter = dict(row["frontmatter"])
    if with_d3:
        frontmatter["decision"] = "str?"
        frontmatter["spike"] = "str?"
    else:
        frontmatter.pop("decision", None)
        frontmatter.pop("spike", None)
    row["frontmatter"] = frontmatter
    table["change-request"] = row
    saved_loader = artifacts.load_policy
    artifacts.load_policy = lambda name: table
    artifacts.registry.cache_clear()
    try:
        yield table
    finally:
        artifacts.load_policy = saved_loader
        artifacts.registry.cache_clear()


def approved_release(root, cycle: str, ref: str = "refs/heads/develop"):
    """Open the cycle's ``release`` decision, passing ``ref`` and its
    ``digests.release_digest`` when ``decision_open`` takes ``ref`` (promise
    P1); a plain open otherwise, which reads ``approved`` forever."""
    from vsdd.state import decisions

    kwargs = {}
    parameters = inspect.signature(decisions.decision_open).parameters
    if "ref" in parameters:
        from vsdd.state import digests

        kwargs["ref"] = ref
        kwargs["digest"] = digests.release_digest(root, ref)
    return decisions.decision_open(
        root, cycle=cycle, kind="release", packet="Release 1.0.0.", **kwargs
    )


@contextlib.contextmanager
def spikes_absent(monkeypatch):
    """The module ``vsdd.state.spikes`` absent: ``sys.modules`` holds
    ``None`` under its name, so ``from .spikes import ...`` raises
    ``ModuleNotFoundError`` — exactly what a tree without the module
    raises, on every base. For the two ``not_built`` / ``no module`` cases
    of T10 and T11. Undone in a monkeypatch context of its own, so a
    nesting absence never undoes the ``request_row`` patch around it."""
    with monkeypatch.context() as scoped:
        scoped.setitem(sys.modules, "vsdd.state.spikes", None)
        try:
            yield
        finally:
            scoped.undo()


@contextlib.contextmanager
def spikes_stub(monkeypatch, ledger: dict):
    """A module ``vsdd.state.spikes`` in ``sys.modules``: ``NAME_RE`` and
    ``named_entry`` reading ``ledger`` (name -> record or ``None``). Undone
    in a monkeypatch context of its own, so a nesting stub never undoes the
    ``request_row`` patch around it."""
    module = types.ModuleType("vsdd.state.spikes")
    module.NAME_RE = _SPIKE_NAME_RE

    def named_entry(project, name: str):
        return ledger.get(name)

    module.named_entry = named_entry
    with monkeypatch.context() as scoped:
        scoped.setitem(sys.modules, "vsdd.state.spikes", module)
        try:
            yield module
        finally:
            scoped.undo()


def write_state(root, rel: str, text: str) -> None:
    """Write one tracked state file and commit it; a commit with nothing to
    write is fine."""
    import subprocess

    path = Path(root) / ".factory" / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    git = ["git", "-C", str(Path(root) / ".factory")]
    subprocess.run([*git, "add", "-A", "--", rel], check=True, capture_output=True)
    staged = subprocess.run([*git, "diff", "--cached", "--quiet"], capture_output=True)
    if staged.returncode != 0:
        subprocess.run(
            [*git, "-c", "user.email=factory@example.test",
             "-c", "user.name=Factory Test", "commit", "-qm", f"factory: {rel}"],
            check=True, capture_output=True,
        )


def run_in_second_process(root, code: str, timeout: int = 20) -> tuple[int, str]:
    """One snippet in a second interpreter, the project root as ``root``.
    Returns ``(returncode, output)``; 20 seconds at most."""
    script = (
        "import sys\n"
        f"sys.path.insert(0, {_PY.as_posix()!r})\n"
        "from pathlib import Path\n"
        f"root = Path({str(root)!r})\n"
        "from vsdd.state import cycles, requests\n"
        "from vsdd.state.store import StoreRefused, StoreBusy, StoreCorrupt\n"
        f"{code}\n"
    )
    proc = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        timeout=timeout,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    return proc.returncode, proc.stdout + proc.stderr
