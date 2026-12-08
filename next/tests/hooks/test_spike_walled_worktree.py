"""The kept worktree of a walled spike read as ``holdout`` (the amendment,
plan widen/wave-3/spike-walled, section 4, ``w``): for a caller whose row
denies ``holdout``, read-walls answers a path at, below or above the worktree
as it answers `.factory/holdout` (the differential holds that), and
spike-bounds keeps one check, a write. Every call runs through the real hook
runner with the read-walls and spike-bounds rows (6.4's environment); a test
that expects a pass first shows the blocked twin."""

from __future__ import annotations

import json
import os
import subprocess

import pytest

from tests.hooks import test_spike_bounds_support as sup
from tests.unit import test_registers_spikes_support as rs_sup
from tests.unit.test_registers_spikes_support import promised_registry  # noqa: F401
from tests.unit.test_spike_walled_support import WALLED_REL
from vsdd.hooks import registry

IMPL = "vsdd-factory:implementer"
PO = "vsdd-factory:product-owner"
RUNNER = sup.SPIKE

WALL_DIR = WALLED_REL
ROWS = (sup.ROW, next(entry for entry in registry.RULES if entry.id == "read-walls"))
WRITE_ROW = next(entry for entry in registry.RULES if entry.id == "write-scopes")
EDIT_TAG = "spike-bounds/walled_worktree"


def git(root, *args):
    made = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    assert made.returncode == 0, (args, made.stderr)
    return made.stdout


def write_walled_entry(root, entry) -> None:
    from vsdd.state import spikes as spikes_lib
    from vsdd.state.store import write_via_tmp

    write_via_tmp(root / entry["path"], spikes_lib.render_entry(entry).encode("utf-8"))


def walled_project(tmp_path, name="kept x é"):
    """A project whose kept platform worktree a walled spike records: the
    entry was opened by a runner whose cwd was the worktree, dispatched by
    the product-owner, whose row reads holdout."""
    root = sup.make_project(tmp_path / "proj")
    head = git(root, "rev-parse", "develop").strip()
    worktree = root / ".claude" / "worktrees" / name
    git(root, "worktree", "add", "-q", "-b", "kept/walled", worktree, head)
    (worktree / "secret.md").write_text("the walled finding text\n", encoding="utf-8")
    code, _out, err = sup.fire(
        root,
        sup.payload(root, "Agent", {"subagent_type": RUNNER, "prompt": "go"},
                    agent_id="a-po", agent_type=PO),
        entries=(sup.ROW,),
    )
    assert code == 0, err
    request = root / "question.json"
    request.write_text(json.dumps(rs_sup.spike_request("The walled worktree question")))
    from vsdd.hooks import admissions as admissions_lib

    real = admissions_lib.asker_types
    admissions_lib.asker_types = (
        lambda project, *, session_id, agent_id, now="": [PO]
    )
    try:
        code2, reply = rs_sup.spike(
            root, "spike", "open", "--question-file", str(request), "--json",
            environ=rs_sup.marker_for(root, agent_id="a-walled-runner", cwd=worktree))
    finally:
        admissions_lib.asker_types = real
    assert code2 == 0, reply
    assert reply["entry"]["path"] == (
        f"{WALL_DIR}/{reply['entry']['id']}.md"
    ), reply
    assert reply["entry"]["worktree"], reply
    return root, worktree, reply["entry"]["id"]


def payload_for(root, tool, tool_input, agent_type=IMPL, agent_id="a-stranger"):
    return sup.payload(root, tool, tool_input, agent_id=agent_id, agent_type=agent_type)


def block_tag(root, payload, tag="read-walls/class_denied"):
    code, _out, err = sup.fire(root, payload, entries=ROWS)
    assert code == 10, err
    assert tag in err, err
    return err


def passes(root, payload, entries=ROWS):
    code, _out, err = sup.fire(root, payload, entries=entries)
    assert code == 0, err
    return err


def walled_calls(root, worktree):
    """The calls rows 1 and 4 judge, one per row of the judgment: the file
    tools, the search roots and the Bash grammars — the absolute spelling, the
    cd'd relative one, the backslash-escaped one, the double-slash one (5.4's
    first grammar, G1), the two ``~`` spellings (G1 at the call's ``HOME``),
    the redirect, the git and python carriers. The Edit is the bound's own
    write check; every other call read-walls judges."""
    deep = worktree / "secret.md"
    quoted = sup.quoted(deep)
    rooted = sup.quoted(worktree)
    name = worktree.name
    escaped = name.replace(" ", chr(92) + " ")
    tilde_root = "/".join(root.relative_to(root.parent).parts)
    return (
        ("Read", {"file_path": str(deep)}, None),
        ("Edit", {"file_path": str(deep), "old_string": "t", "new_string": "u"}, EDIT_TAG),
        ("Grep", {"pattern": "finding", "path": str(worktree)}, None),
        ("Glob", {"pattern": "*.md", "path": str(worktree)}, None),
        ("Bash", {"command": f"cat {quoted}"}, None),
        ("Bash", {"command": f"cd {rooted} && cat secret.md"}, None),
        # the relative spellings G2's raw text cannot name, G1 measures
        ("Bash", {"command": f"cd {sup.quoted(root / '.claude' / 'worktrees')} "
                             f"&& cat {escaped}/secret.md"}, None),
        ("Bash", {"command": f"cat .claude/worktrees/{escaped}/secret.md"}, None),
        ("Bash", {"command": f"cat {sup.quoted('.claude//worktrees/' + name)}/secret.md"}, None),
        # the ~ spelling, taken at the call's HOME (finding WR-spike-walled-1):
        # the runner fires with HOME at the project's parent, so the project's
        # path below it is the tilde's spelling
        ("Bash", {"command": f"cat ~/{tilde_root}/.claude/worktrees/{escaped}/secret.md"}, None),
        ("Bash", {"command": f"cat < {quoted}"}, None),
        ("Bash", {"command": f"git -C {rooted} log"}, None),
        ("Bash", {"command": f"python3 -c 'open(\"{deep}/n\")'"}, None),
    )


