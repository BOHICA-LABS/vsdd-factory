# Unit plan: `hook-core` (wave 2)

Package **H1**, the rest of it. Brief `rewrite/spec/packages/H1.md`; spec files (`SP` =
`rewrite/spec`): section 2's. Code read: `widen/seam-1` above trunk `f8db295b`; no uncommitted file
is planned against. `session-rules` (wave 1) is a promise: `wave-1/session-rules.md`
3.4 to 3.7, `wave-1/ORDER.md` 6. Paths as `../ORDER.md`; `FP` = `H/fingerprint.py`. Tests:
`tf::x`, `tp::x`, `tx::x`, `tc::x` are `test_x` in
`TH/test_hook_core_{fingerprint,prompt,ctx,caller}.py`; `te::x` in `U/test_hook_core_events.py`.

## 1. Scope

**1.1 Built.** The configuration fingerprint: record, schema, comparison at every session start,
notice, `config.changed`. What units of the wave need of the core: the typed-command event
(`rules-order`), `Ctx.new_content` (`artifacts-rule`), a spike runner's ledger worktree
(`spike-bounds`), secret values masked in events (`rules-secrets`), `[team]`, `[flags]`,
`[coverage]`, `[perf]` fingerprinted. Homes for facts wave 1 left in copies. The `More:` line
only where its remedy works. H1's three findings.

**1.2 Already there.** The runner with four session-start notices (six with
`session-rules`); the event's row in `registry.EVENTS`. No fingerprint code; `Ctx.new_content`
raises; `caller.MARKER_SCHEMA` names an absent path.

**1.3 Left out, and to whom.**

| Item | Taker | Meanwhile |
|---|---|---|
| The `decisions` rule and row; `@method` grants | `rules-order` | No row names the event; `tp` uses fixture rows |
| `H/edits.py` | `artifacts-rule` | `ContextUnavailable`: `tx::new_content_absent` |
| The `own-worktree` class for 3.5's worktree; the reader of git's worktree pointers | `spike-bounds`, in `H/paths.py` | Classified as built |
| `session-briefing`; "event log not writable"; the rules with repeated `rule.error` (HC-3) | `status`; HC-3: `survey-story` | The core's notices stand |
| `[[repo]]`; `[evidence]`, `[project]` in the fingerprint | `hub-state` (4); the user (Q1) | Silent: `tf::examples` f |
| Each copy of a homed fact (3.6) becomes an import; `tmp_roots()` in `H/paths.py` (XF6) | `close-out` (6), HC-2 | A tie test per copy |

**1.4 Ordinary use.** No reading of shell text changes: seam 1's corpus test passes whole.

| # | Must work (source), or be refused | Test |
|---|---|---|
| 1 | A healthy project's session starts: first, again unchanged, after an edit outside the list, of a comment or of key order: nothing is said | `tf::silent`, `::examples` |
| 2 | A gate-bearing section is edited by a person or by code (`config set`, a pulled state branch); a session starts, resumes, clears or compacts: said once, logged | `tf::announced_once`, `::sources`, `::launcher` |
| 3 | `/vsdd-factory:decide <id> <choice>` typed (`SP/rules/decisions.md`): context or block | `tp::paths`, `::launcher` |
| 4 | `vsdd note 'café ☕ 中'`: non-ASCII inside quotes is marked. Refused: outside quotes, unmarked | `tc::code_points`, `::case_folding` |
| 5 | A blocked agent whose row grants `explain` reads `More:`; the holdout evaluator gets no such line | `tx::more_line` |
| 6 | A rule reads `ctx.new_content` for `Write`, `Edit`, `MultiEdit` | `tx::new_content` |
| 7 | A spike runner: `own_worktrees` is a tuple, with a named spike's worktree; others: `None` | `tx::own_worktrees` |
| 8 | A call whose text holds a secret variable's value, blocked or passed: no event holds it | `te::masked` |
| 9 | Refused. An unreadable fingerprint record: said, never silent | `tf::record_corrupt` |

