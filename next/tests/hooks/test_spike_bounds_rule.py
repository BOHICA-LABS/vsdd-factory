"""The rule through the hook runner (plan spike-bounds 7, ``ru``): every cell
of 5.2 and path of 3.1 by tag and exit, the dispatches, the faults of 5.1,
the S1 differential, the remedies, the events and the ties. Every call runs
with ``entries=`` naming this unit's row; a block is asserted by its tag."""

from __future__ import annotations

import json
import pytest

from tests.hooks import test_spike_bounds_support as sup
from vsdd.rules.spike_bounds import (
    EVENT_SPIKE_START,
    EVENT_SPIKE_STOP_UNRECORDED,
    EVENT_SPIKE_TIMEOUT,
)
from tests.unit.test_registers_spikes_support import promised_registry  # noqa: F401
from tests.unit import test_registers_spikes_support as rs_sup
from vsdd.hooks import admissions
from vsdd.state.store import StoreBusy, StoreCorrupt, StoreRefused

OPENING = "vsdd spike open --run r-1 --step story/S-9.01/implement.1 --ref integration --json"


def allowed(root, value, **kw):
    code, out, err = sup.fire(root, value, **kw)
    assert code == 0, err
    return out


def blocked(root, value, tag, **kw):
    code, out, err = sup.fire(root, value, **kw)
    assert code == 10, err
    assert f"spike-bounds/{tag}" in err, err
    return err


def seed_first_sight(root, *, agent_id="a-runner", when="2026-11-01T00:00:00.000Z"):
    """A first sight backdated into the past: the runner's next call is past
    any time box the ledger's minutes can name."""
    path = admissions.session_path(root, sup.SESSION)
    if path.is_file():
        record = json.loads(path.read_text(encoding="utf-8"))
        record["runners"][agent_id]["first_seen"] = when
        path.write_text(json.dumps(record), encoding="utf-8")
        return
    admissions.note_runner(root, session_id=sup.SESSION, agent_id=agent_id, now=when)


def open_entry(root, *, agent_id="a-runner", question="Does the fold hold?") -> dict:
    """A real ledger entry for the runner, through the real ``spike open``."""
    run_id, key = rs_sup.prepare(root, question)
    env = rs_sup.marker_for(root, agent_id=agent_id, cwd=root)
    code, reply = rs_sup.spike(
        root, "spike", "open", "--run", run_id, "--step", key, "--json", environ=env
    )
    assert code == 0 and reply["state"] == "opened", reply
    return reply["entry"]


# --- the table (5.2) ----------------------------------------------------------


def table_case(root, kind, **fields):
    """One call of each kind, the call a runner of the state makes."""
    if kind == "open":
        value = ("Bash", {"command": OPENING})
    elif kind == "close":
        value = ("Bash", {"command": "vsdd spike close --name x --json"})
    elif kind == "record":
        value = ("Bash", {"command": "vsdd spike record --id SP-001 --json-file /tmp/f.json"})
    elif kind == "tmp_write":
        value = ("Write", {"file_path": "/tmp/vsdd-spike-q.json"})
    elif kind == "method_read":
        value = ("Read", {"file_path": str(sup.helpers.PLUGIN / "methods" / "spike.md")})
    elif kind == "result":
        value = ("StructuredOutput", {"summary": "x"})
    else:
        value = ("Bash", {"command": "ls"})
    return sup.payload(root, value[0], value[1], **fields)


PASS_STATES = {
    "no_entry": {"open", "close", "tmp_write", "method_read", "result"},
    "open_entry": {"open", "close", "record", "tmp_write", "method_read", "other"},
    "over": {"close", "record", "tmp_write"},
}


@pytest.mark.parametrize(
    "state,kind",
    [
        (state, kind)
        for state, kinds in PASS_STATES.items()
        for kind in kinds
    ],
)
def test_table_cells_pass(tmp_path, state, kind):
    root = sup.make_project(tmp_path)
    if state != "no_entry":
        open_entry(root)
    if state == "over":
        seed_first_sight(root)
    allowed(root, table_case(root, kind))


