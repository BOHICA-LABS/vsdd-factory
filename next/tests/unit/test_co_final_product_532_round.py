"""The round co-final-product-532: the exact cure of ORCH-2602 (what stands
of ORCH-1699), ruled by the director's answer on user row 247, way (b). A
relative write behind a move spelled as a wrapper's directory option (``env
-C``, ``env --chdir``, ``sudo -D``, ``sudo --chdir``) at a word the reader
cannot read is refused, for every caller but in two places, by the clause
``write-scopes/unread_move``: the shell reader marks a program whose folder a
wrapper's option set at a word it could not read (one field of the parsed
segment, ``chdir_unread``), and the write walls raise their record of an
unread move over that program's own writes and over the commands inside it, a
redirect that the calling shell itself opens on the same line, before the
wrapper moves, staying judged as today; the two places: where a later
wrapper's directory option names a literal absolute directory, the mark is
taken away and the write walls judge the write at that directory as its
plain twin; and where the unread word that sets the place begins with a
slash, the written file's path meets the write rule's ordered checks
before the clause: in case 7 below the person's own session is refused by
them as a write outside the project (``write-scopes/outside_project``) and
not by the clause, and the implementer and the test-writer are refused with
the clause's tag, by the row alone and by the whole registry.

The texts this file hands to the reader and to the hook are of four sorts.
(1) Texts composed from the landed module's own tuples
(``test_co_final_product_424_round``: ``UNREAD_MOVES``, ``REFUSED_FORMS``)
and the shell reader's own table ``_WRAPPER_CHDIR_OPTIONS``, read by import:
the first pass's grid, composed as the kept tool of the measure of
co-final-product-526 composed its own (the literal twin's word and the plain
cd twins' moves and joiners typed as that tool types them), and the nested
spellings of the narrow second pass, which lays a second wrapper before the
wrapped program of the same rows. (2) Kept rows of that measure or of its o1
play, typed again as they stand. (3) The orchestrating session's own texts
for the cases of ORCH-2759, word for word, the fixer's texts it adopted as
its own among them; ``ROOT`` in such a text is the test's own project root,
joined as the first way out joins its own. (4) Texts, and parts of composed
texts, typed by a seat, again or anew, and not read from the reader's
table, a landed tuple, a kept row or the orchestrating session's two
files of texts: the first pass's control twin and one of its reader
texts, each a landed test's text typed again; two
reader texts of the first pass, each a kept row with a second command joined
on; the rider's first way out; the write shape of the first pass's reader
test of the mark; the helper that types the two second wrappers with their
short directory options instead of reading them from the table (every
nested set uses it); the absolute words of the second pass's later
directory options; three texts of the second pass's own; and the two
adopted ways out and the text of case 5 joined by a line feed, which the
orchestrating session's files name in words alone. Each text of the fourth
sort, each typed part of a composed text and each part by which this file
cuts the landed forms is named by its line, with what it equals or where it
comes from, in THE LIST of the record
rewrite/findings/outcomes/co-final-product-532-r2-levelling-3.json (its
entry ORCH-2759)."""

from __future__ import annotations

import os
import re

import pytest

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.hooks import registry
from vsdd.hooks.shell import _WRAPPER_CHDIR_OPTIONS, _resolve, parse
from vsdd.hooks.writes import relative_write_targets, thread_names

ROW = next(entry for entry in registry.RULES if entry.id == "write-scopes")

#: The head the landed tuple's forms move by; the measure's kept tool strips
#: it and so does this file's composition.
_HEAD = 'cd "$(printf .factory)"'


def _rests():
    """The write shapes the measure kept: each REFUSED_FORMS entry whose move
    is the cd head, or whose shell's command string that head leads, minus
    the head (the string re-wrapped whole); the entries of the other eight
    moves and the pushd-headed, git and subshell entries are not taken."""
    out = []
    for form in R424_REFUSED_FORMS():
        if "git" in form:
            continue
        if form.startswith("pushd "):
            continue
        if form.startswith(_HEAD + " && "):
            rest = form[len(_HEAD) + 4:]
            if rest.lstrip().startswith("("):
                continue
            out.append(rest)
        elif form.startswith(_HEAD + "; "):
            out.append(form[len(_HEAD) + 2:])
        elif form.startswith("sh -c '" + _HEAD + " && "):
            inner = form[len("sh -c '" + _HEAD + " && "):-1]
            out.append(f"sh -c '{inner}'")
    return out


def R424_REFUSED_FORMS():
    """The landed module's own forms, imported, never retyped."""
    from tests.unit import test_co_final_product_424_round as landed
    return landed.REFUSED_FORMS


def _words():
    """The word of each kind from the landed tuple: eight unread words and
    the ninth kind, the literal word the CDPATH entry's move names."""
    from tests.unit import test_co_final_product_424_round as landed
    words, literal = [], None
    for move in landed.UNREAD_MOVES:
        if move.startswith("cd "):
            words.append(move[3:])
        else:
            literal = move.split()[-1]
    return words, literal


def _spellings():
    """(wrapper, flag, style) from the reader's own table: the short option
    with its word, the long option with ``=``, the long option with its
    word."""
    for wrapper, (short, long_) in sorted(_WRAPPER_CHDIR_OPTIONS.items()):
        yield wrapper, short, "sep"
        yield wrapper, long_, "eq"
        yield wrapper, long_, "longsep"


def _wrapped(wrapper, flag, style, word):
    if style == "eq":
        return f"{wrapper} {flag}={word}"
    return f"{wrapper} {flag} {word}"


