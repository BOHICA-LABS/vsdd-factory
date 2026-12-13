"""The walled open: who is walled, the entrances, the sealed reply, the
cached finding, the limits over both places (plan widen/wave-3/spike-walled
7, ``o``)."""

from __future__ import annotations

import json

from tests.unit import _repo
from tests.unit import test_registers_spikes_support as sup
from tests.unit.test_spike_walled_support import WALLED_REL

MARK = "MARK-sw-open"

PO = "vsdd-factory:product-owner"
IMPL = "vsdd-factory:implementer"
SCENARIO = "vsdd-factory:scenario-reviewer"

WAL_REL = WALLED_REL
PUB_REL = ".factory/spikes"



def _worktree(root, name, branch=None):
    """The adopted worktree of a named spike, as the named tests make it: no
    ``create_spike`` exists until survey-upkeep lands."""
    from tests.unit._repo import _git

    head = root_git_head(root)
    _git(root, "worktree", "add", "-q", "-b", branch or f"spike/{name}",
         str(root / ".worktrees" / f"spike-{name}"), head)
    return root / ".worktrees" / f"spike-{name}"


def root_git_head(root):
    from vsdd.state import gitrun

    return gitrun.git(root, "rev-parse", "develop").strip()


def set_wall(root, value: bool) -> None:
    from tests.unit._repo import set_keys

    set_keys(root, "hooks", main_session_wall=value)


def record_reply(root, reply, tmp_path=None, agent_id="a-runner", **finding_extra):
    entry = reply["entry"]
    path = (tmp_path or root) / f"finding-{entry['id']}.json"
    path.write_text(json.dumps(sup.finding(
        entry["question"], ledger_id=entry["id"], **finding_extra)))
    code, recorded = sup.spike(root, "spike", "record", "--id", entry["id"],
                               "--json-file", str(path), "--json",
                               environ=sup.marker_for(root, agent_id=agent_id))
    assert code == 0, recorded
    return recorded


def test_readers_examples(tmp_path):
    """D2 by hand: the wall table's rows and joins, with the wall on and
    off; the named tables that are no caller's row read nothing."""
    root = _repo.make_project(tmp_path)
    from vsdd.config import load
    from vsdd.state import spikes as spikes_lib

    config = load(root / ".factory" / "factory.toml")
    reads = spikes_lib.holdout_readers
    # (no, no)
    assert reads(config, IMPL) == (False, False)
    assert reads(config, "main") == (False, False)  # the wall on
    assert reads(config, "nobody-at-all") == (False, False)
    assert reads(config, "reveals") == (False, False)
    assert reads(config, "callers") == (False, False)
    # (yes, yes)
    assert reads(config, PO) == (True, True)
    set_wall(root, False)
    config = load(root / ".factory" / "factory.toml")
    assert reads(config, "main") == (True, True)
    assert reads(config, "") == (True, True)
    assert reads(config, "vsdd-factory:scenario-reviewer") == (True, True)
    # (yes, no)
    assert reads(config, f"{PO}+{IMPL}") == (True, False)
    assert reads(config, f"{PO}+{IMPL}") != (True, True)
    set_wall(root, True)
    config = load(root / ".factory" / "factory.toml")
    # main joined with an implementer, the wall on: nobody reads
    assert reads(config, f"main+{IMPL}") == (False, False)


