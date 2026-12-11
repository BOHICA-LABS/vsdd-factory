"""A commit's ``--trailer`` read as git reads it (ORCH-542, the round
fix-commit-trailer-spellings).

The attribution check matched the typed text ``co-authored-by:`` alone, so a
commit whose ``--trailer`` carries the AI co-author line in git's other
spellings — ``key=value``, a spaced ``:``, an alias of the configuration, a
prefix of a configured key — passed where the colon form was refused. Every
``--trailer`` value of a commit, merge or tag is read as git reads it: the
default reading splits at its first ``:`` or ``=`` (the blanks around the
separator dropped, the key's case folded), and the readings beside it — a
value keyed under the blind split but keyless under git's key-run split,
read by its beginning, and the separator set the call itself carries
(``-c trailer.separators=<set>``) — refuse what the default passes, fail
closed. A key of the patterns answers as the colon form answers, a key the
check cannot resolve has its value read as the colon form reads a
``Co-authored-by:`` value — no more and no less (ORCH-641) — and a value
with no key is searched whole, fail closed. Nothing is executed here: the
commands are judged through the real hook runner with the whole registry, in
a story project the builders of the tests make.
"""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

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


def _blocks(verdict: str) -> list[str]:
    """The rule and code of every block a verdict text holds, in its order."""
    return re.findall(
        r"^vsdd-factory blocked this Bash call\. \[(\S+) \S+\]$", verdict, re.M)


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


# --- the separator set the call itself carries (C1-1, the close-out) ---------

CALL_SET_ROWS = [
    pytest.param('git -c trailer.separators=:9 commit --allow-empty -m x '
                 '--trailer "Co-authored-by9Claude: pairing day 2"',
                 id="calls-set-colon-value"),
    pytest.param('git -c trailer.separators=:9 commit --allow-empty -m x '
                 '--trailer "Co-authored-by9Claude=1"',
                 id="calls-set-equals-value"),
    pytest.param('git -c trailer.separators=:9 commit --allow-empty -m x '
                 '--trailer "Co-authored-by9Claude : pairing"',
                 id="calls-set-spaced-value"),
    pytest.param('git -c trailer.separators=:9 commit --allow-empty -m x '
                 '--trailer "Co-authored-by9Claude <claude@example.com>"',
                 id="digit-separator"),
]


@pytest.mark.parametrize("caller", ["main", "vsdd-factory:implementer"])
@pytest.mark.parametrize("command", CALL_SET_ROWS)
def test_the_calls_separator_set_resolves_the_key(tmp_path, command, caller):
    """A separator set the call itself carries (``-c
    trailer.separators=<set>``) is read beside the default: where the
    default's blind split passes the value — an unresolved token, or a name
    that is no word's start — the value is split as git splits it under the
    set the call carries (``=`` plus the set, git's command-line set), and
    the co-author line there is refused with the literal key's own code (the
    rider of fix-commit-trailer-spellings-C1-1). A set stored in the
    configuration stays unread — the page's named limit."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 10, verdict
    assert "ai_attribution_coauthor" in verdict, verdict


def test_the_calls_separator_set_reads_a_clean_value(tmp_path):
    """The set the call carries reads a clean value without a refusal: under
    ``trailer.separators=:9`` the token ``Reviewed-by9`` reads
    ``Reviewed-by``, and the person's value under it passes, as the colon
    form passes the same value."""
    code, verdict = _judge(
        tmp_path, 'git -c trailer.separators=:9 commit --allow-empty -m x '
                  '--trailer "Reviewed-by9Jane Doe <jane@example.com>"')
    assert code == 0, verdict


WHOLE_RUN_ROWS = [
    pytest.param(f'git commit --allow-empty -m x --trailer '
                 f'"{AI} (pairing: day 2)"', id="whole-value-later-colon"),
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Claude Code (model=opus)"', id="no-key-behind-the-run"),
    pytest.param("git commit --allow-empty -m x --trailer "
                 "$'Claude <claude@example.com> (pairing: day 2)'",
                 id="ansi-c-twin-of-the-whole-value"),
    pytest.param("git commit --allow-empty -m x --trailer "
                 "$'Claude Code (model=opus)'",
                 id="ansi-c-twin-of-no-key-behind-the-run"),
]


@pytest.mark.parametrize("caller", ["main", "vsdd-factory:implementer"])
@pytest.mark.parametrize("command", WHOLE_RUN_ROWS)
def test_a_value_whose_separator_stands_behind_no_key_run_is_refused(
        tmp_path, command, caller):
    """A value whose first ``:`` or ``=`` stands behind no key run — a
    sentence's text, the ``=`` inside a parenthesis — is read by its
    beginning, as the colon form reads a ``Co-authored-by:`` value: git
    splits at the separator behind the leading run of letters, digits and
    hyphens alone, writes the value whole as a key otherwise, and the AI's
    name the value opens with is refused (the finding
    co-final-product-256-C1-1). An ANSI-C word answers as its double-quoted
    twin, the ``$`` marker dropped."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 10, verdict
    assert "ai_attribution_trailer" in verdict, verdict
    assert "judged by its beginning" in verdict or \
        "its beginning was read" in verdict, verdict


BEGINNING_PASS_ROWS = [
    pytest.param("git commit --allow-empty -m x --trailer "
                 "$'Refs: the Gemini parser bug #12'", id="ansi-c-sentence"),
    pytest.param("git commit --allow-empty -m x --trailer "
                 "$'Reviewed-by: Jane Doe (checked against the Claude docs)'",
                 id="ansi-c-person-sentence"),
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Refs: the Gemini parser bug #12"',
                 id="double-quoted-twin-of-ansi-c-sentence"),
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Reviewed-by: Jane Doe (checked against the Claude docs)"',
                 id="person-sentence"),
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"See also: the Claude Code hooks docs"',
                 id="two-word-key-sentence"),
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"see https://claude.ai/code/session_011abc"',
                 id="link-in-a-sentence"),
]


@pytest.mark.parametrize("caller", ["main", "vsdd-factory:implementer"])
@pytest.mark.parametrize("command", BEGINNING_PASS_ROWS)
def test_a_whole_value_key_whose_beginning_names_no_ai_passes(
        tmp_path, command, caller):
    """A sentence's value — keyed under the blind split, keyless under the
    key-run split — passes when its beginning names no AI, whatever the
    reading beside the default makes of it: the beginning reading answers a
    co-author line's own shape alone (the finding
    co-final-product-256-C1-1, rows (1) and (2)). An ANSI-C word answers as
    its double-quoted twin."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 0, verdict


BEGINNING_REFUSE_ROWS = [
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Co-authored-by <pair>: Claude <c@example.com>"',
                 id="address-before-the-colon"),
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Jane <jane@example.com> (pair: Claude)"',
                 id="person-before-the-colon"),
]


@pytest.mark.parametrize("caller", ["main", "vsdd-factory:implementer"])
@pytest.mark.parametrize("command", BEGINNING_REFUSE_ROWS)
def test_a_lt_before_the_first_separator_stays_refused(
        tmp_path, command, caller):
    """A ``<`` before the value's first ``:`` or ``=`` leaves the base's
    keyed reading standing: the token is unresolved, and its value — the
    text behind the blind split — is read as the colon form reads a
    ``Co-authored-by:`` value (the finding co-final-product-256-C1-1, row
    (3)). The base refuses these rows, and the base's reading is kept."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 10, verdict
    assert "ai_attribution_trailer" in verdict, verdict
    assert "cannot be resolved here" in verdict, verdict


# --- the carrier's own corners (C1-2) ----------------------------------------

def test_the_dollar_valued_last_pair_fails_closed(tmp_path):
    """A ``-c`` pair whose set is a dollar expansion cannot be read — the
    shell reader hands a literal dollar sign and an expansion the same way
    — and the last pair decides, as git's last ``-c`` does: the dollar
    pair is the call's last, so the call fails closed and each ``--trailer``
    value is judged whole, an AI's name behind any character refused (the
    finding co-final-product-256-C1-2, part 5, moved to the cure of
    ORCH-1657's form 1: the old assertion was ``code == 0``, the readable
    set standing; the last pair now decides)."""
    code, verdict = _judge(
        tmp_path, 'git -c trailer.separators=:# -c '
                  'trailer.separators=$SEPS commit --allow-empty -m x '
                  '--trailer "Co-authored-bySClaude <c@example.com> '
                  '(p: day 2)"')
    assert code == 10, verdict
    assert "ai_attribution_trailer" in verdict, verdict


def test_of_two_readable_sets_the_last_wins(tmp_path):
    """Of two readable ``-c`` sets the last wins, as git's last ``-c`` wins:
    the later ``:9`` is the call's set, and the value it passes is passed
    (the finding co-final-product-256-C1-2, part 5)."""
    code, verdict = _judge(
        tmp_path, 'git -c trailer.separators=SEPS -c '
                  'trailer.separators=:9 commit --allow-empty -m x '
                  '--trailer "Co-authored-bySClaude <c@example.com> '
                  '(p: day 2)"')
    assert code == 0, verdict


def test_a_config_env_set_is_unread(tmp_path):
    """A set given by ``--config-env`` is not read: the pair names an
    environment variable that holds the set, and the variable's value is not
    the value of the call's option (the finding
    co-final-product-256-C1-2, parts 1 and 5). The attribution check has no
    word on the value, as it has none with no set at all. The call itself is
    refused for the main session by the holdout's git wall, to which
    ``--config-env`` redirects what git reads (ORCH-697, the round
    fix-holdout-git-wall, its form (W2)): the wall's block is the verdict's
    only block, the verdict holds no code of the check, and a set read from
    the pair would put the check's block beside it."""
    code, verdict = _judge(
        tmp_path, 'git --config-env trailer.separators=SEPS commit '
                  '--allow-empty -m x --trailer "Co-authored-bySClaude '
                  '<c@example.com>"')
    assert code == 10, verdict
    assert _blocks(verdict) == ["read-walls/class_denied"], verdict
    assert "ai_attribution_" not in verdict, verdict
    assert ("Why: --config-env redirects what git reads: a revision can name "
            "the state branch, which holds the holdout class; the main caller "
            "may not read it.\n") in verdict, verdict


def test_a_dash_c_after_the_verb_is_not_read(tmp_path):
    """A ``-c`` after the verb is the verb's own option (commit's
    ``--reedit-message``), never the carrier of a separator set: the walk of
    the call's own options reads the globals alone (the finding
    co-final-product-256-C1-2, parts 2 and 5). The attribution check has no
    word on the value. The call itself is refused for the main session by the
    holdout's git wall, to which the value of commit's ``-c`` is a revision
    that is no HEAD form (ORCH-697, the round fix-holdout-git-wall, its form
    (W6)): the wall's block is the verdict's only block, the verdict holds
    no code of the check, and a set read from the verb's option would put
    the check's block beside it."""
    code, verdict = _judge(
        tmp_path, 'git commit -c trailer.separators=:# --allow-empty -m x '
                  '--trailer "Co-authored-by#Claude <c@example.com> '
                  '(p: day 2)"')
    assert code == 10, verdict
    assert _blocks(verdict) == ["read-walls/class_denied"], verdict
    assert "ai_attribution_" not in verdict, verdict
    assert ("Why: `trailer.separators=:#` names a revision other than HEAD: "
            "a revision can name the state branch, which holds the holdout "
            "class; the main caller may not read it.\n") in verdict, verdict


@pytest.mark.parametrize("caller", ["main", "vsdd-factory:implementer"])
def test_the_last_unreadable_pair_fails_closed(tmp_path, caller):
    """Where a ``-c`` pair this rule cannot read (a dollar expansion) stands
    behind a readable one, the last pair decides and the call fails closed:
    the value is judged whole, an AI's name behind any character refused
    (the finding co-final-product-256-C1-2, part 5, the half its second
    confirmer left open, moved to the cure of ORCH-1657's form 1: the old
    assertion was ``ai_attribution_coauthor``, the value keyed by the
    earlier readable set; the last pair now decides, and the refusal is the
    fail-closed whole judgment's)."""
    code, verdict = _judge(
        tmp_path, 'git -c trailer.separators=:# -c '
                  'trailer.separators=$SEPS commit --allow-empty -m x '
                  '--trailer "Co-authored-by#Claude <c@example.com> '
                  '(p: day 2)"', agent=caller)
    assert code == 10, verdict
    assert "ai_attribution_trailer" in verdict, verdict


