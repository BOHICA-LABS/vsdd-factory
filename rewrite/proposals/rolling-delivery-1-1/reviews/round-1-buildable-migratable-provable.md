# Review, round 1: buildable, migratable, provable

Reviewer's lens: is every numbered point of `DESIGN.md` specified in a page's own words and carried
by a unit; does the order build; is the first slice a slice; does a 1.0 project move to 1.1 with no
rewrite; do the proofs prove rolling; is the estimate honest about the proofs' hours; are the hub,
team use and the other cycles specified and planned. Everything here is about release 1.1. Nothing
proposes a change to 1.0 before it ships; where 1.0's code or pages would change, the change is 1.1's.

## What I read, what I ran, what I did not

**Read whole.** `user-row-114.the-row-alone.txt`, `user-row-114.the-relayed-answer.txt`, `DESIGN.md`,
`OPEN-DECISIONS.md`, `SPEC-DELTA.md`, `BUILD-PLAN.md`, `SPEC-QUESTIONS.md`.

**Read in part, in the tree at `46bf94526d05`** (`R/` the repository, `V/` the Python package,
`P/` the plugin, short forms of the design):
`P/skills/drive/SKILL.md` (whole); `V/state/route.py` (`next_step`, `_live_lock_answer`,
`_could_run`); `V/state/surveys/routes.py::second_cycle`; `V/state/surveys/units.py`
(`cycle_units`, `_wave_unit`, `_open_unit`); `V/state/surveys/row_team_delivery.py` (whole module
head, `_subjects`, `survey_branch`, `checkpoint_held`); `V/state/surveys/row_team_claims.py::_wants`;
`V/delivery/branch.py` (`asked`, `bring_in`); `V/delivery/local.py` (`merge_story`, `merge_in`);
`V/delivery/deliver.py` (module head, `_events_and_flush`); `V/state/admission.py::admissible`;
`V/state/locks.py` (`run_begin` lines 290 to 325); `V/state/handcommits.py` (lines 410 to 636);
`V/state/status_report.py` (module docstring); `V/rules/session_briefing.py` (head,
`RULE_CEILING`); `V/state/surveys/plan.py` (`plan_scope`, `plan_ready`); `V/state/surveys/row_leftovers.py`
(head, `_contested`); `V/state/surveys/row_stages.py` (the `waived` lines); `V/gates/schedule.py::move_stories`;
`V/policy/walls.toml` `[callers]`; `P/workflows/story.js` (lines 4855 to 4875); `R/next/tools/check.py`
(`COMPLETE`, `DESIGN_SCHEMAS`); `R/next/tests/lint/shipped_lint.py::command_names*`;
`R/next/tests/e2e/kills.py` (head) and `smoke/` (file list, two probes);
`S/platform.md` and `S/topics/platform-proven-5.md` (item 56), `-8.md` (item 102);
`S/packaging/e2e-story-tier.md`, `S/packaging/cutover-steps.md`, `S/tables/event-types.toml`.
`git log` of 2026-12-06 and 2026-12-07 (subjects only).

**Not read.** The six maps (an aid; where they and the code differ the code wins). The judges, the
proof driver beyond the heads named, the tests, the bodies of `sync.py`, `claims_sync.py`,
`handoff.py`, `pr.py`, `host.py`, `multi.py`, `gate_wave.py`, `gate_plan.py`, `rewrite/STATE.md`.

**Ran.** Reads, `grep`, `sed`, `git log`, `git rev-parse`, `git status`. No test, no check, no
product command, no session. "I infer" marks what I concluded and did not see run.

## The coverage table, sampled

`SPEC-DELTA.md` 11.1 has 75 rows. I checked 31 of them against both documents: the part of the delta
the row names, and the unit of `BUILD-PLAN.md` that builds it.