@pytest.mark.parametrize(
    "state,kind",
    [("no_entry", "record"), ("no_entry", "other"), ("over", "open"), ("over", "method_read"), ("over", "other")],
)
def test_table_cells_block(tmp_path, state, kind, monkeypatch):
    root = sup.make_project(tmp_path)
    if state == "over":
        open_entry(root)
        seed_first_sight(root)
        # the timeout event is emitted once; silence the store note's noise
        err = blocked(root, table_case(root, kind), "time_box_over")
        assert "time box over: record what you have" in err
        assert "(20 minutes, ended " in err
    else:
        blocked(root, table_case(root, kind), "no_open_entry")


def test_result_finish_refused_once(tmp_path):
    """B2 in the over state's ``result`` cell: the finish of an unrecorded
    entry is refused once, then let through with the event."""
    root = sup.make_project(tmp_path)
    open_entry(root)
    err = blocked(root, table_case(root, "result"), "finish_unrecorded")
    assert "has no recorded finding" in err
    code, _out, err2 = sup.fire(root, table_case(root, "result"))
    assert code == 0, err2


# --- the runner's bounds --------------------------------------------------------


def test_no_runner(tmp_path):
    """Every tool atom for main and an implementer: exit 0, no file."""
    root = sup.make_project(tmp_path)
    for agent, tool, tool_input in (
        (None, "Bash", {"command": "ls"}),
        (None, "Agent", {"subagent_type": "vsdd-factory:implementer", "prompt": "go"}),
        (None, "Read", {"file_path": str(root / "src" / "lib.rs")}),
        (sup.IMPLEMENTER, "Bash", {"command": "ls"}),
        (sup.IMPLEMENTER, "Write", {"file_path": str(root / "src" / "lib.rs")}),
        (sup.IMPLEMENTER, "Agent", {"subagent_type": "vsdd-factory:implementer", "prompt": "go"}),
    ):
        allowed(
            root,
            sup.payload(root, tool, tool_input, agent_id=None if agent is None else "a-imp", agent_type=agent),
            entries=(sup.ROW,),
        )
    session_dir = root / ".factory" / "local" / "hooks" / "spikes"
    assert not session_dir.exists() or not list(session_dir.glob("*.json"))


def test_nesting(tmp_path):
    """B2: ``Agent`` and ``Task`` by the spike row are ``no_nesting``, with
    and without an entry."""
    root = sup.make_project(tmp_path)
    dispatch = {"subagent_type": "vsdd-factory:implementer", "prompt": "go"}
    blocked(root, sup.payload(root, "Agent", dispatch), "no_nesting")
    open_entry(root)
    blocked(root, sup.payload(root, "Task", dispatch), "no_nesting")


def test_unidentified(tmp_path):
    """5.1: a spike row with no ``agent_id`` or no ``session_id``."""
    root = sup.make_project(tmp_path)
    value = sup.payload(root, "Bash", {"command": "ls"})
    value.pop("agent_id")
    blocked(root, value, "runner_unidentified")
    value = sup.payload(root, "Bash", {"command": "ls"})
    value.pop("session_id")
    blocked(root, value, "runner_unidentified")


def test_ledger_corrupt(tmp_path):
    """5.1: the ledger corrupt is ``ledger_unreadable``."""
    root = sup.make_project(tmp_path)
    spikes = root / ".factory" / "spikes"
    spikes.mkdir(parents=True, exist_ok=True)
    (spikes / "SP-001.md").write_text("not frontmatter\n", encoding="utf-8")
    err = blocked(root, table_case(root, "other"), "ledger_unreadable")
    assert "the spike ledger cannot be read" in err


def test_bad_minutes(tmp_path):
    """5.1: ``minutes`` no integer of 1 or more is ``ledger_unreadable``
    (finding WR-spike-bounds-4: the code is 5.1's, not a fourth text)."""
    root = sup.make_project(tmp_path)
    entry = open_entry(root)
    entry_path = root / entry["path"]
    text = entry_path.read_text(encoding="utf-8").replace("minutes: 20", "minutes: 0")
    entry_path.write_text(text, encoding="utf-8")
    err = blocked(root, table_case(root, "other"), "ledger_unreadable")
    assert "time box" in err


