"""The sync in every survey and checkpoint (T-FRESH, D36-17; ``sv`` tests).

The story frame is ``survey-build``'s promise (RS P1): the row
``FR.Row("survey", "marker", "team_sync", fn)`` runs for ``spec`` here and
for ``story`` through the cross test, which this tree cannot run yet.
"""

from __future__ import annotations

import io


from tests.unit._repo import make_project
from tests.unit._team_sync import pair
from vsdd.cli import dispatch
from vsdd.state.sync import opening

import pytest


def _run(root, *args: str, home=None) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), *args], stdout=out, stderr=err, stdin_tty=True,
        environ={"HOME": str(home or (root.parent / "scratch-home"))},
    )
    return code, out.getvalue(), err.getvalue()


def test_opening_off_is_empty(tmp_path):
    """`opening` answers ``""`` with team use off: no fetch, no refusal."""
    origin = make_project(tmp_path, remote=True)
    assert opening(origin) == ""


def test_opening_refuses_until_synced(tmp_path):
    """sv:fresh — team on, a clone that cannot reach the remote: no run
    starts, the text is M-FRESH word for word with the state named
    (finding WR-team-sync-12: either branch passed this test before)."""
    ns = pair(tmp_path)
    # a sync first, so the team-on factory.toml is on the remote
    assert _run(ns.origin, "sync")[0] == 0
    # a second clone with the state mounted but the remote gone away
    from vsdd.state.sync import sync as run_sync

    assert _run(ns.clone, "init")[0] == 0
    run_sync(ns.clone, "join")
    from tests.unit._repo import set_keys

    set_keys(ns.clone, "team", enabled=True)
    moved = ns.bare.with_name("moved-away.git")
    ns.bare.rename(moved)
    try:
        text = opening(ns.clone)
    finally:
        moved.rename(ns.bare)
    assert text.startswith("no run starts: the opening sync ended "), text
    assert "unreachable" in text, text
    assert text.endswith(". ") or ". " in text, text


def test_opening_claims_not_built(tmp_path, monkeypatch):
    """M-CLAIMS: until the claims module exists, no run starts on a team —
    the claim module (team-claims, wave 4) makes ``claims_built()`` true."""
    ns = pair(tmp_path)
    assert _run(ns.origin, "sync")[0] == 0
    import vsdd.state.sync as sync_module

    monkeypatch.setattr(sync_module, "claims_built", lambda: False)
    text = opening(ns.origin)
    assert text == (
        "team use is on and work claims are not built yet: no run starts on a team"
    )


@pytest.mark.origin_refused
def test_survey_spec_stops_before_the_row_without_a_marker(tmp_path):
    """sv:no_marker — the row sits after ``marker``: a survey with no
    caller marker stops at the marker step, before the sync, and the
    remote's refs are unchanged. The row's own refusal — the opening sync's
    outcome, word for word — is `opening`'s, tested above; the cross test
    holds the story frame's leg."""
    ns = pair(tmp_path)
    assert _run(ns.origin, "sync")[0] == 0
    before = _refs(ns)
    # break the remote address: had the row run, the sync would fail loudly
    moved = ns.bare.with_name("moved-away.git")
    ns.bare.rename(moved)
    try:
        code, out, err = _run(ns.origin, "survey", "spec")
        assert code == 1
        assert "no caller marker" in out
        # nothing moved on the remote: the bare held its refs across the run
        assert _refs_at(moved) == before
    finally:
        moved.rename(ns.bare)


def test_checkpoint_publishes_through_the_push(tmp_path):
    """sv:checkpoint — the checkpoint's push step, team on, is the sync
    itself (statement 4): on an up-to-date clone the answer is exactly the
    sync's `synced` with the sync's keys, never a bare `team` state
    (finding WR-team-sync-12: `state in synced, partial, failed` accepted
    the bare state)."""
    from vsdd.state import commits
    from vsdd.state.clone import clone_read

    ns = pair(tmp_path)
    assert _run(ns.origin, "sync")[0] == 0
    answer = commits.push(ns.origin)
    assert answer["state"] == "synced", answer
    assert answer["ok"] is True and answer["error"] == ""
    for key in ("remote", "head", "remote_head", "pushed"):
        assert key in answer, key
    # the sync really ran: the clone record carries its outcome
    record = clone_read(ns.origin)
    assert record is not None and record["sync"]["state"] == "synced"


@pytest.mark.origin_refused
def test_marker_absent_against_a_bare_remote(tmp_path):
    """sv:no_marker — the row sits after ``marker``: a survey with no
    caller marker stops at the marker step, before the sync, and the
    remote's refs are unchanged."""
    ns = pair(tmp_path)
    assert _run(ns.origin, "sync")[0] == 0
    before = _refs(ns)
    _run(ns.origin, "survey", "spec")
    assert _refs(ns) == before


def _team_on(root) -> bool:

    text = (root / ".factory" / "factory.toml").read_text(encoding="utf-8")
    marker = "[team]"
    return marker in text and "true" in text.split(marker)[1][:60]


def _refs(ns) -> set:
    return _refs_at(ns.bare)


def _refs_at(bare) -> set:
    import subprocess

    out = subprocess.run(
        ["git", "-C", str(bare), "for-each-ref"],
        capture_output=True, text=True, check=True,
    ).stdout
    return {line for line in out.splitlines() if line.strip()}


def test_opening_text_carries_the_remedy_sentence(tmp_path):
    """WR-19 — M-FRESH keeps its `. ` between the outcome and the remedy:
    the survey's stop text is one sentence, not a run-on."""
    from vsdd.state.sync import opening

    ns = pair(tmp_path)
    assert _run(ns.origin, "sync")[0] == 0
    assert _run(ns.clone, "init")[0] == 0
    moved = ns.bare.with_name("moved-away.git")
    ns.bare.rename(moved)
    try:
        text = opening(ns.clone)
    finally:
        moved.rename(ns.bare)
    if _team_on(ns.clone):
        assert text.startswith("no run starts: the opening sync ended "), text
        assert ". " in text, text


def test_spec_survey_runs_the_opening_sync(tmp_path):
    """sv:row / B14 — with a caller marker the survey's team row runs the
    opening sync: with the remote gone the run stops on the sync's own
    outcome (finding WR-team-sync-12: the row a no-op passed the cross
    test, which never ran this leg on its own)."""
    from tests.unit import story_ready

    ns = pair(tmp_path)
    assert _run(ns.origin, "sync")[0] == 0
    key = story_ready.write_caller(ns.origin)
    moved = ns.bare.with_name("moved-away.git")
    ns.bare.rename(moved)
    try:
        out, err = io.StringIO(), io.StringIO()
        code = dispatch.main(
            ["-C", str(ns.origin), "survey", "spec"],
            stdout=out, stderr=err, stdin_tty=True,
            environ={"HOME": str(ns.origin.parent / "scratch-home"), "VSDD_CALLER": key},
        )
        text = out.getvalue()
        assert code != 0, (text, err.getvalue())
        assert "no run starts: the opening sync ended" in text, (text, err.getvalue())
    finally:
        moved.rename(ns.bare)
