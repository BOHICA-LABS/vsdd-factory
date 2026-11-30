# Unit plan: `wf-feature` (wave 4; package W6, and S5's fixture)

Briefs `SP/packages/{W6,S5}.md`. Implements `SP/workflows/feature.md`, read with
`SP/commands/{feature-route,gate-plan,gate-spec}.md` and
`SP/topics/{amendments,prelude-steps,importer}.md`. Base: trunk `1793a9c7`, stack top
`bed6f074`. **Planned against code** at the stack top: section 4's list. **Planned against
promises**, on neither: `WS` = `W3/wf-spec.md` 3.2 to 3.5, 5.1, 7; `W3/story-rest.md`
3.1; `W3/survey-build.md` 3.2, 3.5, 3.8 with P9 of `RS` = `W3/RESOLUTIONS-state.md`;
`../wave-2/importer.md` 3.4, 3.6; in this wave `team-claims.md` 3.3, `hub-state.md` 3.6. `RX` =
`RESOLUTIONS-workflows.md` here: its P1, P2, P7 and P8 are part of this plan; `R4` =
`RESOLUTIONS-state.md`. Paths as `../ORDER.md` and `ORDER.md`; `W3` = `../wave-3`. `FJ` =
`WF/feature.js`; `SJ` = `WF/spec.js`; `FC`, `FT` = `TW/feature_scenario.mjs`, `TW/feature.test.mjs`; `LT` =
`T/lint/test_feature_workflow.py`; `IT` = `U/test_wf_feature_import.py`; `PL` =
`vsdd.gates.planlib`; `unit` = the survey's `subject` (`""`); `DR` =
`<dir>/.factory/cycles/<cycle>/units/feature.json`; `g::n` is a test of `FT`, or `test_g_n` of `LT`
or `IT` where marked.

## 1. Scope

**1.1 Built by this unit.** `FJ`, whole: the playbook of `SP/workflows/feature.md` on the built
prelude, as 3.3 and 3.4 lay it out. `FC`, `FT`, `LT`; `IT`, the fixture "import, then one fast-route
feature"; five corpus entries.

**1.2 Already there.** No file of W6. The tool's side stands at the stack top.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| A hub: a `cross_repo` change, one story a repository; `repo` | `hub-state` (4), `hub-run` (5) | The survey and `feature route` refuse: R2, R5 (`end::precondition`, `::cross_repo`) |
| The hotfix opening; claims; `shipped_script`; the flag checks; the story-writer's flag duty | `survey-upkeep`, `flags-plan` (3); `team-claims`, `origin-refusals` (4); `flags-duties` (6) | The tool refuses: R2, R5; the method answers `blocked` |

**1.4 Ordinary use.** Rows 9 and 10 go through the real tool; the others run `FJ` in the harness.
No shell text is read; section 2 adds corpus entries.

