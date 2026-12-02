# Unit plan: `wf-release` (wave 5; package W7, the `release` half)

Brief `SP/packages/W7.md`; spec `SP/workflows/release.md` (edited here) and what it links to.
Base: `df1669a3`, the stack's top. Paths as `../ORDER.md`; `SP` =
`rewrite/spec`; `RJ` = `WF/release.js`; `SC`, `RT` = `TW/release{_scenario,.test}.mjs`; `FR` =
`S/surveys`; `RR` = `FR/row_release.py`; `PJ` = `WF/plan.js`; `UT` = `TW/universal.test.mjs`; `O4`
= `../wave-4/ORDER.md`; `REL` = `../wave-4/release.md`; `SB` = `../wave-3/survey-build.md`; `SPP` =
`U/survey_plan_project.py`; `RH` = `RESOLUTIONS-hub.md` here: its P and W texts are normative.

**Planned against** the code at the base and, for `release`, `survey-build`, `hub-state`,
`hub-deliver` and the two `origin` units, their promises: section 4.

## 1. Scope

**1.1 Built.** `RJ` whole: the survey; `vsdd release` relayed once; the retrospective, with the
cycle's facts inline in its task; the close. `RR`, two rows: a survey row, which tells a `release`
run whether the release is published and gives it those facts, and a checkpoint row, by which a
published release closes its cycle whatever the retrospective returned (WREL-1). Their tests,
five corpus entries, `release.md`, one bullet of `SP/records/closure.md`.

**1.2 Already there.** Nothing of the script. The base holds `S_RELEASE`, the job name `release`,
the clerk's wall entry, the roster's row and the method `retrospective`.

**1.3 Left out, and to whom.** The command itself is `release`'s (4): `RJ` relays its answer. The
claim, hand commits and the packet's sections are the tool's rows (`team-delivery`, `hand-commits`,
`flags-lifecycle`): nothing in the script.

| Item | Taker | Meanwhile (test) |
|---|---|---|
| A release at a hub | `hub-deliver`, keeping row 11's answer (`RH` P4) | the command's refusal is the run's (r5, on stub text); `repo=` relays the survey's (r3); the cross test skips until it lands |
| A survey after the target moved (`release@C` reads stale); an open `merge.back` in route and checkpoint | S3: REL-1, REL-7 (`REL` 6) | `blocked`, the survey's line (r3); the status is the checkpoint's, the summary names the decision (r5). A kill between `published` and the close costs a new verify until REL-1: a limit, in `release.md` |

**1.4 Ordinary use.** Rows 1 to 6 and 8 through the harness on the shipped `RJ`; row 7 through
the real hook runner. The unit reads no shell text.

