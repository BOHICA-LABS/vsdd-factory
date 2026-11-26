# Unit plan: `observe` (wave 1, package T3)

Brief `rewrite/spec/packages/T3.md`. Implements `commands/{events,events-schema,obs}.md` and
`packaging/observability-stack.md` (under `rewrite/spec/`). `TABLE` = `tables/event-types.toml`. Base
`6d2ae47e`. Builds on `rewrite/plans/step-3/state-core.md` 3.1.

`P`, `V`, `C`, `U`, `X`, `TH` as `ORDER.md`; `OV` = `V/observe`; `OB` = `P/observability`; `OLD` =
`plugins/vsdd-factory` (read only); `CFG` = `$HOME/.config/vsdd-factory`.

## 1. Scope

**1.1 Built.** The fourteen `vsdd events` commands, read-only over the event log; the ten `vsdd obs` commands,
a port of `OLD/bin/factory-obs` plus `telemetry`; the stack's fourteen files in `OB/`; the tie between the
documented event types and the code (`L2-catchup-fix-3`).

**1.2 Already there.** No T3 code; `V/events.py` (writer, one-day reader, schema) and the dispatcher.

**1.3 Left out.** L-OBS as a registered lint: `lint` (2), OBS-5. The user page, the `observe` skill, the
Docker warning: `docs-user`, `skills-tools`, `doctor`. New image tags, a live run of the stack: Q1;
meanwhile the old tags (D6). Seven rows of `TABLE`, a public day list in `V/events.py`: H1 (OBS-1, OBS-2);
meanwhile named exemptions (T14) and exit 2 naming the file (5.1 b). `events emit`, `obs regenerate`, an
unknown sub-word: in no spec file; the dispatcher's exit 2 (O7).

**1.4 Ordinary use.** Sources: the command files, `skills/observe.md`. Each row is
`ordinary::test_row[<id>]` (T17), run as `sh P/bin/vsdd -C <dir> ...`.

| Id | Call | Expect |
|---|---|---|
| O1 | Every `events` query of 3.1 (`grep no_red_evidence`; `replay`, `replay s1`, `replay --list`): plain, `--json`, `--days 2`, on 7.1's log | 0; 7.1's answers |
| O2 | `events report daily`, `weekly`, `range --from D --to D` | 0; Markdown |
| O3 | `events schema` | Stdout parses to the shipped `event.schema.json` |
| O4 | O1, O2 with no events directory | 0; `present: false`, zeros |
| O5 | `events stats -C <root>/.worktrees/S-1.01` | The main checkout's log |
| O6 | In a project at `<tmp>/pro j é`: each `obs` command of 3.3, `up` again before `reset`. Outside any: `obs register <path>`, `up`, `unregister` | 0 (`status` 1 after `down`); 3.3's argv in the double's log |
| O7 | Refused: `events`, `events bogus`, `events report`, `events emit x`, `obs`, `obs regenerate` | 2 |
| O8 | Refused: any `events` command, `obs telemetry`, outside an initialised project | 2 |
| O9 | Refused: `obs up`, `down`, `reset` beside a project `observability` started from other files (fact 2); then `obs up --adopt` with no terminal (D13) | 2, M1; 2; the double saw `version`, `ls` only |
| O10 | Refused: `obs reset` with no record; `obs up` with no `docker`; `obs telemetry` over a differing value | 2, 2, 1; nothing written |

The corpus: the unit reads no shell text; seam 1's holds O1, O2 and O6 without `--adopt`.

## 2. Files

