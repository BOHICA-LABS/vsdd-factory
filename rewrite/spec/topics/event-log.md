---
kind: topic
id: event-log
sources: [hooks.md#2.12, BLUEPRINT.md#4.1]
---

# The event log

Where it is: daily files, one JSON object per line, in the directory the project configuration names —
`.factory/local/events/<UTC date>.jsonl` (working name; `VSDD_EVENTS_DIR` overrides it for tests) — and
only the hook runner and the tool write it.

`vsdd/events.py` is the one writer in Python, used by the runner and by the tool, in process. The launcher
writes two event types itself, in shell, because Python has not started when they happen:
`runner.launch_failed` and `runner.disabled` (the emergency switch, written on every call it skips). A
launcher-written line carries `v`, `ts` in whole seconds, `type`, `severity`, `session_id` as `null` (the
launcher does not parse the hook input), `code` and `mode`. It goes to the same directory, and honours
`VSDD_EVENTS_DIR` the same way. The schema admits both forms, so a reader needs no special case. There is no
`vsdd events emit`: no 1.0 agent, skill or workflow used it, and the reserved event-type list existed
only to protect the log from that command. With no shell entry point, only
the runner and the tool can write the log, whose directory is in a class only code writes, so the
quarantine switch can trust the `rule.error` events it reads.

Each line is one `write` on a file opened with `O_APPEND`, so concurrent agents do not interleave.
Lines are capped at 4 KB. Calls from worktrees log to the main project's file, because the root is
resolved to the main checkout.

## Format

The line format is [[schema:event]]; every event type with its extra fields is
[[table:event-types]]. Every line has `v`, `ts` (ISO 8601, UTC, to the millisecond from Python), `type`
(dotted), `severity` (`info`, `warn`, `block`, `error`) and `session_id`. Lines about a tool call add `agent_type`, `agent_id`,
`event`, `tool` and `ms`. These are the field names `packaging.md` assumes in its need H3.

One `rule.block` line, whole, as the design's example (the fixture
`tests/unit/fixtures/schemas/event/valid_rule-block.json` is this line, spelled as the writer
emits it, and the `story` and `cwd` fields ride in the schema's properties):

```json
{"v":1,"ts":"2026-11-24T09:31:12.512Z","type":"rule.block","severity":"block",
 "session_id":"sess_9f83ab","agent_type":"vsdd-factory:implementer","agent_id":"agent-7",
 "event":"PreToolUse","tool":"Edit","ms":9,"rule":"tests-first","code":"no_red_evidence",
 "id":"b-7f3a2c","reason":"src/lib.rs is product source in story S-1.02, and no failing test
 run is recorded for that story.","fix":"write the failing test, then run the red gate: vsdd
 gate red --story S-1.02","target":"/repo/.worktrees/S-1.02/src/lib.rs","story":"S-1.02",
 "cwd":"/repo/.worktrees/S-1.02"}
```

Allowed calls are not logged one by one; that would be most of the file and nobody reads it. Generic
tool and cost figures come from Claude Code's own telemetry. Setting `VSDD_FACTORY_HOOKS_DEBUG=1` logs
every call as `runner.call` with its duration, for diagnosis.

## Hygiene

File contents are never logged. Every string field passes through a redactor that masks `NAME=value`
pairs with secret-shaped names and common token formats; a command is then cut to 200 characters (the
redact-then-cut order keeps secret material out of the 200-character prefix — finding SL1-21). In a
hook call, before both, the call's own secret values — of each environment variable whose name is
secret-shaped and whose value is 8 characters or more, raw and percent-encoded — are masked in every
field of the event; events a tool writes through `EventLog` directly carry only the redactor's
shapes. The value of a secret-bearing header (a name that is or ends in api-key, authorization,
cookie or auth-token) is masked from the first character behind its colon to the quote that closes
its argument, else to its line's end; and the token formats are read over the text as it came, so
that the scheme word `Bearer` (so capitalised), white space (a line end among it) and sixteen or
more token characters are masked together even where the header's, a flag's or an assignment's rule
took the scheme word first. The redactor does not read through a character that stands inside a
secret-shaped string: where a colour's escape sequence, a zero-width space, a soft hyphen or a
direction mark stands inside a token, or a quote opened before a value is never closed, part or all
of the string is logged unmasked (a named limit of 1.0). Nor does it mask a url's password, the
value of a secret-shaped name that is not one plain run behind an equals sign (a command
substitution, white space around the sign, a colon in its place, a quoted key of a JSON object, a
value cut by a line continuation), the value behind a basic-auth flag (`-u`, `--user`, `-U`,
`--proxy-user`) with no user name before the colon, save the long spelling joined by `=`, a token of
the forge's short form written directly behind another of that form, save a personal-access one
behind one of another prefix, or a token written in two pieces that a shell joins. Wherever the
header's own rule reads a secret-bearing header's name and its colon in the text as it was typed,
the value behind them is masked — also where an earlier rule's cut runs through the name, behind
the short spellings of the user flags among them, where the event log now masks more than it did;
behind the long spellings followed by a blank, the value's cut itself stops before a name glued
inside it, so the name stands for the header's rule. A secret-bearing header's name standing
inside another header's value is characters of that value: the header's rule reads it there, and
no value behind a name nested so is promised beyond what that read masks. No mask of the redactor
is taken away by another of its rules: its pipeline is run once more with the basic-auth rule's
short arm alone — the long arm cuts where the short arm cut nothing, and a cut can change what
the later rules find — and what that run masks is joined to the answer, so the cure's rules can
only add a mask. Nothing further is promised (named limits of 1.0). Files
older than `log_retention_days` (default 30) are deleted at session end. If a day's file passes
20 MB, only blocks and errors are written for the rest of the day.

## Explaining a block

Every block has an id that appears in the message the model sees and in the log; an example of
`vsdd explain`'s output is at [[command:explain]].

`vsdd explain --last` shows the most recent block of the current project (D6: `explain` prints UTC;
the `Looked at:` line needs a fact the log line carries in `looked`). `vsdd events schema` prints
the JSON Schema that the writer validates against, so the documented schema cannot drift from the
code.

The event log directory is one of the runner's needs on the state design (need S2): both it and the
runner's own records directory must be in a path class with `write = "code"`
([[table:path-classes]]).
