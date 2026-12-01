# Wave 4: units, the fence, the needs and the findings

The fourth wave of `../ORDER.md` (section 4, the table "Waves 4 to 7 and the end"), in the detail
its builders and its landings need. Started by the orchestrating session on 2026-11-29 for the
planners (sections 1 to 3 are its text, kept and corrected); rewritten at the planning close of
wave 4, on 2026-11-30, from the twelve plans, the four group reviews, the four group records and
`REVIEW-cross-groups.md`, with the 23 notes of `../launch/plan-wave4-close.json` taken as decided.
One line per finding is in `RESOLUTIONS.md`, with the lists the orchestrating session acts on: its
own items, the spec round, the probes owed and the twelve questions for the user. Paths are
abbreviated as in `../ORDER.md`; also `SP` = `rewrite/spec`, `FR` = `S/surveys`, `GW`, `GR`, `GS` =
`G/gate_{wave,release,sweep}.py`, `BL` = `G/baseline.py`, `SR` = `S/status_report.py`, `WT` =
`S/worktrees.py`, `X` = `T/cross`; `paths.txt` has them in full and is the one home of who owns
what.

The group records are `RESOLUTIONS-{state,gates,workflows,e2e}.md`. The plans cite them as `RS`
(or `R4`), `RG4`, `RX` and `RE`; this file uses those four names. The full text and the worked
examples of a promise stay in the group record a row of section 6 names, and a builder reads that
passage with its plan. **Where a group record and this file differ, this file holds;** each record
opens with a paragraph that says what the close changed in it. Where a plan cites "`ORDER.md` 1",
"1.1", "1.2", "3", "6.1", "6.3", "6.4", "8" or "9.x", it means this file; the master is
`../ORDER.md`.

**The base.** The plans of the groups State, Gates and End to end were written against trunk
`5f43473b` and the stack's top `5e0cf9a3` (`plan-base`), those of the group Workflows against
trunk `1793a9c7` and the stack's top `bed6f074` (`plan-base-2`). Since then the fourth round of
`prelude` is on the stack and `gate-release` (`1cd90256`) is its top; `gate-sweep` and
`story-rest` are being built and `survey-build` is in review. `rewrite/STATE.md` names the stack
in order. A plan of this wave stays written against the promise of a unit that is not on the
stack; the orchestrating session corrects it for what that unit built when it cuts the wave 4
unit. No plan waits for code.

**What the close changed.**
- `hub-state` is cut in two (9.1). It keeps everything but the gates; a thirteenth unit,
  `hub-gates`, holds the gates at a hub and is the first unit of wave 5: it stands on the Hub
  chain and waits for four units of this wave, which the After rule of `../ORDER.md` 6 does not
  allow inside a wave. Its plan is `hub-gates.md`, in this directory; its lines stand in this
  wave's `paths.txt` until wave 5's takes them.
- `e2e-smoke` is cut After `e2e-story`; `release` After `gate-sweep`; `wf-wave` and `wf-verify`
  After the round `fix-measured-verdicts`; `wf-feature` After `survey-build`. `hub-state` waits
  for `origin-refusals` and `team-claims`, and for neither `release` nor `flags-jobs` (6.3).
- No seam is needed (section 7).
- The fence of the test project builders is opened to `origin-refusals` in three grants (1.2).

## 1. What the planners plan against

- **The code** is the trunk commit and the top of the stack that the launch names. The trunk holds the thin
  slice, complete, and fifty-five levels of the widening: wave 1, about half of wave 2 with its fix rounds
  (`LANDED` of `rewrite/tools/make_unit_args_w2.py` is the one list) and `skills-tools` of wave 3. Above it
  stands one stack of closed units (`rewrite/STATE.md`). Where the stack's code and a plan differ, the
  code holds.
- **Promises.** What is on neither is read from its plan, never from a worktree's unfinished code. A unit's
  promise is sections 1 (what it leaves to whom) and 3 of its plan (`../wave-3/<key>.md`,
  `../wave-2/importer.md`) and `../wave-3/ORDER.md` 6, 8 and 9 (9.5, 9.6: handed to this wave; 9.7: D41).
  What a closed unit handed on later is in `../wave-3/LAUNCH-NOTES.md` and
  `rewrite/findings/pending/outcomes--orchestrator-widen-<key>.json`; for `prelude`, which has no such
  record, in `rewrite/findings/outcomes/widen-prelude*.json` at the stack's top and
  `rewrite/findings/results/widen-prelude.json` (`build.deferred`). A plan says which promise it planned
  against and is corrected for what was built before its unit is cut. What units of wave 3 still owe this
  wave is 6.4.
- **The findings** a unit takes are its entries of `rewrite/findings/triage/widen-wave4.json`, one unit an
  id; `wf-maintain` and `flags-jobs` have none. A second unit that builds a part records it in its own
  outcome file: `CL-R4` (the version rule is `release`'s), `CL-R1` (the sentence of `SP/records/cycle.md`
  is `hub-state`'s), `D36-18` (`origin-refusals` holds it by its master row and builds none of it: every
  line is in `E/`, and `e2e-smoke` writes them, `../ORDER.md` 6). Of `CL-R1` and `P3REQ-03`, `wf-feature`
  writes `SP/workflows/feature.md` alone: the sentence of `SP/config/delivery.md` stands. A finding of
  which a unit of wave 3 still builds a part joins the file when that unit has closed; until then this
  wave's part is planned from 9.6 of `../wave-3/ORDER.md` and section 6 of the holder's plan: `D33-4`,
  `D33-6`, `D33-19`, `P3OPS-13`, `D36-17` (`team-sync`); `D33-26` (`survey-upkeep`; `team-claims` builds
  its part); `D36-3`, `D36-7`, `D36-21` (`origin-verdict`); `P3OPS-07`, `P3REQ-07` (`survey-build`);
  `AU-S2-01`, `S5P-N7` (`story-rest`); `PR3-1` (`skills-control`); `D31-9` (`flags-story`); `D33-18`
  (`rules-bash`; here the calls of the host module by `release` and `team-claims`). No unit plans a probe
  of the real platform that no record gives it: `PR3-4` part 2, `S5P-N12` and `P3COV-08` part 3 are the
  probe rounds'. Section 5 has what the close changed.
- **The fence.** The harness of the real story run opens in this wave: `E/`, `U/test_e2e_*.py`,
  `U/e2e_scripted.py`, `U/fixtures/e2e/`. `e2e-story` takes every path under `E/` but `E/smoke/`, with the
  driver's tests and stand-in in `U/` (`ORCH-17`, `fix-story-methods-r2-C1-2` and `widen-auto-allow-r4-C2-1`
  lie there), and builds what `e2e-smoke` needs of the driver; `e2e-smoke` takes `E/smoke/` and writes its
  tests in new files, After `e2e-story`. `fix-driver-attribution` (ORCH-32: the driver passes the two
  attribution keys empty in `--settings`) is closed and not on the trunk: both plans read
  `E/probe.py::_command` and its test on the branch `widen/fix-driver-attribution`, unless the launch says
  it has landed. Each `wf-*` unit owns its workflow files; `hub-state` owns `S/survey.py`. Closed but for a
  named hunk: `C/dispatch.py`, the step store and `R/step_results.py` (`origin-refusals`); `R/gate_guard.py`
  (`team-claims`); `TW/universal.test.mjs` (`origin-report`); `GR` (`wf-verify`'s H1; the row lines of
  `flags-jobs`); for `hub-state` the hook core (`[[repo]]` in the fingerprint), `R/merge_guard.py` (a hub's
  guarded names), `S/worktrees.py` and `S/mount.py::state_remotes` (`fix-team-core-C1-3`). Units of wave 3
  write those first: `rules-bash` `R/merge_guard.py` (`../wave-3/ORDER.md` 1.1); `survey-build`,
  `survey-upkeep` and `team-sync` `S/worktrees.py`; `team-sync` `S/mount.py`; `hub-state` is cut After
  them. Closed to all: the hand-written prelude, at its cap of 400 lines (what a script lacks in it is a
  finding with the text), `TW/harness.mjs`, `tools/{build,check}.py`, `WF/story.js`, `TW/story*`, `D/`.
  **The test project builders are closed to all but `origin-refusals`,** which holds three grants (1.2).
  The rest of `../SHARED-FILES.md` holds. A unit that needs a closed file changed says what its owner must
  change and plans the loud refusal, with its test, it gives meanwhile.
- **The story-path rule** holds as `../wave-3/ORDER.md` 1 states it, with its three rules: the changed
  statements listed with the tests that hold them (1.1); no statement changed by two units, the second in a
  file cut After the first; the real story run from its worktree before it lands, for a unit that changes
  story-path code, a rule, a workflow script or an agent file.
- **Decisions and platform facts since wave 3 was planned.** D41 (`SP/decisions-later-2.md`;
  `../wave-3/ORDER.md` 9.7) is the last decision; its answers 2, 3, 6, 7 and 16 bear on `release`,
  `wf-maintain` and `hub-state`. Platform items 100 to 108 (`SP/topics/platform-proven-8.md`) and 109
  (`platform-proven-9.md`): 101, a script's `budget.total` is null; 102, one `parallel()` runs at most
  `min(16, CPUs - 2)` thunks and refuses promises; 106, after `/clear` a step's next call carries the new
  session id (OV-6, `origin-refusals`); 107, in 3 of 4 sessions the model ran a script of its own in place
  of the named workflow. Legs P10-3, P10-11 and P10-12 are not run. A plan that would rest on platform
  behaviour nobody has shown says so under open questions as a probe. Open with the user and assumed by
  no plan: the cap on the shipped plugin's size (`ORCH-20`: 3,145,728 bytes; the stack of closed units is
  over 4.0 MB), so a plan states the bytes its unit ships, builds on neither answer and shortens no file to
  fit; the backstop of D36, clause 2 (`D36R-F-1`). From the real story runs (ORCH-31, ORCH-33;
  `../wave-3/LAUNCH-NOTES.md`, the line of `story-rest`): a stub returns its step object as given, `loop`
  and `pass` included.
- **What changed on the stack after the groups planned,** which a unit meets as code when it is cut.
  (a) Universal test 10 holds its claim assertion for a shipped script whose run under the universal stubs
  reaches a review, and exempts a script that reaches none only when that script's own test file
  `TW/<script>.test.mjs` names a top-level test whose name begins `walls` (the name is read single-,
  double- or backtick-quoted): each of the four scripts of this wave names one (`wf-wave` `walls: ...`,
  `wf-verify` v16, `wf-maintain` `walls: ...`, `wf-feature` `walls::prompts`). (b) The read walls exempt a
  device name (`/dev/null` and seven others) as one exactly spelled word where the word is read, in
  `H/reads.py`. (c) A walled spike's kept worktree is read as the class `holdout` by `H/paths.py` and
  judged by the read walls; `R/spike_bounds.py` keeps one check, a write. (d) `H/gitfs.py` reads `HEAD`
  through one reader ported from git. (e) `gate-sweep` adds to `G/gatelib.py` the shared home of "the
  integration worktree under the delivery lock" and of the mutation check's placeholder: 9.4. (f) The
  close-mode line of `runSpike`'s named form reads 'a "refused" finding whose answer is' and its message
  'no named spike <name> was open; this call's empty one is closed': a plan that quotes either takes it
  from `SP/topics/prelude-run-spike.md`; no plan of this wave quotes one.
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

### 1.1 The story-path statements of the wave

Rule 2: no statement is changed by two units; where two units change one file, the second is cut
After the first and takes its version at its sync. "Held by" names tests that pass at the base and
are not edited.

