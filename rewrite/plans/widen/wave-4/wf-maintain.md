# Unit plan: `wf-maintain` (wave 4)

Package W11. Brief `rewrite/spec/packages/W11.md`; spec `SP/workflows/maintain.md`. Base: trunk
`1793a9c7` and the stack's top `bed6f074`. Paths as
`../ORDER.md`; `SP` = `rewrite/spec`; `FR` = `S/surveys`; `MJ` = `WF/maintain.js`; `MR` =
`FR/row_maintain.py`; `PRE` = `next/workflow-lib/prelude.js`; `HM`, `UT` =
`TW/{harness,universal.test}.mjs`; `W3` = `../wave-3`; `RS` = `W3/RESOLUTIONS-state.md`; `R4` =
`RESOLUTIONS-state.md`; `x::n` is a test of section 7.

**Planned against.** Code at the stack's top, opened: section 4's first paragraph and facts.
Promises, corrected at the cut: `W3/survey-build.md` 3.1 to 3.3, 3.5, with
`W3/ORDER.md` 6.1 (promise 5) and `RS` P9 (c); `W3/gate-sweep.md` 3.2 to 3.4; `W3/story-rest.md`
3.1; `prelude`'s fourth round; in this wave `team-claims.md` 3.3,
`origin-report.md` 3.5, and `RX` = `RESOLUTIONS-workflows.md` here: its P1, P2, P4, P7, P9 and
P10 are part of this plan.

## 1. Scope

**1.1 Built by this unit.** `MJ`, the `maintain` workflow: the sweeps the survey names, the fix
stories of `vsdd story new-fix --maintain` through `runStories()`, the close. `MR`, three rows of
the frame tables: the sweeps due, with their inputs, in the survey's answer; the one batched
`merge` decision of a run (G4B-7).

**1.2 Already there.** Nothing of W11 but its roster row, its `step-methods.toml` rows and the
two `maintain` keys; `D/newfix.py` and 3.3's methods are built.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| A hub; flags; claims; u14, u15 | `hub-state`, `flags-jobs`, `team-claims`, `origin-report` (4) | No script change: `repo` goes to the survey as `--repo`; N4, N5 held (`open::survey`, `stories::calls`) |
| A route row for a maintenance cycle with an undelivered fix story; `status` showing a story's decision under the batch | S3, S2c: WM-2 | The packet names `/vsdd-factory:maintain` (`mb::remedy`) |
| The report naming an unfinished sweep and the evaluator's scores; the integration worktree for a product sweep | S3, G1: WM-3, WM-4 | `sweeps.unfinished`, `findings.scenarios` (`path::unfinished`) |
| `MR` at a hub (it reads `ctx.root`; `hub-state` 3.6 keeps the member on `ctx.site`) | `hub-run` (5) | The base's survey refuses a hub first (`mr::hub`) |

**1.4 Ordinary use.** No shell text is read; the clerk's commands join the corpus.

| # | Must work (what leads there) | Test |
|---|---|---|
| 1 | `/vsdd-factory:maintain`, no cycle open: sweeps, fix stories delivered | `path::fixes` |
| 2 | Beside a product cycle, or `report_only=true`: sweeps only | `path::report_only` |
| 3 | `sweeps=docs-drift,accessibility`, words, the object form | `args::forms` |
| 4 | Stories wait: one `merge.maintain`; `vsdd decide merge.maintain approve` and the command again merge each; `reject` descopes them | `mb::remedy`, `path::waiting` |
| 5 | The command again after a kill | `resume::table` |
| 6 | A sweep that stops or cannot start: the others finish, the result names it | `path::unfinished` |
| 7 | The corpus entries through the real hook runner; `MJ` under u1 to u15 | `TH/test_ordinary_commands.py`; `UT` |
| | **Must be refused** | |
| R1 | A sweep name that is none; `report_only` neither word | `open::usage` |
| R2 | An unmet precondition, a missing tool, a refused survey | `open::survey` |
| R3 | A survey whose `config.frame` holds no usable `report_only`, `sweeps`, `skipped` | `open::frame` |
| R4 | An answer to `merge.maintain` given for other patches | `mb::stale` |

## 2. Files

