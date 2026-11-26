#!/bin/bash
# Second probe call: the exec-path check (P9-9). Prints the basename of
# CLAUDE_CODE_EXECPATH (never its full value) and the running version.
echo "P9A-BEGIN leg=$1"
if [ -n "${CLAUDE_CODE_EXECPATH:-}" ]; then
  echo "P9EXEC=SET tail=$(printf '%s' "$CLAUDE_CODE_EXECPATH" | sed 's|.*/||')"
else
  echo "P9EXEC=UNSET"
fi
echo "P9CLAUDEVERSION=$(claude --version 2>/dev/null | cut -d' ' -f1 || echo FAILED)"
echo "P9A-END"