**New.**
- `C/cmd_events.py`: the fourteen `Command`s of 3.1; one builder `_result(log, text, **keys) -> Reply` on
every path.
- `C/cmd_obs.py`: the ten `Command`s of 3.3; one builder; catches `StackError` and `OSError` only, each
raised again as `Refuse`.
- `OV/__init__.py`; `OV/log.py` (3.2, D1's `window`); `OV/queries.py`, pure functions over `Log`, with `pair`,
`percentile`, `report`; `OV/stack.py`: `StackError(Exception)` with `.code`, the registry, `safe_name`,
`override_text`, `read_record`, `owner`, `obs_lock`, `compose`, `telemetry_edit`.
- `OB/`: the files of `OLD/tools/observability/` but `README.md`, same relative paths, changed only by D6
to D8; `OB/.gitkeep` is deleted.
- Tests `U/test_observe_<f>.py`: the `<f>` of 7.2, and `support` (builders, no tests).

**Extended, generated:** none.

**Spec files.** `commands/events.md`: 3.1, D1 to D5, and the limit "a line that is not JSON is dropped by the
log's reader, uncounted". `commands/events-schema.md`: "Without `--json` it prints the schema document; with
it, `{"ok": true, "schema": ...}`." `commands/obs.md`: 3.3, D9 to D13, and two limits: a tool call cannot
set a `VSDD_OBS_*_PORT` variable ([[rule:gate-guard]]), the shell that starts Claude Code can; `obs reset`
is not person-only. `packaging/observability-stack.md`: D6 and D7 replace "Image versions
are re-pinned at build time" and "`loki-config.yaml` ... Ported unchanged"; add the mount, D8's removed
panels, `stack.json`.

**Not touched.** `V/events.py`, `P/schemas/`, `C/dispatch.py`, `V/policy/`, `V/hooks/`, `tools/`, `T/lint/`, `OLD`,
other packages' spec files.

**Test support.** `U/_repo.py::make_project`. `support.write_event(dir, day, type, severity, **fields)`: a line
from the real `EventLog.build`, its `ts` set to the day, appended to `<dir>/<day>.jsonl`.
`support.docker_double(tmp)`: a POSIX `sh` script `docker` that logs its arguments, prints the file
`$DOUBLE_LS` for `compose ls` and `$DOUBLE_PS` for `ps -q`, else exits `$DOUBLE_EXIT` (0 for `compose
version`), and on `up` rewrites `$DOUBLE_LS` to a project `observability` with the `-f` values as
`ConfigFiles` (on `down`, to `[]`). `support.tool_dir(tmp, docker=True)`: `sh` wrappers that `exec` the
real `uv`, `sys.executable` (as `python3`), `sh`, `dirname` and `cat`, with the double when asked: a child's
whole `PATH`. No system directory: Ubuntu has `/usr/bin/docker`, and its `/bin` is `/usr/bin`. No fixture is tracked.

## 3. Interfaces provided

`needs="initialised"` for `events` and `obs telemetry`, `"none"` for the rest of `obs`. A refusal is the
dispatcher's `Refuse`: exit 2, stderr `vsdd <words>: <message>`, with `--json` exactly `{"ok": false,
"error": <message>}`.

### 3.1 `vsdd events`

`--days N` (N >= 1) on all but `report` and `schema`; `--limit N` (N >= 1) where a default shows. `E` =
`ts, type, severity, rule, code`; `A` = `session_id, agent_type, agent_id, start`.

| Command | Keys beside the common ones |
|---|---|
| `top [--limit 10]` | `codes: [{count, code, rule}]`, `rules: [{count, rule}]`, over `rule.block` |
| `recent [--limit 10] [--severity S] [--type T]` | `rows: [{E, session_id}]`, the last N |
| `grep CODE [--limit 50]` | `rows`: the last N whole events whose `code` equals CODE |
| `rules` | `rules: [{rule, block, would_block, advise, error, timeout}]` |
| `stats` | `first`, `last` (date or null); integers `blocks`, `would_blocks`, `advice`, `errors`, `codes`, `rules` |
| `reasons` | `rows: [{count, type, severity, rule, code}]` |
| `replay [SESSION] [--limit 200]` | `session` (or null), `rows: [{E, what}]`, the first N |
| `replay --list` | `sessions: [{session_id, events, first, last}]`, `no_session` |
| `report daily [--date D]`, `weekly [--end D]`, `range --from D --to D` | `from`, `to`, `total`, D3's four counts, `markdown` |
| `durations [--session S] [--agent TYPE] [--limit 50]` | `rows: [{A, stop, seconds}]`, `unmatched_stops` |
| `summary`; `open` | `rows: [{agent_type, n, min, p50, p90, p99, max, mean}]`; `rows: [{A}]` |
| `schema` | `schema` only; the log is not read |

Common keys: `log` (the directory), `present`, and the integers `files`, `events`, `skipped`. A missing
field is `null`. Order: count descending, then `rule`, then `code`.

| Path | `ok` | Exit | Keys |
|---|---|---|---|
| Measured | true | 0 | Common and the command's |
| No directory, or nothing in the window | true | 0 | The same; zeros, `[]`, null |
| `replay SESSION`, not in the log | false | 1 | The same; `rows: []` |
| Usage error; no project; a daily file unreadable | false | 2 | `error` |

Text: a header and a line a row, or `No events in <log>`; `report` prints its `markdown` (`# Factory event
report`, the counts, the top ten block codes, the count a rule).

### 3.2 `OV/log.py`

`days(directory) -> list[date]`, ascending: the `*.jsonl` files whose stem is an ISO date. `read(directory,
first=None, last=None) -> Log(directory, present, files, events: tuple[dict, ...], skipped)`, in time
order, stable. Only `LogUnreadable(Exception)` (`path`, `cause`) leaves either.

### 3.3 `vsdd obs`

`BASE` = `<plugin>/observability/docker-compose.yml`; `OVR` = `CFG/obs/docker-compose.override.yml`; `DC` =
`docker compose -p observability -f BASE`, with `-f OVR` when it exists.

| Command | Runs | Keys | Exit 1 when |
|---|---|---|---|
| `up [--adopt]` | D9, then `DC up -d` | `registered`, `projects: [{path, name, state}]`, `override`, `owner`, `compose_exit` | `compose_exit != 0` |
| `down`; `reset` | `DC down`; `DC down -v` | `owner`, `compose_exit` (null, `ok` true, when nothing ran) | `compose_exit` not 0 or null |
| `status` | `DC ps -q --status running`, `DC ps` | `owner`, `running` | `running == 0` |
| `logs [--tail 50]` | `DC logs --tail N otel-collector grafana` | `compose_exit`, `lines` | `compose_exit != 0` |
| `dashboard` | - | `url`: `http://localhost:<VSDD_OBS_GRAFANA_PORT or 3000>` | never |
| `register [PATH]`; `unregister [PATH]`; `list` | - | `path`, `added`; `path`, `removed`; `registry`, `projects` | never |
| `telemetry [--off] [--replace]` | - | `file`, `changed: [key]`, `conflicts: [{key, found}]` | a conflict; nothing is written |

