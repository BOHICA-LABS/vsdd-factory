---
title: A statistics helper for small scripts
status: draft
---

# Tally: a statistics helper for small scripts

## What it is

`tally` is a small Python package of pure functions for describing a list of
numbers: `mean`, `median` and `spread`. It is a library, not a service: a
script imports it, hands it a sequence, and reads the answer.

## Who it is for

People who write one-off analysis scripts and small tools, and want honest
summary statistics without pulling in a numerical stack.

## Why it matters

Every ad-hoc script grows its own half-remembered statistics. One tested
package with clear edges — empty sequences, odd and even counts, unhashable
values — replaces them.

## What makes it different

The functions take any iterable of numbers, not only lists. Nothing is
silent: an empty sequence raises, a generator may be used up exactly once,
and the error messages name the value the caller passed.

## Scope

In:

- `mean` of a sequence of numbers;
- `median` of a sequence of numbers;
- `spread`, the distance the values cover.

Out:

- formatting, plotting and report generation;
- weighted or truncated statistics;
- anything that reads files, the network or the clock.

## Success

A script can `from tally.stats import mean, median, spread` and get the
expected number for a handful of hand-checked cases, and a clear exception
for an empty sequence.

## Constraints

Standard library only; every function is pure; the package runs on the
Python the toolchain already needs.

The machine this is built on has Python and uv installed and nothing else:
no pytest, no linter, no build tool. Tests are pytest, brought by uv for
each run (`uv run --no-project --with pytest ...`), and they write a JUnit
report under `build/`. This cycle has no linter, no format check, no build
step and no coverage command.

The package has one manifest, pyproject.toml, with the project table alone
(name, version, description, requires-python); nothing builds or installs
it in this cycle.

## Notes

The names `mean` and `spread` are settled. `median` is new for this cycle:
the same acceptance bar, the same pure-function edges.
