# Wave 3 seam review: the workflows group

Units: `prelude`, `story-rest`, `wf-spike-discover`, `wf-spec`, `wf-plan`, `wf-ingest`. Reviewed on
2026-11-27 against the six plans in this directory, `../SHARED-FILES.md`, `../ORDER.md`, this
directory's `ORDER.md` (the planning-groups row for this group) and the code at trunk `8e1bbf81`.
`wave-3/paths.txt` is not written yet, so "inside another unit's lines" was checked against the
file lists the plans themselves give. Paths are abbreviated as in `../ORDER.md`; `PR` is
`workflow-lib/prelude.js`, `UT` `TW/universal.test.mjs`, `HM` `TW/harness.mjs`, `SS`
`TW/story_scenario.mjs`.

**Verdict.** The group does not fit together as planned. Two blockers: the four `wf-*` plans are
written against the base universal tests and harness, which `prelude` replaces, and `spike.js` plans
a direct `agent()` call that the roster lint refuses and that only the prelude could replace. Once
both are fixed, `prelude` goes first and the other five can be built at the same time.

What the group row asks about, in short:
- `gated()` with `each`: no consumer in this wave (`feature.js` is wave 4); `wf-plan` correctly
  avoids it (D4); the seam with `gate-plan`'s `metrics.missing` matches `W2/gate-plan.md` 3.3.
- `direct` after a cap: built in `converge()`, but no unit writes the caller (WG3-workflows-3).
- The relay text: consistent. `story deliver`, `plan schedule` and `gate ingest` are in
  `JOB_COMMANDS`, `gate spec` and `survey` are not, as `SP/topics/long-commands.md` says. H1 carries
  the new sentences into `SS.BACKGROUND_SENTENCES`.
- Stage 2 of `survey.config`: correct in itself; the canned surveys of the `wf-*` units and one
  statement of `SS` are not lined up (WG3-workflows-1, -4).
- The scenario harness and its stub: see WG3-workflows-1 and -7.
- What the scripts ask of `survey-plan`, `survey-build` and the agents: see WG3-workflows-5, -6,
  -13 and -17.
- A spike served inside a run: consistent. Every key has the form `<wf>/<subject>/<name>.<n>`, an
  empty subject gives `plan//outline.1` and `discover//research-market.1`, which `steps.step_key`
  reads as `_`. The person's spike uses an empty key, which leaves `--step` out (P-A, prelude p7).
- The manifest: `origin-manifest` (T14) lists every `WF/*.js`, so each new script gets its row
  from `tools/build.py`. Nothing in the group writes the manifest by hand.

## Blockers

### WG3-workflows-1. The `wf-*` plans are written for a universal-test mechanism that `prelude` removes

`prelude` (3.2, 1.4 row 6) runs universal tests 1 to 13 on every shipped script, not 1 to 6.
Each script is steered only through a `UNIVERSAL` export in `TW/<name>_scenario.mjs`. A script
without that export gets the story defaults: the object `{story: 'S-1.01', request: 'r'}` and the
text `S-1.01`. Every canned survey must also carry the typed `config`, because `HM` line 239 checks
every stub's answer against its schema, and H8 makes `tier_override`, `review_rules` and `holdout`
required.

None of the four `wf-*` plans knows this:
- `wf-spec` says "Universal tests 1 to 6 run on `SJ` as they stand" and `config = {tier_override:
  null}`.
- `wf-plan`'s test U is "`TW/universal.test.mjs`, unedited".
- `wf-ingest` plans against the base's test 6.
- `wf-spike-discover` asks for P-B instead: add `question` to the argument objects of tests 4, 5
  and 6 (base lines 252, 268 and 324). `prelude` does not build P-B.
- None of the four exports `UNIVERSAL`, and none of their canned surveys carries `review_rules` or
  `holdout`.

What fails under the story defaults:
- **u12** (the text form and the object form must give one survey command) fails for all five new
  scripts. The text `S-1.01` becomes the main argument: `--guidance-uri S-1.01` for spec, plan and
  ingest, a `--request-uri` for discover, a question for spike. The object form gives none of these.
- **Tests 4 to 6** fail for `spike.js`: with no question it stops at R1 and calls no agent. This is
  wf-spike-discover's own fact 1.
