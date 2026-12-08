# Map: schedule-and-plan

How 1.0 cuts and stores waves, who reads a wave id, and what a rolling design (release 1.1) would
have to keep and to change in this area.

This is a reader's map. It changes nothing. Every change it names is a change of 1.1: 1.0 ships as
it stands.

- Tree read: the repository `vsdd-factory` (the checkout this design work reads) at head
  `d66579128a91296d104258877586a93b7e54200d`, branch `rewrite/v1`; `next/` and `rewrite/spec/`
  had no uncommitted change when read.
- Paths are relative to that repository's root. `P/` below stands for
  `next/plugins/vsdd-factory/`. `SPEC/` stands for `rewrite/spec/`.
- Line numbers are those of that head; they help to find the place and may shift.
- "I infer" marks what I concluded from reading and did not see stated or pinned by a test. I ran no
  code and no test.
- What I read whole, what I read in part and what I did not read is section 4.

The owner's words (both files of row 114, read whole) in one line: a story starts the moment every
story it depends on is delivered, whatever wave the plan gave it; batches of at most sixteen agents a
workflow run, several side by side; the lead lands, recomputes what is ready, admits, launches;
starting a story is an atomic claim; the integration check runs after each batch of landings and its
findings become fix stories; the stages, both gates, the review, the evidence, the delivery at the
reviewed head and every wall stay as in 1.0. Two questions are open and the owner's: whether a plan
still names waves (as a view), and whether a red integration measure stops the next admission.


## 1. What 1.0 does in this area

### 1.1 The layering: `layer`

`P/py/vsdd/gates/schedule.py`, `layer(rows, *, fixed, done, limit)`, lines 31-79. Pure: reads
nothing, writes nothing.

- Input `rows`: story id -> `{priority, depends_on, kind, method, done, placed}`. `layer` itself
  reads `method`, `priority`, `depends_on` and `done`; it does not read `kind` or `placed`.
- Step 1: every wave of `fixed` is copied as given, in sorted order of the wave id, and its stories
  count as placed (lines 49-51). `done` ids count as placed from the start (line 47).
- Step 2: `todo` is every row that is neither placed nor `done` (lines 52-55). A story that is done
  and sits in no fixed wave is put in no wave at all.
- Step 3, the stage chores (`_STAGE_CHORES = ("repo-setup", "toolchain")`, line 24; loop lines
  56-62): each unplaced story whose resolved implement method is `repo-setup` gets a wave of its
  own, in natural id order; then each `toolchain` story a wave of its own. Their `depends_on` is not
  asked. Nothing else shares their wave. A `ci` chore is not a stage chore: it layers with the
  ordinary stories.
- Step 4 (lines 63-78): while stories are left, `ready` is every story all of whose `depends_on`
  are placed (`_dependencies_met`, line 108); `ready` is sorted by the row's `priority`, then the
  natural id (line 70); the wave takes the first `max(limit, 1)` of them (line 72); they become
  placed. So a dependency is always in an earlier wave than its dependent, and a wave never holds
  more than `limit` stories.
- No story ready while stories are left raises `ValueError("the plan does not layer; no wave can
  take: <ids>")` (lines 65-69). The docstring's rule: never a silent drop.
- Wave names: `W-<NN>` with `f"W-{number:02d}"` (lines 59, 74), numbered on from the highest
  number in `fixed` (`_highest_number`, line 112). `_bump` (line 96) refuses a number over
  `_MAX_WAVES = 99` (line 22): "the plan layers into more than 99 waves; split it".
- The order key. `P/py/vsdd/gates/planlib.py`, `priority(meta)` (line 317): `P0` -> 0, `P1` -> 1,
  `P2` -> 2, anything else 0, then the natural id; `natural()` (line 309) is the catalogue's
  comparator, `S-2` before `S-10`. A test pins the numeric order
  (`next/tests/unit/test_gate_plan_schedule.py::test_layer_orders_numerically`).
- `depends_on` is read by `planlib.depend_ids(meta)` (line 300): a list, or a comma-separated
  string.

### 1.2 What `fixed` and `done` mean

`schedule.layer_now(root, cycle)`, lines 148-194, builds the inputs from the store:

- `fixed` has two sources.
  1. Each wave of the stored map whose layer "stands": `_wave_fixed` (lines 197-213). In a single
     project that is: a wave closure record exists (`closure_read(root, cycle, "wave", wave) is not
     None`), whatever its state. At a hub: any member's part of the wave (`W-NN.<repo>`) holds a
     closure (`state/hub.py::wave_parts`, line 292).
     When does a wave closure first exist? I infer from two writers: the wave checkpoint
     (`P/py/vsdd/state/surveys/steps.py::checkpoint_closure`, line 561, which writes the frame's
     closure on every checkpoint, closed or not) and the wave gate's round write
     (`gate_wave._round_write`). So "fixed" means "a wave run has checkpointed or gated this wave at
     least once": work on it has begun.
  2. Each story's place in `moved`, a map story -> wave in the plan closure, written by
     `move_stories` (1.7).
  A test pins source 1 (`test_t23_fixed_wave_is_copied_as_stored`: a priority change does not
  reorder a wave that has a closure).
- `rows` are the stories of the cycle (`planlib.stories_of`, line 358: frontmatter `cycle` equals
  the cycle, status not `dropped`), except a story whose closure carries an `admitted_by` other
  than `plan` (lines 173-175): a story another run admitted — a fix story, a fast-route story — is
  in no wave (D11).
- `done` is `done_ids(root, rows)` (lines 82-93): of the rows marked done and of every id a row
  names in `depends_on`, those for which `state/decisions.py::story_done` holds. `story_done`
  (decisions.py line 1304) is true when a `story` closure of ANY cycle holds a truthy
  `delivery.merged_sha`. So "done" is "merged", in this cycle or an earlier one; a story that is
  green and reviewed but not merged (`awaiting_merge`) is not done.
- `limit` is `limits.stories_per_wave_run`, else `planlib.DEFAULT_STORIES_PER_WAVE = 24`.

So the layout is stable where work has begun (fixed waves and moved places are copied) and is
computed afresh everywhere else, each time.

### 1.3 The limits

- `limits.stories_per_wave_run`: `P/py/vsdd/config.py` line 199, default 24, an integer of at
  least 1; `P/schemas/config.schema.json` line 69; `SPEC/tables/config-keys.toml` line 340;
  `SPEC/tables/limits.toml` lines 22-27 ("Stories per wave run", enforced by "Script", at the
  limit `partial`).
- The one key has two uses in 1.0.
  1. The cap of stories a wave: `schedule.layer_now` (line 191), `gate_plan.estimate_of` (line
     1278).
  2. The cap of child stories one run starts: `Config.prelude_limits()` (config.py lines 895-911)
     hands it to the survey as `stories_per_run`; the stamped prelude's `runStories()`
     (`next/workflow-lib/prelude.js` lines 4417-4436) starts
     `units.slice(0, min(fit, RUN.limits.stories_per_run))` in one `parallel()`, where
     `fit = floor((limits.agents - RUN.agents - CLOSE_RESERVE) / story_agents)`. What does not fit
     comes back as `skipped` and the wave run ends `partial`.
  With the shipped defaults (`agents_per_run` 900, `agents_per_story` 40, `CLOSE_RESERVE` 30,
  config.py line 867) `fit` is 21 at the start of a run, so I infer the agent budget, not the 24,
  is what binds a first batch.
- With team use on, the survey lowers `stories_per_run` to the stories this clone actually holds:
  `P/py/vsdd/state/surveys/row_team_claims.py::batch` (line 39) and `survey_answer` (line 226).
- The prelude knows a fixed list of limit names (`LIMIT_KEYS`, prelude.js line 4213);
  `applyLimits` throws on a name it does not know, which fails the run.
- Nothing in the product code names sixteen. The only place I found it is a risk note,
  `SPEC/topics/risks-pipeline.md` R6 ("16 concurrent agents"). I infer that in 1.0 the workflow
  tool queues what `parallel()` starts beyond its own cap.
