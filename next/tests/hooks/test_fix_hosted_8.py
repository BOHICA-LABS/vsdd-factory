"""The reader's tables of separate-value options held against the newest git
known (ORCH-499, the round fix-hosted-8).

The fixtures under ``tests/hooks/fixtures/gitcmd/`` are byte-for-byte copies
of `git <sub> -h` of git version 2.56.1 — the hosted ubuntu legs' git — taken
on 2026-12-05 in an empty repository: push, send-pack, checkout, switch and
rebase, one file per subcommand of ``gitcmd.VALUE_OPTIONS``, named
``git-2.56.1-<sub>-h.txt``. Every value option such a help line shows — a
``<value>`` or an ``(a|b)`` argument after it, read by the parser the landed
test ``test_rebase_value_options_track_the_installed_git`` has — must be in
its subcommand's row, so an older installed git (this worker's 2.43.0) no
longer hides a gap the hosted legs read red. An option whose help line
prints its value attached only — ``--opt[=<arg>]`` — takes no word of its
own and is not asked of the table. The landed installed-git test stays the
tripwire on a git newer than the fixture."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from tests.hooks import rule_projects
from tests.hooks.runner_helpers import run_hook
from tests.hooks.test_runner import base_env
from vsdd.hooks import gitcmd

#: The git whose saved help the fixtures hold, and the day it was taken: the
#: hosted ubuntu legs' image (its VERSION.txt reads ``git version 2.56.1``).
VERSION = "2.56.1"

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "gitcmd"


def value_options_of(help_text: str) -> set[str]:
    """The options the help shows with a value of their own: the parser of
    the landed test ``test_rebase_value_options_track_the_installed_git``,
    taken whole (the landed test is not edited)."""
    found = set()
    for line in help_text.splitlines():
        tokens = line.split()
        for position, token in enumerate(tokens[:-1]):
            option = token.rstrip(",")
            if option.startswith("--[no-]"):
                option = "--" + option[len("--[no-]"):]
            if not re.fullmatch(r"--[\w-]+|-\w", option):
                continue
            following = tokens[position + 1]
            if following.startswith("<") or following.startswith("("):
                found.add(option)
    return found


def fixture_of(sub: str) -> Path:
    return FIXTURES / f"git-{VERSION}-{sub}-h.txt"


def test_every_subcommand_has_a_fixture_and_every_fixture_a_subcommand():
    """A row without a fixture stands unheld, and a fixture without a row
    holds nothing: the two walks name the same subcommands, and every
    fixture's name carries the version it was taken from."""
    subs = set(gitcmd.VALUE_OPTIONS)
    named = {}
    for path in sorted(FIXTURES.glob("git-*-h.txt")):
        match = re.fullmatch(r"git-(\d+(?:\.\d+)*)-(.+)-h", path.stem)
        assert match, f"a fixture whose name carries no version: {path.name}"
        named[match.group(2)] = match.group(1)
    missing = subs - set(named)
    assert not missing, (
        f"no fixture of git {VERSION} for {sorted(missing)}: every "
        "subcommand of gitcmd.VALUE_OPTIONS is held against the saved help, "
        "so a new row cannot stand unheld")
    strangers = set(named) - subs
    assert not strangers, (
        f"fixtures of git {VERSION} for subcommands the table does not "
        f"hold: {sorted(strangers)}")
    wrong = {sub: got for sub, got in named.items() if got != VERSION}
    assert not wrong, (
        f"these fixtures were not taken from git {VERSION}: {wrong}")


@pytest.mark.parametrize("sub", sorted(gitcmd.VALUE_OPTIONS))
def test_the_saved_help_of_the_newest_git_holds_the_row(sub):
    """Every value option `git <sub> -h` of git 2.56.1 shows — the hosted
    ubuntu legs' git — is one of the reader's row for ``sub``, so the
    installed git's age hides no gap (ORCH-499: the worker's git 2.43.0
    showed none of the red the hosted leg read)."""
    path = fixture_of(sub)
    assert path.exists(), (
        f"no saved help of git {VERSION} for {sub}: expected {path.name}, "
        "taken from `git <sub> -h` of git version 2.56.1 in an empty "
        "repository, the hosted ubuntu legs' git, on 2026-12-05")
    found = value_options_of(path.read_text(encoding="utf-8"))
    assert found, f"the parser read no value option out of {path.name}"
    missing = sorted(found - set(gitcmd.VALUE_OPTIONS[sub]))
    assert not missing, (
        f"`git {sub} -h` of git {VERSION} shows value options the reader's "
        f"table lacks: {missing}")


