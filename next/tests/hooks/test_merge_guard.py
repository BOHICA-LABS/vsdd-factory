"""The merge-guard rule in process (plan rules.md section 7): one test per
row of plan 3.3's table, the push and ref-move forms, the callers, and the
opaque segments."""

from __future__ import annotations

import subprocess

from tests.hooks import rule_projects
from tests.hooks.runner_helpers import run_hook
from tests.hooks.test_runner import base_env
from vsdd.hooks.model import RuleEntry

ROW = RuleEntry(
    id="merge-guard",
    on=(("PreToolUse", ("Bash",)),),
    kind="gate",
    fail="closed",
    summary="fixture row for the merge-guard tests",
)

IMPLEMENTER = "vsdd-factory:implementer"


def call(root, command: str, *, agent_type: str = IMPLEMENTER, cwd=None, home=None):
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "session_id": "sess-rules",
        "agent_type": agent_type,
        "cwd": str(cwd if cwd is not None else root),
        "tool_input": {"command": command},
    }
    env = base_env(root)
    if home:
        env["HOME"] = str(home)
    code, _out, err = run_hook(payload, "gate", entries=(ROW,), env=env)
    return code, err


def test_case_table(tmp_path):
    p = rule_projects.story_project(tmp_path)
    # One row per line of plan 3.3's table, judged in the main checkout,
    # which sits on the integration branch.
    blocked = [
        "gh pr merge 12 --squash",                       # direct_merge
        "git merge origin/develop",                      # integrate_on_guarded
        "git rebase -i HEAD~3",                          # integrate_on_guarded
        "git cherry-pick abc123",                        # integrate_on_guarded
        "git revert HEAD",                               # integrate_on_guarded
        "git am patches.mbox",                           # integrate_on_guarded
        "git commit --allow-empty -m x",                 # commit_on_guarded
        "git commit --amend --no-edit",                  # commit_on_guarded
        "git reset --hard",                              # commit_on_guarded
        "git push origin develop",                       # push_to_guarded
        "git update-ref refs/heads/develop abc",         # moves_guarded_branch
        "git branch -f develop abc",                     # moves_guarded_branch
        "git switch -C develop",                         # moves_guarded_branch
        "git checkout -B develop",                       # moves_guarded_branch
        "git fetch . story/x:develop",                   # moves_guarded_branch
    ]
    for command in blocked:
        code, err = call(p.root, command)
        assert code == 10, (command, err)
    # And the passing controls.
    for command in ("git status", "git log --oneline -3"):
        code, err = call(p.root, command)
        assert code == 0, (command, err)

    # The spec's pair: a commit inside the story worktree passes while the
    # main checkout sits on develop, where a bare commit is blocked.
    code, err = call(p.root, "git commit --allow-empty -m x", cwd=p.worktree)
    assert code == 0, err
    code, err = call(p.root, "git commit --allow-empty -m x")
    assert code == 10, err


def test_push_forms(tmp_path):
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git push origin develop",
        "git push origin HEAD:develop",
        "git push origin HEAD",
        "git push origin +topic:develop",
        "git push origin :develop",
        "git push origin refs/heads/develop",
        "git push",
        "git push origin",
        "git push --all",
        "git push --mirror",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
    for command in (
        "git push origin topic",
        "git push origin topic:refs/heads/topic",
        "git push origin HEAD:story/S-9.01",
    ):
        code, err = call(p.root, command)
        assert code == 0, (command, err)


def test_ref_moves(tmp_path):
    p = rule_projects.story_project(tmp_path)
    blocked = (
        "git update-ref refs/heads/develop abc",
        "git symbolic-ref refs/heads/develop refs/heads/other",
        "git branch -f develop abc",
        "git branch --force develop abc",
        "git branch -d develop",
        "git branch -m elsewhere",       # renames the current branch
        "git switch -C develop",
        "git checkout -B develop",
        "git fetch . topic:develop",
        "git pull . topic:develop",
    )
    for command in blocked:
        code, err = call(p.root, command)
        assert code == 10, (command, err)
    passing = (
        "git update-ref refs/heads/topic abc",
        "git branch -d topic",
        "git branch -m topic other",
        "git switch -c fresh",
        "git switch develop",
        "git checkout -B topic",
        "git checkout develop",           # plain checkout moves worktrees, not branches
        "git fetch origin",
        "git pull",                        # a bare pull moves nothing (D6)
        "git fetch . topic:story/S-9.01",
    )
    for command in passing:
        code, err = call(p.root, command)
        assert code == 0, (command, err)


def test_reset_forms(tmp_path):
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git reset --hard",
        "git reset HEAD --hard",       # the mode flag after the revision (S4R-rules-22)
        "git reset --soft HEAD~1",
        "git reset 0f11e2a",
        "git reset --mixed 0f11e2a -- src/x",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
    for command in (
        "git reset",
        "git reset HEAD",
        "git reset HEAD -- src/x",
        "git reset -- src/x",
    ):
        code, err = call(p.root, command)
        assert code == 0, (command, err)


def test_rebase_rewrites_the_branch_argument(tmp_path):
    """``git rebase <upstream>`` in a story worktree rewites the story branch,
    never the upstream (S4R-rules-5); the second positional is what gets
    rewritten, and naming a guarded one there blocks."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git rebase develop",
        "git rebase origin/develop",
        "git rebase --onto main develop",
        "git rebase develop story/S-9.01",
        "git rebase --onto main develop story/S-9.01",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
    for command in (
        "git rebase origin/main develop",
        "git rebase --onto story/S-9.01 origin/main develop",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "integrate_on_guarded" in err, err


def test_pull_with_refspec_integrates(tmp_path):
    """On a guarded branch a pull that names a refspec merges it there
    (S4R-rules-6); a bare pull passes (decision D6)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git pull origin story/S-9.01",
        "git pull . story/S-9.01",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "integrate_on_guarded" in err, (command, err)
    for command in ("git pull", "git pull origin"):
        code, err = call(p.root, command)
        assert code == 0, (command, err)


