#!/bin/bash
# P9-16: run one headless session with the named variables REMOVED from the
# inherited environment. usage: run-envprobe.sh LEG SETFILE [PROMPTFILE] [PROJECTDIR]
set -u
S="${HOME}/.vsdd-probes/round-9-agents.j3AMY7e"
LEG="$1"; SETFILE="$2"; PROMPTFILE="${3:-}"; PROJ="${4:-$S/prE}"
ARGS_ENV=()
while IFS= read -r v; do
  [ -n "$v" ] && ARGS_ENV+=(-u "$v")
done < "$SETFILE"
for v in $(env | sed 's/=.*$//' | grep -E '^ANTHROPIC' || true); do
  unset "$v" 2>/dev/null || true
done
cd "$PROJ" || exit 9
PROMPT='Run exactly two Bash commands, in order, and reply with both outputs verbatim, labelled ONE9 and TWO9. Command one: which -a probe-marker; echo "BINRC9=$?"; printf %s "$PATH" | tr ":" "\n" | wc -l; printf %s "$PATH" | tr ":" "\n" | grep -c round-9-agents. Command two: printenv | grep -E "^(CLAUDECODE|CLAUDE_)" | cut -d= -f1 | sort | tr "\n" " "'
if [ -n "$PROMPTFILE" ]; then PROMPT="$(cat "$PROMPTFILE")"; fi
env ${ARGS_ENV[@]+"${ARGS_ENV[@]}"} CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 P9_LOG="$S/logs/$LEG.jsonl" \
  claude -p "$PROMPT" \
  --plugin-dir "$S/plugin" --permission-mode default --allowedTools "Bash" \
  --settings '{"sandbox":{"enabled":false}}' --setting-sources project,local --strict-mcp-config \
  --model sonnet --effort low --max-budget-usd 0.05 --output-format json \
  </dev/null > "$S/logs/$LEG-result.json" 2> "$S/logs/$LEG-stderr.txt"
echo "$?" > "$S/logs/$LEG-rc.txt"
echo "LEG $LEG done rc=$(cat "$S/logs/$LEG-rc.txt")"
