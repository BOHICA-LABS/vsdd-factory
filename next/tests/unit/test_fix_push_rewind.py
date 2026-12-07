"""The push's witness and its refusal sentences (the round fix-push-rewind).

ORCH-101: the push at flush judges a rewound remote by the head the tool
itself judged — the clone record's ``sync.remote_head`` (T-PUSH's ``reads``;
T-HISTORY's one home) or, where the clone has no record, the solo witness
``.factory/local/push.json`` — and never by git's tracking ref, which every
fetch and push moves — the product's own fetch among them. The push makes no
clone record: a record's presence is team use's own reading
(fix-push-rewind-C1-1). A clone whose witness is empty answers ``missing``
for a deleted remote branch it has fetched before
(fix-push-rewind-C1-2). ORCH-95: the refusal of a state push says that team
use is turned on first, on the clone that has the project, and names no line
of configuration (decision D33; the wording rule of ORCH-94).

The further pass (fix-push-rewind-r2): the witness never stays behind a push
that ended ``synced``, pushed or not (W2, ORCH-904); a clone with no witness
that has fetched the branch before judges by what it fetched, once, and
keeps it (W3); a person's deletion under ``local/`` is committed as on the
base (W4); the solo witness is written whole or not at all, through the
store's own atomic writer, and a witness that does not read answers
``failed`` with one sentence that names the file and the remedy (W5).
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys

from vsdd.state import commits
from vsdd.state import cycles
from vsdd.state import stuck
from vsdd.state import mount as mount_module
from vsdd.state.clone import clone_new, clone_read, default_label
from vsdd.state.sync import sync
import tests.unit.state_fixtures as fx
import tests.unit.test_records_locks_push as landed
from tests.unit._repo import set_keys

BRANCH = mount_module.STATE_BRANCH
WITNESS = ".factory/local/push.json"


def _root(tmp_path):
    """The landed suite's arrangement: a project with a remote, push on,
    two state commits pushed by the product; C1 the first, C2 the second.
    Team use is off throughout: no clone record is ever made here — the
    witness of every push is the solo store."""
    root = fx.make_project(tmp_path, remote=True)
    set_keys(root, "state", push=True)
    bare = root.parent / "remote.git"
    assert commits.push(root)["state"] == "synced"
    notes = root / ".factory" / "notes.json"
    notes.write_text('{\n  "notes": [ "second" ]\n}\n', encoding="utf-8")
    assert commits.flush(root, "a second state commit")["state"] == "committed"
    assert commits.push(root)["state"] == "synced"
    ancestor = fx.git_out(root / ".factory", "rev-parse", "HEAD~1").strip()
    return root, bare, ancestor


def _rewound_remote_head(bare) -> str:
    return fx.git_out(bare, "rev-parse", f"refs/heads/{BRANCH}").strip()


def _witness(root) -> str:
    """The solo witness's head, ``''`` while there is none."""
    path = root / ".factory" / "local" / "push.json"
    if not path.exists():
        return ""
    return str(json.loads(path.read_text(encoding="utf-8"))["remote_head"])


def _run_written(root, error: str, marker: str, **subs) -> None:
    """Run the command a message names, as written: the text after
    ``marker``, with the placeholders given, through the shell from the
    project root."""
    _, _, tail = error.partition(marker)
    assert tail.strip(), error
    for placeholder, value in subs.items():
        tail = tail.replace(placeholder, value)
    subprocess.run(
        ["sh", "-c", tail.strip()], cwd=str(root), check=True,
        capture_output=True, env=fx.git_env(),
    )


def _open(root, cid: str, kind: str, opened: str) -> None:
    """One open cycle of a given kind, written by the real store."""
    cycles.cycle_write(
        root,
        {
            "id": cid,
            "kind": kind,
            "title": f"Cycle {cid}",
            "route": "standard",
            "opened": opened,
            "baseline": "",
            "request": "brief",
        },
    )


def _hold_flush_lock(root, hold_seconds: str = "10"):
    """A child process that holds ``flush.lock`` the way another program of
    the person's machine would (the landed suite's pattern): the lock is
    held from the moment ``held`` is printed until the caller kills it."""
    lock_file = root / ".factory" / "local" / "flush.lock"
    holder = subprocess.Popen(
        [
            sys.executable, "-I", "-c",
            "import fcntl, os, time\n"
            f"fd = os.open({str(lock_file)!r}, os.O_RDWR | os.O_CREAT)\n"
            "fcntl.flock(fd, fcntl.LOCK_EX)\n"
            "print('held', flush=True)\n"
            f"time.sleep({hold_seconds})\n",
        ],
        stdout=subprocess.PIPE,
        text=True,
    )
    assert holder.stdout.readline().strip() == "held"
    return holder


# --------------------------------------------------------------- ORCH-101 ---


def test_a_fetch_by_hand_moves_nothing_of_the_verdict(tmp_path):
    """ORCH-101 (2): the remote rewound, then ``git fetch <remote>`` in the
    mount — a person, or an editor that fetches by itself: the push still
    answers ``rewritten``, nothing pushed, the remote where it was."""
    root, bare, ancestor = _root(tmp_path)
    fx.git(bare, "update-ref", f"refs/heads/{BRANCH}", ancestor)
    fx.git(root / ".factory", "fetch", "origin")
    result = commits.push(root)
    assert result["state"] == "rewritten", result
    assert result["pushed"] is False
    assert _rewound_remote_head(bare) == ancestor


def test_a_forced_push_from_this_clone_is_judged_like_any_other(tmp_path):
    """ORCH-101 (3), ruled: the tool cannot tell whose hand moved the remote
    back, so a rewind pushed from this clone by the remote's name is judged
    as any other: ``rewritten``, nothing pushed."""
    root, bare, ancestor = _root(tmp_path)
    fx.git(
        root / ".factory", "push", "--force", "origin",
        f"{ancestor}:refs/heads/{BRANCH}",
    )
    result = commits.push(root)
    assert result["state"] == "rewritten", result
    assert result["pushed"] is False
    assert _rewound_remote_head(bare) == ancestor


def test_rewritten_at_every_push_until_a_way_out(tmp_path):
    """fix-push-rewind-C1-1 (c), the boundary of the first bug the round
    fixed: ``rewritten`` is answered at EVERY push, never only once — the
    removed commits do not come back at the second or the third push unasked
    (the bound: nothing removed from the remote is put back unasked)."""
    root, bare, ancestor = _root(tmp_path)
    fx.git(bare, "update-ref", f"refs/heads/{BRANCH}", ancestor)
    for _ in (1, 2, 3):
        result = commits.push(root)
        assert result["state"] == "rewritten", result
        assert result["pushed"] is False
        assert _rewound_remote_head(bare) == ancestor


