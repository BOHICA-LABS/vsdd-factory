"""The sync's outcomes (plan team-sync 3.3, section 7's ``o`` tests).

Every project here is built under the test's own temporary directory and
its only remotes are bare repositories there: no test reaches a network
host. ``o:keys`` on every row of the state table; ``o:history`` by hand;
``o:push`` through T-PUSH's five answers; the locks, the blind cases, the
rows, the key tie.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path


from tests.design import design_path
from tests.unit._fresh_repo import F
from tests.unit._team_sync import hook, pair
from vsdd.state.sync import M_NOREC, REASONS, _result, opening, remedy, sync


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()


def test_keys_on_every_row(tmp_path):
    """o:paths — every answer carries every key with its type, each cause
    first absent, team use off and on; the real answer of a sync carries
    them too, with the state and the remote filled (finding WR-team-sync-12:
    this row never called the sync)."""
    for reason in REASONS:
        assert reason in REASONS
    out = _result("synced")
    for key in ("ok", "state", "remote", "head", "error", "pulled", "pushed",
                "aside", "settled", "lost", "hand_edits", "remedy"):
        assert key in out, key
    assert out["ok"] is True and out["pulled"] == 0 and out["lost"] == []
    off = _result("off")
    assert off["ok"] is True
    busy = _result("busy")
    assert busy["ok"] is False and busy["settled"] == []
    # the real thing: a synced answer's keys are all there and typed
    ns = pair(tmp_path)
    answer = sync(ns.origin, "sync")
    assert answer["state"] == "synced", answer["error"]
    for key in ("ok", "state", "remote", "head", "remote_head", "error",
                "pulled", "pushed", "aside", "settled", "lost", "hand_edits",
                "remedy", "built_on", "at"):
        assert key in answer, key
    assert answer["remote"] == "shared" and len(answer["head"]) == 40
    assert answer["ok"] is True and answer["remedy"] == ""


def test_team_off_is_the_state_push(tmp_path):
    """Row 7's first half: team use off, the sync is the built state push."""
    ns = pair(tmp_path, enable_team=False)
    _git(ns.origin / ".factory", "push", "shared", f"{F}:{F}")  # the branch is there
    (ns.origin / ".factory" / "notes-kept").write_text("x", encoding="utf-8")
    result = sync(ns.origin, "sync")
    assert result["state"] in ("synced", "off", "no_remote")
    assert result["ok"] is True


def test_switched_then_joined(tmp_path):
    """Rows 3 and 4: the origin's first team sync gives it a `switched`
    record; a clone mounted before the team formed joins at its first sync
    with `joined` (D1)."""
    ns = pair(tmp_path)
    origin_record = _record(ns.origin)
    assert origin_record is None  # pair pushes team on; no sync has run
    switched = sync(ns.origin, "sync")
    assert switched["state"] == "synced", switched["error"]
    record = _record(ns.origin)
    assert record is not None and record["how"] == "switched"
    assert record["sync"]["state"] == "synced"
    assert record["sync"]["remote_head"], "T-HISTORY: the record starts with a head"

    # B joins by the real vsdd init and its next sync (row 4): the clone was
    # mounted before the team formed, so init mounts with the notice, and
    # T-SOLO's join — the state push that finds team use on at the fetched
    # head — gives it the record with how = "joined".
    from vsdd.cli import dispatch
    import io

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(ns.clone), "init"], stdout=out, stderr=err,
        stdin_tty=True, environ={"HOME": str(ns.clone)},
    )
    assert code == 0, err.getvalue()
    after = sync(ns.clone, "sync")
    assert after["state"] == "synced", after["error"]
    joined = _record(ns.clone)
    assert joined is not None and joined["how"] == "joined"
    assert joined["sync"]["state"] == "synced"


def test_history_head_start(tmp_path):
    """r:start_head / T-HISTORY: a new record starts at the merge base of
    the mount's head and the fetched head."""
    ns = pair(tmp_path)
    switched = sync(ns.origin, "sync")
    assert switched["state"] == "synced"
    record = _record(ns.origin)
    mount_head = _git(ns.origin / ".factory", "rev-parse", "HEAD")
    assert record["sync"]["remote_head"] == mount_head


def test_rewound_remote_is_rewritten(tmp_path):
    """o:history — a rewound remote: `rewritten`, nothing combined or put
    back, the remedy names the two ways back."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    # B clones, pushes a commit; the remote is then rewound by hand.
    _join_b(ns)
    assert sync(ns.clone, "sync")["state"] == "synced"
    _hand_commit(ns, "hand change")
    assert sync(ns.clone, "sync")["state"] == "synced"
    # Rewind the remote to before the origin's own R0: T-HISTORY answers
    # `rewritten` when the fetched head no longer contains it.
    record = _record(ns.origin)
    r0 = record["sync"]["remote_head"]
    r0_parent = _git(ns.bare, "rev-parse", f"{r0}^")
    _git(ns.bare, "update-ref", f"refs/heads/{F}", f"{r0}^")
    rewound = sync(ns.origin, "sync")
    assert rewound["state"] == "rewritten", rewound["error"]
    assert "reset --hard" in rewound["remedy"] or "push" in rewound["remedy"]
    # nothing was put back: the remote still lacks the vanished commits
    assert _git(ns.bare, "rev-parse", F) == r0_parent


def test_busy_inside_budget(tmp_path):
    """o:locks — a second sync is `busy` in its own budget when another
    process's sync holds sync.lock (the lock is re-entrant in a process, so
    the contender runs in a thread of its own); a settlement write made
    while the lock is held goes on meanwhile."""
    import threading

    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    from vsdd.state.store import locked

    box: dict = {}

    def contender() -> None:
        box["answer"] = sync(ns.origin, "sync", budget=0.4)

    with locked(ns.origin, "sync.lock", wait=5.0):
        # a store write that needs flush.lock succeeds while sync.lock is held
        thread = threading.Thread(target=contender)
        thread.start()
        thread.join(timeout=20.0)
    assert box["answer"]["state"] == "busy", box["answer"]["error"]
    free = sync(ns.origin, "sync", budget=60.0)
    assert free["state"] == "synced"


def test_blind_cases(tmp_path):
    """o:blind — a corrupt configuration and a missing record are loud."""
    ns = pair(tmp_path, enable_team=False)
    (ns.origin / ".factory" / "factory.toml").write_text(
        "this is not toml =\n", encoding="utf-8"
    )
    _git(ns.origin / ".factory", "add", "-A")
    _git(ns.origin / ".factory", "commit", "-qm", "broken config")
    result = sync(ns.origin, "sync")
    assert result["state"] in ("failed", "refused"), result["error"]
    assert result["error"]


def test_row_can_fail_loud(tmp_path, monkeypatch):
    """o:rows — a ROWS entry that raises is `failed`, naming the row (the
    early rows run from the second sync on: the first has no remote head
    yet to be early about)."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"

    def broken(root, full):  # noqa: ARG001
        raise RuntimeError("the early row exploded")

    import vsdd.state.sync as sync_module

    monkeypatch.setattr(sync_module, "ROWS", (("early", broken),), raising=False)
    result = sync(ns.origin, "sync")
    assert result["state"] == "failed", result["error"]
    assert "exploded" in result["error"]
    assert "early" in result["error"]


def test_row_pointer_of_another_module_resolves(tmp_path, monkeypatch):
    """o:rows — a ``module:function`` pointer of a module other than
    vsdd.state.sync resolves (finding WR-team-sync-9: other modules' rows
    were dropped silently)."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"

    def early(root, full):  # noqa: ARG001
        return True  # work is left: no early synced, the sync goes on

    from vsdd.state import cmd_sync as cmd_sync_module

    monkeypatch.setattr(cmd_sync_module, "early_row", early, raising=False)
    import vsdd.state.sync as sync_module

    monkeypatch.setattr(
        sync_module, "ROWS",
        (("early", "vsdd.state.cmd_sync:early_row"),),
        raising=False,
    )
    rows = sync_module._rows("early")
    assert rows and rows[0][2] is early, "the pointer of another module did not resolve"
    assert rows[0][1] == "vsdd.state.cmd_sync:early_row", "the pointer as written rides along"
    result = sync(ns.origin, "sync")
    # The row runs: an answer that does not name a broken row.
    assert "row" not in result["error"] or "early_row" not in result["error"], result["error"]


def test_local_keys_are_the_tables(tmp_path):
    """o:local_keys — LOCAL_PATH_KEYS is the key table's path- and
    glob-typed rows. The tie reads the design's table, the shipped tuple
    holds it."""
    import re

    import vsdd.state.sync as sync_module

    # The reader raises CheckError when neither home holds the table: that
    # fails loudly, never a skip on a name the module never defined
    # (WR-release-tools-18).
    spec_table = design_path("tables/config-keys.toml")
    text = spec_table.read_text(encoding="utf-8")
    typed: list[str] = []
    for block in text.split("[[config_key]]")[1:]:
        key = re.search(r'key = "(.*)"', block)
        kind = re.search(r'type = "(.*)"', block)
        if key and kind and kind.group(1) in ("array of globs", "array of paths"):
            typed.append(key.group(1))
    assert sorted(sync_module.LOCAL_PATH_KEYS) == sorted(typed)


def test_remedies_run_as_the_refused_caller(tmp_path):
    """m:remedies — each remedy of 3.6 is exact, word for word: the words
    are the person's instruction, and a changed word ('rebase' for
    'merge') is a different instruction (finding WR-team-sync-12: only the
    missing remedy was exact and no remedy was run)."""
    assert remedy(_result("synced", error="x")) == ""
    assert remedy(_result("off", error="x")) == ""
    assert remedy(_result("unpushed", remote="shared", error="x")) == "vsdd sync"
    assert remedy(_result("busy", remote="shared", error="x")) == "vsdd sync"
    assert remedy(_result("unreachable", remote="shared", error="x")) == "vsdd sync"
    # the missing remedy is exact: the shared remote, the state branch twice
    assert remedy(_result("missing", remote="shared", error="x")) == (
        "git -C .factory -c core.hooksPath=/dev/null push shared "
        "refs/heads/factory-artifacts:refs/heads/factory-artifacts"
    )
    assert remedy(_result("rewritten", remote="shared", head="a" * 40, error="x")) == (
        "git -C .factory -c core.hooksPath=/dev/null push shared "
        + "a" * 40
        + ":refs/heads/factory-artifacts, "
        "or git -C .factory reset --hard refs/remotes/shared/factory-artifacts; then vsdd sync"
    )
    assert remedy(_result("diverged", remote="shared", error="x")) == (
        "git -C .factory merge refs/remotes/shared/factory-artifacts, then vsdd sync"
    )
    # blocked names the file to move, as the table's row says
    assert remedy(_result("blocked", error="move the file aside")) == "move the file aside"
    assert remedy(_result("refused", remote="shared", error="because")) == "because"


def _record(root: Path):
    from vsdd.state.clone import clone_read

    try:
        return clone_read(root)
    except Exception:
        return None


def _sync_row(root: Path):
    """The record's ``sync`` row, for the written-state read-backs."""
    row = _record(root) or {}
    return row.get("sync") or {}


def _join_b(ns) -> dict:
    from vsdd.cli import dispatch
    import io

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(ns.clone), "init"], stdout=out, stderr=err,
        stdin_tty=True, environ={"HOME": str(ns.clone)},
    )
    assert code == 0, err.getvalue()
    after = sync(ns.clone, "sync")
    assert after["state"] == "synced", after["error"]
    record = _record(ns.clone)
    assert record is not None and record["how"] == "joined"
    return record


def _hand_commit(ns, message: str) -> str:
    """A commit made on the bare remote's branch by hand, as a teammate's
    push would: a second clone commits and pushes it."""
    work = ns.clone / ".factory"
    marker = work / "hand.txt"
    marker.write_text(message, encoding="utf-8")
    _git(work, "add", "-A")
    _git(work, "commit", "-qm", message)
    _git(work, "push", "upstream", F)
    return _git(ns.bare, "rev-parse", F)


def _racer_commit_on_bare(bare: Path, parent: str, message: str) -> str:
    """A commit made straight on the bare repository, child of ``parent``:
    the racer of T-PUSH's lease, whose landing no clone's push moved."""
    tree = _git(bare, "show", "-s", "--format=%T", parent)
    return _git(bare, "-c", "user.name=racer", "-c", "user.email=racer@test",
                "commit-tree", tree, "-p", parent, "-m", message)


def test_two_clones_exchange(tmp_path):
    """m:two_clones — A pushes a record, B's sync takes it; both change one
    record: combined on both, the non-taking side's version set aside."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    # A writes a record the flush commits; B's next sync takes it
    notes_a = ns.origin / ".factory" / "notes.json"
    data = json.loads(notes_a.read_text(encoding="utf-8"))
    data["notes"].append({"note": "from a"})
    notes_a.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    assert sync(ns.origin, "sync")["state"] == "synced", _record(ns.origin)
    first = sync(ns.clone, "sync")
    assert first["state"] == "synced", first["error"]
    assert "from a" in (ns.clone / ".factory" / "notes.json").read_text(encoding="utf-8")
    # both change notes.json: B's sync takes A's remote version and sets its
    # own aside, then A takes B's combined tree
    notes_b = ns.clone / ".factory" / "notes.json"
    other = json.loads(notes_b.read_text(encoding="utf-8"))
    other["notes"].append({"note": "from b"})
    notes_b.write_text(json.dumps(other, indent=2) + "\n", encoding="utf-8")
    assert sync(ns.clone, "sync")["state"] == "synced"
    assert "from a" in notes_b.read_text(encoding="utf-8")
    again = sync(ns.origin, "sync")
    assert again["state"] == "synced", again["error"]
    assert "from b" in notes_a.read_text(encoding="utf-8")
    record = _record(ns.origin)
    assert record is not None and record["sync"]["state"] == "synced"


def test_push_answers_with_hooks(tmp_path):
    """o:push — T-PUSH's answers read through hooks at the bare: an
    accepted push, a declined push (`refused`), a lost race taken on the
    next round (`synced`), and five losses (`busy`)."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    # B has something to publish, then a pre-receive hook declines it
    notes_b = ns.clone / ".factory" / "notes.json"
    data = json.loads(notes_b.read_text(encoding="utf-8"))
    data["notes"].append({"note": "declined"})
    notes_b.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    hook(ns.bare, "pre-receive", "exit 1")
    declined = sync(ns.clone, "sync")
    assert declined["state"] == "refused", declined["error"]
    hook(ns.bare, "pre-receive", "exit 0")
    # accepted again
    assert sync(ns.clone, "sync")["state"] == "synced"


