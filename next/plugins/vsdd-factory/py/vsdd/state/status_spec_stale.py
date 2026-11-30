"""The status section ``spec-stale`` (plan widen/wave-2/survey-story.md 3.3;
P3OPS-10 part 3): the approved specification a hand edit made stale.

File reads only (plan status.md 3.3): the section reads the decision
records and their digests and writes nothing. A store it cannot read is no
problem of this row — the object's ``unreadable`` names the record.
"""

from __future__ import annotations

__all__: list[str] = []


def problems(root, obj) -> list[dict]:
    """The one problem when the latest ``spec`` decision is stored
    ``approved`` and reads stale: the specification changed after the
    approval, and the next survey opens that decision again (P3OPS-10 part
    2). Nothing stored ``approved``, or nothing stale, is no problem. The
    reading is the one predicate the reopening and the story survey share
    (:func:`surveys.settle.stale_approved_spec`, WR-survey-story-10), over
    every cycle's decisions."""
    from .store import root_of
    from .surveys.settle import stale_approved_spec

    root = root_of(root)
    try:
        found = stale_approved_spec(root, "")
    except Exception:
        return []
    if found is None:
        return []
    qualified, _record = found
    return [
        {
            "code": "spec_stale",
            "text": (
                f"the specification changed after decision {qualified} approved it; "
                "the next survey opens that decision again, or undo the change"
            ),
            "fix": "vsdd survey spec",
        }
    ]
