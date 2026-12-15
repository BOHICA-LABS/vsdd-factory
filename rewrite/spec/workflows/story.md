---
kind: workflow
id: story
package: W2
sources: [pipeline.md#2.3, pipeline.md#2.5, pipeline.md#2.9.1, pipeline.md#2.9.13, BLUEPRINT.md#4.5, BLUEPRINT.md#4.6, BLUEPRINT.md#5.1]
---

# `story`

The one per-story playbook: failing tests, implementation, review to convergence, evidence, merge.

Arguments: `story` (required), `repo`. When called by a parent it also receives `position` (the story
unit), `run_id`, `project_dir` and `limits` (with `agents` set to `story_agents`, and the child's
share of spikes), and skips its own survey and checkpoint. Nesting rule: `wave`, `feature`, `verify`,
`maintain` and `multi` may call `story`. Nothing else is ever called as a child, and `story` contains
no `workflow()` call. A static test enforces both. Only `story` is ever called by another workflow,
and it calls none.

Preconditions (standalone): the specification is approved; the story is admitted (it is in an open
wave, or a fast route or a fix round admitted it); its dependencies are delivered; `[commands]` is
configured. See [[table:preconditions]].

Where a child's unit comes from. A story that was planned gets its unit from the parent's survey. A
story written after the survey (the one story of a fast route, a readiness chore, a fix story from a
gate) gets it from the command that admits it: `vsdd gate plan --story <id> --run <id>` for a story
the story-writer just wrote, and `vsdd story new-fix` (or the `fix_units` of a failing
`vsdd gate wave`) for fix stories. Admission checks the story, records it in the run and in the
cycle's closure records, creates the branch `story/<id>` from its base ([[topic:worktrees]]) and the
worktree, all under the parent's lock, and returns the full story unit of [[schema:story-unit]]. A parent may pass only a unit the tool returned to this run:
every gate and `vsdd story deliver` check that the story is recorded in the run they are given, that
its worktree exists at the recorded path and that its branch descends from the recorded base, and
refuse otherwise. A garbled unit therefore stops at the first gate and delivers nothing. See
[[topic:story-admission]].

## Stages in order

Position order: `ready`, `red`, `green`, `reviewed`, `evidenced`, `delivered`; what puts a story at each
is defined in [[topic:story-life]]. Each stage runs when the position is before the named position. The
script skeleton is [[topic:story-script]]. A story admitted over a dependency of its cycle that a person
descoped carries one `descope_notes` line for each such dependency in its unit, and the script hands the
line to every builder and reviewer of the story beside the conventions; a unit with no such dependency
carries none.

### survey (standalone only)

- Step and agent: `survey`, clerk.
- Given: story id.
- Returns: survey.
- Gate: every precondition met — the specification is approved, the story is admitted, its
  dependencies are delivered, `[commands]` is configured.
- Checked again by: the command refuses otherwise.
- A missing tool: when the survey's relay answers `ok: false` with the error `vsdd_not_on_path` (the
  call ended 127: [[topic:platform-proven-10]], item 99), the script does not ask again and dispatches no
  builder; the run ends `blocked` with a summary that names the cause and the remedy.

### tests (when the position is before `red`)

- Step and agent: `tests`, test-writer (builder). Method by story kind, from [[table:step-methods]]:
  `failing-tests` (`feature`; it includes the stubs), `regression-test` (`fix`),
  `equivalence-tests` (`port`); `ui-tests` or `e2e-tests` when the story's `tests_method` key says so.
  No tests stage for `facade`, `docs`, `chore`, `harness`.
- Given: worktree, story file path, contract ids, the red-gate command.
- Returns: step result with the red gate.
- Gate: `r.status == "done" && g(r,"red").passed && g(r,"red").sha == r.head`. On failure one retry
  with the gate's failure text, then blocked.
- Checked again by hook: source files in the story worktree cannot be written until red evidence
  exists.

What the red gate requires and freezes is [[command:gate-red]].

### implement (when the position is before `green`)

- Step and agent: `implement`, the agent and method the story's kind selects (implementer,
  technical-writer, devops or verifier; all builder), from [[table:story-kinds]].
- Given: as above, and the green-gate command.
- Returns: step result with the green gate.
- Gate: same test with `green`.
- Checked again by: hook (tests frozen at the red gate are read-only to builders) and tool (delivery
  needs green evidence for the head commit).