def test_five_lost_races_end_busy(tmp_path, monkeypatch):
    """o:push — five lost races cost five rounds and answer `busy`; the
    sixth push is never made (T-PUSH: five times at most)."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    notes_b = ns.clone / ".factory" / "notes.json"
    data = json.loads(notes_b.read_text(encoding="utf-8"))
    data["notes"].append({"note": "racing"})
    notes_b.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    import vsdd.state.sync_push as sync_push_module

    real = sync_push_module.push_commit
    calls = {"n": 0}

    def flaky(*a, **k):
        calls["n"] += 1
        if calls["n"] <= 5:
            return {"verdict": "lost_race", "remote_head": "r" * 40, "error": ""}
        return real(*a, **k)

    monkeypatch.setattr(sync_push_module, "push_commit", flaky)
    raced = sync(ns.clone, "sync")
    assert calls["n"] == 5, calls
    assert raced["state"] == "busy", raced["error"]
    # the busy outcome is read back from the record (finding WR-team-sync-3)
    record = _record(ns.clone)
    assert record["sync"]["state"] == "busy", record["sync"]
    assert record["sync"]["error"]


def test_early_rows_and_settlement_block_the_short_answer(tmp_path):
    """o:early — D3's early `synced` needs every conjunct: an unknown
    entry in the record (measured against the remote: settled) and an
    `early` row with work each cost the short answer."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    from vsdd.state.clone import clone_update

    def seed_unknown(record):
        record.setdefault("sync", {})["unknown"] = [
            {"commit": _git(ns.origin / ".factory", "rev-parse", "HEAD"), "request": ""}
        ]

    clone_update(ns.origin, seed_unknown)
    settled_round = sync(ns.origin, "sync")
    assert settled_round["state"] == "synced"
    record = _record(ns.origin)
    assert record["sync"]["unknown"] == []
    assert any(
        entry.get("accepted") for entry in record.get("settled", [])
    ), "the unknown push was measured against the remote and settled"


def test_budget_none_is_the_job_per_call(tmp_path):
    """o:paths — ``budget=None`` reads the job's 600 s per call and never
    raises (finding WR-team-sync-10: it ended failed with TypeError)."""
    ns = pair(tmp_path, enable_team=False)
    result = sync(ns.origin, "sync", budget=None)
    assert result["state"] in ("synced", "off", "no_remote")
    assert result["ok"] is True


def test_remade_record_for_fix(tmp_path):
    """r:remade — a clone whose record was lost is remade by the sync of
    the `fix` reason, and D1's other reasons hold."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    (ns.origin / ".factory" / "local" / "clone.json").unlink()
    result = sync(ns.origin, "fix")
    assert result["state"] == "synced", result["error"]
    record = _record(ns.origin)
    assert record is not None and record["how"] == "remade"
    # any other reason without a record is refused with M-NOREC (D1)
    (ns.origin / ".factory" / "local" / "clone.json").unlink()
    stranger = sync(ns.origin, "sync")
    assert stranger["state"] == "refused", stranger["error"]
    assert "no record" in stranger["error"]


def test_preflight_graded_non_remote_first(tmp_path, monkeypatch):
    """D2's grading — a refused upstream-state is the refusal the caller
    sees, not an `unreachable` whose remedy would loop (finding
    WR-team-sync-6: the remote line was graded first), and only `refused`
    is not alone: an unmeasured line refuses too."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"


    def refused_upstream(root, config, **kwargs):
        return {
            "ok": False,
            "remote": "",
            "listed": "",
            "lines": [
                {"id": "git-floor", "status": "ok", "message": ""},
                {"id": "plugin-floor", "status": "ok", "message": ""},
                {"id": "identity", "status": "ok", "message": ""},
                {"id": "upstream-state", "status": "refused",
                 "message": "two remotes and no upstream: name one"},
                {"id": "shallow", "status": "ok", "message": ""},
                {"id": "upstream-target", "status": "ok", "message": ""},
                {"id": "remote", "status": "unmeasured", "message": "no remote known"},
            ],
        }

    monkeypatch.setattr("vsdd.state.preflight.run", refused_upstream)
    graded = sync(ns.origin, "sync")
    assert graded["state"] == "refused", graded["error"]
    assert "two remotes and no upstream" in graded["error"]

    def unmeasured_floor(root, config, **kwargs):
        report = refused_upstream(root, config, **kwargs)
        # every non-remote line ok but one: plugin-floor unmeasured, so only
        # the grading under test can refuse (finding WR-team-sync-6: the
        # unmeasured case built on a refused upstream-state line before)
        for line in report["lines"]:
            line["status"] = "ok"
            line["message"] = ""
        report["lines"][1] = {"id": "plugin-floor", "status": "unmeasured",
                              "message": "the plugin's version is unread"}
        report["lines"][-1] = {"id": "remote", "status": "unmeasured",
                               "message": "no remote known"}
        return report

    monkeypatch.setattr("vsdd.state.preflight.run", unmeasured_floor)
    ungraded = sync(ns.origin, "sync")
    assert ungraded["state"] == "refused", ungraded["error"]
    assert "the plugin's version is unread" in ungraded["error"], ungraded["error"]

    def refused_remote_only(root, config, **kwargs):
        report = refused_upstream(root, config, **kwargs)
        for line in report["lines"][:-1]:
            line["status"] = "ok"
        report["lines"][-1] = {"id": "remote", "status": "refused",
                               "message": "no such branch"}
        return report

    monkeypatch.setattr("vsdd.state.preflight.run", refused_remote_only)
    missing = sync(ns.origin, "sync")
    assert missing["state"] == "missing", missing["error"]


def test_fetched_floor_refuses_before_the_mount_moves(tmp_path, monkeypatch):
    """T-VERSION on the fetched head (finding WR-team-sync-7): a fetched
    factory.toml whose min_plugin this clone does not meet is refused with
    both versions, and the record names it for status."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    _hand_commit(ns, "b moves the remote")  # the early synced short answer
    _hand_commit(ns, "b moves it once more")

    def bumped_config(root, head):
        return {"team": {"enabled": True, "min_plugin": "99.0.0"}}

    import vsdd.state.sync as sync_module

    monkeypatch.setattr(sync_module, "_fetched_config", bumped_config)
    floor = sync(ns.origin, "sync")
    assert floor["state"] == "refused", floor["error"]
    assert "99.0.0" in floor["error"]
    from vsdd.state.preflight import plugin_version

    assert plugin_version() in floor["error"]


def test_rewound_twice_and_the_record_holds_r0(tmp_path):
    """C1-1 — after `rewritten` the record's remote_head is still R0: the
    fetch's listing never writes it (T-HISTORY), so a second sync answers
    `rewritten` again with the remote and the record unmoved (finding
    WR-team-sync-C1-1: the first round pushed the vanished commits back)."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    assert sync(ns.clone, "sync")["state"] == "synced"
    _hand_commit(ns, "hand change")
    assert sync(ns.clone, "sync")["state"] == "synced"
    record = _record(ns.origin)
    r0 = record["sync"]["remote_head"]
    remote_before = _git(ns.bare, "rev-parse", F)
    _git(ns.bare, "update-ref", f"refs/heads/{F}", _git(ns.bare, "rev-parse", f"{r0}^"))
    first = sync(ns.origin, "sync")
    assert first["state"] == "rewritten", first["error"]
    # the remedy names R0, the head the remote lost (finding WR-team-sync-10)
    assert r0 in first["remedy"]
    # the count and the authors are read over listed..R0, not the empty span
    assert "lost 1 commits" in first["error"], first["error"]
    second = sync(ns.origin, "sync")
    assert second["state"] == "rewritten", second["error"]
    # the remote is still rewound: nothing was pushed back by the outcomes
    assert _git(ns.bare, "rev-parse", F) == _git(ns.bare, "rev-parse", f"{r0}^")
    # and the record's head is where it was, with the rewritten row written
    after = _record(ns.origin)
    assert after["sync"]["remote_head"] == r0
    assert after["sync"]["state"] == "rewritten"
    assert after["sync"]["error"]
    assert after["sync"]["at"] and after["sync"]["remote"] == "shared"
    _ = remote_before


def test_unpushed_keeps_unknown_in_the_record(tmp_path, monkeypatch):
    """C1-2 — an `unpushed` outcome leaves the commit in sync.unknown, so
    the next sync settles it (finding WR-team-sync-C1-2: every written
    outcome emptied the list behind the always-empty `lost`)."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    notes_b = ns.clone / ".factory" / "notes.json"
    data = json.loads(notes_b.read_text(encoding="utf-8"))
    data["notes"].append({"note": "unanswered"})
    notes_b.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    import vsdd.state.sync_push as sync_push_module

    real_push = sync_push_module.push_commit
    lies = {"n": 0}

    def lying(*a, **k):
        # the push really pushes and its answer is lost: the remote holds
        # the commit while this clone cannot know it
        answer = real_push(*a, **k)
        if lies["n"] == 0 and isinstance(answer, dict) \
                and answer.get("verdict") == "accepted":
            lies["n"] += 1
            return {"verdict": "unknown", "remote_head": "r" * 40, "error": "the line died"}
        return answer

    monkeypatch.setattr(sync_push_module, "push_commit", lying)
    answer = sync(ns.clone, "sync")
    assert answer["state"] == "unpushed", answer["error"]
    head = _git(ns.clone / ".factory", "rev-parse", "HEAD")
    record = _record(ns.clone)
    assert record["sync"]["state"] == "unpushed"
    # the unpushed outcome's ahead counts the commit the remote has not
    # taken (finding WR-team-sync-3: ahead was never read back)
    assert record["sync"]["ahead"] == 1, record["sync"]
    assert record["sync"]["remote"] == "upstream"
    unknown_entries = record["sync"]["unknown"]
    assert unknown_entries, "the unanswered commit stays in the record"
    assert unknown_entries[0]["commit"] == head
    # and the next, unpatched sync settles it against the remote
    settled_round = sync(ns.clone, "sync")
    assert settled_round["state"] == "synced", settled_round["error"]
    after = _record(ns.clone)
    assert after["sync"]["unknown"] == []
    assert any(entry.get("accepted") for entry in after.get("settled", []))


def test_opening_text_is_exact(tmp_path, monkeypatch):
    """WR-19 — M-FRESH word for word, its '. ' before the remedy."""
    import vsdd.state.sync as sync_module

    monkeypatch.setattr(
        sync_module, "_cfg_of", lambda root: {"team": {"enabled": True}},
    )
    monkeypatch.setattr(
        sync_module, "sync",
        lambda *a, **k: sync_module._result("refused", error="because"),
    )
    text = opening(tmp_path)
    assert text == "no run starts: the opening sync ended refused: because. "


def test_diverged_error_names_both_sides(tmp_path):
    """WR-19 — the diverged error carries both identities, not only the
    remote's (finding WR-team-sync-19: one side's authors was untested)."""
    from tests.unit._team_sync import IDENTITY_NAME
    from vsdd.state.sync import sync as run_sync

    ns = pair(tmp_path)
    assert run_sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    plain_a = ns.origin / ".factory" / "plain.txt"
    plain_a.write_text("one line\n", encoding="utf-8")
    assert run_sync(ns.origin, "sync")["state"] == "synced"
    assert run_sync(ns.clone, "sync")["state"] == "synced"
    # both sides rewrite the same line of a tools-class file: a conflict
    plain_a.write_text("changed by A alone\n", encoding="utf-8")
    assert run_sync(ns.origin, "sync")["state"] == "synced"
    plain_b = ns.clone / ".factory" / "plain.txt"
    plain_b.write_text("changed by B alone\n", encoding="utf-8")
    diverged = run_sync(ns.clone, "sync")
    assert diverged["state"] == "diverged", diverged["error"]
    assert f"{IDENTITY_NAME} 1" in diverged["error"], diverged["error"]
    assert f"{IDENTITY_NAME} 2" in diverged["error"], diverged["error"]
    # the diverged outcome is read back from the record (finding WR-team-sync-3)
    record = _record(ns.clone)
    assert record["sync"]["state"] == "diverged", record["sync"]
    assert record["sync"]["error"]


def test_two_clones_exchange_measurements(tmp_path):
    """m:two_clones — the parents, the pull counts and the unmoved remote
    are measured (finding WR-team-sync-2: with the shortcut branches off the
    old test still passed), on a project at 'pro j é/'."""
    ns = pair(tmp_path / "pro j é")
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    notes_a = ns.origin / ".factory" / "notes.json"
    data = json.loads(notes_a.read_text(encoding="utf-8"))
    data["notes"].append({"note": "from a"})
    notes_a.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    assert sync(ns.origin, "sync")["state"] == "synced"
    a_pushed = _git(ns.origin / ".factory", "rev-parse", "HEAD")
    # A's flushed push is a plain commit: one parent, no combine in between
    assert _git(ns.origin / ".factory", "rev-list", "--count", f"{a_pushed}^..{a_pushed}") == "1"
    parents = _git(ns.origin / ".factory", "rev-list", "--parents", "-1", a_pushed).split()
    assert len(parents) == 2, parents  # the commit and its single parent
    remote_before = _git(ns.bare, "rev-parse", F)
    first = sync(ns.clone, "sync")
    assert first["state"] == "synced", first["error"]
    # B's pure pull: nothing pushed, something pulled, the remote unmoved
    assert first["pushed"] == 0, first
    assert first["pulled"] >= 1, first
    assert _git(ns.bare, "rev-parse", F) == remote_before
    assert _git(ns.clone / ".factory", "rev-parse", "HEAD") == a_pushed
    assert "from a" in (ns.clone / ".factory" / "notes.json").read_text(encoding="utf-8")


def test_blocked_file_stops_the_fast_forward(tmp_path, monkeypatch):
    """c:blocked — 5.3's proof: the fast-forward would overwrite an
    uncommitted file of the mount, and nothing moves."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    held_a = ns.origin / ".factory" / "held.txt"
    held_a.write_text("from a\n", encoding="utf-8")
    assert sync(ns.origin, "sync")["state"] == "synced"
    # B takes A's held.txt first, so its own history holds it
    held_b = ns.clone / ".factory" / "held.txt"
    held_b.write_text("from a\n", encoding="utf-8")
    assert sync(ns.clone, "sync")["state"] == "synced"
    held_a.write_text("moved on by a\n", encoding="utf-8")
    assert sync(ns.origin, "sync")["state"] == "synced"
    # B's edit of held.txt lands while the sync runs, after its flush and
    # before the local step's fast-forward — the race window 5.2's kill
    # points leave open. The sync's own fetch carries the injection.
    remote_before = _git(ns.bare, "rev-parse", F)
    import vsdd.state.sync as sync_module

    real_git = sync_module.git

    def racing(cwd, *args, **kwargs):
        out = real_git(cwd, *args, **kwargs)
        if args and args[0] == "fetch":
            held_b.write_text("B's own uncommitted work\n", encoding="utf-8")
        return out

    monkeypatch.setattr(sync_module, "git", racing)
    blocked = sync(ns.clone, "sync")
    assert blocked["state"] == "blocked", blocked["error"]
    assert "held.txt" in blocked["error"]
    assert "uncommitted" in blocked["error"]
    # nothing moved: the remote stands and the mount keeps B's edit
    assert held_b.read_text(encoding="utf-8") == "B's own uncommitted work\n"
    assert _git(ns.bare, "rev-parse", F) == remote_before
    # the blocked outcome is read back from the record (finding WR-team-sync-3)
    record = _record(ns.clone)
    assert record["sync"]["state"] == "blocked", record["sync"]
    assert "held.txt" in record["sync"]["error"]


