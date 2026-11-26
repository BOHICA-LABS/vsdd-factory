#!/bin/bash
# One probe call for the session group of round 9. Prints, names only.
echo "P9-BEGIN leg=$1"
printf 'BIN='
command -v p9marker || echo 'MISSING'
echo "P9PATHENTRY=$(printf '%s' "$PATH" | tr ':' '\n' | grep -c 'vsdd-probes')"
printf '%s\n' "$PATH" | tr ':' '\n' | grep 'vsdd-probes' || true
echo 'P9NAMES'
printenv | cut -d= -f1 | grep -E '^(CLAUDECODE|CLAUDE_)' | sort | tr '\n' ' '
echo
echo "P9PATTCOUNT=$(printf '%s' "$PATH" | tr ':' '\n' | wc -l | tr -d ' ')"
echo "P9-END"
