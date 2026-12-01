"""The differential of ORCH-59: the reader of the spike-bounds asker check
(``_flag_value``/``_plain_value``/``_step_argument``, used by
``_step_mismatch``) is held to the parser vsdd runs the same words through.
Spellings of ``vsdd spike open`` are drawn by a seeded generator — plain, ``=``,
repeated, mixed ``=`` and plain, an abbreviation, after ``-C <dir>`` (also a
``-C`` value that looks like a flag, fix-no-abbrev-C1-1), with and without
``--json``, an empty value, a value that begins with a hyphen — and
each is given to the rule's reader and to the real parser of
``vsdd spike open`` (``_Parser`` + ``--json`` + ``--wait`` +
``state.cmd_spike._configure_open``, as the dispatcher builds it). Whenever
the parser accepts the command, the rule's ``(run, step)`` equals the parser's;
where the parser refuses it (a usage error, nothing opens) the rule's answer
is free.

The five abbreviated forms the second confirmation measured
(fix-spike-label-C1-5) go through the real hook's gate and through the tool as
rows: the gate lets each past its asker check (the rule reads whole names
only, so it no longer misjudges an abbreviation), and the tool refuses the
command with a usage error before anything opens — no spike for another step
or run.
"""

from __future__ import annotations

import random
import shlex
from types import SimpleNamespace

from tests.hooks import test_spike_bounds_support as sup
from tests.hooks.test_spike_bounds_rule import read_session
from tests.hooks.test_spike_label_acceptance import (
    IMPLEMENTER_KEY,
    REVIEWER_KEY,
    RUN_ID,
    opening,
)
from vsdd.cli.dispatch import Refuse, _Parser, _wait_type
from vsdd.hooks import shell
from vsdd.rules.spike_bounds import _flag_value, _step_argument
from vsdd.state.cmd_spike import _configure_open

#: The generator's seed and draw count: fixed, so the drawn corpus is the
#: same on every run and every break measures the same commands.
SEED = 20261130
DRAWS = 600

_RUN_VALUES = ("r-20261130-1015-zz", "r-other-1", "r-2")
_STEP_VALUES = ("story/S-1.01/review.2", "story/S-1.01/implement.1")

#: The values the generator draws for the global ``-C``: the plain directory
#: and, cycling, values that look like flags — a pair the dispatcher reads by
#: hand and never gives the parser (finding fix-no-abbrev-C1-1), so the
#: rule's reader must skip it too.
MINUS_C_VALUES = ("/tmp/proj", "--run=r-other-1", "--step", "--json")

#: The forms the notes name; the generator cycles the run's style so each is
#: drawn, and the differential asserts below that every form was drawn.
RUN_STYLES = (
    "plain",       # --run <value>
    "eq",          # --run=<value>
    "repeat",      # --run <a> --run <b>            (last wins)
    "mixed",       # --run=<a> --run <b>            (mixed = and plain)
    "abbrev",      # --ru <value>
    "abbrev_eq",   # --ru=<value>
    "empty",       # --run=
    "hyphen",      # --run -<value>                 (a value that begins with -)
)
STEP_STYLES = ("plain", "eq", "repeat", "abbrev")
REQUIRED_FORMS = frozenset(RUN_STYLES) | {f"step:{style}" for style in STEP_STYLES} | {
    "minus_c",
    "minus_c_flagval",
    "with-json",
    "without-json",
}

#: The two spellings of fix-no-abbrev-C1-1: a ``-C`` value that looks like a
#: flag. The dispatcher reads the pair by hand, the parser is never given it
#: (its reading is the expected ``(run, step)`` of the row), and the rule's
#: reader must answer the same.
MINUS_C_FLAG_ROWS = (
    ("vsdd -C --run=r-other-1 spike open --step story/S-1.01/review.2", "", "story/S-1.01/review.2"),
    ("vsdd -C --step spike open --run r-1", "r-1", ""),
)

#: The five abbreviated forms of fix-spike-label-C1-5, each closing no spike
#: for another step or run once vsdd reads whole names only. ``%ROOT%`` is
#: the scratch project (form 5's ``-C``), the rest run with ``-C`` in front.
FIVE_FORMS = (
    f"vsdd spike open --run {RUN_ID} --ste {IMPLEMENTER_KEY} --json",
    f"vsdd spike open --run {RUN_ID} --st={IMPLEMENTER_KEY} --json",
    f"vsdd spike open --ru r-other-1 --step {REVIEWER_KEY} --json",
    f"vsdd spike open --run {RUN_ID} --step {REVIEWER_KEY} --ste {IMPLEMENTER_KEY} --json",
    "vsdd -C %ROOT% spike open --run " + RUN_ID + " --ste " + IMPLEMENTER_KEY + " --json",
)


