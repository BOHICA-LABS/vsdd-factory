"""The flush's paths and team part (plan team-sync 3.2; ``fl`` tests).

State changes are real records — a ``cycle_write`` each — because
``changed_paths`` reads the state worktree only. Each break of section 7
is applied to a scratch copy of the module and fails its test.
"""

from __future__ import annotations

import re

from pathlib import Path


from tests.unit._repo import make_project, set_keys
from vsdd.state.clone import clone_new, clone_read, default_label
from vsdd.state.commits import flush
from vsdd.state.gitrun import git
from vsdd.state import cycles


def _identity(root: Path, *, absent: bool = False) -> None:
    if absent:
        # an empty local identity defeats even the machine's global one
        git(root, "config", "user.name", "")
        git(root, "config", "user.email", "")
        return
    git(root, "config", "user.name", "Flush Test")
    git(root, "config", "user.email", "flush@test")


def _cycle(root: Path, cid: str) -> None:
    cycles.cycle_write(
        root,
        {
            "id": cid,
            "kind": "product",
            "title": f"Cycle {cid}",
            "route": "standard",
            "opened": "2026-11-29T08:00:00Z",
            "baseline": "",
            "request": "brief",
        },
    )


def _head_seed(root: Path) -> str:
    import subprocess

    return subprocess.run(
        ["git", "hash-object", "-w", "--stdin"],
        input="seed", capture_output=True, text=True, check=True,
    ).stdout.strip()


def test_flush_none_is_whole_and_empty_commits_nothing(tmp_path):
    """fl:paths — ``None`` is today's flush (everything); ``()`` commits
    nothing and answers clean."""
    origin = make_project(tmp_path, remote=True)
    _identity(origin)
    _cycle(origin, "alpha-1")
    result = flush(origin, "test", paths=None)
    assert result["ok"] and result["state"] == "committed"
    assert result["files"] == ["cycles/alpha-1/cycle.json"]

    _cycle(origin, "alpha-2")
    empty = flush(origin, "test", paths=())
    assert empty["state"] == "clean"


def test_flush_partial_single_file(tmp_path):
    origin = make_project(tmp_path, remote=True)
    _identity(origin)
    _cycle(origin, "alpha-1")
    _cycle(origin, "beta-1")
    result = flush(origin, "test", paths=("cycles/alpha-1/cycle.json",))
    assert result["state"] == "committed"
    assert result["files"] == ["cycles/alpha-1/cycle.json"]
    # beta-1's record stays uncommitted: a later flush takes it
    later = flush(origin, "test", paths=None)
    assert later["files"] == ["cycles/beta-1/cycle.json"]


def test_flush_partial_subtree_and_deletion(tmp_path):
    origin = make_project(tmp_path, remote=True)
    _identity(origin)
    _cycle(origin, "alpha-1")
    first = flush(origin, "test", paths=None)
    assert first["state"] == "committed"
    # a subtree: both decision-packet files of alpha-1 commit together
    packet_dir = origin / ".factory" / "cycles" / "alpha-1" / "decisions"
    packet_dir.mkdir(parents=True, exist_ok=True)
    (packet_dir / "one.md").write_text("packet one", encoding="utf-8")
    (packet_dir / "two.md").write_text("packet two", encoding="utf-8")
    result = flush(origin, "test", paths=("cycles/alpha-1/decisions/",))
    assert sorted(result["files"]) == [
        "cycles/alpha-1/decisions/one.md",
        "cycles/alpha-1/decisions/two.md",
    ]
    # a deletion: committed when its path is named
    (origin / ".factory" / "cycles" / "alpha-1" / "decisions" / "one.md").unlink()
    gone = flush(origin, "test", paths=("cycles/alpha-1/decisions/one.md",))
    assert gone["state"] == "committed"
    assert "cycles/alpha-1/decisions/one.md" in gone["files"]


