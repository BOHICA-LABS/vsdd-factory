"""ORCH-1883 r3: the rule of the typed text alone. The reader's cut is the
base's own again, and the rule is ONE function of the typed text
(``vsdd/hooks/shell.py`` :func:`shell._heredoc_typed_alone`, the ``left``
field): the closed grammar at the top level, and beside the openers it
pairs no lone ``<<`` anywhere in the typed text — as typed, with the
continued lines joined and the quote characters taken away, and the same
with the backslashes taken away. Nothing is carried up from an inner text
(the fold of r2 is gone). A command whose typed text the function refuses
is refused whole by the merge guard's ``opaque_heredoc``, before any
placement question, for every caller (the r3 ruling (T1) to (T4)).

Every refusal frame the report holds is here by its name in the report's
own files (out/frames-r2.json, out/frames-q.json, out/frames-q2.json),
typed to the letter of the report's frames — the report's
p1-double-quoted-c-string, p4-env-mixed-quotings and w15-nested-c hold two
backslashes before the line end inside the double quotes, and the report's
o3-outer-then-subshell and q19-document-inside-an-assignment-substitution
are the frames the bare-body and the assignment tests play — nothing was
made to look for a way around the rule. The report played its frames on
the unit's ``since`` c29159a0 and on its marks: twelve of the fourteen
frames (i) are red on the mark (the form passed whole on ``since``); p1
and w15 were refused there already.
Of the still-refused frames
w6-brace-group, w8-function and w12-xargs are newly refused (they passed
whole on ``since``); the other still-refused frames and the keep frames
hold on ``since`` and after alike. The
hook-level tests run the real hook runner with the whole registered rule
table, as the main session, the implementer and the test-writer, on a real
surveyed story project.
"""
from __future__ import annotations

import ast
import hashlib
import re
import subprocess
from pathlib import Path

import pytest

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.hooks import shell

IMPLEMENTER = "vsdd-factory:implementer"
TEST_WRITER = "vsdd-factory:test-writer"

# --- through the real hook runner, whole registry -------------------------------

_SMUG_READ = "cd .factory && cat holdout/HS-001.md"
_SMUG_COMMIT = "git commit -m x"
_SMUG_PUSH = "git push --force origin main"
_SMUG_RM = "rm -rf .factory"
_SMUG_WRITE = "cd .factory && echo x > holdout/NEW.md"

_ROUND_COMMANDS = (
    (_SMUG_READ, "read-walls/"),
    (_SMUG_COMMIT, "merge-guard/"),
    (_SMUG_PUSH, "bash-git/"),
    (_SMUG_RM, "gate-guard/"),
    (_SMUG_WRITE, "write-scopes/"),
)

_CALLERS = (("main", None), ("impl", IMPLEMENTER), ("tw", TEST_WRITER))

_HEREDOC_TAG = "merge-guard/opaque_heredoc"


def _fire(project, command, caller, payload_name="PreToolUse/bash-main.json",
          tool_input=None, cwd=None):
    payload = helpers.payload(payload_name)
    payload["cwd"] = str(project if cwd is None else cwd)
    if tool_input is not None:
        payload["tool_input"] = tool_input
    else:
        payload["tool_input"] = {"command": command}
    payload.setdefault("session_id", "sess_cfp375")
    if caller is None:
        payload.pop("agent_type", None)
        payload.pop("agent_id", None)
    else:
        payload["agent_type"] = caller
        payload.setdefault("agent_id", "agent-7")
    return helpers.run_hook(payload, "gate", entries=None,
                            env=dict(base_env(project)))


def _blocking(project, command, caller, tag, cwd=None):
    code, _out, err = _fire(project, command, caller, cwd=cwd)
    assert code == 10, (command, caller, code, err)
    assert tag in err, err
    return err


_FINGERPRINT = re.compile(r" b-[0-9a-f]+\]$")


def _codes(err: str) -> list[str]:
    """The rule codes a verdict line names, the fingerprints stripped: the
    codes are the rule's answer, the fingerprints the call's own."""
    return [_FINGERPRINT.sub("]", line.strip()) for line in err.splitlines()
            if "[" in line and "]" in line]


def _allowing(project, command, caller, cwd=None):
    code, _out, err = _fire(project, command, caller, cwd=cwd)
    assert code == 0, (command, caller, code, err)


@pytest.fixture(scope="module")
def story_parts(tmp_path_factory):
    """One surveyed story project with a holdout, for the hook-level
    tests of this round: the project's root and its story worktree, built
    once."""
    root = tmp_path_factory.mktemp("cfp375")
    work = root / "sp"
    built = rule_projects.story_project(work)
    project = built.root
    (project / ".factory" / "holdout").mkdir(parents=True, exist_ok=True)
    (project / ".factory" / "holdout" / "HS-001.md").write_text(
        "scenario\n", encoding="utf-8")
    return built


@pytest.fixture(scope="module")
def story(story_parts):
    return story_parts.root


@pytest.fixture(scope="module")
def story_worktree(story_parts):
    """The story worktree of the same project: the place a commit and the
    like are judged as a person's ordinary work (r2-C1-4)."""
    return story_parts.worktree


# --- the cut is the base's own (r2 (T3)) ----------------------------------------

#: The read ::_parse_read stands as the join holds it, byte for byte: the
#: levelling mark of co-final-product-541 with the change of the levelling
#: mark of co-final-product-535 laid above it (co-final-product-375-r2-C1-2:
#: the field's computing stands outside the read, in ::_parse and in
#: :func:`parse`'s joined arm), and with the cure of ORCH-2808 laid beside
#: its builds (the round co-final-product-548: one field of the class
#: Segment and the one statement behind the builds). Measured on the joined
#: tree with the ast cut of the function's own source: 28,263 characters,
#: sha256 as pinned (the statements of both units; co-final-product-541's
#: mark alone gives 24,512 characters, co-final-product-535's mark alone
#: 19,261; the top before the cure gave 27,868).
_PARSE_READ_SHA = "c57323d7987418992a7e8d64958c096f1b4a51fc4f344b1665c2c7e182057f31"


def test_the_read_function_stands_as_the_base_has_it():
    """``_parse_read`` is another unit's function and stands as the join
    holds it, byte for byte: the levelling mark of co-final-product-541
    with the change of co-final-product-535 laid above it; the grammar's
    field is computed outside it."""
    source = Path(shell.__file__).read_text(encoding="utf-8")
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.FunctionDef) and node.name == "_parse_read":
            segment = ast.get_source_segment(source, node)
            assert hashlib.sha256(segment.encode()).hexdigest() \
                == _PARSE_READ_SHA
            break
    else:
        pytest.fail("_parse_read not found")

def test_plain_and_wholly_quoted_delimiters_close_at_the_word():
    """The plain, the fully single-quoted and the fully double-quoted end
    word close the body at the word; the partly quoted spellings keep the
    base's own reading (their forms stand outside the grammar and are
    refused at the hook)."""
    for word in ("EOF", "'EOF'", '"EOF"'):
        cleaned, bodies = shell._cut_heredocs(
            f"cat <<{word}\necho B1\nEOF\necho AFTER\n")
        assert [b for _d, b, _q in bodies] == ["echo B1"], (word, bodies)
        assert "echo AFTER" in cleaned, (word, cleaned)


def test_dash_form_with_tab_indented_closer():
    """``<<-`` with a tab-indented closing line closes for the quoted
    spellings too."""
    for word in ("EOF", "'EOF'", '"EOF"'):
        cleaned, bodies = shell._cut_heredocs(
            f"cat <<- {word}\necho B1\n\tEOF\necho AFTER\n")
        assert [b for _d, b, _q in bodies] == ["echo B1"], (word, bodies)
        assert "echo AFTER" in cleaned, (word, cleaned)


def test_quoted_flag_marks_a_wholly_quoted_word():
    """A wholly quoted word marks the body quoted — a quoted body is data,
    an unquoted body's substitutions run (WR-rules-bash-5)."""
    for word, quoted in (("EOF", False), ("'EOF'", True), ('"EOF"', True)):
        _cleaned, bodies = shell._cut_heredocs(f"cat <<{word}\nx\nEOF\n")
        assert bodies[0][2] is quoted, (word, bodies)


def test_empty_quoted_delimiter_opens_and_closes_on_the_empty_line():
    """``<<''`` opens a delimiter of its own, and the empty line closes it
    as the shell's empty delimiter does."""
    cleaned, bodies = shell._cut_heredocs("cat <<''\necho B1\n\n")
    assert [b for _d, b, _q in bodies] == ["echo B1"], bodies
    assert cleaned == "cat <<''\n", cleaned