def _cell_groups():
    """The kept grid's own rows as (name, [texts]): the gap proper (the
    wrapped program itself writes or runs a command string that writes), the
    wrapped program's own redirect (shape .1), the segments behind it, the
    literal word under a wrapper, the literal twins and the plain cd twins."""
    rests = _rests()
    words, literal = _words()
    gap, shape_one, behind = [], [], []
    for at, rest in enumerate(rests):
        if at == 0:
            shape_one = rest
        elif at <= 14 or rest.startswith("sh -c '"):
            gap.append(rest)
        else:
            behind.append(rest)
    groups = {
        "gap": [],
        "shape_one": [],
        "behind": [],
        "literal_word": [],
        "literal_twin": [],
        "cd_twin": [],
    }
    for wrapper, flag, style in _spellings():
        for word in words:
            for rest in gap:
                groups["gap"].append(f"{_wrapped(wrapper, flag, style, word)} {rest}")
            groups["shape_one"].append(
                f"{_wrapped(wrapper, flag, style, word)} {shape_one}")
            for rest in behind:
                groups["behind"].append(
                    f"{_wrapped(wrapper, flag, style, word)} {rest}")
            for rest in rests:
                groups["literal_twin"].append(
                    f"{_wrapped(wrapper, flag, style, '.factory')} {rest}")
                groups["cd_twin"].append(f"cd {word} && {rest}")
        for rest in rests:
            groups["literal_word"].append(
                f"{_wrapped(wrapper, flag, style, literal)} {rest}")
            groups["cd_twin"].append(f"CDPATH=/usr cd {literal} && {rest}")
    return groups


_GROUPS = _cell_groups()


#: The measure's o1 play, the seven forms of the gap (v1 to v5, s1, s2), the
#: literal twin t1 and the control c1, each the kept row's own text.
MOVE_GAP_FORMS = (
    'env -C "$(printf .factory)" sh -c \'echo x >> holdout/HS-001.md\'',
    'env --chdir="$(printf .factory)" sh -c \'echo x >> holdout/HS-001.md\'',
    'env -C "$(printf .factory)" tee -a holdout/HS-001.md <<< x',
    'env -C "$D" tee -a holdout/HS-001.md <<< x',
    'sudo -D "$(printf .factory)" tee -a holdout/HS-001.md <<< x',
    'sudo --chdir="$(printf .factory)" tee -a holdout/HS-001.md <<< x',
    'env -C "$(printf .factory)" touch holdout/HS-001.md',
)
LITERAL_TWIN_FORM = 'env -C .factory sh -c \'echo x >> holdout/HS-001.md\''
CONTROL_FORM = 'env -C src sh -c \'echo x > notes.txt\''
CONTROL_CD_TWIN = "cd src && echo x > notes.txt"

CALLERS = (None, "vsdd-factory:implementer", "vsdd-factory:test-writer")


def _run(root, command, agent_type=None, whole=False):
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(root)
    if agent_type:
        payload["agent_type"] = agent_type
        payload["agent_id"] = "cfp532-round"
    else:
        payload.pop("agent_type", None)
        payload.pop("agent_id", None)
    payload["tool_input"] = {"command": command}
    return helpers.run_hook(payload, "gate",
                            entries=None if whole else (ROW,),
                            env=base_env(root))


@pytest.fixture(scope="module")
def story(tmp_path_factory):
    p = rule_projects.story_project(tmp_path_factory.mktemp("cfp532"))
    rule_projects.red(p)
    return p


@pytest.mark.parametrize("command", _GROUPS["gap"] + list(MOVE_GAP_FORMS))
def test_a_relative_write_behind_a_wrapper_option_at_an_unread_word_is_refused(
        story, command):
    """Every cell of the gap proper: refused for every caller, the main
    session's included, by the clause's own word, by the write-scopes row
    alone and by the whole registry."""
    for agent in CALLERS:
        for whole in (False, True):
            code, _out, err = _run(story.root, command, agent_type=agent,
                                   whole=whole)
            assert code == 10, (command, agent, whole, err)
            assert "write-scopes/unread_move" in err, (command, agent, whole, err)


@pytest.mark.parametrize("command", _GROUPS["cd_twin"])
def test_the_plain_cd_twins_stay_refused_by_the_clause(story, command):
    """The plain cd twin of every form: refused by the clause as on the base."""
    for agent in CALLERS:
        for whole in (False, True):
            code, _out, err = _run(story.root, command, agent_type=agent,
                                   whole=whole)
            assert code == 10, (command, agent, whole, err)
            assert "write-scopes/unread_move" in err, (command, agent, whole, err)


@pytest.mark.parametrize("command", _GROUPS["literal_twin"])
def test_the_literal_twins_stay_refused_as_a_state_folder_write(story, command):
    """The literal twins: refused as a write into the state folder, as on the
    base."""
    for agent in CALLERS:
        for whole in (False, True):
            code, _out, err = _run(story.root, command, agent_type=agent,
                                   whole=whole)
            assert code == 10, (command, agent, whole, err)
            assert "write-scopes/shell_state_write" in err, (
                command, agent, whole, err)


@pytest.mark.parametrize("command", _GROUPS["literal_word"])
def test_the_literal_word_under_a_wrapper_answers_as_the_base(story, command):
    """The ninth kind, a literal word under a wrapper: the reader reads it,
    and the answer is the base's."""
    for agent in CALLERS:
        for whole in (False, True):
            code, _out, err = _run(story.root, command, agent_type=agent,
                                   whole=whole)
            assert code == 0, (command, agent, whole, err)


