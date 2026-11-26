#!/bin/bash
# tmuxt3.sh — P9-16b third leg: the env-NAME census of a main session's own
# Bash child, in a tmux pane whose shell had no session variables.
set -u
S="~/.vsdd-probes/round-9-session.Dj8xfI"
OUT="$S/logs"
strip_args=()
while IFS= read -r n; do strip_args+=(-u "$n"); done < "$S/scripts/names15.txt"
tmux kill-session -t p9zt3 2>/dev/null || true
tmux new-session -d -s p9zt3 -x 200 -y 40 \
  "cd '$S/tm-t3' && env ${strip_args[*]} claude"
for i in $(seq 1 24); do
  sleep 5
  cap=$(tmux capture-pane -t p9zt3 -p 2>/dev/null || true)
  if printf '%s' "$cap" | grep -qi "trust"; then tmux send-keys -t p9zt3 Enter; sleep 3; cap=$(tmux capture-pane -t p9zt3 -p 2>/dev/null || true); fi
  if printf '%s' "$cap" | grep -q "olves this project\|Try \";\""; then break; fi
done
tmux send-keys -t p9zt3 "In this directory, run exactly one Bash command, exactly: bash probe.sh t3-main - then reply with its stdout verbatim, and nothing else." Enter
for i in $(seq 1 36); do
  sleep 5
  cap=$(tmux capture-pane -t p9zt3 -p 2>/dev/null || true)
  printf '%s' "$cap" | grep -q "P9-END" && break
done
printf '%s' "$cap" | grep -c "P9-END" > "$OUT/t3-marker-count.txt"
tmux send-keys -t p9zt3 Escape
tmux send-keys -t p9zt3 "/exit" Enter
sleep 5
tmux kill-session -t p9zt3 2>/dev/null || true
echo "t3 done $(date -u +%H:%M:%S)" >> "$OUT/tmux14-driver.log"