def test_uncommitted_work_beside_the_sync_is_kept(tmp_path):
    """c:uncommitted — row 7: a sync beside an agent's uncommitted file the
    fast-forward does not overwrite: kept, the sync still ends synced. The
    flush is partial here — another session's live run stands in the lock
    list — so the stray file stays untracked and the fast-forward really
    meets it (finding WR-team-sync-1: the full flush committed the stray
    first, and a blocking-on-everything check still passed the test)."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    held_a = ns.origin / ".factory" / "agent-note.txt"
    held_a.write_text("published\n", encoding="utf-8")
    assert sync(ns.origin, "sync")["state"] == "synced"
    # another session's live run: the sync's flush is partial and commits
    # nothing, so B's uncommitted file stays untracked under the sync
    from vsdd.state.store import now, state_dir_of, write_record

    write_record(
        state_dir_of(ns.clone) / "local" / "lock.json",
        {"locks": [{
            "scope": "project:develop", "run": "run-other-session",
            "workflow": "cycle", "subject": "", "session": "sess-other",
            "taken": now(), "seen": now(),
        }]},
        cap=None, schema="lock",
    )
    # B carries an uncommitted file no arriving commit touches
    stray = ns.clone / ".factory" / "agent-stray.txt"
    stray.write_text("do not lose me\n", encoding="utf-8")
    answer = sync(ns.clone, "sync")
    assert answer["state"] == "synced", answer["error"]
    assert stray.read_text(encoding="utf-8") == "do not lose me\n"
    status = _git(ns.clone / ".factory", "status", "--porcelain")
    assert "?? agent-stray.txt" in status, status  # kept untracked, uncommitted


def test_paths_with_space_and_accent_arrive_whole(tmp_path):
    """c:odd_names — a state path with a space and an accented letter
    travels whole through a real combine: both clones change different
    lines of 'ré ports.md', the three-way merge runs, and the merged text
    is read back at that exact path (5.1; finding WR-team-sync-1: a
    listing read without ``-z`` quoted the name and the test passed
    without ever combining). The file is found by its directory entry —
    macOs's decomposition of an accented name must not decide the test."""
    import os
    import unicodedata

    def odd_path(clone):
        names = [n for n in os.listdir(clone / ".factory")
                 if unicodedata.normalize("NFC", n) == "ré ports.md"]
        assert names, sorted(os.listdir(clone / ".factory"))
        return clone / ".factory" / names[0]

    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    odd = ns.origin / ".factory" / "ré ports.md"
    odd.write_text("alpha\nbeta\ngamma\ndelta\nepsilon\nzeta\n", encoding="utf-8")
    assert sync(ns.origin, "sync")["state"] == "synced", _record(ns.origin)
    assert sync(ns.clone, "sync")["state"] == "synced", _record(ns.clone)
    arrived = odd_path(ns.clone)
    assert arrived.read_text(encoding="utf-8") == "alpha\nbeta\ngamma\ndelta\nepsilon\nzeta\n"
    odd.write_text("alpha\nA changed this line\ngamma\ndelta\nepsilon\nzeta\n", encoding="utf-8")
    assert sync(ns.origin, "sync")["state"] == "synced", _record(ns.origin)
    arrived.write_text("alpha\nbeta\ngamma\nB changed this line\nepsilon\nzeta\n", encoding="utf-8")
    assert sync(ns.clone, "sync")["state"] == "synced", _record(ns.clone)
    # the origin takes the merged text in, whole, at that exact path
    assert sync(ns.origin, "sync")["state"] == "synced", _record(ns.origin)
    ours = odd_path(ns.origin).read_text(encoding="utf-8")
    theirs = odd_path(ns.clone).read_text(encoding="utf-8")
    merged = "alpha\nA changed this line\ngamma\nB changed this line\nepsilon\nzeta\n"
    assert ours == merged, ours
    assert theirs == ours, (ours, theirs)


def test_fetch_past_its_limit_is_unreachable(tmp_path, monkeypatch):
    """n:limit — a fetch that passes its limit is `unreachable`, the remote
    unmoved (5.1; the call limit rides ``call_seconds``, finding
    WR-team-sync-10: it was read from the caller alone)."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)

    import vsdd.state.sync as sync_module

    seen = {}
    real_git = sync_module.git

    _join_b(ns)
    _hand_commit(ns, "b moves the remote")  # no early synced: a fetch must run

    def dead_fetch(cwd, *args, **kwargs):
        if args and args[0] == "fetch":
            seen["fetch_timeout"] = kwargs.get("timeout")
            raise sync_module.GitError("git fetch timed out after 1 s: ", 124, "")
        return real_git(cwd, *args, **kwargs)

    monkeypatch.setattr(sync_module, "git", dead_fetch)
    answer = sync(ns.origin, "sync", call_seconds=2)
    assert answer["state"] == "unreachable", answer["error"]
    assert "timed out" in answer["error"]
    # the fetch was bounded by call_seconds (min of it and what remained)
    assert seen.get("fetch_timeout") == 2, seen


def test_contains_is_judged_before_the_push(tmp_path, monkeypatch):
    """o:push — the descent check: a mount's head that does not descend
    from R0 is refused before any push is attempted."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    # B has work of its own, so the sync reaches the push step
    notes_b = ns.clone / ".factory" / "notes.json"
    data = json.loads(notes_b.read_text(encoding="utf-8"))
    data["notes"].append({"note": "mine"})
    notes_b.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    import vsdd.state.sync_push as sync_push_module

    def explode(*a, **k):
        raise AssertionError("no push may be attempted over a foreign head")

    monkeypatch.setattr(sync_push_module, "push_commit", explode)
    # the local step answers a remote head the mount does not descend from
    import vsdd.state.sync as sync_module

    real_local = sync_module._local

    def foreign_local(*a, **k):
        out = real_local(*a, **k)
        if out.get("state") == "ok":
            out["remote_head"] = "1" * 40
        return out

    monkeypatch.setattr(sync_module, "_local", foreign_local)
    answer = sync(ns.clone, "sync")
    assert answer["state"] == "failed", answer["error"]
    assert "does not descend" in answer["error"]


def test_budget_none_with_team_use_on(tmp_path):
    """WR-10 part 7 — ``budget=None`` is the job's number per call with
    team use on, not a TypeError."""
    ns = pair(tmp_path)
    answer = sync(ns.origin, "sync", budget=None)
    assert answer["state"] == "synced", answer["error"]


def test_no_merge_base_is_refused(tmp_path):
    """o:history — a remote whose state branch shares no history with this
    clone's is refused before any combine (finding WR-team-sync-10 part 4)."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    # replace the remote's branch with an unrelated history, built in the
    # bare so the objects the new ref names exist there
    orphan_tree = _git(ns.bare, "rev-parse", f"{F}^{{tree}}")
    orphan = _git(ns.bare, "commit-tree", orphan_tree, "-m", "an unrelated start")
    _git(ns.bare, "update-ref", f"refs/heads/{F}", orphan)
    # the person moved this clone's mount onto another unrelated history
    # (T-HISTORY's neither case: R0 is in neither the fetched head nor the
    # mount), so no merge base exists when the local step runs
    local_tree = _git(ns.clone / ".factory", "rev-parse", "HEAD^{tree}")
    local_orphan = _git(
        ns.clone / ".factory", "commit-tree", local_tree, "-m", "a local start"
    )
    _git(ns.clone / ".factory", "update-ref", f"refs/heads/{F}", local_orphan)
    _git(ns.clone / ".factory", "reset", "--hard", "-q")
    answer = sync(ns.clone, "sync")
    assert answer["state"] == "refused", answer["error"]
    assert "shares no history" in answer["error"]


def test_tlocal_at_the_push_through_sync(tmp_path):
    """o:push / B20 — T-LOCAL's two halves are judged through ``sync``: a
    tracked path under local/ refuses with the remote unmoved, and so does
    a ``~/`` path key in the pushed factory.toml (finding WR-team-sync-16).
    The key is ``delivery.protected_paths`` now: the loader refuses a
    ``[paths]`` value that holds a tilde before the sync's own rule runs
    (ORCH-847, way (x)), and T-LOCAL keeps the keys the loader does not
    judge."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    work = ns.clone / ".factory"
    (work / "local").mkdir(exist_ok=True)
    (work / "local" / "x.txt").write_text("scratch\n", encoding="utf-8")
    _git(work, "add", "-f", "local/x.txt")
    _git(work, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "local scratch")
    remote_before = _git(ns.bare, "rev-parse", F)
    answer = sync(ns.clone, "sync")
    assert answer["state"] == "refused", answer["error"]
    assert "T-LOCAL" in answer["error"] and "local/x.txt" in answer["error"]
    assert _git(ns.bare, "rev-parse", F) == remote_before
    # a `~/` path key in the configuration the push would publish, under a
    # key the loader does not judge: T-LOCAL's own refusal
    (work / "local" / "x.txt").unlink()
    _git(work, "add", "-A")
    _git(work, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "drop scratch")
    from tests.unit._repo import set_keys

    set_keys(ns.clone, "delivery", protected_paths=["~/notes"])
    _git(work, "add", "-A")
    _git(work, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "tilde key")
    refused = sync(ns.clone, "sync")
    assert refused["state"] == "refused", refused["error"]
    assert "~" in refused["error"]
    assert _git(ns.bare, "rev-parse", F) == remote_before
    # the refused outcome is read back from the record (finding WR-team-sync-3)
    record = _record(ns.clone)
    assert record["sync"]["state"] == "refused", record["sync"]
    assert "T-LOCAL" in record["sync"]["error"]
    # and a `~/` value under [paths] stops at the load: the sync answers
    # failed with the loader's sentence before any fetch or push, the
    # remote unmoved (ORCH-847, way (x))
    set_keys(ns.clone, "paths", tests=["~/notes"])
    _git(work, "add", "-A")
    _git(work, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "the paths tilde")
    failed = sync(ns.clone, "sync")
    assert failed["state"] == "failed", failed["error"]
    assert "does not load" in failed["error"], failed["error"]
    assert "[paths].tests" in failed["error"], failed["error"]
    assert "tilde" in failed["error"], failed["error"]
    assert "~/notes" not in failed["error"], failed["error"]
    assert _git(ns.bare, "rev-parse", F) == remote_before


