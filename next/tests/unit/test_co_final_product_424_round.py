"""The round co-final-product-424: the clause of user row 126 (ORCH-2030) —
a relative write behind a move the reader cannot read from the command's own
text is refused for every caller, the sentence naming the two ways that work
(the file's absolute path, or a literal move), each judged as the rule always
judged it. The write words are the write reader's own, marked relative by one
more reading at a place that cannot exist; the record of an unread move is
kept by the walk on every segment the reader walks, ends with its subshell,
and — while every segment between the move and the judged one is joined by
``&&`` — at a later move by a literal absolute directory only where its own
joiner is none, ``;``, a newline or ``&&`` and every reading of its word is
an existing absolute directory; stands again behind ``cd -``, ``popd`` and
a bare ``cd``; reads a CDPATH the command sets — a prefix on the move, a
plain or prefix assignment of an earlier segment, and a word of ``export``,
``declare``, ``typeset``, ``readonly`` or ``local`` that holds ``=`` — and
reads a ``for`` header's literal words beside the readings the threading
gives the name, never in their place, the value the body assigns that the
reader cannot read one unread reading among them."""

from __future__ import annotations

import pytest

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.hooks import registry
from vsdd.hooks.shell import parse
from vsdd.hooks.writes import relative_write_targets, thread_names

ROW = next(entry for entry in registry.RULES if entry.id == "write-scopes")

#: A move to a directory the command's text does not name, one kind a form:
#: a substitution, a backtick, a name the command gave no literal value, a
#: tilde spelling, a glob, a brace, an arithmetic word, a default expansion,
#: and a CDPATH the command itself sets.
UNREAD_MOVES = (
    'cd "$(printf .factory)"',       # a substitution
    "cd `printf .factory`",          # a backtick
    'cd "$NOWHERE"',                 # a name the command gave no literal value
    "cd ~/nowhere-cfp424",           # a tilde spelling
    "cd */",                         # a glob
    "cd .facto{ry,}",                # a brace
    "cd $((1+1))",                   # an arithmetic word
    'cd "${TMPDIR:-/nowhere-cfp424}"',                       # a default expansion
    "CDPATH=/usr cd include-cfp424",  # a CDPATH the command itself sets
)

#: The refused forms: a relative write behind each kind of unread move, and
#: the write shapes the reader takes as targets beside the redirect.
REFUSED_FORMS = tuple(
    f"{move} && echo x >> holdout/HS-001.md" for move in UNREAD_MOVES
) + (
    'cd "$(printf .factory)" && touch holdout/HS-001.md',
    'cd "$(printf .factory)" && rm holdout/HS-001.md',
    'cd "$(printf .factory)" && cp /etc/hostname holdout/HS-001.md',
    'cd "$(printf .factory)" && mv holdout/HS-001.md /tmp/cfp424-moved.md',
    'cd "$(printf .factory)" && mv -t /tmp holdout/HS-001.md',
    'cd "$(printf .factory)" && sed -i s/a/b/ holdout/HS-001.md',
    'cd "$(printf .factory)" && tee holdout/HS-001.md </dev/null',
    'cd "$(printf .factory)" && truncate -s 0 holdout/HS-001.md',
    'cd "$(printf .factory)" && dd if=/dev/null of=holdout/HS-001.md',
    'cd "$(printf .factory)" && install -m 644 /etc/hostname holdout/HS-001.md',
    'cd "$(printf .factory)" && ln -sf /etc/hostname holdout/HS-001.md',
    'cd "$(printf .factory)" && tar -cf holdout/cfp424.tar /etc/hostname',
    'cd "$(printf .factory)" && tar -xf /tmp/cfp424.tar -C holdout',
    'cd "$(printf .factory)" && xargs rm holdout/HS-001.md </dev/null',
    'cd "$(printf .factory)" && git rm -q holdout/HS-001.md',
    # the record of an unread move is read on every inner segment the reader
    # walks: a subshell, and the text of a shell's -c
    'cd "$(printf .factory)" && (echo x >> holdout/HS-001.md)',
    'cd "$(printf .factory)" && (echo done) && echo x >> holdout/HS-001.md',
    'sh -c \'cd "$(printf .factory)" && echo x >> holdout/HS-001.md\'',
    # the record stands again behind ``cd -`` and at a move that fails
    'cd "$(printf .factory)"; cd /nonexistent-cfp424; echo x >> holdout/HS-001.md',
    'cd "$(printf .factory)" && cd /tmp && cd - >/dev/null && echo x >> holdout/HS-001.md',
    'pushd "$(printf .factory)" >/dev/null && pushd /tmp >/dev/null && '
    "popd >/dev/null && echo x >> holdout/HS-001.md",
)

