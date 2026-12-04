"""A local sshd (plan team-harness 3.5, fact T5): on the loopback, with a
new host key under the team directory, and no way to log in — the fetch
over ssh must fail at once and leave no client (scenario 16, T5)."""

from __future__ import annotations

import getpass
import shutil
import socket
import subprocess
import time
from pathlib import Path

from .harness import HarnessError, pid_live

_PORTS_TRIED = 10
_POLL = 0.05


class Sshd:
    """One sshd of the team's own; ``stop`` ends its own process only."""

    def __init__(self, home: Path, pids: Path):
        home = Path(home)
        home.mkdir(parents=True, exist_ok=True)
        self.home = home
        self.pids = Path(pids)
        program = shutil.which("sshd") or "/usr/sbin/sshd"
        if not Path(program).exists():
            raise HarnessError(
                "no_sshd",
                f"{program} is not on this machine; install the OpenSSH server "
                "(apt-get install openssh-server)",
            )
        keygen = shutil.which("ssh-keygen")
        if not keygen:
            raise HarnessError("no_sshd", "ssh-keygen is not on the path")
        self.program = program
        host_key = home / "hostkey"
        done = subprocess.run(
            [keygen, "-q", "-t", "ed25519", "-N", "", "-f", str(host_key)],
            capture_output=True, text=True,
        )
        if done.returncode != 0:
            raise HarnessError("no_sshd", done.stderr.strip())
        self.port = _free_port()
        config = home / "sshd_config"
        pid_file = home / "sshd.pid"
        config.write_text(
            "\n".join(
                [
                    f"Port {self.port}",
                    "ListenAddress 127.0.0.1",
                    f'HostKey "{host_key}"',
                    "PasswordAuthentication no",
                    "PubkeyAuthentication no",
                    "AuthorizedKeysFile none",
                    "Subsystem sftp internal-sftp",
                    f'PidFile "{pid_file}"',
                    "LogLevel VERBOSE",
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        output = home / "sshd.output"
        self._output = open(output, "ab")  # noqa: SIM115 - closed on stop
        self._proc = subprocess.Popen(
            [program, "-D", "-e", "-f", str(config)],
            stdout=self._output,
            stderr=subprocess.STDOUT,
        )
        if not _listening(self.port, 30.0, output, self._proc):
            self.stop()
            text = output.read_text(encoding="utf-8", errors="replace") if output.exists() else ""
            hint = ""
            if "Permission denied" in text or "bind" in text.lower():
                hint = "; run the suite outside the sandbox"
            raise HarnessError(
                "sshd_not_started",
                f"nothing listened on 127.0.0.1:{self.port} in 30 s\n{text}{hint}",
            )

    @property
    def alive(self) -> bool:
        return self._proc.poll() is None

    def address(self, repo) -> str:
        """The ssh address of ``repo`` on this sshd."""
        return f"ssh://{getpass.getuser()}@127.0.0.1:{self.port}{Path(repo).resolve()}"

    def clients(self) -> "list[int]":
        """The live client pids the ssh wrapper recorded — live by the
        harness's one reader: in the hosted container's PID 1, which reaps
        no orphan, a departed client stays a zombie and the plain probe
        would read it as a client still running."""
        if not self.pids.is_dir():
            return []
        live = []
        for marker in sorted(self.pids.iterdir()):
            try:
                pid = int(marker.name)
            except ValueError:
                continue
            if not pid_live(pid):
                continue
            live.append(pid)
        return live

    def clients_gone(self, bound: float = 20.0):
        """Wait, within ``bound`` seconds, for no live client — a bounded
        wait for the event, never one read at the moment git exits (the
        ssh child may still be exiting); else ``clients_left`` naming the
        pids still alive."""
        end = time.monotonic() + bound
        live = self.clients()
        while live and time.monotonic() < end:
            time.sleep(_POLL)
            live = self.clients()
        if live:
            raise HarnessError("clients_left", f"client pids still live: {live}")

    def stop(self):
        """End the sshd this object started, never a pid from a file (5.3)."""
        if self._proc.poll() is None:
            self._proc.terminate()
            try:
                self._proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self._proc.kill()
                self._proc.wait(timeout=10)
        self._output.close()


def _free_port() -> int:
    import random

    for attempt in range(_PORTS_TRIED):
        port = random.randrange(20000, 40000)
        with socket.socket() as sock:
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    raise HarnessError("sshd_not_started", "no free port; run the suite outside the sandbox")


def _listening(port: int, bound: float, output: Path, proc: subprocess.Popen) -> bool:
    """Whether the daemon came to listen within ``bound`` seconds — and the
    wait ends as soon as the daemon itself has exited (a daemon that dies
    at once is not waited out)."""
    end = time.monotonic() + bound
    while time.monotonic() < end:
        if proc.poll() is not None:
            return False
        if output.exists():
            text = output.read_text(encoding="utf-8", errors="replace")
            if "Cannot bind" in text or "Address already in use" in text:
                return False
        with socket.socket() as sock:
            sock.settimeout(1.0)
            if sock.connect_ex(("127.0.0.1", port)) == 0:
                return True
        time.sleep(0.1)
    return False
