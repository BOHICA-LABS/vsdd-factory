"""Named spikes: create, attach, increment, close, adoption (plan 7, ``nam``)."""

from __future__ import annotations

import json

import pytest

from tests.unit import _repo
from tests.unit import test_registers_spikes_support as sup
from tests.unit.test_registers_spikes_support import promised_registry  # noqa: F401
from vsdd.state import spikes

pytestmark = pytest.mark.usefixtures("promised_registry")


def _worktree(root, name, branch=None):
    from tests.unit._repo import _git
    from vsdd.state import gitrun

    head = gitrun.git(root, "rev-parse", "develop").strip()
    _git(root, "worktree", "add", "-q", "-b", branch or f"spike/{name}",
         str(root / ".worktrees" / f"spike-{name}"), head)
    return root / ".worktrees" / f"spike-{name}"


def _open_named(root, name, *, agent="a-runner", request="The mission"):
    run = sup.open_run(root, request=request)
    return sup.spike(root, "spike", "open", "--run", run["id"], "--name", name,
                     "--json", environ=sup.marker_for(root, agent_id=agent))


def test_create_attach(tmp_path):
    """O5: on an adopted worktree, open twice; ``named_entry`` reads it back."""
    root = _repo.make_project(tmp_path)
    _worktree(root, "alpha")
    code, reply = _open_named(root, "alpha")
    assert code == 0 and reply["state"] == "opened", reply
    entry = reply["entry"]
    assert entry["name"] == "alpha"
    assert entry["branch"] == "spike/alpha"
    assert entry["worktree"] == ".worktrees/spike-alpha"
    # The two files of the user's convention exist in the worktree:
    assert (root / ".worktrees" / "spike-alpha" / ".spike" / "STATE.md").is_file()
    assert (root / ".worktrees" / "spike-alpha" / ".spike" / "TASKS.md").is_file()
    # The second runner attaches:
    code2, reply2 = _open_named(root, "alpha", agent="a-second")
    assert code2 == 0 and reply2["state"] == "attached", reply2
    assert reply2["entry"]["id"] == entry["id"]
    named = spikes.named_entry(root, "alpha")
    assert named["id"] == entry["id"]
    assert named["verdict"] == "" and named["recorded"] == ""
    agents = [s["agent"] for s in named["sessions"]]
    assert agents == ["a-runner", "a-second"]


def test_attach_retry(tmp_path):
    """Attaching twice replaces the same agent's line: the sessions read
    [a-one, a-two], each once, with no last-ten cut involved (finding
    WR-registers-spikes-8; break: append without removing the same agent's
    line)."""
    root = _repo.make_project(tmp_path)
    _worktree(root, "again")
    code, reply = _open_named(root, "again", agent="a-one")
    assert code == 0 and reply["state"] == "opened", reply
    code2, reply2 = _open_named(root, "again", agent="a-two")
    assert code2 == 0 and reply2["state"] == "attached", reply2
    code3, reply3 = _open_named(root, "again", agent="a-two")
    assert code3 == 0 and reply3["state"] == "attached", reply3
    stored = spikes.named_entry(root, "again")
    agents = [s["agent"] for s in stored["sessions"]]
    assert agents == ["a-one", "a-two"], agents


def test_increment(tmp_path):
    """O5: ``record --increment`` replaces Answer and Follow-up and adds a
    session line (replacing the same agent's)."""
    root = _repo.make_project(tmp_path)
    _worktree(root, "long")
    code, reply = _open_named(root, "long", agent="a-one")
    entry = reply["entry"]
    # An increment replaces Answer and Follow-up:
    inc = {"answer": "halfway there", "follow_up": "read the tests next"}
    code2, reply2 = _record(root, entry, finding=inc, agent="a-one", incremental=True)
    assert code2 == 0 and reply2["state"] == "incremented", reply2
    stored = spikes.named_entry(root, "long")
    assert stored["answer"] == "halfway there"
    assert stored["follow_up"] == "read the tests next"
    assert stored["verdict"] == "" and stored["recorded"] == ""
    assert [s["agent"] for s in stored["sessions"]] == ["a-one"]
    # A second increment by the same agent replaces its session line:
    code3, reply3 = _record(root, entry, agent="a-one", incremental=True,
                            finding={"answer": "still halfway"})
    assert code3 == 0
    stored3 = spikes.named_entry(root, "long")
    assert [s["agent"] for s in stored3["sessions"]] == ["a-one"]
    # A different agent attaches, then its increment adds a line:
    code_attach, attach_reply = _open_named(root, "long", agent="a-two")
    assert code_attach == 0 and attach_reply["state"] == "attached", attach_reply
    _record(root, entry, agent="a-two", incremental=True, finding={"answer": "done now"})
    stored4 = spikes.named_entry(root, "long")
    assert [s["agent"] for s in stored4["sessions"]] == ["a-one", "a-two"]


