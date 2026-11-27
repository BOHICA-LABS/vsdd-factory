"""T4 to T7: ``cycle_close``'s table through the real flush, the destructive
prunes A1 to A3, the kill recovery, and the standing prune D8."""

from __future__ import annotations

import datetime as dt
import io
import json
import subprocess
import threading

import pytest

from .state_fixtures import CYCLE, make_project, spec_file
from vsdd.state import cycles, decisions, requests
from vsdd.state.store import StoreRefused, write_record

NOW = "2026-11-26T12:00:00Z"


def _close_command(root, *argv) -> tuple[int, str, str]:
    """One ``vsdd cycle close`` through the dispatcher, as a person at a
    terminal; returns (exit code, stdout, stderr)."""
    from vsdd.cli import dispatch

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), *argv],
        stdout=out,
        stderr=err,
        stdin_tty=True,
        environ={"HOME": str(root.parent), "PATH": "/usr/bin:/bin", "TERM": "dumb"},
    )
    return code, out.getvalue(), err.getvalue()


def _now_plus(seconds: int) -> str:
    moment = dt.datetime(2026, 11, 26, 12, 0, 0) + dt.timedelta(seconds=seconds)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def _settled_ago(days: int, extra_seconds: int = 0) -> str:
    moment = dt.datetime(2026, 11, 26, 12, 0, 0) - dt.timedelta(
        days=days, seconds=-extra_seconds
    )
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def _write(root, rel: str, text: str):
    path = root / ".factory" / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _commit_state(root) -> None:
    subprocess.run(["git", "-C", str(root / ".factory"), "add", "-A"], check=True)
    subprocess.run(
        [
            "git", "-C", str(root / ".factory"),
            "-c", "user.email=factory@example.test", "-c", "user.name=Factory Test",
            "commit", "-qm", "factory: work",
        ],
        capture_output=True,  # "nothing to commit" is fine
        check=True,
    ) if subprocess.run(
        ["git", "-C", str(root / ".factory"), "diff", "--cached", "--quiet"],
        capture_output=True,
    ).returncode != 0 else None


def _request(root) -> str:
    from vsdd.state import requests

    return requests.request_new(root, title="a change", body="Change.")["id"]


def _release_approved(root, cycle: str) -> None:
    from .test_cycles_support import approved_release

    approved_release(root, cycle)
    record = decisions.decision_read(root, f"release@{cycle}")
    record["status"] = "approved"
    write_record(
        root / ".factory" / "cycles" / cycle / "decisions" / "release.json",
        record,
        cap=4_000,
        schema="decision-record",
    )
    _commit_state(root)


def _run_record(root, run: str, cycle: str, ended: str) -> None:
    record = {
        "id": run, "workflow": "verify", "subject": "",
        "repository": "", "cycle": cycle, "session": "sess-1",
        "start": "2026-11-26T10:00:00Z", "agents": 1, "parent": "",
        "stories": [], "request": "", "amendment": False, "ended": ended,
    }
    _write(root, f"local/runs/{run}/run.json", json.dumps(record))


