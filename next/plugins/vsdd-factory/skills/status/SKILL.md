---
name: status
description: Shows where this vsdd-factory project stands, what is in flight, each problem with the command that fixes it, and the exact next command. Use it for the project's state or next step, and to save a standing instruction the person gives.
argument-hint: "[--fix]"
---

Arguments: $ARGUMENTS

The arguments are nothing or `--fix`; for anything else, say so and run the plain form. Run one line of this block, with the Bash tool's `timeout` at 600000. An `sh` line is run as one Bash call that holds that line, its placeholders filled, and nothing else. A line that is refused, denied or not approved is not run again in any other form: say which line was not approved and stop. Unless the project's auto-allow scope already allows a call, the call asks for the person's approval.

```sh
vsdd status
vsdd status --fix
```

1. Add `--fix` only when the person typed it, or when a factory message in this session named `/vsdd-factory:status --fix` as its fix.
2. Run the line: `vsdd status`, or `vsdd status --fix`. Unless the scope allows the call, it asks for the person's approval.
3. Show all it printed, then in at most three lines the next command and each problem's fix. Exit 1 and exit 2 are answers: show the message.
4. Do not start the next command yourself. A person types it, or types `/vsdd-factory:drive`.
5. What the person wants kept across a compaction or a new session is saved by `vsdd note '<note>'`: one line of at most 200 characters, in single quotes, reworded so that it holds no single quote; never a credential. Unless the scope allows the call, it asks for the person's approval. A refusal of the note: do what it says and run the note again — a command that ran and answered is another thing than a line that was not approved.

```sh
vsdd note '<note>'
```

6. The answer ends with what this skill relays, and names no command, skill or workflow that neither this file nor the output of a command it ran names.

## If something fails

A command that exits 127, exits with a code this page does not name, or prints no JSON object where `--json` was given, could not run: show what it printed and stop. Do not call `vsdd` another way, search for it, or do its work by hand. If a hook blocks a call, do what its `Instead:` line says.
