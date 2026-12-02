# Wave 6: units, the needs, the cuts and the findings

The sixth wave of `../ORDER.md` (section 4, the table "Waves 4 to 7 and the end"), in the detail its
builders and its landings need. Started by the orchestrating session on 2026-12-01 for the planners
(sections 1 to 3 are its text, kept and corrected); rewritten at the planning close of wave 6, on
2026-12-02, from the eleven plans of this directory, the three group reviews, the three group
records and `REVIEW-cross-groups.md`, with the 32 notes of `../launch/plan-wave6-close.json` taken
as decided. One line per finding is in `RESOLUTIONS.md`, with the lists the orchestrating session
acts on and the questions that are the user's. What a unit's launch carries is `LAUNCH-NOTES.md`;
who owns which path is `paths.txt`. Paths are abbreviated as in `../ORDER.md`; also `SP` =
`rewrite/spec`, `O3`, `O4`, `O5` = `../wave-{3,4,5}/ORDER.md`, `L4` = `../wave-4/LAUNCH-NOTES.md`,
`FR` = `S/surveys`, `GW`, `GR`, `GL` = `G/gate_{wave,release}.py`, `G/gatelib.py`, `RF` =
`G/release_files.py`, `VD` = `S/verdicts.py`, `M` = `P/methods`, `SL`, `AF` =
`T/lint/{shipped_lint,test_agent_files}.py`, `UL` = the six lints of the agent units,
`T/lint/test_agents_*.py`, `CK`, `BD` = `next/tools/{check,build}.py`, `TDC` =
`SP/tables/team-delivery-checks.toml`, `SJ`, `WJ`, `VJ` = `WF/{story,wave,verify}.js`, `X` =
`T/cross`. A plan named alone is `<key>.md` here, `../wave-5/<key>.md` for a unit of wave 5,
`../wave-4/<key>.md` for one of wave 4, `../wave-3/<key>.md` for one of wave 3.

The group records are `RESOLUTIONS-{tree,team,duties}.md`; the plans cite them as `RS`, `RT` and
`RD`. Each opens with a paragraph that says what the close changed in it. **Where a group record
and this file differ, this file holds.** Where a plan cites `O6` (or "`ORDER.md` 1", "1.2", "6",
"9"), it means this file; the master is `../ORDER.md`.

**The base.** The plans were written against the trunk and the top of the stack of closed levels,
`df1669a3` (2026-12-01). A plan stays written against the promise of a unit that is not on the
stack; it is corrected for what that unit built when its own unit is cut.

**What the close changed.**
- The wave has **eleven keys** (section 4). Four units were cut apart (9.1): `lint-close` in two
  (`lint-first`, `lint-close`), `team-delivery` in two (`team-delivery-a`, `team-delivery`),
  `hand-commits` in two (`hand-commits-1`, `hand-commits`), `flags-duties` in three
  (`flags-duties-a`, `flags-duties-b`, `flags-duties`). The last unit of each keeps the old key,
  so a unit of wave 7 that waits for `team-delivery`, `hand-commits`, `flags-duties` or
  `lint-close` waits for the whole of it. `proof-drivers` and `docs-contrib` stay one unit each.
- A unit is cut when the builders of the units it calls are done, or at once against a plan where
  it needs names alone, and is synced onto each when that unit closes. THE ORDER OF THE CUTS
  gives the cut of every key; no stack order is fixed beyond it.
- Wave 5's units are named by the keys its close gave them (9.6): `hub-deliver`, `flags-approve`,
  `team-handoff`.
- HC-1 to HC-4 of wave 7's team proof are built in this wave (9.2). `WF/verify.js` is opened to
  one hunk. No event type is exempt from L-OBS's second half (9.5).
- No seam is needed (section 7).

## 1. What the units are built against

- **The code** is the trunk commit and the top of the stack that the launch names. Where the code
  and a plan differ, the code holds.
- **Promises.** What is on neither is read from its plan, never from a worktree's unfinished code.
  A unit's promise is sections 1 (what it leaves to whom) and 3 of its plan with sections 6 and 9
  of its wave's order file; what closed units handed on is in `L4`, `../wave-3/LAUNCH-NOTES.md`,
  `../wave-5/LAUNCH-NOTES.md` and `rewrite/findings/pending/outcomes--orchestrator-<name>.json`.
  What each unit of waves 3 to 5 that is not closed owes a unit of this wave is 6.4.
- **The findings** a unit takes are section 5.
- **The fence.** Each unit owns what its row of section 4 names and its lines of `paths.txt`.
  Every other file a unit of this wave changes is closed but for the hunk 1.2 names. The tables
  of `FR`, `status`, the gates and the lint take rows (6.2). `team-delivery-a` and
  `team-delivery` hold `D/`, `G/release{,_land}.py`, `SJ` and `WJ` with their workflow files,
  after the units of waves 4 and 5 that write there first. Closed to all: the hand-written
  prelude, at its cap of 400 lines, `TW/harness.mjs`, `TW/universal.test.mjs`,
  `T/lint/roster.toml`, every shipped script but `story.js`, `wave.js` and the one hunk of
  `verify.js`, the hook core, whole (`T/lint/test_hooks_wiring.py` with it), `C/dispatch.py`,
  `S/survey.py`, `T/team/`, `next/docs/`, the repository's root `CLAUDE.md`, the test project
  builders, `next/.github/workflows/ci.yml`. The rest of `../SHARED-FILES.md` holds. T-NOTICE's
  survey step is a row of `hand-commits-1`'s and makes no fetch; the survey's fetch of the
  target is in `team-delivery`'s budget.
- **The story-path rule** holds as `O3` 1 states it, with its three rules: the changed statements
  listed with the tests that hold them (1.3); no statement changed by two units, the second in a
  file synced After the first (1.2); the real story run from its worktree before it lands, for a
  unit that changes story-path code, a rule, a workflow script or an agent file. A method file is
  an agent file, and the order of the hook rows is the rules'.
- **Decisions and platform facts.** D42 (`SP/decisions-later-2.md`) is the last decision and 109
  the last platform item. A plan states the bytes its unit ships and shortens no file to fit (10
  MB in all, 256 KB a file); a method file keeps its 150 lines. Of the older ones this wave meets
  D38 with D41, answer 3, D40, answers 16 and 17, and item 107 (O-DRIVER). Open with the user and
  assumed by no plan: the backstop of D36, clause 2 (`D36R-F-1`); the questions of
  `RESOLUTIONS.md` 5, each built at its default.
- **How units are built here:** each in its own git worktree, by a Sonnet builder that has only
  the plan and the files it cites. A unit is measured on its own set: the test files its lines of
  `paths.txt` name and the held files `RESOLUTIONS.md` 4 lists for it, then
  `U/test_story_ready.py`, `U/test_e2e_fixture.py`, `TH/test_step_results.py`,
  `TH/test_ordinary_commands.py` (the four story-path files) and `T/lint`. `lint-first` and
  `lint-close` change what `T/lint` and `check.py static` judge for every unit: their set is
  wider (`RESOLUTIONS.md` 4). The builder and each fixer run the set once, through the queue; a
  reviewer and a confirmer run the set their own step names; the whole suite runs on the commit
  that lands. A cross test, `X/test_<provider>__<consumer>.py`, is the consumer's and skips,
  naming the unit and the promise, until both units are on one tree. No builder and no test
  starts a real `claude` session: the orchestrating session makes the real runs, the rehearsals
  of the proofs among them (`LAUNCH-NOTES.md`). No unit of this wave registers a command. The
  rules of `O3` section 7 hold, 6.4 among them, with `O4` 1.2's four once `origin-refusals` is on
  a unit's base, and the bullets "Every unit" of `LAUNCH-NOTES.md`.
- **`ci.yml` as it will stand.** The rounds `ci-longname`, `ci-tool-path` and `ci-tests` change
  tests, not the workflow. A round `ci-legs` follows and splits the job `unit` into legs (9.4).
  No plan or document of this wave names the job `unit`, its steps or its time; `docs-contrib`
  reads the job `workflows`, which that round keeps.

### 1.1 What each unit takes of the units before it

By name, as its plan's section 4 fixes it; a number in brackets is the wave of a unit that is not
on the stack. 6.4 says which is code at the cut and which a plan.

