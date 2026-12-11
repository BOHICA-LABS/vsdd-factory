"""The leg `team` and the walk (plan proof-team-2 3.3, 3.5, 3.7): ``W.to``
reaches each position; each check of ``RN.CHECKS`` passes on an end state
made and fails with its cause absent; ``CLAIM_CODES`` is tied to the
literals of the claims code (D8); ``origin_driver`` goes through the real
function of origin-proof 3.1; and `tier.py --legs team` calls the run's
driver, with `--within 50` passing `--timeout 20`, the default set leaving
`team` out, and `--list-legs` printing it. No test here starts a session:
the tier's driver is stood in, and the lint holds every play of the run's
entry to a named stand-in."""

from __future__ import annotations

import ast
import json
from pathlib import Path
import threading
import types

import pytest

from tests.team import walk as W

CYCLE = "c-1"

#: The one test whose driver calls name no ``--claude`` on purpose: the
#: proof of the ORCH-490 refusal itself (the stand-in is asserted played
#: no time). The stand-in lint exempts its words.
GUARD_TEST = "test_n_refuses_the_default_claude"


def _team(tmp_path: Path, team: bool = True):
    return W.team(tmp_path, team=team)


def _survey_run(clone, subject: str = "S-1.01") -> str:
    answer = W.survey(clone, "story", subject)
    run = (answer.data or {}).get("run_id")
    assert run, answer.data
    return str(run)


# ------------------------------------------------------------------ walk_to


def test_g_walk_to(tmp_path: Path):
    """`W.to` reaches each position on a team with team use off and on; a
    position that is none of the four raises ValueError; a gate that does
    not pass raises ``walk_stopped`` with the position reached (5.1)."""
    for on in (False, True):
        team = _team(tmp_path / ("on" if on else "off"), team=on)
        try:
            run = _survey_run(team.a)
            red = W.to(team.a, "S-1.01", "red", run=run)
            assert isinstance(red, dict), red
            green = W.to(team.a, "S-1.01", "green", run=run)
            assert isinstance(green, dict), green
            done = W.to(team.a, "S-1.01", "delivered", run=run)
            assert done.get("ok", True), done
            closure = W.tracked(team.a, f"cycles/{CYCLE}/units/story.S-1.01.json")
            assert closure, closure
            if on:
                by = (closure.get("delivery") or {}).get("merged_by") or {}
                assert by.get("how") == "gates", closure
        finally:
            team.close()

    # a gate that cannot pass (5.1's second row): the story's real source
    # is committed before red, so the red gate measures tests that pass and
    # has nothing to freeze -- the walk stops, and the error's message
    # names the position reached (WR-proof-team-2-1)
    stopped = _team(tmp_path / "stopped", team=False)
    try:
        run = _survey_run(stopped.a)
        tree = stopped.a.root / ".worktrees" / "S-1.01"
        body = (tree / "tally" / "stats.py").read_text(encoding="utf-8")
        assert "def median" not in body, body[-200:]
        W._commit(stopped.a, tree,
                  {"tally/stats.py": body.rstrip("\n") + "\n\n\n" + W._MEDIAN_REAL})
        with pytest.raises(W.HarnessError) as seized:
            W.to(stopped.a, "S-1.01", "red", run=run)
        assert seized.value.code == "walk_stopped", seized.value
        assert "red" in str(seized.value), seized.value
    finally:
        stopped.close()

    # the delivery's branch-moved retry (WR-proof-team-2-1)
    moved = _team(tmp_path / "moved")
    try:
        run = _survey_run(moved.a, "S-1.02")
        W.to(moved.a, "S-1.02", "converged", run=run)
        # the delivery's branch-moved retry (WR-proof-team-2-1): the first
        # delivery call answers the tool's own refusal -- its state and its
        # error read by their keys, the word the keys carry -- and
        # _deliver delivers on the second call. With _branch_moved blinded
        # (the break row PT2-g-deliver-moved) the first answer stands and
        # the walk stops
        walked: list = []
        failed: list = []
        calls: list = []
        real_vsdd = moved.a.vsdd

        def moved_once(*args, **kwargs):
            if len(args) >= 2 and args[0] == "story" and args[1] == "deliver":
                calls.append(1)
                if len(calls) == 1:
                    return types.SimpleNamespace(
                        code=1,
                        data={"ok": False, "state": "refused",
                              "error": "story/S-1.02 moved under the "
                                       "delivery: run the story again"},
                        err="", out="",
                    )
            return real_vsdd(*args, **kwargs)

        moved.a.vsdd = moved_once

        def _walk_moved():
            try:
                walked.append(W.to(moved.a, "S-1.02", "delivered", run=run))
            except BaseException as exc:
                failed.append(exc)

        walker = threading.Thread(target=_walk_moved, daemon=True)
        walker.start()
        walker.join(timeout=900.0)
        assert not walker.is_alive(), "the moved delivery never returned"
        assert not failed, [str(one) for one in failed]
        assert walked and walked[0].get("ok"), walked
        # a second deliver call was made, and the retry is the walk's own
        assert len(calls) >= 2, calls
        moved.a.vsdd = real_vsdd
        closure = W.tracked(moved.a, f"cycles/{CYCLE}/units/story.S-1.02.json")
        assert (closure.get("delivery") or {}).get("merged_sha"), closure
    finally:
        moved.close()

    # the walk's stop when the remote never holds the delivery
    # (WR-proof-team-2-1): the walk's own reader of the remote is starved,
    # so the closure's merged_sha never reads from the remote and the walk
    # stops naming the position; the closing raise gone
    # (PT2-g-deliver-stop), the walk answers although the remote holds no
    # delivery.
    blocked = _team(tmp_path / "closing")
    try:
        run = _survey_run(blocked.a)
        W.to(blocked.a, "S-1.01", "converged", run=run)
        real_tracked = W.tracked

        def starved_tracked(repo, rel, ref=W.F):
            if "cycles/" in rel and "units/" in rel:
                return {}
            return real_tracked(repo, rel, ref)

        W.tracked = starved_tracked
        try:
            with pytest.raises(W.HarnessError) as caught:
                W.to(blocked.a, "S-1.01", "delivered", run=run)
        finally:
            W.tracked = real_tracked
        assert caught.value.code == "walk_stopped", caught.value
        assert "delivered" in str(caught.value), caught.value
    finally:
        blocked.close()

    # the tool's own refusal alone (WR-proof-team-2-1, J4): a refusal of
    # another kind -- its error names no move, a nested metric does -- is
    # read by the reply's keys and not by the word anywhere in it: no
    # retry, exactly one deliver call, and the walk stops naming the
    # position. With _branch_moved reading the word anywhere in the reply
    # (the break row PT2-g-deliver-moved-word) the nested metric reads as
    # a move, a second deliver call is made and the calls assert fails.
    other = _team(tmp_path / "other")
    try:
        run = _survey_run(other.a, "S-1.02")
        W.to(other.a, "S-1.02", "converged", run=run)
        calls: list = []
        real_vsdd = other.a.vsdd

        def refused_otherwise(*args, **kwargs):
            if len(args) >= 2 and args[0] == "story" and args[1] == "deliver":
                calls.append(1)
                return types.SimpleNamespace(
                    code=1,
                    data={"ok": False, "state": "refused",
                          "error": "the review verdict is not converged",
                          "detail": {"metrics": {"moved_under": 1}}},
                    err="", out="",
                )
            return real_vsdd(*args, **kwargs)

        other.a.vsdd = refused_otherwise
        with pytest.raises(W.HarnessError) as seized:
            W.to(other.a, "S-1.02", "delivered", run=run)
        other.a.vsdd = real_vsdd
        assert seized.value.code == "walk_stopped", seized.value
        assert "delivered" in str(seized.value), seized.value
        assert len(calls) == 1, calls
    finally:
        other.close()

    # the closing loop's last read (WR-proof-team-2-C2-1): the loop's own
    # reads of the remote lag the pushes -- the closure is on the remote
    # from the first closing sync on, and the three reads the loop makes
    # (one before each sync) still answer empty, the lag a reader of the
    # remote the walk does not control; the walk ends on the third sync
    # and the final read after the last sync is what brings it home. The
    # lag is a stand-in for W.tracked held only over the walk; without the
    # final read (the break row PT2-g-deliver-final-read) reached stays
    # false and the walk stops although the remote holds the delivery.
    late = _team(tmp_path / "late")
    try:
        run = _survey_run(late.a)
        W.to(late.a, "S-1.01", "converged", run=run)
        real_tracked = W.tracked
        reads: list = []
        active: list = []

        def lagging_tracked(repo, rel, ref=W.F):
            if active and "cycles/" in rel and "units/" in rel:
                reads.append(1)
                if len(reads) <= 3:
                    return {}
            return real_tracked(repo, rel, ref)

        W.tracked = lagging_tracked
        active.append(1)
        try:
            walked = W.to(late.a, "S-1.01", "delivered", run=run)
        finally:
            active.clear()
            W.tracked = real_tracked
        assert walked.get("ok", True), walked
        # three loop reads and the final read: the fourth is the walk's
        # own reader after the last sync
        assert len(reads) == 4, reads
        closure = real_tracked(late.a, f"cycles/{CYCLE}/units/story.S-1.01.json")
        assert (closure.get("delivery") or {}).get("merged_sha"), closure
    finally:
        late.close()
    with pytest.raises(ValueError):
        W.to(object(), "S-1.01", "purple", run="r-1")


