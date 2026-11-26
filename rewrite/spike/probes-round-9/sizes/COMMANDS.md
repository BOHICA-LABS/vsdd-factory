# Platform probes, round 9 — group "sizes": commands

2026-11-26, Claude Code 2.1.332 (`claude --version`), macOS 26.5.2 (Darwin 25.5.0, arm64), git 2.50.1
(Apple Git-155). Legs P9-11, P9-12, P9-13. Scratch directory `~/.vsdd-probes/round-9-sizes.kin5Be/`
(deleted after the round; the exact plugin that ran is under `plugin-files/`). One scratch git project
(`project/`: `git init -b main`, one commit of `README.md`, local git identity `probe` with a placeholder address,
no `.claude/` directory, no settings file). Seven headless sessions in all (three for P9-11, two for
P9-12, one for P9-13, one preliminary; see RESULTS.md), all `claude -p`, standard input `/dev/null`.
No plugin or marketplace was installed or registered; the plugin was loaded with `--plugin-dir` only.

## Environment of every probe session

Every session was started with the launching shell's variables of these names removed with `env -u`
(names only; values were never printed): ANTHROPIC_CUSTOM_HEADERS, CLAUDE_CODE_AUTO_MODE_SERVER,
CLAUDE_CODE_BRIDGE_SESSION_ID, CLAUDE_CODE_CHILD_NOTES_DIR, CLAUDE_CODE_CHILD_SESSION,
CLAUDE_CODE_ENTRYPOINT, CLAUDE_CODE_EXECPATH, CLAUDE_CODE_MAX_OUTPUT_TOKENS,
CLAUDE_CODE_MAX_THINKING_TOKENS, CLAUDE_CODE_MESSAGING_SOCKET, CLAUDE_CODE_MESSAGING_TOKEN,
CLAUDE_CODE_SESSION_ATTENDED, CLAUDE_CODE_SESSION_ID, CLAUDE_EFFORT, CLAUDE_PID, CLAUDECODE.
`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` was set on purpose, with the probe's own variables
(`P9_LOG`, `P9_WFDIR`, `P9_SNAP`).

Canonical session (`run-leg.sh LEG COMMAND BUDGET`; P9-11's `run-P9-11.sh` was the same without
`P9_SNAP`):

```
cd "$S/project"
env -u <each name above> CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 \
  P9_LOG="$S/logs/<L>.jsonl" P9_WFDIR="$S/plugin/workflows" P9_SNAP=1 \
  claude -p "<command>" \
  --plugin-dir "$S/plugin" \
  --permission-mode default \
  --allowedTools "Workflow Agent Bash Read Glob Grep" \
  --settings '{"sandbox":{"enabled":false}}' \
  --setting-sources project,local --strict-mcp-config \
  --model sonnet --effort low --max-budget-usd <BUDGET> \
  --output-format json < /dev/null > "$S/logs/<L>-result.json" 2> "$S/logs/<L>-stderr.txt"
```

## The plugin `p9s`

Manifest `.claude-plugin/plugin.json` (name `p9s`); `agents/worker.md` (tools `Bash, Read, Glob, Grep`,
sonnet, effort low); `hooks/hooks.json` wiring `PreToolUse` and `PostToolUse` with matcher `Workflow`
to `hooks/run.sh` → `hooks/runner.py` (stdlib only, via `uv run --script`). The runner logs the WHOLE
payload of every event to `P9_LOG` and computes in-hook: `tool_input` keys; with `P9_WFDIR` set, on
`PostToolUse` of `Workflow`, the sha256 and length of `tool_input.script` as UTF-8, those of every
`*.js` in the plugin's `workflows/`, equality, and the code points above 127 of each; with `P9_SNAP=1`,
listings of the session folder's `workflows/`, `workflows/scripts/`, `subagents/workflows/` and the
whole of every `workflows/wf_*.json` found. `bin/register` printed `bytes=<wc -c>` and a sha256 of
standard input (its sha half was void: it read the consumed pipe; see RESULTS.md, P9-12).