def test_close(tmp_path):
    """O5: ``close`` sets verdict and ``recorded``, and ``finding_of`` reads
    the final finding; a recorded entry refuses an increment."""
    root = _repo.make_project(tmp_path)
    _worktree(root, "lasting")
    code, reply = _open_named(root, "lasting", agent="a-one")
    entry = reply["entry"]
    _record(root, entry, agent="a-one", incremental=True, finding={"answer": "done now"})
    # The close: the final finding, the entry closed.
    final = sup.finding("The mission", verdict="answered", answer="the mission is met")
    code4, reply4 = _record_close(root, "lasting", final)
    assert code4 == 0 and reply4["state"] == "closed", reply4
    closed = spikes.named_entry(root, "lasting")
    assert closed["id"] == entry["id"]
    assert closed["verdict"] == "answered" and closed["recorded"]
    found = spikes.finding_of(closed)
    assert found["verdict"] == "answered" and found["cached"] is False
    # A recorded entry refuses an increment:
    code5, reply5 = _record(root, entry, agent="a-one", incremental=True,
                            finding={"answer": "late"})
    assert code5 == 1 and reply5["reason"] == "already_recorded", reply5
    # finding_of on an open entry is refused:
    with pytest.raises(Exception) as raised:
        spikes.finding_of({"id": "SP-x", "verdict": ""})
    assert raised.value.code == "not_recorded"


def test_close_refusals(tmp_path):
    """Close's refusals: no caller, an invalid finding, a second close, an
    unknown name and a finding naming another entry (finding
    WR-registers-spikes-6, part 2; decision D14)."""
    root = _repo.make_project(tmp_path)
    _worktree(root, "guarded")
    code, reply = _open_named(root, "guarded", agent="a-one")
    assert reply["entry"]["name"] == "guarded"
    good = sup.finding("The mission", verdict="answered", answer="the mission is met")
    # No marker at all:
    path = root.parent / "guarded.json"
    path.write_text(json.dumps(good))
    marker_env = sup.marker_for(root, agent_id="a-closer")
    code0, reply0 = sup.spike(root, "spike", "close", "--name", "guarded",
                              "--json-file", str(path), "--json", environ={})
    assert code0 == 1 and reply0["reason"] == "no_caller", reply0
    # An invalid finding (eleven evidence lines):
    bad = sup.finding("The mission", verdict="answered",
                      evidence=[f"e{i}" for i in range(11)])
    bad_path = root.parent / "guarded-bad.json"
    bad_path.write_text(json.dumps(bad))
    code1, reply1 = sup.spike(root, "spike", "close", "--name", "guarded",
                              "--json-file", str(bad_path), "--json",
                              environ=marker_env)
    assert code1 == 1 and reply1["reason"] == "finding_invalid", reply1
    # A finding naming another entry:
    mislabelled = sup.finding("The mission", verdict="answered", ledger_id="SP-042")
    mis_path = root.parent / "guarded-mis.json"
    mis_path.write_text(json.dumps(mislabelled))
    code2, reply2 = sup.spike(root, "spike", "close", "--name", "guarded",
                              "--json-file", str(mis_path), "--json",
                              environ=marker_env)
    assert code2 == 1 and reply2["reason"] == "id_mismatch", reply2
    # An unknown name:
    code3, reply3 = sup.spike(root, "spike", "close", "--name", "nosuch",
                              "--json-file", str(path), "--json", environ=marker_env)
    assert code3 == 1 and reply3["reason"] == "no_open_named", reply3
    # The close, then the second close:
    code4, reply4 = sup.spike(root, "spike", "close", "--name", "guarded",
                              "--json-file", str(path), "--json", environ=marker_env)
    assert code4 == 0 and reply4["state"] == "closed", reply4
    code5, reply5 = sup.spike(root, "spike", "close", "--name", "guarded",
                              "--json-file", str(path), "--json", environ=marker_env)
    assert code5 == 1 and reply5["reason"] == "no_open_named", reply5
    _ = code


