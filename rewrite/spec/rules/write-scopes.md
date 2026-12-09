---
kind: rule
id: write-scopes
package: H3
sources: [hooks.md#2.10, hooks.md#2.11.2, hooks.md#2.7, BLUEPRINT.md#5.4, BLUEPRINT.md#4.3]
---

# write-scopes

Enforces the write half of the information walls, keyed on the calling agent's type, from
[[table:walls]] and [[table:path-classes]].

| Registration | |
|---|---|
| Kind | gate |
| Runs on | `PreToolUse`, tools `Edit`, `Write`, `MultiEdit`, `NotebookEdit`, `Bash` |
| Result | `Block` |
| Fails | closed — "the write would land; the agent can simply retry once the fault is fixed" |
| Relax | locked (decision D12) |

## The checks

`write-scopes` evaluates, for a target path P and the caller's row:

1. P is in a class whose `write` is `none` or `code`: block. This makes reference code read-only, and
   makes evidence, the decision and closure records and the project configuration unforgeable by a tool
   call.
2. P's class is not one the row's `write` list grants, and P is not in `tmp`: block, with the class's
   `route` sentence as the fix. This is what makes a reviewer read-only apart from its report and stops
   an architect from rewriting a contract. A state path's classes are every class whose globs match
   it; the write is granted when the row grants any of them, after check 1 has refused a match that
   is code-only or none (P3SEAM-23). A `project` or `own-worktree` grant covers every path of that
   region outside the state directory, classified or not; a path no class matches is blocked for a row
   that grants neither. A path reached through a symlink is judged where the call names it and where
   it lands, and both must pass. Where the filesystem folds case, a path is classed by its spelling
   on disk. A file tool's write outside the project and the temporary directory is blocked for every
   caller, but the main session's into Claude Code's own memory folder for this project —
   `<config>/projects/<this project's slug>/memory/`, the slug Claude Code derives from the session
   directory, every character outside letters and digits becoming a dash (probe round 8), and the
   memory folder of the directory the payload's `transcript_path` names
   (`<config>/projects/<slug>/`), in the spelling given and resolved — or into
   `<config>/plans/`. For a path in
   the product tree, "P's class" is the one class
   the precedence of [[table:path-classes]] gives it, not every class whose globs match. So
   `src/parser/tests.rs` is in `tests`: the test-writer may write it, before and after red, and the
   implementer, whose row grants `source` and `manifests`, may not. A product path in no class is
   blocked, with the `[paths]` line to add — the class named by the file where the product knows it, a
   manifest or a doc, named only where the printed pattern answers it: the file's own name or the root
   docs directory; else the caller's first product grant — and the person's command
   (`vsdd config set paths.<class> ...`, the merged list the line reads) named beside it,
   for a row that grants a product class; a row
   that grants neither a product class nor a region is refused the class. A readable shell write to an
   unclassified target is not measured — the spike row's alone is, refused unless a form of the
   target lies in the row's own worktrees or the tmp region (finding WR-spike-bounds-8) (see "What
   the rule reads in a Bash call"). A grant with
   `@<method>` counts only in a
   story whose resolved method for the caller's own stage (its `impl_method` for the implement
   agent, `tests_method` for the tests agent) is that one.
3. The grant is `:create` and P already exists: block — unless a covering grant carries the caller's
   stage by its method and the story's base, the commit the story's worktree was cut from, provably
   does not hold P: then P is the story's own, and the row
   that may create it may write it again, edit it, move it or remove it. A link
   whose target is absent is an existing P, asked of the name where the link stands and of the place
   it lands — directory resolved, last component not followed — free only as the story's own link,
   refused where the base holds an entry at either name or no story, base or answer can be read.
   Where no story, no base or no git answer can be read, P is not a file of one link inside the
   story's own worktree, a name of the base's directory equals P's own under the walls' fold (case
   or Unicode normalisation) on any file system, or the file system resolves a name of the base's
   directory to P's own file, the block stands. The base question is answered only from the objects
   of one `git cat-file --batch` call with no pathspec that the rule hashes itself, each object
   verified by its own hash. A file of the base
   that a call the walls do not refuse has moved to a new path is read
   as the story's own; the walls' own gap behind it is another round's. This is the one
   create-only question, and it
   is asked a second time from the same tables by [[rule:step-results]], over a result's `artifacts`
   against the state repository: a caller whose row may only create a file cannot name as its
   artifact a file the repository held before the run began (ORCH-182). The survey's set-aside that
   keeps an attempt's file untracked between the runs is [[topic:survey-leftovers]].
