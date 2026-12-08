"""Package K2 hooks: the calls the four skills lead the main session to
(plan ``rewrite/plans/widen/wave-3/skills-authoring.md`` sections 1.4, 7, H;
environment of ``wave-3/ORDER.md`` 6.4).

- h1: every filled line of 3.2 to 3.5, as the main session through the full
  registry, exits 0 and the runner rewrites the call with its caller marker;
  the break composes one line with an unquoted ``$HOME``, which the grammar
  refuses to rewrite.
- h2: main's Write of the draft and of a deferred entry passes
  ``write-scopes``; a contract is ``class_not_granted`` (R1).
- h3: main's ``Agent`` call for each of the eleven types exits 0 through the
  full registry; the break narrows ``[main].dispatch`` in a launch copy and
  the dispatch is denied.
- h4: per row of the type and lens tables, the row's agent writes a new file
  at the sample path and main does not; the holdout block prints its route;
  an existing report is create-only; the break grants ``holdout`` to the
  architect in a launch copy and the refusal leans on the row.
- h5: the technical-writer's ``docs`` write outside a story worktree is
  ``story_only`` and passes inside one; the break drops ``story_only`` in a
  launch copy and the pass leans on the row.
"""

from __future__ import annotations

import json
import subprocess

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from tests.unit import story_ready
from tests.unit import test_skills_authoring_support as S
from vsdd.hooks import registry

ROW_WRITE = next(entry for entry in registry.RULES if entry.id == "write-scopes")
ROW_WALLS = next(entry for entry in registry.RULES if entry.id == "read-walls")


#: A holdout scenario's valid form: the artifacts rule reads every launch
#: run, so the break's written content is the kind's own.
HOLDOUT_CONTENT = (
    "---\nid: HS-001\ntitle: the scenario reads back\nstatus: active\n"
    "contracts: []\ncategory: \nmust_pass: \n---\n"
    "One line saying what the scenario proves.\n"
)


@pytest.fixture(scope="module")
def root(tmp_path_factory):
    root = story_ready.make_project(tmp_path_factory.mktemp("skills-authoring"))
    from tests.unit._repo import set_keys

    set_keys(root, "paths", docs=["docs/**"])
    return root


def _payload(root, tool, tool_input, agent=""):
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "session_id": "sess-skills-authoring",
        "cwd": str(root),
        "permission_mode": "default",
        "tool_input": tool_input,
    }
    if agent:
        payload["agent_id"] = "agent-k2"
        payload["agent_type"] = agent
    return payload


def _run_full(root, tool, tool_input, agent=""):
    return helpers.run_hook(
        _payload(root, tool, tool_input, agent), "gate", env=base_env(root)
    )


def _run_write(root, tool, tool_input, agent=""):
    return helpers.run_hook(
        _payload(root, tool, tool_input, agent), "gate", entries=(ROW_WRITE,), env=base_env(root)
    )


def _allowed(root, tool, tool_input, agent="", entries="full"):
    run = _run_full if entries == "full" else _run_write
    code, _out, err = run(root, tool, tool_input, agent)
    assert code == 0, (tool, tool_input, err)


def _blocked(root, tool, tool_input, tag, agent="", entries="write"):
    code, _out, err = _run_write(root, tool, tool_input, agent)
    assert code == 10, (tool, tool_input, err)
    assert tag in err, (tag, err)


# --- h1 ---------------------------------------------------------------------


def test_h1_bash_lines_as_main(root):
    """W1, W9: each filled line as main exits 0 and the runner rewrites the
    call with its caller marker."""
    for line in S.corpus_lines():
        code, out, err = _run_full(root, "Bash", {"command": line})
        assert code == 0, (line, err)
        assert "VSDD_CALLER=" in out, (line, out)


def test_h1_bash_break_unquoted_home(root):
    """The break: a line with an unquoted ``$HOME`` in its free text gets no
    marker rewrite, so the passing lines lean on the grammar; the hook
    refuses the line, an approval line spelled not as one plain call, and
    names it to run alone."""
    line = "vsdd defer add --title $HOME/now --json"
    code, out, err = _run_full(root, "Bash", {"command": line})
    assert code == 10, (line, err)
    assert "gate-guard/not_alone" in err, (line, err)
    assert "VSDD_CALLER=" not in out, (line, out)


# --- h2 ---------------------------------------------------------------------


def test_h2_main_writes(root):
    """W1, W3, R1: the draft and a deferred entry pass; a contract is
    ``class_not_granted``."""
    draft = root / ".factory" / "specs" / "product" / "brief.md"
    _allowed(root, "Write", {"file_path": str(draft), "content": "draft\n"}, entries="write")
    entry = root / ".factory" / "deferred" / "k2-entry.md"
    _allowed(root, "Write", {"file_path": str(entry), "content": "entry\n"}, entries="write")
    contract = root / ".factory" / "specs" / "product" / "contracts" / "payments.md"
    _blocked(root, "Write", {"file_path": str(contract), "content": "terms\n"},
             "write-scopes/class_not_granted")


