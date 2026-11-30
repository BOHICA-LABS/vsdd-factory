# Unit plan: `wf-wave` (wave 4, package W3)

Brief `SP/packages/W3.md`; spec `SP/workflows/wave.md`, `SP/topics/wave-script.md` and what they
link. Base: trunk `1793a9c7`; stack top `bed6f074` (`plan-base-2`). `RW` =
`../wave-3/RESOLUTIONS-workflows.md`: its P1, P3, P5, P11 are part of this plan; `RS`, `RX` =
`RESOLUTIONS-{state,workflows}.md` of this wave.

Paths as `../ORDER.md`; `SP` = `rewrite/spec`; `WJ` = `WF/wave.js`; `WS` = `TW/wave_scenario.mjs`;
`WT` = `TW/wave.test.mjs`; `WL` = `T/lint/test_wave_workflow.py`; `SJ` = `WF/story.js`; `PR` =
`next/workflow-lib/prelude.js`; `UT`, `HM` = `TW/{universal.test,harness}.mjs`; `SB`, `SR` =
`../wave-3/{survey-build,story-rest}.md`; `x::n` is test `n` of 7.

**Planned against.** Code at the stack top: section 4's first list. Promises: `SB` 3.1 to 3.3, 3.5
(the `wave` frame; cut After it, N1 is corrected for its code); `SR` 3; `prelude`'s fourth round
(`UT` 10 exempts a script that reaches no review and names a test `walls…`); `team-claims.md` 3.3.

## 1. Scope

**1.1 Built.** `WJ` whole: survey, the wave's open stories as children, the gate loop to convergence
with fix stories, close; its scenario module and tests; `WL`, which holds the script's verdict to
the tool's rebuild; a seam test; corpus entries; two spec files.

**1.2 Already there.** Nothing of W3. `SJ` is the model. The tool's half is built: `gate wave`,
`story new-fix`, the measured `wave` row of `verdicts.PERIMETERS`.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| `repo` on a hub | `hub-state` (4), `hub-run` (5) | `--repo` goes to the survey alone; its usage refusal ends the run `blocked` (`hd::refused`; N5) |
| `P3OPS-22`: a fix story's dispute | A round cut once this unit and `story-rest` are closed (WW-2) | Every claim is `fixed`; an undelivered fix story's finding comes back; at the cap a person decides (`fx::undelivered`) |
| Team use; the `flags` check; `UT` 14, 15 | `team-claims`, `flags-jobs`, `origin-report` (4); `team-delivery` (6) | A story in the gate's `pending` ends the run `partial` (`pt::pending`) |

**1.4 Ordinary use.** Through the harness on the shipped `WJ` with the real `SJ`; row 7 through the
real hook runner. No shell text is read.

| # | Row | Must | Test |
|---|---|---|---|
| 1 | `/vsdd-factory:wave`, two stories, a clean gate; with security, UI, two scenario batches | every step of 3.4, `done` | `pt::clean`, `::needs` |
| 2 | `/vsdd-factory:wave W-2 repo=api`, as text and as an object | `--subject W-2 --repo api` | `hd::args`; `UT` 12 |
| 3 | Again after a kill mid-child, after `decide merge.S approve`, with an earlier run's fix story | each unit started at its position | `pt::resume` |
| 4 | A reviewer finds a defect; the measured gate fails | a fix story, round 2, `done` | `pt::fixed`, `::gate_failed` |
| 5 | More open stories than fit | the batch, `partial`; again goes on | `pt::limit`, `rm::again` |
| 6 | The evaluator asks for an experiment; `decide finding.W direct -- <text>` | a spike; one more round, no arbiter | `walls`; `gl::direct` |
| 7 | clerk, ui-reviewer, holdout-evaluator: 3.4's commands | pass the rules | `wf-wave-1` to `-8` |
| 8 | Refused: an id or `repo` that is no identifier (`failed`); the survey's refusals, the tool missing (`blocked`) | the reason | `hd::bad_arg`, `::refused` |
| 9 | Stopped: stories pending; a fix round that does not fit, delivers nothing or has no story (`partial`); the cap, a reviewer `blocked`, a spec gap (`needs_human`) | the word | `pt::pending`, `fx::*`, `gl::cap`, `::blocked` |
| 10 | Walled text for an agent denied `holdout` | absent | `walls` |

