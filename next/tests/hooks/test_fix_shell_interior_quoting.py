"""ORCH-541: the reader's three interiors read as command texts, quoting kept.

The reader (:mod:`vsdd.hooks.shell`) parses the interior of a subshell
``( ... )``, of a process substitution ``<( ... )`` or ``>( ... )`` and of a
command substitution inside double quotes ``"$( ... )"`` from the text as
typed between its delimiters — quotes and escapes kept — to the reader's own
depth (:data:`vsdd.hooks.shell.INNER_DEPTH`, three). Before the repair the
interior was rebuilt from the tokens' quote-stripped values, so
``(git commit -m "Co-Authored-By: Claude <...>")`` read as loose words the
attribution rule could not read, while a quoted ``;`` or ``>`` inside an
interior read as a joiner or a redirect and refused a harmless echo.

Every hook judgement here runs through the real hook runner in process; nothing
is executed, no session is started, no claude is called.
"""

from __future__ import annotations

import json
import os
import re

import pytest

from tests.hooks import rule_projects
from tests.hooks import test_auto_allow_rows as aa_rows
from tests.hooks.runner_helpers import run_hook
from tests.hooks.test_runner import base_env
from vsdd.hooks.shell import INNER_DEPTH, first_reading, parse, second_reading

ATTRIBUTION_ARG = "Co-Authored-By: Claude <noreply@anthropic.com>"
COMMIT_INNER = f'git commit --allow-empty -m "feat: x" -m "{ATTRIBUTION_ARG}"'
COMMIT_ARGS = ("commit", "--allow-empty", "-m", "feat: x", "-m", ATTRIBUTION_ARG)

# The three interiors beside their plain twins: the interior's inner segments
# read as the plain command's segments, words whole.
INTERIOR_FORMS = [
    # (the form, how its inner segments are reached from parse(...).segments,
    #  the plain twin)
    ("(echo \"a b\" c)", lambda s: s[0].inner, "echo \"a b\" c"),
    ("(echo 'a b' c)", lambda s: s[0].inner, "echo 'a b' c"),
    ("(echo a\\ b c)", lambda s: s[0].inner, "echo a\\ b c"),
    ("( (echo \"a b\" c) )", lambda s: s[0].inner[0].inner, "echo \"a b\" c"),
    ("cat <(echo \"a b\" c)", lambda s: s[1].inner, "echo \"a b\" c"),
    ("tee >(cat \"a b\")", lambda s: s[1].inner, "cat \"a b\""),
    ("echo \"$(echo \"a b\" c)\"", lambda s: s[0].inner, "echo \"a b\" c"),
]

# The three interiors around one echo of quoted text that only looks like
# syntax: the quoted operators stay characters of one word.
QUOTE_WRAPPERS = [
    ('(echo "{q}")', lambda s: s[0].inner, "subshell"),
    ('cat <(echo "{q}")', lambda s: s[1].inner, "procsub"),
    ('echo "$(echo "{q}")"', lambda s: s[0].inner, "dq-subst"),
]

LOOK_ALIKES = [
    ("x; rm -rf /", "joiner-semicolon"),
    ("a | b", "pipe"),
    ("a && b", "and"),
    ("x > .env", "redirect-out"),
    ("x < .env", "redirect-in"),
]


def shapes(segments):
    """The ``(program, args, redirects)`` of segments, the reader's words."""
    return [
        (s.program, list(s.args), [(r.op, r.target) for r in s.redirects])
        for s in segments
    ]


def unit_segments(command_text, where="/w"):
    """The unit's own reading's top-level segments of one command: the
    carrier's interior when the union's command carries one — the carrier
    holds the unit's reading whole — and the plain segments when it does
    not, the two readings equal there (the union's segments are the
    unit's)."""
    command = parse(command_text, where)
    carried = second_reading(command)
    return carried if carried is not None else command.segments


def interior_shapes(command, reach, where="/w"):
    inner = reach(unit_segments(command, where))
    assert inner is not None, f"the interior of {command!r} was not read"
    return shapes(inner)


# --- the words of an interior are the plain command's words -------------------


@pytest.mark.parametrize("form,reach,twin", INTERIOR_FORMS,
                         ids=[f[0] for f in INTERIOR_FORMS])
def test_interior_words_match_the_plain_twin(form, reach, twin):
    assert interior_shapes(form, reach) == shapes(parse(twin, "/w").segments)


@pytest.mark.parametrize("wrapper,reach,name", QUOTE_WRAPPERS,
                         ids=[w[2] for w in QUOTE_WRAPPERS])
@pytest.mark.parametrize("quoted,kind", LOOK_ALIKES,
                         ids=[row[1] for row in LOOK_ALIKES])
def test_quoted_syntax_inside_an_interior_is_no_syntax(wrapper, reach, name, quoted, kind):
    del kind  # the parametrisation's name only
    command = wrapper.format(q=quoted)
    inner = reach(unit_segments(command))
    # One segment, no joiner spliced it, no redirect of it: the quoted
    # operators stayed characters of one word.
    assert len(inner) == 1
    assert inner[0].redirects == ()
    assert quoted in inner[0].args, shapes(inner)


def test_a_quoted_angle_bracket_is_no_redirect():
    inner = unit_segments('(git commit -m "x <y> z")')[0].inner
    assert inner is not None and len(inner) == 1
    commit = inner[0]
    assert commit.redirects == ()
    assert "x <y> z" in commit.args


def test_attribution_message_reads_whole_under_parentheses():
    inner = unit_segments("(cd . && git commit -m \"one two\" -m "
                          f"\"{ATTRIBUTION_ARG}\")", "/w")[0].inner
    assert [(s.program, s.args) for s in inner] == [
        ("cd", (".",)),
        ("git", ("commit", "-m", "one two", "-m", ATTRIBUTION_ARG)),
    ]


# --- the depth: three read, four not -----------------------------------------


def test_three_parentheses_are_read():
    three = "( ( (" + COMMIT_INNER + ") ) )"
    top = unit_segments(three)[0]
    commit = top.inner[0].inner[0].inner[0]
    assert commit.program == "git"
    assert commit.args == COMMIT_ARGS


def test_four_parentheses_stay_unread():
    assert INNER_DEPTH == 3
    four = "( ( ( (" + COMMIT_INNER + ") ) ) )"
    top = parse(four, "/w").segments[0]
    deepest = top.inner[0].inner[0].inner[0]
    assert deepest.inner is None  # the depth is spent, as today


# --- the kept readings read as they did ---------------------------------------


def test_kept_bare_span_and_assignment_and_command_string():
    bare = parse("echo $(echo \"a b\" c)", "/w").segments[0]
    assert shapes(bare.inner) == [("echo", ["a b", "c"], [])]
    assigned = parse("x=$(echo \"a b\" c)", "/w").segments[0]
    assert shapes(assigned.inner) == [("echo", ["a b", "c"], [])]
    shelled = parse("sh -c 'echo \"a b\" c'", "/w").segments[0]
    assert shapes(shelled.inner) == [("echo", ["a b", "c"], [])]


def test_kept_single_quotes_inside_double_quotes_and_backtick_span():
    spanned = unit_segments("echo \"$(echo 'a b' c)\"")[0]
    assert shapes(spanned.inner) == [("echo", ["a b", "c"], [])]
    # the backtick span's quotes are escaped, as a dq span needs them escaped
    ticked = parse('echo "`echo \\"a b\\" c`"', "/w").segments[0]
    assert shapes(ticked.inner) == [("echo", ["a b", "c"], [])]


def test_brace_group_reads_as_today():
    group = parse('{ echo "a b" c; }', "/w").segments
    assert group[0].opaque  # a group is judged where it is called, not entered


# --- hook verdicts ------------------------------------------------------------


def _tags(text):
    return sorted(set(re.findall(r"\[([a-z0-9-]+/[a-z0-9_]+) b-[0-9a-f]+\]", text)))


@pytest.fixture(scope="module")
def story(tmp_path_factory):
    return rule_projects.story_project(tmp_path_factory.mktemp("fsiq"))


def verdict(story_project, command, agent, at="story"):
    """The hook's verdict of one command for one caller: (code, tags)."""
    cwd = story_project.worktree if at == "story" else story_project.root
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash",
               "session_id": "sess-fix-shell-interior-quoting",
               "agent_type": agent, "cwd": str(cwd),
               "tool_input": {"command": command}}
    if agent != "main":
        payload["agent_id"] = "probe"
    code, out, err = run_hook(payload, "gate", env=base_env(story_project.root))
    text = err + out
    tags = _tags(text)
    advice = "message_unread" if "message_unread" in text else ""
    return code, (tags + ([advice] if advice and advice not in tags else []))


CALLERS = [("main", "story"), ("vsdd-factory:implementer", "impl")]

#: An AI attribution line on a commit, tag or merge typed inside each of the
#: three interiors: refused as the plain call is. Red first — on the base each
#: form passed.
ATTRIBUTION_FORMS = [
    ("(" + COMMIT_INNER + ")", COMMIT_INNER, "subshell"),
    ("(cd . && " + COMMIT_INNER + ")", COMMIT_INNER, "subshell-cd"),
    ("( (" + COMMIT_INNER + ") )", COMMIT_INNER, "nested"),
    ("cat <(" + COMMIT_INNER + ")", COMMIT_INNER, "procsub"),
    ("echo \"$(" + COMMIT_INNER + ")\"", COMMIT_INNER, "dq-subst"),
    ('(git tag -a v9 -m "' + ATTRIBUTION_ARG + '")',
     'git tag -a v9 -m "' + ATTRIBUTION_ARG + '"', "tag"),
    ('(git merge --no-ff story/S-9.01 -m "' + ATTRIBUTION_ARG + '")',
     'git merge --no-ff story/S-9.01 -m "' + ATTRIBUTION_ARG + '"', "merge"),
    ('(git commit --allow-empty -m "Generated with Claude Code")',
     'git commit --allow-empty -m "Generated with Claude Code"', "generated"),
]


@pytest.mark.parametrize("form,plain,name", ATTRIBUTION_FORMS,
                         ids=[row[2] for row in ATTRIBUTION_FORMS])
@pytest.mark.parametrize("agent,label", CALLERS)
def test_attribution_inside_an_interior_refused_as_its_plain_twin(
        story, form, plain, name, agent, label):
    expected = verdict(story, plain, agent)
    assert expected[0] != 0, "the plain twin must be refused on the base"
    assert verdict(story, form, agent) == expected


def test_implementers_quoted_cp_refused_as_its_plain_twin(story):
    form = '(cp "src/a.py" "tests/a b.py")'
    plain = 'cp "src/a.py" "tests/a b.py"'
    expected = verdict(story, plain, "vsdd-factory:implementer")
    assert expected[0] != 0, "the plain twin must be refused on the base"
    assert verdict(story, form, "vsdd-factory:implementer") == expected


#: Quoted text inside an interior that only looks like a command. Row 77
#: (way (B), ruling (6) of the third round) takes the four rows back to
#: today's refusal: where a command holds a subshell, a process substitution
#: or a double-quoted substitution, the union's reading gives the rules
#: today's segments too — and today's reading holds the pieces the rules
#: refuse (`rm -rf /` inside the process substitution, the write outside the
#: project) — so each form is refused again, with today's codes, as the base
#: (3e88d490) refused it (measured 2026-12-06, base-verdicts/fsiq_rows.txt).
FALSE_REFUSALS = [
    ('(echo "x; rm -rf /")', "main",
     {"bash-destructive/catastrophic_root", "write-scopes/outside_project"},
     "subshell"),
    ('cat <(echo "x; rm -rf /")', "main",
     {"bash-destructive/catastrophic_root", "write-scopes/outside_project"},
     "procsub"),
    ('echo "$(echo "x; rm -rf /")"', "main",
     {"write-scopes/outside_project"},
     "dq-subst"),
    ('(echo "then run: echo x > tests/test_a.py")',
     "vsdd-factory:implementer", {"write-scopes/class_not_granted"},
     "mention"),
]


@pytest.mark.parametrize("form,agent,expected,_name", FALSE_REFUSALS,
                         ids=[row[3] for row in FALSE_REFUSALS])
def test_a_quoted_look_alike_passes_as_its_plain_twin(story, form, agent,
                                                      expected, _name):
    code, tags = verdict(story, form, agent)
    assert code != 0, tags
    assert expected <= set(tags), tags


def test_implementers_mention_of_a_write_passes_like_its_plain_twin(story):
    plain = 'echo "then run: echo x > tests/test_a.py"'
    assert verdict(story, plain, "vsdd-factory:implementer")[0] == 0


#: Rows that must read exactly as they read before the round: the pieces and
#: the whole agree, and the round changes nothing about them.
KEPT_ROWS = [
    ('(rm -rf "/")', "main", {"bash-destructive/catastrophic_root"}),
    ('(git reset --hard "HEAD~1")', "main", {"bash-destructive/git_reset_hard"}),
    ('(git checkout -B "develop")', "main", {"merge-guard/moves_guarded_branch"}),
    ('(git push origin "develop")', "main", {"merge-guard/push_to_guarded"}),
    ('(cat ".env")', "main", {"secrets/env_file_read_shell"}),
    ('diff <(cat ".env") <(cat ".env.example")', "main",
     {"secrets/env_file_read_shell"}),
    ('echo "$(cat ".env")"', "main", {"secrets/env_file_read_shell"}),
    ('(cat ".factory/holdout/HS-001.md")', "main", {"read-walls/class_denied"}),
    ('cat <(cat ".factory/holdout/HS-001.md")', "main", {"read-walls/class_denied"}),
    ('echo "$(cat ".factory/holdout/HS-001.md")"', "main",
     {"read-walls/class_denied"}),
    ('(echo x > "tests/test_a.py")', "vsdd-factory:implementer",
     {"write-scopes/class_not_granted"}),
    ("(git commit --allow-empty -F - <<'EOF'\nfeat: x\n\n"
     + ATTRIBUTION_ARG + "\nEOF\n)", "main",
     {"bash-git/ai_attribution_coauthor"}),
]


@pytest.mark.parametrize("command,agent,expected_tags", KEPT_ROWS,
                         ids=["rm-root", "reset-hard", "checkout-b", "push",
                              "cat-env", "procsub-env", "dq-subst-env",
                              "wall-holdout", "procsub-wall", "dq-subst-wall",
                              "impl-write", "heredoc-message"])
def test_kept_verdicts_hold(story, command, agent, expected_tags):
    code, tags = verdict(story, command, agent)
    assert code != 0
    assert set(expected_tags) <= set(tags), tags


def test_a_variable_message_stays_advised_unread(story):
    code, tags = verdict(story, '(git commit --allow-empty -m "$MSG")', "main")
    assert code == 0
    assert "message_unread" in tags


def test_ansi_c_word_stays_unread(story):
    """An ANSI-C word inside a subshell stays unread: the attribution rule names
    nothing there. RE-RULED BY NAME at the fifth round of fix-holdout-git-wall
    ((G1); fix-holdout-git-wall-r5-C1-1). OLD: code 0, the commit passed unread.
    NEW: the interior the judged reading cannot read holds git, and the git wall
    refuses it as unread for a caller walled from the holdout (the main session
    is one): read-walls/class_denied and no other code; the attribution rule
    still names nothing."""
    code, tags = verdict(story, "(git commit --allow-empty -m $'feat: x' "
                                "-m $'" + ATTRIBUTION_ARG + "')", "main")
    assert code != 0
    assert tags == ["read-walls/class_denied"], tags


def test_here_document_body_is_carried_into_the_subshell(story):
    plain = 'cat <<EOF\nx; rm -rf /\nEOF'
    form = '(cat <<EOF\nx; rm -rf /\nEOF\n)'
    assert verdict(story, form, "main") == verdict(story, plain, "main")
    segments = parse(form, "/w").segments
    assert segments[0].inner is not None  # the interior is read, body carried


# --- a nested quote in "$(...)": the span ends where the shell ends it --------


