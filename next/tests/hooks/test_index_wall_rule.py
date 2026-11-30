"""ORCH-47 through the real hook entry: the cache class answers at the walls.

For every row of the wall table, the ways a caller reads the tool's index cache
(``.factory/local/index.json``) answer as they answer at a run record: the Read
tool, a shell read, a shell redirect, a Grep with the file as its path, a Grep
and a Glob from above it, and a read through a symbolic link. The parity is
asserted pair by pair - the same call aimed at the cache and at a run record -
and the direct judgment is pinned besides: every row denies the cache, so the
Read at the cache is refused ``class_denied`` as the run record's read is.

One call runs the whole registry (``entries=None``), the orchestrating
session's probe's shape; the rest run with the read-walls row, as the walls'
tests do. Break: a row's ``cache`` entry removed fails the direct pin, as
``tests/unit/test_index_wall_tables.py`` demonstrates on the table.
"""

from __future__ import annotations

import os
import re

import pytest
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from tests.hooks.test_walls_read_rule import make, tool_payload
from vsdd.hooks import registry

ROW = next(entry for entry in registry.RULES if entry.id == "read-walls")

CACHE_REL = ".factory/local/index.json"
RUN_REL = ".factory/local/runs/RUN-1/steps/w/s.json"

AGENT_ROWS = (
    "vsdd-factory:product-owner",
    "vsdd-factory:architect",
    "vsdd-factory:ux-designer",
    "vsdd-factory:story-writer",
    "vsdd-factory:codebase-analyzer",
    "vsdd-factory:researcher",
    "vsdd-factory:spike-runner",
    "vsdd-factory:test-writer",
    "vsdd-factory:implementer",
    "vsdd-factory:verifier",
    "vsdd-factory:demo-recorder",
    "vsdd-factory:technical-writer",
    "vsdd-factory:devops",
    "vsdd-factory:adversary",
    "vsdd-factory:code-reviewer",
    "vsdd-factory:security-reviewer",
    "vsdd-factory:ui-reviewer",
    "vsdd-factory:holdout-evaluator",
    "vsdd-factory:scenario-reviewer",
    "vsdd-factory:clerk",
)

ROW_AGENT = [("main", None), ("other", "workflow-subagent")] + [
    (name, name) for name in AGENT_ROWS
]

#: The runner's ledger entry, written the way the tool writes it: its
#: ``read_deny`` names an asker's walls as this round's predecessor recorded
#: them — no ``cache`` — and the entry's ``agent`` is the payload's
#: ``agent_id`` the helpers write.
SPIKE_ENTRY = {
    "id": "SP-001",
    "name": "",
    "question": "Does the join hold?",
    "asker": "story/S-9.01/implement.1",
    "asker_type": "vsdd-factory:implementer",
    "read_deny": ["source"],
    "agent": "agent-7",
    "run": "r-1",
    "ref": "0123456789abcdef",
    "opened": "2026-11-30T00:00:00Z",
    "minutes": 20,
    "verdict": "",
    "method": "",
    "answer": "",
    "evidence": [],
    "artifacts": [],
    "follow_up": "",
    "confidence": 0,
    "recorded": "",
    "worktree": "",
    "branch": "",
    "question_hash": "h",
    "sessions": [],
    "path": ".factory/spikes/SP-001.md",
}


@pytest.fixture()
def world(tmp_path):
    """The wall project with the cache, a run record and a symlink to each."""
    project = make(tmp_path)
    cache = project / CACHE_REL
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text("{\"k\": \"orchr47 cache of every artifact\"}\n", encoding="utf-8")
    record = project / RUN_REL
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text("{\"k\": \"orchr47 step record\"}\n", encoding="utf-8")
    os.symlink("index.json", project / ".factory" / "local" / "link-to-cache.json")
    os.symlink(
        "runs/RUN-1/steps/w/s.json",
        project / ".factory" / "local" / "link-to-record.json",
    )
    return project


def fire(project, payload):
    payload.setdefault("session_id", "sess_iw")
    payload["cwd"] = payload.get("cwd", str(project))
    env = base_env(project)
    env["HOME"] = env.get("HOME", str(project.parent))
    env.setdefault("CLAUDE_PLUGIN_ROOT", str(helpers.PLUGIN))
    return helpers.run_hook(payload, "gate", entries=(ROW,), env=env)


def verdict(code: int, err: str) -> tuple[int, str]:
    """The verdict a fire answers: the exit and the block's tag — the message's
    remedy, path and nonce differ between the two files by design."""
    tag = re.search(r"read-walls/([a-z_]+)", err)
    return code, tag.group(1) if tag else ""