def test_wrappers_do_not_hide_git(tmp_path):
    """A wrapped git call is judged like the bare one (S4R-rules-7); the
    wrapper's own options are skipped, and the wrapper is matched by its
    basename wherever it is mounted."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "/usr/bin/git commit -m x",
        "command git commit -m x",
        "command -p git commit -m x",
        "env git commit -m x",
        "env -i git commit -m x",
        "env -u FOO git commit -m x",
        "env -i /usr/bin/env git commit -m x",
        "env GIT_AUTHOR_DATE=now git commit -m x",
        "exec git commit -m x",
        "time git commit -m x",
        "time -p git commit -m x",
        "nice git commit -m x",
        "nice -n 5 git commit -m x",
        "nohup git push origin develop",
        "nohup time git commit -m x",
        "nohup nice -n 1 git commit -m x",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
    # And the wrapped sed is a sed for writes: the implementer before red is
    # judged... that is tests-first's rule; here, a wrapped merge is seen.
    code, err = call(p.root, "nohup git merge origin/develop")
    assert code == 10, err
    assert "integrate_on_guarded" in err, err


def test_opaque_git_segments(tmp_path):
    """A heredoc or a subshell never turns a plain git segment opaque
    (S4R-rules-3), and the subshell is read by its own text alone."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        'git commit -m "$(cat <<\'MSG\'\nsubject\nMSG\n)"',
        "git commit -F - <<MSG\nsubject\nMSG",
        "(cd elsewhere && make) && git commit -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)


def test_opaque_global_values_and_trees(tmp_path):
    """Global options take their values with them (S4R-rules-21), and a
    --git-dir/--work-tree redirect is judged at the branch that tree has
    checked out."""
    p = rule_projects.story_project(tmp_path)
    # -C's value is skipped, so the verb is found and the opaque call blocked.
    code, err = call(p.root, 'sh -c "git -C /srv/main commit"')
    assert code == 10, err
    assert "opaque_git" in err, err
    # A transparent redirect to the main checkout, where develop sits.
    redirected = f"git --git-dir={p.root}/.git --work-tree={p.root} commit -m x"
    code, err = call(p.root, redirected, cwd=p.worktree)
    assert code == 10, (redirected, err)
    assert "commit_on_guarded" in err, err
    # The same redirect seen through an opaque segment.
    code, err = call(p.root, f'sh -c "git --work-tree={p.root} commit -m x"')
    assert code == 10, err
    assert "opaque_git" in err, err
    # A redirect with no resolvable tree fails closed; one outside every
    # factory project is not judged (D7).
    code, err = call(p.root, 'sh -c "git --work-tree=$NOWHERE commit -m x"')
    assert code == 10, err
    other = tmp_path / "other-repo"
    other.mkdir()
    code, err = call(p.root, f"git --work-tree={other} commit -m x", cwd=p.worktree)
    assert code == 0, err


def test_judged_at_the_git_directory(tmp_path):
    """git reads HEAD from its git directory, never from ``--work-tree``
    (S4R-rules-C1-2): the branch is judged at ``--git-dir`` or a ``GIT_DIR``
    assignment, else at the segment's own directory, and an unresolvable git
    directory blocks ``where_unknown``."""
    p = rule_projects.story_project(tmp_path)
    # A --work-tree anywhere does not move the checkout the verb speaks to:
    # from the main checkout, on develop, the commit is still held.
    for command in (
        "git --work-tree=/tmp commit -m x",
        "git --work-tree=/tmp merge origin/develop",
        "git --work-tree=/tmp reset --hard",
        "git --work-tree=/tmp push origin develop",
    ):
        code, err = call(p.root, command, cwd=p.root)
        assert code == 10, (command, err)
        assert "merge-guard/" in err, (command, err)
    # From the story worktree the same call is judged at the story branch.
    code, err = call(p.root, "git --work-tree=/tmp commit -m x", cwd=p.worktree)
    assert code == 0, err
    # A GIT_DIR assignment — bare, or riding a wrapper — names the
    # repository that is judged: the main checkout's, where develop sits.
    for command in (
        f"GIT_DIR={p.root}/.git git commit -m x",
        f"env GIT_DIR={p.root}/.git git commit -m x",
        f"git --git-dir={p.root}/.git commit -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "commit_on_guarded" in err, (command, err)
    # A git directory that cannot be resolved blocks fail closed.
    for command in (
        "git --git-dir=$NOWHERE commit -m x",
        "GIT_DIR=$NOWHERE git commit -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "where_unknown" in err, (command, err)


def test_unrelated_repository_on_any_branch(tmp_path):
    """An unrelated repository is judged by its own project — that is, by
    none, whatever branch it sits on (decision D7, S4R-rules-4)."""
    p = rule_projects.story_project(tmp_path)
    for branch in ("develop", "main"):
        other = tmp_path / f"other-{branch}"
        other.mkdir()
        env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        subprocess.run(["git", "init", "-b", branch, str(other)], check=True,
                       capture_output=True, env=env)
        (other / "f.txt").write_text("x\n")
        subprocess.run(["git", "-C", str(other), "add", "-A"], check=True,
                       capture_output=True)
        subprocess.run(["git", "-C", str(other), "commit", "-qm", "one"], check=True,
                       capture_output=True, env=env)
        code, err = call(p.root, "git commit --allow-empty -m x", cwd=other)
        assert code == 0, (branch, err)
        code, err = call(p.root, f"git push origin {branch}", cwd=other)
        assert code == 0, (branch, err)


def test_every_caller(tmp_path):
    p = rule_projects.story_project(tmp_path)
    for agent in ("", IMPLEMENTER, "vsdd-factory:clerk"):
        code, err = call(p.root, "git commit --allow-empty -m x", agent_type=agent)
        assert code == 10, (agent, err)
    # The main session's fix names the story command.
    _code, err = call(p.root, "git commit --allow-empty -m x", agent_type="")
    assert "/vsdd-factory:feature" in err, err


def test_unrelated_repository_passes(tmp_path):
    p = rule_projects.story_project(tmp_path)
    other = tmp_path / "other-repo"
    other.mkdir()
    env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@t"}
    subprocess.run(["git", "init", "-b", "main", str(other)], check=True, capture_output=True, env=env)
    (other / "f.txt").write_text("x\n")
    subprocess.run(["git", "-C", str(other), "add", "-A"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(other), "commit", "-qm", "one"], check=True,
                   capture_output=True, env=env)
    # A commit on main of an unrelated repository is not judged (decision D7).
    code, err = call(p.root, "git commit --allow-empty -m x", cwd=other)
    assert code == 0, err
    code, err = call(p.root, "git push origin main", cwd=other)
    assert code == 0, err


def test_unknown_directory_blocks(tmp_path):
    p = rule_projects.story_project(tmp_path)
    # The directory is unknowable, so the guarded verb is not judged safely.
    for command in (
        "cd ~ && git commit -m x",
        "cd $SOMEWHERE && git merge origin/develop",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "where_unknown" in err, err


def test_opaque(tmp_path):
    p = rule_projects.story_project(tmp_path)
    for command in (
        "(cd somewhere && git merge origin/develop)",
        'sh -c "git push origin develop"',
        "echo $(git push origin develop)",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "opaque_git" in err, err
    # A git call the rule cannot read further is decided by position alone
    # (S4R-rules-C2-2): on the guarded checkout it blocks, read-only or not,
    # while from the story worktree the read-only forms are harmless.
    for command in (
        "echo $(git status)",
        "echo $(git branch --show-current)",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "opaque_git" in err, err
    for command in (
        "echo $(git status)",
        "echo $(git diff --stat)",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
    for command in (
        "cat <<NOTE\nsome text\ngit nothing here\nNOTE",
        "git log --oneline -5",
    ):
        code, err = call(p.root, command)
        assert code == 0, (command, err)


def test_substitutions_in_gits_own_arguments(tmp_path):
    """A substitution in an argument the verdict depends on reads as any
    guarded branch: it blocks (S4R-rules-C1-1), the plain ``$B`` expansion
    included."""
    p = rule_projects.story_project(tmp_path)
    for command, cwd in (
        ("git push origin $(git branch --show-current)", p.root),
        ("git push origin $(echo develop)", p.root),
        ("git push origin HEAD:$(echo develop)", p.root),
        ("git push origin $B", p.root),
        ("git branch -f $(echo develop) HEAD", p.root),
        ("git update-ref refs/heads/$(echo develop) abc", p.root),
        ("git switch -C $(echo develop)", p.root),
        ("git checkout -B $(echo develop)", p.root),
        ("git rebase origin/develop $(echo develop)", p.worktree),
        ("git fetch origin topic:$(echo develop)", p.worktree),
    ):
        code, err = call(p.root, command, cwd=cwd)
        assert code == 10, (command, err)
        assert "opaque_git" in err, (command, err)
    # Arguments the verdict does not read stay free.
    code, err = call(p.root, 'git commit -m "$(echo message)"', cwd=p.worktree)
    assert code == 0, err
    code, err = call(p.root, "git reset $(echo HEAD~1)", cwd=p.worktree)
    assert code == 0, err


def test_colon_less_fetch_and_pull_pass_in_a_story(tmp_path):
    """A colon-less fetch or pull refspec writes no local branch (FETCH_HEAD
    and the remote-tracking refs only): the usual prelude of
    ``git rebase origin/develop`` is not blocked (S4R-rules-C1-7)."""
    p = rule_projects.story_project(tmp_path)
    for command in ("git fetch origin develop", "git pull origin develop"):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
    # The guarded-branch block for a pull with a refspec stands.
    for command in ("git pull origin story/S-9.01", "git fetch . story/x:develop"):
        code, err = call(p.root, command)
        assert code == 10, (command, err)


def test_builder_forms_pass_in_a_story_worktree(tmp_path):
    """Every plain form a builder uses in a story worktree passes the rule
    (the merge-guard judgement): the whole of the must-not-block list."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git add -A",
        "git add src/x.py",
        "git commit -m 'goes the story'",
        "git commit --amend --no-edit",
        "git status --short",
        "git diff HEAD~1",
        "git log --oneline -3",
        "git stash",
        "git stash list",
        "git restore src/x.py",
        "git rebase origin/develop",
        'git commit -F - <<MSG\nthe message\nMSG',
        f"cd {p.worktree} && git commit --allow-empty -m x",
        "git commit -m 'costs $5'",
        # A heredoc message is message text: far verbs and guarded names in
        # it are words of the message, not of the command
        # (S4R-rules-C1-1, step4-rules-fix-3-C1-1).
        'git commit -m "$(cat <<\'MSG\'\nfeat: add the branch selector\nMSG)"',
        'git commit -m "$(cat <<\'MSG\'\nfix: retry the fetch on timeout\nMSG)"',
        'git commit -m "$(cat <<\'MSG\'\ndocs: describe the checkout step\nMSG)"',
        'git commit -m "$(cat <<\'MSG\'\nfix: keep the main loop alive\nMSG)"',
        "git commit -m 'fix: retry the fetch on timeout'",
        # A here-document read by cat marks only its own segment
        # (S4R-rules-C1-1).
        "cat > notes.txt <<'EOF'\nsome notes\nEOF\ngit commit -m 'feat: add the branch selector'",
        # A quoted argument that names git is not a git call
        # (step4-rules-fix-3-C1-8).
        'grep -rn "git push" .',
        "grep -n 'git checkout' README.md",
        "grep -rn 'git branch -f' .",
        "echo 'next: git rebase onto develop'",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)


def test_unplaced_commands_that_reach_into_a_project(tmp_path):
    """A not-plain git call from a directory in no factory project blocks
    when its text itself carries the reach into one — a ``-C``, a ``cd``, a
    far verb — because real git would run it there
    (S4R-rules-C1-2)."""
    p = rule_projects.story_project(tmp_path)
    neutral = tmp_path / "neutral"
    neutral.mkdir()
    root = str(p.root)
    for command in (
        f"sh -c 'git -C {root} commit -m x'",
        f"(cd {root} && git commit -m x)",
        f"env -S 'git -C {root} commit -m x'",
        f"timeout 10 git -C {root} commit -m x",
        f"git $(echo -C) {root} commit -m x",
        f"flock lock.file git -C {root} commit -m x",
        f"caffeinate -i git -C {root} commit -m x",
        f"echo $(git -C {root} push origin develop)",
        f"sh -c 'git -C {root} push origin develop'",
    ):
        code, err = call(p.root, command, cwd=neutral)
        assert code == 10, (command, err)


def test_a_cd_in_an_unreadable_segment_moves_it(tmp_path):
    """A ``cd`` word in a not-plain segment's text means the segment runs
    somewhere its directory does not name: it blocks
    (step4-rules-fix-3-C1-1)."""
    p = rule_projects.story_project(tmp_path)
    root = str(p.root)
    for command in (
        f"sh -c 'cd {root} && git commit -m x'",
        f"bash -c 'cd {root} && git commit -m x'",
        f'eval "cd {root}; git commit"',
        'git commit -m "$(cd ' + root + ' && git commit -m y)"',
        f"nohup sh -c 'cd {root} && git commit -m x'",
        f"find {root} -maxdepth 1 -exec sh -c 'cd \"$1\" && git commit -m x' _ {{}} \\;",
        f"xargs -I% sh -c 'cd % && git commit -m x'",
        f"caffeinate -i sh -c 'cd {root} && git commit -m x'",
        f"script -q /dev/null sh -c 'cd {root} && git commit -m x'",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)


def test_a_heredoc_that_feeds_a_shell_is_the_commands(tmp_path):
    """A here-document a shell interpreter reads holds the commands
    themselves: its text is part of the segment, so the pushes and cds in it
    are judged (step4-rules-fix-3-C1-2)."""
    p = rule_projects.story_project(tmp_path)
    root = str(p.root)
    for command in (
        "sh <<'EOF'\ngit push origin develop\nEOF",
        f"sh <<'EOF'\ncd {root} && git commit -m x\nEOF",
        "bash <<'EOF'\ngit push origin develop\nEOF",
        "dash <<'EOF'\ngit push origin develop\nEOF",
        "ksh <<'EOF'\ngit push origin develop\nEOF",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "opaque_git" in err, (command, err)
    # A cat reading the same body reads data: the body stays out of the text.
    code, err = call(p.root, "cat <<'EOF'\ngit push origin develop\nEOF", cwd=p.worktree)
    assert code == 0, err


def test_abbreviated_and_bundled_options_are_not_plain(tmp_path):
    """An abbreviated, bundled or value-attached option of a governed verb
    makes the call not plain (step4-rules-fix-3-C1-3): on the integration
    branch it blocks."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git switch -Cdevelop",
        "git switch --force-create=develop",
        "git switch --force-c develop",
        "git checkout -Bdevelop",
        "git checkout -fB develop",
        "git branch -qf develop HEAD",
        "git branch --forc develop HEAD",
        "git branch -f -- develop HEAD",
        "printf 'update refs/heads/main HEAD\\n' | git update-ref --stdin",
        "git push --mirr origin",
        "git push --al origin",
        "git push -- origin HEAD:develop",
        "git push origin @",
        "git update-ref --stdin",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
    # From the story worktree, the same spellings cannot touch a guarded
    # branch unless they name one: push --mirr and the -- refspec do.
    for command in (
        "git switch -Cdevelop",
        "git checkout -Bdevelop",
        "git branch -qf develop HEAD",
        "printf 'update refs/heads/develop HEAD\\n' | git update-ref --stdin",
        "git push --mirr origin",
        "git push -- origin HEAD:develop",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
    # Ordinary full spellings stay plain and are judged as themselves.
    for command in ("git switch -c fresh", "git checkout -B topic"):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)


def test_aliases_and_config_cannot_speak_for_git(tmp_path):
    """An aliased verb is not a verb the parse can read, a ``-c`` key that
    redirects a verb is not plain, and ``git config`` writing one of those
    keys is judged the same way (step4-rules-fix-3-C1-4)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git -c alias.ci=commit ci -m x",
        "git config alias.ci commit && git ci",
        "git -c 'alias.p=push origin HEAD:develop' p",
        "git -c remote.origin.push=HEAD:refs/heads/develop push origin",
        "git config remote.origin.push HEAD:refs/heads/develop && git push origin",
        "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.ci GIT_CONFIG_VALUE_0=commit git ci -m x",
        "git send-pack origin HEAD:refs/heads/develop",
        "git fast-import",
        "git filter-branch --tree-filter 'echo x' develop",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
    # fast-import reads its ref writes from the standard input: never plain.
    code, err = call(p.root, "git fast-import", cwd=p.worktree)
    assert code == 10, err
    code, err = call(
        p.root, "git send-pack origin HEAD:refs/heads/develop", cwd=p.worktree
    )
    assert code == 10, err
    # An ordinary configuration write of no redirecting key passes.
    code, err = call(p.root, "git config user.email a@b.c", cwd=p.worktree)
    assert code == 0, err


def test_multi_minus_c_last_gitdir_and_function_bodies(tmp_path):
    """git threads every ``-C`` and takes the last ``--git-dir``; a cd under
    CDPATH or into a directory that does not yet exist is unknowable; a git
    call in a function body runs where the body is called
    (step4-rules-fix-3-C1-5)."""
    p = rule_projects.story_project(tmp_path)
    out = tmp_path / "out"
    out.mkdir()
    for command, cwd in (
        ("git -C . -C ../.. commit", p.worktree),
        (f"git -C . -C {p.root} commit", p.worktree),
        (f"git --git-dir={p.worktree}/.git --git-dir={p.root}/.git commit", p.worktree),
        (f"export CDPATH={tmp_path}; cd {p.story} && git commit -m x", p.root),
        (f"ln -s {p.root}/.git {out}/g && git --git-dir={out}/g commit -m x", p.worktree),
        (f"git worktree add -f {out}/x develop && cd {out}/x && git commit -m x", p.worktree),
        (f"f() {{ git commit -m x; }}; cd {p.root} && f", p.worktree),
    ):
        code, err = call(p.root, command, cwd=cwd)
        assert code == 10, (command, err)


def test_more_spellings_of_a_git_environment_export(tmp_path):
    """Every assignment of GIT_DIR or GIT_WORK TREE before a program poisons
    the later git-bearing segments: a declaration, a special builtin, an
    eval (step4-rules-fix-3-C1-6)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        f"eval export GIT_DIR={p.root}/.git; git commit -m x",
        f"GIT_DIR={p.root}/.git : ; git commit -m x",
        f"declare -x GIT_DIR={p.root}/.git; git commit -m x",
        f"readonly GIT_WORK_TREE={p.root}; git commit -m x",
        f"typeset GIT_DIR={p.root}/.git; git commit -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "where_unknown" in err, (command, err)


def test_guarded_names_answer_to_letter_case_on_macos(tmp_path):
    """On macOS a guarded branch is answered to in any letter case
    (step4-rules-fix-3-C1-7)."""
    import sys

    if sys.platform != "darwin":
        import pytest

        pytest.skip("macOS case-insensitive file system")
    p = rule_projects.story_project(tmp_path)
    for command in ("git branch -f Develop HEAD", "git update-ref refs/heads/Develop HEAD"):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "moves_guarded_branch" in err, (command, err)


def test_unreadable_calls_name_their_reach_in_the_worktree(tmp_path):
    """The position test's own clauses decide worktree cases no other clause
    decides (step4-rules-fix-3-C1-10): a redirect in the text, a guarded
    name in the text, and the fix line on every block."""
    p = rule_projects.story_project(tmp_path)
    root = str(p.root)
    for command in (
        f"sh -c 'git -C {root} commit -m x'",
        f"env -S 'git --git-dir={root}/.git commit -m x'",
        f"sh -c 'git log develop'",
        f"echo $(git log develop)",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "opaque_git" in err, (command, err)
        # The fix line of every block (step4-rules-fix-3-C1-10).
        assert "by itself, plainly, from the story worktree" in err, (command, err)
        assert "vsdd story deliver" in err, (command, err)
        assert "vsdd release" in err, (command, err)


def test_env_split_string_is_opaque(tmp_path):
    """env's -S/--split-string value is the command env runs: every spelling
    makes the segment opaque, so the call is judged where it lands
    (S4R-rules-7). On the guarded checkout the commit blocks; the plain
    commit in the worktree passes."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        'env -S "git commit -m x"',
        "env -S'git commit -m x'",
        'env --split-string "git commit -m x"',
        'env --split-string="git commit -m x"',
        'env -S "git push origin develop"',
        'env -S "git commit -m x" extra args',
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "opaque_git" in err, (command, err)
    for command in (
        'env -S "git commit -m x"',
        "env -S'git commit -m x'",
        'env --split-string "git commit -m x"',
        'env --split-string="git commit -m x"',
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
    # The push form names the guarded branch: it blocks everywhere.
    code, err = call(p.root, 'env -S "git push origin develop"', cwd=p.worktree)
    assert code == 10, err
    # The same spellings hide a sed from write_targets no longer: the
    # unreadable write is judged where it lands (S4R-rules-7).


def test_substitutions_anywhere_are_not_plain(tmp_path):
    """A dollar sign or a backtick in any word of the call but a free-text
    option's value makes it not plain (S4R-rules-C1-1): it blocks on the
    guarded checkout, and position decides in the story worktree."""
    p = rule_projects.story_project(tmp_path)
    blocked_worktree = (
        "git push origin $(echo HEAD:develop)",
        "git fetch origin $(echo topic:develop)",
        "git push $(echo origin develop)",
        "git push $ARGS",
        "git push $(echo --all)",
        "git branch $(echo -f develop) HEAD",
        "git branch $FLAGS develop",
        "git switch $(echo -C develop)",
        "git checkout $(echo -B) develop",
        "git fetch $(echo origin topic:develop)",
        "git rebase $(echo origin/develop develop)",
    )
    for command in blocked_worktree:
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
    # On the guarded checkout every one of these blocks, an expanded verb
    # included; from the story worktree the harmless ones pass, position
    # alone deciding (S4R-rules-C2-2). The message substitutions read opaque
    # (the parser does not enter them), the rest only not plain: the verdict
    # is the same from the worktree — but a substitution inside a free-text
    # value leaves the call plain: the commit is judged as itself, and the
    # substitution runs as its own harmless command (S4R-rules-C1-1).
    not_plain = (
        "git $(echo commit) -m x",
        "git $V -m x",
        "FOO=$x git commit -m x",
    )
    for command in not_plain:
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "opaque_git" in err, (command, err)
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
    code, err = call(p.root, "git commit --message=$(echo note)")
    assert code == 10, err
    assert "commit_on_guarded" in err, err
    code, err = call(p.root, "git commit --message=$(echo note)", cwd=p.worktree)
    assert code == 0, err
    # A dollar in a free-text option's value is plain: the commit is judged
    # as itself.
    for command in (
        "git commit -m 'costs $5'",
        'git commit --message="costs $5"',
        "git commit -F $NOTEFILE",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "commit_on_guarded" in err, (command, err)
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)


def test_global_option_table_is_one(tmp_path):
    """The separate-value globals live in one table, --namespace,
    --config-env and --attr-source in it, --exec-path out of it
    (S4R-rules-C2-1): the value is consumed and the call judged."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git --namespace foo commit -m x",
        "git --config-env foo=bar commit -m x",
        "git --attr-source HEAD commit -m x",
        "git --namespace foo -C %s commit -m x" % p.root,
        "git --attr-source HEAD -C %s commit -m x" % p.root,
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "commit_on_guarded" in err, (command, err)


def test_wrappers_are_read_or_covered(tmp_path):
    """The wrapper table knows the common runners with their option grammar
    (S4R-rules-C2-2), and a wrapper outside it is covered by the not-plain
    ruling: both block on the guarded checkout."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "timeout 10 git commit -m x",
        "timeout -s TERM 10 git commit -m x",
        "timeout --preserve-status 10 git commit -m x",
        "stdbuf -o 0 git commit -m x",
        "setsid git commit -m x",
        "setsid --wait git commit -m x",
        "ionice -c 2 git commit -m x",
        "sudo git commit -m x",
        "sudo -u root git commit -m x",
        "timeout 60 git push origin develop",
        # wrappers the table does not know: the class is closed
        "flock lock.file git commit -m x",
        "xargs -n1 git commit -m x",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
    # In the story worktree the plain commit through a known wrapper passes,
    # judged at the wrapper's own place.
    for command in (
        "timeout 10 git commit -m x",
        "stdbuf -o 0 git commit -m x",
        "setsid git commit -m x",
        "ionice -c 2 git commit -m x",
        "sudo git commit -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
    # An unknown wrapper's commit is harmless in the worktree — the words run
    # there, and the text names no guarded branch.
    code, err = call(p.root, "flock lock.file git commit -m x", cwd=p.worktree)
    assert code == 0, err


def test_a_read_wrapper_decides_the_verdict(tmp_path):
    """Only a wrapper the table reads decides these: a push of the story
    branch through timeout passes in the worktree, while the same wrapper
    carrying a commit into the main checkout blocks, through the ``cd`` and
    through env's own ``--chdir`` (S4R-rules-C2-2)."""
    p = rule_projects.story_project(tmp_path)
    code, err = call(p.root, f"timeout 10 git push origin story/{p.story}", cwd=p.worktree)
    assert code == 0, err
    for command in (
        f"cd {p.root} && timeout 10 git commit -m x",
        f"env --chdir={p.root} git commit -m x",
        f"sudo -D {p.root} git commit -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)


def test_exported_git_dir_poisons_the_rest(tmp_path):
    """An export or a bare assignment of GIT_DIR or GIT_WORK_TREE in an
    earlier segment makes every later git-bearing segment where_unknown
    (S4R-rules-C1-2)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        f"export GIT_DIR={p.root}/.git && git commit -m x",
        f"export GIT_WORK_TREE={p.root} && git commit -m x",
        f"GIT_DIR={p.root}/.git && git commit -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "where_unknown" in err, (command, err)
    # A redirect in one segment poisons only the later ones.
    code, err = call(
        p.root, f"git --git-dir={p.root}/.git commit -m x && git status",
        cwd=p.worktree,
    )
    assert code == 10, err


def test_judged_at_a_linked_worktrees_git_dir(tmp_path):
    """A git directory is read for the branch it itself has checked out: the
    main checkout's for ``<root>/.git``, the story's for
    ``<root>/.git/worktrees/<name>`` (S4R-rules-C1-2)."""
    p = rule_projects.story_project(tmp_path)
    worktree_git_dir = f"{p.root}/.git/worktrees/{p.story}"
    for command, want in (
        (f"git --git-dir={p.root}/.git commit -m x", 10),
        (f"git --git-dir={worktree_git_dir} commit -m x", 0),
        (f"git --git-dir={worktree_git_dir} push origin story/{p.story}", 0),
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == want, (command, err)
    # A directory in no factory project is judged when its git directory
    # names a place inside one (S4R-rules-C1-2): the project and the branch
    # come from the git directory.
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    for command, want, code_name in (
        (f"cd {outside} && git --git-dir={p.root}/.git commit -m x", 10, None),
        (f"cd {outside} && git --git-dir={p.root}/.git push origin HEAD", 10,
         "push_to_guarded"),
        (f"cd {outside} && git --git-dir={p.root}/.git update-ref refs/heads/develop HEAD",
         10, "moves_guarded_branch"),
        (f"git -C {outside} --git-dir={p.root}/.git --work-tree={outside} commit -m x",
         10, None),
        (f"cd {outside} && git --git-dir={p.root}/.git commit -m x", 10, None),
    ):
        code, err = call(p.root, command, cwd=outside)
        assert code == want, (command, err)
        if code_name:
            assert code_name in err, (command, err)
    # A git directory in no factory project is judged by none.
    other = tmp_path / "other-repo"
    other.mkdir()
    code, err = call(p.root, f"git --git-dir={other} commit -m x", cwd=p.worktree)
    assert code == 0, err


def test_shell_command_strings_are_opaque_segments(tmp_path):
    """A shell interpreter running a command string — ``sh -c`` and every
    spelling of the family (``bash -lc``, ``sh -ec``, ``dash -c``,
    ``zsh -c``), also behind a wrapper — is an opaque segment carrying the
    command string as its text, so merge-guard's position test decides
    (step4-rules-fix-3-C2-2). A shell reading a pipe or a here-document
    carries the text fed to it."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "bash -c 'git push origin HEAD:develop'",
        "sh -ec 'git push origin HEAD:develop'",
        "dash -c 'git push origin HEAD:develop'",
        "zsh -c 'git push origin HEAD:develop'",
        "timeout 10 bash -c 'git push origin HEAD:develop'",
        "echo 'git push origin HEAD:develop' | sh",
        "cat <<'EOF' | sh\ngit push origin HEAD:develop\nEOF",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "opaque_git" in err, (command, err)
    # From the guarded checkout, a commit through the string cannot touch
    # the integration branch.
    for command in (
        "bash -lc 'git commit --allow-empty -m x'",
        "printf 'git commit --allow-empty -m x\\n' | bash",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "opaque_git" in err, (command, err)
    # From a directory in no project, the command string's own reach into
    # one is read: a -C naming the root blocks.
    neutral = tmp_path / "neutral"
    neutral.mkdir()
    code, err = call(
        p.root, f"bash -c 'git -C {p.root} commit -m x'", cwd=neutral
    )
    assert code == 10, err
    # And an ordinary builder's compound commit through the string runs in
    # the story worktree, naming no guarded branch: it passes.
    code, err = call(p.root, "bash -c 'git add -A && git commit -m x'",
                     cwd=p.worktree)
    assert code == 0, err


def test_short_bundles_carry_free_text(tmp_path):
    """A short option bundle whose first ``m`` or ``F`` letter takes the
    next word as its value (``-am``, ``-sm``, ``-qam``, ``-vF``) reads as
    the free-text option it is (S4R-rules-C1-1): the message is message
    text, so a plain commit through one is judged as itself."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git commit -am 'fix: retry the fetch on timeout'",
        "git commit -sm 'docs: describe the checkout step'",
        "git commit -qam 'chore: keep main green while the branch settles'",
        'git commit -am "$(cat <<\'MSG\'\nfix: the branch selector pushes\nMSG)"',
        "git commit -vF notes/msg.txt",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
        # judged as itself on the guarded checkout, not by position:
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "commit_on_guarded" in err, (command, err)
    # The scan's exclusion of message text: a not-plain call whose only far
    # word is in its message passes by position in the story worktree.
    code, err = call(
        p.root, "FOO=$HOME git commit -m 'fix: retry the fetch'",
        cwd=p.worktree,
    )
    assert code == 0, err


def test_checkout_earlier_in_the_command_is_seen(tmp_path):
    """An earlier segment that checks another branch out at the same place
    sets the branch the later segments are judged on
    (step4-rules-fix-3-C2-4)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git checkout develop && git commit --allow-empty -m x",
        "git switch -q develop && git commit --allow-empty -m x",
        "git checkout -q develop && git merge -q --no-edit story/S-9.01",
        "git checkout develop && git reset --hard story/S-9.01",
        "git checkout --ignore-other-worktrees develop && git commit --allow-empty -m x",
        "git checkout $B && git commit --allow-empty -m x",
        "sh -c 'git checkout develop' && git commit --allow-empty -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "merge-guard/" in err, (command, err)
    for command in (
        "git checkout -- src/x.py && git commit --allow-empty -m x",
        "git checkout story/S-9.01 && git commit --allow-empty -m x",
        # a one-argument rebase keeps the branch it had
        "git rebase origin/develop && git commit --allow-empty -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)


def test_each_known_wrapper_is_judged_as_git(tmp_path):
    """One command per wrapper of the table, on the main checkout: a known
    wrapper leaves the wrapped git call plain, so the verdict is the verb's
    own, not the position test's (decision ORCH-8)."""
    p = rule_projects.story_project(tmp_path)
    for wrapper in (
        "command git commit -m x",
        "env git commit -m x",
        "exec git commit -m x",
        "nohup git commit -m x",
        "time git commit -m x",
        "nice git commit -m x",
        "timeout 10 git commit -m x",
        "stdbuf -o 0 git commit -m x",
        "setsid git commit -m x",
        "ionice -c 2 git commit -m x",
        "sudo git commit -m x",
    ):
        code, err = call(p.root, wrapper)
        assert code == 10, (wrapper, err)
        assert "commit_on_guarded" in err, (wrapper, err)


def test_config_redirected_git_is_not_plain_in_a_worktree(tmp_path):
    """A ``-c``/``--config-env``/GIT_CONFIG key that redirects a verb, and a
    ``git config`` write of such a key, are not plain: from a story worktree
    they block by position, where the plain forms would pass
    (step4-rules-fix-3-C1-4, decision ORCH-8)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git -c remote.origin.push=HEAD:refs/heads/develop push origin",
        "git config remote.origin.push HEAD:refs/heads/develop",
        "GIT_CONFIG_KEY_0=remote.origin.push git push origin",
        # An attached --config-env=KEY=VALUE reads the same way.
        "git --config-env=remote.origin.push=PUSHSPEC push origin",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "opaque_git" in err, (command, err)
    # The plain forms the same verdict rests against:
    for command in ("git push origin", "git config user.email a@b.c"):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
    # A verb outside git's own command list is an alias or a foreign
    # spelling: not plain, so it blocks on the guarded checkout, where the
    # ungoverned-verb reading would let it pass (decision ORCH-8).
    code, err = call(p.root, "git ci -m x")
    assert code == 10, err
    assert "opaque_git" in err, err


def test_threaded_branch_follows_the_worktree_not_the_directory(tmp_path):
    """The threaded branch is keyed by the place's worktree root, so the same
    worktree reached through a subdirectory reads the threaded branch, not
    the branch disk still shows before the checkout runs
    (step4-rules-fix-3-C2-4)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git checkout --ignore-other-worktrees develop && cd src"
        " && git commit --allow-empty -m x",
        "git checkout --ignore-other-worktrees develop && git -C src commit"
        " --allow-empty -m x",
        "cd src && git checkout --ignore-other-worktrees develop && cd .."
        " && git commit --allow-empty -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "commit_on_guarded" in err, (command, err)


def test_failed_checkouts_are_judged_on_both_branches(tmp_path):
    """A checkout joined to the later segment by anything weaker than ``&&``
    may fail and leave HEAD where it was, so the later segment is judged on
    the disk branch as well: on the main checkout, whose disk branch is the
    guarded one, it blocks (step4-rules-fix-4-C1-1)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git checkout story/S-9.01; git commit --allow-empty -m x",
        "git switch story/S-9.01; git commit --allow-empty -m x",
        "git checkout topic; git commit --allow-empty -m x",
        "git checkout -b topic; git commit --allow-empty -m x",
        "git checkout topic\ngit commit --allow-empty -m x",
        "git checkout topic || git commit --allow-empty -m x",
        "git switch -c topic; git merge story/S-9.01",
        "git checkout nonexistent 2>/dev/null; git reset --hard story/S-9.01",
        "git checkout topic; git push",
    ):
        code, err = call(p.root, command)
        assert code == 10, (command, err)
    # An unbroken run of && carries the threaded branch alone: a new branch
    # is not a guarded one, and a checkout of the story branch commits on
    # the story branch.
    for command in (
        "git checkout -b topic && git commit --allow-empty -m x",
        "git checkout topic && git status",
    ):
        code, err = call(p.root, command)
        assert code == 0, (command, err)


def test_the_unknown_branch_is_judged_as_a_guarded_one(tmp_path):
    """A detached checkout and a ``symbolic-ref`` of HEAD leave the branch
    the later segments meet unknown; an unknown branch is judged as a
    guarded one, and the reason says so
    (step4-rules-fix-3-C2-4)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git checkout --detach && git commit --allow-empty -m x",
        "git switch --detach && git commit --allow-empty -m x",
        "git symbolic-ref HEAD refs/heads/topic && git commit --allow-empty -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "an unknown branch" in err, (command, err)


def test_not_plain_segment_meets_the_threaded_branch(tmp_path):
    """The threaded branch also decides the not-plain segments: after a
    checkout of a guarded branch, a call the parse cannot read is judged on
    it, across the weak joiner too (step4-rules-fix-3-C2-4)."""
    p = rule_projects.story_project(tmp_path)
    code, err = call(p.root, "git checkout develop; FOO=$x git commit -m x",
                     cwd=p.worktree)
    assert code == 10, err
    assert "opaque_git" in err, err
    # Without a threading checkout the same call passes by position.
    code, err = call(p.root, "FOO=$x git commit -m x", cwd=p.worktree)
    assert code == 0, err


def test_pathspec_checkout_does_not_thread_the_branch(tmp_path):
    """A checkout after ``--`` restores paths, so it leaves the branch alone
    — one spelled with an expansion included
    (step4-rules-fix-3-C2-4)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git checkout -- src/x.py && git commit --allow-empty -m x",
        # A pathspec that exists nowhere yet reads as no branch either.
        "git checkout -- develop && git commit --allow-empty -m x",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)


def test_a_checkout_of_an_existing_path_is_a_pathspec(tmp_path):
    """An operand that names a file or a directory on disk is restored, not
    checked out as a branch: the later segments keep the disk branch
    (step4-rules-fix-3-C2-4)."""
    p = rule_projects.story_project(tmp_path)
    (p.worktree / "develop").mkdir()
    code, err = call(p.root,
                     "git checkout develop && git commit --allow-empty -m x",
                     cwd=p.worktree)
    assert code == 0, err


def test_comment_apostrophes_do_not_make_the_body_commands(tmp_path):
    """A ``#`` comment before a here-document must not swallow the opener
    with an apostrophe-opened quote: the body stays data
    (step4-rules-fix-4-C1-3)."""
    p = rule_projects.story_project(tmp_path)
    rule_projects.red(p)
    code, err = call(
        p.worktree,
        "# let's add the cleanup script\n"
        "cat <<'EOF' > src/clean.sh\nrm tests/test_sample.py\nEOF",
    )
    assert code == 0, err
    code, err = call(
        p.root,
        "# let's write the notes\n"
        "cat <<'EOF' > notes.md\ngit push origin develop\nEOF",
        cwd=p.worktree,
    )
    assert code == 0, err


def test_commit_message_punctuation_is_message_text(tmp_path):
    """A here-document message's own punctuation — an unbalanced ``)`` in a
    numbered list, a backticked note — is message text: the substitution
    spans are matched on the cut text, so the note's backticks run as
    nothing (step4-rules-fix-4-C1-3)."""
    p = rule_projects.story_project(tmp_path)
    command = (
        'git commit -m "$(cat <<\'EOF\'\nfix: two things\n\n'
        "1) the branch\n2) run `git push origin develop` later\nEOF\n)"
    )
    code, err = call(p.root, command, cwd=p.worktree)
    assert code == 0, err


def test_a_readable_command_strings_message_is_not_command_text(tmp_path):
    """Inside a plainly readable ``sh -c`` string, the commit's message is
    message text: the position scan reads the string's parsed segments,
    which leave the free-text values out (step4-rules-fix-4-C1-3)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        'bash -c \'git commit -m "fix: main push"\'',
        "bash -c 'git add -A && git commit -m \"feat: push the branch\"'",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)
        code, err = call(p.root, command)
        assert code == 10, (command, err)
        assert "opaque_git" in err, (command, err)


def test_heredoc_bodies_do_not_split_the_joined_segments(tmp_path):
    """A here-document opener keeps its line's joiners working: the segment
    after the opener is judged as itself, in both directions
    (step4-rules-fix-3-C2-1)."""
    p = rule_projects.story_project(tmp_path)
    for command, want, code_name in (
        ("git commit -F - <<'EOF' && git push origin HEAD:develop",
         10, "push_to_guarded"),
        ("cat <<'EOF' && git push origin HEAD:develop",
         10, "push_to_guarded"),
        ("cat <<'EOF' >/dev/null; git commit --allow-empty -m x",
         10, "commit_on_guarded"),
    ):
        cwd = p.worktree if code_name == "push_to_guarded" else p.root
        code, err = call(p.root, command, cwd=cwd)
        assert code == want, (command, err)
        assert code_name in err, (command, err)


def test_shell_spellings_outside_the_plain_forms_block(tmp_path):
    """The spellings of a shell call that run the operand: a command string
    after ``--`` is the command string every shell runs
    (step4-rules-fix-4-C1-4), the interpreter is matched by its basename, and
    a subshell piped into a shell carries the fed text
    (step4-rules-fix-4-C1-2)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "sh -c -- 'git push origin HEAD:develop'",
        "/bin/bash -c 'git push origin HEAD:develop'",
        "(echo 'git push origin HEAD:develop') | sh",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "opaque_git" in err, (command, err)


def test_programs_that_do_not_run_their_argument_are_not_git_bearing(tmp_path):
    """The argument of a program that does not run it — grep, rg,
    ``python3 -c`` — is data, whatever it names (decision ORCH-8,
    step4-rules-fix-4-C2-4): a builder's searches and interpreter one-liners
    pass in a story worktree, with the whole of the ordinary list behind
    them."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "grep -E 'git push|git pull' src",
        "grep -rn 'git push; git pull' .",
        "rg -n 'git checkout|git switch' src tests",
        'python3 -c "print(\'a\'); print(\'use git to push\')"',
        'python3 -c "import sys; print(\'run git push origin develop\')"',
        "rg -n todo src",
        "ls src",
        "cat src/main.rs",
        "wc -l src/main.rs",
        "head -5 src/main.rs",
        "python -m pytest -q",
        "uv run pytest -q",
        'python3 -c "print(1)"',
        "git mv src/main.rs src/next.rs",
        "git rm -q src/old.rs",
        # A shell word among the arguments of a data program is data too
        # (step4-rules-fix-5-C1-1), and the runners that pass no command on
        # are no git calls:
        "echo run bash -c 'git push origin develop' later",
        "printf '%s\\n' sh -c 'git push origin develop'",
        "printf '%s\\n' bash -lc 'git push origin develop'",
        "grep -rn -e bash -c 'git push origin develop' .",
        "echo next: git push origin develop",
        "find . -name '*.rs'",
        "which git",
        "printf '%s\\n' hello",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)


def test_mid_word_hash_hides_no_push(tmp_path):
    """A ``#`` inside a word — an URL's anchor, a ``wip#2`` message, ``x#1``
    on a here-document opener's line — is no comment: the push the line
    carries is still judged (step4-rules-fix-4-C2-1)."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "cat <<'EOF' > notes.md\nbody\nEOF\n"
        "curl -s https://example.com/a#b; git push origin develop",
        "cat <<'EOF' > notes.md\nbody\nEOF\n"
        "git add -A && git commit -m wip#2 && git push origin HEAD:develop",
        "git commit -m x#1 <<'EOF' && git push origin HEAD:develop\nbody\nEOF",
        "git push origin develop",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "push_to_guarded" in err, (command, err)


def test_a_second_line_behind_a_here_string_is_judged(tmp_path):
    """ORCH-10: a here-string and an arithmetic shift on the first line cut
    no here-document — the second line's plain command is judged."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        'grep -q x <<< "$v"\ngit push origin develop',
        "echo $((1<<3))\ngit push origin develop",
        "(( ${#a} << 1 ))\ngit push origin develop",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "push_to_guarded" in err, (command, err)


def test_a_real_heredoc_after_an_arithmetic_command_passes(tmp_path):
    """ORCH-10: the arithmetic command's ``<<`` takes no body, so the real
    here-document after it is still the data it is — a note naming git passes
    from the story worktree."""
    p = rule_projects.story_project(tmp_path)
    command = ("(( x << 1 ))\n"
               "cat <<EOF > notes.md\nrun git push origin develop later\nEOF")
    code, err = call(p.root, command, cwd=p.worktree)
    assert code == 0, err


def test_hash_in_message_and_two_openers_pass(tmp_path):
    """step4-rules-fix-4-C2-1: a ``#12`` in a commit message is message text
    beside a here-document, and a second opener behind a mid-word ``#`` on the
    opener's line takes its own body — the push in it is data, and the whole
    passes from the story worktree."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git commit -F - <<'EOF'\nfix: closes #12\nEOF",
        "cat <<'EOF' > notes.md\nbody\nEOF\ngit commit -m 'fix #12'",
        "cat <<A > n.md x#1 <<B\nbody\nA\ngit push origin develop\nB",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 0, (command, err)


def test_runners_whose_own_option_takes_a_command_string(tmp_path):
    """step4-rules-fix-5-C1-2: the ``-c`` operand of ``su``, ``flock`` and
    util-linux ``script``, and ``watch``'s command operand, are the commands
    those runners run as typed — a push in one blocks from the story
    worktree."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "watch -n 5 'git status; git push origin develop'",
        "su -c 'git status && git push origin develop'",
        "flock /tmp/l -c 'git status && git push origin develop'",
        "script -q -c 'git status; git push origin develop' /dev/null",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "opaque_git" in err, (command, err)


def test_missing_git_dir_blocks_where_unknown(tmp_path):
    """A literal git directory that cannot be resolved fails closed with
    ``where_unknown``, never with a rule error (step4-rules-fix-4-C2-3): the
    four-valued placement reaches the verb's judgement."""
    p = rule_projects.story_project(tmp_path)
    for command in (
        "git --git-dir=/nonexistent/x commit -m x",
        "GIT_DIR=/nonexistent/x git commit -m x",
        "git --git-dir=/nonexistent/x status",
    ):
        code, err = call(p.root, command, cwd=p.worktree)
        assert code == 10, (command, err)
        assert "where_unknown" in err, (command, err)
        assert "rule_error" not in err, (command, err)
