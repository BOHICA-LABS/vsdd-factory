#!/bin/sh
# Appends one trace line "file|pid|ts" to the startup trace; probe-local helper.
printf '%s|%s|%s\n' "$1" "$2" "$(date -u '+%Y-%m-%dT%H:%M:%S.%NZ')" \
  >> "$HOME/.vsdd-probes/round-10-session.6ACe2C/notes/startup-trace.txt"
