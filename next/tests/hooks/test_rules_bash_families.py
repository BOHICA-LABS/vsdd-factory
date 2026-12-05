"""The command families (plan wave-3 rules-bash 7, ``Tf``): the
classification of 3.1 by hand from the table's sentences, the ties of
section 4, and ``granted``'s contract. Each break runs beside its proof.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

from vsdd.hooks import families as FM
from vsdd.hooks import gitcmd, shell
from vsdd.hooks.policy import PolicyInvalid


def _family(text: str):
    command = shell.parse(text, "/tmp")
    segment = command.segments[0]
    return FM.family(segment)


@pytest.mark.parametrize("text,expected", [
    # the listing forms and the name forms, by hand from the table (plan 7)
    ("git branch -a", "git-read"),
    ("git branch t", "git-other"),
    ("git tag", "git-read"),
    ("git tag v1", "git-other"),
    ("git tag -n5", "git-read"),
    ("git stash list", "git-read"),
    ("git stash", "git-other"),
    ("git worktree list", "git-read"),
    ("git worktree add x", "git-worktree"),
    ("git worktree move a b", "git-other"),
    ("git restore a", "git-commit"),
    ("git checkout a", "git-other"),
    ("git status --short", "git-read"),
    ("git show --stat HEAD", "git-read"),
    # the valued listing options take the next word (the finding
    # WR-rules-bash-3): git takes a commit there, never a name
    ("git branch --contains HEAD", "git-read"),
    ("git branch --no-merged develop", "git-read"),
    ("git branch --merged develop", "git-read"),
    ("git branch --points-at HEAD", "git-read"),
    ("git branch --merged=develop", "git-read"),
    ("git tag --contains HEAD", "git-read"),
    # stash's subcommand is the word right after the verb
    ("git stash -m list", "git-other"),
    ("git stash -m msg", "git-other"),
    # the read forms (the finding WR-rules-bash-4), each beside its write
    # twin as git-other
    ("git config --get remote.origin.url", "git-read"),
    ("git config --get-all core.autocrlf", "git-read"),
    ("git config --list", "git-read"),
    ("git config --get-regexp alias", "git-read"),
    ("git config --get-color color.diff.new", "git-read"),
    ("git config --get-colorbool color.ui", "git-read"),
    # the read option answers before the operands are counted: every
    # --get* form with its second operand is a read too (the findings
    # WR-rules-bash-4 and WR-rules-bash-C1-1)
    ("git config --get-color color.diff.new green", "git-read"),
    ("git config --get-colorbool color.ui true", "git-read"),
    ("git config --get-regexp remote origin", "git-read"),
    ("git config --get remote.origin.fetch heads", "git-read"),
    ("git config --get-urlmatch http.sslverify https://github.com",
     "git-read"),
    ("git config --bool core.bare", "git-read"),
    ("git config --type=bool core.bare", "git-read"),
    ("git config --file .gitmodules --get-regexp path", "git-read"),
    ("git config get remote.origin.url", "git-read"),
    ("git config list", "git-read"),
    ("git config user.name", "git-read"),
    ("git config core.autocrlf", "git-read"),
    ("git config user.name Jane", "git-other"),
    ("git config remote.origin.url x", "git-other"),
    ("git config --add x y", "git-other"),
    ("git config set core.pager 'cat .env'", "git-other"),
    ("git config unset core.pager", "git-other"),
    ("git config rename-section a b", "git-other"),
    ("git config --unset-all core.pager", "git-other"),
    ("git reflog -5", "git-read"),
    ("git reflog show", "git-read"),
    ("git reflog expire --expire=now", "git-other"),
    ("git symbolic-ref --short HEAD", "git-read"),
    ("git symbolic-ref HEAD refs/heads/t", "git-other"),
    ("git for-each-ref", "git-read"),
    ("git show-ref", "git-read"),
    ("git name-rev HEAD", "git-read"),
    ("git check-ignore -v target", "git-read"),
    ("git check-attr text src", "git-read"),
    ("git diff-tree -r HEAD", "git-read"),
    ("git diff-index HEAD", "git-read"),
    ("git diff-files", "git-read"),
    ("git count-objects -v", "git-read"),
    ("git cherry -v develop", "git-read"),
    ("git whatchanged -1", "git-read"),
    ("git var", "git-read"),
    ("git help log", "git-read"),
    # a redirected verb is git-other, never by its verb (the finding
    # WR-rules-bash-16)
    ("git -c push.default=x push", "git-other"),
    ("git -c alias.st=status log", "git-other"),
    # a non-redirecting command-valued key leaves the verb's own family; the
    # value's segments are judged beside it (the finding WR-rules-bash-5)
    ("git -c difftool.x.cmd='git push origin x' log", "git-read"),
    # why options comes before the redirection: by the verb
    ("git -c push.default=x push --bogus", "git-push"),
    ("git push --bogus", "git-push"),  # why options: the verb decides
    ("ci", None),  # an alias is no verb the reader answers
    ("git $V status", None),  # why expansion: unread
    # the host tool's rows
    ("gh pr view 12", "git-read"),
    ("gh pr list", "git-read"),
    ("gh pr create --title t", "gh-pr"),
    ("gh pr merge 12", "gh-pr"),
    ("gh auth status", "git-read"),
    ("gh api x", "git-other"),
    ("gh repo delete o", "git-other"),
    ("ls -la", None),
])
def test_family_examples(text, expected):
    assert _family(text) == expected, text


def test_send_pack_is_push():
    """D3: ``send-pack`` is a push; the spike runner holds ``git-other`` and
    must not push."""
    assert _family("git send-pack o") == "git-push"
    assert "send-pack" in FM.VERBS["git-push"]


def test_git_read_is_the_readers_list():
    """``git-read`` is gitcmd's one list, read and not retyped (plan 3.1)."""
    assert FM.VERBS["git-read"] == tuple(sorted(gitcmd.READ_VERBS))


