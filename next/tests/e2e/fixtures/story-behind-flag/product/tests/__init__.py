"""The tally test suite's setup (package F4): the flags double.

Every test of the suite reads flags in process, with no network: the double
is :mod:`tally.flags` itself, whose values come from the definitions file
``tally/flags.json`` and from the override variable ``TALLY_FLAGS``. A test
that sets the variable to a JSON object — even ``{}`` — decides every read
in its process; a test that does not sees the applied definitions.

:func:`reset` is the setup a test may call between cases to fall back to
the process environment's own setting, so one test's override never leaks
into the next.
"""

import os

from tally.flags import OVERRIDE_ENV


def reset():
    """The suite's setup: the override returns to the environment's own
    value, the values the suite was started with."""
    given = os.environ.get(OVERRIDE_ENV)
    os.environ.pop(OVERRIDE_ENV, None)
    if given:
        os.environ[OVERRIDE_ENV] = given