#: The forms that answer as the base: the reads of ordinary use behind an
#: unread move — an fd duplication, a read redirection, a here-document, a
#: here-string, a diagnostic pipe, an absolute write — and the writes behind
#: a move the reader reads (a literal move, and the record ended).
READ_FORMS = (
    'cd "$(git rev-parse --show-toplevel)" && ls 2>&1',
    'cd "$(git rev-parse --show-toplevel)" && wc -l < README.md',
    "cd \"$(git rev-parse --show-toplevel)\" && cat <<EOF\nhello\nEOF",
    'cd "$(git rev-parse --show-toplevel)" && cat <<< hi',
    'cd "$(git rev-parse --show-toplevel)" && make test 2>&1 | tail -5',
    'cd "$(git rev-parse --show-toplevel)" && git diff > /tmp/cfp424-d.patch',
    'cd "$(git rev-parse --show-toplevel)" && git status',
    # the record ends at a later move by a literal absolute directory
    'cd "$(printf nowhere)"; cd /tmp && echo x > notes.txt',
    # the record ends with its subshell
    '(cd "$NOWHERE" && echo done) && echo x > notes.txt',
    # a move by a literal directory places the write: no record
    "cd src && echo x > notes.txt",
    # no move at all
    "echo x > notes.txt",
)


def _run(root, command, agent_type=None, cwd=None, whole=False):
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(cwd or root)
    if agent_type:
        payload["agent_type"] = agent_type
        payload["agent_id"] = "cfp424-round"
    else:
        payload.pop("agent_type", None)
        payload.pop("agent_id", None)
    payload["tool_input"] = {"command": command}
    return helpers.run_hook(payload, "gate",
                            entries=None if whole else (ROW,),
                            env=base_env(root))


@pytest.fixture(scope="module")
def story(tmp_path_factory):
    p = rule_projects.story_project(tmp_path_factory.mktemp("cfp424"))
    rule_projects.red(p)
    return p


#: The five typed callers beside the main session, both ways of asking.
WALLED_CALLERS = (
    "vsdd-factory:devops",
    "vsdd-factory:code-reviewer",
    "vsdd-factory:adversary",
    "vsdd-factory:implementer",
    "vsdd-factory:test-writer",
)

#: The rule (3) of the rider (ORCH-2030): a later move by a literal absolute
#: directory ends the record only where that move surely ran — joined by
#: ``&&`` to the judged segment. Each form's write lands beside the unread
#: move, for the later move may not have run or may not stop the write.
MAY_NOT_HAVE_RUN = (
    'cd "$(printf .factory)" || cd /tmp; echo x >> holdout/HS-001.md',
    'cd "$(printf .factory)"; [ -d /nope-cfp424 ] && cd /tmp; echo x >> holdout/HS-001.md',
    'cd "$(printf .factory)" && if false; then cd /tmp; fi; echo x >> holdout/HS-001.md',
    'cd "$(printf .factory)" && false && cd /tmp; echo x >> holdout/HS-001.md',
    'cd "$(printf .factory)"; cd /tmp; echo x >> holdout/HS-001.md',
)

#: The CDPATH kind of an unread move (ORCH-2030, ruled (N4)) in the forms
#: the clause reads: a plain assignment of an earlier segment, and a word
#: of ``export``, ``declare``, ``typeset``, ``readonly`` or ``local`` that
#: holds ``=``.
CDPATH_FORMS = (
    "CDPATH=.factory; cd holdout && echo x > HS-001.md",
    "export CDPATH=.factory; cd holdout && echo x >> HS-001.md",
)

#: A ``for`` loop's variable whose header names literal words is one
#: reading a word (co-final-product-424-C1-1): the record stands for no
#: place the command's own text does not give.
LOOP_PLACED = (
    'for d in src tests; do (cd "$d" && make > build.log 2>&1); done',
    'for d in src; do cd "$d" && echo x >> lib.rs; cd ..; done',
    'for d in src; do (cd "$d" && echo x >> lib.rs); done',
    'for d in src tests; do (cd $d && touch .keep); done',
)