def test_policy_invalid(tmp_path, monkeypatch):
    """5.1: a policy table that does not load is the core's
    ``policy_invalid``, not a silent pass."""
    import vsdd.hooks.policy as hooks_policy

    root = sup.make_project(tmp_path)

    def broken():
        raise hooks_policy.PolicyInvalid("the walls table is missing")

    monkeypatch.setattr(hooks_policy, "tables", broken)
    code, _out, err = sup.fire(root, sup.payload(root, "Bash", {"command": "ls"}), entries=(sup.ROW,))
    assert code == 10, err
    assert "spike-bounds/policy_invalid" in err, err


def test_invalid_config_not_read(tmp_path):
    """5.1: an invalid factory.toml is not read by this rule; the answer is
    the runner's own bound."""
    root = sup.make_project(tmp_path)
    (root / ".factory" / "factory.toml").write_text("schema = 1\n[paths\nbroken\n", encoding="utf-8")
    blocked(root, table_case(root, "other"), "no_open_entry")


def test_store_errors(tmp_path, monkeypatch):
    """5.1: each store fault is ``store_unavailable`` with its remedy."""
    root = sup.make_project(tmp_path)

    def busy(*a, **kw):
        raise StoreBusy("busy", "the lock is held")

    def corrupt(*a, **kw):
        raise StoreCorrupt("corrupt", f"{root}/x.json: half a file")

    def refused(*a, **kw):
        raise StoreRefused("admissions_full", "past 200 admissions")

    def over_cap(*a, **kw):
        raise StoreRefused("over_cap", "past the cap")

    def runners_full(*a, **kw):
        raise StoreRefused("runners_full", "past 64 runners")

    for raiser, remedy in (
        (busy, "Make the same call again."),
        (corrupt, "A person deletes "),
        (refused, "Start a new session."),
        # the cap and the runners' bound have the one remedy (finding
        # WR-spike-bounds-6; runners_full from WR-spike-bounds-C1-4)
        (over_cap, "Start a new session."),
        (runners_full, "Start a new session."),
    ):
        monkeypatch.setattr(admissions, "note_runner", raiser)
        err = blocked(root, table_case(root, "other"), "store_unavailable")
        assert "the spike admission store cannot be used" in err
        assert remedy in err
    monkeypatch.setattr(admissions, "spike_admit", busy)
    err = blocked(
        root,
        sup.payload(root, "Agent", {"subagent_type": sup.SPIKE, "prompt": "x"}, agent_id=None, agent_type=None),
        "store_unavailable",
        entries=(sup.ROW,),
    )
    assert "Make the same call again." in err


def test_dispatch_recorded(tmp_path):
    """S2, D7: main's and an implementer's dispatch of the spike row records
    an admission; a dispatch another row blocked records nothing."""
    root = sup.make_project(tmp_path)
    allowed(root, sup.payload(root, "Agent", {"subagent_type": sup.SPIKE, "prompt": "go"}, agent_id=None, agent_type=None))
    allowed(root, sup.payload(root, "Task", {"subagent_type": sup.SPIKE, "prompt": "go"}, agent_id="a-imp", agent_type=sup.IMPLEMENTER))
    record = read_session(root)
    kinds = [a["dispatcher_type"] for a in record["admissions"]]
    assert kinds == ["", sup.IMPLEMENTER]


def test_dispatch_inputs(tmp_path):
    """5.1: ``subagent_type`` no string or unknown records nothing."""
    root = sup.make_project(tmp_path)
    for wanted in (None, 7, "", "vsdd-factory:nobody"):
        value = sup.payload(root, "Agent", {"subagent_type": wanted, "prompt": "go"}, agent_id=None, agent_type=None)
        allowed(root, value)
    session_dir = root / ".factory" / "local" / "hooks" / "spikes"
    assert not session_dir.exists() or not list(session_dir.glob("*.json"))


