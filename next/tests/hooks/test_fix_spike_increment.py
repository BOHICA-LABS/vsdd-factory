"""Way A of ORCH-87: a named entry is recorded only when this agent's
``sessions`` line is one ``vsdd spike record --increment`` wrote — the line
carries a mark. Every refusal and every pass here goes through the real
hook; every ledger mutation through the real ``vsdd spike`` command. The
base measurement (2026-12-04, tree 5ba7c98a): a-one opened the named entry,
a-two ran the same open and was attached, and a-two's result call passed
(exit 0, stderr empty, no ``finish_unrecorded``) with no increment
recorded."""

from __future__ import annotations

import json
from pathlib import Path

from tests.hooks import test_spike_bounds_rule as ru
from tests.hooks import test_spike_bounds_support as sup
from tests.unit import test_registers_spikes_support as rs_sup


def result(root, agent_id="a-runner"):
    return sup.payload(
        root, "StructuredOutput", {"summary": "the spike is done"}, agent_id=agent_id
    )


def stop(root, agent_id="a-runner"):
    value = sup.payload(
        root, "SubagentStop", {}, agent_id=agent_id, event="SubagentStop"
    )
    return value


def open_named(root, run_id, name, agent_id, *, expect="opened"):
    """One ``spike open --name`` through the real command, marker env set."""
    env = rs_sup.marker_for(root, agent_id=agent_id, cwd=root)
    code, reply = rs_sup.spike(
        root, "spike", "open", "--name", name, "--run", run_id, "--json", environ=env
    )
    assert code == 0 and reply["state"] == expect, (code, reply)
    return reply["entry"]


def named_entry_root(tmp_path):
    """One project whose named entry ``spike-x`` a-one has opened."""
    import subprocess

    root = sup.make_project(tmp_path)
    run_id = rs_sup.open_run(root, request="Named spike")["id"]
    made = subprocess.run(
        ["git", "-C", str(root), "worktree", "add", "-q", "-b", "spike/spike-x",
         ".worktrees/spike-spike-x", "HEAD"],
        capture_output=True, text=True,
    )
    assert made.returncode == 0, made.stderr
    entry = open_named(root, run_id, "spike-x", "a-one")
    return root, run_id, entry


def record_increment(root, entry_id, agent_id, answer="one increment done"):
    """One ``spike record --increment`` through the real command."""
    finding = {"ledger_id": entry_id, "answer": answer}
    path = root / "increment.json"
    path.write_text(json.dumps(finding), encoding="utf-8")
    env = rs_sup.marker_for(root, agent_id=agent_id, cwd=root)
    code, reply = rs_sup.spike(
        root, "spike", "record", "--increment", "--id", entry_id,
        "--json-file", str(path), "--json", environ=env,
    )
    assert code == 0, reply
    return reply


def clear_finish_note(root, agent_id):
    """Take the one refusal's note back, so a later call is measured again."""
    from vsdd.hooks import admissions

    path = admissions.session_path(root, sup.SESSION)
    record = json.loads(path.read_text(encoding="utf-8"))
    record["runners"][agent_id]["finish_refused"] = False
    path.write_text(json.dumps(record), encoding="utf-8")


def ledger_text(root, entry_id) -> str:
    return (root / ".factory" / "spikes" / f"{entry_id}.md").read_text(encoding="utf-8")


# --- the refusal, and the pass ----------------------------------------------------


def test_attached_runner_first_finish_refused(tmp_path):
    """A runner attached by the open is refused ``finish_unrecorded``: its
    attach line is no increment, and the remedy names ``--increment``."""
    root, _run_id, _entry = named_entry_root(tmp_path)
    open_named(root, _run_id, "spike-x", "a-two", expect="attached")
    err = ru.blocked(root, result(root, "a-two"), "finish_unrecorded")
    assert "--increment" in err, err


def test_opener_first_finish_refused(tmp_path):
    """The opener's own first finish is refused the same way."""
    root, _run_id, _entry = named_entry_root(tmp_path)
    err = ru.blocked(root, result(root, "a-one"), "finish_unrecorded")
    assert "--increment" in err, err


