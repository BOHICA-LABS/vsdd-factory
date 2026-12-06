---
kind: command
id: survey
package: S3
sources: [BLUEPRINT.md#4.9, state.md#2.16, pipeline.md#2.5]
---

# `vsdd survey`

First step of every workflow: checks the caller marker and preconditions, opens a run, takes the lock,
makes worktrees and returns what is done.

## Syntax

`vsdd survey <workflow> [--subject] [--repo] [--cycle] [--request-uri] [--guidance-uri] [--question-uri] [--amend] [--intent <value>] [--severity <value>]`

## Frames (D1)

Every built workflow, the story included, is a frame of `vsdd.state.surveys`; the story's own steps
are the admission at `begin`, the re-measure at `settle`, the closure's done entries at `done` and
the unit among `units`, and the settlement
hold is the row placed after `preconditions` — so a row any unit registers runs for the story too.
The cycle a cycle frame runs in is `--cycle` (an open cycle, else exit 2), else the open cycle that
is no hotfix, else the open hotfix. The cycle row of `verify` and `release` is the picked cycle's
openness — a hotfix cycle included, also beside an open product cycle with `--cycle` (D3); without
`--cycle` beside an open product cycle the pick order takes the product cycle. The checks run in one order, stated once here: the caller marker,
the preconditions (the story's own rows among them), the settlement hold, the unit's own decisions,
the opening flush, then the lock (AU-S2-07). Descoping belongs to the parent frames, under their
lock; `survey story` only refuses (D2, M6). The story unit carries the verdict's deferred findings,
the delivery's pull request, the adoption conflict for its `blocked` field, the waiver words
expanded to the walled findings' keys and — a directed unit — its open findings.

## What it does

"Checks that the caller marker for this call exists (the hooks are alive) and the workflow's preconditions;
then commits pending state, opens a run, takes the lock, makes worktrees and diff patches, applies the done
test, applies an approved toolchain file to unset `[commands]` and `[paths]` keys, and returns the survey
object." ([[topic:caller-identity]], [[topic:workflow-shape]])

Per workflow: "For `feature` with a request it writes the request file and opens a cycle, or leaves the
request queued when a cycle is active; with `--amend` it runs inside the open cycle. For `spec` it marks
the run as holding an amendment only when the latest `spec` decision is stored `approved`, the cycle began
with a brief, and the cycle has no `spec` decision of its own — the cycle's own decision is the one in
`cycles/<cycle>/decisions/`. For `spike` it stores the question in the run record and takes no lock." Free
text arrives percent-encoded in the `-uri` options, "because a script cannot write a file and a clerk's
command takes no standard input". The spec survey's mark is not "opening an amendment" for the state
page's clearing rule (state.md 2.8): the marked run opens and clears no amendment request.

Order of the checks: "The command first checks that the hook runner is alive for
this very call (the caller marker the hook wrote for it) and that every precondition is met.
Only then does it commit any pending state, open a run record, take the run lock, and make the worktrees
and diff patches the units need." "If a precondition is unmet no lock is taken and the script returns at
once with the reason and `next`."

For `story`, between the preconditions and the flush, the command first brings the cycle's requests
level under `flush.lock` — the one write before the flush ([[command:decide]]: the request a settled
decision owes), so a spike closed after the request was received releases the story; a `flush.lock`
another process holds is the refusal "the story's requests cannot be read: …", at exit 1. Then the
story a settlement holds is refused: when the cycle's requests name an
`active` request whose decision is the story's `blocked.<s>` or `spec-gap.<s>`, the survey refuses with
the remedy — "story <s> waits on spike <name>: `/vsdd-factory:spike open <name> -- <the mission>`", or
"story <s> waits on amendment <request id>: `/vsdd-factory:feature --amend`" — and nothing else is
written. The route's next step and `vsdd status` read the hold with no lock and no write: a request the
reconcile would mark `done` releases there at the next survey. Then the command checks the story's
decisions: a story
whose open decision (`spec-gap.<s>`, `blocked.<s>` or `finding.<s>`) waits is refused with the `decide`
line and the packet path, and a story a decision descoped is refused too; nothing is written, no lock
taken. The refusal lists the decision that waits in the answer's `decisions`, for the story and
every other frame, and ends with "A person settles this: type `/vsdd-factory:decide <id> <choice>` in the
session, or run `vsdd decide <id> <choice>` in a terminal." The mission is the request body's first line after the `Decision
<id>@<cycle>, settled <stamp>` header that carries text — the settlement note, else the packet's first
line that is not a heading — cut to 120 characters, on one line, never run. A latest `spec` decision stored `approved` that reads stale is opened again
here too, under D9 below, and the refusal names it; a record not
committed and unchanged is the refusal ("flush first"), with nothing replaced. After admission, a gate whose evidence no longer covers the head and whose stage the closure
records as done at the head is measured again through the gate registry, with what is left of `--wait`:
while the gate's job runs the survey answers `{"ok": true, "state": "pending", "retry": <command>}`
(the pending object, not the survey schema) and keeps the run and the lock, so the clerk re-runs the
command; a gate that could not be measured ends the run at exit 1 with the gate's error, the lock
released. Red cannot be measured again away from the head: when the closure says the tests were done at
an earlier commit still on the branch and its red record is gone, the run ends at exit 1, the lock
released, with `ok: false` and an error naming that commit — a build that measures red at a recorded
commit can lift it.

Adoption. A remote story branch whose pull request carries the story trailer and whose tracked state shows
the story undelivered in the open cycle is adoptable: "the survey fetches it and continues the delivery from
the open pull request"; otherwise the unit is reported blocked with kind `conflict`.

## Applying the toolchain

When a `spec` decision is approved, the toolchain file it approves
(`.factory/specs/architecture/toolchain.toml`) fills the `factory.toml` keys that are still unset — the
facts of the applying: the tables it may carry, what counts as unset, the placement grammar and the
measurement, are stated in [[artifact:toolchain]], the one home.

## At a hub (built by the widening; plan widen/wave-4/hub-state.md 3.6)

`--repo <name>`, the members' refusals and locks, `project_dir` and `head`, and the `multi` frame are
their own page, [[topic:survey-at-a-hub]].

## Who may call it

`clerk` — "The clerk step that opens every workflow".

## Writes

The run record ([[record:run]]; each story unit the survey returns is recorded in the run's `stories`),
the lock ([[record:lock]]), `cycle.json` when a request starts a cycle
([[record:cycle]]), worktrees and diff patches via the worktree library ([[topic:worktrees]]), the request
file for a new `feature`, the toolchain application to unset keys; and, for `import` baselines, the
first-survey measurements.

## Output and failure cases

The survey object ([[schema:survey]]): "project directory, plugin root, the run id, preconditions with
whether each is met, the units and their positions, each stage name recorded as `done` (a stage not listed
is `todo`), the limits and thresholds from project configuration, open and settled decisions, and `next`".
The `config` requires its seven members — `tier_override`, `review_rules`, `holdout`, `notes`,
`revise`, `guidance` and `frame` — every one printed, empty where the survey has nothing to say
(ORCH-205), so a clerk's relay can lose none without the loss named. Its `leftovers` key lists the
unrecorded files of an earlier attempt that the survey's row set aside; the key's classes and the
flushes' guarantee are [[topic:survey-leftovers]].
Failure: no caller marker ("the survey refuses to start a run when its call has no marker, because that
means the hooks are not active for this session"), an unmet precondition, or a lock held by a live run
(`ok: false` with the holder). A lock the caller's own session holds for the same workflow and subject is
not a failure: the survey re-enters or takes over, as [[topic:run-lock]] sets out, so running the same
command again after an interruption continues the work.

## The workflow frame (built by the widening; plan wave-2 survey-plan.md)

Every workflow but `story` runs through one frame machine ([[topic:command-conventions]]): each
workflow's module carries a `Frame` — whether it takes the lock, the options it takes, its
preconditions ([[table:preconditions]]), its gated stage and gate, the decision its close opens — and
the body runs the ordered steps usage, marker, request, preconditions, waits, flush, begin, settle,
done, answer. A step raises `Stop` and only that; the dispatcher's usage refusal (exit 2) prints the
whole object in the schema's empty form ([[topic:command-conventions]]). Decisions of the build:

- D1: a stage is the `step.name` of a final done record, `-retry<n>` cut; a gated stage is done only
  when its registered gate, measured now, passes; records of runs started before the newest settled
  `revise` or `hold` of the unit no longer count, and a settled `revise` clears the closure entry it
  names (default `review`) and each later one whose `at` is not after its settled time. New closure
  entries are stored in the order of the work — the run's final done step records by their file
  times, the record's name on a tie — and "each later one" is that stored order.
- D2 (the done test): done records of the run, the closure's stored entries whose artifacts still
  exist, and done records of an earlier run of the same workflow and unit that ended without a
  checkpoint; another unit's records never count.
- D4: `feature` runs under subject `""`; one `feature` closure a cycle; `discover` is assess with a
  subject or a request text; `ingest <ref>` reads `.reference/<ref>`.
- D5: the per-workflow values ride `config.frame` of the survey object, never a new schema key:
  `spec` carries `amendment`; `feature` `request`, `queued`, `route`, `amendment`, `intent`,
  `severity`, `baseline` — the cycle's stored one; `baseline_of`'s reading when the cycle stored
  none (ORCH-198); `brief` — the artifact kind `brief`'s path when its file stands on disk, and
  the empty string when it does not, read from the registry and the disk, never from the
  baseline's word (ORCH-236); `discover` `mode`, `sources`, `ideas_dir`; `ingest` `mode`, `source`,
  `inventory`; `spike` `question`. The `spec` and `feature` frames carry `architecture` too, the
  stored data of the newest done architecture step record of the unit, read the way the done list
  is read (ORCH-204); `false` — the not-established form — where no done record holds the two
  lists, and the scripts' assessment steps are told to establish the answer from the architecture
  and the brief — or, on a project without a brief, the change request — then, never handed a
  missing input.
- D6: a `feature` request is resolved and written once `project_ready` and the marker hold, before
  any other check; the text is a `CR` id, or the body of a queued or active request, or new; with no
  text, the cycle's active request, else the oldest queued; with a cycle open the request is written
  and returned queued before the lock. Beside an open cycle of another kind, `--severity critical`
  opens the hotfix cycle ([[topic:cycles]]): the version is the newest released version with its last
  dot-separated part, all digits, raised by one; no released version, or one that spells no number,
  queues the request with M9's remedy ("/vsdd-factory:feature <CR>"). The opening writes the request,
  reserves the cycle id, takes the run and the lock in the hotfix's scope, opens the cycle
  `hotfix-<version>` with the release's tag as its `baseline` — the release closure's `tag`, else
  `release.tag_format` with the version set in (WR-survey-upkeep-1) — and makes the branch
  `hotfix/<version>` at the tag's commit — in that order, each idempotent after a kill. It pushes
  nothing and writes no note about the remote (D41 answer 3): `hotfix/<v>` reaches the remote at the
  hotfix's first delivery.
- D9: a latest `spec` decision stored `approved` that reads `stale` is opened again, in its cycle, by
  a frame's next survey or checkpoint; the packet lists the files changed since the approval inside
  the packet's budget, the list cut with `(and N more)` once the budget is reached —
  `git diff --name-only` over the specification set against the decision record's own commit, plus
  the specification files untracked; the record's previous commit stands in when the newest diff is
  empty, the record having been recommitted without a specification change since. The record file
  must be committed and unchanged; else nothing is replaced: "flush first".
- D11: a lock-free frame (`discover`, `spike`) takes no lock: the session's live run of the workflow
  and subject is returned when it holds no step record, else it is ended and a fresh one opens; the
  checkpoint ends the run. `run.request` holds 1,200 bytes.

The survey's `config.guidance` is the caller's `--guidance-uri` when it gave one, else the note of the
unit's newest settled `retry` of a `blocked` decision or of its newest settled `spec-gap` decision
answered `not-a-gap` (ORCH-634, ORCH-636), the newer of the two (ORCH-206: the note rides once,
reopening nothing), until a later close of the unit or a newer settled decision ends it. When the `spec`
close is held
for the empty repository's toolchain file, its sentence rides the guidance beside either of those, never
over them, and the done set loses
`architecture`, so the next run's architecture step writes it; an ingest or feature survey hears
none of it.

`scope` is `full` or `delta` (`plan`, `feature`). The free text of `--request-uri`, `--guidance-uri`
and `--question-uri` arrives percent-encoded and is bounded at 1,200 bytes; an option the frame does
not take, an unknown intent or severity, a bad subject or escape is a usage refusal.

## Feature flags (decision D31; built when the build widens)

Not on the thin slice path. The survey gains one step, F-FILL of [[table:flag-checks]]: it keeps the
approved flag settings in `factory.toml` and records the flags the code already reads.

## Team use (decision D33; built when the build widens)

Not on the thin slice path. On a team the survey gains two steps: a sync after the two rows that read
only the caller marker (`hooks_alive` and `shipped_script`) and before every other precondition,
without which no run starts (T-FRESH), and a claim for each scope the run needs once the lock is taken
(T-CLAIM). Where T-NOTICE's `runs` cell has it act ([[table:team-delivery-checks]]) it lists the hand
commits on the target branch (T-NOTICE),
and for a story branch that T-BRANCH's `runs` cell has it look for on the remote, it brings in what
arrived (T-BRANCH); there the adoption rule above gives way to the claim ([[topic:run-lock]]). Its
object gains `elsewhere` and `hand_commits`. The checks are [[table:sync-checks]], [[table:work-claim-checks]] and
[[table:team-delivery-checks]].

## Shipped scripts only (decision D36; built when the build widens)

Not on the thin slice path. The survey gains one precondition for every workflow, `shipped_script`: it
opens a run only when the caller marker of its own call says the calling step belongs to a run of a
script the plugin ships. Judged first, with `hooks_alive`, before every other precondition. Under
team use the opening sync comes after both, where the section above places it, so a survey that either
row refuses fetches, commits and pushes nothing. The row, its message and what the survey must not
write are O-OPEN in [[table:script-origin-checks]]; the capability is [[topic:script-origin]].