| Design | Delta part | Unit | Result |
|---|---|---|---|
| 2.2 | 3.2, R-BASE | `rd-admit` W4 | specified and planned |
| 2.3 | 3.2, 4.16 | `rd-sched` | specified and planned |
| 2.4 | 3.2, 3.8, 7.2 | `rd-frontier` W1 | specified; its first-row rule voids the admission's check (finding 4) |
| 2.5 | 3.2, 5.3 | `rd-frontier` W3, `rd-admit` W5 | specified and planned |
| 2.7 | 4.14, 5.3 (story-admission) | `rd-locks`, `rd-admit` | specified; step 5 (finding 4) |
| 2.8 | 3.2, 3.4, 3.6, 3.10 | `rd-frontier` W4, `rd-batch`, `rd-story-end` | specified; the batch rule lacks the module clause (finding 5) |
| 2.9 | 4.14, 5.1 (records/run) | `rd-locks` | specified and planned |
| 2.10 | 3.1, 4.3, 4.17, 8.2 | `rd-route`, `rd-drive` | specified; the loop cannot do what 2.2 claims (findings 1, 2) |
| 3.1 | 3.3, 4.2, 5.1 | `rd-increments`, `rd-measure` | specified and planned |
| 3.2 | 3.3, 3.9, 5.3 | `rd-tree` | specified and planned |
| 3.5 | 3.3, 3.2 | `rd-frontier`, `rd-admit` | specified and planned |
| 3.7 | 3.3, 4.2, 4.6 | `rd-measure`, `rd-tree` | specified and planned |
| 3.8 | 3.9, 5.3, 5.5 | `rd-gate` | specified and planned (OD-10 open) |
| 4.3 | 4.2, 5.3 | `rd-batch`, `rd-measure` | `row_leftovers._contested` has no page text; `cycle_units` (finding 10) |
| 4.6 | 4.14, 5.3 | `rd-locks` | specified; a file two level-1 units change (finding 8) |
| 4.7 | 4.10, 4.11, 6.5 | `rd-team`, `rd-story-end` | specified; T-BRANCH's rows in neither (finding 10) |
| 4.11 | 5.2, 7.7, 8.1, 8.2 | `rd-status` | specified; needs git where 1.0 forbids it (finding 9) |
| 4.14 | 6.1, 6.2 | `rd-increments` | specified; the three documents disagree (finding 11) |
| 6.3 | 4.11, 6.5 | `rd-team-measure` | T-CUT's recognition unspecified (finding 9) |
| 6.7 | 4.8, 5.1, 5.4 | `rd-hub` | specified and planned |
| 7.1 | 5.7 | `rd-admit` W6 only | the route text contradicts the design; no route world (finding 14) |
| 7.3 | 5.3 (feature.md) | `rd-admit` W1 | specified and planned |
| 7.5 | 5.4, 4.5, 4.3 | `rd-route` W6 | specified and planned |
| 7.6 | 5.7, 3.9 | `rd-gate` | specified and planned |
| 8.1 | 5.7, 3.4 | `rd-batch` W5, `rd-drive`, the rolling proof | specified; its third case is shown by no play (finding 13) |
| 8.4 | 4.14, 5.3, 6.3 | `rd-locks` W5, W6 | specified and planned |
| 9.1 | 3.1, 5.1, 7 | `rd-migrate` | an open wave run at the upgrade is not walked (finding 6) |
| 9.2 | 3.2, R-LEGACY | `rd-sched`, `rd-frontier` W6, `rd-migrate` W2 | specified; the re-plan that makes it roll is not (finding 7) |
| 11.2 | 9.5 | `rd-proof-rolling` | specified; cannot show what it claims (finding 3) |
| 11.6 | 9.6 | `rd-probes` | specified; one fallback incomplete (finding 16) |
| App. B | 10.2 | Appendix B | specified and planned |

The pointers of the table are right in every row I sampled. The gaps are of substance, below.

## Findings

Three blockers, eleven majors, three minors.

### buildable-migratable-provable-1-1 (blocker): the lead's loop never reacts to a landing

**Where.** `DESIGN.md` 2.2 (lines 146 to 148: "a dependent can become ready while the batch that
delivered its dependency is still running. That is where the gain comes from"), 2.10 (the skill:
"`wait` → wait until a run this session launched ends, then ask again"); `SPEC-DELTA.md` 4.17
(`skills/drive.md`), 3.4 (`workflows/deliver.md`); `BUILD-PLAN.md` `rd-drive`; today's
`P/skills/drive/SKILL.md` step 3 ("At the run's end take `next` and `progress` from its result").

