# Unit plan: `origin-verdict` (wave 3, package P4)

Brief `rewrite/spec/packages/P4.md`. Spec (`SP` = `rewrite/spec`): `rules/script-origin.md`,
`records/workflow-launch.md`, `schemas/workflow-launch.schema.json`,
`tables/script-origin-{checks,codes}.toml`. **Base:** trunk `8e1bbf81`, read for every file of 4 "At
the base". Planned against promises, not code, for `gate-guard` (`../wave-1/gate-guard.md` 3.2),
`hook-core`, `origin-manifest` (`../wave-2/<key>.md`, 3.6 and 3.1) and `config-set`. Paths as
`../ORDER.md`; `OR`, `LN` =
`H/{origin,launches}.py`; `SO` = `R/script_origin.py`; `GG` = `vsdd.rules.gate_guard`; `WM` =
`vsdd.hooks.workflow_manifest`; `PR6`, `PR7` = `rewrite/spike/probes-round-{6,7}`. Tests: `J`, `RC`,
`RN`, `CS`, `DF` = `TH/test_origin_verdict_{judge,recorder,runner,cases,differential}.py`; `LA`, `CA` =
`U/test_origin_verdict_{launches,callers}.py`; `LW`, `LR` = `T/lint/test_origin_verdict_{wire,run_commands}.py`;
`J::x` is `test_x` there. `RES` = `RESOLUTIONS-rules.md`.

## 1. Scope

**1.1 Built.** All of P4, as its brief lists it under "Delivers", and the verdict half of `PR7-3` (D5).

**1.2 Already there.** Nothing of P4: `EVENTS` has seven rows, `caller()` answers four keys, and
`registry.select` gives rules in table order.

**1.3 Left out, and to whom.** The three refusals, `origin.refused`, the message and the
state-to-code map: `origin-refusals` (4); meanwhile nothing refuses on the verdict, and a call the
rule did not judge carries none (`RN::no_verdict`). O-REPORT, the probe, Linux,
`TESTED_THROUGH`: `origin-report` (4), `origin-proof` (5); `LN.read` is their reader.

**1.4 Ordinary use.**

| # | Must work | Test |
|---|---|---|
| U1 | A shipped workflow started by name: one line with its name, `workflow.launched`, nothing printed | `RC::launcher_named` |
| U2 | A person's inline or `scriptPath` workflow, a resume: recorded, never stopped | `RC::fixture_lines` |
| U3 | A clerk step of a shipped run (`P/agents/clerk.md`), each the whole command: `vsdd survey story --subject S-1 --json`, `vsdd gate red S-1 --run r-1 --json`: the marker's `origin.state` is `shipped`, and `caller()` returns it | `RN::marker_origin`, `CA::reader` |
| U4 | A step returns a result with a step identity: `ctx.origin` is set before `step-results` runs | `RN::order` |
| U5 | Any other call (`vsdd status`, `vsdd gate spec --only prd`, `git status`): not judged. The corpus: an entry with `--run` is judged; none waits | `RN::not_judged`, `::corpus` |
| U6 | A session ends: dead sessions' old launch files go, a live session's stays | `LA::life` |

Refused: R1, each row of "Each way, and what it meets"
(`SP/topics/script-origin-routes.md`), by its state (`CS::routes`); R2, a run that survived
`/clear` (`J::cleared`); R3, a `[hooks.rules.script-origin]` table (`LW::loader`); R4, a tool
call that writes under `launches/` (`RN::record_guarded`).

**The corpus.** The unit reads a plain `vsdd` call's words through `GG`'s reader and blocks nothing:
no entry is blocked or added; `RN::corpus` runs each with the row.

## 2. Files

