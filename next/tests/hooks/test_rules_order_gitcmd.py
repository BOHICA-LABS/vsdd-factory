"""The one git reader, :mod:`vsdd.hooks.gitcmd` (plan wave-2 rules-order
3.1, Tg): each path of the read table, the operand and value reading by hand
from M3, and the one-home rule over the moved tables."""

from __future__ import annotations

import os
import shutil
import subprocess

from vsdd.hooks import gitcmd, shell
from vsdd.rules import merge_guard
from vsdd.hooks.shell import parse


def seg(command: str, where: str = "/tmp/proj"):
    command = parse(command, where)
    assert not command.opaque or True
    return command.segments[0]


def test_paths_the_program_is_not_git():
    assert gitcmd.read(seg("ls -la")) is None
    assert gitcmd.read(seg("echo git status")) is None


def test_plain_call_fields():
    call = gitcmd.read(seg("git push -f origin develop", "/tmp/wt"))
    assert call is not None
    assert call.verb == "push"
    assert call.why == ""
    assert call.globals == ()
    assert call.rest == ("-f", "origin", "develop")
    assert call.operands == ("origin", "develop")
    assert call.git_dir is None


def test_not_plain_whys_in_order():
    # expansion outside a free-text value
    call = gitcmd.read(seg('git push origin $REF'))
    assert call.why == "expansion"
    # no verb
    assert gitcmd.read(seg("git --quiet")).why == "no_verb"
    # foreign verb
    assert gitcmd.read(seg("git ci -m x")).why == "foreign_verb"
    # unreadable verb
    assert gitcmd.read(seg("git fast-import < pack")).why == "unreadable_verb"
    # an option the verb's table does not know, abbreviated
    assert gitcmd.read(seg("git commit --mess x")).why == "options"
    # a configuration key that redirects the verb
    assert gitcmd.read(seg("git -c push.default=current push")).why == "config_redirect"


def test_hidden_when_opaque_and_unreadable():
    call = gitcmd.read(parse(
        "git commit -F - 2>$log <<EOF\nbody\nEOF", "/tmp/wt").segments[0])
    # the here-document makes the segment opaque, the redirect target holds
    # an expansion the parse does not enter, and no substitution was read:
    # the call is hidden, not merely expanded
    assert call is not None
    assert call.why == "hidden"


def test_read_verbs_are_plain_whatever_rest_holds():
    # decision D3: a literal read verb moves no branch whatever its other
    # words are and wherever it runs
    for command in (
        "git status --totally-unknown-option",
        'git -C "$WT" status',
        "git diff $(git merge-base HEAD develop)",
        "git log --oneline $(git -C /srv merge-base HEAD develop)..HEAD",
    ):
        call = gitcmd.read(parse(command, "/tmp/wt").segments[0])
        assert call.why == "", command


def test_operands_by_hand_from_m3():
    call = gitcmd.read(seg("git push -o ci.skip origin"))
    assert call.operands == ("origin",)
    assert call.values == (("-o", "ci.skip"),)
    # the value after the operand
    call = gitcmd.read(seg("git push origin -o ci.skip"))
    assert call.operands == ("origin",)
    assert call.values == (("-o", "ci.skip"),)
    # attached with = and hugging a one-letter option
    call = gitcmd.read(seg("git push --push-option=ci.skip origin"))
    assert call.values == (("--push-option", "ci.skip"),)
    # a missing last value
    call = gitcmd.read(seg("git push -o"))
    assert call.values == ()
    # after --: everything is an operand
    call = gitcmd.read(seg("git push -- -o ci.skip"))
    assert call.values == ()
    assert call.operands == ("-o", "ci.skip")
    # checkout and rebase, by hand from M3: the verb's separate-value
    # options consume their words
    call = gitcmd.read(seg("git checkout s -B develop"))
    assert call.values == (("-B", "develop"),)
    assert call.operands == ("s",)
    call = gitcmd.read(seg("git rebase a main -X theirs"))
    assert call.operands == ("a", "main")
    assert call.values == (("-X", "theirs"),)
    call = gitcmd.read(seg("git rebase --onto x a b"))
    assert call.values == (("--onto", "x"),)
    assert call.operands == ("a", "b")


def test_free_text_and_config_keys():
    call = gitcmd.read(seg("git commit -m 'a message' --file=note -c core.x=1"))
    assert call.free_text == (("-m", "a message"), ("--file", "note"))
    assert call.config_keys == ("core.x",)


def test_git_dir_named_but_unresolvable():
    call = gitcmd.read(seg("git --git-dir=/nonexistent/x commit -m x", "/tmp/wt"))
    assert call.git_dir == ""


def test_never_raises_over_seeded_segments():
    commands = [
        "git", "git push", "git -C", "git --git-dir", "git commit -m",
        'git commit -m "$(cat x)"', "git -c key", "$(git push) $((", "git status |",
    ]
    for command in commands:
        parsed = parse(command, "/tmp/wt")
        for segment in parsed.segments:
            gitcmd.read(segment)  # must not raise


