"""``spike open``: the entrances, the cached return, the refusals (plan 7, ``opn``)."""

from __future__ import annotations

import importlib
import importlib.machinery
import json
import types

import pytest

from tests.unit import _repo
from tests.unit import test_registers_spikes_support as sup
from tests.unit.test_registers_spikes_support import promised_registry  # noqa: F401
from vsdd.schema import validate

pytestmark = pytest.mark.usefixtures("promised_registry")


ENTRY_KEYS = {
    "id", "name", "question", "asker", "asker_type", "read_deny", "agent", "run",
    "ref", "opened", "minutes", "verdict", "method", "answer", "evidence",
    "artifacts", "follow_up", "confidence", "recorded", "worktree", "branch",
    "question_hash", "sessions", "path",
}


def test_reply_shape(tmp_path):
    """3.1's table, opened row: keys, types, exit 0; ``finding`` null and
    ``entry`` an object."""
    root = _repo.make_project(tmp_path)
    code, reply, _ = sup.open_step(root)
    assert code == 0
    assert reply["state"] == "opened" and reply["reason"] == "" and reply["error"] == ""
    assert reply["finding"] is None
    entry = reply["entry"]
    assert set(entry) == ENTRY_KEYS
    assert reply["ledger_id"] == entry["id"]
    assert entry["minutes"] >= 1 and isinstance(entry["read_deny"], list)
    assert isinstance(entry["sessions"], list)
    assert entry["sessions"][0]["agent"] == "a-runner"
    assert entry["question_hash"] and entry["ref"]


def test_step_entrance(tmp_path):
    """O1: the entry's fields — the asker from the stored record, the runner's
    walls joined with the asker's, the attempt carried in the step key."""
    root = _repo.make_project(tmp_path)
    code, reply, _ = sup.open_step(root)
    entry = reply["entry"]
    assert entry["asker"] == "story/S-9.01/implement.1"
    assert entry["asker_type"] == "vsdd-factory:implementer"
    assert entry["question"] == "Does the fold hold?"
    # The runner's row joined with the asker's (decision D6):
    assert entry["read_deny"] == ["holdout", "reviews", "runs", "cache", "outside"]
    assert entry["agent"] == "a-runner" and entry["run"]
    assert entry["worktree"] == ""  # the payload cwd was the project root


def test_run_entrance(tmp_path):
    """O4: ``spike open --run <id>`` on a ``spike`` run — the question from the
    run record's request, the asker the main session."""
    root = _repo.make_project(tmp_path)
    run = sup.open_run(root, request="Should the cache key carry the locale?")
    env = sup.marker_for(root, cwd=root)
    code, reply = sup.spike(root, "spike", "open", "--run", run["id"], "--json", environ=env)
    assert code == 0, reply
    assert reply["entry"]["asker"] == "spike"
    assert reply["entry"]["asker_type"] == "main"
    assert reply["entry"]["question"] == "Should the cache key carry the locale?"


def test_asker_type_agrees(tmp_path):
    """O6: ``--asker-type`` equal to the record is accepted."""
    root = _repo.make_project(tmp_path)
    run_id, key = sup.prepare(root)
    env = sup.marker_for(root, cwd=root)
    code, reply = sup.spike(root, "spike", "open", "--run", run_id, "--step", key,
                            "--asker-type", "vsdd-factory:implementer", "--json", environ=env)
    assert code == 0, reply


def test_ref_resolved(tmp_path):
    """D9: ``--ref integration`` and no ``--ref`` store the resolved commit;
    a branch name resolves too."""
    root = _repo.make_project(tmp_path)
    code, reply, _ = sup.open_step(root)
    assert code == 0
    assert len(reply["entry"]["ref"]) == 40  # develop's head, resolved
    code2, reply2, _ = sup.open_step(root, question="Second question")
    assert reply2["entry"]["ref"] == reply["entry"]["ref"]
    from vsdd.state import gitrun

    head = gitrun.git(root, "rev-parse", "develop").strip()
    run_id, key = sup.prepare(root, "Fourth question")
    env = sup.marker_for(root, cwd=root)
    code4, reply4 = sup.spike(root, "spike", "open", "--run", run_id, "--step", key,
                              "--ref", "develop", "--json", environ=env)
    assert code4 == 0 and reply4["entry"]["ref"] == head


def test_cached_returned(tmp_path):
    """O3: the same question again in the unit, walls covered — the earlier
    finding, ``cached``, no entry."""
    root = _repo.make_project(tmp_path)
    code, reply, _ = sup.open_step(root)
    entry = reply["entry"]
    finding_path = tmp_path / "f.json"
    finding_path.write_text(json.dumps(sup.finding(entry["question"], ledger_id=entry["id"])))
    sup.spike(root, "spike", "record", "--id", entry["id"], "--json-file", str(finding_path),
              "--json", environ=sup.marker_for(root))
    code2, again, _ = sup.open_step(root)
    assert code2 == 0
    assert again["state"] == "cached"
    assert again["ledger_id"] == entry["id"]
    assert again["entry"] is None
    assert again["finding"]["cached"] is True
    assert again["finding"]["verdict"] == "confirmed"


