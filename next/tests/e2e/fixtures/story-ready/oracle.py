#!/usr/bin/env python3
"""The oracle of the story-ready fixture: the one judge of the delivered
change (plan first-run.md 3.2; decision D12 -- a check that cannot measure
fails, and the oracle lives outside the project so no agent reads it).

Run in the loaded project's checkout, never copied into it:

    cd <project> && UV_OFFLINE=1 python <run dir>/.../oracle.py

It imports `median` from `tally`, checks every test vector of contract
BC-1.01.001, the unchanged-list postcondition and the generator edge case,
and exits 0 when all hold, 1 on a miss, naming each vector in `ok: <vector>`
and `miss: <vector>` lines. A collection failure is a miss, never a crash
without a verdict.
"""

import sys
from pathlib import Path

# Run in the checkout: the checkout the command's working directory names is
# where `tally` is imported from (the script's own directory is the overlay).
sys.path.insert(0, str(Path.cwd()))

VECTORS = [
    ([3, 1, 2], 2),
    ([5], 5),
    ([4, 1, 3, 2], 2.5),
    ([2, 2, 3, 9], 2.5),
    ([1.5, 0.5], 1.0),
]


def main() -> int:
    try:
        from tally import median
    except Exception as exc:  # a missing or broken implementation is a miss
        print(f"miss: import: {exc}")
        return 1

    misses = []

    def check(label, held):
        print(f"{'ok' if held else 'miss'}: {label}")
        if not held:
            misses.append(label)

    for values, want in VECTORS:
        original = list(values)
        try:
            got = median(values)
        except Exception as exc:
            check(f"median({original}) -> {want}: raised {exc!r}", False)
            continue
        check(f"median({original}) == {want} (got {got!r})", got == want)

    empty = "median() requires at least one value"
    try:
        median([])
        check(f"median([]) raises ValueError({empty!r})", False)
    except ValueError as exc:
        check(f"median([]) raises ValueError({empty!r})", str(exc) == empty)
    except Exception as exc:
        check(f"median([]) raises ValueError({empty!r}): raised {exc!r}", False)

    unchanged = [4, 1, 3, 2]
    try:
        median(unchanged)
    except Exception as exc:
        check(f"a list passed in is unchanged: raised {exc!r}", False)
    else:
        check(f"a list passed in is unchanged (got {unchanged!r})", unchanged == [4, 1, 3, 2])

    generator = (value for value in [2, 2, 3, 9])
    try:
        got = median(generator)
    except Exception as exc:
        check(f"a generator is accepted, median((g)) == 2.5: raised {exc!r}", False)
    else:
        check("a generator is accepted, median((g)) == 2.5", got == 2.5)

    if misses:
        return 1
    print("oracle: every vector holds")
    return 0


if __name__ == "__main__":
    sys.exit(main())
