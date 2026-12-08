# Review, round 1, lens: against the code

Reviewer: an independent seat. I did not write the design and gain nothing from approving it.
Subject: the design of release 1.1 (rolling story delivery) in this folder. Nothing here proposes a
change to 1.0 before it ships; every change named is a change of 1.1.

## 0. What I read, what I did not, what I ran

**The tree.** `R` = `/Users/jmagady/dev2/vsdd-factory` at head `a1ecc21e4b6b`, branch `rewrite/v1`.
`git diff --stat d2e67039256a HEAD -- next rewrite/spec` is empty, so the code is byte for byte what
the design read; the line numbers below are of that state. `V/` = `R/next/plugins/vsdd-factory/py/vsdd/`,
`WF/` = `R/next/plugins/vsdd-factory/workflows/`.

**Read whole.** Both files of the owner's words. `DESIGN.md`, `OPEN-DECISIONS.md`, `BUILD-PLAN.md`.
In the code: `V/state/admission.py`, `V/state/locks.py`, `V/state/checkpoint.py`,
`V/state/surveys/units.py`, `V/state/surveys/wave.py`, `V/state/surveys/row_team_claims.py`,
`V/state/callers.py`, `V/state/cmd_lock.py`, `V/hooks/liveness.py`, `P/skills/drive/SKILL.md`.

**Read in part** (functions named where used below): `V/state/claims.py` (180 to 290, 440 to 710,
820 to 1070, 1200 to 1245), `V/state/claims_sync.py` (90 to 200), `V/state/sync.py` (600 to 690,
940 to 975, 2115 to 2155), `V/delivery/deliver.py` (169 to 570), `V/delivery/pr.py` (546 to 650),
`V/gates/gate_wave.py` (289 to 350, 680 to 760, 895 to 935), `V/gates/gatelib.py` (1747 to 1777),
`V/gates/schedule.py` (25 to 250), `V/gates/fixstories.py` (60 to 160), `V/gates/planlib.py`
(`stories_of`, `admitted_by`), `V/state/handcommits.py` (405 to 440, 615 to 645, 850 to 930, 995 to
1065), `V/state/decisions.py` (`story_done`), `V/state/preconditions.py` (395 to 511),
`V/state/surveys/steps.py` (150 to 290, 575 to 605), `V/state/surveys/__init__.py` (the step lists,
400 to 420), `V/state/surveys/row_units.py` (30 to 130), `V/state/surveys/story.py` (290 to 315),
`V/state/surveys/outcome.py` (95 to 135), `V/state/surveys/row_hub.py` (`hub_join`),
`V/state/surveys/row_leftovers.py` (270 to 330), `V/state/surveys/row_flags_fill.py`,
`V/state/surveys/row_stages.py` (480 to 525), `V/state/surveys/row_hand_commits.py` (200 to 215),
`V/state/route.py` (240 to 345), `V/state/worktrees.py` (262 to 300, 607 to 660),
`V/state/driver.py` (1 to 60), `V/state/convergence.py` (25 to 60), `V/state/cycles.py` (300 to 330),
`V/hooks/origin.py` (1 to 170, 480 to 820), `V/flags/tree_checks.py` (1075 to 1100),
`V/flags/lifecycle.py` (545 to 580, 690 to 735, 1420 to 1440, 1738 to 1750), `V/config.py` (186 to
215, 860 to 915), `V/state/store.py` (`locked`), the lock schema, `WF/story.js` (4190 to 4520, 4840 to
4890, 4970 to 4995), `WF/wave.js` (4790 to 4812, 4925 to 4950) and the unit filter line of
`feature.js`, `verify.js`, `maintain.js`, `multi.js`. `SPEC-DELTA.md`: parts 0 and 1, 3.2, 3.3 and
4.14 whole, the heading list, and every line a search for my findings' terms gave.
`SPEC-QUESTIONS.md`: SQ-28 to SQ-30 and the summary table rows a search gave. The map
`wave-workflow-script.md` sections 1.3, 1.4, 1.11 to 1.13 (an aid; each claim I use is checked in the code
or marked).

**Searched, not read whole.** Every reader of `lock.json` in `V/` (`lock_entries`, `lock_join`,
`lock_holder`, `run_begin`); every string literal `"wave"` in `V/`; every reader of the plan's
`waves`; every caller of `admit` and of `create_story`; every writer of the checkpoint's `progress`.