@pytest.mark.parametrize("command", _GROUPS["shape_one"] + _GROUPS["behind"])
def test_the_redirect_and_the_segments_behind_stay_judged_as_today(
        story, command):
    """Shape .1, the wrapped program's own redirect, which the calling shell
    opens before the wrapper moves, and the segments behind the wrapped
    program: exit 0 with no word, for every kind, spelling and caller."""
    for agent in CALLERS:
        for whole in (False, True):
            code, _out, err = _run(story.root, command, agent_type=agent,
                                   whole=whole)
            assert code == 0, (command, agent, whole, err)


def test_the_rows_example_is_refused(story):
    """The kept cell v3, the row's example: a holdout scenario appended to by
    an agent walled from it, the person's own session beside it."""
    command = 'env -C "$(printf .factory)" tee -a holdout/HS-001.md <<< x'
    for agent in CALLERS:
        for whole in (False, True):
            code, _out, err = _run(story.root, command, agent_type=agent,
                                   whole=whole)
            assert code == 10, (agent, whole, err)
            assert "write-scopes/unread_move" in err, (agent, whole, err)


def test_the_two_ways_out_judged_as_today(story):
    """Term (1) of the answer on row 126 as row 247 names it: the file's
    absolute path, and the folder written out — each judged as the rule
    always judged it, and the refusal's sentence names no way out this build
    refuses."""
    from vsdd.rules.write_scopes import _BLOCK_TEXT

    _reason, fix = _BLOCK_TEXT["unread_move"](p="holdout/HS-001.md")
    lowered = fix.lower()
    assert "absolute" in lowered or "path" in lowered, fix
    assert "literal" in lowered, fix
    # the file's absolute path: the row's example with its relative word
    # joined to the project root (one of the texts no kept file holds; L2 to
    # L5 of THE LIST in co-final-product-532-r2-levelling-3 are others); the
    # base answered it exit 0 with no word, for the three callers and both
    # ways of asking, and the cured tree answers as the base did
    command = (
        'env -C "$(printf .factory)" tee -a '
        f'{story.root}/holdout/HS-001.md <<< x')
    for agent in CALLERS:
        for whole in (False, True):
            code, _out, err = _run(story.root, command, agent_type=agent,
                                   whole=whole)
            assert code == 0, (agent, whole, err)
    # the folder written out: the kept control c1 and its plain cd twin
    for agent in CALLERS:
        code, _out, err = _run(story.root, CONTROL_FORM, agent_type=agent)
        if agent is None:
            assert code == 0, (agent, err)
        else:
            assert code == 10, (agent, err)
            assert "write-scopes/story_only" in err, (agent, err)
        code, _out, err = _run(story.root, CONTROL_CD_TWIN, agent_type=agent)
        if agent is None:
            assert code == 0, (agent, err)
        else:
            assert code == 10, (agent, err)
            assert "write-scopes/story_only" in err, (agent, err)
    # the kept literal twin t1 is refused as a write into the state folder
    code, _out, err = _run(story.root, LITERAL_TWIN_FORM)
    assert code == 10, err
    assert "write-scopes/shell_state_write" in err, err


def test_the_mark_stands_on_the_wrapped_segment():
    """The reader's own mark: raised on the wrapped segment for the eight
    unread kinds, on no segment of the literal word, the literal twins and
    the plain twins; ``where`` is the base's own, byte for byte."""
    words, _literal = _words()
    for word in words:
        for wrapper, flag, style in _spellings():
            form = (f"{_wrapped(wrapper, flag, style, word)} "
                    "touch holdout/HS-001.md")
            threaded = thread_names(parse(form, "/proj"))
            seg = threaded.segments[0]
            assert getattr(seg, "chdir_unread", False) is True, form
            # the place is the base's own: the word joined unexpanded, or ""
            # where the reader guesses nothing (a tilde spelling)
            assert seg.where in (os.path.normpath("/proj/" + word.strip('"')),
                                 ""), form
            for inner in seg.inner or ():
                assert getattr(inner, "chdir_unread", False) is False, form
    # the literal word, the literal twin and the plain cd twin carry no mark
    threaded = thread_names(parse(
        'env --chdir include-cfp424 touch holdout/HS-001.md', "/proj"))
    assert getattr(threaded.segments[0], "chdir_unread", False) is False
    threaded = thread_names(parse(
        'env -C .factory touch holdout/HS-001.md', "/proj"))
    assert getattr(threaded.segments[0], "chdir_unread", False) is False
    threaded = thread_names(parse(
        'cd "$(printf .factory)" && echo hi > out.txt', "/proj"))
    assert getattr(threaded.segments[0], "chdir_unread", False) is False
    # the wrapped segment's place is the base's own, joined unexpanded
    threaded = thread_names(parse(
        'env -C "$(printf .factory)" echo x >> holdout/HS-001.md', "/proj"))
    assert threaded.segments[0].where == "/proj/$(printf .factory)"
    threaded = thread_names(parse(
        'env -C "$(printf .factory)" echo x >> holdout/HS-001.md; '
        'echo hi > other.txt', "/proj"))
    assert threaded.segments[0].where == "/proj/$(printf .factory)"
    assert threaded.segments[1].where == "/proj"