- **Every scenario** of a unit cut before `prelude` fails once stage 2 lands, because its canned
  `config` lacks members. `prelude`'s commit cannot fix them: those files are outside its paths.

`wf-spec`, `wf-plan` and `wf-ingest` do not ask to be cut After `prelude`. They also say "`prelude`
is read as the base holds it".

**Resolution.**
- Cut all four After `prelude`, and strike P-B and `X/test_prelude__wf_spike_discover.py`.
- Each plan adds, in its own scenario module:
  - a `UNIVERSAL` export. Suggested values: spike `{args: {question: 'q'}, text: 'q', free:
    'question'}`; discover `{args: {}, text: '', free: 'subject'}`; spec, plan and ingest `{args:
    {guidance: 'g'}, text: 'g', free: 'guidance'}`, with a `survey(s)` hook wherever a frame key is
    needed;
  - canned `config` built from `HM.surveyConfig()`;
  - its CLI guarded by the `isMain` test, as `SS` does it, so that `universalProfile()` can import
    the module.
- Each plan states that universal tests 1 to 13 hold over its script, test 10 included (see
  WG3-workflows-7).
- Any `contract()` that checks relay text compares it with the new text, through the clerk.md
  bullet, not with the base's sentences.

### WG3-workflows-2. `spike.js` rows O and C call `agent()` directly, which the roster lint refuses, and only the prelude could replace the call

`wf-spike-discover` 3.1 opens and closes a named spike with "one `agent()` call", using the
options of `runSpike` (`agentType`, "the runner's tier or `RUN.tier`", `isolation`), from the
script's hand-written region. At the base, `T/lint/test_roster_lint.py::workflow_problems` refuses
this:
- `DIRECT_AGENT_CALL_RE` (line 116): "a direct agent( call ...; steps go through step(), relay()
  or gated()".
- `TIER_NAME_RE` refuses any mention of `TIER`, `ROLE` or `OVERRIDE`, and the runner's tier
  cannot be found without them.
- Line 804 runs this check on every `WF/*.js`.

`runSpike()` cannot stand in for the call: its prompt is fixed to a quick spike (`open --run ...
--step`, `record --id`), with no `--name`, no `--increment` and no `close`. `../SHARED-FILES.md`
gives the hand-written `workflow-lib/` to `prelude` this wave and to nobody after it, and the
`prelude` plan has no helper for a named spike.

**Resolution.** `prelude` adds the named form to the runner wrapper. For example,
`runSpike(req, stepKey, phaseTitle, o = {})`, where `o.named = {name, mode: 'open' | 'close',
mission}` builds the prompt lines 1 to 6 of `wf-spike-discover` 3.1, the two schemas (D4) and the
label. Add a `PT` test for it. `spike.js` calls it, and `wf-spike-discover` names the call under
needs. The 400-line cap on the prelude's hand-written lines must be budgeted (WG3-workflows-19).

## Major

### WG3-workflows-3. `direct` after a cap: `prelude` builds it, and no unit writes the one call in `story.js`

`prelude` 1.3 and section 4 say that `story-rest` passes `direct: Boolean(u.guidance) &&
u.blocked.kind === 'finding'` in loop 1. `story-rest` 1.3 lists "`direct` after a cap" as
`prelude`'s, and its D8 says: "No statement is written for `direct` ... on a guess".

Neither unit writes the statement. A person's `direct` (`decision-kinds.toml`: "exactly one more
round") therefore still reaches the arbiter at the cap, as at the base, and the arbiter may dismiss
the finding the person directed. `prelude`'s p5 tests `converge()` alone, so nothing shows the gap.

**Resolution.** `story-rest`, cut After `prelude`, adds `direct: loop === 1 &&
Boolean(u.guidance) && u.blocked.kind === 'finding'` to the `converge({...})` call of `review()`.
The fields hold at the base: `story_unit.build` sets `guidance` only while a `revise` stands, and
sets `blocked.kind` from the deciding record. `story-rest` lists this statement in its story-path
table, with `st::a disputed finding is arbitrated and dismissed` holding it, and adds an `sr` test
(a directed unit at `used = cap - 1`: no arbiter call, one more fix and pass). `prelude`'s F4 then
names this statement.

### WG3-workflows-4. One statement of `TW/story_scenario.mjs` is changed by two units

