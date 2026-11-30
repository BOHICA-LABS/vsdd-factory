# Unit plan: `wf-spec` (wave 3; package W4)

Brief `SP/packages/W4.md` (`SP` = `rewrite/spec`). Implements `SP/workflows/spec.md`, read with
`SP/topics/{workflow-shape,workflow-arguments,convergence,walled-findings,verdicts,resume,human-stops}.md`
and `SP/tables/step-methods.toml`. Base: trunk `8e1bbf81`. Model: `rewrite/plans/step-6/story-workflow.md`.
**Planned against code** at the base: section 4's list. **Planned against promises**, none on the
trunk (`W2` = `rewrite/plans/widen/wave-2`): `W2/survey-plan.md` 3.1, 3.2, 3.5, D1 to D3, D8;
`W2/gate-plan.md` 3.1, 3.2, D3, D4, with P8 of `W2/RESOLUTIONS-gates.md`; section 3 of
`W2/agents-{product,architect,reviewers}.md`; `W2/verdicts-rest.md` 3.2, 3.3; of this wave `prelude`
3.1, 3.2, with P1, P3, P5 of `RW` = `RESOLUTIONS-workflows.md` here. Paths as `../ORDER.md`.
`SJ` = `WF/spec.js`; `SC`, `ST` = `TW/spec_scenario.mjs`, `TW/spec.test.mjs`; `LT` =
`T/lint/test_spec_workflow.py`; `unit` = the survey's `subject` (`""` for `spec`); `PD`, `UD`, `HD` =
the product, UX and holdout directories (3.5).

## 1. Scope

**1.1 Built by this unit.** `SJ`, whole, as it ships: the playbook of `SP/workflows/spec.md` on the built
prelude. `SC` and `ST` run the shipped file on every path of 3.2; `LT` ties its tables to their homes
and its step records to the tool; eight corpus entries hold the commands it dictates.

**1.2 Already there.** No file of W4. `WF/story.js` is the model of a script's head: the survey
asked twice, the tier check, `end()`. `notOnPath`, `NOT_ON_PATH_SUMMARY`: the prelude's (RW P5).

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile |
|---|---|---|
| The flag proposal and its check (D31) | `flags-plan` (3), `flags-duties` (6) | A `flags` finding is routed like any other (`route::owner`) |
| The `spec` claim (D33); `shipped_script` (D36) | `team-claims`, `origin-refusals` (4) | An unmet precondition: R2 (`end::precondition`) |
| `review` and `checks` judged by the tool; the scenario loop's earlier passes; whether the product has a UI (N2 to N4) | `survey-build` (3), RS P9 | M4 (`end::not_closed`); `used` 0; `blocked`, M3 (`ux::frame`) |
| A hub (`repo`); a spike the product-owner asks | `hub-state` (4); `spike-walled` (3) | The survey refuses; `step()` answers `blocked` |

**1.4 Ordinary use.** Led to by `SP/workflows/spec.md` and the route's `next`. Row 7 goes through the
real hook runner; the others run `SJ` in the harness.

| # | Row | Must | Test |
|---|---|---|---|
| 1 | `/vsdd-factory:spec`, nothing done; a UI product, and one without | each step of 3.3 in order, closed, `needs_human`; without: no `ux` step, no ui-reviewer | `path::fresh`, `::no_ui` |
| 2 | Typed `tighten the latency contracts only=review variant=B`; the same as an object | one run either way; the guidance encoded | `args::forms` |
| 3 | `sources=docs/prd.md,docs/arch.md`; an object with a path holding a space and `é` | two intake steps; covered stages skipped | `intake::covers` |
| 4 | Run again after a stop; after `revise stage=contracts -- <text>` | only stages not done run; the text is in every non-clerk prompt | `resume::done`, `::revise` |
| 5 | `feasibility.ok` false; a failing check, two owners' findings and two walled | 3.4's rounds; each owner fixes its own, the product-owner the walled | `feas::examples`, `checks::examples` |
| 6 | A finding in each loop; one open at the cap | fixed, converged; at the cap the run still closes | `loop::fixed`, `::cap` |
| 7 | The eight commands of section 2, each as its caller | no block | `TH/test_ordinary_commands.py` |
| 8 | Refused: an unmet precondition; a bad argument | `blocked`, one clerk step; `failed`, no agent | `end::precondition`, `args::refused` |
| 9 | Blocked: walled text toward an agent denied `holdout` | in no such prompt | `walls::prompts`, `::differential` |