def test_many_sessions(tmp_path):
    """The file keeps the last ten session lines, so no attach is ever
    refused over the cap; the same agent's retry replaces its line (finding
    WR-registers-spikes-8)."""
    root = _repo.make_project(tmp_path)
    _worktree(root, "crowded")
    code, reply = _open_named(root, "crowded", agent="a-opener")
    assert code == 0, reply
    entry_id = reply["entry"]["id"]
    for index in range(12):
        agent = f"a-{index:02d}"
        code2, reply2 = _open_named(root, "crowded", agent=agent)
        assert code2 == 0 and reply2["state"] == "attached", (index, reply2)
    stored = spikes.named_entry(root, "crowded")
    assert stored["id"] == entry_id
    text = (root / ".factory" / "spikes" / f"{entry_id}.md").read_text()
    session_lines = [line for line in text.split("\n") if line.startswith("- 2026")]
    assert len(session_lines) == 10, session_lines
    assert stored["sessions"][-1]["agent"] == "a-11"
    # The opener's retry replaces its own line instead of adding one:
    code3, reply3 = _open_named(root, "crowded", agent="a-opener")
    assert code3 == 0 and reply3["state"] == "attached", reply3
    stored3 = spikes.named_entry(root, "crowded")
    agents = [s["agent"] for s in stored3["sessions"]]
    assert agents.count("a-opener") == 1 and agents[-1] == "a-opener"


def test_attach_recreates_a_lost_worktree(tmp_path):
    """An attach over a worktree that was removed, its branch standing,
    re-creates the worktree and attaches — the creator is built
    (survey-upkeep 3.5, worktrees.create_spike; finding
    WR-registers-spikes-8)."""
    root = _repo.make_project(tmp_path)
    worktree = _worktree(root, "vanish")
    code, reply = _open_named(root, "vanish", agent="a-opener")
    assert code == 0, reply
    entry_id = reply["entry"]["id"]
    before = spikes.named_entry(root, "vanish")["sessions"]
    from tests.unit._repo import _git

    _git(root, "worktree", "remove", "--force", str(worktree))
    code2, reply2 = _open_named(root, "vanish", agent="a-second")
    assert code2 == 0 and reply2["state"] == "attached", reply2
    stored = spikes.named_entry(root, "vanish")
    assert stored["id"] == entry_id
    agents = [s["agent"] for s in stored["sessions"]]
    assert agents == [before and before[0]["agent"], "a-second"]


def test_refused_attach_writes_nothing(tmp_path):
    """A refused attach — the worktree's path occupied by a plain directory,
    no creator can run — writes no session line and removes nothing
    (WR-survey-upkeep-13: the guard the renamed test lost)."""
    root = _repo.make_project(tmp_path)
    worktree = _worktree(root, "occupied")
    code, reply = _open_named(root, "occupied", agent="a-opener")
    assert code == 0, reply
    from tests.unit._repo import _git

    _git(root, "worktree", "remove", "--force", str(worktree))
    plain = root / ".worktrees" / "spike-occupied"
    plain.mkdir(parents=True)
    (plain / "belongs.to.someone").write_text("not a worktree\n", encoding="utf-8")
    before = spikes.named_entry(root, "occupied")["sessions"]
    code2, reply2 = _open_named(root, "occupied", agent="a-second")
    assert code2 != 0, reply2
    stored = spikes.named_entry(root, "occupied")
    assert [s["agent"] for s in stored["sessions"]] == \
        [s["agent"] for s in before]
    assert (plain / "belongs.to.someone").exists()


def _record(root, entry, finding=None, agent="a-runner", incremental=False):
    from pathlib import Path as _P

    path = _P(str(root.parent)) / f"named-finding-{entry['id']}.json"
    if finding is None:
        finding = sup.finding(entry["question"], ledger_id=entry["id"])
    path.write_text(json.dumps(finding))
    argv = ["spike", "record", "--id", entry["id"], "--json-file", str(path)]
    if incremental:
        argv.append("--increment")
    return sup.spike(root, *argv, "--json", environ=sup.marker_for(root, agent_id=agent))


def _record_close(root, name, finding):
    path = root.parent / f"close-{name}.json"
    path.write_text(json.dumps(finding))
    return sup.spike(root, "spike", "close", "--name", name, "--json-file", str(path),
                     "--json", environ=sup.marker_for(root))