| Unit | Of | What, by name |
|---|---|---|
| `lint-first` | The tree at the stack's top | `SL.COMPLETE` and its four readers; the `open` cells of `T/lint/checks.toml`; seam 2's name sets; the rows of `H/registry.py` between its markers against `SP/tables/rules.toml` |
| | `origin-refusals`, `e2e-smoke` (4) | The `_store` call with `origin=getattr(ctx, "origin", None)`; `SM/run.py` and its exits |
| `lint-close` | Every unit of waves 3 to 6 | Their roster files, commands, schemas, emit sites and test files; `release-tools`' `tag_name` and two tests; `docs-contrib`'s `## 1.0.0`; `[L-FLAG]` |
| `docs-contrib` | `ci`; `lint`; `release-tools` (5); `lint-first` | `ci.yml`'s job `workflows`; `SL.changelog_problems`; `tools/release.py`, `release.yml` and its secrets; `CK.SMOKE_EXITS` |
| `team-delivery-a` | `hub-deliver`, `flags-lifecycle` (5); `team-claims` (4) | The `home=` statements of `D/`, `deliver.home_of`; H2 in `PR.body`; `claims.{team_on, state_of, read}` |
| `team-delivery` | `team-handoff` (5); `team-claims`, `release`, `wf-wave`, `wf-verify`, `flags-jobs` (4); `survey-build`, `survey-upkeep` (3); `hub-gates`, `hub-run` (5) | `HO.hand_off`, `vsdd claim release`; the survey's `elsewhere`, `RULES["here"]`, `starts`; `RL.PARTS`, M-HOST; `WJ`, `VJ`, their scenario modules; the frame's rows, `adoption.RULES`; `GW` after their hunks |
| | `team-delivery-a`, `hand-commits-1` | `BR`, `TM`, `remote.{heads, fetch_many}`; `HC.unit_items`, the keys of `wave-gate-data` |
| `hand-commits-1` | `survey-build` (3); `release`, `team-claims`, `hub-state` (4); `flags-lifecycle` (5); `team-delivery-a` | The frame's rows after `answer` and `assess`; the release closure's keys; `survey.schema.json`'s `hand_commits`; `hub.is_hub`; `detail["_kind"]`; the closure's `delivery` keys |
| `hand-commits` | `flags-story` (3); `team-handoff`, `flags-lifecycle`, `hub-deliver` (5); `release`, `wf-wave`, `wf-verify` (4); `team-delivery` | `VD._rebuild(..., extra=)`, `given=`; `RF.SECTIONS`; `runWave`, `runVerify`; the `hand:` statements of the three scripts, B1 and B2, the bring-in's writer |
| `flags-duties-a` | The agent units; `skills-authoring`; `flags-story`, `flags-plan` (3) | The 24 method files of `SP/tables/flag-duties.toml`; the type table of `P/skills/author/SKILL.md`; `F-ON:`, `flags.state` |
| `flags-duties-b` | `flags-story`, `flags-plan` (3); `flags-jobs`, `wf-feature`, `wf-maintain` (4); `flags-lifecycle`, `flags-approve` (5); `wf-plan`, `story-rest` | The checks its scenarios meet and the scripts `TW/flag_*` runs |
| `flags-duties` | `e2e-story`; `origin-proof`, `flags-approve` (5); `flags-plan` (3) | `E/fixtures/load.py`, `E/legs.py`, `E/tier.py`; O-DRIVER last in `probe_for`'s lists; `approve` taking `flags=`; `FL.fill` |
| `proof-drivers` | `e2e-story`; `origin-proof` (5) | `PB.run_attempt` with its option `watch`, `PB.{Probe, Result, refused_step_calls, project_slug, run_record}`, `RN.{claude_version, version_tuple, build_drift, plugin_source, MIN_CLAUDE_CODE}`, `LG.probe_for("pr", run_dir).env`, `PS.{ALLOWED_TOOLS, SPIKE_TOOLS}`, `LD.{E2E, REMOTE_ADDRESS, main}`; `extra_argv`, the entry's `origin`, `OD.judge` |
| | `e2e-smoke` (4); `skills-control`; `wf-release` (5), `wf-feature` (4); `hub-state` (4), `hub-run`, `hub-deliver` (5); `importer` | D6's definition of a prompt count, by name; `/vsdd-factory:drive` and `decide`; what `status`' `next` names; `init --hub --member`, `repos scan --list`, `/vsdd-factory:setup --hub`, delivery in a member; `vsdd import` and the layout `in-flight` of `U/importer_layouts.py`. The record its consumers read: `../wave-7/RESOLUTIONS-proofs.md` 3.1 |

### 1.2 Files that more than one unit changes, and the order

Each is a named hunk in `paths.txt`, by function, statement or row. "Then" orders the statements
where two units meet in one function or one passage: the later unit is cut After the earlier, or
synced onto it before it lands. "Other statements" means no order is needed and the unit that
lands second syncs and keeps both.

