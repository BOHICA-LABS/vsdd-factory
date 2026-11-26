#!/bin/sh
# P9-7: with P9T_STDOUT=1, print two plain lines on standard output; exit 0.
if [ "${P9T_STDOUT:-}" = "1" ]; then
  echo "P9T-PLAIN-STDOUT-MARKER-1 status briefing line one"
  echo "P9T-PLAIN-STDOUT-MARKER-2 status briefing line two"
fi
exit 0
