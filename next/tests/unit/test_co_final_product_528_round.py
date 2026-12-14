"""The round of ORCH-2662 and ORCH-2707 (co-final-product-528), its narrow
second pass (co-final-product-528-r2) and that pass's levelling mark: the read
wall's widened walk stronger in two shapes, at the pattern function's level
and at the words the walk reads for a move.

ORCH-2662: the spellings a move's word takes (:func:`read_walls._widened_variants`)
carry the dot before EVERY set of the path parts that begin with a star — the
sets of one part first, in the parts' order, then the larger sets — so a hidden
directory inside a hidden directory is among the :mod:`glob` module's hits; the
base's own spellings stand at the head for a word of any number of parts, and
``read_walls._BRACE_CAP`` (256) bounds only the larger sets the cure adds, in
the order the round's
ruling (Q1) fixes, and a word whose sets number more is read by the walk as one
it could not measure, so the read wall refuses what it cannot judge behind the
move ((Q2)).

ORCH-2707 as the second pass brings it right: for a ``cd`` the widened walk
(:func:`read_walls._walked_wide`) reads BOTH words — the first argument, as
the base reads it, and, where it is another word, the word past the option
words by the shell reader's own rule (:func:`vsdd.hooks.shell._cd_target`,
read again in ``read_walls._cd_move_word``) — the widened places the union of
the two readings, the base's first and in the base's order
(``read_walls._move_words``); where both are one word it is one reading;
pushd and popd keep the base's word; the base walk, pushd, popd and what the
holdout's git wall's reader is handed keep every byte.

WHAT THE TESTS DO, BY VALUES ALONE: every text the tests hand the shell
reader's parse is a kept row's own (the rows E1, R1 and M1 of the landed
test file of co-final-product-506, read by an import and typed by nobody);
every segment they hand the walk (:func:`read_walls._walked_wide`) or the
small function that gives it a move's words (``read_walls._move_words``) is
such a row's parsed segment, with a value laid into its arguments by
:func:`dataclasses.replace` where the test says so, the segment's own text
left as the kept row's; ``read_walls._cd_move_word`` is held over argument
tuples alone; directories are made by file calls, in a world the landed
builder lays (next/tests/unit/test_co_final_product_154_round.py::
_walled_story_project) or in a folder of the test's own under
:data:`tmp_path`. The first test's path words are built in a folder of the
test's own and handed to the pattern function, and its words of eight and
nine parts are laid into E1's parsed move segment and handed to the walk in
the landed builder's world (the module's fixture ``world``). The second test
lays the option words into the arguments of E1's move segment. The third
holds ``_cd_move_word`` over argument tuples. The fourth holds the union in
four orders, each in a world of its own: a dash word that is no option
cluster and one that holds a glob character, each laid as the FIRST argument
of R1's move segment, alone and before R1's own move by glob. The last four
hold the four conditions of ``_move_words``: a segment that is no move gives
no word; a cd of one word gives one word; a pushd gives its first argument
alone; the base's reading comes first in the widened places.

THE NARROW THIRD PASS (co-final-product-528-r3) adds two tests of its own,
each over a move's word of 255, 256 and 257 path parts that begin with a
star, the word of 255 parts the control: the base's spellings at the head
of the pattern function's answer for a word of any number of parts, and
the read behind R1's placed move keeping the base's widened places. Both
are played by values alone, as the first test is.

DEFENSIVE WORK ON THE PRODUCT'S OWN WALL: no cell is handed to the hook for
any entry, no command's spelling is made, and nothing runs by a shell. WHERE
EACH TEST IS RED, measured at 2026-12-13 by playing this file whole against
each tree's own product file on a git archive export, one queue line a tree:
on the round's base d9f0ff18 the first two tests and the order test are red
by their assertions, the third and the three other condition tests by an
AttributeError (the base has no ``_cd_move_word`` and no ``_move_words``),
and the four orders of the union test are green (they hold what the base
reads); on the first pass's mark fc628284 the first three tests and the
union test's order of the dash word alone are green, the union test's three
other orders and the order test are red by their assertions, and the three
other condition tests by an AttributeError (no ``_move_words`` there);
behind the cure every test is green. THE THIRD PASS'S TWO TESTS: the words
of 256 and of 257 parts red on the levelled mark 4faf8d92, the worktree as
the pass found it, each by its own assertion, and green on the round's base
and behind the pass's statement; the words of 255 parts the control, green
on all three trees. Held besides
by the round's own table of breaks,
next/tests/unit/co_final_product_528_breaks.json, every row red under its
break by an assertion."""