| File (its owner) | Units, and what each changes | Order |
|---|---|---|
| `GW` (`gate-wave`) | `team-delivery`: B1 `_settle`, B2 the `pending` answer, the new `_elsewhere`. `hand-commits`: H1, the `hand` statement after `base = _wave_base(...)`, the two returns, `_hand`, `_hand_stamp` | `flags-jobs`, `hub-gates`, `hub-run`, then `team-delivery`, then `hand-commits` |
| `GR` (`gate-release`); `GL` | `hand-commits`: H2 in `GR._measure`; H9, one statement of `GL._measured` before `built = result(`, and `_hand_beside` | After `flags-jobs`, `hub-gates`, `hub-deliver`; in `GL` after `flags-story`, `hub-gates` and the round that emits `commit.made` |
| `VD`; `S/story_unit.py` | `hand-commits`: H3, the keyword `hand=None` of `rebuild` and `_rebuild`, one statement of the pass loop, one argument of `_compute`'s call; H4, one statement before `_validate(unit)` | `flags-story` (`extra=`), then `team-handoff` (`given=`), then `hand-commits`; H4 after `flags-story` |
| `RF` (`release`) | `hand-commits`: H5, the row `hand` | After `flags-lifecycle`'s row and `hub-deliver`'s caller |
| `G/release.py`, `G/release_land.py`; `D/host.py` | `team-delivery`: the row `page` of `PARTS`, `RD.page`, `host.release`; the M-HOST refusal goes | After `release` (4) and `hub-deliver` |
| `D/{pr,deliver,remote,checks,governed}.py` | `team-delivery-a`: A1 to A5 and the additions of its section 2. `team-delivery`: `hand_items` in `deliver.EMPTY` and `DV._remembered`'s last statement | `flags-lifecycle` (H2), `hub-deliver`, then `team-delivery-a`, then `team-delivery`. `D/local.py`: the batch `co-state` and `hub-deliver` alone |
| `SJ`; `WJ`; `VJ` | `team-delivery-a`: the `queued` line of `SJ`. `team-delivery`: `isHand`, the `takeGreen` statement and the statement after the guard on `d.reviewed_sha` in `SJ`; B4, B5 in `WJ`; B6 in `VJ`, with `T/lint/test_verify_workflow.py` | In that order; `WJ` after `wf-wave`, `VJ` after `wf-verify`. The scenarios of `flags-duties-b` and `hand-commits` run the scripts unedited |
| `TW/story_scenario.mjs`, `TW/story_{rest,resume,pr_note}.test.mjs`, `TW/wave*`; `T/doubles/gh/gh_double.py` | `team-delivery`: `hand_items: []` in each canned delivery answer; the two release rows of the double | After the batch `co-tests-small` |
| `T/lint/test_{story,wave}_workflow.py` | They go with the scripts: `team-delivery-a` (`story`), `team-delivery` | `lint-close` reads them as left |
| `S/adoption.py`; `S/checkpoint.py` | `team-delivery`: B3, `RULES["here"]`; TC-2, the first statement of `apply_assessment` | After `survey-upkeep` and `team-claims` |
| `FR/steps.py`; `S/worktrees.py` | `team-delivery`: B7, `_head`'s keyword and the `head` statement of `survey_answer`; `timeout=60` on `target_head` and `_remote_head` | After `survey-upkeep`, `hub-state` and `hub-deliver` (`unit_tree`) |
| `S/status_report.py` (additive) | `hand-commits-1`: H6, the row `hand` | Other rows: `origin-report`, `team-claims`, `hub-state`, `team-records` |
| `P/schemas/` with `SP/schemas/` | `team-delivery-a`: `delivery-data` (`queued`), `closure-record` (one edit). `team-delivery`: `delivery-data` (`hand_items`). `hand-commits-1`: `gate-result`, `wave-gate-data`, `status` | One editor a file; in `delivery-data`, in that order |
| `U/test_delivery_pr_{flow,update}.py`; `release`'s test of the host release | `team-delivery-a`: three named tests. `team-delivery`: `rl::host_release` | - |
| `M` (the agent units) | `flags-duties-a`: a section `## Feature flags` in each of the 24 files, and the bullet FLAG out of `## Do not` in `architecture`, `decompose` and `story`. `hand-commits-1`: `## Commits made by hand` in `review-story-diff`, `review-wave` and `review-system` | In `review-story-diff`: `Feature flags`, then `Commits made by hand`, then `Do not`; the unit that lands second syncs. The batches `co-methods`, `co-spec-delivery-team` and `co-tests-late` change other lines of `fix-findings`, `test-fixes` and `architecture`, and land first |
| `T/lint/test_agents_architect_files.py` (`UL`) | `flags-duties-a`: L9 lifted (`FLAG`, its clause of `planner_problems`, `flag_room_problems`, three tests of `TestFlagRoom`). `lint-close`: the constants become views of `AF` (D11) | `flags-duties-a`, then `lint-close`. No bound of `UL` changes in this wave, and `hand-commits-1` changes no line of it |
| `T/lint/checks.toml`, `SP/tables/lint-checks.toml` | `lint-first`: the cells and sentences of L-HOOK, L-METHOD, L-PY, L-SKILL, L-XREF. `flags-duties-a`: the row `[L-FLAG]`. `lint-close`: L-ROSTER, L-XREF, L-POLICY, L-TEMPLATE, L-DOC. `docs-user-1` (7): its clause of L-DOC | By row and clause; the unit that lands second syncs |
| `P/skills/author/SKILL.md`, `U/test_skills_authoring_support.py`, `T/lint/test_skills_authoring_files.py` | `flags-duties-a`: A4 | After the batch `co-skills-lint` in the third |
| `E/legs.py`, `E/run.py`, `E/probes/story.py`; `e2e.yml` | `flags-duties`: C1 to C4 | After the batch `co-e2e` and `origin-proof`; wave 7's `proof-team-2` adds the leg `team` last |
| `H/registry.py`, between its markers | `lint-first`: the rows in the order of `SP/tables/rules.toml` | `rules-bash` (3) adds two rows at their place there; the registry stays on `../additive-files.txt`, and `order::live` prints a move a sync left |
| `S/{artifacts,decisions,gate_evidence,unit_outcome}.py` | `lint-first`: an import line and one statement of `_item_ids`; the `f` of one string in `decision_open`; an `f` in `_evidence_records` and an import in `evidence`; an import in `failed_runs` | Other statements: `flags-plan` (3) in `artifacts.py`; `team-records`, `flags-approve`, `hub-deliver` (5) in `decisions.py`; `team-handoff` (5) in `gate_evidence.py` and `unit_outcome.py`, `survey-build` (3) in the last |
| `R/step_results.py::_store` | `origin-refusals` (4): the call gains `origin=getattr(ctx, "origin", None)` and loses the binding `stored =`. `lint-close`: the binding, only if its base still holds it | 9.3 |
| `CK` | `lint-first`: `COMPLETE`, `schema_name_problems`, the relay check, `RUFF_KNOWN`, the smoke branch. `lint-close`: the switch, the table emptied, `plugin_manifest`, the two spec readers. `origin-refusals`: the one row of `RUFF_KNOWN`, where it is synced second (9.3) | The batches `co-load-tests` and `co-check-bound` (two launcher checks) first; `lint-first`, then `lint-close`; `docs-user-1` (7) adds `_run_gen_reference` |
| `BD` | `lint-first`: `_mapping_problems(complete: bool = False)`. `lint-close`: `is_reviewer`'s tier clause | `release-tools` (5) changes the marker guard's statement of `build` |
| `AF`; `T/lint/test_lint_xref.py`; `T/lint/test_roster_lint.py`; `T/lint/test_agents_analysis_files.py` | `lint-first`: `test_files_on_disk_are_covered_by_the_tables` in `AF`; the callers of `_inline_spans`, `test_prefix_cases` and the placeholder test in the second. `lint-close`: D11 and `tools_expected` in `AF` and `UL`; the skip of the third | Other functions: `release-tools` (5) in `AF` (`_spec_dir`'s callers, `test_owner_table_matches_spec`, `_skeleton_problems`, `TestAfterPromotionLayout._lay_out`), the third and the fourth; `hub-run` (5) in the second |
| `T/lint/test_lint_check_cmd.py` | `lint-first`: one test deleted, one made two-sided, the docstring of `TestCommandShape` | `docs-user-1` (7) edits the same docstring: the unit that lands second merges it |
| `T/lint/test_ci_workflow.py` | The round `ci-legs`; then `lint-close`: `shape_problems`, `test_shape_slips` | In that order (9.4) |
| `T/lint/test_preview_catch_lint.py`, `U/co_preview_lint_breaks.json` | The batch `co-preview-lint`; then `lint-close`: D17 | In that order |
| `U/test_release_tools_x3.py` (`release-tools`) | `lint-close`: `test_after_prepare`, `test_spec_checks` | After `release-tools` |
| `TH/cases/ordinary-commands.toml` (additive); `X/test_schemas__agents_architect.py` | `lint-first`: 49 `command` values quoted; two tests and the docstring | - |
| `TDC` | `team-delivery-a`: T-DELIVERY, T-BRANCH. `team-delivery`: T-BRANCH's `runs`, T-NEVER, T-WAVE. `hand-commits-1`: T-NOTICE, T-GAP. `hand-commits`: T-ITEMS | By row and sentence, after the batch `co-spec-delivery-team` |
| `SP/commands/{survey,gate-wave,gate-release,gate-green}.md` | `hand-commits-1`: the first. `hand-commits`: the other three | The gate pages after the batch `co-spec-gates` |
| `SP/records/closure.md`; `SP/commands/release.md`; `SP/packaging/proof-team.md` | `team-delivery-a`: the Team use passage of the first; scenario 44. `team-delivery`: the second; scenario 23 | After `wf-release` and `team-handoff` in the first; after `release` and `hub-deliver` in the second |
| `SP/packaging/sample-project.md`; `SP/packaging/proof-{greenfield,brownfield}.md` | `proof-drivers`: one hunk of the first, with the sentence of `flags-duties` 3.5; the paragraphs of `RD` 3.3 | After `e2e-smoke` (4) in the first; wave 7's `proof-green` and `proof-brown` add theirs after |

### 1.3 The story-path statements of the wave (rule 1)

Every statement of story-path code a plan changes, with the test that holds it: the test passes at
the base and is not edited by the unit. Additions are in each plan's section 2.

| Unit | File | Statement | Held by, unchanged |
|---|---|---|---|
| `lint-first` | `H/registry.py`; `S/{artifacts,decisions,gate_evidence,unit_outcome}.py` | The element order of `RULES`; the six statements of its section 2 | `TH/test_{step_results,ordinary_commands}.py`, `TH/test_origin_verdict_runner.py::test_order`, `U/test_session_rules_rules_cmd.py`; `U/test_{catalogue_new,state_decisions,state_gate_evidence,checkpoint_mapping}.py` |
| `lint-close` | `R/step_results.py::_store` | The binding `stored =`, if it stands | `TH/test_step_results.py` |
| `team-delivery-a` | `D/pr.py` | A1 to A5 | `U/test_delivery_pr_{update,flow}.py`, `U/test_story_ready.py` |
| `team-delivery` | `GW`; `S/adoption.py`; `WJ`, `SJ`, `VJ`; `FR/steps.py` | B1 to B7 | `U/test_gate_wave_cli.py`; `survey-upkeep`'s `ad::table`; `wf-wave`'s and `wf-verify`'s tests, `T/lint/test_{wave,story,verify}_workflow.py`; `U/test_survey_plan_frame.py`, `U/test_worktrees.py` |
| `hand-commits` | `VD`; `S/story_unit.py`; `GL` | `_compute`'s call of `_rebuild`; the additions H3, H4, H9 | `U/test_verdicts{,_rest_perim}.py`, `U/test_team_handoff_*.py`, `tests/conformance/`; `U/test_story_{unit,ready}.py`; `U/test_gate_green.py` |
| `flags-duties` | `E/legs.py`, `E/run.py`, `E/probes/story.py` | C1 to C3 | `U/test_e2e_story_{legs,tier,driver,loader}.py`, `U/test_e2e_{probe,fixture}.py` |

`hand-commits-1`, `flags-duties-a`, `flags-duties-b`, `proof-drivers` and `docs-contrib` change no
statement of story-path code. **The real story run of rule 3** is owed, from its worktree before
it lands, by every unit of the table and by `flags-duties-a` and `hand-commits-1` (agent files);
`flags-duties` also owes `tier.py --legs behind-flag`. The orchestrating session makes them.

## 2. Planning groups

Three groups planned at once; the close read across them. **Tree close:** `lint-close` (now
`lint-first` and `lint-close`), `docs-contrib`. **Team:** `team-delivery`, `hand-commits`, each
now two keys. **Duties and proofs:** `flags-duties`, now three keys, and `proof-drivers`, which
fixes each driver's command and the record it leaves (`../wave-7/RESOLUTIONS-proofs.md` 3.1).
Each group's review is `REVIEW-<group>.md` and its record `RESOLUTIONS-<group>.md`.

## 3. Handed to this wave with no ledger entry

From `O4` 9.8, `O3` 9.6, `O5` 9.7, `../wave-2/ORDER.md` 9, the plans' sections 1.3 and 6, and the
records that wait for a landing (`rewrite/findings/pending/`).

| Thing | Unit | Where it is written |
|---|---|---|
| REL-5: `host.release(run, repo, tag, title, notes_file) -> str` in `D/host.py`, a part after `tag`, which ends M-HOST; built as on a yes of its probe | `team-delivery` | `O4` 9.8; `release.md` 1.3, 6; `RT` T1 |
| `gate wave`'s `pending` (T-WAVE) and TC-2; hand commits and claims in `SJ`; T-NEVER with D41's sentence on `hotfix/<version>` | `team-delivery` | `O4` 9.8; `team-claims.md` 1.3, 6; `wf-wave.md` 1.3; `O3` 9.6 |
| T-BRANCH (the next holder taking the pushed head, what arrived), `merged_by`; `D33-27`, part 5's scenario | `team-delivery-a`; `team-delivery` | `O5` 9.7 |
| The survey's `hand_commits` and its writer (`D33-5`); T-NOTICE's reading of `release.commit` and `release.landed` | `hand-commits-1` | `O5` 9.7; `team-claims.md` 1.3, 6 |
| The `flag` row of the type table of `skills/author/SKILL.md`; the story-writer's flag duty; what a flag duty asks of an agent | `flags-duties-a` | `O3` 9.6; `wf-feature.md` 1.3; `O5` 9.7 |
| The four further shapes of `sample-project.md` and the import fixture; the hub through every gate, `multi`, `verify` and `release` with no hand-made decision; the record of a session the driver ended; O-DRIVER around each session of a proof. `load`'s `extra` is not used: the proofs' shapes are built without `load` | `proof-drivers` | `O4` 9.8; `O5` 9.7; `RD` 5 |
| ES-1: `check.py e2e-smoke` runs `tests/e2e/smoke/run.py`; WV-6: step names declared outside `converge(`; the frame of `SP/topics/skill-file.md` as a clause of L-SKILL (SC-6) | `lint-first` | `O4` 9.8; `e2e-smoke.md` 6; `wf-verify.md` 6 |
| The per-method rows of the 62 new methods into `AF`; the 51 schema names from both sides; RT-F3, RT-F7, RT-F8; the four entries of `co-preview-lint` | `lint-close` | `../wave-2/ORDER.md` 9; `O5` 9.7; `rewrite/findings/pending/triage--co-preview-lint.json` |
| Ten ids the ledger does not hold yet, each triaged in `pending/triage--widen-<key>.json`: section 5 gives each its key | `lint-first`, `lint-close` | The pending records of those units |
| The `1.0.0` heading of `next/CHANGELOG.md`; the secrets of `release.yml` named in `RELEASING.md`, no value anywhere | `docs-contrib` | `O5` 9.7; `../wave-2/lint.md` 1.3 |

## 4. The units

Eleven keys. "After" names the units whose code the unit stands on: first the units and rounds of
earlier waves, then, after the semicolon, the units of this wave. A unit need not wait for them
to close: THE ORDER OF THE CUTS says, for each, which builders must be done at the cut and which
unit is met as a plan. The plan of every key is `<key>.md` in this directory.

| Key | Packages | Builds | Owns (in full: `paths.txt`) | After (earlier; inside the wave) |
|---|---|---|---|---|
| `lint-first` | B6 | The hook rows sorted into the order of the rules table, with the lint that keeps them; the Markdown readers on a stated grammar; six of ruff's seven findings cleaned and the table of tolerated findings held current; every half the base satisfies made two-sided and every waiting half a function behind one switch; `check.py e2e-smoke`; the frame in L-SKILL | `tools/check.py`, `T/lint/shipped_lint.py`, six new lint files, the breaks table, one cross test; the hunks of 1.2 | `lint`, `rules-order`, `origin-verdict`, `skills-control`, `origin-refusals`, `e2e-smoke`; - |
| `docs-contrib` | D3 | The five root documents in their final text; the lint that holds each to the tree; the cross test with the release tooling | The five documents under `next/`, three lint files, one cross test, one spec page | `ci`, `lint`, `release-tools`; `lint-first` |
| `flags-duties-a` | F4 | A section on feature flags in each of the 24 method files; L-FLAG and its row in both check tables; the type `flag` of the `author` skill | `T/lint/test_flag_duties.py`, the breaks table; the hunks of 1.2 | `skills-authoring`, `flags-story`, `flags-plan`, the agents; - |
| `hand-commits-1` | M4 | The library that lists the commits the factory did not make; the survey's report, `vsdd status` and the briefing; the checkpoint row that makes a gate's noted refusal a blocked run; the packet row and the change log's function; the keys of three schemas; a section of three reviewer methods | `S/{handcommits,status_hand}.py`, `FR/row_hand_commits.py`, its tests, fixtures and breaks table | `survey-build`, `release`, `team-claims`, `hub-state`, `flags-lifecycle`; `team-delivery-a`, `flags-duties-a` |
| `proof-drivers` | E3, E4 | One command that plays a proof from a script on a recipe's project; five scripts, five recipes, the brief; the record a run leaves; one check as code (P3REQ-02 part 4) | `E/proofs/` but the two files of checks, `E/briefs/`, four fixture directories, its tests and breaks table | `origin-proof`, `e2e-story`, `e2e-smoke`, `skills-control`, `importer`, `wf-feature`, `wf-release`, `hub-state`, `hub-run`, `hub-deliver`; `team-delivery-a` |
| `flags-duties-b` | F4 | The brief's eight scenarios, each a shipped script unedited in the harness, its tool answers measured through the real tool | `TW/flag_scenario.mjs`, `TW/flag.test.mjs`, two files of `U/` | `flags-story`, `flags-plan`, `flags-jobs`, `flags-lifecycle`, `flags-approve`, `wf-plan`, `wf-feature`, `wf-maintain`; `flags-duties-a`, `team-delivery` |
| `flags-duties` | F4 | The overlay of a story behind a flag, its loader, and the leg `behind-flag` of the story tier (part C; it keeps the unit's key) | The overlay, `E/fixtures/flag_layer.py`, `E/flag_leg.py`, two test files; C1 to C4 | `flags-story`, `flags-plan`, `flags-lifecycle`, `flags-approve`, `origin-proof`, `e2e-story`; `flags-duties-a` |
| `team-delivery-a` | M4 | Delivery on a team: the refusals, who merged and what landed, a merge the host makes later, a merge made outside the tool; the table that judges a story branch at a push, with the writer of the hand commits it brings in | `D/{branch,adopt,team}.py`, its tests and breaks table; A1 to A5 | `hub-deliver`, `flags-lifecycle`, `team-claims`, `team-records`, `delivery-pr`, `delivery-governed`; - |
| `team-delivery` | M4 | The rest of M4's delivery (part B; it keeps the unit's key): the survey's step for a story branch in one remote budget; a wave on a team; the hand items a delivery answers and the three scripts show; the host's release page (REL-5) | `FR/row_team_{delivery,blocks}.py`, three test files; B1 to B7 and the hunks of 1.2 | `team-handoff`, `team-claims`, `survey-build`, `survey-upkeep`, `release`, `wf-wave`, `wf-verify`, `flags-jobs`, `hub-gates`, `hub-run`; `team-delivery-a`, `hand-commits-1` |
| `hand-commits` | M4 | The gates' listing of hand commits with a patch each and the two refusals; the verdict's items at three perimeters; the story unit's items; the change log's row; the green gate's line beside a failure; a scenario a perimeter (part 2; it keeps the unit's key) | Three test files, two cross tests; H1 to H5 and H9 | `flags-story`, `team-handoff`, `release`, `wf-wave`, `wf-verify`, `flags-lifecycle`, `hub-deliver`; `hand-commits-1`, `team-delivery` |
| `lint-close` | B6 | The switch on and every half that waited; the per-method rows in one table; every check cell emptied; what pytest collects in CI and the workflow's shape; every documented event type emitted; an empty table of tolerated findings; the release tooling's three findings; the preview lint's four | Three new lint files; the hunks of 1.2 | `wf-spike-discover`, `wf-wave`, `wf-verify`, `wf-maintain`, `wf-feature`, `team-claims`, `release`, `origin-refusals`, `wf-release`, `hub-run`, `team-handoff`, `release-tools`, the round `ci-legs`; `lint-first`, `docs-contrib`, `flags-duties-a`, `flags-duties-b`, `flags-duties`, `hand-commits-1`, `hand-commits`, `team-delivery-a`, `team-delivery`, `proof-drivers` |