4. The call is a `Bash` command that writes into the state directory (a redirect, `tee`, `sed -i`,
   `perl -i`, `cp`, `mv`, `rm`, `touch`, `truncate`, `dd of=`, `ln`, and a `git checkout`, `git
   restore`, `git rm` or `git mv` of a path): block for every caller, with the
   fix "use the Edit or Write tool, or the vsdd command". A call to the `vsdd` command is not a shell
   write.
5. P contains a state-directory segment, or the path P resolves to contains one below the project's
   root (or anywhere, when it lies outside the root), and neither lies in the project's one state
   directory (the classic case is a relative `.factory/...` path written from inside a
   worktree; a link of another name to a stray `.factory` is judged by its destination, ORCH-699):
   block, and print the correct absolute path.
6. The row has `story_only` and P is project code outside a story worktree: block. A builder cannot
   change the main checkout or the integration worktree.
7. P is in the state directory and the project's condition is any condition but `ready`: block, and
   name `/vsdd-factory:status --fix`. State is never written into a directory that is not mounted.

8. P, in any of its forms, lies in the project and has a path component named `.git`, compared
   without regard to case — a repository's own directory, a file below it, a worktree's own `.git`
   entry, a hub member's: block, for every caller and for the file tools and a readable shell write
   alike, with the fix "tell the person; what git itself changes is asked of git". Git and the
   `vsdd` command write a repository's own directory; no tool call does. The check is consulted
   last, after every other check has passed each form, so a call another check refuses keeps its
   code and its remedy; the forms are the rule's own, and for a shell word that holds `..` the
   physical form is asked beside them, for this check alone. Only the components below the project's
   resolved root are read: a project kept under a folder named `.git` stays writable. What a person
   does: the change such a file needs is made in a terminal of their own — `git config ...` for a
   setting, an editor for a hook or the exclude file — or by the git or `vsdd` command itself. What
   the check does not cover, a limit and not a promise, the class names alone: git's own
   subcommands, which the git rules judge; a shell write the reader names no target for; a write
   whose named target is the folder that holds a git directory (a recursive copy, a move or a
   removal of the folder); a second name made by a hard link; a git directory that holds no
   component named `.git` (a bare repository, a separate git directory); a name the file system
   folds onto `.git` otherwise than by case; a git directory outside the project or under the
   temporary directory; and a read or a copy out of a git directory (ORCH-1471). Beyond these, the
   four classes of the design's part 5 that this page does not name are the hooks' general limits,
   named where they stand: the list above is a limit and not the whole.

Check 5 applies to reads as well: [[rule:read-walls]] blocks a `Read`, `Grep` or `Glob` of a path that
is, or resolves to, a stray `.factory` in a linked worktree and prints the correct path, so an agent
cannot read a stray copy.

## What the rule reads in a Bash call

A shell write is blocked only when its target is read (the forms of
[[rule:tests-first]] and `vsdd.hooks.writes`), also inside what a segment runs within itself, where the parser reads it and a check reaches it: the state directory, a stray
state path (check 5), a class no tool may write, or a product class the caller's row does not
grant. A shell write to a path no class matches passes (D4), but not into a git directory (check 8), and every target outside the
project of a caller other than the main session does too. The spike row's unclassified shell target is instead
refused unless a form of it lies in the row's own worktrees or the tmp region (WR-spike-bounds-8). The main session's shell write outside the project
is measured as check 2 measures a file tool, the platform's allowance of probe round 8 (platform
item 77; D39 answer 6). A `/dev` device is judged form by form: the
process-relative names — `/dev/stdin`, `/dev/stdout`, `/dev/stderr`, `/dev/fd/<n>` — pass on
their spelling before the forms exist (the hook process cannot resolve them); every other form of
a target spelled under `/dev` runs the checks like any other, and a main-session form
in the plugin or outside region passes when the target, normalised lexically, or that form's path
is `/dev` or under `/dev/` — the target's spelling (a `/dev` name can resolve outside `/dev`, as Linux's `/dev/log` does), and
the form's (a project file can be a link to a device, `logs/debug.log` -> `/dev/null`). A memory folder passes when it is the payload's `transcript_path` directory — `<config>/projects/<slug>/`, the project folder the platform derives (platform-proven-3, item 55) — followed by `memory/`, as the payload spells it and resolved; or
`<config>/projects/<derived slug>/memory/`, the slug from the governing project root and the call's
directory, each as the core spells it and resolved (the slug follows the directory Claude Code runs in). Or under `<config>/plans/`. Any other shell target outside the project answers `outside_project`. The reader resolves a
write through a link the command itself makes; a write through a link whose maker has a word it
cannot read whole is refused for a caller under a create-only grant or a class wall — make the link in a
call of its own (ORCH-1792; the limits page names what it does not read). Nothing else measures a
shell write: read a story's diff for files outside `[paths]`. The checks a shell write can still
meet are `stray_state_path`, `shell_state_write`, `state_unmounted`, `class_read_only`,
`class_code_only`, `create_only`, `outside_project`, `config_invalid`,
`story_only`, `class_not_granted` (an `@<method>` grant that does not hold answers it too),
`unread_link` (ORCH-1792) and `git_directory`.