def test_the_mount_moved_onto_the_remotes_history_pushes(tmp_path):
    """ORCH-101, T-HISTORY's way out (a): a person moves the mount onto the
    remote's history with git — `reset --hard` to the tracking ref the
    judging fetch refreshed — and the next push is `synced` without pushing;
    a new state commit built there pushes, and the witness names it."""
    root, bare, ancestor = _root(tmp_path)
    fx.git(bare, "update-ref", f"refs/heads/{BRANCH}", ancestor)
    assert commits.push(root)["state"] == "rewritten"
    # The mount onto the remote's history: the mount's head becomes the
    # ancestor the remote holds.
    fx.git(root / ".factory", "reset", "--hard", f"refs/remotes/origin/{BRANCH}")
    result = commits.push(root)
    assert result["state"] == "synced", result
    assert result["pushed"] is False
    # A new state commit builds on the remote's history and pushes.
    notes = root / ".factory" / "notes.json"
    notes.write_text('{\n  "notes": [ "third" ]\n}\n', encoding="utf-8")
    assert commits.flush(root, "a third state commit")["state"] == "committed"
    final = commits.push(root)
    assert final["state"] == "synced" and final["pushed"] is True, final
    assert _rewound_remote_head(bare) == final["head"]
    assert _witness(root) == final["head"]
    # And from then the witness judges again: the same rewind is refused.
    fx.git(bare, "update-ref", f"refs/heads/{BRANCH}", ancestor)
    again = commits.push(root)
    assert again["state"] == "rewritten", again


def test_the_mount_rebuilt_on_the_remotes_history_pushes(tmp_path):
    """T-HISTORY's way out (a), taken at one stroke: the person rewinds the
    remote and rebuilds the mount on the remote's history before the next
    push — a new state commit whose parent is the rewound head. The witness
    names a head the rebuilt mount does not descend from, and the
    mount-contains clause of the rewritten verdict is what keeps the rebuilt
    history from being refused `rewritten` for ever: the new commit pushes."""
    root, bare, ancestor = _root(tmp_path)
    fx.git(bare, "update-ref", f"refs/heads/{BRANCH}", ancestor)
    assert commits.push(root)["state"] == "rewritten"
    # The rebuild: the mount onto the remote's history, and a new state
    # commit built there, without an intervening push.
    fx.git(root / ".factory", "reset", "--hard", f"refs/remotes/origin/{BRANCH}")
    notes = root / ".factory" / "notes.json"
    notes.write_text('{\n  "notes": [ "third" ]\n}\n', encoding="utf-8")
    assert commits.flush(root, "a third state commit")["state"] == "committed"
    result = commits.push(root)
    assert result["state"] == "synced" and result["pushed"] is True, result
    assert _rewound_remote_head(bare) == result["head"]


def test_the_old_head_pushed_back_by_hand_releases_the_push(tmp_path):
    """ORCH-101, T-HISTORY's way out (b): a person pushes the old head back
    by hand with a plain push — a fast-forward — and the next push is
    `synced`, for the remote holds the head the witness judges by."""
    root, bare, ancestor = _root(tmp_path)
    head = _witness(root)  # the mount's and the witness's head, C2
    fx.git(bare, "update-ref", f"refs/heads/{BRANCH}", ancestor)
    assert commits.push(root)["state"] == "rewritten"
    # The person's own plain push, the remote's name, no force: the remote
    # is back at the judged head.
    fx.git(root / ".factory", "push", "origin", f"{head}:refs/heads/{BRANCH}")
    result = commits.push(root)
    assert result["state"] == "synced", result
    assert result["pushed"] is False
    assert _rewound_remote_head(bare) == head


def test_a_push_git_does_not_report_still_notes_the_witness(tmp_path, monkeypatch):
    """ORCH-101 (c): a push that git reports not done although the remote
    took it is judged by the commits, and the accepted push's write still
    happens — the witness names the pushed head, and a rewind after it is
    `rewritten`, not a fast-forward that puts the removed commits back."""
    root, bare, ancestor = _root(tmp_path)
    second = _witness(root)
    real = commits._run_push

    def silent(run_git, state_base, remote, branch, mounted_head, *, lease, remaining):
        real(
            run_git, state_base, remote, branch, mounted_head,
            lease=lease, remaining=remaining,
        )
        return False, "x", ""  # git's report is lost; the remote took it

    monkeypatch.setattr(commits, "_run_push", silent)
    notes = root / ".factory" / "notes.json"
    notes.write_text('{\n  "notes": [ "third" ]\n}\n', encoding="utf-8")
    assert commits.flush(root, "a third state commit")["state"] == "committed"
    result = commits.push(root)
    assert result["state"] == "synced" and result["pushed"] is True, result
    assert _rewound_remote_head(bare) == result["head"]
    assert _witness(root) == result["head"]
    # A rewind to the head before it is judged by the noted head: rewritten,
    # nothing pushed. Without the write this push would fast-forward.
    monkeypatch.undo()
    fx.git(bare, "update-ref", f"refs/heads/{BRANCH}", second)
    again = commits.push(root)
    assert again["state"] == "rewritten", again
    assert again["pushed"] is False
    assert _rewound_remote_head(bare) == second


def test_a_clone_with_no_witness_judges_by_what_it_fetched(tmp_path):
    """(W3, fix-push-rewind-r2) A clone with no witness that has fetched the
    branch before judges by what it fetched: the head the remote-tracking
    ref names before the push's own fetch starts this one judgment, and the
    first `rewritten` verdict writes it as the witness — so the same rewind
    is `rewritten` at every push and the removed commits never come back
    unasked, not even at the first push of a second checkout."""
    root, bare, ancestor = _root(tmp_path)
    (root / ".factory" / "local" / "push.json").unlink()  # the witness is lost
    assert _witness(root) == ""
    fx.git(bare, "update-ref", f"refs/heads/{BRANCH}", ancestor)
    for _ in (1, 2, 3):
        result = commits.push(root)
        assert result["state"] == "rewritten", result
        assert result["pushed"] is False
        assert _rewound_remote_head(bare) == ancestor
    # The starting witness is kept: the head the mount held when the ref
    # was read before the first push's own fetch.
    assert _witness(root) == fx.git_out(root / ".factory", "rev-parse", "HEAD").strip()