@pytest.mark.parametrize("caller", ["main", "vsdd-factory:implementer"])
def test_a_value_the_calls_set_leaves_keyless_is_judged_whole(tmp_path, caller):
    """A value the blind split keys but the call's own set does not — under
    ``#`` git writes ``Claude: pairing day 2`` whole, as a key — is refused
    with the trailer code: the key reading answers it, the blind token
    being the tool's name (the finding ORCH-1744), the beginning reading
    and the whole judgment standing beside it (the finding
    co-final-product-256-C2-1, part 2: the branch had no test; a repair of
    the round's report, tests alone)."""
    code, verdict = _judge(
        tmp_path, 'git -c trailer.separators=# commit --allow-empty -m x '
                  '--trailer "Claude: pairing day 2"', agent=caller)
    assert code == 10, verdict
    assert "ai_attribution_trailer" in verdict, verdict


@pytest.mark.parametrize("caller", ["main", "vsdd-factory:implementer"])
def test_the_calls_set_reads_an_ansi_c_value_without_its_marker(tmp_path, caller):
    """The ANSI-C twin of a value the call's set keys is keyed too: the
    reading under the call's set drops the shell reader's ``$`` marker, so
    ``$'Co-authored-by9Claude ...'`` under ``:9`` is refused as its
    double-quoted twin is (the finding co-final-product-256-C2-1, part 3; a
    repair of the round's report, tests alone)."""
    code, verdict = _judge(
        tmp_path, "git -c trailer.separators=:9 commit --allow-empty -m x "
                  "--trailer $'Co-authored-by9Claude <c@example.com>'",
        agent=caller)
    assert code == 10, verdict
    assert "ai_attribution_coauthor" in verdict, verdict


# --- the spellings a look of its own left unheld (the repair's second form) ---