- A wrong frozen test. The implementer may not edit a frozen test. When it finds one wrong it returns
  `blocked` and lists the test in `test_defects` ([[schema:implement-data]]). The script then runs one
  test-writer step, `test-defects`, with the method `test-fixes`, ending with `vsdd gate red --refreeze`,
  and the implement step once more with the test-writer's answer. A second `blocked` ends the run
  blocked. A harness scenario covers it.

What the green gate requires is [[command:gate-green]]; the script reads `diff_patch`, `test_output`
and, with `--since`, `changed_files` from its result.

Fixing a frozen test. A review finding of category `test` (for example "this test cannot fail") is the
test-writer's to fix, and the hook lets it change a frozen test. Its fix step ends with the re-freeze
([[command:gate-red]], Re-freezing). A strengthened test that now fails has found the defect the weak
one hid, so in the same fix pass the story kind's implement agent follows the test-writer and makes it
pass, ending with the green gate. The green gate compares against the latest red or re-freeze record.
A harness scenario covers a weak-test finding fixed this way, with a strengthened test that fails
until the implementer changes the code.

### review (when the position is before `reviewed`)

- Step and agent: `review-<lens>-l<n>-p<k>`: adversary, plus security-reviewer when the story's module
  is critical or high or the story is flagged security (reviewer). `fix-<who>-l<n>-p<k>`: the story
  kind's implement agent ([[table:story-kinds]]) with `fix-findings`, and, when the kind has a red
  gate, the test-writer with `test-fixes` beside it for the findings whose `owner` the review task
  gave to the test-writer (S5P-N10); when a pass has both, the test-writer runs first, and the
  story kind's implement agent also follows it when the test-writer's result holds no passing green
  entry, because a strengthened test may then fail on the current code. `arbitrate-l<n>`: architect
  (planner). `<n>` is the review loop (1 for the full diff, then one per delivery round) and `<k>`
  the pass; both are also in each step's identity ([[topic:verdicts]]).
- Given: the method, the tree root, the latest diff patch path (from the survey for the first pass,
  then the `diff_patch` of the last green gate result), the test output path, the review-rules path,
  story file, contract ids, the acceptance criteria to account for, the structured claims from the
  previous pass. A fixer is given the findings inline. In a kind with no red gate the review task
  names the kind's implement agent as each finding's owner, with what it may write (its granted
  classes; on a create-only grant at the story's method, a new source or test file or one this
  story created; in a toolchain chore, a new source or test file or new files of the class
  `harness` — the runner and a first test among them — or one this story created; a change of a
  harness file of the base stays blocked), and for a finding on a file it may not write the agent
  that writes it, scope
  `integration`: it is deferred, never reaches the story's fix step.
- Returns: review data; fix data; ruling data ([[schema:review-data]], [[schema:fix-data]],
  [[schema:ruling-data]]).
- Gate: `converge()` returns `converged` ([[topic:convergence]]).
- Checked again by tool: recomputes the verdict from the stored passes before it merges
  ([[topic:verdicts]]).

A person's `direct` gives the first loop exactly one more round: the arbiter is not asked. While flags
are on each pass also accounts for the flag items the unit and the green result name, and only
`checked` covers one.

### Spikes

A step's spike is served inside the run, within the survey's two limits; the script sets none. The
finding of a named spike a person ran for the story's `blocked` decision is not carried into the next
run: a step that needs it asks again, and the ledger's cache answers.

### evidence (when the position is before `evidenced`, only when the story has user-visible acceptance criteria)

- Step and agent: `evidence`, demo-recorder (builder).
- Given: story file, the criteria to show, the demo-gate command.
- Returns: step result with the demo gate.
- Gate: `g(r,"demo").passed`.
- Checked again by tool, at delivery.

For a story with no user-visible criteria the demo gate is satisfied by the tool itself: it builds the
table of acceptance criterion to test to result at delivery, with no agent. After a repair the head
has moved, so the recording is made again as `evidence-<r+1>` before the next delivery: a recording
kept from the old head would pass the demo gate there.

### deliver (when the position is before `delivered`)

- Step and agent: `deliver-<n>`: clerk running `vsdd story deliver` ([[command:story-deliver]]).
  `repair-<n>`: the story kind's implement agent ([[table:story-kinds]], builder) with `fix-findings`.
  Then a scoped review of the new commits.
- Given: story id.
- Returns: delivery data ([[schema:delivery-data]]).
- Gate: `d.state == "merged"`.
- Checked again by: tool (the refusals of [[command:story-deliver]]) and hook (agents cannot merge
  or push to the integration branch any other way, [[rule:merge-guard]]).