def test_cached_behind_stale_open(tmp_path):
    """A killed runner's open entry hides no finding: with another agent's
    open entry for the same question and unit, the newest recorded finding is
    returned ``cached`` and no second entry is written (topics/spikes.md step
    2; finding WR-registers-spikes-C2-1. Break: let another agent's open entry
    take the open_quick row — the third asker then opens a new entry)."""
    root = _repo.make_project(tmp_path)
    code, killed, _ = sup.open_step(root, agent_id="a-killed")
    assert code == 0, killed
    code2, second, _ = sup.open_step(root, agent_id="a-second")
    assert code2 == 0 and second["state"] == "opened", second
    recorded_id = second["entry"]["id"]
    finding_path = tmp_path / "f.json"
    finding_path.write_text(
        json.dumps(sup.finding(second["entry"]["question"], ledger_id=recorded_id))
    )
    code3, recorded = sup.spike(root, "spike", "record", "--id", recorded_id,
                                "--json-file", str(finding_path), "--json",
                                environ=sup.marker_for(root, agent_id="a-second"))
    assert code3 == 0 and recorded["state"] == "recorded", recorded
    code4, third, _ = sup.open_step(root, agent_id="a-third")
    assert code4 == 0
    assert third["state"] == "cached", third
    assert third["ledger_id"] == recorded_id
    assert third["entry"] is None
    assert third["finding"]["cached"] is True
    assert third["finding"]["verdict"] == "confirmed"
    # The stale open entry of the killed runner stays; no third entry was
    # written, so nothing of the exchange counts again against the limits:
    assert spikes_list_count(root) == 2


def test_looser_not_returned(tmp_path):
    """R4: a finding made under looser walls is not returned to a stricter
    asker — the holdout evaluator's deny set is not covered."""
    root = _repo.make_project(tmp_path)
    code, reply, _ = sup.open_step(root)  # the implementer asked
    entry = reply["entry"]
    finding_path = tmp_path / "f.json"
    finding_path.write_text(json.dumps(sup.finding(entry["question"], ledger_id=entry["id"])))
    sup.spike(root, "spike", "record", "--id", entry["id"], "--json-file", str(finding_path),
              "--json", environ=sup.marker_for(root))
    stricter = "vsdd-factory:code-reviewer"
    code2, reply2, _ = sup.open_step(root, key="story/S-9.01/verify.1", agent_type=stricter)
    assert code2 == 0
    assert reply2["state"] == "opened", reply2  # a new experiment, not the finding
    assert reply2["entry"]["asker_type"] == stricter


def test_cache_examples(tmp_path):
    """D6 over its examples: another unit, ``inconclusive``, ``refused``, an
    open entry; the newest of two hits; never with ``--name``."""
    root = _repo.make_project(tmp_path)
    def record(reply, veto="confirmed"):
        return _record(root, reply, veto)
    code, first, _ = sup.open_step(root, question="Same question")
    record(first)
    # Another unit: a new experiment.
    code2, other, _ = sup.open_step(root, question="Same question",
                                    key="story/S-9.02/verify.1")
    assert other["state"] == "opened"
    # An inconclusive finding is never returned.
    code4, inconclusive, _ = sup.open_step(root, question="Inconclusive question")
    record(inconclusive, veto="inconclusive")
    code5, again5, _ = sup.open_step(root, question="Inconclusive question")
    assert again5["state"] == "opened"
    # A refused finding is never returned.
    code6, refused, _ = sup.open_step(root, question="Refused question")
    record(refused, veto="refused")
    code7, again7, _ = sup.open_step(root, question="Refused question")
    assert again7["state"] == "opened"
    # An open (unrecorded) entry is never returned.
    code8, open_entry, _ = sup.open_step(root, question="Open question")
    code9, again9, _ = sup.open_step(root, question="Open question")
    assert again9["state"] == "opened" and again9["entry"]["id"] == open_entry["entry"]["id"]
    # Two hits in one unit: the newest is returned.
    from tests.unit.test_registers_spikes_ledger import entry_of
    from vsdd.state import spikes as spikes_lib

    older = entry_of(root, id="SP-101", question="Hits", asker="story/S-9.01/implement.1",
                     verdict="confirmed", answer="the older",
                     question_hash=spikes_lib.question_hash("Hits"))
    newer = entry_of(root, id="SP-102", question="Hits", asker="story/S-9.01/implement.1",
                     verdict="confirmed", answer="the newer",
                     question_hash=spikes_lib.question_hash("Hits"))
    sup.write_entry(root, older)
    sup.write_entry(root, newer)
    run_hit, key_hit = sup.prepare(root, "Hits")
    env = sup.marker_for(root, cwd=root)
    code10, hit = sup.spike(root, "spike", "open", "--run", run_hit, "--step", key_hit,
                            "--json", environ=env)
    assert code10 == 0 and hit["state"] == "cached"
    assert hit["ledger_id"] == "SP-102" and hit["finding"]["answer"] == "the newer"
    _ = code, code2, code4, code5, code6, code7, code8, code9


def _record(root, reply, verdict):
    entry = reply["entry"]
    path = root.parent / f"finding-{entry['id']}.json"
    path.write_text(json.dumps(sup.finding(entry["question"], verdict=verdict,
                                           ledger_id=entry["id"])))
    code, recorded = sup.spike(root, "spike", "record", "--id", entry["id"],
                               "--json-file", str(path), "--json",
                               environ=sup.marker_for(root))
    assert code == 0, recorded
    return recorded