`state`: `mounted`, `not-initialised`, `missing`, `invalid`; `owner`: `absent`, `ours`, `foreign`. A row's keys
are all present at exit 0 and 1. Docker's output of `up`, `down`, `reset` goes to descriptor 2 (`stdout=2`).
Exit 2 carries a `StackError` code, one for each refusal of 5.1 and 5.2.

Messages with a remedy, and its test:
- M1 (`foreign`, T10): `a compose project "observability" exists, started from <files>, not by vsdd obs. If
it is the pre-1.0 factory stack, run in your own terminal: vsdd obs up --adopt (its data is kept).`
- M2 (`no_record`, T10): `nothing is recorded as started by vsdd obs; run: vsdd obs up, then: vsdd obs reset`
- M3 (`no_project`, T9): `no initialised project is registered; run: vsdd obs register <path>`
- M4 (T8): `<KEY> is already set to <found> in <file>; nothing was written. Re-run with --replace.`

**Changed promises:** none.

## 4. Interfaces needed

**At base.** `vsdd.cli.dispatch`: `Command(words, summary, run, configure, needs)`,
`Reply(ok, data, text, code)`, `Refuse`, `Invocation` (`root`, `environ`, `plugin_root`,
`require_person(what)`), `main(argv, environ=, stdin_tty=)`. `vsdd.events`: `EventLog(directory,
session_id)` with `.read(day)`, `.build(type_, severity, **fields)`, `.check(type_, severity)`;
`EVENT_SCHEMA`, `SEVERITIES`, `events_dir_for(root)`. `vsdd.schema.is_valid(instance, schema)`.
`vsdd.state.store`: `parse_time(stamp) -> float` (0.0 when unparseable), `write_via_tmp(path, data:
bytes)`. `vsdd.project.find_project_root(start, home)`. `vsdd.hooks.model`: `EVENT_RULE_BLOCK`, `_ADVISE`,
`_WOULD_BLOCK`, `_ERROR`, `_TIMEOUT`.