## 2. Files

**New.** `FP`. `P/schemas/config-fingerprint.schema.json`, with a valid and two invalid fixtures (no
`sections`; a digest of 65 characters) in `U/fixtures/schemas/config-fingerprint/`. The five test
files. `TH/payloads/UserPromptExpansion/hook-core-decide.json`: the keys of the real payload in
`rewrite/spike/probes-round-7/leg-B/resume.jsonl`, `command_name` `vsdd-factory:decide`,
`command_args` `spec approve variant=B`. Cross tests, exact paths:
`X/test_{config_set,gate_guard,auto_allow,observe}__hook_core.py`.

**Extended.** Additions only; an existing statement that changes is marked **(c)**: each is
accepted in `wave-2/ORDER.md` 1, held by the tests named there, which pass unchanged.

| File | Added |
|---|---|
| `H/model.py` | `EVENT_CONFIG_CHANGED`; `Ctx.prompt_command`, `prompt_args`; `own_worktrees`, set in `Ctx.project_at`; the mask in `Ctx.log`; **(c)** the body of `Ctx.new_content` |
| `H/main.py` | `_fingerprint_notices`, called last in `_notices`; after `code = emit.finish(...)`: `if code == 0: _fingerprint_commit(ctx)`; **(c)** `events_dir_of = _events.events_dir_of` |
| `H/emit.py` | `block_lines(..., *, more=True, subject="")`; `_may_explain`, `_subject`; **(c)** the call in `finish` passes both; a branch for `UserPromptExpansion` in `context_target_fields` |
| `H/{caller,policy}.py` | The names of 3.6; **(c)** `MARKER_SCHEMA` |
| `V/events.py` (hunk, asked) | `events_dir_of`, `EventLog.days`, `redact_values`; **(c)** `read`: `errors="replace"`, an `OSError` guard, objects only |
| `T/lint/test_hooks_wiring.py` | `vsdd.hooks.fingerprint` in `test_all_names_exist` |
| `U/test_observe_event_types.py` (hunk; only with `observe` below: `ORDER.md` 8) | `KNOWN_UNDOCUMENTED` empty; the expected-failure mark gone |

No existing test changes.

**Generated.** `P/hooks/hooks.json`: no difference. Seam 2 lists the schema's name in
`NON_PRELUDE_SCHEMAS` and in the set of `tools/check.py`.

**Spec files.**
- `records/config-fingerprint.md`: the path `.factory/local/hooks/config-fingerprint.json`; the list
  gains `[flags]`, `[coverage]`, `[perf]` and names `fingerprint.SECTIONS`; then, as sentences:
  D1; D2; D3, and that deleting the untracked record hides one change; 5.1's first two rows;
  `NOT_FINGERPRINTED` by name.
- `schemas/config-fingerprint.schema.json`: the pointer form of `schemas/event.schema.json`.
- `records/caller-marker.md`, `topics/caller-identity.md` (`AU-S2-06`): the record keeps path,
  fields, writer, reader, lifetime; its five bullets and fallback paragraph become "Why a marker
  per call, and what rests on it: [[topic:caller-identity]]"; the topic links the marker and
  drops "A marker is deleted … pruned".
- `topics/rule-model.md`: rows `prompt_command`, `prompt_args`; the project's `own_worktrees`; the
  `new_content` row gains "Computed by `vsdd.hooks.edits.result`; a call it cannot compute raises
  `EditUnreadable`, a `ContextUnavailable`" (`artifacts-rule` F8); "the core says seven things",
  adding "a changed gate-bearing section"; under the message format: "On `UserPromptExpansion`
  the first line names the typed command in the tool's place. The `More:` line is left out for a
  caller whose row holds no `[callers]` group with `explain`."
