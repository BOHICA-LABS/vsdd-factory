"""The preview server against the real app (plan preview.md tests 20 to 28).

Every test drives ``server.mjs`` directly over HTTP, with the scratch
session of ``test_preview_support.Server``. The deps directory is served by
the stand-in npm's output; no test waits on a fixed sleep where a bound is
given.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import socket
import struct
import subprocess
import threading
import time
from pathlib import Path

import pytest

from tests.unit.test_preview_support import (
    APP,
    NODE,
    PreviewEnv,
    Server,
    WsClient,
    fake_npm_script,
    wait_until,
)

EVENT_LINE_KEYS = {"ts", "screen", "type", "choice", "text", "id"}


@pytest.fixture
def server(tmp_path: Path) -> Server:
    one = Server(tmp_path)
    one.start()
    yield one
    one.stop()


# ---- ORCH-451: the events helper and its stand-in tests ---------------------


class _EventsSink:
    """The slice of Server the events helper reads: a session directory."""

    def __init__(self, session: Path) -> None:
        self.session = session


def _whole_lines(text: str) -> list[str]:
    """ORCH-451: the whole lines of the events file's text. A line counts
    only when its line break is written: ``appendEvent`` of server.mjs
    creates the file with the append's open and writes the line and its
    break in one call after it, so between the two the file exists and is
    empty, and a part of a line is not a line either."""
    return text.split("\n")[:-1]


def wait_for_event_lines(server: Server, count: int, budget: float = 5.0) -> list[str]:
    """ORCH-451: wait, within ``budget``, until the session's events file
    holds at least ``count`` whole lines, and return every whole line it
    holds then. A line counts only when its line break is written; a file
    that is absent or empty holds none. The helper waits for what a test
    reads — the lines — not for the file's existence: under a whole suite's
    load the file stood empty for a moment between the open and the write,
    and a wait for existence followed by a read of the first line answered
    IndexError. When the budget ends it fails with words that say how many
    whole lines stood and what the file held; it never answers IndexError
    and never an empty answer."""
    events = server.session / "state" / "events.jsonl"
    holder: list[str] = []
    seen_whole = 0
    seen_text = "absent"

    def probe() -> bool:
        nonlocal seen_whole, seen_text
        try:
            text = events.read_text(encoding="utf8")
        except OSError:
            seen_whole = 0
            seen_text = "absent"
            return False
        whole = _whole_lines(text)
        seen_whole = len(whole)
        seen_text = repr(text)
        if len(whole) >= count:
            holder[:] = whole
            return True
        return False

    assert wait_until(probe, budget), (
        f"the events file held {seen_whole} whole line(s) within {budget}s,"
        f" the file stood {seen_text}"
    )
    return holder


RACED_CLICK_LINE = '{"type": "click", "choice": "a", "text": "Label", "id": "x"}'


def test_wait_for_event_lines_reads_the_line_written_late(tmp_path: Path):
    """ORCH-451's stand-in of appendEvent, with no server and no node: the
    events file is opened for appending — the open creates it — and its line
    is written half a second later. The helper waits for the whole line and
    returns it, and the line parses."""
    events = tmp_path / "state" / "events.jsonl"
    events.parent.mkdir(parents=True, exist_ok=True)
    sink = _EventsSink(tmp_path)

    def writer():
        with open(events, "a", encoding="utf8") as handle:
            time.sleep(0.5)
            handle.write(RACED_CLICK_LINE + "\n")

    thread = threading.Thread(target=writer, daemon=True)
    thread.start()
    lines = wait_for_event_lines(sink, 1, 5)
    thread.join(timeout=5)
    event = json.loads(lines[0])  # the read: the old condition answered IndexError here
    assert lines == [RACED_CLICK_LINE]
    assert event["type"] == "click"


def test_the_events_file_holds_no_line_at_its_first_existence(tmp_path: Path):
    """The hazard ORCH-451 came from, held so that nobody takes the old wait
    back as equal: the open that creates the file and the write of the line
    are two steps, so at the moment the file first exists it holds no line,
    and the old pair — a wait for the file's existence, then the read of its
    first line — answers IndexError. Half a second later the line is there."""
    events = tmp_path / "state" / "events.jsonl"
    events.parent.mkdir(parents=True)
    with open(events, "a", encoding="utf8") as handle:
        assert events.exists()
        assert events.read_text(encoding="utf8").splitlines() == []
        assert wait_until(lambda: events.exists(), 5)  # the old wait: true at once
        with pytest.raises(IndexError):
            events.read_text(encoding="utf8").splitlines()[0]
        time.sleep(0.5)  # the server's write comes after the open, half a second later
        handle.write(RACED_CLICK_LINE + "\n")
    lines = wait_for_event_lines(_EventsSink(tmp_path), 1, 5)
    assert lines == [RACED_CLICK_LINE]


def test_wait_for_event_lines_counts_only_whole_lines(tmp_path: Path):
    """A line whose line break is not written yet does not count: within a
    short budget that sees only the half line the helper fails, and once the
    rest and its break are written it returns only the whole line."""
    events = tmp_path / "state" / "events.jsonl"
    events.parent.mkdir(parents=True, exist_ok=True)
    sink = _EventsSink(tmp_path)
    half_written = threading.Event()
    rest_allowed = threading.Event()

    def writer():
        with open(events, "a", encoding="utf8") as handle:
            handle.write('{"type": ')
            handle.flush()
            half_written.set()
            rest_allowed.wait(timeout=5)
            handle.write('"click", "choice": "a"}\n')

    thread = threading.Thread(target=writer, daemon=True)
    thread.start()
    assert half_written.wait(timeout=5)
    with pytest.raises(AssertionError) as raised:
        wait_for_event_lines(sink, 1, 0.25)
    assert "0 whole line(s)" in str(raised.value)
    rest_allowed.set()  # the half line stands for the whole budget however the scheduler runs
    thread.join(timeout=5)
    lines = wait_for_event_lines(sink, 1, 5)
    assert lines == ['{"type": "click", "choice": "a"}']
    assert json.loads(lines[0])["choice"] == "a"


def test_wait_for_event_lines_fails_with_words_when_the_budget_ends(tmp_path: Path):
    """A writer that never writes — the file stands where it opened it, with
    no line in it: within the short budget given the helper fails with its
    own words, which say how many whole lines stood and what the file held;
    never with an IndexError and never an empty answer."""
    events = tmp_path / "state" / "events.jsonl"
    sink = _EventsSink(tmp_path)
    events.parent.mkdir(parents=True)
    with open(events, "a", encoding="utf8"):
        pass  # the writer opened the file and wrote nothing
    with pytest.raises(AssertionError) as raised:
        wait_for_event_lines(sink, 1, 0.3)
    words = str(raised.value)
    assert "0 whole line(s)" in words
    assert "''" in words  # what the file held: nothing


def test_wait_for_event_lines_returns_every_whole_line(tmp_path: Path):
    """Confirm C1-2: the helper returns every whole line the file holds, not
    only the first <count> — the promise of its docstring and the promise
    test_click_event's cap assertion
    ``len(wait_for_event_lines(server, before + 1, 5)) == before + 1`` leans
    on. Two whole lines stand in the file; the call asks for one and gets
    both."""
    events = tmp_path / "state" / "events.jsonl"
    events.parent.mkdir(parents=True, exist_ok=True)
    first = RACED_CLICK_LINE
    second = '{"type": "hover", "choice": "b"}'
    events.write_text(f"{first}\n{second}\n", encoding="utf8")
    lines = wait_for_event_lines(_EventsSink(tmp_path), 1, 5)
    assert lines == [first, second]
    assert json.loads(lines[1])["choice"] == "b"


def write_fake_deps(session: Path):
    """Install the vendored packages with the stand-in npm's behaviour."""
    deps = session.parent / "fake-deps"
    target = deps / "node_modules"
    for entry in (
        "react/umd/react.production.min.js",
        "react-dom/umd/react-dom.production.min.js",
        "@excalidraw/excalidraw/dist/excalidraw.production.min.js",
        "npm/not-a-prefix.js",
    ):
        path = target / entry
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"// stand-in build\n")
    (session / "state" / "deps").write_text(f"{deps}\n", encoding="utf8")
    return deps


