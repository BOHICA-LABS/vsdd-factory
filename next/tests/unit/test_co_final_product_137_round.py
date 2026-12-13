"""The close-out's last round co-final-product-137: the read walls' reader
reads the depth of the session's own grep as the recursion it is (finding
ORCH-1023, its rider and the orchestrating session's ruling (M) and (R1) to
(R6) of 20:32 on 2026-12-06).

In a Claude Code session the bare word ``grep`` is a shell function that
runs the Claude Code binary as ugrep 7.8.4, and the bare word ``find`` one
that runs it as bfs 4.1.1 (measured by the orchestrating session in its own
Bash tool on 2026-12-06; no agent of the build repeats that measurement and
no play here runs the bare words ``grep`` or ``find``: every command below
is handed to the hook as text, in process). The session's own grep searches
a folder recursively with ``-1`` to ``-9`` — a digit anywhere in a short
option or cluster — and with ``--depth`` (the whole word) with its value
behind ``=`` or as the next word; the reader read GNU's grammar alone, so
those forms passed where their plain twin — the same command with ``-r`` in
the depth's place — was refused. Measured on the base cf572ac6 through this
hook: ``grep -2 attacker .factory`` passed for all five caller worlds where
``grep -r attacker .factory`` was refused ``read-walls/ancestor_search``.

Every assertion below is an equality of two answers asked in the same test
(the code and the rule's tag), never a copied table of codes: a depth form
against its plain twin, a control against the plain command, a find root
wherever bfs takes it against the root written before the expression. The
bound of the ruling (R5): no cell that the base refuses may pass, and no
cell may turn but a form of the ruling, equal to its plain twin.

The product lines this file guards carry one break row each in
next/tests/unit/co_final_product_137_breaks.json."""

from __future__ import annotations

import itertools
import re

from tests.hooks.test_walls_read_rule import (
    HOLDOUT_EVALUATOR,
    IMPLEMENTER,
    SCENARIO_REVIEWER,
    fire,
    make,
    tool_payload,
)
from vsdd.hooks import reads
from vsdd.hooks.shell import Segment, parse

TAG = re.compile(r"\b([a-z][a-z-]+/[a-z_]+)\b")


# --- the hook runner: five caller worlds, the read-walls row and the whole
# --- registry, in process (the preparation's probe is the model)


def _five_worlds(tmp_path):
    """The implementer, the main session, the walled main session, the
    holdout-evaluator and the scenario-reviewer, on a project that holds the
    holdout scenario, product code, a plain file and the lists of targets."""
    plain = make(tmp_path / "plain")
    walled = make(tmp_path / "walled", wall=True)
    for project in (plain, walled):
        (project / "d").write_text("attacker\n", encoding="utf-8")
        (project / "roots.txt").write_text(".factory\n", encoding="utf-8")
        (project / "roots0.txt").write_bytes(b".factory\0")
        (project / "list.txt").write_text(
            ".factory/holdout/HS-001.md\n", encoding="utf-8"
        )
        (project / "list0.txt").write_bytes(b".factory/holdout/HS-001.md\0")
    return [
        ("impl", plain, IMPLEMENTER),
        ("main", plain, None),
        ("main-walled", walled, None),
        ("he", plain, HOLDOUT_EVALUATOR),
        ("sr", plain, SCENARIO_REVIEWER),
    ]


def _cell(asked, fired, project, agent, mode, command):
    """One answer of the hook: the exit code and the refusal's tag, asked
    once per (mode, world, command) and remembered — the world keyed by its
    project and its agent together, so no world is served another world's
    cached answer (finding co-final-product-182-C1-3: four of the five
    worlds share one project object), and every ``(id(project), agent)``
    pair actually asked recorded in ``fired``. ``row`` is the read-walls
    row alone, ``full`` the whole registry."""
    memo = (mode, id(project), agent, command)
    if memo in asked:
        return asked[memo]
    fired.add((id(project), agent))
    payload = tool_payload("Bash", {"command": command}, agent=agent)
    kw = {} if mode == "row" else {"entries": None}
    code, _out, err = fire(project, payload, **kw)
    tag = TAG.search(err or "")
    asked[memo] = cell = [code, tag.group(1) if tag else ""]
    return cell