**Problem.** The skill asks `vsdd status` only right after a launch and when a run of its own ends;
nothing in a batch, in `vsdd story checkpoint` or in the skill wakes the lead when a story lands. A
dependent whose dependency merges mid-batch is therefore taken only when some run ends, normally the
batch that delivered the dependency, which ends with its slowest story: the owner's "16 waves each
waiting on its slowest task" comes back at batch granularity, one slowest-story wait per link of the
chain. The rolling proof's `started_at_the_merge` ("each chain story's first step precedes the end of
the batch run that delivered its predecessor") can only pass by accident, when an unrelated run (an
`increment`) happens to end mid-batch.

**Change (1.1).** Make the batch the place where readiness is recomputed: after each child's
`story-close` clerk, `deliver.js` runs one more clerk, `vsdd survey deliver --run <run> --more`, which
takes into the same run, by the same take, claim and admission, the stories now ready within the
run's width, `limits.stories_in_flight` and agent budget, and the script starts them as children; the
run ends when it holds nothing and the tool gives it nothing more. The lead then launches a new batch
only for capacity a run could not take. Specify the clerk's answer and its words, add it to R-BATCH,
and make `started_at_the_merge` require that the dependent's first step precedes the end of the batch
that delivered its predecessor while that batch still held another story.

### buildable-migratable-provable-1-2 (blocker): the skill's launch and `wait` rules turn the driver off, spin, or end live batches

