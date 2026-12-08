# Rolling story delivery: the design of release 1.1

Status: a design for the first release after 1.0. It changes nothing in 1.0. Every change named here
is a change of 1.1, built after 1.0 is published. The decisions that are the owner's are in
`OPEN-DECISIONS.md` beside this file; this design is written under the recommendation given there
for each, and says where another ruling would change it.

Revision 1 (2026-12-07): this text answers the three reviews of round 1 under `reviews/`.
`REVIEW-RESPONSES.md` beside this file says, finding by finding, what changed and where. The text as
it stood before is under `before-revision-1/`.

Revision 2 (2026-12-08): this text answers the confirmation of revision 1
(`reviews/confirm-1.md`: one blocker, four majors and five minors still open).
`REVIEW-RESPONSES.md`, under "Round 2", has each. Four rules changed and are marked "(revision 2)"
where they stand: a story **at the merge** is counted by the bound and held by nothing of the
measure, and a measure records the merges it found without their record (2.4, 2.5, 2.7, 3.1, 3.7);
a story the asker's run holds is never refused by the bound (2.4); `increments.due` takes the
asker (3.1); a launch whose survey took nothing is an empty launch (2.10). The text as it stood
before is under `before-revision-2/`.

Revision 3 (2026-12-08): this text answers the confirmation of revision 2
(`reviews/confirm-2.md`: two majors of agreement between the documents, and six minors).
`REVIEW-RESPONSES.md`, under "Revision 3", has each. No rule changes its shape. Brought level
with the rest of this text: the two tables that still stated the unmeasured count without the
stories at the merge (4.14, 10.1), and one clause of Appendix B that still called the host test
unread. Three rules that were missing are written once here and marked "(revision 3)": the two
tests for a merge without its record skip a descoped story (3.1, 3.3); the survey's `pending`
for such a merge has the gate's time bound, kept by the tool (3.1, 4.3, 4.10, 4.12); the rolling
proof's `E1` has a priority 1.0 allows and stands last in the order (11.2). The two majors were
one sentence of the delta and one of the build plan, brought level with this text. The text as
it stood before is under `before-revision-3/`.

## 0. Reading notes

**Short forms.** `R/` is the repository of the 1.0 rewrite. `P/` is `R/next/plugins/vsdd-factory/`.
`V/` is `P/py/vsdd/` (the Python package). `S/` is `R/rewrite/spec/` (1.0's specification).

**The tree read.** `R` at head `d2e67039256a`, branch `rewrite/v1`. `R/next` and `R/rewrite/spec` are
byte for byte what the six maps read at `d66579128a91` (a `git diff --stat` between the two heads is
empty for both folders, and neither has an uncommitted change). Line numbers are of that state and
may shift.

**What I read whole.** Both files of the owner's words as relayed. The six maps under `maps/`.
In the code: `V/state/admission.py`, `V/state/locks.py`, `V/state/runs.py`,
`V/state/preconditions.py`, `V/state/surveys/units.py`, `V/state/surveys/wave.py`,
`V/gates/schedule.py`, `V/hooks/liveness.py`, `V/state/callers.py`, `V/state/cmd_lock.py`,
`P/skills/drive/SKILL.md`.

**What I read in part** (the lines named): `V/gates/gate_wave.py` (1 to 1040, 1085 to 1205, 1290 to
1420, 1510 to 1770, 2127 to 2128); `V/state/verdicts.py` (26 to 200, 483 to 812, 1148 to 1560);
`V/state/route.py` (1 to 360); `R/next/workflow-lib/prelude.js` (4196 to 4595: every hand-written
line); `V/state/checkpoint.py` (1 to 175); `V/state/surveys/row_units.py` (1 to 135);
`V/state/surveys/steps.py` (86 to 130, 180 to 260, 655 to 760); `V/state/surveys/__init__.py` (36 to
93); `V/state/handcommits.py` (845 to 940, 1270 to 1345); `V/state/worktrees.py` (the outline, 630 to
703); `V/project.py` (254 to 314); `V/hub.py` (50 to 60, 218 to 240); `V/config.py` (186 to 215, 860 to 915); `V/state/claims.py` (170
to 235, 824 to 884, 1245 to 1290); `V/state/claims_sync.py` (97 to 180); `V/state/sync.py` (959 to
973); `V/delivery/deliver.py` (536 to 575, 800 to 840); `V/delivery/team.py` (1 to 60);
`V/gates/gate_release.py` (825 to 870); `V/rules/script_origin.py` (136 to 170);
`V/policy/artifacts.toml` (80 to 135); `V/gates/checks/mutation.py` (60 to 110); `P/workflows/wave.js`
(4795 to 4840); the lines of `feature.js`, `verify.js`, `maintain.js`, `multi.js` and `story.js` that
choose which units start; the head of four schemas; `S/records/workflow-launch.md` (first 60 lines);
items 56 and 102 of the platform probes.

**What I did not read**, and take from the maps where I use it: `V/gates/gate_plan.py`,
`planlib.py`, `fixstories.py`, `jobs.py`, `treejob.py`, `gatelib.py`, `env.py`, `hubgate.py`,
`hubdue.py`; `V/delivery/newfix.py`, `pr.py`, `host.py`, `local.py`; `V/state/story_unit.py`,
`unit_outcome.py`, `status_report.py`, `catalogue.py`, `hub.py`, `minting.py`, `handoff.py`, the
`row_team_*`, `row_hub`, `row_leftovers` rows, the `feature`, `verify`, `maintain`, `multi` and `plan`
frames, most of `sync.py`; the bodies of the workflow scripts other than the lines named; the proofs'
judges and scripts; the tests; most pages of `S/`; `R/rewrite/history/design-v1`. For several of
them (`fixstories.py`, `newfix.py`, `hubdue.py`, `state/hub.py`, `row_team_claims.py`,
`hooks/origin.py`) I listed the functions and their lines and read no body. A
claim about one of these is marked "(map)" with the map's name, or says that it was not read.

**What I ran.** Reads, searches, and one snippet that printed the keys of schema files. No test, no
check, no product command, no session.

**"I infer"** marks a conclusion I drew from reading and did not see run or pinned by a test.

**Read for revision 1** (the tree at `701712e7a`; `git diff --stat d2e67039256a HEAD -- next
rewrite/spec` is empty, so the code is the code named above). Whole: `V/state/driver.py`,
`P/skills/drive/SKILL.md`, `S/records/workflow-launch.md`. In part: `V/state/locks.py` (90 to 330,
420 to 560: `lock_join`, `run_begin`, `_take_over`, `lock_seen`, `_belongs`);
`V/state/surveys/__init__.py` (36 to 100, 395 to 420: the step lists, the checkpoint's default
answer); `V/state/surveys/steps.py` (570 to 606) and `V/state/surveys/story.py` (285 to 315), the
two writers of the checkpoint's `progress`; `V/state/surveys/units.py` (1 to 225: `cycle_units`,
`admit_units`); `V/gates/fixstories.py` (27 to 160); `V/gates/planlib.py::stories_of`;
`V/delivery/pr.py` (596 to 630); `P/workflows/story.js` (4968 to 4992); the head of
`V/state/surveys/row_flags_fill.py`; `S/packaging/cutover-steps.md` (steps X3 and X5); and a search
for every string literal `wave` in `V/` (27 files; section 4.17 lists them). Where a reviewer names
a line I did not read myself, the claim is marked "(review)" with the review's lens.

**Read for revision 2** (the tree at `93fc16a57d6f`; `git diff --stat d2e67039256a HEAD -- next
rewrite/spec` is empty). The delivery's own code, which the first two passes took from the maps,
because the blocker of the confirmation turns on how a merge is adopted. Whole:
`V/delivery/adopt.py`, `V/state/adoption.py`, `V/state/admission.py`, `V/state/surveys/units.py`.
In part: `V/delivery/deliver.py` (59 to 300: `_deliver`, `_after_run`; 299 to 437: `_under_lock`;
438 to 570: `_merged_answer`, `_remembered`, `_remember_merged`; 718 to 770: `_adopt`, `_cleaned`);
`V/delivery/pr.py` (50 to 175: `deliver`, `_deliver_rows`, `_sequence`; 465 to 646: `_opened`,
`_adopted`, `_waited_and_merged`); `V/delivery/checks.py` (110 to 190, 420 to 480: `story_in_run`,
`admission`, `trailer_line`, `queued`); `V/delivery/host.py` (118 to 220, 386 to 523: `Pull`,
`job_run`, `plain_run`, `find`, `read`, `merge`); `V/delivery/local.py` (425 to 487: the intent
file, `carries_trailer`, `trailer_commit`); `V/config.py` (the defaults of `[limits]`,
`prelude_limits`); `P/schemas/verdict.schema.json`, and a search of `P/schemas` for the word
`wave`. Not read for this revision: the rest of `pr.py`, `host.py` and `local.py`,
`V/delivery/governed.py`, `team.py`, `V/state/remeasure.py`, `story_unit.py` beyond its outline.
Nothing was run but reads and searches.

**Read for revision 3** (the tree at `c2f648c58e5d`; `git diff --stat d2e67039256a HEAD -- next
rewrite/spec` is empty). Only the lines the confirmation's findings rest on, each of which held:
`V/state/surveys/units.py` (215 to 260: `descope`); `V/delivery/governed.py` (70 to 95);
`V/delivery/checks.py` (50 to 52: `descope_refusal`); `V/policy/artifacts.toml` (95 to 115);
`V/state/artifacts.py` (800 to 810); `V/gates/planlib.py` (300 to 345: `natural`, `priority`);
`V/state/catalogue.py` (54 to 55); `R/next/workflow-lib/prelude.js` (4235 to 4262, 4385 to 4420:
`relay`); `V/state/surveys/steps.py` (355 to 392); `V/gates/jobs.py` (612 to 630, and line 686);
the keys of `P/schemas/run-record.schema.json` and `survey.schema.json`; the story row of
`S/tables/identifiers.toml`; and a search of `V/state/surveys` for the answers of state
`pending`, of which the lines were read and not every function. Nothing was run but reads and
searches.

**Paths.** Step X3 of 1.0's cutover moves every entry of `R/next/` to the repository's root before
1.0.0 is released (X5). The build of 1.1 starts after that, so on its first day `P/` is
`R/plugins/vsdd-factory/`, `R/next/workflow-lib` is `R/workflow-lib`, and `R/next/tests` is
`R/tests`. The paths in this design are those of the tree read; the first unit of the build writes
them for the root layout once.

**Words used here.**

