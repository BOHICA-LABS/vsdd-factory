---
kind: command
id: gate-ingest
package: G7
sources: [BLUEPRINT.md#4.9, state.md#2.16, pipeline.md#2.9.8]
---

# `vsdd gate ingest`

Measures ingest coverage and the baseline record of an existing codebase.

## Syntax

`vsdd gate ingest --run <id>`. A job command ([[topic:long-commands]]); no `--only`.

## What it does

The `ingest` workflow's "coverage and baseline" stage: "clerk running `vsdd gate ingest` as one job; a
second analyze round over the files no analysis cited, at most 2 rounds". It produces "Coverage evidence,
and the measured baseline: the suite result with the identities of the tests that fail today, lint and
format findings, the mutation score per module, scanner findings in existing dependencies, and whether a
suite, a JUnit report and CI exist". The gate's own pass test: "Cited source files at or over the
configured share" of the codebase — the share is the constant 0.8: cited source files divided by the
source files of the head, at least 0.8. The total is every file of `git ls-tree -r -z --name-only <head>`
in class `source`; cited are those a citation names in a `*.md` directly under
`.factory/analysis/codebase`. A citation is the text between two backticks on one line, holding no
backtick, less one suffix `:<digits>` or `:<digits>-<digits>`, equal to a listed path; nothing else
cites. Not met, no source file, or an analysis file unreadable: the gate fails, `failures[0]` says which.

The coverage is counted in the calling process at every call. The baseline itself is measured by one job
(`baseline take`), keyed by the integration head, whose work creates the record for a first measure and
replaces it at a new head or over a corrupt record — replace refused when the specification is approved —
and takes the parts that can rise. Every call starts that job again (the job layer serves a result
once), but at a steady state every part is already in `ids` and kept, so only the coverage is counted
again. A part whose command is unset is recorded as not measured.
A measured call ends by writing `{gate: "ingest", subject: "ingest", sha: <the integration head>,
passed}` through the evidence store, which the `step-results` rule checks; the summary stays the
baseline's record.

## Who may call it

`clerk` (the `coverage and baseline` stage).

## Writes

The baseline record for `ingest` — the closure record in
`cycles/_standing/units/ingest.json` ([[record:closure]], [[record:baseline]]), pages beside it.

## Refusals

A run that is unknown, ended or not an `ingest` run; an invalid configuration; a hub (the gate measures
one repository); no local integration branch; an approved specification — each is not attempted:
`ok false`, exit 1.

## Output and failure cases

"Gate result" ([[schema:gate-result]]); coverage under the share sends the run back through the
analyze stage, at most 2 rounds.