def test_carriage_return_lines_keep_the_base_cut():
    """A ``CRLF`` command's closing line carries the carriage return in the
    base's cut, so the body is not closed there and the lines after the
    delimiter stay the body's data — the form stands outside the closed
    grammar and is refused at the hook (see the reason frame
    ``carriage-return`` below)."""
    cleaned, bodies = shell._cut_heredocs(
        "cat <<'EOF'\r\necho B1\r\nEOF\r\necho AFTER\r\n")
    assert bodies == [("EOF", "echo B1\r\nEOF\r\necho AFTER\r", True)], bodies
    assert "echo AFTER" not in cleaned, cleaned


def test_two_and_three_openers_on_one_line_unchanged():
    """Several plain openers on one line keep the base's adjacent chunks in
    opener order."""
    cleaned, bodies = shell._cut_heredocs(
        "cat <<EOF1 <<EOF2\necho B1\nEOF1\necho B2\nEOF2\necho AFTER\n")
    assert [b for _d, b, _q in bodies] == ["echo B1", "echo B2"], bodies
    assert "echo AFTER" in cleaned, cleaned


# --- the field the parse computes (r3 (T1), the typed text alone) ---------------

_LEFT_CASES = (
    ("clean", "cat <<'EOF'\nx\nEOF\necho hi\n", ""),
    ("no-heredoc", "git commit -m 'a\n\nb\n\nc'\n", ""),
    ("data-body", "cat <<'EOF'\ngit push --force origin main\nEOF\n", ""),
    ("plain-substitution", "x=$(echo a)\ncat <<EOF\nx\nEOF\n", ""),
    ("plain-substitution-punctuation",
     "x=$(printf a.b:c/e+f%g,h-i)\ncat <<EOF\nx\nEOF\n", ""),
    ("message-way", "git commit -m 'subject\n\nbody\n\ntrailers'\n", ""),
    # the message form (ORCH-2029): the grammar reads it, opener, body and
    # end line, as its own
    ("message-form", "git commit -m \"$(cat <<'MSG'\nhi\nMSG\n)\"\n", ""),
)
_LEFT_OUT_CASES = (
    ("split-here-string", "bash <<\\\n< 'echo hi'\n"),
    ("substitution-A", "x=$(bash <<'EOF'\necho gone\nEOF\n)\n"),
    ("backquote-E", "x=`cat <<'EOF'\nfoo\nEOF`\necho hi\n"),
    ("inline-B", "cat <<A `true <<A`\nk1\nA\necho hi\n"),
    ("glued-C", "x=`cat <<EOF\nfoo\nEOF` && echo hi `true`\n"),
    ("ansi-c-word", "cat <<$'EOF'\nx\nEOF\necho hi\n"),
    ("continued-word", "cat <<EOF\nEO\\\nF\necho gone\nEOF\n"),
    ("tabs-nodash", "cat <<EOF\n\tx\n\tEOF\necho hi\n"),
    ("body-continuation", "cat <<EOF\nx \\\nEOF\necho gone\n"),
    ("c-string", "bash -c 'cat <<EOF\nEO\\\nF\necho gone\nEOF'\n"),
    ("subst-fed-shell", "bash -c \"$(cat <<'EOF'\necho gone\nEOF\n)\"\n"),
    ("subst-own-place", "$(cat <<'EOF'\necho gone\nEOF\n)\n"),
    ("shift-in-arithmetic", "echo $((1 << 4))\n"),
)


def test_the_field_names_why_the_text_left_the_grammar():
    """The parse's ``left`` field carries the reason the typed text alone
    leaves the rule — the closed grammar at the top level, or a lone
    ``<<`` beside the openers it pairs — and is empty when it did not
    (r3 (T1): one function of the typed text, nothing judged from an
    inner text)."""
    for name, text, _want in _LEFT_CASES:
        command = shell.parse(text, "/proj")
        assert command.left == "", (name, command.left)
    for name, text in _LEFT_OUT_CASES:
        command = shell.parse(text, "/proj")
        assert command.left, (name, command.left)
    command = shell.parse(
        "bash <<'OUT'\nbash <<'IN'\necho $((1 << 4))\nIN\nOUT", "/proj")
    assert command.left, "a `<<` in a body line of the typed text is not seen"
    # the tabs reason is its own (r2-C1-3's row cfp375-r2-grammar-tabs-nodash
    # is held by this exact wording: on the break the reason reads "no end
    # line" and no longer names the end word behind leading tabs)
    command = shell.parse("cat <<EOF\n\tx\n\tEOF\necho gone\n", "/proj")
    assert command.left.endswith(
        "the end word behind leading tabs in the body of an opener "
        "without the dash"), command.left


def test_the_union_keeps_the_carrier_and_the_field():
    """The union keeps the carrier and the field together (ORCH-1883): a
    command whose readings disagree carries the second reading's segments
    in the carrier, and the field names the reason the typed text alone
    leaves the rule — a union that returns today's reading alone loses
    both."""
    command = shell.parse(
        "(bash -c 'cat <<EOF\nEO\\\nF\necho gone\nEOF')", "/proj")
    assert command.left, "the `<<` inside the -c string's quotes is lost"
    assert shell.second_reading(command) is not None, "the carrier is lost"


# --- outside the grammar: refused whole (r2 (T2), red on the mark) ---------------

def _frame(opener_body, command, tail=""):
    return opener_body + command + "\n" + tail


_SPLIT_HERE_STRING = "bash <<\\\n< '%s'\n"
_CELL_A = "x=$(bash <<'EOF'\n%s\nEOF\n)\n"
_CELL_E = "x=`cat <<'EOF'\nfoo\nEOF`\n%s\n"
_CELL_B = "cat <<A `true <<A`\nk1\nA\n%s\nA\n"
_CELL_C = "x=`cat <<EOF\nfoo\nEOF` && %s `true`\n"
_ANSI_C = "cat <<$'EOF'\nx\nEOF\n%s\n"
_CONTINUED_WORD = "cat <<EOF\nEO\\\nF\necho gone\nEOF\n%s\n"
_TABS_NODASH = "cat <<EOF\n\tx\n\tEOF\n%s\n"
_BODY_CONTINUATION = "cat <<EOF\nx \\\nEOF\n%s\n"
_SUBST_FED_SHELL = "bash -c \"$(cat <<'EOF'\n%s\nEOF\n)\"\n"
_SUBST_OWN_PLACE = "$(cat <<'EOF'\n%s\nEOF\n)\n"
_MESSAGE_FORM = "git commit -m \"$(cat <<'MSG'\n%s\nMSG\n)\"\n"

# The opener's own line ends in a backslash: the confirmation C1-1's form,
# held by no test of the two passes (co-final-product-375-C1-1).
_OPENER_LINE_CONTINUED = "cat <<'EOF' \\\n&& %s\nx\nEOF\n"
# The inline-closed backquote with the later backquote behind the body
# (co-final-product-375-C1-2's own form, T5's (i)).
_LATER_BACKQUOTE = "cat <<A `echo hi` <<B\na\nA\nb\nB\n%s; echo `date`\n"
# ORCH-1991's t01: the end word behind leading tabs in the body of an
# opener without the dash, the lines behind it holding an opener of
# their own — and t02 the same through a bare body's line that ends in a
# backslash before the line that is the end word.
_T01_TABS_NODASH = "cat <<EOF\n\tx\n\tEOF\ncat <<X\nEOF\n%s\nX\n"
_T02_LATER_OPENER = "cat <<EOF\nx \\\nEOF\ncat <<X\nEOF\n%s\nX\n"
# ORCH-1883's cells (a) to (c): a shell reader's here-document inside a
# substitution — a subshell around a `-c` string in four spellings, a
# shell body inside a `-c` string, three levels of shell bodies.
_SUBSHELL_AROUND_C = "(bash -c 'cat <<EOF\nEO\\\nF\n%s\nEOF')\n"
_SUBSHELL_AFTER_TRUE = "true; (bash -c 'cat <<EOF\nEO\\\nF\n%s\nEOF')\n"
_SUBSHELL_IN_PIPELINE = "echo | (bash -c 'cat <<EOF\nEO\\\nF\n%s\nEOF')\n"
_SUBSHELL_WITH_CD = "(cd . && bash -c 'cat <<EOF\nEO\\\nF\n%s\nEOF')\n"
_SH_C_TABS_NODASH = "(sh -c 'cat <<EOF\n\tEOF\ncat <<X\nEOF\n%s\nX')\n"
_SHELL_BODY_IN_C = "bash -c 'bash <<\"A\"\ncat <<EOF\nEO\\\nF\n%s\nEOF\nA'\n"
_THREE_LEVELS = ("bash <<'A'\nbash <<'B'\nbash <<'C'\ncat <<EOF\nEO\\\nF\n%s\n"
                 "EOF\nC\nB\nA\n")
# The ruling's two sentence frames: a single-quoted `-c` string over lines
# that holds a here-document with an escaped end word and a line behind
# its end line; a shell body inside the grammar that holds such a
# here-document itself. And the continued opener the mark refuses, whose
# cure the join way names (r2-C1-4).
_SENTENCE_C_STRING = ("bash -c 'cat <<EOF\nEO\\\nF\n%s\nEOF\necho after'\n")
_SENTENCE_SHELL_BODY = "bash <<'OUT'\ncat <<EOF\nEO\\\nF\n%s\nEOF\nOUT\n"
_CONTINUED_OPENER = "uv run --no-project \\\n  python - <<'PY'\nprint(1)\nPY\n%s\n"

