# Unit plan: `story-rest` (wave 3, package W2)

Brief `SP/packages/W2.md`; implements `SP/workflows/story.md` and `SP/topics/story-script.md`; read with
`SP/commands/{story-deliver,gate-red,gate-green,spike-open}.md` and
`SP/topics/{spikes,prelude-run-spike,governed-delivery,human-stops}.md`. Base: trunk `8e1bbf81`. Builds
on `rewrite/plans/step-6/story-workflow.md` (`SL6`): its paths 1 to 13 and D1 to D20 stand but where
this plan changes them.

**Planned against** the trunk's code for the first list of section 4, and promises, not code, for
`delivery-pr` (its plan, 3.1), `spike-bounds` (1.4, O1), `agents-analysis`, `agents-builders` and, of
this wave, `prelude` (in the base at the cut), `delivery-governed` and `flags-story`. `RW` =
`RESOLUTIONS-workflows.md` here. Line numbers are the trunk's; after `prelude`, find a statement
by its text.

Paths as `../ORDER.md`; `SP` = `rewrite/spec`; `SJ` = `WF/story.js`; `SS` = `TW/story_scenario.mjs`;
`st::x` and `sr::x` are the tests named x of `TW/story.test.mjs` and `TW/story_rest.test.mjs`; `se::x`
is `U/test_story_rest_seams.py::test_x`; `sw` = `T/lint/test_story_workflow.py`; `<r>` a delivery round.

## 1. Scope

**1.1 Built by this unit.** The story script as the widened tool answers it: a failed CI and a waiting
merge end as the spec says, with the link in the result; a repair that needs a frozen test changed
goes to the test-writer, is re-frozen and repaired again in the same run (PL4-19); a step's spike is
served inside the run within the survey's limits. Scenario tests on the shipped file; seam tests through the real gates, delivery and
spike ledger.

**1.2 Already there.** `SJ`, lines 3739 to 4084: `end`, `takeGreen`, `review`,
`evidence`, and the delivery loop, which repairs `ci_failed`, `conflict` and `review_stale`, answers
`awaiting_merge` with `needs_human` and any other state with `blocked`. `step()` serves a spike
within the limits and the script sets none (`SL6` D18). `SS`; 78 tests in `TW/story.test.mjs`; two
in `sw`.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| `queued`, hand commits, claims, a head no step moved (`SL6` D17) | `team-delivery`, `hand-commits` (6) | The schema refuses the state; a state outside the three is `blocked`, "Delivery stopped in state <s>." (`sr::odd state`) |
| `gated()` with `each`, the relay text, stage 2 of `survey.config`, the walled filter; `--repo` | `prelude` (RW P3, P6); `hub-state` (4) | In the base at the cut; the survey refuses `--repo` |
| The spike probe and the `pr` run of the story tier | `e2e-story` (4) | - |
| A closed named spike's finding in the unit (`spike_findings`, RW S2; `P3OPS-14` part 5) | `close-out` (SR-3): struck for wave 3 at the close (`ORDER.md` 9) | The step asks again and the ledger's cache answers under `covers` (a limit written in `SP/workflows/story.md`) |

**1.4 Ordinary use.** Entry: `/vsdd-factory:story <id>`, or a parent's child call, through the
harness on the shipped `SJ`. Every row of `SL6` 3.5 stays held by `TW/story.test.mjs`, unedited but
for D9's test.

| # | Must work | Test |
|---|---|---|
| 1 | `deliver-1` answers `ci_failed` with `detail` and `reviewed_sha`: `repair-1`, loop 2, `deliver-2` merges; `pr` in the result | `sr::ci failed`, `se::ci_failed` |
| 2 | `awaiting_merge`, with a link or (local mode) without: `needs_human`, the summary of 3.3, `pr`. The next run, at `evidenced`, delivers | `sr::waits`, `st::each position starts at its stage` |
| 3 | A repair meets a frozen test that must change: `repair-<r>` blocked with `data.test_defects`, `test-defects-r<r>`, `repair-<r>-again`, loop 2 over the range's files, delivery | `sr::refreeze`, `se::refreeze` |
| 4 | A step returns `needs_spike` within the limits, at each stage (`tests`, `implement`, a lens, both fixers, `evidence`, `repair-1`): one isolated runner, opened with the step's key; the step runs again with the finding, also after a gate retry; the run delivers; `spikes` counted, for a child too | `sr::spike each stage`, `sr::child spikes`, `se::spike_open` |
| 6 | A story whose `tests_method` or `impl_method` names another method of its agent | `sr::own method` |
| 12 | A person's `direct`, the rounds at the cap less one: no arbiter, one more round | `sr::direct` |
| 13 | Flag items of the unit or a green result: named in each pass; only `checked` covers | `sr::flag items` |