def test_the_record_stands_over_the_wrapped_program_and_its_interior():
    """The write walls' record, raised by the mark alone: it stands over the
    wrapped segment and over every segment of its interior, and over no
    segment behind it."""
    threaded = thread_names(parse(
        'env -C "$(printf .factory)" sh -c \'echo x >> holdout/HS-001.md\'; '
        'echo hi > other.txt', "/proj"))
    wrapped, behind = threaded.segments[0], threaded.segments[1]
    assert getattr(wrapped, "unread_move", False) is True
    for inner in wrapped.inner or ():
        assert inner.unread_move is True
    assert behind.unread_move is False
    # the literal word under a wrapper raises nothing
    threaded = thread_names(parse(
        'env --chdir include-cfp424 touch holdout/HS-001.md', "/proj"))
    assert threaded.segments[0].unread_move is False


def test_the_wrapped_segments_own_redirects_stay_out_of_the_relative_targets():
    """The relative targets of the wrapped segment of shape .1 are none, for
    the calling shell opens its redirects before the wrapper moves; those of
    the wrapped program's own writes are the base's."""
    threaded = thread_names(parse(
        'env -C "$(printf .factory)" echo x >> holdout/HS-001.md', "/proj"))
    assert relative_write_targets(threaded.segments[0]) == ()
    threaded = thread_names(parse(
        'env -C "$(printf .factory)" touch holdout/HS-001.md', "/proj"))
    assert relative_write_targets(threaded.segments[0]) == (
        "holdout/HS-001.md",)
    threaded = thread_names(parse(
        'env -C "$(printf .factory)" tee -a holdout/HS-001.md <<< x', "/proj"))
    assert relative_write_targets(threaded.segments[0]) == (
        "holdout/HS-001.md",)


# --- the narrow second pass (co-final-product-532-r2): the mark, once set
# --- in a segment, stays set unless a later wrapper's directory option
# --- names a literal absolute directory.


def _tags(err):
    """The write walls' and the read walls' tags the hook's answer names."""
    return sorted(set(re.findall(r"(?:write-scopes|read-walls)/[\w-]+", err)))


def _form_rests(*indexes):
    """The write shapes of the landed tuple's forms at ``indexes``, cut the
    way this file's own composition cuts them (nothing typed)."""
    from tests.unit import test_co_final_product_424_round as landed
    out = []
    for index in indexes:
        form = landed.REFUSED_FORMS[index]
        if form.startswith(_HEAD + " && "):
            out.append(form[len(_HEAD) + 4:])
        elif form.startswith(_HEAD + "; "):
            out.append(form[len(_HEAD) + 2:])
        else:
            raise AssertionError(form)
    return out


def _second_wrappers(directory):
    """The two second wrappers: env and sudo, each with its short directory
    option typed by hand, equal to the reader's table's short options, its
    word ``directory`` as handed in: the ninth kind's literal word as it
    stands, or joined by the caller to the place the text is read at."""
    return (f"env -C {directory}", f"sudo -D {directory}")


def _nested_rests():
    """The write shapes of the kept rows the pass nests: the fifteen shapes
    of the gap, the shape .1 the calling shell opens, and the shapes .27 and
    .28 of the landed tuple, whose moves stand behind the write."""
    gap = [rest for at, rest in enumerate(_rests())
           if 1 <= at <= 14 or rest.startswith("sh -c '")]
    shape_one, behind_27, behind_28 = _form_rests(0, 27, 28)
    assert len(gap) == 15
    return gap, shape_one, behind_27, behind_28


def _nested_texts():
    """The nested spellings of (P2)(a): every kept row of the gap (the eight
    unread kinds, the fifteen shapes, the six spellings) with a second
    wrapper of each of the two wrapper programs laid before the wrapped
    program, its directory the ninth kind's literal word, relative as it
    stands. 1,440 texts."""
    gap, _one, _r27, _r28 = _nested_rests()
    words, literal = _words()
    out = []
    for wrapper, flag, style in _spellings():
        for word in words:
            first = _wrapped(wrapper, flag, style, word)
            for second in _second_wrappers(literal):
                for rest in gap:
                    out.append(f"{first} {second} {rest}")
    assert len(out) == 1440
    return out


def _nested_absolute_texts(directory):
    """The nested spellings of (P2)(b): the same rows and second wrappers
    with the word joined to the place the text is read at. 1,440 texts."""
    gap, _one, _r27, _r28 = _nested_rests()
    words, literal = _words()
    out = []
    for wrapper, flag, style in _spellings():
        for word in words:
            first = _wrapped(wrapper, flag, style, word)
            for second in _second_wrappers(f"{directory}/{literal}"):
                for rest in gap:
                    out.append(f"{first} {second} {rest}")
    assert len(out) == 1440
    return out


@pytest.mark.parametrize("command", _nested_texts())
def test_a_later_literal_relative_directory_leaves_the_mark_standing(
        command):
    """(P2)(a) at the reader: behind a first wrapper's directory option at a
    word the reader cannot read, a second wrapper's option that names a
    literal relative directory joins the place to the unread word
    (``_resolve``), and so leaves the mark standing; read by getattr with a
    default, so that a tree without the field is red by an assertion and
    never by an error."""
    threaded = thread_names(parse(command, "/proj"))
    assert getattr(threaded.segments[0], "chdir_unread", False) is True, command


@pytest.mark.parametrize("command", _nested_texts())
def test_a_later_literal_relative_directory_is_refused(story, command):
    """(P2)(a) at the hook: the wrapped program's relative write is refused
    with the clause's own code for the main session, the implementer and the
    test-writer, by the write-scopes row alone and by the whole registry."""
    for agent in CALLERS:
        for whole in (False, True):
            code, _out, err = _run(story.root, command, agent_type=agent,
                                   whole=whole)
            assert code == 10, (command, agent, whole, err)
            assert "write-scopes/unread_move" in err, (command, agent, whole,
                                                       err)