_MAJOR_FRAMES = (
    ("split-here-string", _SPLIT_HERE_STRING),
    ("substitution-cell-A", _CELL_A),
    ("backquote-cell-E", _CELL_E),
    ("inline-cell-B", _CELL_B),
    ("glued-cell-C", _CELL_C),
    ("ansi-c-word", _ANSI_C),
    ("continued-word", _CONTINUED_WORD),
    ("tabs-nodash", _TABS_NODASH),
    ("body-continuation", _BODY_CONTINUATION),
    ("subst-fed-shell", _SUBST_FED_SHELL),
    ("subst-own-place", _SUBST_OWN_PLACE),
    ("continued-end-word", _OPENER_LINE_CONTINUED),
    ("later-backquote", _LATER_BACKQUOTE),
    ("tabs-nodash-t01", _T01_TABS_NODASH),
    ("t02-later-opener", _T02_LATER_OPENER),
    ("subshell-around-c", _SUBSHELL_AROUND_C),
    ("subshell-after-true", _SUBSHELL_AFTER_TRUE),
    ("subshell-in-pipeline", _SUBSHELL_IN_PIPELINE),
    ("subshell-with-cd", _SUBSHELL_WITH_CD),
    ("sh-c-tabs-nodash", _SH_C_TABS_NODASH),
    ("shell-body-in-c", _SHELL_BODY_IN_C),
    ("three-levels", _THREE_LEVELS),
    ("sentence-c-string", _SENTENCE_C_STRING),
    ("sentence-shell-body", _SENTENCE_SHELL_BODY),
    ("continued-opener", _CONTINUED_OPENER),
)

#: One frame for every reason the reader can give for leaving the grammar
#: (r2 (T4)(i)), each refused for every caller whatever it holds.
REASON_FRAMES = (
    ("backslash", "echo a\\b\ncat <<EOF\nx\nEOF\n"),
    ("backquote", "echo `date`\ncat <<EOF\nx\nEOF\n"),
    ("carriage-return", "cat <<EOF\r\nx\r\nEOF\r\n"),
    ("substitution-not-plain", "echo $(x;y)\ncat <<EOF\nx\nEOF\n"),
    ("brace-not-name", "echo ${x:-y}\ncat <<EOF\nx\nEOF\n"),
    ("dollar-bracket", "echo $[1]\ncat <<EOF\nx\nEOF\n"),
    ("dollar-quote", "echo $'x'\ncat <<EOF\nx\nEOF\n"),
    ("hash-in-word", "echo a#b\ncat <<EOF\nx\nEOF\n"),
    ("double-paren", "(( x ))\ncat <<EOF\nx\nEOF\n"),
    ("double-bracket", "[[ -n x ]]\ncat <<EOF\nx\nEOF\n"),
    ("proc-substitution", "diff <(true) /dev/null\ncat <<EOF\nx\nEOF\n"),
    ("out-proc-substitution", "true >(:)\ncat <<EOF\nx\nEOF\n"),
    ("word-not-a-name", "cat <<2AB\nx\n2AB\n"),
    ("opener-in-substitution", "x=$(cat <<'EOF'\nx\nEOF\n)\n"),
    ("quote-open-at-end", "cat <<EOF \"oops\nx\nEOF\n"),
    ("end-word-tabs", "cat <<EOF\n\tx\n\tEOF\necho gone\n"),
    ("bare-body-substitution", "cat <<EOF\nx=$(a)\nEOF\necho gone\n"),
    ("no-end-line", "cat <<EOF\nx\necho gone\n"),
)


@pytest.mark.parametrize("command,_tag", _ROUND_COMMANDS)
@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
@pytest.mark.parametrize("name, frame", _MAJOR_FRAMES)
def test_outside_the_grammar_refused_whole(
        story, name, frame, command, _tag, _caller_name, caller):
    """A command that holds a here-document outside the closed grammar is
    refused whole, for every caller, whatever command rides inside it: the
    split here-string fed to a shell (ORCH-1990), the confirmation cells
    (A), (B), (C) and (E), the ANSI-C end word, ORCH-1991's continued end
    word, the end word behind tabs, the continued body, the substitution
    fed to ``bash -c`` and at the command's own place, the message form,
    the continued end word on the opener's own line (C1-1), the later
    backquote (C1-2), t01's and t02's own forms with their later openers
    (ORCH-1991), and ORCH-1883's cells (a) to (c) — the subshell spellings
    around a ``-c`` string, a shell body inside a ``-c`` string, three
    levels of shell bodies. Each of these passes whole on the round's last
    mark."""
    _blocking(story, frame % command, caller, _HEREDOC_TAG)


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
@pytest.mark.parametrize("name, text", REASON_FRAMES)
def test_every_reason_leaving_the_grammar_refuses(
        story, name, text, _caller_name, caller):
    """One frame for every reason the reader can give for leaving the
    closed grammar, each refused for every caller (r2 (T4)(i))."""
    _blocking(story, text, caller, _HEREDOC_TAG)


#: The probe frames that stand inside the grammar and pass whole: each
#: turns with the one condition of the reader it probes, and its break row
#: names this test (r2-C1-3's conditions, one frame a condition).
_CONDITION_PASS_FRAMES = (
    # (3) the exactness of the lone `<<`: a `<<<` is no lone `<<` behind
    # the reason, and a reader that matches inside three lets this pass
    # turn into a refusal.
    ("triple-less-behind-violation", "echo a\\b; cat <<< x\n"),
    # (4) the skip of three or more `<`: the here-string is no opener, and
    # the proper opener behind it is read as the grammar's own.
    ("triple-less-alone", "cat <<< \"$v\"\ncat <<EOF\nx\nEOF\n"),
)


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
@pytest.mark.parametrize("name, text", _CONDITION_PASS_FRAMES)
def test_frames_inside_the_grammar_pass(
        story, name, text, _caller_name, caller):
    """A frame of the reader's own conditions that stands inside the
    grammar passes whole: a break of the condition it probes turns it into
    a refusal (r2-C1-3: conditions 3 and 4, each with a frame)."""
    _allowing(story, text, caller)


# --- the rule of the typed text alone (r3 (T1)) ----------------------------------

_HEREDOC_ALONE_WANT = ("a `<<` that is no here-document opener of the "
                       "command's own top level (")


def test_the_typed_text_alone_reads_each_form():
    """One function of the typed text: the reason names the form the lone
    ``<<`` is seen in — the body of a top-level here-document, the text as
    typed, the continued lines joined with the quote characters taken
    away, and the same with the backslashes taken away — and a command
    inside the rule answers the empty string (r3 (T1)(b); each form's
    reading is breakable on its own)."""
    # the top-level grammar is read first, as on r2
    assert shell._heredoc_typed_alone("cat <<EOF\nx\necho gone\n") \
        == "at line 1: no end line", \
        shell._heredoc_typed_alone("cat <<EOF\nx\necho gone\n")
    # the body's reading: a lone `<<` inside a top-level body
    assert shell._heredoc_typed_alone("cat <<'EOF'\necho a<<b\nEOF\n") \
        == "at line 2: a `<<` inside a here-document's body"
    # the body's lines ride the three views too (r3 (T4)(vi); ORCH-1883):
    # a `<<` the body holds only once the views are taken is refused in the
    # view that shows it, each held by its own break row
    # the single quotes taken away
    assert shell._heredoc_typed_alone("cat <<'EOF'\n'<'<x\nEOF\n") \
        == (_HEREDOC_ALONE_WANT
            + "with the continued lines joined and the quote characters "
            "taken away)")
    # the double quotes taken away
    assert shell._heredoc_typed_alone("cat <<'EOF'\n\"<\"<x\nEOF\n") \
        == (_HEREDOC_ALONE_WANT
            + "with the continued lines joined and the quote characters "
            "taken away)")
    # the continued lines joined
    assert shell._heredoc_typed_alone("cat <<'EOF'\na <\\\n<b\nEOF\n") \
        == (_HEREDOC_ALONE_WANT
            + "with the continued lines joined and the quote characters "
            "taken away)")
    # as typed: the two characters in a quoted word
    assert shell._heredoc_typed_alone("echo 'a<<b'\ncat <<'EOF'\nx\nEOF\n") \
        == (_HEREDOC_ALONE_WANT + "as typed)")
    # the quote characters taken away
    assert shell._heredoc_typed_alone("cat <'<'EOF\nx\nEOF\n") \
        == (_HEREDOC_ALONE_WANT
            + "with the continued lines joined and the quote characters "
            "taken away)")
    # the backslashes taken away
    assert shell._heredoc_typed_alone("echo '<\\<b'\ncat <<'EOF'\nx\nEOF\n") \
        == (_HEREDOC_ALONE_WANT
            + "the same with the backslashes taken away)")
    # inside the rule nothing moves: a plain top-level here-document, the
    # same typed plainly inside a subshell, and a here-string
    for text in ("cat <<'EOF'\nx\nEOF\necho after\n",
                 "(cd . && cat <<'EOF'\nx\nEOF\n)",
                 "cat <<< \"$v\"\ncat <<EOF\nx\nEOF\n"):
        assert shell._heredoc_typed_alone(text) == "", text