The platform created an empty plugin data directory `~/ .claude/plugins/data/p9s-inline/` for the
`--plugin-dir` plugin (see RESULTS.md §4).

## Workflows

- `workflows/uni.js` (P9-11): the `meta` literal named `uni`, then the `PRELUDE_MARKERS` lines of
  `next/tools/build.py` around the bytes of `next/workflow-lib/prelude.js`, composed with the same
  `_replace_between`/`insert_after_meta` operations the build performs; then one step of `p9s:worker`
  (one Bash `echo`, schema `{out: string}`). 105,895 bytes; code points above 127: 183 (×2), 8212
  (×2). Syntax-checked as transformed JavaScript (`node --check`). Shipped here as 8 byte-exact parts
  (`plugin-files/uni.js.part01`–`part08`, concatenate in order; `uni.js.parts.sha256` holds the
  per-part and total digests).
- `workflows/resA.js`, `workflows/resB.js` (P9-12): step MAKE (schema `{payload: string}`) told to
  `cat "$S/project/bigA.txt"` (49,000 bytes) or `bigB.txt` (52,000 bytes) and return its whole stdout
  as `payload`; then the script measures `payload.length` and a positional checksum
  (`sum(prev*31+code) mod 99991`), and step RELAY feeds the payload to `bin/register` through a quoted
  heredoc. The payload files: lines `R9PAYLOAD L#### ` + 83 letters + newline = 100 bytes/line, 490
  and 520 lines, ASCII only, no quote, `$` or backslash.
- `workflows/sch.js` (P9-13): three no-tool steps of `p9s:worker` with the schema
  `{type: 'object', properties: {config: {type: 'object', properties: {tier_override: {oneOf:
  [{type: 'null'}, {type: 'object', properties: {model: {type: 'string'}, effort: {type: 'string'}},
  required: ['model', 'effort']}}]}, required: ['tier_override']}}, required: ['config']}`;
  step NULL-V returns `tier_override: null`, OBJ-V the object, STRING-CONTROL the string `"none"`
  (the negative control).

## Sessions

| Leg | Session | Command | Cost |
|---|---|---|---|
| P9-11 attempt 1 | `7654bd4b` | `/p9s:uni` | $0.056 |
| P9-11 attempt 2 | `e6691aee` | same | $0.055 |
| P9-11 (final) | `3462894a` | same | $0.068 |
| P9-12A | `921ba476` | `/p9s:resA` | $0.379 |
| P9-12B | `d184bbe7` | `/p9s:resB` | $0.312 |
| P9-13 | `5183b365` | `/p9s:sch` | $0.077 |

About $0.95 in all. Attempts 1 and 2 of P9-11 do not weaken the leg: attempt 1 ran before the hook
manifest was moved to `hooks/hooks.json` (no hook fired; the workflow itself completed), attempt 2's
runner filed the payloads one level deep (`payload.event`), which the digests were recomputed from
offline before the clean rerun.

## Evidence transformation

Hook-log copies (`hooklog-partNN.jsonl`): split at record boundaries under 15,000 bytes; any string
longer than 2,000 characters becomes `{"truncated_of_bytes": n, "head": first 300}` (the launched
`script` and the step payloads travel in that form; the digests, lengths and code points stand in the
runners' `probe` blocks). Absolute home paths fold to `~`; the home directory's name inside the
platform's project-folder slugs becomes `HOME-NAME`. `credential_expires_at` is dropped from result
envelopes. Result envelopes carry only identifying fields (session id, cost, result text). Step
records (`step-records.jsonl`, `structured-output-records.jsonl`) hold the probe's own tool calls only;
`run-record.json` and `run-journal.jsonl` are the platform's own records for the scratch sessions,
folded. No transcript whole, no terminal capture, no value of any environment variable.
