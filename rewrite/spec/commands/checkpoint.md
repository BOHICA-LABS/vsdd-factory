---
kind: command
id: checkpoint
package: S3
sources: [BLUEPRINT.md#4.9, state.md#2.16, pipeline.md#2.5]
---

# `vsdd checkpoint`

Last step of every workflow: closes what the evidence supports, opens decisions, commits and pushes state,
releases the lock and returns next.

## Syntax

`vsdd checkpoint <workflow> --run <id> [--outcome failed]`; `vsdd checkpoint brief` is
[[command:checkpoint-brief]].

## What it does

"Turns the run's step records and evidence into closures and decisions, writes holdout evaluations (with any
walled findings), retires research reports a step superseded, stops products the run started, flushes,
pushes, releases the lock, and returns `next`. The `release` checkpoint closes the cycle. The `discover`
assess checkpoint opens the cycle with the `brief` decision."

"The command reads the step records and evidence of the run, closes the units the
evidence supports, opens a decision packet for each blocked unit, saves state, releases the lock, removes
expired spike worktrees and returns `status`, `progress`, the decisions it opened and `next`. That object is
the workflow's return value, so the main session receives a few hundred bytes per run." "Every return after
a successful survey goes through the checkpoint, which releases it, including on failure."

Digest computation for the decisions it opens: "`vsdd checkpoint` computes the digest of what is being
decided (the specification file set for `spec`, the commit for `release`), over the files exactly as they
are" ([[topic:digests]], [[record:decision]]).

For `story`, each story of the run whose closure is not yet `closed` is assessed from the run's step
records, the evidence and the tool's verdict — a closure already `closed`, left by a checkpoint killed
before its evidence drop, has only that idempotent drop retried. The stage entries the rungs support
carry the commit each stage reached and the step records' artifacts; for a delivered story the checkpoint
also writes the `tests` and `implement` entries that [[record:closure]] defines, read from the story's
evidence before it is dropped (decision D35); the closure verdict is the
recomputed one when a pass is stored and stays as stored when none is; `flaky` accumulates; and at most
one decision per story is opened, by the mapping of [[topic:human-stops]] — a blocked step by its kind,
the tool verdict's outcome, and `stuck` after `limits.failed_runs_before_stuck` runs without a stage
entry or a decision. That count is of runs without a new stage entry and without a decision, from the
newest settlement of the story's own decisions, because step records carry no time and the results the
script computes itself are never stored. A last delivery `state` that is not `merged` opens nothing by itself, and the
`stuck` packet quotes that state with its `detail` and, for a refusal, `needs_person`. One
`closure_update` then
writes the position, the stage entries (only when new or at a new commit, so `at` dates the commit), the
verdict, `flaky` and the decision pointer, and for a delivered story `state: closed` and `closed`, after
which the story's evidence is dropped. `status` is `failed` with `--outcome failed`, `done` when every
story of the run is delivered, `blocked` when an undelivered story's closure names an open decision, else
`partial`; `decisions` lists what this call opened; a configured [[config:notify]] channel is logged as
`notify.failed`, never silent, until the channels are built.

## Who may call it

`clerk`; the main session for the `brief` variant.

## Writes

Closure records ([[record:closure]]), decision records and packets ([[record:decision]]), holdout
evaluations ([[record:holdout-evaluation]]), `cycle.json` close fields or its opening, retirement of
superseded research, the state push, releasing the lock ([[record:lock]]).

## Output and failure cases

`status`, `progress`, the decisions opened and `next` ([[schema:checkpoint-result]], and
`next` is the workflow result's next object). With `--outcome failed` the run closes as failed, which the
next run retries.

## The frame's close (built by the widening; plan wave-2 survey-plan.md)

Every workflow but `story` closes through the frame: the steps run, stages, assess, decide, closure,
notify, flush, push, release, answer; the six keys of the result print on every path and exit 2 is
the usage refusal's, as for the survey. Decisions of the build:

- D8 (the close rules). `spec`, a `feature` on the standard route or with `--amend`, and an `ingest`
  of the project: `review` and each gated stage done, and the `spec` decision opens with the
  specification digest, its files, and `accepted` the ADR ids that are not `rejected`. `plan`:
  `schedule` and `review`; the `plan` decision opens when `stops.plan` is `always`, or the measured
  plan gate's answer carries `metrics.estimate.agents` over `stops.plan_ceiling_agents`, unless a
  `plan` decision is stored approved after the newest stage entry. A fast-route `feature` closes
  when every story closure of the cycle is merged, one at least, and opens no decision.
  `discover` closes at `register` (decision `ideas`) or `synthesize` (decision `brief`); an
  `ingest <ref>` closes at `port-analysis` and opens nothing; `spike` closes at a done record.
  A close drops the evidence of each gate the frame measured, under the gate's own name.
- D7: a unit's exceptional decision is `<kind>.<unit>`, the unit its subject, else its workflow; a
  blocked record or the stuck count (`limits.failed_runs_before_stuck` runs without a stage entry or
  a decision) opens `blocked.<unit>` and the result is `blocked`.
- D10: the `plan` checkpoint sets an amendment request `done` once the cycle's own `spec` decision
  was approved after the request's `received`.
- D12: when a decision opens, the configured [[config:notify]] channel runs. `command` runs
  `/bin/sh -c <notify.command>` in a detached worker, bounded at 60 seconds, with
  `VSDD_DECISION_ID`, `VSDD_DECISION_KIND`, `VSDD_DECISION_SUMMARY` and `VSDD_DECISION_PACKET` in
  its environment, never in the command text; a failure, a timeout or an unbuilt channel is the
  `notify.failed` event, never silence. `github-issue` is not built yet.
- The push (D19's successor) is `commits.push`: `off`, `no_remote` and `team` are ok answers; a
  failed write or flush, or a push answer that is not ok, ends `ok` false at exit 1 — the lock is
  released all the same.

## Feature flags (decision D31; built when the build widens)

Not on the thin slice path. The checkpoint keeps one deferred item for each live temporary flag, opens
the `merge` decision that a flag's removal waits for, and prints the flag lines of the `spec` packet and
the flag section of the `release` packet ([[topic:flag-lifecycle]], [[topic:flag-system-choice]]).

## Team use (decision D33; built when the build widens)

Not on the thin slice path. The checkpoint writes the tracked copy of the red record and pushes the
branch of each story in flight under the branch's own name (T-HANDOFF), removes the claims its run no
longer needs (T-RELEASE), and publishes through the sync. Its result gains the sync's outcome, the story
branches the remote did not accept and the story worktrees that hold uncommitted changes. When the sync
does not end `synced` the run is ended all the same, and the next sync publishes
([[table:work-claim-checks]], [[command:sync]]).

## Shipped scripts only (decision D36; built when the build widens)

Not on the thin slice path. The checkpoint gains no check of its own. It is refused like every run
command when its caller is not a step of a run judged shipped, and the step records it reads were
stored only for such steps (O-RUN and O-STORE in [[table:script-origin-checks]]).

The promise above that every return after a successful survey goes through the checkpoint, which
releases the lock, stands. A run is judged at its launch, so a plugin rebuilt or updated under an open
run does not turn its checkpoint away ([[packaging:workflow-manifest]]); and a run that was never
judged shipped holds no lock, because its survey opened none. Where the verdict of an open run does
turn to a refusal, because the session's records are gone, the lock is released as for a run that
died: at the session's end, or when it goes stale ([[topic:run-lock]]).