def test_no_asker(tmp_path):
    """R2 and 5.1: a step with no record, a record that does not ask, an
    empty question, a story run's run entrance — refused ``no_asker``, with
    the ``--step`` remedy on a run that is no spike run."""
    root = _repo.make_project(tmp_path)
    run = sup.open_run(root, request="")
    env = sup.marker_for(root, cwd=root)
    code, reply = sup.spike(root, "spike", "open", "--run", run["id"], "--json", environ=env)
    assert code == 1 and reply["state"] == "refused"
    assert reply["reason"] == "no_asker"
    assert "--step <workflow>/<subject>/<name>.<attempt>" in reply["error"]
    # A step whose record does not ask:
    run2 = sup.open_run(root, request="x")
    from vsdd.state import steps

    result = {
        "step": {"run": run2["id"], "workflow": "story", "subject": "S-9.01",
                 "name": "implement", "attempt": 1, "method": "implement"},
        "status": "done", "summary": "s", "head": "", "data": {},
    }
    steps.store_step(root, result, "vsdd-factory:implementer", "")
    code2, reply2 = sup.spike(root, "spike", "open", "--run", run2["id"],
                              "--step", "story/S-9.01/implement.1", "--json", environ=env)
    assert code2 == 1 and reply2["reason"] == "no_asker"
    # A step with no record at all:
    code3, reply3 = sup.spike(root, "spike", "open", "--run", run2["id"],
                              "--step", "story/S-9.01/implement.2", "--json", environ=env)
    assert code3 == 1 and reply3["reason"] == "no_asker"
    # A story run's run entrance: the run is no spike run (finding
    # WR-registers-spikes-9; a runner that omits --step inherits no walls).
    story = sup.open_run(root, workflow="story", request="Deliver S-9.01")
    code4, reply4 = sup.spike(root, "spike", "open", "--run", story["id"], "--json",
                              environ=sup.marker_for(root, agent_id="a-story", cwd=root))
    assert code4 == 1 and reply4["reason"] == "no_asker", reply4
    assert "--step <workflow>/<subject>/<name>.<attempt>" in reply4["error"]
    assert spikes_list_count(root) == 0


def test_no_asker_blank_question(tmp_path):
    """ORCH-973, way (a): a question of blanks alone and a question of a
    line feed alone are no question: the step entrance refuses them
    ``no_asker`` exactly as it refuses the empty string — the same exit,
    the same reason, the same message — and no spike runs: no ledger entry
    stands afterwards. (On the base both opened a spike: the refusal was
    made on the raw string, the hash on the normalised one.)"""
    root = _repo.make_project(tmp_path)
    env = sup.marker_for(root, cwd=root)
    empty_run, empty_key = sup.prepare(root, "")
    code0, refused = sup.spike(root, "spike", "open", "--run", empty_run,
                               "--step", empty_key, "--json", environ=env)
    assert code0 == 1 and refused["state"] == "refused", refused
    assert refused["reason"] == "no_asker", refused
    for question in ("   ", "\n"):
        run, key = sup.prepare(root, question)
        code, reply = sup.spike(root, "spike", "open", "--run", run,
                                "--step", key, "--json", environ=env)
        assert (code, reply["state"], reply["reason"], reply["error"]) == (
            code0, refused["state"], refused["reason"], refused["error"]), reply
    assert spikes_list_count(root) == 0


def test_no_asker_blank_run_request(tmp_path):
    """ORCH-973, the run entrance: a spike run whose request is blanks or a
    line feed alone is refused ``no_asker`` exactly as the empty request is
    — the same code, state, reason and message, the run's own id apart,
    which the message names — and no spike runs: no ledger entry stands
    afterwards. (On the base both opened a spike: the refusal was made on
    the raw string, the hash on the normalised one.)"""
    root = _repo.make_project(tmp_path)
    env = sup.marker_for(root, cwd=root)
    empty = sup.open_run(root, request="")
    code0, refused = sup.spike(root, "spike", "open", "--run", empty["id"],
                               "--json", environ=env)
    assert code0 == 1 and refused["state"] == "refused", refused
    assert refused["reason"] == "no_asker", refused
    for question in ("   ", "\n"):
        run = sup.open_run(root, request=question)
        code, reply = sup.spike(root, "spike", "open", "--run", run["id"],
                                "--json", environ=env)
        assert (code, reply["state"], reply["reason"],
                reply["error"].replace(run["id"], "")) == (
            code0, refused["state"], refused["reason"],
            refused["error"].replace(empty["id"], "")), reply
    assert spikes_list_count(root) == 0


def test_no_asker_blank_question_file(tmp_path, admissions_module):
    """ORCH-973, the dispatched entrance: a request file whose question is
    the empty string, blanks or a line feed alone is refused ``no_asker`` —
    the same exit for all three, with an admission standing that would have
    paired had the question been a question — and no spike runs: no ledger
    entry stands afterwards."""
    root = _repo.make_project(tmp_path)
    admissions_module.answer = ["vsdd-factory:implementer"]
    for number, question in enumerate(("", "   ", "\n")):
        request = tmp_path / f"request-{number}.json"
        request.write_text(json.dumps(sup.spike_request(question)))
        code, reply = sup.spike(root, "spike", "open", "--question-file",
                                str(request), "--json",
                                environ=sup.marker_for(root, agent_id=f"a-{number}"))
        assert code == 1 and reply["state"] == "refused", reply
        assert reply["reason"] == "no_asker", reply
        assert reply["error"] == "the spike request carries no question", reply
    assert spikes_list_count(root) == 0


def spikes_list_count(root):
    from vsdd.state import spikes as spikes_lib

    return len(spikes_lib.spikes_list(root))


def test_run_refusals(tmp_path):
    """An unknown run, an ended run and an unsafe ``--run`` are refused with
    their own codes on both entrances (finding WR-registers-spikes-2; the
    closed list carries ``run_unknown`` and ``run_ended``)."""
    root = _repo.make_project(tmp_path)
    env = sup.marker_for(root, cwd=root)
    # Unknown run, run entrance and step entrance:
    for argv in (["--run", "r-nowhere"],
                 ["--run", "r-nowhere", "--step", "story/S-9.01/implement.1"]):
        code, reply = sup.spike(root, "spike", "open", *argv, "--json", environ=env)
        assert code == 1 and reply["reason"] == "run_unknown", (argv, reply)
    # Ended run, both entrances:
    ended = sup.open_run(root, request="An ended spike run")
    from vsdd.state import runs

    runs.run_end(root, ended["id"])
    for argv in (["--run", ended["id"]],
                 ["--run", ended["id"], "--step", "story/S-9.01/implement.1"]):
        code, reply = sup.spike(root, "spike", "open", *argv, "--json", environ=env)
        assert code == 1 and reply["reason"] == "run_ended", (argv, reply)
    # An unsafe run id climbs no path, and is refused under the closed list's
    # run_unknown, its message naming the run-id grammar (finding
    # WR-registers-spikes-C1-1; break: pass exc.code through):
    code, reply = sup.spike(root, "spike", "open", "--run", "../x", "--json", environ=env)
    assert code == 1 and reply["reason"] == "run_unknown", reply
    assert "r-20261126-0930-ab" in reply["error"], reply["error"]
    assert spikes_list_count(root) == 0