**Bytes shipped,** as the plans state them (D42): `team-delivery-a` and `team-delivery` about
38,000 together, most in the first; `hand-commits-1` about 27,000, `hand-commits` about 3,000;
`flags-duties-a` about 20,150; `lint-first` about 60 fewer, `lint-close` about 10 fewer; the
other four none. No plan shortens a file to fit the cap.

## 5. Findings: one unit each

A unit's ledger findings are its entries of `rewrite/findings/triage/widen-wave6.json`; a plan's
section 6 takes them from there. The file holds one unit an id; where a finding is built in parts
by two units, the second records its part in its own outcome file as "Built here: ...". After the
cuts of 9.1 the keys are these (`RESOLUTIONS.md` 3: the file is the orchestrating session's to
re-key):

| Unit | Ids it holds | Parts it records for an id another unit holds |
|---|---|---|
| `lint-first` | `LINT-F3`, `WR-lint-15`, `fix-lint-C2-1`, `S5B-agents-3`, `L2-b6-1`, `widen-agents-support-r3-C2-1`, `PR8-6`; from the pending records: `WR-spike-walled-C2-4`, `WR-agents-product-F1-3`, `WR-agents-product-F1-4`, `WR-agents-architect-7`, `WR-agents-architect-C2-1`, `widen-agents-product-r3-C1-2`, `OV-4`, `WB-skills-control-6`, `WR-spike-bounds-C1-6` | `LINT-F1`: six of the seven statements |
| `lint-close` | `LINT-F1`, `L2-catchup-fix-3`, `L2-c2-b6-fix-1`, `WR-ci-8`, `WR-ci-12`; from the pending records: `WR-agents-reviewers-C1-3`, `WB-prelude-4`, `fix-preview-C2-1`, `fix-preview-r2-C1-1`, `co-preview-lint-C1-1`, `co-preview-lint-C1-2` | - |
| `docs-contrib` | - | - |
| `team-delivery-a` | `d33-fix-2-C2-4`, `WB-delivery-pr-3` | `D33-17`: parts 1 to 4 and the table of 5 |
| `team-delivery` | `D33-17`, `D33-34`, `d33-fix-2-C2-1` | `D33-23`, part 3: the scripts' side at the three perimeters. `D33-26`, part 3 (`survey-upkeep`). `D33-27`, part 5's scenario (`release`), recorded when that unit has closed |
| `hand-commits-1` | - | `D33-23`: the library. `d33-fix-2-C2-2`: the survey's passage. The readers of `D33-17`, `D33-34`, `D33-27` part 5, `D33-5` |
| `hand-commits` | `D33-23`, `d33-fix-2-C2-2` | The readers in the gates and the story unit |
| `flags-duties-a` | `D31-5` | `D31-8` (`flags-story`): what each item asks of a reviewer |
| `flags-duties-b` | - | `d31-fix-2-C1-2` (`flags-story`): the scenario of the moved test |
| `flags-duties` | - | - |
| `proof-drivers` | - | `D36-13` (`origin-proof`): O-DRIVER around each session of a proof. `P3REQ-02` (`wf-feature`): part 4, as code. `P3REQ-03`, `P3REQ-05` part 9: the fixtures and drivers; the assertions are `proof-brown`'s (7) |