import dataclasses
import glob
import os
import pytest

from tests.unit.test_co_final_product_154_round import _walled_story_project
from tests.unit.test_co_final_product_506_round import FORMS, _spell
from vsdd.hooks import shell
from vsdd.rules import read_walls


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    """The landed test's own world: the story-ready project the landed
    builder lays, exactly as the landed test's module-scoped fixture of the
    same name lays it. No test of this file writes into it."""
    return str(_walled_story_project(tmp_path_factory.mktemp("twins-world")))


def _kept_row(world, prefix):
    """The reader's own parse of the kept row whose key begins with
    ``prefix`` and a blank, against ``world`` (the landed row's text with
    the world's root laid in by the landed test's own substitution)."""
    command = next(command for key, command, _kept in FORMS
                   if key.startswith(prefix + " "))
    return shell.parse(_spell(world, command), world)


def _brace_word(root, parts):
    """A move's word of ``parts`` brace-group path parts joined under
    ``root``, each group one of a hidden directory's name and a filler's."""
    word = str(root)
    for hidden, filler in parts:
        word = os.path.join(word, "{%s,%s}" % (hidden, filler))
    return word


def _spelled(word, parts, chosen):
    """The word with the chosen brace groups read as stars — the reading the
    pattern function's own conversion gives, spelled here by the test."""
    for index, _part in enumerate(parts):
        hidden, filler = parts[index]
        if index in chosen:
            word = word.replace("{%s,%s}" % (hidden, filler), ".*")
        else:
            word = word.replace("{%s,%s}" % (hidden, filler), "*")
    return word


def _hit_directories(variants):
    """Every directory the :mod:`glob` module's hits of the spellings name,
    asked exactly as the landed test
    ``test_the_hidden_directory_a_brace_group_names_is_among_the_hits`` asks
    it: each spelling whole, the hits sorted, the directories kept."""
    candidates = []
    for variant in variants:
        for hit in sorted(glob.glob(variant)):
            if os.path.isdir(hit):
                candidates.append(os.path.realpath(hit))
    return candidates


def test_the_innermost_hidden_directory_of_two_brace_parts_is_among_the_hits(tmp_path, world):
    """ORCH-2662: where a move's word holds two or three path parts that each
    begin with a brace group and each name a hidden directory, the one inside
    the other, a spelling of the word carries the dot before every part, and
    the innermost hidden directory is among the :mod:`glob` module's hits.
    Red on the round's base by its assertion: the base spells the dot for one
    part at a time, and no spelling of the base carries two dots. The path
    words are built in a folder of the test's own under ``tmp_path`` and
    handed to the pattern function; the words of eight and nine parts are
    also laid into the kept row E1's parsed move segment by
    :func:`dataclasses.replace` and handed, with E1's own parsed read, to the
    walk's function in the landed builder's world (the fixture ``world``)."""
    tree = tmp_path / "shape"
    innermost = tree / ".factory" / ".hidden"
    innermost.mkdir(parents=True)
    (innermost / "HS-001.md").write_text("the scenario\n")

    # two parts, the one inside the other
    parts2 = ((".factory", "none"), (".hidden", "other"))
    word2 = _brace_word(tree, parts2)
    variants2 = read_walls._widened_variants(word2)
    candidates2 = _hit_directories(variants2)
    assert os.path.realpath(str(innermost)) in candidates2, (variants2, candidates2)

    # three parts, the one inside the other
    tree3 = tmp_path / "deep"
    innermost3 = tree3 / ".factory" / ".hidden" / ".deepest"
    innermost3.mkdir(parents=True)
    parts3 = ((".factory", "none"), (".hidden", "other"), (".deepest", "third"))
    word3 = _brace_word(tree3, parts3)
    variants3 = read_walls._widened_variants(word3)
    candidates3 = _hit_directories(variants3)
    assert os.path.realpath(str(innermost3)) in candidates3, (variants3, candidates3)

    # (Q1), the order: a word of one such part yields the base's two
    # spellings in the base's order; a word of none, the base's one
    word1 = os.path.join(str(tree), "{.factory,none}", "holdout")
    assert read_walls._widened_variants(word1) == (
        _spelled(word1, ((".factory", "none"),), ()),
        _spelled(word1, ((".factory", "none"),), {0}),
    ), word1
    assert read_walls._widened_variants("hold*.md") == ("hold*.md",)

    # every spelling the base gives is among the cure's, the undotted reading
    # first
    assert variants2[0] == _spelled(word2, parts2, ())
    base_own = {_spelled(word2, parts2, (index,)) for index in range(len(parts2))}
    assert base_own <= set(variants2), (base_own, variants2)

    # (Q2), the count at eight parts and the cut at nine
    parts8 = tuple((".a%d" % index, "b%d" % index) for index in range(8))
    word8 = _brace_word(tree, parts8)
    assert len(read_walls._widened_variants(word8)) == 256, word8
    parts9 = parts8 + ((".a8", "b8"),)
    word9 = _brace_word(tree, parts9)
    assert len(read_walls._widened_variants(word9)) == 256, word9
    assert read_walls._widened_spellings_cut(word9) is True, word9
    assert read_walls._widened_spellings_cut(word8) is False, word8

    # the walk reads a word whose sets number more as one it could not
    # measure: the read behind the move is refused. The move is the kept row
    # E1's parsed move segment with the built path word laid into its
    # arguments, its own text left as the kept row's; the read is E1's own
    # parsed read; no segment's text is of the round's own and nothing goes
    # through a hook.
    _key, command, _kept_agent = FORMS[0]
    filled = _spell(world, command)
    parsed = shell.parse(filled, world)
    seed = os.path.abspath(world)
    kept_move, kept_read = parsed.segments[0], parsed.segments[1]
    assert kept_move.program == "cd", kept_move
    assert kept_read.program == "cat", kept_read
    move9 = dataclasses.replace(kept_move, args=(word9,))
    yielded = list(read_walls._walked_wide([move9, kept_read], (seed,)))
    assert yielded[-1][6] is True, yielded[-1][4]
    move8 = dataclasses.replace(kept_move, args=(word8,))
    yielded = list(read_walls._walked_wide([move8, kept_read], (seed,)))
    assert yielded[-1][6] is False, yielded[-1][4]


