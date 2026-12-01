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
