# security-review

## When
The `review-security-reviewer-l<n>-p<k>` step of a story's review loop, and the security review of a system. The diff, or the system, through the security lens. Also `security-r<k>` of a wave gate and of `verify`, the audit of an ingest, the dependency triage of `maintain`, and the lens `security`.

## Inputs
The tree root or module list; the diff patch and the commit range; the scanner output paths; the test output when a path is given; the story path; the contract paths (`bc_paths`: skip an empty member); the review rules; the items to account for; the claims to verify. Use paths as given. With no shell, Glob `**/<id>.md` under `<project dir>/.factory/specs`, the one state root an agent may search, for contracts only; nothing found is `blocked`. A required input that is missing means `blocked`, not a substitute.

On an on-demand review the scanner output paths are none; the test output is none unless a path is given; the story path is none; the contract paths are what the contract Glob above finds; a cited contract that is not found stays blocked, and they are none when no contract is cited; the claims to verify are none, as the prompt's last line declares.

## Steps
1. Read the patch or the modules, the contracts, the review rules, and the scanner output given.
2. Review through the security lens: input handling, injection, authentication, authorisation, secrets, path and request forgery, cryptography, error leakage, new dependencies.
3. Per item to account for: one `coverage` entry, the item copied; `checked` only for an item you examined for security defects, else `skipped` with a note.
4. Per claim, read the code: `resolved`, `not_resolved` or `withdrawn`.
Each scanner entry given becomes a finding, or is dismissed with a reason.
5. In an ingest only: Write the audit once, as a new file, at the path the task gives (frontmatter `title` and `pass`), and name it in `artifacts`.
6. Only when the task gives a report path (an on-demand review): Write the report there, once, as a new file: frontmatter with the one key `commit`, the commit reviewed; then one section a finding, the most severe first; at most 16,000 bytes. Steps 5 and 6 are the only files the method writes, never in a story's review loop.

## Do not
- Put project code in a web query.
- Return an empty finding list in place of a refusal: unable or unwilling to review means `blocked`.
- Decide pass or fail, fix, or write a file.

## Finish
Before returning: each finding carries its key, its `owner`, a location with lines and a quote copied from the file, its severity and its category (`security`, the CWE id first in `title`), and every item to account for has its `coverage` entry. `reviewed_sha` is the second commit of the range in the task. No closing command: a reviewer runs no gate and writes no file.

## Result
`step` unchanged. `head` is the worktree's commit, or empty with no shell. `gates` is empty: a reviewer runs no gate. `data` holds `reviewed_sha`, `findings`, `claim_checks` and `coverage`. Other facts go in `summary`, at most 600 characters. A stop is `blocked`, kind `reviewer_blocked`, with the reason. When the step's schema is sweep data (a maintenance sweep): `data` holds `sweep`, the sweep's name from the task, `findings`, and `fixable`, the keys of the findings a mechanical change fixes.
