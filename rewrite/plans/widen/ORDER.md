# The widening: order of work

How the rest of 1.0 is built after the thin slice: 91 packages, 111 units in seven waves, then cutover
(the five packages and units of decision D36 were added on 2026-11-25, after the review; the unit
`survey-story` on 2026-11-26, at the planning close of wave 2; the unit `spike-walled` the same day, by
decision D40, answer 11; the unit `survey-upkeep` on 2026-11-27, at the planning close of wave 3; the
unit `hub-gates` on 2026-11-30, at the planning close of wave 4, cut from `hub-state` into wave 5; the
units `team-handoff`, `team-mint`, `hub-deliver` and `flags-approve` on 2026-12-02, at the planning
close of wave 5, cut from `team-records`, `hub-run` and `flags-lifecycle`: `wave-5/ORDER.md` 9.1; the
units `proof-team-2`, `proof-team-3`, `docs-user-2` and `docs-user-3` the same day, at the planning
close of wave 7, cut from `proof-team` and `docs-user`, whose first cuts are `proof-team-1` and
`docs-user-1`: `wave-7/ORDER.md` 4 and 8; the units `lint-first`, `team-delivery-a`,
`hand-commits-1`, `flags-duties-a` and `flags-duties-b` the same day, at the planning close of wave 6,
cut from `lint-close`, `team-delivery`, `hand-commits` and `flags-duties`, whose last cuts keep those
keys: `wave-6/ORDER.md` 9.1).
Written 2026-11-25 against commit `0f52e854` and `rewrite/STATE.md` of 13:54, and corrected for
`REVIEW.md` (one line per finding in `RESOLUTIONS.md`). Beside it: `ORCHESTRATION.md` (how a unit is
built and lands), `HELPER.md` and `SCRIPTS.md` (the git helper; the workflow scripts),
`SHARED-FILES.md` (files many units touch), `PACKAGES.md` (each package: what exists, which units
build it), `wave-1/ORDER.md` and `wave-1/paths.txt` (wave 1 in exact paths). Briefs:
`rewrite/spec/packages/<ID>.md`. Findings: `rewrite/findings/by-package/<ID>.md`. The order's rules:
`rewrite/spec/packaging/build-plan.md`. What the slice left: the lists "Left for when the build
widens" in `rewrite/plans/step-3/` to `step-6/`.

Paths: `P` = `next/plugins/vsdd-factory`; `V` = `P/py/vsdd`; `S`, `G`, `H`, `R`, `D`, `C` = `V/state`,
`V/gates`, `V/hooks`, `V/rules`, `V/delivery`, `V/cli`; `T` = `next/tests`; `U`, `TH`, `TW`, `E`, `X` =
`T/unit`, `T/hooks`, `T/workflows`, `T/e2e`, `T/cross`; `WF` = `P/workflows`.

## 1. Words

- **Unit:** what one builder and one reviewer carry in one run, from one plan, in its own git
  worktree. **Closed:** done as `REVIEW-CHECKLIST.md` defines it (no blocker open, no major on the
  path of ordinary use, everything else open has an owner and a resolution in the ledger) and sealed.
- **The trunk** is `rewrite/v1` in the main checkout, and it is the only line. The slice's last steps
  are committed on it and units land on it by fast-forward. Nothing is merged into anything.
- **The hold.** Until the slice is complete (step 6 reported, the first real run passed, its fixes
  confirmed, every check passed in the main checkout, all of it committed), nothing of the widening
  lands: the first real run is made on the slice's own code. `unit.sh land` refuses while the file
  `HOLD` is in this directory; the orchestrating session removes it to end the hold.
- **The stack:** closed units replayed one on another above the trunk, those that others wait for
  lowest. A unit whose After units are all on the stack is cut from its top, so the hold delays
  landings and not building. When the hold ends the stack is replayed on the trunk, checked and
  landed (`ORCHESTRATION.md` 5).
- **Wave:** a planning batch and a reading point, not a barrier. Its unit plans are written,
  seam-reviewed and corrected together, and when its last unit has landed the trunk is read on a
  quiet tree. A unit starts as soon as its After units have landed (during the hold: are on the
  stack) and a place in the window is free.
- **Green,** of the trunk when a wave closes: its units landed, every check passed in the main
  checkout with no agent writing there, the cross tests and the story run passed
  (`ORCHESTRATION.md` 5.5).
- **Seam:** a mechanical change made by a `widen-fix-open` run in a worktree `seam-<n>`, checked and
  stacked like a unit, below the units that need it (section 2).
- **The hook core:** `H/{model,main,emit}.py`, `H/registry.py` outside its row markers,
  `T/lint/test_hooks_wiring.py`, `TH/runner_helpers.py`.

## 2. Files many units touch

The table is `SHARED-FILES.md` in this directory: one owner or one rule for every file that more
than one unit writes, from the hook rule rows to `ci.yml`, with the story-path rule and the two
seams (seam 1 before a rule unit is cut, seam 2 before a unit that adds a schema is cut). The exact
paths of each unit, disjoint within a wave, and each sanctioned edit in another unit's file are in
`wave-<N>/paths.txt`; `unit.sh scope` holds a unit's changed files against them.

## 3. The window, the hold and the waves

Up to 8 units are in flight at once, 6 while two slice units build in the main checkout; probe P3
sets the number again. A free place goes to the unit that may start and whose chain to the proofs
is longest (section 8), then in table order.

| Wave | Units | Its plans are written | A unit of it starts when |
|---|---|---|---|
| 1 | 15, and 2 run from the main checkout | Now (section 9) | Its plan is corrected; four rule units are cut from seam 1, and `walls-read` from the stack's top once the three it comes after are there (section 6). Base: the newest trunk commit that passed every check on a quiet tree, `0f52e854` or later, never `db0d655c` |
| 2 | 29 | While wave 1 builds | Its After units are on the stack; steps 4 and 5 of the slice are committed; seam 2 is below it (every unit but `delivery-pr`: `wave-2/ORDER.md` 3) |
| 3 to 6 | 21, 12, 11, 12 | While the wave before builds | Its After units have landed (during the hold: are on the stack) |
| 7 | 8 | While wave 6 builds | Each unit when the builders of the units it stands on are done (`wave-7/ORDER.md` 8). The three proofs' runs: wave 6 green; all 91 packages built; the story run passed at the roster tier |
| End | 1 | | E3, E4 and M5 passed on one commit |

- **These wait for the first real run, whatever else is ready:** `rules-order`, `jobs-rest`,
  `origin-manifest`, `verdicts-rest`, `survey-story` (2; the last two joined at the planning close
  of wave 2), `prelude`, `story-rest`, `survey-build` (3). Each rewrites story-path code or owns a file of
  step 6, so its base must hold the slice as that run left it. A unit whose plan finds it must
  rewrite such code joins them. No agent unit of wave 2 goes on the stack before that run's fix
  round is on the trunk (`wave-2/ORDER.md` 8).