- `topics/hook-runner.md`, the layout: the `records.py` line goes (rules call `vsdd.state`); lines
  for `liveness.py`, `writes.py`, `fingerprint.py`, and the group's `gitcmd.py`, `admissions.py`,
  `webcalls.py`. `topics/event-log.md`, hygiene: 3.6's mask, in one sentence.
- `tables/event-types.toml`: `config.changed` = "a gate-bearing section differs from the last
  session's fingerprint, or the comparison could not be made (extra: detail)"; OBS-1's rows:
  `env.started`, `env.stopped`, `job.started`, `job.done`, `job.lost` (extra: id, command, detail),
  `notify.failed` (decision, channel, detail), `decision.opened` (decision, kind, subject, run, summary).
- `tables/environment.toml` (OBS-3): a row for each `VSDD_OBS_*_PORT` of the base's
  `P/observability/docker-compose.yml`; `who`: "The shell that starts Claude Code; no tool call."

**Not touched.** `H/{shell,writes,liveness,paths,gitfs}.py`, `V/config.py`, `R/`, `C/`, `D/`,
`TH/test_caller.py`, every statement of the core not marked. **Test support.** `runner_helpers`,
`TH/fixture_rules/`; no state builder is needed (`store.locked` makes `.factory/local/`).

## 3. Interfaces provided

**3.1 `FP`.** Two tuples, in this order. `SECTIONS`: `hooks commands paths branches
delivery convergence holdout mutation limits component stops release spikes caps team flags
coverage perf`. `NOT_FINGERPRINTED`: `schema project evidence notify repo discover maintain
reference state`. Every top-level section is in exactly one: a new one in neither fails a test.

```python
RECORD = "config-fingerprint.json"; LOCK = "fingerprint.lock"; CAP = 8192
def digests(text: str) -> dict[str, str]  # every name of SECTIONS; raises tomllib.TOMLDecodeError
def check(project) -> Check               # reads only; never raises
def commit(project, result: Check, session_id: str) -> bool   # never raises
```

A digest is `""` for an absent section, else the SHA-256 hex of `json.dumps(value, sort_keys=True,
separators=(",", ":"), ensure_ascii=False, default=<isoformat>)`. The record, `project.hooks_dir /
RECORD`: `{"v": 1, "ts": store.now(), "session_id": str, "sections": {name: digest}}`, all four
required, each digest a string of at most 64 characters, no other key. `Check` (frozen) is built by
one function, `_result`, on every path:

| Path | `state` | `changed` | `digests` | `previous` | `error` |
|---|---|---|---|---|---|
| No record; or the record lacks a name and the rest are equal | `first` | `()` | all 18 | `None`; the record | `""` |
| Every name held and equal | `same` | `()` | all | the record | `""` |
| A name the record holds differs | `changed` | those, in `SECTIONS` order | all | the record | `""` |
| `factory.toml` absent, unreadable, not TOML | `unreadable` | `()` | `None` | `None` | text |
| The record does not parse or fails its schema; `hooks_dir` leads outside the state directory | `record_corrupt` | `()` | all | `None` | text |
| Any other exception | `error` | `()` | `None` | `None` | `<Type>: <text>` |

`commit` writes for `first`, `changed` and `record_corrupt` (never outside the state directory),
under `store.locked(project, LOCK, wait=1.0)`, and only when the record on disk is still what `check`
read. It returns `False` on `StoreBusy`, a record that moved, `StoreRefused` or `OSError`.

**3.2 The session-start notice**, the seventh: `("runner", Context(text, system))`; a label is
`[[component]]` or `[<name>]`.

| State | Text; `system` | Logged |
|---|---|---|
| `changed` | "vsdd-factory: the project configuration changed since the last session in `<labels>`. These sections bear on the gates; tell the person."; "vsdd-factory: gate-bearing configuration changed: `<labels>`" | `config.changed`, `warn`, `detail`: the names |
| `record_corrupt`, `error` | "vsdd-factory: configuration changes since the last session cannot be shown (`<error>`)."; the same without the bracket | `config.changed`, `warn`, `detail="unknown: <error>"`; for `error` also `rule.error`, rule `runner`, fail `open` |

