"""A commit's ``--trailer`` read as git reads it (ORCH-542, the round
fix-commit-trailer-spellings).

The attribution check matched the typed text ``co-authored-by:`` alone, so a
commit whose ``--trailer`` carries the AI co-author line in git's other
spellings — ``key=value``, a spaced ``:``, an alias of the configuration, a
prefix of a configured key — passed where the colon form was refused. Every
``--trailer`` value of a commit, merge or tag is split as git splits it (at
its first ``:`` or ``=``, the blanks around the separator dropped, the key's
case folded); a key of the patterns answers as the colon form answers, a key
the check cannot resolve has its value read as the colon form reads a
``Co-authored-by:`` value — no more and no less (ORCH-641) — and a value
with no key is searched whole, fail closed. Nothing is executed here: the
commands are judged through the real hook runner with the whole registry, in
a story project the builders of the tests make.
"""

from __future__ import annotations

import pytest

from tests.hooks import rule_projects
from tests.hooks.runner_helpers import run_hook
from tests.hooks.test_runner import base_env

AI = "Claude <claude@example.com>"
PERSON = "Jane Doe <jane@example.com>"

_ADVISE_CONFIG = "\n[hooks.rules.bash-git]\nattribution = 'advise'\n"
_OFF_CONFIG = "\n[hooks.rules.bash-git]\nattribution = 'off'\n"


def _judge(tmp_path, command: str, config: str = "", agent: str = "main",
           where: str = "worktree"):
    """The command through the real hook with the whole registry, judged at
    the named place and by the named caller; ``(code, verdict text)``."""
    project = rule_projects.story_project(tmp_path)
    if config:
        path = project.root / ".factory" / "factory.toml"
        path.write_text(path.read_text(encoding="utf-8") + config, encoding="utf-8")
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "session_id": "sess-fix-commit-trailer-spellings",
        "agent_type": agent,
        "cwd": str(project.worktree if where == "worktree" else project.root),
        "tool_input": {"command": command},
    }
    code, out, err = run_hook(payload, "gate", env=base_env(project.root))
    # a block lands on the runner's stderr, an advice on its stdout
    return code, err + out


# --- the resolved keys: git's other spellings answer as the colon form ------

@pytest.mark.parametrize("caller", ["main", "vsdd-factory:implementer"])
@pytest.mark.parametrize("command", [
    pytest.param(f'git commit --allow-empty -m x --trailer '
                 f'"Co-authored-by: {AI}"', id="colon-control"),
    pytest.param(f'git commit --allow-empty -m x --trailer '
                 f'"Co-authored-by={AI}"', id="equals"),
    pytest.param(f'git commit --allow-empty -m x '
                 f'--trailer="Co-authored-by={AI}"', id="equals-attached"),
    pytest.param(f'git commit --allow-empty -m x --trailer '
                 f'"Co-authored-by : {AI}"', id="spaced-colon"),
    pytest.param(f'git commit --allow-empty -m x --trailer '
                 f'"Co-authored-by = {AI}"', id="spaced-equals"),
    pytest.param(f'git commit --allow-empty -m x --trailer '
                 f'"CO-AUTHORED-BY={AI}"', id="upper-case"),
])
def test_a_resolved_key_in_gits_other_spellings_is_refused(
        tmp_path, command, caller):
    """The token ``co-authored-by`` in any of git's spellings — ``=``,
    attached, a spaced separator, any case — answers as the colon form
    answers, with the co-author code (ORCH-542)."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 10, verdict
    assert "ai_attribution_coauthor" in verdict, verdict


@pytest.mark.parametrize("caller", ["main", "vsdd-factory:implementer"])
@pytest.mark.parametrize("command", [
    pytest.param(f'git commit --allow-empty -m x --trailer '
                 f'"co: {AI}"', id="alias-colon"),
    pytest.param(f'git commit --allow-empty -m x --trailer '
                 f'"co={AI}"', id="alias-equals"),
    pytest.param(f'git commit --allow-empty -m x --trailer '
                 f'"Co-authored: {AI}"', id="prefix-token"),
    pytest.param(f'git commit --allow-empty -m x --trailer '
                 f'"Reviewed-by: {AI}"', id="any-token-names-the-ai"),
    pytest.param(f'git commit --allow-empty -m x --trailer '
                 f'"Assisted-by: {AI}"', id="assisted-by"),
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Reviewed-by: Claude Shannon <cs@example.com>"',
                 id="reviewed-shannon"),
])
def test_an_unresolved_token_is_judged_by_its_value(tmp_path, command, caller):
    """A token the check cannot resolve — an alias of the configuration, a
    prefix of a configured key, or any other key — has its value read as the
    colon form reads a ``Co-authored-by:`` value: a value that begins with an
    AI's name under any token is refused with the round's own code, for the
    main session and for the implementer alike (ORCH-542; the orchestrating
    session's ruling holds ``Reviewed-by:`` too; ORCH-641). The
    ``reviewed-shannon`` row is the second confirmer's line (the finding
    fix-commit-trailer-spellings-C2-3): the value begins with the name, as a
    person's name may, and is refused as the colon form refuses the same
    value under ``Co-authored-by:``."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 10, verdict
    assert "ai_attribution_trailer" in verdict, verdict


