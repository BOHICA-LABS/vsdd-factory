"""The round fix-gate-release, GR-5: the wave gate and the release gate on
the shared home (:func:`vsdd.gates.gatelib.integration_under_lock`), every
answer equal, word for word, to what the gates answered at the round's base
(f51e27f1, recorded with a probe against a clone of it)."""

from __future__ import annotations

import subprocess
import time
from pathlib import Path

import pytest

from tests.unit import release_project as rp
from tests.unit import wave_project
from vsdd.gates import gate_release, gate_wave, gatelib

KEYS = {"build": "true", "lint": "true"}

PLAIN = (
    ".worktrees/_integration is not the tool's worktree (a directory that is "
    "not a worktree; a person moves it out of .worktrees/ and runs the gate again)"
)
BRANCH = (
    ".worktrees/_integration is not the tool's worktree (a worktree on branch "
    "refs/heads/someone-elses; a person removes it (git worktree remove --force "
    ".worktrees/_integration) and runs the gate again)"
)
UNREGISTERED = (
    ".worktrees/_integration is not the tool's worktree (a directory that is "
    "not a registered worktree of this repository; a person moves it out of "
    ".worktrees/ and runs the gate again)"
)
GIT_DEAF = (
    ".worktrees/_integration is not the tool's worktree (git cannot list the "
    "worktrees (git is not available))"
)


def _put_shape(root: Path, shape: str) -> None:
    """The integration path put into the shape named (the round base's probe)."""
    import shutil

    integration = root / ".worktrees" / "_integration"
    integration.parent.mkdir(parents=True, exist_ok=True)
    if integration.exists():  # a delivered sample prepares the tool's own
        subprocess.run(["git", "worktree", "remove", "--force", str(integration)],
                       cwd=root, capture_output=True, text=True)
        shutil.rmtree(integration, ignore_errors=True)
    if shape == "plain directory":
        integration.mkdir()
        (integration / "somebody.file").write_text("not mine\n", encoding="utf-8")
    elif shape == "worktree on a branch":
        done = subprocess.run(
            ["git", "worktree", "add", str(integration), "-b", "someone-elses"],
            cwd=root, capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
    elif shape == "unregistered .git file":
        integration.mkdir()
        (integration / ".git").write_text("gitdir: nowhere\n", encoding="utf-8")


def _work(gate: str, tmp_path: Path, shape: str) -> dict:
    """One gate's answer on one shape of the proof's refusal, in a fresh
    sample project."""
    from vsdd.config import load
    from vsdd.gates.jobs import JobContext
    from vsdd.state import store

    project = tmp_path / f"proj-{gate}"
    if gate == "wave":
        ns = wave_project.make(project, [], name="probe-wave")
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ns.root,
                              capture_output=True, text=True).stdout.strip()
        args = dict(wave=ns.wave, cycle=ns.cycle, run=ns.run, head=head,
                    base=head, branch="", moved=[])
        work = gate_wave.work
    else:
        ns = rp.make(project, stories=None, commands=dict(KEYS))
        args = dict(cycle=ns.cycle, run=ns.run, head=ns.head, base=ns.base,
                    only="")
        work = gate_release.work
    if shape == "git unable to list":
        _put_shape(Path(ns.root), "unregistered .git file")
    elif shape != "absent":
        _put_shape(Path(ns.root), shape)
    key = "wave0000testing00"
    log = Path(ns.root) / ".factory" / "local" / "jobs" / f"{key}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.touch()
    ctx = JobContext(
        root=Path(ns.root), key=key, args=args,
        config=load(Path(ns.root) / ".factory" / "factory.toml"),
        log=log, deadline=time.monotonic() + 3600.0,
        guard={"pgid": None}, limit_seconds=3600,
    )
    original = store.git
    if shape == "git unable to list":
        def deaf(*a, **k):
            raise store.StoreRefused("refused", "git is not available")

        store.git = deaf
    try:
        return work(ctx)
    finally:
        store.git = original


