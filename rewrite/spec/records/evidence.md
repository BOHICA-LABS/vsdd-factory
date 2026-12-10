---
kind: record
id: evidence
package: S2a
sources: [BLUEPRINT.md#4.7, state.md#2.8, state.md#2.16]
---

# Evidence record

`local/evidence/<subject>/<gate>.<sha12>.json`, with the raw output (`.log`, cut to 256 KB), the JUnit
report, or the diff (`diff.<sha12>.patch`) beside it. Not tracked. One record per gate and commit. Fields in
[[schema:evidence-record]].

Written by `vsdd gate`, `vsdd survey` (diff patches), `vsdd story deliver`.

Each record carries the commit it measured (`sha`), whether the gate passed, and the id of the bytes git
would apply going from the subject's base to that commit (`patch_id`): the diff read in fixed words that no
configuration and no attribute moves (no rename detection, a fixed context and hunk split, fixed prefixes,
full index lines, no textconv view and no external driver — the reviewers' rule of the patch reader) and
hashed by the product's own hash of those bytes — a SHA-256 after a cut of what a clean rebase alone moves
(the preamble before the first `diff --git ` line, the hunk headers' line numbers and tails — each
replaced, where the diff is of a tree, by the count of the earlier places of the base's file whose lines
equal the hunk's old side, read by the section's `index` blob id —, the `index` line of a text section),
every other byte kept, a binary section's whole `index` line among them, where its
two contents differ at. A rebase onto a target that changed any byte of the lines a hunk stands on (its old
side and its context, whitespace among them), put a line among them or took one away, or changed how many
earlier places of the file hold lines equal to a hunk's whole old side, moves the id, and at a head rebased
so the gate and the review are asked again. The pull-request delivery's own rebase is judged commit by
commit by the delivery's second seat, which reads the home's own id of each commit, place count and all; a
rebase it keeps is merged in the same call where the checks answer within it, and is judged by the lookups
at the next call where they are still pending ([[topic:governed-delivery]]). A kept rebase is one whose
every commit the home's own id reads equal, so the head the checks approve carries the change the stored
evidence covers, and where a pair cannot be measured the rebase is not kept — a head whose seat-measurement
failed is never merged apart from the stored one (ORCH-2162). Git's own `patch-id` is not the hash: `--stable` ignores every change of whitespace
and `--verbatim` is missing at the product's floor of git (2.34), and either let a verdict, the green and
demo evidence and a merge approval cover a later commit they never saw, or answered nothing at all. The id
is empty when there is no diff. It also carries a sequence number `seq`, stamped
by the store under `flush.lock` when the record is written: one more than the highest in the subject's
directory. The lookup orders the records of a gate by `seq` and keeps `at` for people, so two records
written within the same second keep their write order and not the accident of their file names
(S3B-records-1; [[schema:evidence-record]]). A re-freeze is a `red` record with
`refreeze: true`. The `red` record carries `frozen`, one entry per frozen file with its SHA-256, `tests`, the
new test identities, and `criteria`, the map from acceptance criterion to test
identities ([[command:gate-red]]). The green record's `flaky` list is copied into the unit's closure record,
because evidence is not kept (see [[record:closure]] and [[topic:evidence-lookup]]). The wave record carries
`base`, the base the wave measured from — the stories' delivery base that is an ancestor of all the others,
else the head — `table`, the names of its check table, `checks`, what the judge wrote per check,
`skipped`, the checks of the table that did not run, each with the reason that held it, and
`failed`, its capped failure lines ([[command:gate-wave]]). A failed `green` record carries `checks` in
the wave form: the names of the checks that failed, `passed` beside the command's `exit` where one
ran, and, for each check whose report is read for findings, `new`, the findings that are new
against the baseline, bounded to nineteen named entries and one `and <n> more` line, twenty in all;
where the store refuses the whole record, the map gives way within what the record's cap leaves —
named entries first, then the lists, then the map — so that a failed record is never lost to its
`checks`; a passing record carries no `checks`, and no verdict moves
(ORCH-1620, ruling (E2)(b) of 2026-12-08; ORCH-1730, ruling (T1) of 2026-12-08). A failed wave record's
lint row carries `new` the same way; where the store refuses the whole wave record, the named entries give
way first, then the lists and never the map, and last the lint row's sentences in `failed` take their short
form, so that a failed wave record is not lost to what its lint row says (co-final-product-314-C1-4,
ORCH-1918). The report of a base
commit, `local/evidence/_base/<sha12>.xml`, is kept beside the records and is not a record.

The sweep keeps each command check's output beside its record, and each check's sweep data under
`data/<run>/`.

Cap 8,000 bytes (the raw output beside it is cut to 256 KB). Kept until the subject's unit closes.
The base reports beside the records are not capped records; base reports older than
`state.retain_runs_days` are deleted when a new one is written.

## Feature flags (decision D31; built when the build widens)

A record may carry `metrics.flags` ([[table:flag-checks]]).

## Team use (decision D33; built when the build widens)

Evidence stays on the clone. One part travels. The checkpoint and `vsdd claim release` write a story's
latest passing red or re-freeze record to `cycles/<cycle>/red/<story>.json`: tracked, written only by
code, with the fields, the schema and the cap of the record above, so a red record that exists can
always travel. The flush checks it as it checks any tracked record. A clone with no local red record
reads that copy, under the same rule a local record is read under — its commit lies between the
story's base and its head ([[table:work-claim-checks]], T-HANDOFF).
