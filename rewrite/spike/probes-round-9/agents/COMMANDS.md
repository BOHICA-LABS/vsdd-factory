# Platform probes, round 9, group agents — method and commands

2026-11-26, Claude Code 2.1.332 (`claude --version`, `~/.local/bin/claude`), macOS 26.5.2
(Darwin 25.5.0, arm64), git 2.50.1 (Apple Git-155). Machine load 150–300 as warned. Fifteen
headless sessions, no interactive session, no leg skipped. Scratch directory
`~/.vsdd-probes/round-9-agents.j3AMY7e/` (deleted after copying; see the last section). Projects
`prA`, `prA0` (git: `git init -b main`, one empty commit, local identity
`Round Nine Agents <round9-agents@example.invalid>`), `prB`, `prC`, `prD`, `prE1`, `prE2`
(plain directories), all under the scratch directory. `prB` carries `.mcp.json` declaring the
project-scope stdio server `storybook` (the probe stub `mcpstub.py`: tools `ping` → `PONG-9`,
`echo`); the plugin carries the same stub as a plugin `.mcp.json`.

The plugin `p9` (manifest `.claude-plugin/plugin.json`, name `p9`): whole-payload logger
`hooks/runner.py` on `SessionStart`, `PreToolUse`, `PostToolUse`, `SubagentStop`, `SessionEnd`
(record `{"ts", "payload", "probe"}` to `P9_LOG`), and `hooks/allow.py` answering every
`PreToolUse` with `permissionDecision: allow` when `P9_ALLOW=1` (both proven in round 8).
Agents: `worker` (`Bash, Read, Write, Edit, Glob, Grep, Agent`), `leaf` (`Bash, Read`),
`disc` (no tools line), `quota` (`tools: "Read, mcp__plugin_p9_storybook__ping"`, quoted),
`quotb` (`tools: "Read, mcp__storybook__ping"`, quoted), `researcher` (`Read, Bash`; body reads
`${CLAUDE_PLUGIN_ROOT}/methods/research.md`); skill `fsk` (forks `p9:researcher`);
command `mark`; `bin/probe-marker`. Every agent file: `model: sonnet`, `effort: low`.

Canonical session (`scripts/run-session.sh LEG PROJECT PROMPTFILE TOOLSLIST BUDGET`):

```
cd "$PROJECT"
env CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 P9_ALLOW=1 P9_LOG="$S/logs/$LEG.jsonl" \
  claude -p "$(cat "$PROMPTFILE")" \
  --plugin-dir "$S/plugin" --permission-mode default \
  --allowedTools "$TOOLS" \
  --settings '{"sandbox":{"enabled":false}}' \
  --setting-sources project,local --strict-mcp-config \
  --model sonnet --effort low --max-budget-usd "$BUDGET" \
  --output-format json < /dev/null > "$S/logs/$LEG-result.json"
```

Environment of every probe session: the launching session's variables named `CLAUDECODE` or
`CLAUDE_*` were removed first, each launcher unsetting all of
`CLAUDE_CODE_AUTO_MODE_SERVER, CLAUDE_CODE_BRIDGE_SESSION_ID, CLAUDE_CODE_CHILD_NOTES_DIR,
CLAUDE_CODE_CHILD_SESSION, CLAUDE_CODE_ENTRYPOINT, CLAUDE_CODE_EXECPATH,
CLAUDE_CODE_MAX_OUTPUT_TOKENS, CLAUDE_CODE_MAX_THINKING_TOKENS, CLAUDE_CODE_MESSAGING_SOCKET,
CLAUDE_CODE_MESSAGING_TOKEN, CLAUDE_CODE_SESSION_ATTENDED, CLAUDE_CODE_SESSION_ID,
CLAUDE_EFFORT, CLAUDE_PID, CLAUDECODE` plus the `ANTHROPIC_*` ones — except in the legs that
study the environment itself (P9-16), where the set removed is the leg's independent variable.
Names only were ever recorded; no value of any of these variables appears in a command, file or
result here. `ANTHROPIC_*` names present in the launching shell: none.

