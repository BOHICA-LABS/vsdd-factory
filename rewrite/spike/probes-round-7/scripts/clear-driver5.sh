#!/bin/bash
# Round-7 item 46, attempt 5. Clear exactly while step 2 of the workflow is in
# flight, then watch what the workflow and the session do.
S=/Users/jmagady/.vsdd-probes/round-7.JcdxM2
DRV="$S/logs/clear-driver5.log"
LOG="$S/logs/clear5.jsonl"
rm -f "$LOG"
tmux kill-session -t p7clear5 2>/dev/null
sleep 1
tmux new-session -d -s p7clear5 -x 220 -y 50
tmux send-keys -t p7clear5 "cd $S/projt && CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 P7_LOG=$LOG P7_WFDIR=$S/plugin/workflows claude --plugin-dir $S/plugin" Enter
echo "launched $(date -u '+%FT%T.%NZ')" >> "$DRV"
for i in $(seq 1 60); do
  tmux capture-pane -t p7clear5 -p 2>/dev/null | grep -q "trust this folder" && break
  sleep 2
done
tmux send-keys -t p7clear5 Down Enter
for i in $(seq 1 60); do
  tmux capture-pane -t p7clear5 -p 2>/dev/null | grep -q "? for shortcuts" && break
  sleep 2
done
sleep 3
tmux send-keys -t p7clear5 "/p7:term" Enter
echo "workflow-started $(date -u '+%FT%T.%NZ')" >> "$DRV"
COUNT=/tmp/p7clear5-count.txt
for i in $(seq 1 90); do
  python3 -c "
import json
n=0
for ln in open('$LOG'):
    p=json.loads(ln)['payload']
    if p.get('agent_type') and p.get('tool_name')=='Bash' and p.get('hook_event_name')=='PreToolUse':
        n+=1
print(n)" > "$COUNT" 2>/dev/null
  [ "$(cat "$COUNT")" -ge 2 ] && break
  sleep 1
done
tmux capture-pane -t p7clear5 -p > "$S/leg-clear/pane-2-running.txt"
echo "clear-sending $(date -u '+%FT%T.%NZ') step_bash_calls=$(cat "$COUNT")" >> "$DRV"
tmux send-keys -t p7clear5 "/clear" Enter
sleep 4
tmux capture-pane -t p7clear5 -p > "$S/leg-clear/pane-3-after-clear.txt"
echo "cleared $(date -u '+%FT%T.%NZ')" >> "$DRV"
for i in $(seq 1 45); do
  sleep 4
  tmux capture-pane -t p7clear5 -p > "$S/leg-clear/pane-4-watch.txt"
done
echo "watch-ended $(date -u '+%FT%T.%NZ')" >> "$DRV"
tmux capture-pane -t p7clear5 -p > "$S/leg-clear/pane-5-final.txt"
