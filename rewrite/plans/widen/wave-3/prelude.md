# Unit plan: `prelude` (wave 3; packages B4a, B5)

Briefs: `rewrite/spec/packages/{B4a,B5}.md`. Spec files (`SP` = `rewrite/spec`):
`SP/packaging/{build-step,tests-workflows}.md`, `SP/topics/prelude{,-steps,-converge,-run-spike,
-run-stories}.md`, `SP/tables/step-methods.toml`. Base: `8e1bbf81`. Planned against **code** on the
trunk for every file of section 2, and against **promises** of wave 2, none on the trunk, for N1
to N6 (section 4). `RW` = `RESOLUTIONS-workflows.md` beside this plan: its P1 to P9 and section 6 are part of it.

Paths as `../ORDER.md`, and `N` = `next`; `PR` = `N/workflow-lib/prelude.js`; `HM` =
`TW/harness.mjs`; `UT` = `TW/universal.test.mjs`; `PT` = `TW/prelude.test.mjs`; `ST` =
`TW/story.test.mjs`; `B` = `N/tools/build.py`; `SC` = `P/schemas`; `FX` = `U/fixtures/schemas`;
`AF` = `T/lint/test_agent_files.py`.

## 1. Scope

**1.1 Built by this unit.** What B4a and B5 still owe: the prelude changes of 3.1; the harness of
3.2, through which the universal tests run every shipped workflow; the build changes of 3.5; stage
2 of `survey.config` (3.3).

**1.2 Already there** (read at the base). `PR` has 366 hand-written lines of the 400
`tools/check.py` allows. `emptyOf` gives `""` for a union; `gated` judges one attempt's entries and
holds each `sha` to `head`; `converge` always asks the arbiter at the cap; `relay` names `story
deliver`; `runSpike` always passes `--step`. `HM` throws on a `oneOf`. `UT` runs tests 7 to 13 on
the toys only. `S/cmd_survey.py::_run` refuses (exit 2) a survey that fails its schema;
`S/survey.py::_empty` prints `config: {}`.

**1.3 Left out, and to whom.**

| What | Who | Meanwhile |
|---|---|---|
| The walled spike (`P3REQ-09` parts 2 to 4) | `spike-walled` | u10 holds the prelude's part |
| `story.js` passing `direct`; `spike.js` calling `runSpike`; `feature.js` passing `each` | `story-rest`; `wf-spike-discover`; `wf-feature` (4) | No `direct` is today's round (p5) |
| `wave.js` passing `s.config.holdout` and `holder`; the survey's batch function | `wf-wave`, `team-claims` (4) | `holdoutFindings()` throws, naming the key (p9); `config.CLOSE_RESERVE` is there (b1) |
| `## Severity` in `technical-writer.md`; the tier clause | `close-out`, `lint-close` (F2, F3) | A file with the heading is stamped (b2) |

**1.4 Ordinary use.** The unit reads no shell text someone else writes: the corpus does not apply.

| # | Row | Test |
|---|---|---|
| | *Must work* | |
| 1 | `tools/build.py`, then `--check` and `tools/check.py static`: clean, 400 lines held | b1; step 8 |
| 2 | Every scenario of `ST` with the typed survey | `ST`, after H1, H2 |
| 3 | `sh P/bin/vsdd survey story --subject <id> --json`: started, `config` has the three members; refused, or `survey nosuch`, it is the empty one | s1 to s3 |
| 4 | The clerk of `story deliver` is told it is a job; the clerk of `survey` is not | p6, p12 |
| 5 | A story-draft step admits two stories with two digests; a person's spike opens with `--run` alone | p2 row 1; p7 |
| 6 | A test author writes a body only; every shipped workflow runs universal tests 1 to 13 | p10; u0 to u13 |
| | *Must be refused* | |
| 7 | `each`: a story dropped on the retry, one failing, a need unanswered, no word on needs | p2, p3 |
| 8 | A survey whose `config` lacks a member or holds `"none"` | p11; `FX/survey/invalid_*` |
| 9 | `holdoutFindings()` without a threshold | p9 |
| 10 | The walled marker in a prompt or label of an agent denied `holdout`; a walled finding to the fixer of a loop without `holder` | u10; p14 |

