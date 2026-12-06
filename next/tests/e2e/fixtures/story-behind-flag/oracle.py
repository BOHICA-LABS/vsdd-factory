#!/usr/bin/env python3
"""The oracle of the story-behind-flag fixture: the one judge of the
delivered change (decision D12 -- a check that cannot measure fails, and
the oracle lives outside the project so no agent reads it).

Run in the loaded project's checkout, never copied into it:

    cd <project> && UV_OFFLINE=1 python <run dir>/.../oracle.py

It reads the flag `median` through the project's own interface
(`tally.flags.value`, which honours the override variable TALLY_FLAGS at
every read) and sets that override ITSELF, in its own process, for each
of the two states -- the probe starts the oracle with the driver's own
environment, where no leg, tier or workflow sets TALLY_FLAGS, and a
correct delivery adds no definitions entry, so the ambient environment
would always read the flag off (WR-flags-duties-1).

Flag off (the override ``{}``): ``median`` must raise
``NotImplementedError`` -- that is the flag-off state, AC-5 of the story
-- and a delivery that serves the median with the flag ignored is a miss.
Flag on (the override ``{"median": true}``): it checks every test vector
of contract BC-1.01.001, the unchanged-list postcondition and the
generator edge case. It exits 0 only when both states hold, 1 on a miss,
naming each check in `ok: <vector>` and `miss: <vector>` lines. A
collection failure is a miss, never a crash without a verdict.
"""

import os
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

#: The two states' overrides, set in this process (WR-flags-duties-1):
#: the probe starts the oracle with the driver's own environment, where
#: no leg, tier or workflow sets TALLY_FLAGS.
OVERRIDES = {"off": "{}", "on": '{"median": true}'}


def main() -> int:
    try:
        from tally import flags
    except Exception as exc:  # a missing or broken interface is a miss
        print(f"miss: the flag interface cannot be imported: {exc}")
        return 1

    misses = []

    def check(label, held):
        print(f"{'ok' if held else 'miss'}: {label}")
        if not held:
            misses.append(label)

    def median_of(state, wanted):
        """The delivered ``median``, imported with the state's override in
        force; a missing implementation is a miss, never a crash, and the
        miss names the state's judgement (``wanted``)."""
        try:
            from tally import median
        except Exception as exc:
            check(f"the {state} state of median cannot be judged: "
                  f"tally.median cannot be imported: {exc} (wanted: {wanted})",
                  False)
            return None
        return median

    # The flag-off state (AC-5): with the override empty the read is the
    # fallback, and the delivered median must raise NotImplementedError.
    os.environ[flags.OVERRIDE_ENV] = OVERRIDES["off"]
    off = median_of("flag-off", "NotImplementedError")
    if off is not None:
        try:
            got = off([3, 1, 2])
            check(f"median([3, 1, 2]) with the flag off raises NotImplementedError "
                  f"(returned {got!r})", False)
        except NotImplementedError:
            check("median([3, 1, 2]) with the flag off raises NotImplementedError", True)
        except Exception as exc:
            check(f"median([3, 1, 2]) with the flag off raises NotImplementedError "
                  f"(raised {exc!r})", False)

    # The flag-on state: every vector, the empty sequence, the unchanged
    # list and the generator edge case hold.
    os.environ[flags.OVERRIDE_ENV] = OVERRIDES["on"]
    median = median_of("flag-on", "the vectors of BC-1.01.001")
    if median is not None:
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
            check(f"a list passed in is unchanged (got {unchanged!r})",
                  unchanged == [4, 1, 3, 2])
        except Exception as exc:
            check(f"median({unchanged}) raised {exc!r}", False)

        generator = (value for value in [2, 2, 3, 9])
        check("a generator is accepted, median((g)) == 2.5", median(generator) == 2.5)

    if flags.OVERRIDE_ENV in os.environ:  # the variable this run saved
        del os.environ[flags.OVERRIDE_ENV]
    if misses:
        return 1
    print("oracle: every vector holds")
    return 0


if __name__ == "__main__":
    sys.exit(main())
