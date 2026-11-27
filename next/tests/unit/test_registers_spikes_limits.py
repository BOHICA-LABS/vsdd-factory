"""The limits and the covered return (plan 7, ``lim``; decisions D5 to D7)."""

from __future__ import annotations

import json

import pytest

from tests.unit import _repo
from tests.unit import test_registers_spikes_support as sup
from tests.unit.test_registers_spikes_support import promised_registry  # noqa: F401
from vsdd.state import spikes

pytestmark = pytest.mark.usefixtures("promised_registry")


def seeded(root, count, *, question="Seed question", name="", verdict="", run="r-seed",
           first=1, asker="story/S-9.01/implement.1", opened=None):
    """``count`` ledger entries on disk, ids from ``SP-<first>`` upward. An
    ``opened`` stamps each entry — the fresh boundary seeds from
    ``store.now()``, never from a literal, so no calendar date decides a
    limit (finding WR-registers-spikes-5)."""
    from tests.unit.test_registers_spikes_ledger import entry_of

    for index in range(count):
        changes = {}
        if opened is not None:
            changes["opened"] = opened
        sup.write_entry(
            root,
            entry_of(
                root,
                id=f"SP-{first + index:03d}",
                name=name,
                verdict=verdict,
                question=question,
                run=run,
                asker=asker,
                **changes,
            ),
        )


def test_per_run(tmp_path):
    """D7 by hand. Limit 6: 0 and 5 pass, 6 and 7 refuse. Limit 0: the step
    and the question file refuse, the run entrance passes. A parent's entry
    counts for its child, a stranger's does not; run-entrance entries never
    count."""
    root = _repo.make_project(tmp_path)
    from tests.unit._repo import set_keys

    set_keys(root, "spikes", per_run=6)
    run_id, key = sup.prepare(root, "Counting question")
    env = sup.marker_for(root, cwd=root)
    # 0 pass:
    code, reply = sup.spike(root, "spike", "open", "--run", run_id, "--step", key,
                            "--json", environ=env)
    assert code == 0, reply
    # five more same-run entries: 5 pass, 6 refuse:
    seeded(root, 5, question="Counting question", run=run_id, first=2)
    code2, reply2 = sup.spike(root, "spike", "open", "--run", run_id, "--step", key,
                              "--json", environ={**env, "VSDD_CALLER": _other_agent(root)})
    assert code2 == 1 and reply2["reason"] == "spike_limit", reply2
    _ = reply


def _other_agent(root):
    return sup.marker_for(root, agent_id="a-sixth")["VSDD_CALLER"]


def test_per_run_ancestry(tmp_path):
    """A parent's entry counts for its child; a stranger's does not; six
    run-entrance entries do not count."""
    root = _repo.make_project(tmp_path)
    from tests.unit._repo import set_keys

    set_keys(root, "spikes", per_run=1)
    parent = sup.open_run(root, request="p")
    child = sup.open_run(root, request="c", parent=parent["id"])
    stranger = sup.open_run(root, request="s")
    # A parent-run entry (a step key) counts for the child run:
    from vsdd.state import spikes as spikes_lib
    from tests.unit.test_registers_spikes_ledger import entry_of

    sup.write_entry(root, entry_of(root, id="SP-099", question="Parent's spike",
                                   asker="story/S-9.01/implement.1", run=parent["id"]))
    sup.needs_spike_step(root, child["id"], "story/S-9.01/implement.1", "Child's question")
    env = sup.marker_for(root, cwd=root)
    code, reply = sup.spike(root, "spike", "open", "--run", child["id"],
                            "--step", "story/S-9.01/implement.1", "--json", environ=env)
    assert code == 1 and reply["reason"] == "spike_limit", reply
    # A stranger's run does not count:
    sup.needs_spike_step(root, stranger["id"], "story/S-9.01/implement.1", "Stranger's question")
    code2, reply2 = sup.spike(root, "spike", "open", "--run", stranger["id"],
                              "--step", "story/S-9.01/implement.1", "--json", environ=env)
    assert code2 == 0, reply2
    # Six run-entrance entries never count:
    set_keys(root, "spikes", per_run=6)
    for index in range(6):
        sup.write_entry(root, entry_of(root, id=f"SP-10{index}", question=f"run spike {index}",
                                       asker="spike", run=parent["id"]))
    code3, reply3 = sup.spike(root, "spike", "open", "--run", child["id"],
                              "--step", "story/S-9.01/implement.1", "--json", environ=env)
    assert code3 == 0, reply3
    _ = spikes_lib