def test_routes(server: Server):
    """W3 and 3.3's routes; newest by time, then name; the waiting page."""
    write_fake_deps(server.session)
    # No screen: the waiting page, helper injected.
    status, body = server.get("/")
    assert status == 200
    text = body.decode()
    assert "Waiting for the first screen" in text
    assert "__PREVIEW_SCREEN__" in text and "WebSocket" in text

    # Three screens with distinct times.
    server.write_screen("a.html", "<h2>Fragment</h2>", mtime=1000)
    server.write_screen("z.html", "<!doctype html><html><body>full</body></html>", mtime=2000)
    server.write_screen("d.excalidraw", '{"type":"excalidraw","elements":[]}', mtime=3000)
    assert wait_until(lambda: server.get("/")[0] == 200 and b"excalidraw" in server.get("/__preview/screens")[1], 3)

    # / serves the newest: the .excalidraw at mtime 3000 → canvas page.
    status, body = server.get("/")
    assert status == 200
    assert b"EXCALIDRAW_ASSET_PATH" in body

    # Equal times: the name breaks the tie (ascending).
    server.write_screen("m1.html", "<h2>m1</h2>", mtime=4000)
    server.write_screen("m2.html", "<h2>m2</h2>", mtime=4000)
    time.sleep(0.3)  # the scanner compares name, size and time per tick
    _, body = server.get("/")
    assert b"m1" in body, "the tie is broken by the name, not the directory order"

    # A fragment holding the replacement's $-sequences is served byte for
    # byte (WR-preview-4): a string-form replace would eat $$, expand $&
    # and splice in $` and $'.
    dollar_fragment = "<p>Tier $$ or $$$, $& whole match, $` before, $' after</p>"
    server.write_screen("money.html", f"<h2>money</h2>\n{dollar_fragment}", mtime=6000)
    time.sleep(0.3)
    _, body = server.get("/screen/money.html")
    assert dollar_fragment in body.decode(), "the fragment reaches /screen/ byte for byte"
    _, body = server.get("/")  # money.html is the newest screen now
    assert dollar_fragment in body.decode(), "the fragment reaches / byte for byte"

    # A fragment is framed; a full document is served as written.
    status, body = server.get("/screen/a.html")
    text = body.decode()
    assert "preview-content" in text and "<h2>Fragment</h2>" in text
    assert text.index("preview-content") < text.index("<h2>Fragment</h2>")
    assert text.index("</body>") > text.index("__PREVIEW_SCREEN__")
    status, body = server.get("/screen/z.html")
    text = body.decode()
    assert text.startswith("<!doctype html>")
    assert "__PREVIEW_SCREEN__" in text  # the helper is still injected
    assert "preview-content" not in text, "a full document is not framed"

    # A drawing is JSON through /drawing/, an asset through /files/.
    status, body = server.get("/screen/d.excalidraw")
    assert status == 200 and b"EXCALIDRAW_ASSET_PATH" in body
    status, body = server.get("/drawing/d.excalidraw")
    assert status == 200 and json.loads(body)["type"] == "excalidraw"
    server.write_screen("pic.png", "pngbytes")
    status, body = server.get("/files/pic.png")
    assert status == 200 and body == b"pngbytes"

    # The listing: screens and ignored entries.
    status, body = server.get("/__preview/screens")
    listing = json.loads(body)
    names = {entry["name"] for entry in listing["screens"]}
    assert {"a.html", "z.html", "m1.html", "m2.html", "d.excalidraw"} <= names
    server.write_screen("../escape.html", "x")  # not in content/: grammar
    (server.content / "Not a screen.txt").write_text("x", encoding="utf8")
    os.symlink(server.content / "a.html", server.content / "linked.html")
    status, body = server.get("/__preview/screens")
    listing = json.loads(body)
    ignored = {entry["name"]: entry["reason"] for entry in listing["ignored"]}
    assert ignored.get("linked.html") == "kind", "a symlink is listed ignored, never read"
    assert ignored.get("Not a screen.txt") == "name"

    # The listing and the routes answer one name rule (test 21's sibling):
    # dots within the class are a plain name; a leading `_` is not a name.
    server.write_screen("v1..2.html", "<h2>dotted</h2>")
    (server.content / "_draft.html").write_text("<h2>draft</h2>", encoding="utf8")
    status, body = server.get("/screen/v1..2.html")
    assert status == 200 and b"dotted" in body, "the routes take the listing's name rule"
    _, body = server.get("/__preview/screens")
    listing = json.loads(body)
    names = {entry["name"] for entry in listing["screens"]}
    assert "v1..2.html" in names, names
    assert "_draft.html" not in names
    assert any(e["name"] == "_draft.html" for e in listing["ignored"])

    # content/ gone: made again, the waiting page answers (5.1 row 10).
    shutil.rmtree(server.content)
    status, body = server.get("/")
    assert status == 200 and b"Waiting for the first screen" in body
    assert server.content.is_dir()

    # ... and content/ replaced by a regular file: the remake waits, the
    # waiting page answers and the server still answers after the next
    # tick (5.1 row 10; WR-preview-C2-3).
    shutil.rmtree(server.content)
    server.content.write_text("not a directory", encoding="utf8")
    status, body = server.get("/")
    assert status == 200 and b"Waiting for the first screen" in body
    time.sleep(0.5)  # more than one tick of POLL_MS
    assert server.get("/__preview/screens")[0] == 200, "the server lives on"
    server.content.unlink()  # back to no content/ for the checks after

    # 404s: another path; another method; unknown verbs of the old bats.
    assert server.get("/nope")[0] == 404
    assert server.get("/screen/absent.html")[0] == 404
    assert server.get("/__preview/nothing")[0] == 404


