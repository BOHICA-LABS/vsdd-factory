"""The project builder the survey-upkeep tests start from (plan
widen/wave-3/survey-upkeep.md section 2).

On ``survey_build_project``, ``survey_plan_project``, ``story_ready`` and
the ``gh`` double of the delivery-pr fixtures. Real stores throughout; every
project lives under ``tmp_path``.
"""

from __future__ import annotations

from pathlib import Path

from . import survey_build_project as sb
from . import survey_plan_project as spp
from .delivery_fixtures import CYCLE, STORY  # noqa: F401 - re-exported

RELEASE_TAG = "v1.2.0"
RELEASE_VERSION = "1.2.0"
RELEASE_CYCLE = "product-0"


def make(tmp_path, *, tag: str = RELEASE_TAG) -> Path:
    """The story-ready project with one open product cycle and one released
    cycle stored the way the tool releases it — version ``1.2.0``, the
    release closure's tag ``v1.2.0`` —: the hotfix opening's base."""
    root = sb.make(tmp_path)
    released(root)
    return root


def released(root, *, version: str = RELEASE_VERSION, tag: str = RELEASE_TAG,
             cycle: str = RELEASE_CYCLE, at_head: bool = True) -> str:
    """A released cycle the way the tool's own release stores one
    (WR-survey-upkeep-1): the closed record's ``version`` spells no tag,
    the release closure holds ``version`` and ``tag`` apart; the tag is
    annotated at the head when ``at_head`` (the opening's ``target_of``
    needs the tag to resolve). Returns the tag."""
    spp.release_baseline(root, version=version, cycle=cycle)
    from vsdd.state.cycles import closure_update

    def closure(record: dict) -> None:
        record.update({"version": version, "tag": tag, "state": "closed"})

    closure_update(root, cycle, "release", "", closure)
    if at_head:
        sb.tag_at_head(root, tag)
    return tag


def vsdd(root, *args: str, **kw):
    """One ``vsdd`` call through the dispatcher (HOME outside the project)."""
    return sb.vsdd(root, *args, **kw)