def test_dispatch_blocked(tmp_path, monkeypatch):
    """D7: a blocking row before this one records nothing; after it, the
    recorded admission only adds walls."""
    import sys
    import types

    from vsdd.hooks.model import RuleEntry

    root = sup.make_project(tmp_path)
    blocker = RuleEntry(
        id="test-blocking",
        on=(("PreToolUse", ("Agent",)),),
        kind="gate",
        fail="closed",
        module="vsdd.rules.spike_bounds_test_blocker",
    )
    module = types.ModuleType("vsdd.rules.spike_bounds_test_blocker")

    def check(ctx, cfg):
        from vsdd.hooks.model import Block

        return Block("blocked_here", "the blocker stands.", "Retry.")

    module.check = check
    sys.modules[module.__name__] = module
    entries = (blocker, sup.ROW)
    code, _out, err = sup.fire(root, sup.payload(root, "Agent", {"subagent_type": sup.SPIKE, "prompt": "go"}, agent_id=None, agent_type=None), entries=entries)
    assert code == 10 and "test-blocking/blocked_here" in err, err
    session_dir = root / ".factory" / "local" / "hooks" / "spikes"
    assert not session_dir.exists() or not list(session_dir.glob("*.json"))
    # after the blocker: recorded, whatever the row order (the call still
    # blocks, by the blocker)
    entries = (sup.ROW, blocker)
    code, _out, err = sup.fire(root, sup.payload(root, "Agent", {"subagent_type": sup.SPIKE, "prompt": "go"}, agent_id=None, agent_type=None), entries=entries)
    assert code == 10 and "test-blocking/blocked_here" in err, err
    record = read_session(root)
    assert len(record["admissions"]) == 1


def read_session(root) -> dict:
    from vsdd.state.store import read_record

    return read_record(admissions.session_path(root, sup.SESSION), "spike-admission")


# --- the S1 differential ----------------------------------------------------------


def _checker_kind(command: str) -> str:
    """The kind of one Bash command, from 5.4 S1's sentence alone: the plain
    program name ``vsdd`` — an executable named ``vsdd`` at a path is other
    (finding WR-spike-bounds-7)."""
    from vsdd.hooks.caller import is_vsdd_call
    from vsdd.hooks.shell import parse
    from vsdd.rules.gate_guard import tool_call

    parsed = parse(command, "/")
    if not is_vsdd_call(parsed):
        return "other"
    if len(parsed.segments) != 1:
        return "other"
    if parsed.segments[0].program != "vsdd":
        return "other"
    call = tool_call(parsed.segments[0])
    if call is None or call.cut:
        return "other"
    if tuple(call.words[:2]) in (("spike", "open"), ("spike", "close"), ("spike", "record")):
        return call.words[1]
    return "other"


@pytest.mark.parametrize(
    "command",
    [
        "vsdd spike open --run r-1",
        "vsdd -C /tmp/r spike open --run r-1",
        "vsdd spike open --run 'r 1'",
        "vsdd spike close --name x",
        "vsdd spike record --id SP-001 --json-file /tmp/f.json",
        "vsdd spike open --run r-1; ls",
        "vsdd spike open --run $HOME",
        "sh -c 'vsdd spike open --run r'",
        "vsdd spike open --run r-1 # note",
        '(vsdd spike open --run r-1)',
        "echo hi && vsdd spike open --run r-1",
        # an executable named vsdd at a path: other (finding WR-spike-bounds-7)
        "/tmp/vsdd spike open --run r-1",
        "./vsdd spike open --run r-1",
    ],
)
def test_differential(tmp_path, command):
    """S1 against a checker written from its sentence (breaks: drop
    ``is_vsdd_call``; drop the plain-program check, which fails the two path
    forms). The rule's observable in the no-entry state: the
    open, close, tmp_write, method_read and result kinds pass, every other
    kind is ``no_open_entry``."""
    root = sup.make_project(tmp_path)
    kind = _checker_kind(command)
    value = sup.payload(root, "Bash", {"command": command})
    code, _out, err = sup.fire(root, value)
    if kind in ("open", "close"):
        assert code == 0, err
    else:
        assert code == 10, err
        assert "spike-bounds/no_open_entry" in err, err


def test_path_table(tmp_path):
    """The file-path kinds of 5.4 S3: a ``Write`` whose every form is in the
    temporary region, a ``Read`` under the plugin's methods, everything else
    ``other``; a ``tmp`` symlink to a project file is judged at both forms."""
    root = sup.make_project(tmp_path)
    import os

    link = root / "tmp-link"
    os.symlink("/tmp", link)
    blocked(
        root,
        sup.payload(root, "Write", {"file_path": str(link / "into-project.json")}),
        "no_open_entry",
    )
    allowed(
        root,
        sup.payload(root, "Write", {"file_path": "/tmp/with space és.json"}),
    )
    blocked(
        root,
        sup.payload(root, "Read", {"file_path": str(sup.helpers.PLUGIN / "methods" / ".." / "py" / "cli.py")}),
        "no_open_entry",
    )
    blocked(root, sup.payload(root, "Edit", {"file_path": "/tmp/no.json"}), "no_open_entry")