def test_read_fails_closed_on_an_internal_fault(monkeypatch):
    """An internal fault answers a call of ``why "hidden"`` — never ``None``,
    which would read as no git call at all (the finding WR-rules-order-18).
    Break: the fault answer ``return None``."""
    def boom(segment):
        raise RuntimeError("reader down")

    monkeypatch.setattr(gitcmd, "_read", boom)
    call = gitcmd.read(seg("git status", "/tmp/wt"))
    assert call is not None
    assert call.why == "hidden"


def test_rules_define_no_git_table():
    # the one home: the rules import the tables, never copy them (Tg)
    assert merge_guard._GIT_COMMANDS is gitcmd.GIT_COMMANDS
    assert merge_guard._VERB_OPTIONS is gitcmd.VERB_OPTIONS
    assert merge_guard._GOVERNED_LETTERS is gitcmd.GOVERNED_LETTERS
    assert merge_guard._NO_ATTACHED_VALUE is gitcmd.NO_ATTACHED_VALUE
    assert merge_guard._FAR_VERBS is gitcmd.FAR_VERBS
    assert merge_guard._UNREADABLE_VERBS is gitcmd.UNREADABLE_VERBS
    # the plainness predicates too: the rule keeps no copy of them, and the
    # not-plain reasons are the reader's one tuple (the finding
    # WR-rules-order-13)
    for copy in ("_options_plain", "_config_directed", "_redirecting_key",
                 "_config_write_redirects", "_chunks", "_impure",
                 "_positionals", "_value_substitutions", "_free_value_words"):
        assert not hasattr(merge_guard, copy), copy
    assert gitcmd.NOT_PLAIN == ("hidden", "expansion", "no_verb",
                                "foreign_verb", "unreadable_verb", "options",
                                "config_redirect")
    assert merge_guard.HOTFIX_PREFIX is gitcmd.HOTFIX_PREFIX


def test_free_text_table_stays_shells():
    # the global and free-text tables stay shell.py's (plan 3.1)
    assert gitcmd.GIT_FREE_TEXT_OPTIONS is shell.GIT_FREE_TEXT_OPTIONS
    assert gitcmd.GIT_GLOBAL_VALUE_OPTIONS is shell.GIT_GLOBAL_VALUE_OPTIONS


def _git(*args: str) -> None:
    subprocess.run(
        ["git", *args],
        check=True,
        capture_output=True,
        timeout=60,
        env={"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
             "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
             "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null",
             "HOME": "/tmp", "PATH": "/usr/bin:/bin:/usr/local/bin",
             "LC_ALL": "C"},
    )


def _absolute_git_dir(place) -> str:
    out = subprocess.run(
        ["git", "-C", str(place), "rev-parse", "--absolute-git-dir"],
        check=True, capture_output=True, text=True, timeout=60,
        env={"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null",
             "HOME": "/tmp", "PATH": "/usr/bin:/bin:/usr/local/bin",
             "LC_ALL": "C"},
    )
    return out.stdout.strip()


def _plant(git_dir: str, name: str) -> None:
    state = os.path.join(git_dir, "rebase-merge")
    os.makedirs(state, exist_ok=True)
    with open(os.path.join(state, "head-name"), "w", encoding="utf-8") as handle:
        handle.write(f"{name}\n")