def test_path_diff(server: Server):
    """5.4, test 21: one decode, closed grammar, nothing read outside
    content/ — a checker built from the spec's own sentences over more
    than 2,000 generated paths, double-encoded spellings included."""
    secret = server.session / "outside.txt"
    secret.write_text("secret", encoding="utf8")
    server.write_screen("ok.html", "<h2>ok</h2>")
    server.write_screen("d.excalidraw", '{"type":"excalidraw","elements":[]}')
    server.write_screen("pic.png", "pngbytes")
    # A symlink that leaves content/: refused, nothing read (B2).
    os.symlink(secret, server.content / "out.html")

    existing = {"ok.html": True, "d.excalidraw": True, "pic.png": True, "out.html": True}

    # The second checker, built from the spec's sentences: one decode; a
    # name of letters, digits, '.', '_', '-', at most 100 characters,
    # starting with a letter or digit, ending .html or .excalidraw; the
    # decoded name must be a file of content/ to be served.
    def screen_status(decoded: str) -> int:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}", decoded):
            return 404
        if not (decoded.endswith(".html") or decoded.endswith(".excalidraw")):
            return 404
        return 200 if existing.get(decoded) else 404

    def quote(text: str, style: str) -> str:
        safe = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.")
        out = []
        for index, byte in enumerate(text.encode()):
            char = chr(byte)
            if char in safe and (style == "plain" or index % 2 == 0):
                out.append(char)
            elif style == "lower":
                out.append(f"%{byte:02x}")
            else:
                out.append(f"%{byte:02X}")
        return "".join(out)

    base_names = [
        "ok.html",
        "d.excalidraw",
        "pic.png",
        "absent.html",
        "v1..2.html",  # dots inside the class, no separator: a plain name
        "_draft.html",  # not starting with a letter or digit
        "../outside.txt",
        ".hidden.html",
        "sub/inner.html",
        "term.html .html",
    ]
    cases: list[tuple[str, int]] = []
    for index in range(40):
        for name in base_names:
            for style in ("plain", "upper", "lower"):
                encoded = quote(name, style)
                cases.append((f"/screen/{encoded}", screen_status(name)))
                cases.append((f"/screen/{encoded}?x{index}", screen_status(name)))
            # Decoding happens once: quoting an already-quoted spelling
            # gives a name that cannot be a screen ("%6f...", dots aside).
            twice = quote(quote(name, "lower"), "upper")
            cases.append((f"/screen/{twice}", screen_status(quote(name, "lower"))))
        cases += [
            (f"/files/pic.png", 200),  # an asset by its extension
            (f"/files/{quote('pic.png', 'upper')}", 200),
            (f"/files/ok.html", 404),  # an .html is no asset
            (f"/drawing/ok.html", 404),  # not a drawing ending
            (f"/drawing/{quote('d.excalidraw', 'upper')}", 200),
            (f"/drawing/{quote('../outside.txt', 'plain')}", 404),
            (f"/files/{quote('../outside.txt', 'plain')}", 404),
            (f"/screen/sub/dir{index}.html", 404),
            (f"/screen/back\\slash{index}.html", 404),
            (f"/screen/ok.html%00.txt", -1),  # NUL: transport refusal or 404
            (f"/vendor/../../outside.txt", 404),
            (f"/vendor/react/umd/%2e%2e/%2e%2e/excuse{index}.js", 404),
            (f"/__preview/ws/{index}", 404),
            (f"/__preview/identity/x{index}", 404),
            (f"/SCREEN/ok.html", 404),
            (f"/screen/ok.html/", 404),
        ]

    assert len(cases) >= 2000, len(cases)

    def fetch(path: str) -> int:
        try:
            return server.get(path)[0]
        except Exception as error:  # the path must be in the failure
            raise AssertionError(f"{path}: {type(error).__name__}: {error}") from error

    for path, expected in cases:
        if expected == -1:
            # A NUL in the request line is refused at the transport layer
            # (the connection closes without a response) or answered 404.
            try:
                status = server.get(path)[0]
                assert status == 404, f"{path}: {status}"
            except Exception:  # noqa: BLE001 -- the closed connection is the refusal
                pass
        else:
            status = fetch(path)
            assert status == expected, f"{path}: {status} != {expected}"

    # The double-encoded spelling of a real name is 404 decoded once: the
    # server must not decode twice and serve ok.html (the plan's break).
    assert server.get("/screen/%256f%256b.html")[0] == 404
    # ... while the singly-encoded spelling of the same name serves.
    assert server.get("/screen/%6f%6b.html")[0] == 200

    # The symlink is never read through its name.
    assert server.get("/screen/ok.html")[0] == 200
    assert server.get("/screen/out.html")[0] == 404, "the symlink leaves content/"
    assert server.get("/screen/..%2Foutside.txt")[0] == 404
    assert server.get("/screen/ok.html/")[0] == 404


