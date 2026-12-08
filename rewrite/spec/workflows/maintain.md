---
kind: workflow
id: maintain
package: W11
sources: [pipeline.md#2.3, pipeline.md#2.5, pipeline.md#2.9.10, pipeline.md#2.9.13, BLUEPRINT.md#4.5, BLUEPRINT.md#5.1]
---

# `maintain`

Runs maintenance sweeps and delivers the fixes that are mechanical.

Arguments: `sweeps` is the main argument: sweep names, the headings below in lower case with
hyphens for spaces; `report_only` is `true` or `false`; `repo`. Preconditions: none beyond the
common one. `maintain` runs report-only while a product cycle is open ([[table:preconditions]]).
It runs report-only too while the configuration's `[commands]` holds no `test` or no `test_report`
that the approved toolchain file's pending lines do not supply (the run's settle step writes
those), the frame then carrying the reason and the lines to add to factory.toml in the route's
words ([[table:routes]]), so that no fix story is written that cannot pass its green gate.
At a hub member (`repo`), the configuration is the member's view, in which the `[[repo]]`
entry's own commands table replaces `[commands]` whole, so where that entry carries its own
commands, the reason and the lines end with ` (in the [[repo]] entry <name>: its commands
table replaces [commands] for this member)`; at a hub's root without `repo`, and on a plain
project, they stay in the route's words alone.
Sweeps run in parallel. A name asked for that is none of the headings is refused with the list of
them, before any call.

The survey names the sweeps that are due, each with its inputs, and says why each other one is
not, in `config.frame.{tree, sweeps, skipped}` (the frame row of `vsdd.state.surveys.row_maintain`).
A sweep returns sweep data, except `holdout-eval`, which returns holdout data, and the two
researcher sweeps, which write a research report.

## Step names

A step bears its sweep's name, except that each evaluator batch of `scenario-freshness` is
`scenario-freshness-b<i>`, and a step retries under the same name. The relays are the clerk's:
`survey`, `measured-sweeps`, `new-fix`, `close` (and its second ask, `close-2`). Subject: the
empty string. A sweep's task opens `Maintenance sweep <name>. Sweep name: <name>. Tree root:
<config.frame.tree>.` and adds its inputs as JSON; paths ride in the JSON, never in a command.

Dependency triage and post-release signals follow the measured job: when its `audit` check
failed, and when its `collect` check passed with files. The three sweeps that run the product
(`scenario-freshness`, `accessibility`, `design-drift`) follow it too: each of their steps
dictates the start line `vsdd -C <dir> env start --subject maintain --head <sha> --json`, the
measured job's head, and the integration worktree stands at that head before anything is
launched. A follower whose check is not due is named in the result's `skipped`, with the reason.
Stories admitted in an earlier run are delivered before the sweeps. The run that hands a story
like that admits it into itself, and nothing is admitted into a run whose own answer says
report-only. A story the admission refuses is left out of the hand-over with a note, and the
survey goes on. A sweep that does not finish
does not stop the others; the result names it.

## Sweeps in order

### measured sweeps

- Step and agent: one clerk running `vsdd gate sweep` ([[command:gate-sweep]]), a single job that
  runs every measured sweep that is due: the dependency audit, the benchmarks (when configured),
  clone fidelity (when `commands.fidelity` is set), spec coherence (the full `spec` check), the debt report
  (waivers, advisories, flaky inherited tests and the inherited baseline) and the collection of
  configured feedback sources. `--only <check>` selects one.
- Runs when: always.

### dependency triage

- Step and agent: security-reviewer (reviewer), method `security-review`, on the audit output.
- Runs when: the audit reported something.

### docs drift

- Step and agent: technical-writer (builder), method `docs-drift`.
- Runs when: `paths.docs` is not empty.

### pattern consistency

- Step and agent: code-reviewer (reviewer), method `pattern-sweep`, which reads the code against
  `conventions.md` and needs no diff.
- Runs when: a `project-conventions` entry exists.

### scenario freshness

- Step and agent: two steps, split along the wall. holdout-evaluator (reviewer), method
  `holdout-eval`: re-runs the scenarios against the product. scenario-reviewer (reviewer), method
  `review-scenarios`: judges staleness and coverage against the contracts, which the evaluator may
  not read.
- Runs when: hidden scenarios exist and the product has something to start (`[commands] run` set); else the sweep answers the reason `nothing to start` ([[artifact:holdout-scenario]]).

### accessibility

- Step and agent: ui-reviewer (reviewer), method `ui-review`, lens accessibility.
- Runs when: UI products.

### design drift

- Step and agent: ui-reviewer (reviewer), method `ui-review`, lens design drift.
- Runs when: a design system exists.

### risks and assumptions

- Step and agent: researcher (planner), method `risk-sweep`.
- Runs when: the domain specification has them.

### post-release signals

- Step and agent: researcher (planner), method `discovery`, on what the sweep job collected.
- Runs when: analytics or feedback sources configured.

## Fix stories, cycle, ends

Then `vsdd story new-fix --maintain` ([[command:story-new-fix]]) writes fix stories for the fixable
findings, at most ten per run, admits each, and each is delivered through `story` by `runStories()`,
with the same gates as any story. While a product cycle is open, whether or not a run holds its lock,
the workflow runs in `report_only` mode. The checkpoint writes the report. A critical vulnerability
that cannot be fixed mechanically opens a `finding` decision ([[topic:human-stops]]).

Fixes are delivered inside a cycle. When the run is about to deliver fix stories and no cycle is
open, the tool opens a maintenance cycle (kind `maintenance`, its request written by code from the
sweep findings), so the fixes go through `verify` in delta scope and a `release` decision like any
other change, and the route after the run is `verify`. When a product cycle is open the run is
report-only, so the question does not arise. A run with nothing to deliver opens no cycle. The
checkpoint that closes a run records the runs it closes in the closure's `closed_runs` — each close
rewriting the list to the runs born since the previous close's stamp, `closed_since`, which
`done` also reads — so that the next run sweeps anew while a run that was stopped unfinished still
lends its finished sweeps to the run that takes over.

Ends: a report; no routine stop of its own. A close that refuses with an error of its own is an
answer: the run ends `failed` with the checkpoint's reason kept whole after the summary, and the
close is asked again only when it printed nothing. When fixes were delivered, the cycle it opened
ends at decision `release`. The return value is a workflow result ([[schema:workflow-result]]).

## The merge batch

While a delivered fix story waits for a person, the run's checkpoint opens `merge.maintain`, one
decision of kind `merge` that names every waiting story's own `merge.<s>` ([[topic:decisions]]).
`vsdd decide merge.maintain approve` (or `reject`) answers it; the next `/vsdd-factory:maintain`
run settles each named decision with that choice, one settlement a story, and a kill between two
leaves a batch the next survey still applies. The batch holds while every id it names reads as
such a waiting record and the digest over their records is the batch's; a settled record keeps
its digest. A batch answered for other patches settles nothing: the checkpoint opens the batch
again for what waits, saying so. The batch names no story: no reader takes its unit for a story
id ([[topic:human-stops]]).

## Feature flags (decision D31; built when the build widens)

The measured sweeps gain a check, `flags` ([[command:gate-sweep]]). A temporary flag that is on and whose
removal condition is met becomes a cleanup story, after a person has confirmed it where the project's
setting asks for that; flag reads around the interface become fix stories ([[topic:flag-lifecycle]]).

## Team use (decision D33; built when the build widens)

A run that delivers fixes takes the standing `cycle` claim and a claim for each fix story; a report-only
run takes none ([[table:work-claim-scopes]]).
