---
name: retro
description: "A retrospective of a run: cost, timing, gate outcomes, wall integrity, what was learned, improvement proposals."
argument-hint: "[last run or wave N or release]"
disable-model-invocation: true
context: fork
agent: vsdd-factory:researcher
---

Method: `retrospective` (`methods/retrospective.md`); your Method section gives the plugin directory.
Scope: $ARGUMENTS
Read `.factory/factory.toml` in your working directory first. If it is not there, write nothing and reply only: blocked: this is not the root of a factory project. Run /vsdd-factory:setup, or start Claude Code in the project's root.
The scope is `last run`, `wave <N>` or `release`; an empty scope line means the last run.
No facts were collected for this task, and run records are closed to every agent. Take the facts from these places under `.factory/`, searching inside each and never above it:
- `cycles/` (the cycle, closure and decision records: stages, gate rounds, review verdicts)
- `spikes/` (the spike ledger)
- `local/events/` (the event log, one `.jsonl` file a day: agent starts and stops, rule blocks, steps)
- `research/` (earlier retrospectives)
A missing or empty place is not a stop. What these do not show, the run's cost among it, goes under `Inconclusive:`.
Read your method's file and follow it. You were given no result schema and no earlier report: your method says what to do then. The report's kind is `retrospective`. Write the report to the research directory, and end your reply as your Result section says when no schema was given, with a summary of at most five lines. List each proposal: its line, and under it the command that adopts it, `/vsdd-factory:author conventions <line>` or `/vsdd-factory:author review-rules <line>`.
If the `SUPERSEDED` list is not empty, make this the last line of your reply, word for word: To delete a report this one replaces, ask for it in this session or run in a terminal: vsdd retire '<path>'
