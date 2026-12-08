# Rolling story delivery (release 1.1): the build plan

Status: a plan for building the first release after 1.0. It changes nothing in 1.0. Every unit named
here is cut after 1.0 is published; every change to a page or a file of 1.0 named here is a change of
1.1. Beside `DESIGN.md` and `OPEN-DECISIONS.md` in this folder, and written under the recommendation
`OPEN-DECISIONS.md` gives for each decision; section 9 says, for each decision, which units another
ruling changes.

Revision 1 (2026-12-07): this plan follows `DESIGN.md` as revised after the three reviews of
round 1. Section 2 ends with "What revision 1 adds to the units", which says, unit by unit, what
each now also builds and proves; the cards above it are corrected where a sentence had become
false; the order (section 3), the proofs (4), the migration unit (5), the packages (6), the first
slice (7), the estimate (8) and the points to settle (9) are redone. The plan as it stood is under
`before-revision-1/`.

Revision 2 (2026-12-08): this plan follows `DESIGN.md` as revised after the confirmation of
revision 1 (`reviews/confirm-1.md`; `REVIEW-RESPONSES.md`, "Round 2"). Section 2 ends with "What
revision 2 adds to the units"; the cards whose sentences had stayed in their pre-revision form are
corrected where they stand (`rd-gate` W2 and W4, `rd-modules`, `rd-stalled`, `rd-spec`, 9.1, 9.5);
section 3 gains the file edges its own table gave and the graph lacked, and `rd-driver` moves to
level 2; nothing else of the order, the chain of twelve or the estimate moves. Read for this
revision: the design whole; of this plan the head, the cards of `rd-locks`, `rd-increments`,
`rd-frontier`, `rd-gate`, `rd-admit`, `rd-measure`, `rd-status`, `rd-modules`, `rd-batch`,
`rd-tree`, `rd-route`, `rd-driver`, `rd-spec`, section 3 whole, 9.4, and for the rest the lines a
search gave; the other cards, sections 4, 5, 7 and 8 and the appendices were not read again. The
plan as it stood is under `before-revision-2/`.