# --- h3 ---------------------------------------------------------------------


def test_h3_dispatches(root):
    """W3, W4, W7: main's Agent call for each of the eleven types exits 0
    through the full registry."""
    assert len(S.DISPATCHED) == 11
    for agent in S.DISPATCHED:
        call = {"subagent_type": f"vsdd-factory:{agent}", "prompt": "Method: probe."}
        _allowed(root, "Agent", call)


def test_h3_dispatch_break(tmp_path, root):
    """The break: with ``[main].dispatch`` narrowed in a launch copy, the
    architect dispatch is denied."""
    launch, plugin = helpers.launch_copy(tmp_path)
    walls = plugin / "py" / "vsdd" / "policy" / "walls.toml"
    text = walls.read_text(encoding="utf-8")
    row_at = text.index("[main]")
    dispatch_at = text.index('dispatch = ["*"]', row_at)
    walls.write_text(
        text[:dispatch_at] + 'dispatch = ["vsdd-factory:clerk"]' + text[dispatch_at + len('dispatch = ["*"]'):],
        encoding="utf-8",
    )
    payload = _payload(
        root, "Agent", {"subagent_type": "vsdd-factory:architect", "prompt": "Method: probe."}
    )
    result = helpers.launch(
        "sh", launch, ["hook", "gate"], root,
        stdin_text=json.dumps(payload),
        env={"VSDD_EVENTS_DIR": str(root / ".factory" / "local" / "events")},
    )
    assert result.returncode == 2, (result.stdout, result.stderr)
    assert "dispatch_denied" in result.stderr, result.stderr


# --- h4 ---------------------------------------------------------------------


#: Sample paths per agent: a new file each row's agent may write (W4, W5,
#: W7, W8). The technical-writer's docs path is h5's.
SAMPLES = (
    ("vsdd-factory:architect", ".factory/specs/architecture/decisions/k2-sample.md"),
    ("vsdd-factory:product-owner", ".factory/specs/product/k2-sample.md"),
    ("vsdd-factory:product-owner", ".factory/holdout/HS-001.md"),
    ("vsdd-factory:story-writer", ".factory/stories/k2-sample.md"),
    ("vsdd-factory:ux-designer", ".factory/specs/ux/k2-sample.md"),
    ("vsdd-factory:researcher", ".factory/research/2026-11-29-k2-sample.md"),
    ("vsdd-factory:codebase-analyzer", ".factory/analysis/k2-sample.md"),
    ("vsdd-factory:adversary", ".factory/reviews/2026-11-29-specs-1.md"),
    ("vsdd-factory:code-reviewer", ".factory/reviews/2026-11-29-diff-1.md"),
    ("vsdd-factory:security-reviewer", ".factory/reviews/2026-11-29-security-1.md"),
    ("vsdd-factory:ui-reviewer", ".factory/reviews/2026-11-29-ui-1.md"),
)


def test_h4_owner_writes(root):
    """W4, W5, W7, W8: per table row, as its agent, a new file at the sample
    path passes ``write-scopes``; as main the same write blocks."""
    for agent, sample in SAMPLES:
        content = HOLDOUT_CONTENT if sample.endswith("HS-001.md") else "x\n"
        _allowed(root, "Write", {"file_path": str(root / sample), "content": content},
                 agent=agent, entries="write")
        if sample.endswith("HS-001.md"):
            continue  # granted to the product-owner; its block is architect's break
        _blocked(root, "Write", {"file_path": str(root / sample), "content": content},
                 "class_not_granted")


def _conform_samples():
    """One sample path per owned row of the conform table (W5, D6): the row's
    agent writes a new file under ``.factory/`` at its prefix; a file row is
    its own path."""
    samples = []
    for prefix, _exclusion, agent, _method in S.CONFORM_ROWS:
        if not agent:
            continue
        tail = prefix if not prefix.endswith("/") else prefix + "k2-conf-samp.md"
        samples.append((f"vsdd-factory:{agent}", ".factory/" + tail))
    return samples


def test_h4_conform_rows_to_the_walls(root):
    """W5, D6: every owned row of the conform table carries its prefix to
    ``write-scopes`` -- the row's agent writes, main does not. The two
    agentless rows are the person's routes: main writes those."""
    for agent, sample in _conform_samples():
        content = HOLDOUT_CONTENT if "/holdout/" in sample else "x\n"
        _allowed(root, "Write", {"file_path": str(root / sample), "content": content},
                 agent=agent, entries="write")
        _blocked(root, "Write", {"file_path": str(root / sample), "content": content},
                 "class_not_granted")
    for prefix, _exclusion, agent, _method in S.CONFORM_ROWS:
        if agent:
            continue
        tail = prefix if not prefix.endswith("/") else prefix + "k2-conf-samp.md"
        _allowed(root, "Write", {"file_path": str(root / ".factory" / tail), "content": "x\n"},
                 entries="write")


