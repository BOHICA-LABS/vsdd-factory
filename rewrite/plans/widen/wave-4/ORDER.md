# Wave 4: planning groups and what its planners start from

The fourth wave of `../ORDER.md` (section 4, the table "Waves 4 to 7 and the end": 12 units). Written by
the orchestrating session on 2026-11-29 to start the planning; the planning close of wave 4
(`../SCRIPTS.md` 3, the same procedure as waves 1 to 3) rewrites it with the units' exact paths, the needs
inside the wave, the seam if the plans need one, and the stack order, and writes `paths.txt` beside it.
Paths are abbreviated as in `../ORDER.md`; also `SP` = `rewrite/spec`, `FR` = `S/surveys`, `GR`, `GS` =
`G/gate_{release,sweep}.py`, `BL` = `G/baseline.py`, `SR` = `S/status_report.py`.

## 1. What the planners plan against

- **The code** is the trunk commit and the top of the stack that the launch names. The trunk holds the thin
  slice, complete, and fifty-three levels of the widening: wave 1, about half of wave 2 with its fix rounds
  (`LANDED` of `rewrite/tools/make_unit_args_w2.py` is the one list) and `skills-tools` of wave 3. Above it
  stands one stack of closed units: `agents-product`, `status`, `verdicts-rest`, `agents-reviewers`,
  `agents-architect`, `survey-story`, `doctor`, `origin-manifest`, `flags-core`, `rules-order`,
  `rules-secrets`, `jobs-rest` (2), `delivery-governed`, `prelude` (3); `spike-bounds` (2) and
  `gate-release` (3) are closed and join it. Where the stack's code and a plan differ, the code holds.
- **Promises.** What is on neither is read from its plan, never from a worktree's unfinished code. Being
  built: `importer` (2); `origin-verdict`, `spike-walled`, `team-sync`, `skills-authoring`, `survey-build`,
  `wf-spec`, `wf-plan`, `wf-ingest` (3). Not cut: `rules-bash`, `story-rest`, `wf-spike-discover`,
  `gate-sweep`, `team-harness`, `survey-upkeep`, `flags-story`, `flags-plan`, `skills-control` (3). A unit's
  promise is sections 1 (what it leaves to whom) and 3 of its plan (`../wave-3/<key>.md`,
  `../wave-2/importer.md`) and `../wave-3/ORDER.md` 6, 8 and 9 (9.5, 9.6: handed to this wave; 9.7: D41).
  What a closed unit handed on later is in `../wave-3/LAUNCH-NOTES.md` and
  `rewrite/findings/pending/outcomes--orchestrator-widen-<key>.json`; for `prelude`, which has no such
  record, in `rewrite/findings/outcomes/widen-prelude*.json` at the stack's top and
  `rewrite/findings/results/widen-prelude.json` (`build.deferred`). A plan says which promise it planned
  against and is corrected for what was built before its unit is cut.
- **The findings** a unit takes are its entries of `rewrite/findings/triage/widen-wave4.json`, one unit an
  id; `wf-maintain` and `flags-jobs` have none. A second unit that builds a part records it in its own
  outcome file: `CL-R4` (the version rule is `release`'s), `CL-R1` (the sentence of `SP/records/cycle.md`
  is `hub-state`'s), `D36-18` (`origin-refusals` holds it by its master row and builds none of it: every
  line is in `E/`, and `e2e-smoke` writes them, `../ORDER.md` 6). Of `CL-R1` and `P3REQ-03`, `wf-feature`
  writes `SP/workflows/feature.md` alone: the sentence of `SP/config/delivery.md` stands. A finding of
  which a unit of wave 3 still builds a part joins the file when that unit has closed; until then this
  wave's part is planned from 9.6 and section 6 of the holder's plan: `D33-4`, `D33-6`, `D33-19`,
  `P3OPS-13`, `D36-17` (`team-sync`); `D36-3`, `D36-7`, `D36-21` (`origin-verdict`); `P3OPS-07`, `P3REQ-07`
  (`survey-build`); `AU-S2-01`, `S5P-N7` (`story-rest`); `PR3-1` (`skills-control`); `D31-9` (`flags-story`);
  `D33-18` (`rules-bash`; here the calls of the host module by `release` and `team-claims`). No unit plans
  a probe of the real platform that no record gives it: `PR3-4` part 2, `S5P-N12` and `P3COV-08` part 3
  are the probe rounds'.
