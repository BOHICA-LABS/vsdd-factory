---
id: BC-1.00.002
title: Startup while the source cannot be reached
status: draft
subsystem: SS-01
capability: CAP-001
origin: new
---

## Behavior

The product starts, within one second, while the flag source cannot be
reached: the definitions file is absent or unreadable, and the override
variable holds anything at all.

## Preconditions

The process starts with the module `tally/flags.py` importable.

## Postconditions

Importing `tally` and performing reads completes; the first read returns
within one second.

## Invariants

Startup never waits on a network and never opens one: the source is a file
on the same disk and the override is an environment variable.

## Edge cases

A definitions file of any size up to one megabyte does not delay the first
read beyond the second the contract grants.

## Test vectors

With `TALLY_FLAGS` unset and no `tally/flags.json`, importing `tally` and
reading `value("median", False)` completes in under one second.
