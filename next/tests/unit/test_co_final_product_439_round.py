"""The close-out round co-final-product-439: the message form for commands
named one by one (ORCH-2029), held to the list's option words and to the
opener line's own reading in the unit's second ruled pass (the rulings
(T1) and (T3)), the arm's sentences brought level (ORCH-2191, the rest of
co-final-product-375-r2-C1-4), and the reader's reason for an arithmetic
span that hides the shift's own two characters. The merge guard's span
matcher and its quote walk left whole in the second pass (the ruling (H2)):
the guard walks every inner as on the base, and the quoted message with a
backticked push stays refused by the push rule as on the base, held by
tests/hooks/test_merge_guard.py
::test_commit_message_punctuation_is_message_text.

Every product line the round changes is held by a test here or in the
files of the unit's own round (tests/unit/test_co_final_product_375_round.py,
tests/hooks/test_merge_guard.py), and by a row of one of the two tables
the round keeps (tests/unit/co_final_product_439_breaks.json,
tests/unit/co_final_product_375_breaks.json). The message form's base
refusals were measured through the real hook entry: the kept answers of
co-final-product-375's last mark (.check/co-final-product-375-r3-report,
d-ways-m2.json, d-c12-m2.json) hold the form's cells refused with
``merge-guard/opaque_heredoc``, and the measure made again on this round's
base answers cell for cell as the kept answers do (21,815 recorded cells,
0 moves)."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

from tests.hooks import rule_projects
from tests.hooks.runner_helpers import run_hook
from tests.hooks.test_runner import base_env
from vsdd.hooks import shell
from vsdd.hooks.model import RuleEntry
from vsdd.rules import merge_guard

_COMMIT_FORM = 'git commit -m "$(cat <<\'MSG\'\nfix: the branch selector\nMSG\n)"\n'

_HEREDOC_ALONE_WANT = ("a `<<` that is no here-document opener of the "
                       "command's own top level (")


# --- the message form in the grammar (ORCH-2029) ------------------------------

_RULED_FORMS = (
    ("git-commit-m", 'git commit -m "$(cat <<\'MSG\'\nhi\nMSG\n)"\n'),
    ("git-commit-message",
     'git commit --message "$(cat <<\'MSG\'\nhi\nMSG\n)"\n'),
    ("git-commit-attached",
     'git commit --message="$(cat <<\'MSG\'\nhi\nMSG\n)"\n'),
    ("git-commit-options-beside",
     'git commit -a --signoff -m "$(cat <<\'MSG\'\nhi\nMSG\n)"\n'),
    ("gh-pr-create", 'gh pr create --body "$(cat <<\'B\'\ntext\nB\n)"\n'),
    ("gh-pr-edit", 'gh pr edit 7 --body "$(cat <<\'B\'\ntext\nB\n)"\n'),
    ("gh-issue-create",
     'gh issue create --title t --body "$(cat <<\'B\'\ntext\nB\n)"\n'),
    ("gh-issue-comment",
     'gh issue comment 7 --body "$(cat <<\'B\'\ntext\nB\n)"\n'),
    ("gh-pr-comment", 'gh pr comment 7 --body "$(cat <<\'B\'\ntext\nB\n)"\n'),
    ("gh-pr-create-quoted-title",
     'gh pr create --title "the pr title" --body "$(cat <<\'EOF\'\n'
     "## Summary\nx\nEOF\n)\"\n"),
    ("tail-after-the-form",
     'git commit -m "$(cat <<\'MSG\'\nhi\nMSG\n)" && echo done\n'),
)

_NEAR_MISSES = (
    ("second-heredoc",
     'cat <<\'A\'\nx\nA\ngit commit -m "$(cat <<\'M\'\nhi\nM\n)"\n'),
    ("unquoted-end-word", 'git commit -m "$(cat <<MSG\nhi\nMSG\n)"\n'),
    ("another-command-than-cat",
     'git commit -m "$(wc <<\'M\'\nhi\nM\n)"\n'),
    ("pipe-inside-the-substitution",
     'git commit -m "$(cat <<\'M\' | tr a b\nhi\nM\n)"\n'),
    ("value-not-whole", 'git commit -m "$(cat <<\'M\'\nhi\nM\n)x"\n'),
    ("value-glued-after-the-quote",
     'git commit -m "$(cat <<\'M\'\nhi\nM\n)"x"\n'),
    ("value-not-in-quotes", 'git commit -m $(cat <<\'M\'\nhi\nM\n)\n'),
    ("not-a-ruled-command", 'echo -m "$(cat <<\'M\'\nhi\nM\n)"\n'),
    ("short-bundle", 'git commit -am "$(cat <<\'M\'\nhi\nM\n)"\n'),
    ("value-not-in-quotes-double-option",
     'git commit -m -m "$(cat <<\'M\'\nhi\nM\n)"\n'),
    ("redirect-inside-the-substitution",
     'git commit -m "$(cat <<\'M\' >f\nhi\nM\n)"\n'),
    ("option-in-the-substitution",
     'git commit -m "$(cat -n <<\'M\'\nhi\nM\n)"\n'),
    ("middle-word-with-the-two-characters",
     'git commit -a \'a<<b\' -m "$(cat <<\'M\'\nhi\nM\n)"\n'),
    ("value-not-in-double-quotes",
     'git commit -m \'$(cat <<\'M\'\nhi\nM\n)"\n'),
    ("closer-without-the-value-quote",
     'git commit -m "$(cat <<\'M\'\nhi\nM\n)\n'),
    ("value-open-by-no-quote",
     'git commit -m $(cat <<\'M\'\nhi\nM\n)"\n'),
    ("host-command-with-the-commits-option-word",
     'gh pr create -m "$(cat <<\'B\'\nx\nB\n)"\n'),
    ("commit-with-the-host-option-word",
     'git commit --body "$(cat <<\'M\'\nx\nM\n)"\n'),
    ("quoted-title-holds-the-two-characters",
     'gh pr create --title "a<<b" --body "$(cat <<\'B\'\nx\nB\n)"\n'),
    # the third ruled pass's three near misses (the ruling (N2)): each a
    # kept form with one condition of the opener line's grammar taken away
    ("separator-in-the-head",
     'git commit && true -m "$(cat <<\'MSG\'\nhi\nMSG\n)"\n'),
    ("title-quote-left-open-in-the-head",
     'gh pr create --title "the pr title --body "$(cat <<\'EOF\'\n'
     "## Summary\nx\nEOF\n)\"\n"),
    ("quote-left-open-by-an-earlier-line",
     'echo "one\ngit commit -m "$(cat <<\'MSG\'\nfix: the branch selector\n'
     'MSG\n)"\n'),
)


def test_the_substitutions_shape_is_the_cats_own():
    """The form's reader answers none for a substitution that carries an
    option of its own or a redirection behind the end word (ORCH-2029's
    ruling; the grammar's own message match rides beside it — the 375
    table's row cfp375-r2-arm-message-reason): each spelling read here
    stands behind a grammar reason the arm's message way does not
    heal."""
    assert shell._message_form_read(
        'git commit -m "$(cat -n <<\'M\'\nhi\nM\n)"\n') is None
    assert shell._message_form_read(
        'git commit -m "$(cat <<\'M\' >f\nhi\nM\n)"\n') is None


def test_the_ruled_message_forms_are_read():
    """Each ruled form is inside the rule: the typed text leaves it not
    (ORCH-2029; red on the round's base, where the same texts answer
    ``at line 1: an opener inside a substitution before a `<<```)."""
    for name, text in _RULED_FORMS:
        assert shell._heredoc_typed_alone(text) == "", (name, text)


def test_the_message_bodies_are_the_bodies():
    """The form's bodies are the lines between the opener's line and the
    end line, the end line among them as the grammar's reader holds its
    bodies, and the opener's line is the form's to excuse in its
    substitution alone: a `<<` in the message's body is refused as a
    body's `<<` is, and the form's own opener is no lone `<<`
    (ORCH-2029). The reader also answers the opener's line and the line
    that closes the substitution, whose `)"` are the form's own (the
    finding co-final-product-439-C1-2)."""
    text = 'git commit -m "$(cat <<\'MSG\'\na << b\nMSG\n)"\n'
    assert shell._heredoc_typed_alone(text) == \
        "at line 2: a `<<` inside a here-document's body"
    bodies, opener_at, closer_at, _head = shell._message_form_read(text)
    assert bodies == frozenset({1, 2}), (bodies, opener_at, closer_at)
    assert opener_at == 0, (bodies, opener_at, closer_at)
    assert closer_at == 3, (bodies, opener_at, closer_at)


def test_the_near_misses_stay_refused():
    """Everything the ruling's list leaves out stays refused (ORCH-2029):
    a second here-document, an unquoted end word, another command than
    ``cat``, a pipe inside the substitution, a value that is not the
    substitution alone, a value not inside one pair of double quotes, a
    command off the list, a short bundle (the list's option words are
    ``-m``, ``--message``, ``--body`` and their attached forms); and the
    third ruled pass's three near misses — a separator word standing in
    the head, a title's closing quote left out in the head, a quote left
    open by a line before the form."""
    for name, text in _NEAR_MISSES:
        assert shell._heredoc_typed_alone(text), (name, text)


_MESSAGE_FORM_HOOK_ROW = RuleEntry(
    id="merge-guard",
    on=(("PreToolUse", ("Bash",)),),
    kind="gate",
    fail="closed",
    summary="fixture row for the merge-guard tests",
)


def test_the_third_pass_near_misses_at_the_reader_and_the_hook(tmp_path):
    """The third ruled pass's three near misses, at the reader and through
    the real hook as the round's hook tests play their cells (the ruling
    (N2)): each is a kept form with one condition of the opener line's
    grammar taken away — a separator word standing in the head, the
    title's closing quote left out, a quote left open by a line before the
    form — the reader answers no form for it, and the hook refuses it with
    the here-document's own code."""
    p = rule_projects.story_project(tmp_path)
    for name, text in _NEAR_MISSES[-3:]:
        assert shell._message_form_read(text) is None, (name, text)
        payload = {
            "hook_event_name": "PreToolUse",
            "tool_name": "Bash",
            "session_id": "sess-cfp439-r3",
            "agent_type": "vsdd-factory:implementer",
            "cwd": str(p.worktree),
            "tool_input": {"command": text},
        }
        code, _out, err = run_hook(payload, "gate",
                                   entries=(_MESSAGE_FORM_HOOK_ROW,),
                                   env=base_env(p.root))
        assert code == 10, (name, code, err)
        assert "merge-guard/opaque_heredoc" in err, (name, err)


