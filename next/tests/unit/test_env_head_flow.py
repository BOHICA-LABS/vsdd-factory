"""``env start --head`` at handler and dispatcher level (round fix-env-head).

The base is ``test_env.py``'s timing (``SETTLE_SECONDS`` 0.3, ``READY_SECONDS``
0, no ``probe_tool``) over a real repository of ``_repo.make_project``
(a space and an ``e-acute`` in its path), whose product is that file's
``sleep``: no server, no network. ``seen`` wraps ``env._launch_locked``: the
integration tree's head, the ``head`` argument, and whether a new descriptor
on ``deliver.lock`` gets the flock while the launch runs. A refusal test
first shows the call accepted.
"""

from __future__ import annotations

import errno
import fcntl
import io
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from tests.unit import _repo
from tests.unit.test_env import RUN
from vsdd.cli import dispatch
from vsdd.gates import env, gate_wave
from vsdd.gates.jobs import _group_alive, _lock_held, job_key, root_of, stop_products
from vsdd.gates.env import start
from vsdd.state.worktrees import set_integration

#: A process that takes the flock on the file it is given and holds it for
#: the second argument's seconds.
HOLDER = (
    "import fcntl, os, sys, time;"
    "fd = os.open(sys.argv[1], os.O_RDWR | os.O_CREAT, 0o644);"
    "fcntl.flock(fd, fcntl.LOCK_EX); time.sleep(float(sys.argv[2]))"
)


def _git(root, *args: str) -> None:
    done = subprocess.run(["git", *args], cwd=root, check=False, capture_output=True, text=True)
    if done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} in {root} failed: {done.stderr.strip()}")


def commit_file(root: Path, name: str, text: str) -> str:
    """One commit on the checked-out branch; its head."""
    path = Path(root) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", f"add {name}")
    return env._head(root)


def repository(base: Path, *, remote: bool = False) -> tuple[Path, str, str]:
    """A scratch repository with ``RUN``'s sleep, one commit per H1 and H2.

    The path carries a space and an ``e-acute``, as the plan of the round
    fixes it.
    """
    root = _repo.make_project(base / "répertoire locale", remote=remote)
    _repo.set_keys(root, "commands", run=RUN)
    h1 = env._head(root)
    h2 = commit_file(root, "docs/second.txt", "second\n")
    return root, h1, h2


def record_for(root: Path, subject: str) -> dict:
    key = job_key("env", subject, "")
    path = root_of(root) / ".factory" / "local" / "jobs" / f"{key}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _probe_flock(path: Path) -> bool:
    """Whether a new descriptor at ``path`` is denied the flock right now.

    ``True`` is the lock is held by somebody - the home, while a launch is
    inside its ``with``; ``False`` when the lock is free.
    """
    if not path.exists():
        return False
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return True
        fcntl.flock(fd, fcntl.LOCK_UN)
        return False
    finally:
        os.close(fd)


def _start(root: Path, subject: str, head: str | None, tmp: Path) -> tuple[int, dict]:
    """One ``env start`` through the dispatcher, as the shell would run it."""
    argv = ["-C", str(root), "env", "start", "--subject", subject, "--json"]
    if head is not None:
        argv += ["--head", head]
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(argv, stdout=out, stderr=err, stdin_tty=True, environ={"HOME": str(tmp)})
    payload = json.loads(out.getvalue()) if out.getvalue().strip() else {}
    return code, payload


@pytest.fixture
def patches(monkeypatch):
    """The timing of ``test_env.py``: the readiness look is off, the settle
    watch short."""
    monkeypatch.setattr(env, "SETTLE_SECONDS", 0.3)
    monkeypatch.setattr(env, "READY_SECONDS", 0.0)
    monkeypatch.setattr(env, "probe_tool", lambda: None)


@pytest.fixture
def finish():
    """Roots whose products are stopped at the test's end."""
    roots: list[Path] = []
    yield roots
    for root in roots:
        stop_products(root, grace=1.5)


