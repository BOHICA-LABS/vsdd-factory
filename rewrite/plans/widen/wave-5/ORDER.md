# Wave 5: units, the needs, the cuts and the findings

The fifth wave of `../ORDER.md` (section 4, the table "Waves 4 to 7 and the end"), in the detail its
builders and its landings need. Started by the orchestrating session on 2026-12-01 for the planners
(sections 1 to 3 are its text, kept and corrected); rewritten at the planning close of wave 5, on
2026-12-02, from the ten plans of this directory and `../wave-4/hub-gates.md`, the three group
reviews, the three group records and `REVIEW-cross-groups.md`, with the 31 notes of
`../launch/plan-wave5-close.json` taken as decided. One line per finding is in `RESOLUTIONS.md`, with
the lists the orchestrating session acts on. What a unit's launch carries is `LAUNCH-NOTES.md`; who
owns which path is `paths.txt`. Paths are abbreviated as in `../ORDER.md`; also `SP` = `rewrite/spec`,
`O3`, `O4` = `../wave-{3,4}/ORDER.md`, `L4` = `../wave-4/LAUNCH-NOTES.md`, `FR` = `S/surveys`, `SH`,
`VH` = `S/hub.py`, `V/hub.py`, `WT` = `S/worktrees.py`, `DEC` = `S/decisions.py`, `GW`, `GR`, `GS` =
`G/gate_{wave,release,sweep}.py`, `GH`, `TJ`, `GI` = `G/{hubgate,treejob,gate_integration}.py`, `RL`,
`RF` = `G/release{,_files}.py`, `TC`, `SCK`, `LC` = `V/flags/{tree_checks,story_checks,lifecycle}.py`,
`RW` = `FR/row_flags_life.py`, `MT` = `S/minting.py`, `SM` = `E/smoke`, `X` = `T/cross`. A plan named
alone is `<key>.md` here, `../wave-4/<key>.md` for a unit of wave 4, `../wave-3/<key>.md` for one of
wave 3.

The group records are `RESOLUTIONS-{proof,records,hub}.md`. The plans cite them as `RP`, `RR` and
`RH`; **in the Hub group's files `RR` means `FR/row_release.py`**, so this file and the launch notes
spell the records' names out. Each record opens with a paragraph that says what the close changed
in it. **Where a group record and this file differ, this file holds.** Where a plan cites
"`ORDER.md` 1", "1.1", "6", "8" or "9.x" (or `O5`), it means this file; the master is `../ORDER.md`.

**The base.** The plans were written against the trunk and the top of the stack of closed levels,
`df1669a3` (2026-12-01). A plan stays written against the promise of a unit that is not on the
stack; it is corrected for what that unit built when its own unit is cut.

**What the close changed.**
- The wave has **eleven keys** (section 4). Three units were cut apart (9.1): `team-records` in
  three (`team-records`, `team-handoff`, and `team-mint` for T-MINT at the five other minting
  sites), `hub-run` in two (`hub-run`, `hub-deliver`), `flags-lifecycle` in two (`flags-lifecycle`,
  `flags-approve`). The first unit of each keeps the old key, so every file name a plan had given
  it stands.
- A unit is cut when the builders of the units it calls are done, or at once against a plan where
  it needs names alone, and is synced onto each when that unit closes. Section 8 gives the cut of
  every key; no stack order is fixed beyond it.
- `hub-run` is first in `G/fixstories.py` and `team-handoff` second (9.2). The flag rows at a hub,
  the `repo` of a cleanup story and `HubError` in the two catchers have owners (9.2, 9.3).
- No seam is needed (section 7).

## 1. What the planners plan against

- **The code** is the trunk commit and the top of the stack that the launch names. The trunk holds the
  thin slice, complete, and fifty-five levels of the widening; above it stands one stack of closed
  levels (`rewrite/STATE.md` names them in order), which lands as one. Where the code and a plan
  differ, the code holds.
- **Promises.** What is on neither is read from its plan, never from a worktree's unfinished code. A
  unit's promise is sections 1 (what it leaves to whom) and 3 of its plan with sections 6, 8 and 9 of
  its wave's order file; what closed units handed on is in `L4`, `../wave-3/LAUNCH-NOTES.md` and
  `rewrite/findings/pending/outcomes--orchestrator-<name>.json`. Not closed when the wave was
  planned: of wave 3, `survey-build`, `rules-bash`, `wf-spike-discover`, `team-harness`,
  `survey-upkeep`, `flags-story`, `flags-plan`; of wave 4, every unit but `e2e-story`. What each owes
  a unit of this wave is 6.4. `hub-gates.md` stands and is not planned again: it is corrected through
  its bullets of `LAUNCH-NOTES.md` (9.5).
- **The findings** a unit takes are section 5.
- **The fence.** Each unit owns what its row of section 4 names and its lines of `paths.txt`. Every
  other file a unit of this wave changes is closed but for the hunk 1.1 names. The tables of `FR`,
  `status`, `doctor` and the gates take rows (6.2). Closed to all: the hand-written prelude, at its
  cap of 400 lines, `TW/harness.mjs`, `TW/universal.test.mjs` and `tools/{build,check}.py` but for
  the two statements 9.6 gives `release-tools`, every shipped script but `ingest.js`, the hook core,
  `C/dispatch.py`, `S/survey.py`, the test project builders. The rest of `../SHARED-FILES.md` holds.
- **The story-path rule** holds as `O3` 1 states it, with its three rules: the changed statements
  listed with the tests that hold them (1.2); no statement changed by two units, the second in a
  file synced After the first (1.1); the real story run from its worktree before it lands, for a
  unit that changes story-path code, a rule, a workflow script or an agent file.
- **Decisions and platform facts since wave 4 was planned.** D42 (`SP/decisions-later-2.md`) is the
  last decision: the shipped plugin holds at most 10 MB (10 x 1024 x 1024 bytes) and 256 KB a file; a
  plan states the bytes its unit ships and shortens no file to fit. Of D41, answers 2 and 3 bear on
  `wf-release` and a release at a hub, answer 16 on `hub-run`'s hunk in `P/skills/setup/`. No platform
  item is newer than 109. Open with the user and assumed by no plan: the backstop of D36, clause 2
  (`D36R-F-1`); the questions of `RESOLUTIONS.md` 5, each built at its default. From the rounds closed
  on the stack: `env start` for a subject that is no story id requires `--head <commit>`; the
  integration worktree under the delivery lock has one home, `gatelib.integration_under_lock`; a
  child `story` run of a delivered story returns `done` with the closure's `merged_sha` and `pr`;
  vsdd reads an option by its whole name only; no test pins a count of the command registry; the
  marker battery, `U/test_index_wall_markers.py`, runs every registered command; the finder of the
  project root reads a worktree's pointer as git does.
- **How units are built here:** each in its own git worktree, by a Sonnet builder that has only the
  plan and the files it cites. A unit is measured on its own set: the test files its lines of
  `paths.txt` name and the held files `RESOLUTIONS.md` 4 lists for it, then `U/test_story_ready.py`,
  `U/test_e2e_fixture.py`, `TH/test_step_results.py`, `TH/test_ordinary_commands.py` and `T/lint`;
  with a command registered, the files that walk `dispatch.commands()`. The builder and each fixer
  run it once, through the queue; a reviewer and a confirmer run the set their own step names; the
  whole suite runs on the commit that lands. A cross test, `X/test_<provider>__<consumer>.py`, is the
  consumer's and skips, naming the unit and the promise, until both units are on one tree. No builder
  and no test starts a real `claude` session. The rules of `O3` section 7 hold, 6.4 among them, with
  `O4` 1.2's four once `origin-refusals` is on a unit's base, and the bullets "Every unit" of
  `LAUNCH-NOTES.md`.

### 1.1 Files that more than one unit changes, and the order

Each is a named hunk in `paths.txt`, by function or statement. "Then" orders the statements where
two units meet in one function or one passage: the later unit is synced onto the earlier (section
8). "Other statements" means no order is needed and a sync keeps both.

