"""The project builder the record-store tests start from (plan records.md 2).

``make_project(tmp_path, *, remote=False)`` runs S1's real ``init``
(``_repo.make_project``) and opens one cycle, the state every record-store
test assumes. ``spec_file(root, rel, text)`` writes and commits one file
under ``.factory/``, so a digest covers it. The widening's additions
(plan records-locks 2): ``git_env``, ``caller_marker``, ``approve_spec``,
``second_clone`` and ``open_release`` — a ``release`` decision opened with
the integration branch's ``ref`` and its digest.
"""

from __future__ import annotations

import secrets
import subprocess
import tomllib
from pathlib import Path

from ._repo import make_project as _make_project
from vsdd.state import cycles

CYCLE = "product-1"


def make_project(tmp_path, *, remote: bool = False) -> Path:
    """A scratch project, real ``init``, one open cycle named ``product-1``;
    with ``remote``, a bare origin and ``develop`` pushed to it."""
    root = _make_project(tmp_path, remote=remote)
    open_cycle(root)
    return root


def git_env(**extra) -> dict:
    """The test environment's git: this process's environment with the
    person's global and system configuration switched off, so a behaviour
    the tests see is the tool's and the platform's, not the machine's. Pass
    author and committer names through ``extra`` when the test cares."""
    import os

    env = dict(os.environ)
    env.update(
        {
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_SYSTEM": "/dev/null",
            "GIT_TERMINAL_PROMPT": "0",
        }
    )
    env.update({key: value for key, value in extra.items()})
    return env


def open_cycle(root: Path, cycle: str = CYCLE) -> dict:
    """One open product cycle, written by the real store."""
    return cycles.cycle_write(
        root,
        {
            "id": cycle,
            "kind": "product",
            "title": "Product cycle",
            "route": "standard",
            "opened": "2026-11-24T08:00:00Z",
            "baseline": "",
            "request": "brief",
        },
    )


def spec_file(root: Path, rel: str, text: str) -> Path:
    """Write one file into the state tree and commit it there, so the tracked
    state and any digest built on it see it. ``rel`` is project-relative
    (``.factory/specs/...``) or state-relative (``specs/...``)."""
    inner = rel[len(".factory/") :] if rel.startswith(".factory/") else rel
    path = Path(root) / ".factory" / inner
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    git(root / ".factory", "add", "-A", "--", inner)
    git(
        root / ".factory",
        "-c",
        "user.name=Factory Test",
        "-c",
        "user.email=factory@example.test",
        "commit",
        "-qm",
        f"factory: {inner}",
    )
    return path


def git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=str(cwd), check=True, capture_output=True)


def git_out(cwd: Path, *args: str, check: bool = True) -> str:
    """One git call's stdout, under :func:`git_env`."""
    done = subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        check=check,
        capture_output=True,
        text=True,
        env=git_env(),
    )
    return done.stdout


def caller_marker(root: Path, session: str, *, agent_id: str = "", agent_type: str = "",
                  cwd=None) -> str:
    """One caller marker for the session, written by
    ``hooks.caller.write_marker``; returns the key a ``VSDD_CALLER`` carries."""
    from vsdd.hooks.caller import write_marker

    class _Context:
        pass

    context = _Context()
    context.session_id = session
    context.agent_id = agent_id
    context.agent_type = agent_type
    context.cwd = str(cwd or root)
    key = secrets.token_hex(16)
    write_marker(context, key, root)
    return key


def approve_spec(root: Path, cycle: str = CYCLE, *, accepted=()) -> dict:
    """The cycle's ``spec`` decision, opened over the current specification
    set and settled ``approved`` — the stored approval ``spec_locked``
    reads."""
    from vsdd.state import decisions, digests

    digest, files = digests.spec_digest(root)
    decisions.decision_open(
        root,
        cycle=cycle,
        kind="spec",
        packet="# Spec\n",
        digest=digest,
        files=files,
        accepted=accepted,
    )
    return decisions.settle_decision(root, "spec", "approve", [], "", "fixture-session")


def integration_branch(root: Path) -> str:
    """``branches.integration`` of the project's configuration."""
    data = tomllib.loads((Path(root) / ".factory" / "factory.toml").read_text(encoding="utf-8"))
    return data.get("branches", {}).get("integration", "develop")


def open_release(root: Path, cycle: str = CYCLE, *, accepted=(), packet: str = "# Release\n", **kw) -> dict:
    """A ``release`` decision with the integration branch's ``ref`` and the
    whole commit id that ref names as its digest (plan records-locks 2).
    ``packet`` and further keyword arguments pass through to
    ``decision_open`` — the one home of the opening, so the refusal tests
    (over-cap packets, unsafe subjects and cycles) exercise it too."""
    from vsdd.state import decisions, digests

    ref = f"refs/heads/{integration_branch(root)}"
    commit = digests.release_digest(root, ref)
    return decisions.decision_open(
        root,
        cycle=cycle,
        kind="release",
        packet=packet,
        ref=ref,
        digest=commit,
        accepted=accepted,
        **kw,
    )


def second_clone(root: Path, name: str = "clone-two") -> Path:
    """A second clone of the project's repository — ``develop`` and the state
    branch, its ``origin`` the project. A push from it is another machine's."""
    target = Path(root).parent / name
    subprocess.run(
        ["git", "clone", "-q", "--no-local", str(root), str(target)],
        check=True,
        capture_output=True,
        env=git_env(),
    )
    return target
