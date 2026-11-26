#!/bin/sh
# Usage: run-leg.sh <leg-letter> <command-line>
# Leg letter names the log files; command-line is the prompt given to claude -p.
# Env understood before calling: P6_GATE=1 enables the leg-D refusal.
LEG="$1"; shift
S=/Users/jmagady/.vsdd-probes/round-6.mXCa6t
cd "$S/project"
CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 P6_LOG="$S/logs/$LEG.jsonl" P6_WFDIR="$S/plugin/workflows" \
  P6_GATE="${P6_GATE:-0}" \
claude -p "$1" \
  --plugin-dir "$S/plugin" \
  --permission-mode default \
  --allowedTools "Workflow Agent Bash Read Glob Grep" \
  --settings '{"sandbox":{"enabled":false}}' \
  --setting-sources project,local --strict-mcp-config \
  --model sonnet --effort medium --max-budget-usd 1 \
  --output-format json < /dev/null > "$S/logs/$LEG-result.json" 2> "$S/logs/$LEG-stderr.txt"
rc=$?
echo "$rc" > "$S/logs/$LEG-rc.txt"
echo "$LEG done rc=$rc"