@pytest.mark.parametrize(
    "gate,shape,line",
    [(gate, shape, line)
     for gate in ("wave", "release")
     for shape, line in (
         ("plain directory", PLAIN),
         ("worktree on a branch", BRANCH),
         ("unregistered .git file", UNREGISTERED),
         ("git unable to list", GIT_DEAF),
     )],
)
def test_refusal_word_for_word_against_the_base(gate, shape, line, tmp_path):
    """GR-5: each shape of the proof's refusal, run through the gate's own
    ``work``, is answered with the words the gate answered at the base."""
    output = _work(gate, tmp_path, shape)
    assert output["ok"] is False
    assert output["failures"] == [line], (gate, shape)


@pytest.mark.parametrize("gate", ("wave", "release"))
def test_absent_prepared_and_measured(gate, tmp_path):
    """GR-5: on a project of ours the shared home prepares the tree and the
    gate measures — the same passing answer the base gave."""
    output = _work(gate, tmp_path, "absent")
    assert output["ok"] is True, output["failures"]
    assert output["passed"] is True, output["failures"]


def test_prepare_runs_between_the_proof_and_the_forcing(tmp_path, monkeypatch):
    """GR-5's one keyword: ``prepare`` runs after the proof and before
    ``set_integration``, still under the lock."""
    from vsdd.state import worktrees as ws

    ns = wave_project.make(tmp_path, [], name="probe-wave")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ns.root,
                          capture_output=True, text=True).stdout.strip()
    order: list = []
    real_set = ws.set_integration

    def recorded_set(root, at):
        order.append("set_integration")
        return real_set(root, at)

    monkeypatch.setattr(ws, "set_integration", recorded_set)
    with gatelib.integration_under_lock(
        ns.root, head, wait=5.0,
        prepare=lambda: order.append("prepare"),
    ) as (tree, refused):
        assert refused == ""
        assert tree == ws.integration_path(ns.root)
    assert order == ["prepare", "set_integration"], "the step holds its place"


def test_prepare_default_leaves_the_sweeps_sequence(tmp_path):
    """Without ``prepare`` nothing runs between the proof and the forcing."""
    ns = wave_project.make(tmp_path, [], name="probe-wave")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ns.root,
                          capture_output=True, text=True).stdout.strip()
    with gatelib.integration_under_lock(ns.root, head, wait=5.0) as (tree, refused):
        assert refused == ""
    assert (Path(tree) / ".git").exists()


def test_report_placeholder_points_at_the_shared_home():
    """GR-5: the placeholder has one home (``gatelib``), and the wave-checks
    modules point at it — no second definition stands beside it."""
    from vsdd.gates.checks import mutation, reports

    assert mutation.PLACEHOLDER is gatelib.REPORT_PLACEHOLDER
    assert reports.PLACEHOLDER is gatelib.REPORT_PLACEHOLDER
    assert gatelib.REPORT_PLACEHOLDER == "{report}"


def test_sources_name_the_shared_home():
    """The move: both gates' workers are on the shared home; the gates name
    no delivery lock, proof or forcing of their own any more, no local stand
    for the proof is left behind, and the wave-checks module's surface names
    each public once (fix-gate-release-C1-2)."""
    root = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py" / "vsdd"
    for name in ("gate_wave.py", "gate_release.py"):
        text = (root / "gates" / name).read_text(encoding="utf-8")
        assert "integration_under_lock" in text, name
        assert "locked(ctx.root, LOCK" not in text, name
        assert "set_integration(" not in text, name
        assert "own, what = integration_is_ours(root)" not in text, name
    release_text = (root / "gates" / "gate_release.py").read_text(encoding="utf-8")
    assert "_integration_is_ours" not in release_text, "the dead stand-in is gone"

    from vsdd.gates.checks import mutation

    assert len(mutation.__all__) == len(set(mutation.__all__)), "no duplicate entry"