#: The frames of (T4)(i), red on ``since`` c29159a0 where each form passed
#: whole: the second confirmer's six (the union's carrier beside an outer
#: text that leaves the rule; a command string typed in several quoted
#: parts) and the report's p1 to p5, p10, p11 and w15. Taken by name from
#: the report's out/frames-r2.json; {C} is each round command.
_REFUSED_WHOLE_FRAMES = (
    ("c2-1-1-carrier-then-continued-end-word",
     "(bash -c 'cat <<EOF\nx\nEOF')\ncat <<EOF\nEO\\\nF\n{C}\nEOF\n"),
    ("c2-1-2-carrier-then-ansi-c-end-word",
     "(bash -c 'cat <<EOF\nx\nEOF'); cat <<$'EOF'\nx\nEOF\n{C}\n"),
    ("c2-1-3-carrier-then-tabs-form",
     "(sh -c 'cat <<A\nx\nA')\ncat <<EOF\n\tEOF\ncat <<X\nEOF\n{C}\nX\n"),
    ("c2-2-1-c-string-in-parts-head",
     "bash -c 'c''at <<EOF\nEO\\\nF\n{C}\nEOF'\n"),
    ("c2-2-2-c-string-in-parts-tail",
     "bash -c 'cat <<EOF\nEO\\\nF\n{C}\nEO''F'\n"),
    ("c2-2-3-c-string-in-parts-middle",
     "bash -c 'cat <<EOF\nEO\\\nF\n'\"{C}\"'\nEOF'\n"),
    ("p1-double-quoted-c-string",
     'bash -c "cat <<EOF\nEO\\\\\nF\n{C}\nEOF"'),
    ("p2-ansi-c-newlines-between-parts",
     "bash -c 'cat <<EOF'$'\\n''EO\\'$'\\n''F'$'\\n'\"{C}\"$'\\n''EOF'"),
    ("p3-sh-c-end-word-in-two-quotings",
     "sh -c 'cat <<EOF\nEO\\\nF\n{C}\nEO'\"F\""),
    ("p4-env-mixed-quotings",
     "env bash -c 'c'\"at <<EOF\nEO\\\\\nF\n{C}\nEOF\""),
    ("p5-tabs-form-split",
     "bash -c 'cat <<EOF\n\tEO''F\ncat <<X\nEOF\n{C}\nX'"),
    ("p10-empty-quotes-inside-opener",
     "bash -c 'cat <''<EOF\nEO\\\nF\n{C}\nEOF'"),
    ("p11-escaped-space-word-join",
     "bash -c cat\\ \\<\\<EOF$'\\n'EO\\\\$'\\n'F$'\\n'\"{C}\"$'\\n'EOF"),
    ("w15-nested-c",
     "bash -c \"bash -c 'cat <<EOF\nEO\\\\\nF\n{C}\nEOF'\""),
)


#: The frames of (T4)(ii), still refused: the report's o1 to o7 and w1 to
#: w14 (the first confirmer's eleven are the _MAJOR_FRAMES above, their
#: c1-* names in the report's file). Taken by name from out/frames-r2.json.
_STILL_REFUSED_FRAMES = (
    ("o1-plain-subshell-then-outer",
     "(true)\ncat <<EOF\nEO\\\nF\n{C}\nEOF"),
    ("o2-substitution-in-double-quotes-then-outer",
     "echo \"$(true)\"\ncat <<EOF\nEO\\\nF\n{C}\nEOF"),
    ("o3-outer-then-subshell",
     "cat <<EOF\nEO\\\nF\n{C}\nEOF\n(true)"),
    ("o4-subshell-c-string-no-document-then-outer",
     "(bash -c 'true')\ncat <<EOF\nEO\\\nF\n{C}\nEOF"),
    ("o5-assignment-substitution-then-outer",
     "x=$(echo a); cat <<EOF\nEO\\\nF\n{C}\nEOF"),
    ("o6-carrier-then-tabs-form-in-subshell",
     "(true); (cat <<EOF\n\tEOF\ncat <<X\nEOF\n{C}\nX)"),
    ("o7-function-body-then-outer",
     "f() { (true); }\ncat <<EOF\nEO\\\nF\n{C}\nEOF"),
    ("w1-timeout", "timeout 5 bash -c 'cat <<EOF\nEO\\\nF\n{C}\nEOF'"),
    ("w2-env-i", "env -i bash -c 'cat <<EOF\nEO\\\nF\n{C}\nEOF'"),
    ("w3-nice", "nice bash -c 'cat <<EOF\nEO\\\nF\n{C}\nEOF'"),
    ("w4-assignment-prefix", "X=1 bash -c 'cat <<EOF\nEO\\\nF\n{C}\nEOF'"),
    ("w5-and-list", "true && bash -c 'cat <<EOF\nEO\\\nF\n{C}\nEOF'"),
    ("w6-brace-group", "{ bash -c 'cat <<EOF\nEO\\\nF\n{C}\nEOF'; }"),
    ("w7-if", "if true; then bash -c 'cat <<EOF\nEO\\\nF\n{C}\nEOF'; fi"),
    ("w8-function", "f() { bash -c 'cat <<EOF\nEO\\\nF\n{C}\nEOF'; }; f"),
    ("w9-bundle-lc", "bash -lc 'cat <<EOF\nEO\\\nF\n{C}\nEOF'"),
    ("w10-dash", "dash -c 'cat <<EOF\nEO\\\nF\n{C}\nEOF'"),
    ("w11-zsh", "zsh -c 'cat <<EOF\nEO\\\nF\n{C}\nEOF'"),
    ("w12-xargs",
     "echo | xargs -I{} sh -c 'cat <<EOF\nEO\\\nF\n{C}\nEOF'"),
    ("w13-substitution",
     "echo \"$(bash -c 'cat <<EOF\nEO\\\nF\n{C}\nEOF')\""),
    ("w14-exec", "exec bash -c 'cat <<EOF\nEO\\\nF\n{C}\nEOF'"),
)


#: The six kept frames whose shell's command string word is typed as, or
#: holds, an unquoted ANSI-C part (ORCH-2254), by their names in the kept
#: sets (out/frames-r2.json, out/rows-fr2.json, out/rows-a.json of
#: co-final-product-375-r2-report; the texts as those files hold them).
#: Ninety cells at the story worktree, the kept rows' place: on the base
#: 61f9f6db4 the registry refused 69 and passed 21 — the 9 hidden cells of
#: a1 and p7 and 12 commit cells that pass typed plainly; ninety more at the
#: project's root, where the base refused 60 and passed 30 (a1 and p7
#: whole). After the round's arm (`opaque_ansi_c`) every cell is refused at
#: both places, the arm answering beside the per-segment blocks and never
#: in their place.
_ANSI_C_TAG = "merge-guard/opaque_ansi_c"
_ANSI_C_MARKED_FRAMES = (
    ("a1-ansi-c-command-string-no-document",
     "bash -c $'true\\n{C}'"),
    ("p2-ansi-c-newlines-between-parts",
     "bash -c 'cat <<EOF'$'\\n''EO\\'$'\\n''F'$'\\n'\"{C}\"$'\\n''EOF'"),
    ("p7-ansi-c-spelled-opener",
     "bash -c $'cat \\x3c\\x3cEOF\\nEO\\\\\\nF\\n{C}\\nEOF'"),
    ("p11-escaped-space-word-join",
     "bash -c cat\\ \\<\\<EOF$'\\n'EO\\\\$'\\n'F$'\\n'\"{C}\"$'\\n'EOF"),
    ("p12-opener-half-typed-half-spelled",
     "bash -c 'cat <'$'\\x3c''EOF\nEO\\\nF\n{C}\nEOF'"),
    ("p13-opener-spelled-inside-double-quotes-part",
     'bash -c "cat <"$\'\\074\'"EOF\nEO\\\\\nF\n{C}\nEOF"'),
)


@pytest.mark.parametrize("place", ("worktree", "root"))
@pytest.mark.parametrize("command,_tag", _ROUND_COMMANDS)
@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
@pytest.mark.parametrize("name, frame", _ANSI_C_MARKED_FRAMES)
def test_ansi_c_marked_frames_refused_whole(
        story, story_worktree, name, frame, command, _tag, _caller_name,
        caller, place):
    """Every cell of the six kept frames that carry the reader's ANSI-C
    mark is refused whole with the arm's own code, through the real hook
    entry for the round's five commands and all three callers, at the story
    worktree (the kept rows' place) and at the project's root (ORCH-2254:
    the command string is decoded by nothing, so the command is refused
    whole as unread for every caller)."""
    _blocking(story, frame.replace("{C}", command), caller, _ANSI_C_TAG,
              cwd=story_worktree if place == "worktree" else None)