| # | Row | Must | Test |
|---|---|---|---|
| 1 | `/vsdd-factory:feature CSV export drops the last row intent=bug-fix`; as an object; `severity=critical`; intent `feature` | delta, route, `story-draft`, one child, `done` | `fast::routes`, `args::forms` |
| 2 | The route lists `scaffold`, `harness`, `ci` | a chore a pass, each delivered before the next is drafted | `fast::passes` |
| 3 | Run again after a kill, or after `decide merge.S approve` | the survey's live stories delivered first, in one call; no done pass again | `resume::units`, `seam::child` |
| 4 | A contract changes; with, without a UI or a hidden scenario | 3.3's steps; `needs_human`, decision `spec` | `std::fresh`, `::evolve`, `scen::probe` |
| 5 | `{amend: true}` (the route's `next`); `amend=true` | `--amend`; standard | `amend::route` |
| 6 | Run again after a stop, or `revise stage=evolve -- <text>` | only names not in `done`; the text in each prompt | `resume::std`, `::revise` |
| 7 | A finding in each loop; one open at the cap | `WS` rows 5, 6 | `loop::*`, `checks::examples` |
| 8 | A child not `done`; a batch over the budget; a listed story held elsewhere or waiting | no later pass; `partial` | `fast::stops`, `::skipped`, `::held` |
| 9 | An imported project, then one bug fix | 3.6 | `IT::import_then_feature` |
| 10 | Section 2's five commands, as their callers | no block | `TH/test_ordinary_commands.py` |
| 11 | Refused: a request beside an active cycle; no baseline; a bad argument | `blocked`, one clerk step; `failed`, no agent | `end::queued`, `::precondition`, `args::refused` |
| 12 | Blocked: walled text toward an agent denied `holdout` | in no such prompt | `walls::prompts`, `::differential` |

## 2. Files

**New.** `FJ`: `export const meta = {` to the lone `}` (name `feature`, `description`, `whenToUse`,
phases `Survey`, `Delta`, `Stories`, `Evolve`, `Checks`, `Review`, `Close`); the two marker lines,
between which only `tools/build.py` writes; the body of section 3. `FC`, `FT`, `LT`, `IT`;
`U/test_wf_feature_close.py` (N1); `X/test_team_claims__wf_feature.py` (N2). **Shipped bytes:**
`FJ` about 165,000 (124,337 the stamped prelude at the stack top; a body of `SJ`'s size, 39 KB),
and about 110 in the manifest.

**Extended.** `TH/cases/ordinary-commands.toml`: `wf-feature-1` to `-5`, `where = "root"`,
caller `vsdd-factory:clerk`, each `vsdd -C {root}` and: `survey feature --request-uri CSV%20export
--intent bug-fix --wait 540 --json`; `survey feature --amend --wait 540 --json`; `feature route
--run r1 --wait 540 --json`; `checkpoint feature --run r1 --json`; that with `--outcome failed`. An
entry the base blocks is reported, not added.

**Generated.** The stamped region of `FJ`; the `feature` row of `H/workflow-scripts.toml`.

**Story-path statements changed.** None; a script is added: the real story run is made from the
worktree before the landing.

**Spec files.** `SP/workflows/feature.md`. (a) D1 to D9, 3.3's step names, 3.4. (b) `P3SEAM-01`:
"from the delta record the step just wrote" becomes "from the change analysis the step gave as
`--delta-file`, stored in the cycle's `feature` closure, whose path the story-writer is given". (c)
`CL-R1`: "A run with `amend` is always on the standard route; `vsdd feature route` writes `route`
only in the run that opened the cycle". (d) `AU-S2-01` part 5, `P3REQ-03`: the route rule and the
readiness list, with its stale "CI when `delivery.ci = "none"` and there is a remote", become "The
route and its `readiness` are [[command:feature-route]]"; the gate sentences of the delta and
story-draft stages, "What the plan gate refuses and admits is [[command:gate-plan]]".

**Not touched.** `next/workflow-lib/`, `WF/{story,spec}.js`, every other file of `TW/`, `tools/`,
`P/{agents,methods,schemas,py}/`, `T/lint/roster.toml`, `E/`, `SP/tables/`.

**Test support.** `FC`: `TW/harness.mjs`; the child is `RX` P1's, in `seam::child`
`story_scenario.mjs`'s `STORY_FILE`. `LT`: `U/gate_plan_project.py`, `U/survey_plan_project.py`;
`IT`: those and `U/importer_layouts.py`. Neither `.mjs` file holds the two marker strings.

## 3. Interfaces this unit provides

**3.1 Starting a run.** `/vsdd-factory:feature [text]`, or `Workflow` with `name:
"vsdd-factory:feature"`. `parseArgs(args, 'request', ['intent', 'severity', 'guidance', 'amend',
'cycle', 'repo'])`. `request`, `guidance`: free text, through `enc()`. `intent`, `severity`, `cycle`,
`repo`: `safe()` (D8). `amend`: `true` or `'true'`; absent, `false`, `'false'`: not; else R1. The
survey command, in this order: `vsdd survey feature [--request-uri <e>] [--guidance-uri <e>]
[--amend] [--intent <v>] [--severity <v>] [--cycle <c>] [--repo <r>] --wait 540 --json`. `--repo`
only relays the survey's refusal (`RX` P8): no child is given `repo`.

**3.2 Result and paths.** `{workflow: 'feature', subject: unit, status, summary, route, stories,
verdicts, counts, agents, spent}`: `route` is `''` until read; `stories` holds `{subject, status,
pr, merged_sha}` of each child started; `verdicts`, `counts` as `WS` 3.2; `agents`, `spent` as
`RX` P2. After a close also `progress`, `decisions`,
`next`, and `status` is the checkpoint's. One literal and `end(word, why)` build it on every path;
R2 adds `next` alone.

| | Path | Result |
|---|---|---|
| R1 | A bad argument (3.1) | `failed`, naming it; no agent |
| R2 | The survey answers nothing twice, or refuses with no `run_id` (queued; a hub; an unmet precondition); `vsdd` not found | `blocked`: its `error`, else the unmet rows, else `NOT_ON_PATH_SUMMARY`; its `next` |
| R3 | `ok` false with a `run_id`; an unknown limit key; an exception | `end('failed')`, `--outcome failed` |
| R4 | No usable `config.tier_override`; outside `amend`, no `config.frame.request` that passes `safe()` | `end('blocked')`; M6 |
| R5 | A step not `done`; of the parallel three, the first in table order | `end('failed')` if `failed`, else `end('blocked')`; its `summary` |
| R6 | The route answer: `ok` false; not `passed`; `route` none of the four words; `readiness` no array; a `need` neither in `READY` nor `story` | `end('blocked')`: its `error`, `failures`, else M2 |
| R7 | A readiness step whose passing entry's subject is no unit of `data.units`, or no `chore` of its method | `end('blocked')`, M5 |
| R8 | A child not `done`; a batch that did not fit; after the first call, a listed story held elsewhere or waiting on a decision | `end('needs_human')` if that is its status, else `end('blocked')`, "Story <id>: <its summary>"; `end('partial')`, M3; `end('partial')`, M7 |
| R9 | Every batch delivered, or none left | `end('done')` |
| R10 | The check and the loops | `WS` R8 to R10, its M1 and M4 |
| R11 | The close prints nothing twice | `failed`, as `WS` R11 |

Messages; none names a command. M2 "vsdd feature route answered no usable route." M3 "<n> stories
are left for the next run." M5 "The readiness step for <need> returned no admitted
chore." M6 "The survey named no change request (config.frame.request)." M7 "Stories <ids> are
held elsewhere or wait for a decision: nothing is drafted until they are delivered."

**3.3 The steps.** `Q` is "Change request <CR>." (`config.frame.request`); with `amend`, "The
requests are the change requests under <dir>/.factory/requests whose frontmatter holds amendment:
true, cycle: <cycle> and status: active." A non-clerk task of the delta, drafting and evolve stages
opens with `Q` and, after `delta`, "The change analysis is at <DR>."; on the standard route also
with `WS` 3.3's `W`. Only the product-owner and the scenario-reviewer are told the holdout
directory; no step's `summary` goes to another.

| Stage | Step: agent, method | Task adds | Closing; data |
|---|---|---|---|
| survey | `survey`: clerk | 3.1's command | `S_SURVEY` |
| delta | `delta`: architect, `delta-analysis`; `gated()` | the intent and severity given | `feature route --run <run>`, gate `route`; `S_DELTA_DATA` |
| route | `route`: clerk; not when `config.frame.amendment === true` | `vsdd feature route --run <run> --wait 540 --json` | `ROUTE` |
| a readiness pass | `readiness-<need>`: story-writer, `story`; `gated()` without `each` | "Write the one readiness chore story for <need>: kind chore, impl_method <method>, and no other. In the closing command <id> is that story." | `gate plan --story <id> --run <run>`, gate `plan`; `S_STORY_DRAFT_DATA` |
| story-draft | `story-draft`: story-writer, `story`; `gated()` with `each: 'story'` | "Write the change's own stories, kind <the route's `story` need's>, and no readiness chore." | the same; the same |
| deliver | `runStories(batch)` | - | the child's result |
| evolve | `evolve`: product-owner, `spec-delta`. Then one `parallel()` of three thunks. Architect, in turn: `evolve-architecture` (`architecture`, "Scope: delta."), `evolve-properties` (`verification-properties`), `evolve-clones` (`clone-assessment`), `evolve-port` (`port-assessment`). Product-owner: `evolve-scenarios` (`holdout-scenarios`). Ux-designer: `evolve-ux` (`ux-spec`) | "If the change analysis shows nothing of yours changes, write nothing." | none: `step()` (D5) |
| checks, review | `SJ`'s steps under `SJ`'s names (`WS` 3.3), but `scenarios-check` (3.5) | as `SJ` | as `SJ` |
| close | `close`, `close-2`: clerk | `vsdd checkpoint feature --run <run> [--outcome failed] --json` | `S_CLOSE` |

**3.4 When a step runs.** `todo(name)`: not in the survey's `done`. `delta` runs when `todo`. The
route is `standard`, no readiness, when `config.frame.amendment === true`; else the relay's (D1).
`ROUTE` is `{...S_GATE}` plus `route` (an enum: `''`, the four words), `amendment`, `readiness`, all
three required, and `stories`, `reasons`: a typed view of `route-data`.

*Earlier stories* (D3), outside an amendment run, before `delta` and the relay: `live` =
`s.units.filter(starts)` (`position !== 'delivered'`, no `blocked.open`; the survey lists units
only where the stored route is fast). Not empty: `runStories(live)`, the first call (N2); R8 on
its results. `held`, the ids of `s.elsewhere` (an array, else none) and of the units with
`blocked.open`, not empty: R8's last case, with or without that call.

*Fast* (`trivial`, `bugfix`, `hotfix`). `READY` is `[['scaffold', 'repo-setup'], ['harness',
'toolchain'], ['ci', 'ci']]`. For each row, in order, when the route lists the need and
`todo('readiness-<need>')`: the readiness step, then its unit (R7), delivered alone before the
next row is read. Then, when `todo('story-draft')`, that step and its `data.units`, the last
batch. A unit that does not `starts`, or was started in this run, is not started again. Each
child's result goes into `stories`; R8 stops the run.

*Standard.* Each evolve step runs when `todo`, but: `evolve-properties` and `evolve-scenarios` not
when this run's delta data holds `contracts_changed` and `contracts_added` as arrays of length 0;
`evolve-ux` not when its `ui` is `false`; `evolve-clones` and `evolve-port` as `SJ`'s assessment
steps, over this run's `evolve-architecture` data. Data not in hand (the step ran in an earlier
run): the step runs. Then the check, when `todo('checks')` or `todo('review')`.

**3.5 The check and the review** are `SJ`'s as the base holds them, copied statement for statement
(`WS` 3.4 "checks", 3.5): `PARTS`, `FIXES`, `place`, `shown`, `row`, the fix rounds, both loops
(`holder: true`, perimeter `spec`, subjects `unit` and `scenarios`). The differences: `RUN.wf`;
3.3's task opening; `scenarios-check`, a `step()` closing with `gate spec --only scenarios`, its
last `spec` entry read three ways (D6): `passed` at the step's `head` with
`metrics.items.scenarios` an array: the scenario loop runs on it; not `passed` with `metrics.files
=== 0`: no loop, logged; else R10, its `failures`. A pass accounts for the items the gate printed
(D7).

**3.6 The fixture** (`IT`). `importer_layouts.legacy_project(tmp_path, "in-flight")`, `run_import`;
then through `bin/vsdd`, each as its caller: `survey feature --request-uri <e> --intent bug-fix`
(`config.frame.baseline` is `import`); `feature route --delta-file` (`bugfix`); for each need listed,
in `PL.READINESS_ORDER`, a chore (`gate_plan_project.story_md` plus the line `impl_method:
<method>`), `gate plan --story`, then `delivery.merged_sha` set by `closure_update`, the child's
stand-in; the fix story likewise (`metrics.missing` is `[]`). `node FC dump imported <file>` runs
`FJ` on those answers: its prompts dictate the commands the test ran, in that order; each dumped
step result passes the real hook runner; `checkpoint feature` answers `done`, `next` `verify`.

**For other groups.** `hub-state`: `RX` P8. `team-claims`: N2. `origin-report`: `FJ` holds no
`workflow(` call; an unmet precondition is R2. **Changed promises.** None.

## 4. Interfaces this unit needs

**In the code at the stack top.** `next/workflow-lib/prelude.js`: `gated`
(without `each`: the gate's first entry has `passed` and `sha === r.head`; with it E1 to E4, E4 over
`metrics.missing`), `runStories` (`{results, skipped}`; a lost child is `failed`).
`G/feature_route.py::_measure`: a run holding the amendment answers `standard` and
stores nothing; else `readiness` is `PL.lacks` now, plus one `story` need. `G/gate_plan.py`:
`_p_order` refuses every story but a `repo-setup` or `toolchain` chore while such a chore of the
cycle is undelivered. `G/gate_spec.py::_measure`: no file in scope is `passed` false with
`metrics.files` 0. `FR/feature.py`: `units` (every story closure of the cycle, admitted to the run),
`frame_config`. `FR/settle.py`: a `revise` clears the named entry and the later ones.
`policy/walls.toml`: the clerk holds `route`. `P/methods/{delta-analysis,story}.md`: `head` is the
closing command's `sha`; the architect adds `--delta-file`. `tools/build.py`: `route-data` is in
`NON_PRELUDE_SCHEMAS`; a hand-written `const S_*` is refused. `TW/universal.test.mjs`: a stubbed
step carries one `green` entry, so there `delta` ends `blocked` and `FJ` reaches no review.

**Seams, units in the base at the cut,** through real code: `story-rest` (`seam::child`); `wf-spec`
(`tie::tables`); `gate-plan`, `survey-plan` (`seam::commands`, `::route`, `IT`); `verdicts-rest`
(`seam::rebuild`); `importer` (`IT`); `survey-build` (N1).

**Needs.**

- N1, `survey-build`, After (`RX` 3): the standard close by the tool's verdict (`RS` P9, its
  3.5); `unit_tree(root, "feature", "")` is the root. `U/test_wf_feature_close.py` runs: a located
  `review-specs` finding through `run_hook`; a real survey, `dump stdFresh`'s records, a real
  checkpoint (`needs_human`, decision `spec`; break: close on the step named `review`).