`vsdd story deliver` does everything mechanical, as one detached job keyed by the story that a single
clerk waits on by running the same command again. What it checks before it merges, its states, and how
it merges with no remote are in [[command:story-deliver]]. The script repairs and reviews again on
`ci_failed`, `conflict` and `review_stale`, returns `needs_human` on `awaiting_merge`, ends `partial`
with no decision on `queued` -- the pull request merges by itself at the host, and the next run's
delivery adopts it -- and ends
`blocked` on every other state that is not `merged`. When the repair needs a frozen test changed the
builder returns `blocked` with `test_defects`; the test-writer runs `test-defects-r<n>`
(`test-fixes`, ending with the re-freeze) and the repair runs once more as `repair-<n>-again`. A
second report ends the run blocked.

### close (standalone only)

- Step and agent: `close`, clerk.
- Given: run id.
- Returns: close.

## Details

- The verdict's binding after a rebase or a repair, and what delivery never does, are
  [[command:story-deliver]]; after a repair the review loop runs once more with a cap of 2 over the
  new commits. After a `conflict` the range also holds what the merge brought in. The delivery's
  answer names the files only the merged-in branch changed and the commits merged in, and the loop's
  tasks say that this work is not under review: a defect seen in it is a finding of scope
  `integration`, and no fixer changes it. The patch, the range and the items stay whole. The names
  are files and commits: in a file the story and the merged-in branch both changed, and in a named
  file the repair itself changed, the review is not told which lines are whose and tells them apart
  by reading.
- Story kinds change single stages, not the playbook ([[table:story-kinds]]). A story's optional
  `impl_method` key picks another method of the implement agent, for example `data-migration`, and its
  optional `tests_method` key another method of the test-writer for the tests stage.
- Review findings beyond a story's reach are returned to the parent in `deferred`.

## Where it stops for a person

`awaiting_merge`: the delivery data carries the pull request link and the checkpoint opens a `merge`
decision; once it is approved the next `vsdd story deliver` for the story merges. In local mode there
is no link; the summary names the kind. A blocked step becomes a decision at the checkpoint as
[[topic:human-stops]] defines.

## Resumption and what it returns

A stage is `done` when the three-part done test of [[topic:workflow-shape]] holds; running the same
command in a new session continues the work. Ends: `done` with the merged commit; `needs_human` when
a person must merge; `blocked` with a decision opened at the checkpoint; or `failed`, which the next
run retries. A run that starts with the story already delivered ends `done` with the merged commit
too: the result's `merged_sha` and `pr` are the closure's delivery record, read back through the
delivery command's re-attach, whichever session delivered the story; a read-back that answers
without `merged` ends `done` with both fields empty and a summary that says the merge could not be
read back. When a delivery by pull request merges (`pr` set on the result — an ordinary run, one
resumed after the merge, and a child alike), the summary says after the link that the merge is on
the remote's branch, that the local branch of that name is not moved by a pull-request delivery and
the factory reads the remote's, and that nothing is left to run; in local mode the summary stops at
the merged commit. The return value is a workflow
result ([[schema:workflow-result]]); standalone, the last
step is a clerk running `vsdd checkpoint story --run <id>`
([[command:checkpoint]]).

## Feature flags (decision D31; built when the build widens)

Not on the thin slice path: no stage or step of this workflow changes. For a story that names a
feature flag the red and green gates and the items the review accounts for follow the rows of
[[table:flag-story-checks]]; the review's account sentence is the one prompt that changes, naming
the flag items (the Review stage, above). An existing test that the green gate's run with the flag on names reaches the
test-writer through the `test-defects` step, as a wrong frozen test does ([[table:flag-duties]]). The
capability is [[topic:feature-flags]].

## Team use (decision D33; built when the build widens)

Not on the thin slice path: no stage or prompt of this workflow changes. The survey claims the story,
and a story another clone holds is refused with its holder ([[topic:team-claims]]). A commit a teammate
pushed to the story branch by hand is merged in, moves the position back and, where it changed a frozen
test, reaches the test-writer through the `test-defects` step. A delivery the host will complete later
ends the run `partial` and opens no decision ([[topic:team-delivery]]). The delivery answers the hand
items its conflict, `ci_failed` and `review_stale` name (`hand:<12 hex>`, each patch beside the story's diff), and the scoped loop
reviews them beside the flag items: one is accounted for only when a reviewer marks it `checked`
([[table:team-delivery-checks]], T-ITEMS).