def test_flush_team_requires_identity(tmp_path):
    """fl:team — M-WHO, with an identity its remedy runs."""
    origin = make_project(tmp_path, remote=True)
    set_keys(origin, "team", enabled=True)
    clone_new(origin, how="switched", label=default_label(), remote_head=_head_seed(origin))
    _identity(origin, absent=True)
    _cycle(origin, "alpha-1")
    result = flush(origin, "test")
    assert result["state"] == "failed"
    assert "git has no identity" in result["error"]
    assert 'git config user.name' in result["error"]
    # the remedy, run: the identity back
    _identity(origin)
    ok = flush(origin, "test")
    assert ok["state"] == "committed"


def test_flush_team_requires_record(tmp_path):
    """fl:team — M-NOREC: team use on and no clone record."""
    origin = make_project(tmp_path, remote=True)
    _identity(origin)
    set_keys(origin, "team", enabled=True)
    _cycle(origin, "alpha-1")
    result = flush(origin, "test")
    assert result["state"] == "failed"
    assert result["error"] == "team use is on and this clone has no record: run /vsdd-factory:status --fix"


def test_flush_team_off_keeps_the_stand_in(tmp_path):
    """Team use off: the one-clone stand-in identity still commits."""
    origin = make_project(tmp_path, remote=True)
    _identity(origin, absent=True)
    _cycle(origin, "alpha-1")
    result = flush(origin, "test")
    assert result["state"] == "committed"


def test_flush_team_trailers_and_code_head(tmp_path):
    """fl:team — the message is built again with ``Code-Head:`` the
    remote-tracking head of the integration branch and the ``Clone:`` and
    ``Plugin:`` trailers."""
    origin = make_project(tmp_path, remote=True)
    _identity(origin)
    set_keys(origin, "team", enabled=True)
    clone_new(origin, how="switched", label=default_label(), remote_head=_head_seed(origin))
    _cycle(origin, "alpha-1")
    record = clone_read(origin)
    result = flush(origin, "test")
    assert result["state"] == "committed"
    message = git(origin / ".factory", "log", "-1", "--format=%B")
    # exact lines: the clone's id, the plugin's version, the tracking head
    # unread here (`-`) — a dropped trailer fails the test (finding
    # WR-team-sync-12: `in message` accepted an empty value)
    from vsdd.state.preflight import plugin_version

    assert f"Clone: {record['id']}" in message, message
    assert f"Plugin: {plugin_version()}" in message, message
    assert re.search(r"^Code-Head: (?:-|[0-9a-f]{12})$", message, flags=re.M), message


def test_flush_team_rejects_local_paths(tmp_path):
    """fl:team — a changed tracked path under ``.factory/local/`` is
    rejected as ``local_path`` (T-LOCAL)."""
    origin = make_project(tmp_path, remote=True)
    _identity(origin)
    set_keys(origin, "team", enabled=True)
    clone_new(origin, how="switched", label=default_label(), remote_head=_head_seed(origin))
    local_file = origin / ".factory" / "local" / "tracked-accident.txt"
    local_file.write_text("oops", encoding="utf-8")
    git(origin / ".factory", "add", "-A", "-f")  # forced: the ignore file keeps local/ out
    _cycle(origin, "alpha-1")
    result = flush(origin, "test")
    assert any(
        entry["path"].endswith("tracked-accident.txt")
        and any(p.startswith("local_path") for p in entry["problems"])
        for entry in result["rejected"]
    ), result
    assert "local/tracked-accident.txt" not in result["files"]


def test_flush_corrupt_record_names_the_removal(tmp_path):
    """fl:team / WR-15 — team use on, a record that is there but does not
    read: the flush's stamp answers failed with the quoted removal remedy,
    never M-NOREC alone (whose ``status --fix`` would loop)."""
    origin = make_project(tmp_path, remote=True)
    _identity(origin)
    set_keys(origin, "team", enabled=True)
    clone_new(origin, how="switched", label=default_label(), remote_head=_head_seed(origin))
    (origin / ".factory" / "local" / "clone.json").write_text("{not json", encoding="utf-8")
    _cycle(origin, "alpha-1")
    result = flush(origin, "test")
    assert result["state"] == "failed", result
    assert "remove" in result["error"], result["error"]
    assert "clone.json" in result["error"] and "'" in result["error"], result["error"]


