# security-review

## When
The `review-security-reviewer-l<loop>-p<pass>` step of a `story`'s review loop, of a `wave` gate and of a `verify`; the `security` step of an `ingest`'s synthesize; the dependency triage of a `maintain` run; the reviews of a `multi` run; the lens `security`. The diff, or the system, through the security lens.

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
6. Only when the task gives a report path (an on-demand review): Write the report there, once, as a new file: frontmatter with the one key `commit`, the commit reviewed; then one section a finding, the most severe first; at most 16,000 bytes. With team use on, the path already holds the report's skeleton: read it, then write the report over it. Steps 5 and 6 are the only files the method writes, never in a story's review loop.

## Feature flags

Only when the story cites a contract in `flags.contracts`: account for the item `flag-system`, and only `checked` accounts for one; `not_checkable` leaves it open. The fallback is returned when the source fails, and the product starts while the source cannot be reached; the suite's setup installs the test double for every test and takes its values from the override variable, and while that variable is set nothing connects to the flag source; a client cannot turn on, through the override or its own copy of the flag values, what the server does not allow; no key or secret of the flag source is in the diff; nothing creates or changes a flag in an outside service at build, test or start; the evaluation context sends the flag source no personal data the contracts do not allow.

## Do not
- Put project code in a web query.
- Return an empty finding list in place of a refusal: unable or unwilling to review means `blocked`.
- Decide pass or fail, fix, or write a file.

## Finish
Before returning: each finding carries its key, its `owner`, a location with the file's own line numbers (never the patch's) and a quote copied from the file, its severity and its category (`security`, the CWE id first in `title`), and every item to account for has its `coverage` entry. `reviewed_sha` is the commit the task names as reviewed, copied; of a range, its second commit. No closing command: a reviewer runs no gate and writes no file.

## Result
`step` unchanged. `head` is the worktree's commit, or empty with no shell. `gates` is empty: a reviewer runs no gate. `data` holds `reviewed_sha`, `findings`, `claim_checks` and `coverage`. Other facts go in `summary`, at most 600 characters. A stop is `blocked`, kind `reviewer_blocked`, with the reason. When the step's schema is sweep data (a maintenance sweep): `data` holds `sweep`, the sweep's name from the task, `findings`, and `fixable`, the keys of the findings a mechanical change fixes.
