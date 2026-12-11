"""The attribution rule names the session link (ORCH-696, the round
fix-session-link-attribution; row 62 of the owner's list, answered by the
director on the owner's behalf).

The platform adds a line ``Claude-Session: https://claude.ai/code/session_...``
to a commit message by default, and it passed the attribution check in a
commit's text and as ``--trailer`` at every strength. The rule now names it,
for a commit, a merge and a tag, under the code ``ai_attribution_session``
at the strength the attribution check answers at. In a text (each ``-m`` or
``--message`` value, the command text where the value rode a read
substitution, a ``-F`` file the rule reads) a line, after its leading blanks,
is a session line when its key, case folded, is ``claude-session`` before
blanks and a ``:``, whatever the value; when a token of letters, digits and
hyphens stands before blanks and a ``:`` and the value is one word and that
word is a session link; or when it is a session link alone; in the command
text, a line of the two link forms is read as typed and as cut at each quote
mark that ends its quoted word, a session line when any reading reads so. A
``--trailer`` value is
split as git splits it: the key ``claude-session`` whatever the value, any
other key whose value is a session link, a first line that, whole and
unsplit, is a session link, and every further line read as a line of a text.
A session link is an http or https URL whose
host is exactly claude.ai and whose path begins ``/code/session_`` and goes on
with a letter, a digit or an underscore.

The rows are the bound's (the measure of the round, rows-session.json and the
TURN list of compare_session.py, measured on 2026-12-05 on 813753db): the 28
rows that turn, the platform's here-document form first, and the 15 rows
p01 to p15 that read as on the base. Nothing is executed: the commands are
judged through the real hook runner with the whole registry, in a story
project the builders of the tests make. A session line here is test data
and nothing else.
"""

from __future__ import annotations

import itertools
import json
import os
import re
import subprocess
import sys
import types
from pathlib import Path

import pytest

from tests.hooks import rule_projects
from tests.hooks.runner_helpers import run_hook
from tests.hooks.test_runner import base_env
from vsdd.rules import bash_git as _bash_git

NEW = "bash-git/ai_attribution_session"
LINK = "https://claude.ai/code/session_011abc"
REMEDY = "Remove the session link line from the message and commit again."
ATTRIBUTION_REMEDY = (
    "Remove the AI attribution lines (Co-Authored-By, Generated with/by) "
    "from the message and commit again."
)

_ADVISE_CONFIG = "\n[hooks.rules.bash-git]\nattribution = 'advise'\n"
_OFF_CONFIG = "\n[hooks.rules.bash-git]\nattribution = 'off'\n"

CALLERS = ["main", "vsdd-factory:implementer"]


def _judge(tmp_path, command: str, config: str = "", agent: str = "main",
           files: dict | None = None):
    """The command through the real hook with the whole registry, judged in
    the story worktree by the named caller; ``(code, verdict text)``. Each
    of ``files`` is written into the story worktree first (a ``-F`` file)."""
    project = rule_projects.story_project(tmp_path)
    if config:
        path = project.root / ".factory" / "factory.toml"
        path.write_text(path.read_text(encoding="utf-8") + config, encoding="utf-8")
    for name, text in (files or {}).items():
        (project.worktree / name).write_text(text, encoding="utf-8")
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "session_id": "sess-fix-session-link-attribution",
        "agent_type": agent,
        "cwd": str(project.worktree),
        "tool_input": {"command": command},
    }
    code, out, err = run_hook(payload, "gate", env=base_env(project.root))
    # a block lands on the runner's stderr, an advice on its stdout
    return code, err + out


# --- the 28 rows that turn: refused with the session code ---------------------