**Seams.** The writer is in the base: T1 and T14 go through the real `EventLog`. Of `session-rules` (same
wave), the promise (`wave-1/ORDER.md` 6): `lifecycle-log` writes `agent.start` and `agent.stop` through
`Ctx.log`, with `session_id`, `agent_type`, `agent_id` (non-empty for a subagent) and `cwd`, named
`H/model.py::EVENT_AGENT_START`, `EVENT_AGENT_STOP`; stood in by `write_event`. Cross test
`X/test_session_rules__observe.py` (T13): `TH/runner_helpers.run_hook` with a `SubagentStart` and a
`SubagentStop` payload of one `vsdd-factory:implementer`, `last_assistant_message` set (a caller every
wave 1 gate passes), then `events durations --json` has its row, and `OV.queries`' two names equal
`model`'s.

**One home.** New: `OV.queries.AGENT_START`, `AGENT_STOP` (T13's tie;
imported once `model` has them), `PR_CREATED`, `PR_MERGED` (tied to `TABLE` by T14);
`OV.log.days`, `read` (OBS-2, T1); `OV.stack.PROJECT`, `TELEMETRY_KEYS`; `obs_lock`, private, since
`store.locked` is bound to a project.

**Facts about tools**, run in a `mktemp -d` directory (Docker 29.8.2, Compose v5.5.0):
1. `docker compose -p observability -f <a>/docker-compose.yml -f <b>/o.yml config`, from `/`: relative paths
resolve beside the first file; the second file's `volumes` are appended; volumes are
`observability_<name>`; `$x` in a bind source is interpolated away, `$$x` is kept.
2. `docker compose ls -a --format json`: an array of `{"Name", "Status", "ConfigFiles"}`, files joined by
commas. `ps -q --status running`: nothing, exit 0.
3. `otel/opentelemetry-collector-contrib:0.149.0` on a 1.0 file under
`/var/log/factory/p-1/`, with `include: [/var/log/factory/*/*.jsonl]`, `layout_type: gotime`, `layout:
'2006-01-02T15:04:05Z07:00'`, guarded moves of `type`, `rule`, `code`: `ts` parsed with and without
milliseconds; resource attributes `event_type`, `rule`, `code`, `severity`.

## 5. Design decisions

