# Unit plan: `origin-refusals` (wave 4, package P2)

Brief `rewrite/spec/packages/P2.md`. Spec (`SP` = `rewrite/spec`): `topics/script-origin-routes.md`
(the one file P2 implements), `tables/script-origin-{checks,codes}.toml`, `rules/script-origin.md`.
**Base:** trunk `5f43473b` and the stack top `5e0cf9a3`, read as code for 4 "At the base". Planned
against promises for `origin-verdict` (`../wave-3/origin-verdict.md` 3.2 to 3.4;
`../wave-3/ORDER.md` 6.1 rows 13, 14), `survey-build` (its 2 and 3.1; 6.1 row 1: `story` is a
frame) and `team-sync` (6.2: its row after `marker`). Paths as `../ORDER.md`; `FR` = `S/surveys`;
`RF` = `S/origin_refusal.py`; `RO` = `FR/row_origin.py`; `OR`, `WM` =
`H/{origin,workflow_manifest}.py`; `GG` = `R/gate_guard.py`; `CM` = `U/caller_markers.py`;
`OS` = `TH/origin_steps.py`; `RS` = `RESOLUTIONS-state.md`, section 2 (normative). Tests: `ms`,
`op`, `rn`, `st` = `U/test_origin_refusals_{message,open,run,store}.py`; `hs` =
`TH/test_origin_refusals_steps.py`; `lk` = `T/lint/test_origin_refusals_lock.py`; `ms::x` is `test_x`.

## 1. Scope

**1.1 Built.** All of P2: the survey row `shipped_script` (O-OPEN), the dispatcher's refusal of a
run command (O-RUN), `not_shipped_run` in `step-results` and at the store's door (O-STORE), the one
message function, the event `origin.refused`, P2's half of O-LOCK, the marker helper with the tests
moved onto it, and `OV-6`.

**1.2 Already there.** Nothing of P2: no reader asks for a verdict.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile (test) |
|---|---|---|
| The probes and command line of `D36-18` | `e2e-smoke` (4), promise 4 "Seams" | A probe's own script is refused at the survey (`op::refused`) |
| The report lines; universal tests 14, 15 | `origin-report` (4), After | The event is written |
| `TESTED_THROUGH`; the driver's check | `origin-proof` (5) | While it is `""` the message drops "(<tested>)" |
| `docs/troubleshooting.md` | D2 (7): OR-5 | The message names it (`ms::parts`) |

**1.4 Ordinary use.** No shell text is read: the corpus is unchanged. Each row goes through
`run_hook` with the registry's real rows on a session of `OS.session`, then `bin/vsdd` with the
rewritten command's key.

| # | Must work | Test |
|---|---|---|
| U1 | A clerk step of a shipped run, the whole command `vsdd survey story --subject S-9.01 --json`: the run opens, `shipped_script` is listed met | `op::shipped` |
| U2 | Its `vsdd gate red S-9.01 --run <r> --json` and `vsdd checkpoint story --run <r> --json`; a builder's `gate green` | `rn::shipped` |
| U3 | A step of that run returns a result with a step identity: stored | `hs::stored` |
| U4 | A result with no step identity (a person's own workflow, the clerk's relayed object): passes, unstored | `hs::no_identity` |
| U5 | No marker, any caller: `vsdd status`, `doctor`, `gate spec --only prd`, `gate plan --story S`, `status --fix`, `report debt`, `spike open --question-file f`; a person's `decide D-1 approve -- --run y` | `rn::not_run` |
| U6 | A gate that went detached: its worker finishes unjudged, the clerk's re-attach is served | `rn::worker` |
| U7 | The remedies of 3.2 | `rn::remedy_*` |

Refused, each beside its admitted twin, the state directory compared before and after: R1 `survey`
from an inline run, from a file (a copy and an edited copy told alike), a direct dispatch, the main
session, a marker with no `origin`, no marker (`op::refused`); R2 the same callers' run command,
and one with no marker on a terminal or after `cd x &&` (`rn::refused`); R3 a step result from an
improvised run or with no verdict (`hs::refused`); R4 `store_step` with no verdict (`st::door`); R5
every switch of every run command (`lk::switches`).

## 2. Files

**New.** `RF`; `RO`; `CM`; `OS` with `TH/origin_standin.py`; the six test files;
`X/test_e2e_smoke__origin_refusals.py`, `X/test_team_sync__origin_refusals.py`. Shipped: about
17 KB (`RF` 14, as `FR/settle.py`; `RO` 2; hunks 1).

