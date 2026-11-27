---
name: msk
description: "Round-10 probe: typed main-session skill; echo the arguments line."
argument-hint: "<text>"
disable-model-invocation: true
---

Arguments: $ARGUMENTS

Make exactly one Bash call, exactly:

echo 'MAIN-ARGS' '<the text of the Arguments line above, byte for byte>'

Then reply with the single word MSDONE and nothing else.
