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
subject `<name>-<part>-<NNN>`, the page's number padded to three digits, from page 1,000 on written
with four and more digits and no leading zero, the reader taking exactly those names the writer writes
(ASCII digits alone, matched whole; a name in any other spelling is no page of the record) — at a
member `subject <name>.<repo>-<part>-<NNN>`, for the member's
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
likewise, the report a SARIF file — except that a part of these three whose command is configured and
whose report key is not is measured in mode `exit` at the base, by the exit code alone, with a reason
that names the missing report key and keeps what the command said there; while it stands excused it is
measured again at each story's base by the green gate's prepare — for `lint` and `format`, whose
commands the green gate runs (`scan` is not one, and no gate excuses it) — and of such a re-measure
only a pass
is written, so the excuse ends when the part first passes at a story's base; it is measured the day
the key is configured as it is today. A command of `lint`, `format` or `scan` that cannot start at
the base (exit 126 or 127) is no measure: the part stays `none`, and a non-zero exit of the command
fails the gate, as for any part in `none`; a suite that cannot start there is recorded in mode
`exit` with its status, which the judge refuses. A part whose command is unset is recorded as not
measured. A list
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
a non-zero exit fails). The excuse of a part that failed at the baseline with no report key holds for
one status alone, the one the record holds, at every gate that judges the part with the excuse; another
non-zero status is a failure of another kind and fails the gate with one line that names both statuses
and the remedy — configure the part's report key, which compares findings by name — and so do a command
that did not run at the gate (the runners' -1, no outcome at all) and a death by signal, with the
signal named. The cost of the status rule: a tool whose exit status counts or encodes its findings
fails a story that changes that status, one that pays the debt off included; the remedy is the report
key. The excuse ends when the command first passes at a story's base, or the part's report key is
configured. No readiness chore is asked for a part of these three that has a command and no report
key (a limit of 1.0): the person makes the command write a SARIF file and sets the key, `vsdd config
set commands.lint_report sarif:<path>`, and `commands.format_report` and `commands.scan_report`
alike. A command of a findings part that cannot start at the story's head (exit 126 or 127) is no
inherited failure, and it is judged before the recorded status, whatever the record holds: its failure
line survives the comparison whatever the part's verdict, at every gate that judges the part with the
excuse. A tests part in mode `exit` is judged by the same rules where the present status is judged: the green
gate and the wave gate's suite hand the status the command exited with now, its
excuse holds for the recorded status alone, a recorded or a present 126 or 127 is no excuse, and the
refusal names both statuses and the remedy: at a story's green gate, this gate measures the part again
once it has kept a readable report of the suite at the story's base, at the path `commands.test_report`
names — the run that first keeps the report measures the part at the next run;
at the wave gate the refusal names no step — the wave gate measures no part again, and a story's green
gate measures the part once it has kept a readable report of the suite at that story's base — the run
that first keeps the report measures the part at the next run (a named limit of
1.0).
A negative value is never a status, and the shell's own 128 above a signal's number is no status but a
signal's: the take leaves a finding command killed by a signal at the base unmeasured, records the suite
a signal killed there as `exit` with the death's status — the negative value where the lane's shell
`exec`'d the program, the shell's 129 up to 128 + the system's highest signal's number, read at the
judging, where it did not — and a record that holds a death by signal in either shape excuses nothing at
any gate, handed a status or not. At an ingest whose suite died at the take or wrote no readable report,
the spec decision's packet says beside the part's `exit` row what that record will do at the gates, in
words of its own: the failures of a positive recorded status are excused at the green gate and the wave
gate while the suite exits that status, a death by signal or a cannot-start code excuses nothing, and a
story's green gate measures the part again once it has kept a readable report of the suite at that
story's base.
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

A cycle with no release, ingest or import baseline is a first release, and `verify` runs it in full
scope; every other cycle runs in delta scope.

Every later cycle on this project is a delta against the baseline. The measured gates compare against
the baseline record: the green gate, the wave gate and the release gate fail only on a test failure,
lint finding, format finding or scanner finding that the baseline does not list, and on a frozen test
that fails; mutation and coverage thresholds apply to modules the cycle touched. The flaky rule for a
test the cycle did not add or change is the one Judgement, above, states; the gate result lists a
test that rule finds flaky in `flaky`, the evidence carries it to the unit's closure record, and
`vsdd report debt` reads it there
([[command:report-debt]]). A test the cycle added or changed gets no second run. What the project
inherited is listed by `vsdd report debt` and paid down through `maintain`. Plan coverage and
traceability apply to the contracts a cycle adds or changes, so approving several hundred recovered
contracts does not demand a story for each. A project imported from the old plugin has the same kind
of baseline, written by the importer, with the measurements taken by the first survey that needs them.

## Team use (decision D33; built when the build widens)

A commit made by hand never changes a recorded baseline; what it broke fails the next gate as new
([[topic:team-delivery]]).