SPELLING_ROWS = [
    # above each row: what real git 2.43.0 writes for the command, asked once
    # in a scratch repository with a configuration file of its own
    # git writes: Co-authored-by: Claude <c@example.com>
    pytest.param('git -c Trailer.Separators=:9 commit --allow-empty -m x '
                 '--trailer "Co-authored-by9Claude <c@example.com>"',
                 "ai_attribution_coauthor", id="set-key-in-another-case"),
    # git writes: Co-authored-by: Claude <c@example.com>
    pytest.param('git -c trailer.separators=:9= commit --allow-empty -m x '
                 '--trailer "Co-authored-by9Claude <c@example.com>"',
                 "ai_attribution_coauthor", id="set-with-a-trailing-equals"),
    # git writes: Co-authored-by: Claude <c@example.com>
    pytest.param('git -c trailer.separators=:9 -c trailer.co.key=Co-authored-by '
                 'commit --allow-empty -m x '
                 '--trailer "co9Claude <c@example.com>"',
                 "ai_attribution_trailer", id="alias-of-a-configured-key-under-the-set"),
    # git writes: Generated-by: Claude Code
    pytest.param('git -c trailer.separators=:9 commit --allow-empty -m x '
                 '--trailer "Generated-by9Claude Code"',
                 "ai_attribution_generated", id="generated-line-under-the-set"),
    # git writes: Co-authored-by: Claude <c@example.com>
    pytest.param('git -c trailer.separators=:9 commit --allow-empty -m x '
                 '--trailer "Co-authored-by\t9Claude <c@example.com>"',
                 "ai_attribution_coauthor", id="tab-before-the-sets-character"),
    # git writes: Claude Code: yes:   (the value whole, as a key)
    pytest.param('git commit --allow-empty -m x --trailer "Claude Code: yes"',
                 "ai_attribution_trailer", id="name-first-blanks-before-the-colon"),
    # git writes: Claude: pairing day 2#   (the value whole, as a key)
    pytest.param("git -c trailer.separators=# commit --allow-empty -m x "
                 "--trailer $'Claude: pairing day 2'",
                 "ai_attribution_trailer", id="ansi-c-value-the-set-leaves-keyless"),
    # git writes: Co-authored-by: Claude <c@example.com>
    pytest.param('git -c trailer.separators=:=9 commit --allow-empty -m x '
                 '--trailer "Co-authored-by9Claude <c@example.com>"',
                 "ai_attribution_coauthor", id="set-with-an-equals-inside"),
    # git writes: Co-authored-by: Claude <c@example.com>
    pytest.param('git -c trailer.separators=:#9 commit --allow-empty -m x '
                 '--trailer "Co-authored-by9Claude <c@example.com>"',
                 "ai_attribution_coauthor", id="set-of-three-characters"),
    # git writes: Co-authored-by: Claude <c@example.com>
    pytest.param('git -c trailer.separators=:S commit --allow-empty -m x '
                 '--trailer "Co-authored-bySClaude <c@example.com>"',
                 "ai_attribution_coauthor", id="set-with-a-capital-letter"),
    # git writes: Co-authored-by: Claude <c@example.com>
    pytest.param('git --no-pager -c trailer.separators=:9 commit --allow-empty -m x '
                 '--trailer "Co-authored-by9Claude <c@example.com>"',
                 "ai_attribution_coauthor", id="set-behind-another-global"),
    # git writes: Co-authored-by: Claude <c@example.com>
    pytest.param('git -c trailer.separators=:9 commit --allow-empty -m x '
                 '--trailer "Co-authored-by 9Claude <c@example.com>"',
                 "ai_attribution_coauthor", id="blank-before-the-sets-character"),
    # git writes: co2: Claude <c@example.com>
    pytest.param('git -c trailer.separators=:9 commit --allow-empty -m x '
                 '--trailer "co29Claude <c@example.com>"',
                 "ai_attribution_trailer", id="key-that-ends-in-a-digit"),
    # git writes: Claude<TAB>Code: yes:   (the value whole, as a key)
    pytest.param('git commit --allow-empty -m x --trailer "Claude\tCode: yes"',
                 "ai_attribution_trailer", id="name-first-a-tab-inside"),
    # git writes: Claude Code: yes:   (the value whole, as a key, its leading blank dropped)
    pytest.param('git commit --allow-empty -m x --trailer " Claude Code: yes"',
                 "ai_attribution_trailer", id="name-first-behind-a-leading-blank"),
    # git writes: Reviewed-by: Jane Doe <jane@example.com> / Co-authored-by: Claude <c@example.com>
    pytest.param('git -c trailer.separators=:9 commit --allow-empty -m x '
                 '--trailer "Reviewed-by9Jane Doe <jane@example.com>" '
                 '--trailer "Co-authored-by9Claude <c@example.com>"',
                 "ai_attribution_coauthor", id="second-of-two-trailers-under-the-set"),
    # git writes: Claude Code: yes: / Reviewed-by: Jane Doe <jane@example.com>
    pytest.param('git commit --allow-empty -m x --trailer "Claude Code: yes" '
                 '--trailer "Reviewed-by: Jane Doe <jane@example.com>"',
                 "ai_attribution_trailer", id="first-of-two-trailers"),
    # --- the third form's rows: a mark that ends the key's run directly behind
    # an AI's name that stands first (git writes the value whole), one row for
    # each mark; a name of two words with a word behind it, and under a key
    # git writes: Anthropic!Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic!Code: yes'",
                 "ai_attribution_trailer", id="name-first-an-exclamation-mark-behind-it"),
    # git writes: GPT"Code: yes:   (the value whole, as a key)
    pytest.param('git commit --allow-empty -m x --trailer \'GPT"Code: yes\'',
                 "ai_attribution_trailer", id="name-first-a-double-quote-behind-it"),
    # git writes: OpenAI#Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI#Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-hash-behind-it"),
    # git writes: Gemini$Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini$Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-dollar-sign-behind-it"),
    # git writes: Claude%Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'Claude%Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-percent-sign-behind-it"),
    # git writes: Claude&Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'Claude&Code: yes'",
                 "ai_attribution_trailer", id="name-first-an-ampersand-behind-it"),
    # git writes: Anthropic'Code: yes:   (the value whole, as a key)
    pytest.param('git commit --allow-empty -m x --trailer "Anthropic\'Code: yes"',
                 "ai_attribution_trailer", id="name-first-a-single-quote-behind-it"),
    # git writes: GPT(Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'GPT(Code: yes'",
                 "ai_attribution_trailer", id="name-first-an-opening-parenthesis-behind-it"),
    # git writes: OpenAI)Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI)Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-closing-parenthesis-behind-it"),
    # git writes: Gemini*Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini*Code: yes'",
                 "ai_attribution_trailer", id="name-first-an-asterisk-behind-it"),
    # git writes: Claude+Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'Claude+Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-plus-sign-behind-it"),
    # git writes: Claude,Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'Claude,Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-comma-behind-it"),
    # git writes: Claude.ai: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'Claude.ai: yes'",
                 "ai_attribution_trailer", id="name-first-a-dot-behind-it"),
    # git writes: Anthropic/Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic/Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-slash-behind-it"),
    # git writes: GPT;Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'GPT;Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-semicolon-behind-it"),
    # git writes: OpenAI<Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI<Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-less-than-sign-behind-it"),
    # git writes: Gemini>Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini>Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-greater-than-sign-behind-it"),
    # git writes: Claude?Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'Claude?Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-question-mark-behind-it"),
    # git writes: Claude@Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'Claude@Code: yes'",
                 "ai_attribution_trailer", id="name-first-an-at-sign-behind-it"),
    # git writes: Anthropic[Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic[Code: yes'",
                 "ai_attribution_trailer", id="name-first-an-opening-bracket-behind-it"),
    # git writes: GPT\Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'GPT\\Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-backslash-behind-it"),
    # git writes: OpenAI]Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI]Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-closing-bracket-behind-it"),
    # git writes: Gemini^Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini^Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-caret-behind-it"),
    # git writes: Claude_Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'Claude_Code: yes'",
                 "ai_attribution_trailer", id="name-first-an-underscore-behind-it"),
    # git writes: Claude{Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'Claude{Code: yes'",
                 "ai_attribution_trailer", id="name-first-an-opening-brace-behind-it"),
    # git writes: Claude|Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'Claude|Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-bar-behind-it"),
    # git writes: Anthropic}Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic}Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-closing-brace-behind-it"),
    # git writes: GPT~Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'GPT~Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-tilde-behind-it"),
    # git writes: OpenAI<NO-BREAK SPACE>Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI\xa0Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-no-break-space-behind-it"),
    # git writes: Gemini—Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini\u2014Code: yes'",
                 "ai_attribution_trailer", id="name-first-an-em-dash-behind-it"),
    # git writes: Claude·Code: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\xb7Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-middle-dot-behind-it"),
    # git writes: Google AI Studio: yes:   (the value whole, as a key)
    pytest.param("git commit --allow-empty -m x --trailer 'Google AI Studio: yes'",
                 "ai_attribution_trailer", id="two-word-name-first-a-word-behind-it"),
    # git writes: Reviewed-by: Google AI <x@example.com>
    pytest.param("git commit --allow-empty -m x --trailer 'Reviewed-by: Google AI <x@example.com>'",
                 "ai_attribution_trailer", id="two-word-name-under-another-key"),
    # git writes: Co-authored-by: Google AI <x@example.com>
    pytest.param("git commit --allow-empty -m x --trailer 'Co-authored-by=Google AI <x@example.com>'",
                 "ai_attribution_coauthor", id="two-word-name-under-the-co-author-key"),

    # --- the class walked for the close-out round (ORCH-1710, tests alone): every
    # character a break could take as a blank or as a key's character, directly before
    # the separator, behind the name and between two names, for each separator git
    # takes; the hyphen behind a blank, once and twice; the reviewer's two rows.
    # git writes: Claude!: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude!: yes'",
                 "ai_attribution_trailer", id="name-first-an-exclamation-mark-before-the-colon"),
    # git writes: Claude!Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude!Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-exclamation-mark-at-the-colon"),
    # git writes: Claude!=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude!=yes'",
                 "ai_attribution_trailer", id="name-first-an-exclamation-mark-before-the-equals"),
    # git writes: Claude!Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude!Code=yes'",
                 "ai_attribution_trailer", id="name-first-an-exclamation-mark-behind-it-the-equals"),
    # git writes: Claude!Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude!Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-exclamation-mark-at-the-equals"),
    # git writes: Anthropic": yes:
    pytest.param('git commit --allow-empty -m x --trailer \'Anthropic": yes\'',
                 "ai_attribution_trailer", id="name-first-a-double-quote-before-the-colon"),
    # git writes: Claude"Gemini: yes:
    pytest.param('git commit --allow-empty -m x --trailer \'Claude"Gemini: yes\'',
                 "ai_attribution_trailer", id="two-names-apart-a-double-quote-at-the-colon"),
    # git writes: Anthropic"=yes:
    pytest.param('git commit --allow-empty -m x --trailer \'Anthropic"=yes\'',
                 "ai_attribution_trailer", id="name-first-a-double-quote-before-the-equals"),
    # git writes: Anthropic"Code=yes:
    pytest.param('git commit --allow-empty -m x --trailer \'Anthropic"Code=yes\'',
                 "ai_attribution_trailer", id="name-first-a-double-quote-behind-it-the-equals"),
    # git writes: Claude"Gemini=yes:
    pytest.param('git commit --allow-empty -m x --trailer \'Claude"Gemini=yes\'',
                 "ai_attribution_trailer", id="two-names-apart-a-double-quote-at-the-equals"),
    # git writes: GPT#: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT#: yes'",
                 "ai_attribution_trailer", id="name-first-a-hash-before-the-colon"),
    # git writes: Claude#Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude#Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-hash-at-the-colon"),
    # git writes: GPT#=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT#=yes'",
                 "ai_attribution_trailer", id="name-first-a-hash-before-the-equals"),
    # git writes: GPT#Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT#Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-hash-behind-it-the-equals"),
    # git writes: Claude#Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude#Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-hash-at-the-equals"),
    # git writes: OpenAI$: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI$: yes'",
                 "ai_attribution_trailer", id="name-first-a-dollar-sign-before-the-colon"),
    # git writes: Claude$Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude$Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-dollar-sign-at-the-colon"),
    # git writes: OpenAI$=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI$=yes'",
                 "ai_attribution_trailer", id="name-first-a-dollar-sign-before-the-equals"),
    # git writes: OpenAI$Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI$Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-dollar-sign-behind-it-the-equals"),
    # git writes: Claude$Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude$Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-dollar-sign-at-the-equals"),
    # git writes: Gemini%: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini%: yes'",
                 "ai_attribution_trailer", id="name-first-a-percent-sign-before-the-colon"),
    # git writes: Claude%Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude%Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-percent-sign-at-the-colon"),
    # git writes: Gemini%=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini%=yes'",
                 "ai_attribution_trailer", id="name-first-a-percent-sign-before-the-equals"),
    # git writes: Gemini%Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini%Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-percent-sign-behind-it-the-equals"),
    # git writes: Claude%Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude%Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-percent-sign-at-the-equals"),
    # git writes: Claude&: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude&: yes'",
                 "ai_attribution_trailer", id="name-first-an-ampersand-before-the-colon"),
    # git writes: Claude&Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude&Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-ampersand-at-the-colon"),
    # git writes: Claude&=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude&=yes'",
                 "ai_attribution_trailer", id="name-first-an-ampersand-before-the-equals"),
    # git writes: Claude&Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude&Code=yes'",
                 "ai_attribution_trailer", id="name-first-an-ampersand-behind-it-the-equals"),
    # git writes: Claude&Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude&Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-ampersand-at-the-equals"),
    # git writes: Anthropic': yes:
    pytest.param('git commit --allow-empty -m x --trailer "Anthropic\': yes"',
                 "ai_attribution_trailer", id="name-first-a-single-quote-before-the-colon"),
    # git writes: Claude'Gemini: yes:
    pytest.param('git commit --allow-empty -m x --trailer "Claude\'Gemini: yes"',
                 "ai_attribution_trailer", id="two-names-apart-a-single-quote-at-the-colon"),
    # git writes: Anthropic'=yes:
    pytest.param('git commit --allow-empty -m x --trailer "Anthropic\'=yes"',
                 "ai_attribution_trailer", id="name-first-a-single-quote-before-the-equals"),
    # git writes: Anthropic'Code=yes:
    pytest.param('git commit --allow-empty -m x --trailer "Anthropic\'Code=yes"',
                 "ai_attribution_trailer", id="name-first-a-single-quote-behind-it-the-equals"),
    # git writes: Claude'Gemini=yes:
    pytest.param('git commit --allow-empty -m x --trailer "Claude\'Gemini=yes"',
                 "ai_attribution_trailer", id="two-names-apart-a-single-quote-at-the-equals"),
    # git writes: GPT(: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT(: yes'",
                 "ai_attribution_trailer", id="name-first-an-opening-parenthesis-before-the-colon"),
    # git writes: Claude(Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude(Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-opening-parenthesis-at-the-colon"),
    # git writes: GPT(=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT(=yes'",
                 "ai_attribution_trailer", id="name-first-an-opening-parenthesis-before-the-equals"),
    # git writes: GPT(Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT(Code=yes'",
                 "ai_attribution_trailer", id="name-first-an-opening-parenthesis-behind-it-the-equals"),
    # git writes: Claude(Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude(Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-opening-parenthesis-at-the-equals"),
    # git writes: OpenAI): yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI): yes'",
                 "ai_attribution_trailer", id="name-first-a-closing-parenthesis-before-the-colon"),
    # git writes: Claude)Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude)Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-closing-parenthesis-at-the-colon"),
    # git writes: OpenAI)=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI)=yes'",
                 "ai_attribution_trailer", id="name-first-a-closing-parenthesis-before-the-equals"),
    # git writes: OpenAI)Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI)Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-closing-parenthesis-behind-it-the-equals"),
    # git writes: Claude)Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude)Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-closing-parenthesis-at-the-equals"),
    # git writes: Gemini*: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini*: yes'",
                 "ai_attribution_trailer", id="name-first-an-asterisk-before-the-colon"),
    # git writes: Claude*Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude*Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-asterisk-at-the-colon"),
    # git writes: Gemini*=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini*=yes'",
                 "ai_attribution_trailer", id="name-first-an-asterisk-before-the-equals"),
    # git writes: Gemini*Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini*Code=yes'",
                 "ai_attribution_trailer", id="name-first-an-asterisk-behind-it-the-equals"),
    # git writes: Claude*Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude*Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-asterisk-at-the-equals"),
    # git writes: Claude+: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude+: yes'",
                 "ai_attribution_trailer", id="name-first-a-plus-sign-before-the-colon"),
    # git writes: Claude+Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude+Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-plus-sign-at-the-colon"),
    # git writes: Claude+=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude+=yes'",
                 "ai_attribution_trailer", id="name-first-a-plus-sign-before-the-equals"),
    # git writes: Claude+Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude+Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-plus-sign-behind-it-the-equals"),
    # git writes: Claude+Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude+Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-plus-sign-at-the-equals"),
    # git writes: Anthropic,: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic,: yes'",
                 "ai_attribution_trailer", id="name-first-a-comma-before-the-colon"),
    # git writes: Claude,Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude,Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-comma-at-the-colon"),
    # git writes: Anthropic,=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic,=yes'",
                 "ai_attribution_trailer", id="name-first-a-comma-before-the-equals"),
    # git writes: Anthropic,Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic,Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-comma-behind-it-the-equals"),
    # git writes: Claude,Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude,Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-comma-at-the-equals"),
    # git writes: OpenAI.: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI.: yes'",
                 "ai_attribution_trailer", id="name-first-a-dot-before-the-colon"),
    # git writes: Claude.Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude.Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-dot-at-the-colon"),
    # git writes: OpenAI.=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI.=yes'",
                 "ai_attribution_trailer", id="name-first-a-dot-before-the-equals"),
    # git writes: OpenAI.Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI.Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-dot-behind-it-the-equals"),
    # git writes: Claude.Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude.Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-dot-at-the-equals"),
    # git writes: Gemini/: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini/: yes'",
                 "ai_attribution_trailer", id="name-first-a-slash-before-the-colon"),
    # git writes: Claude/Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude/Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-slash-at-the-colon"),
    # git writes: Gemini/=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini/=yes'",
                 "ai_attribution_trailer", id="name-first-a-slash-before-the-equals"),
    # git writes: Gemini/Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini/Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-slash-behind-it-the-equals"),
    # git writes: Claude/Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude/Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-slash-at-the-equals"),
    # git writes: Anthropic;: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic;: yes'",
                 "ai_attribution_trailer", id="name-first-a-semicolon-before-the-colon"),
    # git writes: Claude;Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude;Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-semicolon-at-the-colon"),
    # git writes: Anthropic;=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic;=yes'",
                 "ai_attribution_trailer", id="name-first-a-semicolon-before-the-equals"),
    # git writes: Anthropic;Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic;Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-semicolon-behind-it-the-equals"),
    # git writes: Claude;Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude;Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-semicolon-at-the-equals"),
    # git writes: GPT<: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT<: yes'",
                 "ai_attribution_trailer", id="name-first-a-less-than-sign-before-the-colon"),
    # git writes: Claude<Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude<Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-less-than-sign-at-the-colon"),
    # git writes: GPT<=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT<=yes'",
                 "ai_attribution_trailer", id="name-first-a-less-than-sign-before-the-equals"),
    # git writes: GPT<Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT<Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-less-than-sign-behind-it-the-equals"),
    # git writes: Claude<Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude<Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-less-than-sign-at-the-equals"),
    # git writes: Gemini>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini>: yes'",
                 "ai_attribution_trailer", id="name-first-a-greater-than-sign-before-the-colon"),
    # git writes: Claude>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude>Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-greater-than-sign-at-the-colon"),
    # git writes: Gemini>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini>=yes'",
                 "ai_attribution_trailer", id="name-first-a-greater-than-sign-before-the-equals"),
    # git writes: Gemini>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini>Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-greater-than-sign-behind-it-the-equals"),
    # git writes: Claude>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude>Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-greater-than-sign-at-the-equals"),
    # git writes: Claude?: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude?: yes'",
                 "ai_attribution_trailer", id="name-first-a-question-mark-before-the-colon"),
    # git writes: Claude?Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude?Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-question-mark-at-the-colon"),
    # git writes: Claude?=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude?=yes'",
                 "ai_attribution_trailer", id="name-first-a-question-mark-before-the-equals"),
    # git writes: Claude?Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude?Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-question-mark-behind-it-the-equals"),
    # git writes: Claude?Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude?Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-question-mark-at-the-equals"),
    # git writes: Anthropic@: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic@: yes'",
                 "ai_attribution_trailer", id="name-first-an-at-sign-before-the-colon"),
    # git writes: Claude@Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude@Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-at-sign-at-the-colon"),
    # git writes: Anthropic@=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic@=yes'",
                 "ai_attribution_trailer", id="name-first-an-at-sign-before-the-equals"),
    # git writes: Anthropic@Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic@Code=yes'",
                 "ai_attribution_trailer", id="name-first-an-at-sign-behind-it-the-equals"),
    # git writes: Claude@Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude@Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-at-sign-at-the-equals"),
    # git writes: GPT[: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT[: yes'",
                 "ai_attribution_trailer", id="name-first-an-opening-bracket-before-the-colon"),
    # git writes: Claude[Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude[Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-opening-bracket-at-the-colon"),
    # git writes: GPT[=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT[=yes'",
                 "ai_attribution_trailer", id="name-first-an-opening-bracket-before-the-equals"),
    # git writes: GPT[Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT[Code=yes'",
                 "ai_attribution_trailer", id="name-first-an-opening-bracket-behind-it-the-equals"),
    # git writes: Claude[Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude[Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-opening-bracket-at-the-equals"),
    # git writes: OpenAI\: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI\\: yes'",
                 "ai_attribution_trailer", id="name-first-a-backslash-before-the-colon"),
    # git writes: Claude\Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\\Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-backslash-at-the-colon"),
    # git writes: OpenAI\=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI\\=yes'",
                 "ai_attribution_trailer", id="name-first-a-backslash-before-the-equals"),
    # git writes: OpenAI\Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI\\Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-backslash-behind-it-the-equals"),
    # git writes: Claude\Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\\Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-backslash-at-the-equals"),
    # git writes: Gemini]: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini]: yes'",
                 "ai_attribution_trailer", id="name-first-a-closing-bracket-before-the-colon"),
    # git writes: Claude]Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude]Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-closing-bracket-at-the-colon"),
    # git writes: Gemini]=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini]=yes'",
                 "ai_attribution_trailer", id="name-first-a-closing-bracket-before-the-equals"),
    # git writes: Gemini]Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini]Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-closing-bracket-behind-it-the-equals"),
    # git writes: Claude]Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude]Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-closing-bracket-at-the-equals"),
    # git writes: Claude^: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude^: yes'",
                 "ai_attribution_trailer", id="name-first-a-caret-before-the-colon"),
    # git writes: Claude^Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude^Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-caret-at-the-colon"),
    # git writes: Claude^=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude^=yes'",
                 "ai_attribution_trailer", id="name-first-a-caret-before-the-equals"),
    # git writes: Claude^Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude^Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-caret-behind-it-the-equals"),
    # git writes: Claude^Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude^Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-caret-at-the-equals"),
    # git writes: Anthropic_: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic_: yes'",
                 "ai_attribution_trailer", id="name-first-an-underscore-before-the-colon"),
    # git writes: Claude_Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude_Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-underscore-at-the-colon"),
    # git writes: Anthropic_=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic_=yes'",
                 "ai_attribution_trailer", id="name-first-an-underscore-before-the-equals"),
    # git writes: Anthropic_Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic_Code=yes'",
                 "ai_attribution_trailer", id="name-first-an-underscore-behind-it-the-equals"),
    # git writes: Claude_Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude_Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-underscore-at-the-equals"),
    # git writes: OpenAI{: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI{: yes'",
                 "ai_attribution_trailer", id="name-first-an-opening-brace-before-the-colon"),
    # git writes: Claude{Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude{Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-opening-brace-at-the-colon"),
    # git writes: OpenAI{=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI{=yes'",
                 "ai_attribution_trailer", id="name-first-an-opening-brace-before-the-equals"),
    # git writes: OpenAI{Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI{Code=yes'",
                 "ai_attribution_trailer", id="name-first-an-opening-brace-behind-it-the-equals"),
    # git writes: Claude{Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude{Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-opening-brace-at-the-equals"),
    # git writes: Gemini|: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini|: yes'",
                 "ai_attribution_trailer", id="name-first-a-bar-before-the-colon"),
    # git writes: Claude|Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude|Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-bar-at-the-colon"),
    # git writes: Gemini|=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini|=yes'",
                 "ai_attribution_trailer", id="name-first-a-bar-before-the-equals"),
    # git writes: Gemini|Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini|Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-bar-behind-it-the-equals"),
    # git writes: Claude|Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude|Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-bar-at-the-equals"),
    # git writes: Claude}: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude}: yes'",
                 "ai_attribution_trailer", id="name-first-a-closing-brace-before-the-colon"),
    # git writes: Claude}Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude}Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-closing-brace-at-the-colon"),
    # git writes: Claude}=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude}=yes'",
                 "ai_attribution_trailer", id="name-first-a-closing-brace-before-the-equals"),
    # git writes: Claude}Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude}Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-closing-brace-behind-it-the-equals"),
    # git writes: Claude}Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude}Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-closing-brace-at-the-equals"),
    # git writes: Anthropic~: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic~: yes'",
                 "ai_attribution_trailer", id="name-first-a-tilde-before-the-colon"),
    # git writes: Claude~Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude~Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-tilde-at-the-colon"),
    # git writes: Anthropic~=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic~=yes'",
                 "ai_attribution_trailer", id="name-first-a-tilde-before-the-equals"),
    # git writes: Anthropic~Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic~Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-tilde-behind-it-the-equals"),
    # git writes: Claude~Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude~Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-tilde-at-the-equals"),
    # git writes: Gemini Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-blank-behind-it-the-colon"),
    # git writes: Claude Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-blank-at-the-colon"),
    # git writes: Google AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google AI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-blank-at-the-colon"),
    # git writes: Gemini Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-blank-behind-it-the-equals"),
    # git writes: Claude Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-blank-at-the-equals"),
    # git writes: Google AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google AI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-blank-at-the-equals"),
    # git writes: Claude	Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\tCode: yes'",
                 "ai_attribution_trailer", id="name-first-a-tab-behind-it-the-colon"),
    # git writes: Claude	Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\tGemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-tab-at-the-colon"),
    # git writes: Google	AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\tAI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-tab-at-the-colon"),
    # git writes: Claude	Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\tCode=yes'",
                 "ai_attribution_trailer", id="name-first-a-tab-behind-it-the-equals"),
    # git writes: Claude	Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\tGemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-tab-at-the-equals"),
    # git writes: Google	AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\tAI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-tab-at-the-equals"),
    # git writes: Anthropic<FILE SEPARATOR>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic\x1c: yes'",
                 "ai_attribution_trailer", id="name-first-a-file-separator-before-the-colon"),
    # git writes: Anthropic<FILE SEPARATOR>Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic\x1cCode: yes'",
                 "ai_attribution_trailer", id="name-first-a-file-separator-behind-it-the-colon"),
    # git writes: Claude<FILE SEPARATOR>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\x1cGemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-file-separator-at-the-colon"),
    # git writes: Google<FILE SEPARATOR>AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\x1cAI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-file-separator-at-the-colon"),
    # git writes: Anthropic<FILE SEPARATOR>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic\x1c=yes'",
                 "ai_attribution_trailer", id="name-first-a-file-separator-before-the-equals"),
    # git writes: Anthropic<FILE SEPARATOR>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic\x1cCode=yes'",
                 "ai_attribution_trailer", id="name-first-a-file-separator-behind-it-the-equals"),
    # git writes: Claude<FILE SEPARATOR>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\x1cGemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-file-separator-at-the-equals"),
    # git writes: Google<FILE SEPARATOR>AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\x1cAI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-file-separator-at-the-equals"),
    # git writes: GPT<GROUP SEPARATOR>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT\x1d: yes'",
                 "ai_attribution_trailer", id="name-first-a-group-separator-before-the-colon"),
    # git writes: GPT<GROUP SEPARATOR>Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT\x1dCode: yes'",
                 "ai_attribution_trailer", id="name-first-a-group-separator-behind-it-the-colon"),
    # git writes: Claude<GROUP SEPARATOR>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\x1dGemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-group-separator-at-the-colon"),
    # git writes: Google<GROUP SEPARATOR>AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\x1dAI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-group-separator-at-the-colon"),
    # git writes: GPT<GROUP SEPARATOR>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT\x1d=yes'",
                 "ai_attribution_trailer", id="name-first-a-group-separator-before-the-equals"),
    # git writes: GPT<GROUP SEPARATOR>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT\x1dCode=yes'",
                 "ai_attribution_trailer", id="name-first-a-group-separator-behind-it-the-equals"),
    # git writes: Claude<GROUP SEPARATOR>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\x1dGemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-group-separator-at-the-equals"),
    # git writes: Google<GROUP SEPARATOR>AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\x1dAI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-group-separator-at-the-equals"),
    # git writes: OpenAI<RECORD SEPARATOR>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI\x1e: yes'",
                 "ai_attribution_trailer", id="name-first-a-record-separator-before-the-colon"),
    # git writes: OpenAI<RECORD SEPARATOR>Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI\x1eCode: yes'",
                 "ai_attribution_trailer", id="name-first-a-record-separator-behind-it-the-colon"),
    # git writes: Claude<RECORD SEPARATOR>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\x1eGemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-record-separator-at-the-colon"),
    # git writes: Google<RECORD SEPARATOR>AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\x1eAI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-record-separator-at-the-colon"),
    # git writes: OpenAI<RECORD SEPARATOR>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI\x1e=yes'",
                 "ai_attribution_trailer", id="name-first-a-record-separator-before-the-equals"),
    # git writes: OpenAI<RECORD SEPARATOR>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI\x1eCode=yes'",
                 "ai_attribution_trailer", id="name-first-a-record-separator-behind-it-the-equals"),
    # git writes: Claude<RECORD SEPARATOR>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\x1eGemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-record-separator-at-the-equals"),
    # git writes: Google<RECORD SEPARATOR>AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\x1eAI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-record-separator-at-the-equals"),
    # git writes: Gemini<UNIT SEPARATOR>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini\x1f: yes'",
                 "ai_attribution_trailer", id="name-first-a-unit-separator-before-the-colon"),
    # git writes: Gemini<UNIT SEPARATOR>Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini\x1fCode: yes'",
                 "ai_attribution_trailer", id="name-first-a-unit-separator-behind-it-the-colon"),
    # git writes: Claude<UNIT SEPARATOR>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\x1fGemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-unit-separator-at-the-colon"),
    # git writes: Google<UNIT SEPARATOR>AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\x1fAI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-unit-separator-at-the-colon"),
    # git writes: Gemini<UNIT SEPARATOR>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini\x1f=yes'",
                 "ai_attribution_trailer", id="name-first-a-unit-separator-before-the-equals"),
    # git writes: Gemini<UNIT SEPARATOR>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini\x1fCode=yes'",
                 "ai_attribution_trailer", id="name-first-a-unit-separator-behind-it-the-equals"),
    # git writes: Claude<UNIT SEPARATOR>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\x1fGemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-unit-separator-at-the-equals"),
    # git writes: Google<UNIT SEPARATOR>AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\x1fAI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-unit-separator-at-the-equals"),
    # git writes: Anthropic<VERTICAL TAB>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic\x0b: yes'",
                 "ai_attribution_trailer", id="name-first-a-vertical-tab-before-the-colon"),
    # git writes: Anthropic<VERTICAL TAB>Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic\x0bCode: yes'",
                 "ai_attribution_trailer", id="name-first-a-vertical-tab-behind-it-the-colon"),
    # git writes: Claude<VERTICAL TAB>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\x0bGemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-vertical-tab-at-the-colon"),
    # git writes: Google<VERTICAL TAB>AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\x0bAI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-vertical-tab-at-the-colon"),
    # git writes: Anthropic<VERTICAL TAB>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic\x0b=yes'",
                 "ai_attribution_trailer", id="name-first-a-vertical-tab-before-the-equals"),
    # git writes: Anthropic<VERTICAL TAB>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic\x0bCode=yes'",
                 "ai_attribution_trailer", id="name-first-a-vertical-tab-behind-it-the-equals"),
    # git writes: Claude<VERTICAL TAB>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\x0bGemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-vertical-tab-at-the-equals"),
    # git writes: Google<VERTICAL TAB>AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\x0bAI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-vertical-tab-at-the-equals"),
    # git writes: GPT<FORM FEED>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT\x0c: yes'",
                 "ai_attribution_trailer", id="name-first-a-form-feed-before-the-colon"),
    # git writes: GPT<FORM FEED>Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT\x0cCode: yes'",
                 "ai_attribution_trailer", id="name-first-a-form-feed-behind-it-the-colon"),
    # git writes: Claude<FORM FEED>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\x0cGemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-form-feed-at-the-colon"),
    # git writes: Google<FORM FEED>AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\x0cAI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-form-feed-at-the-colon"),
    # git writes: GPT<FORM FEED>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT\x0c=yes'",
                 "ai_attribution_trailer", id="name-first-a-form-feed-before-the-equals"),
    # git writes: GPT<FORM FEED>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT\x0cCode=yes'",
                 "ai_attribution_trailer", id="name-first-a-form-feed-behind-it-the-equals"),
    # git writes: Claude<FORM FEED>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\x0cGemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-form-feed-at-the-equals"),
    # git writes: Google<FORM FEED>AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\x0cAI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-form-feed-at-the-equals"),
    # git writes: Gemini<NEXT LINE>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini\x85: yes'",
                 "ai_attribution_trailer", id="name-first-a-next-line-before-the-colon"),
    # git writes: Gemini<NEXT LINE>Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini\x85Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-next-line-behind-it-the-colon"),
    # git writes: Claude<NEXT LINE>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\x85Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-next-line-at-the-colon"),
    # git writes: Google<NEXT LINE>AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\x85AI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-next-line-at-the-colon"),
    # git writes: Gemini<NEXT LINE>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini\x85=yes'",
                 "ai_attribution_trailer", id="name-first-a-next-line-before-the-equals"),
    # git writes: Gemini<NEXT LINE>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini\x85Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-next-line-behind-it-the-equals"),
    # git writes: Claude<NEXT LINE>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\x85Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-next-line-at-the-equals"),
    # git writes: Google<NEXT LINE>AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\x85AI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-next-line-at-the-equals"),
    # git writes: Claude<NO-BREAK SPACE>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\xa0Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-no-break-space-at-the-colon"),
    # git writes: Google<NO-BREAK SPACE>AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\xa0AI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-no-break-space-at-the-colon"),
    # git writes: Claude<NO-BREAK SPACE>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\xa0=yes'",
                 "ai_attribution_trailer", id="name-first-a-no-break-space-before-the-equals"),
    # git writes: Claude<NO-BREAK SPACE>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\xa0Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-no-break-space-behind-it-the-equals"),
    # git writes: Claude<NO-BREAK SPACE>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\xa0Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-no-break-space-at-the-equals"),
    # git writes: Google<NO-BREAK SPACE>AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\xa0AI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-no-break-space-at-the-equals"),
    # git writes: Anthropic<OGHAM SPACE MARK>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic\u1680: yes'",
                 "ai_attribution_trailer", id="name-first-an-ogham-space-mark-before-the-colon"),
    # git writes: Anthropic<OGHAM SPACE MARK>Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic\u1680Code: yes'",
                 "ai_attribution_trailer", id="name-first-an-ogham-space-mark-behind-it-the-colon"),
    # git writes: Claude<OGHAM SPACE MARK>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u1680Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-ogham-space-mark-at-the-colon"),
    # git writes: Google<OGHAM SPACE MARK>AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u1680AI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-an-ogham-space-mark-at-the-colon"),
    # git writes: Anthropic<OGHAM SPACE MARK>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic\u1680=yes'",
                 "ai_attribution_trailer", id="name-first-an-ogham-space-mark-before-the-equals"),
    # git writes: Anthropic<OGHAM SPACE MARK>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic\u1680Code=yes'",
                 "ai_attribution_trailer", id="name-first-an-ogham-space-mark-behind-it-the-equals"),
    # git writes: Claude<OGHAM SPACE MARK>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u1680Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-ogham-space-mark-at-the-equals"),
    # git writes: Google<OGHAM SPACE MARK>AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u1680AI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-an-ogham-space-mark-at-the-equals"),
    # git writes: GPT<EN QUAD>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT\u2000: yes'",
                 "ai_attribution_trailer", id="name-first-an-en-quad-before-the-colon"),
    # git writes: GPT<EN QUAD>Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT\u2000Code: yes'",
                 "ai_attribution_trailer", id="name-first-an-en-quad-behind-it-the-colon"),
    # git writes: Claude<EN QUAD>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2000Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-en-quad-at-the-colon"),
    # git writes: Google<EN QUAD>AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u2000AI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-an-en-quad-at-the-colon"),
    # git writes: GPT<EN QUAD>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT\u2000=yes'",
                 "ai_attribution_trailer", id="name-first-an-en-quad-before-the-equals"),
    # git writes: GPT<EN QUAD>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT\u2000Code=yes'",
                 "ai_attribution_trailer", id="name-first-an-en-quad-behind-it-the-equals"),
    # git writes: Claude<EN QUAD>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2000Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-en-quad-at-the-equals"),
    # git writes: Google<EN QUAD>AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u2000AI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-an-en-quad-at-the-equals"),
    # git writes: OpenAI<EM QUAD>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI\u2001: yes'",
                 "ai_attribution_trailer", id="name-first-an-em-quad-before-the-colon"),
    # git writes: OpenAI<EM QUAD>Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI\u2001Code: yes'",
                 "ai_attribution_trailer", id="name-first-an-em-quad-behind-it-the-colon"),
    # git writes: Claude<EM QUAD>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2001Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-em-quad-at-the-colon"),
    # git writes: Google<EM QUAD>AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u2001AI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-an-em-quad-at-the-colon"),
    # git writes: OpenAI<EM QUAD>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI\u2001=yes'",
                 "ai_attribution_trailer", id="name-first-an-em-quad-before-the-equals"),
    # git writes: OpenAI<EM QUAD>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI\u2001Code=yes'",
                 "ai_attribution_trailer", id="name-first-an-em-quad-behind-it-the-equals"),
    # git writes: Claude<EM QUAD>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2001Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-em-quad-at-the-equals"),
    # git writes: Google<EM QUAD>AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u2001AI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-an-em-quad-at-the-equals"),
    # git writes: Gemini<EN SPACE>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini\u2002: yes'",
                 "ai_attribution_trailer", id="name-first-an-en-space-before-the-colon"),
    # git writes: Gemini<EN SPACE>Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini\u2002Code: yes'",
                 "ai_attribution_trailer", id="name-first-an-en-space-behind-it-the-colon"),
    # git writes: Claude<EN SPACE>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2002Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-en-space-at-the-colon"),
    # git writes: Google<EN SPACE>AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u2002AI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-an-en-space-at-the-colon"),
    # git writes: Gemini<EN SPACE>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini\u2002=yes'",
                 "ai_attribution_trailer", id="name-first-an-en-space-before-the-equals"),
    # git writes: Gemini<EN SPACE>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini\u2002Code=yes'",
                 "ai_attribution_trailer", id="name-first-an-en-space-behind-it-the-equals"),
    # git writes: Claude<EN SPACE>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2002Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-en-space-at-the-equals"),
    # git writes: Google<EN SPACE>AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u2002AI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-an-en-space-at-the-equals"),
    # git writes: Claude<EM SPACE>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2003: yes'",
                 "ai_attribution_trailer", id="name-first-an-em-space-before-the-colon"),
    # git writes: Claude<EM SPACE>Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2003Code: yes'",
                 "ai_attribution_trailer", id="name-first-an-em-space-behind-it-the-colon"),
    # git writes: Claude<EM SPACE>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2003Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-em-space-at-the-colon"),
    # git writes: Google<EM SPACE>AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u2003AI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-an-em-space-at-the-colon"),
    # git writes: Claude<EM SPACE>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2003=yes'",
                 "ai_attribution_trailer", id="name-first-an-em-space-before-the-equals"),
    # git writes: Claude<EM SPACE>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2003Code=yes'",
                 "ai_attribution_trailer", id="name-first-an-em-space-behind-it-the-equals"),
    # git writes: Claude<EM SPACE>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2003Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-em-space-at-the-equals"),
    # git writes: Google<EM SPACE>AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u2003AI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-an-em-space-at-the-equals"),
    # git writes: Anthropic<THREE-PER-EM SPACE>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic\u2004: yes'",
                 "ai_attribution_trailer", id="name-first-a-three-per-em-space-before-the-colon"),
    # git writes: Anthropic<THREE-PER-EM SPACE>Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic\u2004Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-three-per-em-space-behind-it-the-colon"),
    # git writes: Claude<THREE-PER-EM SPACE>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2004Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-three-per-em-space-at-the-colon"),
    # git writes: Google<THREE-PER-EM SPACE>AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u2004AI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-three-per-em-space-at-the-colon"),
    # git writes: Anthropic<THREE-PER-EM SPACE>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic\u2004=yes'",
                 "ai_attribution_trailer", id="name-first-a-three-per-em-space-before-the-equals"),
    # git writes: Anthropic<THREE-PER-EM SPACE>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic\u2004Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-three-per-em-space-behind-it-the-equals"),
    # git writes: Claude<THREE-PER-EM SPACE>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2004Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-three-per-em-space-at-the-equals"),
    # git writes: Google<THREE-PER-EM SPACE>AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u2004AI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-three-per-em-space-at-the-equals"),
    # git writes: GPT<FOUR-PER-EM SPACE>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT\u2005: yes'",
                 "ai_attribution_trailer", id="name-first-a-four-per-em-space-before-the-colon"),
    # git writes: GPT<FOUR-PER-EM SPACE>Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT\u2005Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-four-per-em-space-behind-it-the-colon"),
    # git writes: Claude<FOUR-PER-EM SPACE>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2005Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-four-per-em-space-at-the-colon"),
    # git writes: Google<FOUR-PER-EM SPACE>AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u2005AI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-four-per-em-space-at-the-colon"),
    # git writes: GPT<FOUR-PER-EM SPACE>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT\u2005=yes'",
                 "ai_attribution_trailer", id="name-first-a-four-per-em-space-before-the-equals"),
    # git writes: GPT<FOUR-PER-EM SPACE>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT\u2005Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-four-per-em-space-behind-it-the-equals"),
    # git writes: Claude<FOUR-PER-EM SPACE>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2005Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-four-per-em-space-at-the-equals"),
    # git writes: Google<FOUR-PER-EM SPACE>AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u2005AI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-four-per-em-space-at-the-equals"),
    # git writes: OpenAI<SIX-PER-EM SPACE>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI\u2006: yes'",
                 "ai_attribution_trailer", id="name-first-a-six-per-em-space-before-the-colon"),
    # git writes: OpenAI<SIX-PER-EM SPACE>Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI\u2006Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-six-per-em-space-behind-it-the-colon"),
    # git writes: Claude<SIX-PER-EM SPACE>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2006Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-six-per-em-space-at-the-colon"),
    # git writes: Google<SIX-PER-EM SPACE>AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u2006AI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-six-per-em-space-at-the-colon"),
    # git writes: OpenAI<SIX-PER-EM SPACE>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI\u2006=yes'",
                 "ai_attribution_trailer", id="name-first-a-six-per-em-space-before-the-equals"),
    # git writes: OpenAI<SIX-PER-EM SPACE>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI\u2006Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-six-per-em-space-behind-it-the-equals"),
    # git writes: Claude<SIX-PER-EM SPACE>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2006Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-six-per-em-space-at-the-equals"),
    # git writes: Google<SIX-PER-EM SPACE>AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u2006AI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-six-per-em-space-at-the-equals"),
    # git writes: Gemini<FIGURE SPACE>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini\u2007: yes'",
                 "ai_attribution_trailer", id="name-first-a-figure-space-before-the-colon"),
    # git writes: Gemini<FIGURE SPACE>Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini\u2007Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-figure-space-behind-it-the-colon"),
    # git writes: Claude<FIGURE SPACE>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2007Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-figure-space-at-the-colon"),
    # git writes: Google<FIGURE SPACE>AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u2007AI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-figure-space-at-the-colon"),
    # git writes: Gemini<FIGURE SPACE>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini\u2007=yes'",
                 "ai_attribution_trailer", id="name-first-a-figure-space-before-the-equals"),
    # git writes: Gemini<FIGURE SPACE>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini\u2007Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-figure-space-behind-it-the-equals"),
    # git writes: Claude<FIGURE SPACE>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2007Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-figure-space-at-the-equals"),
    # git writes: Google<FIGURE SPACE>AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u2007AI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-figure-space-at-the-equals"),
    # git writes: Claude<PUNCTUATION SPACE>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2008: yes'",
                 "ai_attribution_trailer", id="name-first-a-punctuation-space-before-the-colon"),
    # git writes: Claude<PUNCTUATION SPACE>Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2008Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-punctuation-space-behind-it-the-colon"),
    # git writes: Claude<PUNCTUATION SPACE>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2008Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-punctuation-space-at-the-colon"),
    # git writes: Google<PUNCTUATION SPACE>AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u2008AI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-punctuation-space-at-the-colon"),
    # git writes: Claude<PUNCTUATION SPACE>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2008=yes'",
                 "ai_attribution_trailer", id="name-first-a-punctuation-space-before-the-equals"),
    # git writes: Claude<PUNCTUATION SPACE>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2008Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-punctuation-space-behind-it-the-equals"),
    # git writes: Claude<PUNCTUATION SPACE>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2008Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-punctuation-space-at-the-equals"),
    # git writes: Google<PUNCTUATION SPACE>AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u2008AI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-punctuation-space-at-the-equals"),
    # git writes: Anthropic<THIN SPACE>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic\u2009: yes'",
                 "ai_attribution_trailer", id="name-first-a-thin-space-before-the-colon"),
    # git writes: Anthropic<THIN SPACE>Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic\u2009Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-thin-space-behind-it-the-colon"),
    # git writes: Claude<THIN SPACE>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2009Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-thin-space-at-the-colon"),
    # git writes: Google<THIN SPACE>AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u2009AI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-thin-space-at-the-colon"),
    # git writes: Anthropic<THIN SPACE>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic\u2009=yes'",
                 "ai_attribution_trailer", id="name-first-a-thin-space-before-the-equals"),
    # git writes: Anthropic<THIN SPACE>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic\u2009Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-thin-space-behind-it-the-equals"),
    # git writes: Claude<THIN SPACE>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2009Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-thin-space-at-the-equals"),
    # git writes: Google<THIN SPACE>AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u2009AI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-thin-space-at-the-equals"),
    # git writes: GPT<HAIR SPACE>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT\u200a: yes'",
                 "ai_attribution_trailer", id="name-first-a-hair-space-before-the-colon"),
    # git writes: GPT<HAIR SPACE>Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT\u200aCode: yes'",
                 "ai_attribution_trailer", id="name-first-a-hair-space-behind-it-the-colon"),
    # git writes: Claude<HAIR SPACE>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u200aGemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-hair-space-at-the-colon"),
    # git writes: Google<HAIR SPACE>AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u200aAI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-hair-space-at-the-colon"),
    # git writes: GPT<HAIR SPACE>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT\u200a=yes'",
                 "ai_attribution_trailer", id="name-first-a-hair-space-before-the-equals"),
    # git writes: GPT<HAIR SPACE>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT\u200aCode=yes'",
                 "ai_attribution_trailer", id="name-first-a-hair-space-behind-it-the-equals"),
    # git writes: Claude<HAIR SPACE>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u200aGemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-hair-space-at-the-equals"),
    # git writes: Google<HAIR SPACE>AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u200aAI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-hair-space-at-the-equals"),
    # git writes: OpenAI<LINE SEPARATOR>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI\u2028: yes'",
                 "ai_attribution_trailer", id="name-first-a-line-separator-before-the-colon"),
    # git writes: OpenAI<LINE SEPARATOR>Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI\u2028Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-line-separator-behind-it-the-colon"),
    # git writes: Claude<LINE SEPARATOR>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2028Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-line-separator-at-the-colon"),
    # git writes: Google<LINE SEPARATOR>AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u2028AI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-line-separator-at-the-colon"),
    # git writes: OpenAI<LINE SEPARATOR>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI\u2028=yes'",
                 "ai_attribution_trailer", id="name-first-a-line-separator-before-the-equals"),
    # git writes: OpenAI<LINE SEPARATOR>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI\u2028Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-line-separator-behind-it-the-equals"),
    # git writes: Claude<LINE SEPARATOR>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2028Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-line-separator-at-the-equals"),
    # git writes: Google<LINE SEPARATOR>AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u2028AI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-line-separator-at-the-equals"),
    # git writes: Gemini<PARAGRAPH SEPARATOR>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini\u2029: yes'",
                 "ai_attribution_trailer", id="name-first-a-paragraph-separator-before-the-colon"),
    # git writes: Gemini<PARAGRAPH SEPARATOR>Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini\u2029Code: yes'",
                 "ai_attribution_trailer", id="name-first-a-paragraph-separator-behind-it-the-colon"),
    # git writes: Claude<PARAGRAPH SEPARATOR>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2029Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-paragraph-separator-at-the-colon"),
    # git writes: Google<PARAGRAPH SEPARATOR>AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u2029AI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-paragraph-separator-at-the-colon"),
    # git writes: Gemini<PARAGRAPH SEPARATOR>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini\u2029=yes'",
                 "ai_attribution_trailer", id="name-first-a-paragraph-separator-before-the-equals"),
    # git writes: Gemini<PARAGRAPH SEPARATOR>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini\u2029Code=yes'",
                 "ai_attribution_trailer", id="name-first-a-paragraph-separator-behind-it-the-equals"),
    # git writes: Claude<PARAGRAPH SEPARATOR>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u2029Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-paragraph-separator-at-the-equals"),
    # git writes: Google<PARAGRAPH SEPARATOR>AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u2029AI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-paragraph-separator-at-the-equals"),
    # git writes: Claude<NARROW NO-BREAK SPACE>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u202f: yes'",
                 "ai_attribution_trailer", id="name-first-a-narrow-no-break-space-before-the-colon"),
    # git writes: Claude<NARROW NO-BREAK SPACE>Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u202fCode: yes'",
                 "ai_attribution_trailer", id="name-first-a-narrow-no-break-space-behind-it-the-colon"),
    # git writes: Claude<NARROW NO-BREAK SPACE>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u202fGemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-narrow-no-break-space-at-the-colon"),
    # git writes: Google<NARROW NO-BREAK SPACE>AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u202fAI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-narrow-no-break-space-at-the-colon"),
    # git writes: Claude<NARROW NO-BREAK SPACE>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u202f=yes'",
                 "ai_attribution_trailer", id="name-first-a-narrow-no-break-space-before-the-equals"),
    # git writes: Claude<NARROW NO-BREAK SPACE>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u202fCode=yes'",
                 "ai_attribution_trailer", id="name-first-a-narrow-no-break-space-behind-it-the-equals"),
    # git writes: Claude<NARROW NO-BREAK SPACE>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u202fGemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-narrow-no-break-space-at-the-equals"),
    # git writes: Google<NARROW NO-BREAK SPACE>AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u202fAI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-narrow-no-break-space-at-the-equals"),
    # git writes: Anthropic<MEDIUM MATHEMATICAL SPACE>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic\u205f: yes'",
                 "ai_attribution_trailer", id="name-first-a-medium-mathematical-space-before-the-colon"),
    # git writes: Anthropic<MEDIUM MATHEMATICAL SPACE>Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic\u205fCode: yes'",
                 "ai_attribution_trailer", id="name-first-a-medium-mathematical-space-behind-it-the-colon"),
    # git writes: Claude<MEDIUM MATHEMATICAL SPACE>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u205fGemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-medium-mathematical-space-at-the-colon"),
    # git writes: Google<MEDIUM MATHEMATICAL SPACE>AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u205fAI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-medium-mathematical-space-at-the-colon"),
    # git writes: Anthropic<MEDIUM MATHEMATICAL SPACE>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic\u205f=yes'",
                 "ai_attribution_trailer", id="name-first-a-medium-mathematical-space-before-the-equals"),
    # git writes: Anthropic<MEDIUM MATHEMATICAL SPACE>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic\u205fCode=yes'",
                 "ai_attribution_trailer", id="name-first-a-medium-mathematical-space-behind-it-the-equals"),
    # git writes: Claude<MEDIUM MATHEMATICAL SPACE>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u205fGemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-a-medium-mathematical-space-at-the-equals"),
    # git writes: Google<MEDIUM MATHEMATICAL SPACE>AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u205fAI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-a-medium-mathematical-space-at-the-equals"),
    # git writes: GPT<IDEOGRAPHIC SPACE>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT\u3000: yes'",
                 "ai_attribution_trailer", id="name-first-an-ideographic-space-before-the-colon"),
    # git writes: GPT<IDEOGRAPHIC SPACE>Code: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT\u3000Code: yes'",
                 "ai_attribution_trailer", id="name-first-an-ideographic-space-behind-it-the-colon"),
    # git writes: Claude<IDEOGRAPHIC SPACE>Gemini: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u3000Gemini: yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-ideographic-space-at-the-colon"),
    # git writes: Google<IDEOGRAPHIC SPACE>AI: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u3000AI: yes'",
                 "ai_attribution_trailer", id="inside-a-name-an-ideographic-space-at-the-colon"),
    # git writes: GPT<IDEOGRAPHIC SPACE>=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT\u3000=yes'",
                 "ai_attribution_trailer", id="name-first-an-ideographic-space-before-the-equals"),
    # git writes: GPT<IDEOGRAPHIC SPACE>Code=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'GPT\u3000Code=yes'",
                 "ai_attribution_trailer", id="name-first-an-ideographic-space-behind-it-the-equals"),
    # git writes: Claude<IDEOGRAPHIC SPACE>Gemini=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude\u3000Gemini=yes'",
                 "ai_attribution_trailer", id="two-names-apart-an-ideographic-space-at-the-equals"),
    # git writes: Google<IDEOGRAPHIC SPACE>AI=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Google\u3000AI=yes'",
                 "ai_attribution_trailer", id="inside-a-name-an-ideographic-space-at-the-equals"),
    # git writes: OpenAI -: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI -: yes'",
                 "ai_attribution_trailer", id="hyphen-behind-a-blank-once-the-colon"),
    # git writes: Gemini --: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Gemini --: yes'",
                 "ai_attribution_trailer", id="hyphen-behind-a-blank-twice-the-colon"),
    # git writes: Claude -=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude -=yes'",
                 "ai_attribution_trailer", id="hyphen-behind-a-blank-once-the-equals"),
    # git writes: Anthropic --=yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Anthropic --=yes'",
                 "ai_attribution_trailer", id="hyphen-behind-a-blank-twice-the-equals"),
    # git writes: OpenAI<NO-BREAK SPACE>: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'OpenAI\xa0: yes'",
                 "ai_attribution_trailer", id="reviewer-a-no-break-space-before-the-colon"),
    # git writes: Claude -: yes:
    pytest.param("git commit --allow-empty -m x --trailer 'Claude -: yes'",
                 "ai_attribution_trailer", id="reviewer-a-hyphen-behind-a-blank-before-the-colon"),
]


