"""fix-story-method-names (ORCH-526): the one reader of the shipped stage
methods and the refusal at the write. A story whose ``impl_method`` or
``tests_method`` names a method the stage's agent does not list — the shipped
``agents/<agent>.md``'s ``## Method`` list, trimmed to names whose file the
plugin ships — is refused at the write ``frontmatter_invalid``, through the
in-process runner of the rule's tests (nothing executed, no session started).
The valid overrides, and both keys empty or absent, answer as on the base;
the reader fails closed where it cannot read an agent's list."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest

import tests.hooks.runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.hooks import registry
from vsdd.policy import load as load_policy
from vsdd.rules import artifacts as RA

ROW = {row.id: row for row in registry.RULES}["artifacts"]

STORY_REL = ".factory/stories/E-9/S-9.02.md"


def story_text(kind, impl, tests, ident="S-9.02"):
    """One story's text: each stage-method key written only when not None."""
    lines = [
        "---",
        f'id: "{ident}"',
        "title: Ingest one",
        "status: draft",
        "cycle: c-1",
        f"kind: {kind}",
        "priority: P0",
        "criticality: high",
        "contracts: [BC-1.00.001]",
    ]
    if impl is not None:
        lines.append(f"impl_method: {impl}")
    if tests is not None:
        lines.append(f"tests_method: {tests}")
    return (
        "\n".join(lines)
        + "\n---\n\n## Acceptance criteria\n\n### AC-1 (BC-1.00.001)\n\nIt ingests.\n"
    )


def run_rule(root, tool, text_or_edit):
    """One PreToolUse call through the in-process runner, the rule's row only."""
    tool_input = {"file_path": str(root / STORY_REL)}
    tool_input.update(text_or_edit)
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "session_id": "sess_fix_story_method_names",
        "agent_type": "vsdd-factory:story-writer",
        "agent_id": "agent-1",
        "cwd": str(root),
        "tool_input": tool_input,
    }
    code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=base_env(root))
    return code, err


def write_form(**kw):
    return {"content": story_text(**kw)}


# --- the refusal at the write -------------------------------------------------


def _row_of(kind):
    rows = [row for row in load_policy("artifacts").get("story-kind", []) if row["id"] == kind]
    assert rows, f"a [[story-kind]] row for {kind} is the reader's input"
    return rows[0]


@pytest.mark.parametrize("kind", ["feature", "fix", "port", "facade", "docs", "chore", "harness"])
def test_write_impl_method_direct_is_refused_for_every_kind(kind, tmp_path):
    """`impl_method: direct` is refused on every kind with an implement
    stage: the reason names the key, the word, the kind's implement agent
    (read from its row) and its list (in the file's order, introduced by
    `its methods:`)."""
    agent = _row_of(kind)["implement_agent"]
    root = helpers.make_project(tmp_path)
    code, err = run_rule(root, "Write", write_form(kind=kind, impl="direct", tests=None))
    assert code != 0, err
    assert "artifacts/frontmatter_invalid" in err, err
    assert "impl_method `direct`" in err, err
    assert agent in err, err
    assert "its methods:" in err, err
    assert "leave the key empty" in err, err


@pytest.mark.parametrize("kind", ["feature", "fix", "port"])
def test_write_tests_method_direct_is_refused_where_a_tests_stage_exists(kind, tmp_path):
    """`tests_method: direct` is refused on every kind with a tests stage:
    the reason names the key, the word, the stage's agent (read from its
    row) and its list."""
    agent = _row_of(kind)["tests_agent"]
    root = helpers.make_project(tmp_path)
    code, err = run_rule(root, "Write", write_form(kind=kind, impl=None, tests="direct"))
    assert code != 0, err
    assert "artifacts/frontmatter_invalid" in err, err
    assert "tests_method `direct`" in err, err
    assert agent in err, err
    assert "its methods:" in err, err


def test_write_method_of_another_agent_is_refused(tmp_path):
    """A method of ANOTHER stage's agent is refused too: `failing-tests` is
    the test-writer's, not the implementer's; `tdd` is the implementer's,
    not the test-writer's."""
    row = _row_of("feature")
    root = helpers.make_project(tmp_path)
    code, err = run_rule(
        root, "Write", write_form(kind="feature", impl="failing-tests", tests=None)
    )
    assert code != 0, err
    assert "impl_method `failing-tests`" in err, err
    assert row["implement_agent"] in err, err
    code, err = run_rule(root, "Write", write_form(kind="feature", impl=None, tests="tdd"))
    assert code != 0, err
    assert "tests_method `tdd`" in err, err
    assert row["tests_agent"] in err, err


def test_write_tests_method_on_a_kind_without_a_tests_stage_is_refused(tmp_path):
    """A `tests_method` on a kind with no tests stage is refused with a
    reason that says so."""
    root = helpers.make_project(tmp_path)
    code, err = run_rule(
        root, "Write", write_form(kind="chore", impl=None, tests="failing-tests")
    )
    assert code != 0, err
    assert "artifacts/frontmatter_invalid" in err, err
    assert "tests_method `failing-tests`" in err, err
    assert "no tests stage" in err, err