#: A header word the reader cannot read whole, and a header without its
#: ``in`` list, keep the record raised.
LOOP_UNREAD = (
    'for d in */; do (cd "$d" && touch .keep); done',
    'for d in $(ls); do (cd "$d" && touch .keep); done',
    'while read d; do (cd "$d" && touch .keep); done < dirs.txt',
)


@pytest.mark.parametrize("command", REFUSED_FORMS)
def test_a_relative_write_behind_an_unread_move_is_refused(story, command):
    """Refused for every caller, the main session's included: the tag names
    the clause, and no other check's word is spoken first."""
    for agent in (None, "vsdd-factory:implementer", "vsdd-factory:test-writer"):
        code, _out, err = _run(story.root, command, agent_type=agent,
                               cwd=story.root)
        assert code == 10, (command, agent, err)
        assert "write-scopes/unread_move" in err, (command, agent, err)


@pytest.mark.parametrize("command", READ_FORMS)
def test_the_reads_and_the_placed_writes_answer_as_the_base(story, command):
    """Every read of ordinary use behind an unread move, and every write
    behind a move the reader reads, answers as the base answers it."""
    for command_form in (command,):
        code, _out, err = _run(story.root, command_form, cwd=story.root)
        assert code == 0, (command_form, err)


def test_the_two_ways_out_judged_as_today(story):
    """Term (1) of the answer on row 126: each of the two ways the refusal
    names — the file's absolute path, and a literal move — is judged as the
    rule always judged it, and no line the product prints names a step the
    product then refuses."""
    from vsdd.rules.write_scopes import _BLOCK_TEXT

    _reason, fix = _BLOCK_TEXT["unread_move"](p="holdout/HS-001.md")
    lowered = fix.lower()
    assert "absolute" in lowered or "path" in lowered, fix
    assert "literal" in lowered, fix
    # the file's path: the same command, the write by its absolute spelling
    code, _out, err = _run(
        story.root,
        f'cd "$(printf .factory)" && echo x >> {story.root}/holdout/HS-001.md',
        cwd=story.root,
    )
    assert code == 0, err
    # a literal move: the move the reader places
    code, _out, err = _run(
        story.root, "cd src && echo x > cfp424-fresh.rs", cwd=story.root)
    assert code == 0, err


def test_the_walk_records_the_unread_move():
    """The record rides the threaded segments: raised behind the unread
    move, absent before it, ended at a literal absolute move, standing
    again behind ``cd -``, ending with its subshell, and carried into what
    the segment runs inside itself."""
    threaded = thread_names(parse(
        'cd "$(printf .factory)" && echo hi > out.txt', "/proj"))
    assert [seg.unread_move for seg in threaded.segments] == [False, True]

    threaded = thread_names(parse(
        'cd "$(printf .factory)" && cd /tmp && echo hi > out.txt', "/proj"))
    assert [seg.unread_move for seg in threaded.segments] == [False, True, False]

    threaded = thread_names(parse(
        'cd "$(printf .factory)" && cd - && echo hi > out.txt', "/proj"))
    assert [seg.unread_move for seg in threaded.segments] == [False, True, True]

    threaded = thread_names(parse(
        "cd /tmp && echo hi > out.txt", "/proj"))
    assert [seg.unread_move for seg in threaded.segments] == [False, False]

    # a move by a literal directory the command itself failed to name: the
    # record stands (the move fails, the shell keeps the unread place).
    # Beside them, the second readings (ORCH-1096, co-final-product-541):
    # the second cd and the echo join the moves by no double ampersand,
    # and are read once more at the folder before each move
    threaded = thread_names(parse(
        'cd "$(printf .factory)"; cd /nonexistent-cfp424; echo hi > out.txt',
        "/proj"))
    assert [(seg.program, seg.where, seg.unread_move)
            for seg in threaded.segments] == [
        ("cd", "/proj", False), ("cd", "", True), ("cd", "/proj", True),
        ("echo", "", True), ("echo", "/proj", True), ("echo", "", True)]


def test_the_record_ends_with_its_subshell():
    """A record raised inside what a segment runs inside itself does not
    stand behind the segments that follow it."""
    threaded = thread_names(parse(
        '(cd "$NOWHERE" && echo hi > out.txt) && echo hi > other.txt', "/proj"))
    top, after = threaded.segments
    assert after.unread_move is False
    assert top.inner[1].unread_move is True