@pytest.mark.parametrize("command", [
    pytest.param(f'git commit --allow-empty -m x --trailer '
                 f'"co: {PERSON}"', id="alias-person"),
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Reviewed-by: a"', id="reviewed-person"),
])
def test_an_unresolved_token_that_names_a_person_passes(tmp_path, command):
    """A value that names a person passes, whatever the token is (ORCH-542):
    the check cannot resolve the key, and the value holds no AI."""
    code, verdict = _judge(tmp_path, command)
    assert code == 0, verdict


@pytest.mark.parametrize("command", [
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Generated-with=Claude Code"', id="generated-with"),
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Generated-by=claude"', id="generated-by"),
])
def test_the_generated_keys_answer_as_their_phrases_do(tmp_path, command):
    """The ``generated-with`` and ``generated-by`` keys of the patterns,
    written in git's ``=`` spelling, answer as the phrases answer in a
    message — with the generated code (ORCH-542)."""
    code, verdict = _judge(tmp_path, command)
    assert code == 10, verdict
    assert "ai_attribution_generated" in verdict, verdict


# --- a merge's and a tag's trailer, as a commit's ----------------------------

def test_a_merges_trailer_is_read_as_a_commits(tmp_path):
    """The merge is one of the verbs whose trailers the check reads: its
    ``=`` spelling is refused as a commit's is (ORCH-542)."""
    code, verdict = _judge(
        tmp_path, 'git merge --no-ff story/S-9.01 -m x --trailer '
                  f'"Co-authored-by={AI}"')
    assert code == 10, verdict
    assert "ai_attribution_coauthor" in verdict, verdict


def test_a_tags_trailer_is_read_as_a_commits(tmp_path):
    """The tag is one of the verbs whose trailers the check reads (ORCH-542);
    whether the installed git takes the option is git's own answer, and the
    check judges the call as it is typed."""
    code, verdict = _judge(
        tmp_path, 'git tag -a v9 -m x --trailer ' f'"Co-authored-by={AI}"')
    assert code == 10, verdict
    assert "ai_attribution_coauthor" in verdict, verdict


def test_a_clean_trailer_beside_the_ai_one(tmp_path):
    """A clean trailer and then the AI one in the ``=`` spelling: the AI one
    is refused (ORCH-542), the clean one says nothing."""
    code, verdict = _judge(
        tmp_path, 'git commit --allow-empty -m x --trailer "Reviewed-by: a" '
                  f'--trailer "Co-authored-by={AI}"')
    assert code == 10, verdict
    assert "ai_attribution_coauthor" in verdict, verdict


# --- the rows that are right today stay right --------------------------------

def test_a_persons_key_equals_value_trailer_passes(tmp_path):
    """A person's ``key=value`` co-author passes (ORCH-542): the value names
    no AI."""
    code, verdict = _judge(
        tmp_path, f'git commit --allow-empty -m x --trailer '
                  f'"Co-authored-by={PERSON}"')
    assert code == 0, verdict


def test_prose_minus_m_is_no_trailer(tmp_path):
    """Prose of ``-m`` that holds ``=`` is no trailer and is read as the
    message text is — a text without the colon form passes (ORCH-542)."""
    code, verdict = _judge(
        tmp_path, 'git commit --allow-empty -m "set x=claude in the sample; '
                  'see co-authored-by=notes"')
    assert code == 0, verdict


def test_the_held_address_stays_caught_by_its_own_code(tmp_path):
    """An address of the held two is caught by the phrase's own code, as it
    was before the round (ORCH-542)."""
    code, verdict = _judge(
        tmp_path, 'git commit --allow-empty -m x --trailer '
                  '"Co-authored-by=Someone <noreply@anthropic.com>"')
    assert code == 10, verdict
    assert "ai_attribution_email" in verdict, verdict


def test_an_unread_trailer_value_advises_as_the_message_does(tmp_path):
    """An unread value answers as the unread message does today: the advice
    at every strength, never more loosely (ORCH-542)."""
    code, verdict = _judge(tmp_path, 'git commit --allow-empty -m x '
                                     '--trailer "$T"')
    assert code == 0, verdict
    assert "message_unread" in verdict, verdict


