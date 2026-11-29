---
kind: packaging
id: sandbox-needs
package: T1
sources: [packaging.md#2.10, BLUEPRINT.md#5.5]
---

# What a sandboxed Bash tool must allow

The tool and the hook runner need these, and `vsdd doctor` ([[command:doctor]]), run through the Bash tool by
`setup`, tests each one and names the one that fails:

| Need | Why |
|---|---|
| Write access to `.factory/` | State, records, the event log |
| Write access to `.worktrees/` | Story, integration and named-spike worktrees |
| Write access to `.git/worktrees/` | Git's own files for every linked worktree (index, `HEAD`, logs): a commit in `.factory/`, in a story worktree or in the integration worktree, and `git worktree add` |
| Where commits are signed: the gpg home and its agent socket | The local merge commit and any commit made in the product, which the person's git signs |
| Write access to the `uv` cache directory (`uv cache dir`) | `uv run` opens it on every hook and tool call |
| Write access to `~/.cache/vsdd-factory/` | Python bytecode, kept out of the installed plugin |
| Network to the git remote | Fetch, push of story branches and of the state branch |
| Network to `api.github.com` | `gh`: pull requests, CI status, the merge |

A sandboxed session lacks the `.git/worktrees/` row by default: with the sandbox on and nothing granted, every
write there is refused with `Operation not permitted` (a signed commit fails too; [[topic:platform-proven-2]],
item 41). What lifts that wall and what does not is the table of item 72 of [[topic:platform-proven-5]]: an
exclusion lifts it only for a command it matches as a whole, and no allowance has been shown for the factory's
own git calls. So the requirement stands in 1.0: a factory run needs the Bash sandbox off ([[doc:platform]],
"Headless runs"). The route a later probe tries ([[package:B8]], ledger entry PR7-4) is one helper through
which the factory makes every git write, excluded as a whole command; the requirement is revisited only when
that probe shows a step, a hook and a detached worker committing in a linked worktree with the sandbox on.
The doctor tests the row by running `git update-index --force-write-index` in the existing linked worktree, the
`.factory` mount's, under the store's `flush.lock`, as a commit does: exit 0 is the pass, and the row answers
`unmeasured` when a foreign `index.lock` sits there (the lock stays) or another run holds the flush lock. Adding a
worktree is not the test: a refused `git worktree add -b` leaves its branch behind. The signing row answers
`skipped` unless `commit.gpgsign` is true; then it runs `git commit-tree -S` on the empty tree with
`GIT_OBJECT_DIRECTORY` pointed into a private directory removed afterwards, so the probe's object never lands in
the repository, and it names the one fix: the gpg home and its agent socket, or the sandbox off.

With the sandbox on, the tool and the hook runner also differ in their temporary folder: a Bash child's
`TMPDIR` is `/tmp/claude-<uid>`, while a hook process and an unsandboxed Bash call see the per-user temporary
folder ([[topic:platform-proven-6]], item 80). A path one of them builds under `TMPDIR` is not where the other
looks. Nothing else of ledger entry PR8-4 is shown yet: the writes to the npm, Playwright and Puppeteer caches
and the allowances a sandboxed run would have to name wait for a later leg ([[package:B8]], with the sandbox
legs of PR7-4), and the table gains no row for them before that leg has run.

A missing Python 3.11 or newer is not something the plugin fixes. `vsdd doctor` starts through the launcher with
`--no-python-downloads`, so it cannot start on the very machine that lacks one; the launcher's message names the
terminal command, `uv python install 3.12`, and that is the one fix ([[packaging:cli-entry]]). There is no
`vsdd doctor --fix`.

Built and tested by package T1, "the sandbox needs each tested" ([[package:T1]]).
