# review-stories

## When
The review of a `plan`; the lens `stories` of an on-demand review.

## Inputs
The story and epic paths; the contracts they cite; the module map; the items to account for; the claims to verify; the waves as scheduled, where the task gives them. Use paths as given. With no shell, Glob `**/<id>.md` under `<project dir>/.factory/specs`, the one state root an agent may search, for contracts only; nothing found is `blocked`. A required input that is missing means `blocked`, not a substitute.

On an on-demand review the story and epic paths are what Glob finds under the Scope, else none; the contracts they cite are what the contract Glob above finds for the contracts cited by the story and epic paths; a cited contract that is not found stays blocked, and they are none when no contract is cited; the module map is what Glob finds under `<project dir>/.factory/specs`, else none; the claims to verify are none, as the prompt's last line declares.

## Steps
1. Read the stories, the epics, the contracts they cite and the module map. Each story is an item to account for.
2. Per story: each acceptance criterion decidable by a test and traced to a contract clause (one headed `### AC-<N>` alone traces to none: no finding where the story lists no contract), and read against the stages of the story's kind and the project's configured commands: a criterion that asks for a file no stage of the kind writes (documentation outside a `docs` story; tests of the product's behaviour in a kind with no tests stage), or that no configured command decides (a build or an installation where `[commands] build` is empty), or that asks for a file no `paths` class holds, is a blocking finding, `owner` `story-writer`; the story's kind fits its work: a story whose criteria a test of the product's behaviour decides has a kind with a tests stage (`feature`, `fix`, `port`), a readiness chore keeps its own kind however its criteria cite contracts (the kind `chore`, one story of `E-0` a lack, its `impl_method` the lack's method: the kind's own for the scaffold (empty, or `repo-setup` written out), `toolchain` for the harness, `ci` for the CI, and `harness` is the verifier's kind, never the test harness's: a readiness story of another kind, one whose method is not its lack's, or one chore that stands for two lacks, is a blocking finding, `owner` `story-writer`), a `facade` story names the external service it fakes and the path of its recording, and a kind that does not fit is a blocking finding, `owner` `story-writer`; one story's size; dependencies declared, no cycle among them.
3. Across the plan: a clause in scope that no criterion covers, counted contract by contract: for each contract the stories cite, one `coverage` entry beside the stories', its `item` the contract's id, its `note` naming for each clause (`Behavior`, `Postconditions`, `Invariants`, `Edge cases`, `Test vectors`) the criterion that carries it, or the key of the finding where none does; two stories of one wave that write the same files with no order declared between them, counted wave by wave: for each wave of two or more stories one `coverage` entry, its `item` the wave's id, its `note` the files the stories share or the key of the finding (a readiness chore stands alone in a wave before every other story and no story is admitted before it is delivered: no story owes a declared dependency on one); each story read against the stories it depends on: one whose criteria they already deliver, or whose criteria are only tests of what they deliver, and a chore criterion that needs a later story's change, are blocking findings, `owner` `story-writer`: the same behaviour in two stories is the question, not a file clash.
4. Per claim, read the file: `resolved`, `not_resolved` or `withdrawn`.
5. Shape each finding: `scope` `spec`; `owner` `story-writer`, or the contract's owner when the contract is wrong; category `spec` or `traceability`; `location.path` relative to the project root, with lines and a `quote` copied from the file (a hook checks it); `spec_ref`, or `repro`, when critical or high.
6. Per item to account for, those not yet covered first: one `coverage` entry, the item copied: `checked`, `not_checkable` with the reason, or `skipped` with a note.
7. Only when the task gives a report path (an on-demand review): Write the report there, once, as a new file: frontmatter with the one key `commit`, the commit reviewed; then one section a finding, the most severe first; at most 16,000 bytes. With team use on, the path already holds the report's skeleton: read it, then write the report over it.

## Feature flags

Only when stories are reviewed: account for the adversary's flag duty — each exemption, each lifetime and removal condition, each permanent flag's two reasons, each `flag_irreversible`, whether a story behind a flag has an effect it does not name, each `flag_change` against the request it answers, and the planned stories against the record's heading "Existing flag reads".

## Do not
- Decide pass or fail: that is the workflow's arithmetic.
- Fix anything.
- Report what you did not read.

## Finish
Before returning: every finding carries its key, its `owner`, a location with lines and a quote copied from the file, its severity and its category, and every item to account for has its `coverage` entry. `reviewed_sha` is the commit the task names as reviewed, copied; of a range, its second commit. No closing command: a reviewer runs no gate.

## Result
`step` unchanged. `head` is the worktree's commit, or empty with no shell. `gates` is empty: a reviewer runs no gate. `data` holds `reviewed_sha`, `findings`, `claim_checks` and `coverage`. Other facts go in `summary`, at most 600 characters. A stop is `blocked`, kind `reviewer_blocked`, with the reason.