**New.**
- `MJ`: a meta shaped as `WF/story.js`'s: `name: 'maintain'`, phases `Survey`, `Resume`,
  `Sweeps`, `Fixes`, `Close`; then section 3's body. ASCII; no `S_*` literal, no `workflow(`, no
  `agent(`, no tier name, no clock.
- `TW/maintain_scenario.mjs`: `runMaintain`, `SCENARIOS`, `frame(extra)` (3.5's, nine sweeps),
  `contract(run)` (every call against 3.3: agent, method, roster tier, schema, an identity with
  no `loop` or `pass`), `UNIVERSAL = {args: {}, text: '', survey: (s) => ({...s, config:
  {...s.config, frame: frame()}}), children}` (`RX` P1's child); the forms `dump`, `replay`,
  `batch` behind `isMain`. A canned `config` is `HM.surveyConfig(extra)`.
- `TW/maintain.test.mjs`; `T/lint/test_maintain_workflow.py`; `MR`; `U/wf_maintain_project.py`
  (on `U/{survey_build_project,sweep_project,delivery_governed_fixtures}.py` as built; a path
  with a space and `é`; no record JSON by hand); `U/test_wf_maintain_{rows,batch,seam}.py`;
  `X/test_team_claims__wf_maintain.py` (not run).

**Extended.** `TH/cases/ordinary-commands.toml`: `wf-maintain-1` to `-5`, the clerk,
`where = "root"`, each `vsdd -C {root} ... --json`: `survey maintain --wait 540`; that with
`--report-only`; `story new-fix --maintain --run r-1`; `checkpoint maintain --run r-1`; that with
`--outcome failed`. An entry the base blocks, and a landed test that holds `FR`'s rows as a
closed list, are reported: neither is added or edited.

**Generated** (`tools/build.py`): `MJ`'s stamped region; the row `maintain` of
`H/workflow-scripts.toml`. **Bytes shipped:** about 153,000: the stamped prelude (124,337 at the
stack's top), a body of about 17,000, `MR` about 11,000, a manifest line.

**Story-path statements changed.** None. `MR`'s rows run in every frame, `story` included: each
returns at once unless `ctx.frame.workflow == "maintain"` (`mr::other_frames`).

**Spec file,** `SP/workflows/maintain.md`. (1) Arguments: "`sweeps` is the main argument: sweep
names, the headings below in lower case with hyphens for spaces; `report_only` is `true` or
`false`." (2) For "each returns sweep data": "The survey names the sweeps that are due, each with
its inputs, and says why each other one is not. A sweep returns sweep data, except
`holdout-eval`, which returns holdout data, and the two researcher sweeps, which write a research
report." (3) "Dependency triage and post-release signals follow the measured job: when its
`audit` check failed, and when its `collect` check passed with files; the three sweeps that run
the product follow it too. Stories admitted in an
earlier run are delivered before the sweeps. A sweep that does not finish does not stop the
others; the result names it." (4) Sections "The merge batch" (3.6, 5.2's table), "Step names"
(3.3).

**Not touched.** `PRE`, `HM`, `UT`, the toys, `WF/story.js`, `tools/`, `survey-build`'s files,
`S/decisions.py`, `D/`, `G/`, `P/{agents,methods}/`, `SP/tables/`: a need there is a finding. No
new file holds the prelude's markers.

## 3. Interfaces this unit provides

**3.1 Starting a run.** `/vsdd-factory:maintain [sweep names] [report_only=true] [repo=<r>]`, or
an object (`sweeps` a string or an array). `parseArgs(args, 'sweeps', ['sweeps', 'report_only',
'repo'])`.

**3.2 The result.** One function, `result()`, on every path: `workflow: 'maintain'`, `subject:
''`, `status`, `summary` (600 at most: the script's words over the counts, or a tool's `error`),
`progress`, `decisions`, `next`, `counts: {agents, spikes}`, `agents` and `spent` (`RX` P2),
`report_only`, `sweeps: {ran: [names], skipped: {name: reason},
unfinished: {name: word}}`, `findings: {total, fixable, scenarios}`, `stories: {started,
delivered, waiting, stopped, skipped}`; zeros and empties where a stage did not run.

| | Path | `status` |
|---|---|---|
| A | R1, no clerk call: "`<x>` is not a sweep; the sweeps are <names>."; "report_only is true or false." | `failed` |
| B | The survey silent or refusing on usage (`workflow` empty): asked once more. `ok` false or a precondition unmet, no `run_id`: the first 600 characters of `error`, `next` the survey's; the missing tool: `NOT_ON_PATH_SUMMARY` | `blocked` |
| E | A refusal holding a `run_id`; an unknown limit key; a throw; a thunk of `parallel()` that threw. No usable `tier_override`; R3 | the checkpoint's, asked with `--outcome failed`; the last two, without |
| G | Report-only: the sweeps. Else sweeps, `new-fix`, stories | the checkpoint's |
| H | The checkpoint silent twice | `failed`, `WF/story.js`'s sentence |

From E on `status`, `progress`, `decisions`, `next` are the checkpoint's. No exception leaves the
script; `MR` raises `FR.Stop` alone. **Changed promises.** None.

**3.3 The steps.** Subject `''`. An agent task opens "Maintenance sweep <name>. Sweep name:
<name>. Tree root: <frame.tree>." and adds its `inputs` as JSON, "(<n> more not listed)" after a
list `MR` cut. A step bears its sweep's name, but the evaluator's. Data: `S_SWEEP_DATA`, but
`S_HOLDOUT_DATA` for the evaluator and none for the researcher.

| Sweep; due (`MR`); `inputs` | Agent, method | Task adds |
|---|---|---|
| `measured-sweeps`; always | clerk, `S_GATE` | `vsdd gate sweep --run <id> --wait 540 --json` |
| `dependency-triage`; always | security-reviewer, `security-review` | "Scanner output: <checks.audit.output>. Review rules: <config.review_rules or none>. No diff, no item, no claim." |
| `docs-drift`; `paths.docs` not empty; `docs`, `source` | technical-writer, `docs-drift` | "Documentation paths", "Source paths" |
| `pattern-consistency`; a `project-conventions` entry; `conventions` | code-reviewer, `pattern-sweep` | "Conventions" |
| `scenario-freshness`; an `active` `holdout-scenario`; `batches`, `scenario_dir`, `scenarios`, `contracts` | `scenario-freshness-b<i>`: holdout-evaluator, `holdout-eval` | "Scenario ids: <batch i>. Scenario directory. Subject: maintain." |
| | `scenario-freshness`: scenario-reviewer, `review-scenarios` | "Scenario paths", "Contract paths", "Each scenario is an item; no claim." |
| `accessibility`; `project.ui`; `ux`, `design_system` | ui-reviewer, `ui-review` | "Lens: accessibility. Subject: maintain.", the lists, "No item, no claim." |
| `design-drift`; a `design-system` entry; the same | ui-reviewer, `ui-review` | "Lens: design drift." and the same |
| `risks-and-assumptions`; a `domain-spec` file named `assumptions*` or `risks*`; `domain` | researcher, `risk-sweep` | "Domain specification paths; judge every risk and assumption in them." |
| `post-release-signals`; a `[[discover.source]]`; `brief` | researcher, `discovery` | "Kind: feedback. The post-release step. Input paths: <checks.collect.files>. Brief: <path or none>." |
| `survey`; `new-fix`; `close`, `close-2` | clerk; `S_SURVEY` twice, `S_CLOSE` | `vsdd survey maintain [--report-only] [--repo <r>] --wait 540 --json`; `vsdd story new-fix --maintain --run <id> --json`; `vsdd checkpoint maintain --run <id> [--outcome failed] --json` |

**3.4 The order.** One table `SWEEPS` and one loop. `S` is `frame.sweeps`, narrowed to the names
asked for when any was; a step whose name is in `done` is not run. Report-only runs stage 2
alone: such a run holds no lock.
1. *Resume.* `runStories(s.units.filter(starts))`; `starts = (u) => u.position !== 'delivered' &&
   !(u.blocked && u.blocked.open)`.
2. *Sweeps.* One `parallel()` over the measured relay (when `S` holds it, a follower or a tree
   sweep, or no sweep but the researcher's: their run could not close, `RS` P9 c, WM-5) and every
   step of `S` that needs nothing of it. Then one over the followers:
   `dependency-triage` when `g.metrics.checks.audit.passed === false`; `post-release-signals` when
   `checks.collect.passed === true` and `files` holds a string; the tree sweeps
   (`scenario-freshness`, `accessibility`, `design-drift`) when the relay's `ok` is true, for they
   run the product in the tree the gate's job makes and resets (`RX` P9; F5). Never nested. A step
   not `done`: its sweep in `unfinished`, with its status. A thunk that came back `null`: the run
   `failed`, once its siblings are in. A follower whose check is in `metrics.skipped`: `skipped`,
   with that reason; whose check, or the relay, cannot be read: `unfinished`, as `unmeasured`.
3. *Fixes.* The `new-fix` relay; `ok` false: `blocked` with its `error`; else `runStories()` over
   its units that `starts` and were not started in 1.
4. `end('done', ...)`: the close.

**3.5 `MR`: the frame row,** `Row("survey", "answer", "maintain_frame", frame_row)`. It adds to
`ctx.output["config"]["frame"]`: `tree`, `str(worktrees.unit_tree(root, "maintain", ""))`;
`sweeps`, `[{name, inputs}]` in `SWEEPS` order for each row that is due and, when `maintain.sweeps`
is not empty, named there; `skipped`, `{name: reason}` for the rest, and `not a sweep` for a
configured name of no row. `SWEEPS` is `((name, fn), ...)`, `fn(root, config) -> dict | str`:
`inputs`, or the reason. Paths are absolute, from `catalogue.entries(root, <kind>)`; `batches` is
`gate_wave.batches_of(<active ids>, holdout.batch)`; a list over `LIST_MAX = 200` is cut, with
`inputs.truncated`.

**3.6 `MR`: the merge batch,** the decision `merge.maintain` of the run's cycle.
`waiting(root, cycle) -> list[dict]`: the cycle's `open` decisions of kind `merge` with id
`merge.<S>`, `S` fitting `project.STORY_GRAMMAR`, whose story closure holds `delivery.state ==
"awaiting_merge"`; by id. `batch_digest(records) -> str`: SHA-256 of the sorted lines
`<id>\t<record digest>\n`. The batch names its stories in `accepted` (their decision ids) and
binds their patches in `digest`: a story's own decision carries `delivery.patch_id` as its
digest. It *holds* when every id of `accepted` reads as such a record of
that cycle and the digest over them, as they stand, is the batch's.
- `Row("checkpoint", "decide", "maintain_batch", open_batch)` (D3): by 5.2's table it opens the batch
  through `packet.open_unit_decision(root, cycle=, kind="merge", unit="maintain", detail=, run=,
  digest=, accepted=)`, takes out of `ctx.opened` the rows the batch names and appends its own:
  the answer and the notification name one decision. `detail`: a `summary`; `changed`, "<S>:
  <delivery.detail>" a story; `recommended`, M1.
- `Row("survey", "begin", "maintain_batch", apply_batch)`: when a lock entry names the run
  (`locks.lock_holder`) and the batch is `approved` or `rejected` and holds, each named decision
  still `open` is settled with the batch's choice: `decisions.settle_decision(root,
  "merge.<S>@<cycle>", choice, {}, "by merge.maintain", <the batch's settled_by_session>,
  settled_by=<the batch's>)`. `not_open` is skipped; another refusal is `FR.Stop(M3)`.

M1 "vsdd decide merge.maintain approve (or reject), then /vsdd-factory:maintain: the answer
reaches each story when that run starts". M2, first in `decided` of a batch opened over one that
does not hold: "merge.maintain was <choice> for other patches: that answer settled nothing". M3
"merge.maintain could not reach merge.<S>: <code>; run the command again".

## 4. Interfaces this unit needs

**In the code at the stack's top:** the prelude's functions as section 3 names them; `FR.{Row,
Stop, Ctx}`; `packet.open_unit_decision`; `decisions.{decisions_list, decision_read,
settle_decision}`; `cycles.closure_read`; `locks.lock_holder`; `catalogue.entries`;
`steps.store_step`. `story new-fix --maintain` answers the survey object, wants no `--round`,
opens or joins the maintenance cycle, refuses beside another cycle (`D/newfix.py`).

**Seams.** After units, real code at the cut:
- **N1 `survey-build`.** `survey maintain [--report-only]`; `config.frame.report_only`; `units`
  of the open maintenance cycle; `unit_tree`; the close of `RS` P9 (c), which must find the
  triage record this script leaves; a story's `merge.<S>` opened with its patch id;
  `admit_units` reading it (`seam::run`, `::close`, `mb::remedy`).
- **N2 `gate-sweep`** (GS-3). `metrics.checks.<check>.{passed, output}`, for `collect` also
  `files`; `metrics.skipped`; `findings`; `metrics.fixable` (`seam::run`).
- **N3 `prelude`.** u10 exempts a script whose test file names a test beginning `walls`.
- **Same wave. N4 `team-claims` 3.3,** as `RX` P7 quotes it: stage 1 of 3.4 is that first call;
  `X/test_team_claims__wf_maintain.py`, through the `batch` form. **N5 `origin-report` 3.5** (u14,
  u15): `UT` holds it.

**One home for each fact.** The sweep names: the headings of `SP/workflows/maintain.md`;
`MR.SWEEPS` and `MJ`'s table are tied to them, and `MJ`'s agents and methods to
`step-methods.toml` (`lint::ties`). **New shared names:** 3.3's sweep and step names;
`config.frame.{tree, sweeps, skipped}`; `merge.maintain`; `MR`'s names; `starts`, in each parent
script (WM-6).

**Facts about tools.** F1: `step()` never returns `null`; `HM`'s `parallel()` turns a throwing
thunk into `null`, as the platform's, which queues thunks past fourteen (item 102). F2: u6 wants
a step that is not the clerk's and the data fields in each method's Result, where they are. F3:
`decision_open` replaces its id's record;
`accepted_records` reads `spec` decisions only. F4: `checkpoint_decide` empties `ctx.opened`;
rows after one step run in module-name order. F5: `env start --subject maintain` runs in
`.worktrees/_integration` and refuses when it is absent. F6:
u1 refuses `require`, `process`, `fetch` or `module` before `.` or `(` anywhere in the body,
comments too.

## 5. Design decisions

- **D1.** A sweep's name is its heading, hyphenated; the argument, `maintain.sweeps` and the step
  share it.
- **D2.** The tool says which sweeps are due and gives their paths (3.5): the script reads no
  state. It decides only what the gate result says (the audit, the collection).
- **D3.** Rows, never a hunk (`RX` P10): `FR/maintain.py` is `survey-build`'s, then `hub-state`'s.
  If at the cut `child_stories` runs after `decide`, `open_batch` is registered after `closure`;
  if `mb::remedy` shows the base admitting units before `apply_batch`, the builder stops and
  reports it.
- **D4.** Each waiting story keeps its own open `merge.<S>`, as `survey-build` opens it
  (`decision-kinds.toml`); the batch is one
  more record, opened whenever a story waits, the only one the run's answer names. `mg::each`
  stands.
- **D5.** A step's or a child's result reaches no other prompt; the result carries counts:
  `holdoutFindings('maintain', scores, ...)` with `RX` P4's three thresholds gives one.

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| `frame` no object; `report_only` no boolean; `sweeps` no array, an entry without `inputs`, a name outside the table; `skipped` no object | `blocked`: "The survey answered no usable config.frame.<key>."; no sweep, no story | `open::frame` |
| The `sweeps` argument: `../x`, `é`, `*`, an array holding a number | A | `open::usage` |
| Gate result: `ok` false; `metrics.checks` no object; `audit.output` no string; `collect.files` not strings | `measured-sweeps` `unfinished` (`blocked`, `unreadable`); its followers `unmeasured`, not started | `sweeps::gate` |
| A step `blocked`, `failed`; `null`; `done` with `data` not as typed. A path with a quote, `$(`, a newline, `é` | `unfinished`; `failed` after the siblings; `unreadable`. JSON in one prompt, never a command | `path::unfinished`, `close::word`, `sweeps::paths_are_data` |
| `new-fix`: `ok` false; a unit with no id. The budget spent; a child that throws | `blocked` with `error`; `stopped`. `unfinished`, `skipped`; charged | `fixes::answers`, `stories::calls` |
| `MR`: `factory.toml` invalid, a file the catalogue cannot read; `maintain.sweeps` holding `../x`, `é`, a name twice | `Stop` naming it, never an empty list; `skipped`, once | `mr::faults` |
| `MR`: a decision or closure corrupt; `accepted` holding `merge.../x`, an id of no record or another kind; a story without `delivery` | `Stop`; the batch does not hold; not waiting | `mb::faults` |

No broad `except`: `MR` catches `(StoreRefused, StoreCorrupt, ArtifactError, ConfigError)`.

**5.2 Kill points and shared state.** The script writes nothing. Killed in a story stage: the
survey returns each admitted, undelivered story, and `new-fix` finds a story again by its
`source`. In the sweeps: a resumed run skips the names in `done` (`resume::table`).

The batch: one function over this table, called by both rows. `W` is `waiting()`; *spent*: every
named decision is settled.

| Batch | The survey, under the run's lock | The checkpoint |
|---|---|---|
| None | - | `W` not empty: opened for `W` |
| Open | - | `accepted` and digest are `W`'s, or `W` is empty: left; else opened again for `W` |
| Settled, holds, not spent | Each named decision still open is settled | Left: the next survey applies it |
| Settled, spent | - | `W` not empty: opened for `W` |
| Settled, does not hold | Nothing is settled | `W` not empty: opened for `W`, with M2 |

`apply_batch` writes one `settle_decision` a story, each under `flush.lock`. A kill between two
leaves a batch that still holds (a settled record keeps its digest): the next survey settles the
rest (`mb::kill`). `open_batch` writes through `decision_open` alone.

**5.3 Destructive actions.** Replacing the record `merge.maintain`: only by the table, never a
settled batch that holds and is not spent (`mb::keeps_answer`). A `reject` closes pull requests
through `survey-build`'s descope, whose proof is the
story's own rejected decision: `mb::stale` and `mb::faults` fail the batch's proof and see none
settled, no story descoped.

**5.4 Text the unit reads but does not control.** All closed.
1. No grant: argument text (a sweep name of the table, `true` or `false`, `safe(repo)`: an early
   block, the survey measures); `config.frame`, the gate result, the `new-fix` units, step data
   (typed as 5.1; paths are JSON in a prompt).
2. The batch record and the decisions it names: a grant. Grammar: 3.6's "holds"; anything else
   settles nothing. Second checker and differential: `mb::differential`, a function written from
   3.6's sentences over generated batches (status, `accepted`, digests, the named records'
   states), against what the real survey settles. Outside the grammar, one entry: WM-2.

## 6. Findings

The triage gives this unit none. Handed with no ledger entry (`ORDER.md`
3), recorded in `extra-widen-wf-maintain.json`:
- **G4B-7:** 1 the batch (3.6; `mb::*`); 2 the section of `maintain.md`. Both built.
- **GS-3:** the keys read (N2; `sweeps::gate`, `seam::run`); that `gate-result` does not require
  them is C1's. **WB-agents-reviewers-1:** section 2, item 2, widened to the researcher sweeps.
- **Written here.** WM-1 (S2a): `records/decision.md`, "`accepted`: for `merge.maintain`, the ids
  of the story decisions it settles". WM-2 (S3, S2c): the route row "a maintenance cycle holds an
  admitted story neither delivered nor descoped, and no decision is open: `maintain`"; 1.3's
  `status` line. WM-3 (S3): the report lists each due sweep with no done record, and the
  evaluator's scores. WM-4 (G1, S3): F5. WM-5 (A3): `risk-sweep` and `discovery` return no sweep
  data: their findings reach no fix story. WM-6 (B4a): `starts` belongs in the prelude.

## 7. Tests

Node tests in `TW/maintain.test.mjs`; `lint::` in `T/lint/test_maintain_workflow.py`; `mr::`,
`mb::`, `seam::` in `U/test_wf_maintain_{rows,batch,seam}.py`. A refusal test first shows the input
accepted.

| Test | Proves | Break |
|---|---|---|
| `result::paths` | 3.2: keys, types on every path, against `workflow-result`; under 2,000 bytes with ten stories | drop `spent` on A |
| `open::usage`, `::survey`, `::frame`, `args::forms` | R1 to R3; each remedy accepted; one call on a refusal that names its workflow; `repo` passed; text, object, array; a foreign `k=v` word refused as a sweep name | default `report_only` to false |
| `path::fixes`, `sweeps::worked`, `::gate`, `::paths_are_data` | row 1 in order, `contract(run)` empty; the examples below; 5.1's gate and path rows | triage, or a tree sweep, in the first batch; triage when `audit` is skipped |
| `path::report_only`, `stories::calls` | row 2, though the survey returns units; 3.4's two calls, no unit started twice, `agents` and `spent` with a thrown child | start the units; one call |
| `path::waiting`, `::unfinished` | counts by child status; row 6; `findings.scenarios`: scores 0.4 (must-pass), 0.9, 0.9 at the default thresholds give 2 | paste a child's summary |
| `fixes::answers`, `close::word`, `resume::table` | 5.1; 3.2 E to H; 5.2 | `--outcome failed` on `blocked` |
| `walls: no sweep's text reaches another step` | A marker in every finding, symptom and summary, and in a holder's spike question, is in no prompt or label outside `HM.HOLDERS` but that spike's runner, in no command, not in the result | put `r.summary` in `summary` |
| `lint::node`, `::build`, `::ties`; `UT` | the node file from pytest; `build(check_only=True)` clean, the manifest's `maintain` row `matches`; section 4's ties; u1 to u15, u2, u7 and u13 as `RX` P1 and P2 hold them | rename a sweep in one table |
| `mr::due`, `::faults`, `::other_frames`, `::hub` | the due examples through `bin/vsdd survey maintain`; 5.1; `survey story` as at the base; a hub: refused as at the base, `frame_row` not reached | due while `project.ui` is false |
| `mb::states`, `::remedy`, `::stale`, `::kill`, `::keeps_answer`, `::faults`, `::differential`, `::no_story` | 5.2's table cell by cell: none, one, three stories waiting; one of three rejected alone first. Row 4 as typed, through the real survey, checkpoint and `decide`; R4; 5.3; 5.4 (2). Through the real survey and checkpoint the open batch is listed once and read as no story's by each merge reader `RX` P10 names | settle without the digest; replace a settled batch; read `merge.maintain` as a story's |
| `seam::run`, `::close` | N1, N2: the real survey's frame read by the script (`replay`); its dumped sweep records, stored by `steps.store_step`, give the real `new-fix` one story a fixable finding and the real checkpoint its report and, for a critical triage finding outside `fixable`, `finding.maintain` | name the triage step `triage` |

**Worked: which sweeps run.** Nine due, none asked: nine. `sweeps=docs-drift`:
that step alone, no relay. `sweeps=dependency-triage`: the relay, then triage only when
`audit.passed` is false; `audit` in `metrics.skipped`: `skipped`, with its reason; `passed` true:
in neither list. `collect.passed` true with `files` `[]`: no signals step; one file: one.
`sweeps=accessibility`: the relay, then that step; the relay `ok` false: `unfinished`,
`unmeasured`. `sweeps=risks-and-assumptions`: the relay beside that step.
**Worked: due.** No scenario; one `retired`; one `active`: not, not, due. 13 active,
`holdout.batch` 12: two batches. `maintain.sweeps = ["docs-drift", "nosuch"]`: one sweep; eight
skipped as `not in maintain.sweeps`; `nosuch` as `not a sweep`.

Environment: the template's and `W3/ORDER.md` 6.4; caller markers from
`story_ready.write_caller` (`R4` P5); a seam test waits 120 s at most.

## 8. Order of work, and what the builder returns

**Before starting.** The base holds `prelude` (its fourth round), `origin-manifest-r4`,
`story-rest`, `survey-build`, `gate-sweep`, `delivery-governed`; this plan is first corrected for
what they built (N1, N2, D3).
**Trap:** F6.

**Order.** (1) `MJ`'s meta and opening; `uv run --no-sync python tools/build.py`. (2) The scenario
module; the node tests in table order. (3) `MR` with `mr`, then `mb`. (4) `seam`; the cross test;
the corpus. (5) The spec file; `python3 -B rewrite/tools/spec_lint.py`. While working: `node
--test` on `TW/maintain.test.mjs` and `UT`; `pytest` on the three `U/test_wf_maintain_*.py` files,
then on the measured set of `ORDER.md` 1. Once, waited for: the whole suite
(`--ignore-glob='tests/cross/*'`) and `tools/check.py static`; a size-cap failure is reported, not
fixed. The story run before the landing is the orchestrating session's.

**Return:** the template's seven items; section 6's findings; the bytes shipped.

**Open questions.**
1. *The user.* Scenario freshness re-runs every active hidden scenario in each run, one evaluator
   step a `holdout.batch`. A rotation sample would be one more key.
2. *The close.* `MR` and its tests are `S/` code: `RX` 3 asks `paths.txt` to give them to this
   unit; and WM-4's taker, for a run whose relay is not `ok`.

No probe.
