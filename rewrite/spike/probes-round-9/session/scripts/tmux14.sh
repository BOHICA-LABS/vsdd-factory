#!/bin/bash
# tmux14.sh — P9-14: is CLAUDE_CODE_SKIP_PROMPT_HISTORY=0 read as set?
# Two interactive legs in this round's own tmux panes: t1 (variable unset)
# and t2 (variable = 0). Evidence: whether the person-history file's size
# changes around each typed prompt (stat only, never its content).
set -u
S="~/.vsdd-probes/round-9-session.Dj8xfI"
HIST="$HOME/.claude/history.jsonl"
OUT="$S/logs"

snap() { if [ -f "$HIST" ]; then stat -f "%m %z" "$HIST"; else echo ABSENT; fi; }

strip_args=()
while IFS= read -r n; do strip_args+=(-u "$n"); done < "$S/scripts/names15.txt"

for t in t1 t2; do
  d="$S/tm-$t"; rm -rf "$d"; mkdir -p "$d"
  WORD="ALPHA"; extra=()
  if [ "$t" = "t2" ]; then WORD="BRAVO"; extra=(CLAUDE_CODE_SKIP_PROMPT_HISTORY=0); fi
  snap > "$OUT/$t-size-before.txt"
  tmux kill-session -t "p9z$t" 2>/dev/null || true
  tmux new-session -d -s "p9z$t" -x 200 -y 40 \
    "cd '$d' && env ${strip_args[*]} ${extra[*]} claude"
  ready=""
  for i in $(seq 1 24); do
    sleep 5
    cap=$(tmux capture-pane -t "p9z$t" -p 2>/dev/null || true)
    if printf '%s' "$cap" | grep -qi "trust"; then
      tmux send-keys -t "p9z$t" Enter
      sleep 3
      cap=$(tmux capture-pane -t "p9z$t" -p 2>/dev/null || true)
    fi
    if printf '%s' "$cap" | grep -q "olves this project\|Try \";\""; then
      ready=1; break
    fi
  done
  echo "$t ready=$ready $(date -u +%H:%M:%S)" >> "$OUT/tmux14-driver.log"
  tmux send-keys -t "p9z$t" "Reply with exactly P9-FOURTEEN-$WORD" Enter
  for i in $(seq 1 36); do
    sleep 5
    cap=$(tmux capture-pane -t "p9z$t" -p 2>/dev/null || true)
    printf '%s' "$cap" | grep -q "P9-FOURTEEN-$WORD" && break
  done
  printf '%s' "$cap" | grep -c "P9-FOURTEEN-$WORD" > "$OUT/$t-marker-count.txt"
  snap > "$OUT/$t-size-after.txt"
  tmux send-keys -t "p9z$t" Escape
  tmux send-keys -t "p9z$t" "/exit" Enter
  sleep 5
  tmux send-keys -t "p9z$t" C-c C-c 2>/dev/null || true
  sleep 3
  tmux kill-session -t "p9z$t" 2>/dev/null || true
done
echo "tmux14 done" >> "$OUT/tmux14-driver.log"
