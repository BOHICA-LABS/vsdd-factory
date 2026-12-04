"""ORCH-217: no test of the e2e environment files asserts membership
directly on an environment mapping.

A failing ``assert name not in env`` prints the whole environment it
compared -- the caller's other variables among them -- and the report of a
red carries such values into a log a report-taker may keep or a hosted run
keeps as its own. Each such assertion compares a computed list of NAMES
instead (``present = sorted(n for n in NAMES if n in env); assert not
present, present``), so a failure prints names only and never a mapping.

The files this lint judges are named as a literal list -- the files that
stood under ``tests/unit/test_co_e2e_*.py`` and ``tests/unit/
test_e2e_*.py`` on the base the round co-tests-late-b was cut from (commit
6b39ed74, 2026-12-04) -- not as a glob: units in flight bring files of the
same names and must not meet this lint at their joins. A member assert
whose right side is a bare or dotted name (``env``, ``scratch.pr_env``) is
judged by its last identifier, taken when it is ``env``, ``environment``
or a name ending ``_env``; a subscript (``command["removed_env"]``) is not
judged, and neither is a composite condition.
"""

from __future__ import annotations

import re
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]

#: The judged files, named as they stand on the base of co-tests-late-b.
FILES = (
    "tests/unit/test_co_e2e_round.py",
    "tests/unit/test_e2e_fixture.py",
    "tests/unit/test_e2e_probe.py",
    "tests/unit/test_e2e_story_breaks_table.py",
    "tests/unit/test_e2e_story_driver.py",
    "tests/unit/test_e2e_story_legs.py",
    "tests/unit/test_e2e_story_loader.py",
    "tests/unit/test_e2e_story_tier.py",
)

#: One assert line whose right side is an environment mapping named bare
#: or by an attribute chain, membership asserted on it directly.
MEMBERSHIP = re.compile(
    r"^\s*assert\s+\S.*?\s+(?P<negated>not\s+)?in\s+"
    r"(?P<mapping>[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*)"
    r"\s*(?:,\s*(?P<message>.*?))?"
    r"\s*(?:#.*)?$"
)


def _is_environment_mapping(name: str) -> bool:
    last = name.rpartition(".")[2]
    return last in ("env", "environment") or last.endswith("_env")


def test_no_membership_assertion_on_an_environment_mapping():
    """Every assert of the judged files that tests membership on an
    environment mapping directly is a report of the mapping waiting to
    happen: the assertion compares a computed list of names instead."""
    offenders = []
    for relative in FILES:
        path = NEXT / relative
        assert path.exists(), relative
        for number, line in enumerate(
            path.read_text(encoding="utf-8").splitlines(), 1
        ):
            found = MEMBERSHIP.match(line)
            if found and _is_environment_mapping(found.group("mapping")):
                offenders.append(f"{relative}:{number}: {line.strip()}")
    assert not offenders, (
        "an assert tests membership on an environment mapping directly; "
        "compare a computed list of names instead "
        "(ORCH-217):\n" + "\n".join(offenders)
    )