`first` and `same` say nothing; `unreadable` adds nothing, since the invalid-configuration notice
is in the same output. `session-briefing` (`status`) repeats none of the seven notices.

**3.3 The typed command** (promise to `rules-order`). `Ctx.prompt_command`, `Ctx.prompt_args`: the
payload's `command_name` and `command_args`; `""` when absent or no string. A row
`on=(("UserPromptExpansion", ()),)` is selected for every call of the event; the wire is the event
row's, as built. There `tool` is `""`, `target` `None`, `where` the `cwd`, and the row `main`.

| The rule | Exit (launcher) | stdout | stderr |
|---|---|---|---|
| returns `None` | 0 | empty | empty |
| `Context(text, system)` | 0 | `{"hookSpecificOutput": {"hookEventName": "UserPromptExpansion", "additionalContext": text}, "systemMessage": system}`, the last key only when set | empty |
| `Block` | 10 (2) | empty | `vsdd-factory blocked this /vsdd-factory:decide call. [<rule>/<code> b-<six hex>]`, `Why:`, `Instead:`, `More:` |
| raises; the deadline | 10 (2) | empty | the `rule_error` or `runner_timeout` block, as built |

The head keeps the built form `blocked this <subject> call.` (`SP/topics/rule-model.md`), which
`vsdd hooks selftest` reads (`session-rules` 3.4): no line of `C/` changes. Here the subject is
`/<command_name>` when the name matches `^[A-Za-z0-9:_-]{1,80}$`, else `typed-command`.
`rule.block` carries `command` = `/<name> <args>`. `@method` grants need nothing new of the core.

