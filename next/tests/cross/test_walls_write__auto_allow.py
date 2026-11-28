"""The cross test of ``write-scopes``' promise to ``auto-allow`` (wave-1
ORDER.md P13): the row ``write-scopes`` is a locked gate, so ``ctx.judges``
answers for it where it judges the call — and the ``edit`` permit stands only
inside it. It runs when ``auto-allow`` is stacked above ``walls-write``."""

from __future__ import annotations

import re

import pytest

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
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
def entries():
    return _entries("write-scopes", "gate-guard")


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


def _project(tmp_path):
    """One surveyed story with ``[paths]``: a real worktree ``git worktree
    list`` knows (WR-8, part 3), not a hand-made pointer."""
    project = rule_projects.story_project(tmp_path, story="S-1.02")
    root, worktree = project.root, project.worktree
    (worktree / "src").mkdir(parents=True, exist_ok=True)
    (worktree / "src" / "lib.rs").write_text("fn main() {}\n", encoding="utf-8")
    _scope_core(root)
    return root, worktree


def _run(entries, root, file_path, caller="vsdd-factory:implementer"):
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Edit",
        "session_id": "sess-cross",
        "agent_id": "agent-1",
        "agent_type": caller,
        "cwd": str(file_path.parent),
        "permission_mode": "default",
        "tool_input": {"file_path": str(file_path), "old_string": "a", "new_string": "b"},
    }
    return helpers.run_hook(
        payload, "gate", entries=entries,
        env={"VSDD_FACTORY_ROOT": str(root),
             "VSDD_EVENTS_DIR": str(root / ".factory" / "events")},
    )


def test_state_directory_write_blocked(tmp_path, entries):
    """The implementer writes no specifications: ``write-scopes`` judges the
    call and blocks it, and the permit never stands — exit 10."""
    root, _worktree = _project(tmp_path)
    target = root / ".factory" / "specs" / "product" / "prd.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("# prd\n", encoding="utf-8")
    code, _out, err = _run(entries, root, target)
    assert code == 10, err
    assert "write-scopes" in err, err


def test_worktree_write_permitted(tmp_path, entries):
    """Inside the story worktree the implementer's edit is permitted, with
    ``write-scopes`` and ``gate-guard`` judged."""
    root, worktree = _project(tmp_path)
    code, out, err = _run(entries, root, worktree / "src" / "lib.rs")
    assert code == 0, err
    assert '"permissionDecision": "allow"' in out, out
    assert "auto-allow (core): edit" in out, out
