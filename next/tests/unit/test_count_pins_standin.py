"""The walk of ``test_no_abbrev_cli`` reads the registry it judges (finding
ORCH-69): it asserts no count of it, so a unit that registers a command or
adds a long option shifts what is walked without turning the round
fix-no-abbrev's test red. This file holds the measurement of that property:
the walk meets the registry with one stand-in command of the test's own
added in memory — a ``Command`` built here, with one valued and one plain
long option of its own. Nothing is written into a registry, a package or
``sys.modules``, and nothing is popped. The walk passes over the enlarged
table, and the stand-in's own prefixes are among the rows it tried. The
second test keeps this round's break table (``count_pins_breaks.json``)
honest, as ``test_the_break_table_keeps_itself_honest`` does for the other
table of the round fix-no-abbrev.
"""

import json
from pathlib import Path

from vsdd.cli import dispatch
from vsdd.cli.dispatch import Command

from .test_no_abbrev_cli import whole_name_walk

#: The stand-in's words: a name no registered command takes.
WORDS = ("stand-in",)

#: The stand-in's own options: one valued, one plain.
VALUED = "--probe-note"
PLAIN = "--probe-loud"


def _stand_in() -> Command:
    """A command shaped as the registry shapes one, built in memory."""

    def run(invocation, namespace):
        raise AssertionError("the stand-in is never dispatched")

    def configure(parser) -> None:
        parser.add_argument(VALUED, metavar="TEXT", help="the stand-in's valued option")
        parser.add_argument(PLAIN, action="store_true", help="the stand-in's plain option")

    return Command(
        words=WORDS,
        summary="a stand-in command of the test's own; never dispatched",
        run=run,
        configure=configure,
    )


def test_the_walk_carries_a_stand_in_command():
    """The walk over the registry with one stand-in command added in memory
    passes, and the stand-in's own prefixes are among the rows it tried: a
    unit that registers a command does not turn the walk red."""
    table = dispatch.commands()
    assert WORDS not in table, "the stand-in's words are taken by a registered command"
    tried = whole_name_walk({**table, WORDS: _stand_in()})
    record = tried.get(WORDS)
    assert record, f"the walk tried no row for the stand-in command {' '.join(WORDS)}"
    for option in (VALUED, PLAIN):
        assert option in record["options"], (
            f"{' '.join(WORDS)}: the stand-in's option {option} is missing from the walk"
        )
        wanted = [
            option[:length]
            for length in range(3, len(option))
            if option[:length] not in record["options"]
        ]
        assert wanted, f"{option}: no proper prefix of it is free to try"
        for prefix in wanted:
            assert prefix in record["prefixes"].get(option, []), (
                f"{' '.join(WORDS)}: the walk tried no row for {prefix!r}, a proper "
                f"prefix of the stand-in's {option}"
            )


def test_the_break_table_keeps_itself_honest():
    """The one test over this round's own break table
    (``next/tests/unit/count_pins_breaks.json``): every entry's file exists,
    the old text stands in it exactly once, old and new differ, and every
    named test id names a test of this tree."""
    table_path = Path(__file__).resolve().parent / "count_pins_breaks.json"
    table = json.loads(table_path.read_text(encoding="utf-8"))
    assert isinstance(table, list) and table, "the break table is a non-empty array"
    ids = [entry["id"] for entry in table]
    assert len(ids) == len(set(ids)), "every break is named once"
    repo = Path(__file__).resolve().parents[3]
    for entry in table:
        target = repo / entry["file"]
        assert target.is_file(), f"{entry['id']}: {entry['file']} does not exist"
        text = target.read_text(encoding="utf-8")
        assert entry["old"] != entry["new"], f"{entry['id']}: old and new are the same"
        found = text.count(entry["old"])
        assert found == 1, f"{entry['id']}: the old text stands {found} times, not once"
        assert entry["tests"], f"{entry['id']}: names no test"
        for test_id in entry["tests"]:
            file_part, _, name = test_id.partition("::")
            source = repo / "next" / file_part
            assert source.is_file(), f"{entry['id']}: {file_part} does not exist"
            assert f"def {name}(" in source.read_text(encoding="utf-8"), (
                f"{entry['id']}: {name} is not a test of {file_part}"
            )
