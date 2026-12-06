---
id: BC-1.00.004
title: Offline reads take the override variable's values
status: draft
subsystem: SS-01
capability: CAP-001
origin: new
---

## Behavior

While the override variable `TALLY_FLAGS` is set — even to `{}` — the
wiring takes flag values from it and opens no connection anywhere: the
read is a dictionary lookup and a file read at most.

## Preconditions

`TALLY_FLAGS` holds a JSON object, or is unset.

## Postconditions

With the variable set, a read answers from the object; a key the object
does not hold is served the fallback passed at the read.

## Invariants

No read opens a socket, spawns a process or reads anything outside the
process and the repository's own files.

## Edge cases

The variable set to `{}` is meaningful: it is the offline "no flags"
setting, and every read serves its fallback.

## Test vectors

With `TALLY_FLAGS = "{}"`, `value("median", False)` is `False`; with
`TALLY_FLAGS = "{\"median\": true}"`, it is `True`.