**Not read.** The rest of `SPEC-DELTA.md` (I did not read its 4,349 lines whole: parts 2, 3.1, 3.4
to 3.12, 4.1 to 4.13, 4.15 onward were read only at the lines a search gave). The tests, the proofs'
judges, the other maps. `V/hooks/main.py`, `V/state/story_unit.py` beyond two lines,
`V/state/hub.py`, `V/delivery/team.py`, `V/state/remeasure.py`.

**Ran.** Reads, searches, `wc`, `git diff --stat`, `git cat-file`. No test, no product command, no
session. "I infer" marks what I concluded from reading and did not see run.

## 1. Verdict

**Not ready to be specified as it stands.** Five blockers, each shown by the code: the survey's
own retry is refused by the design's own frontier; a batch never reports progress, so the lead's loop
stops after two batches; a merge without its record is measured as a hand commit in a single clone,
which 1.0 never does; the hub's all-or-nothing join reads one entry a scope and lets `multi` start
beside a live batch; and the module rule that replaces 1.0's wave separation is enforced neither
inside one batch nor under the file lock. Six majors and four minors follow. Where the design's
claims about 1.0 hold, section 4 says so, so that the next round does not re-check them.

## 2. Blockers

### against-the-code-1-1 — The frontier counts the asking run's own hold as `in_flight`: the survey's `pending` retry is refused, and `admit`'s readiness check is void

- **Severity:** blocker.
- **Where:** DESIGN 2.4 (row 3 first, "the first row that fits is the answer"), 2.7 step 5, 4.2
  (`admissible`), 4.3 (`story_takeable`, `story_admitted`), 4.12 ("Exit 0 also for state
  `pending` ... the same command again"). Code: `V/state/surveys/__init__.py` `SURVEY_STEPS` (lines
  42 to 44: `preconditions` before `begin` and `settle`); `WF/story.js::relay` (stamped prelude, line
  4411: "If the JSON has state "pending", run the same command again"); `V/state/surveys/wave.py::units`
  and `units.py::admit_units` (lines 212 to 220: a re-measure answers `pending`, the survey stops
  with exit 0).
