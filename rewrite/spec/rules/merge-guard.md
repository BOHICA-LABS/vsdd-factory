---
kind: rule
id: merge-guard
package: H5
sources: [hooks.md#2.10, hooks.md#2.11.4, BLUEPRINT.md#5.4]
---

# merge-guard

Implements `pipeline.md` guard G2 and `packaging.md` need H5: no agent merges into, or pushes to, the
integration or release branch except through the tool.

| Registration | |
|---|---|
| Kind | gate |
| Runs on | `PreToolUse`, tool `Bash` |
| Result | `Block` |
| Fails | closed — "the actions are irreversible" |
| Relax | yes |

## What it checks

The rule reads the tool call's text and decides in two steps; it does not enumerate spellings.

A segment ([[topic:rule-model]]) is *git-bearing* when one of its words, after quote removal, is `git`
or ends in `/git` — for an opaque segment, when its text holds `git` as a word; a parsed segment
whose arguments hold a command string its program runs — a
shell word (`sh`, `bash`, `dash`, `zsh`, `ksh`) followed by a `c`-carrying option among them
(`sh -c '…'`, `script -q /dev/null sh -c '…'`, `find … -exec sh -c '…' …`) — is read the same way, the
string's words running as typed. `echo`, `printf`, `grep`, `egrep`, `fgrep`, `rg`, `cat`, `ls`, `wc`,
`head`, `tail` and `which` are data programs: no command string is read and no git word is counted
among their arguments, for they run nothing an argument names (`echo run bash -c 'git push origin
develop' later` and `echo next: git push origin develop` pass; step4-rules-fix-5-C1-1). The command
strings of the runners that do run one are read where their own grammar takes them: the `-c` operand
of `su`, `flock` and util-linux `script`, and `watch`'s command operand
(step4-rules-fix-5-C1-2). The argument of any other program that does not run it — the quoted pattern
of `grep` or `rg`, the code of `python3 -c` — is data, whatever joiners it holds
(decision ORCH-8, step4-rules-fix-4-C2-4). A segment that is not git-bearing is not judged:
`grep -rn "git push" .` is not a git call.

A git-bearing segment is *plain* when its program is git itself, reached directly or through a
wrapper whose option grammar the parser's wrapper table knows; every global option before the verb
is in the one table of git's separate-value globals (`-C`, `-c`, `--git-dir`, `--work-tree`,
`--namespace`, `--super-prefix`, `--config-env`, `--attr-source` — `--exec-path` takes no separate
value); the verb is a literal word of git's own command list, so an aliased verb (`ci` for
`commit`) is not plain; and no word of the command holds a dollar sign or a backtick, except
inside the value of a free-text option (`-m`/`--message`, `-F`/`--file`). A governed verb's
options must each be one its own option table knows, spelled out in full: an abbreviated spelling
(`--forc`), a bundle holding a governed letter (`branch -qf`), an unknown option (`update-ref
--stdin`), or a value attached to a branch-resetting letter (`-Cmain`, `-Bmain`,
`--force-create=main`) makes the call not plain. A `-c`, `--config-env` or `GIT_CONFIG_*` key that
redirects what a verb means — `alias.*`, `push.*`, `remote.<name>.push` — and a `git config` write
of such a key are not plain either. A plain segment is judged as below, at the place git would
act: the git directory when `--git-dir` or `GIT_DIR` names one — the last `--git-dir` given, the
project found from it (symlinks resolved), the main checkout's root — else the
segment's own directory, which every `-C` threads in order (the last standing) and a wrapper's
`--chdir` sets; a `--chroot` leaves the directory unknowable. The branch judged is the place's `HEAD` by `hooks.gitfs.head_name` ([[topic:hook-runner]]), only git's
forms: a branch for exactly `ref: refs/heads/<name>` + newline, `<name>` past the
refname check, the loose file, if it exists, an id, no symbolic ref, read in the common
directory, `commondir` only in git's form, `../..` or an absolute path, one newline, else
unreadable, `packed-refs` on newlines, ending with one; detached, an id + newline; every
other state unreadable, judged guarded, the reason says so, the remedy a person's:
`git switch <branch>` rewrites `HEAD` (the rulings on widen-rules-order-r5-C1-1 and
-r7-C1-2). A substitution inside a
free-text value runs as its own command and is judged under the same rules, the value's
here-document bodies cut out before the substitution spans are matched (step4-rules-fix-4-C1-3). A
segment whose own directory is in no factory project is still judged when one of those names a
place inside one.

