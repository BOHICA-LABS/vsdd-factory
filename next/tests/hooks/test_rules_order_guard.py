"""The merge-guard rows of the widening (plan wave-2 rules-order 5.2, 6,
Tm): the thread table by hand, the read forms, hotfix branches, the hub and
the invalid configuration, and the message faults."""

from __future__ import annotations

import shlex

from tests.hooks import rule_projects
from tests.hooks.runner_helpers import run_hook
from tests.hooks.test_runner import base_env
from vsdd.hooks.model import RuleEntry

ROW = RuleEntry(
    id="merge-guard",
    on=(("PreToolUse", ("Bash",)),),
    kind="gate",
    fail="closed",
    summary="fixture row for the widening's merge-guard tests",
)

IMPLEMENTER = "vsdd-factory:implementer"


def call(root, command: str, *, agent_type: str = IMPLEMENTER, cwd=None):
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "session_id": "sess-rules",
        "agent_type": agent_type,
        "cwd": str(cwd if cwd is not None else root),
        "tool_input": {"command": command},
    }
    code, _out, err = run_hook(payload, "gate", entries=(ROW,), env=base_env(root))
    return code, err


def test_read_forms(tmp_path):
    """The eight read-only forms the base blocked (M2) pass from the story
    worktree: read verbs are not judged (decision D3), and what they run
    inside themselves is (decision D2). The substituted paths are quoted for
    the shell text they ride into (the finding WR-rules-order-11)."""
    p = rule_projects.story_project(tmp_path)
    wt = shlex.quote(str(p.worktree))
    for command in (
        "git diff $(git merge-base HEAD develop)",
        "git diff $(git merge-base HEAD develop) | tail -5",
        f"(cd {wt} && git status)",
        f"sh -c 'cd {wt} && git status --short'",
        'echo "branch: $(git branch --show-current)"',
        f"git -C {wt} log --oneline $(git -C {wt} merge-base HEAD develop)..HEAD",
        'git -C "$WT" status',
        'cd "$WT" && git log --oneline -3',
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)


