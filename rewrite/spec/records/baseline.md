---
kind: record
id: baseline
package: G7
sources: [BLUEPRINT.md#4.13, state.md#2.8, pipeline.md#2.9.8]
---

# Baseline

The baseline is the closure record of an ingest, an import or a release; at a hub a member's baseline is workflow `ingest`, subject `<repo>` (D4), read by the member's stories' gates.
`cycles/_standing/units/ingest.json` (or `import.json`, `release.json`), a closure record with a `baseline`
object (fields in [[schema:baseline]]). Tracked. A cycle's `cycle.json` names its baseline; the name is
`ingest` or `import`, and any value that is neither — the version [[command:release]] writes, or the tag
the hotfix opening writes — names the standing `release` record ([`cycle.json`'s `baseline`](#read)). Its
lists are too long for one closure record, which is
capped at 16,000 bytes, so each list is cut into page records — closures of workflow `baseline-page`,
subject `<name>-<part>-<NNN>` — at a member `subject <name>.<repo>-<part>-<NNN>`, for the member's
records sit beside the single project's — closure state `baseline-page` — written before the summary and
read only
when the summary counts them; a page beyond the summary's count is not counted.
A kill between pages, or between the pages and the summary, leaves such pages, and the next measure
writes pages 1 to n again. A record at a page's path that is no baseline page refuses the write
(`not_a_page`); it is left standing, for a person to move aside.

## What it holds

The summary carries: `kind: "summary"` and `v: 1`; `source` (the measurement's name: ingest, import or
release);
`head`, the integration head it was measured on (40 or 64 hex); `release_tag`, `git describe --tags
--abbrev=0` at the head matching `release.tag_format` with `{version}` as `*`, `""` when git exits 128;
`facts` — whether the test command ran, whether a JUnit report was read, and whether continuous
integration is required at the write; the recovered or imported contract ids
(`contracts: {count, pages, digest}`); and one row per measured part (`tests`, `lint`, `format`,
`scan`, `mutation`): `mode`, `at` (the commit the part was measured on), `exit`
(int or null), `count`, `pages`, `digest`, `sample` (at most 5 identities cut to 120 characters) and
`reason`. Every key is always there.

A part rises `none`, `exit`, `ids` and never falls; in `ids` it is never written again, but by a
`create` that replaces the record. `tests` is `ids` when a report was read, `exit` when the command ran
without one, `none` when `commands.test` or `commands.test_report` is unset; `lint`, `format` and `scan`
likewise, the report a SARIF file. A part whose command is unset is recorded as not measured. A list
item is the first 16 hex digits of the SHA-256 of the identity's UTF-8; a contract id of at most 24
characters is its own item; items are sorted, a repeated identity repeated, at most 400 to a page; the
digest is the SHA-256 of the items joined by newlines.

## Judgement

The green, wave and release gates compare against it and fail only on what it does not list; the rules
of this section are the one statement — [[command:gate-green]], [[command:gate-wave]] and
[[command:gate-release]] link here. An inherited test is one the record lists and, given the story's
base report, fails there too; a failing test that is not inherited and not the story's own — whose file
the diff from the base to the head adds or changes of class `tests`, or the red record's — may be
flaky: after one more run of the suite it is `flaky` if it passed there, else new; an inherited failure
is never rerun and never in `flaky`. A finding's identity is `tool|rule|path|` with the line's text,
whitespace collapsed, hashed — the line read in the measured tree, `""` without one — and a new finding
is the multiset now less the baseline's. On a part measured only as an exit status that failed there,
only the story's own tests fail; one that passed there is compared as an empty list (a findings part:
a non-zero exit fails).
A corrupted record (a summary or page that fails [[schema:baseline]], a page missing, a
count or digest not met) is strict: the gate fails on everything, and says so in
`metrics.baseline_error`; `gate ingest` measures again. (This rule is D5 of the unit's plan, as built.
BLUEPRINT 4.13 words it as "an inherited test that fails and then passes when the gate runs the suite
once more"; whether D5 reads that sentence or departs from it is a question put to the user, and no
decision records it yet.)

## Written by

`vsdd gate ingest` measures it ([[command:gate-ingest]]); for an import, `BL.create` writes every part
`none` and pages the ids the import brought ([[command:import]]), and the first survey that needs the
measurements takes them. A `create` that replaces rewrites the record unless the specification is
approved — for the name `release` alone, the approval test is skipped: the release baseline is written
by `vsdd release`, whose `baseline` part replaces the standing record, though the specification is
approved, unless the released versions hold one above the release's (an older line): then the record is
left and the release closure's `notes` gains one line. One standing record, of the highest release. A
summary written before a part that no story gate takes reads that part as `none`; the next take measures
it. The release record's parts are written `none`, and are taken at the release commit by the locked
survey's `baseline_take` row (survey-upkeep's); while that row serves only the names `ingest` and
`import` — WB-release-9, S3's to land — a cycle whose baseline names the release version reads the
parts as `none`, and the gates judge them unmeasured until a take measures them.

Limits (decision D8). A cycle that is no hotfix is served the record whatever its `baseline` names:
every release reaches the integration branch, so the record of the highest release is on its line. A
hotfix is served the record when its `baseline` — the tag the opening writes — is the record's
`release_tag`; a hotfix cut from another line is served nothing, and the gates run strict,
`metrics.baseline_error` naming both, until the hotfix closes. A hotfix release whose `merge.back` is
rejected leaves the record on a release the integration branch does not hold; the lists then differ
from the line by the hotfix's own changes, and what the hotfix fixed counts as new there, loudly.

## What it is for

The green, wave and release gates read it and fail only on what it does not list, and they apply mutation
and coverage thresholds to the modules the cycle touched. The gate result lists the flaky tests of the
comparison (Judgement, above), and the list is copied from the evidence into the unit's closure record,
where `vsdd report debt` reads it. A cycle with no release, ingest or import baseline is a first
release, and `verify` runs it in full scope; every other cycle runs in delta scope.
`vsdd report debt` lists what the baseline recorded and the flaky tests the closure records hold.

## Team use (decision D33; built when the build widens)

A commit made by hand never changes a recorded baseline; what it broke fails the next gate as new
([[topic:team-delivery]]).