**The corpus.** No shell text is read; section 2 adds entries.

## 2. Files

**New.** `SJ`: line 1 `export const meta = {` to the lone `}` (name `spec`, `description`, `whenToUse`,
phases `Survey`, `Intake`, `Domain`, `Contracts`, `Architecture`, `Feasibility`, `Assessments`,
`Scenarios`, `UX`, `Checks`, `Review`, `Close`); the two marker lines, between which only
`tools/build.py` writes; the body of section 3. `SC` (as RW P1), `ST`, `LT` (section 7), named as
`../SHARED-FILES.md` names a workflow unit's files. `X/test_survey_build__wf_spec.py` (N7; N3).

**Extended.** `TH/cases/ordinary-commands.toml` (additive): `wf-spec-1` to `-8`, `where = "root"`, each
starting `vsdd -C {root}`. As the clerk: `survey spec --wait 540 --json`; that with `--guidance-uri
tighten%20the%20%2A%20contracts`; `gate spec --cycle c-1 --wait 540 --json`; `checkpoint spec --run r1
--json`. `gate spec --only <part> --cycle c-1 --wait 540 --json` as product-owner (`product`,
`scenarios`), architect (`architecture`), ux-designer (`ux`). An entry the base blocks is reported, not
added. No existing test changes. **Another unit's file, a hunk of `paths.txt`:** H1
`G/gate_spec.py` (`gate-plan`): a statement of its own after `metrics` is built, `metrics["items"]
= ...` (RW S5); the dict literal is not edited.

**Generated.** The stamped region of `SJ`; `H/workflow-scripts.toml` where the base's build writes it.

**Story-path statements changed.** None: the unit edits no file the story run executes.

**Spec files.** `SP/workflows/spec.md` gains, under their headings, the sentences of D1 to D12, the
step names of 3.3 and the subjects of 3.5; and its part of `AU-S2-01` part 5 (RW section 7). A
stale sentence elsewhere is a finding.

**Not touched.** `next/workflow-lib/`, `WF/story.js`, `TW/{harness,universal.test,story*}.mjs`, the
toys, `tools/`, `P/agents/`, `P/methods/`, `P/py/` but H1, `T/lint/roster.toml`, `SP/tables/`.