## 2. Files

**New.** `WJ`; `WS` (3.7); `WT`; `WL`; `U/test_wf_wave_seam.py`;
`X/test_{team_claims,hub_state}__wf_wave.py`.

**Extended.** `TH/cases/ordinary-commands.toml`, `where = "root"`, each beginning `vsdd -C
{root}`: `wf-wave-1` to `-6` (`vsdd-factory:clerk`), 3.4's clerk commands with `W-1` and `r-1`, the
gate with and without `--settle`, the close with and without `--outcome failed`; `-7`, `-8` `env
start --subject W-1 --json` (`vsdd-factory:holdout-evaluator`, `vsdd-factory:ui-reviewer`). An
entry the base blocks is reported, not added.

**Story-path statements changed.** None. **Generated** by `tools/build.py`, `--check` clean:
the stamped region of `WJ`; the row `wave` of
`H/workflow-scripts.toml` (the row `story` keeps its digest).

**Bytes shipped.** About 139,000: the stamped prelude (124,337 at the stack top), at most 14,000
hand-written, 110 for the manifest row.

**Spec files.** `SP/topics/wave-script.md`: the code block becomes `WJ`'s hand-written part,
copied last; under it "A unit's `deferred` is a list of findings, never a mark on the story: the
script starts every unit that is not `delivered` and not waiting on an open decision" (SB-F3) and
the sentences of D2, D4, D8. `SP/workflows/wave.md`: "stories" says the same; the step names of
3.4; Details bullet 1 becomes "What `vsdd gate wave` measures, what `--settle` moves and what a
failed gate carries are [[command:gate-wave]]; the script reads the keys [[topic:wave-script]]
names", bullet 3 "Scenario scores become findings as [[topic:holdout-findings]] fixes them"
(`AU-S2-01` part 5); a section "Starting again and limits" (3.5's Stories, D3, 1.3's rows 1 to 3).

**Not touched.** `workflow-lib/*`, `HM`, `UT`, `SJ`, `tools/*`, the method files, `S/`, `G/`, `D/`:
a defect there is a finding.

**Test support.** `HM`; `TW/story_scenario.mjs` (`unit`, `finding`, `gateEntry`);
`U/survey_build_project.py`, `U/wave_project.py`, `story_ready.run_vsdd`; one project path
with a space and `é`.

## 3. Interfaces this unit provides

**3.1 Starting a run.** `/vsdd-factory:wave [<wave id>] [repo=<name>]`: the main session calls
`Workflow` with `name: "vsdd-factory:wave"` and the text, or `{wave, repo}`. `meta` is that of
`SP/topics/wave-script.md`.

**3.2 Arguments.** `parseArgs(args, 'wave', ['repo'])`, both through `safe()`. One that is given
and for which `safe()` is empty ends the run `failed` before any step (M0): the four parents' word.

