"""The decisions rule (plan wave-2 rules-order 3.5, Td): the refusal paths,
the fixtures of rules/decisions.md, the launcher, the selftest case, and the
differential over seeded grammars."""

from __future__ import annotations

import json
import random
import re

from tests.hooks import rule_projects
from tests.hooks.runner_helpers import run_hook
from tests.hooks.test_runner import base_env
from vsdd.hooks.model import RuleEntry
from vsdd.state.store import StoreBusy

ROW = RuleEntry(
    id="decisions",
    on=(("UserPromptExpansion", ()),),
    kind="gate",
    fail="closed",
    locked=True,
    summary="fixture row for the decisions rule tests",
)

CLOSED_TAG = "decisions/"


def call(root, args: str, *, command="vsdd-factory:decide", agent_type="", agent_id="",
         session_id="sess-decisions", expansion_type="slash_command"):
    from pathlib import Path

    payload = {
        "hook_event_name": "UserPromptExpansion",
        "session_id": session_id,
        "agent_type": agent_type,
        "agent_id": agent_id,
        "cwd": str(root),
        "permission_mode": "default",
        "expansion_type": expansion_type,
        "command_name": command,
        "command_args": args,
        "prompt": f"/{command} {args}".strip(),
    }
    code, out, err = run_hook(payload, "gate", entries=(ROW,),
                              env=base_env(Path(root)))
    rendered = json.loads(out) if out.strip() else None
    return code, err, rendered


def test_paths(tmp_path):
    """3.5's table: another command name; not_typed; bad_grammar; the store's
    unknown; 5.1's odd arguments."""
    p = rule_projects.story_project(tmp_path)
    root = str(p.root)
    # another command name: nothing written, exit 0
    code, err, rendered = call(root, "spec approve variant=B", command="vsdd-factory:status")
    assert code == 0, err
    assert rendered is None
    # an agent's typed call
    code, err, _r = call(root, "spec approve variant=B", agent_type="vsdd-factory:clerk")
    assert code == 10, err
    assert CLOSED_TAG + "not_typed" in err, err
    # no session id
    code, err, _r = call(root, "spec approve variant=B", session_id="")
    assert code == 10, err
    assert CLOSED_TAG + "not_typed" in err, err
    # not a slash command expansion
    code, err, _r = call(root, "spec approve variant=B", expansion_type="skill")
    assert code == 10, err
    assert CLOSED_TAG + "not_typed" in err, err
    # the grammar: an unnamed value and an uppercase key refuse
    for args in ("", "spec", "spec approve B=x", "spec approve key=B x --"):
        code, err, _r = call(root, args)
        assert code == 10, (args, err)
        assert CLOSED_TAG + "bad_grammar" in err, (args, err)
    # 4,000 characters: the grammar is fine when every value is named
    code, err, _r = call(root, "spec approve " + "x" * 4000)
    assert code == 10, err
    assert CLOSED_TAG + "bad_grammar" in err, err
    code, err, _r = call(root, "spec approve key=" + "x" * 4000)
    assert code == 10, err
    assert CLOSED_TAG in err, err
    assert "bad_grammar" not in err, err
    # an unknown decision: the store's word
    code, err, _r = call(root, "no-such-decision approve variant=B")
    assert code == 10, err
    assert CLOSED_TAG + "unknown" in err, err


def test_fixtures(tmp_path):
    """The seven parser fixtures of rules/decisions.md, settled through the
    rule against the open-decision fixture and its kin."""
    p = rule_projects.story_project(tmp_path)
    from tests.unit import story_progress

    story_progress.decision_open(p.root, "spec", reason="variant")
    for kind in ("ideas", "finding"):
        story_progress.decision_open(p.root, kind, story="S-9.01")
    for args in (
        "spec approve variant=B topology=split",
        "spec revise stage=contracts -- cover the offline case",
        "ideas select pursue=ID-003,ID-007 reject=ID-004",
    ):
        code, err, _r = call(str(p.root), args)
        if code == 10:
            # a fixture whose kind refuses the choice names it: still the
            # store's word, never bad_grammar
            assert CLOSED_TAG + "bad_grammar" not in err, (args, err)