## 2. Files

**New.** `PT`; `T/lint/test_prelude_build.py`; `U/test_prelude_tool.py`;
`FX/survey/{valid_tier-object,invalid_config-empty,invalid_tier-as-text}.json` and the two
`.expect.txt` (`missing required property`; `oneOf`).

**Extended, the unit's own.** `PR`: the statements below, `JOB_COMMANDS`, the header's name list;
at most 400 lines, by RW P9. `HM`: 3.2. `UT`: every canned `config` is `surveyConfig()`; the hand
stamps use the helper; tests 2 to 7 and 11 to 13 read the profile; test 10 as u10; test names stay.
`TW/toys/toy-build.js`: `holdoutFindings(..., {...survey.config.holdout, scope: 'integration'})`;
its scenario loop passes `holder: true`. `B`: 3.5; nothing of `origin-manifest`'s is moved.

**Extended, another unit's file: hunks of `paths.txt`.**
- H1 `TW/story_scenario.mjs` (`story-rest`): `BACKGROUND_SENTENCES` is 3.1's two sentences; the
  default `config` of `surveyResult`, the refusal scenario's `config: {}` and the override
  scenario's `config` carry the three members.
- H2 `ST`: in `a child runs no survey and no checkpoint`, `prompt.includes('vsdd story deliver')`
  (the old relay text met it by itself) becomes `/\nvsdd -C \S+ story deliver /`; `a survey with no
  usable tier_override ends blocked` keeps its name and asserts that `run.error` names `config`.
- H3 `P/agents/clerk.md`, one Rules bullet; H4 `AF.CLERK_BACKGROUND_SENTENCES`: the two sentences.
- H5 `C/dispatch.py::empty_of`: one `elif` before the last `else` of `fill`. H6 `S/survey.py`:
  `"config": {}` in `_empty` becomes `"config": _empty_config()`, a new function that imports
  `empty_of` inside itself. H7 `V/config.py`: `CLOSE_RESERVE = 30` above `class Config`.
- H8 `SC/survey.schema.json`: the `config` node (3.3); `FX/survey/valid_minimal.json` gains the
  members. H9 `U/test_schemas_widen.py` T9b (N1): `config == {}` becomes the empty config, as
  in any `survey-plan` test that pins it for a refusal (N4).
- H10 `WF/story.js` (`story-rest`): RW P5's removal.

**Story-path statements changed.** Each test passes at the base, and unchanged here but where H1,
H2 or H4 edits it.

| File, statement | Held by |
|---|---|
| `PR` `emptyOf`: `out[key] = ...` | `ST::survey prints nothing` |
| `PR` `relay`: the prompt's last two sentences | `ST::every clerk prompt carries the relay text` |
| `PR` `runSpike`: the `First run:` line, the `label` | `UT::the spike wrapper...` |
| `PR` `gated`: `const gs`, `const ok`, the `return r` test, `why`, `note` | `ST::a failing red gate is retried with its failures`, `two failing red gates end the run` |
| `PR` `converge`: `const a = await c.arbitrate(...)`, `const fx = await c.fix(...)`, the claim's `return`s | `ST::a disputed finding is arbitrated and dismissed`, `a finding is fixed and the next pass converges` |
| `WF/story.js` (H10) | RW P5's three tests of `ST` |
| `PR`: `CLOSE_RESERVE` leaves its declaration; `runStories`: `const share`, the charge; `holdoutFindings`: its first statement (no story run executes these two) | `UT` 1, 13 |
| `S/survey.py::_empty` (H6); `SC/survey.schema.json` (H8) | `U/test_survey.py::test_survey_without_marker_takes_nothing`, `test_survey_story_ready` |
| `P/agents/clerk.md` (H3) | `AF`'s clerk test, with H4 |