def _assert_equal(asked, fired, project, agent, mode, form, twin):
    got = _cell(asked, fired, project, agent, mode, form)
    want = _cell(asked, fired, project, agent, mode, twin)
    assert got == want, (
        f"[{mode}] {form!r} answers {got}, its plain twin {twin!r} "
        f"answers {want}"
    )


def _assert_all_five(fired, worlds):
    """The world-guard (finding co-final-product-182-C1-3): the memo keys
    the answer on the agent beside the project, so every world's answers
    were asked in person; with the agent out of the key four of the five
    worlds read the implementer's cache and only two of the five pairs
    stand here."""
    assert fired == {(id(project), agent) for _w, project, agent in worlds}


#: The depth spellings measured recursing in the session's own grep, each
#: with the short option of its plain twin (``-r`` in the depth's place).
DEPTH_SPELLINGS = (
    ("-2", "-r"),
    ("-1", "-r"),
    ("-3", "-r"),
    ("-9", "-r"),
    ("-22", "-r"),
    ("-n2", "-nr"),
    ("-2n", "-rn"),
    ("-i3", "-ir"),
    ("--depth=2", "-r"),
    ("--depth=1,3", "-r"),
    ("--depth 2", "-r"),
    ("--depth=1", "-r"),
)

#: The targets of the measured forms: the state directory, above it, below
#: it, a holdout file, a product file, a plain file, and no operand.
DEPTH_TARGETS = (
    ("at", ".factory"),
    ("above", "."),
    ("below", ".factory/holdout"),
    ("hfile", ".factory/holdout/HS-001.md"),
    ("pfile", "src/lib.rs"),
    ("plain-d", "d"),
    ("none", ""),
)


def test_depth_spellings_answer_as_their_plain_twin(tmp_path):
    """Every depth spelling the orchestrating session measured recursing in
    the session's own grep answers, in all five caller worlds at the
    read-walls row and with the whole registry, exactly what the same
    command with ``-r`` in the depth's place answers — the code and the tag
    (the ruling's (R1); 12 spellings x 7 targets x 5 worlds x 2 registry
    modes, 840 pairs). Break: the digit rule out of
    :func:`vsdd.hooks.reads._is_recursive`, or ``--depth`` unread."""
    asked: dict = {}
    fired: set = set()
    checked = 0
    worlds = _five_worlds(tmp_path)
    for _world, project, agent in worlds:
        for opt, twin_opt in DEPTH_SPELLINGS:
            for _tname, target in DEPTH_TARGETS:
                form = " ".join(x for x in ("grep", opt, "attacker", target) if x)
                twin = " ".join(
                    x for x in ("grep", twin_opt, "attacker", target) if x
                )
                for mode in ("row", "full"):
                    _assert_equal(asked, fired, project, agent, mode, form, twin)
                    checked += 1
    _assert_all_five(fired, worlds)
    assert checked == 840  # measured as 840, cf572ac6 + this round, 2026-12-06


#: The controls: a digit that is the joined value of an option that takes
#: one — GNU's eight and ugrep's -J, spaced or joined — and the forms that
#: are no depth at all (``-0``, ``--depth=0``, ugrep's refused abbreviation
#: ``--dep=2``). Each answers what the plain command without it answers.
DEPTH_CONTROLS = (
    "-C2",
    "-A2",
    "-B2",
    "-d2",
    "-D2",
    "-m1",
    "-C 2",
    "-A 2",
    "-m 1",
    "-nC2",
    "-e2 -e",
    "-f2 -e",
    "-J2",
    "-0",
    "--depth=0",
    "--dep=2",
)

CONTROL_TARGETS = (".factory", "d", "src/lib.rs")


