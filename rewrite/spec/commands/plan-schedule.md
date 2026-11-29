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
([[topic:stored-and-derived]], [[record:closure]]) — and only when the gate passes. The layering
(D11) copies every wave with a closure record and every story's place in `moved`, then puts each
unplaced `repo-setup` chore alone, then each `toolchain` chore alone, by id; then a wave takes
the stories whose dependencies are done or placed earlier, by priority then id, up to
`limits.stories_per_wave_run`. So the scaffold chore, then the test-harness chore, each in a wave
of its own. A scenario (D13) belongs to the first wave by which every contract it cites is built;
a wave with no scenario is explained when its stories cite no contract or a later wave's scenario
cites one. The estimate (D5): a story counts 4, 1 for a tests stage, one per pass of the configured
`convergence.passes`, 1 if `demo`; plus 3 a wave. The job is keyed by the plan's digest: a plan edited while the
job runs is named inside the closure's write, and nothing is stored ([[command:gate-plan]] 3.3's
staleness is its cure).

## Who may call it

`clerk` ("One clerk running `vsdd plan schedule`, as one job").

## Writes

The plan's closure record with `waves`, the map from wave to stories; the plan gate result and the baseline
check into evidence; the scenario assignment.

## Output and failure cases

The gate passes or the fixes route back to the story-writer, "at most 2 rounds, each ending with
`vsdd gate plan --story <id>` for the stories it changed" ([[schema:gate-result]]).