def test_readers_differential(tmp_path):
    """S3: a checker written from D2's sentence over the wall table's own
    rows, joined pairwise, agrees with ``holdout_readers`` — with the wall
    on and with it off."""
    from tests.unit.test_policy import CALLER_ROWS, MAIN
    from vsdd.config import load
    from vsdd.hooks.policy import tables
    from vsdd.state import spikes as spikes_lib

    root = _repo.make_project(tmp_path)
    names = sorted(CALLER_ROWS) + ["main", "nobody-at-all"]

    def rows_of(name):
        # D2's sentence: a type reads holdout when its wall row leaves it out
        # of read_deny; a row with no read_deny list reads nothing; the main
        # row's relief drops holdout while the wall is off.
        raw = MAIN if name == "main" else CALLER_ROWS.get(name)
        if raw is None or raw.get("read_deny") is None:
            return False
        if name == "main" and not load(
            root / ".factory" / "factory.toml").get("hooks", "main_session_wall"):
            return "holdout" not in [
                one for one in raw["read_deny"] if one != "holdout"
            ]
        return "holdout" not in raw["read_deny"]

    for wall in (True, False):
        set_wall(root, wall)
        config = load(root / ".factory" / "factory.toml")
        for left in names:
            expected = (rows_of(left), rows_of(left))
            assert spikes_lib.holdout_readers(config, left) == expected, (left, wall)
            for right in names:
                joined = f"{left}+{right}"
                any_reads = rows_of(left) or rows_of(right)
                every = rows_of(left) and rows_of(right)
                assert spikes_lib.holdout_readers(config, joined) == (
                    any_reads, every), (joined, wall)
    _ = tables


def test_readers_tie(tmp_path):
    """The tie of 4: ``holdout_readers`` reads exactly the rows the wall
    table's own reading reads, computed over CALLER_ROWS the way the wall
    test pins them — both directions, the rows that read holdout answering
    (yes, yes) and every row that denies it answering (no, no) — the
    readership is never typed here (finding WR-spike-walled-9)."""
    from tests.unit.test_policy import CALLER_ROWS
    from vsdd.config import load
    from vsdd.state import spikes as spikes_lib

    root = _repo.make_project(tmp_path)
    config = load(root / ".factory" / "factory.toml")
    readers = {
        name
        for name, row in CALLER_ROWS.items()
        if name.startswith("vsdd-factory:") and "holdout" not in row.get("read_deny", [])
    }
    function_readers = {
        name for name in readers if spikes_lib.holdout_readers(config, name)[1]
    }
    assert function_readers == readers
    assert readers
    # each reader alone reads, and the pair with a non-reader stays (yes, no)
    for name in readers:
        assert spikes_lib.holdout_readers(config, name)[0], name
    # the other direction: each vsdd-factory row that denies holdout answers
    # (no, no) — one type of the asker is enough for any, so both are False
    denied = {
        name
        for name, row in CALLER_ROWS.items()
        if name.startswith("vsdd-factory:") and "holdout" in (row.get("read_deny") or [])
    }
    assert denied
    for name in denied:
        assert spikes_lib.holdout_readers(config, name) == (False, False), name
        for reader in readers:
            joined = f"{name}+{reader}"
            assert spikes_lib.holdout_readers(config, joined) == (True, False), (
                joined,
            )