def test_relative_write_targets_mark_the_relative_ones():
    """The reader's own reading, asked once more at a place that cannot
    exist: the targets beneath the sentinel are the relative ones."""
    threaded = thread_names(parse(
        'cd "$(printf .factory)" && echo hi > out.txt && echo hi > /tmp/x',
        "/proj"))
    assert relative_write_targets(threaded.segments[1]) == ("out.txt",)
    assert relative_write_targets(threaded.segments[0]) == ()
    # the segment's own place keeps the ordinary reading
    threaded = thread_names(parse("echo hi > /tmp/y", "/proj"))
    assert relative_write_targets(threaded.segments[0]) == ()


@pytest.mark.parametrize("command", (*MAY_NOT_HAVE_RUN, *CDPATH_FORMS))
def test_the_record_stands_behind_a_move_that_may_not_have_run(story, command):
    """Rule (3) of the rider and the CDPATH kind set anywhere: a later move
    by a literal absolute directory ends the record only where an unbroken
    ``&&`` chain joins it to the judged segment, and a CDPATH the command
    sets — earlier segment or prefix — is a move the reader cannot read.
    Refused for the main session and the typed callers, through the rule
    alone and the whole registry, at the root and in the worktree."""
    for cwd in (story.root, story.worktree):
        for agent in (None, *WALLED_CALLERS):
            for whole in (False, True):
                code, _out, err = _run(story.root, command, agent_type=agent,
                                       cwd=cwd, whole=whole)
                assert code == 10, (command, cwd, agent, whole, err)
                assert "write-scopes/unread_move" in err, (
                    command, cwd, agent, whole, err)


@pytest.mark.parametrize("command", LOOP_PLACED)
def test_a_for_loops_literal_words_are_readings_of_the_move(story, command):
    """A ``for`` loop's variable whose header names literal words is one
    reading a word (co-final-product-424-C1-1): the record stands for no
    place the command's own text gives, so the clause is silent for every
    caller, both ways of asking, at the root and in the worktree, and the
    main session answers as the base answers it. The writes are judged at
    each literal place the header names — a typed caller's ordered checks
    answer there exactly as they answer the form's literal twin
    (``cd src && ...``), which is the judgment the walls always gave that
    write."""
    for cwd in (story.root, story.worktree):
        for agent in (None, *WALLED_CALLERS):
            for whole in (False, True):
                code, _out, err = _run(story.root, command, agent_type=agent,
                                       cwd=cwd, whole=whole)
                assert "write-scopes/unread_move" not in err, (
                    command, cwd, agent, whole, err)
                if agent is None and not whole:
                    assert code == 0, (command, cwd, agent, whole, err)


@pytest.mark.parametrize("command", LOOP_UNREAD)
def test_a_for_loop_the_reader_cannot_read_stays_refused(story, command):
    """A header word the reader cannot read whole — a glob, a substitution —
    and a header without its ``in`` list, keep the record raised."""
    for agent in (None, *WALLED_CALLERS):
        for whole in (False, True):
            code, _out, err = _run(story.root, command, agent_type=agent,
                                   cwd=story.root, whole=whole)
            assert code == 10, (command, agent, whole, err)
            assert "write-scopes/unread_move" in err, (command, agent, whole,
                                                       err)


def test_the_record_stands_at_a_joiner_that_may_not_run():
    """The walk's own record: a literal absolute move joined by anything
    else than ``&&`` ends the record for no segment behind it."""
    threaded = thread_names(parse(
        'cd "$(printf .factory)" && cd /tmp; echo hi > out.txt', "/proj"))
    # the second readings beside them (ORCH-1096, co-final-product-541):
    # the echo is proved behind neither move, and is read at each folder
    # the moves came from
    flags = [seg.unread_move for seg in threaded.segments]
    assert flags[:3] == [False, True, True]
    assert flags[3:] == [True, True]
    assert [(seg.program, seg.where) for seg in threaded.segments[3:]] == [
        ("echo", "/proj"), ("echo", "")]


def test_a_cdpath_the_command_sets_anywhere_raises_the_record():
    """The CDPATH kind is read where the command sets it, an earlier
    segment's plain assignment and its ``export`` among the forms; the
    record a segment raises stands behind the segment that follows it."""
    threaded = thread_names(parse(
        "export CDPATH=.factory; cd holdout && echo hi > out.txt", "/proj"))
    assert [seg.unread_move for seg in threaded.segments] == [False, False,
                                                               True]
    threaded = thread_names(parse(
        "CDPATH=.factory cd holdout && echo hi > out.txt", "/proj"))
    assert [seg.unread_move for seg in threaded.segments] == [False, True]