def test_blocked_tools(tmp_path):
    """Rows 1 and 4 by tag: an implementer and main naming a path in the
    walled worktree — every call of `walled_calls` — are blocked, the Edit by
    this bound and every read by read-walls' class reading; the same calls
    pass once the entry is moved to the public place. Every read refusal's
    reason names the spike by its id and the one class reading, the write's
    names the id and the row, and no fix names a command."""
    root, worktree, _entry_id = walled_project(tmp_path)
    calls = walled_calls(root, worktree)
    for caller_type, caller_id in ((IMPL, "a-stranger"), ("main", "a-main")):
        for tool, tool_input, tag in calls:
            err = block_tag(root, payload_for(root, tool, tool_input,
                                              agent_type=caller_type, agent_id=caller_id),
                            tag=tag or "read-walls/class_denied")
            if tag == EDIT_TAG:
                assert f"walled spike {_entry_id}" in err, err
                assert f"{caller_type} is denied holdout" in err or \
                    f"{caller_type or 'main'} is denied holdout" in err, err
                assert "vsdd spike" not in err, err  # the fix names no command
            else:
                # the read refusal names the spike and the class reading
                assert f"walled spike {_entry_id}" in err, err
                assert "read as the holdout class" in err, err
    # the public twin: the same entry moved to the public place — every call
    # passes with the entry at PUB
    from vsdd.state import spikes as spikes_lib
    from tests.unit.test_registers_spikes_support import write_entry

    full = spikes_lib._read_entry(root, _entry_id)
    moved = dict(full, path=f".factory/spikes/{_entry_id}.md")
    write_entry(root, moved)
    (root / WALL_DIR / f"{_entry_id}.md").unlink()
    for caller_type, caller_id in ((IMPL, "a-stranger"), ("main", "a-main")):
        for tool, tool_input, _tag in calls:
            passes(root, payload_for(root, tool, tool_input,
                                     agent_type=caller_type, agent_id=caller_id))


def test_passes(tmp_path):
    """O6, O7: the spike's own runner by identity, main with the wall off,
    a story worktree's path: no block of this bound."""
    root, worktree, _entry_id = walled_project(tmp_path)
    deep = worktree / "secret.md"
    passes(root, payload_for(root, "Read", {"file_path": str(deep)},
                             agent_type=RUNNER, agent_id="a-walled-runner"))
    from tests.unit._repo import set_keys

    set_keys(root, "hooks", main_session_wall=False)
    code, _out, err = sup.fire(root, payload_for(root, "Read",
                                                 {"file_path": str(deep)},
                                                 agent_type="main", agent_id="a-main"),
                               entries=ROWS)
    assert code == 0, err
    set_keys(root, "hooks", main_session_wall=True)
    from tests.unit.test_registers_spikes_ledger import entry_of
    from vsdd.state import gitrun

    head = gitrun.git(root, "rev-parse", "develop").strip()
    git(root, "worktree", "add", "-q", "-b", "story/S-9.01", ".worktrees/S-9.01", head)
    write_walled_entry(root, entry_of(
        root, id="SP-102", asker_type=PO,
        read_deny=["holdout", "reviews", "runs", "outside"],
        worktree=".worktrees/S-9.01",
        path=f"{WALL_DIR}/SP-102.md"))
    passes(root, payload_for(
        root, "Read", {"file_path": str(root / ".worktrees" / "S-9.01" / "n.md")}))


def test_other_runner(tmp_path):
    """B1: another spike's runner, holding an open entry of its own, is
    blocked at a walled spike's worktree."""
    from tests.unit.test_registers_spikes_ledger import entry_of

    root, worktree, _entry_id = walled_project(tmp_path)
    write_walled_entry(root, entry_of(
        root, id="SP-103", asker_type=IMPL,
        read_deny=["holdout", "reviews", "runs", "outside"], agent="a-other-runner",
        worktree=".worktrees/spike-other", name="other",
        path=f"{WALL_DIR}/SP-103.md"))
    deep = worktree / "secret.md"
    block_tag(root, payload_for(root, "Read", {"file_path": str(deep)},
                                agent_type=RUNNER, agent_id="a-other-runner"))


def test_seated(tmp_path):
    """The carrier's own: another spike's runner whose working directory is
    the walled worktree itself is refused — the seat exempts it only while
    the walled place cannot be read. Break: the carrier read by `own_roots`."""
    from tests.unit.test_registers_spikes_ledger import entry_of

    root, worktree, _entry_id = walled_project(tmp_path)
    write_walled_entry(root, entry_of(
        root, id="SP-004", asker_type=PO,
        read_deny=["holdout", "reviews", "runs", "outside"], agent="a-seated",
        worktree=".worktrees/spike-seated", name="seated",
        path=f"{WALL_DIR}/SP-004.md"))
    payload = payload_for(root, "Read", {"file_path": str(worktree / "secret.md")},
                          agent_type=RUNNER, agent_id="a-seated")
    payload["cwd"] = str(worktree)
    block_tag(root, payload)