- **The fence.** The harness of the real story run opens in this wave: `E/`, `U/test_e2e_*.py`,
  `U/e2e_scripted.py`, `U/fixtures/e2e/`. `e2e-story` takes `E/` but the smoke files, with the driver's
  tests and stand-in in `U/` (`ORCH-17`, `fix-story-methods-r2-C1-2` and `widen-auto-allow-r4-C2-1` lie
  there); `e2e-smoke` takes the smoke files and writes their tests in new files; the plans split `E/` by
  path. `fix-driver-attribution` (ORCH-32: the driver passes the two attribution keys empty in
  `--settings`) is closed and not on the trunk: both plans read `E/probe.py::_command` and its test on the
  branch `widen/fix-driver-attribution`, unless the launch says it has landed. Each `wf-*` unit owns its
  workflow files; `hub-state` owns `S/survey.py`. Closed but for a named hunk: `C/dispatch.py`, the step
  store and `R/step_results.py` (`origin-refusals`); `R/gate_guard.py` (`team-claims`);
  `TW/universal.test.mjs` (`origin-report`); for `hub-state` the hook core (`[[repo]]` in the fingerprint),
  `R/merge_guard.py` (a hub's guarded names), `S/worktrees.py`, `S/mount.py::state_remotes`
  (`fix-team-core-C1-3`) and `WF/ingest.js` (`P3REQ-05`). Units of wave 3 on neither the trunk nor the
  stack write the last four first: `rules-bash` `R/merge_guard.py` (`../wave-3/ORDER.md` 1.1);
  `survey-build`, `survey-upkeep` and `team-sync` `S/worktrees.py`; `team-sync` `S/mount.py`; `wf-ingest`
  its script. `hub-state` plans against their plans, and the close cuts it After them or fixes the
  promise. Closed to all: the hand-written prelude, at its cap of 400 lines (what a script lacks in it is
  a finding with the text), `TW/harness.mjs`, `tools/{build,check}.py`, `WF/story.js`, `TW/story*`, `D/`,
  the test project builders. The rest of `../SHARED-FILES.md` holds. A unit that needs a closed file
  changed says what its owner must change and plans the loud refusal, with its test, it gives meanwhile.
- **The story-path rule** holds as `../wave-3/ORDER.md` 1 states it, with its three rules: the changed
  statements listed with the tests that hold them; no statement changed by two units, the second in a
  file cut After the first; the real story run from its worktree before it lands, for a unit that
  changes story-path code, a rule, a workflow script or an agent file.
- **Decisions and platform facts since wave 3 was planned.** D41 (`SP/decisions-later-2.md`;
  `../wave-3/ORDER.md` 9.7) is the last decision; its answers 2, 3, 6, 7 and 16 bear on `release`,
  `wf-maintain` and `hub-state`. Platform items 100 to 108 (`SP/topics/platform-proven-8.md`) and 109
  (`platform-proven-9.md`): 101, a script's `budget.total` is null; 102, one `parallel()` runs at most
  `min(16, CPUs - 2)` thunks and refuses promises; 106, after `/clear` a step's next call carries the new
  session id (OV-6, `origin-refusals`); 107, in 3 of 4 sessions the model ran a script of its own in place
  of the named workflow. Legs P10-3, P10-11 and P10-12 are not run. A plan that would rest on platform
  behaviour nobody has shown says so under open questions as a probe. Open with the user and assumed by
  no plan: the cap on the shipped plugin's size (`ORCH-20`: the trunk is 3,843 bytes under 3,145,728, the
  stack over), so a plan states the bytes its unit ships and builds on neither answer; the backstop of
  D36, clause 2 (`D36R-F-1`). From the real story runs (ORCH-31, ORCH-33; `../wave-3/LAUNCH-NOTES.md`, the
  line of `story-rest`): a stub returns its step object as given, `loop` and `pass` included.
- **How units are built here,** which a plan must fit: each in its own git worktree, by a Sonnet builder
  that has only the plan and the files it cites. A whole-suite run takes two to three hours on this
  machine, so a unit is measured on its own set (the test files its lines of `paths.txt` name, then
  `U/test_story_ready.py`, `U/test_e2e_fixture.py`, `TH/test_step_results.py`,
  `TH/test_ordinary_commands.py` and `T/lint`), and the whole suite runs once before the builder reports
  and on the commit that lands. A cross test, `X/test_<provider>__<consumer>.py`, is the consumer's and
  skips, naming the unit and the promise, until both units are on one tree. A hook-runner test that is
  about no rule passes `entries=()`. No builder and no test starts a real `claude` session: a stand-in is
  used, and the orchestrating session makes the real runs. The rules of `../wave-3/ORDER.md` section 7
  hold, 6.4 among them.

## 2. Planning groups

One planning workflow a group, all at once; the close reads across the groups.

