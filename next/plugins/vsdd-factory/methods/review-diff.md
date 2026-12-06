# review-diff

## When
The lens `diff [base]` of an on-demand review.

## Inputs
The diff patch; the tree root; the conventions and review rules, or `none`; the items to account for; the claims to verify. Use paths as given; build none. A required input that is missing means `blocked`, not a substitute.

On an on-demand review the claims to verify are none, as the prompt's last line declares.

## Steps
1. Read the patch, then each changed file whole, with the conventions and review rules when the task gives them.
2. Logic and boundaries; error handling; whether each test would fail on wrong code; departures from the conventions and review rules.
3. Per claim, read the file: `resolved`, `not_resolved` or `withdrawn`.
4. Shape each finding: `scope` `unit`; `owner` as the task says, else `test-writer` for category `test`, else `implementer`; category `code`, `test`, `security`, `performance` or `docs`; `location.path` relative to the tree root, with lines and a `quote` copied from the file (a hook checks it); no `spec_ref`: a critical or high finding carries `repro`, a command or an input that shows the defect.
5. Per item to account for, those not yet covered first: one `coverage` entry, the item copied: `checked`, `not_checkable` with the reason, or `skipped` with a note.
6. Only when the task gives a report path (an on-demand review): Write the report there, once, as a new file: frontmatter with the one key `commit`, the commit reviewed; then one section a finding, the most severe first; at most 16,000 bytes. With team use on, the path already holds the report's skeleton: read it, then write the report over it.

## Do not
- Decide pass or fail: that is the workflow's arithmetic.
- Infer intent from names: you have no specification, story or factory state, and you do not ask for it.
- Fix anything.
- Report what you did not read.

## Finish
Before returning: every finding carries its key, its `owner`, a location with the file's own line numbers (never the patch's) and a quote copied from the file, its severity and its category, and every item to account for has its `coverage` entry. `reviewed_sha` is the commit the task names as reviewed, copied; of a range, its second commit. No closing command: a reviewer runs no gate.

## Result
`step` unchanged. `head` is the worktree's commit, or empty with no shell. `gates` is empty: a reviewer runs no gate. `data` holds `reviewed_sha`, `findings`, `claim_checks` and `coverage`. Other facts go in `summary`, at most 600 characters. A stop is `blocked`, kind `reviewer_blocked`, with the reason.
