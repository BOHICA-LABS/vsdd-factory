"""The round's own lint: fix-flag-contracts (ORCH-465).

One condition, said three times: the section ``Feature flags`` of
``methods/recover-contracts.md``, the product-owner's row of
``rewrite/spec/tables/flag-duties.toml``, and the sentence of
``rewrite/spec/topics/flag-system-choice.md`` ("The proposal") name the
toolchain file's ``[flags]`` table that says ``enabled = true`` as the
condition under which the four flag contracts are written at an ingest;
with no such table -- or with one that does not say ``enabled = true`` --
no flag contract is written and ``summary`` says that the factory manages
no flag system for this project.

Each clause is held word for word, as a constant of this file. The
round's first lint held words only ("carries a `[flags]` table"), and a
clone whose condition was inverted passed it (confirmed 2026-12-05, part
4 of the finding): a no-flag ingest always leaves a ``[flags]`` table,
holding ``detected`` (methods/architecture.md "In every architecture
scope: write ``flags.detected`` ... after an ingest";
tables/flag-config-keys.toml, ``flags.detected`` required after an
ingest; F-CHOICE's ``no_detected`` refuses an ingested project without
the table), so the table's mere presence is true at every ingest. The
condition is therefore the proposal, read from the file with no command:
the table says ``enabled = true``.

The file loads ``tests/lint/test_flag_duties.py`` as the lints load one
another and uses what it exports (``sections_of``, its reader of the
methods, ``flag_duty_problems``, ``fact_way_problems``); the table and the
topic are reached through ``CK.design_path`` of ``tools/check.py``, never
by a path built above the tree's root.

Measured on the base (commit dba950e3, 2026-12-05): the live suite of
``test_flag_duties.py`` reads 64 passed, and its opener clause answers no
problem on the old sentence, which opens with ``Only when`` too -- the
defect is what the condition says, not its form.

Standard library only.
"""

from __future__ import annotations

import importlib.util
import tomllib
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"


def _load(name: str, relative: str):
    spec = importlib.util.spec_from_file_location(name, NEXT / relative)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


FD = _load("ffc_flag_duties", "tests/lint/test_flag_duties.py")
CK = FD.CK

METHOD = "recover-contracts"

#: The section's condition sentence, word for word: the first sentence of
#: the section ``Feature flags`` of the method.
METHOD_CONDITION = (
    "Only when the toolchain file of this ingest, the file `toolchain.toml` "
    "in the module map's directory, carries a `[flags]` table that says "
    "`enabled = true`, does this section apply: the architect found a flag "
    "system in the code or chose one and proposed it."
)

#: The section's no-table clause, word for word: it covers both the absent
#: table and the table a no-flag ingest leaves, which says no
#: ``enabled = true``. The summary's claim is one that is true on every
#: shape the clause covers -- no table, ``detected = false``, a decline
#: (fix-flag-contracts-C2-2, the orchestrating session's wording).
METHOD_NO_TABLE = (
    "With no such table, or with one that does not say `enabled = true`, "
    "write no flag contract, and say in `summary` that the factory manages "
    "no flag system for this project."
)

#: The duty row's recovery clause, word for word (white space folded): the
#: condition scopes the recovery half of the row's duty alone -- the row
#: speaks for requirements, spec-delta and recover-contracts, and only the
#: recovery of the three is an ingest's.
DUTY_ROW_RECOVERY = (
    "at an ingest, recover them from existing code and add what an existing "
    "system lacks as new contracts only when the toolchain file carries a "
    "`[flags]` table that says `enabled = true`; with no such table, write "
    "no flag contract and say in `summary` that the factory manages no flag "
    "system for this project."
)

#: The section's recovery sentence, word for word: the one thing the section
#: tells the product-owner to do when the toolchain file's ``[flags]`` table
#: says ``enabled = true`` (fix-flag-contracts-C2-1: no test held this
#: yes-branch, and a clone without the sentence passed the round's line).
METHOD_RECOVERY = (
    "Recover the contracts the code keeps today as `origin: recovered`, and "
    "add each of the four the existing system lacks as a new contract, each "
    "stating the behaviour its name stands for."
)

#: The topic's sentence, word for word (white space folded).
TOPIC_SENTENCE = (
    "The product-owner writes the four contracts the table names in "
    "`contracts`, where a proposal was made: an ingest whose toolchain "
    "file's `[flags]` table does not say `enabled = true` recovers no flag "
    "contract:"
)

#: The old first sentence of the section, word for word from the base: on
#: a copy of the method it must fail the condition case.
OLD_FIRST_SENTENCE = (
    "Only when the specification is recovered from existing code: recover the "
    "four contracts and add what an existing system lacks as new contracts, "
    "each stating the behaviour its name stands for."
)

#: The toolchain shape a no-flag ingest leaves: a ``[flags]`` table holding
#: ``detected`` and no ``enabled``. F-CHOICE accepts it -- an ingest closure
#: whose toolchain file holds exactly this table measures ``passed = True``
#: with no finding (measured with tests/unit/flags_plan_project.project
#: (flags=False), gate_spec.measure(only='flags')) -- so the table is there
#: at every ordinary ingest, and the round's first condition, the table's
#: mere presence, was true on it. The condition key ``enabled = true`` is
#: absent from the shape.
NO_FLAG_INGEST_SHAPE = "[flags]\ndetected = false"


def _method_text() -> str:
    return FD._read_dir("methods")[METHOD]


def _table() -> dict:
    return tomllib.loads(CK.design_path("tables/flag-duties.toml").read_text(encoding="utf-8"))


def _topic_text() -> str:
    return CK.design_path("topics/flag-system-choice.md").read_text(encoding="utf-8")


