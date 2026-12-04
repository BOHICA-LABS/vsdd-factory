"""T7, T8, T9: the two-sided halves and the switch (lint-close.md section 7).

T7 holds ``CK.schema_name_problems``, ``BD._mapping_problems`` and the relay
check's waiting half on fixtures, switch off and on. T8 holds
``SL.design_command_problems`` on fixtures and the cannot-measure inputs.
T9 holds the switch itself and the two-sided tables the base satisfied one
way -- the agent and method tables against the disk.
"""

from __future__ import annotations

import ast
import importlib.util
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

_ck_spec = importlib.util.spec_from_file_location("vsdd_ck_halves", NEXT / "tools" / "check.py")
CK = importlib.util.module_from_spec(_ck_spec)
assert _ck_spec.loader is not None
_ck_spec.loader.exec_module(CK)

_bd_spec = importlib.util.spec_from_file_location("vsdd_bd_halves", NEXT / "tools" / "build.py")
BD = importlib.util.module_from_spec(_bd_spec)
assert _bd_spec.loader is not None
_bd_spec.loader.exec_module(BD)

_sl_spec = importlib.util.spec_from_file_location(
    "vsdd_sl_halves", NEXT / "tests" / "lint" / "shipped_lint.py"
)
SL = importlib.util.module_from_spec(_sl_spec)
assert _sl_spec is not None
_sl_spec.loader.exec_module(SL)


def _live_design_command_problems() -> list:
    """The live call, as the lint makes it: the design's command names
    against the registered ones, the switch read at the call (no helper, the
    module's own object -- WR-lint-first-C1-1)."""
    return SL.design_command_problems(
        SL.command_names_design(), SL.command_names_registered(), SL.COMPLETE
    )


class TestSchemaHalves(unittest.TestCase):
    """T7 :: schema: the names against DESIGN_SCHEMAS, both ways."""

    def test_as_built_no_missing_name_is_named(self):
        problems = CK.schema_name_problems(set(CK.DESIGN_SCHEMAS), complete=False)
        assert not problems, problems

    def test_a_stray_file_is_named_whichever_the_switch(self):
        problems = CK.schema_name_problems({"stray.schema.json"}, complete=False)
        assert any("stray.schema.json" in p for p in problems), problems
        problems = CK.schema_name_problems({"stray.schema.json"}, complete=True)
        assert any("stray.schema.json" in p for p in problems), problems

    def test_complete_names_a_listed_name_with_no_file(self):
        missing = next(iter(CK.DESIGN_SCHEMAS))
        problems = CK.schema_name_problems(CK.DESIGN_SCHEMAS - {missing}, complete=True)
        assert any(missing in p for p in problems), problems
        # As built the half waits: no problem.
        problems = CK.schema_name_problems(CK.DESIGN_SCHEMAS - {missing}, complete=False)
        assert not problems, problems

    def test_the_live_registration_reads_the_switch(self):
        # The registered check forwards CK.COMPLETE: with the switch on, the
        # tree's one waiting schema (work-claim, fact 3 of the plan) is
        # named. A call site that forces complete=False silences it.
        assert CK.COMPLETE is False
        original = CK.COMPLETE
        CK.COMPLETE = True
        try:
            with self.assertRaises(CK.CheckError) as ctx:
                CK.schemas_are_the_single_source()
        finally:
            CK.COMPLETE = original
        assert "work-claim" in str(ctx.exception), str(ctx.exception)


class TestMappingHalf(unittest.TestCase):
    """T7 :: mapping: ``BD._mapping_problems`` both ways. Fact 3 of the
    plan: the schema ``work-claim`` waits -- mapped, not shipped -- so the
    two-sided half names it until its unit ships it."""

    def test_as_built(self):
        assert BD._mapping_problems() == []

    def test_complete_names_a_mapped_name_with_no_file(self):
        problems = BD._mapping_problems(complete=True)
        assert any("work-claim.schema.json" in p for p in problems), problems
        # As built the half waits.
        assert BD._mapping_problems(complete=False) == []

    def test_a_second_missing_mapped_name_joins_the_named(self):
        literal = next(iter(BD.LITERAL_NAMES))
        shipped = BD._shipped_schemas()
        del shipped[literal]
        original = BD._shipped_schemas
        BD._shipped_schemas = lambda: shipped
        try:
            problems = BD._mapping_problems(complete=True)
        finally:
            BD._shipped_schemas = original
        assert any(literal in p for p in problems), problems
        assert any("work-claim.schema.json" in p for p in problems), problems