def test_ties(tmp_path):
    """Section 4's ties: every family a wall row names, and every family of
    the host module's tables, is one of ``FAMILIES``; ``AA``'s family of each
    git verb is ``family``'s answer."""
    walls = tomllib.loads(
        Path("plugins/vsdd-factory/py/vsdd/policy/walls.toml")
        .read_text(encoding="utf-8"))
    for name, row in walls.items():
        if not isinstance(row, dict):
            continue
        commands = row.get("commands")
        if isinstance(commands, list):
            for family_name in commands:
                assert family_name == "*" or family_name in FM.FAMILIES, (
                    name, family_name)
    host = FM.host()
    for _words, family_name in host.FAMILY_ARGV:
        if isinstance(family_name, str):
            assert family_name in FM.FAMILIES, family_name
    from vsdd.rules.auto_allow import FAMILY

    for verb, family_name in FAMILY.items():
        text = f"git {verb}"
        if verb in ("status", "diff", "log"):
            assert family_name == _family(text), verb
        assert family_name in FM.FAMILIES, verb


def test_granted():
    """``granted``'s contract: absent grants nothing; a list with the family
    or ``*`` grants; another value raises ``PolicyInvalid`` (plan 3.1)."""
    assert FM.granted({}, "git-read") is False

    class _Row(dict):
        pass

    assert FM.granted(_Row(commands=["git-read"]), "git-read") is True
    assert FM.granted(_Row(commands=["git-commit"]), "git-read") is False
    assert FM.granted(_Row(commands=["*"]), "git-other") is True
    with pytest.raises(PolicyInvalid):
        FM.granted(_Row(commands="git-read"), "git-read")


# --- the breaks ---------------------------------------------------------------------


def test_break_drop_listing():
    """Break: dropping ``LISTING`` turns a listing form away from
    ``git-read`` — the examples fail."""
    saved = dict(FM.LISTING)
    try:
        FM.LISTING.clear()
        assert _family("git branch -a") != "git-read"
        assert _family("git stash list") != "git-read"
    finally:
        FM.LISTING.update(saved)
    assert _family("git branch -a") == "git-read"


def test_break_classify_unread_verb():
    """Break: classifying an unread verb (why ``expansion``) would hand a
    permit to a call the reader cannot read; the family is ``None``."""
    assert _family("git $V status") is None


def test_break_lone_key_counted_as_write(monkeypatch):
    """Break: counting a lone key as a write (the inversion of the finding
    WR-rules-bash-5's first fix) sends the main session's config reads to
    ``git-other`` — the readings of WR-rules-bash-4 and WR-rules-bash-C1-1
    fail with it."""
    saved = gitcmd.config_form

    def broken(words):
        form, key = saved(words)
        if form == "read":
            return ("write", "broken.lone.key")
        return (form, key)

    monkeypatch.setattr(gitcmd, "config_form", broken)
    assert _family("git config remote.origin.url") == "git-other"
    assert _family("git config --get-regexp alias") == "git-other"
    monkeypatch.undo()
    assert _family("git config remote.origin.url") == "git-read"


def test_break_grant_when_absent(monkeypatch):
    """Break: granting when ``commands`` is absent would hand every family
    to a row that holds none; ``granted`` answers False."""
    assert FM.granted({}, "git-read") is False


def test_argv_match_fault_rises_and_family_handles(monkeypatch):
    """A fault in a table row rises past :func:`FM.argv_match` — the matcher
    holds no handler of its own — and :func:`FM.family` holds the module's
    one, answering ``None`` for the segment, while a healthy row's answer
    still flows (the finding WR-rules-bash-22). Break: a handler inside
    ``argv_match`` swallows the fault, and nothing rises any more."""

    class _Boom:
        def __getitem__(self, index):
            raise RuntimeError("row fault")

        def __len__(self):
            return 2

    segment = shell.parse("gh repo list", "/tmp").segments[0]
    with pytest.raises(RuntimeError):
        FM.argv_match([_Boom()], segment)

    class _BrokenHost:
        FAMILY_ARGV = [_Boom()]

    monkeypatch.setattr(FM, "host", lambda: _BrokenHost)
    assert FM.family(segment) is None

    class _HealthyHost:
        FAMILY_ARGV = ((("gh", "pr", "view"), "git-read"),)

    monkeypatch.setattr(FM, "host", lambda: _HealthyHost)
    healthy = shell.parse("gh pr view 12", "/tmp").segments[0]
    assert FM.family(healthy) == "git-read"