def test_remedies(tmp_path):
    """Each remedy of 3.1, run as the refused caller."""
    root = sup.make_project(tmp_path)
    err = blocked(root, table_case(root, "other"), "no_open_entry")
    assert (
        "Run your opening command, vsdd spike open as your prompt gives it, as one "
        "plain command; if it refused or returned an earlier finding, return that "
        "as your result." in err
    )
    open_entry(root)
    seed_first_sight(root)
    err = blocked(root, table_case(root, "open"), "time_box_over")
    assert "Write the finding file in the temporary directory with the Write tool, " \
        "then run vsdd spike record --id" in err
    err = blocked(root, table_case(root, "result"), "finish_unrecorded")
    assert "Run vsdd spike record --id" in err and "first; a second finish without it is let through and logged." in err
    err = blocked(root, sup.payload(root, "Agent", {"subagent_type": "vsdd-factory:implementer"}), "no_nesting")
    assert "Do the work yourself, or record what you have." in err
    value = sup.payload(root, "Bash", {"command": "ls"})
    value.pop("agent_id")
    err = blocked(root, value, "runner_unidentified")
    assert "Return blocked and report the fault." in err


def test_events(tmp_path):
    """``spike.start`` and ``spike.timeout`` once each: the first sight at
    the first call, the first over-block, no repeat."""
    root = sup.make_project(tmp_path)
    blocked(root, table_case(root, "other"), "no_open_entry")
    blocked(root, table_case(root, "other"), "no_open_entry")
    open_entry(root)
    seed_first_sight(root)
    blocked(root, table_case(root, "open"), "time_box_over")
    blocked(root, table_case(root, "other"), "time_box_over")
    events = (root / "events").glob("**/*.jsonl")
    text = "".join(p.read_text(encoding="utf-8") for p in events)
    assert text.count('"spike.start"') == 1, text
    assert text.count('"spike.timeout"') == 1, text


def test_table_ties():
    """The ties of the plan's ``One home``: the row's summary is the checks
    cell of the rules table, the event constants are the event table's names,
    the store's cap is the schema's ``maxItems``, and the spike row alone
    grants ``own-worktree``."""
    import tomllib

    from vsdd.hooks.registry import RULES
    from vsdd.state.store import SCHEMA_DIR

    row = next(entry for entry in RULES if entry.id == "spike-bounds")
    spec = tomllib.loads(
        (sup.helpers.NEXT.parent / "rewrite" / "spec" / "tables" / "rules.toml").read_text(encoding="utf-8")
    )
    assert row.summary in spec["rules"]["spike-bounds"]["checks"]
    events = tomllib.loads(
        (sup.helpers.NEXT.parent / "rewrite" / "spec" / "tables" / "event-types.toml").read_text(encoding="utf-8")
    )
    named = {name for name in events["event-types"]}
    for constant in (EVENT_SPIKE_START, EVENT_SPIKE_TIMEOUT, EVENT_SPIKE_STOP_UNRECORDED):
        assert constant in named
    schema = json.loads((SCHEMA_DIR / "spike-admission.schema.json").read_text(encoding="utf-8"))
    assert schema["properties"]["admissions"]["maxItems"] == admissions.MAX_ADMISSIONS
    # the runners' bound is named in the schema's description: the schema
    # language has no maxProperties keyword, so the writers enforce it
    # (finding WR-spike-bounds-C1-4)
    assert str(admissions.MAX_RUNNERS) in schema["properties"]["runners"]["description"]
    walls = tomllib.loads(
        (sup.helpers.PLUGIN / "py" / "vsdd" / "policy" / "walls.toml").read_text(encoding="utf-8")
    )
    granters = [
        name
        for name, data in walls.items()
        if isinstance(data, dict) and "own-worktree" in (data.get("write") or [])
    ]
    assert granters == ["vsdd-factory:spike-runner"]