def _folded(text: str) -> str:
    """White space folded to single spaces: a word-for-word hold that does
    not depend on how a file wraps its lines."""
    return " ".join(text.split())


def _duty_design() -> tuple[dict, dict, dict, dict]:
    table = _table()
    story_checks = tomllib.loads(
        CK.design_path("tables/flag-story-checks.toml").read_text(encoding="utf-8"))
    design = {"flag-story-checks": story_checks, "flag-system-choice": _topic_text()}
    return table, FD._read_dir("methods"), FD._read_dir("agents"), design


def _product_owner_row(table: dict) -> dict:
    rows = [row for row in table["duty"] if row.get("agent") == "product-owner"]
    assert len(rows) == 1, "the table holds exactly one product-owner row"
    return rows[0]


def _section_body(text: str) -> str:
    sections = FD.sections_of(text)
    assert len(sections) == 1, f"{METHOD} holds {len(sections)} Feature flags sections"
    return sections[0][3]


def _method_with_body(body: str) -> str:
    """The method's text with the Feature flags section's body replaced."""
    lines = _method_text().split("\n")
    for at, line in enumerate(lines):
        if line == FD.HEADING:
            walk = at + 1
            while walk < len(lines) and not FD._is_heading(lines[walk]):
                walk += 1
            return "\n".join(lines[: at + 1] + [body] + lines[walk:])
    raise AssertionError("no Feature flags section")


def _condition_problems(text: str) -> list[str]:
    """The condition case, on one method text: the section's first sentence
    is the condition, word for word."""
    problems: list[str] = []
    sections = FD.sections_of(text)
    if len(sections) != 1:
        return [f"{METHOD}.md: {len(sections)} Feature flags sections"]
    first = FD._first_sentence(sections[0][3])
    if first != METHOD_CONDITION:
        problems.append(
            "the first sentence is not the condition word for word: "
            f"{first!r}")
    return problems


def _no_table_clause_problems(text: str) -> list[str]:
    """The no-table clause: no flag contract, said in ``summary``."""
    body = _folded(_section_body(text))
    problems: list[str] = []
    if METHOD_NO_TABLE not in body:
        problems.append(
            "the section holds no no-table clause word for word "
            "(absent table or table without `enabled = true`)")
    return problems


def _topic_sentence_problems(topic: str) -> list[str]:
    folded = _folded(topic)
    problems: list[str] = []
    if TOPIC_SENTENCE not in folded:
        problems.append(
            "the topic holds the product-owner's sentence word for word "
            "nowhere")
    return problems


class TestFlagContractsCondition(unittest.TestCase):
    """One condition, said three times (ORCH-465, as amended)."""

    def test_method_condition(self):
        self.assertEqual(_condition_problems(_method_text()), [])

    def test_method_no_table_clause(self):
        self.assertEqual(_no_table_clause_problems(_method_text()), [])

    def test_method_recovery_branch(self):
        """The yes-branch: with ``enabled = true`` the section says to
        recover the contracts the code keeps and to add the missing four
        (fix-flag-contracts-C2-1)."""
        body = _folded(_section_body(_method_text()))
        self.assertIn(METHOD_RECOVERY, body,
                      "the section holds no recovery sentence word for word")

    def test_duty_row_condition(self):
        row = _product_owner_row(_table())
        duty = _folded(row["duty"])
        self.assertIn(DUTY_ROW_RECOVERY, duty,
                      "the duty row holds the recovery clause word for word "
                      "nowhere")
        self.assertIn("`enabled = true`", duty)
        self.assertIn("`summary`", duty)

    def test_topic_clause(self):
        self.assertEqual(_topic_sentence_problems(_topic_text()), [])

    def test_no_flag_ingest_shape(self):
        self.assertIn("[flags]", NO_FLAG_INGEST_SHAPE)
        self.assertIn("detected = false", NO_FLAG_INGEST_SHAPE)
        self.assertNotIn("enabled = true", NO_FLAG_INGEST_SHAPE,
                         "the shape a no-flag ingest leaves says the "
                         "condition key, which no ingest of code with no "
                         "flag mechanism writes")
        self.assertIn("`enabled = true`", _method_text(),
                      "the method's condition key is `enabled = true`, the "
                      "key the no-flag shape does not carry")

    def test_old_sentence_fails_the_condition(self):
        body = _section_body(_method_text())
        self.assertNotIn(OLD_FIRST_SENTENCE, body,
                         "the old sentence still stands in the section")
        broken = _method_with_body(
            OLD_FIRST_SENTENCE + "\n\nThey are `fallback`: the four definitions.")
        self.assertTrue(_condition_problems(broken),
                        "the old first sentence must fail the condition case")

    def test_inverted_condition_fails_the_condition(self):
        inverted = (
            "Only when the toolchain file of this ingest, the file "
            "`toolchain.toml` in the module map's directory, carries no "
            "`[flags]` table that says `enabled = true`, does this section "
            "apply: the architect found a flag system in the code or chose "
            "one and proposed it. With such a table, write no flag contract.")
        broken = _method_with_body(inverted)
        self.assertTrue(_condition_problems(broken),
                        "the inverted condition must fail the condition case")
        self.assertTrue(_no_table_clause_problems(broken),
                        "the inverted no-table clause must fail the "
                        "no-table case")

    def test_flag_duty_lint_answers_no_problem(self):
        table, methods, agents, design = _duty_design()
        self.assertEqual(FD.flag_duty_problems(table, methods, agents, design), [])
        self.assertEqual(FD.fact_way_problems(methods), [])

    def test_the_duty_rows_spans_stand_in_its_sections(self):
        table, methods, _agents, _design = _duty_design()
        self.assertEqual(FD._span_clause(table, methods), [])


if __name__ == "__main__":
    unittest.main()
