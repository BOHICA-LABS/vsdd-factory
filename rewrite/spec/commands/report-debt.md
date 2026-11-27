---
kind: command
id: report-debt
package: S6
sources: [BLUEPRINT.md#4.9, state.md#2.16, BLUEPRINT.md#3.4]
---

# `vsdd report debt`

Derived report of waivers, advisory findings, flaky inherited tests and the debt a baseline recorded.

## Syntax

`vsdd report debt`

## What it does

"the derived report of waivers, advisory findings and flaky inherited tests, all read from closure records,
and the debt a baseline recorded." "`vsdd report debt` lists what the baseline recorded and the flaky tests
the closure records hold" — the flaky identities are copied from gate evidence, which is not kept, into the
unit's closure record, "which is where `vsdd report debt` reads it" ([[record:closure]],
[[record:baseline]]).

Inherited debt does not block new work: "A test that already failed, a lint or scanner finding that already
existed, and a module the cycle did not touch do not fail a gate; anything new does. `vsdd report debt`
lists what was inherited, and `maintain` pays it down" ([[topic:brownfield]]). It also appears as the debt
figure inside [[command:gate-sweep]]'s job, "this replaces the technical-debt register sweep".

## Who may call it

`clerk` (derived view; read-only).

## Writes

Nothing: it is a derived view ([[topic:stored-and-derived]]).

## Output and failure cases

One JSON object with `ok`, `units_read`, `waivers`, `advisories`, `flaky` and `baselines`; the report
holds counts and identities, not finding lists. The builder runs over every closure record of every
directory under `.factory/cycles/`, `_standing` included: `waivers` and `advisories` are the rows a
closure's `verdict` counts over 0, `flaky` the rows whose `flaky` list is non-empty, `baselines` the
rows whose `baseline` object is non-empty, copied as stored. A directory whose name no safe segment
allows is skipped: every closure's path is built through the segment rule, so such a directory holds
no closure vsdd wrote. Every row is
`{cycle, unit, ...}`, the unit the closure's `workflow.subject` or `workflow`. Exit 0 also when every
list is empty; a project with no baseline and no closures has nothing to report. A closure record
that does not parse or fails its schema is exit 2 naming it. Read-only: writes nothing.

## Feature flags (decision D31; built when the build widens)

The report also lists the flag debt: the figures and the flags that [[topic:flag-lifecycle]] names under
"The release".