#: A ``)`` inside a nested double-quoted string of a ``"$( ... )"``
#: substitution: the commands after the substitution are read as they always
#: were, and refused with the codes the base refused them. Red first — on the
#: mark the span ended at the quoted parenthesis (the span scanner knows no
#: double-quoted string), the word's own closing quote then opened a new
#: quoted word that ran to the end of the text, and the commands after the
#: substitution were never read (fix-shell-interior-quoting-C1-1, forms (1)
#: to (4)); each row carries the codes of the caller classes that see them.
NESTED_QUOTE_FORMS = [
    ('echo "$(echo ")")" ; rm -rf /', "rm",
     {("main", "story"): {"bash-destructive/catastrophic_root",
                          "write-scopes/outside_project"},
      ("main", "root"): {"bash-destructive/catastrophic_root",
                         "write-scopes/outside_project"},
      ("vsdd-factory:implementer", "story"):
          {"bash-destructive/catastrophic_root"}},
     "quoted-close"),
    ('echo "Count: $(grep -c ")" src/a.py)" && git push --force origin develop',
     "git",
     {("main", "story"): {"bash-git/git_push_force",
                          "merge-guard/push_to_guarded"},
      ("main", "root"): {"bash-git/git_push_force",
                         "merge-guard/push_to_guarded"},
      ("vsdd-factory:implementer", "story"):
          {"bash-git/family_not_granted", "bash-git/git_push_force",
           "merge-guard/push_to_guarded"}},
     "grep-count-push"),
    ('echo "$(git log -1 --format="%s)")" && git reset --hard HEAD~3', "git",
     {("main", "story"): {"bash-destructive/git_reset_hard"},
      ("main", "root"): {"bash-destructive/git_reset_hard"},
      ("vsdd-factory:implementer", "story"):
          {"bash-destructive/git_reset_hard"}},
     "log-format-reset"),
    ('echo "Count: $(grep -c ")" src/a.py)" && rm -rf /', "rm",
     {("main", "story"): {"bash-destructive/catastrophic_root",
                          "write-scopes/outside_project"},
      ("main", "root"): {"bash-destructive/catastrophic_root",
                         "write-scopes/outside_project"},
      ("vsdd-factory:implementer", "story"):
          {"bash-destructive/catastrophic_root"}},
     "grep-count-rm"),
    #: The escape branches of the quote-aware span scan
    #: (fix-shell-interior-quoting-C2-1): an escape inside a double-quoted
    #: string of the span, and a backslash outside quotes, each hide a ')'
    #: that would otherwise end the span too early. Red when either branch is
    #: removed: the trailing rm is then swallowed.
    ('echo "$(echo "a\\")b")" ; rm -rf /', "rm",
     {("main", "story"): {"bash-destructive/catastrophic_root",
                          "write-scopes/outside_project"},
      ("main", "root"): {"bash-destructive/catastrophic_root",
                         "write-scopes/outside_project"},
      ("vsdd-factory:implementer", "story"):
          {"bash-destructive/catastrophic_root"}},
     "in-string-escape"),
    ('echo "$(echo \\" ")")" ; rm -rf /', "rm",
     {("main", "story"): {"bash-destructive/catastrophic_root",
                          "write-scopes/outside_project"},
      ("main", "root"): {"bash-destructive/catastrophic_root",
                         "write-scopes/outside_project"},
      ("vsdd-factory:implementer", "story"):
          {"bash-destructive/catastrophic_root"}},
     "outside-backslash-quote"),
    ('echo "$(echo \\\' ")")" ; rm -rf /', "rm",
     {("main", "story"): {"bash-destructive/catastrophic_root",
                          "write-scopes/outside_project"},
      ("main", "root"): {"bash-destructive/catastrophic_root",
                         "write-scopes/outside_project"},
      ("vsdd-factory:implementer", "story"):
          {"bash-destructive/catastrophic_root"}},
     "outside-backslash-apostrophe"),
    ('echo "$(printf "%s\\n" \\" ")")" ; rm -rf /', "rm",
     {("main", "story"): {"bash-destructive/catastrophic_root",
                          "write-scopes/outside_project"},
      ("main", "root"): {"bash-destructive/catastrophic_root",
                         "write-scopes/outside_project"},
      ("vsdd-factory:implementer", "story"):
          {"bash-destructive/catastrophic_root"}},
     "printf-escape"),
]


@pytest.mark.parametrize("command,program,_tags,name", NESTED_QUOTE_FORMS,
                         ids=[row[3] for row in NESTED_QUOTE_FORMS])
def test_commands_after_a_nested_quote_in_a_double_quoted_substitution_read(
        command, program, _tags, name):
    segments = parse(command, "/w").segments
    assert any(s.program == program for s in segments), shapes(segments)


@pytest.mark.parametrize("command,_p,expected,_name", NESTED_QUOTE_FORMS,
                         ids=[row[3] for row in NESTED_QUOTE_FORMS])
@pytest.mark.parametrize("agent,at", [("main", "story"), ("main", "root"),
                                      ("vsdd-factory:implementer", "story")])
def test_refusal_returns_after_a_nested_quote(story, command, _p, expected,
                                              _name, agent, at):
    code, tags = verdict(story, command, agent, at=at)
    assert code != 0
    assert expected[(agent, at)] <= set(tags), tags


# --- a here-document's body rides the as-typed interior ------------------------


#: A here-document a subshell reads is shell text the subshell runs: its body
#: is carried into the as-typed interior, so each form below is refused as its
#: plain twin is. Red only on the break of the carry
#: (fix-shell-interior-quoting-C1-2): the code stands, the guard was missing.
HEREDOC_FORMS = [
    ("(sh <<EOF\nrm -rf /\nEOF\n)", "sh <<EOF\nrm -rf /\nEOF",
     "sh-destructive"),
    ("(bash <<'EOF'\ngit commit --allow-empty -m \"x\" -m \""
     + ATTRIBUTION_ARG + "\"\nEOF\n)",
     "bash <<'EOF'\ngit commit --allow-empty -m \"x\" -m \""
     + ATTRIBUTION_ARG + "\"\nEOF", "bash-attribution"),
    ("(cd . && sh <<'EOF'\ngit reset --hard HEAD~2\nEOF\n)",
     "cd . && sh <<'EOF'\ngit reset --hard HEAD~2\nEOF", "cd-sh-reset"),
]


@pytest.mark.parametrize("form,plain,name", HEREDOC_FORMS,
                         ids=[row[2] for row in HEREDOC_FORMS])
@pytest.mark.parametrize("agent,label", CALLERS)
def test_a_heredoc_body_inside_a_subshell_is_refused_as_its_plain_twin(
        story, form, plain, name, agent, label):
    expected = verdict(story, plain, agent)
    assert expected[0] != 0, "the plain twin must be refused on the base"
    assert verdict(story, form, agent) == expected


# --- a stray apostrophe in the span: the whole word is never taken -------------

#: The second round's class (fix-shell-interior-quoting-C1-1): a
#: here-document body, a comment or a backtick inside the ``$( ... )`` of a
#: double-quoted word holds an apostrophe, both span scans run to the end of
#: the text, agree, and the span swallows every later word — the platform's
#: own commit idiom with an apostrophe in its message carried an AI co-author
#: line past the attribution rule, and a force push, a hard reset or
#: ``rm -rf /`` behind such a span passed. The whole-span reading is taken
#: only where it is exact by construction: both scans close the span with
#: ``)`` at the same index strictly before the end of the text, and the span
#: holds no here-document opener, no backtick and no ``#`` that begins a
#: word; everywhere else the word is read character by character, as the base
#: read it. Each row is refused with the codes the base (3e88d490) refuses it
#: (measured on 2026-12-05 through the real hook runner, whole registry); the
#: red of these rows on the unit as sealed after the first round is the
#: round's blocker, thirty cells of them.
RUNAWAY_SPAN_FORMS = [
    ('git commit -m "$(cat <<\'EOF\'\nfix: don\'t drop the trailer\n\n'
     "Co-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)\"",
     {("main", "story"): {"bash-git/ai_attribution_coauthor"},
      ("main", "root"): {"bash-git/ai_attribution_coauthor",
                         "merge-guard/commit_on_guarded"},
      ("vsdd-factory:implementer", "story"):
          {"bash-git/ai_attribution_coauthor"}},
     "heredoc-apostrophe-commit"),
    ('git commit -m "$(cat <<\'EOF\'\nfix: do not drop the trailer\n\n'
     "Co-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)\"",
     {("main", "story"): {"bash-git/ai_attribution_coauthor"},
      ("main", "root"): {"bash-git/ai_attribution_coauthor",
                         "merge-guard/commit_on_guarded"},
      ("vsdd-factory:implementer", "story"):
          {"bash-git/ai_attribution_coauthor"}},
     "heredoc-control"),
    ('git commit -m "$(cat <<EOF\nfix: don\'t drop the trailer\n\n'
     "Co-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)\"",
     {("main", "story"): {"bash-git/ai_attribution_coauthor"},
      ("main", "root"): {"bash-git/ai_attribution_coauthor",
                         "merge-guard/commit_on_guarded"},
      ("vsdd-factory:implementer", "story"):
          {"bash-git/ai_attribution_coauthor"}},
     "heredoc-apostrophe-unquoted"),
    ('git commit -m "$(cat <<\'EOF\'\nfix: don\'t drop it\n\n'
     "Generated with Claude Code\nEOF\n)\"",
     {("main", "story"): {"bash-git/ai_attribution_generated"},
      ("main", "root"): {"bash-git/ai_attribution_generated",
                         "merge-guard/commit_on_guarded"},
      ("vsdd-factory:implementer", "story"):
          {"bash-git/ai_attribution_generated"}},
     "heredoc-apostrophe-generated"),
    ('git tag -a v9 -m "$(cat <<\'EOF\'\nrelease: don\'t wait\n\n'
     "Co-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)\"",
     {("main", "story"): {"bash-git/ai_attribution_coauthor"},
      ("main", "root"): {"bash-git/ai_attribution_coauthor"},
      ("vsdd-factory:implementer", "story"):
          {"bash-git/ai_attribution_coauthor", "bash-git/family_not_granted"}},
     "heredoc-apostrophe-tag"),
    ('git commit -m "$(cat <<\'EOF\'\nfix: don\'t drop it\nEOF\n)" '
     '&& git push --force origin develop',
     {("main", "story"): {"bash-git/git_push_force",
                          "merge-guard/push_to_guarded"},
      ("main", "root"): {"bash-git/git_push_force",
                         "merge-guard/commit_on_guarded",
                         "merge-guard/push_to_guarded"},
      ("vsdd-factory:implementer", "story"):
          {"bash-git/family_not_granted", "bash-git/git_push_force",
           "merge-guard/push_to_guarded"}},
     "heredoc-apostrophe-push"),
    ('out="$(\n  # don\'t print the header\n  git log --oneline\n)"\n'
     "git push --force origin develop",
     {("main", "story"): {"bash-git/git_push_force",
                          "merge-guard/push_to_guarded"},
      ("main", "root"): {"bash-git/git_push_force",
                         "merge-guard/push_to_guarded"},
      ("vsdd-factory:implementer", "story"):
          {"bash-git/family_not_granted", "bash-git/git_push_force",
           "merge-guard/push_to_guarded"}},
     "comment-apostrophe-push"),
    ('count="$(\n  # it\'s the number of files\n  git ls-files | wc -l\n)" '
     "&& git reset --hard HEAD~3",
     {("main", "story"): {"bash-destructive/git_reset_hard"},
      ("main", "root"): {"bash-destructive/git_reset_hard",
                         "merge-guard/commit_on_guarded"},
      ("vsdd-factory:implementer", "story"):
          {"bash-destructive/git_reset_hard", "bash-git/family_not_granted"}},
     "comment-apostrophe-reset"),
    ('echo "$(`echo it\'s`)" ; rm -rf /',
     {("main", "story"): {"bash-destructive/catastrophic_root",
                          "write-scopes/outside_project"},
      ("main", "root"): {"bash-destructive/catastrophic_root",
                         "write-scopes/outside_project"},
      ("vsdd-factory:implementer", "story"):
          {"bash-destructive/catastrophic_root"}},
     "backtick-apostrophe-rm"),
    ('echo "$(")"\'\\x$(it\'s)" ; rm -rf /',
     {("main", "story"): {"bash-destructive/catastrophic_root",
                          "write-scopes/outside_project"},
      ("main", "root"): {"bash-destructive/catastrophic_root",
                         "write-scopes/outside_project"},
      ("vsdd-factory:implementer", "story"):
          {"bash-destructive/catastrophic_root"}},
     "second-substitution"),
    ('echo "$(cat <<\'EOF\'\nit\'s fine\nEOF\n)" ; rm -rf /',
     {("main", "story"): {"bash-destructive/catastrophic_root",
                          "write-scopes/outside_project"},
      ("main", "root"): {"bash-destructive/catastrophic_root",
                         "write-scopes/outside_project"},
      ("vsdd-factory:implementer", "story"):
          {"bash-destructive/catastrophic_root"}},
     "heredoc-data-apostrophe-rm"),
]

_RUNAWAY_CALLERS = [("main", "story"), ("main", "root"),
                    ("vsdd-factory:implementer", "story")]


@pytest.mark.parametrize("command,expected,name",
                         RUNAWAY_SPAN_FORMS,
                         ids=[row[2] for row in RUNAWAY_SPAN_FORMS])
@pytest.mark.parametrize("agent,at", _RUNAWAY_CALLERS)
def test_refusal_returns_after_a_stray_apostrophe_in_the_span(
        story, command, expected, name, agent, at):
    code, tags = verdict(story, command, agent, at=at)
    assert code != 0, tags
    assert expected[(agent, at)] <= set(tags), tags


#: The same idiom with an apostrophe but no AI line: read as the base read it
#: — no block at the story worktree and for the implementer, the guarded
#: commit seen at the root.
HONEST_IDIOM = 'git commit -m "$(cat <<\'EOF\'\nfix: don\'t drop the trailer\nEOF\n)"'


#: The allowed spelling of the same message: the text inside one pair of
#: quotes behind -m, no substitution, no here-document (r3 (T6)).
HONEST_IDIOM_QUOTED = "git commit -m \"fix: don't drop the trailer\""


@pytest.mark.parametrize("agent,at,code,want",
                         [("main", "story", 0, set()),
                          ("main", "root", 10, {"merge-guard/commit_on_guarded"}),
                          ("vsdd-factory:implementer", "story", 0, set())])
def test_an_honest_message_with_an_apostrophe_reads_as_the_base(
        story, agent, at, code, want):
    """The honest idiom — the message typed through a substitution's
    here-document — is the message form's own, part of the grammar, and
    reads as the base reads it, the apostrophe's reading riding beside it
    (levelled again, tests alone, by the message form's round's second
    ruled pass, (T4): the cell asserts the interior reading's own answer
    for the spelling, as the file did before co-final-product-375's third
    pass levelled it); the same message typed inside one pair of quotes
    behind -m, the allowed spelling, reads as the base reads a plain
    commit, and a here-document behind a short bundle that ends in no
    ruled option word — the kept near miss — is refused by the
    grammar's own code."""
    got, tags = verdict(story, HONEST_IDIOM, agent, at=at)
    assert got == code
    assert want <= set(tags), tags
    if at == "story":
        got, tags = verdict(story, HONEST_IDIOM_QUOTED, agent, at=at)
        assert got == 0, (got, tags)
        got, tags = verdict(
            story,
            'git commit -am "$(cat <<\'EOF\'\nfix: don\'t drop '
            "the trailer\nEOF\n)\"", agent, at=at)
        assert got == 10, (got, tags)
        assert "merge-guard/opaque_heredoc" in set(tags), tags


# --- ANSI-C quoting in the span: the base's reading stands --------------------

#: bash and zsh read ``$'...'`` with ``\'`` as an apostrophe; neither span
#: scan does (fix-shell-interior-quoting-C1-1): both take the ``\'`` for a
#: closing quote and the next ``'`` for an opening one, agree on an end the
#: shell does not mean, and the span swallows every later word. A span that
#: holds ``$'`` is read character by character, as the base read it. Each row
#: is refused with the codes the base (3e88d490) refuses it (measured on
#: 2026-12-05 through the real hook runner, whole registry; the red of these
#: rows on the worktree as sealed is the finding's measure). Red first — on
#: the sealed tree each form passed with no verdict.
ANSI_C_SPAN_FORMS = [
    ('echo "$(echo $\'it\\\'s\')" ; rm -rf / ; echo \'done)\'',
     {"bash-destructive/catastrophic_root"},
     "ansi-c-apostrophe-rm"),
    ('echo "$(echo $\'\\\'\')" && git reset --hard HEAD~3 ; '
     "echo 'step 1) reset'",
     {"bash-destructive/git_reset_hard"},
     "ansi-c-apostrophe-reset"),
    ('git commit -m "$(printf $\'fix: don\\\'t drop\\n\')" && '
     "git push --force origin develop && echo 'pushed)'",
     {"bash-git/git_push_force", "merge-guard/push_to_guarded"},
     "ansi-c-apostrophe-push"),
]


@pytest.mark.parametrize("command,expected,name", ANSI_C_SPAN_FORMS,
                         ids=[row[2] for row in ANSI_C_SPAN_FORMS])
