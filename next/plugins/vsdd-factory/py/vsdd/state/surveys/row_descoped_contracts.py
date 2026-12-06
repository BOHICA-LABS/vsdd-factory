"""The release packet's line for a contract descoped with its story
(ORCH-726; row 75's answer): a person sees at the release which contracts
no story of the cycle delivered. One packet row after ``assessment``;
nothing where the cycle holds none, and nothing for any decision that is
not a ``release``."""

from __future__ import annotations

__all__: list[str] = []

from . import Row


def descoped_contracts(root, cycle, detail) -> list[str]:
    """The section's lines: the heading and one line a contract of the
    coverage view's ``descoped`` that a story of the packet's cycle is among
    the descoped stories of; empty for any other decision, empty when no
    contract of the cycle is descoped with its story. The row asks the view
    only where a story of the packet's cycle carries the descope's mark,
    through the view's own guarded read: a cycle with no descoped story
    reads no closure through the view, so its packet never waits where the
    base answers (the ruling on the third round's report). A view that
    cannot be read — a closure the store refuses or cannot parse, a file
    that cannot be read — says nothing of a descope: the row answers empty
    and the packet keeps the frame's own line."""
    if not isinstance(detail, dict) or str(detail.get("_kind", "")) != "release":
        return []
    from ..catalogue import coverage, entries, story_descoped
    from ..store import StoreCorrupt, StoreRefused, root_of

    project = root_of(root)
    stories_of_cycle = [entry for entry in entries(project, "story")
                        if str((entry.frontmatter or {}).get("cycle", "")) == str(cycle)]
    if not any(story_descoped(root, one) for one in stories_of_cycle):
        return []
    # The view's own read of a closure can leave with a fault the base's
    # packet never met (the view raises where its status predicates cannot
    # measure a record): the packet's answer is the frame's, not a fault.
    try:
        view = coverage(project)
    except (StoreRefused, StoreCorrupt, ValueError, RecursionError):
        return []
    apart = set(view.get("descoped") or ())
    if not apart:
        return []
    of_cycle = {one.id for one in stories_of_cycle}
    rows = []
    for row in view["contracts"]:
        stories = [one for one in row.get("descoped") or [] if one in of_cycle]
        if row["id"] in apart and stories:
            rows.append(f"- {row['id']}: descoped with its story {', '.join(stories)}")
    if not rows:
        return []
    return ["### Contracts no story of the cycle delivered", *rows]


ROWS = (
    Row("packet", "assessment", "descoped_contracts", descoped_contracts),
)
