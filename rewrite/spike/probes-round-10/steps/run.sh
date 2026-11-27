#!/bin/bash
# Round-10 steps probe launcher.
# usage: run.sh <stem> <prompt> <budget> <projectdir>
#   <stem>      base name for the three output files: <stem>-log.jsonl, <stem>-result.json,
#               <stem>-stderr.txt, <stem>-rc.txt (all in $SCRATCH/logs)
#   <prompt>    the -p prompt text (typically "/p10s:<command>")
#   <budget>    --max-budget-usd value
#   <projectdir> the scratch project directory to run in
#
# The launching session's own CLAUDECODE/CLAUDE_*/ANTHROPIC_* variables are
# removed by name (values never recorded); see the NAMES list and the session
# folder evidence. Set P10_KEEP_ENV=1 to skip the strip (unused in this round).
set -u

STEM="$1"; PROMPT="$2"; BUDGET="$3"; PROJ="$4"
SCRATCH="$(cd "$(dirname "$0")/.." && pwd)"

NAMES=(
  ANTHROPIC_CUSTOM_HEADERS
  CLAUDE_CODE_AUTO_MODE_SERVER
  CLAUDE_CODE_BRIDGE_SESSION_ID
  CLAUDE_CODE_CHILD_NOTES_DIR
  CLAUDE_CODE_CHILD_SESSION
  CLAUDE_CODE_ENTRYPOINT
  CLAUDE_CODE_EXECPATH
  CLAUDE_CODE_MAX_OUTPUT_TOKENS
  CLAUDE_CODE_MAX_THINKING_TOKENS
  CLAUDE_CODE_MESSAGING_SOCKET
  CLAUDE_CODE_MESSAGING_TOKEN
  CLAUDE_CODE_SESSION_ATTENDED
  CLAUDE_CODE_SESSION_ID
  CLAUDE_EFFORT
  CLAUDE_PID
  CLAUDECODE
)

UNSET=()
if [ "${P10_KEEP_ENV:-0}" != "1" ]; then
  for n in "${NAMES[@]}"; do UNSET+=(-u "$n"); done
fi

cd "$PROJ" || exit 9

env "${UNSET[@]}" \
  CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 \
  P10_ALLOW=1 P10_WATCH=1 \
  P10_LOG="$SCRATCH/logs/$STEM-log.jsonl" \
  claude -p "$PROMPT" \
  --plugin-dir "$SCRATCH/plugin" \
  --permission-mode default \
  --allowedTools "Workflow Agent Bash Read Write Edit Glob Grep" \
  --settings '{"sandbox":{"enabled":false}}' \
  --setting-sources project,local --strict-mcp-config \
  --model sonnet --effort low --max-budget-usd "$BUDGET" \
  --output-format json < /dev/null \
  > "$SCRATCH/logs/$STEM-result.json" \
  2> "$SCRATCH/logs/$STEM-stderr.txt"
echo "$?" > "$SCRATCH/logs/$STEM-rc.txt"
