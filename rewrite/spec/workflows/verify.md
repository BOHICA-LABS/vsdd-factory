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

A fix story's dispute has no channel at this gate in 1.0: the script claims every open finding fixed
with the delivered story's commit, so the arbiter rules on what the reviewers still uphold and can
dismiss nothing as disputed; a finding upheld at the cap goes to a person.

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
count of the findings that block. The packet lists what is open: one line for each blocking finding,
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