def test_t4_close_table_through_real_flush(tmp_path):
    root = make_project(tmp_path)
    tracked = spec_file(root, f"demo/{CYCLE}/run.txt", "demo\n")

    # A hotfix beside the product cycle, its request activated but not yet
    # committed: the close's opening flush commits it, so the archive commit
    # names a commit the request state is part of.
    hotfix_request = requests.request_new(root, title="hotfix", body="hotfix work")
    cycles.cycle_open(root, kind="hotfix", title="H", request=hotfix_request["id"])
    assert (root / ".factory" / "requests" / f"{hotfix_request['id']}.md").exists()

    closed = cycles.cycle_close(root, CYCLE, version="1.2.3", now=NOW)
    assert closed["state"] == "closed"
    assert closed["record"]["version"] == "1.2.3"
    assert closed["record"]["closed"] == NOW
    assert len(closed["record"]["archive_commit"]) == 40
    assert closed["flush"] == "committed"
    assert closed["error"] == ""

    # The archive commit holds the pruned file: git show prints it.
    shown = subprocess.run(
        [
            "git", "-C", str(root / ".factory"), "show",
            f"{closed['record']['archive_commit']}:demo/{CYCLE}/run.txt",
        ],
        capture_output=True, text=True, check=True,
    )
    assert "demo" in shown.stdout
    # The archive commit is after the opening flush: the activated request's
    # file is in it, with the status the close set.
    request_in_archive = subprocess.run(
        [
            "git", "-C", str(root / ".factory"), "show",
            f"{closed['record']['archive_commit']}:requests/{hotfix_request['id']}.md",
        ],
        capture_output=True, text=True, check=True,
    )
    assert 'status: "active"' in request_in_archive.stdout

    # A second close leaves cycle.json byte for byte.
    record_path = root / ".factory" / "cycles" / CYCLE / "cycle.json"
    before = record_path.read_bytes()

    # D7's other half: a second request the cycle's record does not name but
    # that is active in the cycle is dropped at the close. It is accepted
    # first: active, in this cycle, it reads back as any live request would.
    other = requests.request_new(root, title="side", body="side work")
    requests.request_set(root, other["id"], status="active", cycle=CYCLE)
    assert requests.request_read(root, other["id"])["status"] == "active"

    again = cycles.cycle_close(root, CYCLE)
    assert again["state"] == "finished"
    assert record_path.read_bytes() == before
    assert other["id"] in again["requests"]
    assert requests.request_read(root, other["id"])["status"] == "dropped"

    # Refusals, with the accepted same input first.
    with pytest.raises(StoreRefused) as exc:
        cycles.cycle_close(root, "no-cycle")
    assert exc.value.code == "unknown_cycle"
    with pytest.raises(StoreRefused) as exc:
        cycles.cycle_close(root, "_standing")
    assert exc.value.code == "bad_cycle_id"

    fresh = cycles.cycle_open(root, kind="product", title="P2", request="brief")
    with pytest.raises(StoreRefused) as exc:
        cycles.cycle_close(root, fresh["id"])  # open and no version
    assert exc.value.code == "version_required"

    # The state unmounted: the opening flush fails and no field is written.
    (root / ".factory" / ".git").unlink()
    with pytest.raises(StoreRefused) as exc:
        cycles.cycle_close(root, fresh["id"], version="0.2.0")
    assert exc.value.code == "flush_failed"
    record = cycles.cycle_read(root, fresh["id"])
    assert "closed" not in record
    del tracked


