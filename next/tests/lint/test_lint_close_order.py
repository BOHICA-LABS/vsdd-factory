"""T1, T2, T3: the rows of the registry in the order of tables/rules.toml,
the lint that keeps them, and the readers of the origin verdict
(lint-close.md section 7; the unit's plan is lint-first.md).

The live rows are read from ``vsdd.hooks.registry`` and the table from
``design_path``; the worked cases build their fixtures in memory, as word
lists, the way ``rule_order_problems`` takes them.
"""

from __future__ import annotations

import importlib.util
import re
import sys
import tomllib
import unittest
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
if str(PLUGIN / "py") not in sys.path:
    sys.path.insert(0, str(PLUGIN / "py"))

_sl_spec = importlib.util.spec_from_file_location(
    "vsdd_sl_order", NEXT / "tests" / "lint" / "shipped_lint.py"
)
assert _sl_spec is not None
SL = importlib.util.module_from_spec(_sl_spec)
_sl_spec.loader.exec_module(SL)

from vsdd.hooks import registry as RG  # noqa: E402


def _table_order() -> list:
    """The rule ids of ``tables/rules.toml``, in the table's order."""
    table = SL._check.design_path("tables/rules.toml")
    data = tomllib.loads(table.read_text(encoding="utf-8"))
    return [key.removeprefix("rules.") for key in data.get("rules", {})]


def _rule_sources(rules_dir: Path | None = None) -> dict:
    """The source of each rule module, by rule id. A module that is not
    UTF-8 is no raise: its entry is ``None`` (5.1), and the verdict reader
    names the rule whose source could not be read, so a drift is reported
    and never silently passed (WR-lint-first-5)."""
    sources = {}
    for path in sorted((rules_dir or PLUGIN / "py" / "vsdd" / "rules").glob("*.py")):
        try:
            sources[path.stem.replace("_", "-")] = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            sources[path.stem.replace("_", "-")] = None
    return sources


def _live_order_problems() -> list:
    """The live call, as the lint makes it: the registry's rows against the
    table, the switch read at the call (WR-lint-first-C1-1: no helper, the
    module's own object)."""
    rows = [row.id for row in RG.RULES]
    return SL.rule_order_problems(rows, _table_order(), SL.COMPLETE)


class TestLiveOrder(unittest.TestCase):
    """T1: the live rows of the registry against the table."""

    def test_live(self):
        assert not _live_order_problems()

    def test_the_live_call_reads_the_switch(self):
        # The call site passes the switch, not a literal False: with the
        # switch forced on, a row dropped from the registry's set is named,
        # which the waiting half would hold back.
        original = SL.COMPLETE
        original_rules = RG.RULES
        SL.COMPLETE = True
        RG.RULES = RG.RULES[:-1]
        try:
            problems = _live_order_problems()
        finally:
            SL.COMPLETE = original
            RG.RULES = original_rules
        assert problems, "with the switch on, a table rule with no row is named"

    def test_the_script_origin_pair_is_adjacent(self):
        rows = [row.id for row in RG.RULES]
        assert abs(rows.index("script-origin") - rows.index("step-results")) == 1

    def test_two_rows_swapped_are_named(self):
        # The break's measure, run over a list, not the tree: two rows
        # swapped read exactly as the live lint reads them.
        order = _table_order()
        rows = list(order)
        rows[0], rows[1] = rows[1], rows[0]
        problems = SL.rule_order_problems(rows, order, complete=False)
        assert problems, "the swapped rows passed"