**Where.** `DESIGN.md` 2.10 and route row 4 ("fewer than `limits.batch_runs` batches are live");
`SPEC-DELTA.md` 4.3 (the `deliver` row), 4.17, `SPEC-QUESTIONS.md` SQ-15 ("an empty batch ends `done`
with `progress: false` ... two such in a row stop the driver by its own rule") and SQ-29;
`P/skills/drive/SKILL.md` step 4; `S/topics/platform-proven-5.md` item 56 (two launches 3.8 s apart
ran interleaved, so a launch returns before its first step runs).

**Problem.** Three failures follow from the rules as written. (a) A launched run holds nothing until
its survey clerk has begun it, so the status asked "without waiting" right after a launch still shows
the same stories ready and no live batch, and `next` names `deliver` again, up to `batch_runs` (8)
times; the first survey takes every ready story, the others end empty or refused with no progress, and
by SQ-15 and step 4 the second of them runs `vsdd driver off` at the first batch of every build. (b) A
second `drive` session in the same clone (the owner's "several tabs") that holds no run gets `wait`,
has no run of its own to wait for, releases nothing and asks again: it spins; SQ-29 covers only other
clones. (c) "If `next` is `wait` and no run this session launched is still running, the skill runs
`vsdd lock release --run`" rests on the conversation's memory of its launches; after a compaction
(8.9) that memory is gone and the line ends live batches of its own session (`lock release --run`
ends a run of the caller's own session, `commands/lock-release.md` as the delta writes it).

**Change (1.1).** Count a launch before its survey: `vsdd driver launched <workflow>` (or the launch
record the hooks already write, `workflow.launched`) marks a pending batch that the route counts as
live until its survey begins or a stated timeout passes, and the route names `deliver` only for
stories beyond what live and pending batches can take. Give the no-progress rule a rolling meaning
(a run that ended because another took its stories is no failure; SQ-28's question answered in the
page). Give `wait` with no run of this session a terminating row (the person's line naming the
holders, as SQ-29, or a bounded wait with a stated interval if a probe shows the main session can
wait on a timer). Release only runs the status marks `suspect` (their `own` stamp stale), never on
memory. Add a probe: the time from a Workflow launch to its first step's record.

### buildable-migratable-provable-1-3 (blocker): the rolling proof as scripted cannot show the race, the kill or the red hold

**Where.** `DESIGN.md` 2.3 (every story has every readiness chore as predecessor), 2.8 (a batch is
the longest prefix that fits 16 agents), 11.2; `SPEC-DELTA.md` 9.5; `BUILD-PLAN.md`
`rd-proof-rolling` (the `beside` row "when the first batch's survey is recorded"; the `kill` row
"after the first landing"); `V/delivery/local.py::merge_story` (`--no-ff`) and `merge_in` (the
conflict path, D10).

**Problem.** By the design's own chores rule the first batch is the scaffold chore alone and the first
landing is its merge. So the second session arrives when nothing else is ready: its survey is unmet
(`story_takeable`), its answer names no held story, and `race_one_holder` is not measurable. The kill
fires when no story is in flight, so `kill_and_resume`'s second clause has nothing to read. After the
scaffold the next batch takes all nine ready stories at once (width 16), the independent story among
them, before the planted pair has landed: `red_and_fix`'s "the independent story's recorded base is the
covered head of that moment" is decided before any red, and "the dependent was not admitted while red"
passes vacuously if the dependent was admitted before the measure turned red. The design's example of
the planted break ("each adds a row to a table one suite test counts") makes both stories edit one
place, which conflicts textually; the second then meets the delivery's conflict path, its own green
gate fails after the merge-in, and the break never reaches the increment.

**Change (1.1).** Fix the script to the fixture: trigger the second session on the first survey that
takes more than one story, and the kill on a landing while another story of the same batch is past its
`tests` step; make the independent story ready only during the red (it depends on a story that lands
inside the last converged head after the pair is cut), or give the batch a small `limits.batch_agents`
in the fixture; require that each hold was exercised, not only that nothing bad happened (a recorded
`held_integration` with reason `red` for the dependent in a survey's `config.frame.waiting`, a survey
answer that lists the raced story as held); and specify the planted pair as two files a single test
counts (a directory registry), not one table both stories edit.

### buildable-migratable-provable-1-4 (major): the frontier's first-row rule voids the admission's readiness check

**Where.** `DESIGN.md` 2.4 ("The first row that fits is the answer"; row 3 `in_flight`: "a live lock
entry of this clone holds the story's scope"), 2.7 steps 3 and 5; `SPEC-DELTA.md` 3.2 (the states),
5.3 (`topics/story-admission.md` step 5), 4.2 (`story_admitted` reads the state), R-READY, R-LAUNCH;
`BUILD-PLAN.md` `rd-locks` ("the story's scope taken after begin"), `rd-admit`.

**Problem.** Step 3 requires the admitting run to hold the story's lock entry, so at step 5
`frontier.state_of` answers `in_flight` (row 3) for that very story, and rows 4 to 10 (`blocked`,
`stalled`, `waiting`, `held_integration`) are never reached: read literally, the check that the design
calls "stronger than 1.0" refuses nothing. The same shadow makes the standalone story's precondition
`story_admitted` unmet on a clerk's retry from the same launch (the run already holds the scope), which
R-LAUNCH promises gives the run back.

**Change (1.1).** Specify `state_of(root, cycle, story, as_run="")`: with `as_run` given, an entry of
that run does not make the story `in_flight`. Step 5, `story_admitted` and the fix-story admission call
it with their run. Add a break row: the admission's state read without `as_run`.

### buildable-migratable-provable-1-5 (major): "never two writers of one module in flight" is neither atomic nor applied inside a batch

**Where.** `DESIGN.md` 2.4 row 10, 2.8 (the batch), 4.6 (`take_stories(project, run, wanted, room)`,
`wanted` is `[(scope, width)]`), section 5's last paragraph; `SPEC-DELTA.md` 3.2 "The batch", R-MODULE
(`runs`: "When a batch is chosen"); `BUILD-PLAN.md` `rd-frontier` W4, `rd-modules`.

**Problem.** Row 10 holds a story only against a story already in flight, and `frontier.batch` takes
"the longest prefix" of ready stories: two stories that name one module and are ready together go into
the same batch. And the module test is made when the batch is chosen, outside `lock.flock`, while the
take that is atomic carries no modules: two surveys in one clone can each choose one of the pair and
both take succeeds. This is the rule the design offers as the replacement of 1.0's wave partition,
which kept such pairs apart without exception; the rolling proof's fixture is exactly this pair.

**Change (1.1).** Make the module clause part of the take: `take_stories` receives each story's
modules, holds the modules of every live story entry (stored on the entry), and skips a story whose
module a live entry, or a story taken earlier in the same call, names; `frontier.batch` applies the
same rule to the prefix it builds. Test the race (two processes, two same-module stories) and the
same-batch case.

### buildable-migratable-provable-1-6 (major): an open wave run at the upgrade is not walked

**Where.** `DESIGN.md` 9.1 (an open wave closure "not continued and not written ... the cap of rounds
starts again"; "Upgrade between runs: when no run is live"), 4.12 (the retired commands answer exit 2);
`SPEC-DELTA.md` 3.1 "A project that 1.0 drove"; `BUILD-PLAN.md` `rd-migrate` (its fixture);
`V/state/surveys/row_stages.py` (`waived` from `verdicts.waivers(ctx.root, ctx.subject)`, keyed by
the wave's subject).

**Problem.** Nothing enforces or words "when no run is live": a wave run in flight at the upgrade
calls `vsdd gate wave` and, at its end, `vsdd checkpoint wave`, both exit 2 in 1.1, so it cannot reach
the one way out, its children are not settled and its entry stands until the session ends or goes
stale. An open wave at its cap leaves `finding.W-NN` open with nothing in 1.1 that reads it, and a
waiver or `direct` the person already gave is keyed by `W-NN`, so the first increment raises the same
findings again with a fresh cap and asks the person a second time. `rd-migrate`'s fixture holds an open
wave with a round but no open decision, no waiver and no live run, so none of this is tested.

**Change (1.1).** Specify three things: a refusal, with words and exit 1, of every rolling survey while
an entry of a 1.0 run (no `mode`, workflow `wave`) is live; `vsdd checkpoint wave --run <id>` kept
working for a run record of workflow `wave` (settle, flush, release) so a 1.0 run ends through its
checkpoint; and the first increment of a continued cycle whose base is the open wave's base inherits
that wave's `rounds_used`, waivers and `direct`, with `finding.W-NN` answered or carried as
`finding.I-001` by a rule the tool states. Add the three cases to `rd-migrate`.

### buildable-migratable-provable-1-7 (major): the step that makes a 1.0 cycle roll is not specified

**Where.** `DESIGN.md` 9.2 ("the person runs `/vsdd-factory:plan` once more ... scheduled"), Appendix
B ("that a plan run may be typed on a closed plan"); `BUILD-PLAN.md` D-6 ("The plan run that makes a
legacy cycle roll adds the names"), `rd-migrate` W5; `SPEC-DELTA.md` 5.3 (`P-MODULES:none`), 5.8
(`review-stories.md`: blocking "a story that writes a module it does not name");
`V/state/surveys/plan.py::plan_scope` (a closed plan is `delta`).

**Problem.** A plan run on a closed plan in mid-cycle runs the plan workflow in `delta` scope
(decomposition, review, schedule); what it does to delivered and in-flight stories' files is not said.
Once the plan carries `schedule` it is no longer a legacy plan, so `P-MODULES:none` applies to every
`feature`, `port` or `facade` member, delivered ones included, and the review blocks every story that
does not name its modules: the "one plan run" is a rewrite of every story file, and the edits move the
order digest under stories in flight. `rd-migrate` W5 exercises `vsdd plan schedule`, not the plan
workflow, so the path a person is told to take is shown by no test and no play.

**Change (1.1).** Specify the re-plan: which stages run on a closed plan in a cycle with deliveries,
that `P-MODULES` and the modules review apply only to members not yet delivered, and whether stories in
flight are frozen until it ends; give the plan run's refusals on such a plan; add a `rd-migrate` case
that drives the plan workflow's commands (survey, schedule, checkpoint) on the 1.0 fixture, and name
the case on the proof pages as not shown by a real play.

### buildable-migratable-provable-1-8 (major): the order is not buildable as levelled

**Where.** `BUILD-PLAN.md` 1.4 ("A file two units change is changed in landing order; the second is cut
After the first"), 3.2, 3.3, 3.4, 7, 8; `rd-locks` (its hunks in `handcommits.py`, lines 263 to 267);
`SPEC-DELTA.md` 7.2, 7.3.

**Problem.** Section 3.3's own file order adds edges the graph of 3.2, the levels of 3.1 and the chain
of 3.4 leave out: `rd-increments` after `rd-sched` (`closure-record.schema.json`), `rd-team` after
`rd-stalled` (`frontier.py`, `surveys/deliver.py`), `rd-hub` after `rd-team-measure`
(`gate_increment.py`). `handcommits.py` is also changed by `rd-locks` (lines 418 and 629) beside
`rd-increments` at the same level, and 3.3 does not list it. With these edges the longest chain is
twelve units (`rd-book`, `rd-sched`, `rd-increments`, `rd-frontier`, `rd-admit`, `rd-batch`,
`rd-stalled`, `rd-team`, `rd-team-measure`, `rd-hub`, `rd-retire`, `rd-migrate`), not ten, and the
first slice's chain is seven, not six; by the plan's own size figures that adds about one and a half
to two days to the chain. Two files the delta names have no owning unit:
`schemas/story-checkpoint-result.schema.json`, and the delta's `schemas/frontier.schema.json`, which
`rd-frontier` names `frontier-data.schema.json`.

**Change (1.1).** Put every edge of 3.3 into 3.2, recompute the levels, the chains and the estimate;
add `handcommits.py` with its order to 3.3; give `rd-story-end` the result schema and settle the
frontier schema's one name in both documents.

### buildable-migratable-provable-1-9 (major): the status, the briefing and the route would need git and the host, which 1.0 keeps out of them

**Where.** `V/state/status_report.py` docstring ("tens of small file reads, no subprocess ... What
needs git is a check of the command, not a part of this module (D4)"); `V/rules/session_briefing.py`
(`RULE_CEILING = 2_000`); `DESIGN.md` 2.4 last rule (the status report calls `frontier.standing`), 3.1
(`increments.due`, "one function for the route and the survey's precondition"), R17; `SPEC-DELTA.md`
6.5 T-CUT (`form`: "A row of the increment survey's precondition `increment_due`"; `reads`: "the
host's merged pull requests of story branches"); `BUILD-PLAN.md` `rd-status`, `rd-team-measure`.

**Problem.** The frontier's `held_integration`, the bound and `landed` are answers of git ancestry (`G`,
the span, "a predecessor's merge lies after `G`"), so `cycle.frontier` and the briefing's "Build:" line
put git calls into the module 1.0 keeps free of them, under a 2,000 ms hook ceiling; no unit card names
it and R17's "one `git rev-list`" is not what the rows ask. T-CUT placed inside `increments.due`, which
the route reads, puts a host lookup into every `vsdd status` on a team, and how the merge is recognised
is left "to be fixed" in all three documents.

**Change (1.1).** Specify which parts of the frontier the status reads from records alone (the rounds'
`stories`, the closures' `merged_sha`, or a frontier snapshot the last survey stored) and that git is
asked only by surveys, admissions and `vsdd frontier`, with a measured budget for the briefing; take
T-CUT out of `due` into the `increment` survey after its opening sync, and specify its recognition from
local data (the fetched target's commits that no delivery record holds and whose merge names a story
branch, read through `pr.py` once it is read), with the host consulted only by the survey.

### buildable-migratable-provable-1-10 (major): team rows the design never read, and a frame rule the delta does not state

**Where.** `V/state/surveys/row_team_delivery.py` (`_subjects`: `cycle_units(ctx.root, ctx.cycle,
ctx.frame.workflow, ...)`; `survey_branch` fetches and calls `delivery/branch.py::bring_in`, which can
`update-ref` a story branch; `checkpoint_held`, T-WAVE's held row); `V/state/surveys/units.py::cycle_units`
(every frame but `wave`: "the story closures with `admitted_by`, no `delivery.merged_sha` and no
descope"); `DESIGN.md` 4.3 ("The other frames' branch is unchanged"), 4.7; `BUILD-PLAN.md` `rd-team`;
`DESIGN.md` 4.3 `row_leftovers._contested` and `SPEC-DELTA.md` (no text for it).

**Problem.** Under rolling, `cycle_units` for an `increment` run falls into the other frames' branch
and answers every admitted, undelivered story of the cycle, including stories other live batches of the
same clone are building; with team use on, T-BRANCH's survey row then fetches those stories' branches
and runs the bring-in table on them (I infer it is a no-op while local and remote heads agree, and did
not read `_bring_in`). Neither T-BRANCH nor `row_team_delivery.py` appears in the design, the delta or
any unit. Separately, design 4.3's change to `_contested` (stand down only for a path another live run's
unit holds) has no page text, though `commands/survey.md` states the leftovers rule.

**Change (1.1).** Give `cycle_units` an `increment` branch (the increment's own fix stories) and say in
4.3 that no frame of 1.1 uses the other branch for a rolling run; add `row_team_delivery.py` to
`rd-team` with T-BRANCH's rows restated for rolling (only the run's own units) and `checkpoint_held`
folded into T-ROLL; add the `_contested` sentence to the delta's `commands/survey.md`.

### buildable-migratable-provable-1-11 (major): three documents, three answers for what every exclusive frame starts at once

**Where.** `DESIGN.md` 4.14 (`limits.stories_per_wave_run` "no longer sizes a batch"); `SPEC-DELTA.md`
6.1 and SQ-7 (`stories_per_run` for every other frame is `limits.batch_agents`, 16);
`BUILD-PLAN.md` D-11 (keeps 24 for those frames; `V/config.py::prelude_limits`).

**Problem.** The design removes the only key that sizes a `verify`, `feature`, `maintain`, `multi` or
`increment` fix round without naming its replacement; the delta writes 16 into `tables/limits.toml`; the
plan builds 24 so that its book rows stand. A unit built from the plan contradicts the page laid in by
the delta on the same day, and a `verify` run starts a different number of fix stories depending on
which document is read.

**Change (1.1).** Rule it once in the design (my reading: keep 24 under the old key for the exclusive
frames, say so in 4.14, and correct the delta's 6.1 and SQ-7), so the delta, the plan and the book agree.

### buildable-migratable-provable-1-12 (major): the registry's packages contradict the plan's units

**Where.** `SPEC-DELTA.md` 10.2 (`RD1` "`P-WAVES` on the witness"; `RD4` "the retired commands'
answers"; `RD5` "the `wave` stub"; `RD8` "the migration test") and 10.1 (`[workflow.wave]` package
`RD5`); `BUILD-PLAN.md` section 6 table ("in no package of the eight: `rd-book`, the three
`rd-carry-*`, `rd-retire`, `rd-migrate`, `rd-probes`, `rd-close`").

**Problem.** The package pages generated from the delta's registry would claim deliveries that the plan
gives to units outside those packages (`P-WAVES`, the stub and the retired answers are `rd-retire`'s; the
migration test is `rd-migrate`'s), and nine units have no package, though "the registry asks a package of
every built thing". Either the generated "Delivers" lines are false or the specification's lint fails.

**Change (1.1).** Add a package for the switch and the retirement (`rd-route`'s switch, `rd-retire`, the
carries, `rd-migrate`, or two packages), move the four deliveries named above into it, and state in the
plan which package each unit closes.

### buildable-migratable-provable-1-13 (major): the estimate is not honest about the proofs' hours

**Where.** `BUILD-PLAN.md` 4 (the plays; "The story tier and the smoke tier are played as they stand"),
8 (the plays: "3 to 5" days, "four proofs, seven real legs, and their replays"); `S/packaging/cutover-steps.md`
(a release "waits on `verify`, the six story legs and the ten `origin` jobs"); `git log` of 2026-12-07:
`b2ef162d6` (20:49, the five first real legs of 1.0 started), `f52d55fa4` (21:26, the first leg ended at
a person's step), `864e1ca41` (22:12, the hub leg's blocker ORCH-1442), `192f97fbf` (22:28, the bare leg
ended at a spec-gap decision), `46bf94526` (22:50, a third blocker, ORCH-1455); `DESIGN.md` 8.1 (the
third case).

**Problem.** The plays' row gives days with no hours per leg, no expected replays and no measured
basis: when the plan was written 1.0's first real legs had run about two hours, each had ended at a
blocker or a person's step, and none had passed. The story tier's six legs, the smoke tier and the
release's own story legs and origin jobs are not counted. All plays sit at level 10, so the long pole
starts last, and the riskiest new failure path, a batch that dies inside a live session (`own`,
`suspect`, the skill's `--run`), is shown by no real play: the rolling proof kills the whole session.

**Change (1.1).** Re-base the plays on 1.0's legs once they pass (hours per attempt, attempts per leg),
list every real leg 1.1's release waits on with its hours, add a real rolling leg on the first slice
(section 7 already names "one real play typed by hand") as a scheduled play, and add a rolling-proof
row that stops one batch's workflow while its session lives on and judges the release by `suspect` and
`--run`.

### buildable-migratable-provable-1-14 (major): a hotfix beside a rolling build is specified two ways and planned in neither

**Where.** `DESIGN.md` 7.1 ("runs beside the product's rolling runs as it runs beside a wave in 1.0");
`SPEC-DELTA.md` 3.1 table ("A hotfix run beside all of them"), 4.3 routes header ("While a rolling run
is live, a row that names an exclusive workflow (`plan`, `spec`, `feature`, ...) answers `wait`");
`V/state/surveys/routes.py::second_cycle` (with a hotfix open the rows run for the hotfix first);
`BUILD-PLAN.md` `rd-route` (W1 to W12: no hotfix world), `rd-admit` W6.

**Problem.** The hotfix's run is a `feature` run, so by the delta's route rule it answers `wait` while
any product batch is live, and because the walk serves the hotfix cycle first, the product's `deliver`
rows are not reached either: the hotfix waits for every live batch to drain, which is not "beside". No
unit tests a hotfix cycle opened during a rolling build, its release, or the merge-back that lands on
the integration branch inside an open increment's span.

**Change (1.1).** Scope the route's rule to rolling runs live on the exclusive row's own branch scope,
so the hotfix's `feature`, `verify` and `release` are named beside product batches; add the case to
`rd-route` and to the delta's `topics/hotfix-cycle.md`, with the merge-back named as a hand commit of the
open increment.

### buildable-migratable-provable-1-15 (minor): answers left without their words

**Where.** `SPEC-DELTA.md` 8.3 row 43 and 5.3 (`P-GRAPH:descoped`, `P-MODULES:unknown`,
`P-MODULES:none`: codes only); 3.4 and 3.5 (`survey deliver --repo` and `survey increment --repo` in a
single project: no answer, where `gate increment` and `frontier` give exit 2 and words); `BUILD-PLAN.md`
`rd-batch` W9 ("exit 2, loud" at a hub, no words); `commands/checkpoint.md` as the delta writes it (a
`deliver` checkpoint given an `increment` run, or the reverse: no case).

**Problem.** Each is a refusal a person or a clerk meets; the delta's own rule is word for word with the
exit status.

**Change (1.1).** Word each in 8.3, as 1.0's nearest texts are worded.

### buildable-migratable-provable-1-16 (minor): probe 5's fallback covers `own` and not the launch tie

**Where.** `DESIGN.md` 2.9 ("I infer that it is set for every survey a shipped script makes"), 11.6
probe 5; `SPEC-DELTA.md` R-LAUNCH (`unmeasured`: "A caller whose marker carries no launch: it opens a
new run each time").

**Problem.** If the survey's caller marker carries no launch, every clerk retry after a lost answer opens
a second run that takes more stories, and the first run's entries are kept fresh by the session clause,
so its stories stay held until the session ends. The probe's fallback speaks of `own` alone.

**Change (1.1).** Add to probe 5 the survey's marker, with its fallback (the survey's request carries the
launch id the script reads from `RUN`, or a retry token the script passes).

### buildable-migratable-provable-1-17 (minor): every path is pre-cutover, and the move is certain

**Where.** `BUILD-PLAN.md` 8, item 7 ("if they fall inside the build"), D-8; `S/packaging/cutover-steps.md`
(X3 moves `next/` to the root before X5 releases 1.0.0).

**Problem.** The build starts after 1.0 is published, so X3 has already happened: every `N/`, `R/next/`
and `R/next/tests` path in the three documents and in each future `paths.txt` is wrong on the first day.

**Change (1.1).** Say it as a fact, and rewrite the paths once in `rd-spec` (or in the unit plans) for the
root layout.

## The lens, answered

- **Buildable.** Not yet: the loop (1, 2), the admission's check (4), the module rule (5) and the order
  (8) need the changes above before units are cut. No unit needs what a later one makes once 3.3's edges
  are in the graph.
- **Migratable.** A 1.0 plan closure and its story closures are read without a rewrite, as the design
  says. An open wave at the upgrade (6) and the re-plan that makes a cycle roll (7) are not walked.
- **Provable.** The rolling proof names the right three behaviours and cannot show them as scripted (3);
  1.0's three proofs are named for replay with their reason; the tiers and the release's own legs are
  not counted (13).
- **Hub.** Specified (`DESIGN.md` 6.7, the delta's `workflows/multi.md`) and planned (`rd-hub`); no
  finding of mine. **Team.** Specified and planned but for T-BRANCH (10) and T-CUT's mechanism (9).
  **Maintain, feature, fast routes, flags, spikes.** Specified and planned; no finding. **Hotfix.** 14.

Nothing of a severity is missing: there are findings at all three.
