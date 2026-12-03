"""The local sshd (plan team-harness 7, ``ts``; 5.1's absent row; 5.3's
own-files and stop proofs)."""

from __future__ import annotations

import os
from pathlib import Path

import socket
import subprocess

import pytest

from tests.team.harness import HarnessError, loopback_bindable, make_team


def _bindable() -> bool:
    return loopback_bindable()


def _skipping(issue: str) -> str:
    return f"a loopback listener is not available on this sandbox: {issue}"


def test_ts_unknown_key(tmp_path: Path):
    """Row 9, T5: a fetch over ssh to an unknown host key exits 128 at once
    and leaves no client; the asker's pid was recorded by the wrapper, and
    the wait for the client to be gone is bounded, not one read at the
    moment git exits (WR-team-harness-14)."""
    if not _bindable():
        pytest.skip(_skipping("the bind fails"))
    team = make_team(tmp_path)
    try:
        sshd = team.sshd()
        url = sshd.address(team.bare)
        child = subprocess.Popen(
            ["git", "ls-remote", url],
            cwd=str(team.b.root), env=team.b.env(),
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        # while it runs, the ssh wrapper has recorded the client's pid
        out, err = child.communicate(timeout=20)
        code = child.returncode
        err = err.decode("utf-8", "replace")
        assert code == 128, (code, err[:200])
        # the refusal is the unknown host key, T5's own failure (T5: exit
        # 128 in 0.1 s, "Host key verification failed.")
        assert "Host key verification failed" in err, err[:200]
        # the asker was recorded by the wrapper: a pid marker is on the disk
        assert any(sshd.pids.iterdir()), "no pid record was written at all"
        # the client is gone now: the asker was one of ours, and the wait
        # for it is bounded (a poll, not a single read)
        sshd.clients_gone(bound=20.0)
    finally:
        team.close()


def test_ts_own_files(tmp_path: Path):
    """5.3: the ssh options stand first, so the person's ``~/.ssh`` is never
    read: a stand-in ssh sees the harness's own argv."""
    team = make_team(tmp_path)
    try:
        stubs = tmp_path / "stubs"
        stubs.mkdir()
        recorder = stubs / "recording-ssh"
        recorder.write_text(
            "#!/bin/sh\nprintf '%s\\n' \"$@\"\n", encoding="utf-8"
        )
        recorder.chmod(0o755)
        known = tmp_path / "known_hosts"
        known.touch()
        done = subprocess.run(
            ["ssh", "-o", "BatchMode=yes", "server.example.test", "echo", "hi"],
            cwd=str(team.a.root),
            env=team.a.env(extra={"TEAM_REAL_SSH": str(recorder),
                                  "TEAM_SSH_KNOWN": str(known)}),
            capture_output=True, text=True, timeout=30,
        )
        lines = done.stdout.splitlines()
        assert lines[0] == "-F", lines
        assert "/dev/null" in lines
        assert f"UserKnownHostsFile={known}" in lines
        assert "GlobalKnownHostsFile=/dev/null" in lines
    finally:
        team.close()


def test_ts_no_login(tmp_path: Path):
    """A login is refused although the client offers a key the daemon's own
    authorized-keys file lists: ``PubkeyAuthentication no`` is the guard no
    credential crosses (WR-team-harness-8). The host key is written into
    the harness's known hosts first, so the connection reaches the
    authentication at all. StrictModes alone would refuse this key under
    /tmp; the break turns it off."""
    if not _bindable():
        pytest.skip(_skipping("the bind fails"))
    team = make_team(tmp_path)
    try:
        sshd = team.sshd()
        # the host key is known: the failure is the login, not the key. A
        # non-standard port names its host "[host]:port" in the known hosts.
        host_key = (sshd.home / "hostkey.pub").read_text(encoding="utf-8").strip()
        with team.known_hosts.open("a", encoding="utf-8") as handle:
            handle.write(f"[127.0.0.1]:{sshd.port} {host_key}\n")
        # a user key of the test's own, listed in the authorized-keys file
        # under the daemon's home
        user_key = team.directory / "userkey"
        generated = subprocess.run(
            ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(user_key)],
            capture_output=True, text=True, timeout=30,
        )
        assert generated.returncode == 0, generated.stderr
        authorized = sshd.home / "authorized_keys"
        authorized.write_text(
            (team.directory / "userkey.pub").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        url = sshd.address(team.bare)
        env = team.b.env()
        env["GIT_SSH_COMMAND"] = f"ssh -i {user_key} -o IdentitiesOnly=yes"
        done = subprocess.run(
            ["git", "ls-remote", url],
            cwd=str(team.b.root), env=env,
            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=20,
        )
        assert done.returncode == 128
        assert "Permission denied" in done.stderr, done.stderr
        sshd.clients_gone(bound=20.0)
    finally:
        team.close()


def test_ts_odd_home(tmp_path: Path):
    """The sshd's configuration quotes its paths: a team directory holding
    a space serves, and its ssh answers (WR-team-harness-13)."""
    if not _bindable():
        pytest.skip(_skipping("the bind fails"))
    team = make_team(tmp_path / "ss hd")
    try:
        sshd = team.sshd()
        assert sshd.alive, "the daemon stands in a path with a space"
        url = sshd.address(team.bare)
        done = subprocess.run(
            ["git", "ls-remote", url],
            cwd=str(team.b.root), env=team.b.env(),
            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=20,
        )
        assert done.returncode == 128, done.stderr
        assert "Host key verification failed" in done.stderr, done.stderr
    finally:
        team.close()


def test_ts_not_started(tmp_path: Path, monkeypatch):
    """A daemon that exits at once is ``sshd_not_started`` with the daemon's
    output, named after a separator — and the wait ends with the process,
    not at the thirty-second bound (WR-team-harness-13)."""
    team = make_team(tmp_path)
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    fake = stubs / "sshd"
    fake.write_text("#!/bin/sh\necho 'the stand-in speaks'; exit 0\n", encoding="utf-8")
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", f"{stubs}{os.pathsep}{os.environ.get('PATH', '')}")
    try:
        with pytest.raises(HarnessError) as taken:
            team.sshd()
    finally:
        monkeypatch.undo()
    assert taken.value.code == "sshd_not_started"
    assert "the stand-in speaks" in taken.value.args[0], taken.value.args[0]


def test_ts_once(tmp_path: Path):
    """A second ``sshd()`` while one runs is ``sshd_running``: the first
    daemon is not leaked (WR-team-harness-8)."""
    if not _bindable():
        pytest.skip(_skipping("the bind fails"))
    team = make_team(tmp_path)
    try:
        first = team.sshd()
        with pytest.raises(HarnessError) as taken:
            team.sshd()
        assert taken.value.code == "sshd_running"
        assert first.alive, "the first daemon keeps running"
    finally:
        team.close()


def test_ts_ssh_wrapper_record(tmp_path: Path):
    """The ssh wrapper exits 97, the program not run, when the pid record
    cannot be written (3.3, WR-team-harness-8)."""
    team = make_team(tmp_path)
    try:
        stubs = tmp_path / "stubs"
        stubs.mkdir()
        recorder = stubs / "recording-ssh"
        recorder.write_text("#!/bin/sh\necho the-ssh-ran\n", encoding="utf-8")
        recorder.chmod(0o755)
        blocker = tmp_path / "blocker"
        blocker.write_text("a regular file", encoding="utf-8")
        done = subprocess.run(
            ["ssh", "-o", "BatchMode=yes", "server.example.test", "echo", "hi"],
            cwd=str(team.a.root),
            env=team.a.env(extra={"TEAM_REAL_SSH": str(recorder),
                                  "TEAM_SSH_PIDS": str(blocker / "pids")}),
            capture_output=True, text=True, timeout=30,
        )
        assert done.returncode == 97, (done.returncode, done.stdout, done.stderr)
        assert "team-harness:" in done.stderr
        assert done.stdout.strip() == "", "the real ssh did not run"
    finally:
        team.close()


def test_ts_absent(tmp_path: Path, monkeypatch):
    """5.1: no sshd program is ``no_sshd``, naming the program and the
    install line."""
    team = make_team(tmp_path)
    import tests.team.sshd as sshd_module

    monkeypatch.setattr(sshd_module.shutil, "which", lambda name, path=None: None)
    monkeypatch.setattr(sshd_module.Path, "exists", lambda self: False)
    try:
        with pytest.raises(HarnessError) as taken:
            team.sshd()
        assert taken.value.code == "no_sshd"
        assert "openssh-server" in taken.value.args[0]
        assert "apt-get install" in taken.value.args[0]
    finally:
        team.close()


def test_ts_stop(tmp_path: Path):
    """``stop`` ends its own process; the port is closed afterwards."""
    if not _bindable():
        pytest.skip(_skipping("the bind fails"))
    import time

    team = make_team(tmp_path)
    sshd = team.sshd()
    port = sshd.port
    with socket.socket() as sock:
        assert sock.connect_ex(("127.0.0.1", port)) == 0, "listening before stop"
    sshd.stop()
    team._sshd = None
    # the close is checked with a bound: the kernel retires the socket as
    # the daemon exits (a bounded wait, never a sleep)
    end = time.monotonic() + 5.0
    while time.monotonic() < end:
        with socket.socket() as sock:
            if sock.connect_ex(("127.0.0.1", port)) != 0:
                break
        time.sleep(0.05)
    else:
        raise AssertionError("the port is still open after stop")