Revision 3 (2026-12-08): this plan follows `DESIGN.md` as revised after the confirmation of
revision 2 (`reviews/confirm-2.md`; `REVIEW-RESPONSES.md`, "Revision 3"). No unit is added, no
edge moves, and the order, the chain of twelve and the estimate stand. Two sentences that had
stayed in an older form are corrected where they stand: `rd-team-measure` W1 (the survey cuts
before it stops) and `rd-route` W2 (the `wait` answer carries its command and the pending
launches). Three rules the design now states are carried by the cards that build them: a
descoped story is skipped by the two tests for a merge without its record (`rd-gate` W9,
`rd-tree` W7); the survey's `pending` for such a merge ends after `limits.gate_minutes`
(`rd-measure` W12, `rd-wf-increment`; the first slice's case is named in section 7); the rolling
proof's `E1` is `P2` and last in the order (`rd-proof-rolling`). `rd-spec`'s read-back gains two
phrases; one clause leaves section 8; 9.4 (D-2) and 9.5 say the same. Read for this revision:
the cards and sections named here, and for the rest the lines a search for each finding's terms
gave. The plan as it stood is under `before-revision-3/`.

**Paths.** Step X3 of 1.0's cutover moves every entry of `R/next/` to the repository's root before
1.0.0 is released (X5), and the build of 1.1 starts after that. So this is a fact and not a risk:
on the first day of 1.1 every `N/`, `P/` and `R/next/...` path of this plan, of `DESIGN.md` and of
`SPEC-DELTA.md` is at the root (`N/` is `R/`), and `R/rewrite/` may be gone (X8). `rd-spec` writes
the paths once for the root layout, in the pages and in the template every `paths.txt` is made
from, before any unit is cut.

This file is the master of the build, as `R/rewrite/plans/widen/ORDER.md` and a wave's `ORDER.md` were
for 1.0. It names the units. Each unit still gets a plan of its own in the eight sections of
`R/rewrite/plans/widen/UNIT-TEMPLATE.md` before a builder starts, and an exact `paths.txt`.

## 0. Reading notes

**Short forms.** `R/` is the repository of the 1.0 rewrite. `N/` is `R/next/`. `P/` is
`N/plugins/vsdd-factory/`. `V/` is `P/py/vsdd/`. `WF/` is `P/workflows/`. `T/` is `N/tests/`; `U/`,
`TW/`, `TL/`, `X/` and `E/` are `T/unit/`, `T/workflows/`, `T/lint/`, `T/cross/` and `T/e2e/`. `S/` is
`R/rewrite/spec/`. "The design" is `DESIGN.md`; "4.6" alone is a section of it; "OD-n" is a decision
of `OPEN-DECISIONS.md`; "the maps" are the six files under `maps/`. A unit's key is written
`rd-<name>`; its test files are `test_rd_<name>_*`.

**The tree read.** `R` at head `27a1b7740b24`, branch `rewrite/v1`. `git diff --stat` between
`d2e67039256a` (the head the design read) and that head is empty for `N/` and for `S/`, and neither
folder has an uncommitted change. Line numbers are of that state.

**What I read whole.** Both files of the owner's words as relayed. `DESIGN.md`. `OPEN-DECISIONS.md`.
The six maps. Of 1.0's own build: `R/rewrite/plans/widen/UNIT-TEMPLATE.md`, the unit plans
`wave-3/survey-build.md` and `wave-3/story-rest.md`, the first 150 lines of `wave-3/ORDER.md`, the
head of `wave-3/paths.txt` (its format and the `prelude` unit's lines). `P/skills/drive/SKILL.md`.
`E/proofs/scripts/green.toml`. And `SPEC-QUESTIONS.md`, which another seat wrote into this folder
while this plan was being written, with `SPEC-DELTA.md`; of the delta (4,349 lines) I read the
headings and no text. Section 9.5 says where the specification's readings meet a unit.

**What I read in part.** `N/workflow-lib/prelude.js` (the lines of `RUN`, `LIMIT_KEYS`,
`JOB_COMMANDS`, `runStories`, `REACH`). `V/state/surveys/__init__.py` (the class `Frame`).
`V/config.py` (the `limits` section). `V/policy/walls.toml` (the table `[callers]`).
`E/proofs/script.py` (its head). `E/kills.py` (its head). `S/packaging/cutover-steps.md` (its table)
and nine lines of `S/packaging/repo-layout.md`. One launch file of the close-out
(`R/rewrite/plans/widen/launch/co-final-product-271.json`: its keys and passages of its notes). The
headings of `R/rewrite/LOG.md`.

**What I searched and did not read.** For every function the design names in `V/` I printed the line
of its `def` and found each where the design says; I read no body. I listed every line of `V/` that
names the wave gate, the workflow name `wave` or the schema `wave-gate-data`. I counted the test
files and the break rows that name a wave or are anchored on a file this plan changes. I listed the
launch folder with the dates its files were committed.

**What I did not read.** `R/rewrite/STATE.md`. `R/rewrite/history/design-v1` and the blueprint. The
bodies of the product's functions. The tests. The proofs' judges and driver beyond the lines the
proofs map quotes. The pages of `S/` beyond the two named. What section 0 of the design lists as not
read is not read here either. A claim about one of these is taken from the design or a map and says
so, or is marked "I infer".

**What I ran.** Reads and searches. No test, no check, no product command, no session, no git
command that writes.

**Words.**

| Word | Meaning here |
|---|---|
| unit | What one builder and one reviewer carry in one run, in a worktree of its own cut from a base commit (1.0's word). |
| cut After | A unit is cut from a base that holds the named unit's code (1.0's "After" cell). |
| world | A test project made under the test's own temporary root and driven through the real launcher, `P/bin/vsdd` (for a script: through the workflow harness on the shipped file; for a rule: through the hook runner fed a payload). |
| red first | A test written and run before the unit's code: it fails on the unit's base and passes at its return. The report says what the base answered. |
| break row | A row `{id, file, old, new, tests, why}` of the unit's table `U/<key>_breaks.json`: a smallest change to the code after which the named test must fail. Each table is run whole by `R/rewrite/tools/run_breaks.py`. |
| the book | The record of what 1.0 answers (1.2). |
| the bound | What a unit's report must measure against 1.0: the answers that must be exactly 1.0's, and the answers that move, each named. |
| the base | For the build: the commit 1.0 was released from. For a unit: the commit its worktree is cut from. |

## 1. How the build is laid out

### 1.1 Beside, then switch, then retire

1.0's build landed one closed unit at a time, each on a trunk that passed the whole check. A design
that replaces the wave path cannot be landed that way in dependency order if each unit removes what
it replaces: the unit that renames the gate would break the wave script that still stands. So the
build has three movements.

1. **Beside** (levels 1 to 5 of section 3). Each unit adds its part of rolling delivery beside
   1.0's wave path. `vsdd survey wave`, `vsdd gate wave`, `vsdd checkpoint wave`, `wave.js` and the
   route's `wave` row go on answering exactly as in 1.0, and their tests pass unedited: that is the
   bound of these units. During this movement a plan that 1.1's code schedules carries both the
   stored `waves` and the new `schedule` in its closure (written by one job, from one layout), so
   that either path can build it. The new parts are reached by typing `/vsdd-factory:deliver` and
   `/vsdd-factory:increment`.
2. **Switch** (`rd-route`). The route names `deliver` and `increment` and never `wave`.
3. **Retire** (`rd-retire`). The wave frame, the wave gate's front, the stored `waves` of a new plan,
   `--settle`, and the commands that go are removed; the old commands answer with the new ones'
   names. Before it, three units (`rd-carry-*`) have written the successor of every test that held
   a guarantee through a wave command, so that no test is dropped to let a check change (4.16).

What makes the first movement possible is in the design already: a plan with `waves` and no
`schedule` is a legacy plan and keeps its wave order (9.2, OD-4). 1.0's fixtures write exactly such
plans, so 1.0's test projects stay valid worlds of 1.1 from the first unit to the last, and they are
where "exactly as 1.0" is measured. If OD-4 is ruled otherwise this strategy changes (section 9).

The product between two landings is never released. A test world uses the wave path or the rolling
path, not both on one plan.

One kind of 1.0 test crosses the two paths: a test that schedules its plan with the real command
and then asserts a wave rule. From `rd-sched` on such a plan has a `schedule`, so from `rd-admit`
on the frontier, not the wave, decides its admissions. The planners list these tests first (I did
not); each is a named move of `rd-admit` or `rd-route` with its successor, never a silent edit.

### 1.2 The bound: 1.0's answer book

"Answers exactly as 1.0 where rolling is not used" is a test, not a sentence in a report. The first
unit, `rd-book`, records what 1.0 answers: for each of 1.0's own test projects and each command a
person or a clerk runs on it, the exit status and the JSON answer, with stamps, run ids, commit ids
and temporary paths masked. Every later unit replays the rows that touch its files and compares.

- An answer that must not move is a row left alone.
- An answer that moves is a row the unit edits in its own hunk. The unit's plan names the key
  beforehand, and its report lists every row it edited. A move not named in the plan is a finding.
- Only `rd-retire` deletes a row, and only for a command that is retired.

So every difference from 1.0 is one line of a diff, with an owner.

### 1.3 What every unit states

Each card below gives: what the unit builds; the files it owns (new) and the hunks it changes
(existing files, by function), in the form of 1.0's `paths.txt`; the units it is cut After; its
tests, named before its code; its break rows; its bound; what must be read before its plan is
written (Appendix B of the design, by unit); and its size.

Not repeated on each card: every unit owns `U/test_<key>_*.py`, `U/<key>_breaks.json`, its world
additions `U/<key>_world.py`, and the cross tests `X/test_<provider>__<key>.py` it writes as the
consumer. `* any` covers the generated files, as in 1.0: `V/hooks/workflow-scripts.toml`,
`P/hooks/hooks.json`, the stamped region of every `WF/*.js`, `N/docs/reference/*.md`.

**Size.** Small: one or two review passes expected, no story-path code, a fraction of a day from cut
to sealed. Medium: two or three passes, up to a day. Large: story-path, lock or wall code, three or
more passes, a real story run owed before it lands, a day to a day and a half. The figures are of
1.0's units as its log shows them (section 8).

### 1.4 Rules that hold for every unit

They are 1.0's (`UNIT-TEMPLATE.md`, `wave-3/ORDER.md` section 1), kept:

- The plan is verified against the code at the unit's base, not recalled. Every "to be read" of
  Appendix B of the design is read whole by the unit's planner, and the plan says what it found.
- A file two units change is changed in landing order; the second is cut After the first (3.3).
- A unit that changes story-path code, a rule, a workflow script or an agent's file is run through
  the real story run from its own worktree before it lands. The lead makes the run; no builder
  and no test starts a real session.
- Every break table anchored on a file the unit changes is run whole; a row whose anchored text
  moved is brought level (`old` and `new` alone) and named in the report. The trunk read holds 329
  tables with 6,550 rows (274 of the tables under `U/`); the counts anchored on the files this plan
  changes most are in 3.3.
- A message that names a command is tested by running that command as the refused caller.
- The lines of 10.2 of the design are typed once, in the unit that owns the state they report, and
  no second unit retypes them.

## 2. The product units

Levels are those of section 3. Paths in the blocks are in the short forms of section 0. Carded
elsewhere: the proof units in section 4, `rd-migrate` in section 5, `rd-spec`, `rd-docs` and
`rd-close` in section 6, and `rd-probes`, which is the lead's own and writes no product code, in
9.3.

### `rd-book` — 1.0's answers, and the worlds (small; level 0)

**Builds.** The book of 1.2 and the one builder of test projects every later unit uses.

```
rd-book  own   U/rd_world.py          # plan_world(tmp, stories, legacy=, limit=), session(root, name, launch),
                                      # vsdd(root, *args, session=), landed(root, story), two_processes(a, b)
rd-book  own   U/v10_book.py          # replay(world, command), same(answer, row, moved=()), the masks
rd-book  own   U/v10_book/*.json      # one file a world: rows {command, exit, answer}
```

`rd_world` stands on 1.0's builders and adds nothing to them: `U/story_ready.py`,
`U/survey_build_project.py`, `U/wave_project.py`, `U/gate_plan_project.py`, `U/hub_run_project.py`,
`U/_team_repo.py`, `U/caller_markers.py`. `plan_world(legacy=True)` writes the plan closure with
`waves` as 1.0's fixtures do; otherwise the plan is scheduled by the real command. `session` writes a
caller marker with its own session id and launch id, so that two sessions and two launches are two
facts on disk.

The commands recorded: `survey` and `checkpoint` of every frame; `gate plan` (whole and `--story`);
`plan schedule`; `gate wave`; `gate release`; `status --json` and `--wave`; `story deliver` in local
mode; `story new-fix` in its three modes; `lock release`; on the team world `sync`, `claim take`,
`claim release`.

**After.** Nothing. It is cut first and sealed before the units of level 1 are cut.

**Tests.** `test_rd_book_replays`: every row replays equal at the base. This is the one unit whose
test is green first, by definition. `test_rd_book_masks_hide_nothing`: for each masked key, a row
that differs only in an unmasked neighbour is reported.

**Break rows.** A mask widened to cover `next`: the masks test fails. `replay` calling an inner
function in place of the launcher: the test that reads the launcher's own exit status fails. An
answer compared as a set of keys and not of values: fails.

**Bound.** It is the bound. Its report gives the number of rows a world and the commands it could
not record, each with the reason.

### `rd-sched` — predecessors, the view, the chain, the witness (medium; level 1)

**Builds.** The pure functions of 4.1 and the stored witness: `predecessors` (declared, the
readiness chores, legacy wave order), `view`, `chain`, `scenarios_due`, the order digest, and the
`schedule` object in the plan closure, written beside `waves` until `rd-retire`.

```
rd-sched  hunk  V/gates/schedule.py           # new: predecessors, view, chain, scenarios_due, order_digest,
                                              # _store_schedule (called by work beside _store_waves)
rd-sched  hunk  V/gates/cmd_plan_schedule.py  # _measure: metrics.chain
rd-sched  hunk  V/gates/gate_plan.py          # estimate_of, _count_waves read view
rd-sched  hunk  V/state/preconditions.py      # new row schedule_stands
rd-sched  hunk  P/schemas/closure-record.schema.json   # schedule, described; the schema stays open
```

**After.** `rd-book`.

**Red first** (`U/test_rd_sched_worlds.py`, through the launcher).
- W1. A plan of the scaffold chore, a chain `A1 <- A2 <- A3` and five free stories, with
  `limits.stories_per_wave_run = 2`: `vsdd plan schedule --run <run> --json` answers
  `metrics.chain` with length 4 and those four stories, and the plan closure holds `schedule` with
  `digest`, `order`, `baseline`, `at`. On the base the key and the object are absent.
- W2. The same command killed between the judging and the store, then run again: the same
  `schedule` and the same `waves` (the successor of T25).
- W3. A story file edited under the job: `plan_moved`, nothing stored.
- Worked examples, by hand from 2.3 of the design, for `predecessors`: no chore; one `repo-setup`
  chore; two; a `toolchain` chore; a stage chore's own `depends_on` not asked; a legacy plan of three
  stored waves with a descoped story and a story waiting on a person in the first. For `view`: equal
  to `layer` with nothing fixed; unchanged after a story of this cycle lands; numbered as 1.0
  numbers. For `chain`: the empty plan, one story, a diamond.
- `schedule_stands` at the function (its launcher worlds are `rd-measure` W3 and `rd-batch` W4): the
  witness absent; present and equal; a member's `priority` edited; a legacy closure.
- Risk R14: each tool that writes story frontmatter (the import's `aliases`, the flags' keys) leaves
  the order digest unmoved.

**Break rows.** The chore rule dropped from `predecessors`. A legacy edge given to a plan that has
a `schedule`. `view` given this cycle's delivered stories as done. `chain` counting stories of the
widest wave. The digest computed without `priority`. `_store_schedule` writing without computing
the digest again.

**Bound.** Same as 1.0: `layer`, `layer_now`, the stored `waves`, `metrics.waves` as the map,
`metrics.scenarios`, the estimate, on every world of `U/test_gate_plan_schedule.py` and of the book.
Moves, named: the plan closure gains `schedule`; `metrics` gains `chain`.

**Read first.** `V/gates/gate_plan.py`, `planlib.py`: that `evaluate` takes the view as it takes a
layout; how the digest's story list is built.

### `rd-locks` — two modes, the story's scope, the launch (large; level 1)

**Builds.** 4.6 and the lock half of 2.7 and 2.9: shared and exclusive entries on a branch scope;
every take judging every entry on its scope, in `run_begin` and in `lock_join` (the hub's join);
`take_stories` with the module rule and the clone's counts under the file lock (the unmeasured
count judged whole there: the take calls the reader the survey passes, 2.7), `release_story`
under the same file lock, `holds_story`; the run tied to its launch, and the three launch rules of 2.9; a recorded takeover
that removes the ended run's other entries from the caller's one table; the `own` stamp, refreshed
by a story the run holds now; the run record's `progressed`; `vsdd lock release --run`. Its first consumer is the standalone `story` frame, which
becomes a rolling frame here, so that the unit has a world through the launcher.

```
rd-locks  hunk  V/state/locks.py              # run_begin(mode=, launch=) and lock_join: every entry of a scope;
                                              # new take_stories(project, run, wanted, landed): landed is a
                                              # reader called under lock.flock; release_story,
                                              # holds_story, lock_holders; _take_over(project, entries, holder,
                                              # stamped); _begin_child; lock_seen, _belongs, _refresh (own)
rd-locks  hunk  V/state/runs.py               # run_open: launch; progressed; ended_by nothing_taken
rd-locks  hunk  V/state/handcommits.py        # lines 418 and 629: "a live run holds the lock" reads the mode
rd-locks  hunk  V/state/cmd_lock.py           # _release: --run; the bare form with several live runs
rd-locks  hunk  V/hooks/liveness.py           # refresh: the call's launch
rd-locks  hunk  V/state/surveys/steps.py      # survey_begin: mode and launch
rd-locks  hunk  V/state/surveys/__init__.py   # Frame: rolling, unit
rd-locks  hunk  V/state/surveys/story.py      # FRAME: rolling; the story's scope taken after begin
rd-locks  hunk  P/schemas/lock.schema.json, run-record.schema.json, event.schema.json
```

It also reads, and rules in its plan, every reader of "a live run holds the lock" that 4.6 lists and
no other unit owns: `V/state/commits.py::_live_lock_run`, `V/state/handcommits.py` (lines 418, 629),
`V/state/cmd_cycle.py` (line 177), and the five readers of "this run holds an entry" of map
claims-locks-and-team 1.2. A reader that means "an exclusive run" gets a hunk here; one that means
"any run" gets a test that holds it.

**After.** `rd-book`.

**Red first** (`U/test_rd_locks_worlds.py`).
- W1. Two sessions each run `vsdd survey story <id>` for two stories of one open wave of a legacy
  plan. On the base the second answers exit 1, "the lock is held by a live run". After: both hold a
  run; the lock table holds a shared entry a run on the branch scope and one entry a story's scope.
- W2. A third session asks for a story that is held: refused with the holder's run, session and
  `stale_at` in the words; nothing written.
- W3. Exclusive against shared, both ways: `survey plan` and `survey wave` while a story run is
  live, and `survey story` while a wave run is live, are refused in 1.0's words (book rows).
- W4. The same launch asks again and gets its run back; another launch never ends a live run.
- W5. An entry gone stale by 1.0's rule is taken over: the old run is ended first with
  `ended_by: taken_over`, every other entry of that run goes, the event `lock.taken_over` carries
  its five keys, and a gate asked with the old run answers `run_ended`.
- W6. `vsdd lock release --run <id>` ends that run alone; the bare form with two live runs exits 1
  and names each run with its `--run` line, and that line, run as printed, works.
- W7. The hook runner fed a `SessionEnd` payload: every entry of the session goes.
- W8. Two processes race `take_stories` for one story: exactly one holds it.
- W9. The count under the lock: with the count one short of the bound, a story lands and gives
  its entry back between a survey's read and its take; the take counts it once (from the reader)
  and takes one story, not two. A story in the reader's answer and in the table is counted once.
  A story at the merge and a fix story are taken at the bound and at `stories_in_flight`; a story
  at the merge is taken beside a live entry that names its module.
- The pair table: for each of (holder exclusive or shared) by (taker exclusive or shared) by
  (holder live, stale, same launch, another launch), the answer by hand from 4.6.

**Break rows.** Read and check of `take_stories` outside `lock.flock`. The reader called before
the lock is taken. A story counted twice. `release_story` outside the file lock, or before the
story's records are written. A shared take that ignores a
live exclusive entry, and the reverse. 1.0's same-session rule applied to a rolling run. `_take_over`
leaving the ended run's other entries. No event on a takeover. `own` refreshed by any call of the
session. The bare release ending every run. `holds_story` true for any entry of the run.

**Bound.** Same as 1.0: the survey and checkpoint rows of every exclusive frame; every refusal's
words; `U/test_state_locks.py` unedited; `seen` refreshed exactly as in 1.0. Moves, named: two
standalone story runs side by side; a story run's lock entries; `launch` in a run record; the bare
`lock release` with several runs live. What the first draft of this card named as one more move is
gone with the design's revision: `/vsdd-factory:story <id>` typed again in the same session ends
the interrupted run and resumes the story, as in 1.0 (2.9; section 9, D-3), and this unit has the
world for it.

**Read first.** `V/hooks/origin.py`, `main.py`: that the call's tie to its launch is cheap enough to
read on every guarded call (probe 5 of `rd-probes`).

### `rd-prelude` — the prelude's three changes (small; level 1)

**Builds.** `REACH` gains `increment`; `JOB_COMMANDS` gains `'gate increment'`; `runStories` takes a
third parameter `after`, awaited for each child after the child. Both tables are one-line literals
today and `runStories` changes inside its thunk, so no hand-written line is added on balance: the
file stands at exactly 400 by the check's count (map wave-workflow-script 1.1).

```
rd-prelude  hunk  N/workflow-lib/prelude.js   # REACH, JOB_COMMANDS, runStories
rd-prelude  own   TW/rd_prelude.test.mjs
```

**After.** `rd-book`.

**Red first** (the workflow harness on the stamped scripts). `runStories(units, {}, after)` awaits
`after(u, r)` for each child before the barrier returns, gives each child's own result back, and a
throwing `after` loses no result. `converge({perimeter: 'increment'})` holds a finding of scope
`integration`. A relay of `gate increment` is given the background sentence.

**Break rows.** `after` not awaited. `after` run before its child returned. `increment: ['unit']`.
The job command left out.

**Bound.** Same as 1.0: `TW/prelude.test.mjs`, `universal.test.mjs` and every script's own test
file, unedited; the cap of 400 lines; and each shipped script's own part. On that last point the
design says `story.js` stays "byte for byte"; the prelude is stamped into every script, so the file's
bytes and its digest in the manifest move with this unit. What is held byte for byte is the script's
own code after the stamped region: one test compares that text, for all twelve scripts, with the
base's. Moves, named: twelve digests in the manifest.

### `rd-increments` — the increment's record, its states, the new limits (medium; level 2)

**Builds.** `V/state/increments.py` whole (4.2): `listing` (for a continued 1.0 cycle the closed wave
closures first), `open_one`, `covered_head`, `uncovered`, `members`, `fix_stories`, `state`,
`due(root, cycle, repo, asker=None)`, `named` (the stories the open increment lists in
`unrecorded`), and `cut`. The closure field `unrecorded`. The id `I-NNN` and its hub form. The hand-commit walk over the listing. The five limits
of 4.14.

```
rd-increments  own   V/state/increments.py
rd-increments  hunk  V/hub.py                 # split_subject: I-NNN.<repo>
rd-increments  hunk  V/state/handcommits.py   # _start, _covering, _covered_head, _first_wave,
                                              # _is_wave_of_plan walk increments.listing
rd-increments  hunk  V/config.py              # limits: batch_agents, stories_in_flight, batch_runs,
                                              # unmeasured_stories, measure_after
rd-increments  hunk  P/schemas/config.schema.json, closure-record.schema.json
```

**After.** `rd-sched` (for `closure-record.schema.json`), `rd-locks` (for `handcommits.py`).

**Red first** (`U/test_rd_increments_worlds.py`).
- W1. `vsdd config` answers the five keys with their defaults; a `measure_after` above
  `unmeasured_stories` is refused. On the base the keys are unknown.
- W2. A cycle with one increment cut, a round stored `done` at commit C1 and the increment closed;
  one hand commit before C1 and one after. The release perimeter's hand-commit listing starts at C1.
  On the base a closure of kind `increment` is read by nobody and the listing starts at the
  baseline's head. (The start is printed as `metrics.hand_start` by `hand_of`, `gate_wave.py` line
  349, which the release gate imports, `gate_release.py` line 22; that the release gate's answer
  carries the key I infer and did not read.)
- W3. Two processes cut at once: one id, one open increment.
- Worked examples by hand from 3.1, 3.5 and 3.7: `state` in each of its four words; `due` with an
  increment open and with none, at one landing short of `measure_after`, at it, with nothing in
  flight; `members` for a span of none, one and three stories and a hand commit; `uncovered` after
  the last closed span; `listing` for a cycle with two closed waves and one increment.

**Break rows.** `due` blind to the asker (the asker's own `increment` run read as another
measure). `named` read from a closed increment. Waves listed after increments. `covered_head` taking the last round and not the
highest `done` round. `members` over `..head` with no base. `state` `gating` with an open fix
story. `due` true while a decision on the increment is open. The id chosen outside `flush.lock`.
`split_subject` blind to `I-NNN.<repo>`.

**Bound.** Same as 1.0: on a cycle that holds wave closures alone, every answer of the hand-commit
listing (`U/hand_commits_oracle.py` and the `test_hand_commits_*` files, unedited; 73 break rows are
anchored on `handcommits.py`). Moves, named: five configuration keys.

**Read first.** `V/state/minting.py` is not needed (the id is allocated under one clone's lock and
the `cycle` claim, 3.1). The defaults wait for OD-11 and for `rd-probes`.

### `rd-frontier` — the frontier (large; level 3)

**Builds.** `V/state/frontier.py` whole (2.4, 2.5, 2.8): `state_of`, `standing`, `at_the_merge`,
`base_for`, `width`, `batch`, and the reader of the unmeasured count's record parts that a survey
hands to `take_stories`; and the read-only command `vsdd frontier` (4.12). `standing` computes no
base: `base_for` is called by `vsdd frontier`, a survey and an admission. Row 11 (`held_module`) is built here and
in `rd-locks` over whatever `modules` a story names; the key, the plan gate's row and the methods
are `rd-modules`'s. The decision behind row 8 is `rd-stalled`'s; here row 8 names its state.

```
rd-frontier  own   V/state/frontier.py
rd-frontier  own   V/state/cmd_frontier.py
rd-frontier  own   P/schemas/frontier.schema.json
rd-frontier  hunk  V/policy/walls.toml        # [callers] read: frontier
```

**After.** `rd-sched`, `rd-locks`, `rd-increments`.

**Red first** (`U/test_rd_frontier_worlds.py`). `vsdd frontier --json` exits 2 on the base.
- W1. The table of 2.4, one world a row, first row that fits: delivered; descoped; in flight (a
  story scope held by a live run); blocked; held by a request; unplanned; stalled; waiting, with
  each open predecessor and its own state; held by the integration state in each of its reasons;
  ready, with the base. `merging` inside the poll window, and `ready` at once when the open
  increment names the story in `unrecorded`.
- W10. A story at the merge, by each of its four signs (a `queued` answer; `merge.<id>` open, then
  approved; an intent file; the open increment's `unrecorded`): rows 8 to 11 are not judged. The
  confirmation's world A: the count at the bound, a story answers `queued` and gives its entry
  back: the count does not fall, no other story becomes ready, and after the poll window the
  story is `ready` and is the batch. World B: the increment `red`, the story's base not in the
  covered head, a predecessor delivered and not covered: `ready`, its recorded base kept. The
  same in `held`. A stale intent (its commit is not on the target): at the merge once; after the
  delivery dropped the intent, an ordinary story.
- W11. The asker at the bound: with the count at exactly the limit and three of those stories
  held by run R, `state_of(..., asker=R)` answers `ready` for each of the three and `unmeasured`
  for a fourth story R does not hold; asked with no asker the three are `in_flight`.
- W2. Chores first: beside an undelivered scaffold chore no other story is ready.
- W3. `base_for`, the table of 2.5 by hand: every predecessor covered, in `clear`, `gating` and
  `red` (the covered head each time, never the target head); a predecessor delivered and not
  covered, in `gating` (the merge of the last one) and in `red` (held); a fix story of the open
  increment (the target head); `held`; the unmeasured count one short of the bound and at it; a
  story begun, one not begun whose recorded base is behind and whose worktree is clean, and one
  whose worktree is not.
- W4. `batch`: sixteen one-agent stories fill it; eight two-agent stories fill it; a wide story
  that does not fit is passed over and the next narrow one is added; two ready stories that name
  one module: the first is added, the second is `held_module`; the count left of
  `stories_in_flight`; the unmeasured bound; the agent budget's rule; priority class then natural
  id.
- W8. The asker: a story a live run holds is `in_flight` for every asker but that run and that
  run's launch; for those the rows after it are judged (blocked, stalled, waiting, held).
- W9. No row asks git: the worlds of W1 run with `git` taken off the path; `standing` over a
  ready fix story answers its state and no base.
- W5. The same store read by two sessions gives the same answer in the same order.
- W6. A legacy plan: for every story of every legacy world of the book, `ready` holds exactly
  where 1.0's `admissible` and `dependencies_delivered` hold and no blocking decision stands (a
  differential test over generated plans).
- W7. A story file that does not load is listed as a fault with the file named; the others stand.

**Break rows.** One a row of the table (the row skipped or moved). A descoped predecessor read as
delivered. `base_for` answering the target head for a story that is no fix story. The asker
ignored (the run's own hold read as `in_flight`). The module clause left out of the batch. The
bound counting landings alone. The bound off by one, either way: the right rule is that a story
is held when it is not in the count and the count is at the limit, so the take may fill the count
to exactly the limit and never past it. The asker's own story refused by the bound. A story at
the merge left out of the count. A story at the merge held by `red`, by `held`, by the bound or by
the module rule. `standing` calling `base_for`. A batch wider
than `limits.batch_agents`. A two-lens story given width 1. The order by id alone.

**Bound.** Nothing of 1.0's path calls the frontier yet: every book row is unchanged. Moves, named:
one new command and its place in the `read` group.

**Read first.** `V/state/story_unit.py::unit_decisions`, `V/state/surveys/settle.py::held_by`.

### `rd-gate` — the increment gate (large; level 3)

**Builds.** `vsdd gate increment` (3.2 to 3.4, 4.5), measured in this unit where 1.0 measures a
wave: in `.worktrees/_integration`, under `deliver.lock`. The members are the span's, the base is
the stored one, nothing is settled, a merge without its record makes the answer `pending` (3.1:
the trailer test here, the host test with `rd-tree`), the scenarios are those due by 3.3's rule
(every citer landed), the suite's own tests are the members' red tests, the seed is
drawn from the increment's id. Fix stories of a failed round are filed with the increment as origin
and are locked for the calling run before they are admitted. `vsdd story new-fix --increment`. The
perimeter `increment`.

How the file is cut: `V/gates/gate_wave.py` is moved to `V/gates/gate_increment.py` with its shared
machinery (the check table, the worker, the round's write and trim, the rotation, the proof of the
tree) taking a subject in place of a wave id; a thin `gate_wave.py` keeps the wave's front and the
names other modules import, until `rd-retire` deletes it. So the machinery has one home from this
unit on, and no later unit moves it again.

```
rd-gate  own   V/gates/gate_increment.py      # by git mv; _check_increment, measure, work, _finish
rd-gate  own   V/gates/cmd_gate_increment.py
rd-gate  own   P/schemas/increment-gate-data.schema.json
rd-gate  hunk  V/gates/gate_wave.py           # thinned to the wave's front
rd-gate  hunk  V/gates/fixstories.py          # fix_units, _one (the lock entry), _write_story (origin)
rd-gate  hunk  V/delivery/newfix.py, cmd_story_new_fix.py   # new_fix, _mode, _origin: --increment
rd-gate  hunk  V/state/verdicts.py            # PERIMETERS, WORKFLOW_PERIMETER, ROUND_SOURCES: increment
rd-gate  hunk  P/schemas/verdict.schema.json  # the perimeter enum gains increment (line 6); wave stays
rd-gate  hunk  V/state/convergence.py         # the reach of increment (line 38)
rd-gate  hunk  V/state/gate_evidence.py       # the gate list (line 57)
rd-gate  hunk  V/state/evaluations.py         # the unit key increment.<I>
rd-gate  hunk  V/gates/gate_release.py        # _rotation (OD-10); the imports
rd-gate  hunk  V/flags/tree_checks.py, V/flags/lifecycle.py   # the gate name in the forms
rd-gate  hunk  V/gates/checks/mutation.py, fidelity.py, ui.py # the due rules read the subject
```

Import sites the design's 4.5 does not name, found by search, each a line of this unit's plan:
`V/state/surveys/row_ingest_packet.py` (line 162, `gate_wave.CHECKS`), `row_maintain.py` (line 126,
`gate_wave.batches_of`), `V/gates/gate_sweep.py` (line 312), `V/gates/env.py` (lines 305, 775),
`V/gates/gatelib.py` (line 1766), `V/delivery/deliver.py` (line 325), and the contracts gate, whose
answer is validated against `wave-gate-data` (`V/gates/cmd_gate_contracts.py` lines 38 and 74,
`gate_contracts.py` line 62). The last is a question for the designer (section 9, D-4).

**After.** `rd-sched`, `rd-locks`, `rd-increments`.

**Red first** (`U/test_rd_gate_worlds.py`). `vsdd gate increment` exits 2 on the base.
- W1. Two stories green alone and red together have landed: the answer is `passed: false` with a
  suite finding and one fix unit, `priority: P0`, `source` the finding's key verbatim, origin
  `increment:I-001:r1`, admitted by the calling run, its lock entry that run's.
- W2. The members are exactly the delivered stories that are not covered and whose `merged_sha`
  is the round's head or an ancestor of it, whatever wave the view gives them (3.1); the round
  records them. A late member: a story whose record arrived after the span that holds its merge
  had closed is a member of the next increment, its merge commit named.
- W3. The base is the stored `delivery.base`; a head that does not descend from it refuses.
- W4. The rotation: a scenario is due in the round where the last of its citers lands (every
  citer delivered or descoped, each delivered one covered or a member, at least one a member:
  3.3); with one of two citers landed it is not due; a must-pass scenario is evaluated again when
  a later member cites its contract; must-pass never rotated out; the seed from the id and the
  head; no batch when an earlier passed round scored the sample.
- W9. A merge without its record in the span: the answer is `pending`, and the increment's
  closure lists the story in `unrecorded`; asked again with the same set, the closure is not
  rewritten; after the story's delivery adopted the merge the list is emptied and the story is a
  member. The verdict of an increment validates against `verdict.schema.json`. A descoped story
  whose merge commit, with its trailer, stands in the span (revision 3; 3.1): not named, no
  `pending`, the commit listed as a hand commit and the measure goes on; a story named in
  `unrecorded` and then descoped leaves the list at the next ask.
- W5. A hand commit in the span is listed; a rewritten history refuses.
- W6. A passing record is served at the same head; a failing one never.
- W7. A member's unit carries the findings its story review deferred, from the stored records alone
  (to be confirmed before the plan: Appendix B).
- W8. `vsdd story new-fix --increment I-001 --round 1 --run <run>`: one finding, one story.

**Break rows.** Members by the plan's wave. Members by "the merge lies in the span" alone (a late
member dropped). A scenario due at its first citer. `unrecorded` not stored, or not emptied. The
verdict schema without `increment`. The base from the stories' bases. `pending` stopping
the measure for a story that is merely not delivered. A merge without its record listed as a hand
commit. A descoped story named in `unrecorded` (the measure then waits for a story no batch can
take). A scenario evaluated with one of two citers landed. The seed without the id. Due by admitted stories. A fix story admitted with no lock
entry. A failing record served. The round without `stories`. The reach `unit` alone. The evidence
written with gate `wave`.

**Bound.** Same as 1.0: the six files `U/test_gate_wave_*.py`, unedited, and the book's `gate wave`
rows; and a differential: on a world where one increment's span is one whole wave and nothing else
landed, the 23 keys of `gate increment` equal those of `gate wave` but for `gate`, `subject` and
`metrics.moved`. Moves, named: one gate name and one perimeter more until `rd-retire`;
`metrics.in_flight`; under OD-10 (a) the release gate's `holdout_batches`. 29 break rows are
anchored on `gate_wave.py` and move with the file.

**Read first.** The parts of `gate_wave.py` the design did not read (lines 1040 to 1085, 1205 to
1290, 1420 to 1510, 1770 on), `treejob.py`, `gatelib.py`, `jobs.py`, the three due rules,
`V/state/story_unit.py::build`; `V/policy/walls.toml` and `V/rules/gate_guard.py` for every row keyed
by a gate's name (the `measure` group of `[callers]` is `gate`, so I infer no row needs the new name).

### `rd-admit` — admission asks the frontier (large; level 4)

**Builds.** 2.7's nine steps and 4.2: `admissible` from the frontier; `admit` with the holder test,
the readiness check, the base by `base_for`, the ancestry check of 2.2, the forward re-cut, the
`admitted_by` test inside the closure's write; `require_story` with the holder test; a story that is
not ready listed and not admitted.

```
rd-admit  hunk  V/state/admission.py          # admissible, admit, require_story
rd-admit  hunk  V/state/worktrees.py          # create_story: the forward re-cut
rd-admit  hunk  V/state/surveys/units.py      # admit_units: not_ready is no fault
rd-admit  hunk  V/state/preconditions.py      # _row_story_admitted
rd-admit  hunk  V/state/surveys/story.py      # the row's words
rd-admit  hunk  P/schemas/story-unit.schema.json   # blocked.kind: waiting
```

**After.** `rd-frontier` (and so `rd-locks`).

**Red first** (`U/test_rd_admit_worlds.py`).
- W1. A fast-route change of two stories joined by `depends_on`: on the base `vsdd survey feature`
  returns both as units that start (map survey-and-admission 1.3, inferred there). After: the
  dependent is listed with `blocked: {kind: "waiting", open: true}`, has no closure and no worktree.
- W2. A legacy plan whose first wave closed with a descoped story: on the base `vsdd survey wave`
  admits its dependent. After: the dependent is not admitted and is named.
- W3. Two story runs: a gate asked for a story with the other run's id answers `not_holder`.
- W4. Pull-request mode, the merge recorded and the remote head not yet fetched: `not_ready`, "the
  target branch does not yet hold the merge of <id>", nothing written; the next call admits.
- W5. A story not begun whose recorded base is behind is cut again at the new base; a begun story
  keeps its base.
- W6. A hotfix cycle and a maintenance cycle: admission as in 1.0 (book rows).
- W7. The five kill points of 8.8, each with the kill injected and the next call made.
- W8. Two processes admit one story: `admitted_by` is written once.

**Break rows.** The readiness check removed. The ancestry check removed. The `admitted_by` test
left outside the write. The holder test passing any entry. A begun story cut again. `not_ready`
raised as a fault. The base read from the target under `red`.

**Bound.** Same as 1.0: `U/test_admission.py`, `U/test_survey_build_units.py`,
`U/test_fix_admission_first.py` unedited; the book's survey rows on every legacy world; the real
story run. Moves, named: W1, W2, the value `waiting`, the words of `story_admitted`, `not_holder`
for a run that gave a story back. 8 break rows are anchored on `admission.py`.

### `rd-measure` — the `increment` frame (large; level 4)

**Builds.** `V/state/surveys/increment.py` (4.3): the survey that takes up the open increment or
cuts one, then asks 3.1's stop and stores what it found, for at most `limits.gate_minutes` since
the run began (3.1, revision 3); its units (the increment's open fix
stories, locked and admitted into the run), the frame's configuration, the close rule of 3.7, the
closure at the checkpoint; the preconditions `increment_due`, asked with the caller's launch as
the asker, and, for a standard cycle, the four clauses of `verify_ready`. In this unit the frame
is exclusive: no batch runs beside a measure. `rd-tree` makes it a rolling frame.

```
rd-measure  own   V/state/surveys/increment.py
rd-measure  hunk  V/state/preconditions.py           # new increment_due; _row_verify_ready
rd-measure  hunk  V/state/surveys/row_units.py       # _SERVES; the evaluation row's unit key (line 256)
rd-measure  hunk  V/state/surveys/row_stages.py      # _counters_row serves increment (lines 494, 512)
rd-measure  hunk  V/state/surveys/row_hand_commits.py, V/state/handcommits.py   # PRESENTED; line 1430
rd-measure  hunk  P/schemas/survey.schema.json       # config.frame of increment
```

**After.** `rd-gate`. For `preconditions.py`, the later of `rd-admit` and `rd-measure` is cut After
the earlier (different functions).

**Red first** (`U/test_rd_measure_worlds.py`). `vsdd survey increment` exits 2 on the base.
- W1. Four landings since the baseline and nothing open: the survey cuts `I-001` with the baseline's
  head as base. Asked again, it takes that one up and cuts nothing.
- W2. Nothing due: exit 1 with the row, no lock, no run, only the marker consumed.
- W3. The plan's order edited since the schedule: `schedule_stands` unmet, "the plan changed since
  it was scheduled: run /vsdd-factory:plan".
- W4. A passed round, a converged verdict, the fix stories delivered: `vsdd checkpoint increment`
  closes it; the next cut's base is that round's commit; the spans are contiguous.
- W5. An open fix story, or a verdict not converged: not closed. A fix story that waits on a
  person: the checkpoint answers `blocked` and the measure is not due until it is settled.
- W6. `vsdd survey verify` with two stories landed after the last closed span: refused, "2 stories
  landed after the last measure: run /vsdd-factory:increment". With all waves of a legacy plan
  closed: ready, as in 1.0.
- W7. Killed during the cut: the next survey takes the open closure up.
- W8. "The fix stories of I" found by the admitting run's record and, where that record does not
  stand, by a round of I's closure (1.0's two readers under their new names).