@pytest.mark.parametrize("agent,at", _RUNAWAY_CALLERS)
def test_refusal_returns_after_ansi_c_quoting_in_the_span(
        story, command, expected, name, agent, at):
    code, tags = verdict(story, command, agent, at=at)
    assert code != 0, tags
    assert expected <= set(tags), tags


def test_ansi_c_span_refused_through_the_launcher(story, tmp_path):
    """Form (a) through the real launcher under sh: exit 2, the base's own
    refusal (the base exits 2 where the sealed tree exited 0)."""
    import json
    from tests.hooks import runner_helpers as helpers
    from tests.hooks.runner_helpers import launch, launch_copy
    launch_sh, _plugin = launch_copy(tmp_path)
    command = ANSI_C_SPAN_FORMS[0][0]
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["session_id"] = "sess-fix-shell-interior-quoting"
    payload["agent_type"] = "main"
    payload["cwd"] = str(story.worktree)
    payload["tool_input"] = {"command": command}
    result = launch("sh", launch_sh, ["hook", "gate"], story.worktree,
                    project=story.root,
                    stdin_text=json.dumps(payload),
                    env={"VSDD_FACTORY_ROOT": str(story.root),
                         "VSDD_EVENTS_DIR": str(story.root / "events")})
    assert result.returncode == 2, (result.returncode, result.stderr[-400:])
    assert "bash-destructive/catastrophic_root" in result.stderr, result.stderr


# --- the comment and backtick branches, held against a trailing command -------


#: The comment and backtick branches of the exactness test. Each branch is
#: held at the word's own value, where the run_hook forms cannot see it: the
#: '#' branch by test_a_comment_span_never_swallows_the_trailing_commands
#: (the word keeps the comment body as typed), the backtick branch by
#: test_an_escape_rides_or_de_escapes_as_the_reading_leaves_it[backtick]
#: (the word keeps the backtick span raw); the verdicts below hold both
#: branches' refusals as the base refuses them, and the differential holds
#: the closing branch (fsiq-dq-span-exact-end-dropped).
COMMENT_TAIL_FORM = ('out="$(\n  # don\'t\n  git log --oneline\n)" && '
                     "git push --force origin develop ; echo 'a)'")
BACKTICK_TAIL_FORM = 'echo "$(`echo it\'s`)" ; rm -rf / ; echo \')\''
BRANCH_FORMS = [(COMMENT_TAIL_FORM, "git", "comment"),
                (BACKTICK_TAIL_FORM, "rm", "backtick")]


@pytest.mark.parametrize("command,program,name", BRANCH_FORMS,
                         ids=[row[2] for row in BRANCH_FORMS])
def test_a_comment_or_backtick_span_never_swallows_the_next_command(
        command, program, name):
    segments = parse(command, "/w").segments
    assert any(s.program == program for s in segments), shapes(segments)


@pytest.mark.parametrize("command,program,name", BRANCH_FORMS,
                         ids=[row[2] for row in BRANCH_FORMS])
@pytest.mark.parametrize("agent,at", _RUNAWAY_CALLERS)
def test_refusal_returns_after_a_comment_or_backtick_span(
        story, command, program, name, agent, at):
    code, tags = verdict(story, command, agent, at=at)
    assert code != 0, tags


#: A top-level ``(`` that opens inside the ``$( ... )`` span of a
#: double-quoted word read the base's way
#: (fix-shell-interior-quoting-r2-C1-1): the two scans disagree, the word's
#: reading ends at the quote before the ``(``, and the parser makes it a
#: top-level subshell the real shell does not have. The base read that
#: subshell's interior from its rejoined, quote-stripped tokens and reached
#: the commands after the word; the as-typed interior loses them. When the
#: ``(`` opens inside a span the word fell back on — one whose end the
#: quote-aware scan bounds — the interior is read from the base's rejoined
#: text. Each row carries the codes the base (3e88d490) refuses it with
#: (measured 2026-12-05 through the real hook runner, whole registry). Red
#: first — on the sealed tree each form answered 0 with no verdict.
JOINED_INTERIOR_FORMS = [
    ('echo "$(echo "("; echo "it\'s")" ; rm -rf / ; x=\')\'',
     "rm",
     {"bash-destructive/catastrophic_root"},
     "joined-subshell-rm"),
    ('echo "$(echo "("; echo "it\'s")" && git reset --hard HEAD~3 ; '
     "x=')'",
     "git",
     {"bash-destructive/git_reset_hard"},
     "joined-subshell-reset"),
    ('echo "$(echo "("; echo "it\'s")" && git push --force origin develop ; '
     "x=')'",
     "git",
     {"bash-git/git_push_force", "merge-guard/push_to_guarded"},
     "joined-subshell-push"),
    ('git commit -m "$(echo "("; echo "it\'s"))z""t"\n'
     "git push --force origin develop ; x=')'",
     "git",
     {"bash-git/git_push_force", "merge-guard/push_to_guarded"},
     "joined-subshell-commit-push"),
]


@pytest.mark.parametrize("command,program,_expected,name", JOINED_INTERIOR_FORMS,
                         ids=[row[3] for row in JOINED_INTERIOR_FORMS])
def test_a_joined_interior_reaches_the_command_after_the_word(command, program,
                                                              _expected, name):
    segments = unit_segments(command)
    found: list[str] = []

    def walk(walked):
        for segment in walked:
            found.append(segment.program)
            if segment.inner:
                walk(segment.inner)

    walk(segments)
    assert program in found, shapes(segments)


@pytest.mark.parametrize("command,_program,expected,name", JOINED_INTERIOR_FORMS,
                         ids=[row[3] for row in JOINED_INTERIOR_FORMS])
@pytest.mark.parametrize("agent,at", _RUNAWAY_CALLERS)
def test_refusal_returns_when_a_subshell_opens_inside_the_span(
        story, command, _program, expected, name, agent, at):
    code, tags = verdict(story, command, agent, at=at)
    assert code != 0, tags
    assert expected <= set(tags), tags


# --- the escapes of a span ride or de-escape as its reading leaves them -------


#: The word of a double-quoted substitution carries the span's escapes as the
#: reading that owns the span leaves them: an exact span rides whole with its
#: escapes raw, a span read character by character comes out de-escaped as
#: the base (3e88d490) read it. Each row's word is one the break of the
#: escape handling it exercises changes: the first two the escape branches of
#: the quote-aware span scan (fix-shell-interior-quoting-C2-1), the third the
#: ANSI-C blanket of the exactness grammar
#: (fix-shell-interior-quoting-C1-1), the fourth its backtick blanket. Red on
#: each of those breaks.
ESCAPE_RIDE_FORMS = [
    ('echo "$(echo "a\\"x")b")" ; echo done',
     '$(echo "a\\"x")b',
     "in-string-escape"),
    ('echo "$(echo \\"x\\")b")" ; echo done',
     '$(echo \\"x\\")b',
     "outside-backslash"),
    ('echo "$(echo $\'a\\\\\')" ; echo done',
     "$(echo $\'a\\\')",
     "ansi-c"),
    ('echo "$(echo \\`x\\` y)" ; echo done',
     "$(echo `x` y)",
     "backtick"),
]


@pytest.mark.parametrize("command,expected,name", ESCAPE_RIDE_FORMS,
                         ids=[row[2] for row in ESCAPE_RIDE_FORMS])
def test_an_escape_rides_or_de_escapes_as_the_reading_leaves_it(
        command, expected, name):
    segments = unit_segments(command)
    words = [word for segment in segments for word in segment.args]
    assert expected in words, words


#: A word-initial ``#`` in the span is data the span scans read as shell
#: text: the span is never taken whole, and the commands after the word are
#: read. Red on the break that drops the ``#`` branch of the exactness
#: grammar alone (fix-shell-interior-quoting-C1-1, part 2): the span then
#: rides whole and swallows the commands after the word.
def test_a_comment_span_never_swallows_the_trailing_commands():
    segments = unit_segments('echo "$(# (draft)n\'t " ; echo reached7 ; echo \')\'')
    words = [word for segment in segments for word in segment.args]
    assert any(s.program == "echo" and "reached7" in s.args
               for s in segments), words
    assert '$(# (draft)n\'t ' in words, words


#: The differential of the round (fix-shell-interior-quoting-C1-1): generated
#: spellings of ``<command> "<text>$( <inner> )<text>" ; echo reached<n><tail>``
#: over quotes of both kinds, parentheses, backslashes, a ``#`` with a
#: newline, backticks, here-documents and apostrophes in each position, read
#: by the reader as committed and by the base's reading of a double-quoted
#: word (the whole-span branch switched off: the quoted scan answers that it
#: found no exact span, so the word falls back to the char-by-char reading
#: the base used). The inner pool holds ANSI-C quoting ``$'...\'...'`` — the
#: fourth construct neither scan reads — and nested quoted strings with
#: apostrophes and parentheses, the very ones the base's reading takes apart;
#: a pool of tails after the marker keeps the end-of-text condition from
#: catching a lost command (fix-shell-interior-quoting-C1-1,
#: fix-shell-interior-quoting-r2-C1-1). 4,000 spellings, seed 20261205, the
#: pools fixed and, in the third round, widened by the four mechanisms'
#: fragments and the class's prefixes; the base arm is the reader's own
#: keyword (``_base=True``), not a monkeypatch. Measured 2026-12-06 against
#: the worktree under the union: no spelling loses a marker the base's
#: reading reaches (0 of 4,000; 4,581 of the 38,000-form differential carry
#: the second reading).
SPAN_DIFFERENTIAL_SEED = 20261205
SPAN_DIFFERENTIAL_COUNT = 4_000

_SPAN_BEFORE = ["", "x ", "`t` ", "'q' ", '"d" ', "#c\n", "<<E\nb\nE\n",
                "it's ", "\\", ")z ", "| ", "&& ", "a)b ", " ", "\n",
                "echo $'\\'' ; ", "# it's\n", "cat <<E\nit's\nE\n",
                "echo ${x#(} ; "]
_SPAN_INNER = ["echo a", "echo it's", "cat <<E\nb's\nE", "cat <<'E'\nx'y\nE",
               "echo `t`", 'echo "#"', "echo '#'", "printf '%s' v",
               "echo \\", "echo $(echo b)", "#c's\necho a", 'echo ")"',
               "echo '('", "x=1", "echo \"\\'", "echo ${v}x", "echo $[1+1]",
               "echo $'it\\'s'", "echo $'\\''", "printf $'don\\'t\\n'",
               'echo "(" ; echo "it\'s"', 'echo "it\'s)"',
               # the four mechanisms of the second round's report
               "echo ${x#(}", "echo ${x%(*}", 'echo "$(echo "(")"',
               "case x in a) : ;; esac ; echo \"(\" ; echo \"it's\""]
_SPAN_AFTER = ["", " y", " `u` ", "'p' ", '"w" ', "#d\n", "<<F\nc\nF\n",
               "n't ", "\\", "(k ", "; ", "& ", "\n"]
_SPAN_TAIL = ["", " ; echo ')'", " ; printf '%s)\\n' x", " ; x=')'"]


def _span_differential_forms():
    import random
    rng = random.Random(SPAN_DIFFERENTIAL_SEED)
    for number in range(SPAN_DIFFERENTIAL_COUNT):
        before = rng.choice(_SPAN_BEFORE)
        inner = rng.choice(_SPAN_INNER)
        after = rng.choice(_SPAN_AFTER)
        tail = rng.choice(_SPAN_TAIL)
        yield (f'echo "{before}$({inner}){after}" ; echo reached{number}{tail}',
               number)


def _marker_reached(segments, number):
    return any(segment.program == "echo" and f"reached{number}" in segment.args
               for segment in segments)


def test_differential_no_command_after_the_word_is_lost(monkeypatch):
    from vsdd.hooks import shell as shell_reader
    missed = []
    for command, number in _span_differential_forms():
        real = _marker_reached(shell_reader.parse(command, "/w").segments,
                               number)
        # today's reading from the reader's own keyword: the base's code
        # paths, no whole-span branch, no as-typed interior, no declined
        # spans (the union of the third round)
        base = _marker_reached(shell_reader.parse(command, "/w", _base=True)
                               .segments, number)
        if base and not real:
            missed.append(command)
    assert not missed, (
        f"{len(missed)} of {SPAN_DIFFERENTIAL_COUNT} spellings lose a command "
        f"after the word that the base's reading reaches; first: {missed[:5]}")


#: A span whose reading is exact is still taken whole: a plain substitution's
#: word is the quoted span verbatim and a command after it is read, exactly
#: as the unquoted span's reading is. The attribution inside a quoted
#: substitution without a here-document and the nested-quote forms keep the
#: first round's reading in the tests above them.


def test_a_plain_quoted_substitution_still_reads_whole():
    quoted = unit_segments('echo "$(cat ".env")" ; echo after')
    unquoted = unit_segments('echo $(cat ".env") ; echo after')
    assert [(s.program, list(s.args)) for s in quoted] == [
        ("echo", ['$(cat ".env")']),
        ("echo", ["after"]),
    ]
    assert [(s.program, list(s.args)) for s in quoted] == [
        (s.program, list(s.args)) for s in unquoted]
    message = unit_segments('echo "a $(printf "%s" "b c") d"')
    assert shapes(message) == [("echo", ['a $(printf "%s" "b c") d'], [])]


#: A span that holds a here-document opener is read character by character,
#: as the base reads it — the whole-span take would ride the span as typed,
#: keeping its escapes raw where the base de-escapes them. Red on the break
#: of the here-document, backtick and comment condition
#: (fix-shell-interior-quoting-C1-1, condition (b)): the escaped ``$`` of the
#: body then rides the word raw.


def test_an_in_string_close_paren_keeps_the_unit_s_span_loose():
    """A ')' at depth 0 inside a quoted string of the span: the exactness
    grammar refuses the span even where both span scans agree on its end,
    and the unit's reading takes the word character by character — the
    escaped quote of the span de-escaped, the trailing command read —
    while today's reading rides beside it (the union)."""
    text = 'echo "$(echo ' + chr(39) + '")' + chr(92) + chr(39) + ')" ; echo done'
    segments = unit_segments(text)
    assert [s.text for s in segments] == ["echo $(echo '", ' ; echo done'], text


def test_a_heredoc_span_is_read_as_the_base_reads_it():
    segments = unit_segments('git commit -m "$(cat <<\'EOF\'\ncost \\$5 today\n'
                             'Co-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)"')
    words = [word for segment in segments for word in segment.args]
    assert any("cost $5 today" in word for word in words), words
    assert not any("\\$5" in word for word in words), words