@pytest.fixture
def seen(monkeypatch):
    """``env._launch_locked`` wrapped: ``(tree head, head, lock held)`` per call."""
    calls = []
    original = env._launch_locked

    def spy(root, key, subject, caller, tree, head, lock_fd):
        held = _probe_flock(Path(root) / ".factory" / "local" / "deliver.lock")
        calls.append((env._head(tree), head, held))
        return original(root, key, subject, caller, tree, head, lock_fd)

    monkeypatch.setattr(env, "_launch_locked", spy)
    return calls


@pytest.fixture
def home_calls(monkeypatch):
    """The calls the home ``gatelib.integration_under_lock`` received."""
    from vsdd.gates import gatelib

    calls = []
    original = gatelib.integration_under_lock

    def spy(root, head, *, wait):
        calls.append(head)
        return original(root, head, wait=wait)

    monkeypatch.setattr(gatelib, "integration_under_lock", spy)
    return calls


def _spawn_holder(deliver: Path, seconds: float) -> subprocess.Popen:
    deliver.parent.mkdir(parents=True, exist_ok=True)
    holder = subprocess.Popen(  # noqa: S603 - a test's own holder
        [sys.executable, "-c", HOLDER, str(deliver), str(seconds)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    deadline = time.monotonic() + 5.0
    while not _lock_held(deliver):
        if time.monotonic() > deadline:
            raise AssertionError("the holder never took the flock")
        time.sleep(0.05)
    return holder


# --- row 6: the tree is forced to the head under the lock --------------------


def test_stale_set(tmp_path, patches, finish, seen, home_calls):
    """Row 6 through the dispatcher: IT stands at H1, the start asks for H2 -
    the home forces it and launches while the delivery lock is held."""
    root, h1, h2 = repository(tmp_path)
    finish.append(root)
    set_integration(root, h1)
    code, payload = _start(root, "W-01", h2, tmp_path)
    assert code == 0, payload
    assert payload["ok"] is True
    assert payload["head"] == h2
    assert seen == [(h2, h2, True)]
    record = record_for(root, "W-01")
    assert record["commit"] == h2
    assert record["state"] == "running"
    assert env._head(root / ".worktrees" / "_integration") == h2
    # The home released the delivery lock when the launch had answered.
    assert _probe_flock(root / ".factory" / "local" / "deliver.lock") is False


def test_absent_made(tmp_path, patches, finish, seen, home_calls):
    """Row 6 with IT absent: the home makes it at the head."""
    root, h1, h2 = repository(tmp_path)
    finish.append(root)
    shutil.rmtree(root / ".worktrees" / "_integration", ignore_errors=True)
    code, payload = _start(root, "W-01", h2, tmp_path)
    assert code == 0, payload
    assert seen == [(h2, h2, True)]
    assert (root / ".worktrees" / "_integration" / ".git").exists()
    record = record_for(root, "W-01")
    assert record["commit"] == h2


# --- row 7: the home's refusals ---------------------------------------------


def test_home_refusals(tmp_path, patches, finish, seen, home_calls, monkeypatch):
    """Row 7: a busy delivery lock, a foreign worktree, a plain directory and
    a refusing preparation each refuse by name; nothing is launched."""
    store = None
    # (a) a child holds the delivery lock
    root, h1, h2 = repository(tmp_path / "busy")
    finish.append(root)
    store = root_of(root) / ".factory" / "local" / "jobs"
    deliver = root / ".factory" / "local" / "deliver.lock"
    holder = _spawn_holder(deliver, 30.0)
    try:
        monkeypatch.setattr(gate_wave, "LOCK_WAIT", 0.3)
        code, payload = _start(root, "W-01", h2, tmp_path)
        assert code == 1, payload
        assert "a delivery holds .worktrees/_integration" in payload["error"]
        assert seen == []
        assert not (store / "W-01.json").exists()
        assert not (root / ".worktrees" / "_integration" / "started.txt").exists()
        assert deliver.exists()  # the file is left
    finally:
        holder.terminate()
        holder.wait(timeout=5)
    # (b) a branch in IT with an untracked file: not the tool's worktree
    root, h1, h2 = repository(tmp_path / "stray")
    finish.append(root)
    integration = root / ".worktrees" / "_integration"
    set_integration(root, h1)
    _git(integration, "checkout", "-q", "-b", "stray")
    (integration / "untracked.txt").write_text("x", encoding="utf-8")
    code, payload = _start(root, "W-01", h2, tmp_path)
    assert code == 1, payload
    assert ".worktrees/_integration is not the tool's worktree" in payload["error"]
    assert seen == []
    assert not (root_of(root) / ".factory" / "local" / "jobs" / "W-01.json").exists()
    # (c) a plain directory
    root, h1, h2 = repository(tmp_path / "plain")
    finish.append(root)
    integration = root / ".worktrees" / "_integration"
    shutil.rmtree(integration, ignore_errors=True)
    integration.mkdir(parents=True)
    (integration / "notes.txt").write_text("x", encoding="utf-8")
    code, payload = _start(root, "W-01", h2, tmp_path)
    assert code == 1, payload
    assert ".worktrees/_integration is not the tool's worktree" in payload["error"]
    assert seen == []
    # (d) the preparation itself refused
    root, h1, h2 = repository(tmp_path / "raised")
    finish.append(root)
    from vsdd.state import worktrees as wt

    def refuses(_root, _commit):
        raise wt.WorktreeError("git", "git refused the preparation")

    monkeypatch.setattr(wt, "set_integration", refuses)
    code, payload = _start(root, "W-01", h2, tmp_path)
    assert code == 1, payload
    assert "git refused the preparation" in payload["error"]
    assert seen == []
    assert len(home_calls) == 4  # every case entered the home, once


# --- rows 8 and 9: the running product ---------------------------------------


def test_already_running(tmp_path, patches, finish, seen, home_calls, monkeypatch):
    """A product at another commit is stopped and started at the head; the
    same head answers from the record without the home; a moved tree is
    recognised by the read of that round."""
    root, h1, h2 = repository(tmp_path)
    finish.append(root)
    set_integration(root, h1)
    first, code1 = start(root, "W-01", None)
    assert code1 == 0
    old_pid = first["pid"]
    nonce = record_for(root, "W-01")["nonce"]
    assert record_for(root, "W-01")["commit"] == h1

    stops = []
    original = env.stop_products

    def spy(stop_root, **kwargs):
        stops.append((kwargs.get("subject"), kwargs.get("nonce")))
        return original(stop_root, **kwargs)

    monkeypatch.setattr(env, "stop_products", spy)
    # Row 9: the product is at another commit - stopped by its nonce, then 6.
    second, code2 = start(root, "W-01", None, head=h2)
    assert code2 == 0, second
    new_pid = second["pid"]
    assert new_pid != old_pid
    assert not _group_alive(old_pid)
    assert stops == [("W-01", nonce)]
    assert record_for(root, "W-01")["commit"] == h2
    assert env._head(root / ".worktrees" / "_integration") == h2
    assert seen == [(h1, h1, False), (h2, h2, True)]
    # Row 8: the same head again - answered from the record, the home not
    # entered.
    again, code3 = start(root, "W-01", None, head=h2)
    assert code3 == 0, again
    assert again["pid"] == new_pid
    assert again["head"] == h2
    assert list(again)[-1] == "head"  # the answer's last key, as the plan's row 8 gives it
    assert len(seen) == 2
    assert len(home_calls) == 1  # the relaunch's one; the answer entered none
    # Row 9 again: the tree moved beneath the running product.
    set_integration(root, h1)
    third, code4 = start(root, "W-01", None, head=h2)
    assert code4 == 0, third
    assert not _group_alive(new_pid)
    assert third["pid"] != new_pid
    assert record_for(root, "W-01")["commit"] == h2
    assert env._head(root / ".worktrees" / "_integration") == h2


# --- row 10: a second start waits for the first's settle ---------------------


def test_settle_wait(tmp_path, patches, finish, monkeypatch):
    """Two starts of the subject while the delivery lock is busy: the second
    waits inside its 170 s settle window and answers from the record."""
    root, h1, h2 = repository(tmp_path)
    finish.append(root)
    monkeypatch.setattr(env, "_STARTING_WAIT", 0.4)
    monkeypatch.setattr(gate_wave, "LOCK_WAIT", 6)
    deliver = root / ".factory" / "local" / "deliver.lock"
    holder = _spawn_holder(deliver, 1.5)
    results = []

    def go():
        results.append(start(root, "W-01", None, head=h2))

    try:
        threads = [threading.Thread(target=go) for _ in range(2)]
        threads[0].start()
        time.sleep(0.1)
        threads[1].start()
        for thread in threads:
            thread.join(timeout=30)
        assert all(not thread.is_alive() for thread in threads)
        assert [code for _, code in results] == [0, 0]
        assert {payload["pid"] for payload, _ in results} == {results[0][0]["pid"]}
        assert all(payload["head"] == h2 for payload, _ in results)
    finally:
        holder.terminate()
        holder.wait(timeout=5)


# --- row 5: the head is checked before any lock ------------------------------


def test_head_refusals(tmp_path, patches, finish, seen, home_calls):
    """R9 for a commit this clone does not hold, R10 for a commit off the
    integration and hotfix branches - and the three shapes a start accepts."""
    root, h1, h2 = repository(tmp_path, remote=True)
    finish.append(root)
    # A side branch's commit: neither the integration branch nor a hotfix.
    _git(root, "checkout", "-q", "-b", "side")
    side = commit_file(root, "side.txt", "side\n")
    _git(root, "checkout", "-q", "develop")
    # A hotfix branch cut from H1.
    _git(root, "checkout", "-q", "-b", "hotfix/1.0.1", h1)
    hotfix = commit_file(root, "hotfix.txt", "hotfix\n")
    _git(root, "checkout", "-q", "develop")
    # A commit only under refs/remotes/origin/develop: a second clone commits
    # and pushes, the project fetches.
    bare = root.parent / "remote.git"  # the bare remote, beside the project
    clone = tmp_path / "clone2"
    _git(tmp_path, "clone", "-q", str(bare), str(clone))
    subprocess.run(["git", "config", "user.email", "factory@example.test"], cwd=clone, check=True,
                   capture_output=True)
    subprocess.run(["git", "config", "user.name", "Factory Test"], cwd=clone, check=True,
                   capture_output=True)
    (clone / "pushed.txt").write_text("pushed\n", encoding="utf-8")
    _git(clone, "add", "-A")
    _git(clone, "commit", "-qm", "pushed")
    _git(clone, "push", "-q", "origin", "develop")
    _git(root, "fetch", "origin")
    remote_only = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "origin/develop"],
        check=True, capture_output=True, text=True,
    ).stdout.strip()

    # The call accepted: a passing start comes first.
    payload, code = start(root, "W-01", None, head=h2)
    assert code == 0, payload
    # R9: no such commit here.
    missing = "f" * 40
    payload, code = start(root, "W-01", None, head=missing)
    assert code == 1, payload
    assert payload["error"] == f"--head {missing} is not a commit of this repository"
    assert seen == [(h2, h2, True)]  # no launch since the accepted start
    # R10: on the history of neither the integration nor a hotfix branch.
    payload, code = start(root, "W-01", None, head=side)
    assert code == 1, payload
    assert payload["error"] == (
        f"--head {side} is on the history of neither the integration branch "
        "develop nor a hotfix branch: run the gate again and start at the "
        "commit it answers"
    )
    assert seen == [(h2, h2, True)]
    # Passing: the hotfix branch's commit.
    payload, code = start(root, "W-01", None, head=hotfix)
    assert code == 0, payload
    assert payload["head"] == hotfix
    # Passing: a commit only the remote-tracking ref holds.
    payload, code = start(root, "W-01", None, head=remote_only)
    assert code == 0, payload
    assert record_for(root, "W-01")["commit"] == remote_only