| Group | Units | What its seam review looks at |
|---|---|---|
| State | `hub-state`, `team-claims`, `origin-refusals`, `origin-report` | All four change what a survey does before a run starts and what `status`, `doctor` and the briefing say. `S/survey.py` and the survey, checkpoint and precondition tables as each adds to them (`shipped_script` before the opening sync, the claim after the lock, the `multi` frame); `C/dispatch.py` (a run command refused, `--repo`); names and locks by repository beside claims; the step store and `R/step_results.py`; the rows of `SR.SECTIONS` and `V/doctor/table.py` (`doctor` built the hub's line as `delivery.branches.hub`: `hub-state`'s lines go under it); the schemas, `status` wanted by two of the units; `sync.ROWS` and the additive list |
| Gates | `release`, `flags-jobs` | Both add to the gate and baseline tables of `gate-wave`, `gate-release`, `gate-sweep` and `baseline`. `vsdd release` against the `release` frame of `survey-build`, the hotfix cycle of `survey-upkeep`, `governed.measure`, `D/host.py` in `pr` mode (`D33-27`) and `BL.SOURCES`; the `flags` rows of the three gates, F-RUNBOOK in the release baseline check, the whole-tree forms called from the modules of `flags-story` and `flags-plan` |
| Workflows | `wf-wave`, `wf-verify`, `wf-maintain`, `wf-feature` | Four scripts on one prelude and one harness, each running `story` as a child over a frame of `survey-build` or `survey-plan`. The prelude's helpers as each calls them, none edited (`runStories` and the close reserve, `converge` with `holder`, `holdoutFindings` with `s.config.holdout`, `gated()` with `each`); fix stories through `story new-fix` and what a fix unit returns (`P3OPS-22`); the `merge` decision, one a story in `wave` and one batch in `maintain`; the gate results each reads; the universal profile; each script in the manifest |
| End to end | `e2e-story`, `e2e-smoke` | Both take over the harness of the real story run. The split of `E/` by path (who holds `E/probe.py`, `E/run.py`, the fixtures and the sample project, which the brief of E1 also claims), with `U/test_e2e_fixture.py`, which is in every unit's measured set; the one command line of a real session (`--settings`, `--strict-mcp-config`, `--no-session-persistence`); the kills and what a driver reads after one; the overlays and which probe needs which; budgets and costs; the jobs of `ci.yml` and `e2e.yml` |

Across the groups: smoke probes 7 and 10 and the layer-4 command line against `origin-refusals` (`D36-18`;
`../ORDER.md` 6); universal tests 14 and 15 of `origin-report` against every script; the batch `team-claims`
gives the survey against `runStories` in `wave.js`; the baseline, where `BL.SOURCES` gains `release`'s row
of a release tag while `hub-state` makes a baseline per repository and `gate ingest` one run over every
member (`P3REQ-05`); `G/gate_wave.py`, `GR` and `GS`, where `hub-state` replaces the hub and `--repo`
refusals and `flags-jobs` adds the `flags` rows; `verify` run once at a hub (`P3REQ-05`) against
`wf-verify`'s `verify.js`, and `release` against the close of `verify` and a hub's one release decision;
the `flags` check against the scripts that read the three gates; `--repo` in every survey, gate and
script; every unit that adds a command, a schema, a row of `status` or `doctor`, a survey row or a
workflow script; every unit's bytes against the size cap.

## 3. Handed to this wave with no ledger entry

From `../wave-3/ORDER.md` (`9.x` is a section of it) and the records that wait for a landing
(`rewrite/findings/pending/`); a plan named alone is `../wave-3/<key>.md`.

| Thing | Unit | Where it is written |
|---|---|---|
| `SP/topics/wave-script.md` filters `!u.deferred`, false for every unit (SB-F3) | `wf-wave` | 9.6; `survey-build.md` 6 |
| `SP/workflows/verify.md`, "`trivial`, baseline only" (GR-1, SB-F8) | The spec round after the landings edits it; `wf-verify` reads "the suite and traceability" (D40, answer 3), writes the list's other entries (`AU-P2-05`, `CL-R4`) and reads `GR.review_rounds` and `GR.standing` | 9.4, 9.6; the pending record and triage of `gate-release` |
| One batched `merge` decision a `maintain` run, with a hunk in `FR/maintain.py` (G4B-7); the keys of the sweep's result the script reads (GS-3); its call of `story new-fix --maintain`; what `holdout-eval` returns, in `SP/workflows/maintain.md` (WB-agents-reviewers-1) | `wf-maintain` | 9.5, 9.6, 9.8; `gate-sweep.md` 6; the pending records of `delivery-governed` and `agents-reviewers` |
| `closure(c, "release")` with `version` and `tag`; a release tag as a baseline, one row of `BL.SOURCES`; `governed.measure` | `release` | 9.6; section 1 of `survey-build.md`, `gate-release.md`, `delivery-governed.md` |
| Every hub and `--repo` refusal built so far (the surveys, the gates, `story new-fix`; F-CHOICE and F-READY, FP-6); how the confirmed list reaches `init --hub` (SC-3) | `hub-state` | 9.6; section 1 of each plan |
| Its rows of `sync.ROWS` and its survey row after `begin`; the rules `here` and `elsewhere` of `adoption.RULES`; `claims_built()`, which ends the refusal M-CLAIMS; the claim lines of `status` | `team-claims` | 9.6; section 1 of `team-sync.md`, `survey-upkeep.md` |
| The `flags` check of `gate wave`, `gate release` and `gate sweep`, a row in each gate's table (GS-4) | `flags-jobs` | 9.6; `gate-release.md` 3.3; `gate-sweep.md` 3.4 |
| `/clear` as a command in the message test, `session_cleared` in its map (OV-6) | `origin-refusals` | 9.6; `origin-verdict.md` 6 |
| The live probe of the rules `bash-git` and `bash-destructive` | `e2e-smoke` | 9.6; `rules-bash.md` 1 |