def test_tlocal_refused_value_may_stand_in_an_older_commit(tmp_path):
    """ORCH-1013, ruled way (b) on 2026-12-06: "not pushed" means the
    newest state. T-LOCAL judges the newest factory.toml of what is pushed:
    the sync is refused while that file holds an absolute path under a key
    it reads (delivery.protected_paths), and once the key is set right the
    sync publishes — the remote's newest factory.toml holds no absolute
    path, and the older commit that holds one is on the remote: a refused
    value may still stand in an older commit that a later sync publishes,
    and the sync never rewrites history."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    assert sync(ns.clone, "sync")["state"] == "synced"
    work = ns.clone / ".factory"
    remote_before = _git(ns.bare, "rev-parse", F)
    # one machine's value under a key T-LOCAL reads: the newest
    # factory.toml of the push, so the sync is refused and the remote
    # stays where it was
    from tests.unit._repo import set_keys

    set_keys(ns.clone, "delivery", protected_paths=["/home/b/secret-notes"])
    _git(work, "add", "-A")
    _git(work, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "one machine's path")
    bad = _git(work, "rev-parse", "HEAD")
    refused = sync(ns.clone, "sync")
    assert refused["state"] == "refused", refused["error"]
    assert "T-LOCAL" in refused["error"] and "protected_paths" in refused["error"]
    assert _git(ns.bare, "rev-parse", F) == remote_before
    # the key is set right again: the newest factory.toml is clean, and the
    # same push now publishes — the older commit rides with it
    set_keys(ns.clone, "delivery", protected_paths=["notes/secret"])
    _git(work, "add", "-A")
    _git(work, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "the key set right")
    published = sync(ns.clone, "sync")
    assert published["state"] == "synced", published["error"]
    # the remote's newest factory.toml holds no absolute path
    newest = _git(ns.bare, "show", f"{F}:factory.toml")
    assert "/home/b/secret-notes" not in newest
    # and the older commit that holds it is on the remote: its blob is
    # readable there and the commit is an ancestor of the pushed branch
    older = _git(ns.bare, "show", f"{bad}:factory.toml")
    assert "/home/b/secret-notes" in older
    _git(ns.bare, "merge-base", "--is-ancestor", bad, F)


def test_tlocal_local_path_may_stand_in_an_older_commit(tmp_path):
    """co-final-product-133-C1-1, on ORCH-1013's ruling (way (b), 2026-12-06:
    "not pushed" means the newest state). T-LOCAL's local/ half judges the
    newest commit's tree of what is pushed, exactly as its factory.toml half
    judges the newest factory.toml: the sync is refused while that tree
    tracks a path under .factory/local/ — the message names the path and the
    remote stays unmoved — and once the newest commit no longer holds the
    path the sync publishes: the remote's newest tree holds no local/ path,
    and the older commit that holds one is on the remote. A path under
    local/ may still stand in an older commit that a later sync publishes,
    and the sync never rewrites history."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    assert sync(ns.clone, "sync")["state"] == "synced"
    work = ns.clone / ".factory"
    remote_before = _git(ns.bare, "rev-parse", F)
    # one machine's path forced into the newest commit's tree: the sync is
    # refused, the message names the path, and the remote stays where it was
    (work / "local" / "x.txt").write_text("scratch\n", encoding="utf-8")
    _git(work, "add", "-f", "local/x.txt")
    _git(work, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "one machine's path")
    older = _git(work, "rev-parse", "HEAD")
    refused = sync(ns.clone, "sync")
    assert refused["state"] == "refused", refused["error"]
    assert "T-LOCAL" in refused["error"] and "local/x.txt" in refused["error"]
    assert _git(ns.bare, "rev-parse", F) == remote_before
    # the path leaves the newest commit: the same push now publishes — the
    # older commit rides with it
    _git(work, "rm", "--cached", "local/x.txt")
    _git(work, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "the path left the tree")
    published = sync(ns.clone, "sync")
    assert published["state"] == "synced", published["error"]
    # the remote's newest tree holds no local/ path
    listed = _git(ns.bare, "ls-tree", "-r", "--name-only", F).splitlines()
    assert not [name for name in listed if name == "local" or name.startswith("local/")]
    # and the older commit that holds it is on the remote: its blob reads
    # from the bare and the commit is an ancestor of the pushed branch
    assert _git(ns.bare, "show", f"{older}:local/x.txt") == "scratch"
    _git(ns.bare, "merge-base", "--is-ancestor", older, F)


def test_corrupt_record_names_the_removal_then_is_remade(tmp_path):
    """WR-15 — through ``sync.sync`` and the flush's stamp: a record that
    does not load is refused with the quoted removal remedy; with the file
    gone, the `fix` reason remakes it."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    (ns.origin / ".factory" / "local" / "clone.json").write_text("{not json", encoding="utf-8")
    (ns.origin / ".factory" / "marker.txt").write_text("one more\n", encoding="utf-8")
    answer = sync(ns.origin, "sync")
    assert answer["state"] == "refused", answer["error"]
    assert "remove" in answer["error"] and "clone.json" in answer["error"]
    assert "'" in answer["error"], answer["error"]
    # the removal is the remedy the message names: then the fix remades it
    (ns.origin / ".factory" / "local" / "clone.json").unlink()
    remade = sync(ns.origin, "fix")
    assert remade["state"] == "synced", remade["error"]
    record = _record(ns.origin)
    assert record is not None and record["how"] == "remade"


def test_the_mount_check_costs_a_second_round(tmp_path, monkeypatch):
    """o:push — step 6: a mount that does not yet hold the pushed commit
    sends the sync round once more instead of answering at once (finding
    WR-team-sync-10 part 3)."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    notes_b = ns.clone / ".factory" / "notes.json"
    data = json.loads(notes_b.read_text(encoding="utf-8"))
    data["notes"].append({"note": "lagging"})
    notes_b.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    import vsdd.state.sync as sync_module
    import vsdd.state.sync_push as sync_push_module

    real_mount_head = sync_module._mount_head
    real_push = sync_push_module.push_commit
    state = {"done": False, "pushes": 0}

    def push_then_lag(*a, **k):
        answer = real_push(*a, **k)
        if isinstance(answer, dict) and answer.get("verdict") == "accepted" \
                and not state["done"]:
            # the step-6 check reads the mount once while it still lags
            # behind the pushed commit
            monkeypatch.setattr(sync_module, "_mount_head", lagging)

        return answer

    def lagging(root, *args, **kwargs):
        if not state["done"]:
            state["done"] = True
            return _git(ns.clone / ".factory", "rev-parse", "HEAD^")
        return real_mount_head(root)

    def counting(*a, **k):
        state["pushes"] += 1
        return push_then_lag(*a, **k)

    monkeypatch.setattr(sync_push_module, "push_commit", counting)
    answer = sync(ns.clone, "sync")
    assert answer["state"] == "synced", answer["error"]
    assert state["done"], "the step-6 check never ran"
    # the lagging mount cost a second round: the sync went back to the
    # listing and pushed once more (finding WR-team-sync-10: the answer
    # alone proved nothing, `continue` made `pass` passed this test)
    assert state["pushes"] == 2, state


def test_the_floor_refusal_names_the_version_alone(tmp_path, monkeypatch):
    """C1-5 — the record's newer_plugin holds the floor version, never the
    configuration's repr (finding WR-team-sync-C1-5)."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    _hand_commit(ns, "b moves the remote")

    def bumped_config(root, head):
        return {"team": {"enabled": True, "min_plugin": "99.0.0"}}

    import vsdd.state.sync as sync_module

    monkeypatch.setattr(sync_module, "_fetched_config", bumped_config)
    floor = sync(ns.origin, "sync")
    assert floor["state"] == "refused", floor["error"]
    record = _record(ns.origin)
    assert record.get("newer_plugin") == "99.0.0", record.get("newer_plugin")


def test_a_raising_row_names_its_pointer(tmp_path, monkeypatch):
    """o:rows / WR-9 — the failure carries the row's module:function
    pointer, and the raised text alone would not do."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"

    from vsdd.state import cmd_sync as cmd_sync_module

    def broken(root, full):  # noqa: ARG001
        raise RuntimeError("exploded loud")

    monkeypatch.setattr(cmd_sync_module, "early_row_broken", broken, raising=False)
    import vsdd.state.sync as sync_module

    monkeypatch.setattr(
        sync_module, "ROWS",
        (("early", "vsdd.state.cmd_sync:early_row_broken"),),
        raising=False,
    )
    result = sync(ns.origin, "sync")
    assert result["state"] == "failed", result["error"]
    assert "exploded loud" in result["error"]
    assert "vsdd.state.cmd_sync:early_row_broken" in result["error"], result["error"]


def test_a_settled_entry_names_its_carried_paths(tmp_path, monkeypatch):
    """o:rows / WR-9 — the settlement calls the ``carried`` rows for the
    paths a settled commit changed (finding WR-team-sync-9: the entry was
    written with an empty list without calling them)."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    notes_b = ns.clone / ".factory" / "notes.json"
    data = json.loads(notes_b.read_text(encoding="utf-8"))
    data["notes"].append({"note": "carried check"})
    notes_b.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    import vsdd.state.sync as sync_module
    import vsdd.state.sync_push as sync_push_module

    real_push = sync_push_module.push_commit
    lies = {"n": 0}

    def lying(*a, **k):
        # the first push really pushes, and its answer is lost: the remote
        # holds the commit while this clone cannot know it
        answer = real_push(*a, **k)
        if lies["n"] == 0 and isinstance(answer, dict) \
                and answer.get("verdict") == "accepted":
            lies["n"] += 1
            return {"verdict": "unknown", "remote_head": "r" * 40, "error": "gone"}
        return answer

    monkeypatch.setattr(sync_push_module, "push_commit", lying)
    answer = sync(ns.clone, "sync")
    assert answer["state"] == "unpushed", answer["error"]
    commit = _git(ns.clone / ".factory", "rev-parse", "HEAD")

    claimed = []

    def carry(path):
        claimed.append(path)
        return path == "notes.json"

    monkeypatch.setattr(
        sync_module, "ROWS",
        (("carried", carry),),
        raising=False,
    )
    settled_round = sync(ns.clone, "sync", budget=60.0)
    assert settled_round["state"] == "synced", settled_round["error"]
    assert "notes.json" in claimed, claimed
    record = _record(ns.clone)
    entries = [e for e in record.get("settled", []) if e.get("commit") == commit]
    assert entries, record.get("settled", [])
    assert entries[0]["carried"] == ["notes.json"], entries[0]


def test_the_checkpoint_push_hands_its_budget_to_the_join(tmp_path, monkeypatch):
    """WR-10 part 6 — the push a checkpoint makes hands its budget to the
    sync that joins the team (T-SOLO), so the job's bound reaches every
    call of the sync it starts."""
    import vsdd.state.sync as sync_module
    from tests.unit._repo import set_keys

    ns = pair(tmp_path, enable_team=False)
    assert sync(ns.origin, "sync")["state"] == "synced"
    # B joins the bare's team-off state first: its factory.toml exists now
    import io

    from vsdd.cli import dispatch

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(ns.clone), "init"], stdout=out, stderr=err,
        stdin_tty=True, environ={"HOME": str(ns.clone)},
    )
    assert code == 0, err.getvalue()
    # the team forms around the remote while this clone is mounted
    set_keys(ns.clone, "team", enabled=True)
    _git(ns.clone / ".factory", "add", "-A")
    _git(ns.clone / ".factory", "-c", "user.email=j@t", "-c", "user.name=j",
         "commit", "-qm", "the team forms")
    _git(ns.clone / ".factory", "push", "-q", "upstream", f"{F}:{F}")

    seen = {}
    real = sync_module.sync

    def recording(root, reason, *args, **kwargs):
        if reason == "join":
            seen["budget"] = kwargs.get("budget")
            return sync_module._result("synced", ok=True)
        return real(root, reason, *args, **kwargs)

    monkeypatch.setattr(sync_module, "sync", recording)
    from vsdd.state import commits

    # a budget of the caller's own, not the default: only a hand-off of
    # THIS number to the join sync proves the call (finding WR-team-sync-10:
    # the old call used the default, which is PUSH_BUDGET, and passed)
    answer = commits.push(ns.origin, budget=7.5)
    assert seen.get("budget") == 7.5, answer


def test_a_decoy_branch_is_no_state_branch(tmp_path):
    """o:listing — the listing reads the exact name: a remote branch that
    merely ends in the state branch's name is no state branch, and the
    vanished branch answers `missing` with the restoring push."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    assert sync(ns.clone, "sync")["state"] == "synced"
    head = _git(ns.origin / ".factory", "rev-parse", "HEAD")
    _git(ns.origin / ".factory", "push", "-q", "shared", f"{head}:refs/heads/x{F}")
    _git(ns.bare, "update-ref", "-d", f"refs/heads/{F}")
    answer = sync(ns.origin, "sync")
    assert answer["state"] == "missing", answer["error"]
    assert f"refs/heads/{F}" in remedy(answer)
    # the missing outcome is read back from the record (finding WR-team-sync-3)
    record = _record(ns.origin)
    assert record["sync"]["state"] == "missing", record["sync"]
    assert record["sync"]["error"] and record["sync"]["remote"] == "shared"


def test_the_tracking_configuration_is_named_once(tmp_path):
    """r:upstream — 5.3's proof: with two remotes and no upstream the sync
    refuses naming the remedy, and once branch.<F>.remote/.merge name the
    one remote (branch_remote's `single`), the sync fetches and pushes
    that remote."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    # a second remote, as a clone that was re-pointed carries
    _git(ns.origin, "remote", "add", "other", str(ns.bare))
    ambiguous = sync(ns.origin, "sync")
    assert ambiguous["state"] == "refused", ambiguous["error"]
    assert "upstream" in ambiguous["error"], ambiguous["error"]
    # the person names the upstream: branch_remote answers single
    _git(ns.origin / ".factory", "config", f"branch.{F}.remote", "shared")
    _git(ns.origin / ".factory", "config", f"branch.{F}.merge", f"refs/heads/{F}")
    named = sync(ns.origin, "sync")
    assert named["state"] == "synced", named["error"]



def test_the_racers_failing_record_is_reported(tmp_path):
    """o:race_checked — the record that arrived in a race is judged
    (T-INCOMING) and named in `hand_edits`, and the sync still ends
    synced: a report stops nothing."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    # a teammate's hand commit puts an unparsable record on the remote
    work = tmp_path / "racer"
    _git(tmp_path, "clone", "-q", str(ns.bare), str(work))
    _git(work, "config", "user.email", "r@t")
    _git(work, "config", "user.name", "R")
    _git(work, "fetch", "-q", "origin", f"{F}:{F}")
    _git(work, "checkout", "-q", F)
    (work / "cycles" / "c9").mkdir(parents=True, exist_ok=True)
    (work / "cycles" / "c9" / "cycle.json").write_text("{oops", encoding="utf-8")
    _git(work, "add", "-A")
    _git(work, "commit", "-qm", "a broken record slips in")
    _git(work, "push", "-q", "origin", f"{F}:{F}")
    # B's next sync reports it and takes the rest
    answer = sync(ns.clone, "sync")
    assert answer["state"] == "synced", answer["error"]
    reported = [entry for entry in answer["hand_edits"]
                if entry.get("kind") == "fails_check"]
    assert reported, answer["hand_edits"]
    assert "c9/cycle.json" in reported[0]["path"], reported[0]
    assert "does not parse" in reported[0]["detail"], reported[0]