def test_odd_path(tmp_path):
    """O6: a path with a space and an `é`, under an open entry."""
    root = sup.make_project(tmp_path)
    (root / "spécs dir").mkdir(exist_ok=True)
    (root / "spécs dir" / "HS 1 é.md").write_text("x\n", encoding="utf-8")
    open_entry(root)
    allowed(
        root,
        sup.payload(root, "Read", {"file_path": str(root / "spécs dir" / "HS 1 é.md")}),
    )
    allowed(root, sup.payload(root, "Bash", {"command": f"cat '{root / 'spécs dir' / 'HS 1 é.md'}'"}))


def test_step_journal_limit(tmp_path):
    """The journal is undocumented: a missing transcript or a malformed line
    is no error and no block, and no admission is recorded."""
    root = sup.make_project(tmp_path)
    value = sup.payload(root, "Bash", {"command": "ls"})
    value["transcript_path"] = str(root / "nowhere" / "agent-a-runner.jsonl")
    blocked(root, value, "no_open_entry")  # the call itself is other: the table decides
    record = read_session(root)
    assert record["admissions"] == []


def _session_folder(root, *, agent_id="a-runner",
                    label="spike 2 r-20261129-0800-ab: story/S-9.01/review.2"):
    """One session folder laid out as platform item 56 lays it out: the main
    session's transcript ``<folder>.jsonl``, one run directory
    ``subagents/workflows/<run id>/`` holding the step's transcript and the
    journal's ``started`` line. Returns the ``transcript_path`` the payload
    carries."""
    folder = root / "sess-fold" / "main-session"
    run_dir = folder / "subagents" / "workflows" / "wf_00fc7324-aa3"
    run_dir.mkdir(parents=True, exist_ok=True)
    # item 56: the session folder is the transcript path without .jsonl, so
    # the main transcript's stem is the folder's own name
    (root / "sess-fold" / "main-session.jsonl").write_text("", encoding="utf-8")
    (run_dir / f"agent-{agent_id}.jsonl").write_text("", encoding="utf-8")
    (run_dir / "journal.jsonl").write_text(
        json.dumps({"type": "launched", "key": "story/S-9.01/review.2"}) + "\n"
        + json.dumps({"type": "started", "key": "story/S-9.01/review.2",
                      "agentId": agent_id, "label": label, "phase": "P"}) + "\n",
        encoding="utf-8",
    )
    return str(root / "sess-fold" / "main-session.jsonl")


def test_step_key_mismatch(tmp_path):
    """The step-key admission (note 3, ``WR-registers-spikes-14``, as
    ORCH-54's ruling completes it): the payload carries the MAIN session's
    transcript; the journal is found beside the step's transcript in its run
    directory, and a label in the shipped form recorded at the first sight
    refuses a later ``--step`` naming another key."""
    root = sup.make_project(tmp_path)
    value = sup.payload(
        root,
        "Bash",
        {"command": "vsdd spike open --run r-20261129-0800-ab --step story/S-9.01/implement.1 --json"},
    )
    value["transcript_path"] = _session_folder(root)
    err = blocked(root, value, "asker_mismatch")
    assert "story/S-9.01/review.2" in err and "story/S-9.01/implement.1" in err
    record = read_session(root)
    assert record["admissions"][0]["step"] == "story/S-9.01/review.2"
    # the label's run is recorded beside the step (ORCH-54: the admission
    # records both) — vsdd's own r- id, never the platform's run directory
    # the journal sits in
    assert record["admissions"][0]["run"] == "r-20261129-0800-ab"
    # the asking step itself passes, with the same --run the label carries
    value["tool_input"] = {"command": "vsdd spike open --run r-20261129-0800-ab --step story/S-9.01/review.2 --json"}
    allowed(root, value)
    record = read_session(root)
    assert len(record["admissions"]) == 1  # recorded once


def test_run_mismatch(tmp_path):
    """The opening's ``--run`` is compared with the run the label carries
    (ORCH-54's ruling, part 2): the prelude puts the same ``RUN.id`` in the
    label and in the opening's ``First run:`` line, so a legitimate runner's
    two ids agree, and an opening of another run is refused
    ``asker_mismatch``. The platform's run directory name
    (``wf_00fc7324-aa3``) is never vsdd's and is never compared."""
    root = sup.make_project(tmp_path)
    value = sup.payload(
        root,
        "Bash",
        {"command": "vsdd spike open --run r-20261130-1200-cd --step story/S-9.01/review.2 --json"},
    )
    value["transcript_path"] = _session_folder(root)  # the label carries r-20261129-0800-ab
    err = blocked(root, value, "asker_mismatch")
    assert "r-20261129-0800-ab" in err and "r-20261130-1200-cd" in err
    record = read_session(root)
    assert record["admissions"][0]["run"] == "r-20261129-0800-ab"


