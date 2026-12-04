---
id: BC-1.01.001
title: The median of a list of numbers
status: draft
subsystem: SS-01
capability: CAP-001
origin: new
---

## Behavior

`tally.stats.median(values)` returns the median of the given values. It is
exported from `tally` beside `mean` and `variance` and listed in `__all__`.
With an odd count of values it returns the middle element of the ascending
values, as it is; with an even count it returns `(a + b) / 2` of the two
middle elements, where `a` is the lower and `b` the higher.

## Preconditions

`values` is any iterable of `int` or `float`, read once.

## Postconditions

A list passed in is unchanged. Every returned value is `int` or `float`.
With no values, `median` raises
`ValueError("median() requires at least one value")`, as `mean` and
`variance` word theirs.

## Invariants

Calling `median` has no effect outside its return value: no global state is
read or written, and the argument sequence is never mutated.

## Edge cases

One value returns that value. Repeated values each count, so
`[2, 2, 3, 9]` is one four-element list. A generator is accepted and
consumed; the values it yields are the input.

## Test vectors

`[3, 1, 2]` gives `2`; `[5]` gives `5`; `[4, 1, 3, 2]` gives `2.5`;
`[2, 2, 3, 9]` gives `2.5`; `[1.5, 0.5]` gives `1.0`; `[]` raises
`ValueError("median() requires at least one value")`.
