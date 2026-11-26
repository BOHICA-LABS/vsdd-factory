# Platform probes, round 9 — tools group: method and commands

2026-11-26, Claude Code 2.1.332 (`claude --version` in the launching step's shell), macOS 26.5.2
(Darwin 25.5.0, arm64). Sixteen headless sessions under `~/.vsdd-probes/round-9-tools.HqTPjl/`
(`$S`), projects `pr-ed`, `pr-ss`, `pr-web`, `pr-cmd`, `pr-bin`. No interactive session, no tmux.
Legs: P9-3, P9-4, P9-7, P9-8 (the tools group's rows of RESOLUTIONS 5) and P9-16 (the
environment-variable question; not one of the table's rows).

Every session: `--plugin-dir $S/plugin --permission-mode default --setting-sources project,local
--strict-mcp-config --model sonnet --effort low --max-budget-usd N --output-format json`, standard
input `/dev/null`, launched through `scripts/launch.sh` (a copy of this folder's `scripts/`), which
strips every variable of the launching step's shell whose name matches `^CLAUDE` before `env`
starts the session, and records the removed names only (logs/`<leg>`-envnames.txt; no value of any
variable is recorded anywhere). The step shell's fifteen names: CLAUDECODE, CLAUDE_PID,
CLAUDE_EFFORT, CLAUDE_CODE_AUTO_MODE_SERVER, CLAUDE_CODE_BRIDGE_SESSION_ID,
CLAUDE_CODE_CHILD_NOTES_DIR, CLAUDE_CODE_CHILD_SESSION, CLAUDE_CODE_ENTRYPOINT,
CLAUDE_CODE_EXECPATH, CLAUDE_CODE_MAX_OUTPUT_TOKENS, CLAUDE_CODE_MAX_THINKING_TOKENS,
CLAUDE_CODE_MESSAGING_SOCKET, CLAUDE_CODE_MESSAGING_TOKEN, CLAUDE_CODE_SESSION_ATTENDED,
CLAUDE_CODE_SESSION_ID. Each leg lists the names it removed. The one variable every session adds
itself: CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0.

Plugin `p9t` (copy under `plugin-files/`, manifest `.claude-plugin/plugin.json`): the whole-payload
logger `hooks/runner.py` on SessionStart, UserPromptExpansion, PreToolUse, PostToolUse and
SubagentStop — each record `{"ts", "pid", "payload"}`, no environment values; `hooks/stdecho.sh`
(printer of two plain lines when P9T_STDOUT=1); `hooks/allow.py` (answers every PreToolUse with
`permissionDecision: allow` when P9T_ALLOW=1); `hooks/boom.sh` (exit 2 on UserPromptExpansion when
P9T_BOOM=1); `hooks/slow.sh` (sleep 60 under the entry's `timeout: 3`, no `onFailure`, when
P9T_SLOW=1); agents `web-worker` (tools `Bash, Read, Glob, WebFetch, WebSearch,
mcp__p9stub__echo`), `web-any` (no tools line) and `env-worker` (tools `Bash`), all sonnet, effort
low; commands `nop`, `boom`; `bin/binmarker` (echoes BINMARKER-R9-FOUND). MCP server: the stub
`scripts/mcp_stub.py` (stdio, one tool `echo`), carried to the sessions of P9-4 by `--mcp-config`
`scripts/mcp-servers.json`. The earlier plan to declare it in `pr-web/.mcp.json` was dropped after
the w1 run: a project `.mcp.json` server loaded (initialize, tools/list) but the agent saw no MCP
tool, consistent with a project-server approval no headless session can grant; flag-carried
servers need no approval.

Canonical session (`scripts/launch.sh LEG PROJECT PROMPTFILE SETTINGS|- TOOLSLIST|- BUDGET
EXTRA_ENV|- KEEP_NAMES|- [EXTRA_ARGS…]`):

```
cd "$PROJECT"
env [-u NAME ...] CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 P9T_LOG="$S/logs/$LEG.jsonl" [EXTRA_ENV] \
  claude -p "$(cat "$PROMPTFILE")" --plugin-dir "$S/plugin" --permission-mode default \
  [--allowedTools "$TOOLS"] [--settings "$SETTINGS"] [--mcp-config "$S/mcp-servers.json"] \
  --setting-sources project,local --strict-mcp-config --model sonnet --effort low \
  --max-budget-usd "$BUDGET" --output-format json < /dev/null \
  > "$S/logs/$LEG-result.json" 2> "$S/logs/$LEG-stderr.txt"
```

| Leg | Session | Prompt and differences | Names kept | Cost |
|---|---|---|---|---|
| P9-3 `e1` | `fae40851` | `e1.txt`: od-verified Write/Edit/MultiEdit/dotted-path steps | none (all 15 stripped) | $0.137, budget-capped at turn 8 |
| P9-3 `e1b` | `41e5719f` | `e1b.txt`: the same, tightened | none | $0.299 |
| P9-3 `e2` | `4b4d1454` | `e2.txt`: Write byte fidelity, dotted `file_path`, MultiEdit attempt | none | $0.160 |
| P9-7 `s1` | `f845b543` | `s1.txt` ("reply DONE"); `P9T_STDOUT=1`; no tools | none | $0.025 |
| P9-4 `w1` | `a9112174` | `w.txt`, one `p9t:web-worker` dispatch; `P9T_ALLOW=1`; `.mcp.json` | none | $0.116 |
| P9-4 `w1b` | `46ff1d17` | `w2.txt`, two dispatches (`web-worker`, `web-any`); `P9T_ALLOW=1`; `--mcp-config` | none | $0.211, budget-capped after both dispatches |
| P9-4 `w0` | `fddc88e8` | `w2.txt` as w1b with `P9T_ALLOW=0` (paired control) | none | $0.120 |
| P9-8 `k1` | `03e3684b` | `k1.txt`: call the Skill tool on `/p9t:nop`; allowedTools `Skill` | none | $0.034 |
| P9-8 `k2` | `5a445a2a` | `k2.txt` `/p9t:boom`; `P9T_BOOM=1` (exit 2) | none | $0.00 (0 turns) |
| P9-8 `k3` | `24eb2ad9` | `k3.txt` `/p9t:nop`; `P9T_SLOW=1` (sleep 60, timeout 3) | none | $0.009 |
| P9-16 `b-c0` | `0eff2e51` | `b0.txt`: one census Bash call; allowedTools `Bash` | all 15 | $0.019 |
| P9-16 `b-c1` | `8278edfa` | as b-c0 | none | $0.026, budget-capped at turn 1 |
| P9-16 `b-c1b` | `f2171ff6` | as b-c0, budget 0.06 | none | $0.019 |
| P9-16 `b-san` | `6073a32e` | as b-c0 with `--settings '{"sandbox":{"enabled":true}}'` | all 15 | $0.045 |
| P9-16 `b-sub` | `8ebc7fbf` | `b0sub.txt`: dispatch `p9t:env-worker`; allowedTools `Agent` | none | $0.039 (agent Bash refused) |
| P9-16 `b-sub2` | `53ffab03` | as b-sub with allowedTools `Agent Bash` | none | $0.032 |

Headless spend about $1.29. Errors worth naming: e1 and w1b died on their budget caps after the
evidence-gathering calls were logged (e1 before step 6, w1b before the final assembly); c1 on its
cap at turn 1 (remaimed as b-c1b); b-sub's subagent Bash was permission-refused (remaimed as
b-sub2). The first b-c0 launch failed before any session (an unbound-array bug in launch.sh under
`set -u` when nothing is stripped; fixed) and started no session.

Under the person's configuration the platform created only the five project session folders
`~/.claude/projects/-Users-{user}--vsdd-probes-round-9-tools.HqTPjl-pr-…/` (left in place), and
the empty plugin data directory `~/.claude/plugins/data/p9t-inline/` (left in place). No memory
file, no plan file, no trust entry, nothing installed or registered. `$S` keeps the unsanitized
originals until this folder's check passes, then is deleted whole, as rounds before did.