def test_depth_controls_answer_as_the_plain_command(tmp_path):
    """The controls of the ruling answer as the plain command in all five
    caller worlds at the read-walls row and with the whole registry (16
    controls x 3 targets x 5 worlds x 2 registry modes, 480 pairs, said as
    measured): a digit that is an option's value is no depth (`-d2` and
    `-D2` among them), ``-0`` and ``--depth=0`` are no recursion, and
    ``--dep=2``, which ugrep refuses, stays unread. Break: a value letter
    of :data:`vsdd.hooks.reads._GREP_SHORT_VALUE` gone (`D` or `d` with
    it), the value letters emptied, or ``--depth=0`` read as a
    recursion."""
    asked: dict = {}
    fired: set = set()
    checked = 0
    worlds = _five_worlds(tmp_path)
    for _world, project, agent in worlds:
        for opt in DEPTH_CONTROLS:
            for target in CONTROL_TARGETS:
                form = f"grep {opt} attacker {target}"
                plain = f"grep attacker {target}"
                for mode in ("row", "full"):
                    _assert_equal(asked, fired, project, agent, mode, form, plain)
                    checked += 1
    _assert_all_five(fired, worlds)
    assert checked == 480  # measured as 480, cf572ac6 + this round, 2026-12-06


def test_find_roots_answer_as_the_root_before_the_expression(tmp_path):
    """The reader takes every word of a find as a possible root, so a root
    wherever the session's find — bfs 4.1.1 — takes one (after the
    expression, as the value of ``-f``, after an ``-H`` that follows a
    predicate, after ``--``) answers what the root written before the
    expression answers, in all five caller worlds at the read-walls row and
    with the whole registry (the ruling's (R2): tests alone, no line of the
    reader's find reading moves; 5 forms x 2 roots x 5 worlds x 2 modes,
    100 pairs)."""
    asked: dict = {}
    fired: set = set()
    checked = 0
    forms = [
        ("find -name '*.md' {root}", "find {root} -name '*.md'"),
        ("find -f {root} -name '*.md'", "find {root} -name '*.md'"),
        ("find -name '*.md' -f {root}", "find {root} -name '*.md'"),
        ("find -name '*.md' -H {root}", "find {root} -name '*.md'"),
        ("find -- {root}", "find {root}"),
    ]
    worlds = _five_worlds(tmp_path)
    for _world, project, agent in worlds:
        for root in (".factory", "src"):
            for form, twin in forms:
                form, twin = form.replace("{root}", root), twin.replace("{root}", root)
                for mode in ("row", "full"):
                    _assert_equal(asked, fired, project, agent, mode, form, twin)
                    checked += 1
    _assert_all_five(fired, worlds)
    assert checked == 100  # measured as 100, cf572ac6 + this round, 2026-12-06


def test_targets_named_through_a_file_are_the_pages_limit(tmp_path):
    """Targets named through a file are the page's named limit beside
    ``xargs``, not a reading of the reader (the ruling's (R3), second
    reading): ``grep --from`` and ``find -files0-from`` answer what the
    nearest form the reader already reads answers, and the pass-through
    forms pass for every world. Break: any line moved for such a form."""
    asked: dict = {}
    fired: set = set()
    pairs = (
        ("grep --from=roots.txt attacker", "grep attacker"),
        ("grep --from=list.txt attacker", "grep attacker"),
        ("grep -e attacker --from=roots.txt -2", "grep -r attacker --from=roots.txt"),
        ("find -files0-from roots0.txt -name '*.md'", "find -name '*.md'"),
        ("rg --files-from=list.txt attacker", "rg attacker"),
        ("du --files0-from=roots0.txt", "du ."),
    )
    worlds = _five_worlds(tmp_path)
    for _world, project, agent in worlds:
        for form, twin in pairs:
            for mode in ("row", "full"):
                _assert_equal(asked, fired, project, agent, mode, form, twin)
    # the pass-through the page names: never gathered, never refused
    for _world, project, agent in worlds:
        for text in ("xargs grep attacker < list.txt", "wc --files0-from=list0.txt"):
            code, _tag = _cell(asked, fired, project, agent, "row", text)
            assert code == 0, f"{text!r} answered {code}, the limit says it passes"
    assert asked  # the walk is not empty
    _assert_all_five(fired, worlds)