def spike_open_parser() -> _Parser:
    """The tool's real parser for ``vsdd spike open``, built as the
    dispatcher builds it."""
    parser = _Parser(prog="vsdd spike open")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    parser.add_argument(
        "--wait",
        metavar="SECONDS",
        type=_wait_type,
        default=None,
        help="re-attach to a long command",
    )
    _configure_open(parser)
    return parser


def _run_tokens(style: str, rng: random.Random) -> list[str]:
    value = rng.choice(_RUN_VALUES)
    if style == "plain":
        return ["--run", value]
    if style == "eq":
        return [f"--run={value}"]
    if style == "repeat":
        return ["--run", rng.choice(_RUN_VALUES), "--run", value]
    if style == "mixed":
        other = rng.choice(_RUN_VALUES)
        if rng.random() < 0.5:
            return [f"--run={other}", "--run", value]  # plain first, = last
        return ["--run", other, f"--run={value}"]
    if style == "abbrev":
        return ["--ru", value]
    if style == "abbrev_eq":
        return [f"--ru={value}"]
    if style == "empty":
        return ["--run="]
    return ["--run", f"-{value}"]  # hyphen: begins with a minus


def _step_tokens(style: str, rng: random.Random) -> list[str]:
    value = rng.choice(_STEP_VALUES)
    if style == "plain":
        return ["--step", value]
    if style == "eq":
        return [f"--step={value}"]
    if style == "repeat":
        return ["--step", rng.choice(_STEP_VALUES), "--step", value]
    return ["--ste", value]