def test_a_clone_with_neither_witness_nor_tracking_ref_judges_no_rewrite(tmp_path):
    """(W3, fix-push-rewind-r2) T-HISTORY's unmeasured row: a clone with
    neither a witness nor a tracking ref — a rewrite made before this clone
    first fetched — judges no rewrite: the push goes on as the base's, and
    the first accepted push writes the witness, from which the same rewind
    is `rewritten`."""
    root, bare, ancestor = _root(tmp_path)
    (root / ".factory" / "local" / "push.json").unlink()  # the witness is lost
    fx.git(root / ".factory", "update-ref", "-d", f"refs/remotes/origin/{BRANCH}")
    fx.git(bare, "update-ref", f"refs/heads/{BRANCH}", ancestor)
    first = commits.push(root)
    assert first["state"] == "synced", first  # no rewrite judged: the push goes on
    assert _witness(root) == first["head"]  # the acceptance wrote the witness
    assert _rewound_remote_head(bare) == first["head"]

    # The witness is there now: the same rewind is refused as rewritten.
    fx.git(bare, "update-ref", f"refs/heads/{BRANCH}", ancestor)
    second = commits.push(root)
    assert second["state"] == "rewritten", second
    assert second["pushed"] is False
    assert _rewound_remote_head(bare) == ancestor


def test_a_witness_that_cannot_be_written_is_named(tmp_path, monkeypatch):
    """A witness write that fails is not silent: the accepted push still
    answers `synced` — the push happened — and its `error` names the fault.
    The write goes through the store's atomic writer (W5), so the fault is
    met at its ``os.replace`` — a write that fails there leaves the old
    witness readable, and the push answers `partial`. A witness that cannot
    be READ is a failed answer, never a blind push."""
    root, bare, ancestor = _root(tmp_path)
    witness_path = root / ".factory" / "local" / "push.json"
    witness_before = _witness(root)
    notes = root / ".factory" / "notes.json"
    notes.write_text('{\n  "notes": [ "third" ]\n}\n', encoding="utf-8")
    assert commits.flush(root, "a third state commit")["state"] == "committed"
    real_replace = os.replace

    def failing_replace(src, dst, *args, **kwargs):
        raise OSError("the witness write is lost")

    monkeypatch.setattr(os, "replace", failing_replace)
    result = commits.push(root)
    assert result["state"] == "partial", result  # the push happened; the note did not
    assert result["pushed"] is True, result
    assert "the push witness could not be written" in result["error"], result
    assert _witness(root) == witness_before  # the old head still stands
    monkeypatch.setattr(os, "replace", real_replace)
    # A witness that cannot be read either is a failed answer, never blind:
    # here a directory stands where the file belongs.
    witness_path.unlink()
    witness_path.mkdir()
    again = commits.push(root)
    assert again["state"] == "failed", again
    assert ".factory/local/push.json" in again["error"], again["error"]
    assert "remove the file" in again["error"], again["error"]
    witness_path.rmdir()


# -------------------------------------------- fix-push-rewind-C1-1 (solo) ---


def test_a_solo_push_makes_no_clone_record(tmp_path):
    """fix-push-rewind-C1-1 (a): the push never makes the clone record —
    `clone_read` answers none, `stuck.travels` stays False, and the open
    cycles keep their order by `opened`, not by kind (D33-15, D33-7)."""
    root, bare, _ = _root(tmp_path)
    # The world the record would disturb: one feature cycle opened early,
    # one product cycle opened late, beside the fixture's product-1 (08:00).
    _open(root, "feature-1", "feature", "2026-11-24T07:00:00Z")
    _open(root, "product-0", "product", "2026-11-24T10:00:00Z")
    assert stuck.travels(root) is False
    assert [one["id"] for one in cycles.cycles_open(root)] == [
        "feature-1", "product-1", "product-0"
    ]
    # Another push, the way every solo project pushes at each checkpoint:
    notes = root / ".factory" / "notes.json"
    notes.write_text('{\n  "notes": [ "third" ]\n}\n', encoding="utf-8")
    assert commits.flush(root, "a third state commit")["state"] == "committed"
    assert commits.push(root)["state"] == "synced"
    # Still no record, and the order by opened stands.
    assert clone_read(root) is None
    assert stuck.travels(root) is False
    assert [one["id"] for one in cycles.cycles_open(root)] == [
        "feature-1", "product-1", "product-0"
    ]
    # The witness is the solo store's and no team reading mistakes it.
    assert _witness(root) != ""
    assert not (root / ".factory" / "local" / "clone.json").exists()


def test_a_solo_push_leaves_the_switch_refusal_standing(tmp_path):
    """fix-push-rewind-C1-1 (b): after solo pushes the T-SWITCH refusal of
    team use still runs — a person turning team use on without the delivery
    floor is refused with M-SWITCH, where a record made by the push would
    have silenced the switch rows and the sync would have gone on."""
    root, bare, _ = _root(tmp_path)
    set_keys(root, "team", enabled=True)
    set_keys(root, "delivery", ci="none")
    result = sync(root, "sync")
    assert result["state"] == "refused", result
    assert "cannot be turned on while delivery.ci is not required" in result["error"]
    # And no record was made by the refusal either.
    assert clone_read(root) is None


# ----------------------------------------- fix-push-rewind-C1-2 (missing) ---


def test_a_deleted_remote_branch_stays_missing_without_a_witness(tmp_path):
    """fix-push-rewind-C1-2: a clone whose witness is empty yet that has
    fetched the branch before — an init-mounted second checkout, a project
    made before the round, a lost store — answers `missing` for a deleted
    remote branch, at every push: no deletion is undone unasked. The
    restoring push is named, and run as written it puts the branch back."""
    root, bare, _ = _root(tmp_path)
    (root / ".factory" / "local" / "push.json").unlink()  # the witness is lost
    fx.git(bare, "update-ref", "-d", f"refs/heads/{BRANCH}")  # a person's deletion
    first = commits.push(root)
    assert first["state"] == "missing", first
    assert (
        fx.git_out(bare, "rev-parse", "--verify", "--quiet", f"refs/heads/{BRANCH}",
                   check=False).strip()
        == ""
    )  # still no branch: nothing was recreated
    second = commits.push(root)
    assert second["state"] == "missing", second
    assert (
        fx.git_out(bare, "rev-parse", "--verify", "--quiet", f"refs/heads/{BRANCH}",
                   check=False).strip()
        == ""
    )
    # The restoring push, run as written, puts the branch back and the push
    # goes on.
    _run_written(root, first["error"], "put it back: ")
    assert _rewound_remote_head(bare) != ""
    assert commits.push(root)["state"] == "synced"


# ----------------------------------------------------------------- ORCH-95 ---