- **If the slice changes what a stacked unit built on,** the unit meets the change when the stack
  is replayed on the new trunk commit: a conflict or a red check there is a fix round in its
  worktree, with confirmation, before anything above it is trusted.
- **Plans run one wave ahead:** those of wave N+1 are written while wave N builds, and corrected
  for what wave N built before a unit of N+1 is cut. `rewrite/STATE.md` names the units in flight
  and the stack in order (`ORCHESTRATION.md` 8).
- **A package added by a later decision** gets a row in `PACKAGES.md` and a unit in the first wave
  whose plans are not yet written and whose After units allow it: so the five packages of decision
  D36 (only a shipped workflow script delivers a story; `rewrite/spec/registry.d/d36.toml`), the
  `origin-*` units of waves 2 to 5. `ORCH-7` is answered: no
  guard at the ref in 1.0; `doctor` and `skills-control` build the branch-protection check.

## 4. Units

"After" names the units a unit builds on, beyond the slice: it starts when they have landed (during
the hold: are on the stack). What a unit needs of a unit built at the same time is in section 6.
"All of X" is the whole brief of package X. "Rows" are rows in the tables of section 2.

### Wave 1

Fifteen units in worktrees and two run from the main checkout. One comes after others: `walls-read`
is cut from the stack's top once `session-rules`, `walls-write` and `gate-guard` are on it (section
6; the planning close of wave 1). The other four rule units are cut from seam 1. `wave-1/ORDER.md`
has the table: what each builds, its exact paths,
what it must not touch and the findings it takes.

- **State:** `records-locks` (S2a, S2b), `cycles` (S3, S2a, S4), `catalogue` (S1, C2),
  `init-detect` (S1), `registers-spikes` and `registers-ideas` (S6).
- **Rules:** `walls-read` (H3, C2), `walls-write` (H3), `gate-guard` and `auto-allow` (H6),
  `session-rules` (H9, H1; it owns the hook core).
- **Tools:** `observe` (T3), `export` (T5), `preview` (K3a), `ci` (B7).
- **After `ci` has landed** (decision D39, answer 15): the orchestrating session adds a root
  `.github/workflows/next.yml` that runs the jobs of `next/.github/workflows/ci.yml` on pushes of
  `rewrite/v1`: the one file created outside `next/`, deleted at cutover step X3. It is the build's
  only Linux run; what it shows on its first push is triaged like a probe's result.
- **From the main checkout, not in a worktree:** `probes-7` (B8), a probe round for the items
  still open; `install-check` (R0), built and tried in a scratch clone of the marketplace
  repository, its pull request waiting for the user.

### Wave 2

| Key | Packages | Builds | Owns | After |
|---|---|---|---|---|
| `survey-plan` | S3, S4 | The per-workflow frame; survey and checkpoint of `spec`, `plan`, `feature`, `discover`, `ingest`, `spike`; `checkpoint brief`; routes 3 to 11; request queueing; notification; the plan fixture | The survey and checkpoint modules of `S/`, `S/surveys/` | cycles, records-locks, catalogue, registers-ideas |
| `survey-story` | S3, S4 | The story-path part of `survey-plan` (`wave-2/survey-story.md`): `amend` and `open-spike` settled, the story held while its request is active; a stale approved specification opened again by `survey story`; the story checkpoint's push through `survey-plan`'s checkpoint table; route rows 10, 12, 14's clause and the spike line; two rows of `status`'s table (`spec_stale`; the rules with repeated `rule.error` events, HC-3) | `S/surveys/push_rows.py`, `S/status_{spec_stale,rule_errors}.py`; hunks in `S/{decisions,survey,checkpoint,route}.py` | survey-plan, status, hook-core; the first real run |
| `status` | S2c, S2a, S2b, H9 | All of S2c, `status --fix` removing a delivered story's leftover worktree included; the `session-briefing` rule; notes and `vsdd note`; the driver flag and `vsdd driver` | `S/{status,notes,driver}.py` and commands, `R/session_briefing.py` | both registers, session-rules, cycles, records-locks, catalogue, init-detect; team-core, survey-plan |
| `config-set` | S1 | `config set`; the config schema with every section of the design; the key-table findings | `V/config.py`, `S/cmd_config*.py`, `C/dispatch.py` | catalogue |
| `importer` | S5 | All but the feature fixture | `S/imports/`, `S/cmd_import.py` | catalogue, cycles, init-detect, records-locks; baseline, flags-core |
| `artifacts-rule` | H4, S1 | All of H4; the lock check of `validate` | `R/artifacts.py`, `H/edits.py`, `S/cmd_validate.py` | catalogue, records-locks, walls-write |
| `spike-bounds` | H8, C2 | All of H8 | `R/spike_bounds.py`, `H/admissions.py` | registers-spikes, both walls, gate-guard, session-rules |
| `rules-secrets` | H2 | `secrets` | `R/secrets.py` | walls-read, auto-allow |
| `hook-core` | H1 | The config fingerprint over every section the spec lists, `[team]` included; the H1 findings; what `rules-order` needs of the core | The hook core, `H/{caller,gitfs,policy}.py` | session-rules |
| `doctor` | T1 | All of T1 as a table of checks, with the `{port}` check and the branch-protection check (`ORCH-7`) | `C/cmd_doctor.py`, `V/doctor/` | session-rules, init-detect, export; team-core and delivery-pr (inside the wave: After) |
| `gate-plan` | G5 | All of G5; `feature route` takes a file (`P3SEAM-01`) | `G/{gate_spec,gate_plan,schedule}.py` and commands | catalogue, cycles |
| `baseline` | G7, G2 | `gate ingest`, the baseline record; in the story gates the baseline comparison, the flaky rerun, red at a recorded commit | `G/{gate_red,gate_green,gate_demo,gate_ingest,gatelib,junit,diffpatch,baseline}.py` | - |
| `gate-wave` | G6a | `gate wave` as one job with its check table: suite, lint, build, rounds, settle, rotation, fix units | `G/{gate_wave,treejob}.py` and command | catalogue |
| `wave-checks` | G6a | Mutation, clone fidelity, the UI check: three rows joined at the merge | `G/checks/` | gate-wave |
| `delivery-pr` | G4a | `pr` mode behind one host module (`D33-18`); the `gh` double | `D/`, `T/doubles/gh` | - |
| `verdicts-rest` | G3 | `review show`, `review prepare`; the other four perimeters; holdout findings; walled findings and the evaluation file | `S/{verdicts,convergence,steps,gate_evidence,cmd_review}.py`, `T/conformance/` | records-locks; the first real run |
| `jobs-rest` | G1 | `env start` as one loop under one rule, and its test that fails under load; the readiness probe; the log cap | `G/{jobs,job_worker,env,cmd_env}.py` | the first real run; doctor |
| `schemas` | C1 | Seven schemas (section 2) with fixtures; C1's findings | Those files | - |
| `agents-product`, `agents-analysis` | A2a; A3 | All of each: five agents, 22 methods (two units) | Their files in `P/agents/`, `P/methods/` | `agents-product`: catalogue, export, gate-guard; gate-plan. `agents-analysis`: registers-spikes, catalogue, walls-write, gate-guard |
| `agents-architect`, `agents-builders` | A2b; A4 | The methods the story does not use; story-writer (two units) | The same | `agents-architect`: catalogue, gate-guard, walls-write, walls-read; gate-plan, agents-product, agents-builders, agents-support. `agents-builders`: - |
| `agents-support` | A5, A1 | The other methods of technical-writer and devops; the frame's findings | The same | export |
| `agents-reviewers` | A6a, A6b | code-reviewer; the adversary's other methods; all of A6b | The same | agents-product |
| `lint` | B6, B0, B1, B2 | The ten lint checks not built; the foundation findings | `T/lint/` but the wiring test and the lint files other units own; `tools/check.py` but its schema names | catalogue, gate-guard, ci, observe, preview, export |
| `team-core` | M6 | All but the status and doctor lines | `S/{clone,preflight}.py`; `[team]` rows; one hunk in `S/cmd_init.py` | init-detect, records-locks |
| `flags-core` | F1 | `[flags]` keys, with `require` in its four values and the default the user confirmed, `high-risk`; the scanner; the `flag` kind; the story keys `flag` and `flag_exempt`, which override the default for one story | `V/flags/scanner.py`, `P/templates/flag.md`; rows | catalogue, records-locks; config-set, artifacts-rule |
| `rules-order` | H5, H7 | The git-command reader; H5's findings, hotfix branches, `@method` grants; the `decisions` rule; walled findings in `step-results` | The three built rules, `R/decisions.py`, `H/{shell,writes,gitcmd}.py`, `V/grounding.py` | walls-write, session-rules; hook-core; the first real run |
| `origin-manifest` | P1 | First the probe of `D36-16` (macOS and Linux), reported to the orchestrating session; the workflow manifest as the seventh product of `tools/build.py` with its reader, its refusals, its `--check` and the `.gitattributes` line; the function behind the install lines of `doctor` | `H/workflow-scripts.toml` and its reader; one product in `tools/build.py`; a row for `doctor` | the first real run; doctor |

