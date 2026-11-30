# Unit plan: `origin-report` (wave 4, package P5)

Brief `rewrite/spec/packages/P5.md`. Spec (`SP` = `rewrite/spec`):
`tables/script-origin-proof-checks.toml` (O-SCRIPT, O-REPORT), with `tables/script-origin-codes.toml`,
`records/workflow-launch.md`, `packaging/proof-script-origin.md`. **Base:** the trunk
`5f43473b` holds no file this unit extends. Planned against **code** at the stack's top (`plan-base`,
`5e0cf9a3`) for `status`, `survey-story`, `doctor`, `origin-manifest` and `prelude`; against
**promises** for `origin-verdict` (`../wave-3/origin-verdict.md` 3.1 to 3.3) and `origin-refusals`
(this wave, After: its plan's 3.1 to 3.5, and `RS` = `RESOLUTIONS-state.md`, section 2, normative).
Paths as `../ORDER.md`; `SO` = `S/status_origin.py`; `DO` = `V/doctor/checks_origin_report.py`;
`SR` = `S/status_report.py`; `LN`, `OR` = `H/{launches,origin}.py`; `OX` = `S/origin_refusal.py`;
`CM` = `U/caller_markers.py`; `UT`, `HM` = `TW/{universal.test,harness}.mjs`; `OC` =
`TW/origin_report_checks.mjs`. Tests: `F`, `C` =
`U/test_origin_report_{lines,cli}.py`; `B` = `TH/test_origin_report_briefing.py`; `oc` =
`TW/origin_report.test.mjs`; `F::x` is `test_x` there.

## 1. Scope

**1.1 Built.** All of P5. `SO`: the one function behind the D36 lines, their renderer, and the status
section `origin` (a key of the status object, optional in its schema; lines under `Sections:`; the
briefing's line, as a problem). `DO`: the row `origin.report` of `vsdd doctor`. Universal tests u14
and u15 in `UT`, their checks in `OC`.

**1.2 Already there.** `SR.SECTIONS` and its verb loops; `S/status_rule_errors.py`,
the model; doctor's row `origin.install`; `UT` with u0 to u13 and a prelude test titled "14.";
`WF/story.js`, returning `blocked` at a refused survey. Nothing of P5.

**1.3 Left out, and to whom.** The refusals, the event, the message texts: `origin-refusals`
(After); with `OX` raising or not importing the section is `section_failed` and the doctor line
`unmeasured` (`F::unreadable`, `C::doctor`). `TESTED_THROUGH`, O-DRIVER, the probe: `origin-proof`
(5). D36 sentences in spec files of S2c, H9, T1, B5: ORP-1 to ORP-4. A refusal older than the two
files is O-REPORT's `unmeasured` (`F::repeats`).

**1.4 Ordinary use.** The unit reads no shell text: the corpus is unchanged.

| # | Must work (the shipped text that leads there) | Test |
|---|---|---|
| 1 | `vsdd status`, `--json`, after refused calls (the codes' `do`; the `status` skill): by code, the newest, the command instead, unread launches; from the main session its launches; a project path with a space and `é` | `C::status` |
| 2 | `vsdd status` with nothing refused: no D36 line, `origin` with zeros | `C::status` |
| 3 | `vsdd doctor` (the codes' `do`): O-REPORT's lines, exit unchanged | `C::doctor` |
| 4 | Session start after three refusals of one code: one line | `B::line` |
| 5 | Every shipped script under `node --test`: u14 and u15 pass | `u14`, `u15` |

Must fail: R1, a `workflow()` call without a literal `vsdd-factory:<roster name>`, or the name used
another way (`oc::forms`); R2, a script that goes on after the refused survey, or returns without
`blocked`, the error's head or `next` (`oc::refused`). Must stay unsaid: R3, a state that is no code
(`F::no_state`); R4, a run started from a file as judged shipped (`F::launch_examples`); R5, a
briefing line at two refusals (`F::repeats`).

## 2. Files

**New.** `SO` (`__all__: list[str] = []`), `DO`; `OC`, `oc`; `F`, `C`, `B`;
`U/origin_report_project.py`; `U/fixtures/schemas/status/valid_origin.json`,
`invalid_origin_state.json` with its `.expect.txt`. No new file holds a stamped-prelude marker string
(`tools/build.py` fails on one): temporary scripts come from `HM.stampedTempWorkflow`.

**Extended** (named hunks for `paths.txt`; no existing test and no statement of story-path code
changes).

| File | Hunk |
|---|---|
| `S/status_report.py` (additive) | `Section("origin", "vsdd.state.status_origin"),` before `# <<< sections`; `_fit` gains the loop of `RS` P7 |
| `V/doctor/table.py` (additive) | `Check("origin.report", "origin", "vsdd.doctor.checks_origin_report:report", needs="project"),` before `# <<< checks` |
| `P/schemas/status.schema.json` | The property `origin` (3.2) and `team-claims`' `work_claims`, `work_claims_more`, `sync`, verbatim from `RS` P6; `required` unchanged. The wave's one editor of the file and its spec twin |
| `S/status_rule_errors.py` | One line appended: `one_line = _one_line` |
| `UT` | Appended at its end: `import { PREFIX, rosterWorkflows, workflowCalls, refusedRun } from './origin_report_checks.mjs'`, then u14 and u15 (3.5). No line above changes |

**Generated.** None. **Shipped bytes:** about 18,600: `SO`
13,000, `DO` 3,000, the schema properties 2,200, the rows and `_fit` 400.

**Spec files.** `tables/script-origin-proof-checks.toml`: O-REPORT gains D1 to D6 and D10, O-SCRIPT
D7 to D9, each as its sentence of section 5, ORP-7's as `unmeasured`, and its "the row's `detail`
in its summary" reads "the head of the survey's `error`" (`RS` P4). `schemas/status.schema.json`
follows its shipped twin.

**Not touched.** `S/cmd_status.py`, `R/session_briefing.py` (D1); `HM`, the toys, `WF/story.js`,
`tools/`; `V/doctor/checks_origin.py`; `OX`, `LN`, `OR`; `T/lint/roster.toml`.

**Test support.** `U/_repo.py::make_project`, `U/state_fixtures.py`, `U/_doctor_support.py`,
`TH/runner_helpers.py`, `CM` (N5); on top, `U/origin_report_project.py`:
`refuse` and `unread` log through `events.EventLog`, `launch` appends through `LN.append`, which
checks the shipped schema. No record is typed by hand.

## 3. Interfaces this unit provides

**3.1 `SO.origin_report(root, *, events_dir, session_id="") -> dict`.** Writes nothing, starts no
process, raises for no input on disk. One function, `_result`, builds every answer, nine keys:

| Key | Value |
|---|---|
| `events` | `"read"` or `"unreadable"` |
| `refused`, `malformed` | int: lines of type `OX.EVENT_REFUSED` in the two newest daily files that fit D5; those that do not |
| `codes`, `codes_more` | The six codes with most refusals: `{code, count, since, workflow}` (the day of its oldest line; the workflow of its newest, or `""`); int, the codes not listed |
| `newest` | `None`, or `{ts, check, code, run, workflow, agent_type, what, start}`, all `str` (D2) |
| `unread`, `unread_reasons` | int: `workflow.launch_unread` lines; `{reason: int}` over `run`, `script`, `both`, `write`, `other` |
| `launches` | `None` without a session; else `SO.launches(root, session_id)`: `{state, recorded, judged_shipped, reason}` (D4) |

| Path | Result |
|---|---|
| Read; no events directory yet | `events: "read"`, the counts |
| `events_dir` `None` or a file; a daily file does not read | `events: "unreadable"`, counts 0, `newest` `None` |
| A session: no record file; `LN.read` raising `LaunchesUnreadable` or `OSError` | `launches` `{"read", 0, 0, ""}`; `{"unreadable", 0, 0, <its reason> or "os"}` |
| `OX` or `LN` does not import, or raises otherwise | Leaves the function; each caller answers (3.3, 3.4) |

Constants: `REPEATS = 3`, `ORIGIN_BYTES = 1500`, `FIX_CHARS = 160`.

**3.2 The schema property** `origin`: a closed object, the nine keys required, typed as 3.1
(`newest`, `launches`: `["object", "null"]`, closed). Absent in the conditions `none`, `legacy`,
`unmounted`; `launches` is `null` from `SR.status` and the briefing, filled by `vsdd status` when
the caller marker names a session.

**3.3 The lines and the verbs.** `SO.lines(rep) -> list[str]`, each only with its cause, in order:

1. `events` unreadable: `Refused calls: the event log could not be read`
2. `refused > 0`: `Calls refused, run not judged shipped (two newest days): <refused>: <code>
   <count>, …`, then `, and <codes_more> more codes`
3. `newest`: `Newest: <ts> [origin/<code>] <check> by <agent_type, or "the main session">: <what>`,
   then `, run <run>`; and `Run instead: <start>`
4. `malformed > 0`: `Refusal lines not read: <n>`
5. `unread > 0`: `Launches not read: <n> (<reason> <k>, …)`
6. `launches` read, `recorded > 0`: `Launches this session: <recorded>, <judged_shipped> judged shipped`
7. `launches` unreadable: `Launches this session: the record could not be read (<reason>)`

The row's verbs; one that raises is the loop's `section_failed`. `collect(root, obj)`: `{"origin":
origin_report(root, events_dir=obj.get("_events_dir"))}`. `problems(root, obj)`: for each listed
code with `count >= REPEATS`, `{"code": "origin_refused", "text": "<count> calls were refused as
origin/<code> since <since>", "fix": OX.do_of(code, workflow=<its workflow>)}`, the `fix` cut to
`FIX_CHARS` at a space with `…`, both through `one_line`: the briefing's `Problem: … Fix: …` line.
`checks(root, obj, inv)`: `obj["origin"]["launches"] = SO.launches(root, session)` for the session
of `callers.caller(inv.caller_key, project=root)` (cached, so the command's own read stands); it
returns `[]`. `report(obj)`: `Script origin (decision D36):` and the lines, indented, or `[]`.

**3.4 `DO.report(env) -> list[Line]`.** Never raises, never answers `fail`; the session is the
caller marker's, as `checks_hooks.live` reads it; a line's `data` holds its keys of 3.1.
`origin.report.refused`: `warn` (lines 2 and 3; `fix` `newest.start`), `ok` ("no call was refused
in the two newest days") or `unmeasured` (line 1). `origin.report.unread`: `warn` (lines 4 and 5),
absent when both counts are 0. `origin.report.launches`: `ok` (line 6, or "this session recorded no
launch"), `unmeasured` (line 7) or `skipped` ("no caller marker: run vsdd doctor through the Bash
tool"). On any exception, the one broad `except`: `origin.report`, `unmeasured`,
"the refused calls could not be reported: `<type name>`".

**3.5 The two universal tests, and `OC`.** `OC` exports `PREFIX` (`plugin.json`'s `name`); `HEAD =
560`; `REFUSED_ERROR` (`shipped_script: [origin/unjudged] …`, 700 characters, the remedy first, as
`OX.lead` orders it); `rosterWorkflows()` (the keys of
`[workflows]` in `T/lint/roster.toml`; throws on none); `workflowCalls(source, roster, prefix) ->
{calls: [{line, name}], problems: [string]}` (5.4); `refusedAnswer(schema, workflow)` (D9); `async
refusedRun(file, args) -> [string]`.

In `UT`, over `workflowFiles().filter(isShipped)`, at least one file. **u14** (`'u14. workflow()
names a roster workflow by a string literal (O-SCRIPT)'`): `workflowCalls(text, rosterWorkflows(),
PREFIX)` has no problem and at least one call (the stamped `runStories` holds one). **u15**
(`'u15. a refused survey ends the run blocked (O-SCRIPT)'`): `refusedRun(file, (await
profileOf(file)).args)` is `[]`.

`refusedRun` runs the file with `HM.runWorkflowFile`: a stub that answers `refusedAnswer` to a
clerk call whose prompt's last line fits `^vsdd( -C \S+)? survey <name>`, and
`HM.minimal(schema)` or `''` to any other; a `workflows` map that records each name asked for.
Problems, a string each: `the first step is not the survey`; `started <n> more steps: <labels>`;
`started the child <name>`; `the run threw: <message>`; one each for a `status` not `blocked`, a
`summary` without the first `HEAD` characters of `REFUSED_ERROR`, a `next` that is not the answer's.

**Every script is held to this** (the `wf-*` units of waves 3 and 4; `RS` P4). The first argument
of a `workflow()` call is a quoted literal `'vsdd-factory:<roster name>'`, and the name stands
nowhere else in code but as a property or an object key. At a survey with `ok` false and no
`run_id` the script returns at once `status: 'blocked'`, a `summary` holding the first 560
characters of the survey's `error`, and `next` as given, and does not ask again when the answer
names its `workflow`.

**Changed promises.** `SR.fit` also shortens counted lists of section keys (`RS` P7); no reader at
the base holds the object's key set closed.

## 4. Interfaces this unit needs

**4.1 At the stack's top** (opened). `SR.SECTIONS` and the verb loops; `obj["_events_dir"]` (there
while the rows run); `SR.recent_events` (raises when a file does not read); `S/cmd_status.py::run`
(`checks` verbs run before `report` verbs; `data = {**obj, …}`); `callers.caller`'s cache;
`doctor.table` (`_crashed` answers `fail`, hence 3.4's `except`); `workflowFiles`, `isShipped`,
`profileOf` in `UT`; `WF/story.js` 4326 to 4378 (it asks the survey again when the answer names no
`workflow`, and cuts its summary at 600 characters); `SR.fit`.

**4.2 Promises.**

- `origin-verdict` (After): `LN.read(root, session_id) -> list[dict]`, each line one of the schema's
  three shapes, raising `LN.LaunchesUnreadable` (`.reason`); `LN.append`; `OR.STATES`;
  `model.EVENT_WORKFLOW_LAUNCH_UNREAD`, its `reason` one of `run`, `script`, `both`, `write`.
- `origin-refusals` (After: `../ORDER.md` 6), each as its plan's 3.1 to 3.5 and `RS` P2 give it.
  N1, the event `origin.refused` (`D36-7`): `check` (`open`, `run`, `store`); `code`, one of
  `OX.ALL_CODES`; `run`; `command` (the command's words) or `step` (the step's name); `state` and
  `workflow`, each or none; the log's `agent_type`. N2 `OX.EVENT_REFUSED`; `OX.ALL_CODES`, every
  code an event may carry, `not_shipped` and `unjudged` among them; `OX.LEAD_CHARS`. N3
  `OX.start_line(workflow="", subject="") -> str`. N4 `OX.do_of(code, *, workflow="", subject="",
  wording="") -> str`: the code's `do` with the start line filled in, as `OX.parts(...)[1]` begins;
  `not_shipped` with no `wording` gives `inline`'s (D10). N5 `CM.write(..., origin=)`,
  `CM.verdict(state, **keys)`. A name not public there is returned as a need: no underscore
  import, no copied text, no edit of that unit's files.

**Seams,** through real code: `F::event_seam`, `F::remedy_is_ox`, `F::no_state`, `C::from_file`.

**To others.** The Workflows group: 3.5's last paragraph. `origin-proof`: `SO.origin_report`.
`team-claims`: `RS` P6's three properties and P7's loop, held by its
`X/test_origin_report__team_claims.py`; ORP-1.

**One home.** Read, never retyped: the codes, the start line and each `do` (`OX`); the record's
reader (`LN`); the states (`OR`); `SR.recent_events`; `events.TS_READ_RE`; `callers.caller`;
`one_line`; the roster; the plugin's name. New shared names: `SO.{origin_report, launches, lines,
REPEATS}`, `status_rule_errors.one_line`, `OC`'s exports (`rosterWorkflows`: ORP-4).

**Facts about tools.**
- T1. Against the stack's `HM` and `WF/story.js` (Node 24.21), 3.5's stub with a 285-character
  detail printed `calls 1`, `status blocked`, `next` as given, `summary has detail true`; an
  `import` declaration after a `test()` call loaded.
- T2. Platform items 59, 60, 63, 65.

## 5. Design decisions

- **D1.** No hunk in `S/cmd_status.py` or `R/session_briefing.py`: `checks`, the one verb given
  `inv`, fills `origin.launches`, and the briefing's line is a problem of the status object
  (`origin_refused`), so `vsdd status` lists it too.
- **D2.** "The newest in full" is its time, check, code, agent type, the command's words or the
  step's name, and run. The reader drops `state`, and the schema's `newest` is closed.
- **D3.** The start line names the workflow alone: the event logs no subject (`D36-7`). With no
  logged workflow it is the second form.
- **D4.** A launch is a record line with `run`. It counts as judged shipped when it names a
  workflow, and its run's first line names one and has no `scriptPath` among its `keys`: a resume of
  a named run counts, a later launch of the run with another text does not.
- **D5.** An event is read when `ts` fits `TS_READ_RE`, `check` is one of the three and `code` is in
  `OX.ALL_CODES`. `run` fits `[A-Za-z0-9_-]{1,64}`, `workflow` `[a-z][a-z0-9-]{0,31}`, `agent_type`
  `[A-Za-z0-9:_-]{1,64}`, else `""`; `what` is `command`, else `step`, through `one_line`, cut to
  120. Any other line of the type is `malformed`: counted and said, never shown.
- **D6.** The key is bounded as `team-sync` and `flags-plan` bound theirs: six codes, `start` cut at
  320 characters; past the object's bound `_fit` drops `codes` entries (`RS` P7). A `fix` is cut
  because the briefing drops its last lines past 1,200 characters; line 3 gives the start line
  whole. No module-level import of `vsdd.rules` (`RS` P5).
- **D7.** The tests are titled u14 and u15; `UT`'s prelude test titled "14." is not renamed. Their
  checks live in `OC`, so that `oc` breaks each on a temporary script.
- **D8.** u14 reads the whole text, the stamped prelude included, in one pass that tells code from
  comments and literals (5.4). A text that ends inside one is a problem. A template literal is no
  string literal.
- **D9.** u15's answer is what the survey prints for this refusal: `ok` false, `error`
  `REFUSED_ERROR`, the three rows with `shipped_script` unmet, `run_id` `""`, the `workflow` asked
  for, a `next` of its own, the rest `HM.minimal(schema)`. The error is longer than the 600
  characters `workflow-result` keeps, as most real ones are (ORP-5).
- **D10.** For `not_shipped` the wording comes from the verdict's `keys` and `name`, which no event
  holds: the report asks `OX.do_of` with the code alone.

**5.1 Cannot measure; unexpected input.**

| Input | Result | Test |
|---|---|---|
| No events directory; an empty file; a torn line | `read`, zeros | `F::lines` |
| `events_dir` `None` or a file; a daily file unreadable | Line 1, doctor `unmeasured`; never "no call was refused" | `F::unreadable` |
| A `ts` of another form; an unknown `code` or `check`; a state as `code`; a list as `run`; `workflow` `../x`; a `what` with a newline, `é` or 5,000 characters | `malformed`; the field `""`; one line, cut | `F::grammar` |
| Every code of `OX.ALL_CODES`, four lines each, the longest fields | Under `ORIGIN_BYTES`; `codes_more` counts the rest | `F::bound` |
| A session id `../x`; a record over its cap or with a foreign line; `OSError` | Line 7 with the reason | `F::unreadable` |
| No marker; a marker without `session_id` (`StoreCorrupt`) | `launches` `None`; doctor `skipped` | `C::status`, `C::doctor` |
| `OX` or `LN` raising or not importing | `section_failed`; doctor `unmeasured`, exit unchanged | `F::unreadable`, `C::doctor` |
| u14: an unterminated literal, no call found, no `[workflows]`; u15: no agent call, a first call that is no survey, a clerk dead twice | A problem each; no `[workflows]` throws | `oc::forms`, `oc::roster`, `oc::refused` |

The one broad `except` is `DO.report`'s; `SO` catches `OSError`, `ValueError`, `LaunchesUnreadable`
and `StoreCorrupt` by name and logs nothing.

**5.2 Kill points and shared state.** None: the unit writes nothing and changes no file's time
(`C::reads_only`). Reading while others append, `SR.recent_events` skips a torn last line and
`LN.read` answers `malformed` (line 7).

**5.3 Destructive actions.** None.

**5.4 Text read but not controlled.** Five surfaces, all closed.

1. Event lines. A notice rests on them, no grant. Grammar: D5; the rest is `malformed`.
2. The launch record. A count rests on it. Grammar: the schema's three shapes, through `LN.read`.
3. A script's text (u14). On the test's pass rests a child's place under a shipped parent's
   verdict. Grammar: outside comments and literals, the name `workflow` (no letter, digit, `_` or
   `$` beside it) is (a) after `.`, not before `(`; (b) before `:`, after `{` or `,`; (c) before
   `(`, one `'…'` or `"…"` literal without `\` reading `<PREFIX>:<roster name>`, then `,` or `)`.
   Anything else is a problem naming the line. Second judge: the labels of `oc::forms`' two tables,
   from O-SCRIPT's sentence; `oc::generated` compares. Outside it: ORP-7.
4. A clerk prompt's last line (u15): `^vsdd( -C \S+)? survey [a-z][a-z0-9-]*`.
5. `[workflows]` of the roster: `<name> =` at a line's start, up to the next table.

## 6. Findings

| Id | Parts | Here (test) |
|---|---|---|
| `D36-11` | 1 One function over the two event types and the session's record. 2 `vsdd status`'s lines. 3 "Judged shipped" everywhere, no state. 4 The logged workflow's start line. 5 No `scriptPath` run counted. 6 A case a line; a copy and an edited copy alike. 7 The schema field; `--json` the same. 8 The briefing's line at three | 1 `F::path_table`; 2 `F::lines`, `C::status`; 3 `F::wording`, `F::no_state`; 4 `F::remedy_is_ox`; 5 `F::launch_examples`; 6 `C::from_file`; 7 `C::schema`; 8 `F::repeats`, `B::line` |
| `D36-12` | 1 u14. 2 u15 | 3.5 (`u14`, `u15`, `oc::*`) |
| `D36-14` | 1 O-INSTALL's lines and eight cases. 2 O-REPORT's lines: warnings, exit unchanged | 1 built by `origin-manifest` (`UI::test_doctor_row`, in its result file); 2 here, 3.4 (`C::doctor`) |

Outcomes: `D36-11` and `D36-12` `fixed`. `D36-14` `fixed` when `origin-manifest`'s result confirms
part 1; else `left-for-builder`, "Built here: O-REPORT's row; remainder for P1: O-INSTALL's cases".

Written here:

- **ORP-1** (S2c; `team-claims` writes it, this wave). `topics/status-report.md`: "The status
  object gains `origin` ([[schema:status]]); `launches` is null unless `vsdd status` was called
  with a caller marker."
- **ORP-2** (H9). `rules/session-briefing.md`: "One more runner line" becomes "One more line, a
  problem of the status object (`origin_refused`)".
- **ORP-3** (T1). `commands/doctor.md`: the lines are `origin.report.{refused,unread,launches}`.
- **ORP-4** (B5). `packaging/tests-workflows.md`: the tests are titled u14 and u15; `UT`'s test
  titled "14." is no universal test; its "every workflow() target" test reads the roster through
  `OC`.
- **ORP-5** (B4a). `workflow-result` caps `summary` at 600 characters, less than most refusal
  messages, so u15 holds the error's head, not the row's `detail` (`RS` P4).
- **ORP-6** (S2c; `close-out`). Three sections each read the two event files (0.75 s a pass
  at the 20 MB cap): one read.
- **ORP-7** (P5; the open list). u14 does not read a route to `workflow` that never names it:
  `globalThis[…]`, `eval`, a built function.

## 7. Tests

Own run: `F`, `C`, `B`; `U/test_{status_report,status_cmd,doctor_cli,schema_fixtures}.py`;
`TH/test_status_briefing.py`; `node --test` over `oc` and `UT`.

| Test | Proves | Break |
|---|---|---|
| `F::path_table` | 3.1: on each path the nine keys and their types; `{**valid_minimal, "origin": rep}` passes the shipped schema | Leave `launches` out without a session |
| `F::lines` | 3.3: each of the seven lines from its cause, none without it | Print line 6 at zero |
| `F::repeats` | By hand from O-REPORT: none; 2 of one code; 3; 2 and 2 of two; 3 and 1; 2 in the newest file, 1 in the second; 3 in the third-newest; 2 good, 1 malformed; 3 of each of two. Problems: 0, 0, 1, 0, 1, 1, 0, 0, 2 | `>` for `>=`; count across codes |
| `F::launch_examples` | D4, by hand, as recorded/judged: no file 0/0; a launch by name 1/1; with its resume, whose keys hold `scriptPath`, 2/2; a first line with `scriptPath` naming `spike` 1/0, or `""` 1/0; an inline launch 1/0; a named first line, then a line of the run naming `""`, 2/1; only `unread` and `began` lines 0/0 | Judge a line by its own `workflow`; drop the `scriptPath` clause |
| `F::no_state`, `::wording` | For each name of `OR.STATES` not in `OX.ALL_CODES`, an event with that `state`: the name is in no line, key or problem. No line holds `shipped` without `judged ` before it | Copy the event into `newest`; "2 shipped" |
| `F::grammar`, `::bound`, `::unreadable` | 5.1's rows, each refused input first read in its good form | Drop the `code` test; no cut; zeros with `events: "read"` |
| `F::fit` | `RS` P7's loop through `SR.fit`, its cases by hand | Pop a list that has no counter |
| `F::remedy_is_ox` | `newest.start` is `OX.start_line(workflow)`; `fix` is `OX.do_of(…)`, cut; `RS` P2's tie of `do_of` to `parts`, for each code; `OC`'s `HEAD` is `OX.LEAD_CHARS` | Type the sentence in `SO` |
| `F::event_seam` | `bin/vsdd checkpoint story --run r-0 --json` with no marker is refused, exit 2; the report then holds `refused` 1, code `unjudged`, check `run` | Read the code from another key |
| `C::status` | Rows 1, 2 through `bin/vsdd`: the lines under `Sections:`; `--json`'s `origin` is `origin_report`'s and passes the schema; `launches` filled with a session's marker, `null` from a terminal | `collect` given no events directory; `checks` fills nothing |
| `C::from_file` | A copy (`no_saved_copy`; its launch names `spike`) and an edited copy (`not_shipped`; `""`), both with `scriptPath`, each refused by the real survey in its own project: in both `refused` is 1 and `codes[0].code` `not_shipped`; equal lines once `newest.ts` is replaced; `judged_shipped` 0 in both | Print the event's `state`; count by `workflow` alone; read `OX.CODES` |
| `C::doctor` | Row 3 through `bin/vsdd doctor --json`: 3.4's ids and statuses; the exit status of the same project without refusals; `OX` raising: `unmeasured`, exit unchanged; `launches` `ok` with a marker, `skipped` without | A `warn` made `fail`; drop the `except` |
| `C::reads_only`, `::schema` | `status` and `doctor` change no file's time under `.factory/`; `valid_origin` passes, a `newest` with `state` is refused | Call `LN.refresh`; open `newest` |
| `B::line` | `run_hook` on `SessionStart`, the `session-briefing` row: the project line (the runner is live); two refusals: no line; three: one `Problem:` line with the code, the count and the cut `do`, inside the briefing's limits; `RS` P7's two cases; a subagent: nothing | Threshold 2; no cut |
| `oc::forms` | By hand from O-SCRIPT. Good: the literal call in `'` and `"`; `{ workflow: x }`; `s.workflow`; the call inside a comment, a string, a template, a regular expression. Bad: `workflow(name)`; `'vsdd-factory:' + n`; a template literal; `'story'`; `'other:story'`; `'vsdd-factory:nosuch'`; `const w = workflow`; `{ workflow }`; `c ? workflow : x`; `globalThis.workflow('…')`; an unterminated string | Accept any quoted argument; skip the prefix |
| `oc::roster`, `::generated` | Each roster name passes, one outside it fails; 500 texts joined from the two tables (seed 14): no problem exactly when every part is good | Read the names from `P/workflows/`; read every `/` as division |
| `oc::refused` | Temporary scripts: one that returns as 3.5 says gives `[]`; one each that runs a step, runs the checkpoint, starts a child, asks again, returns `failed`, cuts the error at 300, drops `next` gives its problem. `refusedAnswer` passes the stamped survey schema | Count agent calls only; leave `workflow` empty |
| `u14`, `u15` | Row 5, over the shipped scripts as the tree holds them | In a scratch copy of `WF/story.js`: the stamped call's literal made a variable; `blocked` made `failed` |

Environment: the template's list, and `../wave-3/ORDER.md` 6.4 for `C`, `B` and `F::event_seam`. No
test pins a count, patches a registry, reads `rewrite/` or waits on a clock.

## 8. Order of work, and the return

**Before the cut.** On the stack: `status`, `survey-story`, `doctor`, `origin-manifest`, `prelude`,
`origin-verdict`, `origin-refusals`; 4.2's names corrected for what `origin-refusals` built;
section 2's hunks in `paths.txt`. A shipped script on the stack that fails 3.5's rules is its
owner's fix round before this unit seals (`RS` P4).

**Steps,** each with its tests: (1) the schema property, its fixtures; (2) `one_line`, `SO` and
`F`; (3) the row and `_fit`: `C::status`, `B`; (4) `DO`, its row: `C::doctor`; (5) `OC`, `oc`;
(6) the hunk in `UT`; (7) the spec file, the findings. Then section 7's run, `tools/build.py --check`,
`tools/check.py static` and `workflows`, the full run with `--ignore-glob='tests/cross/*'`, `ruff
check --no-cache`. The builder touches no file of "Not touched", no line of `UT` above its end, no
count or name list of a landed test.

**Return.** The template's seven items; each name of `OX` that differs from 4.2; the bytes added
under `P/`; in the read-back a search of `rewrite/spec/` for "runner line" and "14 and 15"; each
script of the tree that fails u14 or u15, named with its owner, not edited: information only.

**Open questions.** None; no probe.