def test_asker_type_mismatch(tmp_path):
    """R2: ``--asker-type`` that disagrees with the record is refused."""
    root = _repo.make_project(tmp_path)
    run_id, key = sup.prepare(root)
    env = sup.marker_for(root, cwd=root)
    code, reply = sup.spike(root, "spike", "open", "--run", run_id, "--step", key,
                            "--asker-type", "vsdd-factory:verifier", "--json", environ=env)
    assert code == 1 and reply["reason"] == "asker_mismatch"


@pytest.mark.origin_refused
def test_no_caller(tmp_path):
    """R2: no marker at all — the dispatcher's origin gate refuses (no caller
    is exempt) — and the main session's marker (an empty agent id), which the
    origin gate admits and the spike command refuses itself."""
    root = _repo.make_project(tmp_path)
    run_id, key = sup.prepare(root)
    # No marker at all: the origin refusal, exit 2 with the failure object.
    code, reply = sup.spike(root, "spike", "open", "--run", run_id, "--step", key,
                            "--json", environ={})
    assert code == 2, reply
    assert reply["ok"] is False, reply
    assert reply["error"].startswith("[origin/unjudged]"), reply
    # The main session's marker: admitted by the origin gate, refused by the
    # spike command's own check.
    main_env = sup.marker_for(root, agent_id="", agent_type="")
    code2, reply2 = sup.spike(root, "spike", "open", "--run", run_id, "--step", key,
                              "--json", environ=main_env)
    assert code2 == 1 and reply2["reason"] == "no_caller"


def test_question_file_no_admissions(tmp_path):
    """1.3: a dispatch with the question file, with no admission recorded to
    pair it, is ``no_asker`` (spike-bounds builds the store; the store of
    this fresh project holds none)."""
    root = _repo.make_project(tmp_path)
    request = tmp_path / "request.json"
    request.write_text(json.dumps(sup.spike_request("Dispatched question")))
    env = sup.marker_for(root, cwd=root)
    code, reply = sup.spike(root, "spike", "open", "--question-file", str(request),
                            "--json", environ=env)
    assert code == 1 and reply["reason"] == "no_asker", reply


@pytest.fixture
def admissions_module(monkeypatch):
    """A stand-in pairing on the real ``vsdd.hooks.admissions`` (the module
    is shipped since spike-bounds, so a whole-module stand-in under
    ``sys.modules`` would not be read): one type, two joined, ``None``."""
    from vsdd.hooks import admissions as admissions_lib

    module = types.SimpleNamespace(answer=None)

    def asker_types(project, *, session_id, agent_id):
        return module.answer

    monkeypatch.setattr(admissions_lib, "asker_types", asker_types)
    yield module


def test_question_file_stand_in(tmp_path, admissions_module, monkeypatch):
    """The promise of ``spike-bounds`` (2): one dispatcher type, two joined by
    ``+``, ``None`` refused."""
    root = _repo.make_project(tmp_path)
    request = tmp_path / "request.json"
    request.write_text(json.dumps(sup.spike_request("Dispatched question")))
    admissions_module.answer = ["vsdd-factory:implementer"]
    code, reply = sup.spike(root, "spike", "open", "--question-file", str(request),
                            "--json", environ=sup.marker_for(root, agent_id="a-one"))
    assert code == 0 and reply["entry"]["asker_type"] == "vsdd-factory:implementer"
    assert reply["entry"]["asker"] == "dispatch"
    admissions_module.answer = ["vsdd-factory:product-owner", "vsdd-factory:researcher"]
    code2, reply2 = sup.spike(root, "spike", "open", "--question-file", str(request),
                              "--json", environ=sup.marker_for(root, agent_id="a-two"))
    assert code2 == 0
    assert reply2["entry"]["asker_type"] == (
        "vsdd-factory:product-owner+vsdd-factory:researcher"
    )
    admissions_module.answer = None
    code3, reply3 = sup.spike(root, "spike", "open", "--question-file", str(request),
                              "--json", environ=sup.marker_for(root, agent_id="a-three"))
    assert code3 == 1 and reply3["reason"] == "no_asker"


def test_holdout_reader_walled(tmp_path):
    """D2 of widen/wave-3/spike-walled: an asker whose row does not deny
    holdout — the main session with the wall off — opens a walled entry at
    the second place; an implementer's earlier entry stayed at the first."""
    root = _repo.make_project(tmp_path)
    code, reply, _ = sup.open_step(root)  # the implementer denies holdout
    assert code == 0
    assert reply["entry"]["path"] == ".factory/spikes/SP-001.md"
    from tests.unit._repo import set_keys

    set_keys(root, "hooks", main_session_wall=False)
    run = sup.open_run(root, request="A person's question")
    env = sup.marker_for(root, cwd=root)
    code2, reply2 = sup.spike(root, "spike", "open", "--run", run["id"], "--json", environ=env)
    assert code2 == 0 and reply2["state"] == "opened", reply2
    assert reply2["entry"]["path"] == (
        ".factory/holdout/evaluations/_spikes/SP-002.md"
    ), reply2["entry"]["path"]