| Leg | Sessions | Prompt and differences | Known cost |
|---|---|---|---|
| P9-1 `9a-isolated` | `prA` | One Agent dispatch, `subagent_type "p9:worker"`, `isolation "worktree"`, inner task: one Bash (`echo PWD9=$(pwd); echo TOP9=$(git rev-parse --show-toplevel); echo BR9=$(git branch --show-current); git worktree list`) then `Write wt-report.md`; tools `Agent` | $0.103 |
| P9-1 `9b-control` | `prA0` | Same, no `isolation` parameter | $0.085 |
| P9-5 `9c-mcp-plugin` | `prB` | Three dispatches: `p9:disc` calls both MCP spellings; `p9:quota` and `p9:quotb` (quoted tools lines) Read then ping; `--strict-mcp-config` on | envelope lost |
| P9-5 `9d-mcp-nonstrict` | `prB` | `p9:disc` calls `mcp__storybook__ping`, then `mcp__plugin_p9_storybook__ping`; launcher without `--strict-mcp-config`; tools `Agent Read ToolSearch` | $0.149 |
| P9-5 `9h-mcp-quoted` | `prB` | `p9:quotb` and `p9:quota` as in 9c, without `--strict-mcp-config` | $0.081 |
| P9-6 `9e-fsk-model` | `prC` | "Use the Skill tool to invoke the plugin skill p9:fsk"; the skill forks `p9:researcher`; tools `Agent Read Skill Bash` | $0.058 |
| P9-6 `9f-fsk-typed` | `prC` | Prompt is `/p9:fsk` (typed) | $0.033 |
| P9-15 `9g-chain` | `prD` | `p9:leaf` dispatch; then one Bash call `bash launch-runners.sh runners-r9` which dispatches two concurrent headless runners (`claude -p` children, own `P9_LOG`, one Bash each: `cat q<N>.txt` + `printenv` name census) | $0.075 |
| P9-15 `9i-grandchild` | `prD` | `p9:worker` dispatch whose task is one `p9:leaf` dispatch (main → worker → leaf), run with the cleaned environment | $0.053, budget cap hit |
| P9-16 `16a/16c-inherit(2)` | `prE` | Two replicated inherited-environment sessions (nothing removed): one Bash `which -a probe-marker; echo "BINRC9=$?"; PATH entry count; round-9-agents membership count`, then the name census (`printenv \| grep -E '^(CLAUDECODE\|CLAUDE_)' \| cut -d= -f1`) | $0.061 |
| P9-16 `16b/16d-clean(2)` | `prE` | Same, all fifteen names removed | $0.077 |
| P9-16 `16e/16f-mark-(inherit,clean)` | `prE1`, `prE2` | Prompt `/p9:mark`; the command's Bash is `echo CMD-MARKER-R9 >> cmdlog9.txt; which -a probe-marker \|\| echo NOBIN9` | $0.070 |

`scripts/run-envprobe.sh LEG SETFILE [PROMPTFILE] [PROJECT]` removes exactly the names of
`SETFILE` (one per line; `envsets-set-all.txt` holds the fifteen) and runs the same flag set;
`scripts/run-session-nonstrict.sh` is the launcher without `--strict-mcp-config`. The runner
children of `9g` carry `--allowedTools "Bash"`, budget 0.05, and their own `P9_LOG`
(`RL1.jsonl`, `RL2.jsonl`). Costs sum to $0.84 known (9c's envelope was lost — its launch
overlapped the rewriting of the launcher script; the hook log is complete, 31 records).

Every folder of a leg here holds that leg's evidence as JSONL of selected hook records
(hook-side only, no session transcript): every Agent/Skill dispatch (`PreToolUse` payload),
the discriminating tool calls (`PreToolUse`/`PostToolUse` for Bash, Read, Write, ToolSearch and
`mcp__*`), and per agent stop a reduced `SubagentStop` record (`agent_type`, `agent_id`, `cwd`,
first 160 characters of `last_assistant_message`). Home paths are written `~`, the
platform's project-folder slugs appear with the home name replaced, session and agent
identifiers are shortened to their first eight characters, and `credential_expires_at` is
removed throughout. Nothing of the person's configuration was read, copied, printed or
installed to; no plugin, marketplace or MCP server was registered outside the scratch
directory.
