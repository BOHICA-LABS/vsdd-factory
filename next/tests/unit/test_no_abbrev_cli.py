"""vsdd reads an option by its whole name (finding ORCH-59): every parser the
dispatcher builds is a ``_Parser`` with ``allow_abbrev=False``, so an
unambiguous prefix of a long option is a usage error (exit 2) and the whole
name is read as before. The test is built the way the dispatcher builds its
parsers — ``_Parser`` + ``--json`` + ``--wait`` + the command's own
``configure`` — over every registered command, no hand list. Counts asserted
(measured 2026-12-01 on this registry): 75 commands, 73 parsed by the
dispatcher and 2 raw (``decide``, ``new``), 336 long options over the parsed
commands' parsers (the dispatcher's ``--json`` and ``--wait`` and the
implicit ``--help`` included), 1184 proper prefixes that name no other option
whole, each row tried with a sample value for a valued option and the
command's positionals filled, its refusal naming the prefix
(``unrecognized arguments:`` and the prefix's own token, finding
fix-no-abbrev-C1-2). The Python floor is 3.11, where ``allow_abbrev=False``
does not touch grouped short options; no command has a single-letter option
in its parser (the one short option, ``-C``, the dispatcher reads by hand
before parsing).
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
from pathlib import Path

from vsdd.cli import dispatch
from vsdd.cli.dispatch import Command, _Parser, _split_raw, _wait_type

from ._repo import make_project

#: The counts this test measured over the registry as it stands.
COMMANDS = 75
PARSED_COMMANDS = 73
LONG_OPTIONS = 336
PREFIXES = 1184

#: The three commands taken through the real CLI entry below, each with one
#: abbreviated option of one of its long options.
ABBREVIATED = {
    ("status",): ["--fi"],
    ("spike", "open"): ["--run", "r-1", "--ste", "story/S-1.01/implement.1"],
    ("events", "recent"): ["--wt", "5"],
}

#: The same three commands with whole names only, read as before.
WHOLE = {
    ("status",): [],
    ("spike", "open"): ["--run", "r-1"],
    ("events", "recent"): ["--days", "1"],
}

#: Raw commands parse nothing; ``_split_raw`` reads their ``--json``/``--wait``.
RAW_WORDS = (("decide",), ("new",))


def dispatcher_parser(command: Command) -> _Parser:
    """The parser exactly as ``main`` builds it for one command."""
    parser = _Parser(prog=f"vsdd {' '.join(command.words)}")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    parser.add_argument(
        "--wait",
        metavar="SECONDS",
        type=_wait_type,
        default=None,
        help="re-attach to a long command",
    )
    if command.configure is not None:
        command.configure(parser)
    return parser


def long_options(parser: _Parser) -> list[str]:
    """The parser's long options, every action's option strings considered."""
    options: set[str] = set()
    for action in parser._actions:  # noqa: SLF001 - argparse's own table
        options.update(option for option in action.option_strings if option.startswith("--"))
    return sorted(options)


def test_every_long_option_reads_by_whole_name():
    """Over every registered command: each proper prefix of each long option
    that names no other option whole is a usage error naming the prefix —
    ``unrecognized arguments:`` and the prefix's own token, with a sample
    value for a valued option and the command's positionals in place — and
    the whole name parses as before."""
    table = dispatch.commands()
    assert len(table) == COMMANDS, f"the registry gave {len(table)} commands, not {COMMANDS}"
    parsed = {words: command for words, command in table.items() if not command.raw}
    assert len(parsed) == PARSED_COMMANDS, (
        f"{len(parsed)} parsed commands, not {PARSED_COMMANDS}; a command "
        "joined or left the registry: re-measure this test's counts"
    )
    prefixes_tried = 0
    options_total = 0
    for words, command in sorted(parsed.items()):
        parser = dispatcher_parser(command)
        options = long_options(parser)
        assert "--json" in options and "--wait" in options, (
            f"{' '.join(words)}: the dispatcher's own two options are missing "
            f"from its parser: {options}"
        )
        options_total += len(options)
        actions = parser._actions  # noqa: SLF001 - argparse's own table
        # a sample value for every positional, so a row's failure is the
        # prefix and nothing else, and the required options filled: a
        # missing required option is an error that precedes the unrecognized
        # argument and would mask the row
        positionals = [_sample_value(action) for action in actions if not action.option_strings]
        required = []
        for action in actions:
            if action.option_strings and action.required:
                fill = (
                    [action.option_strings[0], _sample_value(action)]
                    if action.nargs != 0
                    else [action.option_strings[0]]
                )
                required.extend(fill)
        for action in actions:
            for option in action.option_strings:
                if not option.startswith("--"):
                    continue
                # the whole name is read as before (a valued option with its
                # value, a flag alone, --help through its own exit)
                argv = [option, _sample_value(action)] if action.nargs != 0 else [option]
                _parse_whole_name(parser, [*required, *argv, *positionals])
                # every proper prefix that names no option whole is refused,
                # with the prefix named in the message
                for length in range(3, len(option)):
                    prefix = option[:length]
                    if prefix in options:
                        continue  # it names another option whole: read as that one
                    prefixes_tried += 1
                    _refused_as_unrecognized(parser, action, prefix, [*required, *positionals], words)
    assert options_total == LONG_OPTIONS, (
        f"{options_total} long options over the parsed commands' parsers, not {LONG_OPTIONS}"
    )
    assert prefixes_tried == PREFIXES, f"{prefixes_tried} prefixes tried, not {PREFIXES}"


def _refused_as_unrecognized(parser, action, prefix: str, others: list[str], words) -> None:
    """One prefix row: a valued option carries a sample value (``=``-joined,
    one token), the required options and positionals stand filled, and the
    parse is a usage error whose message names the prefix first."""
    if action.nargs != 0:
        tokens = [f"{prefix}={_sample_value(action)}"]
    else:
        tokens = [prefix]
    sink = io.StringIO()
    try:
        with contextlib.redirect_stdout(sink):
            parser.parse_args([*tokens, *others])
    except dispatch.Refuse as exc:
        message = str(exc)
        head = message[len("unrecognized arguments: ") :].split(" ")[0]
        assert message.startswith("unrecognized arguments: ") and head == tokens[0], (
            f"{' '.join(words)}: {prefix!r} is refused as {message!r}, not as "
            f"an unrecognized argument ({prefix!r})"
        )
        return
    except SystemExit as exc:  # --help read through the abbreviation
        raise AssertionError(
            f"{' '.join(words)}: {prefix!r} exited {exc.code} as an option; "
            "only whole names are read (ORCH-59)"
        ) from exc
    raise AssertionError(
        f"{' '.join(words)}: {prefix!r} was read as an option; "
        f"only whole names are read (ORCH-59)"
    )


def _sample_value(action) -> str:
    """A value any of the registry's options accepts as typed: a choice when
    the action lists choices, else the first candidate its ``type`` converts
    (a typed required option rides in every row of its parser)."""
    if action.dest == "wait":
        return "5"  # _wait_type: a non-negative integer
    choices = getattr(action, "choices", None)
    if choices:
        return choices[0]
    type_ = getattr(action, "type", None)
    if type_ is not None:
        for candidate in ("1", "2026-01-02", "x"):
            try:
                type_(candidate)
            except Exception:  # noqa: BLE001 - a refuted candidate is replaced
                continue
            return candidate
    return "x"


def _parse_whole_name(parser: _Parser, argv: list[str]) -> None:
    """The whole name parses with the command's positionals filled: the
    namespace comes back, ``--help`` exits 0. Any refusal is fine there but
    ``unrecognized`` — a whole name is never an unknown argument."""
    sink = io.StringIO()
    try:
        with contextlib.redirect_stdout(sink):
            parser.parse_args([token for token in argv])
    except SystemExit as exc:  # --help: read, then argparse exits 0
        assert exc.code == 0
    except (dispatch.Refuse, argparse.ArgumentError) as exc:
        if "unrecognized arguments" in str(exc):
            raise AssertionError(f"the whole name was not read: {argv}: {exc}") from exc


def test_valued_options_read_their_value():
    """A valued option reads its value from the whole name: spot-checked on
    the two options every command has and one of ``spike open``'s own."""
    command = dispatch.commands()[("spike", "open")]
    namespace = dispatcher_parser(command).parse_args(["--wait", "7", "--json"])
    assert namespace.wait == 7 and namespace.json is True
    namespace = dispatcher_parser(command).parse_args(["--question-file", "f.json"])
    assert namespace.question_file == "f.json"


