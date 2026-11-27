"""X3: the real spike ledger releases a settlement's request
(promise P6, RESOLUTIONS-state.md section 3).

Runs only on a stack that holds seam 1, ``registers-spikes`` and
``cycles``. The spike commands run as ``registers-spikes`` 3.1 gives them:
``spike open --run <id> --name <name>`` (a named spike's entrance is the run
-- the plan's one reading of "--name takes --run alone") and ``spike close
--name <name> --json-file <path>`` with a complete ``spike-finding``; the
runner's caller marker is written where the hook runner writes them.
"""

from __future__ import annotations

import contextlib
import json
import subprocess
import uuid

from tests.unit.state_fixtures import make_project
from vsdd.cli import dispatch
from vsdd.state import cycles, requests
from vsdd.state.store import StoreRefused, write_record

_SETTLED = "2026-01-01T10:00:00Z"
_LATER = "2030-01-01T00:00:00Z"


class _Out:
    def write(self, text: str) -> None:
        pass

    def flush(self) -> None:
        pass


def _settled_blocked(name: str, settled: str = _SETTLED) -> dict:
    return {
        "id": "blocked",
        "kind": "blocked",
        "status": "approved",
        "choice": "open-spike",
        "values": {"name": name},
        "note": "",
        "digest": "0123456789abcdef",
        "opened": "2025-12-20T10:00:00Z",
        "settled": settled,
    }


@contextlib.contextmanager
def _p4_promised():
    """Promise P4 stood in until ``catalogue`` lands it, exactly as the
    registers-spikes tests stand it in: the compiled
    ``[spike-ledger-entry]`` row's ``verdict`` gains a last value ``""``,
    which makes the key optional (an entry opens with no verdict). Derived
    from the row as it stands, so the landed row makes this a no-op."""
    from vsdd.state import artifacts

    kind = artifacts.registry().kinds["spike-ledger-entry"]
    saved_fm = dict(kind.fm_spec)
    saved_required = artifacts._required_key_missing
    cell = [value for value in saved_fm.get("verdict", []) if value != ""]
    if "" not in cell:
        cell = [*cell, ""]
    kind.fm_spec = {**saved_fm, "verdict": cell}

    def optional_when_empty(kind_, key: str) -> bool:
        cell_ = (kind_.fm_spec or {}).get(key)
        if isinstance(cell_, list):
            return "" not in cell_
        return saved_required(kind_, key)

    artifacts._required_key_missing = optional_when_empty
    try:
        yield kind
    finally:
        kind.fm_spec = saved_fm
        artifacts._required_key_missing = saved_required


def _marker(root, agent_id: str = "a-runner") -> str:
    """One caller marker of a spike runner, written where the hook runner
    writes them (the shipped ``caller-marker`` shape)."""
    key = uuid.uuid4().hex
    value = {
        "v": 1,
        "key": key,
        "session_id": "sess-x3",
        "agent_id": agent_id,
        "agent_type": "vsdd-factory:spike-runner",
        "cwd": str(root),
        "ts": "2026-11-26T00:00:00.000Z",
    }
    path = root / ".factory" / "local" / "hooks" / "calls" / f"{key}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")
    return key


def _spike(root, *argv, caller_key: str):
    """One ``vsdd spike`` call through the dispatcher; returns (code, reply)."""
    out_stream, err = _Out(), _Out()
    printed: list[str] = []

    class Tee:
        def write(self, text: str) -> None:
            printed.append(text)
            out_stream.write(text)

        def flush(self) -> None:
            out_stream.flush()

    code = dispatch.main(
        ["-C", str(root), *argv],
        stdout=Tee(),
        stderr=err,
        stdin_tty=True,
        environ={"HOME": str(root.parent), "VSDD_CALLER": caller_key},
    )
    text = "".join(printed).strip()
    value = json.loads(text) if text else {}
    return code, value


