#!/bin/bash
# Round-7 leg B, second half, attempt 3.
# SIGTERM a running headless session mid-workflow (during step 2), then resume
# the run with resumeFromRunId from a fresh session. The run id comes from the
# saved script copy's file name (the run record appears only at run end).
S=/Users/jmagady/.vsdd-probes/round-7.JcdxM2
DRV="$S/logs/term-driver.log"
rm -f "$S/logs/term-runid.txt"
: > "$DRV"
"$S/scripts/run-leg.sh" term "$S/project" "$S/prompts/term.txt" '' sonnet low 1 &
TPID=$!
echo "session-shell-pid=$TPID $(date -u '+%FT%T.%NZ')" >> "$DRV"
# wait until a SECOND Bash PreToolUse is in the log (step 2 in flight), max 120 s
for i in $(seq 1 60); do
  N=$(grep -c '"hook_event_name": "PreToolUse", "tool_name": "Bash"' "$S/logs/term.jsonl" 2>/dev/null || true)
  N=$(grep -o '"tool_name": "Bash"' "$S/logs/term.jsonl" 2>/dev/null | wc -l | tr -d ' ')
  PRE=$(python3 -c "
import json
n=0
for ln in open('$S/logs/term.jsonl'):
    p=json.loads(ln)['payload']
    if p.get('hook_event_name')=='PreToolUse' and p.get('tool_name')=='Bash' and p.get('agent_type'):
        n+=1
print(n)" 2>>"$DRV")
  [ "${PRE:-0}" -ge 2 ] && break
  sleep 2
done
SESSPID=$(pgrep -f "/p7:term" | head -1)
echo "sigterm-at=$(date -u '+%FT%T.%NZ') sesspid=$SESSPID step_calls_before_kill=$PRE" >> "$DRV"
kill -TERM "$SESSPID" 2>>"$DRV"
sleep 2
echo "result-file-size=$(wc -c < "$S/logs/term-result.json" 2>/dev/null || echo absent) at=$(date -u '+%FT%T.%NZ')" >> "$DRV"
echo "hook-last-ts=$(tail -1 "$S/logs/term.jsonl" 2>/dev/null | python3 -c 'import json,sys; print(json.loads(sys.stdin.read())["ts"])' 2>/dev/null)" >> "$DRV"
TP=$(python3 -c '
import json
tp=""
for ln in open("'$S'/logs/term.jsonl"):
    e=json.loads(ln); p=e["payload"]
    if p.get("transcript_path"): tp=p["transcript_path"]
print(tp)' 2>>"$DRV")
FOLD="${TP%.jsonl}"
SAVED=$(ls "$FOLD/workflows/scripts/" 2>/dev/null | grep '^na-' | head -1)
RID=$(echo "$SAVED" | sed 's/^na-//;s/\.js$//')
echo "folder=$FOLD runid=$RID saved=$SAVED" >> "$DRV"
echo "$RID" > "$S/logs/term-runid.txt"
cp "$FOLD/workflows/scripts/$SAVED" "$S/project/na-saved.js" >>"$DRV" 2>&1
echo "saved-copy-copied $(wc -c < "$S/project/na-saved.js" 2>/dev/null) bytes" >> "$DRV"
mkdir -p "$S/leg-B/platform"
cp "$FOLD/workflows/scripts/$SAVED" "$S/leg-B/platform/term-saved-copy.js" 2>>"$DRV"
cp "$FOLD/subagents/workflows/$RID/journal.jsonl" "$S/leg-B/platform/term-journal-at-kill.jsonl" 2>>"$DRV"
ls "$FOLD/subagents/workflows/$RID/" > "$S/leg-B/platform/term-run-dir-at-kill.txt" 2>>"$DRV"
sleep 3
"$S/scripts/run-leg.sh" resume "$S/project" "$S/prompts/resume.txt" '' sonnet low 1 >> "$DRV" 2>&1
echo "resume-rc=$(cat "$S/logs/resume-rc.txt" 2>/dev/null)" >> "$DRV"
