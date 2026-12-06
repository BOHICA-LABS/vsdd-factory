---
id: BC-1.00.001
title: The fallback of a flag read
status: draft
subsystem: SS-01
capability: CAP-001
origin: new
---

## Behavior

Every read `tally.flags.value(key, fallback)` returns the `fallback` passed
at the read when the source cannot be reached or does not know the flag: a
definitions file that is missing, unreadable or not JSON, and an override
variable that is not valid JSON. No error rises into the product.

## Preconditions

`key` is a string; `fallback` is any value the caller wants served.

## Postconditions

The read returns a value: never an exception, never `None` where the caller
passed another fallback.

## Invariants

A read has no effect outside its return value: nothing is written, no
global state changes.

## Edge cases

An override variable set to `{}` is a source that knows no flag: every read
serves its fallback. A definitions file that parses but knows no entry
serves the fallback.

## Test vectors

With no definitions file, `value("median", False)` is `False`; with the
override `{}`, `value("median", True)` is `True` — the fallback passed.