def test_raw_commands_switch_row():
    """A raw command's words are not parsed; ``_split_raw`` reads its
    ``--json`` and ``--wait`` from the tokens before the first lone ``--``,
    by whole name only. The registry's raw commands are listed here."""
    table = dispatch.commands()
    raw = {words for words, command in table.items() if command.raw}
    assert raw == set(RAW_WORDS), f"the raw commands changed: {sorted(raw)}"
    assert _split_raw(["--json", "rest"]) == (True, None, ["rest"])
    assert _split_raw(["--jso", "rest"]) == (False, None, ["--jso", "rest"])
    assert _split_raw(["--jsonx", "rest"]) == (False, None, ["--jsonx", "rest"])
    assert _split_raw(["--wait", "3", "rest"]) == (False, 3, ["rest"])
    assert _split_raw(["--wa", "3", "rest"]) == (False, None, ["--wa", "3", "rest"])


def test_three_commands_through_the_real_cli(tmp_path):
    """Three commands in an initialised scratch project: an abbreviated
    option is a usage error (exit 2, the parser's own message), plain and
    with ``--json`` (a relayed command still prints its object), while the
    same commands with whole names are read as before."""
    root = make_project(tmp_path)
    for words in ABBREVIATED:
        for extra in ((), ("--json",)):
            out, err = io.StringIO(), io.StringIO()
            code = dispatch.main(
                ["-C", str(root), *words, *extra, *ABBREVIATED[words]],
                cwd=str(root),
                stdout=out,
                stderr=err,
                stdin_tty=True,
                environ={"HOME": str(root)},
            )
            assert code == 2, (words, ABBREVIATED[words], err.getvalue())
            assert "unrecognized arguments" in err.getvalue(), err.getvalue()
            if extra:
                payload = json.loads(out.getvalue())
                assert payload["ok"] is False, payload
                assert "unrecognized arguments" in payload["error"]
        # the whole names are read as before: the parser gives no usage error
        out, err = io.StringIO(), io.StringIO()
        dispatch.main(
            ["-C", str(root), *words, *WHOLE[words]],
            cwd=str(root),
            stdout=out,
            stderr=err,
            stdin_tty=True,
            environ={"HOME": str(root)},
        )
        assert "unrecognized arguments" not in err.getvalue(), err.getvalue()


def test_the_break_table_keeps_itself_honest():
    """The one test over this round's own break table
    (``next/tests/unit/no_abbrev_breaks.json``): every entry's file exists,
    the old text stands in it exactly once, old and new differ, and every
    named test id names a test of this tree."""
    table_path = Path(__file__).resolve().parent / "no_abbrev_breaks.json"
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
