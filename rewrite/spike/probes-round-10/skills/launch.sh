#!/bin/bash
# Round-10 skills-group canonical headless session.
# usage: launch.sh LEG PROJECT PROMPTFILE TOOLS BUDGET
# Strips every CLAUDE* variable of the calling shell from the child session's
# environment; records the NAMES removed, never a value.
set -u
S="${HOME}/.vsdd-probes/round-10-skills.cW0vGz"
LEG="$1"; PROJ="$2"; PROMPTFILE="$3"; TOOLS="$4"; BUDGET="$5"

NAMES="$(env | awk -F= '/^CLAUDE/ {print $1}' | sort)"
UNSET_ARGS=()
for v in ${NAMES}; do
  UNSET_ARGS+=("-u" "$v")
  echo "$v" >> "$S/logs/$LEG-envnames.txt"
done

cd "$PROJ" || exit 9
env ${UNSET_ARGS[@]+"${UNSET_ARGS[@]}"} \
  CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 \
  P10_LOG="$S/logs/$LEG.jsonl" \
  claude -p "$(cat "$PROMPTFILE")" \
  --plugin-dir "$S/plugin" --permission-mode default \
  --allowedTools "$TOOLS" \
  --settings '{"sandbox":{"enabled":false}}' \
  --setting-sources project,local --strict-mcp-config \
  --model sonnet --effort low --max-budget-usd "$BUDGET" \
  --output-format json < /dev/null \
  > "$S/logs/$LEG-result.json" 2> "$S/logs/$LEG-stderr.txt"
echo "$?" > "$S/logs/$LEG-rc.txt"
echo "LEG $LEG done rc=$(cat "$S/logs/$LEG-rc.txt")"