class TestRelayHalf(unittest.TestCase):
    """T7 :: relay: the relayed schema names against the shipped files, on
    a fixture (an empty plugin folder) and not on the run's own output."""

    def test_as_built_a_relayed_name_without_its_file_raises_nothing(self):
        import tempfile

        original = CK.COMPLETE
        original_path = CK.PLUGIN
        CK.COMPLETE = False
        with tempfile.TemporaryDirectory(prefix="vsdd-relay-") as td:
            CK.PLUGIN = Path(td)
            try:
                CK.relayed_outputs_require_every_property()
            finally:
                CK.PLUGIN = original_path
                CK.COMPLETE = original

    def test_complete_fails_a_relayed_name_with_no_file(self):
        import tempfile

        original = CK.COMPLETE
        original_path = CK.PLUGIN
        CK.COMPLETE = True
        with tempfile.TemporaryDirectory(prefix="vsdd-relay-") as td:
            CK.PLUGIN = Path(td)
            try:
                with self.assertRaises(CK.CheckError) as ctx:
                    CK.relayed_outputs_require_every_property()
            finally:
                CK.PLUGIN = original_path
                CK.COMPLETE = original
        assert "relayed by a script and not shipped" in str(ctx.exception), str(ctx.exception)


class TestDesignCommands(unittest.TestCase):
    """T8 :: design, cannot: the prefix rule both ways, and the refusals."""

    REGISTERED = {("driver",), ("events",)}

    def test_a_registered_prefix_covers_the_designs_name(self):
        # `driver on` under `driver`, and `events top` over `events`: the
        # registered name is the start of the design's.
        design = {("driver", "on"), ("events", "top")}
        assert SL.design_command_problems(design, self.REGISTERED, True) == []

    def test_a_missing_design_command_is_named_with_complete(self):
        design = {("claim", "take")}
        problems = SL.design_command_problems(design, self.REGISTERED, True)
        assert any("claim take" in p for p in problems), problems
        # As built the half waits.
        assert SL.design_command_problems(design, self.REGISTERED, False) == []

    def test_the_reverse_direction_is_a_design_name_the_start_of_a_registered(self):
        # d == r[:len(d)]: the design's `events` is the start of a registered
        # `events top`.
        design = {("events",)}
        registered = {("events", "top")}
        assert SL.design_command_problems(design, registered, True) == []

    def test_no_design_command_cannot_measure(self):
        # 5.1: no command page to read is cannot measure, no clean pass.
        problems = SL.design_command_problems(set(), self.REGISTERED, True)
        assert len(problems) == 1 and problems[0].startswith("cannot measure"), problems

    def test_the_live_pages_and_commands_agree(self):
        # The live call, as the lint makes it: the switch read at the call.
        assert not _live_design_command_problems()

    def test_the_live_call_reads_the_switch(self):
        # The call site passes the switch, not a literal False (C1-1): a gap
        # is planted rather than read from the tree -- one design command no
        # registration covers, whichever commands the other units register.
        # With the switch forced on, the live call names it; a literal False
        # at the call site leaves the answer empty and fails here.
        original = SL.COMPLETE
        original_design = SL.command_names_design

        def design_with_gap():
            return set(original_design()) | {("no-such-command",)}

        SL.COMPLETE = True
        SL.command_names_design = design_with_gap
        try:
            problems = _live_design_command_problems()
        finally:
            SL.COMPLETE = original
            SL.command_names_design = original_design
        assert any("no-such-command" in p for p in problems), problems


class TestCannot(unittest.TestCase):
    """5.1 :: cannot: a design file in neither home is a ``CheckError``, no
    raise of the reader's own."""

    def test_a_design_file_in_neither_home_raises(self):
        import tempfile

        with tempfile.TemporaryDirectory(prefix="vsdd-cannot-") as td:
            with self.assertRaises(CK.CheckError) as ctx:
                CK.design_path("tables/no-such-table-here.toml", dirs=(Path(td),))
        assert "cannot measure" in str(ctx.exception), str(ctx.exception)

    def test_a_design_file_in_the_first_home_is_found(self):
        assert CK.design_path("tables/rules.toml").is_file()


class TestSwitch(unittest.TestCase):
    """T9 :: switch, two_sided."""

    def test_the_switch_is_one_object_in_both_homes(self):
        assert SL.COMPLETE is CK.COMPLETE

    def test_the_switch_binding_reads_the_check(self):
        # ``SL.COMPLETE is CK.COMPLETE`` compares two copies of the singleton
        # False, so a shipped_lint that binds its own ``COMPLETE = False``
        # passes it unheard. The binding itself is held by AST: the module
        # reads the check's object (WR-lint-first-4).
        source = (NEXT / "tests" / "lint" / "shipped_lint.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        bindings = [
            node
            for node in tree.body
            if isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "COMPLETE" for target in node.targets)
        ]
        assert len(bindings) == 1, "COMPLETE is assigned once, at module level"
        value = bindings[0].value
        assert isinstance(value, ast.Attribute) and value.attr == "COMPLETE", ast.dump(value)
        assert isinstance(value.value, ast.Name) and value.value.id == "_check", ast.dump(value)

    def test_the_agent_and_method_tables_equal_the_disk_both_ways(self):
        # The half the base satisfied: AGENT_METHODS names every method file
        # on disk and every file has its row -- equality both ways.
        from tests.lint import test_agent_files as AF

        on_disk = {p.stem for p in (PLUGIN / "methods").glob("*.md")}
        listed = {m for ms in AF.AGENT_METHODS.values() for m in ms}
        assert on_disk == listed, (sorted(on_disk - listed), sorted(listed - on_disk))


if __name__ == "__main__":
    unittest.main()