def test_a_refused_push_writes_no_record(tmp_path):
    """The witness is written only when a push is accepted, after the verdict:
    a push refused leaves the clone with no record, so the next push starts
    from what it finds (T-HISTORY: written in two places only). The clone
    here has neither a witness nor a tracking ref — with a tracking ref the
    starting witness of W3 would judge the orphaned branch `rewritten`, not
    `refused` — and a refused verdict writes neither home."""
    root, bare, _ = _root(tmp_path)
    (root / ".factory" / "local" / "push.json").unlink()  # no witness of either home
    fx.git(root / ".factory", "update-ref", "-d", f"refs/remotes/origin/{BRANCH}")
    witness_before = _witness(root)
    assert witness_before == ""
    fx.git(bare, "update-ref", "-d", f"refs/heads/{BRANCH}")  # orphan needs the branch gone
    landed._orphan_remote(bare)
    result = commits.push(root)
    assert result["state"] == "refused", result
    assert "shares no history with this clone's" in result["error"]
    assert clone_read(root) is None
    assert _witness(root) == witness_before  # unchanged by the refusal


def test_push_refusal_names_no_configuration_line(tmp_path):
    """ORCH-95: the refusal keeps the move-between-machines remedy and says
    that where both clones will run the factory, team use is turned on
    first, on the clone that has the project — no config line, no key, no
    table, no command that names one."""
    root, bare, _ = _root(tmp_path)
    landed._advance_remote(bare, message="state from another machine")
    result = commits.push(root)
    assert result["state"] == "refused", result
    text = result["error"]
    for token in ("[team]", "enabled", "config set"):
        assert token not in text, (token, text)
    assert "If you moved between machines, run: git -C .factory merge" in text
    assert "first turn team use on, on the clone that has the project" in text


# ------------------------------- fix-push-rewind-r2: the further pass's rules ---


def test_a_busy_flush_lock_holds_back_no_solo_witness(tmp_path):
    """(fix-push-rewind-C1-1, the ruling W2) A child process holds
    ``flush.lock`` while a solo push is accepted: the solo witness takes no
    lock and is written whatever the lock holds, so it names the pushed
    head, and a rewind to the commit between is `rewritten` — the removed
    commits are not pushed back. With the solo write put back under the
    record's lock (the old world), the busy lock would skip the witness and
    the rewind would be a fast-forward that puts them back."""
    root, bare, ancestor = _root(tmp_path)
    notes = root / ".factory" / "notes.json"
    notes.write_text('{\n  "notes": [ "third" ]\n}\n', encoding="utf-8")
    assert commits.flush(root, "a third state commit")["state"] == "committed"
    holder = _hold_flush_lock(root)
    try:
        result = commits.push(root)
        assert result["state"] == "synced" and result["pushed"] is True, result
        assert _witness(root) == result["head"]  # written although the lock is held
    finally:
        holder.kill()
        holder.wait()
    fx.git(bare, "update-ref", f"refs/heads/{BRANCH}", ancestor)  # the rewind to C1
    again = commits.push(root)
    assert again["state"] == "rewritten", again
    assert again["pushed"] is False
    assert _rewound_remote_head(bare) == ancestor


def test_a_push_with_nothing_to_push_levels_the_witness(tmp_path, monkeypatch):
    """(ORCH-904, the ruling W2) The accepted push of C3 is answered and the
    witness's write fails once: the witness stays at C2. The next push has
    nothing to push — and it still leaves the witness at the head the
    remote then holds — so a remote rewound to C2 afterwards is answered
    `rewritten`, and C3 is not put back unasked."""
    root, bare, ancestor = _root(tmp_path)
    second = _witness(root)
    notes = root / ".factory" / "notes.json"
    notes.write_text('{\n  "notes": [ "third" ]\n}\n', encoding="utf-8")
    assert commits.flush(root, "a third state commit")["state"] == "committed"
    real_replace = os.replace
    calls: list[str] = []

    def failing_once(src, dst, *args, **kwargs):
        calls.append(str(dst))
        if len(calls) == 1:
            raise OSError("the process dies between the push and the write")
        return real_replace(src, dst, *args, **kwargs)

    monkeypatch.setattr(os, "replace", failing_once)
    first = commits.push(root)
    assert first["state"] == "partial" and first["pushed"] is True, first
    assert _witness(root) == second  # the write was lost
    monkeypatch.undo()
    level = commits.push(root)  # nothing new: the push levels the witness
    assert level["state"] == "synced" and level["pushed"] is False, level
    assert _witness(root) == first["head"]
    fx.git(bare, "update-ref", f"refs/heads/{BRANCH}", second)  # the rewind to C2
    again = commits.push(root)
    assert again["state"] == "rewritten", again
    assert again["pushed"] is False
    assert _rewound_remote_head(bare) == second


def test_a_busy_lock_leaves_the_write_to_the_next_push(tmp_path):
    """(ORCH-904, the ruling W2) With a record whose ``flush.lock`` is busy
    at the accepted push, the answer stays `synced` and the write is left;
    the next push that ends `synced` — pushed or not — makes the write, and
    the rewind after it is `rewritten`, never a fast-forward."""
    root, bare, ancestor = _root(tmp_path)
    second = _witness(root)
    clone_new(root, how="switched", label=default_label(), remote_head=second)
    set_keys(root, "team", enabled=False)  # a record stands, team use off
    witness_file = root / ".factory" / "local" / "push.json"
    witness_file.unlink()  # the record is the one home now
    notes = root / ".factory" / "notes.json"
    notes.write_text('{\n  "notes": [ "third" ]\n}\n', encoding="utf-8")
    assert commits.flush(root, "a third state commit")["state"] == "committed"
    holder = _hold_flush_lock(root)
    try:
        result = commits.push(root)
        assert result["state"] == "synced" and result["pushed"] is True, result
        record = clone_read(root)
        assert (record["sync"] or {}).get("remote_head") == second, record
    finally:
        holder.kill()
        holder.wait()
    level = commits.push(root)  # nothing new: the push levels the witness
    assert level["state"] == "synced" and level["pushed"] is False, level
    assert (clone_read(root)["sync"] or {}).get("remote_head") == level["head"]
    fx.git(bare, "update-ref", f"refs/heads/{BRANCH}", second)  # the rewind to C2
    again = commits.push(root)
    assert again["state"] == "rewritten", again
    assert again["pushed"] is False
    assert _rewound_remote_head(bare) == second


def test_an_unreadable_witness_fails_the_push_with_one_sentence(tmp_path):
    """(fix-push-rewind-C2-3, the ruling W5) A witness file that is there
    but does not read — empty, not JSON, a JSON list, bytes that are no
    UTF-8 — answers `failed`, nothing pushed, with one sentence that names
    the file by its path under the project and the remedy that works; the
    doubled prefix is gone. The remedy works: the file removed, the next
    push judges and writes the witness again."""
    root, bare, ancestor = _root(tmp_path)
    witness_path = root / ".factory" / "local" / "push.json"
    head = _witness(root)
    for broken in (b"", b"not json", b"[1, 2]", b"\xff\xfe{x\xf9}"):
        witness_path.write_bytes(broken)
        result = commits.push(root)
        assert result["state"] == "failed", (broken, result)
        assert result["pushed"] is False, (broken, result)
        assert _rewound_remote_head(bare) == head  # nothing was pushed
        error = result["error"]
        assert error.count("cannot be read") == 1, error  # said once, not twice
        assert ".factory/local/push.json" in error, error
        assert "remove the file and push again" in error, error
    # The remedy, taken: the file removed, the push goes on.
    witness_path.unlink()
    assert _witness(root) == ""  # judged from what the clone finds
    healed = commits.push(root)
    assert healed["state"] == "synced", healed
    assert _witness(root) == healed["head"]  # written again