def test_flush_stamp_reads_the_public_identity(monkeypatch, tmp_path):
    """WR-18 / C1-2 — the stamp asks the preflight's public ``run``
    offline and reads the identity line out of its report; patching the
    public name moves the answer (finding WR-team-sync-C1-2: the private
    reader's rename in preflight.py is out of this unit's lines)."""
    import vsdd.state.preflight as preflight_module
    from vsdd.state.sync import M_WHO, stamp

    seen = {}
    real = preflight_module.run

    def spying(root, config, **kwargs):
        seen["network"] = kwargs.get("network")
        return real(root, config, **kwargs)

    monkeypatch.setattr(preflight_module, "run", spying)
    origin = make_project(tmp_path, remote=True)
    set_keys(origin, "team", enabled=True)
    git(origin, "config", "user.name", "Flush Test")
    git(origin, "config", "user.email", "flush@test")
    clone_new(origin, how="switched", label=default_label(), remote_head="0" * 40)
    answer = stamp(origin, {"team": {"enabled": True}})
    assert answer == "", answer
    assert seen.get("network") is False, seen
    # the identity line of the report is what the stamp reads: a refused
    # line is M-WHO
    monkeypatch.setattr(
        preflight_module, "run",
        lambda root, config, **kwargs: {
            "lines": [{"id": "identity", "status": "refused", "message": ""}]
        },
    )
    assert stamp(origin, {"team": {"enabled": True}}) == M_WHO


def test_flush_team_off_commits_a_forced_local_path(tmp_path):
    """co-spec-delivery-team-C1-1 — team use off, a path under
    ``.factory/local/`` already in the index (a hand ``git add -f``): the
    flush commits it and the valid records beside it, instead of failing
    whole with git's ``paths are ignored`` text at this and every later
    flush. An untracked path under ``local/`` is still never added, and
    with nothing under ``local/`` in the index the flush is the base's."""
    origin = make_project(tmp_path, remote=True)
    _identity(origin)
    local_file = origin / ".factory" / "local" / "tracked-accident.txt"
    local_file.parent.mkdir(parents=True, exist_ok=True)
    local_file.write_text("oops", encoding="utf-8")
    git(origin / ".factory", "add", "-A", "-f")  # forced: the ignore file keeps local/ out
    _cycle(origin, "alpha-1")
    result = flush(origin, "test")
    assert result["state"] == "committed", result
    assert "local/tracked-accident.txt" in result["files"], result
    assert "cycles/alpha-1/cycle.json" in result["files"], result
    assert result["rejected"] == [], result
    # the next flush is quiet: the committed path is no work to repeat
    again = flush(origin, "test")
    assert again["state"] == "clean" and again["files"] == [], again
    # an untracked path under local/ is never added: the forced staging
    # takes only a path the index already holds
    stray = origin / ".factory" / "local" / "stray.txt"
    stray.write_text("never added", encoding="utf-8")
    _cycle(origin, "alpha-2")
    third = flush(origin, "test")
    assert third["state"] == "committed", third
    assert "local/stray.txt" not in third["files"], third
    assert "cycles/alpha-2/cycle.json" in third["files"], third