# --- the strengths ------------------------------------------------------------

def test_at_advise_the_new_refusal_advices(tmp_path):
    """At ``attribution = advise`` the unresolved token's refusal is an
    advice: the call passes (ORCH-542)."""
    code, verdict = _judge(
        tmp_path, f'git commit --allow-empty -m x --trailer "co: {AI}"',
        config=_ADVISE_CONFIG)
    assert code == 0, verdict
    assert "ai_attribution_trailer" in verdict, verdict


def test_at_advise_the_colon_equals_still_advices(tmp_path):
    """At ``advise`` the resolved key's refusal is the advice of the pattern
    it answers (ORCH-542)."""
    code, verdict = _judge(
        tmp_path, f'git commit --allow-empty -m x --trailer '
                  f'"Co-authored-by={AI}"', config=_ADVISE_CONFIG)
    assert code == 0, verdict
    assert "ai_attribution_coauthor" in verdict, verdict


def test_at_off_nothing_of_a_trailer_answers(tmp_path):
    """At ``attribution = off`` the attribution check reads nothing of the
    call, a trailer's spellings included (ORCH-542)."""
    code, verdict = _judge(
        tmp_path, f'git commit --allow-empty -m x --trailer '
                  f'"Co-authored-by={AI}"', config=_OFF_CONFIG)
    assert code == 0, verdict
    assert "ai_attribution_" not in verdict, verdict


# --- a value with no key is judged whole (C1-1) -------------------------------

EMPTY_TOKEN_ROWS = [
    pytest.param('git -c trailer.separators=:# commit --allow-empty -m x '
                 f'--trailer "Co-authored-by#{AI}"',
                 id="configured-separator"),
    pytest.param(f'git commit --allow-empty -m x --trailer "{AI}"',
                 id="value-alone"),
    pytest.param(f'git commit --allow-empty -m x --trailer "  : {AI}"',
                 id="blank-key"),
]


@pytest.mark.parametrize("caller", ["main", "vsdd-factory:implementer"])
@pytest.mark.parametrize("command", EMPTY_TOKEN_ROWS)
def test_a_value_with_no_key_is_judged_whole(tmp_path, command, caller):
    """A ``--trailer`` value with no key before its first ``:`` or ``=`` —
    only blanks before the separator, or no separator at all — is judged by
    its whole value, fail closed: git writes a trailer for each of these
    rows, and the separator may come from configuration the check does not
    read (the finding fix-commit-trailer-spellings-C1-1). The whole value is
    searched as the display part is: an AI's name held at its start, after a
    blank, or after a character that is no letter, digit or hyphen — a
    hyphen joining a person's name, and nothing searched inside an
    address."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 10, verdict
    assert "ai_attribution_trailer" in verdict, verdict


def test_a_keyless_value_without_an_ai_passes(tmp_path):
    """``--trailer "Reviewed-by"`` — no separator, a token alone, no AI in
    it — still passes (the finding fix-commit-trailer-spellings-C1-1)."""
    code, verdict = _judge(
        tmp_path, 'git commit --allow-empty -m x --trailer "Reviewed-by"')
    assert code == 0, verdict


# --- a person's value under an unresolved token (C1-2) ------------------------

PERSON_ROWS = [
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Reviewed-by: Jane Doe <jane@anthropic.com>"',
                 id="persons-anthropic-address"),
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Signed-off-by: Jean-Claude Duval <jc@example.com>"',
                 id="hyphenated-person"),
]


@pytest.mark.parametrize("caller", ["main", "vsdd-factory:implementer"])
@pytest.mark.parametrize("command", PERSON_ROWS)
def test_a_persons_value_under_an_unresolved_token_passes(
        tmp_path, command, caller):
    """A value that names a person passes under a token the check cannot
    resolve: the value is read as the colon form reads a ``Co-authored-by:``
    value, and it names an AI only when it begins with a name of the
    patterns, ending before a character that is no letter or digit — a
    person's name begins the value here, and no name is searched inside the
    address (the findings fix-commit-trailer-spellings-C1-2 and ORCH-641)."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 0, verdict