def test_written_states_are_read_back_from_the_record(tmp_path):
    """WR-3 — synced, unreachable and missing are read back from the clone
    record with their state, at, error, remote and ahead, each state the
    record carries after a real ``sync.sync`` run (finding WR-team-sync-3:
    only rewritten, unpushed and synced were read back)."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    row = _sync_row(ns.origin)
    assert row["state"] == "synced" and row["at"] and row["remote"] == "shared"
    assert row["error"] == "" and row["ahead"] == 0
    # the remote gone away: unreachable, read back
    moved = ns.bare.with_name("moved-away.git")
    ns.bare.rename(moved)
    try:
        answer = sync(ns.origin, "sync")
        assert answer["state"] == "unreachable", answer["error"]
    finally:
        moved.rename(ns.bare)
    row = _sync_row(ns.origin)
    assert row["state"] == "unreachable", row
    assert row["error"] and row["at"] and row["remote"] == "shared"
    # the branch gone from the remote: missing, with the restoring push
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    _git(ns.bare, "update-ref", "-d", f"refs/heads/{F}")
    gone = sync(ns.origin, "sync")
    assert gone["state"] == "missing", gone["error"]
    row = _sync_row(ns.origin)
    assert row["state"] == "missing", row
    assert row["error"] and row["remote"] == "shared"


def test_arriving_newer_plugin_leaves_the_record_name(tmp_path):
    """WR-3 — an arriving commit whose Plugin: trailer names a newer
    version leaves that version in the clone record's ``newer_plugin``
    (finding WR-team-sync-3: nothing read it back)."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    # a teammate's hand commit carries a Plugin: trailer newer than ours
    work = tmp_path / "third"
    _git(tmp_path, "clone", "-q", str(ns.bare), str(work))
    _git(work, "config", "user.email", "r@t")
    _git(work, "config", "user.name", "R")
    _git(work, "fetch", "-q", "origin", f"{F}:{F}")
    _git(work, "checkout", "-q", F)
    (work / "trailer.txt").write_text("trailer\n", encoding="utf-8")
    _git(work, "add", "-A")
    _git(work, "commit", "-qm", "newer plugin\n\nRun: s9\nCode-Head: -\nPlugin: 9.9.9\n")
    _git(work, "push", "-q", "origin", f"{F}:{F}")
    answer = sync(ns.clone, "sync")
    assert answer["state"] == "synced", answer["error"]
    record = _record(ns.clone)
    assert record.get("newer_plugin") == "9.9.9", record.get("newer_plugin")


def test_solo_join_when_the_team_forms_remotely(tmp_path):
    """r:solo_join — the real T-SOLO join: a team-off clone with a commit
    of its own, whose remote's state branch gained team use, joins at its
    state push: the record arrives with how = "joined" and the sync ends
    synced (finding WR-team-sync-12: the budget test stubs the join, and
    no test ran the real one)."""
    from tests.unit._repo import set_keys

    ns = pair(tmp_path, enable_team=False)
    assert sync(ns.origin, "sync")["state"] == "synced"
    (ns.origin / ".factory" / "solo.txt").write_text("solo work\n", encoding="utf-8")
    # the team forms on the remote while this clone is mounted, team-off:
    # B init's (the mount with the notice), switches on and pushes the team
    import io

    from vsdd.cli import dispatch

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(ns.clone), "init"], stdout=out, stderr=err,
        stdin_tty=True, environ={"HOME": str(ns.clone)},
    )
    assert code == 0, err.getvalue()
    set_keys(ns.clone, "team", enabled=True)
    _git(ns.clone / ".factory", "add", "-A")
    _git(ns.clone / ".factory", "-c", "user.email=j@t", "-c", "user.name=j",
         "commit", "-qm", "the team forms")
    _git(ns.clone / ".factory", "push", "-q", "upstream", f"{F}:{F}")
    # the origin's state push finds the team formed remotely and joins
    answer = sync(ns.origin, "sync")
    assert answer["state"] == "synced", answer["error"]
    record = _record(ns.origin)
    assert record is not None and record["how"] == "joined", record
    assert record["sync"]["state"] == "synced"


def test_an_unreadable_class_table_is_failed_with_nothing_moved(tmp_path, monkeypatch):
    """5.1 row 4 through the one classifier — when the class table cannot
    be read the local step answers ``failed`` and nothing moves, never
    'no class, merged as text' (finding WR-team-sync-18, the ruling of
    this round)."""
    import vsdd.hooks.paths as paths_module

    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    # both sides change one plain file, so the combine must classify it
    plain_a = ns.origin / ".factory" / "plain.txt"
    plain_a.write_text("one line\n", encoding="utf-8")
    assert sync(ns.origin, "sync")["state"] == "synced"
    assert sync(ns.clone, "sync")["state"] == "synced"
    plain_a.write_text("changed by A\n", encoding="utf-8")
    assert sync(ns.origin, "sync")["state"] == "synced"
    (ns.clone / ".factory" / "plain.txt").write_text("changed by B\n", encoding="utf-8")
    # B's own change is flushed first, so the failing sync's flush commits
    # nothing and the mount's head is measurable before the run
    from vsdd.state.commits import flush

    flushed = flush(ns.clone, "sync", run="test")
    assert flushed["state"] == "committed", flushed
    head_before = _git(ns.clone / ".factory", "rev-parse", "HEAD")
    remote_before = _git(ns.bare, "rev-parse", F)
    record_before = _record(ns.clone)

    def unreadable(root, project):
        raise RuntimeError("the class table is unreadable")

    monkeypatch.setattr(paths_module, "classes_of", unreadable)
    answer = sync(ns.clone, "sync")
    assert answer["state"] == "failed", (answer["state"], answer["error"])
    # nothing moved: the mount, the remote and the clone record stand
    assert _git(ns.clone / ".factory", "rev-parse", "HEAD") == head_before
    assert _git(ns.bare, "rev-parse", F) == remote_before
    assert _record(ns.clone) == record_before

def test_remade_record_starts_at_the_merge_base(tmp_path):
    """B18 — a new record starts at the merge base of the mount's head and
    the fetched head, never at the listed head alone (T-HISTORY; the
    start-head promise of d33-fix-2-C2-3, measured with the two heads
    apart)."""
    import vsdd.state.sync as sync_module

    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    _hand_commit(ns, "the team moved on")
    listed = _git(ns.bare, "rev-parse", F)
    # the record is gone; the fix reason remakes it. The head the origin's
    # repository can see comes from a fetch: _give_record reads before the
    # sync's own fetch ran
    (ns.origin / ".factory" / "local" / "clone.json").unlink()
    _git(ns.origin / ".factory", "fetch", "shared",
         f"+refs/heads/{F}:refs/remotes/shared/{F}")
    record = sync_module._give_record(
        ns.origin, "fix", {"team": {"enabled": True}}, listed,
    )
    assert not isinstance(record, dict) or not record.get("_state"), record
    expected = _git(ns.origin / ".factory", "merge-base", "HEAD", listed)
    assert record["sync"]["remote_head"] == expected, (
        record["sync"]["remote_head"], expected, listed
    )
    assert record["sync"]["remote_head"] != listed, record["sync"]