def test_attached(tmp_path):
    """D10 through ``run_hook``, the real carrier and write-scopes: the
    attached runner of a named walled spike — and of a named public one —
    writes in its worktree and increments, its agent id being the entry's
    ``agent``."""
    from tests.unit._repo import set_keys
    from vsdd.hooks import registry as hook_registry

    write_row = next(entry for entry in hook_registry.RULES if entry.id == "write-scopes")
    root = sup.make_project(tmp_path / "attached")
    head = git(root, "rev-parse", "develop").strip()
    for wall in (False, True):
        set_keys(root, "hooks", main_session_wall=wall)
        git(root, "worktree", "add", "-q", "-b", "spike/attachy",
            ".worktrees/spike-attachy", head)
        run = rs_sup.open_run(root, request="The attached spike question")
        code, reply = rs_sup.spike(root, "spike", "open", "--run", run["id"],
                                   "--name", "attachy", "--json",
                                   environ=rs_sup.marker_for(root, cwd=root))
        assert code == 0, reply
        code2, attached = rs_sup.spike(root, "spike", "open", "--run", run["id"],
                                       "--name", "attachy", "--json",
                                       environ=rs_sup.marker_for(root, agent_id="a-attachy"))
        assert code2 == 0 and attached["state"] == "attached", attached
        worktree = root / ".worktrees" / "spike-attachy"
        # the attached agent's Write in the worktree, through the real
        # write-scopes and this bound: both rows in one call
        code3, _out, err = sup.fire(
            root,
            sup.payload(root, "Write",
                        {"file_path": str(worktree / "notes.md"), "content": "hi"},
                        agent_id="a-attachy"),
            entries=(sup.ROW, write_row),
        )
        assert code3 == 0, err
        inc = root / "inc.json"
        inc.write_text(json.dumps({"ledger_id": attached["entry"]["id"],
                                   "answer": "halfway"}))
        code4, incremented = rs_sup.spike(
            root, "spike", "record", "--id", attached["entry"]["id"],
            "--json-file", str(inc), "--increment", "--json",
            environ=rs_sup.marker_for(root, agent_id="a-attachy"))
        assert code4 == 0 and incremented["state"] == "incremented", incremented
        from vsdd.state import spikes as spikes_lib

        entry = spikes_lib._read_entry(root, attached["entry"]["id"])
        assert entry["agent"] == "a-attachy"
        final = root / "final.json"
        final.write_text(json.dumps(rs_sup.finding(
            "The mission", verdict="answered", answer="met", ledger_id=entry["id"])))
        code5, _closed = rs_sup.spike(root, "spike", "close", "--name", "attachy",
                                      "--json-file", str(final), "--json",
                                      environ=rs_sup.marker_for(root, agent_id="a-attachy"))
        assert code5 == 0
        git(root, "worktree", "remove", "--force", ".worktrees/spike-attachy")
        git(root, "branch", "-D", "spike/attachy")


def _rg_prints_walled(root, pieces, session_dir) -> bool:
    """Whether ripgrep, spawned either way the ``Grep`` tool spawns it —
    inside the search directory with its target ``.``, or from the session's
    directory with the absolute path — prints a line under the kept
    worktree."""
    base = ["rg", "--no-messages", "--hidden", "-n", "walled finding text"]
    wide = [*base, *sum((["-g", piece] for piece in pieces), []), "."]
    attempts = [
        subprocess.run(wide, cwd=str(root), stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, timeout=60),
        subprocess.run([*base, *sum((["-g", piece] for piece in pieces), []),
                        str(root)], cwd=str(session_dir), stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, timeout=60),
    ]
    return any(".claude/worktrees/" in line.split(":", 1)[0]
               for made in attempts for line in made.stdout.splitlines())


RG_FIELDS = ("*.md", "*", "**", "worktrees *.md", ".claude/**", "{worktrees,*.md}")

RG_CLOSED_FIELDS = ("*.rs", ".claude/worktrees/**")


def test_rg_sound(tmp_path):
    """Soundness against the measured tool: where `rg`, spawned either way
    the ``Grep`` tool spawns it, prints a line of the kept worktree, the
    ``Grep`` is refused. Break: the home's readings not judged beside the
    state directory's."""
    import shutil as shutil_mod

    if shutil_mod.which("rg") is None:
        pytest.skip("rg (ripgrep) is not on PATH: the differential test holds "
                    "the readings without it")
    root, _worktree, _entry_id = walled_project(tmp_path)
    from vsdd.state import mount

    mount.ensure_excludes(root)
    for field in RG_FIELDS + RG_CLOSED_FIELDS:
        printed = _rg_prints_walled(root, field.split(" "), root.parent)
        code_, _out, err = sup.fire(
            root,
            payload_for(root, "Grep", {"pattern": "walled finding text", "glob": field}),
            entries=ROWS,
        )
        refused = code_ == 10
        if printed:
            assert refused, (field, err)
        _ = refused


def test_above(tmp_path):
    """Rows 2 and 3: while `.git/info/exclude` does not hide the worktree's
    home, a root `Grep` is `ancestor_search` and its fix names the line; the
    fix applied, it passes, main too; a named spike's `.worktrees/` home is
    judged the same; `grep -rn x .` passes both ways (the limit); a home
    outside the root is refused with the stock fix, and a `Glob` from above
    it with the home's table `None` is refused by the glob reading. Breaks:
    `_exclude_ok` ignores `hidden`; `hidden` not handed to
    `_state_readings`; the `table is None` glob reading."""
    root, _worktree, _entry_id = walled_project(tmp_path)
    from tests.unit.test_registers_spikes_ledger import entry_of

    write_walled_entry(root, entry_of(
        root, id="SP-007", asker_type=PO,
        read_deny=["holdout", "reviews", "runs", "outside"],
        worktree=".worktrees/spike-named", name="named",
        path=f"{WALL_DIR}/SP-007.md"))
    grep = {"pattern": "walled finding text", "path": str(root)}
    exclude = root / ".git" / "info" / "exclude"
    exclude.unlink()  # the lines missing: a project mounted earlier
    # the state directory's line is judged first, then the worktree home's
    err = block_tag(root, payload_for(root, "Grep", grep),
                    tag="read-walls/ancestor_search")
    assert "Ask the person to add the line .factory/ to .git/info/exclude" in err, err
    with exclude.open("w", encoding="utf-8") as handle:
        handle.write(".factory/\n")
    err = block_tag(root, payload_for(root, "Grep", grep),
                    tag="read-walls/ancestor_search")
    assert "Ask the person to add the line .claude/worktrees/ to .git/info/exclude" in err, err
    assert "worktree home of walled spike" in err, err
    with exclude.open("a", encoding="utf-8") as handle:
        handle.write(".claude/worktrees/\n")
    assert ".claude/worktrees/" in exclude.read_text(encoding="utf-8")
    # the named spike's home by .worktrees/: refused without its line, the
    # fix names it, and the line applied the call passes
    err = block_tag(root, payload_for(root, "Grep", grep),
                    tag="read-walls/ancestor_search")
    assert "Ask the person to add the line .worktrees/ to .git/info/exclude" in err, err
    with exclude.open("a", encoding="utf-8") as handle:
        handle.write(".worktrees/\n")
    passes(root, payload_for(root, "Grep", grep))
    passes(root, payload_for(root, "Grep", grep, agent_type="main", agent_id="a-main"))
    # the limit: a recursive search that reads no ignore file passes both ways
    exclude.unlink()
    passes(root, payload_for(root, "Bash", {"command": "grep -rn x ."}))
    with exclude.open("w", encoding="utf-8") as handle:
        handle.write(".factory/\n.worktrees/\n.claude/worktrees/\n")
    passes(root, payload_for(root, "Bash", {"command": "grep -rn x ."}))
    # a home outside the root: no line can hide it, the stock fix stands —
    # the search root is above the project, where the outside home lies
    write_walled_entry(root, entry_of(
        root, id="SP-008", asker_type=PO,
        read_deny=["holdout", "reviews", "runs", "outside"],
        worktree="../outside-kept/x", path=f"{WALL_DIR}/SP-008.md"))
    err = block_tag(root, payload_for(
        root, "Grep", {"pattern": "walled finding text", "path": str(root.parent)}),
        tag="read-walls/ancestor_search")
    assert "Narrow the path" in err, err
    # the same home under a Glob: its table is None outside the root, every
    # Glob reaches — the glob reading refuses before the line is asked
    err = block_tag(root, payload_for(
        root, "Glob", {"pattern": "*.rs", "path": str(root.parent)}),
        tag="read-walls/ancestor_search")
    assert "a glob from above" in err, err