**3.4 `Ctx.new_content -> str`** (promise to `artifacts-rule`, in its 3.1's words). The property
does `from . import edits` inside itself and returns `edits.result(self.tool, self.tool_input,
self.target)`, computed once a call; a cached `EditUnreadable` (a `ContextUnavailable`; for
another tool, its `not_an_edit`) is raised again at each read. Only a `ModuleNotFoundError` whose
`name` is `vsdd.hooks.edits` becomes `ContextUnavailable`, as today; another `ImportError`, or an
`AttributeError`, leaves the property: the reading rule's crash.

**3.5 A spike runner's ledger worktree** (promise to `spike-bounds`; its 4.2 has these words). The
object `Ctx.project` and `Ctx.project_at(path)` return has `own_worktrees: tuple[Path, ...] |
None`: `None` unless the caller's wall row has `spike = true`. For that row it is `()`, or, when
`ctx.agent_id` is set and `e = vsdd.state.spike_entry(project, ctx.agent_id, ctx.cwd)` has
`e["agent"] == ctx.agent_id`, `e["verdict"] == ""` and `e["worktree"] != ""`:
`(Path(os.path.realpath(root / e["worktree"])),)`. A `StoreCorrupt` or an absent `spike_entry`
gives `()`; a fault of the row `None`. Computed once a call for each root. The row is
`policy.tables().row(self.agent_type)`, never `Ctx.row`, which reads `Ctx.project` for the main
row (`session-rules` 3.5): a recursion. `spike_entry` (`registers-spikes` 3.2) is taken by
`getattr` from `vsdd.state`, imported inside the function.

**3.6 Homes** (new shared names).
- `caller.PLUGIN_ROOT` (`Path(__file__).resolve().parents[3]`), `PLUGIN_NAME = "vsdd-factory"`,
  `is_tool_program(program: str) -> bool` (the basename is `vsdd`); `MARKER_SCHEMA = PLUGIN_ROOT /
  "schemas" / "caller-marker.schema.json"`.
- `caller.CALL_TEXT_RE` (the built `_CALL_TEXT_RE`); `ARGUMENT_PATTERN: str`, one argument of
  ORCH-2's grammar.
- `events.events_dir_of(environ, root) -> Path | None`: `VSDD_EVENTS_DIR` of `environ`, else
  `<root>/.factory/local/events`; `None` without a root. `EventLog.days() -> list[date]`, ascending;
  `EventLog.read(day=None) -> list[dict]`, the day's JSON objects. Neither raises.
- `policy.Policy.grants_tool_entry(row: PolicyRow, entry: str) -> bool`: a `[callers]` group the row
  holds (`row.data["vsdd"]`; absent: `["read"]`) lists `entry` exactly. `emit.finish` passes
  `more=False` when the policy loads and this is false for `explain`.
- `model.EVENT_CONFIG_CHANGED = "config.changed"`.
- `events.redact_values(value, secrets) -> object` (promise to `rules-secrets`): each occurrence
  of a string of `secrets` in a string leaf of `value` becomes `<redacted>`, longest first; never
  raises. `Ctx.log` applies it to every field, before a command is cut, with the call's secret
  values: of each `ctx.env` variable with `SECRET_NAME_RE.fullmatch(name + "=x")` and 8 characters
  or more, the value and `urllib.parse.quote(value, safe="")` (`rules-secrets` D4).

**Changed promises** (callers by `git grep`). `block_lines` (`emit.finish`,
`main._bad_input`): positional calls unchanged. `Ctx.new_content`: `TH/test_ctx.py` holds.
`MARKER_SCHEMA`: no reader. `EventLog.read`: tests only. `main.events_dir_of` (`cmd_explain`,
`lifecycle-log`): the same answers. `Ctx.log`: unchanged for an event with no such value.

## 4. Interfaces needed

**At the base.** `store.read_record(path, schema)` (`StoreCorrupt`), `store.write_record(path, obj,
*, cap, schema)` (`StoreRefused`), `store.locked(project, name, wait)` (`StoreBusy`), `store.now()`;
`project.CONFIG_NAME`; `_HookProject.hooks_dir`, `state_dir`; `shell.parse(text, cwd)`;
`caller.is_vsdd_call`; `policy.tables()`. Of `session-rules`: `main.events_dir_of`, six
notices, `launch(..., project=)`, `rule_module`, `cmd_hooks.selftest(plugin_root, environ, rules)`.

**Seams.** Base units through real code: the store, the loader, the runner and the launcher (`tf`,
`tp`). Same wave:
- `artifacts-rule` provides `edits.result(tool: str, tool_input: Mapping, target) -> str`, raising
  only `EditUnreadable(ContextUnavailable)`; stood in by a module in `sys.modules`, in `tx` only.
  Its `X/test_hook_core__artifacts_rule.py` is the one cross test and holds this unit's case
  (x3): an `Edit` through the runner, and a fixture rule sees the text after the edit.
- `config-set` provides the schema with `[team]`, `[flags]`, `[coverage]`, `[perf]` (its CS-F2).
  `X/test_config_set__hook_core.py`: the top-level properties of `P/schemas/config.schema.json`
  are exactly the names of the two tuples; `[team] enabled = true` added between two session
  starts is announced whether or not the loader accepts the file.
- The consumers of 3.1 to 3.6 (`rules-order`, `spike-bounds`, `rules-secrets`, `team-core`,
  `flags-core`, `status`) each write `X/test_hook_core__<key>.py`.
- Wave 1's copies, held to the homes: `X/test_gate_guard__hook_core.py` (`PLUGIN_ROOT`,
  `PLUGIN_NAME`, `is_tool_program`; for every row `grants_tool_entry(row, "explain")` equals
  `decide_tool_call` on `vsdd explain b-000000` being `granted`); `X/test_auto_allow__hook_core.py`
  (its argument pattern); `X/test_observe__hook_core.py` (`OV.log.days`, `read`).