class TestWorkedExamples(unittest.TestCase):
    """T2: the cases of ``rule_order_problems``, and the remedy its message
    names, worked on a list."""

    ORDER = ["gate-guard", "secrets", "read-walls", "auto-allow"]

    def test_sorted(self):
        assert SL.rule_order_problems(list(self.ORDER), self.ORDER, False) == []

    def test_one_row_is_late(self):
        rows = ["secrets", "gate-guard", "read-walls", "auto-allow"]
        problems = SL.rule_order_problems(rows, self.ORDER, False)
        # gate-guard alone is late: a subsequence may start anywhere, so
        # secrets, the registry's first row, is judged by no place of its own.
        assert len(problems) == 1, problems
        assert "gate-guard" in problems[0], problems
        assert "places it first" in problems[0], problems

    def test_a_valid_subsequence_passes(self):
        # With complete off, a registry mid-build holds any subsequence of
        # the table: the rows of the units still to come are simply absent,
        # and the first row is compared with no row at all.
        assert SL.rule_order_problems(["secrets", "read-walls"], self.ORDER, False) == []
        assert SL.rule_order_problems(["read-walls"], self.ORDER, False) == []

    def test_a_row_after_an_unknown_row_is_still_compared(self):
        # An unknown row is no place to measure against: the next row is
        # compared with the nearest earlier row that is in the table.
        problems = SL.rule_order_problems(
            ["no-such-rule", "read-walls", "secrets"], self.ORDER, False
        )
        assert any("secrets" in p for p in problems), problems

    def test_case_4_a_row_after_an_unknown_row_now_compared(self):
        # The record's case (4), a test on its own (WR-lint-first-3): the row
        # before gate-guard is one the table does not know, so the old code
        # that compared with the physically preceding row named nothing. The
        # comparison runs against the nearest earlier row that stands.
        problems = SL.rule_order_problems(
            ["read-walls", "no-such", "gate-guard"], self.ORDER, False
        )
        assert any("gate-guard stands after read-walls" in p for p in problems), problems

    def test_the_remedy_names_the_nearest_earlier_row_that_has_one(self):
        rows = ["gate-guard", "read-walls", "secrets", "auto-allow"]
        problems = SL.rule_order_problems(rows, self.ORDER, False)
        assert any("places it directly after gate-guard" in p for p in problems), problems

    def test_the_remedy_names_no_row_that_has_no_row(self):
        # The table neighbour of secrets is gate-guard, which no row holds:
        # the remedy sends the row first, not after a row that is not there.
        problems = SL.rule_order_problems(["read-walls", "secrets"], self.ORDER, False)
        assert any("secrets" in p and "places it first" in p for p in problems), problems
        assert not any("gate-guard" in p for p in problems), problems

    def test_a_row_outside_the_table(self):
        problems = SL.rule_order_problems(
            ["secrets", "no-such-rule", "gate-guard"], self.ORDER, False
        )
        assert any("no-such-rule" in p for p in problems), problems

    def test_a_table_rule_with_no_row_switch_off_and_on(self):
        # Switch off: a rule of the table with no row is no problem -- its
        # unit is coming. Switch on: it is named.
        assert SL.rule_order_problems(["gate-guard"], self.ORDER, False) == []
        problems = SL.rule_order_problems(["gate-guard"], self.ORDER, True)
        assert any("secrets" in p for p in problems), problems

    def test_none_cannot_measure(self):
        problems = SL.rule_order_problems([], self.ORDER, False)
        assert len(problems) == 1 and problems[0].startswith("cannot measure"), problems

    def test_twice(self):
        problems = SL.rule_order_problems(["gate-guard", "gate-guard"], self.ORDER, False)
        assert any("twice" in p for p in problems), problems

    def _worked_remedy(self, rows) -> list:
        """The remedy, worked until the list is quiet: the message says where
        the table places the row, and making that move on the list sorts it."""
        rows = list(rows)
        for _ in range(len(rows) * len(rows)):
            problems = SL.rule_order_problems(rows, self.ORDER, False)
            if not problems:
                return rows
            message = problems[0]
            row = re.match(r"(\S+) stands", message)
            late = re.search(r"places it directly after (.*?): move the row there", message)
            first = "places it first" in message
            assert row and (late or first), message
            rows.remove(row.group(1))
            if late:
                rows.insert(rows.index(late.group(1)) + 1, row.group(1))
            else:
                rows.insert(0, row.group(1))
        raise AssertionError("the remedy loop never went quiet")

    def test_remedy_moves_the_row_and_sees_it_pass(self):
        # Case (3) of the record: one late row, remedied to the sorted table.
        assert self._worked_remedy(["secrets", "gate-guard", "read-walls", "auto-allow"]) == self.ORDER

    def test_remedy_over_the_record_case_ends_with_no_problem(self):
        # Case (3) of the record (WR-lint-first-3): the remedy loop also runs
        # over the case with a table rule that has no row, and ends quiet.
        assert self._worked_remedy(["gate-guard", "auto-allow", "read-walls"]) == [
            "gate-guard",
            "read-walls",
            "auto-allow",
        ]


