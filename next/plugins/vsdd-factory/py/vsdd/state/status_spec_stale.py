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
    the reach of the survey ``next`` names: with one cycle open, that
    cycle's own latest ``spec`` decision — the cycle's own evolve leaving
    the standing decision stale is the cycle's work, which the cycle's own
    decision approves (ORCH-198) — and with none, the project's latest, as
    before. The fix names the survey that opens the decision again."""
    from .store import root_of
    from .surveys.settle import stale_approved_spec

    root = root_of(root)
    cycle = _one_open_cycle(root)
    try:
        found = stale_approved_spec(root, cycle)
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
            "fix": _survey_of(root, cycle),
        }
    ]


def _one_open_cycle(root) -> str:
    """The id of the one open cycle; with none, or more than one, ``""`` —
    the project's latest decision, as before."""
    from .cycles import cycles_open

    try:
        open_cycles = cycles_open(root)
    except Exception:
        return ""
    if len(open_cycles) == 1:
        return str(open_cycles[0].get("id", ""))
    return ""


def _survey_of(root, cycle: str) -> str:
    """The survey that opens the cycle's decision again: the cycle's own
    frame for a feature cycle, ``survey spec`` for a cycle that began with
    a brief, and for the project's decision when no cycle is open."""
    if not cycle:
        return "vsdd survey spec"
    from .cycles import cycle_read

    record = cycle_read(root, cycle) or {}
    if str(record.get("kind", "")) == "feature":
        return "vsdd survey feature"
    return "vsdd survey spec"
