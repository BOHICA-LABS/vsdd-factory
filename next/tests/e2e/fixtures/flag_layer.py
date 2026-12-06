#!/usr/bin/env python3
"""The story-behind-flag loader: builds the project the leg ``behind-flag``
runs in (plan flags-duties.md 3.5; RESOLUTIONS-duties S1).

    cd next && uv run --no-sync python -B tests/e2e/fixtures/flag_layer.py \\
        <directory> --local

``<directory>`` is built exactly as ``load.py story-behind-flag <dir>``
builds it (decision D2: the overlay is data only; D3: records are made,
never copied) -- the story without the product layer, the flags off. Then,
in the order 5.2 states (a kill in a gap leaves a directory the next call
refuses as not empty, so a load is made fresh, never resumed):

1. ``product``: the overlay's ``product/`` is laid over the checkout, each
   path a regular file resolving inside it, and committed on ``main``
   (pushed, with a remote).
2. ``approve``: the ``spec`` decision is opened again with the digest's own
   ``files`` and ``accepted=("ADR-001",)``, and settled ``approve`` with
   ``flags=named`` -- the real route the F-APPROVE settle check demands
   (decision D6; flags-approve's ``flags/lifecycle.py``).
3. ``flags``: F-FILL (``vsdd.flags.fill``) copies ``[flags]`` of the
   toolchain file into ``factory.toml``'s ``[flags.approved]``, then
   ``commits.flush`` settles the state branch.
4. ``post``: the flag system is on, every precondition of the story is met,
   and the checkout is clean on ``main``.

It prints the loader's summary with ``base`` and ``state_commit`` read
again and ``flags: "on"`` added, and exits 0. Exit 2 means refused before
anything was made (a used directory, a call with neither or both of
``--local`` and ``--remote`` -- the fixture loader's own refusals); exit 1
means a step failed, one line ``load: <step>: <reason>`` on standard error.
The exceptions are the fixture loader's own: this module defines none.

Standard library and ``vsdd`` only. Not imported by the shipped plugin.
"""

from __future__ import annotations

import json
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

FIXTURES = Path(__file__).resolve().parent
E2E = FIXTURES.parent
NEXT = E2E.parent.parent  # .../next: holds plugins/ and tests/e2e

#: The overlay this loader builds, and the source its approval carries.
NAME = "story-behind-flag"
SOURCE = "named"

#: The decision record whose id the opened ``spec`` decision accepts.
ACCEPTED = ("ADR-001",)

#: The product layer: laid over the checkout, committed on ``main``.
PRODUCT = FIXTURES / NAME / "product"

# Run as a script, the shipped package and the tests package are found
# beside the repository's next/; the harness and the plugin each insert
# their own path (B2's rule).
if __package__ in (None, ""):
    sys.path.insert(0, str(NEXT / "plugins" / "vsdd-factory" / "py"))
    sys.path.insert(0, str(NEXT))

# The import stands after the path insert a script run needs (E402 is
# silenced for that reason): run as a script, `next/` and the plugin's
# package are found beside the repository before this line reads them.
from tests.e2e.fixtures.load import LoadFailed, LoadRefused, load as overlay_load  # noqa: E402


# --------------------------------------------------------------------------
# The recipe steps


def load(directory: str | Path, *, local: bool, remote: str | Path | None = None,
         keys: tuple = (), extra: tuple = ()) -> dict:
    """Build the story-behind-flag project in ``directory`` and return the
    summary ``main`` prints: the fixture loader's, ``base`` and
    ``state_commit`` read again, and ``flags: "on"``."""
    summary = overlay_load(
        NAME, directory, local=local, remote=remote,
        keys=tuple(keys), extra=tuple(extra),
    )
    target = Path(directory)
    _step_product(target, push=remote is not None)
    _step_approve(target, cycle=str(summary["cycle"]))
    _step_flags(target)
    _step_flush(target)
    _step_post_checks(target, story=str(summary["story"]), cycle=str(summary["cycle"]))
    return _summary(target, summary)


def _step_product(target: Path, *, push: bool) -> None:
    """The product layer over the checkout, one commit on ``main``. The
    copies are refused before any is made (5.1: nothing copied), each
    source a regular file of the product layer and each destination inside
    the checkout once resolved (5.3)."""
    copies: list[tuple[Path, Path]] = []
    root = PRODUCT.resolve()
    for source in sorted(PRODUCT.rglob("*")):
        relative = source.relative_to(PRODUCT)
        # A symlink is refused before is_dir() reads through it: a linked
        # directory is a link, not a directory of the layer (5.1).
        if source.is_symlink():
            raise LoadFailed("product", f"{relative} is a symlink: the product layer "
                                        "carries regular files only")
        if source.is_dir():
            continue
        try:
            source.resolve().relative_to(root)
        except ValueError:
            raise LoadFailed("product", f"{relative} resolves outside the product layer")
        destination = target / relative
        if not _inside(destination, target):
            raise LoadFailed(
                "product", f"{relative} resolves outside the checkout "
                           f"({_shown(destination)})")
        copies.append((source, destination))
    for source, destination in copies:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    _git(target, "product", "add", "--", *sorted(
        str(destination.relative_to(target)) for _source, destination in copies))
    if _git(target, "product", "status", "--porcelain").strip():
        _git(target, "product", "commit", "-q", "-m", f"Lay the {NAME} product layer")
    if push:
        _git(target, "product", "push", "-q")


