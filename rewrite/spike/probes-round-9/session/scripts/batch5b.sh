#!/bin/bash
# Batch 5b: P9-10 attribution legs. Four prepared projects attrib-c0..c3.
set -u
S="~/.vsdd-probes/round-9-session.Dj8xfI"
RUN="$S/scripts/run-leg.sh"
names="$S/scripts/names15.txt"
SANDBOX_OFF='{"sandbox":{"enabled":false}}'

# a0: no attribution keys anywhere
bash "$RUN" a0 "$S/attrib-c0" a0 "$names" "Bash" "$SANDBOX_OFF" 0.15
# a1: empty attribution through --settings
bash "$RUN" a1 "$S/attrib-c1" a1 "$names" "Bash" '{"sandbox":{"enabled":false},"attribution":{"commit":"","pr":""}}' 0.15
# a2: empty attribution through the project's .claude/settings.json
bash "$RUN" a2 "$S/attrib-c2" a2 "$names" "Bash" "$SANDBOX_OFF" 0.15
# a3: project file names a commit trailer, --settings says empty: which wins
bash "$RUN" a3 "$S/attrib-c3" a3 "$names" "Bash" '{"sandbox":{"enabled":false},"attribution":{"commit":""}}' 0.15
echo "batch5b done" >> "$S/queue.log"
