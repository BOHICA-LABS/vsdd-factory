"""T14 to T16: ``vsdd cycle close`` through the dispatcher and through
``bin/vsdd``, the person-only check, and the remedy messages."""

from __future__ import annotations

import io
import json
import os
import pty
import subprocess
from pathlib import Path


from .state_fixtures import CYCLE, make_project, spec_file
from .test_cycles_support import approved_release
from tests.tool_path import with_uv
from vsdd.cli import dispatch
from vsdd.state import cycles, decisions, locks, requests
from vsdd.state.store import write_record

_BIN_VSDD = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "bin" / "vsdd"


def _run(root, *argv, tty=True, caller=None):
    out, err = io.StringIO(), io.StringIO()
    environ = {"HOME": str(root.parent), "PATH": "/usr/bin:/bin", "TERM": "dumb"}
    if caller:
        environ["VSDD_CALLER"] = caller
    code = dispatch.main(
        ["-C", str(root), *argv], stdout=out, stderr=err, stdin_tty=tty, environ=environ
    )
    return code, out.getvalue(), err.getvalue()


def _approve(root, cycle: str) -> None:
    approved_release(root, cycle)
    record = decisions.decision_read(root, f"release@{cycle}")
    record["status"] = "approved"
    write_record(
        root / ".factory" / "cycles" / cycle / "decisions" / "release.json",
        record,
        cap=4_000,
        schema="decision-record",
    )
    subprocess.run(["git", "-C", str(root / ".factory"), "add", "-A"], check=True, capture_output=True)
    subprocess.run(
        [
            "git", "-C", str(root / ".factory"),
            "-c", "user.email=factory@example.test", "-c", "user.name=Factory Test",
            "commit", "-qm", "factory: release",
        ],
        capture_output=True,
        check=True,
    )


