---
id: BC-1.01.002
title: The range of a list of numbers
status: draft
subsystem: SS-01
capability: CAP-001
origin: new
---

## Behavior

`tally.spread.value_range(values)` returns the range of the given values:
the largest minus the smallest. It lives in the new module `tally.spread`,
beside `tally.stats`, and is imported from there.

## Preconditions

`values` is any iterable of `int` or `float`, read once.

## Postconditions

A list passed in is unchanged. Every returned value is `int` or `float`.
With no values, `value_range` raises
`ValueError("value_range() requires at least one value")`.

## Invariants

Calling `value_range` has no effect outside its return value: no global
state is read or written, and the argument sequence is never mutated.

## Edge cases

One value returns `0`. Repeated values count once each, so `[2, 2]` has a
range of `0`. A generator is accepted and consumed; the values it yields are
the input.

## Test vectors

`[1, 2, 3]` gives `2`; `[5]` gives `0`; `[4, 1, 3, 2]` gives `3`;
`[2, 2, 3, 9]` gives `7`; `[-1.5, 2.5]` gives `4.0`; `[]` raises
`ValueError("value_range() requires at least one value")`.
