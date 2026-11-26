#!/bin/bash
# Round-7 headless probe session. Canonical flags as round-6 (COMMANDS.md there),
# varied only where a leg says so. Usage:
#   run-leg.sh LEG PROJECTDIR PROMPTFILE [SETTINGS_JSON_or_NONE] [MODEL] [EFFORT] [CAP]
# SETTINGS_JSON is passed to --settings; NONE omits the flag entirely (a leg
# that takes its sandbox from the project's settings file).
S=/Users/jmagady/.vsdd-probes/round-7.JcdxM2
LEG=$1; PROJ=$2; PROMPTFILE=$3; EXTRA=$4
MODEL=${5:-sonnet}; EFFORT=${6:-medium}; CAP=${7:-1}
if [ -n "$EXTRA" ] && [ "$EXTRA" != "NONE" ]; then SETTINGS="$EXTRA"; else SETTINGS='{"sandbox":{"enabled":false}}'; fi
EXTRAFLAG=(--settings "$SETTINGS")
if [ "$EXTRA" = "NONE" ]; then EXTRAFLAG=(); fi
mkdir -p "$S/logs"
cd "$PROJ" || exit 9
CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 P7_LOG="$S/logs/$LEG.jsonl" P7_WFDIR="$S/plugin/workflows" \
  claude -p "$(cat "$PROMPTFILE")" \
  --plugin-dir "$S/plugin" \
  --permission-mode default \
  --allowedTools "Workflow Agent Bash Read Write Edit Glob Grep" \
  "${EXTRAFLAG[@]}" \
  --setting-sources project,local --strict-mcp-config \
  --model "$MODEL" --effort "$EFFORT" --max-budget-usd "$CAP" \
  --output-format json < /dev/null > "$S/logs/$LEG-result.json" 2> "$S/logs/$LEG-stderr.txt"
echo $? > "$S/logs/$LEG-rc.txt"
