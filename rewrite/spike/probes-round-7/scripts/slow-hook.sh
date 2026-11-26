#!/bin/sh
# P3OPS-18: a PreToolUse hook that sleeps far past its configured timeout (2 s).
IN=$(cat)
printf '%s\n' "$IN" >> "${P7_TIMEOUTLOG}.ev.jsonl"
echo "slow-hook-begin $(date -u '+%Y-%m-%dT%H:%M:%SZ')" >> "$P7_TIMEOUTLOG"
sleep 60
echo "slow-hook-end $(date -u '+%Y-%m-%dT%H:%M:%SZ')" >> "$P7_TIMEOUTLOG"
echo '{}'
