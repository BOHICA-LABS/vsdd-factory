---
kind: command
id: review-prepare
package: G3
sources: [BLUEPRINT.md#4.9, state.md#2.16, agents-skills.md#2.12]
---

# `vsdd review prepare`

For an on-demand review: writes the diff patch and returns the next free report path.

## Syntax

`vsdd review prepare <lens> [target]`

The eight lenses are the review skill's ([[skill:review]]): `specs`, `stories`, `code <story>`, `system`,
`extraction`, `diff [base]`, `security` and `ui`. `target` is the story for `code` (required there) and a
commit for `diff` (default `git merge-base HEAD <[branches].integration>`); another lens takes no target.

## What it does

"For an on-demand review: writes the diff patch and returns its path and the next free report path." The
`review` skill "first runs `vsdd review prepare <lens> [target]`, one command that writes the" patch, so the
reviewer's inputs and the report destination are chosen by code, not by the reviewer. `review diff` and
`review path` are one `review prepare`.

For `code` and `diff` the patch is the story's or the tree's diff, written by the one patch writer; for
`code` the story's worktree and its recorded base give the range, for `diff` the base is the target or the
merge default and the range ends at the head. `code` without a worktree or a base answers exit 1 with
"vsdd review prepare code: story <id> has no worktree to review."; `diff` whose base is no commit answers
exit 1 with git's line. The report is the reviewer's to create: the command only names
`.factory/reviews/<date>-<lens>-<n>.md`, `n` one above the highest number in a name
`<date>-<lens>-<n>.md` there, 1 for none, a stray name ignored.

## Who may call it

Main session (the command table's review row).

## Writes

The diff patch and the report path it names.

## Output and failure cases

Every answer carries the keys `lens`, `agent`, `method`, `patch`, `base`, `head`, `report` and `error`;
`patch`, `base` and `head` are filled for `code` and `diff` and empty for the other lenses. An unknown
lens, a missing or surplus target, and a target beginning `-` exit 2.

## Team use (decision D33; built when the build widens)

The report path is taken inside a sync ([[table:work-claim-checks]], T-MINT); the path is minted with
the report's skeleton, which the reviewer replaces. A failed mint refuses `not_minted` with the
mint's answer, and no path is handed out. A review that never ends leaves the skeleton in place: the
report is written over it, and a skeleton is a valid file of the kind.