def test_egrep_and_fgrep_keep_the_base_reading(tmp_path):
    """``egrep`` and ``fgrep`` are the system's GNU programs, for which
    ``-2`` is two lines of context and a folder is answered ``Is a
    directory``: they keep the base's reading, and a digit with them passes
    where the caller world may read the target — in every caller world on
    the state directory and for the implementer and the two main sessions
    on product code — while the holdout-evaluator and the scenario-reviewer
    are refused on ``src/lib.rs`` by their own class wall, the refusal
    tagged ``read-walls/class_denied`` and never the depth's
    ``read-walls/ancestor_search`` (the rider's point (a), corrected to
    what the hook answers; measured on base b2928800, 2026-12-13: 32 cells
    answer 0 and 8 answer the class wall's refusal; 2 programs x 2 targets
    x 5 worlds x 2 registry modes, 40 cells). Break: the name test of the
    depth widened to egrep."""
    asked: dict = {}
    fired: set = set()
    checked = 0
    worlds = _five_worlds(tmp_path)
    for _world, project, agent in worlds:
        for program in ("egrep", "fgrep"):
            for target in (".factory", "src/lib.rs"):
                form = f"{program} -2 attacker {target}"
                for mode in ("row", "full"):
                    code, tag = _cell(asked, fired, project, agent, mode, form)
                    if _world in ("he", "sr") and target == "src/lib.rs":
                        # the holdout-evaluator and the scenario-reviewer are
                        # walled off product code by their own class wall;
                        # the refusal is theirs, never the depth's
                        # read-walls/ancestor_search
                        assert (code, tag) == (10, "read-walls/class_denied"), (
                            f"{form!r} answered {(code, tag)} [{mode}]"
                        )
                    else:
                        assert code == 0, f"{form!r} answered {code} [{mode}]"
                    checked += 1
    _assert_all_five(fired, worlds)
    assert checked == 40  # measured as 40, cf572ac6 + this round, 2026-12-06


def test_a_grep_by_any_name_reads_the_depth(tmp_path):
    """The depth is read for every program whose name is grep: the bare
    word, which is the session's ugrep, and also a path to grep
    (``/usr/bin/grep``) and ``command grep``, which may be GNU grep, where
    ``-NUM`` is context — the conservative reading, for a path does not say
    which program it names. Each answers what its ``-r`` twin answers, in
    all five caller worlds at the read-walls row and with the whole
    registry (finding co-final-product-137-C1-2; 2 forms x 2 targets x 5
    worlds x 2 registry modes, 40 pairs). Break: the name test narrowed to
    the bare word's spelling (``seg.program == "grep"``)."""
    asked: dict = {}
    fired: set = set()
    checked = 0
    worlds = _five_worlds(tmp_path)
    for _world, project, agent in worlds:
        for form, twin in (
            ("/usr/bin/grep -2 attacker {}", "/usr/bin/grep -r attacker {}"),
            ("command grep -2 attacker {}", "command grep -r attacker {}"),
        ):
            for target in (".factory", "src/lib.rs"):
                for mode in ("row", "full"):
                    _assert_equal(
                        asked,
                        fired,
                        project,
                        agent,
                        mode,
                        form.format(target),
                        twin.format(target),
                    )
                    checked += 1
    _assert_all_five(fired, worlds)
    assert checked == 40  # measured as 40, cf572ac6 + this round, 2026-12-06


# --- the generated walk, in process -------------------------------------
#
#: The tokens of the walk: the depth spellings, their values, the controls,
#: the value takers and the plain words of a grep's command line.
WALK_TOKENS = (
    "-2",
    "-n2",
    "-2n",
    "--depth=2",
    "--depth",
    "2",
    "0",
    "--depth=0",
    "-C2",
    "-A2",
    "-e",
    "-d",
    "skip",
    "-r",
    "--",
    "attacker",
    ".factory",
)

_WALK_VALUE_LETTERS = "ABCDdefmJ"


def _cluster_holds_depth(arg: str) -> bool:
    """Whether a short option or cluster holds a depth digit that is not the
    joined value of an option that takes one (the rule of the ruling (R1)b,
    read off the list of value letters, not off the product's table)."""
    for letter in arg[1:]:
        if letter in _WALK_VALUE_LETTERS:
            return False
        if letter in "123456789":
            return True
    return False