**Extended.** Named hunks for `paths.txt`. **(c)** is a changed statement of story-path code; the
rest adds.

| File | Hunk |
|---|---|
| `C/dispatch.py::main` | After `_needs_check(invocation, command)`: `from ..state import origin_refusal`; `origin_refusal.run_gate(invocation, command, args)` |
| `S/steps.py::store_step` | The keyword `origin=None`; first statement, the names `RF`'s: `if not admits(origin): raise StoreRefused(STORE_CODE, message(origin, store=True, **live_run(project, <step.run or "">)))`; the docstring's codes |
| `R/step_results.py::check` | After the `run` test, before `project = ctx.project`: `refusal = _origin_refusal(ctx, step)`; `if refusal is not None: return [refusal]`. New `_origin_refusal` (3.4) |
| `R/step_results.py::_store` | **(c)** the `store_step(...)` call gains `origin=getattr(ctx, "origin", None)` |
| `S/preconditions.py::check` | The keyword `origin=LEFT_OUT` (a new constant, `object()`); after the `hooks_alive` branch: `if origin is not LEFT_OUT: rows.append(RF.survey_row(origin, workflow=workflow, subject=subject))` |
| `FR/steps.py::survey_preconditions` | **(c)** the `check(...)` call gains `origin=(ctx.marker or {}).get("origin")` |
| `T/conftest.py` | One autouse fixture: `monkeypatch.setitem(steps.store_step.__kwdefaults__, "origin", CM.shipped())` (D6) |
| `U/story_ready.py::write_caller`, `U/gate_project.py::_write_caller`, `U/state_fixtures.py::caller_marker` | Form F1: the body becomes one call of `CM.write`, the same session, agent id and type. Closed builders: Q1 |
| `TH/rule_projects.py` | Added: `shipped_run`, `improvised_run` (`live_run`, then `OS.session`; values gain `session`, `agent`, `transcript`), each a row of `CASE_PROJECTS`. Q1 |
| `TH/cases/step-results.toml` | Each case with a step identity: `project = "shipped-run"`, `set` gains `session_id`, `agent_id`, `transcript_path`. Two cases added, `launcher = true`: a step of an improvised run (`improvised-run`: block, `not_shipped_run`); the same result from a run judged shipped (stored) |
| `TH/test_step_results.py::call` | Form F3: `entries=(OS.SHIPPED_ROW, ROW)` |
| Every other test the first full run shows refused with `[origin/` or `not_shipped_run` | F1 (a hand-written marker writer calls `CM.write`), F3, or F4 (a payload sent through the whole registry gains `**OS.session(...)`). Likely: `U/test_registers_spikes_{seam,support}.py`, `U/test_jobs_rest_cli.py`, `TH/test_{spike_bounds_support,rules_order_results,status_clear}.py`, three files of `X/`. The return lists each |

The (c) statements are held by `U/test_story_ready.py`, `U/test_survey_plan_frame.py` and the test
functions of `TH/test_step_results.py`, passing at the base and unchanged (only `call` gains the
row); the added ones by `U/test_{preconditions,dispatch,state_steps}.py`, unchanged. After this
unit, second: `hub-state` in `S/preconditions.py`, `FR/steps.py`; `hub-gates` (5) in
`U/test_jobs_rest_cli.py`.

**Generated.** None. **Spec files.**
`SP/topics/script-origin-routes.md`: a row "A run going when the session is cleared with `/clear`:
`session_cleared`, the run is not carried (items 68, 106)"; case 3 gains "a refused step result
also leaves the runner's own `rule.block` line"; the survey's `error`, as 3.2. Other packages'
files: OR-1 to OR-6 (section 6).

**Not touched.** `S/survey.py`, `FR/__init__.py`, `H/`, `GG`, `E/`, `U/e2e_scripted.py` (D6
serves its four calls), `tools/`. **Test support.** `CM` over `hooks.caller.write_marker`; `OS`
over `TH/runner_helpers.py`; the projects of `U/{story_ready,gate_project,survey_plan_project}.py`;
one path with a space and `é`.

## 3. Interfaces provided

**3.1 `RF`** (`__all__ = []`; standard library only at import; other imports inside functions).

