"""The walled place, read from the registry (finding WR-spike-walled-9): one
helper for the unit's six test files, so no test types the literal beside
the constant it ties — launch note 5, a place is taken from the registry,
never typed."""

from __future__ import annotations


def walled_rel() -> str:
    """The walled ledger directory: the kind's second place, the directory
    of the glob cell's second alternative, read from the registry."""
    from vsdd.state import artifacts

    kind = artifacts.registry().kinds["spike-ledger-entry"]
    alternates = kind.alternate_rels("SP-001")
    assert len(alternates) == 1, alternates
    return alternates[0][: -len("/SP-001.md")]


WALLED_REL = walled_rel()