def test_search_through_symlink(tmp_path):
    """A ``Glob`` and a ``Grep`` whose path climbs through a symlink with
    ``..`` are judged at the physical form too — the lexical root spells a
    directory outside the walled worktree, the physical one is in it (break:
    ``search_root``'s lexical form alone judged); the word with ``..`` after
    a symlink is ORCH-34's, the differential holds today's answer."""
    root, worktree, _entry_id = walled_project(tmp_path)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "l").symlink_to(root / ".claude" / "worktrees", target_is_directory=True)
    typed = str(outside / "l" / ".." / "worktrees" / worktree.name)
    block_tag(root, payload_for(root, "Glob", {"pattern": "*.md", "path": typed}))
    block_tag(root, payload_for(root, "Grep", {"pattern": "finding", "path": typed}))


def test_writes(tmp_path):
    """Row 4: with write-scopes alone, every row of walls.toml — main and
    other, the product-owner among the agent rows — and main with the wall
    off answer an `Edit`, a `Write`, an `echo >` and a `cp` at the kept
    worktree exactly as at the public twin; with the whole registry, main's
    file tool and `Bash` write at the worktree carry this bound's
    `walled_worktree`."""
    root, worktree, _entry_id = walled_project(tmp_path)
    from tests.unit._repo import set_keys
    from vsdd.hooks import policy as policy_lib
    from vsdd.state import spikes as spikes_lib
    from tests.unit.test_registers_spikes_support import write_entry

    deep = worktree / "secret.md"
    made = worktree / "made.md"
    writes = (
        ("Edit", {"file_path": str(deep), "old_string": "t", "new_string": "u"}),
        ("Write", {"file_path": str(made), "content": "x"}),
        ("Bash", {"command": f"echo x > {sup.quoted(made)}"}),
        ("Bash", {"command": f"cp {sup.quoted(deep)} {sup.quoted(worktree / 'copy.md')}"}),
    )

    def one(tool, tool_input, agent_type, agent_id, entries):
        return sup.fire(root, payload_for(root, tool, tool_input,
                                          agent_type=agent_type, agent_id=agent_id),
                        entries=entries)[:2]

    # every row of walls.toml: main and other, and every agent row the file
    # declares — the product-owner among them
    walls = policy_lib.tables().walls
    row_names = tuple(
        name for name, table in walls.items()
        if isinstance(table, dict) and name not in ("callers", "reveals")
    )
    callers = tuple((name, "a-" + name.split(":")[-1]) for name in row_names)
    verdicts = {}
    for row in ((WRITE_ROW,)):
        for agent_type, agent_id in callers:
            for tool, tool_input in writes:
                verdicts[(agent_type, tool)] = one(tool, tool_input, agent_type, agent_id, (row,))
    # the public twin: the entry moved to the public place, the same writes
    full = spikes_lib._read_entry(root, _entry_id)
    moved = dict(full, path=f".factory/spikes/{_entry_id}.md")
    write_entry(root, moved)
    (root / WALL_DIR / f"{_entry_id}.md").unlink()
    for agent_type, agent_id in callers:
        for tool, tool_input in writes:
            twin = one(tool, tool_input, agent_type, agent_id, (WRITE_ROW,))
            assert twin == verdicts[(agent_type, tool)], (agent_type, tool, twin)
    # main with the wall off, write-scopes alone: walled equals PUB too
    set_keys(root, "hooks", main_session_wall=False)
    pub_off = {tool: one(tool, tool_input, "main", "a-main", (WRITE_ROW,))
               for tool, tool_input in writes}
    write_walled_entry(root, full)  # the entry walled again
    (root / ".factory" / "spikes" / f"{_entry_id}.md").unlink()
    for tool, tool_input in writes:
        assert one(tool, tool_input, "main", "a-main", (WRITE_ROW,)) == \
            pub_off[tool], (tool,)
    set_keys(root, "hooks", main_session_wall=True)
    # the whole registry: main's file tool and Bash write are row 4's
    for tool, tool_input in writes:
        code, _out, err = sup.fire(
            root, payload_for(root, tool, tool_input, agent_type="main",
                              agent_id="a-main"), entries=None)
        assert code == 10, (tool, err)
        assert EDIT_TAG in err, (tool, err)