Findings the plans write that have no ledger id are cited by their labels and entered by the
builders in `extra-widen-<key>.json`: LC-2, LC-3 (`lint-first`); DC-F1, DC-OPEN-1
(`docs-contrib`); TD-1 (`team-delivery-a`); TD-2 (`team-delivery`); HC-5, HC-6, HC-7
(`hand-commits-1`); FD-1, FD-2 (`flags-duties-a`); FD-3 (`flags-duties`); PD-3, PD-4
(`proof-drivers`). Their takers are 9.8. Not written: LC-1 and LC-4 (the event is emitted; the
asked texts are granted); HC-1 to HC-4 (built: 9.2); PD-1 and PD-2 (the hunk is granted; the acts
are built). ST-4, ES-1, WV-6 and RT-F3, -F7, -F8 are labels of other units' plans, built here.
The ledger's bookkeeping is the orchestrating session's and no plan builds it: `WB-ci-1`,
`WB-gate-guard-2` and `WB-observe-5` are built under their wave-1 labels;
`fix-gate-registry-C2-2` is settled by D42; `WR-gate-guard-11` is closed by owner records.

## 6. Needs inside the wave

Units built at the same time cannot see each other's code (`../ORDER.md` 6). Every need below is
stated in the consumer's plan and in the provider's; where the words differ, these hold.

### 6.1 Promises

The consumer is cut without the provider's code. It codes against the signature, stands it in only
in its own tests, and holds the promise by the test named, which skips, naming the unit and the
promise, until both units are on one tree.

| # | Provider | Consumer | The promise | Test (the consumer writes it) |
|---|---|---|---|---|
| 1 | `lint-first` (its 3.2) | `docs-contrib` (its 4.2) | In `next/tools/check.py`: `SMOKE_EXITS: dict[int, str] = {0: "passed", 1: "failed", 2: "refused", 130: "interrupted"}`; `_smoke() -> int` returns no code outside its keys. `main` on an unknown word prints the line `usage: check.py [static \| e2e-smoke]`, returns 2 and runs nothing. `SL.COMPLETE`, `SL.plugin_tree`, `SL.changelog_problems`, `SL.mention_problems`, `SL.command_names`, `SL.dead_words`, `SL.dead_word_problems` keep name and signature. A lint file, `T/lint/test_lint_close_order.py`, keeps the rows of `RULES` in the order of `SP/tables/rules.toml` | `tf::check_exits` of `T/lint/test_docs_contrib_files.py`: the codes `CONTRIBUTING.md` names are `set(CK.SMOKE_EXITS)`; it skips, naming `lint-first` 3.2, until `CK` holds the constant. `docs-contrib` lands after `lint-first`, so it runs before the landing |
| 2 | `team-delivery-a` (its 3.2) | `hand-commits-1` (its 3.2, 4) | The closure's keys, written in `pr` mode by `closure_update`: `delivery.merged_by` = `{person, clone, how}`, `how` one of `gates`, `merge.<story>`, `host`, `outside`, `unreviewed`; `delivery.landed`, the commit ids the delivery put on the target's first-parent line, `[merged_sha]`, and `[]` when `unreviewed`; `delivery.hand_commits` = `[{commit, author}]`, `author` `Name <email>`, in the order brought in, each id once. An id is 40 or 64 lowercase hex, `^[0-9a-f]{40}([0-9a-f]{24})?$`. Absent keys read as the tool's merge and `[merged_sha]` | `X/test_team_delivery__hand_commits.py`, written by `hand-commits`: its legs 1 and 2 (after a real `pr` delivery the gate lists nothing; an `unreviewed` adoption is listed). `hand-commits-1` holds its reader meanwhile by `hl::examples`, on closures its builder `HP` writes with these keys |
| 3 | `team-delivery-a` (its 3.1, 3.6) | `proof-drivers` (its 4.3, 5.2) | `vsdd story deliver` answers `ok` true, exit 0, `state` `queued` with `pr`, `reviewed_sha` and `detail` when the host accepted the merge and has not made it. `story.js` then ends the run `partial` and opens no decision, with the summary "Story <id>'s pull request merges by itself at the host: <pr>. Run the story again to adopt the merge."; `vsdd status --json` then names a `next` of kind `workflow`. The next run's delivery answers `merged` | No cross test: the driver reads `status` alone. `tw:queued` (`team-delivery-a`) holds the script's end; `dr::loop_examples` (`proof-drivers`) holds the driver's act on such a snapshot, `drive` typed again, and `no_progress` when the fingerprint repeats. Owed: the first rehearsal with a remote shows whether the `gh` double ever queues |
| 4 | `hand-commits` (its 3.3) | `team-delivery` (its 4) | `vsdd gate wave` and `vsdd gate release` answer, under `metrics`: `hand_commits`, entries `{commit, author, subject, files, patch}`, `patch` the path of `hand.<12>.patch`, at most 50, oldest first; `hand_start`, a string; `hand_more`, the count of the commits beyond the 50. For a range that is rewritten or cannot be measured: `ok` false, exit 1, `metrics` `{}`, `error` beginning `history_rewritten:` or `history_unmeasured:`, no job | `hw::wave`, `hw::release` (`hand-commits`, which is cut After `team-delivery`): the real gate answer given to the shipped `wave.js` and `verify.js`. Meanwhile `tw:hand` and `tw:verify` (`team-delivery`) can the answer |
| 5 | `flags-duties-a` (its 3.1); `hand-commits-1` (its H8) | Each other | In `methods/review-story-diff.md` the two new sections stand directly before `## Do not`: `## Feature flags`, then `## Commits made by hand`. Each unit adds its own section by heading and touches no other line; the unit that lands second syncs and keeps both | `fd::clauses` (b): a section outside `## Steps` to `## Do not` is refused; `hm`: `## Commits made by hand` is the last section before `## Do not` |
| 6 | `team-delivery` (its 3.1, 3.6) | `flags-duties-b` (its 1.3, 4); `hand-commits` | Every answer of `vsdd story deliver` holds `hand_items`, a list of strings of the form `hand:<12 hex>`, a required key; the builder `DELIVERY` and the default of `TW/story_scenario.mjs` hold `hand_items: []`. In `story.js`: `isHand`, the `takeGreen` statement and the statement after the guard on `d.reviewed_sha` (`RT` P2); the `queued` line is `team-delivery-a`'s. `HC.PRESENTED` is `("story", "wave", "verify")` | `fs::<name>` (`flags-duties-b`), run again at its sync onto `team-delivery`: a scenario that fails there is corrected by `team-delivery`'s one-line hunk where it wrote an answer in full, else by `flags-duties-b` in a light round. `hw::presented` (`hand-commits`) |
| 7 | `flags-duties` (its 3.5) | `proof-drivers` (its section 2) | The sentence on `story-behind-flag` of `RD` 3.3, which `proof-drivers`' one hunk of `SP/packaging/sample-project.md` carries; `flags-duties` edits no line of that page. The overlay keeps `overlay.toml`; a proof's recipe holds `recipe.toml` | None: text. `pj::ties` holds that `load.py` refuses a recipe |

### 6.2 Rows

The provider builds the table; the consumer's line goes into it as written here.

| Table, and whose | Line | Whose line |
|---|---|---|
| The survey table of `FR` (rows found by module, run in module-name order: `row_hand_commits`, `row_team_blocks`, `row_team_claims`, `row_team_delivery`) | `Row("survey", "answer", "hand_commits", _notice)`; `RTD.branch` after `begin`; `RTB.units` after `answer`, before `team-claims`' row there | `hand-commits-1`; `team-delivery` |
| The checkpoint table of `FR` | `Row("checkpoint", "assess", "hand_history", _history)`; `RTD.held` after `answer` | `hand-commits-1`; `team-delivery` |
| The packet table of `FR` | `Row("packet", "review", "hand_commits", HC.packet)` | `hand-commits-1` |
| `RL.PARTS` (`release`) | `("page", "vsdd.gates.release_land:page"),` after `tag`'s row | `team-delivery` |
| `RF.SECTIONS` (`release`) | `("hand", "vsdd.state.handcommits:changelog"),` after `flags-lifecycle`'s row | `hand-commits` |
| `SR.SECTIONS` in `S/status_report.py` (additive) | `Section("hand", "vsdd.state.status_hand"),` | `hand-commits-1` |
| The `gh` double's commands | `("release", "create")`, `("release", "view")` | `team-delivery` |
| `T/lint/checks.toml`, `SP/tables/lint-checks.toml` | `[L-FLAG]`, `home = "tests/lint/test_flag_duties.py"`, `open = ""` | `flags-duties-a` |
| `LG.LEGS`, `LG.FLAGS`, the matrix `story` of `e2e.yml` | `behind-flag`; `FLAGS["behind-flag"] = ("--overlay", "story-behind-flag")` | `flags-duties` |
| A table of breaks two keys share (`U/team_delivery_breaks.json`, `U/hand_commits_breaks.json`, `U/flags_duties_breaks.json`, `T/lint/lint_close_breaks.json`) | The first key creates it; each later key adds its rows | In the order of the cuts |
| The dispatcher's commands; the corpus; `H/workflow-scripts.toml` | No unit of the wave registers a command, adds a corpus entry or ships a script | - |

### 6.3 After