def test_t5_prunes_a1_a2_a3(tmp_path, monkeypatch):
    root = make_project(tmp_path)
    hotfix = cycles.cycle_open(root, kind="hotfix", title="H", request=_request(root))

    # Whole, the happy proof: a committed demo directory and an ended run.
    spec_file(root, f"demo/{CYCLE}/whole.txt", "demo\n")
    _run_record(root, "r-20261126-1000-ab", CYCLE, ended="2026-11-26T11:00:00Z")
    _run_record(root, "r-20261126-1001-ab", CYCLE, ended="")  # live
    _run_record(root, "r-20261126-1002-ab", hotfix["id"], ended="2026-11-26T11:00:00Z")
    _commit_state(root)
    _release_approved(root, CYCLE)

    closed = cycles.cycle_close(root, CYCLE, version="1.0.0", now=NOW)
    assert closed["state"] == "closed"
    assert f".factory/demo/{CYCLE}" in closed["pruned"]
    assert ".factory/local/runs/r-20261126-1000-ab" in closed["pruned"]
    assert not (root / ".factory" / "demo" / CYCLE).exists()
    assert not (root / ".factory" / "local" / "runs" / "r-20261126-1000-ab").exists()
    # A live run and another cycle's run stay.
    assert (root / ".factory" / "local" / "runs" / "r-20261126-1001-ab").exists()
    assert (root / ".factory" / "local" / "runs" / "r-20261126-1002-ab").exists()
    assert any("the run is live" in line["reason"] for line in closed["kept"]), closed["kept"]

    # Failing proofs, each kept with its reason. The next cycle's demo holds
    # an ignored file (the only survivor of the opening flush), under a
    # directory named with a space and an accent, and a linked directory.
    second = cycles.cycle_open(root, kind="product", title="P2", request="brief", id="prod-two")
    spec_file(root, f"demo/{second['id']}/sp ace é/AC-1.txt", "tracked\n")
    spec_file(root, f"demo/{second['id']}/.gitignore", "AC 1 é.txt\nign*.txt\n")
    spec_file(root, f"demo/{second['id']}/committed.txt", "committed\n")
    _write(root, f"demo/{second['id']}/sp ace é/AC 1 é.txt", "ignored\n")
    _write(root, f"demo/{second['id']}/ign-ored.txt", "ignored\n")
    holdout = root / ".factory" / "holdout" / "evaluations" / second["id"]
    holdout.parent.mkdir(parents=True, exist_ok=True)
    holdout.symlink_to(root / ".factory" / "demo", target_is_directory=True)
    _release_approved(root, second["id"])

    result = cycles.cycle_close(root, second["id"], version="2.0.0", now=NOW)
    assert result["state"] == "closed"
    kept = {(line["path"], line["reason"]) for line in result["kept"]}
    assert any(path == f".factory/demo/{second['id']}" for path, _ in kept), kept
    # The ignored file under `sp ace é/` is named exactly in the kept line:
    # the accented path as git's -z output spells it, unquoted (WR-cycles-10;
    # break: dropping -z, which makes git quote the path and lose the
    # accents).
    assert any(
        "ignored" in reason and "sp ace é/AC 1 é.txt" in reason for _, reason in kept
    ), kept
    assert any("not a real directory" in reason for _, reason in kept), kept
    assert (root / ".factory" / "demo" / second["id"]).exists()
    assert (root / ".factory" / "demo" / second["id"] / "sp ace é" / "AC 1 é.txt").exists()
    assert holdout.is_symlink()  # the linked target is left in place

    # The kept demo directory does not hold the closed cycle: prod-two is
    # finished, so the hotfix — approved now — is the command's one candidate
    # and `vsdd cycle close --version` without --cycle closes it (WR-cycles-2;
    # counting any existing directory would put prod-two back among the
    # candidates and exit 2).
    assert second["id"] not in cycles.cycles_unfinished(root)
    _release_approved(root, hotfix["id"])
    code, out, err = _close_command(root, "cycle", "close", "--version", "1.0.0")
    assert code == 0, (out, err)
    assert cycles.cycle_read(root, hotfix["id"]).get("closed")

    # A corrupt run record: none of that kind is pruned, kept says why.
    _write(root, "local/runs/r-corrupt/run.json", "{ not json")
    _commit_state(root)
    third = cycles.cycle_open(root, kind="maintenance", title="M", request=_request(root))
    _run_record(root, "r-20261126-1100-ab", third["id"], ended="2026-11-26T11:30:00Z")
    _commit_state(root)
    result = cycles.cycle_close(root, third["id"], version="2.1.0", now=NOW)
    assert result["state"] == "closed"
    assert result["pruned"] == [] or all(
        "local/runs" not in path for path in result["pruned"]
    ), result["pruned"]
    assert any("does not validate" in line["reason"] for line in result["kept"]), result["kept"]
    assert (root / ".factory" / "local" / "runs" / "r-20261126-1100-ab").exists()
    _commit_state(root)

    # Entries of local/runs the run store did not write: a stray file and a
    # directory whose name is no run id. Neither raises; the close ends
    # closed, the refused name gets a kept line, the stray file is skipped,
    # and the cycle's own removable run is still pruned. The corrupt record
    # of the block above is gone first: it would hold every run back (5.1).
    import shutil

    shutil.rmtree(root / ".factory" / "local" / "runs" / "r-corrupt")
    _write(root, "local/runs/.DS_Store", "stray")
    # A stray file whose name safe_segment accepts: without the walk's
    # directory test, reading its run.json poisons the whole run walk
    # (WR-cycles-3).
    _write(root, "local/runs/notes.txt", "stray notes")
    (root / ".factory" / "local" / "runs" / "old copy").mkdir(parents=True, exist_ok=True)
    fifth = cycles.cycle_open(
        root, kind="feature", title="F5", request=_request(root), id="fifth"
    )

    # A3's closures: a subject-less one (the plan closure among them), a
    # subject _standing holds too, a subject with no evidence directory, and
    # a subject whose evidence is a link.
    cycles.closure_update(root, fifth["id"], "plan", "", lambda record: None)
    for workflow, subject in (("story", "alpha"), ("story", "beta"), ("story", "gamma"),
                              ("story", "delta"), ("story", "epsilon")):
        cycles.closure_update(root, fifth["id"], workflow, subject, lambda record: None)
    cycles.closure_update(root, "_standing", "story", "beta", lambda record: None)
    # A subject an OPEN cycle holds a closure of too: its evidence is kept
    # with the open-holder reason (WR-cycles-9). The hotfix closed above, so
    # a fresh one stands open beside the closing cycle.
    supporter = cycles.cycle_open(root, kind="hotfix", title="HS", request=_request(root))
    cycles.closure_update(root, supporter["id"], "story", "epsilon", lambda record: None)
    for subject in ("alpha", "beta", "epsilon"):
        (root / ".factory" / "local" / "evidence" / subject).mkdir(
            parents=True, exist_ok=True
        )
        _write(root, f"local/evidence/{subject}/g.json", '{"at": "now"}')
    # delta's evidence directory is a link to another directory.
    (root / ".factory" / "local" / "evidence" / "linked").mkdir(parents=True, exist_ok=True)
    _write(root, "local/evidence/linked/g.json", '{"at": "now"}')
    delta_evidence = root / ".factory" / "local" / "evidence" / "delta"
    delta_evidence.symlink_to(
        root / ".factory" / "local" / "evidence" / "linked", target_is_directory=True
    )
    del delta_evidence

    _run_record(root, "r-20261126-1200-ab", fifth["id"], ended="2026-11-26T12:00:00Z")
    _commit_state(root)
    result = cycles.cycle_close(root, fifth["id"], version="2.3.0", now=NOW)
    assert result["state"] == "closed", result["error"]
    assert ".factory/local/runs/r-20261126-1200-ab" in result["pruned"], result["kept"]
    assert (root / ".factory" / "local" / "runs" / "notes.txt").exists()  # the stray file stays
    kept = {(line["path"], line["reason"]) for line in result["kept"]}
    assert any("old copy" in path for path, _ in kept), kept
    assert not (root / ".factory" / "local" / "evidence" / "alpha").exists()
    assert ".factory/local/evidence/alpha" in result["pruned"]
    # A subject _standing holds a closure of: kept, not dropped (P18).
    assert (root / ".factory" / "local" / "evidence" / "beta").exists()
    assert any(
        path == ".factory/local/evidence/beta" and "_standing" in reason
        for path, reason in kept
    ), kept
    # A subject an open cycle (the hotfix) holds a closure of: kept too.
    assert (root / ".factory" / "local" / "evidence" / "epsilon").exists()
    assert any(
        path == ".factory/local/evidence/epsilon" and "open" in reason
        for path, reason in kept
    ), kept
    # A subject with no evidence directory is listed neither way.
    assert not any("gamma" in path for path in result["pruned"] + [p for p, _ in kept])
    # A linked evidence directory is kept with its reason, not an OSError.
    assert any(
        path == ".factory/local/evidence/delta" and "link" in reason
        for path, reason in kept
    ), kept
    assert (root / ".factory" / "local" / "evidence" / "delta").exists()

    # A git refusal on the status call: the demo directory is kept with the
    # refusal as its reason — no "holds uncommitted" claim, which nothing
    # then knows (WR-cycles-C2-2; break: reading a refusal as an empty
    # status, which is a committed tree) — and the cycle is not unfinished.
    refused = cycles.cycle_open(
        root, kind="feature", title="GR", request=_request(root), id="gr-cycle"
    )
    spec_file(root, f"demo/{refused['id']}/g.txt", "committed\n")
    _commit_state(root)
    _release_approved(root, refused["id"])
    real_git_output = cycles._git_output

    def refused_status(project, *args):
        if args and args[0] == "status":
            raise StoreRefused("git_failed", "the status call is refused")
        return real_git_output(project, *args)

    monkeypatch.setattr(cycles, "_git_output", refused_status)
    result = cycles.cycle_close(root, refused["id"], version="2.6.0", now=NOW)
    assert result["state"] == "closed"
    kept = {(line["path"], line["reason"]) for line in result["kept"]}
    assert any(
        path == f".factory/demo/{refused['id']}"
        and reason.startswith("git would not report on it")
        for path, reason in kept
    ), kept
    assert (root / ".factory" / "demo" / refused["id"]).exists()
    assert refused["id"] not in cycles.cycles_unfinished(root)
    monkeypatch.undo()
    # With the status call answered the same directory is pruned: the kept
    # line above was the refusal, not the directory's contents.
    finished = cycles.cycle_close(root, refused["id"])
    assert finished["state"] == "finished"
    assert f".factory/demo/{refused['id']}" in finished["pruned"], finished["kept"]

    # Pruning off: nothing is pruned at all.
    from ._repo import set_keys

    set_keys(root, "state", prune_closed_cycles=False)
    fourth = cycles.cycle_open(root, kind="feature", title="F", request=_request(root))
    spec_file(root, f"demo/{fourth['id']}/m.txt", "demo\n")
    result = cycles.cycle_close(root, fourth["id"], version="2.2.0", now=NOW)
    assert result["pruned"] == []
    assert (root / ".factory" / "demo" / fourth["id"]).exists()

    # A factory.toml that does not load: the prune is skipped with a kept
    # line. The close path refuses at its opening flush first (probe P4), so
    # the finish path is where the kept line shows.
    set_keys(root, "state", prune_closed_cycles=True)
    sixth = cycles.cycle_open(root, kind="feature", title="F6", request=_request(root))
    spec_file(root, f"demo/{sixth['id']}/x.txt", "x\n")
    result = cycles.cycle_close(root, sixth["id"], version="2.4.0", now=NOW)
    assert result["state"] == "closed"
    (root / ".factory" / "factory.toml").write_text("{ not toml", encoding="utf-8")
    again = cycles.cycle_close(root, sixth["id"])
    assert again["state"] == "finished"
    assert any(
        line["path"] == ".factory/factory.toml" and "pruning skipped" in line["reason"]
        for line in again["kept"]
    ), again["kept"]