#: The words of the narrow third pass (co-final-product-528-r3, (N2)): one
#: move's word of 255, 256 and 257 path parts that begin with a star, the
#: word of 255 parts the control and the words of 256 and 257 parts red on
#: the levelled mark. Each part is one brace group of the one-character
#: hidden name and the one-character filler, the same for every part, so the
#: chain the word names is a path of about 520 characters below
#: ``tmp_path`` — a path a hosted macOS leg holds.
_CAP_EDGE_PARTS = (
    pytest.param(255, id="255-parts"),
    pytest.param(256, id="256-parts"),
    pytest.param(257, id="257-parts"),
)


@pytest.mark.parametrize("many", _CAP_EDGE_PARTS)
def test_the_base_s_spellings_stand_at_the_head_past_the_cap(tmp_path, many):
    """The narrow third pass (co-final-product-528-r3, (L1)): past the cap,
    every spelling the base gave stands among the answer's, at the head and
    in the base's order, for a word of any number of parts. The answer of
    :func:`read_walls._widened_variants` on a word of ``many`` path parts
    that begin with a brace group each holds the undotted reading and then,
    for each part in the parts' order, the reading with the dot before that
    part alone — ``many`` and one spellings, the base's own, with no cap of
    theirs. Red on the levelled mark 4faf8d92 (the worktree as the third
    pass found it) for the words of 256 and of 257 parts by the length
    assertion: the cap ended the loop before the one-part spellings of the
    256th part and later, and those spellings are wanting. Green on the
    round's base, which spells every one-part reading with no cap, and
    behind the pass's statement; the word of 255 parts is the control, the
    answer equal on all three trees. The word is built in a folder of the
    test's own and handed to the pattern function; no directory is made and
    no command's text is made."""
    parts = ((".a", "b"),) * many
    word = _brace_word(tmp_path / "r3", parts)
    single = read_walls._widened_patterns(word)
    assert single is not None, word
    variants = read_walls._widened_variants(word)

    # the base's own spellings, uncut, one for the undotted reading and one
    # for each part: red on the levelled mark for 256 and 257 parts, where
    # the cap left the answer at 256 spellings
    assert len(variants) == many + 1, (many, len(variants))

    # the base's order: the undotted reading first, then the dot before one
    # part alone, in the parts' order
    assert variants[0] == single, word
    pieces = single.split("/")
    starred = [index for index, part in enumerate(pieces)
               if part.startswith("*")]
    assert len(starred) == many, (many, len(starred))
    for offset, index in enumerate(starred):
        dotted = list(pieces)
        dotted[index] = "." + dotted[index]
        assert variants[1 + offset] == "/".join(dotted), (offset, index, word)