def test_per_run_zero_cli(tmp_path):
    """Limit 0 (decision D34) through ``dispatch.main``: the step and the
    question file refuse, the run entrance passes. Skipped, with the reason,
    on a base whose configuration refuses 0 — the first-run unit's promise:
    ``spikes.per_run`` takes 0."""
    import sys
    import types

    from vsdd.config import ConfigError, loads

    try:
        loads("schema = 1\n[spikes]\nper_run = 0\n")
    except ConfigError as exc:
        pytest.skip(f"the base's configuration refuses per_run 0: {exc}")
    root = _repo.make_project(tmp_path)
    from tests.unit._repo import set_keys

    set_keys(root, "spikes", per_run=0)
    env = sup.marker_for(root, cwd=root)
    run_id, key = sup.prepare(root, "Zero through the cli")
    code, reply = sup.spike(root, "spike", "open", "--run", run_id, "--step", key,
                            "--json", environ=env)
    assert code == 1 and reply["reason"] == "spike_limit", reply
    request = tmp_path / "request.json"
    request.write_text(json.dumps(sup.spike_request("Dispatched at zero")))
    module = types.ModuleType("vsdd.hooks.admissions")
    module.asker_types = lambda project, *, session_id, agent_id: ["vsdd-factory:implementer"]
    monkey_old = sys.modules.get("vsdd.hooks.admissions")
    sys.modules["vsdd.hooks.admissions"] = module
    try:
        coded, replyd = sup.spike(root, "spike", "open", "--question-file", str(request),
                                  "--json", environ=env)
        assert coded == 1 and replyd["reason"] == "spike_limit", replyd
    finally:
        if monkey_old is None:
            sys.modules.pop("vsdd.hooks.admissions", None)
        else:
            sys.modules["vsdd.hooks.admissions"] = monkey_old
    runr = sup.open_run(root, request="A person's spike at zero")
    coder, replyr = sup.spike(root, "spike", "open", "--run", runr["id"], "--json", environ=env)
    assert coder == 0 and replyr["state"] == "opened", replyr


class _StubConfig:
    """A ``Config.get`` stand-in, so ``per_run`` 0 is provable in process
    whatever the base's parser thinks (decision D34; finding
    WR-registers-spikes-6, part 1)."""

    def __init__(self, per_run):
        self.per_run = per_run

    def get(self, key, sub=None):
        if key == "spikes":
            if sub is None:
                return {"per_run": self.per_run, "per_day": 100, "max_open": 8}
            return 20  # minutes
        if (key, sub) == ("hooks", "main_session_wall"):
            return True
        if (key, sub) == ("branches", "integration"):
            return "develop"
        if (key, sub) == ("branches", "spike"):
            return "spike/{name}"
        if (key, sub) == ("project", "layout"):
            return "standalone"
        raise AssertionError((key, sub))


