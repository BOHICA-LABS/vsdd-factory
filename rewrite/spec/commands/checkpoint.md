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

## Frames (3.2, D4, D8)

Every built workflow, the story included, is a frame of `vsdd.state.surveys`; the story checkpoint's
per-story assessment is `checkpoint.apply_assessment`, called by the `child_stories` row for every
frame whose run admits stories — `story`, `wave`, `maintain`, `feature` on a fast route and
`verify` — and the
`review_verdict` row holds a close by `ctx.hold` (RS P15). The tool's verdict judges `review` in
the frames with a perimeter — the `review_verdict` and `stages` rows read it by
`unit_outcome.verdict_closes` in `spec`, `plan`, `ingest` and `feature` (`row_stages.JUDGED`;
a reference ingest, which runs no review and closes with no decision, is not judged — the frame's
own mode, a subject that names no member of a hub; a member's project run has a review, and its
records carry the member's name, so the row judges it),
never by a step's name. In `spec` and `feature` the row's `review` stands past a settled
`revise`, `hold` or `direct` of the unit, whatever stage it names, only where a review-loop
record of a run begun at or after it stands. `scenarios` too, past one naming it or a stage the
spec workflow lists before it (intake, domain, contracts, architecture, feasibility, assessments).
In `feature`, the scenario review is owed the same way past a settlement naming `evolve-scenarios`
or a stage the feature workflow lists before it (delta, story-draft, evolve, evolve-architecture,
evolve-properties, evolve-clones, evolve-port). A reference
ingest's
survey and checkpoint measure no gate — at a hub, a
reference whose clone stands under the hub's own `.reference/`, or outside the hub and its
members reached from there, and in no member's folder, while an entry under `.reference/` that
leads into the hub's own tree or to a member's folder asks the gate; at a single project, every
git work tree reached from `.reference/<subject>` (V8) — for the
ingest gate measures the calling project and the coverage stage is a project stage; the story's
assessment and the wave's and verify's close rules judge the
verdict in their own steps (3.8, WR-survey-build-29). The story's waiting
delivery opens `merge.<story>` with the delivery's patch id as its digest and its dependencies and
pull request (RS P3 a); a rejected one descopes the story, `close_pull` first (D2). `verify` closes
at the commit of `ref` — `GR.standing` writes `proven`, and on a route with no required step the
standing alone closes it; `release` closes the cycle through `cycle_close` and drops the cycle's
evidence; `maintain` writes its `report`, opens `finding.maintain` for a critical unfixable finding
and drops the run's sweep data (RS P9 c). `status` is `needs_human` also while a story of the run
has an open `merge` (D4). The evaluation row writes each run unit's holdout evaluation; the retire
row retires each path of a done record's `data.superseded` — the `maintain` run's and the `release`
run's retro (D8). A path of `data.superseded` that is not absolute is read against the project the
command names (`-C`), never against the directory the command was typed in. The frame's stuck rule
(`outcome.assess`) spares a run whose child holds an open decision or whose child's delivery awaits
a merge on the feature frame of a fast route and on the verify frame — the merge decision governs,
as the story's own rule spares it — and a descoped or closed child is no live waiter; and a run in
which a child gained a stage entry is not counted, nor any run before it.

## What it does

Turns the run's step records and evidence into closures and decisions, writes holdout evaluations (with any
walled findings), retires research reports a step superseded, stops products the run started, flushes,
pushes, releases the lock and returns `next`. The `release` checkpoint closes the cycle; the `discover`
assess checkpoint opens it with the `brief` decision. The `release` frame assesses no unit: an
unpublished release closes nothing, answering M8 (`cycle <c> is not released: run
/vsdd-factory:release again`, exit 1, `partial`), whatever its records returned.

The command closes the units the evidence supports, opens a decision packet per blocked unit;
its object is the workflow's result, a few hundred bytes a run.

