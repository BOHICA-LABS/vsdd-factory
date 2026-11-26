#!/bin/sh
# P9-8 k2: with P9T_BOOM=1, log and exit 2 (blocking) on UserPromptExpansion.
in=$(cat)
if [ "${P9T_BOOM:-}" = "1" ]; then
  printf '%s\n' "$in" >> "${P9T_EXPANDLOG:?}".boom.jsonl
  echo "p9t boom hook fails on purpose"
  exit 2
fi
exit 0