def test_unmeasured(tmp_path):
    """Row 5: while the ledger's walled place cannot be read, the
    implementer's reads in kept, sibling and named-spike worktrees are
    `class_denied` and its `Edit` is this bound's `ledger_unreadable`; `src`,
    a story worktree and the worktree holding the caller's `cwd` pass; a
    runner's `Read` of `src` is read-walls' `rule_error`. Breaks: `()` on
    `StoreCorrupt`; the `linked_worktree_of` exemption gone."""
    root, worktree, _entry_id = walled_project(tmp_path)
    import shutil

    from tests.unit.test_registers_spikes_ledger import entry_of
    from vsdd.state import gitrun

    write_walled_entry(root, entry_of(
        root, id="SP-005", asker_type=PO,
        read_deny=["holdout", "reviews", "runs", "outside"],
        worktree=".worktrees/spike-unread", name="unread",
        path=f"{WALL_DIR}/SP-005.md"))
    sibling = root / ".claude" / "worktrees" / "kept-sibling"
    sibling.mkdir(parents=True, exist_ok=True)
    (root / ".worktrees" / "spike-unread").mkdir(parents=True, exist_ok=True)
    wall_dir = root / WALL_DIR
    shutil.rmtree(wall_dir)
    wall_dir.write_text("a file\n", encoding="utf-8")
    for named in (worktree, sibling, root / ".worktrees" / "spike-unread"):
        block_tag(root, payload_for(
            root, "Read", {"file_path": str(named / "anything.md")}),
            tag="read-walls/class_denied")
    block_tag(root, payload_for(
        root, "Edit", {"file_path": str(worktree / "secret.md"),
                       "old_string": "t", "new_string": "u"}),
        tag="spike-bounds/ledger_unreadable")
    # the caller's own seat passes: the worktree holding its cwd
    seated = payload_for(root, "Read",
                         {"file_path": str(worktree / "secret.md")})
    seated["cwd"] = str(worktree)
    passes(root, seated)
    passes(root, payload_for(root, "Read", {"file_path": str(root / "src" / "lib.rs")}))
    head = gitrun.git(root, "rev-parse", "develop").strip()
    git(root, "worktree", "add", "-q", "-b", "story/S-9.02", ".worktrees/S-9.02", head)
    passes(root, payload_for(
        root, "Read", {"file_path": str(root / ".worktrees" / "S-9.02" / "n.md")}))
    # a spike runner's read: the entry's walls cannot be read, the join is
    # read-walls' rule_error, as built
    runner_payload = payload_for(root, "Read",
                                 {"file_path": str(root / "src" / "lib.rs")},
                                 agent_type=RUNNER, agent_id="a-walled-runner")
    code, _out, err = sup.fire(
        root, runner_payload,
        entries=(next(entry for entry in registry.RULES if entry.id == "read-walls"),))
    assert code == 10, err
    assert "read-walls/rule_error" in err, err


def test_inputs(tmp_path):
    """A worktree gone from disk is still walled at its resolved form; a
    name with a space, an é and brackets is judged like any other; a forged
    name with an embedded NUL byte is judged by the call's own text; an
    entry with no worktree names nothing."""
    from tests.unit.test_registers_spikes_ledger import entry_of

    root = sup.make_project(tmp_path / "inputs")

    def walled(identifier, worktree):
        return entry_of(root, id=identifier, asker_type=PO,
                        read_deny=["holdout", "reviews", "runs", "outside"],
                        worktree=worktree, path=f"{WALL_DIR}/{identifier}.md")

    write_walled_entry(root, walled("SP-101", "some/gone/dir"))
    block_tag(root, payload_for(
        root, "Read", {"file_path": str(root / "some" / "gone" / "dir" / "n")}))
    write_walled_entry(root, walled("SP-102", ".claude/worktrees/sp acé[x]"))
    block_tag(root, payload_for(
        root, "Read",
        {"file_path": str(root / ".claude" / "worktrees" / "sp acé[x]" / "n.md")}))
    # a forged input-redirect target with an embedded NUL byte: the word
    # reader answers no targets for the segment (its own fault guard), and
    # the mention scan of the parsed target names the worktree — the fault
    # branch of the spike reading
    forged = str(root / ".claude" / "worktrees" / "sp acé[x]" / "n") + chr(0)
    typed = forged.replace(" ", "\\ ")
    err = block_tag(root, payload_for(root, "Bash", {"command": f"cat < {typed}"}))
    assert "walled spike SP-102" in err, err
    assert "read as the holdout class" in err, err
    write_walled_entry(root, walled("SP-103", ""))
    passes(root, payload_for(root, "Read", {"file_path": str(root / "src" / "lib.rs")}))


def test_path_table(tmp_path):
    """Row 4 by tag and exit: the write block carries the code
    `walled_worktree`, the reason names the worktree, the spike's id and
    the row, and the fix names no command; through the real launcher the
    blocked call is the launcher's exit 2 with the block on stderr."""
    root, worktree, entry_id = walled_project(tmp_path)
    err = block_tag(root, payload_for(
        root, "Edit", {"file_path": str(worktree / "secret.md"),
                       "old_string": "t", "new_string": "u"}), tag=EDIT_TAG)
    assert f"walled spike {entry_id}" in err, err
    assert "vsdd-factory:implementer is denied holdout" in err, err
    assert "vsdd spike" not in err, err  # the fix names no command
    assert "Work from the finding you were given" in err, err
    # the same block through the real launcher: a runner block (10) becomes
    # the Claude Code block (2)
    import json
    import os
    import subprocess

    from tests.hooks import runner_helpers as helpers

    payload = payload_for(root, "Edit", {"file_path": str(worktree / "secret.md"),
                                         "old_string": "t", "new_string": "u"})
    env = dict(os.environ)
    env["CLAUDE_PLUGIN_ROOT"] = str(helpers.PLUGIN)
    env["HOME"] = str(root.parent)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    result = subprocess.run(
        ["sh", str(helpers.PLUGIN / "py" / "launch.sh"), "hook", "gate"],
        input=json.dumps(payload), capture_output=True, text=True,
        cwd=str(root), env=env, timeout=120,
    )
    assert result.returncode == 2, (result.returncode, result.stderr[-400:])
    assert "spike-bounds/walled_worktree" in result.stderr, result.stderr[:400]