def test_the_push_that_creates_the_branch_writes_the_witness(tmp_path):
    """(fix-push-rewind-C2-2, the first missing test) The one accepted push
    that creates the remote branch writes the solo witness with the head it
    pushed, and a rewind to the commit before is `rewritten` at two pushes:
    without that write the clone would have no witness at all and would put
    the removed commits back."""
    root, bare, ancestor = _root(tmp_path)
    (root / ".factory" / "local" / "push.json").unlink()  # no witness
    fx.git(root / ".factory", "update-ref", "-d", f"refs/remotes/origin/{BRANCH}")
    fx.git(bare, "update-ref", "-d", f"refs/heads/{BRANCH}")  # no branch at all
    result = commits.push(root)
    assert result["state"] == "synced" and result["pushed"] is True, result
    assert _witness(root) == result["head"]  # the creating push wrote it
    fx.git(bare, "update-ref", f"refs/heads/{BRANCH}", ancestor)  # the rewind to C1
    for _ in (1, 2):
        again = commits.push(root)
        assert again["state"] == "rewritten", again
        assert again["pushed"] is False
        assert _rewound_remote_head(bare) == ancestor


def test_a_record_clone_with_team_off_notes_its_record(tmp_path):
    """(fix-push-rewind-C2-2, the second missing test) A clone with a record
    whose team use is off: the accepted push sets the record's
    `sync.remote_head`, writes no push.json beside it — the record is the
    one home — and a rewind after the push is `rewritten`, judged from the
    record."""
    root, bare, ancestor = _root(tmp_path)
    second = _witness(root)
    clone_new(root, how="switched", label=default_label(), remote_head=second)
    set_keys(root, "team", enabled=False)  # a record stands, team use off
    witness_file = root / ".factory" / "local" / "push.json"
    witness_file.unlink()
    notes = root / ".factory" / "notes.json"
    notes.write_text('{\n  "notes": [ "third" ]\n}\n', encoding="utf-8")
    assert commits.flush(root, "a third state commit")["state"] == "committed"
    result = commits.push(root)
    assert result["state"] == "synced" and result["pushed"] is True, result
    record = clone_read(root)
    assert (record["sync"] or {}).get("remote_head") == result["head"], record
    assert not witness_file.exists()  # no solo witness beside the record
    fx.git(bare, "update-ref", f"refs/heads/{BRANCH}", ancestor)  # the rewind to C1
    again = commits.push(root)
    assert again["state"] == "rewritten", again
    assert again["pushed"] is False
    assert _rewound_remote_head(bare) == ancestor


# ------------------------------------------------------------ the r2 check ---


def test_the_start_witness_survives_the_pushs_own_fetch(tmp_path, monkeypatch):
    """(fix-push-rewind-r2-C1-1) A rewind that lands between the push's
    listing and its lease push: the starting witness is read ONCE, before
    the attempt loop — read again at the second attempt, the push's own
    first fetch has already moved the remote-tracking ref to the head the
    rewind left, the rewrite is invisible, and the removed commits ride
    back at the push. The starting witness is kept, and a second push is
    `rewritten` again."""
    root, bare, ancestor = _root(tmp_path)
    second = _witness(root)
    (root / ".factory" / "local" / "push.json").unlink()  # the witness is lost
    notes = root / ".factory" / "notes.json"
    notes.write_text('{\n  "notes": [ "third" ]\n}\n', encoding="utf-8")
    assert commits.flush(root, "a third state commit")["state"] == "committed"
    real = commits._run_push
    leases: list[str] = []

    def rewound_mid_flight(run_git, state_base, remote, branch, mounted_head, *, lease, remaining):
        leases.append(lease)
        if len(leases) == 1:
            # The rewind lands while the push is in the air: the lease no
            # longer names the remote's head, and git refuses the push.
            fx.git(bare, "update-ref", f"refs/heads/{branch}", ancestor)
        return real(
            run_git, state_base, remote, branch, mounted_head,
            lease=lease, remaining=remaining,
        )

    monkeypatch.setattr(commits, "_run_push", rewound_mid_flight)
    result = commits.push(root)
    monkeypatch.undo()
    assert result["state"] == "rewritten", result
    assert result["pushed"] is False, result
    assert leases == [second], leases  # the second attempt pushed nothing
    assert _rewound_remote_head(bare) == ancestor  # the remote stays rewound
    assert _witness(root) == second  # the starting witness, kept
    # And the next push is `rewritten` again, judged from the kept witness.
    again = commits.push(root)
    assert again["state"] == "rewritten", again
    assert again["pushed"] is False
    assert _rewound_remote_head(bare) == ancestor


def test_the_levelling_write_carries_its_fault(tmp_path, monkeypatch):
    """(fix-push-rewind-r2-C1-2, first gap) A push with nothing to push
    whose levelling write fails answers `partial`, pushed false, with the
    write fault named in its error — never a `synced` over a witness left
    behind — and the next push, its write allowed, levels the witness."""
    root, bare, ancestor = _root(tmp_path)
    second = _witness(root)
    notes = root / ".factory" / "notes.json"
    notes.write_text('{\n  "notes": [ "third" ]\n}\n', encoding="utf-8")
    assert commits.flush(root, "a third state commit")["state"] == "committed"
    real_replace = os.replace
    writes: list[str] = []

    def failing_twice(src, dst, *args, **kwargs):
        writes.append(str(dst))
        if len(writes) <= 2:
            raise OSError("the witness write is lost")
        return real_replace(src, dst, *args, **kwargs)

    monkeypatch.setattr(os, "replace", failing_twice)
    first = commits.push(root)  # the accepted push's write is lost
    assert first["state"] == "partial" and first["pushed"] is True, first
    assert _witness(root) == second
    level = commits.push(root)  # nothing to push: the levelling write is lost too
    assert level["state"] == "partial", level
    assert level["pushed"] is False, level
    assert "the push witness could not be written" in level["error"], level["error"]
    assert _witness(root) == second  # the witness is unchanged
    monkeypatch.undo()
    leveled = commits.push(root)  # the next push levels it
    assert leveled["state"] == "synced" and leveled["pushed"] is False, leveled
    assert _witness(root) == leveled["head"]


