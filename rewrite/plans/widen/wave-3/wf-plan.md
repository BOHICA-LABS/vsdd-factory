# Unit plan: `wf-plan` (wave 3, package W5)

Brief `SP/packages/W5.md`; spec `SP/workflows/plan.md`, with `SP/topics/{workflow-shape,resume,
prelude-steps,convergence,human-stops}.md`, `SP/commands/{survey,checkpoint,plan-schedule,
gate-plan}.md`, `SP/packaging/tests-workflows.md`. Base: trunk `8e1bbf81`. Built on
`rewrite/plans/step-6/story-workflow.md` (`SW`: the shape; its D1 to D7) and section 3 of
`W2/{survey-plan,gate-plan,agents-architect,agents-reviewers,verdicts-rest,schemas}.md`. Paths as
`ORDER.md`; `SP` = `rewrite/spec`; `W2` = `rewrite/plans/widen/wave-2`; `PJ` = `WF/plan.js`; `SC` =
`TW/plan_scenario.mjs`; `SS` = `WF/story.js`.

**Planned against.** Code at the base: the prelude, the harness, `SS`, the step store, the
`step-results` rule, `walls.toml`. Promises, not code: the six plans above and, of this wave,
`prelude` 3.1, 3.2 with P1, P3, P5 of `RW` = `RESOLUTIONS-workflows.md` here; the unit is cut After
it. A prototype of 3.4 and 3.5 on the base prelude, in a `mktemp -d` copy of the tree, passed the
base's 28 universal tests and the roster lint's `workflow_problems`.

## 1. Scope

**1.1 Built.** `PJ` whole: survey, outline, write, schedule with its fix rounds, review to
convergence, close; its scenario helper and tests; a lint file, a seam test file, two cross tests;
five corpus entries; the spec file.

**1.2 Already there.** Nothing of W5. `SS` is the model: the opening, `end()`, the review loop.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile |
|---|---|---|
| `repo` on a hub | `hub-state` (4) | Sent as `--repo`; the survey's usage refusal ends the run `blocked` with its error (j3) |
| What the tool counts as `schedule` and `review` done; `finding.plan`; a plan's `rounds_used`, `waived`; `unit_tree` for `plan` | `survey-build` (3): RS P9, its 3.5 (N3) | The checkpoint's word is the run's; a finished run it does not close says M2 (j11) |
| Flag duties of the write stage | `flags-plan` (3), `flags-duties` (6) | No prompt names a flag (j15) |
| `direct` after a cap; guidance in `brief()` | `prelude` (3) | `where` carries the guidance; `rounds_used` at the cap is `blocked`, `cap`, no pass (j9) |
| Universal tests 14, 15; the survey keys of team use | `origin-report` (4); `team-sync` (3) | An unmet precondition ends `blocked` (j3); unknown keys are not read (j15) |

**1.4 Ordinary use.** Rows 1 to 8 through the harness on the shipped `PJ`; row 9 through the real
hook runner (`TH/test_ordinary_commands.py`). The unit reads no shell text.

| # | Row | Must | Test |
|---|---|---|---|
| 1 | `/vsdd-factory:plan`, an approved specification, nothing planned | every stage; the checkpoint's `done`, `next` `wave` | j1 |
| 2 | `/vsdd-factory:plan keep stories small repo=api`; the same as an object | `--guidance-uri` encoded, one segment; `--repo api` | j2 |
| 3 | The same command after a kill, a blocked schedule, a `revise`; on a closed plan | starts where 3.5 says; two clerk steps | j4 |
| 4 | The plan gate names a lack or a defect | a fix round, then the plan measured again | j7 |
| 5 | The review finds a defect in a story | fixed, measured again, reviewed again | j8 |
| 6 | A planner asks for an experiment | a spike is served; the step starts again | j12 |
| 7 | Refused: no cycle, the specification not approved, the unit's decision open, the lock held | `blocked`, the survey's reason and `next`, no lock | j3 |
| 8 | Refused: a plan the gate still fails; a review at its cap | `blocked`; no review; not closed as done | j7, j9 |
| 9 | clerk: the survey, schedule and checkpoint commands of 3.4; story-writer: its closing command | pass | `wf-plan-1` to `-5` |

## 2. Files