def test_entrances(tmp_path, monkeypatch):
    """O2, O3: the step, run, dispatch and named entrances each open at the
    walled place when the asker reads holdout, and at the first place with an
    implementer asker or the wall on."""
    root = _repo.make_project(tmp_path)
    # the step entrance: the product-owner asked
    code, reply, _ = sup.open_step(root, key="story/S-9.01/implement.1", agent_type=PO)
    assert code == 0, reply
    assert reply["entry"]["path"] == f"{WAL_REL}/SP-001.md"
    # the run entrance: the main session, the wall on -> public
    run = sup.open_run(root, request="A person's own question")
    env = sup.marker_for(root, cwd=root)
    code2, reply2 = sup.spike(root, "spike", "open", "--run", run["id"], "--json",
                              environ=env)
    assert code2 == 0, reply2
    assert reply2["entry"]["path"] == f"{PUB_REL}/SP-002.md"
    # the run entrance with the wall off: walled
    set_wall(root, False)
    run2 = sup.open_run(root, request="A walled person question")
    code3, reply3 = sup.spike(root, "spike", "open", "--run", run2["id"], "--json",
                              environ=env)
    assert code3 == 0, reply3
    assert reply3["entry"]["path"] == f"{WAL_REL}/SP-003.md"
    set_wall(root, True)
    # the dispatch entrance, the admission stood in: a product-owner
    # dispatcher is walled, an implementer is not (decide by any, not every)
    from vsdd.hooks import admissions as admissions_lib

    monkeypatch.setattr(
        admissions_lib, "asker_types",
        lambda project, *, session_id, agent_id: [PO], raising=False,
    )
    request = tmp_path / "q-po.json"
    request.write_text(json.dumps(sup.spike_request(f"Dispatched {MARK}")))
    code4, reply4 = sup.spike(root, "spike", "open", "--question-file", str(request),
                              "--json", environ=sup.marker_for(root, agent_id="a-po-run"))
    assert code4 == 0, reply4
    assert reply4["entry"]["path"] == f"{WAL_REL}/SP-004.md"
    monkeypatch.setattr(
        admissions_lib, "asker_types",
        lambda project, *, session_id, agent_id: [IMPL], raising=False,
    )
    request2 = tmp_path / "q-impl.json"
    request2.write_text(json.dumps(sup.spike_request("Dispatched to an implementer")))
    code5, reply5 = sup.spike(root, "spike", "open", "--question-file", str(request2),
                              "--json", environ=sup.marker_for(root, agent_id="a-impl-run"))
    assert code5 == 0, reply5
    assert reply5["entry"]["path"] == f"{PUB_REL}/SP-005.md"
    # the named entrance, wall off: the entry is walled
    set_wall(root, False)
    run3 = sup.open_run(root, request="A named spike")
    _worktree(root, "walledx")
    code6, reply6 = sup.spike(root, "spike", "open", "--run", run3["id"],
                              "--name", "walledx", "--json", environ=env)
    assert code6 == 0, reply6
    assert reply6["entry"]["path"] == f"{WAL_REL}/SP-006.md"
    # with the wall on: public
    set_wall(root, True)
    run4 = sup.open_run(root, request="Another named spike")
    _worktree(root, "publicx")
    code7, reply7 = sup.spike(root, "spike", "open", "--run", run4["id"],
                              "--name", "publicx", "--json", environ=env)
    assert code7 == 0, reply7
    assert reply7["entry"]["path"] == f"{PUB_REL}/SP-007.md"