| # | Row | Must | Test |
|---|---|---|---|
| 1 | `/vsdd-factory:release` after `decide release approve` (route row 18) | survey, one `vsdd release`, the retrospective, close: `done` | r1; s1 |
| 2 | `/vsdd-factory:release cycle=hotfix-1.2.1 retro=false`, typed or an object | one survey command with `--cycle`; no researcher step | r2 |
| 3 | The command again after a kill, or once `merge.back` is settled | what the survey says is done is skipped | r4 |
| 4 | A hotfix whose merge back conflicts | the run ends for the person, no retrospective | r5 |
| 5 | The retrospective cannot be written, or the run is counted stuck | the cycle still closes, in the real tool too; the summary says so | r7; s2 |
| 6 | Refused: an unread word, `retro=maybe`; a refused survey (`repo=`, not approved); `vsdd release` with `ok` false (M-HOST, a hub member's line) | `failed`, M1, no step; `blocked`, the tool's line | r2, r3, r5 |
| 7 | The clerk's five commands | pass | `wf-release-1` to `-5` |
| 8 | At a hub (`RH` P3, P4): two members published; member 2 fails | `done`, M5 with the members' words; `blocked`, nothing read as published | r11; the cross test |

## 2. Files

**New.** `RJ`; `SC` (3.6); `RT` (r1 to r11); `T/lint/test_release_workflow.py` (p1 to p3); `RR`;
`U/test_wf_release_rows.py` (rw); `U/test_wf_release_seam.py` (s1, s2);
`X/test_hub_state__wf_release.py`, `X/test_hub_deliver__wf_release.py`; `U/wf_release_breaks.json`.
`RR` and its tests are `S/` code outside "workflow files", as `wf-maintain`'s row module was:
their lines of `paths.txt` (`RH` section 3) are asked for in the return.

**Extended.** `TH/cases/ordinary-commands.toml`, appended: `wf-release-1` to `-5`, 3.3's five
clerk commands, as `RH` W3 lists them. **Story-path statements changed.** None. `RR` is a new module
of the survey package, which every survey imports: it imports nothing at module level but `from
. import Row`, and its rows return at once in any frame but `release` (`rw::other_frames`;
`U/test_story_ready.py` unchanged).

**Generated** (`tools/build.py`): the stamped region of `RJ`; its row of `H/workflow-scripts.toml`.
**Bytes shipped** (D42): about 142,000: 124,798 of stamped prelude, about 10,000 of `RJ`'s own,
7,000 of `RR`, 115 in the manifest.

**Spec files,** the sentences in `RH` W1. `SP/workflows/release.md`: (a) Arguments; (b) the
survey's `released` and `retro`; (c) the `release` step, `awaiting_merge`, `ok` false; (d) who
gathers the facts, and that the retrospective never holds the close; (e) where it stops.
`SP/records/closure.md` (S2a's; REL-6): one bullet, the keys of
`release.json`, with a link to [[command:release]] "At a hub", which `hub-deliver` writes;
`team-handoff`'s hunk in that file comes after this one.

**Not touched.** `workflow-lib/*`, the harness, `UT`, every other script, `tools/*`; every other
module of `S/`; agent and method files; every other spec file. **Test support.** The harness;
`SPP` (`make`, `caller_key`, `vsdd`, `step_record`); `REL`'s `U/release_cmd_project.py::make` for
s1, s2; `needs_spike_step` and `spike` of `U/test_registers_spikes_support.py` for one real
ledger entry; one project path holds a space and `é`. No fixture file.

## 3. Interfaces this unit provides

**3.1 Starting a run.** `/vsdd-factory:release [retro=false] [cycle=<id>] [repo=<name>]`, or
`Workflow` with `name: "vsdd-factory:release"` and that text or an object. `parseArgs(args, 'rest',
['retro', 'cycle', 'repo'])`. `retro`: absent, `true`, `'true'` run it; `false`, `'false'` skip it;
anything else is refused. `cycle`, `repo`: `safe()`. A `rest` is refused.

**3.2 Result.** One object, built by `out` and `end()` as in `PJ`. On every path: `workflow:
"release"`, `subject: ""`, `status`, `summary` (600 characters at most), `progress`, `decisions`,
`next`, `counts: {agents, spikes}`, `version`, `tag` (each `""` until known, and when not
words: 5.4). Valid against `workflow-result`. Once a run is open the status is the checkpoint's.

| Path | Word given to the close | `summary` |
|---|---|---|
| Bad arguments (no step, no close) | status `failed` | M1 |
| The survey refuses, names no `workflow` or lacks the tool; a run id with `ok` false; a limit key, a tier or a `done` that is unusable | as `PJ` answers each | as `PJ` |
| `config.frame` no object; its `released` no object, or `version` or `tag` no string | `failed` | M2 |
| `vsdd release`: the tool missing; `ok` false | `blocked` | `NOT_ON_PATH_SUMMARY`; its `error`, whole (M3 when empty) |
| `awaiting_merge` | `needs_human` | M4 |
| `ok` true, a state that is neither word | `failed` | M3 |
| Published; the retrospective written, skipped, an earlier run's, or not written | `done` | M5; M6 when the checkpoint answers neither `done` nor `needs_human` |
| A throw; the close silent twice | `failed` (`--outcome failed`); status `failed` | M7; as `PJ` |

**3.3 The steps.** Every subject is `""`, the run's (`SB` 3.1).

| Step: agent, method | Task | Schema | Read |
|---|---|---|---|
| `survey`: clerk | `vsdd survey release[ --cycle <c>][ --repo <r>] --wait 540 --json` | `S_SURVEY` | as `PJ`, and `cycle`, `done`, `config.frame.{released, retro}` |
| `release`: clerk | `vsdd release --run <id> --wait 540 --json` | `S_RELEASE` | all five keys |
| `retro`: researcher, `retrospective` | `T` | none (D6) | `status`, `summary` |
| `close`, `close-2`: clerk | `vsdd checkpoint release --run <id>[ --outcome failed] --json` | `S_CLOSE` | every field |

`T` = "Retrospective of cycle `<cycle>`, released as `<version>` (tag `<tag>`). `<F>` Earlier
retrospectives: none are named. Research directory: `<dir>/.factory/research`." A cycle that is
not `safe()`, and a version or tag that is not words (5.4), prints `not shown`. `F`, from
`config.frame.retro` by 5.4, is `RH` W2's sentence, a clause a fact: the reviews by perimeter,
the spikes, the decisions, the runs, the steps that did not end done, what was not measured. An
empty list prints `none`, an empty verdict `open`; entries left out are counted in a last
sentence; no usable object gives "Facts: none were measured."

**3.4 The flow.** The meta object: `name: 'release'`, the phases Survey, Release, Retro, Close.
The arguments first (3.1): a refusal returns `out` and starts nothing. Then the opening is `PJ`'s,
statement for statement, with `release` for `plan` and no guidance: from the survey asked twice
to the `done` check, the body in `try`, and `end()`, which asks the close twice and takes the
checkpoint's `status`, `progress`, `decisions` and `next`. Then, each stop an `end(word,
message)` of 3.2's table:

- **Frame.** `s.config.frame`, checked. Published: `released.version` and `.tag` both non-empty.
- **Release.** Skipped when published (D2). Else one `release` relay, read in the table's order:
  `notOnPath`, `ok`, `state`. On `published` the version and tag are the answer's.
- **Retro.** `retro` false: "skipped". `done` holds `retro`: "written by an earlier run". Else
  `step('researcher', 'retro', '', T, {phase: 'Retro', method: 'retrospective'})`: `done`,
  "written"; any other status, "not written: `<its summary, 200 characters>`".
- **Close.** `end('done', M5)`. The `catch`: `end('failed', M7)`.

**3.5 `RR`.** `ROWS = (Row("survey", "answer", "release_facts", facts_row), Row("checkpoint",
"assess", "release_published", published_row))`; `__all__ = ["ROWS"]`. Each returns at once
unless `ctx.frame.workflow == "release"`, and never raises (5.1). `facts_row(ctx)` sets
`ctx.output["config"]["frame"]["released"]` to `{version, tag}` and `["retro"]` to the facts.
`published_row(ctx)` (WREL-1) runs between the checkpoint's `assess` and `decide`: when
`published(ctx.root, ctx.cycle)` is not empty and `ctx.assessed` is a dict, it sets
`ctx.assessed["decision"] = None`, so `decide` asks the close rule; else it changes nothing.

- `published(root, cycle) -> tuple[str, str]`: the top-level `version` and `tag` of
  `cycles.closure_read(root, cycle, "release")` when both are non-empty strings, else `("", "")`
  (at a hub: `RH` P3).
- `facts(root, cycle) -> dict`, six keys on every path, each list sorted by its name.
  `perimeters`: over the records of `cycles.closures_list(root, cycle)` whose `verdict` is a dict,
  by `verdict["perimeter"]`: `units` (records), `passes`, `rounds` (the sum of `rounds_used`),
  `converged` (outcome `converged`), `open` (any other), `advisory`, `dismissed`, `waived` (sums).
  `runs`: `[{workflow, count}]` over `runs.runs_list(root)` whose `cycle` is the cycle. `spikes`:
  `[{verdict, count}]` over `spikes.spikes_list(root)` whose `run` is one of those runs.
  `decisions`: `[{kind, count}]` over `decisions.decisions_list(root, cycle=cycle)`. `failures`:
  `[{workflow, count}]` over `steps.steps_list(root, <run>)` of those runs, the records whose
  `status` is not `done`. `not_measured`: of those five names, each source that did not read.

**3.6 For later units.** `SC` exports `UNIVERSAL`, `SCENARIOS`, `runRelease`, `contract(run)`,
`survey()`, `facts()`, and the form `node SC dump <name> [<file>]`, guarded by the `isMain` test:
the file is a JSON object with any of `survey`, `release`, `close`, each laid over the scenario's
answer; it prints `{result, error, calls, prompts}`. `UNIVERSAL` = `{args: {cycle: 'c-1'}, text:
'cycle=c-1', survey}`; `survey` sets `config` to `surveyConfig({frame: {released: {version:
'1.0.0', tag: 'v1.0.0'}, retro: facts()}})`: the universal run is survey, `retro`, close.

**Messages.** M1 to M7, exact, in `RH` W2. None names a command; a remedy is the tool's text,
relayed whole. **Changed promises.** A `release` survey's `config.frame` gains two keys beside
`SB`'s; a `release` checkpoint whose release is published opens no decision for the run's records.

## 4. Interfaces this unit needs

**At the base** (each opened). The prelude, the harness, `UT`, `PJ`: the names 3.4 calls; `relay`
tells the clerk `release` is a job; `step` gives a step with no data schema an open `data`. `FR`:
`Row`, `Ctx`, and `steps.survey_answer`, which writes `config.frame` as a dict before the rows
after `answer` run; a row that raises ends the survey on path H, the lock released.
`steps.checkpoint_assess` sets `ctx.assessed` (`{decision, stuck}`: a blocked record of the run,
or the stuck count); the rows after `assess` run next; then `checkpoint_decide`, its only
reader, opens that decision and returns, asking the frame's `close_rule` only with none (WREL-1).
`cycles.{closure_read, closures_list}`, `runs.runs_list`, `spikes.spikes_list`,
`decisions.decisions_list`, `steps.steps_list(project, run_id)`; a closure's `verdict` has the
keys of `verdicts._closure_form`.

**EARLY CUT.** Nothing is needed by name of `wf-verify` (4, building: both units append to the
corpus and add a manifest row) or of this wave's units but `hub-deliver`. Of `origin-report` and
`origin-refusals` (4) only words: u14 and u15 as `O4` 6.1, row 4, has them, which `PJ`'s opening
meets, and caller markers from the builders alone (`O4` 1.2).

| Unit (state) | Needed, by name | Fixed in; at the base | Import, or the name alone | Redone if its review changes it |
|---|---|---|---|---|
| `release` (4; not cut) | `vsdd release --run <id> --wait <n> --json` answers `{ok, error, state: "" \| "awaiting_merge" \| "published", version, tag}`; `closure(C, "release")` with top-level `version`, `tag`; the hub's refusal; `U/release_cmd_project.py::make(tmp_path, *, mode, kind, route, version_files, publish, released=())` | `REL` 3.1, 3.3, 3.4, 1.3, 2; `O4` 6.1, row 11. The base holds `S_RELEASE` and the job name; no command | The name. `RR` reads the closure by key. s1, s2 import the builder inside the test and skip, naming `release` and row 11, until it and `("release",)` of `dispatch.commands()` are there | A state: 3.2, r5. A closure key: `published`, `closure.md`'s bullet. `make`: s1, s2 |
| `survey-build` (3; fourth round) | `survey release [--cycle <c>]`: a locked frame, subject `""`, `config.frame = {ref, commit}`; `checkpoint release --run <id> [--outcome failed]` closes when the closure holds `version` and `tag`, and retires `data.superseded` of a done record; M8, M10 | `SB` 3.1, 3.2, D8. The base holds `FR.{Row, Ctx, Frame}` and `survey_answer`; no `release` frame | The name. rw builds `Frame(workflow="release", ...)` by hand; s1, s2 skip, naming `survey-build` and `SB` 3.1, until `"release" in surveys.FRAMES` | Where the frame sits: `facts_row`, rw. The close rule: s1 |
| `hub-state` (4; not cut) | `survey release --repo <r>`: exit 2, `ok` false, M1 in a single project, M9 at a hub; `U/hub_project.py` | its 3.6; `O4` 9.7 | The name; the cross test skips until `U/hub_project.py` is there | The two M-texts |
| `hub-deliver` | At a hub `vsdd release --run <id>` keeps row 11's five keys, answers `published` only once the closure holds the top level, written after the last member, and names a failing member in `error`; `version` and `tag` are words (5.4); `U/hub_run_project.py::release_hub(tmp_path, *, broken="") -> (root, cycle)` | `RH` P3, P4, P11 | The name; `X/test_hub_deliver__wf_release.py` is this unit's and skips, naming `hub-deliver` and HS-6, until both are there | r5, r11 |

**The earliest cut: now, from `df1669a3`.** `RJ` is coded against row 11 and REL-6 with s1, s2
and the cross tests skipping; no file of this unit imports another unit's name at module level.
Owed when the providers are on one tree: those tests' first run, a light round where a built
name differs, the real `/vsdd-factory:release` run. No round of `survey-build` is waited for.

**A CORRECTION OF hub-gates.md.** None.

**One home.** Read, never retyped: `safe`, the relay text, the tiers, `NOT_ON_PATH_SUMMARY`. Tied
by test: `T`'s directory to the glob of `research-report` in `artifacts.registry()`, the step's
agent and method to their row of `step-methods.toml`, through `design_path` (p2); `F` to `RR`'s
keys (p3); `published` to the checkpoint's close (s1). New shared names: `config.frame.released`
and `config.frame.retro` (home: `RR`); the words of a version (`RH` P3; typed once, in `RJ`).

**Facts about tools.** What `UT` 1, 6, 7 and 10 ask of `RJ`, the open object of platform item
37 and `safe()`'s pattern: `RH` W3.

## 5. Design decisions

- **D1. The command is asked once a run:** one call runs every part to an error, a wait or the end
  (`REL` 3.2). `ok` false is `blocked`, its line whole: each refusal of `REL` 3.7 ends with its
  remedy, and a failure of the job layer cannot be told from one. `repo` is sent only so that the
  survey's refusal is the run's.
- **D2. The survey says the release is published,** under `config.frame.released`, and `RJ` skips
  the relay then, as a script skips a stage named done. A clerk's relay leaves no step record, so
  a row measures it, by the test on which the checkpoint closes the cycle (s1).
- **D3. The facts come through the survey** (`WB-agents-analysis-4`): a script relays only a
  command whose output is a schema literal (`result-schemas.md`) and the prelude is closed, so the
  survey's open `config.frame` carries them. They are counts and names of closed vocabularies: no
  finding's key, title or text, so nothing walled rides them.
- **D4. The retrospective never holds the release.** It starts only after `published`, and
  whatever it returns the close follows with `done`. Only a throw closes with `--outcome failed`
  (`UT` 7); the checkpoint closes a published cycle by its own rule, which `published_row` lets
  it reach: `retro` is the run's only agent step, so the decision dropped is the retrospective's
  or the stuck count's.
- **D5. `awaiting_merge` is the person's stop:** `needs_human`, no retrospective. The command
  opened the decision, so the status is what the checkpoint answers (REL-7).
- **D6. No `data` schema on `retro`:** no literal types it and `RJ` reads none; the checkpoint
  takes `superseded` from the record. With `retro` named done the earlier report stands.

**5.1 When it cannot measure, and input it does not expect.** `RJ`: 3.2's table (r2, r3, r5, r7),
with `cycle=../x`, `repo=-x` and the clerk of `release` dead twice (`blocked`, the relay's line).
Beside it:

| Input | Result | Test |
|---|---|---|
| `frame.retro` absent or no object; an entry outside 5.4; a list over 12 entries | "none were measured"; left out and counted | r8 |
| `RR`: a closure, the ledger, a decision, a run or a step record that does not read; a verdict with no string `perimeter` or a count that is no integer of 0 or more; `ctx.output["config"]` no dict | that source's list `[]`, its name in `not_measured`, a line in `config.notes`; nothing raised | `rw::faults` |
| `RR`: the release closure unreadable | `released` empty: the command is asked, and names the record itself; `published_row` changes nothing: the decision opens, M6, never a close | `rw::published`, `::assess_row` |
| A version or tag that is not words: a double space, 65 words, a word `-x` or `a;b` | `not shown`; `""` in the result | r11 |

Broad `except`: one a source in `RR.facts`, one around each row (the second row: a row that
raises would cost the release its lock). `RJ`: the one `catch`, which calls `end('failed', ...)`.

**5.2 Kill points and shared state.** `RJ` and `RR` write nothing and hold no lock. A kill leaves:
in the survey, a run the next survey takes over; in `release`, its job, re-attached by the next
run's command; after `published`, in `retro` or before the close: the cycle open and
`release@C` stale, so the next survey refuses with M10 (REL-1; r3): 1.3's limit.

**5.3 Destructive actions.** None.

**5.4 Text the unit reads but does not control.** Each an early decision; none grants. Closed: the
person's text (3.1, else refused); the survey's `done` (one name) and `released`; the release
answer (`state` against two words); the facts. **The words** (`RH` P3): a `version` or `tag`, of
`released` and of the answer, is one or more `safe()` words separated by single spaces, 64 at
most (a hub's is a word a member); else it is not shown. **The facts' grammar:** an object;
five arrays, the first 12 entries of each read; a name
is `safe()`, 40 characters at most (a verdict may be empty); a count is an integer from 0 to
1,000,000; `not_measured` holds only the five source names. Anything else is left out and
counted; no string of the answer reaches a prompt but through these grammars (r8, r9, r11).

## 6. Findings

- **`WB-agents-analysis-4`.** Part 1 (the skill's page): built by `skills-tools`. Part 2
  (`release.md` says who gathers the facts): 2 (d). Part 3 (they reach the task, the failures
  the method asks for among them): `RR` (rw), `RJ` (r6, r8), p3. Outcome `fixed`.
- **REL-6** (handed by `ORDER.md` 3; `release` writes the entry). Part 1, `release.md` names
  `awaiting_merge`: 2 (c). Part 2, `records/closure.md`: 2's bullet. Recorded as built in both
  parts. **`CL-R4`** is `wf-verify`'s and `release`'s: 2 (c) adds only a link.
- Written here (`extra-widen-wf-release.json`). **WREL-1** (S3): the frame checkpoint opens a
  `blocked` decision, or counts the unit stuck, before it asks the close rule. Built here:
  `published_row` (`rw::assess_row`, s2); remainder for S3: `SP/commands/checkpoint.md` gains "a
  `release` run whose release is published opens no decision for its records: the cycle
  closes". **WREL-2** (S3; `SP/commands/survey.md`): the `release` frame's line gains
  "`config.frame` also holds `released` and `retro`".

## 7. Tests

r: `RT`, on the shipped `RJ`; each ends with `contract(run)` empty (3.3's rows) and the result
valid; a refusal test first shows the input accepted. The breaks are data:
`U/wf_release_breaks.json`, for `rewrite/tools/run_breaks.py`: its first entries are this table's,
one at least for each bullet of 3.4 and each function of `RR` (`"runner": "node"` for `RT`).

| | Proves | Break |
|---|---|---|
| r1 | Row 1: the four calls in order, each command exact; 3.2's keys and types; M5; a tier override on every later step | ask the release twice |
| r2 | Row 2; 3.1's refusals, each beside its accepted twin | drop `safe()` on `cycle` |
| r3 | 3.2's rows 2 and 3; one clerk step where the refusal names its `workflow`; `--repo` only when given; M10's text as the summary | adopt the run id before classifying |
| r4 | `released` filled: no relay, `retro` runs; with `retro` in `done`: survey and close alone | relay when published |
| r5 | 3.2's rows 4 to 6: `ok` false with M-HOST's text and a hub member's line (`web: ...`), both stub text (whole, a plain close); the tool missing; `awaiting_merge` (the checkpoint's `partial` kept); a state `""` and `weird`; the clerk dead twice | read `awaiting_merge` as published |
| r6 | `T` and `F` by hand: two perimeters, two verdicts, an open spike, no decision, two failed steps of `story`, `not_measured: ['runs']`; the method line first; no closing command | a count under the wrong name |
| r7 | Row 5: `blocked`, dead twice, the agent limit: a plain close, `done`, "not written"; a spike asked for is served | close as `blocked` |
| r8 | 5.4 by hand: no object; a string; a negative, a fractional and a huge count; a name with a space; 13 entries; an unknown source name | `JSON.stringify` the object |
| r9 | Named `walls: ...`. A marker in an extra key of `retro`, a perimeter's name, `not_measured`, `released.version` and the survey's notes: in no prompt, label or summary | inline `f.retro` whole |
| r10 | The close silent twice; M6 on `partial`; `next` from the checkpoint, else the survey's; a researcher that throws: `--outcome failed`, M7 with "is published" | return before the close |
| r11 | Row 8 and 5.4's words by hand. `released` `api-1.3.0 web-2.0.1`, `api-v1.3.0 web-v2.0.1`: no relay, M5 and `T` show both, the result keeps them; the same from the relay's answer; one word; 5.1's row, each beside its accepted twin | `safe()` on the whole string; split on any white space |
| U | `UT` 1 to 13 on `RJ` by its profile (10's wall assertions by r9); u14, u15 once on the tree | a `workflow(` in `RJ` |
| p1 to p3 | `node --test` on `RT` under pytest; 4's ties over the dumped `clean`; `step_name_problems(RJ)` is empty; `RR.facts` of a project built for r6's example, through `node SC dump clean <file>`: the task holds r6's sentence | `.factory/reports`; rename a key in `RR` |
| `rw::examples` | By hand: closures `story.S-1.01` (2 passes, converged, 1 advisory), `story.S-1.02` (3, blocked, 1 dismissed, 1 waived), `verify` (1, converged), `plan` with no verdict: `story` has 2 units, 5 passes, 1 converged, 1 open; step records `done`, `blocked`, `failed` of one `story` run: `failures` counts 2; no closure and no record: empty lists | count a closure with no verdict; count a `done` step |
| `rw::published`, `::faults`, `::spikes_real`, `::other_frames`, `::assess_row` | 3.5: both keys, one, none, a number; 5.1's rows, each source; a real ledger entry counted under its run's cycle, another cycle's not; a `plan` frame's `ctx` untouched, and the real `survey plan` through `bin/vsdd` holds no `retro`. `published_row` by hand, `assessed` naming a `blocked`, then a `stuck` decision: published, dropped; not published, an unreadable closure, a `plan` frame, `assessed` no dict: untouched | publish on `version` alone; let a source raise; drop the frame test; drop the decision unpublished |
| s1 | Real `survey release`: 3.3's keys, typed; `released` empty. After the real `vsdd release`: `published(root, C)` is its `version` and `tag`, and the real checkpoint closes the cycle; not released: neither. The real answers laid over `clean`: `done`, M5 | read `release.version` |
| s2 | A done `retro` record with `data.superseded`, stored by `SPP.step_record`, then the real checkpoint: the report retired, the cycle closed. With a `blocked` record: closed too, `done`; the same record and no published release: `blocked`, a decision (WREL-1) | subject `c-1`; remove the row |
| `X/test_hub_state__wf_release.py` | `O4` 9.7's row for `verify`: real `survey release --repo api`, single (M1) and hub (M9), each answer given to `RJ`: `blocked`, the M-text, one clerk step | never send `--repo` |
| `X/test_hub_deliver__wf_release.py` | `RH` P11, both cases: the real survey and `vsdd release` at a hub of two, laid over `clean` | publish on a member's `done` |

Environment: the template's; `../wave-3/ORDER.md` 6.4 for s1, s2, rw's `bin/vsdd` case and the
cross test, markers from `SPP.caller_key` and the release builder; a job is awaited with `--wait
120`. No test pins a count or a listing. Own runs: `node --test` on `RT` and `UT`; pytest on
section 2's test files, `T/lint/test_{roster_lint,lint_steps,build}.py`,
`TH/test_ordinary_commands.py`, `U/test_story_ready.py`.

## 8. Order of work, and what the builder returns

**Before.** The base alone; name any signature of section 4's first paragraph that differs.

**Steps.** (1) `RR`, rw. (2) `RJ`; `tools/build.py`. (3) `SC`, r1 to r11, `UT`. (4) p1 to p3. (5)
The corpus entries. (6) s1, s2 and the two cross tests, against the promised names, skipping. (7)
The breaks table. (8) The two spec files; `spec_lint.py`; `tools/check.py static`. The real story
run and the real release run are the orchestrating session's.

**Returns:** the template's seven; the bytes shipped and the plugin's size; WREL-1 and WREL-2 as
findings; each test that skipped, with the unit and promise it names; the paths asked for beyond
"workflow files" (`RH` section 3).

**Open questions.** 1 (the orchestrating session). REL-1 has no unit to come: until it, a kill in
`retro` costs a new verify. None for the user; no probe.
