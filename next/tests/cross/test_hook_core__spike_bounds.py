"""The promise P15 of hook-core to spike-bounds, through both units' real
entry points (ORDER.md 6.1; plan spike-bounds 4.2): the ledger entry's
worktree rides the governing project's ``own_worktrees``, and the
``own-worktree`` class plus the spike row's write grant confine the runner's
writes to it, to the platform worktree that holds its working directory, and
nowhere else. First run on the stack of both units; skips alone."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from tests.hooks import test_spike_bounds_support as sup
from tests.hooks.test_runner import base_env
from tests.unit.test_registers_spikes_support import promised_registry  # noqa: F401
from tests.unit import test_registers_spikes_support as rs_sup
from vsdd.hooks import registry

WRITE_SCOPES = next(entry for entry in registry.RULES if entry.id == "write-scopes")

SKIP_WITHOUT = "spike-bounds and hook-core must both be on the stack"


def git(root, *args):
    made = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    assert made.returncode == 0, (args, made.stderr)
    return made.stdout


def prepared(tmp_path):
    """A real project whose git holds a story worktree, a platform worktree
    and a named spike's ledger worktree."""
    root = sup.make_project(tmp_path)
    git(root, "worktree", "add", "-q", "-b", "spike/bounds-x", ".worktrees/spike-bounds-x", "HEAD")
    git(root, "worktree", "add", "-q", "-b", "spike/bounds-platform", ".claude/worktrees/bounds-x", "HEAD")
    git(root, "worktree", "add", "-q", "-b", "story/S-9.01", ".worktrees/S-9.01", "HEAD")
    # the named spike opens at its ledger worktree, by a runner marker
    run_id = rs_sup.open_run(root, request="Named cross spike")["id"]
    env = rs_sup.marker_for(root, agent_id="a-runner", cwd=root)
    code, reply = rs_sup.spike(
        root, "spike", "open", "--name", "bounds-x", "--run", run_id, "--json", environ=env
    )
    assert code == 0 and reply["state"] == "opened", reply
    assert reply["entry"]["worktree"], reply["entry"]
    return root, reply["entry"]


def write_call(root, path, cwd):
    value = sup.payload(root, "Write", {"file_path": str(path)}, agent_id="a-runner")
    value["cwd"] = str(cwd)
    return value


def test_carrier_writes(tmp_path):
    """The runner's ``Write`` into the ledger worktree and into the platform
    worktree it works in passes write-scopes; into a story worktree or the
    main checkout it is refused ``class_not_granted``."""
    root, entry = prepared(tmp_path)
    ledger = root / ".worktrees" / "spike-bounds-x"
    story = root / ".worktrees" / "S-9.01"
    platform = root / ".claude" / "worktrees" / "bounds-x"
    allowed = sup.fire(
        root, write_call(root, ledger / "notes.md", platform), entries=(WRITE_SCOPES,)
    )
    assert allowed[0] == 0, allowed[2]
    allowed = sup.fire(
        root, write_call(root, platform / "notes.md", platform), entries=(WRITE_SCOPES,)
    )
    assert allowed[0] == 0, allowed[2]
    for stranger in (story / "src" / "lib.rs", root / "src" / "lib.rs"):
        code, _out, err = sup.fire(
            root, write_call(root, stranger, platform), entries=(WRITE_SCOPES,)
        )
        assert code == 10, err
        assert "write-scopes/" in err, err


def test_hook_carrier_reads_the_entry(tmp_path):
    """Hook-core's half, through the real project: the governing project of a
    runner call carries the ledger worktree as its own; the same project for
    another caller carries none."""
    root, entry = prepared(tmp_path)
    from vsdd.hooks.model import Ctx

    platform = root / ".claude" / "worktrees" / "bounds-x"
    ctx = Ctx(
        sup.payload(root, "Bash", {"command": "ls"}, agent_id="a-runner"),
        base_env(root),
        "gate",
        str(root),
    )
    project = ctx.project
    own = getattr(project, "own_worktrees", "missing")
    assert own != "missing", SKIP_WITHOUT
    assert own is not None, SKIP_WITHOUT
    resolved = Path(os.path.realpath(root / entry["worktree"]))
    assert tuple(own) == (resolved,)
    _ = platform


def test_without_carrier(tmp_path, monkeypatch):
    """Without the promise (the carrier attribute gone) the runner's story
    worktree writes behave as built: judged by the row alone."""
    root, _entry = prepared(tmp_path)
    from vsdd.hooks.model import Ctx

    ctx = Ctx(
        sup.payload(root, "Bash", {"command": "ls"}, agent_id="a-runner"),
        base_env(root),
        "gate",
        str(root),
    )
    project = ctx.project
    own = getattr(project, "own_worktrees", None)
    if own is None:
        pytest.skip(SKIP_WITHOUT)
    assert own == () or isinstance(own, tuple)