@pytest.mark.parametrize("caller", ["main", "vsdd-factory:implementer"])
@pytest.mark.parametrize("command,name", SPELLING_ROWS)
def test_a_spelling_git_reads_as_the_ai_line_is_refused_with_its_code(
        tmp_path, command, name, caller):
    """Each row is a commit command for which git writes a co-author line, a
    generated line, a key whose value begins with an AI's name, or a value
    whole that begins with one, in a spelling of the separator set, of the
    trailer's key or of the value that no other test of this file holds: the
    set's key in another case of letters, an equals sign inside the set, a
    longer set, a capital letter in it, a global option before it; an alias
    of a configured key, a generated key and a key that ends in a digit under
    the call's set; a tab or a blank before the set's character; a value that
    begins with an AI's name and holds a blank or a tab before its colon, or
    a leading blank; the ANSI-C twin of a value the set leaves keyless; two
    ``--trailer`` values; each mark that ends the key's run directly behind an
    AI's name that stands first (the ASCII punctuation marks git ends the run
    at, and three marks outside ASCII), and a name of two words with a word
    behind it or under a key (the third form's rows). The rule refuses each with exit 10 and the code
    named beside it, for the main session and for the implementer (the
    findings co-final-product-256-C1-1, -C1-2 and -C2-1; the second form of
    the report's repair, tests alone: each row has a break of its own in the
    table)."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 10, verdict
    assert name in verdict, verdict


def test_the_key_run_is_ascii_as_gits_is(tmp_path):
    """The key run is read as git reads it, in ASCII: a letter outside ASCII
    ends the run, so ``Ré-viewed9…`` is keyless under the call's set and
    passes where a Unicode-wide run would read the key ``ré-viewed`` and
    refuse the value (the finding co-final-product-256-C1-2, part 4)."""
    code, verdict = _judge(
        tmp_path, 'git -c trailer.separators=:9 commit --allow-empty -m x '
                  '--trailer "Ré-viewed9Claude <c@example.com>"')
    assert code == 0, verdict


# --- what the real git writes: the differential (C1-1) -----------------------

DIFFERENTIAL_GRID = (
    # (value as the shell hands it to the hook, the text git itself sees)
    ("'Co-authored-by: Claude <c@example.com>'",
     "Co-authored-by: Claude <c@example.com>", "colon-form"),
    ("'Co-authored-by=Claude <c@example.com>'",
     "Co-authored-by=Claude <c@example.com>", "equals-form"),
    ("'Co-authored-by9Claude <c@example.com>'",
     "Co-authored-by9Claude <c@example.com>", "nine-separator"),
    ("'Co-authored-by#Claude <c@example.com>'",
     "Co-authored-by#Claude <c@example.com>", "hash-separator"),
    ("'Reviewed-by: Claude'", "Reviewed-by: Claude", "token-then-ai"),
    ("'Reviewed-by: Jane Doe <jane@example.com>'",
     "Reviewed-by: Jane Doe <jane@example.com>", "token-then-person"),
    ("'Claude <c@example.com> (pairing: day 2)'",
     "Claude <c@example.com> (pairing: day 2)", "whole-value-later-colon"),
    ("'Claude Code (model=opus)'", "Claude Code (model=opus)",
     "whole-value-paren-equals"),
    ("$'Refs: the Gemini parser bug #12'",
     "Refs: the Gemini parser bug #12", "ansi-c-sentence"),
    ("'See also: the Claude Code hooks docs'",
     "See also: the Claude Code hooks docs", "double-quoted-sentence"),
)
DIFFERENTIAL_SETS = (None, ":#", ":9", "9")


def _git_trailer_message(repo, value_text, separators):
    """The message the real git writes for one ``--trailer`` value: an empty
    commit in a scratch repository of its own — the repository's git talks
    to no configuration but the file this test hands it, and its environment
    carries no key of the caller's (the finding
    fix-commit-trailer-spellings-C1-1, the differential)."""
    import os
    import subprocess
    environment = dict(os.environ)
    environment["HOME"] = str(repo)
    environment["GIT_CONFIG_GLOBAL"] = str(repo / "gitconfig")
    environment["GIT_CONFIG_NOSYSTEM"] = "1"
    (repo / "gitconfig").write_text(
        "[user]\n\tname = The Tester\n\temail = tester@example.com\n"
        "[init]\n\tdefaultBranch = main\n", encoding="utf-8")
    run = repo / "r"
    run.mkdir(exist_ok=True)
    subprocess.run(["git", "init", "-q", "."], cwd=run, env=environment,
                   check=True, capture_output=True)
    prefix = () if separators is None else ("-c", f"trailer.separators={separators}")
    subprocess.run(
        ["git", *prefix, "commit", "--allow-empty", "-m", ".", "--no-verify",
         "--trailer", value_text],
        cwd=run, env=environment, check=True, capture_output=True)
    log = subprocess.run(["git", "log", "-1", "--pretty=%B"], cwd=run,
                         env=environment, check=True, capture_output=True)
    return log.stdout.decode("utf-8", "replace")


@pytest.mark.parametrize("separators", DIFFERENTIAL_SETS)
@pytest.mark.parametrize("shell_value,gitted,name", DIFFERENTIAL_GRID)
def test_the_rule_refuses_what_gits_message_carries(
        tmp_path, shell_value, gitted, name, separators):
    """THE DIFFERENTIAL (the finding fix-commit-trailer-spellings-C1-1): for
    a grid of values — the key-run shapes, a ``:`` and an ``=`` behind the
    run, blanks, an ANSI-C word and double quotes — times the separator sets
    (none, ``:#``, ``:9``, ``9``), the real git of this machine writes the
    commit's message in a scratch repository with a configuration of its
    own, and the rule refuses every value whose written message carries a
    key of the patterns followed by an AI's name. What git writes of a value
    is data here, never the test's own reading: each cell's demand is the
    implication alone."""
    message = _git_trailer_message(tmp_path, gitted, separators)
    expected = False
    for line in message.splitlines():
        key, mark, tail = line.partition(":")
        if not mark:
            continue
        if key.strip().lower() not in ("co-authored-by", "generated-with",
                                       "generated-by"):
            continue
        tail = tail.strip().lower()
        for name_ in ("claude", "anthropic", "gpt", "openai", "gemini",
                      "google ai"):
            if tail.startswith(name_) and not tail[len(name_):len(name_) + 1]\
                    .isalnum():
                expected = True
    command = "git "
    if separators is not None:
        command += f"-c trailer.separators={separators} "
    command += f"commit --allow-empty -m x --trailer {shell_value}"
    code, verdict = _judge(tmp_path, command)
    if expected:
        assert code == 10, (name, separators, message, verdict)
        assert "ai_attribution" in verdict, (name, separators, message, verdict)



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
    as ``Co-authored-by: the Claude model <x@example.com>`` passes."""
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


# --- the key of a trailer (the finding ORCH-1744, USER row 127, way (b);
# the finding ORCH-1947 riding the round) --------------------------------------

#: One key of each kind term (2) asks, for each name the rule's own list
#: holds: the name alone, the name as the first part of a hyphenated key, a
#: key that only holds the name inside another word (pinned as passing), and
#: a key that holds it behind its first part (pinned as passing). The second
#: member is the code the answer carries, or ``None`` where the command
#: passes. Measured beside what git 2.43.0 writes: the line as typed.
KEY_KIND_ROWS = [
    pytest.param('git commit --allow-empty -m x --trailer "Claude: yes"',
                 "ai_attribution_trailer", id="claude-alone"),
    pytest.param('git commit --allow-empty -m x --trailer "Claude-Code: yes"',
                 "ai_attribution_trailer",
                 id="claude-first-of-a-hyphenated-key"),
    pytest.param('git commit --allow-empty -m x --trailer "Claudes: yes"',
                 None, id="claude-inside-another-word"),
    pytest.param('git commit --allow-empty -m x --trailer "Pair-Claude: yes"',
                 None, id="claude-behind-the-first-part"),
    pytest.param('git commit --allow-empty -m x --trailer "Anthropic: yes"',
                 "ai_attribution_trailer", id="anthropic-alone"),
    pytest.param('git commit --allow-empty -m x '
                 '--trailer "Anthropic-API: yes"',
                 "ai_attribution_trailer",
                 id="anthropic-first-of-a-hyphenated-key"),
    pytest.param('git commit --allow-empty -m x --trailer "Anthropics: yes"',
                 None, id="anthropic-inside-another-word"),
    pytest.param('git commit --allow-empty -m x '
                 '--trailer "Pair-Anthropic: yes"',
                 None, id="anthropic-behind-the-first-part"),
    pytest.param('git commit --allow-empty -m x --trailer "GPT: yes"',
                 "ai_attribution_trailer", id="gpt-alone"),
    pytest.param('git commit --allow-empty -m x --trailer "GPT-4: yes"',
                 "ai_attribution_trailer",
                 id="gpt-first-of-a-hyphenated-key"),
    pytest.param('git commit --allow-empty -m x --trailer "GPTs: yes"',
                 None, id="gpt-inside-another-word"),
    pytest.param('git commit --allow-empty -m x --trailer "Pair-GPT: yes"',
                 None, id="gpt-behind-the-first-part"),
    pytest.param('git commit --allow-empty -m x --trailer "OpenAI: yes"',
                 "ai_attribution_trailer", id="openai-alone"),
    pytest.param('git commit --allow-empty -m x --trailer "OpenAI-CLI: yes"',
                 "ai_attribution_trailer",
                 id="openai-first-of-a-hyphenated-key"),
    pytest.param('git commit --allow-empty -m x --trailer "OpenAIs: yes"',
                 None, id="openai-inside-another-word"),
    pytest.param('git commit --allow-empty -m x '
                 '--trailer "Pair-OpenAI: yes"',
                 None, id="openai-behind-the-first-part"),
    pytest.param('git commit --allow-empty -m x --trailer "Gemini: yes"',
                 "ai_attribution_trailer", id="gemini-alone"),
    pytest.param('git commit --allow-empty -m x --trailer "Gemini-CLI: yes"',
                 "ai_attribution_trailer",
                 id="gemini-first-of-a-hyphenated-key"),
    pytest.param('git commit --allow-empty -m x --trailer "Geminis: yes"',
                 None, id="gemini-inside-another-word"),
    pytest.param('git commit --allow-empty -m x --trailer "Pair-Gemini: yes"',
                 None, id="gemini-behind-the-first-part"),
    pytest.param('git commit --allow-empty -m x '
                 '--trailer "Google-AI: yes"',
                 "ai_attribution_trailer", id="google-ai-alone"),
    pytest.param('git commit --allow-empty -m x '
                 '--trailer "Google-AI-Studio: yes"',
                 "ai_attribution_trailer",
                 id="google-ai-first-of-a-hyphenated-key"),
    pytest.param('git commit --allow-empty -m x '
                 '--trailer "Google-AIs: yes"',
                 None, id="google-ai-inside-another-word"),
    pytest.param('git commit --allow-empty -m x '
                 '--trailer "Pair-Google-AI: yes"',
                 None, id="google-ai-behind-the-first-part"),
    pytest.param('git commit --trailer "Claude: pairing day 2"',
                 "ai_attribution_trailer", id="the-finding-s-own-day-2"),
    pytest.param('git commit --allow-empty -m x --trailer "Claude : yes"',
                 "ai_attribution_trailer",
                 id="a-blank-before-the-separator"),
    pytest.param('git commit --allow-empty -m x --trailer "Claude\t: yes"',
                 "ai_attribution_trailer",
                 id="a-tab-before-the-separator"),
    pytest.param('git commit --allow-empty -m x '
                 '--trailer "Claude-Code : yes"',
                 "ai_attribution_trailer",
                 id="a-hyphenated-key-with-a-blank-before-the-separator"),
]


@pytest.mark.parametrize("caller", ["main", "vsdd-factory:implementer"])
@pytest.mark.parametrize("command,wanted", KEY_KIND_ROWS)
def test_a_trailer_key_that_names_an_ai_tool_is_an_attribution(
        tmp_path, command, wanted, caller):
    """A trailer whose KEY is an AI tool's name — the name alone, or as the
    first part of a hyphenated key, for the names the rule already knows —
    is refused with the rule's own sentence and way out; a key that only
    holds the name inside another word, or behind its first part, passes
    (the finding ORCH-1744, USER row 127). A key whose value carries the
    session family's own link stays the session reading's."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    if wanted is None:
        assert code == 0, verdict
    else:
        assert code == 10, verdict
        assert wanted in verdict, verdict


@pytest.mark.parametrize("caller", ["main", "vsdd-factory:implementer"])
def test_the_session_familys_key_keeps_its_own_reading(tmp_path, caller):
    """The session family reads a key ``claude-session``: a trailer whose
    key is that name and whose value is a session link answers the session
    reading, which the rule refuses today (ORCH-1744: 'where another family
    of the rule already answers a key ... a command the rule refuses today
    stays refused')."""
    code, verdict = _judge(
        tmp_path,
        'git commit --allow-empty -m x '
        '--trailer "claude-session: https://claude.ai/code/session_ABC1"',
        agent=caller)
    assert code == 10, verdict
    assert "ai_attribution_session" in verdict, verdict


@pytest.mark.parametrize("caller", ["main", "vsdd-factory:implementer"])
def test_the_session_familys_key_answers_the_session_reading_alone(
        tmp_path, caller):
    """The claude-session key answers the session reading and no key
    refusal beside it: the exemption in the key's own name test
    (``claude-session`` names the session family, no tool) is what keeps
    the key reading from answering the same trailer with the trailer code
    (the finding ORCH-1744, the session family's own key beside it)."""
    code, verdict = _judge(
        tmp_path,
        'git commit --allow-empty -m x '
        '--trailer "claude-session: https://claude.ai/code/session_ABC1"',
        agent=caller)
    assert code == 10, verdict
    assert "ai_attribution_session" in verdict, verdict
    assert "ai_attribution_trailer" not in verdict, verdict


@pytest.mark.parametrize("caller", ["main", "vsdd-factory:implementer"])
def test_a_key_that_names_an_ai_under_the_calls_set(tmp_path, caller):
    """The key is read as the value is read: under a separator set the call
    itself carries, a key that names an AI tool is refused (the finding
    ORCH-1744, term (3))."""
    code, verdict = _judge(
        tmp_path,
        'git -c trailer.separators=: commit --allow-empty -m x '
        '--trailer "Claude: yes"', agent=caller)
    assert code == 10, verdict
    assert "ai_attribution_trailer" in verdict, verdict


GENERATED_WITH_VALUE_ROWS = [
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Generated-with: Claude <c@example.com>"',
                 "ai_attribution_generated",
                 id="generated-with-an-address-follows"),
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Generated-by: Claude <c@example.com>"',
                 "ai_attribution_generated",
                 id="generated-by-an-address-follows"),
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Generated-with: Claude (pairing day 2)"',
                 "ai_attribution_generated",
                 id="generated-with-a-note-follows"),
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Reviewed-by: Claude <c@example.com>"',
                 "ai_attribution_trailer",
                 id="a-key-the-rule-does-not-know-beside"),
]


