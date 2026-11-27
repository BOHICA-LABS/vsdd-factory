# Wave 3: units, the fence, the needs and the findings

The third wave of `../ORDER.md`, in the detail its builders and its landings need. Started by the
orchestrating session on 2026-11-27 for the planners (section 1 is its text, kept); rewritten at the
planning close of wave 3, the same day, from the twenty plans, the five group reviews and
`REVIEW-cross-groups.md`. One line per finding is in `RESOLUTIONS.md`, with the lists the
orchestrating session acts on: what is its own to do, the spec pass, the probes owed (round 10) and
the questions for the user. Corrected the same day, after the close, for the two answers of
decision D41 that change what a plan builds (section 9.7). Paths are abbreviated as in `../ORDER.md` (`SP` = `rewrite/spec`; `X` =
`T/cross`; `FR` = `S/surveys`; `WT` = `S/worktrees.py`; `GR`, `GS` = `G/gate_{release,sweep}.py`;
`AF` = `T/lint/test_agent_files.py`); `paths.txt` has them in full and is the one home of who owns
what.

The group records are `RESOLUTIONS-{state,gates,rules,workflows,skills}.md`. The plans cite them as
`RS`, `RG3`, `RES` and `RW`; the three skills plans cite the skills record as `RS` too, and this
file calls it `RK`. The full text and the worked examples of a promise stay in the group record a
row of section 6 names, and a builder reads that passage with its plan. Where a group record and
this file differ, this file holds. Where a plan cites "`ORDER.md` 1", "2", "6.1", "6.4", "6.5",
"7", "8", "9" or "10", it means this file; the master is `../ORDER.md`.

**The base.** Every plan was written against trunk `8e1bbf81`; the trunk is now `07ee87cc`. It
holds the complete slice and, of the widening, seam 1, `init-detect`, `records-locks`, `catalogue`,
`session-rules`, `walls-write`, `registers-spikes`, `registers-ideas` and seam 2. Of wave 1,
`auto-allow` is closed and `gate-guard` is in a fifth, narrow round (the names `tool_call`,
`carries` and `HUMAN_ONLY` do not change); `cycles`, `ci`, `export`, `observe` and `preview` are in
a last fix round; `walls-read` is being built. Of wave 2, `delivery-pr`, `hook-core`, `config-set`
and `team-core` are being built and the other 25 units are not cut. Seam 3 (four tests that fail
only under this machine's load; tests only) is being built and is not this wave's. A wave 3 plan
stays written against the promise of a unit that has not landed; the orchestrating session corrects
it for what that unit built when it cuts the wave 3 unit. No plan waits for code.

**What the close changed.** `survey-build` is cut in two: it keeps the frames, the units, the
verdict and the routes, and a twenty-first unit, `survey-upkeep`, cut After it, holds the hotfix
opening, adoption, spike worktrees, the late baseline measurements, the repairs, and the rows that
no plan had built (a scan's and a spike's stage, the ingest packet). No seam is needed. Eleven
units wait for another unit of the wave (section 6.3); the longest chain inside the wave is
`prelude`, `survey-build`, `flags-story`, `flags-plan`.

## 1. What the planners plan against

- **The code** is the trunk commit the launch names. It holds the thin slice, complete (the first real
  story run passed at both tiers on 2026-11-26 and its fix rounds are in), and what has landed of the
  widening: seam 1, `init-detect`, `records-locks`, `catalogue`, `session-rules`, `walls-write`,
  `registers-spikes`, `registers-ideas` and seam 2 of wave 2. No stack stands above the trunk: since the
  hold ended, a closed unit is replayed onto the trunk, checked in full and landed at once.
- **The rest of wave 1** (`gate-guard`, `auto-allow`, `walls-read`, `cycles`, `observe`, `export`,
  `preview`, `ci`) is built or in its last round in a worktree and is not on the trunk. Plan against its
  plan (`../wave-1/<key>.md`, section 3) and `../wave-1/ORDER.md` sections 6 and 9. What the built units
  of wave 1 handed on after their plans were closed is in `../wave-1/LAUNCH-NOTES.md` and in
  `../wave-2/LAUNCH-NOTES.md`, the section "From the builds of wave 1 and the first real run".
- **Wave 2** is being built while wave 3 is planned; of its 29 units only seam 2 is on the trunk. What
  each provides is a promise: `../wave-2/ORDER.md` sections 6 (promises P1 to P30 and P-READY, rows R1
  to R8), 8 (the stack, and the files two units change, in order) and 9 ("Handed to wave 3 and later"),
  and section 3 of its plan `../wave-2/<key>.md`. A wave 3 plan codes against those promises, says which
  one it planned against, lists it under needs, and is corrected for what the unit built before its own
  unit is cut.
- **The findings** a unit takes are its entries of `rewrite/findings/triage/widen-wave3.json`.
- **The fence.** The slice is complete, so the fence of waves 1 and 2 is lifted for the units that own
  those files in this wave: `prelude` the hand-written `workflow-lib/prelude.js`; `story-rest`
  `WF/story.js` and `TW/story*`; each `wf-*` unit its own workflow file and its tests. Still fenced:
  `E/` (the driver, the probe and the fixtures of the real story run, which `e2e-story` and `e2e-smoke`
  take in wave 4). The test project builders keep the rule of `../SHARED-FILES.md` (edited by their owner
  only; a unit builds its own on top). A unit that needs a fenced file changed says in its plan what the
  owner must change, and plans the loud refusal, with its test, that it gives when it meets the case
  meanwhile.
- **The story-path rule from this wave on.** Story-path code is what the story run uses
  (`../SHARED-FILES.md` lists it). The first real run has passed, so the unit that owns such code may
  rewrite it. Three things hold:
  1. A plan lists every statement of story-path code it changes, by file and statement, with the
     story-path test that holds it and passes at the base (section 2 of the plan). The close gathers
     them into this file.
  2. Two units of the wave never change the same statement. Where two change the same file, the plans
     say which is second, and it is cut After the first.
  3. A unit that changes story-path code, a rule, a workflow script or an agent file is run through
     the real story run from its own worktree before it lands (`../ORCHESTRATION.md` 5.3; the
     orchestrating session makes the run). A change that breaks the run is a blocker of the unit.
- **Decisions and platform facts since wave 2 was planned.** D40 (`rewrite/spec/decisions-later-2.md`:
  the user's answers to the 23 questions of wave 2's planning; `spike-walled` is its answer 11). Probe
  round 9 is platform items 84 to 99 (`rewrite/spec/topics/platform-proven-7.md`); where a plan would
  rest on platform behaviour nobody has shown, it says so under open questions as a probe, with what a
  yes and a no change. What the first real runs showed is in the ledger as `E2RUN-1` to `E2RUN-9`: among
  them, a step whose shell does not find `vsdd` ends `blocked`, kind `environment` (`E2RUN-3`), and the
  hook runner puts the plugin's `bin/` first on the path of a `vsdd` call (`E2RUN-9`, built by
  `hook-core`).
- **How units are built here,** which a plan must fit: each in its own git worktree, by a Sonnet builder
  that has only the plan and the files it cites. The machine builds about ten units at once and a
  whole-suite run takes about an hour, so section 7 of a plan names the unit's own test files for the
  builder to run while it works. Cross tests go under `next/tests/cross/` and first run when both units
  are on the trunk. A hook-runner test that is about no rule passes `entries=()`. No builder and no test
  starts a real `claude` session: a stand-in is used, and the orchestrating session makes the real runs.
  The rules of `../wave-2/ORDER.md` section 7 hold for wave 3.

### 1.1 The story-path statements of the wave (rule 1)