The consumer calls code the provider must first write, or changes a file after it (1.2). THE ORDER
OF THE CUTS says what must be built at the cut.

| Consumer | Waits for | Why |
|---|---|---|
| `team-delivery` | `team-delivery-a`; `hand-commits-1` | `BR.{bring_in, left, asked}`, `remote.{heads, fetch_many}`, `TM.lost`, the schemas, `dl`, `tw` and the breaks table. `HC.unit_items(root, cycle, story, head, *, write=False) -> list[str]`; `metrics.{hand_commits, hand_more, elsewhere}` declared in `wave-gate-data` |
| `hand-commits` | `hand-commits-1`; `team-delivery` | `HC` whole. B1 and B2 in `GW`; the `hand:` statements of the three scripts; the bring-in that writes `delivery.hand_commits` with team use on and off |
| `flags-duties-b`; `flags-duties` | `flags-duties-a` | The sections: M3 and D4's sentence for the scenarios; the four agents' flag duties for the story the leg delivers |
| `docs-contrib` (its landing) | `lint-first` | Promise 1: it lands synced onto `lint-first`, so `tf::check_exits` runs |
| `lint-close` | Every other key | It judges what each adds; `lint-first`'s switch and functions |

**Not waiting.** `lint-first`, `docs-contrib` (its cut), `flags-duties-a` and `hand-commits-1` wait
for no unit of this wave. `proof-drivers` waits for none: promise 3 is met as a plan.
`team-delivery-a` waits for none. `flags-duties` needs nothing of `flags-duties-b`.

### 6.4 What units of waves 3 to 5 that are not closed owe this wave

Each is the provider's promise as its plan and its wave's order file fix it. "Built": the consumer
is cut from a tree that holds the provider's built code. "Plan": it is cut without it.

| Provider | Consumer | The thing, by name | At the cut | Tests that skip until both stand | Owed at the meeting |
|---|---|---|---|---|---|
| `origin-refusals` (4) | `lint-first` | In `R/step_results.py::_store`, the call of `step_store.store_step` gains `origin=getattr(ctx, "origin", None)` and no rule but `script-origin` reads the verdict otherwise; the binding `stored =` goes with it (9.3) | Plan | The live clause of `order::readers` | That clause run; the row of `RUFF_KNOWN` removed by the unit synced second |
| `e2e-smoke` (4) | `lint-first`; `proof-drivers` | `tests/e2e/smoke/run.py`, no argument, exits 0, 1, 2, 130; `--list` exits 0. D6's definition of a prompt count; its hunk of `sample-project.md` lands first | Plan | `X/test_e2e_smoke__lint_close.py`, until the runner stands | Its first run; `proof-drivers`' hunk written after `e2e-smoke`'s |
| `release-tools` (5) | `docs-contrib` | `tools/release.py prepare <x.y.z> [--claude BIN] [--root DIR]`, `notes [<x.y.z>]`; `release.yml` on push to `main` and `develop`, the eight job ids, `skip_e2e`, the two secrets. P1: one bare `## 1.0.0`, `plugin.json` at `1.0.0`, no tag and no `[Unreleased]` answers `prepared`, `files.changelog` `already`, `TESTED_THROUGH` written (9.6) | Plan | `xr`, until both files exist | `xr`'s first run, `xr::first_release` in it; `RELEASING.md` read against both |
| `release-tools` (5) | `lint-close` | `tag_name(version)` = `vsdd-factory--v<version>`; `x3::after_prepare`, `x3::spec_checks` | Built | None | The two hunks of `U/test_release_tools_x3.py` |
| `survey-build` (3) | `hand-commits-1`; `team-delivery` | The story as a frame; rows after `begin`, `answer`, `assess`; `FR.units.cycle_units`; `WT.{target_of, hotfix_branch}` | Built (closed, on the stack) | None | - |
| `release` (4) | `hand-commits-1` | `closure(C, "release")["release"]`: `commit`, `landed: [{branch, commit, pr}]`, `approved`; a row of `RF.SECTIONS` is `fn(root, cycle, *, repo="") -> list[str]` | Plan | None: its builder writes such a closure | `hg::release_real` in `hand-commits` |
| `release` (4) | `team-delivery`; `hand-commits` | `RL.PARTS`, its markers, `Step(done, wait, error)`, `Rel`, the M-HOST statement, `RF.changelog`, `release_cmd_project.make`. `Landing.commit` in `pr` mode: the host's merge commit, or the head `R` (`RT` P7) | Built | None | Which commit it holds, read on its built tree and written into the notes of both cuts |
| `team-claims` (4) | `team-delivery-a`, `team-delivery`; `hand-commits-1` | `claims.{team_on(root), state_of(root, cycle, story), read(root, cycle, scope)}`; the survey's `elsewhere`; `RULES["here"]`; `starts`; `U/_team_claims.py`. The property `hand_commits` of `survey.schema.json` | Built; a plan for `hand-commits-1` | None | - |
| `hub-deliver`, `flags-lifecycle` (5) | `team-delivery-a` | The statements of `D/{deliver,pr,remote,governed,checks}.py` with `home=None`; `deliver.home_of(root, story) -> Site`; H2 in `PR.body` | Built | None | `hub-deliver`'s table of breaks after A1 to A5 |
| `team-handoff` (5) | `team-delivery`; `hand-commits` | `HO.hand_off(root, cycle, story, *, strict=False) -> dict`, which sets `delivery.pushed`; `vsdd claim release <scope> [--cycle <id>]`. `VD._rebuild`'s keyword `given=None` and its branch | Built | None | `U/test_team_handoff_*.py` on `hand-commits`' tree |
| `flags-story`, `flags-plan` (3); `flags-jobs` (4) | `flags-duties-b`, `flags-duties`; `hand-commits` | `gate red`, `gate green`, `metrics.flags`; F-REQUIRE's M2; `FL.fill(root) -> dict`; a due flag's finding. `VD._rebuild(..., extra=)`, `SU.build`'s `review_items` statement | Built; names alone for `flags-duties-a` | None | - |
| `flags-lifecycle`, `flags-approve` (5) | `flags-duties-b`; `flags-duties`; `hand-commits-1` | `merge.flag-<stem>`, M4, the cleanup story; `approve` taking `flags=<source>`, `flags_needed`, M1. `detail["_kind"]`, `detail["_unit"]` | `flags-lifecycle` built and `flags-approve` a plan for `flags-duties-b`; both built for `flags-duties`; a plan for `hand-commits-1` | `rl::approval`, while `KINDS["spec"]` takes no `flags` | Its first run |
| `wf-wave`, `wf-verify`, `wf-feature`, `wf-maintain` (4) | `team-delivery`, `hand-commits`; `flags-duties-b` | `WJ`, its stop on `pending`, `review(k)`; `VJ`'s `review(k)`; their scenario modules. `runFeature`, `runMaintain` | Built | None | Their tables of breaks after B4 to B6 |
| `survey-upkeep` (3); `flags-jobs` (4), `hub-gates`, `hub-run` (5) | `team-delivery`; `hand-commits` | `adoption.RULES`, the key `adoption`. `GW._measure`, `_settle`, `GR._measure` and `GL` after their hunks | Built | None | - |
| `origin-proof` (5) | `proof-drivers`; `flags-duties` | `options["extra_argv"]`; the entry's `origin`; `OD.judge(verdicts) -> dict`; `OD.check_origin_driver(evidence) -> Result`, last in `probe_for`'s lists | Built | None | The names of `proof-drivers` 4.3 that differ, in its return |
| `hub-state` (4), `hub-run`, `hub-deliver` (5) | `proof-drivers` | `vsdd init --hub --member <name>=<path>`; `vsdd repos scan --list`; `/vsdd-factory:setup --hub`, `/vsdd-factory:multi`; a member's view of `delivery.mode`; delivery in a member | Plan | `pj::hub`, until `dispatch.commands()` holds `repos scan` and `init` takes `--hub` | `pj::hub` and the script `brown-hub` read against the built commands |
| The round that emits `commit.made` | `hand-commits`; `lint-close` | The event is written where a gate records the head it measured (9.5) | Built (sealed) | None | H9's place; `events::live` |
| The round `ci-legs` | `lint-close`; `docs-contrib` | 9.4 | Built (sealed) for `lint-close`; a plan for `docs-contrib` | None | `tf::ties` at `docs-contrib`'s sync onto it |

The environment of a test that meets the hook runner or `bin/vsdd` is `O3` 6.4.

## 7. The seam

None. Every mechanical change that more than one unit of the wave needs has one owner, and the
units that need it are cut After that owner: `lint-first` (the switch `CK.COMPLETE`, the readers,
the sorted rows); `team-delivery-a` (`BR`, `TM`, the closure's keys); `hand-commits-1` (`HC`, the
schema keys); `flags-duties-a` (the sections, `[L-FLAG]`). The close-out batches and the two
rounds that touch a file of the wave (`ci-legs`, the round that emits `commit.made`) land first
as light rounds of their own. No `widen-fix-open` run in a worktree `seam-<n>` is asked for.

## THE ORDER OF THE CUTS

A unit is cut when the builders named here are done (the mark `built`), from the tree named. "The
stack's top" is the top of the stack of closed levels, or the trunk once the stack has landed. A
join names its trees in the order they are joined; a unit that has landed by then is in the trunk
below the join. "Coded against a plan" names what is not code on that tree. A unit is synced onto
each unit of its After cell when that unit closes; what is owed then is the last column.