def test_a_for_loops_words_are_readings_of_the_move():
    """The loop's variable read from its header: the record stands for no
    place the header's words give, at the segments inside the body and
    inside what the body runs; a header without its ``in`` list raises it."""
    threaded = thread_names(parse(
        'for d in src; do cd "$d" && echo hi > out.txt; done', "/proj"))
    # the list's end is read once more at the folder before the move
    # (ORCH-1096, co-final-product-541): the done group joins the body by
    # no double ampersand
    flags = [seg.unread_move for seg in threaded.segments]
    assert flags[:4] == [False, False, False, False]
    assert flags[4:] == [False]
    assert [(seg.program, seg.where) for seg in threaded.segments[4:]] == [
        ("", "/proj")]
    threaded = thread_names(parse(
        'for d in src; do (cd "$d" && echo hi > out.txt); done', "/proj"))
    assert [seg.unread_move for seg in threaded.segments] == [False, False,
                                                              False, False]
    assert [seg.unread_move for seg in threaded.segments[2].inner] == [
        False, False]
    # an existing absolute literal of the header ends the record under the
    # same && rule
    threaded = thread_names(parse(
        'for d in /tmp; do (cd "$d" && echo hi > out.txt); done', "/proj"))
    assert [seg.unread_move for seg in threaded.segments[2].inner] == [
        False, False]
    # a header without its 'in' list raises the record
    threaded = thread_names(parse(
        'for f; do (cd "$f" && echo hi > out.txt); done', "/proj"))
    assert [seg.unread_move for seg in threaded.segments[2].inner] == [
        False, True]


#: The forbidden cell of the first round's last mark
#: (co-final-product-424-C2-1, ruled): a literal the loop's body assigns is
#: one reading the threading gives the name, beside the header's words and
#: never under them, so the write is judged where it lands, as the base
#: judged it — the state directory the body's literal names.
BODY_ASSIGNED = (
    "for d in src; do d=.factory; cd \"$d\" && echo x >> holdout/HS-001.md; done",
    "for d in src; do d=.factory; (cd \"$d\" && echo x >> holdout/HS-001.md); done",
    "for d in src; do :; done; d=.factory; cd \"$d\" && echo x >> holdout/HS-001.md",
    "d=.factory; cd \"$d\" && echo x >> holdout/HS-001.md",
)


@pytest.mark.parametrize("command", BODY_ASSIGNED)
def test_a_literal_the_loop_body_assigns_keeps_the_base_answer(story, command):
    """co-final-product-424-C2-1, the forbidden cell: the write is judged at
    the place the body's own literal gives, as on the base — the main
    session at the project root answers the state directory's wall for every
    caller, and no cell is refused by the clause; at a story worktree the
    base answers the write unwalled, and the clause stays silent there."""
    for agent in (None, *WALLED_CALLERS):
        for whole in (False, True):
            code, _out, err = _run(story.root, command, agent_type=agent,
                                   cwd=story.root, whole=whole)
            assert code == 10, (command, agent, whole, err)
            assert "write-scopes/shell_state_write" in err, (
                command, agent, whole, err)
            assert "write-scopes/unread_move" not in err, (
                command, agent, whole, err)
    for agent in (None, *WALLED_CALLERS):
        for whole in (False, True):
            code, _out, err = _run(story.root, command, agent_type=agent,
                                   cwd=story.worktree, whole=whole)
            assert "write-scopes/unread_move" not in err, (
                command, agent, whole, err)
            if agent is None and not whole:
                assert code == 0, (command, agent, whole, err)


def test_a_loop_body_assignment_reads_beside_the_headers_words():
    """co-final-product-424-C2-1, the record's own readings: the threading's
    reading of the name the body assigned stands beside the header's words,
    and the record of an unread move is not raised where every reading is a
    literal."""
    threaded = thread_names(parse(
        'for d in src; do d=.factory; cd "$d" && echo hi > out.txt; done',
        "/proj"))
    assert threaded.segments[2].names == (("d", ".factory"),)
    # the list's end is read once more at the folder before the move
    # (ORCH-1096, co-final-product-541)
    flags = [seg.unread_move for seg in threaded.segments]
    assert flags[:5] == [False, False, False, False, False]
    assert flags[5:] == [False]
    assert [(seg.program, seg.where) for seg in threaded.segments[5:]] == [
        ("", "/proj")]


