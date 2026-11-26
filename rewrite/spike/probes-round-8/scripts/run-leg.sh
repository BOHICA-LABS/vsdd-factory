#!/bin/bash
# Round-8 canonical headless session.
# usage: run-leg.sh LEG PROJECT PROMPTFILE SETTINGS|- TOOLSLIST BUDGET [EXTRA_ENV_CSV] [PMODE]
set -u
S="${HOME}/.vsdd-probes/round-8.pHedaQ"
LEG="$1"; PROJ="$2"; PROMPTFILE="$3"; SETTINGS="$4"; TOOLS="$5"; BUDGET="$6"; BUDGET="${BUDGET:-0.5}"
EXTRA_ENV="${7:-}"; PMODE="${8:-default}"; shift 8 2>/dev/null || shift "$#"
for v in $(env | sed 's/=.*$//' | grep -E '^(CLAUDE|ANTHROPIC)' || true); do
  case "$v" in CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS|P8_*|CLAUDE_PLUGIN*) ;; *) unset "$v" 2>/dev/null || true ;; esac
done
if [ -n "$EXTRA_ENV" ] && [ "$EXTRA_ENV" != "-" ]; then
  IFS=',' read -ra PAIRS <<< "$EXTRA_ENV"
  for p in "${PAIRS[@]}"; do export "${p%%=*}=${p#*=}"; done
fi
cd "$PROJ" || exit 9
ARGS=(--plugin-dir "$S/plugin" --permission-mode "$PMODE")
if [ "$TOOLS" != "-" ]; then ARGS+=(--allowedTools "$TOOLS"); fi
if [ "$SETTINGS" != "-" ]; then ARGS+=(--settings "$SETTINGS"); fi
ARGS+=(--setting-sources project,local --strict-mcp-config
       --model sonnet --effort low --max-budget-usd "$BUDGET"
       --output-format json)
env CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 P8_LOG="$S/logs/$LEG.jsonl" \
  claude -p "$(cat "$PROMPTFILE")" "${ARGS[@]}" "$@" \
  </dev/null >"$S/logs/$LEG-result.json" 2>"$S/logs/$LEG-stderr.txt"
echo "$?" >"$S/logs/$LEG-rc.txt"
echo "LEG $LEG done rc=$(cat "$S/logs/$LEG-rc.txt")"