def test_limit_branch(tmp_path):
    """The limit, closed by the git wall ((F4b), ORCH-1010): after a commit
    on the kept branch, plain git prints the walled text of the kept branch,
    and the implementer's `git show <branch>:secret.md` is refused with
    read-walls/class_denied — a branch in a revision's place, for a caller
    walled from the holdout: the git wall closes this limit for such a
    caller. Named old then new in the round's outcome (old: the pass the
    first rounds pinned). Break: the git wall's call in rules/read_walls.py::_bash dropped."""
    root, worktree, _entry_id = walled_project(tmp_path)
    git(worktree, "add", "secret.md")
    git(worktree, "-c", "commit.gpgsign=false",
        "-c", "user.email=factory@example.test", "-c", "user.name=Factory Test",
        "commit", "-q", "-m", "the walled finding, kept")
    # the branch tip holds the walled text: plain git prints it
    printed = subprocess.run(
        ["git", "-C", str(worktree), "show", "kept/walled:secret.md"],
        capture_output=True, text=True, timeout=60)
    assert printed.returncode == 0 and "walled finding text" in printed.stdout, printed
    # the git wall refuses the implementer's reading of the kept branch
    code, _out, err = sup.fire(
        root, payload_for(root, "Bash", {"command": "git show kept/walled:secret.md"}), entries=ROWS)
    assert code == 10, (code, err[-400:])  # 10: a rule blocked, the runner's own code
    assert "read-walls/class_denied" in err, err[:400]


def test_cost(tmp_path, monkeypatch):
    """By count: `SK.walled_worktrees` runs once a call for the implementer,
    once for a `Bash` call with three words, and never for the
    product-owner; `_on_disk_spelling` runs once for a root `Grep` with a
    glob; no ledger entry is parsed while no walled place is mounted.
    Breaks: the carrier's cache; the spelled cache."""
    root = sup.make_project(tmp_path / "cost")
    head = git(root, "rev-parse", "develop").strip()
    worktree = root / ".claude" / "worktrees" / "kept-cost"
    git(root, "worktree", "add", "-q", "-b", "kept/cost", worktree, head)
    (worktree / "secret.md").write_text("walled text\n", encoding="utf-8")
    from tests.unit.test_registers_spikes_ledger import entry_of
    from vsdd.state.store import write_via_tmp

    # no walled place mounted: no entry parsed on a plain call
    parsed = []
    real_parse = spikes_lib_parse_entry()

    def counting_parse(*args, **kwargs):
        parsed.append(args)
        return real_parse(*args, **kwargs)

    monkeypatch.setattr(spikes_lib_module(), "parse_entry", counting_parse)
    passes(root, payload_for(root, "Read", {"file_path": str(root / "src" / "lib.rs")}))
    assert parsed == [], parsed
    walled_dir = root / WALLED_REL
    walled_dir.mkdir(parents=True, exist_ok=True)
    entry = entry_of(root, id="SP-001", asker_type=PO,
                     read_deny=["holdout", "reviews", "runs", "outside"],
                     worktree=".claude/worktrees/kept-cost",
                     path=f"{WALL_DIR}/SP-001.md")
    write_via_tmp(root / entry["path"],
                  spikes_lib_render_entry(entry))
    # with a walled entry standing: once a call for the implementer, never
    # for the product-owner
    counted = []
    real_walled = spikes_lib_module().walled_worktrees

    def counting_walled(*args, **kwargs):
        counted.append(args)
        return real_walled(*args, **kwargs)

    monkeypatch.setattr(spikes_lib_module(), "walled_worktrees", counting_walled)
    passes(root, payload_for(root, "Read", {"file_path": str(root / "src" / "lib.rs")}))
    implementer_calls = len(counted)
    counted.clear()
    passes(root, payload_for(root, "Read", {"file_path": str(root / "src" / "lib.rs")},
                             agent_type=PO, agent_id="a-po"))
    assert implementer_calls == 1, implementer_calls
    assert counted == [], counted
    # one Bash call with three words is still one computation of the carrier:
    # the cached reading serves every target of the call
    counted.clear()
    passes(root, payload_for(
        root, "Bash", {"command": "cat src/lib.rs README.md src/lib.rs"}))
    assert len(counted) == 1, counted
    # `_on_disk_spelling` once for a root Grep with a glob
    counted_spelled = []
    from vsdd.rules import read_walls as rw

    real_spelled = rw._on_disk_spelling

    def counting_spelled(real):
        counted_spelled.append(real)
        return real_spelled(real)

    monkeypatch.setattr(rw, "_on_disk_spelling", counting_spelled)
    passes(root, payload_for(
        root, "Grep", {"pattern": "walled", "path": str(root), "glob": "*.md"}))
    assert len(counted_spelled) <= 1, counted_spelled
    # the block stands: the walled worktree is refused by its class
    block_tag(root, payload_for(
        root, "Read", {"file_path": str(worktree / "secret.md")}))


def spikes_lib_render_entry(entry):
    from vsdd.state import spikes as spikes_lib

    return spikes_lib.render_entry(entry).encode("utf-8")


def spikes_lib_module():
    from vsdd.state import spikes as spikes_lib

    return spikes_lib


def spikes_lib_parse_entry():
    return spikes_lib_module().parse_entry


def _exclude_both(root) -> None:
    """The exclude file hiding the state directory and the worktree home, so
    the ancestor allowance answers None and the readings of
    :func:`vsdd.rules.read_walls._state_relative` stand alone."""
    exclude = root / ".git" / "info" / "exclude"
    with exclude.open("w", encoding="utf-8") as handle:
        handle.write(".factory/\n.claude/worktrees/\n")


def _volume_folds(worktrees) -> bool:
    """Whether the file system folds case for the worktrees directory: the
    upper spelling names the same directory. The probe is guarded, so a
    case-sensitive file system — Linux, a case-sensitive APFS volume — where
    the upper spelling names nothing answers False instead of raising
    (finding widen-spike-walled-r4-C2-1)."""
    return os.path.isdir(str(worktrees).upper()) and os.path.samefile(
        str(worktrees), str(worktrees).upper())