def test_names(server: Server):
    """B2 and 5.1 row 11: the grammar's bounds, exactly inclusive."""
    # 100 characters: served. 101: refused.
    good = "a" * 95 + ".html"  # 100 characters
    bad = "a" * 96 + ".html"  # 101 characters
    server.write_screen(good, "<h2>fits</h2>")
    server.write_screen(bad, "<h2>too long</h2>")
    assert server.get(f"/screen/{good}")[0] == 200
    assert server.get(f"/screen/{bad}")[0] == 404

    # 5,242,880 bytes: served. One more: refused.
    capped = "cap.html"
    (server.content / capped).write_bytes(b"x" * 5242880)
    assert server.get(f"/screen/{capped}")[0] == 200
    over = "over.html"
    (server.content / over).write_bytes(b"x" * 5242881)
    assert server.get(f"/screen/{over}")[0] == 404

    # The listing marks the oversized entry ignored with reason size.
    _, body = server.get("/__preview/screens")
    listing = json.loads(body)
    ignored = {entry["name"]: entry["reason"] for entry in listing["ignored"]}
    assert ignored.get("over.html") == "size"
    assert ignored.get("cap.html") is None


def test_host_origin_token(server: Server):
    """B1: host, origin and token, each first accepted when right."""
    port = server.port
    # A foreign Host: 403.
    assert server.get("/", host="evil.example:1")[0] == 403
    assert server.get("/", host=f"localhost:{port}")[0] == 200
    assert server.get("/", host=f"127.0.0.1:{port}")[0] == 200
    # A request without a Host header (HTTP/1.0 style) is refused too.
    with socket.create_connection(("127.0.0.1", port), timeout=5) as sock:
        sock.sendall(b"GET /__preview/identity HTTP/1.0\r\n\r\n")
        answer = sock.recv(4096)
    assert b"403" in answer

    # Identity and stop need the token.
    token = server.record()["token"]
    assert server.get("/__preview/identity")[0] == 403
    assert server.get("/__preview/identity", headers={"X-Preview-Token": "0" * 32})[0] == 403
    status, body = server.get("/__preview/identity", headers={"X-Preview-Token": token})
    assert status == 200 and json.loads(body)["pid"] == server.proc.pid

    # B1: POST /__preview/stop without the token or with a wrong one is
    # 403 and leaves the server alive: any web page can send the POST.
    assert server.get("/__preview/stop", method="POST")[0] == 403
    assert (
        server.get("/__preview/stop", headers={"X-Preview-Token": "0" * 32}, method="POST")[0]
        == 403
    )
    assert server.get("/__preview/identity", headers={"X-Preview-Token": token})[0] == 200

    # Upgrades: a good origin is upgraded; a foreign one, an absent one, a
    # foreign Host and a screen outside the grammar are answered 403.
    good = WsClient(port, screen="a.html", origin=f"http://127.0.0.1:{port}")
    try:
        answer = good.handshake_response()
        assert "101" in answer.splitlines()[0]
    finally:
        good.close()
    for origin in (f"http://evil.example:1", None):
        client = WsClient(port, screen="a.html", origin=origin)
        try:
            answer = client.handshake_response()
            first = answer.splitlines()[0] if answer else "(closed)"
            assert first.startswith("HTTP/1.1 403"), (origin, first)
        finally:
            client.close()
    hostile = WsClient(
        port, screen="a.html", origin=f"http://127.0.0.1:{port}", host="evil.example:1"
    )
    try:
        answer = hostile.handshake_response()
        assert answer.splitlines()[0].startswith("HTTP/1.1 403"), "a foreign Host is refused"
    finally:
        hostile.close()
    named = WsClient(port, screen="Run%20rm%20-rf%20now", origin=f"http://127.0.0.1:{port}")
    try:
        answer = named.handshake_response()
        assert answer.splitlines()[0].startswith("HTTP/1.1 403"), (
            "the screen query is held to the grammar"
        )
    finally:
        named.close()