# --- the branches no test reached: no configuration, a rising error, a
# --- git look that cannot be run


def test_config_none_skips_branch_check(tmp_path, patches, finish):
    """R10 is asked only of a configuration the clone can read: with
    ``factory.toml`` unparseable a start with ``--head`` on a side branch's
    commit is not refused R10 - it goes on and refuses on the empty run
    command instead."""
    root, h1, h2 = repository(tmp_path)
    finish.append(root)
    _git(root, "checkout", "-q", "-b", "side")
    side = commit_file(root, "side.txt", "side\n")
    _git(root, "checkout", "-q", "develop")
    (root / ".factory" / "factory.toml").write_text("= not toml [[", encoding="utf-8")
    code, payload = _start(root, "W-01", side, tmp_path)
    assert code == 1, payload
    assert payload["error"] == "commands.run is empty: set it in factory.toml"
    assert not (root_of(root) / ".factory" / "local" / "jobs" / "W-01.json").exists()


def test_worktree_error_refused(tmp_path, patches, finish, seen, monkeypatch):
    """A ``WorktreeError`` out of the home's listing is the refusal answer,
    not a crash: exit 1 with the error's text, nothing launched, no record."""
    root, h1, h2 = repository(tmp_path)
    finish.append(root)
    from vsdd.state.worktrees import WorktreeError

    def refuses(_root):
        raise WorktreeError("git", "listing refused")

    monkeypatch.setattr(gate_wave, "integration_is_ours", refuses)
    code, payload = _start(root, "W-01", h2, tmp_path)
    assert code == 1, payload
    assert "listing refused" in payload["error"]
    assert seen == []
    assert not (root_of(root) / ".factory" / "local" / "jobs" / "W-01.json").exists()