class TestVerdictReaders(unittest.TestCase):
    """T3: ``verdict_reader_problems`` on fixtures -- a rule above the row
    reading the verdict by ``getattr`` and by attribute, and the adjacency of
    the pair; then the live registry, whose step-results clause skips while
    origin-refusals has not landed."""

    SOURCES = {
        "script-origin": "v = ctx.origin",
        "step-results": "other = 1",
        "reader-getattr": "v = getattr(ctx, 'origin', None)",
        "reader-plain": "v = ctx.origin",
        "innocent": "v = ctx.subject",
    }

    def test_a_reader_above_script_origin_is_named_by_getattr(self):
        rows = ["reader-getattr", "script-origin", "step-results"]
        problems = SL.verdict_reader_problems(rows, self.SOURCES)
        assert any("reader-getattr" in p for p in problems), problems

    def test_a_reader_above_script_origin_is_named_by_attribute(self):
        rows = ["reader-plain", "script-origin", "step-results"]
        problems = SL.verdict_reader_problems(rows, self.SOURCES)
        assert any("reader-plain" in p for p in problems), problems

    def test_the_pair_broken_is_named(self):
        rows = ["script-origin", "reader-getattr", "step-results"]
        problems = SL.verdict_reader_problems(rows, self.SOURCES)
        assert any("directly above" in p for p in problems), problems

    def test_sorted_readers_pass(self):
        rows = ["script-origin", "step-results", "reader-getattr", "reader-plain", "innocent"]
        assert SL.verdict_reader_problems(rows, self.SOURCES) == []

    def test_a_rule_without_a_source_cannot_measure(self):
        problems = SL.verdict_reader_problems(["script-origin", "step-results"], {})
        assert any("cannot measure" in p for p in problems), problems

    def test_a_rule_module_that_is_not_utf8_cannot_measure(self):
        # 5.1: a rule module absent or not UTF-8 is a problem naming it, no
        # raise (WR-lint-first-5). The source reading hands a None over, and
        # the verdict reader names the rule whose source will not decode;
        # the same module in UTF-8 is read, and the live tree carries none.
        import tempfile

        with tempfile.TemporaryDirectory(prefix="vsdd-order-utf8-") as td:
            (Path(td) / "broken_rule.py").write_bytes(b"x = '\xff\xfe'\n")
            (Path(td) / "script_origin.py").write_text("v = ctx.origin\n", encoding="utf-8")
            (Path(td) / "step_results.py").write_text("v = 1\n", encoding="utf-8")
            sources = _rule_sources(Path(td))
        assert sources.get("broken-rule") is None, sources
        problems = SL.verdict_reader_problems(
            ["reader-plain", "broken-rule", "script-origin", "step-results"],
            {**sources, "reader-plain": "v = ctx.origin"},
        )
        assert any(
            "cannot measure: the source of broken-rule is not UTF-8" in p for p in problems
        ), problems
        willing = dict(sources)
        willing["broken-rule"] = "v = getattr(ctx, 'origin', None)\n"
        named = SL.verdict_reader_problems(
            ["broken-rule", "script-origin", "step-results"], willing
        )
        assert any("broken-rule reads the origin verdict" in p for p in named), named
        live = _rule_sources()
        assert not any(value is None for value in live.values()), live

    def test_live(self):
        rows = [row.id for row in RG.RULES]
        sources = _rule_sources()
        step_results = sources.get("step-results", "")
        if not SL.VERDICT_READ.search(step_results):
            pytest.skip(
                "origin-refusals: rules/step_results.py holds no getattr form of the verdict "
                "yet; the promise is the _store call gaining origin=getattr(ctx, 'origin', None)"
            )
        problems = SL.verdict_reader_problems(rows, sources)
        assert not problems, problems


if __name__ == "__main__":
    unittest.main()