```python
EVENT_REFUSED = "origin.refused"; STORE_CODE = "not_shipped_run"; UNJUDGED = "unjudged"
LEAD_CHARS = 560
STATE_CODES: dict[str, str]            # each of OR.STATES -> its code
CODES: dict[str, tuple[str, str]]      # code -> (told, do); not_shipped excepted
WORDINGS: dict[str, tuple[str, str]]   # file | changed | install | inline -> (told, do)
ALL_CODES: tuple[str, ...]             # every code an event may carry: CODES' keys, not_shipped
def admits(origin) -> bool             # a dict whose "state" == "shipped"; nothing else
def code_of(origin) -> str
def start_line(workflow="", subject="") -> str
def parts(origin, *, workflow="", subject="", store=False) -> tuple[str, str]
def message(origin, *, workflow="", subject="", store=False) -> str   # the two parts, one space
def lead(origin, *, workflow="", subject="") -> str   # 3.2
def do_of(code, *, workflow="", subject="", wording="") -> str
def live_run(project, run_id) -> dict  # {workflow, subject}; both "" unless the run is live
def event_fields(check, origin, *, run="", workflow="", command="", step="") -> dict
def log_refusal(root, session_id, fields, *, agent_type="") -> None
def survey_row(origin, *, workflow, subject) -> dict   # {name: "shipped_script", met, detail}
def given_flags(command, tokens, args) -> tuple[str, ...]
def run_gate(inv, command, args) -> None
```

`code_of`, in order:

| `origin` | Code |
|---|---|
| `None`, no dict, no string `state` | `unjudged` |
| `no_saved_copy` with `scriptPath` among `keys` | `not_shipped` (`code_if_file`) |
| A key of `STATE_CODES` | `several_ties`, `launch_conflict`, `no_saved_copy`, `sources_differ`: `records_disagree`; `no_launch_record`: `launch_not_seen`; the rest their own name |
| Any other state | `unreadable` |
| `shipped` | `ValueError`, the one exception that leaves `code_of`, `parts`, `message` |

