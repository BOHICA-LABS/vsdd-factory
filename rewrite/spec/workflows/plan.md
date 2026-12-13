---
kind: workflow
id: plan
package: W5
sources: [pipeline.md#2.3, pipeline.md#2.5, pipeline.md#2.9.5, pipeline.md#2.9.13, BLUEPRINT.md#4.5, BLUEPRINT.md#5.1]
---

# `plan`

Decomposes the approved specification into stories, schedules waves, assigns hidden scenarios and
proves the toolchain and CI work.

Arguments: `guidance`, `repo`. The scope (full or delta) comes from the survey. Preconditions: a
cycle is open; the specification is approved ([[table:preconditions]]).

## Stages in order

### survey

- Step and agent: a clerk relay named `survey`; it is asked once more when it names no `workflow`
  (nothing printed, a usage refusal), and never again when the tool was not on the path.
- Produces: survey; preconditions: a cycle is open and the specification is approved. The scope is
  `delta` after an amendment or on a project with a baseline. On a delta scope whose cycle stores a
  change analysis the survey's config.frame.change_analysis is the path of the cycle's feature
  closure, .factory/cycles/<cycle>/units/feature.json, which holds it; the key is absent on a full
  scope and where the cycle stores none.

### outline

- Step and agent: story-writer (planner), step `outline`, method `decompose`, subject `''`.
- Produces: epics and the story list with contract references and dependencies (outline data).
- The outline names one epic at least, each with a non-empty id given once and one story at least,
  each story id non-empty and given once; otherwise the run is `blocked`, "The outline is
  unusable: <why>.", and no write step starts.
- Before the outline, while `schedule` is not done, one readiness relay (a clerk, named
  `readiness`) runs `vsdd gate plan`; its `metrics.lacks` names the readiness chores the outline and
  write stages see, so the first measure spares a fix round. The outline's and the write steps' tasks
  carry, for each lack, the gate's own sentence of what meets it — the title of the relay answer's
  `P-READY:no_chore` finding (a `chore` story of E-0 with the lack's method, a story of its own) —
  and the bare words of `metrics.lacks` where the answer holds no such finding. When the answer
  carries neither, the gate's own failure sentences that begin `the project lacks` are those words;
  `none yet` is said only when no such sentence stands either.
- Where the survey's frame names a change analysis, every task that says where the planners work
  carries "The change analysis is at <path>." and the outline's task says that it re-traces the
  stories the analysis names and decomposes what the analysis adds; where the frame names none the
  tasks name none and the outline takes the contracts the cycle added or changed.
- Gate: `r.status == "done"`.

### write

- Step and agent: story-writer (planner), step `write-<i>` (one an epic, `i` from 1 in outline
  order), method `story`, subject `''`, all in one `parallel()`; every step awaited.
- Produces: story files — acceptance criteria traced to contract clauses, size estimate, criticality,
  kind, flags. Service clones are stories of kind `facade`.
- Each write step ends with `vsdd gate plan --story <id> --run <id>` for each story it wrote; the
  stage's gate stays `r.status == "done"`. One write step with no result or `failed` ends the run
  `failed`, a `blocked` one `blocked`, the summary naming each `write-<i>` not done.

### schedule and readiness

- Step and agent: clerk relays named `schedule-<n>`, `n` counted over the run, running `vsdd plan
  schedule` ([[command:plan-schedule]]), as one job.
- Produces: the wave schedule, the scenario assignment, the plan gate result, the baseline check and
  the estimate, as [[command:plan-schedule]] defines them.
- The clerk's step is repeated after each fix round and each fix of the review; at most 2 fix rounds
  a run; a result with `ok` false ends the run unfixed. A fix round's findings go to their owners
  (ORCH-482): a finding the plan gate gives the product-owner — `P-SCEN:uncovered`, a wave with no
  hidden scenario — is worked by a product-owner step named `schedule-scenarios-<k>`, method
  `holdout-scenarios`, ending with `vsdd gate spec --only scenarios --cycle <cycle>` (the cycle the
  survey named; gate spec refuses without it when several cycles are open); the story-writer's own
  findings, and a measure whose findings name no owner, by a story-writer step named
  `schedule-fix-<k>`, `k` 1 or 2 over the run, each of its steps ending with
  `vsdd gate plan --story <id>` for the stories it changed. Such a step is told to cure each finding
  as its text says (a finding that names no story file asks for the story it names to be added, in a
  file of its own; no story that meets another finding is changed), is told what the run's earlier
  story-writer fix rounds answered, and reads in its closing answer's `metrics.plan_findings`
  whether the finding it was sent for still stands. A finding whose owner has no fix step in
  the plan run — the architect's, the flag rows' `F-*:unmeasured` findings — is sent to no fix step:
  it ends the loop at once, without spending a round, through the close at the cap. A round holds
  both steps when both owners have findings, the product-owner's first, and one measure; the cap
  counts rounds, not steps. On the run's second round the step is asked to return `blocked` (kind
  `spec_gap`) naming the open finding's key and its owner when the finding would still stand, so the
  checkpoint opens its decision for a blocked step and a person is asked once. When the loop leaves
  at the cap with every fix step done, one reporting step, asked at most once a run, named
  `schedule-report-<owner>`, goes to the first open finding's owner with no work asked: it answers
  `blocked` (kind `spec_gap`) naming the open findings, and that blocked record is what opens the
  decision for a person (a report step that answers `done` leaves no blocked record: the clauses
  after this one say how such a run closes; one that fails ends the run `failed`), or `done` when
  the tree as it stands cures them; after a `done` the plan is measured
  once more: a pass goes on to the review, a measure that cannot run stops by its own word, a fail
  ends the script's run with what that measure named, and as no blocked record stands the
  checkpoint closes it `partial` with no decision, its next move the plan run again; a step that
  cures the finding and still answers `blocked` stops the run for a person (the known limit: the
  decision opens from the step's own record); a later cap ends the script's run on that measure's
  own sentence with no step asked, and as no blocked record stands the checkpoint closes it
  `partial` with no decision, its next move the plan run again.
  The run's reason then names the open findings by key with their owners, beside the gate's failure
  lines, and tells the fix rounds the run spent — both spent, the reason begins `The plan gate still
  fails after 2 fix rounds`; fewer spent, it names the rounds it spent instead of claiming two that
  did not run — when the report step answered `blocked`, the close's sentence says what stood, never
  "the review verdict is failed (no_result)"; after a `done` whose measure fails, or at a later
  cap, the reason still names the findings and their owners, and the checkpoint's error rides
  after it.
- Gate: `gate.passed`. A pass names `sha` and, in `metrics.waves`, the story ids of every wave; a
  pass without a usable sha or waves is unusable and the run ends `failed`, never reviewed.

### review

- Step and agent: adversary (reviewer), step `review-adversary-l1-p<p>` (one a pass, `p` the pass
  number), method `review-stories`, subject `''`; the fix step is `fix-story-writer-l1-p<p>`
  (story-writer, method `story`).
- The items are the stories of the schedule's waves; the commit reviewed is the passing schedule's
  `sha`. The review task of every pass ends with the waves of the measure before it, `Waves as
  scheduled: <wave>: <ids>; …` in the schedule answer's own order, renewed after a fix's re-measure.
  After a review fix the plan is measured again, and a changed dependency moves the waves.
- Produces: review data.
- Gate: `converge()` at the `plan` perimeter, cap 2 ([[topic:convergence]]). At the cap the
  architect arbitrates (`arbitrate`, step `arbitrate-l1`); a walled finding (category holdout, or a
  location under `.factory/holdout/`) reaches neither the fixer's nor the arbiter's prompt. A plan
  review blocked at its cap does not close: the close holds and opens `finding.plan`, as before.

### close

- Step and agent: clerk relays named `close`, then `close-2` when the close answered `ok` false
  with no status, whatever its error; a close that answers so twice ends the run `failed` — the
  summary keeps the script's own reason and, whole after it, the close's error when it said one,
  `The checkpoint did not answer for run <id>; the run lock may still be held.` when it said
  nothing, and the missing tool's remedy when the tool was not on the path.
- Produces: `next` is `wave`. Decision `plan` only when configured or when the estimate is over
  `stops.plan_ceiling_agents` ([[topic:human-stops]]). The decision's packet prints the tool's
  verdict of the plan's review in one line when the review converged (`the review converged
  (clean): <n> passes, <n> rounds used`), and the plan unit's closure stores the verdict
  ([[record:closure]]). Where the verdict took an advisory finding of severity critical or high as
  advisory, the line also names the advisory findings' count and their highest severity, each such
  finding is named after the open findings with its key, severity and title, and the summary says
  how many findings were taken as advisory and where they are listed (ORCH-722). A finding whose
  key the loop's waivers hold the person waived is not among the findings taken as advisory: it is
  neither counted nor listed, and lifts no highest severity (ORCH-2313). And the done close's own
  summary says it where the review converged over advisory findings, in the words the prelude's
  `advisoryWords` forms (topics/prelude-converge.md): `The plan is scheduled and reviewed: nothing
  blocking; <n> advisory, the highest <severity>` before the schedule's counts. The clause names no
  finding: nothing of any finding stands in it but that count and severity word, and the findings
  themselves are read in the decision's packet where the close opens a decision, and with `vsdd
  review show <unit>` at any close; both wall a walled finding (topics/walled-findings.md); a
  finding the person waived is neither counted nor named in the summary, as the sentence above says
  of the packet; where the verdict took no advisory finding the summary is the plain sentence byte
  for byte (ORCH-2298).

## Readiness

No agent writes product files in this workflow. The plan gate requires `chore` stories in `E-0` for
what the project lacks, and devops builds them through the story playbook: the project scaffold for
an empty repository; a test harness with a JUnit report when the project has no suite; the CI
pipeline when `delivery.ci = "none"` and there is a remote. An empty repository, for the scaffold: a
repository where no tracked file at the integration head is a source file of the product, that is a
file of the class `source` that is neither a document nor a root configuration file, and whose
repo-setup chore in the current cycle's plan does not stand done — a delivered scaffold whose files
are all configuration is not asked for twice. A document, compared in lower case, is a name that
ends `.md`, `.markdown`, `.txt`, `.rst` or `.adoc`; or one whose part before the first `.` or `-` is
one of the document stems — licence, notice, readme, changelog, authors, contributing — where the
name holds no further `.` (README, LICENSE-MIT, CHANGELOG, Copying) or that part is written in
upper-case letters only in its own spelling (COPYING.LESSER); a stem a code suffix follows is a
source file again (`license.py`, `readme-gen.sh`); a bare upper-case name with no stem (NEWS, TODO)
is a document too. A root configuration file is any path a part of which begins with a dot (every
`.gitignore`, `.gitattributes`, `.nvmrc`, `.vscode/settings.json`), or `rustfmt.toml` or
`clippy.toml`, whatever init found. `vsdd plan schedule` puts the scaffold
story alone in the first wave, so every other story starts after the build and test commands exist.
The scaffold's green gate is the first run of the commands that the approved toolchain file wrote
into `factory.toml`, and a wrong command shows there as a `blocked` decision with the reason
`environment`, not later in every story. A missing tool on the machine is the same decision.

What the plan gate checks is [[command:gate-plan]].

## Starting again

One table, read top down, gives the stage the run starts at; the stages run in order from it.

| `done` holds | Starts at |
|---|---|
| `review` | `close` |
| `schedule` | `schedule` |
| anything else, `outline` included | `outline` |

D3: the outline is never skipped alone. Its product, the epic list, is in no record a script reads,
so `outline` and `write` run again unless `schedule` is done (a passing plan gate proves the stories
written), with the earlier-work line; both methods continue a file they find.

## Ends

Normally nothing to decide; `next` is `wave`. The return value is a workflow result
([[schema:workflow-result]]).

## Feature flags (decision D31; built when the build widens)

In the write stage the story-writer applies the setting `flags.require` and writes the flag records
([[config:flags]], [[artifact:flag]]); the plan gate holds it to them (F-REQUIRE, F-RECORD and F-READY
in [[table:flag-checks]]).