def test_increment_then_finish_passes(tmp_path):
    """After ``spike record --increment`` the result call passes, and the
    stop passes in its place too."""
    root, _run_id, entry = named_entry_root(tmp_path)
    record_increment(root, entry["id"], "a-one")
    code, _out, err = sup.fire(root, result(root, "a-one"))
    assert code == 0, err
    code, _out, err = sup.fire(root, stop(root, "a-one"))
    assert code == 0, err


def test_reattach_after_own_increment_refused(tmp_path):
    """The same agent's open again takes its own mark away (the attach
    replaces the line): refused until a new increment is recorded."""
    root, run_id, entry = named_entry_root(tmp_path)
    record_increment(root, entry["id"], "a-one")
    open_named(root, run_id, "spike-x", "a-one", expect="attached")
    err = ru.blocked(root, result(root, "a-one"), "finish_unrecorded")
    assert "--increment" in err, err
    # the mark, not the one refusal's note, decides: measured again, still
    # refused; after the new increment, the same call passes
    clear_finish_note(root, "a-one")
    err = ru.blocked(root, result(root, "a-one"), "finish_unrecorded")
    assert "--increment" in err, err
    record_increment(root, entry["id"], "a-one", answer="the next increment")
    # the second refusal wrote the note again before the new increment: it
    # is cleared, so this pass is earned by the mark, not by the
    # once-refusal rule
    clear_finish_note(root, "a-one")
    code, _out, err = sup.fire(root, result(root, "a-one"))
    assert code == 0, err


def test_other_agents_increment_does_not_pass(tmp_path):
    """Another agent's increment is the other agent's: this runner's finish
    stays refused until this runner records one."""
    root, _run_id, entry = named_entry_root(tmp_path)
    open_named(root, _run_id, "spike-x", "a-two", expect="attached")
    record_increment(root, entry["id"], "a-one")
    err = ru.blocked(root, result(root, "a-two"), "finish_unrecorded")
    assert "--increment" in err, err
    record_increment(root, entry["id"], "a-two", answer="a-two's increment")
    clear_finish_note(root, "a-two")
    code, _out, err = sup.fire(root, result(root, "a-two"))
    assert code == 0, err


def test_fourth_field_is_the_mark_only_when_it_names_one(tmp_path):
    """One grammar serves writing and reading: a line is marked only when it
    splits into exactly four fields and the fourth is the word
    ``increment`` — any other fourth word belongs to the agent, which the
    base read as the rest of the line, three keys, no mark."""
    from vsdd.state import spikes as spikes_lib

    root, run_id, entry = named_entry_root(tmp_path)
    path = root / ".factory" / "spikes" / f"{entry['id']}.md"

    entry["sessions"] = [
        {"at": "2026-11-01T00:00:00Z", "run": run_id, "agent": "a-one x"}
    ]
    rs_sup.write_entry(root, entry)
    assert f"- 2026-11-01T00:00:00Z {run_id} a-one x\n" in ledger_text(root, entry["id"])
    reread = spikes_lib.parse_entry(path.read_text(encoding="utf-8"), path)
    assert [set(s) for s in reread["sessions"]] == [{"at", "run", "agent"}]
    assert reread["sessions"][0]["agent"] == "a-one x"
    # a-one's line carries no mark it never wrote: the finish is refused
    err = ru.blocked(root, result(root, "a-one"), "finish_unrecorded")
    assert "--increment" in err, err

    entry["sessions"] = [
        {"at": "2026-11-02T00:00:00Z", "run": run_id, "agent": "a-one other"}
    ]
    rs_sup.write_entry(root, entry)
    reread = spikes_lib.parse_entry(path.read_text(encoding="utf-8"), path)
    assert [set(s) for s in reread["sessions"]] == [{"at", "run", "agent"}]
    assert reread["sessions"][0]["agent"] == "a-one other"


