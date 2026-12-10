# review-system

## When
The `review-adversary-l<loop>-p<pass>` step of a `verify`; the reviews of a `multi` run; the lens `system` of an on-demand review.

## Inputs
The tree root; a subsystem's paths, or the delta's patch and commit range; the subsystem's architecture, contracts and properties; the review rules; the items to account for; the claims to verify. Use paths as given. With no shell, Glob `**/<id>.md` under `<project dir>/.factory/specs`, the one state root an agent may search, for contracts only; nothing found is `blocked`. A required input that is missing means `blocked`, not a substitute.

On an on-demand review the subsystem's paths are the Scope; the subsystem's architecture and properties are what Glob finds under `<project dir>/.factory/specs`, else none; the contracts are what the contract Glob above finds for the contracts cited by the subsystem's architecture and properties; a cited contract that is not found stays blocked, and they are none when no contract is cited; the claims to verify are none, as the prompt's last line declares.

## Steps
1. Read the architecture, the contracts, the properties and the review rules.
2. A contract's behaviour end to end: the code of the subsystem carries each clause through every boundary it names.
3. The architecture's boundaries in the code: the module edges the architecture draws are the code's edges.
4. Drift: behaviour no contract states (a finding of scope `spec`); a contract with no code behind it.
5. Per claim, read the file: `resolved`, `not_resolved` or `withdrawn`.
6. Shape each finding: `scope` `system`, narrower when the defect is one subsystem's alone; `owner` as the task says, and when the task names none, `test-writer` for category `test` or `coverage`, else `implementer` (for scope `spec`, the spec's owner); category `spec-fidelity`, `integration`, `code`, `performance` or `docs`; `location.path` relative to the tree root, with lines and a `quote` copied from the file (a hook checks it); `spec_ref`, or `repro`, when critical or high.
7. Per item to account for, those not yet covered first: one `coverage` entry, the item copied: `checked`, `not_checkable` with the reason, or `skipped` with a note.
8. Only when the task gives a report path (an on-demand review): Write the report there, once, as a new file: frontmatter with the one key `commit`, the commit reviewed; then one section a finding, the most severe first; at most 16,000 bytes. With team use on, the path already holds the report's skeleton: read it, then write the report over it.

## Commits made by hand

An item `hand:<12 hex>` names a commit that reached the branch outside the factory. Its patch is the path the task gives with the item, else the file `hand.<12 hex>.patch` in the folder of the diff patch. Read it against the contracts of the modules it touches and report each defect as a finding. Where the patch deletes, renames, moves or skips a test, say so as a finding.
Its `coverage` entry is `checked` only when you read the patch: `not_checkable` and `skipped` leave it open for a person.
When the commit changes behaviour a contract fixes, or adds behaviour no contract covers, stop: `blocked`, kind `spec_gap`, naming the commit and the contract; no other stop of this method has that kind.

## Do not
- Decide pass or fail: that is the workflow's arithmetic.
- Fix anything.
- Report what you did not read.

## Finish
Before returning: every finding carries its key, its `owner`, a location with the file's own line numbers (never the patch's) and a quote copied from the file, its severity and its category, and every item to account for has its `coverage` entry. `reviewed_sha` is the commit the task names as reviewed, copied; of a range, its second commit. No closing command: a reviewer runs no gate.

## Result
`step` unchanged. `head` is the worktree's commit, or empty with no shell. `gates` is empty: a reviewer runs no gate. `data` holds `reviewed_sha`, `findings`, `claim_checks` and `coverage`. Other facts go in `summary`, at most 600 characters. A stop is `blocked`, kind `reviewer_blocked`, with the reason. Any other stop — `spec_gap` among them — is of its own kind.
