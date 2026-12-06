"""The close-out round co-final-product-37's own tests.

One entry, with the test that fails without its fix:

fix-spike-increment-C1-4  ``admissions.runner_entry`` finds a named open
                          entry for the calling agent even when the entry's
                          ``agent`` is another runner — by this agent's own
                          ``sessions`` line on it, the identity the tool's
                          ``_owns`` reads, whatever the call's ``cwd``. A
                          named runner whose attach was superseded (another
                          agent attached after it, so decision D10 moved
                          ``agent``) keeps its line, and
                          rules/spike-bounds.md gives its finish the same
                          measure: a first finish refused
                          ``finish_unrecorded`` until an increment is
                          recorded, and a ``spike record --increment``
                          admitted.

co-final-product-37-C1-1  the bound "nothing that was refused passes": a
                          runner the ledger holds no session line for is
                          refused still, from the named worktree too, where
                          ``spike_entry``'s worktree fallback alone would
                          hand it another runner's entry.

co-final-product-37-C2-1  the same bound for a closed entry: a superseded
                          runner's line on a recorded entry gives it
                          nothing (``open_only``).

co-final-product-37-C2-2  its part (2) alone: a runner superseded on two
                          open named entries is measured on the newest.

co-final-product-37-C2-3  the runner without a line is played at the
                          isolation cwd too.

Every refusal and pass here goes through the real hook with the full
registry; the ledger mutations through the real ``vsdd spike`` command (the
helpers' own way). The measured calls carry the project root — the payload's
default — and a cwd outside the named worktree that stands for the shipped
step's isolation worktree: the named spike's step is dispatched with
``isolation: 'worktree'`` (workflows/spike.js) and a subagent's cwd resets
every call, so no check may lean on the call's cwd — spike-bounds.md, "Every
check matches the runner by agent_id, never by worktree." Base measurement
(2026-12-06, tree f0009f0e, through the real hook and the real command):
after a-one opens, a-two attaches and a-one attaches again, a-two's result
call passed (exit 0, no ``finish_unrecorded``) and a-two's guarded ``vsdd
spike record --increment`` was blocked ``spike-bounds/no_open_entry``.
"""

from __future__ import annotations

import json
import subprocess

from tests.hooks import test_spike_bounds_rule as ru
from tests.hooks import test_spike_bounds_support as sup
from tests.hooks.test_fix_spike_increment import (
    clear_finish_note,
    named_entry_root,
    open_named,
    record_increment,
)
from tests.unit import test_registers_spikes_support as rs_sup

#: The named spike's worktree — one cwd a measured call may carry; the
#: checks may not lean on it (see the module docstring).
WORKTREE = ".worktrees/spike-spike-x"

#: A cwd outside the named worktree that stands for the shipped step's
#: isolation worktree (workflows/spike.js dispatches the named spike's step
#: with ``isolation: 'worktree'``; a subagent's cwd resets every call).
ISOLATION = ".claude/worktrees/agent-a-two"


def measured_call(root, agent_id, *, tool="StructuredOutput", tool_input=None,
                  cwd=None):
    """One measured call of the runner. The payload's ``cwd`` stays the
    support's default — the project root — unless the caller names another
    directory: the payload's cwd is what the call carries, never assumed."""
    if tool_input is None:
        tool_input = {"summary": "the spike is done"}
    value = sup.payload(root, tool, tool_input, agent_id=agent_id)
    if cwd is not None:
        value["cwd"] = str(cwd)
    return value


def cwd_legs(tmp_path):
    """One project per measured cwd — the play's record marks the one
    refusal's note and a-two's increment, so no leg may share a project —
    yielding ``(root, entry, cwd)``: the project root first, then a
    directory outside the named worktree standing for the step's isolation
    worktree."""
    root, _run_id, entry = superseded_pair(tmp_path / "root")
    yield root, entry, None
    root, _run_id, entry = superseded_pair(tmp_path / "isolation")
    isolation = root / ISOLATION
    isolation.mkdir(parents=True, exist_ok=True)
    yield root, entry, isolation


def superseded_pair(tmp_path):
    """a-one opens the named spike, a-two attaches, a-one attaches again:
    a-two's attach is superseded and the entry's ``agent`` is a-one."""
    root, run_id, entry = named_entry_root(tmp_path)
    open_named(root, run_id, "spike-x", "a-two", expect="attached")
    open_named(root, run_id, "spike-x", "a-one", expect="attached")
    return root, run_id, entry


def test_superseded_runners_finish_is_refused_and_its_increment_admitted(tmp_path):
    """The superseded runner is measured whatever the call's cwd: its first
    finish is refused ``finish_unrecorded`` (the base passed it as
    ``no_entry``), its guarded ``vsdd spike record --increment`` is admitted
    (the base blocked it ``no_open_entry``), and the recorded increment makes
    its finish pass."""
    for root, entry, cwd in cwd_legs(tmp_path):
        err = ru.blocked(root, measured_call(root, "a-two", cwd=cwd),
                         "finish_unrecorded")
        assert "--increment" in err, err
        record_command = {
            "command": f"vsdd spike record --increment --id {entry['id']}"
                       " --json-file inc.json"
        }
        code, _out, err = sup.fire(
            root,
            measured_call(root, "a-two", tool="Bash",
                          tool_input=record_command, cwd=cwd),
        )
        assert code == 0, err
        record_increment(root, entry["id"], "a-two")
        code, _out, err = sup.fire(root, measured_call(root, "a-two", cwd=cwd))
        assert code == 0, err


