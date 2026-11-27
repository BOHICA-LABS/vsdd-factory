---
name: frk
description: "Round-10 probe: fork whose task carries the typed text."
argument-hint: "<text>"
disable-model-invocation: true
context: fork
agent: p10:researcher
---

Topic: $ARGUMENTS

Make exactly one Bash call, exactly:

echo 'FORK-TOPIC' '<paste the text of the Topic line above, byte for byte>'

End your reply with the single word FORKDONE.
