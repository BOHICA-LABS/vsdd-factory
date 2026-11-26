# Wave 2: units, the fence, seam 2, the needs and the findings

The second wave of `../ORDER.md`, in the detail its builders and its landings need. Started by the
orchestrating session on 2026-11-26 for the planners; rewritten at the planning close of wave 2 (the
same day, trunk `4ee27b22` on `77ed400f`) from the twenty-eight plans, the five group reviews and
`REVIEW-cross-groups.md`. One line per finding is in `RESOLUTIONS.md`, with the lists the
orchestrating session acts on: what is its own to do, the spec pass, the probes owed (round 9) and
the questions for the user. Paths are abbreviated as in `../ORDER.md` (`SP` = `rewrite/spec`; `X` =
`T/cross`; `AF` = `T/lint/test_agent_files.py`); `paths.txt` has them in full and is the one home of
who owns what. Where a group's record (`RESOLUTIONS-<group>.md`; the plans cite them as `RS`, `RR`,
`RG`, `RA`, `RT`) and this file differ, this file holds. Where a plan cites "`ORDER.md` 1", "3",
"6.1", "6.2", "7", "8" or "9" for the story-path rule, seam 2, a promise, a row, a rule of the
wave, the stack or a handed finding, it means this file; the master is `../ORDER.md`. A plan
that had no room for the full text of a late addition cites it here, and a builder reads this file
with its plan.

**The base.** Every plan was written against trunk `f8db295b` with seam 1 (`49c010cb`). Since then
step 6 of the slice is built and committed (`4ee27b22`): `WF/story.js`, the relay string of
`workflow-lib/prelude.js` with the restamped toys, `TW/story.test.mjs` and `story_scenario.mjs`,
`T/lint/test_story_workflow.py`, `E/` (the story-ready fixture, its loader, the driver and its
checks), `U/test_e2e_*.py` with their fixtures, and `spikes.per_step` and `per_run` accepting 0 in
`V/config.py` (`INT0`). `TW/toys/toy-steps.js` is gone. Where a plan's base line says `f8db295b`,
read `4ee27b22`; the plans that named one of these files as absent or uncommitted are corrected.

## 1. The fence and the story-path rule

**The fence.** Step 6 and the first real run own these, and no wave 2 unit writes them: the
hand-written `workflow-lib/prelude.js`, `TW/`, `WF/`, `E/`, `U/story_ready.py`, the `spikes` rows
of `V/config.py`. A unit that needs a fenced file changed stops and reports; the file's owner
makes the change (`../ORCHESTRATION.md` 6.2). Two changes of this kind are already decided
(`RESOLUTIONS.md`, "For the orchestrating session"): the method name in `TW/toys/toy-build.js`,
and, only if the probe of `D36-16` answers "differ", the four non-ASCII places of the prelude.

**The first real run** (the cheap tier; started 2026-11-26 13:29) has not passed. Five units wait
for it and for its fix round on the trunk, whatever else is ready: `rules-order`, `jobs-rest`,
`origin-manifest`, `verdicts-rest` and `survey-story`. Each rewrites story-path code or builds on
a file of step 6; its plan says so and is corrected after the run. No agent unit goes on the stack
before that fix round either (section 8).

**The story-path rule, one form for every unit.** Story-path code is what the story run uses: the
survey, the checkpoint, the record stores, the story gates, jobs and `env`, `D/`, the hook core,
the three built rules, the launcher, `WF/story.js`. Before the first real run has passed, a unit
may add functions, modules, rows and branches to it, and give a function a keyword whose default
is today's behaviour. A statement of it that changes is listed here by file and statement, and is
accepted when the story-path test named beside it, which passes at the base, passes unchanged on
the unit. Any other rewrite waits for the run. The stack is still run through the story run from
its top before it lands (`../ORCHESTRATION.md` 5.3).

| Unit | File: the statement that changes | Held by, unchanged |
|---|---|---|
| `hook-core` | `H/emit.py`: the call in `finish` (it passes `more` and `subject`). `V/events.py`: `EventLog.read` (`errors="replace"`, an `OSError` guard, objects only). `H/main.py`: `events_dir_of = _events.events_dir_of`. `H/caller.py`: `MARKER_SCHEMA`. `H/model.py`: the body of `Ctx.new_content` | `TH/test_{merge_guard,tests_first,step_results,rule_tables,runner,emit,ctx}.py`, `U/test_events.py`, and `T/lint/test_hooks_wiring.py` but for the one name the unit adds |
| `status` | `H/liveness.py::_release`: the call of `lock_release` gains `reason=` | `TH/test_liveness.py` |
| `survey-plan` | `S/route.py`, R1: the `_request_queued` guard becomes `routes.before_rows(root, config)`, `None` for a story-ready project | The story cases of `U/test_route.py`; the unit edits only `test_unbuilt_state_is_loud` |
| seam 2 | `S/gate_evidence.py::evidence_write`: `gate not in ("red", "green", "demo", "review")` becomes `gate not in GATES` | `U/test_state_gate_evidence.py`, `TH/test_step_results.py` |

Added lines that are no changed statement, accepted as such: `baseline` in `G/{gatelib,gate_red,
gate_demo}.py` (insertions h1 to h5, `measure(..., at="")`; guard `grn::no_baseline_unchanged` and
the unedited `U/test_gate_*.py`); `delivery-pr` in `D/{deliver,checks,cmd_story_deliver}.py` (a
`pr` branch, keywords with today's default; two tests of the `pr` refusal in
`U/test_delivery_checks.py` change, because `pr` is now built); `status` in `S/{runs,locks,
steps}.py` and `P/py/{find-root,launch}.sh` (keywords, branches, one `elif`); `spike-bounds` in
`H/paths.py` (two functions, one branch whose answer differs only for the spike row);
`flags-core`, `artifacts-rule`, `team-core`, `importer` in the files `paths.txt` names. A reviewer
who finds a changed statement that is not in the table reports it as a finding against this file.

**Sanctioned edits in a fenced or foreign test file** are `hunk` lines of `paths.txt`, each with
its reason in the unit's plan, section 2: `delivery-pr` (`U/test_delivery_checks.py`), `jobs-rest`
(`U/test_env.py`, `U/test_cmd_env.py`), `verdicts-rest` (`U/test_state_steps.py`,
`U/test_verdicts.py`), `rules-order` (the tests of the three built rules and of `write-scopes`),
`rules-secrets` (`auto-allow`'s case table and inputs test), `spike-bounds` (`walls-read`'s T21),
`survey-plan` and `survey-story` (four and three existing survey and route tests), seam 2 (one test
of `T/lint/test_build.py`).

## 2. The units

Twenty-nine units: the twenty-eight of `../ORDER.md` and `survey-story`, the story-path part cut
out of `survey-plan` (`RESOLUTIONS-state.md` 4). "After" names what must be on the stack before
the unit is cut; seam 2 is below every unit but `delivery-pr`. A plan stays written against a
wave 1 unit's promise; the orchestrating session corrects it for what that unit built when it
cuts the wave 2 unit.

