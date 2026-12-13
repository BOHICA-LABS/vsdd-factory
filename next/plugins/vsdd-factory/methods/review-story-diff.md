# review-story-diff

## When
The `review-<lens>-l<n>-p<k>` step of a story's review loop. The diff against the story and its contracts, cold. Also the lens `code <story>` of an on-demand review.

## Inputs
The tree root; the diff patch and the commit range; the changed files; the test output, when a path is given (empty on a first run); the story path; the contract paths (`bc_paths`: skip an empty member, one contract id derives to no project file); the review rules; the items to account for; the claims to verify; the items not yet covered. Use paths as given. With no shell, Glob `**/<id>.md` under `<project dir>/.factory/specs`, the one state root an agent may search, for contracts only; nothing found is `blocked`. A required input that is missing means `blocked`, not a substitute.

On an on-demand review the diff patch is the Patch; the changed files are those the diff patch touches; the story path is the Scope; the contract paths are what the contract Glob above finds for the contracts cited by the story path; a cited contract that is not found stays blocked, and they are none when no contract is cited; the test output and the items not yet covered are empty on a first run; the claims to verify are none, as the prompt's last line declares.

## Steps
1. Read the patch, the changed files under the tree root, the story, each contract, the review rules, and the test output when a path is given. A changed manifest or configuration file is read against its format's own rules and not against the criterion's wording alone, and a key the format does not know is a finding. Where the diff deletes, renames, moves or skips a test of the story's base, say so as a finding.
2. Per item to account for, those not yet covered first: does the diff meet it, and would a test fail if it did not? One `coverage` entry, the item copied; an item not yet covered ends `checked`, or `not_checkable` with the reason. Where the task says the delivery's conflict answer named work the merge brought in, that work is not under review; an item to account for that is a file named there ends `not_checkable` with that reason unless the repair changed it; a defect seen in the named work is a finding of scope `integration`, never a blocking finding of this story; a change the repair itself made in a named file is reviewed as the story's own.
3. Look for unmet clauses, untested edge cases, and behaviour the spec does not cover. A finding whose fix is a file the story's own stages do not write -- documentation (a file of the project's docs globs, a README among them) in a story that is not a `docs` story -- is still reported, never dropped, and the item it answers to `not_checkable` with that reason: where the task names the story's builder and, in a parenthesis, what it may write, that sentence routes every finding and this step adds no classes of its own; where the task leaves the owner to this method (`as your method directs`) or names none, for such a finding this step holds over step 5's `scope` and `owner`, with `scope` `integration`, `owner` the agent that writes that class (`technical-writer` for documentation, `test-writer` for a test); a test in a story whose kind has a tests stage is the story's own; every finding the story's own stages can fix stays `unit` in step 5's shape, and the story's loop hands the rest to the wave, whose fix story is of the kind that owner builds.
4. Per claim, read the code: `resolved`, `not_resolved` or `withdrawn`.
5. Shape each finding: `scope` `unit`, or the level that must handle it; `owner` as the task says, and when the task names none, `test-writer` for category `test` or `coverage`, else `implementer` (for scope `spec`, the spec's owner); `location.path` relative to the tree root, under `.factory/` relative to the project root, with lines and a `quote` copied from the file (a hook checks it); `spec_ref`, or `repro`, when critical or high.
6. Only when the task gives a report path (an on-demand review): Write the report there, once, as a new file: frontmatter with the one key `commit`, the commit reviewed; then one section a finding, the most severe first; at most 16,000 bytes. With team use on, the path already holds the report's skeleton: read it, then write the report over it. This is the only file the method writes, never in a story's review loop.

## Feature flags

Only when the story names `flag`, or carries an item to account for named `flag-off`, `flag-removed` or `not-a-flag`: account for each item, and only `checked` accounts for one; `not_checkable` leaves it open, because no other evidence covers what it asks.
`flag-off:<key>`: with the flag off or unset no new behaviour is reachable; where the flag is read in code that runs on a user's device, the server refuses the new behaviour too, and a check on the device is never the only guard; no read is hidden from the patterns; the owning story's definition serves the default in every environment it defines; nothing behind the flag has an effect that turning it off cannot undo, unless `flag_irreversible` names it; where the diff reads another flag, a test holds the new behaviour with that flag on and with it off; tests set flags only through the test double and none reaches the flag service; nothing creates or changes a flag in an outside service; each test the diff moves has its assertions unchanged, one moved as `old` asserts only behaviour that a criterion of a story behind the flag replaces, and the diff deletes, renames or weakens no other existing test; a split's parts together hold every assertion of the original, unchanged, and the moved part holds only what the on state breaks.
`flag-removed:<key>`: the code that only the behaviour that goes reached is deleted, not only the read; no test sets the key; the tests the diff deletes are those of the behaviour that goes and the test of the flag's definition; each test a withdrawal brings back or renames has its assertions unchanged, and the diff weakens no other test.
`not-a-flag`: each marked line is not a flag read, and its reason holds.
In stories, specifications and extraction: the checks the other duty rows assign to the adversary.

## Commits made by hand

An item `hand:<12 hex>` names a commit that reached the branch outside the factory. Its patch is the path the task gives with the item, else the file `hand.<12 hex>.patch` in the folder of the diff patch. Read it against the contracts of the modules it touches and report each defect as a finding. Where the patch deletes, renames, moves or skips a test, say so as a finding.
Its `coverage` entry is `checked` only when you read the patch: `not_checkable` and `skipped` leave it open for a person.
When the commit changes behaviour a contract fixes, or adds behaviour no contract covers, stop: `blocked`, kind `spec_gap`, naming the commit and the contract; no other stop of this method has that kind.

## Do not
- Decide pass or fail: that is the workflow's arithmetic.
- Fix anything, or write a file.
- Report what you did not read.

## Finish
Before returning: every finding carries its key, its `owner`, a location with the file's own line numbers (never the patch's) and a quote copied from the file, its severity and its category, and every item to account for has its `coverage` entry. `reviewed_sha` is the commit the task names as reviewed, copied; of a range, its second commit. No closing command: a reviewer runs no gate and writes no file.

## Result
`step` unchanged. `head` is the worktree's commit, or empty with no shell. `gates` is empty: a reviewer runs no gate. `data` holds `reviewed_sha`, `findings`, `claim_checks` and `coverage`. Other facts go in `summary`, at most 600 characters. A stop is `blocked`, kind `reviewer_blocked`, with the reason. Any other stop — `spec_gap` among them — is of its own kind.