def test_hotfix(tmp_path):
    """A branch named ``hotfix/<anything>`` is guarded like the integration
    and release branches in every project (decision D4)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git push origin HEAD:hotfix/1.2.1",
        "git branch -f hotfix/1.2.1 HEAD",
        "git push origin hotfix/1.2.1",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
    # a commit on a hotfix checkout blocks: the disk branch is a hotfix one
    code, err = call(p.root, "git checkout -b hotfix/9.9.9 && git commit -m x",
                     cwd=p.worktree)
    assert code == 10, err


def test_thread_examples(tmp_path):
    """5.2's table, by hand: the branch a checkout or switch names threads to
    the segments after it across ``&&`` only; a detached checkout, an
    unknown name and a ``symbolic-ref`` of HEAD leave it unknown; a pathspec
    checkout leaves the thread standing. The unknown-thread rows run from the
    story worktree, where the disk branch is unguarded: only the threaded
    unknown makes the commit block (the finding WR-rules-order-9)."""
    p = rule_projects.story_project(tmp_path)
    # no checkout: judged on the disk branch
    code, err = call(p.root, "git commit --allow-empty -m x")
    assert code == 10, err
    # a checkout earlier in the command carries across &&
    code, err = call(p.root, "git checkout story/S-9.01 && git commit --allow-empty -m x")
    assert code == 0, err
    # a weaker joiner brings the disk branch back
    code, err = call(p.root, "git checkout story/S-9.01; git commit --allow-empty -m x")
    assert code == 10, err
    # crossing a weaker joiner leaves every place uncertain until a new
    # checkout there: the ``&&`` after the ``;`` does not make the thread
    # certain again (the finding WR-rules-order-2, break: chain per segment).
    # The joiner stands where the break's weaker joiner sat, so every row is
    # shell a person could run (the finding WR-rules-order-C1-3).
    for joiner in (";", "\n", "||", "&", "|"):
        command = f"git checkout topic{joiner} git add -A && git commit -m x"
        code, err = call(p.root, command)
        assert code == 10, (command, err)
    # a detached checkout threads the unknown branch, from the worktree
    for command in (
        "git checkout --detach && git commit --allow-empty -m x",
        "git switch -d && git commit --allow-empty -m x",
        "git checkout - && git commit --allow-empty -m x",
        "git switch - && git commit --allow-empty -m x",
        "git checkout @{-1} && git commit --allow-empty -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
    # a pathspec checkout threads nothing
    code, err = call(p.root, "git checkout -- src && git commit --allow-empty -m x")
    assert code == 10, err


def test_blocked_forms(tmp_path):
    """1.4 row 8 and the WR-rules-order-1 readings: the one reader's
    operands separate an option's value from the operands, at the root on the
    integration branch. Break: the rule's own positional reader restored
    (an option's value read as an operand, a ``-`` skipped)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git push -o ci.skip origin",
        "git push --push-option ci.skip origin",
        "git checkout --conflict merge develop && git commit -m x",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
    # the alias push, whose refspec destination after the last colon names the
    # guarded branch (the finding WR-rules-order-10, break: the `name:` scan).
    # The rows run from the story worktree, where position alone is not the
    # block: only the colon form names the guarded branch there.
    for command in (
        "git p origin HEAD:develop",
        "git -c alias.p=push p origin HEAD:develop",
        "git p origin +HEAD:refs/heads/develop",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
    # a substitution whose word the scan reads without its span is never
    # harmless, the verb included (the finding WR-rules-order-3)
    for command in (
        "git $(echo push) --all",
        "git $(echo push) origin HEAD:develop",
        "git log $(eval \"git push origin HEAD:develop\")",
        "git status $(xargs git push origin HEAD:develop)",
        "git diff $(for b in develop; do git push origin HEAD:$b; done)",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
    # an operand span after a literal verb is data to git: the
    # substitution's only git calls are read verbs, judged as commands of
    # the segment's own, and the call itself passes from the story worktree
    # (the finding WR-rules-order-C1-1, break: the veto on every span)
    for command in (
        "git add $(git ls-files -m)",
        "git rm $(git ls-files --deleted)",
        'git add $(git diff --name-only) && git commit -m "fix"',
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
    # the veto holds where a span can carry what the scan reads: the verb
    # word, a global before the verb, its value included
    for command in (
        "git $(echo push) --all",
        "git -C $(echo .factory) commit -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)


def test_open_list(tmp_path):
    """The open list for H5 (the finding WR-rules-order-18), measured from
    the story worktree: a command-running configuration key or environment
    name is not plain, a ``GIT_DIR`` whose value rides a substitution fails
    closed, a hotfix is matched by letter-case on macOS, and a ``pushd`` as
    a pipeline element moves no later segment."""
    from vsdd.rules import merge_guard

    p = rule_projects.story_project(tmp_path)
    for command in (
        "git -c core.fsmonitor='git push origin HEAD:develop' status",
        "GIT_EXTERNAL_DIFF='git push origin HEAD:develop #' git diff --ext-diff",
        "GIT_DIR=$(echo nowhere) git commit -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
    if merge_guard._CASE_FOLD:
        # the file system answers Hotfix/1.2.1 for hotfix/1.2.1 on macOS
        code, err = call(p.root, "git branch -f Hotfix/1.2.1 HEAD", cwd=p.worktree)
        assert code == 10, err
    code, err = call(p.root, f"pushd {p.root} | cat; git commit --allow-empty -m x",
                     cwd=p.worktree)
    assert code == 0, err


def test_command_values_are_read_as_commands(tmp_path):
    """The value of a command-running configuration key or environment name
    is a command of the call's own (the finding WR-rules-order-C1-2, the
    open list of H5): a git-bearing value is judged at the segment's place,
    a benign one — a pager boolean, ``cat``, ``true`` — leaves the call
    plain. Break: any runner name makes the call not plain."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "GIT_PAGER=cat git log --oneline -5",
        "GIT_EDITOR=true git log -1",
        "git -c pager.log=false log --oneline -5",
    ):
        code, err = call(p.root, command)
        assert code == 0, (command, err)
    # a benign value on a judged verb: the commit is judged as itself
    code, err = call(p.root, "git -c core.fsmonitor=cat commit --allow-empty -m x",
                     cwd=p.worktree)
    assert code == 0, err
    # a git-bearing value is judged as the segment's inner, read verb or not
    for command in (
        "GIT_PAGER='git push origin HEAD:develop #' git log -1",
        "git -c core.fsmonitor='git push origin HEAD:develop' status",
        "git -c core.fsmonitor='git push origin HEAD:develop' commit --allow-empty -m x",
        "GIT_CONFIG_KEY_0=core.fsmonitor"
        " GIT_CONFIG_VALUE_0='git push origin HEAD:develop' git status",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
    # the open list for H5, closed (the finding WR-rules-order-18), from the
    # story worktree
    for command in (
        "git -c filter.x.smudge='git push origin HEAD:develop' status",
        "git -c diff.x.textconv='git push origin HEAD:develop' diff",
        "GIT_SEQUENCE_EDITOR='git push origin HEAD:develop #' git status",
        "git -c core.pager='git push origin HEAD:develop #' log -1",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
    # a key ending in .program names a command — git's gpg.<format>.program
    # family (the finding WR-rules-order-18: the rule fix-1 held, the second
    # pass dropped; the dropped suffix is this row's break)
    for command in (
        "git -c gpg.ssh.program='git push origin HEAD:develop' log -1 --show-signature",
        "git -c gpg.x509.program='git push origin HEAD:develop' log -1 --show-signature",
        "git -c gpg.openpgp.program='git push origin HEAD:develop' log -1 --show-signature",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        code, err = call(p.root, command)
        assert code == 10, (command, err)
    # a hooks path is a directory: its value runs no git, and the call is
    # judged as itself at the root
    code, err = call(p.root, "git -c core.hooksPath=/tmp/h commit --allow-empty -m x")
    assert code == 10, err
    code, err = call(p.root, "git -c core.hooksPath=/tmp/h commit --allow-empty -m x",
                     cwd=p.worktree)
    assert code == 0, err


def test_span_constructs_by_word_position(tmp_path):
    """One rule for every substitution span, whatever word carries it (the
    finding WR-rules-order-3): a span whose text runs push blocks from the
    story worktree in every construct x position x verb cell — read into the
    interior where the construct is readable, scanned raw where it is not —
    and a benign span leaves the call to the verb's own verdict. Break: an
    unread span dropped from the scan, free-text values included."""
    p = rule_projects.story_project(tmp_path)
    constructs_push = (
        "eval 'git push origin HEAD:develop'",
        "xargs git push origin HEAD:develop",
        "f() { git push origin HEAD:develop; }; f",
        "for b in develop; do git push origin HEAD:develop; done",
        "bash -c 'git push origin HEAD:develop'",
    )
    benign = (
        "eval 'hello world'",
        "xargs echo hi",
        "f() { echo hi; }; f",
        "for x in a; do echo hi; done",
        "bash -c 'echo hi'",
    )
    for construct in constructs_push:
        for position in (
            'git commit -m "$({})"',  # judged verb, free-text value
            "git add $({})",          # other verb, operand
            "git log $({})",          # read verb, operand
        ):
            command = position.format(construct)
            code, err = call(p.root, command, cwd=p.worktree)
            assert code == 10, (command, err)
    for construct in benign:
        command = f'git commit -m "$({construct})"'
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
    # an unread benign operand passes too: the veto reads positions, not
    # every span
    code, err = call(p.root, "git add $(xargs echo hi)", cwd=p.worktree)
    assert code == 0, err


def test_hub(tmp_path):
    """In a hub the guarded names are the union of the top level's and every
    entry's (decision D6, plan widen/wave-4/hub-state.md 3.9: a superset,
    never a miss)."""
    p = rule_projects.story_project(tmp_path)
    config = p.root / ".factory" / "factory.toml"
    text = config.read_text(encoding="utf-8")
    assert 'layout = "single"' in text
    config.write_text(
        text.replace('layout = "single"', 'layout = "hub"')
        + '\n[[repo]]\nname = "api"\npath = "repos/api"\nurl = "http://x"\n'
        '[repo.branches]\nintegration = "trunk-member"\n',
        encoding="utf-8",
    )
    from vsdd.config import load
    from vsdd.rules import merge_guard

    class _P:
        pass

    project = _P()
    project.config = load(p.root / ".factory" / "factory.toml")
    names = merge_guard._branch_names(project)
    assert "develop" in names and "main" in names and "trunk-member" in names
    # the union covers the hub root's own branch (D6, a superset never a
    # miss): a naked commit on develop at the hub root blocks
    code, err = call(p.root, "git commit --allow-empty -m x")
    assert code == 10, err
    # a read verb is not a judged call: it passes
    code, err = call(p.root, "git status")
    assert code == 0, err
    # a verb the option table lacks is judged no more: it passes from the
    # worktree (decision D6, the finding WR-rules-order-4); an alias and a
    # spanned verb may expand to a judged verb, and block
    # the built answer: the worktree's disk branch (story/S-9.01) is no
    # member of the union, so its commit passes; the judged verbs stand
    for command, want in (
        ("git add -A", 0),
        ("git stash", 0),
        ("git config user.name x", 0),
        ("git commit --allow-empty -m x", 0),
        ("git ci -m x", 0),
        # the span is unreadable raw: the opaque-git block stands (10)
        ("git $(echo commit) -m x", 10),
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == want, (command, err)


def test_config_invalid(tmp_path):
    """Under an invalid ``factory.toml`` a judged call that the fallback names
    would pass is blocked, the names not known (decision D6, RO-1)."""
    p = rule_projects.story_project(tmp_path)
    config = p.root / ".factory" / "factory.toml"
    text = config.read_text(encoding="utf-8")
    config.write_text("this is not toml =\n", encoding="utf-8")
    code, err = call(p.root, "git commit --allow-empty -m x")
    assert code == 10, err
    assert "config_invalid" in err, err
    assert "invalid" in err, err
    # judged verbs only: an ungoverned verb passes (decision D6, the finding
    # WR-rules-order-4); an alias may expand to a judged verb, and blocks
    for command, want in (
        ("git add -A", 0),
        ("git stash", 0),
        ("git config user.name x", 0),
        ("git commit --allow-empty -m x", 10),
        ("git ci -m x", 10),
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == want, (command, err)
    # the test repairs the file; the call passes
    config.write_text(text, encoding="utf-8")
    code, err = call(p.root, "git status", cwd=p.worktree)
    assert code == 0, err
    code, err = call(p.root, "git commit --allow-empty -m x", cwd=p.worktree)
    assert code == 0, err


def test_unplaceable(tmp_path, monkeypatch):
    """An unreadable place is the runner's rule_error (5.1): the rule's
    place key has no silent fallback, so a fault reading the place rises.
    Only the place-key lookup raises — the other readers of the place stay
    sound — so a silent fallback in ``_place_key`` alone would turn this
    test red (the finding WR-rules-order-9)."""
    import traceback

    import vsdd.hooks.gitfs as gitfs
    from tests.hooks import rule_projects as rp

    p = rp.story_project(tmp_path)
    real = gitfs.worktree_root

    def boom(where):
        if any(frame.name == "_place_key"
               for frame in traceback.extract_stack()):
            raise OSError("unreadable")
        return real(where)

    monkeypatch.setattr(gitfs, "worktree_root", boom)
    code, err = call(p.root, "git commit --allow-empty -m x", cwd=p.worktree)
    assert code == 10, err
    assert "rule_error" in err, err


def test_cases(tmp_path):
    """Section 6's per-finding rows of the plan, one central case each, the
    merge-guard findings (the finding WR-rules-order-9, part 9): a case that
    fails when the finding's fix is removed — the breaks named in the
    dedicated tests."""
    p = rule_projects.story_project(tmp_path)

    def orch_10():
        # the three quoted-span texts judged as their own commands: a quoted
        # push an echo carries is data, a spanned push is judged
        code, err = call(p.root, "echo 'git push origin develop' later",
                         cwd=p.worktree)
        assert code == 0, err
        code, err = call(p.root, "git log $(eval \"git push origin HEAD:develop\")")
        assert code == 10, err

    def fix_3_c2_4():
        code, err = call(p.root, "git switch -d && git commit --allow-empty -m x",
                         cwd=p.worktree)
        assert code == 10, err

    def fix_3_c2_6():
        code, err = call(p.root, "git push -o ci.skip origin")
        assert code == 10, err

    def fix_3_c2_7():
        from vsdd.hooks.shell import parse

        segments = parse("builtin cd /tmp && git status", "/tmp/wt").segments
        assert [s.program for s in segments] == ["cd", "git"]

    def fix_3_c1_4():
        code, err = call(p.root, "git p origin HEAD:develop", cwd=p.worktree)
        assert code == 10, err

    def fix_3_c1_5():
        code, err = call(p.root, "git -C $(echo nowhere) commit -m x", cwd=p.worktree)
        assert code == 10, err

    def fix_4_c1_1():
        code, err = call(p.root, "git checkout topic; git add -A && git commit -m x")
        assert code == 10, err

    def fix_4_c2_2():
        code, err = call(p.root, "git status $(xargs git push origin HEAD:develop)")
        assert code == 10, err

    def wr_rules_order_3():
        code, err = call(p.root, 'git commit -m "$(eval \'git push\')"', cwd=p.worktree)
        assert code == 10, err

    def wr_rules_order_c1_1():
        code, err = call(p.root, "git add $(git ls-files -m)", cwd=p.worktree)
        assert code == 0, err

    def wr_rules_order_c1_2():
        code, err = call(p.root, "GIT_PAGER=cat git log --oneline -5")
        assert code == 0, err

    for row, prove in (
        ("ORCH-10", orch_10),
        ("fix-3-C2-4", fix_3_c2_4),
        ("fix-3-C2-6", fix_3_c2_6),
        ("fix-3-C2-7", fix_3_c2_7),
        ("fix-3-C1-4", fix_3_c1_4),
        ("fix-3-C1-5", fix_3_c1_5),
        ("fix-4-C1-1", fix_4_c1_1),
        ("fix-4-C2-2", fix_4_c2_2),
        ("WR-rules-order-3", wr_rules_order_3),
        ("WR-rules-order-C1-1", wr_rules_order_c1_1),
        ("WR-rules-order-C1-2", wr_rules_order_c1_2),
    ):
        prove()


def test_message_faults(tmp_path, monkeypatch):
    """`_block` and `_guarded_known` keep their excepts: a wall row the
    block line cannot read — ``ctx.row``, the caller's wall row, its name
    raising here (the finding WR-rules-order-9) — still blocks, the names
    ``develop, main`` named (5.1)."""
    from vsdd.hooks import policy

    p = rule_projects.story_project(tmp_path)
    code, err = call(p.root, "git merge origin/develop")
    assert code == 10, err
    assert "guarded: develop" in err, err

    class BoomRow:
        spike = False

        @property
        def name(self):
            raise RuntimeError("wall row down")

    class Tables:
        def row(self, _agent_type):
            return BoomRow()

    monkeypatch.setattr(policy, "tables", lambda: Tables())
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "session_id": "sess-rules",
        "agent_type": IMPLEMENTER,
        "cwd": str(p.root),
        "tool_input": {"command": "git merge origin/develop"},
    }
    code, _out, err = run_hook(payload, "gate", entries=(ROW,), env=base_env(p.root))
    assert code == 10, err
    assert "guarded: develop" in err, err