| Key | Packages | Builds | Owns (in full: `paths.txt`) | After (wave 1; inside the wave) |
|---|---|---|---|---|
| `survey-plan` | S3, S4 | The frame and its three row tables; survey and checkpoint of `spec`, `plan`, `feature`, `discover`, `ingest`, `spike`; `checkpoint brief`; route rows 4, 6 to 9, 11 and the stale row; request queueing; the notification; the plan fixture | `S/surveys/`, `S/cmd_checkpoint_brief.py`; hunks in the built survey, checkpoint, route | `cycles`, `records-locks`, `catalogue`, `registers-ideas`; - |
| `survey-story` | S3, S4 | `amend` and `open-spike` settled, the story held; the stale specification opened again by `survey story`; the story checkpoint's push; route rows 10, 12, 14's clause, the spike line; two rows of `status`'s table (`spec_stale`; HC-3) | `S/surveys/push_rows.py`, `S/status_{spec_stale,rule_errors}.py`; hunks in `S/{decisions,survey,checkpoint,route}.py` | The first real run; `survey-plan`, `status`, `hook-core` |
| `status` | S2c, S2a, S2b, H9 | The status object and briefing; `vsdd status` and `--fix`; the section table; `session-briefing`; `vsdd note`; `vsdd driver`; three schemas; the unmounted line; the refusal that names a `/clear`; the push's one fault handler (section 9) | `S/status_{report,checks,fix}.py`, `S/{notes,driver}.py`, their commands, `R/session_briefing.py`, `S/surveys/row_push_record.py` | Both registers, `session-rules`, `cycles`, `records-locks`, `catalogue`, `init-detect`; `team-core`, `survey-plan` |
| `config-set` | S1 | `config set`; the configuration schema with every section; the key-table findings | `V/config.py`, `V/config_edit.py`, `S/cmd_config_set.py`, `C/dispatch.py`, the schema | `catalogue`; - |
| `importer` | S5 | All but the feature fixture | `S/imports/`, `S/cmd_import.py` | `catalogue`, `cycles`, `init-detect`, `records-locks`; `baseline`, `flags-core` |
| `schemas` | C1 | Seven schemas with fixtures; two members of `survey.config` typed; `ref` and `proven` declared (section 9); C1's findings | Those files | -; - |
| `team-core` | M6 | The `[team]` loader row; the clone record; `remotes.branch_remote`; `detect` and `init` under any remote; T-JOIN; the preflight | `S/{clone,remotes,preflight}.py`; hunks in `S/{mount,cmd_init,commits}.py` | `init-detect`, `records-locks`; - |
| `flags-core` | F1 | `[flags]` keys; the scanner; the `flag` kind; the story keys | `V/flags/`, `P/templates/flag.md`; rows and named hunks | `catalogue`, `records-locks`; `config-set`, `artifacts-rule` |
| `hook-core` | H1 | The configuration fingerprint; the typed-command event; `Ctx.new_content`; the spike carrier; secret values masked in events; the homes of 3.6 | The hook core, `H/{fingerprint,caller,policy}.py`; a hunk in `V/events.py` | `session-rules`; - |
| `artifacts-rule` | H4, S1 | The rule `artifacts`; `H/edits.py`; the lock check of `validate` | `R/artifacts.py`, `H/edits.py`, `S/artifact_lock.py`, `S/cmd_validate.py` | `catalogue`, `records-locks`, `walls-write`; - |
| `spike-bounds` | H8, C2 | The rule `spike-bounds`; the admission store; `own-worktree` for a runner's worktrees | `R/spike_bounds.py`, `H/admissions.py`; hunks in `H/paths.py`, `R/read_walls.py` | `registers-spikes`, `walls-read`, `walls-write`, `gate-guard`, `session-rules`; - |
| `rules-secrets` | H2 | The rule `secrets`; `H/webcalls.py`; `auto-allow`'s web and loopback rows | `R/secrets.py`, `H/webcalls.py`; hunks in `R/auto_allow.py` and its tests | `walls-read`, `auto-allow`; - |
| `rules-order` | H5, H7 | `H/gitcmd.py`; `Segment.inner`; H5's findings; hotfix branches; `@method` grants; the rule `decisions`; walled findings in `step-results`; the handed findings of section 9 | The three built rules, `R/decisions.py`, `H/{shell,writes,gitcmd}.py`, `V/grounding.py` | The first real run; `walls-write`, `session-rules`; `hook-core` |
| `gate-plan` | G5 | `gate spec`, `gate plan`, `plan schedule`, `feature route` | `G/{planlib,gate_spec,gate_plan,schedule,feature_route}.py` and commands | `catalogue`, `cycles`; - |
| `baseline` | G7, G2 | `gate ingest`; the baseline record and its pages; the comparison in the story gates; the flaky rerun; red at a recorded commit | `G/{baseline,gate_ingest,gatelib,gate_red,gate_demo}.py` and command | -; - |
| `gate-wave` | G6a | `gate wave` as one job with its check table | `G/{gate_wave,treejob,treejob_lanes,fixstories}.py` and command | `catalogue`; - |
| `wave-checks` | G6a | Mutation, clone fidelity, the UI check: three rows | `G/checks/` | -; `gate-wave` |
| `delivery-pr` | G4a | `pr` mode behind one host module; the `gh` double | `D/{host,remote,pr}.py`, `T/doubles/`; additions in `D/{deliver,checks,cmd_story_deliver}.py` | -; - |
| `verdicts-rest` | G3 | `review show`, `review prepare`; the other four perimeters; holdout findings; walled findings; the evaluation file; the red lookup by patch id | `S/{evaluations,cmd_review,verdicts,convergence,steps,gate_evidence}.py`, `T/conformance/` | The first real run; `records-locks`; - |
| `jobs-rest` | G1 | `env start` as one loop; the readiness look; the log cap; the kill at a deadline (`ORCH-12`); two schemas; `doctor`'s `machine.curl` row | `G/{jobs,job_worker,env,cmd_env}.py`, `V/doctor/checks_jobs.py` | The first real run; -; `doctor` |
| `doctor` | T1 | `vsdd doctor` as a table of checks; the branch-protection lines; the shim | `C/cmd_doctor.py`, `V/doctor/` but two modules; hunks in `D/host.py` and the double | `session-rules`, `init-detect`, `export`; `team-core`, `delivery-pr` |
| `lint` | B6, B0, B1, B2 | The ten lint checks not built; `check.py [static \| e2e-smoke]`; ruff; the foundation findings | `T/lint/` but the lints other units own; `tools/check.py` but its schema lists | `catalogue`, `gate-guard`, `ci`, `observe`, `preview`, `export`; - |
| `origin-manifest` | P1 | The probe of `D36-16`, unless round 9 ran it; the workflow manifest as the seventh product of `tools/build.py`; O-INSTALL's row in `doctor`'s table | `H/workflow_manifest.py`, `H/workflow-scripts.toml`, `V/doctor/checks_origin.py`, `next/.gitattributes` | The first real run; -; `doctor` |
| `agents-product` | A2a | product-owner, ux-designer; eleven methods | Their files in `P/agents/`, `P/methods/` | `catalogue`, `export`, `gate-guard`; `gate-plan` |
| `agents-analysis` | A3 | codebase-analyzer, researcher, spike-runner; eleven methods | The same | `registers-spikes`, `catalogue`, `walls-write`, `gate-guard`; - |
| `agents-architect` | A2b | story-writer; fourteen methods; the architect's file grown | The same | `catalogue`, `gate-guard`, `walls-write`, `walls-read`; `gate-plan`, `agents-product`, `agents-builders`, `agents-support` |
| `agents-builders` | A4 | Ten methods of test-writer, implementer, verifier | The same | -; - |
| `agents-support` | A5, A1 | Six methods of devops and technical-writer; the frame's findings | The same | `export`; - |
| `agents-reviewers` | A6a, A6b | code-reviewer, holdout-evaluator, scenario-reviewer, ui-reviewer; ten methods; the adversary's and the security-reviewer's other methods | The same | -; `agents-product` |

## 3. Seam 2

One `widen-fix-open` run in the worktree `seam-2`, cut from the stack's top (trunk `4ee27b22` with
seam 1 and whatever of wave 1 is stacked). It waits for no wave 1 unit. It stands below every unit
of the wave that adds a schema (`status`, `config-set`, `team-core`, `schemas`, `hook-core`,
`spike-bounds`, `gate-plan`, `baseline`, `verdicts-rest`, `jobs-rest`), below `gate-wave` (item 4),
below the six agent units (item 5), and in the After lists of `lint` and `origin-manifest`. Its
own check must be green: `tools/build.py --check`, `tools/check.py`, the suite with
`--ignore-glob='tests/cross/*'`. Items 1 to 6; nothing else in the named files changes.

1. **The build's name sets.** In `next/tools/build.py`, `LITERAL_NAMES` gains seven entries, the
   literal names of `schemas` 3.1: `"delta-data.schema.json": "S_DELTA_DATA"`,
   `"outline-data.schema.json": "S_OUTLINE_DATA"`, `"module-map-data.schema.json":
   "S_MODULE_MAP_DATA"`, `"score-data.schema.json": "S_SCORE_DATA"`, `"sweep-data.schema.json":
   "S_SWEEP_DATA"`, `"release-result.schema.json": "S_RELEASE"`, `"repos-split-result.schema.json":
   "S_REPOS_SPLIT"`. `NON_PRELUDE_SCHEMAS` gains fourteen, each `<name>.schema.json`: `baseline`,
   `clone`, `config`, `config-fingerprint`, `driver-flag`, `env-result`, `holdout-evaluation`,
   `job-record`, `notes`, `route-data`, `spike-admission`, `status`, `work-claim`,
   `workflow-launch`. `_mapping_problems` becomes one-sided: a mapped name with no shipped file is
   no problem; a shipped file in neither set is one, as now; a name in both sets is one.
   `_generate_schemas` already skips an unshipped name. In `T/lint/test_build.py`,
   `test_mapping_without_a_shipped_file_is_an_error` becomes its opposite (a mapped, unshipped
   name gives no problem and the build stays clean) and gains a case for a name in both sets.
   Test, a new `T/lint/test_seam_2_schema_names.py`: the two sets are disjoint and their union is
   `check.DESIGN_SCHEMAS` (item 2); on a copy of the plugin's `schemas/` with a stray
   `x.schema.json`, `_mapping_problems` names it; with only the 30 shipped files there, it is
   empty. Break: drop `workflow-launch`; make `_mapping_problems` two-sided again.