def _twin(tokens: tuple[str, ...]) -> tuple[str, ...]:
    """The plain twin of a list: the same list with ``-r`` in each depth's
    place (the ruling's (R1)) — the place of a ``--depth`` whose value
    (behind ``=`` or in the next word) is not ``0``, the value word going
    with it, for ``-r`` takes no value; and the place of a short option or
    cluster whose digit 1 to 9 is not the joined value of an option that
    takes one. A list without a depth is its own twin."""
    out = []
    i = 0
    while i < len(tokens):
        token = tokens[i]
        if token == "--depth" and i + 1 < len(tokens) and tokens[i + 1] != "0":
            out.append("-r")
            i += 2
            continue
        if token == "--depth=2" or (
            token.startswith("-")
            and not token.startswith("--")
            and _cluster_holds_depth(token)
        ):
            out.append("-r")
            i += 1
            continue
        out.append(token)
        i += 1
    return tuple(out)


def _segment(tokens: tuple[str, ...]) -> Segment:
    return Segment(
        text="",
        joiner="",
        assignments=(),
        program="grep",
        args=tokens,
        redirects=(),
        where="/proj",
        opaque=False,
    )


def test_the_depth_walk_agrees_with_its_minus_r_twin():
    """Over every ordered list of up to three tokens of :data:`WALK_TOKENS`
    (17 tokens: 17 + 289 + 4,913 = 5,219 lists — measured, cf572ac6 + this
    round, 2026-12-06), :func:`vsdd.hooks.reads._is_recursive` answers for
    each list what it answers for the list with ``-r`` in each depth's
    place, built by :func:`_twin`: behind the operands, behind ``--``,
    behind ``-e``, doubled, beside the controls, in every order the words
    can stand. Break: the digit rule out, ``--depth`` unread, or the value
    letters emptied."""
    walked = 0
    divergent = []
    for size in (1, 2, 3):
        for combo in itertools.product(WALK_TOKENS, repeat=size):
            twin = _twin(combo)
            if reads._is_recursive(_segment(combo)) != reads._is_recursive(
                _segment(twin)
            ):
                divergent.append((combo, twin))
            walked += 1
    assert walked == 17 + 17**2 + 17**3  # 5,219: the walk is not empty
    assert divergent == [], divergent[:16]


def test_the_measured_forms_still_parse():
    """The literal commands of the orchestrating session's two answer files
    parse to the segments the reader reads, and the reader answers each as
    the ruling says (a spelling the answer files do not hold is not
    measured and is not read here): the depth forms recursion, the controls
    and the plain commands not. Break: any rule of the depth out."""
    recursing = (
        "grep -2 attacker .factory",
        "grep -1 attacker .factory",
        "grep -3 attacker .factory",
        "grep -22 attacker .factory",
        "grep -n2 attacker .factory",
        "grep -2n attacker .factory",
        "grep -i3 attacker .factory",
        "grep --depth=2 attacker .factory",
        "grep --depth=1,3 attacker .factory",
        "grep --depth 2 attacker .factory",
        "grep -e attacker --from=roots.txt -2",
        "grep -2 -d skip attacker .factory",
        "grep -- -2 attacker .factory",
    )
    for command in recursing:
        segment = parse(command, "/proj").segments[0]
        assert reads._is_recursive(segment), command
    plain = (
        "grep attacker .factory",
        "grep -0 attacker .factory",
        "grep --depth=0 attacker .factory",
        "grep --depth 0 attacker .factory",
        "grep -C2 attacker .factory",
        "grep -A2 attacker .factory",
        "grep -B2 attacker .factory",
        "grep -d2 attacker .factory",
        "grep -D2 attacker .factory",
        "grep -m1 attacker .factory",
        "grep -J2 attacker .factory",
        "grep -d skip attacker .factory",
        "egrep -2 attacker .factory",
        "fgrep -2 attacker .factory",
    )
    for command in plain:
        segment = parse(command, "/proj").segments[0]
        assert not reads._is_recursive(segment), command
