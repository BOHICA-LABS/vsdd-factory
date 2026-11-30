"""The walled ledger: the second place, the identifier sequence, the sealed
outside view (plan widen/wave-3/spike-walled 7, ``l``). The real
``check_text``, the real registry and the real flush take both places; no
stand-in of the artifact identity is installed here."""

from __future__ import annotations

import json
import subprocess
import sys

import pytest

from tests.unit import _repo
from tests.unit import test_registers_spikes_support as sup
from tests.unit.test_spike_walled_support import WALLED_REL
from vsdd.state.store import StoreCorrupt, write_via_tmp

MARK = "MARK-sw-ledger"


def waldir(root):
    return root / WALLED_REL


def write_walled_entry(root, entry) -> None:
    """One ledger entry written at the walled place, the way the tool does."""
    from vsdd.state import spikes as spikes_lib

    write_via_tmp(
        waldir(root) / f"{entry['id']}.md", spikes_lib.render_entry(entry).encode("utf-8")
    )


def test_places(tmp_path):
    """O5, D1: a product-owner's step spike opens at the walled place and an
    implementer's at the first, as SP-001 and SP-002 in one sequence; the
    real ``check_text`` takes both files and a flush of the project passes."""
    root = _repo.make_project(tmp_path)
    code, po, _ = sup.open_step(root, key="story/S-9.01/implement.1",
                                agent_type="vsdd-factory:product-owner")
    assert code == 0, po
    assert po["entry"]["path"] == f"{WALLED_REL}/SP-001.md"
    code2, imp, _ = sup.open_step(root, question="Second question",
                                  key="story/S-9.01/verify.1")
    assert code2 == 0, imp
    assert imp["entry"]["path"] == ".factory/spikes/SP-002.md"
    from vsdd.state.artifacts import check_text
    from vsdd.config import load

    config = load(root / ".factory" / "factory.toml")
    for entry in (po["entry"], imp["entry"]):
        text = (root / entry["path"]).read_text(encoding="utf-8")
        assert check_text(entry["path"], text, config=config) == []
    from vsdd.state import spikes as spikes_lib

    entries = spikes_lib._entries(root)
    assert [e["id"] for e in entries] == ["SP-001", "SP-002"]


def test_frontmatter(tmp_path):
    """D4: a walled entry's frontmatter holds no question and no method line;
    the round trip keeps the body texts; the catalogue's index record of the
    walled file holds no question text."""
    root = _repo.make_project(tmp_path)
    code, reply, _ = sup.open_step(root, agent_type="vsdd-factory:product-owner")
    assert code == 0, reply
    entry_id = reply["entry"]["id"]
    finding_path = tmp_path / "f.json"
    finding_path.write_text(json.dumps(
        sup.finding(reply["entry"]["question"], answer=f"shown by {MARK}",
                    method=f"read {MARK}", ledger_id=entry_id)))
    code2, recorded = sup.spike(root, "spike", "record", "--id", entry_id,
                                "--json-file", str(finding_path), "--json",
                                environ=sup.marker_for(root))
    assert code2 == 0, recorded
    text = (waldir(root) / f"{entry_id}.md").read_text(encoding="utf-8")
    frontmatter = text.split("---")[1]
    front_lines = frontmatter.splitlines()
    assert not [line for line in front_lines if line.startswith("question:")
                or line.startswith("method:")]
    assert MARK not in frontmatter
    assert "## Method" in text or "## Answer" in text
    from vsdd.state import spikes as spikes_lib

    parsed = spikes_lib._read_entry(root, entry_id)
    assert parsed["question"] == "Does the fold hold?"
    assert parsed["method"] == f"read {MARK}" and parsed["answer"] == f"shown by {MARK}"
    from tests.unit.test_registers_spikes_ledger import _generated_texts

    for question in _generated_texts():
        base = dict(parsed, question=question)
        assert spikes_lib.parse_entry(
            spikes_lib.render_entry(base), base["path"]
        ) == base
    from vsdd.state import catalogue

    indexed = catalogue.index(root)
    walled = [rel for rel in indexed if "_spikes" in rel]
    assert walled, sorted(indexed)
    for rel in walled:
        assert MARK not in json.dumps(indexed[rel].frontmatter)