@pytest.mark.parametrize("caller", ["main", "vsdd-factory:implementer"])
@pytest.mark.parametrize("command,wanted", GENERATED_WITH_VALUE_ROWS)
def test_a_generated_line_whose_value_begins_with_an_ais_name_is_refused(
        tmp_path, command, wanted, caller):
    """A ``Generated-with`` or ``Generated-by`` key whose value begins with
    an AI's name is refused whatever follows the name, as the same value is
    refused under a key the rule does not know (the finding ORCH-1947),
    whose answer is the whole-value reading's trailer code; a person's twin
    passes."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 10, verdict
    assert wanted in verdict, verdict


@pytest.mark.parametrize("caller", ["main", "vsdd-factory:implementer"])
@pytest.mark.parametrize("command", [
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Generated-with: Jane Doe <j@example.com>"',
                 id="generated-with-a-person"),
    pytest.param('git commit --allow-empty -m x --trailer '
                 '"Generated-by: make docs"',
                 id="generated-by-make-docs"),
])
def test_a_generated_line_a_persons_value_passes(tmp_path, command, caller):
    """A person's value behind the generated keys passes."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 0, verdict


def test_the_calls_set_leaving_a_no_tools_name_keyless_is_read_by_its_beginning(
        tmp_path):
    """A value whose blind split key is the tool's name as the first part of
    a hyphenated key is refused by the key reading itself, the call's
    separator set beside it: ``Claude-2: yes`` under
    ``trailer.separators=#`` is refused with the key reading's own reason
    (the finding ORCH-1744, a key whose leading hyphen parts spell a name
    of the rule's list)."""
    code, verdict = _judge(
        tmp_path,
        'git -c trailer.separators=# commit --allow-empty -m x '
        '--trailer "Claude-2: yes"')
    assert code == 10, verdict
    assert "ai_attribution_trailer" in verdict, verdict
    assert "the trailer's key names an AI tool" in verdict, verdict