**One home.** Read: the store's atomic write and lock; `[callers]` through
`policy.tables()`; `registry.EVENTS`; `events.SECRET_NAME_RE`. Ties: `tf::sections_tie`,
`tc::argument_tie`, `te::dir_tie`.

**Facts about tools.**
- Python 3.11.7, in a `mktemp -d` directory: two TOML texts with keys and sections reordered
  gave equal digests by 3.1's formula; a TOML date went through `isoformat`;
  `tomllib.loads("[team]\n")` is `{"team": {}}`.
- Platform items 2 and 46: the event carries `command_name` and `command_args`; exit 2 ends the
  prompt and the message is quoted.

## 5. Design decisions

- **D1.** Digests come from the file's parsed TOML, not the loaded configuration: a section is
  fingerprinted before the loader knows it; a changed plugin default, a comment, spacing or key
  order is no change.
- **D2.** Compared at every `SessionStart`, recorded only after the announcement is printed:
  never lost to a kill. A blocked start records nothing.
- **D3.** With no record nothing is announced, as in every new project and fresh clone (Q2).
- **D4.** The list is the spec's fourteen, `[team]` (D33), `[flags]` (FC-1), `[coverage]` and
  `[perf]` (CS-F2: a floor lowered, a tolerance raised); a later unit adds its section to one tuple.
- **D5.** The carrier is `None` for every caller but the spike row: `H/paths.py` answers as
  built for them. The mask is in `Ctx.log`, the one door of every event.

**5.1 Cannot measure; unexpected input.**

| Where | Input | Result | Test |
|---|---|---|---|
| `FP.check` | `factory.toml` absent, unreadable, not TOML | `unreadable`; the invalid-configuration notice; record kept | `tf::unreadable` |
| | The record torn, a JSON list, failing its schema; `hooks_dir` a symlink leading outside | `record_corrupt`; said; rewritten, never outside | `tf::record_corrupt`, `::outside` |
| | Any other exception (the one broad `except`) | `error`; said; `rule.error`; exit 0 | `tf::error` |
| | A date, `nan`, a non-ASCII key, 300 `[[component]]` rows | Digests; record under `CAP` | `tf::odd_values` |
| `FP.commit` | Lock busy; record moved; schema refusal; read-only directory | `False`; the next start announces | `tf::commit_paths` |
| `Ctx.prompt_*`, the head | Key absent, a number, a name with a space or a newline | `""`; `typed-command` | `tp::unexpected` |
| `Ctx.new_content` | No module; `edits` raises; a module with no `result` | `ContextUnavailable`; the exception, once; `AttributeError` | `tx::new_content`, `::new_content_absent` |
| `own_worktrees` | 3.5's faults; each condition unmet | `None`; `()` | `tx::own_worktrees` |
| `redact_values` | A value inside another; a number; a nested list | The longer first; kept; its strings | `te::masked` |
| `_may_explain` (broad `except`) | Policy unreadable; `vsdd` not a list; an unknown group | The line as built; no line; no line | `tx::more_line` |
| `EventLog.read`, `days` | A non-UTF-8 byte, a torn line, a JSON list, no directory, `notes.jsonl` | Skipped; `[]` | `te::read`, `::days` |

**5.2 Kill points and shared state.** One record. Order: `check` (no write), the notice, the output,
`commit` (the lock, the re-read, `write_record` through `.factory/local/tmp/` and a rename). A kill
before the output leaves nothing; one after it, before or in `commit`, leaves the old record:
either way the next start announces. Two sessions starting at once both announce, and each
commits only if the record is still the one it read.

**5.3 Destructive actions.** Replacing the record: its resolved parent lies under the resolved state
directory. `tf::outside` has the proof fail and nothing written.

**5.4 Text read but not controlled.** No open surface. `factory.toml`: `tomllib`; an announcement
rests on it, neither grant nor block. A `vsdd` call's text: the built grammar; the sweep adds no
form. `command_name` is printed only when it matches 3.3's pattern.