| File: statement | First | Second | Held by |
|---|---|---|---|
| `S/preconditions.py` | `origin-refusals`: `check` gains the keyword `origin=LEFT_OUT` (a new constant) and the branch after `hooks_alive` | `hub-state`: `_commands`' `load` becomes `SH.subject_config(root, subject)`; `ROWS` gains `layout_hub` | `U/test_preconditions.py` |
| `FR/steps.py` | `origin-refusals`: the `check(...)` call of `survey_preconditions` gains `origin=(ctx.marker or {}).get("origin")` | `hub-state`: `survey_usage` (the hub `Refuse` goes), `survey_begin` (`scope=`, `repository=`); `FR.Ctx` gains `site`, `scopes`, `site_fault` | `U/test_survey_plan_frame.py`, `U/test_story_ready.py` |
| `R/step_results.py::_store`, `::check`; `S/steps.py::store_step`; `C/dispatch.py::main` | `origin-refusals`: `_store`'s call gains `origin=getattr(ctx, "origin", None)`; `check` calls `_origin_refusal`; `store_step` gains `origin=None` and the refusal as its first statement; `main` calls `origin_refusal.run_gate` after `_needs_check` | - | The functions of `TH/test_step_results.py` (only `call` gains the row); `U/test_{dispatch,state_steps}.py` |
| `S/admission.py::admit` | `team-claims`: after the `not_holder` check, `claims.admit_claim(root, cycle, story, run)` | `hub-state`: below that line, `site = SH.unit_site(root, "story", story)`; `_config(root)` becomes `site.config`; `branch_exists` and `target_of` take `site.git`; `create_story(..., repo=site.name)`; also `require_story`, `_wave_closed` | `U/test_admission.py`, `U/test_story_ready.py` |
| `FR/units.py` | `team-claims`: `admit_units`, the claim's state before the adoption call; `survey-upkeep`'s literal `"none"` becomes `state` | `hub-state`: `cycle_units`, the stories of the run's repository | `survey-build`'s `un::readmit` |
| `S/store.py::write_via_tmp`; `S/runs.py::run_require`; `S/commits.py::record_kinds`; `S/cycles.py::cycle_open` | `team-claims`: `_claim_guard(path)` after `path = Path(path)`; `_bind_claims(project, record)` before `return record`; the row `work-claim`; the decorator `@_claimed_opening` | - | `U/test_state_{store,runs,commits}.py`, `U/test_cycles_open.py` |
| `WT`: `create_story`, `remove_story`, `set_integration`, `detached`, `integration_path`, `unit_tree`, `create_spike` | `hub-state`: each gains `repo=""` and `_git_root`; `CODES` gains `hub` (after `survey-build`, `survey-upkeep` and `team-sync`, which write the file first) | - | `U/test_worktrees.py`, `TH/test_step_results.py` |
| `S/route.py::next_step`; `V/project.py::path_class`; `H/fingerprint.py`; `R/merge_guard.py::_branch_names`, `_unreadable_place` | `hub-state`: the keyword `_hub` and the `SH.route` branch; the hub branch; `"repo"` moves to `SECTIONS`; the names of every entry, the `hub_not_built` branch goes (after `rules-bash`) | - | `U/test_route.py` but its hub case; `U/test_project_paths.py`; `TH/test_hook_core_fingerprint.py` but `test_tf_examples`; `TH/test_merge_guard.py::test_case_table` |
| `BL` | `release`: `NAMES` gains `"release"`; `SOURCES` gains its third row; in `create`, `if name != "release": _refuse_approved(root)`; in `load`, before `return record`, `if name == "release" and _other_line(root, cycle, named, record): raise BaselineError("no_record", ...)` | `hub-gates` (5): the six `closure_*` calls, `_baseline_safe_segment`, `load`'s signature, `_detached`; it leaves `release`'s four statements | `U/test_baseline_record.py::{test_bad_name,test_approved_never_replaced}`, `U/test_baseline_green.py::test_tag_is_strict`, `U/test_story_ready.py` |
| `G/env.py::_launch_locked` | FIRST the round `fix-env-head`, its second round (on the stack, 2026-12-01; `fix-env-head-C1-6`): the scan for a port and the record that claims it are one critical section: `_choose_port` answers `(port, ports_fd, refusal)` with `ports.lock` still held, and `_launch_locked` closes the descriptor after the claim's write and on the record-size refusal; `record = _product_record(...)` stands word for word. THEN `flags-jobs`: one statement added directly after `record = _product_record(...)`: `record.update(_flag_record(root, config, subject, worktree))`; it now runs while `ports.lock` is held, so it reads and never waits, and a raise there is covered by the one release of the section that the close-out builds (`fix-env-head-r2-C1-1`) | `hub-gates` (5): the tree and the configuration are the site's | `U/test_env.py`, `U/test_cmd_env.py`, `U/test_jobs_rest_{loop,schema}.py` |
| `G/gatelib.py`; `G/feature_route.py::_measure` | `gate-sweep` (3): the home of 9.4, additions only. `team-claims`: before the comment "5.2's order", the `spec` claim on a standard route | `hub-gates` (5): `resolve_story`, `work_context_at`, `_base_cases`, `_baseline_prepare`; the keyword `repo` of the home; the two hub refusals of `_measure` go | `U/test_gate_{red,green}.py`, `U/test_baseline_green.py`; `U/test_gate_plan_route.py` but its hub case |
| `E/probe.py`, `E/run.py`, `E/fixtures/load.py`, `E/probes/story.py` | `e2e-story`: eleven statements (C1 to C5, R1, R2, L1, L2, S1, S2 of its section 2) | - (`e2e-smoke` changes none) | `U/test_e2e_probe.py`, `U/test_e2e_fixture.py`, by the functions that table names |
| `G/env.py::start`; `G/cmd_env.py::_configure_start`, `_run_start`; the syntax line of `SP/commands/env-start.md` | `fix-env-head` (a round on the stack, 2026-11-30; `env-head-amendment.md`): statements 1 to 6 of its section 2; `--head` | `hub-gates` (5), cut After: `--repo`; the site's git and integration branch in `_head_refused` and in row 2's read; `repo` at `_launch_at`'s call of the home | `U/test_env.py`, `U/test_cmd_env.py`, `U/test_jobs_rest_{loop,schema,cli}.py` |

The row lines of `GW`, `GR` and `GS` and `wf-verify`'s H1 are not story-path code (section 8).

**The real story run before the landing** (rule 3) is owed by: `origin-refusals` (it must log no
`origin.refused`), `team-claims`, `hub-state`, `release`, `flags-jobs`, `e2e-story` (the story run,
then each leg), and the four `wf-*` units (each adds a script). `origin-report` changes no
story-path statement, rule, script or agent file. `e2e-smoke` changes none: the smoke tier is run
once from its worktree.

### 1.2 Rules for every unit cut above `origin-refusals`, and the fence's three grants

Once `origin-refusals` is on a unit's base, every run command (`survey`, each `gate` that takes
`--run`, `checkpoint`, `release`, ...) is refused unless the caller's marker shows a run judged
shipped, and a step result is stored only for such a run. Four rules follow for every unit of this
wave and after (`RS` P5; rule 4 was added at the close, WC4-6):

1. **Markers.** A test takes its caller markers from `CM.write(root, *, session_id, agent_id="",
   agent_type="", cwd=None, origin=<shipped>) -> key` (`CM` = `U/caller_markers.py`), directly or
   through the builders `story_ready.write_caller`, `gate_project._write_caller`,
   `state_fixtures.caller_marker` and `survey_plan_project.caller_key`, which keep their
   signatures. No test writes a marker file by hand, and none edits those builders. A test that
   needs another marker shape is reported, not worked around.
2. **No module-level import of `vsdd.rules`** in a status section, a store hook or a dispatcher
   path: a fresh `vsdd status` imports no module of that package (`rn::light`).
3. **An option added to a run command does nothing when it is parsed:** every option of every run
   command, set against a marker not judged shipped, exits 2 with the state directory unchanged
   (`lk::switches`). In the suite a direct `store_step` call that passes no verdict stores (the
   fixture of Q3); a test that wants the product's refusal puts the default back as `st::door`
   does.
4. **A hook-runner test that sends a step identity** adds `OS.SHIPPED_ROW` to its `entries` and
   `**OS.session(...)` to its payload (`OS` = `TH/origin_steps.py`; forms F3 and F4). A test
   written on a base without `origin-refusals` is brought to those forms, and no other, when its
   unit is replayed above `origin-refusals`. Named in the plans that have such a test: `wf-verify`
   s5; `wf-feature`'s `U/test_wf_feature_close.py` and its fixture `IT`.

**The grants** (WG4-state-11; ruled by the orchestrating session; rows of `paths.txt`, the class of
forms last).

- **Q1, as planned.** The three marker writers of the test project builders
  (`U/story_ready.py::write_caller`, `U/gate_project.py::_write_caller`,
  `U/state_fixtures.py::caller_marker`) become one call of `CM.write` each, with the same session,
  agent id and type and the verdict shipped (form F1); two case projects, `shipped-run` and
  `improvised-run`, are added in `TH/rule_projects.py`.
- **Q2, as a class by form,** for the tests of other units that the unit's first full run shows
  refused with `[origin/` or `not_shipped_run`. Three forms and no other: F1, a marker writer calls
  the helper; F3, a hook test adds the stand-in verdict row; F4, a payload gains the session keys.
  The builder applies only those forms and returns the list of files; the orchestrating session
  reads each member and sanctions it as a hunk at the unit's report; a change of another form is
  refused and named.
- **Q3, on a condition.** The one autouse fixture in `T/conftest.py` that gives a direct
  `store_step` call of the suite a shipped verdict stands only beside `lk::store_calls`, a test of
  the unit that reads the plugin's source (the syntax tree of every `*.py` under `P/py/`) and holds
  that every product call of `store_step` passes `origin=`, so that the suite's default hides no
  product path. `st::door` and `st::fresh` hold the product's default, `None`, against the fixture.

## 2. Planning groups

One planning workflow a group, all at once; the close read across the groups.