A git-bearing segment that is not plain is not read further: it blocks with `opaque_git`, unless
position alone shows it harmless — its directory is known and inside a factory project, the branch
checked out there is not guarded, and its text names no guarded branch (by letter case too on macOS,
whose file system answers `Main` for `main`), no `-C`, no `--git-dir`, no `--work-tree`, no `GIT_DIR`
or `GIT_WORK_TREE`, no `cd`, `pushd` or `popd` word, and none of the verbs that can reach another
branch from anywhere (`push`, `fetch`, `pull`, `update-ref`, `symbolic-ref`, `branch`, `switch`,
`checkout`, `rebase`, `worktree`, `send-pack`, `fast-import`, `filter-branch`). What a segment runs
inside itself (a subshell, a `$(…)` or backtick span, the command string of `sh -c` and its family)
is read as commands of its own, three levels deep at most, each judged at its own place. One rule
holds for every substitution span, whatever word carries it (the finding WR-rules-order-3): a span
that was read ran as commands of its own and its word is scanned without it, while a span that
cannot be read leaves the segment judged by position, its raw text scanned whole, the free-text
values included. The position scan spares a substitution span only where it cannot carry what the
scan reads: an operand span after a literal verb is data to git, its commands judged as the
segment's inner or its raw text scanned unread, while a span riding the program word, a global
option before the verb (its value included), or the verb word is never spared by it (the finding
WR-rules-order-C1-1). A git call whose verb, a literal word, is a
read verb (`status`, `diff`, `log`, `show`,
`rev-parse`, `rev-list`, `ls-files`, `ls-tree`, `cat-file`, `blame`, `grep`, `describe`,
`merge-base`, `shortlog`) moves no branch whatever its other words are and wherever it runs: it is
not judged; only what its substitutions run is. The exception is a configuration key or an
environment name whose value is a command git runs — `core.fsmonitor`, `core.sshCommand`,
`core.editor`, `core.hooksPath`, `core.askPass`,
`diff.external`, a `filter.*.clean`/`smudge`/`process`, a `diff.*.textconv`/`command`,
`merge.*.driver`,
`core.pager`, `pager.<command>`, a key ending in `.program` (`gpg.program`,
`gpg.<format>.program`), `credential.helper`, `sequence.editor`,
`GIT_EXTERNAL_DIFF`, `GIT_PAGER`, `GIT_EDITOR`, `GIT_SEQUENCE_EDITOR`, `GIT_SSH`,
`GIT_SSH_COMMAND`, `GIT_ASKPASS` —: the value is read as a command of the call's own, parsed at
the segment's place, and a value that runs no git (a pager boolean, `cat`, `less -R`, `true`)
leaves the call plain (the finding WR-rules-order-C1-2). A branch named `hotfix/<anything>` is
guarded like
them in every project, by letter case too on macOS. In a hub every judged call is blocked
(`hub_not_built`); under an invalid `factory.toml` one that the fallback names would pass is
blocked (`config_invalid`). An option of a governed verb that takes a separate value (`push -o`,
`--push-option`, `--repo`, `--receive-pack`, `--exec`; `checkout -b`, `-B`, `--orphan`,
`--conflict`, `--pathspec-from-file`; `switch -c`, `--create`, `-C`, `--force-create`, `--orphan`,
`--conflict`; `rebase --onto`, `-C`, `-x`, `--exec`, `-X`, `-s`, `--strategy`, `--whitespace`)
consumes the next word. A segment in no
factory project blocks when its text carries a reach into one: a `-C`, a `--git-dir` or
`--work-tree`, a `GIT_DIR`/`GIT_WORK_TREE` spelling, a `cd`, or a far verb. So a builder's
`timeout 60 git commit -m x` passes in a story worktree and blocks where the integration branch is
checked out; `timeout 60 git push origin develop` blocks everywhere. `builtin cd` is read as `cd`;
an arithmetic command is opaque. A here-document a shell
interpreter (`sh`, `bash`, `dash`, `zsh`, `ksh`) reads is the commands themselves and rides the
segment's text; the body `cat`, `tee` or `git commit -F -` reads is data and does not. The body is cut
after an opener — `<<` or `<<-` followed by a delimiter word: a here-string (`<<<`) and a `<<` inside
an arithmetic expansion or an arithmetic command open nothing, and a `#` comments only at the start of
a word, so the line an `a#b`, `x#1` or `${#x}` sits on keeps its commands and redirects
(ORCH-10, step4-rules-fix-4-C2-1). A shell
interpreter running a command string — `sh -c` and every spelling of its family (`bash -lc`, `sh -ec`,
`dash -c`, `zsh -c`), also behind a wrapper — is an opaque segment that carries the command string as
its text, and a shell that reads a pipe or a here-document, with no `-c` and no script operand, is
opaque carrying the text fed to it; the position test decides for both, as for any git-bearing segment
the parse cannot read — and its scan reads a plainly readable command string's own parsed segments,
the free-text values left out (step4-rules-fix-4-C1-3). A shell command string is read through for
`tests-first` only when it is itself plainly readable (decision ORCH-8). The branch a plain segment is judged on is threaded through
the command: a `checkout` or `switch` in an earlier segment that names a branch sets what the later
segments at the same place meet — the place keyed by its worktree root, so one worktree met through its
root or through a subdirectory shares the branch — and the branch carries only across an unbroken run of
`&&`, for a checkout that fails leaves HEAD where it was; across a `;`, a newline, `||`, `|` or `&` the
later segment is judged on the disk branch as well, and blocks when either branch is guarded or unknown.
A name that is not literal, a detached checkout (`--detach`, the `-d` of either verb), `switch -`,
`checkout -`, `checkout @{-N}` and a `symbolic-ref` of `HEAD` leave the branch
unknown,
an unknown branch is judged as a guarded one and named so in the reason, and a two-argument `rebase` is
judged by its own row above, which is what names the branch it rewrites
(step4-rules-fix-3-C2-4, step4-rules-fix-4-C1-1). An export, a
declaration or a bare assignment of `GIT_DIR` or `GIT_WORK_TREE` before a program that is not that
segment's own git call — and an opaque segment whose text names either — makes every later
git-bearing segment `where_unknown`, which blocks. A `cd`, `pushd` or `popd` that is an element of a
pipeline moves no
later segment when another element follows it, and leaves the directory unknown when it is the last.
A git call in a `{ ... }` body — a function
definition — runs where its function is called, a place the definition's directory does not give, and
is not plain. A place the rule cannot read is `rule_error`, never a silent pass.