def test_git_timeouts_refused(tmp_path, patches, finish, monkeypatch):
    """A git look that cannot be run is each refusal of ``_head_refused``: a
    ``cat-file`` timeout is R9, a ``for-each-ref`` timeout is R10."""
    root, h1, h2 = repository(tmp_path)
    finish.append(root)
    original = env.subprocess.run

    def slow_cat_file(argv, *args, **kwargs):
        if "cat-file" in argv:
            raise subprocess.TimeoutExpired(argv, 10)
        return original(argv, *args, **kwargs)

    monkeypatch.setattr(env.subprocess, "run", slow_cat_file)
    payload, code = start(root, "W-01", None, head=h2)
    assert code == 1, payload
    assert payload["error"] == f"--head {h2} is not a commit of this repository"

    def slow_each_ref(argv, *args, **kwargs):
        if "for-each-ref" in argv:
            raise subprocess.TimeoutExpired(argv, 10)
        return original(argv, *args, **kwargs)

    monkeypatch.setattr(env.subprocess, "run", slow_each_ref)
    payload, code = start(root, "W-01", None, head=h2)
    assert code == 1, payload
    assert payload["error"] == (
        f"--head {h2} is on the history of neither the integration branch "
        "develop nor a hotfix branch: run the gate again and start at the "
        "commit it answers"
    )