**3.2 The message.** `parts` returns `(why, instead)`. `why` is `[origin/<code>] <told>`.
`instead` is the code's `do` with each "the start line" replaced by `start_line(...)` less its full
stop, in the case of the phrase's first letter; then part 3 of the table's head, verbatim, with "Do
not return this result again." when `store`; then `More: docs/troubleshooting.md, under
origin/<code>.` The start line is "Start it by its command: /vsdd-factory:<workflow> <subject>, or
call the Workflow tool with the name vsdd-factory:<workflow> and no script or scriptPath." when
`workflow` matches `WM.NAME_RE` and `subject` is empty or matches
`[A-Za-z0-9][A-Za-z0-9._-]{0,63}`; else "Start the factory workflow by its command: vsdd status
gives the next one." "(<tested>)" becomes `doctor.checks_origin.TESTED_THROUGH`, or goes with its
space when that is `""`. For `not_shipped` the wording is `file` when `scriptPath` is among `keys`;
for `name` among `keys` and the verdict's `name` `vsdd-factory:<n>`, `changed` when
`WM.script_state(PLUGIN_ROOT, <n>, WM.read(PLUGIN_ROOT))` is `matches`, `install` otherwise and on
any fault; else `inline`.
`do_of` is what `origin-report` prints: the filled `do`, as `parts(...)[1]` begins; `not_shipped`
with no `wording` gives `inline`'s (`RS` P2). `lead` puts that `do` before `told`: this row's text in the
survey's `error` (`RS` P4); its `detail` stays `message(...)`. Each remedy is run as the refused
caller: a launch of the
plugin's `story.js` by name through the real recorder, then the refused command from a step of that
run (`rn::remedy_start`); `cd x && vsdd gate red ...` refused, the command alone admitted
(`::remedy_alone`); `vsdd status` gives a next command, `vsdd doctor` its `origin.install` lines
(`::remedy_tools`).

**3.3 The refusals.** One event each, by `event_fields`: always `check`, `code`, `run`, and
`command` (the words) or `step` (the name); `state` only when a verdict came; `workflow` only when
the start line names one. `run` is the factory run the call names, `""` when no safe segment (D4).

| Place | Path | Result |
|---|---|---|
| `RO.judge`, after `usage`; the names are the frame's workflow and `--subject` as typed | Shipped | Returns; `survey_marker` reads the cached marker; `check` lists the row met |
| | Not admitted, or no marker | `preconditions` holds the rows `project_ready`, `hooks_alive`, `shipped_script` of `check(root, workflow, hooks_alive=<marker found>, origin=origin, row_names=())`; `next` is `{kind: "workflow", command: <workflow>, args}`, `args` the `subject` and, when it fits the subject's pattern, the `--repo` given (`RS` P3); the event (`open`); `Stop` naming each unmet row, this one by `lead(...)`; `ok` false, exit 1, the 20 keys |
| | `caller` raises `StoreCorrupt` | As today: path H, exit 1, nothing written |
| `run_gate` | The words are `survey`; or `args` has no attribute `run` and the words begin no entry of `OR.RUN_COMMANDS`; or `OR.is_run_command(call)` is false | Returns. In the first two cases no module of `vsdd.rules` is imported |
| | A run command, `admits` | Returns; the command runs |
| | A run command, not admitted; no marker; no root; a corrupt marker | The event (`run`; none without an events directory), then `Refuse(message(...))`, the names those of `live_run(inv.root, args.run)`: exit 2, `vsdd <words>: <message>`, with `--json` the command's failure object |
| | `is_run_command` raises | The dispatcher's crash path: exit 2, nothing ran |
| `store_step` | Not admitted, `None` included | `StoreRefused("not_shipped_run", message)`; nothing written, no event |
| `step_results.check` | Identity, admitted | As before, the verdict passed on |
| | Identity, not admitted | `[Block(STORE_CODE, why, instead)]`, the event (`store`), no marker file, no record |

`call` is `GG.ToolCall(command.words, given_flags(...), "", False)`. `given_flags` parses the
tokens after the words (`inv.argv` less `-C <dir>` and the words) with a second parser, built as
`main` builds the first, after `set_defaults(**{dest: argparse.SUPPRESS for dest in vars(args)})`;
a flag is `--<dest>` with `-` for `_`, for each dest whose value is not `SUPPRESS`. A raw command
gives its `--` tokens before a lone `--`. If the second parse fails, every dest counts as given.

**3.4 `_origin_refusal(ctx, step)`** in `R/step_results.py`: `None` when `admits(getattr(ctx,
"origin", None))`; else, with the names of `live_run(ctx.project, step["run"])`, it logs through
`ctx.log(EVENT_REFUSED, "warn", **fields)` and returns the block.

**3.5 Test support.** `CM.shipped(run="wf_test") -> dict` (the six keys, `state` shipped);
`CM.verdict(state, **keys)`; `CM.write(root, *, session_id, agent_id="", agent_type="", cwd=None,
origin=<shipped>) -> key` (`origin=None` writes none). `OS.session(tmp, root, *, shipped=True,
keys=("name",), session_id, agent_id, run) -> {session_id, agent_id, transcript_path}`: the launch
goes through the real recorder with the text of the plugin's `story.js` (edited when not
`shipped`); the step's transcript lies in the run directory; the saved copy unless `scriptPath` is
a key. `OS.SHIPPED_ROW`: a recorder row whose module (`TH/origin_standin.py`) sets
`ctx.origin = CM.shipped()`. A unit stacked on this one takes its markers from `CM`, is held by
`rn::light`, `lk::switches` and D6, and gives a hook-runner test that sends a step identity
`OS.SHIPPED_ROW` in its entries and `**OS.session(...)` in its payload (`ORDER.md` 1.2).

**Changed promises.** `store_step`: one product caller (`_store`); 48 test calls in 21 files,
served by D6. `check`: `survey_preconditions`; `route.py` passes none. Every run command now needs
a shipped marker, from `CM`.

## 4. Interfaces needed

**At the base** (opened). `dispatch.{main, Refuse, Command, Invocation, commands}`;
`callers.caller` (answers once, cached by root and key); `preconditions.check`;
`FR.{Row, Stop, Ctx, rows_after, SURVEY_STEPS}`, `FR/steps.py::{survey_marker,
survey_preconditions}`; `steps.store_step`, `store.StoreRefused`; `runs.run_read`;
`step_results.{check, _store, _block}`; `Ctx.log`, `Block`, `RuleEntry.module`; `GG.{ToolCall,
longest_entry, carries}`; `WM.{read, script_state, NAME_RE, ManifestUnreadable}`;
`checks_origin.TESTED_THROUGH`; `events.{EventLog, events_dir_for, TERMINAL_SESSION}`;
`caller.{PLUGIN_ROOT, write_marker}`.

**Promises** (After; corrected at the cut). `origin-verdict`: `Ctx.origin`; `caller()["origin"]`,
`None` or the six keys; `OR.{STATES, RUN_COMMANDS, is_run_command(call)}`; the row `script-origin`;
`TH/payloads/PostToolUse/origin-verdict-workflow.json`; needed beyond its plan: importing
`vsdd.hooks.origin` imports no module of `vsdd.rules` (else every command pays F2, a finding for
P4). `survey-build`: `survey story` runs the frame's steps, so rows after `usage` run for it.

**Seams.** Same wave, `e2e-smoke` (`../ORDER.md` 6): a session it starts
gets no `--no-session-persistence` and no `CLAUDE_CODE_SKIP_PROMPT_HISTORY=1`; the driver removes a
probe's session records once it is judged; probes 7 and 10 start `story` by name on the story-ready
fixture; probe 8 is unchanged. `X/test_e2e_smoke__origin_refusals.py` parses every `*.py` under `E/`
and fails on a string constant equal to the flag; it skips until `E/` holds a smoke runner.
`X/test_team_sync__origin_refusals.py`: with `[team] enabled`, against a bare remote,
R1's surveys leave the remote's refs and the state directory as they were; it skips until `FR` has
a row `team_sync`. `team-claims` holds the same of its claims:
`X/test_origin_refusals__team_claims.py`, its file.

**One home.** Read, never retyped: the run-command list and its function, the verdict's shape, the
workflow-name rule, the plugin's root, the rows of `check`. New shared names: those of 3.1 and 3.5,
`preconditions.LEFT_OUT`, the fixtures `shipped-run`, `improvised-run`. Ties (`ms::table_tie`):
`CODES`, `ALL_CODES`, `WORDINGS`, `STATE_CODES` and part 3 against `SP/tables/script-origin-codes.toml`;
`STATE_CODES` against `OR.STATES`.

**Facts about tools.** F1 to F3 (3.3's second parse; the 52 to 63 ms of importing `gate_guard`;
platform items): `ORDER.md` 9.9, moved unchanged.

## 5. Design decisions

- **D1.** The row is judged after `usage`: before `survey_marker`, `feature`'s request file and
  `team_sync`. Only `hub-state`'s `hub_usage` runs before it, refusing arguments alone (`RS` P3).
  `check` only lists the row.
- **D2.** On this refusal the listing holds the rows judged so far (`project_ready`, `hooks_alive`,
  `shipped_script`): under team use the others are judged on synced state. OR-2, OR-4.
- **D3.** The dispatcher decides from its own parse, never from the command's text: a token after
  `--` is no option. The hook reads words; both end in `OR.is_run_command`.
- **D4.** The event's `run` is the factory's run id, the one `vsdd status` shows. OR-1.
- **D5.** A refused step result leaves `origin.refused` beside the runner's own `rule.block`, and no
  `step.rejected`. The store's door writes no event: its one product caller has logged.
- **D6.** In the suite a `store_step` call that passes no verdict gets a shipped one, by one fixture
  that changes the keyword's default; the other way is a hunk at each of 48 calls, four in a fenced
  file. `st::door` and `st::fresh` hold the product's default against it; `lk::store_calls`
  holds that no product call leans on it.
- **D7.** An unknown state is told `unreadable`; the start line always holds both forms.

**5.1 Cannot measure; unexpected input.**

| Where | Input | Result | Test |
|---|---|---|---|
| `admits`, `code_of` | A string, a list, `{}`, `state` `Shipped`, a state of a newer runner | Refused: `unjudged` for the first three, then `unreadable` | `ms::codes` |
| `start_line` | A workflow or subject with a space, `é`, `/`, `*`, 70 characters | The second form; never echoed | `ms::start_line` |
| `live_run` | No run, an ended run, `../x`, a corrupt record | Both `""`; never raises | `rn::run_record` |
| Wording | The manifest unreadable, the script absent, `keys` no list | `install`; `inline` | `ms::wording` |
| `log_refusal` | No events directory; an unwritable one | The refusal stands | `rn::log_fault` |
| `run_gate` | No project; a key with no file; a marker with no `session_id` | `unjudged`, exit 2 | `rn::no_marker` |
| `step_results` | A context with no attribute `origin` | Blocked | `hs::old_core` |

The only broad `except`s: `live_run`, the wording, `given_flags`; each a row here or of 3.3.

**5.2 Kill points.** A refusal makes one append and no other write (`caller()` has consumed the
marker). A kill before it leaves a refusal with no event.

**5.3 Destructive actions.** None; `caller()` consumes the marker as before.

**5.4 Text read but not controlled.** All closed. (1) The call's arguments: a grant rests on them;
the grammar is argparse's own result (D3); the second checker is `rn::differential`'s. (2) The
verdict: exactly `state == "shipped"`; all else refuses. (3) The run record's names and (4) the
entry's `keys` and `name`: words only, by 3.2's patterns. Outside: a record a session forges, the
limit of `SP/topics/script-origin-limit.md`.

## 6. Findings

| Id | Parts | Outcome |
|---|---|---|
| `D36-8` | 1 the row, first; 2 three fields; 3 `unjudged`; 4 left out of "could run"; 5 `next` and the start line from the survey's arguments; 6 nothing written; 8 the function and its test: `op`, `ms`. 7 the table's header: OR-2 | `left-for-builder`, "Built here: 1 to 6, 8; remainder for S3: OR-2": `hub-state` writes it in this wave (`RS` 3) |
| `D36-9` | 1 the refusal; 2 `unjudged`, the terminal case; 3 no caller exempt; 4 the start line from the run record; 5 no worker judged; 6 the switch, missing-verdict and file cases; 7 the helper, the tests moved: `rn`, `lk`, `CM` | `fixed` |
| `D36-10` | 1 first in the rule; 2 the start line; 3 the keyword, `None` refused; 4 nothing written; 5 no identity passes; 6 no verdict in the record; 7 the two launcher cases; 8 one fixture: `hs`, `st`. The signature in `topics/state-api.md`: OR-3 | As `D36-8`, with S1 and OR-3 |
| `D36-18` | Nothing built: every line is in `E/` | `left-for-builder`, "Built here: nothing; remainder for E1 (`e2e-smoke`): 4 Seams" |
| `P9A-3b` | 1 the built text names `=1`; 2 `ms::switch_value` asserts `=1` and no "is set" | `fixed` |

Held by units still building; this wave's part, built here, goes in this unit's outcome file:
`D36-3` (the rule reads `Ctx.origin`: `hs`), `D36-7` (`origin.refused`), `D36-21` (the
dispatcher: `rn`), `D36-17` (before `team_sync`: D1, the cross test). `OV-6`: `session_cleared` in
`STATE_CODES` and `CODES` (`told`: `../wave-3/RESOLUTIONS-rules.md` "D5"; `do`:
`resumed_elsewhere`'s), `/clear` an allowed command in `ms::rules`.

Written here, in `extra-widen-origin-refusals.json`. **OR-1** (H1; the spec round, before the cut,
or `U/test_observe_event_types.py` fails): `"origin.refused" = "an acceptance call was refused
(extra: check, code, state, run, workflow, command or step)"`. **OR-2** (S3):
`tables/preconditions.toml`, the common precondition gains "and the call is a step of a run of a
shipped script"; `commands/survey.md`: D2. **OR-3** (S1): `store_step(project, result, agent_type,
head, *, agent_id="", origin=None)`, refusing `not_shipped_run`. **OR-4** (P4): O-OPEN: D2; O-RUN:
D3; O-STORE: D5; the codes table: D7, `lead`, the empty `<tested>`. **OR-5** (D2): a heading
`origin/<code>` for each of `RF.ALL_CODES`, held by a test that reads it. **OR-6** (E1): 4 Seams.

## 7. Tests

Own run: `ms`, `op`, `rn`, `st`, `hs`; `U/test_{story_ready,e2e_fixture,preconditions,dispatch,
state_steps}.py`; `TH/test_{step_results,ordinary_commands,rule_tables}.py`; `tests/lint` (`lk`).
6.4 of `../wave-3/ORDER.md` holds: an admitted case runs after its refused twin.

| Test | Proves | Break |
|---|---|---|
| `ms::rules` | The test the head of the codes table describes, each of its failures, over every state, wording and `unjudged`, with and without a workflow, `store` both ways; `/clear` is an allowed command | Print the verdict's `workflow` |
| `ms::codes`, `::wording`, `::start_line`, `::tested`, `::switch_value`, `::parts` | 3.1's table and 5.1 by hand: none, each state, `no_saved_copy` with and without `scriptPath`; the four wordings (`name` beside `scriptPath`: `file`; `other:x`: `inline`); both forms; `=1` | Map `no_saved_copy` first; echo the subject |
| `ms::table_tie`, `::fits` | 4's ties, read from the spec table. `RS` P4's bound over every code and wording, each manifest workflow and none, a 64-character subject, a marker and none | Drop `session_cleared`; lead with `told` |
| `op::shipped`, `::refused`, `::file_alike` | U1, R1 through `bin/vsdd`; the row stands after `hooks_alive`; 3.3's keys; the copy and the edited copy give one `detail`; no run, lock, request file | Judge in `survey_preconditions` |
| `op::could_run`, `::path_table` | `check` without `origin`: no row; every path of 3.3 against `survey.schema.json`; `next.args.repo` for `api`, not for `a b` | Default `origin=None` |
| `rn::shipped`, `::refused`, `::no_marker`, `::not_run` | U2, R2, U5, 5.1; exit codes; the failure object | Exempt a terminal; gate on `args.run` alone |
| `rn::examples` | By hand from O-RUN. Yes: `gate red S --run r`, `gate spec`, `gate plan`, `gate plan --story S --run r`, `idea register x`. No: `gate spec --only prd`, `gate plan --story S`, `status --fix`, `report debt`, `survey story` (O-OPEN's) | Ignore the longer entry |
| `rn::differential` | A second decision, from O-RUN's sentences, agrees over every registered command and generated arguments; where the dispatcher asks for a verdict, the hook's reading of the same words computed one | Read `--only` after `--` |
| `rn::dest_tie`, `::light` | For every registered command, each flag of `[callers]` and `--run` lands in the dest of its spelling; a fresh interpreter's `vsdd status` imports no `vsdd.rules` | `dest="run_id"`; import `GG` at the top |
| `rn::worker`, `::run_record`, `::log_fault`, `::flags_fault`, `::remedy_*` | U6, 5.1, 3.2; a second parse that fails still refuses | Judge in the worker; raise on a log fault |
| `st::door`, `::fresh`, `::no_origin_key` | With the default put back: no verdict and each state refuse, nothing written; shipped stores; a fresh interpreter's default is `None`; the record holds no `origin` | Default shipped |
| `hs::stored`, `::refused`, `::no_identity`, `::old_core`, `::order` | U3, R3, U4 through `run_hook` with the real rows; the block comes before a gate mismatch and an ungrounded finding; D5's events | Test after `_gate_blocks` |
| `lk::switches` | For each registered command that takes `--run` or is listed, each option its help names, set in turn against a marker that is not shipped: exit 2, the state directory unchanged; `survey`, for every frame: exit 1 or 2 | Skip the gate under `--force` |
| `lk::missing_verdict`, `::no_configuration` | The four readers refuse a call with none. The syntax trees from `run_gate`, `RO.judge`, `_origin_refusal`, `message` and the door, through `RF` and `RO`, hold no `environ`, `getenv`, `config` or `cfg`; the wording's two reads are exempt | Admit `None`; read `inv.config` |
| `lk::store_calls` | The syntax tree of every `*.py` under `P/py/`: each call of `store_step` passes `origin=`, and one exists | A product call without it |
| The two cross tests | 4 | The flag passed; the row after `marker` |

Environment: the template's list. No test pins a count.

## 8. Order of work, and the return

**Before the cut.** On the stack: `origin-verdict`, `survey-build`, `rules-order`. OR-1 in the
spec.

**Steps.** `CM`, `OS`, the fixture; `RF` with `ms`; the store and the rule with `st`, `hs` and the
table; `check`, `RO` with `op`; the dispatcher with `rn`; the three builders; one full run to list
the refused tests, then their forms; `lk`, the cross tests, the spec row, the findings. Then the own
run, `tools/check.py static`, the full run with `--ignore-glob='tests/cross/*'`, `ruff check
--no-cache`. Before it lands, the real story run from the worktree logs no `origin.refused`.

**Return.** The template's seven items; each test moved, with its form; `TH/test_latency.py`'s
median; what `rn::light` measured.

**Open questions.** None. Granted (`ORDER.md` 1.2): Q1; Q2 by form (F1, F3, F4 alone; the files
returned; a change of another form named, not made); Q3, on `lk::store_calls`.