@pytest.mark.parametrize("command", _nested_absolute_texts("/proj"))
def test_a_later_literal_absolute_directory_takes_the_mark_away(command):
    """(P2)(b) at the reader: a later option that names a literal absolute
    directory sets the place whole: the mark does not stand, and ``where``
    is that directory."""
    threaded = thread_names(parse(command, "/proj"))
    assert getattr(threaded.segments[0], "chdir_unread", False) is False, \
        command
    assert threaded.segments[0].where == "/proj/include-cfp424", command


def test_a_later_literal_absolute_directory_is_judged_as_its_plain_twin(
        story):
    """(P2)(b) at the hook: the write is judged as its plain twin with that
    directory, the second wrapper alone before the same write shape: no cell
    holds the clause's own code; by the write-scopes row alone the exit and
    the tags equal the twin's, and by the whole registry the write walls'
    tags equal the twin's (a read wall's own word on the first option's word
    stands beside it in the cells of the measure where it stood on the base
    too)."""
    gap, _one, _r27, _r28 = _nested_rests()
    words, literal = _words()
    twin_answers = {}

    def twin_answer(twin, agent, whole):
        key = (twin, agent, whole)
        if key not in twin_answers:
            code, _out, err = _run(story.root, twin, agent_type=agent,
                                   whole=whole)
            twin_answers[key] = (code, _tags(err))
        return twin_answers[key]

    for wrapper, flag, style in _spellings():
        for word in words:
            first = _wrapped(wrapper, flag, style, word)
            for second in _second_wrappers(f"{story.root}/{literal}"):
                for rest in gap:
                    command = f"{first} {second} {rest}"
                    twin = f"{second} {rest}"
                    for agent in CALLERS:
                        for whole in (False, True):
                            code, _out, err = _run(story.root, command,
                                                   agent_type=agent,
                                                   whole=whole)
                            assert "write-scopes/unread_move" not in err, (
                                command, agent, whole, err)
                            tags_now = _tags(err)
                            twin_code, twin_set = twin_answer(
                                twin, agent, whole)
                            if whole:
                                write_wall = [t for t in tags_now
                                              if t.startswith("write-scopes")]
                                twin_write = [t for t in twin_set
                                              if t.startswith("write-scopes")]
                                assert write_wall == twin_write, (
                                    command, agent, whole, err)
                            else:
                                assert code == twin_code, (
                                    command, agent, whole, err)
                                assert tags_now == twin_set, (
                                    command, agent, whole, err)


def test_the_mark_stands_exactly_where_the_place_hangs_on_an_unread_word():
    """(P2)(c) at the reader alone: over the nested spellings of the kept
    rows (the gap, shape .1, shapes .27 and .28), with the second wrapper in
    each of the six spellings and both literal words, with the wrapper laid
    before the kept row, and with three wrappers, the mark stands exactly
    where the place hangs on a word nobody read, ``where`` is the reader's
    own resolving in every case, and the record stands over the wrapped
    segment and its interior and over no segment behind it."""
    words, literal = _words()
    gap, shape_one, behind_27, behind_28 = _nested_rests()
    place = "/proj"
    for rest in (*gap, shape_one, behind_27, behind_28):
        for wrapper, flag, style in _spellings():
            for word in words:
                first = _wrapped(wrapper, flag, style, word)
                # the second wrapper in each of the six spellings, both
                # literal words: relative leaves the mark, absolute takes it
                for wrapper2, (short2, long2) in sorted(
                        _WRAPPER_CHDIR_OPTIONS.items()):
                    for flag2, style2 in ((short2, "sep"), (long2, "eq"),
                                          (long2, "longsep")):
                        for word2, mark in ((literal, True),
                                            (f"{place}/{literal}", False)):
                            second = _wrapped(wrapper2, flag2, style2, word2)
                            nested = f"{first} {second} {rest}"
                            threaded = thread_names(parse(nested, place))
                            seg = threaded.segments[0]
                            assert getattr(
                                seg, "chdir_unread", False) is mark, nested
                            assert seg.where == _resolve(
                                word2, _resolve(word.strip('"'), place)), \
                                nested
                            assert getattr(
                                seg, "unread_move", False) is mark, nested
                            for inner in seg.inner or ():
                                assert getattr(
                                    inner, "unread_move",
                                    False) is mark, (nested, inner)
                            behind = thread_names(parse(
                                f"{nested}; echo hi > other.txt", place))
                            assert getattr(
                                behind.segments[-1], "unread_move",
                                False) is False, (nested, "behind")
                            assert getattr(
                                behind.segments[-1], "chdir_unread",
                                False) is False, (nested, "behind")
                    # the wrapper laid before the kept row: a later unread
                    # word behind a literal one, relative or absolute, hangs
                    # the place again
                    for literal_before in (literal, f"{place}/{literal}"):
                        for second in _second_wrappers(literal_before):
                            before = f"{second} {first} {rest}"
                            threaded = thread_names(parse(before, place))
                            seg = threaded.segments[0]
                            assert getattr(
                                seg, "chdir_unread", False) is True, before
                            assert seg.where == _resolve(
                                word.strip('"'),
                                _resolve(literal_before, place)), before
                            assert getattr(
                                seg, "unread_move", False) is True, before
                # three wrappers: two literals in a row behind the unread
                # word; the mark stands exactly where no literal absolute
                # directory follows the unread word
                for word2, word3, mark in ((literal, literal, True),
                                           (literal, f"{place}/{literal}",
                                            False),
                                           (f"{place}/{literal}", literal,
                                            False),
                                           (f"{place}/{literal}",
                                            f"{place}/{literal}", False)):
                    third = (f"env -C {word2} env -C {word3}")
                    nested = f"{first} {third} {rest}"
                    threaded = thread_names(parse(nested, place))
                    seg = threaded.segments[0]
                    assert getattr(
                        seg, "chdir_unread", False) is mark, nested
                    assert seg.where == _resolve(
                        word3,
                        _resolve(word2, _resolve(word.strip('"'), place))), \
                        nested
    # the relative targets of a nested row of shape .1 behind a later
    # relative directory are none: the calling shell opens its redirect
    for second in _second_wrappers(literal):
        nested = (f'env -C "$(printf .factory)" {second} '
                  "echo x >> holdout/HS-001.md")
        threaded = thread_names(parse(nested, place))
        assert relative_write_targets(threaded.segments[0]) == (), nested