def test_two_starts_claim_distinct_ports_under_a_delayed_claim_write(
    tmp_path, patches, finish, monkeypatch
):
    """The scan for a free port and the record that claims it are one critical
    section (fix-env-head-C1-6): with the claim write delayed, two starts at
    once still answer two distinct ports, because ``ports.lock`` is held from
    the scan until the starting record naming the port is on disk. The break
    - the lock released before the write - has the second start rescan in the
    window and claim the same port. The starts are without a ``head`` and so
    run ``_launch_locked`` directly, no home between them: a start with a
    head enters the home, whose delivery lock serializes the launches and
    hides the window."""
    root = repository(tmp_path)[0]
    finish.append(root)
    (root / ".worktrees" / "_integration").mkdir(parents=True, exist_ok=True)
    real_write_record = env._write_record

    def slow_write_record(store, key, record):
        if record.get("state") == "starting" and record.get("pid") is None:
            time.sleep(0.3)
        real_write_record(store, key, record)

    monkeypatch.setattr(env, "_write_record", slow_write_record)
    outcomes: list[int] = []
    failures: list[str] = []

    def boot(name: str) -> None:
        try:
            output, code = start(root, name, None)
            assert code == 0, f"{name}: {output}"
            outcomes.append(output["port"])
        except Exception as exc:  # pragma: no cover - reported through the assert
            failures.append(str(exc))

    threads = [threading.Thread(target=boot, args=(name,)) for name in ("demo-1", "demo-2")]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert failures == [], failures
    assert len(outcomes) == 2
    assert len(set(outcomes)) == 2, f"two starts shared a port: {sorted(outcomes)}"


