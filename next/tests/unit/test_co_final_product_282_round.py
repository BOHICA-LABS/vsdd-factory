"""The round co-final-product-282: ORCH-1455's clause and its copies.

ORCH-1455 (blocker, the first bare brownfield leg): the harness chore could
not create the runner the configured test command names wherever the
configuration classes the runner's folder as ``harness`` — the class the
product's own recover-and-apply can put the folder in (the leg applied
``harness = ["tools/**"]``, ``source = ["tally/**"]``). The ruling's way (A):
the wall is made level with its page with one clause,
``harness:create@toolchain``, on the row of ``vsdd-factory:devops``, and
every copy of the grant is brought level: the story workflow's mirror, the
roster lint's fixture, the case table, and the rule's page; the architecture
method says in one sentence where the runner may stand (G5, words alone).
The red-first hook cases on the leg's own [paths] stand in
``tests/hooks/test_fix_harness_grant.py``; this file pins the texts and the
row. Pages read through ``tests.design.design_path``, the design's single
reader; the walls row through the shipped loader.
"""

from __future__ import annotations

import tomllib

from tests.tree import tree_path

THREE_GRANTS = (
    "`source:create@toolchain`, `tests:create@toolchain` and `harness:create@toolchain` "
    "are the same shape for the harness chore"
)

RUNNER_SENTENCE = (
    "the folder of the runner the configured test command names may be classed "
    "`source`, `tests` or `harness` — the three classes in which the harness "
    "chore's agent may create a file"
)

CASE_ROW = "m10-devops-creates-the-runner-where-paths-classes-its-folder-harness"


def _joined(text: str) -> str:
    return " ".join(text.split())


class TestOrch1455Clause:
    """One clause on the devops row, and every copy level with it."""

    def test_the_shipped_walls_row_holds_the_clause(self):
        """The row of devops answers for the class harness at the toolchain
        chore, beside the two grants of ORCH-480 (contains, not a whole
        listing: other rounds may widen the row by their own rulings)."""
        from vsdd.policy import load

        write = load("walls")["vsdd-factory:devops"]["write"]
        for grant in (
            "harness:create@toolchain",
            "source:create@toolchain",
            "tests:create@toolchain",
            "source:create@repo-setup",
            "tests:create@repo-setup",
        ):
            assert grant in write, (grant, write)

    def test_the_rule_page_names_the_three_grants_same_shape(self):
        page = _joined(tree_path("rewrite/spec/rules/write-scopes.md").read_text(encoding="utf-8"))
        assert THREE_GRANTS in page, page

    def test_the_rule_page_case_table_holds_the_harness_folder_case(self):
        page = _joined(tree_path("rewrite/spec/rules/write-scopes.md").read_text(encoding="utf-8"))
        assert "classes the runner's folder as `harness` (allowed" in page, page

    def test_the_case_table_carries_the_harness_folder_case(self):
        table = tomllib.loads(
            tree_path("next/tests/hooks/cases/write-scopes.toml").read_text(encoding="utf-8")
        )
        rows = [case for case in table["scope_case"] if case["name"] == CASE_ROW]
        assert len(rows) == 1, f"{CASE_ROW}: {len(rows)} rows"
        row = rows[0]
        assert row["project"] == "toolchain-story-harness"
        assert row["expect"] == {"outcome": "allow"}
        assert row["set"]["tool_input.file_path"].endswith("/tools/junit_runner.py")

    def test_the_architecture_method_says_where_the_runner_may_stand(self):
        method = tree_path("next/plugins/vsdd-factory/methods/architecture.md").read_text(encoding="utf-8")
        assert RUNNER_SENTENCE in _joined(method), method