- W9. With the clone at `limits.stories_in_flight`, the increment's fix stories are still taken
  (SQ-6: otherwise a full clone could not fix a red increment).
- W10. The confirmation's C1-3. An increment is open with a fix story whose re-measure answers
  `pending`: the survey exits 0 with a run; the same clerk asks again, with the same launch:
  `increment_due` holds for it, it gets the same run back and the same units. On this unit's base
  without the asker the second call exits 1 ("increment <I> is being measured by run <id>") and
  the first run is left live with the increment scope. A survey of another launch of another
  session meanwhile: refused with the first run named.
- W11. The cut comes before the stop: four landings, one of them a merge without its record: the
  survey cuts `I-001`, stores `unrecorded`, answers `pending`; the second call from the same
  launch gets the run back; no second increment is cut.
- W12. The survey's wait has a bound (the confirmation's C2-6; 3.1). A merge stands without its
  record and nothing adopts it: every call of the same launch answers `pending` while less than
  `limits.gate_minutes` have passed since the run's `start`; the first call after that answers
  exit 0 with the run, no unit, and `config.frame.pending` still naming the story;
  `vsdd checkpoint increment` then ends the run and frees the scope, and the increment stays
  open with `unrecorded` standing. On this unit's base without the bound the survey answers
  `pending` for as long as it is asked. (The world sets the run's `start` back; it waits for no
  clock.)

**Break rows.** The survey's `pending` for a merge without its record with no bound. A second increment cut while one is open. The base read from the target and not
from the covered head. A close with no converged verdict; with an open fix story. `verify_ready`
blind to an uncovered landing. Fix stories found by any `increment` run. `due` with the increment's
decision open. `increment_due` asked with no asker. The stop asked before the cut.

**Bound.** Same as 1.0: the book's rows of `survey wave`, `checkpoint wave`, `survey verify`;
`U/test_survey_build_frames.py` unedited. Moves, named: none on a legacy world; the words of
`verify_ready` for a plan with a `schedule`.

**Read first.** `V/state/surveys/__init__.py`, `steps.py`, `verify.py`, `plan.py`.

### `rd-status` — the status, the catalogue, the briefing (medium; level 4)

**Builds.** 4.11: `cycle.waves` as the view with the derived state; `cycle.wave`; the new
`cycle.frontier`, `cycle.increments`, `cycle.chain`, `runs`, `runs_more`; `--increment`; the
catalogue's `ready` and `in-progress`; the briefing's lines. The status carries each story's
state and reason and no base (2.1): it calls `frontier.standing`, never `base_for`.

```
rd-status  hunk  V/state/status_report.py     # _waves, _wave_counts, _wave_stories, _stories_part; new parts
rd-status  hunk  V/state/cmd_status.py        # _wave_view; --increment
rd-status  hunk  V/state/catalogue.py         # _waves, _admitted
rd-status  hunk  V/state/status_checks.py, status_survey_build.py
rd-status  hunk  V/rules/session_briefing.py
rd-status  hunk  P/schemas/status.schema.json
```

**After.** `rd-frontier`; `rd-driver` (file: `session_briefing.py`).

**Red first** (`U/test_rd_status_worlds.py`). On the base `vsdd status --json` has none of the new
keys and `--increment` exits 2. Worlds: the counts by state against the frontier's; the stories
listed in flight, then ready, then blocked (each with how many wait on it), then waiting; 30 and a
count; two live runs and a third whose `own` stamp is old, marked `suspect`; `running` as 1.0
defines it; the lines of 10.2 that are the status's, each printed in its state; a ready fix
story of an open increment with `git` taken off the path: listed `ready`, no base, no subprocess.

**Break rows.** `runs` holding the first live entry alone. `suspect` never set. A wave's state read
from a stored closure. The stories' order. `running` changed. The caps of 16 runs and 60 increments.

**Bound.** Same as 1.0: every key of the book's `status --json` rows on a legacy world but one.
Moves, named: the new keys; and `cycle.waves[W]` reads `open` where 1.0 reads `gating` while a
member of the wave is undelivered (2.6 derives the state; 1.0 reads the wave closure). 32 break rows
are anchored on `status_report.py`.

**Read first.** `V/state/status_report.py`, `cmd_status.py`, `catalogue.py`, `status_checks.py`:
every reader of `cycle.wave` and of the first live lock entry.

### `rd-modules` — stories name their modules (medium; level 4)

**Builds.** OD-7 (b): the frontmatter key `modules`; the plan gate's row `P-MODULES`; the frontier's
row 11 (`held_module`); the modules a fix story names; and the sentences that tell the story-writer and the plan
reviewer, because a real plan fails `P-MODULES` the day this unit lands unless the agents are told.

```
rd-modules  hunk  V/policy/artifacts.toml     # [story.frontmatter] modules
rd-modules  hunk  P/templates/story.md
rd-modules  hunk  V/gates/gate_plan.py        # new _p_modules; PLAN_CHECKS
rd-modules  hunk  V/state/frontier.py         # row 11, held_module
rd-modules  hunk  V/gates/fixstories.py       # _write_story: modules of the findings' paths
rd-modules  hunk  P/methods/decompose.md, story.md, review-stories.md   # the modules sentences alone
rd-modules  hunk  P/agents/story-writer.md
```

**After.** `rd-frontier`, `rd-gate`.

**Red first** (`U/test_rd_modules_worlds.py`). A feature story that names no module: `vsdd gate
plan --json` passes on the base and answers `P-MODULES` after. Two ready stories that name one
module: `vsdd frontier` gives the second `held_module` with the story in flight and the module,
while the first is in flight, and `ready` once it is delivered or given back. A name that is no
module of the map. A project with no module map. A fix story written from a finding with a location.

**Break rows.** Row 11 dropped. A story given back still holding its modules. A predecessor pair
held apart by the row. `P-MODULES` passing an unknown name. A fix story with no `modules`.

**Bound.** Same as 1.0: the plan gate's rows on a legacy plan, where `P-MODULES` is not asked (my
ruling for the plan, to be confirmed: section 9, D-6). Moves, named: one frontmatter key, one plan
gate row.

### `rd-batch` — the `deliver` frame (large; level 5)

**Builds.** `V/state/surveys/deliver.py` (4.3, 2.8): the preconditions; the upkeep (the descope of a
story whose blocking decision is stored `rejected` and that nobody holds; the closure of a story
delivered in a run that never reached its checkpoint); the take of the batch's story locks; the
admissions; the re-measure; the units; the answer's `config.frame` and `limits.stories_per_run`; the
checkpoint of a run that has no closure of its own.

```
rd-batch  own   V/state/surveys/deliver.py
rd-batch  hunk  V/state/surveys/units.py           # cycle_units: the deliver branch (the stories the run holds)
rd-batch  hunk  V/state/preconditions.py           # new story_takeable (asked with the launch), no_legacy_run
rd-batch  hunk  V/state/checkpoint.py              # progress of a rolling run, from the run's progressed
rd-batch  hunk  V/state/surveys/row_units.py       # _SERVES; child_stories for a rolling run
rd-batch  hunk  V/state/surveys/steps.py           # checkpoint_closure for a frame with unit false;
                                                   # checkpoint_release: every entry of the run
rd-batch  hunk  V/state/surveys/row_leftovers.py   # _contested
rd-batch  hunk  P/schemas/survey.schema.json       # config.frame of deliver
```

**After.** `rd-admit`.

**Red first** (`U/test_rd_batch_worlds.py`). `vsdd survey deliver` exits 2 on the base.
- W1. The plan of `rd-sched` W1: the first survey takes the scaffold chore alone. With the chore
  landed and not yet covered nothing else is ready, and the measure is due; with the chore covered
  the next survey takes `A1` and the free stories, in order, up to the width, each cut from the
  covered head.
- W2. A second survey from another launch while the first run is live: it takes other stories and
  lists the held ones with their run. Two processes at once: no story in both answers.
- W3. `A1`'s merge is recorded while its run is still live: a new survey takes `A2`.
- W4. Nothing can be taken: exit 1, "nothing can be taken now: ..." with the counts, no lock, no
  run. A stale schedule: the row of `rd-measure` W3. A batch typed by hand beyond
  `limits.batch_runs`: refused by the survey's own row (SQ-30; a limit only the route read would
  bind the driver and not a person).
- W5. Killed after the story locks and before the admissions: the next survey completes.
- W6. `vsdd checkpoint deliver --run <run>`: `done` when every story of the run is delivered or
  descoped; every entry of the run released; no closure of kind `deliver` written.
- W7. A run with only upkeep to do starts no story and ends `done`, with `progress: true`.
- W10. The re-measure of one story answers `pending`: the survey exits 0; the same command again,
  from the same launch, passes its preconditions, gets the same run back, takes no further story
  and answers the same units. On this unit's base, without the asker, the second call is refused
  and the first run is left with its entries.
- W11. A batch whose every story was assessed at its own end: its checkpoint answers
  `progress: true`. A batch whose stories all failed their first step with no record: `false`.
- W12. A survey whose stories were all taken by another run between its preconditions and its
  take: exit 1 with `story_takeable` unmet, no run id, the run it began ended `nothing_taken`, no
  entry left.
- W13. Two stories that name one module, both ready: one batch takes one and lists the other as
  `held_module`; two processes that survey at once take at most one of the two between them.
- W14. A lock entry of a `wave` run stands: exit 1, `no_legacy_run`, nothing written.
- W8. The set of units equals the set admitted (the successor of 1.0's test of the two batch
  computations).
- W9. At a hub with no `--repo`: exit 2, loud, until `rd-hub`.

**Break rows.** An unmet row taking a lock. A survey of another launch given the first run back.
A survey of the same launch refused, or given a second run. A re-entered run taking more stories.
`progress` left at its default for a batch. A run kept after it took nothing.
A width over the limit. Units beyond the admitted set. A story a live run holds taken. The
checkpoint leaving a story's entry. The upkeep descoping without the story's lock.

**Bound.** Same as 1.0: the book's rows of every other frame; `child_stories` for the exclusive
frames. Moves, named: two commands.

**Read first.** `V/state/surveys/row_leftovers.py`; `steps.py`: that a frame can stand without a
closure.

### `rd-wf-increment` — the measuring script and its method (medium; level 5)

**Builds.** `WF/increment.js` (4.10): 1.0's wave script from the fix story's stop on, with the
increment's survey, gate, fix command and perimeter; a reviewer that reviewed the pass before told
what landed since that pass, a reviewer that did not told the whole span; the needs of a pass those
of every member; a `pending` gate answer asked again until `limits.gate_minutes`, then `partial`;
a survey answer that is not `pending` and still names a merge without its record (the survey's
own wait ran out: 3.1, revision 3) ends the run `partial` with the same summary, with no fix
story started and no gate asked. The method `review-increment`, which the script's adversary step names.

```
rd-wf-increment  own   WF/increment.js
rd-wf-increment  own   TW/increment.test.mjs, TW/increment_scenario.mjs
rd-wf-increment  own   TL/test_rd_wf_increment_*.py
rd-wf-increment  own   P/methods/review-increment.md
rd-wf-increment  hunk  P/agents/adversary.md          # the method in its list
rd-wf-increment  hunk  TL/roster.toml                 # increment = { calls = ["story"] }
```

**After.** `rd-measure`, `rd-prelude`.

**Red first.** On the workflow harness, the shipped file (absent on the base): the wave script's
cases carried ("pt::resume", "fx::short", "res::keys", "cmd::forms"); no gate while a fix story
waits; a reviewer whose `reviewed_sha` is not the gate's commit measured nothing; the records
rebuild to the script's verdict; a survey answer with a filled `config.frame.pending` and no
`pending` state: `partial`, "Increment <I> measured nothing: the merge of <ids> is on <branch>
and is not recorded. /vsdd-factory:deliver adopts it.", no child and no gate step in the
scenario. Through the launcher (`U/test_rd_wf_increment_seams.py`): the
script's own command lines, dumped from a scenario, run on a real world: the survey, the gate, the
fix command, the checkpoint.

**Break rows.** The gate asked while a fix story waits. `--settle` sent. A `pending` answer ending
the run at once, or read as a pass. A survey answer whose `config.frame.pending` is filled read
as a yes (a fix story started, or the gate asked). A review at another commit counted. A reviewer of the pass
before told the whole span, or the fix commits alone; a lens new at pass two told only what landed
since pass one. The
perimeter `wave`. A close skipped on the catch.

**Bound.** Same as 1.0: `TW/wave.test.mjs` and `TL/test_wave_workflow.py` unedited (the wave script
stands until `rd-retire`). Moves, named: one script, one method, one roster row.

### `rd-tree` — the measure beside the landings (large; level 5)

**Builds.** 3.2 and 4.9: the increment's own worktree and lock; the walls that treat it as the
integration tree; a started product from it; the `increment` frame made a rolling frame with the
target's increment scope; the due rule's `measure_after`; the close rule without the head equality.

```
rd-tree  hunk  V/project.py                   # classify_worktree: _increment
rd-tree  hunk  V/state/worktrees.py           # new increment_path, set_increment; unit_tree
rd-tree  hunk  V/gates/gatelib.py             # integration_under_lock(tree, lock)
rd-tree  hunk  V/gates/gate_increment.py      # work, _measured, integration_is_ours(path)
rd-tree  hunk  V/gates/env.py                 # start: an increment subject
rd-tree  hunk  V/state/locks.py, V/hooks/liveness.py   # _belongs: a call in the increment tree
rd-tree  hunk  V/state/surveys/increment.py   # FRAME rolling; the scope; close_rule
```

**After.** `rd-measure`; `rd-admit` (file: `worktrees.py`); `rd-driver` (file: `liveness.py`).

**Red first** (`U/test_rd_tree_worlds.py`).
- W1. A `deliver` run is live and `vsdd survey increment` is asked: refused on the base of this
  unit, a run after. A delivery lands while a measurement runs: it waits on no gate; the round's
  commit is the one read; the tree stands at it to the round's last write.
- W2. The hook runner fed a write into `.worktrees/_increment` by a builder: blocked, as for
  `_integration`. A reviewer's finding is grounded there.
- W3. A tree at that path that is not the tool's: nothing is reset and the remedy is printed.
- W4. `vsdd env start --subject I-001 --head <sha>` runs from that tree under its lock.
- W5. A second `survey increment` beside a live one: ends with no run kept, naming the holder.
- W6. The increment closes at a commit that is no longer the target's head.
- W7. The host test (3.1, test (b)): asked as `host.find` by the story's branch and the target,
  through `host.plain_run`; a pull request in state `merged` whose merge commit is in the span
  names the story; one that is `open` does not; a host that cannot be asked is `pending` with
  that reason. A story that is descoped is not asked for (revision 3; 3.1).
- W8. World A's measure side, through the launcher (this unit's base holds the frontier, the
  admission and the standalone story run; the route's part is `rd-route` W14): pull-request
  mode, a fake host with a queue, `limits.unmeasured_stories` small. A story answers `queued` at
  the bound and its run ends; the host merges it; the `increment` survey answers `pending` and
  stores `unrecorded`; `vsdd frontier --json` lists the story `ready` with `merge: true` though
  the count is at the bound; `vsdd survey story <id>` admits it; its delivery adopts the merge;
  the gate's next ask measures with the story a member; the increment closes and the count
  falls. With the at-the-merge rule taken out (a break row) the story reads `held_integration`,
  the survey refuses it, and the measure stays `pending`.
- W9. World B the same way: a story cut from an uncovered merge is at the merge when the
  increment turns `red`; it is admitted though its base is not in the covered head, adopted, and
  the increment's next round has it as a member.

**Break rows.** The host asked by `vsdd status`. A `merged` pull request outside the span naming
its story. `deliver.lock` held for the measurement. `classify_worktree` blind to the tree. The
proof skipped before the reset. `unit_tree` answering the integration tree. The tree not forced to
the round's commit. The lock dropped before the last write.

**Bound.** Same as 1.0: `verify`, `release` and the sweep keep `.worktrees/_integration` and
`deliver.lock` (book rows of `gate release`; `U/test_gate_wave_tree.py` unedited). Moves, named: a
second worktree; the `increment` frame's lock entries.

**Read first.** `V/hooks/main.py` and every rule that judges a path by its place and names
`_integration`; `V/gates/env.py`, `treejob.py`.

### `rd-wf-deliver` — the batch script (medium; level 6)

**Builds.** `WF/deliver.js` (4.10): the argument `repo`, the survey, one `runStories` over the
survey's units, the close, one way out. It has no gate stage and computes no batch. The clerk at a
story's own end is added by `rd-story-end`.

```
rd-wf-deliver  own   WF/deliver.js
rd-wf-deliver  own   TW/deliver.test.mjs, TW/deliver_scenario.mjs
rd-wf-deliver  own   TL/test_rd_wf_deliver_*.py
rd-wf-deliver  hunk  TL/roster.toml           # deliver = { calls = ["story"] }
```

**After.** `rd-batch` (`rd-prelude` is in its base); `rd-wf-increment` (file: `roster.toml`).

**Red first.** On the workflow harness, the shipped file (absent on the base): the run starts
exactly the units the survey answered, in its order; an unmet precondition returns `blocked` with
the rows, opens no run and asks no checkpoint; a unit whose `blocked.open` is true is not started;
the checkpoint's word is the run's; the wave script's cases carried ("pt::limit", "pt::resume",
"res::keys" under 2,000 bytes, "cmd::forms"). Through the launcher
(`U/test_rd_wf_deliver_seams.py`): the script's two command lines, dumped from a scenario, run on a
real world.

**Break rows.** The script slicing the units itself. A waiting unit started. No checkpoint after a
thrown error. The script's word standing over the checkpoint's. A `workflow()` call that is not
`story`. A result over its cap.

**Bound.** Same as 1.0: every other script's tests; `runStories` as `verify`, `feature`, `maintain`
and `multi` call it. Moves, named: one script, one roster row; with `rd-wf-increment` the shipped
workflows are fourteen.

### `rd-stalled` — a dependency that was descoped (small; level 6)

**Builds.** OD-6 (a), 7.7: the plan gate's finding `P-GRAPH:descoped`; the decision that descoped
the dependency in the frontier's words; the `blocked` decision of a stalled story, opened once by
the `deliver` survey's upkeep, with the two ways on in its packet.

```
rd-stalled  hunk  V/gates/gate_plan.py            # _p_graph
rd-stalled  hunk  V/state/frontier.py             # row 8 (stalled): the decision in why
rd-stalled  hunk  V/state/surveys/deliver.py      # the upkeep: the decision, reason dependency_descoped
```

The file that builds the decision's packet is to be read (`V/state/surveys/packet.py`,
`row_packets.py`); it is a hunk of this unit.