def test_t6_kill_recovery_lists_unfinished(tmp_path, monkeypatch):
    root = make_project(tmp_path)
    from vsdd.state import requests

    _release_approved(root, CYCLE)
    request = requests.request_new(root, title="later", body="later work")
    second = cycles.cycle_open(root, kind="hotfix", title="H", request=request["id"])
    # The product cycle closes cleanly; the recovery below rides the hotfix.
    cycles.cycle_close(root, CYCLE, version="0.9.0")
    _release_approved(root, second["id"])
    spec_file(root, f"demo/{second['id']}/d.txt", "demo\n")

    def boom(*args, **kwargs):
        raise RuntimeError("killed")

    # Kill after write 2 (the close fields): the request step raises.
    monkeypatch.setattr("vsdd.state.requests.request_set", boom)
    with pytest.raises(RuntimeError):
        cycles.cycle_close(root, second["id"], version="1.1.0", now=NOW)
    monkeypatch.undo()
    assert second["id"] in cycles.cycles_unfinished(root)
    finished = cycles.cycle_close(root, second["id"])
    assert finished["state"] == "finished"
    assert second["id"] not in cycles.cycles_unfinished(root)

    # Kill at write 5 (local runs): a run directory removal raises.
    fourth = cycles.cycle_open(root, kind="maintenance", title="M", request=_request(root))
    _run_record(root, "r-20261126-1100-ab", fourth["id"], ended="2026-11-26T11:30:00Z")
    _commit_state(root)
    monkeypatch.setattr("vsdd.state.cycles._rmtree", boom)
    with pytest.raises(RuntimeError):
        cycles.cycle_close(root, fourth["id"], version="1.4.0", now=NOW)
    monkeypatch.undo()
    assert fourth["id"] in cycles.cycles_unfinished(root)
    finished = cycles.cycle_close(root, fourth["id"])
    assert finished["state"] == "finished"
    assert fourth["id"] not in cycles.cycles_unfinished(root)

    # A kill after cycle_open's write 1: the cycle is open, its request still
    # queued. The close makes it active and then done, and exits closed —
    # 5.2 row 1's second recovery, via _settle_requests.
    killed_open = requests.request_new(root, title="killed open", body="killed work")
    cycles.cycle_write(
        root,
        {
            "id": "killed-one", "kind": "hotfix", "title": "Killed", "route": "",
            "opened": "2026-11-26T09:00:00Z", "baseline": "", "request": killed_open["id"],
        },
    )
    assert requests.request_read(root, killed_open["id"])["status"] == "queued"
    recovered = cycles.cycle_close(root, "killed-one", version="1.5.0", now=NOW)
    assert recovered["state"] == "closed"
    assert killed_open["id"] in recovered["requests"]
    assert requests.request_read(root, killed_open["id"])["status"] == "done"
    assert "killed-one" not in cycles.cycles_unfinished(root)

    # A kill after cycle_open's write 1 (the record written, its request
    # still queued with no cycle field), then a close that raises after
    # write 2 (the close fields): the closed cycle carries a queued named
    # request whose cycle field is empty, and only the record's
    # named-request read lists the cycle in cycles_unfinished — the walk
    # over requests of the cycle sees nothing (WR-cycles-1). The next close
    # ends finished with the request done.
    killed_two = requests.request_new(root, title="killed twice", body="twice")
    cycles.cycle_write(
        root,
        {
            "id": "killed-two", "kind": "hotfix", "title": "Killed Twice", "route": "",
            "opened": "2026-11-26T09:30:00Z", "baseline": "", "request": killed_two["id"],
        },
    )
    monkeypatch.setattr("vsdd.state.requests.request_set", boom)
    with pytest.raises(RuntimeError):
        cycles.cycle_close(root, "killed-two", version="1.8.0", now=NOW)
    monkeypatch.undo()
    attached = requests.request_read(root, killed_two["id"])
    assert attached["status"] == "queued" and attached["cycle"] == ""
    assert "killed-two" in cycles.cycles_unfinished(root)
    finished = cycles.cycle_close(root, "killed-two")
    assert finished["state"] == "finished"
    assert requests.request_read(root, killed_two["id"])["status"] == "done"
    assert "killed-two" not in cycles.cycles_unfinished(root)

    # Kills between writes 3 and 4, and 4 and 5: the removals stop where the
    # kill fell, the cycle stays unfinished, the next close finishes it.
    real_rmtree = cycles._rmtree

    def boom_after(count):
        calls = {"n": 0}

        def _boom(*args, **kwargs):
            if calls["n"] >= count:
                raise RuntimeError("killed")
            calls["n"] += 1
            return real_rmtree(*args, **kwargs)

        return _boom

    sixth = cycles.cycle_open(root, kind="maintenance", title="M6", request=_request(root))
    spec_file(root, f"demo/{sixth['id']}/d.txt", "demo\n")
    _run_record(root, "r-20261126-1300-ab", sixth["id"], ended="2026-11-26T13:00:00Z")
    _commit_state(root)
    # Kill after write 3 (the requests): nothing is removed yet, the tree
    # target still holds the cycle.
    monkeypatch.setattr("vsdd.state.cycles._rmtree", boom_after(0))
    with pytest.raises(RuntimeError):
        cycles.cycle_close(root, sixth["id"], version="1.6.0", now=NOW)
    monkeypatch.undo()
    assert (root / ".factory" / "demo" / sixth["id"]).exists()
    assert sixth["id"] in cycles.cycles_unfinished(root)
    finished = cycles.cycle_close(root, sixth["id"])
    assert finished["state"] == "finished"
    assert f".factory/demo/{sixth['id']}" in finished["pruned"]

    seventh = cycles.cycle_open(root, kind="maintenance", title="M7", request=_request(root))
    spec_file(root, f"demo/{seventh['id']}/d.txt", "demo\n")
    _run_record(root, "r-20261126-1400-ab", seventh["id"], ended="2026-11-26T14:00:00Z")
    _commit_state(root)
    # Kill after write 4 (the tree directories): the demo is gone, the run
    # directory is not.
    monkeypatch.setattr("vsdd.state.cycles._rmtree", boom_after(1))
    with pytest.raises(RuntimeError):
        cycles.cycle_close(root, seventh["id"], version="1.7.0", now=NOW)
    monkeypatch.undo()
    assert not (root / ".factory" / "demo" / seventh["id"]).exists()
    assert (root / ".factory" / "local" / "runs" / "r-20261126-1400-ab").exists()
    assert seventh["id"] in cycles.cycles_unfinished(root)
    finished = cycles.cycle_close(root, seventh["id"])
    assert finished["state"] == "finished"
    assert ".factory/local/runs/r-20261126-1400-ab" in finished["pruned"]