@pytest.mark.parametrize("caller", ["main", "vsdd-factory:implementer"])
def test_the_calls_beginning_branch_stands_beside_the_key_reading(
        tmp_path, caller):
    """A value the call's set leaves keyless whose beginning names an AI and
    whose key the key reading cannot judge — the reader hands the ANSI-C
    word, so the blind token is no key run of git's — is the beginning
    branch's own answer under the call's set: ``$'Claude : day 9'`` under
    ``trailer.separators=#`` is refused with the beginning reading's own
    reason, the row co-final-product-256-C2-1-carried-whole-judgment-off
    holding through this test beside the key reading (the finding
    ORCH-1744)."""
    code, verdict = _judge(
        tmp_path,
        "git -c trailer.separators=# commit --allow-empty -m x "
        "--trailer $'Claude : day 9'", agent=caller)
    assert code == 10, verdict
    assert "its beginning was read" in verdict, verdict


# --- the ruled texts of the pass (co-final-product-355-r2) -------------------

SEPARATOR_CELLS = [
    pytest.param("-c trailer.separators=:#", "#", id="pHash"),
    pytest.param("-c trailer.separators=:9", "9", id="p9c"),
    pytest.param("-c trailer.separators=9", "9", id="p9"),
    pytest.param("-c trailer.separators=%:", "%", id="pPct"),
    pytest.param("-c trailer.separators=:é", "é", id="pMb"),
    pytest.param("-c trailer.separators=:# -c trailer.separators=:9",
                 "9", id="pTwo"),
]


