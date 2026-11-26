#!/bin/bash
# Round-9 P9-15: dispatch two overlapping headless runners from an agent's one Bash call.
# usage: launch-runners.sh OUTDIR     (cwd must be the probe project)
set -u
S="${HOME}/.vsdd-probes/round-9-agents.j3AMY7e"
OUT="$1"; mkdir -p "$OUT"
# clean dispatcher-side CLAUDE* variables: the runners are launched with this
# script's own clean environment plus what the platform adds beneath it
for v in $(env | sed 's/=.*$//' | grep -E '^(CLAUDE|ANTHROPIC|P9_)' || true); do
  case "$v" in CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS) ;; *) unset "$v" 2>/dev/null || true ;; esac
done
RN1='Run exactly this one Bash command and reply with its output verbatim: cat q1.txt; echo ENVLINES-START; printenv | grep -E "^(CLAUDECODE|CLAUDE_)" | cut -d= -f1 | sort'
RN2='Run exactly this one Bash command and reply with its output verbatim: cat q2.txt; echo ENVLINES-START; printenv | grep -E "^(CLAUDECODE|CLAUDE_)" | cut -d= -f1 | sort'
echo "LAUNCH-R1 $(date +%s.%N)" >> "$OUT/timestamps-r9.txt"
(
  env CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 P9_LOG="$OUT/RL1.jsonl" \
    claude -p "$RN1" --plugin-dir "$S/plugin" --permission-mode default \
    --allowedTools "Bash" --settings '{"sandbox":{"enabled":false}}' \
    --setting-sources project,local --strict-mcp-config \
    --model sonnet --effort low --max-budget-usd 0.05 --output-format json \
    </dev/null > "$OUT/out-r1.json" 2> "$OUT/err-r1.txt"
  echo "EXIT-R1 $? $(date +%s.%N)" >> "$OUT/timestamps-r9.txt"
) &
P1=$!
echo "LAUNCH-R2 $(date +%s.%N)" >> "$OUT/timestamps-r9.txt"
(
  env CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 P9_LOG="$OUT/RL2.jsonl" \
    claude -p "$RN2" --plugin-dir "$S/plugin" --permission-mode default \
    --allowedTools "Bash" --settings '{"sandbox":{"enabled":false}}' \
    --setting-sources project,local --strict-mcp-config \
    --model sonnet --effort low --max-budget-usd 0.05 --output-format json \
    </dev/null > "$OUT/out-r2.json" 2> "$OUT/err-r2.txt"
  echo "EXIT-R2 $? $(date +%s.%N)" >> "$OUT/timestamps-r9.txt"
) &
P2=$!
echo "OVERLAP-PIDS $P1 $P2" >> "$OUT/timestamps-r9.txt"
wait "$P1" "$P2"
echo "ALL-DONE $(date +%s.%N)" >> "$OUT/timestamps-r9.txt"
echo RUNNERS-DONE