**After.** `rd-batch`, `rd-modules` (for `gate_plan.py` and `frontier.py`).

**Red first** (`U/test_rd_stalled_worlds.py`). `S-2` depends on `S-1`; `S-1` is descoped. On the
base `vsdd gate plan` passes. After: it answers `P-GRAPH:descoped`, owner `story-writer`; `vsdd
frontier` gives `S-2` the state `stalled` with the decision; `vsdd survey deliver` opens
`blocked.S-2` once, however often it is asked; rejecting it descopes `S-2` at the next survey and
`S-3`, which depends on `S-2`, stalls in turn; removing the dependency in the plan makes `S-2`
ready. The line of 10.2 names two remedies and each, run as printed, works.

**Break rows.** A descope read as a delivery. The decision opened at every survey. The gate
passing. The packet without its remedies.

**Bound.** Same as 1.0: `P-GRAPH:ring` and `dangling`. Moves, named: one finding key, one reason.

### `rd-team` — the claim under rolling (large; level 7)

**Builds.** 4.7, 6.1, 6.2, 6.4 to 6.6, but for the push at a story's own end (`rd-story-end`) and
the merge without its record (`rd-team-measure`): a batch claims the stories it has just locked and
no `cycle` claim; a lost race is an answer; a busy `sync.lock` is `pending`; a dead claim leaves at
any sync of the four full reasons, with the paths it covered; two clones that claim stories of one
module; T-ROLL.

```
rd-team  hunk  V/state/claims.py                     # _TEMPLATES, BATCH_WORKFLOWS: deliver, increment
rd-team  hunk  V/state/surveys/row_team_claims.py    # _wants, survey_claim, survey_answer; batch, the_batch go
rd-team  hunk  V/state/claims_sync.py                # releasable
rd-team  hunk  V/state/sync.py                       # _no_live_run_but, _local: the removal with its paths
rd-team  hunk  V/state/surveys/deliver.py, increment.py   # elsewhere; the cycle claim held elsewhere
rd-team  hunk  V/state/frontier.py                   # the tie-break between clones of 6.2
rd-team  own   T/team/test_rd_team_*.py
```

**After.** `rd-batch`, `rd-measure`, `rd-modules`, `rd-stalled` (for `frontier.py` and `surveys/deliver.py`), `rd-tree` (file: `surveys/increment.py`).

**Red first** (two clones and a remote, on `U/_team_repo.py` and the team harness).
- W1. Clone B asks for a batch while clone A's is live. On the base B's `survey wave` is refused by
  the `cycle` claim (book row). After: B's `survey deliver` takes stories and neither clone holds
  `cycle`.
- W2. Both ask at once over four ready stories with a width of two: the sets are disjoint; the
  loser of a pushed claim lists the story under `elsewhere` and gives its lock entry back; none of
  the four claim codes stands in an answer, an event or the status problems.
- W3. Killed between the claim and the admission: the claim of the story, not begun, leaves at the
  next sync in a commit that carries the paths it covered.
- W4. `sync.lock` busy at the take: `pending` with the retry line (today a fault: inferred by the
  map and by the design, not run).
- W5. `survey increment` while another clone holds `cycle`: `ok: true`, `state: "elsewhere"`, no
  unit, no run kept.
- W6. A claim left by a run that ended without a checkpoint, while another batch of the clone is
  live: removed at the next survey's sync. On the base it stays, because no sync is full.
- W7. Two clones claim stories that name one module: the later gives its story back when it is not
  begun.
- W8. The write-path guard's second case judges a `deliver` and an `increment` run.

**Break rows.** `deliver` wanting `cycle`. The claim after the admission. A lost story keeping its
lock entry. A claim code printed for a lost race. A removal without its paths. Units beyond the
claimed set. The guard blind to the new names.

**Bound.** Same as 1.0: every book row with team use off; with it on and one clone, the rows of
`story`, `feature`, `verify`, `maintain`. Moves, named: the workflows of the two claim rows; what a
batch claims. 50 break rows are anchored on `claims.py`, 10 on `row_team_claims.py`.

**Read first.** `V/state/sync.py` whole (the maps left lines 1653 to 2083 unread), `claims_sync.py`,
`handoff.py`, `minting.py`, the `row_team_*` rows; the plugin floor.

### `rd-carry-gate`, `rd-carry-frames`, `rd-carry-cross` — the successors (medium each; levels 6, 6, 7)

**Build.** No product code. Each writes, beside the tests that reach a guarantee through a wave
command, the test that reaches the same guarantee through the commands that stay, on the same
legacy worlds; and a table of every old test id with its successor, or with the thing it retires
with and why (`--settle` and the moved stories retire with `_settle`; their guarantee, that a story
waiting on a person holds only what depends on it, is `rd-frontier` W1 and `rd-admit`).

| Unit | Carries | After |
|---|---|---|
| `rd-carry-gate` | the six files `U/test_gate_wave_*.py` (3,458 lines: the job, the tree, the rotation, the fix units, the command's forms) and the five smoke files of `E/smoke/` that name the wave gate | `rd-tree` |
| `rd-carry-frames` | the tests of the wave frame and of what goes through `survey wave` and `checkpoint wave`: `U/test_survey_build_frames.py` and `_units.py` (their wave rows), `test_fix_wave_frame_fix_stories.py`, `test_fix_wave_descoped_pending.py`, `test_wf_wave_seam.py`, `test_hand_commits_items.py` and the others map survey-and-admission S13 names | `rd-batch`, `rd-measure` |
| `rd-carry-cross` | what is left under `X/`, `T/conformance/`, `T/hooks/`, `TL/` (`test_wave_workflow.py`, `test_wave_prompt_words.py`) and `TW/` (the cases of `wave.test.mjs` the two new scripts' tests do not already hold, `team_claims_batch.test.mjs`, the four universal cases) | `rd-wf-deliver`, `rd-wf-increment` |

```
rd-carry-<x>  own  U/test_rd_carry_<x>_*.py, TW/rd_carry_<x>.test.mjs, E/smoke/test_rd_carry_<x>__*.py
rd-carry-<x>  own  U/rd_carry_<x>_successors.toml
```

**Tests.** Every successor passes on the trunk beside its predecessor. Every break row of a
predecessor has a successor row on the new test.

**Bound.** No product file changes; no old test file is edited. The report gives, for each old
file, the count of test ids and the count of rows, which must be equal. By my count 160 files under
`U/` name a wave in some form and 51 of them call a wave command; the first number includes files
that only pass the word as a perimeter or a fixture's key, which need no successor. The exact list
is the planners' first act.

### `rd-story-end` — a story's own end (medium; level 8)

**Builds.** 4.8: `vsdd story checkpoint --story <id> --run <id>`; the batch script's clerk that runs
it when a child returns; and, with team use on, the push of that story's records then (OD-8 (a);
this part is dropped under (b)).

```
rd-story-end  own   V/state/cmd_story_checkpoint.py
rd-story-end  hunk  V/state/surveys/row_units.py     # new checkpoint_story(ctx, story); child_stories calls it
rd-story-end  hunk  WF/deliver.js, TW/deliver.test.mjs, TW/deliver_scenario.mjs   # the after clerk
rd-story-end  hunk  V/state/handoff.py, V/state/surveys/row_team_records.py       # part T: the story's end
```

**After.** `rd-wf-deliver`, `rd-team`.

**Red first** (`U/test_rd_story_end_worlds.py`). The command exits 2 on the base.
- W1. In a live batch a story's child has ended `blocked`: the command opens the story's decision,
  writes its closure and gives its lock entry back; the run stays live; `vsdd frontier` shows the
  story `blocked` and its dependents `waiting` on it while the batch still runs. On this unit's base
  the story reads `in_flight` until the batch's checkpoint.
- W2. Run twice: the same answer and one decision. `run_ended`; `story_not_in_run`; a busy store
  with the same command as its remedy.
- W3. A delivered story: the closure closed, its evidence dropped, its entry released.
- W4. The stuck rule counts the story's end and the batch's checkpoint as one run.
- W5. On the harness: the clerk runs once a child, a clerk that fails loses no child's result, and
  the batch's checkpoint settles what the clerk did not reach.
- W6 (part T). A's story lands and its child returns while A's batch runs on: B's next survey
  admits the dependent. On this unit's base B waits for A's batch to end. Nothing of another story
  travels in that push. A busy `sync.lock` then: the story is settled and released all the same,
  `pushed: false`, exit 0, and the batch's checkpoint pushes (SQ-13).

**Break rows.** The entry kept. A story another run now holds assessed at the batch's checkpoint.
A second decision. The stuck count doubled. Part T: another story's records in the push; a begun,
undelivered story's branch not pushed.

**Bound.** Same as 1.0: the checkpoint of every exclusive frame; T-HANDOFF for an exclusive run.
Moves, named: one command; part T moves the boundary of one team rule.

### `rd-route` — the route names the new workflows (medium; level 7)

**Builds.** 2.10 and 4.4: the rows of the route for a standard cycle whose plan is ready; the answer
of kind `wait`; the person's "wait" line for a live exclusive run alone. This is the switch: from
this landing the route never names `wave`, for a new plan or a legacy one.

```
rd-route  hunk  V/state/route.py              # next_step; _live_lock_answer; _frontier_state in place of
                                              # _wave_walk_state, _wave_rows, _wave_state
rd-route  hunk  P/schemas/status.schema.json  # next.kind: wait
```

**After.** `rd-wf-deliver`, `rd-wf-increment`, `rd-status`, `rd-driver`, `rd-tree` (revision 2:
the rows of 2.10 presuppose a measure that runs beside batches, which `rd-tree` makes of the
frame, and the worlds of a story at the merge need the route and the host test in one base;
`rd-tree` stands at level 5, so the level of this unit does not move).

**Red first** (`U/test_rd_route_worlds.py`, through `vsdd status --json`).
- W1. A ready story: `next.command` is `deliver`. On the base it is `wave`.
- W2. Two batches live and nothing more to take: `next.kind` is `wait`, `next.command` is
  `vsdd status --json --wait 100`, and `args` holds the runs, the pending launches (none in this
  world) and the reason (2.10 row 5, 4.4). On the base the route answers the person's line, "a
  run lock is held by a live run".
- W3. A measure due and no `increment` run live: `increment`.
- W4. A live exclusive run: the person's line, in 1.0's words (book row). A row that names an
  exclusive workflow while a rolling run is live: `wait`.
- W5. An increment at its cap: `human` with `finding.I-00n` on the first try (the successor of the
  scenario test `S/packaging/tests-python.md` names).
- W6. An amendment request open, nothing live, nothing ready: `feature` with `amend`.
- W7. Everything delivered and measured: `verify`. One landing uncovered: `increment`.
- W8. For every world of `rd-frontier` W1: when `next` names a workflow, that workflow's survey
  exits 0 (the route never names a survey that would refuse).
- W9. A legacy plan: `deliver`, and the batch it takes is the open wave's stories.
- W10. At a hub: the answer names no member until `rd-hub`; `survey deliver` refuses loudly.
- W11. The plan's order edited while stories are in flight: `wait`, then `plan` (8.9; by SQ-12
  the plan row gains "or the plan is closed and its schedule is stale").
- W12. On a team, nothing left here but stories other clones hold and no run of this clone live: a
  person's line that names each story with its holder (SQ-29; no row of 2.10 fits the case).
- W13. Launches that take nothing. Three launches of `deliver` in a row whose surveys ended their
  runs `nothing_taken`, each older than the pending window: `next` is the person's line "three
  launches in a row found nothing to take: ...", and `driver.empty_launches` is 3. Two such with
  a launch between whose run took a story: no stop, the count is 1. A run ended `nothing_taken`
  is in no `idle_runs`. One surplus launch after a window that was too short: no stop.
- W14. The confirmation's worlds A and B, driven. A: the count at the bound; a story answers
  `queued`; the host merges it; the `increment` run is live and its gate answers `pending`:
  `next` is `deliver`, not `wait`; the batch takes that story alone; its delivery adopts the
  merge; the measure measures; the increment closes; `next` names `deliver` for the stories the
  bound held. B: the increment `red`, a story that depends on unmeasured work at the merge:
  `next` is `deliver`; it is taken and adopted; the increment's next round has it as a member. In
  neither world does a run end without progress.

**Break rows.** A `nothing_taken` run counted as idle. A launch whose run ended `nothing_taken`
not counted as empty. The empty count not set back by a launch that took a story. `deliver` named
while `story_takeable` is unmet. `increment` named beside a live
`increment` run. `wait` with a ready story and room. A shared entry answering the person's line.
`verify` with an uncovered landing. A batch named while the increment waits on a person.
`limits.batch_runs` ignored.

**Bound.** Same as 1.0: every row of the route that names no wave (the rows of the specification,
the plan and the release; book rows; the cases of `U/test_route*.py` that name no wave, unedited).
Moves, named: every book row whose `next` was `wave`, edited here; the route's wave cases move with
their successors named. 41 break rows are anchored on `route.py`.

### `rd-team-measure` — the measure on a team (medium; level 8)

**Builds.** 6.3: T-CUT as the team case of 3.1's stop (the stop itself, in every mode, is
`rd-gate`'s and `rd-tree`'s): a story another clone delivered whose record has not arrived is named
by its trailer in the fetched span, with the clone that holds its claim; only the holder of the
`cycle` claim measures, and the other clones admit on its tracked rounds; the measure is not due in
a clone while another holds `cycle`; a recorded round is pushed when it is recorded, by a partial
sync of the increment's closure.

```
rd-team-measure  hunk  V/gates/gate_increment.py     # the holder of a pending story that is another clone;
                                                     # the round's push before the command answers
rd-team-measure  hunk  V/state/increments.py         # cut and due on a team; unrecorded: the claim's holder
rd-team-measure  hunk  V/state/surveys/increment.py  # the survey's pending answer after its sync
rd-team-measure  hunk  V/state/sync.py               # a partial sync of one closure (to be read)
rd-team-measure  own   T/team/test_rd_team_measure_*.py
```

The recognition needs no host on this path: the merge the host made for the tool carries the
story's trailer, read from the fetched commits. T-CUT is no row of `increment_due`; the route and
the status ask neither git nor the host for it.

**After.** `rd-team`, `rd-tree`, `rd-wf-increment`.

**Red first.** W1: clone B's story is merged at the host and B has not synced its record. A's
survey cuts the increment, stores the story in `unrecorded`, pushes the closure, and answers
`pending` (exit 0) naming the story and B; a second survey from the same launch gets the same
run back and cuts no second increment (3.1, "The cut": the stop is asked after the cut). A round
that meets the same case answers `pending` and measures nothing, and A's run asks again; after
B's sync A measures and counts the story's needs. On this unit's base the holder is not named. W2: B admits a story on
A's tracked round and never measures. W3: `increment_due` is unmet in B while A holds `cycle`. W4:
every round of every increment names a run of the clone that held `cycle` then. W5: A's round
fails; before A's run has checkpointed, B's next survey (after its opening sync) reads `red` and
holds a dependent of what landed after the covered head. On this unit's base B reads `gating`
until A's checkpoint. W6: the push of a round fails: `not_pushed`, tried again at the next round.