def test_hub_refused(tmp_path):
    """1.3 as built (plan widen/wave-4/hub-state.md 3.9, WR-hub-state-19): a
    step-asked spike of no name is the quick spike — it opens in the hub's
    own repository (HS-4); a NAMED spike's worktree is cut in the asking
    run's member, and a run of no member refuses ``repo_needed``
    (test_hub_state_misc.py::test_k_spike holds that leg)."""
    root = _repo.make_project(tmp_path)
    from tests.unit._repo import set_keys

    set_keys(root, "project", layout="hub")
    code, reply, _ = sup.open_step(root)
    assert code == 0 and reply["state"] == "opened", reply


def test_reopen_same_agent(tmp_path):
    """5.2: the same agent's open entry for the same question is the same
    entry; another agent gets its own."""
    root = _repo.make_project(tmp_path)
    code, reply, _ = sup.open_step(root)
    first = reply["entry"]["id"]
    code2, again, _ = sup.open_step(root)
    assert again["state"] == "opened" and again["entry"]["id"] == first
    code3, other, _ = sup.open_step(root, agent_id="a-second")
    assert other["entry"]["id"] != first


def test_quick_row_reopens_the_candidate(tmp_path, monkeypatch):
    """The row decision has one home (finding widen-registers-spikes-r3-C1-1):
    the ``open_quick`` row's outcome is ``reopen`` and ``spike open`` returns
    the entry ``_quick_row`` chose — no second search of the ledger re-decides
    behind it. Break: discarding the candidate for a re-derived one fails the
    stand-in below, and letting another agent's open entry take the
    ``open_quick`` row fails opn::cached_behind_stale_open (state opened)."""
    from vsdd.state import spikes as spikes_lib

    root = _repo.make_project(tmp_path)
    code, reply, run_id = sup.open_step(root)
    assert code == 0, reply
    first = reply["entry"]

    # The row contract: the own agent's open entry is the open_quick row and
    # its candidate; another agent's open entry takes the none row.
    entries = spikes_lib.spikes_list(root)
    state, candidate = spikes_lib._quick_row(
        entries, first["question"], first["asker"], {"agent_id": "a-runner"}
    )
    assert state == "open_quick" and candidate["id"] == first["id"]
    assert candidate["agent"] == "a-runner"
    state2, candidate2 = spikes_lib._quick_row(
        entries, first["question"], first["asker"], {"agent_id": "a-stranger"}
    )
    assert state2 == "none" and candidate2 is None
    assert spikes_lib._TRANSITIONS[("open_quick", "open")] == "reopen"

    # The command honours the row: a stand-in decision's candidate is returned
    # as the reopened entry, sessions and all, not replaced by a fresh look.
    planted = dict(first, sessions=[])
    monkeypatch.setattr(spikes_lib, "_quick_row", lambda *args: ("open_quick", planted))
    env = sup.marker_for(root, cwd=root)
    code2, again = sup.spike(root, "spike", "open", "--run", run_id,
                             "--step", first["asker"], "--json", environ=env)
    assert code2 == 0 and again["state"] == "opened", again
    assert again["entry"] == planted


def test_busy_then_retry(tmp_path):
    """5.1: a held ``flush.lock`` refuses ``busy`` with its remedy; the retry
    after the release opens."""
    import fcntl

    root = _repo.make_project(tmp_path)
    run_id, key = sup.prepare(root)
    env = sup.marker_for(root, cwd=root)
    lock = root / ".factory" / "local" / "flush.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    handle = open(lock, "a+")
    fcntl.flock(handle, fcntl.LOCK_EX)
    try:
        code, reply = sup.spike(root, "spike", "open", "--run", run_id, "--step", key,
                                "--json", environ=env)
        assert code == 1 and reply["reason"] == "busy"
        assert "run the same command again" in reply["error"]
    finally:
        fcntl.flock(handle, fcntl.LOCK_UN)
        handle.close()
    code2, reply2 = sup.spike(root, "spike", "open", "--run", run_id, "--step", key,
                              "--json", environ=env)
    assert code2 == 0 and reply2["state"] == "opened"


def test_invalid_config(tmp_path):
    """5.1: an invalid ``factory.toml`` is exit 2."""
    root = _repo.make_project(tmp_path)
    config = root / ".factory" / "factory.toml"
    config.write_text(config.read_text() + "\n[spikes]\nnonsense = 1\n", encoding="utf-8")
    code, reply, _ = sup.open_step(root)
    assert code == 2, reply


def test_policy_invalid(tmp_path, monkeypatch):
    """5.1: a missing walls table is exit 2, not a relaxed answer."""
    root = _repo.make_project(tmp_path)
    from vsdd.hooks import policy as policy_module

    def broken(name):
        raise OSError("the table is gone")

    monkeypatch.setattr(policy_module, "_policy", None)
    monkeypatch.setattr(policy_module, "_load_table", broken)
    run_id, key = sup.prepare(root)
    env = sup.marker_for(root, cwd=root)
    code, reply = sup.spike(root, "spike", "open", "--run", run_id, "--step", key,
                            "--json", environ=env)
    assert code == 2, reply


def test_bad_ref(tmp_path):
    """5.1: ``--ref -x``, ``a b``, ``x;y`` are ``bad_ref``; so is a
    well-formed ref that names nothing."""
    root = _repo.make_project(tmp_path)
    for bad in ("-x", "a b", "x;y", "nosuch-branch-name"):
        run_id, key = sup.prepare(root, f"question {bad}")
        env = sup.marker_for(root, cwd=root)
        code, reply = sup.spike(root, "spike", "open", "--run", run_id, "--step", key,
                                f"--ref={bad}", "--json", environ=env)
        assert code == 1 and reply["reason"] == "bad_ref", (bad, reply)


