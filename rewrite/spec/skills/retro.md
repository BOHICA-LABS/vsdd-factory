---
kind: skill
id: retro
package: K3b
sources: [agents-skills.md#2.12, BLUEPRINT.md#4.5]
---

# retro

A retrospective of a run: cost, timing, gate outcomes, wall integrity, what was learned, improvement proposals.

Invoked by: person.

Frontmatter beyond `name` and `description`:

```
argument-hint: "[last run or wave N or release]"
disable-model-invocation: true
context: fork
agent: vsdd-factory:researcher
```

## What it does

Runs in a forked `researcher` with the `retrospective` method ([[agent:researcher]]). The report is a research
report of kind `retrospective`; there is no lessons register. Each proposal names the line it would add to
`conventions.md` or `review-rules.md`, and the reply tells the person the command that adopts it:
`/vsdd-factory:author conventions <proposal>` or `author review-rules <proposal>` ([[skill:author]]).

An empty argument means the last run. The task names the records that hold the facts: the cycles, the spike
ledger, the event log, earlier retrospectives. Run records are closed to every caller ([[table:walls]]), so a
run's cost is reported as inconclusive. The researcher gathers these facts itself, searching inside each record
place the task names and never above it -- the pass counts, the findings by perimeter, the spikes and the
failures the method takes in its task come from them or go under `Inconclusive:`.

A report a new one replaces is named in `superseded`, and the command that deletes one, `vsdd retire <path>`: a
typed forked skill gives the main session no turn ([[topic:platform-proven-7]], item 89), so the person asks for
the deletion or runs the command.
