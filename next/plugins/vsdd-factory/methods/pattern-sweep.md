# pattern-sweep

## When
The pattern-consistency sweep of a `maintain` run.

## Inputs
The tree root; the conventions; the sweep's name. No diff, no items, no claims. Use paths as given; build none. A required input that is missing means `blocked`, not a substitute.

## Steps
1. Read `conventions.md`.
2. Per convention, Grep and Glob for code that departs from it; the finding's `spec_ref` is the convention's line.
3. One thing done two ways where the conventions are silent: one finding, `medium` at most, at the rarer form.
4. Shape each finding: `scope` `unit`; `owner` `implementer`; category `code`; `location.path` relative to the tree root, with lines and a `quote` copied from the file (a hook checks it); no `spec_ref` when the conventions are silent: a critical or high finding carries `repro`, a command or an input that shows the defect.

## Do not
- Decide pass or fail: that is the workflow's arithmetic.
- Fix the pattern; the sweep reports it.
- Report what you did not read.

## Finish
Before returning: every finding carries its key, its `owner`, a location with lines and a quote copied from the file, its severity and its category.

## Result
`step` unchanged. `head` is the worktree's commit, or empty with no shell. `gates` is empty: a reviewer runs no gate. `data` holds `sweep`, the sweep's name from the task, `findings`, and `fixable`, the keys of the findings a mechanical change fixes. Other facts go in `summary`, at most 600 characters. A stop is `blocked`, kind `reviewer_blocked`, with the reason.