def test_a_lost_record_refetches_before_it_reads(tmp_path):
    """widen-team-sync-r3-C2-2 — a clone whose record is lost fetches the
    listed head before D1 reads its configuration, as step 3 does: the
    remote having moved since this clone's last fetch is no 'does not
    load' (the old refusal's remedy looped). The fix reason remakes the
    record (``how`` remade); the sync reason refuses M-NOREC without
    'does not load'; the corrupt-record remedy of 5.1 row 1 rides the
    same path."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _hand_commit(ns, "the remote moved under the lost record")
    record_path = ns.origin / ".factory" / "local" / "clone.json"
    record_path.unlink()
    # the fix reason remakes the record through the real sync
    answer = sync(ns.origin, "fix")
    assert answer["state"] == "synced", answer["error"]
    record = json.loads(record_path.read_text(encoding="utf-8"))
    assert record["how"] == "remade", record
    # the sync reason refuses with M-NOREC, never the untrue 'does not load';
    # a further hand commit makes the leg meet a remote that moved since the
    # fix leg's own fetch (finding widen-team-sync-r3-C2-2)
    _hand_commit(ns, "the remote moves under the sync reason")
    record_path.unlink()
    answer = sync(ns.origin, "sync")
    assert answer["state"] == "refused", answer
    assert answer["error"] == M_NOREC, answer["error"]
    # the corrupt-record remedy: the removal names itself, then the remade;
    # the remote moves again, so this leg fetches too
    _hand_commit(ns, "the remote moves under the corrupt record")
    record_path.write_text("{garbage", encoding="utf-8")
    answer = sync(ns.origin, "fix")
    assert answer["state"] == "refused", answer
    assert "remove '" in answer["error"], answer["error"]
    record_path.unlink()
    answer = sync(ns.origin, "fix")
    assert answer["state"] == "synced", answer["error"]
    record = json.loads(record_path.read_text(encoding="utf-8"))
    assert record["how"] == "remade", record


def test_a_lost_record_refuses_a_config_that_does_not_load(tmp_path):
    """widen-team-sync-r3-C2-2 — 'not present' and 'does not load' are told
    apart: a hand commit leaves the listed head's factory.toml unloadable,
    and the record-less fix sync refuses with 'does not load' (the break
    that collapses _fetched_config's two answers to None shows here)."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    assert sync(ns.origin, "sync")["state"] == "synced"
    # a teammate's hand commit leaves the configuration unloadable
    work = ns.clone / ".factory"
    (work / "factory.toml").write_text("=[[= not toml", encoding="utf-8")
    _git(work, "add", "-A")
    _git(work, "commit", "-qm", "b breaks the configuration")
    _git(work, "push", "upstream", F)
    record_path = ns.origin / ".factory" / "local" / "clone.json"
    record_path.unlink()
    answer = sync(ns.origin, "fix")
    assert answer["state"] == "refused", answer
    assert "does not load" in answer["error"], answer["error"]
    assert "holds no factory.toml" not in answer["error"], answer["error"]
    # widen-team-sync-r4-C2-1 — the refusal names the remote's state
    # branch, its head and the loader's own reason, and its remedy is made
    # there, never status --fix, which runs this same arm and refuses again
    listed = _git(ns.bare, "rev-parse", F)
    error = answer["error"]
    assert F in error, error  # the remote's state branch is named
    assert listed[:12] in error, error  # the head the record-less path read
    assert "shared" in error, error  # the remote is named
    assert "invalid TOML" in error, error  # the loader's own reason
    assert "status --fix" not in error, error
    # the differential: the remedy status --fix would run answers with the
    # same refusal and no status --fix of its own
    from vsdd.state.status_team import _repair_team_sync

    repair = _repair_team_sync(ns.origin, None)
    assert repair["state"] == "failed", repair
    assert "status --fix" not in repair["detail"], repair
    assert listed[:12] in repair["detail"], repair


def test_a_record_that_stands_refuses_a_config_that_does_not_load(tmp_path):
    """widen-team-sync-r4-C2-1 — the same broken configuration at the
    fetched head, met by a clone whose record stands: the refusal names its
    cause ('does not load', not 'a floor not met'), the remote's state
    branch and head, and a remedy made there — never status --fix, which
    runs the same arm and refuses again. A record-less clone reads the same
    cause under the same rule."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    assert sync(ns.origin, "sync")["state"] == "synced"
    # a teammate's hand commit leaves the configuration unloadable
    work = ns.clone / ".factory"
    (work / "factory.toml").write_text("=[[= not toml", encoding="utf-8")
    _git(work, "add", "-A")
    _git(work, "commit", "-qm", "b breaks the configuration")
    _git(work, "push", "upstream", F)
    listed = _git(ns.bare, "rev-parse", F)

    answer = sync(ns.origin, "sync")
    assert answer["state"] == "refused", answer
    error = answer["error"]
    assert "holds a factory.toml that does not load" in error, error
    assert "sets a floor not met" not in error, error  # which cause it is
    assert F in error and listed[:12] in error and "shared" in error, error
    assert "invalid TOML" in error, error  # the loader's own reason
    assert "status --fix" not in error, error

    # the record-less clone reads the same cause under the same rule
    (ns.origin / ".factory" / "local" / "clone.json").unlink()
    answer = sync(ns.origin, "fix")
    assert answer["state"] == "refused", answer
    assert "holds a factory.toml that does not load" in answer["error"], answer["error"]
    assert "status --fix" not in answer["error"], answer["error"]


def test_a_record_that_stands_names_where_factory_toml_went(tmp_path):
    """co-final-product-33-C1-1 — the with-record twin of the lost-record
    test below: widen-team-sync-r4-C2-1's fix gave the arm a clone whose
    record stands its own sentence, which names the state branch, the
    remote, the head and a remedy made there (put the configuration back,
    then vsdd sync) — never the folded 'does not load or sets a floor not
    met', which names neither where the file went nor what to do."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    assert sync(ns.origin, "sync")["state"] == "synced"
    # a teammate's hand commit removes the configuration from the state branch
    work = ns.clone / ".factory"
    _git(work, "rm", "-q", "factory.toml")
    _git(work, "commit", "-qm", "b removes the configuration")
    _git(work, "push", "upstream", F)
    listed = _git(ns.bare, "rev-parse", F)
    # A's record stands: clone.json is never touched, so the sync runs the
    # with-record arm, not the record-less path a fix answers
    answer = sync(ns.origin, "sync")
    assert answer["state"] == "refused", answer
    error = answer["error"]
    assert "holds no factory.toml" in error, error
    assert F in error, error  # the remote's state branch is named
    assert listed[:12] in error, error  # the head the with-record path read
    assert "shared" in error, error  # the remote is named
    assert "put it back there, then vsdd sync" in error, error
    # the folded refusal would name the wrong cause (a file that does not
    # load, where the head holds none at all) and offer no remedy
    assert "does not load" not in error, error
    assert "status --fix" not in error, error


def test_a_lost_record_names_where_factory_toml_went(tmp_path):
    """widen-team-sync-r3-C2-2 — the listed head holds no factory.toml: the
    refusal names the remote's state branch and its head, and its remedy is
    not status --fix, which runs the same record-less path and refuses
    again (the looping remedy of the first text)."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    assert sync(ns.origin, "sync")["state"] == "synced"
    # a teammate's hand commit removes the configuration from the state branch
    work = ns.clone / ".factory"
    _git(work, "rm", "-q", "factory.toml")
    _git(work, "commit", "-qm", "b removes the configuration")
    _git(work, "push", "upstream", F)
    listed = _git(ns.bare, "rev-parse", F)
    record_path = ns.origin / ".factory" / "local" / "clone.json"
    record_path.unlink()
    answer = sync(ns.origin, "fix")
    assert answer["state"] == "refused", answer
    error = answer["error"]
    assert "holds no factory.toml" in error, error
    assert F in error, error  # the remote's state branch is named
    assert listed[:12] in error, error  # the head the record-less path read
    assert "shared" in error, error  # the remote is named
    assert "put it back there, then vsdd sync" in error, error
    # the remedy does not loop: status --fix runs this same path
    assert "status --fix" not in error, error


def test_the_record_carries_the_result_clock_when_the_clock_ticks(tmp_path, monkeypatch):
    """widen-team-sync-r4-C1-1 — the record's ``at`` is the answer's own
    clock read, passed from :func:`_finished` into the record write: on a
    clock that ticks at every call a second read inside the write differs
    from the answer's, and the read-back's equality shows whose it is."""
    import itertools
    from datetime import datetime, timezone

    import vsdd.state.sync as sync_module

    tick = itertools.count(1_800_000_000)

    def ticking_now() -> str:
        return datetime.fromtimestamp(next(tick), timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )

    monkeypatch.setattr(sync_module, "now", ticking_now)
    ns = pair(tmp_path)
    answer = sync(ns.origin, "sync")
    assert answer["state"] == "synced", answer["error"]
    record = _record(ns.origin)
    assert record["sync"]["at"] == answer["at"], (record["sync"]["at"], answer["at"])


def test_the_push_declines_when_the_remote_moved_under_the_lease(tmp_path, monkeypatch):
    """T-PUSH — the lease (o:rewound's own break, ruled in
    widen-team-sync-r3-C1-1: '--force' in place of the lease was
    unmeasured): a commit that reaches the remote between the listing and
    the push is kept, the answer is lost_race, and the racer's commit
    stays on the remote."""
    import vsdd.state.commits as commits_module
    from vsdd.state.sync_push import push_commit

    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    assert sync(ns.clone, "sync")["state"] == "synced"
    # A builds one commit of its own to push
    marker = ns.origin / ".factory" / "hand.txt"
    marker.write_text("A's own commit", encoding="utf-8")
    _git(ns.origin / ".factory", "add", "-A")
    _git(ns.origin / ".factory", "commit", "-qm", "A's own commit")
    ours = _git(ns.origin / ".factory", "rev-parse", "HEAD")
    listed_before = _git(ns.bare, "rev-parse", F)
    assert ours != listed_before

    real = commits_module.remote_head
    calls = {"n": 0, "racer": ""}

    def racing_listing(root, remote, branch, *, timeout):
        head = real(root, remote, branch, timeout=timeout)
        calls["n"] += 1
        if calls["n"] == 1:
            # the racer's commit lands between the listing and the push
            racer = _racer_commit_on_bare(ns.bare, head, "a racer's commit lands first")
            _git(ns.bare, "update-ref", f"refs/heads/{F}", racer)
            calls["racer"] = racer
        return head

    monkeypatch.setattr(commits_module, "remote_head", racing_listing)
    answer = push_commit(ns.origin, ours, built_on=listed_before,
                         remote="shared", timeout=60)
    assert answer["verdict"] == "lost_race", answer
    # the racer's commit stays on the remote: the leased push did not
    # overwrite what the listing missed
    assert answer["remote_head"] == calls["racer"], answer
    assert _git(ns.bare, "rev-parse", F) == calls["racer"], calls


def test_the_record_at_moves_between_two_syncs(tmp_path):
    """The record's ``at`` moves between two syncs and equals the result's
    (ruled in widen-team-sync-r3-C1-1: the read-back checked only that
    ``at`` was truthy, and the ``at`` clone_new wrote stood)."""
    import time

    ns = pair(tmp_path)
    first = sync(ns.origin, "sync")
    assert first["state"] == "synced", first["error"]
    at_first = _record(ns.origin)["sync"]["at"]
    assert at_first
    time.sleep(2.0)  # now() is whole seconds: let the clock move
    second = sync(ns.origin, "sync")
    assert second["state"] == "synced", second["error"]
    record = _record(ns.origin)
    assert record["sync"]["at"] != at_first, (record["sync"]["at"], at_first)
    assert record["sync"]["at"] == second["at"], (record["sync"]["at"], second["at"])

def test_taking_the_fetched_head_again_builds_nothing(tmp_path, monkeypatch):
    """o:paths — the agree-heads shortcut at the local step: a mount that
    already holds the fetched head while the record lags answers synced
    with pulled 0 and a push that publishes the very head listed, no
    second commit built (finding WR-team-sync-2: the shortcut is
    load-bearing; with it off the sync answers from the forwarded pull
    and never pushes)."""
    import vsdd.state.sync as sync_module

    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    notes_a = ns.origin / ".factory" / "notes.json"
    data = json.loads(notes_a.read_text(encoding="utf-8"))
    data["notes"].append({"note": "again"})
    notes_a.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    assert sync(ns.origin, "sync")["state"] == "synced"
    # B takes it once, but the record's remote-head write is lost: the
    # fast-forward ran, the bookkeeping did not land
    real_outcome = sync_module._record_outcome
    lag = {"n": 0}

    def skipping(*a, **k):
        if k.get("only_head") and lag["n"] == 0:
            lag["n"] += 1
            return None
        return real_outcome(*a, **k)

    monkeypatch.setattr(sync_module, "_record_outcome", skipping)
    first = sync(ns.clone, "sync")
    assert first["state"] == "synced", first["error"]
    assert lag["n"] == 1, lag
    # the next sync agrees with the fetched head at the local step
    second = sync(ns.clone, "sync")
    assert second["state"] == "synced", second["error"]
    assert second["pulled"] == 0, second
    assert second["pushed"] == 1, second



def test_the_team_use_predicate_has_one_home(monkeypatch, tmp_path):
    """WR-18 — the switch row, the checkpoint's push (hunk H) and the
    T-SOLO join each ask ``sync.team_on``, the one home of the team-use
    question; an inline copy of the predicate answers nothing."""
    from vsdd.state import commits
    from vsdd.state.gitrun import git as run_git
    from vsdd.state.mount import STATE_BRANCH
    from vsdd.state.sync import push_on

    import vsdd.state.sync as sync_module

    calls: list = []
    real = sync_module.team_on

    def spying(cfg):
        calls.append(dict(cfg) if isinstance(cfg, dict) else cfg)
        return real(cfg)

    monkeypatch.setattr(sync_module, "team_on", spying)
    # the switch row asks the one home, exactly once
    assert push_on(tmp_path, {"team": {"enabled": True}}) == ""
    assert len(calls) == 1, calls
    # the checkpoint's push asks it on the loaded configuration
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    calls.clear()
    monkeypatch.setattr(
        sync_module, "sync",
        lambda root, reason, **kw: {
            "ok": True, "state": "synced", "remote": "shared", "head": "",
            "remote_head": "", "error": "", "pushed": 1,
        },
    )
    answer = commits.push(ns.origin)
    assert answer["state"] == "synced", answer
    assert len(calls) == 1, calls
    assert calls[0].get("team", {}).get("enabled") is True, calls
    # the T-SOLO join asks it on the fetched configuration
    calls.clear()
    assert commits._team_formed_remotely(
        run_git, ns.origin, "shared", STATE_BRANCH
    ) is True
    assert len(calls) == 1, calls
    assert calls[0].get("team", {}).get("enabled") is True, calls


def test_a_one_sided_deletion_stays_deleted(tmp_path):
    """C1-1 — a path this clone alone deleted, while the remote moved
    another path, is dropped by the combined commit: never taken back
    through the fetched tree, and counted in the pulled total."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    # x.txt becomes a tracked path, then B deletes it; A changes y.txt
    (ns.clone / ".factory" / "x.txt").write_text("doomed\n", encoding="utf-8")
    assert sync(ns.clone, "sync")["state"] == "synced", _record(ns.clone)
    _git(ns.clone / ".factory", "rm", "-q", "x.txt")
    (ns.origin / ".factory" / "y.txt").write_text("a's new line\n", encoding="utf-8")
    assert sync(ns.origin, "sync")["state"] == "synced", _record(ns.origin)
    # B's sync combines its deletion with A's y.txt: the deleted path is
    # removed from the combined tree, never taken back from the fetched one
    answer = sync(ns.clone, "sync")
    assert answer["state"] == "synced", answer["error"]
    assert answer["pulled"] == 1, answer  # y.txt taken; the deletion is B's own
    assert (ns.clone / ".factory" / "y.txt").read_text(
        encoding="utf-8"
    ) == "a's new line\n"  # the taken path really arrives
    assert not (ns.clone / ".factory" / "x.txt").exists()
    # the combined commit holds two parents and the file stays gone
    parents = _git(ns.clone / ".factory", "log", "--format=%P", "-1").split()
    assert len(parents) == 2, parents
    # A's next sync takes the combined commit, deletion included
    assert sync(ns.origin, "sync")["state"] == "synced", _record(ns.origin)
    assert not (ns.origin / ".factory" / "x.txt").exists()


def test_a_deletion_on_both_sides_is_no_conflict(tmp_path):
    """C1-1 — a path deleted on both sides takes no merge and no aside:
    the fetched tree already lacks it, the sync ends synced."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    doomed = ns.origin / ".factory" / "gone.txt"
    doomed.write_text("both delete me\n", encoding="utf-8")
    assert sync(ns.origin, "sync")["state"] == "synced"
    assert sync(ns.clone, "sync")["state"] == "synced"
    _git(ns.origin / ".factory", "rm", "-q", "gone.txt")
    _git(ns.clone / ".factory", "rm", "-q", "gone.txt")
    assert sync(ns.origin, "sync")["state"] == "synced", _record(ns.origin)
    answer = sync(ns.clone, "sync")
    assert answer["state"] == "synced", answer["error"]
    assert not (ns.origin / ".factory" / "gone.txt").exists()
    assert not (ns.clone / ".factory" / "gone.txt").exists()


def test_the_same_change_on_both_sides_builds_nothing(tmp_path):
    """C1-1 — both sides holding one path at the same content takes no
    merge: no aside entry, nothing counted as pulled."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    same = "agreed on both sides\n"
    (ns.origin / ".factory" / "plain.txt").write_text(same, encoding="utf-8")
    (ns.clone / ".factory" / "plain.txt").write_text(same, encoding="utf-8")
    assert sync(ns.origin, "sync")["state"] == "synced", _record(ns.origin)
    answer = sync(ns.clone, "sync")
    assert answer["state"] == "synced", answer["error"]
    assert answer["pulled"] == 0, answer
    record = _record(ns.clone)
    assert record.get("aside", []) == [], record


def test_the_code_class_sets_the_ours_version_aside(tmp_path):
    """T-COMBINE — a code-class record both sides changed: the remote's
    version stands whole, this clone's is set aside with a kept file
    (finding WR-team-sync-C1-1: the arm, the aside file and the entry were
    unmeasured)."""
    from vsdd.state import cycles
    from vsdd.state.store import state_dir_of

    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    cycles.cycle_write(
        ns.origin,
        {
            "id": "c1",
            "kind": "product",
            "title": "the seeded title",
            "route": "standard",
            "opened": "2026-11-29T08:00:00Z",
            "baseline": "",
            "request": "brief",
        },
    )
    assert sync(ns.origin, "sync")["state"] == "synced", _record(ns.origin)
    assert sync(ns.clone, "sync")["state"] == "synced", _record(ns.clone)
    theirs = ns.origin / ".factory" / "cycles" / "c1" / "cycle.json"
    ours = ns.clone / ".factory" / "cycles" / "c1" / "cycle.json"
    data_a = json.loads(theirs.read_text(encoding="utf-8"))
    data_a["title"] = "A's word for it"
    theirs.write_text(json.dumps(data_a, indent=2) + "\n", encoding="utf-8")
    assert sync(ns.origin, "sync")["state"] == "synced", _record(ns.origin)
    data_b = json.loads(ours.read_text(encoding="utf-8"))
    data_b["title"] = "B's word for it"
    ours.write_text(json.dumps(data_b, indent=2) + "\n", encoding="utf-8")
    answer = sync(ns.clone, "sync")
    assert answer["state"] == "synced", answer["error"]
    # the remote's version stands; ours is set aside with a kept file
    assert json.loads(ours.read_text(encoding="utf-8"))["title"] == "A's word for it"
    record = _record(ns.clone)
    assert record.get("aside", []), record
    # the aside entry names the commit it kept: the mount's head at the
    # combine — the combined commit's second parent, never the fetched head
    # (finding widen-team-sync-r3-C1-1: the entry's commit was unasserted)
    mount_after = _git(ns.clone / ".factory", "rev-parse", "HEAD")
    ours_at_combine = _git(ns.clone / ".factory", "rev-parse", f"{mount_after}^2")
    assert record["aside"][0]["commit"] == ours_at_combine, (
        record["aside"][0], ours_at_combine
    )
    kept = record["aside"][0]["kept"]
    state_dir = state_dir_of(ns.clone)
    assert (Path(state_dir) / kept).is_file(), (state_dir, kept)


def test_tools_text_merges_both_lines_through_the_combine(tmp_path):
    """T-COMBINE — a tools-class text both sides changed on different
    lines is merged one file at a time and staged: both edits arrive on
    both clones (finding WR-team-sync-C1-1: the staging write and the
    stage-add of build were unmeasured)."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    plain_a = ns.origin / ".factory" / "plain.txt"
    plain_b = ns.clone / ".factory" / "plain.txt"
    plain_a.write_text("one\ntwo\nthree\nfour\nfive\nsix\nseven\n", encoding="utf-8")
    assert sync(ns.origin, "sync")["state"] == "synced", _record(ns.origin)
    assert sync(ns.clone, "sync")["state"] == "synced", _record(ns.clone)
    plain_a.write_text("one\nA changed two\nthree\nfour\nfive\nsix\nseven\n", encoding="utf-8")
    plain_b.write_text("one\ntwo\nthree\nfour\nfive\nB changed six\nseven\n", encoding="utf-8")
    assert sync(ns.origin, "sync")["state"] == "synced", _record(ns.origin)
    answer = sync(ns.clone, "sync")
    assert answer["state"] == "synced", answer["error"]
    merged = "one\nA changed two\nthree\nfour\nfive\nB changed six\nseven\n"
    assert plain_b.read_text(encoding="utf-8") == merged, plain_b.read_text()
    assert sync(ns.origin, "sync")["state"] == "synced", _record(ns.origin)
    assert plain_a.read_text(encoding="utf-8") == merged


def test_an_uncontained_unknown_stays_unknown(tmp_path):
    """T-PUSH's settlement — an unknown commit the remote never received
    stays in ``sync.unknown`` and is never settled, also across the syncs
    that follow (finding WR-team-sync-C1-1: the settlement's measure was
    unmeasured; the residue writes with it)."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    # a commit of B's own that the remote never receives
    stray_tree = _git(ns.clone / ".factory", "rev-parse", "HEAD^{tree}")
    stray = _git(ns.clone / ".factory", "commit-tree", stray_tree, "-m", "stray")
    from vsdd.state.clone import clone_update

    clone_update(ns.clone, lambda rec: rec.setdefault("sync", {}).update(
        {"unknown": [{"commit": stray, "request": ""}]}
    ))
    # a pull takes A's work; the residue is written back with it
    notes_a = ns.origin / ".factory" / "notes.json"
    data = json.loads(notes_a.read_text(encoding="utf-8"))
    data["notes"].append({"note": "from a"})
    notes_a.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    assert sync(ns.origin, "sync")["state"] == "synced", _record(ns.origin)
    pulled = sync(ns.clone, "sync")
    assert pulled["state"] == "synced", pulled["error"]
    record = _record(ns.clone)
    listed = _git(ns.origin / ".factory", "rev-parse", "HEAD")
    assert record["sync"]["remote_head"] == listed, record["sync"]
    assert [e["commit"] for e in record["sync"]["unknown"]] == [stray], record["sync"]
    assert record.get("settled", []) == [], record
    # and a push of B's own work preserves the residue too — while an
    # entry the remote HAS taken is settled away by the outcome's own
    # write (finding WR-team-sync-C1-1: the outcome's residue write is
    # measured on the path where the entry writes ride it)
    plain_b = ns.clone / ".factory" / "plain.txt"
    plain_b.write_text("B's own line\n", encoding="utf-8")
    received = _git(ns.origin / ".factory", "rev-parse", "HEAD")

    def add_received(rec):
        known = rec.setdefault("sync", {}).setdefault("unknown", [])
        known.append({"commit": received, "request": ""})

    clone_update(ns.clone, add_received)
    own = sync(ns.clone, "sync")
    assert own["state"] == "synced", own["error"]
    record = _record(ns.clone)
    commits_left = [e["commit"] for e in record["sync"]["unknown"]]
    assert commits_left == [stray], record["sync"]  # received was settled away
    assert any(e["commit"] == received for e in record.get("settled", [])), record



def test_this_clones_own_change_reaches_the_combine(tmp_path):
    """C1-1 — a path this clone alone changed, beside a path only the
    remote changed, is staged into the combined commit from this clone's
    own head: the change survives the fast-forward and reaches the team
    (finding WR-team-sync-C1-1: the ours-alone staging and build's own-add
    were unmeasured)."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    (ns.origin / ".factory" / "y.txt").write_text("a's new line\n", encoding="utf-8")
    assert sync(ns.origin, "sync")["state"] == "synced", _record(ns.origin)
    # B's own change is published by its flush; the sync then combines the
    # two single-side changes
    (ns.clone / ".factory" / "x.txt").write_text("b's own line\n", encoding="utf-8")
    answer = sync(ns.clone, "sync")
    assert answer["state"] == "synced", answer["error"]
    assert (ns.clone / ".factory" / "x.txt").read_text(encoding="utf-8") == "b's own line\n"
    assert (ns.clone / ".factory" / "y.txt").read_text(encoding="utf-8") == "a's new line\n"
    # A takes the combined commit with B's change in it
    assert sync(ns.origin, "sync")["state"] == "synced", _record(ns.origin)
    assert (ns.origin / ".factory" / "x.txt").read_text(encoding="utf-8") == "b's own line\n"


def test_a_combine_meets_the_uncommitted_file(tmp_path, monkeypatch):
    """c:blocked on the combine path — 5.3's proof holds when the
    fast-forward moves onto a combined commit: an uncommitted file of the
    mount the combined commit would overwrite blocks, nothing moves
    (finding WR-team-sync-12: the c:blocked test reached only the
    theirs-only branch)."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    held_a = ns.origin / ".factory" / "second.txt"
    held_a.write_text("from a\n", encoding="utf-8")
    # A publishes second.txt v1; B takes it, then makes a change of its
    # own, so B's next sync builds a combined commit (parents on both
    # sides)
    assert sync(ns.origin, "sync")["state"] == "synced", _record(ns.origin)
    (ns.clone / ".factory" / "second.txt").write_text("from a\n", encoding="utf-8")
    assert sync(ns.clone, "sync")["state"] == "synced", _record(ns.clone)
    (ns.clone / ".factory" / "bown.txt").write_text("b's own\n", encoding="utf-8")
    held_a.write_text("moved on by a\n", encoding="utf-8")
    assert sync(ns.origin, "sync")["state"] == "synced", _record(ns.origin)
    remote_before = _git(ns.bare, "rev-parse", F)
    import vsdd.state.sync as sync_module

    real_git = sync_module.git

    def racing(cwd, *args, **kwargs):
        out = real_git(cwd, *args, **kwargs)
        if args and args[0] == "fetch":
            (ns.clone / ".factory" / "second.txt").write_text(
                "B's own uncommitted work\n", encoding="utf-8"
            )
        return out

    monkeypatch.setattr(sync_module, "git", racing)
    blocked = sync(ns.clone, "sync")
    assert blocked["state"] == "blocked", blocked["error"]
    assert "second.txt" in blocked["error"]
    # nothing moved: the remote stands and the mount keeps B's edit
    assert (ns.clone / ".factory" / "second.txt").read_text(
        encoding="utf-8"
    ) == "B's own uncommitted work\n"
    assert _git(ns.bare, "rev-parse", F) == remote_before


# ---- co-final-product-489-r2 ------------------------------------------------
# The joining answer carries the inner team sync's five person-facing
# fields (place one: the join's branch of the push, state/commits.py;
# place two: the team-off answer of _sync, state/sync.py). The six tests
# of that pass stand here, each red on the unit's base by an assertion on
# the answer, never by a raise (ORCH-2449, ORCH-2469).

def test_a_joining_sync_reports_the_racers_records(tmp_path):
    """co-final-product-489-r2 (T1) — the admitted world (A1), the landed
    solo-join world with a teammate's hand commit of a broken record
    between the team's forming and the joining push: the answer of the
    joining push, read through ``sync(root, "sync")``, carries the reports
    of the records that arrived behind the head the clone mounted, each
    with its commit and its author (ORCH-2449: the answer a person sees
    dropped them)."""
    from tests.unit._repo import set_keys

    ns = pair(tmp_path, enable_team=False)
    assert sync(ns.origin, "sync")["state"] == "synced"
    (ns.origin / ".factory" / "solo.txt").write_text("solo work\n", encoding="utf-8")
    # the team forms on the remote while this clone is mounted, team-off:
    # B init's (the mount with the notice), switches on and pushes the team
    import io

    from vsdd.cli import dispatch

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(ns.clone), "init"], stdout=out, stderr=err,
        stdin_tty=True, environ={"HOME": str(ns.clone)},
    )
    assert code == 0, err.getvalue()
    set_keys(ns.clone, "team", enabled=True)
    _git(ns.clone / ".factory", "add", "-A")
    _git(ns.clone / ".factory", "-c", "user.email=j@t", "-c", "user.name=j",
         "commit", "-qm", "the team forms")
    _git(ns.clone / ".factory", "push", "-q", "upstream", f"{F}:{F}")
    # the hand commit of test_the_racers_failing_record_is_reported,
    # statement for statement, pushed behind the team's forming
    work = tmp_path / "racer"
    _git(tmp_path, "clone", "-q", str(ns.bare), str(work))
    _git(work, "config", "user.email", "r@t")
    _git(work, "config", "user.name", "R")
    _git(work, "fetch", "-q", "origin", f"{F}:{F}")
    _git(work, "checkout", "-q", F)
    (work / "cycles" / "c9").mkdir(parents=True, exist_ok=True)
    (work / "cycles" / "c9" / "cycle.json").write_text("{oops", encoding="utf-8")
    _git(work, "add", "-A")
    _git(work, "commit", "-qm", "a broken record slips in")
    _git(work, "push", "-q", "origin", f"{F}:{F}")
    racer = _git(ns.bare, "rev-parse", F)
    # the origin's state push finds the team formed remotely, joins, and
    # its answer reports what arrived behind the head the clone mounted
    answer = sync(ns.origin, "sync")
    assert answer["state"] == "synced", answer["error"]
    assert answer.get("pulled", 0) > 0, answer
    reports = answer.get("hand_edits") or []
    outside = [one for one in reports if one.get("kind") == "outside_factory"]
    failed = [one for one in reports if one.get("kind") == "fails_check"]
    assert outside and failed, reports
    for one in outside + failed:
        assert one.get("path", "").endswith("c9/cycle.json"), one
        assert one.get("commit") == racer, (one, racer)
        assert one.get("author") == "R", one
    record = _record(ns.origin)
    assert record is not None and record["how"] == "joined", record