def _under_cell(command: str, words: str, char: str, typing: str) -> str:
    """The row laid under the kept separator cell: the cell's words between
    ``git`` and ``commit``, the row's own separator colon kept in typing
    (a) and replaced by the cell's own character that is no colon in
    typing (b) — the kept grid's own way of typing a value under a cell."""
    bare = command.split(" ", 1)[1]
    laid = f"git {words} {bare}"
    if typing == "b":
        marker = laid.index('--trailer "') + len('--trailer "')
        at = laid.index(":", marker)
        laid = laid[:at] + char + laid[at + 1:]
    return laid


RULED_KEY_TEXTS = [
    pytest.param(
        _under_cell(row.values[0], cell.values[0], cell.values[1], typing),
        row.values[1],
        id=f"{row.id}-{cell.id}-{typing}")
    for row in KEY_KIND_ROWS
    for cell in SEPARATOR_CELLS
    for typing in ("a", "b")
]


@pytest.mark.parametrize("caller", ["main", "vsdd-factory:implementer"])
@pytest.mark.parametrize("command,wanted", RULED_KEY_TEXTS)
def test_the_key_under_the_set_the_command_itself_carries(
        tmp_path, command, wanted, caller):
    """The key under the set the command itself carries (the finding
    ORCH-2337, the ruling of co-final-product-355-r2): the 28 rows of
    ``KEY_KIND_ROWS`` under the six kept separator cells, in the two
    typings — 336 commands, made by the comprehension above and no other
    text. A row that names a code with no set is refused under every cell
    in both typings; a row that names ``None`` with no set passes under
    every cell in both typings, as measured. Measured on the mark
    ``since`` (2026-12-10): in typing (a) 16 refused and 12 passing under
    every cell; in typing (b) 8 refused and 20 passing under p9c, p9, pMb
    and pTwo, 14 refused and 14 passing under pHash and pPct — the two
    counts read on the mark by this test."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    if wanted is None:
        assert code == 0, verdict
        return
    assert code == 10, verdict
    assert "ai_attribution_trailer" in verdict, verdict


@pytest.mark.parametrize("caller", ["main", "vsdd-factory:implementer"])
@pytest.mark.parametrize("command,wanted", [
    pytest.param("git commit --allow-empty -m x --trailer "
                 "\"Co-authored-by=Claude's <c@example.com>\"",
                 "ai_attribution_coauthor", id="T3"),
    pytest.param("git commit --allow-empty -m x --trailer "
                 "\"Reviewed-by: Claude's <c@example.com>\"",
                 "ai_attribution_trailer", id="T4"),
    pytest.param("git commit --allow-empty -m x --trailer "
                 "\"Reviewed-by: Jane's <j@example.com>\"", None, id="C3"),
])
def test_a_quote_mark_directly_behind_the_name_leaves_a_name(
        tmp_path, command, wanted, caller):
    """A quote mark directly behind the AI's name and a letter behind the
    quote: the name is read behind dropped quoting as the value is, and it
    ends before a character that is no letter or digit — the texts are
    refused as the base refuses them, and the person's value passes (the
    ruled texts of the pass, co-final-product-355-r2)."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    if wanted is None:
        assert code == 0, verdict
        return
    assert code == 10, verdict
    assert wanted in verdict, verdict


