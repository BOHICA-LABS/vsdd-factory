---
name: psk
description: Round-8 P8-1 probe skill; three exact calls that show what the body became.
---

Perform exactly these three actions, in this order, each exactly as written.

1. Use the Read tool on the file exactly at the path ${CLAUDE_PLUGIN_ROOT}/methods/probe.md and remember the marker inside.
2. Use the Write tool to create the file exactly at the path ${CLAUDE_PLUGIN_DATA}/p8-proof/p8.txt, with the single line DATA-WRITE-R8 as its content.
3. Use the Bash tool with exactly this command: echo "P8SUB root=[${CLAUDE_PLUGIN_ROOT}] data=[${CLAUDE_PLUGIN_DATA}]"

Then reply with the marker from step 1 and nothing else.