# --- every way out of the section releases ports.lock (fix-env-head-r2-C1-1);
# --- the keeper's collected pair holds the table's guards, so these stand
# --- beside their twins in test_env_head_ports.py


def test_a_failed_claim_write_releases_ports_lock(tmp_path, patches, finish, monkeypatch):
    """A claim write that raises leaves ``ports.lock`` free and the port intact.

    The first start's claim write raises ``OSError`` (ENOSPC): the start
    raises, and the descriptor under ``ports.lock`` must be closed on the
    way out, so the lock is free and a second start of the same process
    answers exit 0 on the first port. The break - the claim's close taken
    out of its ``finally`` - leaves the flock held for the rest of the
    process.
    """
    root = repository(tmp_path)[0]
    finish.append(root)
    (root / ".worktrees" / "_integration").mkdir(parents=True, exist_ok=True)
    real_write_record = env._write_record
    raised: list = []

    def failing_write_record(store, key, record):
        if record.get("state") == "starting" and record.get("pid") is None and not raised:
            raised.append(key)
            raise OSError(errno.ENOSPC, "No space left on device")
        real_write_record(store, key, record)

    monkeypatch.setattr(env, "_write_record", failing_write_record)
    with pytest.raises(OSError):
        start(root, "demo-1", None)
    store = root_of(root) / ".factory" / "local" / "jobs"
    assert raised == [job_key("env", "demo-1", "")], "the claim write never raised"
    assert not _lock_held(store / "ports.lock"), (
        "ports.lock stayed held after the failed claim write"
    )
    output, code = start(root, "demo-2", None)
    assert code == 0, output
    assert output["port"] == 28100, "the first port was lost with the lock"


def test_the_no_port_refusal_releases_ports_lock(tmp_path, patches, finish, monkeypatch):
    """After the 'no port is free' refusal ``ports.lock`` is not held."""
    root = repository(tmp_path)[0]
    finish.append(root)
    (root / ".worktrees" / "_integration").mkdir(parents=True, exist_ok=True)
    store = root_of(root) / ".factory" / "local" / "jobs"
    monkeypatch.setattr(env, "_pick_port", lambda *args, **kwargs: None)
    output, code = start(root, "demo-1", None)
    assert code == 1, output
    assert "no port is free in 28100-28199" in output["error"]
    assert not _lock_held(store / "ports.lock"), (
        "ports.lock stayed held after the no-port refusal"
    )


def test_the_record_size_refusal_releases_ports_lock(tmp_path, patches, finish, monkeypatch):
    """After the record-size refusal ``ports.lock`` is not held."""
    from vsdd.gates.jobs import RECORD_CAP

    root = repository(tmp_path)[0]
    finish.append(root)
    _repo.set_keys(root, "commands", run=f"true {'#' * (RECORD_CAP + 500)}; sleep 30")
    (root / ".worktrees" / "_integration").mkdir(parents=True, exist_ok=True)
    store = root_of(root) / ".factory" / "local" / "jobs"
    output, code = start(root, "demo-1", None)
    assert code == 1, output
    assert str(RECORD_CAP) in output["error"]
    assert not _lock_held(store / "ports.lock"), (
        "ports.lock stayed held after the record-size refusal"
    )