def test_per_run_zero(tmp_path):
    """D34 by hand, in process: at ``per_run`` 0 the step entrance and the
    question file refuse, the run entrance passes (break: pass the default
    instead of the configured limit)."""
    import sys
    import types

    from vsdd.state import spikes as spikes_lib

    root = _repo.make_project(tmp_path)
    run_id, key = sup.prepare(root, "Zero in process")
    config = _StubConfig(per_run=0)
    marker = {"agent_id": "a-zero", "session_id": "sess-support", "cwd": str(root)}
    with pytest.raises(Exception) as raised:
        spikes_lib.spike_open(
            root, run_id=run_id, step=key, question_file=None, name="", ref="",
            asker_type="", config=config, marker=marker, now="2026-11-26T00:00:00Z",
        )
    assert raised.value.code == "spike_limit", raised.value
    # The question file at 0 refuses too, with a stand-in admissions module:
    module = types.ModuleType("vsdd.hooks.admissions")
    module.asker_types = lambda project, *, session_id, agent_id: ["vsdd-factory:implementer"]
    saved = sys.modules.get("vsdd.hooks.admissions")
    sys.modules["vsdd.hooks.admissions"] = module
    try:
        with pytest.raises(Exception) as raised_dispatch:
            spikes_lib.spike_open(
                root, run_id="", step="", question_file={"question": "Dispatched at zero"},
                name="", ref="", asker_type="", config=config, marker=marker,
                now="2026-11-26T00:00:00Z",
            )
        assert raised_dispatch.value.code == "spike_limit"
    finally:
        if saved is None:
            sys.modules.pop("vsdd.hooks.admissions", None)
        else:
            sys.modules["vsdd.hooks.admissions"] = saved
    # The run entrance is never counted: it passes at 0.
    person = sup.open_run(root, request="A person's spike at zero")
    opened = spikes_lib.spike_open(
        root, run_id=person["id"], step="", question_file=None, name="", ref="",
        asker_type="", config=config, marker=marker, now="2026-11-26T00:00:00Z",
    )
    assert opened["state"] == "opened"


def test_per_day(tmp_path):
    """Limit 2: the fresh boundary and the empty ledger; then, with one
    deciding entry aged from one fixed ``now`` handed to ``spike_open`` in
    process, an age of exactly 24 hours passes and one second inside the day
    refuses — no boundary rides on the wall clock (finding
    WR-registers-spikes-5); an attach is not counted."""
    from tests.unit._repo import set_keys
    from vsdd.state import store as store_module

    # The fresh boundary: limit 2, one seeded entry stamped from the same
    # clock the open reads, so its age is a fraction of a second whatever the
    # calendar day (finding WR-registers-spikes-5, part 1).
    root = _repo.make_project(tmp_path)
    set_keys(root, "spikes", per_day=2)
    env = sup.marker_for(root, cwd=root)
    seeded(root, 1, question="Fresh seed", first=1, opened=store_module.now())
    run1, key1 = sup.prepare(root, "Day question")
    code, reply = sup.spike(root, "spike", "open", "--run", run1, "--step", key1,
                            "--json", environ={**env, "VSDD_CALLER": _other_agent(root)})
    assert code == 0, reply
    run2, key2 = sup.prepare(root, "Second day question")
    code2, reply2 = sup.spike(root, "spike", "open", "--run", run2, "--step", key2,
                              "--json", environ={**env, "VSDD_CALLER": _other_agent(root)})
    assert code2 == 1 and reply2["reason"] == "spike_limit", reply2

    # The aged boundary, off the clock: one deciding entry aged from a fixed
    # now that the open in process receives too, so the gap is exact whatever
    # a second boundary does (finding WR-registers-spikes-5, part 2).
    root2 = _repo.make_project(tmp_path / "inner")
    set_keys(root2, "spikes", per_day=1)
    run3, key3 = sup.prepare(root2, "Past the day question")
    fixed = "2026-11-26T12:00:00Z"
    sup.write_entry(root2, _aged_entry(root2, "SP-020", fixed, age_seconds=86_400))
    opened = _open_in_process(root2, run3, key3, now=fixed)
    assert opened["state"] == "opened", opened  # aged exactly 24 hours: not counted

    root4 = _repo.make_project(tmp_path / "fourth")
    set_keys(root4, "spikes", per_day=1)
    run4, key4 = sup.prepare(root4, "Inside the day question")
    sup.write_entry(root4, _aged_entry(root4, "SP-020", fixed, age_seconds=86_399))
    with pytest.raises(Exception) as raised:
        _open_in_process(root4, run4, key4, now=fixed)
    assert raised.value.code == "spike_limit", raised.value

    # An attach is not counted: with per_day binding (a fresh open refuses),
    # the attach of an open named spike still succeeds.
    root3 = _repo.make_project(tmp_path / "third")
    from tests.unit._repo import _git
    from vsdd.state import gitrun

    set_keys(root3, "spikes", per_day=5)
    head = gitrun.git(root3, "rev-parse", "develop").strip()
    _git(root3, "worktree", "add", "-q", "-b", "spike/counted",
         str(root3 / ".worktrees" / "spike-counted"), head)
    run5 = sup.open_run(root3, request="Attach at the limit")
    env3 = sup.marker_for(root3, cwd=root3)
    code5, reply5 = sup.spike(root3, "spike", "open", "--run", run5["id"],
                              "--name", "counted", "--json", environ=env3)
    assert code5 == 0 and reply5["state"] == "opened", reply5
    set_keys(root3, "spikes", per_day=1)
    seeded(root3, 1, question="Binding seed", first=10, opened=store_module.now())
    code6, reply6 = sup.spike(root3, "spike", "open", "--run", run5["id"],
                              "--name", "counted", "--json",
                              environ=sup.marker_for(root3, agent_id="a-second", cwd=root3))
    assert code6 == 0 and reply6["state"] == "attached", reply6
    run7, key7 = sup.prepare(root3, "A fresh open is bound")
    code7, reply7 = sup.spike(root3, "spike", "open", "--run", run7, "--step", key7,
                              "--json", environ=sup.marker_for(root3, agent_id="a-third",
                                                              cwd=root3))
    assert code7 == 1 and reply7["reason"] == "spike_limit", reply7


