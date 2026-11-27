---
kind: command
id: events
package: T3
sources: [BLUEPRINT.md#4.9, packaging.md#2.10]
---

# `vsdd events`

Operator tool for the event log ([[topic:event-log]]): canned queries, replay, reports and agent durations. Reads
take `--json` like every command that reads ([[topic:command-conventions]]). Built by package T3
([[package:T3]]) together with the observability stack ([[packaging:observability-stack]], [[command:obs]]).
Implemented by `py/vsdd/cli/cmd_events.py` over `py/vsdd/observe/{log,queries}.py`.

- `vsdd events top`, `recent`, `grep`, `rules`, `stats`, `reasons` — canned queries over the event log.
- `vsdd events replay [SESSION]` — plays back one session's hook activity in order; `--list` names the sessions.
- `vsdd events report daily`, `weekly`, `range` — Markdown reports.
- `vsdd events durations`, `summary`, `open` — agent run times from start and stop pairs.
- `vsdd events schema` — the writer's schema ([[command:events-schema]]).

There is no `vsdd events emit`. Nothing in 1.0 called it: the hook runner and the tool write events in process,
through one writer. With no shell entry point, only they can write the log, so no list of reserved event types is
needed to protect it.

## What the queries answer

`--days N` (`N >= 1`) is accepted by every query but `report` and `schema`: the N UTC dates ending today; without
it, every file of the log. `--limit N` (`N >= 1`) where a default shows. The common keys of every answer beside
`ok`: `log` (the directory), `present`, and the integers `files`, `events`, `skipped`. A missing field is `null`.
Ordering is count descending, then `rule`, then `code`.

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
| `report daily [--date D]`, `weekly [--end D]`, `range --from D --to D` | `from`, `to`, `total`, the four counts of D3 below, `markdown` |
| `durations [--session S] [--agent TYPE] [--limit 50]` | `rows: [{A, stop, seconds}]`, `unmatched_stops` |
| `summary`; `open` | `rows: [{agent_type, n, min, p50, p90, p99, max, mean}]`; `rows: [{A}]` |

`E` = `ts, type, severity, rule, code`; `A` = `session_id, agent_type, agent_id, start`.

Paths: measured, `ok` true, exit 0. No events directory, or nothing in the window: `ok` true, exit 0, the same
keys with zeros, `[]` and null. `replay SESSION` with no such session in the log: `ok` false, exit 1, the same
keys with `rows: []`. A usage error, no project, or a daily file unreadable: exit 2, `error` on stderr, and with
`--json` exactly `{"ok": false, "error": <message>}`. Without `--json` the text is a header and a line a row, or
`No events in <log>`, or, for a `replay SESSION` with no such session, `No session <SESSION> in <log>`;
`report` prints its `markdown` (`# Factory event report`, the counts, the top ten block
codes, the count a rule).

## Decisions

- **D1 Window.** `--days N` reads the N UTC dates ending today; without it, every file. `weekly` is the 7 dates
  ending at `--end`; `range` includes both ends.
- **D2 Line.** A line is kept when it validates against the event schema and `parse_time(ts) > 0`; otherwise it
  is counted in `skipped`. A line that is not JSON — including JSON the reader cannot parse, a number over the
  parser's digit limit or a nest deeper than its recursion — is dropped by the log's reader, uncounted. Lines
  split on the newline character only: U+2028, U+2029 and U+0085 inside an event's values are characters, not
  breaks.
- **D3 Counts.** `blocks` = `rule.block`; `would_blocks` = `rule.would_block`; `advice` = `rule.advise`; `errors`
  = `rule.error` + `rule.timeout`; `codes` = distinct `code` over the first three; `rules` = distinct `rule`.
- **D4 Pairs.** Durations pair on `(session_id, agent_id)`. In time order a stop pairs with the latest unpaired
  start of its key; `seconds` to 3 decimals. A start left over is open; a stop with no start counts in
  `unmatched_stops`; an agent line whose `agent_id` is absent or empty (`""`) is skipped. A stop a gate refused
  writes no `agent.stop` ([[rule:lifecycle-log]]): the agent's next stop writes it.
- **D5 Percentile.** Of ascending values, the one at index `(p * (n - 1)) // 100`. `replay` with no SESSION takes
  the session whose last event is newest.

## When it cannot measure, and unexpected input

- Events directory absent: exit 0, `present: false`, zeros.
- A daily file unreadable or not UTF-8: exit 2, `cannot read <file>: <cause>`.
- A line that fails the schema, has no parseable `ts`, or is JSON but no object: skipped, counted (D2).
- `factory.toml` invalid: never loaded by `events`; the query answers.
- `--days 0`, `--limit 0`, a bad date, `--from` after `--to`, `--list` with SESSION, an unknown `--severity`, a
  malformed `--type`: exit 2.
- CODE or SESSION with a space, `*`, `é`; no pair; one value: equality, the empty answer; no row; each statistic
  is that value.
- `HOME` unset; a port variable not an integer 1 to 65535: exit 2 ([[command:obs]]).

No broad `except`: every handler names its exception.

## Who may call it

Run by the main session. Built by package T3 ([[package:T3]]).