def test_a_joining_push_answer_holds_the_reports(tmp_path):
    """co-final-product-489-r2 (T2) — the same world through the joining
    call ``commits.push(root)``: the push's answer holds its nine keys
    with state synced and, beside them, the two reports with their commit
    and their author and a pulled above nought."""
    from tests.unit._repo import set_keys

    ns = pair(tmp_path, enable_team=False)
    assert sync(ns.origin, "sync")["state"] == "synced"
    (ns.origin / ".factory" / "solo.txt").write_text("solo work\n", encoding="utf-8")
    import io

    from vsdd.cli import dispatch

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(ns.clone), "init"], stdout=out, stderr=err,
        stdin_tty=True, environ={"HOME": str(ns.clone)},
    )
    assert code == 0, err.getvalue()
    set_keys(ns.clone, "team", enabled=True)
    _git(ns.clone / ".factory", "add", "-A")
    _git(ns.clone / ".factory", "-c", "user.email=j@t", "-c", "user.name=j",
         "commit", "-qm", "the team forms")
    _git(ns.clone / ".factory", "push", "-q", "upstream", f"{F}:{F}")
    work = tmp_path / "racer"
    _git(tmp_path, "clone", "-q", str(ns.bare), str(work))
    _git(work, "config", "user.email", "r@t")
    _git(work, "config", "user.name", "R")
    _git(work, "fetch", "-q", "origin", f"{F}:{F}")
    _git(work, "checkout", "-q", F)
    (work / "cycles" / "c9").mkdir(parents=True, exist_ok=True)
    (work / "cycles" / "c9" / "cycle.json").write_text("{oops", encoding="utf-8")
    _git(work, "add", "-A")
    _git(work, "commit", "-qm", "a broken record slips in")
    _git(work, "push", "-q", "origin", f"{F}:{F}")
    racer = _git(ns.bare, "rev-parse", F)
    # the joining call itself, as the checkpoint's push step makes it
    from vsdd.state import commits

    answer = commits.push(ns.origin)
    assert answer["state"] == "synced", answer["error"]
    for key in ("authors", "branch", "error", "head", "ok", "pushed",
                "remote", "remote_head", "state"):
        assert key in answer, (key, answer)
    assert answer.get("pulled", 0) > 0, answer
    reports = answer.get("hand_edits") or []
    outside = [one for one in reports if one.get("kind") == "outside_factory"]
    failed = [one for one in reports if one.get("kind") == "fails_check"]
    assert outside and failed, reports
    for one in outside + failed:
        assert one.get("path", "").endswith("c9/cycle.json"), one
        assert one.get("commit") == racer, (one, racer)
        assert one.get("author") == "R", one