def test_the_kept_starting_witness_names_its_write_fault(tmp_path, monkeypatch):
    """(fix-push-rewind-r2-C1-2, second gap) A `rewritten` verdict reached
    from the starting witness keeps it, and a keep-write that fails is
    carried on the rewritten sentence — the remote stays rewound, the
    error names the write fault, nothing is silent."""
    root, bare, ancestor = _root(tmp_path)
    (root / ".factory" / "local" / "push.json").unlink()  # the witness is lost
    fx.git(bare, "update-ref", f"refs/heads/{BRANCH}", ancestor)  # the rewind
    real_replace = os.replace

    def failing_replace(src, dst, *args, **kwargs):
        raise OSError("the keep-write is lost")

    monkeypatch.setattr(os, "replace", failing_replace)
    result = commits.push(root)
    assert result["state"] == "rewritten", result
    assert result["pushed"] is False, result
    assert _rewound_remote_head(bare) == ancestor  # the remote stays rewound
    assert "the push witness could not be written" in result["error"], result["error"]
    assert _witness(root) == ""  # the keep-write was lost
    monkeypatch.setattr(os, "replace", real_replace)


def test_a_git_fault_of_the_start_read_fails_the_push(tmp_path, monkeypatch):
    """(fix-push-rewind-r2-C1-2, third gap; fix-push-rewind-r2-C2-2, the
    ruling X4) A git fault of the starting witness's read is a `failed`
    answer with nothing pushed, through the push's ONE handler — the answer
    carries the branch, the remote and the mount's head, and names the
    cause — the push never judges blind over a read it could not make, and
    a `failed` answer read outside the handler is not enough."""
    from vsdd.state.gitrun import GitError

    root, bare, ancestor = _root(tmp_path)
    second = _witness(root)
    (root / ".factory" / "local" / "push.json").unlink()  # the witness is lost
    mounted_head = fx.git_out(root / ".factory", "rev-parse", "HEAD").strip()

    def faulting(run_git, root_, remote_, branch):
        raise GitError("the mount's worktree configuration does not load", 128, "fatal: …")

    monkeypatch.setattr(commits, "_tracking_head", faulting)
    result = commits.push(root)
    assert result["state"] == "failed", result
    assert result["pushed"] is False, result
    assert _rewound_remote_head(bare) == second  # nothing was pushed
    # The one handler answered: the keys that were known and the cause.
    assert result["branch"] == BRANCH, result
    assert result["remote"] == "origin", result
    assert result["head"] == mounted_head, result
    assert "worktree configuration does not load" in result["error"], result["error"]
    assert "unexpectedly" not in result["error"], result["error"]


# ------------------------------------------- fix-push-rewind-r3: the rulings ---
#
# (X1) a stored witness that names no commit this clone holds is no witness;
# (X2) the solo witness is read only where a regular file stands. Both red
# first on the unit as sealed (de29e028), through the real flush and push.


def _unknown_id() -> str:
    """A well-formed commit id this clone does not hold: forty hex digits
    made up, as the report's play made its own — nothing in the clone's
    store answers to it."""
    return "ab" * 20


def _bounded_push(root, seconds: float = 10.0):
    """The push under the test's own bound: a push that waits — a FIFO at
    the witness's place opened for a writer no one supplies — raises past
    the bound and fails the test, it never hangs the suite."""
    class Late(Exception):
        pass

    def ring(*_args):
        raise Late()

    previous = signal.signal(signal.SIGALRM, ring)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        return commits.push(root)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def test_a_witness_head_the_clone_does_not_hold_judges_rewritten(tmp_path):
    """(the ruling X1 of fix-push-rewind-r3, ORCH-987) The solo witness
    holds a well-formed id this clone does not hold — changed by hand, or
    copied from another clone — and the remote is rewound: the push judges
    as a clone with no witness, `rewritten` at two pushes, nothing pushed,
    the remote where the rewind left it, and the store is healed to the
    head the tracking ref named. On the sealed unit the first push answers
    `synced` and puts the removed commit back."""
    root, bare, ancestor = _root(tmp_path)
    (root / ".factory" / "local" / "push.json").write_text(
        json.dumps({"remote_head": _unknown_id()}) + "\n", encoding="utf-8"
    )
    fx.git(bare, "update-ref", f"refs/heads/{BRANCH}", ancestor)  # the rewind
    for _ in (1, 2):
        result = commits.push(root)
        assert result["state"] == "rewritten", result
        assert result["pushed"] is False, result
        assert _rewound_remote_head(bare) == ancestor  # the remote stays rewound
    # The store is healed: the witness names the head the tracking ref
    # named when the judgment started — the mount's head.
    assert _witness(root) == fx.git_out(root / ".factory", "rev-parse", "HEAD").strip()


def test_a_record_head_the_clone_does_not_hold_judges_rewritten(tmp_path):
    """(the ruling X1 of fix-push-rewind-r3, ORCH-987, the record's home)
    A clone record (team use off) whose `sync.remote_head` is a well-formed
    id this clone does not hold, the remote rewound: `rewritten` at two
    pushes, nothing pushed, the remote at the rewound head — and the record
    is healed, no solo witness written beside it."""
    root, bare, ancestor = _root(tmp_path)
    clone_new(root, how="switched", label=default_label(), remote_head=_unknown_id())
    set_keys(root, "team", enabled=False)  # a record stands, team use off
    witness_file = root / ".factory" / "local" / "push.json"
    witness_file.unlink()  # the record is the one home
    fx.git(bare, "update-ref", f"refs/heads/{BRANCH}", ancestor)  # the rewind
    for _ in (1, 2):
        result = commits.push(root)
        assert result["state"] == "rewritten", result
        assert result["pushed"] is False, result
        assert _rewound_remote_head(bare) == ancestor
    record = clone_read(root)
    assert (record["sync"] or {}).get(
        "remote_head"
    ) == fx.git_out(root / ".factory", "rev-parse", "HEAD").strip(), record
    assert not witness_file.exists()  # the record stays the one home


def test_an_unknown_witness_head_with_the_remote_untouched_levels_it(tmp_path):
    """(the ruling X1 of fix-push-rewind-r3, the remote untouched) Such a
    witness with the remote where the mount stands: the push has nothing to
    do and LEVELS the witness — the same levelling the sealed unit made
    (this test passes on `since`: it pins what holds, so nobody narrows it
    in passing)."""
    root, bare, ancestor = _root(tmp_path)
    (root / ".factory" / "local" / "push.json").write_text(
        json.dumps({"remote_head": _unknown_id()}) + "\n", encoding="utf-8"
    )
    result = commits.push(root)  # the remote is untouched at the mount's head
    assert result["state"] == "synced", result
    assert result["pushed"] is False, result
    assert _rewound_remote_head(bare) == result["head"]
    assert _witness(root) == result["head"]  # levelled


