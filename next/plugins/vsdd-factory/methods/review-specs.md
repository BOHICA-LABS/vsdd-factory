# review-specs

## When
The spec loop of a `spec` and a `feature` run, once a review unit; the review of an `ingest`; the lens `specs` of an on-demand review.

## Inputs
The unit's files; the contracts of the unit; the brief, where the task names one; where the task says the project has no brief, the change request at the path the task gives; the review rules; the items to account for; the claims to verify. Use paths as given. With no shell, Glob `**/<id>.md` under `<project dir>/.factory/specs`, the one state root an agent may search, for contracts only; nothing found is `blocked`. A required input that is missing means `blocked`, not a substitute.

On an on-demand review the unit's files are what Glob finds under the Scope, else none; the contracts of the unit are what the contract Glob above finds; a cited contract that is not found stays blocked, and they are none when no contract is cited; the brief is the brief.md Glob finds under `<project dir>/.factory/specs`, else none; the claims to verify are none, as the prompt's last line declares.

## Steps
1. Read the unit's files, the brief and the review rules. Each contract of the unit is an item to account for.
2. Per contract: a test can decide it; one reading; no conflict with the other files of the unit.
3. Across the unit: behaviour the brief asks for that no contract states — where the task says the project has none, behaviour the request asks for that no contract states; a contract nothing asks for; an id resolving to no file; a recovered contract against its analysis. At a specification the levels read: `high` is two normative statements a test or a builder would have to choose between (contracts, the error taxonomy, the interfaces, the requirements, a property, a decision's choice), behaviour the brief or the request demands that no contract states, or a contract no test can decide; `medium` is a statement of the analysis around them (the domain files, the risks, the glossary, a record's reasons) that disagrees with a normative statement, or a gap with a concrete consequence that no contract covers; `low` is wording, a citation of the wrong id, a stale status.
4. Per claim, read the file: `resolved`, `not_resolved` or `withdrawn`. A `not_resolved` claim whose key you raise again carries a `note`: one sentence on what changed since it was raised; without it a lower rating does not count.
5. Shape each finding: `scope` `spec`; `owner` the file's planner (`product-owner`, `architect`, `ux-designer`; `codebase-analyzer` for an analysis file); category `spec` or `traceability`; `location.path` relative to the project root, with lines and a `quote` copied from the file (a hook checks it); `spec_ref`, or `repro`, when critical or high.
6. Per item to account for, those not yet covered first: one `coverage` entry, `item` the item copied, `state` `checked`, `not_checkable` with the reason in `note`, or `skipped` with the reason in `note`. The store refuses a `coverage` entry without the three keys.
7. Only when the task gives a report path (an on-demand review): Write the report there, once, as a new file: frontmatter with the one key `commit`, the commit reviewed; then one section a finding, the most severe first; at most 16,000 bytes. With team use on, the path already holds the report's skeleton: read it, then write the report over it.

## Feature flags

Only when a specification is reviewed: the stated source against the brief, the request or the analysis; the reasons and alternatives of a researched choice; the patterns against the reads the analysis cites, and that no bypass pattern matches configuration reads in general; a fate under "Existing flag reads" for every mechanism the analysis found; a `standard` other than `openfeature` against what "Interface" states about an SDK for each language; and `removal = "auto"`, and each key the table leaves empty, against "Definitions and keys".

## Do not
- Decide pass or fail: that is the workflow's arithmetic.
- Design the fix.
- Fix anything.
- Report what you did not read.

## Finish
Before returning: every finding carries its key, its `owner`, a location with lines and a quote copied from the file, its severity and its category, and every item to account for has its `coverage` entry. `reviewed_sha` is the commit the task names as reviewed, copied; of a range, its second commit. No closing command: a reviewer runs no gate.

## Result
`step` unchanged. `head` is the worktree's commit, or empty with no shell. `gates` is empty: a reviewer runs no gate. `data` holds `reviewed_sha`, `findings`, `claim_checks` and `coverage`. Other facts go in `summary`, at most 600 characters. A stop is `blocked`, kind `reviewer_blocked`, with the reason.
