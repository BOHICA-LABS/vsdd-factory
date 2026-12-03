"""The story frame's team row (promise RS P1, wave-3 ORDER.md 6.1 row 1):
``survey story`` runs the survey table's rows placed after ``marker``, so
the team_sync opening sync runs for a story too. First runs when
``survey-build`` is on the tree below this unit; until then the module is
imported and its checks skip, naming the unit and the promise.
"""

from __future__ import annotations

import pytest


def _survey_build_present() -> bool:
    try:
        import vsdd.state.surveys.story  # noqa: F401 - the frame's own module

        return True
    except ImportError:
        return False


def test_story_frame_holds_the_team_row(tmp_path, monkeypatch):
    if not _survey_build_present():
        pytest.skip("survey-build is not on this tree: RS P1 runs when it lands")
    from tests.unit._team_sync import pair
    from tests.unit import story_ready
    from vsdd.state.sync import sync
    from vsdd.cli import dispatch
    import io
    import vsdd.state.sync as sync_module

    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    # a story survey on a team clone runs the opening sync: with the remote
    # gone, the survey refuses with the sync's outcome, not silence. The
    # caller marker is written first, as every survey call carries one
    # (finding WR-team-sync-12: no marker was written), and the claims row
    # is answered so the sync's own outcome is what the answer names.
    monkeypatch.setattr(sync_module, "claims_built", lambda: True)
    key = story_ready.write_caller(ns.origin)
    moved = ns.bare.with_name("moved-away.git")
    ns.bare.rename(moved)
    try:
        out, err = io.StringIO(), io.StringIO()
        code = dispatch.main(
            ["-C", str(ns.origin), "survey", "story", "--subject", "S-1.01", "--json"],
            stdout=out, stderr=err, stdin_tty=True,
            environ={"HOME": str(ns.origin.parent / "home"), "VSDD_CALLER": key},
        )
        # a stopped survey exits non-zero: the row's Stop is the answer,
        # not silence (finding WR-team-sync-12: the exit code was discarded)
        assert code != 0, text if (text := out.getvalue()) else err.getvalue()
        text = out.getvalue()
        assert '"state"' in text or "no run starts" in text
        assert "no run starts: the opening sync ended" in text, text
    finally:
        moved.rename(ns.bare)