# -------------------------------------------------------------------- codes


def test_g_codes():
    """`RN.CLAIM_CODES` is a typed view over the four codes of D8, tied
    here to the literals of the claims code, by name."""
    from tests.e2e import team_run as RN

    assert RN.CLAIM_CODES == (
        "claim_not_held", "claim_held", "claim_lost", "claim_held_elsewhere"
    )
    source = (
        Path(RN.__file__).resolve().parents[2]
        / "plugins" / "vsdd-factory" / "py" / "vsdd" / "state"
    )
    bodies = (source / "claims.py").read_text(encoding="utf-8") + (
        source / "claims_sync.py"
    ).read_text(encoding="utf-8") + (
        source / "status_claims.py"
    ).read_text(encoding="utf-8")
    for code in RN.CLAIM_CODES:
        assert code in bodies, code


def test_g_codes_literals_are_the_products():
    """The code's one home is the claims code: a refusal a clone answers
    with any of the four is worded there, not in the proof."""
    from tests.e2e import team_run as RN

    for code in RN.CLAIM_CODES:
        assert isinstance(code, str) and code.startswith("claim_"), code


# ------------------------------------------------------------------- checks


def test_g_checks_each_way(tmp_path: Path, monkeypatch):
    """Each check of `RN.CHECKS` passes on an end state `W.to` made and
    fails, counted, with its cause absent: on an empty directory every
    check answers failed or "not measurable", never a quiet ok (5.1, the
    break row `checks-ok-on-empty-store`); `wave_gate` reads whether the
    wave session attempted anything; `merged_by` ties each story to the
    clone that ran it; `origin_driver` answers a collected run with no
    attempt record the real verdict's refusal, failed and counted, in its
    own text."""
    from tests.e2e import team_run as RN

    team = _team(tmp_path)
    try:
        run_id = _survey_run(team.a)
        W.to(team.a, "S-1.01", "converged", run=run_id)
        merged = W.to(team.a, "S-1.01", "delivered", run=run_id)
        assert merged.get("ok"), merged
        W.synced(team.a)
        run2 = _survey_run(team.b, "S-1.02")
        W.to(team.b, "S-1.02", "converged", run=run2)
        merged2 = W.to(team.b, "S-1.02", "delivered", run=run2)
        assert merged2.get("ok"), merged2
        W.synced(team.b)

        # the end state: the run directory is the team directory, the way
        # the driver lays it out (<dir>/remote/..., <dir>/<clone>/project)
        run = RN.Run(directory=team.directory, tier="cheap", team=team,
                     bare=team.bare)
        run.sessions = {"a": _collect(team.directory / "a"),
                        "b": _collect(team.directory / "b")}
        run.statuses = {"a": {}, "b": {}}
        good: dict = {}
        for one in RN._run_checks(run):
            good.setdefault(one.name, []).append(one)
        for name in ("no_claim_left", "nothing_aside", "stories_merged",
                     "merged_by", "integration_holds"):
            assert all(one.ok for one in good[name]), (name, good.get(name))
        closure = W.tracked(team.a, f"cycles/{CYCLE}/units/story.S-1.01.json")
        assert closure.get("state") == "closed", closure
        # the wave session ran nothing yet: absent, uncounted
        wave = good["wave_gate"]
        assert wave and wave[0].counted is False and wave[0].ok is True, wave
        # origin-proof's file stands on this tree: the collected sessions
        # carry no attempt record, so the row is the real verdict's own
        # refusal -- failed, counted, its text the verdict's -- never a
        # quiet ok and never an uncounted row (5.1; WR-proof-team-2-5)
        origin_rows = good.get("origin_driver") or []
        assert origin_rows, origin_rows
        assert all(one.ok is False and one.counted for one in origin_rows), (
            origin_rows)
        assert all("no session to judge" in one.text for one in origin_rows), (
            origin_rows)

        # the wave attempt named but not run: failed, counted, measurable
        (team.directory / RN._WAVE_RUN).mkdir(exist_ok=True)
        (team.directory / RN._WAVE_RUN / "run.json").write_text("{}", encoding="utf-8")
        wave = RN._check_wave_gate(run)
        assert wave and wave[0].ok is False and wave[0].counted, wave
        (team.directory / RN._WAVE_RUN / "run.json").unlink()

        # merged_by is tied to the story's own delivery: each closure's
        # delivery.run is the run the walk opened on that very clone (the
        # tie of a to S-1.01 and b to S-1.02), and a merged_by naming a
        # clone id of the other team is named
        for clone, story, opened in ((team.a, "S-1.01", run_id),
                                     (team.b, "S-1.02", run2)):
            closure = W.tracked(clone, f"cycles/{CYCLE}/units/story.{story}.json")
            assert (closure.get("delivery") or {}).get("run") == opened, (story, closure)
        by_rows = RN._check_merged_by(run)
        assert all(one.ok for one in by_rows), by_rows
        # merged_by is read as the top's adoption writes it: each closure's
        # merged_by is the adoption's answer, how gates (measured on the
        # synced tree of this round, ok and counted). The departure TD A5
        # named there on the unit's old base is gone from the product: the
        # row reports no departure any more, and no departure is named in
        # the row's text -- the check allows no merged_by with person or
        # clone empty, whatever merged (widen-proof-team-2-r3-K1e).
        assert by_rows[0].counted, by_rows
        assert "adoption's answer" in by_rows[0].text, by_rows
        assert "TD A5" not in by_rows[0].text, by_rows
        for story in RN._stories():
            closure = RN._closure_on_remote(run, story)
            by = (closure.get("delivery") or {}).get("merged_by") or {}
            assert by.get("person"), (story, by)
            assert by.get("clone"), (story, by)
            assert by.get("clone") == RN._clone_identity(
                run, RN._session_of(story)), (story, by)

        # the guard's own sentence, both halves, over forged closures: a
        # merged_by with a real clone and an empty person, and one with a
        # real person and an empty clone, each fails, counted, at the
        # guard's own words (widen-proof-team-2-r3-K1e; the break row
        # PT2-g-merged-by-person-guard takes the person half out and this
        # test is red by it alone)
        real_closure = RN._closure_on_remote
        the_clone = RN._clone_identity(run, RN._session_of("S-1.01"))
        assert the_clone, the_clone
        for empty_key, keeper in (("person", ""), ("clone", "")):
            def forged(r, story, _keeper=keeper, _empty=empty_key):
                base = dict(real_closure(r, story) or {})
                mine = RN._clone_identity(run, RN._session_of(story))
                base["delivery"] = dict(base.get("delivery") or {})
                by = {"person": mine, "clone": mine, "how": "gates"}
                by[_empty] = _keeper
                base["delivery"]["merged_by"] = by
                return base
            monkeypatch.setattr(RN, "_closure_on_remote", forged)
            guarded = RN._check_merged_by(run)
            monkeypatch.undo()
            mine_empty = [one for one in guarded
                          if not one.ok and one.counted
                          and f"{empty_key} " in one.text
                          and "names its person" in one.text]
            assert mine_empty, (empty_key, guarded)

        # the tool tie forged: a merged_by naming the other clone while the
        # map binds the story to the claim's own holder fails, counted,
        # naming the taker (the break row PT2-g-merged-by-tool-tie takes
        # this tie out and this test is red by it alone)
        other = "b" if RN._session_of("S-1.01") == "a" else "a"
        the_other = RN._clone_identity(run, other)
        assert the_other, the_other

        def forged_tool(r, story):
            base = dict(real_closure(r, story) or {})
            if story == "S-1.01":
                base["delivery"] = dict(base.get("delivery") or {})
                base["delivery"]["merged_by"] = {
                    "person": the_other, "clone": the_other, "how": "gates"}
            return base
        monkeypatch.setattr(RN, "_closure_on_remote", forged_tool)
        tool_tie = RN._check_merged_by(run)
        monkeypatch.undo()
        crossed = [one for one in tool_tie
                   if not one.ok and one.counted
                   and "its claim was taken by" in one.text
                   and "merged_by names clone" in one.text]
        assert crossed, tool_tie

        # a story the run's map binds to no session fails, counted, at the
        # person branch's own sentence (WR-proof-team-2-5: no check allows
        # by default)
        monkeypatch.setattr(RN, "_STORY_RUNS", ("a",))
        unbound = RN._check_merged_by(run)
        monkeypatch.undo()
        assert any(not one.ok and one.counted
                   and "bound to no session" in one.text
                   for one in unbound), unbound
        a_stranger = RN.Run(directory=team.directory, tier="cheap", team=team,
                            bare=team.bare)
        saved = RN._clone_identity
        monkeypatch.setattr(RN, "_clone_identity",
                            lambda r, c: "f" * 40,  # a clone record of no team here
                            )
        rows = RN._check_merged_by(a_stranger)
        monkeypatch.setattr(RN, "_clone_identity", saved)
        # the tool's merge is tied too: a run whose clone records name no
        # clone of the team fails, counted, story by story -- the product's
        # own wording, measured on the synced tree: the claim's holder is
        # named beside the clone that runs the story
        # (WR-proof-team-2-5: no check allows by default)
        assert rows and all(
            one.ok is False and one.counted and "runs the story"
            in one.text for one in rows), rows
        monkeypatch.setattr(RN, "_stories", lambda: ["S-1.01", "S-9.99"])
        stranger = RN._check_merged_by(run)
        assert any(not one.ok for one in stranger), stranger
        monkeypatch.undo()

        # the run's own map ties each story to one session (A runs the
        # wave's first story, B the second; WR-proof-team-2-5): a run whose
        # map binds the story to the other clone -- a swap -- is failed,
        # counted, naming both the taker and the runner. With the person
        # tie out (the break row PT2-g-merged-by-person-tie) the swapped
        # run reads ok and this assert fails.
        swapped = RN.Run(directory=team.directory, tier="cheap", team=team,
                         bare=team.bare)
        monkeypatch.setattr(RN, "_STORY_RUNS", ("b", "a"))
        swapped_rows = RN._check_merged_by(swapped)
        monkeypatch.undo()
        assert swapped_rows and all(
            one.ok is False and one.counted and "runs the story" in one.text
            for one in swapped_rows), swapped_rows

        # a person's merge is tied to the story's own claim: a merged_by
        # naming the other clone's id is named (WR-proof-team-2-5); a
        # merged_by that lacks one of the three keys is no adoption's
        # answer, whatever extra keys ride beside it
        identity_b = RN._clone_identity(run, "b")
        saved_closure = RN._closure_on_remote

        def _forged(run_obj, subject, _saved=saved_closure, _clone=identity_b):
            if subject == "S-1.01":
                return {"delivery": {
                    "merged_sha": "f" * 40,
                    "merged_by": {"person": "Ada", "clone": _clone, "how": "gates"},
                }}
            return _saved(run_obj, subject)

        def _short(run_obj, subject, _saved=saved_closure):
            if subject == "S-1.01":
                return {"delivery": {
                    "merged_sha": "f" * 40,
                    "merged_by": {"how": "gates", "extra": 1},
                }}
            return _saved(run_obj, subject)

        monkeypatch.setattr(RN, "_closure_on_remote", _forged)
        crossed = RN._check_merged_by(run)
        monkeypatch.setattr(RN, "_closure_on_remote", _short)
        short = RN._check_merged_by(run)
        monkeypatch.setattr(RN, "_closure_on_remote", saved_closure)
        assert any(not one.ok and "claim was taken by" in one.text
                   for one in crossed), crossed
        assert any(not one.ok and "not the three keys" in one.text
                   for one in short), short

        # the double's pulls read as the planted dict (the shape part 1's
        # plant wrote): no list, not measurable, counted (WR-proof-team-2-4)
        shaped_run = RN.Run(directory=tmp_path / "shaped", tier="cheap",
                            team=None, bare=team.bare)
        shaped_run.directory.mkdir(parents=True)
        (shaped_run.directory / "remote").mkdir()
        (shaped_run.directory / "remote" / "gh").mkdir(parents=True)
        (shaped_run.directory / "remote" / "gh" / "state.json").write_text(
            json.dumps({"repo": str(shaped_run.directory / "remote" / "bare.git"),
                        "pulls": {"1": {"number": 1, "state": "MERGED"}}}),
            encoding="utf-8",
        )
        rows = RN._check_stories_merged(shaped_run)
        assert rows and rows[0].ok is False and rows[0].counted, rows
        assert "no list" in rows[0].text, rows

        # the empty run: every check over the team's own state fails,
        # counted, named (5.1) -- never ok. The per-session checks name no
        # session when none ran (their no-evidence case is the blank run
        # below), and wave_gate's "did not run" is lawful by design.
        per_session = {"session_ended", "named_workflow_ran", "tier_applied",
                       "origin_driver", "wave_gate"}
        empty = RN.Run(directory=tmp_path / "empty", tier="cheap",
                       team=None, bare=None)
        empty.directory.mkdir(parents=True)
        rows = RN._run_checks(empty)
        for name, _fn in RN.CHECKS:
            if name in per_session:
                continue
            answers = [one for one in rows if one.name == name and one.counted]
            assert answers, name
            assert any(not one.ok for one in answers), (name, answers)
            assert all("not measurable" in one.text or not one.ok
                       for one in answers), (name, answers)
        # the store of the double unreadable: not measurable, counted
        shut = RN.Run(directory=tmp_path / "shut", tier="cheap",
                      team=None, bare=team.bare)
        shut.directory.mkdir(parents=True)
        (shut.directory / "remote").mkdir()
        (shut.directory / "remote" / "gh").write_text("not json", encoding="utf-8")
        rows = RN._check_stories_merged(shut)
        assert rows and rows[0].ok is False and rows[0].counted, rows
        assert "not measurable" in rows[0].text, rows
        # no clone record with an id: merged_by is not measurable, counted
        bare_run = RN.Run(directory=tmp_path / "bare-made", tier="cheap",
                          team=None, bare=team.bare)
        bare_run.directory.mkdir(parents=True)
        rows = RN._check_merged_by(bare_run)
        assert rows and rows[0].ok is False and rows[0].counted, rows
        assert "not measurable" in rows[0].text, rows

        # the per-session checks fail, counted, on no evidence at all
        blank_dir = tmp_path / "blank" / "a"
        blank_dir.mkdir(parents=True)
        blank = RN.Run(directory=blank_dir.parent, tier="cheap")
        blank.sessions = {"a": _collect(blank_dir)}
        rows = RN._run_checks(blank)
        for name in ("session_ended", "named_workflow_ran", "tier_applied"):
            answers = [one for one in rows if one.name == name and one.counted]
            assert answers and all(one.ok is False for one in answers), (name, answers)
        origin_rows = [one for one in rows if one.name == "origin_driver"]
        assert origin_rows, origin_rows
        assert all(one.ok is False and one.counted for one in origin_rows), (
            origin_rows)
        assert all("no session to judge" in one.text for one in origin_rows), (
            origin_rows)
    finally:
        team.close()


