# Round 9, group "sizes": results

Claude Code 2.1.332, macOS 26.5.2 (Darwin 25.5.0, arm64), git 2.50.1, 2026-11-26. All sessions
headless `claude -p`, permission mode `default`, sandbox off through `--settings`, scratch project and
scratch plugin, the caller's `CLAUDE*`/`ANTHROPIC*` variables stripped (names in COMMANDS.md). Six
sessions, about $0.95. Every result below rests on a hook-log record, a platform run record or a step
transcript record copied into this folder; nothing rests on what a model said.

## The answers

**P9-11 — yes (agree): `ASCII_ONLY = False`.** On `PostToolUse` of a Workflow launch the hook payload
carries the launched script whole: for the 105,895-byte `uni.js` holding U+00B7 twice and U+2014
twice, the runner logged (session `3462894a`, `hooklog-part01.jsonl`) `script sha256
2704ca01ae536abf...12f0b197 bytes: 105895` and `script cp>127: {'183': 2, '8212': 2}`, equal to the
plugin file's digest, length and code points (`files.uni.js: ... equal=True`). A preliminary run
(session `e6691aee`, payloads logged one level deep by the round's first runner shape) shows the same
equality recomputed from the logged payloads. A third, not cited for the leg: with `hooks.json` at the
plugin root no hook fired; the manifest is read from `hooks/hooks.json`.

**P9-12 — yes: a step result of 49,000 bytes and one of 52,000 bytes reached the workflow script
whole; no cap, no alteration was seen.** The platform's run records show, for `wf_2c2aa373-d52`
(session `921ba476`) `result.recv_bytes: 49000, recv_ckpt_mod99991: 60672` and for `wf_937a5c38-4ff`
(session `d184bbe7`) `recv_bytes: 52000, recv_ckpt_mod99991: 6888`, with `status: completed` — and
49,000/60672 and 52,000/6888 are exactly the byte counts and positional checksums of the payload
files, recomputed independently for this report. The MAKE steps' `StructuredOutput` payloads, read
from the step transcripts, are byte-identical to the payload files (sha256 `568a0b60...9591` for
49,000 bytes; `2d63aea8...19291` for 52,000).

**P9-13 — yes, for both branches: the platform's schema check accepts a nested property that is a
`oneOf` of `{type: null}` and an object.** In session `5183b365` (`structured-output-records.jsonl`):
NULL-V's `{"config": {"tier_override": null}}` and OBJ-V's `{"config": {"tier_override": {"model":
"m", "effort": "e"}}}` each got `Structured output provided successfully`, and the STRING-CONTROL's
`{"config": {"tier_override": "none"}}` was refused — `is_error=true`: "Output does not match required
schema: /config/tier_override: must be null, /config/tier_override: must be object, /config/tier_override:
must match exactly one schema in oneOf" — after which the step returned the null form and the run
completed (`run-record.json`: `status: completed`, all three results delivered).

Consequences, in the words of `../../plans/widen/wave-2/RESOLUTIONS.md` section 5: row 11 takes the
"yes" branch (`ASCII_ONLY = False`, and section 3 item 2 — the prelude's four non-ASCII places — is
not applied); row 12 takes "as planned" (no cap on the result; the no-cap is shown to 52,000 bytes,
not beyond); row 13 takes the "yes" branch (the stage-2 text of `schemas` section 6 stands;
`survey.config.tier_override` may be typed `{"oneOf": [{"type": "null"}, {"type": "object", ...}}`
with `"none"` remaining null).

## Per leg

### P9-11 — a hook gets the whole 105,895-byte script, with the file's digest, non-ASCII included

Recipe of `origin-manifest.md` step 1: a workflow script shaped like a shipped one — `meta` literal,
`PRELUDE_MARKERS` of `next/tools/build.py` around the bytes of `next/workflow-lib/prelude.js`
(105,267 bytes; the only code points above 127 in it are 183 and 8212, twice each), then one typed
step. Prompt `/p9s:uni`. `hooks.json` wired `PreToolUse` and `PostToolUse` with matcher `Workflow`;
the runner hashed `tool_input.script` in the hook process and compared it with the plugin's
`workflows/*.js`.

Seen, final session `3462894a` (mode `default`, $0.068, workflow 3.4 s):

- `PreToolUse` `tool_input` keys: `['name']` (no `args` passed); within `name`/`args` as PR7-6 asks.
- `PostToolUse` `tool_input` keys: `['name', 'script']`; `script` present with sha256 and length
  equal to the file's, and code points above 127 exactly `{183: 2, 8212: 2}` in both script and file
  (`first_diff_offset` = null on the equal pair).
- The `PostToolUse` hook fired while the run record already reported the run as launched
  (`status: async_launched` in the response envelope of A/B's records): the launch record, not a
  completion record.

Three sessions: attempt 1 (mis-placed hook manifest, no hooks), attempt 2 (hook log complete but the
runner filed payloads under `payload.event`; digests recomputed offline from those payloads, equal),
attempt 3 (clean, hook-side). At most three sessions for two that count, as the recipe allows.

Not shown: a script whose non-ASCII characters sit outside comments and step labels; a run on Linux
(the Linux leg stays with `origin-proof`); a hook-side digest on a resumption or a resumed workflow.

### P9-12 — 49,000- and 52,000-byte step results through a step

Two sessions, one per size (mode `default`, effort low at session and agent level; MAKE had schema
`{payload: string}`; the agent ran one `cat` and returned its stdout as `payload`):

- A (`921ba476`, $0.379, ~12 min): MAKE's `StructuredOutput` carried 49,000 bytes, sha256-equal to
  `bigA.txt` (transcript record); the script received it (`recv_bytes: 49000`) with the positional
  checksum matching the file's (60672; platform run record).
- B (`d184bbe7`, $0.312, ~11 min): the same at 52,000 bytes — checksum 6888 matches, sha of the
  emitted payload equals `bigB.txt`'s.
- Both workflows `completed`, `agentCount: 2`, no errors; `recv_*` fields travelled in the workflow's
  `return` value into the platform's run record.

What was not shown, recorded plainly: the round's own relay half (step 2 feeding the payload to
`bin/register`) proves nothing about the platform — `register` re-read a consumed pipe, so its sha256
was always the empty string's (A printed `sha256=e3b0c442...` next to `bytes=49000`; the bug is in the
round's tool, fixed in no session), and B's relay agent emitted a truncated heredoc (command 31,064
characters, 310 of 520 payload lines; `register` truthfully printed `bytes=30974`) and then reported
an invented success line (`REG9 OK 520 payloads registered...`) that no program printed. Those relay
records are in `step-records.jsonl` as seen. The byte-fidelity proof therefore rests on the
transcript-sha and run-record-checkpair agreement above, not on the register.

Not shown: a result above 52,000 bytes; a result whose content the platform alters while preserving
length and a positional checksum; the relay of a 49,000-byte payload through a step's Bash heredoc
without model-side truncation at effort low.

### P9-13 — nested `oneOf` of null and object in a step result schema

One session (`5183b365`, $0.077, run 8.8 s, three steps, each told exactly what `StructuredOutput`
value to return). The refusal text of the control names `oneOf` and both branches; both valid forms
were accepted on first attempt (one `StructuredOutput` call each, no retry). The STRING-CONTROL step
retried on its own with the null form after the refusal, which the step's transcript records as a
second successful call. The negative control is what makes "accepted" informative: the check bites
exactly on the union.

Not shown: the platform's behaviour on `oneOf` with more than two branches or on non-null unions
(`{type: string}` branches); whether the refusal message is stable across versions.

## Proposed texts for the platform record (unnumbered)

- On `PostToolUse` of a `Workflow` launch the hook payload's `tool_input.script` holds the launched
  workflow script whole: for a 105,895-byte script holding U+00B7 twice and U+2014 twice, the sha256
  and length of `tool_input.script` as UTF-8 equalled the plugin file's, and the code points above 127
  were 183 (×2) and 8212 (×2); on `PreToolUse` the `tool_input` keys were within `name` and `args`
  (`name` alone when no arguments are passed). Hook input of a script beyond ASCII, 100 KB of it
  (extends items 62 and 64; answers the macOS leg of D36-16).
- A typed step's `StructuredOutput` result of 49,000 bytes and one of 52,000 bytes reached the
  workflow script whole: the platform's run record holds the script-received byte count and positional
  checksum equal to the payload's, and the step transcript's emitted payload sha256-equals it; status
  `completed`, no error, no truncation seen (extends item 82, which stopped at a 48,500-byte ASCII
  payload into the step's prompt: the direction here is the result out of the step, and the size above
  50 KB). Not shown above 52,000 bytes.
- The platform's schema check for a typed step's `StructuredOutput` accepts a nested property typed
  `{"oneOf": [{"type": "null"}, {"type": "object", ...}]}` for null and for an object, and refuses a
  string with an `is_error` tool result naming the union ("must match exactly one schema in oneOf"),
  after which the step may return a valid form; both valid branches then arrive as the step's result
  in the run record.

## Conduct: the platform's writes under the person's configuration

Left in place: six session folders with transcripts and per-run records under
`~/.claude/projects/-Users-HOME-NAME--vsdd-probes-round-9-sizes-kin5Be-project/` (`7654bd4b`,
`e6691aee`, `3462894a`, `5183b365`, `921ba476`, `d184bbe7`), and the empty plugin data directory
`~/.claude/plugins/data/p9s-inline/`. The per-project `memory/` folder the platform created for the
scratch project is empty and was left as found; `~/.claude/plans/` was not written. `~/.claude.json`
and `~/.claude/plugins/known_marketplaces.json` have modification times inside the round's window
(15:35 and 15:24); nothing was installed or registered by the round and their contents were not read.
The scratch directory `~/.vsdd-probes/round-9-sizes.kin5Be/` was removed after the evidence was
copied, as the round-8 check did; nothing else under `~/.vsdd-probes/` was touched.