def test_flush_leaves_a_persons_untracked_local_path_alone(tmp_path):
    """co-spec-delivery-team-C1-1, the untrack: a path under ``local/`` that
    HEAD holds and the person untracks with git's own remedy — ``git rm
    --cached local/x.txt``, the file kept — is left out of the commit, so
    ``commit --only`` never takes the worktree file back: the staged
    deletion stays the person's, the records commit beside it, and no later
    flush re-tracks the path."""
    origin = make_project(tmp_path, remote=True)
    _identity(origin)
    local_file = origin / ".factory" / "local" / "x.txt"
    local_file.parent.mkdir(parents=True, exist_ok=True)
    local_file.write_text("mine", encoding="utf-8")
    git(origin / ".factory", "add", "-A", "-f", "--", "local/x.txt")
    git(
        origin / ".factory", "-c", "user.name=Flush Test", "-c",
        "user.email=flush@test", "commit", "-qm", "the person's local file",
    )
    # The person's untrack, git's own remedy: the index loses the path, the
    # worktree keeps the file.
    git(origin / ".factory", "rm", "--cached", "--", "local/x.txt")
    _cycle(origin, "alpha-3")
    result = flush(origin, "test")
    assert result["state"] == "committed", result
    assert "local/x.txt" not in result["files"], result
    assert "cycles/alpha-3/cycle.json" in result["files"], result
    assert git(origin / ".factory", "ls-files", "--", "local").strip() == ""
    # The next flush is quiet: nothing re-tracks the path.
    again = flush(origin, "test")
    assert again["state"] == "clean" and again["files"] == [], again
    assert git(origin / ".factory", "ls-files", "--", "local").strip() == ""


def _hand_committed_local_file(root: Path, name: str, text: str) -> None:
    """A path under ``local/`` committed by hand, the person's own: the
    index and HEAD hold it, the worktree keeps the file."""
    local_file = root / ".factory" / "local" / name
    local_file.parent.mkdir(parents=True, exist_ok=True)
    local_file.write_text(text, encoding="utf-8")
    git(root / ".factory", "add", "-A", "-f", "--", f"local/{name}")
    git(
        root / ".factory", "-c", "user.name=Flush Test", "-c",
        "user.email=flush@test", "commit", "-qm", f"the person's {name}",
    )


def test_flush_commits_a_deletion_under_local(tmp_path):
    """fix-push-rewind-C2-1 (the ruling W4) — a deletion under ``local/``
    that HEAD holds is committed as on the base, in the flush's three
    forms: beside a changed record, alone, and by ``git rm``. The gone path
    is never in the index's existing locals, so the person's untrack guard
    must not swallow its deletion: HEAD no longer holds the file, the
    status is clean, and the next flush is clean."""
    # Beside a changed record: the deletion commits with the record.
    origin = make_project(tmp_path / "beside", remote=True)
    _identity(origin)
    _hand_committed_local_file(origin, "x.txt", "mine")
    (origin / ".factory" / "local" / "x.txt").unlink()
    _cycle(origin, "alpha-1")
    result = flush(origin, "test")
    assert result["state"] == "committed", result
    assert sorted(result["files"]) == [
        "cycles/alpha-1/cycle.json", "local/x.txt"
    ], result
    assert git(origin / ".factory", "ls-files", "--", "local").strip() == ""
    assert git(origin / ".factory", "status", "--porcelain").strip() == ""
    again = flush(origin, "test")
    assert again["state"] == "clean" and again["files"] == [], again

    # The deletion alone: committed, and the next flush is quiet.
    lone = make_project(tmp_path / "lone", remote=True)
    _identity(lone)
    _hand_committed_local_file(lone, "y.txt", "mine too")
    (lone / ".factory" / "local" / "y.txt").unlink()
    result = flush(lone, "test")
    assert result["state"] == "committed", result
    assert result["files"] == ["local/y.txt"], result
    assert git(lone / ".factory", "status", "--porcelain").strip() == ""
    again = flush(lone, "test")
    assert again["state"] == "clean" and again["files"] == [], again

    # By git rm: the file and its index entry go together, and the
    # deletion is committed all the same.
    removed = make_project(tmp_path / "removed", remote=True)
    _identity(removed)
    _hand_committed_local_file(removed, "z.txt", "also mine")
    git(removed / ".factory", "rm", "-q", "--", "local/z.txt")
    result = flush(removed, "test")
    assert result["state"] == "committed", result
    assert "local/z.txt" in result["files"], result
    assert git(removed / ".factory", "ls-files", "--", "local").strip() == ""
    assert git(removed / ".factory", "status", "--porcelain").strip() == ""
    again = flush(removed, "test")
    assert again["state"] == "clean" and again["files"] == [], again
