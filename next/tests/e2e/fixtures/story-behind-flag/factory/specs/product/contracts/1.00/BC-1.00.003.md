---
id: BC-1.00.003
title: The kill switch takes effect without a restart
status: draft
subsystem: SS-01
capability: CAP-001
origin: new
---

## Behavior

A change to a flag's value — the definitions file edited, or the override
variable set — takes effect in a running product within
`flags.kill_switch_seconds` (30 s), without a restart: the reads are not
cached, so the next read serves the new value.

## Preconditions

The product is running; the change is written to `tally/flags.json` or made
in the process environment.

## Postconditions

A read made after the change and within 30 s reflects it.

## Invariants

No read caches its answer beyond the read itself; no background job is
needed to propagate a change.

## Edge cases

Two changes inside the window: the last one written before the read is the
one the read serves.

## Test vectors

With the process holding an imported `tally.flags`, changing
`TALLY_FLAGS={"median": true}` makes the next `value("median", False)` read
`True`.
