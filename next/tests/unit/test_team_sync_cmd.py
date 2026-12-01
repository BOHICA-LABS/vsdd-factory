"""``vsdd sync`` the command (plan team-sync 3.6; ``m`` tests)."""

from __future__ import annotations

import io
import json
from pathlib import Path


from tests.unit._team_sync import pair
from vsdd.cli import dispatch


def _run(root, *args: str, home=None) -> tuple[int, str, str]:
    # HOME outside the project: the root walk stops below home, so a HOME
    # equal to the project would hide the project's own .factory from it
    if home is None:
        home = Path(root).parent / "scratch-home"
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), *args], stdout=out, stderr=err, stdin_tty=True,
        environ={"HOME": str(home)},
    )
    return code, out.getvalue(), err.getvalue()


def test_plain_and_twice(tmp_path):
    """m:plain — team off, `vsdd sync` runs the state push in process, exits
    0, and a second call is one more sync."""
    ns = pair(tmp_path, enable_team=False)
    code, out, err = _run(ns.origin, "sync")
    assert code == 0, err
    assert "sync: " in out
    code, out, _ = _run(ns.origin, "sync")
    assert code == 0


def test_json(tmp_path):
    ns = pair(tmp_path, enable_team=False)
    code, out, _ = _run(ns.origin, "sync", "--json")
    data = json.loads(out)
    for key in ("ok", "state", "remote", "head", "pulled", "pushed", "aside",
                "settled", "lost", "hand_edits", "error"):
        assert key in data, key


def test_label_with_team_off_refuses(tmp_path):
    ns = pair(tmp_path, enable_team=False)
    code, _out, err = _run(ns.origin, "sync", "--label", "ada laptop")
    assert code == 2, err
    assert "label" in err.lower()


def test_label_bad_label_refuses(tmp_path):
    ns = pair(tmp_path)
    code, _out, err = _run(ns.origin, "sync", "--label", "x" * 50)
    assert code == 2, err


def test_label_on_a_team_starts_a_job(tmp_path):
    """m:label — team on: the command attaches to the sync job and the
    label lands in the clone record. The job runs detached; the answer
    comes as pending or done."""
    ns = pair(tmp_path)
    assert _run(ns.origin, "sync")[0] == 0  # the switched sync
    code, out, _ = _run(ns.origin, "sync", "--label", "ada laptop", "--wait", "120")
    assert code == 0
    from vsdd.state.clone import clone_read

    deadline = 120.0
    waited = 0.0
    record = clone_read(ns.origin)
    while (record is None or record.get("label") != "ada laptop") and waited < deadline:
        import time

        time.sleep(2)
        waited += 2
        record = clone_read(ns.origin)
    assert record is not None and record["label"] == "ada laptop"


def test_job_later_call_is_not_served_the_old_sync(tmp_path):
    """m:plain's job half / j:later_call through the command: a job that
    ended with nobody attached is never served to a later call, whose sync
    runs again. The first call starts the job detached (``--wait 0``) and
    leaves, so the worker's own self-collection is what marks the record
    (finding WR-team-sync-12: the first call's attacher used to collect
    the result, and the test never met a job nobody had attached to)."""
    ns = pair(tmp_path)
    assert _run(ns.origin, "sync")[0] == 0
    from vsdd.gates.jobs import _lock_held, attach, job_key, store_of
    from vsdd.state.sync import job_spec
    from vsdd.state.store import root_of

    root = root_of(ns.origin)
    spec = job_spec(root, session=None, label="")
    key = job_key(spec.command, spec.subject, spec.commit)
    record_path = store_of(root) / f"{key}.json"
    lock_path = store_of(root) / f"{key}.lock"
    import time

    # The first worker must have left its job lock before the later call can
    # start a job of its own: while the worker is still exiting (its record
    # is done and collected), attach starts no job and answers pending, the
    # nonce never moves, and the test fails at its wait under machine load
    # (finding WR-team-sync-12 part 3). Wait, bounded, then assert it is free.
    deadline = 120.0
    waited = 0.0
    while _lock_held(lock_path) and waited < deadline:
        time.sleep(2)
        waited += 2
    assert not _lock_held(lock_path), lock_path
    # --wait 0: the command starts the job and returns pending at once,
    # attached to nothing. The record's nonce is read before the call, so
    # the wait below is bound to the job this call started.
    nonce_before = json.loads(record_path.read_text()).get("nonce")
    code, _out, err = _run(ns.origin, "sync", "--wait", "0")
    assert code == 0, err
    deadline = 120.0
    waited = 0.0
    first = json.loads(record_path.read_text())
    while not (first.get("nonce") != nonce_before
               and first.get("state") == "done") and waited < deadline:
        time.sleep(2)
        waited += 2
        first = json.loads(record_path.read_text())
    assert first.get("nonce") != nonce_before, (nonce_before, first)
    assert first.get("state") == "done", first
    # nobody attached: the worker's own self-collection marked the record
    assert first.get("collected") is True, first
    outcome = attach(root, spec, wait=60, retry="vsdd sync")
    assert not outcome.pending, outcome
    assert outcome.output.get("state") == "synced", outcome.output
    # a finished self-collecting job is never served again: the record's
    # nonce moved, so a new sync ran for the later call (finding
    # WR-team-sync-12: the exact assertions stood under `if done`)
    second = json.loads(record_path.read_text())
    assert second.get("nonce") != first.get("nonce"), (first.get("nonce"), second.get("nonce"))
    assert second.get("state") == "done" and second.get("collected") is True, second


def test_team_off_notice(tmp_path):
    """Row 7: team use off, the built state push; no clone record appears."""
    ns = pair(tmp_path, enable_team=False)
    _run(ns.origin, "sync")
    from vsdd.state.clone import clone_read

    assert clone_read(ns.origin) is None

def test_reply_reads_the_public_result_builder(monkeypatch, tmp_path):
    """WR-18 — the command's reply is built on the sync module's public
    ``result`` builder; patching it moves the answer (the private
    ``_result`` import would not)."""
    import vsdd.state.sync as sync_module

    seen = {}
    real = sync_module.result

    def spying(state, **fields):
        seen["state"] = state
        return real(state, **fields)

    monkeypatch.setattr(sync_module, "result", spying)
    ns = pair(tmp_path, enable_team=False)
    code, out, err = _run(ns.origin, "sync")
    assert code == 0, err
    assert "sync: " in out
    assert seen.get("state") in ("synced", "off", "no_remote"), seen
