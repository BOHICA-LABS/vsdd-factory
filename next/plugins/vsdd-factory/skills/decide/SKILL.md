---
name: decide
description: Settle a factory decision that is waiting on you.
argument-hint: "<id> <choice> [key=value ...] [-- note]"
disable-model-invocation: true
---

The hook runner has already recorded this decision, or refused it and told the person why.
Do not run `vsdd decide`. Relay the recorded decision and the next command from the context you were given,
in at most three lines.

If no such context was given, nothing was recorded: say so. The person types the command again.

If the context says the driver was paused at this decision, run these two lines.
An `sh` line is run as one Bash call that holds that line, its placeholders filled, and nothing else. Unless the scope allows the call, it asks for the person's approval.

```sh
vsdd driver on
vsdd status --json
```

Then carry on as `/vsdd-factory:drive` does from its step 3, with the `next` of that reply. If those steps
are no longer in front of you, ask the person to type `/vsdd-factory:drive`.

A line that is refused, denied or not approved is not run again in any other form: say which line was not approved and stop. The answer ends with what this skill relays, and names no command, skill or workflow that neither this file, the context you were given, nor the output of a command it ran names.