- **Problem.** In 1.0 a `pending` survey is run again by the same clerk; the second call passes its
  preconditions (they do not read the run's own lock) and `run_begin` gives the run back
  (`locks.py` 296 to 309). In 1.1 the first call has already taken the batch's story entries
  (DESIGN 4.3 orders the take before the re-measure), so on the second call `frontier.state_of`
  answers row 3 `in_flight` for every story the run holds; `story_takeable` ("would take at least one
  story for a new run") is unmet, or `story_admitted` is unmet for the standalone story, and the survey
  exits 1 before `begin` is reached. The script ends `blocked` with no run id, and the first call's
  run keeps its story entries live (the session clause of `locks._belongs`, line 524, refreshes
  them), so those stories stay `in_flight` until a person or the skill's `--run` fallback acts. The
  same first-fit order makes step 5 of `admit` vacuous: `admit` runs after the take, so `state_of`
  answers `in_flight` for the story being admitted and never `waiting`, `blocked`, `stalled` or
  `held_integration`; the "stronger than 1.0" row of section 5 rests on a check that cannot fire.
- **Proposed change.** Give the frontier the asker: `state_of(root, cycle, story, asker=<run>)` and
  `batch(..., run)` treat a story held by the asker's own run (or by a live run of the same `launch`)
  as the asker's, not as `in_flight`, and evaluate rows 4 to 10 for it. `story_takeable` is met when
  the launch already has a live run with held stories; `admit` step 5 evaluates rows 4 to 10
  directly, never through the first-fit answer. Add a world: a re-measure that answers `pending`, the
  same command again, the same run and the same stories back.

### against-the-code-1-2 — A `deliver` run never reports `progress: true`, so the drive skill turns the driver off after two batches

- **Severity:** blocker.
- **Where:** DESIGN 2.8 (the story's own end does what `child_stories` does), 2.10 and 4.10 (two runs
  without `progress: true` stop the launching), 4.3 (`deliver` has no unit closure), SPEC-QUESTIONS
  SQ-28 ("as 1.0's checkpoint computes it"). Code: the only writers of the checkpoint's `progress` key
  are `V/state/surveys/steps.py` line 599 (a frame's own closure closed) and
  `V/state/surveys/story.py` line 308 (the story frame, from `child_progress` or the run's steps);
  the default is `False` (`surveys/__init__.py` line 412). `row_units.child_stories` (lines 55 to
  122) sets `child_progress` only from assessments it performs itself.
- **Problem.** `deliver` has no closure, so line 599 never fires for it, and `child_progress` is read
  by the story frame alone. Even if a batch's checkpoint read it, the design moves each story's
  assessment to `vsdd story checkpoint` at the story's own end and releases the story, so the batch's
  checkpoint assesses nothing (`apply_assessment` returns `changed = False` on a closed closure,
  `checkpoint.py` lines 79 to 84). Every batch therefore ends `progress: false`, a missing value counts
  as none (SPEC-DELTA 4.17), and two batches ending one after the other stop the loop: the release's
  own loop cannot run as designed. SQ-28's reading does not rescue it: computed "as 1.0 computes it",
  the answer is always false.
- **Proposed change.** Define `progress` for `deliver` and `increment` in the design, as a rule the
  checkpoint computes from records: for `deliver`, true when any story the run admitted gained a stage
  entry, was delivered, or had a decision opened during the run (read from the step records and the
  closures, whichever end assessed it), or when the upkeep changed a record; for `increment`, true when
  a round was recorded or the increment closed. Add worlds for a batch whose every story was assessed
  at its own end, and for an upkeep-only batch.

### against-the-code-1-3 — A merge on the target without its record is measured as a hand commit in a single clone; the story is never a member of any increment

- **Severity:** blocker (weaker than 1.0).
- **Where:** DESIGN 3.1 (members are the stories whose `merged_sha` lies in the span), 3.3 (hand
  commits; scenarios "due at a commit" by "delivered at that commit"), 4.5 (`_pending` removed as a
  stop), 6.3 (T-CUT: the stop only for "a story another clone holds"), 3.8 ("Nothing 1.0's wave gate
  measures escapes"). Code: `V/gates/gate_wave.py::_pending` (line 705: 1.0 measures nothing while a
  member is not delivered); `V/state/handcommits.py::_recorded_ids` (lines 995 to 1055: a hand commit
  is any commit no record holds); `WF/story.js` lines 4977 to 4983 and `V/delivery/pr.py::_waited_and_merged`
  lines 615 to 621 (`queued`: "the host accepted the merge and will make it itself ... the next delivery
  adopts the merge"; `awaiting_merge`: a person merges); `V/delivery/deliver.py::_merged_answer` lines
  450 to 457 (local mode: the branch moved, the record failed, the intent kept for the next call);
  `V/state/worktrees.py::target_head` (pull-request mode fetches the remote head).
- **Problem.** In pull-request mode a merge regularly reaches the target before this clone records
  `merged_sha`: a host queue (`queued`), or a person merging a story that ended `awaiting_merge`. In
  1.0 the wave gate waits for such a member (`_pending`). In 1.1 a round of the open increment reads
  the fetched head, lists that merge as a hand commit, does not count the story as a member (its
  security and UI lenses, its deferred findings are not asked), and may converge and close. When the
  record arrives, the story's `merged_sha` lies in a closed span, so no later increment has it as a
  member, and the hidden scenarios that fall due by that story are "due at the next increment's base"
  and are never evaluated (3.3's "due at its head and not due at the increment's base"; I infer this
  last step from the design's rule, which reads "delivered at that commit" over the records). This is a
  measure 1.0 makes that 1.1 drops, in one clone, with team use off.
- **Proposed change.** Make T-CUT's stop general, not a team rule: the cut and every round answer
  `pending` (naming the story) while the span holds a commit that carries a story's `Factory-Story`
  trailer, or is the merge of a story whose delivery state is `queued` or `awaiting_merge` or whose
  intent file stands, and whose `merged_sha` is not recorded. State the scenario rule over recorded
  delivery, and say that a story recorded after its merge's span closed is a member of the next
  increment.

### against-the-code-1-4 — The lock table assumes one entry a scope; `lock_join` (the hub's all-or-nothing join) reads only the first and lets `multi` start beside a live batch

- **Severity:** blocker (a design sentence the code contradicts).
- **Where:** DESIGN 2.9 (several shared entries on one scope), 4.6 (only `run_begin` is restated),
  6.7 ("`multi` takes every member's branch scope exclusively, all or nothing (`row_hub.hub_join`,
  unchanged), so it runs only when no member has a rolling run live"). Code:
  `V/state/surveys/row_hub.py::hub_join` calls `V/state/locks.py::lock_join`, which judges
  `holder = next(entry for entry in entries if entry.get("scope") == scope)` (lines 114 to 136): a
  stale or ended first entry is taken over and replaced in place, and the scope is granted without
  looking at any later entry. `locks._take_over` (line 427) takes no table, and both callers write
  their own in-memory `entries` back afterwards (`run_begin` lines 294 and 320, `lock_join` line 158).
- **Problem.** Under rolling, a member's branch scope normally carries a stale entry of a dead batch
  beside a live batch's entry. `hub_join` then takes the stale one over and grants `multi` the
  member's scope while the live batch runs: the exclusive/shared wall of 2.9 fails on the hub path.
  Second, 4.6's "`_take_over` ... also removes every other entry of the ended run" cannot be done
  inside `_take_over` as coded: the caller's later write of its own copy of the table would put the
  removed entries back.
- **Proposed change.** Name `lock_join` in 4.6 beside `run_begin` with the same rule (an exclusive
  take judges every entry on the scope, by mode and liveness; it takes over only when every entry
  there is stale or ended). Say that a takeover removes the ended run's other entries from the
  caller's in-memory table, which the caller then writes once. Add `lock_join`, `lock_holder` and
  every reader that picks "the" entry of a scope to the list of 4.6, and a pair test for the hub join.

### against-the-code-1-5 — The module rule (OD-7) is enforced neither inside one batch nor under the file lock

- **Severity:** blocker (OD-7 replaces 1.0's wave separation; without it 1.1 is weaker).
- **Where:** DESIGN 2.4 row 10 ("a story in flight names a module this story names"), 2.7
  (`take_stories`: free, kept, stale or skipped, by scope alone; `room` passed in), 2.8
  (`frontier.batch`: "the ready stories in order; the longest prefix whose width fits"), section 5's
  last paragraph ("two stories that name a common module are never in flight together"). Code:
  the lock entry holds no module (`schemas/lock.schema.json`); `locks.py` takes and checks entries by
  `scope` only.
- **Problem.** Row 10 looks only at stories already in flight, so two ready stories that name one
  module, neither in flight, are both `ready`, both fall in the same prefix, and one batch admits
  both: the rule fails in the simplest case. Across two surveys of one clone the same gap opens as a
  race: each computes its batch outside `lock.flock`, and `take_stories` re-checks only the scope, so
  the second run can take the other writer of a module the first has just taken (a later story that
  became ready between the two reads is enough). The clone-wide counts `limits.stories_in_flight` and
  `limits.unmeasured_stories` are read outside the lock the same way and can be overshot. Under OD-7
  (b) the methods drop "unless their dependencies already place them in different waves" and no
  `depends_on` is required between two writers of a module, so row 10 is the only guard 1.1 keeps
  there.
- **Proposed change.** `batch` skips a ready story that names a module an earlier story chosen for
  the same batch names. `take_stories` re-evaluates row 10 and the clone-wide counts under
  `lock.flock` against every live entry of the table (store the story's `modules` and `width` in its
  entry, or read the story files under the lock), and answers a skipped story as `held_module`. Add the
  two-process world for it to `rd-locks` W8 and a one-batch world to `rd-modules`.

## 3. Majors

### against-the-code-1-6 — A descoped readiness chore stalls every other story of the cycle

- **Where:** DESIGN 2.3 source 2 ("every other story of the cycle has every `repo-setup` and every
  `toolchain` chore of the cycle") with 2.3's last paragraph and 2.4 row 7 (a descoped predecessor is
  `stalled`) and 7.7 (the upkeep opens a `blocked` decision for each stalled story). Code:
  `V/gates/schedule.py::layer` (lines 56 to 62: each chore alone in its own wave);
  `V/state/surveys/wave.py::close_rule` with `units.py::_wave_unit` (a descoped story is not a unit,
  so its wave can close).
- **Problem.** In 1.0 a chore alone in its wave that is descoped lets that wave close once its gate
  passes, and the later waves go on (I infer the gate path; the close rule and the unit filter I
  read). Under 2.3 the implied chore edge makes every other story of the cycle `stalled`, the upkeep
  opens one `blocked` decision per story, and `P-GRAPH:descoped` cannot be cleared by editing
  `depends_on`, because the edge is not declared.
- **Proposed change.** Say what a descoped (or dropped) chore means for the implied edge: either it
  is met for the implied edge only (the chore's purpose is order, as in 1.0's layering), or the cycle
  stalls once with one decision on the chore, not one per story. Add the world.

### against-the-code-1-7 — At a hub the new ancestry check can never hold for a dependency that crosses members

- **Where:** DESIGN 2.2 (`git merge-base --is-ancestor <merged_sha> <base>` for every predecessor
  delivered in this cycle), 3.5 (a story whose predecessors' merges are "all in `G`"), 6.7 ("A
  dependency may cross members ... Nothing else crosses"). Code: `V/state/admission.py::admit` reads
  the branch, the target and the base in `SH.unit_site(root, "story", story).git`, the member's own
  repository (lines 126 to 154).
- **Problem.** A predecessor in another member was merged in that member's repository; its commit does
  not exist in this member's repository (I infer that `site.git` is the member's own repository from
  its use in `admit`; I did not read `V/state/hub.py`), so the ancestry test fails (or errors) for ever and the
  dependent is `not_ready` for ever; under `red` the "merges all in `G`" test fails the same way. 6.7
  says the dependency only waits for `story_done`.
- **Proposed change.** Restrict 2.2's ancestry check and 3.5's `G` test to predecessors of the same
  site (`unit_site(...).name`), and say that a cross-member predecessor is met by `story_done` alone.

### against-the-code-1-8 — "Plan member" and the order digest are not stable: a fix story file written before its admission makes `schedule_stands` unmet

- **Where:** DESIGN 0 ("plan member: a story of the cycle whose closure carries no `admitted_by`
  other than `plan`"), 4.13 (`schedule.order` over the plan members), 4.3 (`schedule_stands` a
  precondition of `deliver` and `increment`), 8.9 (an edited order stops admissions; `next` becomes
  `plan`). Code: `V/gates/planlib.py::stories_of` (every story file whose `cycle` frontmatter is the
  cycle); `V/gates/fixstories.py` lines 81 to 85 (`_write_story`, which writes `cycle` into the file,
  then `admission.admit`).
- **Problem.** Between the write of a fix story's file and its admission the story is, by the design's
  definition, a plan member, so the order digest differs and `schedule_stands` is unmet for every
  concurrent survey. If the admission is killed or refused (a busy claim, or 1.1's new `not_ready`),
  the file stays unadmitted, every `deliver` and `increment` survey is refused, and the route names
  `plan`; a plan run would then schedule the fix story as a plan member, and it would no longer read as
  the increment's own fix story (3.6). 1.0 does not stall here: its survey reads only the stored
  `waves` (`preconditions.py` line 229).
- **Proposed change.** Fix the membership at schedule time: store the member ids (or their digest
  input) in `schedule`, and define `schedule.order` over exactly those ids; a story file the plan did
  not schedule is `unplanned` until a run admits it, and never moves the digest. Add the kill world
  between `_write_story` and `admit`.

### against-the-code-1-9 — The lead's loop launches batches the route cannot see, and their empty ends turn the driver off

- **Where:** DESIGN 2.10 ("after a launch the skill asks `vsdd status` once more, and while stories
  are ready and capacity is left, `next` names `deliver` again"), 4.3 (`story_takeable`; an unmet row
  opens no run), 4.10 (the drive skill). Code: `V/state/route.py` reads only the lock table and the
  records; a launched script's survey takes its stories seconds later (the clerk starts, flushes,
  begins); `P/skills/drive/SKILL.md` step 4 counts every result without `progress: true`.
- **Problem.** The status asked right after a launch still shows the same stories `ready` (I infer
  the order of events: the skill's next status call comes seconds after the launch, before the new
  script's clerk has reached its take), so `next` names `deliver` again, up to `limits.batch_runs` times, before the first survey has taken anything.
  The extra launches race for the same stories; the losers find nothing takeable and end `blocked`
  with no run and no `progress`, and two of them in a row run `vsdd driver off`. With several runs
  ending interleaved, the two-in-a-row rule also stops the driver while other batches are making
  progress.
- **Proposed change.** Make a launched-but-not-yet-surveyed batch visible to the route (the launch
  record of `workflow-launch` that has no run record yet counts as a live batch for `batch_runs` and
  holds `next` at `wait`), and say that a `deliver` run that found nothing takeable is not counted by
  step 4. State the rule for counting no-progress runs when several end interleaved.

### against-the-code-1-10 — The driver flag is one per clone; "several sessions may each run `/vsdd-factory:drive`" is not served

- **Where:** DESIGN 2.10 ("Several sessions (several tabs) may each run `/vsdd-factory:drive` ...
  on one clone: the story locks keep them apart"), 8.9 (after a compaction the briefing's driver
  line says what is running). Code: `V/state/driver.py` (docstring: "`on` and `pause` overwrite another
  session's flag"; one file `local/driver.json` naming one session); the briefing's driver line follows
  the flag naming this session.
- **Problem.** Two drive sessions overwrite each other's flag; the first `vsdd driver off` (at two
  no-progress runs, or `done`) turns driving off for both; after a compaction the session the flag
  no longer names has no driver line and does not resume. The story locks keep the stories apart but
  not the driver state.
- **Proposed change.** Either restrict 1.1 to one driving session a clone (and say so in 2.10, 6.1,
  10.2), or make the flag per session (one entry a session, the briefing reading its own) and name the
  record's change in 4.13.

### against-the-code-1-11 — "A place not named here does not change" is false; the build plan names most of the misses, the design and the spec do not

- **Where:** DESIGN section 4's head; BUILD-PLAN 9.4 D-10 and the `rd-gate`, `rd-measure` cards;
  SPEC-DELTA, which reads no code and specifies the design. Code, wave-keyed places outside the
  design's tables: `V/flags/tree_checks.py::FORMS` (lines 1089 to 1092: F-REGISTERED, F-USED and
  F-DEFINITION run at the gates `wave`, `release`, `sweep`: renamed silently, the flags whole-tree
  forms stop refusing at the integration measure); `V/flags/lifecycle.py` (lines 1429, 1744);
  `V/state/convergence.py::REACH` (line 38); `V/state/gate_evidence.py` (line 57);
  `V/state/surveys/row_hand_commits.py::_history` (line 209: a gate's noted refusal becomes the run's
  `blocked` decision only for `wave` and `verify`); `V/state/surveys/multi.py` (line 138). Readers of
  the lock table named nowhere in the three documents: `V/state/locks.py::lock_join` (finding 1-4),
  `V/state/surveys/row_flags_fill.py::step` (runs `flags.fill`, which rewrites `factory.toml` under
  `flush.lock`, in every locking run's survey: under rolling, in every batch's survey).
- **Problem.** The design is the source the specification is written from; its sentence licenses the
  spec and the unit plans to leave these places alone, while two of them are walls that would stop
  applying in silence (the flags forms, the hand-commit refusal).
- **Proposed change.** Replace the sentence with the list (or with BUILD-PLAN D-10's list plus
  `row_flags_fill` and `lock_join`), and have the SPEC-DELTA carry the flags pages for the gate name.

## 4. Minors

### against-the-code-1-12 — The design relies on the step agents carrying the lead's session id while saying it does not

- **Where:** DESIGN Appendix A, claims-locks-and-team ("that the agents of a run carry the lead's
  session id is not relied on") against 8.1 rows 1 and 3 and 4.6. Code: `locks._belongs` line 524 (the
  session clause), `liveness.release` (`SessionEnd` releases the session's entries),
  `cmd_lock._release` (the caller's session from its marker).
- **Problem.** "Its session ended: the hook releases the session's entries", "the session's other
  agents keep `seen` fresh" and `vsdd lock release --run` limited to "the caller's own session" all hold
  only if a workflow's agents carry the main session's id.
- **Proposed change.** Say it is relied on, and add it to the probes of 11.6.

### against-the-code-1-13 — The `own` stamp is refreshed by a story the run has already given back

- **Where:** DESIGN 4.6 (`own` refreshed by a call that "works in a worktree of one of its stories").
  Code: `runs.run_admit` only adds to a run's `stories`; `locks._belongs` (lines 520 to 523) matches a
  story in the holder run's `stories`.
- **Problem.** After batch A gives story S back and batch B takes it, every call in S's worktree also
  refreshes A, so a dead A is never marked `suspect`.
- **Proposed change.** "One of its stories" = a story whose story-scope entry the run holds now.

### against-the-code-1-14 — The forward re-cut of a story "not begun" ignores uncommitted work

- **Where:** DESIGN 2.5 and 4.9 (`create_story` moves branch and worktree when the branch holds no
  commit beyond its base). Code: `claims_sync.begun` counts commits only (lines 97 to 127); the
  prelude's brief tells a retried step that "earlier work on this step may be on disk, some of it
  uncommitted".
- **Problem.** A killed tests step can leave uncommitted files; moving the worktree to a new base
  then loses or conflicts with them.
- **Proposed change.** Re-cut only when the worktree is also clean (`git status --porcelain` empty);
  otherwise keep the recorded base.

### against-the-code-1-15 — The SPEC-DELTA's lock example gives the `increment` run no shared branch entry

- **Where:** SPEC-DELTA 4.14 (the three-entry example: the `increment` run holds only
  `acme-api:develop/increment`) against DESIGN 2.9 (the `increment` run holds a shared entry on the
  branch scope and the exclusive increment scope). Code: an exclusive take is refused only by an entry
  on its own scope (`run_begin`, line 259).
- **Problem.** Read as written, an `increment` run would not stop `plan`, `verify` or `release`.
- **Proposed change.** Add the `increment` run's shared entry on `acme-api:develop` to the example.

## 5. Where the design's claims about 1.0 hold (checked, so the next round need not)

- **Admission today.** 1.0's admission is exclusive only through the single branch-scope lock:
  `admit` requires "any lock entry" of the run (`admission.py` line 113) and reads `admitted_by`
  outside its write (lines 130 to 152). The work claim cannot separate two runs of one clone:
  `claims._judge` re-enters a claim of this clone for a new run (lines 1004 to 1009). So a lock
  entry a story inside the clone, and the claim across clones, is the right pair.
- **The race across clones, walked.** Both clones take their local entries under their own
  `lock.flock`; each `claims.take` syncs under `sync.lock`, builds one commit, pushes leased to the
  synced head; the loser gets `lost_race`, syncs again, reads the winner's claim and answers it as
  lost (`claims.py` 846 to 948, `_judge`, `_held_answer`). Correct, provided `survey_claim` stops
  treating that `elsewhere` answer as a `Stop` (`row_team_claims.py` 212 to 223), which 4.7 says.
  `claims.take` does enter `sync.hold` outside any handler (line 846; `sync.py` 2115), as 4.7 infers.
- **"Delivered" and the moment it holds.** `decisions.story_done` reads `delivery.merged_sha` of
  any cycle (line 1304); `deliver._remember_merged` writes it in the delivery job, before any
  checkpoint (lines 541 to 570); in local mode the branch move and the record are both under
  `deliver.lock` (lines 311 to 428); in pull-request mode `target_head` fetches (`worktrees.py`
  262 to 281). The exception is finding 1-3.
- **Batch width.** At its widest `story.js` runs two agents (`lenses`, lines 4861 to 4871); steps,
  spikes, fixes and the delivery clerk run one at a time. The platform's text quoted by the map says
  the cap is "16 at a time per workflow", children sharing it. The `after` clerk runs only once its
  child has returned, so a batch of width at most 16 never exceeds the cap. The probe of 11.6 is
  still owed for "children included".
- **Run lock.** `run_begin`'s same session, workflow and subject rule is as described (lines 296 to
  321); `gate_wave.work` holds `deliver.lock` for the whole measurement through
  `gatelib.integration_under_lock` (lines 899 to 920; 1747 to 1777); `_pending` is 1.0's stop
  (`gate_wave.py` 705); `handcommits._start` is the rule 3.1 reads over increments (lines 858 to 901).
- **Deferred findings (Appendix B's open question).** `story_unit.build` carries each story's
  `deferred` from its stored verdict (`story_unit.py` lines 425 and 472 to 483), so an `increment`
  run's members carry them without children of its own (I infer from those lines; I did not read
  `verdicts.public_verdict`).
- **Unit filters.** Every parent script skips a unit whose `blocked.open` is true (`wave.js` 4798,
  `feature.js` 4969, `verify.js` 4889, `maintain.js` 4848, `multi.js` 4732).

## 6. Nothing found of these kinds

No finding on the batch sizing beyond what is said in section 5. No finding on the claim's form
across clones beyond finding 1-5's module tie-break and 4.7's own listed change.
