#!/bin/bash
# run-leg.sh <leg> <project> <prompt-file> <remove-set-file|NONE> <tools> <settings|-> <budget> [extra VAR=val ...]
# Starts one headless session with the launching shell's CLAUDECODE/CLAUDE_*
# variables removed per the remove-set file (names in the file, one per line).
# Every output lands in $S/logs/<leg>-*. Never records a variable value.
set -u
S="~/.vsdd-probes/round-9-session.Dj8xfI"
LEG="$1"; PROJECT="$2"; PROMPT="$3"; REMOVE_SET="$4"; TOOLS="$5"; SETTINGS="$6"; BUDGET="$7"
shift 7 || exit 2
PLUG="$S/plugin"
if [ "${1:-}" != "-" ] && [ -n "${1:-}" ] && [ "${1:0:1}" != "+" ]; then PLUG="$1"; shift; fi
# a "+VAR=val" first extra is not used; extras onward
EXTRA=("$@")

UARGS=()
if [ "$REMOVE_SET" != "NONE" ]; then
  while IFS= read -r n; do
    [ -n "$n" ] || continue
    case "$n" in \#*) continue ;; esac
    UARGS+=( -u "$n" )
  done < "$REMOVE_SET"
fi
cp "$REMOVE_SET" "$S/logs/$LEG-removed-names.txt" 2>/dev/null || : > "$S/logs/$LEG-removed-names.txt"

cd "$PROJECT" || exit 2
{
  printf '# %s\n' "$(date -u '+%Y-%m-%dT%H:%M:%SZ')"
  printf 'cd %s && env' "$(basename "$PROJECT")"
  printf ' -u %s' "${UARGS[@]:-}"
  printf ' CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 P9_LOG=...'
  for e in ${EXTRA[@]+"${EXTRA[@]}"}; do case "$e" in *=*) printf ' %s' "$e";; esac; done
  printf ' claude -p "$(cat prompts/%s)" --plugin-dir %q --permission-mode default --allowedTools %q' "$LEG" "$PLUG" "$TOOLS"
  if [ "$SETTINGS" != "-" ]; then printf ' --settings %q' "$SETTINGS"; fi
  printf ' --setting-sources project,local --strict-mcp-config --model sonnet --effort low --max-budget-usd %s --output-format json' "$BUDGET"
  echo
} > "$S/logs/$LEG-cmd.txt"

ENVCMD=(env)
if [ "${#UARGS[@]}" -gt 0 ]; then ENVCMD+=("${UARGS[@]}"); fi
ENVCMD+=(CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0)
ENVCMD+=("P9_LOG=$S/logs/$LEG-hooklog.jsonl")
for e in ${EXTRA+"${EXTRA[@]}"}; do ENVCMD+=("$e"); done
ENVCMD+=(claude)

ARGS=(-p "$(cat "$S/prompts/$PROMPT.txt")"
  --plugin-dir "$PLUG"
  --permission-mode default
  --allowedTools "$TOOLS"
  )
if [ "$SETTINGS" != "-" ]; then ARGS+=(--settings "$SETTINGS"); fi
ARGS+=(--setting-sources project,local --strict-mcp-config
  --model sonnet --effort low --max-budget-usd "$BUDGET"
  --output-format json)

"${ENVCMD[@]}" "${ARGS[@]}" < /dev/null \
  > "$S/logs/$LEG-result.json" 2> "$S/logs/$LEG-stderr.txt"
echo $? > "$S/logs/$LEG-rc.txt"
echo "[$(date -u '+%H:%M:%SZ')] $LEG rc=$(cat "$S/logs/$LEG-rc.txt")" >> "$S/queue.log"
