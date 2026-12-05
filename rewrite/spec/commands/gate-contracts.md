---
kind: command
id: gate-contracts
package: G7
sources: [pipeline.md#2.9.11, BLUEPRINT.md#4.9]
---

# `vsdd gate contracts`

Measures, at a hub, that every consumed interface matches what the integration was last built
against; a stale pair serves its consumer a fix story. Answer shape: [[schema:wave-gate-data]].

## Syntax

`vsdd gate contracts --run <id>`. A job command ([[topic:long-commands]]). No `--only`
([[topic:gates]] gives `--only` to four other gates) and no `--repo`: the gate measures the hub.

## The pairs

A pair `(P, C)`: an `active` subsystem of member `C` lists in `depends_on` a subsystem of member
`P`. `P`'s interface is the digest ([[topic:digests]]) of the depended-on subsystem's contract files
that are not `retired`. The reference lives in the standing closure of workflow `contracts`, at
`pairs["<P>.<C>"].digest`. A pair is `new` (no reference: set now), `current`, `rebuilt` (changed,
and a delivered story of the cycle carries the `source` `integration:<C>:contracts.<P>.<digest12>`
exactly — this measurement's finding key: the reference moves) or `stale`: one finding per stale
pair, key `integration:<C>:contracts.<P>.<digest12>`, severity `high`, owner `implementer`, and, in
a run with an open cycle, its fix story by the wave gate's fix story cutter with
`origin="contracts"` and `repo=C` — one story a pair, admitted, named a member
([[topic:multi-repo]]). The reader the due stage calls answers `new`, `current`, `changed` and
`skipped`; the job separates `rebuilt` from `stale` by the cycle's delivered stories. The gate's
`sha` is SHA-1 of the hub head and the digests ([[command:gate-integration]], "The hub head").

## Paths

Usage, a project that is not a hub or a configuration that does not load: the dispatcher's object,
exit 2. The run unknown or ended: `the run cannot be used: <reason>`, exit 1. A member not cloned:
M4's line (`member <name> is not cloned at <directory>: run vsdd status --fix`), exit 1. A run whose
record names a `repository`: `gate contracts measures the hub: the
run names the member <name>`, exit 1 — each nothing written. The job runs: the pending object,
exit 0; held: `true, true, 0`; not held: `true, false, 1` with the findings and, for each stale
pair, its fix story.

## When it cannot measure

A subsystem or contract file unreadable, a subsystem's `repo` that is no entry, a provider with no
contract: the pair is named in `metrics.skipped` and is never `current`. The standing closure
corrupt, or the reference write refused: the run is not attempted with the record named — no pair
reads `new` where its reference is unknown. An unreadable cycle list is a line of `failures` beside
the findings. One broad handler answers a crash of the worker as `contracts crashed: <repr>`, never
a traceback. The writes of a measured run are the fix stories, the reference (by the closure update)
and the evidence record; a story is found again by its `source`, so a kill never serves a pair
twice ([[topic:long-commands]]).

## What the tests hold

The path table against the schema, the four pair states worked by hand, the member a fix story
names, and the skipped faults: `tests/unit/test_hub_run_gates.py`.