**3.3 Result.** One object built by `out` and `end()`, on every path: `workflow: "wave"`,
`subject` (the wave id, else `""`), `status`, `summary` (600 characters), `progress`, `decisions`
(the checkpoint's first 8, each `summary` cut to 120), `next` (the checkpoint's, else the survey's,
else `{kind: ""}`), `counts: {agents, spikes}`, `agents` (the script's own steps), `spent`
(`RUN.agents`, with the children's charge; `UT` 13 reads the two), `spikes`, `verdicts` (`[]`, or
one `{loop: 1, outcome, reason, passes, rounds_used, head}`). Valid against `workflow-result`;
under 2,000 bytes.

| Path | `status` | `summary` |
|---|---|---|
| A bad argument (no step) | `failed` | M0 |
| The survey: `ok` false or an unmet precondition, no `run_id` (asked once more when it names no `workflow`, unless its `error` holds `vsdd_not_on_path`) | `blocked` | its `error`, the unmet rows, or `NOT_ON_PATH_SUMMARY`; `next` the survey's |
| `ok` false with a `run_id`; an unknown limit key; no wave id; a throw; the gate's `ok` false. Without the flag: `config.tier_override` neither null nor `{model, effort}` | the checkpoint's, asked with `--outcome failed` | the error; "The survey named no wave."; `SJ`'s sentence |
| `runStories` left stories; the gate's `pending`; a stop | the checkpoint's (word `partial`) | M3; M4; M5 to M8 |
| The loop ended | the checkpoint's: word `done` for `converged`, `failed` (the flag) for `failed`, else `needs_human` | "Wave W passed its gate after n round(s)."; "Wave W gate did not converge (reason); n finding(s) open."; M2 added when the word was `done` and the checkpoint answers another |
| The close prints nothing, twice | `failed` | `SJ`'s lock sentence, or `NOT_ON_PATH_SUMMARY` |

**3.4 The steps.** Every step's subject is the wave id `W`; `LOOP` is the constant 1; `k` is the
pass `converge()` gives (from 1 in each run, as the gate's rounds); `<dir>` is `RUN.dir`.

| Step: agent, method | Task | Schema; identity | Read |
|---|---|---|---|
| `survey`: clerk | `vsdd survey wave [--subject <wave>] [--repo <repo>] --wait 540 --json` | `S_SURVEY` | what `SJ` reads, and `subject`, `rounds_used`, `waived`, `config.holdout`; `config.revise.note` by a type test |
| `runStories(units, repo ? {repo} : {})` | each unit as `position` | - | of a child: `subject`, `status`, `summary`, `merged_sha`, `deferred` (an array, else `[]`) |
| `integration-r<k>`: clerk | `vsdd gate wave --wave W --run <id> [--settle] --wait 540 --json`; `--settle` in a run's first call only | `S_WAVE_GATE` | `ok`, `error`, `passed`, `sha`, `pending`, `findings`, `fix_units`, `worktree`, `base`, `diff_patch`, `test_output`, `stories`, `needs`, `holdout_batches`, `holdout` |
| `review-adversary-l1-p<k>`: adversary, `review-wave` | `ctx`; "Review how these stories work together."; the deferred findings of `g.stories` and of this run's children, one a key, not `walled()`, at most 20, each an item to account for | `S_REVIEW_DATA`; `loop: LOOP, pass: k` | `status`, `blocked.kind`, `data.{reviewed_sha,findings,claim_checks}` |
| `review-security-reviewer-l1-p<k>`: security-reviewer, `security-review`, when `needs.security` | `ctx`; "Review the security of the combined change. Scanner output: none." | as above | as above |
| `review-ui-reviewer-l1-p<k>`: ui-reviewer, `ui-review`, when `needs.ui` | `ctx`; "Lens: accessibility, visual, responsive, completeness. Subject: W. UX files: `<dir>/.factory/specs/ux`; design system: `<dir>/.factory/specs/ux/design-system`." | as above | as above |
| `review-holdout-b<i>-l1-p<k>`, a batch each: holdout-evaluator, `holdout-eval` | "Scenarios: `<ids>`. Scenario directory: `<dir>/.factory/holdout`. Subject: W." | `S_HOLDOUT_DATA`; as above | `status`, `head`, `data.{scores,symptoms}` |
| `arbitrate-l1`: architect, `arbitrate` | "Tree root: `<worktree>`."; the open findings not `walled()`; their notes | `S_RULING_DATA`; as above | `data.rulings` |
| `new-fix-r<k>`: clerk, when the gate gave no fix unit | `vsdd story new-fix --wave W --round <k> --run <id> --json` | `S_SURVEY` | `ok`, `error`, `units` |
| `close`, `close-2`: clerk | `vsdd checkpoint wave --run <id> [--outcome failed] --json` | `S_CLOSE` | every field |

`ctx`: "Wave W. Integration worktree, the tree root: `<worktree>`. Diff patch: `<diff_patch>`, range
`<base>...<sha>`; commit reviewed: `<sha>`. Test output: `<test_output>`. Stories: `<id> at
<story_path>`, ... Contracts: `<bc> at <bc_path>`, ... Review rules: `<path or none>`. Claims to
verify: `<JSON>`." From pass 2 also "Round k: review the fix commits only, `<last sha>...<sha>`, of
the fix stories `<ids>`."; with a `revise` note, "Direction from the person: `<note>`." A claim
whose path is `walled()` is given as `{key, resolution, commit}`.

**3.5 The flow.** Where a re-entered run starts is the survey's answer alone.

- **Head.** As `SJ`: classified before anything is adopted; the tier check; `applyLimits`. `W` is
  `safe(s.subject)`, else the argument.
- **Stories.** The units to start are those not `delivered` whose `blocked.open` is not true, in
  survey order; with none the gate runs at once. What `runStories` adds to `RUN.agents` is summed
  apart (3.3's `agents`). `skipped` not empty: M3.
- **Gate.** `integration-r1` with `--settle`; then `converge({perimeter: 'wave', subject: W, cap:
  RUN.limits.rounds, used: s.rounds_used, waived: s.waived, holder: true, direct: <a revise note
  stands>, review, fix, arbitrate})`.
- **`review(k, claims)`.** From pass 2 the gate is asked again. `ok` false: `{ok: false}`. `pending`
  not empty: stop, M4. Not `passed`: its `findings` as the pass (`claim_checks` `[]`); with none,
  `{ok: false}`. Passed: the steps of 3.4 in one `parallel()` of thunks. A step `blocked` with kind
  `agent_budget`: stop, M7. Another `blocked`: `{ok: false, blocked: true}`. One not `done`, a
  reviewer whose `data.reviewed_sha` is not `g.sha`, an evaluator whose `head` is neither empty nor
  `g.sha`: `{ok: false}`. Else `{ok: true, head: g.sha, coverage_missing: [], findings,
  claim_checks}`: the reviewers', then `holdoutFindings(W, scores, {mean_min, must_pass_min,
  stddev_max, seed, contracts, scope: 'integration', symptoms})`, three named from
  `s.config.holdout`, two from `g.holdout`; called in every passed round. For each claim on a
  finding that a failed gate round or `holdoutFindings` raised in this loop, `claim_checks`
  gains `{key, outcome}`: `resolved` when this round's findings do not hold the key,
  `not_resolved` when they do (D10).
- **`fix(open, advisory, k)`.** The units are `g.fix_units`, else `new-fix-r<k>`'s; none: stop, M8.
  `runStories`; `skipped` not empty: stop, M5. No child `done` with a `merged_sha`: stop, M6 (D3).
  Else a claim a finding by `claimOf(f, units, results)`, the one function a later row extends:
  `{key, resolution: 'fixed', commit: <the merged_sha of the delivered story whose unit lists the key
  in fixes, else ''>, note: ''}`.
- **`arbitrate(open, k, notes)`.** Nothing to show: `null`, no step.
- **A stop** returns `{ok: false}` and, after `converge()`, wins over the verdict: word `partial`.
- **`end(word, why)`**, as `SJ`: the checkpoint, asked once more when it printed nothing; `status`
  is its `status`, else the word.

**3.6 Messages that say what to do**; "again" is "Run /vsdd-factory:wave W again." (`rm::again` runs
each remedy as a second run). M0 "The wave id `<text>` is not usable: give it as the plan names
it." (`repo` likewise). M2 "The gate loop converged, but the checkpoint answered `<status>`: the
wave is not closed." + again. M3 "`<d>` of `<n>` open stories delivered; `<m>` are left." + again.
M4 "Stories not yet delivered: `<ids>`." + again. M5 "A fix round for W did not fit in this run."
+ again. M7 "The agent budget of this run is spent." + again. Naming no command: M6 "No fix story
of round `<k>` was delivered (`<a child's summary>`); this result's decisions say what waits." M8
"No fix story could be written for round `<k>`: `<error>`."

**3.7 `WS`.** `WAVE_FILE`; `runWave(scenario)` (the clerk answers, the reviewers' by pass, children
by story id: `SJ` unless the scenario names another); `gate()`, `fixUnit()`; `SCENARIOS`;
`UNIVERSAL`, the `wave` profile of `RX` P1 with its stamped, phase-free child (D7); the forms `dump <name> [<file>]` (the file's answers laid over the scenario), `commands`
and `batch <file>` (N4), behind `isMain`. Every canned
`config` is `surveyConfig()`.

**Errors.** None leaves the script: 3.3's one `catch` gives the error's first 300 characters.
**Changed promises.** None.

## 4. Interfaces this unit needs

**In the code at the base** (each opened): `PR` (`runStories(units, extra)`,
`converge(c)` with `c.holder` and `c.direct`, `holdoutFindings(unit, scores, opts)`, `walled(f)`,
`notOnPath`); `SJ` (head, `end()`, the child result); `G/gate_wave.py` (`result()`'s 23 keys,
`_round_write`); `G/fixstories.py::fix_units`; `D/newfix.py::new_fix`; `S/verdicts.py`
(`rebuild(records, *, subject, cap, waived, acs, changed, perimeter, rounds, holdout)`, `_fix_of`,
`_measured_review`); `S/convergence.py::replay`; `shipped_lint.py`
(`step_name_problems`); `test_roster_lint.workflow_problems`; `HM`; `UT`.

**Seams.** In the base at the cut, real code in `U/test_wf_wave_seam.py`. N1 `survey-build`: `vsdd
survey wave` answers `subject` the wave id, `units` (the wave's stories and every admitted,
undelivered story of the cycle, a fix story with `fixes`), `rounds_used`, `waived`, `config.revise`
(`{stage, note}`); `checkpoint wave` closes on the tool's verdict (`SB` 3.2);
`unit_tree(root, "wave", W)` is the integration worktree (`SB` 3.5). Wanted, not in `SB`, for
`wave` and `verify` alike: while a `direct` on the frame's `finding` decision stands, `config.revise`
holds its text and `rounds_used` is at most the cap less one (WW-4; until then `gl::spent`). N2
`story-rest`: a child that waits for a merge returns `needs_human`. N3 `prelude` round 4.
Same wave. N4 `team-claims` 3.3: "the first `runStories()` call of `wave.js` gets
`s.units.filter(starts)` in the survey's order, with `RUN.limits.stories_per_run` as returned"
(3.5's Stories); `X/test_team_claims__wf_wave.py`, through `node WS batch` (`RX` P7). N5
`hub-state` 3.6 (`RX` P8; `ORDER.md` 9.7): `--repo` is refused in a single project (M1) and
required at a hub (M3): exit 2, `ok` false, the M-text in `error`.
`X/test_hub_state__wf_wave.py` gives each real answer to `WJ` (`node WS dump refused <file>`):
`blocked`; and runs the accepted `--repo api` at a hub. No code crosses:
`origin-report` (tests 14, 15 on `WJ`); `origin-refusals` (`ORDER.md` 1.2: section 7). One
reading with the other three scripts: P1 to P9 of `RX`, part of this plan (D2, D4, D6 to D8,
D10, N4, 3.3's `agents`, `spent` and word for a bad argument).

**One home for each fact.** Read, never retyped: the tiers, the thresholds, the schemas. 3.4's
three directories are tied to the globs of `V/policy/artifacts.toml` (`lint::ties`). New shared
names: 3.4's step names; `WS`'s exports; `wf-wave-1` to `-8`; WW-1 to WW-5.

**Facts about tools,** four (item 102's `parallel()`; what `UT` 1 refuses in the hand-written
part, comments and strings included; a child's `phase()` titles under `UT` 2; `UT` 6 and 10
under their stubs): `ORDER.md` 9.9, moved unchanged.

## 5. Design decisions

- **D1. SB-F3.** `!u.deferred` is false for every unit (`deferred` is an array): struck.
- **D2. Step names.** `shipped_lint.step_name_problems` holds every `step(` inside `converge(` to
  `review-<w>-l<x>-p${…}`, `fix-…` or `arbitrate-l${…}`, a literal slot taking no hyphen, so the
  spec's `integration-review-r<k>`, `security-r<k>`, `ux-review-r<k>`, `holdout-r<k>-b<i>` and
  `arbitrate` become 3.4's, written as in `wf-verify` D2: `` `review-${lens}-l${LOOP}-p${k}` ``,
  `lens` an agent's name or `` `holdout-b${i}` ``, and `` `arbitrate-l${LOOP}` `` (`lint::names`,
  which reads `WJ` and `SP/tables/step-methods.toml`, never a method's `## When`). The tool
  reads the identity, never the name. WW-3.
- **D3. A fix round that delivered nothing ends the run `partial`.** `gate wave` keeps a round's
  number while the head stands (`_round_write`): a further pass has no round, and the tool's replay
  answers `no_result` for it.
- **D4. `holder: true`.** A holdout finding is fixed by a fix story, so `fix` must be given it; the
  script keeps the wall itself, as the tool's replay does (`lint::rebuild`).
- **D5.** The checkpoint's word is the run's; a `done` it does not confirm says M2.
- **D6.** `direct` is passed when `config.revise` holds a note; the note reaches each review.
- **D7.** The universal child is a stamped temporary script with one step and no `phase()` call;
  every scenario of `WT` runs the real `SJ`. WW-5.
- **D8.** The thresholds are named one by one: a key of `g.holdout` cannot replace one, and none
  has a default.
- **D9.** The UI review's lenses are the four that need the running product; the spec names none.
- **D10. The next passed round confirms a claim on a measured or holdout finding** (WW-1;
  `ORDER.md` 9.6). The round `fix-measured-verdicts`, below this unit, builds the rule in
  `verdicts._measured_review`; `WJ` adds the same lines (`lint::rebuild`). A reviewer's finding
  is closed only by a reviewer's `claim_checks`.

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| A wave id or `repo` `../x`, `W 1`, `-C/x`, `W-é`, `*` | `failed`, M0, no step | `hd::bad_arg` |
| The gate `ok` false, or not passed with no finding; a reviewer dead or on another commit; an evaluator with another `head`; `config.holdout` lacking a number | `failed`, the cause named | `gl::unmeasured` |
| `config.revise` no object; a child result `null`, with no `deferred` array or no `merged_sha`; a fix unit with no `fixes` | no note; `runStories`' lost child; `[]`; not delivered; the claim `fixed`, commit `''` | `gl::direct`, `fx::undelivered` |
| The agent budget spent in a review; `pending` after a fix | `partial`: M7; M4 | `gl::blocked`, `pt::pending` |

**5.2 Kill points and shared state.** The script writes nothing: every write is a command's. After
a kill the next survey re-enters and 3.5 starts the run by its answer. The stops are one variable,
read after `converge()`.

**5.3 Destructive actions.** None: `--settle` and the integration worktree are the gate's.

**5.4 Text the unit reads but does not control.** Nothing is granted: the wave closes on the tool's
verdict at the checkpoint (`SB` 3.2). Closed: the arguments (`safe()`, else
M0); the relayed objects (their schemas; 3.4's keys, `lint::reads`); a child's result (five keys,
each by a type test); findings and claims (into a prompt only through `walled()`); ids and paths
(every command is a literal and `safe()` ids, `cmd::forms`).

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `L2-catchup-fix-1` | 1 to 4 the typed, required `config` members (`schemas`, `prelude`: built); 5 no silent default: `holdoutFindings` throws (`prelude`: built), `WJ` hands the survey's three by name (`gl::thresholds`), `SP/topics/wave-script.md` | `fixed` |
| `P3OPS-22` | 1 a fix story's result carries what its fixer disputed: `SJ`, closed to this wave. 2 `fix()` maps it: a row of `claimOf`, not built while 4 is missing. 3 a scenario: `fx::undelivered` holds today's rule. 4, found here: the tool reads a wave's fix as `fixed` always (`_fix_of`, `implicit`) and a pass at an unmoved head has no round | `left-for-builder`: "Built here: `claimOf` as the one place; 3 for the rule that stands; remainder for W2, G3, G6a: WW-2" |
| `P3OPS-07` part 4, the harness half; `AU-S2-01` part 5 for `wave.md`; SB-F3 | `pt::resume`; section 2's two sentences; D1 | built, recorded in this unit's outcome file: the entries are `survey-build`'s and `story-rest`'s |

Written here (WW-3, -4, -5 also for `wf-verify`). **WW-1** (G3) is ORCH-39 in the ledger,
closed by the round `fix-measured-verdicts` before this unit is cut: D10. **WW-2**
(W2, G3, G6a): the dispute of a fix story, one round once this unit and `story-rest` are
closed. **WW-3** (A6a, A6b): the `## When` lines of five method files name the old step names
of `wave` and `verify`; one round once this unit and `wf-verify` are closed. The texts of
both are `ORDER.md` 8, moved there unchanged. **WW-4** (S3): N1's sentence.
**WW-5** (B5): `HM` keeps a child's phases apart, so `UT` 2 runs the real child under each parent.

## 7. Tests

In `WT` unless a file is named, through the shipped `WJ` in `HM`, children of criticality `medium`.
A refusal test first shows the input accepted.

| Test | Proves | Break |
|---|---|---|
| `pt::clean`, `::needs` | The calls in order on 3.4's rows; 12 agents for two stories (2 × 4, survey, gate, adversary, close). `needs` false, false, no batch: one review step; true, true, two batches: five, in one `parallel()` | Run the security step always |
| `pt::fixed`, `::gate_failed` | The claim holds the delivered story's sha; pass 2's gate has no `--settle`, its reviews name the fix range; after a failed gate no `new-fix` clerk, no reviewer | `--settle` in every round; ask `new-fix` when the gate gave units |
| `pt::limit`, `::pending`, `rm::again` | Two open, `stories_per_run` 1: one child, M3, no gate; `agents` 60: none. M2 to M5 and M7, each followed by a second run that goes on | Go to the gate with stories left |
| `pt::resume` | D1. Units `delivered`; `ready`; `green`, `blocked.open`; `evidenced`, `merge` approved; `ready`, `deferred: []`; `ready`, `deferred: [f]`; a fix story: the 2nd, 4th, 5th, 6th, 7th start, in order, each as `position`. None to start: the gate at once. `rounds_used` 2, cap 3: one pass, then the cap's rule | `!u.deferred` back; `used: 0` |
| `hd::args`, `::bad_arg`, `::refused`, `::close` | 3.3's first three rows and its last; 5.1 | Adopt the run before classifying |
| `gl::cap`, `::direct`, `::spent`, `::blocked` | Cap 3, a finding kept: three passes, `arbitrate-l1` at pass 3 with the plain findings only, a fourth pass, `blocked`, `cap`; a `spec_gap` ruling. A note, `rounds_used` 2: pass 1, no arbiter, a fix, pass 2. `rounds_used` 3: no pass. A reviewer `blocked`: `needs_human`; the budget: M7 | Arbitrate with `direct`; read every `blocked` as a refusal |
| `gl::thresholds`, `::unmeasured`, `::measured_claims` | D8; 5.1. Thresholds 0.9, 0.7, 0.1, a must-pass scenario at 0.65: a finding (none under the canned 0.6); at 0.70: none. D10 by hand: a holdout finding claimed fixed, its scenario passing in the next passed round: `resolved`, converged in 2; under its floor again: `not_resolved`, open to the cap, in no arbiter's prompt; the same pair for a failed gate round's finding; a reviewer's finding no reviewer checks stays open | Spread `g.holdout` last; a default threshold; resolve a key the round raises again |
| `fx::undelivered`, `::none`, `::no_units`, `::short` | D3, `P3OPS-22`. Two fix stories, one delivered: claims `fixed` with the sha and with `''`, the next round runs; a child result carrying `disputed` changes nothing. None delivered: M6, no further gate. `new-fix` `ok` false: M8. `skipped`: M5 | Claim `disputed`; go on with nothing delivered |
| `walls: no walled text reaches an agent denied holdout` | `UT` 10's two plants in every reviewer answer and a child's `deferred`, and a spike the evaluator asks with the marker in its question: the marker is in no prompt or label outside `HOLDERS` but the runner's prompt; claims carry no text | Drop a `walled()` filter |
| `res::keys`, `cmd::forms`, `contract` | 3.3 on every path: keys, types, the schema, its size. Every clerk command is a row of 3.4. Each prompt starts with its method line, and the method's Result names each required `data` key | Drop `spent` on the early return |
| `WL` `lint::node`, `::names`, `::rebuild`, `::reads`, `::ties` | `WT` passes in Node. `step_name_problems(WJ)` is empty. `clean`, `fixed`, `gateFailed`, `theCap`, `holdoutFixed`, `holdoutAgain` dumped: `verdicts.rebuild` with `perimeter="wave"`, the dumped gate answers as `rounds` and the thresholds gives the script's `outcome`, `reason`, `passes`, `rounds_used`, `head`, nothing skipped. Each member `WJ` reads off a relayed object is `required` in its schema, but `config.revise` and `holdout.{seed,contracts}`. 3.4's directories | A fifth pass after the cap; read `g.round` |
| `U/test_wf_wave_seam.py` `seam::commands`, `::keys` | Each line of `node WS commands` (run and wave id replaced), in a project of `survey_build_project`: no usage error, an object of its schema. A real `survey wave`, `gate wave` (passed, failed) and `story new-fix` carry 3.4's keys, typed; a fix unit's `fixes` holds its key | `--subject` spelt `--wave`; read `unit.fix` |

The seam test gives `bin/vsdd` what `../wave-3/ORDER.md` 6.4 names; its caller marker is
`story_ready.write_caller`'s (`RS` P5). No test pins how many scripts ship.

## 8. Order of work, and what the builder returns

Before the start, in the base and passing: `prelude` with its fourth round, `origin-manifest-r4`,
`story-rest`, `survey-build`, `delivery-governed`, `gate-wave`, the round `fix-measured-verdicts`. Order: (1) `WS` with `pt::clean`; (2) `WJ` stage
by stage, `tools/build.py` after each edit, with `WT`; (3) `WL`, the seam and cross tests, the corpus; (4) the
spec files, `python3 -B rewrite/tools/spec_lint.py`. While working: `node --test` on `WT` and
`UT`; `uv run --no-sync pytest -q` on `WL`, the seam test, `T/lint/test_{lint_steps,roster_lint}.py`
and `TH/test_ordinary_commands.py`; once, waited for, the whole suite
(`--ignore-glob='tests/cross/*'`), `tools/build.py --check`, `tools/check.py static`. The real
story run is made from the worktree before the unit lands. Return: the template's seven items;
the bytes of `WJ`; WW-2 to WW-5 as findings.

**Open questions.** None; no probe.