def test_no_creator(tmp_path):
    """1.3: the creator is built (survey-upkeep 3.5), so the open makes the
    worktree at the stored ref — outside the lock — and the entry stands."""
    root = _repo.make_project(tmp_path)
    code, reply = _open_named(root, "makerless")
    assert code == 0 and reply["state"] == "opened", reply
    assert (root / ".worktrees" / "spike-makerless" / ".git").exists()
    assert len(spikes.spikes_list(root)) == 1
    # A second open attaches to the made worktree.
    code2, reply2 = _open_named(root, "makerless")
    assert code2 == 0 and reply2["state"] == "attached", reply2
    assert (root / ".worktrees" / "spike-makerless" / ".spike" / "STATE.md").is_file()


def test_creator_stand_in(tmp_path, monkeypatch):
    """A stand-in ``create_spike`` gets the name, the branch and the commit,
    and the open then finishes. A ``WorktreeError`` of the maker is the
    refused reply with its code (finding WR-registers-spikes-7): the closed
    list carries the maker's codes, and a code outside them is ``git``."""
    root = _repo.make_project(tmp_path)
    from vsdd.state import worktrees

    calls = {}

    def create_spike(r, name, branch, base, repo=""):
        calls["args"] = (r, name, branch, base)
        return _worktree(r, name, branch)

    monkeypatch.setattr(worktrees, "create_spike", create_spike, raising=False)
    run = sup.open_run(root, request="Made worktree")
    env = sup.marker_for(root, cwd=root)
    code, reply = sup.spike(root, "spike", "open", "--run", run["id"], "--name", "made",
                            "--json", environ=env)
    assert code == 0 and reply["state"] == "opened", reply
    r, name, branch, base = calls["args"]
    assert name == "made" and branch == "spike/made" and len(base) == 40
    assert reply["entry"]["ref"] == base

    # A maker's ``not_permitted`` is the exit-1 refused reply (3.1's closed
    # list), not the exit-2 internal error:
    from vsdd.state.worktrees import WorktreeError

    def refusing_spike(r, name, branch, base, repo=""):
        raise WorktreeError("not_permitted", "the Bash sandbox refused it")

    monkeypatch.setattr(worktrees, "create_spike", refusing_spike, raising=False)
    run2 = sup.open_run(root, request="Refused worktree")
    code2, reply2 = sup.spike(root, "spike", "open", "--run", run2["id"], "--name", "denied",
                              "--json", environ=sup.marker_for(root, cwd=root))
    assert code2 == 1 and reply2["reason"] == "not_permitted", reply2
    assert reply2["state"] == "refused"

    def odd_failure(r, name, branch, base, repo=""):
        raise WorktreeError("missing", "the worktree vanished mid-make")

    monkeypatch.setattr(worktrees, "create_spike", odd_failure, raising=False)
    run3 = sup.open_run(root, request="Odd worktree failure")
    code3, reply3 = sup.spike(root, "spike", "open", "--run", run3["id"], "--name", "odd",
                              "--json", environ=sup.marker_for(root, cwd=root))
    assert code3 == 1 and reply3["reason"] == "git", reply3


def test_killed_after_entry(tmp_path):
    """5.2: a kill after the entry leaves the next ``open --name`` attaching
    and ensuring again — the two files reappear, no second entry."""
    root = _repo.make_project(tmp_path)
    worktree = _worktree(root, "killed")
    code, reply = _open_named(root, "killed")
    assert code == 0
    entry_id = reply["entry"]["id"]
    (worktree / ".spike" / "STATE.md").unlink()
    (worktree / ".spike" / "TASKS.md").unlink()
    code2, reply2 = _open_named(root, "killed", agent="a-second")
    assert code2 == 0 and reply2["state"] == "attached", reply2
    assert reply2["entry"]["id"] == entry_id
    assert (worktree / ".spike" / "STATE.md").is_file()
    assert (worktree / ".spike" / "TASKS.md").is_file()
    assert len(spikes.spikes_list(root)) == 1


def test_adoption_proof(tmp_path):
    """5.3: the worktree is adopted only when its branch is the spike's; a
    plain directory is ``occupied``; a refusal writes no entry."""
    root = _repo.make_project(tmp_path)
    # Wrong branch: the worktree exists, the branch does not match.
    _worktree(root, "wrong", branch="story/S-9.01")
    code, reply = _open_named(root, "wrong")
    assert code == 1 and reply["reason"] == "branch_mismatch", reply
    assert spikes.spikes_list(root) == []
    # A plain directory at the spike's own spot: occupied.
    plain = root / ".worktrees" / "spike-plain"
    plain.mkdir(parents=True)
    code2, reply2 = _open_named(root, "plain")
    assert code2 == 1 and reply2["reason"] == "occupied", reply2
    assert spikes.spikes_list(root) == []
    # The right branch is adopted:
    _worktree(root, "right")
    code3, reply3 = _open_named(root, "right")
    assert code3 == 0 and reply3["state"] == "opened", reply3
    assert len(spikes.spikes_list(root)) == 1