def _collect(run_dir: Path):
    """The collected evidence of one session's directory, as the driver
    collects it: the run's records, no attempt read past the file."""
    from tests.e2e.probe import collect

    (run_dir / "run.json").write_text(
        json.dumps({"probe": "team", "tier": "cheap", "attempts": [],
                    "cost_usd": 0.0, "warnings": []}), encoding="utf-8"
    )
    return collect(run_dir)


# ------------------------------------------------------------------- origin


def test_g_origin(tmp_path: Path):
    """`origin_driver` through the run's own row (`RN._check_origin_driver`)
    on a collected run, the tree holds origin-proof: the row is the real
    function of origin-proof 3.1, and a collected run whose records name no
    attempt answers failed, counted, with the verdict's own text -- never a
    quiet ok and never an uncounted row (5.1; WR-proof-team-2-5)."""
    from tests.e2e import team_run as RN

    blank_dir = tmp_path / "blank" / "a"
    blank_dir.mkdir(parents=True)
    run = RN.Run(directory=blank_dir.parent, tier="cheap")
    run.sessions = {"a": _collect(blank_dir)}
    rows = RN._check_origin_driver(run)
    assert rows, rows
    assert all(isinstance(one.ok, bool) and one.counted for one in rows), rows
    assert all(one.ok is False for one in rows), rows
    assert all("no session to judge" in one.text for one in rows), rows