Three judgements run with the machine's own (wave 3, RW S1f; WI-1). A `discover` scan's
`register` stage counts for the close when the run holds the three scoring steps' final `done`
records and every candidate of the final `done` `synthesize` record is in the idea registry by the
registry's key — never the script's word; a withheld candidate holds the close loudly ("run
/vsdd-factory:discover again"). A `spike` run's stage is its ledger entry: the checkpoint answers
`ok` when this run's entry carries a verdict, or, for a named spike, a session line of the run. At a project
ingest close whose recovered contract ids differ from the baseline's, the record
is recreated with them under the baseline's lock and approval guard and the parts measured
again; each low-confidence `synthesis` line — its sentence quoted to the line's end, wherever it
stands —, each `critical` `security` finding and each baseline part join the `spec` packet, and an
absent record or key is named, never an empty section. The expired spike worktrees are removed at
the release step (P3REQ-12).

Digest computation for the decisions it opens: "`vsdd checkpoint` computes the digest of what is being
decided (the specification file set for `spec`, the commit for `release`), over the files exactly as they
are" ([[topic:digests]], [[record:decision]]).

For `story`, each story of the run whose closure is not yet `closed` is assessed from the run's step
records, the evidence and the tool's verdict — a closure already `closed`, left by a checkpoint killed
before its evidence drop, has only that drop retried. The stage entries the rungs support
carry the commit each stage reached and the step records' artifacts; for a delivered story the checkpoint
also writes the `tests` and `implement` entries that [[record:closure]] defines, read from the story's
evidence before it is dropped (decision D35); the closure verdict is the
recomputed one when a pass is stored and stays as stored when none is; `flaky` accumulates; and at most
one decision per story is opened, by the mapping of [[topic:human-stops]] — a blocked step by its kind,
the tool verdict's outcome, and `stuck` after `limits.failed_runs_before_stuck` runs without a stage
entry or a decision. That count is of runs without a new stage entry and without a decision, from the
newest settlement of the story's own decisions, because step records carry no time and the script's
own results are never stored. A last delivery `state` that is not `merged` opens nothing by itself, and the
`stuck` packet quotes that state with its `detail` and, for a refusal, `needs_person`. One delivery record
opens a decision at once: the refusal with no commit above its base, and the empty merge of a branch
that holds commits. When the record of the run this checkpoint assesses carries `nothing_changed` —
or `nothing_to_merge`, the empty merge — `blocked.<story>` opens at that run with the words of its
marker: `<story> changed nothing: its criteria are met at <commit>, or its work was never
committed`, or `<story> has nothing to merge: <target> already holds its change, or its commits
undo each other`; its choices stand descope, direct, retry, and the head line offers no retry; a
second checkpoint while it stands open leaves the record, its opened stamp and its
packet as first written, and no second `decision.opened` is written. The delivery without a
merge, shown as delivered with nothing to merge wherever stories are counted, is named as owed: the
story review records a criterion accounted for against the diff, no verdict met against the code at the
commit. One
`closure_update` then
writes the position, the stage entries (only when new or at a new commit, so `at` dates the commit), the
verdict, `flaky` and the decision pointer, and for a delivered story `state: closed` and `closed`, after
which the story's evidence is dropped. The story checkpoint's push is the frame's push step and every row
placed after it: `commits.push` answers, `off`, `no_remote` and `team` are ok answers, a row after the
push sees the answer, and a row that raises is the checkpoint's error, never silence. `status` is
`failed` with `--outcome failed`, `done` when every
story of the run is delivered, `blocked` when an undelivered story's closure names an open decision, else
`partial`; `decisions` lists what this call opened; a configured [[config:notify]] channel sends one
notification for each decision this call opened; a failure is a `notify.failed` event, never silence.

## Who may call it

`clerk`; the main session for the `brief` variant.

## Writes

Closure records ([[record:closure]]), decisions and packets ([[record:decision]]), holdout
evaluations ([[record:holdout-evaluation]]), `cycle.json`'s close or opening, retiring superseded
research, the state push, the lock's release ([[record:lock]]).

## Output and failure cases

`status`, `progress`, the decisions opened and `next` ([[schema:checkpoint-result]]). `--outcome
failed` closes the run as failed; the next run retries.

## At a hub (built by the widening; plan widen/wave-4/hub-state.md 3.6)

`checkpoint multi` answers `status: partial` and `next`, closes no unit, opens no decision: the close is
the hub's due stage's, `done` only when the route's `multi` stage has closed the cycle. The `feature` close
holds while a repository of the cycle's `feature` closure `delta.cross_repo` list has no admitted
story — the hold names the member owing the story (row 11 of the plan's ordinary use).

## The frame's close (built by the widening; plan wave-2 survey-plan.md)

Every workflow but `story` closes through the frame: run, stages, assess, decide, closure, notify,
flush, push, release, answer; the six result keys print on every path, exit 2 is the usage
refusal's, as for the survey. The build's decisions:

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
  a decision) opens `blocked.<unit>` and the result is `blocked` — save the one-reading rule below:
  when that decision reads otherwise than `open` at the answer and `next` is a workflow, the result
  is the workflow's, not `blocked`. The `next` the checkpoint returns is the route's
  ([[table:routes]]), and the route answers an open `blocked.<frame>` of the open cycle with the
  person's line `the decisions: <ids>` and the ids in `args.decisions` (the rule is ORCH-1516's), so
  `blocked` stands beside a `next` that names no workflow while the decision reads open; `<frame>`
  is a frame whose unit is the frame's own name (not wave, story or spike).