def test_t14_command_rows(tmp_path):
    root = make_project(tmp_path)
    hotfix = cycles.cycle_open(
        root, kind="hotfix", title="H", request=requests.request_new(root, title="h", body="h")["id"]
    )
    _approve(root, hotfix["id"])

    # Several candidates and no --cycle: exit 2 (product-1 open, hotfix open).
    code, _out, err = _run(root, "cycle", "close")
    assert code == 2
    assert "--cycle" in err

    # A crashed run (never ended) of the product cycle: its close keeps it
    # with the live-run reason, and afterwards it does not hold the closed
    # cycle as a candidate (only removable targets do).
    crashed = root / ".factory" / "local" / "runs" / "r-crashed" / "run.json"
    crashed.parent.mkdir(parents=True, exist_ok=True)
    crashed.write_text(
        json.dumps(
            {
                "id": "r-crashed", "workflow": "verify", "subject": "", "repository": "",
                "cycle": CYCLE, "session": "sess", "start": "2026-11-26T09:00:00Z",
                "agents": 1, "parent": "", "stories": [], "request": "",
                "amendment": False, "ended": "",
            }
        ),
        encoding="utf-8",
    )

    # The fixture's product cycle closes at the store, freeing its class.
    store_closed = cycles.cycle_close(root, CYCLE, version="0.9.0")
    assert any("the run is live" in line["reason"] for line in store_closed["kept"])

    # 1.4 row 1: exit 0, closed, that cycle only.
    code, out, _err = _run(root, "cycle", "close", "--cycle", hotfix["id"], "--version", "1.0.0")
    assert code == 0
    payload = json.loads(out)
    assert payload["state"] == "closed" and payload["cycle"] == hotfix["id"]
    assert payload["version"] == "1.0.0"
    assert len(payload["archive_commit"]) == 40
    assert payload["closed"] and payload["requests"] == ["CR-001"]  # D7: the named request is done

    # Row 2: the same again — finished, fields unchanged.
    closed_stamp = payload["closed"]
    code, out, _err = _run(root, "cycle", "close", "--cycle", hotfix["id"])
    assert code == 0
    payload = json.loads(out)
    assert payload["state"] == "finished" and payload["closed"] == closed_stamp

    # Row 3: release absent → exit 1 refused; a live lock entry refused.
    fresh = cycles.cycle_open(root, kind="product", title="P2", request="brief", id="prod-two")
    code, out, _err = _run(root, "cycle", "close", "--cycle", fresh["id"], "--version", "2.0")
    assert code == 1
    assert json.loads(out)["state"] == "refused"

    # A live lock entry holds the close: refused, the remedy names the run.
    _approve(root, fresh["id"])
    begun = locks.run_begin(
        root, scope="run", workflow="verify", subject="", session="someone",
        cycle=fresh["id"],
    )
    assert begun["ok"]
    code, out, _err = _run(root, "cycle", "close", "--cycle", fresh["id"], "--version", "2.0")
    assert code == 1
    payload = json.loads(out)
    assert payload["state"] == "refused"
    assert "vsdd lock release --force" in payload["error"]

    # No --cycle and no candidate: exit 1, state none. A project with no
    # cycle at all comes from the bare builder.
    from ._repo import make_project as make_bare

    empty = make_bare(tmp_path / "empty")
    code, out, _err = _run(empty, "cycle", "close")
    assert code == 1
    assert json.loads(out)["state"] == "none"

    # An open cycle and no --version: exit 2 with the version remedy.
    code, _out, err = _run(root, "cycle", "close", "--cycle", fresh["id"])
    assert code == 2
    assert "--version" in err

    # Approved, then a commit on the ref: still closes (the stored status is
    # read, never the computed one). prod-two closes at the store first, to
    # free the class, and the live lock is released as the remedy says.
    _run(root, "lock", "release", "--force")
    # Entries of local/runs the run store did not write: a stray file, a
    # safe-named file and a directory that is no run id. The unfinished read
    # behind the candidates walks them without reading blind, so the plain
    # command still finds its one candidate (WR-cycles-3).
    (root / ".factory" / "local" / "runs" / ".DS_Store").write_text("stray", encoding="utf-8")
    (root / ".factory" / "local" / "runs" / "notes.txt").write_text("stray", encoding="utf-8")
    (root / ".factory" / "local" / "runs" / "old copy").mkdir(exist_ok=True)
    # Without --cycle the one candidate is prod-two: product-1's crashed run
    # does not hold it, so the plain command closes and exits 0.
    code, out, err = _run(root, "cycle", "close", "--version", "2.1")
    assert code == 0, (out, err)
    assert json.loads(out)["cycle"] == fresh["id"]
    cycles.cycle_close(root, fresh["id"], version="2.0")
    prod = cycles.cycle_open(root, kind="product", title="P3", request="brief", id="prod-three")
    _approve(root, prod["id"])
    spec_file(root, "specs/product/late.md", "# Late\n")
    code, _out, err = _run(root, "cycle", "close", "--cycle", prod["id"], "--version", "3.0")
    assert code == 0, err

    # D39: a spec decision settled drop closes a never-released cycle.
    drop = cycles.cycle_open(root, kind="product", title="P4", request="brief", id="prod-four")
    from vsdd.state import digests

    digest, files = digests.spec_digest(root)
    decisions.decision_open(
        root, cycle="prod-four", kind="spec", packet="The spec.", digest=digest, files=files
    )
    decisions.settle_decision(root, "spec@prod-four", "drop", [], "", None)
    code, _out, err = _run(root, "cycle", "close", "--cycle", drop["id"], "--version", "4.0")
    assert code == 0, err

    # A release decision that exists but is open: exit 1 (the D6 row refuses;
    # T14's break: the close must not exit 0 while the release is open).
    held = cycles.cycle_open(root, kind="product", title="P5", request="brief", id="prod-five")
    approved_release(root, held["id"])  # opened, stored status open
    code, out, _err = _run(root, "cycle", "close", "--cycle", held["id"], "--version", "5.0")
    assert code == 1, out
    assert json.loads(out)["state"] == "refused"

    # The same open release with a spec decision settled drop: either row of
    # _CLOSABLE closes (D39's row is not hidden by the open release).
    digest, files = digests.spec_digest(root)
    decisions.decision_open(
        root, cycle="prod-five", kind="spec", packet="The spec.", digest=digest, files=files
    )
    decisions.settle_decision(root, "spec@prod-five", "drop", [], "", None)
    code, out, err = _run(root, "cycle", "close", "--cycle", held["id"], "--version", "5.0")
    assert code == 0, err

    # A release decision held in revise: exit 1 too.
    revise = cycles.cycle_open(root, kind="product", title="P6", request="brief", id="prod-six")
    approved_release(root, revise["id"])
    release_record = decisions.decision_read(root, f"release@{revise['id']}")
    release_record["status"] = "revise"
    write_record(
        root / ".factory" / "cycles" / revise["id"] / "decisions" / "release.json",
        release_record,
        cap=4_000,
        schema="decision-record",
    )
    code, out, _err = _run(root, "cycle", "close", "--cycle", revise["id"], "--version", "6.0")
    assert code == 1, out
    assert json.loads(out)["state"] == "refused"

    # Not a cycle id: a usage error, exit 2, never 'internal error'.
    code, _out, err = _run(root, "cycle", "close", "--cycle", "../x")
    assert code == 2, err
    assert "not a cycle id" in err

    # A hub closes as in a single project (hub-state's 3.9): the same
    # candidates, the same answers.
    from ._repo import set_keys

    set_keys(root, "project", layout="hub")
    code, _out, err = _run(root, "cycle", "close", "--cycle", drop["id"])
    assert code == 0, (err, _out)  # the built answer: no hub refusal