### Wave 3

| Key | Packages | Builds | Owns | After |
|---|---|---|---|---|
| `survey-build` | S3 | The story as a frame; survey and checkpoint of `wave`, `verify`, `release`, `maintain`; the tool's verdict and the stages it judges in every frame; holdout evaluations; `merge` decisions, descoping; a hotfix cycle's target; routes 5, 17 to 19 | The same modules, with `S/{story_unit,admission,worktrees}.py` | survey-plan, verdicts-rest, survey-story, gate-wave; prelude |
| `survey-upkeep` | S3 | The part cut out of `survey-build` at the planning close of wave 3 (`wave-3/survey-upkeep.md`): the hotfix opening; adoption and the `conflict` unit; `create_spike`, spike retention; the baseline's late measurements; status `proven`; two repairs; the stage of a scan and of a spike run; the ingest packet's rows | `S/{adoption,status_survey_build}.py`, five row modules of `S/surveys/`; hunks, `S/remeasure.py` among them | survey-build, baseline, delivery-pr, team-core, status |
| `gate-release` | G6b | All of G6b | `G/gate_release.py`, `G/checks/` | gate-wave, wave-checks, baseline, verdicts-rest, config-set |
| `gate-sweep` | G7 | `gate sweep` | `G/gate_sweep.py`, `G/sweeps/` | gate-wave, schemas, gate-plan, wave-checks, config-set; gate-release |
| `delivery-governed` | G4b | All of G4b | `D/` | delivery-pr, gate-wave, verdicts-rest, team-core, schemas |
| `rules-bash` | H2 | `bash-destructive`, `bash-git`, the command families | `R/{bash_destructive,bash_git}.py`, their table | rules-order, delivery-pr, rules-secrets, config-set, spike-bounds |
| `prelude` | B4a, B5 | Their findings: an empty object per schema, `gated()` with `each`, `direct` after a cap | The hand-written files of section 2 | origin-manifest, config-set, survey-plan, schemas, gate-plan, agents-support, lint |
| `story-rest` | W2 | `ci_failed`, `awaiting_merge`; a re-freeze after a repair; spikes served | `WF/story.js`, `TW/story*` | delivery-pr, spike-bounds, agents-analysis; prelude |
| `wf-spike-discover` | W1, W10 | `spike.js`, `discover.js` | Workflow files | survey-plan, spike-bounds, the agents; prelude, spike-walled |
| `spike-walled` | S6, H8, C2 | The walled spike (`P3REQ-09` parts 2 to 4; decision D40, answer 11): a spike whose asker may read `holdout` keeps its ledger entry in the holdout-evaluations class and is named elsewhere by its id only; its kept worktree is denied to callers denied `holdout`; its cached finding is returned only to askers that may read `holdout`; the refusal of such an asker that `spike-bounds` builds meanwhile goes | Hunks named at wave 3's planning in `S/spikes.py`, `S/artifacts.py` (the kind's second place), `R/spike_bounds.py`, `V/policy/walls.toml` | spike-bounds, registers-spikes, catalogue, walls-read, flags-core |
| `wf-spec`, `wf-plan` | W4; W5 | `spec.js`; `plan.js` (two units) | Workflow files | survey-plan, gate-plan, the agents; prelude. `wf-spec` also verdicts-rest, rules-order; `wf-plan` also schemas |
| `wf-ingest` | W9 | `ingest.js` | Workflow files | survey-plan, baseline, the agents, schemas; prelude |
| `skills-control` | K1 | All of K1; `setup` checks branch protection (`ORCH-7`) | Four skill folders | status, doctor, importer, gate-guard, rules-order, agents-architect, team-core, lint |
| `skills-authoring` | K2 | All of K2 | Four skill folders | the agents, registers-ideas, verdicts-rest, survey-plan, status |
| `skills-tools` | K3b | All of K3b | Four skill folders | agents-analysis, observe, export, lint |
| `team-sync` | M1, M6 | All of M1; M6's status lines | `S/{sync,cmd_sync,gitrun,commits}.py`; rows; one field in `G/jobs.py` | team-core, status, survey-plan, jobs-rest, doctor |
| `team-harness` | M5 | The two-clone harness and the delivery double | `T/team/` | team-core, delivery-pr, config-set; team-sync |
| `flags-plan` | F5, F1 | All of F5; F-FILL in the survey; the status lines, which show each story's override of the default | `V/flags/plan_checks.py`; rows | flags-core, gate-plan, survey-plan, status; flags-story, team-sync |
| `flags-story` | F2 | All of F2 | `V/flags/story_checks.py`; hunks in `G/gate_{red,green}.py` and `R/secrets.py` | flags-core, baseline, rules-secrets, verdicts-rest, jobs-rest; survey-build, team-sync, rules-bash, gate-release |
| `origin-verdict` | P4 | All of P4: the `PostToolUse` wire for `Workflow`; the rule `script-origin` (recorder and verdict), its row before `step-results`; the launch record; `origin` in the hook context and the caller marker; the list of run commands with its lint | `R/script_origin.py`, the launch record's module and schema; rows; hunks in the hook core and `H/caller.py` | origin-manifest, hook-core, rules-order, schemas, config-set |