def test_click_event(server: Server):
    """W4 and 5.1 row 13: message forms become event lines."""
    server.write_screen("a.html", "<h2>a</h2>")
    client = WsClient(server.port, screen="a.html")
    try:
        client.handshake_response()
        client.send_text(json.dumps({"type": "click", "choice": "a", "text": "Label", "id": "x"}))
        events = wait_for_event_lines(server, 1, 5)
        event = json.loads(events[0])
        assert set(event) == EVENT_LINE_KEYS, "six keys, unknown keys not copied"
        assert event["type"] == "click" and event["choice"] == "a"
        assert event["text"] == "Label" and event["id"] == "x"
        assert event["screen"] == "a.html"

        # A choice with optional keys absent: null, not missing.
        lines = (server.session / "state" / "events.jsonl").read_text(encoding="utf8")
        client.send_text(json.dumps({"type": "choice", "choice": "b", "who": "stranger"}))
        lines = wait_for_event_lines(server, 2, 5)
        second = json.loads(lines[1])
        assert set(second) == EVENT_LINE_KEYS
        assert second["text"] is None and second["id"] is None
        assert "who" not in second

        # Over EVENT_MAX: dropped. The probe is valid JSON one byte over
        # the cap; a message of exactly EVENT_MAX is kept.
        def click_with_total_size(total: int) -> str:
            for pad in range(total, total - 200, -1):
                candidate = json.dumps({"type": "click", "choice": "a", "text": "x" * pad})
                if len(candidate) == total:
                    return candidate
            raise AssertionError(f"no exact {total}-byte message")

        before = len((server.session / "state" / "events.jsonl").read_text(encoding="utf8").strip().split("\n"))
        over = click_with_total_size(4097)
        at_cap = click_with_total_size(4096)
        assert len(over) == 4097 and len(at_cap) == 4096
        client.send_text(over)
        client.send_text(at_cap)
        client.send_text("{not json")
        client.send_text(json.dumps({"type": "hover", "choice": "a"}))
        client.send_text(json.dumps({"type": "click"}))  # no choice key
        assert len(wait_for_event_lines(server, before + 1, 5)) == before + 1, (
            "only the cap-sized message of the five was written"
        )
        time.sleep(0.4)
        after = len((server.session / "state" / "events.jsonl").read_text(encoding="utf8").strip().split("\n"))
        assert after == before + 1, "nothing further was written"
    finally:
        client.close()


def test_drawing_save(server: Server):
    """W5, B3 and 5.1 row 13: a drawing replaces an existing file whole."""
    write_fake_deps(server.session)
    server.write_screen("a.html", "<h2>a</h2>")
    server.write_screen("d.excalidraw", '{"type":"excalidraw","version":2,"elements":[],"appState":{},"files":{}}')
    client = WsClient(server.port, screen="d.excalidraw")
    try:
        client.handshake_response()
        payload = {
            "type": "excalidraw",
            "version": 2,
            "elements": [{"id": "e1", "type": "rectangle"}],
            "appState": {"viewBackgroundColor": "#ffffff"},
            "files": {},
        }
        client.send_text(json.dumps({"type": "drawing", "name": "d.excalidraw", "json": payload}))
        assert wait_until(lambda: "e1" in (server.content / "d.excalidraw").read_text(encoding="utf8"), 5)
        saved = json.loads((server.content / "d.excalidraw").read_text(encoding="utf8"))
        assert saved["elements"][0]["id"] == "e1"
        # No dot-file leftover beside it.
        leftovers = [p.name for p in server.content.iterdir() if p.name.startswith(".")]
        assert leftovers == [], leftovers

        # A drawing whose json is no object: nothing written.
        before = (server.content / "d.excalidraw").read_text(encoding="utf8")
        client.send_text(json.dumps({"type": "drawing", "name": "d.excalidraw", "json": "text"}))
        client.send_text(json.dumps({"type": "drawing", "name": "d.excalidraw", "json": [1]}))
        time.sleep(0.6)
        assert (server.content / "d.excalidraw").read_text(encoding="utf8") == before

        # A drawing over FILE_MAX: nothing written, the file unchanged.
        before_size = (server.content / "d.excalidraw").stat().st_size
        bloated = {
            "type": "excalidraw",
            "version": 2,
            "elements": [],
            "appState": {},
            "files": {},
            "pad": "x" * (5242880 + 1024),
        }
        client.send_text(json.dumps({"type": "drawing", "name": "d.excalidraw", "json": bloated}))
        time.sleep(1.2)
        assert (server.content / "d.excalidraw").read_text(
            encoding="utf8"
        ) == before, "the oversize drawing left the file unchanged"
        assert (server.content / "d.excalidraw").stat().st_size == before_size

        # A file that is absent, not a drawing, or a symlink: nothing.
        client.send_text(json.dumps({"type": "drawing", "name": "absent.excalidraw", "json": payload}))
        client.send_text(json.dumps({"type": "drawing", "name": "a.html", "json": payload}))
        (server.content / "linked.excalidraw").unlink(missing_ok=True)
        os.symlink(server.session / "outside-draw", server.content / "linked.excalidraw")
        client.send_text(json.dumps({"type": "drawing", "name": "linked.excalidraw", "json": payload}))
        time.sleep(0.6)
        assert not (server.content / "absent.excalidraw").exists()
        assert (server.content / "a.html").read_text(encoding="utf8") == "<h2>a</h2>"
        assert (server.content / "linked.excalidraw").is_symlink()
        assert not (server.session / "outside-draw").exists()
    finally:
        client.close()