def test_h4_conform_exclusions_to_the_walls(root):
    """W5, D6 (WR-skills-authoring-4): a row's exclusion is excluded -- the
    row's agent writing under the excluded prefix is refused with
    ``class_code_only``, the class of a directory the tool alone writes."""
    refused = 0
    for prefix, exclusion, agent, _method in S.CONFORM_ROWS:
        if not agent or not exclusion:
            continue
        tail = prefix + exclusion
        tail = tail if not exclusion.endswith("/") else tail + "k2-conf-samp.md"
        content = HOLDOUT_CONTENT if "holdout" in tail else "x\n"
        _blocked(
            root, "Write",
            {"file_path": str(root / ".factory" / tail), "content": content},
            "write-scopes/class_code_only", agent=f"vsdd-factory:{agent}",
        )
        refused += 1
    assert refused == 2, refused  # holdout/evaluations/, research/inputs/


def test_h4_holdout_block_prints_route(root):
    """W8: main's holdout write is refused with the route of the class."""
    holdout = root / ".factory" / "holdout" / "HS-002.md"
    code, _out, err = _run_write(
        root, "Write", {"file_path": str(holdout), "content": HOLDOUT_CONTENT}
    )
    assert code == 10, err
    assert "vsdd-factory:author holdout" in err, err


def test_h4_existing_report_create_only(root):
    """W7: an existing report is create-only for the adversary."""
    report = root / ".factory" / "reviews" / "2026-11-29-existing-1.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("earlier\n", encoding="utf-8")
    _blocked(root, "Write", {"file_path": str(report), "content": "new\n"},
             "create_only", agent="vsdd-factory:adversary")


def test_h4_break_holdout_to_architect(tmp_path, root):
    """The break: ``holdout`` granted to the architect in a launch copy, the
    refusal of the architect's holdout write is gone."""
    launch, plugin = helpers.launch_copy(tmp_path)
    walls = plugin / "py" / "vsdd" / "policy" / "walls.toml"
    text = walls.read_text(encoding="utf-8")
    row_at = text.index('["vsdd-factory:architect"]')
    write_at = text.index('write = ["spec-arch"]', row_at)
    walls.write_text(
        text[:write_at] + 'write = ["spec-arch", "holdout"]' + text[write_at + len('write = ["spec-arch"]'):],
        encoding="utf-8",
    )
    payload = _payload(
        root, "Write",
        {"file_path": str(root / ".factory" / "holdout" / "HS-002.md"),
         "content": HOLDOUT_CONTENT.replace("id: HS-001", "id: HS-002")},
        agent="vsdd-factory:architect",
    )
    result = helpers.launch(
        "sh", launch, ["hook", "gate"], root,
        stdin_text=json.dumps(payload),
        env={"VSDD_EVENTS_DIR": str(root / ".factory" / "local" / "events")},
    )
    assert result.returncode == 0, (result.stdout, result.stderr)


# --- h5 ---------------------------------------------------------------------


def _story_worktree(root, story: str = "S-9.01") -> None:
    base = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()
    tree = root / ".worktrees" / story
    if not tree.exists():
        subprocess.run(
            ["git", "-C", str(root), "worktree", "add", "-b", f"story/{story}", str(tree), base],
            capture_output=True, text=True, check=True,
        )


def test_h5_doc(root):
    """R3, M2: the technical-writer's docs write outside a story worktree is
    ``story_only``; the same write inside one passes."""
    outside = root / "docs" / "guide.md"
    _blocked(root, "Write", {"file_path": str(outside), "content": "guide\n"},
             "story_only", agent="vsdd-factory:technical-writer")
    _story_worktree(root)
    inside = root / ".worktrees" / "S-9.01" / "docs" / "guide.md"
    _allowed(root, "Write", {"file_path": str(inside), "content": "guide\n"},
             agent="vsdd-factory:technical-writer", entries="write")


def test_h5_break_story_only(tmp_path, root):
    """The break: ``story_only`` dropped from the technical-writer's row in a
    launch copy, the outside write passes."""
    _story_worktree(root)
    launch, plugin = helpers.launch_copy(tmp_path)
    walls = plugin / "py" / "vsdd" / "policy" / "walls.toml"
    text = walls.read_text(encoding="utf-8")
    row_at = text.index('["vsdd-factory:technical-writer"]')
    only_at = text.index("story_only = true", row_at)
    walls.write_text(text[:only_at] + text[only_at + len("story_only = true"):], encoding="utf-8")
    payload = _payload(
        root, "Write",
        {"file_path": str(root / "docs" / "guide.md"), "content": "guide\n"},
        agent="vsdd-factory:technical-writer",
    )
    result = helpers.launch(
        "sh", launch, ["hook", "gate"], root,
        stdin_text=json.dumps(payload),
        env={"VSDD_EVENTS_DIR": str(root / ".factory" / "local" / "events")},
    )
    assert result.returncode == 0, (result.stdout, result.stderr)