@pytest.mark.parametrize("many", _CAP_EDGE_PARTS)
def test_behind_a_placed_move_the_widened_places_keep_the_base_s_directories(
        tmp_path, world, many):
    """The narrow third pass (co-final-product-528-r3, (L2)): behind a
    segment the reader placed again, the read's widened places hold every
    directory the base's hold, for a move's word of any number of parts.
    The word of ``many`` brace-group parts is laid into the kept row E1's
    parsed move segment by :func:`dataclasses.replace` (its own text left
    as the kept row's); behind it stand R1's own parsed move by glob, which
    the reader placed, and E1's own parsed read, which the reader could not
    place; the three are handed to :func:`read_walls._walked_wide` alone in
    the landed builder's world (the fixture ``world``, written by nobody).
    The read is not cut — the cut of the word of 255 parts and more ended
    where the reader placed R1's move again — and the chain of directories
    the word names, the fillers at every part and the hidden name at the
    last part, both made under ``tmp_path`` by the test's own file calls,
    is among the read's widened places: the hidden directory of the last
    part is reached by the spelling with the dot before that part alone,
    which the levelled mark 4faf8d92 held for the first 255 parts alone.
    Red on the levelled mark for the words of 256 and of 257 parts by the
    membership assertion; green on the round's base, which spelled every
    one-part reading with no cap, and behind the pass's statement; the word
    of 255 parts is the control. No command's text is made and nothing is
    handed to a hook."""
    root = tmp_path / "probe"
    fillers = root.joinpath(*("b",) * many)
    hidden_last = root.joinpath(*(("b",) * (many - 1)), ".a")
    fillers.mkdir(parents=True)
    hidden_last.mkdir(parents=True)
    word = _brace_word(root, ((".a", "b"),) * many)

    e1 = _kept_row(world, "E1")
    move, read = e1.segments[0], e1.segments[1]
    assert move.program == "cd", move
    assert read.program == "cat", read
    r1 = _kept_row(world, "R1")
    placed_move = r1.segments[0]
    assert placed_move.program == "cd", placed_move
    seed = os.path.abspath(world)

    laid = dataclasses.replace(move, args=(word,))
    walked = list(read_walls._walked_wide(
        [laid, placed_move, read], (seed,)))
    assert walked[-1][6] is False, walked[-1]
    hidden = os.path.abspath(str(hidden_last))
    assert hidden in walked[-1][4], walked[-1]


def test_a_cd_s_option_words_leave_the_widened_reading(world):
    """ORCH-2707: over the reader's own parse of the unit's first kept row
    (E1, the landed test file's own, read by an import and typed by nobody),
    the move's parsed segment laid again with an option word before its word
    in its arguments — in turn each option word that ``_cd_target``'s own
    text names, a pair of them, the clustered word of two, and the two
    dashes — the read behind the move has the directory the word names among
    its widened candidates, as it has with no option word laid: the control,
    green on the base too. The first four values of every yield, the base
    walk's own, are equal with and without the option word. Red on the
    round's base by its assertion, where the walk takes the first argument
    for the word and the option word holds no glob. No command's text is
    made: the option word is a value in the arguments of a parsed segment,
    handed to the walk's function alone."""
    _key, command, _kept_agent = FORMS[0]
    filled = _spell(world, command)
    parsed = shell.parse(filled, world)
    seed = os.path.abspath(world)
    move, read = parsed.segments[0], parsed.segments[1]
    assert move.program == "cd", move
    assert read.program == "cat", read
    control = list(read_walls._walked_wide(parsed.segments, (seed,)))
    target = os.path.join(world, ".factory")
    assert target in control[-1][4], control[-1][4]
    for laid_args in (("-L",), ("-P",), ("-e",), ("-@",), ("-L", "-P"), ("-LP",),
                      ("--",)):
        laid = dataclasses.replace(move, args=laid_args + move.args)
        walked = list(read_walls._walked_wide([laid, read], (seed,)))
        assert walked[-1][4] == control[-1][4], (laid_args, walked[-1][4],
                                                 control[-1][4])
        for got, want in zip(walked, control):
            assert (got[0].program, got[1], got[2], got[3]) == \
                   (want[0].program, want[1], want[2], want[3]), \
                (laid_args, got[:4], want[:4])