**New.** `OR`, `LN`, `SO`. `P/schemas/workflow-launch.schema.json` (the spec's, with D5's third
shape) with fixtures in `U/fixtures/schemas/workflow-launch/`, and two for `caller-marker`.
`TH/cases/script-origin.toml` (D3). `TH/payloads/PostToolUse/origin-verdict-workflow.json`
(`PR6/leg-A/A.jsonl-part1.jsonl` line 3), `SessionStart/origin-verdict-clear.json`
(`PR7/leg-A/clear5-part2.jsonl` line 8). `U/fixtures/origin/<leg>/` for legs A, B, C, E2, E3b of
`PR6`: `payloads.jsonl` (the `payload` of its `Workflow` `PostToolUse` and step `PreToolUse` lines),
`folder.json` (its session folder's paths, `probe.lists`), `scripts/*.js` (`<leg>/platform/`), with
paths as `{folder}` and `{project}`, session ids `00000000-0000-4000-8000-00000000000<n>`, `p6:` as
`vsdd-factory:`, and nothing of `/Users/`, `.claude/projects` or `.factory/`. `U/origin_sessions.py`
(`build(tmp, leg)`, `record`, `step_payload`). The nine test files; `X/test_config_set__origin_verdict.py`.

**Extended.** Named hunks for `paths.txt`; **(c)** marks a changed statement of story-path code.
Nothing is renamed, moved or reformatted.

| File | Hunk |
|---|---|
| `H/registry.py`, hook core | **(c)** `EVENTS` gains `EventSpec("PostToolUse", "notify", "^Workflow$", 5, 1.0)` after the `PreToolUse` row, its comment "eight": outside the row markers, no additive line |
| `H/registry.py`, rule rows | 3.3's row, inserted directly above the `step-results` row (D2) |
| `H/model.py` | `EVENT_WORKFLOW_LAUNCHED = "workflow.launched"`, `EVENT_WORKFLOW_LAUNCH_UNREAD = "workflow.launch_unread"`; **(c)** both in `__all__`; added in `Ctx.__init__`: `self.origin: dict | None = None` |
| `H/caller.py` | In `write_marker`, after `marker = {...}`: `origin = getattr(ctx, "origin", None)`, then `if origin is not None: marker["origin"] = origin`. A stand-in context of four fields stays valid (`U/state_fixtures.py::caller_marker`) |
| `S/callers.py` | `_origin_of(marker)`; in `caller`, after `answer = {...}`: `answer["origin"] = _origin_of(marker)` |
| `V/config.py` | `"script-origin"` in `_LOCKED_HOOK_RULES`; D7's branch, first after the `isinstance(table, dict)` test of the rule loop |
| `R/lifecycle_log.py` | `_prune_launches(ctx) -> list[str]`; in `_end_of_session`, before `ctx.log`: `fields["launches_pruned"] = len(_prune_launches(ctx))` |
| `P/schemas/caller-marker.schema.json` | The optional property `origin` (3.4) |
| `T/lint/test_hooks_wiring.py` | `"PostToolUse": 1.0` in `expected` of `test_shape`; the two modules in `test_all_names_exist` |

The (c) statements are held by `T/lint/test_hooks_wiring.py::test_current_and_drift` and
`TH/test_{runner,ctx,caller}.py`, passing at the base and unchanged. One existing test changes:
`U/test_state_callers.py::test_caller` expects `"origin": None` (`D36-4` names it).

**Generated.** `P/hooks/hooks.json`, by `tools/build.py`.

**Spec files.** `rules/script-origin.md`: "Runs on" and the row gain `SessionStart` (D5); D1; the
procedure gains `session_cleared` and the unsafe id; "Cases": D3, and "or through `vsdd hooks
selftest`" goes (it runs gates only). `records/workflow-launch.md`: the third shape; D6; a line
failing the schema makes the verdict `unreadable`; 5.3. `schemas/workflow-launch.schema.json`: the
third member. `tables/script-origin-checks.toml`: O-LAUNCH, the `began` line; O-VERDICT, D9; O-RUN,
the list's home and D8; O-LOCK, "the table itself". `tables/script-origin-codes.toml`:
`[state.session_cleared]` after `direct_dispatch`, and its code (D5).

**Not touched.** `H/{main,emit}.py`, `R/{step_results,gate_guard}.py`, `C/dispatch.py`, the shared
case loaders. **Test support.** `TH/runner_helpers.py`, with `U/origin_sessions.py` on top.

## 3. Interfaces provided

**3.1 `LN`:** `<root>/.factory/local/hooks/launches/<session id>.jsonl`.

```python
MAX_BYTES = 1048576; REFRESH_SECONDS = 3600; MIN_KEEP_DAYS = 1
class LaunchesUnreadable(Exception)   # .reason: unsafe_id | too_large | malformed
def path(root, session_id) -> Path
def stamp() -> str                    # the event log's millisecond form
def append(root, session_id, line: dict) -> None
def read(root, session_id) -> list[dict]
def refresh(root, session_id, *, now=None) -> bool
def prune(root, *, keep: str, days: int, now=None) -> list[str]
```

| Call | Path | Result |
|---|---|---|
| Each | `session_id` fails `store.safe_segment` | `LaunchesUnreadable("unsafe_id")` |
| `append` | The line fails the shipped schema, its digest is not 64 lower-case hex digits, or it is 4096 bytes or more; else | `malformed`, nothing written; one `os.write` with `O_APPEND` |
| `read` | No file; over `MAX_BYTES`; a line not UTF-8, no JSON object or failing the schema | `[]`; `too_large`; `malformed` |
| `refresh`, `prune` | Older than `REFRESH_SECONDS`; 5.3 | `os.utime`, `True`, else `False`; the names deleted. Neither raises |

**3.2 `OR`.**

```python
SHIPPED = "shipped"
STATES = ("main_session", "platform_unrecognised", "direct_dispatch", "session_cleared", "several_ties",
          "no_launch_record", "resumed_elsewhere", "launch_conflict", "no_reference", "not_shipped",
          "no_saved_copy", "sources_differ", "unreadable")
RUN_COMMANDS = ("survey", "gate spec", "gate plan", "idea register", "discover collect", "repos split")
WAIT_SECONDS = 1.0; WAIT_STEP = 0.05
def step_identity(tool_input) -> dict | None   # its `step` object with a non-empty string `run`
def is_run_command(call) -> bool               # a GG.ToolCall; D4
def is_acceptance_call(ctx) -> bool
def launch_line(payload, manifest, *, ts) -> tuple[dict, str]   # the line; "" | run | script | both
def verdict(state, run="", first=None) -> dict
def judge(payload, root, *, wait=WAIT_SECONDS, sleep=time.sleep) -> dict
```

`judge` never raises; every path returns `verdict(...)`, `{state, run, workflow, digest, keys, name}`:
`run` is `""` until one tie is found, the other four `""`, `""`, `[]`, `""` until the run's first
entry is read, then that entry's. The rows are `OR.CHECKS`, in order:

| # | When | `state` |
|---|---|---|
| 1 | No `agent_id` | `main_session` |
| 2 | `session_id` or `transcript_path` no string; an id no safe segment; the path not absolute or not `.jsonl` | `platform_unrecognised` |
| 3 | No tie; `subagents/` lists `agent-<agent_id>.jsonl` | `direct_dispatch` |
| 4, 5 | No tie (the folder absent or unlistable included): the record holds a `began` line; else | `session_cleared`; `platform_unrecognised` |
| 6 | More than one tie | `several_ties` |
| 7 to 9 | No entry for the run after the wait: an `unread` line; else a `began` line; else | `platform_unrecognised`; `session_cleared`; `no_launch_record` |
| 10, 11 | The first entry is a resume; a later one is none, or two digests | `resumed_elsewhere`; `launch_conflict` |
| 12, 13 | The first entry's `manifest` is `unreadable`; its `workflow` is `""` | `no_reference`; `not_shipped` |
| 14 | Not exactly one name `*-<run>.js` in `workflows/scripts/` | `no_saved_copy` |
| 15 | The copy's size is not the entry's `bytes` (it is not read then), or its digest differs | `sources_differ` |
| 16 | None of them | `shipped` |
| - | Any exception | `unreadable`, the other keys empty |

Names are compared with what `os.listdir` returns, never by `exists` (F2). After its first read of a
record `judge` calls `LN.refresh`. `launch_line` is pure: the record's fields, `digest` and `bytes`
from `WM.text_digest`, `workflow` from `manifest.name_of(digest)` (`manifest` `None`: unreadable),
`name` cut to 200 characters, `keys` to 32 names of 64.

**3.3 The rule.** `SO.check(ctx, cfg)` returns `None`, prints nothing, exits 0 on every path and never
reads `cfg`. Its row is the spec's (`SP/rules/script-origin.md`) with `("SessionStart", ())` added to
`on`. `SO` imports `OR`, `LN`, `GG` and `WM` where it uses them: a `Bash` call that is no `vsdd`
call returns after `caller.is_vsdd_call` (`RN::lazy`).

| Event | Path | Written | Logged |
|---|---|---|---|
| `PostToolUse` | A launch (`WM.read(caller.PLUGIN_ROOT)` raising `ManifestUnreadable`: `manifest: "unreadable"`) | The line | `workflow.launched`, info: `run`, `workflow`, `resume`, `keys` |
| | No `runId`, no `script` text, neither | The `unread` line | `workflow.launch_unread`, warn: `reason` |
| | `append` raises `LaunchesUnreadable` or `OSError` | Nothing | The same, `reason: "write"` |
| `SessionStart` | `source` is `clear`; a fault there | The `began` line; nothing | None; `launch_unread`, `write` |
| `PreToolUse` | `is_acceptance_call(ctx)`; any other call | `ctx.origin = judge(ctx.raw, ctx.root)`; nothing, no wait | None |
| Any | Another fault | Nothing | `rule.error`, by the runner |

**3.4 The verdict's way out.** `Ctx.origin` is `None` or 3.2's object; `SO` alone sets it. The marker
holds `origin` exactly when it is not `None`; the schema's property is a closed object of the six
keys, all required, `state` an `enum` of `STATES` and `shipped`; `v` stays 1. `callers.caller()` answers
its four keys and `origin`: the marker's object when it is a `dict` of exactly those keys, `keys` a
list of strings, the rest strings; else `None`.

**Changed promises.** `caller()` gains a key; its six callers at the base (`D/cmd_story_deliver.py`,
`G/{cmd_env,cmd_gate_story}.py`, `S/{cmd_lock,cmd_spike,survey}.py`) read keys by name. `session.end`
gains `launches_pruned`.

**To others.** `origin-refusals`: `caller()["origin"]`, `ctx.origin`, `STATES`, `is_run_command`,
`step_identity`; `origin-report`: `LN.read`. A unit registering a `pipeline` or `measure` command
with no `--run` puts it in `RUN_COMMANDS` or the lint's `ACCEPTS_NOTHING`, or `LR` fails.

## 4. Interfaces needed

**At the base** (opened). `registry.{EVENTS, RULES, select, wiring}`; `Ctx.{raw, root, event,
tool_input, command, log}`; `caller.{is_vsdd_call, write_marker}`; `callers.caller`;
`store.{safe_segment, schema_of}`; `policy.tables().walls["callers"]`; `dispatch.commands()`;
`config.loads`; `lifecycle_log._end_of_session`.

**Promises of earlier waves** (After; corrected at the cut for what was built). `gate-guard`: `tool_call(segment) -> ToolCall | None`, `carries(call, flag)`, `longest_entry(call,
entries) -> str | None`, the block `runner_write` under `hooks_dir`. `hook-core`: `caller.PLUGIN_ROOT`.
`origin-manifest`: `WM.read(plugin_root) -> Manifest` raising `ManifestUnreadable`,
`Manifest.name_of(digest) -> str`, `WM.text_digest(text) -> (sha256, bytes)`, `digest_of`, `render`,
`install_report`'s `wire` line. `rules-order`: `sr.check` keeps identity first.
`config-set`: `config set` refuses a key whose rule has a hook problem. **Same wave:** nothing
called; `V/config.py` is also changed by `flags-plan` (`leaf`) and `prelude` (H7), in other
statements.

**Seams,** through real code: the runner and the launcher; `WM` (`RC::fixture_lines`); `GG` and
`write-scopes` (`RN::record_guarded`); `step_results.check` (`RN::identity_tie`);
`lifecycle-log` (`LA::life`).

**One home.** Read, never retyped: the segment rule, `[callers]`, the manifest's reader and digests,
the plain call, the plugin's root. New shared names: those of 3.1 and 3.2, the two event constants,
`ACCEPTS_NOTHING` (`LR`). Ties: the marker schema's `enum` to `STATES`; `step_identity` to
`step_results.check`. `LN.stamp` is a fourth private copy of the millisecond stamp (OV-5).

**Facts about tools.**
- F1. `mktemp -d`, Python 3.11.7, Darwin: eight processes each appended 400 lines of 3 KB by one
  `os.write` with `O_APPEND`; the reader printed `lines 3200 bad 0`.
- F2. There too, beside `Agent-AB.jsonl`: `os.path.exists("agent-ab.jsonl")` is `True`, and
  `os.listdir` has no such name.
- F3. Platform items 56, 57, 59, 61 to 65, 94; 68: `SessionStart` (`source: "clear"`, the new id)
  came 0.15 s after `SessionEnd`, the in-flight step's next call 13.5 s later
  (`PR7/leg-A/clear5-part2.jsonl` lines 7, 8; `part3` line 2).

## 5. Design decisions

- **D1.** `LN` the record, `OR` the list and the judgement, `SO` `check` alone. The verdict is one
  loop over `OR.CHECKS`, rows of a state and a predicate: a fix adds a row.
- **D2.** The row stands directly above `step-results`: `PreToolUse` rules run in table order,
  so here alone order carries meaning (`SP/topics/rule-model.md`). `LW::row` and `RN::order`
  hold it, after a sync too; OV-4.
- **D3.** The case file holds `[[verdict]]` and `[[launch]]` tables, run by `CS`, and no `[[case]]`:
  the shared loaders read `expect.outcome`, which this rule has not.
- **D4.** An acceptance call. `Bash`: `caller.is_vsdd_call(ctx.command)`, and for `call =
  GG.tool_call(segment)`: `GG.carries(call, "--run")`, or `GG.longest_entry(call, RUN_COMMANDS)` exists
  and no matching entry of a `[callers]` group is longer. `StructuredOutput`: `step_identity`. In
  doubt it does not judge, and the reader refuses `unjudged`.
- **D5.** `/clear` (D39, answer 18): the run is not carried. On `SessionStart` with `source: "clear"`
  the rule appends `{"v", "ts", "session_id", "began": "clear"}`; rows 4 and 8 answer
  `session_cleared`, a code of its own; `told` is `RES`'s sentence ("D5"), `do` as
  `resumed_elsewhere`'s.
- **D6.** Ids and caps: rows 2 and 15, `MAX_BYTES`, `launch_line`'s cuts.
- **D7.** The loader reports the table itself, `"hooks.rules.script-origin: the rule is locked and
  takes no key (decision D36); remove the table"`, and loads nothing of it.
- **D8.** `RUN_COMMANDS` lives in `OR` (`GG` is another unit's file). A subcommand is of the group
  that holds its longest matching entry, as `gate-guard` decides.
- **D9.** The wait precedes every "no entry" answer, on a monotonic clock.

**5.1 Cannot measure; unexpected input.**

| Where | Input | Result | Test |
|---|---|---|---|
| `judge` | Row 2; an id `../x`, with a space, `é`, `*` | `platform_unrecognised` | `J::payload_rows` |
| | A record over its cap or with a foreign line; `OSError` on the copy; any other exception (the one broad `except`) | `unreadable` | `J::unreadable` |
| | The agent file in another case; two copies; a copy of another size | No tie; `no_saved_copy`; `sources_differ` | `J::names` |
| `launch_line` | `tool_response` no object; `runId`, `script` empty or no string; a lone surrogate; a `name` of 5,000 characters, 200 keys | The `unread` line; a digest; the caps | `RC::unread_rows` |
| `SO` | An unsafe session id, an unwritable directory; another fault of `WM.read`; a fault on `SessionStart` (broad `except`, logged) | No line, `launch_unread`; `rule.error`; the briefing unchanged | `RC::write_fault`, `RN::clear_note` |
| D4 | No command; an opaque call; `--json` before the words | Not judged | `RN::not_judged` |
| `caller()`; the loader | `origin` a string, a key missing or extra; the table empty or with any key | `None`; D7, nothing else reset | `CA::reader`, `LW::loader` |

**5.2 Kill points and shared state.** No operation makes two dependent writes: a line is one append
(F1), then its event. A kill before it leaves no line: the run's steps are `no_launch_record` and its
command starts again. No lock: writers only append; the prune reads a file's time again just before
it unlinks, and losing that race refuses a run.

**5.3 Destructive actions.** `prune` deletes a file only when the configuration loaded; `launches/`
resolves inside the resolved `<root>/.factory/local/`; the entry is a regular file, no link, named
`<safe segment>.jsonl`, the segment not `keep`; its time is older than `max(days, MIN_KEEP_DAYS)`
days. `LA::prune_proofs` fails each in turn.

**5.4 Text read but not controlled.** All closed. (1) A `vsdd` call's words: `GG`'s reader on a plain
call; only whether a verdict is computed rests on it. (2) The payload: row 2, all else
`platform_unrecognised` or an `unread` line. (3) The session folder: exact listed names. (4) The
launch record: a grant rests on it; its grammar is the schema's three shapes, all else
`unreadable`; `DF` is the second checker. Outside it: records a session forges, the limit of
`SP/topics/script-origin-limit.md` (`J::tamper`).

## 6. Findings

Outcome `left-for-builder` ("Built here: …; remainder for …") unless given.

| Id | Built here (test) | Remainder |
|---|---|---|
| `D36-1` | The `EVENTS` row, the wire, its matcher (`LW::wire`) | H1, B4b: OV-1 |
| `D36-2` | The row, the lock list, the loader, O-LOCK's half (`LW`); the meta-test unchanged | H1: OV-1 |
| `D36-3` | `Ctx.origin`; `None` when skipped or crashed; never raises (`RN::marker_origin`, `::no_verdict`, `J::unreadable`) | P2: `step-results` reads it. H1: OV-1 |
| `D36-4` | The schema, the writer, the reader, the two tests (`CA`, `RN`) | H1: the spec's schema copy, OV-1 |
| `D36-6` | The prune's three conditions, the refresh (`LA::life`, `J::refresh`) | S1: OV-2 |
| `D36-7` | The two `workflow` events (`RC`) | P2: `origin.refused`. H1: OV-1 |
| `D36-21` | The list, the one function in the hook, the lint (`LR`, `RN::not_judged`) | P2: the dispatcher. C2: OV-3 |
| `PR7-3` | Part 3, the verdict: D5 (`J::cleared`) | `fixed` if `status`' result records parts 1 and 2 built; else S2b: 1, 2 |
| `P9A-3b` (P4's) | Nothing; the table names `=1` already | P2: the assertion in its message test |

Written here, in `extra-widen-origin-verdict.json`. **OV-1** (H1, B4b; the spec pass, before the cut):
the text of `RES` ("OV-1"), for `tables/{event-types,events,rules}.toml`, the counts of rules and
events, `topics/rule-model.md` and the marker schema. **OV-2** (S1): `hooks.log_retention_days`
covers the launch records, never under one day. **OV-3** (C2): `tables/callers.toml` names
`RUN_COMMANDS`. **OV-4** (`lint-close`; the close, in `../SHARED-FILES.md`): rule rows are
unordered but this one; the sort keeps it by OV-1's `rules.toml` row. **OV-5** (`close-out`): one
home for the millisecond stamp. **OV-6** (P2): `/clear` is a command in the message test;
`session_cleared` in its map.

## 7. Tests

Own run: the nine files, `TH/test_{caller,ctx,runner}.py`, `T/lint/test_hooks_wiring.py`,
`U/test_{state_callers,schema_fixtures}.py`. Runner tests name the row in `entries=`.

| Test | Proves | Break |
|---|---|---|
| `J::path_table`, `::worked_examples` | 3.2's rows: the state, six keys, their types. By hand from the codes table's `when`: entries 0, 1, 2; the first a resume; the second none; two digests; copies 0, 1, 2; equal size, other bytes | `keys` absent for `main_session`; judge by the newest entry |
| `J::payload_rows`, `::unreadable`, `::names` | 5.1; `os.listdir` raising | Join an unchecked id; drop the `except`; use `exists` |
| `J::wait` | The entry appended at the sixth `sleep`: found; none: `no_launch_record` within 0.95 to 3 s; rows 1 to 6 never sleep | No loop |
| `J::refresh`, `::cost` | Two hours old: refreshed; 30 minutes: not; a failing `utime` changes no state. Twenty runs, twenty times: median under 20 ms | Refresh always; hash every copy |
| `J::cleared` | D5's rows; without the line, rows 5 and 9; a run launched after the clear is `shipped` | Read the line after the tie only |
| `J::tamper` | A copy overwritten, a forged later entry, both: refused; the record rewritten whole: `shipped`, the stated limit | Take the last entry |
| `RC::fixture_lines` | Each leg's `PostToolUse` payload gives its line, the manifest (`WM.render`) holding the text and not | Digest another field |
| `RC::unread_rows`, `::write_fault` | 5.1, 3.3's table, through `run_hook` | No `unread` line; raise |
| `RC::launcher_named` | U1 through `launch.sh hook notify`: `script` the text of `WF/story.js`, a path with a space and `é` | Drop the `PostToolUse` pair |
| `RN::marker_origin`, `::order` | U3, U4 through `run_hook`; the row's index is below `step-results`' | Drop the `if` in `write_marker`; move the row |
| `RN::no_verdict` | Quarantined, `judge` raising, `entries=()`: no `origin`, exit 0; with the rule the same call has one | Default `origin` to a `dict` |
| `RN::not_judged`, `::lazy` | A fresh interpreter's `SO.check` on `echo hi` imports no `vsdd.hooks.origin`. U5, D4 through `run_hook`. `sleep` uncalled: the "no" forms of `LR::examples`, `sh -c 'vsdd survey story'`, `vsdd survey story \| cat`. Judged: its "yes" forms, `-C d checkpoint --run r`, `--run=r`, `--ru r` | Match the first word only; import `OR` at the top of `SO` |
| `RN::corpus`, `::clear_note` | Each corpus entry with the row: exit 0, no `rule.error`. `clear`: the line; other sources: none; a fault: the briefing unchanged | Raise on an empty command; write for every source |
| `RN::record_guarded` | R4: an implementer's `Write` and `echo x >>` into `launches/` block (`gate-guard/runner_write`, `write-scopes`); elsewhere they pass | The record outside `hooks_dir` |
| `RN::identity_tie` | `step_identity(x) is None` exactly when `step_results.check` returns before reading `ctx.project` | Accept an empty `run` |
| `CS::states`, `::routes`, `::launch` | A `[[verdict]]` for `shipped`, each of `STATES` and each row of R1; the `[[launch]]` case through the launcher; a state with no table fails | Swap two rows of `CHECKS` |
| `DF::differential` | A second judge, from the procedure of `rules/script-origin.md` and the codes table, agrees on 1,500 generated sessions (seed 36) | Row 11 before row 10 |
| `LA::store_rows`, `::concurrent`, `::prune_proofs` | 3.1's table; eight processes, 200 appends each: 1,600 whole lines; 5.3, the file first deleted with the proofs holding | `read` skips a bad line; two writes; follow the link |
| `LA::life` | By hand from "Its life", through `run_hook` on `SessionEnd`: the ending session's file stays; key 30: 31 days goes, 29 stays; key 0: 23 hours stays, 25 goes; a record 40 days old, judged ten minutes ago, stays | Drop the floor |
| `CA::reader`, `::schema_tie`, `::stand_in` | 3.4, 5.1; the `enum` is `STATES` and `shipped`; a four-field stand-in gets no `origin` key | Return the raw value; drop a state; read `ctx.origin` |
| `LW::wire` | One `PostToolUse` wire in `hooks.json`: `^Workflow$`, the `notify` guard, timeout 5, no `onFailure`, no `async`; it fits no other atom; deadline 1.0; `WM.install_report` has no `wire` line | Matcher `Workflow\|Bash` |
| `LW::row`, `::loader` | The row, `relax_class` `locked`, the lock list; D7 through `config.loads` and the start notice, and no problem once the table is removed | `locked=False`; pass an empty table |
| `LW::no_configuration` | The syntax trees from `SO.check`, `judge`, `launch_line`, `is_acceptance_call` and `LN`, with each function of the three modules they call, hold no `environ`, `getenv`, `.env`, `cfg` or `.config`, and `judge`'s no name of `WM`; a fixture module is caught | `ctx.env.get` in `check` |
| `LR::groups` | Each registered command whose longest `[callers]` entry is in `pipeline` or `measure` takes `--run` or is in `RUN_COMMANDS` or `ACCEPTS_NOTHING` (`report debt`, `status --fix`); fixture tables fail it | Drop `discover collect` |
| `LR::examples` | By hand from O-RUN. Yes: `gate red S --run r`, `survey story`, `idea register x`, `gate plan`. No: `status`, `gate spec --only prd`, `gate plan --story S`, `status --fix`, `report debt`, `spike open` | Ignore the longer entry |
| `X/test_config_set__origin_verdict.py` | `vsdd config set hooks.rules.script-origin.strength advise`: refused, the file unchanged | D7's branch removed |

Environment: the template's list and `ORDER.md` 6.4. No test reads `rewrite/`.

## 8. Order of work, and the return

**Before the cut.** On the trunk: `gate-guard`, `config-set` (`V/config.py`), `hook-core`,
`rules-order`, `schemas`, `origin-manifest`. OV-1 in the spec: `observe`'s scan fails on
an undocumented event type, and `lint-close` sorts the rows by `tables/rules.toml`. Section 2's
hunks in `paths.txt`.

**Steps,** each with its tests: the schema, then `tools/build.py --check`; `LN`; the fixtures; `OR`;
the hunks of `H/` and `S/callers.py`, `SO` and the row, then `tools/build.py`; `V/config.py`,
`R/lifecycle_log.py`; the cross test; the spec files and findings. Then section 7's run,
`tools/check.py static`, the full run with `--ignore-glob='tests/cross/*'`, `ruff check --no-cache`.
Before it lands, the real story run from the worktree (`../ORCHESTRATION.md` 5.3) leaves one launch
line with `workflow: "story"` and no `rule.error` of the rule.

**Return.** The template's seven items; in the read-back a search of `rewrite/spec/` for "seven
events", "17 rules" and `selftest`; what was replaced in the fixtures; the median of
`TH/test_latency.py` with and without the row (`ORDER.md` 7).

**Open questions.** Q1 (probe P10-9, with `origin-proof`'s legs): does the `began` line always land
before the in-flight step's next call, also for a `/clear` between two steps? Yes: as planned. No:
that call is told `platform_unrecognised`; nothing is admitted either way. Q2 is settled at the
close and not asked: D39, answer 18, decides the behaviour; D5's state and code are how it is built.