## 6. Findings

Ids with no ledger entry are labels of `wave-1/ORDER.md` 9.

| Id | Parts | Outcome |
|---|---|---|
| `step3-hook-runner-fix-6-C2-1` | 1 every code point from U+0080 refused at the eight positions, 2 and all of them accepted in one quoted span: `tc::code_points`. 3 U+017F, U+212A, U+0130, U+0131 refused by `is_vsdd_call`: `::case_folding`. 4 "`test_caller.py` only": a new test file is named for the unit | `fixed` |
| `AU-S2-06` | 1 the caller marker; 2 the fingerprint's record file (section 2). 3 lock; 4 auto-allow; 5 the done test; `topics/rule-tuning.md` (HC-1): other owners | `left-for-builder`: "Built here: 1, 2. Remainder: S2b (`records/lock.md` defines, `topics/run-lock.md` links); H6 (`rules/auto-allow.md` defines, `topics/tool-call-approval.md` links); the spec pass (HC-1; `topics/resume.md` states the done test once)" |
| `L2-catchup-fix-3` | 1 built by `observe`. 2 OBS-1's rows and the hunk. 3 documented but never emitted | `left-for-builder`: "Built here: 2. Remainder for B6 (`lint-close`): 3" |
| OBS-2 | 1 to 3 `days`, `read`, `events_dir_of` (3.6). 4 `OV/log.py`, `cmd_explain`, `D/deliver.py` read through them | `left-for-builder`; 4 in HC-2 |
| OBS-3; F2 | Section 2; 3.6 with `tx::homes` | `fixed` |
| GG-5; F3 | 1 the homes. 2 the copies import them; the reader of a `vsdd` call moves into the core | `left-for-builder`; 2 in HC-2 |
| XF6 | `H/paths.py` is `walls-write`'s; its build has `tmp_root()` | `left-for-builder`, whole, in HC-2 |
| WG1-rules-23 | 3.6, `tx::more_line` | `fixed` |
| WG1-rules-7, the row field | D39, answer 8 | `rejected` |

Written here. **HC-1** (the spec pass; `topics/rule-tuning.md`, "Nothing is relaxed silently"): the
list and the three sentences after it become "The runner announces a change to a gate-bearing
section once ([[record:config-fingerprint]] has the list and the rule)." **HC-2** (`close-out`): the
copies of 1.3, one import each; `R/spike_bounds.py` reads the home, not `gate_guard.PLUGIN_ROOT`;
`paths.tmp_roots()` for `export` and `preview`. **HC-3** (H9, S2c; `survey-story`): `topics/hook-failure.md` has the briefing and `vsdd
status` list each rule with repeated `rule.error` events; nothing does.

## 7. Tests

Through `run_hook` with `entries=()` unless a fixture row is the subject.