def test_the_word_past_a_cd_s_option_words_over_argument_tuples(world):
    """The second pass (co-final-product-528-r2, (L2)): ``_cd_move_word``
    over argument tuples alone — no segment is built and no command's text
    is made. W is the kept row E1's own move word, read from the landed
    module's parse of it (typed by nobody). The two dashes end the options,
    so a word behind them that begins with a dash is the word; a clustered
    option word is one option word; an option pair leaves the word that
    follows them; the lone dash is a word of its own and no option; a lone
    option word leaves no word. Red under the round's row
    cfp528-two-dashes-not-the-end: with the two-dashes branch dropped, the
    dashes are skipped as an option and the word behind them is missed."""
    _key, command, _kept_agent = FORMS[0]
    filled = _spell(world, command)
    parsed = shell.parse(filled, world)
    W = parsed.segments[0].args[0]
    assert read_walls._cd_move_word(("--", "-L", W)) == "-L"
    assert read_walls._cd_move_word(("-LP", W)) == W
    assert read_walls._cd_move_word(("-L", "-P", W)) == W
    assert read_walls._cd_move_word(("-",)) == "-"
    assert read_walls._cd_move_word(("-L",)) == ""


#: The four orders of the union test: the word laid as the FIRST argument of
#: the kept row R1's parsed move segment, whether R1's own parsed move by glob
#: stands behind it, the base walk's own candidates of the read and its
#: widened places — each beyond the seed, as paths under the world's root.
_UNION_ORDERS = (
    pytest.param("-work", False, ("-work",), ("-work",),
                 id="dash-word-alone"),
    pytest.param("-work", True, ("-work",),
                 ("-work", ".factory", os.path.join("-work", ".factory")),
                 id="dash-word-before-a-second-move"),
    pytest.param("-w*k", False, (), ("-work",),
                 id="dash-word-with-a-glob-character-alone"),
    pytest.param("-w*k", True, (),
                 ("-work", ".factory", os.path.join("-work", ".factory")),
                 id="dash-word-with-a-glob-character-before-a-second-move"),
)


@pytest.mark.parametrize("laid_word, second_move, candidates, places", _UNION_ORDERS)
def test_a_cd_s_first_word_that_begins_with_a_dash_keeps_the_base_s_widened_places(
        tmp_path, laid_word, second_move, candidates, places):
    """The second pass (co-final-product-528-r2, (L3)) and its levelling
    mark, the union: over the kept row R1's parsed move segment with a dash
    word laid as its FIRST argument by :func:`dataclasses.replace` (its own
    text left as the kept row's) — a dash word that is no option cluster,
    ``-work``, and the same word with a glob character in it, ``-w*k`` —
    the read's widened places hold every place the base read from the first
    argument, in the base's order, each order in a world of its own that the
    landed builder lays for the test, with a directory ``-work`` and under it
    a directory that R1's own glob word names, ``.factory``, both made by the
    test's own file calls; the module's shared world is not touched. ALONE,
    behind ``-work`` the places are the root and that directory; behind
    ``-w*k`` they are the root and the directory the glob names, where the
    base walk's own candidates are the root alone. BEFORE R1's own parsed
    move by glob they are the root, that directory, the ``.factory`` under
    the root and the ``.factory`` under that directory, for either word. On
    the first pass's mark fc628284, which read the word past the option
    words alone, the order of ``-work`` alone is GREEN (the base walk's own
    candidates hold its directory there), and each of the three other orders
    is RED by its assertion: there ``-work`` before the second move loses
    the ``.factory`` under ``-work``, and ``-w*k`` loses ``-work`` alone and
    both ``-work`` and the ``.factory`` under it before the second move.
    Green on the round's base and behind the cure. Red under the round's row
    cfp528-first-word-reading-out: with the reading of the first argument
    taken out, no place of the first argument is read."""
    world = str(_walled_story_project(tmp_path))
    os.makedirs(os.path.join(world, "-work", ".factory"))
    parsed = _kept_row(world, "R1")
    move, read = parsed.segments[0], parsed.segments[1]
    assert move.program == "cd", move
    assert read.program == "cat", read
    seed = os.path.abspath(world)

    laid = dataclasses.replace(move, args=(laid_word,))
    segments = [laid, move, read] if second_move else [laid, read]
    walked = list(read_walls._walked_wide(segments, (seed,)))
    assert walked[-1][1] == (seed,) + tuple(
        os.path.join(seed, one) for one in candidates), walked[-1]
    assert walked[-1][4] == (seed,) + tuple(
        os.path.join(seed, one) for one in places), walked[-1]