def test_public_readers_sealed(tmp_path):
    """3.1, D3, B4: the three public readers return a walled entry sealed —
    24 keys with the same types, exactly seven fields blanked, the changed
    promises' fields equal to the file's — and ``finding_of`` refuses a
    sealed entry ``walled``; no text field carries the marker."""
    root = _repo.make_project(tmp_path)
    code, reply, _ = sup.open_step(root, agent_type="vsdd-factory:product-owner",
                                   key="story/S-9.01/implement.1")
    assert code == 0, reply
    entry_id = reply["entry"]["id"]
    finding_path = tmp_path / "f.json"
    finding_path.write_text(json.dumps(sup.finding(
        reply["entry"]["question"], answer=f"the answer {MARK}",
        method=f"the method {MARK}", evidence=[MARK],
        artifacts=[f"art {MARK}"], follow_up=f"next {MARK}", ledger_id=entry_id)))
    code2, _recorded = sup.spike(root, "spike", "record", "--id", entry_id,
                                 "--json-file", str(finding_path), "--json",
                                 environ=sup.marker_for(root))
    assert code2 == 0
    from vsdd.state import spikes as spikes_lib

    full = spikes_lib._read_entry(root, entry_id)
    sealed = spikes_lib.sealed(full)
    assert len(sealed) == 24
    assert sealed["question"] == "" and sealed["answer"] == ""
    assert sealed["method"] == "" and sealed["follow_up"] == ""
    assert sealed["evidence"] == [] and sealed["artifacts"] == []
    assert sealed["confidence"] == 0
    assert full["question"] != "" and full["evidence"] != []
    from tests.unit.test_registers_spikes_ledger import entry_of

    write_walled_entry(root, entry_of(
        root, id="SP-101", name="walled-one", agent="a-named",
        asker_type="vsdd-factory:product-owner", verdict="",
        read_deny=["holdout", "reviews", "runs", "outside"],
        path=f"{WALLED_REL}/SP-101.md"))
    readers = (
        ("spikes_list", spikes_lib.spikes_list(root)[0]),
        ("named_entry", spikes_lib.named_entry(root, "walled-one")),
        ("spike_entry", spikes_lib.spike_entry(root, "a-runner", "")),
    )
    for reader, entry in readers:
        assert entry is not None, reader
        assert set(entry) == set(sealed), reader
        assert entry["question"] == "" and MARK not in json.dumps(
            {k: v for k, v in entry.items() if k != "path"}
        ), reader
        source = full if reader != "named_entry" else spikes_lib._read_entry(root, "SP-101")
        for key in ("id", "name", "asker", "agent", "read_deny", "minutes", "verdict",
                    "recorded", "sessions", "worktree", "branch"):
            assert entry[key] == source[key], (reader, key)
    with pytest.raises(Exception) as raised:
        spikes_lib.finding_of(spikes_lib.spikes_list(root)[0])
    assert raised.value.code == "walled", raised.value
    # a full walled entry still carries its finding inside the commands
    finding = spikes_lib.finding_of(full)
    assert finding["answer"] == f"the answer {MARK}"


def test_sealed_never_written(tmp_path):
    """5.3: a sealed entry is refused by the writer and the file's bytes stay
    as they were."""
    root = _repo.make_project(tmp_path)
    code, reply, _ = sup.open_step(root, agent_type="vsdd-factory:product-owner")
    assert code == 0, reply
    entry_id = reply["entry"]["id"]
    path = waldir(root) / f"{entry_id}.md"
    before = path.read_bytes()
    from vsdd.state import spikes as spikes_lib
    from vsdd.config import load

    sealed = spikes_lib.sealed(spikes_lib._read_entry(root, entry_id))
    with pytest.raises(StoreCorrupt):
        spikes_lib._write_entry(root, sealed, load(root / ".factory" / "factory.toml"))
    assert path.read_bytes() == before