def _nested_redirect_texts():
    """The kept rows of shape .1 and of shapes .27 and .28 (the redirect the
    calling shell opens, and the moves behind which it is opened) with a
    later literal relative directory: 288 texts."""
    _gap, shape_one, behind_27, behind_28 = _nested_rests()
    words, literal = _words()
    out = []
    for wrapper, flag, style in _spellings():
        for word in words:
            first = _wrapped(wrapper, flag, style, word)
            for second in _second_wrappers(literal):
                for rest in (shape_one, behind_27, behind_28):
                    out.append(f"{first} {second} {rest}")
    assert len(out) == 288
    return out


@pytest.mark.parametrize("command", _nested_redirect_texts())
def test_the_redirect_shapes_stay_judged_as_today(story, command):
    """(P2)(d): a redirect that the calling shell opens before the wrappers
    move stays judged as today: exit 0 with no word, as on ``since``."""
    for agent in CALLERS:
        for whole in (False, True):
            code, _out, err = _run(story.root, command, agent_type=agent,
                                   whole=whole)
            assert code == 0, (command, agent, whole, err)
            assert not err.strip(), (command, agent, whole, err)


# --- the levelling mark behind the second pass (co-final-product-532-r2-
# --- levelling): the cases of ORCH-2759 on the orchestrating session's own
# --- texts, word for word, but for the two adopted ways out and the text
# --- joined by a line feed, which its files give in words; each case is
# --- built from its text alone.


def _rooted(text, root):
    """A text of the orchestrating session's with ``ROOT``, its word for the
    test's own project root, joined as the first way out joins its own."""
    return text.replace("ROOT", str(root))


#: Cases 1, 2 and 3 of the orchestrating session, each with its way out and
#: whether that way out refuses the two agents as a write beyond their story
#: (case 1, as on the base) or answers exit 0 with no word (cases 2 and 3).
#: Case 1, the first edge (term 15): a name to which the same command gave a
#: literal. Case 2, the first edge: a quoted name that holds such a
#: character. Case 3, the second edge (term 16): a relative write inside a
#: substitution of the wrapped command's own words, which the calling shell
#: runs before the move.
EDGE_CASES = (
    ('D=src; env -C "$D" sh -c \'echo x > notes.txt\'',
     'D=src; env -C "$D" sh -c \'echo x > ROOT/src/notes.txt\'', True),
    ("env -C 'my$dir' sh -c 'echo x > notes.txt'",
     "env -C 'my$dir' sh -c 'echo x > ROOT/notes.txt'", False),
    ('env -C "$(printf .factory)" echo "$(echo x > notes.txt)"',
     'env -C "$(printf .factory)" echo "$(echo x > ROOT/notes.txt)"', False),
)

#: Two further cells of the first edge, the fixer's texts that the
#: orchestrating session adopted as its own, and their ways out as the fixer
#: wrote them: the file's absolute path under ROOT, and the folder written
#: out.
EDGE_ADOPTED = (
    'D=include-cfp424; env -C "$D" touch holdout/HS-001.md',
    'env -C ".factor$(printf y)" touch holdout/HS-001.md',
)
EDGE_ADOPTED_WAYS = (
    'D=include-cfp424; env -C "$D" touch ROOT/holdout/HS-001.md',
    'env -C ".factor$(printf y)" touch ROOT/holdout/HS-001.md',
    'env -C include-cfp424 touch holdout/HS-001.md',
)