def draw(index: int, rng: random.Random) -> tuple[list[str], list[str], frozenset[str]]:
    """One drawn opening: (head tokens, tail tokens, the forms it carries).
    The head carries the command's words and sometimes ``-C <dir>`` — a plain
    directory or, cycling, a value that looks like a flag; the tail is what
    the parser sees once the dispatcher drops those."""
    tags: set[str] = set()
    head = ["spike", "open"]
    if index % 5 == 0:
        value = MINUS_C_VALUES[(index // 5) % len(MINUS_C_VALUES)]
        head = ["-C", value, *head]
        tags.add("minus_c")
        if value != MINUS_C_VALUES[0]:
            tags.add("minus_c_flagval")
    style = RUN_STYLES[index % len(RUN_STYLES)]
    tags.add(style)
    tail = _run_tokens(style, rng)
    if rng.random() < 0.75:
        step_style = STEP_STYLES[rng.randrange(len(STEP_STYLES))]
        tags.add(f"step:{step_style}")
        tail += _step_tokens(step_style, rng)
    if rng.random() < 0.5:
        tail.append("--json")
        tags.add("with-json")
    else:
        tags.add("without-json")
    return head, tail, frozenset(tags)


def test_the_rule_reader_equals_the_parser_on_accepted_spellings():
    """The differential: on every drawn opening the parser accepts, the
    rule's (run, step) equals the parser's; where the parser refuses, the
    rule's answer is free."""
    rng = random.Random(SEED)
    seen: set[str] = set()
    accepted = refused = 0
    rows: list[str] = []
    # The two explicit rows of fix-no-abbrev-C1-1 first: a -C value that
    # looks like a flag, rule and parser agree, and the row names the parser's
    # own reading.
    for text, want_run, want_step in MINUS_C_FLAG_ROWS:
        parsed = shell.parse(text, "/tmp/proj")
        assert len(parsed.segments) == 1 and parsed.segments[0].program == "vsdd"
        args = parsed.segments[0].args
        assert args[0] == "-C" and list(args[2:4]) == ["spike", "open"], (text, args)
        ctx = SimpleNamespace(command=parsed)
        rule = (_flag_value(ctx, "--run"), _step_argument(ctx))
        namespace = spike_open_parser().parse_args(list(args[4:]))
        theirs = (namespace.run, namespace.step)
        assert theirs == rule == (want_run, want_step), (text, theirs, rule)
    for index in range(DRAWS):
        head, tail, tags = draw(index, rng)
        seen |= tags
        text = "vsdd " + " ".join(head + tail)
        parsed = shell.parse(text, "/tmp/proj")
        if len(parsed.segments) != 1 or parsed.segments[0].program != "vsdd":
            continue  # not one plain vsdd call: not this differential's input
        # the rule's reading, through the same access _step_mismatch uses
        ctx = SimpleNamespace(command=parsed)
        rule = (_flag_value(ctx, "--run"), _step_argument(ctx))
        # the tool's parser: the dispatcher drops -C and the command's words
        try:
            namespace = spike_open_parser().parse_args(tail)
        except Refuse:
            refused += 1  # a usage error: nothing opens, the rule's answer is free
            continue
        accepted += 1
        theirs = (namespace.run, namespace.step)
        if theirs != rule:
            rows.append(f"{text!r}: parser {theirs} != rule {rule}")
    assert accepted > 0, "the generator drew no opening the parser accepts"
    assert refused > 0, "the generator drew no opening the parser refuses"
    assert seen >= REQUIRED_FORMS, f"the generator missed forms: {sorted(REQUIRED_FORMS - seen)}"
    assert not rows, (
        f"the rule's reader disagrees with the parser on {len(rows)} of "
        f"{accepted} accepted spellings:\n" + "\n".join(rows[:10])
    )
    print(
        f"no-abbrev differential: {accepted} accepted, {refused} refused, "
        f"{DRAWS} drawn, 0 disagreements"
    )


def test_the_five_abbreviated_forms_open_no_other_step(tmp_path):
    """The five forms of fix-spike-label-C1-5, each through the real hook's
    gate and then through the tool: the asker check passes every one (the
    rule reads whole names only), the tool refuses every one with a usage
    error (exit 2), and no spike opens for another step or run."""
    for index, form in enumerate(FIVE_FORMS):
        root = sup.make_project(tmp_path / f"proj-{index}")
        text = form.replace("%ROOT%", str(root))
        # the hook's gate: the asker check passes, and the admission the
        # journal's label carries is on file after the call
        code, _out, err = sup.fire(root, opening(root, text))
        assert code == 0, (form, err)
        record = read_session(root)
        assert len(record["admissions"]) == 1, record["admissions"]
        assert record["admissions"][0]["step"] == REVIEWER_KEY, record["admissions"]
        assert record["admissions"][0]["run"] == RUN_ID, record["admissions"]
        # the tool: the abbreviation is a usage error, nothing opens
        code, out, err = _run_tool(root, text)
        assert code == 2, (form, code, err)
        assert "unrecognized arguments" in err, (form, err)
        payload = json_loads(out)
        assert payload["ok"] is False, (form, payload)


def test_unreadable_value_names_nothing():
    """A value the rule cannot read plainly — a quoted sentence, which the
    shell's tokeniser hands over as one word — names no key (the rule page:
    unreadable values name nothing): the reader answers ``""`` for it, where
    a reader that took the word whole would judge a key the admission does
    not carry."""
    from vsdd.hooks import shell

    parsed = shell.parse(
        'vsdd spike open --run "r 1" --step "story/S-1.01/review.2 extra" --json', "/"
    )
    ctx = SimpleNamespace(command=parsed)
    assert _flag_value(ctx, "--run") == ""
    assert _step_argument(ctx) == ""
    # the positive control: whole plain values are read
    parsed = shell.parse(
        f"vsdd spike open --run {RUN_ID} --step {IMPLEMENTER_KEY} --json", "/"
    )
    ctx = SimpleNamespace(command=parsed)
    assert _flag_value(ctx, "--run") == RUN_ID
    assert _step_argument(ctx) == IMPLEMENTER_KEY


def json_loads(text: str) -> dict:
    """The one JSON object of the output (the last line printed)."""
    import json

    return json.loads(text.strip().splitlines()[-1])


def _run_tool(root, text: str) -> tuple[int, str, str]:
    """One whole run of the real CLI over one command text, in process."""
    import io as _io

    from vsdd.cli import dispatch

    argv = shlex.split(text)
    assert argv[0] == "vsdd", argv
    argv = argv[1:]  # main takes the tokens after the program name
    out, err = _io.StringIO(), _io.StringIO()
    code = dispatch.main(
        argv,
        cwd=str(root),
        stdout=out,
        stderr=err,
        stdin_tty=True,
        environ={"HOME": str(root)},
    )
    return code, out.getvalue(), err.getvalue()
