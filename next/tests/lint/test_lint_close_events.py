"""T11: the reader of the event types nothing emits, as a pure function on
fixtures (D13; lint-close.md section 7).

``SL.never_emitted_problems(documented, emitted, exempt)`` takes its
exemptions as an argument and ships none. This file holds the function on
fixtures and counts the launcher's literals -- ``launch.sh`` writes
``runner.launch_failed`` and ``runner.disabled`` as shell literals, emit
sites no AST reader sees -- and ``TestLive`` (T20, lint-close) holds the
tree with no exemption: every documented event type is emitted, since the
gates emit ``commit.made`` (D13, L2-catchup-fix-3 part 3).
"""

from __future__ import annotations

import importlib.util
import re
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

_sl_spec = importlib.util.spec_from_file_location(
    "vsdd_sl_events", NEXT / "tests" / "lint" / "shipped_lint.py"
)
assert _sl_spec is not None
SL = importlib.util.module_from_spec(_sl_spec)
_sl_spec.loader.exec_module(SL)

_spec = importlib.util.spec_from_file_location(
    "vsdd_observe_events_helpers", NEXT / "tests" / "unit" / "test_observe_event_types.py"
)
OE = importlib.util.module_from_spec(_spec)
assert _spec is not None
_spec.loader.exec_module(OE)

_LAUNCH_SCRIPT = PLUGIN / "py" / "launch.sh"

#: The type argument of every ``append_event`` call of the launcher, read
#: once here: the launch path writes its events as shell literals, outside
#: the AST sites of the shipped package.
_APPEND_EVENT_ARGUMENT = re.compile(r"\bappend_event\s+\"([a-z0-9_.-]+)\"")


def launcher_literals(script: Path = _LAUNCH_SCRIPT) -> set:
    """The event types a launcher script writes literally."""
    return set(_APPEND_EVENT_ARGUMENT.findall(script.read_text(encoding="utf-8")))


def emitted_types() -> set:
    """Every type a site emits: the package's AST sites and the launcher's
    literals."""
    return {site_type for _module, _line, site_type in OE.every_sites() if site_type} | launcher_literals()


class TestFixture(unittest.TestCase):
    """The pure function, on fixtures."""

    DOCUMENTED = {"a.emitted", "b.silent", "c.exempt"}

    def test_with_no_exemption_a_type_no_site_emits_is_named(self):
        problems = SL.never_emitted_problems(self.DOCUMENTED, {"a.emitted", "c.exempt"}, {})
        assert len(problems) == 1, problems
        assert "b.silent" in problems[0], problems
        # The remedy names what a person can do with no exemption to extend
        # (D13): emit the type, or strike its row from the table the reader
        # reads (WR-lint-close-9).
        assert problems[0].endswith(
            ": emit it where it happens, or strike its row from tables/event-types.toml"
        ), problems
        assert "exemption" not in problems[0], problems
        assert OE.TABLE_PATH.as_posix().endswith("tables/event-types.toml"), OE.TABLE_PATH

    def test_with_an_exemption_a_silent_type_passes(self):
        problems = SL.never_emitted_problems(
            self.DOCUMENTED, {"a.emitted", "c.exempt"}, {"b.silent": "D13"}
        )
        assert problems == [], problems

    def test_with_an_exemption_a_type_that_gains_a_site_fails(self):
        # The exemption of a type a site now emits is stale: the reader names
        # it, so the exemption is dropped the day the emission lands.
        problems = SL.never_emitted_problems(
            self.DOCUMENTED, {"a.emitted", "b.silent", "c.exempt"}, {"b.silent": "D13"}
        )
        assert any("b.silent" in p for p in problems), problems

    def test_an_exemption_of_an_undocumented_type_is_stale(self):
        problems = SL.never_emitted_problems(
            self.DOCUMENTED, {"a.emitted", "c.exempt"}, {"no.such": "D13"}
        )
        assert any("no.such" in p for p in problems), problems

    def test_both_directions_hold_at_once(self):
        problems = SL.never_emitted_problems(
            self.DOCUMENTED, {"a.emitted", "c.exempt"}, {"b.silent": "D13", "no.such": "D13"}
        )
        assert len(problems) == 1 and "no.such" in problems[0], problems

    def test_clean(self):
        assert SL.never_emitted_problems({"a.ok"}, {"a.ok"}, {}) == []

    def test_no_documented_type_cannot_measure(self):
        # 5.1: no documented type to read is cannot measure, no clean pass.
        problems = SL.never_emitted_problems(set(), {"a.emitted"}, {})
        assert len(problems) == 1 and problems[0].startswith("cannot measure"), problems

    def test_no_emit_site_cannot_measure(self):
        # 5.1: no emit site to read is cannot measure, no clean pass.
        problems = SL.never_emitted_problems({"a.emitted"}, set(), {})
        assert len(problems) == 1 and problems[0].startswith("cannot measure"), problems


class TestLiveCounts(unittest.TestCase):
    """The launcher reader held on a fixture, and the documented-minus-
    emitted set held by containment, never equality: the round that emits
    ``commit.made`` stands below lint-close's live check and may shrink the
    silent set, and no test of this file pins a count of it (D13,
    WR-lint-first-9)."""

    def test_the_launcher_reader_reads_a_fixture_launch_script(self):
        import tempfile

        with tempfile.TemporaryDirectory(prefix="vsdd-events-") as td:
            script = Path(td) / "launch.sh"
            script.write_text(
                'append_event "alpha.started"\n'
                'append_event "beta.stopped"\n'
                'append_event "$dynamic"\n',
                encoding="utf-8",
            )
            literals = launcher_literals(script)
        assert literals == {"alpha.started", "beta.stopped"}, literals

    def test_documented_minus_emitted_is_contained(self):
        # Containment, not equality: the silent set may empty when the
        # commit.made round lands; a silent type beside it is a finding.
        emitted = emitted_types()
        silent = set(OE.documented_types()) - emitted
        assert silent <= {"commit.made"}, silent

    def test_no_documented_type_lost_by_the_ast_reader(self):
        # The launcher's two types are documented: counted, they are silent
        # to nobody -- the break that drops the launcher reader names them.
        emitted = emitted_types()
        assert {"runner.launch_failed", "runner.disabled"} <= emitted


class TestLive(unittest.TestCase):
    """T20 :: events::live (D13): ``documented - emitted`` is empty on the
    tree, the launcher's literals counted, and no exemption is passed. A
    documented type no site emits fails here naming it; no emit site found
    is cannot measure, never a pass."""

    def test_live(self):
        documented = set(OE.documented_types())
        emitted = emitted_types()
        problems = SL.never_emitted_problems(documented, emitted, {})
        assert problems == [], "\n".join(problems)

    def test_live_reads_the_gates_emit_site(self):
        # The emit site of commit.made is the gate library's (the round
        # fix-commit-made): the AST reader resolves it there, so the live
        # check is no pass by a launcher literal or a stale table.
        sites = {(module, site_type) for module, _line, site_type in OE.every_sites()}
        assert ("vsdd.gates.gatelib", "commit.made") in sites, sorted(
            module for module, site_type in sites if site_type == "commit.made"
        )


if __name__ == "__main__":
    unittest.main()