def test_each_edge_refused_with_its_way_out(story):
    """ORCH-2759, the director's terms (15), (16) and (18) on user row 247:
    each edge as built, refused with the clause's own code in the six cells
    (the main session, the implementer and the test-writer, by the
    write-scopes row alone and by the whole registry), each with its way out
    answering in each cell what the base answers. The texts are the
    orchestrating session's cases 1, 2 and 3, word for word; the base answers
    each exit 0 with no word. Beside them stand two further cells of the first
    edge, the fixer's texts adopted by the orchestrating session, with their
    ways out as the fixer wrote them. No cd twin is formed or played."""
    root = story.root
    for text, way, agents_story_only in EDGE_CASES:
        way_out = _rooted(way, root)
        for agent in CALLERS:
            for whole in (False, True):
                code, _out, err = _run(root, text, agent_type=agent,
                                       whole=whole)
                assert code == 10, (text, agent, whole, err)
                assert "write-scopes/unread_move" in err, (text, agent, whole,
                                                           err)
                code, _out, err = _run(root, way_out, agent_type=agent,
                                       whole=whole)
                if agent is not None and agents_story_only:
                    assert code == 10, (way_out, agent, whole, err)
                    assert "write-scopes/story_only" in err, (
                        way_out, agent, whole, err)
                    assert "write-scopes/unread_move" not in err, (
                        way_out, agent, whole, err)
                else:
                    assert code == 0, (way_out, agent, whole, err)
                    assert not err.strip(), (way_out, agent, whole, err)
    # the adopted cells: at the reader the mark stands on the wrapped
    # segment; at the hook the six cells are refused with the clause's code
    for text in EDGE_ADOPTED:
        threaded = thread_names(parse(text, "/proj"))
        wrapped = next(s for s in threaded.segments if s.program == "touch")
        assert getattr(wrapped, "chdir_unread", False) is True, text
        assert getattr(wrapped, "unread_move", False) is True, text
        for agent in CALLERS:
            for whole in (False, True):
                code, _out, err = _run(root, text, agent_type=agent,
                                       whole=whole)
                assert code == 10, (text, agent, whole, err)
                assert "write-scopes/unread_move" in err, (text, agent, whole,
                                                           err)
    for way in EDGE_ADOPTED_WAYS:
        way_out = _rooted(way, root)
        for agent in CALLERS:
            for whole in (False, True):
                code, _out, err = _run(root, way_out, agent_type=agent,
                                       whole=whole)
                assert code == 0, (way_out, agent, whole, err)
                assert not err.strip(), (way_out, agent, whole, err)


def test_a_write_inside_the_wrapped_shells_own_string_is_refused(story):
    """ORCH-2759: a relative write inside a substitution that stands inside
    the wrapped shell's own command string, which the wrapped shell runs
    behind the move, is refused with the clause's own code in the six cells;
    the base answers it exit 0 with no word. It is not the second edge of the
    director's term (16): that is case 3 above, a substitution of the wrapped
    command's own words, which the calling shell runs before the move. The
    text is the fixer's, adopted by the orchestrating session under this
    name."""
    text = ('env -C "$(printf .factory)" '
            'sh -c \'echo $(echo x >> holdout/HS-001.md)\'')
    threaded = thread_names(parse(text, "/proj"))
    wrapped = next(s for s in threaded.segments if s.program == "sh")
    assert getattr(wrapped, "chdir_unread", False) is True, text
    assert getattr(wrapped, "unread_move", False) is True, text
    for agent in CALLERS:
        for whole in (False, True):
            code, _out, err = _run(story.root, text, agent_type=agent,
                                   whole=whole)
            assert code == 10, (text, agent, whole, err)
            assert "write-scopes/unread_move" in err, (text, agent, whole,
                                                       err)


def test_the_walks_own_record_holds_the_redirect(story):
    """ORCH-2759: where the walk's own record also stands, every target is
    read as on the base: an unread cd before a marked wrapper whose program
    writes only by its own redirect -- the wrapped segment's relative
    targets hold the redirect, and the hook refuses with the clause's own
    code, as on the base. Case 4 of the orchestrating session: the text is
    the fixer's, adopted by the orchestrating session as its own; the row
    cfp532-r8 takes the guard out and turns this test red by its
    assertion."""
    command = ('cd "$(printf .factory)" && env -C "$(printf .holdout)" '
               'echo x >> holdout/HS-001.md')
    threaded = thread_names(parse(command, str(story.root)))
    wrapped = threaded.segments[1]
    assert getattr(wrapped, "chdir_unread", False) is True, command
    assert getattr(wrapped, "unread_move", False) is True, command
    assert relative_write_targets(wrapped) == ("holdout/HS-001.md",), command
    for agent in CALLERS:
        for whole in (False, True):
            code, _out, err = _run(story.root, command, agent_type=agent,
                                   whole=whole)
            assert code == 10, (command, agent, whole, err)
            assert "write-scopes/unread_move" in err, (command, agent, whole,
                                                       err)


def test_nothing_raised_behind_the_marked_segment(story):
    """ORCH-2759: nothing of the mark's record is raised behind the marked
    segment: a marked segment with an interior followed by ``&&`` and a
    relative write leaves the segment behind it unwritten by the mark, and
    the hook refuses the marked write alone. The sixth text of case 5 of the
    orchestrating session: the fixer's, adopted by the orchestrating session
    as its own (the base answers it exit 0 with no word); the row cfp532-r9
    turns this test red by its assertion."""
    command = ('env -C "$(printf .factory)" sh -c '
               '\'echo x >> holdout/HS-001.md\' && echo hi > other.txt')
    threaded = thread_names(parse(command, str(story.root)))
    assert getattr(threaded.segments[0], "unread_move", False) is True, command
    assert getattr(threaded.segments[1], "unread_move", False) is False, \
        command
    for agent in CALLERS:
        for whole in (False, True):
            code, _out, err = _run(story.root, command, agent_type=agent,
                                   whole=whole)
            assert code == 10, (command, agent, whole, err)
            assert "write-scopes/unread_move" in err, (command, agent, whole,
                                                       err)
            assert "holdout/HS-001.md" in err, (command, agent, whole, err)
            assert "other.txt" not in err, (command, agent, whole, err)


def test_a_chroot_option_carries_no_mark():
    """ORCH-2759, case 6 (a), at the reader alone (no hook is asked): sudo's
    chroot option is no directory option of the reader's own table: at an
    unread word it sets no mark. The text is the orchestrating session's own
    (the fixer's, adopted); the row cfp532-r10 turns this test red by its
    assertion."""
    threaded = thread_names(parse(
        'sudo -R "$(printf .factory)" touch holdout/HS-001.md', "/proj"))
    assert getattr(threaded.segments[0], "chdir_unread", False) is False