def test_x3_spike_ledger_releases(tmp_path):
    root = make_project(tmp_path)
    from vsdd.state import runs, spikes

    # settlement_wants holds both units to the same names: those the real
    # ``vsdd spike open --name`` refuses are bad_name here, the rest pass.
    assert spikes.NAME_RE.fullmatch("profile-cache")
    for bad in ("a.b", "with space", "a" * 49):
        assert spikes.NAME_RE.fullmatch(bad) is None
        try:
            requests.settlement_wants("blocked", "open-spike", {"name": bad})
            raised = ""
        except StoreRefused as exc:
            raised = exc.code
        assert raised == "bad_name", bad

    caller_key = _marker(root)

    def run(*argv):
        code, value = _spike(root, *argv, caller_key=caller_key)
        return code, value

    # The spike worktree, made as registers-spikes fact 5 gives it: the open
    # attaches to it.
    head = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()
    subprocess.run(
        [
            "git", "-C", str(root), "worktree", "add", "-q", "-b",
            "spike/profile-cache", ".worktrees/spike-profile-cache", head,
        ],
        check=True, capture_output=True,
    )

    # The blocked decision is settled open-spike; its request is active.
    decision_dir = root / ".factory" / "cycles" / "product-1" / "decisions"
    decision_dir.mkdir(parents=True, exist_ok=True)
    write_record(
        decision_dir / "blocked.json",
        _settled_blocked("profile-cache"),
        cap=4_000,
        schema="decision-record",
    )
    (decision_dir / "blocked.md").write_text("Why: slow.\n", encoding="utf-8")
    ids = requests.requests_reconcile(root, "product-1")
    assert len(ids) == 1
    spike_request = requests.request_read(root, ids[0])
    assert spike_request["kind"] == "spike" and spike_request["status"] == "active"

    # The real commands open and close the ledger entry of that name. The
    # entrance is the live run the spike workflow opened.
    begun = runs.run_open(
        root, workflow="spike", cycle="", session="sess-x3",
        request="Does the fold hold?", parent="",
    )
    with _p4_promised():
        code, reply = run("spike", "open", "--run", begun["id"], "--name", "profile-cache")
        assert code == 0, reply
        assert reply["state"] == "opened", reply
        entry_id = reply["entry"]["id"]

        # An open entry holds no verdict: the request stays active.
        assert requests.requests_reconcile(root, "product-1") == []
        assert requests.request_read(root, spike_request["id"])["status"] == "active"

        finding = {
            "ledger_id": entry_id,
            "question": "Does the fold hold?",
            "verdict": "answered",
            "answer": "it holds",
            "method": "read the source",
            "evidence": ["one line of evidence"],
            "confidence": 0.9,
            "cached": False,
        }
        finding_path = root / "finding.json"
        finding_path.write_text(json.dumps(finding), encoding="utf-8")
        code, reply = run("spike", "close", "--name", "profile-cache",
                          "--json-file", str(finding_path))
        assert code == 0, reply
        assert reply["state"] == "closed", reply
    entry = spikes.named_entry(root, "profile-cache")
    assert entry and entry["verdict"] and entry["recorded"]
    # Recorded after the request was received: done (D10).
    ids = requests.requests_reconcile(root, "product-1")
    assert ids == [spike_request["id"]]
    assert requests.request_read(root, spike_request["id"])["status"] == "done"

    # A closed entry of the same name recorded BEFORE the request's received
    # stamp releases nothing: a second settlement whose settled stamp is
    # later than the entry's recorded makes a fresh request, active, and the
    # older verdict never makes it done.
    write_record(
        decision_dir / "blocked.json",
        _settled_blocked("profile-cache", settled=_LATER),
        cap=4_000,
        schema="decision-record",
    )
    ids = requests.requests_reconcile(root, "product-1")
    assert len(ids) == 1 and ids[0] != spike_request["id"]
    fresh = requests.request_read(root, ids[0])
    assert fresh["kind"] == "spike" and fresh["status"] == "active"
    assert fresh["received"] == _LATER
    with _p4_promised():
        # A second runner attaches to the reopened entry, from a fresh run:
        # the limits of [[config:spikes]] are per run.
        begun_again = runs.run_open(
            root, workflow="spike", cycle="", session="sess-x3",
            request="Does the fold hold?", parent="",
        )
        code, reply = run("spike", "open", "--run", begun_again["id"], "--name", "profile-cache")
        assert code == 0, reply
        assert reply["state"] == "opened", reply
    assert requests.requests_reconcile(root, "product-1") == []
    assert requests.request_read(root, fresh["id"])["status"] == "active"

    # The cycle never opened a second time; the standing records stand.
    record = cycles.cycle_read(root, "product-1")
    assert record is not None and record["id"] == "product-1"