| Key | Cut when these builders are done | From which tree | Coded against a plan | Tests that skip until | Owed at the meeting |
|---|---|---|---|---|---|
| `lint-first` | None: at once | The stack's top | `origin-refusals`, `e2e-smoke` (6.4); the units of 1.2 that change other statements of its files | The live clause of `order::readers`, until `rules/step_results.py` holds the `getattr` form; `X/test_e2e_smoke__lint_close.py`, until the runner stands | That clause run; the row of `RUFF_KNOWN` removed by the unit synced second; its holders where both changes stand; `rules-bash`'s two rows moved as `order::live` prints; the real story run |
| `docs-contrib` | None: at once | The stack's top | `lint-first` (6.1, row 1); `release-tools` (6.4) | `tf::check_exits`, until `CK.SMOKE_EXITS` stands; `xr`, until `tools/release.py` and `release.yml` stand | It lands after `lint-first`, synced onto it; `xr`'s first run with `release-tools`; `tf::ties` after the round `ci-legs` |
| `flags-duties-a` | None: at once | The stack's top, with the batches `co-methods` and `co-spec-delivery-team` on it | `flags-story`, `flags-plan` (names); `hand-commits-1` (6.1, row 5) | None | Synced onto the batches `co-skills-lint` and `co-tests-late` before it lands; in `review-story-diff` the unit that lands second keeps both sections; the real story run |
| `hand-commits-1` | `survey-build` (closed, on the stack) | The stack's top, with the batch `co-spec-delivery-team` on it | `team-delivery-a` (6.1, row 2); `release`, `team-claims`, `flags-lifecycle`, `hub-state` (6.4); `flags-duties-a` | The hub's line of `hr::packet`, until `vsdd.hub` imports | Its readers against closures the real delivery and release write (the cross test is `hand-commits`'); the real story run |
| `proof-drivers` | `origin-proof` | `origin-proof`'s built tree, with the batch `co-e2e` on it | `hub-state`, `hub-run`, `hub-deliver`, `wf-release`, `wf-feature`, `e2e-smoke` (6.4); `team-delivery-a` (6.1, row 3) | `pj::hub`, until the hub commands stand | `pj::hub` and `brown-hub` at its sync onto `hub-run` and `hub-deliver`; N1 to N12 as built, for wave 7; the rehearsals of `LAUNCH-NOTES.md`, none a condition of its close |
| `flags-duties-b` | `flags-lifecycle`, `wf-feature`, `wf-maintain`, `flags-duties-a` | A join of the built trees of `flags-lifecycle`, `wf-feature`, `wf-maintain` and `flags-duties-a`, in that order | `flags-approve` (6.4); `team-delivery` (6.1, row 6) | `rl::approval`, while `KINDS["spec"]` takes no `flags` | `rl::approval` run with `flags-approve`; `fs` again on `team-delivery`'s `story.js` |
| `flags-duties` | `flags-approve`, `origin-proof`, `flags-duties-a` | A join of the built trees of `flags-approve`, `origin-proof` and `flags-duties-a`, in that order, with the batch `co-e2e` on it | None | None | The three lines of `LEGS`, `FLAGS` and the matrix with wave 7's leg `team`, `team` last; the real story run and `tier.py --legs behind-flag` |
| `team-delivery-a` | `hub-deliver` | `hub-deliver`'s built tree, with the batches `co-state` and `co-spec-delivery-team` on it | `hand-commits-1` (nothing in code) | None | `hub-deliver`'s and `delivery-pr`'s tables of breaks; the real story run |
| `team-delivery` | `team-delivery-a`, `team-handoff`, `hand-commits-1`, `wf-wave`, `wf-verify`, `survey-upkeep`, `release`, `flags-jobs`, `hub-gates` | A join of the built trees of `team-delivery-a`, `team-handoff`, `hand-commits-1`, `wf-wave` and `wf-verify`, in that order, with the batch `co-tests-small` on it | `hand-commits` (6.1, row 4) | None | The probe of REL-5, and its light round on a no; `Landing.commit` as `release` built it; the one-line hunks of canned delivery answers, by file; `fs` of `flags-duties-b`; the real story run |
| `hand-commits` | `team-delivery`, `flags-story`, `team-handoff` | `team-delivery`'s built tree, with the batch `co-spec-gates` and the round that emits `commit.made` on it | None | None: both cross tests run on this base | The verdict tests where the three keywords of `_rebuild` stand; `hg::release_real` against `Landing.commit` as built; the real story run |
| `lint-close` | `lint-first`, `docs-contrib`, `flags-duties-a`, `flags-duties-b`, `flags-duties`, `hand-commits-1`, `hand-commits`, `team-delivery-a`, `team-delivery`, `proof-drivers`, `wf-spike-discover`, `wf-wave`, `wf-verify`, `wf-maintain`, `wf-feature`, `team-claims`, `release`, `origin-refusals`, `wf-release`, `hub-run`, `team-handoff`, `release-tools` | A join of the built trees of `hand-commits`, `flags-duties-b`, `flags-duties`, `proof-drivers`, `docs-contrib`, `lint-first`, `wf-release`, `wf-spike-discover`, `wf-maintain`, `wf-feature`, `release-tools` and `origin-refusals`, in that order, with the batches `co-load-tests`, `co-skills-lint`, `co-preview-lint`, `co-tests-small`, `co-check-bound` and `co-tests-late` and the rounds `ci-legs` and of `commit.made` on it | None | None | With the switch on, a check that fails on another unit's file is that unit's light round; `[L-DOC].open` with `docs-user-1` (7); the new check names of `ci.yml` for the branch protection; the real story run if the binding of `_store` was dropped |

`hand-commits`' tree holds `team-delivery`'s, and so both first parts, `team-handoff`, `hub-run`,
`release`, `team-claims`, `wf-wave` and `wf-verify`.

**What can be built at the same time.** At once: `lint-first`, `docs-contrib`, `flags-duties-a`;
beside them `hand-commits-1`, once `survey-build` is on the stack, and `proof-drivers`, once
`origin-proof`'s builder is done: it writes no file another unit of the wave writes. Then
`flags-duties-b` and `flags-duties`, beside each other and beside `team-delivery-a`. Then
`team-delivery`; then `hand-commits`; last `lint-close`.

**Chains.** The longest inside the wave is four cuts: `team-delivery-a`, `team-delivery`,
`hand-commits`, `lint-close`, behind wave 5's `hub-deliver` and `team-handoff` (chain 1 of
`../ORDER.md` 8). A free place goes first to `hand-commits-1` and `team-delivery-a`: wave 7's
`proof-team-2` waits for `team-delivery` and `hand-commits`, and `proof-green` and `proof-brown`
for `proof-drivers`.

**At a meeting.** A cross test runs once both its units are on one tree; a failure there is
settled by the unit whose code departs from the promise as section 6 words it. A unit synced onto
a provider that built another name than the plan gave is corrected in a light round, one fix and
one confirmation.

## 9. Decided at the close, and texts the plans cite

Each passage is part of the plan that cites it.

### 9.1 The units made at the close

| Planned as | Keys | What each holds |
|---|---|---|
| `lint-close` | `lint-first` | `lint-first.md`: part A of the group's plan, less `ci::collect`, `shape_problems`, the live check of the event types and the binding of `_store`. Tests T1 to T12 and T14 to T17, in files `T/lint/test_lint_close_{order,markdown,halves,frame,events,cmd}.py`; it creates `T/lint/lint_close_breaks.json` |
| | `lint-close` | `lint-close.md`: part B, with those four, RT-F7 and RT-F8, and the four entries of `co-preview-lint`. Tests T13 and T18 to T23 |
| `team-delivery` | `team-delivery-a` | `team-delivery-a.md`: part A of `RT`: `D/{branch,adopt,team}.py`, A1 to A5, the schemas, the `queued` line of `SJ`. Tests `dl`, `br`, `tw:queued`; it creates `U/team_delivery_breaks.json` |
| | `team-delivery` | `team-delivery.md`: part B: the survey rows, B1 to B7, `hand_items`, the `hand:` statements of the three scripts, REL-5. Tests `sv`, `wv`, `rl`, `dl:items`, `tw:wave`, `:arrived`, `:hand`, `:verify` |
| `hand-commits` | `hand-commits-1` | `hand-commits-1.md`: part 1: `HC` whole (with `failure_line`), `RH`, `SH`, H6 to H8. Tests `hl`, `hr`, `hm`; it creates `U/hand_commits_breaks.json` |
| | `hand-commits` | `hand-commits.md`: part 2: H1 to H5 and H9 (HC-4). Tests `hg`, `hi`, `hw`, the two cross tests |
| `flags-duties` | `flags-duties-a` | `flags-duties-a.md`: part A: the 24 sections, L-FLAG, A1 to A4. Tests `fd`; it creates `U/flags_duties_breaks.json` |
| | `flags-duties-b` | `flags-duties-b.md`: part B: the eight scenarios. Tests `fs`, `rl` |
| | `flags-duties` | `flags-duties.md`: part C: the overlay, its loader, the leg; C1 to C4. Tests `ov`, `lg` |

A part is a unit and not one unit synced twice: a second build in the same key has no mark
`built` of its own, and the later parts and wave 7 need the first's. `proof-drivers` is one unit:
its hub half is data (the recipe `hub`, the script `brown-hub`) and one test, `pj::hub`, which
skips until the hub commands stand; nothing of it is cut twice. Where a group record or a plan of
another wave says "part A", "part B", "part 1", "part 2" or "part C", it means the key of this
table.