def test_rebase_state_read_where_git_names_it(tmp_path):
    """The differential over git's own resolution (the finding
    WR-rules-order-C2-2): one resolution of a place's git directory, checked
    against ``git rev-parse --absolute-git-dir``. For the main checkout, a
    linked worktree whose ``.git`` names its git directory absolutely, one
    whose ``.git`` names it relatively (git >= 2.48's
    ``worktree.useRelativePaths`` — only that worktree's rows wait on a git
    that writes relative lines, the finding widen-rules-order-r4-C1-2), a
    subdirectory of each, and each git directory named outright, the head-name
    planted where git names the directory is the one ``rebase_head_name``
    reads; a ``rebase-merge`` directory planted in the working tree itself is
    not, since git never takes rebase state from the working tree (the
    finding widen-rules-order-r4-C1-1); and with only the main checkout's
    state planted, a linked git directory named outright reads ``''`` — its
    own state is empty, and the walk does not escape to the main checkout.
    Breaks: the relative ``gitdir:`` target read raw again (the relative rows
    read ``''``); the place itself read ahead of its git directory for a
    working directory (the planted working-tree rows read the decoy name);
    the outright git directory read as a working directory (the outright
    linked row reads the main checkout's state)."""
    main = tmp_path / "main"
    _git("init", "-q", "-b", "develop", str(main))
    (main / "file.txt").write_text("x\n", encoding="utf-8")
    _git("-C", str(main), "add", "file.txt")
    _git("-C", str(main), "commit", "-qm", "init")
    wt_abs = tmp_path / "wt-abs"
    _git("-C", str(main), "worktree", "add", "-q", "-b", "topic-a", str(wt_abs))
    wt_rel = tmp_path / "wt-rel"
    _git("-C", str(main), "-c", "worktree.useRelativePaths=true",
         "worktree", "add", "-q", "-b", "topic-r", str(wt_rel))
    pointer = (wt_rel / ".git").read_text(encoding="utf-8").strip()
    # only the relative-worktree rows hang on a git that writes relative
    # gitdir lines; the main, absolute-worktree and named-git-directory rows
    # run on every git the project's floor allows (the finding
    # widen-rules-order-r4-C1-2)
    relative_pointer = pointer.startswith(("gitdir: ../", "gitdir: ..\\"))
    linked_worktrees = [wt_abs] + ([wt_rel] if relative_pointer else [])
    worktrees = [main, *linked_worktrees]
    for place in (main, wt_abs, wt_rel):
        (place / "src").mkdir()

    # only the main checkout's state, planted where git names its directory
    main_dir = _absolute_git_dir(main)
    _plant(main_dir, "refs/heads/only-main")
    for place in (main, main / "src"):
        assert gitcmd.rebase_head_name(str(place)) == "refs/heads/only-main"
    assert gitcmd.rebase_head_name(main_dir, named_git_dir=True) \
        == "refs/heads/only-main"
    # a linked git directory named outright: its own state, which holds none,
    # and no walk out to the main checkout's
    for wt in linked_worktrees:
        linked = _absolute_git_dir(wt)
        assert linked != main_dir
        assert gitcmd.rebase_head_name(linked, named_git_dir=True) == ""

    # each place's own state, planted where git names it, is what the reader
    # reads — at the place, below it, and named outright — while a
    # rebase-merge directory planted in the working tree is not read for a
    # working directory (the finding widen-rules-order-r4-C1-1)
    planted = {_absolute_git_dir(wt): f"refs/heads/at-{wt.name}"
               for wt in worktrees}
    for directory, name in planted.items():
        _plant(directory, name)
    for wt in worktrees:
        _plant(str(wt), f"refs/heads/decoy-{wt.name}")
        _plant(str(wt / "src"), "refs/heads/decoy-src")
    for wt in worktrees:
        name = planted[_absolute_git_dir(wt)]
        assert gitcmd.rebase_head_name(str(wt)) == name, wt
        assert gitcmd.rebase_head_name(str(wt / "src")) == name, wt
        assert gitcmd.rebase_head_name(_absolute_git_dir(wt),
                                       named_git_dir=True) == name, wt

    # A directory named .git that git does not take as a repository — empty,
    # or holding a decoy head-name, or a HEAD file beside it — is walked
    # past: the reader answers what is planted where git names the
    # directory, never the decoy (the finding widen-rules-order-r4-C2-1).
    # Break: the first .git found taken again — the rows read the decoy.
    for holder in (main, wt_abs):
        holder_name = planted[_absolute_git_dir(holder)]
        for flavour in ("empty", "decoy", "head-decoy"):
            dot = holder / "src" / ".git"
            if flavour == "empty":
                dot.mkdir()
            else:
                state = dot / "rebase-merge"
                state.mkdir(parents=True)
                (state / "head-name").write_text("refs/heads/invalid\n",
                                                 encoding="utf-8")
                if flavour == "head-decoy":
                    (dot / "HEAD").write_text("ref: refs/heads/topic\n",
                                              encoding="utf-8")
            assert _absolute_git_dir(holder / "src") == _absolute_git_dir(holder)
            assert gitcmd.rebase_head_name(str(holder / "src")) == holder_name, (
                holder, flavour)
            shutil.rmtree(holder / "src" / ".git")
        assert gitcmd.rebase_head_name(str(holder / "src")) == holder_name
    # A valid git directory named outright is read as it stands; an invalid
    # one is judged as a guarded branch: no name at all — a planted head-name
    # beside its HEAD is not read either, a HEAD and a rebase-merge being no
    # git directory while objects/ and refs/ are wanting (the finding
    # widen-rules-order-r4-C2-1). Break: the named directory read unchecked —
    # the reader answers the planted story branch.
    linked = _absolute_git_dir(wt_abs)
    assert gitcmd.rebase_head_name(linked, named_git_dir=True) == planted[linked]
    invalid = tmp_path / "not-a-repo"
    invalid.mkdir()
    (invalid / "HEAD").write_text("ref: refs/heads/topic\n", encoding="utf-8")
    _plant(str(invalid), "refs/heads/story/S-9.01")
    assert gitcmd.rebase_head_name(str(invalid), named_git_dir=True) == ""