def test_corrupt(tmp_path):
    """5.1: a walled file that does not parse, one with no id, a walled place
    that is a regular file, and one identifier in both places are
    :class:`StoreCorrupt` naming the path — the readers and ``spike open``."""
    from vsdd.state import spikes as spikes_lib

    root = _repo.make_project(tmp_path)
    code, reply, _ = sup.open_step(root, agent_type="vsdd-factory:product-owner")
    assert code == 0, reply
    path = waldir(root) / f"{reply['entry']['id']}.md"
    # a file that does not parse
    path.write_text("not a ledger entry\n", encoding="utf-8")
    with pytest.raises(StoreCorrupt) as raised:
        spikes_lib.spikes_list(root)
    assert "_spikes" in str(raised.value)
    path.unlink()
    # a file with no id
    path.write_text("---\nid: \"\"\n---\n", encoding="utf-8")
    with pytest.raises(StoreCorrupt):
        spikes_lib.spikes_list(root)
    path.unlink()
    # the walled place as a regular file
    import shutil

    shutil.rmtree(waldir(root))
    waldir(root).write_text("a file, not a directory\n", encoding="utf-8")
    with pytest.raises(StoreCorrupt) as raised:
        spikes_lib.spikes_list(root)
    assert "_spikes" in str(raised.value)
    waldir(root).unlink()
    waldir(root).mkdir()
    code2, reply2, _ = sup.open_step(root, question="Second walled question",
                                     key="story/S-9.01/verify.1",
                                     agent_type="vsdd-factory:product-owner")
    assert code2 == 0, reply2
    # one identifier in both places
    text = (waldir(root) / f"{reply2['entry']['id']}.md").read_bytes()
    write_via_tmp(root / ".factory" / "spikes" / f"{reply2['entry']['id']}.md", text)
    with pytest.raises(StoreCorrupt) as raised:
        spikes_lib.spikes_list(root)
    assert ".factory/spikes" in str(raised.value) and "_spikes" in str(raised.value)
    (root / ".factory" / "spikes" / f"{reply2['entry']['id']}.md").unlink()
    # spike open refuses exit 2 on an unreadable ledger
    shutil.rmtree(waldir(root))
    waldir(root).write_text("still a file\n", encoding="utf-8")
    code3, reply3, _ = sup.open_step(root, question="Third question",
                                     key="story/S-9.01/verify.2",
                                     agent_type="vsdd-factory:product-owner")
    assert code3 == 2, reply3
    # the walled place at mode 000: the listing failing is the ledger's
    # reading failing — nothing is silently an empty ledger, and no
    # identifier is reused (finding WR-spike-walled-4)
    waldir(root).unlink()
    waldir(root).mkdir()
    code4, reply4, _ = sup.open_step(root, question="Fourth question",
                                     key="story/S-9.01/verify.3",
                                     agent_type="vsdd-factory:product-owner")
    assert code4 == 0, reply4
    import os

    os.chmod(waldir(root), 0o000)
    try:
        with pytest.raises(StoreCorrupt):
            spikes_lib.spikes_list(root)
        with pytest.raises(StoreCorrupt):
            spikes_lib.walled_worktrees(root)
        code5, _refused, _ = sup.open_step(root, question="Fifth question",
                                           key="story/S-9.01/verify.4",
                                           agent_type="vsdd-factory:product-owner")
        assert code5 == 2
    finally:
        os.chmod(waldir(root), 0o755)
    # the walled place at mode 555: the write of an entry is StoreCorrupt
    # naming the path, not an internal error (finding WR-spike-walled-4)
    os.chmod(waldir(root), 0o555)
    try:
        entry = spikes_lib._read_entry(root, reply4["entry"]["id"])
        from vsdd.config import load

        with pytest.raises(StoreCorrupt) as raised:
            spikes_lib._write_entry(root, entry,
                                    load(root / ".factory" / "factory.toml"))
        assert "cannot be written" in str(raised.value)
    finally:
        os.chmod(waldir(root), 0o755)
    # _next_id with the walled place at mode 000, directly: the identifier
    # sequence cannot be read from a place that cannot be listed — a
    # StoreCorrupt, never a silently reused identifier (finding
    # WR-spike-walled-4; break: the listing back to a glob, which answers
    # nothing and mints the taken identifier again)
    os.chmod(waldir(root), 0o000)
    try:
        with pytest.raises(StoreCorrupt):
            spikes_lib._next_id(root)
    finally:
        os.chmod(waldir(root), 0o755)
    # a public place at mode 000 beside a walled place: the reading of the
    # walled ledger fails with the public directory named — the bound maps
    # the fault to ledger_unreadable, held at the rule (finding
    # WR-spike-walled-4)
    os.chmod(root / ".factory" / "spikes", 0o000)
    try:
        with pytest.raises(StoreCorrupt) as raised:
            spikes_lib.walled_worktrees(root)
        assert ".factory/spikes" in str(raised.value)
    finally:
        os.chmod(root / ".factory" / "spikes", 0o755)