#: A later literal absolute move one reading does not settle (ORCH-2030,
#: ruled): a move behind ``||``, a loop whose readings mix a relative word
#: with an absolute one, and a name two assignments give unequal readings.
UNSURE_ENDS = (
    'cd "$(printf .factory)" || cd /tmp && echo x >> holdout/HS-001.md',
    'cd "$(printf .factory)" && true || cd /tmp && echo x >> holdout/HS-001.md',
    "cd \"$(printf .factory)\" && for d in holdout /tmp; do cd \"$d\" && "
    "echo x >> HS-001.md; done",
    "D=/tmp; [ -n \"$X\" ] && D=holdout; cd \"$(printf .factory)\" && cd \"$D\" "
    "&& echo x >> HS-001.md",
)


@pytest.mark.parametrize("command", UNSURE_ENDS)
def test_a_move_one_reading_does_not_settle_ends_no_record(story, command):
    """ORCH-2030, the remainder, ruled: a later literal move ends the record
    only where its own joiner is none, ``;``, a newline or ``&&``, every
    segment between it and the judged one is joined by ``&&``, and EVERY
    reading of its word is an absolute directory that exists. Refused by the
    clause for every caller, both ways of asking, at both places."""
    for cwd in (story.root, story.worktree):
        for agent in (None, *WALLED_CALLERS):
            for whole in (False, True):
                code, _out, err = _run(story.root, command, agent_type=agent,
                                       cwd=cwd, whole=whole)
                assert code == 10, (command, cwd, agent, whole, err)
                assert "write-scopes/unread_move" in err, (
                    command, cwd, agent, whole, err)


#: The joiners between the move and the judged write that bring the record
#: the unread move left back (ORCH-2030, ruled): the restore is the walk's
#: own at any joiner but ``&&``.
JOINED_ANYTHING_ELSE = (
    'cd "$(printf .factory)" && cd /tmp || echo x >> holdout/HS-001.md',
    'cd "$(printf .factory)" && cd /tmp && ls | tee out.txt',
    'cd "$(printf .factory)" && cd /tmp & echo x >> holdout/HS-001.md',
)


@pytest.mark.parametrize("command", JOINED_ANYTHING_ELSE)
def test_the_record_returns_behind_any_other_joiner(story, command):
    """The forms stay refused: a write joined to the literal move by ``||``,
    ``|`` or ``&`` stands behind the record the unread move left, in every
    cell, the ``;``-restore of the breaks table held by them."""
    for cwd in (story.root, story.worktree):
        for agent in (None, *WALLED_CALLERS):
            for whole in (False, True):
                code, _out, err = _run(story.root, command, agent_type=agent,
                                       cwd=cwd, whole=whole)
                assert code == 10, (command, cwd, agent, whole, err)
                assert "write-scopes/unread_move" in err, (
                    command, cwd, agent, whole, err)


#: A loop of another kind inside the body (co-final-product-424-C1-1, the
#: remainder, ruled): each ``done`` closes its own loop, and the outer
#: loop's name keeps its readings behind it.
NESTED_LOOPS = (
    'for d in src; do while false; do :; done; (cd "$d" && touch .keep); done',
    'for d in src; do until true; do :; done; (cd "$d" && touch .keep); done',
    'for d in src; do for ((i=0; i<1; i++)); do :; done; '
    '(cd "$d" && touch .keep); done',
    'for d in src; do while read -r f; do echo "$f"; done < list.txt; '
    '(cd "$d" && make > build.log 2>&1); done',
)


@pytest.mark.parametrize("command", NESTED_LOOPS)
def test_each_done_closes_its_own_loop(story, command):
    """co-final-product-424-C1-1, the remainder: the walk pushes one entry
    for every loop opener the level counts as a loop — while, until,
    select, an arithmetic for and a for header, a loop that binds no name
    an empty one — and the forms answer as the base for every caller."""
    for cwd in (story.root, story.worktree):
        for agent in (None, *WALLED_CALLERS):
            for whole in (False, True):
                code, _out, err = _run(story.root, command, agent_type=agent,
                                       cwd=cwd, whole=whole)
                assert "write-scopes/unread_move" not in err, (
                    command, cwd, agent, whole, err)
                if agent is None and not whole:
                    assert code == 0, (command, cwd, agent, whole, err)


