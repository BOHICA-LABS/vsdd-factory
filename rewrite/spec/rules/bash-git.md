---
kind: rule
id: bash-git
package: H2
sources: [hooks.md#2.10, hooks.md#2.11.1, hooks.md#2.11.6, BLUEPRINT.md#2.1]
---

# bash-git

Carries over the old `verify-git-push` and `block-ai-attribution`, with the same reason codes so the
old test cases can be harvested.

| Registration | |
|---|---|
| Kind | gate |
| Runs on | `PreToolUse`, tool `Bash` |
| Result | `Block` |
| Fails | closed — "the actions are irreversible" |
| Relax | yes; `attribution = "block"` (commit messages and pull request text) is the shown key (hooks.md 2.6) |
| Spike exemption | no (the safety rules still apply inside a spike) |

Adopted decision D11: the old git rules hold as default gates — no AI attribution in commits or pull
requests, no `--no-verify`, no force push, no direct push or commit to protected branches — on by
default, each relaxable per project by a person.

## What it checks

Blocked:

- `git push --force` and `-f` (with `--force-with-lease` allowed here, and a push onto the
  integration or release branch [[rule:merge-guard]]'s).
- `--no-verify`, `-n` on commit (an `n` before the first of `mFCctSu` in a bundle), `--no-gpg-sign`,
  and `-c core.hooksPath=`.
- AI attribution (the eleven old patterns) in a commit message or in pull request text — a rebase's
  `--trailer` value is read as a commit message's is, the trailer alone, and a rebase that carries
  `--trailer` at all is refused, at every strength of `attribution`, for git writes a rebase's
  trailer in forms the check cannot all read. A commit's, merge's or tag's own `--trailer` value is
  read as git reads it — split at its first `:` or `=`, the blanks around the separator dropped, the
  key's case folded — so a key of the patterns in any spelling answers as the colon form does, and a
  key the check cannot resolve (an alias, a prefix of a configured key) has its value read as the
  colon form reads a `Co-authored-by:` value, no more and no less — it names an AI when the value
  begins with a name of the patterns, ending before a character that is no letter or digit — while a
  value with no key before its first `:` or `=` (only blanks before the separator, or none at all —
  git writes a trailer there too, and its separator may come from configuration the check does not
  read) is searched whole: an AI's name as a word of the text before the first `<`, begun at its
  start, after a blank, or after a character that is no letter, digit or hyphen, so an address or a
  hyphenated person's name does not name one; a value that names an AI is refused, fail closed, under
  the `ai_attribution_trailer` code. The
  patterns are matched over the text with markdown links flattened and runs of white space
  collapsed, so the platform's own footer line, `Generated with [Claude Code](...)`, is held; the
  value-carrying letters of a bundle (`-am`, `-qm`, `-aF`) are read as `-m` and `-F` are.
  `attribution` is `block` (the default), `advise` or `off`, for this check alone.
- A command family the caller's row does not grant (see [[table:command-families]] and
  [[table:walls]]).
- For spikes: a `spike/*` branch leaving its sandbox — nobody may merge, cherry-pick or rebase a
  `spike/*` ref onto another branch, or open a pull request whose head is one; the pull request's
  `--head` (or `-H`, spelled attached or apart) is judged wherever the call runs, in a spike worktree
  or out of one. The spike runner's row grants no push, no merge and no pull request.

Pushes and merges onto the integration and release branches belong to [[rule:merge-guard]].

## Parsing

Like [[rule:bash-destructive]], it works on a parsed command. It reads what the command points at: a
commit made with `git commit -F <file>` has its message file scanned for attribution; the old hook
scanned only the command string.

## Limit

The rule blocks what it reads: a command called by its own name with literal words. A script, an
interpreter, an alias, an unknown wrapper or a path held in a variable is not read, and nothing else
measures these actions: commit work before a risky command. A message the rule cannot read (a `-F`
file absent at the call, unreadable or named with an expansion; an `-m` value that is one variable)
passes, with an advice that says so.

The host tool's calls are read through the tables of the delivery host module; the rule spells the
tool nowhere.