def test_reply_shape(tmp_path):
    """3.1's reply table through ``dispatch.main``: a sealed entry and a null
    finding on opened, attached, incremented, recorded, closed; the cached
    reply alone carries the finding; usage faults are as built."""
    root = _repo.make_project(tmp_path)
    set_wall(root, False)
    run = sup.open_run(root, request=f"The question of {MARK}")
    _worktree(root, "shapey")
    env = sup.marker_for(root, cwd=root)
    code, opened = sup.spike(root, "spike", "open", "--run", run["id"],
                             "--name", "shapey", "--json", environ=env)
    assert code == 0, opened
    entry = opened["entry"]
    assert opened["finding"] is None and opened["state"] == "opened"
    assert MARK not in entry["question"] and entry["question"] == ""
    assert set(opened) == {"state", "ledger_id", "entry", "finding", "reason",
                           "error", "ok", "finding_file"}
    from vsdd.state import spikes as spikes_lib

    assert opened["finding_file"] == spikes_lib.finding_file_of(
        root, opened["ledger_id"])
    assert MARK not in opened["finding_file"]
    entry_id = entry["id"]
    # attach by a second agent: sealed again
    code2, attached = sup.spike(root, "spike", "open", "--run", run["id"],
                                "--name", "shapey", "--json",
                                environ=sup.marker_for(root, agent_id="a-second"))
    assert code2 == 0 and attached["state"] == "attached", attached
    assert attached["entry"]["question"] == "" and attached["finding"] is None
    # increment: sealed
    inc_path = tmp_path / "inc.json"
    inc_path.write_text(json.dumps({"ledger_id": entry_id, "answer": f"half {MARK}"}))
    code3, incremented = sup.spike(root, "spike", "record", "--id", entry_id,
                                   "--json-file", str(inc_path), "--increment",
                                   "--json", environ=sup.marker_for(root, agent_id="a-second"))
    assert code3 == 0 and incremented["state"] == "incremented", incremented
    assert incremented["entry"]["answer"] == "" and incremented["finding"] is None
    # close: sealed, no finding
    close_path = tmp_path / "close.json"
    close_path.write_text(json.dumps(sup.finding(
        "The final question", verdict="answered", answer=f"done {MARK}",
        ledger_id=entry_id)))
    code4, closed = sup.spike(root, "spike", "close", "--name", "shapey",
                              "--json-file", str(close_path), "--json",
                              environ=sup.marker_for(root, agent_id="a-second"))
    assert code4 == 0 and closed["state"] == "closed", closed
    assert closed["entry"]["question"] == "" and closed["finding"] is None
    # the identical second record: sealed
    code5, again = sup.spike(root, "spike", "close", "--name", "shapey",
                             "--json-file", str(close_path), "--json",
                             environ=sup.marker_for(root))
    assert code5 == 1, again  # no open named spike: recorded is the wrong row here
    _ = again
    # a recorded walled quick spike: sealed entry, null finding
    run2 = sup.open_run(root, request=f"Quick {MARK} question")
    code6, quick = sup.spike(root, "spike", "open", "--run", run2["id"],
                             "--json", environ=env)
    assert code6 == 0, quick
    assert quick["entry"]["question"] == ""
    # the same agent's open again: the reopen path, sealed, no finding
    code7, reopened = sup.spike(root, "spike", "open", "--run", run2["id"],
                                "--json", environ=env)
    assert code7 == 0 and reopened["state"] == "opened", reopened
    assert reopened["entry"]["id"] == quick["entry"]["id"]
    assert reopened["entry"]["question"] == "" and reopened["finding"] is None
    recorded = record_reply(root, quick, tmp_path, answer=f"the finding {MARK}")
    assert recorded["state"] == "recorded"
    assert recorded["entry"]["question"] == "" and recorded["finding"] is None
    # the identical second record: recorded again, sealed, no finding
    again = record_reply(root, quick, tmp_path, answer=f"the finding {MARK}")
    assert again["state"] == "recorded", again
    assert again["entry"]["question"] == "" and again["finding"] is None
    # the identical question now answers cached with the finding
    run3 = sup.open_run(root, request=f"Quick {MARK} question")
    code7, cached = sup.spike(root, "spike", "open", "--run", run3["id"],
                              "--json", environ=env)
    assert code7 == 0 and cached["state"] == "cached", cached
    assert cached["entry"] is None
    assert cached["finding"]["cached"] is True
    assert cached["finding"]["answer"] == f"the finding {MARK}"
    # a refusal: no text of the walled entry, reason as built
    code8, refused = sup.spike(root, "spike", "open", "--run", "r-nowhere", "--json",
                               environ=env)
    assert code8 == 1 and refused["reason"] == "run_unknown", refused
    assert MARK not in json.dumps(refused)