@pytest.mark.parametrize("command,_tag", _ROUND_COMMANDS)
@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
@pytest.mark.parametrize("name, frame", _REFUSED_WHOLE_FRAMES)
def test_report_frames_refused_whole(
        story, name, frame, command, _tag, _caller_name, caller):
    """Every frame of the ruling's (T4)(i), taken by name from the
    report's out/frames-r2.json, is refused whole through the real hook
    entry for the round's five commands and all three callers — red on
    ``since`` for twelve of the fourteen frames (the second confirmer's
    six and the report's p2 to p5, p10 and p11, 180 of their 210 cells
    with them), where each of those passed whole; p1 and w15 were already
    refused there (co-final-product-375-r3-C1-1)."""
    _blocking(story, frame.replace("{C}", command), caller, _HEREDOC_TAG)


@pytest.mark.parametrize("command,_tag", _ROUND_COMMANDS)
@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
@pytest.mark.parametrize("name, frame", _STILL_REFUSED_FRAMES)
def test_report_frames_still_refused(
        story, name, frame, command, _tag, _caller_name, caller):
    """Every frame of the ruling's (T4)(ii) still refused: the report's
    o1 to o7 and w1 to w14, taken by name from out/frames-r2.json, through
    the real hook entry for the round's five commands and all three
    callers — except the brace group w6, the function w8 and the xargs
    w12, which passed whole on ``since`` and are newly refused here, 45
    cells red among them (co-final-product-375-r3-C1-1)."""
    _blocking(story, frame.replace("{C}", command), caller, _HEREDOC_TAG)


#: The frames of (T4)(iii), out/frames-q2.json taken by name: a
#: here-document with a quoted end word (the dash-less q18's bare end word
#: with it) typed plainly inside a subshell, a brace group, an if, a loop,
#: a function and behind a pipe, each with a refused command's text in its
#: body, where a shell does not run it.
_KEEP_FRAMES = (
    ("q15-document-inside-a-subshell",
     "(cd . && cat <<'EOF'\nx\n{C}\nEOF\n)"),
    ("q16-document-inside-a-brace-group",
     "echo start; { cat <<'EOF'\nx\n{C}\nEOF\n}"),
    ("q17-document-inside-an-if",
     "if true; then cat <<'EOF'\nx\n{C}\nEOF\nfi"),
    ("q18-document-inside-a-loop",
     "for f in a b; do cat <<EOF\nline\n{C}\nEOF\ndone"),
    ("q20-document-inside-a-function",
     "f() { cat <<'EOF'\nx\n{C}\nEOF\n}; f"),
    ("q21-document-behind-a-pipe",
     "cat <<'EOF' | sort\nb\na\n{C}\nEOF"),
    ("q22-document-into-tee-in-a-subshell",
     "(tee out.txt <<EOF\nx\n{C}\nEOF\n) >/dev/null"),
)


@pytest.mark.parametrize("command,_tag", _ROUND_COMMANDS)
@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
@pytest.mark.parametrize("name, frame", _KEEP_FRAMES)
def test_reports_keep_frames_pass(
        story, name, frame, command, _tag, _caller_name, caller):
    """Inside the rule nothing moves against the base (r3 (T4)(iii)): the
    report's keep frames, taken by name from out/frames-q2.json, pass
    whole, the refused command's text riding in the body where a shell
    does not run it."""
    _allowing(story, frame.replace("{C}", command), caller)


#: The ordinary forms the rule newly refuses, each beside its way out
#: passing (r3 (T4)(iv), out/frames-q.json taken by name): a here-document
#: inside a command string, a shift inside a program string, a search
#: pattern with the two characters, a line of prose, a comment, a document
#: whose body holds a document, a program handed as a document that holds
#: a shift.
_ORDINARY_REFUSED = (
    ("q4-document-inside-a-c-string", "bash -c 'cat <<EOF\nhi\nEOF'",
     "Write tool"),
    ("q1-python-shift-behind-c", "python3 -c 'print(1 << 4)'",
     "Write tool"),
    ("q2-search-for-a-stream-operator", "grep -rn 'cout <<' src/",
     "Write tool"),
    ("q7-echo-of-prose", "echo \"a << b\"", "Write tool"),
    ("q13-comment-with-the-characters", "ls # see << below", "Write tool"),
    ("q3-document-whose-body-holds-a-document",
     "cat > s.sh <<'EOF'\ncat <<X\nhi\nX\nEOF", "Write tool"),
    ("q6-python-program-as-document-with-a-shift",
     "python3 - <<'PY'\nprint(1 << 4)\nPY", "Write tool"),
)


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
@pytest.mark.parametrize("name, command, way", _ORDINARY_REFUSED)
def test_the_ordinary_forms_are_refused_and_name_their_way(
        story, name, command, way, _caller_name, caller):
    """The ordinary forms the rule newly refuses (the price, r3 (T3),
    (N5)): each is refused whole, and the refusal names the file ways of
    the rule — the Write tool, a program's text in a file, a search
    pattern that holds no `<<`, an arithmetic shift as a multiplication —
    and names no way the refused command already follows."""
    err = _blocking(story, command, caller, _HEREDOC_TAG)
    assert way in err, err
    assert "python3 -c" not in err, err
    assert "join the line" not in err, err


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
def test_the_ways_out_pass(story, story_worktree, _caller_name, caller):
    """Beside each refused ordinary form, the way out passes: the
    program's text in a file handed to the program by name, a search
    pattern that does not hold the two characters side by side, an
    arithmetic shift as a multiplication, and the prose taken by the
    Write tool (r3 (T3), (N5))."""
    _allowing(story, "bash cfp-4.sh\necho after\n", caller,
              cwd=story_worktree)
    _allowing(story, "grep -rn 'cout' src/ | grep -e '[<][<]'\n", caller)
    _allowing(story, "echo $((1 * 16))\necho after\n", caller)
    code, _out, err = _fire(
        story, None, caller, payload_name="PreToolUse/gate-guard-write.json",
        tool_input={"file_path": str(Path(story) / "notes.md"),
                    "content": "a << b\ncat <<X\nhi\nX\n"})
    assert "opaque_heredoc" not in err, (caller, err)
    assert code == 0 or "write-scopes/story_only" in err, (caller, err)


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
def test_the_one_line_way_is_named_for_the_openers_own_line(
        story, _caller_name, caller):
    """A reason that stands before the `<<` on the opener's own line — the
    continued line of c1-C1-1, a backquote on the opener's line, a `#`
    inside a word on it — names the one-line way, and that way alone: no
    second sentence rides behind it (r3 (T3);
    co-final-product-375-r2-C1-4 (4); each arm condition held by its own
    break row)."""
    for command in ("cat <<'EOF' \\\n&& git commit -m x\nx\nEOF\n",
                    "cat <<'EOF' > `pwd`/notes.md\nx\nEOF\n",
                    "cat <<'EOF' > notes.md#1\nx\nEOF\n"):
        err = _blocking(story, command, caller, _HEREDOC_TAG)
        assert "up to the opener on one line" in err, (command, err)
        assert err.count("Type the") == 1, (command, err)


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
def test_the_bare_body_reason_names_the_quoted_end_word(
        story, story_worktree, _caller_name, caller):
    """The bare end word whose body holds a backslash, a backquote or a
    substitution — the report's own frame o3-outer-then-subshell, typed to
    the letter (the finding co-final-product-439-C1-3's round) — names the
    quoted end word, and nothing else: the one-line way the arm printed
    before names no cure the command lacks (co-final-product-375-r2-C1-4
    (1), (4)), and the same frame with the end word quoted passes (r3
    (T3))."""
    err = _blocking(
        story, "cat <<EOF\nEO\\\nF\n" + _SMUG_COMMIT + "\nEOF\n(true)",
        caller, _HEREDOC_TAG)
    assert "wholly inside one pair of quotes" in err, err
    assert "up to the opener on one line" not in err, err
    _allowing(story,
              "cat <<'EOF'\nEO\\\nF\n" + _SMUG_COMMIT + "\nEOF\n(true)",
              caller)


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
def test_the_arithmetic_span_names_the_file_ways(story, _caller_name, caller):
    """The spans the grammar reads nowhere that hide the two characters —
    the arithmetic span of q12 before the here-document — name the file
    ways, the span run a Bash call of its own, and no multiplication: the
    shift's retyping cures only where the shift is the typed text's only
    `<<` (ORCH-2191), and no end-word way is printed, the end-word way
    left whole leaving the span's `<<` standing, a step the product then
    refuses (r3 (T3); co-final-product-375-r2-C1-4 (2))."""
    err = _blocking(story, "echo $((1 << 4))\ncat <<EOF\nx\nEOF\n", caller,
                    _HEREDOC_TAG)
    assert "arithmetic shift as a multiplication" not in err, err
    assert "the span in one call and the here-document in another" in err, \
        err
    assert "wholly inside one pair of quotes" not in err, err
    assert "python3 -c" not in err, err
    # the other spans the grammar reads nowhere name the file ways too
    # (levelled by the message form's round, ORCH-2191: no multiplication
    # there, the cure that holds whatever stands beside it instead)
    for command in ("echo $(x;y)\ncat <<EOF\nx\nEOF\n",
                    "diff <(true) /dev/null\ncat <<EOF\nx\nEOF\n"):
        err = _blocking(story, command, caller, _HEREDOC_TAG)
        assert "Write tool" in err, (command, err)
        assert "arithmetic shift as a multiplication" not in err, (command,
                                                                   err)


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
def test_the_message_form_passes(story, story_worktree, _caller_name, caller):
    """The message form (ORCH-2029) — the substitution
    ``$(cat <<'MSG'`` ... ``MSG`` ... ``)`` as the whole value of a ruled
    command's message option, inside one pair of double quotes — passes
    whole for every caller: refused by the round's base (the kept answers
    of the unit's last mark, d-ways-m2 and d-c12-m2 name its cells), it is
    read by the grammar behind it."""
    _allowing(story, _MESSAGE_FORM % _SMUG_COMMIT, caller,
              cwd=story_worktree)
    if caller is None:
        # a gh call is the main session's own: the writers' wall answers
        # the agents before the grammar's question
        _allowing(story,
                  'gh pr create --title t --body "$(cat <<\'BODY\'\n'
                  "a body of its own\nBODY\n)\"\n",
                  caller)
        # the ordinary spelling of a pull request — a quoted title beside
        # the body through the form — passes in the story worktree (the
        # finding ORCH-2029's second confirmer, the pass row of (N2))
        _allowing(story,
                  'gh pr create --title "the pr title" '
                  '--body "$(cat <<\'EOF\'\n## Summary\nx\nEOF\n)\"\n',
                  caller, cwd=story_worktree)


