"""The round fix-hosted-7's own test of the landed cross comparison
(ORCH-479 d, e).

``tests/cross/test_hub_state__wf_maintain.py`` compares the project
directory the product answers -- a RESOLVED path, the root finder reads
every root by realpath -- with the hub of the world that
``tests/unit/hub_project.py`` makes, which is the temporary folder as
``tempfile`` names it: on macOS the temporary root stands behind a symbolic
link (/var is a link to /private/var), the two forms of one directory
differ, and the landed test failed there and nowhere else. Here the
comparison is held under a linked temporary root on every leg, Linux among
them: the cases below point ``tempfile`` at a symbolic link for the length
of a test and then build the hub's world the way the landed test does.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[1]


def _linked_temp_root(monkeypatch, tmp_path: Path) -> Path:
    """Point ``tempfile`` at a symbolic link to a real folder under pytest's
    own ``tmp_path`` -- the shape a macOS runner gives every temporary path.
    Both knobs are put back by monkeypatch: the environment's ``TMPDIR`` and
    ``tempfile.tempdir``. Skips, by name, where the file system refuses a
    symbolic link."""
    real = tmp_path / "real"
    real.mkdir()
    link = tmp_path / "link"
    try:
        link.symlink_to(real, target_is_directory=True)
    except (NotImplementedError, OSError) as exc:
        pytest.skip(f"this file system refuses a symbolic link: {exc}")
    monkeypatch.setenv("TMPDIR", str(link))
    monkeypatch.setattr(tempfile, "tempdir", str(link))
    return link


def test_maintain_surveys_at_a_hub_under_a_linked_temp_root(
        monkeypatch, tmp_path):
    """The hub's world is built through the fixture's ``make`` with no
    argument, as the landed test does -- the base then comes from
    ``tempfile``, the unresolved form -- and ``survey maintain --repo`` is
    played for both members through the fixture's own helper. The landed
    comparison is asserted in its repaired form: both sides resolved."""
    _linked_temp_root(monkeypatch, tmp_path)

    from tests.unit import wf_maintain_project as wfmp
    from tests.unit.hub_project import make as make_hub_world

    with make_hub_world() as root:
        for member in ("api", "web"):
            code, data, err = wfmp.survey(root.hub, "--repo", member)
            assert code == 0, (member, err)
            assert data.get("project_dir"), member
            member_dir = Path(data["project_dir"])
            assert member_dir.parent == (Path(root.hub) / "repos").resolve(), (
                member, member_dir)


def test_the_landed_test_passes_under_a_linked_temp_root(
        monkeypatch, tmp_path):
    """The landed test's own function, called under the linked temporary
    root: the landed comparison holds there too, in its repaired form. The
    round's break -- the repair taken back out of the landed test -- is
    shown here (tests/unit/fix_hosted_7_breaks.json)."""
    _linked_temp_root(monkeypatch, tmp_path)

    from tests.cross.test_hub_state__wf_maintain import (
        test_maintain_at_a_hub,
    )

    test_maintain_at_a_hub()
