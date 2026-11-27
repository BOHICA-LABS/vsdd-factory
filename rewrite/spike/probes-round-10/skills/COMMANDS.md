# Platform probes, round 10 — skills group: method and commands

2026-11-27 12:59 to 13:09, Claude Code 2.1.332 (`claude --version` in the launching step's shell),
macOS 26.5.2 (Darwin 25.5.0, arm64), load average 430 to 491. Five headless sessions under
`~/.vsdd-probes/round-10-skills.cW0vGz/` (`$S`), projects `pr-sk`, `pr-wf`. No interactive session,
no tmux. Legs: P10-1 (cases 1, 2, 3: `m1`, `m2`, `m3`) and P10-10 (`t1`, `t1b`), the skills group's
rows of RESOLUTIONS 5.

Every session: `--plugin-dir $S/plugin --permission-mode default --allowedTools <below>
--settings '{"sandbox":{"enabled":false}}' --setting-sources project,local --strict-mcp-config
--model sonnet --effort low --max-budget-usd <below> --output-format json`, standard input
`/dev/null`, launched through `launch.sh` (kept here), which strips every variable of the launching
step's shell whose name matches `^CLAUDE` before `env` starts the session and records the removed
names only (`$S/logs/<leg>-envnames.txt`; no value of any variable is recorded anywhere). The same
fifteen names in every leg: CLAUDECODE, CLAUDE_PID, CLAUDE_EFFORT, CLAUDE_CODE_AUTO_MODE_SERVER,
CLAUDE_CODE_BRIDGE_SESSION_ID, CLAUDE_CODE_CHILD_NOTES_DIR, CLAUDE_CODE_CHILD_SESSION,
CLAUDE_CODE_ENTRYPOINT, CLAUDE_CODE_EXECPATH, CLAUDE_CODE_MAX_OUTPUT_TOKENS,
CLAUDE_CODE_MAX_THINKING_TOKENS, CLAUDE_CODE_MESSAGING_SOCKET, CLAUDE_CODE_MESSAGING_TOKEN,
CLAUDE_CODE_SESSION_ATTENDED, CLAUDE_CODE_SESSION_ID. The one variable every session adds itself:
CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0; the logger's P10_LOG names its own hook-log file. No other
variable was kept or studied.

Plugin `p10` (exact copy under `plugin-files/`): the whole-payload logger `hooks/logger.py` on
SessionStart, UserPromptExpansion, PreToolUse, PostToolUse and SubagentStop — each record
`{"ts", "pid", "payload"}`, the home directory written as `~` at source, string values of keys
whose name holds token, key, secret or headers scrubbed, `credential_expires_at` dropped; no
permission decisions. Skills `msk` (typed main-session, `disable-model-invocation: true`),
`mvsk` (model-visible), `frk` (typed `context: fork`, `agent: p10:researcher`); agent `researcher`
(tools `Bash, Read`), agent `worker`; command `args` (drives the Workflow tool); workflow `wfargs`
(one step, agent `p10:worker`, schema `{out}`). Arguments everywhere: `open x -- a "b"`.

The projects: `git init -b main`, one commit, local identity, signing off; no `.claude/` directory,
no settings file, no CLAUDE.md in either project.

Canonical session (`launch.sh LEG PROJECT PROMPTFILE TOOLS BUDGET`):

```
cd "$PROJECT"
env -u <each of the fifteen names> \
  CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 P10_LOG="$S/logs/$LEG.jsonl" \
  claude -p "$(cat "$PROMPTFILE")" --plugin-dir "$S/plugin" --permission-mode default \
  --allowedTools "$TOOLS" --settings '{"sandbox":{"enabled":false}}' \
  --setting-sources project,local --strict-mcp-config --model sonnet --effort low \
  --max-budget-usd "$BUDGET" --output-format json < /dev/null \
  > "$S/logs/$LEG-result.json" 2> "$S/logs/$LEG-stderr.txt"
```

| Leg | Session | Prompt | allowedTools | Budget | Cost | RC |
|---|---|---|---|---|---|---|
| P10-1 `m1` | `95fb0190` | `pm1.txt`: `/p10:msk open x -- a "b"` | `Bash(echo *)` | 0.12 | $0.034 | 0 |
| P10-1 `m2` | (envelope) | `pm2.txt`: call the Skill tool on `p10:mvsk`, args exactly `open x -- a "b"` | `Skill Bash(echo *)` | 0.15 | $0.027 | 0 |
| P10-1 `m3` | `425e1f6b` | `pm3.txt`: `/p10:frk open x -- a "b"` | `Agent Bash(echo *)` | 0.15 | $0.014 | 0 |
| P10-10 `t1` | `21dc5dfa` | `pt1.txt`: `/p10:args open x -- a "b"` | `Workflow` | 0.12 | $0.063 | 0 |
| P10-10 `t1b` | `2133eccf` | as `t1`, repeat under load | `Workflow` | 0.12 | $0.055 | 0 |

About $0.19 in all. Deviation worth naming: in `t1` the model passed an inline `script` field to
the Workflow tool (its own one-step rewrite of `wfargs`) although the prompt forbade it; its
`args` field and the run record are recorded all the same, so the leg answers through both
transport routes. `t1b` is the clean repeat. No session died on its budget; no permission denial
in any envelope (`permission_denials` empty everywhere).

Under the person's configuration the platform created, for these scratch projects only: the two
project session folders `~/.claude/projects/-Users-{user}--vsdd-probes-round-10-skills-cW0vGz-pr-sk/`
(three session transcripts, the `m3` subagent transcript and meta, an empty `memory/` directory) and
`…-pr-wf/` (two session transcripts, each session's `workflows/wf_<run id>.json` run record,
`workflows/scripts/` saved script, `subagents/workflows/…` journals and agent files, an empty
`memory/` directory). Left in place: the session folders and their workflow state. Removed, as the
round's rules direct: the two empty `memory/` directories the platform created for the scratch
projects. Also left in place, empty: `~/.claude/plugins/data/p10-inline/` and
`~/.claude/plugins/data/p10s-inline/`. No trust entry was sought, no memory or plan file was
created, nothing was installed or registered. `$S` keeps the unsanitized originals until this
folder's check passes, then is deleted whole, as rounds before did.

Copies here: per leg the hook log (`hooklog-<leg>-part01.jsonl`, one part each, under 6 KB), the
result envelope trimmed to its evidentiary fields (`envelope-<leg>.json`: session id, turns,
duration, cost, result, denials, terminal reason; the raw envelope with its usage blocks stays in
`$S`), the prompt (`prompt-<leg>.txt`); for P10-1 the extracted delivery records
(`delivery-records.json`, excerpts only, never a whole transcript); for P10-10 the Workflow tool
inputs and trimmed run records (`run-records.json`). Envelope transcripts and result texts carry
probe text and `~` paths only; hook-log lines may exceed 400 characters, nothing else.
