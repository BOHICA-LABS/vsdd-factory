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
| Not a person; a hub; `--cycle` unknown; several candidates and no `--cycle`; an open cycle not dropped (D39, the clauses below included) and no `--version` | - | 2 | the dispatcher's `{ok: false, error}` |
| `flush.lock` not had within the store's wait of 3 seconds (another process holds it) | - | 2 | the dispatcher's `{ok: false, error}` |

The busy answer is a held `flush.lock`: where the lock is not had within the store's wait of 3
seconds because another process holds it, the close writes nothing and answers exit 2. On standard
error the answer reads `vsdd cycle close: the state is busy: flush.lock is held by another process;
run the same command again`; with `--json` the same line stands on standard error and standard
output holds the dispatcher's one object `{ok: false, error}`, whose `error` is `the state is busy:
flush.lock is held by another process; run the same command again`, the line without its label. The
answer is the same for an open cycle and for a closed one, and the same line typed again once the
lock is free goes through.

A last flush that does not go through is not the `flush_failed` refusal — that row is the opening
flush's and, where a lost claim is forgotten, the one more flush's: the answer keeps exit 0, `ok` true
and `state` `closed` or `finished`, the flush's state and message standing in `flush` and `error`, the
close fields written by then and the record and the deletions left uncommitted until the next whole
flush or full sync commits them.

The close itself follows the write order of [[topic:cycles]]: the opening flush is committed first and
its `HEAD` — 40 hex digits — is recorded as `archive_commit` (decision D5); where this clone's own sync
has reported a claim of the cycle lost, the close then asks the claim guard for `cycle.json`, forgets
those losses and runs one more flush, and that flush's `HEAD` is recorded as `archive_commit`; then the
close fields, the requests, the tree directories, the local runs and the evidence, then a last flush that
commits the deletions. A cycle already closed is finished: its record stays byte for byte and the rest of
the order is completed, which is the recovery of a kill in the middle.
Where team use is on and this clone's flush row holds a lost claim of that cycle, such a close also
forgets the cycle's losses, and its last flush commits the record the lost-claim selection held back, which the next sync
publishes; with team use off, or with no such entry, it does nothing more.
`state.prune_closed_cycles = false` keeps the detail.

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
the survey does — so a close typed between the person's `descope` and the next feature survey, where
no story of the cycle is merged — a single project's window: at a hub the survey there closes nothing
and the version remedy stands — refuses with a remedy that works there: `the descope is settled; the
feature survey takes the stories out and closes the cycle, or names what still stands in its way:
/vsdd-factory:feature <request>`, `<request>` the change request the cycle record names. The remedy is
asked beside the survey's own preconditions: for the frame's one open feature cycle its survey asks the
open cycle in the baseline's place (ORCH-198), and every other window's survey asks `baseline_exists`, so
the window holds there only where the project holds a baseline — a release, an ingest or an import — as
the survey reads one (ORCH-1592, ORCH-1753). The computed
status is never read here: it would turn
`stale` with the release's own merge or tag commit. A version typed at a close these two rows permit is
taken as any release close's: it stands in the record, and the request the record names reads `done`;
at ORCH-504's close with no version it reads `dropped`, at D39's `done`.

A clause beside it (ORCH-853) reaches a maintenance cycle: a cycle of kind `maintenance` that holds at
least one story closure, whose every story closure is descoped and none of whose stories is merged, was
descoped out of the batch — the person's `vsdd cycle close --cycle <id>` closes it with no version, and
the request its record names reads `dropped`, not `done` (a request that was not delivered). A
maintenance cycle with a delivered story, with a story neither delivered nor descoped, or with no story
closure at all is not dropped by this clause. The clause is a close with no version's alone: a version
typed at the close is never taken by it — with no approved release decision the close is refused, exit
1, `no approved release decision for <id>; the release checkpoint is the authority`, the record open
and the request `active`, and with one the release row closes the cycle as it closes any cycle, the
version stored and the request `done`. The clause reads every story closure of the cycle, so one
closure that cannot be read (does not parse, or fails its schema: a closure with no subject is one)
raises through the close with no version — the plain close and the close with
no `--cycle`, in the place of the version refusal — and through the
flag checks' released reader (`story_released`, which asks this rule), for any maintenance cycle that
holds it. The close typed with a version does not ask the clause and answers the
base's refusal (exit 1), or the release row's close where a release decision is
approved.

Three refusals carry a remedy, each run by the refused caller: "give the released version: `vsdd cycle
close --cycle <id> --version <version>`", behind which the refusal says that, as the cycle
stands, a close with a version is refused too unless its release decision is approved, and
that the release checkpoint is the authority; the window's, in a single project, between the person's
`descope` and the next feature survey, where no story of the cycle is merged: "the descope is settled;
the feature survey takes the stories out and closes the cycle, or names what still stands in its way:
`/vsdd-factory:feature <request>`", `<request>` the change request the cycle record names; and "a run
is live (<workflow> <subject>); wait, or when you know it is gone: `vsdd lock release --force`".
