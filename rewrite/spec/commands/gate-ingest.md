---
kind: command
id: gate-ingest
package: G7
sources: [BLUEPRINT.md#4.9, state.md#2.16, pipeline.md#2.9.8]
---

# `vsdd gate ingest`

Measures ingest coverage and the baseline record of an existing codebase.

## Syntax

`vsdd gate ingest --run <id>`; `--repo <name>` at a hub. A job command ([[topic:long-commands]]; no
`--only`).

## At a hub

One run measures every `[[repo]]` entry, one after another in file order — a baseline precedes the
first cycle and names no story — and answers one joined result: `passed` when all are, `sha` the hub
head, `metrics.repos` a row a member, every failure of a member prefixed `<repo>: ` and cut at 400 characters
behind the prefix, `error` the first failing member's line whole, or the fault's whole text where
the hub head cannot be read. The run's own repository
measures that member alone when no `--repo` is given. `--repo <name>` measures that member alone; a
member's baseline is D4's `ingest.<repo>` ([[record:baseline]]), and the joined answer carries an
evidence record at the hub head and the coverage keys beside `metrics.repos`. The `flags` row makes no per-member row here: the
per-repository form is FJ-7's, and until it is built a hub with flags on passes no gate, loudly.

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
cites. At a hub a member's files are listed from the member's head and a citation names the bare path
inside the member or the `<member path>/<file>` form the ingest prompts ask for
([[workflow:ingest]]). Not met, no source file, or an analysis file unreadable: the gate fails, `failures[0]` says which.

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

Usage errors, `ok false`, exit 2: `--repo` in a single project (M1); `--repo` of no `[[repo]]` entry
(M6); no `--repo` at a hub and no member of the run (`repo_needed`). Not attempted, `ok false`, exit
1: an invalid configuration; a member not cloned; no local integration branch; an approved
specification — not asked of a member's own ingest that holds the amendment: a run opened by `--repo`
for a member the hub's file names, whose record names that member as its repository and as its
subject, measured at that member alone — the caller's `--repo`, when one is typed, must name that
same member, and any other is refused (ORCH-903; ORCH-1377) —; a run that is unknown, ended or not an
`ingest` run.

## Output and failure cases

"Gate result" ([[schema:gate-result]]); coverage under the share sends the run back through the
analyze stage, at most 2 rounds.