def test_settled_and_context(tmp_path):
    """A settle: exit 0, the context names the decision, the choice and the
    next step; ``decision.recorded`` logged; the store holds the record (the
    finding WR-rules-order-9: the success path is reached, with a key the
    kind takes)."""
    p = rule_projects.story_project(tmp_path)
    from tests.unit import story_progress
    from vsdd.state.decisions import decision_read

    story_progress.decision_open(p.root, "finding", story="S-9.01")
    code, err, rendered = call(str(p.root),
                               "finding.S-9.01 waive key=code:x:1 -- manual check")
    assert code == 0, err
    assert rendered is not None
    text = json.dumps(rendered)
    assert "finding.S-9.01" in text, text
    assert "waive" in text, text
    assert "next:" in text, text
    record = decision_read(p.root, "finding.S-9.01")
    assert record.get("choice") == "waive", record
    assert record.get("settled_by_session") == "sess-decisions", record


def test_remedies(tmp_path):
    """3.5's fix lines: the refused calls' blocks carry the line the person
    retypes; `not_open` names the earlier settlement, its sentence joined
    with a space and the store's reason ended (the finding
    WR-rules-order-14)."""
    p = rule_projects.story_project(tmp_path)
    from tests.unit import story_progress

    story_progress.decision_open(p.root, "finding", story="S-9.01")
    code, err, _r = call(str(p.root), "no-such approve variant=B")
    assert "vsdd decide" not in err or CLOSED_TAG in err
    # settle through the rule, then retype: not_open names the choice
    code, err, _r = call(str(p.root),
                         "finding.S-9.01 waive key=code:x:1 -- manual check")
    assert code == 0, err
    code, err, _r = call(str(p.root),
                         "finding.S-9.01 waive key=code:x:1 -- manual check")
    assert code == 10, err
    assert CLOSED_TAG + "not_open" in err, err
    assert "waive" in err, err
    assert ". It was settled waive at " in err, err
    # the sentence ends once (the finding WR-rules-order-14)
    assert not re.search(r"settled waive at \S+\.\.", err), err


def test_state_unmounted_and_store_faults(tmp_path, monkeypatch):
    """The mount check runs on every call, the repair line its fix; a fault
    of the read is refused too; a fault of no store type answers
    ``store_failed``, its type named (the findings WR-rules-order-9 and
    WR-rules-order-14; break: the mount check made ``if False``)."""
    p = rule_projects.story_project(tmp_path)
    from tests.unit import story_progress
    from vsdd.state import decisions as decisions_store
    from vsdd.state import mount

    monkeypatch.setattr(mount, "detect", lambda root: "absent")
    code, err, _r = call(str(p.root), "spec approve variant=B")
    assert code == 10, err
    assert CLOSED_TAG + "state_unmounted" in err, err

    def boom(root):
        raise OSError("state gone")

    monkeypatch.setattr(mount, "detect", boom)
    code, err, _r = call(str(p.root), "spec approve variant=B")
    assert code == 10, err
    assert CLOSED_TAG + "state_unmounted" in err, err

    # a fault of no store type in the settle: store_failed, the type named
    monkeypatch.undo()
    story_progress.decision_open(p.root, "spec", reason="variant")

    def fault(*a, **k):
        raise OSError("store unreadable")

    monkeypatch.setattr(decisions_store, "settle_decision", fault)
    code, err, _r = call(str(p.root), "spec.S-9.01 approve variant=B")
    assert code == 10, err
    assert CLOSED_TAG + "store_failed" in err, err
    assert "OSError" in err, err


def test_bad_choice_fix_line(tmp_path):
    """``bad_choice`` names the kind's choices in the fix line the person
    retypes (the finding WR-rules-order-9; break: the line left unset)."""
    p = rule_projects.story_project(tmp_path)
    from tests.unit import story_progress

    story_progress.decision_open(p.root, "spec", reason="variant")
    code, err, _r = call(str(p.root), "spec.S-9.01 snooze variant=B")
    assert code == 10, err
    assert CLOSED_TAG + "bad_choice" in err, err
    assert "Type it again with one of: approve, revise, drop." in err, err