def test_files_never_overwritten(tmp_path):
    """5.3: an existing file, or a symlinked ``.spike``, stays as it is."""
    root = _repo.make_project(tmp_path)
    worktree = _worktree(root, "keeper")
    spike_dir = worktree / ".spike"
    spike_dir.mkdir()
    (spike_dir / "STATE.md").write_text("# the person's own state\n", encoding="utf-8")
    code, reply = _open_named(root, "keeper")
    assert code == 0, reply
    assert (spike_dir / "STATE.md").read_text() == "# the person's own state\n"
    assert not (spike_dir / "TASKS.md").exists() or (spike_dir / "TASKS.md").is_file()
    # A symlinked .spike is left entirely alone:
    worktree2 = _worktree(root, "linked")
    outside = tmp_path / "outside"
    outside.mkdir()
    (worktree2 / ".spike").symlink_to(outside, target_is_directory=True)
    code2, reply2 = _open_named(root, "linked")
    assert code2 == 0, reply2
    assert not (outside / "STATE.md").exists()


def test_files_unwritable(tmp_path):
    """A worktree directory that cannot be written makes the ensure fail
    loudly: the open exits 2 naming ``.spike``, never silently without the
    two files (finding WR-registers-spikes-11; break: swallow the OSError of
    ``_ensure_spike_files``)."""
    import os as _os
    import stat as _stat

    root = _repo.make_project(tmp_path)
    worktree = _worktree(root, "frozen")
    _os.chmod(worktree, _stat.S_IRUSR | _stat.S_IXUSR)  # readable, not writable
    try:
        code, reply = _open_named(root, "frozen")
        assert code == 2, (code, reply)
        assert ".spike" in json.dumps(reply), reply
        assert not (worktree / ".spike" / "STATE.md").exists()
    finally:
        _os.chmod(worktree, _stat.S_IRWXU)


def test_bad_names(tmp_path):
    """5.1: ``/``, ``..``, a space, ``é``, ``*`` and 49 characters are
    ``bad_name``; 48 characters are not."""
    root = _repo.make_project(tmp_path)
    for bad in ("a/b", "..", "a b", "é", "*", "x" * 49):
        code, reply = _open_named(root, bad)
        assert code == 1 and reply["reason"] == "bad_name", (bad, reply)
    run = sup.open_run(root, request="Longest name")
    env = sup.marker_for(root, cwd=root)
    code2, reply2 = sup.spike(root, "spike", "open", "--run", run["id"],
                              "--name", "y" * 48, "--json", environ=env)
    # 48 characters pass the name rule, and the creator (survey-upkeep 3.5)
    # makes the worktree.
    assert code2 == 0 and reply2["state"] == "opened", reply2


def test_named_remedies(tmp_path):
    """5.1's remedies: ``named_needs_close`` names the increment and the
    close; ``not_named`` names the record without ``--increment``."""
    root = _repo.make_project(tmp_path)
    _worktree(root, "polite")
    code, reply = _open_named(root, "polite")
    entry = reply["entry"]
    # A plain record on a named spike:
    path = root.parent / "pf.json"
    path.write_text(json.dumps(sup.finding(entry["question"], ledger_id=entry["id"])))
    code2, reply2 = sup.spike(root, "spike", "record", "--id", entry["id"],
                              "--json-file", str(path), "--json",
                              environ=sup.marker_for(root))
    assert code2 == 1 and reply2["reason"] == "named_needs_close", reply2
    assert "vsdd spike record --id " in reply2["error"]
    assert "--increment" in reply2["error"]
    assert "vsdd spike close --name polite" in reply2["error"]
    # An increment on a quick spike:
    _worktree_free_quick = sup.open_step(root, "Quick question")
    quick_code, quick_reply, _ = _worktree_free_quick
    quick_id = quick_reply["entry"]["id"]
    ipath = root.parent / "iq.json"
    ipath.write_text(json.dumps({"answer": "an increment"}))
    code3, reply3 = sup.spike(root, "spike", "record", "--id", quick_id,
                              "--json-file", str(ipath), "--increment", "--json",
                              environ=sup.marker_for(root))
    assert code3 == 1 and reply3["reason"] == "not_named", reply3
    assert "without --increment" in reply3["error"]
    assert quick_id in reply3["error"]  # the entry id, named (finding
    # WR-registers-spikes-12; break: a message without it)
