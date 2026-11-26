---
name: mark
description: Round-9 command probe; appends one marker line and reports the bin tool.
---

Run exactly one Bash command and then end your turn:

  echo CMD-MARKER-R9 >> cmdlog9.txt; which -a probe-marker || echo NOBIN9

Reply with the command's output verbatim.