# --------------------------------------------------------------------- tier


def test_g_tier(tmp_path: Path, monkeypatch, capsys):
    """`tier.py --legs team` calls `RN.main` (the function `RUNNERS` names,
    imported at the call); with `--within 50` it passes `--timeout 20`;
    with no `--legs` it leaves `team` out; `--list-legs` prints it; a
    runner naming a module that does not import is the tier's own failure,
    exit 1, the import error in the leg's record."""
    from tests.e2e import legs, team_run, tier

    seen: dict = {"team": [], "story": []}

    def _record(argv):
        run_dir = Path(argv[argv.index("--dir") + 1])
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / "run.json").write_text(json.dumps({"cost_usd": 0.0}), encoding="utf-8")
        attempt = run_dir / "attempt-1"
        attempt.mkdir(exist_ok=True)
        (attempt / "report.json").write_text(
            json.dumps({"ok": True, "failed": [], "attempts": [{"cause": None}]}),
            encoding="utf-8",
        )

    def fake_team(argv):
        seen["team"].append(list(argv))
        _record(argv)
        return 0

    def fake_story(argv):
        seen["story"].append(list(argv))
        _record(argv)
        return 0

    monkeypatch.setattr(team_run, "main", fake_team)
    monkeypatch.setattr(tier, "run_main", fake_story)
    code = tier.main(["--legs", "team", "--out", str(tmp_path / "team"),
                      "--within", "50"])
    assert code == 0
    # the runner's stand-in ran, the story driver's did not: with T3
    # reverted (`code = run_main(argv)`) the story stand-in is called and
    # this assertion fails (the break row PT2-t3-run-main)
    assert len(seen["team"]) == 1 and not seen["story"], (seen["team"], seen["story"])
    called = seen["team"]
    assert called[0][called[0].index("--timeout") + 1] == "20", called

    monkeypatch.setattr(team_run, "main", fake_team)
    code = tier.main(["--legs", "team", "--out", str(tmp_path / "plain-t"),
                      "--within", "50"])
    assert code == 0
    assert len(seen["team"]) == 2, seen
    assert "--timeout" in seen["team"][-1]

    monkeypatch.setattr(tier, "run_main", fake_story)
    seen["story"].clear()
    seen["team"].clear()
    code = tier.main(["--out", str(tmp_path / "default")])
    assert code == 0
    # D9's default set is exact: every non-runner leg once, and the
    # runner's stand-in called no time -- the dirs of both stand-ins are
    # judged together
    dirs_run = [
        argv[argv.index("--dir") + 1] for argv in seen["story"] + seen["team"]
    ]
    assert dirs_run, seen
    expected = [
        Path(tmp_path / "default" / f"{leg}-1")
        for leg in legs.LEGS if leg not in legs.RUNNERS
    ]
    assert set(Path(one) for one in dirs_run) == set(expected), (
        dirs_run, expected)
    for one in dirs_run:
        assert not Path(one).name.startswith("team-"), one  # D9: no --legs, no team
    for argv in seen["story"]:
        assert "--legs" not in argv

    printed = tier.main(["--list-legs"])
    assert printed == 0
    assert "team" in legs.LEGS and legs.LEGS[-1] == "team"
    # the printed list is read: its last line is team and every printed
    # line is a built leg (the break row PT2-g-list-legs-team drops team
    # from the printed list and this must fail)
    out = capsys.readouterr().out.strip().splitlines()
    assert out and out[-1] == "team", out
    assert set(out) == set(legs.LEGS), (out, legs.LEGS)

    # the built-legs sentence of the refusals names no runner leg (L4):
    # a mixed flag set's remedy lists the driver's own legs only
    mixed = types.SimpleNamespace(**{
        **legs._flags_values("plain"), "mode": "pr"})
    problems = legs.refusals(mixed, tmp_path / "no-resume")
    sentence = " ".join(problems)
    assert "these flags are no built leg" in sentence, sentence
    assert "team (" not in sentence, sentence
    assert "plain (" in sentence, sentence

    assert legs.RUNNERS["team"] == "tests.e2e.team_run:main"
    assert legs.MINUTES["team"] == 20
    assert legs.FLAGS["team"] == ()
    runner = legs.runner("team", tier.run_main)
    assert runner is team_run.main
    assert legs.runner("plain", tier.run_main) is tier.run_main

    monkeypatch.setattr(legs, "RUNNERS", {"team": "tests.e2e.no_such_module:main"})
    (tmp_path / "broken").mkdir()
    code = tier.main(["--legs", "team", "--out", str(tmp_path / "broken")])
    assert code == 1
    record = json.loads((tmp_path / "broken" / "tier.json").read_text())
    assert record["ok"] is False, record
    assert record["legs"][0]["tries"][-1]["cause"] == "import", record
    assert record["legs"][0]["tries"][-1]["failed"], record

    # a module that imports but names no runner function is the same
    # tier's own failure: the AttributeError is caught beside the
    # ImportError (WR-proof-team-2-12), cause 'import'
    monkeypatch.setattr(legs, "RUNNERS", {"team": "tests.e2e.team_run:no_such_main"})
    (tmp_path / "no-function").mkdir()
    code = tier.main(["--legs", "team", "--out", str(tmp_path / "no-function")])
    assert code == 1
    record = json.loads((tmp_path / "no-function" / "tier.json").read_text())
    assert record["ok"] is False, record
    assert record["legs"][0]["tries"][-1]["cause"] == "import", record
    assert record["legs"][0]["tries"][-1]["failed"], record


