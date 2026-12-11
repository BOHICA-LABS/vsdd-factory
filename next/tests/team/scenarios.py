"""The table of the 44 scenarios (plan proof-team-1 3.5; RT 3.4).

``CHECKS`` maps each number of the proof's page
(``rewrite/spec/packaging/proof-team.md``, "Scenarios, each with what must be
true at the end") to the names in its brackets, whole, for all 44. It is the
table ``l:brackets`` ties to the page and to the four tables
(``sync``, ``team``, ``work-claim`` and ``team-delivery`` ``-checks.toml``):
every check of the four tables is run by at least one scenario, and no
scenario names a check the tables do not hold.

``TREE`` maps each scenario to the tree that forces its case (RT 3.4):
``T0`` is the base this unit builds on, and the eight scenarios of ``T0``
are the ones this unit tests (s08, s10 to s13, s16, s18 and s22, in
``test_proof_team_base.py``); the 36 others are ``proof-team-2``'s, in the
six files by the page's groups, and the run's other checks.
"""

from __future__ import annotations

__all__ = ["CHECKS", "TREE", "T0", "TESTED_FILES"]

#: The brackets of the page, scenario by scenario: every name the page's
#: sentence holds in brackets, in the page's order. Scenario 14 and 43 name
#: no check; their clauses read [[command:sync]] and [[topic:long-commands]].
CHECKS = {
    1: ["T-CLAIM", "T-PUBLISH"],
    2: ["T-PUSH", "T-HISTORY", "T-INCOMING"],
    3: ["T-PUSH"],
    4: ["T-PUSH", "T-RELEASE"],
    5: ["T-FRESH"],
    6: ["T-FRESH"],
    7: ["T-HISTORY", "T-PUSH"],
    8: ["T-HISTORY"],
    9: ["T-INCOMING", "T-HOLD"],
    10: ["T-INCOMING"],
    11: ["T-COMBINE"],
    12: ["T-COMBINE"],
    13: ["T-COMBINE"],
    14: [],
    15: ["T-FRESH", "T-INCOMING"],
    16: ["T-REMOTE"],
    17: ["T-JOIN", "T-SOLO", "T-SWITCH"],
    18: ["T-JOIN", "T-REMOTE"],
    19: ["T-SWITCH", "T-REMOTE"],
    20: ["T-VERSION", "T-INCOMING"],
    21: ["T-WHO"],
    22: ["T-LOCAL"],
    23: ["T-SOLO", "T-BRANCH"],
    24: ["T-SETTLE", "T-WHO"],
    25: ["T-SETTLE"],
    26: ["T-SETTLE"],
    27: ["T-ORDER"],
    28: ["T-RELEASE", "T-TAKEOVER", "T-HOLD", "T-HANDOFF"],
    29: ["T-HANDOFF", "T-RELEASE", "T-REMOTE"],
    30: ["T-MINT"],
    31: ["T-PUBLISH", "T-RELEASE"],
    32: ["T-DELIVERY"],
    33: ["T-WAVE"],
    34: ["T-NOTICE", "T-ITEMS", "T-GAP", "T-NEVER"],
    35: ["T-BRANCH"],
    36: ["T-BRANCH", "T-NEVER"],
    37: ["T-DELIVERY"],
    38: ["T-NOTICE", "T-BRANCH", "T-DELIVERY"],
    39: ["T-NEVER", "T-NOTICE"],
    40: ["T-REMOTE", "T-PUSH"],
    41: ["T-COMBINE"],
    42: ["T-FRESH"],
    43: [],
    44: ["T-BRANCH", "T-NEVER"],
}

#: The tree whose state forces each scenario's case (RT 3.4): ``T0`` is the
#: base of this unit; ``T1`` adds ``team-claims``; ``T2`` adds
#: ``team-records``, ``team-handoff`` and ``team-mint``; ``T3`` adds
#: ``team-delivery``, ``hand-commits`` and what builds HC-1 to HC-4.
TREE = {
    1: "T1", 2: "T1", 3: "T1", 4: "T1", 5: "T1", 6: "T3", 7: "T1", 8: "T0",
    9: "T1", 10: "T0", 11: "T0", 12: "T0", 13: "T0", 14: "T2", 15: "T1",
    16: "T0", 17: "T1", 18: "T0", 19: "T1", 20: "T1", 21: "T2", 22: "T0",
    23: "T3", 24: "T2", 25: "T2", 26: "T2", 27: "T2", 28: "T3", 29: "T3",
    30: "T2", 31: "T1", 32: "T3", 33: "T3", 34: "T3", 35: "T3", 36: "T3",
    37: "T3", 38: "T3", 39: "T3", 40: "T3", 41: "T1", 42: "T1", 43: "T2",
    44: "T3",
}

#: The scenarios of the base tree: the ones this unit tests.
T0 = "T0"

#: The test files of the proof, by their part. Part 1 holds the eight of
#: T0 in one file (its own); part 2 holds the six files by the page's
#: groups. ``l:complete`` counts a scenario as tested once a file of the
#: page's groups stands (O7 10.4).
TESTED_FILES = {
    "part1": "test_proof_team_base.py",
    "groups": (
        "test_proof_team_claims.py",
        "test_proof_team_setups.py",
        "test_proof_team_decisions.py",
        "test_proof_team_handoff.py",
        "test_proof_team_delivery.py",
        "test_proof_team_refs.py",
    ),
}


def caller(clone) -> dict:
    """The environment of one product call made by a scenario: a marker
    the helper wrote (origin-refusals' rule, E13), carrying a shipped
    verdict -- the admission the shipped-script rule reads. One home,
    here: the proof's own file, so no scenario imports a name added to
    part 1's ``walk.py`` beside ``to`` (WR-proof-team-2-9)."""
    from tests.unit.caller_markers import write

    key = write(clone.root, session_id=f"team-{clone.name}-main")
    return {"VSDD_CALLER": key}
