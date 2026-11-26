#!/bin/bash
# Third probe call: the E2RUN-2 replication. Bare-name lookup of vsdd and
# p9marker, the plugin-bin entries present in PATH, and the CLAUDE* name census.
echo "P9B-BEGIN leg=$1"
echo "WHICH-VSDD=$(command -v vsdd || echo MISSING)"
echo "WHICH-P9MARKER=$(command -v p9marker || echo MISSING)"
echo "P9PATTCOUNT=$(printf '%s' "$PATH" | tr ':' '\n' | wc -l | tr -d ' ')"
echo "P9PLUGINBIN=$(printf '%s' "$PATH" | tr ':' '\n' | grep -c 'vsdd-probes')"
echo "P9REALBIN=$(printf '%s' "$PATH" | tr ':' '\n' | grep -c 'realplugin')"
echo 'P9NAMES'
printenv | cut -d= -f1 | grep -E '^(CLAUDECODE|CLAUDE_|VSDD_)' | sort | tr '\n' ' '
echo
echo "P9B-END"