def test_a_segment_that_is_no_move_gives_the_widened_walk_no_word(world):
    """The levelling mark of the second pass, the first condition of
    ``read_walls._move_words`` (co-final-product-528-r2-C1-1 (1)): a segment
    that is no move gives the widened walk no word, so its first argument is
    never read as a move's word. The segment is the kept row E1's own parsed
    read (``cat``), handed to the small function as the reader parsed it;
    nothing is laid. Red under the round's row cfp528-move-words-no-move-read
    by its assertion: with the guard dropped the read's first argument is
    given as a move's word."""
    parsed = _kept_row(world, "E1")
    read = parsed.segments[1]
    assert read.program == "cat", read
    assert read.args, read
    assert read_walls._move_words(read) == (), read


def test_a_cd_of_one_word_gives_the_widened_walk_that_word_once(world):
    """The levelling mark of the second pass, the second condition of
    ``read_walls._move_words`` (co-final-product-528-r2-C1-1 (2)): where a
    cd's first argument is the word past its option words, both readings are
    one word and the walk reads it once. The segment is the kept row E1's
    own parsed move (``cd`` by glob, one word), handed to the small function
    as the reader parsed it; nothing is laid. Red under the round's row
    cfp528-move-words-one-word-twice by its assertion: with the two words
    never held equal the one word is given twice."""
    parsed = _kept_row(world, "E1")
    move = parsed.segments[0]
    assert move.program == "cd", move
    assert len(move.args) == 1, move
    assert read_walls._move_words(move) == (move.args[0],), move


def test_a_pushd_gives_the_widened_walk_its_first_argument_alone(world):
    """The levelling mark of the second pass, the third condition of
    ``read_walls._move_words`` (co-final-product-528-r2-C1-1 (3)): pushd
    keeps the base's word, its first argument, and is not read past option
    words as a cd is. The segment is the kept row M1's own parsed move
    (``pushd`` by glob), handed to the small function as the reader parsed
    it, and again with an option word and with the two dashes laid before
    its word by :func:`dataclasses.replace`. Red under the round's row
    cfp528-move-words-pushd-past-options by its assertion: with the cd's
    reading taken for every move the pushd's word past the laid option word
    is given as well."""
    parsed = _kept_row(world, "M1")
    move = parsed.segments[0]
    assert move.program == "pushd", move
    assert read_walls._move_words(move) == (move.args[0],), move
    for laid_args in (("-L",), ("--",)):
        laid = dataclasses.replace(move, args=laid_args + move.args)
        assert read_walls._move_words(laid) == (laid_args[0],), (laid_args, laid)


def test_the_base_s_reading_comes_first_in_the_widened_places(tmp_path):
    """The levelling mark of the second pass, the fourth condition of
    ``read_walls._move_words`` (co-final-product-528-r2-C1-1 (4), as the
    second pass's confirmer worded it): the base's reading, the cd's first
    argument, comes first and the word past the option words behind it. In a
    world the landed builder lays for the test, with the directories ``--``
    and ``-work`` and a ``.factory`` under each made by the test's own file
    calls, the two dashes and ``-work`` are laid as the arguments of the kept
    row R1's parsed move segment by :func:`dataclasses.replace`; behind it
    stand R1's own parsed move by glob and R1's read. The read's widened
    places are exactly the root, ``--``, ``-work``, the ``.factory`` under
    the root, under ``--`` and under ``-work``, in that order. Red on the
    round's base and on the first pass's mark fc628284 by its assertion
    (each read one of the two words alone). Red under the round's row
    cfp528-move-words-base-reading-second by its assertion: with the two
    readings given the other way round the ``.factory`` under ``-work``
    comes before the one under ``--``."""
    world = str(_walled_story_project(tmp_path))
    for name in ("--", "-work"):
        os.makedirs(os.path.join(world, name, ".factory"))
    parsed = _kept_row(world, "R1")
    move, read = parsed.segments[0], parsed.segments[1]
    assert move.program == "cd", move
    assert read.program == "cat", read
    seed = os.path.abspath(world)

    laid = dataclasses.replace(move, args=("--", "-work"))
    walked = list(read_walls._walked_wide([laid, move, read], (seed,)))
    assert walked[-1][4] == (
        seed,
        os.path.join(seed, "--"),
        os.path.join(seed, "-work"),
        os.path.join(seed, ".factory"),
        os.path.join(seed, "--", ".factory"),
        os.path.join(seed, "-work", ".factory"),
    ), walked[-1]