class TestWordCopies:
    """The copies of the grant written in words, which the grep for
    ``tests:create@toolchain`` does not find, name the class harness too
    (finding co-final-product-282-C1-4)."""

    def test_the_agent_page_names_harness_in_the_toolchain_grant(self):
        page = _joined(tree_path("rewrite/spec/agents/devops.md").read_text(encoding="utf-8"))
        assert (
            "in a chore story whose `impl_method` is `toolchain` (the harness of a codebase "
            "with no suite) it may create new files in `source` and `tests`, and new files "
            "of the class `harness` (`harness:create@toolchain`, wherever the configuration "
            "classes the runner's folder), the runner and a first test among them, and the "
            "story's own; a change of a harness file of the base stays blocked" in page
        ), page

    def test_the_workflow_page_names_the_harness_file_for_a_toolchain_chore(self):
        page = _joined(tree_path("rewrite/spec/workflows/story.md").read_text(encoding="utf-8"))
        assert (
            "in a toolchain chore, a new source or test file or new files of the class "
            "`harness` — the runner and a first test among them — or one this story created" in page
        ), page

    def test_the_agent_page_writes_paragraph_names_the_three_classes(self):
        """(co-final-product-282-r3-C1-1) The Writes paragraph of the agent's page is
        pinned whole, not only once per page beside the Walls sentence: it names the
        three classes of the toolchain grant — new source and test files beside new files
        of the class `harness` — and not the older words that made the runner and a first
        test the whole grant."""
        page = tree_path("rewrite/spec/agents/devops.md").read_text(encoding="utf-8")
        paragraph = _joined(
            next(block for block in page.split("\n\n") if block.startswith("Writes:"))
        )
        assert (
            "new source and test files and new files of the class `harness`" in paragraph
        ), paragraph
        assert "a first test, each a new file" not in paragraph, paragraph

    def test_every_page_speaks_of_the_grant_as_new_files_of_the_class_harness(self):
        """(T8) of the r3 ruling: the clause is for the class, not for the
        runner and a first test alone. Where a page speaks of the grant it
        says 'new files of the class `harness`', and the rule's page keeps
        the runner and a first test as its example and says that a change of
        a harness file of the base stays blocked."""
        pages = (
            "rewrite/spec/rules/write-scopes.md",
            "rewrite/spec/agents/devops.md",
            "rewrite/spec/workflows/story.md",
        )
        for row in pages:
            page = _joined(tree_path(row).read_text(encoding="utf-8"))
            assert "new files of the class `harness`" in page, (row, page)
            assert "a change of a harness file of the base stays blocked" in page, (row, page)
        rule = _joined(tree_path(pages[0]).read_text(encoding="utf-8"))
        assert "that runner and a first test among them" in rule, rule
        assert "may create that runner and a first test, new files" not in rule, rule

    def test_the_rule_page_holds_the_settled_toolchain_sentence_whole(self):
        """(co-final-product-438-C1-1) The rule page's harness chore sentence is pinned
        whole, not only through the once-per-page words of (T8): the settled sentence
        names the classes `source` and `tests` beside the class `harness` and the files
        the story made. Narrowing it back to the (T8) words — the classes dropped,
        break row cfp282-rule-page-toolchain-sentence-unpinned — leaves this red."""
        page = _joined(tree_path("rewrite/spec/rules/write-scopes.md").read_text(encoding="utf-8"))
        assert (
            "`devops` may create new files of the classes `source` and `tests` and new files "
            "of the class `harness` — that runner and a first test among them — and the files "
            "the story made" in page
        ), page

    def test_the_moved_shipped_scripts_section_names_the_write_rule_check(self):
        """(co-final-product-438-C1-2) The section that moved from the write rule's page
        says whose check 2 and whose block it means: the script-origin page has no
        check 2 of its own — its numbered list under ``What it does`` has item 2 as
        Record late. Unnaming it again (break row
        cfp282-moved-section-check-2-unnamed) leaves this red."""
        page = tree_path("rewrite/spec/rules/script-origin.md").read_text(encoding="utf-8")
        section = _joined(
            page.split("## Shipped scripts only (decision D36; built when the build widens)", 1)[1]
        )
        assert "check 2 of [[rule:write-scopes]]" in section, section
        assert "so check 2 blocks" not in section, section
