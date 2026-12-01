"""The survey frame's team row (T-FRESH; plan team-sync 3.4, promise RS
P1): the opening sync of every survey, placed after ``marker`` and before
the preconditions of every frame — a run starts from what the team has
pushed. The row raises :class:`Stop` with ``sync.opening``'s text when it
is not empty; nothing is written and no lock is taken by the row itself.

The story is a frame like the others once ``survey-build`` lands
(``X/test_survey_build__team_sync.py`` holds that leg); until then a story
survey on a team clone starts with no fetch.
"""

from __future__ import annotations

from . import Ctx, Row, Stop

__all__: list[str] = []


def _opening(ctx: Ctx) -> None:
    from ..sync import opening

    text = opening(ctx.root)
    if text:
        raise Stop(text)


ROWS = (
    Row("survey", "marker", "team_sync", _opening),
)
