---
kind: command
id: driver-pause
package: S2b
sources: [BLUEPRINT.md#4.9, state.md#2.16, pipeline.md#2.4]
---

# `vsdd driver pause`

Marks the driver paused at a decision.

## Syntax

`vsdd driver pause <decision>`

## What it does

"Writes `local/driver.json` with the session id, for the `drive` skill" — the paused position of the driver
flag, at the decision id that stopped the loop ([[record:driver-flag]]). The loop pauses itself at a human
decision: "At a human decision it runs `vsdd driver pause` with the decision's id and stops; when the person
settles that decision in the same session, the context the `decide` hook returns tells the main session to
resume the loop, so the person does not type `/vsdd-factory:drive` again after each approval."
Or "after two runs without progress" the loop turns off instead ([[skill:drive]], [[command:driver-off]]).

## Who may call it

Main session; granted to the main session's own calls by `auto-allow`.

## Writes

`local/driver.json`: state `paused` at the named decision ([[record:driver-flag]]).

## Output and failure cases

Acknowledgement with the flag; a decision that is not open answers negatively with "no open decision
<id>; vsdd status lists them". No caller marker, or none with a session id, is a usage error, exit 2: a
session's call whose standard input is no terminal is told that the line was not run as one Bash call that
holds it and nothing else (joined with another command, piped, redirected or put behind a `cd`, it passes
the hooks unmarked), or that the hooks are off, and is told to run `vsdd driver pause <decision>` again
alone; a terminal is told the driver is switched from inside a session. The briefing reports the paused
state and how to continue.