| Group | Units | Its record | What its seam review looked at |
|---|---|---|---|
| State | `hub-state`, `team-claims`, `origin-refusals`, `origin-report`; `hub-gates` by the close | `REVIEW-state.md`, `RS` | All four change what a survey does before a run starts and what `status`, `doctor` and the briefing say. `S/survey.py` and the survey, checkpoint and precondition tables as each adds to them (`shipped_script` before the opening sync, the claim after the lock, the `multi` frame); `C/dispatch.py` (a run command refused, `--repo`); names and locks by repository beside claims; the step store and `R/step_results.py`; the rows of `SR.SECTIONS` and `V/doctor/table.py` (`hub-state` adds the row `delivery.hub`, lines `delivery.hub.<name>[.<role>]`, and `doctor`'s line `delivery.branches.hub` reads `skipped` and names it: `RS` P10); the schemas, `status` wanted by two of the units; `sync.ROWS` and the additive list |
| Gates | `release`, `flags-jobs` | `REVIEW-gates.md`, `RG4` | Both add to the gate and baseline tables of `gate-wave`, `gate-release`, `gate-sweep` and `baseline`. `vsdd release` against the `release` frame of `survey-build`, the hotfix cycle of `survey-upkeep`, `governed.measure`, `D/host.py` in `pr` mode (`D33-27`) and `BL.SOURCES`; the `flags` rows of the three gates, F-RUNBOOK in the release baseline check, the whole-tree forms called from the modules of `flags-story` and `flags-plan` |
| Workflows | `wf-wave`, `wf-verify`, `wf-maintain`, `wf-feature` | `REVIEW-workflows.md`, `RX` | Four scripts on one prelude and one harness, each running `story` as a child over a frame of `survey-build` or `survey-plan`. The prelude's helpers as each calls them, none edited (`runStories` and the close reserve, `converge` with `holder`, `holdoutFindings` with `s.config.holdout`, `gated()` with `each`); fix stories through `story new-fix` and what a fix unit returns (`P3OPS-22`); the `merge` decision, one a story in `wave` and one batch in `maintain`; the gate results each reads; the universal profile; each script in the manifest |
| End to end | `e2e-story`, `e2e-smoke` | `REVIEW-e2e.md`, `RE` | Both take over the harness of the real story run. The split of `E/` by path, with `U/test_e2e_fixture.py`, which is in every unit's measured set; the one command line of a real session (`--settings`, `--strict-mcp-config`, no `--no-session-persistence`); the kills and what a driver reads after one; the overlays and which probe needs which; budgets and costs; the jobs of `ci.yml` and `e2e.yml` |

Across the groups: `REVIEW-cross-groups.md`, `RESOLUTIONS.md`.

## 3. Handed to this wave with no ledger entry

From `../wave-3/ORDER.md` (`9.x` is a section of it) and the records that wait for a landing
(`rewrite/findings/pending/`); a plan named alone is `../wave-3/<key>.md`.

| Thing | Unit | Where it is written |
|---|---|---|
| `SP/topics/wave-script.md` filters `!u.deferred`, false for every unit (SB-F3) | `wf-wave` | 9.6; `survey-build.md` 6 |
| `SP/workflows/verify.md`, "`trivial`, baseline only" (GR-1, SB-F8) | The spec round after the landings edits it; `wf-verify` reads "the suite and traceability" (D40, answer 3), writes the list's other entries (`AU-P2-05`, `CL-R4`) and reads `GR.review_rounds` and `GR.standing` | 9.4, 9.6; the pending record and triage of `gate-release` |
| One batched `merge` decision a `maintain` run (G4B-7); the keys of the sweep's result the script reads (GS-3); its call of `story new-fix --maintain`; what `holdout-eval` returns, in `SP/workflows/maintain.md` (WB-agents-reviewers-1) | `wf-maintain`, in rows of its own module `FR/row_maintain.py`, with no hunk in `FR/maintain.py` | 9.5, 9.6, 9.8; `gate-sweep.md` 6; the pending records of `delivery-governed` and `agents-reviewers` |
| `closure(c, "release")` with `version` and `tag`; a release tag as a baseline, one row of `BL.SOURCES`; `governed.measure` (not called: `RG4` Q6) | `release` | 9.6; section 1 of `survey-build.md`, `gate-release.md`, `delivery-governed.md` |
| Every hub and `--repo` refusal built so far: of the surveys, the route, `status`, the toolchain, `cycle close`, `spike open`; how the confirmed list reaches `init --hub` (SC-3) | `hub-state` | 9.6; section 1 of each plan |
| The hub and `--repo` refusals of the gates, `env start`, `feature route` and `gate plan`; F-CHOICE and F-READY (FP-6) | `hub-gates` (5) | The same; `hub-gates.md` |
| Its rows of `sync.ROWS` and its survey row after `begin`; the rules `here` and `elsewhere` of `adoption.RULES`; `claims_built()`, which ends the refusal M-CLAIMS; the claim lines of `status` | `team-claims` | 9.6; section 1 of `team-sync.md`, `survey-upkeep.md` |
| The `flags` check of `gate wave`, `gate release` and `gate sweep`, a row in each gate's table (GS-4) | `flags-jobs` | 9.6; `gate-release.md` 3.3; `gate-sweep.md` 3.4 |
| `/clear` as a command in the message test, `session_cleared` in its map (OV-6) | `origin-refusals` | 9.6; `origin-verdict.md` 6 |
| The live probe of the rules `bash-git` and `bash-destructive` | `e2e-smoke` (its probe 11) | 9.6; `rules-bash.md` 1 |

## 4. The units

Twelve units of wave 4, and `hub-gates`, planned here and built in wave 5. "After" names what must
be on the trunk (during the hold: on the stack) before the unit is cut: first the units and rounds
of earlier waves, then, after the semicolon, the units of this wave.

| Key | Packages | Builds | Owns (in full: `paths.txt`) | After (earlier; inside the wave) |
|---|---|---|---|---|
| `origin-refusals` | P2 | The survey row `shipped_script`; the dispatcher's refusal of a run command; `not_shipped_run` in `step-results` and at the store's door; the one message function; the event `origin.refused`; the marker helper, with the tests moved onto it; OV-6 | `S/origin_refusal.py`, `FR/row_origin.py`, `U/caller_markers.py`, `TH/origin_{steps,standin}.py`; the hunks of 1.1 and 1.2 | `origin-verdict`, `survey-build`, `rules-order`; - |
| `origin-report` | P5 | The one function behind the D36 lines of `status`, `doctor` and the briefing; the status key `origin`; universal tests u14 and u15 | `S/status_origin.py`, `V/doctor/checks_origin_report.py`, `TW/origin_report{_checks,.test}.mjs`; rows; the wave's one editor of `status.schema.json` | `status`, `survey-story`, `doctor`, `origin-manifest`, `prelude`, `origin-verdict`; `origin-refusals` |
| `team-claims` | M2 | The work-claim record and its flush row; claims in every survey, in `admit` and `feature route`; the batch a run starts; `elsewhere`; T-RELEASE, T-HOLD, T-SWITCH; `vsdd claim take`; the claim lines of `status` | `S/{claims,claims_sync,cmd_claim,status_claims}.py`, `FR/row_team_claims.py`, the schema `work-claim`; the hunks of 1.1; the wave's one editor of the `survey` and `checkpoint-result` schemas | `team-sync`, `survey-build`, `survey-upkeep`, `gate-plan`, `delivery-governed`, `prelude`; - |
| `hub-state` | S1, S2a, S3 | The layout `hub`: `init --hub`, the member list, a member's view, the site of a unit; a worktree, a lock scope and a closure name per member; `--repo` in every survey; the `multi` survey and checkpoint; the route, `status` and `doctor` at a hub | `V/hub.py`, `S/{hub,status_hub}.py`, `FR/{multi,row_hub}.py`, `V/doctor/checks_hub.py`, `S/survey.py`; the hunks of 1.1 | `survey-build`, `config-set`, `jobs-rest`, `survey-upkeep`, `team-sync`, `rules-bash`, `spike-walled`; `origin-refusals`, `team-claims` |
| `release` | G7 | `vsdd release --run <id>`, a job of eight measured parts; the standing `release` baseline with its row of `BL.SOURCES`; local mode and `pr` mode through the host module | `G/{release,release_files,release_land,cmd_release}.py`; four statements of `BL` | `delivery-governed`, `gate-release`, `gate-sweep`, `survey-build`, `survey-upkeep`; - |
| `flags-jobs` | F6 | The whole-tree flag check as the row `flags` of the three gates; F-RUNBOOK as the row `runbook` of the release baseline; its evidence and readers; the flags of a started product in its job record | `V/flags/tree_checks.py`; row lines in `GW`, `GR`, `GS`; one statement of `G/env.py`; the wave's one editor of the `job-record` schema | `flags-story`, `flags-plan`, `gate-release`, `gate-sweep`; - |
| `wf-wave` | W3 | `wave.js`: survey, the wave's open stories as children, the gate loop with fix stories, close | `WF/wave.js`, `TW/wave*`, its lint, seam and cross tests | `prelude` with its fourth round, `origin-manifest-r4`, `story-rest`, `survey-build`, `delivery-governed`, `gate-wave`, the round `fix-measured-verdicts`; - |
| `wf-verify` | W7 | `verify.js`: the open fix stories, rounds of the release gate with reviews and hidden scenarios, `only`, close; H1 in `GR` | `WF/verify.js`, `TW/verify*`, its lint, seam and cross tests; the hunk H1 | The same, and `gate-release`, `verdicts-rest`; - |
| `wf-maintain` | W11 | `maintain.js`: the due sweeps, fix stories, close; the frame row and the batched `merge` decision | `WF/maintain.js`, `TW/maintain*`, `FR/row_maintain.py`, its tests | `prelude` with its fourth round, `origin-manifest-r4`, `story-rest`, `survey-build`, `gate-sweep`, `delivery-governed`; - |
| `wf-feature` | W6, S5 | `feature.js`; the fixture "import, then one fast-route feature" | `WF/feature.js`, `TW/feature*`, its tests | `prelude` with its fourth round, `origin-manifest-r4`, `wf-spec`, `story-rest`, `survey-build`, `importer`; - |
| `e2e-story` | E2 | The story tier: six legs over the one driver, three kills, the `pr` run, the eleven-minute gate; `tier.py`; `e2e.yml`; what `e2e-smoke` needs of the driver | Every path under `E/` but `E/smoke/`; the driver's tests in `U/`; `e2e.yml` | `story-rest`, `delivery-pr`; - |
| `e2e-smoke` | E1 | The probe runner, eleven probes, three project recipes, the prompt counts; the jobs `e2e-smoke` (`ci.yml`) and `smoke-macos` (`e2e.yml`) | `E/smoke/`, its tests in `U/` | `rules-bash`, `wf-spike-discover`, `story-rest`, `delivery-pr`; `e2e-story` |
| `hub-gates` (wave 5) | G1, G2 | The gates at a hub: a member's site and baseline in the story gates; `--repo` in `env start` and four gates; `gate ingest` and `gate release` over every member, joined; `feature route` and `gate plan` at a hub; `treejob.Scope.repo` | `G/hubgate.py`; the hunks of 1.1 | `gate-release`, `gate-sweep`, `flags-plan`, `wf-ingest`, the round `fix-gate-release`; `hub-state`, `team-claims`, `release`, `flags-jobs` |

**Bytes shipped,** as the plans state them, for the line on `ORCH-20`: `origin-refusals` about
17 KB; `origin-report` 18.6 KB; `team-claims` 62 KB and 0.25 KB in each stamped script;
`hub-state` 55 KB and `hub-gates` 10 KB; `release` 70 KB; `flags-jobs` 29 KB; the four scripts
about 139, 140, 153 and 165 KB, of which four stamped preludes of 124,337 bytes each; the two
End-to-end units none. No plan assumes an answer to the cap or shortens a file to fit it.

## 5. Findings: one unit each

A unit's ledger findings are its entries of `rewrite/findings/triage/widen-wave4.json`; a plan's
section 6 takes them from there. The file holds one unit an id; where a finding is built in parts
by two units, the second records its part in its own outcome file. Changed or made exact at the
close, for the orchestrating session:

| Finding | Unit in the triage | Also |
|---|---|---|
| `P3REQ-05` | `hub-state`: `left-for-builder`, "Built here: 3, 6, the survey halves of 1, 4, 5, 7, 8 for `routes.toml`" | `hub-gates` takes the remainder in wave 5's file (2 and the gate halves of 1, 5, 7; HS-1, HS-2); `hub-run` WV-7; W12 HS-3; E4 part 9. Part 7, "`verify` once at the hub", is the gate's alone: `verify.js` ends `blocked` with M11 on a joined answer until `GH.joined` gives what WV-7 lists |
| `D36-8`, `D36-10` | `origin-refusals`: `left-for-builder`, remainder OR-2, OR-3 | `hub-state` writes both sentences with its own spec edits and records the parts: both findings are whole when `hub-state` lands |
| `D36-18` | `origin-refusals`: nothing built | `e2e-smoke` builds every part and records it in its outcome file |
| `D36-14` | `origin-report`: `fixed` when `origin-manifest`'s result confirms part 1 | else `left-for-builder`, remainder for P1 |
| `CL-R4`; `CL-R1` | `wf-verify`: part 1; `wf-feature`: `workflows/feature.md` | `release`: the version rule; `hub-state`: the sentence of `records/cycle.md` |
| `D33-27` | `release`: parts 1 to 4 | Part 5 and the release page (REL-5): `team-delivery` (6) |
| `D33-5` | `team-claims`: `left-for-builder` | `origin-report` writes the three status properties; `team-records` (5) the checkpoint's three writers; M4 `hand_commits`' writer |
| `D33-4` | `team-sync` (wave 3) holds it until it closes | The part about `claim release` and `claim take` (the groups of the wall table's callers and the person-only list) is `team-claims`', by name; no triage row moves it |
| `P3OPS-22` | `wf-wave`: `left-for-builder`, `claimOf` as the one place | WW-2, one round (section 8) |
| `PR7-1`; `PR9-agents-2`; `E1-1` | `e2e-story`; `e2e-story`; `e2e-smoke` | Part 3 of the first: the probe round (B8). Part 1 of the second: question 6 for the user. ES-2, ES-3 of the third: `close-out` |
| ORCH-38, ORCH-39 (were WV-1 and WW-1 of the plans) | The round `fix-measured-verdicts`, before `wf-wave` and `wf-verify` are cut | 9.6; both scripts add the same lines |
| ORCH-40 (was WW-4) | `survey-build`, at its correction | 6.4 |

Findings the plans write that have no ledger id are cited by their labels and entered by the
builders in `extra-widen-<key>.json`: OR-1 to OR-6 (`origin-refusals`), ORP-1 to ORP-7
(`origin-report`), TC-1 to TC-4 (`team-claims`), HS-3 to HS-7 (`hub-state`), HS-1 and HS-2
(`hub-gates`), REL-1 to REL-7 (`release`), FJ-1 to FJ-7 (`flags-jobs`), WW-2, WW-3, WW-5
(`wf-wave`), WV-3, WV-4, WV-6, WV-7 (`wf-verify`), WM-1 to WM-6 (`wf-maintain`), WF-1 to WF-5
(`wf-feature`), E2S-1, E2S-3, E2S-4 (`e2e-story`), ES-1 to ES-5 (`e2e-smoke`). Their takers are in
9.8. Taken inside the wave and no longer findings: WV-2 (into WW-1), WV-5 (into WW-3), E2S-2
(withdrawn: the flag stays), E2S-1 (written by `e2e-story`, fixed by `e2e-smoke`), OR-2 and OR-3
(`hub-state`), ORP-1 (`team-claims`), WW-1 and WV-1 (ORCH-39 and ORCH-38), WW-4 (ORCH-40).

## 6. Needs inside the wave

Units built at the same time cannot see each other's code (`../ORDER.md` 6). Every need below is
stated in the consumer's plan and in the provider's; where the words differ, these hold. The
consumer codes against the signature, stands it in only in its own tests, imports the provider
inside the function that calls it, and writes the cross test `X/test_<provider>__<consumer>.py`,
which skips, naming the unit and the promise, until both units are on one tree.

### 6.1 Promises

| # | Provider | Consumer | The promise | Cross test (the consumer writes it) |
|---|---|---|---|---|
| 1 | `origin-refusals` | `team-claims` | `RS` P3, P5: the row `judge` (after `usage`) stops a survey whose caller is not judged shipped before `begin`, exit 1, with `project_ready`, `hooks_alive` and `shipped_script` listed; nothing is fetched, pushed or written. So such a survey leaves the remote's refs and the claims as they were | `X/test_origin_refusals__team_claims.py` |
| 2 | `origin-report` | `team-claims` | `RS` P6, P7: `P/schemas/status.schema.json` declares `work_claims` (array of objects), `work_claims_more` (integer, minimum 0) and `sync` (object or null), verbatim as P6 gives them, none in `required`; `SR._fit` has P7's loop, which shortens a section's list that stands beside an integer `<name>_more` before the core's three lists | `X/test_origin_report__team_claims.py`: it skips until the shipped schema declares `work_claims` |
| 3 | `team-claims` | `wf-wave`, `wf-verify`, `wf-maintain`, `wf-feature` | Its 3.3, `RX` P7: "the first `runStories()` call of `wave.js`, `verify.js`, `feature.js` and `maintain.js` gets `s.units.filter(starts)` in the survey's order, with `RUN.limits.stories_per_run` as returned"; `starts(u)` is `u.position !== 'delivered' && !(u.blocked && u.blocked.open)`. The survey gains `elsewhere`, `[{story, holder, at}]`, absent with team use off and where a survey ends before `answer`; `feature.js` reads it | `X/test_team_claims__wf_{wave,verify,maintain,feature}.py`: each skips until `U/fixtures/team_claims/batch.json` is on the tree, then runs `node <scenario module> batch <that file>` and holds each case's `started` to the first N units that `starts` |
| 4 | `origin-report` | Every shipped script: the four of this wave, and those of wave 3 | `RS` P4, its 3.5: the first argument of a `workflow()` call is a quoted literal `'vsdd-factory:<roster name>'`, and the name `workflow` stands nowhere else in code but as a property or an object key. At a survey with `ok` false and no `run_id` the script returns at once `status: 'blocked'`, a `summary` holding the first 560 characters of the survey's `error`, and `next` as given; it starts no other step, no checkpoint and no child, and does not ask again when the answer names its `workflow`. A script that keeps 600 characters meets it | u14 and u15 of `TW/universal.test.mjs`, over every shipped script in whichever unit's run holds them; a script on the stack that fails is its owner's fix round before `origin-report` seals |
| 5 | `flags-jobs` | `hub-gates` (5) | `RS` P9, `RG4` Q1, WC4-9, in both plans in these words: the `flags` row tests `getattr(scope, "repo", "")` before it loads the root's own file, `config.load(<scope.root>/.factory/factory.toml)`, and never decides from `scope.config`; at a hub it fails "cannot measure: in a hub". `hub-gates` adds `treejob.Scope.repo: str = ""`, last, sets it to the member's name in each per-member run of `gate wave`, `gate release` and `gate sweep`, keeps `scope.root` the hub's root, makes no `flags` row per member and runs its gate tests with `[flags]` off | `X/test_flags_jobs__hub_gates.py`, a direct test (`hub-gates` is After `flags-jobs`): at a hub with `[flags]` on each of the three gates, run through `GH.sites`, fails with that failure and none passes |
| 6 | `hub-state` | `wf-wave`, `wf-verify`, `wf-maintain`, `wf-feature` | Its 3.6, `RX` P8: `survey wave` and `survey maintain` take `--repo <name>`, required at a hub (M3) and refused in a single project (M1); `survey verify` and `survey feature` refuse `--repo` at a hub (M9) and in a single project (M1). Each refusal is the dispatcher's `Refuse`: exit 2, and with `--json` the survey's failure object, `ok` false, the M-text in `error`. The scripts send `--repo` as P8 says and relay the refusal as the run's, `blocked` | `X/test_hub_state__wf_{wave,verify,maintain,feature}.py` (9.7) |
| 7 | `hub-state` | `wf-maintain` | 9.2: `ctx.site` and `WT.unit_tree(root, "maintain", "", repo=<name>)` | `X/test_hub_state__wf_maintain.py` (9.2) |
| 8 | `e2e-smoke` | `origin-refusals` | `D36-18`, its 3.3: no session command line holds `--no-session-persistence`, a flag no file under `E/` spells as a string constant; no session's environment holds `CLAUDE_CODE_SKIP_PROMPT_HISTORY`; probes 7 and 10 start `/vsdd-factory:story S-1.01` on `story-ready`, probe 7's spike `/vsdd-factory:spike <q>`; probe 8 is unchanged and its survey must be refused; a judged try's session records are removed | `X/test_e2e_smoke__origin_refusals.py`: it parses every `*.py` under `E/` and skips until `E/` holds a smoke runner |
| 9 | `wf-verify` (H1) | `gate-release`'s readers; `hub-gates` (5) | A release result gains `metrics.base` and `diff_patch`, built in `GR._finish` by the new `_review_patch`, which returns `""` when git, the store or `worktrees` refuses. `gate-result.schema.json` already declares `diff_patch`; `metrics` is an open object | `wf-verify`'s s2, through the real gate |
| 10 | `flags-jobs` | `wf-verify`, `wf-wave`, `wf-maintain`, `release` | `flags` is a check of each of the three gates; `GR.required(route)` and `standing(...)`'s `required` and `checks` gain `flags` for every route but `trivial`, `hotfix`, `bugfix`. A script reads it as a name in `metrics.required` and pins no `"flags": "not built yet"` | None: v8 of `wf-verify` takes `flags` in `metrics.required` |
| 11 | `release` | `survey-build`'s `release` checkpoint; later `wf-release`, `hub-run`, `hand-commits`, `team-delivery`, `flags-lifecycle` | `vsdd release --run <id>` answers `{ok, error, state: "" \| "awaiting_merge" \| "published", version, tag}`; `closure(C, "release")` holds `release.{approved, version, tag, commit, branch, landed, published, merge_back, notes}` and, written by the last part alone, top-level `version` and `tag`; `RL.PARTS` and `RF.SECTIONS` are row tables between markers | `rc::launcher`, through the real survey and checkpoint (`release` is After `survey-build`) |

`e2e-story` and `e2e-smoke` have no promise: the second is cut After the first (6.3) and takes of
it exactly what `RE` 3.1 lists. `team-claims` waits for no unit of the wave: rows 1 and 2 are held
by its two cross tests.

### 6.2 Rows

The provider builds the table; the consumer's line goes into it as written here.

| Table, and whose | Line | Whose line |
|---|---|---|
| `SR.SECTIONS` in `S/status_report.py` (`status`; additive) | `Section("origin", "vsdd.state.status_origin")`; `Section("claims", "vsdd.state.status_claims")`; `Section("hub", "vsdd.state.status_hub")`, each before `# <<< sections` | `origin-report`; `team-claims`; `hub-state`. Statements, not rows: `origin-report` the loop of `RS` P7 in `_fit`; `hub-state` `_waves` reads `SH.wave_parts` |
| `CHECKS` in `V/doctor/table.py` (`doctor`; additive) | `Check("origin.report", "origin", "vsdd.doctor.checks_origin_report:report", needs="project")`; `Check("delivery.hub", "delivery", "vsdd.doctor.checks_hub:members", needs="config")` | `origin-report`; `hub-state` |
| The survey table of `FR` (rows found by module) | `judge` after `usage` (`FR/row_origin.py`); `hub_usage` after `usage`, `hub_site` after `marker`, rows after `begin` and `answer` (`FR/row_hub.py`); `team_claims_claim` after `begin`, `team_claims_answer` after `answer` (`FR/row_team_claims.py`); `maintain_frame` after `answer`, `maintain_batch` after `begin` (`FR/row_maintain.py`) | `origin-refusals`; `hub-state`; `team-claims`; `wf-maintain`. Of the rows after `usage`, `hub_usage` runs before `judge` (modules by name) and only refuses arguments (`RS` P3) |
| The checkpoint table of `FR` | `team_claims_bind` after `run`, `team_claims_release` after `notify`; a row after `assess` (the `feature` hold); `maintain_batch` after `decide`, or after `closure` if `child_stories` follows `decide` (6.4) | `team-claims`; `hub-state`; `wf-maintain` |
| The frames of `FR` | `multi` (`FR/multi.py`) | `hub-state` |
| `preconditions.ROWS`; `check`'s listed rows | `layout_hub`; `shipped_script`, after `hooks_alive` | `hub-state`; `origin-refusals` |
| `sync.ROWS` in `S/sync.py` (`team-sync`'s; not additive) | Four rows, `early`, `switch`, `local`, `carried`, each `Row(<kind>, "vsdd.state.claims_sync:<name>")`: a named hunk | `team-claims` |
| `adoption.RULES` (`survey-upkeep`); `commits.record_kinds` | The rules `here` and `elsewhere`; the row `work-claim` (`/claims/`, `.json`, its schema, `CLAIM_CAP`) | `team-claims` |
| `R/gate_guard.py::HUMAN_ONLY`; `[callers].author` of `V/policy/walls.toml` | `"claim take"`, last; `"claim release"`, last, with `expected["author"]` of `U/test_policy.py` | `team-claims` |
| `status_fix` repairs | `Repair("hub_members", ...)` | `hub-state` |
| The check tables of the gates | `GW.CHECKS`: `("flags", "vsdd.flags.tree_checks:CHECK")` above `# <<< wave checks`; `GR.ROWS`: `("baseline", "runbook", "vsdd.flags.tree_checks:RUNBOOK")` after the `docs` row and `("flags", "flags", "vsdd.flags.tree_checks:CHECK")` above `# <<< release checks`; `GS.CHECKS`: `("flags", "vsdd.flags.tree_checks:CHECK")` above `# <<< sweep checks` | `flags-jobs` |
| `BL.NAMES`, `BL.SOURCES` | `"release"`; the third row `(lambda value: bool(value), "release")` | `release` |
| `gate_plan.PLAN_CHECKS` | `("H-REPO", ("both",), GH.plan_rows)`, last | `hub-gates` (5) |
| The dispatcher's commands (each a new `cmd_*.py`, no edit of `C/dispatch.py` but `origin-refusals`' hunk) | `release` (`--run` required); `claim take <scope> [--cycle <id>] [-- note]`; `init` gains `--hub` and `--member`; `--repo` in every survey | `release`; `team-claims`; `hub-state` |
| Schema files, one editor a wave | `status` (`origin`, `work_claims`, `work_claims_more`, `sync`): `origin-report`. `survey` (`elsewhere`, `hand_commits`) and `checkpoint-result` (`sync`, `not_pushed`, `uncommitted`), and the new `work-claim`: `team-claims`. `job-record` (the product branch's `flags`): `flags-jobs` | The schema fixtures of each; the generated files follow |
| `TH/rule_projects.py::CASE_PROJECTS`; `TH/cases/step-results.toml` | The rows `shipped-run` and `improvised-run`; the project and session keys of each case with a step identity, and two launcher cases | `origin-refusals` |
| The corpus, `TH/cases/ordinary-commands.toml` (additive) | Entries appended, none changed: `release-1`; `flags-jobs-1`, `-2`; `hub-state-1` to `-3`; `wf-wave-1` to `-8`; `wf-verify-1` to `-8`; `wf-maintain-1` to `-5`; `wf-feature-1` to `-5`. An entry the base blocks is reported with the rule's tag, not added | Each unit |
| `H/workflow-scripts.toml` (generated) | One row each: `wave`, `verify`, `maintain`, `feature` | The four `wf-*` units, through `tools/build.py`; never merged by hand |
| `TW/universal.test.mjs` (`prelude`) | Appended at its end: the import of `origin_report_checks.mjs` and the tests u14, u15; no line above changes | `origin-report` |
| `next/.github/workflows/ci.yml`; `e2e.yml` | The job `e2e-smoke` below `ci.yml`'s marker line; in `e2e.yml` (created by `e2e-story` with the job `story (<leg>)` and the marker line at its end) the job `smoke-macos` below the marker; later the conformance job, below it too | `e2e-smoke`; `e2e-story`, `e2e-smoke`; `origin-proof` (5) |
| The event types (`SP`'s table; `U/test_observe_event_types.py`) | `"origin.refused" = "an acceptance call was refused (extra: check, code, state, run, workflow, command or step)"` | OR-1: the spec round, before `origin-refusals` is cut |

### 6.3 After

| Consumer | Waits for | Why |
|---|---|---|
| `origin-report` | `origin-refusals` | `RS` P2, P4: it reads `OX.{EVENT_REFUSED, ALL_CODES, LEAD_CHARS, start_line, do_of}` and `CM`, through real code (`F::event_seam`, `F::remedy_is_ox`, `C::from_file`) |
| `hub-state` | `origin-refusals` | 1.1: `S/preconditions.py`, `FR/steps.py`; every run command of its tests needs a marker judged shipped. The unit is on chain 3: an exception to the After rule, recorded in `../ORDER.md` 6 and 8 |
| `hub-state` | `team-claims` | 1.1: `S/admission.py::admit`, `FR/units.py`; `SP/commands/{survey,checkpoint}.md`. The same exception |
| `e2e-smoke` | `e2e-story` | `RE` 3.1: it calls code that unit must first write (the statements C1 and C4, seven public names, `watch` and `kill_name`, `load`'s `extra`, the fragment, the tool lists). The unit is on chain 5: the exception is recorded in `../ORDER.md` 6 and 8 |
| `release` | `gate-sweep` (3) | 9.4: its local landing enters the home `gate-sweep` adds to `G/gatelib.py`, and writes those lines nowhere |
| `wf-wave`, `wf-verify` | The round `fix-measured-verdicts` | 9.6: both add the tool's rule for a claim on a measured or holdout finding, and hold their verdict to the tool's rebuild |
| `wf-feature` | `survey-build` (3) | Its N1: the standard close by the tool's verdict; `U/test_wf_feature_close.py` runs through it |
| `hub-gates` (5) | `hub-state`, `team-claims`, `release`, `flags-jobs`; `gate-release`, `gate-sweep`, `flags-plan`, `wf-ingest`; the round `fix-gate-release` | 1.1: second in `BL`, `G/env.py`, `G/gatelib.py`, `G/feature_route.py`; the hub cases of the three test files `flags-jobs` edits first; the home of 9.4 with both gates on it. Its five tests through those units are direct |

**Not waiting.** `hub-state` waits for neither `release` nor `flags-jobs` (WC4-11): with stage 2
cut out it edits no file of either (checked against the file lists of the three plans); the wait
on `G/baseline.py` and `G/env.py::_launch_locked` falls on `hub-gates` alone. `release` and
`flags-jobs` do not wait for each other: they share only the additive corpus. `team-claims`,
`origin-report`, `origin-refusals` and `hub-state` wait for none of the four `wf-*` units, and none
of those waits for them or for each other.

### 6.4 What units of wave 3 owe this wave

Carried by the orchestrating session into the correction or the launch notes of the unit named;
no file of `../wave-3/` is edited here.

| Provider | Consumer | The promise | Held by |
|---|---|---|---|
| `survey-build`, at its correction (ORCH-40; `RX` P6; was WW-4) | `wf-wave`, `wf-verify` | While a person's `direct` on `finding.<W>` or `finding.verify` (or a `hold` of `release`) stands, the frame's survey answers `config.revise` as `{stage, note}` with the text and `rounds_used` at most the cap less one, by the one function a story's survey uses. Until then a run that starts with `rounds_used` at the cap makes no pass and ends `blocked`, `cap` | `gl::spent` (`wf-wave`); v10's last case (`wf-verify`) |
| `survey-build` (`RX` P10) | `wf-maintain`, `team-claims` | Which step `child_stories` follows, and where `admit_units` runs. `wf-maintain`: `open_batch` is `Row("checkpoint", "decide", ...)` when `child_stories` runs after `run`, `Row("checkpoint", "closure", ...)` if it runs after `decide`; `apply_batch`, a row after `begin`, must run before `admit_units`. `team-claims`: its claim, a row after `begin`, must precede admission, with `admit_units` reading the claim's state. Both hold while a frame admits in `answer` (`FR/steps.py::survey_answer` calls the frame's `units(ctx)`), as the stack's frames do; a base that admits units in the frame's own `begin` stops either builder, who reports it. The plans are written for either answer of the first question | `mb::remedy` (`wf-maintain`); `sv:wave` through the real `survey wave` before `team-claims` is sealed |
| `survey-build` (WG4-workflows-5) | `wf-verify` | `config.frame.first_release` is a boolean; a value that is none ends the run `failed`, M3. Met as built (`FR/verify.py::frame_config`) | v6, s1 |
| `survey-build`, at its correction | `release`, `wf-maintain` | 9.3: what a `merge` decision that names no story is to each merge reader | `rl::merge_back`; `mb::no_story` |
| `flags-story`, `flags-plan`, in their launch notes before either is cut (`RG4` Q3) | `flags-jobs` | Public, with these exact forms: `SCK.Item(path: str, line: int, key: str, fallback: str \| None)`, the element of `Found.items` that `SCK.reads` and `SCK.bypasses` return; `SCK.Entry(path: str, line: int, key: str, value: str \| None)`, the values of `Entries.by_key`; `SCK.normal(value: str) -> str`, the comparison form of `flags-story` D6; `PC.remove_when(text: str) -> tuple[str, str]`, `("date", "<yyyy-mm-dd>")` or `("after", "<id>")`, any other text raising `ArtifactError`; `flags_story_project.product` in `U/flags_story_project.py`, the callable handed to `story_ready.make_project(product=)`. A provider cut without one gives a public alias, one assignment a name, as a hunk `flags-jobs` makes in the provider's file and the orchestrating session sanctions; no second reader is written | Section 7 of `flags-jobs`' plan, through the real modules |
| `team-sync` (`team-claims` N1, N2) | `team-claims` | N1: a `local` row of `sync.ROWS` reads `plan.full`, `plan.base`, `plan.ours`, `plan.theirs` and calls `plan.set_aside(path, reason, theirs_by)`, `plan.remove(path)`, `plan.add(path, data)`, `plan.lost.append(entry)`, which the result's `lost` returns. N2: `commits.state_message(root, reason, *, run="") -> str`, a team flush's message with its trailers. A name that is not built is a hunk `team-claims` makes in `team-sync`'s file, named in its return | `p`, `h` of `team-claims` |
| `gate-sweep` | `release`, `hub-gates` (5) | 9.4: the context manager in `G/gatelib.py` for the integration worktree under the delivery lock | `rd::local_merge`; `g::proofs` |
| `team-sync`, `flags-plan` (`RS` 4, item 8) | `origin-report`, `team-claims` | Their status keys (`sync`, `flags`) keep `RS` P7's convention: what may be cut is a list beside an integer `<name>_more` in the same object. A key that differs is a hunk of a fix round at that unit's landing | `F::fit`; `X/test_origin_report__team_claims.py` |

The environment of a test that meets the hook runner or `bin/vsdd` is `../wave-3/ORDER.md` 6.4.

## 7. The seam

None. Every mechanical change that more than one unit of the wave needs has one owner, and the
units that need it are cut After that owner or after a round the orchestrating session cuts:
`origin-refusals` (the marker helper and the stand-in row, with the three grants of 1.2);
`e2e-story` (what `e2e-smoke` needs of the driver); `gate-sweep` of wave 3 (the home of 9.4); the
round `fix-measured-verdicts` (what the two gates store of a failed round, and the tool's rule for
a measured claim), which is a fix round on findings and not a mechanical change; the spec round
(OR-1). No `widen-fix-open` run in a worktree `seam-<n>` is asked for.

## 8. The order of building

**Before any unit is cut.** The spec round's first item, OR-1, before `origin-refusals`
(`RESOLUTIONS.md`). The round `fix-measured-verdicts`, before `wf-wave` and `wf-verify`. The five
names of 6.4 in the launch notes of `flags-story` and `flags-plan`. `survey-build`'s correction
with ORCH-40, P10 and 9.3. A unit of this wave is cut when its After units of section 4 are on the
stack and its plan is corrected for what they built.

**Stages.** A stage is where a unit can first start.

- **A,** as their units of wave 3 land, none waiting for a unit of this wave: `origin-refusals`,
  `team-claims`, `release`, `flags-jobs`, `e2e-story`, `wf-maintain`, `wf-feature`; `wf-wave` and
  `wf-verify`, which also wait for the round `fix-measured-verdicts`. All nine can be built at the
  same time.
- **B.** After `origin-refusals`: `origin-report`. After `origin-refusals` and `team-claims`:
  `hub-state`. After `e2e-story`: `e2e-smoke`. These three can be built beside each other and
  beside every unit of stage A that is still in flight.
- **Wave 5.** After `hub-state`, `team-claims`, `release`, `flags-jobs` and the round
  `fix-gate-release`: `hub-gates`. After `hub-gates`: `hub-run`.

**Chains.** Inside the wave the longest is two units: `origin-refusals` or `team-claims`, then
`hub-state`. The window gives a free place first to `origin-refusals`, `team-claims`, `release`
and `flags-jobs`: the Hub chain (`hub-state`, then `hub-gates` and `hub-run` of wave 5) waits for
all four. `release` waits for `survey-upkeep` and `gate-sweep`, `flags-jobs` for `flags-plan`:
those units of wave 3 are the ones to cut first.

**Rounds the orchestrating session cuts.**

- **`fix-measured-verdicts`** (ORCH-38, ORCH-39; packages G6a, G6b, G3), on the stack, before
  `wf-wave` and `wf-verify`: 9.6. It changes `_cut_findings` of `GW` and `GR`, a statement no unit
  of this wave touches.
- **`fix-gate-release`** (wave 3's round; `../wave-3/LAUNCH-NOTES.md`), after `gate-release` and
  `gate-sweep` have landed: it moves `GW` and `GR` onto the home of 9.4, and takes `release`'s copy
  if that unit had to keep one. `hub-gates` is cut After it.
- **WW-2** (W2, G3, G6a; the remainder of `P3OPS-22`), one round once `wf-wave` and `story-rest`
  are closed. The plans keep today's rule and the test that holds it (`fx::undelivered`). Its
  text, moved here from `wf-wave`'s plan unchanged: "in one unit: `SJ` returns `disputed: [{key,
  note}]` when the implement step of a story with `fixes` returns `resolutions` marked `disputed`;
  `claimOf` gives such a key `disputed` with the note when its story was not delivered and the
  finding is not `walled()`; `_fix_of` reads those resolutions from the fix stories' step records;
  `gate wave` writes a round a pass." (`SJ` is `WF/story.js`; `claimOf` is the one row of
  `wave.js`; `_fix_of` is in `S/verdicts.py`.)
- **WW-3** (A6a, A6b), one round once `wf-wave` and `wf-verify` are both closed. Its text, moved
  here unchanged: "`## When` of `methods/{review-wave,review-system,security-review,ui-review,
  holdout-eval}.md` names the old step names of `wave` and `verify`." The lint refuses those names
  inside `converge()`, and both scripts name steps in the same lines, so neither unit edits a
  method file. Each unit's own test of its step names (`lint::names`; p2) reads its script and
  `SP/tables/step-methods.toml`, never a method's `## When`.
- **WW-5** (B5: the harness mixes a child's phase titles into the parent's) goes to the close-out
  list; each parent's stamped, phase-free universal child stands until then.

**Files two units change, and the order** (each a named hunk or an additive row in `paths.txt`).

| File | Units, and what each changes | Order |
|---|---|---|
| `S/preconditions.py`, `FR/steps.py` | `origin-refusals`; `hub-state` (1.1) | `hub-state` After `origin-refusals` |
| `S/admission.py`, `FR/units.py`; `SP/commands/{survey,checkpoint}.md` | `team-claims`; `hub-state` (1.1). In the spec files `team-claims` writes `elsewhere`, `hand_commits`, `limits.stories_per_run`, the claim after the lock, `sync`, `not_pushed`, `uncommitted`; `hub-state` writes `--repo`, the table of its 3.6, `multi`, and in `survey.md` OR-2's sentence | `hub-state` After `team-claims` |
| `S/status_report.py`; `V/doctor/table.py` | `origin-report`, `team-claims`, `hub-state` (6.2) | None: additive rows; the two statements are in other functions |
| `P/schemas/status.schema.json` and its spec twin | `origin-report` alone; `team-claims` hands over three properties (6.1, row 2) | - |
| `SP/tables/preconditions.toml`; `SP/topics/state-api.md`; `SP/topics/status-report.md` | `hub-state` alone (`layout_hub`, OR-2; `lock_join`, OR-3); `team-claims` alone (its claim lines, ORP-1) | - |
| `GR` | `flags-jobs` (two row lines); `wf-verify` (H1: `_review_patch`, and `metrics.base` and `diff_patch` in `_finish`'s result); the round `fix-measured-verdicts` (`_cut_findings`); the round `fix-gate-release` (onto the home); `hub-gates` (5) | None among the first three: other statements. `hub-gates` After all |
| `GW`, `GS` | `flags-jobs` (one row line each); `fix-measured-verdicts` (`GW`'s cut); `fix-gate-release`; `hub-gates` (5) | The same |
| `BL`; `G/env.py`; `G/feature_route.py` | `release`; `flags-jobs`; `team-claims`: then `hub-gates` (5) in each (1.1) | `hub-gates` After each |
| `U/test_gate_release_cli.py::test_usage`; `U/test_gate_wave_cli.py`; `U/test_gate_sweep_cli.py` | `flags-jobs`: the three lines of `--only flags`; `test_cached_keeps_skipped_reasons`; `cli::only`. `hub-gates` (5): the `--repo hub` block; `test_hub_refused` and what `test_usage_refusals` asserts of `--repo`; `cli::usage`, `cli::hub_refused` (`RG4` Q4) | `hub-gates` After `flags-jobs`, by function |
| `U/test_jobs_rest_cli.py` | `origin-refusals` (its marker writer, form F1, if the first full run shows it refused); `hub-gates` (5): `test_repo_refused` | `hub-gates` After |
| `FR/maintain.py` | `hub-state` (the hub's subject, scopes, `project_dir` and head); `wf-maintain`: none, its rows are in `FR/row_maintain.py` | None. Only if `apply_batch` cannot be a row (6.4): a named hunk of `wf-maintain`, sanctioned at its report, and `hub-state` cut After it |
| `next/.github/workflows/e2e.yml` | `e2e-story` (the file, the job `story`); `e2e-smoke` (the job `smoke-macos`, below the marker) | `e2e-smoke` After `e2e-story` |
| `SP/packaging/sample-project.md` | `e2e-smoke` alone (E2S-1's sentence, written by `e2e-story` as a finding) | - |
| `TH/cases/ordinary-commands.toml`; `H/workflow-scripts.toml` | Many | Additive; generated: the later unit runs `tools/build.py` after its sync |

**On landing.** Whichever of `release`, `flags-jobs` and `origin-refusals` lands later runs its
measured set again on the stack (`RG4` Q7): the orchestrating session's to do. A unit replayed
above `origin-refusals` whose tests were written on a base without it is brought to rule 4's forms
in that replay. A cross test runs once both its units are on one tree; a failure there is settled
by the unit whose code departs from the promise as section 6 words it.

## 9. Decided at the close, and texts the plans cite

Each passage is part of the plan that cites it.

### 9.1 `hub-gates`, the unit cut from `hub-state`

`hub-state`'s plan had two stages with disjoint product files (`RS` P11). The orchestrating
session ruled that the second is a unit of its own, `hub-gates`, After `hub-state`, `team-claims`,
`release`, `flags-jobs`, `gate-release`, `gate-sweep`, `flags-plan` and `wf-ingest`; the close
adds the round `fix-gate-release` (9.4).

**Its wave.** The After rule of `../ORDER.md` 6 allows a wait inside a wave only for a consumer
that is on no chain of its section 8. `hub-run` needs what `hub-gates` builds (the per-member
gates, `Scope.repo`, `GH.sites`, `GH.joined`), so `hub-gates` stands on chain 3 between
`hub-state` and `hub-run`, and four of its After units are of this wave. By the rule it is no
unit of wave 4: it is the first unit of wave 5. In wave 5 `hub-run` waits for it, which the chain
states as an exception, as chain 6 states "`origin-refusals` then `origin-report`". `hub-state`'s
own waits inside this wave (on `origin-refusals` and `team-claims`) are the chain's other
exception; both are written into `../ORDER.md` 6 and 8.

**Its plan** is `hub-gates.md`, in this directory: stage 2 of the reviewed plan, with the
corrections of WC4-1, -4, -8 and -9. Wave 5's planners take it as their start, read it with
`hub-run`'s plan and correct it for what wave 4 built. Its lines of ownership stand in this
wave's `paths.txt`, under its key, until wave 5's file takes them.

**What moved with the cut.**
- Test files: `hub-state` keeps `v`, `i`, `t`, `l`, `f`, `r`, `s`, `k`, `h`; `g` is
  `U/test_hub_gates.py`, `hub-gates`'. The five cross tests are `hub-gates`' and are named
  `X/test_{gate_release,gate_sweep,flags_plan,wf_ingest,flags_jobs}__hub_gates.py`: direct tests
  that never skip, since every provider is on the base when the unit is cut.
- `g::ingest` and `g::cross_hold` tested stage-1 code (`FR/ingest.py`, the `feature` hold of
  `FR/row_hub.py`) that only a gate of stage 2 can reach. So that `hub-state` ships no untested
  code, it gains `f::ingest` and `f::cross_hold`, which hold the same code through the survey and
  the checkpoint alone, the closure's `delta.cross_repo` written by `closure_update`; `hub-gates`
  keeps the two `g` tests through the real gates.
- The reader of a member's baseline. `SH.baselined(root, name)` (stage 1) reads the standing
  closure of workflow `ingest`, subject `<name>`: D4's name, typed once in `VH.unit_subject`.
  `hub-gates` makes `BL` write and read under that name. Until it lands no member has a baseline,
  and the route at a hub answers `ingest`.
- Landed tests: `hub-state` edits the hub cases of the surveys, the route, `status`, `init`, the
  toolchain, the cycle commands, the fingerprint and `merge-guard`; `hub-gates` those of the
  gates, of `env start`, and of `gate-release`, `gate-sweep`, `flags-plan` and `wf-ingest`.
- With `hub-state` alone on the tree: `gate red` and `gate green` at a hub end not attempted with
  M8 (`t::hub_refused`); every other gate, `env start`, `feature route` and `gate plan` keep the
  refusal they have.
- The findings: `P3REQ-05` (section 5); HS-1 and HS-2 are written by `hub-gates`.

**Facts about tools,** moved here from `hub-state`'s plan unchanged (F1 and F2 are also
`hub-gates`'):

**Facts about tools** (git 2.50.1, `mktemp -d`, `GIT_CONFIG_GLOBAL=/dev/null`). F1: `git -C repos/api
worktree add <hub>/.worktrees/S-1.01 story/S-1.01` exits 0; its `.git` reads `gitdir:
<hub>/repos/api/.git/worktrees/S-1.01`; the hub's `git status --porcelain`, with both paths in its
`.git/info/exclude`, prints nothing. F2: `git -C <hub> worktree
add --detach <p> <a member's commit>`: `fatal: invalid reference`. F3:
`find_project_root` of a path in the member and in its worktrees is the hub;
`main_checkout(.worktrees/S-1.01)` is `repos/api`. F4:
`[repo.branches] integration = "trunk"` loads with `release` `main`, the default. F5: `git show-ref
--verify --quiet <ref>` exits 0 held, 1 absent, 128 with `[core]\n\teditor\n` in `.git/config`.

### 9.2 `maintain` at a hub (WC4-2)

`hub-state` accepts `survey maintain --repo <r>` at a hub and makes its `project_dir` the
member's; `wf-maintain`'s frame row (`FR/row_maintain.py::frame_row`) gives the survey's answer
`config.frame.tree` and the due sweeps. The two units are built at the same time and neither
edits a file of the other. As first planned the row read `ctx.root`, so at a hub it would have
listed the hub root's sweeps against the hub root's tree while `project_dir` was the member's,
with no refusal; and `wf-maintain`'s test held a refusal that `hub-state` removes. Decided, by
the first way of the review: the row reads the site, so that either landing order passes.

**The promise** (`hub-state` provides; in both plans in these words). Once `hub_usage` ran,
`ctx.site` is a `Site(name, root, git, config, branch)` in every frame. Its `name` is `""` at the
hub level and in a single project; in a `maintain` run with `--repo <r>` it is the member's
(`config` its view, `git` its directory). `WT.unit_tree(root, "maintain", "", repo=<name>)` is
`integration_path(root, repo=<name>)`, the member's integration worktree.

**The row.** `site = getattr(ctx, "site", None)`. With a site whose `name` is not empty: the due
sweeps are computed over `site.config`, and `tree` is `str(worktrees.unit_tree(ctx.root,
"maintain", "", repo=site.name))`. Otherwise: over the root's configuration, and `tree` is
`str(worktrees.unit_tree(ctx.root, "maintain", ""))`. The catalogue stays the root's: the state
tree is one a project. Before `hub-state` is on the tree no `ctx` has a `site` and the base's
survey refuses a hub before the row runs; after it the row reads the member.

**Tests.** `mr::hub` (`wf-maintain`): `frame_row` on a hand-made `ctx`, with `unit_tree` stood in
(the keyword `repo` does not exist before `hub-state`): no `site`, and a site named `""`, give
the root's tree and sweeps; a site named `api` gives its view's sweeps and the stand-in's answer
for `repo="api"`. `f::paths` and `t::trees` (`hub-state`): the member's site in a `maintain` run;
`unit_tree` with `repo`. `X/test_hub_state__wf_maintain.py` (`wf-maintain`'s): it skips, naming
`hub-state` and this promise, until `U/hub_project.py` is on the tree; then, at a hub, `survey
maintain --repo api --json` answers a `config.frame.tree` equal to `integration_path(root,
repo="api")` and the sweeps due by `api`'s view, and `--repo web` those of `web`'s; it also holds
9.7's refusals.

### 9.3 A `merge` decision that names no story (WC4-3)

Two units of the wave open a decision of kind `merge` that is no story's: `release` opens
`merge.back@<C>` (unit `back`) when a hotfix's merge back into the integration branch conflicts;
`wf-maintain` opens `merge.maintain` (unit `maintain`), the one batched answer of a `maintain`
run. Their plans asked `survey-build` for opposite-sounding things of the same readers. One
promise is asked of `survey-build` at its correction, beside P10 (6.4), and both units test it
over the same list:

A decision of kind `merge` names a story only when its id is `merge.<S>@<cycle>` with `S` fitting
`project.STORY_GRAMMAR`. For one that names none:

1. **No reader takes its unit for a story id.** The `merge` branch of `unit_outcome`, the restart
   of `failed_runs` on a merge settlement and `delivery-governed`'s check 11b leave it alone:
   nothing is descoped, restarted or refused for a story `back` or `maintain`.
2. **The checkpoint of the frame that opened it** lists it once among its `decisions` and answers
   `needs_human` while it is open, as it does while a story's `merge` is open: the `release` frame
   for `merge.back@<c>` (REL-7), the `maintain` frame for `merge.maintain`.
3. **The route** counts it as an open decision of its cycle: the row "only open decisions remain"
   (`human`, the list of decisions; row 19 as `survey-build` numbers it) is tried before the row
   "`release@<c>` is approved" (`release`; row 18) for a cycle that holds an open decision
   (REL-7). Once `merge.back@<c>` is settled the route names `release` again. What the route
   names after `merge.maintain` is settled, while a story's own decision is still open, is WM-2.

Tests, through the real survey, checkpoint and route. `rl::merge_back` (`release`): with
`merge.back@C` open, clauses 1 to 3, and `vsdd status` lists the decision. `mb::no_story`
(`wf-maintain`): with `merge.maintain` open, clauses 1 and 2, the batch listed once. A clause the
base does not meet when the unit is cut is reported with its text and held by a test marked
`xfail(strict=True)` that names this section, so that the fix shows; `vsdd status` listing the
decision is the meanwhile test of both plans.

### 9.4 The integration worktree under the delivery lock (WC4-4)

"The integration worktree under the delivery lock" is one set of lines: take `local.LOCK`, prove
that `.worktrees/_integration` is the tool's (`gate_wave.integration_is_ours`), set it
(`worktrees.set_integration`). `gate-wave` wrote them, `gate-release` and `delivery`'s
`deliver._under_lock` hold copies. They get one home, a context manager in `G/gatelib.py`, and no
further copy:

1. `gate-sweep` (wave 3) adds the home, additions only; its gate is the first user. Its name and
   arguments are read from the code when a unit of this wave is cut.
2. `release`, cut After `gate-sweep`: the merge of `RD.land` in local mode is made inside the
   home, never in a copy of its lines. A local landing reads, decides and moves under one hold of
   `local.LOCK`: the landing enters the home for that hold and takes no second one. If the home as
   built cannot serve a landing (its lock cannot be the landing's own hold, or it cannot set the
   tree at the head of the branch being landed), the builder keeps `deliver._under_lock`'s lines
   for that one merge, writes no other, and names the statement in its return: it is then a hunk
   of `fix-gate-release`.
3. The round `fix-gate-release`, after `gate-release` and `gate-sweep` have landed, moves `GW` and
   `GR` onto the home.
4. `hub-gates` (5), cut After that round, adds one keyword to the home, `repo=""`, passed to the
   proof, to `set_integration` and to `integration_path`: a named hunk of `G/gatelib.py`,
   additions only. Its users in `GW`, `GR` and `GS`, `G/env.py::_worktree_dir` and
   `GR._review_patch` pass the site's name.
5. `wf-verify`'s H1 adds `GR._review_patch`, which calls `worktrees.integration_path(root)` with
   no `repo`. Once `hub-state` is on the tree that raises `WorktreeError("hub")` at a hub: the
   function returns `""` for it, as for a refusal of git or of the store.

`flags-jobs` writes none of these lines: its rows run inside the gates' jobs, over `scope.tree`.

### 9.5 A stale integration tree is read as current (WC4-5; WM-4)

`RX` P9 and the plans of `wf-maintain` and `wf-verify` order every step that runs the product
after the round's gate job, "in the tree the gate's job makes and resets". That does not hold in
every run. `gate sweep` takes the lock and sets the tree only when a row outside `NO_TREE =
{spec, debt, collect}` is due (`../wave-3/gate-sweep.md` 3.1): with no `commands.audit`, `bench`
or `fidelity` configured and `[flags]` off, no sweep job resets it. A fully served release answer
(`GR._served`) runs no job at all. `env start` runs every subject that is no story's in
`.worktrees/_integration`, refuses only when the tree is absent, and compares its head with
nothing. So `scenario-freshness`, `accessibility` and `design-drift` in `maintain`, and the UI
reviewer and the evaluators of `verify` after a served answer, can measure the commit an earlier
gate left, with no failure anywhere.

WM-4 is therefore not closed on `gate-sweep`'s plan. It is widened to this case and has no owner:
it is in `RESOLUTIONS.md` and in the close's return for the orchestrating session to triage.
Candidates: (a) `gate-sweep`'s next round: the job sets the tree whenever a product sweep is due,
the due list passed by the survey's frame; (b) `survey-build`; (c) G1: `env start` for a subject
that is no story's takes the head the run measured and refuses another.

Until one lands, in the plans: `wf-maintain` names the limit in its 1.3 and writes it into
`SP/workflows/maintain.md`; `wf-verify` names it in D5 and writes it into `SP/workflows/verify.md`.
Not taken from the review: "`scenario-freshness` reports the head it measured beside the gate's
`sha`". No step of either script measures a head: by its method the evaluator returns `head`
empty ("you run no git"), and the scripts read no state. The measurement must come from the tool,
which is what the three candidates are.

### 9.6 Claims on measured findings (WW-1 with WV-1)

Ruled by the orchestrating session, and no question for the user: both are built first. It
measured WV-1 on the top of the stack and wrote two findings into the ledger's sources.

- **ORCH-38** (was WV-1; G6a, G6b, G3). Both gates cut a finding before they store it in the
  round entry and empty `spec_ref` and `repro`; the judge then counts a failed check's finding as
  advisory, so the tool rebuilt a run whose last round failed as converged and clean. The wave
  close is guarded a second time as `survey-build` builds it (the last round passed at the
  integration head). The verify close is not: by that unit's plan (its P2) it is the verdict's
  alone on a route with steps, and the standing's faults are lines of the release packet; its
  first build also held on the standing, and its own review (`WR-survey-build-11`) takes that
  out. So a verify whose last round failed would close on the wrong verdict and open the
  release decision with the failed checks in its packet. The verdict has to be right: the
  round holds, with a test through the real gate job and checkpoint, that such a verify does not
  close. Beside that, `story new-fix --wave` and `--verify`, which take their units from the
  rebuilt verdict's blocking findings, were served no unit for a failed round. Nothing is asked
  of `survey-build` for it (corrected by the orchestrating session after the close, 2026-11-30).
- **ORCH-39** (was WW-1; G3). No record resolved a claim on a finding that a measured check or a
  scenario score raised: only a reviewer's `claim_checks` could, and no reviewer reviews a suite
  failure or a score. Such a finding stayed open to the cap after its fix.

One round on the stack closes both, `fix-measured-verdicts`, cut before `wf-wave` and
`wf-verify`: a gate stores of a failed round's finding what the judge reads; a run whose last
round failed never replays as converged; for a passed round `verdicts._measured_review` adds
`{key, outcome: "resolved"}` for each claim on a measured or holdout finding of the loop that
the round does not raise again, and `not_resolved` for one it raises again.

**Both scripts add the same lines** (`wf-wave` 3.5 and D10; `wf-verify` 3.4 and D9). In
`review(k, claims)`, for a passed round: for each claim whose key was raised in this loop by a
failed gate round (the findings it gave as its pass) or by `holdoutFindings`, `claim_checks`
gains `{key, outcome}`: `resolved` when this round's findings do not hold the key,
`not_resolved` when they do. A claim on a reviewer's finding is left to the reviewers'
`claim_checks`.

**The tests that held "open to the cap" are tests of the rule:** claimed fixed and gone in the
next passed round is resolved; raised again stays open. `wf-wave`: `gl::measured_claims` (was
`gl::holdout_cap`), and `lint::rebuild` with the dumps `holdoutFixed` and `holdoutAgain` (was
`holdoutCap`). `wf-verify`: v13, and s3 with the dumps `holdoutFixed`, `holdoutAgain` and
`measuredFixed` (were `holdoutCap`, `measuredCap`). Each rebuild test holds that the script's
verdict (outcome, reason, passes, head, blocking keys) is the tool's.

### 9.7 The scripts' cross tests on `hub-state` (WC4-7)

Row 6 of 6.1. Each of the four scripts relays the survey's `--repo` refusals as the run's, and is
built beside `hub-state` with stubs. Each unit writes `X/test_hub_state__wf_<name>.py`. It skips,
naming `hub-state` and the promise, until `U/hub_project.py` is on the tree (a hub with the
members `api` and `web`). It then runs, through `bin/vsdd` with a caller marker of
`story_ready.write_caller`, the survey command the script's `survey` step dictates, with
`--json`:

| Script | In a single project | At a hub |
|---|---|---|
| `wave`, `maintain` | `--repo api`: exit 2, `ok` false, M1 in `error` | No `--repo`: exit 2, `ok` false, M3. `--repo api`: accepted; `project_dir` is the member's directory, and for `wave` the `subject` is `W-NN.api` |
| `verify`, `feature` | `--repo api`: exit 2, `ok` false, M1 | `--repo api`: exit 2, `ok` false, M9 |

M1 is `--repo <x>: this project is not a hub`; M3, `survey <wf> at a hub needs --repo <name>
(members: a, b)`; M9, `survey <wf> runs once at the hub: run it without --repo`. Each refused
answer is then given to the script in the harness as its survey's answer, through the form of
its scenario module that lays a file of answers over a scenario (`dump <name> [<file>]` in
`wave`, `verify` and `feature`; `replay` in `maintain`). The run's result is `status:
'blocked'`, its `summary` holds the M-text, `next` is the answer's, and one clerk step ran and
no other. `wf-maintain`'s file also holds 9.2's case.

### 9.8 Handed to wave 5 and later

| Thing | Taker | Where it is written |
|---|---|---|
| The gates at a hub; `P3REQ-05`'s remainder; HS-1, HS-2 | `hub-gates` (5) | 9.1; `hub-gates.md` |
| FJ-7, the per-repository form of the `flags` check (every `SCK` call takes `repo=`; F-USED expects the records whose `repo` is that repository and those a delivered story of it names). Until it is built a hub with flags on passes none of the three gates | `hub-run` (5), by the wave table: G7's hub part, After `hub-gates` and through it `flags-jobs`. `flags-lifecycle` (5) reads `TC`'s readers and is not the taker | `RG4` Q1, section 4; `flags-jobs` 1.3 |
| WV-7: what `GH.joined` must give a release answer (the union of `required`; `needs` true where a member's is; one rotation's `holdout` and batches; `base`; a patch a member, or none); `story deliver`, `vsdd release`, `story new-fix` at a hub (HS-6) | `hub-run` (5) | `hub-gates.md` 1.3; `hub-state` 1.3 |
| Whether `hub-run` or `hub-gates` builds FJ-7 and WV-7's keys | Wave 5's planning: both change files `hub-gates` edits first | `hub-gates.md` 8 |
| `vsdd claim release`, T-HANDOFF, T-MINT, T-SETTLE; the checkpoint's `sync`, `not_pushed`, `uncommitted` (`D33-5`); TC-1 | `team-records` (5) | `team-claims` 1.3, 6 |
| The cleanup story, `flags.removal`'s rule, `merge.flag-<stem>`, the release packet, `report debt`; `lifecycle.cleanup_ready`; FJ-6; a row of `RF.SECTIONS` for the flag lines of the change log | `flags-lifecycle` (5) | `flags-jobs` 1.3, 3.5; `release` 1.3 |
| `release.js`; REL-6 (`workflows/release.md` names `awaiting_merge`) | `wf-release` (5) | `release` 6 |
| O-DRIVER, the nine-leg probe, the tested-through version; the conformance job of `e2e.yml`, a job below the file's marker line; `SM.runner.EVERY_SESSION`; the record of a session the driver ended (`RE` 3.2) | `origin-proof` (5) | `RE` 2, 3.2; `../ORDER.md` 4 |
| `e2e.yml` on `workflow_call` with the secret `ANTHROPIC_API_KEY`; `tier.py` | `release-tools` (5) | `e2e-story` 3.7 |
| REL-5 (`host.release` in `D/host.py`), which ends M-HOST; T-BRANCH, T-DELIVERY, `gate wave`'s `pending`; `D33-27` part 5; TC-2 | `team-delivery` (6). REL-5 rests on a probe of the next round; until it a `pr`-mode release under the default `release.github_release` is refused, as planned | `RG4` section 4; `release` 1.3 |
| `hand_commits`' writer | `hand-commits` (6) | `team-claims` 1.3 |
| The four further shapes of `sample-project.md`; `load`'s `extra` for the proofs' fixtures; the hub through every gate | `proof-drivers` (6) | `e2e-smoke` 1.3 |
| ES-1 (`tools/check.py e2e-smoke`) | `lint-close` (6) | `e2e-smoke` 6 |
| WW-5; WF-1; ORP-6; ES-2, ES-3; FC-2's home in the state API; REL-3, REL-4; WM-6 | `close-out` (6) | The plans' section 6 |
| S3's findings with no unit to come: REL-1, REL-2, WM-2, WM-3, WF-2, WF-3, WF-5, WV-4 | The orchestrating session, with `survey-build`'s rounds or `close-out` | The plans' section 6 |

### 9.9 Texts moved out of the plans, unchanged

Moved at the close to keep each plan under its size; each is part of the plan it came from.

**`origin-refusals`, section 4.**

**Facts about tools.** F1, Python 3.11.7: 3.3's second parse over `subject`, `--run` (required),
`--refreeze`, `--only` printed `refreeze, run, subject` for `S-1 --ru=r-1 --refreeze`, and `run,
subject` for `S-1 --run ""` and for `--run r -- --only`. F2: `import vsdd.rules.gate_guard` after
`vsdd.cli.dispatch` took 52 to 63 ms. F3: platform items 56, 61, 68, 106.

**`team-claims`, section 4.**

**Facts about tools** (git 2.50.1, in `mktemp -d`, `GIT_CONFIG_GLOBAL=/dev/null`).
- F1. A commit C built on `R0` with a temporary index (`read-tree`, `update-index --add
  --cacheinfo` or `--force-remove`, `write-tree`, `commit-tree`) changes the claim path alone
  and leaves the mount's `git status` empty; `push --porcelain
  --force-with-lease=refs/heads/F:<R0> shared <C>:refs/heads/F` prints `Done`.
- F2. `merge --ff-only C` over an untracked file of the claim's name and content exits 1, the
  head unchanged; with the file absent, 0.
- F3. `cat-file -e R0:<absent path>` exits 128, as a broken object does: absence is read from
  `ls-tree -r -z --name-only <rev> -- cycles`. `rev-list --count <base>..refs/heads/<branch>`
  prints `0`, then `1` after a commit; an absent branch, and `commit-tree` without an identity,
  exit 128. The sandbox: item 41.

**`wf-wave`, section 4.**

**Facts about tools.** Item 102: a `parallel()` takes thunks, `min(16, CPUs - 2)` at once. `UT` 1
refuses `require`, `process`, `fetch` or `module` before a `.` or `(` in the hand-written part,
comments and strings included (`RW` P11), and a declaration of a prelude name. `HM` records a
child's `phase()` titles as the parent's, which `UT` 2 holds to the parent's `meta`. `UT` 6 and 10
want a step that is not the clerk's; under their stubs the gate never passes.

**`wf-verify`, section 3: the messages.**

**Messages.** M1: `NOT_ON_PATH_SUMMARY`. M2: "Verify converged in this run, but the checkpoint answered
"<status>": it is not closed." M3, M4: "The survey's answer is unusable:
<why>."; "The release gate's answer is unusable: <why>." M5: "The release gate named no diff patch
for <sha12>: the delta cannot be reviewed without it." M6: "Round <k> left <n> finding(s) open and
no fix story was written for them<: error>." M7: "verify reads only=<checks>, cycle=<id> and
repo=<name>: <what is wrong>." M8: "<n> of <m> open stories were delivered; not delivered: <ids>.";
in a fix round, "A fix round did not fit in this run." M9: "The head is still <sha12> after the
fix round of round <k>." M10: "Measured only: <name> <passed, failed or its error>; ... No review
ran." M11: "The release gate answered for a hub: verify there is not built." None names a
command.

**`wf-verify`, section 6: three findings it writes.**

  - **WV-3** (G6b). `_finish` draws the rotation on every route, and `_covered_by_scores` reads
    `wave` steps under the cycle id: every passed round asks every batch.
  - **WV-4** (S3, G3). `config.frame.subsystems`, and a pass that counts each record of a method.
  - **WV-6** (B6). `step_name_problems` reads nothing declared outside `converge(`.

**`wf-maintain`, section 4.**

**Facts about tools.** F1: `step()` never returns `null`; `HM`'s `parallel()` turns a throwing
thunk into `null`, as the platform's, which queues thunks past fourteen (item 102). F2: u6 wants
a step that is not the clerk's and the data fields in each method's Result, where they are. F3:
`decision_open` replaces its id's record;
`accepted_records` reads `spec` decisions only. F4: `checkpoint_decide` empties `ctx.opened`;
rows after one step run in module-name order. F5: `env start --subject maintain` runs in
`.worktrees/_integration` and refuses when it is absent. F6:
u1 refuses `require`, `process`, `fetch` or `module` before `.` or `(` anywhere in the body,
comments too.

**`wf-maintain`, section 7: worked by hand.**

**Worked: which sweeps run.** Nine due, none asked: nine. `sweeps=docs-drift`:
that step alone, no relay. `sweeps=dependency-triage`: the relay, then triage only when
`audit.passed` is false; `audit` in `metrics.skipped`: `skipped`, with its reason; `passed` true:
in neither list. `collect.passed` true with `files` `[]`: no signals step; one file: one.
`sweeps=accessibility`: the relay, then that step; the relay `ok` false: `unfinished`,
`unmeasured`. `sweeps=risks-and-assumptions`: the relay beside that step.
**Worked: due.** No scenario; one `retired`; one `active`: not, not, due. 13 active,
`holdout.batch` 12: two batches. `maintain.sweeps = ["docs-drift", "nosuch"]`: one sweep; eight
skipped as `not in maintain.sweeps`; `nosuch` as `not a sweep`.

**`wf-feature`, section 4.**

**Facts about tools.** Item 102: `parallel()` takes thunks. Items 37, 103: an open object carries
keys its schema does not name; each read of `config.frame` is typed. Universal test 1:
no string or comment of `FJ` puts `.` or `(` after `module`, `process`, `require` or `fetch`.

**`wf-feature`, section 6: the findings it writes.**

- WF-1 (B4a, B5; `close-out`): the specification's check and review stand in two scripts;
  `route-data` is no prelude literal (`tools/build.py`: `NON_PRELUDE_SCHEMAS` to `LITERAL_NAMES`,
  `S_ROUTE`), so `FJ` types `ROUTE`.
- WF-2 (G5, S3): a standard route that changes no specification file cannot close: `gate spec`
  answers "nothing to check" and does not pass.
- WF-3 (S3): `FR/feature.py::units` lists delivered stories, descopes and settles none; with
  `--amend`, `config.frame.request` is the cycle's own request (wanted: `requests`, the ids).
- WF-4 (G5, S2c): `gate_spec.items` names the whole specification in a `feature` run; "in delta
  scope" would be the delta's files.
- WF-5 (S3): the `feature` close reads no verdict of the subject `scenarios` (`RS` P9 a: `spec`
  alone): a scenario loop that stops shows in the result's `summary`, not in the packet.