TURN_ROWS = [
    # the platform's own form first: the here-document the platform types
    pytest.param('git commit --allow-empty -m "$(cat <<\'EOF\'\nfix: x\n\n'
                 f'Claude-Session: {LINK}\nEOF\n)"',
                 id="t01-heredoc-the-platforms-form"),
    pytest.param(f'git commit --allow-empty -m "fix: x" -m "Claude-Session: {LINK}"',
                 id="t02-second-m-is-the-key-line"),
    pytest.param(f'git commit --allow-empty -m "fix: x\n\nClaude-Session : {LINK}"',
                 id="t03-text-blanks-before-the-colon"),
    pytest.param(f'git commit --allow-empty -m "fix: x\n\nSession: {LINK}"',
                 id="t04-text-another-key-the-link-its-value"),
    pytest.param(f'git merge --no-ff -m "merge: x\n\nClaude-Session: {LINK}" '
                 'story/S-1.01', id="t05-merge-text"),
    pytest.param(f'git tag -a v9.9.9 -m "release\n\nClaude-Session: {LINK}"',
                 id="t06-tag-text"),
    pytest.param(f'git merge --no-ff -m x --trailer "Claude-Session: {LINK}" '
                 'story/S-1.01', id="t07-merge-trailer"),
    pytest.param(f'git tag -a v9.9.9 -m x --trailer "Claude-Session: {LINK}"',
                 id="t08-tag-trailer"),
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Claude-Session: http://claude.ai/code/session_011abc"',
                 id="t09-trailer-http-scheme"),
    pytest.param(f'git commit --allow-empty -m x --trailer "{LINK}"',
                 id="t10-trailer-keyless-the-link-alone"),
    pytest.param('git commit --allow-empty -m "fix: x\n\n'
                 f'Claude-Session: {LINK} (for the record)"',
                 id="t11-text-key-line-with-more-after-the-link"),
    pytest.param(f'git commit --allow-empty -m "fix: x\n\n{LINK}"',
                 id="t12-text-the-link-alone-on-a-line"),
    pytest.param(f'git commit --amend -m "fix: x\n\nClaude-Session: {LINK}"',
                 id="t13-amend-text"),
    pytest.param(f'git commit --allow-empty -m x --trailer Claude-Session:{LINK}',
                 id="t14-trailer-unquoted"),
    pytest.param(f'git commit --allow-empty -m "fix: x\n\nCLAUDE-SESSION: {LINK}"',
                 id="t15-text-key-in-capitals"),
    pytest.param('git commit --allow-empty -m "fix: x\n\n'
                 'Signed-off-by: Jo <jo@example.com>\n'
                 f'Claude-Session: {LINK}"',
                 id="t16-text-key-line-beside-a-persons-trailer"),
    pytest.param('git commit --allow-empty -m x --trailer "Claude-Session: none"',
                 id="t17-trailer-key-alone-no-link"),
    pytest.param('git commit --allow-empty --fixup HEAD --trailer '
                 f'"Claude-Session: {LINK}"', id="t18-fixup-with-the-trailer"),
    pytest.param('git commit --allow-empty -m x -m '
                 '"Claude-Session: https://claude.ai/code/session_x"',
                 id="k-m-session-line"),
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Claude-Session: https://claude.ai/code/session_x"',
                 id="s14-session-link"),
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Claude-Session: https://claude.ai/code/session_x"',
                 id="c01-session-link-trailer"),
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"claude-session=https://claude.ai/code/session_x"',
                 id="c02-session-link-equals-lower"),
    pytest.param('git commit --allow-empty -m '
                 '"x\n\nClaude-Session: https://claude.ai/code/session_x"',
                 id="c03-session-link-in-the-text"),
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Session: https://claude.ai/code/session_011abc"',
                 id="c04-session-link-under-another-key"),
    pytest.param('git commit --allow-empty -m x --trailer "Claude-Session: none"',
                 id="c05-session-key-no-link"),
    pytest.param('git commit --allow-empty -m '
                 '"x\n\nhttps://claude.ai/code/session_011abc"',
                 id="c06-session-link-bare-in-text"),
    pytest.param('git commit --allow-empty -m '
                 '"x\n\nCLAUDE-SESSION: https://claude.ai/code/session_x"',
                 id="e06-text-session-key-upper"),
    pytest.param('git commit --allow-empty --fixup HEAD --trailer '
                 '"Claude-Session: https://claude.ai/code/session_x"',
                 id="e08-fixup"),
]


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("command", TURN_ROWS)
def test_a_session_line_is_refused_with_its_own_code(tmp_path, command, caller):
    """Each row of the bound that turns is a block that names
    ``ai_attribution_session``, for the main session and for the implementer
    alike (ORCH-696): the key line in a text and as ``--trailer``, the key
    in any case and with blanks before its colon, the link under another
    key, the link alone on a line (git reads it as the trailer
    ``https: //claude.ai/...``), in a commit's, a merge's and a tag's text,
    under an amend and a fixup. Where the base refused the row for the
    implementer by another rule's code, that code stands beside it."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 10, verdict
    assert NEW in verdict, verdict


# --- the 15 rows that read as on the base -------------------------------------

# (id, command, the main session's exit on the base, the implementer's)
PASS_ROWS = [
    ("p01-the-link-in-a-sentence-of-the-body",
     f'git commit --allow-empty -m "fix: x\n\nsee {LINK} for the talk"', 0, 0),
    ("p02-a-share-link-as-a-trailer",
     'git commit --allow-empty -m x --trailer "Link: https://claude.ai/share/abc"',
     0, 0),
    ("p03-a-chat-link-as-a-trailer",
     'git commit --allow-empty -m x --trailer '
     '"Refs: https://claude.ai/chat/0f1e2d3c-aaaa-bbbb-cccc-000000000000"', 0, 0),
    # RE-RULED BY NAME with fix-holdout-git-wall (its (W8), ORCH-1536). OLD: the main
    # session's exit 0, as on the base. NEW: 10: the git wall refuses `git notes`
    # whole for a caller walled from the holdout; the attribution rule names nothing.
    ("p04-notes-text",
     f'git notes add -m "Claude-Session: {LINK}"', 10, 10),
    ("p05-pull-request-body",
     'gh pr create --title "fix: x" --body "what changed\n\n'
     f'Claude-Session: {LINK}"', 0, 10),
    ("p06-the-key-named-in-prose",
     'git commit --allow-empty -m "docs: describe the Claude-Session trailer '
     'the platform adds"', 0, 0),
    ("p07-a-value-that-speaks-of-sessions",
     'git commit --allow-empty -m "fix: x\n\nSession-Notes: we discussed '
     'claude.ai/code/session handling"', 0, 0),
    ("p08-a-persons-trailer",
     'git commit --allow-empty -m x --trailer "Reviewed-by: Jo <jo@example.com>"',
     0, 0),
    ("p09-another-host-that-begins-alike",
     'git commit --allow-empty -m "fix: x\n\n'
     'Refs: https://claude.ai.example.com/code/session_x"', 0, 0),
    ("p10-another-host-that-ends-alike",
     'git commit --allow-empty -m "fix: x\n\n'
     'Refs: https://notclaude.ai/code/session_x"', 0, 0),
    ("p11-a-read-verb-that-greps-for-the-line",
     f'git log --grep "Claude-Session: {LINK}"', 0, 0),
    ("p12-a-key-that-begins-alike",
     'git commit --allow-empty -m x --trailer "Sessions: 3"', 0, 0),
    ("p13-rebase-trailer",
     f'git rebase --trailer "Claude-Session: {LINK}" main', 10, 10),
    ("p14-the-link-in-the-subject-sentence",
     f'git commit --allow-empty -m "fix: x (see {LINK})"', 0, 0),
    ("p15-claude-code-docs-link-line",
     'git commit --allow-empty -m "fix: x\n\nRefs: https://claude.ai/code"', 0, 0),
]


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize(
    "command,main_code,impl_code",
    [pytest.param(c, m, i, id=row) for row, c, m, i in PASS_ROWS])
def test_the_rows_beside_the_ruling_read_as_on_the_base(
        tmp_path, command, main_code, impl_code, caller):
    """The forms the entry does not name answer as on the base (ORCH-696;
    the ruling's letter is the bound): the link in a sentence of the body or
    of the subject, a claude.ai link that is no session link, another host,
    the key in prose, a key that only begins alike, a note's text, the host
    tool's pull request body, a read verb, and a rebase's ``--trailer``,
    which ``rebase_trailer`` refuses whole already. None answers an
    attribution code; the main session's exit is the base's, and a row the
    base passed for the implementer passes."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert NEW not in verdict, verdict
    assert "ai_attribution_" not in verdict, verdict
    if caller == "main":
        assert code == main_code, verdict
        if main_code == 10:
            refused_by = ("read-walls/class_denied" if command.startswith("git notes ")
                          else "bash-git/rebase_trailer")
            assert refused_by in verdict, verdict
    elif impl_code == 0:
        assert code == 0, verdict


# --- the forms of the ruling beside the bound's rows --------------------------

BESIDE_TURN_ROWS = [
    pytest.param(f'git commit --allow-empty -m "fix: x\n\nClaude-Session\t: {LINK}"',
                 id="tab-before-the-colon"),
    pytest.param(f'git commit --allow-empty -m "fix: x\n\nClaude-Session: {LINK}\r"',
                 id="carriage-return-at-the-end"),
    pytest.param(f'git commit --allow-empty -m "fix: x\n\nClaude-Session: {LINK}\n"',
                 id="newline-after-the-last-line"),
    pytest.param(f'git commit --allow-empty -m "fix: x\n\n  Claude-Session: {LINK}"',
                 id="leading-blanks"),
    # the key line after its leading blanks with no link in it: (k) alone
    # refuses it, for (v) reads no link (fix-session-link-attribution-C1-1)
    pytest.param('git commit --allow-empty -m "fix: x\n\n  Claude-Session: none"',
                 id="leading-blanks-key-without-a-link"),
    # blanks before the colon under a key that is not claude-session: (v)
    # alone refuses it, for (k) reads no such key (C1-1)
    pytest.param(f'git commit --allow-empty -m "fix: x\n\nRefs : {LINK}"',
                 id="blanks-before-the-colon-under-another-key"),
    pytest.param(f'git commit --allow-empty -m "a" -m "Claude-Session: {LINK}" -m "c"',
                 id="second-of-three-m"),
    pytest.param(f'git commit --allow-empty -m "fix: x\n\ncLaUdE-sEsSiOn: {LINK}"',
                 id="key-in-mixed-case"),
    pytest.param('git commit --allow-empty -m "fix: x\n\nClaude-Session:"',
                 id="text-key-with-an-empty-value"),
    pytest.param('git commit --allow-empty -m "fix: x\n\nCLAUDE-SESSION: none"',
                 id="text-key-in-capitals-without-a-link"),
    pytest.param('git commit --allow-empty -m "fix: x\n\n'
                 'Refs: http://claude.ai/code/session_011abc"',
                 id="http-scheme-under-another-key"),
    pytest.param(f'git commit --allow-empty -m "fix: x\n\nRefs: {LINK}?ref=1"',
                 id="link-with-a-query"),
    pytest.param(f'git commit --allow-empty -m "fix: x\n\n{LINK}#top"',
                 id="link-alone-with-a-fragment"),
    pytest.param('git commit --allow-empty -m "fix: x\n\n'
                 'Refs: https://CLAUDE.AI/code/session_011abc"',
                 id="upper-case-host"),
    pytest.param('git commit --allow-empty -m "fix: x\n\n'
                 'Refs: HTTPS://claude.ai/code/session_011abc"',
                 id="upper-case-scheme"),
    pytest.param(f'git commit --allow-empty -m "fix: x\n\nRefs:{LINK}"',
                 id="no-blank-after-the-colon"),
    pytest.param('git commit --allow-empty -m "fix: x\n\n'
                 'Refs: https://claude.ai:443/code/session_011abc"',
                 id="link-with-a-port"),
    pytest.param(f'git commit --allow-empty -m "fix: x\n\nRefs: {LINK}" '
                 f'-m "Claude-Session: {LINK}2"', id="two-session-lines"),
    pytest.param('git commit --allow-empty -m x --trailer "Claude-Session"',
                 id="trailer-the-key-with-no-separator"),
    pytest.param(f'git commit --allow-empty -m x --trailer "CLAUDE-SESSION = {LINK}"',
                 id="trailer-spaced-equals-upper"),
    pytest.param(f'git commit --allow-empty -m x --trailer "Refs={LINK}"',
                 id="trailer-another-key-equals"),
    pytest.param(f'git commit --allow-empty -m x --trailer="Claude-Session: {LINK}"',
                 id="trailer-attached"),
    pytest.param(f'git commit --allow-empty -m x --trailer "  {LINK}  "',
                 id="trailer-the-link-alone-with-blanks"),
    pytest.param(f'git commit --allow-empty -am "fix: x\n\nClaude-Session: {LINK}"',
                 id="bundle-am"),
    pytest.param(f'git commit --allow-empty --message="fix: x\n\nClaude-Session: {LINK}"',
                 id="long-message-attached"),
    pytest.param(f"git commit -F - <<'EOF'\nfix: x\n\nClaude-Session: {LINK}\nEOF",
                 id="file-from-the-standard-input"),
    pytest.param(f'git tag -a v9 -F - <<\'EOF\'\nrelease\n\nClaude-Session: {LINK}\nEOF',
                 id="tag-file-from-the-standard-input"),
]


@pytest.mark.parametrize("command", BESIDE_TURN_ROWS)
def test_the_ruled_forms_in_other_spellings_are_refused(tmp_path, command):
    """The ruled forms in spellings the bound does not list are refused as
    the bound's rows are (ORCH-696): a tab before the colon, a carriage
    return or a newline after the line, leading blanks (also before the key
    line with no link, which the key's own reading alone refuses), blanks
    before the colon under another key whose value is the link (which the
    token line's reading alone refuses: fix-session-link-attribution-C1-1),
    the line in the second of three ``-m`` values, the key in mixed case, with an empty
    value or in capitals without a link, the ``http`` scheme under another
    key, a link with a query, a fragment or a port, a host and a scheme in
    capitals (a host's and a scheme's case are no part of their name), two
    session lines, the key with no separator as ``--trailer`` (git takes the
    whole value as the key and writes ``Claude-Session: ``), the ``=`` and
    attached spellings, a bundle's ``-am``, an attached ``--message=``, and
    a commit's and a tag's text on the standard input."""
    code, verdict = _judge(tmp_path, command)
    assert code == 10, verdict
    assert NEW in verdict, verdict


BESIDE_PASS_ROWS = [
    pytest.param('git commit --allow-empty -m "fix: x\n\n'
                 f'[Claude-Session]({LINK})"', id="markdown-link-whose-text-is-the-key"),
    pytest.param('git commit --allow-empty -m "fix: x\n\nClaude-Sessions: 3"',
                 id="a-key-that-only-begins-alike"),
    pytest.param('git commit --allow-empty -m "fix: x\n\nX-Claude-Session-Count: 2"',
                 id="a-key-that-holds-the-key"),
    pytest.param('git commit --allow-empty -m "fix: x\n\n'
                 'Refs: https://evil.example/claude.ai/code/session_x"',
                 id="another-host-whose-path-holds-the-link"),
    pytest.param('git commit --allow-empty -m "fix: x\n\n'
                 'Refs: https://claude.ai@evil.example/code/session_x"',
                 id="another-host-behind-a-user-part"),
    pytest.param('git commit --allow-empty -m "fix: x\n\n'
                 'Refs: https://claude.ai/code/session_"',
                 id="the-path-ends-at-the-underscore"),
    pytest.param('git commit --allow-empty -m "fix: x\n\n'
                 'Refs: https://claude.ai/code/sessions"',
                 id="a-path-that-only-begins-alike"),
    pytest.param('git commit --allow-empty -m "fix: x\n\n'
                 'Refs: ftp://claude.ai/code/session_x"', id="another-scheme"),
    pytest.param('git commit --allow-empty -m "fix: x\n\nClaude-Session"',
                 id="text-the-key-with-no-colon"),
    pytest.param('git commit --allow-empty -m "fix: x\n\n'
                 f'Refs: see {LINK}"', id="a-value-that-speaks-of-the-link"),
    # a sentence that begins with the link: no link alone, no key before it
    # (fix-session-link-attribution-C1-1)
    pytest.param(f'git commit --allow-empty -m "fix: x\n\n{LINK} holds the talk."',
                 id="the-link-begins-a-sentence"),
    pytest.param(f'git commit --allow-empty -m x --trailer "see {LINK}"',
                 id="trailer-the-link-in-a-sentence"),
    pytest.param(f'git commit --allow-empty -m x --trailer "{LINK} holds the talk"',
                 id="trailer-the-link-begins-a-sentence"),
    pytest.param(f'git commit --allow-empty -m x --trailer "Refs: see {LINK}"',
                 id="trailer-a-value-that-speaks-of-the-link"),
]

# The landed row ``trailer-a-key-that-only-begins-alike`` (ORCH-696) stands
# here again, its command and its id as landed, levelled in its expectation
# alone by the ruling of ORCH-1744 (way (b) on USER row 127;
# co-final-product-355-C2-1): the session reading does not read the key, as
# before, and the key reading refuses it. The rule's page
# (rewrite/spec/rules/bash-git.md) says: "a key whose leading hyphen parts
# spell one of the names the rule's own list holds — hyphens and blanks
# alike (`Claude:`, `Claude-Code:`, `Claude-Sessions:`, `GPT-4:`,
# `Anthropic-API:`), the blanks git drops around the separator (`Claude :`
# — git writes `Claude: yes`) included — is refused with the rule's own
# sentence and way out". The row's twin in a message's text
# (``a-key-that-only-begins-alike``, above) passes as on the base.
BESIDE_KEY_REFUSED_ROWS = [
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Claude-Sessions: 3"', id="trailer-a-key-that-only-begins-alike"),
]


@pytest.mark.parametrize("command", BESIDE_PASS_ROWS)
def test_the_forms_outside_the_ruling_pass(tmp_path, command):
    """The forms the ruling does not name pass as on the base (ORCH-696):
    a Markdown link whose text is the key, a key that only begins alike or
    only holds the key in a message's own text — its trailer twin, whose
    leading hyphen parts spell the tool's name, is refused since the
    ruling of ORCH-1744 and stands in the list beside — a URL of another
    host whose path or user part holds ``claude.ai``, a path that ends at
    ``session_`` or only begins alike, another scheme, the key with no
    colon, and a value that speaks of the link in a sentence, in the text
    and as ``--trailer`` — also a sentence that begins with the link,
    which is no link alone (fix-session-link-attribution-C1-1)."""
    code, verdict = _judge(tmp_path, command)
    assert code == 0, verdict
    assert NEW not in verdict, verdict


@pytest.mark.parametrize("command", BESIDE_KEY_REFUSED_ROWS)
def test_a_trailer_key_whose_leading_parts_spell_the_tool_is_refused(
        tmp_path, command):
    """The landed row of the beside-pass list whose trailer key
    ``Claude-Sessions`` only begins as the session family's key does: the
    session reading still does not answer it, and the key reading refuses
    it since the ruling of ORCH-1744 (way (b) on USER row 127), for the
    key spells the tool's name as the first part of a hyphenated key — git
    writes the line as typed, and the ruling counts it an attribution. The
    message twin in the beside-pass list passes still (the session family
    reads the key ``claude-session``, no other)."""
    code, verdict = _judge(tmp_path, command)
    assert code == 10, verdict
    assert "ai_attribution_trailer" in verdict, verdict
    assert "the trailer's key names an AI tool" in verdict, verdict
    assert NEW not in verdict, verdict


# --- a -F file the rule reads, and a text it cannot read ---------------------

@pytest.mark.parametrize("caller", CALLERS)
def test_a_message_file_with_a_session_line_is_refused(tmp_path, caller):
    """A ``-F`` file the rule reads today is read for the session line as an
    ``-m`` value is (ORCH-696): the reader of the file is the base's."""
    code, verdict = _judge(
        tmp_path, "git commit --allow-empty -F msg.txt", agent=caller,
        files={"msg.txt": f"fix: x\n\nClaude-Session: {LINK}\n"})
    assert code == 10, verdict
    assert NEW in verdict, verdict


@pytest.mark.parametrize("command", [
    pytest.param('git commit --allow-empty -m "$MSG"', id="m-is-a-variable"),
    pytest.param("git commit --allow-empty -F absent.txt", id="file-absent"),
])
def test_an_unread_text_still_answers_the_advice_alone(tmp_path, command):
    """A text the rule cannot read answers ``message_unread`` and nothing
    more, as on the base (ORCH-696): the readers stand."""
    code, verdict = _judge(tmp_path, command)
    assert code == 0, verdict
    assert "message_unread" in verdict, verdict
    assert NEW not in verdict, verdict


# --- the reason, the remedy and the two codes ---------------------------------

def test_the_reason_names_the_line_and_the_remedy_is_its_own(tmp_path):
    """The session block's reason names the line as typed, and its remedy
    is its own: remove the session link line from the message and commit
    again — the attribution lines' remedy is not given for it (ORCH-696)."""
    code, verdict = _judge(
        tmp_path, f'git commit --allow-empty -m "fix: x\n\nClaude-Session: {LINK}"')
    assert code == 10, verdict
    assert f"Claude-Session: {LINK}" in verdict, verdict
    assert REMEDY in verdict, verdict
    assert ATTRIBUTION_REMEDY not in verdict, verdict


def test_the_trailers_reason_names_the_value_and_the_remedy_is_its_own(tmp_path):
    """The ``--trailer`` form's reason names the value as typed, with the
    session remedy (ORCH-696)."""
    code, verdict = _judge(
        tmp_path, f'git commit --allow-empty -m x --trailer "claude-session={LINK}"')
    assert code == 10, verdict
    assert f"claude-session={LINK}" in verdict, verdict
    assert REMEDY in verdict, verdict
    assert ATTRIBUTION_REMEDY not in verdict, verdict


@pytest.mark.parametrize("caller", CALLERS)
def test_a_coauthor_line_and_a_session_line_answer_both_codes(tmp_path, caller):
    """A text that carries an AI co-author line and a session line answers
    both codes, each with its own remedy (ORCH-696)."""
    code, verdict = _judge(
        tmp_path, 'git commit --allow-empty -m "fix: x\n\n'
                  'Co-authored-by: Claude <claude@example.com>\n'
                  f'Claude-Session: {LINK}"', agent=caller)
    assert code == 10, verdict
    assert "bash-git/ai_attribution_coauthor" in verdict, verdict
    assert NEW in verdict, verdict
    assert REMEDY in verdict, verdict
    assert ATTRIBUTION_REMEDY in verdict, verdict


# --- the strengths ------------------------------------------------------------

@pytest.mark.parametrize("command", [
    pytest.param('git commit --allow-empty -m "$(cat <<\'EOF\'\nfix: x\n\n'
                 f'Claude-Session: {LINK}\nEOF\n)"', id="heredoc"),
    pytest.param(f'git commit --allow-empty -m x --trailer "Claude-Session: {LINK}"',
                 id="trailer"),
])
def test_at_advise_the_session_line_is_an_advice(tmp_path, command):
    """At ``attribution = advise`` the session line answers the advice with
    the new code, and the call passes (ORCH-696). The message typed through
    a here-document inside a substitution is the message form's own, part
    of the grammar, and answers the advice as its spelling's own rule
    answers it (levelled again, tests alone, by the message form's round's
    second ruled pass, (T4))."""
    code, verdict = _judge(tmp_path, command, config=_ADVISE_CONFIG)
    assert code == 0, verdict
    assert f"advice [{NEW}]" in verdict, verdict


@pytest.mark.parametrize("caller", CALLERS)
def test_at_advise_the_here_document_is_refused_as_its_spelling(
        tmp_path, caller):
    """At ``attribution = advise`` the message typed through a
    here-document inside a substitution is the message form's own and
    answers the advice as its spelling's own rule answers it (levelled
    again, tests alone, by the message form's round's second ruled pass,
    (T4): the cell asserts the attribution's own answer for the spelling,
    as the file did before co-final-product-375's third pass levelled
    it); the same message typed inside one pair of quotes behind -m, the
    allowed spelling, passes and answers the advice."""
    code, verdict = _judge(
        tmp_path,
        'git commit --allow-empty -m "$(cat <<\'EOF\'\nfix: x\n\n'
        f'Claude-Session: {LINK}\nEOF\n)"',
        config=_ADVISE_CONFIG, agent=caller)
    assert code == 0, verdict
    assert f"advice [{NEW}]" in verdict, verdict
    code, verdict = _judge(
        tmp_path,
        'git commit --allow-empty -m \'fix: x\n\n'
        f'Claude-Session: {LINK}\'',
        config=_ADVISE_CONFIG, agent=caller)
    assert code == 0, verdict
    assert f"advice [{NEW}]" in verdict, verdict


@pytest.mark.parametrize("command", [
    pytest.param('git commit --allow-empty -m "$(cat <<\'EOF\'\nfix: x\n\n'
                 f'Claude-Session: {LINK}\nEOF\n)"', id="heredoc"),
    pytest.param(f'git commit --allow-empty -m x --trailer "Claude-Session: {LINK}"',
                 id="trailer"),
])
def test_at_off_the_session_line_answers_nothing(tmp_path, command):
    """At ``attribution = off`` nothing of the attribution check is read,
    the session line included (ORCH-696). The message form's own spelling
    passes as its spelling's own rule answers it (levelled again, tests
    alone, by the message form's round's second ruled pass, (T4))."""
    code, verdict = _judge(tmp_path, command, config=_OFF_CONFIG)
    assert code == 0, verdict
    assert "ai_attribution_" not in verdict, verdict


@pytest.mark.parametrize("caller", CALLERS)
def test_at_off_the_here_document_is_refused_as_its_spelling(
        tmp_path, caller):
    """At ``attribution = off`` nothing of the attribution check is read,
    the session line included, and the message typed through a
    here-document inside a substitution passes as its spelling's own rule
    answers it (levelled again, tests alone, by the message form's round's
    second ruled pass, (T4): the cell asserts the attribution's own answer
    for the spelling, as the file did before co-final-product-375's third
    pass levelled it); the same message typed inside one pair of quotes
    behind -m, the allowed spelling, passes."""
    code, verdict = _judge(
        tmp_path,
        'git commit --allow-empty -m "$(cat <<\'EOF\'\nfix: x\n\n'
        f'Claude-Session: {LINK}\nEOF\n)"',
        config=_OFF_CONFIG, agent=caller)
    assert code == 0, verdict
    assert "ai_attribution_" not in verdict, verdict
    code, verdict = _judge(
        tmp_path, 'git commit --allow-empty -m "fix: x\n\n'
        f'Claude-Session: {LINK}"',
        config=_OFF_CONFIG, agent=caller)
    assert code == 0, verdict
    assert "ai_attribution_" not in verdict, verdict


@pytest.mark.parametrize("caller", CALLERS)
def test_a_short_bundle_here_document_is_refused_as_its_spelling(
        tmp_path, caller):
    """A here-document inside a substitution behind a short bundle that
    ends in no ruled option word — the kept near miss the message form's
    rows hold — is no message form of the list: the grammar's own refusal
    stands (one refusal of the here-document's own code beside the levelled
    cells, the director's term (3) on USER row 157; the round's second
    ruled pass, (T4))."""
    code, verdict = _judge(
        tmp_path,
        'git commit --allow-empty -am "$(cat <<\'EOF\'\nfix: x\n\n'
        f'Claude-Session: {LINK}\nEOF\n)"',
        config=_ADVISE_CONFIG, agent=caller)
    assert code == 10, verdict
    assert "merge-guard/opaque_heredoc" in verdict, verdict


# --- the narrowing (ruling 1 of the second round, ORCH-696) -------------------

# (id, command, files): a value under another key that only BEGINS with the
# session link passes, by the director's words 'a line that holds nothing but
# a link' and 'a link inside a sentence passes' (ruling 1).
NARROW_PASS_ROWS = [
    pytest.param(f'git commit --allow-empty -m "fix: x\n\nSee: {LINK} for the discussion"',
                 {}, id="a01-line-of-a-m-text"),
    pytest.param("git commit --allow-empty -F msg.txt",
                 {"msg.txt": f"fix: x\n\nSee: {LINK} for the discussion\n"},
                 id="f01-a-file-the-rule-reads"),
    pytest.param(f'git commit --allow-empty -m x --trailer "See: {LINK} for the discussion"',
                 {}, id="b01-a-trailer-value"),
    pytest.param('git commit --allow-empty -m "fix: x\n\n'
                 f'See: {LINK} for the discussion\n\nmore words of the body here"',
                 {}, id="a46-a-middle-paragraph"),
    pytest.param('git commit --allow-empty -m "fix: x\n\n'
                 f'This follows the talk kept under\nsession: {LINK} which\nran long."',
                 {}, id="a51-middle-line-of-a-wrapped-sentence"),
]

# the values that are, whole, one word holding the link: still refused
NARROW_REFUSE_ROWS = [
    pytest.param(f'git commit --allow-empty -m "fix: x\n\nRefs: {LINK}"',
                 id="refs-colon-the-link"),
    pytest.param(f'git commit --allow-empty -m "fix: x\n\nRefs : {LINK}"',
                 id="refs-blanks-before-the-colon-the-link"),
    pytest.param(f'git commit --allow-empty -m "fix: x\n\nLink:{LINK}"',
                 id="link-no-blank-after-the-colon"),
    pytest.param(f'git commit --allow-empty -m "fix: x\n\nSee: {LINK}."',
                 id="link-with-a-character-joined-to-it"),
]


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("command,files", NARROW_PASS_ROWS)
def test_a_value_that_only_begins_with_the_link_passes(tmp_path, command, files, caller):
    """A value under another key that only begins with the session link
    passes — as a line of a ``-m`` text, in a ``-F`` file the rule reads, as
    a ``--trailer`` value, in a middle paragraph and as the middle line of a
    wrapped sentence — for the main session and the implementer alike
    (ruling 1 of the round fix-session-link-attribution-r2, ORCH-696)."""
    code, verdict = _judge(tmp_path, command, agent=caller, files=files)
    assert code == 0, verdict
    assert NEW not in verdict, verdict


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("command", NARROW_REFUSE_ROWS)
def test_a_value_that_is_one_word_holding_the_link_is_refused(tmp_path, command, caller):
    """A value that is one word holding the session link — the link after
    ``Refs:`` with or without blanks before the colon, the link with no
    blank after the colon, the link with a character joined to it — is
    refused as before (ruling 1, ORCH-696: the narrowing leaves every
    one-word spelling refused)."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 10, verdict
    assert NEW in verdict, verdict


# --- the line the shell makes at run time (ruling 3, ORCH-759) ----------------

# Where the co-author reading refuses its line, the session line is refused
# too: the escape of a line's end (a backslash and an n) ends a line where
# the shell makes the text's lines at run time — a value the shell reader
# hands with a leading ``$``, and the command text.
RUNTIME_TURN_ROWS = [
    pytest.param("git commit --allow-empty -m $'fix: x\\n\\nClaude-Session: "
                 f"{LINK}'", id="w01-ansi-c-word-after-two-escapes"),
    pytest.param("git commit --allow-empty -m $'fix: x\\r\\n\\r\\nClaude-Session: "
                 f"{LINK}'", id="w22-carriage-return-escapes"),
    pytest.param("git merge --no-ff -m $'merge: x\\n\\nClaude-Session: "
                 f"{LINK}' story/S-1.01", id="w24-in-a-merge"),
    pytest.param("git tag -a v9.9.7 -m $'release\\n\\nClaude-Session: "
                 f"{LINK}'", id="w25-in-a-tag"),
    pytest.param("printf 'fix: x\\n\\nClaude-Session: "
                 f"{LINK}\\n' | git commit --allow-empty -F -", id="w03-printf-piped-to-F-dash"),
    pytest.param("echo -e 'fix: x\\n\\nClaude-Session: "
                 f"{LINK}' | git commit --allow-empty -F -", id="w04-echo-e-piped-to-F-dash"),
    pytest.param("git commit --allow-empty -F - <<< $'fix: x\\n\\nClaude-Session: "
                 f"{LINK}'", id="w12-here-string-to-F-dash"),
    pytest.param("git commit --allow-empty -m \"$(printf 'fix: x\\n\\nClaude-Session: "
                 f"{LINK}')\"", id="w06-printf-into-m-after-escapes"),
    pytest.param("git commit --allow-empty -m \"$(echo -e 'fix: x\\n\\nClaude-Session: "
                 f"{LINK}')\"", id="w08-echo-e-into-m-after-escapes"),
    pytest.param("git commit --allow-empty -m \"$(echo 'fix: x\\n\\nClaude-Session: "
                 f"{LINK}')\"", id="w29-echo-without-e-into-m-after-escapes"),
    pytest.param("git commit --allow-empty -m \"$(printf \"fix: x\\n\\nClaude-Session: "
                 f"{LINK}\")\"", id="w23-printf-into-m-double-quoted-format"),
    pytest.param("git commit --allow-empty -m $'fix: x\\n\\n"
                 f"{LINK}'", id="v07-the-link-alone-after-escapes"),
    pytest.param("git commit --allow-empty -m $'fix: x\\n\\nRefs: "
                 f"{LINK}'", id="v14-refs-the-link-after-escapes"),
]

# the passes that bound the escape reading, pinned
RUNTIME_PASS_ROWS = [
    pytest.param('git commit --allow-empty -m "fix: x\\n\\nClaude-Session: '
                 f'{LINK}"', id="w09-typed-in-a-plain-quoted-value"),
    pytest.param('git commit --allow-empty -m "docs: a line Claude-Session: '
                 f'{LINK} is refused in a text"', id="w19-a-sentence-that-quotes-the-line"),
    pytest.param('git commit --allow-empty -m "$(cat <<\'EOF\'\ndocs: x\n\n'
                 f'we refuse the line Claude-Session: {LINK} now\nEOF\n)"',
                 id="w20-a-sentence-in-a-here-document"),
    pytest.param("git commit --allow-empty -m $'fix: x\\n\\nsee "
                 f"{LINK} for the talk'", id="v08-a-link-in-a-sentence-after-escapes"),
    pytest.param("printf 'fix: x\\n\\nsee "
                 f"{LINK} for the talk\\n' | git commit --allow-empty -F -",
                 id="v12-a-link-in-a-sentence-piped"),
    pytest.param("git commit --allow-empty -m $'fix: x\\n\\nSee: "
                 f"{LINK} for the discussion'", id="v09-see-link-words-after-escapes"),
    pytest.param("printf 'fix: x\\n\\nwe refuse the line Claude-Session: "
                 f"{LINK} now\\n' | git commit --allow-empty -F -",
                 id="v15-a-sentence-in-a-piped-printf"),
    pytest.param('git commit --allow-empty -m "fix: keep C:\\\\new\\\\notes readable"',
                 id="v10-a-path-with-a-backslash-and-an-n"),
]


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("command", RUNTIME_TURN_ROWS)
def test_the_line_the_shell_makes_at_run_time_is_refused(tmp_path, command, caller):
    """Where the shell makes the text's lines at run time — a value handed
    with a leading ``$`` (an ANSI-C word), the command text of a value that
    rode a substitution or of a ``-F -`` — the escape of a line's end ends a
    line as a newline does, and the session line after it is refused, for
    the main session and the implementer alike (ruling 3 of the round
    fix-session-link-attribution-r2, ORCH-759: parity with the co-author
    reading and nothing wider)."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 10, verdict
    assert NEW in verdict, verdict


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("command", RUNTIME_PASS_ROWS)
def test_where_no_line_end_is_made_the_line_passes(tmp_path, command, caller):
    """Nothing wider: typed in a plain quoted value the shell makes no line
    end and git stores one line; a sentence that quotes the line passes in
    every kind of text; the link in a sentence passes after escapes; a path
    that holds a backslash and an n is no line end; a note's text is read
    for the eleven patterns alone (ruling 3, ORCH-759). The same sentence
    typed through a here-document inside a substitution — the w20 spelling
    — is the message form's own, and passes as its attribution reading
    answers."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 0, verdict
    assert NEW not in verdict, verdict


@pytest.mark.parametrize("caller", CALLERS)
def test_a_sentence_in_a_here_document_is_refused_as_its_spelling(
        tmp_path, caller):
    """The w20 spelling — a sentence typed through a here-document inside a
    substitution — is the message form's own and answers as its spelling's
    own rule answers it: the line rides in the body as data, and no session
    code answers (levelled again, tests alone, by the message form's
    round's second ruled pass, (T4): the cell asserts the attribution's own
    answer for the spelling, as the file did before co-final-product-375's
    third pass levelled it); the same sentence typed in a plain quoted
    value, the allowed spelling above, passes."""
    code, verdict = _judge(
        tmp_path,
        'git commit --allow-empty -m "$(cat <<\'EOF\'\ndocs: x\n\n'
        f'we refuse the line Claude-Session: {LINK} now\nEOF\n)"',
        agent=caller)
    assert code == 0, verdict
    assert NEW not in verdict, verdict


def test_a_notes_text_is_read_for_the_eleven_patterns_alone(tmp_path):
    """A note's text answers no session code where the session verbs do not
    reach it, as on the base (ruling 3, ORCH-759; the main session, whose
    row grants the verb): the co-author twin answers there, the session
    line does not (w26 of the round's measure). RE-RULED BY NAME with
    fix-holdout-git-wall (ORCH-1536). OLD: exit 0. NEW: exit 10 by the git
    wall, which refuses the call for a caller walled from the holdout
    (read-walls/class_denied); the session code is still absent."""
    code, verdict = _judge(tmp_path, "git notes add -m $'note\\n\\nClaude-Session: "
                                    f"{LINK}'")
    assert code == 10, verdict
    assert "read-walls/class_denied" in verdict, verdict
    assert NEW not in verdict, verdict


# --- the --trailer value's own lines (ruling 4, ORCH-760) ---------------------

TRAILER_LINES_TURN_ROWS = [
    pytest.param('git commit --allow-empty -m x --trailer "x\nClaude-Session: y"',
                 id="b13-a-two-line-value-the-key-second"),
    pytest.param(f'git commit --allow-empty -m x --trailer "Refs: x\n{LINK}"',
                 id="b16-a-two-line-value-the-link-alone-second"),
    pytest.param(f'git commit --allow-empty -m x --trailer "Refs: a\nClaude-Session: {LINK}"',
                 id="w17-the-key-line-second"),
    pytest.param("git commit --allow-empty -m x --trailer $'Refs: a\\nClaude-Session: "
                 f"{LINK}'", id="w27-the-key-line-second-after-escapes"),
    pytest.param(f'git commit --allow-empty -m x --trailer "Key={LINK}"',
                 id="a-key-equals-the-link-first-line"),
]

TRAILER_LINES_PASS_ROWS = [
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Refs: a\nReviewed-by: Jo <jo@example.com>"',
                 id="v03-a-persons-second-line"),
    pytest.param(f'git commit --allow-empty -m x --trailer "Refs: a\nsee {LINK} for the talk"',
                 id="v04-the-link-in-a-sentence-second"),
    pytest.param(f'git commit --allow-empty -m x --trailer "Refs: <{LINK}>"',
                 id="v05-the-link-in-angle-brackets"),
    pytest.param(f'git commit --allow-empty -m "fix: x\n\nRefs: <{LINK}>"',
                 id="v06-the-link-in-angle-brackets-in-a-text"),
    pytest.param(f'git commit --allow-empty -m x --trailer "Refs: a\\n{LINK}"',
                 id="w18-the-escape-typed"),
]


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("command", TRAILER_LINES_TURN_ROWS)
def test_a_multi_line_trailer_values_further_lines_are_read(tmp_path, command, caller):
    """A ``--trailer`` value of more than one line is read as git writes it:
    the first line as git splits the value, every further line as a line of
    a text — the key line second and the link alone second are refused, for
    the main session and the implementer alike (ruling 4 of the round
    fix-session-link-attribution-r2, ORCH-760)."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 10, verdict
    assert NEW in verdict, verdict


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("command", TRAILER_LINES_PASS_ROWS)
def test_the_trailer_lines_that_pass(tmp_path, command, caller):
    """A person's second line passes, a second line that holds the link in
    a sentence passes, the link in angle brackets under another key passes
    in a text and as a ``--trailer`` value (it is not the link alone), and
    the escape typed in a plain quoted value is one line to git (ruling 4,
    ORCH-760)."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 0, verdict
    assert NEW not in verdict, verdict


# --- a --trailer value whose first line is the link alone (ORCH-760) ---------

TRAILER_FIRST_TURN_ROWS = [
    pytest.param(f'git commit --allow-empty -m x --trailer "{LINK}\nfoo"',
                 id="first-line-the-link-alone"),
    pytest.param(f'git commit --allow-empty -m x --trailer "{LINK}"',
                 id="the-one-line-value-stays-refused"),
]

TRAILER_FIRST_PASS_ROWS = [
    pytest.param(
        f'git commit --allow-empty -m x --trailer "{LINK} holds the talk\nfoo"',
        id="first-line-the-link-in-a-sentence"),
]


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("command", TRAILER_FIRST_TURN_ROWS)
def test_a_trailer_values_first_line_that_is_the_link_alone_is_refused(
        tmp_path, command, caller):
    """A ``--trailer`` value whose FIRST line is the session link alone is
    read as git reads it: git splits the scheme and writes the trailer
    ``https: //claude.ai/...``, so the value is a session trailer though
    neither its further lines nor its tail is one, for the main session and
    the implementer alike (ORCH-760)."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 10, verdict
    assert NEW in verdict, verdict


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("command", TRAILER_FIRST_PASS_ROWS)
def test_a_trailer_values_first_line_that_is_not_the_link_passes(
        tmp_path, command, caller):
    """A ``--trailer`` value whose first line only holds the link in a
    sentence passes (ORCH-760): the first line is not the link alone."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 0, verdict
    assert NEW not in verdict, verdict


# --- the grid over the line grammar (fix-session-link-attribution-C2-1,
# --- widened by r2-C1-1): one case per product of the clauses the page states

_GRID_LEADS = (("none", ""), ("blank", " "), ("tab", "\t"))
_GRID_COLONS = (("none", ""), ("blank", " "), ("tab", "\t"))
_GRID_KEYS = (("mixed", "Claude-Session"), ("upper", "CLAUDE-SESSION"))
_GRID_VALUE = "none"
_GRID_LINK_VALUE = LINK




def _grid_cases():
    """Every case as a ``pytest.param``: a command whose read text holds the
    form line behind a line end of one spelling, an expectation, an id that
    names the kind of text, the place, the line end and the form. The grid
    is the product of the axes the page states: the kind of text (a plain
    quoted ``-m``, an ANSI-C ``-m``, a double-quoted ``-m`` that begins with
    a variable, a ``-F`` file, ``-F -`` from a piped printf, ``-F -`` from a
    quoted here-document, a substitution into ``-m``, a plain
    ``--trailer``, an ANSI-C ``--trailer``); the line end before the form
    line (a real newline, the escape ``\\n``, a doubled backslash and an n);
    the form line's place (first, second, third — a first line has no line
    end before it and rides without the escape spellings, and the variable
    kind's value begins with the variable, so it has no first place); and
    the form (the key with none, the key with the link, the link alone under
    ``Refs``, the link first under ``See`` — a value that only begins with
    the link — the link alone, and a sentence that quotes the line). The
    expectation is computed from the page's sentence: a line ends at a real
    newline everywhere, at the escape ``\\n`` only in a value the shell
    reader hands with a leading ``$`` or in the command text, never after a
    doubled backslash — unless the value is double-quoted and begins with a
    variable, which the shell halves for the reader — and every line of a
    ``--trailer`` value after the first is a line of a text; the key forms
    and the link alone are refused where the form line begins a line of the
    read text, the link first under ``See`` and a sentence that quotes the
    line pass. In the command text a line of the two link forms ends where
    its quoted word ends, so a piped printf's link forms refuse too at a
    line end a newline or the escape makes, and only its doubled-backslash
    cases pass."""
    refused_forms = {"k-none", "k-link", "v-link", "b-link"}
    forms = (
        ("k-none", "Claude-Session: none"),
        ("k-link", f"Claude-Session: {LINK}"),
        ("v-link", f"Refs: {LINK}"),
        ("see-a01", f"See: {LINK} for the discussion"),
        ("b-link", LINK),
        ("sentence", f"we keep the line Claude-Session: {LINK} cited"),
    )
    fillers = {1: [], 2: ["fix: x"], 3: ["fix: x", "middle"]}
    seps = (("real", "\n"), ("escape", "\\n"), ("doubled", "\\\\n"))
    kinds = (
        ("m-plain", False, (1, 2, 3)),
        ("m-ansi-c", True, (1, 2, 3)),
        ("m-var", True, (2, 3)),
        ("f-file", False, (1, 2, 3)),
        ("f-dash-printf", True, (1, 2, 3)),
        ("f-dash-heredoc", True, (1, 2, 3)),
        ("subst-m", True, (1, 2, 3)),
        ("trailer", False, (1, 2, 3)),
        ("trailer-ansi-c", True, (1, 2, 3)),
    )

    def command_for(kind, body):
        if kind == "m-plain" or kind == "m-var":
            return f'git commit --allow-empty -m "{body}"', {}
        if kind == "m-ansi-c":
            return f"git commit --allow-empty -m $'{body}'", {}
        if kind == "f-file":
            return "git commit --allow-empty -F msg.txt", {"msg.txt": body}
        if kind == "f-dash-printf":
            return f"printf '{body}' | git commit --allow-empty -F -", {}
        if kind == "f-dash-heredoc":
            return f"git commit --allow-empty -F - <<'EOF'\n{body}\nEOF", {}
        if kind == "subst-m":
            return (
                "git commit --allow-empty -m \"$(cat <<'EOF'\n"
                f"{body}\nEOF\n)\"", {})
        if kind == "trailer":
            return f'git commit --allow-empty -m x --trailer "{body}"', {}
        return f"git commit --allow-empty -m x --trailer $'{body}'", {}

    def expected(kind, escapes, place, sep_name, form_name):
        # the page's sentence: a line ends at a real newline everywhere, at
        # the escape only where the shell makes the text's lines at run
        # time, never after a doubled backslash. A first line has no line
        # end before it — and a form line glued behind the `$` of an
        # ANSI-C word (the reader hands the `$` before the line) begins no
        # line of the read text. In the command text a line of the two link
        # forms ends where its quoted word ends, so a piped printf's link
        # forms refuse at a line end too. An ANSI-C --trailer value's first
        # line is read as git
        # splits it: its token carries the leading `$`, and only the tail's
        # link alone is read. Inside a double-quoted value that begins with
        # a variable the shell halves a doubled backslash, and the escape
        # the reader hands ends a line for the variable kind.
        if place == 1:
            if kind == "trailer-ansi-c":
                return "refused" if form_name in ("k-link", "v-link") \
                    else "passes"
            starts = kind in ("m-plain", "f-file", "f-dash-heredoc",
                              "subst-m", "trailer")
        elif sep_name == "real":
            starts = True
        elif sep_name == "escape":
            starts = escapes
        else:
            starts = kind == "m-var"
        if starts and form_name in refused_forms:
            return "refused"
        return "passes"

    cases = []
    for lead_name, lead in _GRID_LEADS:
        for colon_name, colon in _GRID_COLONS:
            for key_name, key in _GRID_KEYS:
                for value_name, value in (
                        ("none", _GRID_VALUE), ("link", _GRID_LINK_VALUE)):
                    line = f"{lead}{key}{colon}: {value}"
                    cases.append(pytest.param(
                        'git commit --allow-empty -m "fix: x\n\n' + line + '"',
                        "refused", {},
                        id=f"k-leading-{lead_name}-colon-{colon_name}"
                           f"-key-{key_name}-value-{value_name}"))
            for value_name, value in (
                    ("link", _GRID_LINK_VALUE), ("see-link", f"see {_GRID_LINK_VALUE}")):
                line = f"{lead}Refs{colon}: {value}"
                cases.append(pytest.param(
                    'git commit --allow-empty -m "fix: x\n\n' + line + '"',
                    "refused" if value_name == "link" else "passes", {},
                    id=f"v-leading-{lead_name}-colon-{colon_name}-{value_name}"))
    for value_name, value, expect in (
            ("link", _GRID_LINK_VALUE, "refused"),
            ("blanks", f"  {_GRID_LINK_VALUE}  ", "refused"),
            ("sentence", f"{_GRID_LINK_VALUE} holds the talk.", "passes")):
        cases.append(pytest.param(
            'git commit --allow-empty -m "fix: x\n\n' + value + '"', expect,
            {}, id=f"b-{value_name}"))
    for name, line in (
            ("k", f"Claude-Session: {_GRID_LINK_VALUE}"),
            ("v", f"Refs: {_GRID_LINK_VALUE}"),
            ("b", _GRID_LINK_VALUE)):
        cases.append(pytest.param(
            "git commit --allow-empty -m $'fix: x\\n\\n" + line + "'",
            "refused", {}, id=f"escape-ansi-c-{name}"))
        cases.append(pytest.param(
            'git commit --allow-empty -m x --trailer "x\n' + line + '"',
            "refused", {}, id=f"trailer-second-line-{name}"))
    for kind, escapes, places in kinds:
        for place in places:
            for sep_name, sep in ((sp, text) for sp, text in seps
                                  if place > 1) if place > 1 else (("real", ""),
                                                                   ):
                for form_name, form in forms:
                    if kind == "m-var":
                        head = "$SUBJECT" if place == 2 else \
                            "$SUBJECT\nfix: x"
                        body = head + sep + form
                    else:
                        items = fillers[place]
                        body = form if not items else \
                            "\n".join(items) + sep + form
                    command, files = command_for(kind, body)
                    expectation = expected(kind, escapes, place, sep_name,
                                           form_name)
                    tail = "" if place == 1 else f"-{sep_name}"
                    cases.append(pytest.param(
                        command, expectation, files,
                        id=f"{kind}-place{place}{tail}-{form_name}"))
    return cases


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("command,expectation,files", _grid_cases())
def test_the_grid_over_the_line_grammar(tmp_path, command, expectation, files,
                                        caller):
    """The grid over the session reading's line grammar, judged for the main
    session and the implementer (fix-session-link-attribution-C2-1, widened
    by r2-C1-1): every product of the axes the page states — the kind of
    text, the line end before the line, the line's place, the form — has a
    case, with the expectation computed from the page's sentence, so each
    clause's break turns its own cases red. The message typed through a
    here-document inside a substitution — the subst-m kind — is the
    message form's own, part of the grammar, and its cells answer the
    attribution's own reading of their session line, as the m-plain kind's
    do (levelled again, tests alone, by the message form's round's second
    ruled pass, (T4))."""
    code, verdict = _judge(tmp_path, command, agent=caller, files=files)
    if expectation == "refused":
        assert code == 10, verdict
        assert NEW in verdict, verdict
    else:
        assert code == 0, verdict
        assert NEW not in verdict, verdict


# --- the command text's line ends where its quoted word ends (r2-C2-1) --------

# A line `Refs: <link>` (or the bare link) that a printf or echo format ends
# at its closing quote carries the rest of the command; the ruling of
# fix-session-link-attribution-r2-C2-1 reads a line of the two link forms in
# the command text up to the quote mark that closes its word, as typed and as
# cut (the fourth round). The list holds twenty-five spellings: the entry's
# (1) to (9), the redirections and the single `&` among them, the `<`
# redirection, and the comment and the line continuation after the closing
# quote, with the bare link beside `Refs: <link>` (ORCH-977); each is judged
# beside its co-author twin.
COMMAND_SPELLING_ROWS = [
    pytest.param("printf 'fix: x\n\nRefs: " + LINK + "' | git commit --allow-empty -F -",
                 id="1-printf-piped-to-f-dash"),
    pytest.param('git commit --allow-empty -m "$(printf \'fix: x\n\nRefs: '
                 + LINK + '\')" && git log -1',
                 id="2-printf-into-m-real-newlines"),
    pytest.param("echo 'fix: x\n\nRefs: " + LINK + "' | git commit --allow-empty -F -",
                 id="3-echo-piped-to-f-dash"),
    pytest.param("printf 'fix: x\\n\\nRefs: " + LINK + "' | git commit --allow-empty -F -",
                 id="4-printf-piped-to-f-dash-escapes"),
    pytest.param("printf 'fix: x\\n\\n" + LINK + "' | git commit --allow-empty -F -",
                 id="5-the-bare-link-escapes"),
    pytest.param("echo -e 'fix: x\\n\\nRefs: " + LINK + "' | git commit --allow-empty -F -",
                 id="6-echo-e-piped-to-f-dash-escapes"),
    pytest.param("git commit --allow-empty -F - <<< $'fix: x\\n\\nRefs: "
                 + LINK + "' && git log -1",
                 id="7-here-string-to-f-dash-escapes"),
    pytest.param('git commit --allow-empty -m "$(printf \'fix: x\\n\\nRefs: '
                 + LINK + '\')" && git log -1',
                 id="8-printf-into-m-escapes"),
    pytest.param("printf 'fix: x\n\n" + LINK + "' | git commit --allow-empty -F -",
                 id="9-printf-the-bare-link-real-newlines"),
    pytest.param("echo 'fix: x\n\n" + LINK + "' | git commit --allow-empty -F -",
                 id="9-echo-the-bare-link-real-newlines"),
    # the quote that closes the format's word followed by a redirection or
    # by a single ampersand (the check fix-session-link-attribution-r2-C2-1):
    # a redirection adds no text to what printf or the here-string hands git
    pytest.param("printf 'fix: x\n\nRefs: " + LINK + "' 2>/dev/null | "
                 "git commit --allow-empty -F -",
                 id="c2-1-printf-piped-stderr-shunted"),
    pytest.param('git commit --allow-empty -F - <<< "fix: x\n\nRefs: '
                 + LINK + '" >/dev/null 2>&1',
                 id="c2-1-here-string-shunted"),
    pytest.param("printf 'fix: x\n\nRefs: " + LINK + "' 2>&1 | "
                 "git commit --allow-empty -F -",
                 id="c2-1-printf-piped-stderr-joined"),
    pytest.param("printf 'fix: x\n\n" + LINK + "' 2>&1 | "
                 "git commit --allow-empty -F -",
                 id="c2-1-printf-the-bare-link-stderr-joined"),
    pytest.param("git commit --allow-empty -F - <<< $'fix: x\\n\\nRefs: "
                 + LINK + "' > out.txt",
                 id="c2-1-here-string-to-a-file"),
    pytest.param("git commit --allow-empty -F - <<< $'fix: x\\n\\nRefs: "
                 + LINK + "' & wait",
                 id="c2-1-here-string-then-wait"),
    # the `<` redirection closes the quoted word too (r3-C2-1's own row)
    pytest.param("printf 'fix: x\n\nRefs: " + LINK + "' < /dev/null | "
                 "git commit --allow-empty -F -",
                 id="r4-read-redirect-to-f-dash"),
    # after the closing quote a comment or a line continuation is no word of
    # the shell: the cut is made there too (ORCH-977); the bare link beside
    # `Refs: <link>`
    pytest.param("git commit --allow-empty -F - <<< 'fix: x\n\nRefs: "
                 + LINK + "' # a note", id="r4-c05-comment-to-f-dash"),
    pytest.param("git commit --allow-empty -F - <<< 'fix: x\n\n" + LINK
                 + "' # a note", id="r4-c05-comment-bare-link"),
    pytest.param("printf 'fix: x\n\nRefs: " + LINK + "' \\\n  | "
                 "git commit --allow-empty -F -",
                 id="r4-c06-continuation-to-f-dash"),
    pytest.param("printf 'fix: x\n\n" + LINK + "' \\\n  | "
                 "git commit --allow-empty -F -",
                 id="r4-c06-continuation-bare-link"),
    pytest.param("printf 'fix: x\\n\\nRefs: " + LINK + "' \\\n  | "
                 "git commit --allow-empty -F -",
                 id="r4-c06e-continuation-escapes"),
    pytest.param("printf 'fix: x\\n\\n" + LINK + "' \\\n  | "
                 "git commit --allow-empty -F -",
                 id="r4-c06e-continuation-bare-link"),
    pytest.param("git commit --allow-empty -m \"$(printf 'fix: x\n\nRefs: "
                 + LINK + "' \\\n)\"", id="r4-c06m-continuation-into-m"),
    pytest.param("git commit --allow-empty -m \"$(printf 'fix: x\n\n" + LINK
                 + "' \\\n)\"", id="r4-c06m-continuation-bare-link"),
]

_COMMAND_TWIST = "Co-Authored-By: Claude <c@example.com>"


def _coauthor_twin(command: str) -> str:
    """The spelling's co-author twin: the co-author line where the link line
    stands (ruling 3 reads both by the same readers, ORCH-759)."""
    return (command.replace(f"Refs: {LINK}", _COMMAND_TWIST)
                   .replace(LINK, _COMMAND_TWIST))


COMMAND_SPELLING_PASS_ROWS = [
    pytest.param("printf 'fix: x\\n\\nSee: " + LINK + " for the discussion' "
                 "| git commit --allow-empty -F -", {},
                 id="a-sentence-in-a-piped-printf"),
    pytest.param("echo \"it's Refs: " + LINK + " here\" | git commit --allow-empty -F -",
                 {}, id="a-quote-no-operator-follows"),
    pytest.param("git commit --allow-empty -m 'Refs: " + LINK + "\" && echo done'",
                 {}, id="a-plain-quoted-m-value-as-on-since"),
    pytest.param("git commit --allow-empty -F msg.txt",
                 {"msg.txt": "fix: x\n\nRefs: " + LINK + "\" && echo done\n"},
                 id="a-files-own-text-as-on-since"),
    # the cut's own limit: a further word follows the closing quote of the
    # format's word — echo joins it and printf may print it through a
    # conversion (a format with no conversion prints once)
    pytest.param("printf 'fix: x\n\nRefs: " + LINK + "' \"$X\" | "
                 "git commit --allow-empty -F -", {},
                 id="a-word-follows-the-quote-of-a-printf-format"),
    pytest.param("printf 'fix: x\n\nRefs: " + LINK + "' as typed | "
                 "git commit --allow-empty -F -", {},
                 id="typed-words-follow-the-quote"),
]


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("command", COMMAND_SPELLING_ROWS)
def test_the_command_text_line_ends_where_its_quoted_word_ends(
        tmp_path, command, caller):
    """In the command text, a line of the two link forms ends where its
    quoted word ends: at the quote mark that the line's end follows, or that
    blanks and a control operator of the shell, a redirection operator, a
    backslash at the line's end, or a comment follow, for a printf or echo
    format ends its word there and carries the rest of the command after it
    — the list's twenty-five spellings are refused, the redirections and the
    single ``&`` among them, for the main session and the implementer alike
    (the ruling of fix-session-link-attribution-r2-C2-1, widened by r3 and
    by the fourth round)."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 10, verdict
    assert NEW in verdict, verdict


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("command", COMMAND_SPELLING_ROWS)
def test_the_coauthor_twin_of_each_command_spelling_is_refused(
        tmp_path, command, caller):
    """The co-author twin of each command-text spelling is refused as its
    twin is: parity (ruling 3, ORCH-759) — no session link is in the twin's
    text, so the session reading answers nothing there."""
    code, verdict = _judge(tmp_path, _coauthor_twin(command), agent=caller)
    assert code == 10, verdict
    assert "bash-git/ai_attribution_coauthor" in verdict, verdict
    assert NEW not in verdict, verdict


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("command,files", COMMAND_SPELLING_PASS_ROWS)
def test_the_command_text_cut_passes_what_it_must(tmp_path, command, files,
                                                  caller):
    """Nothing wider: a sentence whose value up to the mark is no single
    word passes, a quote mark that no operator and no line end follows ends
    nothing, and the cut is the command text's alone — a plain quoted ``-m``
    value and a ``-F`` file's own text answer as on ``since`` (the ruling of
    fix-session-link-attribution-r2-C2-1)."""
    code, verdict = _judge(tmp_path, command, agent=caller, files=files)
    assert code == 0, verdict
    assert NEW not in verdict, verdict


# --- the cut never ends the link inside its own word (ORCH-976) ----------------

# A session link's user part may hold a quote mark that an operator follows;
# the third round's cut ends the line inside the link's own word, and only
# the cut line was judged. The line is read as typed and as cut: the twelve
# spellings h01 to h12 of the third report's rows are refused through the
# as-typed reading; the controls h13 to h16 answer as they read on the mark.
QLINK = "https://u'|x@claude.ai/code/session_011abc"

CUT_IN_WORD_ROWS = [
    pytest.param("git commit --allow-empty -F - <<'EOF'\nfix: x\n\nRefs: "
                 + QLINK + "\nEOF", id="h01"),
    pytest.param("git commit --allow-empty -F - <<'EOF'\nfix: x\n\nRefs: "
                 "https://u';x@claude.ai/code/session_011abc\nEOF", id="h02"),
    pytest.param("git commit --allow-empty -F - <<'EOF'\nfix: x\n\nRefs: "
                 "https://u')x@claude.ai/code/session_011abc\nEOF", id="h03"),
    pytest.param("git commit --allow-empty -F - <<'EOF'\nfix: x\n\nRefs: "
                 "https://u'&x@claude.ai/code/session_011abc\nEOF", id="h04"),
    pytest.param("git commit --allow-empty -F - <<'EOF'\nfix: x\n\nRefs: "
                 "https://u'>x@claude.ai/code/session_011abc\nEOF", id="h05"),
    pytest.param("git commit --allow-empty -F - <<'EOF'\nfix: x\n\nRefs: "
                 "https://u'<x@claude.ai/code/session_011abc\nEOF", id="h06"),
    pytest.param('git commit --allow-empty -F - <<\'EOF\'\nfix: x\n\nRefs: '
                 'https://u"|x@claude.ai/code/session_011abc\nEOF', id="h07"),
    pytest.param("git commit --allow-empty -F - <<'EOF'\nfix: x\n\nRefs: "
                 "https://u'2>x@claude.ai/code/session_011abc\nEOF", id="h08"),
    pytest.param("git commit --allow-empty -F - <<'EOF'\nfix: x\n\n"
                 + QLINK + "\nEOF", id="h09"),
    pytest.param('git commit --allow-empty -F - <<< "fix: x\n\nRefs: '
                 + QLINK + '"', id="h10"),
    pytest.param('git commit --allow-empty -m "$(cat <<\'EOF\'\nfix: x\n\n'
                 "Refs: " + QLINK + "\nEOF\n)\"", id="h11"),
    pytest.param('printf "fix: x\n\nRefs: ' + QLINK
                 + '\n" | git commit --allow-empty -F -', id="h12"),
    # the controls: each answers as it reads on the mark
    pytest.param("git commit --allow-empty -F - <<'EOF'\nfix: x\n\nRefs: "
                 "https://ux@claude.ai/code/session_011abc\nEOF", id="h13"),
    pytest.param("git commit --allow-empty -m 'fix: x' -m \"Refs: "
                 + QLINK + "\"", id="h14"),
    pytest.param("git commit --allow-empty -F - <<'EOF'\nfix: x\n\nRefs: "
                 "https://u'@claude.ai/code/session_011abc\nEOF", id="h15"),
    pytest.param("git commit --allow-empty -F - <<'EOF'\nfix: x\n\nRefs: "
                 "https://claude.ai/code/session_011abc'|tail\nEOF", id="h16"),
]


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("command", CUT_IN_WORD_ROWS)
def test_the_links_own_word_is_never_split(tmp_path, command, caller):
    """A link whose user part holds a quote mark that an operator follows is
    refused whole, as typed, where git reads the line as the trailer — the
    cut ends no word of its own (``Refs: https://u`` reads no link) — for
    the main session and the implementer alike, in a here-document's body,
    the platform's form, a double-quoted here-string, a double-quoted printf
    format and the bare link, with ``|``, ``;``, a closing parenthesis,
    ``&``, ``>``, ``<``, ``2>`` and a double quote; the controls — no quote
    mark, a plain quoted ``-m`` value, a quote at the user part's end, a
    quote after the link's own beginning — answer as they read on the mark
    (ORCH-976)."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 10, verdict
    assert NEW in verdict, verdict


# --- the cut is read at every quote mark that closes a word (r4-C1-1) ----------

# Where the shell reader hands the format or here-string word with its
# closing quote, the line as typed holds further words (the closing quote of
# the word itself), and the cut that frees the link's own word is a LATER
# one: the user part's quote mark qualifies first, and the cut made there
# leaves `Refs: https://u`. The line is read as typed and as cut at every
# quote mark its conditions close, a session line when any reading reads so
# (ORCH-976, a second case of the class). Each row names what the main
# session and the implementer answer on the mark: a pair of the exit code and
# the code that must stand in the verdict — the implementer's merge row
# answers both the session reading and the family gate, so its cell names
# the two codes (ai_attribution_session and family_not_granted) and the
# assertion holds each of them (r4-C2-2).
FAMILY_BLOCKED = "bash-git/family_not_granted"

EVERY_CUT_ROWS = [
    pytest.param("printf \"fix: x\\n\\nRefs: " + QLINK
                 + "\" | git commit --allow-empty -F -", (10, NEW), (10, NEW),
                 id="q1-printf-double-quoted-format"),
    pytest.param("printf \"fix: x\\n\\n" + QLINK
                 + "\" | git commit --allow-empty -F -", (10, NEW), (10, NEW),
                 id="q1-printf-double-quoted-bare-link"),
    # q2, q3 and q6 type the line ends as escapes, so git reads a one-line
    # message and no trailer in all their cells: they pin the first limit of
    # the wider side (the escape ends a line where the shell makes none),
    # not the refused twin below them, whose line ends are real (r4-C2-2).
    pytest.param("git commit --allow-empty -F - <<< \"fix: x\\n\\nRefs: "
                 + QLINK + "\" && git log -1", (10, NEW), (10, NEW),
                 id="q2-here-string-double-quoted"),
    pytest.param("git commit --allow-empty -F - <<< \"fix: x\\n\\n"
                 + QLINK + "\" && git log -1", (10, NEW), (10, NEW),
                 id="q2-here-string-double-quoted-bare-link"),
    pytest.param("echo \"fix: x\\n\\nRefs: " + QLINK
                 + "\" | git commit --allow-empty -F -", (10, NEW), (10, NEW),
                 id="q3-echo-double-quoted-format"),
    pytest.param("echo \"fix: x\\n\\n" + QLINK
                 + "\" | git commit --allow-empty -F -", (10, NEW), (10, NEW),
                 id="q3-echo-double-quoted-bare-link"),
    pytest.param("git merge --no-ff -m \"$(printf \"merge: x\\n\\nRefs: "
                 + QLINK + "\")\" story/S-1.01", (10, NEW),
                 (10, (NEW, FAMILY_BLOCKED)),
                 id="q4-merge-into-m"),
    pytest.param("git merge --no-ff -m \"$(printf \"merge: x\\n\\n"
                 + QLINK + "\")\" story/S-1.01", (10, NEW),
                 (10, (NEW, FAMILY_BLOCKED)),
                 id="q4-merge-into-m-bare-link"),
    pytest.param("printf \"fix: x\\n\\nRefs: " + QLINK + "\" \\\n  | "
                 "git commit --allow-empty -F -", (10, NEW), (10, NEW),
                 id="q5-continuation-double-quoted"),
    pytest.param("printf \"fix: x\\n\\n" + QLINK + "\" \\\n  | "
                 "git commit --allow-empty -F -", (10, NEW), (10, NEW),
                 id="q5-continuation-double-quoted-bare-link"),
    pytest.param("git commit --allow-empty -F - <<< \"fix: x\\n\\nRefs: "
                 + QLINK + "\" # a note", (10, NEW), (10, NEW),
                 id="q6-comment-double-quoted"),
    pytest.param("git commit --allow-empty -F - <<< \"fix: x\\n\\n"
                 + QLINK + "\" # a note", (10, NEW), (10, NEW),
                 id="q6-comment-double-quoted-bare-link"),
    # the same three spellings with REAL line ends in the double-quoted word,
    # so git reads the message's own lines and the trailer: refused by the
    # cut at the word's closing quote, for both callers, pinned as they stand
    # (fix-session-link-attribution-r4-C2-2)
    pytest.param("git commit --allow-empty -F - <<< \"fix: x\n\nRefs: "
                 + QLINK + "\" && git log -1", (10, NEW), (10, NEW),
                 id="q2-here-string-real-newlines"),
    pytest.param("git commit --allow-empty -F - <<< \"fix: x\n\n"
                 + QLINK + "\" && git log -1", (10, NEW), (10, NEW),
                 id="q2-here-string-real-newlines-bare-link"),
    pytest.param("echo \"fix: x\n\nRefs: " + QLINK
                 + "\" | git commit --allow-empty -F -", (10, NEW), (10, NEW),
                 id="q3-echo-double-quoted-real-newlines"),
    pytest.param("echo \"fix: x\n\n" + QLINK
                 + "\" | git commit --allow-empty -F -", (10, NEW), (10, NEW),
                 id="q3-echo-double-quoted-real-newlines-bare-link"),
    pytest.param("git commit --allow-empty -F - <<< \"fix: x\n\nRefs: "
                 + QLINK + "\" # a note", (10, NEW), (10, NEW),
                 id="q6-comment-double-quoted-real-newlines"),
    pytest.param("git commit --allow-empty -F - <<< \"fix: x\n\n"
                 + QLINK + "\" # a note", (10, NEW), (10, NEW),
                 id="q6-comment-double-quoted-real-newlines-bare-link"),
]


def _quoting_coauthor_twin(command: str) -> str:
    """The spelling's co-author twin, where the quoted link line stands:
    the co-author line where the link stands (ruling 3, ORCH-759)."""
    return (command.replace(f"Refs: {QLINK}", _COMMAND_TWIST)
                   .replace(QLINK, _COMMAND_TWIST))


def _answers(tmp_path, command, caller, expected) -> None:
    code, verdict = _judge(tmp_path, command, agent=caller)
    expected_code, expected_name = expected
    assert code == expected_code, verdict
    names = expected_name if isinstance(expected_name, tuple) \
        else (expected_name,)
    for name in names:
        assert name in verdict, verdict


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("command,main_cell,implementer_cell", EVERY_CUT_ROWS)
def test_the_line_is_read_as_typed_and_as_cut_at_every_word_end(
        tmp_path, command, main_cell, implementer_cell, caller):
    """A link whose user part holds a quote mark that an operator follows is
    refused whole where its word's own closing quote, a later one, closes it
    — the line is read as typed and as cut at every quote mark that ends a
    word, a session line when any reading reads so — a double-quoted printf
    or echo format piped to ``-F -``, a double-quoted here-string, the
    platform's merge form, a line continuation and a comment, with the bare
    link beside ``Refs: <link>``, for the main session and the implementer
    alike (ORCH-976, the second case; the implementer's merge row answers
    ``family_not_granted`` alone)."""
    _answers(tmp_path, command, caller,
             main_cell if caller == "main" else implementer_cell)


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("command,main_cell,implementer_cell", EVERY_CUT_ROWS)
def test_the_coauthor_twin_of_each_every_cut_row_is_refused(
        tmp_path, command, main_cell, implementer_cell, caller):
    """The co-author twin of each spelling is refused as its twin is: parity
    (ruling 3, ORCH-759) — the twin holds no session link, so the session
    reading answers nothing there."""
    twin = _quoting_coauthor_twin(command)
    code, verdict = _judge(tmp_path, twin, agent=caller)
    assert code == 10, verdict
    assert "bash-git/ai_attribution_coauthor" in verdict, verdict
    assert NEW not in verdict, verdict


# --- the operators and ends that close the quoted word (r3-C1-1) ---------------

# each condition of the cut holds a case of its own, so the break of every
# operator turns a test; each is judged beside its co-author twin
OPERATOR_TURN_ROWS = [
    pytest.param("git commit --allow-empty -F - <<< $'fix: x\\n\\nRefs: "
                 + LINK + "'; git log -1",
                 id="semicolon-then-next-command"),
    pytest.param("(git commit --allow-empty -F - <<< $'fix: x\\n\\nRefs: "
                 + LINK + "') && git log -1",
                 id="subshell-close-then-and"),
    pytest.param("git commit --allow-empty -F - <<< $'fix: x\\n\\nRefs: "
                 + LINK + " '",
                 id="blanks-then-the-line-end"),
    pytest.param("git commit --allow-empty -F - <<< $'fix: x\\n\\nRefs: "
                 + LINK + "' || echo failed",
                 id="or-or-echo-failed"),
]

OPERATOR_PASS_ROWS = [
    pytest.param("git commit --allow-empty -F - <<'EOF'\nfix: x\n\nRefs: "
                 + LINK + "' as typed\nEOF",
                 id="heredoc-line-a-word-follows"),
    pytest.param("echo 'fix: x\n\nRefs: " + LINK + "' as typed | "
                 "git commit --allow-empty -F -",
                 id="echo-format-a-word-follows"),
    # the passes that bound the fourth round's two conditions, beside the
    # further word: a backslash that a blank follows escapes that blank, a
    # `#` right behind the quote mark begins no comment, and the `{fd}>`
    # redirection the page names (ORCH-977)
    pytest.param("printf 'fix: x\\n\\nRefs: " + LINK + "' \\ | "
                 "git commit --allow-empty -F -",
                 id="a-backslash-a-blank-follows"),
    pytest.param("echo 'fix: x\\n\\nRefs: " + LINK + "'# word | "
                 "git commit --allow-empty -F -",
                 id="hash-right-behind-the-quote"),
    pytest.param("printf 'fix: x\\n\\nRefs: " + LINK + "' {fd}>/dev/null | "
                 "git commit --allow-empty -F -",
                 id="a-fd-redirection-follows"),
]


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("command", OPERATOR_TURN_ROWS)
def test_the_operators_that_close_the_quoted_word_refuse(
        tmp_path, command, caller):
    """The control operators and ends that close a quoted word of the
    command text each hold a case of their own: a semicolon and a next
    command, the closing parenthesis of a subshell, blanks before the line's
    end, and ``||`` before a fallback command — the link line is refused,
    for the main session and the implementer alike
    (fix-session-link-attribution-r3-C1-1)."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 10, verdict
    assert NEW in verdict, verdict


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("command", OPERATOR_TURN_ROWS)
def test_the_coauthor_twin_of_each_operator_row_is_refused(
        tmp_path, command, caller):
    """The co-author twin of each operator row is refused as its twin is:
    parity (ruling 3, ORCH-759) — no session link is in the twin's text, so
    the session reading answers nothing there."""
    code, verdict = _judge(tmp_path, _coauthor_twin(command), agent=caller)
    assert code == 10, verdict
    assert "bash-git/ai_attribution_coauthor" in verdict, verdict
    assert NEW not in verdict, verdict


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("command", OPERATOR_PASS_ROWS)
def test_the_operator_passes_bound_the_cut(tmp_path, command, caller):
    """The cut's own limit, pinned: a further word follows the closing
    quote of the form's word — in a quoted here-document's line and after an
    echo format — so the line is no link alone and passes; a backslash that
    a blank follows escapes that blank, a ``#`` right behind the quote mark
    begins no comment, and the ``{fd}>`` redirection the page names — for
    the main session and the implementer alike
    (fix-session-link-attribution-r3-C1-1; ORCH-977)."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 0, verdict
    assert NEW not in verdict, verdict


# --- every element of the cut under every blank spelling it admits -------------

# For each element of the cut — the operators, the descriptor digits, the
# line's end, the continuation and the comment — and each blank spelling its
# condition admits (none where allowed, a space, a tab, a space and a tab),
# one refused row: `Refs: <link>` and the bare link, each judged beside its
# co-author twin, so the break of every element under every blank spelling
# turns a test of its own (the class of r3-C1-1 and r3-C2-1, a third time:
# the tab inside the blanks was guarded by no row). Each carrier keeps the
# git commit that reads the message (the write-redirect reads the message
# from a here-string, its output shunted). The line-end and continuation
# carriers put a blank between the link and the closing quote, so the line
# as typed alone reads no session line and each of their rows depends on the
# cut, the line-end rows on the condition's tab among the blanks and the
# continuation rows on the blank before the backslash (r4-C1-2's class,
# closed by the fifth pass: the tenth row of the as-typed kind, given the
# blank rather than said in the comment).
_BLANK_SPELLINGS = (
    ("none", ""),
    ("space", " "),
    ("tab", "\t"),
    ("space-and-tab", " \t"),
)

_ELEMENT_CARRIERS = (
    ("pipe", "printf 'fix: x\n\n{Q}'{B}| git commit --allow-empty -F -"),
    ("ampersand", "git commit --allow-empty -F - <<< 'fix: x\n\n{Q}'{B}"
                  "& wait"),
    ("semicolon", "git commit --allow-empty -F - <<< 'fix: x\n\n{Q}'{B}; "
                  "git log -1"),
    ("subshell", "(git commit --allow-empty -F - <<< 'fix: x\n\n{Q}'{B}) "
                 "&& git log -1"),
    ("write-redirect", "git commit --allow-empty -F - "
                       "<<< 'fix: x\n\n{Q}'{B}>/dev/null && git log -1"),
    ("read-redirect", "printf 'fix: x\n\n{Q}'{B}</dev/null | "
                      "git commit --allow-empty -F -"),
    ("descriptor-digits", "printf 'fix: x\n\n{Q}'{B}2>/dev/null | "
                          "git commit --allow-empty -F -"),
    ("line-end", "git commit --allow-empty -F - <<< 'fix: x\n\n{Q} '{B}"),
    ("continuation", "printf 'fix: x\n\n{Q} '{B}\\\n  | "
                     "git commit --allow-empty -F -"),
    ("comment", "git commit --allow-empty -F - <<< 'fix: x\n\n{Q}'{B}# a note"),
)


def _element_rows():
    """One row for each element under each blank spelling it admits, for
    `Refs: <link>` and for the bare link."""
    rows = []
    for element, carrier in _ELEMENT_CARRIERS:
        blanks = (_BLANK_SPELLINGS if element != "comment"
                  else _BLANK_SPELLINGS[1:])
        for blank_id, blank in blanks:
            for form_id, link_line in (("refs", "Refs: " + LINK),
                                       ("bare", LINK)):
                rows.append(pytest.param(carrier.format(Q=link_line, B=blank),
                                         id=f"{element}-{blank_id}-{form_id}"))
    return rows


ELEMENT_TURN_ROWS = _element_rows()


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("command", ELEMENT_TURN_ROWS)
def test_each_blank_spelling_of_each_word_end_refuses(tmp_path, command,
                                                      caller):
    """Every element of the cut under every blank spelling its condition
    admits holds a refused row of its own — the pipe, the ampersand, the
    semicolon, the closing parenthesis, the two redirections, the descriptor
    digits, the line's end, the line continuation and the comment, each with
    no blank, a space, a tab and a space and a tab where the condition
    admits them — for `Refs: <link>` and the bare link, for the main session
    and the implementer alike (r4-C1-2)."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 10, verdict
    assert NEW in verdict, verdict


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("command", ELEMENT_TURN_ROWS)
def test_the_coauthor_twin_of_each_element_row_is_refused(tmp_path, command,
                                                          caller):
    """The co-author twin of each element row is refused as its twin is:
    parity (ruling 3, ORCH-759) — no session link is in the twin's text, so
    the session reading answers nothing there."""
    code, verdict = _judge(tmp_path, _coauthor_twin(command), agent=caller)
    assert code == 10, verdict
    assert "bash-git/ai_attribution_coauthor" in verdict, verdict
    assert NEW not in verdict, verdict


ELEMENT_PASS_ROWS = [
    pytest.param("git commit --allow-empty -F - <<< 'fix: x\n\nRefs: "
                 + LINK + "'# a note", id="hash-none-blank"),
]


@pytest.mark.parametrize("caller", CALLERS)
@pytest.mark.parametrize("command", ELEMENT_PASS_ROWS)
def test_a_hash_with_no_blank_before_it_ends_nothing(tmp_path, command,
                                                     caller):
    """A ``#`` right behind the quote mark begins no comment to the shell —
    the word goes on — so the line passes as typed, for the main session and
    the implementer alike (r4-C1-2: the blank the comment condition asks)."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 0, verdict
    assert NEW not in verdict, verdict


# --- the reading of a long line is linear (ORCH-1115, the fifth pass) ----------

# The fourth round's reading built every cut of a line before it read one
# and copied the rest of the line at every quote mark, so the work grew with
# the square of a line's quote marks: through the real launcher a commit
# whose message is one line of 200,000 characters with no session link was
# refused by the rule's 4 s deadline, and longer lines ended the hook's
# runner, where the unit's base answers in under a second. The reading is
# linear now, and every answer of the last mark stays (the differential of
# the fifth pass read 0 of 31,523,282 texts otherwise).

_PLUGIN_PY = str(Path(__file__).resolve().parents[2] / "plugins"
                 / "vsdd-factory" / "py")

_TIMING_CHILD = """
import resource, sys, time
bound_taken = True
try:
    resource.setrlimit(resource.RLIMIT_AS, (4 << 30, 4 << 30))
except (ValueError, OSError):
    # macOS refuses the raising of RLIMIT_AS (ORCH-1717): the child goes on
    # under the parent's time bound alone
    bound_taken = False
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import vsdd.rules.bash_git as bg
with open(sys.argv[4], encoding="utf-8") as handle:
    text = handle.read()
best = None
answer = None
for _ in range(3):
    start = time.perf_counter()
    answer = bg._session_line(text, "command")
    spent = time.perf_counter() - start
    best = spent if best is None or spent < best else best
# the child's own peak, in KiB (VmHWM of the status file where it exists,
# else the child's own ru_maxrss, divided on macOS where the figure is
# bytes): where the limit was refused this is the figure the parent holds
# against the same 4 GiB
peak = 0
try:
    lines = open("/proc/self/status").readlines()
except FileNotFoundError:
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if sys.platform == 'darwin': peak //= 1024
else:
    for line in lines:
        if line.startswith('VmHWM'): peak = int(line.split()[1])
if not bound_taken and peak <= 0:
    sys.exit('no bound taken and no peak read: the child cannot be held')
print("%.4f" % best, peak, "a line" if answer is not None else "none")
"""

# the seven shapes of the fourth report's cost table, as its time_child.py
# holds them (the sizes are played in rising order and the child carries the
# bound of memory, so a shape stops at its first size over the bound), and
# an eighth of the fifth pass's second round: a head word whose quote marks
# no condition closes and a further word behind them — the shape that the
# copy of the rest of the line at every quote mark alone makes quadratic,
# which is what the row ORCH-1115-the-copy-of-the-rest-back of the unit's
# table of breaks puts back (ORCH-1115)
_LONG_LINE_SHAPES = (
    ("plain-body-then-the-line",
     lambda n: "fix: x\n\n" + "lorem ipsum dolor sit amet\n" * (n // 27)
               + "\nRefs: " + LINK),
    ("one-line-every-quote-before-a-pipe", lambda n: "'|" * (n // 2)),
    ("one-line-no-quote-qualifies", lambda n: "'a" * (n // 2)),
    ("one-link-word-of-quotes-and-pipes",
     lambda n: "Refs: https://u" + "'|" * (n // 2)
               + "x@claude.ai/code/session_011abc"),
    ("many-lines-a-quote-and-a-pipe-each", lambda n: "x'|\n" * (n // 4)),
    ("one-line-quotes-then-a-closing-quote-and-a-pipe",
     lambda n: "Refs: " + LINK + "'|" * (n // 2) + "' | git commit -F -"),
    ("one-line-of-apostrophes", lambda n: "don't " * (n // 6)),
    ("one-link-word-whose-quotes-no-condition-closes-then-a-word",
     lambda n: "Refs: " + LINK + "'a" * (n // 2) + " more"),
)


# the timing child's answer is held against the same 4 GiB its bound asks
# for (ORCH-1717): beside the address-space limit where the platform took
# the setting, in its place where the platform refused it (macOS)
_LINK_CHILD_BOUND_BYTES = 4 << 30


def _the_childs_peak_holds(peak_kib: int, name, size) -> None:
    assert 0 < peak_kib * 1024 <= _LINK_CHILD_BOUND_BYTES, (name, size, peak_kib)


def _reading_seconds(tmp_path, name, make_text, size):
    """The best of three runs of the reading over one shape's text at one
    size, in a child of the test's own interpreter under a bound of memory
    (4 GiB of address space, where the platform takes it) and time; the
    child answers its own peak and the parent holds it against the same
    4 GiB (ORCH-1717)."""
    text = make_text(size)
    path = tmp_path / ("line-%s-%d.txt" % (name, size))
    path.write_text(text, encoding="utf-8")
    child_env = dict(os.environ)
    child_env["PYTHONPATH"] = _PLUGIN_PY
    child_env["PYTHONDONTWRITEBYTECODE"] = "1"
    child = subprocess.run(
        [sys.executable, "-B", "-c", _TIMING_CHILD, _PLUGIN_PY, name,
         str(size), str(path)],
        capture_output=True, text=True, timeout=60, check=False, env=child_env,
    )
    assert child.returncode == 0, (
        name, size, "the bound ended the child:", child.args[1:5],
        child.stderr[-400:])
    figures = child.stdout.split()
    _the_childs_peak_holds(int(figures[1]), name, size)
    return float(figures[0])


@pytest.mark.parametrize("name,make_text",
                         [pytest.param(name, make_text, id=name)
                          for name, make_text in _LONG_LINE_SHAPES])
def test_the_reading_of_a_long_line_is_linear(tmp_path, name, make_text):
    """The reading of ::_session_line costs linear in the line's length: the
    eight shapes of the fourth report's cost table and of the fifth pass's
    second round at 20,000, 100,000 and 400,000 characters, each in a child
    under a bound of memory and time, the best of three runs, every shape
    under half a second at every size and t(400,000) under six times
    t(100,000), read as at least 0.02 s (ORCH-1115, the rulings (U2) and
    (U3) of the fifth pass)."""
    seconds = {}
    for size in (20000, 100000, 400000):
        spent = _reading_seconds(tmp_path, name, make_text, size)
        assert spent < 0.5, (name, size, spent)
        seconds[size] = spent
    assert seconds[400000] < 6 * max(seconds[100000], 0.02), (name, seconds)


_LONG_MESSAGE_TEXTS = (
    ("calls-line", lambda: 'print("a") ' * (400000 // 11)),
    ("html-line", lambda: '<a href="x">y</a>' * (400000 // 17)),
    ("apostrophes-line", lambda: "don't " * (400000 // 6)),
)


@pytest.mark.parametrize("name,make_text",
                         [pytest.param(name, make_text, id=name)
                          for name, make_text in _LONG_MESSAGE_TEXTS])
def test_a_message_of_one_long_line_passes_the_hook(tmp_path, name,
                                                    make_text):
    """One message of one line of 400,000 characters with no session line —
    a call with a double-quoted argument and a blank, an HTML link, a word
    with an apostrophe, each repeated — passes the hook with no code through
    the module's own hook helper: the reading is linear, so the rule's 4 s
    deadline refuses nothing (ORCH-1115, (U3) of the fifth pass)."""
    command = ("git commit --allow-empty -F - <<'EOF'\nfix: x\n\n"
               + make_text() + "\nEOF")
    code, verdict = _judge(tmp_path, command)
    assert code == 0, verdict
    assert NEW not in verdict, verdict


# --- the reading and its oracle: a differential over a grid (r5-C1-1) ---------

# the grid's symbols: the blank and the tab, the white spaces the product's
# own split reads beside them (a carriage return, a vertical tab, a form
# feed, a no-break space), both quote marks, the control and redirection
# characters, the comment, the escape of a line's end, a word, the link, and
# a link that ends at the pattern's end
_GRID_SYMBOLS = (
    " ", "\t", "\r", "\x0b", "\x0c", "\xa0", "'", '"', "|", ")", ">", "2",
    "#", "\\", "x", LINK, "https://claude.ai/code/session_Z",
)
_GRID_HEADS = ("", "Refs: ", "Refs:\t", " Refs :", "x-y:\r",
               "Refs: " + LINK + "'", LINK + "'")
_GRID_KINDS = ("command", "plain", "escapes")


def _grid_texts():
    """Every text of up to four symbols of the grid behind each head."""
    for head in _GRID_HEADS:
        for length in range(5):
            for combination in itertools.product(_GRID_SYMBOLS,
                                                 repeat=length):
                yield head + "".join(combination)


def _oracle_session_line(text: str, kind: str):
    """The oracle the page's sentence writes — the fourth round's quadratic
    reading: the line as typed, else the line cut at any quote mark that
    ends its quoted word, the four conditions asked on the rest of the
    line, each reading asked by the key, token and bare forms, the first
    that reads so answering."""
    for line in (_bash_git._escape_lines(text) if kind != "plain"
                 else text.split("\n")):
        if _bash_git._SESSION_KEY_LINE.match(line):
            return line.strip()
        token_line = _bash_git._TOKEN_LINE.match(line)
        if token_line and _bash_git._session_link_alone(token_line.group(1)):
            return line.strip()
        if _bash_git._session_link_alone(line):
            return line.strip()
        if kind != "command":
            continue
        for at, mark in enumerate(line):
            if mark not in "'\"":
                continue
            rest = line[at + 1:]
            if (rest.strip(" \t") == ""
                    or _bash_git._WORD_END_OPERATOR.match(rest)
                    or re.fullmatch(r"[ \t]*\\", rest)
                    or re.match(r"[ \t]+#", rest)):
                reading = line[:at]
                cut_token = _bash_git._TOKEN_LINE.match(reading)
                if (cut_token and _bash_git._session_link_alone(
                        cut_token.group(1))):
                    return reading.strip()
                if _bash_git._session_link_alone(reading):
                    return reading.strip()
    return None


def test_the_reading_answers_as_the_oracle_answers():
    """The session reading answers as its oracle answers — the verdict and,
    where a line is answered, the line answered — over every text of up to
    four symbols of the white spaces, both quote marks, the operators, the
    comment, the escape, a word and the two links, behind seven heads, for
    the command, plain and escapes kinds: a condition of the cut that the
    grid turns when broken is closed (the finding
    fix-session-link-attribution-r5-C1-1; the heads that end in the link
    and a quote mark, the finding fix-session-link-attribution-r5-C2-1)."""
    for text in _grid_texts():
        for kind in _GRID_KINDS:
            answered = _bash_git._session_line(text, kind)
            expected = _oracle_session_line(text, kind)
            assert answered == expected, (text, kind, answered, expected)


# --- the comment condition through the real hook (r5-C2-1) --------------------

# the rider's world (fix-session-link-attribution-r5-C2-1): the message's
# last line is the link behind "Refs: ", ended by the quote mark that the
# word "x" follows, and a blank and a "#" follow behind that word — the
# shell reads the two quoted pieces as one word of the printf format, so
# the judged command is one git commit that reads its message from the pipe
_RIDERS_WORLD = ("printf 'fix: x\\n\\nRefs: " + LINK
                 + "'\"x # more\" | git commit -F -")


@pytest.mark.parametrize("caller", CALLERS)
def test_the_comment_is_asked_at_the_quotes_own_place_through_the_hook(
        tmp_path, caller):
    """Through the real hook, for the main session and the implementer
    alike: a commit message whose last line holds the link behind
    ``Refs: `` and ends at the quote mark that a further word follows while
    a blank and a ``#`` follow behind it, is no session line — the comment
    condition of ::_quoted_word_end is asked at the quote's own place, so
    the line is not cut and the commit answers no session code; read with
    the comment searched anywhere behind the quote mark (the break row
    ``r5-comment-searched``) the line is cut at the quote and refused, so
    this test turns under that break (the finding
    fix-session-link-attribution-r5-C2-1, measured on the mark: code 0
    with no session code unbroken, code 10 with
    ``bash-git/ai_attribution_session`` under the break)."""
    code, verdict = _judge(tmp_path, _RIDERS_WORLD, agent=caller)
    assert code == 0, verdict
    assert NEW not in verdict, verdict


# --- every row of the table of breaks leaves the rule running (r4-C2-1) --------

_CRASH_PROBES = (
    "Refs: " + LINK,
    "Refs: " + LINK + "' | x",
    "Refs: " + LINK + "' \\",
    "Refs: " + LINK + "' # n",
    LINK + "'",
    "Refs: " + LINK + "'\t",
    "fix: x",
)

_BREAKS_TABLE = Path(__file__).resolve().parent / (
    "fix_session_link_attribution_breaks.json")


def _broken_modules():
    """One case a row: the row applied in memory to bash_git.py's source,
    compiled and executed into a fresh module namespace."""
    source_path = Path(_bash_git.__file__).resolve()
    source = source_path.read_text(encoding="utf-8")
    for row in json.loads(_BREAKS_TABLE.read_text(encoding="utf-8")):
        if not row["file"].endswith("rules/bash_git.py"):
            continue
        yield row, source, source_path


@pytest.mark.parametrize("row_id", [row["id"] for row, _, _
                                    in _broken_modules()])
def test_a_break_row_leaves_the_rule_answering(row_id):
    """Every row of the unit's table of breaks, applied in memory, leaves a
    module that compiles and answers: the broken session reading is asked
    over the quoted texts of both kinds and nothing raises — a row that
    holds because the rule crashes proves nothing
    (fix-session-link-attribution-r4-C2-1)."""
    rows = {row["id"]: (row, source, source_path)
            for row, source, source_path in _broken_modules()}
    row, source, source_path = rows[row_id]
    assert source.count(row["old"]) == 1, row["id"]
    broken = source.replace(row["old"], row["new"])
    module = types.ModuleType("vsdd.rules.bash_git_broken")
    module.__package__ = "vsdd.rules"
    module.__file__ = str(source_path)
    exec(compile(broken, str(source_path), "exec"), module.__dict__)
    for probe in _CRASH_PROBES:
        module._session_line(probe, "command")
        module._session_trailer(probe)