**Test support.** `SC` builds on `TW/harness.mjs` alone (`story_scenario.mjs` is `story-rest`'s). `LT`
uses the builders `U/survey_plan_project.py` and `U/gate_plan_project.py` and loads
`T/lint/test_agent_files.py` (`AF`) by path. No fixture file. Neither `.mjs` file holds the two marker
strings: the build's guard refuses them.

## 3. Interfaces this unit provides

**3.1 Starting a run.** As `story-workflow.md` 3.1: `/vsdd-factory:spec [text]`, or `Workflow` with
`name: "vsdd-factory:spec"`. `parseArgs(args, 'guidance', ['sources', 'variant', 'only', 'repo'])`.
`sources`: an array, or a typed word split at commas: 1 to 20 strings of 1 to 400 characters, used only
inside a prompt, as JSON. `only`: an array or a comma list of names of `STAGES`. `variant`, `repo`:
`safe()`. `guidance` goes to the survey as `--guidance-uri <enc()>`.

**3.2 Result and paths.** `{workflow: 'spec', subject, status, summary, verdicts, counts: {agents,
spikes}}`; `verdicts` has one entry a loop that ended, `{loop: 'specification' | 'scenarios', outcome,
reason, passes, rounds_used, open, uncovered}`, the last two counts (D11). After a close also
`progress`, `decisions`, `next`, and `status` is the checkpoint's. One literal and `end(word, why)`
build it on every path, as in `story.js`; R2 adds `next` alone.

| | Path | Result |
|---|---|---|
| R1 | A bad argument (3.1) | `failed`, naming it; no agent |
| R2 | The survey answers nothing twice; `ok` false or an unmet precondition, no `run_id`; `vsdd` not found | `blocked`: its `error`, else the unmet rows, else `NOT_ON_PATH_SUMMARY`; `next` the survey's |
| R3 | `ok` false with a `run_id`; an unknown limit key; an exception | `end('failed')`: closed with `--outcome failed` |
| R4 | Unreachable (the typed survey refuses it): not coded | none |
| R5 | A producing step not `done`; of the parallel three, the first in stage order once all ended | `end('failed')` if its status is `failed`, else `end('blocked')`; its `summary` |
| R6 | No usable feasibility judgement | `end('blocked')`, M2 |
| R7 | `ux` is to run and `config.frame.ui` is no boolean | `end('blocked')`, M3, before the parallel three |
| R8 | The check: `ok` false; failing after two fix rounds, or with nothing to route; no items | `end('blocked')`: its `error`; its `failures`; M1 |
| R9 | A loop: a reviewer `blocked`; no result, or another commit; a fixer stopped, or the check fails after a fix round | `end('blocked')`; `end('failed')`; `end('blocked')`, the scenario loop's in the script's own words |
| R10 | Both loops ended `converged`, or `blocked` with `cap` | `end('done')`; a `partial` answer with no decision gets M4 as `summary` |
| R11 | The close prints nothing twice | `failed`, "...the run lock may still be held." |

Messages; none names a command, so none has a remedy to run. M1 "vsdd gate spec printed no review items
(metrics.items)." M2 "The architect returned no feasibility judgement (data.feasibility)." M3 "The
survey did not say whether the product has a UI (config.frame.ui)." M4 "The review ended (<outcomes>),
but the checkpoint answered partial and opened no decision."

**3.3 The steps.** `gate(p)` = `gate spec --only <p>`, with `--cycle <s.cycle>` when that passes
`safe()`; a step with a closing runs through `gated()`. A loop's review and fix steps carry `loop: 1`,
`pass: k`; those of the scenario loop have subject `scenarios`, every other step `unit`. Every non-clerk
task opens with W: the specification directories and the brief's path; the review rules path when set;
under `config.frame.amendment`, "This run amends an approved specification: change what the brief and
the direction ask; retire, never delete."; `config.guidance` and `config.revise.note` as "Direction
from the person". Only the product-owner and the scenario-reviewer are told `HD`; the
scenario-reviewer is told no other directory but `PD`. No step's `summary` goes to another step.

| Stage | Step: agent, method | Task adds | Closing; data |
|---|---|---|---|
| survey | `survey`: clerk | `vsdd survey spec [--repo <r>] [--guidance-uri <e>] --wait 540 --json` | `S_SURVEY` |
| intake | `intake`: product-owner; `intake-retry1`: architect; both `intake` | the sources; "with nothing of your scope, write nothing and return no stage" | `S_INTAKE_DATA` |
| domain; contracts | `domain`: product-owner, `domain-spec`; `contracts`: product-owner, `requirements` | the research directory | |
| architecture | `architecture`, `properties`: architect, `architecture`, `verification-properties` | "Scope: full." | 3.4 reads `data` |
| feasibility | `feasibility`, `feasibility-retry<k>`: architect, `feasibility`; `feasibility-contracts-r<n>`: product-owner, `requirements` | the issues | |
| assessments | `assessments-clones`, `assessments`: architect, `clone-assessment`, `port-assessment` | its list, or "not in hand"; the analysis directory | |
| scenarios | `scenarios`: product-owner, `holdout-scenarios` | `HD` | `gate(scenarios)` |
| ux | `ux-spec`, `ux-design-system`, `ux`: ux-designer, `ux-spec`, `design-system`, `design-variants` | `ux`: the paths `ux-spec` wrote, else "every screen under `UD`"; `variant` | |
| checks | `checks`, `checks-<n>`: clerk; `checks-fix-<method>-r<n>`: 3.5's row | `vsdd gate spec [--cycle <c>] --wait 540 --json`; the row's findings, of held ones the count | `S_GATE`; `gate(part)`, `S_FIX_DATA` |
| review, specification loop | `review-specs-<part>-p<k>`: adversary, `review-specs`; `review-ui-p<k>`: ui-reviewer, `ui-review`; `fix-<method>-p<k>`: 3.5's row; `checks-p<k>`: clerk | 3.5 | `S_REVIEW_DATA`; `gate(part)`, `S_FIX_DATA` |
| review, scenario loop | `scenarios-check`, `fix-scenarios-p<k>`: product-owner, `holdout-scenarios`; `review-scenarios-p<k>`: scenario-reviewer, `review-scenarios` | 3.5 | `gate(scenarios)`, `S_FIX_DATA`; `S_REVIEW_DATA` |
| close | `close`, `close-2`: clerk | `vsdd checkpoint spec --run <id> [--outcome failed] --json` | `S_CLOSE` |

**3.4 When a stage runs.** `STAGES` = `intake`, `domain`, `contracts`, `architecture`, `feasibility`,
`assessments`, `scenarios`, `ux`, `checks`, `review`. `todo(name)`: with `only`, the name's stage is in
it; else the name is not in the survey's `done` and no intake of this run covered it.

- intake: with `sources`. Accepted in `covers`: from the product-owner `domain`, `contracts`,
  `scenarios`; from the architect `architecture` (which skips `properties` too), `assessments`;
  anything else is logged and ignored.
- feasibility: `feas` is this run's `architecture` judgement, `{ok: boolean, issues: array}`, else none.
  It runs when `feas` is in hand and not `ok`; or none is in hand and the architecture step ran, `only`
  names the stage or `config.revise.stage` is it: then the architect judges first. At most 2 rounds
  while not `ok`: the product-owner, then the architect's next name. No judgement: R6. Still not `ok`:
  the run goes on.
- assessments, scenarios, ux: one `parallel()`. The clone step runs unless `clones_required` is an
  array of length 0, the port step unless `port_candidates` is; the last that runs is named
  `assessments`. `ux`: three steps when `config.frame.ui` is true, none when false, else R7.
- checks: when `todo('checks')` or `todo('review')`. The clerk, at most 3 times; `ok` false: R8;
  `passed`: `set = {sha, items: metrics.items}`; else 3.5's groups, at most 2 rounds.

**3.5 Routing and the loops.** Two tables in `SJ`, JSON literals that `SC` reads from the text.
`PARTS`, `[part, directory, owner]`: product `.factory/specs/product` product-owner; architecture
`.factory/specs/architecture` architect; ux `.factory/specs/ux` ux-designer; scenarios
`.factory/holdout` product-owner; tasks also name `.factory/research` and `.factory/analysis`. `FIXES`,
`[prefix under .factory/, method, kind]`, the first match wins: `holdout/` holdout-scenarios;
`specs/product/domain/` domain-spec; `specs/product/` requirements; `specs/architecture/properties/`
verification-properties; `specs/architecture/assessments/port-` port-assessment;
`specs/architecture/assessments/` clone-assessment; `specs/architecture/` architecture;
`specs/ux/design-system/` design-system; `specs/ux/` ux-spec.

- `place(f)`: `location.path`, or the `spec_ref` of a `coverage` finding; `\` read as `/`; an absolute
  path cut at its last `/.factory/`; a leading `.factory/` cut; `.` and empty segments dropped, `..`
  resolved; a path that leaves the root has no place.
- `shown(f)`: its place lies under the directory of `product`, `architecture` or `ux`. Any other
  finding is **held**: its text goes to the product-owner alone, its claim to no reviewer of the
  specification loop. Nothing the prelude's `walled()` holds is shown (RW P3).
- `row(f)`: held: the first row. Else the first matching row whose part `f.owner` owns; else that
  owner's last row; an owner that is none of the three: the first matching row.
- A fix step is one a row, in table order, by the part's owner, closing with `gate(part)`, given its
  blocking findings and at most 10 advisory ones of the row.

Both loops pass `holder: true` (RW P3): the script routes held findings itself. Specification
loop: `converge({perimeter: 'spec', subject: unit, cap: RUN.limits.passes, used: s.rounds_used,
waived: s.waived, review, fix})`, no `arbitrate`. `review`, one `parallel()`: an
adversary for each of the three parts whose `set.items[part]` is not empty, and the ui-reviewer (lens
`heuristics`) when `set.items.ux` is not empty. Each is given its items (paths relative to
`<dir>/.factory`), the commit `set.sha`, its uncovered items and the claims of findings it raised (a
coverage claim: the adversary of the item's part; a raiser that does not run: the first adversary).
An item is missing unless an adversary's row marks it `checked` or `not_checkable`. `fix`: the groups,
then `checks-p<k>`; a step not `done`, or a check that does not pass, stops the loop (R9); a passing
check replaces `set`.

Scenario loop, run second: subject `scenarios`, `used` N4's number, else 0. `scen = {sha, items}` is the passing
`spec` entry of this run's `scenarios` step, else of `scenarios-check` ("Run the closing command; fix
what it names."); `items` is `metrics.items.scenarios`, an array, else R8. `review`: one
scenario-reviewer, given `PD`, `HD`, the items, the claims and `scen.sha`. `fix`:
`fix-scenarios-p<k>`, whose passing entry replaces `scen`.

**For the tool** (S3): beside the stages the survey may list `properties`, `ux-spec`,
`ux-design-system`, `assessments-clones`; `checks` and `review` leave no record of that name.
**Changed promises.** None.

## 4. Interfaces this unit needs

**In the code at the base** (each opened). `next/workflow-lib/prelude.js` 3374 to 3681: `RUN`,
`applyLimits`, `safe`, `enc`, `parseArgs`, `relay`, `step`, `gated` (passes when the first entry of
that gate has `passed` and `sha === r.head`; a retry is `<name>-retry<n>`), `converge` (without
`c.arbitrate` the cap ends `blocked`, `cap`; `REACH.spec` holds every scope; a coverage finding has the
item in `spec_ref`), the six `S_*` literals of 3.3. `WF/story.js`: the frame of 1.2.
`S/steps.py::_identity` stores an empty subject, as `_`. `C/dispatch.py` takes `--json` and `--wait`
before any command. `TW/harness.mjs::validateValue` passes keys a schema does not name. The universal
tests run `SJ` by its profile (RW P1: `frame: {ui: false}`); test 6 needs a
non-clerk call: `domain` runs before any need below is read.

**Seams with base units,** through the real code, in `LT`: `survey-plan` (`seam::stages`), `gate-plan`
(`seam::commands`), `verdicts-rest` (`seam::rebuild`), the agents (universal 6; `contract`).

**Needs returned,** none built around; each has its loud path in 3.2.

- N1: `metrics.items` of `vsdd gate spec`: built here, H1 (RW S5).
- N2 to N5: `survey-build`'s (RS P9), as RW S1c and S1d: `config.frame.ui` (N2); `review` and
  `checks` judged with no step record (N3); `config.frame.scenario_rounds_used`, absent: 0, a
  stated limit (N4); `covers` read from both intake records (N5).
- N6: After `verdicts-rest` and `rules-order` (the rule stores a scenario-reviewer's findings).
- N7, `survey-build` 3.5: `worktrees.unit_tree(root, "spec", "")` is the project root; at the base
  every located `review-specs` finding is refused `step-results/tree_unknown`.
- `X/test_survey_build__wf_spec.py`, written, not run, as RW S1 lays it out: N7's finding through
  `run_hook` (`ORDER.md` 6.4); a real survey, `dump fresh`'s records and a real checkpoint
  (`needs_human`, decision `spec`): S1c is listed.
- `prelude`: After; RW P1, P3, P5.

**One home.** Read, not retyped: tiers, schemas, the verdict rule and the relay text (the prelude). New
shared names, home `SJ`: `PARTS`, `FIXES`, `STAGES`, the subject `scenarios`, the step names of 3.3;
`tie::tables` holds each table to its home.

**Facts about tools.** Node 24.21.0, in the scratch directory: universal test 1's pattern
`/(^|\W)(require|process|fetch|module)\s*(\.|\()/` answered `true` for `// the criticality of each
module.` and `false` for `the module map`: no string or comment of `SJ` puts `.` or `(` after one of
those four words.

## 5. Design decisions

- **D1.** `only` runs exactly the named stages, done or not; naming `review` runs `checks` first: the
  review takes its commit and items from a passing check.
- **D2.** Step names follow `survey-plan` D1; a stage of several steps reports each, so a kill between
  two resumes at the second; both intake steps read as `intake`.
- **D3.** A review unit is a part of `vsdd gate spec` with files in scope.
- **D4.** The commit a pass reviews is the `sha` the cross-set check printed, measured again after
  each fix round; the scenario loop's is that of `gate(scenarios)`.
- **D5.** The specification loop runs first, never beside the scenario loop: a contract fix changes
  what a scenario must expect.
- **D6.** A fix goes to the planner the finding names in `owner`, under the method that wrote the
  file (`FIXES`).
- **D7.** The ux stage runs its three steps every time: "none exists" and "complex screens" are facts
  on disk.
- **D8.** Feasibility is settled in the run that wrote the architecture, unless a person names it.
- **D9.** The ui-reviewer's lens is `heuristics`, the one its method defines without a product.
- **D10.** `variant` is a design variant the person already prefers; only the `ux` step reads it.
- **D11.** The result's `verdicts` hold counts: it reaches a session denied `holdout`.
- **D12.** The `scenarios` step closes with `gate(scenarios)`: only a caller that reads `holdout` can
  be told the scenario items.
- **D13.** `data.feasibility`, `clones_required`, `port_candidates` stay untyped (`schemas` Q1, D40)
  and are read with a type test.

**5.1 When it cannot measure, and input it does not expect.**

What cannot be measured ends on R2 to R11, never on `done` (`end::*`, `checks::examples`,
`loop::stops`, `scen::items`). Beyond them:

| Input | Result | Test |
|---|---|---|
| `config.frame` absent or no object | no amendment line; R7 at `ux` | `ux::frame` |
| `covers`: a name the agent may not claim, a non-string | ignored, logged; the stage runs | `intake::covers` |
| No `data.feasibility`, or a wrong type; a list that is no array | the architect is asked, then R6; its step runs | `feas::examples`, `assess::examples` |
| A finding with no path, a path outside the three directories, an owner that is no planner | held; routed by `row` | `route::owner`, `walls::prompts` |
| `sources` empty, 21 long, a non-string; `only` unknown; `variant`, `repo` unsafe | R1 | `args::refused` |
| A guidance with quotes, `;`, `*`, a newline; a source with a space and `é` | one encoded segment; verbatim in JSON | `args::forms` |

No broad `except`: the one `catch` is R3's.

**5.2 Kill points and shared state.** The script writes nothing; the lock is the survey's. A kill
leaves the run to the next survey (S3). What then runs is one table, `todo` of 3.4: (in `only`) run;
(no `only`; in `done` or covered) skip; (else) run. `resume::done` stops after each stage and runs
again.

**5.3 Destructive actions.** None: the script writes nothing.

**5.4 Text the unit reads but does not control.** All closed.

1. A finding's path decides who sees its text: a grant. Grammar: `place` and `shown` of 3.5; anything
   else is held. Second checker: `vsdd.project.path_class` (`wall::differential`).
2. A finding's `owner` and path choose a fix step: no grant. Grammar: `row`.
3. `covers`, the untyped fields, `metrics.items`, `done`, `config.frame`: typed reads (5.1).

## 6. Findings

None is assigned to W4 (`rewrite/findings/triage/widen-wave3.json`, the ledger). Of
`AU-S2-01` (`story-rest`'s): part 5 for `spec.md` is made here. The unit writes: WS-1
(B4a: a script's head is still a copy; one prelude helper each for the survey and the close); WS-3
(S3: N2, N4, N5); WS-4 (S3: N3); WS-5 (`S5P-N2`: D13). WS-2 is built: H1.

## 7. Tests

`SC` exports `runSpec({args, survey, steps, gates, close})`, `contract(run)` and `SCENARIOS`; `node SC
dump <name>` prints each loop's `{subject, cap, items, calls: [{agent_type, result}], verdict}`, `node
SC tables` the three tables. `<g>::<n>` is a test of `ST`, or `test_<g>_<n>` of `LT` where marked.

| Test | Proves | Break |
|---|---|---|
| `path::fresh`, `::no_ui`; `contract`, on every scenario | row 1; each call is a row of 3.3 by name, agent, method and roster tier; its files exist; the method names its `data` keys and gate | drop `properties` |
| `args::forms`, `::refused` | 3.1, R1 | fold `only=` into the guidance |
| `intake::covers` | the product-owner covers three: skipped; it claims `architecture`: ignored; the architect's `architecture` skips `properties`; `../x`: ignored | take any name |
| `resume::done`, `::revise`; `only::examples` | row 4; D1: none; `review` (the check runs too); `domain` with all done; unknown | run a done stage |
| `feas::examples` | `ok`: no step; `ok` after round 1; not after 2, the run goes on; none in hand and named: the architect first; none at all: R6 | a third round; absent read as `ok` |
| `assess::examples`; `ux::frame` | both `[]`: none; clones only: one step, named `assessments`; both: two; a list absent: its step runs. True: three; false: none; absent: R7 after `domain` ran | skip on absent; default false |
| `checks::examples` | passes at once; after 1 round; after 2; a third failure: R8; `ok` false; with and without `metrics.items` | a third round; pass on `ok` false |
| `route::owner`, `::method` | each row of `FIXES` by hand; an owner that does not own the path; no planner; no path; a coverage finding | route by the path's owner |
| `walls::prompts` | universal 10's marker in a scenario-reviewer finding and in adversary findings under `HD`, reaching it by `..`, with no path: only product-owner and scenario-reviewer prompts hold it; no held claim reaches an adversary; no scenario path in the result | show a held claim |
| `wall::differential` (`LT`) | over 200 generated paths, `shown` only where `path_class` gives a specification class; equal for plain paths; nothing `walled()` is `shown` | match before `..` resolves |
| `loop::clean`, `::fixed`, `::cap`, `::used` | passes 3: clean at 1; fixed at 2; open at 3: `blocked`, `cap`, no arbiter, the run closes; `rounds_used` 2: one pass; 3: none | `cap + 1` |
| `loop::units`, `::regate`, `::stops`; `scen::items` | units by items; claims to their raiser; `skipped` is missing; a new `sha` after a fix round; each stop of R9; `scen` from `scenarios`, from `scenarios-check`, none: R8 | keep the old `sha`; `failed` for a blocked fixer |
| `end::precondition`, `::survey_lost`, `::not_on_path`, `::tier`, `::limit`, `::close_lost`, `::throw`, `::not_closed`; `result::schema` | R2 to R4, R10, R11; every path's result against the shipped schema | no second ask; drop `counts` on R1 |
| `tie::tables` (`LT`) | `PARTS` against `gate_spec.PARTS`, the class globs, the planner rows' `write`; `FIXES` against `AF`'s method lists and the kinds' globs; `STAGES` holds the frame's gated stage | retype an owner |
| `seam::stages` (`LT`) | a real `survey spec`, `dump fresh`'s records stored: `FR.done.stages` lists each producing name of 3.3 and the covered stages | rename `properties` |
| `seam::commands` (`LT`) | the command forms through `dispatch.main` as their callers: never exit 2, gate `spec`; H1 as RW S5 words it | drop `--cycle`; list `scenarios` for every caller |
| `seam::rebuild` (`LT`) | for `fresh`, `fixed`, `cap`, `coverage`: `verdicts.rebuild(..., perimeter="spec", workflow="spec")` gives each loop's `outcome`, `reason`, `passes`, `coverage_missing` | one subject for both loops |
| `node` (`LT`) | `ST` passes under pytest | any break above |

Universal tests 1 to 13 run on `SJ` by its profile (RW P1). Environment: the template's; the seam
projects sit under `tmp_path`, one path with a space and `é`. While working: `node --test
tests/workflows/{spec,universal}.test.mjs`; `pytest tests/lint/test_spec_workflow.py
tests/lint/test_roster_lint.py tests/hooks/test_ordinary_commands.py`, and `gate-plan`'s `gate
spec` tests, unedited.

## 8. Order of work, and what the builder returns

Before starting: the base holds `prelude`, `survey-plan`, `gate-plan`, the six agent units (the six
agent files and fifteen methods of 3.3) and, by N6, `verdicts-rest` and `rules-order`; a missing one
stops the builder, who reports. Order: `SC` with `contract`; H1; `SJ` stage by stage with its tests,
`tools/build.py` after the first save; the loops; `LT`; the corpus entries; the cross test; `SP/workflows/spec.md`, then
`python3 -B rewrite/tools/spec_lint.py`; the whole suite and `tools/check.py static` once. Traps:
section 4's fact; each `RUN.tier` line ends its line; the body declares no prelude name (`brief` is
one) and holds no `agent(` and no tier key. Return: the template's seven items; findings into
`extra-widen-wf-spec.json`.

**Open questions.**
1. The user: D10, what `variant` means; the spec names the argument and says nothing more.
2. Probe P10-6: does a real step whose schema leaves `data` an open object return the keys its
   method names? Yes: D13. No: two schemas join the registry and `SJ` passes them (`schemas` Q1).
