#!/bin/bash
# Round-9 canonical headless session.
# usage: run-session.sh LEG PROJECT PROMPTFILE TOOLSLIST|- BUDGET KEEP_CSV|-
set -u
S="${HOME}/.vsdd-probes/round-9-agents.j3AMY7e"
LEG="$1"; PROJ="$2"; PROMPTFILE="$3"; TOOLS="$4"; BUDGET="$5"; KEEP="${6:-}"
ALLOW_IN="${P9_ALLOW:-0}"
preserve="CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS P9_LOG"
if [ "$KEEP" != "-" ] && [ -n "$KEEP" ]; then
  preserve="$preserve $(echo "$KEEP" | tr ',' ' ')"
fi
for v in $(env | sed 's/=.*$//' | grep -E '^(CLAUDE|ANTHROPIC|P9_)' || true); do
  hit=0
  for k in $preserve; do [ "$v" = "$k" ] && hit=1; done
  if [ "$hit" = 0 ]; then unset "$v" 2>/dev/null || true; fi
done
cd "$PROJ" || exit 9
ARGS=(--plugin-dir "$S/plugin" --permission-mode default)
if [ "$TOOLS" != "-" ]; then ARGS+=(--allowedTools "$TOOLS"); fi
ARGS+=(--settings '{"sandbox":{"enabled":false}}' --setting-sources project,local
       --strict-mcp-config --model sonnet --effort low --max-budget-usd "$BUDGET"
       --output-format json)
env CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 P9_ALLOW="$ALLOW_IN" P9_LOG="$S/logs/$LEG.jsonl" \
  claude -p "$(cat "$PROMPTFILE")" "${ARGS[@]}" \
  </dev/null > "$S/logs/$LEG-result.json" 2> "$S/logs/$LEG-stderr.txt"
echo "$?" > "$S/logs/$LEG-rc.txt"
echo "LEG $LEG done rc=$(cat "$S/logs/$LEG-rc.txt")"