| Test | Proves | Break |
|---|---|---|
| `tf::silent`, `::announced_once`, `::sources`, `::launcher` | 1.4 rows 1, 2: output, `systemMessage`, event; a second start silent; each `source`; `sh launch.sh hook brief` twice around an edit, in a project path with a space and `é` | Write before comparing; `startup` only; no call in `_notices` |
| `tf::examples` | The spec's "announced once", by hand: (a) same file: none; (b) `commands.test` `"a"` to `"b"`: `[commands]`; (c) again: none; (d) keys reordered, a comment: none; (e) a `[[component]]` row added: `[[component]]`; (f) `[notify]`, `[project]`, `[evidence]`, `[[repo]]`: none; (g) `[paths]` and `[commands]`: "`[commands]`, `[paths]`"; (h) `[spikes]` removed: `[spikes]`; (i) `[team]`, `[flags]`, `[coverage]`, `[perf]` added: all four; (j) `schema = 1` alone, twice: none | Hash the file's text; drop a name |
| `tf::schema`, `::sections_tie` | 3.1's table on every path, the record against its schema. The tuples share no name; every key of `config.loads("schema = 1\n").data` is in one, and every name but `team`, `flags`, `coverage`, `perf` is such a key | A key missing on a path; a section in neither tuple |
| The six `tf` tests of 5.1 | 5.1 and 5.3, the healthy case first | Return `same`; follow the symlink; let it raise |
| `tf::blocked_start`, `::kill`, `::race` | 5.2: a fixture gate blocks the start; `commit` a no-op; `os.replace` raising; two checks of one record: each time the next start announces | Commit before the output; no re-read |
| `tp::paths`, `::block_logged`, `::unexpected`, `::wiring`, `::launcher`, `::selftest` | 3.3's table; `command` logged, a secret-shaped argument redacted; `registry.wiring((row,))` has the matcher, 10 s, `onFailure`; through `launch_copy` a fixture gate row exits 2 with the head, a context row 0 with the JSON; `cmd_hooks.selftest` reads the fixture gate's case `blocked` | "tool call" or "command." in the head; drop the branch; exit 0 on a block |
| `tx::new_content`, `::new_content_absent` | 3.4, 5.1: the stand-in module, none, one with no `result` | Call `edits` twice; `except ImportError` |
| `tx::own_worktrees` | 3.5, 5.1, `spike_entry` stood in; main, whose row reads the project | Read `Ctx.row`; skip the agent test; a tuple for any row |
| `tx::more_line` | Implementer and main: the line; holdout evaluator and `vsdd = []`: none | Always print |
| `tx::homes` | The manifest under `PLUGIN_ROOT` names `PLUGIN_NAME`; a written marker validates against `MARKER_SCHEMA`; `is_tool_program` on `vsdd`, `/a/vsdd`, `vsddx`, `""` | `parents[2]` |
| `tc::code_points`, `::case_folding`, `::argument_tie` | Section 6; `ARGUMENT_PATTERN in CALL_TEXT_RE.pattern` | U+00A0 as a separator; `re.I` |
| `te::dir_tie`, `::days`, `::read` | Equal to `main._events_dir_of` and `Ctx._event_log().directory`, with and without override and root; 5.1 | Read `os.environ`; glob `*.json*` |
| `te::masked` | Row 8, 5.1, through `run_hook`, `VSDD_TEST_API_KEY` set: a fixture gate blocks, advises, passes `curl https://h/?k=<value>`; the value past character 190; encoded; of 7, 8, 9 characters: no log line holds one of 8 or more | Mask after the cut; `>` for `>=`; `rule.block` only |

Environment: the template's list. No test reads `rewrite/spec`.

## 8. Order of work, and the return

**Before the builder starts.** On the stack: `session-rules`; seam 2 (the schema's name).
`observe` is not waited for: below this unit, its hunk is made here; else `observe` makes it
when stacked above (`ORDER.md` 8). `rules-order` (After), `artifacts-rule`, `spike-bounds`
and `rules-secrets` stand above this unit: their cross tests run there.

**Steps.** The schema and fixtures, then `tools/build.py --check`; `V/events.py` with `te`;
`H/{caller,policy}.py` with `tc`; `H/model.py`; `FP`; `H/emit.py`; `H/main.py` with `tf`, `tp`,
`tx`; the lint line, `observe`'s hunk, the cross tests; the spec files. While working: the five test
files, `TH/`, `T/lint/`, `U/test_{schema_fixtures,events,session_rules_*,observe_*}.py`; before
reporting, every check of `../ORCHESTRATION.md` 3 once. Not to touch: section 2's list.

**Return.** The template's seven items; in the spec read-back a search of `rewrite/spec/` for "six
things" and "records.py".

**Open questions.** Q1 (user): fingerprint `[evidence]` and `[project]` too? Default no. Q2 (user):
keep the digests on the state branch, so that a deleted record hides nothing and every clone
announces another's change? Default: local, as the spec places it.