def _standing(root, ident: str, settled: str) -> None:
    """A settled, committed decision in _standing with the given stamp."""
    decisions.decision_open(root, cycle="_standing", kind="merge", packet="Merge.", subject=ident)
    decisions.settle_decision(root, f"merge.{ident}@_standing", "approve", [], "", None)
    path = root / ".factory" / "cycles" / "_standing" / "decisions" / f"merge.{ident}.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    record["settled"] = settled
    write_record(path, record, cap=4_000, schema="decision-record")
    _commit_state(root)


def test_t7_standing_prune_d8(tmp_path):
    root = make_project(tmp_path)
    # 89 days, exactly 90 days, 90 days and 1 second before NOW.
    _standing(root, "fresh", _settled_ago(89))
    _standing(root, "edge", _settled_ago(90))
    removed = cycles.standing_prune(root, now=NOW)
    assert not any("merge.fresh" in path for path in removed)
    assert not any("merge.edge" in path for path in removed)
    assert (root / ".factory" / "cycles" / "_standing" / "decisions" / "merge.fresh.json").exists()

    removed = cycles.standing_prune(root, now=_now_plus(1))  # edge is now 90d + 1s
    assert any(path.endswith("merge.edge.json") for path in removed)
    assert any(path.endswith("merge.edge.md") for path in removed)
    # The packet went first.
    md_index = removed.index([p for p in removed if p.endswith(".md")][0])
    json_index = removed.index([p for p in removed if p.endswith(".json")][0])
    assert md_index < json_index
    assert not (root / ".factory" / "cycles" / "_standing" / "decisions" / "merge.edge.json").exists()

    # Open, spec-kind, uncommitted, and unreadable-settled decisions stay.
    _standing(root, "ancient", "not-a-stamp")
    decisions.decision_open(root, cycle="_standing", kind="merge", packet="Open one.")
    _commit_state(root)
    spec = decisions.decision_open(
        root, cycle="_standing", kind="spec", packet="The standing spec."
    )
    del spec

    # A record written after the last commit stays uncommitted.
    _write(root, "cycles/_standing/decisions/merge.uncommitted.json", "{}\n")
    removed = cycles.standing_prune(root, now=_now_plus(200 * 86400))
    assert any("merge.ancient" in path for path in removed) is False
    assert any("merge.uncommitted" in path for path in removed) is False
    assert (root / ".factory" / "cycles" / "_standing" / "decisions" / "merge.ancient.json").exists()

    # None left to remove: an empty list.
    late = cycles.standing_prune(root, now=_now_plus(400 * 86400))
    assert isinstance(late, list)

    # A spec-kind decision is kept whatever its age: D8's kind guard,
    # measured on a settled, committed record.
    decisions.settle_decision(root, "spec", "approve", [], "", None)
    spec_path = root / ".factory" / "cycles" / "_standing" / "decisions" / "spec.json"
    record = json.loads(spec_path.read_text(encoding="utf-8"))
    record["settled"] = _settled_ago(200)
    write_record(spec_path, record, cap=4_000, schema="decision-record")
    _commit_state(root)
    removed = cycles.standing_prune(root, now=_now_plus(200 * 86400))
    assert not any(path.endswith("spec.json") for path in removed), removed

    # A qualifying record whose files are not committed stays: D8's committed
    # proof, over a real record (not an unreadable "{}").
    decisions.decision_open(
        root, cycle="_standing", kind="merge", packet="Late.", subject="recent"
    )
    decisions.settle_decision(root, "merge.recent@_standing", "approve", [], "", None)
    recent = root / ".factory" / "cycles" / "_standing" / "decisions" / "merge.recent.json"
    record = json.loads(recent.read_text(encoding="utf-8"))
    record["settled"] = _settled_ago(200)
    write_record(recent, record, cap=4_000, schema="decision-record")
    removed = cycles.standing_prune(root, now=_now_plus(400 * 86400))
    assert not any("merge.recent" in path for path in removed), removed
    assert recent.exists()

    # Each half of the committed proof must stand alone: a committed record
    # whose packet is changed, and a changed record whose packet is
    # committed, are each kept (WR-cycles-10). Both records are committed
    # first, so no later commit hides one half behind the other.
    _standing(root, "half-a", _settled_ago(140))
    _standing(root, "half-b", _settled_ago(120))
    _write(root, "cycles/_standing/decisions/merge.half-a.md", "Half A, changed.\n")
    half_b = root / ".factory" / "cycles" / "_standing" / "decisions" / "merge.half-b.json"
    record = json.loads(half_b.read_text(encoding="utf-8"))
    record["settled"] = _settled_ago(150)
    write_record(half_b, record, cap=4_000, schema="decision-record")
    removed = cycles.standing_prune(root, now=_now_plus(400 * 86400))
    assert not any("merge.half-a" in path or "merge.half-b" in path for path in removed), removed
    assert (root / ".factory" / "cycles" / "_standing" / "decisions" / "merge.half-a.md").exists()
    assert half_b.exists()

    # Nothing qualifying is left: the exact empty list.
    late = cycles.standing_prune(root, now=_now_plus(400 * 86400))
    assert late == [], late

    # With the flush lock held elsewhere nothing is removed: the destructive
    # pass holds the lock (5.2). A qualifying record is staged first, so the
    # refusal is not vacuous.
    _standing(root, "victim", _settled_ago(120))
    from vsdd.state.store import StoreBusy, locked

    release = threading.Event()
    held = threading.Event()

    def hold():
        with locked(root, "flush.lock", wait=10.0):
            held.set()
            release.wait(30.0)

    holder = threading.Thread(target=hold)
    holder.start()
    assert held.wait(10.0), "the holder never took the lock"
    try:
        with pytest.raises(StoreBusy):
            cycles.standing_prune(root, now=_now_plus(1))
    finally:
        release.set()
        holder.join()
    assert (root / ".factory" / "cycles" / "_standing" / "decisions" / "merge.victim.json").exists()
    removed = cycles.standing_prune(root, now=_now_plus(1))
    assert any(path.endswith("merge.victim.json") for path in removed), removed

    # A kill after the packet: the record still qualifies and goes next.
    _standing(root, "killed", _settled_ago(91))
    packet = root / ".factory" / "cycles" / "_standing" / "decisions" / "merge.killed.md"
    packet.unlink()
    removed = cycles.standing_prune(root, now=_now_plus(1))
    assert any(path.endswith("merge.killed.json") for path in removed)

    # A git refusal proves nothing: with the state worktree's pointer broken,
    # as a moved project leaves it, nothing is removed and a qualifying
    # decision is kept (finding WR-cycles-C1-1; break: reading a refusal as
    # an empty status, which is a committed tree).
    _standing(root, "refused", _settled_ago(150))
    gitfile = root / ".factory" / ".git"
    saved_pointer = gitfile.read_bytes()
    gitfile.write_text("gitdir: /nonexistent/vsdd-standing\n", encoding="utf-8")
    try:
        removed = cycles.standing_prune(root, now=_now_plus(1))
        assert not any("merge.refused" in path for path in removed), removed
        assert (
            root / ".factory" / "cycles" / "_standing" / "decisions" / "merge.refused.json"
        ).exists()
    finally:
        gitfile.write_bytes(saved_pointer)
    removed = cycles.standing_prune(root, now=_now_plus(1))
    assert any(path.endswith("merge.refused.json") for path in removed), removed
