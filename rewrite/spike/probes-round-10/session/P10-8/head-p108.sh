#!/bin/bash
set -u
S="$HOME/.vsdd-probes/round-10-session.6ACe2C"
UARGS=()
add() { UARGS+=(-u "$1"); echo "$1" >> "$S/logs/p108-removed-names.txt"; }
: > "$S/logs/p108-removed-names.txt"
add CLAUDE_CODE_AUTO_MODE_SERVER
add CLAUDE_CODE_BRIDGE_SESSION_ID
add CLAUDE_CODE_CHILD_NOTES_DIR
add CLAUDE_CODE_CHILD_SESSION
add CLAUDE_CODE_ENTRYPOINT
add CLAUDE_CODE_EXECPATH
add CLAUDE_CODE_MAX_OUTPUT_TOKENS
add CLAUDE_CODE_MAX_THINKING_TOKENS
add CLAUDE_CODE_MESSAGING_SOCKET
add CLAUDE_CODE_MESSAGING_TOKEN
add CLAUDE_CODE_SESSION_ATTENDED
add CLAUDE_CODE_SESSION_ID
add CLAUDE_EFFORT
add CLAUDE_PID
add CLAUDECODE
cd "$S/project8" || exit 2
env "${UARGS[@]}" CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 P10_LOG="$HOME/.vsdd-probes/round-10-session.6ACe2C/logs/p108-hooklog.jsonl" GIT_CONFIG_GLOBAL="$HOME/.vsdd-probes/round-10-session.6ACe2C/notes/gitconfig" GIT_CONFIG_SYSTEM=/dev/null \
  claude -p "$(cat "$S/prompts/p108.txt")" --plugin-dir "$S/plugin/p10" --permission-mode default --allowedTools "Grep" --settings '{"sandbox":{"enabled":false}}' --setting-sources project,local --strict-mcp-config --model sonnet --effort low --max-budget-usd 1 --output-format json < /dev/null > "$S/logs/p108-result.json" 2> "$S/logs/p108-stderr.txt"
echo $? > "$S/logs/p108-rc.txt"
date -u +%H:%M:%SZ >> "$S/logs/heads.log"
