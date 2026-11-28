"""Shared machinery for the preview tests (plan preview.md 2, "Test support").

The helper builds, under ``tmp_path``, a project directory, a ``TMPDIR``, a
``HOME``, the plugin data directory, and a ``bin/`` whose stand-in ``npm``
logs its arguments and directory and behaves as ``FAKE_NPM`` asks (``ok``,
``fail``, ``hang`` or ``partial``). No tracked fixture: everything is
written by :func:`PreviewEnv.build`.

The command is run as ``<node> <app>/preview.mjs ...`` with an environment
whose ``PATH`` is the stand-in ``bin`` followed by node's own directory.
A missing ``node`` fails the suite at import (the plugin's server needs it).
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import socket
import struct
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
APP = PLUGIN / "skills" / "preview" / "app"
PREVIEW = APP / "preview.mjs"
SERVER = APP / "server.mjs"

NODE = shutil.which("node")
if NODE is None:  # a missing node fails loudly, per the plan
    raise RuntimeError("preview tests need node on PATH")

def fake_npm_script() -> str:
    """The stand-in npm. Absolute tool paths: the child's PATH holds only
    the bin directory and node's, so `mkdir`, `sleep` and `cat` must be
    spelled out."""
    mkdir = shutil.which("mkdir") or "/bin/mkdir"
    sleeper = shutil.which("sleep") or "/bin/sleep"
    cat = shutil.which("cat") or "/bin/cat"
    return f"""#!/bin/sh
# stand-in npm: log the call, then behave as FAKE_NPM asks
{{
  echo "cwd=$PWD"
  for arg in "$@"; do
    echo "arg=$arg"
  done
  for f in package.json package-lock.json; do
    if [ -f "$f" ]; then
      echo "file=$f"
      {cat} "$f"
      echo "endfile=$f"
    fi
  done
}} >> "$FAKE_NPM_LOG"
case "$FAKE_NPM" in
  ok)
    {mkdir} -p node_modules/react/umd node_modules/react-dom/umd node_modules/@excalidraw/excalidraw/dist
    : > node_modules/react/umd/react.production.min.js
    : > node_modules/react-dom/umd/react-dom.production.min.js
    : > node_modules/@excalidraw/excalidraw/dist/excalidraw.production.min.js
    echo "added 6 packages"
    ;;
  fail)
    echo "npm ERR! code EUSAGE" >&2
    echo "npm ERR! not a valid lock" >&2
    exit 1
    ;;
  partial)
    {mkdir} -p node_modules/react/umd
    : > node_modules/react/umd/react.production.min.js
    ;;
  hang)
    {sleeper} 30
    ;;
