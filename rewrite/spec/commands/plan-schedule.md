---
kind: command
id: plan-schedule
package: G5
sources: [BLUEPRINT.md#4.9, state.md#2.16, pipeline.md#2.9.5]
---

# `vsdd plan schedule`

Computes waves, assigns scenarios, runs the plan gate, records the baseline check and estimates.

## Syntax

`vsdd plan schedule --run <id>`. A job command ([[topic:long-commands]]).

## What it does

"One job: computes waves from dependencies and limits and stores them in the plan's closure record, assigns
scenarios, runs the plan gate, records the baseline check, and estimates." The `schedule and readiness`
stage produces: "The wave schedule by topological layering with priority and the stories-per-wave limit, the
assignment of each hidden scenario to the earliest wave that covers its contracts, the plan gate result, the
baseline check, and an estimate of stories, waves and agents. The baseline check records the suite on the
integration branch; for an empty repository it records 'no suite yet' and requires the scaffold story."

Readiness: "The plan gate requires `chore` stories in `E-0` for what the project lacks ... `vsdd plan
schedule` puts the scaffold story alone in the first wave, so every other story starts after the build and
test commands exist." The wave map is stored once, in the plan's closure record
([[topic:stored-and-derived]], [[record:closure]]) — and only when the gate passes. The gate is judged
over the layout the job is about to store: the job layers the plan first and evaluates the plan gate on
those waves, stored or not — a first schedule has none stored — so a wave whose contracts no scenario
covers fails `P-SCEN` there, before anything is stored (fix-gate-plan-C2-2). A plan no wave can take is
judged as it lies: the gate fails on the graph findings the checks name — a ring, a dependency neither in
the cycle nor done — nothing is stored, and the layering's refusal to the job layer stands only when every
check passed (fix-plan-schedule-C1-1). A job killed between its
evaluation and its store leaves nothing written; the next run layers, evaluates and stores the same
layout again. The layering
(D11) copies every wave with a closure record and every story's place in `moved`, then puts each
unplaced `repo-setup` chore alone, then each `toolchain` chore alone, by id; then a wave takes
the stories whose dependencies are done or placed earlier, by priority then id, up to
`limits.stories_per_wave_run`. So the scaffold chore, then the test-harness chore where the plan
carries one, each in a wave of its own. An empty repository whose toolchain names a test command and
its JUnit report alone needs the scaffold chore alone, whose green gate writes the first test, and its
first feature wave is the second (ORCH-684). A scenario (D13) belongs to the first wave by which
every contract it cites is built;
where `[commands] run` is empty the assignment answers no scenario and the stored counts carry the
reason `nothing to start`; a wave with no scenario is explained when its stories cite no contract or a later wave's scenario
cites one. The estimate (D5): a story counts 4, 1 for a tests stage, one per pass of the configured
`convergence.passes`, 1 if `demo`; plus 3 a wave. The job is keyed by the plan's digest: a plan edited while the
job runs is named inside the closure's write, and nothing is stored ([[command:gate-plan]] 3.3's
staleness is its cure). The write layers the plan again before it stores: the digest covers the story
files, not the layering's other inputs — `moved`, the stored waves, the wave closures, `admitted_by`,
the deliveries, `limits.stories_per_wave_run` — and a layout other than the judged one refuses
(`plan_moved`) (fix-plan-schedule-C1-3).

## Who may call it

`clerk` ("One clerk running `vsdd plan schedule`, as one job").

## Writes

The plan's closure record with `waves`, the map from wave to stories; the plan gate result and the baseline
check into evidence; the scenario assignment.

## Output and failure cases

The gate passes or the fixes route back to the story-writer, "at most 2 rounds, each ending with
`vsdd gate plan --story <id>` for the stories it changed" ([[schema:gate-result]]).