**Break rows.** The stop removed. The stop widened to every story held elsewhere (1.0's T-WAVE).
B measuring for itself. The measure due in two clones. The round pushed only at the checkpoint.

**Bound.** Same as 1.0: `gate increment` with team use off. Moves, named: T-WAVE becomes T-ROLL
and T-CUT.

### `rd-drive` — the lead's loop (medium; level 8)

**Builds.** The `drive` skill of 2.10 and 4.10: a workflow is started and the session then waits in
`vsdd status --json --wait 100`; the row `wait` runs the same call; the skill counts nothing and
remembers no run (the stop for no progress is the route's, `rd-route`); the release line is run
only for a run the status marks `suspect` whose launch the Workflow tool reported ended in the
conversation as it stands.

```
rd-drive  hunk  P/skills/drive/SKILL.md       # the block gains two lines; step 3; step 4 leaves; step 5
rd-drive  hunk  TL/test_skills_control_files.py   # its literals of the skill's sentences and description
                                                  # (lines 154 to 165, 189)
rd-drive  own   TL/test_rd_drive_*.py, U/test_rd_drive_replay.py
```

**After.** `rd-route`, `rd-probes` (its answers 2, 3, 4 and 7 decide the skill's wording).

**Red first.** A skill has no launcher of its own, so its test is a replay: the rows of step 3,
read from the shipped file by a small interpreter in the test, applied to the status answers of a
real world through the launcher. A workflow is started and the waiting status follows; a story
lands while a batch is live and the waiting status returns `deliver` within its interval; on `wait`
nothing is started; the replay is cut and started again with no memory (a compaction): nothing is
started twice and no `--run` line is run; a `human` line for no progress turns the driver off. On
the base a `wait` meets the row "Anything else" and the driver stops. A lint holds a row for each
`next.kind` of the status schema, and a lint holds that the skill's text names no count of runs.

**Break rows.** The skill waiting for a run's end before it asks again. Something started that
`next` did not name. A run released that the status does not mark `suspect`, or after a
compaction. A count kept in the skill.

**Bound.** Same as 1.0: the rows `human` and `done`, the section on failures, and one workflow at a
time wherever `next` names an exclusive workflow. Moves, named: the skill's description; step 4.
What a replay cannot show is shown by the rolling proof (`two_batches`, `started_at_the_merge`,
`driver_ok`).

### `rd-hub` — rolling at a hub (large; level 9)

**Builds.** 6.7: the frontier, the batch, the lock scopes, the increment and its tree per member;
a dependency that crosses members; the member the route names; the hub's `integrate` stage due by a
closed increment; a hub-level run excluded by any member's rolling run.

```
rd-hub  hunk  V/state/hub.py                  # route, _answer_wave_repo; wave_parts, owes_part, wave_closed
rd-hub  hunk  V/state/surveys/row_hub.py      # _MEMBER_FRAMES, _SITE_FRAMES, hub_wave_subject
rd-hub  hunk  V/state/surveys/multi.py        # the member's part (lines 122 to 138)
rd-hub  hunk  V/gates/hubdue.py               # integrate, _waves_of
rd-hub  hunk  V/gates/gate_increment.py       # the member's site: I-NNN.<repo>, _increment/<repo>
rd-hub  hunk  V/state/surveys/deliver.py, increment.py   # repo=
```

**After.** `rd-route`, `rd-tree`, `rd-team-measure` (for `gate_increment.py`).

**Red first** (worlds on `U/hub_run_project.py`). Two members' batches live side by side. A story
of one member that depends on a story of the other waits for its delivery. `vsdd gate increment
--repo a` writes `increment.I-001.a.json` and measures in `.worktrees/_increment/a`. `gate
integration` falls due when a member's increment closes. `survey multi` is refused while a member's
rolling run is live, and the reverse. `vsdd status --json` names the first member, in the
configuration's order, with a ready story or a due measure. Team use at a hub is refused as in 1.0.

**Break rows.** A batch holding two members' stories. An increment over two members. Two members'
increment trees forced at once. `integrate` due by a wave closure. `multi` admitting past `admit`.

**Bound.** Same as 1.0: `gate integration`, `gate contracts`, the release at a hub (book rows).
Moves, named: a member's measured part is `I-NNN.<repo>`.

**Read first.** `V/state/hub.py`, `V/gates/hubgate.py`, `hubdue.py`, `row_hub.py`,
`surveys/multi.py`, `WF/multi.js`: every reader of a wave's part; how `multi` lists its carried
stories and its fix stories.

### `rd-retire` — the wave path goes (large; level 10)

**Builds.** The third movement of 1.1: a new plan's closure holds `schedule` and no `waves`;
`P-WAVES` means "the schedule stands"; the wave frame, the wave gate's front, `--settle`, the moved
stories, `open_wave` and the two wave preconditions are removed; the perimeter `wave` folds into
`increment`, which lists both workflows so that a continued 1.0 cycle's records still read; the
retired commands answer exit 2 with the new command's name; `wave.js` becomes the stub of 4.10.

```
rd-retire  hunk  V/gates/schedule.py          # work, _store_waves, layer_now, move_stories, _following_wave,
                                              # wave_scenarios: kept only behind the legacy reader
rd-retire  hunk  V/gates/gate_plan.py         # _p_waves
rd-retire  hunk  V/state/admission.py         # open_wave, _wave_closed go
rd-retire  hunk  V/state/preconditions.py     # _row_baseline_check, _row_earlier_waves_closed go
rd-retire  hunk  V/state/surveys/units.py     # the wave branch of cycle_units
rd-retire  hunk  V/state/verdicts.py, convergence.py, gate_evidence.py
rd-retire  hunk  V/state/claims.py            # wave leaves both rows
rd-retire  hunk  V/delivery/newfix.py, cmd_story_new_fix.py   # --wave
rd-retire  hunk  V/state/hub.py               # the three wave readers go
rd-retire  hunk  V/gates/cmd_gate_contracts.py, gate_contracts.py   # the schema's name, if it is renamed (D-4)
rd-retire  hunk  WF/wave.js, TL/roster.toml   # the stub; wave = { calls = [] }
rd-retire  hunk  U/v10_book/*.json            # the rows of the retired commands
rd-retire  own   U/rd_retire_successors.toml
# removed: V/gates/gate_wave.py, V/state/surveys/wave.py; V/gates/cmd_gate_wave.py and the wave
# frame's commands become the retired answers; the test files whose every id has a successor
```

**After.** `rd-route`, `rd-hub`, `rd-team`, `rd-team-measure`, `rd-story-end`, `rd-stalled`,
`rd-modules`, the three `rd-carry-*`.

**Red first** (`U/test_rd_retire_worlds.py`).
- W1. `vsdd gate wave`, `survey wave`, `checkpoint wave` and `story new-fix --wave` exit 2 and name
  the new command, which, run as printed, works. On this unit's base they run.
- W2. `/vsdd-factory:wave` on the harness returns `blocked` at once with the sentence of 10.2: no
  survey, no run.
- W3. `vsdd plan schedule` on a new plan stores `schedule` and no `waves`; `metrics.waves` is still
  the map.
- W4. `vsdd gate plan`: a member's order key edited since the schedule gives `P-WAVES:stale`; a
  legacy closure passes while `waves` is not empty.
- W5. A step record and an evidence record named `wave`, of a continued 1.0 cycle, are still read
  by the verdict.
- W6. A lint with a short list of allowed places: no other line of `V/` names the gate `wave` or
  the workflow `wave` (risk R15).

**Break rows.** A retired command that still runs. A stub that opens a run. `waves` still written.
The perimeter's row without `wave` among its workflows. The lint's list widened.

**Bound.** The report measures one thing above all: every test id collected at the base of the
build and absent at this unit's return is a row of a successor table, with its successor's id or
the thing it retired with. Moves, named: the wave rows of the book go; the gate names are eleven
again; the shipped workflows stay fourteen, one of them the stub.

### `rd-methods` — what the agents read (small; level 11)

**Builds.** The rest of 4.15: the sentences of the nine methods, three agents, one skill and one
asset that say a wave closes, a wave gate measures, or two stories are safe because they sit in
different waves. `review-wave.md` is removed.

```
rd-methods  hunk  P/methods/decompose.md, story.md, review-stories.md, review-story-diff.md,
                  holdout-eval.md, security-review.md, ui-review.md, holdout-scenarios.md
rd-methods  hunk  P/agents/story-writer.md, holdout-evaluator.md, adversary.md
rd-methods  hunk  P/skills/retro/SKILL.md, P/assets/design-system/constraints.yaml
rd-methods  hunk  V/policy/artifacts.toml     # the lifecycle sentences (lines 89, 313, 551)
```

**After.** `rd-retire`.

**Tests.** `TL/test_when_step_names.py` and `TL/test_agent_files.py` as they stand; a lint that
no shipped method, agent or skill says "wave gate", "of a `wave` gate" or "in different waves"; the
real story run.

**Break rows.** One sentence left in each file.

**Bound.** Every other sentence of those files is byte for byte the base's: the report prints the
diff, and it holds the named lines alone.

### `rd-wf-plan` — the plan script's two sentences (small; level 11)

**Builds.** 4.1's last row: the review task ends "Waves as scheduled (a view: a wave holds no story
back): ..." and adds "Longest chain: <n> stories"; the summary names the chain.

```
rd-wf-plan  hunk  WF/plan.js, TW/plan.test.mjs, TW/plan_scenario.mjs
```

**After.** `rd-retire`. **Red first.** The two sentences on the harness. **Break rows.** The chain
line dropped; the old summary. **Bound.** `measure()` still requires `metrics.waves` as a map; every
other line of the script's own part is the base's.

### `rd-driver` — one driver flag a session (small; level 2)

**Builds.** 2.10 and 4.6: the driver flag as one file a session,
`.factory/local/drivers/<session id>.json`, with 1.0's fields and cap; `vsdd driver on`, `pause` and
`off` write and remove the caller's own; the briefing's driver line reads the file of the session it
briefs; the session's end removes it; a `local/driver.json` 1.0 wrote is read as the flag of the
session it names until that session writes its own.

```
rd-driver  hunk  V/state/driver.py             # driver_path, driver_read, driver_set, driver_clear take the session
rd-driver  hunk  V/state/cmd_driver.py         # (to be read) the three commands
rd-driver  hunk  V/hooks/liveness.py           # release: the session's flag
rd-driver  hunk  V/rules/session_briefing.py   # the driver line's reader
rd-driver  own   U/test_rd_driver_worlds.py
```

**After.** `rd-book`; `rd-locks` (file: `liveness.py`, which `rd-locks` changes first: 3.3).

**Red first.** W1: two sessions turn the driver on; each reads `on` and its own `since`. W2: one
turns it off; the other still reads `on`, and its briefing still carries the driver line (on the
base both are off). W3: a session ends: its file is gone, the other's stands. W4: a
`local/driver.json` of 1.0 naming session A: A reads it; B reads `off`; A's next `on` writes A's
own file and the old one is read no more.

**Break rows.** One file for the clone. `off` removing another session's flag. The legacy file
read for every session.

**Bound.** Same as 1.0 for one session: every answer of `vsdd driver` and the briefing's line.
Moves, named: the flag's path.

**Read first.** `S/records/driver-flag.md`, `V/state/cmd_driver.py`, every reader of
`local/driver.json` (the status report among them).

### What revision 1 adds to the units

The reviews of round 1 changed the design in places that cut across the cards above. This table is
part of each unit's card: the unit's plan carries the row's worlds red first and its break rows.
"N" is the finding (`REVIEW-RESPONSES.md` has each): AC-n is `against-the-code-1-n`, NW-n is
`nothing-weaker-than-1-0-1-n`, BMP-n is `buildable-migratable-provable-1-n`.

| Unit | Also builds (design) | Also proves, red first | N |
|---|---|---|---|
| `rd-sched` | `schedule.members`, and `schedule.order` over exactly those ids; a story file with a `source` is no member (4.1, 4.13) | A fix story's file written and not admitted: the digest does not move, `schedule_stands` holds, a plan run does not schedule it. A member's key edited: stale. `predecessors` gives the chores' implied edges, marked implied | AC-8, AC-6 |
| `rd-locks` | every take judges every entry of its scope; `lock_join`; `_take_over` on the caller's table; `take_stories` with modules and the counts; the launch rules; `own` by held stories; `progressed` (2.7, 2.9, 4.6) | `run_begin` and `lock_join` beside a stale entry and a live shared entry on one scope: refused, nothing taken over. A takeover that removes the ended run's other entries; the caller's write does not put them back. Two processes, two stories of one module: one is taken. Two processes at the edge of `stories_in_flight` and of the unmeasured bound: not overshot. A `deliver` survey beyond `batch_runs`: refused under the lock. The same launch again: the same run, whatever it recorded. A `story` survey of another launch of the same session: the first run ended, a new one. A story given back by run A and taken by run B: calls in its worktree refresh B's `own` and not A's | AC-4, AC-5, NW-5, BMP-5, AC-13, NW-11 |
| `rd-increments` | `covered` and `uncovered` from the rounds' `stories`; `members` as "not covered and merged at or before the head"; `unrecorded` (the trailer test); `state` with `held` for a fix story's decision; `due` from records; `continues` (3.1, 3.5, 9.1) | A delivered story listed in no closed round is uncovered, wherever its merge lies. A late member. `state` is `held` while a fix story waits on a person. `due` asks no git (run with `git` off the path) | AC-3, NW-1, NW-2, BMP-9 |
| `rd-frontier` | the asker; the rows `merging` and the chore's `waiting`; the base rule of 2.5; the batch built one story at a time with the module clause; the unmeasured count; records alone (2.4, 2.5, 2.8) | W3, W4, W8, W9 of its card. A readiness chore delivered and not covered: every other story `waiting` on its measure; covered: ready; descoped: nothing stalls. A `queued` story: `merging` for the poll window, then `ready` | AC-1, NW-6, BMP-4, NW-4, AC-6, BMP-9 |
| `rd-gate` | `_pending` as the stop for a merge without its record; `scenarios_due` by citers; the suite's own tests from the members; the gate name in `flags/tree_checks.py::FORMS`, `flags/lifecycle.py`, `convergence.py::REACH`, `gate_evidence.py`, `row_hand_commits.py::_history` (3.1, 3.3, 4.17) | A kill after `move_branch`: the span holds the trailer and no record: `pending`, then a member after the adoption, never a hand commit. Two citers of one contract in two increments: the scenario is evaluated in the second; a must-pass scenario again when a later member cites its contract. A whole-tree flag form refuses at the gate `increment`. A noted hand-commit refusal becomes the run's `blocked` decision | AC-3, NW-1, NW-3, AC-11 |
| `rd-admit` | step 5 asked with the run as the asker; the ancestry check for same-site predecessors only; the re-cut only with a clean worktree (2.2, 2.5, 2.7) | A story's own decision opened between the batch's choice and its admission: `not_ready`, nothing written. A cross-member predecessor delivered: admitted (on the base of this unit's first draft the ancestry test never holds). A not-begun story with uncommitted work: the recorded base is kept | AC-1, NW-6, BMP-4, AC-7, AC-14 |
| `rd-measure` | the survey's `pending`; `units` as the increment's own fix stories (`cycle_units`' increment branch); `no_legacy_run`; `progress` of an increment run (3.1, 4.3, 4.8) | `cycle_units` for an `increment` run lists no story of a live batch. A fix story waits on a person: the run ends `blocked`, the state is `held`, the deliver survey admits nothing planned | BMP-10, NW-2, AC-2 |
| `rd-status` | `runs` with pending launches, `driver`, the counts; records alone; the briefing inside its ceiling (4.11) | The status and the briefing with `git` off the path. The briefing's time over a plan of 200 stories, stated, under 2,000 ms | BMP-9 |
| `rd-modules` | the module rule in the batch's choice and in the take (with `rd-locks`); `P-MODULES` for undelivered members only (2.4, 4.1) | One batch, two same-module stories; the same in two racing surveys. A delivered member with no `modules`: no finding | AC-5, NW-5, BMP-5, BMP-7 |
| `rd-batch` | W10 to W14 of its card | | AC-1, AC-2, AC-9, BMP-2, BMP-6 |
| `rd-wf-increment` | the lens rule; the `pending` wait (3.3, 4.10) | A security lens that becomes due at pass two is given the whole span. A `pending` gate answer is asked again and the run does not end | NW-8, AC-3 |
| `rd-tree` | the host test of 3.1 (a story at the merge) beside the tree and its lock | A `queued` story the host merged, and a story a person merged under an open `merge` decision, each with no trailer in the fixture: `pending` by the host's answer; a host that cannot be asked: `pending` with that reason | NW-1, AC-3 |
| `rd-team` | `row_team_delivery.py`: T-BRANCH's survey row on the run's own units, `checkpoint_held` under T-ROLL; the module tie-break after the claim (4.3, 6.2, 6.5) | An `increment` run on a team fetches and brings in no branch of another batch's story. Two clones claim two same-module stories: the second gives back one that is not begun | BMP-10, NW-5 |
| `rd-story-end` | sets `progressed`; owns `P/schemas/story-checkpoint-result.schema.json` | | AC-2, BMP-8 |
| `rd-route` | pending launches; `wait` with its command; `vsdd status --wait`; the stop for no progress; an exclusive row judged by its own branch scope; the hotfix walk (2.10, 4.4, 7.1) | The status right after a launch line: `wait`, not `deliver` again. A surplus launch: no live run and no idle run (it is one empty launch: revision 2). Two idle runs with a progressing run still live between their launches: the stop, and the live run goes on. Runs that end interleaved, one with progress: the count is back to nothing. Three empty launches: the stop. A second driving session with nothing to take: `wait`, and the waiting status returns when a story is ready. A hotfix opened during a rolling build: its `feature` is named while batches are live; while its run is live `deliver` is still named; its release; its merge-back listed as a hand commit of the open increment. `vsdd status --wait` returns within its interval after a landing | BMP-1, BMP-2, AC-9, AC-10, BMP-14 |
| `rd-hub` | `hub_join` through the new `lock_join`; the cross-member rules (6.7) | `multi` beside a member's live batch and a dead batch's stale entry: refused. A member's red increment holds that member's dependents only | AC-4, AC-7 |
| `rd-retire` | the kept form of `vsdd checkpoint wave`; the searches of 4.17 as a lint | A run record of workflow `wave`: its checkpoint settles and releases. The lint fails on a `wave` literal, a reader of `waves` or a call of `lock_entries` that is neither changed nor on the kept list | BMP-6, AC-11 |

### What revision 2 adds to the units

The confirmation of revision 1 (`reviews/confirm-1.md`) changed four rules of the design. This
table is part of each unit's card, as the one above is. "N" is the confirmation's finding.

| Unit | Also builds (design) | Also proves, red first | N |
|---|---|---|---|
| `rd-locks` | `take_stories` judging the unmeasured count whole under the file lock, with the survey's reader for the two parts that are not in the table; a fix story and a story at the merge refused by the run's width alone; the module rule not asked of a story at the merge; `release_story` under the file lock, after the story's records (2.7, 4.6) | W9 of its card | C1-1, C1-2 |
| `rd-increments` | `due` with the asker; `named`; the closure field `unrecorded` (3.1, 4.13) | `due` with an increment open and a live `increment` run: not due for no asker and for another launch, due for the run's own launch. `named` answers the open increment's list and nothing of a closed one | C1-3, C1-1 |
| `rd-frontier` | `at_the_merge` and its four signs; rows 8 to 11 not judged for such a story; the unmeasured count as a set with the stories at the merge in it; the bound as "would be added"; the asker's own story never refused by the bound; the stories at the merge first in the batch; `standing` without a base (2.4, 2.5, 2.8, 3.7) | W10, W11 and the new clause of W9 of its card | C1-1, C1-2, C1-7 |
| `rd-gate` | the stories found stored in `unrecorded`; the verdict schema's `perimeter` value (3.1, 4.5, 4.13) | W9 of its card; W2 and W4 as corrected | C1-1, C1-5, C1-4 |
| `rd-admit` | step 5 asks neither the module rule nor the bound of a story the run holds; a story at the merge is admitted by rows 1 to 7 and keeps its recorded base (2.7) | A run that took the last place under the bound admits every story it took (on the base of revision 1's text each is `not_ready`). A story at the merge admitted while the increment is `red` and while it is `held`; its base is not cut again | C1-2, C1-1 |
| `rd-measure` | `increment_due` asked with the launch; the cut before the stop; the survey storing `unrecorded` (3.1, 4.3) | W10 and W11 of its card | C1-3, C1-1 |
| `rd-batch` | `story_takeable` met by a story at the merge in every state; the reader handed to the take; the stories at the merge taken first (2.8, 4.3) | A take that fills the count to exactly the bound: every story admitted; the re-measure of one answers `pending`; the clerk's second call gets the same run and the same stories, each admitted (the confirmation's C1-2, both halves). A batch at the bound whose only takeable story is at the merge: it takes that story | C1-2, C1-1 |
| `rd-status` | the status's stories without a base; `driver.empty_launches` and `empty` read with the `nothing_taken` runs (2.1, 4.11) | the clause added to its worlds | C1-7, C1-9 |
| `rd-tree` | the host test named: `host.find` through `host.plain_run` (3.1) | W7, W8 and W9 of its card | C1-8, C1-1 |
| `rd-route` | a launch whose survey took nothing counted as an empty launch; `deliver` named for a story at the merge while a measure waits (2.10) | W13 and W14 of its card | C1-9, C1-1 |
| `rd-team-measure` | the closure pushed when `unrecorded` is written; the holding clone's adoption in every state (6.3) | Clone B's story is `queued` and the host merges it; clone A's measure answers `pending` naming B and pushes `unrecorded`; B's next `deliver` survey takes the story though B reads the increment `red`; B's story end pushes the record; A measures | C1-1 |
| `rd-retire` | the fourth search of 4.17: the word `wave` in every shipped schema, table and policy file | The lint fails on a closed list that holds `wave` and not `increment` | C1-5 |
| `rd-spec` | the read-back of the delta's part 0, revision 2: the phrases that find a sentence left in an old form | The read-back's list is run over the pages as laid in and finds none | C1-4 |
| `rd-proof-rolling` | nothing new in the plays; the proof page names what they do not show (11.2) | The page's "What no real play shows" lists a story at the merge taken at the bound or under red | C1-1 |

## 3. The order

### 3.1 The levels

A unit's level is one more than the highest level among the units it is cut After. A unit is cut
the moment those units are sealed, whatever its level: the build rolls as the product will. The
levels below are computed from the graph of 3.2, which now holds every edge that 3.3's file order
gives: the first draft left three of them out (`rd-increments` After `rd-sched`, `rd-team` After
`rd-stalled`, `rd-hub` After `rd-team-measure`) and one file (`handcommits.py`, which `rd-locks`
changes before `rd-increments`), so its levels and its chain were too short. Revision 2 adds the
six file edges the confirmation and a scan of every unit's path list found still missing
(`rd-driver` After `rd-locks`, `rd-tree` After `rd-driver` and After `rd-admit`, `rd-team` After
`rd-tree`, `rd-wf-deliver` After `rd-wf-increment`, `rd-status` After `rd-driver`) and one edge of
substance (`rd-route` After `rd-tree`). One level moves: `rd-driver` is at level 2. The chain of
twelve does not change.

| Level | Units |
|---|---|
| 0 | `rd-book`, `rd-spec`, `rd-probes` |
| 1 | `rd-sched`, `rd-locks`, `rd-prelude` |
| 2 | `rd-increments`, `rd-driver` |
| 3 | `rd-frontier`, `rd-gate` |
| 4 | `rd-admit`, `rd-measure`, `rd-status`, `rd-modules` |
| 5 | `rd-batch`, `rd-wf-increment`, `rd-tree` |
| 6 | `rd-wf-deliver`, `rd-stalled`, `rd-carry-gate`, `rd-carry-frames`; the early rolling play (section 4) |
| 7 | `rd-team`, `rd-route`, `rd-carry-cross` |
| 8 | `rd-story-end`, `rd-team-measure`, `rd-drive`, `rd-harness` |
| 9 | `rd-hub`, `rd-proof-green`, `rd-proof-team`, `rd-proof-rolling` |
| 10 | `rd-retire`, `rd-proof-brown` |
| 11 | `rd-methods`, `rd-wf-plan`, `rd-docs`, `rd-migrate` |
| 12 | the real plays of the four proofs (section 4) |
| 13 | `rd-close` |

Thirty-nine units: nine small, seventeen medium, thirteen large.

### 3.2 The graph

Each line is "unit: cut After". An edge marked (file) is there for a shared file alone (3.3).

```
rd-book:           -
rd-spec:           -                          (the pages exist as drafts before 1.0 ships)
rd-probes:         -
rd-sched:          rd-book
rd-locks:          rd-book
rd-prelude:        rd-book
rd-driver:         rd-book, rd-locks (file: liveness.py)
rd-increments:     rd-sched (file: closure-record.schema.json), rd-locks (file: handcommits.py)
rd-frontier:       rd-sched, rd-locks, rd-increments
rd-gate:           rd-sched, rd-locks, rd-increments
rd-admit:          rd-frontier
rd-measure:        rd-gate
rd-status:         rd-frontier, rd-driver (file: session_briefing.py)
rd-modules:        rd-frontier, rd-gate
rd-batch:          rd-admit
rd-wf-increment:   rd-measure, rd-prelude
rd-tree:           rd-measure, rd-admit (file: worktrees.py), rd-driver (file: liveness.py)
rd-wf-deliver:     rd-batch, rd-wf-increment (file: roster.toml)
rd-stalled:        rd-batch, rd-modules
rd-carry-gate:     rd-tree
rd-carry-frames:   rd-batch, rd-measure
rd-team:           rd-batch, rd-measure, rd-modules, rd-stalled (file: frontier.py, surveys/deliver.py),
                   rd-tree (file: surveys/increment.py)
rd-route:          rd-wf-deliver, rd-wf-increment, rd-status, rd-driver, rd-tree
rd-carry-cross:    rd-wf-deliver, rd-wf-increment
rd-story-end:      rd-wf-deliver, rd-team
rd-team-measure:   rd-team, rd-tree, rd-wf-increment
rd-drive:          rd-route, rd-probes
rd-harness:        rd-route, rd-status
rd-hub:            rd-route, rd-tree, rd-team-measure (file: gate_increment.py)
rd-retire:         rd-route, rd-hub, rd-team, rd-team-measure, rd-story-end, rd-stalled, rd-modules,
                   rd-carry-gate, rd-carry-frames, rd-carry-cross
rd-proof-green:    rd-harness, rd-modules
rd-proof-brown:    rd-harness, rd-hub
rd-proof-team:     rd-harness, rd-drive, rd-story-end, rd-team-measure
rd-proof-rolling:  rd-harness, rd-drive, rd-tree, rd-story-end, rd-modules, rd-stalled
rd-methods:        rd-retire
rd-wf-plan:        rd-retire
rd-docs:           rd-retire, rd-drive, rd-status
rd-migrate:        rd-retire
early play:        the first slice (section 7)
plays:             every unit above
rd-close:          the plays
```

### 3.3 Files that more than one unit changes, in landing order

The second and later are cut After the one before for that file, even where the graph gives no
other reason. The number in brackets is the count of rows of 1.0's break tables anchored on the
file (counted from each row's `file` key), each of which is brought level by the unit that moves
its text.

| File | Units, in order |
|---|---|
| `V/gates/schedule.py` [5] | `rd-sched`, `rd-retire` |
| `V/gates/gate_plan.py` | `rd-sched`, `rd-modules`, `rd-stalled`, `rd-retire` |
| `V/state/preconditions.py` [4] | `rd-sched`, `rd-admit`, `rd-measure`, `rd-batch`, `rd-retire` |
| `V/state/locks.py` [2] | `rd-locks`, `rd-tree` |
| `V/hooks/liveness.py` | `rd-locks`, `rd-driver`, `rd-tree` |
| `V/state/runs.py` | `rd-locks` alone |
| `V/state/checkpoint.py` | `rd-measure`, `rd-batch`, `rd-story-end` |
| `V/state/sync.py` | `rd-team`, `rd-team-measure`, `rd-migrate` |
| `V/state/surveys/row_team_delivery.py` | `rd-team` alone |
| `V/flags/tree_checks.py`, `V/flags/lifecycle.py`, `V/state/surveys/row_hand_commits.py` | `rd-gate`, `rd-retire` |
| `V/state/surveys/steps.py`, `__init__.py` | `rd-locks`, `rd-batch` |
| `V/state/surveys/story.py` | `rd-locks`, `rd-admit` |
| `V/state/surveys/units.py` [10] | `rd-admit`, `rd-batch`, `rd-retire` |
| `V/state/surveys/row_units.py` | `rd-measure`, `rd-batch`, `rd-story-end`, `rd-retire` |
| `V/state/admission.py` [8] | `rd-admit`, `rd-retire` |
| `V/state/worktrees.py` | `rd-admit`, `rd-tree` |
| `V/state/handcommits.py` [73] | `rd-locks` (lines 418, 629), `rd-increments`, `rd-measure` |
| `V/state/increments.py` | `rd-increments`, `rd-tree` (the host test of `unrecorded`), `rd-team-measure` |
| `V/state/frontier.py` | `rd-frontier`, `rd-modules`, `rd-stalled`, `rd-team` |
| `V/gates/gate_increment.py` [29, moved from `gate_wave.py`] | `rd-gate`, `rd-tree`, `rd-team-measure`, `rd-hub` |
| `V/gates/gate_wave.py` | `rd-gate` (thinned), `rd-retire` (removed) |
| `V/gates/fixstories.py` | `rd-gate`, `rd-modules` |
| `V/delivery/newfix.py`, `cmd_story_new_fix.py` | `rd-gate`, `rd-retire` |
| `V/state/verdicts.py`, `convergence.py`, `gate_evidence.py` | `rd-gate`, `rd-retire` |
| `V/state/surveys/increment.py` | `rd-measure`, `rd-tree`, `rd-team`, `rd-team-measure`, `rd-hub` |
| `V/state/surveys/deliver.py` | `rd-batch`, `rd-stalled`, `rd-team`, `rd-hub` |
| `V/state/status_report.py` [32] | `rd-status`, `rd-route` (the `driver` object, `--wait`) |
| `P/schemas/status.schema.json` | `rd-status`, `rd-route` |
| `P/schemas/frontier.schema.json` | `rd-frontier` alone (one name in every document) |
| `P/schemas/story-checkpoint-result.schema.json` | `rd-story-end` alone |
| `P/schemas/lock.schema.json`, `run-record.schema.json` | `rd-locks` alone |
| `V/state/route.py` [41] | `rd-route` alone |
| `V/state/claims.py` [50] | `rd-team`, `rd-retire` |
| `V/state/hub.py` | `rd-hub`, `rd-retire` |
| `V/policy/artifacts.toml` | `rd-modules`, `rd-methods` |
| `P/methods/decompose.md`, `story.md`, `review-stories.md`, `P/agents/story-writer.md` | `rd-modules`, `rd-methods` |
| `P/agents/adversary.md` | `rd-wf-increment`, `rd-methods` |
| `WF/deliver.js` and its tests | `rd-wf-deliver`, `rd-story-end` |
| `WF/increment.js` and its tests | `rd-wf-increment`, `rd-team-measure` |
| `WF/wave.js` [62] | `rd-retire` alone |
| `N/workflow-lib/prelude.js` [18] | `rd-prelude` alone |
| `TL/roster.toml` | `rd-wf-increment`, `rd-wf-deliver`, `rd-retire` |
| `P/schemas/closure-record.schema.json` | `rd-sched`, `rd-increments` (`unrecorded` among its fields) |
| `P/schemas/verdict.schema.json` | `rd-gate` alone |
| `V/rules/session_briefing.py` | `rd-driver`, `rd-status` |
| `E/proofs/run.py`, `projects.py` | `rd-harness`, `rd-proof-rolling` |
| `U/v10_book/*.json` | `rd-book`, `rd-retire` |
| `P/schemas/survey.schema.json` | `rd-measure`, `rd-batch` |
| `E/proofs/driver.py`, `script.py`, `E/probe.py` | `rd-harness` alone; the judges are one unit each |

Two pairs share files with no dependency between them, and for them the order above is for the
file alone, each pair cut one after the other: `rd-admit` and `rd-measure` (`preconditions.py`),
and `rd-measure` and `rd-batch` (`preconditions.py`, `row_units.py`, `checkpoint.py`,
`survey.schema.json`; `rd-measure` first in each). For every other pair of neighbours in a row
of this table the earlier unit is the later one's "cut After" in 3.2, directly or through
another unit. Revision 1 said so before it was true: five pairs had no path (`liveness.py`:
`rd-locks` then `rd-driver`, and `rd-driver` then `rd-tree`; `worktrees.py`: `rd-admit` then
`rd-tree`; `surveys/increment.py`: `rd-tree` then `rd-team`; `roster.toml`: `rd-wf-increment`
then `rd-wf-deliver`), and one file two units change was not in the table
(`session_briefing.py`). Each now has its edge in 3.2, marked (file). The sentence was checked
for this revision by a script over the graph and this table: no other pair lacks a path.

### 3.4 The longest chain and the widest front

**The longest chain is twelve units**, and then the plays: `rd-book`, `rd-sched`, `rd-increments`,
`rd-frontier`, `rd-admit`, `rd-batch`, `rd-stalled`, `rd-team`, `rd-team-measure`, `rd-hub`,
`rd-retire`, `rd-migrate` (or `rd-methods`). The first draft counted ten; the two more come from
the edges 3.2 had left out. The chain to the first slice (section 7) is seven: `rd-book`,
`rd-sched`, `rd-increments`, `rd-frontier`, `rd-admit`, `rd-batch`, `rd-wf-deliver`. The chains to
the judges are shorter: `rd-proof-rolling`, `rd-proof-green` and `rd-proof-team` stand at level 9,
beside `rd-hub`, and only `rd-proof-brown` waits for the hub.

Six of the twelve are large (`rd-frontier`, `rd-admit`, `rd-batch`, `rd-team`, `rd-hub`,
`rd-retire`). `rd-book` is small and sealed in hours. Where the chain could be cut: the two file
edges into `rd-increments` are for one schema file and two lines of `handcommits.py`; cutting
`rd-increments` from a base that already holds those two hunks (made by `rd-sched` and `rd-locks`
first, sealed alone) would take a level out. The plan does not count on it.

**The widest level holds four units** (levels 4, 6, 8, 9 and 11); six units run at the start,
counting `rd-book`, `rd-spec` and `rd-probes`, and `rd-driver` follows `rd-locks` for one file. With the fix rounds of the level before still running, about
ten units are in flight at once from level 3 to level 9. 1.0's close-out ran about thirty rounds
side by side (section 8), so the front is never the limit: the chain is.

**What can be built side by side from the first day**: `rd-sched`, `rd-locks`, `rd-prelude`,
`rd-spec`, `rd-probes`; `rd-driver` as soon as `rd-locks` is sealed. After level 3 the build has two arms that meet only at
`rd-route` and `rd-retire`: the admission arm (`rd-admit`, `rd-batch`, `rd-wf-deliver`,
`rd-story-end`) and the measure arm (`rd-measure`, `rd-wf-increment`, `rd-tree`,
`rd-team-measure`). The status, the modules, the carries and the proof harness hang off the side.

## 4. The proof units

Five units and then the plays. The harness is one unit because every judge needs it; each judge is
a unit of its own, as in 1.0.

### `rd-harness` — the driver's arms, the grammar, the fixtures (large; level 8)

**Builds.** What 11.4 asks of the proofs' harness, and the three driver arms the rolling proof's
script needs. The driver plays one session at a time today (`E/proofs/driver.py::_play`, as the
proofs map reads it); the arms are:

- **beside**: a second session started while the first is still running, on a trigger read from
  the event log;
- **kill**: a session ended by the driver on a trigger (a new trigger, the first `pr.merged` line,
  beside those `E/kills.py` has), with the record a kill leaves, and the next session started by
  the same command;
- **wait**: a snapshot whose `next` is `wait` is followed by another snapshot later, within the
  script's caps, and is not `needs_person`.

And: the condition `increments=passed` beside `waves=passed`; `wait` among the kinds a script may
name; the no-progress fingerprint with `cycle.increments` and `cycle.frontier`; a session's run
records judged as "every record is the shipped script byte for byte and completed, and there is at
least one"; the origin judge with one row a record; `make_ready` writing `schedule`, and a legacy
plan from an overlay that keeps `[plan.waves]`; a recipe that starts from a ready plan.

```
rd-harness  hunk  E/proofs/script.py          # parse_condition, condition_holds, NEXT_KINDS, the acts
rd-harness  hunk  E/proofs/driver.py          # _fingerprint, _play
rd-harness  hunk  E/proofs/record.py, run.py, projects.py
rd-harness  hunk  E/probe.py                  # check_named_workflow_ran
rd-harness  hunk  E/origin_driver.py          # after
rd-harness  hunk  E/kills.py                  # the trigger
rd-harness  hunk  E/fixtures/load.py          # make_ready
rd-harness  hunk  U/proof_drivers_world.py, U/test_proof_drivers_*.py, U/proof_drivers_breaks.json
```

**After.** `rd-route`, `rd-status`.

**Red first** (stand-in sessions on `U/proof_drivers_world.py`; no real session). A script with
`increments=passed` loads; on the base it is refused as an unknown condition. A snapshot with `next`
`wait`: another snapshot; on the base `needs_person`. Two `drive` acts whose snapshots differ in
`cycle.frontier` alone: no `no_progress`. `beside`: the two sessions' turns overlap in time. `kill`:
fired on the first landing and not before; the record written with every key; the next session
started. A session with three run records passes when each is the shipped script and completed and
fails when one is not; on the base any count but one fails. `make_ready` with and without
`[plan.waves]`.

**Break rows.** `wait` read as a person's stop. The fingerprint without the frontier. "One of the
records is the shipped script". The kill before any landing. The second session started after the
first ended. `make_ready` writing `waves` for a new plan.

**Bound.** Same as 1.0: the five scripts load and their digests do not move; `waves=passed` keeps
its meaning; a proof of one session and one run record is judged as before. Moves, named: the rule
of `named_workflow_ran`; two keys of the fingerprint. `U/proof_drivers_breaks.json` holds 110 rows,
41 of them anchored on `driver.py` and 19 on `script.py`.

### `rd-proof-green` — the greenfield judge (medium; level 9)

**Builds.** 11.1's greenfield rows in `E/proofs/green_checks.py`: `scaffold_alone` becomes
`chores_first`; `driver_resumed` expects `deliver` or `increment` after a taken merge;
`prompts_wave` becomes `prompts_build`, one figure over the one session that launched the build's
runs and over every run it launched; `escape_rate` reads the perimeters `story`, `increment`,
`release`; `agent_starts` is given per increment and per batch run; the two texts.

```
rd-proof-green  hunk  E/proofs/green_checks.py
rd-proof-green  hunk  U/test_proof_green_checks.py, U/proof_green_breaks.json
```

**After.** `rd-harness`, `rd-modules`.

**Red first.** On run folders the tests build: a rolling build in which every chore was delivered
before any other story's first step passes `chores_first`, and the same with one story stepped
early fails it; two sessions that launched `deliver` is not measurable and fails; a build with no
review record at the `increment` perimeter is not measurable and fails. On the base `scaffold_alone`
cannot read a plan closure without `waves`.

**Break rows.** The eleven rows of the table that name a wave (B7, B11, B14, B22, B50, B56, B64,
B81, B102, B111, B119, by the proofs map) each get a successor; and: the chore's merge not asked;
"at least one batch was clean" in place of one figure; the perimeter `wave`.

**Bound.** Same as 1.0: `sessions`, `three_decisions`, `route_done`, `record`, `caps`,
`config_by_code`, `feature_delta`, `feature_effect`, their tests unedited; `green.toml` is not
edited and `SCRIPT_SHA256` does not move.

### `rd-proof-brown` — the brownfield judge (medium; level 10)

**Builds.** 11.1's brownfield rows in `E/proofs/brown_checks.py`: `new_lint_fails` reads closures of
workflow `increment`; `readiness_scheduled` reads the scheduled plan's members;
`hub_wave_closes_with_both` becomes "each cross member has a closed increment whose rounds hold its
cross story", read from `increments.listing` per member.

```
rd-proof-brown  hunk  E/proofs/brown_checks.py
rd-proof-brown  hunk  U/test_proof_brown_checks.py, U/proof_brown_breaks.json
```

**After.** `rd-harness`, `rd-hub`. **Red first, break rows.** As the unit above, for the three
checks; a failed round with no findings stays not measurable. **Bound.** Every other check and the
four scripts' digests as in 1.0.

### `rd-proof-team` — the team run, written again (large; level 9)

**Builds.** 11.1's team rows. The run through the platform becomes: two clones, each a session that
types `/vsdd-factory:drive` at the same time, over a plan with more stories than one batch takes.
Checks: `session_ended`, `tier_applied`, `named_workflow_ran` in its new form, `runs_overlapped`
(for two stories held by different clones, each claim was added before the other's was removed),
`no_refused_write` unchanged, and two new ones, `each_story_once` and `one_measurer`. Scenarios 33,
34 and 37 and the row T-WAVE are rewritten with T-ROLL, T-CUT and the increment gate.

```
rd-proof-team  hunk  E/team_run.py
rd-proof-team  own   T/team/fixtures/rolling-stories/**
rd-proof-team  hunk  T/team/scenarios.py, T/team/test_proof_team_*.py
rd-proof-team  hunk  U/proof_team_1_breaks.json
```

**After.** `rd-harness`, `rd-drive`, `rd-story-end`, `rd-team-measure`.

**Red first** (on recorded remotes and stand-in sessions). A history in which one story's claim was
added by two clones fails `each_story_once`. A round that names a run of a clone that did not hold
`cycle` then fails `one_measurer`. A lost race that printed a claim code fails `no_refused_write`;
the same race answered `elsewhere` passes. A claim never added or never removed is not measurable.

**Break rows.** Delivered "at least once". The measurer read from the round alone. A claim code
allowed in a tool result. Overlap shown for the sessions and not for the claims.

**Bound.** `no_refused_write` is 1.0's check, unedited, and passes on a correct rolling run: that
is the proof that a lost race is an answer (6.2).

### `rd-proof-rolling` — the new proof (large; level 9)

**Builds.** The fourth proof (11.2): a script, a judge, break rows and a digest tie in the form of
the others.

```
rd-proof-rolling  own   E/proofs/scripts/rolling.toml
rd-proof-rolling  own   E/proofs/roll_checks.py
rd-proof-rolling  own   E/fixtures/rolling/**
rd-proof-rolling  own   U/test_proof_roll_checks.py, U/proof_roll_breaks.json
rd-proof-rolling  own   X/test_rd_harness__rd_proof_rolling.py    # the digest tie
rd-proof-rolling  hunk  E/proofs/run.py, projects.py              # the proof's name, the recipe
```

**The script.** `proof = "rolling"`; a recipe that starts from the fixture, whose plan is ready and
scheduled. The fixture and the script are fixed to each other (design 11.2), because the first
draft's script could not show three of its own checks: with the chores first the first batch is the
scaffold alone, so a second session "when the first batch's survey is recorded" had nothing to race
for and a kill "after the first landing" had nothing in flight; a batch of sixteen took every ready
story before any measure was red; and a pair that edits one table conflicts in the text.

The fixture: the scaffold chore; the chain `A1 <- A2 <- A3`; `F1` to `F5` with no dependency, `F1`
and `F2` naming one module; the pair `B1`, `B2`, each adding one file to a directory a suite test
counts (no common file; the test passes with one more file and fails with two more); `H1`, which
writes a protected path, so its delivery waits for a person's merge; `D1`, which depends on `B1` and
`H1`; `E1`, which depends on nothing, with `blocked.E1` planted open; priorities `P1` for `A1`,
`B1`, `B2`, `H1`, `D1`, `P2` for `F1` to `F5` and for `E1`; `E1` last in the order, by the
highest story id of the plan, after `F5`'s (11.2, revision 3: the first form gave `E1` `P3`,
which 1.0's story frontmatter refuses and `planlib.priority` would read as class 0, first in the
order); `limits.batch_agents = 4`,
`limits.stories_in_flight = 8`, `limits.measure_after = 2`, `limits.stories_per_wave_run = 2`,
`state.lock_stale_minutes` at its lowest allowed value. The answers approve `release`; `merge.H1`
and `blocked.E1` are answered by a trigger, not at once.

One phase, with these rows, each on a trigger the driver reads from `vsdd status --json`:

| Row | Trigger | Act |
|---|---|---|
| `drive` | the start | a session types `/vsdd-factory:drive` |
| `beside` | the drive session's first `deliver` survey answer that names more than one unit is recorded | a second session in the same clone types `/vsdd-factory:story <the first unit of that answer>`, then `/vsdd-factory:deliver` |
| `kill` | the first `pr.merged` of a story that is no chore, while another story of the same run has a recorded `tests` step and no merge | the drive session is killed; a session types `/vsdd-factory:drive` again |
| `at-red` | `cycle.increments` shows an increment `red` | the scripted person takes `merge.H1` and approves `blocked.E1`; once `H1`'s merge is recorded the script keeps one `vsdd frontier --json` answer |
| `stop-one` (only if probe 9 of `rd-probes` says a script can) | two batches are live | one batch's workflow run is stopped by the platform's own stop; when the status marks it `suspect` the script types `vsdd lock release --run <id>` |

The goal is `increments=passed` and `next=done`.

The plan is a fixture and not a brief because the plan's shape is what the proof measures: a plan a
story-writer makes would not hold the chain and the pair every time. So this proof shows nothing
about planning under 1.1; the greenfield proof does.

**The judge.** The ten checks of 11.2 (the eight of the first draft, restated, and
`scenario_after_its_stories` and `dead_batch_released`), each counted, each answering not
measurable (and failing) when it cannot read what it needs, with `record`, `driver_ok`,
`hooks_healthy`, `caps` and the origin as the other proofs have them. `dead_batch_released` is
reported "not shown by a real play" where the row `stop-one` cannot be played.

| Check | A break row |
|---|---|
| `chain_not_waves` | the view's wave count compared with itself; "a later wave's story stepped first" not asked |
| `started_at_the_merge` | a link counted at whose merge nothing else was in flight; the dependent's step compared with the run's end and not with the stories in flight |
| `two_batches` | two runs counted when one had ended before the other began; the second launch made while the first was pending |
| `race_one_holder` | the refused survey's answer not read; a step of the raced story under the second session allowed |
| `kill_and_resume` | the takeover's event not asked; "delivered" counted twice as once; a kill with nothing in flight accepted |
| `red_and_fix` | `D1`'s hold taken from the absence of an admission and not from the kept frontier answer; `E1`'s base not compared with the covered head; a base on the red head allowed; the fix story's `source` not compared |
| `module_serial` | overlap judged by batch and not by lock events; no `held_module` answer asked |
| `scenario_after_its_stories` | a scenario's first evaluation accepted with one of two citers landed |
| `every_landing_measured` | coverage read from the spans and not from the rounds' `stories`; a landing after the last close passed |
| `dead_batch_released` | a story of the stopped run taken before the release |

**After.** `rd-harness`, `rd-drive`, `rd-tree`, `rd-story-end`, `rd-modules`, `rd-stalled`.

**Red first.** The judge's tests on run folders they build, one passing and one failing for each
check. A rehearsal on stand-in sessions before any real play, as 1.0 rehearsed its proof driver.

**What is hard here, said now.** The planted pair is built by real agents. The fixture has to make
"green alone, red together" certain whatever the agents write: the test that fails with both is the
fixture's own, counts files in a directory, and passes at the base and with either story alone.
Two acts rest on timing with a wide margin: `at-red` needs the red to last longer than the lead
takes to launch one batch (it lasts at least one fix story), and `kill` needs a landing while
another story of the batch is past its tests (four run side by side). A play in which either
moment does not come ends not measurable and is played again; the rehearsal counts how often.

### The plays (an early play at level 6; the rest at level 12)

Each real leg is the lead's own run; no unit and no test starts a session.

**An early play, on the first slice.** The long pole must not start last. When the first slice
stands (section 7), one real rolling leg is played on it by hand: the rolling fixture, a person
typing `/vsdd-factory:deliver` and `/vsdd-factory:increment` (there is no route and no skill yet).
It is a scheduled play, not a rehearsal: it gives the first measured hours of a rolling leg, the
first figure for the planted pair, and the five checks section 7 names, read by hand. The estimate
of section 8 is re-based on it.

| Proof | Script | Real legs | Why it is played again |
|---|---|---|---|
| Rolling | `rolling.toml` | 1 (and the early play) | It is new. Played first: it reads the new records most closely and is the cheapest to diagnose. |
| Greenfield | `green.toml`, as it stands | 1 | The build phase now goes through `deliver` and `increment`, and five checks of its judge changed. It is the only proof in which a real story-writer plans under 1.1: names modules, passes `P-MODULES`, and gets chores first from the frontier. |
| Brownfield | the four scripts, as they stand | 4 | The lint finding is now met at an increment's round; the readiness chores are read from the scheduled plan; the hub run closes one increment a member. |
| Team | the run written again | 1 | Two clones drive at once; the claim, the `cycle` claim, the round's push and T-CUT are the new team rules. |
| The story tier | as it stands | 6 | The standalone story is a rolling frame in 1.1; a release waits on these legs (`S/packaging/cutover-steps.md`). |
| The smoke tier, and the release's ten `origin` jobs | as they stand | as 1.0's release | A release of 1.1 waits on them as a release of 1.0 does. |

**The hours, and what they rest on.** When this plan was first written, 1.0's first five real legs
had run for about two hours; each had ended at a blocker or at a person's step, and none had passed
(the record's commits of 2026-12-07, 20:49 to 22:50). So there is no measured figure for a leg that
passes, and this plan does not invent one. What is fixed here is the form the figure takes, to be
filled from 1.0's legs once they pass and from the early play: for each leg, the hours of one
attempt and the attempts it took. The plays' row of section 8 is a range with that assumption
named, and it is the row to distrust.

Not shown by any play, and said so on the proof pages: a legacy cycle driven by real sessions, the
re-plan that makes it roll, and a wave run live at the upgrade (the migration test stands below
the proofs); a hotfix opened during a rolling build (`rd-route`'s worlds); eight batches in one
session (a probe); and, where `stop-one` cannot be played, a batch that dies inside a live session.

## 5. The migration unit

### `rd-migrate` — a project of 1.0, upgraded (medium; level 11)

**Builds.** 9.1 to 9.3 and 11.5 as tests on a project that 1.0 made, and the one team rule of the
upgrade. The project is recorded once, at the base, by 1.0's own fixtures and commands, and stored
as tracked data with the command that made it: a cycle in its middle, with a plan closure that
holds `waves`, one closed wave closure, one wave closure left open with two rounds recorded, a
waiver and an open `finding.W-NN`, one story in flight, a run record with no `launch`, a lock entry
with no `mode`, a second variant with a `wave` run live, a `local/driver.json`, and evidence and
step records named `wave`.

```
rd-migrate  own   U/fixtures/v10_cycle/**
rd-migrate  hunk  V/state/sync.py             # the floor a clone raises when it first rolls (to be read)
```

**After.** `rd-retire`.

**Red first** (`U/test_rd_migrate_worlds.py`, through the launcher).
- W1. No record is rewritten: after `vsdd status`, `vsdd frontier`, a batch and a measure, every
  file 1.0 wrote is byte for byte as recorded, but the closures of the stories 1.1 went on building.
- W2. The cycle is built in its wave order: no story of the second wave is admitted while a story
  of the first is undelivered, not descoped and not waiting on a person; a story of the first wave
  that waits on a person holds only what declares a dependency on it.
- W3. The open wave closure is not written again; the first increment's base is the closed wave's
  last passed round, its span covers what the open wave delivered, and it stores `continues`: the
  cap counts the wave's recorded rounds, a waiver and a `direct` given under `W-NN` apply, and an
  open `finding.W-NN` is the increment's open decision (state `held`), answered under its own id.
- W4. The closed wave reads as a closed increment: the covered head, the hand-commit start, the
  view's `passed`.
- W5. The re-plan (9.2), driven through the plan workflow's own commands (the plan survey,
  `vsdd plan schedule`, the plan checkpoint) on the fixture, with a delivered story, a begun story
  and stories not yet admitted: the plan survey is refused while a rolling run is live; no
  delivered story's file changes; `P-MODULES:none` names undelivered members only; after the run
  the closure holds `schedule` with every member, the stored `waves` are read no more, and a story
  of a later wave whose dependencies are delivered is ready.
- W6. Each retired command, typed on this project, names the new one.
- W7. The run record and the lock entry read as an empty launch and an exclusive entry.
- W8. On a team, a clone still on 1.0 is refused by the sync once a clone on 1.1 has raised the
  floor.
- W9. The legacy line of 10.2 is printed by `vsdd status` and by `vsdd frontier`.
- W10. A wave run live at the upgrade (a lock entry and a run record of workflow `wave`): every
  rolling survey answers `no_legacy_run`, exit 1, with the line; `vsdd gate wave` answers exit 2;
  `vsdd checkpoint wave --run <id>` settles the run's stories, flushes and releases; the surveys
  then pass.
- W11. A `local/driver.json` 1.0 wrote is read as the flag of the session it names.

**Break rows.** The plan closure rewritten at the first status. The wave order dropped for a legacy
plan. The open wave's rounds not counted, or its decision asked again. `waves` read after the plan
run. A delivered story's file edited by the re-plan. A rolling survey beside a live wave run. The
floor left.

**Bound.** This unit is the bound on the upgrade. Its report compares bytes.

**Read first.** `V/state/sync.py::_fetched_floor_refused` and where the floor is written.

## 6. The documentation units

"Fully document it and spec in full" has three homes: the specification, what the agents read, and
what a person reads.

### `rd-spec` — the specification, laid in (medium; level 0)

The specification is written before 1.0 ships, as a delta in this folder (`SPEC-DELTA.md`, with
its questions in `SPEC-QUESTIONS.md`), and touches no page of `S/` until then. By its own account
(SQ-4) it replaces a sentence that becomes false where the sentence stands, and adds no closing
section. That decides who lays in what:

- **`rd-spec`, on the first day of 1.1**, lays in what no landed test reads and no landed code
  contradicts: the decision entry after D42 (D43 by SQ-1), with the rulings on OD-1 to OD-13; the
  topic that carries the capability end to end; the new pages (the frontier, the increments, the
  workflows `deliver` and `increment` and their script skeletons, the commands `frontier`, `gate
  increment` and `story checkpoint`, the proof page); the new check table
  (`tables/rolling-checks.toml`, twenty-seven rows by SQ-23, R-READY to R-UPGRADE, R-MERGE among
  them); and the file under `S/registry.d/`. So every unit plan can cite a page from the first
  cut.
- **The read-back, before anything is laid in.** The delta was revised three times, and its first
  two revisions left sentences in an older form in pages they had not rewritten. Its part 0 names
  the phrases that find such a sentence. `rd-spec` runs that search over the delta and over the
  pages as laid in, and a hit is a finding that carries the sentence of the design: "landed
  since", "target head", "longest prefix", "two runs", "eleven states", "since the pass before",
  "Eleven points", "OD-1 to OD-11", "RD1 to RD8", "eight generated", "seventeen rows",
  "twenty-six", "nothing is cut", "next delivery adopts", "opened no run", `stories_per_run` given
  as `limits.batch_agents` for an exclusive frame, "scenarios due at the head", "`merged_sha`
  lies in the span", `held_module` called row 10, `stalled` called row 7, and `local/driver.json`
  outside the sentence that reads 1.0's file; and, since revision 3, "names no command" (the
  `wait` kind carries `vsdd status --json --wait 100`) and "cuts nothing" (the `increment` survey
  cuts before it stops for a merge without its record). The same list is run over this plan's
  cards when the unit plans are written. In this plan "cuts nothing" stands in three places
  where it says what it means: here; `rd-measure` W1 (a survey asked again cuts no second
  increment); and 9.5's row for SQ-8 (an unmet precondition).
- **Each product unit, with its code**, lays in the delta's replacement text for the pages its
  code makes false, as 1.0's units edited their spec files. That holds above all for the tables
  and pages a test reads through `tests.design.design_path` (`preconditions.toml`, `routes.toml`,
  `limits.toml`, `config-keys.toml`, `work-claim-scopes.toml`, `team-delivery-more-checks.toml`,
  `methods.toml`, `step-methods.toml`, `identifiers.toml`): a table changed ahead of its code is a
  red tie. A stale sentence in another unit's page is a finding that carries the replacement text.
- **`rd-retire`** removes the pages that leave (`commands/gate-wave.md`, `topics/wave-script.md`,
  by SQ-24) and lays in the rewritten `workflows/wave.md` and `topics/waves.md`.

The delta registers nine packages, RD1 to RD9, cut along the design's parts. Every unit closes a
package, because the registry asks a package of every built thing; the first draft left nine units
in none, while the delta's packages claimed four deliveries those units make. RD9 is new: the
switch from the wave path, its retirement, and the upgrade. The packages' order of work is not the
build's order, which is section 3.

| Package | Units | Deliveries that moved in revision 1 |
|---|---|---|
| RD1 (4.1) | `rd-sched`, `rd-modules`, `rd-stalled`, `rd-wf-plan` | `P-WAVES` read on the witness leaves for RD9: `rd-retire` builds it, with the removals |
| RD2 (4.2, 4.6) | `rd-locks`, `rd-frontier`, `rd-admit`, `rd-driver` | |
| RD3 (3, 4.5) | `rd-increments`, `rd-gate`, `rd-tree` | |
| RD4 (4.3, 4.4, 4.8) | `rd-measure`, `rd-batch`, `rd-story-end`, `rd-route` | the retired commands' answers leave for RD9 |
| RD5 (4.10) | `rd-prelude`, `rd-wf-increment`, `rd-wf-deliver`, `rd-drive` | the `wave` stub leaves for RD9 |
| RD6 (4.11, 4.15) | `rd-status`, `rd-methods`, `rd-docs`, `rd-spec` | |
| RD7 (6) | `rd-team`, `rd-team-measure`, `rd-hub` | |
| RD8 (11) | `rd-harness`, the four judge units, `rd-probes`, the plays, `rd-close` | the migration test leaves for RD9 |
| RD9 (9, 4.17) | `rd-book`, the three `rd-carry-*`, `rd-retire`, `rd-migrate` | gains: the book and the carried tests; `P-WAVES` read on the witness; the retired commands' answers and the kept `vsdd checkpoint wave`; the `wave` stub; the searches of 4.17; the migration test |

**Tests.** `R/rewrite/tools/spec_lint.py` and `sections.py coverage` pass; every lint that ties a
page to code stays green. **Bound.** No sentence of 1.0's pages that a landed test or the landed
code holds true is changed by this unit.

One thing is not settled and is not this plan's to settle: where the specification lives. 1.0's
cutover moves `N/` to the repository's root (step X3) and later deletes `R/rewrite/` after copying
the design's directories under `tests/design/` (step X8, `S/packaging/cutover-steps.md`). If 1.1 is
built between the two steps the pages are laid into `S/`; after X8 they have no home this plan can
name (section 9, D-8).

### `rd-docs` — what a person reads (small; level 11)

```
rd-docs  hunk  N/docs/concepts.md, architecture.md, running-the-pipeline.md, configuration.md,
               troubleshooting.md, N/README.md
rd-docs  own   N/docs/upgrading-from-1.0.md
rd-docs  hunk  TL/test_docs_user_pages.py     # the new page's headings
```

The pages of 4.15's last row: a story starts when what it depends on is delivered; waves are the
plan's view (the heading "Stories and waves" stays, a lint holds it); the checks run on the
integration head after each batch of landings; `/vsdd-factory:deliver` and `/vsdd-factory:increment`;
several batches under `/vsdd-factory:drive`; the five limits and the one to raise
(`limits.parallel_gates`); a run that looks dead and `vsdd lock release --run`; a stalled story; a
stale schedule; and 9.3, what a person sees differently, as the page for upgrading. The reference
pages regenerate. **After.** `rd-retire`, `rd-drive`, `rd-status`. **Tests.** The user-page lint; a
lint that every command a user page names is a shipped command, skill or workflow; no page says
that waves are delivered one after another.

### `rd-methods` (section 2)

What the agents read is documentation that is acted on, so it is a product unit with the real
story run owed. The sentences on `modules` land earlier, with `rd-modules`.

### `rd-close` — the read-back (small; level 13)

No new text. A table, as the report: each of the nineteen rows of list 1.11 with the sentence then
and the sentence now; every hit of "wave" in the pages of list 1.12 classed as the view, a legacy
plan, a wave of the rewrite's own build, or a miss; the questions of Appendix A of the design, each
with the page that answers it; the pinned counts (eleven gate names, fourteen shipped workflows);
`spec_lint` and the coverage tool; the change log's entry; and, in the form of "What nothing here
measures", the list of what 1.1 did not show: the points marked "I infer" in the design that no
test or play reached.

## 7. A first slice

**Said as such: this is a milestone of the build, not a release.** It is the least that makes
stories roll, and it is weaker than 1.0 in one place (below), so it is never shipped by itself.

**The units**: `rd-book`, `rd-sched`, `rd-locks`, `rd-prelude`, `rd-increments`, `rd-frontier`,
`rd-gate`, `rd-admit`, `rd-measure`, `rd-batch`, `rd-wf-increment`, `rd-wf-deliver`. Twelve of the
thirty-nine, levels 0 to 6, a chain of seven (`rd-book`, `rd-sched`, `rd-increments`,
`rd-frontier`, `rd-admit`, `rd-batch`, `rd-wf-deliver`).

**What stands when it has landed.** On a plan 1.1 scheduled, in one clone with team use off and no
hub, a person types `/vsdd-factory:deliver` and a batch of ready stories starts; typed again, in
the same session or another, a second batch starts beside it; a story whose dependency lands
becomes ready at the merge and the next batch takes it, whatever wave the view gives it and however
slow the other stories of the first batch are; `vsdd frontier` says what is ready and why the rest
is not; `/vsdd-factory:increment` measures what landed, with the whole perimeter, and its findings
become fix stories.

**Why this is the largest part of the throughput.** The owner's two sentences are met: a story
starts the moment everything it depends on is delivered, and a slow story holds only what depends
on it. The critical path is the longest chain. What the slice does not yet do for speed:

- A measure runs alone. While `/vsdd-factory:increment` runs no batch is admitted, as nothing is
  admitted during a wave's gate in 1.0, and the measure starts only when the batches in flight
  have ended. How often the build pauses is the person's choice between four landings and the
  bound of twenty-four; in the owner's example 1.0 gates sixteen times and waits each time for the
  wave's slowest story. `rd-tree` removes the pause.
- A merge without its record is waited out (revision 3; the confirmation's C2-6). In the slice
  the `increment` frame is exclusive (D-9), so no batch can run beside the measuring run to
  adopt a merge that the survey or a round found without its record (a `queued` story the host
  merged later, or a kill between the merge and the record; in the slice it is found by the
  trailer test alone, the host test being `rd-tree`'s). Nothing shortens that wait. The survey answers `pending` until
  `limits.gate_minutes` have passed since the run began, or a round until the script's own
  count of the same limit, and the run then ends `partial` (design 3.1, 4.10); before revision 3
  the survey's wait had no bound, and the clerk would have asked until its agent's own limits
  ended it. The person then types `/vsdd-factory:deliver`, whose batch takes the story at the
  merge first and records it, and `/vsdd-factory:increment` again, which measures. `rd-tree`
  removes the wait: from it on that batch runs beside the measure.
- A person, not the route, types the commands, and nothing tells the person that a story has just
  become ready: they look (`vsdd frontier`) and type. `rd-route` and `rd-drive` make it one command
  and add the waiting status, which is what starts a dependent at its dependency's merge without a
  person watching.
- A blocked story is known when its batch ends, not when it blocks. `rd-story-end`.
- One clone. `rd-team`, `rd-team-measure`, `rd-hub`.

**Why it is the least change.** No file of the wave path is touched but `gate_wave.py`, which is
thinned; no route, no status, no skill, no method, no team rule, no hub reader, no judge changes;
the measure keeps 1.0's tree and 1.0's lock; and the bound of every unit in it is "the wave path
and every exclusive frame answer as in 1.0", held by the book.

**Where it is weaker than 1.0, and so not a release.** Two stories that write one module and have
no dependency between them can be in flight together: 1.0 kept them apart by the wave partition,
and the rule that replaces it is `rd-modules`, outside the slice. A dependent of a descoped story
is not admitted but is not yet put to a person (`rd-stalled`).

**What it lets the build measure early.** On the slice, by a scripted world and by one real play
typed by hand (the early play of section 4, a scheduled play at level 6), five of the rolling
proof's ten checks can be read before their judge exists:
`chain_not_waves`, `started_at_the_merge`, `two_batches`, `race_one_holder`,
`every_landing_measured`. That is the earliest point at which the gain the owner asked for is a
measured figure, and the point at which the estimate below should be looked at again.

## 8. An estimate

An estimate, no promise.

**The unit of time.** A working day here is a day of a build that runs as 1.0's close-out ran:
rounds side by side through the day and the night, each with an independent confirmation, the lead
there to cut, seal and land. The log's headings show landings at every hour. A build that runs in
attended hours alone takes about twice the days.

**What it rests on.** Figures of 1.0's own record, read from the plan folders, the launch folder's
commit dates and the log's headings, not from the state file, which I did not read:

- The widening was 111 unit plans in seven waves (my count of the plan files). Its first units
  were launched on 2026-11-25; a commit of 2026-12-02 records forty-four levels landed.
- Two large units, `gate-wave` and `survey-plan`, were "building" at 12:26 on 2026-11-27 and landed
  at 13:18 and 16:20 the next day: about a day each from cut to landed, with four hours of silence
  the log names in between.
- The close-out's product rounds: 249 first rounds and 69 further passes in the launch folder,
  their files committed between midday of 2026-12-05 and the evening of 2026-12-07: about a hundred
  first rounds a day. A round's own note says about thirty builds and rounds ran beside it.
- The proof units were the long ones: `proof-drivers` was cut at 00:17 on 2026-12-04, `proof-green`
  and `proof-brown` at 05:50; the greenfield judge's ninth round was launched at 09:46 on
  2026-12-06. Seven, nine and six launch files stand for the three.
- The whole check ran 8,320 tests on 2026-12-02 and took about an hour when wave 3 was planned.

From these: a small unit is sealed in a quarter to half a day, a medium one in half a day to a day,
a large one in a day to a day and a half. The front is never the limit (3.4); the chain is.

| Part | Working days | What it is |
|---|---|---|
| Before the first cut | 1.5 to 2.5 | the rulings (thirteen now); the nine probes; thirty-nine unit plans and their seam review; the specification laid in; the book |
| The first slice | 4.5 to 8 | its chain of seven: small, two medium, three large, medium |
| To the retirement | 4 to 6.5 | `rd-stalled`, `rd-team`, `rd-team-measure`, `rd-hub`, `rd-retire` on the chain (small, large, medium, large, large); the route, the tree, the carries and the judges beside it |
| Level 11 | 0.5 to 1 | the texts, the migration test, the user pages |
| The plays | 4 to 8, **not measured** | seven real legs of the four proofs, the six legs of the story tier, the smoke tier and the release's own jobs, and their replays; the early play runs beside the build and is not in this row |
| The close | 0.5 | the read-back |
| **Whole** | **15 to 26.5, the middle about 20** | |

The first slice stands about 6 to 10.5 working days after the rulings.

**What changed from the first figure (12 to 20), and why.** The chain is twelve units and not ten,
and the slice's chain seven and not six (3.4): by the size figures above that is one and a half to
two days on the chain, as the review of this plan computed. Revision 1 of the design adds work to
units that were already on the chain (`rd-locks`, `rd-frontier`, `rd-batch`, `rd-route`) and one
small unit beside it (`rd-driver`): about a day. And the plays' row is wider, because it now names
every leg a release waits on and admits that none of them has a measured duration: when this plan
was written, 1.0's first real legs had run about two hours, each had ended at a blocker or a
person's step, and none had passed. The row's low end assumes legs like the hours 1.0's driver
needs once its blockers are out; its high end assumes each proof is replayed once on a finding.
Both ends are to be replaced by figures: hours per attempt and attempts per leg, from 1.0's legs
once they pass and from the early play.

**What would shorten it.** The unit plans are documents. Written before 1.0 ships and corrected at
the cut, as wave 3's plans were, they take a day out of the front. Whether to spend planning
capacity on that while the close-out runs is the lead's call.

**What would lengthen it**, the likeliest first:

1. **The plays.** 1.0's judges took six to nine rounds each and its real legs were the long pole;
   none had passed when this was written. A leg that fails on a finding is a round and a replay,
   and a greenfield leg is hours. The planted pair of the rolling proof, and its two acts that rest
   on timing, are the likeliest causes of a replay. The early play is there so that this is known
   at level 6 and not at level 12.
2. **A probe that answers no** (11.6): if one session cannot hold several runs with children, or
   the main session cannot see a run end, `rd-drive` is designed again around several sessions, and
   `rd-proof-rolling`'s script with it. A week, not a day.
3. **A ruling other than the recommendation.** OD-1 (b) adds a unit and redesigns the plan gate's
   scenario check and every judge's reader. OD-3 (b) changes every file name here. OD-4 (b) or (c)
   takes away the legacy worlds the bound stands on (section 9). OD-5 (b) owes every proof twice.
4. **What the design did not read.** Each "to be read" of Appendix B is a place where a unit's plan
   may find the code other than the maps say: above all whether a member's unit carries its story
   review's deferred findings from the stored records alone (`rd-gate` W7), how `multi` lists its
   stories (`rd-hub`), and where a dead claim's removal can carry its paths (`rd-team`).
5. **The carries.** The count of tests that need a successor is not known until the planners list
   them; my count is an upper bound taken by search.
6. **A rename that misses a place** (R15): found by `rd-retire`'s lint at the earliest, by a wall
   that stopped applying at the latest.
7. **1.0 itself.** A fix to 1.0 after it ships that touches a file of 3.3 is carried into every
   open unit. The cutover's move of `N/` to the root is no risk but a fact (the head of this plan):
   it has happened before the first unit is cut, and `rd-spec` writes the paths for it once. The
   deletion of `R/rewrite/` (X8), if it falls inside the build, moves the specification's home
   (D-8).
8. **Capacity for the writers.** The estimate assumes the rounds of a level write side by side.
   Where the writers' capacity is held to a band, a level's units queue.
9. **Tests that fail only under load.** 1.0's close-out named five; a unit that meets one loses a
   pass.

## 9. What must be decided before the first unit is cut

### 9.1 The owner's decisions, each with the units it touches

The unit plans are written together before the first cut, so in practice all thirteen are wanted
then. The last column says how long each could wait if it had to.

| # | Decision | Recommendation (`OPEN-DECISIONS.md`) | Units it touches | Under another ruling | Latest |
|---|---|---|---|---|---|
| OD-1 | Does a plan still name waves? | (a) a view | `rd-sched`, `rd-status`, `rd-wf-plan`, `rd-harness`, `rd-proof-green`, `rd-methods`, `rd-docs` | (b): `view` goes, a new unit restates the plan gate's scenario check and the estimate, every judge and fixture changes its reader; (c): the names of OD-3 (b) | before the first cut |
| OD-2 | Does a red measure stop admissions? | (b) what depends on what is red, with the unmeasured bound in every state and a full stop while a fix story waits on a person | `rd-frontier` (`base_for`, the bound), `rd-locks` (the bound under the lock), `rd-increments` (`state`), `rd-admit`, `rd-tree`, `rd-proof-rolling` (`red_and_fix`) | (a): one row less in the frontier, one clause less in the proof; (d): one more row in `V/delivery/checks.py`, in `rd-batch` | before level 3 |
| OD-3 | The names | (a) `increment`, `deliver` | every unit: the names of files, commands, the gate, the perimeter, the method | (b): `rd-gate` renames nothing, `rd-retire` shrinks, `/vsdd-factory:wave` measures | before the first cut |
| OD-4 | A cycle 1.0 planned | (a) it keeps its wave order | `rd-sched` (`predecessors`), `rd-increments` (`listing`), `rd-frontier`, `rd-migrate`; and the build's strategy (1.1), whose bound is measured on legacy worlds | (b) or (c): 1.0's fixtures stop being worlds of 1.1; the book's worlds are re-made as scheduled plans and the three carries grow | before the first cut |
| OD-5 | Is wave-by-wave selectable? | (a) no | none added | (b): every test, wall and proof owed twice | before the first cut |
| OD-6 | A descoped dependency | (a) stalled, named, put to a person | `rd-frontier` (row 8, `stalled`), `rd-admit`, `rd-stalled` | (b): `rd-stalled` goes and a descope reads as met; (c): the descope cascades in `rd-batch`'s upkeep | before level 2 |
| OD-7 | Stories that write one module | (b) stories name their modules | `rd-modules`, `rd-team` (the tie-break), `rd-proof-rolling` (`module_serial`), `rd-proof-green` (a real plan passes `P-MODULES`), `rd-methods` | (a): `rd-modules` shrinks to the method texts and the review; (c): one gate row more in `rd-gate` | before level 3 |
| OD-8 | When a story's records are pushed | (a) at the story's own end | `rd-story-end` (part T), `rd-proof-team` | (b): part T is not built | before level 6 |
| OD-9 | A story that depends on unmeasured work, begun before it proves red | (a) 1.0's stuck rule | none in 1.1; the decision's packet names the increment (`rd-measure`) | (b): a design and a unit of its own; (c): `rd-frontier`'s base table loses its second row (such a story waits until covered), and `started_at_the_merge` can no longer pass | before level 3 |
| OD-10 | The release gate's sample | (a) every scenario due at its head, after one measurement | `rd-probes` (the measurement), `rd-gate` (`gate_release._rotation`) | (b): the page is corrected, no code | before level 2 |
| OD-11 | The defaults of the new limits; sixteen read as agents | (a) as designed | `rd-increments`, `rd-drive`, `rd-proof-rolling` | (b): two numbers | before level 1; looked at again after the probes and after the rolling play |
| OD-12 | "refresh Ready on the project" | (a) the tool's frontier alone | none | (b): a step of the `drive` skill and a page (`rd-drive`, `rd-docs`), a probe of the host's tool in a driving session, and a mapping of stories to cards that is not designed yet | before level 8 |
| OD-13 | Three things a person meets that were not asked | as designed | `rd-locks` (the bare release; the dead batch), `rd-frontier` (the `merging` row) | each row of the decision names its other way | before level 1 |

### 9.2 The confirmation

The relayed words are still to be said by the owner in the lead's session. That is the lead's to
ask and stands before everything here.

### 9.3 The probes, before the numbers are fixed

`rd-probes` (small; level 0) is the lead's own, as 1.0's probe rounds were: the nine questions of
11.6 on the real platform, and one measurement of 1.0's product in a scratch copy, which changes
nothing in 1.0: what `gate_release._rotation` draws on a project with hidden scenarios (OD-10).

| Probe | Unit that waits for it | If the answer is no |
|---|---|---|
| 1. Do a child's agents count against its parent's cap of sixteen? | `rd-increments` (the default of `batch_agents`) | the default stays 16 |
| 2. Can one session hold eight runs at once, each with children? | `rd-drive`, `rd-increments` (`batch_runs`) | `batch_runs` takes the number shown |
| 3. Do two launches at one instant get two run ids and both complete? | `rd-drive` | nothing changes: the route already answers `wait` while a launch is pending, so the skill launches one at a time |
| 4. Does the main session learn a launch's run id and see the run end? | `rd-drive` | the skill never releases a run; `suspect` and the person's line are the whole answer |
| 5. Is a step agent's tie to its launch readable on every call, and does the survey's marker carry it? | `rd-locks` (`own`, the launch rules) | `own` is refreshed by run-named calls and story worktrees alone; without it on the survey's marker a session holds one `deliver` run at a time under 1.0's same-session rule |
| 6. Do a workflow's agents, and its children's, carry the main session's id? | `rd-locks` (the session clause, `--run`) | entries go stale by `own` alone and the release line needs `--force` |
| 7. Can a main session sit in a 100-second Bash call while its runs are live, and launch when it returns? | `rd-route` (`--wait`), `rd-drive` | a shorter `--wait`; the loop's shape stays |
| 8. How long is it from a launch to its survey's begin? | `rd-route` (`state.launch_pending_seconds`) | the key takes the measured figure with a margin |
| 9. Can a script stop one workflow run while its session lives on? | `rd-proof-rolling` (the row `stop-one`) | the row is not played; `dead_batch_released` is carried by tests and named "not shown by a real play" |

### 9.4 Found while planning: to settle with the designer

These are not the owner's unless the designer finds a change of scope in one. Each is a place where
this plan had to rule or where the design says two things.

| # | Point | Where | This plan's ruling |
|---|---|---|---|
| D-1 | "`story.js` is byte for byte 1.0's", and "new stamps for every script (the prelude is stamped into all)" | the design, section 5 and 4.10 | The script's own part is byte for byte; the file's digest moves (`rd-prelude`). |
| D-2 | `increment.js` has "no `pending` stop" (4.10), and on a team the cut and each round answer `pending` (6.3) | the design's first draft | Settled by revision 1 of the design: `pending` is the answer for a merge without its record in every mode (3.1); the script asks again until `limits.gate_minutes` and only then ends `partial` (4.10). `rd-wf-increment` builds the wait, `rd-gate` and `rd-tree` the two tests, `rd-team-measure` the holder. Revision 3 gives the survey's `pending` for the same cause the same bound, kept by the tool because the clerk repeats a `pending` survey with no bound of its own (3.1): `rd-measure` builds it (W12), `rd-wf-increment` the script's end. |
| D-3 | In 1.0 the same command typed again in the same session ends the old story run and takes its place. The first draft of the design ended no rolling run that way. | `V/state/locks.py::run_begin`; `S/topics/resume.md` as the map quotes it | Settled by revision 1 (2.9): a standalone `story` or an `increment` survey from another launch of the same session with the same subject ends the first run and opens a new one, so the same command resumes as in 1.0. Only a `deliver` batch has no "same command"; a batch that dies inside a live session is `suspect` until released, which the design now names as a change a person meets (9.3, OD-13). |
| D-4 | The schema `wave-gate-data` is also the contracts gate's answer shape. The design renames it (4.12) and the specification has it renamed (SQ-24); neither names the contracts gate. | `V/gates/cmd_gate_contracts.py` (lines 38, 74), `gate_contracts.py` (line 62) | `rd-gate` adds `increment-gate-data` beside the old schema; `rd-retire` removes the old one and points the contracts gate at the new, as two hunks nobody had listed. |
| D-5 | `cycle.waves[W]` is derived (2.6); 1.0 reads `gating` from an open wave closure | `V/state/status_report.py::_waves` | `open` until every member is delivered; named as a move in `rd-status`. The proofs read `passed` alone. |
| D-6 | Is `P-MODULES` asked of a legacy plan? | 4.1 | No: it is asked of a plan that has a `schedule`. The plan run that makes a legacy cycle roll adds the names. |
| D-7 | Between the first landing and `rd-retire` a plan closure carries `waves` and `schedule`; the gate names are twelve and then eleven; the shipped workflows are fourteen for good, the `wave` stub among them | 1.1 of this plan | The build's own choice; every pinned count that moves is a named move of the unit that moves it. |
| D-8 | Where the specification of 1.1 lives once `R/rewrite/` is deleted | `S/packaging/cutover-steps.md`, step X8 | Not ruled here. Built before X8, the pages go into `S/`. |
| D-9 | In the first slice a measure runs alone | section 7 | `rd-measure` builds the frame exclusive; `rd-tree` makes it a rolling frame. One constant, flipped once. |
| D-10 | Import sites of the wave gate that 4.5 does not list | `V/flags/tree_checks.py` (lines 1089 to 1092), `V/flags/lifecycle.py` (lines 1429, 1744), `V/state/surveys/row_ingest_packet.py`, `row_maintain.py`, `V/gates/gate_sweep.py`, `env.py`, `gatelib.py`, `V/delivery/deliver.py` | Lines of `rd-gate`'s plan; held at the end by `rd-retire`'s lint. Revision 1 of the design lists the keyed places in its 4.17 (the two walls among them: the flags' forms and the hand-commit refusal) and makes the searches a part of the build. The import sites named here that 4.17 does not name are imports, not keys: they move with the module's rename and the lint finds a miss. |
| D-11 | The specification read `limits.stories_per_run` for `increment`, `verify`, `feature`, `maintain` and `multi` as `limits.batch_agents`, 16, where 1.0 hands those frames 24 (SQ-7) | `V/config.py::prelude_limits` (line 901) | Settled by revision 1 (design 4.14, delta 6.1): the exclusive frames keep `limits.stories_per_wave_run` (24), so their book rows stand; `deliver` and `increment` are sized by the units the survey answers. Revision 1 of this row said "the three documents now say the same", and they did not: the text the delta adds to `topics/prelude-run-stories.md` (its part 5.4) and the body of SQ-7 still gave `limits.batch_agents` for every other frame. Both are corrected in revision 2; a search of the three documents and of `SPEC-QUESTIONS.md` for `batch_agents` beside `stories_per_run` now finds that reading only where it is named as withdrawn. |

### 9.5 Where the specification's readings meet a unit

`SPEC-QUESTIONS.md` lists thirty places where the specification chose a reading. Most word a page.
These change what a unit builds or tests, and each is carried in the unit's card:

| # | The reading | Unit |
|---|---|---|
| SQ-2 | nine packages, RD1 to RD9 | `rd-spec` (the table of units by package, section 6) |
| SQ-4 | a false sentence is replaced where it stands | `rd-spec`, and every product unit's spec files |
| SQ-6 | `stories_in_flight` never refuses a fix story | `rd-measure` W9 |
| SQ-7 | `stories_per_run` for the other frames | settled: 24 for the exclusive frames (D-11) |
| SQ-8 | the cut stands after `begin`, and before the stop for a merge without its record | `rd-measure` (an unmet row cuts nothing: W2; the cut before the stop: W11) |
| SQ-9, SQ-10 | `pending` for a merge without its record, in every mode, at the survey (exit 0, after its cut) and at the gate, for at most `limits.gate_minutes` each; no row of `increment_due` | `rd-gate`, `rd-tree`, `rd-measure` (W11, W12), `rd-team-measure`; D-2 |
| SQ-12 | the plan row gains the stale-schedule clause | `rd-route` W11 |
| SQ-13 | a busy `sync.lock` at a story's own end | `rd-story-end` W6 |
| SQ-16 | increment numbers are per cycle across a hub's members | `rd-increments` (`cut`), `rd-hub` |
| SQ-23 | the checks of `rolling-checks`, `R-READY` to `R-UPGRADE` (twenty-seven after revision 2, which adds R-MERGE) | each row is tied to the unit that builds its rule when the unit plans are written: R-ASKER `rd-frontier`, `rd-increments` (the due rule), `rd-admit`; R-CHORE `rd-frontier`; R-MERGE `rd-frontier`, `rd-locks`, `rd-admit`, `rd-batch`, its end-to-end worlds `rd-tree` and `rd-route`; R-PROGRESS `rd-locks`, `rd-batch`; R-PENDING and R-DRIVER `rd-route`, `rd-driver`; R-RECORD `rd-gate`, `rd-tree`; R-LENS `rd-wf-increment`; R-SCEN `rd-gate`; R-UPGRADE `rd-retire`, `rd-migrate` |
| SQ-24 | the pages and the schema that leave | `rd-retire`; D-4 |
| SQ-28 | what `progress` is for a rolling run | settled by the design (2.8): the run record's `progressed`. `rd-locks` (the field), `rd-batch` and `rd-measure` (the checkpoint), `rd-story-end` (the story's own end), `rd-route` (the driver's count) |
| SQ-29 | everything left is held by other clones | `rd-route` W12 |
| SQ-30 | the survey enforces `limits.batch_runs` too | `rd-batch` W4 |

## Appendix A. Every place of section 4 of the design, and the unit that builds it

| The design | Units |
|---|---|
| 4.1 the schedule and the plan gate | `rd-sched`; `P-MODULES` `rd-modules`; `P-GRAPH:descoped` `rd-stalled`; `P-WAVES`, the removals `rd-retire`; the plan script's text `rd-wf-plan` |
| 4.2 the frontier and the admission | `rd-frontier`, `rd-increments`, `rd-admit`; `open_wave` goes in `rd-retire` |
| 4.3 the surveys and their preconditions | `rd-batch`, `rd-measure`; the story frame `rd-locks`, `rd-admit`; `Frame` `rd-locks`; `no_legacy_run` `rd-batch`, tested by `rd-migrate`; `row_team_delivery.py` `rd-team`; the removed rows `rd-retire` |
| 4.4 the route | `rd-route` (the rows, the pending launch, `wait`, the stop for no progress, the hotfix walk); at a hub `rd-hub` |
| 4.5 the gate and what stands around it | `rd-gate`; the tree `rd-tree`; the hub `rd-hub`; the fold `rd-retire` |
| 4.6 the run lock, the run record, liveness | `rd-locks` (`run_begin`, `lock_join`, `take_stories`, `_take_over`, `own`, `progressed`); the driver flag `rd-driver`; the increment tree's clause `rd-tree`; the readers, each in the unit that owns the reader |
| 4.7 the claim and the sync | `rd-team`; T-HANDOFF `rd-story-end`; T-CUT `rd-team-measure` |
| 4.8 the checkpoint and the story's own end | `rd-story-end`; the upkeep and a rolling run's `progress` `rd-batch`, `rd-measure`; the kept `vsdd checkpoint wave` `rd-retire` |
| 4.9 worktrees | `rd-tree`; the forward re-cut `rd-admit` |
| 4.10 the scripts, the prelude, the drive skill | `rd-prelude`, `rd-wf-deliver`, `rd-wf-increment`, `rd-drive`; the stub `rd-retire` |
| 4.11 the status, the briefing, the catalogue | `rd-status`; the `driver` object and `--wait` `rd-route` |
| 4.12 the commands | each with its unit; the retired ones `rd-retire` |
| 4.13 the records and schemas | each with the unit that writes the field |
| 4.14 the limits | `rd-increments` |
| 4.15 the methods, the agents, the skills, the user pages | `rd-modules`, `rd-wf-increment`, `rd-methods`, `rd-docs` |
| 4.16 the tests and pages that hold these places | the three `rd-carry-*`, `rd-retire`, `rd-spec`, `rd-close` |
| 4.17 every place keyed by the word, every reader of the lock table | the two walls and the other gate-name keys `rd-gate` (`flags/tree_checks.py::FORMS`, `flags/lifecycle.py`, `convergence.py::REACH`, `gate_evidence.py`, `row_hand_commits.py::_history`); the lock's readers `rd-locks`; `row_flags_fill` and `_contested` `rd-batch`; `row_hub.py`, `surveys/multi.py` `rd-hub`; the verdict schema's `perimeter` value `rd-gate`; the four searches (the Python, the shipped schemas, tables and policy files, the readers of `waves`, the calls of `lock_entries`), as a lint, `rd-retire` |
| 6 team use and the hub | `rd-team`, `rd-team-measure`, `rd-story-end`, `rd-hub` |
| 7 the other cycles | `rd-admit` (hotfix, fast routes), `rd-measure` (verify), `rd-route` (amendments), `rd-gate` (flags), `rd-stalled` |
| 8 failure and resume | the kill worlds of `rd-locks`, `rd-admit`, `rd-batch`, `rd-measure`, `rd-story-end`; the rolling proof's `kill_and_resume` |
| 9 migration | `rd-migrate`; the legacy readers in `rd-sched`, `rd-increments`, `rd-frontier` |
| 10.2 what is said | each line in the unit that owns its state |
| 11 the proofs | section 4 |

## Appendix B. Appendix B of the design, by unit

| To be read | Read by the planner of |
|---|---|
| `V/gates/gate_plan.py`, `planlib.py` | `rd-sched`, `rd-modules`, `rd-stalled` |
| the frames: `V/state/surveys/__init__.py`, `steps.py`, `story.py`, `feature.py`, `verify.py`, `maintain.py`, `multi.py`, `plan.py` | `rd-locks`, `rd-measure`, `rd-batch`; `multi` `rd-hub` |
| the status: `status_report.py`, `cmd_status.py`, `catalogue.py`, `status_checks.py` | `rd-status` |
| the hooks: `V/hooks/origin.py`, `main.py`, the rules that judge a path by its place | `rd-locks`, `rd-tree` |
| the gate: the unread parts of `gate_wave.py`, `treejob.py`, `gatelib.py`, `jobs.py`, `env.py`, the due rules, `story_unit.build` | `rd-gate`, `rd-tree` |
| the team rules: `sync.py`, `claims_sync.py`, `handoff.py`, `minting.py`, `delivery/pr.py`, `host.py`, the `row_team_*` rows | `rd-team`, `rd-team-measure`, `rd-story-end`, `rd-migrate` |
| the hub: `V/state/hub.py`, `hubgate.py`, `hubdue.py`, `row_hub.py` | `rd-hub` |
| the proofs: the three judges, the driver, `team_run.py`, the break tables | `rd-harness` and the four judge units |
| the walls: `V/policy/walls.toml`, `rules/write_scopes.py`, `rules/gate_guard.py`, the callers table | `rd-frontier` (the `read` group), `rd-gate`, `rd-tree`, `rd-retire` (the lint) |