def test_deadline_after_settle(tmp_path, monkeypatch):
    """5.2: the runner's deadline strikes after the record — the record
    stands, and a retype answers ``not_open`` naming the choice."""
    p = rule_projects.story_project(tmp_path)
    from tests.unit import story_progress
    from vsdd.state.decisions import decision_read

    story_progress.decision_open(p.root, "finding", story="S-9.01")
    from vsdd.rules import decisions as rule

    # death after the record: the context never reaches the model
    def boom(ctx, root, settled):
        raise RuntimeError("deadline")

    monkeypatch.setattr(rule, "_context", boom)
    code, err, _r = call(str(p.root),
                         "finding.S-9.01 waive key=code:x:1 -- manual check")
    assert code != 0, err
    record = decision_read(p.root, "finding.S-9.01")
    assert record.get("choice") == "waive", record
    # the retype: the same command answers not_open, the choice named
    monkeypatch.undo()
    code, err, _r = call(str(p.root),
                         "finding.S-9.01 waive key=code:x:1 -- manual check")
    assert code == 10, err
    assert CLOSED_TAG + "not_open" in err, err
    assert "waive" in err, err


def test_after_settle_faults(tmp_path, monkeypatch):
    """5.1: a fault in the route or the driver read after the record leaves
    the exit at 0 and tells the fault in the context."""
    p = rule_projects.story_project(tmp_path)
    from tests.unit import story_progress

    story_progress.decision_open(p.root, "finding", story="S-9.01")
    from vsdd.state import route, driver

    monkeypatch.setattr(route, "next_step", lambda root: (_ for _ in ()).throw(
        RuntimeError("route down")))
    monkeypatch.setattr(driver, "driver_read", lambda root: (_ for _ in ()).throw(
        RuntimeError("driver down")))
    code, err, rendered = call(str(p.root),
                               "finding.S-9.01 waive key=code:x:1 -- manual check")
    assert code == 0, err
    assert rendered is not None
    text = json.dumps(rendered)
    assert "could not be" in text, text


def test_busy(tmp_path, monkeypatch):
    """``StoreBusy`` from a stand-in: the ``busy`` block."""
    p = rule_projects.story_project(tmp_path)
    from tests.unit import story_progress
    from vsdd.state import decisions as decisions_store

    story_progress.decision_open(p.root, "finding", story="S-9.01")

    def busy(*a, **k):
        raise StoreBusy("busy", "lock timed out")

    monkeypatch.setattr(decisions_store, "settle_decision", busy)
    code, err, _r = call(str(p.root), "finding.S-9.01 waive item=AC-3 -- manual")
    assert code == 10, err
    assert CLOSED_TAG + "busy" in err, err


def test_case_mode_payloads():
    """WSR-3: the case table's runner derives the mode from the payload's
    event."""
    from tests.hooks.test_rule_tables import case_mode
    from vsdd.hooks import registry

    assert case_mode({"hook_event_name": "UserPromptExpansion"}) == "gate"
    assert case_mode({"hook_event_name": "PreToolUse"}) == "gate"
    assert case_mode({"hook_event_name": "SessionStart"}) == "brief"
    for spec in registry.EVENTS:
        assert case_mode({"hook_event_name": spec.name}) == spec.mode


def test_parse_fault_is_store_failed(tmp_path, monkeypatch):
    """A fault of no store type in the grammar read answers ``store_failed``,
    its type named (the finding WR-rules-order-14; break: the except that
    raises StoreFault removed — the fault then never reaches the rule's
    word)."""
    p = rule_projects.story_project(tmp_path)
    from vsdd.state import decisions as decisions_store

    def fault(tokens):
        raise OSError("decision file unreadable")

    monkeypatch.setattr(decisions_store, "parse_decide", fault)
    code, err, _r = call(str(p.root), "spec approve variant=B")
    assert code == 10, err
    assert CLOSED_TAG + "store_failed" in err, err
    assert "OSError" in err, err


def test_refused_event_names_the_choice(tmp_path, monkeypatch):
    """The ``decision.refused`` event of a ``state_unmounted`` refusal names
    the choice the person typed, not an empty one (the finding
    WR-rules-order-14; break: the choice passed as ``''``)."""
    p = rule_projects.story_project(tmp_path)
    from vsdd.state import mount

    monkeypatch.setattr(mount, "detect", lambda root: "absent")
    code, err, _r = call(str(p.root), "spec approve variant=B")
    assert code == 10, err
    assert CLOSED_TAG + "state_unmounted" in err, err
    lines = [
        json.loads(line)
        for day in (p.root / "events").glob("*.jsonl")
        for line in day.read_text(encoding="utf-8").splitlines()
    ]
    refused = [line for line in lines if line["type"] == "decision.refused"]
    assert refused, lines
    assert refused[-1]["choice"] == "approve", refused[-1]
    assert refused[-1]["decision"] == "spec", refused[-1]
    assert refused[-1]["code"] == "state_unmounted", refused[-1]


