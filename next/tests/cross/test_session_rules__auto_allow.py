"""The cross test of the hook core's promise to ``auto-allow`` (wave-1
ORDER.md P9): ``Ctx.judges`` decides the rows the runner selected, and a
Permit stands only while the rules the auto-allow row rests on judge at full
strength — a relaxed strength, a quarantine, a fail-open gate and an advisor
give no ground (WR-8). It runs when ``auto-allow`` is stacked above
``session-rules``."""

from __future__ import annotations

import dataclasses
import re

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks import rule_projects
from vsdd.hooks.model import Ctx
from vsdd.hooks.registry import RULES


def _entries(*rule_ids):
    """This unit's row and the named rows, each matched exactly (WR-8, part
    1) — a rule whose unit has not landed skips the test."""
    rows = []
    for rid in ("auto-allow", *rule_ids):
        found = next((row for row in RULES if row.id == rid), None)
        if found is None:
            pytest.skip(f"the {rid} row lands with its unit")
        rows.append(found)
    return tuple(rows)


@pytest.fixture()
def edit_entries():
    return _entries("write-scopes", "gate-guard")


@pytest.fixture()
def commit_entries():
    return _entries("merge-guard")


def _payload(root, worktree, tool, tool_input):
    return {
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "session_id": "sess-cross",
        "agent_id": "agent-1",
        "agent_type": "vsdd-factory:implementer",
        "cwd": str(root),
        "permission_mode": "default",
        "tool_input": tool_input,
    }


def _run(entries, root, payload, **extra_env):
    environment = {
        "VSDD_FACTORY_ROOT": str(root),
        "VSDD_EVENTS_DIR": str(root / ".factory" / "events"),
        "AA_JUDGING": "[]",
        "AA_JUDGE": "{}",
    }
    environment.update(extra_env)
    return helpers.run_hook(payload, "gate", entries=entries, env=environment)


def _strength(root, rule_id, strength):
    """One rule's ``strength`` key of its own table, replaced in place."""
    config = root / ".factory" / "factory.toml"
    body = config.read_text(encoding="utf-8")
    table = f"[hooks.rules.{rule_id}]\nstrength = {strength!r}\n"
    pattern = re.compile(r"\[hooks\.rules\." + re.escape(rule_id) + r"\][^\[]*")
    if f"[hooks.rules.{rule_id}]" in body:
        body = pattern.sub(table, body)
    else:
        body = body + "\n" + table
    config.write_text(body, encoding="utf-8")


def _scope_core(root):
    """The rule's scope at ``core`` for the rows that expect a permit:
    ``vsdd init`` always wrote the ``[hooks.rules.auto-allow]`` table (at
    ``off``, ``detection.render_config``), so its scope line is replaced in
    place, as ``_strength`` does — an append-if-absent guard leaves
    ``init``'s ``off`` standing and the rule permits nothing
    (WR-auto-allow-8). The reading is asserted before the caller runs."""
    config = root / ".factory" / "factory.toml"
    body = config.read_text(encoding="utf-8")
    table = '[hooks.rules.auto-allow]\nscope = "core"\n'
    pattern = re.compile(r"\[hooks\.rules\.auto-allow\][^\[]*")
    if "[hooks.rules.auto-allow]" in body:
        body = pattern.sub(table, body)
    else:
        body = body + "\n" + table
    config.write_text(body, encoding="utf-8")
    ctx = Ctx(
        {
            "hook_event_name": "PreToolUse",
            "tool_name": "Edit",
            "session_id": "fixture",
            "cwd": str(root),
            "permission_mode": "default",
            "tool_input": {"file_path": str(root / ".factory" / "factory.toml")},
        },
        {"VSDD_FACTORY_ROOT": str(root)},
        "gate",
        str(root),
    )
    assert ctx.project.rule_config("auto-allow").options == {"scope": "core"}


def _surveyed(tmp):
    """One surveyed story whose project runs auto-allow at ``core`` (WR-8,
    part 2): the edit row's scope, so its permit can stand at all."""
    project = rule_projects.story_project(tmp)
    rule_projects.red(project)
    _scope_core(project.root)
    return project


@pytest.fixture(scope="module")
def surveyed(tmp_path_factory):
    return _surveyed(tmp_path_factory.mktemp("x-sr-aa"))