- **D1 Window.** `--days N` reads the N UTC dates ending today; without it, every file. `weekly` is the 7
dates ending at `--end`; `range` includes both ends.
- **D2 Line.** Kept when `is_valid(line, EVENT_SCHEMA)` and `parse_time(ts) > 0`; else counted in `skipped`.
- **D3 Counts.** `blocks` = `rule.block`; `would_blocks` = `rule.would_block`; `advice` = `rule.advise`; `errors`
= `rule.error` + `rule.timeout`; `codes` = distinct `code` over the first three; `rules` = distinct `rule`.
- **D4 Pairs.** Key `(session_id, agent_id)`. In time order a stop pairs with the latest unpaired start of
its key; `seconds` to 3 decimals. A start left over is open; a stop with no start counts in
`unmatched_stops`; an agent line whose `agent_id` is absent or empty (`""`) is skipped. A stop a gate
refused writes no `agent.stop` (`wave-1/ORDER.md` 6): the agent's next stop writes it.
- **D5 Percentile.** Of ascending values, the one at index `(p * (n - 1)) // 100`. `replay` with no SESSION
takes the session whose last event is newest.
- **D6 Tags.** The six images keep the old tags (fact 3; Q1).
- **D7 Fields.** Collector: fact 3's include and layout; `attributes.type` to `resource.event_type`, `rule` to
`resource.rule`, `code` to `resource.code`, `severity` copied; `hook` and `reason` no longer promoted. So
`loki-config.yaml` changes one list, to `service.name, event_type, rule, code, severity`. Everything else
is a byte copy, the compose file but for comments.
- **D8 Dashboards** (`factory-*`). `hook.block` to `rule.block`, `severity` filters dropped; "Blocks (warn)"
to `rule.would_block`; `hook.action` to `rule.advise`; labels `hook`, `reason` to `rule`, `code`; `pr.opened`
to `pr.created`; `subagent` to `agent_type`; a `story_id` count over `agent.start` to `count by (subject)`
over `step.recorded | workflow = "story"`; the completion-guard panels to `rule="merge-guard"` with
`rule.block`; "Successful stops" to the count of `agent.stop`. A panel whose query needs `exit_class`,
`last_step`, `open_to_merge_seconds` or the `pr-manager` agent is removed.
- **D9 `up`.** Reads first (`docker` on `PATH`, `compose version`, owner), then under the lock: registers
`invocation.root` if any; creates each mounted entry's events directory; writes `OVR`, then `stack.json`;
runs. A mount is `{type: bind, source: events_dir_for(root), target: /var/log/factory/<safe_name>,
read_only: true}`, strings as JSON with `$` doubled (fact 1). `safe_name`: the basename, each character
outside `[A-Za-z0-9_-]` made `-`, outer `-` stripped, `factory` if empty, then `-` and 8 hex digits of the
path's SHA-1 (`/srv/my proj`: `my-proj-128182da`, by `shasum`).
- **D10 Registry.** `CFG/watched-factories`, the old format (an absolute path a line, `#` comments, blanks);
other lines survive a rewrite byte for byte. PATH registers as `find_project_root(PATH)`.
- **D11 Ownership.** `stack.json` = `{"config_files": [...], "previous": [...], "written": <stamp>}`. `absent`:
the listing has no `observability`; `ours`: its `ConfigFiles` string equals `",".join` of `config_files` or of
`previous`; else `foreign`. Compose v2 only.
- **D12 `telemetry`** sets in `env` of `<root>/.claude/settings.local.json`: `CLAUDE_CODE_ENABLE_TELEMETRY=1`,
`OTEL_METRICS_EXPORTER=otlp`, `OTEL_LOGS_EXPORTER=otlp`, `OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf`,
`OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:<VSDD_OBS_OTLP_HTTP_PORT or 4318>`.
`--off` removes those holding the value written; `--replace` extends both to differing values. Key order
is kept.
- **D13 `up --adopt` is person-only:** it calls `inv.require_person("obs up --adopt")` first, before
`docker` is looked for. A Row of `gate-guard` (`wave-1/ORDER.md` 6): its seventh `HUMAN_ONLY` entry.

**5.1 When it cannot measure, and unexpected input.**

| | Case | Result |
|---|---|---|
| a | Events directory absent | 0, `present: false` |
| b | A daily file unreadable or not UTF-8 | 2, `cannot read <file>: <cause>` |
| c | A line fails the schema, has no parseable `ts`, or is JSON but no object | Skipped, counted |
| d | `factory.toml` invalid | Never loaded by `events`; the query answers |
| e | `--days 0`, `--limit 0`, a bad date, `--from` after `--to`, `--list` with SESSION, an unknown `--severity`, a malformed `--type` | 2 |
| f | CODE or SESSION with a space, `*`, `é`; no pair; one value | Equality, the empty answer; no row; each statistic is that value |
| g | `HOME` unset; a port variable not an integer 1 to 65535 | 2 |
| h | No `docker`; `compose version` not 0; `ls` not 0, over 30 s, or outside the grammar; a `ps -q` line outside `[0-9a-f]{12,64}` | 2; nothing written, no mutating call |
| i | Registry absent; unreadable or not UTF-8 | No entries; 2, untouched |
| j | Entry relative or not normalised; directory gone; no `factory.toml`; listed twice | `invalid`; `missing`; `not-initialised`; mounted once |
| k | Nothing to mount; two entries with one `safe_name` | 2: M3; `name_clash` naming both |
| l | A path with a space, `é`, `*`, `:`, `$`, `"`; a PATH with a newline | PyYAML reads the path back from `OVR`; 2 |
| m | `stack.json` absent, not JSON, wrong shape | No record, so `foreign` when a project is listed |
| n | Settings not JSON, not an object, `env` not an object, a symlink | 2, untouched |