The plain judgements, at the place git would act:

- a tool call that runs the host tool's merge command (`host.MERGE_ARGV`)
  (`direct_merge`);
- `git merge`, `git rebase`, `git cherry-pick`, `git revert` or `git am` while the integration or
  release branch is checked out (each adds a commit) (`integrate_on_guarded`); a `git rebase` under
  way is continued, aborted, skipped or quit by its control options (`--continue`, `--abort`,
  `--skip`, `--quit`, `--edit-todo`, `--show-current-patch`), and is judged on the branch the
  rebase state of the place's git directory names, resolved as
  git resolves it, accepted only as git's discovery accepts — a `HEAD` as git's
  `validate_headref` takes one (`hooks.gitfs.read_head`), `objects/` and `refs/` under the
  common directory, a failing `.git` walked past, a named git directory held to the same test,
  judged guarded otherwise — a working directory's own `rebase-merge` is never read
  (widen-rules-order-r4-C1-1) — reading `rebase-merge/head-name`, then
  `rebase-apply/head-name` — an absent or unreadable name judged guarded, and blocked
  while one is checked out at the place, whose attached head the rebase's commits
  land on (WR-rules-order-C2-2) (`integrate_on_guarded`);
- `git commit` (including `--amend`) and a `git reset` that moves the branch while one of those
  branches is checked out — most in local delivery mode, where the integration branch is the product
  branch (`commit_on_guarded`);
