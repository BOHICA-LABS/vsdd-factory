"""The corpus with a walled worktree on disk (plan widen/wave-3/spike-walled
7, ``c``): no entry of ``cases/ordinary-commands.toml`` is a block of the
bound, for any caller, and every entry answers at the project root as it
answers once the entry stands at the public place. The unit adds no entry."""

from __future__ import annotations

import re
import subprocess

from tests.hooks import test_spike_bounds_support as sup
from tests.unit.test_spike_walled_support import WALLED_REL
from tests.unit.test_registers_spikes_support import promised_registry  # noqa: F401
from vsdd.hooks import registry

CALLERS = ("main", "vsdd-factory:implementer")
ROWS = (sup.ROW, next(entry for entry in registry.RULES if entry.id == "read-walls"))


def git(root, *args):
    made = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    assert made.returncode == 0, (args, made.stderr)
    return made.stdout


def code_of(err):
    found = re.search(r"\[([a-z-]+/[a-z_]+)", err)
    return found.group(1) if found else ""


def test_walled_present(tmp_path):
    """With a walled worktree on disk and its entry in the ledger, no corpus
    command is a block — as its own caller, as main and as an implementer —
    and every entry at the root answers as it answers with the entry at the
    public place. Break: the second grammar matching ``.claude`` alone."""
    from tests.unit.test_registers_spikes_ledger import entry_of
    from vsdd.state.store import write_via_tmp

    root = sup.make_project(tmp_path / "proj")
    head = git(root, "rev-parse", "develop").strip()
    worktree = root / ".claude" / "worktrees" / "kept-corpus"
    git(root, "worktree", "add", "-q", "-b", "kept/corpus", worktree, head)
    (worktree / "notes.md").write_text("walled text\n", encoding="utf-8")
    entry = entry_of(root, id="SP-001", asker_type="vsdd-factory:product-owner",
                     read_deny=["holdout", "reviews", "runs", "outside"],
                     worktree=".claude/worktrees/kept-corpus",
                     path=f"{WALLED_REL}/SP-001.md")
    from vsdd.state import spikes as spikes_lib

    (root / WALLED_REL).mkdir(parents=True, exist_ok=True)
    write_via_tmp(root / entry["path"],
                  spikes_lib.render_entry(entry).encode("utf-8"))

    from tests.hooks.test_ordinary_commands import corpus

    def run():
        out = {}
        for entry_row in corpus(tmp="/tmp"):
            command = entry_row["command"].replace("{root}", sup.quoted(root))
            callers = (*CALLERS, entry_row["caller"] or "main")
            for caller in callers:
                key = (entry_row["name"], caller)
                if key in out:
                    continue
                value = sup.payload(root, "Bash", {"command": command},
                                    agent_id=f"a-{caller.replace(':', '-')}",
                                    agent_type=caller)
                code, _out, err = sup.fire(root, value, entries=ROWS)
                out[key] = (code, code_of(err))
                text = err + entry_row["name"]
                assert "spike-bounds/walled_worktree" not in text, (key, err)
                assert "spike-bounds/ledger_unreadable" not in text, (key, err)
        return out

    walled = run()
    # while the entry is walled: the bound's second grammar reads a raw
    # command's own text by the worktree's own path, so the implementer's
    # direct ls of .claude is no block (the recorded remainder of
    # widen-spike-walled-r3-C1-1; the break "the prefix cut to .claude"
    # makes this row a block)
    value = sup.payload(root, "Bash", {"command": f"ls {sup.quoted(root / '.claude')}"},
                        agent_id="a-impl", agent_type="vsdd-factory:implementer")
    code_w, _out, err = sup.fire(root, value, entries=ROWS)
    assert code_w == 0, err
    assert "spike-bounds/walled_worktree" not in err, err
    assert "read-walls/" not in err, err
    # the public twin: the entry moved to the public place — every corpus
    # command at the root answers the same
    from tests.unit.test_registers_spikes_support import write_entry

    full = spikes_lib._read_entry(root, "SP-001")
    write_entry(root, dict(full, path=".factory/spikes/SP-001.md"))
    (root / WALLED_REL / "SP-001.md").unlink()
    twin = run()
    differ = {key: (walled[key], twin[key]) for key in walled if walled[key] != twin[key]}
    assert not differ, dict(list(differ.items())[:12])
    # the bound's second grammar reads a raw command's own text: a legitimate
    # call naming .claude, not the walled worktree, is no block either (the
    # break "G2 matches .claude alone" fails here)
    value = sup.payload(root, "Bash", {"command": f"ls {sup.quoted(root / '.claude')}"},
                        agent_id="a-impl", agent_type="vsdd-factory:implementer")
    code2, _out, err = sup.fire(root, value, entries=ROWS)
    text = err + "direct .claude call"
    assert "spike-bounds/walled_worktree" not in text, err
    assert "spike-bounds/ledger_unreadable" not in text, err
    assert code2 == 0, (code2, err)
    _ = worktree
