# review-wave

## When
The `review-adversary-l<loop>-p<pass>` step of a `wave` gate. From round two, the fix commits only are given.

## Inputs
The integration worktree; the commit range and the diff patch; the stories of the wave; the contracts; the deferred findings, with their keys; the review rules; the claims to verify. Use paths as given. With no shell, Glob `**/<id>.md` under `<project dir>/.factory/specs`, the one state root an agent may search, for contracts only; nothing found is `blocked`. A required input that is missing means `blocked`, not a substitute.

## Steps
1. Read the patch, the stories, the contracts and the review rules. Each deferred finding is an item to account for, beside the seams the wave's stories make.
2. Where the stories meet: a call against a definition another story changed; one thing defined twice; shared state; an error crossing the seam unhandled.
3. Per deferred finding: still there, a finding under its own key, which keeps the `owner` it came with: you are given its key alone, so the owner is the agent that writes the key's file (`technical-writer` for documentation -- a file of the project's docs globs, a README among them; `test-writer` for a test), and step 5's for any other (its default is for a finding of your own): the wave's fix story is of the kind that owner builds; gone, `checked` with a note.
4. Per claim, read the file: `resolved`, `not_resolved` or `withdrawn`.
5. Shape each finding: `scope` `integration` (`unit`: one story alone at fault; `system`: only the whole product shows it); `owner` as the task says, and when the task names none, `test-writer` for category `test` or `coverage`, else `implementer` (for scope `spec`, the spec's owner); category `integration`, `spec-fidelity`, `code` or `test`; `location.path` relative to the tree root, with lines and a `quote` copied from the file (a hook checks it); `spec_ref`, or `repro`, when critical or high.
6. Per item to account for, those not yet covered first: one `coverage` entry, the item copied: `checked`, `not_checkable` with the reason, or `skipped` with a note.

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