def test_an_option_whose_value_rides_attached_only_is_not_asked():
    """Checkout's help line ``--[no-]recurse-submodules[=<checkout>]``
    prints its value attached only: the option consumes no word of its own,
    so the row is right to leave it out, and the fixture's parser asks it
    of no row."""
    text = fixture_of("checkout").read_text(encoding="utf-8")
    assert "--[no-]recurse-submodules[=<checkout>]" in text, (
        f"the fixture of git {VERSION} lost the attached-only line the case "
        "stands on")
    assert "--recurse-submodules" not in gitcmd.VALUE_OPTIONS["checkout"], (
        "an option printed --opt[=<arg>] takes no separate word and does "
        "not belong in the row")


# --- the attribution check reads a rebase's --trailer values -----------------------
#
# The round's second finding (fix-hosted-8-C1-1): with --trailer a plain option
# of a rebase (ORCH-499's rows), an AI co-author trailer written by
# `git rebase <base> --trailer` passed every rule, because the attribution
# check read a commit, a merge, a tag and a note only. The trailer is read —
# the trailer alone: a rebase's `-m` is `--merge` and is never read as a
# message, and no file option of a rebase carries a message. Judged through
# the real hook with the whole registry, as the main session from the story
# worktree, by the story project the merge guard's tests use; nothing runs
# against a repository that matters (a git call with a trailer is judged, not
# executed).

_COAUTHOR = "Co-authored-by: Claude <noreply@anthropic.com>"

_ADVISE_CONFIG = "\n[hooks.rules.bash-git]\nattribution = 'advise'\n"
_OFF_CONFIG = "\n[hooks.rules.bash-git]\nattribution = 'off'\n"


def _judge(tmp_path, command: str, config: str = ""):
    """The command through the real hook with the whole registry, judged as
    the main session from the story worktree; ``(code, verdict text)``."""
    project = rule_projects.story_project(tmp_path)
    if config:
        path = project.root / ".factory" / "factory.toml"
        path.write_text(path.read_text(encoding="utf-8") + config, encoding="utf-8")
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "session_id": "sess-fix-hosted-8",
        "agent_type": "main",
        "cwd": str(project.worktree),
        "tool_input": {"command": command},
    }
    code, out, err = run_hook(payload, "gate", env=base_env(project.root))
    # a block lands on the runner's stderr, an advice on its stdout
    return code, err + out


@pytest.mark.parametrize("command", [
    pytest.param(f'git rebase develop --trailer "{_COAUTHOR}"', id="separate"),
    pytest.param(f'git rebase develop --trailer="{_COAUTHOR}"', id="attached"),
    pytest.param('git rebase develop --trailer "Generated with Claude Code"',
                 id="generated"),
    # --trailer written right after the rebase's -m, in the four spellings
    # the reader's free-text pairing used to lose: -m is --merge and takes no
    # value, so the free-text table ate the trailer as -m's value and no
    # verdict answered. The check pairs a rebase by the verb's own value
    # table, where --trailer is and -m is not (fix-hosted-8-C1-1, round 2).
    pytest.param(f'git rebase -m --trailer "{_COAUTHOR}" develop',
                 id="merge-flag-separate"),
    pytest.param(f'git rebase -m --trailer="{_COAUTHOR}" develop',
                 id="merge-flag-attached"),
    pytest.param(f'git rebase -im --trailer "{_COAUTHOR}" develop',
                 id="merge-flag-bundled"),
    pytest.param(f'git rebase develop -m --trailer "{_COAUTHOR}"',
                 id="merge-flag-after-upstream"),
])
def test_a_rebases_trailer_is_judged_by_the_attribution_check(tmp_path, command):
    """A rebase whose ``--trailer`` carries an AI attribution line is refused
    by the pattern's own code, as a commit's trailer is — the ``--trailer``
    written right after the rebase's ``-m`` included
    (fix-hosted-8-C1-1)."""
    code, verdict = _judge(tmp_path, command)
    assert code == 10, verdict
    assert "ai_attribution_" in verdict, verdict