def test_a_held_head_the_mount_does_not_descend_from_pushes(tmp_path):
    """(the ruling X1 of fix-push-rewind-r3, the world that stays) A
    witness that names a commit this clone HOLDS which the mount does not
    descend from — the product branch's head, no part of the state
    history — cannot be told from the ruled way out (T-HISTORY's rebuild):
    the push goes on and pushes, whatever made the witness. This test
    passes on `since`: it pins the world the ruling X1 leaves standing."""
    root, bare, ancestor = _root(tmp_path)
    product_head = fx.git_out(root, "rev-parse", "HEAD").strip()
    assert product_head != ancestor
    (root / ".factory" / "local" / "push.json").write_text(
        json.dumps({"remote_head": product_head}) + "\n", encoding="utf-8"
    )
    fx.git(bare, "update-ref", f"refs/heads/{BRANCH}", ancestor)  # the rewind
    result = commits.push(root)
    assert result["state"] == "synced" and result["pushed"] is True, result
    assert _rewound_remote_head(bare) == result["head"]  # the push went on
    assert _witness(root) == result["head"]


def test_a_cat_file_fault_of_another_exit_code_rises_to_the_handler(
    tmp_path, monkeypatch
):
    """(the ruling X1 of fix-push-rewind-r3) The read of the stored
    witness's object is a git read like any other: its exit 1 and 128 are
    the two "not held" answers, and a fault of ANY OTHER exit code rises to
    the push's one handler — `failed` with the branch, the remote and the
    mount's head, never a measured verdict over an unread answer. On the
    sealed unit there is no such read, the fault never fires and the push
    answers `synced`: red there."""
    from vsdd.state.gitrun import GitError
    from vsdd.state import gitrun as gitrun_module

    root, bare, _ = _root(tmp_path)
    mounted_head = fx.git_out(root / ".factory", "rev-parse", "HEAD").strip()
    real_git = gitrun_module.git

    def faulting(cwd, *args, **kwargs):
        if args[:2] == ("cat-file", "-e"):
            raise GitError("git cat-file -e exited 3: another fault", 3, "")
        return real_git(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun_module, "git", faulting)
    result = commits.push(root)
    assert result["state"] == "failed", result
    assert result["pushed"] is False, result
    assert _rewound_remote_head(bare) == mounted_head  # nothing was pushed
    assert result["branch"] == BRANCH, result
    assert result["remote"] == "origin", result
    assert result["head"] == mounted_head, result
    assert "another fault" in result["error"], result["error"]


def test_a_fifo_witness_fails_the_push_at_once(tmp_path):
    """(the ruling X2 of fix-push-rewind-r3, ORCH-988) A FIFO at the solo
    witness's place: the push answers `failed`, nothing pushed, with the
    one sentence — at once, under this test's own bound, where the sealed
    unit's read opened the FIFO and waited for a writer until this test's
    alarm ended it. A folder at the path answers the same sentence with the
    same remedy: on the sealed unit the detail carried the OS error's
    words, the answer did not change shape."""
    root, bare, ancestor = _root(tmp_path)
    head = _witness(root)
    witness_path = root / ".factory" / "local" / "push.json"
    witness_path.unlink()
    os.mkfifo(witness_path)  # no writer is ever opened on it
    result = _bounded_push(root)
    assert result["state"] == "failed", result
    assert result["pushed"] is False, result
    assert _rewound_remote_head(bare) == head  # nothing was pushed
    error = result["error"]
    assert error.count("cannot be read") == 1, error  # said once
    assert ".factory/local/push.json" in error, error
    assert "the path holds no regular file" in error, error
    assert "remove the file and push again" in error, error
    # The same sentence where a folder stands in the way.
    witness_path.unlink()
    witness_path.mkdir()
    again = _bounded_push(root)
    assert again["state"] == "failed", again
    assert "the path holds no regular file" in again["error"], again["error"]
    assert "remove the file and push again" in again["error"], again["error"]
    witness_path.rmdir()
    # The remedy works as the sentence says: the file removed, the push
    # judges and writes the witness again.
    healed = commits.push(root)
    assert healed["state"] == "synced", healed
    assert _witness(root) == healed["head"]


# ------------------------------- fix-push-rewind-r3, second pass (C1) ---


def _remote_branch(bare) -> str:
    """The bare remote's state branch head, ``''`` while the branch is
    absent — the quiet read of a branch that may have been deleted."""
    return fx.git_out(
        bare, "rev-parse", "--verify", "--quiet", f"refs/heads/{BRANCH}", check=False
    ).strip()


def _delete_remote_branch_and_prune(root, bare) -> None:
    """The remote's branch deleted on the bare remote by hand, the tracking
    ref pruned by a fetch --prune in the project: the clone holds neither
    the branch's head nor a ref that names it."""
    fx.git(bare, "update-ref", "-d", f"refs/heads/{BRANCH}")
    fx.git_out(root / ".factory", "fetch", "-q", "--prune", "origin")


def test_a_deleted_branch_stays_missing_when_the_witness_head_is_unknown(tmp_path):
    """(fix-push-rewind-r3-C1-1) A stored witness that names a commit this
    clone does not hold, the remote's branch deleted and the tracking ref
    pruned: the head is set aside for the judgment (the ruling X1), but it
    still marks that this clone saw the branch — `missing` at two pushes,
    nothing pushed, the branch still absent, where a push would recreate
    the deleted branch with an empty lease and put its commits back."""
    root, bare, ancestor = _root(tmp_path)
    unknown = _unknown_id()
    (root / ".factory" / "local" / "push.json").write_text(
        json.dumps({"remote_head": unknown}) + "\n", encoding="utf-8"
    )
    _delete_remote_branch_and_prune(root, bare)
    for _ in (1, 2):
        result = commits.push(root)
        assert result["state"] == "missing", result
        assert result["pushed"] is False, result
        assert _remote_branch(bare) == ""  # still absent, never recreated
        assert "To put it back:" in result["error"], result["error"]
    assert _witness(root) == unknown  # `missing` writes no witness