- One answer, one reading (ORCH-1363, the remainder of part (2) of ORCH-660). When the route's `next`
  is a workflow and every decision the close opened reads otherwise than `open` at the answer — a
  decision can go stale, or be settled, between its opening and the route's read — the status is the
  workflow's: `done` by a close, else the status the base composes for a run with no decision opened
  (`failed` with `--outcome failed`, else `partial`), and `decisions` still lists what the close
  opened. Where one opened decision still reads `open`, or the close opened none, or the route's
  answer is no workflow, the base's answer stands byte for byte. That one path alone prints the
  command's own key `summary` — `the close opened <id>: it reads <reading>`, one sentence per opened
  decision. `summary` stands outside [[schema:checkpoint-result]] (the relay rule holds
  `required` equal to `properties`, so the schema takes no optional key): the relay under S_CLOSE
  need not carry it, and no workflow script reads it — each script's `end()` copies `status`,
  `progress`, `decisions` and `next` alone; a workflow result that shows the reading is a separate
  change to every script's `end()` (W packages). In the one healing case a hub-level ingest
  checkpoint answers `notes` beside `ok` true, naming the members baselined by the records the run
  took ([[topic:survey-at-a-hub]]); the key stands outside [[schema:checkpoint-result]] for the
  same relay reason, and a hub's first close holds none.
- An ended run answers from the closures and writes nothing: `done`, or `needs_human` while the
  closure's decision pointer stands open; a closure that is not closed answers `blocked` with the
  open `blocked.<unit>` or `spec-gap.<unit>` decision of the unit held in `decisions`, spelled as
  the live close spells what it opened, else `partial`; and the answer carries `ended`, the time
  the run ended, so a session that asks again is told the run is over and not sent to start the
  workflow once more.
- D10: the `plan` checkpoint sets an amendment request `done` once the cycle's own `spec` decision
  was approved after the request's `received`.
- D12: when a decision opens, the configured channel sends one notification, as [[config:notify]]
  states.
- The push (D19's successor) is `commits.push`: `off`, `no_remote` and `team` are ok answers; a
  failed write or flush, or a push answer that is not ok, ends `ok` false at exit 1 — the lock is
  released all the same.

## Feature flags (decision D31; built when the build widens)

Not on the thin slice path. The checkpoint keeps one deferred item for each live temporary flag, opens
the `merge` decision that a flag's removal waits for, and prints the flag lines of the `spec` packet and
the flag section of the `release` packet ([[topic:flag-lifecycle]], [[topic:flag-system-choice]]).

## Team use (decision D33; built when the build widens)

Not on the thin slice path. The checkpoint writes the red record's tracked copy, pushes each
story in flight's branch under the branch's own name (T-HANDOFF), removes the claims its run no
longer needs (T-RELEASE) and publishes through the sync. Its result gains `sync` (state, remote,
head, remote_head, pushed, error), `not_pushed` (stories the hand-off could not push, with
state and error) and `uncommitted` (story worktrees holding uncommitted changes, with their paths) — the
hand-off row after `closure` and the sync row after `push` set them; with team use off the rows
answer nothing: `sync` then `null`, lists empty (their standing in
[[schema:checkpoint-result]] — optional, every writer so — is ORCH-133's ruling, owed by
team-claims' round; the shipped schema lists them required until then). A sync not ending
`synced` still ends the run; the next sync publishes ([[table:work-claim-checks]],
[[command:sync]]).

## Shipped scripts only (decision D36; built when the build widens)

The section's words stand on [[rule:script-origin]], under its heading At the checkpoint.
