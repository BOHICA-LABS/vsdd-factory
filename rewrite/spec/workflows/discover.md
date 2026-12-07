---
kind: workflow
id: discover
package: W10
sources: [pipeline.md#2.3, pipeline.md#2.5, pipeline.md#2.9.9, pipeline.md#2.9.13, BLUEPRINT.md#4.5, BLUEPRINT.md#5.1]
---

# `discover`

`scan`: research opportunities and rank ideas. `assess`: market check for one idea, brief or request.

Arguments: `mode` (`scan` or `assess`), `subject` (idea id, brief path or text), `repo`.
Preconditions: none beyond the common one, and it takes no lock ([[table:preconditions]]).

## `scan` mode, stages in order

### survey

- Step and agent: clerk.
- Produces: discovery configuration, and the idea registry with rejected and deferred ideas.

### collect

- Step and agent: clerk running `vsdd discover collect` ([[command:discover-collect]]): the tool runs
  each command configured under `[[discover.source]]` ([[config:discover]]) and stores the output.
- Produces: files under `.factory/research/inputs/<source>/<UTC date>.txt`, which the researcher reads. The
  researcher has no shell and never holds a credential.

### research

- Step and agent: researcher (planner), up to four in parallel, each only if configured: market,
  customer feedback, competitors, usage analytics; methods `market-intel` and `discovery`.
- Produces: signal files.

### synthesize

- Step and agent: researcher (planner), method `discovery`.
- Produces: candidate ideas.

### score

- Step and agent: in parallel, each scoring every idea in one step with method `score-ideas`:
  product-owner (value, alignment, urgency), architect (feasibility, effort), adversary at the
  reviewer tier (novelty and challenge). 10 is best on every dimension, and the script takes the
  geometric mean.
- Produces: scores.

### register

- Step and agent: clerk running `vsdd idea register` ([[command:idea-register]]).
- Produces: duplicates and ideas in cool-down removed; the rest registered.

### briefs

- Step and agent: researcher (planner), one per idea above the threshold.
- Produces: idea briefs, stored as `.factory/research/<date>-idea-<ID>.md`.

### close

- Step and agent: clerk.
- Produces: decision `ideas` with the ranked report.

A schedule is a headless command (`claude -p "/vsdd-factory:discover"` with the Workflow tool allowed)
run by cron or launchd; the recipe is documented and tested by [[packaging:documentation]].

## `assess` mode

Survey, one research step, one synthesis step by researcher giving a recommendation of go, caution or
stop with its evidence (and a draft brief when the subject was raw text), then a checkpoint that
attaches the assessment to the brief, opens the cycle and opens decision `brief`. It opens the cycle
through the same code as `vsdd checkpoint brief` ([[command:checkpoint-brief]]), so that when the
brief is approved, `spec`, `plan`, `wave`, `verify` and `release` have a cycle directory for their
closures, decisions and evidence. A fixture test holds it: assess, approve the brief, and the `spec`
survey sees an open cycle.

## Ends

Decision `ideas` (scan) or `brief` (assess) — human stops ([[topic:human-stops]]). The return value is
a workflow result ([[schema:workflow-result]]).

## As built

The script is `workflows/discover.js`. `mode` is `assess` with a subject, else `scan`; a subject
is an idea id (`ID-<n>`), the brief, or a request text. A subject that ends `brief.md`, and the
word `brief`, name the brief: the survey command carries `--subject brief`, and the brief's path
rides the research prompt alone. Market and competitors always run; a stored input feeds the lane
its source's name begins with — usage, market, competitors, else feedback — and feedback and
usage run only with an input. A stage whose result travels in the script (the synthesis of a
scan, the scores) runs in every run that reaches it; one whose result is a file is skipped when
the survey's `done` holds it, and collect and register repeat safely. A candidate scores every
dimension of its scorers' methods with a value from 1 to 10; the idea's score is the mean of its
seven values rounded to two decimals before it is compared or sent, and a value absent, not a
number or outside 1 to 10 leaves the idea unregistered and named. A brief is written for each
registered row with status `proposed` and a score above 6 — an undecided duplicate too — when
`brief-<ID>` is not in done. The close's word — a refusal's reason, the missing tool's remedy, the
sentence that the checkpoint did not answer — is kept whole at the summary's end, and the summary
is what is cut, to the result's 600 characters; the run's `Left out` note is whole where it fits
and no close's word follows it, and is otherwise the word that gives way, ended at a whole word.
A refusal's reason that alone passes the 600 characters is its own first 600 characters, and a note still owed is not composed.
When two words meet, the later one is whole and the earlier keeps what room is left: a Left out
note that already stands in the summary is part of the summary a close's word cuts, and a note
still owed when the close answers is composed before the close's word, which cuts it with the
summary. Before the missing tool's remedy or the sentence that the checkpoint did not answer, a
note still owed is composed into the summary those words cut. The step names are
survey, collect, `research-<lane>`, synthesize,
`score-<agent>`, register, `brief-<ID>`, the assess research and synthesize, and the close.
