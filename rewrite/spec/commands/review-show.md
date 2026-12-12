---
kind: command
id: review-show
package: G3
sources: [BLUEPRINT.md#4.9, state.md#2.16, state.md#2.5]
---

# `vsdd review show`

Renders a unit's stored review findings for a person; a walled finding shows as its walled key and severity
unless the caller may read holdout.

## Syntax

`vsdd review show <unit> [--include-walled]`

`<unit>` is the closure file's stem: `<workflow>.<subject>`, or `<workflow>` alone for a workflow of the
perimeter table ([[topic:verdicts]]), else a story id. The subject is a path segment; anything else is a
usage error.

## What it does

"Rendered findings" for one unit. The findings "still open when a loop ends are copied into the decision
packet" and the verdict is computed from the stored passes ([[topic:verdicts]]); "a person reads them with
`vsdd review show <unit>`, which renders the [findings]". The command answers the computed verdict, the
count of walled findings, the reasons a record was skipped and the problems of sources that could not be
read; it prints this clone's step records only, and the evaluation files are for the checkpoint's unit to
read.

Wall behaviour. "The exception is a walled finding: the closure record, the decision packet and
`vsdd review show` keep its walled key and severity only, with the line 'details are inside the holdout
wall', and the full form is in the evaluation file. `vsdd review show <unit> --include-walled` prints it
for a caller whose wall allows `holdout`, and for a person in a terminal. The walled key is `walled:` and
the first 12 hex" characters ([[topic:walled-findings]]). The command holds that decision itself, beside
the hook's `[reveals]`, so it stands with hooks inert: with the flag, it shows the walled findings when the
call has no caller key and standard input is a terminal, or when the caller marker names an agent whose row
of the wall table is no spike row and denies no `holdout` read; no marker, or an unreadable table, is
denied. A hidden finding prints as `- walled:<hex> [<severity>] details are inside the holdout wall`.

## Who may call it

"Any caller, subject to its wall" (read-only group).

## Output and failure cases

Rendered findings; "Nothing" is written. The plain output prints the line "Findings of <unit>:", then a
sub-heading "Blocking:", "Advisory:" or "Deferred:" for every list of the verdict that is not empty, with
one `- <key> [<severity>] <title>` line per finding under it — a hidden walled finding prints as
`- walled:<hex> [<severity>] details are inside the holdout wall` — and "- none." when no list is open;
the notice, when there is one, is the last line. Without the flag a walled finding appears only as its walled key
and severity; with the flag from a caller whose wall denies `holdout` it stays summarised, and the command
says so with the line "vsdd review show: --include-walled shows walled findings only to a caller whose wall
allows holdout, or in a terminal. In a terminal run: vsdd review show <unit> --include-walled".

With no counted record for the unit the command answers exit 1 with the line "vsdd review show: no review
pass is stored here for <unit> (a story id, or <workflow>[.<subject>])." One case is no failure: for a unit
of the release perimeter whose verification after a verified close has begun and holds no round yet, the
command answers exit 0 with the empty verdict and the notice "verification <n> of the cycle was begun and
holds no round yet: the rounds of the verifications before it are not shown". A corrupt record or an unsafe
`<unit>` exits 2. Every answer carries the keys `unit`, `workflow`, `subject`, `perimeter`, `verdict`,
`walled`, `walled_shown`, `skipped`, `problems`, `notice` and `error`; `notice` repeats, for a caller that
reads the JSON, the line the plain output prints after the findings (M1, or the line of a verification
begun).