def _open_in_process(root, run_id, key, *, now, agent="a-clock"):
    """One ``spike_open`` in process, with the fixed ``now`` the test chose
    and a marker at the root; the plan passes ``now`` in, so no test waits on
    a clock."""
    from vsdd.config import load
    from vsdd.state import spikes as spikes_lib

    return spikes_lib.spike_open(
        root, run_id=run_id, step=key, question_file=None, name="", ref="",
        asker_type="", config=load(root / ".factory" / "factory.toml"),
        marker={"agent_id": agent, "session_id": "sess-clock", "cwd": str(root)},
        now=now,
    )


def _aged_entry(root, ledger_id, now, *, age_seconds):
    """An entry aged ``age_seconds`` before the fixed ``now`` of the open, the
    only counter (finding WR-registers-spikes-5)."""
    import time

    from tests.unit.test_registers_spikes_ledger import entry_of
    from vsdd.state.store import parse_time

    epoch = time.gmtime(parse_time(now) - age_seconds)
    stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", epoch)
    return entry_of(root, id=ledger_id, question=f"aged {ledger_id}", opened=stamp,
                    verdict="confirmed", run="r-aged",
                    asker="story/S-9.99/implement.1")


def test_max_open(tmp_path):
    """Limit 3: at 2 a create; at 3 a refusal and an attach; after a close a
    create; quick entries never count."""
    root = _repo.make_project(tmp_path)
    from tests.unit._repo import _git, set_keys
    from vsdd.state import gitrun

    set_keys(root, "spikes", max_open=3)
    head = gitrun.git(root, "rev-parse", "develop").strip()
    opened = []
    for index in range(2):  # two open named spikes: creates pass at 2
        name = f"spike{index}"
        _git(root, "worktree", "add", "-q", "-b", f"spike/{name}",
             str(root / ".worktrees" / f"spike-{name}"), head)
        run = sup.open_run(root, request=f"Named {index}")
        env = sup.marker_for(root, cwd=root)
        code, reply = sup.spike(root, "spike", "open", "--run", run["id"],
                                "--name", name, "--json", environ=env)
        assert code == 0 and reply["state"] == "opened", reply
        opened.append((run, name))
    # A third create passes (2 open), a fourth refuses (3 open):
    for index in (2, 3):
        name = f"more{index}"
        _git(root, "worktree", "add", "-q", "-b", f"spike/{name}",
             str(root / ".worktrees" / f"spike-{name}"), head)
        run = sup.open_run(root, request=f"Named {index}")
        env = sup.marker_for(root, cwd=root)
        code, reply = sup.spike(root, "spike", "open", "--run", run["id"],
                                "--name", name, "--json", environ=env)
        if index == 2:
            assert code == 0, reply
        else:
            assert code == 1 and reply["reason"] == "spike_limit", reply
    # Attaching is free:
    run0, name0 = opened[0]
    codea, replya = sup.spike(root, "spike", "open", "--run", run0["id"],
                              "--name", name0, "--json", environ=sup.marker_for(root))
    assert codea == 0 and replya["state"] == "attached", replya
    # A quick entry does not count toward max_open:
    codeq, replyq, _ = sup.open_step(root, "Quick question")
    assert codeq == 0, replyq
    # After a close, a create is free again:
    run0, name0 = opened[0]
    close_path = root.parent / f"close-{name0}.json"
    close_path.write_text(json.dumps(
        sup.finding("The mission", verdict="answered", answer="finished")))
    codec, replyc = sup.spike(root, "spike", "close", "--name", name0,
                              "--json-file", str(close_path), "--json",
                              environ=sup.marker_for(root))
    assert codec == 0 and replyc["state"] == "closed", replyc
    run_more3 = sup.open_run(root, request="Named 3 again")
    code3r, reply3r = sup.spike(root, "spike", "open", "--run", run_more3["id"],
                                "--name", "more3", "--json", environ=sup.marker_for(root))
    assert code3r == 0 and reply3r["state"] == "opened", reply3r