| Word | Meaning |
|---|---|
| delivered | The story's closure holds `delivery.merged_sha`. One reader: `V/state/decisions.py::story_done`. |
| plan member | A story whose id the plan closure's `schedule.members` lists (4.13); for a legacy plan, a story its stored `waves` list. Fixed when the plan is scheduled: a story file written later is no member until the plan is scheduled again. |
| predecessor | A story that must be delivered (for a readiness chore: delivered and covered) before this one starts (2.3). |
| ready | Every condition of the frontier holds for the story now (2.4). |
| in flight | Admitted and not delivered, held by a live run of this clone or by another clone. |
| at the merge | (Revision 2.) The story is admitted and not delivered, and its reviewed head is with the host, with a person or on the target. Four signs, each a record: its remembered delivery answer is `queued` (the closure's `delivery.state`); its `merge.<story>` decision is open, or was approved and no merge is recorded since; the delivery's intent file stands for it (local mode); the open increment's closure names it in `unrecorded` (a measure found its merge in the span: 3.1). One reader: `V/state/frontier.py::at_the_merge` (2.4). |
| batch | The stories one `deliver` run starts; sized by the agents it needs at its widest (2.8). |
| increment | The stories and hand commits that landed on the target branch between two integration measures; the unit the integration measure measures. Id `I-NNN`. It takes the place 1.0's wave has as a measured unit. |
| integration measure | The gate rounds and reviews of one increment, to convergence. The owner's "integration check". |
| covered | A delivered story is covered when a `done` round of a closed increment lists it in `stories` (in a continued 1.0 cycle: of a closed wave), or when it was delivered in an earlier cycle. Read from records alone (3.1). |
| covered head | The commit at which the last closed increment converged. Written `G`. |
| unmeasured count | The number of stories of the cycle, on one target, that are delivered and not covered, or in flight, or at the merge; each story once; the fix stories of the open increment apart (3.7). |
| wave | In 1.1 a group of the plan's computed view (2.6). It holds no story back. |
| legacy plan | A plan scheduled by 1.0: its closure holds `waves` and no `schedule` (section 9). |
| rolling run | A run of `deliver`, `increment` or the standalone `story`. Every other locking run is an exclusive run. |
| asker | The run, or the launch, on whose behalf the frontier or `increments.due` is asked. A story the asker's own run holds is not `in_flight` for the asker and is not refused by the bound (2.4); the asker's own `increment` run does not make a measure "not due" (3.1). |

## 1. The goal

**In the owner's words, as relayed** (`user-row-114.the-row-alone.txt`): "The change: rolling, not
wave by wave. v1 finishes a whole wave before starting the next. For throughput, a task should start
the moment everything it depends on is merged, whatever its wave. The critical path is then the
longest dependency chain (14 tasks), not 16 waves each waiting on its slowest task." How it runs:
"The lead keeps as many tasks in flight as capacity allows. They run in batches of up to 16 tasks,
one workflow per batch, several batches side by side. Sixteen is the workflow tool's own cap on
agents running at once." "Inside a batch each task goes through v1's stages independently, so a slow
task never holds up another." "The lead loops: land every task whose pull request is green and
reviewed, refresh Ready on the project, admit whatever just became ready, launch the next batch."
"Starting a task is an atomic claim, so several batches, or later several tabs, can never take the
same task." "The integration check on develop runs after each batch of landings; what it finds
becomes fix tasks." And the answer (`user-row-114.the-relayed-answer.txt`): "it needs to be a full
fast follow after 1.0 is publish. go with A, fully document it and spec in full, then as soon as 1.0
ships, this becomes 1.1 Immediately."

**The goal, said once.** The time a cycle takes to build is bounded by its longest chain of
dependencies and by capacity, not by the number of waves and the slowest story of each. A story
starts when every story it depends on is delivered. Nothing that 1.0 measures, reviews, records or
refuses is weaker.

**What stays as in 1.0** (the owner's list): the stages of a story, the red gate and the green gate,
the review to convergence, the evidence, the delivery at the reviewed head, every wall.

**What is not a goal.**

- No change to 1.0 before it ships, and no page of `S/` touched before then.
- No change to what a story does: `P/workflows/story.js` stays byte for byte.
- No second delivery mode for new plans. Wave-by-wave order survives only for a plan that 1.0
  scheduled, until that plan is scheduled again (section 9; decisions OD-4 and OD-5).
- No expiry of a claim between clones and no program that decides a clone is dead.
- No new dependency: the shipped Python stays standard library only and opens no network connection.
- No change to the release perimeter, the hotfix route or the fast routes beyond what section 7 names.
- No mirror of readiness to a host's project board, under the recommendation of decision OD-12:
  the owner's "refresh Ready on the project" is read as the tool recomputing the frontier from its
  records. That reading is the owner's to confirm, and OD-12 gives the other way.

**Each sentence of the owner's text, and where it is designed.** What the design adds to a sentence
is said beside it, with the decision that puts it to the owner.

| The owner's sentence | Where | What the design adds, and who rules on it |
|---|---|---|
| "a task should start the moment everything it depends on is merged, whatever its wave" | 2.2 to 2.5 | Four holds the sentence does not name: the readiness chores are measured first (1.0's own order, 2.3); a red or held measure (OD-2); two writers of one module (OD-7); a legacy plan's wave order (OD-4). |
| "The critical path is then the longest dependency chain" | 2.6, 11.2 | `metrics.chain`; the proof's `chain_not_waves`. |
| "The lead keeps as many tasks in flight as capacity allows." | 2.10, 10.1 | The limits of OD-11, and the unmeasured bound of 3.7. |
| "batches of up to 16 tasks, one workflow per batch, several batches side by side" | 2.8, 2.9 | Sixteen is read as agents, by the owner's own reason ("the workflow tool's own cap on agents"): a batch of stories that run two reviewers at once holds eight (OD-11). |
| "Inside a batch each task goes through v1's stages independently" | 2.8 | The story's own end (4.8). |
| "land every task whose pull request is green and reviewed" | 2.10 | Each story delivers itself, as in 1.0. |
| "refresh Ready on the project" | 2.4, 2.10 | The tool's frontier; a host's board is OD-12. |
| "admit whatever just became ready, launch the next batch" | 2.10 | The route's `deliver` row; the lead's wait is a call that returns when something became ready. |
| "Starting a task is an atomic claim, so several batches, or later several tabs, can never take the same task." | 2.7, 2.9, 6.2 | A lock entry inside a clone, the work claim across clones; one driver flag a session. |
| "The integration check on develop runs after each batch of landings; what it finds becomes fix tasks." | section 3 | The check is the whole perimeter (the binding principle); "after each batch" is every `limits.measure_after` landings; the red hold is OD-2. |

## 2. The model

### 2.1 Stored facts and derived values

Rolling delivery adds one stored thing a build cannot derive: the record of each integration measure
(the increment's closure, with its rounds). Everything else it needs is derived from records 1.0
already keeps. Nothing below is stored where it can be derived.

| Value | Derived from | Its one home in 1.1 |
|---|---|---|
| a story is delivered | the story closure's `delivery.merged_sha` | `V/state/decisions.py::story_done` (unchanged) |
| the predecessors of a story | the story files' frontmatter; for a legacy plan the stored `waves` | `V/gates/schedule.py::predecessors` (new, pure) |
| the state of a story (ready, waiting on what, held by what) | predecessors, closures, decisions, requests, lock entries, claims, the integration state: records alone, no git | `V/state/frontier.py::state_of` (new) |
| the frontier (every story with its state, in order) | the same | `V/state/frontier.py::standing` (new) |
| a story is at the merge | the closure's `delivery.state`, its `merge.<story>` decision, the delivery's intent file, the open increment's `unrecorded` | `V/state/frontier.py::at_the_merge` (new) |
| the base a story is cut from | the covered head, the predecessors' recorded merges, the integration state; for a fix story the target head | `V/state/frontier.py::base_for` (new) |
| the batch a run may take | the frontier, the lock table, the limits | `V/state/frontier.py::batch` (new) |
| the waves a person reads | the plan members' frontmatter | `V/gates/schedule.py::view` (new, pure; `layer` with nothing fixed) |
| the longest dependency chain | the predecessors | `V/gates/schedule.py::chain` (new, pure) |
| the open increment, the covered head, the stories covered and not covered | the increment closures' rounds (`stories`) and the story closures: records alone | `V/state/increments.py` (new) |
| the members of an increment's span, its hand commits, a merge without its record | the same records and git (`rev-list`, the commit messages) | `V/state/increments.py::members`, asked by the `increment` survey and the gate only |
| the integration state (clear, gating, red, held) | the open increment's rounds, its fix stories, its decisions | `V/state/increments.py::state` (new) |
| what to do next | all of the above | `V/state/route.py::next_step` |

What is stored that 1.0 does not store: the increment closure; the plan closure's `schedule` object
(the witness that the plan gate passed for this plan and the baseline was measured, with the ids of
its members); two fields of every lock entry (`mode`, `own`) and four of a story's entry (`story`,
`width`, `modules`, `fix`); two fields of a run record (`launch`, `progressed`); one field of an
increment closure that continues a 1.0 wave (`continues`) and one of an open increment (`unrecorded`:
the merges a measure found without their record, 3.1); the driver flag as one file a session. What 1.0 stores and 1.1 no longer writes: the plan closure's `waves`, `moved` and
`digest`; wave closures. Section 4.13 has every field.

**Who asks git.** The status, the briefing and the route read records alone, as in 1.0
(`V/state/status_report.py`'s own rule: "tens of small file reads, no subprocess" (review:
buildable)). Git is asked by a survey, an admission, a gate and `vsdd frontier`, never by
`vsdd status`. Every question the frontier's states need has an answer in the records: "is this
story measured" is "is it covered", and the covered head is a stored round's commit (3.1). One
value of the frontier does need git, the base of a ready fix story (the target head now), and the
status does not carry it: `frontier.standing` computes no base; `frontier.base_for` is called by
`vsdd frontier`, by a survey and by an admission, and by nothing the status or the route calls
(2.4, 4.11).

### 2.2 What "delivered" means for a dependency

A dependency is met when `story_done(root, id)` holds: a `story` closure of any cycle, or of
`_standing`, holds a truthy `delivery.merged_sha` (`V/state/decisions.py`, line 1304 (map
survey-and-admission)). This is the fact 1.0's standalone story survey already asks
(`V/state/preconditions.py::_dependencies`, line 469). It is not "green", not "reviewed", not
"awaiting merge", not the closure's `position`, not a pull request's state. A story delivered in an
earlier cycle meets a dependency. A story adopted as merged without its reviews (`merged_sha` set,
`landed` empty) meets it too, as in 1.0; it is a member of the increment whose span holds its
merge, and its commit is read there as a hand item is (3.3).

`story_done` becomes true when the delivery records the merge, before any checkpoint
(`V/delivery/deliver.py::_remember_merged`, line 540). So a dependent can become ready while the
batch that delivered its dependency is still running. That is where the gain comes from, and it is
a gain only if somebody acts on it at that moment: 2.10 says how the lead is told, without waiting
for any run to end.

One check is added at the admission, because 1.0 held it only by wave order: the base the story is
cut from must contain the merge commit of every predecessor that was delivered in this cycle **in
the same repository** (`git merge-base --is-ancestor <merged_sha> <base>`, asked in the story's own
site, `V/state/hub.py::unit_site(root, "story", story).git`, where `admit` already reads the branch
and the target). If it does not, the admission writes nothing and answers `not_ready` with "the
target branch does not yet hold the merge of <id>"; the next turn of the loop asks again. In
pull-request mode this covers the moment between the record and the fetch.

**A predecessor in another member of a hub** is met by `story_done` alone. Its merge commit lives in
that member's repository and is in no history of this one (review: against the code; I did not read
`V/state/hub.py`), so neither the ancestry check above nor any rule of 2.5 or 3.5 that speaks of a
merge "in `G`" is asked of it. What crosses members is measured by the hub's own integration gate,
as in 1.0 (6.7).

### 2.3 Predecessors

`V/gates/schedule.py::predecessors(rows, story)` answers the stories that must be delivered first.
It is pure: `rows` is the same map `layer` takes. Three sources, in one function, so that the
frontier, the view, the plan gate and the chain read one answer:

1. **Declared.** The story's `depends_on` (through `planlib.depend_ids`).
2. **The readiness chores.** 1.0 puts each `repo-setup` chore, then each `toolchain` chore, alone in a
   wave before every other story, and no story declares a dependency on one (`schedule.layer`, lines
   56 to 62; `P/methods/decompose.md` step 2). 1.1 says the same order as a rule of the frontier: a
   `repo-setup` chore has every `repo-setup` chore of smaller natural id as predecessor; a
   `toolchain` chore has every `repo-setup` chore and every `toolchain` chore of smaller id; every
   other story of the cycle has every `repo-setup` and every `toolchain` chore of the cycle. A stage
   chore's own `depends_on` is not asked, as in `layer`. The rule holds for every story of the
   cycle, plan member or not. The methods keep saying that no story declares a dependency on a
   readiness chore: the tool supplies it.

   An implied edge is **met when the chore is covered** (delivered, and inside a closed increment),
   **or descoped**. Both halves are 1.0's order said as a rule. Covered: in 1.0 each chore's wave
   passes its gate before the next wave opens, so every other story starts from a scaffold that was
   measured; a chore that has landed and is not yet measured makes the measure due at once (3.1), so
   the wait is one measure of one chore. Descoped: in 1.0 a chore that a person descoped leaves its
   wave, the wave closes, and the later waves go on (`V/state/surveys/units.py::_wave_unit`, the
   wave's close rule (review: against the code)); the edge exists for order, and a chore that will
   not be built orders nothing. So a descoped chore stalls no story and opens no decision. A chore
   that waits on a person holds the stories behind it, as its wave does in 1.0.
3. **Legacy wave order**, for a legacy plan only (section 9): a story of stored wave `W-n` has as
   predecessors the stories of every stored wave before it that are not delivered, not descoped and
   not waiting on a person. A new plan has no such edge.

A descoped story is never delivered. A story that **declares** a dependency on a descoped story is
`stalled` (2.4): it is named, and never waited for in silence. The implied chore edge is the one
exception, as said above: it was never declared, so no edit of `depends_on` could clear it.

### 2.4 The frontier

`V/state/frontier.py::state_of(root, cycle, story, asker=None)` answers one state and its reason.
The first row that fits is the answer. `standing(root, cycle, repo="", asker=None)` answers every
story of the cycle that is not delivered and not descoped, in the order priority class then natural
id (`planlib.priority`, `planlib.natural`: the order `layer` uses), each with its state. The same
plan and the same records give the same answer in every session and every clone. Every row is read
from records; none asks git (2.1).

**The asker.** A caller that acts for a run passes it: `asker` is a run id, or the launch id of the
calling clerk (2.9). A lock entry whose run is the asker's, or whose run record carries the asker's
launch, is the asker's own hold, and row 3 does not fit for it: the rows after it are judged. So a
run that has just taken a story can still be told that the story is blocked, stalled, waiting or
held; and a survey that is run again by the same clerk is not refused by its own first call. A
caller with no run (`vsdd status`, `vsdd frontier`, the route) passes none.

(Revision 2.) The same shadow fell on two more rows, and both are lifted for a story the asker's
own run holds. Row 10's reason `unmeasured` cannot fit for it: the bound holds a story that would
be **added** to the unmeasured count, and a story the run holds is in the count already, put there
by the take, which judged the bound under the file lock (2.7). Without this a take that filled the
count to exactly the limit would see every one of its own admissions refused, and a clerk's retry
at the bound would not get its stories back. Row 11 is not judged for it either: the take decided
the module rule under the same lock. Rows 4 to 9, and row 10 for `held`, `red` and `wave_order`,
are judged as for any story.

| # | State | When | What is said |
|---|---|---|---|
| 1 | `delivered` | the closure holds `merged_sha` | (not listed in the frontier) |
| 2 | `descoped` | the closure says `descoped` | (not listed) |
| 3 | `in_flight` | a live lock entry of this clone holds the story's scope (2.7) and is not the asker's own; or the story is one a live exclusive run admitted; or, with team use on, another clone holds its claim | the run and session, or the clone |
| 4 | `blocked` | the story's own blocking decision is open, or stored `rejected` and not yet descoped (`story_unit.unit_decisions`); or its `merge.<story>` decision is open | the decision id |
| 5 | `merging` | its remembered delivery answer is `queued` (`V/delivery/pr.py`, lines 615 to 621: the host accepted the merge and will make it itself) and that answer is younger than `delivery.queue_poll_minutes` (default 5), and the open increment does not name the story in `unrecorded` (a merge a measure has found is not waited for) | "the host is merging <pull request>; the story is asked again at <time>" |
| 6 | `held_request` | an active spike or amendment request holds it (`surveys/settle.py::held_by`) | the request |
| 7 | `unplanned` | no closure with `admitted_by`, and the story is no member of a plan whose schedule stands | "the story is in no scheduled plan" |
| 8 | `stalled` | a declared predecessor is descoped | "depends on <id>, which was descoped by <decision>" |
| 9 | `waiting` | a predecessor is not met: not delivered, or, for the implied edge of a readiness chore, delivered and not yet covered | the predecessors still open, each with its own state; for a chore, the increment that measures it |
| 10 | `held_integration` | the integration state holds it (3.5): `held`, `red`, or `unmeasured` (the story is not in the unmeasured count and the count has reached its limit, 3.7); for a legacy plan also `wave_order` (9.2). Never a story at the merge (below) | the increment and the reason |
| 11 | `held_module` | a story in flight, or a story already chosen for the batch being built, names a module this story names (decision OD-7). Never a story at the merge | that story and the module |
| 12 | `ready` | none of the above | in `vsdd frontier` and a survey's answer, the base it would be cut from (`base_for`); the status carries no base (2.1) |

**A story at the merge is judged by rows 1 to 7 alone** (revision 2). Its work is over: its head
passed its gates and its review and was handed to the host, to a person, or to the target. What is
left is the record of the merge, and the only code that writes that record is the story's own
delivery (`vsdd story deliver`), which refuses a run the story is no member of
(`V/delivery/checks.py::story_in_run` and `admission`, rows 2 and 3 of the delivery;
`pr.py::_opened` finds the merged pull request and `_adopted` records it through
`V/delivery/adopt.py::landed`; in local mode `deliver.py::_adopt` records the intent's commit).
The delivery is a step of the story's playbook, so it runs in a `story` child of a batch or in a
standalone story run, after an admission. So the story must be taken once more, and nothing of the measure may stand in the way of that take:
revision 1 let the bound and the red hold stand in it, and a measure that waited for the record
then waited for ever (the confirmation's C1-1). Rows 8 to 11 are therefore not judged for it. Its
predecessors were met when it was admitted; the measure's holds are about starting work and it
starts none; and the module rule would gain nothing, because a story that started while it was at
the merge either holds its change in its base or meets that change at its own delivery, whichever
of the two ends first. It is `in_flight` while a run holds it, `blocked` while its `merge.<story>`
decision (or its own decision) is open, `merging` inside the poll window, `held_request` under a
request, and otherwise `ready`. It is in the unmeasured count for as long as it is at the merge
(3.7), so the slot it leaves is not given to another story. In 1.0 the same story is a unit of the
open wave and the next wave run admits it with no hold (`surveys/units.py::cycle_units`, the wave
branch, and `admit_units`).

Rules that follow from the table:

- **Priority orders, it never holds.** When more stories are ready than capacity takes, the first in
  order are taken. A story of lower priority is taken whenever capacity is left. A fix story is `P0`
  (`fixstories.fix_units`), so it is first.
- **A story that waits on a person holds only what depends on it.** It is `blocked`; its dependents
  are `waiting` and name it; every other story goes on. 1.0 needed `--settle` to move such a story
  out of its wave; with no wave to hold, nothing is moved.
- **Never an endless wait.** A ring or a dangling dependency is the plan gate's finding before any
  story starts (`P-GRAPH`, unchanged). A declared dependency that can no longer be delivered gives
  the named state `stalled`, a finding at the plan gate, and a decision for the person (section 7.7).
- **A story the host is merging is asked again at intervals, not at once.** In 1.0 a `queued` story
  ends its run `partial` and "the next delivery adopts the merge" (`story.js` lines 4978 to 4983).
  Under rolling "the next delivery" would be the next batch, seconds later, and the batch after
  that: a run of launches that only ask the host. So the story is `merging`, and not `ready`, for
  `delivery.queue_poll_minutes` after each `queued` answer; then a batch takes it, in every
  integration state and at the bound (it is at the merge: above), and its own delivery step adopts
  the merge or answers `queued` again. When a measure has found its merge on the target the window
  is not waited out (row 5). The story's playbook is unchanged. The integration measure never
  reads such a merge as a hand commit (3.1).
- **The module rule is applied where the choice is made and where it is made final.** Row 11 holds
  a story against the stories in flight and against the stories chosen earlier for the same batch
  (2.8), and the take repeats it under the file lock against every live story entry (2.7). So two
  stories that name one module are in no batch together and in no two batches together, whichever
  of two surveys asked first. A story that was given back (it blocked, or its batch died) no longer
  holds the modules it names: a story that waits on a person holds only what depends on it. If the
  two then clash, the later one meets the delivery's conflict path (risk R4).
- **One function for the survey, the route and the status.** The survey's precondition, the route's
  "could run" test and the status report all call `frontier.standing`, so the route never names a
  survey that would refuse (1.0's rule: `V/state/preconditions.py`, module docstring). `standing`
  answers states and reasons and no base, so it asks no git (2.1). What the
  survey then takes is decided once more under the file lock (2.7); a story another run took in
  between is named in the answer, and nothing is refused for it.

### 2.5 The base a story is cut from

`frontier.base_for(root, cycle, story)` answers `(branch, commit, why)` or "held". The target branch
comes from `worktrees.target_of`, unchanged (the hotfix branch for a hotfix cycle). The rule is one
sentence: **a story is cut from the lowest commit of the target that holds everything it depends
on, and never from a commit known to have failed.**

| The story | The integration state (3.5) | The base |
|---|---|---|
| every predecessor in the same repository is covered (or it has none there) | `clear`, `gating` or `red` | `G`, the covered head |
| a predecessor in the same repository is delivered in this cycle and not covered | `clear` or `gating` | the merge commit of the predecessor that landed last: the first commit of the target that holds them all |
| the same | `red` | held (`red`): it depends on what is being fixed |
| a fix story of the open increment | `gating` or `red` | the target head now, as in 1.0 |
| a story at the merge (2.4) | any state, and at the bound | its recorded base, kept; never held: what is left is the record of its merge |
| any other story but a fix story of the open increment | `held` | held: nothing is admitted but what the person's decision allows |
| any other story but a fix story of the open increment, when it is not yet in the unmeasured count | the unmeasured count has reached `limits.unmeasured_stories` (3.7) | held (`unmeasured`): the measure is due first |

Why `G` and not the target head. In 1.0, with team use off, every planned story of a wave is cut
from the head the wave before converged at (`V/state/surveys/wave.py::units` admits the wave's open
units in one survey, and `admission.admit` records the target head of that moment, which the close
rule made equal to the last passed round's commit (review: nothing weaker)). No story of 1.0 starts
from a commit that holds an unmeasured story. The first draft of this design cut every story from
the target head and so let one unmeasured break fail the green gate of every story cut after it.
Now a story starts from unmeasured work only when it **depends** on that work: then it must, because
`G` does not hold what it needs, and that start is the gain the owner asked for. Such a story is cut
from the merge of its last predecessor and not from the head, so that its base holds as little
unmeasured work as the dependency allows. With no increment closed yet, `G` is the cycle baseline's
head (3.1); the readiness chores are covered before any other story starts (2.3), so the first
stories of a cycle are cut from a measured scaffold, as in 1.0.

A story cut from `G` meets what landed since at its delivery, by the delivery's own conflict path
(`V/delivery/local.py::merge_in`, unchanged), exactly as the later stories of a wave meet the
earlier ones in 1.0.

For a story that already has a branch: a story that is begun (`claims_sync.begun`: its branch holds
a commit beyond its recorded base) keeps its recorded base, as in 1.0. A story that is not begun is
cut again at the base the rule gives now, when that base descends from the recorded one **and the
story's worktree is clean** (`git status --porcelain` prints nothing): a killed step can leave
uncommitted work, which `begun` does not see (it counts commits, `claims_sync.py` lines 97 to 127
(review: against the code)), and a moved worktree would lose it. A worktree that is not clean keeps
the recorded base. If the state is `red` and a story's recorded base is neither `G` nor contained in
`G`, it is held, unless it is at the merge (its work is over, and 3.5 lets a story in flight
land). So no story begins work on a head that is known to have failed.

`admission.record_base` stays the one writer of `delivery.base` and `delivery.branch`. Every gate
and the delivery go on checking descent from the recorded base (`worktrees.verify_story`).

### 2.6 What a plan's waves become

(Decision OD-1; written under the recommendation: waves stay, as a view.)

A wave is a group of the plan's stories that a person reads. It is computed, on request, by
`schedule.view(rows, limit)`: 1.0's `layer` with nothing fixed and nothing done but the stories
delivered in earlier cycles. So the same plan gives the same waves on every call, the ids are the
`W-NN` 1.0 would have given the same plan, and the view does not move as stories land. It is not
stored, and it holds no story back.

Who reads the view: `vsdd plan schedule` answers it in `metrics.waves` (the plan script's contract is
unchanged); the plan review is given it; the plan gate's `P-SCEN` judges hidden-scenario coverage on
it, exactly as in 1.0; the estimate counts its waves ("3 a wave"), so `stops.plan_ceiling_agents`
stays comparable with 1.0; `vsdd status` shows each wave with a derived state; `vsdd status --wave W`
lists its stories. Beside it the plan gate answers the longest chain (`metrics.chain`: its length and
its stories), which is the figure the owner named.

The derived state of a wave of the view: `passed` when every story of it is delivered or descoped
and every delivered one is covered by a closed increment; `gating` when every story is delivered or
descoped and one is not yet covered; `open` otherwise. `passed` keeps its 1.0 meaning for every
reader of `cycle.waves`: all waves `passed` is the same fact as in 1.0 (every planned story
delivered, every landing measured and converged).

### 2.7 Admission is an atomic claim

A story has one holder at every moment. Two mechanisms, each already in 1.0, each for one distance.

**Inside one clone: a lock entry for the story.** The run lock's table `.factory/local/lock.json`
gains entries of a finer scope, `<repository>:<the story's branch>` (for example
`shop:story/S-2.03`), built by `locks.lock_scope(project, repository, branch=<story branch>)`. 1.0's
own sentence holds as written: "one lock per repository and branch a run can write". A story's
entry carries, beside 1.0's fields, the story's id, its width (2.8), the modules it names and
whether it is a fix story of the open increment, so that what the take must judge of the stories
in flight is in the table it has locked; the parts of the unmeasured count that are records and
not entries are read under the same lock (below).

The take is `locks.take_stories` (new). Under the file lock `lock.flock`, for each story in the
order given:

1. a scope this run holds is kept;
2. a scope a live run holds is skipped and named (`held`);
3. a scope whose holder is stale is taken over (its run is ended first, and the takeover is
   recorded: 8.4);
4. a story that names a module which a live story entry of the table, or a story taken earlier in
   this call, names is skipped and named (`held_module`); this is not asked of a story at the
   merge (2.4);
5. a story that would put the run over `limits.batch_agents`, or the clone over
   `limits.stories_in_flight`, or the unmeasured count over `limits.unmeasured_stories` is skipped
   and named (`no_room`). A fix story of the open increment and a story at the merge are refused
   by the run's width alone: neither is refused by `stories_in_flight`, a fix story is not in the
   count, and a story at the merge is in it already;
6. otherwise the scope is taken.

**The count is judged whole under the lock** (revision 2). The unmeasured count is a set of story
ids, and two of its three parts are not in the lock table: the stories delivered and not covered,
and the stories at the merge. Revision 1 passed the first in as a number the survey had read
before the take; a story that landed between that read and the take was then in neither part. So
the take is given a reader, not a number: under the file lock it calls
`landed()`, which answers from records alone the ids delivered and not covered and the ids at the
merge, and counts the distinct ids among them and the live story entries that are not fix stories.
A story's own end writes its record before it gives its entry back, and gives it back under the
same file lock (4.8), so a story is never missing from both parts; one that is in both is counted
once. On a team the other clones' claimed stories, as of the survey's opening sync, are part of
what `landed()` answers.

Read, check and write happen under one file lock. So of two runs that ask at the same instant
exactly one holds a story; two writers of one module are never both taken, whichever run asked
first; and the clone's counts cannot be overshot by two surveys that each read them before the
other wrote. `limits.batch_runs` is checked the same way, in `run_begin`, when the run is opened
(4.6). This serves two batches of one session, two sessions of one clone, and a standalone `story`
run beside a batch. It needs no remote and no team use.

**Across clones: the work claim.** Unchanged: `claims.take` of `story.<id>`, one commit of claim
files on the remote's head, a leased push, judged by commits (T-PUBLISH). "A claim the remote has
not accepted is held by nobody." It needs team use, under 1.0's conditions (section 6).

**The order.** The lock entries are taken first (the clone's winner is decided without the
network); then, with team use on, one `take` claims the stories this run now holds; a story whose
claim another clone won first gives its lock entry back and is listed under `elsewhere`. No file
lock is held across the network (`lock.flock` is held for the take of the entries only). The claim
still precedes the admission, and the set the script starts equals the set admitted.

**What `admission.admit` demands in 1.1**, in order:

1. the story file is a draft story of a known kind (unchanged);
2. the run is live (`run_require`, unchanged);
3. the run holds the story: a lock entry of this run on the story's scope, or a lock entry of this
   run that holds the story's target branch exclusively (`locks.holds_story`; today: any lock entry);
4. the story is not delivered, or it only joins the run (unchanged);
5. the story is ready **for this run**: `frontier.state_of(root, cycle, story, asker=run)` answers
   `ready`. With the asker given, the run's own hold is not `in_flight` (2.4), so the rows that
   matter are judged: every predecessor is met, and the story is not `blocked`, `merging`,
   `held_request`, `unplanned`, `stalled` or `held_integration`. Two things the take has decided
   under the lock are not asked again here, because for a story the asker holds they cannot fit
   (2.4): `held_module`, and the reason `unmeasured` of `held_integration` (the story is in the
   count the bound is judged on). So a run that took the last free place under the bound admits
   what it took, and a clerk's retry at the bound admits the same stories again. A story at the
   merge is judged by rows 1 to 7 (2.4). Any other answer is `AdmissionError("not_ready")` with
   the state's words and nothing written. This check is new on this path: in 1.0 a wave run asks no
   dependency (`admit_units` and `admit` read none; `story.js` as a child runs no survey), so it is
   added here, in the tool, in front of the only caller of `worktrees.create_story`, and so on every
   path. A fix story of the open increment is admitted by the run that filed it and is judged by
   rows 1 to 4 alone;
6. the claim (`claims.admit_claim`, unchanged);
7. the base (2.5), with the ancestry check of 2.2; a "held" answer of `frontier.base_for` is the
   same `not_ready` (it is never the answer for a story at the merge, which keeps its recorded
   base). Then the closure (`admitted_by` written once, the test now inside the
   closure's own write) and `record_base`;
8. the branch and the worktree (`worktrees.create_story`, unchanged; each made only when absent);
9. the run's membership (`runs.run_admit`).

It stays idempotent and completing: whatever a killed call left, the next call completes, and run
again it changes nothing but the run's membership. `admission.require_story`, which every gate and
the delivery repeat, gains check 3: a run that no longer holds the story measures and delivers
nothing for it.

`admitted_by` keeps its two meanings: `plan` for a plan member, a run id for a story a run admitted.
A batch run that admits a plan member writes `plan`.

### 2.8 A batch

A batch is the set of stories one `deliver` run starts. It is sized by agents, not by stories.

- **The width of a story** is the number of agents it runs at once at its widest. `story.js` runs
  one agent at a time except in a review pass, where the security reviewer runs beside the adversary
  when the story's criticality is `critical` or `high` or `security` is true (`story.js` lines 4861
  to 4871). So the width is 2 for such a story and 1 for every other.
  `frontier.width(meta)` is its one home.
- **The width of a batch** is the sum of its stories' widths. It is at most `limits.batch_agents`
  (default 16, never more than 16): the Workflow tool runs at most sixteen agents of one run at a
  time, the children of the run included (the platform's text, quoted in map wave-workflow-script
  1.11; 1.0's probe item 102 measured `min(16, CPUs - 2)` for one `parallel()` and did not show
  children: a probe is owed, 11.6). Sixteen one-agent stories fill a batch; eight two-agent stories
  do. A batch of this size never queues a call at the cap. Queueing, where a smaller machine has a
  smaller cap, costs time and nothing else.
- **Choosing the batch** is `frontier.batch(root, cycle, asker)`, in the tool. It walks the standing
  frontier in order, the stories at the merge first (a measure may be waiting for their record),
  and adds one story at a time. A story is added when it is `ready` for the
  asker, names no module that a story already added names (row 11), and fits: the batch's width
  stays within `limits.batch_agents`, the clone's count within `limits.stories_in_flight`, the
  unmeasured count within `limits.unmeasured_stories` (a story at the merge is in the count
  already and never raises it, 3.7), and the run's agent budget holds
  (`(agents - used - CLOSE_RESERVE) // (story_agents + 1)`, the reserve rule of `runStories` with one
  closing clerk a story). A story that does not fit by width is passed over and the walk goes on,
  so one wide story does not keep a narrow one behind it out. The walk ends when nothing more fits.
  What `batch` answers is what the survey **asks for**; what the run holds is what
  `locks.take_stories` gave it under the lock (2.7), which repeats the module rule and the counts
  against the table as it then stands. The script does no arithmetic of its own: the survey answers
  the units and sets `limits.stories_per_run` to their number. 1.0's two copies of the batch
  arithmetic (`row_team_claims.batch` and `runStories`) become one set, answered by the tool.
- **Inside the batch** each story is a `story` child in the run, as a wave's stories are in 1.0
  (`runStories`). Each child is its own chain; a slow one delays no other story's stages.
- **A story's own end.** When a child returns, the batch script runs one clerk for that story:
  `vsdd story checkpoint --story <id> --run <run>`. It does for one story what the checkpoint's
  `child_stories` row does at the batch's end in 1.0: the assessment, the decision if one is owed,
  the closure, and it gives the story's lock entry back. So a blocked story is known to a person
  when it blocks, not when the slowest story of its batch has ended.
- **The batch's end** is `vsdd checkpoint deliver --run <run>`: it settles any story the per-story
  step did not reach, flushes, and releases the run. The one way out through the checkpoint is kept.
- **A survey that took nothing keeps no run.** When, after the take and the claims, the run holds no
  story and the upkeep changed no record (another run or another clone took what was ready in
  between), the survey ends the run it began (`ended_by: "nothing_taken"`), removes its entries and
  answers as an unmet `story_takeable` does: exit 1, the reasons, no run id. The script returns
  `blocked` with no run. Nothing is left to check out of, and the result is not a run that made no
  progress. The ended run's record stays and carries the launch; the driver's count reads it as
  an **empty launch**, so a route and a take that kept disagreeing would be stopped after three
  (2.10).
- **Whether a batch made progress** is a fact of its records, not of a closure it does not have.
  1.0's checkpoint says `progress: true` when the frame's own closure closed, or, for the story
  frame, when the run has step records (`V/state/surveys/steps.py` line 599;
  `V/state/surveys/story.py` line 308). A `deliver` run has no closure, and each story is assessed
  at its own end, before the batch's checkpoint. So the run record carries `progressed`, set to
  true, once, by whichever of these happens first: a step record is stored for the run or a child
  of it; a story's own end changed a closure or opened a decision; the upkeep changed a record (a
  descope, a closure closed, a stalled story's decision). The checkpoint answers `progress` from it
  and from what it assesses itself. For an `increment` run `progressed` is also set when a round is
  recorded and when the increment closes.

A `deliver` run holds no cycle-level record: it writes story closures only. A batch is not a unit
and has no closure and no id of its own; it is a run.

### 2.9 Several batches side by side

Several `deliver` runs may be live on one target branch at once, in one session or in several, and
one `increment` run beside them. The lock table says so in two modes (4.6):

- An **exclusive** entry on the branch scope is 1.0's entry, unchanged: `plan`, `spec`, `feature`,
  `verify`, `maintain`, `multi`, `ingest`, `release`. It is taken only when no live entry of any
  mode stands on the scope.
- A **shared** entry on the branch scope is a rolling run's: `deliver`, `increment`, the standalone
  `story`. It is taken unless a live exclusive entry stands. Several shared entries stand together.
  An `increment` run holds one too, beside its increment scope: that entry is what stops `plan`,
  `verify` and `release` while a measure runs.
- What a rolling run holds alone, it holds by an exclusive entry of a finer scope: a story's scope
  (2.7), and for the `increment` run the scope `<repository>:<integration branch>/increment`, so one
  run at a time measures a target. (Git cannot hold a branch `develop/increment` beside `develop`,
  so this scope names no real branch.)

**Every take judges every entry on its scope.** With shared entries a scope has several entries,
and a dead batch's stale entry beside a live batch's entry is the ordinary case. 1.0's two takers
read "the" entry of a scope, the first one found: `locks.run_begin` (line 259) and
`locks.lock_join` (lines 115 to 116), the hub's all-or-nothing join, which would take a stale first
entry over and grant a hub-level run a member's branch while a live batch stands on it. In 1.1 an
exclusive take, by either function, looks at all entries of the scope: it is refused while one of
them is live, whatever its mode, and it takes over only when every one of them is stale or its run
has ended. 4.6 has both functions and every other reader of the table.

So the things 1.0's single lock guards each keep a guard:

| What the single lock guards in 1.0 | Its guard in 1.1 |
|---|---|
| one admission of a story at a time | the story's lock entry (2.7); the claim across clones |
| the target moves only from the head that was read, one delivery at a time | `deliver.lock` and `local.move_branch`, unchanged |
| a quiet tree for the measure and its reviewers | the increment's own worktree (3.2) |
| the close rule's equality of round, verdict and head | the increment's close rule (3.7) |
| one writer of the cycle's shared records | the `increment` run's exclusive scope; the `cycle` claim on a team; exclusive runs as in 1.0 |
| no plan, verify or release beside a build | exclusive entries refuse while a shared one is live, and the reverse, on every path that takes a scope (`run_begin`, `lock_join`) |
| one checkpoint flushing at a time | `flush.lock`, unchanged |

**A second survey is never mistaken for a retry, and a retry is never mistaken for a second
survey.** 1.0 reads a second survey of the same session, workflow and subject as "the first run was
interrupted" and ends it (`locks.run_begin`, lines 296 to 321). Two batches of one session would
meet that rule. In 1.1 a rolling run is tied to its launch: the caller marker of every survey
carries the platform's run id of the Workflow launch the calling clerk belongs to (`origin.run`,
`V/state/callers.py`; `S/records/workflow-launch.md`). I infer that it is set for every survey a
shipped script makes: `V/hooks/origin.py` takes it from the call's one tie to a launch (I read those
lines, not the module); probe 5 of 11.6 shows it, with its fallback. The run record stores it as
`launch`. The rules:

- **The same launch gets its run back**, whatever the run has done since (`reentered`). This is the
  clerk's retry, and the survey's own second call after `state: "pending"` (a re-measure is
  running; 4.12). A run that comes back holds the stories it took: the take keeps them and takes no
  more, the frontier is asked with the launch as the asker (2.4), and the answer names the same
  run and the same stories. That holds at the bound too: the stories the run holds are in the
  unmeasured count already, so the bound cannot refuse them (2.4). For the `increment` survey the
  precondition `increment_due` is asked with the launch as the asker, so the run the first call
  began does not make the measure "not due" for the second (3.1). A story whose own state changed
  between the two calls (a decision opened on it) is listed as waiting, as at any admission.
- **A `deliver` survey from another launch always opens a new run** and never ends another's. A
  batch has no subject, so nothing but the launch can tell two batches apart.
- **A standalone `story` or an `increment` survey from another launch of the same session, with the
  same subject, is 1.0's case**: the person typed the same command again because the first run was
  interrupted. The first run is ended and a new one opened: what 1.0 does once the first run has
  recorded a step, done here at once, because the launch already tells a retry from a second
  command. From another session the survey is refused with the holder named, as in 1.0. So `/vsdd-factory:story <id>` typed again
  resumes the story as it does in 1.0, and a stopped measure is taken up by typing
  `/vsdd-factory:increment` again.

### 2.10 The lead's loop

The loop is: land, recompute what is ready, admit, launch. In 1.1 it has no state of its own, and
the `drive` skill keeps nothing in the conversation that the loop depends on.

- **Land** is each story's own delivery, inside its batch (`vsdd story deliver`, unchanged).
- **Recompute** is `frontier.standing`, asked by `vsdd status` and by every survey.
- **Admit** is the `deliver` survey: it takes a batch and admits it.
- **Launch** is one Workflow call for the workflow `vsdd status --json` names in `next`.

A workflow may nest one level, and a batch run calls `story` children, so no workflow can call a
batch run. The loop therefore lives in the main session, in the `drive` skill, as 1.0's loop does.
`next` names one thing at a time, and the skill starts nothing `next` did not name (1.0's rule).

**How the lead learns that a story landed.** 1.0's skill asks the status when a run ends. A batch
ends with its slowest story, so a lead that waited for run ends would start a dependent one
slowest-story wait after its dependency merged, at every link of the chain: the wave rule again, at
the size of a batch. So the lead does not wait for a run. It waits in a command:
`vsdd status --json --wait <seconds>` answers at once when `next` is anything but `wait`; while
`next` is `wait` it reads the route again every two seconds, from records alone, and answers as
soon as `next` changes or a decision opens, or when the seconds have passed. A landing writes the
story's closure; within two seconds the route names `deliver` for the dependent; the skill launches
the batch that takes it. The call is one Bash call of at most 100 seconds, under the platform's
default limit for one, so no setting and no timer of the platform is needed. A probe (11.6) shows
that a session can sit in such a call while runs it launched are live.

**A launch is counted before its survey.** A launched script holds nothing until its survey clerk
has begun its run, some seconds later (two launches 3.8 seconds apart ran interleaved, item 56). A
status asked in that gap would see the same stories ready and name `deliver` again. The launch
record closes the gap: a hook writes one line a `Workflow` call into
`.factory/local/hooks/launches/<session>.jsonl` at the call's `PostToolUse`, before any step of the
run makes a call (`S/records/workflow-launch.md`; in 1.0 the status already reads it for the calling
session). A line of workflow `deliver` or `increment` that no run record carries as `launch` and
that is younger than `state.launch_pending_seconds` (default 120) is a **pending launch**. The
route counts a pending launch as a live batch, and while one is pending for a target it does not
name the same workflow for that target again: it answers `wait`. So launches follow one another:
launch, the survey takes its stories, the status is asked, and what is still ready and fits is the
next launch. If the window is too short, the surplus launch finds nothing to take and keeps no run
(2.8); if a survey was refused, the route waits out the rest of the window. Neither error can admit
a story twice. One surplus launch does not stop the loop; a window set so short that three
launches in a row take nothing does, with a person's line that names them (below), which is how a
wrong window is seen.

**The rows of the route** for a standard cycle whose plan is ready, in order (4.4 has the code):

1. A live exclusive run on the cycle's branch scope: a person's "wait" line, as in 1.0.
2. The specification and plan rows of 1.0, unchanged. A row that names an exclusive workflow
   answers `wait` while a rolling run is live, or a launch pending, **on the branch scope that
   workflow would take**. A hotfix's rows are judged against the hotfix branch's scope (7.1).
3. `increment`, when the measure is due (3.1), no `increment` run is live and none is pending.
4. `deliver`, when `story_takeable` holds for a new run (a story is ready and fits the limits, or
   the upkeep of 4.3 is owed), fewer than `limits.batch_runs` batches are live or pending, and no
   `deliver` launch is pending for the target.
5. `wait`, when a rolling run of this clone is live or a launch is pending and nothing more can be
   launched. A new kind of `next`:
   `{kind: "wait", command: "vsdd status --json --wait 100", args: {runs: [...], pending: [...], reason}}`.
6. `feature` with `amend`, when an amendment request is open, no rolling run is live and nothing
   else can run (7.5).
7. A person's line, when nothing is in flight in this clone and nothing can be launched: the open
   decisions; or the stall's line (2.4, row 8); or, on a team, the clones that hold what is left
   ("clone <name> holds S-2.03 and S-2.04: this clone has nothing to start").
8. `verify`, when the build is complete and measured (3.7).

Before these rows, for a session whose driver flag is on: **the stop for no progress**, which is the
tool's and no longer the skill's count. The status answers `driver: {state, idle_runs, idle,
empty_launches, empty}` for the calling session: `idle_runs` is the number of this session's rolling runs,
in the order they ended, that ended last and one after the other with `progressed` false, counted
back to the first that progressed or to the moment the flag was set; a run the survey ended
`nothing_taken` is not among them. `empty_launches` is the number of its last launches of
`deliver` or `increment`, one after the other and older than the pending window, that began no
work: no run record carries the launch, or the one that does was ended by its survey with
`nothing_taken` (2.8). A launch whose run took a story, or progressed, sets that count back. At two
idle runs, or three empty launches, `next` is a person's line that names them ("two runs in a row
made no progress: <run>, <run>"; "three launches in a row found nothing to take: <launch>,
<launch>, <launch>"). Counted this way the rule means what it means in 1.0: a run that took stories and
moved none of them is counted as idle; a survey that took nothing is no idle run, and three of
them one after the other, with no launch between that took something, stop the loop, so a route
that names `deliver` for a story the take then refuses cannot launch without end (revision 2; the
design holds no such disagreement, and the stop is there in case one is built); runs that end
interleaved are counted in the order of their ends, and any run that ends with progress sets the
count of idle runs back to nothing. Batches still live when the stop is said go on to their own
checkpoints. After a compaction the count is still there, because it never was in the conversation.

**The `drive` skill in 1.1**: `vsdd driver on`; then, each time, `vsdd status --json`, and by
`next.kind`:

- `workflow`: call the Workflow tool with the name and `next.args`; do not wait for the run's end;
  then `vsdd status --json --wait 100`.
- `wait`: `vsdd status --json --wait 100` again.
- `human` and `done`: as in 1.0 (`vsdd driver pause` or `vsdd driver off`, tell the person, stop).

A decision the status newly lists while `next` is a workflow or `wait` is told to the person in a
line, and the skill carries on (1.0's step 5, read from the status and not from a run's result).
The skill counts nothing and remembers no run. It releases no run on its memory of what it
launched: 8.1 has the one case in which it runs `vsdd lock release --run`, and after a compaction
it runs it never.

**One driver flag a session.** In 1.0 the flag is one file a clone and "`on` and `pause` overwrite
another session's flag" (`V/state/driver.py`, the module's own words). Two sessions that both drive
would turn each other off, and after a compaction the session the flag no longer names would find
no driver line in its briefing. In 1.1 the flag is one file a session,
`.factory/local/drivers/<session id>.json`, with 1.0's fields. `vsdd driver on`, `pause` and `off`
write and remove the caller's own; the briefing reads the file of the session it briefs; a flag of
a session that has ended is removed with that session's lock entries (`liveness.release`). A
`local/driver.json` that 1.0 wrote is read as the flag of the session it names until that session
writes its own.

**A person can drive it by hand**: `/vsdd-factory:deliver` starts one batch;
`/vsdd-factory:increment` measures what landed; `vsdd frontier` shows what is ready and why the rest
is not. Several sessions (several tabs) may each run `/vsdd-factory:drive` or `/vsdd-factory:deliver`
on one clone: the story locks keep the stories apart, the pending launches of all sessions are
counted by each, and each session has its own flag and its own count. A second driving session
that finds everything taken gets `wait` and sits in the waiting call; it does not spin, and it
launches when something becomes ready that the limits let it take.

**Resumable at every point.** The loop keeps nothing in memory that matters: which stories are
delivered, which are in flight and who holds them, which increment is open, how many runs made no
progress, are all read from the store. After a kill the same command, or `/vsdd-factory:drive`,
goes on from what the records say. The unit of resumption is the story, not the batch: a killed
batch is not started again; its stories are taken, when they are free, by whatever batch comes
next, and each starts at its true position (the re-measure at admission, `remeasure.settle`,
unchanged). The platform's own resume stays refused. Section 8 walks each kill point.

## 3. The integration measure

1.0's wave gate stage is three things: the measured checks on the integration head, the reviews at
the measured commit, and convergence with a cap and a person's decision. 1.1 keeps all three, whole,
and changes one thing: what a measure is of. In 1.0 it is of a planned wave, measured when every
member is delivered. In 1.1 it is of an **increment**: what landed since the last measure converged.
The owner's text names "the integration check"; the binding principle (nothing weaker than 1.0)
decides that the check is the whole perimeter and not the measured commands alone.

### 3.1 What an increment is, and when one is cut

- **The span.** An increment covers the commits of the target branch in `(base, head]`. `base` is the
  covered head `G` at the moment the increment is cut: the commit of the highest-numbered `done`
  round of the last closed increment; with none, the cycle baseline's head; with none, the cycle's
  earliest story base. This is 1.0's rule for where a perimeter starts
  (`V/state/handcommits.py::_start`, line 858), read over increments in place of waves. `head` is the
  target head each round reads. The span grows from round to round while the increment is open and
  ends at the head it converges on. The next increment starts there. So the spans of a cycle are
  contiguous, ordered and never overlap, and every commit of the cycle lies in exactly one.
- **Covered** is a fact of the records. A delivered story is covered when a `done` round of a closed
  increment lists it in `stages.gate-r<k>.stories` (in a continued 1.0 cycle, a `done` round of a
  closed wave; 9.1), or when it was delivered in an earlier cycle. `increments.covered` and
  `increments.uncovered` read the closures and nothing else. The frontier, the route, the status
  and the bound ask "covered", never "is this commit inside that span": the answer is the same
  wherever a story's record and its merge agree, and where they do not (a record that arrived after
  its span closed) "covered" is the stricter one.
- **The members** of a round are derived, never listed in a plan: the delivered stories of the
  cycle (of the member, at a hub) that are **not covered** and whose `merged_sha` is the round's
  head or an ancestor of it (the story closures and one `git merge-base` each, or one `git rev-list`),
  the increment's own fix stories among them; and the hand commits of the span (3.3). Almost always
  these are the stories whose merge lies in the span. The one other case is a **late member**: a
  story whose record arrived after the span that holds its merge had closed. It is not covered, so
  it is a member of the next increment, which reviews its merge commit by name and counts its needs
  and its red tests. Each round records the stories it covered (`stages.gate-r<k>.stories`), as
  1.0's rounds do; that list is what makes them covered when the increment closes.
- **A merge is never measured without its record.** 1.0 knows a wave's members from the plan, so a
  member whose merge has landed and whose record has not holds the gate: it measures nothing and
  answers `pending` (`V/gates/gate_wave.py::_pending`, line 705). 1.1 derives the members from the
  records, so it must find such a merge itself, in every delivery mode and in a single clone, or
  the story would be read as a hand commit and its security and UI lenses, its deferred findings
  and its red tests would not be counted. Three worlds make one (review: nothing weaker; review:
  against the code): the host answered `queued` and merged later; a person merged a story that
  ended `awaiting_merge`; a worker was killed between `local.move_branch` and the record. The rule:
  after the round's head is read, the `increment` survey and every round look for a story of the
  cycle that is not descoped, whose merge the span holds and whose closure holds no `merged_sha`,
  by two tests.
  (a) **The trailer**: a commit of the span whose message carries the `Factory-Story` trailer of
  such a story (`V/delivery/local.py::TRAILER`; the local merge writes it, line 251, and the
  delivery hands it to the host's merge, `pr.py` line 607). A local read. (b) **The host**: for
  each story that is at the merge by its own records (its remembered answer is `queued`, or its
  `merge.<story>` decision is open, or that decision was approved and no merge is recorded since),
  the question the delivery itself asks first: `host.find(run, repo, <the story's branch>, <the
  target>)` (`V/delivery/host.py`, line 393; `pr.py::_opened` asks it at line 485), made here
  through `host.plain_run`, the runner for a caller outside a job, as
  `V/state/adoption.py::_pull_facts` already asks it from a survey in 1.0. A pull request of the
  story's branch whose state is `merged` and whose `merged` commit is the round's head or an
  ancestor of it names the story. (`host.read`, which `host.merge` calls, would need the pull
  request's number; the closure holds its link, `delivery.pr`, and `find` needs neither.) It is
  asked only here, never by the status. While either test names a story, or the host cannot be
  asked, the answer is `pending`: it names each story and who holds it, nothing is measured, and
  the run waits inside its gate loop and asks again (4.10). A story the host has not merged is not
  in the span, and the measure goes on without it.
  **A descoped story is skipped by both tests** (revision 3). Its merge, should one stand in the
  span, is a hand commit of the span (3.3), as in 1.0, whose wave gate measures a wave without a
  descoped member. Named in `unrecorded` it would be at the merge by the fourth sign and yet be
  listed nowhere: row 2 of the frontier fits it first, and the delivery refuses a story its merge
  decision descoped (`V/delivery/governed.py`, line 82; `checks.descope_refusal`). No batch could
  take it, and the measure would answer `pending` up to its bound and again in every new run. A
  story descoped after a measure named it leaves `unrecorded` at the measure's next ask. The
  window is narrow: 1.0's descope closes the story's pull request first and keeps the story when
  it cannot (`V/state/surveys/units.py::descope`), so such a merge comes from a race between that
  close and a host's queue, or from a person's hand.
  **The wait has one bound, at the survey as at the gate** (revision 3): `limits.gate_minutes`.
  At the gate the script keeps it (4.10). At the survey the script cannot: a survey that answers
  `pending` is asked again by the clerk itself, under the prelude's relay rule, which repeats
  "until it does not" (`R/next/workflow-lib/prelude.js`, line 4401) and has no bound of its own.
  1.0 needs none there: where I read it, a survey's `pending` is the pending output of a job
  (`V/state/surveys/steps.py`, line 381), and the job layer ends a job that runs longer than
  `limits.gate_minutes` (`V/gates/jobs.py`, lines 624 and 686). A merge without its record is no
  job. So the tool keeps the bound: once `limits.gate_minutes` have passed since the run began
  (the run record's `start`; the survey's first call began the run), the survey no longer answers
  `pending` for a merge without its record. It answers exit 0 with its run, takes no fix story,
  and `config.frame.pending` still names the stories. The script reads a filled `pending` in an
  answer that is not `pending` as the end of the wait: it starts no fix story, asks no gate and
  ends the run `partial` through its checkpoint, with the sentence the gate's wait ends on
  (4.10). The increment stays open with its `unrecorded` list, the scope is free, and a later
  `increment` run takes the increment up with a wait of its own. Without this bound a measuring
  run with no batch beside it (the first slice of the build plan, where the frame is exclusive)
  would ask until its agent's own limits ended it.
- **What the measure found is recorded, and it is taken in every state** (revision 2). The stories
  the two tests named are written to the increment's closure as `unrecorded`
  (`[{story, sha, by}]`; `by` is `trailer` or `host`), by the measuring run, whenever the set
  changes, and emptied when none is left; with team use the closure is pushed at that write, by
  the form a round uses (4.7). A story named there is at the merge (2.4), so the frontier, which
  reads records alone, lists it `ready` whatever the integration state and whatever the unmeasured
  count, and the next batch takes it before any other story. That batch's `story` child runs the
  story's delivery, which adopts the merge (`pr.py::_opened` and `_adopted`; in local mode
  `deliver.py::_adopt`, from the intent file), and the measure's next ask finds the story a
  member. This is 1.0's own path, "the next delivery asks the host again and adopts the merge"
  (`V/delivery/pr.py`, lines 616 to 619; `checks.py::queued` says the same), with the next batch
  where 1.0 has the next wave run. Revision
  1 named the same path and left two holds standing in it. At the bound, which 10.1 calls the
  steady state, the place of a story that had answered `queued` was given to another story while
  it was `merging`, so that it then read `held_integration` (`unmeasured`); under `red`, a story
  that depends on unmeasured work was held. Either way the record could not be written, no
  increment could be cut or closed, and only a closed increment lowers the count: the build stood
  still. Now a story stays in the count from the moment it is at the merge, so its place is not
  given away, and rows 8 to 11 of the frontier are not judged for it. Who is named as the holder
  in the `pending` answer: the live run that still holds the story (its own delivery is under
  way, seconds); the open decision, when `merge.<story>` or the story's own decision waits on a
  person (the person's act comes first, as in 1.0); with team use the clone that holds its claim
  (6.3); and otherwise "the next batch takes it".
- **One open increment a target** (a member's target at a hub). A second is never cut while one is
  open: what lands meanwhile joins the open one's span at its next round, or the next increment.
- **The id** is `I-NNN`, three digits, per cycle (`I-001` to `I-999`; a thousandth is refused with
  "split the cycle"). At a hub the subject is `I-NNN.<repo>`. The id is allocated at the cut: the
  next number above the cycle's highest increment closure, chosen and written under `flush.lock` in
  one step. It is atomic inside a clone because one `increment` run at a time holds the target's
  increment scope (2.9), and across clones because that run holds the `cycle` claim and has synced
  first (section 6). It is the subject of the seed, the rounds, the verdict, the evidence, the
  decisions, the fix stories' origin and the hand-commit span, as the wave id is in 1.0.
- **When the measure is due** (`V/state/increments.py::due(root, cycle, repo, asker=None)`, one
  function for the route and the survey's precondition; records alone). With an increment open: no
  `increment` run **but the asker's own** is live, no fix story of it is in flight in a run that
  is not the asker's, and the state is not `held` (3.5). The asker is the one of 2.4: the survey's
  precondition passes the calling clerk's launch, and a run whose record carries that launch is
  the asker's own; the route passes none. Revision 1 gave `due` no asker, and preconditions run
  before `begin` (`V/state/surveys/__init__.py`, the step list): so when the survey of an open
  increment answered `pending` (a re-measure of a fix story, a merge without its record, or with
  team use a busy `sync.lock`) and the same clerk asked again, the run its own first call had
  begun made the measure "not due", the second call was refused, and the first run stayed live
  with the increment scope until it was marked `suspect` (the confirmation's C1-3). With none open: at
  least `limits.measure_after` stories (default 4) are delivered and not covered; or at least one
  is, and nothing is in flight or nothing is ready (the tail; a readiness chore that has landed,
  2.3; and the moment the bound of 3.7 stops admissions). This is "after each batch of landings":
  measures follow one another while stories land, each covering what landed during the one before.
- **The cut** is the `increment` survey's act. Under `deliver.lock`, held for the read only (so no
  delivery of this clone stands between "the target moved" and "the merge is recorded"), it reads
  the target head, allocates the id and writes the closure with `state: open`, `delivery.base` and
  `delivery.branch`. With an increment already open the survey takes that one up: nothing is cut.
  The stop for a merge without its record is asked **after** the cut (revision 2; revision 1
  asked it before and cut nothing): the closure must stand for `unrecorded` to be written in it.
  An increment that is open with no round is `gating` (3.5), which holds nothing back; the cut
  measures nothing, so nothing is measured with a story hidden.

### 3.2 On which head, in which tree, under which lock

- **One named commit a round.** Each round reads the target head once (`worktrees.target_head`), keys
  its job by that commit and writes it as the round's `sha`. There is no measurement of a moving
  branch, as in 1.0.
- **A tree of its own.** In 1.0 the gate's worker holds `deliver.lock` for the whole measurement and
  the reviewers then read `.worktrees/_integration`, which stands still because nothing is delivered
  during a wave's gate. Under rolling, stories land while the measure runs: a held lock would make
  every delivery wait (a delivery waits 900 seconds at most, a gate may run 60 minutes), and the
  next delivery would move the tree under the reviewers. So the increment is measured and reviewed
  in a detached worktree of its own, `.worktrees/_increment` (at a hub `_increment/<repo>`), forced
  to the round's commit. The pattern is in 1.0: `worktrees.detached` and the checks' own trees
  (`treejob.OWN`). The delivery keeps `.worktrees/_integration` and `deliver.lock` to itself (and
  to `verify`, `release` and the sweep, which run when no story lands).
- **The lock of that tree** is `.factory/local/increment.lock`. The worker holds it from before the
  tree is forced to its last write, as 1.0's worker holds `deliver.lock`. The proof that the tree is
  the tool's before any reset is the same function with the tree's path
  (`gate_wave.integration_is_ours`). A delivery never touches this tree, so a delivery never
  interleaves with a measurement and the reviewed tree stands still for the whole round: both of
  1.0's guarantees hold, each more strongly than by a shared lock.
- **Walls.** `V/project.py::classify_worktree` answers kind `integration` for `_increment` as it
  does for `_integration`, so every hook rule that judges a call by its place treats the two alike:
  no agent writes there, and a reviewer's finding is grounded there (`worktrees.unit_tree`).
- **A started product** (`vsdd env start --subject <I> --head <sha>`, for the holdout evaluators and
  the UI reviewer) runs from this tree under `increment.lock`.

### 3.3 What a round measures

Unchanged from 1.0's wave gate but for the subject and the tree.

- **The check table** (`gate_wave.CHECKS`, renamed with the module, 4.5): `suite`, `lint`, `build`
  (one fix group, `integration`), `mutation` over the modules the span touched, `fidelity`, `ui`,
  `flags`. Each check's due rule reads the increment's range and members where it read the wave's.
  Every command comes from `[commands]`.
- **Only what is new fails.** The reference is the suite's report at the increment's base; a
  baseline that cannot be applied fails loud. Unchanged (`_prime_baseline`, `_suite_baseline`).
- **Hand commits.** `gate_wave.hand_of` lists the commits of the span that no delivery record holds,
  from the same start as the span; a rewritten or unmeasurable history refuses the gate. Each is an
  item a reviewer must account for. Unchanged. A story's merge is never among them: 3.1's stop
  answers `pending` before a merge without its record can be listed as one. The one exception is
  1.0's own (revision 3): the merge of a story that was descoped, should one stand in the span,
  is listed, because 3.1's tests skip a descoped story. The merge-back of a
  hotfix onto the integration branch is one (7.1).
- **The reviews, at the gate's commit.** After a passed measurement, in one `parallel()`: the
  adversary (method `review-increment`, 1.0's `review-wave` renamed: "where the stories meet"); the
  security reviewer when a member is critical, high or flagged security (`needs.security`); the UI
  reviewer when a member has `ui`; one holdout evaluator a batch of the sample. They are given the
  increment's tree, the range, the members with the findings their story reviews deferred (each
  member's unit carries them, as in 1.0), the diff patch and the claims. A reviewer whose
  `reviewed_sha` is not the gate's commit measured nothing.
- **The suite's own tests.** The tests counted as the increment's own, for the baseline's
  comparison, are the union of its members' red tests, as 1.0 builds them from a wave's members
  (`gate_wave._own_of`, lines 1941 to 1953 (review: nothing weaker)). A late member's are among them.
- **What a later pass reviews.** In 1.0 a later pass is given "the fix commits only": nothing else
  lands during a wave's gate. In 1.1 other stories may have landed between two rounds, and they are
  in the increment's span. So a reviewer that reviewed the pass before is given the whole of what
  landed since the commit it reviewed last (`<reviewed>...<sha>`): the fix stories and every other
  story merged in between, by id, and the hand commits. **A reviewer that did not review the pass
  before is given the whole span.** That is the first pass of a new run, as a wave run started again
  in 1.0; and it is a lens that only now became due, because a `critical`, `high`, `security` or
  `ui` story joined the span between two rounds. The lenses a pass needs are those of **every member
  of the span**, not of the newcomers, so a lens 1.0 runs "over the stories together" reads the
  newcomer with the stories it meets. Together the passes cover every commit of the span, each
  lens from the span's base.
- **The hidden scenarios.** The plan gate assigns each scenario to a wave of the view: the first by
  which every contract it cites is cited by a story (`schedule.scenario_assignment`, unchanged;
  `P-SCEN` judges it). 1.0 evaluates the scenario at that wave's gate, which measures only when
  every story of the wave is delivered: so after **every** story of that wave and the waves before
  it that cites one of its contracts. 1.1 keeps that moment. The **citers** of a scenario are the
  plan members that the view places in its assigned wave or an earlier one and that cite one of
  its contracts. A scenario is **due** in a round when every citer is delivered or descoped, each
  delivered one covered or a member of the round, and at least one is a member of the round (it
  fell due in this increment). A scenario with no citer is due in the cycle's first increment. So
  a scenario is never evaluated with only the first of several citing stories in place, which a
  rule of "one delivered citer a contract" would allow. And one thing more than 1.0: a
  **must-pass** scenario is evaluated again in every later increment one of whose members cites one
  of its contracts, a fix story or a story of a later wave of the view included. The seed is the
  first 16 hex of SHA-256 of the increment id, a newline and the head; must-pass scenarios are
  never rotated out; the others are sampled at `holdout.rotation`, in batches of `holdout.batch`;
  no batch is drawn only when an earlier passed round of this increment scored the whole sample and
  no source file changed since. The results of planning still carry counts and never an id. Each
  scenario is evaluated over at least the stories 1.0 evaluates it over. The release gate is not
  leaned on for any of this (3.8, OD-10).
- **Convergence** at the perimeter `increment` (1.0's `wave` row renamed): reach `unit` and
  `integration`; `convergence.rounds` rounds counted across runs, one more after arbitration; a
  person's `direct` buys one pass; the arbiter dismisses only a disputed finding that is neither
  critical nor security; a walled finding is never dismissed and never shown to an agent denied
  holdout. `converge()` is unchanged, and the tool rebuilds the verdict from the stored records as
  it does for a wave (`V/state/verdicts.py::_rebuild`: the loops of every run, the cap counted
  across them).

### 3.4 What it writes

- **The evidence record**, one a gate and commit, local: `.factory/local/evidence/<I>/increment.<sha12>.json`
  with the log and the report beside it. The fields are 1.0's. A pass is served only while the check
  table is today's; a failure never.
- **The round**, in the increment's closure `cycles/<cycle>/units/increment.<I-NNN>.json` (tracked):
  `stages.gate-r<k>` with `state`, `sha`, `at`, `run`, `round`, `stories`, `failed`, `needs`, the cut
  findings of a failed round (the repro kept to 512 characters), `holdout` and `batches`. One closure
  an increment, so the closure cap of 16,000 bytes bounds one increment's rounds (about 36), not a
  cycle's. The trim is unchanged.
- **At the close**: `state: closed`, `closed`, the verdict; the increment's evidence is dropped; the
  holdout evaluation is written under the unit key `increment.<I>`.
- **Fix stories** (3.6) and, at the cap, the decision `finding.<I>@<cycle>`.

### 3.5 While it is red: what is held back and what goes on

(Decision OD-2; written under the recommendation.)

`V/state/increments.py::state(root, cycle, repo)` answers one of four words, derived from records:

| State | When |
|---|---|
| `clear` | no increment is open |
| `gating` | an increment is open and nothing is known to be wrong: its last recorded round, if any, passed; no fix story of it is open; no decision on it is open |
| `red` | an increment is open and its last recorded round failed, or a fix story of it is neither delivered nor descoped; and the state is not `held` |
| `held` | a decision on the open increment is open (`finding.<I>`, `blocked.<I>`, `spec-gap.<I>`: the cap was reached and a person is asked), **or a fix story of the open increment waits on a person** (its own blocking decision is open) |

What each state does to an admission (2.5 has the base). In every state the unmeasured bound of 3.7
applies to every story that would be added to the count: not to the open increment's own fix
stories, which are not counted, and not to a story at the merge, which is counted already (2.4).

| State | A story whose predecessors are all covered | A story with a predecessor delivered and not covered | A fix story of the open increment | Stories already in flight, or at the merge |
|---|---|---|---|---|
| `clear`, `gating` | admitted, cut from `G` | admitted, cut from the merge of its last predecessor | — (none is open) | go on, and land |
| `red` | admitted, cut from `G` | held: "depends on <id>, which landed after <G>, and <I> is red" | admitted, cut from the target head | go on, and land; a story at the merge is taken again for its delivery |
| `held` | held | held | one that exists goes on when its own decision is settled; none is filed until the increment's decision is settled | go on, and land; a story at the merge is taken again for its delivery |

The rule in words. "Depends on what is red" has an exact meaning the tool can compute from records:
a story depends on what is red when a predecessor of it is delivered and not covered. Such a story
cannot be cut from the last head that passed and converged, so it waits. Every other story is cut
from that head, in every state. So nothing new is built on a head that failed its measure, which is
1.0's wall in its own words; only that head's fix stories are, as in 1.0. And a story that starts
while a measure is red starts from a tree whose suite passed, so its own red and green gates measure
the story and not somebody else's failure.

`held` is 1.0's full stop at the two places where 1.0 has it. At the cap the tool has used its
automatic rounds and asks a person. And when a fix story of the measure waits on a person, 1.0's
wave run ends `blocked` on it and no later wave starts; the first draft of this design left that
state `red`, so the build went on admitting for as long as the person took. In both cases no planned
story is admitted until the decision is settled.

What the rule does not stop: a story in flight when the state turns red still lands, and so does a
story admitted from `G` while it is red. Their merges join the open increment's span and are
measured by its next round. A story at the merge is one of them: the batch that takes it again
only finishes a delivery that began before (2.4). **Their number is bounded in every state**: the
stories delivered and not covered, together with the stories in flight and at the merge, never
exceed `limits.unmeasured_stories` (3.7),
whatever the state and however long a person takes. So no more than 1.0's one wave of stories ever
stands between two converged measures. Section 12 (R2) names the cost, and OD-2 gives the stricter
way.

### 3.6 Fix stories: how they are filed and how they enter the ready set

- **Filed by the tool, once.** A failed round: `fixstories.fix_units`, one story of kind `fix` a fix
  group, `priority: P0`, the `source` the first finding's key verbatim, found again by its source and
  never written twice. A review finding: `vsdd story new-fix --increment <I> --round <k> --run <run>`,
  one finding one story. The origin in the title is `increment:<I>:r<k>`. On a team the id is minted
  inside a sync (T-MINT), as in 1.0.
- **Admitted by the tool under the measuring run**, with `admitted_by` the run id (1.0's meaning).
  The tool takes the story's lock entry for that run, then admits; no script computes anything.
- **They are in the ready set from that moment**: a fix story is a story of the cycle with
  `admitted_by`, `P0`, first in the frontier's order. The measuring run is its first taker: it runs
  its fix stories as `story` children at once, inside its own loop, as 1.0's wave run does, and
  measures again when they are delivered. If the measuring run ends or dies first, its fix stories
  are free like any story: the next batch takes them first, and the measure is due again when none
  of them is in flight.
- **Tied to the measure that raised it.** "The fix stories of increment I" are the stories admitted
  by a run of `increment` with subject `I`, or, where that run's record does not stand in this
  clone, by a run a recorded round of I's closure names: 1.0's reading for a wave
  (`surveys/wave.py::_own_fix_stories`, `_ghost_of_this_wave`), kept. An open fix story holds its
  increment's close (3.7) and makes the state `red`.
- **Claims are verified as in 1.0.** Inside one run, the script claims each open finding fixed with
  the delivered fix story's `merged_sha` and the next pass checks the claims. Across runs nothing
  needs to be carried: a new run's first pass reviews the whole span afresh, and a finding still
  there is raised again. The cap counts every round of every run.
- **No measure, and no admission, while a fix story waits on a person**: the `increment` run ends
  `blocked` with that decision, the state is `held` (3.5), and the measure is not due until it is
  settled (1.0's rule, kept whole: in 1.0 no later wave starts either).
- **A fix story's file is never a plan member.** `fixstories._one` writes the file
  (`_write_story`) and then admits it (lines 81 to 85); a kill, a busy claim or a refused admission
  between the two leaves a story file of the cycle with no closure. The plan's members are the ids
  stored when the plan was scheduled (4.13), so that file changes no digest and stalls no survey:
  it is `unplanned` until the next `increment` run finds it again by its `source` and admits it
  (`_undelivered_with_source`, unchanged). A plan run does not schedule a story file that carries a
  `source`: it stays the increment's own.

### 3.7 The close, the bound, and what lets `verify` start

- **An increment closes** (`V/state/surveys/increment.py::close_rule`) when: every fix story of it is
  delivered at or before the commit of its last passed round, or descoped; its last recorded round
  passed; and the tool's verdict for it is `converged` at that round's commit. 1.0 also asks that
  the commit be the integration head at that moment. 1.1 cannot ask that of a branch that keeps
  moving, and does not need to: what lands after that commit is not in this increment; it is in the
  next one, whose base is this commit.
- **The bound on unmeasured work.** What 1.0 does, said exactly. With team use off, a planned story
  starts from the head the wave before converged at: its base holds no unmeasured story. With team
  use on, a later part of a wave is cut from a head that holds its own wave's earlier deliveries
  (`row_team_claims.the_batch`). And between two converged measures at most one wave lands: fewer
  than `limits.stories_per_wave_run` (24) stories and their fix stories. 1.1 keeps both. The base:
  2.5 (a story starts from unmeasured work only when it depends on it). The count: a story that is
  not a fix story of the open increment is admitted only while the **unmeasured count** is below
  `limits.unmeasured_stories` (default 24, the same number). The unmeasured count (revision 2) is
  a number of stories of the cycle on the target, each counted once: the stories delivered and not
  covered; the stories in flight (a live story entry of this clone; on a team also a story another
  clone has claimed, as of the survey's opening sync); and the stories **at the merge** (2.4),
  which revision 1 left out, so that a story that had answered `queued` gave its place to another.
  The fix stories of the open increment are not counted. The bound holds a story that would be
  **added** to the count; a story that is in it already (a story at the merge; a story the asking
  run holds) is never held by it. It is judged when the batch is chosen and again, whole, under
  the file lock when the batch is taken, with the record parts read under that lock (2.7). A
  landing, and a story that goes to the merge, move a story from one part of the count to another
  and leave the sum. The sum falls when an increment closes; it also falls when a story in flight
  is given back undelivered and not at the merge (it blocked, or its run died): that story is no
  unmeasured work until a run takes it again, and then it needs a place. So at no moment, in no
  state, are more than `limits.unmeasured_stories` stories landed and unmeasured, no span holds
  more than that many besides its own fix stories, and no base holds more unmeasured stories than
  that less one. Two cases stand outside that sentence, and both are said here. On a team two
  clones that admit at the same moment each count the other's claims as of their own sync, so the
  sum can pass the bound by at most one batch; the next survey of either sees it. And a merge that
  left no record at all (in pull-request mode, a worker killed between the host's merge and the
  record; no `queued` answer, no decision and no intent file stand for it) is counted from the
  moment a measure names it in `unrecorded` (3.1); until then the count is short by that story.
- **`verify` starts** only when: the plan is closed; every plan member and every story a run
  admitted in the cycle is delivered or descoped; no increment is open; and no delivered story of
  the cycle is uncovered. With the fourth clause no landing follows the last measure, and a story
  whose record arrived late has been measured as a member (3.1). Two things after the last
  increment are the release perimeter's, as in 1.0, and are not counted by the fourth clause: hand
  commits, and the fix stories a `verify` run admitted. `verify` takes the branch exclusively, so
  no batch runs beside it.
- **At a hub** the `integrate` stage is due when an increment of the cycle is closed or the
  verification readiness holds (1.0: "a wave of the cycle is closed").

### 3.8 Nothing 1.0's wave gate measures escapes

| What 1.0 measures at a wave gate | Where 1.1 measures it |
|---|---|
| build, suite and lint on the merged head, only-new against the baseline | every round of every increment; the same three check objects; the increment's own tests are its members' red tests |
| mutation over the modules the range touched | the same check over the increment's range |
| clone fidelity; the UI check | the same checks; due when the increment's members ask |
| the flags check | the same check; the flags whole-tree forms run at the gate `increment` where they ran at `wave` (4.17) |
| hand commits in the range, each read by a reviewer | the same listing over the increment's span; a noted refusal still becomes the run's `blocked` decision (4.17) |
| nothing measured while a member's merge is not recorded (`_pending`); the next wave run admits that member with no hold and its delivery adopts the merge | 3.1's stop, in every mode: `pending` while the span holds a story's merge without its record; the story is at the merge, stays in the count, and the next batch takes it in every state (2.4) |
| the review where stories meet (scope `integration`), and the story reviews' deferred findings | the adversary's review of every increment, each pass covering what landed since the pass before |
| the security and UI lenses over the stories together | the same lenses, due by every member of the span; a lens that joins at a later pass reads the whole span |
| the hidden scenarios whose contracts are built, after every story of their wave | in the round where the last of the same stories lands (3.3); the same sample rule; a must-pass scenario again wherever a later member cites its contracts |
| convergence, the cap, the arbiter, the person's decision | unchanged, per increment |
| a planned story starts from a head that passed and converged (team use off) | `G` for every story whose predecessors are covered; the readiness chores covered first (2.3, 2.5) |
| at most one wave of stories between two converged measures | the unmeasured count, in every state (3.7): the same number |
| nothing built on a failed head; nothing later started while a fix story waits on a person | 3.5 (`red`, `held`) |
| every landing measured before `verify` | every delivered story is covered before `verify` (3.7) |

What 1.1 allows that 1.0 does not, said as plainly: a story that depends on a story which has landed
and is not yet measured may start, from that story's merge. 1.0 would have made it wait for the
wave's gate. That start is the gain the owner asked for; its exposure is risk R3 and decision OD-9.

Two things are said plainly because they differ from a reading of 1.0 that would assume more:

- The host's CI in pull-request mode stays a row of the delivery. It is no evidence of the merged
  head: the tool does not know what the host ran, or against which state of the target.
- The release gate's hidden-scenario sample. `gate_release._rotation` (line 834) calls the wave
  gate's rotation with the cycle id where the wave id stands, and `schedule.wave_scenarios` answers
  the scenarios of the key it is given from a map keyed by wave ids. I read the three functions and
  reach the gates map's reading: in 1.0 as built the release sample is empty unless a wave is named
  as the cycle is (I infer; not run). 1.1 does not lean on the release gate for any scenario: each is
  evaluated at its increment, over every story 1.0 evaluates it over (3.3). What the release gate's
  own sample is in 1.1 is decision OD-10; its way (a) would add a second look and is not what makes
  the first one complete.

## 4. Every place of 1.0 that changes

Each table names the place in 1.0 and what it becomes in 1.1. "(map)" marks a place I did not read
myself; "(review)" a place a reviewer of round 1 read and I did not. The tables are not the whole
list by themselves: 4.17 names every file of `V/` that holds the word `wave` as a key and every
reader of the lock table, and says for each where it is treated. A place that is in neither is found
by the searches 4.17 gives, which the build runs again and which fail on a hit that is not listed.

### 4.1 The schedule and the plan gate

| Place in 1.0 | What it becomes |
|---|---|
| `V/gates/schedule.py::layer` (line 31) | Unchanged, pure. Its one caller for new plans is `view`. |
| `schedule.py` (new) `predecessors(rows, sid, legacy=None)` | The declared dependencies, the readiness chores' order, and for a legacy plan the wave order (2.3). Pure. `_dependencies_met` and `_of_method` are its parts. |
| `schedule.py` (new) `view(rows, limit)` | `layer(rows, fixed={}, done=<delivered in earlier cycles>, limit=limit)`: the waves a person reads (2.6). |
| `schedule.py` (new) `chain(rows)` | The longest path over `predecessors`: its length and its stories. |
| `schedule.py::layer_now` (line 148), `_wave_fixed` (line 197) | Removed for new plans (nothing is fixed, nothing moves). Kept, unchanged, behind the legacy reader of section 9, which only reads the stored map and never layers again. |
| `schedule.py::work` (line 448) | Measures the baseline, computes `view`, judges the plan gate over it (`gate_plan.evaluate(..., for_schedule=True, waves=view)`), and on a pass stores the witness. The order of steps and the kill point are 1.0's. |
| `schedule.py::_store_waves` (line 513) | Becomes `_store_schedule`: inside `closure_update` it computes the plan digest again and refuses `plan_moved` if it changed, computes the view again and refuses `plan_moved` if it is not the judged one, then writes `record["schedule"] = {digest, members, order, baseline, at}` (4.13). `members` is the ids the job judged: the story files of the cycle that are not dropped and carry no `source` (a fix story the tool filed is never a plan member, 3.6). It writes no `waves`. What is stored is still what the gate judged. |
| `schedule.py::scenario_assignment`, `wave_scenarios` (lines 321, 362) | `scenario_assignment` is unchanged and serves `P-SCEN` on the view. `wave_scenarios` is replaced, for the gates, by `scenarios_due(root, cycle, members, covered)`: the scenarios whose citers (by `scenario_assignment` over the view) are all delivered or descoped, each delivered one covered or a member, with at least one a member; and the must-pass scenarios a member cites again (3.3). |
| `schedule.py::move_stories`, `_following_wave` (lines 375, 406) | Removed. No story is moved: a story that waits on a person is simply not ready. The key `moved` stays readable in a legacy closure. |
| `schedule.py::estimate` (line 121) | Unchanged: "3 a wave" counts the view's waves. |
| `V/gates/cmd_plan_schedule.py::_measure` | Unchanged syntax and refusals (`not_standard`). `metrics.waves` is the view as a map; `metrics.chain` is new; `metrics.scheduled` is true when the gate passed and the witness is stored. |
| `V/gates/gate_plan.py::_p_waves` (line 903) (map schedule-and-plan) | `P-WAVES` keeps its id and now means "the schedule stands": the stored `schedule.order` equals the order digest of the stored members now (`P-WAVES:stale`, "run vsdd plan schedule again"), and the plan layers (`P-WAVES:layers`). For a legacy plan it passes while `waves` is not empty, which is what 1.0's survey asks. |
| `gate_plan.py::_p_scen`, `_wave_self_sufficient` (lines 947, 974) (map) | Unchanged, on the view (on the stored map for a legacy plan). The finding still reaches the product-owner only; results carry counts, never an id. |
| `gate_plan.py::_p_graph` (line 610) (map) | Gains `P-GRAPH:descoped`: a `depends_on` names a story of the cycle that is descoped (owner `story-writer`; decision OD-6). Ring and dangling are unchanged. |
| `gate_plan.py::_p_order` (line 282) (map) | Unchanged for `--story` on a fast route. The same order now also holds on every route through `predecessors`. |
| `gate_plan.py` (new row) `P-MODULES` | Each name in a story's `modules` is a module of the module map, where a map exists (`P-MODULES:unknown`); a plan member of kind `feature`, `port` or `facade` that is **not yet delivered** names at least one (`P-MODULES:none`; decision OD-7). A delivered member is not asked: its file is not edited again (9.2). |
| `gate_plan.py::estimate_of`, `_count_waves` (lines 1263, 1286) (map) | Read `view` in place of a private layering. |
| `P/workflows/plan.js` `measure()`, the review task, the summary (map) | `measure()` is unchanged (it still requires `metrics.waves` as a map). The review task's last line becomes "Waves as scheduled (a view: a wave holds no story back): ..." and adds "Longest chain: <n> stories". The summary becomes "The plan is scheduled and reviewed. N stories, longest chain K, M waves in the view, about A agents." |

### 4.2 The frontier (new) and the admission

| Place | What it is in 1.1 |
|---|---|
| `V/state/frontier.py` (new) | `state_of(root, cycle, story, asker=None)`, `standing`, `at_the_merge`, `base_for`, `width`, `batch` (2.4, 2.5, 2.8). The one home of "is this story ready, and if not, why". `state_of`, `standing`, `at_the_merge` and `batch` read records alone (the intent file of a delivery is one of them: `.factory/local/delivery/<story>.json`, read through `V/delivery/local.py::read_intent`). `base_for` returns stored commits (`G`, a predecessor's `merged_sha`, a recorded base) and asks git only for a fix story's target head; it is called by `vsdd frontier`, a survey and an admission, never by `standing`, so the status and the route ask no git. |
| `V/state/increments.py` (new) | `listing(root, cycle, repo)` (the increment closures in id order, and for a continued 1.0 cycle its closed wave closures before them); `open_one`; `covered_head`; `covered` and `uncovered` (by the rounds' `stories`; 3.1); `fix_stories`; `state`; `due(root, cycle, repo, asker=None)` (3.1); `named(root, cycle, repo)`, the stories the open increment's closure lists in `unrecorded`; all from records. `members(root, cycle, increment, head)` and `unrecorded(root, cycle, increment, head)` (3.1's two tests) ask git and, for the second, the host (`host.find` through `host.plain_run`): they are called by the `increment` survey and the gate only, and the caller stores what `unrecorded` answered in the closure when it differs from what stands there. |
| `V/state/admission.py::admissible` (line 36) | Answers from `frontier.state_of(..., asker)`: true for `ready`, otherwise false with the state's words. The "open wave" clause is gone. A closure that carries `admitted_by` no longer answers true by itself: the story must also be free or the asker's own, and its predecessors met. |
| `admission.py::open_wave`, `_wave_closed` (lines 72, 61) | Removed. No reader needs "the first wave that is not closed". |
| `admission.py::admit` (line 88) | The nine steps of 2.7. Changed: the holder test (step 3), the readiness check asked with the run as the asker (step 5, new), the base (step 7, by `frontier.base_for`, with the ancestry check limited to predecessors of the story's own site), the forward re-cut of a story that is not begun and whose worktree is clean, and the `admitted_by` test moved inside the closure's write. |
| `admission.py::require_story` (line 227) | Adds: the run holds the story (`locks.holds_story`), else `not_holder`. |
| `admission.py::record_base` (line 211) | Unchanged: the one writer. |

### 4.3 The surveys and their preconditions

| Place in 1.0 | What it becomes |
|---|---|
| `V/state/surveys/wave.py` (the `wave` frame) | Retired. Two frames take its place. |
| `V/state/surveys/deliver.py` (new frame `deliver`) | A rolling frame. Preconditions: `spec_approved`, `plan_ready`, `schedule_stands`, `no_legacy_run` (9.1), `commands_configured`, `story_takeable`; they are judged with the caller's launch as the asker, so the same clerk's second call is not refused by its first (2.9). Steps after `begin`: the upkeep (descope each story whose blocking decision is stored `rejected` and that nobody holds, 7.7; close the closure of each story that was delivered and never settled, 4.8; open the `blocked` decision of each stalled story, 7.7); take the batch's story locks (a run that came back keeps what it holds and takes no more); with team use the claim row; admit each held story (`admit_units`); the re-measure (a `pending` answer is exit 0 and the same command again, which gives the same run and the same stories back); the units. A run that holds no story after the take and whose upkeep changed nothing is ended by the survey and keeps no run (2.8). It has no unit closure and no decision of its own. Its close: every story of the run is delivered or descoped. Its answer carries `config.frame = {repo, batch, took_over, elsewhere, held, waiting}` and `limits.stories_per_run` set to the number of units. |
| `V/state/surveys/increment.py` (new frame `increment`) | A rolling frame that also holds the target's increment scope. Preconditions: `spec_approved`, `plan_ready`, `schedule_stands`, `no_legacy_run`, `commands_configured`, `increment_due`; they are judged with the caller's launch as the asker, as the `deliver` frame's are, so the same clerk's second call is not refused by the run its first call began (3.1). `survey_request`: the open increment, else the cut. Then 3.1's stop: when a merge stands without its record the stories are stored in the closure's `unrecorded` and the answer is `pending` (exit 0, the same command again), for at most `limits.gate_minutes` since the run began; after that the survey answers with its run, no fix story taken and `pending` still filled, and the script ends the run `partial` (3.1, revision 3). `units`: the increment's open fix stories, each locked and admitted into this run, as many as fit `limits.batch_agents` by width. `frame_config`: `{increment, repo, fix_stories, pending}` (`pending`: each story whose merge stands without its record, with its holder) with `_own_fix_stories` and `_ghost_of_this_wave` kept under the new names. `close_rule` (3.7). `checkpoint_closure`: the verdict, the evidence drop. Counters `rounds_used` and `waived` as for a wave (`row_stages._counters_row`); for an increment that continues a 1.0 wave they count that wave's too (9.1). |
| `V/state/surveys/story.py` (the standalone story) (map survey-and-admission) | Becomes a rolling frame: a shared entry on the branch and the story's own lock entry. Its row `story_admitted` reads `frontier.state_of` with the caller's launch as the asker and says the state's words. `dependencies_delivered` stays. It may run beside batches. The same command typed again in the same session ends the first run and resumes the story, as in 1.0 (2.9). |
| `V/state/surveys/units.py::cycle_units` (line 21) | The `wave` branch is replaced by two: for `deliver`, the stories this run holds after the take; for `increment`, the open increment's own open fix stories. No rolling frame reaches the last branch ("the story closures with `admitted_by`, no `merged_sha` and no descope"), which for an `increment` run would answer every admitted story of the cycle, the ones other live batches are building included (review: buildable). That branch is unchanged and serves the exclusive frames only. |
| `units.py::admit_units` (line 109) | Unchanged in order (claim state, descope of a rejected story, adoption, `admit`, hand-commit note, re-measure, unit). Added: an `AdmissionError("not_ready")` is no fault: the story is listed as a unit that does not start (`blocked: {kind: "waiting", decision: "", open: true}`) and not admitted, as a `free` story is listed in 1.0. Every parent script already skips a unit whose `blocked.open` is true (`wave.js` 4798, `feature.js` 4969, `verify.js` 4889, `maintain.js` 4848, `multi.js` 4732). |
| `units.py::descope` (line 225) | Unchanged: the parent's act, under its lock, with its proofs. `deliver` is a parent frame. |
| `V/state/preconditions.py::_row_baseline_check` (line 218) | Becomes `schedule_stands`: the plan closure carries `schedule` and its `order` equals the order digest, computed now, of the stories `schedule.members` lists; for a legacy plan, `waves` is not empty. A story file that is no member (a fix story written and not yet admitted, a story a person added) never moves the digest. |
| `preconditions.py::_row_earlier_waves_closed` (line 234) | Removed. This is the row that makes one slow story hold everything behind its wave. |
| `preconditions.py::_row_story_admitted` (line 168) | Reads `frontier.state_of`. |
| `preconditions.py` (new) `story_takeable` | Met when the caller's launch already has a live run that holds a story (the clerk's second call); or when `frontier.batch` would take at least one story for a new run (a story at the merge that is `ready` is one, in every integration state and at the bound: 2.4); or when the upkeep is owed (a rejected story to descope, a delivered story whose closure is not closed and that nobody holds, a stalled story without its decision); else unmet with the counts and the first reasons. Nothing is written and no lock is taken on an unmet row. A run that finds only upkeep to do starts no story and ends `done`. |
| `preconditions.py` (new) `increment_due` | `increments.due(root, cycle, repo, asker=<the caller's launch>)` (3.1). The route's "could run" test calls it with no asker. |
| `preconditions.py` (new) `no_legacy_run` | Unmet while the lock table holds an entry of a run whose workflow is `wave` (a run 1.0 began; 9.1): "a wave run of 1.0 is still open (run <id>): it ends through vsdd checkpoint wave --run <id>". Exit 1, nothing written. |
| `preconditions.py::_row_verify_ready` (line 287) | For a standard cycle: 3.7's four clauses, read through `increments` and `frontier`. The other cycles' clause is unchanged. |
| `V/state/surveys/steps.py::survey_begin` (line 197) | Passes `mode` (the frame's class) and `launch` (the marker's `origin.run`) to `run_begin`. |
| `V/state/surveys/__init__.py::Frame` | Gains `rolling: bool` (the lock mode) and `unit: bool` (whether the frame has a closure of its own; false for `deliver`). |
| `V/state/surveys/row_units.py::_SERVES` (line 36) | `wave` leaves; `deliver` and `increment` join. |
| `V/state/surveys/row_leftovers.py::_contested` (map claims-locks-and-team) | Today it stands down while any other live run holds the lock. In 1.1 it stands down only for a path under a unit another live run holds (a story's worktree and records, by the story's lock entry). The sentence goes into `S/commands/survey.md`, which states the leftovers rule. To be fixed against the row's code, which I did not read. |
| `V/state/surveys/row_team_delivery.py` (`_subjects`, `survey_branch`, `checkpoint_held`) (review: buildable) | T-BRANCH's survey row fetches the branches of the run's units and brings them in (`delivery/branch.py::bring_in`). Its subjects are `cycle_units(...)`: with the two new branches above they are the run's own units and no other run's stories. `checkpoint_held`, T-WAVE's held row, is folded into T-ROLL (6.5). |
| `V/state/surveys/row_flags_fill.py::step` | Unchanged in code: the fill runs in every survey of a run that holds a lock entry, after `settle`. Under rolling that is every batch's survey; two follow one another under `flush.lock`, and a fill that finds nothing to add writes nothing (to be confirmed against `flags/fill.py`, not read). |

### 4.4 The route

| Place in 1.0 | What it becomes |
|---|---|
| `V/state/route.py::_live_lock_answer` (line 317) | Answers the person's "wait" line for a live **exclusive** entry only. Live rolling runs do not stop the walk. |
| `route.py::next_step` (line 47), rows 15 and 16, `_wave_walk_state`, `_wave_rows` (lines 248, 259) | The rows of 2.10. `_wave_walk_state` becomes `_frontier_state`: the standing frontier, the settlement holds, the integration state, the live rolling runs and the pending launches, computed once a walk, from records alone. A row that names an exclusive workflow (`plan`, `feature`, `verify`) answers `wait` while a rolling run is live or pending on the branch scope that workflow would take. The stop for no progress is a row of its own, before the others, for a session whose driver flag is on. |
| `route.py::_could_run` (line 538) (map) | Unchanged in kind: it is the survey's own precondition check, so `deliver` is named only when `story_takeable` holds and `increment` only when `increment_due` holds. |
| `route.py` (new) the answer of kind `wait` | `{kind: "wait", command: "vsdd status --json --wait 100", args: {runs: [<run ids>], pending: [<launch ids>], reason: "<n> batches are running; <m> stories in flight; nothing more can be taken now"}}`. Answered only while a rolling run of this clone is live or a launch is pending. |
| the launch record's reader (`S/records/workflow-launch.md`, read in 1.0 by the verdict and, for the calling session, by the status) | Gains `pending(root, now)`: the launch lines of every session of this project whose workflow is `deliver` or `increment`, that are no resume, that no run record carries as `launch`, and that are younger than `state.launch_pending_seconds`. Read by the route. The files stay the hook runner's to write. |
| `V/state/surveys/routes.py::second_cycle` (review: buildable) | With a hotfix cycle open the walk still serves it first. Its exclusive rows are judged against the hotfix branch's scope. While the hotfix's own run is live, the walk goes on to the product cycle's rows 3 to 5 (`increment`, `deliver`, `wait`) and to no other row of it (7.1). |
| `V/state/hub.py::route`, `_answer_wave_repo` (lines 397, 463) (map) | `args.repo` is the first member, in the configuration's order, that has a ready story (for `deliver`) or a due measure (for `increment`). |
| `S/tables/routes.toml` rows 101, 139, 147, 163 and the mode summary (map proofs-pages-and-methods) | Rewritten with the rows of 2.10. |

### 4.5 The gate and what stands around it

| Place in 1.0 | What it becomes |
|---|---|
| `V/gates/gate_wave.py`, `cmd_gate_wave.py` | Renamed `gate_increment.py`, `cmd_gate_increment.py`; the gate's name is `increment`. The eleven gate names stay eleven: `increment` takes `wave`'s place. |
| `gate_wave._check_wave` (line 564) | `_check_increment`: the increment's closure exists, is open, and the calling run holds the target's increment scope. |
| `gate_wave._members_of`, `_member_filter`, `_delivered_units` (lines 541, 722, 1140) | `increments.members(root, cycle, increment, head)`: the delivered stories that are not covered and whose merge is the head or an ancestor of it, the member's alone at a hub (3.1). Read under `deliver.lock`, held for the read only. |
| `gate_wave._pending`, `_elsewhere` (lines 705, 685) | `_pending` stays a stop and changes what it lists: not "every member not delivered" (a story not delivered is no member) but `increments.unrecorded`: every story whose merge the span holds without its record (3.1), in every mode. The answer's `pending` names them, with the holder; `metrics.in_flight` says how many stories are in flight. On a team the same rule names a story another clone delivered whose record has not arrived (6.3). The command stores the named stories in the increment's closure (`unrecorded`) when the set changed, and with team use pushes the closure as it pushes a round (3.1). Test (b) is `host.find` by the story's branch and the target, through `host.plain_run`. |
| `gate_wave._settle`, `_dependency_map`, `_waiting_on_a_person` (lines 637, 605, 586) | Removed, with the option `--settle`. |
| `gate_wave._wave_base` (line 760) | The closure's stored `delivery.base`, written at the cut. The head must descend from it. `_own_of` (line 1941 (review)) builds the suite's own tests from the members' red records, late members included. |
| `gate_wave.work`, `_measured` (lines 901, 924) | The same body in `.worktrees/_increment` under `increment.lock` (`gatelib.integration_under_lock` takes the tree and the lock as arguments). |
| `gate_wave._round_write`, `_trim_rounds`, `_cut_findings`, `review_rounds` (lines 1294, 1383, 1487, 1516) | Unchanged but for the closure's kind. |
| `gate_wave.seed_of`, `sample`, `_rotation`, `_covered_by_scores` (lines 1572, 1592, 1636, 1659) | Unchanged but for the scenarios read (`schedule.scenarios_due`) and the subject. |
| `gate_wave._finish` (line 392) | Unchanged: the command admits the fix units and draws the rotation with the calling run. Before `admit`, `fixstories._one` takes the fix story's lock entry for that run. |
| `gate_wave.integration_is_ours` (line 1089) | Takes the tree's path; proves `_increment` as it proves `_integration`. |
| `V/gates/fixstories.py::fix_units`, `_write_story` (lines 27, 97) | The origin is the increment's subject. A fix story written from findings with a location names, in `modules`, the modules of those paths (`modules.module_of`). |
| `V/delivery/newfix.py::new_fix`, `_mode`, `_origin` (lines 35, 126, 135) | `--increment <I>` in place of `--wave <id>`: it serves a run whose workflow is `increment` and whose subject is `<I>`; the origin is `increment:<I>:r<k>`. `--verify` and `--maintain` are unchanged. |
| `V/state/handcommits.py::_start`, `_covering`, `_covered_head`, `_first_wave`, `_is_wave_of_plan` (lines 858, 1276) | Walk `increments.listing` in id order in place of `sorted(waves)`. The rule is unchanged: a perimeter starts at the last closed one's highest `done` round; a hand commit belongs to the first closed one whose round holds it; what none holds is the release perimeter's. |
| `P/schemas/verdict.schema.json` (line 6) | `"perimeter": {"enum": ["spec", "plan", "story", "wave", "release"]}` gains `increment`; `wave` stays, for a verdict a continued 1.0 cycle stored. This is a value and not a field, so the open schemas do not cover it (4.13): left alone, the verdict of every increment would fail the validation that `tests/conformance/test_conformance.py` and the store make (review: confirmation). |
| `V/state/verdicts.py::PERIMETERS`, `WORKFLOW_PERIMETER`, `ROUND_SOURCES` (lines 100, 163, 179) | The row `wave` becomes `increment`: workflows `("increment", "wave")` (the second so that a continued 1.0 cycle's stored step records still read), methods `review-increment`, `security-review`, `ui-review`, the same arbiter, cap, fix mode, scores and scope. `ROUND_SOURCES["increment"]` is `gate_increment.review_rounds`. |
| `R/next/workflow-lib/prelude.js` `REACH` (line 4458), `JOB_COMMANDS` (line 4376) | `increment: ['unit', 'integration']`; `'gate increment'`. |
| `V/gates/gate_release.py::_rotation` (line 834) | Calls the rotation with the scenarios the release owes (decision OD-10). Its three shared check objects are imported from `gate_increment`. |
| `V/gates/env.py::start` (map claims-locks-and-team) | A subject that is an increment starts from `_increment` under `increment.lock`. |
| `V/gates/hubdue.py::integrate`, `_waves_of` (lines 85, 116) | "An increment of the cycle is closed". |
| `V/hub.py::split_subject`, `_WAVE_RE` (lines 229, 55) | Recognise `I-NNN.<repo>` beside `W-NN.<repo>`. |
| `V/state/hub.py::wave_parts`, `owes_part`, `wave_closed` (lines 292, 312, 335) (map) | Replaced by `increments.listing(root, cycle, repo)`: an increment is a member's own; no increment spans two members. |
| `V/state/evaluations.py` (map) | The unit key `increment.<I>`. |

### 4.6 The run lock, the run record and liveness

| Place in 1.0 | What it becomes |
|---|---|
| `V/state/locks.py::run_begin` (line 210) | Takes `mode` and `launch`. It judges **every** entry on the scope, not the first (line 259 reads one). Exclusive: refused while any entry on the scope is live, whatever its mode; it takes over only when every entry there is stale or its run has ended; the same-session, same-workflow, same-subject rule is 1.0's. Shared: refused only by a live exclusive entry; a run of the same `launch` comes back (`reentered`), whatever it has recorded; a `deliver` survey of another launch opens a new run and a new entry, and is refused (`batch_runs`, no run opened) when `limits.batch_runs` runs of `deliver` are live in the table; a `story` or `increment` survey of another launch of the same session with the same subject ends the first run and opens a new one; of another session it is refused with the holder (2.9). All under `lock.flock`. |
| `locks.py::lock_join` (line 91), called by `surveys/row_hub.py::hub_join` | The hub-level run's all-or-nothing join is an exclusive take of each member's branch scope and follows the same rule: every entry on each scope is judged (lines 115 to 116 read one); one live entry of another run, shared or exclusive, refuses the whole join with nothing written; a scope is taken over only when every entry on it is stale or ended. |
| `locks.py` (new) `take_stories(project, run, wanted, landed)` | 2.7. `wanted` is `[(scope, story, width, modules, fix)]` in order; `landed` is a reader the survey passes, called once under the file lock: it answers, from records alone, the ids of the stories delivered and not covered (on a team with the other clones' claimed stories) and the ids of the stories at the merge, the two parts of the unmeasured count that are not in the table. Under `lock.flock` it judges each story against the table: held, stale, the module rule (not for a story at the merge), `limits.batch_agents` for this run, `limits.stories_in_flight` and `limits.unmeasured_stories` (neither for a fix story or a story at the merge; the count is the distinct ids of `landed()` and of the live story entries that are not fix stories). Answers `{taken, held, took_over}`, each skipped story with its reason (`held`, `held_module`, `no_room`). The run must hold a shared entry on the stories' branch scope. |
| `locks.py` (new) `release_story(project, run, scope)`, `holds_story(project, run, story_scope, branch_scope)` | The story's own end; the admission's and every gate's holder test. `release_story` removes the entry under `lock.flock`, and its caller has written the story's records first (4.8), which is what lets `take_stories` count a story once and never miss it (2.7). |
| `locks.py::_take_over` (line 427) | Takes the caller's in-memory table as an argument. It ends the held run and its live children (as today), removes every other entry of the ended run **from that table**, and stores `ended_by: "taken_over"` on the run. It writes no table itself: each caller (`run_begin`, `lock_join`, `take_stories`) writes its one table once, after all its takeovers, as today (lines 294, 320, 158), so a removed entry cannot come back with the caller's write. The caller logs the event `lock.taken_over` (scope, the ended run and its session, its `seen`, the taking run). |
| `locks.py::_begin_child` (line 329), `lock_holder` and every other reader that picks "the" entry of a scope | A child's parent is looked for among all entries of the scope. `lock_holder` answers the live exclusive entry of a scope, or else the first live shared one, and gains `lock_holders` (all of them); each caller is read when 1.1 is built and uses the one it means. |
| `locks.py::lock_seen`, `_belongs`, `_refresh` (lines 443, 504, 540) | `seen` is refreshed exactly as in 1.0, the session clause included, so a live run is never taken over sooner than in 1.0. A second stamp, `own`, is refreshed only by a call that names the run, works in the worktree of a story **whose story-scope entry the run holds now** or in its increment tree, or carries its launch (the call's one tie, as the rule `script-origin` reads it: `V/hooks/origin.py`). The run's `stories` list is not the test for `own`: `runs.run_admit` only adds to it (review: against the code), so a story a run gave back, and another run took, would go on refreshing the first run's stamp and a dead run would never look dead. |
| `locks.py::lock_release` (line 556) | Gains nothing in its body; `cmd_lock` passes `run=`. |
| `V/state/cmd_lock.py::_release` (line 59) | `vsdd lock release --run <id>` releases the entries of one run of the caller's own session, or of a stale run. The bare form, when the caller's session holds more than one live run, releases the stale entries only and answers exit 1 naming each live run with its `--run` line: in 1.0 the bare form ends every run of the session, which with several batches would end work a person did not mean to end. This is a change a person meets (9.3). `--force` is unchanged and a person's. |
| `V/hooks/liveness.py::refresh` (line 40) | Passes the call's launch and the increment tree, when the call works in one, to `lock_seen`. `release` at `SessionEnd` is unchanged for the lock (every entry of the session goes, and its runs end) and also removes the session's driver flag (2.10). |
| `V/state/runs.py::run_open` (line 51) | Stores `launch`. The record gains `progressed` (2.8). `RUN_CAP` stays 2,000 bytes: a batch holds at most sixteen stories. |
| `V/state/driver.py` (whole) | The flag is one file a session, `.factory/local/drivers/<session id>.json`, with 1.0's fields and cap. `driver_read`, `driver_set` and `driver_clear` take the session. A `local/driver.json` of 1.0 is read as the flag of the session it names until that session writes its own. |
| Readers of "a live run holds the lock" (map claims-locks-and-team 1.2): `sync._no_live_run_but`, `commits._live_lock_run`, `status_report.py` line 683, `handcommits.py` lines 418 and 629, `cmd_cycle.py` line 177, `status_survey_build.py` line 88, `surveys/row_flags_fill.py::step`, `surveys/row_leftovers.py::_contested` | Each is read again when 1.1 is built. Four are ruled here: the sync (4.7), the status (4.11), the fill and the leftovers (4.3). The others I did not read; each either means "an exclusive run" (then it reads the mode) or "any run" (then it stays). |

**What the lock relies on, said once.** `seen`'s session clause (`locks._belongs`, line 524), the
release at `SessionEnd`, and `vsdd lock release --run` being limited to "the caller's own session"
all hold only if the agents of a workflow run, its children's included, carry the main session's id
in their hook payloads. 1.0 relies on the same thing for the same clause. This design relies on it
too, and probe 6 of 11.6 shows it with the launch tie. What the design does not rely on the session
id for is telling two runs of one session apart: that is the launch.

### 4.7 The claim and the sync (team use)

| Place in 1.0 | What it becomes |
|---|---|
| `V/state/claims.py::_TEMPLATES` (line 188), `BATCH_WORKFLOWS` (line 267), `S/tables/work-claim-scopes.toml` | `story.<id>`: workflows `story, deliver, increment, feature, verify, maintain, multi`. `cycle`: `spec, plan, feature, increment, verify, release, multi, ingest, maintain`. `deliver` is not in the `cycle` row: a batch takes story claims only. The batching workflows are `deliver, increment, feature, verify, maintain, multi`. The guard's second case reads these lists, so both names must be in the table or it stops judging them. |
| `V/state/surveys/row_team_claims.py::_wants`, `batch`, `the_batch` (lines 118, 39, 62) | A `deliver` run wants, as optional scopes, the stories whose lock entries it has just taken. `batch` and `the_batch` are replaced by `frontier.batch`. An `increment` run wants `cycle` and, as optional, its fix stories. |
| `row_team_claims.py::survey_claim` (line 180) | Runs after the story locks. A story lost to another clone gives its lock entry back and is listed in `elsewhere`. A `take` that finds `sync.lock` busy answers the survey's `pending` with the retry line (today `claims.take` enters `sync.hold` at line 846 with no handler around it, so a busy lock rises as a fault: I infer). For `increment`, a `cycle` claim another clone holds is an answer (`ok: true`, `state: "elsewhere"`, no unit), not a refusal: none of the four claim codes is printed. |
| `row_team_claims.py::survey_answer` (line 226) | Sets `limits.stories_per_run` to the number of units admitted. |
| `V/state/claims_sync.py::releasable` (line 130), `V/state/sync.py::_no_live_run_but` (line 959) | A full sync needs "no other run live", which a rolling clone rarely has. The whole flush keeps that test. The removal of a dead claim does not: a claim of this clone whose run is not live and whose story is not begun, or whose story is delivered or descoped, leaves at any sync of the four full reasons, in a commit that carries the paths the claim covers (the form `handoff.release` uses), so a removal still never reaches the remote ahead of the records it covered. To be fixed against `sync._local`, which I did not read. |
| T-HANDOFF, T-NEVER (`handoff.hand_off`, `row_team_records.checkpoint_handoff`) (map) | The boundary for one story's records moves from the run's checkpoint to the story's own end (4.8; decision OD-8). No target branch is moved by it, as before. |
| The increment's round (new on a team) | A recorded round, passed or failed, is pushed when it is recorded: one partial sync of the increment's closure, by the form a story's end uses, before the gate command answers. The fix stories of a failed round are minted inside a sync already (T-MINT). So the other clones read `red` and the fix stories from their next opening sync on, and not from the measuring run's checkpoint. A push that fails is listed `not_pushed` and tried again at the next round and at the checkpoint. |
| `S/tables/team-delivery-more-checks.toml` T-WAVE | Replaced by T-ROLL (section 6.5). |

### 4.8 The checkpoint and the story's own end

| Place in 1.0 | What it becomes |
|---|---|
| `V/state/surveys/row_units.py::child_stories` (line 45) | Its body for one story becomes `checkpoint_story(ctx, story)`: stop the story's product, `apply_assessment`, the `merge.<story>` decision. At a rolling run's checkpoint the row calls it for each story the run still holds: a story the run gave back at its own end may be another run's by then. For the exclusive frames it walks the run's `stories`, as in 1.0. |
| `vsdd story checkpoint --story <id> --run <id>` (new command, a clerk's) | `checkpoint_story` for one story of a live run; then a flush of the story's own paths (the `covers_paths` of its claim scope); with team use, a sync of those paths with the story's hand-off or, when it is delivered or descoped, its claim's removal; then `locks.release_story`. When the assessment changed the closure or opened a decision it sets the run's `progressed` (2.8). Idempotent: a closed closure is assessed no more (`apply_assessment`, lines 79 to 83). |
| `V/state/checkpoint.py::apply_assessment` (line 52) | Unchanged. It is also called, for a story that was delivered in a run that never reached its checkpoint and that no live run holds, by the next rolling survey of the clone, with the run id the closure's `delivery.run` names. In 1.0 nothing I or the maps found closes such a closure. |
| `vsdd checkpoint deliver`, `vsdd checkpoint increment` | The frame machine's checkpoint steps, as for `wave` in 1.0. `progress` is the run's `progressed`, or true when this checkpoint's own assessment changed a record (2.8); the default of 1.0 (`False`, `surveys/__init__.py` line 412) would otherwise be every batch's answer, because a batch has no closure to close. The final value is stored in the run record, where the status reads it for the driver's count (2.10). `release` removes every entry of the run. |
| `vsdd checkpoint wave --run <id>` | Kept for one case: a run record whose workflow is `wave`, begun by 1.0 and still open at the upgrade (9.1). It settles the run's stories, flushes and releases; it measures nothing and closes no wave. For any other run it answers exit 2 with the new commands. |
| The stuck rule (`unit_outcome.assess`, `limits.failed_runs_before_stuck`) (map wave-workflow-script) | Unchanged: it counts runs, and a story's own end and the batch's checkpoint are the same run. |

### 4.9 Worktrees

| Place in 1.0 | What it becomes |
|---|---|
| `V/project.py::classify_worktree` (line 269) | `_increment` classifies as kind `integration`, as `_integration` does; at a hub `_increment/<repo>` carries the member. |
| `V/state/worktrees.py` (new) `increment_path(root, repo="")`, `set_increment(root, commit, repo="")` | Beside `integration_path` and `set_integration` (lines 210, 552). |
| `worktrees.py::unit_tree` (line 640) | Workflow `increment` answers the increment tree; `verify` and `release` keep the integration worktree. |
| `worktrees.py::create_story` (line 404) | Gains the forward re-cut of a story that is not begun (2.5): the branch and the worktree are moved to the new base only when the branch holds no commit beyond the recorded base, the new base descends from it, and the worktree is clean (`git status --porcelain` prints nothing). Otherwise the recorded base is kept. |
| `S/topics/worktrees.md`, `S/conventions.md` line 71 | Name the second tree. |

### 4.10 The workflow scripts, the prelude and the drive skill

| Place in 1.0 | What it becomes |
|---|---|
| `P/workflows/wave.js` | Split. Its arguments, survey, stories stage and `end()` (lines 4609 to 4806, 4667 to 4712) become `deliver.js`. Its gate loop, the fix story's stop and the close (lines 4808 to 5141) become `increment.js`. |
| `P/workflows/deliver.js` (new; `meta` phases `Survey`, `Stories`, `Close`) | Arguments: `repo`. Survey: `vsdd survey deliver [--repo <r>] --wait 540 --json`; a `pending` answer is asked again by the same clerk (the stamped prelude's rule, `story.js` line 4411); an unmet precondition, or a survey that took nothing, returns `blocked` with the rows and no run. Stories: `runStories(units, extra, after)`, where `after` runs the story's checkpoint clerk. Close: `vsdd checkpoint deliver --run <id>`; the checkpoint's word is the run's. No gate. One way out through `end()`. |
| `P/workflows/increment.js` (new; phases `Survey`, `Fix`, `Gate`, `Close`) | 1.0's wave script from the fix story's stop on, with: the survey `vsdd survey increment`; the units to start are the increment's open fix stories; the gate command `vsdd gate increment --increment <I> --run <run> --wait 540 --json` (no `--settle`); a `pending` answer (a merge without its record, 3.1) is no end of the run: the clerk asks again, as it does for a job still running, until `limits.gate_minutes` have passed, and only then the run ends `partial` with the stories named; the survey's `pending` for the same cause is bounded by the tool and not by the script (3.1, revision 3): a survey answer that is not `pending` and whose `config.frame.pending` is filled ends the run `partial` with the same sentence, with no fix story started and no gate asked; meanwhile the route names `deliver` for the story at the merge and that batch's delivery writes the record (2.4), so in a driven build the wait is the time to launch one batch; the review task of a reviewer that reviewed the pass before names what landed since that pass, and the task of a reviewer that did not names the whole span (3.3); the needs of a pass are those of every member; `vsdd story new-fix --increment <I> --round <k> --run <run>`; `converge({perimeter: 'increment', subject: I, ...})`. |
| `P/workflows/wave.js` (kept as a stub) | Returns `blocked` at once, with no survey and no run: "wave is retired in 1.1: /vsdd-factory:drive runs the build; /vsdd-factory:deliver starts one batch; /vsdd-factory:increment measures what landed". So a person who types the old command is told the new ones. |
| `P/workflows/story.js` | Unchanged, byte for byte. |
| `R/next/workflow-lib/prelude.js::runStories` (line 4417) | Gains a third parameter `after`: each child's thunk awaits the child, then `after(u, r)` when given, and returns the child's result. `verify`, `feature`, `maintain` and `multi` pass none and behave as in 1.0. No hand-written line is added on balance: the cap of 400 stands. `LIMIT_KEYS` is unchanged. |
| `P/py/vsdd/hooks/workflow-scripts.toml`, `R/next/tests/lint/roster.toml` `[workflows]` | New stamps for every script (the prelude is stamped into all); rows `deliver = { calls = ["story"] }`, `increment = { calls = ["story"] }`, `wave = { calls = [] }`. Only `story` is called by another workflow, and it calls none. |
| `P/skills/drive/SKILL.md` | The loop of 2.10. Its block gains two lines, `vsdd status --json --wait 100` and `vsdd lock release --run <run id>`. Step 3's `workflow` row: start it, do not wait for its end, then the waiting status. A new row `wait`: the waiting status again. Step 4 (the count of runs without progress) leaves the skill: the route answers the stop as a `human` line (2.10), and the existing `human` row turns the driver off. Step 5 reads new decisions from the status. Step 7 stays: after a compaction the briefing's driver line, which is this session's own flag. The release line is run only in the case of 8.1's third row, never from the skill's memory of its launches. |

### 4.11 The status, the briefing and the catalogue

| Place in 1.0 | What it becomes |
|---|---|
| `V/state/status_report.py::_waves` (line 328) (map) | `cycle.waves`: the view, each wave with the derived state of 2.6 (`open`, `gating`, `passed`). |
| `status_report.py::_wave_counts`, `_wave_stories`, `_stories_part` (lines 356, 379, 547) (map) | `cycle.wave` keeps its keys for the first wave of the view that is not `passed`. `cycle.frontier` is new: the counts by state. `stories` lists the stories in flight, then ready, then blocked (each blocked one with how many stories wait on it), then waiting; 30, then a count. |
| `status_report.py` (new) | `cycle.increments` (each increment's state: `gating`, `red`, `held`, `passed`), `cycle.chain`, `runs` (every live run: run, workflow, launch, stories, started, session, `seen`, `own`, `suspect`; and every pending launch, marked `pending`), `driver` (`{state, idle_runs, idle, empty_launches, empty}` for the calling session, 2.10; `empty` lists the launches counted). `running` stays as 1.0 defines it (the first live entry). `stories` carries each story's state and reason and no base: a base is `vsdd frontier`'s and a survey's (2.1). Everything here is read from records: the module's rule that it starts no subprocess stands (2.1), and the briefing's line is computed inside its 2,000 ms ceiling (`V/rules/session_briefing.py::RULE_CEILING` (review: buildable)); the unit that builds it measures the time over a plan of 200 stories and states the figure. |
| `V/state/cmd_status.py::_wave_view` (map) | `--wave W` lists the view's wave. `--increment I` is new: the increment's rounds, members and fix stories (counts for the holdout, never an id). `--wait <seconds>` is new, with `--json`: 2.10. |
| `V/state/catalogue.py::_waves`, `_admitted` (lines 330 to 390) (map) | `ready`: a member of a plan whose schedule stands, or admitted. `in-progress`: admitted and not done. |
| `S/topics/briefing.md` (map) | "Build: 14 of 40 stories delivered; 9 in flight in 2 batches; 3 ready; 12 waiting; 1 blocked." "Measured: I-003 passed; I-004 gating." "Running: 2 batches and 1 measure, started in this session. Do not start them again." |

### 4.12 The commands

Exit statuses follow 1.0: 0 for an answer, 1 for a refusal or a failed state, 2 for what the caller
caused (usage, a wrong id).

**A person types:**

| Command | Arguments | Answers |
|---|---|---|
| `/vsdd-factory:drive` | none | The loop of 2.10. |
| `/vsdd-factory:deliver` | `repo=<member>` at a hub | Starts one batch. Ends `done` (every story of the batch delivered or descoped), `needs_human` (a merge waits), `blocked` (a story's decision opened, or nothing can be taken: then no run was opened), `partial`, `failed`. |
| `/vsdd-factory:increment` | `repo=<member>` at a hub | Measures what landed. Ends `done` (the increment closed), `needs_human` (its decision at the cap), `blocked` (a fix story waits on a person, or nothing is due), `partial`, `failed`. |
| `/vsdd-factory:story <id>` | as 1.0 | One story; may run beside batches. |
| `vsdd frontier` | `[--cycle <id>] [--repo <name>] [--json]` | Read-only. `{ok, cycle, repo, integration: {state, increment, covered, landed, unmeasured}, counts: {ready, in_flight, waiting, blocked, held, stalled}, chain, stories: [{id, state, why, on, holder, base, priority, wave, merge}], error}` (`unmeasured` is the count of 3.7; `merge` is true for a story at the merge; `base` is given for a `ready` story and is the one value here that may ask git). Exit 0; 1 when a record cannot be read (it names the file); 2 for usage. |
| `vsdd status` | `[--json] [--wave <W>] [--increment <I>] [--wait <seconds>]` | 4.11. `--wait` (1 to 540, with `--json`): answers at once unless `next.kind` is `wait`; then it reads the route again every two seconds and answers when `next` changes, when a decision opens, or when the seconds have passed. It writes nothing and asks no git. |
| `vsdd lock release` | `[--run <id>] [--force]` | 4.6. Exit 0 when nothing live of another holder remains; 1 with the holders named. |

**A clerk runs** (each through `relay`, with `--json`):

| Command | Answers |
|---|---|
| `vsdd survey deliver [--repo <r>] [--cycle <c>]` | The survey answer (`S_SURVEY`): `run_id`, `units`, `limits`, `config`. Exit 0 also for `state: "pending"` (a re-measure runs; the same command again, which gives the same run and the same stories back: 2.9). Exit 1 with every unmet row listed, and with `story_takeable` and no run id when the run took nothing (2.8). |
| `vsdd survey increment [--repo <r>] [--cycle <c>]` | The same shape; `subject` is the increment. `state: "pending"` also while a merge stands without its record (3.1), with the stories named; the increment is open by then (the cut comes first), and the same clerk's second call gets the same run back (`increment_due` is judged with its launch as the asker). That `pending` ends when `limits.gate_minutes` have passed since the run began: the answer then carries the run, no unit, and `config.frame.pending` still filled (3.1, revision 3). |
| `vsdd story checkpoint --story <id> --run <id>` | `{ok, story, position, state, decision, released, pushed, error}`. Exit 1: `run_ended`, `story_not_in_run`, a busy store (the same command again). |
| `vsdd checkpoint deliver --run <id> [--outcome failed]`, `vsdd checkpoint increment --run <id> [--outcome failed]` | The checkpoint answer of 1.0: `status`, `progress`, `decisions`, `next`. |
| `vsdd gate increment --increment <I> --run <id> [--repo <r>] [--wait <s>]` | The 23 keys of 1.0's `wave-gate-data`, renamed `increment-gate-data`. Exit 0 for `passed`, for a job still running and for `pending` (3.1: the stories named; nothing measured); 1 otherwise; 2 for what the caller caused. |
| `vsdd story new-fix --increment <I> --round <k> --run <id>` | As 1.0's `--wave` form. |
| `vsdd plan schedule --run <id>` | As 1.0; `metrics.chain` added. |

Retired: `vsdd gate wave`, `vsdd survey wave`, `vsdd story new-fix --wave`, and
`vsdd checkpoint wave` for every run but one that 1.0 began (4.8, 9.1). Each answers exit 2 with
the new command's name.

Every refusal of a new command is specified with its code, its exit status and its words, as 1.0's
are: among them `P-GRAPH:descoped`, `P-MODULES:unknown` and `P-MODULES:none`; `--repo` given to
`vsdd survey deliver` or `vsdd survey increment` in a project that is no hub, and a hub's survey
with no `--repo` (both exit 2, as `vsdd gate increment` and `vsdd frontier` answer them); a
checkpoint given a run of another workflow (`vsdd checkpoint deliver` with an `increment` run, or
the reverse: exit 2, "run <id> is a run of <workflow>"); `no_legacy_run`; `batch_runs`. The
specification's list of refusals has the words of each.

### 4.13 The records and schemas

| Record | Field | Type | Meaning |
|---|---|---|---|
| plan closure | `schedule` | object | Written by `vsdd plan schedule` on a pass. The witness that the plan gate passed and the baseline was measured. |
| | `schedule.digest` | string | The plan digest the job judged (1.0's `digest`). |
| | `schedule.members` | `list[str]` | The ids of the plan members the job judged, in natural id order: the cycle's story files that are not dropped and carry no `source`. Fixed until the plan is scheduled again. |
| | `schedule.order` | string | SHA-256 over the `id`, `status`, `kind`, `impl_method`, `depends_on`, `priority`, `repo`, `modules` of the stories `schedule.members` lists, in that order: what the frontier reads. A change of any of these, or a member's file gone, makes the schedule stale. A story file that is no member does not enter it. |
| | `schedule.baseline` | object | `{head: string, suite: "none" or "no_report" or "passing" or "failing", tests: integer, failed: integer}`. |
| | `schedule.at` | string | The stamp of the store. |
| | `waves`, `moved`, `digest` | | No longer written. Read in a legacy closure. |
| increment closure `cycles/<cycle>/units/increment.<I-NNN>[.<repo>].json` | `workflow`, `subject`, `cycle`, `state`, `stages` | as every closure | `workflow` is `increment`; `subject` the id. |
| | `stages.gate-r<k>` | object | 1.0's wave round: `state`, `sha`, `at`, `run`, `round`, `stories`, `failed`, `needs`, `findings`, `holdout`, `batches`. |
| | `delivery.base`, `delivery.branch` | string | The base of the span and the target branch, written at the cut. |
| | `continues` | string | Only on the first increment of a cycle 1.0 began, when an open wave closure stands at the same base: that wave's id. Its rounds, waivers, `direct` and open decision count for this increment (9.1). |
| | `unrecorded` | `list[{story: string, sha: string, by: "trailer" or "host"}]` | On an open increment only: the stories whose merge the last ask of the survey or the gate found in the span without their record (3.1). Written by the measuring run when the set changes; empty or absent when none. A story listed is at the merge (2.4). |
| | `verdict`, `flaky`, `closed` | as a wave closure | |
| story file | `modules` | `list[str]?` | The modules the story writes, by the module map's names (decision OD-7). |
| story closure | — | | No new field. `admitted_by` keeps its two meanings. |
| story unit | `blocked.kind` | string | Gains the value `waiting`: listed, not admitted, with `open: true`. |
| run record | `launch` | string | The platform's run id of the Workflow launch that began the run; empty for a run no launch began. |
| | `progressed` | boolean | True once the run changed a record that counts as progress (2.8); the checkpoint stores its final `progress` here. Absent reads false. |
| | `ended_by` | string | Gains the values `taken_over` and `nothing_taken`. |
| lock entry | `mode` | `"exclusive"` or `"shared"` | Absent reads `exclusive`. |
| | `own` | string | The stamp of the last call that was the run's own (4.6). |
| | `story`, `width`, `modules`, `fix` | string, integer, `list[str]`, boolean | On a story's entry only: the story's id, its width, the modules it names, and whether it is a fix story of the open increment (2.7). |
| driver flag `.factory/local/drivers/<session id>.json` | `state`, `at`, `session`, `since` | as 1.0's `driver-flag` | One file a session (2.10). |
| verdict (`P/schemas/verdict.schema.json`) | `perimeter` | enum | Gains `increment`; `wave` stays readable (4.5). |
| status object | `next.kind` | enum | Gains `wait`. |
| | `runs`, `runs_more` | array, integer | Every live run, and every pending launch (`pending: true`); 16 listed. |
| | `driver` | object | `{state, idle_runs: integer, idle: [run ids], empty_launches: integer, empty: [launch ids]}` for the calling session (2.10). A launch is empty when no run record carries it or the run that does ended `nothing_taken`. |
| | `cycle.increments` | object | Increment id to state. Up to 60. |
| | `cycle.frontier` | object | Counts by state. |
| | `cycle.chain` | integer | The longest chain. |
| `increment-gate-data` | the 23 keys of `wave-gate-data` | | `pending` lists the stories merged without their record, each `{story, holder, why}` (3.1); `metrics.moved` leaves; `metrics.in_flight` (integer) is new. |
| evidence record | `gate` | enum | Gains `increment`; `wave` stays readable. |
| survey answer | `config.frame` | object | `deliver`: `{repo, batch, took_over, elsewhere, held, waiting}` (`held`: each story the take skipped, with its reason). `increment`: `{increment, repo, fix_stories, pending}`. |
| configuration | `state.launch_pending_seconds` | integer, 10 to 600, default 120 | How long a launch with no run yet counts as a batch about to begin (2.10). |
| | `delivery.queue_poll_minutes` | integer, 1 to 60, default 5 | How long after a `queued` answer a story is `merging` before a batch asks the host again (2.4). |
| event log | `lock.taken_over` | line | `{scope, run, session, seen, by}`. |
| `S/tables/identifiers.toml` | Increment | `I-NNN` | Per cycle, by `vsdd survey increment`. |

Every schema named is open in 1.0 (none sets `additionalProperties`), so a record with a new field
is read by 1.0's readers and a record without it by 1.1's. That covers fields. It does not cover a
value of a closed list: the verdict schema's `perimeter` is such a list and is changed by name
(4.5); a search of `P/schemas` for the word finds no other (4.17).

### 4.14 The limits

| Key | Type | Default | Meaning |
|---|---|---|---|
| `limits.batch_agents` | integer, 1 to 16 | 16 | The widest a batch may be, in agents at once (2.8). |
| `limits.stories_in_flight` | integer, at least 1 | 32 | The most stories a clone holds in flight, over all its runs. |
| `limits.batch_runs` | integer, at least 1 | 8 | The most `deliver` runs live at once in a clone. |
| `limits.unmeasured_stories` | integer, at least 1 | 24 | The most stories that may be delivered and not covered, or in flight, or at the merge, at one time, the open increment's fix stories apart (3.7). |
| `limits.measure_after` | integer, at least 1, at most `unmeasured_stories` | 4 | The landings after which a new increment is cut while stories are still in flight (3.1). |
| `limits.stories_per_wave_run` | as 1.0 | 24 | The size of a wave of the view, and, as in 1.0, what an exclusive parent run (`verify`, `feature`, `maintain`, `multi`) starts at once: for those frames the survey still hands it out as `stories_per_run` (`V/config.py::prelude_limits`, line 901). It no longer sizes a `deliver` batch or an `increment` run's fix round: for those two the survey sets `stories_per_run` to the number of units it answers, which `limits.batch_agents` bounds by width. |
| `limits.agents_per_run`, `agents_per_story`, `parallel_gates`, `gate_minutes`, `failed_runs_before_stuck`, `step_attempts`, `delivery_rounds` | as 1.0 | as 1.0 | Unchanged. `parallel_gates` (4) is the number that bounds a clone's throughput (10.1). |

The survey hands the limits out under the prelude's names; an unknown key still fails the run. The
defaults of the five new keys are decision OD-11. In a single project `limits.unmeasured_stories`
(24) is reached before `limits.stories_in_flight` (32): the second bounds a clone, the first a
target, and a hub has several targets.

### 4.15 The methods, the agents, the skills and the user pages

| Place (map proofs-pages-and-methods) | What it becomes |
|---|---|
| `P/methods/decompose.md` step 2 and 3, `P/methods/story.md` step 1 | "The readiness chores are delivered before every other story: the tool holds that order, and no story declares a dependency on one." "Name in `modules` every module the story writes. Declare `depends_on` where a story needs what another delivers; two stories are ordered by a dependency path and by nothing else." The clause "unless their dependencies already place them in different waves" leaves. "The tool computes the waves" stays: they are a view. |
| `P/methods/review-stories.md` Inputs, step 3, step 5 | Counted story by story, not wave by wave: one `coverage` entry a story, its `item` the story's id, its `note` the stories it is not ordered against that write a module it names or a file it will write, or the key of the finding. Blocking: a story that writes a module it does not name; a criterion that needs what a story it does not depend on is to deliver. The waves are given as a view. |
| `P/methods/review-wave.md` | Renamed `review-increment.md`: "the stories of the increment", "from round two, what landed since the round before". Registered in `S/tables/methods.toml`, `S/tables/step-methods.toml`, `P/agents/adversary.md`. |
| `review-story-diff.md` line 14, `holdout-eval.md` lines 4 and 11, `security-review.md` line 4, `ui-review.md` lines 4 and 12, `holdout-scenarios.md` line 4 | "of an `increment` gate"; "hands the rest to the increment"; "when the plan gate names a wave of the view with no hidden scenario". |
| `P/agents/story-writer.md` line 19, `P/agents/holdout-evaluator.md` line 3 | "You write `depends_on`, `priority` and `modules`, never a wave plan"; "the holdout rounds of an increment gate and a verify". |
| `P/skills/retro/SKILL.md` | The scope is `last run`, `increment <N>` or `release`. |
| `R/next/docs/concepts.md` "Stories and waves" (the heading is held by a lint), `architecture.md`, `running-the-pipeline.md`, `README.md` | Rewritten: a story starts when what it depends on is delivered; waves are the plan's view; the checks run on the integration head after each batch of landings. The reference pages regenerate. |

### 4.16 The tests and pages that hold these places

The maps list them: the wave workflow's tests and lints (map wave-workflow-script, seam M), the
admission and survey tests (map survey-and-admission, S13), the judges' break tables and digest ties
(map proofs-pages-and-methods 1.7), the spec pages that state or depend on the rule (the same map,
1.11 and 1.12). Each moves with the thing it holds. None is dropped to let a check change.

### 4.17 Every place keyed by the word, and every reader of the lock table

The first draft said "a place not named here does not change". That sentence was false, and it
licensed the specification and the unit plans to leave places alone; two of the places it missed
are walls that would have stopped applying in silence once the gate is renamed. This is the list.
It was made by a search for the string literal `wave` in every Python file of `V/` (27 files hold
it) and by the reviewers' search for readers of `lock.json`.

| File of `V/` that holds the literal `wave` | Where it is treated |
|---|---|
| `gates/gate_wave.py`, `gates/cmd_gate_wave.py` | 4.5 (renamed) |
| `gates/schedule.py`, `state/admission.py`, `state/surveys/units.py`, `state/surveys/wave.py`, `state/surveys/row_units.py` | 4.1, 4.2, 4.3 |
| `state/route.py`, `state/status_report.py`, `state/cmd_status.py`, `state/status_checks.py` | 4.4, 4.11; `status_checks.py` (2 places) is read with the status when it is built |
| `state/handcommits.py`, `state/verdicts.py`, `state/hub.py`, `gates/hubdue.py`, `state/worktrees.py` | 4.5, 4.9 |
| `delivery/newfix.py`, `delivery/cmd_story_new_fix.py` | 4.5 (`--increment`; the command's own module carries the option and its refusal) |
| `state/claims.py` | 4.7 |
| `flags/tree_checks.py::FORMS` (lines 1089 to 1092 (review)) | **A wall.** F-REGISTERED, F-USED and F-DEFINITION run at the gates `wave`, `release` and `sweep`. The row becomes `increment`, `release`, `sweep`. Left alone, the flags' whole-tree forms would stop refusing at the integration measure, with no error. |
| `flags/lifecycle.py` (lines 1429, 1744 (review)) | The gate's name where a flag's lifecycle reads it: `increment`. |
| `state/convergence.py::REACH` (line 38 (review)) | The row `increment`, as the prelude's `REACH` (4.5). |
| `state/gate_evidence.py` (line 57 (review)) | The gate name `increment`; `wave` stays readable (4.13). |
| `state/surveys/row_hand_commits.py::_history` (line 209 (review)) | **A wall.** A gate's noted hand-commit refusal becomes the run's `blocked` decision only for the workflows `wave` and `verify`. The list becomes `increment` and `verify`. Left alone, an increment's refused history would end the run with no decision for a person. |
| `state/surveys/row_stages.py` (2 places) | The counters row serves `increment` (4.3). |
| `state/surveys/row_hub.py` (3 places), `state/surveys/multi.py` (line 138 (review)) | 6.7: the hub's readers of a wave's parts read the member's increments. |

| Reader or writer of the lock table | Where it is treated |
|---|---|
| `locks.run_begin`, `lock_join`, `_begin_child`, `_take_over`, `lock_holder`, `lock_seen`, `lock_release` | 4.6 |
| `surveys/row_hub.py::hub_join` | 4.6 (`lock_join`), 6.7 |
| `surveys/row_flags_fill.py::step`, `surveys/row_leftovers.py::_contested` | 4.3 |
| `sync._no_live_run_but`, `commits._live_lock_run`, `status_report.py`, `handcommits.py` (lines 418, 629), `cmd_cycle.py`, `status_survey_build.py` | 4.6's last row |

| Schema of `P/schemas` that holds the word `wave` (12 files, by search; revision 2) | Where it is treated |
|---|---|
| `verdict.schema.json` (line 6, the `perimeter` enum) | **A value, not a field.** Gains `increment` (4.5, 4.13). The only closed list among them. |
| `wave-gate-data.schema.json` | Renamed `increment-gate-data.schema.json` (4.13) |
| `config.schema.json` (`stories_per_wave_run`, `evidence.wave_demo`) | Both keys keep their names (4.14; the specification's question SQ-19) |
| `closure-record.schema.json` (`waves`, and the description of `workflow`), `status.schema.json` (`cycle.waves`, `cycle.wave`, `wave`), `evidence-record.schema.json`, `run-record.schema.json`, `work-claim.schema.json`, `story-unit.schema.json`, `gate-result.schema.json`, `finding.schema.json`, `route-data.schema.json` | Fields that stay (the view, a legacy plan) or descriptions: each description is reworded with its page, and none refuses a record |

The searches are part of the build: the unit that retires the wave runs them again on the tree as
it then stands (the literal `wave` in the Python of `V/`; the word `wave` in every file of
`P/schemas` and in every shipped table and policy file; every reader of the plan's `waves`; every
call of `lock_entries`), and its test fails on a hit that is neither changed nor on a list of
places that keep the word on purpose (the view, a legacy plan's reader, the stub, the two
configuration keys).

## 5. What does not change, and why it is safe

For each: how rolling delivery meets it, and why it is not weaker than in 1.0.

| What 1.0 has | How rolling meets it | Why it is not weaker |
|---|---|---|
| **The story's stages** (`story.js`: tests, implement, review, evidence, deliver) | A batch starts each story as a `story` child with a unit, the run id and limits, exactly as a wave run does. | The script is byte for byte 1.0's. It knows nothing of waves or batches. |
| **The red gate** (new tests fail on assertions against the report at the story's base) | The base is recorded once at the admission by one writer and re-checked at every gate. Rolling changes which commit the base is, never how it is used. | The base is the last head that passed and converged, as in 1.0 with team use off, for every story whose predecessors are covered. Only a story that depends on unmeasured work starts from it (2.5; R3). Never a tree known to have failed. |
| **The green gate** (the whole suite at the story's head; frozen tests; green covers a head by commit or patch id only) | Unchanged code and rule. | Unchanged. A story cut from `G` is measured on a tree that passed, in every state. |
| **The story review to convergence** | Unchanged: `converge()` at the perimeter `story`, the cap, the arbiter, the decision. | Unchanged. |
| **The evidence** (one record a gate and commit; a pass served only while the table is today's; a failure never) | Unchanged for the story gates; the increment gate keeps the wave gate's record. | Unchanged. |
| **Delivery at the reviewed head** (rows 1 to 15 in order; the commit that passed is merged by id; the story branch read again; the target moved only from the head read; the intent file; one merge route, one lock) | Unchanged code. More deliveries follow one another under `deliver.lock`. | Unchanged. The measure no longer holds that lock for its length, so a delivery waits on other deliveries only. |
| **No story's worktree before the story is ready** (the wall `story_only`; `admit` the only caller of `create_story`) | The frontier check stands inside `admit`, in the tool, on every path, and is asked with the admitting run as the asker, so the run's own hold does not hide the rows that refuse (2.7 step 5). | Stronger: in 1.0 a wave run asks no dependency of the stories it admits; in 1.1 every admission asks. |
| **A story is cut from a head that holds everything it depends on** | `story_done` for every predecessor, and the ancestry check of 2.2 for every predecessor of the story's own repository. | Stronger: 1.0 held it by wave order alone. Across the members of a hub it is `story_done`, as in 1.0. |
| **Every gate, step and delivery belongs to a live run that holds the story** (`run_require`, `require_story`) | Unchanged, plus the holder test. | Stronger: a run that gave a story back measures nothing more for it. |
| **A parent passes only a unit the tool returned to this run** | The survey answers the batch; the script starts exactly those units. | Unchanged. The script computes no batch. |
| **One way out through the checkpoint; the checkpoint's word is the run's; the tool decides from disk** | Both new scripts keep `end()` and the single `try`. | Unchanged. |
| **The script never reads state; resume is the same command; the platform's resume is refused** | For `/vsdd-factory:story <id>` and `/vsdd-factory:increment` the same command typed again in the same session ends the interrupted run and goes on, as in 1.0 (2.9). A batch has no "same command": `/vsdd-factory:deliver` typed again starts another batch, and the stories of a dead batch are resumed by whichever batch takes them. | Unchanged for the story and the measure. For a batch the unit of resumption is the story; nothing is lost and nothing runs twice. A dead batch inside a live session holds its stories until it is released (8.1): that wait is new, and it is named (9.3). |
| **Shipped scripts only, one level of nesting** | `deliver` and `increment` call `story`; nothing calls them; both are stamped and on the roster. | Unchanged. |
| **The close reserve and the budgets** | `runStories` keeps its check; the tool sizes the batch by the same rule, one closing clerk a story included. | Unchanged. |
| **Convergence as the tool recomputes it** | `converge()` and `verdicts._rebuild` are unchanged; only the row's name moves. | Unchanged. |
| **The holdout wall** (counts never ids; a walled finding never shown or dismissed; must-pass never rotated out) | The sample rule, the seed's form, the walls and the plan gate's `P-SCEN` are unchanged; a scenario is evaluated in the round where the last story 1.0 evaluates it over lands (3.3). | Each scenario is evaluated over at least the stories 1.0 evaluates it over; a must-pass scenario again when a later story cites its contracts; each sample keeps the same rotation share. |
| **The job layer** (one job a command, subject and commit; a result for its own run; `limits.parallel_gates`; `limits.gate_minutes`) | Unchanged. The increment's subject is its id. | Unchanged. |
| **Who may ask a gate** (the callers table, the gate-guard rule, the relayed result checked against the record) | `gate increment` takes `gate wave`'s rows. | Unchanged. |
| **No gate names a toolchain; shipped Python opens no network connection** | Unchanged. | Unchanged. |
| **Hand commits measured in every range from an exact start** | The start is the last closed increment's last passed round, the same rule. | Unchanged. |
| **The release gate is the last wall and reads no path** | It reads the cycle's delivered stories and the target head, as in 1.0. Its precondition is 3.7. | The precondition says more than 1.0's: it also names the stories a run admitted. |
| **The plan gate passes on the plan as it stands before any story is admitted** | `schedule_stands`: the stored witness, and the order digest still equal. | Stronger: 1.0 asks only that waves are stored; 1.1 also refuses a plan whose order changed since. |
| **No ring, no dangling dependency, never a silent drop** | `P-GRAPH` unchanged; `view` raises as `layer` does; `stalled` is a named state. | Stronger: a dependency that cannot be delivered is now named. |
| **The tool computes the schedule** | The frontier, the view and the batch are the tool's answers; a clerk relays them. | Unchanged. |
| **The order is deterministic** | Priority class then natural id, one comparator. | Unchanged. |
| **The run lock's take is atomic, names its holder, and never takes a live holder over in silence; ending is total; a survey with no marker starts no run** | The same file lock around read, check and write, in `run_begin`, `lock_join` and `take_stories`, each judging every entry on its scope; the same staleness rule for takeover; a takeover is recorded and logged; `SessionEnd` releases all. | The staleness rule that permits a takeover is 1.0's own. One change a person meets: the bare `vsdd lock release` no longer ends every run of the session when several are live (4.6, 9.3). |
| **A person's stop is a decision the tool opens from the records; the stuck rule counts runs** | Unchanged; opened at the story's own end. | Sooner, not weaker. |
| **Descoping is the parent's act, under its lock, with its proofs** | `units.descope` unchanged; a `deliver` run is a parent. | Unchanged. |
| **The re-measure at admission** | `remeasure.settle` runs at every admission of a batch. | Unchanged. |
| **The record caps** (run 2,000 bytes; closure 16,000) | A batch holds at most sixteen stories; an increment has a closure of its own. | Unchanged. |
| **Team use: T-PUBLISH, T-TAKEOVER, the write-path guard, T-HOLD, T-RELEASE, T-MINT, T-DELIVERY, the sync's lock order, flush as the one writer** | Section 6. Two rules move, each named there: where one story's records are pushed (OD-8), and when a dead claim is removed. | Section 6 says for each why the reason of the rule is kept. |
| **At a hub everything is per member, and the hub's own gate is owed by the release** | Section 6.7. | Unchanged. |

**One order that 1.0 gives by accident and 1.1 gives by rule.** In 1.0 two stories that write the same
module and sit in different waves are never in flight together, whatever the plan declared, because
the earlier wave closes first; the methods lean on it ("unless their dependencies already place them
in different waves"). No design that starts a story before an earlier wave has closed can keep that
by accident. 1.1 replaces it by a rule the tool holds: each story names the modules it writes, and
two stories that name a common module are never in flight together (decision OD-7). The rule is
applied when a batch is chosen, against the stories in flight and against the stories already
chosen for that batch (2.4 row 11, 2.8), and again under the file lock when the stories are taken,
against every live story entry (2.7): so it holds inside one batch, across two batches, and between
two surveys that ask at the same instant. One story stands outside the rule: a story at the merge
is taken again without it (2.4), because it writes nothing more unless the host refuses its merge,
and a story that started meanwhile meets its change at the delivery either way. The
plan review's guard grows from pairs inside one wave to every pair with no dependency path between
them. What the rule cannot see, a module a story writes and does not name, is caught where 1.0
catches a clash inside a wave: by the plan review, by the delivery's conflict path, and by the
integration measure.

## 6. Team use and the hub

### 6.1 The conditions

Team use keeps 1.0's conditions: `team.enabled`, `state.push`, `delivery.mode = "pr"`,
`delivery.ci = "required"`, a host that serves the integration branch's remote, and no hub
(`claims_sync.switch_refusal` (map claims-locks-and-team)). "Several tabs" has two meanings and both
are served. Several sessions in one clone need no team use: the story locks keep the stories apart,
each session has its own driver flag, and the route counts every session's launches (2.10).
Several clones need team use.

### 6.2 The claim across clones

- A `deliver` run claims stories only. After its story locks it makes one `take` whose optional
  scopes are those stories; one commit and one push carry them all (quiet case: seven network round
  trips, by the map's count, not measured). A scope another clone won first is a normal outcome: the
  story is listed under `elsewhere`, its lock entry is given back, and nothing is printed that names
  one of the four claim codes. The team proof's check that no clone was refused a write into
  another's unit stays as it is and passes on a correct run.
- The claim precedes the admission; no story starts unclaimed; the set the script starts is the set
  admitted (2.8). A test holds the two sets equal, as 1.0's test holds the two batch computations.
- A claim names the run that entered it, as in 1.0. When a story passes to a later batch run, that
  run's one `take` enters it again together with its other claims: one push a batch survey, not one
  a story.
- No claim expires. A clone that is gone keeps its claims until it syncs again or a person takes
  one over with `vsdd claim take`, in a terminal, shown the claim first (T-TAKEOVER, unchanged).
- The write-path guard is unchanged, with the two new workflow names in the scopes table (4.7).
- Two stories that name a common module, claimed by two clones at the same moment. Inside a clone
  the take's own rule keeps them apart (2.7). Across clones the claim files carry no modules, so the
  rule is asked after the claim: the run whose `take` landed second sees the first one's claim in
  the sync its `take` makes, reads that story's `modules` from its tracked file, and gives its own
  story back (the claim removed in its next push, the lock entry released) when that story is not
  begun. A story that is begun keeps its claim: the two then meet at the delivery's conflict path
  (R4). This is the one place where the module rule is not atomic, and it is said here.

### 6.3 The `cycle` claim and the integration measure

- The `increment` run takes the `cycle` claim, as the wave run does in 1.0, and so do `plan`,
  `verify` and `release`. So one clone at a time measures a cycle and writes its increment
  closures; the other clones' batches go on meanwhile, because a batch needs no `cycle` claim. 1.0's
  sentence that the `cycle` claim "takes no parallel work away" was true because waves ran one after
  another; in 1.1 it is true because batches do not take it.
- The route does not name `increment` in a clone while another clone holds the `cycle` claim. If
  two clones start one at the same moment, the loser's survey answers `elsewhere` and its script
  ends with no run kept.
- **A merge whose record has not arrived (T-CUT)** is the team case of 3.1's stop, not a rule of
  its own. A story another clone delivered is merged at the host before that clone's record of it
  reaches the remote. Its merge carries the story's trailer, so test (a) of 3.1 names it in the
  fetched span; the answer is `pending` with the story and the clone that holds its claim, and it
  ends at that clone's next sync, which the story's own end makes (6.4). Where the holding clone
  has not recorded the merge either (its delivery answered `queued`, or was killed), that clone
  must adopt it, and it can in every state: by its own records the story is at the merge, and the
  measuring clone's `unrecorded` list, pushed when it is written (3.1), makes it so in the one
  case where the holding clone's records say nothing (a kill between the host's merge and the
  record). Its next `deliver` survey, which opens with a sync, takes the story first. 1.0's T-WAVE
  waits for every story held elsewhere; 1.1 waits only for one that has landed without its record. T-CUT is a
  row of the `increment` survey (after its opening sync) and of the gate. It is no row of
  `increments.due`: the route and `vsdd status` never ask the host or git for it.
- **A round reaches the other clones when it is recorded.** By the unchanged T-HANDOFF and T-RELEASE
  the measuring run's records would travel at its checkpoint, after its fix stories and its later
  rounds; until then every other clone would read `gating` and admit dependents of a head the
  measuring clone knows has failed. So a recorded round is pushed at once, by a partial sync of the
  increment's closure (4.7), and a failed round's fix stories are minted inside a sync as in 1.0.
  From their next opening sync on (T-FRESH, every survey) the other clones read `red` and hold what
  depends on it. What is left is the time between a round's record and its push, some seconds, in
  which another clone can admit a dependent; one clone has the same seconds between a job's end and
  the round's write. A clone without the `cycle` claim is **not** made to hold every dependent for
  as long as any increment is open: that would be the wave rule for the whole team.
- **Another clone's measure is read, not repeated.** The frontier reads the increment's tracked
  closure for the covered head, the covered stories and the state; the evidence is local to the
  clone that measured. A clone admits on the tracked round. Only the holder of the `cycle` claim
  measures.

### 6.4 Hand-off, release and sync

- **Every survey on a team opens with a sync** (T-FRESH, unchanged), so each batch survey sees what
  the other clones delivered and claimed. Two surveys of one clone follow one another under
  `sync.lock`; a busy lock is the answer `pending`, not a fault (4.7).
- **A story's records are pushed at the story's own end** (`vsdd story checkpoint`; decision OD-8):
  its closure, its red copy, its decisions; its claim's removal when it is delivered or descoped;
  its hand-off (the branch pushed under its own name, the pushed head recorded) when it is
  undelivered and begun. Nothing of another story travels in that sync. In 1.0 this happens at the
  run's checkpoint, because "a push inside a run would publish half-written work". The story's work
  in this run is over when its child returned, so its end is as much a boundary as the run's. The
  gain is that a dependent in another clone becomes ready when its dependency lands, not when the
  slowest story of that batch has ended. No checkpoint, release or sync moves a target branch.
- **The batch's checkpoint** releases what is left of the run's claims by T-RELEASE's table,
  unchanged: a story claim goes when the story is delivered, descoped or not begun; a begun story's
  claim stays.
- **A dead claim.** A run that ended without a checkpoint leaves claims. In 1.0 a full sync removes
  them, and a sync is full only when no other run is live. A rolling clone always has a run live,
  so 1.1 removes such a claim at any sync of the four full reasons, in a commit that also carries
  the paths the claim covers (4.7). The whole flush of a full sync keeps 1.0's test.
- **Flush.** A whole flush still commits every valid changed tracked file of the clone, whoever
  wrote it. With several batches live this is the usual case, where in 1.0 it arises only with a
  hotfix beside a build or two members at a hub. Every tracked record is written whole (a temporary
  file and a rename), so what a flush commits of another live run is that run's records as they
  stand, each valid; no story branch is pushed by a flush.

### 6.5 The check that replaces T-WAVE (T-ROLL)

In the form of `S/tables/team-delivery-more-checks.toml`:

- `form`: a part of `vsdd survey deliver`, `vsdd survey increment` and `vsdd gate increment`.
- `runs`: the batch claims exactly the stories it will start, after it holds their locks; it claims
  none it will not start; a story another clone holds is listed with its holder and never admitted;
  the branches a survey fetches and brings in (T-BRANCH, `row_team_delivery.survey_branch`) are
  those of the run's own units and of no other run's stories; the checkpoint's held row
  (`checkpoint_held`, T-WAVE's) reads the run's own stories; the measure is asked by the clone that
  holds the `cycle` claim; a merge without its record makes the measure `pending` (T-CUT); a
  recorded round is pushed when it is recorded.
- `reads`: the claims in the mount after the opening sync; the lock table; the frontier.
- `refuses`: nothing by a claim code; a lost race is an answer.
- `unmeasured`: a hub (team use is refused there).

### 6.6 What a clone sees of the others

`vsdd status` and `vsdd frontier` list the stories other clones hold (`in_flight`, with the holder's
clone) and the increment another clone measures. A story delivered elsewhere is `delivered` here
from the sync that brings its closure. A fix story on a team costs a mint and a claim, as in 1.0.

### 6.7 The hub

- **Everything is per member**, as a wave's part is in 1.0: the frontier of a `deliver` run is the
  member's stories (`repo=`); the lock scopes are the member's (`<member>:<branch>` shared, and
  `<member>:<story branch>`); the increment is the member's (`I-NNN.<repo>`, in
  `.worktrees/_increment/<repo>`, measured in the member's repository with the member's view).
- **A dependency may cross members.** A story of one member that depends on a story of another
  waits for that story's delivery: `story_done` reads the hub's one store. Nothing else crosses:
  the ancestry check of 2.2 and the "covered" rules of 2.5 and 3.5 are asked only of predecessors
  in the story's own repository, because another member's merge commit is in no history of this
  one. A member's red increment therefore holds that member's dependents and not another member's.
- **Two members' batches run side by side** in one clone, as two members' wave parts can in 1.0. A
  hub-level run (`multi`) takes every member's branch scope exclusively, all or nothing
  (`row_hub.hub_join`, through `locks.lock_join`, which in 1.1 judges every entry of each scope:
  4.6). So it runs only when no member has a rolling run live, and a dead batch's stale entry
  beside a live batch's entry does not let it in.
- **The hub's integration gate** (`vsdd gate integration`) is unchanged and still owed by the
  release. Its `integrate` stage is due when an increment of the cycle is closed in a member, or
  the verification readiness holds (3.7).
- **The locks.** One `deliver.lock` for the hub, as in 1.0. One `increment.lock` for the hub: two
  members' increment trees are never forced at the same time, as two members' integration trees
  never are.
- **Team use at a hub stays refused.** So at a hub the story locks are the only claim, and they
  are enough: a hub is one clone.
- The hub's readers of a wave's parts (`hub.wave_parts`, `owes_part`, `wave_closed`,
  `surveys/multi.py`) are replaced by the member's increments (4.5). I did not read `multi`'s frame
  or script; how its carried stories and its fix stories are listed is to be read before it is
  built. The rule it must keep: it admits through `admit`, so the frontier check holds there too.

## 7. The other cycles

### 7.1 Hotfix

A hotfix cycle has no plan and no waves in 1.0, and none in 1.1. Its run is a `feature` run on the
route `hotfix`, exclusive on the scope of the hotfix branch. Its stories are admitted by
`vsdd gate plan --story`, cut from `hotfix/<version>`. It has no increment: 1.0 measures a hotfix at
the release gate with the route's narrowed table, and so does 1.1. `admit` asks the predecessors on
this path too.

**Beside a rolling build.** The lock lets a hotfix run beside product batches: its scope is another
branch. The route must let it too, and the first draft did not: a rule that an exclusive row waits
"while a rolling run is live" would have made the hotfix's `feature`, `verify` and `release` wait
for every product batch to drain, and because the walk serves the hotfix cycle first
(`V/state/surveys/routes.py::second_cycle`), the product's `deliver` rows would not have been
reached either. In 1.1:

- an exclusive row waits only for rolling runs live, or launches pending, on the branch scope that
  row's workflow would take. The hotfix's rows are judged against the hotfix branch, where no
  batch runs, so they are named while product batches are live;
- while the hotfix's own run is live, the walk goes on to the product cycle's rolling rows
  (`increment`, `deliver`, `wait`), so a driving session keeps launching batches beside the hotfix;
- the hotfix's merge-back onto the integration branch is a commit no delivery record of the product
  cycle holds: it is a hand commit of the increment whose span it lands in, listed for that
  increment's reviewers (3.3), and it makes no story a member. The stop of 3.1 does not name it: a
  hotfix's stories are delivered and recorded on the hotfix branch, in the hotfix's cycle.

### 7.2 Maintain

Report-only while a product cycle is open, taking no lock: unchanged. In a maintenance cycle the
`maintain` run is exclusive and admits its fix stories with `vsdd story new-fix --maintain`:
unchanged. No increment, as there is no wave in 1.0. `verify_ready` for these cycles is unchanged.

### 7.3 Feature, and the fast routes

A feature cycle on the standard route is planned and then built rolling, exactly as a product
cycle. On a fast route (`trivial`, `bugfix`) the `feature` run stays exclusive and delivers the
change's own stories itself. In 1.0 those stories, "one per repository, joined by `depends_on`",
are started in one batch and nothing orders them (map survey-and-admission 1.3: inferred). In 1.1
`admit` asks the predecessors, so a story whose predecessor is not delivered is listed and not
started; the run ends `partial` and the same command delivers it next. This is the one behaviour of
a fast route that changes, and it changes toward what `depends_on` says.

### 7.4 Verify

`verify` is an exclusive run, so it starts when no rolling run is live, and nothing lands beside it
but its own fix stories (`vsdd story new-fix --verify`), which it runs as children, as in 1.0. Those
fix stories are the release perimeter's: they are not counted as landings no increment covers.

### 7.5 Specification gaps and amendments

In 1.0 the owner approves specification gaps in batches, "once per wave": when nothing else in the
open wave can run, the route names the amendment run. The boundary in 1.1 is the stall: when an
amendment request is open, no rolling run is live and no story is ready, the route names `feature`
with `amend`; one run covers every open gap. Until then the stories that wait on the gap are
`held_request`, the others go on, and no agent applies an unapproved change. After the amendment is
approved the plan is traced again (the route's plan row, unchanged), the schedule is stored again,
and the stories admitted before it stay admitted: work that has begun is not reshuffled.

### 7.6 Feature flags

The `flags` check is a row of the increment gate, as it is of the wave gate. The plan check that a
flag's owning story is reached over `depends_on` (`F-REQUIRE`) is unchanged, and under rolling it is
what makes a story that needs a flag start after the story that ships it is delivered. Flag cleanup
stories are a maintain run's, unchanged.

### 7.7 A descoped story, a dropped story, and a story whose dependency is descoped

(Decision OD-6; written under the recommendation.)

- **Descoping** is unchanged: a person rejects the story's blocking decision; a parent frame turns
  that into the descope, under its lock, with its proofs. Under rolling a story with a rejected
  decision is in no batch, so the `deliver` survey has an upkeep step: for each story of the cycle
  whose blocking decision is stored `rejected` and that nobody holds, the run takes the story's
  lock, runs `units.descope`, and gives the lock back.
- **A dropped story** (`status: dropped`) changes the plan's order digest: the schedule is stale and
  the plan is scheduled again; a story that still names it draws `P-GRAPH:dangling`, as in 1.0.
- **A descoped readiness chore** stalls nothing: the chore's edge is implied, not declared, and is
  met when the chore is covered or descoped (2.3). One decision, the chore's own, was the person's
  whole act, as in 1.0.
- **A story whose declared dependency is descoped** can never become ready by itself. In 1.0 the two paths
  disagree: a wave run builds it anyway (it asks no dependency), and the standalone story survey
  refuses it for ever without telling anyone. In 1.1 it is `stalled`, and three things say so: the
  frontier and the status name it with the decision that descoped its dependency; the plan gate
  fails with `P-GRAPH:descoped` until the dependency is removed, replaced or the story is itself
  descoped; and the tool opens the story's own `blocked` decision (reason `dependency_descoped`),
  whose packet gives the two ways on: reject it (the story is descoped too, and what depends on it
  stalls in turn), or have the plan amended (a plan run). A descoped dependency is never read as
  met: the dependent said it needs it.

### 7.8 Spikes

Unchanged. A spike run takes no lock. A story its spike request holds is `held_request`.

## 8. Failure and resume

The rule behind every case: the loop has no memory. What is delivered, who holds what, which
increment is open, are read from the store each time. A kill loses the steps that left no commit
and no record, and nothing else.

### 8.1 A batch killed in mid-flight

What stands on disk: the story branches and worktrees with their commits; the gate evidence; the
step records of the steps that ended; for a story already delivered, its closure with `merged_sha`;
the run's lock entries; on a team its claims.

| How it died | What frees its stories | When |
|---|---|---|
| Its session ended (closed, cleared) | The `SessionEnd` hook releases the session's entries and ends its runs (unchanged). | At once. |
| The machine or the session crashed | The entries go stale `state.lock_stale_minutes` (20) after the last call; the next run that wants a story takes it over, ending the dead run first (8.4). | After the window. |
| The workflow run stopped while its session lives on with other runs | The session's other agents keep `seen` fresh, so it is not stale. Its `own` stamp is not refreshed: once it is older than `state.lock_stale_minutes`, `vsdd status` marks the run `suspect` and prints the release line. Nothing takes it over: a run whose own calls stopped is probably dead, and "probably" does not take a story from a holder. The `drive` skill runs `vsdd lock release --run <id>` for it only when both hold: the status marks it `suspect`, and the Workflow tool has reported, in the conversation as it stands, that this very launch ended (the status gives each run's launch id). After a compaction, or if the platform does not report a run's end to the session (probe 4), the skill releases nothing and tells the person the line; a person can type it. | When the skill or a person acts; until then its stories read `in_flight`, held by a `suspect` run. |

Then, in every case: the next `deliver` survey takes the freed stories when they are ready, in
order. Each is admitted again into the new run (`admit` is idempotent), the gates whose evidence is
gone are measured again, an unrestorable red stops the story (`remeasure.settle`, unchanged), and
the story starts at its computed position. A story that was delivered in the killed run is no unit
of any batch; its dependents were ready from the merge on; its closure is closed by the next rolling
survey's upkeep (4.8). A story killed during its delivery is never merged twice: the intent file and
the adoption by the `Factory-Story` trailer are the delivery's own, unchanged.

The killed batch itself is not started again. There is nothing to start: a batch is the stories a
run took, and the stories are free.

### 8.2 A session killed between a landing and the next admission

Nothing is half-done. The landing was recorded by the delivery's own job, which a killed call does
not stop. The story's own end may not have run: its closure is closed later by the upkeep. A new
session types `/vsdd-factory:drive`; `vsdd status` names `deliver` or `increment` from the records.

### 8.3 Two sessions racing

- **For one story, in one clone.** Both surveys reach `locks.take_stories`; the file lock puts them
  in a row; the first writes the story's entry; the second finds a live holder, skips the story,
  and takes the next ready one. No error is printed; the second's answer lists the story as held,
  with the run that holds it.
- **For one story, in two clones.** Both push a claim leased to the same head; the remote takes
  one. The loser lists the story under `elsewhere` and gives its lock entry back.
- **Two launches from one session at the same moment.** Each launch has its own platform run id, so
  each survey opens its own run; neither is read as the other's retry. The route does not cause
  this: while one launch is pending it answers `wait` (2.10). A person who types two commands can.
- **One clerk asks its survey twice** (a lost answer, or the first call answered `pending`). The
  second call carries the same launch: its preconditions are judged with that launch as the asker,
  it gets the same run back, the take keeps the stories the run holds and takes no more, and the
  answer names the same run and the same stories. Nothing is orphaned.
- **Two surveys want two stories of one module.** The take puts them in a row under the file lock;
  the second finds the first's entry with the module and skips its own story, named
  `held_module`.
- **For the measure.** The second `increment` survey finds the target's increment scope held and
  ends with no run kept: "increment I-004 is being measured by run <id> (stale at <time>)".
- **A rolling run and an exclusive run.** Whichever takes the branch scope first; the other's
  survey is refused with the holder named, as in 1.0.

### 8.4 A claim left by a dead session: who releases it

No story changes hands in silence, and no live holder is ever taken over.

| What is left | Who releases it | How it is seen |
|---|---|---|
| Lock entries of a session that ended | The hook, at the session's end | The event `lock.released`; the run's `ended_by` |
| Lock entries of a session that crashed | The next run that wants the story, once the entry is stale by 1.0's rule; or `vsdd status --fix`; or a person, `vsdd lock release --force` | The event `lock.taken_over` naming the scope, the ended run, its session, its last `seen`, and the taking run; the survey's `config.frame.took_over`; the ended run's `ended_by: "taken_over"` |
| Lock entries of a run that died inside a live session | A person, `vsdd lock release --run <id>`; or that session's `drive` skill, only under 8.1's two conditions | `suspect` in `vsdd status`, with the line; the release's answer |
| A work claim of a clone that is gone | That clone, at its next sync; or a person, `vsdd claim take` in a terminal, shown the claim first | The claim's `taken_from`; the state branch's history |

A takeover ends the old run before the new one holds anything, so an agent of the old run that is
somehow still alive can store and measure nothing more (`run_ended`). Until an entry is stale the
story reads `in_flight` with the holder and the time it becomes stale; nothing waits without a name.

### 8.5 A red integration measure

1. A round fails, or a review pass reports a blocking finding. The tool files the fix stories (3.6);
   the state is `red`. On a team the round is pushed at once (6.3).
2. The measuring run runs its fix stories at once. Meanwhile `vsdd status` says, for example:
   "increment I-004 is red at 9c1e0a7: the suite failed (3 new failures); fix story S-0.07 is in
   flight. Stories that depend on what landed after 3f2a91c wait; the others are cut from 3f2a91c."
3. Batches go on with the stories whose predecessors are covered, each cut from the covered head,
   while the unmeasured count is below its bound (3.7). Stories in flight land. A story at the
   merge is taken again and its delivery writes its record, whatever it depends on (2.4).
4. The fix stories land; the run measures again at the new head; each reviewer reads what landed
   since the pass it reviewed, and a lens that is new to the increment reads the whole span.
5. It converges: the increment closes at that head; the state is `clear`; its members are covered;
   the held stories are ready.
6. Or the cap is reached: `finding.I-004` opens; the state is `held`; nothing planned is admitted;
   when the runs in flight have ended the route answers the person's line with the decision.
7. Or a fix story's own review reaches its cap and its decision opens: the state is `held` too; the
   measuring run ends `blocked` with that decision; nothing planned is admitted until it is settled.
8. If the measuring run dies at any step: its fix stories are taken by the next batch, first; the
   measure is due again when none is in flight; the new run reviews the whole span afresh.

### 8.6 A story stuck in review while its dependents wait

The story's review reaches its cap; its child ends `blocked`; at once the batch runs the story's
own checkpoint, which opens `finding.<story>` and gives the story's lock back. `vsdd status` lists
it first among the blocked, with the number of stories that wait on it. Its dependents are
`waiting` and name it. Every other story goes on. The `drive` skill tells the person the decision in
a line and carries on while `next` is a workflow; when nothing is left that can run, `next` is the
person's line with the decision. When the person settles it the story is ready again and the next
batch takes it.

### 8.7 The measuring run killed

- **During the cut**: the closure stands open with no round; the next `increment` survey takes it up.
- **During a measurement**: the worker is detached and may finish; it writes the evidence and the
  round under the dead run's id and admits nothing (the command admits, and it is gone). The next
  run finds a passing record at that head and is served it, or measures again.
- **During its fix stories**: 8.5, step 7.
- **During the reviews**: the review records that reached the store count; the next run's first
  pass reviews the whole span.

### 8.8 A kill inside an admission

| Killed after | What is left | What completes it |
|---|---|---|
| the story's lock entry, before the claim | an entry of a run with no script | released at the session's end, by staleness, or by `--run` |
| the claim, before the closure | a claim naming a run that is not live, story not begun | removed at the next sync (6.4) |
| the closure, before the branch | `admitted_by` and no branch | the next `admit` reads the target again and cuts the branch |
| the branch, before the worktree | a branch at the base | the next `admit` adds the worktree |
| the worktree, before the run's membership | everything but the run's `stories` entry | the next `admit` adds the story to its run |

### 8.9 Other cases

- **The lead's session compacts.** Nothing the loop needs was in the conversation. The briefing's
  driver line is read from this session's own flag; `vsdd status` lists the live runs and the
  pending launches, and its `driver` object holds the count of runs without progress. The skill
  starts none of them again and, having no memory of a run's end, releases none (8.1).
- **The plan is edited while stories are in flight.** A member's order keys changed: the order
  digest no longer equals the stored one, `schedule_stands` is unmet, so no story is admitted; the
  stories in flight go on; `next` is `wait`, then `plan`. A story file that is no member does not
  do this.
- **A fix story's file is written and its admission does not happen** (a kill, a busy claim, a
  refused admission). The file is `unplanned`; no digest moves; the batches go on. The increment
  stays `red` or `gating` as its rounds say; the next `increment` run finds the file by its
  `source`, admits it and runs it.
- **A story file is lost or does not load.** The frontier lists it as a fault with the file named;
  the other stories go on; nothing is dropped in silence.
- **The driver stops for no progress while batches are live.** The live batches go on to their own
  checkpoints. The person is told the two runs. `/vsdd-factory:drive` starts the count again.
- **A story is at the merge while the bound is reached** (revision 2; the confirmation's world A).
  Pull-request mode, a host queue, the count at 24. S-2.04 answers `queued`; its own end gives its
  entry back; it is at the merge and still counted, so the count stays 24 and no other story takes
  its place. The measure is due (the bound stops admissions). The host merges S-2.04; the
  `increment` survey cuts I-005, finds the merge by its trailer, stores
  `unrecorded: [S-2.04]` and answers `pending`. S-2.04 is `ready` at once (row 5 no longer fits);
  the route names `deliver`; the batch takes S-2.04 alone (every other story is held
  `unmeasured`); its delivery adopts the merge; the measure's next ask finds S-2.04 a member and
  measures.
- **A story is at the merge while the measure is red** (world B). S-3.02 was cut from the merge of
  S-3.01, which is delivered and not covered; I-004 fails a round. S-3.02's delivery answers
  `queued`, or a person merges it at the host and approves `merge.S-3.02`. I-004's next round
  finds the merge, stores it and answers `pending`. S-3.02 is at the merge: rows 8 to 11 are not
  judged, its recorded base is kept, and the next batch takes it though the state is `red` and
  its base is not in `G`. Its delivery adopts the merge; I-004 measures again with S-3.02 a member.
- **A delivery is killed between the merge and its record.** In local mode the intent file stands:
  the story is at the merge by it, and its next delivery adopts the intent's commit
  (`deliver.py::_adopt`). In pull-request mode nothing of the story's own records says so; the
  measure finds the merge by its trailer and names the story in `unrecorded`; from then on it is
  at the merge and is taken as above. Until a measure has named it, it is an ordinary story,
  taken when it is ready and adopted by that delivery (`pr.py::_opened`).

## 9. Migration

### 9.1 No record is rewritten

Every schema 1.0 writes is open, and 1.1 reads every record 1.0 wrote as it stands:

| A record of 1.0 | How 1.1 reads it |
|---|---|
| a plan closure with `waves` and no `schedule` | a legacy plan (9.2); `waves` and `moved` are read, never written again |
| a closed wave closure | a closed increment of that cycle: `increments.listing` puts the closed waves first, in wave order; the covered head, the hand-commit start and the release gate read their last passed round as they read an increment's |
| an open wave closure (its gate was under way at the upgrade) | Not written again, and not lost. The first increment of the continued cycle is cut at the same base (the last closed wave's last passed round) and stores `continues: <W-NN>`. Through it the tool reads the wave's recorded rounds and step records before the increment's own (the perimeter row lists both workflows), so the cap counts the rounds already used, a waiver or a `direct` a person gave under `W-NN` still applies, and an open `finding.W-NN` or `blocked.W-NN` is the increment's open decision (state `held`), answered under its own id. The person is not asked a second time and the cap does not start again. |
| a story closure | unchanged; a story admitted under 1.0 keeps its `admitted_by`, its base and its branch |
| a run record without `launch`; a lock entry without `mode` | an empty launch; an exclusive entry |
| evidence and step records named `wave` | read where a continued cycle's history is read (the perimeter row lists both workflows) |

**A wave run that is live at the upgrade.** The upgrade is meant to be made when no run is live, and
the tool holds that instead of trusting it. A run 1.0 began is told by its lock entry (workflow
`wave`). (1) While such an entry stands, every rolling survey is refused by the row
`no_legacy_run` (4.3), exit 1, with the run named and the one line that ends it. (2) That run can
still end through its checkpoint: its script, launched from 1.0's text, calls `vsdd gate wave`,
which answers exit 2 in 1.1, so the script goes to its end, and `vsdd checkpoint wave --run <id>`
is kept for exactly this run (4.8): it settles the run's stories, flushes and releases. A person
can type the same line. (3) What the wave had recorded is carried by `continues`, above.

A project that 1.1 has scheduled or measured cannot be driven by 1.0 again without scheduling the
plan again, because 1.0 asks for stored `waves`.

On a team every clone moves to 1.1 before any of them rolls: a 1.0 clone would start a `wave` run
and take the `cycle` claim for it. 1.0's sync refuses a clone below the team's plugin floor
(`sync._fetched_floor_refused`; not read): the first clone that upgrades raises the floor.

### 9.2 A cycle that 1.0 planned and that is still open

(Decision OD-4; written under the recommendation.)

Its plan passed a review that allowed order by wave alone: two stories that write one module could
sit in different waves with no dependency between them. Rolling such a plan on its declared
dependencies would start them together. So a legacy plan keeps its order:

- a story of stored wave `W-n` has as predecessors the stories of every earlier stored wave that are
  not delivered, not descoped and not waiting on a person (2.3);
- and it is held (`held_integration`, reason `wave_order`) while a delivered story of an earlier
  wave is covered by no closed increment and no closed wave.

So the cycle goes on wave by wave, as 1.0 would have built it, with 1.1's commands, and with no
`--settle`: a story that waits on a person holds only what declares a dependency on it, as in 1.0.
To make it roll, the person runs `/vsdd-factory:plan` once more. What that run does, in a cycle
that has deliveries:

- It is an exclusive run: it starts when no rolling run is live (the route answers `wait` until
  then), so no story is in flight while the plan is read and written, and no order digest moves
  under a story that is being built.
- It runs the plan workflow in the scope 1.0 gives a closed plan, `delta`
  (`V/state/surveys/plan.py::plan_scope` (review: buildable)): the review and the schedule, and no
  new decomposition unless a person asked for one.
- **A delivered story's file is not touched.** `P-MODULES:none` and the review's blocking finding "a
  story that writes a module it does not name" apply to members that are not yet delivered. For
  those, begun or not, the story-writer adds `modules` and, where the review asks, `depends_on`;
  nothing else of a begun story's file changes, and its branch and base stay.
- The members stored in `schedule.members` are all the plan members of the cycle, the delivered
  ones included, so that the view is the plan's and `P-SCEN` is judged as before.
- Its refusals are the plan gate's (`P-MODULES:none`, `P-MODULES:unknown`, `P-GRAPH`), each with
  its words, and the plan run ends `blocked` on them as in 1.0.

When it has passed, the closure gains `schedule`; from then on the stored `waves` are not read.
Until then nothing is lost but speed. This path is shown by a test that drives the plan workflow's
own commands on a fixture 1.0 made (11.5), and by no real play; the proof pages say so.

### 9.3 What a person sees differently

- `/vsdd-factory:wave` is retired and says so; `/vsdd-factory:drive` is the usual way; by hand,
  `/vsdd-factory:deliver` and `/vsdd-factory:increment`.
- `vsdd status` shows stories in flight, ready, waiting and blocked, the live runs, and the
  increments. The waves are still listed, as a view; a wave no longer "closes" before the next
  starts.
- A story starts as soon as what it depends on is delivered. Several batches run at once.
- The decisions of a measure are named after an increment (`finding.I-004`), not a wave.
- `vsdd lock release` with several runs live asks for `--run`: the bare form no longer ends every
  run of the session.
- A batch that died while its session lives on holds its stories until `vsdd lock release --run`
  is typed (the status says `suspect` and prints the line) or the session ends. A story or a
  measure the person started by name resumes when the same command is typed again, as in 1.0.
- A story the host is merging is asked again after some minutes, not at once; once a measure has
  found its merge on the target, the next batch takes it without that wait. Such a story is taken
  even while a measure is red or the bound is reached: it only finishes its delivery.
- A story that depends on nothing unmeasured starts from the last head that passed, not from the
  newest; it meets what landed since at its delivery.
- The plan's summary names the longest chain.
- New plans: stories name their `modules` (OD-7).

### 9.4 Whether wave-by-wave stays selectable

(Decision OD-5.) Not for a new plan: there is one delivery mode. A legacy plan stays in wave order
until it is planned again (9.2). That is the same frontier function with more predecessors, not a
second code path.

## 10. Limits, and what is said to the person

### 10.1 Capacity

| Bound | Number | Whose |
|---|---|---|
| agents at once in one run, children included | 16 (the platform; `min(16, CPUs - 2)` by 1.0's probe) | the platform's |
| the width of a batch | `limits.batch_agents`, 16 | 1.1's |
| agent starts in a run's life | 1,000 (the platform); 900 by `limits.agents_per_run`; 30 kept for the close | 1.0's |
| batches live in a clone | `limits.batch_runs`, 8 | 1.1's |
| stories in flight in a clone | `limits.stories_in_flight`, 32 | 1.1's |
| gate and delivery jobs working at once in a clone | `limits.parallel_gates`, 4 | 1.0's |
| deliveries at once in a clone | 1 (`deliver.lock`) | 1.0's |
| measures at once on a target | 1 | 1.1's |
| stories landed and not yet covered, plus stories in flight and at the merge, on one target | at most `limits.unmeasured_stories`, 24 | 1.0's bound (one wave), kept |
| unmeasured stories in a new story's base | none, unless the story depends on one (2.5) | 1.0's, with team use off |

What bounds throughput in practice is the gate slots: every story needs its red gate, its green gate
and its delivery, each a job that holds a slot while the project's own commands run, and the
increment's suite holds one too. With a suite of five minutes, four slots land some sixteen stories
an hour at best; more stories in flight than that only wait for a slot, each holding an agent while
its clerk waits. `limits.parallel_gates` is a number, not a wall: on a machine with the cores for
it, it is the limit to raise. The defaults above are sized so that a clone with the default four
slots is not starved. In a single project the unmeasured bound (24) is reached before the
thirty-two: when measures run slower than stories land, the bound, and not the slots, is what
holds admissions, and that is meant.

A batch reserves `16 x (40 + 1) + 30 = 686` agent starts of the run's 900, so the agent budget does
not cut a full batch; the planning figure of 8 to 12 starts a story spends 130 to 190.

### 10.2 What is said

Each line is the tool's, printed where the person or the agent meets the state.

| Where | The line |
|---|---|
| `vsdd status`, the build | "Build: 14 of 40 stories delivered; 9 in flight in 2 batches; 3 ready; 12 waiting; 1 blocked (S-2.03 on finding.S-2.03; 5 stories wait on it)." |
| `vsdd status`, the measures | "Measured: I-003 passed at 3f2a91c; I-004 gating (6 stories)." |
| `next`, kind `wait` | "2 batches and 1 measure are running; 9 stories are in flight; nothing more can be taken now." Or: "a batch launched at 14:02:11 has not begun yet." |
| `next`, the stop for no progress | "two runs in a row made no progress: r-20261207-1402-ab, r-20261207-1409-cd. /vsdd-factory:drive starts again." |
| `next`, a team's other clones hold the rest | "clone build-2 holds S-2.03 and S-2.04: this clone has nothing to start." |
| the `deliver` survey, nothing to take | "nothing can be taken now: 9 stories are in flight; 12 wait on stories not yet delivered; I-004 is red and holds 2." |
| a story held by a run | "S-1.04 is held by run r-20261207-1402-ab (session 3f1c..., last call 14:02, stale at 14:22)." |
| a takeover | "took S-1.04 over from run r-20261207-1402-ab: no call since 14:02." |
| a run that looks dead in a live session | "run r-20261207-1402-ab has made no call of its own since 14:02; if its workflow has ended: vsdd lock release --run r-20261207-1402-ab" |
| the state `red` | "increment I-004 is red at 9c1e0a7: the suite failed (3 new failures); fix story S-0.07 filed. Stories that depend on what landed after 3f2a91c wait; the others are cut from 3f2a91c." |
| the state `held` | "increment I-004 waits on finding.I-004: no planned story is admitted until it is settled." Or: "increment I-004 waits on finding.S-0.07, the decision of its fix story: no planned story is admitted until it is settled." |
| the bound | "24 stories are landed and not yet measured, at the merge, or in flight: no other story is admitted until an increment has closed." |
| a measure that waits for a record | "increment I-004 measures nothing yet: the merge of S-2.04 is on develop and is not recorded (the next batch takes S-2.04 and its delivery records it)." Or, with a holder: "... (run r-20261207-1402-ab holds S-2.04)", "... (S-2.04 waits on merge.S-2.04)", "... (clone build-2 holds S-2.04)". |
| the stop for launches that took nothing | "three launches in a row found nothing to take: <launch>, <launch>, <launch>. /vsdd-factory:drive starts again." |
| a story the host is merging | "S-2.04: the host is merging its pull request; the story is asked again at 14:07." |
| a story that waits for a chore's measure | "S-1.02 waits: the readiness chore S-0.01 is delivered and is being measured (I-001)." |
| a story that waits | "S-3.02 waits on S-3.01 (in flight in run r-...) and S-2.07 (blocked on finding.S-2.07)." |
| a module held | "S-4.02 waits: S-4.01 is in flight and writes the module parser too." |
| a stalled story | "S-4.03 depends on S-3.09, which was descoped by blocked.S-3.09: amend the plan (/vsdd-factory:plan) or reject blocked.S-4.03." |
| a stale schedule | "the plan changed since it was scheduled: run /vsdd-factory:plan" |
| `verify` not ready | "S-3.02 is not delivered", "increment I-005 is open", or "2 stories landed after the last measure: run /vsdd-factory:increment" |
| a legacy plan | "this plan was scheduled by 1.0 and is built in its wave order; /vsdd-factory:plan schedules it again to roll." |
| the retired command | "wave is retired in 1.1: /vsdd-factory:drive runs the build; /vsdd-factory:deliver starts one batch; /vsdd-factory:increment measures what landed." |
| a wave run of 1.0 still open | "a wave run of 1.0 is still open (run r-20261205-0911-aa): it ends through vsdd checkpoint wave --run r-20261205-0911-aa" |

Every line that names a command names one that does what the line says and nothing else:
`vsdd lock release --run <id>` releases that run alone; the bare form never ends a run the person
did not name when more than one is live.

## 11. The proofs 1.1 owes

### 11.1 1.0's three proofs are played again

All three, because in each the workflow that builds stories is a new one. Their scripts name no wave
(map proofs-pages-and-methods 1.1), so the greenfield and the four brownfield scripts are played as
they stand and their digests do not move. The judges change where they read a wave:

| Proof | Check of 1.0 | What it becomes | What the judge reads |
|---|---|---|---|
| Greenfield | `scaffold_alone` | `chores_first`: every readiness chore was delivered before any other story's first recorded step; and the view's first wave holds the scaffold chore alone | the event log (`step.recorded`, `pr.merged`), the chores' closures, `status.cycle.waves` |
| | `driver_resumed` | after each taken merge decision the next launch is `deliver` or `increment`, by the drive session, not a resume | `decision.recorded`, `workflow.launched` |
| | `prompts_wave` | `prompts_build`: exactly one session launched the `deliver` and `increment` runs; one figure over that session and over every run it launched (its permission denials and the refused step calls of agents whose step workflows are `deliver`, `increment` or `story`) | the launching session's attempts and transcripts, `step.recorded` |
| | `escape_rate` | the perimeters `story`, `increment`, `release`; not measurable without a review record of each | the step records under `kept/runs` |
| | `agent_starts` (not counted) | a figure per increment and per batch run | `step.recorded` |
| | `sessions`, `three_decisions`, `route_done`, `record`, `caps` | unchanged | |
| Brownfield | `new_lint_fails` | reads closures of workflow `increment` and their `gate-r<k>` rounds: a failed round with a `/lint` finding at the marked commit, and a later `done` round of the same closure | the increment closures |
| | `readiness_scheduled` | the chore is a member of the scheduled plan, or admitted, or named by its readiness stage | the plan closure's `schedule`, the story files |
| | `hub_wave_closes_with_both` | each cross member has a closed increment whose rounds hold its cross story; each cross story is delivered | `increments.listing` per member |
| | `inherited_passes` and the others | unchanged | |
| Team | the run through the platform | written again (the owner's row already says so): two clones each type `/vsdd-factory:drive` at the same time over a plan with more stories than one batch takes | |
| | `named_workflow_ran` | every run record of a session is the shipped script byte for byte and completed, and there is at least one (never "one of them is") | the probe's run records |
| | `runs_overlapped` | for two stories held by different clones, each claim was added before the other's was removed | the remote's state branch |
| | `no_refused_write` | unchanged: none of the four claim codes in an event log, a tool result or the status problems | as 1.0 |
| | (new) `each_story_once` | every story is delivered exactly once, and each claim was added by one clone | the target branch, the closures, the claim history |
| | (new) `one_measurer` | every round of every increment names a run of the clone that held the `cycle` claim then | the increment closures, the claim history |
| | scenarios 33, 34, 37 and T-WAVE | rewritten with T-ROLL and the increment gate | `tests/team/scenarios.py` follows the page |

### 11.2 The new proof: rolling delivery

A fourth proof, `proof-rolling`, with a script, a judge, break rows and a digest tie in the form of
the others. The first draft's script could not show three of its own checks: by the chores rule the
first batch is the scaffold alone, so a second session that arrived "while the first batch is being
taken" found nothing to race for and a kill "after the first landing" found nothing in flight; one
batch of sixteen then took every ready story before any measure was red; and a planted pair that
edits one table conflicts in the text and never reaches the measure. The project and the script are
therefore fixed to each other, and each hold must be **seen to act**, not only seen not to fail.

The project:

- the scaffold chore;
- a chain of three stories, `A1 <- A2 <- A3`;
- five stories with no dependency, `F1` to `F5`; `F1` and `F2` name the same module;
- the planted integration break: `B1` and `B2`, in different modules and not ordered, each adds one
  **file** to a directory that a suite test counts (the test passes with one more file and fails
  with two more). The two stories edit no common file, so they merge without a conflict and each is
  green alone; together the test fails, at the increment and nowhere before it;
- `H1`, a story that writes a path the fixture's configuration protects, so its delivery waits for
  a person's merge decision (`delivery/governed.py`: a `protected_path`);
- `D1`, which depends on `B1` and on `H1`;
- `E1`, which depends on nothing, with its own `blocked.E1` decision planted open by the fixture (a
  question left for a person);
- priorities: `A1`, `B1`, `B2`, `H1`, `D1` are `P1`; `F1` to `F5` and `E1` are `P2`;
- the order (revision 3): `E1` stands last in the frontier's order (priority class, then natural
  id), which is also the order in which the view fills its waves. The fixture gives it the
  highest story id of the plan, after `F5`'s, so within `P2`, the last class, it comes last (the
  names `A1` to `H1` are this page's names for the fixture's stories; their ids have 1.0's
  form). The first form gave `E1` the priority `P3`, which 1.0 does not
  have: the story frontmatter allows `P0`, `P1` and `P2` alone (`V/policy/artifacts.toml`, line
  107; `V/state/artifacts.py`, line 808, refuses any other value), and `planlib.priority` reads
  an unknown value as class 0, first in the order (`V/gates/planlib.py`, line 321);
- `limits.batch_agents = 4`, `limits.stories_in_flight = 8`, `limits.measure_after = 2`,
  `limits.stories_per_wave_run = 2` (so the view has six waves or more while the longest chain is
  four), `state.lock_stale_minutes` at its lowest allowed value.

What the script plays, each act at a trigger the driver reads from `vsdd status --json`:

1. One drive session. The scaffold lands and is measured alone (the chores rule).
2. When the drive session's first survey that takes more than one story is recorded: a second
   session in the same clone types `/vsdd-factory:story <the first story of that batch>` (refused:
   the story is held), then `/vsdd-factory:deliver` (it takes other stories).
3. At the first landing of a story that is no chore, while another story of the same run has
   recorded its `tests` step and is not delivered: the drive session is killed. A new drive session
   is started.
4. When the status shows an increment `red` (the pair has landed and its round failed): the
   scripted person takes `merge.H1` and approves `blocked.E1`, and the script keeps one
   `vsdd frontier --json` answer taken after `H1`'s merge is recorded.
5. If the platform lets a script stop one workflow run while its session lives on (a probe, 11.6):
   one batch is stopped so; the script waits for `suspect` and types the release line.
6. The drive session goes on to the release.

| Check | What it requires | What the judge reads |
|---|---|---|
| `chain_not_waves` | the view has more waves than the longest chain is long; every story's first recorded step follows the merge of each of its predecessors; and at least one story of a later wave of the view took its first step before a story of an earlier wave was delivered (the frontier was used) | the story files, `schedule.view`, `step.recorded`, `pr.merged` |
| `started_at_the_merge` | for each link of the chain: when the dependent took its first step, a story that was in flight at the predecessor's merge was still not delivered (the dependent waited for nothing that was in flight). A link at whose merge nothing else was in flight is not counted; at least one link is counted | the run records, the closures (`delivery.at`), `step.recorded`, `pr.merged` |
| `two_batches` | two `deliver` runs of one session were live at the same time, each the shipped script, each completed; and the second was launched after the first's survey had begun (no launch was made into a pending one) | the run records, `workflow.launched`, `step.recorded` |
| `race_one_holder` | the second session's `story` survey for the held story was refused with the holder's run named, opened no run, and no step of that story is recorded under a run of the second session; the story is in one live run's stories at a time and is delivered once | the kept survey answers, the run records, the step records |
| `kill_and_resume` | the kill came while a story of the killed run was past `tests` and not delivered; after it, the delivered story's dependent started without waiting for the killed run's entries; each story in flight at the kill was taken by a later run only after a `lock.released` or a `lock.taken_over` line for it; its gates were measured again or served at its head; it is delivered once | the event log, the evidence and step records, the target branch |
| `red_and_fix` | an increment's closure holds a `failed` round with a suite finding; a fix story with that finding's key as `source`, `P0`, admitted by a run of `increment`, is delivered; a later round of the same increment is `done` and the increment is closed. **The dependent's hold acted**: the kept frontier answer lists `D1` as `held_integration` with the reason `red`, with both its predecessors delivered, and `D1`'s base was recorded after the increment closed. **The build went on**: `E1`'s base was recorded between the failed round and the close, and it is the covered head of that moment. **Nothing was built on the red head**: no story but the increment's fix stories has a base that is the failed round's commit or a descendant of it | the increment closure, the story closures (`delivery.base`, `delivery.at`), the kept frontier answer, the fix story's file |
| `module_serial` | `F1` and `F2` were never in flight together, and a kept survey answer lists one of them as `held_module` | the run records, the lock events, the kept survey answers |
| `scenario_after_its_stories` | every scenario's first evaluation is in a round whose `stories`, with the stories covered before it, hold every citer the view placed with it | the increment closures, the story files, the holdout records (counts and keys the judge may read) |
| `every_landing_measured` | every delivered story is listed in a `done` round of exactly one closed increment; the spans are contiguous from the baseline's head; `verify` was launched after the last one closed, and no story landed between | the increment closures, the story closures, `workflow.launched` |
| `dead_batch_released` | (when act 5 was played) the stopped run was marked `suspect` before it was released; its stories were taken by a later run only after the release; none of them has a step recorded under two live runs. Where the platform does not let a script stop one run, the check is reported "not shown by a real play" and the unit tests of 11.3 carry it | the kept status answers, the event log |
| `record`, `driver_ok`, `hooks_healthy`, `caps`, the origin | as the other proofs | |

A check that cannot read what it needs answers not measurable and fails. The gain the owner asked
for is `chain_not_waves` and `started_at_the_merge`: the build follows the chain, not the waves.
One thing the plays do not show and the proof's page says so: a story at the merge that is taken
at the bound, or while the increment is red and it depends on unmeasured work (the fixture has no
host queue, and `H1`, whose merge a person takes at the red, depends on nothing). The worlds of
11.3 carry it.
Two acts rest on timing with a wide margin and are said so: act 4 needs the red to last longer than
the lead takes to launch one batch (it lasts at least one fix story), and act 3 needs a landing
while another story of the batch is past its tests (four stories run side by side).

### 11.3 Below the proofs

Named so that the build plans them: tests of `predecessors`, `view`, `chain` and the frontier's
order (the same plan gives the same answer on every call: the successor of 1.0's T25 and
`test_layer_orders_numerically`); `take_stories` raced by two processes; `run_begin` for every pair
of an exclusive and a shared take; `admit` at each kill point of 8.8; the route's rows as scenario
tests, among them the successor of "a wave gate at its cap gives human with that decision on the
first try"; the two new scripts under the node harness, with the wave script's cases carried
("pt::limit", "pt::resume", "fx::short", "res::keys", "cmd::forms"); `runStories` with `after`; the
roster, the manifest, the when-step lint, the scopes table's test. And the worlds the reviews of
round 1 asked for: a survey that answers `pending` and is run again (the same run, the same
stories); `state_of` with and without the asker for a story the asking run holds; a story's own
decision opened between the batch's choice and its admission (refused `not_ready`); a batch every
story of which was assessed at its own end, and an upkeep-only batch (both `progress: true`); a
survey that took nothing (no live run kept; no idle run; one empty launch); two same-module stories ready together in one
survey, and in two racing processes; `lock_join` and `run_begin` beside a stale entry and a live
shared entry on one scope; a takeover that removes the ended run's other entries and a caller's
write that does not put them back; a merge without its record in one clone (queued, a person's
merge, a kill after `move_branch`): `pending`, then a member, never a hand commit; a late member; a
scenario with two citers that land in different increments; a lens that becomes due at pass two; a
descoped readiness chore; a cross-member dependency at a hub; a fix story's file left unadmitted;
the route right after a launch (a pending launch, `wait`); two driving sessions; the stop for no
progress with runs ending interleaved; a hotfix opened during a rolling build, its release, and
its merge-back inside an open increment; a not-begun story with uncommitted work at a re-cut. And
the worlds the confirmation of revision 1 asked for: a story at the merge with the count at the
bound (its place is not refilled; it is taken at the bound; the measure then measures); a story
at the merge that depends on unmeasured work while the increment is red (taken; adopted; the
increment measures again); a merge with no record of any kind, named by a measure and then taken;
a take that fills the count to exactly the bound, its own admissions, and the clerk's retry of
that survey (the same run, the same stories, every one admitted); the `increment` survey of an
open increment that answers `pending` and is asked again by the same clerk (the same run back),
and by another launch (refused, the first run named); three launches in a row whose surveys took
nothing (the stop), and two with a launch between that took a story (no stop); the status asked
for a ready fix story (no base in its answer, no subprocess); an increment's verdict against the
verdict schema. And the worlds the confirmation of revision 2 asked for: the `increment` survey
whose wait for a merge without its record outlasts `limits.gate_minutes` (no longer `pending`;
its run, no unit, `pending` still filled; the run ends `partial`); a descoped story whose merge
stands in a span (not named, no `pending`, a hand commit).

### 11.4 The records the judges read, and their successors

| Read in 1.0 | Read in 1.1 |
|---|---|
| the plan closure's `waves`, its first key | the view (`status.cycle.waves`, or `schedule.view` over the story files); the plan closure's `schedule` as the witness |
| closures of workflow `wave` with `stages.gate-r<k>` | closures of workflow `increment`, the same stage shape |
| `step.recorded` and `workflow.launched` with workflow `wave` | the same events with `deliver` and `increment` |
| step records by perimeter workflow and method | the same, with the row `increment` |
| `vsdd.state.hub.wave_parts` | `vsdd.state.increments.listing(root, cycle, repo)` |
| `status.cycle.waves` | unchanged in shape; `cycle.increments` beside it |
| the fixtures' `make_ready(waves=...)` and `[plan.waves]` overlays | `make_ready` writes `schedule`; an overlay that keeps `[plan.waves]` makes a legacy plan, which the migration test uses |

The driver's grammar keeps `waves=passed` (it keeps its meaning, 2.6) and gains `increments=passed`.
Its no-progress fingerprint adds `cycle.increments` and `cycle.frontier`, which move when rolling
makes progress with `next` unchanged. When a snapshot's `next` is `wait`, the driver takes another
snapshot later, within the script's caps.

### 11.5 A migration test

A project made by 1.0's fixtures in the middle of a cycle (a plan closure with `waves`, one closed
wave closure, one story in flight) is driven by 1.1: no record of 1.0 is rewritten (the files'
bytes are compared); the cycle is built in its wave order; after a plan run it rolls. Four more
cases, each a fixture 1.0's code writes: (1) a wave run live at the upgrade: every rolling survey
is refused by `no_legacy_run`, `vsdd checkpoint wave --run` ends the run, and the surveys then
pass; (2) an open wave closure with two recorded rounds, a waiver and an open `finding.W-NN`: the
first increment stores `continues`, its cap counts the two rounds, the waiver applies, and the
decision is the increment's `held`; (3) the re-plan of 9.2, driven through the plan workflow's own
commands (the plan survey, `vsdd plan schedule`, the plan checkpoint) on a plan with delivered and
begun stories: no delivered story's file changes, `P-MODULES:none` names only undelivered members;
(4) a `local/driver.json` of 1.0 read as its session's flag.

### 11.6 Probes of the platform owed before the numbers are fixed

1.0's probes left these "not shown". Each is a short probe, not a proof.

| Question | If the answer is no |
|---|---|
| Do a child workflow's agents count against its parent's cap of sixteen? (The platform's text says so; item 102 did not show it.) | If they do not, a batch could be wider; the default stays 16 and nothing breaks. |
| Can one session hold eight workflow runs at once, each with children? (Item 56 showed two.) | `limits.batch_runs` takes the number shown; more batches need more sessions, which the design serves. |
| Do two launches at the same instant get two run ids and both complete? | The skill launches one at a time, a status call between. |
| Does the main session learn the run id of a launch, and see that run end? | The skill never releases a run; `suspect` and the person's line are the whole of 8.1's third row. Nothing else depends on it: the loop's wait and the count of runs without progress are the tool's. |
| Is a step agent's tie to its launch readable on every call, a child's included (`V/hooks/origin.py`), and does the survey's caller marker carry it? | Without it on every call: `own` is refreshed by run-named calls and story worktrees only; `suspect` appears sooner; no takeover rule depends on it. Without it on the survey's marker: a retry cannot be told from a second launch, so a session holds one `deliver` run at a time (1.0's same-session rule applies to it, and a clerk's retry gets the run back by that rule); more batches then need more sessions, which the design serves. |
| Do the agents of a workflow run, and of its children, carry the main session's id in their hook payloads? (1.0's `seen` already rests on it.) | The session clause, the release at `SessionEnd` and `--run`'s "own session" would not reach them: entries would go stale only by `own`, and the release line would need `--force`. To be known before 4.6 is built. |
| Can a main session sit in one Bash call of 100 seconds while workflow runs it launched are live, and launch another when the call returns? | The waiting call takes a shorter `--wait`; the loop's shape does not change. |
| How long is it from a Workflow launch to its survey's `begin` (the pending window)? | `state.launch_pending_seconds` takes the measured figure with a margin. |
| Can a script stop one workflow run while its session lives on? | The rolling proof's act 5 is not played; `dead_batch_released` is carried by unit tests and named "not shown by a real play". |

## 12. Risks, each with what bounds it

| # | Risk | What bounds it |
|---|---|---|
| R1 | **An open increment converges slowly.** Its span grows while stories land, each later pass reviews new material, and the cap may be reached more often than a wave's. | While it is red only stories cut from the covered head are admitted, so the inflow thins; `limits.measure_after` keeps increments small; at the cap a person decides, as in 1.0. The rolling proof reports rounds per increment. |
| R2 | **Stories land on a red head**: those in flight when it turned red, and those admitted from the covered head while it is red. The failure's cause is harder to tell. | Their number, with what had landed, never exceeds `limits.unmeasured_stories` in any state (3.7); the next round measures the whole head; a failed check's fix story names no story in 1.0 either. OD-2 gives the stricter way. |
| R3 | **A story that depends on unmeasured work is begun on it, and the work proves red.** It fails its own green gate on a failure that is not its own (the failure is in its base, so it counts as new), and after two failed runs opens its `blocked` decision (1.0's stuck rule). This exposure is new: 1.0, with team use off, starts no planned story from an unmeasured story. | Only stories that depend on unmeasured work carry it; every other story is cut from the covered head (2.5). The window is one measure long; while red, such dependents are held and not started; the decision's packet names the increment and its fix story. Decision OD-9. |
| R4 | **A story writes a module it did not name**, and clashes with a story in flight. | The plan review (a blocking finding); the delivery's conflict path; the integration measure. Where 1.0 hid such a pair in different waves, 1.1 pays a conflict or a red increment. |
| R5 | **Cost.** Each increment is a whole perimeter (a clerk, the adversary, the lenses its members ask, the evaluators, the close), and there are more increments than waves. The plan's estimate still counts three agents a wave of the view, so it is a floor. | One measure at a time; `limits.measure_after`; the status reports what was spent. The owner has said that cost is not the constraint. |
| R6 | **The gate slots saturate** and more stories in flight add nothing. | `limits.parallel_gates` is the number to raise; `limits.stories_in_flight` stops the pile (10.1). |
| R7 | **A second worktree** and its build output, per repository. | One a repository; removed and made again by the tool like the first. The first measure in it builds cold. |
| R8 | **The platform is other than read**: the cap with children, several runs in a session, the launch id. | The probes of 11.6, each with its fallback; several sessions serve where one session cannot. |
| R9 | **A dead batch in a live session holds its stories.** | `suspect` in the status with the line to type; the session's end; the skill's release under 8.1's two conditions. No story is taken from a run that may be live to cure it, and the skill never releases on its memory. |
| R10 | **Two lock modes**: a reader that still means "the one run" lets an exclusive run start beside batches, or the reverse. | One function judges every take (`run_begin`); a test for each pair of classes; the readers are listed (4.6). |
| R11 | **Team: a sync at every story's end** contends for `sync.lock` with the surveys' takes. | Each is partial and short; a busy lock is `pending` and the clerk asks again. OD-8 gives the way without it. |
| R12 | **A merge without its record** keeps the measure `pending`, in one clone and on a team. | The answer names the story and its holder; the story is at the merge, so the next batch takes it in every state and at the bound, and its delivery writes the record (the time to launch one batch; the poll window is not waited out once a measure has named it); on a team the holding clone does the same at its next `deliver` survey. Nothing is measured with a story hidden. What can still hold it is named in the answer: a person's open decision on the story, a live run that holds it, a clone that is not running, a host that cannot be asked. |
| R13 | **A legacy cycle gains nothing** until it is planned again. | One plan run (9.2). |
| R14 | **The order digest**: an edit of a plan member's order keys stops admissions until the plan is scheduled again. That is meant. A tool that writes one of those keys during a build would trip it. | The keys are the ones the frontier reads and no other; the writers of story frontmatter (the import's `aliases`, the flags' keys) are outside them; to be checked when built. |
| R15 | **A rename misses a place keyed by a name** (a wall keyed by the gate or the workflow). | The places are listed (4.5, 4.7, 4.10); the roster, the gate-name count, the when-step lint and the scopes table's test each fail on a miss. OD-3 gives the way that renames nothing. |
| R16 | **A person reads the view's waves as a rule.** | The words "a view" wherever a wave is printed; the status shows what actually holds a story. OD-1 gives the other ways. |
| R17 | **`vsdd status` grows slower**: the frontier is computed on each call, and the waiting status calls it every two seconds. | Records alone: no git, no subprocess, no host (2.1). Linear in stories and edges. The unit that builds it measures a plan of 200 stories against the briefing's 2,000 ms ceiling and states the figure. |
| R18 | **A low-priority story waits long** when capacity is always full of higher ones. | Named in the status; priority only orders. |
| R19 | **What this design did not read** (section 0). | Appendix B lists what must be read before each part is built. |
| R20 | **The lead's wait is a call the platform must allow**: a main session in a 100-second Bash call while its runs are live. | A probe (11.6); a shorter wait changes nothing but the number of calls. |
| R21 | **More conflicts at delivery**: stories cut from the covered head meet everything that landed since. | The delivery's conflict path, unchanged; it is what the later stories of a wave meet in 1.0. `limits.measure_after` keeps the covered head close to the target. |
| R22 | **The unmeasured bound throttles a build whose measures are slow.** | It is the bound 1.0 has (one wave between two measures). `limits.unmeasured_stories` is a number a person can raise, knowing what it buys. |
| R23 | **A host that merges late or cannot be asked** holds measures. | Named in the answer; the poll window bounds how often it is asked; a merge a measure has found is taken without that wait (2.4). |
| R24 | **The rules for a story at the merge are wider than the measure needs** (revision 2): a story with a stale intent file, or whose merge decision a person approved, is taken while the increment is red or held, and its merge then lands on that head. | It is one of the stories in flight that 3.5 already lets land, it was counted by the bound throughout, and it starts no new work. A stale intent is dropped by the story's first delivery (`deliver.py::_after_run`), after which the story is an ordinary one. |

## Appendix A. The readers' questions, and where each is answered

**schedule-and-plan.** 5.1 a partition stored or a view: 2.6, 4.1 (a view, computed; OD-1). 5.2 a
batch in stories or agents: 2.8, 4.14. 5.3 the readiness chores: 2.3 (an implied rule). 5.4 a cycle
planned under 1.0: 9.2 (OD-4). 5.5 every unordered pair: 4.15, section 5's last paragraph (OD-7).
5.6 a dependent of a descoped story: 7.7 (OD-6). 5.7 the witness: 4.13 (`schedule`), 7.5. 5.8 who
allocates the measure's id: 3.1. 5.9 which stories belong to a measure, under which lock: 3.1, 4.5.
5.10 the admission order: 2.4. 5.11 the estimate: 2.6, R5. 5.12 "depends on what is red": 3.5.
5.13 the names: 4.5 (OD-3).

**survey-and-admission.** 1 the frontier's condition: 2.4. 2 same-module writers: OD-7. 3 a
descoped dependency: 7.7. 4 who holds the lock, what `admit` demands: 2.7, 2.9. 5 what frees a
story: 8.1, 8.4; the re-measure stays. 6 `admitted_by: plan`: kept (2.7). 7 the stored map: 2.6,
4.1, 9.1. 8 the base: 2.5. 9 a new frame: 4.3 (`deliver`, `increment`; `wave` retired; one mode).
10 the hub: 6.7. 11 fast routes, verify, maintain: 7.1 to 7.4 (the check is in `admit`, so it
reaches them). 12 the run record's cap: unchanged (a batch is a run). The unreviewed adoption: 2.2.

**wave-workflow-script.** 1 one long run or many: many short batch runs (2.8). 2 sharing a branch:
2.9. 3 a batch's subject and "the same command": none; the launch tells runs apart, and stories,
not batches, are resumed (2.9, 2.10). 4 where a story's closure is written: at the story's own end
(2.8, 4.8). 5 the measure as a run: section 3. 6 fix stories: 3.6. 7 while red: 3.5. 8 the batch
limit: 4.14. 9 sixteen stories and four slots: 10.1. 10 the prelude's cap: stands (4.10). 11 the
lead's loop: 2.10. 12 liveness: 4.6 (`seen` as 1.0, `own` beside it). 13 one mechanism or two: two,
each for one distance (2.7). Not verified in 1.0: a dependent started beside its dependency after
`--settle` cannot happen in 1.1 (every admission asks the predecessors); the closure of a story
delivered in a run that never checkpointed is closed by the upkeep (4.8).

**gates-and-integration.** Q1 a measurement or a perimeter: a perimeter (section 3). Q2 when a
story is ready: when its predecessors are delivered; from which head: 2.5. Q3 what red stops: 3.5.
Q4 the lock: a tree of its own (3.2). Q5 who asks: one `increment` run a target (3.1). Q6 the
scenarios: 3.3; the release's sample: OD-10. Q7 the name: `increment` (OD-3). Q8 the view: computed
(2.6). Q9 the bound: 3.7. Q10 the host's CI: 3.8. Q11 the hub: 6.7. Q12 across clones: 6.3. Q13 one
closure an increment, the close and `verify`: 3.4, 3.7.

**claims-locks-and-team.** 1 a batch to the stores: a run of its own. 2 the holder, and what frees
it: the run lock's rule (2.7, 8.4). 3 "several tabs": 6.1. 4 the `cycle` claim: 6.3. 5 the claim's
run: rewritten in the batch's one take (6.2). 6 the quiet point: none is needed; a dead claim leaves
at any sync (6.4). 7 a flush carrying another batch's records: allowed, as in 1.0 (6.4). 8 who
admits fix stories: the measuring run (3.6). 9 the hub: 6.7. 10 and 11 capacity and the limits'
names: 10.1, 4.14. 12 the route and the status: 2.10, 4.11. The three inferences: `claims.take`
enters `sync.hold` with no handler (I read lines 824 to 884 and agree; not run), so 4.7 makes a busy
lock an answer; that the agents of a run carry the lead's session id **is** relied on, as 1.0
relies on it, for `seen`, the release at the session's end and `--run` (4.6; a probe is owed,
11.6), and is not relied on to tell two runs of a session apart (the launch does that); the seven
round trips are not measured.

**proofs-pages-and-methods.** 1 the chores: 2.3. 2 same-module stories: OD-7. 3 the measure's
subject: the increment id (3.1). 4 a red measure and a story's green gate: 3.5, R3. 5 the lead's
place: the main session (2.10). 6 sixteen: agents (2.8); the probe: 11.6. 7 the claim in one clone:
the story's lock entry (2.7). 8 a lost race: an answer, not a code (6.2). 9 the shared records: the
`increment` run (6.3). 10 the end: 3.7. 11 scenarios and amendments: 3.3, 7.5. 12 waves as a view:
2.6. 13 the proofs: section 11. 14 where the delta lives: this design and its decisions stand in a
folder of the record until 1.0 ships; the pages of `S/` are then written in 1.0's form for a
capability decided later (a decision entry after D42, one topic end to end, a check table, a file
under `registry.d/`, a closing section on each page of the map's lists 1.11 and 1.12).

## Appendix B. To be read before each part is built

This design names these places from the maps. Each is read whole by whoever builds the part.

| Part | To read | What must be confirmed |
|---|---|---|
| the plan gate | `V/gates/gate_plan.py`, `planlib.py` | that `evaluate` takes the view as it takes a layout; how the digest's story list is built; where `P-MODULES` joins `PLAN_CHECKS` |
| the frames | `V/state/surveys/__init__.py`, `steps.py`, `story.py`, `feature.py`, `verify.py`, `maintain.py`, `multi.py`, `plan.py` | that a frame can stand without a closure; that a plan run may be typed on a closed plan; how `multi` lists its stories |
| the status | `V/state/status_report.py`, `cmd_status.py`, `catalogue.py`, `status_checks.py` | every reader of `cycle.wave` and of the first live lock entry |
| the hooks | `V/hooks/origin.py`, `main.py`, the rules that judge a path by its place | that the tie is cheap enough to read on every guarded call; every rule that names `_integration` |
| the gate | the parts of `gate_wave.py` not read here (1040 to 1085, 1205 to 1290, 1420 to 1510, 1770 on), `treejob.py`, `gatelib.py`, `jobs.py`, `env.py`, the three checks' due rules, `V/state/story_unit.py::build` | every use of the wave's member list; that a member's unit carries its story review's deferred findings from the stored records alone (in 1.0 the wave script also reads them from its own children's results, `wave.js` lines 4936 to 4944; an `increment` run has no such children for the stories a batch delivered) |
| the team rules | `V/state/sync.py`, `claims_sync.py`, `handoff.py`, `minting.py`, `delivery/pr.py`, `host.py`, the `row_team_*` rows (`row_team_delivery.py` among them), `delivery/branch.py` | where a dead claim's removal can carry its paths; how a partial sync of one closure is made; that `bring_in` on a run's own units is all T-BRANCH does; the plugin floor |
| the merge without its record | Read for revision 2 (section 0): `deliver.py` (`_adopt`, `_merged_answer`, `_remembered`), `pr.py` (`_opened`, `_adopted`, `_waited_and_merged`), `adopt.py`, `checks.py` (`queued`, `trailer_line`), `local.py` (the intent), `host.py` (`find`, `read`, `merge`). Found: the `queued` answer is the closure's `delivery.state` with `delivery.at` as its stamp (`_remembered`); the tool's merge in both modes carries the trailer; adoption runs only inside the story's delivery, under a live run the story is a member of. Still to read: `governed.py`, `team.py`, the rest of `pr.py` | what a person's merge at the host leaves in the merge commit's message for each merge strategy (a squash made at the host takes the pull request's body, which carries the trailer; a merge commit made there may not, and is then found by test (b) alone, for a story at the merge by its records); that an intent whose commit is not on the target is always dropped by the next delivery (`_after_run` does so) |
| the driver and the launches | `S/records/driver-flag.md`, `V/state/cmd_driver.py`, the briefing's driver line, the launch record's reader | every reader of `local/driver.json`; that every session's launch file can be read by the status |
| the hub | `V/state/hub.py`, `V/gates/hubgate.py`, `hubdue.py`, `row_hub.py` | every reader of a wave's part |
| the proofs | the three judges, the driver, `team_run.py`, the break tables | each check named in 11.1 against its code |
| the walls | `V/policy/walls.toml`, `rules/write_scopes.py`, `rules/gate_guard.py`, `S/tables/callers.toml` | every row keyed by the workflow `wave` or the gate `wave` |