### Waves 4 to 7 and the end

| Key (wave) | Packages | Builds | Owns | After |
|---|---|---|---|---|
| `release` (4) | G7 | `vsdd release` | `G/{release,release_files,release_land,cmd_release}.py` | delivery-governed, gate-release, gate-sweep, survey-build, survey-upkeep |
| `hub-state` (4) | S1, S2a, S3 | The hub, all but its gates (cut in two at the planning close of wave 4: `wave-4/ORDER.md` 9.1): `init --hub`, `[[repo]]`, names and locks by repository, `--repo` in every survey, a worktree per repository; the `multi` survey and checkpoint; one row in `doctor`'s `delivery` section | The hub paths of `S/`; `S/survey.py` | survey-build, config-set, jobs-rest, survey-upkeep, team-sync, rules-bash, spike-walled; origin-refusals and team-claims (inside the wave: After) |
| `wf-wave`, `wf-verify`, `wf-maintain` (4) | W3; W7; W11 | `wave.js`; `verify.js`; `maintain.js` (three units) | Workflow files | story-rest, prelude, survey-build; then delivery-governed and gate-wave; gate-release; gate-sweep. `wf-wave` and `wf-verify` also the round `fix-measured-verdicts` (`wave-4/ORDER.md` 9.6) |
| `wf-feature` (4) | W6, S5 | `feature.js`; the import-then-feature fixture | Workflow files | wf-spec, story-rest, prelude, importer, survey-build |
| `team-claims` (4) | M2 | All of M2; the "machine lease" the slice's plans left is these claims | `S/{claims,cmd_claim}.py`; rows; a hunk in `R/gate_guard.py` | team-sync, gate-plan, delivery-governed, prelude, survey-upkeep |
| `flags-jobs` (4) | F6 | All of F6 | `V/flags/tree_checks.py`; rows | flags-story, flags-plan, gate-release, gate-sweep |
| `e2e-story` (4) | E2 | The three kills, the eleven-minute gate, the `pr` run, budgets, `e2e.yml` | `E/` but the smoke files | story-rest, delivery-pr |
| `e2e-smoke` (4) | E1 | The probe runner, the smoke probes, the other overlays, the prompt counts | The smoke files of `E/` | rules-bash, wf-spike-discover; e2e-story (inside the wave: After), and with it story-rest, delivery-pr |
| `origin-refusals` (4) | P2 | All of P2: the precondition `shipped_script` of the survey, the dispatcher's refusal of a run command, `not_shipped_run` in `step-results` and the step store; the one message function; the event `origin.refused`; the marker test helper; `D36-18` | Its own module in `S/`; hunks in the survey, `C/dispatch.py`, the step store and `R/step_results.py` | origin-verdict, survey-build, rules-order |
| `origin-report` (4) | P5 | All of P5: the lines of `status`, `doctor` and the briefing from one function; the two universal harness tests | Its own module; rows for `status` and `doctor`; two tests in `TW/` | origin-refusals (inside the wave: After), status, doctor, prelude |
| `wf-release` (5) | W7 | `release.js` | Workflow files | release, wf-verify, survey-build |
| `hub-gates` (5) | G1, G2 | The gates at a hub, cut from `hub-state` at the planning close of wave 4 (plan: `wave-4/hub-gates.md`): a member's site and baseline in the story gates; `--repo` in `env start`, `gate wave`, `gate ingest`, `gate release`, `gate sweep`; `gate ingest` and `gate release` over every member, joined; `feature route` and `gate plan` at a hub; `treejob.Scope.repo` | `G/hubgate.py`; hunks in `G/`, `V/flags/plan_checks.py`, `WF/ingest.js` | hub-state, team-claims, release, flags-jobs, gate-release, gate-sweep, flags-plan, wf-ingest; the round `fix-gate-release` |
| `hub-run` (5) | G7, W12 | `gate contracts`, `gate integration`, `repos split`, `repos scan`; all of W12; the member a fix story names. Hub delivery went to `hub-deliver` at the planning close of wave 5 (`wave-5/ORDER.md` 9.1) | `G/{gate_contracts,gate_integration,repos}.py`, workflow files | hub-state, release, wf-wave; hub-gates (inside the wave: After) |
| `hub-deliver` (5) | G7 | Cut from `hub-run` at the planning close of wave 5 (plan: `wave-5/hub-deliver.md`): `story deliver`, `story new-fix` and `vsdd release` at a hub, with the release's approval; the `flags` check a repository and the flag rows at a hub; the joined release answer | Hunks in `D/`, `G/release*.py`, `G/hubgate.py`, `V/flags/`, `S/decisions.py` | hub-state, release, flags-jobs; hub-run, hub-gates, team-records, flags-lifecycle and flags-approve (inside the wave: After) |
| `team-records` (5) | M3 | The first of M3's three units since the planning close of wave 5 (`wave-5/ORDER.md` 9.1): who settled a decision, the stored order of decisions, a settlement that counts once the remote holds it, the settle checks, the status lines | `S/{decisions,cmd_decide}.py` | team-claims, skills-control, rules-order |
| `team-handoff` (5) | M3 | Cut from `team-records` (plan: `wave-5/team-handoff.md`): the hand-off of a story in flight, `vsdd claim release`, an id minted inside a sync with the stories of `E-0`, the counts and the run ids | `S/{handoff,minting,stuck,cmd_claim_release}.py`; a hunk in `S/claims.py` | team-claims; team-records and hub-run (inside the wave: After) |
| `team-mint` (5) | M3 | T-MINT at the five other minting sites, a unit made at the planning close of wave 5 (plan: `wave-5/team-mint.md`): the epics and `E-0` stories of `vsdd new`, `idea register`, a change request and a settlement's request, `spike open`, `review prepare` | `S/mint_sites.py`; a hunk in each site's file | team-claims; team-handoff, team-records and flags-lifecycle (inside the wave: After) |
| `flags-lifecycle` (5) | F3 | All of F3 but F-APPROVE's entry in `vsdd decide` and the cleanup story's id inside a sync, which are its second unit's since the planning close of wave 5 (`wave-5/ORDER.md` 9.1) | `V/flags/lifecycle.py`; rows; the pull-request body | flags-jobs, delivery-governed, release; its second unit, `flags-approve`, also team-records and team-handoff |
| `flags-approve` (5) | F3 | Cut from `flags-lifecycle` (plan: `wave-5/flags-approve.md`): F-APPROVE in `vsdd decide` (`flags=` on a `spec` approval, `until=` on the reject of a flag's removal), the table's lines, the cleanup story's id inside a sync | Hunks in `S/decisions.py`, `V/flags/lifecycle.py` | flags-jobs, release; flags-lifecycle, team-records and team-handoff (inside the wave: After) |
| `release-tools` (5) | R1, CO1 | All of both | `tools/{release,cutover}.py`, `release.yml`, the migration page | ci, importer, e2e-story |
| `origin-proof` (5) | P3 | All of P3: the check every headless driver makes around a session, and its use in the story tier; the nine-leg probe on the real platform; the conformance facts, with the conformance job of `e2e.yml`, a job below that file's marker line (the planning close of wave 4); the tested-through version with its release check (`D36-20`) | The driver check in `E/`; the probe; rows in `T/conformance/` | origin-report, e2e-smoke, e2e-story, wf-spike-discover |
| `team-delivery-a` (6) | M4 | The first cut of `team-delivery` (the planning close of wave 6: `wave-6/ORDER.md` 4, 9.1): delivery on a team (the refusals, who merged and what landed, a merge the host makes later or one made outside the tool); the table that judges a story branch at a push, with the writer of the hand commits it brings in | `D/{branch,adopt,team}.py`; hunks in `D/`, `WF/story.js` | hub-deliver, flags-lifecycle, team-claims, team-records |
| `team-delivery` (6) | M4 | The second cut, which keeps the key: the survey's step for a story branch, a wave on a team, the hand items a delivery answers and the three scripts show (one hunk of `WF/verify.js` among them), `host.release` in `D/host.py` (REL-5 of `release`, built as on a yes of its probe) | `FR/row_team_{delivery,blocks}.py`; hunks in `D/`, `G/release{,_land}.py`, `G/gate_wave.py`, `WF/{story,wave,verify}.js` | team-handoff, team-claims, survey-upkeep, release, wf-wave, wf-verify, flags-jobs, hub-gates, hub-run; team-delivery-a and hand-commits-1 (inside the wave: After) |
| `hand-commits-1` (6) | M4 | The first cut of `hand-commits` (`wave-6/ORDER.md` 4, 9.1): the library that lists the commits the factory did not make, with team use on or off; the survey's report, `status`, the checkpoint and packet rows; the schema keys; one section of three reviewer methods | `S/{handcommits,status_hand}.py`, `FR/row_hand_commits.py`; rows | survey-build; release, team-claims and team-delivery-a are met as plans |
| `hand-commits` (6) | M4 | The second cut, which keeps the key: the gates' listing with a patch a commit, the verdict's and the story unit's items, the change log's row, the green gate's line beside a failure; a scenario at each perimeter | Hunks in `G/gate_{wave,release}.py`, `G/gatelib.py`, `S/verdicts.py`, `S/story_unit.py`, `G/release_files.py` | flags-story, team-handoff, release, wf-wave, wf-verify, flags-lifecycle, hub-deliver; hand-commits-1 and team-delivery (inside the wave: After) |
| `flags-duties-a` (6) | F4 | The first cut of `flags-duties` (`wave-6/ORDER.md` 4, 9.1): the section in each of the 24 method files, L-FLAG, the type `flag` of `author` | Sections in `P/methods/`, `T/lint/test_flag_duties.py` | skills-authoring, the agent units; cut at once |
| `flags-duties-b` (6) | F4 | The second cut: the eight scenarios through the shipped scripts | `TW/flag_*`, two files of `U/` | flags-lifecycle, wf-plan, wf-feature, wf-maintain; flags-duties-a (inside the wave: After); flags-approve and team-delivery are met as plans |
| `flags-duties` (6) | F4 | The third cut, which keeps the key: the overlay of a story behind a flag, its loader, the leg `behind-flag` of the story tier | The overlay; hunks in `E/legs.py`, `E/run.py`, `E/probes/story.py`, `e2e.yml` | flags-approve, origin-proof; flags-duties-a (inside the wave: After) |
| `proof-drivers` (6) | E3, E4 | One command that plays a proof from a script on a recipe's project, and the record a run leaves; five scripts and recipes (the four further shapes, the import fixture); the checks of a run are wave 7's | `E/proofs/` but the two files of checks, `E/briefs/`, four fixture directories | origin-proof, e2e-story; e2e-smoke, hub-run, hub-deliver, wf-release and team-delivery-a are met as plans (the hub half first runs at its sync onto hub-run and hub-deliver) |
| `lint-first` (6) | B6 | The first unit of the lint's close (`wave-6/ORDER.md` 4, 9.1): the hook rows sorted into the order of `rules.toml`, with the check that keeps them so; the Markdown readers; six ruff findings cleaned; the halves the base satisfies made two-sided, the waiting ones behind one switch; `check.py e2e-smoke` | `tools/check.py`, `T/lint/shipped_lint.py`, six new lint files; hunks | None: cut at once, from the stack's top |
| `lint-close` (6) | B6 | The second unit, which keeps the key: the switch on and the second half of every one-sided check; the per-method rows in one table; what pytest collects in CI; every documented event type emitted; the release tooling's and the preview lint's left findings | Three new lint files; hunks in `tools/check.py`, `T/lint/` | waves 1 to 5; every other unit of wave 6, the round `ci-legs` and the round that emits `commit.made` |
| `docs-contrib` (6) | D3 | All of D3 | The root documents | ci; release-tools is met as a plan; cut at once, and it lands after lint-first |
| `close-out` (6) | none of its own | Every `left-for-builder` entry whose package has no unit still to come, from the list kept in `rewrite/STATE.md`: `widen-fix-open` runs grouped by owner, beside the wave's other units where files are disjoint, and a last pass when those have landed. What is left then is a limit written in the spec file that owns the fact | Named for each run | waves 1 to 5 |
| `proof-green`, `proof-brown` (7) | E3; E4 | The checks of each proof's run (two units). The split with `proof-drivers` is by path: one file of checks a proof under `E/proofs/`, with its test; the drivers, fixtures, overlays and `E/briefs/` are `proof-drivers`'. The proofs themselves are real runs the orchestrating session makes (`wave-7/ORDER.md` 9) | `E/proofs/{green,brown}_checks.py`, their tests. Fixes go to the owning package | proof-drivers. Each is cut when that unit's builder is done; `close-out`'s rounds bind the runs, not the cut |
| `proof-team-1` (7) | M5 | The first cut of `proof-team` (the planning close of wave 7: `wave-7/ORDER.md` 4, 8): the reader of the recorded git calls, the mirror, the scenario support, the driver of the two-session run, the eight scenarios whose checks are M1's and M6's | New files of `T/team/`, `E/team_run.py`; two hunks | team-harness: cut when its fixes are done |
| `proof-team-2` (7) | M5 | The other 36 scenarios, the run's other checks, the leg `team` of the story tier | Seven test files of `T/team/`; hunks in two modules of part 1 and in the story tier's driver | team-claims, team-records, team-handoff, team-mint, team-delivery, hand-commits, the units of wave 6 that build HC-2 and HC-4, the batch co-e2e; proof-team-1 (inside the wave: After) |
| `proof-team-3` (7) | M5 | The `setup` passage, written when the team proof has passed (`next/tests/team/PASSED`) | Hunks in `P/skills/setup/` and two tests of `skills-control`; two test files | hub-run, the batch co-skills-control-tests, the round of PT-3 on M6 (landed before the proofs' commit); proof-team-2 (inside the wave: After); the three proofs passed |
| `docs-user-1` (7) | D2 | The first cut of `docs-user` (`wave-7/ORDER.md` 4, 8): `tools/gen_reference.py` with its six pages and the `gen_reference` step of `check.py static`; the seven hand-written pages as far as the base goes; the plugin's `README.md` | `tools/gen_reference.py`, `next/docs/` but the migration page | None: cut at once, from the stack's top; it lands after the batches co-load-tests and co-check-bound |
| `docs-user-2` (7) | D2 | What names a unit of waves 3 to 6: the scripts, the rules, the refused runs, the schedule recipe | Two test files; hunks in three pages | wave 6 (its builders done); docs-user-1 (inside the wave: After) |
| `docs-user-3` (7) | D2 | The team page, after M5 passes | `next/docs/team.md`; hunks | docs-user-2 and proof-team-3 (inside the wave: After); the three proofs passed |
| `cutover` (end) | CO2 | Steps X0 to X8 | - | the three proofs |

## 5. Wave 1, beside the slice

`wave-1/ORDER.md` holds it: the fence (what the slice's remaining work owns and no wave 1 unit
writes), each unit's paths, the findings it takes, seam 1 and the planning groups. From wave 2 on
the fence is step 6 and the first run: the hand-written prelude, `TW/`, `WF/`, `E/`,
`U/story_ready.py`, the `spikes` rows of `V/config.py`, and the story-path rule. Most exposed to
the slice's last changes are the five rule units, whose rules meet the story run when the stack
lands, `records-locks` and `cycles` (the stores), `catalogue` and `init-detect` (the run's loader
calls the real `init`): so the story run is made from the stack's top before the stack lands
(`ORCHESTRATION.md` 5.3).

## 6. Needs inside a wave

Units built at the same time cannot see each other's code. Each need of that kind is met in one of
three ways; one a builder finds unplanned is `ORCHESTRATION.md` 6.1. **Promise:** both build at
once; the consumer codes against the cited promise, whose exact signature the wave's `ORDER.md`
fixes after the seam review, and writes the cross test `X/test_<provider>__<consumer>.py`, which
first runs when the consumer is stacked above the provider. **Row:** the provider builds a table
and the consumer adds its row. **After:** the consumer waits, where it calls code the provider
must first write and is on no chain of section 8.

| Wave | Consumer | Needs, of whom | How |
|---|---|---|---|
| 1 | `walls-write`, `gate-guard`, `auto-allow` | What each needs of the hook core, of `session-rules`; `auto-allow` also the reader of a `vsdd` call, of `gate-guard` | Promise: `wave-1/ORDER.md` 6.1, with the wave's other promises |
| 1 | `walls-read` | `gate_guard.tool_call` and `carries`; `paths.classes_of` as changed and `paths.stray_state_path`; `Ctx.row`, `Ctx.main_session_wall`, the order at a stop: of `gate-guard`, `walls-write` and `session-rules` | After: a fail-closed gate cannot stand in a missing import |
| 2 | `team-core`, `flags-core` | The `[team]` and `[flags]` sections of the configuration schema, of `config-set` | `team-core`: Promise, `rewrite/spec/config/team.md`; the test holds loader and schema against each other. `flags-core`: After `config-set` (the planning close of wave 2) |
| 2 | `team-core` | `[team]` among the fingerprinted sections, of `hook-core` | Row: `hook-core` fingerprints the spec's whole list from the start |
| 2 | `doctor`, `status` | The team lines of M6's preflight | Row: each builds a table; `team-sync` (3) adds the team rows |
| 2 | `flags-core` | The `flag` kind under the artifact rule, and the lock line of `catalogue.stamp`, of `artifacts-rule` | After: both units change `catalogue.stamp` |
| 2 | `gate-wave` | The schedule of `gate-plan`; the baseline record and its comparison, of `baseline` | Promise: `wave-2/ORDER.md` 6.1 |
| 2 | `wave-checks` | The check table and `treejob` of `gate-wave` | After: its three rows are `treejob.Check` objects |
| 2 | `survey-plan`, `gate-plan` | Each other's data shape | Promise, one cross test |
| 2 | `rules-order` | The typed-command event, of `hook-core`; the driver flag of `status` and the walled findings of `verdicts-rest` | After `hook-core`: the rule calls code it writes. Promise for the other two |
| 2 | `importer` | `baseline.create`, of `baseline`; the pinned story-key count, of `flags-core` | After |
| 2 | `status` | The checkpoint table, of `survey-plan`; `mount.remote_holders`, of `team-core` | After |
| 2 | `doctor` | The host module and the `gh` double, of `delivery-pr`; `remotes.branch_remote`, of `team-core` | After; `jobs-rest` and `origin-manifest` come After `doctor` for one row each of its table |
| 2 | `agents-product`, `agents-architect`, `agents-reviewers` | The gate commands of `gate-plan`; the planner text and shared methods of `agents-product`; the method lists of `agents-builders` and `agents-support` | After (`wave-2/ORDER.md` 6.3) |
| 2 | Every other need of the wave | | `wave-2/ORDER.md` 6: promises P1 to P30 and P-READY with their cross tests, rows R1 to R8 |
| 3 | `survey-build` | The `merge` decision and `awaiting_merge` in a story's position; descoping: of `delivery-governed` | Promise: `wave-3/ORDER.md` 6.1, row 4 |
| 3 | `team-sync` | The fetch before the four surveys `survey-build` adds | Row: the fetch is one row of the survey frame `survey-plan` built (`wave-3/ORDER.md` 6.1, row 1) |
| 3 | `survey-build`, `story-rest` and the four `wf-*` units; `survey-upkeep`; `flags-story`, `flags-plan`; `gate-sweep`; `team-harness`; `wf-spike-discover` | What each needs of `prelude`; of `survey-build`; of `survey-build`, `team-sync`, `rules-bash`, `gate-release` and `flags-story`; of `gate-release`; of `team-sync`; of `spike-walled` | After: `wave-3/ORDER.md` 6.3 |
| 3 | Every other need of the wave | | `wave-3/ORDER.md` 6: promises 1 to 17 with their cross tests, and the rows |
| 4 | `e2e-story`, `e2e-smoke` | Both write under `E/`; `e2e-smoke` calls driver code `e2e-story` must first write | Disjoint paths in `wave-4/paths.txt`, and After: `e2e-smoke` is cut when `e2e-story` is on the stack. It is on chain 5: the exception is stated in section 8 |
| 4 | `origin-report` | The event `origin.refused` and the message function, of `origin-refusals` | After: it is cut when `origin-refusals` is on the stack |
| 4 | `origin-refusals` | Smoke probes 7 and 10 and the layer-4 command line in the form the refusals need (`D36-18`), of `e2e-smoke` | Promise: `wave-4/ORDER.md` 6.1, row 8 |
| 4 | `hub-state` | `S/preconditions.py` and `FR/steps.py` as `origin-refusals` changes them; `S/admission.py::admit` and `FR/units.py` as `team-claims` does | After: story-path statements in one file. It is on chain 3: the exception is stated in section 8. It waits for neither `release` nor `flags-jobs` |
| 4 | `release`; `wf-wave`, `wf-verify`; `wf-feature` | The home of the integration worktree under the delivery lock, of `gate-sweep` (3); the round `fix-measured-verdicts`; the standard close, of `survey-build` (3) | After: `wave-4/ORDER.md` 6.3 |
| 4 | Every other need of the wave | | `wave-4/ORDER.md` 6: promises 1 to 11 with their cross tests, the rows, and what units of wave 3 still owe (6.4) |
| 5 | `hub-gates` | The hub's state, of `hub-state`; the files `team-claims`, `release` and `flags-jobs` change first (4) | After, across waves: no wait inside wave 5 |
| 5 | `hub-run` | The per-member gates, `treejob.Scope.repo`, `GH.sites` and `GH.joined`, of `hub-gates` | After: the exception of chain 3 (section 8) |
| 5 | `hub-deliver` | The hub head and `GI.owed`, of `hub-run`; `S/decisions.py` as `team-records` leaves it; the flag lines and the hunks in `D/` and `G/release_files.py`, of `flags-lifecycle` | After: `wave-5/ORDER.md` 6.3; cut when those three builders are done (its section 8) |
| 5 | `team-handoff`, `team-mint`, `flags-approve` | The row module and the decision store's doors, of `team-records`; `MT.mint`, of `team-handoff`; F-APPROVE's functions and the cleanup story's writer, of `flags-lifecycle` | After: `wave-5/ORDER.md` 6.3. `team-handoff` codes against `hub-run`'s plan for `G/fixstories.py` (its 9.2) |
| 5 | `wf-release`; `release-tools` | A release at a hub, of `hub-deliver`; `C tested` and the line `TESTED_THROUGH`, of `origin-proof` | Promise: `wave-5/ORDER.md` 6.1, rows 1 and 2 |
| 5 | Every other need of the wave | | `wave-5/ORDER.md` 6: promises 1 to 6, the rows, the After table, and what units of waves 3 and 4 still owe (6.4); its section 8 gives the cut of every unit |
| 6 | `hand-commits-1`, `flags-duties-a` | Each adds a section to the adversary's method files | Each under its own heading: `wave-6/ORDER.md` 6.1, row 5 |
| 6 | Every other need of the wave | | `wave-6/ORDER.md` 6: promises 1 to 7 with their tests, the rows, the After cuts, and what units of waves 3 to 5 still owe (6.4); its section THE ORDER OF THE CUTS gives the cut of every unit |
| 7 | `docs-user-3` | The one line a person types to turn team use on, as the passage of `setup` shows it, of `proof-team-3` | Promise: `wave-7/ORDER.md` 6.1, row 1; it is cut After `proof-team-3`, so its cross test never skips on its base |
| 7 | `proof-brown` | The three checks both proofs hold over a driver's verdict (`driver_ok`, `hooks_healthy`, `caps`), of `proof-green` | Promise: `wave-7/ORDER.md` 6.1, row 3 |
| 7 | `proof-team-2`, `proof-team-3`; `docs-user-2`, `docs-user-3` | The files the earlier cut of the same unit created | After: `wave-7/ORDER.md` 6.3; its section 8 gives the cut of every unit and its section 9 the proofs' runs |

A wave's planning close adds each further need its plans turn up to that wave's `ORDER.md` in one
of the three forms, and moves a unit to After only by changing this file.

## 7. The proofs and the end

- **Before any proof:** wave 6 green, `close-out` included, so `lint-close` shows nothing of the
  design missing from disk; the story run passed at the roster tier and in pull-request mode; the
  smoke tier passed.
- **The three run at the same time,** each in its own run directory outside the repository, from a
  shell outside the Bash sandbox: `proof-green` (E3), `proof-brown` (E4) and `proof-team` (M5), as
  `proof-greenfield.md`, `proof-brownfield.md` and `proof-team.md` in `rewrite/spec/packaging/` give
  them. None needs another's result (E4's brief names E3: `PACKAGES.md`). Each uses the `gh` double.
- **A proof that fails** opens a fix round on the package that owns the defect. After the fix come
  the story run and the part of each other proof that touches the changed files.
- **Documents.** The contributor documents are written in wave 6, the user documents in wave 7
  beside the proofs, in files no proof touches; the team page, and any passage a proof changes,
  after that proof passes. The release tooling (wave 5) is tried against a scratch tag.
- **Cutover** (`rewrite/spec/packaging/cutover-steps.md`) starts when E3, E4 and M5 have all passed
  on one commit and the documents have landed. It is a sequence, not a wave. The user first sees the
  list of limits 1.0 ships with (what `close-out` left written in a spec file); each push, tag and
  merge waits for the user's word.

## 8. The critical chains

Four chains hold one unit in every wave from 2 to 6 and cannot lose a wave; a fifth has one wave to
spare; a sixth was added with decision D36. A free place in the window goes to them first:

1. **Team:** `init-detect`, `team-core`, `team-sync`, `team-claims`, `team-records` then
   `team-handoff` (wave 5; `team-mint` beside the chain), `team-delivery-a` then `team-delivery` (wave 6; `hand-commits` after it), `proof-team-1` then
   `proof-team-2` (wave 7; `proof-team-1` is cut as soon as the fixes of `team-harness` are done;
   `proof-team-3` follows the proofs' pass), `cutover`.
2. **Gates:** `gate-wave`, `gate-release` with `delivery-governed`, `release`, `wf-release`,
   `proof-drivers`, the proofs.
3. **Hub:** `survey-plan`, `survey-build`, `hub-state`, `hub-gates` then `hub-run` then `hub-deliver`, `proof-drivers`,
   `proof-brown`. Two exceptions to the After rule of section 6, ruled at the planning close of wave 4:
   in wave 4 `hub-state` waits for `origin-refusals` and `team-claims`, which change story-path
   statements in its files first; in wave 5 `hub-run` waits for `hub-gates`, the gates' half of the hub,
   cut from `hub-state` (`wave-4/ORDER.md` 9.1). Since the planning close of wave 5 the waits inside that
   wave on chains 1, 3 and 4 are cuts at the mark `built` (`wave-5/ORDER.md` 8): `hub-deliver` after
   `hub-run`, `team-handoff` after `team-records`, `flags-approve` after `flags-lifecycle`.
4. **Flags:** `flags-core`, `flags-story`, `flags-jobs`, `flags-lifecycle` then `flags-approve`, `flags-duties-a` then `flags-duties`, then
   the proofs, which run on the tool as it will ship.
5. **Rules,** made of the slowest kind of unit (the slice's rules unit took a build and five
   rounds): `session-rules` and `walls-write`, `rules-order`, `rules-bash`, `e2e-smoke`,
   `proof-drivers`. It was seven waves long; `rules-order` now starts beside `hook-core`, once the
   first real run has passed, which leaves it a wave to spare, and the stop rule of
   `REVIEW-CHECKLIST.md` holds each of its units to two rounds unless a blocker stays. An exception to
   the After rule of section 6, ruled at the planning close of wave 4: `e2e-smoke` waits inside wave 4
   for `e2e-story`, which builds what it needs of the driver (`wave-4/RESOLUTIONS-e2e.md` 3.1).

6. **Script origin** (decision D36), a unit in every wave from 2 to 5 and no wave to spare:
   `origin-manifest`, `origin-verdict`, `origin-refusals` then `origin-report`, `origin-proof`; then
   `flags-duties`, `proof-drivers` and the proofs, so that every later headless run ends with the
   driver's check (`rewrite/spec/packaging/build-plan.md`, item 5).

**Estimate.** Seven waves and the cutover, but the window sets the date, not the count of waves. A
slice unit took about four hours for its first run and three more for each further fix round; with
its landing, about six hours a unit. 106 units through a window of 8 are about thirteen windows: 75
to 80 hours of building if no place stands empty. The longest chain is six units and a proof: 45 to
50 hours. So at 8 in flight the machine is the limit, and from about 12 the chains are; probe P3
says how many this machine holds. The proofs' own runs and fix rounds come on top.

## 9. For the orchestrating session

In this order. Nothing waits for the user: each default of 9.6 stands until the user says otherwise.

### 9.1 Housekeeping

1. Save this run's result as `rewrite/findings/results/widen-plan.json`.
2. Install the helper: copy `proto/{unit.sh,resolve_generated.py,unit_scope.py}` to
   `rewrite/tools/` (what was tried with it: `HELPER.md`).
3. `rewrite/STATE.md`: the section "Widening" (`ORCHESTRATION.md` 8); in "Commits", that a
   step-boundary commit is made from the main checkout's own tree and never from a snapshot (5.1);
   the readings of P2; that a unit's `still_open` is read from its saved result; the close-out
   list; the questions of 9.6.
4. The ledger: owners for `VSA-01` (G4a), `VSA-14` (C1), `VSA-18` (G4a, W2) and `L2-catchup-fix-3`
   (T3); `PR6-1` to `PR6-3` to the packages of D36 when they exist; `findings.py` reads `packages`
   from an entry of `extra-*.json`; `rewrite/findings/triage/widen-wave1.json` from the table in
   `wave-1/ORDER.md`.
5. The registry: the two departures in `PACKAGES.md`, then `gen_packages.py`.

### 9.2 Probes before a unit is cut

P1 to P4 of `ORCHESTRATION.md` 9, in order, each with its pass condition and its fallback. P1: a
Sonnet step works under the units root. P2: this session's own git, its signing, and whether its
shell is outside the sandbox (then it makes the story runs itself). P3: how many full suites and
workflows the machine holds at once. P4: the installed helper on a scratch clone.

### 9.3 Scripts to write

In `rewrite/workflows/`, each as `SCRIPTS.md` gives it: `widen-build-unit.js`, `widen-fix-open.js`,
`widen-plan-wave.js`, `widen-plan-close.js`, `widen-probes-7.js` and `widen-install-check.js`. Every
step names its model and effort: Fable plans, Sonnet builds and fixes, Opus reviews and confirms,
all at extra-high effort.

### 9.4 The plans of wave 1

Three planning workflows at once, one for each group of `wave-1/ORDER.md` (state, six units; rules,
five; tools, four): `widen-plan-wave.js {wave: 1, group, units}`, on the model of
`slice-step-4-plan.js`. One Fable planner a unit writes `wave-1/<key>.md` to `UNIT-TEMPLATE.md`;
one Opus reviewer checks the group's plans against each other and the code; one Fable integrator
corrects them and returns what the group shares with the others. Then `widen-plan-close.js
{wave: 1}`: one Opus review across the groups, and one Fable integrator that corrects the plans,
`wave-1/ORDER.md` and `wave-1/paths.txt` and writes `wave-1/RESOLUTIONS.md` (`SCRIPTS.md` 3).
Seam 1 is built meanwhile; its task is in `wave-1/ORDER.md`.

### 9.5 Launching wave 1

1. Commit by path `rewrite/plans/widen`, the helper and the scripts (`ORCHESTRATION.md` 2). Cut and
   run seam 1 and check it: it is the stack's first level.
2. Each unit as `ORCHESTRATION.md` 7 says (a rule unit is cut from `widen/seam-1`, but
   `walls-read`, which is cut from the stack's top once `session-rules`, `walls-write` and
   `gate-guard` are on it). First the four rule units and `init-detect`, then `catalogue`,
   `records-locks` and `cycles`, then the rest; six in flight while two slice units build. `probes-7` and `install-check` run beside them.
3. A unit that closes goes on the stack. The plans of wave 2 are started once wave 1 is launched; a
   unit of wave 2 is cut from the stack's top when its After units are there.
4. When the slice is complete: replay the stack on that commit, make the story run from its top,
   remove `HOLD`, land, record, and close wave 1 (`ORCHESTRATION.md` 5.3 to 5.5).

### 9.6 Asked of the user

| Question | Default that stands |
|---|---|
| For a rule that reads shell text with no measured backstop (`read-walls` and `write-scopes` in Bash, `secrets`, `bash-destructive`, `bash-git`): an early block that passes what it cannot read, its limit written in the rule's spec file, as `ORCH-8` made `tests-first`? | Yes; `merge-guard` stays as built. A stricter answer tightens grammars, not the design |
| A unit's landing counts as a step boundary (one commit a unit, one record commit a landing, local only); agents make unsigned checkpoint commits under `refs/widen/`, on no branch | So it is done; nothing is pushed unasked |
| Nothing of the widening lands before the first real run has passed | The hold |
| R0: may a builder open the pull request in `bohica-labs/claude-mp`, and where is its clone? | A scratch clone; the pull request waits |
| May excerpts of real projects (the importer's and E4's fixtures) go on this public branch, and where are the projects? | Synthetic fixtures; nothing real is committed |
| Must a proof run against a real GitHub repository? | No: the `gh` double |
| The limits 1.0 ships with, left by `close-out` in spec files | Shown before cutover |
| Lock liveness by process (blueprint 11.2; items 27, 29) | The heartbeat stays |
| A story run at each wave's close, up to 12 dollars at the cheap tier (D37) | Run; reported after |