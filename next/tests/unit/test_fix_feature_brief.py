"""The feature frame's ``brief`` key (ORCH-236, clause 1, through the real
``vsdd survey feature``).

The survey says whether a brief stands: ``config.frame.brief`` is the
brief's path (project-relative) when the file of the artifact kind ``brief``
stands on disk, and the empty string when it does not — read from the
registry and the disk, never from the baseline's word: a released brownfield
project has a version as its baseline and still no brief. The breaks that
guard each clause live in ``fix_feature_brief_breaks.json`` beside the
feature workflow's table.
"""

from __future__ import annotations

from tests.unit import survey_plan_project as spp
from tests.unit.state_fixtures import CYCLE
from tests.unit.test_fix_feature_baseline_resurvey import (  # noqa: F401  (fixtures of the measured shape)
    REQUEST_TEXT,
    _age_lock,
    _project,
    _survey_feature,
)

BRIEF_REL = ".factory/specs/product/brief.md"


def _greenfield_approved_brief(tmp_path):
    """The greenfield project with an approved brief the ruling names:
    `spp.make(brief=False)`, the brief opened and approved, the standing
    specification approved, and the cycle released — so the key is read
    while the baseline is a version, never the baseline's word."""
    root = spp.make(tmp_path, brief=False)
    spp.open_brief_file(root)
    spp.approve_brief(root, CYCLE)
    spp.approve_spec(root, CYCLE)
    spp.release_baseline(root, cycle=CYCLE)
    return root


def _frame(root, tmp_path, key: str) -> dict:
    code, data = _survey_feature(root, tmp_path, key=key)
    assert code == 0, data
    frame = data["config"]["frame"]
    assert isinstance(frame, dict), data
    return frame


def test_an_ingested_project_has_no_brief(tmp_path) -> None:
    """The measured shape: an ingest writes no brief, and the frame says so."""
    root = _project(tmp_path, standing=True)
    frame = _frame(root, tmp_path, key=spp.caller_key(root))
    assert frame["brief"] == "", frame
    assert frame["baseline"] == "ingest", frame


def test_a_released_brownfield_project_has_no_brief(tmp_path) -> None:
    """Never from the baseline's word: the baseline is a version, the key
    is still the empty string."""
    root = _project(tmp_path, release=True)
    frame = _frame(root, tmp_path, key=spp.caller_key(root))
    assert frame["brief"] == "", frame
    assert frame["baseline"] == "v1.2.0", frame


def test_an_approved_brief_names_its_path(tmp_path) -> None:
    """A greenfield project whose brief is approved: the key is its
    project-relative path, though the baseline is a version."""
    root = _greenfield_approved_brief(tmp_path)
    frame = _frame(root, tmp_path, key=spp.caller_key(root))
    assert frame["brief"] == BRIEF_REL, frame
    assert frame["baseline"] == "v1.2.0", frame


def test_a_brief_deleted_by_hand_reads_empty(tmp_path) -> None:
    """The key is read from the disk each survey: a brief gone since the
    last one reads the empty string, so the run stops naming it. Built on
    the greenfield project with an approved brief."""
    root = _greenfield_approved_brief(tmp_path)
    path = root / BRIEF_REL
    key_a = spp.caller_key(root)
    frame = _frame(root, tmp_path, key=key_a)
    assert frame["brief"] == BRIEF_REL, frame
    path.unlink()
    _age_lock(root)
    key_b = spp.caller_key(root, session="sess-b-brief-gone")
    frame = _frame(root, tmp_path, key=key_b)
    assert frame["brief"] == "", frame