# --- a rebase that carries a trailer is refused (ORCH-540, round 3) ----------------
#
# The ruling: no spelling of `git rebase` that writes an AI co-author trailer
# may pass where every rebase with a trailer was refused before the unit. Git
# writes a rebase's trailer in forms the check cannot all read — a variable,
# `=` for `:`, a trailer key given by configuration — and in a substitution's
# interior the quoted value is split at its blanks, so the patterns never meet
# the name. One clause answers, whatever the `attribution` key says: every
# rebase that carries `--trailer` is refused `rebase_trailer`, by the option
# word alone — in an interior a value that begins with a newline or an
# operator ends its segment, and the pairs read nothing where the word still
# stands — in every segment the walk gives.

@pytest.mark.parametrize("command", [
    pytest.param('git rebase develop --trailer "Reviewed-by: a"', id="reviewed"),
    pytest.param('git rebase develop --trailer="Reviewed-by: a"', id="attached"),
    pytest.param('git rebase develop --trailer '
                 '"Co-authored-by: Jane Doe <jane@example.com>"', id="person"),
    pytest.param('git rebase develop --trailer "$T"', id="variable"),
    pytest.param('git rebase develop --trailer '
                 '"Co-authored-by=Claude <c@example.com>"', id="equals"),
    pytest.param('git -c trailer.co.key=Co-authored-by rebase develop '
                 '--trailer "co: Claude <c@example.com>"', id="configured"),
    pytest.param(f'(git rebase develop --trailer "{_COAUTHOR}")', id="interior"),
    # the interior's reader splits a quoted word at a newline and at the
    # operators ; & | #: a value that begins with one of them ends its
    # segment and leaves --trailer standing last with no value, where the
    # pairs read nothing — the option word is what the clause reads
    pytest.param('(git rebase develop --trailer '
                 '"\nCo-authored-by: Claude <noreply@anthropic.com>")',
                 id="interior-newline"),
    pytest.param('(git rebase develop --trailer '
                 '";Co-authored-by: Claude <noreply@anthropic.com>")',
                 id="interior-semicolon"),
    # any position: between the rebase's -m and the upstream, and the option
    # written twice with one value unread
    pytest.param('git rebase -m --trailer "Reviewed-by: a" develop',
                 id="merge-flag-between"),
    pytest.param('git rebase develop --trailer "Reviewed-by: a" --trailer "$X"',
                 id="twice"),
    # the option word with no value after it: git refuses it, and the base
    # refused it
    pytest.param('git rebase develop --trailer', id="no-value"),
    # a `--` written as the value of a separate-value option (--exec, -X) is
    # that option's value, and git reads a later --trailer in option position
    # and writes the trailer — the words before the first `--` do not hold it
    # (ORCH-574); and -S is no option of the rebase row: the reader finds the
    # call not plain, where the word still stands and the clause must ask it
    pytest.param('git rebase --exec -- develop --trailer "$T"', id="exec-double-dash"),
    pytest.param('git rebase -X -- develop --trailer '
                 '"Co-authored-by=Claude <c@example.com>"', id="strategy-double-dash"),
    pytest.param('git rebase -S develop --trailer "Reviewed-by: a"', id="gpg-sign"),
])
def test_a_rebase_that_carries_a_trailer_is_refused(tmp_path, command):
    """Every rebase that carries ``--trailer`` is refused, whatever the value
    reads (ORCH-540): a clean trailer, the attached form, a person's name, a
    variable, the ``=`` spelling, a trailer key given by configuration, the
    call inside a parenthesized interior, an interior whose value the reader
    cannot pair (it begins with a newline or an operator, so the option word
    stands last with no value), the trailer between ``-m`` and the upstream,
    the option written twice with one value unread, the bare option word, a
    ``--trailer`` hidden behind a ``--`` that is a separate-value option's
    value, and one behind a ``-S`` the verb's row does not know (ORCH-574)
    — the base refused every rebase with a trailer, and the ruling puts them
    all behind ``rebase_trailer`` again."""
    code, verdict = _judge(tmp_path, command)
    assert code == 10, verdict
    assert "rebase_trailer" in verdict, verdict