def test_each_done_pops_its_own_loop():
    """The walk's loop stack survives a nested while, until and arithmetic
    for: the outer loop's name still reads its header's words inside the
    body, where the broken pop read no name at all."""
    threaded = thread_names(parse(
        'for d in src; do while false; do :; done; '
        '(cd "$d" && touch .keep); done', "/proj"))
    assert [seg.unread_move for seg in threaded.segments[4].inner] == [
        False, False]
    threaded = thread_names(parse(
        'for d in src; do for ((i=0; i<1; i++)); do :; done; '
        '(cd "$d" && touch .keep); done', "/proj"))
    assert [seg.unread_move for seg in threaded.segments[4].inner] == [
        False, False]


def test_an_export_word_counts_only_where_it_holds_equals():
    """co-final-product-424-C2-2, the record's own readings: ``export
    CDPATH`` with no value assigns nothing, so the move the command names
    raises no record."""
    threaded = thread_names(parse(
        "export CDPATH; cd src && make > build.log", "/proj"))
    assert [seg.unread_move for seg in threaded.segments] == [False, False,
                                                              False]


@pytest.mark.parametrize("command", ("export CDPATH; cd src && make > build.log",))
def test_an_export_without_a_value_answers_as_the_base(story, command):
    """co-final-product-424-C2-2: the write rule answers the form as the
    base answers it — no cell refused by the clause; the main session and,
    in a story worktree, the implementer and the test-writer pass unwalled,
    the other typed callers as their walls judge the literal twin. A CDPATH
    that is given a value stays a move the reader cannot read."""
    for cwd in (story.root, story.worktree):
        for agent in (None, *WALLED_CALLERS):
            for whole in (False, True):
                code, _out, err = _run(story.root, command, agent_type=agent,
                                       cwd=cwd, whole=whole)
                assert "write-scopes/unread_move" not in err, (
                    command, cwd, agent, whole, err)
                if agent is None:
                    assert code == 0, (command, cwd, agent, whole, err)
                if agent in ("vsdd-factory:implementer",
                             "vsdd-factory:test-writer") \
                        and cwd == story.worktree and not whole:
                    assert code == 0, (command, cwd, agent, whole, err)


#: A value the body gives the name that the reader cannot read
#: (co-final-product-424-C2-1, ruled (N2)): one unread reading beside the
#: header's words.
BODY_UNREAD = (
    'for d in src; do d="$(printf holdout)"; '
    'cd "$d" && echo x >> holdout/HS-001.md; done',
)


@pytest.mark.parametrize("command", BODY_UNREAD)
def test_a_body_given_value_the_reader_cannot_read_is_refused(story, command):
    """co-final-product-424-C2-1, ruled (N2): a value the body gives the
    name that the reader cannot read raises the record, and the relative
    write behind it is refused for every caller, both ways of asking."""
    for agent in (None, *WALLED_CALLERS):
        for whole in (False, True):
            code, _out, err = _run(story.root, command, agent_type=agent,
                                   cwd=story.root, whole=whole)
            assert code == 10, (command, agent, whole, err)
            assert "write-scopes/unread_move" in err, (command, agent, whole,
                                                       err)


#: A loop the ``function NAME {`` header of the check's own form folds
#: (co-final-product-424-C1-1, ruled (T3)): its ``done`` closes it, and the
#: outer loop's name keeps its readings behind the closure.
FUNCTION_FOLDED = (
    'for d in src; do function f { while false; do :; done; }; '
    '(cd "$d" && touch .keep); done',
)


@pytest.mark.parametrize("command", FUNCTION_FOLDED)
def test_a_function_headers_folded_loop_answers_as_the_base(story, command):
    """co-final-product-424-C1-1, the function header, at the hook: the
    folded loop's ``done`` closes its own entry, the form meets no
    unread_move for any caller, and the main session answers as the base
    answers it."""
    for cwd in (story.root, story.worktree):
        for agent in (None, *WALLED_CALLERS):
            for whole in (False, True):
                code, _out, err = _run(story.root, command, agent_type=agent,
                                       cwd=cwd, whole=whole)
                assert "write-scopes/unread_move" not in err, (
                    command, cwd, agent, whole, err)
                if agent is None and not whole:
                    assert code == 0, (command, cwd, agent, whole, err)