def forms(project):
    """(name, tool, cache input, record input): every way the walls name a read
    at the cache and its twin at the run record."""
    root = str(project)
    cache = str(project / CACHE_REL)
    record = str(project / RUN_REL)
    cache_link = str(project / ".factory" / "local" / "link-to-cache.json")
    record_link = str(project / ".factory" / "local" / "link-to-record.json")
    local_dir = str(project / ".factory" / "local")
    return (
        ("read", "Read", {"file_path": cache}, {"file_path": record}),
        (
            "read_symlink",
            "Read",
            {"file_path": cache_link},
            {"file_path": record_link},
        ),
        ("shell_cat", "Bash", {"command": "cat " + cache}, {"command": "cat " + record}),
        (
            "shell_redirect",
            "Bash",
            {"command": "wc -c < " + cache},
            {"command": "wc -c < " + record},
        ),
        (
            "shell_cat_symlink",
            "Bash",
            {"command": "cat " + cache_link},
            {"command": "cat " + record_link},
        ),
        (
            "grep_file",
            "Grep",
            {"pattern": "k", "path": cache},
            {"pattern": "k", "path": record},
        ),
        (
            "grep_from_local",
            "Grep",
            {"pattern": "k", "path": local_dir},
            {"pattern": "k", "path": local_dir},
        ),
        (
            "grep_from_root",
            "Grep",
            {"pattern": "k", "path": root},
            {"pattern": "k", "path": root},
        ),
        (
            "glob_from_local",
            "Glob",
            {"pattern": "**/*.json", "path": local_dir},
            {"pattern": "**/*.json", "path": local_dir},
        ),
        (
            "glob_from_root",
            "Glob",
            {"pattern": "**/*.json", "path": root},
            {"pattern": "**/*.json", "path": root},
        ),
    )


@pytest.mark.parametrize("row_name,agent", ROW_AGENT)
def test_the_cache_answers_as_a_run_record(world, row_name, agent):
    project = world
    for form_name, tool, cache_input, record_input in forms(project):
        cache_payload = tool_payload(tool, cache_input, agent=agent)
        record_payload = tool_payload(tool, record_input, agent=agent)
        cache_code, _out, cache_err = fire(project, cache_payload)
        record_code, _out, record_err = fire(project, record_payload)
        assert verdict(cache_code, cache_err) == verdict(record_code, record_err), (
            row_name,
            form_name,
            cache_err,
            record_err,
        )


@pytest.mark.parametrize("row_name,agent", ROW_AGENT)
def test_every_row_is_refused_the_cache(world, row_name, agent):
    project = world
    payload = tool_payload("Read", {"file_path": str(project / CACHE_REL)}, agent=agent)
    if row_name == "vsdd-factory:spike-runner":
        # The runner's ledger entry rides in the join (spike-bounds): one whose
        # read_deny lacks `cache` — an asker's walls as written before this
        # round — still leaves the runner refused, because the runner's own row
        # denies the cache (the ruling, part 3).
        from tests.unit import test_registers_spikes_support as rs_sup

        rs_sup.write_entry(project, SPIKE_ENTRY)
    code, _out, err = fire(project, payload)
    assert code == 10, (row_name, err)
    assert "read-walls/class_denied" in err, (row_name, err)
    # the refusal names the class the row is denied, and its remedy of its own
    # (fix-index-wall-C1-2): the lock is not the whole answer for the cache
    assert "cache class" in err, (row_name, err)
    # both sentences of the remedy, every row alike (fix-index-wall-C2-2):
    # the artifact's frontmatter through vsdd list, and, for the rows without
    # a shell, the way that works
    assert "vsdd list <kind>" in err, (row_name, err)
    assert (
        "without a shell, work from what your prompt gives you, "
        "or return blocked and say what you need"
    ) in err, (row_name, err)


def test_the_whole_registry_refuses_the_implementer_the_cache(world):
    # the orchestrating session's probe's shape: the real entry, whole
    project = world
    payload = tool_payload("Read", {"file_path": str(project / CACHE_REL)})
    payload.setdefault("session_id", "sess_iw")
    payload["cwd"] = str(project)
    env = base_env(project)
    env["HOME"] = env.get("HOME", str(project.parent))
    env.setdefault("CLAUDE_PLUGIN_ROOT", str(helpers.PLUGIN))
    code, _out, err = helpers.run_hook(payload, "gate", entries=None, env=env)
    assert code == 10, err
    assert "read-walls/class_denied" in err, err
    assert "cache class" in err, err


def test_the_scenario_reviewer_is_refused_the_review_patch(world):
    # fix-index-wall-C1-4: the patch of ``review prepare diff`` is written under
    # .factory/local/evidence/ and carries the product text the row denies, so
    # the scenario-reviewer's row denies evidence as the holdout-evaluator's has
    project = world
    patch = project / ".factory" / "local" / "evidence" / "on-demand" / "diff.x.patch"
    patch.parent.mkdir(parents=True, exist_ok=True)
    patch.write_text("MKLZ22 product text\n", encoding="utf-8")
    payload = tool_payload("Read", {"file_path": str(patch)}, agent="vsdd-factory:scenario-reviewer")
    code, _out, err = fire(project, payload)
    assert code == 10, err
    assert "read-walls/class_denied" in err, err
    assert "evidence class" in err, err