# ------------------------------------------------------------------- linters


def _names_of(function: "ast.FunctionDef | ast.Module", parent: dict) -> dict:
    """The names one scope assigns, over the parent scope's names: the
    argv words a call in the scope may ride."""
    env = dict(parent)
    body = getattr(function, "body", [])
    todo = list(body) if isinstance(body, list) else [body]
    while todo:
        node = todo.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue  # a scope of its own; its calls are visited there
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    env[target.id] = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            env[node.target.id] = node.value
        elif isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name):
            env.setdefault(node.target.id, node.value)
        todo.extend(ast.iter_child_nodes(node))
    return env


def _scopes(tree):
    """Every scope of the module with its nearest enclosing scope: the
    module itself, then every function and method, at any depth."""

    found = []
    walked: list = [(tree, None)]

    def is_scope(node) -> bool:
        return isinstance(
            node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)
        )

    while walked:
        node, parent = walked.pop()
        if is_scope(node):
            found.append((node, parent))
            parent = node
        for child in ast.iter_child_nodes(node):
            walked.append((child, parent))
    return found


def _walk_shallow(scope):
    """The nodes of one scope, its nested functions' words left to the
    scopes of their own: a call is judged once, in the scope its argv
    closure reads."""

    yield scope
    todo = list(ast.iter_child_nodes(scope))
    while todo:
        node = todo.pop()
        yield node
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda,
                             ast.ClassDef)):
            continue  # a scope of its own
        todo.extend(ast.iter_child_nodes(node))