esac
"""


def node_directory() -> str:
    return str(Path(NODE).resolve().parent)


class PreviewEnv:
    """The scratch world of one test: project, TMPDIR, HOME, data, bin."""

    def __init__(self, tmp_path: Path, fake_npm: str = "ok", project_name: str = "project"):
        self.root = tmp_path
        self.fake_npm_mode = fake_npm
        self.project = self.root / project_name
        self.project.mkdir(parents=True)
        self.tmpdir = self.root / "tmp"
        self.home = self.root / "home"
        self.datadir = self.root / "data"  # given to the command as --data
        self.bin = self.root / "bin"
        self.npm_log = self.root / "npm-log.txt"
        for directory in (self.tmpdir, self.home, self.datadir, self.bin):
            directory.mkdir()
        # A world built twice on a retained pytest directory starts clean:
        # pytest keeps the last run's tree, leftovers included.
        shutil.rmtree(self.datadir, ignore_errors=True)
        self.datadir.mkdir()

    # -- construction ------------------------------------------------------

    @classmethod
    def build(cls, tmp_path: Path, fake_npm: str = "ok", project_name: str = "project"):
        environment = cls(tmp_path, fake_npm=fake_npm, project_name=project_name)
        script = environment.bin / "npm"
        script.write_text(fake_npm_script())
        script.chmod(0o755)
        return environment

    # -- environment -------------------------------------------------------

    def child_env(self, **overrides) -> dict:
        env = dict(os.environ)
        env["PATH"] = f"{self.bin}{os.pathsep}{node_directory()}"
        env["TMPDIR"] = str(self.tmpdir)
        env["TEMP"] = ""
        env["TMP"] = ""
        env["HOME"] = str(self.home)
        env["FAKE_NPM"] = self.fake_npm_mode
        env["FAKE_NPM_LOG"] = str(self.npm_log)
        env.pop("CLAUDE_CONFIG_DIR", None)
        env.update(overrides)
        return env

    # -- running the command ---------------------------------------------

    def run(self, *args: str, cwd: Path | None = None, timeout: float = 120.0, env_extra: dict | None = None):
        environment = self.child_env()
        if env_extra:
            environment.update(env_extra)
        return subprocess.run(
            [NODE, str(PREVIEW), *args],
            cwd=cwd if cwd is not None else self.project,
            env=environment,
            capture_output=True,
            text=True,
            timeout=timeout,
        )

    def one_json(self, proc: subprocess.CompletedProcess) -> dict:
        lines = [line for line in proc.stdout.strip().split("\n") if line.strip()]
        assert len(lines) == 1, f"expected one JSON line, got {proc.stdout!r}"
        return json.loads(lines[0])

    # -- npm bookkeeping ---------------------------------------------------

    def npm_calls(self) -> list[dict]:
        if not self.npm_log.exists():
            return []  # npm was never run: the caller asserts the count
        return self._parse_npm_log(self.npm_log.read_text(encoding="utf8"))

    @staticmethod
    def _parse_npm_log(text: str) -> list[dict]:
        calls = []
        cwd = None
        args: list[str] = []
        files: dict[str, str] = {}
        current_file = None

        def flush():
            if cwd is not None:
                calls.append({"cwd": cwd, "args": args, "files": dict(files)})

        for line in text.splitlines():
            if line.startswith("cwd="):
                flush()
                cwd = line[4:]
                args = []
                files = {}
            elif line.startswith("arg="):
                args.append(line[4:])
            elif line.startswith("file="):
                current_file = line[5:]
            elif line.startswith("endfile="):
                current_file = None
            elif current_file is not None:
                files.setdefault(current_file, "")
                files[current_file] += f"{line}\n"
        flush()
        return calls

    # -- session -----------------------------------------------------------

    def session_dir(self, project: Path | None = None) -> Path:
        real = Path(os.path.realpath(project or self.project))
        key = hashlib.sha256(str(real).encode()).hexdigest()[:16]
        uid = os.getuid()
        return self.tmpdir_resolved() / f"vsdd-preview-{uid}" / key

    def tmpdir_resolved(self) -> Path:
        return Path(os.path.realpath(self.tmpdir))

    def stages(self) -> list[Path]:
        preview_dir = self.datadir / "preview"
        if not preview_dir.is_dir():
            return []
        return [p for p in preview_dir.iterdir() if p.name.startswith("stage-")]

    def deps_dirs(self) -> list[Path]:
        preview_dir = self.datadir / "preview"
        if not preview_dir.is_dir():
            return []
        return sorted(p for p in preview_dir.iterdir() if p.name.startswith("deps-"))


# ---- server tests -------------------------------------------------------------


class Server:
    """A server.mjs child of one test, with its scratch directories."""

    def __init__(self, tmp_path: Path):
        self.root = tmp_path
        self.project = tmp_path / "project"
        self.project.mkdir(parents=True, exist_ok=True)
        self.tmpdir = tmp_path / "srv-tmp"
        self.tmpdir.mkdir(parents=True, exist_ok=True)
        self.session = tmp_path / "session"
        self.content = self.session / "content"
        (self.session / "content").mkdir(parents=True, exist_ok=True)
        (self.session / "state").mkdir(parents=True, exist_ok=True)
        self.proc: subprocess.Popen | None = None
        self.port: int | None = None
        self.record_path = self.session / "state" / "server.json"

    def start(self, *extra: str, timeout: float = 15.0) -> int:
        self.err_log = self.root / "server-stderr.log"
        self.out_log = self.root / "server-stdout.log"
        self.err_handle = self.err_log.open("w")
        self.out_handle = self.out_log.open("w")
        self.proc = subprocess.Popen(
            [NODE, str(SERVER), "--session", str(self.session), "--project", str(self.project), *extra],
            env={**os.environ, "TMPDIR": str(self.tmpdir)},
            stdout=self.err_handle,
            stderr=self.err_handle,
        )
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.record_path.exists():
                record = self.record()
                if record is not None:
                    self.port = record["port"]
                    return self.port
            if self.proc.poll() is not None:
                raise RuntimeError("server exited before it was ready")
            time.sleep(0.05)
        raise RuntimeError("server did not write its record in time")

    def record(self) -> dict | None:
        try:
            return json.loads(self.record_path.read_text(encoding="utf8"))
        except (OSError, ValueError):
            return None

    def get(self, path: str, headers: dict | None = None, host: str | None = None,
            method: str = "GET"):
        import urllib.error
        import urllib.request

        target = f"http://127.0.0.1:{self.port}{path}"
        request = urllib.request.Request(target, headers=headers or {}, method=method)
        if host is not None:
            request.add_unredirected_header("Host", host)
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return response.status, response.read()
        except urllib.error.HTTPError as error:
            return error.code, error.read()

    def write_screen(self, name: str, text: str, mtime: float | None = None):
        target = self.content / name
        target.write_text(text, encoding="utf8")
        if mtime is not None:
            os.utime(target, (mtime, mtime))

    def stop(self):
        if self.proc is not None and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        if getattr(self, "err_handle", None) is not None:
            self.err_handle.close()
            self.out_handle.close()
            self.err_handle = None


class WsClient:
    """A raw-socket WebSocket client for the server tests."""

    def __init__(
        self, port: int, screen: str, origin: str | None = "auto", host: str | None = None
    ):
        self.sock = socket.create_connection(("127.0.0.1", port), timeout=5)
        host = host or f"127.0.0.1:{port}"
        if origin == "auto":
            origin = f"http://{host}"
        headers = [
            f"GET /__preview/ws?screen={screen} HTTP/1.1",
            f"Host: {host}",
            "Upgrade: websocket",
            "Connection: Upgrade",
            "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==",
            "Sec-WebSocket-Version: 13",
        ]
        if origin is not None:
            headers.append(f"Origin: {origin}")
        self.sock.sendall(("\r\n".join(headers) + "\r\n\r\n").encode())

    def handshake_response(self) -> str:
        self.sock.settimeout(5)
        data = b""
        while b"\r\n\r\n" not in data:
            chunk = self.sock.recv(4096)
            if not chunk:
                break
            data += chunk
        return data.decode(errors="replace")

    def send_text(self, text: str):
        payload = text.encode()
        header = bytearray([0x81])
        length = len(payload)
        if length < 126:
            header.append(0x80 | length)
        elif length < 65536:
            header.append(0x80 | 126)
            header += struct.pack(">H", length)
        else:
            header.append(0x80 | 127)
            header += struct.pack(">Q", length)
        mask = b"\x11\x22\x33\x44"
        header += mask
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(bytes(header) + masked)

    def receive_frames(self, budget: float = 3.0) -> list[tuple[int, bytes]]:
        """Frames arriving within `budget` seconds: [(opcode, payload)]."""
        self.sock.settimeout(0.3)
        found: list[tuple[int, bytes]] = []
        deadline = time.monotonic() + budget
        buffer = b""
        while time.monotonic() < deadline:
            try:
                chunk = self.sock.recv(4096)
                if not chunk:
                    break
                buffer += chunk
            except socket.timeout:
                continue
            except OSError:
                break
            while True:
                frame, consumed = _decode_one(buffer)
                if frame is None:
                    break
                buffer = buffer[consumed:]
                found.append(frame)
        return found

    def expect_closed(self, budget: float = 3.0) -> bool:
        self.sock.settimeout(0.3)
        deadline = time.monotonic() + budget
        while time.monotonic() < deadline:
            try:
                data = self.sock.recv(4096)
                if not data:
                    return True
            except socket.timeout:
                continue
            except OSError:
                return True
        return False

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass


def _decode_one(buffer: bytes):
    if len(buffer) < 2:
        return None, 0
    opcode = buffer[0] & 0x0F
    length = buffer[1] & 0x7F
    offset = 2
    if length == 126:
        if len(buffer) < 4:
            return None, 0
        length = struct.unpack(">H", buffer[2:4])[0]
        offset = 4
    elif length == 127:
        if len(buffer) < 10:
            return None, 0
        length = struct.unpack(">Q", buffer[2:10])[0]
        offset = 10
    if len(buffer) < offset + length:
        return None, 0
    return (opcode, buffer[offset : offset + length]), offset + length


class IdentityServer(threading.Thread):
    """A stand-in that answers GET /__preview/identity and records POSTs."""

    def __init__(self, pid: int, token: str, identity_status: int = 200):
        super().__init__(daemon=True)
        self.pid_field = pid
        self.token = token
        self.identity_status = identity_status
        self.stop_posts = 0
        self.httpd: ThreadingHTTPServer | None = None
        self.port = 0

    def run(self):
        server = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == "/__preview/identity":
                    if self.headers.get("X-Preview-Token") == server.token and server.identity_status == 200:
                        body = json.dumps({"pid": server.pid_field}).encode()
                        self.send_response(200)
                        self.send_header("Content-Type", "application/json")
                        self.end_headers()
                        self.wfile.write(body)
                    else:
                        self.send_response(403)
                        self.end_headers()
                else:
                    self.send_response(404)
                    self.end_headers()

            def do_POST(self):
                if self.path == "/__preview/stop":
                    server.stop_posts += 1
                    body = json.dumps({"pid": server.pid_field}).encode()
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(body)
                else:
                    self.send_response(404)
                    self.end_headers()

            def log_message(self, *args):
                pass

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.httpd.server_address[1]
        self.httpd.serve_forever(poll_interval=0.1)

    def begin(self):
        self.start()
        while self.port == 0:
            time.sleep(0.02)
        return self

    def cease(self):
        if self.httpd is not None:
            self.httpd.shutdown()
            self.httpd.server_close()


def wait_until(predicate, budget: float = 10.0, interval: float = 0.05) -> bool:
    deadline = time.monotonic() + budget
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return False


@pytest.fixture
def server(tmp_path: Path) -> Server:
    one = Server(tmp_path)
    yield one
    one.stop()