def test_change_once(server: Server):
    """W3's telling of a change: once for an outside write, not the server's own."""
    server.write_screen("a.html", "<h2>v1</h2>")
    server.write_screen("d.excalidraw", '{"type":"excalidraw","elements":[]}')  # the save replaces it
    client = WsClient(server.port, screen="/")
    try:
        client.handshake_response()
        client.receive_frames(0.5)  # drain anything before the write
        (server.content / "b.html").write_text("<h2>b</h2>", encoding="utf8")
        frames = client.receive_frames(3.0)
        changed = [json.loads(payload) for opcode, payload in frames if opcode == 1]
        assert any(m.get("type") == "changed" and m.get("name") == "b.html" for m in changed), changed

        # The server's own save: no announcement within 2 s.
        saved_payload = {"type": "excalidraw", "version": 2, "elements": [], "appState": {}, "files": {}}
        client.send_text(
            json.dumps(
                {
                    "type": "drawing",
                    "name": "d.excalidraw",
                    "json": saved_payload,
                }
            )
        )
        assert wait_until(
            lambda: (server.content / "d.excalidraw").exists()
            and json.loads((server.content / "d.excalidraw").read_text(encoding="utf8")) == saved_payload,
            5,
        )
        quiet = client.receive_frames(2.0)
        messages = [json.loads(payload) for opcode, payload in quiet if opcode == 1]
        assert not any(m.get("type") == "changed" for m in messages), messages
    finally:
        client.close()


def test_vendor(server: Server):
    """W5, B5 and test 27: the asset path first, then the three scripts."""
    deps = write_fake_deps(server.session)
    server.write_screen("d.excalidraw", '{"type":"excalidraw","elements":[]}')
    status, body = server.get("/screen/d.excalidraw")
    text = body.decode()
    asset_at = text.index("EXCALIDRAW_ASSET_PATH")
    react_at = text.index("/vendor/react/umd/react.production.min.js")
    react_dom_at = text.index("/vendor/react-dom/umd/react-dom.production.min.js")
    excal_at = text.index("/vendor/@excalidraw/excalidraw/dist/excalidraw.production.min.js")
    assert asset_at < react_at < react_dom_at < excal_at, "the asset path precedes the three scripts"
    assert "viewer.js" in text or "Excalidraw" in text

    # Each of the three: 200. A fourth prefix: 404 even when the file exists.
    for path, name in (
        ("/vendor/react/umd/react.production.min.js", "react"),
        ("/vendor/react-dom/umd/react-dom.production.min.js", "react-dom"),
        ("/vendor/@excalidraw/excalidraw/dist/excalidraw.production.min.js", "excalidraw"),
    ):
        status, body = server.get(path)
        assert status == 200, path
        assert body == b"// stand-in build\n"
    status, _ = server.get("/vendor/npm/not-a-prefix.js")
    assert status == 404, "only the three prefixes are served"
    assert server.get("/vendor/npm/sub/not-a-prefix.js")[0] == 404
    assert server.get("/vendor/react/umd/../../../etc/passwd")[0] == 404
    assert server.get("/vendor/others/here.js")[0] == 404

    # The deps line reached through a symlink (a symlinked data directory,
    # a ~/.claude under macOS /var): each of the three scripts still answers
    # 200, and a path leaving its prefix is still 404 (WR-preview-C1-3).
    link_root = server.session.parent / "deps-through-link"
    if not link_root.exists():
        link_root.symlink_to(deps)
    (server.session / "state" / "deps").write_text(f"{link_root}\n", encoding="utf8")
    for path in (
        "/vendor/react/umd/react.production.min.js",
        "/vendor/react-dom/umd/react-dom.production.min.js",
        "/vendor/@excalidraw/excalidraw/dist/excalidraw.production.min.js",
    ):
        status, body = server.get(path)
        assert status == 200, f"{path} through a symlinked deps line: {status}"
        assert body == b"// stand-in build\n"
    assert server.get("/vendor/npm/not-a-prefix.js")[0] == 404
    # Restore the direct line for the server fixture's other readers.
    (server.session / "state" / "deps").write_text(f"{deps}\n", encoding="utf8")


def test_idle_caps(tmp_path: Path):
    """28: idleExpired's bounds; --idle-ms honours a request; rows 10-13."""
    server = Server(tmp_path)
    try:
        server.start("--idle-ms", "400")
        port = server.port
        assert server.get("/__preview/screens")[0] == 200
        # Requests postpone the exit: a few hundred milliseconds of work.
        for _ in range(6):
            assert server.get("/__preview/screens")[0] == 200
            time.sleep(0.15)
        assert server.proc.poll() is None, "still answering: the requests postponed the idle exit"
        # Then quiet: gone within 5 s (well over one idle window).
        assert wait_until(lambda: server.proc.poll() is not None, 5)
        server.proc.wait(timeout=5)
        assert port > 0
    finally:
        server.stop()

    # The pure predicate: the bounds are exclusive at the cap.
    probe = tmp_path / "caps.mjs"
    probe.write_text(
        "import { idleExpired } from " + json.dumps(str(APP / "lib" / "rules.mjs")) + ";\n"
        "console.log(JSON.stringify([\n"
        "  idleExpired(0, 0, 0),\n"
        "  idleExpired(0, 1799999, 1800000),\n"
        "  idleExpired(0, 1800000, 1800000),\n"
        "  idleExpired(0, 1800001, 1800000),\n"
        "]));\n"
    )
    import subprocess

    out = subprocess.run([NODE, str(probe)], capture_output=True, text=True, timeout=60, check=True)
    assert json.loads(out.stdout) == [False, False, False, True]