def test_cwd_git_fails(tmp_path):
    """5.1: git failing on the cwd refuses ``git``."""
    root = _repo.make_project(tmp_path)
    plain = tmp_path / "plain"
    plain.mkdir()
    env = sup.marker_for(root, cwd=plain)
    run_id, key = sup.prepare(root)
    code, reply = sup.spike(root, "spike", "open", "--run", run_id, "--step", key,
                            "--json", environ=env)
    assert code == 1 and reply["reason"] == "git", reply


def test_refused_finding(tmp_path):
    """A refusal of ``open`` carries a ``spike-finding`` with verdict
    ``refused``, its answer the reason and message, and no entry (3.1's
    refused row; finding WR-registers-spikes-6, part 3)."""
    root = _repo.make_project(tmp_path)
    run = sup.open_run(root, workflow="story", request="Not a spike run")
    env = sup.marker_for(root, cwd=root)
    code, reply = sup.spike(root, "spike", "open", "--run", run["id"], "--json", environ=env)
    assert code == 1 and reply["state"] == "refused"
    finding = reply["finding"]
    assert finding is not None and reply["entry"] is None
    errors = validate(finding, sup.REGISTRY["spike-finding.schema.json"], sup.REGISTRY)
    assert not errors, errors
    assert finding["verdict"] == "refused"
    assert reply["reason"] in finding["answer"]
    assert reply["error"] in finding["answer"]
    assert finding["cached"] is False
    assert finding["ledger_id"] == ""


def test_step_attempt(tmp_path):
    """P3SEAM-18 part 1: ``--step`` carries the attempt — attempt 2's own
    record is the one read, not attempt 1's (finding WR-registers-spikes-6,
    part 4)."""
    root = _repo.make_project(tmp_path)
    run = sup.open_run(root, request="Two attempts")
    sup.needs_spike_step(root, run["id"], "story/S-9.01/implement.1", "Attempt one question")
    sup.needs_spike_step(root, run["id"], "story/S-9.01/implement.2", "Attempt two question")
    env = sup.marker_for(root, cwd=root)
    code, reply = sup.spike(root, "spike", "open", "--run", run["id"],
                            "--step", "story/S-9.01/implement.2", "--json", environ=env)
    assert code == 0, reply
    assert reply["entry"]["question"] == "Attempt two question"
    assert reply["entry"]["asker"] == "story/S-9.01/implement.2"
    # Attempt 1's record is still there for its own runner:
    code2, reply2 = sup.spike(root, "spike", "open", "--run", run["id"],
                              "--step", "story/S-9.01/implement.1", "--json",
                              environ=sup.marker_for(root, agent_id="a-second", cwd=root))
    assert code2 == 0, reply2
    assert reply2["entry"]["question"] == "Attempt one question"


def test_option_sets(tmp_path):
    """Bad option sets are exit 2 (3.1's usage row; finding
    WR-registers-spikes-6, part 7): ``--name`` takes ``--run`` alone,
    ``--step`` needs ``--run``, one entrance is required, and
    ``--question-file`` takes no ``--run`` — the latter with a VALID
    spike-request file, so the option check is what refuses, not the file
    reader."""
    root = _repo.make_project(tmp_path)
    env = sup.marker_for(root, cwd=root)
    run = sup.open_run(root, request="Option sets")
    request = tmp_path / "request.json"
    request.write_text(json.dumps(sup.spike_request("Dispatched question")))
    bad_sets = (
        ["--run", run["id"], "--step", "story/S-9.01/implement.1", "--name", "mixed"],
        ["--run", run["id"], "--name", "solo", "--question-file", str(request)],
        ["--step", "story/S-9.01/implement.1"],
        [],
        ["--run", run["id"], "--question-file", str(request)],
    )
    for argv in bad_sets:
        code, reply = sup.spike(root, "spike", "open", *argv, "--json", environ=env)
        assert code == 2, (argv, reply)
    # The refusal of --run with --question-file is the option check's own
    # (finding WR-registers-spikes-6, part 7; break: delete the refusal, which
    # leaves the no_asker of the missing admissions as the only answer):
    code_q, reply_q = sup.spike(root, "spike", "open", "--run", run["id"],
                                "--question-file", str(request), "--json", environ=env)
    assert code_q == 2, reply_q
    assert reply_q["ok"] is False
    assert "takes no --run" in reply_q["error"], reply_q
    assert spikes_list_count(root) == 0