**New.** `PJ`; `SC` (helper, the exports of 3.6, the `dump` form; as RW P1); `TW/plan.test.mjs` (j1
to j15); `T/lint/test_plan_workflow.py` (p1, p2); `U/test_wf_plan_seam.py` (s1 to s3);
`X/test_verdicts_rest__wf_plan.py` (x1); `X/test_survey_build__wf_plan.py` (x2). No `.mjs` file holds
a prelude marker string: the build refuses it.

**Extended.** `TH/cases/ordinary-commands.toml` (additive), `where = "root"`, each beginning `vsdd -C
{root}`: `wf-plan-1` `survey plan --guidance-uri keep%20stories%20small --wait 540 --json`; `-2` `plan
schedule --run r-1 --wait 540 --json`; `-3` `checkpoint plan --run r-1 --json`; `-4` the same with
`--outcome failed` before `--json` (caller `vsdd-factory:clerk`); `-5` `gate plan --story S-1.02 --run
r-1 --wait 540 --json` (`vsdd-factory:story-writer`). An entry the base blocks is reported with the
rule's tag, not added. No existing test changes. **Story-path statements changed.** None.

**Generated.** By `tools/build.py`, `--check` clean: the stamped region of `PJ` and, where the base
has it, its row of `H/workflow-scripts.toml`. `PJ` is LF only, no NUL, no byte-order mark.