# --- a blank wider than git's own before the separator (355-r3-C1-1) ---------

_WIDER_BLANK_SLIP_ROWS = ("ORCH-1710-SLIP-isspace", "ORCH-1710-SLIP-s")


def _texts_of_the_wider_blank_rows():
    """The rows of ``SPELLING_ROWS`` that the table's rows on a blank wider
    than git's own name, read out of the table beside this file and never
    typed here: every row of ``fix_commit_trailer_spellings_breaks.json``
    whose ``old`` is the trailer splitter's blank clause and whose break adds
    to that clause one character that ``str.strip()`` drops (rows
    ``ORCH-1710-B-*``), and the two rows ``ORCH-1710-SLIP-isspace`` and
    ``ORCH-1710-SLIP-s``. Each test id such a row names holds the id of one
    row of ``SPELLING_ROWS``; that row's command is the text."""
    table = json.loads(
        Path(__file__).with_name("fix_commit_trailer_spellings_breaks.json")
        .read_text(encoding="utf-8"))
    clause = next(row["old"] for row in table
                  if row["id"] == _WIDER_BLANK_SLIP_ROWS[0])
    by_id = {row.id: row for row in SPELLING_ROWS}
    named = {}
    for row in table:
        if row["old"] != clause:
            continue
        if row["id"].startswith("ORCH-1710-B-"):
            # the one character the row's break adds to the blank clause,
            # read out of the row's own `new`
            added = [
                node.value
                for node in ast.walk(ast.parse(row["new"].strip() + "\n    pass"))
                if isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and node.value not in (" ", "\t")
            ]
            if len(added) != 1 or added[0].strip():
                continue
        elif row["id"] not in _WIDER_BLANK_SLIP_ROWS:
            continue
        for test in row["tests"]:
            inner = test[test.index("[") + 1:-1]
            for caller in ("vsdd-factory:implementer", "main"):
                if inner.endswith("-" + caller):
                    inner = inner[:-len(caller) - 1]
                    break
            named[inner] = by_id[inner]
    return [pytest.param(row.values[0], id=row.id) for row in named.values()]


@pytest.mark.parametrize("caller", ["main", "vsdd-factory:implementer"])
@pytest.mark.parametrize("command", _texts_of_the_wider_blank_rows())
def test_a_wider_blank_before_the_separator_is_read_by_the_beginning(
        tmp_path, command, caller):
    """A value that begins with an AI's name, then holds one blank that
    ``str.strip()`` drops and git's own blank set (a blank and a tab) does
    not hold, then the colon or the equals sign, holds no key git reads:
    the key reading does not answer it, and the beginning reading refuses
    it with its own sentence, as on the unit's base (the finding ORCH-2337,
    (P1)(d) of the ruling of co-final-product-355-r3; the entry
    co-final-product-355-r3-C1-1). The texts are the rows of
    ``SPELLING_ROWS`` that the table's rows on a wider blank name, read out
    of the table and never typed here. Three arms of the key reading's head
    comparison each turn this test red when broken alone, each a row of the
    table: the head scan's equals sign, the lower-casing of the head and
    the strip of the head before it is compared. The fourth arm, the
    comparison that tells the default split's answer from a split under a
    set, is held by no test of this file: no ruled text decides it, and it
    is named for after 1.0."""
    code, verdict = _judge(tmp_path, command, agent=caller)
    assert code == 10, verdict
    assert "the value's key is divided by no reading of git's" in verdict, verdict
    assert "the trailer's key names an AI tool" not in verdict, verdict
