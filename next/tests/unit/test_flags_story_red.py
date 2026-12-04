"""The red gate's flags half (plan section 7, ``red``): the clauses of 3.2 at
the red gate, the share (D2, s3), the acceptance paths and the withdrawal."""

from __future__ import annotations

import subprocess

from tests.unit import flags_story_project as world
from vsdd.flags import story_checks as SCK
from vsdd.gates.junit import Case


def _gate(tmp_path, monkeypatch, *, change="", base_back=0, story=None):
    """The flags Gate of the admitted story, over its worktree as it stands.
    ``base_back`` sets the base some commits before the head, so the story's
    own commit is the diff the added-line clauses read."""
    root, run = world.make_project(tmp_path)
    if change:
        world.give_story_flag(root, story or world.STORY, world.KEY, change=change)
    tree = world.worktree_of(root)
    head = _head(tree)
    base = head
    for _ in range(base_back):
        base = _git_parent(tree, base)
    spec = {
        "story": story or world.STORY,
        "head": head,
        "base": base,
        "cycle": "c-1",
        "worktree": tree,
        "config": _config(root),
    }
    gate = SCK.Gate(root, spec, since="", suite=None, command=None, base_cases=None,
                    base_tree=None)
    return root, gate


def _git_parent(tree, head):
    import subprocess as sp

    done = sp.run(["git", "rev-parse", f"{head}~1"], cwd=tree, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def _head(tree):
    done = subprocess.run(["git", "rev-parse", "HEAD"], cwd=tree, capture_output=True, text=True)
    return done.stdout.strip()


def _config(root):
    from vsdd.config import load

    return load(root / ".factory" / "factory.toml")


def _cases(*specs):
    out = []
    for name, passed in specs:
        out.append((Case(identity=name, classname="t", name=name, failed=not passed), "t.py"))
    return out


def test_behind_passes(tmp_path, monkeypatch):
    root, gate = _gate(tmp_path, monkeypatch)
    world.red_world(root)
    counted = _cases(
        ("tests.test_checkout_flags.TestCheckoutV2.test_flag_on_checkout_v2", False),
        ("tests.test_checkout_flags.TestCheckoutV2.test_ac2__flag_off_checkout_v2", True),
        ("tests.test_checkout_flags.TestCheckoutV2.test_ac2__flag_default_checkout_v2", True),
        ("tests.test_checkout_flags.TestCheckoutV2.test_bill_always", False),
    )
    head_cases = {case.identity: case for case, _f in counted}
    early = gate.red(head_cases, set(), counted, [], [])
    assert early is None
    lines = "\n".join(gate.failures)
    assert "no new test" not in lines, lines
    assert "does not pass in the state off" not in lines, lines
    twins = {identity: case for identity, case in (
        (case.identity, case) for case, _f in gate.counted
    )}
    off = [case.exempt for identity, case in twins.items() if "flag_off_" in identity]
    default = [case.exempt for identity, case in twins.items() if "flag_default_" in identity]
    on = [case.exempt for identity, case in twins.items() if "flag_on_" in identity]
    assert off == [True] and default == [True] and on == [False]


def test_clauses(tmp_path, monkeypatch):
    """s1, s2 and s4 by the gate's own lines; the accepted twin is
    ``test_behind_passes``."""
    root, gate = _gate(tmp_path, monkeypatch)
    counted = _cases(
        ("tests.test_checkout_flags.TestCheckoutV2.test_ac2__flag_off_checkout_v2", False),
        ("tests.test_checkout_flags.TestCheckoutV2.test_bill_always", True),
        ("tests.test_checkout_flags.TestCheckoutV2.test_off_nameless_flag_off_checkout_v2", True),
    )
    gate.red({}, set(), counted, [], [])
    lines = "\n".join(gate.failures)
    assert "no new test in the state on" in lines  # s1
    assert "no new test in the state default" in lines  # s1
    assert "does not pass in the state off" in lines  # s2
    assert "names no criterion" in lines  # s4: the off test that names none
    assert "F-STATES" in lines


def test_withdraw(tmp_path, monkeypatch):
    root, gate = _gate(tmp_path, monkeypatch, change="withdraw")
    counted = _cases(("tests.test_x.TestX.test_flag_on_checkout_v2", True))
    record, metrics, failures = gate.red({}, set(), counted, [], [])
    assert record is not None
    assert record["withdraw"] is True
    assert record["tests"] == [] and record["criteria"] == {}
    assert record["passed"] is True
    assert failures == []


def _case(passed):
    return Case(identity="tests.t.TestT.test_x", classname="t", name="test_x",
                failed=not passed)


def test_clauses_enable_and_remove(tmp_path, monkeypatch):
    """s5 to s9 hold for their own ``flag_change`` alone: an ``enable`` story
    owes the base its moved tests, a ``remove`` story leaves its ``pending``
    tests behind; neither is refused for s1 (WR-flags-story-5)."""
    # enable: s5, the moved test the base report does not hold
    root, gate = _gate(tmp_path, monkeypatch, change="enable")
    counted = _cases(
        ("tests.t.TestT.test_new__flag_old_checkout_v2", True),
        ("tests.t.TestT.test_bill", True),
    )
    gate.red({}, {"tests.t.TestT.test_known"}, counted, [], [])
    assert any("is no test of the base" in one for one in gate.failures), gate.failures
    # the accepted twin: the base holds the own name, moved
    gate.red({}, {"tests.t.TestT.test_new__flag_old_checkout_v2"}, counted, [], [])
    assert not any("is no test of the base" in one for one in gate.failures), gate.failures
    # enable: s1 is silent (a story with flag_change is refused by no
    # missing state)
    assert not any("no new test in the state" in one for one in gate.failures), gate.failures
    # remove: s9, the base report holds a pending test of the flag
    root2, gate2 = _gate(tmp_path / "rm", monkeypatch, change="remove")
    head_cases = {"tests.t.TestT.test_left__flag_pending_checkout_v2": _case(True)}
    gate2.red(head_cases, set(), [], [], [])
    assert any("holds the pending test" in one for one in gate2.failures), gate2.failures
    assert not any("no new test in the state" in one for one in gate2.failures)


def test_missing_clause(tmp_path, monkeypatch):
    """s6: a base test with no token that the head lacks, with no moved test
    come back for it."""
    root, gate = _gate(tmp_path, monkeypatch)
    gate.red({}, {"tests.t.TestT.test_gone", "tests.t.TestT.test_here"},
             _cases(("tests.t.TestT.test_here", True)), [], [])
    assert any("test_gone is missing" in one for one in gate.failures), gate.failures


def test_clauses_scoped_to_their_change(tmp_path, monkeypatch):
    """The clauses are scoped to their own ``flag_change`` (WR-flags-story-5):
    s6 and s7 say nothing of a story that removes the flag, and s9 says
    nothing of a story behind one."""
    # a remove story whose head lacks a base test and whose added test file
    # sets an unregistered key: s6 and s7 are behind-and-enable clauses
    root, _run = world.make_project(tmp_path / "rm")
    world.red_world(root)
    world.give_story_flag(root, world.STORY, world.KEY, change="remove")
    from tests.unit.flags_story_project import _flush

    _flush(root)
    tree = world.worktree_of(root)
    world.commit_story(root, {"tests/test_sets_flags.py":
                              "def test_sets__flag_on_ghostly():\n    assert True\n"},
                       "a test of an unregistered key")
    spec = {
        "story": world.STORY,
        "head": _head(tree),
        "base": _parent(tree),
        "cycle": "c-1",
        "worktree": tree,
        "config": _config(root),
    }
    gate = SCK.Gate(root, spec, since="", suite=None, command=None, base_cases=None,
                    base_tree=None)
    gate.red({}, {"tests.t.TestT.test_gone"}, [], [], [])
    lines = "\n".join(gate.failures)
    assert "is missing" not in lines, lines  # s6: not a behind or enable story
    assert "sets the key" not in lines, lines  # s7 likewise
    # a behind story whose head report holds a pending test of the flag: s9
    # is the removal story's clause
    root2, gate2 = _gate(tmp_path / "behind", monkeypatch)
    head_cases = {"tests.t.TestT.test_left__flag_pending_%s" % world.KEY: _case(True)}
    gate2.red(head_cases, set(), [], [], [])
    assert not any("holds the pending test" in one for one in gate2.failures), gate2.failures
    # and the enable story beside it
    root3, gate3 = _gate(tmp_path / "enable", monkeypatch, change="enable")
    gate3.red(head_cases, set(), [], [], [])
    assert not any("holds the pending test" in one for one in gate3.failures), gate3.failures


def test_settings_clause(tmp_path, monkeypatch):
    """s7: an added ``tests`` line setting a key that has no record."""
    root, _run = world.make_project(tmp_path)
    world.red_world(root)
    tree = world.worktree_of(root)
    world.commit_story(root, {"tests/test_extra_flags.py":
                              "def test_sets__flag_on_ghostly():\n    assert True\n"},
                       "a test of an unregistered key")
    spec = {
        "story": world.STORY,
        "head": _head(tree),
        "base": _head(tree) and _parent(tree),
        "cycle": "c-1",
        "worktree": tree,
        "config": _config(root),
    }
    gate = SCK.Gate(root, spec, since="", suite=None, command=None, base_cases=None,
                    base_tree=None)
    counted = _cases(("tests.t.TestT.test_flag_on_checkout_v2", True))
    gate.red({}, set(), counted, [], [])
    assert any("sets the key" in one and "no record" in one for one in gate.failures), \
        gate.failures


def _parent(tree):
    import subprocess as sp

    done = sp.run(["git", "rev-parse", "HEAD~1"], cwd=tree, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def test_pending_when_on(tmp_path, monkeypatch):
    """s8 (D9, D31-11) at all three gates: a new ``pending`` move is refused
    while a delivered story has turned the flag on."""
    root, _run = world.make_project(tmp_path)
    world.red_world(root)
    tree = world.worktree_of(root)
    world.commit_story(root, {"tests/test_move_flags.py":
                              "def test_move__flag_pending_%s():\n    assert True\n"
                              % world.KEY},
                       "a pending move")
    spec = {
        "story": world.STORY,
        "head": _head(tree),
        "base": _parent(tree),
        "cycle": "c-1",
        "worktree": tree,
        "config": _config(root),
    }
    monkeypatch.setattr(SCK, "turned_on", lambda project, key: True)
    gate = SCK.Gate(root, spec, since="", suite=None, command=None, base_cases=None,
                    base_tree=None)
    gate.red({}, set(), [], [], [])
    assert any("moves a test to pending while checkout_v2 is turned on" in one
               for one in gate.failures), gate.failures
    # the re-freeze carries the clause
    gate2 = SCK.Gate(root, spec, since="", suite=None, command=None, base_cases=None,
                     base_tree=None)
    gate2.refreeze({}, {}, set(), [], [], [])
    assert any("moves a test to pending" in one for one in gate2.failures), gate2.failures
    # and green runs it in static()
    gate3 = SCK.Gate(root, spec, since="", suite=None, command=None, base_cases=None,
                     base_tree=None)
    gate3._green = True
    lines = gate3.static()
    assert any("F-STATES: " in one and "moves a test to pending" in one for one in lines), lines


def test_share(tmp_path, monkeypatch):
    """s3 by hand (D2): the off and default twins, moved tests and tests that
    have come back stand outside the red share; ``off`` red is s2's refusal."""
    root, gate = _gate(tmp_path, monkeypatch)
    world.red_world(root)
    counted = _cases(
        ("tests.t.TestT.test_flag_on_checkout_v2", False),  # red, non-exempt
        ("tests.t.TestT.test_bill", False),                 # red, non-exempt
        ("tests.t.TestT.test_ac2__flag_off_checkout_v2", True),
        ("tests.t.TestT.test_ac2__flag_default_checkout_v2", True),
    )
    gate.red({}, set(), counted, [], [])
    exempt = [case.exempt for case, _ in gate.counted]
    non_exempt = sum(1 for one in exempt if not one)
    red_non_exempt = sum(1 for (case, _), is_ex in zip(gate.counted, exempt)
                         if case.red and not is_ex)
    # the share holds: 2 red of 2 non-exempt
    assert red_non_exempt * 2 >= non_exempt, (red_non_exempt, non_exempt)
    assert exempt.count(True) == 2, exempt
    # a come-back test is in no share either (WR-flags-story-6): the base
    # holds test_back__flag_old, the head holds test_back plain
    counted2 = _cases(("tests.t.TestT.test_back", True))
    gate.red({}, {"tests.t.TestT.test_back__flag_old_checkout_v2"}, counted2, [], [])
    assert all(case.identity != "tests.t.TestT.test_back" for case, _ in gate.counted), \
        gate.counted
    # off red: s2
    counted3 = _cases(("tests.t.TestT.test_ac2__flag_off_checkout_v2", False))
    gate.red({}, set(), counted3, [], [])
    assert any("does not pass in the state off" in one for one in gate.failures), gate.failures


def test_refreeze_back(tmp_path, monkeypatch):
    """O1's re-freeze through the gate command: a moved test given its own
    name back passes the re-freeze, and, at the re-freeze as at red, a test
    that has come back stands outside the share, tests list and criteria
    (WR-flags-story-6)."""
    root, _run = world.make_project(tmp_path)
    world.red_world(root)
    tree = world.worktree_of(root)
    env = world.env_with(root, "vsdd-factory:test-writer")
    # the story moves an existing base test to the flag's old state: the
    # base report holds its own name, so the move is s5's accepted form
    stats = tree / "tests" / "test_stats.py"
    text = stats.read_text(encoding="utf-8")
    moved_name = "test_mean_of_integers__flag_old_%s" % world.KEY
    world.commit_story(root, {"tests/test_stats.py":
                              text.replace("def test_mean_of_integers(", f"def {moved_name}(")},
                       "the move")
    code, result, err = world.run_gate(root, "gate", "red", "--story", world.STORY,
                                       "--run", _run, env=env)
    assert result.get("passed") is True, (result, err)
    # the moved test gets its own name back; the file stays changed (the
    # re-freeze refuses a frozen file that left the diff), and the re-freeze
    # accepts the come-back
    world.commit_story(root, {"tests/test_stats.py":
                              text + "\ndef test_after_the_rename():\n    assert True\n"},
                       "own name back")
    code, result, err = world.run_gate(root, "gate", "red", "--refreeze", "--story",
                                       world.STORY, "--run", _run, env=env)
    assert result.get("passed") is True, (result, err)
    from vsdd.state.gate_evidence import evidence

    record = evidence(root, "red", world.STORY) or {}
    tests = record.get("tests") or []
    assert all(moved_name not in one for one in tests), tests
    # at the re-freeze, a come-back stands outside the record: the base
    # report holds the name with the token added, the head holds it plain
    spec = {
        "story": world.STORY,
        "head": _head(tree),
        "base": _head(tree),
        "cycle": "c-1",
        "worktree": tree,
        "config": _config(root),
    }
    gate = SCK.Gate(root, spec, since="", suite=None, command=None, base_cases=None,
                    base_tree=None)
    counted = _cases(("tests.t.TestT.test_history", True))
    gate.refreeze({}, {}, {"tests.t.TestT.test_history__flag_old_%s" % world.KEY},
                  counted, [], [])
    assert all("test_history" not in case.identity for case, _ in gate.counted), gate.counted


def test_bounds(tmp_path, monkeypatch):
    """9 moved tests and 9 missing tests with long names: the evidence names
    8 a list, with the totals beside them; the record's cut copy leaves
    ``EVIDENCE_BYTES`` whole, without a slack byte (WR-flags-story-13)."""
    root, gate = _gate(tmp_path, monkeypatch)
    world.red_world(root)
    k = world.KEY
    pad = "remembered_the_names_of_" * 4
    identities = [f"tests.t.TestT.{pad}test_moved{n}__flag_old_{k}" for n in range(9)]
    head_cases = {identity: _case(True) for identity in identities}
    base_ids = {f"tests.t.TestT.{pad}test_missing{n}" for n in range(9)}
    counted = _cases(("tests.t.TestT.test_flag_on_checkout_v2", True))
    gate.red({}, base_ids, counted, [], [])
    gate.observe_head(head_cases, base_ids)
    evidence = gate.evidence()
    assert len(evidence["moved"]) == SCK.LIST_MAX, evidence["moved"]
    assert evidence["moved_n"] == 9
    assert evidence["missing_n"] == 9
    record = {"gate": "red", "subject": world.STORY, "sha": "0" * 40, "passed": True}
    metrics = {}
    gate.stamp(record, metrics)
    cut = record["metrics"]["flags"]
    import json as _json

    assert len(_json.dumps(cut)) <= SCK.EVIDENCE_BYTES
    assert cut["moved_n"] == 9 and len(cut["moved"]) <= SCK.LIST_MAX
    assert cut["missing_n"] == 9
    # the whole evidence, before the cut, is over the budget: the cut is
    # what lets the record through
    assert len(_json.dumps(evidence)) > SCK.EVIDENCE_BYTES


def test_withdraw_record_carries_frozen(tmp_path, monkeypatch):
    """WR-flags-story-2: the withdrawal's record carries the frozen set it
    was handed and the evidence, so the stored red record is whole."""
    root, gate = _gate(tmp_path, monkeypatch, change="withdraw", base_back=1)
    counted = _cases(("tests.test_x.TestX.test_flag_on_checkout_v2", True))
    record, metrics, failures = gate.red({}, set(), counted, [("t.py", "sha1")], [])
    assert record["frozen"] == [("t.py", "sha1")], record
    assert "flags" in metrics
    assert "metrics" in record and "flags" in record["metrics"]
    assert record["patch_id"], record  # WR-flags-story-C1-2


def test_withdraw_through_cli(tmp_path):
    """O1's withdrawal through the gate commands (WR-flags-story-2,
    WR-flags-story-C1-2): `vsdd gate red` stores the withdrawal whole, and
    `--refreeze` after a file changed answers the three-tuple mapped — exit
    0, the stored record carrying the frozen set, the withdrawal's evidence,
    the re-freeze mark and this head's patch id."""
    root, run = world.make_project(tmp_path)
    world.red_world(root)
    world.give_story_flag(root, world.STORY, world.KEY, change="withdraw")
    from tests.unit.flags_story_project import _flush

    _flush(root)
    env = world.env_with(root, "vsdd-factory:test-writer")
    code, result, err = world.run_gate(root, "gate", "red", "--story", world.STORY,
                                       "--run", run, env=env)
    assert result.get("passed") is True, (result, err)
    from vsdd.state.gate_evidence import evidence

    stored = evidence(root, "red", world.STORY) or {}
    assert stored.get("withdraw") is True, stored
    assert stored.get("patch_id"), stored
    # a file changed, so the re-freeze runs the withdrawal's early answer
    world.commit_story(root, {"tests/test_withdraw_extra.py":
                              "def test_withdraw_extra():\n    assert True\n"},
                       "a file changed under a withdrawal")
    code, result, err = world.run_gate(root, "gate", "red", "--refreeze", "--story",
                                       world.STORY, "--run", run, env=env)
    assert result.get("passed") is True, (result, err)
    stored = evidence(root, "red", world.STORY) or {}
    assert stored.get("withdraw") is True, stored
    assert stored.get("refreeze") is True, stored
    assert stored.get("patch_id"), stored
    assert "frozen" in stored and stored["frozen"] is not None, stored
    flags = (stored.get("metrics") or {}).get("flags") or {}
    assert flags and flags.get("key") == world.KEY, flags
    assert flags.get("withdraw") is True, flags
    # the reads carry their shape before anything is observed (WR-flags-story-10)
    assert flags.get("reads") == {"added": 0, "unkeyed": 0, "fallback_unmeasured": 0}, flags


def test_required_empty(tmp_path, monkeypatch):
    """5.1's required-key row at the red gate and at the re-freeze
    (WR-flags-story-10): the probe's world — an added ``tests`` line setting
    the unregistered key ghostly — with ``flags.test_patterns`` empty, the
    red gate and the re-freeze refuse out loud through the one helper; with
    the patterns configured, no ``cannot measure`` line stands; and a story
    that names no flag is not refused for it."""
    from tests.unit._repo import set_keys

    root, _run = world.make_project(tmp_path)
    world.red_world(root)
    tree = world.worktree_of(root)
    world.commit_story(root, {"tests/test_extra_flags.py":
                              "def test_sets__flag_on_ghostly():\n    assert True\n"},
                       "a test of an unregistered key")
    spec = {
        "story": world.STORY,
        "head": _head(tree),
        "base": _parent(tree),
        "cycle": "c-1",
        "worktree": tree,
        "config": _config(root),
    }
    counted = _cases(("tests.t.TestT.test_flag_on_checkout_v2", True))
    # the patterns configured: no row says cannot measure
    gate = SCK.Gate(root, spec, since="", suite=None, command=None, base_cases=None,
                    base_tree=None)
    assert gate.red({}, set(), counted, [], []) is None
    assert not any("cannot measure" in one for one in gate.failures), gate.failures
    # the patterns emptied: the line stands at red and at the re-freeze
    set_keys(root, "flags", test_patterns=[])
    gate = SCK.Gate(root, dict(spec, config=_config(root)), since="", suite=None,
                    command=None, base_cases=None, base_tree=None)
    assert gate.red({}, set(), counted, [], []) is None
    assert any("F-STATES: cannot measure: flags.test_patterns is empty" in one
               for one in gate.failures), gate.failures
    again = SCK.Gate(root, dict(spec, config=_config(root)), since="", suite=None,
                     command=None, base_cases=None, base_tree=None)
    assert again.refreeze(None, {}, set(), counted, [], []) is None
    assert any("F-STATES: cannot measure: flags.test_patterns is empty" in one
               for one in again.failures), again.failures
    # WR-flags-story-10's second clause: a story that names no flag is not
    # refused for the empty test_patterns — the helper's call stands behind
    # the flagless early return, at the red gate and at the re-freeze
    plain_root, _plain_run = world.make_project(tmp_path / "flagless", flags=False)
    world.write_flag_tables(plain_root)
    world.write_flag_record(plain_root)
    world._flush(plain_root)
    world.commit_story(plain_root, {"tests/test_plain_move.py":
                                    "def test_plain_move():\n    assert True\n"},
                       "a plain test, no flag")
    plain_tree = world.worktree_of(plain_root)
    set_keys(plain_root, "flags", test_patterns=[])
    plain_spec = {
        "story": world.STORY,
        "head": _head(plain_tree),
        "base": _parent(plain_tree),
        "cycle": "c-1",
        "worktree": plain_tree,
        "config": _config(plain_root),
    }
    plain_gate = SCK.Gate(plain_root, plain_spec, since="", suite=None, command=None,
                          base_cases=None, base_tree=None)
    assert plain_gate.red({}, set(), counted, [], []) is None
    assert not any("cannot measure" in one for one in plain_gate.failures), \
        plain_gate.failures
    plain_again = SCK.Gate(plain_root, plain_spec, since="", suite=None, command=None,
                           base_cases=None, base_tree=None)
    assert plain_again.refreeze(None, {}, set(), counted, [], []) is None
    assert not any("cannot measure" in one for one in plain_again.failures), \
        plain_again.failures