def test_relative_readings_by_identity(tmp_path):
    """The r4 ruling, row (a): the break is carried by the direct call of
    `_state_relative` with the kept worktree at the end of the row — at the
    symlinked spelling of the worktree's home the current body answers the
    home's relative reading by identity, where the old body (realpath, then
    ``relative_to``) answered None. The hook-level Grep and Glob above are
    refused with read-walls/ancestor_search under both bodies — the Grep by
    the reading below the search root and the by-name readings, the Glob by
    its reach — so they pin that the refusal stands at hook level while the
    direct call carries the break. Break (a) is measurable only where the
    file system folds case: on a case-sensitive one the link's target is the
    exact spelling, so realpath gives it and the old body answers the same —
    there the row is skipped by name, after the direct calls, and the plain
    and symlinked rows and the direct call at the symlinked spelling still
    run."""
    root, worktree, _entry_id = walled_project(tmp_path)
    _exclude_both(root)
    worktrees = root / ".claude" / "worktrees"
    folded = _volume_folds(worktrees)
    link = root / ".claude" / "LNK"
    link.symlink_to(str(worktrees).upper() if folded else str(worktrees),
                    target_is_directory=True)
    greps = (
        ("the plain spelling", str(root), str(root)),
        ("the symlinked spelling", str(link), str(root)),
        ("the case-different working directory",
         str(root).upper() if folded else None, ".claude"),
    )
    for why, cwd_text, search_path in greps:
        if cwd_text is None:
            continue
        payload = payload_for(root, "Grep",
                              {"pattern": "finding", "path": search_path,
                               "glob": ".claude/**"})
        payload["cwd"] = cwd_text
        err = block_tag(root, payload, tag="read-walls/ancestor_search")
        assert f"walled spike {_entry_id}" in err or "worktree home" in err, (why, err)
        glob_payload = payload_for(root, "Glob",
                                   {"pattern": ".claude/**", "path": str(root)})
        glob_payload["cwd"] = cwd_text
        block_tag(root, glob_payload, tag="read-walls/ancestor_search")
    # the readings themselves: the direct call is where break (a) shows —
    # at the mangled spellings the current body answers the home's relative
    # reading by identity, where the old text-only body of `_state_relative`
    # answered None; the Grep and Glob above are refused under both bodies
    from vsdd.rules import read_walls as rw

    for why, cwd_text, expected in (
        ("the symlinked spelling", str(link), ("kept x é",)),
        ("the case-different working directory", str(root).upper() if folded else None,
         (".claude", "worktrees", "kept x é")),
    ):
        if cwd_text is None:
            continue
        relative = rw._state_relative(root, cwd_text, worktree)
        assert relative == expected, (why, relative)
    if not folded:
        pytest.skip("the file system does not fold case: break (a) shows "
                    "only at a case-variant spelling")


def test_volume_fold_probe_answers_false_without_the_upper_spelling(
    tmp_path, monkeypatch
):
    """The probe of :func:`test_relative_readings_by_identity` answers False,
    and does not raise, where the upper spelling of the worktrees directory
    names nothing — the case-sensitive file system (finding
    widen-spike-walled-r4-C2-1, its Linux crash): the platform's answers are
    made to read a case-sensitive volume, the upper spelling naming nothing
    and ``os.path.samefile`` refusing it. Break: the guard taken out of the
    probe, which then asks the platform for the upper spelling and raises
    where it names nothing."""
    worktrees = tmp_path / ".claude" / "worktrees"
    worktrees.mkdir(parents=True)
    real_isdir, real_samefile = os.path.isdir, os.path.samefile

    def case_sensitive_isdir(spelled):
        if spelled == str(worktrees).upper():
            return False  # the upper spelling names nothing
        return real_isdir(spelled)

    def case_sensitive_samefile(one, two):
        if two == str(worktrees).upper():
            raise FileNotFoundError(f"no such file or directory: {two!r}")
        return real_samefile(one, two)

    monkeypatch.setattr(os.path, "isdir", case_sensitive_isdir)
    monkeypatch.setattr(os.path, "samefile", case_sensitive_samefile)
    assert _volume_folds(worktrees) is False