### 9.2 HC-1 to HC-4: who builds each, and the promise in wave 7's words

Wave 7's `proof-team-2` rests its scenarios 34, 35 and 38 on four things. All are built in 1.0:

| Item | Built by | Where | Test, break |
|---|---|---|---|
| HC-1: `wave.js` names each `hand:<12>` of `g.metrics.hand_commits` with its `patch` in the review's prompt and returns as `coverage_missing` those not `checked` in the pass | `team-delivery`, B5 | `WJ`, `review(k)` (`RT` P2) | `tw:hand`; `coverage_missing: []` returned |
| HC-2: the same statements in `verify.js` | `team-delivery`, B6 | `VJ`, `review(k)`, one named hunk, with `T/lint/test_verify_workflow.py` | `tw:verify`; the same in `VJ` |
| HC-3: a delivery's hand items reach the story's scoped review, with flag items on | `team-delivery`, B5 and `hand_items` | `SJ`, `DV` (`RT` P2) | `dl:items`, `tw:arrived`; `takeGreen` replacing them |
| HC-4: a failed green result names each hand commit of the story's `delivery.hand_commits` beside the failure | `hand-commits`, H9, with `HC.failure_line` of `hand-commits-1` | `GL._measured` | `hg::green`; H9 dropped |

**For wave 7** (its `ORDER.md` 6.4 quotes HC-1 with a clause this wave builds elsewhere): the
items and `coverage_missing` are the script's. That a wave or a verify run "ends `blocked`,
`environment` on a gate `error` beginning `history_`" is the checkpoint's, not `wave.js`'s: the
gate notes its refusal, `hand-commits-1`'s checkpoint row opens `blocked.<unit>` with the reason
`environment`, and `checkpoint` answers `blocked` whatever `--outcome` says (`RT` P3). It is seen
only through the real `checkpoint`; a dump of `wave.js` alone on a canned `history_` answer shows
the script ending through `--outcome failed`. HC-4 in the words s35 asserts: the real `vsdd gate
green` answer after the survey brought the commit in has `passed` false; `failures[0]` is the
gate's own line, which for a changed frozen test holds its path; the next line holds the commit's
first 12 hex. With team use off the same survey row brings the commit in (s38).

No conflict was found with the ruling that gave the four their builders.

### 9.3 The call of `_store`, and the table of tolerated ruff findings

One statement is changed by two units in the same place: in `R/step_results.py::_store`,
`stored = step_store.store_step(...)`. `origin-refusals` (4) changes the call. So that
`lint-first` is cut at once, **`origin-refusals` makes the whole change**: its call gains
`origin=getattr(ctx, "origin", None)` and loses the binding `stored =`, in that unit's own build
or fix round (a line of its launch notes: `RESOLUTIONS.md` 3). `lint-first` does not touch the
file. `CK.RUFF_KNOWN` keeps the row `rules/step_results.py: F841` while ruff reports the finding,
and `lint-first`'s T15 holds the table current both ways, so the tree where the binding is gone
fails on the stale row until it is removed: by `lint-first` in its own file where it is synced
second, by `origin-refusals` as a named hunk of `CK` (one row; `paths.txt`) where that unit is.
If `origin-refusals` closes with the binding standing, `lint-close`, which is cut After it, drops
it as a second change of the statement and holds `RUFF_KNOWN == {}` (`done::ruff`).

### 9.4 The round `ci-legs`

The orchestrating session's, not yet written. What this wave needs of it, for its launch file:
it changes `next/.github/workflows/ci.yml` and `T/lint/test_ci_workflow.py` (`B7_JOB_IDS`, the
matrix of `jobs["unit"]`, the check names) and nothing `lint-first` changes; it stands below
`lint-close`, which writes `shape_problems` and `ci::collect` for the split file. A new
`test_*.py` under a directory a leg runs falls in exactly one leg with no edit of `ci.yml` (legs
by directory, or by a rule over paths, never by a list of files): else every unit that adds a
test file fails `ci::collect` at its sync. It keeps the job `workflows` and its `node --test`
line, which `docs-contrib`'s `tf::ties` reads. It names the new required check names; listing
them in the branch protection is a person's setting (`RESOLUTIONS.md` 3).

### 9.5 `commit.made`, and the four hunks `lint-first` and `lint-close` asked for

`commit.made` is emitted in 1.0, by a light round of the orchestrating session on the gate
library, cut once `flags-story` is built: the event is written where a gate records the head it
measured, and the two dashboard panels' descriptions are corrected. So no event type is exempt:
`lint-first` builds `SL.never_emitted_problems` with fixtures and ships no exemption;
`lint-close`, above the round, asserts it live. Granted as named hunks: the two tests and the
docstring of `X/test_schemas__agents_architect.py`; the 49 `command` values of the corpus, each
bare `{root}` single-quoted, the builder showing once that each entry gets the same verdict bare
and quoted on a root without a space; the sentences of `SP/packaging/check-command.md` and
`SP/topics/skill-file.md` (`RS` 4, item 4) (all `lint-first`); `tools/build.py::is_reviewer`, the
tier clause, with a test that the six rostered reviewer agents carry `## Severity`
(`lint-close`). The column of `WB-prelude-4` is `findings = true` in `SP/tables/methods.toml`.
`H/registry.py` stays on `../additive-files.txt`: a later rule row goes to its place of
`SP/tables/rules.toml`, and `T/lint/test_lint_close_order.py` prints the move a sync left; off
the list such a sync would only stop for a hand merge. No test of `T/lint/test_hooks_wiring.py`
pins the order in which rows landed (`test_shape` computes from the registry): the hook core
stays closed and no hunk is given there.

### 9.6 WAVE 5 AS READ, checked against wave 5 as its close left it

Every row marked "no" in the plans' tables was read again against `O5`, `../wave-5/paths.txt`
and the plans of `hub-deliver`, `team-handoff`, `flags-approve` and `team-mint`; `RESOLUTIONS.md`
6 lists each row with what was found. What changed a plan of this wave: every `home=` statement
of `D/`, the hunks of `G/release*.py`, `RF` and `WT.unit_tree` are `hub-deliver`'s; `HO.hand_off`
writing `delivery.pushed`, `vsdd claim release`, the hunks of `S/unit_outcome.py`,
`S/gate_evidence.py` and of `VD._rebuild` are `team-handoff`'s; H1, `approve` taking `flags=`, is
`flags-approve`'s; `S/decisions.py` has three changers in wave 5. One thing is still in no plan
of wave 5: P1, the changelog of the first release (6.4); it is carried to `release-tools`'
launch, and `docs-contrib`'s `xr::first_release` holds it at the meeting.

### 9.7 Ruled, and the limits stated

Built at these answers; none is open. A person names the intent of a flag request (`flags-duties-a`
D4); that `feature route` could take the kind from `flag_change` is not built in 1.0. The cost of
a seventh story leg is accepted. A hub's members deliver locally in the brownfield proof's hub
run, a limit of the proof and not of the product; the pull request double keyed by repository is
not built in 1.0. No real run is a condition of `proof-drivers`' close. The checks of a proof's
run are wave 7's: `proof-drivers` builds `P3REQ-02` part 4 as code and the fixtures and drivers
of `P3REQ-03` and `P3REQ-05` part 9, whose assertions are `proof-brown`'s. Until the user
answers, no perimeter reviews a hand commit of a hub's member, and the packet says so. "Wave 6
green" accepts the one `SKIP` line of `gen_reference --check`, which names `docs-user`:
`docs-user-1` (7) removes it by shipping `tools/gen_reference.py`. The questions that are the
user's, each with the default built, are `RESOLUTIONS.md` 5.

### 9.8 Handed to wave 7 and later

| Thing | Taker | Where it is written |
|---|---|---|
| The record `proof.json`, `RC.read`, the driver's command, N1 to N12 as built; the names of `RD` 5, item 5 | `proof-green`, `proof-brown` (7) | `proof-drivers.md` 3; `../wave-7/RESOLUTIONS-proofs.md` 3.1 |
| HC-1 to HC-4 as 9.2 words them; scenarios 23 and 44; the names of `../wave-7/RESOLUTIONS-teamproof.md` 3.5 as built | `proof-team-2` (7) | 9.2; the two plans of each team unit |
| `SL.link_targets`; `[L-DOC].open` with one clause left; the docstring of `TestCommandShape`; `DL.{count_problems, staging_problems, heading_problems}`, `WAITS`; DC-F1, the map's line for `docs/team.md` | `docs-user-1`, `docs-user-3` (7) | `lint-first.md` 3.3; `lint-close.md` D16; `docs-contrib.md` 6 |
| The leg `team`, last in `LEGS`, `FLAGS` and the matrix | `proof-team-2` (7) | `flags-duties.md` 3 |
| PT-3 (M6: the notice of `init` on state written on another clone), a light round of the orchestrating session before the proofs' commit and before `proof-team-3` is cut; no unit of this wave builds it or changes its file | The orchestrating session | `../wave-7/RESOLUTIONS-teamproof.md` 2.4, section 4 |
| FD-1 (F3, G5, W6); FD-2 (K2); FD-3 (E2, B6, R1); HC-5, HC-6 (G7, W12); HC-7, TD-2 (S3); TD-1 (M4's open list); LC-2 (A6b); LC-3 (B6); PD-3 (G4a); PD-4 (E2); DC-OPEN-1 (D3) | `close-out` or the spec round: `RESOLUTIONS.md` 7 | The plans' sections 6 |