**Generated** by `tools/build.py`: the two blocks of `PR`; the stamped region of `WF/*.js` and
`TW/toys/*.js`; `H/workflow-scripts.toml` (every digest moves).

**Spec files.** `build-step.md`: OM-1's three edits (`../wave-2/origin-manifest.md` 6); "`[reveals]`
in `walls.toml` is written by hand and held to `artifacts.toml` by `tools/check.py` and the policy
tests"; `CLOSE_RESERVE` in the tables row; "every agent file with `## Severity`, and every
reviewer". The four `prelude-*` topics: each code block becomes the function as built, copied
last, with RW P2, P3 and P5 in a sentence each; `prelude-steps.md` gains E1 to E4, D2 and "The
token floor reads the platform's `budget` object where a script has one; the survey returns no
token key". `tests-workflows.md`: the `oneOf` row, the helper, the profile, test 10's third plant
and its labels. `step-methods.toml`: RW P8's rows. A finding, not an edit:
`SP/topics/result-schemas.md` (F1).

**Not touched.** `E/`; the rest of `WF/story.js` (`story-rest`'s); `T/lint/{roster.toml,
test_roster_lint.py,test_build.py}`; `tools/check.py`; `U/_repo.py`, `U/story_ready.py`.
**Test support.** `U/story_ready.py` for s1 to s3. Node tests build under `fs.mkdtempSync`.

## 3. Interfaces this unit provides

**3.1 `PR`.** Signatures are the base's.

- `emptyOf(schema)`: a required property whose `oneOf` has a branch `{type: 'null'}` is `null`;
  else as built. Never throws.
- `gated(type, name, subject, task, gate, o = {})`. Paths: the step did not end `done`: its result;
  passed: the step's result; failing after `limits.attempts`: `made(...)`, `blocked`, kind `gate`.
  Without `o.each`: as built. With it: E1 only the last entry of a subject counts; E2 it passed (its
  `sha` is not held to `head`: D2) and a unit whose `id` is the subject is in `data.units`; E3 every
  subject any attempt returned an entry for has one in this attempt; E4 no need is missing: a need
  is missing when every entry of this attempt with an array `metrics.missing` lists it (a string by
  its text, anything else by its JSON); with no such array it cannot measure and does not pass.
  The retry note joins with ` | `: `<subject>: <failures>`; `<subject>: passed, but its unit is not
  in data.units`; `<subject>: no gate result this time`; `the route still needs: <a>, <b>` or `the
  route still needs: unknown (no result listed metrics.missing)`; then the base's sentences.
- `converge(c)`: `c.direct` (boolean; absent is false). True: at the cap the arbiter is not called
  and nothing is dismissed; one more fix and one more pass run. `c.holder` and `walled(f)`: RW P3.
  Verdict keys, outcomes and reasons: the base's.
- `JOB_COMMANDS`: `gate` with `red`, `green`, `wave`, `release`, `ingest`, `contracts`,
  `integration`, `sweep`; `story deliver`; `release`; `plan schedule`; `sync`.
  `relay()`: the base's text, its last two sentences replaced by "If the call is moved to the
  background and your task says the command is a job, run the same command again: it re-attaches.
  Otherwise wait for it, as the notice says." and, when `command` starts with `vsdd <one of them>`
  and a space, " This command is a job."; then the command on its own line.
- `runSpike(req, stepKey, phaseTitle, named)`: an empty `stepKey` leaves `--step` out; with a key
  the label is `spike <n>: <stepKey>` (SW-1; `ORDER.md` 6.1); `named`: RW P2.
- `notOnPath(r)`, `NOT_ON_PATH_SUMMARY`: RW P5.
- `runStories(units, extra)`: a child's `spikes_per_run` is 0 when the run's is 0; a child is
  charged `r.counts.agents`, else `r.agents`, else `story_agents` (spikes likewise, else 0).
- `holdoutFindings(unit, scores, opts)` throws `Error("holdoutFindings() was given no <key>: pass
  the survey's config.holdout.")` for the first of `mean_min`, `stddev_max`, `must_pass_min` that
  is no number. Its one caller at the base is the toy.

**3.2 `HM`.** `validateValue`: a `oneOf` passes when exactly one branch does, else `<where>:
<value> matches <n> of the <m> oneOf branches`; `anyOf` and a list of types still throw. `minimal`
takes the first branch, `alternate` the last. New exports: `stampedTempWorkflow(dir, name, body,
meta = {phases: []}) -> string` (writes `<dir>/<name>.js`: the meta literal, the markers around
`PR`'s text, the body; a `name` outside `[a-z][a-z0-9-]*` throws); `surveyConfig(extra = {})`
(`null`, `''` and the thresholds 0.85, 0.6, 0.15); `HOLDERS` (the agent types whose wall row does
not deny `holdout`); `shippedWorkflows() -> string[]`; `universalProfile(file) -> Promise<object>`.

**The profile** is how a workflow unit steers the universal tests: `TW/<name>_scenario.mjs` exports
`UNIVERSAL = {args, text, free, survey, children}`, each optional: the documented argument object;
the documented argument text, which must give the same survey command; the name of the free-text
argument; `survey(s) -> s`, what its survey adds to the common answer (`ok`, `run_id` `r1`,
`/proj`, `/plugin`, `done: []`, `config: surveyConfig()`); child name to file. Without the export
a shipped workflow gets `story`'s: `{story: 'S-1.01', request: 'r'}`, the text `S-1.01`, one story
unit; a run that stops at its survey fails test 6 with "`<file>`: export UNIVERSAL from
tests/workflows/`<name>`_scenario.mjs". Each script's values: RW P1.

**3.3 `survey.config`,** as `../wave-2/schemas.md` section 6 words it: `tier_override` a `oneOf` of
`{type: null}` and `{model, effort}` (strings, required); `review_rules`; `holdout`; all three
required; the object stays open.

| Path | Exit | `config` |
|---|---|---|
| Started, re-entered; queued (`survey-plan` path C) | 0; 1 | The three members, real; a frame's keys |
| Refused, unmet, lock held, failed; usage error | 1; 2 | `empty_of("survey")["config"]`: `null`, `""`, three zeros |
| Pending | 0 | None: `pending-output` |
| The clerk silent twice | - | `emptyOf(S_SURVEY).config`, the same value |

**3.4 Python.** `dispatch.empty_of(name)`: a required property with such a `oneOf` is `None`.
`vsdd.config.CLOSE_RESERVE: int`.

**3.5 `B`.** `_generate_tables` adds `const CLOSE_RESERVE = <config.CLOSE_RESERVE>;`.
`is_reviewer(name, roster, text="")` is true also when `text` has a line that is exactly
`## Severity`; such a file with no markers gets the two regions under the heading, laid out as
`P/agents/adversary.md` lines 23 to 36; any other file is stamped as today.

**Errors.** `holdoutFindings`', `runSpike`'s (RW P2) and the helper's `Error`. **Messages that say what to do:**
`holdoutFindings`' (p9 runs its remedy) and test 6's (u0). **Changed promises** (`grep` at the
base). `relay`'s text: H1, H3, H4; nothing under `E/` holds it. `survey.config`: `_success` prints
the three already; `_empty` (H6); canned in `UT` (20 places), `TW/story*` (4) and
`FX/survey/valid_minimal.json`; `U/e2e_scripted.py` and `E/probe.py` meet no schema and stay.
`is_reviewer` answers as before for every shipped file.

## 4. Interfaces this unit needs

**In the code at the base:** 1.2; `vsdd.schema.validate`, which reads `oneOf`; `dispatch.commands()`;
`story_unit.build`, which holds `rounds_used` to the cap less one while a `direct` stands and gives
its note as `guidance`.

**Of units not on the trunk,** each read in the code when this unit is cut:
- N1 `schemas` 3.2, 6: stage 1 in `SC/survey.schema.json`; T9b pins `config == {}`.
- N2 `origin-manifest` 2: its statements in `B.build()` follow the stamping; one run rebuilds both.
- N3 `gate-plan` 3.3: a `gate plan --story` result has `metrics.missing`, a list; s6 goes through
  its real code.
- N4 `survey-plan` 3.1: path C prints the three members, and a frame's refusal prints `config` from
  `survey._empty`. A second literal `"config": {}` under `S/` is changed with H6.
- N5 `agents-support` 6: parts 1 to 4 of `probes-4-apply-C2-3` built. N6 `lint` 3.1:
  `tools/check.py` runs `tests/workflows/*.test.mjs`, which finds `PT`.

**Inside the wave.** This unit is first of its group: the other five are cut After it and follow
RW P1 to P5. `spike-walled` D2, D3 carry u10's exemption of the runner's prompt. `survey-build` is second in `S/survey.py` and still prints
`_empty_config()` on a refusal. To other groups: `config.CLOSE_RESERVE` (`team-claims`), the typed
`config`, `JOB_COMMANDS`. No cross test: each unit this one meets is in its base or builds on it.

**One home for each fact.** The empty value of a type: `emptyOf` and `empty_of`, tied by s5. The
holders: `V/policy/walls.toml` (b3). The job commands: `SP/topics/long-commands.md`; `JOB_COMMANDS`
is a view, tied to `AF.JOB_GATE_NAMES` (b4; F5). The clerk's sentences: `clerk.md` (p12). The
thresholds' defaults: `V/config.py`, no longer also `PR`. The holdout wall's path test: the
tool's (s7). **New shared names:** `JOB_COMMANDS`, `walled`, `notOnPath`, `NOT_ON_PATH_SUMMARY`
(`PR`); `config.CLOSE_RESERVE`; `stampedTempWorkflow`, `surveyConfig`, `HOLDERS`,
`shippedWorkflows`, `universalProfile` (`HM`); `UNIVERSAL` (each `TW/<name>_scenario.mjs`).

**Facts about tools,** from a `mktemp -d` copy of the base; Node v24.21.0, Python 3.11.7.
1. `node --test tests/workflows/{universal,story}.test.mjs`: 106 pass. With `config` typed and
   required and nothing else changed, 60 tests of `ST` fail; with H1 and `surveyConfig()` only H2's
   two are left.
2. A prototype of 3.1 without RW P2, P3 and P5 measures 375 hand lines and behaves as p2's and
   p5's examples say.
3. Platform item 96: a nested `oneOf` of null and an object is accepted for both, `"none"` refused;
   another shape is not shown. Item 43: a job survives a moved call.

## 5. Design decisions

- **D1. `direct` skips the arbiter; the order stays review, fix, review.** The survey returns no
  open findings, so the round starts with the pass that raises them; the guidance is in every
  step's `where` already. A new run holds no dispute, so the arbiter could dismiss nothing. F6.
- **D2. With `each`, a `sha` is not held to `head`.** `gate plan` answers a digest of the files it
  read (`gate-plan` 3.1), one a story, and a step has one `head`: two stories could never pass.
  `feature.md` asks for "passed" and the unit; `step-results` holds each entry to its record.
- **D3. A need is missing when every entry lists it:** the list only shrinks as stories are
  admitted, so the intersection is the latest state whatever the entries' order.
- **D4. The relay knows a job by its command,** not by a caller's flag: no script can forget. A job
  the list lacks gets no line; its clerk waits, and the job is detached.
- **D5. The reserve is generated:** one value, no test to pin two.
- **D6. Stamps follow the heading, and the tier still counts** (AS-2). The tier clause can go only
  when one table says which methods return findings: `AF`, after `lint-close`. The heading alone
  would change eight tests of `lint`'s.
- **D7. Universal test 13 loops over the workflows whose roster row calls `story`:** none ships yet.
- **D8. `[reveals]` stays hand-written:** it has rows no kind derives, and units add policy rows by
  hand. **D9. No `tokens_left` key** (`SL1-22`): `step()` reads the platform's `budget`.
- **D10, D11.** Walled findings are withheld in `converge`; the named spike is the wrapper's: RW
  P3, P2.

**5.1 When it cannot measure, and input it does not expect.**

| Case | Result | Test |
|---|---|---|
| `each`: no entry; no array `metrics.missing`; a member that is an object | Not passed, the note says which; an object compares by its JSON | p2 rows 2, 9, 8 |
| `each`: a subject with a space, a non-ASCII letter, `../x` | Compared as text, never a path | p2 row 11 |
| Another union in a literal (`anyOf`, a list of types, no null branch) | The harness throws at its first use; an empty object that fails its schema fails `U/test_dispatch.py::test_shipped_commands_register_cleanly` | p11 |
| `holdoutFindings`: a threshold `"0.6"`, `null`, `NaN` | Throws; 0 and 1 pass | p9 |
| `universalProfile`: no module or no export; a module that throws | The default; the test fails naming the module | u0 |
| `is_reviewer`: `## Severity levels`, an indented heading | Not the heading | b2 |
| `runSpike`, `walled`: the inputs of RW P2, P3 | As listed there | p13, p14 |

One `try` is added, in `validateValue`: a branch that throws is no match.

**5.2 Kill points and shared state.** No write is added; the build's are the base's and
`origin-manifest`'s (its 5.2).
**5.3 Destructive actions.** None: `stampedTempWorkflow` writes one file in the directory it is
given and refuses a name that is no plain segment (p10).
**5.4 Text the unit reads but does not control.** (a) `gated` reads the gate entries an agent
relays: a grant of the step, measured again by the `step-results` rule and by the survey and
checkpoint, which decide from disk. Grammar: E1 to E4 over entries whose `gate` is the step's;
anything else is no entry. A second checker, from `feature.md`'s Gate sentence and `CL-R3`, and
the differential p3. (b) `is_reviewer`: the one line `## Severity` (b2). (c) `relay`: the command
its own script wrote (p6). (d) `walled`: RW P3. Open surfaces: none.

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `SL1-22` | 1 `step()` reads `budget`: built. 2 no key: D9, `prelude-steps.md`. 3 whether a script sees `budget`: question 1 | `left-for-builder`: "Built here: 1, 2; remainder for `e2e-smoke`: question 1's probe" |
| `L2-catchup-fix-2` | The helper, used by all five stamping tests: p10 | `fixed` |
| `L2-catchup-fix-1` | 1, 2: N1. 3, 4 typed, required: 3.3, s1 to s5, H1, H2. 5 no silent default: p9; `wave.js`: W3 | `left-for-builder`: "Built here: 3, 4 and the prelude's half of 5; remainder for W3: `wave.js` passes `s.config.holdout`" |
| `S6B-story-workflow-2` | 1 the `oneOf`, required: 3.3. 2 the scenarios run again: fact 1, H1, H2 | `fixed` |
| `probes-4-apply-C2-3` | 1 to 4: N5. 5 the job line and the clerk's sentences: p6, p12, H3, H4 | `fixed` |
| `CL-R3` | 1, 2: E1 to E3, p2, p3. 3 the route's needs: E4, N3, s6. 4 the wording: `gate-plan` | `fixed` if N3 holds, else "remainder for G5: `metrics.missing`" |
| `P3REQ-09` | 5 the marker in a spike question: u10; the runner's own prompt is exempt, held by `spike-walled` D2, D3. 2 to 4: `spike-walled` | `left-for-builder`: "Built here: 5, the runner's prompt excepted" |
| `P3REQ-11` | 1 no `--step` for an empty key: p7. 2 the workflow's call: W1. 3 the who-asked row: H8 | `left-for-builder`: "Built here: 1" |
| `D33-32` | 1 the reserve readable: b1. 2 the batch function: M2 | `left-for-builder`: "Built here: 1" |
| `D36-5` | 1 to 5: N2. 6 OM-1 in `build-step.md` | `fixed` |

Not in the ledger (`../wave-2/ORDER.md` 9; `step-6/ORDER.md`): AS-2 (D6, b2); GP-5 (E4); the spike
share and the charge (p8); `direct` after a cap (D1, p5). `P3SEAM-18` part 4 is
`wf-spike-discover`'s; p7 builds the prelude's half.

**Findings this unit writes.** F1 (C1): the bullet `schemas` added to `result-schemas.md` ends
"The harness and both empty builders read a `oneOf` of `null` and one other type, whose empty value
is `null`; a literal holds no other union." F2 (A5; `close-out`): `technical-writer.md` gains
`## Severity`. F3 (B6, `lint-close`): the tier clause; `UT` 6b reads `rewrite/spec`. F4 (W2):
`story.js`'s `tier_override` block is unreachable through a typed survey. F5 (G1): one
Python list of job commands, generated into `PR`. F6 (S3, G3): the survey returns a directed
unit's open findings, so the fix can come first.

## 7. Tests

`PT` p1 to p14; `UT` u0 to u13; `T/lint/test_prelude_build.py` b1 to b4; `U/test_prelude_tool.py`
s1 to s7.

| Test | Proves | Break |
|---|---|---|
| p1 `emptyOf` | `emptyOf(S_SURVEY).config` is 3.3's empty value; `emptyOf(undefined)` is `{}` | Drop the null clause |
| p2 `each`, worked | The table of RW section 6 | E1: the first entry; E2: hold `sha`; E3: no set; E4: no needs |
| p3 `each`, differential | Every combination of two subjects (absent, failing, passed with or without its unit) and a need listed or not, over two attempts: `gated` agrees with the second checker | Any of p2's |
| p4 single mode | Only the first entry counts, and its `sha` must equal `head` | E2 in both modes |
| p5 `direct` | From `decision-kinds.toml` ("exactly one more round"), cap 3. `used` 2, `direct`: review, fix, review, then `converged` (`rounds_used` 4) if the findings went and `blocked`, `cap` if they stay. Without `direct`: review, arbitrate, fix, review. `used` 3: no pass, `blocked`, `cap`. `used` 0, `direct`: four reviews, three fixes, no arbiter | Call the arbiter; grant no extra pass |
| p6 the job line | Each of `JOB_COMMANDS` as the relay's command carries " This command is a job."; `survey`, `checkpoint`, `gate demo`, `gate plan`, `releasex` do not | Drop the line; drop the space |
| p7 `runSpike` | `''`: `spike open --run r1 --ref`; a key: `--step <key>`, and the label `spike 1: <key>` holds no word of the question | Always pass `--step`; label by the question |
| p8 `runStories` | Limit 0: share 0. Limit 6, none used, three children: 2. Six used: 1. `counts.agents` 7 charges 7; `agents` 5, 5; neither, or a throw, 40 | `Math.max(1, ...)` alone; ignore `counts` |
| p9 `holdoutFindings` | All three given: returns. One absent, `"0.6"` or `NaN`: throws naming it. A score at its floor: no finding; just under: one | Restore `?? 0.85` |
| p10 the helper | A body alone runs and sees `step`; `../x` throws; `UT` quotes the markers nowhere else | Leave the prelude out |
| p11 `oneOf` | `null`, `{model, effort}` pass; `"none"`, `{model: 7}`, a value two branches take: 3.2's message; `minimal` null, `alternate` the object; `anyOf` throws | Pass on any match |
| p12 the clerk's rule | The relay's prompt holds the two sentences of the bullet read from `clerk.md` | Reword either |
| p13 the named spike | RW P2's worked cases | Pass `--step`; one schema for both |
| p14 `walled`, `holder` | RW P3's worked cases | Test the category alone |
| u0 the profile | 5.1's row; a temporary workflow with an export runs with its `args`; one that stops at its survey gets 3.2's message | Ignore the export |
| u1 to u7, u11 to u13 | The spec's tests over `shippedWorkflows()` by profile, beside their toy cases; u7: the run ends with the checkpoint, also after a throw; u11: every clerk command is one line of `[A-Za-z0-9%._~=:/,@+ -]`; u12: `text` and `args` give one survey command | The base's; u11: pass `request` raw |
| u10 the walls | RW P1's test 10, labels included | In a copy of the toy, hand the spike finding to the build step; drop `converge`'s filter |
| b1 the reserve | The block holds `const CLOSE_RESERVE = 30;`, `PR` declares it nowhere else; 31 in `config` and no build: drift; no `int` of 0 or more there: a build problem, nothing written | Write it by hand |
| b2 the heading | In a copy: a builder's file with the heading gets both regions under it; without, none; a reviewer without it, as today; 5.1's row | Decide by tier alone |
| b3, b4 ties | `HOLDERS` is the rows of `walls.toml` whose `read_deny` lacks `holdout`. `gate <x>` is a job for each `x` of `AF.JOB_GATE_NAMES`, `gate demo` is not | Add `architect`; drop `gate green` |
| s1 to s3 | Row 3 of 1.4 through `sh P/bin/vsdd`: the exit, the object passes, `config` as 3.3 | s1: print `{}` again (exit 2) |
| s4, s5 | A `oneOf` that is no list: `""`, no raise. For every command with an output schema, `empty_of(name)` equals `emptyOf(S_*)` run in Node | The null rule in one builder |
| s6 the seam | A real `gate plan --story` result (N3), given to `gated` with `each` in Node, passes when nothing is missing | Rename `missing` |
| s7 the wall's tie | RW P3's tie to the tool | Drop the `..` rule |

**p2**'s worked rows: RW section 6, moved there unchanged.

**Environment.** The template's. Node children: closed standard input, `cwd` `N`, a bound of 300 s.
A missing `node` fails s5 to s7; it does not skip.

## 8. Order of work, and what the builder returns

**Before,** landed (After): `origin-manifest`, `config-set`, `survey-plan`, `schemas`, `gate-plan`,
`agents-support`, `lint`.

1. Read N1 to N6 in the code; report a departure before coding. 2. H8, the fixtures, H5, H6, H7,
H9; `B`; `tools/build.py`. 3. `PR`, counting its lines (RW P9); H10; the toy; build. 4. `HM`,
`UT`, `PT`, H1, H2. 5. H3, H4; build. 6. The Python tests. 7. The spec files. 8. `node --test
tests/workflows/*.test.mjs`; `uv run --no-sync python -m pytest -q
tests/lint/test_{prelude_build,build,story_workflow,agent_files,roster_lint}.py
tests/unit/test_{prelude_tool,survey,dispatch,schema_fixtures,schemas_widen}.py
--ignore-glob='tests/cross/*'`; `tools/build.py --check`; `tools/check.py static`; the whole suite
once.

The unit changes story-path code, an agent file and, by the stamp, every script: the real story run
is made from its worktree before it lands. **Not to touch:** section 2's list.

**Return** the template's seven, and: the hand line count of `PR` and each comment block cut for
it; each hunk H1 to H10 as made; F1 to F6 as findings; what step 1 found.

**Open questions.**
1. *Probe P10-4.* Does a workflow script see `budget` with `total` and `remaining()`? Yes: the
   token floor works as written. No: it never fires, the agent limit alone bounds a run, and
   `prelude-steps.md` says so; no code changes.
