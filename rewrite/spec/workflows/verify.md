---
kind: workflow
id: verify
package: W7
sources: [pipeline.md#2.3, pipeline.md#2.5, pipeline.md#2.9.6, pipeline.md#2.9.13, BLUEPRINT.md#4.5, BLUEPRINT.md#5.1]
---

# `verify`

Checks the release candidate: full suite and scans, system review, security, formal proofs, hidden
scenarios, performance, UI, docs.

Arguments: `only` (check names, one to eight of them, each a check of the release gate; `only`
measures and reviews run no step), `cycle`, `repo`. Any other word is refused, and the run ends
`failed` before any step. `repo` is refused by the survey ([[command:survey]]): `verify` runs once at
the hub, so the script sends `--repo` only when it is given and relays the refusal as its run's,
`blocked`. The scope and the list of required checks come from the survey. The scope is `full` for a
first release and `delta` otherwise. A first release is a cycle whose baseline is empty: there was no
earlier release, no ingest and no import. So the first cycle on an ingested or imported codebase runs
in delta scope, and the whole legacy system is not put through full verification because one feature
was added. Preconditions: a cycle is open; every wave is closed, or the cycle has no plan (its route
is `trivial`, `bugfix` or `hotfix`, or its kind is `maintenance`) and every story admitted to it is
delivered ([[table:preconditions]]).

## Checks in each round

The loop is `converge()` at the `release` perimeter with a cap of 3 rounds
([[topic:convergence]]), `holder: true`: every finding, walled or not, is answered by a fix story the
tool writes, and the arbiter is shown only findings that are not walled. In each round the baseline
runs first; if it passes, the measured job runs beside the adversary and the security reviewer, and
the UI review and the scenarios start when it has returned: each of them starts the product with
`env start --head` at the baseline's commit ([[command:env-start]]), whatever reset the tree.
While a person's direction stands — a `hold` of `release` or a `direct` on
`finding.verify` — the survey answers `config.revise` with its text, the note rides every review's
task, the person's text stands for the arbiter, and one more round runs. Every step's subject is
empty: the run is the cycle's. The commit the reviews account to is the round baseline's (`sha`), and
`env start` takes it ([[command:env-start]]).

### baseline

- Step and agent: `baseline-r<k>`: clerk running `vsdd gate release --only baseline`
  ([[command:gate-release]]). The relay hands the gate-result schema; a yes answer that names the
  release gate and its commit but lost a key a reader refuses for (`metrics.required`; `findings`
  on a failed answer; `metrics.needs`; `metrics.holdout_batches`) is asked for once more, a
  refusal is read as it stands, and an answer lost twice is read as a refusal that names the key.
- Runs: every round, first, alone.
- Blocking when: as [[command:gate-release]] defines it.

### measured

- Step and agent: `measured-r<k>`: one clerk running `vsdd gate release`, which runs every measured
  check that is due as one job: `formal` (for every verification property in scope whose module
  changed), `perf` (when budgets are configured), `ui` (UI products). The checks run in parallel
  inside the tool; `--only <check>` selects one. Its relay is held as the baseline's: a yes answer
  that lost one of those keys is asked for once more, a refusal is read as it stands, and an
  answer lost twice is read as a refusal that names the key; the measured answer's
  `metrics.needs` and `metrics.holdout_batches` are read against the baseline's.
- Runs: beside the reviewers, after the baseline passes. A failed measured check drops the round's
  reviews, as the tool reads a failed round.
- Blocking when: as [[command:gate-release]] defines it.

### adversarial

- Step and agent: `review-adversary-l1-p<k>`, adversary (reviewer). Method `review-system`. One
  review a round: of the whole tree in full scope, of the delta otherwise (the delta's diff patch is
  `diff_patch` of the round's gate result). In 1.0 verify runs one adversarial review a round, of
  the whole tree in full scope, never one a subsystem.
- Runs: when the survey's `frame.required` holds `adversarial`, every passed round.
- Blocking when: the convergence rule, with `system` findings in reach.

### security

- Step and agent: `review-security-reviewer-l1-p<k>`, security-reviewer (reviewer): triage of the
  scan output and review of the security boundaries. Method `security-review`. Its task carries the
  delta's diff patch and commit range, and in full scope the words that there is none of either and
  that the commit the task names is the one reviewed; no architecture sentence rides either scope.
- Runs: as above, when the gate's `metrics.needs` asks `security`.
- Blocking when: the convergence rule.

### scenarios

- Step and agent: `review-holdout-b<i>-l1-p<k>`, holdout-evaluator (reviewer), one a holdout batch
  of the gate's `metrics.holdout_batches`. Method `holdout-eval`.
- Runs: after the measured job has returned, when the survey's `frame.required` holds `adversarial`.
- Blocking when: the thresholds in [[topic:convergence]] and [[topic:holdout-findings]]; a claim on a
  scenario finding the next passed round does not raise again is resolved by the measurement
  ([[topic:verdicts]]).

In 1.0 every passed round of the release gate, on every route on which a review is due, evaluates
the whole rotation sample again — the `hotfix` route included, whose own paragraph asks no scenarios,
and the `bugfix` route, whose paragraph asks the regression subset alone: it costs evaluator runs,
and a scenario below its threshold can hold such a route; nothing wrong is passed.

### ui review

- Step and agent: `review-ui-reviewer-l1-p<k>`, ui-reviewer (reviewer), including the final demo
  when configured; a finding about the final demo has the owner `demo-recorder`. Method `ui-review`.
- Runs: after the measured job has returned, when the survey's `frame.required` holds
  `adversarial` and the gate's `metrics.needs` asks `ui`.
- Blocking when: the convergence rule.

### arbitration

- Step and agent: `arbitrate-l1`, architect. Method `arbitrate`.
- Runs: when the loop is at its cap with the person's direction absent and open findings the script
  can show. The script shows the arbiter no walled finding and takes no ruling for a key it did not
  show.
- Blocking when: the convergence rule.

### docs

- No step of its own. The baseline check reports stale documentation as findings.
- Runs: every round, with the baseline.
- Blocking when: the findings become a fix story of kind `docs`, written by technical-writer.

## Fix rounds and required checks

Blocking findings become fix stories (`vsdd story new-fix --verify`, which admits each) delivered
through `story` by `runStories()`, whose reserve check applies here as it does in `wave`: a fix round
that does not fit beside the reserve for the close returns `partial`, and a round in which no fix
story is delivered ends the run `partial`. A round starts only when the cycle's open fix stories are
all delivered and no unit is left blocked: a round over a tree that lacks an admitted fix finds it
again. Evidence is tied to the commit, so after a fix round the tool reports which checks are out of
date and only those run again; a round whose head did not move after the fix round ends the run
`partial`.

A fix story's dispute has no channel at this gate in 1.0: the script claims only the keys of a fix
story that was delivered fixed, with the commit that moved the head — a claim is made only with a
commit — and every other open key stays open for the round: the keys of a story that ended without
its delivery and the keys no fix story was written for are handed on as open, so the pass that
follows judges them as open; the run's end names each story the last fix round left undelivered
(`Not delivered: <ids>.`) and each key no story was written for (`No fix story for: <keys>.`). A claim
check that says `resolved` for a claim that carries no commit is not taken as resolved: the key
stays open until its story delivers or a reviewer withdraws the finding; the whole-sample holdout
claims (`holdout:<subject>:mean`, `:spread`) resolve by their measurement alone where no fix story
was written for them: a whole-sample holdout claim carries its fix story's commit where a story
was written and delivered. The gate's
open-story refusal, met at a round's baseline while the run owes a fix round over the undelivered
story, is that round's fix order and no stop — the refusal is that round's fix order only where
every story it names stands in the run's own undelivered list, and a refusal that names another
run's story stops the run, whole, as its end: the pass runs its fix round over the open findings
again, and the cap's stop for a person ends the route. The arbiter rules on what the reviewers
still uphold and can dismiss nothing as disputed; a finding upheld at the cap goes to a person.

The survey's answer carries the cycle's story units a run admitted that are neither delivered nor
descoped, in a standard product or feature cycle, each admitted into the run the survey opens (as
`maintain`'s are), so a fix story an ended verify run admitted and did not deliver is delivered
first by the next run: a new run with a
clean verdict runs no fix round, and without the admission no command of the script would take the
story up ([[topic:convergence]]). A story whose blocking decision is stored `rejected` is taken out
instead of admitted, and the taking-out's answer names, in the survey's notes, the stories of the
cycle that name the taken-out one as a dependency; where a taking-out is kept, the survey stops
with the kept answer's own sentence and its answer carries, in its `errors`, what the same
survey's earlier takings-out named. The verification's close refuses, with the story's id and the
person's way out, while a story unit a run admitted to the cycle stands open and not descoped:
the close reads the story's blocking decision, the one the admission reads, so an open decision
of any kind is handed with its own descope command, a decision stored `rejected` opens nothing
and the way out names the verification's first step, which takes the story out, and otherwise
the story's `blocked` decision is opened and asked. One limit stands: where the story closure's
`decision` names a decision settled with another choice, the person's descope of the `blocked`
decision is read by no survey — the pointer's decision is settled, and answering it again
answers `not_open`; the next verification hands the story into its run again and its close
asks nothing, and the gate and the release frame's close keep refusing until the story is
delivered. On
the other routes of 1.0 — a cycle whose route is bugfix, hotfix or trivial, or whose kind is
maintenance — an undelivered fix story stops the verification at its first row, `verify_ready`:
the refusal names the story and, where no decision of the story stands, the step that works
there — `/vsdd-factory:story <id>`, whose survey hands the unit; where a decision of the story
stands to be settled, the refusal names that decision's own commands and no story run, which
waits on the decision — a blocked, finding or spec-gap decision its descope
(`vsdd decide <kind>.<story> descope`), which the story's own run then makes true, a merge
decision its two verbs; where the story waits on a request's hold — an amendment's or a
spike's — the hold's step as the story survey words it; where the story's blocking decision
is settled `descope` — or its merge
decision `reject` — the story's own run takes the story out, and the refusal names that run
and what its first step does, `/vsdd-factory:story <id>: its first step takes the story out`;
the run typed again answers the same sentence and writes nothing again — no run begun, no
lock taken, no closure rewritten, the host not asked — for a story the closure already reads
descoped by that decision has left the cycle at its first typing; where the first typing
could not remove the story's worktree, the run typed again takes the story out again and
says what it could not do;
on a cycle whose kind is `hotfix` no story run is built, and the refusal says the limit in
plain words, offering no descope; and no verify survey
begins on those routes while the story stands. On a hotfix kind the cycle's own close
refuses too, with and without a version — no release decision is approved, so no version can
be given, and the close's line between the person's descope and the next feature survey names
the feature survey with the change request. On a hotfix kind neither the story's own run
(refused at its usage) nor the verify survey (refused at its first row) takes the story out;
where the frame's decision `blocked.feature` stands, or at the frame's own gap
`spec-gap.feature`, the person's descope (`vsdd decide <that id> descope`) with the next
feature survey takes the stories out by the one rule and, where none is kept or merged,
closes the cycle with no release;
whether a person's own run opens `blocked.feature` there is not shown.

Required checks by the cycle's route ([[table:routes]]): standard and first release, all that apply; a
maintenance cycle (no route), all that apply, in delta scope; `trivial`, the suite and traceability
(decision D40, answer 3) with no review launched, so the close is the release gate's standing at the
commit; `bugfix`, baseline, one
adversarial pass over the delta, scenarios for the regression subset, security when the module is
critical or high, formal for affected properties; `hotfix`, baseline and one adversarial pass. This
paragraph is the home of which of the workflow's steps each route asks; the gate's own required
checks are [[command:gate-release]]'s.

## Ends

The checkpoint writes the convergence report from the evidence and opens decision `release` — a
routine human stop ([[topic:human-stops]]). When the checkpoint's word is neither `done` nor
`needs_human` after a converged loop, the run's summary says so: the loop converged in this run, and
the checkpoint's answer is quoted. A close that refuses — `ok` false with a reason and no status — is
an answer and not silence: the run ends `failed` with the checkpoint's reason kept whole after the
summary (on a converged loop, after the word that the loop converged but is not closed), and the
close is asked again only when it printed nothing. If the loop did not converge, the decision's
summary says that the cycle is NOT verified at the commit, with the loop's outcome, its reason and the
count of the findings that block. The stuck packet of the verify unit says whether the unit is
closed, names the cycle's release decision and the reading it holds, carries the lines the verify
close would hold with at that minute, and counts the last review pass's blocking findings alone as
left open; its story line names a decide command only for a decision that stands open, and
otherwise the step that works there: on a standard cycle the verify step, which the packet's
choice `retry` runs; on a fast route the story's own run, or, where the story waits on a
request's hold, the hold's step as the story survey words it; on a hotfix kind the limit in
plain words. The packet lists what is open: one line for each blocking finding,
with its key, severity, title and owner; for a specification gap also the pages it cites, and the
sentence that no builder can fix it. A walled finding shows its walled key and its severity alone
([[topic:walled-findings]]). The choices stay approve and hold: the person can hold, or accept the
risk. The return value is a workflow result
([[schema:workflow-result]]), whose `verdicts` entry carries the loop's outcome, reason, passes,
rounds used, head, coverage and the keys of the findings still blocking (`blocking`, the loop's
blocking set the tool rebuilds) — the tool rebuilds it from the stored records.

## Feature flags (decision D31; built when the build widens)

`vsdd gate release` runs one more check, `flags`, and its baseline check holds the flag runbook
([[command:gate-release]]). The `release` packet gains a section that lists the flags the release ships,
turns on and removes, and how to roll each back ([[topic:flag-lifecycle]]).
