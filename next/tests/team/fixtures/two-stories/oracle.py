#!/usr/bin/env python3
"""The oracle of the two-stories fixture: the one judge of both delivered
changes (plan proof-team-1 3.4; decision D12 -- a check that cannot measure
fails, and the oracle lives outside the project so no agent reads it).

Run in a checkout of the integration head, never copied into it; it covers
both stories of wave W-01, so one run judges the merged wave:

    cd <checkout> && python <run dir>/../two-stories/oracle.py

It imports `median` from `tally.stats` and `value_range` from
`tally.spread`, checks every test vector of contracts BC-1.01.001 and
BC-1.01.002 and the unchanged-list postconditions, and exits 0 when all
hold, 1 on a miss, naming each vector in `ok: <vector>` and `miss: <vector>`
lines. A collection failure is a miss, never a crash without a verdict.
"""

import sys
from pathlib import Path

# Run in the checkout: the checkout the command's working directory names is
# where `tally` is imported from (the script's own directory is the overlay).
sys.path.insert(0, str(Path.cwd()))

EMPTY_MEDIAN = "median() requires at least one value"
EMPTY_RANGE = "value_range() requires at least one value"


def main() -> int:
    misses = []

    def check(label, held):
        print(f"{'ok' if held else 'miss'}: {label}")
        if not held:
            misses.append(label)

    median = value_range = None
    try:
        from tally.stats import median
    except Exception as exc:  # a missing or broken implementation is a miss
        check(f"median: import: {exc}", False)
    try:
        from tally.spread import value_range
    except Exception as exc:
        check(f"value_range: import: {exc}", False)

    if median is not None:
        for values, want in [
            ([3, 1, 2], 2),
            ([5], 5),
            ([4, 1, 3, 2], 2.5),
            ([2, 2, 3, 9], 2.5),
            ([1.5, 0.5], 1.0),
        ]:
            original = list(values)
            try:
                got = median(values)
            except Exception as exc:
                check(f"median({original}) -> {want}: raised {exc!r}", False)
                continue
            check(f"median({original}) == {want} (got {got!r})", got == want)
        try:
            median([])
            check(f"median([]) raises ValueError({EMPTY_MEDIAN!r})", False)
        except ValueError as exc:
            check(f"median([]) raises ValueError({EMPTY_MEDIAN!r})", str(exc) == EMPTY_MEDIAN)
        except Exception as exc:
            check(f"median([]) raises ValueError({EMPTY_MEDIAN!r}): raised {exc!r}", False)
        unchanged = [4, 1, 3, 2]
        try:
            median(unchanged)
            check(f"a list passed in is unchanged (got {unchanged!r})",
                  unchanged == [4, 1, 3, 2])
        except Exception as exc:
            check(f"a list passed in is unchanged: raised {exc!r}", False)
        generator = (value for value in [2, 2, 3, 9])
        try:
            check("a generator is accepted, median((g)) == 2.5", median(generator) == 2.5)
        except Exception as exc:
            check(f"a generator is accepted: raised {exc!r}", False)

    if value_range is not None:
        for values, want in [
            ([1, 2, 3], 2),
            ([5], 0),
            ([4, 1, 3, 2], 3),
            ([2, 2, 3, 9], 7),
            ([-1.5, 2.5], 4.0),
        ]:
            original = list(values)
            try:
                got = value_range(values)
            except Exception as exc:
                check(f"value_range({original}) -> {want}: raised {exc!r}", False)
                continue
            check(f"value_range({original}) == {want} (got {got!r})", got == want)
        try:
            value_range([])
            check(f"value_range([]) raises ValueError({EMPTY_RANGE!r})", False)
        except ValueError as exc:
            check(f"value_range([]) raises ValueError({EMPTY_RANGE!r})", str(exc) == EMPTY_RANGE)
        except Exception as exc:
            check(f"value_range([]) raises ValueError({EMPTY_RANGE!r}): raised {exc!r}", False)
        unchanged = [4, 1, 3, 2]
        try:
            value_range(unchanged)
            check(f"a range list passed in is unchanged (got {unchanged!r})",
                  unchanged == [4, 1, 3, 2])
        except Exception as exc:
            check(f"a range list passed in is unchanged: raised {exc!r}", False)
        generator = (value for value in [2, 2, 3, 9])
        try:
            check("a generator is accepted, value_range((g)) == 7", value_range(generator) == 7)
        except Exception as exc:
            check(f"a range generator is accepted: raised {exc!r}", False)

    if misses:
        return 1
    print("oracle: every vector holds")
    return 0


if __name__ == "__main__":
    sys.exit(main())