def test_judging_gives_allow(surveyed, edit_entries):
    """The gates the edit row needs judge: the permit stands."""
    p = surveyed
    (p.worktree / "src" / "lib.rs").write_text("fn main() {}\n", encoding="utf-8")
    payload = _payload(
        p.root, p.worktree, "Edit",
        {"file_path": str(p.worktree / "src" / "lib.rs"),
         "old_string": "a", "new_string": "b"},
    )
    code, out, err = _run(edit_entries, p.root, payload)
    assert code == 0, err
    assert '"permissionDecision": "allow"' in out, out
    assert "auto-allow (core): edit" in out, out


def test_a_block_exits_ten(surveyed, edit_entries):
    """A rule that blocks is stronger than any permit: exit 10. The real
    ``write-scopes`` row is among the entries (WR-8, part 1), and it blocks
    the implementer's specification write."""
    p = surveyed
    target = p.root / ".factory" / "specs" / "product" / "prd.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("# prd\n", encoding="utf-8")
    payload = _payload(
        p.root, p.worktree, "Edit",
        {"file_path": str(target), "old_string": "a", "new_string": "b"},
    )
    code, out, err = _run(edit_entries, p.root, payload)
    assert code == 10, err
    assert "vsdd-factory blocked" in err, err


def _commit_payload(p):
    return _payload(
        p.root, p.worktree, "Bash",
        {"command": "git -C '%s' add -A" % p.worktree},
    )


def _quarantine(root, rule_id):
    """Two ``rule.error`` events of ``rule_id`` in the newest daily log of
    the project's events directory — the second fact of
    ``main._quarantined`` (HD5), beside the environment switch."""
    import json
    from datetime import datetime, timezone

    directory = root / ".factory" / "events"
    directory.mkdir(parents=True, exist_ok=True)
    day = datetime.now(timezone.utc).date().isoformat()
    log = directory / f"{day}.jsonl"
    with log.open("a", encoding="utf-8") as handle:
        for _ in range(2):
            handle.write(json.dumps({"type": "rule.error", "rule": rule_id}) + "\n")


def test_commit_row_strengths(surveyed, commit_entries):
    """The ``git`` form needs ``merge-guard`` judging at full strength
    (WR-8, part 4): ``block`` judges, an ``advise`` strength and a quarantine
    leave the call to the prompt. ``write-scopes`` is locked and cannot play
    this part; ``merge-guard`` is not locked."""
    p = surveyed
    payload = _commit_payload(p)
    _strength(p.root, "merge-guard", "block")
    code, out, err = _run(commit_entries, p.root, payload)
    assert code == 0, err
    assert '"permissionDecision": "allow"' in out, out
    assert "auto-allow (core): git" in out, out
    _strength(p.root, "merge-guard", "advise")
    code, out, err = _run(commit_entries, p.root, payload)
    assert code == 0, err
    assert "permissionDecision" not in out, out
    _strength(p.root, "merge-guard", "off")
    code, out, err = _run(commit_entries, p.root, payload)
    assert code == 0, err
    assert "permissionDecision" not in out, out
    # the quarantine is not a strength: the switch names the rule and two
    # recent rule.error events stand, and the rule judges nothing even at
    # ``block`` — the permit never stands (WR-8, part 4)
    _strength(p.root, "merge-guard", "block")
    _quarantine(p.root, "merge-guard")
    code, out, err = _run(
        commit_entries, p.root, payload,
        VSDD_FACTORY_HOOKS_QUARANTINE="merge-guard",
    )
    assert code == 0, err
    assert "permissionDecision" not in out, out
    _strength(p.root, "merge-guard", "block")


def test_commit_row_fail_open_and_advisor_entries(surveyed, commit_entries):
    """A fail-open gate and an advisor are no full-strength judges either
    (WR-8, part 4): the permit never stands on their word."""
    p = surveyed
    payload = _commit_payload(p)
    for changes in ({"fail": "open"}, {"kind": "advisor"}):
        rows = tuple(
            dataclasses.replace(row, **changes) if row.id == "merge-guard" else row
            for row in commit_entries
        )
        code, out, err = _run(rows, p.root, payload)
        assert code == 0, (changes, err)
        assert "permissionDecision" not in out, (changes, out)