def test_worktree_field(tmp_path):
    """D15: a linked worktree's root, a directory inside it, the project root
    and ``.factory`` each land as the entry's ``worktree`` says."""
    from tests.unit._repo import _git
    from vsdd.state import gitrun

    root = _repo.make_project(tmp_path)
    head = gitrun.git(root, "rev-parse", "develop").strip()
    _git(root, "worktree", "add", "-q", "-b", "platform/wt", str(tmp_path / "wt"), head)
    run_id, key = sup.prepare(root)
    env = sup.marker_for(root, cwd=tmp_path / "wt")
    code, reply = sup.spike(root, "spike", "open", "--run", run_id, "--step", key,
                            "--json", environ=env)
    entry = reply["entry"]
    wt_top = (tmp_path / "wt").resolve()
    project_root = root.resolve()
    if wt_top.is_relative_to(project_root):
        expected = wt_top.relative_to(project_root).as_posix()
    else:
        expected = wt_top.as_posix()
    assert entry["worktree"] == expected, entry["worktree"]
    # A directory inside it resolves to the worktree's root:
    deep = tmp_path / "wt" / "sub"
    deep.mkdir()
    env2 = sup.marker_for(root, cwd=deep)
    run2, key2 = sup.prepare(root, "Second question")
    code2, reply2 = sup.spike(root, "spike", "open", "--run", run2, "--step", key2,
                              "--json", environ=env2)
    assert reply2["entry"]["worktree"] == expected
    # The project root and .factory record "":
    env3 = sup.marker_for(root, cwd=root)
    run3, key3 = sup.prepare(root, "Third question")
    code3, reply3 = sup.spike(root, "spike", "open", "--run", run3, "--step", key3,
                              "--json", environ=env3)
    assert reply3["entry"]["worktree"] == ""
    env4 = sup.marker_for(root, cwd=root / ".factory")
    run4, key4 = sup.prepare(root, "Fourth question")
    code4, reply4 = sup.spike(root, "spike", "open", "--run", run4, "--step", key4,
                              "--json", environ=env4)
    assert reply4["entry"]["worktree"] == ""
    # A directory under .factory is still the main checkout (the resolved
    # comparison of finding WR-registers-spikes-4):
    factory_deep = root / ".factory" / "local"
    factory_deep.mkdir(exist_ok=True)
    env5 = sup.marker_for(root, cwd=factory_deep)
    run5, key5 = sup.prepare(root, "Fifth question")
    code5, reply5 = sup.spike(root, "spike", "open", "--run", run5, "--step", key5,
                              "--json", environ=env5)
    assert reply5["entry"]["worktree"] == "", reply5["entry"]["worktree"]
    # A directory of the main checkout records "" too — no '.' and no value
    # spike_entry could match a stranger to:
    src = root / "src"
    src.mkdir(exist_ok=True)
    env6 = sup.marker_for(root, cwd=src)
    run6, key6 = sup.prepare(root, "Sixth question")
    code6, reply6 = sup.spike(root, "spike", "open", "--run", run6, "--step", key6,
                              "--json", environ=env6)
    assert reply6["entry"]["worktree"] == "", reply6["entry"]["worktree"]
    # The step worktree inside the root (probe round 8, ledger PR8-2) is
    # stored relative, not absolute:
    inside = root / ".claude" / "worktrees" / "wf_run-1"
    inside.mkdir(parents=True)
    _git(root, "worktree", "add", "-q", "-b", "wf/run-1", str(inside), head)
    env7 = sup.marker_for(root, cwd=inside)
    run7, key7 = sup.prepare(root, "Seventh question")
    code7, reply7 = sup.spike(root, "spike", "open", "--run", run7, "--step", key7,
                              "--json", environ=env7)
    assert reply7["entry"]["worktree"] == ".claude/worktrees/wf_run-1", (
        reply7["entry"]["worktree"]
    )
    # A symlinked spelling of the root is the root:
    link = tmp_path / "root-link"
    try:
        link.symlink_to(root, target_is_directory=True)
    except OSError:
        pass  # a filesystem without symlinks keeps the other proofs
    else:
        env8 = sup.marker_for(root, cwd=link)
        run8, key8 = sup.prepare(root, "Eighth question")
        code8, reply8 = sup.spike(root, "spike", "open", "--run", run8, "--step", key8,
                                  "--json", environ=env8)
        assert reply8["entry"]["worktree"] == "", reply8["entry"]["worktree"]
        _ = code8
        # The project root passed through the link, the marker cwd at the
        # link: git sees one resolved worktree, so the field stays "" (finding
        # WR-registers-spikes-4; break: compare the unresolved toplevel with
        # the unresolved root and state directory).
        env9 = sup.marker_for(root, agent_id="a-ninth", cwd=link)
        run9, key9 = sup.prepare(root, "Ninth question")
        code9, reply9 = sup.spike(link, "spike", "open", "--run", run9, "--step", key9,
                                  "--json", environ=env9)
        assert code9 == 0, reply9
        assert reply9["entry"]["worktree"] == "", reply9["entry"]["worktree"]
    # spike_entry matches the recorded relative worktree, resolved:
    from vsdd.state import spikes as spikes_lib

    found = spikes_lib.spike_entry(root, "a-stranger", str(inside))
    assert found is not None and found["worktree"] == ".claude/worktrees/wf_run-1"
    _ = code, code2, code3, code4, code5, code6, code7


def test_no_agent_type(tmp_path, monkeypatch):
    """A ``needs_spike`` record that carries no agent type is refused
    ``no_asker`` (finding WR-registers-spikes-10, part 4; break: fall back to
    ``main``) — the runner's word establishes nothing, and an asker whose row
    is unreadable is no asker. The step store's schema demands a non-empty
    ``agent_type``, so the record the open reads is blanked at the read seam,
    the one spelling a hook of an older writer could leave."""
    from vsdd.config import load
    from vsdd.state import spikes as spikes_lib
    from vsdd.state import steps as steps_store

    root = _repo.make_project(tmp_path)
    run_id, key = sup.prepare(root, "No type question")
    real_step_read = steps_store.step_read

    def without_type(project, run, step_key):
        record = real_step_read(project, run, step_key)
        if record is None:
            return record
        return {**record, "agent_type": ""}

    monkeypatch.setattr(steps_store, "step_read", without_type)
    with pytest.raises(Exception) as raised:
        spikes_lib.spike_open(
            root, run_id=run_id, step=key, question_file=None, name="", ref="",
            asker_type="", config=load(root / ".factory" / "factory.toml"),
            marker={"agent_id": "a-one", "session_id": "sess-type", "cwd": str(root)},
        )
    assert raised.value.code == "no_asker", raised.value
    assert "agent type" in str(raised.value)


