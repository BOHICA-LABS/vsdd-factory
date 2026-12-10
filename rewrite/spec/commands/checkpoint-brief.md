---
kind: command
id: checkpoint-brief
package: S3
sources: [BLUEPRINT.md#4.9, state.md#2.16, pipeline.md#2.9.9]
---

# `vsdd checkpoint brief`

Opens the cycle and the brief decision when the person says the draft brief is ready; takes no run.

## Syntax

`vsdd checkpoint brief`

## What it does

"Takes no run. Opens the cycle and the `brief` decision when the person says the draft is ready." The
command table: "`checkpoint brief` takes no run and opens the cycle and the `brief` decision; the
checkpoint of `discover` in assess mode does the same through the same code." Assess
mode "opens the cycle through the same code as `vsdd checkpoint brief`, so that when the brief is
approved, `spec`, `plan`, `wave`, `verify` and `release` have a cycle directory for their closures,
decisions and evidence."

## The states (plan wave-2 survey-plan.md 3.3)

One opener, `open_brief` (the `discover` assess close passes its assessment): with no product cycle
open the cycle opens and the `brief` decision opens with the brief file and its digest; the flush
follows and the result is `needs_human` with `progress` true. With a product cycle open the decision
opens again — absent (a kill), `revise`, or open with another digest; the same digest opens it again
too — and `progress` is false. Refusals at exit 1, each with its remedy: another cycle that is
neither product nor hotfix names it ("cycle <id> is open"); a `brief` decision already approved; the
decision dropped, with
"the brief was dropped; close the cycle: `vsdd cycle close --cycle <id>`"; a `brief` decision record
the store cannot read, the store's own words with the record's path ("the decisions cannot be read:
<fault>"); no brief file, or one
failing `check_paths`. The brief is a draft when no `decisions/brief.json` of any cycle holds its
digest — that is the route's draft row.

## Who may call it

"`clerk`; the main session for `brief`" — the brief checkpoint is the main session's. The `auto-allow`
rule grants the main session's own `vsdd checkpoint brief` call, "which the driver and the brief skill
run".

## Writes

`cycle.json` for the new cycle ([[record:cycle]]) and the open `brief` decision
([[record:decision]], [[table:decision-kinds]]).

## Output and failure cases

Returns through the checkpoint result shape, with the cycle the decision opened in beside the rows
(`cycle`; the decision rows themselves carry only `id`, `kind` and `summary`);
"Opening and closing otherwise happen inside the checkpoint and the survey" — there is no other opener
of a cycle.