| File (its owner) | Units, and what each changes | Order |
|---|---|---|
| `G/fixstories.py` (`gate-wave`) | `hub-run`: `repo` through `fix_units`, `_one`, `_write_story`, `_frontmatter`; `HubError` in `_one`'s `except`. `team-handoff`: the first statement of `_write_story` and the new `_minted` | `hub-run`, then `team-handoff`; the three lines of 9.2 at the meeting |
| `GW`; `GR`; `GH` (`hub-gates`' lines) | `hub-gates`: the per-member runs, `GH.sites`, `GH.joined`. `hub-run`: one argument of `GW`'s failing path. `hub-deliver`: `GH.joined_release`, two statements of `GR`'s hub path | `hub-gates`, then each |
| `D/newfix.py::_serve` | `flags-lifecycle`: H3, one branch before the `try`, and `_other_writer`. `hub-deliver`: `_repo_of`; `repo=` in the calls of `fix_units` and `_other_writer` | `flags-lifecycle`, then `hub-deliver`. No unit of M3 touches the file: the mint is `fixstories`' |
| `D/pr.py::body`; the rest of `D/` | `flags-lifecycle`: H2. `hub-deliver`: `home` and `repo=` in `D/{deliver,local,pr,remote,governed,checks}.py` (`RESOLUTIONS-hub.md` T1). `team-records`: one condition of `D/dependencies.py` | `flags-lifecycle`, then `hub-deliver`, in `pr.py`; `local.py` after the batch `co-state` |
| `DEC` (`team-records` here); `S/cmd_decide.py` | `team-records`: C1, C2, the additions, `SETTLE_CHECKS`. `flags-approve`: two cells of `KINDS`, one row of `SETTLE_CHECKS`. `hub-deliver`: the first statement of `_stale`'s `release` branch | `team-records`, then the two, in other statements |
| `G/release_files.py`; `G/release.py`, `G/release_land.py`, `G/cmd_release.py` (`release`) | `flags-lifecycle`: the row `flags`, last in `SECTIONS`. `hub-deliver`: the caller of a row and `stories`; the three other files | `flags-lifecycle`, then `hub-deliver` |
| `TC` (`flags-jobs`); `SCK` (`flags-story`) | `flags-lifecycle`: FL-6, the set rule in `removal`, only if `rm::one_answer` fails on `flags-jobs`' built tree. `hub-deliver`: `measure` a repository; `last`, `removal`, `on` gain `repo`. Nobody edits `SCK` | `flags-lifecycle`, then `hub-deliver` |
| `LC`, `RW` (`flags-lifecycle`) | `flags-approve`: the first statement of `_write_cleanup`. `hub-deliver`: `_members`, the readers' calls, `cleanup`'s `except`, the two checkpoint rows (9.3) | `flags-lifecycle`, then the two, in other functions |
| `S/registers.py` | `flags-lifecycle`: H6. `team-mint`: `register_ideas` | Other functions |
| `FR/row_team_records.py` (`team-records`) | `team-handoff`: the three rows | `team-records`, then `team-handoff` |
| `U/hub_run_project.py` (`hub-run`); `U/flags_lifecycle_project.py` (`flags-lifecycle`) | `hub-deliver`: `release_hub`. `flags-approve`: `settle` reduced | The owner first |
| `U/test_index_wall_markers.py` | `hub-run`: the row `repos` of `SKIPPED`. `team-handoff`: `ARGUMENTS[("claim", "release")]`, a row of `EXIT_ONE`, and `RESOLUTIONS-records.md` T2's row | Other keys |
| `U/test_hub_state_trees.py`; `U/test_hub_gates.py`, `X/test_flags_jobs__hub_gates.py` | `hub-gates`: `t::hub_refused`'s story-gate half; its own two files. `hub-deliver`: `t::deliver_refused`; `g::joined`'s release case; the hub case | `hub-gates`, then `hub-deliver` |
| `SP/records/closure.md` | `wf-release`: one bullet after `verify.json`'s. `team-handoff`: its Team use sentence | `wf-release`, then `team-handoff`; `hub-state` (4) edits other sentences |
| `SP/topics/team-records.md`; `SP/tables/work-claim-checks.toml` | `team-records`: the passages on decisions; T-SETTLE. `team-handoff`: "Ids" and the red copy; T-HANDOFF, T-MINT. `team-mint`: "Ids", the five sites | By passage and by row, in that order |
| `SP/topics/flag-lifecycle.md`; `SP/commands/release.md` | `flags-lifecycle`; `flags-approve` (one sentence); `hub-deliver` ("At a hub", in both files, after `release` (4) in the second) | In that order |
| `TW/ingest.test.mjs`; `U/test_state_decisions.py` | `hub-gates`: `open::survey`; `release-tools`: `open::usage`. `release-tools`: the constant `DECISION_KINDS`; `team-records` and `flags-approve` hold the file's tests unedited | Other tests |
| `next/.github/workflows/e2e.yml` (`e2e-story`) | `origin-proof`: the jobs `origin` and `conformance`, below the marker line | After `e2e-smoke` (4) |
| `E/{probe,legs,run}.py` (`e2e-story`); `SM/runner.py`, `U/test_e2e_smoke_runner.py` (`e2e-smoke`); `V/doctor/checks_origin.py`, `U/test_origin_manifest_install.py` (`origin-manifest`) | `origin-proof`: the hunks of `RESOLUTIONS-proof.md` 3.2, word for word. Opened by this file's first text and not used (its D2): `E/legs.py::LEGS` and the `conformance` line of `test_tier_refusals` | After `e2e-smoke` (4); `probe.py` and `legs.py` after the batch `co-e2e` |
| The reads of `rewrite/spec` in landed tests | `release-tools`: the eighteen files of `RESOLUTIONS-proof.md` 6.1, the read alone | - |
| `TH/cases/ordinary-commands.toml`; `H/workflow-scripts.toml`; `T/design/MANIFEST.toml` | Many | Additive; generated: the later unit runs `tools/build.py` after its sync |

**With a close-out batch** (`/Users/jmagady/dev2/vsdd-factory-units/.orch/co_batches.json`): the
batch lands first and the unit's hunk is another statement or heading. `co-spec-delivery-team`:
`SP/tables/team-checks.toml` (`team-records`: T-WHO, T-ORDER). `co-spec-state`:
`SP/records/decision.md` (`team-records`), `SP/tables/decision-kinds.toml` (`flags-approve`).
`co-e2e`: `E/probe.py`, `E/legs.py` (`origin-proof`: the anchors of `RESOLUTIONS-proof.md` 3.2 are
read again on that tree). `co-state`: `D/local.py` (`hub-deliver`). `co-skills-control-tests`:
`U/test_skills_control_commands.py` (`hub-run`).

**With a unit of wave 4 that is not closed,** other statements in each: `S/route.py` (`hub-state`:
`next_step`; `team-records`: `_latest_status`'s sort); `S/status_report.py` (`origin-report`,
`team-claims`, `hub-state`: rows, `_fit`, `_waves`; `team-records`: its row and the first statement
of `_decisions_part`'s loop); `S/spikes.py` (`hub-state`: the member of a named spike; `team-mint`:
the id in `spike_open`); `TW/universal.test.mjs` (`origin-report`: u14, u15 and their import,
appended; `release-tools`: test `6b.` and its import); `SP/records/closure.md` and
`SP/commands/release.md` (above). `team-records` and `team-handoff` are cut from `team-claims`'
tree, so `S/{sync,commits,cycles,runs,claims,store}.py` are After by construction.

### 1.2 The story-path statements of the wave (rule 1)

Every statement of story-path code a plan changes, with the story-path test that holds it: the
test passes at the base and is not edited by the unit. Additions are in each plan's section 2.

| Unit | File | Statement | Held by, unchanged |
|---|---|---|---|
| `team-records` | `DEC` | `settle_decision`'s signature gains `person=None, clone=None`; `latest_decision`'s sort; `decisions_list`'s `found.append(...)` and `decision_read`'s `return record`, through `_view` | `U/test_state_decisions.py`, `U/test_records_locks_pred.py` |
| `team-records` | `S/route.py`, `FR/{routes,settle,spec}.py` | The sort over `opened` or `settled` becomes `X.sort(key=DS.order_key(X))`, in six places | `U/test_route.py`, `U/test_survey_plan_{routes,frame,close}.py` |
| `team-records` | `D/dependencies.py`; `R/decisions.py` | `_note_of_decisions`' condition; `check`'s `_context` call gains `note` | That function's tests; `TH/test_rules_order_decisions.py` |
| `team-handoff` | `S/runs.py`; `S/verdicts.py` | `run_open`'s `_new_id(stamped)` and `_new_id`'s return; `rounds_used`'s `largest = max(...)` | `U/test_state_runs.py`; `U/test_verdicts.py` |
| `team-mint` | `S/requests.py`; `S/spikes.py` | `_write`'s statements before the write move into `_bytes`; in `spike_open` the statements from `identifier = _next_id(project)` to `_write_entry(root, entry, config)` move into `_take_entry`, and `_write_entry`'s into `_entry_bytes`; each moved statement unchanged | `U/test_story_ready.py`, `U/test_cycles_settlement.py`, the landed tests of `spike_open` and of the request store |
| `flags-approve` | `DEC` | The `_c(...)` of `KINDS["spec"]["approved"]` and of `KINDS["merge"]["rejected"]` | `U/test_{state_decisions,cycles_settlement,delivery_governed_need,story_ready}.py`, `TH/test_rules_order_decisions.py` |
| `hub-run` | `G/fixstories.py`; `GW` | `fix_units`, `_one`, `_write_story`, `_frontmatter` gain `repo`; `_one`'s `except`; the failing path's `fix_units` call | `U/test_story_ready.py`; the landed tests of `fixstories` and `GW` |
| `hub-deliver` | `D/{deliver,local,pr,remote,governed,checks}.py`; `D/newfix.py`; `DEC`; `WT` | The statements `RESOLUTIONS-hub.md` T1 lists; `_serve`'s two calls; the first statement of `_stale`'s `release` branch; one branch of `unit_tree` | `U/test_story_ready.py`; the landed tests of `D/`, `DEC` and `WT` |
| `hub-gates` | `G/gatelib.py`, `G/baseline.py`, `G/env.py`, `G/cmd_env.py` | As `O4` 1.1 lists them, with `start`, `_head_refused` and `_launch_at` since the round `fix-env-head` | As `O4` 1.1 |
| `origin-proof` | `E/legs.py`; `E/run.py` | `probe_for`'s two returns; `_print_report`'s text for the cause `inline_script` | `U/test_e2e_story_driver.py::test_plain_is_the_base_command_line`, `U/test_e2e_story_legs.py`, `U/test_e2e_probe.py` |

`flags-lifecycle`, `wf-release` and `release-tools` change no statement of story-path code:
`flags-lifecycle` adds H2 and H3; `wf-release`'s row module returns at once in any frame but
`release`. **The real story run of rule 3** is owed, from its worktree before it lands, by every
unit of the table and by `flags-lifecycle`, `wf-release` (which also owes a real
`/vsdd-factory:release`) and `hub-run` (a real `/vsdd-factory:multi`); the orchestrating session
makes them.

## 2. Planning groups

Three groups planned at once; the close read across them. **Hub and scripts:** `hub-gates` (read,
not planned again), `hub-run` with `hub-deliver`, `wf-release`. **Records:** `team-records` with
`team-handoff`, `flags-lifecycle` with `flags-approve`; `team-mint` was planned at the close.
**Proof and tooling:** `origin-proof`, `release-tools`. Each group's review is `REVIEW-<group>.md`
and its record `RESOLUTIONS-<group>.md`.

## 3. Handed to this wave with no ledger entry

From `O3` 9.6 and `O4` (`9.x` alone is a section of `O4`), the launch notes and the records that wait
for a landing (`rewrite/findings/pending/`).

| Thing | Unit | Where it is written |
|---|---|---|
| Every hub and `--repo` refusal of the gates, `env start`, `feature route` and `gate plan`; F-CHOICE, F-READY and F-FILL once a member (FP-6); HS-1, HS-2; in `env start`, `--repo` and the site beside `--head` | `hub-gates` | 9.1; `hub-gates.md`; `L4`, the note on `fix-env-head` |
| `repos scan` and `split`, the two hub gates, `multi.js`, the due stages; HS-3 (`SP/topics/multi-repo*.md`); with `repos scan` registered, the mention example of D5 moves to a design command that no unit of this wave registers | `hub-run` | `hub-state.md` 1.3, 6; the test's comment (`WR-delivery-governed-11`) |
| FJ-7, the `flags` check per repository; WV-7, what a joined release answer gives `verify.js`; `story deliver`, `vsdd release` and `story new-fix` at a hub (HS-6) | `hub-deliver` | 9.8; `hub-gates.md` 1.3, 8; `flags-jobs.md` 1.3, 6; `wf-verify.md` 6; `release.md` 1.3 |
| `release.js`; REL-6 (`SP/workflows/release.md` names `awaiting_merge`; `SP/records/closure.md`, the keys of `release`) | `wf-release` | 9.8; `release.md` 6; `../wave-4/RESOLUTIONS.md` 4 |
| T-SETTLE, T-WHO's record fields, T-ORDER; the caller of the settle job and the settlement's key record; `unpublished`'s writer and the line of a decision settled and not published | `team-records` | `O3` 9.6; 9.8; `team-sync.md` 1.3, 6; `team-sync`'s outcomes of `D33-31` and `D33-19` |
| `vsdd claim release`, T-HANDOFF, T-MINT's function; the checkpoint's three writers, of which `sync` is TS-3; TC-1 | `team-handoff` | `O3` 9.6; 9.8; `team-claims.md` 1.3, 6 |
| F-APPROVE's functions; the flag lines of the `spec` and `plan` packets (FP-3); FS-1; the cleanup story and the rule of `flags.removal`; `merge.flag-<stem>`; the release packet's section and its row of `RF.SECTIONS`; `report debt`; `lifecycle.cleanup_ready`; FJ-6 | `flags-lifecycle` | `O3` 9.6; 9.8; `flags-plan.md` 1.3, 6; `flags-story.md` 1.3, 6; `flags-jobs.md` 1.3, 3.5; `release.md` 1.3 |
| F-APPROVE in `vsdd decide`: `flags=` on the `spec` row, `until=` on the reject of `merge.flag-<stem>` (`D31-4`) | `flags-approve` | The same |
| O-DRIVER, the nine-leg probe, the tested-through version, the conformance job and its leg; `origin_report` of `S/status_origin.py`; `CLAUDE_CODE_SKIP_PROMPT_HISTORY` read by its value (item 97) | `origin-proof` | 9.8; 1.3 of `e2e-story.md`, `e2e-smoke.md`, `origin-refusals.md` and `origin-report.md`; `../wave-2/LAUNCH-NOTES.md`, row 14 |
| What `release.yml` calls: `e2e.yml` on `workflow_call` with the secret `ANTHROPIC_API_KEY`, and `tier.py`; `fix-size-cap-C1-1`: the tie test of the size cap reads `SP/packaging/repo-layout.md` through `design_path`, so `packaging` is a listed directory | `release-tools` | 9.8; `e2e-story.md` 3.7; `rewrite/findings/pending/outcomes--orchestrator-fix-size-cap.json` |

## 4. The units

Eleven keys. "After" names the units whose code the unit stands on: first the units and rounds of
earlier waves, then, after the semicolon, the units of this wave. Since 2026-12-01 a unit need not
wait for them to close: section 8 says, for each, which builders must be done at the cut and which
unit is met as a plan. The plan of every key is `<key>.md` in this directory, but `hub-gates`,
whose plan is `../wave-4/hub-gates.md`.

| Key | Packages | Builds | Owns (in full: `paths.txt`) | After (earlier; inside the wave) |
|---|---|---|---|---|
| `wf-release` | W7 | `release.js`: the survey, `vsdd release` relayed once, the retrospective with the cycle's measured facts in its task, the close; the release frame's two rows, by which a published release closes its cycle (WREL-1); REL-6 | `WF/release.js`, `TW/release*`, `FR/row_release.py`, its lint, seam and cross tests | `release`, `wf-verify`, `survey-build`; - |
| `hub-gates` | G1, G2 | The gates at a hub: a member's site and baseline in the story gates; `--repo` in `env start` and four gates; `gate ingest` and `gate release` over every member, joined; `feature route` and `gate plan` at a hub; `treejob.Scope.repo` | `G/hubgate.py`; the hunks of `O4` 1.1 | `gate-release`, `gate-sweep`, `flags-plan`, `wf-ingest`, the round `fix-gate-release`, `hub-state`, `team-claims`, `release`, `flags-jobs`; - |
| `hub-run` | G7, W12 | `vsdd gate contracts`, `gate integration`, `repos split`, `repos scan`; the due stages of the route; `multi.js` with its frame's close; `setup --hub`; the member a fix story names; the hub head; the hub model stated once | `G/{gate_contracts,gate_integration,repos,hubdue}.py`, their three command modules, `C/cmd_repos_scan.py`, `WF/multi.js`, `TW/multi*`, `U/hub_run_project.py` | `hub-state`, `release`, `wf-wave`; `hub-gates` |
| `hub-deliver` | G7 | `story deliver` and `story new-fix` at a hub; `vsdd release` at a hub with its approval (HS-6); the `flags` check a repository (FJ-7) and the flag rows at a hub; the joined release answer (WV-7); the reviewed tree of the hub-level `verify` unit | Its tests; the hunks of 1.1 in `D/`, `DEC`, `WT`, `G/release*.py`, `GH`, `GR`, `TC`, `LC`, `RW` | `hub-state`, `release`, `flags-jobs`, `flags-story`; `hub-run`, `hub-gates`, `team-records`, `flags-lifecycle`, `flags-approve` |
| `team-records` | M3 | Who settled a decision; the stored order of decisions by links; a settlement that counts once the remote holds it, with the job a typed settlement starts; the table of settle checks; the status lines | `S/status_records.py`, `FR/row_team_records.py`; `DEC` and `S/cmd_decide.py` by `../ORDER.md` 4; the hunks of 1.1 | `team-claims`, `skills-control`, `rules-order`; - |
| `team-handoff` | M3 | The hand-off of a story in flight (the red copy, the push, the checkpoint's three keys); `vsdd claim release`; `mint`, an id taken inside a sync, with the stories of `E-0`; the stuck count in the closure; the clone in a run id; the order of open cycles | `S/{handoff,minting,stuck,cmd_claim_release}.py`; three rows of `FR/row_team_records.py`; the hunks of 1.1 | `team-claims`; `team-records`, `hub-run` |
| `team-mint` | M3 | T-MINT at the five other minting sites: the epics and `E-0` stories of `vsdd new`, `idea register`, a change request and the request a settlement owes, `spike open`, `review prepare` | `S/mint_sites.py`; one hunk a site, by function | `team-claims`; `team-records`, `team-handoff`, `flags-lifecycle` |
| `flags-lifecycle` | F3 | F-APPROVE's functions; the flag lines of the `spec`, `plan` and `release` packets, of the change log and of `report debt`; a pull request's Rollback and Feature flags sections; the deferred item of each live temporary flag; the removal decision, `cleanup_ready` and the cleanup story; F3's page | `V/flags/lifecycle.py`, `FR/row_flags_life.py`; H2 to H7 | `flags-jobs`, `delivery-governed`, `release`; - |
| `flags-approve` | F3 | F-APPROVE in `vsdd decide`: the two cells of `KINDS`, the row of the settle checks, the table's lines; the cleanup story's id inside a sync; every test through the real `decide` | Its tests; H1 in `DEC`; one statement of `LC` | `flags-jobs`, `release`, `team-claims`; `flags-lifecycle`, `team-records`, `team-handoff` |
| `release-tools` | R1, CO1 | `tools/release.py` (`prepare`, `status`, `notes`) and `release.yml`; `tools/cutover.py` and the migration page; every test's read of the design through `design_path`, the tool that freezes the design under `T/design/`, the proof in a copy laid out as after X3 and X8 | `tools/{release,cutover}.py`, `release.yml`, `next/docs/migrating-from-rc.md`, `T/design/`, the double of `claude plugin` | `ci`, `importer`, `e2e-story`; - |
| `origin-proof` | P3 | O-DRIVER, one module called around every session and counted in the story tier, the smoke tier and the probe; the nine-leg probe; the thirteen conformance facts; the jobs `origin` and `conformance` of `e2e.yml`; the line `TESTED_THROUGH` and `C tested` | `E/origin_driver.py`, `E/origin/`, `T/conformance/origin-facts.toml`; the hunks of `RESOLUTIONS-proof.md` 3.2 | `origin-report`, `e2e-smoke`, `e2e-story`, `wf-spike-discover`; - |

**Bytes shipped,** as the plans state them (D42): `wf-release` about 142,000, of which 124,798 of
stamped prelude; `hub-run` about 180,000, of which `multi.js` 135,000; `hub-deliver` 16,000;
`hub-gates` 10,000; `team-records` 22,000; `team-handoff` 30,000; `team-mint` 14,000;
`flags-lifecycle` 39,000; `flags-approve` 1,000; `origin-proof` about 100; `release-tools` none.
No plan shortens a file to fit the cap.

## 5. Findings: one unit each

A unit's ledger findings are its entries of `rewrite/findings/triage/widen-wave5.json`; a plan's
section 6 takes them from there. The file holds one unit an id; where a finding is built in parts
by two units, the second records its part in its own outcome file as "Built here: ...". After the
cuts of 9.1 the keys are these (`RESOLUTIONS.md` 3, item 3: the file is the orchestrating
session's to re-key):

| Unit | Ids it holds | Parts it records for an id another unit holds |
|---|---|---|
| `wf-release` | `WB-agents-analysis-4` | REL-6 (handed by `O4`; `release` writes the entry) |
| `hub-run` | `AU-S2-08`, `P3COV-04` | `WB-skills-control-3` (`hub-state` holds it): `repos scan` registered, the stop of `setup` step 4, the three tests |
| `hub-deliver` | - | `P3REQ-05` (`hub-state`): WV-7's keys. FJ-7, WV-7, HS-6 are labels of other units' plans, `fixed` here |
| `hub-gates` | - | `P3REQ-05`: part 2 and the gate halves of 1, 5, 7 |
| `team-records` | `D33-7` (`left-for-builder` until `team-handoff` lands part 4), `D33-8`, `D33-20`, `D33-28`, `D33-31`, `PR7-5` | `D33-19` (`team-sync`): the line of a decision settled and not published |
| `team-handoff` | `D33-10`, `D33-11`, `D33-15`, `S4R-verdicts-15` | `D33-7`, part 4; `D33-16`, parts 1 to 4; `D33-5` (the checkpoint's three writers); `D33-6` (T-HANDOFF before T-RELEASE); `D33-4` (the command); `D33-25` (the push; the entry is `fixed` and is not reopened) |
| `team-mint` | `D33-16` (`fixed` here) | - |
| `flags-lifecycle` | `D31-10` | `D31-4`: `settle_check` with every refusal, the removal decision, part 4. `D31-9` (`flags-story`): FS-1 |
| `flags-approve` | `D31-4` (`fixed` here) | - |
| `release-tools` | `P3REQ-14`, `WB-ci-2`, `WB-auto-allow-7`, `WR-agents-analysis-C2-1`; `fix-size-cap-C1-1` from its landing | `D36-20` (`origin-proof`): parts 2 to 4 |
| `origin-proof` | `D36-13`, `D36-16`, `D36-20` | `PR7-2` (`e2e-story`, closed): the verdict's text |

Findings the plans write that have no ledger id are cited by their labels and entered by the
builders in `extra-widen-<key>.json`: WREL-1, WREL-2 (`wf-release`); HR-2, -3, -5, -6 (`hub-run`);
HR-1, -4, -5, -7, -8 (`hub-deliver`; HR-5 has a sentence from each); TR-1, TR-2, TR-5
(`team-records`); TR-4 (`team-handoff`); TM-1, TM-2 (`team-mint`); FL-1 to FL-6
(`flags-lifecycle`; FL-6 only if `rm::one_answer` fails at its cut); OP-1 to OP-7
(`origin-proof`); RT-F2 to RT-F5, RT-F7 to RT-F9 (`release-tools`). Their takers are 9.7. Not
written: TR-3 (the five sites are built by `team-mint`); RT-F1 and RT-F6 (the two statements are
given: 9.6).

## 6. Needs inside the wave

Units built at the same time cannot see each other's code (`../ORDER.md` 6). Every need below is
stated in the consumer's plan and in the provider's; where the words differ, these hold.

### 6.1 Promises

The consumer is cut without the provider's code. It codes against the signature, stands it in only
in its own tests, imports the provider inside the function that calls it, and holds the promise by
the test named, which skips, naming the unit and the promise, until both units are on one tree.

| # | Provider | Consumer | The promise | Test (the consumer writes it) |
|---|---|---|---|---|
| 1 | `hub-deliver` | `wf-release` | `hub-deliver.md` 3.2, `RESOLUTIONS-hub.md` P3, P4, P11: at a hub `vsdd release --run <id> --wait <n> --json` keeps the five keys `{ok, error, state, version, tag}` of `O4` 6.1, row 11; it answers `state` `published` only once the closure holds the top-level `version` and `tag`, written in one write after the last member's `done`; a failing member ends the call `ok` false, `error` `<name>: <its line>`, the top level absent; `version` and `tag` are one or more `safe()` words separated by single spaces, 64 at most. `U/hub_run_project.py::release_hub(tmp_path, *, broken="") -> (root, cycle)`: a hub of `api` and `web`, a delivered story each, `release@<cycle>` approved at the hub head; `broken="web"` makes `web`'s `release.publish` exit 1 | `X/test_hub_deliver__wf_release.py`: it skips until `U/hub_run_project.py` holds `release_hub` and `dispatch.commands()` holds `("release",)` |
| 2 | `origin-proof` | `release-tools` | `origin-proof.md` 3.4, 3.5, `RESOLUTIONS-proof.md` 2.1, 2.2, 2.5. (a) `uv run --no-sync python -B tests/e2e/origin/run.py tested --artifacts DIR [DIR ...]`, from `next/`: exit 0 when one `run.json` or `report.json` at least holds `claude_version` and every one equals `CO.TESTED_THROUGH`; 1 when one differs or is no `d.d.d`; 2 when none is found or the constant is empty; it needs no `claude`, `node`, `tmux`, build or network. (b) In `V/doctor/checks_origin.py`, once, at column 0: `TESTED_THROUGH = "<v>"`, `<v>` empty or `\d+\.\d+\.\d+`; `lw.LINE` of `T/lint/test_origin_proof_workflow.py` is the pattern of `RL.TESTED_RE`. (c) `e2e.yml` as called: no input, the one secret `ANTHROPIC_API_KEY`; a release runs `story` and `origin`, not `conformance`; every artifact is named `e2e-*` and holds `claude_version` in each `run.json`. (d) `U/origin_proof_world.py::probe_tree(dest, *, version)` | `X/test_origin_proof__release_tools.py`: it skips until `tests/e2e/origin/run.py` stands |
| 3 | `hub-run` | `team-handoff` | `hub-run.md` 3.6, `RESOLUTIONS-hub.md` P8: `fixstories.fix_units(root, *, cycle, run, origin, groups, criticality, kind="fix", repo="")`; `repo` reaches `_write_story` and `_frontmatter`, which writes `repo: <name>` after `kind:` when it is not empty | `m:same_text` of `U/test_team_handoff_mint.py`: its leg with `repo="api"` skips until `_write_story` takes `repo`; its tie over the two signatures fails on the joined tree until 9.2's three lines are in |
| 4 | `flags-approve` | `hub-deliver` | `flags-approve.md` 2: its hunk of `LC` is the first statement of `_write_cleanup` and its hunk of `DEC` two cells of `KINDS` and one row of `SETTLE_CHECKS`; `hub-deliver` calls none of it | None: other statements; `hub-deliver`'s `f` and `flags-approve`'s `fm` run again on the joined tree |
| 5 | `flags-lifecycle` | `team-mint` | `flags-lifecycle.md` 2, H6: it changes `write_checked`, `DEBT_ROWS`, `ROOT_ROWS`, `debt_report` and `_flag_rows` of `S/registers.py`, and no line of `register_ideas` | None: other functions; `U/test_registers_ideas_*.py` again on the joined tree |
| 6 | `release-tools` | Every unit of this wave and later | `release-tools.md` 3.5: a test reads a design file through `CK.design_path` (after cutover `tests.design.design_path`), under a directory `T/design/MANIFEST.toml` lists (`tables`, `schemas`, `commands`, `topics`, `packaging`, `workflows`); a unit whose test needs another adds its name to `dirs` | `ds::static` of `T/lint/test_release_tools_design.py`, over every test file |

### 6.2 Rows

The provider builds the table; the consumer's line goes into it as written here.

| Table, and whose | Line | Whose line |
|---|---|---|
| The survey table of `FR` (rows found by module) | `Row("survey", "answer", "release_facts", facts_row)` (`FR/row_release.py`); `rounds` after `answer` (`FR/row_team_records.py`) | `wf-release`; `team-handoff` |
| The checkpoint table of `FR` | `Row("checkpoint", "assess", "release_published", published_row)`; `Row("checkpoint", "assess", "multi_idle", fn)` in `FR/multi.py::ROWS`; `handoff` after `closure`, `sync` after `push`; `flag_items` after `closure`, `flag_removals` after `decide` | `wf-release`; `hub-run`; `team-handoff`; `flags-lifecycle` |
| The packet table of `FR` | `flags_spec` after `toolchain`, `flags_plan` after `estimate`, `flags_release` after `assessment` | `flags-lifecycle` |
| `DEC.SETTLE_CHECKS` (`team-records` builds it, empty, between `# >>> settle checks` and `# <<< settle checks`) | `"vsdd.flags.lifecycle:settle_check",` | `flags-approve` |
| `FR/row_team_records.py::ROWS` (`team-records` ships it empty, between `# >>> rows` and `# <<< rows`) | The three rows `handoff`, `sync`, `rounds` | `team-handoff` |
| `sync.ROWS` in `S/sync.py` (not additive) | `Row("finished", "vsdd.state.decisions:published_row")`, after `team-claims`' four rows | `team-records` |
| `SR.SECTIONS` in `S/status_report.py` (additive) | `Section("records", "vsdd.state.status_records")` | `team-records` |
| `commits.record_kinds`; `claims.WAYS` | The row `red-copy` (`/red/`, `.json`, `evidence-record`, `EVIDENCE_CAP`), after `team-claims`'; the second way of M-HELD | `team-handoff` |
| `RF.SECTIONS` (`release`); `REG.DEBT_ROWS` | `("flags", "vsdd.flags.lifecycle:changelog")`, last; `("flags", _flag_rows)` | `flags-lifecycle` |
| `SH.DUE` (`hub-state`) | Four rows, `split`, `synthesize`, `contracts`, `integrate`, in that order | `hub-run` |
| The dispatcher's commands (each a new `cmd_*.py`) | `gate contracts --run <id>`, `gate integration --run <id>`, `repos split`, `repos scan [--list] [--count]`; `claim release <scope> [--cycle <id>]` | `hub-run`; `team-handoff` |
| The marker battery, `U/test_index_wall_markers.py` | A row `repos` of `SKIPPED`; `ARGUMENTS[("claim", "release")] = ("cycle",)` and a row of `EXIT_ONE` | `hub-run`; `team-handoff` |
| The corpus, `TH/cases/ordinary-commands.toml` (additive) | `wf-release-1` to `-5`; `hub-run-1` to `-5`; `vsdd claim release story.S-1.01` | Each unit |
| `H/workflow-scripts.toml` (generated) | One row each: `release`, `multi` | `wf-release`, `hub-run`, through `tools/build.py` |
| `e2e.yml`, below the marker line; `SM.runner.EVERY_SESSION` | The jobs `origin` and `conformance`; `origin_driver.every_session` | `origin-proof` |
| `T/design/MANIFEST.toml` (additive) | A directory's name in `dirs` | Any unit whose test needs it |
| Schema files | None is edited in this wave | - |

### 6.3 After

The consumer calls code the provider must first write, or changes a file after it (1.1). Section 8
says what must be built at the cut.

| Consumer | Waits for | Why |
|---|---|---|
| `hub-run` | `hub-gates` | `GH.sites`, `TJ.Scope.repo`, the home's `repo=`, `GW`'s per-member run and its one argument |
| `hub-deliver` | `hub-run` | `GI.{head, passed_at, owed}`, `SH.{hub_heads, head_of}`, `fix_units(..., repo=)`, `U/hub_run_project.py` |
| `hub-deliver` | `team-records`; `flags-lifecycle` | `DEC` as it leaves it (`_stale` untouched). H2, H3, H5, FL-6; `LC` and `RW`, which 9.3 changes |
| `team-handoff` | `team-records` | `FR/row_team_records.py` with its markers; the two doors, through which `ST.next_count` reads a unit's settled decisions |
| `team-mint` | `team-handoff`; `team-records` | `MT.{on, mint}`, `store.holds`. The two doors: `REQ.owed` leaves an unpublished settlement out |
| `flags-approve` | `flags-lifecycle`; `team-records`; `team-handoff` | `LC.settle_check`, `_write_cleanup`, the helper `settle`. `DEC.SETTLE_CHECKS`. `MT.mint` |

**Not waiting.** `flags-lifecycle` waits for no unit of M3: with H1 in `flags-approve` it touches
no file of theirs. `team-records` waits for nothing of this wave. `hub-run` does not wait for
`team-handoff`, nor `team-handoff` for `hub-run`'s code (promise 3). `wf-release`,
`release-tools` and `origin-proof` wait for no unit of this wave.

### 6.4 What units of waves 3 and 4 that are not closed owe this wave

Each is the provider's promise as its plan and its wave's order file fix it. "Built": the
consumer is cut from a tree that holds the provider's built code. "Plan": it is cut without it.

| Provider | Consumer | The thing, by name | At the cut | Tests that skip until both stand | Owed at the meeting |
|---|---|---|---|---|---|
| `release` (4) | `wf-release` | `vsdd release --run <id> --wait <n> --json` answers `{ok, error, state: "" or "awaiting_merge" or "published", version, tag}` (`O4` 6.1, row 11); `closure(C, "release")` with top-level `version`, `tag`; `U/release_cmd_project.py::make(tmp_path, *, mode, kind, route, version_files, publish, released=())` | Plan | s1, s2 of `U/test_wf_release_seam.py`, until the builder and `("release",)` of `dispatch.commands()` are there | Their first run; a light round where a built name differs; the real `/vsdd-factory:release` |
| `release` (4) | `flags-lifecycle`; `hub-deliver`; `hub-gates` | `RF.SECTIONS`, rows `("<name>", "<module>:<function>")` between markers, `release_cmd_project.make`; `RL.{PARTS, work, result, released, approval}`, `Rel`, `RD.land`, the closure's keys; its four statements of `G/baseline.py` | Built | None | The plan corrected for its names |
| `survey-build` (3) | `wf-release` | `survey release [--cycle <c>]`: a locked frame, subject `""`, `config.frame = {ref, commit}`; `checkpoint release --run <id> [--outcome failed]` closes when the closure holds `version` and `tag`; M8, M10 | Plan | s1, s2, until `"release" in surveys.FRAMES` | As above |
| `hub-state` (4) | `wf-release` | `survey release --repo <r>`: exit 2, `ok` false, M1 in a single project, M9 at a hub; `U/hub_project.py` | Plan | `X/test_hub_state__wf_release.py`, until `U/hub_project.py` is there | Its first run |
| `hub-state` (4) | `hub-gates`, `hub-run`, `hub-deliver` | `hub-state.md` 3.1 to 3.7, D7: `SH.{site, unit_site, members, head, wave_closed, wave_parts, baselined, DUE}`, `VH.{NAME_RE, names, is_hub, view, unit_subject, split_subject, HubError}`, `WT`'s `repo`, `ctx.site`, `U/hub_project.py`; the hub-level survey's `head` over every member, which the `verify` close writes as `release@C`'s `digest` | Built | None | Five things `hub-run` calls by description are taken from the tree and named in its return (`RESOLUTIONS-hub.md` 4, item 1); a head that is not over every member stops the builder |
| `origin-report` (4) | `wf-release`, `hub-run` | u14 and u15 of `TW/universal.test.mjs` (`O4` 6.1, row 4): a quoted literal as the first argument of `workflow()`; at a refused survey with no `run_id`, `blocked` at once | Plan | None: the two tests run over `release.js` and `multi.js` once that unit is on the tree | A script that fails is its owner's light round |
| `origin-report`, `origin-refusals` (4) | `origin-proof` | `SO.origin_report(root, *, events_dir, session_id="") -> dict` with `refused`, `codes[].code`, `newest.start`, `launches.judged_shipped`; the row `shipped_script` with `detail`; the codes `not_shipped`, `resumed_elsewhere`, `platform_unrecognised` in `RF.ALL_CODES`; the wording "new session" | Built | None | A test of `origin-refusals` that pins a message with the constant empty is a hunk of the light round `fix-tested-through` |
| `e2e-smoke` (4) | `origin-proof` | `SM.runner.EVERY_SESSION`; `world.legs[name].{run_dir, attempt}`; an entry is called `fn(world, leg=None)` | Built | None | Its `rn`, `sc`, `pr` on the joined tree; the entry's call form as built |
| `wf-spike-discover` (3) | `origin-proof` | `WF/spike.js`; the typed command; `node tests/workflows/spike_scenario.mjs dump quick` | Built | `pl::shipped_replay` and `W.probe_tree`, while the tree holds no `workflows/spike.js` | - |
| `team-claims` (4) | `team-records`, `team-handoff`, `flags-approve` | `claims.{read, rel, parse_scope, team_on, state_of, covering, claims_all, WAYS}`; the flush row `work-claim`; its four rows of `sync.ROWS`; `"claim release"` in `[callers].author`; the check `claim_release_unpublished`; `commits.state_message(root, reason, *, run="")`; `U/_team_claims.py`; `g:release` | Built | None | `RESOLUTIONS-records.md` T2 and T3, read on its built tree at `team-handoff`'s cut |
| `flags-jobs` (4), `flags-story`, `flags-plan` (3) | `flags-lifecycle`, `hub-deliver`, `hub-gates` | `TC.last(project, gate)`, `TC.removal(project, config, tree, *, today="")` with rows `{key, rel, state, met, on, measured}`, `TC.NOT_ON`, a due flag's finding (`spec_ref == "remove-due"`); `SCK.records(project)`, the green record's `metrics.flags`; `PC.choice(project).metrics["counts"]`, `PC.departures(project, cycle)`, F-FILL reading `values.flags`; `O4` 6.1, row 5 | Built (`flags-jobs`' tree holds the other two) | `X/test_flags_plan__flags_lifecycle.py`, while `PC` holds no `fill` | `rm::one_answer`: if it fails, FL-6's hunk of `TC.removal` |
| `wf-maintain` (4) | `flags-lifecycle` | Its row after `decide` takes only `merge.<S>` rows out of `ctx.opened` | Plan | `X/test_wf_maintain__flags_lifecycle.py` | Its first run |
| `wf-verify` (4) | `hub-deliver`; `hub-gates` | `usable()` and `node TW/verify_scenario.mjs dump <name> [<file>]`; H1 in `GR`, `_review_patch`, which `hub-gates` changes in one argument | Plan | `X/test_wf_verify__hub_deliver.py`, until that scenario module stands | Its first run; `hub-gates`' one argument where H1 was not on its tree |
| `wf-wave` (4) | `hub-run` | `wave.js`'s opening, `end()` and result keys, as text (`wf-wave.md` 3.3) | Plan | None | - |

The environment of a test that meets the hook runner or `bin/vsdd` is `O3` 6.4.

## 7. The seam

None. Every mechanical change that more than one unit of the wave needs has one owner, and the
units that need it are cut After that owner: `team-records` (the settle checks' table and the row
module, each shipped empty with its markers); `team-handoff` (`MT`, `store.holds`); `hub-run` (the
keyword `repo` of `fixstories`, the hub head); `flags-lifecycle` (`_write_cleanup` as one
function, the helper `settle`); `release-tools` (the two statements in files closed to all,
9.6). The close-out batches that touch a file of the wave land first as light rounds of their
own. No `widen-fix-open` run in a worktree `seam-<n>` is asked for.

## 8. The order of the cuts

A unit is cut when the builders named here are done (the mark `built`), from the tree named. "The
stack's top" is the top of the stack of closed levels, or the trunk once the stack has landed. A
join names its trees in the order they are joined. A unit is synced onto each unit of its After
cell when that unit closes; what is owed then is the last column. Rows 6.4 give the same for the
units of waves 3 and 4.

| Key | Cut when these builders are done | From which tree | Coded against a plan | Tests that skip until | Owed at the meeting |
|---|---|---|---|---|---|
| `wf-release` | None: at once | The stack's top | `release`, `survey-build`, `hub-state`, `origin-report` (6.4); `hub-deliver` (6.1, row 1) | s1, s2 until `release` and `survey-build`'s frame stand; `X/test_hub_state__wf_release.py`; `X/test_hub_deliver__wf_release.py` | Those tests' first run; a light round where a built name differs; u14 and u15 over `release.js`; the real story run and a real `/vsdd-factory:release` |
| `release-tools` | None: at once | The stack's top | `origin-proof` (6.1, row 2) | `X/test_origin_proof__release_tools.py` until `tests/e2e/origin/run.py` stands | That test's first run; one whole `tools/check.py` in the layouts as after X3 and X8, before the cutover |
| `origin-proof` | `wf-spike-discover`, `e2e-smoke`, `origin-report` | A join of the built trees of `wf-spike-discover`, `e2e-smoke` and `origin-report`, in that order, with the batch `co-e2e` on it | `release-tools` (nothing in code: the pattern of `RL.TESTED_RE` as `lw.LINE`) | `pl::shipped_replay` while the tree holds no `workflows/spike.js` | `e2e-smoke`'s `rn`, `sc`, `pr` on the joined tree; the real story run, the nine legs and the facts; the light round `fix-tested-through` |
| `hub-gates` | `hub-state`, `release`, `flags-jobs`, `flags-plan`, `team-claims` | A join of the built trees of `hub-state`, `release`, `flags-jobs`, `flags-plan` and `team-claims`, in that order | `wf-verify` (H1's `_review_patch`, one argument) | None: its five cross tests are direct | The argument of `_review_patch` where H1 was not on its tree; the real story run |
| `hub-run` | `hub-gates` | `hub-gates`' built tree, with the batch `co-skills-control-tests` on it | `wf-wave`, `origin-report` (6.4) | None | With `team-handoff`: the three lines of 9.2, by the unit synced second. u14 and u15 over `multi.js`; the real story run and a real `/vsdd-factory:multi` |
| `team-records` | `team-claims` | `team-claims`' built tree, with the batches `co-spec-delivery-team` and `co-spec-state` on it | None | None | The probe TR-5; the real story run; `team-sync`'s and `team-claims`' tables of breaks |
| `flags-lifecycle` | `flags-jobs`, `release` | A join of the built trees of `flags-jobs` and `release`, in that order | `wf-maintain` (6.4) | `X/test_wf_maintain__flags_lifecycle.py`; `X/test_flags_plan__flags_lifecycle.py` while `PC` holds no `fill` | `rm::one_answer` against `TC.removal` as built; the real story run |
| `team-handoff` | `team-records` | `team-records`' built tree | `hub-run` (6.1, row 3) | The leg `repo` of `m:same_text`, until `_write_story` takes `repo` | The three lines of 9.2; `RESOLUTIONS-records.md` T2, T3; the real story run; `team-claims`' and `team-records`' tables of breaks |
| `team-mint` | `team-handoff` | `team-handoff`'s built tree | `flags-lifecycle` (6.1, row 5) | None | With `flags-lifecycle`: both hunks of `S/registers.py` stand; the real story run |
| `flags-approve` | `flags-lifecycle`, `team-records`, `team-handoff` | A join of the built trees of `flags-lifecycle` and `team-handoff`, in that order, with the batch `co-spec-state` on it | None | The last leg of `fa::confirm`, while `PC` holds no `fill` | The real story run |
| `hub-deliver` | `hub-run`, `flags-lifecycle`, `team-records` | A join of the built trees of `hub-run`, `flags-lifecycle` and `team-records`, in that order (and of `flags-approve`, last, where its builder is done by then), with the batch `co-state` on it | `flags-approve` (6.1, row 4); `wf-verify` (6.4) | `X/test_wf_verify__hub_deliver.py` until `TW/verify_scenario.mjs` stands | With `flags-approve`: both hunks of `LC` and of `DEC` stand, `f` and `fm` again. `wf-release`'s `X/test_hub_deliver__wf_release.py`; the real story run |

**What can be built at the same time.** At once: `wf-release`, `release-tools`. As their units of
waves 3 and 4 are built, with no unit of this wave below them: `origin-proof`, `hub-gates`,
`team-records`, `flags-lifecycle`. Then `hub-run` (after `hub-gates`) and `team-handoff` (after
`team-records`), beside each other; then `team-mint` and `flags-approve`, beside each other; last
`hub-deliver`.

**Chains.** The longest inside the wave is three units: `hub-gates`, `hub-run`, `hub-deliver`
(chain 3 of `../ORDER.md` 8), and `team-records`, `team-handoff`, then `team-mint` or
`flags-approve` (chain 1). A free place goes first to `hub-gates` and `team-records`, then to
`hub-run` and `team-handoff`: `hub-deliver` and wave 6's `proof-drivers` and `team-delivery` wait
for them.

**At a meeting.** A cross test runs once both its units are on one tree; a failure there is
settled by the unit whose code departs from the promise as section 6 words it. A unit synced onto
a provider that built another name than the plan gave is corrected in a light round, one fix and
one confirmation.

## 9. Decided at the close, and texts the plans cite

Each passage is part of the plan that cites it.

### 9.1 The units made at the close

| Planned as | Units | What each holds |
|---|---|---|
| `team-records` | `team-records` | `team-records.md`: who settled, the stored order, the settlement that counts once published and its job, `SETTLE_CHECKS`, `S/status_records.py`, the empty row module. Tests `d`, `p`, `rp`, `g:typed` |
| | `team-handoff` | `team-handoff.md`: `S/{handoff,minting,stuck,cmd_claim_release}.py`, the three rows, the first statement of `fixstories._write_story` with `_minted`, `cycles_open`'s branch (`D33-7`, part 4, moved here with `S/stuck.py`, whose `travels` it calls), the run id, the rounds. Tests `h`, `r`, `m`, `c`, `g:release`, in files named `test_team_handoff_*`; its own table of breaks |
| | `team-mint` | `team-mint.md`, planned at the close: T-MINT at the five other minting sites, through `MT.mint` (9.4). It holds `D33-16` |
| `hub-run` | `hub-run` | `hub-run.md`: stage 1 of `RESOLUTIONS-hub.md` |
| | `hub-deliver` | `hub-deliver.md`: stage 2, with the flag rows at a hub (9.3) and `release_hub`; tests in files named `test_hub_deliver_*`; its own table of breaks |
| `flags-lifecycle` | `flags-lifecycle` | `flags-lifecycle.md`: stage 1 of `RESOLUTIONS-records.md` P2: all of F3 but H1 and the mint; F-APPROVE tested as a function and through the helper `settle` |
| | `flags-approve` | `flags-approve.md`: stage 2: H1, the table's lines, the first statement of `LC._write_cleanup`, the tests through the real `decide` (`fa`, `ft`, `fm`); it holds `D31-4` |

`flags-lifecycle` is two units and not one unit synced twice: a second build in the same key has
no mark `built` of its own, and `hub-deliver` and wave 6's `flags-duties` need stage 1's.

### 9.2 `G/fixstories.py`, and the class that leaves `admit` at a hub (WC5-3, WC5-4)

`hub-run` is first in the file and is cut when `hub-gates`' builder is done; it waits for no unit
of M3. Its hunk: the keyword `repo=""` through `fix_units`, `_one`, `_write_story` and
`_frontmatter`, and `HubError` in `_one`'s `except`. `team-handoff` is second and is cut from
`team-records`' tree, where `_write_story` has no `repo`: it adds, first in `_write_story`, `if
MT.on(root): return _minted(...)` with every argument `_write_story` takes, and `_minted`, which
renders by the calls `_frontmatter(...)` and `_body(...)`, argument for argument.

**The three lines owed at the meeting,** made by whichever of the two units is synced second onto
the other: the `_minted(...)` call in `_write_story` gains `repo`; `_minted`'s signature gains
`repo`; its `_frontmatter` call passes it. `m:same_text` (`team-handoff`) holds it: `_minted`
takes every parameter of `_write_story` (`inspect.signature`), and one group served with team use
off and on gives one id and the same bytes. Team use is refused at a hub (T-SWITCH), so `_minted`
meets no `repo` that is not empty; the tie keeps the two writers from drifting.

**`HubError`.** At a hub `admission.admit` calls `SH.unit_site` (`hub-state.md` 2, 3.2), which
raises `VH.HubError(code, message)`, parent `Exception`, for a story that names no member
(`story_repo`, M2), an unknown one (`unknown_repo`, M6) or one not cloned (`member_missing`, M4).
`fixstories._one` catches `(AdmissionError, WorktreeError, ArtifactError, StoreError)` at the
base: `hub-run` adds `HubError`, imported inside, and `c::member_missing` holds the refusal line
for `gate contracts` and `gate wave --repo`. `LC.cleanup` catches `AdmissionError` and
`WorktreeError` beside its five (`RESOLUTIONS-records.md` L2): `hub-deliver` adds `HubError` in
its hunk of 9.3, with `d::member_missing`. Before `hub-deliver` no sweep at a hub measures flags
(`flags-jobs`' row fails "cannot measure: in a hub"), so no `remove-due` finding exists there and
`cleanup` is not reached.

### 9.3 Flags at a hub (WC5-1, WC5-2, WC5-9, WC5-10)

`hub-deliver` owns every reading of flags by repository. With FJ-7 it changes `TC.measure` and
gives `TC.last`, `TC.removal` and `TC.on` the keyword `repo=""`, which at a hub raise
`SCK.FlagsUnmeasured` when it is empty. In the same unit, a named hunk of `LC` and `RW`
(`hub-deliver.md` 3.5):

- One private reader, `LC._members(root, config, site=None) -> tuple[str, ...]`: `("",)` in a
  single project; `(site.name,)` in a run that names a member; every name of `VH.names(config)`
  in a hub-level run. `items`, `due`, `open_removals`, `packet_release`, `pull_sections`, `debt`
  and `cleanup` loop over it and pass `repo=<member>` to each `TC`, `SCK` and `ST.value` call.
- `RW`'s rows `flag_items` and `flag_removals` pass `ctx.site`. A member that cannot be measured
  is one line of `problems` and of `ctx.errors`; a hub as such no longer is.
- `packet_release` prints, for each member, the line `<name>:` and its rows over
  `WT.integration_path(root, repo=<name>)`; `WT.integration_path(root)` with no `repo`, which
  raises `WorktreeError("hub")`, is not called.
- `pull_sections` reads the story's `repo`: its settings and its runbook, not the hub's.
- `D/newfix.py::_serve` passes `repo=_repo_of(root, record, finding)` to `_other_writer` as to
  `fix_units`, and serves no `None` (M11): a cleanup story at a hub holds `repo: <name>` after
  `kind:` and admission takes it.
- `LC.changelog(root, cycle, *, repo="")` (`flags-lifecycle`) prints, with `repo` not empty, the
  lines of the delivered stories whose `repo` is that member; it calls no reader of `TC`. `RF`'s
  caller passes `repo=<member>` at a hub (`hub-deliver`).
- `TC.removal` has two writers in order: `flags-lifecycle`'s FL-6 (the set rule, only if
  `rm::one_answer` fails), then `hub-deliver`.

Tests, all `hub-deliver`'s: `f::per_repo`, `::rows_hub`, `::packet_members`, `::pr_member`,
`::unmeasured_member`, `d::cleanup_repo`, `d::member_missing`. `flags-approve`'s hunk of `LC` is
the first statement of `_write_cleanup`, a function `hub-deliver` does not change; `MT.mint`
answers `off` at a hub.

### 9.4 `MT.mint` for its callers, and T-MINT at every site (WC5-5, WC5-7, WC5-8)

`team-handoff` builds `MT` (`team-handoff.md` 3.3) with its first caller, `fixstories._minted`.
Two units call it later and code against these rules, which that plan states in the same words:

- `MT.mint(root, kind, group, values, render, *, run="") -> dict`, never raising, with `ok`,
  `state`, `id`, `path`, `commit`, `error`, `remedy`; the states `off`, `recovered`, `minted`,
  `refused`, `busy`, `unpushed`, else a sync state or a push verdict. `minted` means the file is
  in the mount.
- `kind` and `group` go to `artifacts.next_id(root, kind, group)`: `("story", "0")`, `("epic",
  "")`, `("change-request", "")`, `("idea", "")`, `("spike-ledger-entry", "")`, `("review-report",
  "<date>-<lens>")`.
- `values` is what the caller was given for the new file, in the order of the file's fields;
  `MT.request_digest(kind, values)` is the request a lost answer is found by.
- `render(id) -> (rel, bytes)` is called once in each round, after that round's sync; any
  exception it raises ends the mint `refused`, its text in `error`, nothing pushed.
- The lock order is `sync.lock`, then `flush.lock` (`S/sync.py`). A caller holds no `flush.lock`
  when it calls `mint`; `mint` refuses one that does (`store.holds`, a new public reader of the
  store, `team-handoff`'s).

`flags-approve`: the first statement of `LC._write_cleanup`, before that function's
`locked(root)` (`RESOLUTIONS-records.md` P3); `LC.cleanup` holds no `flush.lock` when it calls
it. So `flags-approve` is After both `team-records` (the table) and `team-handoff` (`MT`).

`team-mint`: the five sites, each a first branch outside the site's own lock (`team-mint.md`).
`D33-16` is its id; `team-handoff` records parts 1 to 4 as built, writes no TR-3 and pins no
site as unwired. **The settlement's request** is the one site that cannot mint where it stands:
`settle_decision` calls `requests.settlement_sync` inside `flush.lock`, and a typed settlement
runs in the decisions rule's hook, with its deadline and no network (`team-records.md` D3). On a
team clone `settlement_sync` therefore mints nothing and returns `None` where a request is owed,
and `requests_reconcile`, which every story survey and every close calls after the command's
opening sync, mints the owed requests after its own `flush.lock` block has ended
(`REQ._mint_owed`). An unpublished settlement is not owed: `REQ.owed` reads the decisions through
`team-records`' doors. `DEC` gets no fourth writer.

### 9.5 Release approval at a hub, and the corrections of `hub-gates.md`

Release approval at a hub is one rule, `hub-deliver`'s, as `RESOLUTIONS-hub.md` P1 and P2 state
it: one hub head over every member, `SH.head_of(SH.hub_heads(root))`, which `hub-run` adds and
which is the `digest` the `verify` close gives `release@C`; `_stale` measures a `release`
decision at a hub by it; `RL.approval(root, cycle, *, repo="")` takes a member's approved commit
from the heads read with the digest (`release.heads`). `hub-gates.md` is not edited: its three
corrections stand in `hub-run.md` 4 and go, sentence by sentence, into its launch notes
(`LAUNCH-NOTES.md`, the bullets whose head names `hub-gates`), with the words of `repo_needed`
for a gate, which its 3.1 left to this close.

### 9.6 The fence's two statements, and the design's copy

`release-tools` is given two statements in files closed to all, each a line of `paths.txt`: in
`tools/build.py::build`, the marker guard's statement that skips `.venv` and the caches also
skips a path under `NEXT / "rewrite"` or `NEXT / "tests" / "design"`; in `TW/universal.test.mjs`,
test `6b.` reads `designPath('tables/methods.toml')`, with the import of
`../design/design_path.mjs`. Its fallbacks and the findings RT-F1 and RT-F6 are not built.
`T/design/MANIFEST.toml` is additive. Its D1 stands: the unit ships the fill tool, the manifest
and the proof; the copy of the design under `T/design/` is made in the commit of cutover step X8,
not now (the sentence "the copy in `T/design/`" of this file's earlier text is corrected so).
`release.yml` keeps the job that pins the marketplace catalogue, reading `CLAUDE_MP_PAT` and
skipping with a warning when it is empty. One step is added to that plan by its launch note:
`verify` first runs `tools/release.py notes --out`, so that a version with no section in the
changelog stops before the tag.

### 9.7 Handed to wave 6 and later

| Thing | Taker | Where it is written |
|---|---|---|
| T-BRANCH (the next holder taking the pushed head, what arrived), `merged_by`; `release.landed` at a hub is `release.repos.<name>.landed`; `D33-27`, part 5's scenario; REL-5; TC-2 | `team-delivery` (6) | `team-handoff.md` 1.3; `hub-deliver.md` 4; `O4` 9.8 |
| `hand_commits`' writer (`D33-5`); T-NOTICE's reading of `release.commit` and `release.landed` | `hand-commits` (6) | `team-handoff.md` 1.3; `../wave-6/ORDER.md` 1 |
| What a flag duty asks of an agent; the cleanup story's criteria | `flags-duties` (6) | `flags-lifecycle.md` 1.3 |
| O-DRIVER around each session of a proof (`D36-13`'s remainder: `OD.before`, `OD.after`, `OD.judge`); the hub through `multi`, `verify` and `release` with no hand-made decision | `proof-drivers` (6) | `origin-proof.md` 6; `RESOLUTIONS-hub.md` 4, item 10 |
| RT-F7 (`plugin_manifest` pins `1.0.0`), RT-F8 (two checks read the spec past `SPEC_DIR`), RT-F3, each with a hunk in `U/test_release_tools_x3.py` | `lint-close` (6) | `RESOLUTIONS-proof.md` 4 |
| `RELEASING.md`; the `## 1.0.0` heading of the changelog | `docs-contrib` (6) | `release-tools.md` 1.3 |
| TR-1, TR-2 (times compared where no link is defined; the route's `human` row for `decision_order`); TM-2; HR-2, HR-3, HR-6; OP-3 | `close-out` (6) | The plans' sections 6 |
| RT-F2 (the fill at X8), RT-F5, RT-F9 (X3's dot-entries; X5) | `cutover` (CO2) | `release-tools.md` 6 |
| HR-5, HR-8, WREL-1, WREL-2, REL-1 (S3); HR-7 (S1); HR-1 (W7); HR-4 (G4a, G4b); FL-1 to FL-5; OP-1, OP-2, OP-5 to OP-7; TM-1; TR-4 (M2); RT-F4 (B0) | No unit to come: `RESOLUTIONS.md` 7 | The plans' sections 6 |