## Grant suffixes

Complete list ([[table:walls]]): `:create` (new files only, and the story's own: a file its base
does not hold); `:frozen` on `tests`;
`:before-red` on
`source`; and `@<method>`, which limits a grant to a story whose resolved method for the caller's own
stage is the one named (`source:create@repo-setup` on the implementer side, `tests:create@repo-setup`
likewise — for `devops`, whose own stage is the implement stage, both match the story's
`impl_method`). `source:create@repo-setup` is what lets `devops` create the first source and test files
of an empty repository in the scaffold chore story, and nowhere else. `source:create@toolchain`,
`tests:create@toolchain` and `harness:create@toolchain` are the same shape for the harness chore: in a
chore story whose resolved implement method is `toolchain` — the codebase with no suite whose test
command names a runner — `devops` may create new files of the class `harness` — that runner and a first
test among them — and the files the story made, wherever the configuration classes the runner's folder; a
change of a harness file of the base stays blocked.

## Case table

Cases in `tests/hooks/cases/write-scopes.toml`, because the first wave of every greenfield project
depends on them. Every case's expected block carries the code of the rule's block table
(`stray_state_path`, `shell_state_write`, `state_unmounted`, `class_read_only`, `class_code_only`,
`outside_project`, `config_invalid`, `story_only`, `unclassified`, `create_only`,
`class_not_granted`, `git_directory`):

- `devops` creates `Cargo.toml` and `src/main.rs` in a chore story with method `repo-setup` (allowed).
- `devops` creates `src/main.rs` in a chore story with method `ci` (blocked).
- `devops` creates `tests/e2e/smoke.sh` in the chore story with method `repo-setup` (allowed:
  `tests:create@repo-setup` matches the story's resolved implement method, which is the caller's own
  stage, although a chore has no tests stage of its own).
- `devops` creates `tools/junit_runner.py` and a first test in a chore story with method
  `toolchain` (allowed: the harness chore of a codebase with no suite).
- `devops` creates `tools/junit_runner.py` in a chore story with method `toolchain` whose
  `[paths]` classes the runner's folder as `harness` (allowed: `harness:create@toolchain` —
  the same harness chore wherever the configuration classes the runner's folder).
- `devops` changes a source file of the base in that chore story (blocked: the `@toolchain` grant
  carries new files and the story's own).
- `devops` writes again the runner it created in that chore story (allowed: the file the story's
  base does not hold is the story's own).
- the spike runner writes any file into a story worktree (blocked: the story worktree is neither the
  worktree that holds its working directory nor one its ledger entry records — the `own-worktree`
  definition in [[table:path-classes]]).
- the implementer adds a dependency line to `Cargo.toml` in a story worktree (allowed; the dependency
  decision comes at delivery).
- the implementer edits `.github/workflows/ci.yml` (blocked, route: a chore story).
- the verifier creates `fuzz/fuzz_targets/parse.rs` in a harness story (allowed).
- the test-writer edits `src/parser/tests.rs` after red (allowed).
- the implementer edits `src/parser/tests.rs` (blocked).
- a row that grants a product class writes `scripts/build.sh` when no class matches it (blocked,
  with the `[paths]` line to add); a row that grants neither a product class nor a region is
  refused the class; a readable shell write to an unclassified target passes — the spike row's
  refused, unless a form of the target lies in the row's own worktrees or the tmp region (finding
  WR-spike-bounds-8).

Limits of the walls are stated plainly in [[topic:information-walls]] and [[topic:risks-hooks]]: the
shell is not sandboxed, so the `Bash` checks are heuristics, and tools the runner cannot inspect are
handled by keeping them off walled agents.

Spike containment (the spike runner may write only its own worktree and `tmp`) is part of
[[rule:spike-bounds]] and the spike row of [[table:walls]].

## Shipped scripts only (decision D36; built when the build widens)

Not on the thin slice path. Every launch result invites the model to edit the run's saved script,
which lies under the session's own directory, and to launch it again ([[topic:platform-proven-4]],
item 66). That file is outside the project, so check 2 blocks the edit already. For a target
`workflows/scripts/*.js` under a session directory the block's fix line says where such a change
belongs: a workflow of your own is kept as a file in the project and started from there, which
decision D36 does not judge, and a factory workflow is changed by its maintainers and reaches a
project by a release
([[topic:script-origin-routes]], "A person's own workflows"). It adds no check and blocks nothing new.