def test_t15_person_only(tmp_path):
    root = make_project(tmp_path)
    assert _BIN_VSDD.is_file(), "the launcher bin/vsdd is shipped with the plugin"
    environ = {"HOME": str(root.parent), "PATH": with_uv("/usr/bin:/bin"), "TERM": "dumb"}
    _approve(root, CYCLE)
    before = (root / ".factory" / "cycles" / CYCLE / "cycle.json").read_bytes()

    # VSDD_CALLER set: exit 2, tree unchanged. The call carries --version, so
    # exit 2 can only be the person check, never a missing version.
    proc = subprocess.run(
        [_BIN_VSDD, "-C", str(root), "cycle", "close", "--cycle", CYCLE, "--version", "0.5.0"],
        capture_output=True, text=True,
        env={**environ, "VSDD_CALLER": "implementer"}, stdin=subprocess.DEVNULL,
    )
    assert proc.returncode == 2, proc.stderr
    assert "only a person" in proc.stderr
    assert (root / ".factory" / "cycles" / CYCLE / "cycle.json").read_bytes() == before

    # Standard input closed (no terminal): exit 2, tree unchanged.
    proc = subprocess.run(
        [_BIN_VSDD, "-C", str(root), "cycle", "close", "--cycle", CYCLE, "--version", "0.5.0"],
        capture_output=True, text=True, env=environ, stdin=subprocess.DEVNULL,
    )
    assert proc.returncode == 2, proc.stderr
    assert (root / ".factory" / "cycles" / CYCLE / "cycle.json").read_bytes() == before

    # With a terminal on standard input it closes.
    master, slave = pty.openpty()
    try:
        proc = subprocess.run(
            [_BIN_VSDD, "-C", str(root), "cycle", "close", "--cycle", CYCLE,
             "--version", "0.5.0"],
            capture_output=True, text=True, env=environ, stdin=slave,
        )
    finally:
        os.close(master)
        os.close(slave)
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout)["state"] == "closed"


def test_t16_remedy_messages(tmp_path):
    root = make_project(tmp_path)
    cycles.cycle_close(root, CYCLE, version="0.9.0")  # free the product class
    hotfix = cycles.cycle_open(
        root, kind="hotfix", title="H", request=requests.request_new(root, title="h", body="h")["id"]
    )
    _approve(root, hotfix["id"])

    # The version remedy message, then its command, works.
    code, _out, err = _run(root, "cycle", "close", "--cycle", hotfix["id"])
    assert code == 2
    assert "give the released version: vsdd cycle close --cycle" in err
    assert "--version <version>" in err
    code, out, _err = _run(
        root, "cycle", "close", "--cycle", hotfix["id"], "--version", "1.0.0"
    )
    assert code == 0
    assert json.loads(out)["state"] == "closed"

    # The live-lock remedy message, then its command, works.
    fresh = cycles.cycle_open(root, kind="product", title="P2", request="brief", id="prod-two")
    _approve(root, fresh["id"])
    begun = locks.run_begin(
        root, scope="run", workflow="verify", subject="", session="someone",
        cycle=fresh["id"],
    )
    assert begun["ok"]
    code, out, _err = _run(root, "cycle", "close", "--cycle", fresh["id"], "--version", "2.0")
    assert code == 1
    payload = json.loads(out)
    assert "a run is live" in payload["error"]
    assert payload["error"].endswith("vsdd lock release --force")
    # A live run holds the lock: the close still refuses.
    code, _out, _err = _run(root, "cycle", "close", "--cycle", fresh["id"], "--version", "2.0")
    assert code == 1
    # The remedy command, forced, releases; the close then works.
    code, _out, err = _run(root, "lock", "release", "--force")
    assert code == 0, err
    code, out, _err = _run(root, "cycle", "close", "--cycle", fresh["id"], "--version", "2.0")
    assert code == 0
    assert json.loads(out)["state"] == "closed"

    # A second close finishes: fields unchanged.
    code, out, _err = _run(root, "cycle", "close", "--cycle", fresh["id"])
    assert code == 0
    assert json.loads(out)["state"] == "finished"
