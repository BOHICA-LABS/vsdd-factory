#!/bin/sh
# D33-20: a UserPromptExpansion hook that leaves detached jobs behind.
# Logs the whole payload, then starts two flavours of detached worker:
# job1 = single background child; job2 = double-forked setsid session leader.
IN=$(cat)
printf '%s\n' "$IN" >> "${P7_JOBLOG}.ev.jsonl"
echo "hook-start $(date -u '+%Y-%m-%dT%H:%M:%SZ') pid=$$" >> "$P7_JOBLOG"
( sleep 45; echo "job1-single-amp-done $(date -u '+%Y-%m-%dT%H:%M:%SZ')" >> "$P7_JOBLOG" ) </dev/null >/dev/null 2>&1 &
echo "hook-spawned-single pid=$!" >> "$P7_JOBLOG"
( setsid sh -c 'sleep 45; echo "job2-setsid-done $(date -u +%FT%TZ)" >> "$P7_JOBLOG"' </dev/null >/dev/null 2>&1 & ) 2>>"$P7_JOBLOG"
echo "hook-spawned-setsid" >> "$P7_JOBLOG"
echo "hook-end $(date -u '+%Y-%m-%dT%H:%M:%SZ')" >> "$P7_JOBLOG"
exit 0