def test_cache_examples(tmp_path):
    """D5 by hand, one unit and hash: a product-owner's walled answered
    entry returns cached to a product-owner, opens anew to an implementer
    (public), to a scenario-reviewer (not covered) and to the joined row
    (not every); a public entry returns cached to a product-owner too."""
    root = _repo.make_project(tmp_path)
    # the walled entry: a product-owner's step spike, recorded
    code, walled, _ = sup.open_step(root, key="story/S-9.01/implement.1", agent_type=PO)
    assert code == 0, walled
    assert walled["entry"]["path"].startswith(WAL_REL)
    record_reply(root, walled, tmp_path, answer=f"the walled answer {MARK}")
    question = "Does the fold hold?"  # the reply's entry is sealed: the real text
    # to a product-owner: cached
    code2, cached, _r2 = sup.open_step(root, question=question,
                                       key="story/S-9.01/verify.1", agent_type=PO)
    assert code2 == 0 and cached["state"] == "cached", cached
    assert cached["finding"]["answer"] == f"the walled answer {MARK}"
    assert cached["finding"]["cached"] is True
    # to an implementer: a new, public experiment
    code3, public, _r3 = sup.open_step(root, question=question,
                                       key="story/S-9.01/verify.2", agent_type=IMPL,
                                       agent_id="a-impl")
    assert code3 == 0 and public["state"] == "opened", public
    assert public["entry"]["path"].startswith(PUB_REL)
    # to a scenario-reviewer: not covered, a new walled experiment
    code4, not_covered, _r4 = sup.open_step(root, question=question,
                                            key="story/S-9.01/verify.3",
                                            agent_type=SCENARIO, agent_id="a-scen")
    assert code4 == 0 and not_covered["state"] == "opened", not_covered
    assert not_covered["entry"]["path"].startswith(WAL_REL)
    # to the joined row: not every type reads holdout, so no finding
    record_reply(root, not_covered, tmp_path, agent_id="a-scen",
                 answer=f"the scenario answer {MARK}")
    code5, joined, _r5 = sup.open_step(root, question=question,
                                       key="story/S-9.01/verify.4",
                                       agent_type=f"{PO}+{IMPL}", agent_id="a-joined")
    assert code5 == 0 and joined["state"] == "opened", joined
    assert joined["entry"]["path"].startswith(WAL_REL)
    # a public entry answers cached to a product-owner: covered as built
    code6, public_recorded, _r6 = sup.open_step(
        root, question="A public question", key="story/S-9.01/implement.2",
        agent_type=IMPL, agent_id="a-impl")
    assert code6 == 0, public_recorded
    record_reply(root, public_recorded, tmp_path, agent_id="a-impl",
                 answer="the public answer")
    code7, public_cached, _r7 = sup.open_step(
        root, question="A public question", key="story/S-9.01/verify.5", agent_type=PO)
    assert code7 == 0 and public_cached["state"] == "cached", public_cached
    assert public_cached["finding"]["answer"] == "the public answer"


def test_named_walled(tmp_path):
    """O3: create, attach by a second agent, increment, close — at the walled
    place throughout, the wall turned on in between; the entry never moves."""
    root = _repo.make_project(tmp_path)
    set_wall(root, False)
    run = sup.open_run(root, request="The named walled spike")
    _worktree(root, "moved")
    env = sup.marker_for(root, cwd=root)
    code, created = sup.spike(root, "spike", "open", "--run", run["id"],
                              "--name", "moved", "--json", environ=env)
    assert code == 0, created
    entry_id = created["entry"]["id"]
    assert created["entry"]["path"] == f"{WAL_REL}/{entry_id}.md"
    set_wall(root, True)
    code2, attached = sup.spike(root, "spike", "open", "--run", run["id"],
                                "--name", "moved", "--json",
                                environ=sup.marker_for(root, agent_id="a-two"))
    assert code2 == 0 and attached["state"] == "attached", attached
    assert attached["entry"]["path"] == f"{WAL_REL}/{entry_id}.md"
    inc = tmp_path / "inc.json"
    inc.write_text(json.dumps({"ledger_id": entry_id, "answer": "session one"}))
    code3, incremented = sup.spike(root, "spike", "record", "--id", entry_id,
                                   "--json-file", str(inc), "--increment", "--json",
                                   environ=sup.marker_for(root, agent_id="a-two"))
    assert code3 == 0 and incremented["state"] == "incremented", incremented
    assert incremented["entry"]["path"] == f"{WAL_REL}/{entry_id}.md"
    final = tmp_path / "final.json"
    final.write_text(json.dumps(sup.finding("The mission", verdict="answered",
                                            answer="met", ledger_id=entry_id)))
    code4, closed = sup.spike(root, "spike", "close", "--name", "moved",
                              "--json-file", str(final), "--json",
                              environ=sup.marker_for(root, agent_id="a-two"))
    assert code4 == 0 and closed["state"] == "closed", closed
    assert closed["entry"]["path"] == f"{WAL_REL}/{entry_id}.md"
    from vsdd.state import spikes as spikes_lib

    assert spikes_lib.entry_walled(spikes_lib._read_entry(root, entry_id))


