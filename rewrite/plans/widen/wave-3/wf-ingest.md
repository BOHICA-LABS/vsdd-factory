# Unit plan: `wf-ingest` (wave 3)

Package W9. Brief `rewrite/spec/packages/W9.md`; spec `SP/workflows/ingest.md` and what it links:
`SP/topics/{workflow-shape,workflow-arguments,brownfield,convergence,verdicts,prelude}.md`,
`SP/commands/{survey,checkpoint,gate-ingest}.md`, `SP/records/baseline.md`,
`SP/tables/{step-methods,methods,limits}.toml`. Base: trunk `8e1bbf81`. Paths as `../ORDER.md`;
`SP` = `rewrite/spec`; `W2` = `../wave-2`; `PRE` = `next/workflow-lib/prelude.js`.

**Planned against.** Code on the trunk, each opened: `PRE` (line numbers are the base's),
`TW/{harness,universal.test,story_scenario}.mjs`, `WF/story.js`, `S/{steps,store,worktrees}.py`,
`R/step_results.py`, `tools/build.py`. Promises, not code (none is on the trunk; each is corrected
at the cut): in `W2/`, `survey-plan.md` 3.1, 3.2, D1 to D4, D8; `baseline.md` 3.4, D9, D11;
`agents-{analysis,architect,product,reviewers}.md` 3; `schemas.md` 3.1; `origin-manifest.md` 3.
Of wave 3: `prelude` 3.1, 3.2, with P1, P3, P5 of `RW` = `RESOLUTIONS-workflows.md` here.

## 1. Scope

**1.1 Built by this unit.** `WF/ingest.js`, the `ingest` workflow in both modes, with its scenario
module, node tests, ties, seam tests through the real survey and gate, five corpus entries for the
clerk's commands, and the sentences of `SP/workflows/ingest.md` its decisions change.

**1.2 Already there.** Nothing of W9. At the base `OVERRIDE` holds `ingest/map` and `ingest/analyze`
(`PRE` 57 to 60), the universal tests run every `WF/*.js`, and `worktrees.unit_tree` serves `story`
only (line 381).

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| A hub, `repo`, one run over every member (`P3REQ-05`) | `hub-state` (4), a hunk in `WF/ingest.js` | `--repo <r>` is passed as given; the survey's refusal is `blocked`, no step (`open::survey`) |
| Bringing a URL or an outside path under `.reference/` | Nobody: WI-4, question 1 | A `source` that is not one safe name: `failed`, no clerk step (`open::usage`); no clone: the survey refuses, `blocked` (`open::survey`) |
| The packet's ingest rows (WI-1); the recovered ids (BL-2); `unit_tree` for `ingest`; `review` judged by the tool | `survey-upkeep` (3); `survey-build` (3), RS P9 | The run's word is the checkpoint's (`close::word`) |
| Flags (D31); the `spec` claim (D33); universal tests 14, 15 (D36) | `flags-duties` (6); `team-claims` (4); `origin-report` (4) | No script change; an unmet precondition is `blocked` (`open::survey`) |

**1.4 Ordinary use.** No shell text is read. The clerk's commands join the corpus (row 6).

| # | Must work (what leads there) | Test |
|---|---|---|
| 1 | `/vsdd-factory:ingest` on a project with source and no baseline (`brownfield.md`; the route's `ingest` row): to decision `spec` | `path::fresh` |
| 2 | Typed guidance; the object form | `args::forms` |
| 3 | `as=reference source=<name>`: the pipeline, `disposition`, `port-analysis`, `done` | `path::reference` |
| 4 | The same command again after a kill in any stage | `resume::table` |
| 5 | Coverage met after a gap round; a contradicted claim corrected; a review finding fixed by its owner | `cov::rounds`, `val::loop`, `rev::loop`, `rev::routing` |
| 6 | The clerk's five commands through the real hook runner; the universal tests over `ingest.js` | `TH/test_ordinary_commands.py`; `TW/universal.test.mjs` |

| # | Must be refused | Test |
|---|---|---|
| R1 | `as` neither word; `source` with `as=project`; no or an unsafe `source` with `as=reference` | `open::usage` |
| R2 | An unmet precondition; a missing tool; a survey that names another mode | `open::survey`, `path::reference` |
| R3 | A module still contradicted after two corrections | `val::loop` |
| R4 | Coverage under the share after two gap rounds; a gate that could not measure | `cov::rounds` |

## 2. Files

**New.**
- `WF/ingest.js`: line 1 `export const meta = {`, to a lone `}`: `name: 'ingest'`, a description,
  `whenToUse`, phases `Survey`, `Map`, `Analyze`, `Coverage`, `Synthesize`, `Review`, `Reference`,
  `Close`; then the hand-written body of section 3. ASCII only; no `S_*` literal; no `workflow()`;
  no clock.
- `TW/ingest_scenario.mjs`, as RW P1: `runIngest(scenario)`, `SCENARIOS`, `contract(run)` (every call against
  the table of 3.3: agent, method, tier, schema, identity), and three command forms: `dump <name>`,
  `replay <file>` (relay answers read from a JSON file), `refs` (the name rule of D1 over names on
  standard input). `TW/ingest.test.mjs`: the node tests of section 7.
- `T/lint/test_ingest_workflow.py`: runs the node file; the ties; the build check.
  `U/test_wf_ingest_seam.py`: the seam tests. `X/test_{survey_build,survey_upkeep}__wf_ingest.py`:
  written, not run.

**Extended.** `TH/cases/ordinary-commands.toml` (additive):
`wf-ingest-1` to `-5`, caller `vsdd-factory:clerk`, `where = "root"`, each `vsdd -C {root} ...
--json`: `survey ingest --wait 540`; the same with `--subject libfoo --guidance-uri
keep%20the%20names`; `gate ingest --run r-1 --wait 540`; `checkpoint ingest --run r-1`; the same
with `--outcome failed`. An entry the base blocks is reported, not added.

**Generated** (`tools/build.py`): the stamped region of `ingest.js`; the row `ingest` of
`H/workflow-scripts.toml` once `origin-manifest` is in the base.

**Story-path statements changed.** None: the unit adds files and corpus rows.

**Spec files.** `SP/workflows/ingest.md`: (1) Arguments: "`guidance` is the main argument: the text
typed after the command. `source` is given only with `as: reference` and is the name of a clone
under `.reference/`." (2) validate, (3) coverage, (5) review: the sentences of D5, D6, D8.
(4) synthesize: "First codebase-analyzer, method `ingest-synthesis` (`synthesis.md`). Gate: every
step `done`; each method validates what it wrote." (6) A section "Step names": the table of 3.3
and the rule of 3.4. Other owners' files: findings WI-1, WI-2, WI-4.

**Not touched.** `PRE`, `TW/{harness,universal.test}.mjs`, the toys, `WF/story.js`, `tools/`, `S/`,
`G/`, `P/{agents,methods}/`, `T/lint/roster.toml`, `SP/tables/`: a need there is a finding. No new
file holds the two prelude marker strings.

**Test support.** The node tests stub the platform; the seam tests build on
`U/survey_plan_project.py` and `U/baseline_project.py` as built. Fixtures are tracked.

## 3. Interfaces this unit provides

**3.1 Starting a run.** `/vsdd-factory:ingest [as=reference source=<name>] [repo=<r>] [guidance
words]`, or `Workflow` with an object. `parseArgs(args, 'guidance', ['source', 'as', 'repo'])`.

**3.2 The result.** One function, `result()`, builds it on every path: `workflow: 'ingest'`,
`subject` (`''` or the reference), `status`, `summary` (at most 600), `progress`, `decisions`, `next`,
`counts: {agents, spikes}`, `mode`, `modules` (mapped this run), `coverage: {share, threshold,
rounds}`, `review: {outcome, reason, passes}` (zeros and `''` where the stage did not run).

| | Path | `status` | Clerk calls |
|---|---|---|---|
| A | R1: "`as` is `project` or `reference`."; "`source` names a reference: add as=reference."; "as=reference needs source=<name>, a clone under .reference/." | `failed` | 0 |
| B | The survey prints nothing or refuses on usage (`workflow` empty): asked once more | `blocked`, its `error` | 2 |
| C | `ok` false or a precondition unmet, no `run_id` | `blocked`; `next` the survey's | 1 |
| D | The survey's error names `vsdd_not_on_path` | `blocked`, the two sentences of D10 | 1 |
| E | A refusal that holds a `run_id`; an unknown limit key; an exception. No usable `tier_override`; a foreign frame | the checkpoint's, asked with `--outcome failed`; for the last two, without | survey, close |
| F | A stage stops (3.4) | the checkpoint's | |
| G | Every stage ran | the checkpoint's: `needs_human` (decision `spec`), `done` (reference) | |
| H | The checkpoint silent twice | `failed`: "The checkpoint did not answer for run <id>; the run lock may still be held.", or D10's | close, `close-2` |

From E on, `status`, `progress`, `decisions` and `next` are the checkpoint's; the script's word
(`done`, `blocked`, `failed`) shapes `--outcome` and `summary` only. No exception leaves the script.
**Changed promises.** None.

**3.3 The steps.** `SUBJ` is the run's subject; `src` the codebase root; `dir` =
`<RUN.dir>/.factory/analysis/<scope>`, scope `codebase` or the reference; `head` = the survey's
`head`. Every agent task opens with `src`, scope, `dir` and the person's direction
(`config.guidance`, and `config.revise.note` when set). `<id>` is `m-<slug>` or `g-r<r>-c<c>`.

| Stage, phase | Step name: agent, method | Task adds | Schema; identity | Read |
|---|---|---|---|---|
| survey | `survey`: clerk | `vsdd survey ingest [--subject <ref>] [--repo <r>] [--guidance-uri <enc>] --wait 540 --json` | `S_SURVEY` | every key but `cycle`, `scope`, `units`, `spikes_used`, `decisions`; of `config`: `tier_override`, `frame`, `guidance`, `revise`, `review_rules` |
| map, Map | `map`, `map-retry1`: codebase-analyzer, `ingest-broad`; `stage: 'map'` (builder tier) | `frame.inventory` as JSON or "none"; on a retry the reason; in a resumed run `dirty` and "inventory.md is in the analysis directory: return its module table" | `S_MODULE_MAP_DATA` | `data.modules` |
| analyze, Analyze | `analyze-<id>`: codebase-analyzer, `ingest-deepen`; `stage: 'analyze'` (builder) | a module: name, `paths` as JSON, "Analysis file: `<dir>/module-<slug>.md`"; a chunk: its paths as JSON, "cited by no analysis; add each to its module's file" | none | `artifacts` |
| validate, Analyze | `validate-<id>-p<k>`: adversary, `review-extraction` | the items (the analysis file; a chunk's `artifacts`); "Copy into reviewed_sha: <head>"; claims; gaps | `S_REVIEW_DATA`; no `loop`, no `pass` | `data.*` |
| | `correct-<id>-p<k>`: codebase-analyzer, `ingest-deepen` (planner) | the blocking findings; 10 advisory | `S_FIX_DATA`; none | `data.resolutions` |
| coverage, Coverage | `coverage`, `coverage-2`, `-3`: clerk | `vsdd gate ingest --run <id> --wait 540 --json` | `S_GATE` | `ok`, `passed`, `error`, `failures`, `metrics.{uncited, share, threshold, baseline}` |
| synthesize, Synthesize | `synthesis`: codebase-analyzer, `ingest-synthesis` (planner) | "File: `<dir>/synthesis.md`" | none | - |
| | then in parallel `architecture`: architect, `architecture` (scope `recovered`; the architecture directory); `verification`: architect, `verification-assessment` (`metrics.baseline` as JSON); `contracts`: product-owner, `recover-contracts` (`<dir>/inventory.md`); `security`: security-reviewer, `security-review` ("Write the audit at `<dir>/security.md`") | | none; `security`: `S_REVIEW_DATA`, no pass | - |
| | then `synthesize`: product-owner, `domain-spec` | "after an ingest" | none | - |
| review, Review | `review-adversary-l1-p<k>`: adversary, `review-specs` | `dir`, the architecture directory, `review_rules` or "none"; items; reviewed_sha; claims; gaps | `S_REVIEW_DATA`; `loop: 1`, `pass` | `data.*` |
| | `fix-<owner>-l1-p<k>`: by `FIXERS` (D8) | its findings; 10 advisory | `S_FIX_DATA`; `loop: 1`, `pass` | `data.resolutions` |
| reference, Reference | `disposition`, then `port-analysis`: codebase-analyzer, the method of that name | the guidance or "none" | none | - |
| close, Close | `close`, `close-2`: clerk | `vsdd checkpoint ingest --run <id> [--outcome failed] --json` | `S_CLOSE` | every field |

**3.4 The paths.** One table `PLAN` of `{name, modes, open(done), run}` rows and one loop, so that a
later fix adds a row:

| Row | Runs when | Stops the run when |
|---|---|---|
| pipeline: `map`, then per module `analyze`, `validate` | `M` not in `done`: `synthesis` (project), `disposition` (reference) | the map gate fails twice (`blocked`); once every chain has ended, a chain that failed (`failed`) or stayed contradicted (`blocked`, naming the modules) |
| coverage | project; `synthesize` not in `done`. Gap rounds only while `synthesis` is not | `ok` false; not passed with nothing uncited, or with no round left (all `blocked`) |
| `synthesis`; each of the four; `synthesize` | project; its own name not in `done` | a step not `done`: `failed` for `failed`, else `blocked`, with its `summary` |
| review | project; `review` not in `done` | `reviewer_blocked`, a fixer `blocked` (`blocked`); `no_result` (`failed`). `converged` and `cap` go on |
| `disposition`; `port-analysis` | reference; its name not in `done` | as synthesize |

Then `end('done', ...)`. The script names no step `review`, `analyze` or `validate`: those names
reach `done` only from the tool (N2).

## 4. Interfaces this unit needs

**In the code at the base.** `PRE`: `RUN`, `parseArgs` (3400), `enc`, `applyLimits`, `step` with
`o.method`, `stage`, `data`, `phase`, `dirty`, `loop`, `pass` (3471), `relay` (3543), `converge` without
`arbitrate` (3615); the globals `phase`, `parallel`. A step name is a path segment:
`store._SEGMENT_RE`, no `..` (`S/store.py` 89); a subject may be `''` (`steps._identity`).

**Seams.**
- **N1, `survey-plan` (promise; in the base at the cut).** `survey ingest` takes `--subject <ref>`,
  `--guidance-uri`; `config.frame = {mode: "project" | "reference", source: <codebase root, absolute>,
  inventory: [{dir, files, languages}]}`; `done` holds the `step.name` of each final `done` record,
  `-retry<n>` cut, and `coverage` while `gate ingest` passes (D1, D2); the close rule reads `review`
  and `coverage`, or `port-analysis` (D8). `seam::survey`.
- **N2 (RW S1e; `survey-build`, RS P9).** `review` done for the `ingest` frame: the
  script leaves `review-specs` records with `loop: 1` and `pass` and fix records with
  `resolutions`, as `SP/topics/verdicts.md` reads them, and no step named `review`. Until then: no
  item (`config.frame.items`), and `partial`.
- **N3, `survey-build` 3.5.** `worktrees.unit_tree(root, "ingest", subject)` is the project root
  (`SP/rules/step-results.md` item 4). At the base an ingest step's located finding is refused
  `step-results/tree_unknown`: loud, not a pass.
- **N4 (RW S1e; `survey-upkeep`).** Packet rows for an ingest close (WI-1);
  `X/test_survey_upkeep__wf_ingest.py`. BL-2: the recovered ids are on
  disk (`origin: recovered`), not in `artifacts` (50 at most).
- **N5, `baseline`; N6, the agents units; N7, `schemas`; N8, `origin-manifest`** (in the base at
  the cut). 3.4's paths, `metrics` and `GI.ANALYSIS_DIR` (`seam::gate`); the methods of 3.3 exist,
  are listed by their agents, name the schema's fields in Result, and `ingest-deepen` and the three
  fixers return `resolutions` for findings (`seam::agents`, universal test 6); `S_MODULE_MAP_DATA`;
  the manifest row (`lint::build`).
- Cross test `X/test_survey_build__wf_ingest.py`, as RW S1 lays it out: N3, and N2 (S1e is
  listed: `ORDER.md` 6.1). **N9, `prelude`, After:** RW P1, P3, P5.

**One home for each fact.** The convergence rule: `converge()`. Tiers: `OVERRIDE`. The missing-tool
words: the prelude. Path layout: `V/policy/artifacts.toml` rows `[analysis]`,
`[assessment]`; the script's `ANALYSIS`, `ARCH`, `MODULE_CAP + RESERVED` are tied to it, and scope
`codebase` to `GI.ANALYSIS_DIR` (`lint::ties`). A safe name: `store.safe_segment` (`lint::refs`).
**New shared names:** the step names of 3.3 (home `SP/workflows/ingest.md`); `module-<slug>.md`;
`config.frame.items` (RS P9).

**Facts about tools.** `parallel()` is shown (`platform-proven.md`, method notes); `pipeline()` is in
the harness and in no platform item, so it is not used (D5). The universal tests give `ingest.js`
`surveyConfig()` and no `frame` (RW P1); test 6 fails a run whose calls are all the clerk's. Run under `mktemp -d`, node 24: D4's slug of `Core Çalc` is `core-alc`, of `API/v2`
`api-v2`, of `ÇÇ` `''`; `Foo Bar` and `foo-bar` collide; D1's rule takes `lib.foo-1_x` and refuses
`../x`, `a/b`, `a b`, `é`, `*`, `-x`, `''`, `a..b`, `_standing`.

## 5. Design decisions

- **D1. Arguments.** `guidance` is the main argument: a person types words, and a name is one word.
  `as` is `project` when absent. With `project`, a `source` is refused; with `reference`, `source`
  must fit `^[A-Za-z0-9][A-Za-z0-9._-]*$` with no `..` and becomes `--subject`. The spec's "path or
  URL" has no command behind it (question 1). `SP/workflows/ingest.md`.
- **D2. The mode is the script's own.** `config.frame.mode`, when a non-empty string, must equal it,
  else `blocked`. `src` is `frame.source`; absent, it is `RUN.dir` for `project` (the spec's default;
  the universal tests give no frame) and `blocked` for `reference`.
- **D3. Names.** A step that closes a stage bears the stage's word, as `survey-plan` D1 reads it;
  for synthesize that is the `domain-spec` step.
- **D4. The map gate** is the script's: 1 to `MODULE_CAP` (30) modules, each with a name, a list of
  paths and a slug that is not empty and not shared; one retry with the reason, then `blocked`.
  Slug: lower case, each run of other characters one hyphen, trimmed, 40 at most. `RESERVED` (10) of
  the kind's 40 files are left for the fixed and gap files. A run that resumes with the pipeline
  open asks the map again, told to read its own file: the script keeps no state.
- **D5. A chain** (a module or a gap chunk) is analyze, then `converge({perimeter: 'spec', subject:
  <id>, cap: 3, review, fix})`, no arbiter: three reviews and two corrections at most. Its steps
  carry no `pass`, so the tool's rebuild never joins them to the review's passes. `analyze-<id>` in
  `done` is skipped; validation starts at pass 1 in every run, since a `done` review record does not
  say it was clean. Chains run `WIDTH` = 8 at a time through `parallel()`.
- **D6. Coverage.** The relay runs at most three times a run; between two, the first 200 uncited
  paths go in chunks of `GAP_FILES` = 40 through D5's chain. Paths travel as JSON in a prompt, never
  in a command.
- **D7. `ingest-synthesis`** (AA-1) is the first step of synthesize: the method table and the agent
  file give it to ingest, no stage names it, and L-METHOD fails a method nothing reaches. No `gate
  spec`: "artifacts valid" is each method's own `validate` (P3) and the survey's done test.
- **D8. Review.** `converge({perimeter: 'spec', cap: 2, used: s.rounds_used, waived: s.waived})`,
  one adversary a pass, no arbiter; at the cap the run goes on to the close. `head` is the survey's
  for every pass. `FIXERS = {'codebase-analyzer': 'ingest-deepen', 'product-owner':
  'recover-contracts', 'architect': 'architecture'}`, asked in that order. A `coverage` finding
  is routed by its item (RW P10). Any other owner
  outside `FIXERS` gets the resolution `disputed`, note "No planner of this run owns <owner>.",
  and no step. A walled finding reaches no fixer (RW P3). Items: `config.frame.items` when an
  array of strings, else none (N2).
- **D9.** `end(word, why)` as in `story.js`: once a run id is known the close always runs.
- **D10. The missing tool.** `notOnPath(r)` and `NOT_ON_PATH_SUMMARY` are the prelude's (RW P5).

**5.1 When it cannot measure, and input it does not expect.** No `try` but the one around the body.

| Input | Result | Test |
|---|---|---|
| A survey answer of 3.2 B to E; `tier_override` neither object nor null | as 3.2 | `open::survey` |
| `frame` absent, not an object, another mode; `inventory` not an array | D2; "none" | `path::reference` |
| `modules` absent, empty, 31, a non-string name, `ÇÇ`, two of one slug | D4 | `map::gate` |
| A step `blocked`, `failed`, `null` twice, or with a foreign identity | the prelude's answer; the chain or stage stops | `val::loop`, `syn::steps` |
| `reviewed_sha` not `head`; a reviewer `blocked`; a `done` fix without `resolutions` | `failed`; `blocked`; the keys read as fixed (P5) | `val::loop`, `rev::loop` |
| Gate: `ok` false; `metrics` or `uncited` not as typed; not passed and nothing uncited | `blocked` with `error`, "gate ingest answered no usable metrics.uncited", `failures[0]` | `cov::rounds` |
| A path with a quote, `$(`, a newline, a space, `é` | JSON in one analyzer prompt only | `cov::paths_are_data` |
| The agent budget spent; a thrown step | `blocked`, `agent_budget`; `failed`; the close runs | `limits::budget`, `close::word` |

**5.2 Kill points and shared state.** The script writes nothing: every record is the tool's.

| Killed in | `done` holds | The next run |
|---|---|---|
| map, analyze, validate | `map`, some `analyze-<id>` | map again; those analyses skipped; every chain validated from pass 1 |
| a gap round | the same | coverage measured again; up to two fresh rounds |
| synthesize | `synthesis`, some of the five | pipeline and gap rounds skipped; the gate measured; the rest run |
| review | `synthesize` | the loop again with `used` = `rounds_used`; at 2, no pass, then the close |
| the reference stages | `disposition` | `port-analysis` |

**5.3 Destructive actions.** None: the script deletes and overwrites nothing.

**5.4 Text the unit reads but does not control.** All closed.
1. Argument text: an early block; the survey measures (`safe_segment`, `reference_present`).
   Grammar: D1. Anything else never reaches a command line (`open::usage`, `lint::refs`).
2. `data.modules`: an early block; `gate ingest` measures what was analysed. Grammar: D4; names and
   paths reach prompts as JSON, a step name only as a slug.
3. `metrics.uncited`, `artifacts`, a finding's `owner`, `done`: typed, then JSON in a prompt, a key
   of `FIXERS`, an exact name of 3.3. Nothing is granted on them.

## 6. Findings

The triage file gives this unit none. Of W9's list: `P3REQ-05` is `hub-state`'s (handed: the opening
passes `--repo`; one run over every member is a hunk around the survey call); `P3COV-11` is
`status`'s (handed: the script ends at the checkpoint, which opens `spec`).
- **AA-1** (`W2/ORDER.md` 9): 1 a step names the method (D7; `syn::steps`); 2 the spec sentence
  (section 2, item 4); 3 the row of `SP/tables/step-methods.toml`: `prelude`'s, this wave (RW
  P8). `fixed`: the row is in the base (After `prelude`).
- **Written here.** WI-1 (S4): the ingest packet's rows: the `Low confidence:` line of the
  `synthesis` record, the critical findings of `security`, the baseline's parts. WI-2 (S3): N2, N4.
  WI-4 (S1): nothing clones a `[[reference]]`. WI-3 and WI-5 are `prelude`'s now (RW P8, P5).

## 7. Tests

Node tests in `TW/ingest.test.mjs`; `lint::` in `T/lint/test_ingest_workflow.py`; `seam::` in
`U/test_wf_ingest_seam.py`. A refusal test first shows the input accepted.

| Test | Proves | Break |
|---|---|---|
| `result::paths` | 3.2: keys, types and `status` on A to H, against `workflow-result` | drop `counts` on A |
| `open::usage` | R1: `as=reference source=libfoo` asks with `--subject libfoo`; each refusal: 0 calls, its message, and the remedy it names accepted | pass `a/b` to `--subject` |
| `open::survey` | B to E; `next`; one call on a missing tool; `repo` passed, its refusal `blocked` | ask twice on that |
| `args::forms` | text and object; universal test 11's text is one encoded segment; a foreign `k=v` is guidance | drop `enc()` |
| `path::fresh` | row 1 in order; `contract(run)` empty; builder tier on `map` and `analyze-*`, planner on `correct-*`; an override on every later step | drop `stage` from analyze |
| `map::gate` | D4 by hand: 0, 1, 30, 31 modules; one slug twice; `ÇÇ`; the retry's reason; `blocked`; section 4's slugs | accept an empty list |
| `val::loop` | D5: clean at pass 1, 2, 3; open after 3: `blocked` naming the module, siblings ended, no gate call; a reviewer `blocked`; a foreign `reviewed_sha` | cap 2 |
| `val::claims` | a pass-2 prompt holds key, path, lines, resolution, no note or summary; a validate identity has no `loop`, no `pass` | give validate a `pass` |
| `cov::rounds` | D6: passed at call 1, 2, 3; not at 3: `blocked` with the share; 0, 1, 40, 41, 200 uncited: 0, 1, 1, 2, 5 chunks; 5.1's gate row | chunks of 50 |
| `cov::paths_are_data` | 5.1's path row | a path on the gate command |
| `syn::steps` | `synthesis` first, alone; four together; `synthesize` last; a step not `done` stops the rest; the baseline JSON reaches `verification` only | `synthesize` in the batch |
| `rev::loop` | D8 by hand: `used` 0, 1, 2 give at most 2, 1, 0 passes; a fix, then clean; open at the cap: the close, no `--outcome failed`; reviewer and fixer `blocked` | cap 3 |
| `rev::routing` | `FIXERS` and their order; RW P10's worked cases; a foreign owner: no step, `disputed`; `loop: 1` and `pass` on review and fix | all to the architect; `disputed` for `coverage` |
| `resume::table` | each row of 5.2; the resumed map's sentence and `dirty` | skip the pipeline on `coverage` |
| `path::reference` | row 3; no gate, synthesize or review; 5.1's frame row | default `src` to `.reference/<ref>` |
| `close::word` | the checkpoint's word is the run's; `--outcome failed` only for `failed`; H; a throw | `--outcome failed` on `blocked` |
| `limits::budget` | 5.1's budget row; at most 8 chains at once | `WIDTH` 100 |
| `walls::summaries` | a marker in a fixer's note and summary, and in the audit's, reaches no other prompt; RW P1's two plants reach no fixer, in a chain and in the review | paste `r.summary` into a task |
| `lint::node`, universal | the node file from pytest; `ingest.js` under universal tests 1 to 13 (RW P1) | rename `meta.name` |
| `lint::ties` | section 4's ties | change one |
| `lint::refs` | `refs` over section 4's examples and 500 generated strings: a name taken is one `safe_segment` takes | allow `/` |
| `lint::build` | `build(check_only=True)` clean; the manifest's `ingest` `matches`; ASCII; no marker in a test file | edit a stamped byte |
| `seam::survey` | N1 through `bin/vsdd`: the real survey, replayed, reaches `map` with the project as `src`; the replayed results, stored by `store_step`, put `map`, `synthesis`, `synthesize` in the next survey's `done`; the checkpoint's word is returned | name the last step `domain` |
| `seam::gate` | N5: a real `gate ingest` under the share gives a gap step with its first 40 `uncited`; over it, none | read `metrics.missing` |
| `seam::agents` | N6 for every row of 3.3, from the shipped files | `verification` with `architecture` |
| `X/...` | N3 through `run_hook` (`ORDER.md` 6.4); N2 through the real checkpoint: `needs_human`; N4: the packet's rows | not run here |

Environment: the template's. A seam test waits 60 s at most.

## 8. Order of work, and what the builder returns

**Before starting.** The base holds `prelude`, `survey-plan`, `baseline`, `schemas` and the six
agents units, and passes the universal tests. The plan is first corrected for what they built (N1,
N5, N6). **Trap:** RW P11: universal test 1 and the word "module" in this script's text.

**Order.** (1) `ingest.js`, meta and opening; `uv run --no-sync python tools/build.py`. (2) The
scenario module; the tests of section 7 in table order, each with its code. (3) The corpus entries.
(4) The pytest files; the cross test. (5) The spec file; `python3 -B rewrite/tools/spec_lint.py`.
While working: `node --test tests/workflows/{ingest,universal}.test.mjs`; `pytest
tests/lint/test_ingest_workflow.py tests/unit/test_wf_ingest_seam.py
tests/hooks/test_ordinary_commands.py tests/lint/test_build.py`. Once, waited for: the whole suite
(`--ignore-glob='tests/cross/*'`) and `tools/check.py static`. No real `claude` session: the story
run before the landing is the orchestrating session's.

**Not to touch.** Section 2's list. **Return:** the template's seven items; findings in
`extra-widen-wf-ingest.json`.

**Open questions.**
1. *The user.* `source` as a path or URL: nothing brings a repository under `.reference/`. Built: the
   name of a clone a person made. Fetching would be a new command.
2. *The user.* AA-1: `ingest-synthesis` as a step (built), or the method retired (A3; one row of
   `PLAN` goes).
3. *Probe P10-5.* How many steps one `parallel()` call runs at once. Thirty: `WIDTH` may rise. Fewer
   than eight: it falls to what holds.