| # | Must be refused or stopped | Test |
|---|---|---|
| 7 | A spike over a limit, or refused by the tool: `blocked`, no `--outcome failed` | `sr::spike limits`, `sr::spike refused` |
| 8 | A second report of frozen tests in one round; a blocked repair with no report; a report from a kind without a red gate: `blocked`, no test-writer step, no review, no delivery | `sr::refreeze twice`, `bare`, `docs` |
| 9 | A repairable state with no usable `reviewed_sha`: `failed`, naming the field | `sr::no reviewed sha` |
| 10 | `ok: true` in a state the script cannot act on | `sr::odd state` |
| 14 | A walled finding: in no fixer's or arbiter's prompt | `sr::walled` |

The corpus: none. No shell text is read and no new command form is dictated.

## 2. Files

**New.** `TW/story_rest.test.mjs` (`sr`); `U/test_story_rest_seams.py` (`se`);
`X/test_delivery_governed__story_rest.py`.

**Extended.**
- `SJ`, the hand-written body. Story-path statements that change (the wave's rule 1):

| | Statement at the base | Becomes | Held by, unchanged |
|---|---|---|---|
| S1 | Line 4042: the `awaiting_merge` return | The same test and word; the text is `waits(d)` (3.3) | `st::awaiting merge ends needs_human` |
| S2 | Lines 4056 to 4058: `const r = await gated(u.impl_agent, 'repair-<r>', ...)` | `let r = await repair('repair-<r>')`: as before, but the task gains `frozen` (3.2) when `u.red_gate` and the options `data: S_IMPLEMENT_DATA` | `st::a conflict is repaired, reviewed and delivered`, `a repair of a non-implementer kind goes to the kind builder`, `a repair that touches a frozen test ends the run` |
| S3 | Struck at the close with RW S2: `where` is not changed | - | - |
| S4 | `review()`: the `converge({` call | Gains the member `direct` (RW P4) | `st::a disputed finding is arbitrated and dismissed` |
| S5, S6 | `review()`: the prompt's "Account for each of"; `coverage_missing:` | Each gains `flagItems`, as RW S4 writes it | `st::a finding is fixed and the next pass converges`, `a security check does not cover an adversary skip` |

  Added, inside `try` beside `takeGreen` (block scope: no clash with a prelude name):
  `waits`, `repair`, `flagItems` and its update in `takeGreen` (RW S4); in the loop, `if (d.pr)
  out.pr = d.pr` after the relay, the `reviewed_sha` guard after the rounds test, and the branch of
  3.2 between S2 and the unchanged `if (r.status !== 'done')`; a comment on the `!d.ok` branch (D10).
- `SS`: `surveyResult` is `prelude` H1's; `stepRows` gains
  `^repair-\d+-again(-retry\d+)?$` (as the repair row) and `^test-defects-r\d+(-retry\d+)?$` (as the
  `test-defects` row); a stub for `vsdd-factory:spike-runner`; the spike row of `contract` (3.2);
  exports `spikeFinding(extra)`, `askOnce(times)`; section 7's scenarios; `dump <name> [<file>]`:
  the file `{unit, deliveries, run_id, project_dir}` is laid over the scenario, each call gains
  `label` and `prompt`, and `spikes` lists each runner's `prompt` and `result`.
- `TW/story.test.mjs`: one test changes, `every method is dispatched by some scenario` (D9).
- `sw`: `SCENARIOS` gains `"refreezeAfterRepair"`; a second wrapper,
  `test_story_rest_scenarios_pass_in_node`.

**Generated** (`tools/build.py`): the stamped region of `SJ`; `H/workflow-scripts.toml` once
`origin-manifest` is in the base.

**Spec files.**
- `SP/workflows/story.md` (with AU-S2-01, section 6). Deliver stage: "When the repair needs a frozen
  test changed the builder returns `blocked` with `test_defects`; the test-writer runs
  `test-defects-r<n>` (`test-fixes`, ending with the re-freeze) and the repair runs once more as
  `repair-<n>-again`. A second report ends the run blocked." "Where it stops for a person": "In
  local mode there is no link; the summary names the kind." A section "Spikes": "A step's spike is
  served inside the run, within the survey's two limits; the script sets none. The finding of a
  named spike a person ran for the story's `blocked` decision is not carried into the next run:
  a step that needs it asks again, and the ledger's cache answers."
  Review: the two sentences of RW P4 and S4.
- `SP/topics/story-script.md`: the skeleton's delivery loop, `where` and `review()` as built.

Other packages' sentences are findings. SR-1 (A4): the sentences of RW section 7 for
`P/methods/fix-findings.md` and `test-fixes.md`. SR-2 is `prelude`'s now (RW P8). SR-3 (S3, C1, W2; `close-out`): the unit's `spike_findings` and the script's reading of it (RW S2). SR-4 (`close-out`): D10's branch, its scenario and
its test go.

**Not touched.** `workflow-lib/`, `TW/{harness,universal.test}.mjs`, the toys, `tools/build.py`
(`prelude`); `E/`; `P/{agents,methods,schemas}/`; `S/`, `G/`, `D/`.

**Test support.** `SS`; `U/gate_project.py` (`make_project`, `red_commit`, `commit_story`,
`env_with`, `run_gate`); `U/test_registers_spikes_support.py` (`open_run`, `marker_for`, `spike`);
`delivery-pr`'s `U/delivery_pr_fixtures.deliverable_pr` and its `gh` double. One `se` project path
holds a space and `é`.

## 3. What the script provides

**3.1 The result** (to a person, a driver and the parent workflows of waves 4 and 5). Arguments as
`SL6` 3.2. Keys on every path: `workflow`, `subject`,
`status`, `summary`, `passes`, `advisory`, `deferred`, `pr`, `merged_sha`,
`verdicts`, `agents`, `spikes`, `counts: {agents, spikes}`; standalone, after a survey that opened a
run, also `progress`, `decisions`, `next`, and `status` is the checkpoint's (`SL6` D1). `out`, filled
by `end()`, builds it on every path. The script's word:

| Path | Word | `pr`; `merged_sha` | Close |
|---|---|---|---|
| Merged | `done` | link or `""`; the commit | plain |
| `awaiting_merge` | `needs_human` | link or `""`; `""` | plain |
| A blocked step, review or repair; a spike over a limit or refused; rounds spent; delivery not `ok`; an odd state | `blocked` | the link once a delivery named one; `""` | plain |
| No usable result; a throw; no `reviewed_sha` | `failed` | the same | `--outcome failed` |
| No valid id; the survey refused with no run | `failed`; `blocked` | `""`; `""` | none |

Nothing is thrown out of the script (`SL6` D5).

**3.2 The steps**, added to `SL6` 3.4. `frozen` is the sentence " The tests frozen at the red gate
are read-only for you. If one must change (a conflict marker inside it, or the green gate says
"frozen test changed"), resolve and stage what is yours, then stop: return status "blocked" and list
each such test in data.test_defects."

| Step: agent, method | Task adds | Closing; data | Read |
|---|---|---|---|
| `repair-<r>`: `u.impl_agent`, `fix-findings` | the state and `detail`; `frozen` when `u.red_gate` | `gate('green') --since <reviewed_sha>`; `S_IMPLEMENT_DATA` | `data.test_defects`; the green entry |
| `test-defects-r<r>`: test-writer, `test-fixes`; only when `u.red_gate`, `repair-<r>` is `blocked` and `test_defects` is not empty | "Delivery failed (<state>): <detail> The repairing builder reports these frozen tests as needing a change: <JSON>. Correct each one that must change; if a merge is in progress, resolve its markers in these tests, stage them and commit. For each you leave unchanged, say why in your summary." | `gate('red') --refreeze`; none | `status`, `summary` |
| `repair-<r>-again`: as `repair-<r>` | " The test-writer answered your report of frozen tests: <its summary>" | as `repair-<r>` | as `repair-<r>` |
| a spike (the prelude's `runSpike`): spike-runner, `spike` | - | none; `S_SPIKE_FINDING` | by `step()` |

A step that is not `done` ends the run as at the base (`failed` for `failed`, else `blocked`).
`contract` holds a spike call to: the agent's roster tier or the override; `isolation: 'worktree'`;
`agents/spike-runner.md` and `methods/spike.md` on disk, the first listing the second; a prompt that
begins `Method: spike.` and holds `spike open --run <run> --step story/<subject>/<name>.<n>`, `<name>`
and `<n>` those of the step result that asked just before it.

**3.3 Texts.** `waits(d)`: "Story <id> passed every gate and waits for a person's merge decision",
then " (<needs_person>)" when set, ": <pr>" when set, and ".". The error, through `catch`:
"Delivery answered <state> with no usable reviewed_sha." `tests-first`'s remedy, "Return blocked again, with
data.test_defects naming <path>", is followed as the refused caller in `se::refreeze`.

**3.4 Changed promises.** The `awaiting_merge` summary has no reader in `next/` (`git grep "passed
every gate"`: `SJ` alone). `repair-<r>` carries `data.test_defects`: `verdicts._classify` counts
only records with a `pass`; `step-results` judges gates and findings, not `data`. For
`team-delivery`: the repairable states are one array literal; `queued` is one branch beside
`awaiting_merge`.

## 4. What the script needs

**In the code at the base.** `workflow-lib/prelude.js`: `step` (serves a spike while `spikes.length
< spikes_per_step` and `RUN.spikes < spikes_per_run`; a `refused` finding is `blocked`,
`spike_limit`), `gated` (returns a step that is not `done` as it is, `data` included; a gate that
keeps failing ends as `made(...)`, `data: {}`), `runSpike`, `relay`, `converge`, `safe`, the `S_*`
literals of 3.2. `TW/harness.mjs`: `runWorkflowFile` (a stub is found by label, then agent type,
then `*`; a call records `isolation`), `minimal`, `validateValue`. `G/gatelib.py`: `_green` fails
statically with `frozen test changed: <file>`; `_refreeze` computes the frozen set afresh.
`R/tests_first.py::_frozen_block`. `S/spikes.py`: `_step_asker`, `unit_of`.

**Seams with what is in the base at the cut.**
- `delivery-pr` 3.1: `ci_failed` is `ok: true`, exit 0, with `pr`, `detail` ("<check>: <link>", or
  the build's last line) and `reviewed_sha`; it never returns `awaiting_merge` or `queued`.
  `se::ci_failed` builds its project as that unit's `tf::ci_failed` does.
- G2 (the trunk): `se::refreeze`. S6 and `spike-bounds`: `se::spike_open`; the opening line has the
  form of `spike-bounds` O1.
- `agents-analysis`: `P/agents/spike-runner.md`, `P/methods/spike.md`: After, since
  `contract` needs both files. `agents-builders`: its methods, one-sided.

**Seams with units built at the same time.**
- `prelude`: **this unit is cut After it** (RW 4); its H1, H2 and H10 are in the base, and none
  of their statements is changed here (RW P5, P6). `runSpike(req, stepKey, phase)` dictates `spike
  open --run <id> --step <key> --ref <ref> --json` when given a key; `gated()` hands back a blocked
  step's `data`; `converge(c)` reads `c.direct` (S4) and itself withholds walled findings (RW P3).
- `flags-story` (RW S4): `u.review_items` and a passing green entry's
  `metrics.flags.review_items`, each a list of strings or absent.
- `delivery-governed`: the `awaiting_merge` answer of RW S8.
  `X/test_delivery_governed__story_rest.py`: the real answer for a story on a protected path, laid
  over `clean` through `dump`: `needs_human`, the summary of 3.3.
- **Struck at the close** (`ORDER.md` 9): the story unit's `spike_findings` (RW S2). No table says
  which agent rows a story dispatches, so the survey cannot prove with `spikes.covers` that a
  finding may reach every step. S3, D7, the rows that were marked N1 and
  `X/test_survey_build__story_rest.py` are gone; SR-3 hands the whole to `close-out`.

**One home.** Read, never retyped: the story-kind rows (`V/policy/artifacts.toml`), the roster, the
schemas, the relay text. New shared names: the step names `test-defects-r<r>` and
`repair-<r>-again` (`SJ`); `SS.spikeFinding`, `SS.askOnce`.

**Facts about tools.** Held by tests on the trunk: `U/test_gate_green.py::
test_frozen_test_changed_fails`; `U/test_gate_refreeze.py::test_refreeze_records_changed_and_added`;
`TH/test_tests_first.py::test_frozen_tests`. A named spike's entry has the asker `spike`, so
`_cached_finding` never returns it to a story step (`unit_of`): hence SR-3.

## 5. Design decisions

- **D1.** A frozen test in a repair goes through `test_defects`, not through the list of frozen
  files the step 6 order asked of S3 or G2: the hook already tells the blocked builder to report
  so, the spec's flag and team sections name the same channel, and no tool changes. A builder
  cannot change a frozen test: one enters a repair by the tool's merge-in or a needed correction.
- **D2.** Once a round, as in the implement stage; the names carry the round, because step records
  are keyed by name within a run and `test-defects` is the implement stage's.
- **D3.** `repair-<r>` carries `S_IMPLEMENT_DATA` for every kind (each implement method's Result
  names `test_defects`); the test-writer branch needs `u.red_gate`.
- **D4.** `waits(d)`: governed delivery in local mode has no pull request; "PR  passed" is wrong.
- **D5.** `out.pr` follows every answer that names a link.
- **D6.** The script adds nothing to the spike protocol and reads no `spikes_used`: the limits are
  the survey's, the wrapper blocks early and `spike open` measures (`SP/tables/limits.toml`).
- **D7.** Struck with RW S2 (section 4).
- **D8.** `direct` is the one statement S4 (RW P4); nothing is written for `each`.
- **D9.** `every method is dispatched by some scenario` reads every file of `P/methods/`; wave 2
  adds methods no story dispatches. Its set becomes the methods of the `[[story-kind]]` rows with
  `test-fixes`, `fix-findings`, `review-story-diff`, `security-review`, `arbitrate`, `demo` and
  `spike`; if the base at the cut already narrowed it, the narrower stands.
- **D10.** The `needs_person` wording of the `!d.ok` branch stays, under a comment: after
  `delivery-governed` no answer is `refused` with `needs_person` (its 3.7). `st::delivery refused
  for a person names the kind` still holds the branch; SR-4.

**5.1 When it cannot measure, and input it does not expect.**

| Input | Result | Test |
|---|---|---|
| `ci_failed`, `conflict` or `review_stale` with `reviewed_sha` empty or not `safe()` (`-x`) | `failed`, the text of 3.3; no repair step | `sr::no reviewed sha` |
| `ok: true`, state `checkout_dirty` | `blocked`, "Delivery stopped in state checkout_dirty." | `sr::odd state` |
| `repair-<r>` blocked; `test_defects` `[]`, or absent (a `made()` result) | `blocked` with the step's summary | `sr::bare`, `st::a repair that touches a frozen test ends the run` |
| `test-defects-r<r>` blocked; failed | `blocked`; `failed` with `--outcome failed` | `sr::writer stops` |
| The runner returns nothing; `refused` | the prelude's inconclusive finding and the step again; `blocked` | `sr::spike refused` |
| `u.blocked` absent; a flag list that is no array | no `direct`; no item (RW S4) | `sr::direct`, `sr::flag items` |

No `except` and no default is added.

**5.2 Kill points and shared state.** The script writes nothing, and no record has two writers
here. A run cut inside a round is taken up by position: after `repair-<r>` with a merge still open
the unit is `dirty` and `deliver-1` answers `conflict` again (`SP/commands/story-deliver.md`), so
`repair-1` runs; after `test-defects-r<r>` the position is `red` and `implement` runs; after
`repair-<r>-again` it is `green` and loop 1 runs on the whole diff. Held by `st::each position
starts at its stage` and `st::dirty work is announced`.

**5.3 Destructive actions.** None: the script deletes, moves and overwrites nothing.

**5.4 Text the unit reads but does not control.** (a) Delivery data, the tool's JSON under the
schema's enum: `state` decides the next move; grammar: `merged`, `awaiting_merge`, the three
repairable states; anything else is `blocked`. (b) `data.test_defects`, an agent's: it routes one
step to the test-writer and grants nothing; the hook decides who may change a frozen test, and the
re-freeze, the green gate and the verdict measure the result (`se::refreeze`). Grammar: status
`blocked`, a list that is not empty (the step's schema types it), `u.red_gate`; else the step's own end. (c) `detail`, `pr`, `summary`,
the findings: copied into a prompt or the summary, never decided on. All closed.

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `P3OPS-14` | 1 to 4 (the request, the hold, the route line, the release): `cycles`, `survey-plan`, `survey-story`. 5, a person's named spike reaching the asking step: struck for wave 3 (section 4; SR-3) | `left-for-builder`: "Built here: nothing of 5; remainder for `close-out`: the story unit carries `spike_findings` and the script reads it" |
| `S5P-N7` | 1 A3's runner: `agents-analysis`. 2 S6: landed. 3 H8: `spike-bounds`. 4 a spike scenario at the story tier: the harness scenarios and `se::spike_open` here; the probe is E2's | `left-for-builder`: "Built here: the story's spike scenarios; remainder for E2: the story tier's spike probe, with limits above 0" |
| `AU-S2-01` | 1 to 4, `SP/workflows/story.md`, spec text only: RW section 7's four replacements. 5: `spec.md` and `plan.md` are `wf-spec`'s and `wf-plan`'s, this wave; `wave.md`, `verify.md`, `feature.md`: their units | `left-for-builder`: "Built here: 1 to 4, and by W4 and W5 their files' part of 5; remainder for W3, W7, W6: 5" |
| `AU-P2-03` | 1 the gates, re-freeze and delivery: `AU-S2-01` 1 to 4. 4 the spike limits: confirmed, `SP/topics/spikes.md` "Limits" links the table. 2, 3 (decision choices, the ambiguous id), 5 (holdout thresholds), 6 (tier override), 7 (the `explain` example): other packages' spec files | `left-for-builder`: "Built here: 1, 4; remainder, a link in place of each copy: S4 (2, 3), G3 (5), B4a (6), H9 (7)" |

Not this unit's: `CL-R3`, `L2-catchup-fix-1` (`prelude`); `D33-17` (`delivery-pr`, then M4);
`D31-8` (`flags-story`), whose part 6, the script and the scenario, is built here (S5, S6). New:
SR-1, SR-3, SR-4 (section 2).

## 7. Tests

Own runs: `node --test tests/workflows/story.test.mjs tests/workflows/story_rest.test.mjs`; `pytest
tests/lint/test_story_workflow.py tests/unit/test_story_rest_seams.py`. Every `sr` test runs through
`runStory` and asserts `contract` empty.

| Test | Proves | Break |
|---|---|---|
| `sr::every end carries the result keys` | 3.1, a scenario for each row and the child form: key set, types, the shipped schema, the close | drop `verdicts` from the bad-id return |
| `sr::ci failed` | row 1: `repair-1` reads the detail, loop 2, `deliver-2`; `pr` set | take `ci_failed` out of the array |
| `sr::waits` | row 2 and 3.3 in four worked examples: link and kind, kind only, link only, neither; `pr` in the result | the base's sentence; drop `if (d.pr)` |
| `sr::odd state`, `sr::no reviewed sha` | rows 10 and 9; the same answer with a state and a commit that work is `sr::ci failed` | drop the state test; drop the guard |
| `sr::refreeze` | row 3: the order `repair-1`, `test-defects-r1`, `repair-1-again`, `review-adversary-l2-p1`, `deliver-2`; the three prompts, `frozen` only with a red gate; loop 2's items are `repair-1-again`'s `changed_files` | drop the branch; say `frozen` always |
| `sr::refreeze twice`, `bare`, `docs`, `writer stops`, `round names` | row 8 and 5.1; `docs` first passes with a red gate; two rounds after an implement-stage `test-defects` repeat no step name | `while` for `if`; drop `defects.length`; drop `u.red_gate`; one word for both ends; name it `test-defects` |
| `sr::spike each stage` | row 4, per stage: one runner, the key, the finding in attempt 2 and in `tests-retry1`, `spikes` 1, delivered | in the stamped `step()`, return the asking result |
| `sr::spike limits` | `SP/topics/spikes.md` ("if the limits do not allow ... `spike_limit`"), by hand: per step 1, one step asks twice: 1 runner, blocked; per run 1, two steps ask: 1, blocked; 2 and 6, three asks of one step: 2, blocked; 2 and 6, two asks: 2, done; 0 and 0: `st::a spike request ends blocked at the survey limit of 0` | `>=` to `>` in the stamped `step()` |
| `sr::spike refused`, `sr::child spikes` | row 7 and 5.1's last row; a child's `spikes` and `counts` | end `failed`; do not refresh `out.spikes` |
| `sr::spike contract` | 3.2: a wrong tier, no isolation, a key naming another step are problems | skip the row for a runner |
| `sr::own method` | row 6: each method on disk that a story builder's file lists and whose Finish names its stage's gate, the ten of the base pinned | a literal `failing-tests` |
| `sr::direct`, `sr::flag items` | rows 12, 13: the worked cases of RW P4 and RW S4 | theirs |
| `sr::walled` | row 14, with RW P1's two plants, in loop 1 and in a repair's loop; the run ends `blocked` | pass `holder: true` |
| `st::every method ...` (changed) | D9 | drop `spikeServed` from the scenarios |
| `sw::test_script_records_rebuild_to_the_script_verdict[refreezeAfterRepair]` | the tool's rebuild equals the script's verdicts after a re-freeze round | `must` from `repair-1` |
| `se::ci_failed` | the real `ci_failed` answer validates as `S_DELIVERY` and drives `repair-1` | as `sr::ci failed` |
| `se::refreeze` | the three closings of `refreezeAfterRepair`, dumped with a real run and story, run by `run_gate` after a commit that changes a frozen test: green fails naming the file; the re-freeze passes as the test-writer; green `--since` passes with the file in `changed_files` | drop `--refreeze` from the closing |
| `se::spike_open` | the runner's opening line of `spikeServed`, dumped with a real run, opens an entry whose asker is `story/<id>/tests.1` once `steps.store_step` holds the asking result | `RUN.wf = 'stories'` |
| The cross tests | section 4; written, not run | - |

The environment: the template's list, and `ORDER.md` 6.4 for the cross test. The `se` projects are built under `tmp_path`; `node` is
started with a closed standard input and `cwd` `next/`, bounded at 600 seconds a run.

## 8. Order of work, and what the builder returns

Before, in the base (After): `prelude`, `delivery-pr`, `spike-bounds`, `agents-analysis`.

1. `SS` (section 2); the tests of `TW/story.test.mjs` pass unedited.
2. `SJ`: S1 and `out.pr`; the guard; S2 and the branch; S4; S5, S6 and
   `flagItems`; `tools/build.py` after each save, `--check` clean; the `sr` tests beside each.
3. D9's test; `sw`; `se`; the cross tests.
4. The spec files; SR-1, SR-3, SR-4 in `extra-widen-story-rest.json`.
5. The own runs; `tools/check.py static`; the whole suite once, waited for.

Traps: no string or comment of `SJ` holds `process`, `require`, `fetch` or `module` before `.` or
`(`; no `agent(` or `workflow(` call, no tier key. The orchestrating session makes the real story
run from the worktree before the unit lands.

Return: the seven items of the template, and whether `agents/spike-runner.md` and the methods of
`agents-builders` were on disk at the cut.