def _callee(func: "ast.expr") -> "str | None":
    """The name a call's callee spells: the bare name, or the last word of
    a dotted chain when the receiver is the run's module (`team_run.main`,
    `RN.main`); the tier's own entry point is none of these."""

    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        if isinstance(func.value, ast.Name) and func.value.id == "tier":
            return None  # tier.main: the tier's own argv, its driver stood in
        return func.attr
    return None


def test_g_tests_name_a_stand_in():
    """Every play of the run's entry point in tests/team names `--claude`:
    a call of ``_run_main`` or of the driver's ``main`` holds the flag in
    its own argument words -- a literal, or a name the words were assigned
    to; every call of ``_refuses`` rides the helper that adds the flag
    when the argv lacks it. A test never reaches the default claude of the
    PATH (the rider of ORCH-490). The lint is written over the syntax
    tree, so a call spread over lines is read whole and no line is
    skipped; the break row `PT2-g-standin-drop-flag` drops the flag from
    one call and this test must fail there."""
    team = Path(__file__).resolve().parent
    offenders: list = []
    plumbing = {"_run_main", "_refuses"}  # the helpers' own bodies

    def holds_claude(node, env, seen=frozenset(), flag: str = "--claude"):
        """The flag's literal in ``node``, a name resolved to the value it
        was given in its scope, or a list the literal was joined into."""
        if node is None or node in seen:
            return False
        if isinstance(node, ast.Constant):
            return node.value == flag
        if isinstance(node, ast.Name):
            return holds_claude(env.get(node.id), env, seen | {id(node)}, flag)
        if isinstance(node, ast.Starred):
            return holds_claude(node.value, env, seen, flag)
        if isinstance(node, ast.BinOp):
            return holds_claude(node.left, env, seen, flag) or holds_claude(
                node.right, env, seen, flag
            )
        if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
            return any(holds_claude(one, env, seen, flag) for one in node.elts)
        if isinstance(node, ast.IfExp):
            return (
                holds_claude(node.test, env, seen, flag)
                or holds_claude(node.body, env, seen, flag)
                or holds_claude(node.orelse, env, seen, flag)
            )
        # a call, a subscript, an f-string: what it holds as written, and,
        # for a call, the words of its arguments
        found = any(
            isinstance(one, ast.Constant) and one.value == flag
            for one in ast.walk(node)
        )
        if not found and isinstance(node, ast.Call):
            words = list(node.args) + [kw.value for kw in node.keywords]
            found = any(holds_claude(one, env, seen, flag) for one in words)
        return found

    for path in sorted(team.glob("test_*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        # the file's own definition of the helpers: their bodies play the
        # driver by design and their --claude injection is checked once
        injected = False
        injected_home = False
        inner: "set[int]" = set()  # nodes inside the plumbing's own bodies
        guarded: "set[int]" = set()  # nodes of the guard's own proof
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name == "_refuses":
                if any(isinstance(o, ast.Constant) and o.value == "--claude"
                       for o in ast.walk(node)):
                    injected = True
                # the scratch home rides beside the stand-in, in the
                # injection the helper adds of itself (WR-proof-team-2-C2-2)
                if any(isinstance(o, ast.Constant) and o.value == "--claude-home"
                       for o in ast.walk(node)):
                    injected_home = True
            if isinstance(node, ast.FunctionDef) and node.name in plumbing:
                for one in ast.walk(node):
                    inner.add(id(one))
            if isinstance(node, ast.FunctionDef) and node.name == GUARD_TEST:
                # the ORCH-490 proof itself: its calls name no --claude on
                # purpose -- the refusal is what they prove, and the test
                # asserts the stand-in was never played
                for one in ast.walk(node):
                    guarded.add(id(one))
        for scope, parent_scope in _scopes(tree):
            env = _names_of(scope, _names_of(parent_scope, {}) if parent_scope else {})
            for node in _walk_shallow(scope):
                if not isinstance(node, ast.Call) or isinstance(node.func, ast.Lambda):
                    continue
                if id(node) in inner or id(node) in guarded:
                    continue
                name = _callee(node.func)
                if name is None:
                    continue
                if name == "_refuses":
                    if not (injected and injected_home):
                        offenders.append(f"{path.name}:{node.lineno}: _refuses")
                    continue
                if name not in ("_run_main", "main"):
                    continue
                words = list(node.args) + [kw.value for kw in node.keywords]
                # both flags, beside each other: the stand-in for claude,
                # and the scratch home a session signs in from (ORCH-490)
                for flag in ("--claude", "--claude-home"):
                    if not any(holds_claude(one, env, flag=flag) for one in words):
                        marked = f"{path.name}:{node.lineno}: {name} {flag}"
                        if marked not in offenders:
                            offenders.append(marked)
    assert not offenders, offenders


# ------------------------------------------------------------ scenario lint


#: The six files of the scenarios (plan 7), judged by the clause lint.
_SCENARIO_FILES = (
    "test_proof_team_claims.py",
    "test_proof_team_setups.py",
    "test_proof_team_decisions.py",
    "test_proof_team_handoff.py",
    "test_proof_team_delivery.py",
    "test_proof_team_refs.py",
)

#: The debts a scenario's `pytest.skip` may name, by exact id: the
#: checkpoint brief's refusal (ORCH-133), owed by a unit below this one.
#: A prefix or a family of ids is no sanction: the skip names its debt
#: whole (WR-proof-team-2-3).
_SANCTIONED_SKIP = ("ORCH-133",)


def test_g_machine_path_links_uv_alone(tmp_path: Path):
    """The PATH the walk builds for a gate call carries the team's own uv
    link and never the folder uv itself lives in: no folder of the built
    PATH holds an executable named `claude` or `claude-code` (the
    machine's other tools stay out of the clone's environment; ORCH-1028,
    widen-proof-team-2-r4-C2-4). The clone is duck-typed:
    ``_machine_path`` reads the team's directory and the clone's closed
    PATH alone."""
    import os
    import shutil

    from tests.team.walk import _machine_path

    class _Clone:
        team = types.SimpleNamespace(directory=tmp_path)

        @staticmethod
        def env():
            return {"PATH": ""}

    built = _machine_path(_Clone())
    if shutil.which("uv") is None:
        assert built == {}, built
        return
    entries = [one for one in (built or {}).get("PATH", "").split(os.pathsep)
               if one]
    assert entries, built
    linked = Path(entries[0])
    # the team's own folder, uv alone in it
    assert linked == tmp_path / "uv-bin", (linked, tmp_path)
    assert sorted(one.name for one in linked.iterdir()) == ["uv"], linked
    # no folder of the built PATH holds an executable named claude
    for entry in entries:
        folder = Path(entry)
        for name in ("claude", "claude-code"):
            assert not (folder / name).exists(), (folder, name)
    # the folder uv itself lives in is named nowhere on the built PATH
    uv_folder = str(Path(shutil.which("uv")).resolve().parent)
    assert uv_folder not in entries, entries


def _spells_code(node) -> bool:
    """Whether a comparison's left spells an answer's `code`: the bare
    name, or the last word of a dotted chain."""
    if isinstance(node, ast.Name):
        return node.id == "code" or node.id.endswith("_code")
    if isinstance(node, ast.Attribute):
        return node.attr == "code"
    return False


def test_g_scenarios_assert_clauses():
    """The scenarios assert their PT paragraphs clause by clause (plan 7;
    WR-proof-team-2-3): over the six scenario files' syntax trees the lint
    refuses an `assert` whose test is a disjunction, an `assert
    <answer>.code in (0, 1)` that would stand for a refusal too, an `assert
    <answer>.code != 2` (any exit but 2 passes: a refusal as well as the
    answer the clause names), an `assert <state> in (<"one state", "another">)`
    (a disjunction spelled as membership over states), an `if`
    that hides an assertion of a command's answer, and a `pytest.skip`
    that names no sanctioned debt by its exact id. The rule is the finding's, written once
    over all six files: a clause is asserted exactly, or the scenario does
    not hold."""
    team = Path(__file__).resolve().parent
    offenders: list = []
    for name in _SCENARIO_FILES:
        path = team / name
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Assert):
                test = node.test
                if isinstance(test, ast.BoolOp) and isinstance(test.op, ast.Or):
                    offenders.append(f"{name}:{node.lineno}: assert is a disjunction")
                if (isinstance(test, ast.Compare)
                        and len(test.ops) == 1 and isinstance(test.ops[0], ast.In)
                        and isinstance(test.comparators[0], ast.Tuple)
                        and all(isinstance(one, ast.Constant)
                                and isinstance(one.value, int)
                                for one in test.comparators[0].elts)
                        and _spells_code(test.left)):
                    offenders.append(
                        f"{name}:{node.lineno}: assert x.code in (...)")
                # `code != 2` accepts every exit but 2: the refusal's code
                # and the answer's code stand for one another (WR-3(1)).
                # The bare `!= 0` lost its exemption when the ten refusals
                # of WR-3(A) were narrowed to `== 1` with their row's word
                if (isinstance(test, ast.Compare)
                        and len(test.ops) == 1
                        and isinstance(test.ops[0], ast.NotEq)
                        and _spells_code(test.left)
                        and isinstance(test.comparators[0], ast.Constant)
                        and isinstance(test.comparators[0].value, int)):
                    # a narrowed code: every exit but the named one passes,
                    # the refusal's and the answer's alike
                    offenders.append(
                        f"{name}:{node.lineno}: assert x.code != <int>")
                # a membership over a tuple of constants is the disjunction
                # that one branch always satisfies (WR-3(2))
                if (isinstance(test, ast.Compare)
                        and len(test.ops) == 1 and isinstance(test.ops[0], ast.In)
                        and isinstance(test.comparators[0], ast.Tuple)
                        and test.comparators[0].elts
                        and all(isinstance(one, ast.Constant)
                                and isinstance(one.value, str)
                                for one in test.comparators[0].elts)):
                    offenders.append(
                        f"{name}:{node.lineno}: assert <state> in (<states>)")
                # a membership over any tuple, list or set literal of more
                # than one element is the same disjunction, whichever side
                # spells the members (widen-proof-team-2-r4-C2-3): either
                # branch of the literal meets it
                if (isinstance(test, ast.Compare)
                        and len(test.ops) == 1 and isinstance(test.ops[0], ast.In)
                        and isinstance(test.comparators[0],
                                       (ast.Tuple, ast.List, ast.Set))
                        and len(test.comparators[0].elts) > 1):
                    offenders.append(
                        f"{name}:{node.lineno}: assert x in (<members>)")
            elif isinstance(node, ast.If):
                hidden = [
                    one for one in ast.walk(node)
                    if isinstance(one, ast.Assert) and one is not node.test
                ]
                if hidden:
                    first = min(one.lineno for one in hidden)
                    offenders.append(
                        f"{name}:{node.lineno}: an if hides the assert at {first}")
            elif isinstance(node, ast.Call):
                called = node.func
                spoken = (
                    isinstance(called, ast.Attribute)
                    and called.attr == "skip"
                    and isinstance(called.value, ast.Name)
                    and called.value.id == "pytest"
                )
                if spoken and node.args:
                    first = node.args[0]
                    if isinstance(first, ast.Constant):
                        text = str(first.value)
                    elif isinstance(first, ast.BinOp) and isinstance(first.op, ast.Add):
                        # the reason spread over joined constants
                        text = "".join(
                            str(one.value) for one in (first.left, first.right)
                            if isinstance(one, ast.Constant))
                    else:
                        text = ""
                    if not any(text.strip().startswith(word)
                               for word in _SANCTIONED_SKIP):
                        offenders.append(
                            f"{name}:{node.lineno}: pytest.skip names no sanctioned debt")
    assert not offenders, offenders