def test_a_threadings_reading_stands_beside_a_headers_words():
    """co-final-product-424-C2-1, behind an unread move: a later move whose
    readings are the body's relative literal beside the header's existing
    absolute word keeps the record. The answer does not turn on the beside
    rule alone: with the threading's readings dropped and the header's
    words alone, the body rule raises the record for this form all the same
    (the body assigned the name and no literal of it is read). The beside
    rule itself is held by
    ``test_a_loop_body_assignment_reads_beside_the_headers_words`` and by
    the X1 and X2 cells of
    ``test_a_literal_the_loop_body_assigns_keeps_the_base_answer``."""
    threaded = thread_names(parse(
        'cd "$(printf .factory)" && for d in /tmp; do d=holdout; '
        'cd "$d" && echo hi > out.txt; done', "/proj"))
    assert threaded.segments[4].unread_move is True


def test_a_value_the_body_gives_that_the_reader_cannot_read_raises():
    """co-final-product-424-C2-1, the record's own readings: the value the
    body assigns the name is one unread reading beside the header's words,
    and the record is raised at the move and stands behind the write."""
    threaded = thread_names(parse(
        'for d in src; do d="$(printf holdout)"; '
        'cd "$d" && echo x >> holdout/HS-001.md; done', "/proj"))
    # the list's end is read once more at the folder before the move
    # (ORCH-1096, co-final-product-541), the record standing behind it
    flags = [seg.unread_move for seg in threaded.segments]
    assert flags[:5] == [False, False, False, True, True]
    assert flags[5:] == [True]
    assert [(seg.program, seg.where) for seg in threaded.segments[5:]] == [
        ("", "/proj")]


def test_the_pop_ends_the_loops_own_record():
    """co-final-product-424-C1-1, the pop: once the ``done`` closed the
    loop, the name reads no word of it, and a move by the bare name behind
    the loop is unread — where the stack is never popped, the header's
    words would stand for the name past the loop."""
    threaded = thread_names(parse(
        'for d in src; do :; done; cd "$d" && echo hi > out.txt', "/proj"))
    assert [seg.unread_move for seg in threaded.segments] == [
        False, False, False, False, True]


def test_a_function_headers_folded_loop_closes_itself():
    """co-final-product-424-C1-1, the function header: the walk pushes one
    entry for the loop a ``function NAME {`` header folds, the count
    ``_Level`` mirrors, so its ``done`` closes it and the outer loop's name
    keeps its readings behind the closure."""
    threaded = thread_names(parse(
        'for d in src; do function f { while false; do :; done; }; '
        '(cd "$d" && touch .keep); done', "/proj"))
    assert [seg.unread_move for seg in threaded.segments] == [
        False, False, False, False, False, False, False]


def test_a_move_joined_by_a_pipe_or_the_background_ends_no_record():
    """ORCH-2030, ruled (N3)(a): the later literal move's own joiner —
    ``|`` and ``&`` among them — decides whether it ends the record; the
    break that reads every joiner but ``||`` as an ender lets the record
    end and the write pass."""
    threaded = thread_names(parse(
        'cd "$(printf .factory)" && echo | cd /tmp && echo hi > out.txt',
        "/proj"))
    assert [seg.unread_move for seg in threaded.segments] == [
        False, True, True, True]
    threaded = thread_names(parse(
        'cd "$(printf .factory)" && true & cd /tmp && echo hi > out.txt',
        "/proj"))
    # behind the real `&` the move is proved no longer (ORCH-1096,
    # co-final-product-541): the cd is read once more at the folder the
    # first move came from, and the echo with it
    assert [(seg.program, seg.where, seg.unread_move)
            for seg in threaded.segments] == [
        ("cd", "/proj", False), ("true", "", True), ("cd", "", True),
        ("cd", "/proj", True), ("echo", "/tmp", True), ("echo", "/proj", True)]


def test_a_reading_that_names_no_existing_place_ends_no_record():
    """ORCH-2030, ruled (N3)(c): every reading of the later move's word must
    be an existing absolute directory; a nonexistent one beside an existing
    one keeps the record — the break that drops the nonexistent reading's
    word lets the record end."""
    threaded = thread_names(parse(
        'D=/tmp; [ -n "$X" ] && D=/nonexistent-cfp424; '
        'cd "$(printf .factory)" && cd "$D" && echo hi > out.txt', "/proj"))
    assert threaded.segments[5].unread_move is True