- N2, `team-claims` 3.3, as `RX` P7 quotes it: 3.4's first call; `s.elsewhere` is `[{story,
  holder, at}]`, absent with team use off. `X/test_team_claims__wf_feature.py`, through `node FC
  batch`.

**One home.** Read, not retyped: the prelude's tables, schemas and rules; the tool's intents and
severities. New shared names, home `FJ`: `READY`, `ROUTE`, 3.3's step names, the subject `scenarios`
under the workflow `feature`; home `FC`: `UNIVERSAL`, `runFeature`.

**Facts about tools.** Item 102: `parallel()` takes thunks. Items 37, 103: an open object carries
keys its schema does not name; each read of `config.frame` is typed. Universal test 1:
no string or comment of `FJ` puts `.` or `(` after `module`, `process`, `require` or `fetch`.

## 5. Design decisions

- **D1.** A clerk reads the route from the tool, under a typed schema, once `delta` is done, in any
  run: the survey gives no `readiness`, and a step's gate object does not name the route's keys. A
  run that holds the amendment is `standard` with no call (`CL-R1`): the tool keeps no analysis
  for it.
- **D2.** One pass a readiness need, in the tool's order (`P3REQ-02` part 2): P-ORDER refuses a `ci`
  chore and a change story until the other chores are delivered, and a story is cut from the
  integration head at admission. No `each` there: E4 would hold a pass for the later needs.
- **D3.** A run first delivers what the survey lists, before `delta` and the relay (`P3OPS-07`
  part 3): admitted by an earlier run under the route stored then, the stories need no route now.
  Nothing is drafted while one is undelivered (D4).
- **D4.** A child not `done` ends the run: every later pass builds on it.
- **D5.** Evolve steps close with no gate: in delta scope `gate spec --only <part>` fails a part
  the change does not touch; the check judges the set.
- **D6.** The scenario loop runs when the delta holds a scenario file, by the gate's own count.
- **D7.** A pass accounts for the items the gate prints: the whole specification, as
  `gate_spec.items`, the verdict's source, reads the full scope for every workflow.
- **D8.** `intent` and `severity` are passed, not checked: a word the tool does not know is R2.
- **D9.** The first evolve step is named `evolve`, so `revise stage=evolve` clears it and the rest.

**5.1 When it cannot measure, and input it does not expect.** What cannot be measured ends on R2 to
R11, never on `done`. Beyond them, and `WS` 5.1's row for a finding:

| Input | Result | Test |
|---|---|---|
| `config.frame` absent or no object; `amendment` not `true` | the relay decides; outside `amend`, R4 | `end::frame`, `amend::route` |
| `done` no array | read as empty: every step runs | `resume::std` |
| A child that throws or returns nothing; a unit whose merge decision was rejected | `failed` by `runStories`; refused by delivery (its 11b): R8 | `fast::stops` |
| Delta or architecture data absent, or a key of another type | the step it would skip runs | `std::evolve` |
| The check failing with nothing to route (no specification file in the delta) | R10, its `failures` | `checks::examples` |
| A request with quotes, `;`, `*`, a newline, `é`, `timeout=30` | one encoded segment, whole | `args::forms` |

No broad `except`: the one `catch` is R3's.

**5.2 Kill points and shared state.** The script writes nothing; the lock is the survey's. A kill
leaves the run to the next survey, which 3.4 and `todo` then follow (`resume::units`,
`resume::std`).

**5.3 Destructive actions.** None.

**5.4 Text the unit reads but does not control.** All closed.

1. A finding's path decides who sees its text: a grant. Grammar: `SJ`'s `place` and `shown`; else
   held. Second checker: `vsdd.project.path_class` (`walls::differential`).
2. The route answer chooses the branch and the passes: no grant; `gate plan` admits only on the
   stored route, P-ORDER measures the order
   (`IT::order_refused`). Grammar: R6's; a need of `READY`.
3. `done`, `config`, the step data, the `scenarios-check` entry: typed reads, no grant.

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `P3SEAM-01` | 1, 2 built; 3 the story-writer is given `DR` (`fast::routes`), the packet's reader unconfirmed; 4 (b) | `left-for-builder`: "Built here: 3's story-writer input, 4's `workflows/feature.md`; remainder for S3: the packet's reader" |
| `P3REQ-02` | 1, 3 built; 2 the passes (`fast::passes`, `IT`); 4 the E4 assertion | `left-for-builder`: "Built here: 2; remainder for E4: 4" |
| `P3REQ-03` | (d): the stale sentence goes; `config/delivery.md` stands (`ORDER.md` 1) | `left-for-builder`: "Built here: `workflows/feature.md`; remainder for S2c: the briefing line; E4: the assertion" |
| `CL-R1` | 1, 2 built; 3 (c), `amend::route`; `records/cycle.md` is `hub-state`'s | `left-for-builder`: "Built here: `workflows/feature.md`; remainder for S2a: `records/cycle.md`" |

From `W3/ORDER.md` 9.6, recorded when their holders close: `P3OPS-07` part 3, `P3REQ-07`
parts 3 and 5 (`resume::units`, `::killed`, `seam::child`); `AU-S2-01` part 5 (d). S5's three open
findings are `importer`'s. Written here:

- WF-1 (B4a, B5; `close-out`): the specification's check and review stand in two scripts;
  `route-data` is no prelude literal (`tools/build.py`: `NON_PRELUDE_SCHEMAS` to `LITERAL_NAMES`,
  `S_ROUTE`), so `FJ` types `ROUTE`.
- WF-2 (G5, S3): a standard route that changes no specification file cannot close: `gate spec`
  answers "nothing to check" and does not pass.
- WF-3 (S3): `FR/feature.py::units` lists delivered stories, descopes and settles none; with
  `--amend`, `config.frame.request` is the cycle's own request (wanted: `requests`, the ids).
- WF-4 (G5, S2c): `gate_spec.items` names the whole specification in a `feature` run; "in delta
  scope" would be the delta's files.
- WF-5 (S3): the `feature` close reads no verdict of the subject `scenarios` (`RS` P9 a: `spec`
  alone): a scenario loop that stops shows in the result's `summary`, not in the packet.

## 7. Tests

`FC` exports `runFeature({args, survey, route, steps, children, close})`, `contract(run)`, `SCENARIOS`
and `UNIVERSAL`, the `feature` profile of `RX` P1; a canned survey's `config` is
`surveyConfig(extra)`. Behind `isMain`: `node FC dump <name> [<file>]` prints each call's
`agent_type`, `prompt` and `result`, and the run's result, the file's answers laid over the
scenario; `node FC batch <file>` is `RX` P7's form.

| Test | Proves | Break |
|---|---|---|
| `fast::routes`; `contract`, on every scenario | row 1 on each fast route; each call is a row of 3.3: name, agent, method, roster tier | read the route from the delta step |
| `fast::passes`, by hand: no need; `scaffold`; `ci`; `harness` and `ci`; all three | D2: one step a need, in `READY`'s order; a chore's child ends before the next step; `each` on the last alone | one step for all chores |
| `fast::stops`, `::skipped`, `::held`, `::unit` | row 8, R8's words; an open `blocked` unit, a story in `elsewhere`: the live ones delivered, then M7 and no step; R7: no unit, two, a `fix` unit, another method | go on after a child not `done`; draft with a story held |
| `resume::units`, `::killed`, by hand | row 3: all passes done, a `ready` toolchain chore and an `evidenced` story: both in the first call, before any step, no story-writer call; `delivered`: not started; none live: `done`; `story-draft` not in `done`, its story live: delivered once | deliver after `delta`; start a unit twice |
| `seam::child` | the real `story.js` as child, units `evidenced`: one `story deliver --story <id> --run <run>` each; the parent charged `counts.agents` | pass the id without `position` |
| `std::fresh`, `::evolve`, by hand | row 4; contracts both `[]`: no properties or scenarios step; `ui` false: no ux; data absent: the step runs | default an absent `ui` to false |
| `amend::route`; `route::read` | row 5: no `route` call; `yes`: R1. R6, each form; a `standard` route starts no unit | relay in an amendment run; accept `route: ''` |
| `resume::std`, `::revise` | row 6 | run a step in `done` |
| `checks::examples`, `route::{owner,method}`, `loop::{clean,fixed,cap,used,units,regate,stops}`, `walls::prompts`; `walls::differential` (`LT`) | `WS` 7's rows of those names (`wall::` there), on `FJ`; the marker in no story-writer prompt either | as there |
| `scen::probe`, by hand | D6: passed with items; `files` 0; `files` 2, failing; no entry; another `head`; items no array | run the loop on `files` 0 |
| `args::forms`, `::refused` | 3.1, rows 1 and 11; text and object give one survey command; `repo` reaches the survey and no child | fold `intent=` into the request |
| `end::{precondition,queued,cross_repo,frame,survey_lost,not_on_path,tier,limit,close_lost,throw,not_closed}`; `result::schema` | R2 to R5, R11, M4; each path's result holds every key of 3.2 and passes the shipped schema | drop `stories` on R1 |
| `tie::tables` (`LT`) | `READY` is `PL.READINESS` in `PL.READINESS_ORDER`; `ROUTE` against `P/schemas/route-data.schema.json`; `PARTS`, `FIXES` equal `SJ`'s; `DR`, the requests directory against `cycles.closure_path`, `requests.requests_dir` | retype a method |
| `seam::commands`, `::route`, `::rebuild` (`LT`) | each command of 3.3 through `dispatch.main` as its caller: never exit 2; on `gate_plan_project.feature_run` the relay's command answers the route, `standard` for a run holding the amendment; `verdicts.rebuild(..., perimeter="spec", workflow="feature")` gives each loop's outcome for `stdFresh`, `stdFixed`, `stdCap` | drop `--run`; one subject for both loops |
| `import_then_feature`, `order_refused` (`IT`) | 3.6; the fix story refused by `gate plan --story` while the chore is undelivered, admitted after | draft the change story first |
| `node` (`LT`) | `FT` passes under pytest | any break above |

A refusal test first shows the input accepted. Universal tests 1 to 13 run on `FJ` by its
profile, held as `RX` P1 says (the child runs first; under 7 `delta` throws), 14 and 15 once
`origin-report` holds them. Under their stubs `FJ` reaches no review: `walls::prompts` is its
wall test. No test pins how many scripts ship. Environment: the template's
and `W3/ORDER.md` 6.4, callers by `survey_plan_project.caller_key` (`R4` P5); one project
path holds a space and `é`.

## 8. Order of work, and what the builder returns

Before starting: the base holds `prelude` (its fourth round), `origin-manifest-r4`, `wf-spec`,
`story-rest`, `survey-build`, `importer`. Order: `FC` with `contract`;
`FJ` stage by stage with its tests, `tools/build.py` after the first save, the copy of `SJ`'s
check and review last; `LT`; `IT`; the corpus entries; the close
and cross tests; `SP/workflows/feature.md`, then `python3 -B rewrite/tools/spec_lint.py`; the whole suite
(`--ignore-glob='tests/cross/*'`), waited for, and `tools/check.py static`, once. Traps: section 4's
last fact; the body declares no prelude name (`brief`, `walled`, `made`) and holds no `agent(`, no
tier key, no `const S_`. Return: the template's seven items; findings into
`extra-widen-wf-feature.json`.

**Open question,** for the user: WF-4, the whole specification or the delta's files; the second
changes `gate_spec.items`, nothing in `FJ`. No probe.