def test_old_three_field_line_is_no_increment(tmp_path):
    """A line of three keys, as every ledger written before the mark holds,
    is not an increment: the finish is refused."""
    from vsdd.state import spikes as spikes_lib

    root, run_id, entry = named_entry_root(tmp_path)
    entry["sessions"] = [{"at": "2026-11-01T00:00:00Z", "run": run_id, "agent": "a-one"}]
    rs_sup.write_entry(root, entry)
    text = ledger_text(root, entry["id"])
    assert f"- 2026-11-01T00:00:00Z {run_id} a-one\n" in text
    reread = spikes_lib.parse_entry(
        text, root / ".factory" / "spikes" / f"{entry['id']}.md"
    )
    assert [set(s) for s in reread["sessions"]] == [{"at", "run", "agent"}]
    err = ru.blocked(root, result(root, "a-one"), "finish_unrecorded")
    assert "--increment" in err, err


# --- the ledger's grammar ---------------------------------------------------------


def test_round_trip_keeps_the_mark(tmp_path):
    """Render then parse keeps a marked line marked and an unmarked line at
    exactly three keys; the last ten lines are kept as today, the mark
    riding along."""
    from vsdd.state import spikes as spikes_lib

    root, run_id, entry = named_entry_root(tmp_path)
    plain = {"at": "2026-11-01T00:00:00Z", "run": run_id, "agent": "a-two"}
    marked = {"at": "2026-11-02T00:00:00Z", "run": run_id, "agent": "a-one",
              "increment": True}
    entry["sessions"] = [plain, marked]
    rs_sup.write_entry(root, entry)
    text = ledger_text(root, entry["id"])
    assert f"- 2026-11-01T00:00:00Z {run_id} a-two\n" in text
    assert f"- 2026-11-02T00:00:00Z {run_id} a-one increment\n" in text
    path = root / ".factory" / "spikes" / f"{entry['id']}.md"
    reread = spikes_lib.parse_entry(path.read_text(encoding="utf-8"), path)
    by_agent = {s["agent"]: s for s in reread["sessions"]}
    assert set(by_agent["a-two"]) == {"at", "run", "agent"}
    assert by_agent["a-one"]["increment"] is True
    # eleven sessions: the oldest falls off, the marked one among the last
    # ten stays marked; a twelfth pushes the next one, still not the mark
    entry["sessions"] = [
        {"at": f"2026-11-{day:02d}T00:00:00Z", "run": run_id, "agent": f"a-{day:02d}"}
        for day in range(1, 12)
    ]
    entry["sessions"][-1]["increment"] = True
    rs_sup.write_entry(root, entry)
    reread = spikes_lib.parse_entry(ledger_text(root, entry["id"]), path)
    assert [s["agent"] for s in reread["sessions"]] == [
        f"a-{day:02d}" for day in range(2, 12)
    ]
    assert reread["sessions"][-1]["increment"] is True
    entry["sessions"].append(
        {"at": "2026-11-12T00:00:00Z", "run": run_id, "agent": "a-12"}
    )
    rs_sup.write_entry(root, entry)
    reread = spikes_lib.parse_entry(ledger_text(root, entry["id"]), path)
    assert [s["agent"] for s in reread["sessions"]] == [
        f"a-{day:02d}" for day in range(3, 13)
    ]
    marked_kept = [s for s in reread["sessions"] if s["agent"] == "a-11"]
    assert len(marked_kept) == 1 and marked_kept[0]["increment"] is True


# --- the table of breaks ----------------------------------------------------------


def test_each_break_row_names_its_hunk_once():
    """Every row's ``old`` stands exactly once in the file it breaks."""
    repo_root = Path(__file__).resolve().parents[3]
    table = json.loads(
        (Path(__file__).parent / "fix_spike_increment_breaks.json").read_text(
            encoding="utf-8"
        )
    )
    assert isinstance(table, list) and table
    for row in table:
        text = (repo_root / row["file"]).read_text(encoding="utf-8")
        assert text.count(row["old"]) == 1, row["id"]