Base line 199, `config: config || { tier_override: null }` in `surveyResult`, is rewritten by
`prelude` H1 ("the default `config` of `surveyResult` ... carry the three members") and by
`story-rest` D10 (`{...minimal(<the shipped config>), tier_override: null}`). This breaks rule 2
of `wave-3/ORDER.md` section 1: "Two units of the wave never change the same statement".

**Resolution.** `story-rest` is cut After `prelude`, so its D10 has nothing left to do: drop it,
and leave line 199 as H1 makes it. If the close wants the schema-driven form instead, `prelude`
writes H1 in D10's form and `story-rest` does not touch the statement.

### WG3-workflows-5. The survey side of every new script is asked of `survey-build`, which plans none of it

`survey-plan` D1 (a stage is done when a final done step record carries its name) and D8 (close
rules that name `review`, `schedule`, `register` and a spike's done record) cannot be met by these
scripts. In each, the last step of a stage is a clerk's relay or a review loop, and neither leaves
a record of that name. Every planner saw this and returned needs. `survey-build` (State group)
plans five frames (`story`, `wave`, `verify`, `release`, `maintain`) and "no schema edit". Of what
this group asked, it provides only `unit_tree` for the other frames (its 3.5).

| Asked by | Need | Taken |
|---|---|---|
| `story-rest` N1 | `spike_findings` in the story unit, with an editor for the `story-unit` schema | no |
| `wf-spec` N2, N3, N4, N5 | `config.frame.ui`; `review` counted from `verdicts.verdict(..., workflow="spec")` for both subjects, and `checks` from the gate; `scenario_rounds_used`; `covers` | no |
| `wf-plan` N1, N2, N4 | `schedule` done from the `plan` gate; `review` done from the verdict, with a cap opening `finding.plan`; `rounds_used` and `waived` from the verdict | no |
| `wf-ingest` N2, N4 | `review` done from `rebuild` at perimeter `spec`, cap 2; `config.frame.items`; the ingest packet's rows | no |
| `wf-spike-discover` WSD-4 | a scan closed by the register on disk, not by a `register` record; a spike closed with no step record | no |
| `wf-plan`, `wf-ingest` N3 | `worktrees.unit_tree` returns the root for `plan` and `ingest` | yes (3.5) |

The effects:
- Every `spec`, `plan` and `ingest` run, and every discover scan, ends with the checkpoint
  answering `partial` (`wf-plan` M2; `wf-spec` M4; `wf-ingest`'s open question 3).
- Every fresh `spec` run stops `blocked` at its ux stage (`wf-spec` R7, M3).
- `P3OPS-14`'s remainder has no taker.
- The cross tests `X/test_survey_build__{story_rest,wf_spec,wf_plan,wf_ingest}.py` fail as soon as
  both sides are on the trunk. `unit.sh check full` then refuses whichever unit of the pair lands
  second.

**Resolution.** At the close, either:
- (a) give these rows to `survey-build`, written as promises in its plan: one "stage done"
  predicate a frame (a gated stage from its gate, `review` from `verdicts.verdict(...,
  workflow=)`, `register` from the ideas register, a spike from any recorded finding); the frame
  keys `ui`, `items` and `scenario_rounds_used`; and one editor of `story-unit` for both
  `spike_findings` and `review_items` (WG3-workflows-11), both optional so that `UT`'s
  `storyUnit()` builder, which is `prelude`'s, does not change; or
- (b) strike the four cross tests and the N rows, hand them to a wave-4 unit by name, and write
  each script's `partial` path and its spec sentence as the limit of wave 3.

### WG3-workflows-6. `wf-spec` N1: `vsdd gate spec` prints no `metrics.items`, and nobody in wave 3 adds it

`W2/gate-plan.md` 3.2 gives `gate spec` the metrics `scope`, `part`, `files`, `warnings` and
`walled`. `items` is not among them, though `gate_spec.items(project, workflow, subject)` exists
(P8).

`wf-spec` reads the review items and the commit from a passing check. Without `metrics.items`,
every real run ends at R8 with M1 "vsdd gate spec printed no review items". No unit of the Gates
group takes N1, and `wf-spec` may not edit `G/`.

**Resolution.** Either sanction a hunk in `G/gate_spec.py` for `wf-spec` in `paths.txt` ("metrics
gains `items`: for each key of `PARTS` the caller may read, `items(project, "spec", key)`; with
`--only`, that key alone"), with `wf-spec`'s `seam::commands` test as its test; or give the hunk to
`gate-sweep` with a promise and a cross test.

### WG3-workflows-7. Universal test 10 on the shipped scripts: three scripts pass a finding located under `.factory/holdout/` to agents denied `holdout`

`prelude` extends test 10 to every shipped script. The test plants the marker in a reviewer's
finding and "in one under `.factory/holdout/`", as `SP/packaging/tests-workflows.md` item 10
requires, plus a third plant in a holder's spike question. Only `spec.js` holds such a finding back
(`place()` and `shown()`). The other three pass it whole to agents denied `holdout`:

| Script | Where the finding goes |
|---|---|
| `story.js` (base) | `fix()` puts `JSON.stringify(mine)` in the implementer's and test-writer's prompts |
| `plan.js` | D8: every open finding goes to the story-writer |
| `ingest.js` | D8 `FIXERS`, and D5's `correct-<id>` steps |

Every one of those receivers is denied `holdout` in `walls.toml`. So either `prelude`'s u10 fails
on `story.js` when it lands (`story.js` is in its base), or the builder narrows the plant without
saying so, and the spec's second plant goes untested.

**Resolution.** One rule, built once. `prelude` adds `walled(f)`: true for category `holdout`, a
`scenario-reviewer` finding, or a place under `.factory/holdout/`, with the path normalised as
`wf-spec`'s `place()` does it. `story-rest`, `wf-plan` and `wf-ingest` each hold such findings
back from their fixers (sent to the product-owner, or left for the packet, as the spec decides).
`wf-spec` uses the same helper. u10 plants the finding in every review-data stub of every shipped
script. If the close narrows u10 instead, it writes that as a finding against `tests-workflows.md`
item 10.

### WG3-workflows-8. `wf-ingest`'s review routes `converge()`'s coverage findings to no one

`converge()`'s `uncovered()` (base `PR` 3622) gives every coverage finding `owner: 'test-writer'`.
`wf-ingest` D8 routes findings by `FIXERS`, which has no `test-writer`: such a finding "gets the
resolution `disputed` ... and no step". So every review item that no reviewer checks is disputed in
the script's own name and never fixed, and the review spends its cap. With `wf-ingest`'s N2 ("done
on `converged` and on `cap`"), the review then counts as done although an item was never checked.
That is a pass on something that could not be measured.

`wf-spec` (its `row()` routes by `spec_ref`) and `wf-plan` (every finding goes to the story-writer)
do not have this problem.

**Resolution.** `wf-ingest` routes `category === 'coverage'` by its item (`spec_ref`) to the fixer
whose directory holds it: the analysis directory to the codebase-analyzer, the architecture
directory to the architect, anything else to the product-owner. Test it in `rev::routing`.
Alternatively, `prelude` gives `converge()` a `c.coverageOwner` (default `'test-writer'`).

### WG3-workflows-9. WSD-1 (an attached runner of a named spike has no entry) has no taker, and `wf-spike-discover`'s own test fails on it

`wf-spike-discover` asks for WSD-1 to be "fixed in the base, by the unit the close names". It
proposes `spike-walled`, which edits `S/spikes.py`. `spike-walled` writes the same defect as SW-4,
a finding handed to H1 and H8, and builds nothing for it. The hook core has no owner in wave 3.
Meanwhile `rp::second_session` fails, and a failing test blocks the unit's landing.

**Resolution.**
- Give the fix to `spike-walled`, whose O6 ("the walled spike's runner, creating or attached,
  works in its worktree") needs it too: `_attach` writes the attached agent into the entry, or
  `spike_entry` matches an open named entry's `sessions`.
- Cut `wf-spike-discover` After `spike-walled`.
- Or strike "again in a later session" (row 2) and `rp::second_session` for wave 3, and record the
  limit.

### WG3-workflows-10. SW-1 (a holder's question appears in the spike label) is asked of `prelude`, which does not plan it

`spike-walled` 1.3 and SW-1 leave to `prelude` the label `spike <n>: <48 characters of the
question>` (base `PR` 3461). When a holder asks, the label shows walled text wherever the platform
shows step labels. `prelude` does not plan the change, and nobody may edit the prelude after it.

**Resolution.** `prelude` builds the label from the step key when there is one: `spike <n>:
<stepKey>`. For the person's own spike (empty key) it keeps the question. Its u10 then checks
labels as well as prompts.

### WG3-workflows-11. `flags-story` asks `story-rest` for statements in `story.js`, which `story-rest` declines

`flags-story` N1 asks for `flagItems`, taken from `u.review_items` and from the green entries'
`metrics.flags.review_items`, with items named in each pass, and a cross test
`X/test_flags_story__story_rest.py`. `story-rest` says "flags-story: nothing needed of them; the
script adds no ... prompt for a flag". `flags-story` says that meanwhile, with flags on, delivery
refuses with "no converged review verdict".

Both units also need a field added to the `story-unit` schema: `review_items` and `spike_findings`.
`flags-story` names `survey-build` as "the editor of `story-unit` this wave". `survey-build` plans
no schema edit. `../SHARED-FILES.md` allows one editor of a shipped schema per wave.

**Resolution.** The close assigns the statements:
- either to `story-rest`, added to its section 2 table with tests, and written as a promise to
  `flags-story`;
- or to `flags-story`, as a hunk cut After `story-rest`, with its statements listed under the
  story-path rule.

It also names one editor of `story-unit` for both fields, with both fields optional
(WG3-workflows-5).

## Minor

### WG3-workflows-12. Shared-file rules that `prelude` crosses without an exception being written

- H5 edits `C/dispatch.py`. `../SHARED-FILES.md` says "`catalogue` (1), `config-set` (2), then
  nobody". The close must write the exception into that row as well as add the `paths.txt` hunk.
- `S/survey.py` is edited by three units of the wave: `prelude` H6 (`_empty`), `survey-build`
  (`run_survey`, and it drops `_success`, which `prelude` 3.3 cites) and `team-sync`. No plan says
  which of them is second.

**Resolution.** Name the order in `wave-3/ORDER.md`: `prelude`'s H6 before `survey-build`, whose
frame builder must keep printing `_empty_config()` on refusals. Also check that the tests of
`survey-plan` and `survey-build` that pin `config == {}` follow stage 2.

### WG3-workflows-13. `SP/tables/step-methods.toml` belongs to `prelude` (B5), and three units ask it for rows it does not plan

- `wf-plan` WP-1: the `plan` `review` row gains the adversary and the arbiter.
- `wf-ingest` WI-3: `synthesize` gains `codebase-analyzer` with `ingest-synthesis`.
- `story-rest` SR-2: the repair row's agent, and a row for `test-defects-r<n>`.

`prelude` says the table is "unchanged". L-METHOD (`lint-close`) will read it.

**Resolution.** `prelude` takes the three rows as part of its spec edits.

### WG3-workflows-14. The missing-tool frame is copied into four scripts under two sets of names

`notOnPath` and `NOT_ON_PATH_SUMMARY` live in `story.js`. They are copied under the same names in
`plan.js`, under `lostTool` and `LOST_TOOL` in `ingest.js`, and as a copied head in `spec.js`,
`spike.js` and `discover.js`. Four plans ask `prelude` to give them one home (WP-4 / N6, WS-1, WI-5,
WSD-5), and `prelude` does not.

If a later prelude declares `notOnPath`, universal test 1 fails both `story.js` and `plan.js`.

**Resolution.** Either `prelude` homes the predicate and the two sentences now, and each script,
`story.js` included (a `story-rest` statement), drops its copy; or the close records that the
copies stand for wave 3, each tied to `story.js` by a test, as every plan already plans.

### WG3-workflows-15. Universal test 1's pattern is a trap that `wf-ingest` and `wf-plan` do not name

Universal test 1 refuses `/(^|\W)(require|process|fetch|module)\s*(\.|\()/` anywhere outside the
stamped region, strings and comments included. `wf-ingest`'s prompts and summaries are about
modules: any `module.` or `module(s)` fails test 1. `wf-spec`, `wf-spike-discover` and
`story-rest` warn their builders; `wf-ingest` and `wf-plan` do not.

**Resolution.** Add the trap to their section 8.

### WG3-workflows-16. `wf-spec` does not list `unit_tree` among its needs

At the base, `worktrees.unit_tree` raises for every workflow but `story`. So `step-results`
blocks every located `review-specs` finding of a spec run with `tree_unknown`. `survey-build` 3.5
provides `unit_tree` for the other frames, and `wf-plan` and `wf-ingest` list it as their N3.
`wf-spec` does not, and its cross test stores records with `store_step`, past the rule.

**Resolution.** Add the need, and one located finding sent through `run_hook` in
`X/test_survey_build__wf_spec.py`.

### WG3-workflows-17. `wf-spike-discover`'s hunk in `P/methods/discovery.md` is both "asked for, not taken" and taken

Section 2 says "Asked for, not taken". "Not touched" says "`P/methods/` but that hunk". Universal
test 6 needs `candidates` named in the method's Result, or it fails `discover.js`.

**Resolution.** The close either sanctions the hunk in `paths.txt` (the file belongs to
`agents-analysis`, wave 2), and the plan says the unit makes it; or it gives the sentence to
another unit before this one is cut.

### WG3-workflows-18. `AU-S2-01` part 5 is handed to units that edit the files and do not take it

`story-rest` hands part 5 to W4 and W5, among others: `spec.md` and `plan.md` still restate the
gates' pass conditions. `wf-spec` and `wf-plan` edit exactly those files this wave and do not
mention `AU-S2-01`.

**Resolution.** Give the two files' part of `AU-S2-01` to `wf-spec` and `wf-plan` (link
`[[command:gate-spec]]`, `[[command:gate-plan]]` and `[[command:plan-schedule]]` in place of the
copies).

### WG3-workflows-19. The 400-line cap on the prelude's hand-written lines

`prelude` plans at most 392 of the 400 hand-written lines `tools/check.py` allows. Its prototype
measured 375. The additions this review asks of it total roughly 25 to 40 lines: the named spike
(WG3-workflows-2), the label (WG3-workflows-10), `walled()` (WG3-workflows-7), possibly a coverage
owner and the missing-tool frame. They do not fit, and `tools/check.py` is `lint`'s file.

**Resolution.** The close chooses what goes into the prelude and what stays in the scripts, or
asks `lint-close` for the cap. It does not leave the choice to a builder who meets the check.

### WG3-workflows-20. Two ledger outcomes claimed early

- `prelude` marks `SL1-22` `fixed` while its own probe (does a script see `budget`?) is open. If
  the answer is no, the guard makes the token floor inert, and only a sentence changes. Make the
  outcome `left-for-builder` until the probe answers.
- `P3REQ-09` part 5: u10 exempts the spike runner's prompt, the very path the ledger names ("the
  question also goes into the prompt of a runner denied holdout"). The exemption stands only on
  `spike-walled`'s walled worktree and sealed entry. The outcome should say so, and cite
  `spike-walled` D2 and D3.

### WG3-workflows-21. A branch in `story.js` that nothing will reach

`delivery-governed` 3.7 removes `refused` with `needs_person`. The `!d.ok` branch of `story.js`
still words a refusal from `d.needs_person`, and nothing will reach that branch. `story-rest` may
drop it, or leave it with a comment. Either way, its plan should say which.

## Build order

- **`prelude` first**, after `origin-manifest` (wave 2). It changes what the other five are tested
  by: the harness, universal tests 1 to 13 on every shipped script, the typed survey schema checked
  against every stub's answer, the relay text and `runSpike()`. It also owns H1 and H2, in
  `story-rest`'s files.
- **Then, at the same time,** `story-rest`, `wf-spike-discover`, `wf-spec`, `wf-plan` and
  `wf-ingest`, each After `prelude`.
  - Their own files do not overlap: `WF/<name>.js`, `TW/<name>*`, `T/lint/test_<name>_workflow.py`,
    their `U/test_<unit>_*.py` and their `X/` files.
  - They share only `TH/cases/ordinary-commands.toml`, which is on the additive list, with distinct
    entry names, plus the generated stamped regions and `H/workflow-scripts.toml`, which every sync
    rebuilds.
- **`wf-spike-discover` may also have to wait for `spike-walled`,** if WSD-1 goes there
  (WG3-workflows-9).
- **Across groups:** if `flags-story` takes the F-ITEMS statements of `story.js`, it is cut After
  `story-rest` (WG3-workflows-11).
