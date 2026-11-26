#!/bin/bash
# Round-7 item 46, attempt 4. Fresh tmux, trust handled, then the typed
# command, a real wait for the workflow's launch event, /clear, watch.
S=/Users/jmagady/.vsdd-probes/round-7.JcdxM2
DRV="$S/logs/clear-driver.log"
LOG="$S/logs/clear4.jsonl"
rm -f "$LOG" "$S/leg-clear"/pane-*.txt
tmux kill-session -t p7clear 2>/dev/null
sleep 1
tmux new-session -d -s p7clear -x 220 -y 50
tmux send-keys -t p7clear "cd $S/projt && CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 P7_LOG=$LOG P7_WFDIR=$S/plugin/workflows claude --plugin-dir $S/plugin" Enter
echo "launched $(date -u '+%FT%T.%NZ')" >> "$DRV"
# trust dialog (fresh project folder shows it)
for i in $(seq 1 60); do
  tmux capture-pane -t p7clear -p 2>/dev/null | grep -q "trust this folder" && break
  sleep 2
done
tmux capture-pane -t p7clear -p > "$S/leg-clear/pane-0-trust.txt"
tmux send-keys -t p7clear Down Enter
echo "trusted $(date -u '+%FT%T.%NZ')" >> "$DRV"
# REPL: the banner shows the shortcut hint
for i in $(seq 1 60); do
  tmux capture-pane -t p7clear -p 2>/dev/null | grep -q "? for shortcuts" && break
  sleep 2
done
sleep 3
tmux capture-pane -t p7clear -p > "$S/leg-clear/pane-1-repl.txt"
echo "repl-ready $(date -u '+%FT%T.%NZ')" >> "$DRV"
tmux send-keys -t p7clear "/p7:term" Enter
echo "workflow-started $(date -u '+%FT%T.%NZ')" >> "$DRV"
# wait for the launch event (Workflow PostToolUse), then the first step call
for i in $(seq 1 90); do
  grep -q '"async_launched"' "$LOG" 2>/dev/null && break
  sleep 2
done
echo "launched-event $(date -u '+%FT%T.%NZ')" >> "$DRV"
for i in $(seq 1 90); do
  grep -q '"NA1-TICK"' "$LOG" 2>/dev/null && break
  sleep 2
done
sleep 3
tmux capture-pane -t p7clear -p > "$S/leg-clear/pane-2-running.txt"
echo "clear-sending $(date -u '+%FT%T.%NZ')" >> "$DRV"
tmux send-keys -t p7clear "/clear" Enter
sleep 5
tmux capture-pane -t p7clear -p > "$S/leg-clear/pane-3-after-clear.txt"
echo "cleared $(date -u '+%FT%T.%NZ')" >> "$DRV"
for i in $(seq 1 45); do
  sleep 4
  tmux capture-pane -t p7clear -p > "$S/leg-clear/pane-4-watch.txt"
done
echo "watch-ended $(date -u '+%FT%T.%NZ')" >> "$DRV"
tmux capture-pane -t p7clear -p > "$S/leg-clear/pane-5-final.txt"