def test_the_ai_trailer_answers_both_codes(tmp_path):
    """The AI co-author trailer of a rebase answers with both codes: the
    refusal of the trailer and the attribution pattern's own, read from the
    value as the second round reads it (ORCH-540)."""
    code, verdict = _judge(tmp_path, f'git rebase develop --trailer "{_COAUTHOR}"')
    assert code == 10, verdict
    assert "rebase_trailer" in verdict, verdict
    assert "ai_attribution_coauthor" in verdict, verdict


@pytest.mark.parametrize("command", [
    pytest.param("git rebase -m develop", id="merge-flag"),
    pytest.param("git rebase develop", id="bare"),
    # a rebase's -m is --merge and the word after it is not a message for
    # git: the check reads no message out of it, so this passes
    pytest.param(f'git rebase -m "{_COAUTHOR}"', id="flag-never-read"),
])
def test_a_rebase_that_names_no_ai_passes(tmp_path, command):
    """A rebase that carries no ``--trailer`` holds no attribution code, and
    a rebase's ``-m`` is never read as a message (fix-hosted-8-C1-1). The
    read walls' git wall refuses a rebase onto the named branch — the ruled
    cost of the holdout's wall, the pair moved to the refused side by
    (R14) of the round fix-holdout-git-wall-r3 (ORCH-869), where the ruling
    (R7) leaves a named upstream refused — and no attribution pattern
    answers here."""
    code, verdict = _judge(tmp_path, command)
    assert code == 10, verdict
    assert "read-walls/class_denied" in verdict, verdict
    assert "ai_attribution" not in verdict, verdict


def test_the_continue_under_way_stays_the_merge_guards(tmp_path):
    """A rebase under way, carried by no trailer, is answered as before:
    the merge guard judges it from the rebase state of the place, and the
    trailer's clause says nothing here (ORCH-540)."""
    code, verdict = _judge(tmp_path, "git rebase --continue")
    assert code == 10, verdict
    assert "integrate_on_guarded" in verdict, verdict
    assert "rebase_trailer" not in verdict, verdict


def test_the_coauthor_rebase_at_the_advise_strength(tmp_path):
    """At ``attribution = advise`` the trailer's refusal does not follow the
    key: the rebase is still blocked, by ``rebase_trailer`` — the clause is
    not the attribution check's, so it answers whatever ``attribution``
    says (ORCH-540). The runner prints the blocks only, so the pattern's
    advice, an Advise beside the block, rides beneath it."""
    code, verdict = _judge(tmp_path, f'git rebase develop --trailer "{_COAUTHOR}"',
                           config=_ADVISE_CONFIG)
    assert code == 10, verdict
    assert "rebase_trailer" in verdict, verdict


def test_the_coauthor_rebase_at_the_off_strength(tmp_path):
    """At ``attribution = off`` the attribution check reads nothing of a
    rebase, and the trailer's refusal still answers: the clause does not
    follow the key (ORCH-540)."""
    code, verdict = _judge(tmp_path, f'git rebase develop --trailer "{_COAUTHOR}"',
                           config=_OFF_CONFIG)
    assert code == 10, verdict
    assert "rebase_trailer" in verdict, verdict
    assert "ai_attribution_" not in verdict, verdict


def test_the_guarded_rebase_stays_the_merge_guards(tmp_path):
    """A rebase that rewrites the guarded branch is refused where it always
    was, and the trailer's refusal answers beside the guard's: from the
    root, on develop, both codes read (ORCH-540)."""
    project = rule_projects.story_project(tmp_path)
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "session_id": "sess-fix-hosted-8",
        "agent_type": "main",
        "cwd": str(project.root),
        "tool_input": {"command": f'git rebase story/{project.story} develop '
                                  '--trailer "Reviewed-by: a"'},
    }
    code, out, err = run_hook(payload, "gate", env=base_env(project.root))
    verdict = err + out
    assert code == 10, verdict
    assert "integrate_on_guarded" in verdict, verdict
    assert "rebase_trailer" in verdict, verdict


def test_the_control_commit_stays_refused(tmp_path):
    """The four verbs are read exactly as they were: a commit whose
    ``--trailer`` carries the co-author line is refused, from the story
    worktree where a plain commit passes."""
    code, verdict = _judge(tmp_path,
                           f'git commit --allow-empty -m x --trailer "{_COAUTHOR}"')
    assert code == 10, verdict
    assert "ai_attribution_coauthor" in verdict, verdict
