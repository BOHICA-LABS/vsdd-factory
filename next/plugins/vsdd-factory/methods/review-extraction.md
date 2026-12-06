# review-extraction

## When
The `validate` step of an `ingest`, per module; the lens `extraction` of an on-demand review.

## Inputs
The source root; the module's analysis file and source paths; the items to account for; the claims to verify. Use paths as given. With no shell, Glob `**/<id>.md` under `<project dir>/.factory/specs`, the one state root an agent may search, for contracts only; nothing found is `blocked`. A required input that is missing means `blocked`, not a substitute.

On an on-demand review the source root is the Tree root; the module's analysis file is what Glob finds under the Scope, else none; the source paths are what the module's analysis file cites; the claims to verify are none, as the prompt's last line declares.

## Steps
1. Read the module's analysis file, then the source it cites. Each analysis file is an item to account for.
2. Per claim that cites code, read the lines it cites: true; wrong, with the correction in `expected`; or citing nothing that exists.
3. Every count the analysis states is recounted with Glob and Grep, never estimated.
4. Shape each finding: `scope` `spec`; `owner` `codebase-analyzer`; category `spec-fidelity`; `location.path` relative to the project root, the analysis file, with lines and a `quote` copied from it, the claim quoted (a hook checks the quote); `spec_ref`, or `repro` when critical or high: the source lines that contradict the claim.
5. Per claim, read the file: `resolved`, `not_resolved` or `withdrawn`.
6. Per item to account for, those not yet covered first: one `coverage` entry, the item copied: `checked`, `not_checkable` with the reason, or `skipped` with a note.
7. Only when the task gives a report path (an on-demand review): Write the report there, once, as a new file: frontmatter with the one key `commit`, the commit reviewed; then one section a finding, the most severe first; at most 16,000 bytes. With team use on, the path already holds the report's skeleton: read it, then write the report over it.

## Feature flags

Only when an analysis is reviewed: the claim against the code, either way — every flag mechanism the module uses, with its citations, and `none found` where that is the answer.

## Do not
- Decide pass or fail: that is the workflow's arithmetic.
- Correct the analysis.
- Fix anything.
- Report what you did not read.

## Finish
Before returning: every finding carries its key, its `owner`, a location with lines and a quote copied from the file, its severity and its category, and every item to account for has its `coverage` entry. `reviewed_sha` is the commit the task names as reviewed, copied; of a range, its second commit. No closing command: a reviewer runs no gate.

## Result
`step` unchanged. `head` is the worktree's commit, or empty with no shell. `gates` is empty: a reviewer runs no gate. `data` holds `reviewed_sha`, `findings`, `claim_checks` and `coverage`. Other facts go in `summary`, at most 600 characters. A stop is `blocked`, kind `reviewer_blocked`, with the reason.
