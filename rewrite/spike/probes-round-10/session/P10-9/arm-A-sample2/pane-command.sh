#!/bin/bash
# Arm A pane launcher: strips the launching session's CLAUDECODE/CLAUDE_* variables
# by name (names recorded in logs/9A2-removed-names.txt), then starts claude bare on
# the pty in the scratch project with the probe plugin. Values are never printed.
S="$HOME/.vsdd-probes/round-10-session.6ACe2C"
NAMES=(CLAUDE_CODE_AUTO_MODE_SERVER CLAUDE_CODE_BRIDGE_SESSION_ID CLAUDE_CODE_CHILD_NOTES_DIR
  CLAUDE_CODE_CHILD_SESSION CLAUDE_CODE_ENTRYPOINT CLAUDE_CODE_EXECPATH
  CLAUDE_CODE_MAX_OUTPUT_TOKENS CLAUDE_CODE_MAX_THINKING_TOKENS CLAUDE_CODE_MESSAGING_SOCKET
  CLAUDE_CODE_MESSAGING_TOKEN CLAUDE_CODE_SESSION_ATTENDED CLAUDE_CODE_SESSION_ID
  CLAUDE_EFFORT CLAUDE_PID CLAUDECODE)
: > "$S/logs/9A2-removed-names.txt"
UARGS=()
for n in "${NAMES[@]}"; do
  UARGS+=(-u "$n")
  echo "$n" >> "$S/logs/9A2-removed-names.txt"
done
cd "$S/project9" || exit 2
env "${UARGS[@]}" \
  CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 \
  P10_LOG="$S/logs/9A2-hooklog.jsonl" \
  claude --plugin-dir "$S/plugin/p10" \
    --permission-mode default \
    --allowedTools "Workflow Agent Bash Read Write Edit Glob Grep" \
    --settings '{"sandbox":{"enabled":false}}' \
    --setting-sources project,local --strict-mcp-config \
    --model sonnet --effort low --max-budget-usd 1