def test_journal_after_first_call(tmp_path):
    """The journal is read at the step's first guarded call only (note [3];
    finding WR-spike-bounds-2, part 4): the runner's first call happens
    before the journal's ``started`` line exists, and the second call — the
    line written by then — records nothing. Break: ``_note_step`` called on
    every call, which would record at the second."""
    root = sup.make_project(tmp_path)
    value = sup.payload(
        root,
        "Bash",
        {"command": "vsdd spike open --run r-1 --step story/S-9.01/implement.1 --json"},
    )
    value["transcript_path"] = str(root / "sess-fold" / "main-session.jsonl")
    allowed(root, value)  # no journal yet: nothing recorded
    assert read_session(root)["admissions"] == []
    _session_folder(root)  # the started line is written after the first call
    allowed(root, value)  # the second call records nothing
    assert read_session(root)["admissions"] == []


def test_entry_read_once(tmp_path, monkeypatch):
    """3.2: the runner's entry is read once a call, a miss cached too
    (finding WR-spike-bounds-4): a no-entry Read judged by this row and by
    read-walls — whose ``read_deny`` shares the cache — reads
    ``vsdd.state.spike_entry`` once from this module. The hook core's own
    carrier read of the same store function is not this module's. Break: the
    miss cache dropped, which reads it again for the walls."""
    import sys

    import vsdd.state
    from vsdd.hooks import registry

    walls = next(entry for entry in registry.RULES if entry.id == "read-walls")
    root = sup.make_project(tmp_path)
    callers = []
    real = vsdd.state.spike_entry

    def counted(*a, **kw):
        callers.append(sys._getframe(1).f_globals.get("__name__", "?"))
        return real(*a, **kw)

    monkeypatch.setattr(vsdd.state, "spike_entry", counted)
    value = sup.payload(root, "Read", {"file_path": str(root / "src" / "lib.rs")})
    code, _out, err = sup.fire(root, value, entries=(walls, sup.ROW))
    assert code == 10, err  # the no-entry Read is this rule's no_open_entry
    assert callers.count("vsdd.hooks.admissions") == 1, callers


def test_corrupt_remedy_names_path(tmp_path):
    """The corrupt store's remedy names the file a person deletes (finding
    WR-spike-bounds-11, part 9): the session file's own path stands in the
    ``Instead:`` line — the block's fix — not the fault's name alone, and
    not carried by the ``Why:`` reason line the exception message feeds."""
    root = sup.make_project(tmp_path)
    path = admissions.session_path(root, sup.SESSION)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"v": 1, "session_id": "x"}), encoding="utf-8")
    err = blocked(root, table_case(root, "other"), "store_unavailable")
    instead = [line for line in err.splitlines() if line.startswith("Instead: ")]
    assert len(instead) == 1, err
    # plan 3.1's text, asserted whole: the fault's message names the path
    # too, so a remedy built over '{exc}' would hold every weaker reading
    # (finding WR-spike-bounds-11, the round's check)
    assert (
        instead[0]
        == f"Instead: A person deletes {path}; then dispatch the runner again."
    ), err


def test_question_label_records_nothing(tmp_path):
    """The shipped step form without a step key labels the question
    (`spike <n> <run>: <question[:48]>`, [[topic:prelude-run-spike]]): a
    question label is no step key, so the journal records nothing and the
    opening passes (finding WR-spike-bounds-2, probe: the fixer's first
    shape exited 10 here)."""
    root = sup.make_project(tmp_path)
    value = sup.payload(
        root,
        "Bash",
        {"command": "vsdd spike open --run r-1 --step story/S-9.01/implement.1 --json"},
    )
    value["transcript_path"] = _session_folder(
        root, label="spike 3 r-1: Does the fold hold?"
    )
    allowed(root, value)
    record = read_session(root)
    assert record["admissions"] == []