No broad `except`: every handler names its exception. `up`, `down`, `reset`, `logs` set no timeout (a pull
has no bound); the caller's kill is 5.2.

**5.2 Kill points and shared state.** One lock, `CFG/obs/lock` (`flock`, 10 s, then `busy`), held by `up`,
`down`, `reset`, `register`, `unregister` from their first read to their last write, the docker run
included. Every write is `write_via_tmp`. Under the lock `up` removes leftover `CFG/obs/.*.tmp` and
`CFG/.watched-factories.*.tmp`; `telemetry` removes nothing in `.claude/`. `up` killed after the registry,
the events directories or `OVR`: the next `up` writes them again. After `stack.json`: a record ahead of
the stack, `previous` holding the last list; the next is `ours` by `previous`, or `absent`. In `DC up -d`:
a project listed with our files; `ours`, and Compose finishes. One lookup decides every command:

| Owner | `up` | `up --adopt` | `down` | `reset` | `status`, `logs` |
|---|---|---|---|---|---|
| `absent` | Run, record | Run, record | Nothing ran, 0 | A record: run; none: M2 | Run |
| `ours` | Run, record | Run, record | Run | Run | Run |
| `foreign` | M1 | Run, record | M1 | M1 | Run |
| Unreadable | 2 | 2 | 2 | 2 | 2 |

**5.3 Destructive actions.**

| Action | Proof first | Fails in |
|---|---|---|
| `reset` (deletes the data volumes); `down`, `up` | 5.2's owner table; for `--adopt`, D13's check | T10 |
| Overwrite `OVR`; rewrite the registry | Absent, or its first line starts `# Generated by vsdd obs`; read as UTF-8, one path line added or dropped | T6 |
| Edit `settings.local.json` | A regular file, an object, `env` absent or an object; the five keys only; a differing value needs `--replace` | T8 |
| Remove leftover `.tmp` files | The lock held; `write_via_tmp`'s name for that target; under `CFG` | T11 |

**5.4 Text the unit reads but does not control.** All closed; outside its grammar a grant refuses.
`compose ls` output (grant: ownership): an array of objects with string `Name` and `ConfigFiles`, at most
one `observability`; T7 is a second checker over 500 generated listings. Registry lines (grant: what the
collector reads): comment, blank, or the absolute normalised path of an initialised project.
`settings.local.json` (an edit): 5.3. `stack.json` (the record): D11's object, lists of strings,
`config_files` not empty. `ps -q` output, event lines (reports): 5.1 h; D2.

## 6. Findings

**`L2-catchup-fix-3`.** Part 1, every type of `TABLE` fits the writer's rule: T14. Part 2, every type the code
emits is documented: T14, an `ast` scan of `P/py/vsdd/**/*.py`. An emit site is the first argument of a `.log`
call on `ctx`, an `EventLog(...)` or a name bound to one (so not `math.log`), or that argument where a
wrapper (a function passing a parameter on to such a call) is called. It must be a string literal, or a
name or `module.NAME` bound to one at module level, there or where it is imported from; anything else
fails the test with file and line. At base seven emitted types (OBS-1) are missing
from `TABLE`, H1's. T14 asserts that the undocumented set lies within `KNOWN_UNDOCUMENTED` (recomputed at
the unit's base) and, as a strict expected failure naming OBS-1, that it is empty. Part 3, every
documented type is emitted, waits for every package. Outcome `left-for-builder`: "Built here: part 1; part
2's scan with named exemptions. Remainder for H1: OBS-1's rows; then the exemptions and the
expected-failure mark go, by a hunk of `U/test_observe_event_types.py`. Remainder for B6 (`lint-close`):
assert `documented - emitted` empty there; break: a row added to the table."

