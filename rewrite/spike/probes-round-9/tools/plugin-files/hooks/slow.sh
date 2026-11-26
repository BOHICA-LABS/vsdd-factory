#!/bin/sh
# P9-8 k3: with P9T_SLOW=1, log then sleep 60 s under a 3 s hook timeout.
in=$(cat)
if [ "${P9T_SLOW:-}" = "1" ]; then
  printf '%s\n' "$in" >> "${P9T_EXPANDLOG:?}".slow.jsonl
  sleep 60
fi
exit 0
