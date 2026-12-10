---
kind: rule
id: bash-destructive
package: H2
sources: [hooks.md#2.10, hooks.md#2.11.1]
---

# bash-destructive

Carries over the old `destructive-command-guard`, with the same reason codes so the old test cases can
be harvested.

| Registration | |
|---|---|
| Kind | gate |
| Runs on | `PreToolUse`, tool `Bash` |
| Result | `Block` |
| Fails | closed — "the actions are irreversible" |
| Relax | yes; `allow_pr_close = true` is the shown key (hooks.md 2.6) |
| Spike exemption | no (the safety rules still apply inside a spike) |

## What it checks

It works on a parsed command (segments, tokens, redirect targets), not the whole string — this removes
the old false positives (a commit message that mentions `git reset --hard` was blocked) and the old
misses (`rm -r -f`, `rm --recursive`). An option of `rm`, `git rm` and the mode programs is read only
before the first `--`, after which every word is an operand: `rm -- -rf src` names two operands and
recurses nothing, while `rm -rf -- src` recurses and blocks — save that a mode program's
`--recursive` is read wherever it stands, failing closed: `chmod 777 -- --recursive .` blocks.

Blocked:

- Recursive `rm` of `/`, `~`, `$HOME`, `*`, `.*`.
- Recursive delete (`rm -r`, `find -delete`, `find -exec rm`) that would destroy a file of the
  state directory or the project's `source` and `tests` classes; what git ignores may go whole.
- Delete, truncate or clobbering redirect of a state file.
- `git reset --hard`, `git clean -f` (not a dry run), `git checkout -- .`, `git restore .`
  (`--staged` alone passes), `git stash drop` and `clear`.
- `git branch -D` of a protected branch (and `-d` with `-f`), `git filter-branch`,
  `git filter-repo`, `git reflog expire --expire=now`, `git gc --prune=now`,
  `git worktree remove --force`, wherever it points.
- `gh repo delete`, `gh release delete`, `gh issue delete`, `gh pr close`.
- `curl`, `wget` or `fetch` piped into a shell, or into an interpreter that reads its program from
  the pipe. A pipeline inside a brace group or a parenthesised subshell is read as one at the top
  level, and inside a command string. A group or a subshell standing as a stage of the pipe is read
  by its inner level: it is the downloader when the top level's own carry is set at the end of any
  of its inner pipe runs — `{ curl …; echo a; } | sh` and `(curl … | tee x.out) | sh` block — and a
  reader when any member that reads the group's standard input runs the pipe as a program, so
  `curl … | (cd /tmp && sh)` blocks while `curl … | (cd /tmp && jq .)` passes. A run of the group's
  members whose first member reads the group's standard input starts with the download that stands
  before the group, so a member that passes its input on carries the download to the group's end:
  `curl … | (cat) | sh` and `curl … | { tee i.log; } | sh` block, and
  `curl … | (cat >/dev/null; echo hi) | sh` blocks too, because the sink is not read.
- Recursive `chmod` or `chown` on protected paths.

The recursive forms are read inside the command string a segment hands to a program that runs it on
this machine — `su -c`, `watch`, `flock -c`, `script -c`, `strace`, `find -exec` — by the reader the
download's clauses already ask, judged as the segment's own: `su -c 'rm -rf src'` blocks as
`bash -c 'rm -rf src'` does. Where the delete's target inside a `find -exec` is the placeholder
`{}`, the paths `find` starts at are judged, a find with no start path starting at the working
directory. A string handed to `ssh` or to `docker exec` is not read — a path of this project means
nothing on another machine. The placeholder inside a shell's string that `find -exec` runs is not
judged by the start paths; a `watch` command typed as several words and a remover that `strace`
runs directly are not read; a string that one of the six programs hands on to another of the six
is not read. These limits are the topic page's.

Inside a spike worktree the "discard work" commands (`git reset --hard`, `git clean -f`,
`git checkout -- .`, `git restore .`, `git stash drop`) are allowed when the command has no `cd`, `-C`,
`--git-dir` or `--work-tree` that points elsewhere, because a spike worktree is disposable. The
exemption holds when the segment sits in a spike, no git directory or work tree is named, and no
segment of the command sets `GIT_DIR` or `GIT_WORK_TREE`.

A recursive delete is measured before it is refused: one `git ls-files` child lists what the delete
would destroy that git does not ignore, and the target blocks when a listed file is of the `source` or
`tests` class. A target the measure cannot read through — a nested repository, an unreadable file, a
`git` child that fails, two worktrees in one call, over 2,000 paths — is refused loudly, never passed. The delete's own worktree is the one holding the place the command runs in; only the
tool removes a worktree directory, and a sibling worktree's contents are a person's to name.

## Limit

The rule's limit of forms is a topic of its own: [[topic:bash-destructive-limit]].

## Siblings

Command families are in [[table:command-families]]; the git-side rule is [[rule:bash-git]]; shell
writes into the state directory are [[rule:write-scopes]] check 4.