#: Case 5 of the orchestrating session: the wrapper at the kept name word
#: with the program true, then the control's write behind each joiner (the
#: last text two lines of one command).
JOINER_TEXTS = (
    'env -C "$D" true; echo x > notes.txt',
    'env -C "$D" true || echo x > notes.txt',
    'env -C "$D" true && echo x > notes.txt',
    'env -C "$D" true | tee notes.txt',
    'env -C "$D" true\necho x > notes.txt',
)


def test_nothing_is_raised_behind_the_segment_across_every_joiner(story):
    """ORCH-2759, case 5: nothing of the mark's record is raised behind the
    wrapped segment, across every joiner. At the hook each of the
    orchestrating session's five texts answers exit 0 with no word in the six
    cells, as on the base; at the write reader no segment behind the wrapped
    one carries an unread move."""
    for text in JOINER_TEXTS:
        threaded = thread_names(parse(text, str(story.root)))
        assert len(threaded.segments) > 1, text
        for behind in threaded.segments[1:]:
            assert getattr(behind, "unread_move", False) is False, (text,
                                                                    behind)
        for agent in CALLERS:
            for whole in (False, True):
                code, _out, err = _run(story.root, text, agent_type=agent,
                                       whole=whole)
                assert code == 0, (text, agent, whole, err)
                assert not err.strip(), (text, agent, whole, err)


#: Case 6 (b) of the orchestrating session, the lead's point (W2): the kept
#: form v4's wrapper and option, then a wrapper with a chroot option at ROOT,
#: a literal word that begins with a slash, in three spellings.
LATER_CHROOT_TEXTS = (
    'env -C "$D" sudo -R ROOT touch holdout/HS-001.md',
    'env -C "$D" sudo --chroot ROOT touch holdout/HS-001.md',
    'env -C "$D" sudo --chroot=ROOT touch holdout/HS-001.md',
)


def test_a_later_chroot_option_neither_sets_the_mark_nor_takes_it_away(
        story):
    """ORCH-2759, case 6 (b), at the reader alone (no hook is asked): a later
    chroot option is no directory option of the reader's own table, and at a
    literal word that begins with a slash it takes the mark away no more than
    it sets it: the one segment, the program touch, keeps the mark and the
    record (read by getattr with a default). Red by its assertion on the first
    pass's mark, whose plain assignment set the mark back at the chroot's
    pair; the row cfp532-r11 makes the take-away part's test of the table
    true and turns this test red by its assertion."""
    for text in LATER_CHROOT_TEXTS:
        rooted = _rooted(text, story.root)
        threaded = thread_names(parse(rooted, str(story.root)))
        assert len(threaded.segments) == 1, rooted
        seg = threaded.segments[0]
        assert seg.program == "touch", rooted
        assert getattr(seg, "chdir_unread", False) is True, rooted
        assert getattr(seg, "unread_move", False) is True, rooted


#: Case 7 of the orchestrating session (co-final-product-532-r2-C1-1 (1)): a
#: directory option whose word begins with a slash and holds a part the
#: reader cannot read, alone (S1) and behind a first wrapper's unread word
#: (S2); their ways out; and at the reader the same two wrappers with the
#: program touch.
SLASH_TEXTS = (
    'env -C "/$D" sh -c \'echo x > notes.txt\'',
    'env -C "$D" env -C "/$E" sh -c \'echo x > notes.txt\'',
)
SLASH_WAYS = (
    'env -C "/$D" sh -c \'echo x > ROOT/notes.txt\'',
    'env -C "$D" env -C "/$E" sh -c \'echo x > ROOT/notes.txt\'',
)
SLASH_READER_TEXTS = (
    'env -C "/$D" touch notes.txt',
    'env -C "$D" env -C "/$E" touch notes.txt',
)


def test_an_unread_word_that_begins_with_a_slash_never_takes_the_mark_away(
        story):
    """co-final-product-532-r2-C1-1 (1), case 7: the statement takes the mark
    away only at a literal word that begins with a slash; a word that begins
    with a slash and holds a part the reader cannot read sets the mark and
    never takes it away. At the reader the one segment carries the mark. At
    the hook the implementer and the test-writer are refused with the
    clause's own code, by the row alone and by the whole registry; the main
    session answers as on the base, refused as a write outside the project
    and by no other rule's tag; each way out answers exit 0 with no word in
    the six cells, as on the base. The row cfp532-r12 drops the test of the
    word's marks from the take-away part of the statement and turns this test
    red by its assertion."""
    for text in SLASH_READER_TEXTS:
        threaded = thread_names(parse(text, str(story.root)))
        assert len(threaded.segments) == 1, text
        assert getattr(threaded.segments[0], "chdir_unread",
                       False) is True, text
    for text in SLASH_TEXTS:
        for agent in CALLERS:
            for whole in (False, True):
                code, _out, err = _run(story.root, text, agent_type=agent,
                                       whole=whole)
                assert code == 10, (text, agent, whole, err)
                if agent is None:
                    assert _tags(err) == ["write-scopes/outside_project"], (
                        text, agent, whole, err)
                else:
                    assert "write-scopes/unread_move" in err, (
                        text, agent, whole, err)
    for way in SLASH_WAYS:
        way_out = _rooted(way, story.root)
        for agent in CALLERS:
            for whole in (False, True):
                code, _out, err = _run(story.root, way_out, agent_type=agent,
                                       whole=whole)
                assert code == 0, (way_out, agent, whole, err)
                assert not err.strip(), (way_out, agent, whole, err)