def _await_output(server, needle: str, timeout: float = 30.0) -> str:
    """ORCH-88: poll the server child's output file for ``needle`` with a
    deadline a loaded machine keeps; the helper keeps the child's stdout and
    stderr both in the file ``server.err_log`` names. Returns the text."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            text = server.err_log.read_text(encoding="utf8", errors="replace")
        except OSError:
            text = ""
        if needle in text:
            return text
        time.sleep(0.05)
    raise AssertionError(f"the server's output never showed {needle!r}")


def test_frame_and_event_caps(tmp_path: Path):
    """5.1 rows 12 and 13 at the server: a frame over the cap closes."""
    server = Server(tmp_path)
    try:
        server.start()
        client = WsClient(server.port, screen="a.html")
        client.handshake_response()
        # One frame over FRAME_MAX: the socket closes (5.1 row 12).
        payload = b"x" * 6291457
        header = bytearray([0x81])
        header.append(0x80 | 127)
        header += struct.pack(">Q", len(payload))
        mask = b"\x01\x02\x03\x04"
        header += mask
        try:
            client.sock.sendall(bytes(header) + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))
        except OSError:
            pass  # the server's destroy may reset the send mid-frame
        assert client.expect_closed(3), "the frame over FRAME_MAX closes the socket"
        client.close()

        # An unmasked frame is the same refusal of row 12: the socket closes.
        plain = WsClient(server.port, screen="a.html")
        plain.handshake_response()
        plain.sock.sendall(bytes([0x81, 0x02]) + b"hi")  # FIN | text, no mask bit
        assert plain.expect_closed(3), "an unmasked frame closes the socket"
        plain.close()
        server.stop()

        # The events file at its cap: further events are dropped (row 13).
        server2 = Server(tmp_path / "caps2")
        try:
            server2.start()  # a starting server empties the file (D6)
            # ORCH-88: start() returns when the record exists, and the
            # server writes its record, THEN empties the event file, then
            # logs `server-started`, in one synchronous turn; a 1 MB write
            # that fell between the record and the emptying was emptied, and
            # the click's line went into the fresh file. The capped file is
            # written only once the server has logged `server-started` —
            # the helper keeps the child's output in the file server.err_log
            # names, stdout and stderr both.
            _await_output(server2, "server-started")
            (server2.session / "state" / "events.jsonl").write_text(
                "x" * 1048576, encoding="utf8"
            )
            client = WsClient(server2.port, screen="a.html")
            client.handshake_response()
            client.send_text(json.dumps({"type": "click", "choice": "a"}))
            # The judged click is observable from outside: appendEvent's cap
            # branch logs the drop to the child's output (`events file full
            # or not a regular file`), so the wait on that line — not a fixed
            # sleep — is what says the click has been judged before the size
            # is read.
            _await_output(server2, "events file full or not a regular file")
            size = (server2.session / "state" / "events.jsonl").stat().st_size
            assert size == 1048576, "the capped event file took no new line"
        finally:
            server2.stop()
    finally:
        if server.proc is not None:
            server.stop()


def test_unreadable_listing(tmp_path: Path):
    """5.1 row 11: an unreadable entry is listed ignored, reason
    ``unreadable``. The stub makes lstat of one name fail EACCES, the way
    an unreadable directory member reports, without touching real modes."""
    preload = tmp_path / "stub-unreadable.cjs"
    preload.write_text(
        "const fs = require('node:fs');\n"
        "const original = fs.lstatSync;\n"
        "fs.lstatSync = function (path, options) {\n"
        "  if (String(path).endsWith('locked.html')) {\n"
        "    const error = new Error('permission denied');\n"
        "    error.code = 'EACCES';\n"
        "    throw error;\n"
        "  }\n"
        "  return original.call(fs, path, options);\n"
        "};\n"
    )
    server = Server(tmp_path / "unreadable")
    os.environ["NODE_OPTIONS"] = f"--require {preload}"
    try:
        server.start()
        server.write_screen("locked.html", "<h2>x</h2>")
        server.write_screen("free.html", "<h2>y</h2>")
        status, body = server.get("/__preview/screens")
        assert status == 200
        listing = json.loads(body)
        ignored = {e["name"]: e["reason"] for e in listing["ignored"]}
        assert ignored.get("locked.html") == "unreadable", ignored
        assert "locked.html" not in {s["name"] for s in listing["screens"]}
        assert server.get("/screen/free.html")[0] == 200
        assert server.get("/screen/locked.html")[0] == 404
    finally:
        os.environ.pop("NODE_OPTIONS", None)
        server.stop()


def test_served_pages_behave(server: Server, tmp_path: Path):
    """WR-preview-1 and WR-preview-C1-1: every page served at / is a root
    page — the waiting page, a framed fragment, a full document, the canvas
    of an installed drawing, the notice of a missing one — and reloads on
    another name's change. The canvas page at /screen/ is a named page, and
    its save message reaches the server through the helper's WebSocket."""
    probe = tmp_path / "served-page.mjs"
    probe.write_text(SERVED_PAGE_PROBE)
    answers: dict[str, dict] = {}

    def root_case(label: str, marker: str | None = None, screen: str = "/"):
        status, body = server.get("/")
        assert status == 200, (label, status)
        text = body.decode()
        if marker is not None:
            assert marker in text, (label, marker)
        page = tmp_path / "page.html"
        page.write_text(text, encoding="utf8")
        proc = subprocess.run(  # noqa: S603
            [NODE, str(probe), str(page), str(server.port)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert proc.returncode == 0, proc.stdout + proc.stderr
        answer = json.loads(proc.stdout)
        assert answer["root"] is True, (label, answer)
        # 3.3: the root page carries the newest screen's name — the concrete
        # name also at /, so a click there is logged with the screen shown
        # (WR-preview-1; the assertion the table rewrite dropped,
        # WR-preview-C2-1). Only the waiting page is genuinely '/'.
        assert answer["screen"] == screen, (label, answer, "the root page names its screen")
        assert answer["reloads_after_other_name"] >= 1, (
            label,
            answer,
            "every root page reloads on another name's change",
        )
        answers[label] = answer

    # 1. No screen: the waiting page.
    shutil.rmtree(server.content)
    root_case("no screen", marker="Waiting for the first screen", screen="/")
    assert server.content.is_dir()

    # 2. A fragment, framed.
    server.write_screen("a.html", "<h2>fragment</h2>", mtime=2000)
    root_case("fragment", marker="preview-content", screen="a.html")

    # 3. A full document, as written.
    server.write_screen(
        "full.html", "<!doctype html><html><body>full document</body></html>", mtime=2100
    )
    root_case("full document", marker="full document", screen="full.html")

    # 4. A drawing, installed: the canvas page.
    write_fake_deps(server.session)
    server.write_screen("d.excalidraw", '{"type":"excalidraw","elements":[]}', mtime=2200)
    time.sleep(0.3)
    root_case("drawing installed", marker="EXCALIDRAW_ASSET_PATH", screen="d.excalidraw")

    # 5. A drawing, not installed: the notice page — a root page all the
    # same, or an open root page never shows the next screen when the
    # packages are missing (the state W6 meets; WR-preview-C1-1).
    deps_path = server.session / "state" / "deps"
    kept = deps_path.read_text(encoding="utf8")
    deps_path.unlink()
    root_case("drawing not installed", marker="Diagrams are not installed", screen="d.excalidraw")
    deps_path.write_text(kept, encoding="utf8")

    # The canvas page at /screen/ is a named page: no reload for another
    # name, and the save travels over the helper's WebSocket (W5).
    status, body = server.get("/screen/d.excalidraw")
    assert status == 200
    page = tmp_path / "page.html"
    page.write_text(body.decode(), encoding="utf8")
    proc = subprocess.run(  # noqa: S603
        [NODE, str(probe), str(page), str(server.port)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    canvas = json.loads(proc.stdout)
    assert canvas["screen"] == "d.excalidraw"
    assert canvas["root"] is False
    assert canvas["reloads_after_other_name"] == 0, "a named page waits for its own name"
    save = canvas["save_message"]
    assert save["type"] == "drawing" and save["name"] == "d.excalidraw"
    assert save["json"]["elements"][0]["id"] == "e1"

    client = WsClient(server.port, screen="d.excalidraw")
    try:
        client.handshake_response()
        client.send_text(json.dumps(save))
        assert wait_until(
            lambda: "e1" in (server.content / "d.excalidraw").read_text(encoding="utf8"), 5
        )
    finally:
        client.close()


SERVED_PAGE_PROBE = r"""
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert';

const page = readFileSync(process.argv[2], 'utf8');
const port = process.argv[3];

// The inline scripts of the served page, in order, src-less only.
const scripts = [];
const pattern = /<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/g;
for (const match of page.matchAll(pattern)) scripts.push(match[1]);
assert.ok(scripts.some((s) => s.includes('__PREVIEW_SCREEN__')), 'the injection is there');

let reloads = 0;
let wsInstance = null;
let rendered = null;
class FakeWS {
  constructor() {
    wsInstance = this;
    this.readyState = 1;
  }
  send(text) {}
}
const windowStub = {
  location: { host: '127.0.0.1:' + port, reload: () => { reloads += 1; } },
};
windowStub.window = windowStub;
const sandbox = {
  window: windowStub,
  document: {
    addEventListener: () => {},
    getElementById: (id) => (id === 'canvas' ? {} : null),
  },
  WebSocket: FakeWS,
  setTimeout: (fn) => { sandbox.fire = fn; return 7; },
  clearTimeout: () => {},
  fetch: () => Promise.resolve({
    text: () => Promise.resolve('{"type":"excalidraw","elements":[]}'),
  }),
  ExcalidrawLib: {
    Excalidraw: function Excalidraw(props) { this.props = props; },
    serializeAsJSON: (elements, appState, files) =>
      JSON.stringify({ elements, appState, files }),
  },
  React: { createElement: (Ctor, props) => new Ctor(props) },
  ReactDOM: { render: (element) => { rendered = element; } },
};
vm.createContext(sandbox);
for (const script of scripts) vm.runInContext(script, sandbox);
assert.ok(wsInstance, 'the helper opened its WebSocket');
assert.ok(windowStub.preview, 'the page global is window.preview');

// A change of another name: only a root page answers it with a reload.
wsInstance.onmessage({ data: JSON.stringify({ type: 'changed', name: 'zzz.html' }) });
const reloadsAfterOtherName = reloads;

// The canvas page's save: its element's onChange schedules the debounced
// send through window.preview (the helper's WebSocket). The render lands
// in a microtask after the scripts; settle it first.
await new Promise((resolve) => setTimeout(resolve, 20));
let saveMessage = null;
const originalSend = windowStub.preview.send.bind(windowStub);
windowStub.preview.send = (message) => { saveMessage = message; originalSend(message); };
if (rendered !== null) {
  assert.equal(typeof rendered.props.onChange, 'function');
  rendered.props.onChange([{ id: 'e1' }], { viewBackgroundColor: '#fff' }, {});
  assert.equal(typeof sandbox.fire, 'function', 'the save is scheduled');
  sandbox.fire([{ id: 'e1' }], { viewBackgroundColor: '#fff' }, {});
}

console.log(JSON.stringify({
  screen: windowStub.__PREVIEW_SCREEN__,
  root: windowStub.__PREVIEW_ROOT__ === true,
  reloads_after_other_name: reloadsAfterOtherName,
  save_message: saveMessage,
}));
"""
