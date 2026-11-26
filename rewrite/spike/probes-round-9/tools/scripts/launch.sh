#!/bin/bash
# Round-9 tools-group canonical headless session.
# usage: launch.sh LEG PROJECT PROMPTFILE SETTINGS|- TOOLSLIST|- BUDGET EXTRA_ENV_CSV|- [KEEP_CSV|- [EXTRA_ARGS...]]
# Strips every CLAUDE* variable of the calling shell (a workflow step's shell)
# from the child session's environment, except the names listed in KEEP_CSV
# (P9-16 only). Records the NAMES removed, never a value.
set -u
S="${HOME}/.vsdd-probes/round-9-tools.HqTPjl"
LEG="$1"; PROJ="$2"; PROMPTFILE="$3"; SETTINGS="$4"; TOOLS="$5"; BUDGET="$6"
EXTRA_ENV="${7:--}"; KEEP="${8:--}"; shift 8 2>/dev/null || shift "$#"

NAMES="$(env | awk -F= '/^CLAUDE/ {print $1}' | sort)"
UNSET_ARGS=()
for v in ${NAMES}; do
  keep_it=""
  if [ "$KEEP" != "-" ]; then
    OLDIFS="$IFS"; IFS=","
    for k in $KEEP; do [ "$k" = "$v" ] && keep_it=1; done
    IFS="$OLDIFS"
  fi
  if [ -z "$keep_it" ]; then
    UNSET_ARGS+=("-u" "$v")
    echo "$v" >> "$S/logs/$LEG-envnames.txt"
  fi
done

if [ -n "$EXTRA_ENV" ] && [ "$EXTRA_ENV" != "-" ]; then
  IFS=',' read -ra PAIRS <<< "$EXTRA_ENV"
  for p in "${PAIRS[@]}"; do export "${p%%=*}=${p#*=}"; done
fi

cd "$PROJ" || exit 9
ARGS=(--plugin-dir "$S/plugin" --permission-mode default)
if [ "$TOOLS" != "-" ]; then ARGS+=(--allowedTools "$TOOLS"); fi
if [ "$SETTINGS" != "-" ]; then ARGS+=(--settings "$SETTINGS"); fi
ARGS+=(--setting-sources project,local --strict-mcp-config
       --model sonnet --effort low --max-budget-usd "$BUDGET"
       --output-format json "$@")

env ${UNSET_ARGS[@]+"${UNSET_ARGS[@]}"} \
  CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 \
  P9T_LOG="$S/logs/$LEG.jsonl" \
  claude -p "$(cat "$PROMPTFILE")" "${ARGS[@]}" \
  </dev/null >"$S/logs/$LEG-result.json" 2>"$S/logs/$LEG-stderr.txt"
echo "$?" >"$S/logs/$LEG-rc.txt"
echo "LEG $LEG done rc=$(cat "$S/logs/$LEG-rc.txt")"