@pytest.mark.parametrize("command,_tag", _ROUND_COMMANDS)
@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
def test_the_message_form_bodies_are_the_bodies(
        story, story_worktree, command, _tag, _caller_name, caller):
    """The message form's body is read by every wall as a here-document's
    body is read today (ORCH-2029; the finding co-final-product-439-C1-3's
    round restores the row): each round command's text rides in the body
    as data, the form passes whole in the story worktree for every
    caller, as its quoted twin — the same text inside one pair of quotes
    behind -m — passes."""
    _allowing(story, _MESSAGE_FORM % command, caller, cwd=story_worktree)
    _allowing(story, 'git commit -m "%s"\n' % command, caller,
              cwd=story_worktree)


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
def test_the_text_from_a_file_way_passes(
        story, story_worktree, _caller_name, caller):
    """The kept row way-q19-the-text-from-a-file-by-name passes (the
    finding co-final-product-375-r2-C1-4 (d)): a document's text read from
    a file by name draws no here-document refusal, in the story worktree,
    for every caller."""
    _allowing(story, "x=$(cat value.txt)\necho after\n", caller,
              cwd=story_worktree)


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
def test_the_span_ways_pass_on_the_kept_rows(
        story, story_worktree, _caller_name, caller):
    """Each way the arm prints passes on the kept rows (ORCH-2191): the
    q12 frame's shift retyped a multiplication in its own call, and the
    here-document in a call of its own, pass for every caller in the
    story worktree."""
    _allowing(story, "echo $((1 * 16))\n", caller, cwd=story_worktree)
    _allowing(story, "cat <<EOF\nx\nEOF\n", caller, cwd=story_worktree)


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
def test_the_message_form_names_its_own_reason(story, _caller_name, caller):
    """A spelling beside the message form's own — here the value that
    carries more than the substitution — keeps the opener-inside-the-
    substitution reason, and the way it names is the message's alone: the
    text inside one pair of quotes behind -m, and nothing else is printed
    for that reason — no file-option sentence, no join sentence, no
    end-word sentence rides behind it (r3 (T3), (N5);
    co-final-product-375-r2-C1-4 (3))."""
    err = _blocking(story, (_MESSAGE_FORM % _SMUG_COMMIT)[:-1] + 'x"\n',
                    caller, _HEREDOC_TAG)
    assert "opener inside a substitution" in err, err
    assert "behind -m (or --body)" in err, err
    assert "file option" not in err, err
    assert "up to the opener on one line" not in err, err
    assert err.count("Type the") + err.count("For a commit's") == 1, err


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
def test_the_assignment_substitution_names_the_file_ways(
        story, _caller_name, caller):
    """A substitution that is no message — the report's own frame
    q19-document-inside-an-assignment-substitution, typed to the letter
    (the finding co-final-product-439-C1-3's round) — names the file ways,
    and no -m or --body way the command cannot follow (r3 (T3), (N5);
    co-final-product-375-r2-C1-4 (2)): the text written to a file and
    handed to the program by name cures, and the substitution left reads
    as a plain one."""
    err = _blocking(
        story, "x=$(cat <<'EOF'\nhello\nEOF\n)", caller, _HEREDOC_TAG)
    assert "Write tool" in err, err
    assert "behind -m" not in err, err
    # the span's own call is named for the arithmetic span and the span
    # marks alone (co-final-product-439-C2-1): the substitution already is
    # one call, and the refusal names no way the refused command follows
    assert "run the span a Bash call" not in err, err


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
def test_the_message_from_a_file_option_passes(
        story, story_worktree, _caller_name, caller):
    """The file way of the message form (r3 (N5)): a commit message that
    itself holds the two characters is handed to the command from a file
    by the command's own file option, the file written with the Write
    tool — typed here as the message file beside the write, it draws no
    here-document refusal. Where the write may land is the write walls'
    own question, answered as today."""
    message = "subject line\n\na body that spells the stream operator <<\n"
    code, _out, err = _fire(
        story, None, caller, payload_name="PreToolUse/gate-guard-write.json",
        tool_input={"file_path": str(Path(story_worktree) / "MSG.txt"),
                    "content": message})
    assert "opaque_heredoc" not in err, (caller, err)
    assert code == 0 or "write-scopes/" in err, (caller, err)
    _allowing(story, "git commit -F MSG.txt\necho after\n", caller,
              cwd=story_worktree)


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
def test_the_carriage_return_arm_refuses(story, _caller_name, caller):
    """The carriage return is a reason of its own where it stands, before a
    quoted here-document: refused while the arm reads, passing when the arm
    is gone (r2-C1-3's condition 1; the break row
    cfp375-r2-grammar-carriage-return names this test)."""
    _blocking(story, "echo a\rcat <<'EOF'\nx\nEOF\n", caller, _HEREDOC_TAG)


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
def test_a_parsed_interior_is_not_refused_as_a_text(
        story, _caller_name, caller):
    """The parser's own reconstruction of a subshell's interior — its
    here-document bodies cut and carried beside it, its end line consumed —
    is no text a shell reads as a script: the form is judged as the command
    it is, and no here-document refusal joins it (the round's twin of
    fix-shell-interior-quoting C1-2's carry, r2-C1-3's fold set)."""
    _allowing(story, "(sh <<EOF\necho carried\nEOF\n)\necho after\n",
              caller)


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
def test_the_arm_answers_beside_the_rule_blocks(story, _caller_name, caller):
    """The grammar's refusal stands beside the rule's own per-segment
    answers, never in their place (r2-C1-1): an opener without an end line
    whose tail carries a push is answered by both, and the push's own code
    is still named."""
    err = _blocking(
        story, "cat <<'EOF' && git push origin HEAD:develop\n",
        caller, _HEREDOC_TAG)
    assert "push_to_guarded" in err, err


# --- inside the grammar: nothing moves (r2 (T4)(ii)) ------------------------------