2. **The check's one list.** In `next/tools/check.py`, `DESIGN_SCHEMAS`, a `frozenset` of the 51
   file names: the 30 shipped today and the 21 of item 1. `schemas_are_the_single_source` holds
   `shipped <= DESIGN_SCHEMAS` in place of `shipped == required`, naming each extra; a listed name
   not yet shipped is no problem; its docstring says so. The rest of the check is unchanged. One
   test in the file of item 1 holds `DESIGN_SCHEMAS` to the file names of `rewrite/spec/schemas/`,
   and joins `ci`'s list CI-F2 of tests that read the spec; no shipped code reads `rewrite/`.
   Break: a stray schema in a copy passes the check.

3. **The relayed outputs.** In `relayed_outputs_require_every_property`, the tuple gains
   `"release-result"` and `"repos-split-result"`, and a relayed name with no shipped file is
   skipped: on this seam's tree both are unshipped, and the check must pass there. Test: a copy
   that ships `release-result` with a property missing from `required` fails the check; a copy
   without the file passes. Break: drop the skip.

4. **The public gate list.** In `S/gate_evidence.py`, after `_LOOKUPS`: `GATES: tuple[str, ...] =
   ("red", "green", "demo", "spec", "plan", "wave", "release", "ingest", "contracts",
   "integration", "sweep", "review", "route")`. In `evidence_write` the condition `gate not in
   ("red", "green", "demo", "review")` becomes `gate not in GATES`, raising the same
   `StoreRefused("schema_invalid", ...)`: the one changed statement of story-path code (section 1).
   `_LOOKUPS` and `evidence()` are unchanged. In `P/schemas/evidence-record.schema.json` the
   description of `gate` becomes "A name of gate_evidence.GATES: red, green, demo, spec, plan,
   wave, release, ingest, contracts, integration, sweep, review or route." (its spec twin is in
   the spec pass). Test, a new `U/test_seam_2_gate_list.py` on `U/state_fixtures.py`: each name
   of `GATES` writes a record (subject `S-1.01`, a 40-hex `sha`) that `evidence_read` returns;
   `"nope"` and `""` are refused `schema_invalid` and nothing is written; `evidence(project,
   "spec", "S-1.01")` still raises `gate_lookup_not_built`. Break: drop `"route"`; accept any
   non-empty string. `verdicts-rest`, the file's owner this wave, keeps `GATES` as it finds it.