**Spec files.** `SP/workflows/plan.md`: the step names of 3.4; in `write`, "Each write step ends with
`vsdd gate plan --story <id> --run <id>` for each story it wrote; the stage's gate stays `r.status ==
"done"`"; in `schedule`, "The clerk's step is repeated after each fix round and each fix of the
review; at most 2 fix rounds a run; a result with `ok` false ends the run unfixed"; in `review`, "The
items are the stories of the schedule's waves; the commit reviewed is the passing schedule's `sha`. At
the cap the architect arbitrates (`arbitrate`)"; a section "Starting again": 3.5's table and D3;
its part of `AU-S2-01` part 5 (RW section 7). Other owners' files: WP-2.

**Not touched.** `workflow-lib/*`, `TW/{harness,universal.test}.mjs`, the toys, `SS`, `TW/story*`,
`tools/*`, every agent and method file, `E/`, the builders in `U/` and `TH/`: a defect is a finding.

**Test support.** `TW/harness.mjs`; `SC` reads the tiers from the generated `TIER` and `ROLE` tables
of `workflow-lib/prelude.js`. `U/survey_plan_project.py` and `U/gate_plan_project.py` as built, with
`story_ready.write_caller` and `run_vsdd`; one project path holds a space and `é`.

## 3. Interfaces this unit provides

**3.1 Starting a run.** A person types `/vsdd-factory:plan [guidance] [repo=<name>]`; the main session
calls `Workflow` with `name: "vsdd-factory:plan"` and the text, or an object (platform item 31). No
skill is built.

**3.2 Arguments.** `parseArgs(args, 'guidance', ['repo'])`. `guidance` reaches the survey through
`enc()`, `repo` through `safe()`. `PJ` is never a child and calls no `workflow()`.

**3.3 Result.** One object built by `out` and `end()` (as `SS`), on every path with `workflow: "plan"`,
`subject: ""`, `status`, `summary` (600 characters at most), `progress`, `decisions`, `next`, `counts:
{agents, spikes}` and `verdicts`: `[]`, or the one entry `{loop: 1, outcome, reason, passes,
rounds_used, head, coverage_missing}` of `converge()`. Valid against `workflow-result`; under 2,000
bytes (`coverage_missing` cut to 20 items).

| Path | `status` | `summary` | Clerk steps |
|---|---|---|---|
| The survey: `ok` false or an unmet precondition, no `run_id` | `blocked` | its `error`, else the unmet rows; `next` the survey's; `progress` false, `decisions` `[]` | 1 |
| It names no `workflow` (nothing printed, a usage refusal) | asked once more, then the row above | | 2 |
| Its `error` holds `vsdd_not_on_path` | `blocked` | M1; not asked again | 1 |
| `ok` false with a `run_id` (`SW` D4); an unknown limit key | the checkpoint's, called with `--outcome failed` | the error | 2 |
| `config.tier_override` neither null nor `{model, effort}` | the checkpoint's | the sentence of `SS` | 2 |
| A step ends `blocked` or `failed`; 5.1's stops; a throw (`failed`) | the checkpoint's; `--outcome failed` only for `failed` | the step's `summary`, M3 to M5, or the error | |
| Every stage finished | the checkpoint's `done` or `needs_human` | "The plan is scheduled and reviewed. <n> stories in <w> waves, about <a> agents.", then "Survey notes: ..." from `config.notes` | |
| The same, the checkpoint answering another word | that word | M2 | |
| The close prints nothing, twice | `failed` | the lock sentence of `SS`, or M1 | |

**3.4 The steps.** Every step's subject is `""` (D1). `where` is: "Plan of cycle `<s.cycle>`; scope:
`<s.scope>`." (each "not given by the survey" when empty); "Specification directory:
`<dir>/.factory/specs`."; "Stories directory: `<dir>/.factory/stories` (a story is at
`E-<N>/S-<N>.<NN>.md`, its epic at `E-<N>/epic.md`)."; the guidance (`s.config.guidance`, else the
argument) as "Direction from the person"; `s.config.revise.note` as "The person asked for a revision".
`PG` is `gate plan --story <id> --run <RUN.id>`, the `<id>` literal.

| Stage | Step: agent, method | Task adds | Closing; data; identity | Read |
|---|---|---|---|---|
| survey | `survey`: clerk | `vsdd survey plan [--guidance-uri <enc>] [--repo <safe>] --wait 540 --json` | `S_SURVEY` | `ok`, `error`, `workflow`, `preconditions`, `run_id`, `project_dir`, `plugin_root`, `cycle`, `scope`, `done`, `config.{tier_override,guidance,revise,review_rules,notes}`, `limits`, `rounds_used`, `waived`, `next` |
| outline | `outline`: story-writer, `decompose` | "Readiness chores named: none yet; the schedule stage names what the project lacks." | none; `S_OUTLINE_DATA`; `dirty` when `done` holds `outline` | `data.epics` |
| write | `write-<i>`, one an epic, `i` from 1 in outline order, all in one `parallel()`: story-writer, `story` | the epic's outline entry as JSON | `PG`, `each: 'story you wrote'`, through `step()`; none; `dirty` as above | `status` |
| schedule | `schedule-<n>`, `n` counted over the run: clerk | `vsdd plan schedule --run <id> --wait 540 --json` | `S_GATE` | `ok`, `error`, `passed`, `sha`, `failures`, `findings`, `metrics.waves`, `metrics.estimate` |
| | `schedule-fix-<k>`, `k` 1 or 2 over the run: story-writer, `story` | the `failures`; at most 20 `findings` | `PG`, `each: 'story you changed'`; `S_FIX_DATA` | `status` |
| review | `review-adversary-l1-p<p>`: adversary, `review-stories` | "Tree root: `<dir>`."; the module map path; "Commit reviewed: `<head>`."; the review rules; the items, claims and gaps, in the sentences of `SS` | none; `S_REVIEW_DATA`; `loop: 1`, `pass` | `data.reviewed_sha`, `findings`, `claim_checks`, `coverage` |
| | `fix-story-writer-l1-p<p>`: story-writer, `story` | the open findings; at most 10 advisory | `PG`, `each: 'story you changed'`; `S_FIX_DATA`; `loop: 1`, `pass` | `data.resolutions` |
| | `arbitrate-l1`: architect, `arbitrate` | "Tree root: `<dir>`."; the open findings; the dispute notes | none; `S_RULING_DATA`; `loop: 1`, `pass` | `data.rulings` |
| close | `close`, `close-2`: clerk | `vsdd checkpoint plan --run <id> [--outcome failed] --json` | `S_CLOSE` | every field |

**3.5 The flow.** One table, read top down, gives the start; the stages run in order (`outline`,
`write`, `schedule`, `review`, `close`) from it, as `before()` does in `SS`.

| `done` holds | Starts at |
|---|---|
| `review` | `close` |
| `schedule` | `schedule` |
| anything else, `outline` included | `outline` |

- **Outline, write.** The outline names one epic at least, each with a non-empty id given once and one
  story at least, each story id non-empty and given once: else `blocked`, M5. Every write step is
  awaited; one with no result or `failed` ends the run `failed`, else a `blocked` one `blocked`, the
  summary naming each `write-<i>` not done.
- **`measure()`**, the schedule stage and the re-measure of a review fix: relay `schedule-<n>`. `ok`
  false: stop, `blocked`, its `error` (M1 for the missing tool); no fix round. `passed`: `head` is its
  `sha`, `items` the sorted distinct ids of `metrics.waves`; no `sha`, no id, a wave that is no array or
  an id failing `safe()`: stop, `failed`, M4. Not passed: with two fix rounds spent in this run stop,
  `blocked`, M3; else `schedule-fix-<k>` (not `done`: stop with its word and summary), then again.
- **Review.** `converge({perimeter: 'plan', subject: '', cap: 2, used: s.rounds_used || 0, waived:
  s.waived || [], review, fix, arbitrate})`. `review`: one adversary step; `blocked` gives `{ok: false,
  blocked: true}`; no result, or a `data.reviewed_sha` other than `head`, `{ok: false}`; coverage as
  `SW` D7 over `items`. `fix`: the story-writer step, then `measure()`; a stop of either is kept and
  ends the run with its word (as `fixerStopped` in `SS`). `arbitrate`: as `SS`. Not converged: `failed`
  for `no_result`, else `blocked`, "Review of the plan did not converge (<reason>)."

**3.6 For later units.** `SC` exports `PLAN_FILE`, `survey(extra)`, `gate(n, extra)`, `outline()`,
`finding(extra)`, `runPlan(scenario)`, `SCENARIOS` and `contract(run, override)`: each call against
its row of 3.4 (agent, method, tier, closing, the data keys in the method's Result). `node
tests/workflows/plan_scenario.mjs dump <name>` prints `{subject, cap, waived, items, calls, verdicts,
error}`, as the story dump does.

**Messages.** M1: the prelude's `NOT_ON_PATH_SUMMARY` (D9). M2: "Every stage of the plan finished in this run, but
the checkpoint answered "<status>": the plan is not closed." M3: "The plan gate still fails after 2 fix
rounds: <failures>". M4: "The plan schedule passed, but its result is unusable: it needs a sha and
metrics.waves naming at least one story by identifier." M5: "The outline is unusable: <why>." None
names a command; a survey's or a gate's message is passed on unchanged. **Changed promises.** None.

## 4. Interfaces this unit needs

**At the base** (each opened). `workflow-lib/prelude.js`: `RUN`, `applyLimits`, `safe`, `enc`,
`parseArgs`, `step` (it throws without `o.method`; `brief()` writes `closing` and `each` for a plain
step too), `relay`, `converge`, the `S_*` literals of 3.4 but `S_OUTLINE_DATA` (`S_GATE.metrics` is an
open object); `gated()` is not used (D4). `workflow_problems`: no `agent(`, no tier key, the one line
`RUN.tier = s.config.tier_override || null`. `S/steps.py`: an empty subject is stored under `_`;
`step_path` reads the prelude's spike key `plan//outline.1`. `R/step_results.py`: a result with a step
identity is stored whatever the agent; a located finding needs `worktrees.unit_tree`, which raises for
every workflow but `story` (N3). `walls.toml`: the clerk's `pipeline` holds `survey`, `checkpoint`,
`plan schedule`; the story-writer's `admit`, `gate plan --story`.

**Seams.** After, through the real code (s1 to s3, U):
- `schemas`: `S_OUTLINE_DATA`, every property required.
- `survey-plan` 3.1, 3.2: the run's subject `""`; path A's `config`; `scope`; the refusals; the
  checkpoint's six keys.
- `gate-plan` 3.3, 3.4, D10: `plan schedule --run` answers the plan gate's result, on a pass with
  `metrics.waves` (`{wave: [ids]}`) and `metrics.estimate`; `gate plan --story` in a `plan` run judges,
  admits nothing and carries no `unit`.
- `agents-architect` 3.2, 3.3: `story-writer.md`; `decompose` (Result: `epics`); `story` (Finish: `gate
  plan`; Result: `resolutions`). `agents-reviewers` 3.3: `review-stories`, whose `reviewed_sha` is the
  commit the task names. `agents-analysis`: the spike runner.

Not After: each is a promise of `ORDER.md` 6.1; its cross test is written and not run.
- **N1, `survey-build` (RS P9; RW S1a).** `schedule` is done from the `plan` gate, with no step record: its step is a
  clerk's relay, and a step record needs `step.method`, which a clerk has not.
- **N2, N4, `survey-build` (RS P9; RW S1b).** `review` is done from the tool's verdict at the `plan` perimeter, never
  by a step's name; a cap opens `finding.plan`; `rounds_used` and `waived` come from that verdict,
  and until then each run has the whole cap.
- **N3, `survey-build` 3.5.** `worktrees.unit_tree(root, "plan", "")` returns the project root. Today
  a plan reviewer's located finding is refused `step-results/tree_unknown`, every time.
- **N5, `verdicts-rest`.** `rebuild(records, ..., perimeter="plan", workflow="plan")` over the dumped
  records gives the script's verdict. x1.
- **N6, `prelude`, After:** RW P1, P3, P5.

**One home.** Read, not retyped: the tiers (the generated tables); `safe`, `enc`; the relay text.
Tied by test: `where`'s paths to `artifacts.registry()` (p2). New shared names: the step names of
3.4; the exports of 3.6.

**Facts about tools.** None of git or a shell. A step result of 49,000 bytes reaches a script whole
(item 95).

## 5. Design decisions

- **D1. Every step's subject is `""`,** the run's (`survey-plan` 3.1): its records lie under
  `steps/plan/_/`. Gate records are under `plan`; nothing compares the two.
- **D2. No step is named `schedule` or `review`.** `survey-plan` D1 reads a stage from the name of a
  final `done` record. The schedule's last step is a clerk's and leaves none. The review's last step
  is whichever pass comes back clean, and a pass named `review` would read as done whatever it found:
  the plan would close with open findings. The names fail closed: until N1 and N2 the checkpoint
  answers `partial` and the run says M2.
- **D3. The outline is never skipped alone.** Its product, the epic list, is in no record a script
  reads, so `outline` and `write` run again unless `schedule` is done (a passing plan gate proves the
  stories written), with the earlier-work line; both methods continue a file they find
  (`agents-product` P2).
- **D4. A write step closes with the story gate, through `step()`.** `gated()` with `each` wants each
  entry's unit in `data.units`, and in a `plan` run the gate admits nothing (`gate-plan` D10). The
  closing is an early check of each story; `plan schedule` measures the plan.
- **D5. Two fix rounds a run,** counted across the schedule stage and the review's re-measures, so the
  run ends. `ok` false is "could not measure": never a fix round, never a pass.
- **D6. The review reads what the schedule answered:** its `sha` is the commit reviewed, its waves'
  ids the items (s2 holds them to `gate_plan.items`). After a review fix the plan is measured again:
  a changed dependency moves the waves, and stale waves fail the checkpoint's gate.
- **D7. Cap 2 with an arbiter,** as `topics/convergence.md` and `verdicts-rest`'s row have it; a
  literal, `limits.toml` giving it no name (WP-2).
- **D8. Every open finding goes to the story-writer,** which disputes, or stops on (`blocked`,
  `spec_gap`), one that is not its to fix; the checkpoint maps that record. A walled finding goes
  to neither it nor the arbiter (RW P3); the cap ends it.
- **D9. `notOnPath` and `NOT_ON_PATH_SUMMARY`** are the prelude's (RW P5); `PJ` declares neither.
- **D10. Standalone, the status is the checkpoint's** (`SW` D1). `end()` calls `phase('Close')`.

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| The survey: nothing printed, a dead clerk, a usage refusal; the missing tool; `ok` false with a run id | 3.3's first five rows | j3 |
| `done` no array, or holding other names; `config` no object; an unknown limit key | nothing skipped; `failed`, through the close | j4, j3 |
| The outline: `data` or `epics` absent or empty; a repeated or empty id; an epic with no story | `blocked`, M5; no write step | j5 |
| An epic id or title with a space, `é`, `*`, a quote | in the write prompt as JSON; in no command and no step name | j5 |
| A write step dead twice, or its stub throws; one `blocked` | `failed`; `blocked`, after all returned | j6 |
| The schedule: `ok` false; passed with no `sha`, no wave, a wave no array, an id with a space | `blocked`; `failed`, M4; never a review | j7 |
| The reviewer: `blocked`; dead; another `reviewed_sha`; an item left out or `skipped`; a finding with no location or `grounded: false` | `blocked`; `failed`; a coverage finding; advisory | j10 |
| A walled finding (RW P3) | in no story-writer's or architect's prompt; `blocked`, `cap` | j10 |
| The arbiter not `done`; the agent limit or the token floor reached | every finding upheld; the step's `blocked`, `agent_budget` | j9, j13 |
| The close: nothing twice | `failed`, the lock sentence | j11 |

No broad `except`: the one `catch` wraps the body after the run id and calls `end('failed', ...)`.

**5.2 Kill points and shared state.** The script writes nothing and holds no lock. A run killed
anywhere is taken up by the same command: the survey re-enters or takes the run over, and 3.5's
table, not branches, gives the start. A kill leaves: in the outline or write stage, files, continued
(D3); in a schedule, its job, which the same command re-attaches to; in the review, step records, the
next run starting at pass 1 with `used` as the survey answers (N4). A throw: the close runs with
`--outcome failed` (j11).

**5.3 Destructive actions.** None: the script deletes and overwrites nothing.

**5.4 Text the unit reads but does not control.** Each an early decision, none a grant.

1. The person's text decides nothing: `enc()` for the command, plain in prompts. Closed (j2).
2. The survey's `done`: the three names; anything else runs the stage. Measured at the checkpoint.
   Closed (j4).
3. The schedule result a clerk relays: `measure()` of 3.5; anything else stops. Measured again by the
   checkpoint (`survey-plan` D2). Closed (j7).
4. Step results: the outline's ids reach prompts only; the review data decides the script's verdict.
   **Open** until N2: the tool recomputes no plan review at the checkpoint. One ledger entry, WP-3.

## 6. Findings

None is assigned (`rewrite/findings/triage/widen-wave3.json`). `CL-R2`, on W5's list, is
`survey-plan`'s; its part 5 `close-out`'s. Written here:

- **WP-1** (the `plan` `review` row of `step-methods.toml`) and **WP-4** (N6) are `prelude`'s now:
  RW P8, P5. `AU-S2-01` part 5 for `plan.md` is made here.
- **WP-2** (S1, `SP/tables/limits.toml`): the row "Review passes: plan, ingest" sends open findings to
  the packet; for `plan` the end is arbitration, one more fix and pass, then decision `finding`.
- **WP-3** (S3): N1 to N4, x2 their test; `survey-plan` D1 cannot report a stage whose last step is a
  clerk's or a review pass (`spec` `checks`, `ingest` `coverage`, every `review`).

## 7. Tests

j: `TW/plan.test.mjs`, on the shipped `PJ`; each ends with `contract(run)` empty and the result valid
against `workflow-result`. p, s, x: the files of section 2. A refusal test first shows the input
accepted (j1).

| | Proves | Break |
|---|---|---|
| j1 | Row 1: the calls in order, each on its row of 3.4; `where` with the guidance and the revise note; 3.3's keys | skip the review when the schedule passes |
| j2 | Row 2: text, object, `timeout=30` kept in the guidance; quotes, `;`, `(`, `*`, `!` never raw | `guidance` unencoded |
| j3 | 3.3's rows 1 to 5, each with its clerk count; row 7 | adopt the run id before the survey is classified |
| j4 | 3.5's table by hand: `[]`; `[outline]` (the earlier-work line); `[schedule]`; `[outline, schedule]`; `[review]` (two clerk steps); `[bogus]`; a string | skip the schedule when it is done |
| j5 | The outline rows of 5.1: none, one epic, a repeated id, no story | accept an empty `epics` |
| j6 | One epic; three: every `write-<i>` started before the first returns; "once for each story you wrote"; the stops | a `for` loop with `await` |
| j7 | "At most 2 rounds" by hand: the gate fails 0, 1, 2, 3 times: 1, 2, 3, 3 relays and 0, 1, 2, 2 fixes; only the last is `blocked`, M3, no review. `ok` false: no fix. M4's cases | a third round; `ok` false as a failure |
| j8 | Row 5: the fix, `schedule-2`, pass 2 on the new `sha` and items (a story the fix added); claims with no title, quote or note | keep the old `head` |
| j9 | "Cap 2" by hand, a finding open after: pass 1 only (converged, 2 passes); pass 2 (arbitration, `defect`, pass 3: clean, or `blocked`, `cap`); one disputed and ruled `not_defect`; `rounds_used` 1 (arbitration after pass 1); 2, 3 (no pass) | cap 3 |
| j10 | The reviewer rows of 5.1; a fixer `blocked`, `spec_gap`: `blocked`, no `--outcome failed`; a re-measure failing with the rounds spent; RW P1's two plants reach neither the story-writer nor the architect | `failed` for a blocked fixer; pass `holder: true` |
| j11 | The close rows: M2 on `partial`; `needs_human` whole; nothing twice; a throw closes with `--outcome failed` | return before the close on a throw |
| j12 | Row 6: the spike runner isolated, the outline started again with the finding; the survey's `spikes_per_step: 0` is `blocked`, `spike_limit` | drop `applyLimits` |
| j13 | The agent limit reached in the write stage; a result with 60 uncovered items under 2,000 bytes | drop the cut |
| j14 | A tier override on every step after the survey | adopt it after the outline |
| j15 | No prompt holds "flag"; unknown survey keys change nothing; `config.notes` in the summary | drop the notes |
| U | Universal tests 1 to 13 on `PJ`, by its profile (RW P1) | a second `const safe` in `PJ`; no `UNIVERSAL` |
| p1 | `node --test tests/workflows/plan.test.mjs` passes under pytest | j1's break |
| p2 | The paths of `where` and the module map equal the globs of `story`, `epic`, `contract`, `module-map` in `artifacts.registry()` | `.factory/story` |
| s1 | Real `survey plan` through `bin/vsdd`: every key 3.4 reads, typed; `config.guidance` is the decoded text (a space, `é`, `*`); `limits` within `LIMIT_KEYS` | read `s.guidance` |
| s2 | Real `plan schedule --run`: `sha`; `metrics.waves`, its ids those of `gate_plan.items(project, "plan", "")` and fitting `safe`'s pattern; `metrics.estimate`; a failing plan has `failures`; `gate plan --story` in the run passes with no `unit` | read `metrics.stories` |
| s3 | The dumped `clean` records through `store_step` lie under `steps/plan/_/`; `step_read(..., "plan//outline.1")` finds the outline | subject `plan` |
| x1 | N5, for `clean`, `reviewFixed`, `theCap`, `disputed`, `coverageGap`: outcome, reason, passes, `rounds_used`, head, `coverage_missing` | no `pass` in the review identity |
| x2 | N3: a located finding through `run_hook` (`ORDER.md` 6.4) is stored, one citing no file is `findings_ungrounded`. N1, N2: the `clean` records and a real passing schedule: `done` holds `schedule` and `review`, the checkpoint closes the plan; `theCap`'s: not closed, `finding.plan` | subject `plan` |

Environment: the template's; no real session.

## 8. Order of work, and what the builder returns

**Before.** On the base and passing: `prelude`, `schemas`, `survey-plan`, `gate-plan`,
`agents-architect`, `agents-reviewers`, `agents-analysis`; name any helper whose signature differs
from section 4. **Trap:** universal test 1 refuses `/(^|\W)(require|process|fetch|module)\s*(\.|\()/`
anywhere in `PJ` outside the stamped region, strings and comments included: write "the module map",
never "module." or "module(".

**Steps.** (1) `PJ`: the meta object (`name: 'plan'` before any `}`; the phases Survey, Outline,
Write, Schedule, Review, Close), the body of 3.3 to 3.5; `tools/build.py`. (2) `SC`, then j1 to j15
with the code. (3) p1, p2. (4) The corpus entries. (5) s1 to s3. (6) x1, x2. (7) `plan.md`;
`python3 -B rewrite/tools/spec_lint.py`. While working: `node --test` on the two `.test.mjs` files of
this plan; `pytest` on `T/lint/test_{plan_workflow,roster_lint,build}.py`, `U/test_wf_plan_seam.py`
and `TH/test_ordinary_commands.py`. Once before reporting: the whole suite
(`--ignore-glob='tests/cross/*'`) and `tools/check.py static`.

**Return.** The template's seven items; the plugin directory's size (D40, answer 21); WP-2 and WP-3
as findings in `extra-widen-wf-plan.json`.

**Open questions.**
1. Settled: N1 and N2 are `survey-build`'s (RS P9). Until it lands a finished plan run ends
   `partial`, loudly.
2. At the cut, read in `gate-plan` as built: does `vsdd gate plan` answer `metrics.lacks` in a
   cycle with no story? Yes: one relay before the outline names the readiness chores and saves a
   fix round. No: as planned.
3. Probe P10-5: no platform item says how many agents one `parallel()` holds. If twenty write steps are
   refused, the stage runs in batches; else as planned.