def test_a_runners_calls_without_a_session_line_stay_refused(tmp_path):
    """The bound of the round: nothing that was refused passes. a-three is a
    spike runner that never opened and holds no session line on any entry;
    its guarded ``ls`` and its guarded ``vsdd spike record --increment`` are
    refused ``no_open_entry`` from the named worktree — where
    ``spike_entry``'s worktree fallback alone would hand it another runner's
    entry — from the project root and from the isolation cwd
    (co-final-product-37-C2-3)."""
    root, run_id, _entry = named_entry_root(tmp_path)
    open_named(root, run_id, "spike-x", "a-two", expect="attached")
    isolation = root / ISOLATION
    isolation.mkdir(parents=True, exist_ok=True)
    for cwd in (root / WORKTREE, root, isolation):
        ls_call = measured_call(root, "a-three", tool="Bash",
                                tool_input={"command": "ls"}, cwd=cwd)
        ru.blocked(root, ls_call, "no_open_entry")
        record_command = {
            "command": "vsdd spike record --increment "
                       "--id unknown --json-file inc.json"
        }
        record_call = measured_call(root, "a-three", tool="Bash",
                                    tool_input=record_command, cwd=cwd)
        ru.blocked(root, record_call, "no_open_entry")


def test_a_superseded_runner_of_a_closed_entry_stays_refused(tmp_path):
    """The bound holds for a closed entry (co-final-product-37-C2-1): once
    the named entry is closed through the real command, the superseded
    runner's session line stands on a recorded entry and gives it nothing —
    its guarded ``ls`` and its guarded ``vsdd spike record --increment`` are
    refused ``no_open_entry`` as on the base, from the project root and from
    the isolation cwd."""
    root, _run_id, entry = superseded_pair(tmp_path)
    record_increment(root, entry["id"], "a-one")
    final = rs_sup.finding("The mission", verdict="answered",
                           answer="the mission is met")
    path = root.parent / "close-spike-x.json"
    path.write_text(json.dumps(final), encoding="utf-8")
    code, reply = rs_sup.spike(
        root, "spike", "close", "--name", "spike-x", "--json-file", str(path),
        "--json", environ=rs_sup.marker_for(root, agent_id="a-one", cwd=root),
    )
    assert code == 0 and reply["state"] == "closed", (code, reply)
    isolation = root / ISOLATION
    isolation.mkdir(parents=True, exist_ok=True)
    record_command = {
        "command": f"vsdd spike record --increment --id {entry['id']}"
                   " --json-file inc.json"
    }
    for cwd in (root, isolation):
        ls_call = measured_call(root, "a-two", tool="Bash",
                                tool_input={"command": "ls"}, cwd=cwd)
        ru.blocked(root, ls_call, "no_open_entry")
        record_call = measured_call(root, "a-two", tool="Bash",
                                    tool_input=record_command, cwd=cwd)
        ru.blocked(root, record_call, "no_open_entry")


def test_a_runner_superseded_on_two_entries_is_measured_on_the_newest(tmp_path):
    """'The newest such entry' (co-final-product-37-C2-2, its part (2)):
    a-two attached to two open named spikes and a-one attached to each after
    it, so a-two is the agent of neither and holds a line on both; its first
    finish is refused ``finish_unrecorded`` and the refusal names the newer
    entry."""
    root, run_id, older = named_entry_root(tmp_path)
    made = subprocess.run(
        ["git", "-C", str(root), "worktree", "add", "-q", "-b", "spike/spike-y",
         ".worktrees/spike-spike-y", "HEAD"],
        capture_output=True, text=True,
    )
    assert made.returncode == 0, made.stderr
    newer = open_named(root, run_id, "spike-y", "a-one")
    assert older["id"] != newer["id"], (older, newer)
    for name in ("spike-x", "spike-y"):
        open_named(root, run_id, name, "a-two", expect="attached")
        open_named(root, run_id, name, "a-one", expect="attached")
    err = ru.blocked(root, measured_call(root, "a-two"), "finish_unrecorded")
    assert f"--id {newer['id']} " in err, err
    assert f"--id {older['id']} " not in err, err


def test_a_twos_increment_records_no_line_for_the_entrys_agent(tmp_path):
    """The entry's own agent keeps the base's answer, whatever a session line
    of another runner stands on the entry: a-one's finish is refused while
    a-one's own line carries no mark — a-two's increment is not a-one's — and
    once the one refusal's note is taken back, a-one is measured again and
    refused still."""
    root, _run_id, entry = superseded_pair(tmp_path)
    err = ru.blocked(root, measured_call(root, "a-one"), "finish_unrecorded")
    assert "--increment" in err, err
    record_increment(root, entry["id"], "a-two")
    clear_finish_note(root, "a-one")
    err = ru.blocked(root, measured_call(root, "a-one"), "finish_unrecorded")
    assert "--increment" in err, err
