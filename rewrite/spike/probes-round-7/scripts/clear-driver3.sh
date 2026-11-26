#!/bin/bash
# Round-7 item 46, attempt 2: handle the trust dialog, start the workflow,
# /clear mid-run, then watch what survives.
S=/Users/jmagady/.vsdd-probes/round-7.JcdxM2
DRV="$S/logs/clear-driver.log"
: > "$DRV"
tmux kill-session -t p7clear 2>/dev/null
sleep 1
tmux new-session -d -s p7clear -x 220 -y 50
tmux send-keys -t p7clear "cd $S/projt && CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 P7_LOG=$S/logs/clear2.jsonl P7_WFDIR=$S/plugin/workflows claude --plugin-dir $S/plugin" Enter
echo "launched $(date -u '+%FT%T.%NZ')" >> "$DRV"
# trust dialog
for i in $(seq 1 45); do
  tmux capture-pane -t p7clear -p 2>/dev/null | grep -q "trust this folder" && break
  sleep 2
done
tmux send-keys -t p7clear Down Enter
echo "trusted $(date -u '+%FT%T.%NZ')" >> "$DRV"
# REPL banner
for i in $(seq 1 45); do
  tmux capture-pane -t p7clear -p 2>/dev/null | grep -q "shortcut" && break
  sleep 2
done
sleep 2
tmux capture-pane -t p7clear -p > "$S/leg-clear/pane-1-repl.txt"
tmux send-keys -t p7clear "/p7:term" Enter
echo "workflow-started $(date -u '+%FT%T.%NZ')" >> "$DRV"
for i in $(seq 1 60); do
  grep -q 'NA1-TICK' "$S/logs/clear2.jsonl" 2>/dev/null && break
  sleep 2
done
sleep 3
tmux capture-pane -t p7clear -p > "$S/leg-clear/pane-2-running.txt"
echo "clear-sending $(date -u '+%FT%T.%NZ') na1_seen=yes" >> "$DRV"
tmux send-keys -t p7clear "/clear" Enter
sleep 6
tmux capture-pane -t p7clear -p > "$S/leg-clear/pane-3-after-clear.txt"
echo "cleared $(date -u '+%FT%T.%NZ')" >> "$DRV"
for i in $(seq 1 40); do
  sleep 4
  tmux capture-pane -t p7clear -p > "$S/leg-clear/pane-4-watch.txt"
done
echo "watch-ended $(date -u '+%FT%T.%NZ')" >> "$DRV"
tmux capture-pane -t p7clear -p > "$S/leg-clear/pane-5-final.txt"