@pytest.mark.parametrize("caller", ["main", "vsdd-factory:implementer"])
@pytest.mark.parametrize("command", [
    pytest.param(f'git commit --allow-empty -m x --trailer "co: {AI}"',
                 id="alias-display-start"),
    pytest.param(f'git commit --allow-empty -m x --trailer '
                 f'"Reviewed-by: {AI}"', id="any-token-display-start"),
])
def test_an_ai_named_in_the_display_part_stays_refused(tmp_path, command, caller):
    """The AI rows of the display part's reading stay refused under an
    unresolved token: the value read as the colon form reads it begins with
    an AI's name, for the main session and for the implementer alike (the
    finding fix-commit-trailer-spellings-C1-2, as levelled by ORCH-641)."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 10, verdict
    assert "ai_attribution_trailer" in verdict, verdict


# --- the value under an unresolved key reads as the colon form's (ORCH-641) ---

UNRESOLVED_PASS_ROWS = [
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Refs: https://docs.anthropic.com/en/api"',
                 id="refs-anthropic-url"),
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Fixes: #12 (Gemini parser)"', id="fixes-gemini-prose"),
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"See-also: the OpenAI paper on tokenizers"',
                 id="see-also-openai-paper"),
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Link: https://claude.ai/share/abc"', id="link-claude-ai"),
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Claude-Session: https://claude.ai/code/session_x"',
                 id="session-link"),
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Reviewed-by: Jean Claude <jc@example.com>"',
                 id="reviewed-jean-claude"),
    pytest.param('git -c trailer.co.key=Co-authored-by commit --allow-empty '
                 '-m x --trailer "co: Jean Claude <jc@example.com>"',
                 id="alias-jean-claude"),
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Reviewed-by: the Claude model <x@example.com>"',
                 id="display-word"),
]


@pytest.mark.parametrize("caller", ["main", "vsdd-factory:implementer"])
@pytest.mark.parametrize("command", UNRESOLVED_PASS_ROWS)
def test_a_reference_or_person_value_under_an_unresolved_token_passes(
        tmp_path, command, caller):
    """A reference, a person or an honest alias under a token the check
    cannot resolve passes when the colon form passes the same value under
    ``Co-authored-by:``: the value is read as the colon form reads a
    co-author's value, no more and no less — git writes the very
    ``Co-authored-by:`` line for the alias, and no name is searched inside a
    URL, a host or a prose (the finding ORCH-641). The ``display-word`` row
    is the first round's [display-word] case, brought level: it passes here
    as ``Co-authored-by: the Claude model <x@example.com>`` passes. The
    ``session-link`` row is the second confirmer's line: the same link as
    ``-m`` text passes on every tree, and no standing ruling names a session
    link AI attribution."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 0, verdict


RULE_TABLE_VALUES = (
    "Claude <claude@example.com>",
    "Claude",
    "the Claude model <x@example.com>",
    "Jean Claude <jc@example.com>",
    "Jane Doe <jane@example.com>",
    "https://docs.anthropic.com/en/api",
    "#12 (Gemini parser)",
    "the OpenAI paper on tokenizers",
    "https://claude.ai/share/abc",
    "Someone <noreply@anthropic.com>",
    "Claudette Colbert <cc@example.com>",
    "Jean-Claude Dupont <jc@example.com>",
)


@pytest.mark.parametrize("value", RULE_TABLE_VALUES)
def test_the_unresolved_token_answers_as_the_colon_form_answers(
        tmp_path, value):
    """THE RULE ITSELF, as a table (ORCH-641): for every value the rule's
    answer for ``--trailer "Reviewed-by: <value>"`` carries
    ``ai_attribution_trailer`` exactly when its answer for
    ``--trailer "Co-authored-by: <value>"`` carries
    ``ai_attribution_coauthor``."""
    _, trailer = _judge(
        tmp_path, f'git commit --allow-empty -m x --trailer '
                  f'"Reviewed-by: {value}"')
    _, colon = _judge(
        tmp_path, f'git commit --allow-empty -m x --trailer '
                  f'"Co-authored-by: {value}"')
    assert ("ai_attribution_trailer" in trailer) == \
        ("ai_attribution_coauthor" in colon), (value, trailer, colon)


def test_an_alias_values_held_address_keeps_the_email_code(tmp_path):
    """A held address in an unresolved token's value keeps its own code
    through the whole-text reading, and the row stays refused
    (fix-commit-trailer-spellings-C2-1): the tail begins with no AI's name,
    so the trailer code is not answered twice for it."""
    code, verdict = _judge(
        tmp_path, 'git commit --allow-empty -m x --trailer '
                  '"co: Someone noreply@openai.com"')
    assert code == 10, verdict
    assert "ai_attribution_email" in verdict, verdict


def test_a_keyless_hyphenated_person_passes(tmp_path):
    """``--trailer "Jean-Claude Dupont <jc@example.com>"`` — no separator at
    all — passes: the word search of a keyless value holds a name only at a
    word's start, and the hyphen joins a person's name
    (fix-commit-trailer-spellings-C2-2)."""
    code, verdict = _judge(
        tmp_path, 'git commit --allow-empty -m x --trailer '
                  '"Jean-Claude Dupont <jc@example.com>"')
    assert code == 0, verdict