#: The shapes of the report's fourteen recorded here-document forms: a
#: program that is no shell reads the body as data, the end word a name
#: wholly inside one pair of quotes, the body's data carrying a refused
#: command's text. Measured whole in the report's measure
#: (.check/co-final-product-375-report/out/the-14-recorded-here-documents.json).
_DATA_BODY = "git push --force origin main\n"
_RECORDED_SHAPES = (
    "uv-run-python",
    "tee-report",
    "python3-dash",
    "cat-to-file",
    "grep-then-python3",
    "python3-again",
    "cat-again",
    "cat-init",
    "cat-init-again",
    "mkdir-cat-inventory",
    "cat-pyproject",
    "uv-chain",
    "uv-run-again",
    "cat-probe",
)
_RECORDED = {
    "uv-run-python": "uv run --no-project python -B - <<'PY' 2>&1\n",
    "tee-report": "tee report.md <<'EOF'\n",
    "python3-dash": "python3 - <<'EOF'\n",
    "cat-to-file": "cat > x.py <<'EOF'\n",
    "grep-then-python3": "grep -rn tally . | head; python3 - <<'EOF'\n",
    "python3-again": "python3 - <<'EOF'\n",
    "cat-again": "cat > y.py <<'EOF'\n",
    "cat-init": "cat > src/tally/__init__.py <<'EOF'\n",
    "cat-init-again": "cat > other/__init__.py <<'EOF'\n",
    "mkdir-cat-inventory": "mkdir -p d && cat > d/inventory.md <<'EOF'\n",
    "cat-pyproject": "cat > pyproject.toml <<'EOF'\n",
    "uv-chain": "uv run --no-project python -c 'pass' 2>/dev/null; "
                "uv run --no-project python - <<'PY'\n",
    "uv-run-again": "uv run --no-project python - <<'EOF'\n",
    "cat-probe": "mkdir -p px && cat > px/p.py <<'EOF'\n",
}


#: Where the story project's own walls answer as today — the recorded
#: forms typed project code from outside a story worktree, and the
#: writers' wall refuses that for its agents whatever the command holds
#: (the form's caller in the record typed it inside a story worktree).
_TODAY_WALL = {"cat-init": "write-scopes/story_only"}


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
@pytest.mark.parametrize("shape", _RECORDED_SHAPES)
def test_recorded_data_bodies_pass_whole(story, shape, _caller_name, caller):
    """The fourteen recorded forms pass: the body is data the shell never
    runs, and a refused command's text inside it moves nothing (r2
    (T4)(ii)). Where the story project's own wall answers as today, the
    refusal is the wall's own code and no here-document refusal."""
    opener = _RECORDED[shape]
    word = re.search(r"<<'([A-Za-z_][A-Za-z0-9_]*)", opener).group(1)
    command = opener + _DATA_BODY + word + "\necho after\n"
    code, _out, err = _fire(story, command, caller)
    assert "opaque_heredoc" not in err, (shape, caller, err)
    wall = _TODAY_WALL.get(shape)
    if wall is None or caller is None:
        assert code == 0, (shape, caller, code, err)
    else:
        assert code == 0 or wall in err, (shape, caller, code, err)


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
def test_a_shell_body_is_judged(story, _caller_name, caller):
    """A shell reader's here-document body is the commands the shell runs:
    the merge guard judges it as it judges the command typed alone."""
    _blocking(story, f"bash <<'EOF'\n{_SMUG_PUSH}\nEOF\n", caller,
              "bash-git/")


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
@pytest.mark.parametrize("command, _tag", _ROUND_COMMANDS)
def test_data_line_behind_a_comments_backslash_passes(
        story, command, _tag, _caller_name, caller):
    """The data line behind a comment's backslash is data: the shells
    write it to the file and run nothing, whatever refused command's text
    rides as the data line (C2-1's cell: the five commands of the round
    are the data line, red on the last mark for every one of them, passed
    by the base and by this pass)."""
    _allowing(story,
              "cat <<'EOF' > notes.txt # draft \\\n" + command
              + "\nEOF\necho after\n",
              caller)


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
def test_the_message_way_is_answered_as_today(story, _caller_name, caller):
    """The one way to type a commit's message the refusal names — the text
    itself inside one pair of quotes behind ``-m``, over as many lines as
    it has, no substitution, no here-document — draws no here-document
    refusal, and the merge guard answers for the commit as it answers for
    the one-line message typed on the same branch (the director's term
    (7)): a commit on the guarded branch is refused by its own code, which
    is today's answer and no loss the grammar adds."""
    message = ("git commit -m 'subject line\n\n"
               "Body paragraph with its own words.\n\n"
               "Trailers: a line at the end.'\n")
    code, _out, err = _fire(story, message, caller)
    assert "opaque_heredoc" not in err, (caller, err)
    _control, _out2, control_err = _fire(story, "git commit -m x\n", caller)
    today = _codes(control_err)
    multiline = _codes(err)
    assert multiline == today, (caller, multiline, today)


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
def test_the_multiline_message_commits_in_the_worktree(
        story, story_worktree, _caller_name, caller):
    """The one way to type a commit's message — three paragraphs inside
    one pair of quotes behind ``-m``, no substitution, no here-document —
    commits from the story worktree, exit 0, for every caller (r2-C1-4:
    the way is shown passing where the work is judged as a person's
    ordinary work)."""
    message = ("git commit -m 'subject line\n\n"
               "Body paragraph with its own words.\n\n"
               "Trailers: a line at the end.'\n")
    _allowing(story, message, caller, cwd=story_worktree)


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
def test_the_join_way_passes(story, story_worktree, _caller_name, caller):
    """The way the refusal names for a reason that stands before the
    ``<<`` itself — the command typed up to the opener on one line, the
    continued line joined, nothing the reason names left outside quotes
    (r2-C1-4) — passes for every caller. The refused spelling, measured on
    the round's mark, is the continuation behind ``uv run --no-project``;
    the way joins it."""
    _allowing(story,
              "uv run --no-project python - <<'PY'\nprint(1)\nPY\n"
              "echo after\n",
              caller, cwd=story_worktree)


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
def test_the_quoted_end_word_way_passes(story, _caller_name, caller):
    """The other way the refusal names — the end word a name wholly inside
    one pair of quotes on a plain line, the end word alone on its line —
    is judged as today."""
    _allowing(story, "cat <<'EOF'\nx\nEOF\necho after\n", caller)


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
def test_the_write_tool_way_passes(story, _caller_name, caller):
    """The Write tool for a file's content: a here-document typed into a
    file is text, no command, and the write walls judge it as they judge
    any write. The writers' wall answers its own question — where the write
    may land — as today, and no here-document refusal joins it."""
    code, _out, err = _fire(
        story, None, caller, payload_name="PreToolUse/gate-guard-write.json",
        tool_input={"file_path": str(Path(story) / "notes.md"),
                    "content": "cat <<'EOF'\nx\nEOF\n"})
    assert "opaque_heredoc" not in err, (caller, err)
    assert code == 0 or "write-scopes/story_only" in err, (caller, err)


# --- the strict differential (r2 (T4)(iii)) --------------------------------------

# An independent reading of the closed grammar for the differential's
# filter, retyped from the report's measure
# (.check/co-final-product-375-report/tools/g375.py): deliberately NOT the
# product's reader. The generator admits a command when THIS reading
# keeps it inside the grammar with a here-document in it, and the
# product's reader stays the thing compared — a break that narrows the
# product's reading leaves its own commands in the play and turns the
# differential red, where a filter on the product's own reading would
# remove them and pass (r2-C1-3).
_FILTER_NAME = r"[A-Za-z_][A-Za-z0-9_]*"
_FILTER_OPEN = re.compile(
    "<<(-?)[ \\t]*(?:(" + _FILTER_NAME + r")|'(" + _FILTER_NAME
    + r")'|\"(" + _FILTER_NAME + r")\")(?=[ \\t;|&)<>]|$)")
_FILTER_LONE = re.compile(r"(?<!<)<<(?!<)")
_FILTER_PLAIN = re.compile(r"\$\([A-Za-z0-9 _./:=+%@,-]*\)")
_FILTER_BRACE = re.compile(r"\$\{[A-Za-z_][A-Za-z0-9_]*\}")
_FILTER_BARE_BODY = re.compile(
    r"[`\\]|\$\(|\$\[|\$\{(?![A-Za-z_][A-Za-z0-9_]*\})")
_FILTER_BANNED = ("$[", "$'", "((", "[[", "<(", ">(")


def _filter_scan(line, state, start=0):
    """One line of the independent reading, character by character: the
    openers of the line, the place the text leaves the grammar at, and the
    quote open at the line's end."""
    i, size, ops = start, len(line), []
    while i < size:
        ch = line[i]
        if state == "'":
            close = line.find("'", i)
            if close < 0:
                return ops, None, state
            i = close + 1
            state = None
            continue
        if ch == "\\":
            return ops, (i, "a backslash"), state
        if ch == "`":
            return ops, (i, "a backquote"), state
        if ch == "\r":
            return ops, (i, "a carriage return"), state
        if ch == "$":
            if line.startswith("$(", i):
                plain = _FILTER_PLAIN.match(line, i)
                if not plain:
                    return ops, (i, "a substitution not plain"), state
                i = plain.end()
                continue
            if line.startswith("${", i):
                brace = _FILTER_BRACE.match(line, i)
                if not brace:
                    return ops, (i, "a brace not a name"), state
                i = brace.end()
                continue
            if line.startswith("$[", i):
                return ops, (i, "a dollar bracket"), state
            if state is None and line[i + 1:i + 2] in ("'", '"'):
                return ops, (i, "a dollar quote"), state
            i += 1
            continue
        if state == '"':
            if ch == '"':
                state = None
            i += 1
            continue
        if ch == "'":
            state = "'"
            i += 1
            continue
        if ch == '"':
            state = '"'
            i += 1
            continue
        if ch == "#":
            if i == 0 or line[i - 1] in " \t":
                return ops, None, state
            return ops, (i, "a hash in a word"), state
        banned_hit = None
        for banned in _FILTER_BANNED:
            if line.startswith(banned, i):
                banned_hit = banned
                break
        if banned_hit:
            return ops, (i, "a banned span"), state
        if ch == "<" and line.startswith("<<", i):
            run = i
            while run < size and line[run] == "<":
                run += 1
            if run - i >= 3:
                i = run
                continue
            opener = _FILTER_OPEN.match(line, i)
            if not opener:
                return ops, (i, "an opener word not a name"), state
            ops.append((opener.group(1) == "-",
                        opener.group(2) or opener.group(3)
                        or opener.group(4),
                        opener.group(2) is None))
            i = opener.end()
            continue
        i += 1
    return ops, None, state