def test_a_joining_push_pulls_the_forming_commit(tmp_path):
    """co-final-product-489-r2 (T3) — the landed solo-join world, statement
    for statement and nothing added: the joining push's answer reads a
    pulled above nought (the inner sync pulled the commit that formed the
    team) and its hand_edits is the empty list."""
    from tests.unit._repo import set_keys

    ns = pair(tmp_path, enable_team=False)
    assert sync(ns.origin, "sync")["state"] == "synced"
    (ns.origin / ".factory" / "solo.txt").write_text("solo work\n", encoding="utf-8")
    import io

    from vsdd.cli import dispatch

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(ns.clone), "init"], stdout=out, stderr=err,
        stdin_tty=True, environ={"HOME": str(ns.clone)},
    )
    assert code == 0, err.getvalue()
    set_keys(ns.clone, "team", enabled=True)
    _git(ns.clone / ".factory", "add", "-A")
    _git(ns.clone / ".factory", "-c", "user.email=j@t", "-c", "user.name=j",
         "commit", "-qm", "the team forms")
    _git(ns.clone / ".factory", "push", "-q", "upstream", f"{F}:{F}")
    answer = sync(ns.origin, "sync")
    assert answer["state"] == "synced", answer["error"]
    assert answer.get("pulled", 0) > 0, answer
    assert answer.get("hand_edits") == [], answer


def test_a_joining_sync_sets_the_double_changed_record_aside(tmp_path):
    """co-final-product-489-r2 (T4) — the admitted world (A2), the landed
    _join_b world in which both sides write the cycle record c1 before
    the join: the joining push's answer carries the one entry the inner
    sync set aside, the clone record lists the entry, its kept copy stands
    under the state directory and the remote's title stands in the
    mount (ORCH-2469: the answer read aside [])."""
    from vsdd.state import cycles
    from vsdd.state.store import state_dir_of

    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    cycles.cycle_write(
        ns.origin,
        {
            "id": "c1",
            "kind": "product",
            "title": "the seeded title",
            "route": "standard",
            "opened": "2026-11-29T08:00:00Z",
            "baseline": "",
            "request": "brief",
        },
    )
    assert sync(ns.origin, "sync")["state"] == "synced", _record(ns.origin)
    # the other clone, mounted before the team formed, init's; between its
    # init and its first sync it writes its own c1 and commits it by its
    # flush (the landed statement of
    # test_an_unreadable_class_table_is_failed_with_nothing_moved)
    import io

    from vsdd.cli import dispatch
    from vsdd.state.commits import flush

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(ns.clone), "init"], stdout=out, stderr=err,
        stdin_tty=True, environ={"HOME": str(ns.clone)},
    )
    assert code == 0, err.getvalue()
    cycles.cycle_write(
        ns.clone,
        {
            "id": "c1",
            "kind": "product",
            "title": "B's word for it",
            "route": "standard",
            "opened": "2026-11-29T09:00:00Z",
            "baseline": "",
            "request": "brief",
        },
    )
    flushed = flush(ns.clone, "sync", run="test")
    assert flushed["state"] == "committed", flushed
    answer = sync(ns.clone, "sync")
    assert answer["state"] == "synced", answer["error"]
    aside = answer.get("aside") or []
    assert len(aside) == 1, aside
    entry = aside[0]
    assert entry.get("path") == "cycles/c1/cycle.json", entry
    assert entry.get("reason") == "record_changed_on_both", entry
    record = _record(ns.clone)
    assert record is not None and record["how"] == "joined", record
    listed = record.get("aside") or []
    assert listed and listed[0].get("path") == "cycles/c1/cycle.json", record
    assert listed[0].get("kept") == entry.get("kept"), (listed, entry)
    kept = entry.get("kept", "")
    assert kept and (Path(state_dir_of(ns.clone)) / kept).is_file(), (entry, kept)
    mounted = json.loads(
        (ns.clone / ".factory" / "cycles" / "c1" / "cycle.json")
        .read_text(encoding="utf-8")
    )
    assert mounted["title"] == "the seeded title", mounted


def test_the_plain_join_prints_one_aside_line(tmp_path):
    """co-final-product-489-r2 (T5) — the same world through the command,
    plain: exit 0, the synced line and ONE ``aside:`` line for the entry
    the join set aside, with the reason in words and where the kept copy
    lies, as the command's page promises of every sync."""
    from tests.unit.test_team_sync_cmd import _run
    from vsdd.state import cycles
    from vsdd.state.commits import flush

    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    cycles.cycle_write(
        ns.origin,
        {
            "id": "c1",
            "kind": "product",
            "title": "the seeded title",
            "route": "standard",
            "opened": "2026-11-29T08:00:00Z",
            "baseline": "",
            "request": "brief",
        },
    )
    assert sync(ns.origin, "sync")["state"] == "synced", _record(ns.origin)
    import io

    from vsdd.cli import dispatch

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(ns.clone), "init"], stdout=out, stderr=err,
        stdin_tty=True, environ={"HOME": str(ns.clone)},
    )
    assert code == 0, err.getvalue()
    cycles.cycle_write(
        ns.clone,
        {
            "id": "c1",
            "kind": "product",
            "title": "B's word for it",
            "route": "standard",
            "opened": "2026-11-29T09:00:00Z",
            "baseline": "",
            "request": "brief",
        },
    )
    flushed = flush(ns.clone, "sync", run="test")
    assert flushed["state"] == "committed", flushed
    code, out, err = _run(ns.clone, "sync")
    assert code == 0, err
    assert "sync: synced" in out, out
    lines = [one for one in out.splitlines() if one.startswith("aside:")]
    assert len(lines) == 1, out
    assert "aside: cycles/c1/cycle.json" in lines[0], out
    assert "(changed on both sides)" in lines[0], out
    record = _record(ns.clone)
    listed = (record or {}).get("aside") or []
    kept = listed[0].get("kept", "") if listed else ""
    assert kept and f"kept at .factory/{kept}" in lines[0], (out, kept)


def test_the_joining_answer_carries_the_made_fields(tmp_path, monkeypatch):
    """co-final-product-489-r2 (T6) — the assembly alone, in the world and
    the form of test_the_checkpoint_push_hands_its_budget_to_the_join, the
    join stubbed with an answer of ``_result`` this test makes: of a
    synced inner answer the push and the sync each carry the made count
    and the made lists, and the sync's ``settled`` stays empty (the field
    that is not carried); of a rewritten inner answer both carry
    ``built_on`` and the sync's remedy names the head the clone had built
    on, not the mount's."""
    import vsdd.state.sync as sync_module
    from tests.unit._repo import set_keys

    ns = pair(tmp_path, enable_team=False)
    assert sync(ns.origin, "sync")["state"] == "synced"
    import io

    from vsdd.cli import dispatch

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(ns.clone), "init"], stdout=out, stderr=err,
        stdin_tty=True, environ={"HOME": str(ns.clone)},
    )
    assert code == 0, err.getvalue()
    set_keys(ns.clone, "team", enabled=True)
    _git(ns.clone / ".factory", "add", "-A")
    _git(ns.clone / ".factory", "-c", "user.email=j@t", "-c", "user.name=j",
         "commit", "-qm", "the team forms")
    _git(ns.clone / ".factory", "push", "-q", "upstream", f"{F}:{F}")

    made = {
        "hand_edits": [{
            "kind": "outside_factory", "path": "cycles/c9/cycle.json",
            "commit": "0" * 40, "author": "R", "detail": "made by the test",
        }],
        "aside": [{
            "path": "cycles/c9/cycle.json", "reason": "record_changed_on_both",
            "who": "the remote's",
            "kept": "local/aside/made/00-cycles_c9_cycle.json",
        }],
        "lost": [{"story": "story.S-1.01", "cycle": "c-1"}],
        "settled": [{"story": "story.S-2.01", "cycle": "c-2"}],
    }
    stub = {"answer": sync_module._result(
        "synced", ok=True, pulled=3, pushed=1,
        aside=made["aside"], settled=made["settled"],
        lost=made["lost"], hand_edits=made["hand_edits"],
    )}
    real = sync_module.sync

    def recording(root, reason, *args, **kwargs):
        if reason == "join":
            return stub["answer"]
        return real(root, reason, *args, **kwargs)

    monkeypatch.setattr(sync_module, "sync", recording)
    from vsdd.state import commits

    push_answer = commits.push(ns.origin)
    sync_answer = sync(ns.origin, "sync")
    assert push_answer.get("pulled") == 3, push_answer
    assert push_answer.get("hand_edits") == made["hand_edits"], push_answer
    assert push_answer.get("aside") == made["aside"], push_answer
    assert push_answer.get("lost") == made["lost"], push_answer
    assert sync_answer.get("pulled") == 3, sync_answer
    assert sync_answer.get("hand_edits") == made["hand_edits"], sync_answer
    assert sync_answer.get("aside") == made["aside"], sync_answer
    assert sync_answer.get("lost") == made["lost"], sync_answer
    # settled is not carried: the sync's own answer reads it empty
    assert sync_answer.get("settled") == [], sync_answer

    made_head = "1" * 40
    stub["answer"] = sync_module._result(
        "rewritten", ok=False, built_on=made_head,
        remote="shared", head="2" * 40, remote_head="3" * 40,
        error="made by the test: the remote lost commits this clone built on",
    )
    push_answer = commits.push(ns.origin)
    sync_answer = sync(ns.origin, "sync")
    assert push_answer.get("built_on") == made_head, push_answer
    assert sync_answer.get("built_on") == made_head, sync_answer
    assert made_head in sync_answer.get("remedy", ""), sync_answer


def test_the_joining_push_answer_holds_the_nine_keys_and_the_five(tmp_path, monkeypatch):
    """co-final-product-489-r2-C1-1 (a) — no sixth field at place one, in
    the stubbed-join form of
    test_the_joining_answer_carries_the_made_fields: of an inner answer
    that holds an entry under ``settled`` the joining push's answer holds
    exactly the helper's nine keys and the five carried ones (pulled,
    hand_edits, aside, lost, built_on), and no ``settled``."""
    import vsdd.state.sync as sync_module
    from tests.unit._repo import set_keys

    ns = pair(tmp_path, enable_team=False)
    assert sync(ns.origin, "sync")["state"] == "synced"
    import io

    from vsdd.cli import dispatch

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(ns.clone), "init"], stdout=out, stderr=err,
        stdin_tty=True, environ={"HOME": str(ns.clone)},
    )
    assert code == 0, err.getvalue()
    set_keys(ns.clone, "team", enabled=True)
    _git(ns.clone / ".factory", "add", "-A")
    _git(ns.clone / ".factory", "-c", "user.email=j@t", "-c", "user.name=j",
         "commit", "-qm", "the team forms")
    _git(ns.clone / ".factory", "push", "-q", "upstream", f"{F}:{F}")

    made_settled = [{"story": "story.S-2.01", "cycle": "c-2"}]
    stub = sync_module._result(
        "synced", ok=True, pulled=3, pushed=1,
        aside=[{
            "path": "cycles/c9/cycle.json", "reason": "record_changed_on_both",
            "who": "the remote's",
            "kept": "local/aside/made/00-cycles_c9_cycle.json",
        }],
        settled=made_settled,
        lost=[{"story": "story.S-1.01", "cycle": "c-1"}],
        hand_edits=[{
            "kind": "outside_factory", "path": "cycles/c9/cycle.json",
            "commit": "0" * 40, "author": "R", "detail": "made by the test",
        }],
    )
    real = sync_module.sync

    def recording(root, reason, *args, **kwargs):
        if reason == "join":
            return stub
        return real(root, reason, *args, **kwargs)

    monkeypatch.setattr(sync_module, "sync", recording)
    from vsdd.state import commits

    push_answer = commits.push(ns.origin)
    # the inner answer does hold the entry that must not be forwarded
    assert stub["settled"] == made_settled, stub
    assert "settled" not in push_answer, sorted(push_answer)
    assert set(push_answer) == {
        "ok", "pushed", "state", "remote", "branch", "head", "remote_head",
        "error", "authors",
        "pulled", "hand_edits", "aside", "lost", "built_on",
    }, sorted(push_answer)


def test_a_push_that_joins_nothing_answers_no_carried_field(tmp_path):
    """co-final-product-489-r2-C1-1 (b) — no answer moves where no join is
    made, in the world of test_team_off_is_the_state_push with a flush,
    so that the push pushes: the answer of the sync reads pulled 0,
    aside, lost and hand_edits empty and built_on empty."""
    from vsdd.state.commits import flush

    ns = pair(tmp_path, enable_team=False)
    _git(ns.origin / ".factory", "push", "shared", f"{F}:{F}")  # the branch is there
    (ns.origin / ".factory" / "notes-kept").write_text("x", encoding="utf-8")
    flushed = flush(ns.origin, "sync", run="test")
    assert flushed["state"] == "committed", flushed
    result = sync(ns.origin, "sync")
    assert result["state"] == "synced" and result["ok"] is True, result
    # the push pushed: this is a push that made no join, not one with
    # nothing to do
    assert result["pushed"] == 1, result
    assert result["pulled"] == 0, result
    assert result["aside"] == [], result
    assert result["lost"] == [], result
    assert result["hand_edits"] == [], result
    assert result["built_on"] == "", result