5. **The agent tables of `AF`,** as `RESOLUTIONS-agents.md` SA gives them, built on the `AF` the
   base holds (the first real run's fix round adds `VSDD_NOT_ON_PATH_RULE` and its test there:
   both stay).
   (a) `AGENT_METHODS: dict[str, list[str]]` is `SP/tables/methods.toml` inverted: twenty agents
   (`clerk` with `[]`), 77 methods, compared as sets.
   (b) The file checks are one-sided and replace the exact-set test
   (`test_ten_agent_files_and_fifteen_methods_exist`) and the exact comparison in
   `agent_file_problems`: every agent file on disk has a row; every method file on disk is in a
   row; an agent file's listed methods are a subset of its row, and the clerk lists none; every
   listed method has a file; a row, or a method of a row, with no file yet is no problem.
   (c) `AGENT_TOOL_SETS` holds the twenty rows of `SP/topics/tool-sets.md` ("Who gets what") by
   set name; `VSDD` expands to `Bash`, `DEEP` to its seven tools in both spellings (`MCP_DEEP`), a
   name that is no set (`Read`, the holdout-evaluator's) stands as itself; an agent with no row is
   a problem naming it, never a `KeyError`.
   (d) `listed_methods` reads `` `([a-z0-9-]+)` `` (today's pattern drops `e2e-tests`).
   (e) `ID_FORM: dict[str, str]`: `path` for product-owner, architect, ux-designer, story-writer,
   codebase-analyzer, spike-runner, test-writer, implementer, verifier, demo-recorder,
   technical-writer, devops, ui-reviewer; `glob` for adversary, security-reviewer; `none` for
   researcher, code-reviewer, scenario-reviewer, holdout-evaluator. A tie test holds it to its
   sources: `path` exactly when the agent's sets hold SHELL or VSDD and its wall row holds the
   `read` group (no `vsdd` key, or one naming `read`); `glob` only when it has no Bash and its
   `read_deny` names none of `spec-product`, `spec-arch`, `spec-ux`; the researcher is the one row
   set by hand. `method_file_problems` holds a method to its owners' forms: `ID_PATH_SENTENCE`
   when an owner is `path`, `GLOB_SENTENCE` when an owner is `glob`, neither when no owner has
   that form, and `BLOCKED_SENTENCE` in `## Inputs` when every owner is `none`.
   (f) The stop sentence: `M4_REVIEWER_STOP_SENTENCE` when every owner is of the reviewer tier,
   `SPIKE_STOP_SENTENCE` for `spike`, `M4_STOP_SENTENCE` for every other; `REVIEWER_METHODS`
   stays as a name.
   (g) New public names: `section(text, heading) -> str` (today's `_section`); `ID_FORM`;
   `MCP_DEEP`; `PLUGIN_DIR_PHRASE = "in the plugin directory (the parent of this file's `methods`
   folder)"`; `SPIKE_STOP_SENTENCE = "A stop is a finding: `inconclusive` when the time box ended
   or nothing settled the question, `refused` when the tool refused; never `needs_spike`."`
   (h) Kept as built: `agent_file_problems(agents, methods, listed_by=None)`,
   `method_file_problems(methods)`, `word_problems(paths)`, `subcommand_problems(paths)`,
   `METHOD_HEADINGS`, `TOOL_SETS`, `MCP_DOCS`, `MCP_LOOKUP`, `MCP_BROWSER`, `STORYBOOK`,
   `JOB_GATE_NAMES`, every sentence constant, and `METHOD_GATE`, `METHOD_DATA`, `BUILDER_METHODS`,
   `COMMITTING_METHODS` with their present rows.
   Tests, in a new class of `AF`: the worked cases of SA-i, one per form and stop
   (`review-story-diff`: `glob`, reviewer stop; `research`: `none`; `holdout-eval`: `none` though
   its agent has Bash, reviewer stop; `arbitrate`: `path`; `score-ideas`: `path` and `glob`;
   `spike`: the spike stop), each passing on a fixture text and failing with the one sentence
   removed; a fixture agent file with no row reported by name. Break, one for each of (a) to (f).
   The ten agent files and fifteen methods at the trunk pass unchanged. `lint` then edits only E1
   and E2 of this file; no agent unit edits it.

6. **The gates group's corpus entries,** appended to `TH/cases/ordinary-commands.toml` in seam
   1's form, each `where = "root"`, with the literal run id `r-1`: `seam-2-1` `vsdd gate spec
   --only architecture` (`vsdd-factory:architect`); `seam-2-2` `vsdd plan schedule --run r-1
   --wait 540` (`vsdd-factory:clerk`); `seam-2-3` `vsdd gate plan --story S-1.02 --run r-1`
   (`vsdd-factory:story-writer`); `seam-2-4` `vsdd feature route --run r-1 --delta-file
   {tmp}/delta.json --wait 540` (`vsdd-factory:architect`); `seam-2-5` `vsdd gate wave --wave W-01
   --run r-1 --settle --wait 540 --json` (`vsdd-factory:clerk`); `seam-2-6` `vsdd gate ingest
   --run r-1 --wait 540` (`vsdd-factory:clerk`); `seam-2-7` `vsdd review show S-9.01` (`""`);
   `seam-2-8` `vsdd review prepare code S-9.01` (`""`). `TH/test_ordinary_commands.py` runs them
   unchanged; an entry the base blocks is reported with its tag, not added.

Not seam 2's: the line of `toy-build.js` (the fence's owner), the per-method rows of the 62 new
methods (they stay in the agent units' own lints until `lint-close`), the corpus entries other
units add (section 6.2, R4).

## 4. Planning groups

| Group | Units | Its record |
|---|---|---|
| State | `survey-plan`, `status`, `config-set`, `importer`, `schemas`, `team-core`, `flags-core`; `survey-story` by the close | `REVIEW-state.md`, `RESOLUTIONS-state.md` (`RS`) |
| Rules | `hook-core`, `rules-order`, `artifacts-rule`, `spike-bounds`, `rules-secrets` | `REVIEW-rules.md`, `RESOLUTIONS-rules.md` (`RR`) |
| Gates | `gate-plan`, `baseline`, `gate-wave`, `wave-checks`, `delivery-pr`, `verdicts-rest`, `jobs-rest` | `REVIEW-gates.md`, `RESOLUTIONS-gates.md` (`RG`) |
| Agents | `agents-product`, `agents-analysis`, `agents-architect`, `agents-builders`, `agents-support`, `agents-reviewers` | `REVIEW-agents.md`, `RESOLUTIONS-agents.md` (`RA`) |
| Tools | `doctor`, `lint`, `origin-manifest` | `REVIEW-tools.md`, `RESOLUTIONS-tools.md` (`RT`) |

Across the groups: `REVIEW-cross-groups.md`, `RESOLUTIONS.md`.

## 5. Findings: one unit each

A unit's ledger findings are its entries of `rewrite/findings/triage/widen-wave2.json`; a plan's
section 6 takes them from there. The file holds one unit an id; where a finding is built in parts
by two units, the second records its part in its own outcome file. Changed at the close, for the
orchestrating session to write into the triage file:

| Finding | Unit in the triage | Also |
|---|---|---|
| `D33-1` | `team-core` (part 1) | `config-set` records parts 2 to 4 |
| `D36-14` | `origin-manifest` (was `doctor`) | `doctor` writes no outcome: it builds the table the row stands in |
| `P3BLD-24` | `agents-product`, partial (the A2a citation) | The brief edits stay the orchestrating session's |
| `S5P-N7` | `agents-analysis`, partial (A3) | `spike-bounds` records H8; the remainder is `story-rest` (3) and E2 |
| `S4R-delivery-C2-1` | `delivery-pr`, `left-for-builder` for `close-out` after the first real run | - |
| `PR4-2` | `jobs-rest` | Its part 3 is built by `agents-support` (`probes-4-apply-C2-3`, `L::rerun`) |
| `P3OPS-14`, `P3OPS-10`, `CL-R2` | `survey-plan` | `survey-story` records `P3OPS-14` parts 1 to 3, `P3OPS-10` parts 2 (the story) and 3, `CL-R2` part 3 |
| `ORCH-12` | `jobs-rest` | - |
| `WR-records-locks-6`, `-7`, `-C2-1` | `status` | When `records-locks`' record enters the ledger |
| `WB-records-locks-1` | `schemas` | The same |
| `WR-walls-write-11`, `WR-walls-write-F2-2` (`WW-6`), `WB-walls-write-2` | `rules-order` | When `walls-write`'s record enters the ledger |

Findings of wave 1 units that have no ledger id yet are cited by the labels of
`../wave-1/ORDER.md` 9: `RI-2` (`survey-plan`); `GG-3`, `OBS-5`, `CI-F1`, `CI-F2`, `CI-F4`
(`lint`); `XF2` (`doctor`: T1's Node line; `lint`: B0's sentence); `OBS-1` to `OBS-3`, `GG-5`,
`XF6`, `F2`, `F3` (`hook-core`); `WSR-3`, `WW-3`, `F1` (`rules-order`). Findings the wave's plans
write and another unit of the wave takes: HC-3 (`hook-core` writes it; `survey-story` builds it);
JR-4 (`jobs-rest` writes and builds it, section 6.2 R-CURL).

## 6. Needs inside the wave

Units built at the same time cannot see each other's code (`../ORDER.md` 6). Every need below is
stated in the consumer's plan and in the provider's; where the words differ, these hold. The
consumer codes against the signature, stands it in only in its own tests, imports the provider
inside the function that calls it, and writes the cross test.

### 6.1 Promises

| # | Provider | Consumer | The promise | Cross test (the consumer writes it) |
|---|---|---|---|---|
| P1 | seam 2 | every gate unit | `gate_evidence.GATES` (section 3, item 4); `evidence_write` refuses a gate not in it | seam 2's own test |
| P2 | `gate-plan` | `survey-plan` | `register_gate("spec", fn)` and `("plan", fn)`, called `fn(root, subject, run, wait=, retry=)`, the subject ignored, the answer and the record under `spec` and `plan`. The survey and the checkpoint call `registered_gate(g)(root, FR.GATE_SUBJECTS[g], run, wait=, retry=)` with `GATE_SUBJECTS = {"spec": "spec", "plan": "plan", "ingest": ""}` and read `ok`, `passed`, `state`, `error`, `metrics`, never `subject`. A measured `plan` answer has `metrics.estimate = {stories: int, waves: int, agents: int}`. `plan schedule` writes `waves` into `closure(cycle, "plan", "")`, only when the gate passes. `feature route --run <id>` (a `feature` run: subject `""`, `request` the `CR` id) writes `cycle.json.route`, the key `delta` of `closure(cycle, "feature", "")`, and `run_set(amendment=True)` on `standard`. `gate plan --story <id> --run <id>` admits through `admission.admit`. The checkpoint, not a gate, drops the evidence at a unit's close | `X/test_gate_plan__survey_plan.py` |
| P3 | `survey-plan` | `gate-plan`, `schemas` | `S/surveys/feature.py`: `INTENTS = ("feature", "enhancement", "bug-fix", "deprecation", "port")`, `SEVERITIES = ("critical", "high", "medium", "low")`, the one home of both; `delta-data`'s `intent` enum equals the first, its `severity` enum the second and `""`; `gate-plan` checks a delta file's `intent` and `severity` against them. `S/surveys/plan.py`: `plan_scope(root, cycle) -> str`, `delta` with a baseline or a plan closed before, else `full`. `plan_ready` is `survey-plan`'s own and is promised to nobody | In `X/test_gate_plan__survey_plan.py`; `X/test_schemas__gate_plan.py` |
| P4 | `baseline` | `survey-plan` | `BL.read(project, name) -> Baseline \| None` (`None`: no closure, or `baseline` absent or `{}`), raising `BaselineError`. `register_gate("ingest", fn)`, called under `""`; it answers and records its evidence under `ingest`, which the `ingest` checkpoint drops. A page is `closure(_standing, "baseline-page", "<name>-<part>-<NNN>")` with `state: "baseline-page"`: a lister of standing closures skips it by that state. Nothing of wave 2 calls `take_job` | `X/test_baseline__survey_plan.py` |
| P5 | `baseline` | `importer` (After) | `BL.create(project, name, *, head, release_tag="", contracts=(), replace=False) -> dict`, called `BL.create(W, "import", head=<the integration branch's commit>, release_tag=<the tag or "">, contracts=<the ids imported as draft>)` on a workspace `W` that holds `.factory/` with its `factory.toml` and no git repository: `create` and `read` run no git. It alone writes the closure's `baseline`, every part `none`, and pages the ids (400 a page; a closure holds 16,000 bytes). `BL.read(root, "import")` gives them back as `.contracts` (a `frozenset`). The importer's `closure_update` sets `state`, `closed` and `proven` and no key `contracts` | `X/test_baseline__importer.py` |
| P6 | `importer` | `survey-plan` | After `vsdd import`: `closure(_standing, "import", "")` is `closed`, with `baseline` (P5) and `proven`; `spec@_standing` is approved, `settled_by` `import`; a `story` closure a done story; one queued request an epic in flight (`requests.requests_queued`). Test support `tests.unit.importer_layouts` (`LAYOUTS`, `legacy_project`, `run_import`) | `X/test_importer__survey_plan.py` |
| P7 | `team-core` | every caller of `commits.push` (`survey-plan`, `status`) | With `team.enabled` true `push` makes no git call and returns `_push_result` with `ok` true, `pushed` false, `state` `"team"`, `error` `""` | `X/test_team_core__survey_plan.py` |
| P8 | `team-core` | `delivery-pr` | `vsdd.state.remotes.branch_remote(root, branch) -> Choice(branch, status, remote, message)`, `.ok` for the statuses `upstream` and `single`; raises `GitError`. `none` is `delivery-pr`'s P4a; any other answer that is not `.ok` is P4b with `message`. `doctor` (After) reads the same function for both branches | `X/test_team_core__delivery_pr.py` |
| P9 | `config-set` | `team-core` | In `P/schemas/config.schema.json`, `properties.team` is an object of exactly `enabled` (`boolean`) and `min_plugin` (`string`), `additionalProperties` false. `PAR.problems(["team"]) == []` and `"team"` not in `PAR.pending()` once `SPECS` has the row; `config.leaf("team.enabled")` is then a leaf, so `vsdd config set team.enabled true` works | `X/test_config_set__team_core.py` |
| P10 | `config-set` | `flags-core` (After) | The schema's `flags` from `SP/tables/flag-config-keys.toml`, as `RS` P8 words it: every object with named properties closed; `kill_switch_seconds` an integer, `minimum` 0; `repo` any key, each the repo-flags node of the eight names; `PAR.problems(sections, *, samples=...)`, to which `flags-core` gives `ST.samples()` | `X/test_config_set__flags_core.py` |
| P11 | `config-set` | `hook-core` | The top-level properties of `P/schemas/config.schema.json` are exactly the 27 names of `fingerprint.SECTIONS` (18: `hooks commands paths branches delivery convergence holdout mutation limits component stops release spikes caps team flags coverage perf`) and `NOT_FINGERPRINTED` (9: `schema project evidence notify repo discover maintain reference state`) | `X/test_config_set__hook_core.py` |
| P12 | `config-set` | `baseline`, `wave-checks` | `commands.{lint_report,format_report,scan_report,fidelity}`: strings, default `""`; a report key holds `sarif:<path>` | `X/test_config_set__baseline.py`, `X/test_config_set__wave_checks.py` |
| P13 | `flags-core`, `artifacts-rule` | each other (`flags-core` After) | `flags-core`: the row `[flag]` with `stem = "percent"` and `lock = "removed"`; `decisions.FROZEN_KINDS["flag"]`, a `predicate(project, stem) -> bool`; `Kind.stem`, `Kind.id_of(rel)`; `artifact_locked` answers for a flag record at any stem. `artifacts-rule`: D4 places a kind with a `stem` cell by `kind.id_of(rel)` not being `None`, never by `safe_segment`; `catalogue.stamp`'s lock line is `artifact_lock.write_lock(project, rel) -> Lock \| None`, and `flags-core`'s branch stands above it | `X/test_artifacts_rule__flags_core.py` |
| P14 | `hook-core` | `artifacts-rule` (and back) | `Ctx.new_content -> str`: the property does `from . import edits` inside itself and returns `edits.result(self.tool, self.tool_input, self.target)`, computed once a call; a cached `EditUnreadable` is raised again; only a `ModuleNotFoundError` whose `name` is `vsdd.hooks.edits` becomes `ContextUnavailable`. `artifacts-rule` provides `edits.result(tool: str, tool_input: Mapping, target) -> str`, raising only `EditUnreadable(ContextUnavailable)` | `X/test_hook_core__artifacts_rule.py` (x1 to x3) |
| P15 | `hook-core` | `spike-bounds` | The object `Ctx.project` and `Ctx.project_at(path)` return has `own_worktrees: tuple[Path, ...] \| None`: `None` unless the caller's wall row has `spike = true`; for that row `()`, or the one resolved worktree of the runner's open ledger entry (`hook-core` 3.5). `spike-bounds` adds the one branch of `paths._classify` that reads it and the one reader of git's worktree pointers, `paths.linked_worktree_of` | `X/test_hook_core__spike_bounds.py` |
| P16 | `hook-core` | `rules-secrets` | `events.redact_values(value, secrets) -> object`; `Ctx.log` applies it to every field of every event, before a command is cut to 200 characters, with the values of the environment's variables whose names fit `SECRET_NAME_RE` and that are 8 characters or more, raw and `quote(value, safe="")` | `X/test_hook_core__rules_secrets.py` |
| P17 | `hook-core` | `team-core`, `status`, `doctor` | `[team]` is among the fingerprinted sections from the start. `main.events_dir_of(environ, root)` stays, as a name over `events.events_dir_of(environ, root) -> Path \| None` | `X/test_hook_core__team_core.py` |
| P18 | `baseline` | `gate-wave` | `vsdd.gates.baseline`: `load(project, cycle) -> Baseline \| None` (`BaselineError`); `Baseline.parts[<name>]` a `Part`; `judge_tests(part, first, second=None, *, reference=None, own=frozenset()) -> TestVerdict(new, flaky, inherited, fixed, rerun, note)`; `judge_findings(part, *, exit_code, now) -> FindingVerdict(failed, new, note)`; `read_sarif(path, tree)`; `sarif_relative(config, key)`; `gatelib.base_cases(ctx, spec, report_rel, outputs)`. The terms of a wave are `RG` P3's | `X/test_baseline__gate_wave.py` |
| P19 | `gate-plan` | `gate-wave` | `vsdd.gates.schedule.move_stories(project, cycle, wave, stories) -> str` (one `closure_update` of the plan closure; the moved stories noted in `moved`; `StoreRefused("not_in_wave")`, nothing written); `wave_scenarios(project, cycle, wave) -> list[str]`, the sorted ids of the `active` scenarios of the wave | `X/test_gate_plan__gate_wave.py` |
| P20 | `gate-wave` | `verdicts-rest` | `vsdd.gates.gate_wave.review_rounds(project, subject) -> list[dict]`, each `{run, round, sha, passed, findings, needs, batches, holdout}` as `RG` P7 gives it; `[]` without the closure | `X/test_gate_wave__verdicts_rest.py` |
| P21 | `gate-plan` | `verdicts-rest` | `gate_spec.items(project, workflow, subject) -> list[str] \| None`; `gate_plan.items(project, workflow, subject) -> list[str] \| None` (`RG` P8). `verdicts-rest` ships the two `ITEM_SOURCES` rows by name, imported when read | `X/test_gate_plan__verdicts_rest.py` |
| P22 | `verdicts-rest` | `gate-plan`, `delivery-pr` | Rule R1 of `RG` 4: who may see text from inside the holdout wall; `PL.reads_holdout(inv)` and `review show --include-walled` give the same answers. `evidence(project, "red", story)` also returns the latest passing or re-freeze record whose `patch_id` equals `patch_id(tree, base, c)` for a commit `c` of `git rev-list --first-parent base..head` (at most 30) | `X/test_verdicts_rest__gate_plan.py`; `X/test_verdicts_rest__delivery_pr.py` |
| P23 | `delivery-pr` | `gate-plan`, `baseline` | `vsdd.delivery.checks.ci_required(root, config) -> bool`: `delivery.ci` is `required`, or a story closure of any cycle holds `delivery.merged_sha` and its story is a `chore` with `impl_method: ci`. Without `delivery-pr` on the stack: `delivery.ci` alone | `X/test_delivery_pr__gate_plan.py` |
| P24 | `baseline` | `gate-plan` | `gatelib.base_cases(ctx, spec, report_rel, outputs) -> dict`, today's `_base_cases`: it keeps `evidence_dir(root, "_base")/<base12>.xml` only when the command wrote a report | `X/test_baseline__gate_plan.py` |
| P25 | `wave-checks` | `gate-plan` | `vsdd.gates.checks.modules`: `read(root) -> tuple[Module, ...]`, `Module(name, paths, criticality)`, `module_of(mods, rel) -> Module \| None`, `ModuleMapError(ValueError)`, by the grammar G-M and G-F of `wave-checks` 5.4. The file is `modules.toml`, written by the `architecture` method (`agents-architect`): `[[module]]` rows with `name`, `paths` (globs), `criticality` | `X/test_wave_checks__gate_plan.py` |
| P26 | `schemas` | `gate-plan`; `agents-product`, `agents-analysis`, `agents-architect`, `agents-support`, `agents-reviewers` | The seven schemas as `schemas` 3.1 types them, every property required: `delta-data` (nine keys); `outline-data`; `module-map-data`; `score-data` (`value` a number from 1 to 10); `sweep-data` (`sweep`, `findings`, `fixable`). A field a script reads and no schema types yet (`superseded`, `feasibility` with `ok` and `issues`, `clones_required`, `port_candidates`, `recommended`) stays in `data`, named in the method's Result; every other role fact is a labelled line of `summary` | `X/test_schemas__gate_plan.py`, `X/test_schemas__agents_{product,analysis,architect,support,reviewers}.py` |
| P27 | `spike-bounds`, `agents-analysis` | each other | The runner's opening, in this order: `Read <plugin>/methods/spike.md`; `Write /tmp/vsdd-spike-question-<six letters>.json`; `vsdd spike open --question-file <path> --json` as the whole command of its Bash call. The rule passes exactly these before an entry is open | `X/test_spike_bounds__agents_analysis.py` |
| P28 | `agents-analysis` | `baseline` | The citation form of `ingest-deepen`: `` `<path>:<line>` `` or `` `<path>:<first>-<last>` `` in one pair of backticks, the path relative to the codebase root exactly as `git ls-files -z` gives it, never in git's quoted form. `gate ingest` counts a file as cited only when the text equals a listed path | `X/test_baseline__agents_analysis.py` |
| P29 | `status` | `rules-order` | `vsdd.state.driver.driver_read(project) -> dict` (`state`, `at`, `session`; absent: `off`, `""`, `""`), raising `StoreCorrupt` | `X/test_status__rules_order.py` |
| P30 | `verdicts-rest` | `rules-order` | `vsdd.state.verdicts.is_walled(agent_type, finding) -> bool`, `walled_key(key) -> str`; `steps.under_holdout(path) -> bool`; `store_step` takes a walled finding | `X/test_verdicts_rest__rules_order.py` |
| P-READY | `jobs-rest` | `agents-support` (`demo`), `agents-reviewers` (`holdout-eval`, `ui-review`) | `vsdd env start` answers `{ok, url, port, pid, ready, log}`; a product that never answered, or a machine without `curl`, is `ok: true`, exit 0, `ready: false`. The three methods hold this sentence, word for word, where they start the product: "`ok` false, or `ready` false, means `blocked`, with its `error` or the `log` it names." It is harmless before `jobs-rest` lands: the key is then absent, which is not false | `jobs-rest`'s `cli::callers`: each of `P/methods/{demo,holdout-eval,ui-review}.md` that is on disk holds the sentence (break: the sentence cut from a copy); `agents-reviewers` t4 and `agents-support` `L::pinned` (c4) hold it in their own lints |

Read as built and unchanged, so no promise: `gates.jobs.product_ports(root, *, session_id=None) ->
set[int]` (`rules-secrets`); `dispatch.commands()`, `build.build(check_only=True)`,
`merge_guard.GOVERNED` (`lint`); `covering(project, subject, head=c)` and `JobSpec.limit_seconds`
(`delivery-pr`).

### 6.2 Rows

The provider builds the table; the consumer's line goes into it as written here.

| # | Table, and whose | Line | Whose line; what holds it |
|---|---|---|---|
| R1 | Rule rows in `H/registry.py` (the hook core; additive) | One whole row before `# <<< rules`: `session-briefing` (`status`), `artifacts` (`artifacts-rule`), `spike-bounds`, `secrets` (`rules-secrets`), `decisions` (`rules-order`). `rules-secrets` also changes the `auto-allow` row in place: a named hunk, it gains `WebFetch`, `WebSearch` and the two MCP atoms | Each unit; seam 1's wiring test |
| R2 | `gate_wave.CHECKS` (`gate-wave`) | `("<name>", "vsdd.gates.checks.<name>:CHECK"),` for `mutation`, `fidelity`, `ui`, after `lint`, between `# >>> wave checks` and `# <<< wave checks`; each `CHECK` a `treejob.Check` (`RG` P2) | `wave-checks` (After); its T26 through `bin/vsdd gate wave` |
| R3 | The checkpoint table of `S/surveys` (`survey-plan`) | `FR.Row("checkpoint", "push", "push_record", fn)` in `S/surveys/row_push_record.py`, `fn(ctx)` storing `ctx.push` through `runs.run_set(push=)`. A row is one new module of `FR/`, found by the package: nobody edits `FR/__init__.py` | `status` (After); `tr::push` |
| R4 | The corpus, `TH/cases/ordinary-commands.toml` (seam 1; additive) | Entries appended, none changed, named `<unit>-<n>`: seam 2's eight (section 3); `rules-order-*` (eight), `spike-bounds-*` (three), `rules-secrets-*` (six), `agents-analysis-*` (three), `agents-support-*` (two), `agents-architect-*`, `importer-1` (`vsdd import --dry-run`). An entry the base blocks is reported with the rule's tag, not added | Each unit; `TH/test_ordinary_commands.py` |
| R5 | `SR.SECTIONS` in `S/status_report.py` (`status`; additive) | `Section("<id>", "<module>")` between `# >>> sections` and `# <<< sections`; the module defines any of `collect`, `problems`, `brief`, `report`, `checks`, `REPAIRS` (`status` 3.3) | `survey-story`: `spec-stale`, `rule-errors`. Later: `team-sync`, `flags-plan` (3), `origin-report` (4), `survey-build` (SP-F1) |
| R6 | `CHECKS` in `V/doctor/table.py` (`doctor`; additive) | `Check(id, section, run, needs="none")` between `# >>> checks` and `# <<< checks`; a line id is the row's or `<row id>.<x>`, `x` matching `[a-z0-9][a-z0-9.-]*`; a row whose spec says "does not change the exit status" never gives `fail` | `origin-manifest`: `Check("origin.install", "origin", "vsdd.doctor.checks_origin:install")`, with `D36-14`'s eight cases (if it is cut without `doctor`, the row goes to `origin-report`, never back to `doctor`). `jobs-rest`: R-CURL. Later: `team-sync` (every team line, `D33-22` parts 2 and 3; `doctor`'s `team.pending` is the placeholder until then), `hub-state` (`delivery.hub`), `origin-report` (`origin.report`) |
| R-CURL | The same table | `Check("machine.curl", "machine", "vsdd.doctor.checks_jobs:curl")`; `V/doctor/checks_jobs.py::curl(env)` gives one `Line("machine.curl", ...)`: `ok` "curl found at <path>" when `vsdd.gates.env.probe_tool()` answers, else `warn` "curl was not found on PATH: vsdd env start cannot measure readiness and answers ready false", fix "install curl"; it never fails and never raises | `jobs-rest` (JR-4). Its `cli::doctor_curl` through `vsdd doctor --json`: `warn` with an empty `PATH` stand-in, `ok` with the stub `curl`; the exit status is unchanged; break: `ok` when `probe_tool()` is `None` |
| R7 | The three policy tables, `V/policy/*.toml` | `flags-core`: the `[flag]` rows, four story keys, `[toolchain].max_bytes`, the `[deferred-item]` writer, the header (`artifacts.toml`); `"list flag" = ["stories"]` in `[reveals]` (`walls.toml`); a clause on three `writer` cells (`classes.toml`). `importer`: `aliases = "list[str]?"` in `[story.frontmatter]`, after `flags-core`'s keys. Changed cells are named hunks, not additive rows | The pinned count of `U/test_policy.py`: `flags-core` sets 23, `importer`, above it, 24 |
| R8 | `V/config.py` (`config-set`; additive for rows) | `team-core`: one row, last in `SPECS`. `flags-core`: a named hunk of four statements, `data["flags"]` above `_check_placeholders(data)` | P9, P10 |

### 6.3 After

| Consumer | Waits for | Calls |
|---|---|---|
| `wave-checks` | `gate-wave` | `treejob` as `RG` P2 gives it; its three rows (R2); `U/wave_project.py` |
| `flags-core` | `config-set`, `artifacts-rule` | P10, P13; the order of the two hunks in `catalogue.stamp` |
| `importer` | `baseline`, `flags-core` | P5; the pinned count (R7) |
| `status` | `team-core`, `survey-plan` | `mount.remote_holders` and the launcher's twin of it; `FR.Row`, `FR.Ctx.push` (R3); `commits.push` with hunk H below its own hunk |
| `doctor` | `team-core`, `delivery-pr` | P8; `host.plain_run(cwd, *, timeout=20.0)`, to which `doctor` adds the keyword `environ=None`; `host.serves(address) -> Repo \| None`; `HostError` (codes `missing`, `login`, `failed`, `unreadable`, `timeout`); `remote.address(root, remote) -> str`; the double's `control.fail` and `calls` |
| `agents-product`, `agents-architect` | `gate-plan` | `gate spec --only <part>`, `gate plan --story <id> --run <id>`, `feature route --run <id> --delta-file <path>` registered |
| `agents-architect`, `agents-reviewers` | `agents-product` | `PLANNER_TEXT` in `T/lint/test_agents_product_files.py`; `intake.md` and `score-ideas.md` with the lines `RA` WG2-agents-9 gives |
| `agents-architect` | `agents-builders`, `agents-support` | Their agent files list the methods `story.md` names |
| `rules-order` | `hook-core`; the first real run | `Ctx.prompt_command`, `Ctx.prompt_args`; on `UserPromptExpansion` a `Block` exits 10 with the head `vsdd-factory blocked this /vsdd-factory:decide call. [<rule>/<code> b-<six hex>]`; `X/test_hook_core__rules_order.py` |
| `jobs-rest`, `origin-manifest` | `doctor`; the first real run | R6, R-CURL |
| `survey-story` | `survey-plan`, `status`, `hook-core`; the first real run | Its plan, section 4 |

## 7. Rules for every unit of the wave

Rules 1 to 9 of `../wave-1/ORDER.md` 7 hold here too (a test through the hook runner passes
`entries=()` unless a rule is what it tests; a rule unit's tests name their rows and assert a block
by its tag; an event type at its emit site is a literal or an imported constant; test artifact
files are valid under `catalogue`; a test that reads `rewrite/spec` is reported; stand-ins live
in tests only; findings go into `extra-widen-<key>.json`). Added for this wave:

1. **The run steps.** Where a plan's last section says `tools/check.py`, the unit runs
   `tools/check.py static`. The base ignores the word; above `lint` the bare command runs three
   tiers, `tests/cross` among them, which a unit's own run leaves out.
2. **The suite is waited for.** A builder runs its own test files while it works and the whole
   suite once before it reports, inside its turn; it never starts the suite and reports while it
   runs (the launch notes say how long a run takes on the loaded machine).
3. **A file outside the unit's lines.** A unit that had to change a file `paths.txt` does not
   give it names the hunk in its return, so that the line is added before the seal.
4. **No new ruff finding** in a file a unit creates, none added in a file it edits (the default
   rule set, `ruff check --no-cache` over the unit's files). The ten findings at the trunk sit in
   `H/writes.py`, `R/step_results.py`, `S/{artifacts,decisions,gate_evidence,locks,unit_outcome}.py`
   and `tools/build.py`: a unit that edits one of them does not have to fix it and must not add to
   it.
5. **The lint contract.** Every shipped file meets `lint.md` 3.2 once `lint` is on the stack: no
   token of `T/lint/dead-words.toml`; cross-references that resolve (L-XREF); the size caps
   (L-SIZE); a shipped `*.sh` begins `#!/bin/sh` (D13).
6. **Whole-tree checks of one unit, another unit's file.** `lint`'s checks, `doctor`'s real `vsdd
   hooks selftest` and `observe`'s T14 read files other units write. A failure one of them finds
   in another unit's file, on a stack, is that unit's fix round: the finding unit reports it and
   does not edit the file. After each rule unit goes on the stack, `vsdd hooks selftest` is run
   from its top; a case another gate blocks first is that gate's unit's finding.
7. **A break names no real command.** `lint` D6 lets `vsdd list contract` pass as a known
   subcommand, so a break that needs an unknown one writes `vsdd nosuch` (`agents-architect` L7).
8. **Agent files** carry whatever the fix round of the first real run stamped into the ten shipped
   ones (the missing-tool rule of the shared block, `AF.VSDD_NOT_ON_PATH_RULE`): the count of
   Rules bullets a plan pins is corrected for it when the unit is cut.
9. **A row is added, never ordered.** In a file on the additive list a unit adds whole rows
   between the markers and changes no other line; `lint-close` sorts.

Limits of wave 2 that stand until a later unit, each declared and accepted:

- `flags.key_env` is loaded by `flags-core` and not read by `secrets` until `flags-story` (3): a
  secret named there is neither blocked nor masked (`SP/rules/secrets.md` says so).
- Until `wave-checks` is on the stack, `gate wave` names `mutation`, `fidelity` and `ui` as `not
  built yet` in `metrics.skipped` and passes without them.
- An asker that may read `holdout` is refused a spike: no unit builds the walled spike.
- `notify.channel = "github-issue"` answers `notify.failed`: the host module has no such
  operation.
- `survey-plan`'s frames reopen a stale approved specification; `survey story` does so only once
  `survey-story` has landed. Until then both `amend` and `open-spike` refuse `not_built`.
- `rules-secrets` reads one level of `sh -c` and tests git by its first argument until
  `rules-bash` (3).

## 8. The order of building, and the stack

**Before any unit is cut.** The spec pass (`RESOLUTIONS.md`), one round on the trunk. Seam 2,
with items 1 to 6. The probes of round 9 that a unit waits for (`RESOLUTIONS.md`).

**Stages.** A unit is cut when its After units are on the stack; a stage is where it can first
start.

- **A, now.** Seam 2; `delivery-pr`.
- **B, seam 2 on the stack.** At once: `schemas`, `baseline`, `agents-builders`. As their wave 1
  units arrive: `config-set`, `gate-plan`, `gate-wave` (`catalogue`; `cycles`), `team-core`
  (`init-detect`, `records-locks`), `survey-plan` (`registers-ideas` too), `agents-analysis`
  (`registers-spikes`, `walls-write`, `gate-guard`), `agents-support` (`export`), `hook-core`
  (`session-rules`).
- **C.** `wave-checks`; `agents-product`; `artifacts-rule`, `spike-bounds`, `rules-secrets` (built
  beside `hook-core` by P14 to P16, stacked above it); `doctor`; `lint`.
- **D.** `flags-core`; `status`; `agents-reviewers`; `agents-architect`.
- **E.** `importer`.
- **After the first real run has passed and its fix round is on the trunk:** `verdicts-rest`,
  `rules-order`, `jobs-rest`, `origin-manifest`, `survey-story`, at once when their Afters are
  stacked. The fix round carries the `toy-build.js` line, and no agent unit goes on the stack
  before it: the six may be built earlier, as far as their Afters allow, and wait closed.

**Wave 1 units to cut first,** because they gate the most of this wave: `export`,
`registers-ideas`, `walls-read`; then `observe`, `ci`, `preview` (`lint` only).

**`hook-core` and `observe`.** `hook-core` does not wait for `observe`. It documents the seven
OBS-1 rows in `SP/tables/event-types.toml`; the exemptions of `U/test_observe_event_types.py`
(`KNOWN_UNDOCUMENTED`, the expected-failure mark) must go in the same stack level that first holds
both. If `observe` is on the stack when `hook-core` is cut, `hook-core` empties them (its `hunk`
line). If not, `observe` is cut from a stack that holds `hook-core`, its plan corrected at the
cut: the rows are documented, so its test is written with no exemption. If `observe` is already
in flight when `hook-core` closes, its fix round drops them when it is stacked above.

**The stack,** above wave 1's levels; where two orders are possible, this one:

1. seam 2
2. `delivery-pr`
3. `schemas`
4. `baseline`
5. `config-set`
6. `gate-plan`
7. `gate-wave`
8. `team-core`
9. `hook-core`
10. `survey-plan`
11. `wave-checks`
12. `artifacts-rule`
13. `spike-bounds`
14. `rules-secrets`
15. `doctor`
16. `flags-core`
17. `status`
18. `importer`
19. `lint`
20. the fix round of the first real run, on the trunk; the stack replayed on it
21. `agents-builders`, `agents-support`, `agents-analysis`, `agents-product`,
    `agents-reviewers`, `agents-architect`, in this order
22. `verdicts-rest`
23. `rules-order`
24. `jobs-rest`
25. `origin-manifest`
26. `survey-story`

What must hold (the unit named second above the first): seam 2, every unit; `gate-wave`,
`wave-checks`; `hook-core`, the four other rule units; `config-set` and `artifacts-rule`,
`flags-core`; `baseline` and `flags-core`, `importer`; `team-core` and `survey-plan`, `status`;
`team-core` and `delivery-pr`, `doctor`; `doctor`, `jobs-rest` and `origin-manifest`; `gate-plan`,
`agents-product`; `agents-product`, `agents-reviewers` and `agents-architect`; `agents-builders`
and `agents-support`, `agents-architect`; `status` and `verdicts-rest`, `rules-order`; `status`,
`verdicts-rest` (the two hunks of `S/steps.py`); `survey-plan`, `status` and `hook-core`,
`survey-story`.

**A cross test runs once both its units are on the stack.** Where the provider is cut later than
the consumer it first runs at the provider's level: `X/test_importer__survey_plan.py`,
`X/test_wave_checks__gate_plan.py`, `X/test_verdicts_rest__{gate_plan,delivery_pr}.py`,
`X/test_team_core__delivery_pr.py`, `X/test_config_set__baseline.py`,
`X/test_spike_bounds__agents_analysis.py`, `X/test_hook_core__team_core.py` when `team-core` is
stacked first. A failure there is settled by the unit whose code departs from the promise as
section 6 words it.

**Files two units change, in stack order** (each a named hunk or an additive row in `paths.txt`):
`H/registry.py` (five rows); `V/config.py` (`config-set`, then `team-core`'s row, then
`flags-core`'s hunk); `TH/cases/ordinary-commands.toml` (seam 2, then seven units' entries);
`U/test_policy.py` (`flags-core` 23, then `importer` 24; `lint`'s lines 26 to 31 apart);
`S/catalogue.py` (`artifacts-rule`, then `flags-core`); `S/decisions.py` (`flags-core`, then
`survey-story`); `S/steps.py` (`status`, then `verdicts-rest`); `S/commits.py` and its push test
(`team-core`'s hunk H, then `status`: section 9); `S/route.py`, `S/survey.py`, `S/checkpoint.py`
(`survey-plan`, then `survey-story`); `D/host.py` and the `gh` double (`delivery-pr`, then
`doctor`); `G/gate_wave.py` (`gate-wave`, then `wave-checks`); `V/doctor/table.py` (`doctor`, then
`origin-manifest` and `jobs-rest`); `S/status_report.py` (`status`, then `survey-story`);
`H/paths.py` (`spike-bounds`) and `R/write_scopes.py` (`rules-order`), both `walls-write`'s;
`AF` (seam 2, then `lint`); `tools/check.py` and `tools/build.py` (seam 2, then `lint` and
`origin-manifest` outside the name sets); the generated prelude block (`schemas`, by
`tools/build.py`).

## 9. Handed to this wave by wave 1's builds, and by this wave onward

**Taken into the plans since the planners started.** Each is a finding its unit fixes; the plan
cites this section for the text.

- **`status`: the push's fault handling** (`WR-records-locks-6`, `-7`, `-C2-1`; S2b). A named
  hunk in `S/commits.py`, apart from `team-core`'s hunk H (the early answer `state: "team"`, and
  the `[team]` case of `push_paths`), with tests in `U/test_records_locks_push.py`.
  In `_push`, one `except GitError` around everything after the mount's head is read: it answers
  `failed` with `branch`, `head` and the `remote` variable as it stands (`""` until `push_remote`
  answers), and the cause from `_cause`. The three `git_fault` calls and `git_fault` itself go.
  The docstring of `_rc_push_command` is reworded to its narrow catch: a result that is not
  iterable (`TypeError`) or a failed git run (`GitError`) degrades M4 to words; anything else is
  `push`'s `failed`. Tests: `push::config_get_fault` (`gitrun.git` stubbed so that `config --get`
  raises `GitError(..., 128)` when `check` is true and returns `""` when false, everything else
  real git: `push_remote` raises `GitError`, and `push` answers `failed` with `head` the mount's
  head and an error that does not begin "push failed unexpectedly"); `push::tracking_fault`
  (after a synced push the tracking read raises 128: `failed` with `remote` `origin` and `head`
  the mount's head); `push::rc_misshapen` (`mount.rc_push_command` patched to `lambda remote:
  None` over an orphan remote branch: `refused`, the error ending "set the remote's old state
  branch aside"); `push::relist_sandboxed` (the push raises 124 and the re-list's `ls-remote`
  raises `GitError('... Operation not permitted', 1, 'Operation not permitted')`: `failed` with
  the sandbox's remedy); and `result['branch'] == BRANCH` asserted in `never_raises`. Breaks:
  `check=False` in `push_remote`; drop the handler; drop the remote; blank `_branch_name()`; the
  `try` of `_rc_push_command` removed; `_network_fault` in `_push_not_done` replaced by a plain
  unreachable.
- **`schemas`: `ref` and `proven`** (`WB-records-locks-1`; C1). `P/schemas/decision-record.schema.json`
  gains `ref` (`string`: "A release decision: the ref its digest was measured on."), and
  `P/schemas/closure-record.schema.json` gains `proven` (`array` of `string`: "A verify closure:
  the ids of the properties it proved."), in the words of `SP/records/decision.md` and
  `records/closure.md`; neither is required and both schemas stay open. One valid fixture each
  under `U/fixtures/schemas/`. T11 `test_ref_and_proven_are_declared`: both properties are in the
  shipped schemas with those types; the fixtures pass; a record with a further unknown key still
  passes; `proven` as a string is refused. Break: type `proven` as `string`.
- **`rules-order`: three findings of `walls-write`'s review** (H5). `WR-walls-write-11`:
  `R/tests_first.py` deletes its own `_FILE_TOOLS` tuple and reads `paths.FILE_TOOLS`, with the
  move of `_grants`; `Tf::test_file_tools` holds that the rule's tool test is that tuple (break:
  a second tuple). `WR-walls-write-F2-2` (ledger entry `WW-6`): the writer table of the one
  shell reader, `H/writes.py`, gains `install`, `rsync`, `tar -C`, `curl -o`, `wget -O`, `patch`
  and `git -C <dir>`; `Ti::test_state_writers`: for each form with a target under the state
  directory, `write_targets` gives the target and, through `run_hook` with the `write-scopes`
  row, an implementer's call blocks with that rule's tag for a shell write into the state
  directory, while the same form outside it passes (break: a form dropped). `WB-walls-write-2`:
  the `@<method>` grants, the plan's D5 and WW-3 (`story_unit.stage_method`, the cases m1 to m3
  flipped).
- **`jobs-rest`: `ORCH-12`,** already its D8: at the deadline TERM to the group, five seconds of
  grace with the leader unreaped, cut short only where `os.waitid` exists (it does not on macOS
  under Python 3.11 and 3.12: measured), KILL to the group in every case, then the reap.
- **As built by wave 1,** where a plan of this wave codes against a promise:
  `catalogue.STATUS_ROWS` rows are `(kinds, name, predicate)` with `predicate(root, entry, ctx) ->
  bool`, `ctx` the call's `catalogue.Context` (`story_done(id)`, `accepted()`, `spec_files()`,
  `spec_approved()`): `flags-core`'s three rows take that form. `init-detect` built
  `mount.state_remotes`, `mount.is_state_mount` and `mount.rc_push_command(remote)` as promised.

**Handed to wave 3 and later** by this wave's plans; a builder of wave 2 writes each as a finding
when it builds.

| To | What |
|---|---|
| `survey-build` (3) | The story survey and checkpoint join `survey-plan`'s row tables (SP-F4; `survey-story` SS-1); the survey's call of `BL.take_job` for an import and of red `at`; a repair row in `status`'s table for a dead session's lock-free run (SP-F1); the contract ids an ingest recovers after its gate, given to `baseline.create` (BL-2); `evaluations.evaluation_write`'s caller; status `proven` appended to `catalogue.STATUS_ROWS`; removing spike worktrees and old admission files (SB-5) |
| `team-sync` (3) | Its fetch is a row of `survey-plan`'s survey table, and until the story survey is in the tables it names its hunk in `S/survey.py`; hunk H (P7) becomes the sync; every team row of `doctor`'s table (`D33-22` parts 2 and 3) and of `status`'s; updating a clone record; `D33-31`, a `JobSpec` field and a property of `job-record`; T-HISTORY's words (`d33-fix-2-C2-3` parts 1 and 3) |
| `prelude` (3) | Stage 2 of `survey.config` (`L2-catchup-fix-1` parts 3 and 4, `S6B-story-workflow-2`), with the hunks `dispatch.empty_of` and `S/survey.py::_empty` named in wave 3's `paths.txt`; `relay()` adds "This command is a job." (`probes-4-apply-C2-3` part 5); universal test 10's marker and `runSpike()` without `--step` (`P3REQ-09` part 5, `P3REQ-11` part 1); the stamps by whether an agent returns findings (AS-2); `gated()` reading `metrics.missing` (GP-5). It comes After `origin-manifest`: both write the hand-written `tools/build.py` |
| `gate-release` (3) | The `mutation` row of `baseline.PARTS`, its measure over `mutation.scores` (BL-1) |
| `rules-bash` (3) | `merge-guard` reads `host.MERGE_ARGV`; in `R/secrets.py`, `Segment.inner` in place of the one-level `-c` reading and the git test through `gitcmd.read` (a named hunk) |
| `story-rest` (3) | A spike served inside the story run (`S5P-N7`, `P3OPS-14` part 5) |
| `flags-plan`, `flags-story` (3) | A fifth form of `config.leaf`, `flags.<k>` for `k` in `ST.PERSON_KEYS` (FC-6); `named_secret_variables` filled from `flags.key_env`; a hunk in `G/env.py` after `env["VSDD_PORT"] = ...` |
| `origin-verdict` (3) | The verdict half of `PR7-3`; the wire line reads a `PostToolUse` matcher that is absent, `""`, `"*"` or matches `Workflow` (`origin-manifest` 3.1); the schema `workflow-launch` |
| `skills-control` (3) | `setup` runs `vsdd doctor` with the Bash tool's `timeout` at 600000, registers the project's Storybook server, and says that a person creates the remote (`doctor` F3); the `decide` skill's body gains "If no such context was given, nothing was recorded: say so." (RO-3) |
| `skills-tools` (3) | `SP/skills/research.md` still has the result carry `sources_count` and `tools_used` (AA-3) |
| `wf-ingest` (3) | No step or skill names `ingest-synthesis` (AA-1) |
| `hub-state` (4) | One row in `doctor`'s `delivery` section; the guarded names of a hub's repositories, a hunk in `R/merge_guard.py`; `[[repo]]` in the fingerprint |
| `origin-report` (4), `origin-proof` (5) | `origin.report`; the Linux leg of `D36-16`, its conformance row, `TESTED_THROUGH` |
| `close-out` (6) | G3-1; `S4R-delivery-C2-1` with the sentence of `RG` 5; `P3OPS-11` part 3; `P3REQ-04` part 3; GP-1; GP-7 (`PL.impl_method` calls `story_unit.stage_method` for the stage that implements; T3 stays until then); the briefing line of `P3REQ-03`; `gate-wave`'s finding for G1; HC-2 (the copies of homed facts become imports; `paths.tmp_roots()`); SP-F2; `CL-R2` part 5; WSR-2 (`purity-advice` reads `ctx.new_content`) |
| `lint-close` (6) | The per-method rows of the 62 new methods move into `AF`; the second half of every one-sided check, the 51 schema names among them; `L2-catchup-fix-3` part 3 |