def test_ids_two_processes(tmp_path):
    """5.2: two processes opening a public and a walled spike take two
    identifiers of the one sequence. Each child, and each retry, carries its
    own caller marker: the store consumes a marker when it reads it, so one
    shared marker would refuse the second child ``no_caller`` (finding
    WR-spike-walled-6)."""
    root = _repo.make_project(tmp_path)
    run_impl, key_impl = sup.prepare(root, "Public process question")
    run_po, key_po = sup.prepare(root, "Walled process question",
                                 agent_type="vsdd-factory:product-owner")
    cli = Path_cli()
    import os

    def child(run_id, key):
        environment = dict(os.environ)
        # one marker per child, per retry — a marker read is a marker spent
        environment.update(sup.marker_for(root, cwd=root))
        environment["PYTHONPATH"] = str(Path_plugins())
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        environment["HOME"] = str(root.parent)
        return subprocess.Popen(
            [sys.executable, "-B", cli, "-C", str(root), "spike", "open",
             "--run", run_id, "--step", key, "--json"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=environment,
        )

    def settle(run_id, key, process):
        # the loser of the lock race answers busy and tries again
        while True:
            out, err = process.communicate(timeout=10)
            reply = json.loads(out) if out.strip() else {}
            if process.returncode == 1 and reply.get("reason") == "busy":
                process = child(run_id, key)
                continue
            assert process.returncode == 0, (out, err)
            return reply

    # both children START before either is settled: two processes contend for
    # the flush lock at once (finding WR-spike-walled-6 — a sequential start
    # no longer contends, and passes even with the lock broken)
    first = child(run_impl, key_impl)
    second = child(run_po, key_po)
    one = settle(run_impl, key_impl, first)
    two = settle(run_po, key_po, second)
    assert one["state"] == "opened" and two["state"] == "opened", (one, two)
    assert {one["entry"]["id"], two["entry"]["id"]} == {"SP-001", "SP-002"}
    assert one["entry"]["path"] != two["entry"]["path"]


def Path_cli() -> str:
    from tests.hooks.runner_helpers import PLUGIN

    return str(PLUGIN / "py" / "cli.py")


def Path_plugins():
    from tests.hooks.runner_helpers import PLUGIN

    return str(PLUGIN / "py")


def test_worktrees(tmp_path):
    """3.1: the roots the walled entries record, resolved, by id — a relative
    and a spaced name included, a story worktree and a public entry left
    out."""
    from tests.unit._repo import _git
    from vsdd.state import gitrun
    from vsdd.state import spikes as spikes_lib
    from tests.unit.test_registers_spikes_ledger import entry_of

    root = _repo.make_project(tmp_path)
    head = gitrun.git(root, "rev-parse", "develop").strip()
    _git(root, "worktree", "add", "-q", "-b", "kept/x", ".claude/worktrees/kept x é", head)
    kept = (root / ".claude" / "worktrees" / "kept x é").resolve()
    _git(root, "worktree", "add", "-q", "-b", "story/w", ".worktrees/S-9.01", head)
    story = (root / ".worktrees" / "S-9.01").resolve()

    def walled_entry(identifier, worktree):
        return entry_of(
            root, id=identifier, asker_type="vsdd-factory:product-owner",
            read_deny=["holdout", "reviews", "runs", "outside"],
            worktree=worktree, path=f"{WALLED_REL}/{identifier}.md",
        )

    # nothing yet
    assert spikes_lib.walled_worktrees(root) == ()
    # an entry with no worktree and one with the empty string name nothing
    write_walled_entry(root, walled_entry("SP-001", ""))
    write_walled_entry(root, walled_entry("SP-002", "does not exist"))
    found = spikes_lib.walled_worktrees(root)
    assert [item[1] for item in found] == ["SP-002"]
    # a relative worktree resolves; a name with a space and an é resolves
    (waldir(root) / "SP-002.md").unlink()
    write_walled_entry(root, walled_entry("SP-003", ".claude/worktrees/kept x é"))
    found = spikes_lib.walled_worktrees(root)
    assert [item[1] for item in found] == ["SP-003"]
    assert found[0][0] == kept
    assert found[0][2] == frozenset({"a-runner"})
    # a story worktree is left out
    write_walled_entry(root, walled_entry("SP-004", ".worktrees/S-9.01"))
    found = spikes_lib.walled_worktrees(root)
    assert [item[1] for item in found] == ["SP-003"]
    _ = story
    # a public entry with a worktree is left out
    from tests.unit.test_registers_spikes_support import write_entry

    public = entry_of(root, id="SP-005", worktree=".claude/worktrees/kept x é",
                      path=".factory/spikes/SP-005.md")
    write_entry(root, public)
    found = spikes_lib.walled_worktrees(root)
    assert all(item[1] != "SP-005" for item in found)
