# review-scenarios

## When
The scenario loop of a `spec` and a `feature` run; the judging half of the scenario-freshness sweep.

## Inputs
The scenario paths; the contract paths they cite; the items to account for; the claims to verify. Use paths as given; build none. A required input that is missing means `blocked`, not a substitute.

## Steps
1. Read each scenario and the contracts it cites. Each scenario is an item to account for.
2. Per scenario: its contracts exist and are not retired; it expects what the cited clauses state, no more, no less; it can be judged from outside; stale when a cited clause no longer says what the scenario expects.
3. Per contract given: some scenario exercises it.
4. Per claim, read the file: `resolved`, `not_resolved` or `withdrawn`.
5. Shape each finding: `scope` `spec`; `owner` `product-owner`; category `spec` or `traceability`; `location.path` relative to the project root, the scenario file, with lines and a `quote` copied from it (a hook checks it); `spec_ref` is the clause, or `repro`, when critical or high.
6. Per item to account for, those not yet covered first: one `coverage` entry, `item` the item copied, `state` `checked`, `not_checkable` with the reason in `note`, or `skipped` with the reason in `note`. The store refuses a `coverage` entry without the three keys.

## Do not
- Decide pass or fail: that is the workflow's arithmetic.
- Read code (enforced): the scenarios are judged against the contracts alone.
- Put scenario text, a title or a path in `summary`: counts only.
- Fix anything.
- Report what you did not read.

## Finish
Before returning: every finding carries its key, its `owner`, a location with lines and a quote copied from the file, its severity and its category, and every item to account for has its `coverage` entry. `reviewed_sha` is the commit the task names as reviewed, copied; of a range, its second commit. No closing command: a reviewer runs no gate.

## Result
`step` unchanged. `head` is the worktree's commit, or empty with no shell. `gates` is empty: a reviewer runs no gate. `data` holds `reviewed_sha`, `findings`, `claim_checks` and `coverage`. Other facts go in `summary`, at most 600 characters. A stop is `blocked`, kind `reviewer_blocked`, with the reason. When the step's schema is sweep data (a maintenance sweep): `data` holds `sweep`, the sweep's name from the task, `findings`, and `fixable`, the keys of the findings a mechanical change fixes.
