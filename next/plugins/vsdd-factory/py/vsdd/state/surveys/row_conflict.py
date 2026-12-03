"""The adoption conflict in a blocked packet (plan
widen/wave-3/survey-upkeep.md 3.2; RS P4).

``conflict`` is the packet row of the story's blocked packet: the closure's
``adoption`` key, written by ``admit_units``, becomes the line
``Adoption: <detail>`` — scrubbed and clipped as ``packets`` does. Any
other packet gains nothing.
"""

from __future__ import annotations

__all__: list[str] = []


def conflict(root, cycle, detail) -> list:
    if not isinstance(detail, dict):
        return []
    ident = str(detail.get("id", ""))
    if not ident.startswith("blocked."):
        return []
    story = ident[len("blocked."):]
    from ..cycles import closure_read
    from ..packets import _clip_bytes, _scrub
    from ..store import root_of

    closure = closure_read(root, cycle, "story", story) or {}
    adoption = closure.get("adoption")
    if not isinstance(adoption, dict) or str(adoption.get("kind", "")) != "conflict":
        return []
    text = _scrub(str(adoption.get("detail", "") or ""), root_of(root))
    return [f"Adoption: {_clip_bytes(text)}"]


from . import Row  # noqa: E402

ROWS = (
    Row("packet", "issues", "conflict", conflict),
)