- Other constants here: `_MAX_WAVES = 99`; `planlib.STORY_POINTS_MAX = 13`;
  `planlib.FINDINGS_MAX = 40`; the status report shows at most 60 waves
  (`P/schemas/status.schema.json` line 41).

### 1.4 The schedule job: `vsdd plan schedule`

- Command: `P/py/vsdd/gates/cmd_plan_schedule.py`. `--run <id>` is required (a live plan run).
  `_measure` (line 23) refuses a cycle whose route is `trivial`, `bugfix` or `hotfix`
  (`not_standard`), computes the plan's digest over the cycle's story files, and attaches one job
  keyed by the command, the cycle and that digest (`schedule.job_spec`, line 424; the job layer is
  `gates/jobs.py::attach`).
- The worker: `schedule.work(ctx)`, lines 448-510, in this order.
  1. `_baseline` (line 555): the suite on the integration head — `none` without a test command,
     `no_report` without a JUnit path or report, else `passing` or `failing` with counts, the
     report kept at `evidence_dir(root, "_base")/<head12>.xml`. A baseline that cannot be measured
     refuses (`no_integration_head`, `base_cases_failed`).
  2. `layer_now`; a `ValueError` is kept, not raised yet.
  3. `gate_plan.evaluate(root, cycle, for_schedule=True, waves=layout, measured_suite=...)`: the
     plan gate judged over the layout the job is about to store.
  4. A plan that does not layer and still passed every check raises the kept `ValueError`.
  5. On a pass, `_store_waves` (line 513): inside `closure_update` (the one closure write path,
     under `flush.lock`, `P/py/vsdd/state/cycles.py` line 134) it computes the digest again and
     refuses `plan_moved` if it changed; it layers again and refuses `plan_moved` if the layout is
     not the judged one; then `record["waves"] = layout` and `record["digest"] = digest`.
  6. `metrics.waves` becomes the stored MAP, `metrics.scenarios` the counts per wave,
     `metrics.baseline` the baseline, `metrics.scheduled` true only when the gate passed and the
     stored map holds a wave.
  7. One evidence record (gate `plan`, subject `plan`, the plan's digest as `sha`), last.
- Nothing is stored when the gate fails. A worker killed between the judging and the store leaves
  nothing; the next run computes and stores the same layout (the docstring's T25).
- Two shapes of one key: a plain `vsdd gate plan` answers `metrics.waves` as a COUNT
  (`gate_plan.evaluate`, line 1214); a passing `vsdd plan schedule` answers it as the MAP. The plan
  script reads the map (1.9).

### 1.5 The scenario assignment (D13)

All in `schedule.py`.

- `_scenarios(root)` (line 242): the `active` hidden scenarios under `.factory/holdout`, each with
  the contracts it cites. Empty when the project has nothing to start (`nothing_to_start`, line
  224: `[commands] run` is empty).
- `build_by_wave` (line 309): the contracts the stories of each wave cite.
- `scenario_assignment(root, waves, stories)` (line 321): a scenario belongs to the FIRST wave, in
  sorted wave order, by which every contract it cites is built by that wave and the waves before
  it; a scenario citing nothing belongs to the first wave; a scenario whose contracts no wave
  builds is `unassigned`.
- `scenario_counts` (line 350): counts per wave and `unassigned`, never an id — the results of the
  plan gate never carry a scenario id.
- `wave_scenarios(project, cycle, wave)` (line 362): the sorted scenario ids of one wave, by the
  STORED map. This is the name the wave gate consumes for its sample
  (`gate_wave._wave_scenarios`, line 1626; `gate_wave.sample`, line 1592).

### 1.6 The estimate (D5) and the plan stop

- `schedule.estimate(rows, waves, config)` (line 121): each story counts 4, plus 1 for a tests
  stage, plus `convergence.passes`, plus 1 if `demo`; plus 3 a wave. Answer
  `{stories, waves, agents}`.
- `gate_plan.estimate_of` (line 1263) feeds it: every story of the cycle, and a wave COUNT from
  `_count_waves` (line 1286), which layers with `fixed={}` — so the count is that of a fresh
  layering, not the stored map's.
- The plan checkpoint opens the `plan` decision for a person when `stops.plan` is `always` or
  `metrics.estimate.agents` is over `stops.plan_ceiling_agents` (default 600):
  `P/py/vsdd/state/surveys/plan.py::open_decision`, line 75. So the wave count reaches a human
  stop through the "3 a wave".

### 1.7 Moving stories: `move_stories` and `--settle`

- `schedule.move_stories(project, cycle, wave, stories)` (line 375): one `closure_update` on the
  plan closure takes the stories out of `wave`, appends them to the following wave in number order
  (a new trailing wave after the last: `_following_wave`, line 406) and notes each in `moved`.
  A story not in the wave refuses `not_in_wave`, nothing written.
- Its one caller is the wave gate: `gate_wave._settle` (line 637), with `--settle` only. It moves
  the undelivered stories of the open wave that wait on a person's open decision, with the
  undelivered stories of the wave that depend on them, unless a delivered story of the wave (or one
  another clone holds) depends on them. A delivered story never moves.
- `layer_now` then treats the moved place as fixed. A wave left empty by a move is "a move's
  footprint, not staleness": `gate_plan._p_waves` drops empty waves from both sides before it
  compares (lines 918-921).
- This is the only way a story leaves its wave in 1.0, and it is for a story that waits on a
  person, not for a story that is slow.

### 1.8 The plan gate's rows that read waves

`P/py/vsdd/gates/gate_plan.py`. The table is `PLAN_CHECKS` (lines 1115-1134); `evaluate` (line
1155) builds the context and runs the rows; a row whose scopes hold `waves` is skipped while there
are no waves (`_run_checks`, line 1147).

- `P-GRAPH` (`_p_graph`, line 610): no ring in `depends_on` (`P-GRAPH:ring`), no dependency that
  is neither in the cycle nor done (`P-GRAPH:dangling`). It does not read waves; it is what makes
  a layering possible.
- `P-READY` (`_p_ready`, line 823; `planned_lacks`, line 790; `planlib.lacks`, line 588): each
  readiness lack (`scaffold`, `harness`, `ci`) is met by a `chore` story of epic `E-0` with the
  lack's method (`repo-setup`, `toolchain`, `ci`). At a hub once a member.
- `P-WAVES` (`_p_waves`, line 903): skipped inside the schedule job; else it computes
  `layer_now` and compares it, empty waves dropped, with the stored map. Different:
  `P-WAVES:stale`, "the stored schedule is stale; run vsdd plan schedule again". A layering error:
  `P-WAVES:layers`.
- `P-SCEN` (`_p_scen`, line 947): a wave with no scenario assigned is `P-SCEN:uncovered`, owner
  `product-owner`, unless `_wave_self_sufficient` (line 974): its stories cite no contract, or a
  scenario assigned to a LATER wave cites one of its contracts. With nothing to start, no finding.
- `P-ORDER` (`_p_order`, line 282), fast routes and `--story` only: a story is refused while a
  `repo-setup` or `toolchain` chore of the cycle is not delivered. This is 1.0's one stated
  "chores first" rule that does not go through waves.
- `evaluate`'s metrics: `scheduled` (waves stored and no `P-WAVES` finding), `stories`, `waves`
  (count), `estimate`, `lacks`, `admitted`, `missing`, `flags`, and `descoped` where it applies.
- `--story` (`_measure_story`, line 1379): judges one story; admits it only on a fast route of a
  `feature` run (`_admit`, line 1504). Its `metrics.plan_findings` lists the whole plan's open
  findings without those under the holdout wall (line 1500).

### 1.9 The plan workflow script

`P/workflows/plan.js`, the hand-written part from line 4607 (the lines before it are the stamped
prelude).

- Stages: survey, readiness relay (`vsdd gate plan --json`, read for `metrics.lacks` and the
  `P-READY:no_chore` titles, lines 4946-4972), outline, write (one step an epic, in one
  `parallel()`), schedule, review, close.
- `measure()` (lines 4756-4784) relays `vsdd plan schedule --run <id> --wait 540 --json`. On a
  pass it requires a `sha` and `metrics.waves` as a map wave -> list of story ids naming at least
  one id, each passing `safe()`; otherwise the run ends `failed` with sentence M4 (line 4755).
  From the map it keeps: `items` (the sorted story ids: the review's coverage items), `waves` (the
  number of keys), `layout` (the text `W-01: S-…, S-…; W-02: …`), and `agentsEstimate`.
- `chase()` (lines 4832-4912): at most 2 fix rounds a run. A finding goes to its owner:
  `P-SCEN:uncovered` to a product-owner step (`schedule-scenarios-<k>`, method
  `holdout-scenarios`, "Write the hidden scenario the wave lacks…", line 4854); the story-writer's
  to `schedule-fix-<k>`; an owner with no fix step ends the loop.
- The review (lines 5036-5082): `converge()` at the `plan` perimeter, cap 2; every review task ends
  with `Waves as scheduled: <layout>` (line 5044); after each fix the plan is measured again.
- The close: summary "The plan is scheduled and reviewed. N stories in M waves, about A agents."
  (line 5101); `next` comes from the checkpoint and is `wave`.
- The script computes nothing about waves itself: it relays the tool's answer.

### 1.10 Where a wave id is stored

| Place | What is stored | Written by |
|---|---|---|
| Plan closure `cycles/<cycle>/units/plan.json`, key `waves` | The map wave id -> story ids. The only store of membership. | `schedule._store_waves`; `schedule.move_stories` |
| Plan closure, key `moved` | story id -> wave id, for stories `--settle` moved | `schedule.move_stories` |
| Plan closure, key `digest` | The plan digest the stored map was computed for | `schedule._store_waves` |
| Wave closure `units/wave.<W-NN>.json` (hub: `wave.<W-NN>.<repo>.json`) | `subject` is the wave id; `state`, `closed`; `stages.gate-r<k>` (the rounds, each with `state`, `sha`, `at`, `run`, `round`, `stories`, `failed`, `needs`, cut `findings`, and `holdout` with `batches`); `delivery.base` and `delivery.branch`, set once by the first round; `verdict`; `flaky` | wave checkpoint; `gate_wave._round_write` (line 1294) |
| Story closure `units/story.<id>.json` | NO wave id. `admitted_by`: `plan`, or the id of the run that admitted it | `state/admission.py::admit` |
| Story file frontmatter | NO wave key (`P/py/vsdd/policy/artifacts.toml`, `[story.frontmatter]`) | — |
| Cycle record `cycle.json` | NO wave (no mention in `P/schemas/cycle-record.schema.json` or `state/cycles.py`) | — |
| Run record (local) | `workflow: wave`, `subject`: the wave id, or the part `W-NN.<repo>` | the wave survey |
| Run lock entry | `workflow`, `subject` (`SPEC/topics/run-lock.md`) | the survey |
| Step records and event lines `step.recorded` | `workflow: wave`, `subject`: the wave id | the step store |
| Evidence | subject = the wave id (or part): the gate record at the head, `wave.<head12>.log`, the diff patch, `hand.<12>.patch` | `gate_wave` |
| Decisions | `finding.<W>@<cycle>` and the other unit kinds on the wave; at a hub `<kind>.W-NN.<repo>@<cycle>` | the wave checkpoint |
| Holdout evaluation | unit key `wave.<W-NN>` (`P/py/vsdd/state/evaluations.py`, lines 6-7) | the evaluation writer |
| Fix story text | origin `wave:<W>:r<k>` in the title and body (`P/py/vsdd/delivery/newfix.py::_origin`, line 135; `gates/fixstories.py::_write_story`) | `story new-fix`, the failed gate |
| Status object | `cycle.waves`, `cycle.wave`, `wave` — computed on request, not stored | `state/status_report.py`, `state/cmd_status.py` |

The id grammar: `W-NN`, "allocated per cycle by vsdd plan schedule"
(`SPEC/tables/identifiers.toml` lines 154-158); `P/py/vsdd/hub.py::_WAVE_RE` (line 55) and
`unit_subject` / `split_subject` (lines 225-236) for the hub part `W-NN.<repo>`. Wave ids repeat
per cycle (comments at `gate_wave.py` 1681 and 1715, `fixstories.py` 170), so every reader pairs
the id with a cycle.

Readers sort the map's keys as plain strings (`sorted(waves)`): `admission.open_wave`,
`admissible`, `_row_earlier_waves_closed`, `handcommits._start`, `status_report._waves`,
`schedule.scenario_assignment`, `gate_plan._wave_self_sufficient`. That is the numeric order
because the number has two digits and `_bump` stops at 99.

### 1.11 How the stored map becomes "the stories a run may take"

This chain is what makes one slow story hold everything behind its wave.

1. `P/py/vsdd/state/admission.py::open_wave(root, cycle)` (line 72): the first wave of the map,
   in sorted order, that is not closed (`_wave_closed`, line 61: the wave closure's `state` is
   `closed`; at a hub `state/hub.py::wave_closed`, line 335: every member with a story in the wave
   has its part closed).
2. `admission.admissible(root, cycle, story)` (line 36), decision D4: a story is admitted when its
   closure carries `admitted_by`, or it is in the open wave. "A story in a later wave is not
   admitted."
3. The wave survey, `P/py/vsdd/state/surveys/wave.py`. `survey_request` (line 22): the subject is
   the given wave (it must be a key of the map) or the open wave. Preconditions (frame, lines
   295-305): `spec_approved`, `plan_ready`, `baseline_check`, `earlier_waves_closed`,
   `commands_configured`. In `P/py/vsdd/state/preconditions.py`:
   - `_row_plan_ready` (line 205): the plan closure is `closed` and no `plan` decision is open
     (`surveys/plan.py::plan_ready`).
   - `_row_baseline_check` (line 218): the plan closure carries a non-empty `waves`. The stored
     map is the witness that the schedule job ran, passed the gate and measured the baseline.
   - `_row_earlier_waves_closed` (line 234): every key sorting before the subject is closed.
4. `wave.units(ctx)` (line 156): `surveys/units.py::cycle_units(root, cycle, "wave", subject)`
   (line 21) lists the stories of the map under the subject that are neither delivered nor
   descoped, then every open story closure whose `admitted_by` is not `plan` (a fix story joins
   "the wave that runs again"). `admit_units` (line 109) admits each into the run through
   `admission.admit` with the stored `admitted_by` (a planned story keeps `plan`).
5. `admission.admit` (line 88): the run must be live and hold the run lock; the claim
   (`claims.admit_claim`); the closure; the branch and the worktree cut from the target head read
   at that moment (`worktrees.target_of` -> `target_head`, worktrees.py line 262: the local
   integration branch in `local` mode, the remote head after a fetch in `pr` mode).
6. `P/workflows/wave.js` (hand-written part from line 4605): it starts every unit that is not
   delivered and not waiting on an open decision (line 4798) through `runStories()`; a skipped unit
   ends the run `partial`. Then the gate with `--settle`.
7. `gate_wave._measure` (line 183): `_check_wave` (line 564) refuses any wave that is not the open
   wave; `_pending` (line 705) lists every member not delivered and not descoped; while it is not
   empty the gate measures nothing and answers `pending` ("stories not yet delivered: …").
8. The wave closes (`surveys/wave.py::close_rule`, line 184) only when no unit of the wave is
   open, the last gate round passed at the integration head and the verdict converged there. Until
   then step 1 names the same wave, and step 2 admits no story of a later one.

The standalone `story` workflow has its own rows (`preconditions.check`, lines 405-413):
`story_admitted` (step 2) and `dependencies_delivered` (`_dependencies`, line 469: every
`depends_on` story holds `delivery.merged_sha`, by `story_done`). So the predicate "every
dependency is delivered" exists in 1.0 already; it is asked in addition to, never instead of, "is
in the open wave".

Who asks `depends_on` when a story starts. I searched `P/py/vsdd` for every reader of
`depends_on` and of `story_done`. The only ones that hold a story back are
`preconditions._dependencies` — asked by the standalone `story` survey and by the route's
`_could_run` — and the plan gate's rows. Inside a wave run nothing asks it: `admit_units` and
`admission.admit` check the story file, the run, the lock and the claim, not the dependencies; the
story unit's `blocked` field carries decisions and adoption conflicts, not dependencies
(`state/story_unit.py::_blocked`, line 488); and a child story run "runs no survey and no
checkpoint" (`P/workflows/story.js`, the comment at line 4619 and the branch on `a.position`).
So for the stories of a wave, 1.0 holds "its dependencies are delivered" by the wave order alone:
a dependency lies in an earlier wave, and that wave closed. Two cases follow, which I infer and
did not run: a story whose dependency was descoped is built in its wave all the same (the earlier
wave closed without the descoped story); and a story that `--settle` moved into the following
wave can stand there beside a story that depends on it.

The route says the same with the same functions: `P/py/vsdd/state/route.py::_wave_state` (line
494) reads the open wave and its units; `_could_run` (line 538) is `preconditions.check` for
`story`; `_wave_rows` (line 259) answers `wave`, or a person's line when every unit that could run
waits on a decision, or when the wave's own decision is open.

### 1.12 Every reader of a wave id, classified

I searched `P/py/vsdd` and `P/workflows` for the word. Four kinds of need:

- **S (set)**: needs only "the stories a run may take now" or "is this story planned".
- **U (unit)**: needs the wave as a unit of measurement — a named subject with members, a commit
  span, rounds, a verdict, a close.
- **O (order)**: needs the waves as a sequence — first, earlier, later, next.
- **C (count)**: needs only how many.

| Reader (file :: function) | Reads | Need |
|---|---|---|
| `state/admission.py :: admissible` | plan `waves`, wave closures | S (via O: the first open wave) |
| `state/admission.py :: open_wave` | plan `waves`, wave closures | O |
| `state/preconditions.py :: _row_story_admitted` | `admissible` | S |
| `state/preconditions.py :: _row_baseline_check` | plan `waves` non-empty | neither: a witness that the schedule job passed |
| `state/preconditions.py :: _row_earlier_waves_closed` | plan `waves`, wave closures | O |
| `state/preconditions.py :: _row_verify_ready` | plan closed and `open_wave` empty | O ("every wave is closed") |
| `state/surveys/wave.py :: survey_request` | subject in `waves`, or `open_wave` | O |
| `state/surveys/wave.py :: units`, `surveys/units.py :: cycle_units` (wave branch) | `waves[subject]` | S |
| `state/surveys/wave.py :: _own_fix_stories`, `_ghost_of_this_wave` | story `admitted_by` = a run whose record says workflow `wave` and this subject; else the wave closure's `stages.gate-r<n>.run` | U (which measure admitted the fix story) |
| `state/surveys/wave.py :: close_rule`, `checkpoint_closure` | units, `gate_wave.review_rounds`, the verdict, the integration head | U |
| `state/surveys/row_team_claims.py :: _wants`, `survey_answer` | `cycle_units` | S |
| `state/surveys/row_stages.py :: _counters_row` | rounds used and waivers at the wave subject | U |
| `state/surveys/row_hand_commits.py` | the wave's hand-commit lines | U |
| `state/surveys/row_hub.py :: hub_wave_subject` | makes the part subject `W-NN.<repo>` | U |
| `state/surveys/multi.py` (lines 122-138) | the member's part of the open wave | O, U |
| `state/route.py :: _wave_state`, `_wave_walk_state`, `_wave_rows`, `_held_by_decision` | open wave, its units, its decisions | S for the runnable list; O for the open wave; U for the wave's own decision |
| `state/hub.py :: wave_parts`, `owes_part`, `wave_closed`, `_answer_wave_repo` | `waves[wave]` by member, part closures | U, O |
| `state/catalogue.py :: _plan_wave_lists`, `_waves` | is the story in ANY wave of the map | S (the computed status `ready`) |
| `state/status_report.py :: _waves` | every wave's gate status (`open`, `gating`, `passed`) | U |
| `state/status_report.py :: _wave_counts`, `_wave_stories` | the open wave's stories and counts | S, O |
| `state/cmd_status.py :: _wave_view`, `_wave_known` (`vsdd status --wave W`) | `waves[W]` with positions | U (a view for a person) |
| `state/status_checks.py` (lines 538-551) | the status object's `cycle.wave` | S |
| `state/handcommits.py :: _start`, `_covering`, `_covered_head`, `_first_wave`, `_cycle_listing`, `_is_wave_of_plan` | the waves in order, each closed wave's last `done` round `sha` | O and U: the waves cut the integration branch's history into spans `(end of the wave before, end of this wave]`; what no wave's round holds is the release perimeter's |
| `state/verdicts.py` (perimeter `wave`, lines 130-134, 180) | `gate_wave.review_rounds(subject)` | U |
| `state/evaluations.py` | the unit key `wave.<id>` | U |
| `state/convergence.py` (line 38), prelude `REACH` | the perimeter name `wave` and its reach `unit, integration` | U (the perimeter, not an id) |
| `state/worktrees.py` (lines 642-690) | workflow `wave` -> the integration worktree | U |
| `state/claims.py` (lines 192, 212) | `wave` in the workflow lists of the story and cycle claim scopes | S |
| `gates/schedule.py` (all of it) | computes, stores, moves, assigns | the source |
| `gates/gate_plan.py :: _p_waves`, `_p_scen`, `_wave_self_sufficient`, `_scen_repair`, `evaluate`, `estimate_of`, `_count_waves`, `_layer_rows` | the stored or judged map | U for P-SCEN (a wave is the unit of scenario coverage), O ("a later wave"), C for the estimate |
| `gates/gate_wave.py :: _members_of`, `_check_wave`, `_pending`, `_settle`, `_dependency_map`, `_wave_base`, `_cached`, `_delivered_units`, `_round_write`, `_round_of`, `review_rounds`, `seed_of`, `sample`, `_rotation`, `_covered_by_scores`, `_done_round_heads`, `_scores_at` | `waves[wave]`, the wave closure, steps and evidence under the wave subject | U throughout; O in `_check_wave` and `_settle` |
| `gates/cmd_gate_wave.py` | `--wave <id>` | U |
| `gates/gate_release.py :: _rotation` (line 834) | calls `gate_wave.rotation(root, cycle, cycle, head, 0)`: the cycle id in the wave's place | U (see section 4 for what I could not confirm) |
| `gates/gate_release.py` elsewhere | the wave gate's check rows, judges, trim and repro helpers | none of the id: shared code |
| `gates/hubdue.py :: integrate`, `_waves_of` | "a wave of the cycle is closed" makes the hub's `gate integration` due | U (a closed increment as a trigger) |
| `gates/fixstories.py`, `delivery/newfix.py`, `delivery/cmd_story_new_fix.py` | `--wave <id>`, the run's subject, the origin text | U |
| `gates/env.py` (line 199), `wave.js` `startLine` | `env start --subject <W> --head <sha>` | U (a subject that is no story's) |
| `gates/checks/*` (`mutation`, `fidelity`, `ui`), `gates/treejob.py` | "the wave's range", "a story of the wave" through the gate's scope | U |
| `flags/tree_checks.py`, `flags/lifecycle.py` | the gate name `wave` among the forms | none of the id |
| `workflows/plan.js` | `metrics.waves` (map), the count, the layout text | S for the items; C for the summary; the layout text is for a reviewer |
| `workflows/wave.js` | the subject `W`, the frame's wave `GW`, `--wave`, `new-fix --wave`, step subjects, `Wave <W>` in summaries | U |
| `workflows/*.js` other than these two | only the stamped prelude's words (schemas, `JOB_COMMANDS`, `REACH`) | none |
| `methods/decompose.md` step 3, `methods/review-stories.md` step 3 and 5, `methods/story.md`, `agents/story-writer.md` line 19, `methods/holdout-scenarios.md`, `methods/review-wave.md`, `skills/retro/SKILL.md` | what an agent is told about waves (2.3 below quotes the two that matter) | O and U, in prose |
| The proofs' judges, `next/tests/e2e/proofs/green_checks.py` (`scaffold_alone` near line 980; the per-wave starts figure near line 2302), `brown_checks.py` (`_the_cross_wave`, line 260; the wave rounds check near line 645) | plan `waves`, the first wave, `step.recorded` lines with workflow `wave` and the wave id, wave closures' `stages` | O and U |

Every other file the search listed holds the word only in a comment that names a build wave of
this rewrite ("plan widen/wave-3 …") or the verb.

In short: the readers that need only the set are the admission chain, the claim's batch, the
route's runnable list, the status counts and the computed status `ready`. Everything about
measuring — the gate, its rounds, the sample, the verdict, the hand-commit spans, the fix stories'
origin, the hub parts, the judges — needs a unit with an id and a span. The order is needed by the
admission chain (to find the open wave), by the scenario assignment, by the hand-commit spans and
by the verify precondition.

### 1.13 What the pages promise a person

- `SPEC/topics/waves.md` (read whole): "A wave is a group of stories built in parallel"; the wave
  is "the one plan fact not in a story file"; membership is the plan closure's `waves`; progress,
  rounds and gate status are the wave's own closure; at a hub one closure a repository; the id is
  `W-NN`; the schedule step computes the layering "with priority and the stories-per-wave limit",
  the scenario assignment "to the earliest wave that covers its contracts", the gate result, the
  baseline check and the estimate; "Whether a story is in progress is derived: its wave is open and
  it is not done".
- `SPEC/workflows/plan.md` (read whole): the plan "schedules waves"; a pass names in
  `metrics.waves` "the story ids of every wave"; the review task ends with "Waves as scheduled";
  "a changed dependency moves the waves"; `next` is `wave`; under Readiness: "`vsdd plan schedule`
  puts the scaffold story alone in the first wave, so every other story starts after the build and
  test commands exist."
- `SPEC/workflows/wave.md` (read whole): "Builds one wave: delivers its stories in parallel, then
  runs the wave gate to convergence"; preconditions "every earlier wave is closed"; "If the run
  could not start every story (story or agent limit), checkpoint and return `partial`"; the
  section "Waves and open decisions": a story that waits on its own decision does not hold its wave
  (`--settle` moves it with its dependents); "A wave whose own gate waits on a decision … is not
  closed, and no later wave starts, because nothing more should be built on an integration head
  that has failed its gate"; "The survey precondition 'every earlier wave is closed' and the
  route's 'could run' test are one function."; ends `done` with next "the next wave or `verify`".
- `SPEC/commands/plan-schedule.md` and `SPEC/commands/gate-plan.md` (read whole): the layering
  rule in words (fixed waves and moved places copied, the two chores alone, then by priority then
  id up to the limit); stored once and only when the gate passes; `P-WAVES` "the stored waves are
  current"; `P-SCEN` "every wave has scenarios or a recorded reason".
- `SPEC/commands/gate-wave.md` (read whole): "Nothing is measured while a story of the wave is
  pending"; "Only the wave that is open is measured"; "a wave whose own gate waits on a decision is
  not closed, and no later wave starts".
- `SPEC/topics/stored-and-derived.md`: the wave schedule is "stored once in the plan's closure
  record"; "Whether a story is in progress … derived — its wave is open and it is not done".
- `SPEC/tables/preconditions.toml`, `SPEC/tables/routes.toml` (wave rows read):
  `earlier_waves_closed`, `baseline_check` ("the plan closure carries `waves`"), the route rows
  "a wave is open, or a later wave has runnable stories" -> `wave`, and "all waves closed … " ->
  `verify`.
- `SPEC/topics/status-report.md`: `cycle.waves` with `open`, `gating`, `passed`; `cycle.wave`
  counts; `vsdd status --wave W`.
- `SPEC/records/closure.md` (read whole): what the plan's and a wave's closure hold; cap 16,000
  bytes; one write path.


## 2. Hard constraints a rolling design must keep

Each is something 1.0 holds today in this area; losing it would make 1.1 weaker than 1.0.

**2.1 A story never starts before every story it depends on is merged.**
In 1.0 this is held two ways: for a standalone `story` run by `preconditions._dependencies` (line
469) with `decisions.story_done` (line 1304), where "delivered" is a `delivery.merged_sha` in a
story closure; for the stories of a wave by the wave order alone (1.11: a wave run asks no
dependency of the stories it admits and starts). Rolling takes the wave order away, so the
predicate must be asked where the wave run does not ask it today: at the admission itself
(`admit_units`, `admission.admit`, or the function that names the frontier), under the same lock
as the claim, so that no path admits a story without it. It must stay "merged", not "green", not
"reviewed", not "awaiting merge". The base of the new story is the target head read at admission
(`admission.admit`, lines 140-154; `worktrees.target_head`), so a story admitted after its
dependency landed is cut from a head that holds it; in `pr` mode that head is the remote's after
a fetch, so the dependency's merge must be on the remote before the dependent is admitted.

**2.2 The readiness chores run first and alone, and no story declares a dependency on them.**
`schedule.layer` lines 56-62 (`repo-setup` alone, then `toolchain` alone, before every other
story); `SPEC/workflows/plan.md` Readiness ("so every other story starts after the build and test
commands exist"); `P/methods/review-stories.md` step 3: "a readiness chore stands alone in a wave
before every other story and no story is admitted before it is delivered: no story owes a declared
dependency on one". In 1.0 the wave order is the ONLY thing that enforces this on the standard
route. A frontier computed from `depends_on` alone would start every story with no dependency
beside the scaffold chore. The greenfield proof judges it (`green_checks.py`, the check
`scaffold_alone`: the first wave's one story is the scaffold chore and no other story stepped
before it). Precedent for an implied rule in 1.0: `gate_plan._p_order` on the fast routes.

**2.3 The order 1.0 plans rely on without declaring it.**
Two rules given to the planning agents make the wave partition carry order that `depends_on` does
not.
- `P/methods/decompose.md` step 3: "stories that write the same module declare an order between
  them by `depends_on` unless their dependencies already place them in different waves".
- `P/methods/review-stories.md` step 3: the reviewer counts "two stories of one wave that write
  the same files with no order declared between them … wave by wave", and blocks "a criterion that
  needs what a story depending on it, or a story of a later wave, is to deliver".
So a plan that passed 1.0's review may hold story B in a later wave that needs what story A of an
earlier wave delivers, or that writes A's module, with no `depends_on` between them: in 1.0 B
cannot start before A's wave closed. Under rolling B starts when its declared dependencies are
merged, possibly while A is in flight. The guarantee to keep: two stories that write the same
module are never in flight together unless an order is declared, and no story starts before what
its criteria need. The story file has no key that names the modules or files a story writes
(`artifacts.toml`, `[story.frontmatter]`), so the tool cannot compute this; in 1.0 it is the
reviewer's finding.

**2.4 The plan gate passes, on the plan as it stands, before any story is admitted.**
`plan_ready` (plan closed, no open `plan` decision) and `baseline_check` (the stored map as the
witness). `schedule.work` stores nothing on a failing gate; `_store_waves` refuses `plan_moved`
when the story files or the layout changed under the job. A rolling design that stops storing the
map needs another stored witness of "the schedule job passed for this digest and measured the
baseline", or the `wave` precondition `baseline_check` is empty.

**2.5 No ring, no dangling dependency, and never a silent drop.**
`P-GRAPH`; `layer`'s `ValueError` naming the stories no wave can take. With a frontier a ring or a
dependency that can never be done means stories that are simply never ready. That must be a named
finding at the plan gate and a named state in the loop, not a wait without end. Also a dependency
on a story that is descoped (`descoped` in its closure, written by `surveys/units.py::descope`)
is never done: in 1.0 the wave closes without the descoped story and the next wave starts; what
its dependents then do under a frontier has to be said (question 5.6).

**2.6 The tool computes the schedule; no agent and no script does.**
`P/agents/story-writer.md` line 19 ("You write `depends_on` and `priority`, never a wave plan:
the tool computes the waves"); `decompose.md` and `story.md` ("the tool computes them"); plan.js
only relays. "Recompute what is ready" in the owner's words must be a `vsdd` answer that a clerk
relays, measured from the store, not a session's judgment.

**2.7 The order is deterministic.**
Priority class, then natural id (`planlib.priority`, `natural`); the same plan gives the same
layout on every run (the T25 promise in `schedule.work`). When capacity is short, which ready
stories are admitted first must follow the same key, so two sessions that compute the frontier
from the same store name the same stories in the same order.

**2.8 Every increment has hidden-scenario coverage or a recorded reason, and the wall holds.**
`P-SCEN` with `_wave_self_sufficient`; the reason `nothing to start`. The wall around it:
`scenario_counts` gives counts, never ids; a `P-SCEN` finding goes to the product-owner only
(plan.js `Owner` / `Others` / `Stranded`, lines 4809-4812); `gate plan --story` leaves findings
under the holdout tree out of `metrics.plan_findings`. Whatever unit replaces the wave for
coverage, the measure must not become weaker (one scenario for a whole plan would be), and no
scenario id may reach a builder.

**2.9 One seed and one sample belong to one measured subject and head.**
`gate_wave.seed_of(wave, head)` (line 1572): SHA-256 of the wave id, a newline and the head.
`sample` reads the scenarios of the subject from the stored map (`wave_scenarios`). Rounds, the
cached passing record, the verdict and the evidence are all keyed by the subject and the head. A
rolling measure needs a stable subject id that plays this part; "after each batch" with no id
would lose the keying.

**2.10 Every commit on the integration branch in a cycle is covered by exactly one perimeter.**
`state/handcommits.py`: `_start` (line 858) begins a wave's range at the last `done` round of the
last closed wave before it, else the baseline's head, else the stories' base; `_covering` (line
1276) gives each hand commit to the first closed wave whose round head holds it; the rest is the
release perimeter's. The spans are contiguous and in order because waves close in order. Rolling
measures must keep spans that are contiguous, ordered and not overlapping.

**2.11 Work that has begun is not reshuffled by a new schedule.**
`layer_now`'s `fixed` and the test `test_t23_fixed_wave_is_copied_as_stored`; and
`admissible`: a closure with `admitted_by` stays admitted. A plan run after an amendment (the
route's row 14, second clause; delta scope) must not un-admit or re-order stories in flight.

**2.12 A story another run admitted is in no wave, and it holds the close of what admitted it.**
`layer_now` lines 173-175; `cycle_units` adds every open non-plan admission to the wave being
surveyed; `surveys/wave.py::_own_fix_stories` lists the fix stories this wave's own rounds
admitted, and wave.js stops before the gate while one waits on a person. "What the integration
check finds becomes fix stories" has to keep: a fix story is tied to the measure that raised it,
and that measure is not converged while its fix story is open.

**2.13 Verify starts only when the whole plan is built and measured.**
`_row_verify_ready` (line 287): the plan closed and no wave open — every wave closed, which by
`close_rule` means every planned story delivered or descoped and the last round passed and
converged at the integration head. The rolling equivalent must say both halves: no planned story
open, and the last integration measure converged at the head verify will read.

**2.14 One write path, under the store's lock, within the record cap.**
`cycles.closure_update` (line 134): read-modify-write under `flush.lock`, validated against
`closure-record`, cap 16,000 bytes (`SPEC/records/closure.md`). The schedule's store and the move
both go through it. A wave closure fits "about 36 rounds" (`SPEC/commands/gate-wave.md`). Any
rolling state kept in the plan closure, and any per-measure record, lives under the same cap and
the same path.

**2.15 The schedule job's own guarantees.**
One job a plan digest (`job_spec`); a killed worker leaves nothing stored and no record; a plan
edited under the job is refused (`plan_moved`); only the standard route is scheduled
(`not_standard`).

**2.16 The run keeps the reserve for its close.**
`runStories` starts a batch only if it fits beside `CLOSE_RESERVE`
(`SPEC/topics/prelude-run-stories.md`: "the platform's 1,000-agent counter is shared and hard, so
this check is what keeps the reserve for the checkpoint, which releases the lock and pushes
state"). A batch of a rolling run is a `runStories` call or its successor and must keep the check.

**2.17 The wave gate's two holds — named here because the schedule is what they act through.**
(a) Nothing is measured while a member is pending (`gate_wave._pending`). (b) No later wave starts
while a wave's own gate waits on a decision (`earlier_waves_closed`; `route._wave_rows`):
"nothing more should be built on an integration head that has failed its gate"
(`SPEC/workflows/wave.md`). The owner's open question 3 is exactly whether (b) is kept whole. Hold
(a) is what rolling removes by design; (b) is a wall of 1.0, and a design that lets independent
stories go on while a measure is red is weaker than 1.0 on this one point unless it says what
replaces it.

**2.18 Shipped scripts only.**
`P/py/vsdd/hooks/workflow-scripts.toml` holds a SHA-256 and a byte count for each workflow script
(line 14 for `wave`); `next/tests/lint/roster.toml` lists the workflows. A changed `plan.js` or
`wave.js`, or a new workflow for the rolling loop, means new stamps there and passes the same
origin checks.


## 3. The seams

The smallest places where rolling delivery would have to change this area, each with what could
replace it. All are changes of 1.1.

**Seam A — the ready set (the frontier).**
Where: `admission.admissible` (the "open wave" clause, lines 47-58), `admission.open_wave`,
`preconditions._row_earlier_waves_closed`, `surveys/units.py::cycle_units` (the wave branch reads
`waves[subject]`).
What could replace it: one pure function beside `layer` in `gates/schedule.py` — say
`frontier(rows, done)` — that answers, in priority-then-natural-id order, the stories of the plan
whose dependencies are all done. `layer` already holds every part: `_dependencies_met`, the sort
key, `_of_method` for the stage chores; the frontier is the first turn of `layer`'s loop with
`placed = done` and no limit. `done_ids` and `story_done` are the inputs as they stand.
`admissible` becomes "the closure carries `admitted_by`, or the story is in the frontier".
The frontier must carry the implied order of seam D, or 2.2 and 2.3 are lost.

**Seam B — the stored map.**
Where: `schedule._store_waves`, the plan closure's `waves`, and `gate_plan._p_waves`.
Two ways.
(i) Stop storing a partition; compute a layered view on request, from dependencies alone (the
lead's recommendation for the owner's question 2 reads this way: "a view computed from the
dependencies, never a rule that holds a story back"). Then nothing can be stale and `P-WAVES`
has nothing to compare; `moved` and `fixed` have no part; the readers of class S take the frontier
and the readers of class O and U take the measure id of seam J.
(ii) Keep storing the map as the plan's view. Then `P-WAVES` cannot stay as it is: in 1.0 a wave
is `fixed` once it has a closure; with no wave closures nothing is fixed, `layer_now` leaves every
done story out of the fresh layout, and I infer the fresh layout would differ from the stored one
after the first delivery, so `gate plan` would answer `P-WAVES:stale` in the middle of a build.
The view would have to be computed without the done-ness of this cycle's stories, or frozen at the
schedule.
Either way the witness of 2.4 needs a home: for example a small stored object in the plan closure
(`scheduled`: the digest, the baseline's head and suite) that `_row_baseline_check` reads in place
of "waves is not empty". The plan closure already stores `digest` beside the map.

**Seam C — the one limit with two meanings.**
Where: `limits.stories_per_wave_run` (config.py line 199), `prelude_limits()` ->
`stories_per_run`, `runStories`, `row_team_claims.batch`.
What could replace it: in 1.1 the batch size of a run and the size of a layer of the view are two
numbers. The batch's is new (the owner's sixteen is a count of agents running at once, not of
stories: see question 5.2). The old key either stays as the view's layer size or retires (a file
`SPEC/retired.toml` exists; I did not read it). A new limit name must enter
`LIMIT_KEYS` in the prelude and the survey schema together, because `applyLimits` fails a run on
a name it does not know.

**Seam D — the order that waves imply and `depends_on` does not (2.2, 2.3).**
Where: `layer`'s stage-chore loop; `decompose.md` step 3; `review-stories.md` steps 3 and 5.
What could replace it:
- For the chores: an implied edge inside the frontier — while a `repo-setup` chore of the cycle is
  not done, it alone is ready; then a `toolchain` chore alone; then the rest. This is `_p_order`'s
  rule moved from the fast routes to every route, and `layer`'s own loop said as a predicate.
- For same-module stories and under-declared needs: the methods' wording changes from "in
  different waves" to "may be in flight together" — any two stories neither of which depends,
  directly or through others, on the other. The decompose rule becomes unconditional ("declare an
  order by `depends_on`"), and the reviewer's clauses become "two stories that may be in flight
  together and write the same files" and "a criterion that needs what a story it does not depend
  on is to deliver". The pairs to review grow from "within one wave" to "all unordered pairs"; a
  computed view (seam B) can still give the reviewer groups to count.
- For a cycle planned under 1.0 and still open when 1.1 arrives: its plan passed the weaker rule.
  Either the stored wave order is kept as implied edges for that cycle (it then rolls no faster
  than waves), or the plan is reviewed again under the new rule before the first rolling
  admission (question 5.4).

**Seam E — scenario assignment and the sample.**
Where: `scenario_assignment`, `wave_scenarios`, `P-SCEN`, `gate_wave.sample`.
What could replace it: D13 is already a statement about built contracts ("the first wave by which
every contract it cites is built"). Said without waves: a scenario can be evaluated once every
contract it cites is cited by a delivered story; the sample of a measure is drawn from the
scenarios that can be evaluated at its head. For `P-SCEN` either keep it on the computed view
(seam B), or restate it per contract-citing story. The first keeps 1.0's strength exactly; the
second is stricter. The seed needs the measure's id (2.9).

**Seam F — the estimate.**
Where: `schedule.estimate` ("plus 3 a wave"), `estimate_of`, `_count_waves`,
`surveys/plan.py::open_decision`.
What could replace it: the number of integration measures is not known at plan time under
rolling. The count of layers of the computed view is a stand-in that keeps the estimate and the
`plan` stop's ceiling comparable with 1.0; or the 3 is counted per expected batch.

**Seam G — the plan script's contract with the schedule's answer.**
Where: plan.js `measure()` (M4 requires `metrics.waves` as a map naming a story), `layout`
("Waves as scheduled"), the summary "N stories in M waves", `next`.
What could replace it: the items of the review are the plan's story ids, which a list would give
as well as a map; the reviewer's line becomes the view (or the dependency chains); `next` becomes
the rolling workflow. The page `SPEC/workflows/plan.md` says each of these in words.

**Seam H — `--settle`, `move_stories`, `moved`.**
Where: `schedule.move_stories`, `_following_wave`, `gate_wave._settle`, the `moved` key,
`P-WAVES`' empty-wave rule.
What could replace it: nothing. A story that waits on a person is not ready and not in any
measure's set; its dependents are not ready because it is not done. The clause "unless a delivered
story depends on it" has no case left. The key `moved` would stay readable in old records (the
closure schema is open: "read records that carry an unknown field").

**Seam I — the readers of class S and the views for a person.**
Where: `route._wave_state` and `_wave_rows` (rows 15 and 16), `catalogue._waves` (status
`ready`), `status_report._waves`, `_wave_counts`, `cmd_status --wave`, `status.schema.json`,
`SPEC/topics/status-report.md`.
What could replace it: the route asks "is any story ready, or in flight" and names the rolling
workflow; `ready` in the catalogue becomes "planned in this cycle's schedule" (a membership list,
or the view); the status shows stories in flight, ready and waiting, and the measures with their
state, where it shows waves today.

**Seam J — the id and the span of the measured unit.**
Where: everything of class U in 1.12, and the id rule (`W-NN`, allocated by `plan schedule`
under the closure's lock; `hub._WAVE_RE`; `split_subject`).
What could replace it: an id for each integration measure (each batch of landings), with its own
closure (rounds, verdict, `delivery.base` = the head of the measure before). This is the gate
readers' design; what this area contributes is the allocation: in 1.0 wave ids are minted once, by
one job, before any work. A measure id is minted during the build, possibly by several sessions
or clones at once, so its allocation must be atomic. 1.0 has such a path for story ids on a team
(`state/minting.py`, called from `fixstories._minted`); I did not read it.

**Seam K — the plan run in the middle of a cycle.**
Where: `layer_now` (fixed, moved), the route's row 14 second clause (an amendment approved after
the plan's `closed` stamp sends the route to `plan` again), `plan_scope` (`delta`).
What could replace it: with no stored partition a second schedule only re-judges the gate and
renews the witness; admitted stories are untouched (2.11).

**Seam L — hand-commit spans.**
Where: `handcommits._start`, `_covering`, `_first_wave`, `_covered_head`, `_part_of`.
What could replace it: the same walk over the measures in the order they closed, instead of over
`sorted(waves)`.

**Seam M — the verify precondition and the hub's due stage.**
Where: `preconditions._row_verify_ready`; `gates/hubdue.py::integrate` ("a wave of the cycle is
closed").
What could replace it: 2.13's two halves; "a measure of the cycle is converged".

**Seam N — the judges and the scripts of the proofs.**
Where: `green_checks.py` (`scaffold_alone`; the per-wave starts figure; the prompt count of "the
wave session"), `brown_checks.py` (`_the_cross_wave`: one wave holds every cross-repository
story; a wave round failed on a lint finding and a later round is done), `proofs/script.py`,
`team_run.py`.
What they read: the plan closure's `waves` and its first key, `step.recorded` lines whose
workflow is `wave` and whose subject is a wave id, wave closures' `stages`. Each needs the record
that takes the place (the frontier's first admission, the measure's closure).

**Seam O — the pages of 1.0's specification that say "wave" in this area.**
In 1.1: `topics/waves.md`, `workflows/plan.md`, `workflows/wave.md`,
`commands/plan-schedule.md`, `commands/gate-plan.md` (P-WAVES, P-SCEN), `topics/stored-and-derived.md`
(two entries), `topics/computed-status.md` (the `ready` row), `topics/status-report.md`,
`tables/preconditions.toml`, `tables/routes.toml`, `tables/limits.toml`, `tables/config-keys.toml`,
`tables/identifiers.toml`, `records/closure.md`, `topics/prelude-run-stories.md`,
`topics/wave-script.md`, `topics/human-stops.md` (the wave exception), and the methods and the
agent line of 1.12. 162 files under `SPEC/` hold the word; I read the ones named in 1.13.


## 4. What I could not find, did not read, or only infer

Read whole: both files of the owner's row; `gates/schedule.py`; `gates/planlib.py`;
`gates/cmd_plan_schedule.py`; `gates/cmd_gate_plan.py`; `state/admission.py`;
`state/surveys/wave.py`; `state/surveys/units.py`; `state/surveys/row_team_claims.py`;
`schemas/closure-record.schema.json`; the hand-written parts of `workflows/plan.js` (from line
4607) and `workflows/wave.js` (from line 4605); `SPEC/topics/waves.md`, `workflows/plan.md`,
`workflows/wave.md`, `commands/plan-schedule.md`, `commands/gate-plan.md`,
`commands/gate-wave.md`, `topics/stored-and-derived.md`, `topics/story-admission.md`,
`topics/wave-script.md`, `records/closure.md`.

Read in part (the functions named in this map): `gates/gate_plan.py` (lines 282-305, 600-660,
780-1004, 1110-1556), `gates/gate_wave.py` (1-80, 157-275, 478-900, 1516-1760, 2100-2133),
`gates/gate_release.py` (725-870), `gates/hubdue.py`, `gates/fixstories.py` (1-215),
`delivery/newfix.py` (30-180), `config.py` (180-250, 860-930), `state/preconditions.py` (40-262,
376-511), `state/route.py` (120-310, 480-645), `state/hub.py` (286-350), `state/handcommits.py`
(150-210, 845-940, 1160-1345), `state/status_report.py` (285-380), `state/cmd_status.py`
(186-220), `state/surveys/plan.py`, `state/surveys/story.py` (55-130), `state/surveys/steps.py`
(540-615), `state/surveys/row_stages.py` (470-530), `state/catalogue.py` (330-390),
`state/cycles.py` (`closure_update`, `closure_find`), `state/worktrees.py` (`target_head`,
`target_of`), `state/decisions.py` (`story_done`), `state/claims.py` (four functions' heads),
`workflow-lib/prelude.js` (`RUN`, `applyLimits`, `runStories`), the wave lines of the tables
`preconditions.toml`, `routes.toml`, `limits.toml`, `identifiers.toml`, of `topics/run-lock.md`,
`workflow-shape.md`, `risks-pipeline.md`, `status-report.md`, `prelude-run-stories.md`, of the
methods `decompose.md`, `review-stories.md`, `story.md`, and the grep lines of the proofs' checks.

Not read:
- The first design under `rewrite/history/design-v1` beyond a search of `pipeline.md` for the
  word (its 2.9.2 and 2.9.5 say what the spec pages say; I did not read `state.md` 2.5 or
  `BLUEPRINT.md`).
- `state/locks.py`, `state/claims.py` beyond four heads, `state/minting.py`, `state/runs.py`,
  `gates/jobs.py` beyond `attach`'s head, `state/verdicts.py`, `gates/treejob.py`: other areas'.
  One fact from `SPEC/topics/run-lock.md` bears on this area and I did not check it in code: the
  run lock is scoped to the repository and the branch a run writes, "so a standalone `story` run
  and its wave exclude each other" — two runs that deliver to the integration branch in one clone
  are refused today.
- `workflows/story.js` beyond the first ninety lines of its hand-written part (enough to see that
  a child runs no survey and no checkpoint); the other workflow scripts beyond a search.
- The documentation under `next/docs`, the unit tests beyond three test bodies in
  `tests/unit/test_gate_plan_schedule.py`, the proofs' scripts beyond grep lines.
- `SPEC/retired.toml`, `SPEC/decisions*.md`.

Could not find:
- Any place in the product code that enforces or names the workflow tool's cap of sixteen agents
  at once. `runStories` starts up to `min(fit, stories_per_run)` children in one `parallel()`.
- Any key of a story file that names the modules or files the story will write.
- Any reader of the plan closure's `digest` key other than the writer.

Inferred, not confirmed (no test run, no code run):
- That a wave closure first exists at the wave's first checkpoint or first gate round (1.2).
- That with the shipped defaults the agent budget (21) binds a first batch before the 24 (1.3).
- That after `move_stories` the fresh layout can differ from the stored map while the following
  wave has not begun (the unplaced stories are numbered after the highest fixed wave), so
  `P-WAVES:stale` could be raised until `plan schedule` runs again. The one test of moves
  (`test_p4_move_stories`) measures after two moves that leave both sides equal.
- That `_following_wave` builds `W-100` for a move out of `W-99` without passing `_bump`'s cap.
- The two cases at the end of 1.11: a dependent of a descoped story is built in its wave, and a
  story moved by `--settle` can share the following wave with a story that depends on it
  (`gate_wave._dependency_map` looks at the members of the one wave only, and the wave survey
  reads the stored map). What I read for certain is that no function on the wave run's path asks
  `depends_on`.
- That `gate_release._rotation`, which passes the cycle id where the wave id goes, gets an empty
  sample from `schedule.wave_scenarios` (the assignment's keys are wave ids), while
  `SPEC/workflows/verify.md` says every passed round of the release gate "evaluates the whole
  rotation sample again". I did not follow this further; it belongs to the gates' reader, and it
  matters to seam E because the release sample is defined through the wave reader.
These are observations about 1.0 as read. None is a proposal to change 1.0.


## 5. Questions for the designer

5.1 **Is a partition stored at all in 1.1?** Seam B's two ways. If a view is kept for a person
(the lead's recommendation on the owner's question 2), is it stored and frozen at the schedule, or
computed on request; is it layered with a size limit or by dependency depth alone; and does
`P-SCEN` stay on that view?

5.2 **What is a batch, in stories?** The owner's sixteen is the tool's cap on agents running at
once, children included. How many agents one story child runs at once decides how many stories
that is; I did not read `story.js` past its start, so I cannot say. Is the batch a count of
stories (how many), or does the lead count agents; and does the loop's capacity rule replace
`limits.stories_per_wave_run`, or stand beside it?

5.3 **How are the readiness chores ordered without waves?** An implied rule in the frontier
(seam D), or declared `depends_on` that the plan gate then requires of every story? The first
keeps today's plans valid; the second changes what the story-writer writes and what
`review-stories.md` says ("no story owes a declared dependency on one").

5.4 **What happens to a cycle planned under 1.0 that is open when 1.1 is installed?** Its plan
passed a review that allowed order by wave alone (2.3). Keep its stored waves as implied order,
re-review the plan under the new rule, or require a new plan run before the first rolling
admission?

5.5 **Does the plan review check every unordered pair?** Under rolling, any two stories neither
of which depends on the other may be in flight together. The reviewer's work grows from "within a
wave" to "across the plan". Is that the rule, and what does the reviewer receive to make it
checkable (the view's layers, the chains, a list of unordered pairs)?

5.6 **What does a dependent of a descoped or permanently blocked story do?** In 1.0 the wave
closes without the descoped story and the next wave, with the dependents, starts: a wave run asks
no dependency (1.11), and the plan gate's `P-GRAPH:dangling` does not look at descopes (a descoped
story of the cycle is still one of the cycle's ids). Under a frontier that asks `story_done` the
dependents are never ready unless "descoped" counts as met or the plan is amended. Which, and who
is told? Counting a descope as met keeps 1.0's behaviour; refusing it is stricter than 1.0 and
needs a named state so the loop does not wait without end (2.5).

5.7 **Where does the witness of the schedule live once `waves` is not it?** (2.4, seam B.) What
does `baseline_check` read, and what does a plan run in the middle of a cycle renew?

5.8 **Who allocates the id of an integration measure, and when?** (Seam J.) Before the batch
starts, when the first landing arrives, or when the measure is asked? It must be atomic across
batches, sessions and clones, and it becomes the subject of the seed, the rounds, the verdict, the
evidence, the fix stories' origin and the hand-commit span.

5.9 **Which stories belong to one measure?** "After each batch of landings": the stories landed
since the last measure, whatever batch started them? A story landed while a measure runs — in the
running measure's span or the next one's? In 1.0 the gate's worker holds the local delivery lock
so a delivery cannot interleave with a measurement (`SPEC/commands/gate-wave.md`); the span must
be cut under the same lock.

5.10 **The order of admission when more stories are ready than capacity holds.** Priority class
then natural id as in `layer` (2.7)? Do fix stories of a red measure go before planned stories?
Is there any fairness for a low-priority story that is always ready and never first?

5.11 **The estimate and the `plan` stop.** (Seam F.) Is "3 a wave" kept on the view's layers,
counted per expected measure, or dropped, and is `stops.plan_ceiling_agents` to stay comparable
with 1.0's figures?

5.12 **The owner's question 3, as it lands here.** If a red measure stops only the admissions
that depend on what is red (the lead's recommendation), what is "depends on what is red": the
stories of the red measure's span and everything downstream of them by `depends_on`? A story with
no declared dependency on them is cut from a head that holds the red code all the same (2.17).

5.13 **Does the word `wave` stay a workflow, a gate and a perimeter name?** The perimeter `wave`
(reach `unit, integration`), the gate name `wave` (one of eleven), the command `vsdd gate wave`,
the decision ids `finding.<W>` and the evidence layout are read far outside this area. Renaming
them is a wide change; keeping the names for a unit that is no longer a planned wave is a choice
to make on purpose.