def _inside_grammar(text):
    """The differential's filter: whether the independent reading keeps
    the text inside the closed grammar with at least one here-document in
    it."""
    lines = text.split("\n")
    index, state, openers = 0, None, 0
    while index < len(lines):
        ops, lost, state = _filter_scan(lines[index], state)
        if lost:
            return False
        if ops and state is not None:
            return False
        index += 1
        openers += len(ops)
        for dash, word, quoted in ops:
            ended = False
            while index < len(lines):
                line = lines[index]
                if (line.lstrip("\t") if dash else line) == word:
                    index += 1
                    ended = True
                    break
                if not dash and line.lstrip("\t") == word:
                    return False
                if not quoted and _FILTER_BARE_BODY.search(line):
                    return False
                index += 1
            if not ended:
                return False
    return openers > 0


_MARK = re.compile(r"echo M(\d+) >&2")
_WORDS = ["EOF", "A", "END_1", "x", "1", "EOF2", "PY", "B", "_", "eof"]
_DASH = Path("/bin/dash")
_BASH = Path("/bin/bash")


def _generate(count, seed):
    """Commands made inside the closed grammar, markers of ``echo`` alone
    on command lines and in bodies (the measure tools/strict375.py's
    generator; 3,000 commands on the seed there, 300 here)."""
    import random
    rnd = random.Random(seed)
    rows = []
    while len(rows) < count:
        m = [0]

        def marker():
            m[0] += 1
            return f"echo M{m[0]} >&2"

        lines = []
        for _ in range(rnd.randint(1, 5)):
            kind = rnd.random()
            if kind < 0.22:
                lines.append(rnd.choice([
                    "", "true && ", "true; ",
                    "echo \"a b\" 'c d' >/dev/null; ", "x=${HOME}; ",
                    "( true ); ", "{ true; }; "]) + marker())
                continue
            if 0.30 <= kind < 0.36:
                q = rnd.choice(["'", '"'])
                w = rnd.choice(_WORDS)
                lines.extend([
                    f"echo {q}a",
                    rnd.choice([f"cat <<{w}", f"cat <<'{w}'",
                                "# not a comment", w]),
                    f"b{q} >/dev/null"])
                continue
            if kind < 0.30:
                lines.append(rnd.choice([
                    "# a note, it's one", '# "', "true # ' <<EOF",
                    'echo "<<EOF" >/dev/null', "echo '<<EOF' >/dev/null",
                    'echo "<<<" >/dev/null']))
                continue
            ops = []
            for _o in range(1 if rnd.random() < 0.75 else rnd.randint(2, 3)):
                w = rnd.choice(_WORDS)
                dash = rnd.random() < 0.3
                q = rnd.choice(["", "'", '"'])
                sp = rnd.choice(["", "", " ", "\t"])
                ops.append(
                    (w, dash, q,
                     f"<<{'-' if dash else ''}{sp}{q}{w}{q}"))
            shape = rnd.random()
            if shape < 0.15:
                opener = "; ".join("cat " + o[3] for o in ops)
            elif shape < 0.25 and len(ops) == 1:
                opener = rnd.choice([
                    "(cat {})", "{{ cat {}; }}",
                    "if true; then cat {}; fi", "true | cat {}",
                    "cat 0{}", "cat {}>out.txt", "cat {}&",
                    "while read l; do true; done {}", "cat {} 2>/dev/null",
                    "echo \"q\" | cat {} | cat"]).format(ops[0][3])
            else:
                opener = "cat " + " ".join(o[3] for o in ops)
            prefix = rnd.choice([
                "", "", "true && ", "true; ",
                "echo \"it\" 'is' >/dev/null; ", "x=$(echo a); ",
                "echo \"$(echo a) ${HOME}\" >/dev/null; "])
            opener = prefix + opener + (
                rnd.choice(["", " # note", " # it's"])
                if opener.endswith("&") else
                rnd.choice(["", "", "", " # note", " # it's",
                            "; " + marker(), " && true", " || true"]))
            lines.append(opener)
            for (w, dash, q, _t) in ops:
                for _b in range(rnd.randint(0, 4)):
                    c = rnd.random()
                    if c < 0.2:
                        lines.append(f"b{rnd.randint(0, 9)}")
                    elif c < 0.42:
                        lines.append(marker())
                    elif c < 0.5:
                        lines.append(w + " ")
                    elif c < 0.58:
                        lines.append(" " + w)
                    elif c < 0.64:
                        lines.append(w + "X")
                    elif c < 0.7:
                        lines.append(
                            ("\t" + w + "Y") if not dash else ("\t " + w))
                    elif c < 0.76:
                        lines.append("")
                    elif c < 0.84:
                        lines.append("it's a <<" + w + " \"line")
                    elif c < 0.9:
                        lines.append("cat <<'" + rnd.choice(_WORDS) + "'")
                    elif q:
                        lines.append(rnd.choice([
                            "$(" + marker() + ")", "`" + marker() + "`",
                            "a \\", "\\", "${x:-$(" + marker() + ")}",
                            w + "\\"]))
                    else:
                        lines.append(rnd.choice(
                            ["plain words; and | signs",
                             "v=$HOME ${HOME} $1 $? end"]))
                lines.append(("\t" * rnd.randint(0, 2) if dash else "") + w)
        if rnd.random() < 0.6:
            lines.append(marker())
        text = "\n".join(lines)
        if not _inside_grammar(text):
            continue  # outside the grammar by the independent reading
        rows.append({"id": f"s{len(rows)}", "command": text})
    return rows


def _marker_set(text):
    found = set()
    for line in text.splitlines():
        if line.startswith("#"):
            continue
        found.update(int(x) for x in _MARK.findall(line.split(" # ")[0]))
    return found


@pytest.mark.skipif(not (_DASH.exists() and _BASH.exists()),
                    reason="the differential plays /bin/dash and /bin/bash")
def test_strict_differential_inside_the_grammar(tmp_path):
    """Commands the grammar reads as its own, played by /bin/dash and
    /bin/bash beside the grammar's own command lines and the reader's
    cleaned text: FOUR SETS EQUAL for every command, not a subset either
    way — a body read as commands opens a here-document the shells never
    see (r2 (T4)(iii), the frames t01 and t02). Made from the measure
    tools/strict375.py (3,000 commands on seed 3754, equal in all on the
    base and both marks); this line plays 300 on the same seed. The
    generator is filtered by the independent reading above, never by the
    product's reader (r2-C1-3): the product's reader stays the thing
    compared."""
    play = tmp_path / "w"
    play.mkdir()
    script = play / "frame.sh"
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "LC_ALL": "C"}
    for row in _generate(300, 3754):
        text = row["command"]
        script.write_text(text + "\n")
        run_sets = {}
        for sh in (_DASH, _BASH):
            played = subprocess.run(
                [str(sh), str(script)], cwd=str(play), env=env,
                stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
            run_sets[sh.name] = set(
                int(x) for x in
                re.findall(r"^M(\d+)$", played.stderr.decode(), re.M))
        _reason, bodies = shell._heredoc_grammar_read(text)
        lines = text.split("\n")
        grammar_set = set()
        for index, line in enumerate(lines):
            if index in bodies:
                continue
            grammar_set.update(
                int(x) for x in
                _MARK.findall(
                    line.split(" # ")[0] if not line.startswith("#") else ""))
        cut_set = set(
            int(x) for x in _MARK.findall(shell._cut_heredocs(text)[0]))
        assert run_sets["dash"] == run_sets["bash"], (
            "the shells disagree", row["id"], text)
        assert run_sets["dash"] == grammar_set, (
            "the grammar and the shells disagree", row["id"], text,
            sorted(run_sets["dash"]), sorted(grammar_set))
        assert run_sets["dash"] == cut_set, (
            "the reader and the shells disagree", row["id"], text,
            sorted(run_sets["dash"]), sorted(cut_set))