Written by this unit:
- **OBS-1** (H1, `TABLE`): rows `env.started`, `env.stopped`, `job.started`, `job.done`, `job.lost`,
`notify.failed`, `decision.opened`, each with the extras its emit site passes.
- **OBS-2** (H1, `V/events.py`): `read` raises on a byte that is not UTF-8, returns JSON
lines that are no object, counts nothing it drops; the day list is private. Resolution: `EventLog.days()
-> list[date]`, a `read` that keeps objects and never raises, and `session-rules`'
`main.events_dir_of(environ, root)` moved to `V/events.py`, name and signature kept, for the three
readers (`OV.log`, `explain`, `V/delivery/deliver.py`); `explain` then reads through `OV.log`, and
`obs up` mounts each project's own directory, never the override. Test T1.
- **OBS-3** (H1, `tables/environment.toml`): rows for the compose file's five `VSDD_OBS_*_PORT` variables,
each saying that a tool call cannot set it.
- **OBS-4** (B3, `packaging/python-package.md`): add the sub-packages `observe/` and `export/`.
- **OBS-5** (B6, `lint`): L-OBS is `U/test_observe_stack_files.py`.

## 7. Tests

**7.1 Worked examples** (D1, D3, D4, D5). The log, session `s1`: `rule.block` `tests-first`/`no_red_evidence`
three times, `merge-guard`/`bare_merge` once; `rule.would_block` `tests-first`/`no_red_evidence` twice;
`rule.advise` `purity-advice`/`impure`; `rule.error` `step-results`; `rule.timeout` `tests-first`; a launcher
line (`runner.disabled`, null session, `code` `exit_0`); a line `{"v": 2}`.

| Asked | Answer |
|---|---|
| `stats` | `events` 10, `skipped` 1, `blocks` 4, `would_blocks` 2, `advice` 1, `errors` 2, `codes` 3, `rules` 4 |
| `top --limit 1` | `codes` [3, `no_red_evidence`, `tests-first`]; `rules` [3, `tests-first`] |
| Today 2026-11-25: `--days 1`; `7`; none; `0` | The 25th; 19th to 25th; every file; exit 2 |
| `weekly --end 2026-03-03`; `range` 11-20 to 11-20; 11-21 to 11-20 | 02-25 to 03-03; one date; exit 2 |
| Key K: start 0 s, stop 10; start 0, start 5, stop 7, stop 20 | 10.0; 2.0 (from 5) and 20.0 (from 0) |
| K: stop 1, start 2; another agent: start 0 | No pair; `unmatched_stops` 1; two open |
| Start 09:31:12.512, stop 09:31:14.001 | 1.489 |
| p50, p90, p99 of [5]; [10, 20]; 1..10; 0..100 | 5, 5, 5; 10, 10, 10 (mean 15.0); 5, 9, 9; 50, 90, 99 |

**7.2 The tests**, `<f>::<test>` in `U/test_observe_<f>.py`.