def test_a_deleted_branch_stays_missing_when_a_record_head_is_unknown(tmp_path):
    """(fix-push-rewind-r3-C1-1, the record's home) A clone record (team
    use off) whose `sync.remote_head` names a commit this clone does not
    hold, the remote's branch deleted and the tracking ref pruned:
    `missing` at two pushes, nothing pushed, the branch still absent — and
    the record untouched, for `missing` writes no witness."""
    root, bare, ancestor = _root(tmp_path)
    unknown = _unknown_id()
    clone_new(root, how="switched", label=default_label(), remote_head=unknown)
    set_keys(root, "team", enabled=False)  # a record stands, team use off
    witness_file = root / ".factory" / "local" / "push.json"
    witness_file.unlink()  # the record is the one home
    _delete_remote_branch_and_prune(root, bare)
    for _ in (1, 2):
        result = commits.push(root)
        assert result["state"] == "missing", result
        assert result["pushed"] is False, result
        assert _remote_branch(bare) == ""  # still absent, never recreated
        assert "To put it back:" in result["error"], result["error"]
    record = clone_read(root)
    assert (record["sync"] or {}).get("remote_head") == unknown, record
    assert not witness_file.exists()


def test_a_deleted_branch_stays_missing_when_the_witness_names_a_tree(tmp_path):
    """(fix-push-rewind-r3-C1-1) A stored witness that names the tree of the
    mount's head — held, but no commit — with the remote's branch deleted
    and the tracking ref pruned: the same `missing` at two pushes, nothing
    pushed, the branch still absent."""
    root, bare, ancestor = _root(tmp_path)
    tree = fx.git_out(root / ".factory", "rev-parse", "HEAD^{tree}").strip()
    (root / ".factory" / "local" / "push.json").write_text(
        json.dumps({"remote_head": tree}) + "\n", encoding="utf-8"
    )
    _delete_remote_branch_and_prune(root, bare)
    for _ in (1, 2):
        result = commits.push(root)
        assert result["state"] == "missing", result
        assert result["pushed"] is False, result
        assert _remote_branch(bare) == ""  # still absent, never recreated


def test_a_witness_naming_the_mounts_tree_judges_rewritten(tmp_path):
    """(fix-push-rewind-r3-C1-2, 1) A witness naming the TREE of the mount's
    head — a held object that is no commit: the ^{commit} peel of the X1
    read answers 128 and the head is set aside, so the push judges from the
    tracking ref and answers `rewritten` at two pushes, nothing pushed.
    With the peel dropped the tree rides as a witness and the push puts the
    removed commits back."""
    root, bare, ancestor = _root(tmp_path)
    tree = fx.git_out(root / ".factory", "rev-parse", "HEAD^{tree}").strip()
    (root / ".factory" / "local" / "push.json").write_text(
        json.dumps({"remote_head": tree}) + "\n", encoding="utf-8"
    )
    fx.git(bare, "update-ref", f"refs/heads/{BRANCH}", ancestor)  # the rewind
    for _ in (1, 2):
        result = commits.push(root)
        assert result["state"] == "rewritten", result
        assert result["pushed"] is False, result
        assert _rewound_remote_head(bare) == ancestor  # the remote stays rewound
    assert _witness(root) == fx.git_out(root / ".factory", "rev-parse", "HEAD").strip()


def test_a_witness_naming_the_mounts_blob_judges_rewritten(tmp_path):
    """(fix-push-rewind-r3-C1-2, 1) The same for a BLOB of the mount's head:
    held, no commit, set aside by the peel — `rewritten` at two pushes,
    nothing pushed, the remote where the rewind left it."""
    root, bare, ancestor = _root(tmp_path)
    blob = fx.git_out(root / ".factory", "rev-parse", "HEAD:notes.json").strip()
    (root / ".factory" / "local" / "push.json").write_text(
        json.dumps({"remote_head": blob}) + "\n", encoding="utf-8"
    )
    fx.git(bare, "update-ref", f"refs/heads/{BRANCH}", ancestor)  # the rewind
    for _ in (1, 2):
        result = commits.push(root)
        assert result["state"] == "rewritten", result
        assert result["pushed"] is False, result
        assert _rewound_remote_head(bare) == ancestor  # the remote stays rewound
    assert _witness(root) == fx.git_out(root / ".factory", "rev-parse", "HEAD").strip()


def test_a_witness_link_to_a_good_file_is_read_through(tmp_path):
    """(fix-push-rewind-r3-C1-2, 2) The witness's path a link to a good
    witness file in another folder: stat reads through the link, so the
    push judges by the file's head — nothing to push is `synced`, and with
    the remote rewound `rewritten` at two pushes — where an lstat would
    call the link no regular file and fail every push."""
    root, bare, ancestor = _root(tmp_path)
    head = _witness(root)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    good = elsewhere / "push.json"
    good.write_text(json.dumps({"remote_head": head}) + "\n", encoding="utf-8")
    witness_path = root / ".factory" / "local" / "push.json"
    witness_path.unlink()
    witness_path.symlink_to(good)
    result = commits.push(root)  # the remote untouched: read through
    assert result["state"] == "synced", result
    assert result["pushed"] is False, result
    fx.git(bare, "update-ref", f"refs/heads/{BRANCH}", ancestor)  # the rewind
    for _ in (1, 2):
        again = commits.push(root)
        assert again["state"] == "rewritten", again
        assert again["pushed"] is False, again
        assert _rewound_remote_head(bare) == ancestor  # the remote stays rewound


def test_a_dangling_witness_link_is_judged_as_absent(tmp_path):
    """(fix-push-rewind-r3-C1-2, 2) A dangling link at the witness's path:
    the stat answers FileNotFound, the ordinary absence — the push judges
    from the tracking ref and writes the witness — where an lstat would
    read the link itself and answer the fault sentence."""
    root, bare, ancestor = _root(tmp_path)
    head = _witness(root)
    witness_path = root / ".factory" / "local" / "push.json"
    witness_path.unlink()
    witness_path.symlink_to(tmp_path / "gone.json")  # the target never exists
    result = commits.push(root)
    assert result["state"] == "synced", result
    assert result["pushed"] is False, result
    assert "cannot be read" not in result["error"], result["error"]
    assert _witness(root) == head  # the witness written where none stood


def test_a_witness_link_loop_fails_the_push(tmp_path):
    """(fix-push-rewind-r3-C1-2, 3) A link loop at the witness's path: the
    stat's OS error rises as the one fault — `failed`, nothing pushed, the
    sentence with the remedy — where the error swallowed as an empty
    witness would have the push judge blind."""
    root, bare, ancestor = _root(tmp_path)
    head = _witness(root)
    witness_path = root / ".factory" / "local" / "push.json"
    witness_path.unlink()
    os.symlink("push.json", witness_path)  # a link to itself: a loop
    result = _bounded_push(root)
    assert result["state"] == "failed", result
    assert result["pushed"] is False, result
    assert _remote_branch(bare) == head  # nothing was pushed
    error = result["error"]
    assert error.count("cannot be read") == 1, error  # said once
    assert ".factory/local/push.json" in error, error
    assert "remove the file and push again" in error, error