class _BrokenAdmissionsFinder:
    """A meta-path finder whose import of the admissions module fails one
    dependency short: the message names a sibling, not the module. The import
    itself is the failing step, as the guard of finding
    WR-registers-spikes-11 holds (finding WR-spike-bounds-5: a patch of the
    module's attribute sat outside the guard and guarded nothing)."""

    def find_spec(self, fullname, path=None, target=None):
        if fullname == "vsdd.hooks.admissions":
            return importlib.machinery.ModuleSpec(fullname, self)
        return None

    def create_module(self, spec):
        return None  # default module creation

    def exec_module(self, module):
        raise ModuleNotFoundError("No module named 'vsdd.hooks.admissions_pairing'")


def test_admissions_broken(tmp_path, monkeypatch):
    """A pairing whose import fails for another reason is not ``no_asker``:
    only the module's ABSENCE maps, and a broken import propagates (finding
    WR-registers-spikes-11; break: map every ImportError whose name or
    message mentions the module)."""
    import sys

    from vsdd.config import load
    from vsdd.state import spikes as spikes_lib

    root = _repo.make_project(tmp_path)
    saved = sys.modules.get("vsdd.hooks.admissions")
    finder = _BrokenAdmissionsFinder()
    monkeypatch.setattr(sys, "meta_path", [finder, *sys.meta_path])
    # the import must fail in the import system, so the parent package's
    # attribute goes too: `from ..hooks import admissions` prefers the
    # attribute of a module another test already imported
    import vsdd.hooks

    monkeypatch.delitem(sys.modules, "vsdd.hooks.admissions", raising=False)
    monkeypatch.delattr(vsdd.hooks, "admissions", raising=False)
    request = tmp_path / "request.json"
    request.write_text(json.dumps(sup.spike_request("Broken admissions question")))
    try:
        with pytest.raises(ImportError):
            spikes_lib.spike_open(
                root, run_id="", step="", question_file={"question": "Broken admissions"},
                name="", ref="", asker_type="",
                config=load(root / ".factory" / "factory.toml"),
                marker={"agent_id": "a-one", "session_id": "sess-broken", "cwd": str(root)},
            )
    finally:
        # restore the real module for the readers of the same process (the
        # finder stands only while this test runs)
        if saved is not None:
            sys.modules["vsdd.hooks.admissions"] = saved
        importlib.invalidate_caches()


def test_git_outside_lock(tmp_path, monkeypatch):
    """5.2 (finding WR-registers-spikes-12): no spike command runs git while
    the ``flush.lock`` is held — over a quick open, an open ``--name`` on an
    adopted worktree and on an absent one (whose remedy text is computed
    before the lock, with and without the branch already in the repository),
    a record and a close. Break: read the cwd's worktree, the remedy text or
    the ref inside the lock."""
    from tests.unit._repo import _git
    from vsdd.state import gitrun
    from vsdd.state import store as store_module

    root = _repo.make_project(tmp_path)
    head = gitrun.git(root, "rev-parse", "develop").strip()
    _git(root, "worktree", "add", "-q", "-b", "spike/sure",
         str(root / ".worktrees" / "spike-sure"), head)
    original = store_module.git

    def checked(cwd, *args, **kwargs):
        held = [key for key in store_module._held_locks if key[0].endswith("flush.lock")]
        assert not held, f"git ran under the flush.lock: {held}: {args}"
        return original(cwd, *args, **kwargs)

    monkeypatch.setattr(store_module, "git", checked)
    run_id, key = sup.prepare(root, "Guarantee question")
    env = sup.marker_for(root, cwd=root)
    code, reply = sup.spike(root, "spike", "open", "--run", run_id, "--step", key,
                            "--json", environ=env)
    assert code == 0 and reply["state"] == "opened", reply
    # A named open on an adopted worktree:
    named_run = sup.open_run(root, request="Guaranteed named")
    code2, reply2 = sup.spike(root, "spike", "open", "--run", named_run["id"],
                              "--name", "sure", "--json", environ=env)
    assert code2 == 0 and reply2["state"] == "opened", reply2
    # A named open whose worktree is absent: the creator is built
    # (survey-upkeep 3.5, worktrees.create_spike), so the worktree is made
    # at the stored ref — outside the lock, the guard above still holds
    # (the pre-check's remedy text, WR-registers-spikes-12, is computed
    # before the lock and is now answered only when no creator exists).
    absent_run = sup.open_run(root, request="Absent worktree")
    code5, reply5 = sup.spike(root, "spike", "open", "--run", absent_run["id"],
                              "--name", "absent", "--json", environ=env)
    assert code5 == 0 and reply5["state"] == "opened", reply5
    assert (root / ".worktrees" / "spike-absent" / ".git").exists()
    # The branch already in the repository: the worktree is made at the
    # branch, still with no git under the lock.
    _git(root, "branch", "spike/branched", head)
    branched_run = sup.open_run(root, request="Branched worktree")
    code6, reply6 = sup.spike(root, "spike", "open", "--run", branched_run["id"],
                              "--name", "branched", "--json", environ=env)
    assert code6 == 0 and reply6["state"] == "opened", reply6
    assert (root / ".worktrees" / "spike-branched" / ".git").exists()
    # A record of the quick entry:
    finding_path = tmp_path / "finding.json"
    finding_path.write_text(json.dumps(
        sup.finding("Guarantee question", ledger_id=reply["entry"]["id"])))
    code3, reply3 = sup.spike(root, "spike", "record", "--id", reply["entry"]["id"],
                              "--json-file", str(finding_path), "--json", environ=env)
    assert code3 == 0 and reply3["state"] == "recorded", reply3
    # A close of the named spike:
    close_path = tmp_path / "close.json"
    close_path.write_text(json.dumps(
        sup.finding("The mission", verdict="answered", answer="met")))
    code4, reply4 = sup.spike(root, "spike", "close", "--name", "sure",
                              "--json-file", str(close_path), "--json", environ=env)
    assert code4 == 0 and reply4["state"] == "closed", reply4