| | Test | Proves | Break |
|---|---|---|---|
| T1 | `log::test_roundtrip`, `test_days` | Lines of the real `EventLog.log` come back; `days` is today | `read` drops a line; glob `events-*.jsonl` |
| T2 | `log::test_cases` | 5.1 a, c; 7.1's window rows | No `is_valid` call; `today - days` |
| T3 | `queries::test_worked` | 7.1's other rows | A would-block counted as a block; the oldest start paired; index `p * n // 100` |
| T4 | `events_cli::test_refusals` | 5.1 b, d, e, each beside its valid twin | Skip the day; touch `invocation.config`; no `N >= 1` check |
| T5 | `events_cli::test_paths` | 3.1's path table for each command: keys, types, exit, text; 5.1 f | `skipped` left off the empty path; `re.search` for `==` |
| T6 | `stack::test_registry`, `test_override` | 5.1 i, j, l; D9's `safe_name`; comments survive; a hand-written `OVR` is refused | Rewrite from parsed entries; the short `src:dst:ro` form |
| T7 | `stack::test_owner_differential` | 5.4's first row; 5.1 m | Compare the first file only |
| T8 | `stack::test_settings`, `obs_cli::test_telemetry` | 5.1 n, bytes unchanged; a good file gains five keys, keeps the rest; M4: 1, unchanged; `--replace` writes; `--off` keeps a differing value | `{}` when it does not parse; overwrite without `--replace` |
| T9 | `obs_cli::test_cannot_measure` | 5.1 g, h, k; M3, then `register`, `up` work; a no-`docker` row first asserts `shutil.which("docker", path=PATH)` is `None` | A failed `ls` read as `absent` |
| T10 | `obs_cli::test_owner_table` | Each cell of 5.2's second table, in process with `stdin_tty=True`; `--adopt` with `VSDD_CALLER` set, and with `stdin_tty=False`: 2, nothing reaches the double; M1, M2 and their remedies | No lookup for `down`; `down -v` with no record; D13's check after the lookup |
| T11 | `obs_cli::test_kills` | 5.2: each write of `up` raising, then `up` reaches `DC up -d`; a `.tmp` in `CFG/obs` goes; a held lock gives `busy` | `stack.json` written after the run; no `previous` |
| T12 | `obs_cli::test_paths` | 3.3's table: keys, exits, exact argv; docker's output off stdout | Docker's stdout on stdout |
| T14 | `event_types::test_documented_fit`, `test_emitted_known`, `test_all_documented` | Section 6, parts 1, 2; the four new names are in `TABLE`; an unreadable emit site in a fixture module fails; the last is the expected failure | `_` forbidden in the writer's rule; unresolved arguments skipped |
| T15 | `stack_files::test_configs` | L-OBS: the YAML parses, each image has a tag other than `latest`, each `./` source exists; D7, against `EVENT_SCHEMA`'s properties; byte copies by SHA-256 literals (no test reads `OLD`) | `events-*.jsonl` in the include |
| T16 | `stack_files::test_dashboards` | JSON; uids within `loki`, `prometheus`, `__expr__`, `-- Grafana --`; no old name of D8; each `event_type` is a key of `TABLE`; each selector label is indexed by Loki | One `hook.block` left |
| T17 | `ordinary::test_row[O1..O10]` | 1.4 through `bin/vsdd` | A row's guard removed |
| T13 | `X/test_session_rules__observe.py` | Section 4's seam and tie | `agent_id` not written |

**Environment.** The template's, with a child's `PATH` exactly `support.tool_dir`, `HOME` under `tmp_path`
and no `VSDD_EVENTS_DIR`, in the test process too; in-process runs pass the same mapping. No test starts
Docker or sleeps (T11's lock wait is 0.2 s).

## 8. Order of work, and the return

Neither builder nor reviewer runs the real `docker` (this machine has a legacy
stack): `obs` rows run with the double, on 7.2's `PATH`. Order: section 2's files top to bottom, each
with its tests; the findings file, T17, T13, the spec files; `rewrite/tools/spec_lint.py`, `tools/build.py
--check`, `tools/check.py`; `pytest -q tests/unit/test_observe_*.py` while working, the whole suite once
(`--ignore-glob='tests/cross/*'`).

Return the template's seven items; in (4) also search `rewrite/spec/` for `regenerate`, `re-pinned`, `Ported
unchanged`.

**Open questions.** Q1 (probe P8-12): the ported stack live, `vsdd obs up --adopt` beside the legacy volumes
with a seeded 1.0 log: every `factory-*` panel returns rows. Q2, answered by the user: `obs reset` is not
person-only. Q3
(user): `obs up --port <service>=<n>`, usable in a session? Default: none.