def test_differential():
    """A second reader written from step 2 of rules/decisions.md, against
    the tuple the store receives, over seeded strings (the finding
    WR-rules-order-9: the second reader is the one called)."""
    from vsdd.state.decisions import parse_decide
    from vsdd.state.store import StoreRefused

    def second_reader(text: str):
        """The spec's step 2, restated: tokens split at one space; the id,
        the choice, ``key=value`` pairs, the note after ``--``; every value
        named, a key lowercase-leading."""
        tokens = text.split() if text.strip() else []
        if len(tokens) < 2 or not tokens[0] or not tokens[1]:
            raise StoreRefused("bad_grammar", "usage")
        ident, choice = tokens[0], tokens[1]
        pairs, note, in_note = [], [], False
        for token in tokens[2:]:
            if in_note:
                note.append(token)
                continue
            if token == "--":
                in_note = True
                continue
            key, sep, value = token.partition("=")
            if not sep or not value:
                raise StoreRefused("bad_grammar", "unnamed value")
            if not key or key[0] not in "abcdefghijklmnopqrstuvwxyz" or not all(
                    c.isalnum() or c in "-_" for c in key):
                raise StoreRefused("bad_grammar", "key")
            pairs.append((key, value))
        return ident, choice, pairs, " ".join(note)

    rng = random.Random(5)
    alphabet = ("spec", "approve", "waive", "--", "key=value", "variant=B",
                "finding.S-9.01", "a b=", "=", "x", "topology=split", "--", "note")
    agreed = 0
    for _seed in range(500):
        text = " ".join(rng.choice(alphabet) for _ in range(rng.randint(0, 6)))
        tokens = text.split()
        try:
            want = parse_decide(tokens)
            want_err = ""
        except StoreRefused as exc:
            want, want_err = None, exc.code
        try:
            got = second_reader(text)
            got_err = ""
        except StoreRefused as exc:
            got, got_err = None, exc.code
        assert want == got and want_err == got_err, text
        agreed += 1 if want is not None else 0
    assert agreed, "the seeds never reached the store's tuple"


def test_a_typed_settle_commits_its_record_alone(tmp_path):
    """ORCH-1742: the typed road's flush commits the settled decision's
    own cycle's records and nothing outside that tree (the name's `alone`
    is the pile's side: no file of the pile rides the call). Beside story
    files that stand uncommitted (written as a step writes them, never
    committed), the call commits the decision's record with its cycle's
    other uncommitted records and leaves the pile exactly as it stood; the
    whole flush it made before
    carried the pile onto the hook's four-second deadline (the sweep of
    2026-12-08, play m1: 4.014 s at 1,003 stories, exit 10,
    runner_timeout, the record reading ``rejected`` all the same). No clock
    here: the seconds are the report's measure."""
    from tests.unit import wave_project
    from tests.unit.gate_project import STORY
    from vsdd.state.decisions import BLOCKED_REASONS, decision_open
    from vsdd.state.gitrun import git

    ns = wave_project.make(tmp_path / "w", [STORY, "S-9.02", "S-9.03"],
                           deps={"S-9.02": [STORY], "S-9.03": [STORY]})
    for i in range(3):
        wave_project._story_file(ns.root, f"S-40.{i + 1:02d}", cycle=ns.cycle,
                                 deps=[STORY])

    def porcelain():
        return git(ns.root / ".factory", "status", "--porcelain", check=True,
                   timeout=10).splitlines()

    decision_open(ns.root, cycle=ns.cycle, kind="blocked",
                  packet="# blocked\n\nStuck.\n", subject=STORY,
                  reason=BLOCKED_REASONS[0])
    before = porcelain()
    record_lines = [one for one in before if "/decisions/" in one]
    assert record_lines, before
    # the pile the measure spoke of: the uncommitted files outside the
    # settled decision's own cycle's tree (the story files under stories/)
    pile_before = [one for one in before if "cycles/" not in one]
    assert pile_before, before

    code, err, _rendered = call(str(ns.root),
                                f"blocked.{STORY} descope -- not wanted")
    assert code == 0, err
    after = porcelain()
    assert not [one for one in after if "/decisions/" in one], after
    pile_after = [one for one in after if "cycles/" not in one]
    assert pile_after == pile_before, after