- `git push` and `git send-pack` whose target is one of those branches, including `HEAD:<branch>`
  forms, `@` for the checked-out branch, and a bare push from one of them (`push_to_guarded`);
- a command that moves, replaces or deletes one of those branches without checking it out —
  `git update-ref` or `git symbolic-ref` naming it, a `git branch` mutator naming it, a
  `git switch -C` or `git checkout -B` creating or resetting it, and a `git fetch`, `git pull` or
  `git push` refspec whose destination is it (`moves_guarded_branch`);
- `git filter-branch` while one of those branches is checked out, or naming one
  (`integrate_on_guarded`, `moves_guarded_branch`); `git fast-import` writes refs from stdin, unreadable to the parse, and is never plain.

A segment in no factory project is not judged, while a plain git call whose directory is unknowable
blocks `where_unknown`. Every block's fix line says to run the git command by itself, from the
story worktree, and names the governed subcommands (the constant `GOVERNED`: `story deliver`,
`release`); for the main session it names `/vsdd-factory:feature`.

The rule applies to every caller, the main session included, whatever command families the caller's row
grants.

There is no `vsdd pr-merge` subcommand: merging is a library function inside `story deliver`, so no
caller can merge with only a head-commit check.

The checks that make a merge legitimate are the tool's, in code: the list under "What it refuses" in
[[command:story-deliver]]. A `gh` or `git` process the tool starts is not a tool call and is unseen by hooks.

## Limit

The rule reads the text of a tool call. It cannot see git run by a script, make or an interpreter, and
a git command can be written in more forms than its reading follows, so one it does not follow can
pass. What is merged is guaranteed by delivery's own checks ([[command:story-deliver]]). What protects
the two branches from such a move in each delivery mode, and that no guard at the ref is built for
1.0, is decision D38 ([[doc:decisions-later]]).

The rule guards against what an agent writes in ordinary work, on purpose or by mistake, and it is not
widened to chase spellings. A form found to pass that would change a guarded branch gets a reading and
a blocked case only when it is ordinary: git called by its own name with literal words, as a person
would type the command, alone or joined to other commands; or any form that a run's own record shows
an agent wrote. Every other form found stays inside this limit and gets neither. This limit
covers only the forms the reading above does not follow. Where "What it checks" covers a form and the
code does not do what it says, that is a defect: the code is fixed and the form gets a blocked case,
whatever the form. Such are a form that
needs something to change what its words mean (an alias, a configuration key or environment variable
that redirects a verb or a place, an expansion, glob or brace in the program or in a branch name,
`eval`, a function, `CDPATH` for a bare relative `cd`), a ref written as git resolves it but nobody
types it (`heads/<name>`, a wildcard, a bare `:`), a `update-ref` or `symbolic-ref` reached through
`HEAD`, a `checkout --track origin/<branch>`, a `bash -o <option> -c`, text piped to `bash -`, a
symlinked place, and the program reached through an expansion, a glob or an alias. Package H5's
builder makes that call for each form found,
and its reviewer checks each call.

## Boundary with bash-git

The command-family grants live in [[table:command-families]] and [[rule:bash-git]]; whatever commits
to, merges into, pushes to or moves the integration and release branches is this rule's subject. A person
may still commit to their own integration branch in a terminal: hooks see tool calls only.
