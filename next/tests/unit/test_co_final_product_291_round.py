"""The round co-final-product-291's own tests: what has no home in a landed
file. The guard of ``gates.release._delivered`` (co-final-product-267-C2-2,
(Q3)) is held here by plain objects, one a line, beside the real hub release
the landed hub tests play (``test_hub_deliver_release.py``); ORCH-1450's and
ORCH-1506's homes are the landed round file of co-final-product-267, and
ORCH-1449's is the page itself (``rewrite/spec/commands/release.md``), which
no test pins."""

from __future__ import annotations

SHA = "a" * 40


def test_delivered_holds_the_descoped_guard():
    """``_delivered`` answers false for a closure that carries ``descoped``
    and holds no ``delivery.merged_sha``, before the closed and the
    delivered-position arms (co-final-product-267-C2-2): the survey's
    descope closes the closure, so a closed state alone counts a descoped
    story as delivered and a hub releases the member that shipped nothing.
    A recorded merge wins — the sha beside the mark is delivered, by the
    one definition of ORCH-1450 — and a closure without the mark is
    delivered as on the base."""
    from vsdd.gates.release import _delivered

    # the base's arms, without the mark
    assert _delivered({"state": "closed"})
    assert _delivered({"position": "delivered"})
    assert _delivered({"delivery": {"merged_sha": SHA}})
    # the guard: a descoped closure with no recorded merge is not delivered,
    # however it stands closed or positioned
    assert not _delivered({"state": "closed", "descoped": "blocked.S-1.01@c-1"})
    assert not _delivered({"position": "delivered",
                           "descoped": "merge.S-1.01@c-1"})
    assert not _delivered({"state": "closed", "descoped": "spec-gap.S-1.01@c-1",
                           "stages": {"green": {"state": "done", "sha": SHA}}})
    # a recorded merge wins over the mark
    assert _delivered({"state": "closed", "descoped": "blocked.S-1.01@c-1",
                       "delivery": {"merged_sha": SHA}})
    # an open, undelivered closure is no delivered story, as on the base
    assert not _delivered({"state": "open", "position": "ready"})