def test_kill_after_write(tmp_path, monkeypatch):
    """5.2: a kill after the walled open's write leaves the same agent's next
    open the same entry."""
    root = _repo.make_project(tmp_path)
    set_wall(root, False)
    from vsdd.state import spikes as spikes_lib

    run = sup.open_run(root, request=f"Kill {MARK} question")
    env = sup.marker_for(root, cwd=root)
    code, first = sup.spike(root, "spike", "open", "--run", run["id"], "--json",
                            environ=env)
    assert code == 0, first
    entry_id = first["entry"]["id"]

    class KilledAfterWrite(Exception):
        pass

    def killed(*args, **kwargs):
        raise KilledAfterWrite("killed after the write")

    monkeypatch.setattr(spikes_lib, "_success", killed)
    code2, killed_reply = sup.spike(root, "spike", "open", "--run", run["id"],
                                    "--json", environ=env)
    _ = killed_reply  # the kill: the reply never arrived, whatever it printed
    monkeypatch.undo()
    code3, third = sup.spike(root, "spike", "open", "--run", run["id"], "--json",
                             environ=env)
    assert code3 == 0 and third["state"] == "opened", third
    assert third["entry"]["id"] == entry_id
    assert third["entry"]["path"] == f"{WAL_REL}/{entry_id}.md"


def test_limits_count_both(tmp_path):
    """``per_day`` 2 counts a public and a walled entry together: the third
    opening of the day is refused."""
    root = _repo.make_project(tmp_path)
    from tests.unit._repo import set_keys

    set_keys(root, "spikes", per_day=2)
    code, one, _ = sup.open_step(root, key="story/S-9.01/implement.1", agent_type=PO)
    assert code == 0, one
    code2, two, _ = sup.open_step(root, question="Second question",
                                  key="story/S-9.01/implement.2")
    assert code2 == 0, two
    code3, three, _ = sup.open_step(root, question="Third question",
                                    key="story/S-9.01/implement.3", agent_type=PO)
    assert code3 == 1 and three["reason"] == "spike_limit", three


def test_joined_main(tmp_path, monkeypatch):
    """D8: a dispatch by the main session has the asker type ``main``, the
    row's name, and the entry's read_deny joins the runner's row with main's."""
    root = _repo.make_project(tmp_path)
    from tests.hooks.test_spike_bounds_support import SESSION
    from vsdd.hooks import admissions as admissions_lib

    real = admissions_lib.asker_types
    try:
        admissions_lib.asker_types = (
            lambda project, *, session_id, agent_id, now="": [""]
        )
        request = tmp_path / "q.json"
        request.write_text(json.dumps(sup.spike_request(f"Main dispatch {MARK}")))
        code, reply = sup.spike(root, "spike", "open", "--question-file", str(request),
                                "--json", environ=sup.marker_for(root, agent_id="a-main"))
    finally:
        admissions_lib.asker_types = real
    assert code == 0, reply
    assert reply["entry"]["asker_type"] == "main"
    from vsdd.hooks.policy import tables

    main_deny = tables().row("main").get("read_deny") or []
    runner_deny = tables().row("vsdd-factory:spike-runner").get("read_deny") or []
    assert reply["entry"]["read_deny"] == list(dict.fromkeys([*runner_deny, *main_deny]))
    _ = SESSION