def test_edit_turning_a_valid_key_into_direct_is_refused(tmp_path):
    """An Edit that turns a valid `impl_method` into `direct` is refused
    like the Write of the same text."""
    root = helpers.make_project(tmp_path)
    path = root / STORY_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(story_text("feature", "ui-implementation", "ui-tests"), encoding="utf-8")
    code, err = run_rule(
        root,
        "Edit",
        {"old_string": "impl_method: ui-implementation", "new_string": "impl_method: direct"},
    )
    assert code != 0, err
    assert "artifacts/frontmatter_invalid" in err, err
    assert "impl_method `direct`" in err, err


# --- the bound: empty and valid keys answer as on the base --------------------


@pytest.mark.parametrize(
    "kind,impl,tests",
    [
        ("feature", "ui-implementation", "ui-tests"),
        ("chore", "toolchain", None),
        ("chore", "repo-setup", ""),
        ("feature", "", ""),
        ("feature", None, None),
    ],
)
def test_valid_and_empty_keys_are_allowed(kind, impl, tests, tmp_path):
    """The valid overrides, and both keys empty or absent, are allowed:
    exactly as the base answered them in the measure-first pass."""
    root = helpers.make_project(tmp_path)
    code, err = run_rule(root, "Write", write_form(kind=kind, impl=impl, tests=tests))
    assert code == 0, err
    assert "artifacts/" not in err, err


def test_every_kind_rows_own_default_methods_are_allowed(tmp_path):
    """The reader, over every [[story-kind]] row and each stage: a story
    with neither key, and one whose keys name the row's own default methods,
    answers no problem — the defaults are read from the rows, never typed."""
    kinds = load_policy("artifacts").get("story-kind", [])
    assert kinds, "the story-kind rows are the reader's input"
    for row in kinds:
        meta = {"kind": row["id"]}
        assert RA.story_method_problems(STORY_REL, _text_of(meta)) == [], row["id"]
        if row.get("implement_agent"):
            meta["impl_method"] = row.get("implement_method", "")
        if row.get("tests_agent"):
            meta["tests_method"] = row.get("tests_method", "")
        assert RA.story_method_problems(STORY_REL, _text_of(meta)) == [], row["id"]


def _text_of(meta):
    lines = ["---", 'id: "S-9.02"', "title: Ingest one", "status: draft", "cycle: c-1"]
    lines.extend(f"{key}: {value}" for key, value in meta.items())
    return (
        "\n".join(lines)
        + "\n---\n\n## Acceptance criteria\n\n### AC-1 (BC-1.00.001)\n\nIt ingests.\n"
    )


# --- the reader itself ---------------------------------------------------------


def test_reader_answers_one_sentence_per_bad_key(tmp_path):
    """Both keys bad: one problem a key, the implementer's sentence first."""
    text = story_text("feature", "direct", "direct")
    problems = RA.story_method_problems(STORY_REL, text)
    assert len(problems) == 2
    assert problems[0].code == "frontmatter_invalid"
    assert problems[0].severity == "error"
    assert "impl_method `direct`" in problems[0].message
    assert "tests_method `direct`" in problems[1].message


def test_reader_fails_closed_when_an_agent_file_lists_nothing(tmp_path):
    """A copy of the plugin whose implementer's file lists no method: a
    story naming an impl method gets a problem that names the file, never a
    pass."""
    copy = Path(tmp_path) / "plugin"
    shutil.copytree(Path(RA.__file__).resolve().parents[3], copy)
    agent = copy / "agents" / "implementer.md"
    text = agent.read_text(encoding="utf-8")
    stripped = _without_list(text)
    assert stripped != text
    agent.write_text(stripped, encoding="utf-8")
    problems = RA.story_method_problems(
        STORY_REL, story_text("feature", "direct", None), root=copy
    )
    assert problems, "the reader must not pass where it cannot read the list"
    assert "agents/implementer.md" in problems[0].message


def test_reader_fails_closed_when_an_agent_file_is_missing(tmp_path):
    """A root with no agents folder at all: a story naming an impl method
    gets a problem that names the file, never a pass."""
    problems = RA.story_method_problems(
        STORY_REL, story_text("feature", "direct", None), root=Path(tmp_path) / "nowhere"
    )
    assert problems, "the reader must not pass where it cannot read the file"
    assert "agents/implementer.md" in problems[0].message


def test_reader_refuses_a_listed_method_whose_file_is_not_shipped(tmp_path):
    """A copy of the plugin whose methods/tdd.md is gone: `tdd` is still a
    method the implementer's file lists, but the plugin no longer ships it,
    so `impl_method: tdd` is refused and the refusal's list of the agent's
    methods no longer names tdd."""
    copy = Path(tmp_path) / "plugin"
    shutil.copytree(Path(RA.__file__).resolve().parents[3], copy)
    (copy / "methods" / "tdd.md").unlink()
    problems = RA.story_method_problems(
        STORY_REL, story_text("feature", "tdd", None), root=copy
    )
    assert len(problems) == 1
    assert problems[0].code == "frontmatter_invalid"
    assert problems[0].severity == "error"
    assert "impl_method `tdd`" in problems[0].message
    # The offered list proper (between `its methods:` and the remedy): the
    # kind's own default in the remedy's parentheses may still be tdd.
    offered = problems[0].message.split("its methods:", 1)[1].split(";", 1)[0]
    names = [name.strip() for name in offered.split(",")]
    assert "tdd" not in names, problems[0].message


def _without_list(text):
    """The agent file's text with its `Your methods: ...` sentence removed
    (the sentence sits mid-line in the `## Method` paragraph)."""
    stripped = re.sub(r"Your methods: .*?\.", "", text, count=1)
    return stripped