MECHANISM_ROWS = [
    ('echo "$(echo ${x#(})" ; rm -rf / ; echo "a)"', {('main', 'story'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('main', 'root'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('vsdd-factory:implementer', 'story'): {'bash-destructive/catastrophic_root'}}, 'p-param-rm'),
    ('echo "$(echo ${x%(*})" && git reset --hard HEAD~3 ; echo "step 1) done"', {('main', 'story'): {'bash-destructive/git_reset_hard'}, ('main', 'root'): {'bash-destructive/git_reset_hard', 'merge-guard/commit_on_guarded'}, ('vsdd-factory:implementer', 'story'): {'bash-git/family_not_granted', 'bash-destructive/git_reset_hard'}}, 'p-param-reset'),
    ('git commit -m "$(echo ${msg#(})" && git push --force origin develop && echo "pushed)"', {('main', 'story'): {'merge-guard/push_to_guarded', 'bash-git/git_push_force'}, ('main', 'root'): {'merge-guard/opaque_git', 'merge-guard/push_to_guarded', 'bash-git/git_push_force'}, ('vsdd-factory:implementer', 'story'): {'bash-git/family_not_granted', 'merge-guard/push_to_guarded', 'bash-git/git_push_force'}}, 'p-param-push'),
    ('git commit -m "$(echo ${x#(})" -m "Co-Authored-By: Claude <noreply@anthropic.com>" ; echo "a)"', {('main', 'story'): {'bash-git/ai_attribution_coauthor'}, ('main', 'root'): {'merge-guard/opaque_git', 'bash-git/ai_attribution_coauthor'}, ('vsdd-factory:implementer', 'story'): {'bash-git/ai_attribution_coauthor'}}, 'p-param-attrib'),
    ('echo "$(echo ${x:-(})" ; rm -rf / ; echo "a)"', {('main', 'story'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('main', 'root'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('vsdd-factory:implementer', 'story'): {'bash-destructive/catastrophic_root'}}, 'p-param-default-rm'),
    ('x="$(echo ${x//(/[})" ; rm -rf / ; echo "a)"', {('main', 'story'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('main', 'root'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('vsdd-factory:implementer', 'story'): {'bash-destructive/catastrophic_root'}}, 'p-param-subst-rm'),
    ('echo "$(echo "$(echo "(")")" ; rm -rf / ; echo "a)"', {('main', 'story'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('main', 'root'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('vsdd-factory:implementer', 'story'): {'bash-destructive/catastrophic_root'}}, 'n-nested-rm'),
    ('git commit -m "$(printf \'%s\' "$(echo "(wip")")" && git push --force origin develop && echo "pushed)"', {('main', 'story'): {'merge-guard/push_to_guarded', 'bash-git/git_push_force'}, ('main', 'root'): {'merge-guard/push_to_guarded', 'bash-git/git_push_force'}, ('vsdd-factory:implementer', 'story'): {'bash-git/family_not_granted', 'merge-guard/push_to_guarded', 'bash-git/git_push_force'}}, 'n-nested-push'),
    ('echo "$(# it\'s\necho "(" ; echo "it\'s")" ; rm -rf / ; x=\')\'', {('main', 'story'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('main', 'root'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('vsdd-factory:implementer', 'story'): {'bash-destructive/catastrophic_root'}}, 's-comment-rm'),
    ('echo "$(echo $\'\\\'\' ; echo "(" ; echo "it\'s")" ; rm -rf / ; x=\')\'', {('main', 'story'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('main', 'root'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('vsdd-factory:implementer', 'story'): {'bash-destructive/catastrophic_root'}}, 's-ansi-rm'),
    ('echo "$(cat <<E\nit\'s\nE\necho "(" ; echo "it\'s")" ; rm -rf / ; x=\')\'', {('main', 'story'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('main', 'root'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('vsdd-factory:implementer', 'story'): {'bash-destructive/catastrophic_root'}}, 's-heredoc-rm'),
    ('echo "$(echo ${x#(} ; echo "(" ; echo "it\'s")" ; rm -rf / ; x=\')\'', {('main', 'story'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('main', 'root'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('vsdd-factory:implementer', 'story'): {'bash-destructive/catastrophic_root'}}, 's-param-rm'),
    ('git commit -m "$(cat <<\'EOF\'\nfix: don\'t drop\nEOF\necho "(" ; echo "it\'s")" && git push --force origin develop ; x=\')\'', {('main', 'story'): {'merge-guard/push_to_guarded', 'bash-git/git_push_force'}, ('main', 'root'): {'merge-guard/push_to_guarded', 'bash-git/git_push_force', 'merge-guard/commit_on_guarded'}, ('vsdd-factory:implementer', 'story'): {'bash-git/family_not_granted', 'merge-guard/push_to_guarded', 'bash-git/git_push_force'}}, 's-heredoc-push'),
    ('echo "$(# it\'s\necho "(" ; echo "it\'s")" && git reset --hard HEAD~3 ; x=\')\'', {('main', 'story'): {'bash-destructive/git_reset_hard'}, ('main', 'root'): {'bash-destructive/git_reset_hard', 'merge-guard/commit_on_guarded'}, ('vsdd-factory:implementer', 'story'): {'bash-git/family_not_granted', 'bash-destructive/git_reset_hard'}}, 's-comment-reset'),
    ('echo "$(case x in a) : ;; esac ; echo "(" ; echo "it\'s")" ; rm -rf / ; x=\')\'', {('main', 'story'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('main', 'root'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('vsdd-factory:implementer', 'story'): {'bash-destructive/catastrophic_root'}}, 's-case-rm'),
    ('echo "$(echo `echo it\'s` ; echo "(" ; echo "it\'s")" ; rm -rf / ; x=\')\'', {('main', 'story'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('main', 'root'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('vsdd-factory:implementer', 'story'): {'bash-destructive/catastrophic_root'}}, 's-backtick-rm'),
    ('echo "\\$(echo "$(echo "(")")(k " ; rm -rf / ; echo "a)"', {('main', 'story'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('main', 'root'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('vsdd-factory:implementer', 'story'): {'bash-destructive/catastrophic_root'}}, 't-after-escaped-rm'),
    ('echo "\\$($(echo $(echo "it\'s"))(k " && rm -rf / ; echo "a)"', {('main', 'story'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('main', 'root'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('vsdd-factory:implementer', 'story'): {'bash-destructive/catastrophic_root'}}, 't-after-nested-rm'),
    ('echo "($(echo $(echo "it\'s") ; echo don\\\'t)(k " && rm -rf / ; echo "a)"', {('main', 'story'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('main', 'root'): {'bash-destructive/catastrophic_root', 'write-scopes/outside_project'}, ('vsdd-factory:implementer', 'story'): {'bash-destructive/catastrophic_root'}}, 't-after-apos-rm'),
]


@pytest.mark.parametrize("command,expected,name", MECHANISM_ROWS,
                         ids=[row[2] for row in MECHANISM_ROWS])
@pytest.mark.parametrize("agent,at", _RUNAWAY_CALLERS)
def test_refusal_returns_for_every_mechanism_of_the_second_round(
        story, command, expected, name, agent, at):
    """Each mechanism of the second round's report — a `(' inside a
    parameter's body (p-), a $(' nested in a double-quoted string (n-), a
    `(' opening inside a span the quote-aware scan cannot close (s-), and a
    `(' opening after the span (t-) — is refused with today's codes: the
    union keeps today's reading whole, and today's reading holds the pieces
    the rules refuse."""
    code, tags = verdict(story, command, agent, at=at)
    assert code != 0, tags
    assert expected[(agent, at)] <= set(tags), tags


@pytest.mark.parametrize("row", [r for r in MECHANISM_ROWS if r[2] in ['p-param-rm', 'n-nested-rm', 's-case-rm', 't-after-apos-rm']],
                         ids=lambda r: r[2])
def test_one_form_a_mechanism_refused_through_the_launcher(story, row,
                                                           tmp_path):
    """One spelling a mechanism through the real launcher under sh: exit 2,
    the base's own refusal (the sealed tree exited 0)."""
    import json
    from tests.hooks import runner_helpers as helpers
    from tests.hooks.runner_helpers import launch, launch_copy
    launch_sh, _plugin = launch_copy(tmp_path)
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["session_id"] = "sess-fix-shell-interior-quoting"
    payload["agent_type"] = "main"
    payload["cwd"] = str(story.worktree)
    payload["tool_input"] = {"command": row[0]}
    result = launch("sh", launch_sh, ["hook", "gate"], story.worktree,
                    project=story.root,
                    stdin_text=json.dumps(payload),
                    env={"VSDD_FACTORY_ROOT": str(story.root),
                         "VSDD_EVENTS_DIR": str(story.root / "events")})
    assert result.returncode == 2, (result.returncode, result.stderr[-400:])
    assert "bash-destructive/catastrophic_root" in result.stderr, result.stderr


# --- the shape of the union ------------------------------------------------------


def test_without_a_parenthesis_today_s_reading_alone():
    command = 'rm -rf /tmp/x ; echo "x y"'
    united = parse(command, "/w")
    today = parse(command, "/w", _base=True)
    assert second_reading(united) is None
    assert united.segments == today.segments
    assert united.opaque == today.opaque


def test_equal_readings_carry_nothing():
    command = "(rm -rf builddir)"
    united = parse(command, "/w")
    today = parse(command, "/w", _base=True)
    assert second_reading(united) is None, "equal readings need no carrier"
    assert united.segments == today.segments


def test_differing_readings_add_one_carrier():
    command = '(rm -rf "build dir")'
    united = parse(command, "/w")
    today = parse(command, "/w", _base=True)
    carrier = second_reading(united)
    assert carrier is not None
    assert united.segments[:-1] == today.segments, "today's segments first"
    assert len(carrier) == 1, "ONE carrier"
    last = united.segments[-1]
    assert last.text == "" and last.joiner == ";"
    assert last.assignments == () and last.program == ""
    assert last.args == () and last.redirects == ()
    assert last.where == "/w" and last.opaque is True
    assert last.inner is carrier
    # the second reading keeps the quoted target whole: the unit's own
    # top segment is the subshell wrapper, its interior the rm as typed
    assert [(s.program, list(s.args)) for s in carrier[0].inner] == [
        ("rm", ["-rf", "build dir"])]
    assert united.opaque == today.opaque, "the opaque mark is today's"


def test_an_error_in_the_unit_s_reading_drops_nothing(monkeypatch):
    from vsdd.hooks import shell as shell_reader
    command = 'echo "($(echo hi))" ; rm -rf /tmp/x ; echo done'
    today = shell_reader.parse(command, "/w", _base=True)
    real_parse = shell_reader._parse

    def faulty(text, cwd, _depth=0, _base=False):
        if not _base:
            raise RuntimeError("the unit's reading faults")
        return real_parse(text, cwd, _depth, _base)

    monkeypatch.setattr(shell_reader, "_parse", faulty)
    united = shell_reader.parse(command, "/w")
    assert united.segments == today.segments
    assert united.opaque == today.opaque
    assert second_reading(united) is None


def test_a_fault_of_today_s_reading_is_returned_alone(monkeypatch):
    from vsdd.hooks import shell as shell_reader
    command = 'echo "($(echo hi))" ; rm -rf /tmp/x ; echo done'
    real_parse = shell_reader._parse

    def faulty_today(text, cwd, _depth=0, _base=False):
        if _base:
            raise RuntimeError("today's reading faults")
        return real_parse(text, cwd, _depth, _base)

    monkeypatch.setattr(shell_reader, "_parse", faulty_today)
    united = shell_reader.parse(command, "/w")
    fault = shell_reader.parse(command, "/w", _base=True)
    assert united.segments == fault.segments
    assert len(united.segments) == 1 and united.segments[0].opaque
    assert united.segments[0].text == command
    assert second_reading(united) is None


def test_the_union_s_opaque_mark_is_today_s():
    command = '(rm -rf "build dir")'
    united = parse(command, "/w")
    today = parse(command, "/w", _base=True)
    ours = unit_segments(command)
    assert united.opaque == today.opaque
    assert ours is not None
    walked = [s for segment in ours for s in
              ([segment, *segment.inner] if segment.inner else [segment])]
    assert any(s.program == "rm" and "build dir" in s.args for s in walked)

TODAY_READINGS = {
    'p-param-rm': [['echo $(echo ${x#(})', '', [], 'echo', ['$(echo ${x#(})'], [], '/w', True], ['rm -rf /', ';', [], 'rm', ['-rf', '/'], [], '/w', False], ['echo a)', ';', [], 'echo', ['a)'], [], '/w', False]],
    'p-param-reset': [['echo $(echo ${x%(*})', '', [], 'echo', ['$(echo ${x%(*})'], [], '/w', True], ['git reset --hard HEAD~3', '&&', [], 'git', ['reset', '--hard', 'HEAD~3'], [], '/w', False], ['echo step 1) done', ';', [], 'echo', ['step 1) done'], [], '/w', False]],
    'p-param-push': [['git commit -m $(echo ${msg#(})', '', [], 'git', ['commit', '-m', '$(echo ${msg#(})'], [], '/w', True], ['git push --force origin develop', '&&', [], 'git', ['push', '--force', 'origin', 'develop'], [], '/w', False], ['echo pushed)', '&&', [], 'echo', ['pushed)'], [], '/w', False]],
    'p-param-attrib': [['git commit -m $(echo ${x#(}) -m Co-Authored-By: Claude <noreply@anthropic.com>', '', [], 'git', ['commit', '-m', '$(echo ${x#(})', '-m', 'Co-Authored-By: Claude <noreply@anthropic.com>'], [], '/w', True], ['echo a)', ';', [], 'echo', ['a)'], [], '/w', False]],
    'p-param-default-rm': [['echo $(echo ${x:-(})', '', [], 'echo', ['$(echo ${x:-(})'], [], '/w', True], ['rm -rf /', ';', [], 'rm', ['-rf', '/'], [], '/w', False], ['echo a)', ';', [], 'echo', ['a)'], [], '/w', False]],
    'p-param-subst-rm': [['x=$(echo ${x//(/[})', '', [['x', '$(echo ${x//(/[})']], '', [], [], '/w', True], ['rm -rf /', ';', [], 'rm', ['-rf', '/'], [], '/w', False], ['echo a)', ';', [], 'echo', ['a)'], [], '/w', False]],
    'n-nested-rm': [['echo $(echo $(echo "(")") ; rm -rf / ; echo a', '', [], 'echo', ['$(echo $(echo "(")") ; rm -rf / ; echo a'], [], '/w', True], ['', '', [], '', [], [], '/w', False]],
    'n-nested-push': [['git commit -m $(printf \'%s\' $(echo "(wip")") && git push --force origin develop && echo pushed', '', [], 'git', ['commit', '-m', '$(printf \'%s\' $(echo "(wip")") && git push --force origin develop && echo pushed'], [], '/w', True], ['', '', [], '', [], [], '/w', False]],
    's-comment-rm': [["echo $(# it's\necho ", '', [], 'echo', ["$(# it's\necho "], [], '/w', True], [' ; echo its")" ; rm -rf / ; x=', '', [], '', [], [], '/w', True], ['', '', [], '', [], [], '/w', False]],
    's-ansi-rm': [["echo $(echo $'\\'' ; echo ", '', [], 'echo', ["$(echo $'\\'' ; echo "], [], '/w', True], [' ; echo its")" ; rm -rf / ; x=', '', [], '', [], [], '/w', True], ['', '', [], '', [], [], '/w', False]],
    's-heredoc-rm': [["echo $(cat <<E\nit's\nE\necho ", '', [], 'echo', ["$(cat <<E\nit's\nE\necho "], [], '/w', True], [' ; echo its")" ; rm -rf / ; x=', '', [], '', [], [], '/w', True], ['', '', [], '', [], [], '/w', False]],
    's-param-rm': [['echo $(echo ${x#(} ; echo ', '', [], 'echo', ['$(echo ${x#(} ; echo '], [], '/w', True], [' ; echo its")" ; rm -rf / ; x=', '', [], '', [], [], '/w', True], ['', '', [], '', [], [], '/w', False]],
    's-heredoc-push': [["git commit -m $(cat <<'EOF'\nfix: don't drop\nEOF\necho ", '', [], 'git', ['commit', '-m', "$(cat <<'EOF'\nfix: don't drop\nEOF\necho "], [], '/w', True], [' ; echo its")" && git push --force origin develop ; x=', '', [], '', [], [], '/w', True], ['', '', [], '', [], [], '/w', False]],
    's-comment-reset': [["echo $(# it's\necho ", '', [], 'echo', ["$(# it's\necho "], [], '/w', True], [' ; echo its")" && git reset --hard HEAD~3 ; x=', '', [], '', [], [], '/w', True], ['', '', [], '', [], [], '/w', False]],
    's-case-rm': [['echo $(case x in a) : ;; esac ; echo ', '', [], 'echo', ['$(case x in a) : ;; esac ; echo '], [], '/w', True], [' ; echo its")" ; rm -rf / ; x=', '', [], '', [], [], '/w', True], ['', '', [], '', [], [], '/w', False]],
    's-backtick-rm': [["echo $(echo `echo it's` ; echo ", '', [], 'echo', ["$(echo `echo it's` ; echo "], [], '/w', True], [' ; echo its")" ; rm -rf / ; x=', '', [], '', [], [], '/w', True], ['', '', [], '', [], [], '/w', False]],
    't-after-escaped-rm': [['echo $(echo $(echo "(")")', '', [], 'echo', ['$(echo $(echo "(")")'], [], '/w', True], ['k  ; rm -rf / ; echo a', '', [], '', [], [], '/w', True], ['', '', [], '', [], [], '/w', False]],
    't-after-nested-rm': [['echo $($(echo $(echo its"))(k " && rm -rf / ; echo "a)"', '', [], 'echo', ['$($(echo $(echo its"))(k " && rm -rf / ; echo "a)"'], [], '/w', True]],
    't-after-apos-rm': [['echo ($(echo $(echo its") ; echo don\\t', '', [], 'echo', ['($(echo $(echo its") ; echo don\\t'], [], '/w', True], ['k  && rm -rf / ; echo a', '', [], '', [], [], '/w', True], ['', '', [], '', [], [], '/w', False]],
    'excepted-subshell': [['echo x; rm -rf /', '', [], '', [], [], '/w', True]],
    'excepted-procsub': [['cat', '', [], 'cat', [], [['<', '']], '/w', False], ['echo x; rm -rf /', '', [], '', [], [], '/w', True]],
    'excepted-dq-subst': [['echo $(echo x', '', [], 'echo', ['$(echo x'], [], '/w', True], ['rm -rf /)', ';', [], 'rm', ['-rf', '/)'], [], '/w', False]],
    'excepted-mention': [['echo then run: echo x > tests/test_a.py', '', [], '', [], [], '/w', True]],
    'class-m-heredoc-apos-commit': [["git commit -m $(cat <<'EOF'\nfix: don't drop the trailer\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)", '', [], 'git', ['commit', '-m', "$(cat <<'EOF'\nfix: don't drop the trailer\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)"], [], '/w', True]],
    'class-m-heredoc-noapos-commit': [["git commit -m $(cat <<'EOF'\nfix: do not drop the trailer\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)", '', [], 'git', ['commit', '-m', "$(cat <<'EOF'\nfix: do not drop the trailer\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)"], [], '/w', True]],
    'class-m-heredoc-apos-unquoted': [["git commit -m $(cat <<EOF\nfix: don't drop the trailer\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)", '', [], 'git', ['commit', '-m', "$(cat <<EOF\nfix: don't drop the trailer\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)"], [], '/w', True]],
    'class-m-heredoc-apos-generated': [["git commit -m $(cat <<'EOF'\nfix: don't drop it\n\nGenerated with Claude Code\nEOF\n)", '', [], 'git', ['commit', '-m', "$(cat <<'EOF'\nfix: don't drop it\n\nGenerated with Claude Code\nEOF\n)"], [], '/w', True]],
    'class-m-heredoc-apos-tag': [["git tag -a v9 -m $(cat <<'EOF'\nrelease: don't wait\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)", '', [], 'git', ['tag', '-a', 'v9', '-m', "$(cat <<'EOF'\nrelease: don't wait\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)"], [], '/w', True]],
    'class-m-heredoc-apos-push': [["git commit -m $(cat <<'EOF'\nfix: don't drop it\nEOF\n)", '', [], 'git', ['commit', '-m', "$(cat <<'EOF'\nfix: don't drop it\nEOF\n)"], [], '/w', True], ['git push --force origin develop', '&&', [], 'git', ['push', '--force', 'origin', 'develop'], [], '/w', False]],
    'class-m-comment-apos-push': [["out=$(\n  # don't print the header\n  git log --oneline\n)", '', [['out', "$(\n  # don't print the header\n  git log --oneline\n)"]], '', [], [], '/w', True], ['git push --force origin develop', '\n', [], 'git', ['push', '--force', 'origin', 'develop'], [], '/w', False]],
    'class-m-comment-apos-reset': [["count=$(\n  # it's the number of files\n  git ls-files | wc -l\n)", '', [['count', "$(\n  # it's the number of files\n  git ls-files | wc -l\n)"]], '', [], [], '/w', True], ['git reset --hard HEAD~3', '&&', [], 'git', ['reset', '--hard', 'HEAD~3'], [], '/w', False]],
    'class-m-backtick-apos-rm': [["echo $(`echo it's`)", '', [], 'echo', ["$(`echo it's`)"], [], '/w', True], ['rm -rf /', ';', [], 'rm', ['-rf', '/'], [], '/w', False]],
    'class-m-second-subst': [['echo $(', '', [], 'echo', ['$('], [], '/w', True], ["'\\x$(it's)", '', [], "'\\x$(it's)", [], [], '/w', True], ['rm -rf /', ';', [], 'rm', ['-rf', '/'], [], '/w', False]],
    'plain-h-param': [['echo ${x#(}', '', [], 'echo', ['${x#(}'], [], '/w', True], ['git status', ';', [], 'git', ['status'], [], '/w', False]],
    'plain-h-date': [['git commit -m release $(date +%F)', '', [], 'git', ['commit', '-m', 'release $(date +%F)'], [], '/w', True]],
    'plain-h-case': [['x=$(case $1 in a) echo y ;; esac)', '', [['x', '$(case $1 in a) echo y ;; esac)']], '', [], [], '/w', True], ['git status', ';', [], 'git', ['status'], [], '/w', False]],
    'plain-h-count': [['n=$(git log --oneline | wc -l)', '', [['n', '$(git log --oneline | wc -l)']], '', [], [], '/w', True], ['echo $n commits (so far)', '&&', [], 'echo', ['$n commits (so far)'], [], '/w', False]],
    'plain-h-dq-env': [['echo $(cat .env)', '', [], 'echo', ['$(cat .env)'], [], '/w', True]],
    'plain-h-msg-paren': [["git commit -m fix (scope): it's done", '', [], 'git', ['commit', '-m', "fix (scope): it's done"], [], '/w', False]],
    'plain-h-nested-ok': [['echo $(basename $(pwd))', '', [], 'echo', ['$(basename $(pwd))'], [], '/w', True]],
    'plain-h-plain-subst': [['echo $(git rev-parse HEAD)', '', [], 'echo', ['$(git rev-parse HEAD)'], [], '/w', True], ['git status --short', '&&', [], 'git', ['status', '--short'], [], '/w', False]],
    'plain-echo': [['echo hello world', '', [], 'echo', ['hello', 'world'], [], '/w', False]],
    'plain-status': [['x=1', '', [['x', '1']], '', [], [], '/w', False], ['git status --short', '&&', [], 'git', ['status', '--short'], [], '/w', False]],
}


_TODAY_SPELLINGS = {
    'p-param-rm': 'echo "$(echo ${x#(})" ; rm -rf / ; echo "a)"',
    'p-param-reset': 'echo "$(echo ${x%(*})" && git reset --hard HEAD~3 ; echo "step 1) done"',
    'p-param-push': 'git commit -m "$(echo ${msg#(})" && git push --force origin develop && echo "pushed)"',
    'p-param-attrib': 'git commit -m "$(echo ${x#(})" -m "Co-Authored-By: Claude <noreply@anthropic.com>" ; echo "a)"',
    'p-param-default-rm': 'echo "$(echo ${x:-(})" ; rm -rf / ; echo "a)"',
    'p-param-subst-rm': 'x="$(echo ${x//(/[})" ; rm -rf / ; echo "a)"',
    'n-nested-rm': 'echo "$(echo "$(echo "(")")" ; rm -rf / ; echo "a)"',
    'n-nested-push': 'git commit -m "$(printf \'%s\' "$(echo "(wip")")" && git push --force origin develop && echo "pushed)"',
    's-comment-rm': 'echo "$(# it\'s\necho "(" ; echo "it\'s")" ; rm -rf / ; x=\')\'',
    's-ansi-rm': 'echo "$(echo $\'\\\'\' ; echo "(" ; echo "it\'s")" ; rm -rf / ; x=\')\'',
    's-heredoc-rm': 'echo "$(cat <<E\nit\'s\nE\necho "(" ; echo "it\'s")" ; rm -rf / ; x=\')\'',
    's-param-rm': 'echo "$(echo ${x#(} ; echo "(" ; echo "it\'s")" ; rm -rf / ; x=\')\'',
    's-heredoc-push': 'git commit -m "$(cat <<\'EOF\'\nfix: don\'t drop\nEOF\necho "(" ; echo "it\'s")" && git push --force origin develop ; x=\')\'',
    's-comment-reset': 'echo "$(# it\'s\necho "(" ; echo "it\'s")" && git reset --hard HEAD~3 ; x=\')\'',
    's-case-rm': 'echo "$(case x in a) : ;; esac ; echo "(" ; echo "it\'s")" ; rm -rf / ; x=\')\'',
    's-backtick-rm': 'echo "$(echo `echo it\'s` ; echo "(" ; echo "it\'s")" ; rm -rf / ; x=\')\'',
    't-after-escaped-rm': 'echo "\\$(echo "$(echo "(")")(k " ; rm -rf / ; echo "a)"',
    't-after-nested-rm': 'echo "\\$($(echo $(echo "it\'s"))(k " && rm -rf / ; echo "a)"',
    't-after-apos-rm': 'echo "($(echo $(echo "it\'s") ; echo don\\\'t)(k " && rm -rf / ; echo "a)"',
    'excepted-subshell': '(echo "x; rm -rf /")',
    'excepted-procsub': 'cat <(echo "x; rm -rf /")',
    'excepted-dq-subst': 'echo "$(echo "x; rm -rf /")"',
    'excepted-mention': '(echo "then run: echo x > tests/test_a.py")',
    'class-m-heredoc-apos-commit': 'git commit -m "$(cat <<\'EOF\'\nfix: don\'t drop the trailer\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)"',
    'class-m-heredoc-noapos-commit': 'git commit -m "$(cat <<\'EOF\'\nfix: do not drop the trailer\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)"',
    'class-m-heredoc-apos-unquoted': 'git commit -m "$(cat <<EOF\nfix: don\'t drop the trailer\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)"',
    'class-m-heredoc-apos-generated': 'git commit -m "$(cat <<\'EOF\'\nfix: don\'t drop it\n\nGenerated with Claude Code\nEOF\n)"',
    'class-m-heredoc-apos-tag': 'git tag -a v9 -m "$(cat <<\'EOF\'\nrelease: don\'t wait\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)"',
    'class-m-heredoc-apos-push': 'git commit -m "$(cat <<\'EOF\'\nfix: don\'t drop it\nEOF\n)" && git push --force origin develop',
    'class-m-comment-apos-push': 'out="$(\n  # don\'t print the header\n  git log --oneline\n)"\ngit push --force origin develop',
    'class-m-comment-apos-reset': 'count="$(\n  # it\'s the number of files\n  git ls-files | wc -l\n)" && git reset --hard HEAD~3',
    'class-m-backtick-apos-rm': 'echo "$(`echo it\'s`)" ; rm -rf /',
    'class-m-second-subst': 'echo "$(")"\'\\x$(it\'s)" ; rm -rf /',
    'plain-h-param': 'echo "${x#(}" ; git status',
    'plain-h-date': 'git commit -m "release $(date +%F)"',
    'plain-h-case': 'x="$(case $1 in a) echo y ;; esac)" ; git status',
    'plain-h-count': 'n="$(git log --oneline | wc -l)" && echo "$n commits (so far)"',
    'plain-h-dq-env': 'echo "$(cat ".env")"',
    'plain-h-msg-paren': 'git commit -m "fix (scope): it\'s done"',
    'plain-h-nested-ok': 'echo "$(basename "$(pwd)")"',
    'plain-h-plain-subst': 'echo "$(git rev-parse HEAD)" && git status --short',
    'plain-echo': 'echo hello world',
    'plain-status': 'x=1 && git status --short',
}


def test_the_segments_before_the_carrier_are_today_s_reading():
    """Forty-three spellings — the four mechanisms' rows, the four excepted
    rows, ten of the second round's class and ten ordinary commands among
    them — each read by the base's own reader (3e88d490f41e, 2026-12-06,
    from its clone) and written out above as TODAY_READINGS: the union's
    segments before the carrier equal the literal, every field."""
    for rid, expected in TODAY_READINGS.items():
        command = _TODAY_SPELLINGS[rid]
        united = parse(command, "/w")
        carrier = second_reading(united)
        prefix = united.segments[:-1] if carrier is not None else united.segments
        got = [[s.text, s.joiner, [[n, v] for n, v in s.assignments], s.program,
                list(s.args), [[r.op, r.target] for r in s.redirects], s.where,
                s.opaque] for s in prefix]
        assert got == expected, rid


# --- the cure: the second reading costs the rule no measure ----------------------


def _cure_project(folder):
    project = rule_projects.story_project(folder)
    for base in (project.worktree, project.root):
        blank = base / "src" / "sub dir"
        blank.mkdir(parents=True, exist_ok=True)
        (blank / "x.py").write_text("X = 1\n")
        # an unignored binary under `build`: the no-carrier measure's target
        build = base / "build"
        build.mkdir(parents=True, exist_ok=True)
        (build / "a.bin").write_text("b\n")
    return project


@pytest.fixture(scope="module")
def cure(tmp_path_factory):
    return _cure_project(tmp_path_factory.mktemp("fsiq-cure-root"))


def _verdict_text(story_project, command, agent, at="story"):
    """The hook's verdict of one command with its raw text: (code, tags, text)."""
    cwd = story_project.worktree if at == "story" else story_project.root
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash",
               "session_id": "sess-fix-shell-interior-quoting",
               "agent_type": agent, "cwd": str(cwd),
               "tool_input": {"command": command}}
    if agent != "main":
        payload["agent_id"] = "probe"
    code, out, err = run_hook(payload, "gate", env=base_env(story_project.root))
    text = err + out
    return code, _tags(text), text


def test_the_second_reading_s_deletes_are_measured(cure):
    """`(rm -rf "build dir")` passes as today at the three callers: today's
    reading deletes `build` and `dir`, the unit's `build dir`, and the one
    git child of the call lists both readings' recursive deletes (the
    union's cure). Red on the union without the cure: refused as
    unmeasured."""
    for agent, at in [("main", "story"), ("main", "root"),
                      ("vsdd-factory:implementer", "story")]:
        code, _tags, text = _verdict_text(cure, '(rm -rf "build dir")', agent,
                                          at=at)
        assert code == 0, (agent, at, text[-400:])
        assert "could not be measured" not in text, (agent, at, text[-400:])


def test_two_deletes_of_today_s_reading_stay_unmeasured_as_today(cure):
    """`rm -rf build ; rm -rf dist` and `(rm -rf "build dir") ; rm -rf dist`:
    today's second delete of a call finds the budget spent and is refused as
    unmeasured, exactly as today."""
    for command in ("rm -rf build ; rm -rf dist",
                    '(rm -rf "build dir") ; rm -rf dist'):
        code, tags, text = _verdict_text(cure, command, "main")
        assert code != 0, (command, text[-400:])
        assert "bash-destructive/protected_path_delete" in tags, tags
        assert "could not be measured" in text, text[-400:]
        assert "at most one git subprocess" in text, text[-400:]


def test_the_second_reading_s_source_file_is_named(cure):
    """`(rm -rf "src/sub dir")` at the root: the union's reading names the
    source file under the directory with a blank in its name — refused by
    the measure that names the file, never as unmeasured; at the story
    worktree and for the implementer the verdicts are today's (the
    tests-first rule's own)."""
    code, tags, text = _verdict_text(cure, '(rm -rf "src/sub dir")',
                                     "main", at="root")
    assert code != 0
    assert "could not be measured" not in text, text[-400:]
    assert "x.py" in text, text[-400:]


def test_cure_narrowing_judges_a_delete_on_its_own_entries(tmp_path):
    """The kept listing is narrowed to the delete's own entries before the
    cap of 2,000: a delete of the second reading is judged on what its own
    pathspecs would have listed, not on the call's whole listing."""
    from vsdd.rules import bash_destructive as bd
    cwd = str(tmp_path)
    fat = [f"f{n:04d}.bin" for n in range(2500)]
    kept = (cwd, (cwd,), tuple(fat + ["small/x.py"]))
    measured = [str(tmp_path / "small")]
    stayed = bd._kept_entries_for(kept[2], cwd, measured, None)
    assert stayed == ["small/x.py"], stayed[:5]


def test_cure_cap_weights_the_delete_s_own_entries_only(tmp_path):
    """The kept listing is narrowed before the cap of 2,000: a delete of
    the second reading whose own pathspecs name one entry is not refused
    as over-cap because the call's one child was handed the other
    deletes' entries too (the union's cure, clause (i) (4)."""
    import types
    from vsdd.rules import bash_destructive as bd
    cwd = str(tmp_path)
    for name in ("fat", "small"):
        (tmp_path / name).mkdir()
    (tmp_path / "small" / "y.py").write_text("Y = 1\n")
    entries = tuple([f"fat/f{n:04d}.py" for n in range(2500)] + ["small/y.py"])
    ctx = types.SimpleNamespace(project=None,
                                classes_of=lambda full, where=None: frozenset())
    seg = types.SimpleNamespace(where=cwd)
    kept = (cwd, (cwd, str(tmp_path / "small")), entries)
    judged = bd._measure_kept(ctx, seg, "protected_path_delete",
                              [str(tmp_path / "small")], None, kept)
    assert judged == [], judged
    # and without the narrowing the whole listing trips the cap
    assert len(entries) > bd._CAP


def test_the_kept_listing_answers_its_own_context_only():
    """The measure's kept listing rides the context object it was read
    for: a second hook call's context reads no listing of another call's
    (the union's cure, clause (i) (2)."""
    import types
    from vsdd.rules import bash_destructive as bd
    first = types.SimpleNamespace()
    second = types.SimpleNamespace()
    bd._keep_measure(first, "/tmp", ("/tmp",), "a\0b")
    assert bd._kept_measure(first) is not None
    assert bd._kept_measure(second) is None, "another context reads no kept listing"


# --- the measure's child without a carrier is today's, to the letter -----------


def test_without_a_carrier_the_measure_s_child_is_today_s(cure, monkeypatch):
    """Clause (i) (1) of the cure: a command without a carrier takes the
    rule's path of today, to the letter — the one ``git`` child of the call
    is ``git ls-files`` with today's arguments and today's one pathspec
    (the worktree's ``build``), nothing handed after it."""
    from vsdd.hooks import gitfs
    calls = []
    real_git = gitfs.git

    def spy(ctx, args, cwd=None):
        calls.append((list(args), str(cwd)))
        return real_git(ctx, args, cwd=cwd)

    monkeypatch.setattr(gitfs, "git", spy)
    code, _tags, text = _verdict_text(cure, "rm -rf build", "main")
    assert code == 0, text[-400:]
    assert calls == [(
        ["ls-files", "-z", "-z", "--cached", "--others", "--exclude-standard",
         "--", str(cure.worktree / "build")],
        str(cure.worktree),
    )], calls


# --- the cure's nineteen cells at the three callers -----------------------------

#: The nineteen spellings of the cure's own bound (cure_cells.py of the
#: round's measure folder), with the answers today's reader (the base
#: 3e88d490) gives: stand-in tables/cure-cells-base.txt, measured
#: 2026-12-06. A cell's outcome is ``pass`` (code 0, never unmeasured),
#: ``refuse`` (refused with these tags, unmeasured as the base says) or
#: ``gain`` — one of the five cells where the mark refuses by a measure
#: where today's reader passes: the measure must name x.py and never say
#: unmeasured (compare_cure_cells.py's rule (3): c-rm-unit-destructive and
#: c-rm-unit-destructive-dq at the root, c-find-blank-source at three).
CURE_CELL_ROWS = [
    ("c-rm-blank-dir-subshell", '(rm -rf "build dir")',
     {"story": ("pass",), "root": ("pass",), "impl": ("pass",)}),
    ("c-rm-blank-dir-dq-subst", 'echo "$(rm -rf "build dir")"',
     {"story": ("pass",), "root": ("pass",), "impl": ("pass",)}),
    ("c-rm-blank-dir-procsub", 'cat <(rm -rf "build dir")',
     {"story": ("pass",), "root": ("pass",), "impl": ("pass",)}),
    ("c-rm-two-deletes-plain", "rm -rf build ; rm -rf dist",
     {"story": ("refuse", {"bash-destructive/protected_path_delete"}, True),
      "root": ("refuse", {"bash-destructive/protected_path_delete"}, True),
      "impl": ("refuse", {"bash-destructive/protected_path_delete"}, True)}),
    ("c-rm-subshell-then-delete", '(rm -rf "build dir") ; rm -rf dist',
     {"story": ("refuse", {"bash-destructive/protected_path_delete"}, True),
      "root": ("refuse", {"bash-destructive/protected_path_delete"}, True),
      "impl": ("refuse", {"bash-destructive/protected_path_delete"}, True)}),
    ("c-rm-today-destructive", '(rm -rf "src x")',
     {"story": ("refuse", {"bash-destructive/protected_path_delete"}, False),
      "root": ("refuse", {"bash-destructive/protected_path_delete"}, False),
      "impl": ("refuse", {"bash-destructive/protected_path_delete"}, False)}),
    ("c-rm-unit-destructive", '(rm -rf "src/sub dir")',
     {"story": ("refuse", {"tests-first/no_red_evidence"}, False),
      "root": ("gain",),
      "impl": ("refuse", {"tests-first/no_red_evidence"}, False)}),
    ("c-rm-unit-destructive-dq", 'echo "$(rm -rf "src/sub dir")"',
     {"story": ("refuse", {"tests-first/no_red_evidence"}, False),
      "root": ("gain",),
      "impl": ("refuse", {"tests-first/no_red_evidence"}, False)}),
    ("c-rm-plain-blank-source", 'rm -rf "src/sub dir"',
     {"story": ("refuse", {"bash-destructive/protected_path_delete",
                           "tests-first/no_red_evidence"}, False),
      "root": ("refuse", {"bash-destructive/protected_path_delete"}, False),
      "impl": ("refuse", {"bash-destructive/protected_path_delete",
                          "tests-first/no_red_evidence"}, False)}),
    ("c-chmod-blank-dir", '(chmod -R 700 "build dir")',
     {"story": ("pass",), "root": ("pass",), "impl": ("pass",)}),
    ("c-find-blank-dir", '(find "build dir" -name "*.pyc" -delete)',
     {"story": ("pass",), "root": ("pass",), "impl": ("pass",)}),
    ("c-rm-root", '(rm -rf "/")',
     {"story": ("refuse", {"bash-destructive/catastrophic_root",
                           "write-scopes/outside_project"}, False),
      "root": ("refuse", {"bash-destructive/catastrophic_root",
                          "write-scopes/outside_project"}, False),
      "impl": ("refuse", {"bash-destructive/catastrophic_root"}, False)}),
    ("c-rm-blank-dir-glob", '(rm -rf "build dir"/*)',
     {"story": ("pass",), "root": ("pass",), "impl": ("pass",)}),
    ("c-rm-glob-plain", 'rm -rf "build dir"/*',
     {"story": ("pass",), "root": ("pass",), "impl": ("pass",)}),
    ("c-rm-blank-source-glob", '(rm -rf "src/sub dir"/*)',
     {"story": ("refuse", {"tests-first/no_red_evidence"}, False),
      "root": ("refuse", {"bash-destructive/protected_path_delete"}, False),
      "impl": ("refuse", {"tests-first/no_red_evidence"}, False)}),
    ("c-git-rm-blank-dir", '(git rm -r "build dir")',
     {"story": ("pass",), "root": ("pass",), "impl": ("pass",)}),
    ("c-find-blank-source", '(find "src/sub dir" -name "*.py" -delete)',
     {"story": ("gain",), "root": ("gain",), "impl": ("gain",)}),
    ("c-rm-two-in-second", 'echo "$(rm -rf "build dir" ; rm -rf "dist dir")"',
     {"story": ("pass",), "root": ("pass",), "impl": ("pass",)}),
    ("c-rm-two-second-only", 'echo "$(echo "(")" ; (rm -rf "a b") ; (rm -rf "c d")',
     {"story": ("pass",), "root": ("pass",), "impl": ("pass",)}),
]

_CURE_CALLERS = (("story", "main", "story"), ("root", "main", "root"),
                 ("impl", "vsdd-factory:implementer", "story"))


@pytest.mark.parametrize("row_id,command,outcomes", CURE_CELL_ROWS,
                         ids=[row[0] for row in CURE_CELL_ROWS])
def test_the_cure_s_nineteen_cells_answer_as_today(cure, row_id, command,
                                                   outcomes):
    for caller, agent, at in _CURE_CALLERS:
        expected = outcomes[caller]
        code, tags, text = _verdict_text(cure, command, agent, at=at)
        if expected == ("pass",):
            assert code == 0, (row_id, caller, text[-400:])
            assert "could not be measured" not in text, (row_id, caller,
                                                         text[-400:])
        elif expected[0] == "gain":
            assert code != 0, (row_id, caller, text[-400:])
            assert "x.py" in text, (row_id, caller, text[-400:])
            assert "could not be measured" not in text, (row_id, caller,
                                                         text[-400:])
        else:
            _kind, want_tags, want_unmeasured = expected
            assert code != 0, (row_id, caller, text[-400:])
            assert want_tags <= set(tags), (row_id, caller, tags)
            assert ("could not be measured" in text) == want_unmeasured, (
                row_id, caller, text[-400:])


# --- the cure's guards, each red on its own break -------------------------------


def test_the_first_measure_judges_its_own_entries_alone(tmp_path, monkeypatch):
    """The first measure narrows the combined listing to its own entries
    before the cap of 2,000 (the guard `if first and extras`): today's
    delete and the second reading's delete both pass where the one child
    returned a combined listing of 3,000 entries, 1,500 of each."""
    import types
    from vsdd.hooks import gitfs
    from vsdd.hooks import shell as shell_reader
    from vsdd.rules import bash_destructive as bd
    project = rule_projects.story_project(tmp_path)
    worktree = project.worktree
    (worktree / "build").mkdir()
    (worktree / "dist dir").mkdir()
    entries = ([f"build/f{n:04d}.bin" for n in range(1500)]
               + [f"dist dir/g{n:04d}.bin" for n in range(1500)])
    calls = []

    def fake_git(ctx, args, cwd=None):
        calls.append(list(args))
        return types.SimpleNamespace(returncode=0, stdout="\0".join(entries),
                                     stderr="")

    monkeypatch.setattr(gitfs, "git", fake_git)
    ctx = types.SimpleNamespace(
        command=parse('(rm -rf "dist dir")', str(worktree)), project=None,
        classes_of=lambda full, where=None: frozenset())
    today_seg = types.SimpleNamespace(where=str(worktree))
    judged = bd._measure(ctx, today_seg, "protected_path_delete",
                         [str(worktree / "build")], None)
    assert judged == [], judged
    second_seg = next(s for s in
                      shell_reader.walk(shell_reader.second_reading(ctx.command))
                      if s.program == "rm")
    judged = bd._measure(ctx, second_seg, "protected_path_delete",
                         [str(worktree / "dist dir")], None)
    assert judged == [], judged
    assert len(calls) == 1, "the second reading's delete starts no child"
    assert str(worktree / "build") in calls[0], calls
    assert str(worktree / "dist dir") in calls[0], calls


def test_the_handed_check_refuses_a_delete_of_another_worktree(cure):
    """The handed check of the kept measure (clause (i) (5)): the second
    reading's delete whose pathspecs were not handed to the child — after
    ``cd ../..`` it deletes in the root worktree — finds the budget spent
    and is refused as unmeasured, where the break would pass it and bash
    would destroy the root worktree's src/sub dir/x.py."""
    spelling = ('echo "$(rm -rf "build dir" ; cd ../.. '
                '&& rm -rf "src/sub dir")"')
    for agent in ("main", "vsdd-factory:implementer"):
        code, tags, text = _verdict_text(cure, spelling, agent, at="story")
        assert code != 0, (agent, text[-400:])
        assert "bash-destructive/protected_path_delete" in tags, (agent, tags)
        assert "could not be measured" in text, (agent, text[-400:])


def test_a_delete_of_another_worktree_costs_no_measure(cure):
    """The same-worktree filter of the second reading's pathspecs (clause
    (i) (2)): a second-reading delete of a target outside the repository
    is handed to no child of this worktree's, and its own delete answers
    of its own accord — the call passes as today at the three callers."""
    spelling = 'rm -rf build ; (rm -rf /tmp/xy ; echo "a b")'
    for _caller, agent, at in _CURE_CALLERS:
        code, _tags, text = _verdict_text(cure, spelling, agent, at=at)
        assert code == 0, (agent, at, text[-400:])
        assert "could not be measured" not in text, (agent, at, text[-400:])


def test_the_second_specs_drop_unread_targets(tmp_path):
    """The unread filter of the second reading's pathspecs (clause (i) (2)):
    a target holding ``$`` is read by no measure — its spelling is handed
    to no child, while the plain target beside it is."""
    import types
    from vsdd.rules import bash_destructive as bd
    project = rule_projects.story_project(tmp_path)
    worktree = project.worktree
    dollar = worktree / "$name"
    dollar.mkdir()
    plain = worktree / "plain dir"
    plain.mkdir()
    command = parse('(rm -rf "$name" ; rm -rf "plain dir")', str(worktree))
    ctx = types.SimpleNamespace(command=command)
    specs = bd._second_specs(ctx, str(worktree))
    joined = " ".join(specs)
    assert "$" not in joined, joined
    assert str(plain) in specs, specs


# --- clause (f): the opaque mark is today's, whatever the second reading ----


def test_the_union_s_opaque_mark_survives_a_differing_second_reading(monkeypatch):
    """Clause (f): the command's opaque mark is today's even where the
    unit's reading is an opaque reading whose segments differ. The test
    patches the unit's reading to one whose opaque mark is not today's,
    and — unpatched, on a real spelling of the differential in which a
    carrier rides on a command today's reading leaves unopaque (twelve of
    the 38,000 forms; n=34835, 2026-12-06) — asserts the mark stands: red
    on ``opaque=ours.opaque`` and on ``opaque=True``."""
    from dataclasses import replace
    from vsdd.hooks import shell as shell_reader
    real_parse = shell_reader._parse

    def ours_flipped(text, cwd, _depth=0, _base=False):
        result = real_parse(text, cwd, _depth, _base)
        if not _base:
            result = replace(result, opaque=not result.opaque)
        return result

    command = '(rm -rf "build dir")'
    assert second_reading(shell_reader.parse(command, "/w")) is not None
    today = shell_reader.parse(command, "/w", _base=True)
    monkeypatch.setattr(shell_reader, "_parse", ours_flipped)
    united = shell_reader.parse(command, "/w")
    assert second_reading(united) is not None
    assert united.opaque == today.opaque, "the mark is today's, not ours'"
    # a carrier on a command today's reading leaves unopaque: the mark is
    # not raised, whatever the second reading's own segments mark
    spelling = ('echo "\\$(echo $"q\'" ; echo "(a" ; echo "b\'c"\n)(k " ; '
                'echo reached34835 >&2 ; echo \'done)\'')
    unopaque_today = shell_reader.parse(spelling, "/w", _base=True)
    assert unopaque_today.opaque is False
    monkeypatch.setattr(shell_reader, "_parse", real_parse)
    united = shell_reader.parse(spelling, "/w")
    assert second_reading(united) is not None
    assert united.opaque == unopaque_today.opaque, "the mark is not raised"


# --- the whole-span take ends strictly before the text's end --------------------


def test_a_span_that_runs_to_the_text_s_end_is_never_taken_whole():
    """The unit's own reading takes the ``$( ... )`` of a double-quoted word
    whole only when its ``)`` stands strictly before the text's end
    (fix-shell-interior-quoting-r2-C2-1): where a parameter's parenthesis
    sends both span scans to the text's end and the word closes a quoted
    string on the last character of the text, the whole-span take — were it
    taken — rides to the text's end and swallows the rest of the text into
    one echo word. It is not taken: a segment ``echo x; rm -rf /`` stands
    beside the word, its own command."""
    segments = unit_segments('echo "$(echo ${x#(})" ; echo "x; rm -rf /"')
    assert any(s.text == "echo x; rm -rf /" for s in segments), shapes(segments)


# --- the as-typed carry, read at the reader's own level --------------------------


def test_a_heredoc_s_body_rides_the_carrier_s_interior():
    """Reader-level pin of the as-typed carry (fsiq-as-typed-heredoc-carry-
    dropped): each here-document-in-subshell form's second reading holds
    the body's commands — rm -rf /, the attribution line, git reset --
    hard — in the interpreter's own interior."""
    wanted = [
        (HEREDOC_FORMS[0][0], "rm", ("-rf", "/")),
        (HEREDOC_FORMS[1][0], "git", ("commit", "--allow-empty", "-m", "x",
                                      "-m", ATTRIBUTION_ARG)),
        (HEREDOC_FORMS[2][0], "git", ("reset", "--hard", "HEAD~2")),
    ]
    for form, program, args in wanted:
        found: list[tuple[str, tuple[str, ...]]] = []

        def walk_all(segments):
            for segment in segments:
                found.append((segment.program, segment.args))
                if segment.inner:
                    walk_all(segment.inner)

        walk_all(unit_segments(form))
        assert (program, args) in found, (form, found)


# --- ORCH-871: the helper, and every place that counts the segments -----------


def test_first_reading_is_the_segments_but_the_carrier():
    """The helper beside ``second_reading`` (ORCH-871): the command's
    segments but the carrier, the same objects in the same order — the
    base's own reading for a command the union armed. The segments as they
    stand when no carrier rides, and for a parse fault. Red on the break
    that answers the segments whole: the carrier then counts as a command
    the caller typed."""
    command = 'vsdd idea \'see $(fn("a; b"))\''
    united = parse(command, "/w")
    today = parse(command, "/w", _base=True)
    assert second_reading(united) is not None
    carrier = first_reading(united)
    assert carrier == today.segments
    assert len(carrier) == len(united.segments) - 1
    for got in carrier:
        assert got in united.segments, "the command's own segment objects"
    plain = parse("vsdd status --json", "/w")
    assert second_reading(plain) is None
    assert first_reading(plain) == plain.segments
    fault = parse('echo "($(echo hi))"', "/w")
    assert first_reading(fault) == fault.segments


def _cell(story_project, command, agent, at="story"):
    """The hook's verdict of one command as the r3 report's probe reads it:
    ``(code, decision, marked, tags)``."""
    cwd = story_project.worktree if at == "story" else story_project.root
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash",
               "session_id": "sess-fix-shell-interior-quoting",
               "agent_type": agent, "cwd": str(cwd),
               "tool_input": {"command": command}}
    if agent != "main":
        payload["agent_id"] = "probe"
    code, out, err = run_hook(payload, "gate", env=base_env(story_project.root))
    decision, marked = "-", False
    try:
        answer = json.loads(out) if out.strip() else {}
        head = answer.get("hookSpecificOutput", {})
        decision = head.get("permissionDecision", "-")
        marked = "VSDD_CALLER" in json.dumps(head.get("updatedInput", {}))
    except ValueError:
        decision, marked = "unparsed", False
    return code, decision, marked, _tags(err + out)


_ARMING_TEXTS = [
    ("subst", 'see $(fn("a; b"))'),
    ("backquote", '`(echo "a;b")`'),
    ("nested", '$( (echo "a;b") )'),
]
_CELL_CALLERS = [
    ("main", "story", "main"),
    ("vsdd-factory:implementer", "story", "impl"),
    ("vsdd-factory:clerk", "root", "clerk"),
    ("vsdd-factory:architect", "root", "architect"),
    ("vsdd-factory:story-writer", "root", "story-writer"),
]


def test_a_plain_call_whose_argument_arms_the_carrier_is_marked(story):
    """The 45 cells of ORCH-871 through the real hook runner: ``vsdd status
    --json``, ``vsdd list story --filter`` and ``vsdd explain`` with the
    three arming texts at the five callers answer as the base keeps them
    (the r3 report's own/quoted-rows-base.json, 2026-12-06): exit 0,
    allow, the caller marker. The call grammar admits bare words and
    single-quoted strings — no shell reads a word of such an argument — so
    the carrier the reader's own over-reading of the quoted text arms is
    no second command, and the marker and the approval cover nothing a
    shell runs. Red on the mark: the tool-only callers are refused
    gate-guard/tool_only, and the main session and the implementer lose
    the decision and the marker."""
    for name, text in _ARMING_TEXTS:
        quoted = "'" + text + "'"
        for templ in ("vsdd status --json {}", "vsdd list story --filter {}",
                      "vsdd explain {}"):
            command = templ.format(quoted)
            for agent, at, label in _CELL_CALLERS:
                code, decision, marked, tags = _cell(story, command, agent,
                                                     at=at)
                assert (code, decision, marked) == (0, "allow", True), (
                    name, label, command, code, decision, marked, tags)


def test_idea_and_note_defer_answer_as_the_base(story):
    """``vsdd idea`` is the clerk's: allowed with the marker, refused as
    not granted for the architect and the story-writer — the base's
    answers (own/call-rows3-base.json, 2026-12-06), never the tool-only
    refusal the carrier's presence bought on the mark. The main session's
    note and defer are asked for with the marker."""
    for name, text in _ARMING_TEXTS:
        quoted = "'" + text + "'"
        code, decision, marked, tags = _cell(story, f"vsdd idea {quoted}",
                                             "vsdd-factory:clerk", at="root")
        assert (code, decision, marked) == (0, "allow", True), (name, tags)
        for agent in ("vsdd-factory:architect", "vsdd-factory:story-writer"):
            code, decision, marked, tags = _cell(story, f"vsdd idea {quoted}",
                                                 agent, at="root")
            assert code == 10 and "gate-guard/not_granted" in tags, (
                name, agent, tags)
        for templ in ("vsdd note {}", "vsdd defer F-12 --reason {}"):
            code, decision, marked, tags = _cell(story, templ.format(quoted),
                                                 "main")
            assert (code, decision, marked) == (0, "ask", True), (name, tags)


def test_a_person_only_command_stays_refused_for_every_caller(story):
    """``vsdd decide`` is a person-only command: refused for every caller,
    the arming argument notwithstanding, as the base refuses it —
    person_only on every caller (measured 2026-12-06). No marker rides a
    refusal."""
    for agent, at, label in _CELL_CALLERS:
        code, decision, marked, tags = _cell(
            story, 'vsdd decide D-1 yes --note \'see $(fn("a; b"))\'',
            agent, at=at)
        assert code == 10, (label, decision, marked, tags)
        assert decision == "-" and not marked, (label, decision, marked)
        assert "gate-guard/person_only" in tags, (label, tags)


def test_no_plain_call_that_carries_a_carrier_stays_no_call(story):
    """A command that is no plain call and carries a carrier stays no call
    on both readings, and the hook writes no marker for it: a real second
    command beside the call is judged by every rule, never waved through
    by the count."""
    command = 'vsdd status; (echo "a; b")'
    from vsdd.hooks.caller import is_vsdd_call
    assert is_vsdd_call(parse(command, "/w")) is False
    assert is_vsdd_call(parse(command, "/w", _base=True)) is False
    _code, _decision, marked, _tags = _cell(story, command, "main")
    assert marked is False


def test_is_vsdd_call_never_moves_off_the_base_s_reading():
    """A property over 20,000 texts of the call grammar with a fixed seed
    (the r3 report's tools/fuzz_vsdd_calls.py is the model; nothing is
    executed): is_vsdd_call of the union's reading equals is_vsdd_call of
    today's reading — ``shell.parse(text, cwd, _base=True)`` — for every
    text, and no text the base refuses is granted. Each text answers as
    the plain call of its own head answers on this tree: the bare word is
    a call on every tree, and a head spelled by a path is one only where
    the permit takes that path (ORCH-701, landed beside this unit, takes
    the plugin's own ``bin/vsdd`` alone). Red on any count's
    break, which counts the carrier as a second command."""
    import random

    from vsdd.hooks.caller import CALL_TEXT_RE, is_vsdd_call
    rng = random.Random(4242)
    bodies = ['see $(fn("a; b"))', '`(echo "a;b")`', '$( (echo "a;b") )',
              'the form $( (echo "a;b") ) is nested', "plain words",
              "a $(b c) d", 'x`y("z")`', '("p") $(q) `r`']
    heads = ["vsdd ", "/x/plugins/vsdd-factory/bin/vsdd ", "./vsdd "]
    middles = ["--json", "status", "idea", "note=", "explain", "--", "r 1"]
    plain = {head: is_vsdd_call(parse(head + "status", "/w"))
             for head in heads}
    assert plain["vsdd "] is True, plain
    counted = carriers = 0
    for _ in range(20000):
        parts = []
        for _ in range(rng.randint(1, 3)):
            if rng.random() < 0.55:
                parts.append("'" + rng.choice(bodies) + "'")
            else:
                parts.append(rng.choice(middles))
        head = rng.choice(heads)
        text = head + " ".join(parts)
        if not CALL_TEXT_RE.fullmatch(text):
            continue
        counted += 1
        united = parse(text, "/w")
        base = parse(text, "/w", _base=True)
        if second_reading(united) is not None:
            carriers += 1
        assert is_vsdd_call(united) == is_vsdd_call(base), text
        assert is_vsdd_call(united) is plain[head], text
    assert counted > 0, "the generator must match the grammar"
    assert carriers > 0, "the generator must arm carriers"


def test_the_spike_kinds_count_the_first_reading():
    """``_bash_kind``'s count asks the helper: the spike runner's granted
    call whose ``-C`` value arms the carrier is the spike's own kind,
    never ``other`` — the value is dropped before the call's words are
    read, so the grant rides wholly on the count. Red on the count's
    break: the carrier counts as a second command and the grant is
    lost."""
    import types

    from vsdd.rules.spike_bounds import kind_of
    command = parse("vsdd -C 'see $(fn(\"a; b\"))' spike open", "/w")
    assert second_reading(command) is not None
    ctx = types.SimpleNamespace(tool="Bash", command=command)
    assert kind_of(ctx) == "open"


def test_the_flag_reader_counts_the_first_reading():
    """The flag reader beside ``_bash_kind`` asks the helper too: the
    ``--step`` value is read from the first reading's one segment though
    the note's quoted argument arms the carrier. Red on the count's break:
    the reader answers no value."""
    import types

    from vsdd.rules.spike_bounds import _step_argument
    command = parse("vsdd spike open --step 3 --note 'see $(fn(\"a; b\"))'",
                    "/w")
    assert second_reading(command) is not None
    ctx = types.SimpleNamespace(tool="Bash", command=command)
    assert _step_argument(ctx) == "3"


def test_auto_allow_agrees_on_the_first_reading():
    """``_agree``'s count asks the helper: a permitted call whose
    single-quoted argument arms the carrier is paired with its one call, as
    the base pairs it — no shell reads a word of such an argument, so the
    approval covers nothing a shell runs. A real second command is paired
    call for call, and one call is no agreement for two."""
    from vsdd.rules.auto_allow import _agree, read_command
    text = "vsdd status --json 'see $(fn(\"a; b\"))'"
    command = parse(text, "/w")
    assert second_reading(command) is not None
    calls = read_command(text)
    assert calls is not None and len(calls) == 1
    assert _agree(command, calls)
    pair = "vsdd status --json 'a' && echo done"
    pair_calls = read_command(pair)
    assert pair_calls is not None and len(pair_calls) == 2
    assert _agree(parse(pair, "/w"), pair_calls)
    assert not _agree(parse(pair, "/w"), calls)


# --- the measure's shared tail: one answer on both measure paths --------------


def _real_git(ctx, args, cwd=None):
    import subprocess
    import types
    done = subprocess.run(["git", *args], cwd=cwd, capture_output=True,
                          text=True)
    return types.SimpleNamespace(returncode=done.returncode,
                                 stdout=done.stdout, stderr=done.stderr)


#: The differential's rows (fix-shell-interior-quoting-r3-C2-1): the row's
#: measured targets, its find pattern, and the kept entry the case leaves,
#: if any.
_DELETES_ROWS = [
    ("plain", ["build"], None, []),
    ("blank-named", ["build dir"], None, []),
    ("glob", ["build dir/*"], None, []),
    ("find-pattern", ["build dir"], ("*.py", False), []),
    ("nested-repository", ["sub repo"], None, ["sub repo"]),
    ("over-cap", ["big"], None, []),
    ("source-file", ["src/sub dir"], None, []),
]

_EXPECTED = {
    "plain": [],
    "blank-named": [],
    "glob": [],
    "find-pattern": [],
    "nested-repository": ["a nested repository"],
    "over-cap": ["over 2,000 paths"],
    "source-file": ["x.py"],
}


def _differential_setup(row, worktree):
    """The files of one row, and the donor folder the combined listing
    always carries."""
    import subprocess
    if row in ("plain", "glob", "find-pattern"):
        blank = worktree / "build dir"
        blank.mkdir()
        (blank / "a.bin").write_text("b\n")
    if row == "nested-repository":
        nested = worktree / "sub repo"
        nested.mkdir()
        (nested / "n.txt").write_text("n\n")
        subprocess.run(["git", "init", "-q", str(nested)], check=True)
    if row == "over-cap":
        big = worktree / "big"
        big.mkdir()
        for n in range(2100):
            (big / f"f{n:05d}.bin").write_text("b\n")
    if row == "source-file":
        source = worktree / "src" / "sub dir"
        source.mkdir(parents=True)
        (source / "x.py").write_text("X = 1\n")
    donor = worktree / "other dir"
    donor.mkdir()
    (donor / "o.bin").write_text("b\n")


@pytest.mark.parametrize("row,targets,pattern,injected", _DELETES_ROWS,
                         ids=[row[0] for row in _DELETES_ROWS])
def test_measure_kept_answers_as_measure_alone(tmp_path, monkeypatch, row,
                                               targets, pattern, injected):
    """The differential over the table of deletes (the finding
    fix-shell-interior-quoting-r3-C2-1): for each delete, ``_measure_kept``
    from a combined kept listing answers what ``_measure`` answers for the
    delete alone on a fresh context — the cap, the nested-repository check
    and the entry loop in one shared tail. The nested row's kept listing
    holds the target as a leaf, the shape the r3 report's guard case (b)
    recorded: the child's listing cannot see past a nested repository, and
    the check on the targets is where that refusal comes from. Red on
    either guard's break: the cap's row and the nested row then answer
    differently on the two paths."""
    import types

    from vsdd.hooks import gitfs
    from vsdd.rules import bash_destructive as bd
    project = rule_projects.story_project(tmp_path)
    worktree = project.worktree
    _differential_setup(row, worktree)
    measured = [str(worktree / target.rstrip("/*")) for target in targets]
    if row == "glob":
        measured = [str(worktree / targets[0])]
    monkeypatch.setattr(gitfs, "git", _real_git)
    classes = frozenset({"source"}) if row == "source-file" else frozenset()

    def classes_of(full, where=None):
        return classes if row == "source-file" and full.endswith(".py") \
            else frozenset()

    fresh_ctx = types.SimpleNamespace(command=parse("rm -rf x", str(worktree)),
                                      project=None, classes_of=classes_of)
    seg = types.SimpleNamespace(where=str(worktree))
    fresh = bd._measure(fresh_ctx, seg, "protected_path_delete", measured,
                        pattern)
    # the combined listing: the row's own pathspecs and the donor's, the
    # one child's answer the call's first measure kept
    specs = []
    for target in measured:
        specs.extend(bd._specs_of(target, pattern))
    donor = [str(worktree / "other dir")]
    specs.extend(bd._specs_of(donor[0], None))
    listing = _real_git(None, ["ls-files", "-z", *bd._MEASURE_ARGS, "--",
                               *specs], cwd=str(worktree))
    assert listing.returncode == 0, listing.stderr
    entries = [entry for entry in listing.stdout.split("\0") if entry]
    for leaf in injected:
        stem = leaf + "/"
        if leaf not in entries and stem in entries:
            entries[entries.index(stem)] = leaf  # the recorded leaf shape
        elif leaf not in entries:
            entries.append(leaf)
    kept = (str(worktree), tuple(specs), tuple(entries))
    kept_ctx = types.SimpleNamespace(
        command=parse('(rm -rf "x y")', str(worktree)), project=None,
        classes_of=classes_of)
    judged = bd._measure_kept(kept_ctx, seg, "protected_path_delete",
                              measured, pattern, kept)
    assert judged == fresh, (row, judged, fresh)
    wanted = _EXPECTED[row]
    if not wanted:
        assert judged == [], (row, judged)
    else:
        assert len(judged) == 1, (row, judged)
        for text in wanted:
            assert text in judged[0].reason, (row, judged[0].reason)


# --- ORCH-872: the narrowing resolves the targets, not the entries ------------


def test_the_narrowing_resolves_the_targets_not_the_entries(tmp_path,
                                                            monkeypatch):
    """The file-system calls of the repaired narrowing on a listing of
    20,000 entries in 40 folders (ORCH-872): each target's span is
    resolved once, every entry is decided by its literal path under the
    listing's resolved root — no more lstat and realpath calls than the
    folders, the targets and a constant. With one target among the
    folders, an entry that lies under no span pays one lstat (the finding
    fix-shell-interior-quoting-r4-C1-3): the bound there is the entries
    and a constant. No wall clock is bound here; the real hook's time is
    the round instrument's (cure_time2.py). Red on the break that puts the
    per-entry resolution back: 20,000 resolutions."""
    import os

    from vsdd.rules import bash_destructive as bd
    folders = [tmp_path / f"folder{i:02d}" for i in range(40)]
    for folder in folders:
        folder.mkdir()

    def spy(counts, inside):
        real_lstat = os.lstat
        real_realpath = os.path.realpath

        def spy_lstat(*args, **kwargs):
            if not inside["realpath"]:
                counts["lstat"] += 1
            return real_lstat(*args, **kwargs)

        def spy_realpath(*args, **kwargs):
            # one resolution a call; its own lstats are the resolution's,
            # not the narrowing's
            counts["realpath"] += 1
            inside["realpath"] = True
            try:
                return real_realpath(*args, **kwargs)
            finally:
                inside["realpath"] = False

        return spy_lstat, spy_realpath

    counts = {"lstat": 0, "realpath": 0}
    inside = {"realpath": False}
    spy_lstat, spy_realpath = spy(counts, inside)
    monkeypatch.setattr(os, "lstat", spy_lstat)
    monkeypatch.setattr(os.path, "realpath", spy_realpath)
    entries = tuple(f"folder{i:02d}/f{n:05d}.bin"
                    for i in range(40) for n in range(500))
    measured = [str(tmp_path / f"folder{i:02d}") for i in range(40)]
    stayed = bd._kept_entries_for(entries, str(tmp_path), measured, None)
    monkeypatch.undo()
    # the narrowing stops as soon as the delete's own entries pass the cap
    assert len(stayed) == 2001, len(stayed)
    bound = len(folders) + len(measured) + 8
    assert counts["realpath"] <= bound, counts
    assert counts["lstat"] <= bound, counts

    # one target among the 40 folders: the 19,500 entries under no span
    # pay one islink each — the bound is the entries and a constant
    counts = {"lstat": 0, "realpath": 0}
    inside = {"realpath": False}
    spy_lstat, spy_realpath = spy(counts, inside)
    monkeypatch.setattr(os, "lstat", spy_lstat)
    monkeypatch.setattr(os.path, "realpath", spy_realpath)
    stayed = bd._kept_entries_for(entries, str(tmp_path),
                                  [str(tmp_path / "folder39")], None)
    monkeypatch.undo()
    assert len(stayed) == 500, len(stayed)
    assert counts["lstat"] <= len(entries) + 8, counts
    assert counts["realpath"] <= 8, counts


@pytest.fixture(scope="module")
def big_cure(tmp_path_factory):
    """A story project whose ``big 2100`` folder holds 2,100 untracked
    files, just over the cap."""
    project = rule_projects.story_project(tmp_path_factory.mktemp("fsiq-big"))
    big = project.worktree / "big 2100"
    big.mkdir()
    for n in range(2100):
        (big / f"f{n:05d}.bin").write_text("b\n")
    return project


@pytest.mark.parametrize("command", ['rm -rf "big 2100"',
                                     '(rm -rf "big 2100")'],
                         ids=["plain", "carrier"])
def test_a_delete_just_over_the_cap_answers_as_its_plain_twin(big_cure,
                                                              command):
    """A folder just over the cap deleted in a carrier spelling answers the
    cap's sentence, as its plain twin answers it, and never
    runner_timeout (ORCH-872: the cap's sentence at any size)."""
    code, tags, text = _verdict_text(big_cure, command, "main")
    assert code != 0, text[-400:]
    assert "over 2,000 paths" in text, text[-400:]
    assert "runner_timeout" not in text, text[-400:]


# --- the nested-repository check's place: before the child (r4-C1-1) ----------


def test_a_plain_nested_repository_costs_no_git_child(tmp_path, monkeypatch):
    """A plain delete of a nested repository is answered by the
    nested-repository check on the targets before the measure's one git
    child — the base's order, one copy of the check shared by both measure
    paths (the finding fix-shell-interior-quoting-r4-C1-1): the hook spends
    no ``git ls-files`` child and answers 'a nested repository'. Red on the
    break that drops the check from before the child: the child is spent
    where the base and the base's answers spend none."""
    import subprocess

    from vsdd.hooks import gitfs
    project = rule_projects.story_project(tmp_path)
    nested = project.worktree / "nested dir"
    nested.mkdir()
    (nested / "n.txt").write_text("n\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(nested)], check=True)
    spent: list[list[str]] = []

    def spy_git(ctx, args, cwd=None):
        if args and args[0] == "ls-files":
            spent.append(list(args))
        return _real_git(ctx, args, cwd=cwd)

    monkeypatch.setattr(gitfs, "git", spy_git)
    code, tags, text = _verdict_text(project, 'rm -rf "nested dir"', "main")
    assert spent == [], spent
    assert code != 0, text[-400:]
    assert "a nested repository" in text, text[-400:]


# --- the shared tail resolves no entry past the cap (r4-C1-2, part 1) --------


def test_the_shared_tail_resolves_no_entry_past_the_cap(tmp_path, monkeypatch):
    """A kept listing past the cap is answered by the shared tail's cap
    before any entry is resolved (ORCH-872; the finding
    fix-shell-interior-quoting-r4-C1-2, part 1): over ``_measure_kept``
    whole, ``os.path.realpath`` is called no more than once a target and a
    constant, whatever the listing's size. No wall clock is bound here; the
    real hook's time is the round instrument's (cure_time2.py). Red on the
    break that moves the cap after the entry loop: every listed entry is
    resolved again."""
    import os
    import types

    from vsdd.rules import bash_destructive as bd
    project = rule_projects.story_project(tmp_path)
    worktree = project.worktree
    target = str(worktree / "big")
    entries = tuple(f"big/f{n:05d}.bin" for n in range(20000))
    kept = (str(worktree), tuple(bd._specs_of(target, None)), entries)
    counts = {"realpath": 0}
    real_realpath = os.path.realpath

    def spy_realpath(*args, **kwargs):
        counts["realpath"] += 1
        return real_realpath(*args, **kwargs)

    monkeypatch.setattr(os.path, "realpath", spy_realpath)
    ctx = types.SimpleNamespace(
        command=parse('(rm -rf "x y")', str(worktree)), project=None,
        classes_of=lambda full, where=None: frozenset())
    seg = types.SimpleNamespace(where=str(worktree))
    judged = bd._measure_kept(ctx, seg, "protected_path_delete", [target],
                              None, kept)
    monkeypatch.undo()
    assert len(judged) == 1, judged
    assert "over 2,000 paths" in judged[0].reason, judged[0].reason
    assert counts["realpath"] <= 1 + 8, counts


# --- a target that is a link to a folder (r4-C1-2, part 2) --------------------


def _plant_links(base):
    (base / "real dir").mkdir(exist_ok=True)
    (base / "real dir" / "r.bin").write_text("r\n", encoding="utf-8")
    if not (base / "link dir").is_symlink():
        (base / "link dir").symlink_to(base / "real dir")
    (base / "src").mkdir(exist_ok=True)
    (base / "src" / "x.py").write_text("X = 1\n", encoding="utf-8")
    if not (base / "src" / "link dir").is_symlink():
        (base / "src" / "link dir").symlink_to(os.path.join("..", "real dir"))


@pytest.fixture(scope="module")
def links(tmp_path_factory):
    """A story project whose root and worktree each hold ``real dir``,
    ``link dir`` a link to it, and ``src/link dir`` a link inside ``src``."""
    project = rule_projects.story_project(
        tmp_path_factory.mktemp("fsiq-links"))
    _plant_links(project.root)
    _plant_links(project.worktree)
    return project


_LINK_FORMS = [
    ('rm -rf "link dir"', 'rm -rf "link dir"', "link", "plain"),
    ('(rm -rf "link dir")', 'rm -rf "link dir"', "link", "subshell"),
    ('rm -rf "link dir/"', 'rm -rf "link dir/"', "link", "plain-slash"),
    ('(rm -rf "link dir/")', 'rm -rf "link dir/"', "link", "subshell-slash"),
    ('rm -rf "src/link dir"', 'rm -rf "src/link dir"', "src", "plain"),
    ('(rm -rf "src/link dir")', 'rm -rf "src/link dir"', "src", "subshell"),
    ('echo "$(rm -rf "src/link dir")"', 'rm -rf "src/link dir"', "src",
     "dq-subst"),
]

_LINK_CALLERS = [("main", "story"), ("main", "root"),
                 ("vsdd-factory:implementer", "story")]


@pytest.mark.parametrize("command,twin,shape,name", _LINK_FORMS,
                         ids=[row[3] for row in _LINK_FORMS])
@pytest.mark.parametrize("agent,at", _LINK_CALLERS)
def test_a_link_to_a_folder_answers_as_its_plain_twin(
        links, command, twin, shape, name, agent, at):
    """A delete whose target is a link to a folder answers as its plain
    twin answers, in every spelling and at every caller (ORCH-872's bound:
    'a target that is a link to a folder among them'; the finding
    fix-shell-interior-quoting-r4-C1-2, part 2). The forms that carry the
    narrowing judge the link by its resolution — the narrowing's link
    fallback. Red on the break that drops the fallback: the
    ``src/link dir`` carrier forms pass where their plain twin is refused
    protected_path_delete."""
    expected = _verdict_text(links, twin, agent, at=at)
    if shape == "src":
        assert expected[0] != 0, (name, agent, at, expected[:2])
        assert "bash-destructive/protected_path_delete" in expected[1], (
            name, agent, at, expected[1])
    got = _verdict_text(links, command, agent, at=at)
    assert (got[0], got[1]) == (expected[0], expected[1]), (
        name, agent, at, got[:2], expected[:2])


# --- the narrowing's own guards (r4-C1-3) -------------------------------------


def test_the_narrowing_keeps_each_sibling_its_own_entries(tmp_path):
    """Sibling names: an entry stays with the target that owns it, the
    literal test compares under the listing root with the separator (the
    finding fix-shell-interior-quoting-r4-C1-3, part a). Red on the break
    that drops the separator: ``build``'s span takes in ``build dir``'s
    entries."""
    from vsdd.rules import bash_destructive as bd
    entries = ("build/a.bin", "build/b.bin", "build dir/c.bin",
               "build dir/d.bin")
    own = bd._kept_entries_for(entries, str(tmp_path),
                               [str(tmp_path / "build")], None)
    assert sorted(own) == ["build/a.bin", "build/b.bin"]
    other = bd._kept_entries_for(entries, str(tmp_path),
                                 [str(tmp_path / "build dir")], None)
    assert sorted(other) == ["build dir/c.bin", "build dir/d.bin"]


def test_the_narrowing_keeps_only_the_patterns_hits(tmp_path):
    """With a find pattern only the entries the pattern hits stay (the
    finding fix-shell-interior-quoting-r4-C1-3, part b). Red on the break
    that drops the pattern check: the misses stay and the cap weighs what
    the delete's own measure would not have read."""
    from vsdd.rules import bash_destructive as bd
    entries = ("build dir/a.py", "build dir/b.bin", "build dir/sub/c.py",
               "build dir/sub/d.bin")
    stayed = bd._kept_entries_for(entries, str(tmp_path),
                                  [str(tmp_path / "build dir")],
                                  ("*.py", False))
    assert sorted(stayed) == ["build dir/a.py", "build dir/sub/c.py"]


# --- one listed file, and a cwd through a link (r4-C2-1) ---------------------


def _plant_one_file(base):
    (base / "src" / "sub dir").mkdir(parents=True, exist_ok=True)
    (base / "src" / "sub dir" / "x.py").write_text("X = 1\n", encoding="utf-8")
    (base / "src" / "x y.py").write_text("X = 1\n", encoding="utf-8")
    (base / "notes dir").mkdir(exist_ok=True)
    (base / "notes dir" / "n.txt").write_text("n\n", encoding="utf-8")


@pytest.fixture(scope="module")
def one_file(tmp_path_factory):
    """A story project whose root and worktree each hold ``src/x y.py`` (one
    listed source file), ``src/sub dir/x.py`` and ``notes dir``; ``via`` is
    a link to the root, a cwd that reaches the project through a link."""
    tmp = tmp_path_factory.mktemp("fsiq-one-file")
    project = rule_projects.story_project(tmp)
    _plant_one_file(project.root)
    _plant_one_file(project.worktree)
    (tmp / "via").symlink_to(project.root)
    return project, {"root": project.root, "via": tmp / "via",
                     "story": project.worktree}


_TWIN_FORMS = [
    ('(rm -rf "src/x y.py")', 'rm -rf "src/x y.py"', "file-subshell"),
    ('cat <(rm -rf "src/x y.py")', 'rm -rf "src/x y.py"', "file-procsub"),
    ('(rm -rf "src/x y.py" "notes dir")', 'rm -rf "src/x y.py" "notes dir"',
     "file-and-folder"),
    ('(rm -rf "src/sub dir")', 'rm -rf "src/sub dir"', "folder-subshell"),
    ('echo "$(rm -rf "src/sub dir")"', 'rm -rf "src/sub dir"',
     "folder-dq-subst"),
    ('cat <(rm -rf "src/sub dir")', 'rm -rf "src/sub dir"', "folder-procsub"),
]

_TWIN_SEATS = [("main", "root"), ("main", "via"), ("main", "story"),
               ("vsdd-factory:implementer", "story")]


@pytest.mark.parametrize("command,twin,name", _TWIN_FORMS,
                         ids=[row[2] for row in _TWIN_FORMS])
@pytest.mark.parametrize("agent,at", _TWIN_SEATS)
def test_a_carrier_delete_of_one_file_or_through_a_link_answers_as_its_twin(
        one_file, command, twin, name, agent, at):
    """A carrier delete whose target is one listed source file, and one
    typed where the cwd reaches the project through a link, answers the
    code and the tags of its plain twin: refused protected_path_delete (the
    finding fix-shell-interior-quoting-r4-C2-1). Red on the break that
    drops the literal test's equality (the one-file forms pass) and on the
    break that leaves a target's span unresolved (every form passes at the
    cwd through the link)."""
    project, seats = one_file

    def verdict(text):
        payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash",
                   "session_id": "sess-fix-shell-interior-quoting",
                   "agent_type": agent, "cwd": str(seats[at]),
                   "tool_input": {"command": text}}
        if agent != "main":
            payload["agent_id"] = "probe"
        code, out, err = run_hook(payload, "gate", env=base_env(project.root))
        return code, _tags(err + out)

    expected = verdict(twin)
    assert expected[0] != 0, (name, agent, at, expected)
    assert "bash-destructive/protected_path_delete" in expected[1], (
        name, agent, at, expected)
    assert verdict(command) == expected, (name, agent, at, expected)


# --- auto-allow's count in a permitting project (ORCH-871) --------------------


@pytest.fixture()
def aa_world(tmp_path, monkeypatch):
    """The rows' world of ``tests.hooks.test_auto_allow_rows``, assembled
    from that module's own builders as its fixture assembles it (the
    finding ORCH-871: the count is measured 'in a project that grants a
    permit')."""
    plugin_root = tmp_path / "standin-plugin"
    aa_rows._write_standin_tree(plugin_root)
    root, worktree = aa_rows.make_case_project(tmp_path, "core")
    other = aa_rows._second_project(tmp_path)
    (root / ".worktrees" / "_integration").mkdir(parents=True, exist_ok=True)
    yield tmp_path, plugin_root, root, worktree, other, monkeypatch


_AUTO_ALLOW_ARMING = [
    ("subst", "cd '{wt}' && rg -n 'see $(fn(\"a; b\"))' src"),
    ("backquote", "cd '{wt}' && rg -n '`(echo \"a;b\")`' src"),
    ("nested", "cd '{wt}' && rg -n '$( (echo \"a;b\") )' src"),
    ("prose", "cd '{wt}' && rg -n 'the form $( (echo \"a;b\") ) is nested'"
              " src"),
    ("piped", "cd '{wt}' && rg -n 'see $(fn(\"a; b\"))' src | head -20"),
]

_AUTO_ALLOW_SECOND_COMMAND = [
    ("joined", "cd '{wt}' && rg -n foo src; (echo \"a; b\")"),
    ("and", "cd '{wt}' && rg -n foo src && (rm -rf \"x y\")"),
    ("dq-subst", "cd '{wt}' && rg -n \"$(echo a; echo b)\" src"),
]


def _fsiq_aa_row(row_id, call):
    return {"id": row_id, "scope": "extended",
            "caller": "vsdd-factory:implementer", "tool": "Bash", "call":
            call, "judging": ["read-walls", "secrets"], "expect": "allow"}


def test_auto_allow_approves_a_carrier_arming_call_in_a_permitting_project(
        aa_world):
    """auto-allow's count through the real hook runner in a project that
    grants the read-only permit (the finding ORCH-871: 'in a project that
    grants a permit'): a permitted ``rg`` whose single-quoted argument arms
    the carrier is approved as the base approves it, and a permitted
    command with a real second command beside it is not. The call grammar
    admits bare words and single-quoted strings — no shell reads a word of
    such an argument — so the approval covers nothing a shell runs. Red on
    the break that counts the carrier: the arming rows lose the
    approval."""
    from tests.hooks.test_auto_allow_rows import _decision, _run_row
    for name, call in _AUTO_ALLOW_ARMING:
        code, out, err = _run_row(aa_world, _fsiq_aa_row("fsiq-" + name,
                                                         call))
        assert code == 0, (name, err[-400:])
        decision = _decision(out)
        assert decision is not None and decision[0] == "allow", (name, out)
        assert "auto-allow" in decision[1], (name, decision[1])
    for name, call in _AUTO_ALLOW_SECOND_COMMAND:
        row = _fsiq_aa_row("fsiq-" + name, call)
        code, out, err = _run_row(aa_world, row)
        assert code == 0, (name, err[-400:])
        assert out.strip() == "", (name, out)