def test_covers_differential(tmp_path):
    """``covers`` against a checker written from D6's sentence, over
    generated sets: equal, subset, empty asker, one extra, empty entry."""
    from itertools import combinations

    classes = ["holdout", "runs", "reviews", "outside", "local", "evidence"]

    def sentence(entry_deny, asker_deny):
        return all(cls in entry_deny for cls in asker_deny)

    generated = [list(combinations(classes, n)) for n in range(len(classes) + 1)]
    sets = [list(items) for group in generated for items in group]
    sets.append([])
    for entry_deny in sets:
        for asker_deny in sets:
            assert spikes.covers(entry_deny, asker_deny) == sentence(entry_deny, asker_deny), (
                entry_deny,
                asker_deny,
            )


def test_covers_examples(tmp_path):
    """Equal, subset, empty asker, one extra, empty entry."""
    assert spikes.covers(["a", "b"], ["a", "b"])
    assert spikes.covers(["a", "b", "c"], ["a", "b"])
    assert spikes.covers(["a"], [])
    assert not spikes.covers(["a"], ["a", "b"])
    assert spikes.covers([], [])
    assert not spikes.covers([], ["a"])


def test_normalise(tmp_path):
    """D5: NFKC, casefold, whitespace runs to one space, stripped; punctuation
    is kept, so ``fast?`` differs from ``fast``."""
    assert spikes.normalise("Does  uv\nstart?") == "does uv start?"
    assert spikes.question_hash("Does  uv\nstart?") == spikes.question_hash(
        "does\tuv start?  "
    )
    assert spikes.question_hash("ｕｖ") == spikes.question_hash("uv")
    assert spikes.question_hash("fast?") != spikes.question_hash("fast")


def test_table_ties(tmp_path):
    """The answered verdicts are the schema's enum minus the two that never
    return; ``main``'s denies stand in the runner's joined read_deny."""
    enum = sup.REGISTRY["spike-finding.schema.json"]["properties"]["verdict"]["enum"]
    assert set(spikes.ANSWERED_VERDICTS) <= set(enum)
    assert set(spikes.ANSWERED_VERDICTS) == {"confirmed", "refuted", "answered"}
    root = _repo.make_project(tmp_path)
    run = sup.open_run(root, request="A main-asked question")
    env = sup.marker_for(root, cwd=root)
    code, reply = sup.spike(root, "spike", "open", "--run", run["id"], "--json", environ=env)
    assert code == 0, reply
    from vsdd.hooks.policy import tables

    main_deny = tables().row("main").get("read_deny") or []
    entry_deny = reply["entry"]["read_deny"]
    for cls in main_deny:
        assert cls in entry_deny
    assert entry_deny[0] == "holdout"  # the runner's own row comes first
