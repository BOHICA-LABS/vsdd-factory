# review-story-diff

## When
The `review-<lens>-l<n>-p<k>` step of a story's review loop. The diff against the story and its contracts, cold. Also the lens `code <story>` of an on-demand review.

## Inputs
The tree root; the diff patch and the commit range; the changed files; the test output, when a path is given (empty on a first run); the story path; the contract paths (`bc_paths`: skip an empty member, one contract id derives to no project file); the review rules; the items to account for; the claims to verify; the items not yet covered. Use paths as given. With no shell, Glob `**/<id>.md` under `<project dir>/.factory/specs`, the one state root an agent may search, for contracts only; nothing found is `blocked`. A required input that is missing means `blocked`, not a substitute.

On an on-demand review the diff patch is the Patch; the changed files are those the diff patch touches; the story path is the Scope; the contract paths are what the contract Glob above finds for the contracts cited by the story path; a cited contract that is not found stays blocked, and they are none when no contract is cited; the test output and the items not yet covered are empty on a first run; the claims to verify are none, as the prompt's last line declares.

## Steps
1. Read the patch, the changed files under the tree root, the story, each contract, the review rules, and the test output when a path is given.
2. Per item to account for, those not yet covered first: does the diff meet it, and would a test fail if it did not? One `coverage` entry, the item copied; an item not yet covered ends `checked`, or `not_checkable` with the reason.
3. Look for unmet clauses, untested edge cases, and behaviour the spec does not cover.
4. Per claim, read the code: `resolved`, `not_resolved` or `withdrawn`.
5. Shape each finding: `scope` `unit`, or the level that must handle it; `owner` as the task says, and when the task names none, `test-writer` for category `test` or `coverage`, else `implementer` (for scope `spec`, the spec's owner); `location.path` relative to the tree root, under `.factory/` relative to the project root, with lines and a `quote` copied from the file (a hook checks it); `spec_ref`, or `repro`, when critical or high.
6. Only when the task gives a report path (an on-demand review): Write the report there, once, as a new file: frontmatter with the one key `commit`, the commit reviewed; then one section a finding, the most severe first; at most 16,000 bytes. This is the only file the method writes, never in a story's review loop.

## Do not
- Decide pass or fail: that is the workflow's arithmetic.
- Fix anything, or write a file.
- Report what you did not read.

## Finish
Before returning: every finding carries its key, its `owner`, a location with lines and a quote copied from the file, its severity and its category, and every item to account for has its `coverage` entry. `reviewed_sha` is the second commit of the range in the task. No closing command: a reviewer runs no gate and writes no file.

## Result
`step` unchanged. `head` is the worktree's commit, or empty with no shell. `gates` is empty: a reviewer runs no gate. `data` holds `reviewed_sha`, `findings`, `claim_checks` and `coverage`. Other facts go in `summary`, at most 600 characters. A stop is `blocked`, kind `reviewer_blocked`, with the reason.
