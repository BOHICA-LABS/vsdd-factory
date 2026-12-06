---
kind: command
id: cycle-close
package: S3
sources: [BLUEPRINT.md#4.9, state.md#2.16, state.md#2.5]
---

# `vsdd cycle close`

Repairs a cycle that did not close; person only.

## Syntax

`vsdd cycle close [--cycle <id>] [--version <v>]`

Without `--cycle` the candidates are the open cycles and the closed ones whose close has work left
([[topic:cycles]], `cycles_unfinished`); more than one candidate is refused and names `--cycle`. The
command is `mounted` and person only.

## What it does

"Repairs a cycle that did not close; person only. Opening and closing otherwise happen inside the checkpoint
and the survey" — the `release` checkpoint closes a cycle normally, "recording the close date, the version
and the state commit in `cycle.json`" ([[record:cycle]]). This command is the repair path for a cycle left
open when that did not happen.

When the cycle closes, evaluations and demo files leave the working tree and stay in the state branch's
history, unless `state.prune_closed_cycles = false` keeps them.

## Who may call it

The person — "Acts only a person may perform ... otherwise in their own terminal"
([[topic:command-conventions]]).

## Writes

The close fields of `cycle.json` for the stuck cycle ([[record:cycle]]).

## Output and failure cases

Exits 0 and 1 print one object with `cycle`, `state`, `closed`, `version`, `archive_commit`,
`requests` (the ids changed), `pruned`, `kept` (each `{path, reason}`), `flush` and `error`.

| Path | ok | Exit | `state` |
|---|---|---|---|
| Closed now; a closed cycle finished, or with nothing left | true | 0 | `closed`; `finished` |
| No `--cycle` and no candidate | false | 1 | `none` |
| `release@<cycle>` not closable (D6); a live lock entry; `flush_failed` | false | 1 | `refused` |
| Not a person; a hub; `--cycle` unknown; several candidates and no `--cycle`; an open cycle not dropped (D39, the clause below included) and no `--version` | - | 2 | the dispatcher's `{ok: false, error}` |

The close itself follows the write order of [[topic:cycles]]: the opening flush is committed first and
its `HEAD` — 40 hex digits — is recorded as `archive_commit` (decision D5); then the close fields, the
requests, the tree directories, the local runs and the evidence, then a last flush that commits the
deletions. A cycle already closed is finished: its record stays byte for byte and the rest of the order
is completed, which is the recovery of a kill in the middle. `state.prune_closed_cycles = false`
keeps the detail.

A closed cycle is listed as unfinished — and is a candidate without `--cycle` — only while a request of
its record is neither `done` nor `dropped`, or a *removable* target is left: a `demo/<cycle>/` or
`holdout/evaluations/<cycle>/` directory whose whole proof passes, or a removable ended run naming the
cycle. What the close kept with a reason — a live run, an uncommitted directory — does not hold the
cycle unfinished.

Closing reads the STORED status of the release decision (decision D6): the command closes a cycle whose
`release@<cycle>` decision is stored `approved`, or — decision D39 — a never-released cycle whose
`brief` or `spec` decision was settled `drop`; or — ORCH-504 — a cycle of the feature workflow, kind
`feature` or `hotfix`, whose route is a fast one
or not yet written, whose `blocked.feature` decision is stored `rejected` (the person's `descope`),
whose every story closure is descoped and none of whose stories is merged: the cycle's whole work was
descoped out of it, so it closes with no version too. The close does not itself take the stories out —
the survey does — so a close typed between the person's `descope` and the next feature survey still
asks for the version. The computed status is never read here: it would turn
`stale` with the release's own merge or tag commit.

Two refusals carry a remedy, each run by the refused caller: "give the released version: `vsdd cycle
close --cycle <id> --version <version>`", and "a run is live (<workflow> <subject>); wait, or when you
know it is gone: `vsdd lock release --force`".