def test_recursive_walk_reads_the_exclusion(tmp_path):
    """ORCH-36: the verdict of a recursive shell search from above a walled
    worktree's home does not depend on a line of ``.git/info/exclude`` that
    the walking program never reads. For a spike runner whose ledger entry
    denies a product class, `grep -r`, `find`, `du`, `tree` and `ls -R` are
    refused with the line standing and with it missing, and `rg` — which
    reads the exclusion — is allowed with the line standing and refused
    without it; the rg allowance itself holds only without `--unrestricted`,
    a word of the `--no-ignore` family, a short cluster holding `u`, or a
    whitelist glob (`-g`, `--glob`, `--iglob` in word, attached and
    short-cluster forms, the ignoring `!` glob beside them), each of which
    prints the walled file
    and is refused with the line standing; the implementer, whose row denies
    no product class, passes both ways. Measured through the real hook
    entry. Breaks: the allowance applied to `grep -r` again, and the refused
    rows exit 0; the u-cluster branch, the `--no-ignore` branch, the
    short-cluster reading of `g` or the glob
    branch out of `_walk_reads_excludes`, and the rg rows exit 0."""
    from tests.unit.test_registers_spikes_ledger import entry_of
    from vsdd.state import spikes as spikes_lib
    from vsdd.state.store import write_via_tmp

    root = sup.make_project(tmp_path / "proj")
    head = git(root, "rev-parse", "develop").strip()
    worktree = root / ".claude" / "worktrees" / "kept-walker"
    git(root, "worktree", "add", "-q", "-b", "kept/walker", worktree, head)
    (worktree / "secret.md").write_text("walled text\n", encoding="utf-8")
    own = root / ".worktrees" / "spike-second"
    git(root, "worktree", "add", "-q", "-b", "spike/second", own, head)
    (root / WALLED_REL).mkdir(parents=True, exist_ok=True)
    # the firing runner's own entry (SP-002, its walls join the row) and the
    # walled worktree of another spike's runner (SP-001): a runner's own
    # kept worktree is its own, never walled to it
    first = entry_of(root, id="SP-001", asker_type=PO,
                     read_deny=["holdout", "reviews", "runs", "outside"],
                     agent="a-owner",
                     worktree=".claude/worktrees/kept-walker",
                     path=f"{WALL_DIR}/SP-001.md")
    write_via_tmp(root / first["path"],
                  spikes_lib.render_entry(first).encode("utf-8"))
    entry = entry_of(root, id="SP-002", asker_type=PO,
                     read_deny=["holdout", "reviews", "runs", "outside", "source"],
                     agent="a-walker", name="second",
                     worktree=".worktrees/spike-second",
                     path=f"{WALL_DIR}/SP-002.md")
    write_via_tmp(root / entry["path"],
                  spikes_lib.render_entry(entry).encode("utf-8"))
    info = root / ".git" / "info"
    info.mkdir(parents=True, exist_ok=True)
    exclude = info / "exclude"

    def runner(command):
        return payload_for(root, "Bash", {"command": command},
                           agent_type=RUNNER, agent_id="a-walker")

    def state(command):
        return payload_for(root, "Bash", {"command": command}, agent_type=IMPL)

    for line_standing in (True, False):
        with exclude.open("w", encoding="utf-8") as handle:
            handle.write(".factory/\n" + (".claude/worktrees/\n" if line_standing else ""))
        for why, command in (
            ("grep -r", "grep -rn attacker .claude"),
            ("find", "find .claude -name '*.md'"),
            ("du", "du .claude"),
            ("tree", "tree .claude"),
            ("ls -R", "ls -R .claude"),
        ):
            err = block_tag(
                root, runner(command), tag="read-walls/ancestor_search")
            assert "worktree home" in err, (line_standing, why, err)
        # ORCH-36, the allowance narrowed: rg reads the exclusion only
        # without --unrestricted, a word of the --no-ignore family, or a
        # short cluster holding u — each of these prints the walled file
        # whatever the line says, so each is refused with the line standing
        for why, command in (
            ("rg -u", "rg -u attacker .claude"),
            ("rg -uu", "rg -uu attacker .claude"),
            ("rg --unrestricted", "rg --unrestricted attacker .claude"),
            ("rg --no-ignore", "rg --no-ignore attacker .claude"),
            ("rg --no-ignore-vcs", "rg --no-ignore-vcs attacker .claude"),
            ("rg --no-ignore-exclude", "rg --no-ignore-exclude attacker .claude"),
            ("rg --no-ignore-parent", "rg --no-ignore-parent attacker .claude"),
            # ORCH-36, the whitelist glob: a glob of rg's own overrides the
            # ignore files the way --unrestricted does, in word, attached
            # and space forms, and in the short clusters a value-taking g
            # ends, its value the rest of the cluster or the next word
            ("rg -g", "rg -g '*e*' attacker .claude"),
            ("rg --glob=", "rg --glob='*e*' attacker .claude"),
            ("rg -gattached", "rg -g'*e*' attacker .claude"),
            ("rg --iglob", "rg --iglob '*E*' attacker .claude"),
            ("rg -ig cluster", "rg -ig '*e*' attacker .claude"),
            ("rg -nig cluster", "rg -nig '*e*' attacker .claude"),
            ("rg -ng attached cluster", "rg -ng'*e*' attacker .claude"),
        ):
            err = block_tag(
                root, runner(command), tag="read-walls/ancestor_search")
            assert "does not read the exclusion" in err, (line_standing, why, err)
        if line_standing:
            passes(root, runner("rg attacker .claude"))
            # the ignoring glob excludes; it overrides no ignore file
            passes(root, runner("rg --glob '!*.md' attacker .claude"))
            passes(root, runner("rg -ig '!*.md' attacker .claude"))
        else:
            block_tag(root, runner("rg attacker .claude"),
                      tag="read-walls/ancestor_search")
        # the implementer's row denies no product class: its recursive
        # searches from above the home pass whatever the line says
        passes(root, state("grep -rn attacker .claude"))
        passes(root, state("rg attacker .claude"))


def test_rg_value_short_clusters(tmp_path):
    """fix-walls-rule-r2-C2-4: the short flags of ripgrep that take a value
    (`d`, --max-depth, and `j`, --threads, among them; no `R`) decide what a
    short cluster holds — `rg -d1` and `rg -j2` are credited with the
    exclusion as they stand, `rg -jg '*e*'` is credited (`j` takes `g` as its
    value, so the cluster holds no whitelist glob), and `rg -Rg '*e*'` is not
    (`R` stands alone, so `g` takes `*e*`), read directly off the segment the
    parse gives the command. Break: the constant back as the second round had
    it, and the credited rows lose the credit while the refused row gains it."""
    from vsdd.hooks import shell
    from vsdd.rules.read_walls import _walk_reads_excludes

    for command, credited in (
        ("rg -d1 attacker .claude", True),
        ("rg -j2 attacker .claude", True),
        ("rg -jg '*e*' attacker .claude", True),
        ("rg -Rg '*e*' attacker .claude", False),
    ):
        parsed = shell.parse(command, str(tmp_path))
        assert len(parsed.segments) == 1, command
        assert _walk_reads_excludes(parsed.segments[0]) is credited, command


def test_stream_read_of_walled_redirect(tmp_path):
    """The r4 ruling, row (b): a Bash command by a caller denied holdout that
    spells a stream name and opens a file of the kept worktree through a
    redirect is refused with the walled text of `_class_block` — the stream
    rule reads every redirect of the whole command before the segments — and
    the same command with the redirect to a file outside every denied class
    passes."""
    root, worktree, _entry_id = walled_project(tmp_path)
    stream_arg = "echo /dev/stdin"
    err = block_tag(root, payload_for(
        root, "Bash",
        {"command": f"{stream_arg} > {sup.quoted(worktree / 'out.md')}"})
    )
    assert "read as the holdout class" in err, err
    passes(root, payload_for(
        root, "Bash",
        {"command": f"{stream_arg} > {sup.quoted(root / 'src' / 'lib.rs')}"}))


def test_mention_beside_permitted_redirect(tmp_path):
    """The r4 ruling, row (c): a mention of the kept worktree's path in a
    segment of a command that also holds a stream redirect to a permitted file
    is refused by the mention — the worktree's path is judged where the token
    reader sees a code string and no path."""
    root, worktree, _entry_id = walled_project(tmp_path)
    command = (f"printf %s /dev/stdin > {sup.quoted(root / 'out.md')}; "
               f"python3 -c 'open(\"{worktree}\")'")
    err = block_tag(root, payload_for(root, "Bash", {"command": command}))
    assert "read as the holdout class" in err, err
    passes(root, payload_for(root, "Bash", {"command": f"printf %s /dev/stdin > {sup.quoted(root / 'out.md')}"}))