Every statement of story-path code a plan changes, with the story-path test that holds it: the test
passes at the base and is not edited by the unit. Additions (a new function, a keyword whose default
is today's behaviour, an insertion under a new condition) are listed where they share a file with
another unit's change, because rule 2 orders by file. Where a unit also edits a test of the
statement, the test named here is one it leaves alone.

| Unit | File | Statement | Held by, unchanged |
|---|---|---|---|
| `survey-build` | `S/survey.py` | `run_survey`: everything below `survey-plan`'s `FRAMES` branch goes, with `_BUILT_WORKFLOW`, `_decision_refusal`, `_success` | `U/test_story_ready.py`; `survey-story`'s tests. Its own `st::same_as_base` types the base's keys and values |
| `survey-build` | `S/checkpoint.py` | `run_checkpoint` likewise; `_status` gains the `needs_human` branch | `U/test_story_ready.py`; `TH/test_step_results.py` |
| `survey-build` | `S/preconditions.py` | `check`: the `story` rows come from `ROWS` | `U/test_preconditions.py` |
| `survey-build` | `S/route.py` | `next_step`: `len(cycles) != 1` and `survey-story`'s kind test become `routes.second_cycle`; the last `return _guard()` becomes `routes.tail_rows(...)`; a wave's own open decision answers before row 16 | `U/test_route.py` but `test_unbuilt_state_is_loud`; `survey-story`'s route tests |
| `survey-build` | `S/admission.py` | `admit`: `target_head(root, config)` becomes `target_of(root, config, cycle_read(root, cycle))` | `U/test_admission.py` |
| `survey-build` | `S/story_unit.py` | `UNIT_DECISION_KINDS` gains `merge`; the cells `deferred`, `open_pr` and `blocked` of `build`'s literal | `U/test_story_unit.py`; `U/test_story_ready.py` |
| `survey-build` | `S/unit_outcome.py` | `_decision`: the inline `mapped` becomes `VERDICT_ROWS`; a `merge` branch | `U/test_unit_outcome.py`, from a base that holds seam 3 (`test_failed_runs_reset_by_progress_and_settlement` is seam 3's) |
| `survey-build` | `S/worktrees.py` | `unit_tree`: `missing` only for a workflow with no frame; `remove_story`: `--force` only with `force=True` | `TH/test_step_results.py`; `U/test_worktrees.py` but `test_unit_tree_story_and_unbuilt` |
| `survey-upkeep` | `S/remeasure.py` | `_unrestorable_red`: the red gate's answer measured `at` the entry's commit | `U/test_story_ready.py`; `U/test_remeasure.py` but `test_red_at_earlier_commit_is_unrestorable` |
| `survey-upkeep` | `FR/units.py` (`survey-build`'s) | Added before `admit` in `admit_units`: the adoption call | `survey-build`'s `un::readmit` |
| `team-sync` | `S/gitrun.py` | `git`: `text=True` becomes `encoding="utf-8", errors="surrogateescape"` | `U/test_state_commits.py::test_flush` |
| `team-sync` | `S/commits.py` | `flush`: the return passes `paths=paths`; `_push`: the last `refused` ends as M-SOLO; `push`: `team-core`'s hunk H becomes the sync's outcome | `U/test_state_commits.py::test_flush`; `U/test_records_locks_push.py` |
| `team-sync` | `S/store.py` | `_encoded`: both `.encode("utf-8")` become `.encode("utf-8", "backslashreplace")` (section 9.1) | `U/test_state_store.py` |
| `team-sync` | `G/jobs.py` | Added: `JobSpec.self_collect`, branches in `_spawn_worker` and `worker_main` | `U/test_jobs.py`, from a base that holds seam 3 |
| `flags-story` | `S/verdicts.py` | The store-reading call of `_rebuild` passes `extra=` for the `story` perimeter alone | `U/test_verdicts.py`; `T/conformance/`; `T/lint/test_story_workflow.py` |
| `flags-story` | `G/gatelib.py`, `G/jobs.py`, `G/env.py`, `S/story_unit.py` | Added, under `if flags is not None` or as a statement of its own | Each module's tests; the real story run |
| `gate-release` | `G/gatelib.py` (only if the reader lies there), `G/baseline.py` | One condition in the green gate's baseline take; `PartRow.story_gate` | `baseline`'s `grn::takes_at_base`, `grn::no_baseline_unchanged` |
| `delivery-governed` | `D/deliver.py` | `_after_run`: the five row-11 statements become `governed.measure` and two returns; `_remembered` gains `extra` | `U/test_delivery_local.py`; `U/test_delivery_cmd.py::{test_cli_merges_and_prints_every_field,test_launch_sh_cli_merges,test_every_outcome_is_recorded_in_closure}`; `U/test_e2e_fixture.py::test_story_touches_nothing_delivery_refuses` |
| `delivery-governed` | `D/checks.py` | `needs_person`, `needs_person_refusal`, `_first_match` and `import re` removed | `U/test_delivery_local.py` (`U/test_delivery_checks.py::test_needs_person_three_kinds_refuse` is edited) |
| `delivery-governed` | `D/pr.py` | h1, h2, h3; h3 is the call of `governed.remote_target`, which makes the one push of a hotfix branch (9.7) | `delivery-pr`'s `pr` tests but `tf::refusals` |
| `delivery-governed` | `S/runs.py` | `run_set`: the keyword `cycle=None` | `U/test_state_runs.py` |
| `rules-bash` | `R/merge_guard.py` | Six statements: the two ifs of `_segment`, the if of `_is_gh_pr_merge`, three message literals, each through `host.MERGE_ARGV` | `TH/test_merge_guard.py::test_case_table` |
| `origin-verdict` | `H/registry.py` | `EVENTS` gains the `PostToolUse` row; the rule row directly above `step-results` | `T/lint/test_hooks_wiring.py::test_current_and_drift` (`test_shape`'s `expected` is edited); `TH/test_runner.py` |
| `origin-verdict` | `H/model.py`, `H/caller.py` | `__all__` gains two names; added `self.origin`; `write_marker` writes `origin` | `TH/test_ctx.py`; `TH/test_caller.py` |
| `prelude` | `workflow-lib/prelude.js` | `emptyOf`'s `out[key]`; `relay`'s last two sentences; `runSpike`'s `First run:` line and label; `gated`'s `gs`, `ok`, the `return r` test, `why`, `note`; `converge`'s `c.arbitrate` and `c.fix` calls and the claim's returns; `CLOSE_RESERVE`, `runStories`, `holdoutFindings` | `TW/story.test.mjs` and `TW/universal.test.mjs`, as its section 2 names them |
| `prelude` | `WF/story.js` (H10) | The declarations of `notOnPath` and `NOT_ON_PATH_SUMMARY` removed | `RW` P5's three tests of `TW/story.test.mjs` |
| `prelude` | `S/survey.py` (H6) | `_empty`: `"config": {}` becomes `_empty_config()` | `U/test_survey.py::{test_survey_without_marker_takes_nothing,test_survey_story_ready}` |
| `prelude` | `P/agents/clerk.md` (H3) | One Rules bullet | `AF`'s clerk test, with H4 |
| `story-rest` | `WF/story.js` | S1 (the `awaiting_merge` return), S2 (the repair's `gated` call), S4 (`converge` gains `direct`), S5 and S6 (`flagItems` in the prompt and in `coverage_missing`). S3 is struck (section 9.5) | `TW/story.test.mjs`, the tests its section 2 names |

**No statement is changed by two plans.** Each file two units change has its order in section 8.

**Sanctioned edits in another unit's test file** are `hunk` lines of `paths.txt`, each with its
reason in the unit's plan, section 2: `survey-build` (four tests of `U/test_{survey,survey_decisions,
worktrees,route}.py`), `survey-upkeep` (one of `U/test_remeasure.py`), `team-sync` (`team-core`'s
`c:push_team`, `survey-plan`'s T19, `X/test_team_core__survey_plan.py`, `doctor`'s `tp:team`,
`U/test_init_detect_checks.py`, `U/test_policy.py`, `T/lint/test_ci_workflow.py`), `delivery-governed`
(`U/test_delivery_checks.py`, `delivery-pr`'s `tf::refusals`), `rules-bash` (`rules-secrets`' T11
rows, `U/test_delivery_pr_host.py`, `auto-allow`'s case table, `TestOtherRow` of
`U/test_policy.py`: 9.7), `origin-verdict`
(`T/lint/test_hooks_wiring.py`, `U/test_state_callers.py`), `spike-walled`
(`U/test_registers_spikes_open.py`, `TH/test_spike_bounds_seam.py`), `prelude` (H1, H2, H4, H9),
`story-rest` (one test of `TW/story.test.mjs`, its own file now), `flags-plan` (`gate-plan`'s
`metrics` key sets, `config-set`'s `KT::test_leaf_table`).

**The real story run of rule 3** is owed by every unit of the table and by `spike-walled` and the
four other `wf-*` units, each of which changes a rule or adds a workflow script. Not by
`gate-sweep`, `team-harness`, `flags-plan` and the three skills units. Before `rules-bash` is run
through it, the two conditions of section 9.2 are met.

## 2. The units

Twenty-one units: the twenty of `../ORDER.md` and `survey-upkeep`. "After" names what must be on the
trunk before the unit is cut: first the units of earlier waves, then, after the semicolon, the units
of this wave. A unit of wave 1 is named only where the master row has it; all of wave 1 lands
before any unit of this wave is cut.

| Key | Packages | Builds | Owns (in full: `paths.txt`) | After (earlier waves; inside the wave) |
|---|---|---|---|---|
| `prelude` | B4a, B5 | The typed `survey.config` and the empty object a schema; `gated()` with `each`; `direct` after a cap; the relay text; `runSpike` in its named form and with the step-key label; `walled()` and `c.holder` in `converge`; `notOnPath`; the universal profile, tests 1 to 13 on every shipped script; `CLOSE_RESERVE`; three rows of `step-methods.toml` | The hand-written `workflow-lib/prelude.js`, `TW/{harness,universal.test,prelude.test}.mjs`, the toy, `tools/build.py`; hunks H1 to H10 | `origin-manifest`, `config-set`, `survey-plan`, `schemas`, `gate-plan`, `agents-support`, `lint`; - |
| `survey-build` | S3 | The story as a frame; the frames `wave`, `verify`, `release`, `maintain`; units under a parent run; the tool's verdict in every close and the stages it judges; holdout evaluations; `merge` decisions, descoping; a hotfix cycle's target; route rows 5, 17 to 19 | `FR/{story,wave,verify,release,maintain,units}.py`, `FR/row_{units,packets,stages}.py`; the statements of 1.1 | `survey-plan`, `survey-story`, `verdicts-rest`, `gate-wave`; `prelude` |
| `survey-upkeep` | S3 | The hotfix opening; adoption and the `conflict` unit; `create_spike`, spike retention; the late baseline measurements; status `proven`; two repairs; the stage of a scan and of a spike run with no step record; the ingest packet's rows | `S/{adoption,status_survey_build}.py`, `FR/row_{baseline,spikes,conflict,scan,ingest_packet}.py`; hunks | `baseline`, `delivery-pr`, `team-core`, `status`; `survey-build` |
| `team-sync` | M1, M6 | `vsdd sync` and `sync.sync`; the flush's path filter and team part; the network form and one decoding mode of the git helper, with the store's write side; clone records; `JobSpec.self_collect`; the sync in every survey and checkpoint; the team lines of `status` and `doctor`; the git facts as tests, with the CI job `git-floor` | `S/{sync,sync_combine,sync_push,cmd_sync,status_team,gitrun,commits}.py`, `FR/row_team_sync.py`, `V/doctor/checks_team.py`, `T/gitfloor/` | `team-core`, `status`, `survey-plan`, `jobs-rest`, `doctor`; - |
| `team-harness` | M5 | The two-clone harness, its remote, clock and wrappers; the CI job `team` | `T/team/`, `T/lint/test_team_harness_ci.py` | `team-core`, `delivery-pr`, `config-set`; `team-sync` |
| `flags-story` | F2 | The nine story checks in the red gate, the re-freeze and the green gate; F-KEY in every job's environment and `env start`; F-ITEMS in the verdict, the unit and the green result; `secrets` reading `flags.key_env` | `V/flags/story_checks.py`; hunks | `flags-core`, `baseline`, `rules-secrets`, `verdicts-rest`, `jobs-rest`; `survey-build`, `team-sync`, `rules-bash`, `gate-release` |
| `flags-plan` | F5, F1 | F-CHOICE in `gate spec`; F-RECORD's plan part, F-REQUIRE and F-READY in `gate plan`; F-FILL as a survey row; the flag lines of `status`; `config set flags.<key>`; the scanner at a commit | `V/flags/{plan_checks,fill}.py`, `FR/row_flags_fill.py`, `S/status_flags.py`; hunks | `flags-core`, `gate-plan`, `survey-plan`, `status`; `flags-story`, `team-sync` |
| `gate-release` | G6b | `vsdd gate release` as one job over its row table; the rounds of the `release` perimeter; `standing`; the baseline's `mutation` part | `G/{gate_release,cmd_gate_release}.py`, nine modules of `G/checks/` | `gate-wave`, `wave-checks`, `baseline`, `verdicts-rest`, `config-set`; - |
| `gate-sweep` | G7 | `vsdd gate sweep` over six checks; `sweep_data`, `drop_run` | `G/{gate_sweep,cmd_gate_sweep}.py`, `G/sweeps/` | `gate-wave`, `schemas`, `gate-plan`, `wave-checks`, `config-set`; `gate-release` |
| `delivery-governed` | G4b | The need a delivery measures and waits on; the closure's `delivery` keys; dependencies; `close_pull`; the one push that creates a hotfix branch on the remote (9.7); `vsdd story new-fix` | `D/{governed,dependencies,newfix,cmd_story_new_fix,deliver,checks,pr,__init__}.py` | `delivery-pr`, `gate-wave`, `verdicts-rest`, `team-core`, `schemas`; - |
| `rules-bash` | H2 | The rules `bash-destructive` and `bash-git`; the command families; the hunks of `merge-guard`, `secrets`, `auto-allow` and the host module; the cell `commands` of the wall row `other` (9.7) | `H/families.py`, `R/{bash_git,bash_destructive}.py`, two case tables | `rules-order`, `delivery-pr`, `rules-secrets`, `config-set`, `spike-bounds`; - |
| `origin-verdict` | P4 | The `PostToolUse` wire for `Workflow`; the rule `script-origin`; the launch record; `origin` in the hook context and the caller marker; the list of run commands with its lint | `H/{origin,launches}.py`, `R/script_origin.py`, the schema `workflow-launch` | `origin-manifest`, `hook-core`, `rules-order`, `schemas`, `config-set`; - |
| `spike-walled` | S6, H8, C2 | The walled spike: the entry's second place, the sealed reply, the kept worktree denied to callers denied `holdout`, the cached finding; the attached runner of a named spike | Six test files; hunks in `S/{spikes,artifacts}.py`, `R/spike_bounds.py`, three policy tables | `spike-bounds`, `registers-spikes`, `catalogue`, `walls-read`, `flags-core`; - |
| `story-rest` | W2 | `ci_failed` and `awaiting_merge` as the widened tool answers them; a re-freeze after a repair; a step's spike served; `direct`; the flag items | `WF/story.js`, `TW/story*`, `T/lint/test_story_workflow.py` | `delivery-pr`, `spike-bounds`, `agents-analysis`; `prelude` |
| `wf-spike-discover` | W1, W10 | `spike.js`, `discover.js` | Their workflow files | `survey-plan`, `spike-bounds`, the agents; `prelude`, `spike-walled` |
| `wf-spec` | W4 | `spec.js`; `metrics.items` of `gate spec` | Its workflow files | `survey-plan`, `gate-plan`, the agents, `verdicts-rest`, `rules-order`; `prelude` |
| `wf-plan` | W5 | `plan.js` | Its workflow files | `survey-plan`, `gate-plan`, the agents, `schemas`; `prelude` |
| `wf-ingest` | W9 | `ingest.js` | Its workflow files | `survey-plan`, `baseline`, the agents, `schemas`; `prelude` |
| `skills-control` | K1 | `status`, `setup`, `decide`, `drive` | Four skill folders | `status`, `doctor`, `importer`, `gate-guard`, `rules-order`, `agents-architect`, `team-core`, `lint`; - |
| `skills-authoring` | K2 | `brief`, `author`, `review`, `defer` | Four skill folders | The agents, `registers-ideas`, `verdicts-rest`, `survey-plan`, `status`; - |
| `skills-tools` | K3b | `research`, `retro`, `observe`, `export-pdf` | Four skill folders | `agents-analysis`, `observe`, `export`, `lint`; - |

**Units kept whole,** though each carries more than one package or more than one command.
`delivery-governed`: a cut between governed delivery and `story new-fix` would put a second story
run and a second review on one command, and every unit of wave 4 that waits for that command also
waits for the governed half. `wf-spike-discover`: two scripts in one pair of harness files and one
corpus block. `prelude`: two packages in one set of hand-written files, which no second unit may
edit. `team-sync`: M6's status lines are rows over M1's code.

## 3. Seam 4

None. Every mechanical change that more than one unit needs has one owner inside the wave, and the
units that need it are cut After that owner: `prelude` (the typed survey config, the harness, the
canned surveys), `team-sync` (the decoding in `gitrun` and `store`), `gate-release` (the keywords
of `command_row`). The cross-test environment is a rule (6.4), not code below the units.

## 4. Planning groups

| Group | Units | Its record |
|---|---|---|
| State | `survey-build`, `team-sync`, `flags-plan`, `flags-story`; `survey-upkeep` by the close | `REVIEW-state.md`, `RESOLUTIONS-state.md` (`RS`) |
| Gates | `gate-release`, `gate-sweep`, `delivery-governed`, `team-harness` | `REVIEW-gates.md`, `RESOLUTIONS-gates.md` (`RG3`) |
| Rules | `rules-bash`, `origin-verdict`, `spike-walled` | `REVIEW-rules.md`, `RESOLUTIONS-rules.md` (`RES`) |
| Workflows | `prelude`, `story-rest`, `wf-spike-discover`, `wf-spec`, `wf-plan`, `wf-ingest` | `REVIEW-workflows.md`, `RESOLUTIONS-workflows.md` (`RW`) |
| Skills | `skills-control`, `skills-authoring`, `skills-tools` | `REVIEW-skills.md`, `RESOLUTIONS-skills.md` (`RK`; its frame is section 10) |

Across the groups: `REVIEW-cross-groups.md`, `RESOLUTIONS.md`.

## 5. Findings: one unit each

A unit's ledger findings are its entries of `rewrite/findings/triage/widen-wave3.json`; a plan's
section 6 takes them from there. The file holds one unit an id; where a finding is built in parts by
two units, the second records its part in its own outcome file. Changed at the close, for the
orchestrating session to write into the triage file:

| Finding | Unit in the triage | Also |
|---|---|---|
| `P3REQ-12`, `P3REQ-04`, `S4B-survey-2-1`, `D33-26` | `survey-upkeep` (were `survey-build`) | `survey-build` keeps `P3OPS-07`, `P3REQ-07`, `AU-S2-07` |
| `P3REQ-09` | `spike-walled`, parts 2 to 4 | `prelude` records part 5 with the step label; the finding is whole when both have landed |
| `AU-S2-01` | `story-rest`, parts 1 to 4 | `wf-spec` and `wf-plan` each record "part 5 built for `story-rest`" for their workflow file; `wave.md`, `verify.md`, `feature.md` go to their units of wave 4 |
| `d33-fix-2-C2-3` | `team-sync`, parts 1 and 3 | `team-harness` records part 4, the sentence of `proof-team.md` |
| `P3OPS-14` | `story-rest` | Nothing of part 5 is built in wave 3 (9.5): `left-for-builder` for `close-out` |
| `WR-init-detect-F1-1` (new entry) | `team-sync`: `fixed`, both sides (9.1) | - |
| `WB-auto-allow-6` (new entry) | `skills-control`: `fixed` | - |
| `WR-export-16` (new entry) | `skills-tools`: K3b's sentence; `left-for-builder` | T5's grammar: a stated limit of 1.0, `close-out` |
| `WB-export-1` (new entry) | `skills-authoring`: `fixed` for K2 | - |
| `WB-walls-write-4` | `status` (wave 2) keeps part 1 | `skills-authoring` records "K2 part built: h4" |
| `P9A-3c` (new entry; the ledger has it open under K1) | `skills-control`: `fixed` | - |
| `P9A-3b` | `origin-verdict`, nothing built | The remainder is P2's: `origin-refusals` (4) |
| `WR-registers-spikes-14`, `-F1-1` | `spike-bounds` (wave 2), with the step-key admission of 9.3 | `prelude` holds the label; `spike-walled` names the limit |

Findings the plans write that have no ledger id are cited by their labels and entered by the
builders in `extra-widen-<key>.json`: `RB-1` to `RB-6` (`rules-bash`), `OV-1` to `OV-6`
(`origin-verdict`), `SW-2`, `SW-3`, `SW-5`, `SW-6` (`spike-walled`), `SB-F1` to `SB-F10`
(`survey-build`, `survey-upkeep`), `TS-1` to `TS-5` (`team-sync`), `FP-1` to `FP-6`, `FS-1`, `FS-2`
(the flag units), `GR-1` to `GR-8`, `GS-1` to `GS-6`, `G4B-1` to `G4B-8` (the gates group; the
texts of the `G4B` findings are 9.8, and RB-6's is 9.7), `SR-1`,
`SR-3`, `SR-4`, `WSD-2` to `WSD-5`, `WS-1`, `WS-3` to `WS-5`, `WP-2`, `WP-3`, `WI-1`, `WI-2`, `WI-4`,
the prelude's F1 to F6 (the workflows group), `SC-1` to `SC-6`, `SA-1` to `SA-4`, `ST-1` to `ST-3`
(the skills group). Taken inside the wave and no longer findings: SR-2, WP-1, WI-3 (`prelude`, `RW`
P8); WP-4, WI-5 (`RW` P5); WS-2 (`wf-spec` H1); SW-1 (`prelude`'s label); WSD-1 and SW-4, one
defect (`spike-walled` D10); WSD-4 and WI-1 (`survey-upkeep` 3.8); ST-4 (handed to `lint`, 9.5).

## 6. Needs inside the wave

Units built at the same time cannot see each other's code (`../ORDER.md` 6). Every need below is
stated in the consumer's plan and in the provider's; where the words differ, these hold. The
consumer codes against the signature, stands it in only in its own tests, imports the provider
inside the function that calls it, and writes the cross test `X/test_<provider>__<consumer>.py`,
which first runs when both units are on the trunk.

### 6.1 Promises

| # | Provider | Consumer | The promise | Cross test (the consumer writes it) |
|---|---|---|---|---|
| 1 | `survey-build` | `team-sync`, `flags-plan`, every later row | `RS` P1: `survey story` runs `FR`'s `survey` table and `checkpoint story` its `checkpoint` table, so `FR.Row("survey", "marker", "team_sync", fn)` and `FR.Row("survey", "settle", "flags_fill", step)` run for `story`. Until it lands a story survey on a team clone starts with no fetch, and another workflow's survey fills the flag table | `X/test_survey_build__team_sync.py`; `X/test_survey_build__flags_plan.py` |
| 2 | `gate-release` | `survey-build` | `RS` P2, `RG3` Q1, Q3, Q4: `GR.standing(project, cycle, *, head="") -> dict`, which runs no project command and never raises: `{ok, error, cycle, sha, base, route, required, checks: {check: "passed" \| "failed" \| "due" \| "not due"}, out_of_date, complete, proven: [ids], flaky}`; `GR.review_rounds(project, subject) -> list[dict]`, each `{run, round, sha, passed, findings, needs, batches, holdout, proven}`, `[]` without the closure, the subject `""`; `GR.required(route) -> tuple[str, ...]`; `GR.reviews(route) -> frozenset[str]`, a subset of `security`, `ui`, `scenarios`; `GR.ROUTES`; `GR.DESIGN_CHECKS = ("baseline", "formal", "perf", "ui", "flags")`; the evidence subjects `<cycle>` and `<cycle>.<check>` | `X/test_gate_release__survey_build.py` |
| 3 | `survey-build` | `gate-release` | `RG3` Q2, Q3: `worktrees.target_of(root, config, cycle: dict) -> tuple[str, str]`, for a hotfix cycle `hotfix/<version>` and its head, made at the tag when absent, else `target_head`'s answer; `WorktreeError`. `surveys.verify.required_checks(route, kind, first_release) -> Required(checks)`: `security`, `ui-review` and `scenarios` are in `checks` exactly when `security`, `ui` and `scenarios` are in `GR.reviews(route)`. The cross test opens its hotfix cycle with `cycles.cycle_open(root, ..., id="hotfix-<v>", baseline=<tag>)` (`survey-build` D3); the real `survey feature --severity critical` replaces that once `survey-upkeep` has landed | `X/test_survey_build__gate_release.py` |
| 4 | `delivery-governed` | `survey-build`, `story-rest` | `RS` P3, `RG3` Q7 to Q9, `RW` S8. A wait leaves in the story closure's `delivery`, by one `closure_update`: `state` `awaiting_merge`; `needs_person` (`configured`, `protected_path` or `dependency`); `detail`; `run`; `at`; `head`; `patch_id` (or `""`); `dependencies`; `pr`. `story deliver` then answers `ok: true`, exit 0, `pr` the link or `""`; no `refused` carries `needs_person`. `governed.close_pull(root, cycle, story) -> {ok, state, pr, error}`, never raising: `closed`, `none`, `already` with `ok` true; `kept`, `failed` with `ok` false. `runs.run_set(project, run_id, *, agents=None, amendment=None, request=None, cycle=None) -> dict` | `X/test_delivery_governed__survey_build.py`; `X/test_delivery_governed__story_rest.py` |
| 5 | `survey-build` | `delivery-governed` | `RG3` Q7: when the last `delivery.state` is `awaiting_merge` and no `merge.<story>` was approved after `delivery.at`, the checkpoint opens `decisions.decision_open(root, cycle=, kind="merge", subject=<story>, packet=, digest=delivery["patch_id"], dependencies=tuple(delivery["dependencies"]))` through `FR.packet.open_unit_decision`; its descope calls `close_pull` as its first write; a checkpoint reads the cycle from the run record | `X/test_survey_build__delivery_governed.py` |
| 6 | `gate-sweep` | `survey-build`, `delivery-governed` | `RG3` Q6: `gate_sweep.sweep_data(project, run) -> list[dict]`, each `{sweep, findings, fixable, run, sha, truncated}`, `[]` when there is none, raising `StoreRefused("unsafe_id")` and `StoreCorrupt` only; `gate_sweep.drop_run(project, run) -> None`. The `maintain` close does `RS` P9 (c)'s three things | `X/test_gate_sweep__survey_build.py`; `X/test_gate_sweep__delivery_governed.py` |
| 7 | `survey-build` | `wf-spec`, `wf-plan`, `wf-ingest` | `RS` P9 (a), (b), which is `RW` S1a to S1e: a gated stage (`checks`, `schedule`, `coverage`) is done when its gate, measured now, passes, with or without a step record; `review` is done by `unit_outcome.verdict_closes(verdict, perimeter) -> bool` over `verdicts.verdict(root, <subject>, workflow=<frame>)`, by `RS` P9's table (`blocked` with reason `cap` closes at perimeter `spec`, holds and opens `finding.plan` at `plan`); `config.frame.items: list[str]` (perimeters `spec`, `plan`), `ui: bool` and `scenario_rounds_used: int` (`spec`); `done` holds the names in an `intake` record's `data.covers`; path A prints `rounds_used` and `waived`. `worktrees.unit_tree(root, "spec" \| "plan" \| "ingest", subject)` is the project root. Until it lands a finished run ends `partial`, and a fresh `spec` run stops `blocked` at its ux stage | `X/test_survey_build__wf_{spec,plan,ingest}.py`, each with its `unit_tree` part and its stage-done part |
| 8 | `survey-upkeep` | `wf-spike-discover`, `wf-ingest` | Its 3.8 (`RW` S1f; WI-1): a `discover` scan's `register` is done when the three `score-*` records are final and done and every candidate title of the final `synthesize` record is in the idea registry by `registers.idea_key`; a `spike` run's stage is its ledger entry; the `spec` packet of an `ingest` close holds the lines `low_confidence`, `security_critical`, `baseline_parts`. Its 3.5: `worktrees.create_spike(root, name, branch, base) -> Path`. Until it lands a scan ends `partial` and `spike open --name` answers the worktree remedy, which the run relays | `X/test_survey_upkeep__wf_spike_discover.py`; `X/test_survey_upkeep__wf_ingest.py`: the stage-done part only |
| 9 | `story-rest` | `flags-story` | `RS` P10, which is `RW` S4: in `WF/story.js`, `flagItems` starts as `u.review_items` when that is an array and becomes `g.metrics.flags.review_items` of each passing green entry; each pass's prompt names `items` and `flagItems`; a flag item is covered only when a review record of the pass marks it `checked`. No hunk and no After between the two units. Until `story-rest` lands, with flags on, a story behind a flag does not converge and `story deliver` refuses | `X/test_story_rest__flags_story.py` (the name `RS` and `RW` give it is the wrong way round) |
| 10 | `team-sync` | `flags-plan` | `RS` P8: `status_team.SYNC_BYTES = 1500` and `status_flags.FLAGS_BYTES = 1500`, each section bounding the compact JSON of its own key; neither edits `status.schema.json` | `X/test_team_sync__flags_plan.py` |
| 11 | `skills-authoring` | `skills-tools` | The type table of `skills/author/SKILL.md` holds the rows `conventions` and `review-rules`, agent `architect`, method `conventions` | `X/test_skills_authoring__skills_tools.py::test_author_types` |
| 12 | `prelude` | `spike-bounds` (wave 2), `spike-walled` | With a step key, the label of a spike runner's step is exactly `spike <n>: <stepKey>` and holds no word of the question; a person's own spike keeps its question. It is the one carrier of the step key the platform shows (9.3) | `prelude`'s p7; the tests of 9.3 at `spike-bounds`' cut |
| 13 | `origin-verdict` | `team-harness`, every caller of the marker | `Ctx.origin = None` in `Ctx.__init__`; `write_marker` reads `getattr(ctx, "origin", None)` and writes the key only when it is not `None`; `callers.caller()["origin"]` is `None` or `{state, run, workflow, digest, keys, name}`. Either landing order works | `origin-verdict`'s `CA::stand_in`; `team-harness`'s `tr:who` |
| 14 | `origin-verdict` | Every unit that adds a command | `origin.RUN_COMMANDS = ("survey", "gate spec", "gate plan", "idea register", "discover collect", "repos split")`; a `pipeline` or `measure` command without `--run` is in it or in the lint's `ACCEPTS_NOTHING`. The commands this wave adds (`gate release`, `gate sweep`, `story new-fix`) take `--run`; `vsdd sync` is in `[callers].author` | `origin-verdict`'s `LR::groups` |
| 15 | `survey-build` | `skills-control` | Route row 19: `route.next_step(root)` answers `{kind: "human", command, args}` with `args.decisions: [ids]` while a decision of the cycle is open; `vsdd status --json` gives `decisions[].packet` (`status`, wave 2) | `skills-control`'s `Tc::drive`, on the routes in its base |
| 16 | `rules-bash` | `skills-control` | `bash-git` under `attribution = "block"` refuses a commit or pull-request text that carries an AI attribution line it read; the project's settings remove the platform's trailer (item 93), not a line the model types. `setup`'s offer says N20 | No code crosses; `skills-control`'s `Tf::pinned` holds N20 |
| 17 | `delivery-governed` | `survey-upkeep` | D41, answer 3 (9.7). In `pr` mode `story deliver` puts a hotfix cycle's `hotfix/<v>` on the remote when the remote lacks it: one plain push, never forced, that only creates the branch at the release tag's commit and is not made when the branch is already there. Where the repository refuses the push, the delivery answers G-T with the person's command. It reads what the opening leaves: a cycle record of kind `hotfix` whose `baseline` is the tag's name, and the local `hotfix/<v>` at that tag's commit. The opening pushes nothing and notes nothing about the remote. No code crosses | `X/test_delivery_governed__survey_upkeep.py` |

Read as built and unchanged, so no promise: the checkpoint shape a `Workflow` run returns (`next`,
`progress`; `skills-control`); `story_unit.unit_decisions(root, cycle, story)["blocking"]` stored
`rejected` as the one predicate of a descoped story (`RS` P11: `flags-plan`, `flags-story`,
`survey-build`); `gate_spec.items` and `gate_plan.items` (`../wave-2/ORDER.md` P21).

Promises that became After (6.3), their text unchanged: `RS` P4 (the closure key `adoption`:
`survey-build` reads it, `survey-upkeep` writes it), P5 (`extra` for the `story` perimeter alone),
P6 (the flag primitives in `story_checks`), P7 (`metrics.flags`: two shapes, one table), P12
(F-FILL), P13 (spike worktrees have one remover), P14, P15; `RG3` Q5, Q13, Q14; `RW` P1 to P11 and
S3.

### 6.2 Rows

The provider builds the table; the consumer's line goes into it as written here.

| Table, and whose | Line | Whose line; what holds it |
|---|---|---|
| Rule rows in `H/registry.py` (the hook core; additive, but for one row) | `bash-destructive` and `bash-git`, each `RuleEntry(..., on=(("PreToolUse", ("Bash",)),), kind="gate", fail="closed")`, before `# <<< rules`. `script-origin`, inserted directly above the `step-results` row: the runner runs `PreToolUse` rules in table order, and that rule sets the verdict `step-results` reads in the same call. `EVENTS` gains `EventSpec("PostToolUse", "notify", "^Workflow$", 5, 1.0)` after the `PreToolUse` row, outside the row markers | `rules-bash`; `origin-verdict` (`LW::row`, `RN::order` hold the place after a sync). The second of the two to land runs `tools/build.py` after its sync |
| The survey table of `FR` (`survey-plan`) | `FR.Row("survey", "marker", "team_sync", fn)`; `FR.Row("survey", "settle", "flags_fill", step)`; `stages` after `done` and the unit rows; `baseline_take` after `settle`; `scan` after `done` | `team-sync`; `flags-plan`; `survey-build`; `survey-upkeep` twice. A row is one new module of `FR/`, found by the package |
| The checkpoint table of `FR` | `child_stories` (after `run`), `review_verdict` (after `assess`), `evaluation` and `retire` (after `closure`); `baseline_contracts` (after `closure`), `spike_prune` (after `release`), `scan` (after `stages`) | `survey-build`; `survey-upkeep` |
| The packet table of `FR` | `merge`, `report`; `conflict`, `low_confidence`, `security_critical`, `baseline_parts` | `survey-build`; `survey-upkeep` |
| `SR.SECTIONS` in `S/status_report.py` (`status`; additive) | `Section("team", "vsdd.state.status_team")`; `Section("flags", "vsdd.state.status_flags")`; `Section("survey_build", "vsdd.state.status_survey_build")` | `team-sync`; `flags-plan`; `survey-upkeep` |
| `CHECKS` in `V/doctor/table.py` (`doctor`; additive) | `team.preflight`, `team.addresses`, `team.state-length`, `team.rules` added; `doctor`'s placeholder `team.pending` removed, a named hunk | `team-sync` (`rp:doctor`) |
| `gate_evidence` gates; the dispatcher's commands | `register_gate("release", measure)`, `register_gate("sweep", measure)`; `gate release`, `gate sweep`, `story new-fix`, `sync`, each a new `cmd_*.py`; the option `--report-only` of `vsdd survey` | `gate-release`, `gate-sweep`, `delivery-governed`, `team-sync`, `survey-build` |
| `baseline.PARTS` (`baseline`); `gate_spec.CHECKS`, `planlib.PLAN_CHECKS` (`gate-plan`) | The row `mutation` (`baseline_part.ROW`, `story_gate` false), last; `("F-CHOICE", ...)` last; F-RECORD's plan part, F-REQUIRE, F-READY, last | `gate-release` (`RG3` Q11); `flags-plan` |
| `sync.ROWS` in `S/sync.py` (`team-sync`'s own, for wave 4) | `Row("switch", "vsdd.state.sync:push_on")` | `team-sync`; `team-claims` (4) adds its rows |
| The corpus, `TH/cases/ordinary-commands.toml` (additive) | Entries appended, none changed: `rules-bash-1` to `-9` (the ninth, caller `Explore`, is the first entry of an agent the plugin does not list: 9.7); `gate-release-1`, `-2`; `gate-sweep-1`, `-2`; `flags-plan-1`; `wf-spike-discover-1` to `-6`; `wf-spec-1` to `-8`; `wf-plan-1` to `-5`; `wf-ingest-1` to `-5`; `skills-control-<n>`; `skills-authoring-<n>`; `skills-tools-1` to `-17`. An entry the base blocks is reported with the rule's tag, not added | Each unit; `TH/test_ordinary_commands.py` |
| `SP/tables/step-methods.toml` | The rows of `RW` P8: `plan`/`review`, `ingest`/`synthesize`, the story's repair row, a new row for `test-defects-r<n>` | `prelude`, for `wf-plan`, `wf-ingest` and `story-rest` |
| Schema files, one editor a wave | `story-unit` (`review_items`), `evidence-record` (`metrics`), `implement-data` (a description): `flags-story`. `survey` (the typed `config`): `prelude`. `clone` (`newer_plugin`): `team-sync`. `caller-marker` (`origin`), and the new `workflow-launch`: `origin-verdict` | The schema fixtures of each |
| `V/policy/*.toml` | `"sync"` joins `[callers].author` of `walls.toml` (`team-sync`; `expected["author"]` of `U/test_policy.py`). Two comments in `walls.toml`, the cells `[spike-ledger-entry].glob` and `.lifecycle` of `artifacts.toml`, `[holdout-evaluations].writer` of `classes.toml` (`spike-walled`). The cell `commands = ["git-read"]` of `[other]` in `walls.toml`, with `TestOtherRow::test_every_key_is_pinned` of `U/test_policy.py` (`rules-bash`; D41, answer 9; 9.7). `gate-sweep` changes none | Named hunks, not additive rows |
| `D/host.py` (`delivery-pr`'s; the owner of `D/` this wave is `delivery-governed`, which grants the hunk and does not edit the file) | Seven tables after `MERGE_ARGV`: `FAMILY_ARGV`, `DESTRUCTIVE_ARGV`, `PULL_TEXT_ARGV`, `PULL_TEXT_OPTIONS`, `PULL_TEXT_FILE_OPTIONS`, `PULL_OPEN_ARGV`, `PULL_HEAD_OPTIONS`. `D/__init__.py` stays a docstring with no import: `families.host()` imports the package in every hook process | `rules-bash` |

### 6.3 After

| Consumer | Waits for | Why |
|---|---|---|
| `survey-build`, `story-rest`, `wf-spike-discover`, `wf-spec`, `wf-plan`, `wf-ingest` | `prelude` | `RW` P1 to P5: the typed `survey.config` every canned survey must carry, the universal profile, the named `runSpike`, `walled()`, `notOnPath`. `prelude`'s H1, H2 and H10 are in `story-rest`'s files first (`RW` P6); its H6 is first in `S/survey.py` |
| `survey-upkeep` | `survey-build` | Its hunk in `FR/units.py::admit_units`; `FR.Row`, `Ctx.hold`, `Frame.steps`; `target_of` |
| `flags-story` | `survey-build`, `team-sync`, `rules-bash`, `gate-release` | Rule 2 of section 1, by file: `S/story_unit.py` and `S/verdicts.py`; `G/jobs.py`; `R/secrets.py` and `SP/rules/secrets.md`; `G/gatelib.py` |
| `flags-plan` | `flags-story`, `team-sync` | `RS` P6: `SCK.{criteria_texts, names_flag_off, reads, bypasses, LIST_MAX, NAME_MAX}`; `S/gitrun.py` |
| `gate-sweep` | `gate-release` | `RG3` Q5: `checks.reports.shell(row, key, ext)` and `checks.command_row(check, key, due, *, category=, owner=, shell=None)`; one grammar for `commands.bench` |
| `team-harness` | `team-sync` | `RG3` Q13, Q14: `vsdd sync` ending `synced`; `commits.flush(root, reason, *, run="", paths=None)` refusing M-NOREC; the job `git-floor` first in `ci.yml` |
| `wf-spike-discover` | `spike-walled` | `RW` S3, its D10: `_attach` sets `entry["agent"]` to the attaching agent, the creator kept in `sessions`; the attached runner's writes in `.worktrees/spike-<n>/` and its `spike record --increment` pass. `rp::second_session` holds it; no cross test is written |

### 6.4 The environment of a test that meets the hook runner or `bin/vsdd`

`TH/runner_helpers.py::run_hook` copies the process environment and adds only what `env=` gives. A
call that lacks `VSDD_FACTORY_ROOT` runs an inert runner, which answers 0 to everything: a test
that expects a block fails loudly, a test that expects a pass passes on nothing. Three cross tests
of wave 1 failed this way. So, for every test of this wave under `X/`, and every unit test, that
sends a payload through the hook runner or starts `bin/vsdd`:

1. Its fixture passes `VSDD_FACTORY_ROOT` (the plugin root), `VSDD_EVENTS_DIR` (the project's
   events folder) and `PATH` (the process path, the plugin's `bin/` first, so that `git` and `uv`
   are found).
2. A test that expects a pass first runs the same call's blocked twin, which shows the runner is
   live.
3. A test written against a stand-in of another unit's rule states what the real rule does, not
   what the stand-in did.

It covers by name: `X/test_survey_build__wf_{spec,plan,ingest}.py` (one located finding through
`run_hook`); `rp::second_session`, `rp::named` and `rp::quick` of `wf-spike-discover`;
`spike-walled`'s `s::dispatch_walled`, `w::*` and `c::walled_present`; `X/test_survey_build__team_sync.py`,
`X/test_delivery_governed__{survey_build,story_rest,survey_upkeep}.py`,
`X/test_gate_{release,sweep}__survey_build.py`,
`X/test_survey_build__{gate_release,delivery_governed,flags_plan}.py`,
`X/test_gate_sweep__delivery_governed.py`, `X/test_team_sync__flags_plan.py` and
`X/test_survey_upkeep__wf_{spike_discover,ingest}.py` (each runs `bin/vsdd`); the relay tests
`cli::relayed` (`gate-release`) and `cli::relayed_only` (`gate-sweep`); `team-sync`'s `h:*`;
`flags-story`'s `sec::*`; the `h` tests of the skills units; `rules-bash`'s `Tr::*`;
`origin-verdict`'s `RN::*`.

### 6.5 CI for `tests/gitfloor` and `tests/team`

Neither directory is in pytest's `testpaths`, and `next/pyproject.toml` is not edited: no other
unit's whole-suite run meets an sshd, a loopback bind or the long history. Two jobs, kept apart.

- **Job `git-floor`,** `team-sync`'s hunk in `next/.github/workflows/ci.yml`, the first job below
  the marker: `container: ubuntu:22.04`, `VSDD_GIT_FLOOR=1`, `uv run pytest -q tests/gitfloor`.
- **`ci`'s lint test,** `next/tests/lint/test_ci_workflow.py`, also `team-sync`'s hunk: T7
  (`test_testpaths_coverage`, `test_coverage_examples`) gains the clause "a directory of `tests/`
  outside `testpaths` that holds test files is run by exactly one job, the one whose `run` text
  holds `pytest` and that directory", with its example and its break (a second job naming
  `tests/gitfloor`). `lint`'s CI-F1 hunk of wave 2 is another statement of that file.
- **Job `team`,** `team-harness`'s hunk, below `git-floor`: `pytest -q tests/team`. Its own
  `T/lint/test_team_harness_ci.py` (`tl:job`) stands, and T7's new clause covers it too.
- `lint`'s whole-tree checks are not touched: both directories hold standard-library tests named
  for their unit.
- The root `.github/workflows/next.yml` gains both jobs when each unit lands (the orchestrating
  session; D39 answer 15). Its first push with them is probe P10-11.

## 7. Rules for every unit of the wave

The rules of `../wave-2/ORDER.md` section 7 hold here (the run steps; the suite is waited for inside
the builder's turn and never started and reported while it runs; a file outside the unit's lines is
named in the return; no new ruff finding; the lint contract; a whole-tree check's failure in another
unit's file is that unit's fix round; a break names no real command; a row is added, never
ordered). Added for this wave:

1. **The environment of 6.4,** for every test that meets the hook runner or `bin/vsdd`.
2. **A cross test is `X/test_<provider>__<consumer>.py`,** written by the consumer, never run in a
   unit's own runs.
3. **Latency of the three Bash rules.** `bash-git`, `bash-destructive` (one `git ls-files` child
   bounded at 1.5 s) and `script-origin` (a wait of up to 1.0 s on an acceptance call) run on every
   `PreToolUse` of `Bash`. Each unit returns the median of `TH/test_latency.py` with and without
   its own rows; the second of `rules-bash` and `origin-verdict` to land runs it with every row and
   returns that median too. `spike-walled` returns the median with and without its bound.
4. **The real story run** (rule 3 of section 1) is made by the orchestrating session from the
   unit's worktree before the unit lands; the units that owe it are named under 1.1.
5. **A skill file** follows the frame of section 10.
6. **Seam 3.** No plan of this wave fixes one of its four tests. `survey-build` and `team-sync` are
   held by test files in which seam 3 fixes a test (`U/test_unit_outcome.py`, `U/test_jobs.py`), so
   both are cut from a base that holds seam 3.
7. **A hunk in a file on the additive list that removes a row** (`team-sync`, `team.pending`) is a
   named hunk of `paths.txt`; a sync keeps both sides' added rows and does not keep a removed one.

Limits of wave 3 that stand until a later unit, each declared and accepted:

- A walled finding is returned on a `--step` the runner types, until `spike-bounds` records the
  step key (9.3).
- The finding of a named spike a person ran is not carried in the story unit: the step asks again
  and the ledger's cache answers under `covers` (9.5).
- In a `maintain` run each waiting story gets its own `merge.<s>`; the one batched decision is
  `wf-maintain`'s (9.5).
- `hotfix/<v>` reaches the remote by a person's push only where the repository refuses the tool's
  own (9.7; D41, answer 3).
- `read-walls` does not read `git show <state branch>:<path>`. With the cell of `[other]` (D41,
  answer 9) that holds for the agents the plugin does not list as it does for every row with
  `git-read`; it is declared, and whether it is accepted is the user's (9.7, RB-6).
- Until `survey-build` lands, a finished `spec`, `plan` or `ingest` run ends `partial`; until
  `survey-upkeep` lands, a `discover` scan does, and `spike open --name` answers a worktree remedy.
- A commit message `bash-git` cannot read passes with an advice (9.2).

## 8. The order of building

**Before any unit is cut.** The spec pass (`RESOLUTIONS.md`), one round on the trunk. The probes of
round 10 that a unit waits for and that run on a scratch plugin. For `rules-bash`: the two
conditions of 9.2. For `origin-verdict`: OV-1 in the spec.

**Stages.** A unit is cut when its After units have landed; a stage is where it can first start.

- **A, as its wave 2 units land:** `prelude`, `team-sync`, `rules-bash`, `gate-release`,
  `delivery-governed`, `origin-verdict`, `spike-walled`, `skills-control`, `skills-authoring`,
  `skills-tools`. None waits for another unit of the wave.
- **B.** After `prelude`: `survey-build`, `story-rest`, `wf-spec`, `wf-plan`, `wf-ingest`. After
  `prelude` and `spike-walled`: `wf-spike-discover`. After `gate-release`: `gate-sweep`. After
  `team-sync`: `team-harness`.
- **C.** After `survey-build`: `survey-upkeep`. After `survey-build`, `team-sync`, `rules-bash` and
  `gate-release`: `flags-story`.
- **D.** After `flags-story` and `team-sync`: `flags-plan`.

**Chains.** `prelude`, `survey-build`, `flags-story`, `flags-plan` is the longest inside the wave.
`prelude` heads it and the five workflow units, so the wave 2 units to cut first are those it
waits for: `lint` and `survey-plan`, then `origin-manifest`, `config-set`, `schemas`, `gate-plan`,
`agents-support`. In `S/story_unit.py` `survey-build` is first and `flags-story` second: the State
group had it the other way round, and it was reversed because `release`, `hub-state` and the three
workflow units of wave 4 wait on `survey-build`, which must not wait for `rules-bash`, `team-sync`
and `gate-release` as `flags-story` does.

**Files two units of the wave change, and the order** (each a named hunk or an additive row in
`paths.txt`).

| File | Units, and what each changes | Order |
|---|---|---|
| `S/survey.py` | `prelude` (`_empty`); `survey-build` (`run_survey`) | `survey-build` After `prelude` |
| `WF/story.js`, `TW/story_scenario.mjs`, `TW/story.test.mjs` | `prelude` (H10, H1, H2); `story-rest`, their owner | `story-rest` After `prelude` |
| `S/story_unit.py`, `S/verdicts.py` | `survey-build` (the literal of `build`, `UNIT_DECISION_KINDS`; the public `items`, only if `verdicts-rest` built none); `flags-story` (one statement before `_validate(unit)`; `extra`) | `flags-story` After `survey-build` |
| `G/jobs.py` | `team-sync` (a field, two branches); `flags-story` (`command_env`) | `flags-story` After `team-sync` |
| `G/gatelib.py` | `gate-release` (one condition, if the reader lies there); `flags-story` (insertions) | `flags-story` After `gate-release` |
| `R/secrets.py`, `SP/rules/secrets.md` | `rules-bash` (the segment loop, the `git` branch of D11's test); `flags-story` (`named_secret_variables`, `_flag_key`) | `flags-story` After `rules-bash` |
| `S/gitrun.py` | `team-sync` (`git()`); `flags-plan` (`cat_file_batch`, appended) | `flags-plan` After `team-sync` |
| `V/flags/scanner.py` | `flags-story` passes `rev`; `flags-plan` adds `scan(rev=)`, `files_at` | `flags-plan` After `flags-story` |
| `next/.github/workflows/ci.yml` | `team-sync` (`git-floor`); `team-harness` (`team`) | `team-harness` After `team-sync` |
| `S/worktrees.py`, `FR/units.py`, `SP/commands/{survey,checkpoint}.md`, `SP/topics/worktrees.md` | `survey-build`; `survey-upkeep` | `survey-upkeep` After `survey-build` |
| `FR/feature.py`, `FR/__init__.py`, `FR/routes.py`, `FR/packet.py` (`survey-plan`'s) | `survey-build` (the last three); `survey-upkeep` (`feature.py`) | Different files; `survey-upkeep` After `survey-build` |
| `H/registry.py` | `rules-bash` (two rows at the end marker); `origin-verdict` (`EVENTS`; a placed row) | None: additive rows and hook-core hunks; 6.2 |
| `V/config.py` | `prelude` (`CLOSE_RESERVE`); `flags-plan` (a fifth form in `leaf`); `origin-verdict` (`_LOCKED_HOOK_RULES`, D7's branch in the loader) | None: three functions, each a named hunk and not a row |
| `G/gate_spec.py` | `flags-plan` (the `CHECKS` row, `--only flags`, `metrics["flags"]`); `wf-spec` (`metrics["items"]`) | None. In `measure` each adds a statement of its own after `metrics` is built, and neither edits the dict literal |
| `S/catalogue.py` | `survey-upkeep` (a row of `_status_rows`); `flags-plan` (`stamp`'s keyword `tidy`) | None |
| `S/artifacts.py` | `flags-plan` (`headings = _headings`); `spike-walled` (`Kind.alternate_rels`, a branch of `_check_identity`) | None |
| `S/spikes.py` | `spike-walled` only; `survey-upkeep` reads `spikes_list` | None |
| `V/policy/walls.toml`, `U/test_policy.py` | `team-sync` (a cell of `[callers]`; `expected["author"]`); `spike-walled` (two comments); `rules-bash` (the cell `commands` of `[other]`; `TestOtherRow::test_every_key_is_pinned`; 9.7) | None: other tables of the one file, other tests of the other |
| `S/status_report.py`, `TH/cases/ordinary-commands.toml` | Many | Additive: distinct section ids and entry names |
| `T/lint/test_ci_workflow.py` | `team-sync` (T7's clause); `lint` of wave 2 (CI-F1) | None: other statements |
| `SP/commands/checkpoint.md`, `SP/commands/survey.md` | `survey-build`, `survey-upkeep`; `team-sync` edits `SP/commands/sync.md` only | As above |

**A cross test runs once both its units are on the trunk.** A failure there is settled by the unit
whose code departs from the promise as section 6 words it.

## 9. Decided at the close, and texts the plans cite

Each passage is part of the plan that cites it.

### 9.1 `team-sync`: the write side of `WR-init-detect-F1-1`, and its spec sentences

`team-sync` makes `gitrun.git` decode git's output with `errors="surrogateescape"`, so a path that
is not UTF-8 travels on as a string with lone surrogates. `store._encoded` (trunk `S/store.py`,
line 202) ends both branches with `.encode("utf-8")`, which raises `UnicodeEncodeError` on such a
string; the error is no `StoreError` and nothing catches it. The landing of `team-sync` alone would
therefore turn a handled case into a crash at the first record that lists such a path, and the
unit that owned the store (`records-locks`) is closed. So the hunk is `team-sync`'s fifth
story-path statement: both calls become `.encode("utf-8", "backslashreplace")`.

The fact (`RS` 5, Python 3.11.7): for `name = b"caf\xe9.txt".decode("utf-8", "surrogateescape")`,
`json.dumps({"path": name}, separators=(",", ":"), ensure_ascii=False)` raises on
`.encode("utf-8")`; with `"backslashreplace"` it gives `b'{"path":"caf\\udce9.txt"}'`, which is
valid UTF-8 and which `json.loads` reads back to the same string, so that `os.fsencode` of it is
`b'caf\xe9.txt'`; a string without a lone surrogate encodes to the same bytes as before.

Tests. `n:store`: a closure that lists such a name is written by `write_record` and read back
equal (break: a strict `encode`). `U/test_state_store.py` holds the rest, unedited.
`U/test_init_detect_checks.py::test_non_utf8_tracked_path_unmeasures_never_crashes` is edited,
because the reading no longer raises: `init` still exits 0 with state `ready` on the create path
and on the ready one, and `path-classes` is now measured, `unclassed`, where it was `unmeasured`.
The catches of `UnicodeDecodeError` in `S/detection.py` are dead after this unit and stay
(`init-detect`'s file; `close-out` removes them). TS-5: `events._encode` (`V/events.py`) encodes a
line strictly, so an event that carried an escaped name would raise; no event of this unit holds a
path, and the finding goes to `close-out` for H1.

The sentences for `SP/tables/sync-checks.toml`, word for word. T-HISTORY gains: "A new clone
record starts with the merge base of the mount's head and the fetched head, written once the mount
holds it: for T-JOIN the head it mounted; for T-SWITCH, T-SOLO's join and a `remade` record, what
this clone last shared with the remote. Where `sync.remote_head` is in neither the fetched head nor
the mount, a person moved the mount onto the remote's history, and the sync starts again from that
merge base." In T-PUSH, "That fetch changes nothing in the mount or the clone record, and" becomes
"What that fetch may write is T-HISTORY's to say;".

### 9.2 `rules-bash`: a message it cannot read, and the story run

**`message_unread` never blocks.** The rule blocks an attribution line only in a text it read.
When `attribution` is not `off` and the message cannot be read, the call passes with an `Advise`,
at `block` and at `advise` alike. The cases: the `-F` or `--file` file is absent at the call,
unreadable, a directory, or named with an expansion; an `-m` or `--message` value is one variable
and nothing else (`$MSG`, `${MSG}`, in or out of double quotes). A value that holds text beside an
expansion is searched as typed: the here-document form `-m "$(cat <<'EOF' ... EOF)"` holds its
lines in the command text and is read (`RES`, M1). The advice: `The commit message was not read
here (<why>), so it was not checked: keep AI attribution lines (Co-Authored-By, Generated with/by)
out of it.`, where `<why>` is `the -F file is absent`, `the -F file is unreadable`, `the -F file is
named with an expansion` or `the -m value is a variable`. `Tg::message_files` expects the pass and
the advice in each case, at `block` too, and the block of the same commit with the file written
first and holding a pattern (break: block an unread message).

The sentence the Limit section of `SP/rules/bash-git.md` gains, after `RES`'s: "A message the rule
cannot read (a `-F` file absent at the call, unreadable or named with an expansion; an `-m` value
that is one variable) passes, with an advice that says so."

**Two conditions before `rules-bash` is run through the story,** both met on the trunk before the
unit is cut (`RESOLUTIONS.md`, "For the orchestrating session", item 7):

1. The driver passes empty attribution keys. In `next/tests/e2e/probe.py::_command` the `--settings`
   value becomes `{"sandbox": {"enabled": false}, "attribution": {"commit": "", "pr": ""}}`
   (platform item 93: empty keys remove the platform's trailer; `--settings` outranks the project's
   file). No key of `[hooks.rules.bash-git]` is set: `attribution` stays `block`, so the run tests
   what a person gets.
2. RB-5 is in the builders' methods: the commit sentence of `P/methods/tdd.md` and of the other
   methods that commit ("Git writes: ...") holds "with no attribution line". It goes into the plans
   of `agents-builders` (A4) and `agents-support` (A5) at their cut. Without it each builder commit
   that carries the model's own "Generated with Claude Code" line is refused once (item 93), and
   `rules-bash`'s return counts those blocks.

No reviewer row needs a `commands` key: the reviewers a story dispatches (`adversary`,
`code-reviewer`, `security-reviewer`, `scenario-reviewer`) have no shell; `ui-reviewer` has one and
runs only in a UI story, which the story-ready project has not; `holdout-evaluator` has
`commands = []` by design. The rows that run git in the story hold `git-commit` and `git-read`
(`test-writer`, `implementer`, `verifier`, `demo-recorder`, `technical-writer`, `devops`);
`spike-runner` also holds `git-other`. The clerk runs only `vsdd`, whose own git the hook does not
see. A reviewer's git call in the run is a defect of its method.

### 9.3 The step-key admission (`WR-registers-spikes-14`, `-F1-1`)

The fix of those findings is `spike-bounds`' (wave 2, not cut): "the prelude's dispatch of a spike
runner records an admission naming the step key, and `spike open` refuses a `--step` that differs
(`asker_mismatch`)". No plan had that record: `../wave-2/spike-bounds.md` 3.3 gives the admission
as `{at, dispatcher_type, agent_id, claimed}` under a schema that refuses another key, and inside a
workflow there is no `Agent` call for the hook to see. The one fact the platform shows that ties a
step to its key is the step's label, which the shipped script sets and the runner cannot change.

- **`prelude`** (this wave) holds the label to `spike <n>: <stepKey>` (promise 12 of 6.1; p7).
- **`spike-bounds`**, corrected by the orchestrating session at its cut: the schema
  `spike-admission` gains an optional property `step` (string). At the `SubagentStart` of a
  workflow step the hook reads, in the session's run record `workflows/wf_<run id>.json`, the
  `label` of the entry whose `agentId` is the payload's `agent_id`; a label that matches
  `^spike \d+: (.+)$` records an admission of that agent with `step` set to the group. `spike open
  --run <id> --step <key>` refuses `asker_mismatch` when an admission of the calling agent names
  another step. A runner with no such admission (no label read) keeps today's reading, and
  `SP/rules/spike-bounds.md` says so in its limit.
- **`spike-walled`** leaves S3 open with the limit sentence, which names this fix; its question to
  the user (10 of `RESOLUTIONS.md`) stands until then.
- **Probe P10-13** decides the mechanism before `spike-bounds` is cut: whether the entry is in the
  run record by the runner's `SubagentStart`, or by its first `PreToolUse`, and whether the payload
  itself carries the label. If the answer is no on all three, the other way is a clerk step that
  the shipped script runs before the runner and that records the admission from the script's own
  text: a new command, so it goes to the user before anything of it is designed.

### 9.4 The `trivial` route's verify close

Route `trivial` launches no review (`VERIFY_REQUIRED["trivial"]` is empty; D40 answer 3: the suite
and traceability only), while `verdicts-rest`'s R7 asks a record of the perimeter's first method,
`review-system`, on every passed round of `release`. The verdict would be `no_result` for ever. So
in `survey-build`, for a route whose `VERIFY_REQUIRED` is empty, the verify close reads no verdict:
it reads `GR.standing(root, cycle, head=<the commit of ref>)` and closes when `ok` and `complete`
are true and `out_of_date` is empty, then opens decision `release` with the packet's lines. Else
`verify` stays open, `ok` false, the checks named. `vd::close` and `rt::examples` hold both. R7 is
unchanged; the row of `RS` P9's table for `release` holds for every other route.

### 9.5 Struck, handed on, or said elsewhere

- **`spike_findings` in the story unit** (`RW` S2; `P3OPS-14` part 5) is struck for wave 3. No table
  says which agent rows a story dispatches, so the survey cannot prove with `spikes.covers` that a
  finding may reach every step. `story-rest` builds no S3 and no D7; `flags-story` stays the one
  editor of `story-unit.schema.json` and adds `review_items` alone. The whole goes to `close-out`
  (SR-3). Meanwhile the asking step asks again and the ledger's cache answers under `covers`.
- **`maintain`'s one batched `merge` decision** (`SP/tables/decision-kinds.toml`; G4B-7) is
  `wf-maintain`'s (wave 4), with a hunk in `FR/maintain.py`. An approval of the batch approves each
  story's own `merge.<s>`, and a reject rejects each, under the run's lock: so `close_pull`'s rule
  (it closes only for a story whose own decision is rejected) holds unchanged. In wave 3 each
  waiting story gets its own `merge.<s>` (`survey-build`'s `mg::each`).
- **A walled spike's question stands in its runner's prompt.** The runner must be given the
  question. Its products are walled: the entry is sealed, the kept worktree is denied to callers
  denied `holdout`, the reply is sealed, and the label carries the step key alone. Universal test
  10's exemption is the runner of a walled spike and nothing else (`RW` P1; `spike-walled` D2, D3).
- **A walk of `.factory/holdout/evaluations/*`** takes only names that match `CYCLE_ID_RE`;
  `_spikes`, `spike-walled`'s folder, is none. No unit of this wave walks that directory
  (`survey-build`'s `evaluation` row reads by the path `evaluation_write` returns; `gate-sweep`
  never names `holdout`). The sentence goes into the cut notes of `verdicts-rest` and `status`
  (wave 2) and onto `close-out`'s list for `review show`.
- **ST-4,** for `lint` (wave 2) at its cut, else `lint-close`: `AF.subcommand_problems` and
  `SL.mention_problems` collect spans by `` `([^`]+)` `` over a whole text, so a span after a
  fenced block is never checked: both take the blocks out first and read them by their lines; T15
  gains "a misspelt command in backticks after a block is found". Until then each skills unit
  gives those functions a body less its blocks (section 10, F-i).
- **`P3COV-09` part 2** (`background: false`): its rejection by `skills-tools` is accepted. Three
  runs showed a typed fork returning in the same run (item 32, round 7, item 89), and the key is
  outside the frontmatter set L-SKILL holds. Probe P10-2 also records whether the fork returned in
  the same turn.
- **Old spike admission files** (`spike-bounds` SB-5, second half): nothing deletes them in wave 3;
  the admission store's owner gets a remover of its own (`close-out`).
- **The `preview` skill** (wave 1) reads `${CLAUDE_PLUGIN_ROOT}/skills/preview/guide.md`, which
  `auto-allow`'s plugin-read row does not approve. Not this wave's: the orchestrating session
  records it against K3a and H6.

### 9.6 Handed to wave 4 and later

By this wave's plans; a builder of wave 3 writes each as a finding when it builds.

| To | What |
|---|---|
| `wf-wave` (4) | It passes `s.config.holdout` and `holder` to the prelude (`L2-catchup-fix-1`; `RW` P3); `wave-script.md` filters `!u.deferred`, false for every unit (SB-F3); the harness half of `P3OPS-07` part 4; `AU-S2-01` part 5 for `wave.md` |
| `wf-verify` (4) | `verify.md`'s "baseline only" (GR-1, SB-F8); `AU-S2-01` part 5 for `verify.md`; it reads `GR.review_rounds` and `GR.standing` |
| `wf-maintain` (4) | The batched `merge` decision (9.5); `gate_sweep`'s result keys it reads (GS-3); `story new-fix --maintain` |
| `wf-feature` (4) | `P3OPS-07` part 3 and `P3REQ-07` parts 3 and 5 (the `feature` survey passes admitted stories on); `AU-S2-01` part 5 for `feature.md` |
| `release` (4), After `survey-upkeep` too | It reads the hotfix cycle and writes `closure(c, "release")` with `version` and `tag`; a release tag as a baseline, one row of `BL.SOURCES`; `governed.measure`; its calls of the host module (`D33-18`) |
| `hub-state` (4) | Every `--repo` refusal the plans built: the surveys, `gate sweep`, `story new-fix`, F-CHOICE and F-READY (FP-6), `setup --hub` (SC-3) |
| `team-claims` (4), After `survey-upkeep` too | Its rows of `sync.ROWS` and its survey row after `begin`; adoption's rules `here` and `elsewhere` in `adoption.RULES`; `claims_built()`; the survey's batch function with `config.CLOSE_RESERVE` (`D33-32`); the claim lines of `status` |
| `flags-jobs` (4) | The `flags` check of `gate release`, `gate sweep` and `gate wave` (GS-4; F-CHOICE already reaches the sweep through `gate spec --full`); the key in the product's job record (`D31-9`) |
| `origin-refusals` (4) | `step-results` reads `Ctx.origin` (`D36-3`); the event `origin.refused` (`D36-7`); the dispatcher's refusal of a run command (`D36-21`); its survey row before `team_sync` (`D36-17`); `P9A-3b`; OV-6 |
| `e2e-story`, `e2e-smoke` (4) | The story tier's spike probe, with limits above 0 (`S5P-N7`); the smoke driver's project root and the note in `sample-project.md` (`PR3-1`); the live probe of the two Bash rules |
| `team-records` (5) | The settle job's caller, a `sync` key in the checkpoint's result (TS-3, `D33-31` part 3) |
| `flags-lifecycle` (5) | F-APPROVE; the flag lines of the `spec` and `plan` packets (FP-3); FS-1 |
| `team-delivery` (6) | `queued`, hand commits and claims in `WF/story.js`; adoption's M4 rows (`D33-26` part 3) |
| `flags-duties` (6) | The `flag` row of `skills/author/SKILL.md`'s type table; what each flag item asks of a reviewer |
| `lint-close` (6) | The frame of section 10 as a clause of L-SKILL, `preview` brought to it or named as the exception (SC-6); the registry's one placed row kept by the sort (OV-4) |
| `close-out` (6) | `spike_findings` (SR-3); `P3COV-04` parts 3 and 7; the host-tool rows of `secrets` (`D33-18`); T5's Markdown grammar as a stated limit (`WR-export-16`); the dead catches of `S/detection.py` and TS-5; SB-F4, SB-F5, SB-F7; SR-4; old spike admission files; OV-5; SB-F10 |

### 9.7 Decided by the user after the close: D41, answers 3 and 9

D41 (`rewrite/spec/decisions-later-2.md`, 2026-11-27) answers the eighteen questions of
`RESOLUTIONS.md` 6. Sixteen defaults stand. Answers 3 and 9 are yes, and three plans are corrected
for them: `delivery-governed`, `survey-upkeep` and `rules-bash`. No other plan is edited. Where an
older text of this directory states either default, this section holds: `RG3` Q12; `RS` P3 (e);
`RES` and the group reviews on WG3-gates-5 and WG3-rules-13; the lines WC3-26, WG3-gates-5 and
WG3-rules-13 of `RESOLUTIONS.md`; and one row of `survey-build` 1.3, "`hotfix/<v>` on the remote: a
person (`RS` P3 e); G-T's refusal", which now reads "`delivery-governed` D7; until it lands, the
refusal of the base" and is corrected in that plan when `survey-build` is cut. Nothing that
`survey-build` builds changes.

**Answer 3: in `pr` mode the tool puts `hotfix/<version>` on the remote.**

- **Which unit, and why.** `delivery-governed`, in `governed.remote_target`, which h3 of `D/pr.py`
  calls before the target is fetched (its D7); not the hotfix opening of `survey-upkeep`. That
  function already measures whether the remote has the branch, in the package that holds every
  remote call of `pr` mode, with the job's context and the chosen remote in hand, so the push is
  one more answer of it through `delivery-pr`'s one push function. A push made where the delivery
  measures is made again by any later delivery: it survives a kill, a clone that did not open the
  cycle and a project that turned `pr` mode on after the opening, and none of that holds for a
  push at the opening, after which delivery would still have to measure and refuse. And the
  refusal that remains, G-T, is the same function's answer: a refused push and its remedy are one
  path with one test. The opening's files hold no call that writes to a remote, and
  `worktrees.target_of`, which makes the local branch, is `survey-build`'s and does not change.
- **The call.** `remote.push(ctx, ctx.root, remote, target, T)` of `delivery-pr` 3.5, with neither
  `pushed` nor `lease`: the plain row of its push table (its 3.3), which pushes
  `refs/heads/<target>` to its own name, with `-u` while the branch has no upstream, and judges a
  push that did not report success by a fetch. `T` is the commit of the tag the cycle's `baseline`
  names, `refs/tags/<baseline>^{commit}`. The call is made only when all of this holds: the target
  begins `hotfix/`; `git ls-remote --exit-code --heads <remote> refs/heads/<target>` exits 2; the
  story's cycle record (`cycles.cycle_read`) is of kind `hotfix`; the tag resolves; the local
  `refs/heads/<target>` is `T`. It is made at most once in a call of `story deliver`, and a later
  call finds the branch and makes none.
- **Never.** No lease, no `--force`, no `+` refspec. No push when the remote has the branch, at
  whatever commit: a branch that exists is never moved. No push of a commit other than `T`. No push
  of another target branch: for the integration and release branches, the merge of a hotfix
  branch back and a release commit, T-NEVER and D38 stand. No second code path that runs `git
  push`: `governed.py` calls `remote.push` and nothing else.
- **The refusal that remains.** G-T, word for word as it was: `<target> is not on <remote>: a
  person pushes it once (git push <remote> <target>), then run the story again`. It answers when
  the push is not `accepted`, which is what a repository that refuses the creation gives (the
  fetch that judges the push finds no branch, so the state is `unknown`), and when a condition of
  the call is unmet. Where a branch of that name appeared between the reading and the push, the
  push is `accepted` when the remote's head holds `T`; otherwise the answer is G-T, nothing on
  the remote has moved, and the next run finds the branch. The tool does not ask why the remote
  lacks the branch: one deleted there after a delivery is created again at `T`, as a person's
  push by G-T's command would create it.
- **What `survey-upkeep` relies on** (promise 17 of 6.1). The opening makes no push and adds no
  line about the remote to `config.notes`. It leaves what the call reads: a cycle record of kind
  `hotfix` whose `baseline` is the release tag's name and, through `target_of`, the local
  `hotfix/<v>` at that tag's commit. `hf::open` holds all of it; the cross test
  `X/test_delivery_governed__survey_upkeep.py` goes from the real opening to the real delivery.
- **Facts, F5** (git 2.50.1, `mktemp -d`, `GIT_CONFIG_GLOBAL=/dev/null`: a bare repository as the
  remote `up`; an annotated tag `v1.2.0`; `git branch hotfix/1.2.1 v1.2.0`; the remote's
  `hooks/update` appends `$1 $2 $3` to a log). (a) `git ls-remote --exit-code --heads up
  refs/heads/hotfix/1.2.1` exits 2. `git push -u up refs/heads/hotfix/1.2.1:refs/heads/hotfix/1.2.1`
  exits 0 and prints `* [new branch]`; the log gains `refs/heads/hotfix/1.2.1`, forty zeros and
  the commit of the tag; the first command then exits 0, and the branch's `%(upstream)` is
  `refs/remotes/up/hotfix/1.2.1`. (b) The same push again exits 0, prints `Everything up-to-date`,
  and the log gains nothing. (c) With the remote's branch one commit ahead, the same push exits 1,
  `! [rejected] ... (fetch first)`; the remote's head is as it was and the log gains nothing. (d)
  With a hook that exits 1 for the ref, the push exits 1; `git fetch up
  +refs/heads/<b>:refs/remotes/up/<b>` exits 128, `couldn't find remote ref`; the first command
  still exits 2. (e) `git ls-remote --exit-code --heads nowhere refs/heads/x` exits 128.
- **The tests of D7** (`gp`). The project is `gn::hotfix`'s in `pr` mode, on `delivery-pr`'s
  `deliverable_pr`; the fixture puts into the bare remote a `hooks/update` that appends the ref,
  the old and the new value to a log and exits 1 for a ref the test names; `remote.push` is
  counted by a wrapper that calls through and keeps each call's keywords.
  - `gp::hotfix_push`, D7 (b). The remote has no `hotfix/<v>`: one call, with no `pushed` and no
    `lease`; the log holds one line, the ref from forty zeros to `T`; the delivery ends `merged`
    on `hotfix/<v>`. A second story of the cycle: no call, no new line.
  - `gp::hotfix_left`, D7 (a) and (d). The remote's branch one commit ahead of `T`: no call, the
    remote's head as it was. The remote made unreadable, so that the reading exits 128: no call,
    and the answer is the row of the fetch, not G-T.
  - `gp::hotfix_refused`. The hook refuses `refs/heads/hotfix/*`: one call; `refused` with G-T's
    text; nothing merged. Then the hook's refusal is taken away, G-T's command is run as printed,
    and the story is run again: `merged`.
  - `gp::hotfix_proofs`, D7 (c). In turn: the cycle record of kind `feature`; the tag deleted;
    the local branch one commit past `T`; the local branch deleted. Each: G-T, no call, no line.
  - Breaks, each failing the test named: push on exit 0 (`hotfix_left`: a call, and with
    `--force` a moved head); read 128 as absent (`hotfix_left`); go on when the push is not
    `accepted` (`hotfix_refused`); skip the comparison with `T` (`hotfix_proofs`); pass `lease=`,
    or run a `git push --force` of the module's own (`hotfix_push`: the keywords, the count).
- **Spec text.** D38 names the exception (`rewrite/spec/decisions-later.md`, written with this
  correction). `delivery-governed` writes D7 into `SP/topics/governed-delivery.md` with its
  section "What the tool measures", and G4B-2 and G4B-8 carry the sentences for the two files it
  does not own (9.8).

**Answer 9: the wall row `other` holds `git-read`.**

- **The cell.** In `next/plugins/vsdd-factory/py/vsdd/policy/walls.toml`, the one definition of the
  wall table (`SP/tables/walls.toml` is a pointer to it and is not edited), the row `[other]` gains
  the line `commands = ["git-read"]`. Its `read_deny = ["holdout", "reviews", "runs"]` and `write =
  ["project"]` stay. `[other]` is the row of every agent type the plugin does not list: the
  platform's own (`Explore`, `Plan`, `general-purpose`), another plugin's, a person's, and a
  workflow step of type `workflow-subagent`. It is `rules-bash`'s hunk, a named cell in
  `walls-read`'s file (`../SHARED-FILES.md`, the row `V/policy/*.toml`), with the one test that
  pins the row cell for cell: `U/test_policy.py::TestOtherRow::test_every_key_is_pinned` expects
  the keys `read_deny`, `write` and `commands`, and `row["commands"] == ["git-read"]`. `paths.txt`
  has both lines.
- **What it grants.** The family `git-read` as `families.family` classifies it: git's read verbs
  and listing forms and the host tool's reads (`FAMILY_ARGV`: `gh pr view`, `gh auth status` and
  the rest). Every other family is still `bash-git/family_not_granted` for the row, with the fix
  line of the plan's 3.2. The plan's 1.4 has both sides as rows, run by `Tr::row`: passing, `git
  status --short && git log --oneline -5` and `gh pr view 12`; blocked, one call of each other
  family (`git add a`, `git push`, `git merge t`, `git worktree add x`, `gh pr create`, `git
  checkout a`). The break "the cell removed" fails the passing rows; "the cell made `["*"]`"
  fails the blocked ones. The corpus gains `rules-bash-9`: caller `Explore`, `where = "root"`,
  the first passing call above; it is the first entry whose caller is no agent of the plugin.
- **What it does not change.** `auto-allow` approves nothing for the row: its shell callers are
  the plugin's own rows and `main` (`../wave-1/auto-allow.md` 3.1), so the platform's permissions
  still ask the person. `merge-guard` and `bash-destructive` judge the row's commands as before.
  `read-walls` judges what the row's commands read, by its own grammar. `Tr::other_walled` holds
  it through the real rule, which is on the trunk before this unit is cut: as `Explore` at the
  root of `Tr.bash_project`, with `entries=` the registry rows of `bash-git` and `read-walls`,
  `git log --oneline -- .factory/holdout/HS-001.md` blocks `read-walls/class_denied` while
  `bash-git` passes it, and its twin `git log --oneline -- src` passes both. Break: `holdout`
  taken out of `[other].read_deny`.
- **RB-6, a limit, and a question for the user** (H3). D41 says of this answer: "The read walls
  still judge what any command reads, `git show` of the state branch among them." They judge that
  command and pass it. `read-walls` reads a word, an input redirect or a `file:` address that
  names a path in a denied class, and that class's own path written out; its limit, in its own
  words, is "What reaches the path another way passes: a variable, a substitution, a script, `git
  show` of the state branch" (`../wave-1/walls-read.md` 5.4, S1, and `SP/rules/read-walls.md` as
  that unit writes it), and no test of `walls-read` refuses the form. So `git show <state
  branch>:holdout/HS-001.md` prints a holdout file for a caller whose row holds `git-read` or `*`:
  the main session and every builder row before D41, and the row `other` with it. The yes gives
  an agent of the row `other` no reach that the main session, which starts it, lacks. No test of
  `rules-bash` pins that pass, so that a stricter `read-walls` fails nothing here. Closing it is
  the "stricter answer" of `walls-read` 5.4 (a git call that names the state branch, or a
  `<rev>:<path>` under a denied class): a change to H3's grammar and a new capability, not a
  change to `rules-bash`. The question, one: "Is it accepted that `read-walls` does not read
  `git show <state branch>:<path>`, for the row `other` as for every row that holds `git-read`,
  or is H3 to refuse git reads of the state branch?" Until it is answered the limit stands, and
  D41's sentence is read as "judged by the grammar of `read-walls`".

### 9.8 `delivery-governed`: the findings it writes

Moved here from the plan's section 6 when the plan took D7, word for word but for G4B-2's "D7's
push" and the new G4B-8. The builder enters each in `extra-widen-delivery-governed.json`; the
numbers 3.6, 5.4, D7 and Q10 are the plan's and `RG3`'s.

- **G4B-1** (C2, A2b). Nothing states the form of `dependencies.toml`. Text for the template,
  `SP/artifacts/dependencies.md` and the `architecture` method: 5.4 (2), with "`version`: the
  constraint as the manifest writes it, or `*`". Until then the file approves nothing.
- **G4B-2** (G4a). story-deliver.md: `awaiting_merge` in local mode has `pr` empty; 11a, 11b, G-T,
  D7's push; "an approval counts for the patch it was given for".
- **G4B-3** (S1). The default protects `CODEOWNERS` and `.env*` at the root only; proposed
  `**/CODEOWNERS`, `**/.env*`.
- **G4B-4** (S4). `packets.py` quotes `needs_person` only for `refused`.
- **G4B-5** (G6a's file). Q10's criterion and `kind`: built here.
- **G4B-6** (backlog). `Pipfile`, `setup.py`, `pom.xml`, `build.gradle`, `tool.poetry`, npm
  `overrides`, go `replace`, cargo `patch` wait for a person where seen; ranges are not computed.
- **G4B-7** (S3, W11). `decision-kinds.toml` batches `maintain`'s dependency changes into one
  decision a run; `wf-maintain` (4) opens it.
- **G4B-8** (M4). In `SP/tables/team-delivery-checks.toml`, T-NEVER, after "In `pr` mode the tool
  moves no target branch by a push of its own.": "It creates one: `hotfix/<version>`, at the
  release tag's commit, by one plain push that is made only while the remote has no branch of
  that name (decision D41)."

## 10. The frame of a skill file

One text for the twelve skill files of `skills-control`, `skills-authoring` and `skills-tools`,
moved here whole from `RK` section 2 at the close, unchanged but that F-b names its probe by number;
where a skills plan cites "`RS` section 2" it means this section. Quoted sentences are held word for word by each unit's lint, for
its own four files. `K` = `P/skills`; `SL` = the lint functions of `../wave-2/lint.md` 3.2.

**F-a. File and frontmatter.** `K/<name>/SKILL.md`, the only file of its folder, at most 150 lines.
Frontmatter keys in this order and no other: `name` (the folder's name); `description`; `argument-hint`
(double-quoted; absent in `drive`, which takes no argument); `disable-model-invocation: true` (absent in
`status` only); then, in a fork, `context: fork` and `agent: vsdd-factory:researcher`. No tool list.
`description` is the one the skill's spec file gives: its skeleton's (`decide`, `research`), else the
`description:` line of its frontmatter block, else the sentence under its title; one line, double-quoted
when it holds `: `. A plan that words a description itself writes that line into the spec file's
frontmatter block. L-SKILL holds the key set of every skill; the order is held for these twelve, so
`preview` (wave 1) stands as built.

**F-b. Arguments.** A main-session skill that reads arguments opens its body with the line `Arguments:
$ARGUMENTS`. A fork holds `$ARGUMENTS` once, on the labelled line of its task (`Topic: $ARGUMENTS`,
`Scope: $ARGUMENTS`). `decide`, whose arguments the hook reads, and `drive`, which has none, hold no
`$ARGUMENTS`. If probe P10-1 shows that the variable is not replaced in a main-session skill,
the line goes and the opening paragraph gains, in these words: "The arguments are what follows the
command's name in the message above."

**F-c. Blocks.** Three fences and no other. ` ```sh `: commands the main session runs, one a line.
` ```text `: a line for the person alone, a command only they may run or a line they add to a file.
` ```prompt `: a dispatch prompt (F-h). A file that holds an `sh` block says once, in these words: "An
`sh` line is run as one Bash call that holds that line, its placeholders filled, and nothing else." A
fork holds no fence.

**F-d. Command form.** An `sh` line is bare `vsdd <words>`, with no `-C`, and within
`caller.is_vsdd_call`: bare words of safe characters and single-quoted strings. A placeholder is
`<lower-case words>`. The launcher finds the project by walking up from the session's directory
(`P/py/find-root.sh`), and a command reads a relative path from the directory the call runs in
(`inv.start`). Every `vsdd` command a file names, in a block or in a backticked span, is registered; the
one exception is `skills-control`'s `NOT_BUILT` (`repos scan`, until `hub-run`). Why bare: the spec names
its commands so, and with no project path in the line no path can break the grammar and cost a call its
caller marker, which `driver on` and `driver pause` refuse to do without.

**F-e. Values.** Free text and paths stand in single quotes in the line (`'<title>'`, `'<path>'`): a bare
word that holds a space, a non-ASCII letter, `[` or `*` is outside the grammar. An id, a number or a word
of a closed list (`<scope>`, `<lens>`, `<decision id>`, `<remote>`) may stand bare. No value holds a single
quote: free text is reworded; a path that holds one is not run, and the person is told. Percent escapes
are written only on the options of a command that decodes them, which among these skills is `defer add`:
there `%` is `%25` and a single quote is `%27`, and the step says so. Nothing else is ever escaped: `retire`,
`validate`, `path`, `render diagram`, `review prepare`, `note`, `obs` and `export pdf` take a value as typed.

**F-f. Failure.** Every main-session file but `decide` ends with the section `## If something fails`,
which begins, in these words: "A command that exits 127, exits with a code this page does not name, or
prints no JSON object where `--json` was given, could not run: show what it printed and stop. Do not call
`vsdd` another way, search for it, or do its work by hand. If a hook blocks a call, do what its `Instead:`
line says." What the skill adds for itself follows (its refusal messages; in `drive`, `vsdd driver off`).

**F-g. Plugin root, workflows.** `${CLAUDE_PLUGIN_ROOT}` stands only in a `text` line (`setup`'s launcher
line; platform item 73). No other plugin variable, no Markdown link, and no Read of a file under `skills/`:
`auto-allow`'s `plugin-read` row approves `methods/`, `templates/` and `assets/` only. `Workflow` is named
in `drive` alone.

**F-h. Methods and prompts.** Each method a file dispatches or forks to is named once with its relative
file, in the form `` `<name>` (`methods/<name>.md`) ``, never with a root: in a table's Method cell or a
step's sentence, outside every `prompt` block; in a fork, on its `Method:` line. This is what L-METHOD's
reach clause reads (`lint` 3.2: "a `SKILL.md` names `methods/<name>.md`"); `decision-record`, `diagram`,
`data-model`, `conventions`, `brief` and `review-diff` are reached through these skills alone. A `prompt`
block is labelled lines, each ending in a full stop. Its first two are `Method: <name>.` and `Project
directory: <project dir>.`, where `<project dir>` is the directory the session started in. It names no
file of the plugin. The on-demand form, for a dispatch that writes an artifact outside a run (`author`,
and step 11(c) of `setup`), is: those two lines; the agent's directory line (the architect's is
`Architecture directory: <project dir>/.factory/specs/architecture.`); `Task: <the task>.` (for `conform`,
a `File:` and a `Problems:` line); and last, in these words: "This is an on-demand task: no change
request, delta record, outline, findings or closing command is given."

**F-i. Readers and their tests.** Each unit's reader of skill files is its own: none is a shared name and
none imports another's. A reader takes the fenced blocks out first (a line beginning ` ``` ` to the next
such line) and reads them by their lines, then collects backticked spans from the rest. Each unit's lint
has the break "a misspelt `vsdd` command in backticks after a block is found". A quoted sentence of this
frame is looked for with each run of white space folded to one space, so a file may wrap it.

**Facts** (run on 2026-11-27 with `python3 -I`, on `git archive 8e1bbf81 next/plugins/vsdd-factory/py
next/tests/lint/test_agent_files.py` unpacked in a scratch directory outside the repository).
- `caller.is_vsdd_call(shell.parse(t, "/tmp"))` is True for `vsdd status --json`; `vsdd driver on`; `vsdd
  driver pause D-0007`; `vsdd note 'PR 41 needs the secret.'`; `vsdd init --remote origin --label 'Ada
  laptop'`; `vsdd defer add --title 'git push to main; rm -rf x, $HOME' --json`; `vsdd defer add --title
  'don%27t ship 100%25 "it"' --json`; `vsdd validate '.factory/deferred/a b é.md' --json`; `vsdd review
  prepare code S-1.01 --json`; `vsdd obs register '.' --json`; `vsdd obs logs --tail 50 --json`; `vsdd
  export pdf 'my docs/rapport é [v1]*.md' --json`; `vsdd retire '.factory/research/2026-11-01-old report
  é.md'`. It is also True, and unused, for `vsdd -C '/tmp/pro j é' status --json`.
- It is False for `vsdd note "PR 41"`; `vsdd defer add --title "x" --json`; `vsdd note 'don't'`; `vsdd
  export pdf docs/rapport-é.md --json`; `cd /x && vsdd doctor`; `vsdd doctor 2>&1`.
- `dispatch.decode_text` is called by `cmd_defer`, `cmd_new` and `cmd_idea` and by nothing else.
- `cmd_validate` and `cmd_retire` resolve a relative path against `inv.start`. `registers.retire` judges
  the class before it looks for the file: a missing path outside `deferred` and `research` answers
  `not_deletable`, not `not_found`.
- `AF.subcommand_problems`, given "Run `vsdd status`.", then a fenced `sh` block, then "Never run `vsdd
  obs nosuch` here.": on the whole text `obs nosuch` is not reported; on the text with the block taken
  out it is.
- A block's fix line is printed as `Instead: <fix>` (`H/emit.py`).

The reading of `../wave-2/LAUNCH-NOTES.md` row 6 that F-h rests on is confirmed: the path that note
forbids in a skill body is the rooted one; F-h writes the relative name and no root.