def _step_approve(target: Path, *, cycle: str) -> None:
    """The ``spec`` decision opened again -- ``files`` the digest's own,
    ``accepted`` the flag system's record -- and settled ``approve`` with
    ``flags=named``, the real route (D6)."""
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.digests import spec_digest

    digest, files = spec_digest(target)
    session = f"flag-load-{secrets.token_hex(4)}"
    try:
        decision_open(
            target, cycle=cycle, kind="spec",
            packet="# Specification approval", digest=digest,
            files=[str(one) for one in files], accepted=ACCEPTED,
        )
        settle_decision(target, "spec", "approve", [("flags", SOURCE)], "", session)
    except _step_faults() as exc:
        raise LoadFailed("approve", _text(exc)) from exc


def _step_flags(target: Path) -> None:
    """F-FILL: ``[flags.approved]`` equal to the approved proposal, then
    the state flush that settles it. The fill never raises; its ``refused``
    answer and a state that is not ``on`` are the step's failure."""
    from vsdd.flags.fill import fill

    result = fill(target)
    if result.get("state") == "refused":
        raise LoadFailed("flags", str(result.get("error") or "the fill was refused"))
    state = _flags_state(target)
    if state != "on":
        raise LoadFailed("flags", f"the flag system is {state!r}, not on, "
                                  f"after the fill: {result}")


def _step_flush(target: Path) -> None:
    from vsdd.state.commits import flush

    result = flush(target, "flags on")
    if result.get("state") not in ("committed", "clean") or result.get("rejected"):
        raise LoadFailed("flags", f"the state flush did not settle: {result}")


def _step_post_checks(target: Path, *, story: str, cycle: str) -> None:
    """On, the story's preconditions met, a clean checkout on ``main``."""
    from vsdd.state.preconditions import check as preconditions_check

    if _flags_state(target) != "on":
        raise LoadFailed("post", "the flag system is not on")
    for row in preconditions_check(target, "story", subject=story, cycle=cycle):
        if not row["met"]:
            raise LoadFailed("post", f"{row['name']}: {row['detail']}")
    branch = _git(target, "post", "rev-parse", "--abbrev-ref", "HEAD").strip()
    if branch != "main":
        raise LoadFailed("post", f"the checkout is on {branch!r}, not main")
    status = _git(target, "post", "status", "--porcelain").strip()
    if status:
        raise LoadFailed("post", f"the checkout is not clean:\n{status}")


def _summary(target: Path, summary: dict) -> dict:
    """The loader's summary, ``base`` and ``state_commit`` read again, and
    ``flags: "on"``."""
    out = dict(summary)
    out["base"] = _git(target, "post", "rev-parse", "refs/heads/main").strip()
    out["state_commit"] = _git(target, "post", "rev-parse", "refs/heads/factory-artifacts").strip()
    out["flags"] = "on"
    return out


# --------------------------------------------------------------------------
# Helpers


def _flags_state(target: Path) -> str:
    """The project's flag state, read from the written configuration."""
    from vsdd.config import load as config_load
    from vsdd.flags import settings as flags_settings

    config = config_load(target / ".factory" / "factory.toml")
    return flags_settings.state(config.data["flags"])


def _inside(path: Path, root: Path) -> bool:
    """Whether ``path``, resolved, stays under ``root``: the check 5.3
    holds the product layer to (a symlinked parent cannot carry the copy
    outside the checkout)."""
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError:
        return False
    return True


def _step_faults() -> tuple:
    """The faults a store step turns into its ``LoadFailed``: the store's
    own refusals, a corrupt record, git. Not a broad ``except``: a
    KeyboardInterrupt or a MemoryError leaves."""
    from vsdd.state.store import StoreCorrupt, StoreRefused

    return (StoreRefused, StoreCorrupt, OSError, ValueError)


def _text(exc: BaseException) -> str:
    text = str(exc)
    return text or type(exc).__name__


def _shown(path: Path) -> str:
    try:
        return str(path.resolve())
    except OSError:
        return str(path)


def _git(root: Path, step: str, *args: str) -> str:
    """One git call in the named step of the load: a failure is that
    step's ``LoadFailed``, never every step's ``product``
    (WR-flags-duties-9)."""
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    if done.returncode != 0:
        raise LoadFailed(step, f"git {' '.join(args)} failed: {done.stderr.strip()}")
    return done.stdout


# --------------------------------------------------------------------------
# Command line


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    directory, remote = "", None
    local = False
    rest = list(argv)
    while rest:
        token = rest.pop(0)
        if token == "--local":
            local = True
        elif token == "--remote":
            if not rest:
                print("load: --remote names no directory", file=sys.stderr)
                return 2
            remote = rest.pop(0)
        elif token in ("-h", "--help"):
            print(__doc__)
            return 0
        elif not directory:
            directory = token
        else:
            print(f"load: unexpected argument {token!r}", file=sys.stderr)
            return 2
    if not directory:
        print("usage: flag_layer.py <directory> --local | --remote <dir>", file=sys.stderr)
        return 2
    try:
        summary = load(directory, local=local, remote=remote)
    except LoadRefused as exc:
        print(f"load: {exc}", file=sys.stderr)
        return 2
    except LoadFailed as exc:
        print(f"load: {exc.step}: {exc.reason}", file=sys.stderr)
        return 1
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