def test_the_message_form_pairs_as_the_shells_pair(tmp_path):
    """The strict differential's rows for the list's forms (ORCH-2029,
    measured as the unit's kept tools/strict375.py measures its list):
    /bin/dash and /bin/bash run the form's own command line and trail the
    form's body as data, and the reader pairs the same body — the marker
    sets are equal four ways. A marker rides a BODY line of the form,
    which neither shell runs and the reader keeps as the body, beside the
    markers the script writes after it; the stand-in git and gh of the
    play stand first on the play's own PATH, in place of the real
    programs."""
    dash = Path("/bin/dash")
    bash = Path("/bin/bash")
    if not (dash.exists() and bash.exists()):
        pytest.skip("the differential plays /bin/dash and /bin/bash")
    standins = tmp_path / "standins"
    standins.mkdir()
    for program in ("git", "gh"):
        stand_in = standins / program
        stand_in.write_text("#!/bin/sh\necho STANDIN >&2\nexit 0\n",
                            encoding="utf-8")
        stand_in.chmod(0o755)
    env = {"PATH": f"{standins}:/usr/bin:/bin", "HOME": str(tmp_path),
           "LC_ALL": "C"}
    marker = re.compile(r"echo M(\d+) >&2")
    for name, text in _RULED_FORMS:
        lines = text.split("\n")
        body_marked = "\n".join(
            lines[:1] + ["echo M3 >&2"] + lines[1:])
        script = tmp_path / "frame.sh"
        script.write_text(body_marked + "echo M1 >&2\necho M2 >&2\n",
                          encoding="utf-8")
        sets = {}
        for sh in (dash, bash):
            played = subprocess.run(
                [str(sh), str(script)], cwd=str(tmp_path), env=env,
                stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
            markers = re.findall(r"^M(\d+)$", played.stderr.decode(), re.M)
            sets[sh.name] = sorted(int(x) for x in markers)
        assert sets["dash"] == sets["bash"] == [1, 2], (name, sets)
        played_text = body_marked + "echo M1 >&2\necho M2 >&2\n"
        healed = shell._message_form_read(played_text)
        assert healed is not None, (name, healed)
        bodies, _opener_at, _closer_at, _head = healed
        command_lines = sorted(set(
            int(x) for index, line in enumerate(played_text.split("\n"))
            for x in marker.findall(line) if index not in bodies))
        assert command_lines == [1, 2], (name, command_lines)
        # the reader keeps the body's marker as data and the command
        # lines' markers as commands, and the form passes whole: nothing
        # a shell runs is data for the reader, nothing the reader holds
        # as a command is data for a shell
        assert shell._heredoc_typed_alone(played_text) == "", name
        body_markers = sorted(set(
            int(x) for index, line in enumerate(played_text.split("\n"))
            for x in marker.findall(line) if index in bodies))
        assert body_markers == [3], (name, body_markers)


def test_the_forms_conditions_hold_one_by_one():
    """Each condition of the form's reader is held by its own near miss
    (the ruling (T3) on ORCH-2029): the middle of the opener's line is
    read by the three views like any other line, so a middle that holds
    the two characters — quoted or not — keeps the text refused, while a
    quoted value of another option stands as the typed-text rule reads
    it."""
    bare = 'git commit -a a<<b -m "$(cat <<\'M\'\nhi\nM\n)"\n'
    assert shell._heredoc_typed_alone(bare) == \
        "at line 1: an opener inside a substitution on an opener's line", bare
    quoted = 'git commit -a \'a<<b\' -m "$(cat <<\'M\'\nhi\nM\n)"\n'
    assert shell._heredoc_typed_alone(quoted) == (
        _HEREDOC_ALONE_WANT + "as typed)"), quoted
    # a quoted value of another option is no refusal: the pass row's own
    assert shell._heredoc_typed_alone(
        'gh pr create --title "the pr title" --body "$(cat <<\'EOF\'\n'
        "## Summary\nx\nEOF\n)\"\n") == ""


def test_the_value_quote_opens_the_form():
    """The value's own double quote is the form's: the substitution read
    behind a single-quoted value is no form of the list (ORCH-2029), and
    the reader declines it on the quote alone. The typed text keeps the
    grammar's silence and the views' refusal whatever the reader answers,
    so the reader's own answer is asserted beside the refusal."""
    text = 'git commit -m \'$(cat <<\'M\'\nhi\nM\n)"\n'
    assert shell._message_form_read(text) is None
    assert shell._heredoc_typed_alone(text), text


def test_the_closer_keeps_the_value_quote():
    """The line that closes the substitution begins with the value's
    closing quote: a closer of a bare ``)`` is no form of the list
    (ORCH-2029)."""
    text = 'git commit -m "$(cat <<\'M\'\nhi\nM\n)\n'
    assert shell._heredoc_typed_alone(text), text


def test_the_heal_is_bound_to_the_openers_own_reason():
    """The form is given back only where the grammar's reason is the
    opener-inside-a-substitution reason at the form's own opener line (the
    finding co-final-product-439-C1-2): a backquote on the line before the
    form, and a continued line before it, keep their own reasons."""
    backquoted = 'echo `bad` here\ngit commit -m "$(cat <<\'M\'\nhi\nM\n)"\n'
    assert shell._heredoc_typed_alone(backquoted) == \
        "at line 1: a backquote before a `<<`", backquoted
    continued = 'echo one \\\n"$(cat <<\'M\'\nhi\nM\n)"\n'
    assert shell._heredoc_typed_alone(continued) == \
        "at line 1: a backslash before a `<<`", continued


def test_the_closers_tail_is_walked_like_any_other_line():
    """The line that closes the substitution is no empty line to the three
    views: its tail behind ``)"`` is walked like any other line (the
    finding co-final-product-439-C1-2), so a lone ``<<`` the tail holds
    only once the quote characters are taken away is refused in the view
    that shows it. A tail that holds the two characters as typed keeps the
    base's own refusal."""
    spliced = 'git commit -m "$(cat <<\'M\'\nhi\nM\n)" \'<\'\'<x\'\n'
    assert shell._heredoc_typed_alone(spliced) == (
        _HEREDOC_ALONE_WANT
        + "with the continued lines joined and the quote characters "
        "taken away)"), spliced
    as_typed = 'git commit -m "$(cat <<\'M\'\nhi\nM\n)" << y\n'
    assert shell._heredoc_typed_alone(as_typed) == \
        "at line 1: an opener inside a substitution before a `<<`", as_typed


# --- the span matcher's quote walk: the gate left whole in the
# second ruled pass (the ruling (H2)); the base's answer — the quoted
# message with a backticked push refused by the push rule — is held by
# tests/hooks/test_merge_guard.py
# ::test_commit_message_punctuation_is_message_text -------------


# --- the arm's sentences (ORCH-2191, co-final-product-375-r2-C1-4) ------------

def _arm_fix(text: str) -> str:
    command = shell.parse(text, "/proj")
    block = merge_guard._heredoc_grammar_block(
        type("Ctx", (), {"command": command})())
    return block.fix if block else ""


def test_the_message_kind_is_the_options_own():
    """The message kind is read from the option the substitution is the
    value of (co-final-product-375-r2-C1-4 (2); the rider's list): a short
    bundle that ends in the message letter, ``--body``, ``-b`` and their
    attached forms answer the message's way; a substitution that is no
    message names the file ways."""
    cells = (
        ('git commit -am "$(cat <<\'M\'\nx\nM\n)e"', True),
        ('git commit -m "$(cat <<\'M\'\nx\nM\n)e"', True),
        ('git commit -m"$(cat <<\'M\'\nx\nM\n)e"', True),
        ('git commit --message "$(cat <<\'M\'\nx\nM\n)e"', True),
        ('git commit --message="$(cat <<\'M\'\nx\nM\n)e"', True),
        ('gh pr create --body "$(cat <<\'B\'\nx\nB\n)e"', True),
        ('gh pr create --body="$(cat <<\'B\'\nx\nB\n)e"', True),
        ('gh pr create -b "$(cat <<\'B\'\nx\nB\n)e"', True),
        ("x=$(cat <<'E'\nv\nE\n)", False),
        ("echo -m extra \"$(cat <<'M'\nx\nM\n)p\"", False),
        # an attached value answers behind the two attached message options
        # alone: an attached title option whose value begins with the
        # substitution names the file ways (co-final-product-375-r2-C1-4
        # (3), the one cell of (N2), typed to the entry's letter)
        ('gh pr create --title="$(cat <<\'T\'\nx\nT\n)"', False),
    )
    for text, message in cells:
        fix = _arm_fix(text)
        assert ("behind -m (or --body)" in fix) is message, (text, fix)


def test_the_multiplication_is_named_for_its_own_span():
    """The multiplication is named only where the shift's own two
    characters are the ones the reason points at and the typed text's only
    `<<` (ORCH-2191): the q12 frame's shift alone names it, a span beside
    a here-document in the same command names the span's own Bash call —
    the span in one call and the here-document in another — and a
    substitution's span and the other spans name the cure that holds
    whatever stands beside it, the Write tool."""
    fix = _arm_fix("echo $((1 << 4))\ncat <<EOF\nx\nEOF\n")
    assert "arithmetic shift as a multiplication" not in fix, fix
    assert "the span in one call and the here-document in another" in fix, \
        fix
    fix = _arm_fix("echo $[1 << 2]\n")
    assert "arithmetic shift as a multiplication" in fix, fix
    # the shift alone is told the multiplication exactly once
    # (co-final-product-439-C2-1)
    assert fix.count("multiplication") == 1, fix
    for text in ("echo $((1 * 16))\ncat <<EOF\nx\nEOF\n",
                 "echo $(x;y)\ncat <<EOF\nx\nEOF\n",
                 "diff <(true) /dev/null\ncat <<EOF\nx\nEOF\n",
                 "echo ${x:-y}\ncat <<EOF\nx\nEOF\n"):
        fix = _arm_fix(text)
        assert "arithmetic shift as a multiplication" not in fix, (text, fix)
        assert "Write tool" in fix, (text, fix)
        assert "the span in one call and the here-document in another" \
            in fix, (text, fix)


def test_the_span_marks_name_the_file_ways():
    """Each span the grammar reads nowhere names the file ways, the
    command's own file option among them (co-final-product-375-r2-C1-4
    (b); the finding's round): the report's kept frames dollar-bracket,
    dollar-quote, double-paren, double-bracket and out-proc-substitution
    answer the file ways' sentence, each mark held by its own row. The
    report's carriage-return frame is typed to the letter of the kept
    REASON_FRAMES row, whose carriage return stands behind the end word,
    so its own reason is the end word's and its way the end word's; the
    carriage return's mark, where it stands glued mid-line, keeps its own
    frame beside them, and its file ways (the finding
    co-final-product-375-r2-C1-4 (b) (ii): the docstring true)."""
    frames = (
        ("dollar-bracket", "echo $[1]\ncat <<EOF\nx\nEOF\n", "a $["),
        ("dollar-quote", "echo $'x'\ncat <<EOF\nx\nEOF\n", "a $'"),
        ("double-paren", "(( x ))\ncat <<EOF\nx\nEOF\n", "a (("),
        ("double-bracket", "[[ -n x ]]\ncat <<EOF\nx\nEOF\n", "a [["),
        ("out-proc-substitution", "true >(:)\ncat <<EOF\nx\nEOF\n", "a >("),
    )
    for name, text, mark in frames:
        reason, _bodies = shell._heredoc_grammar_read(text)
        assert mark in reason, (name, mark, reason)
        fix = _arm_fix(text)
        assert "Write tool" in fix, (name, fix)
        assert "(-F, --body-file)" in fix, (name, fix)
    reason, _bodies = shell._heredoc_grammar_read("cat <<EOF\r\nx\r\nEOF\r\n")
    assert "an opener whose end word" in reason, reason
    fix = _arm_fix("cat <<EOF\r\nx\r\nEOF\r\n")
    assert "wholly inside one pair of quotes" in fix, fix
    reason, _bodies = shell._heredoc_grammar_read(
        "echo x\ry\ncat <<EOF\nx\nEOF\n")
    assert "a carriage return" in reason, reason
    fix = _arm_fix("echo x\ry\ncat <<EOF\nx\nEOF\n")
    assert "Write tool" in fix, fix
    assert "(-F, --body-file)" in fix, fix


def test_the_arithmetic_span_reason_is_the_shifts():
    """An arithmetic span that hides the shift's own two characters has its
    reason: the reader names it before any substitution's reason, and the
    command stays refused as the base refuses it."""
    reason, _bodies = shell._heredoc_grammar_read(
        "echo $((1 << 4))\ncat <<EOF\nx\nEOF\n")
    assert reason == "at line 1: an arithmetic span before a `<<`", reason
    reason, _bodies = shell._heredoc_grammar_read(
        "(( x << 2 ))\ncat <<EOF\nx\nEOF\n")
    assert reason == "at line 1: an arithmetic span before a `<<`", reason
    # a bare shift keeps the base's own refusal (the price, r3); the
    # multiplication twin has no shift and passes
    assert shell._heredoc_typed_alone("echo $((1 << 4))\n"), "refused"
    assert shell._heredoc_typed_alone("echo $((1 * 16))\n") == "", "twin"
    reason, _bodies = shell._heredoc_grammar_read(
        "echo $((1 * 16))\ncat <<EOF\nx\nEOF\n")
    assert reason == "at line 1: a substitution that is not of plain " \
        "characters before a `<<`", reason
