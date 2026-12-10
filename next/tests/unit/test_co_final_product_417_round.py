"""The round's own test: ORCH-2044, the opening's own cycle record versus
the write guard's case 2 on a team.

Measured on the base ``95cb875609c71928d5b9757729741541e688ffcb`` on
2026-12-09 through the harness's real ``vsdd`` in the clones (the probe
plays kept under the round's scratch root): with team use on, a solo
``vsdd survey feature`` on a world with no open cycle and one closed
release cycle answers exit 1, ``the feature survey could not finish:
cycles/feature-1/cycle.json belongs to cycle, held by no clone: this run
may not write it. vsdd status``, every precondition met; two surveys
behind one barrier both answer exit 1 (one ``claim_held``, one the
guard's sentence) and no cycle opens. The cure in ``state/claims.py``
lets the opening's own creation of its cycle record past case 2 while
this clone's act holds the opening claim it took for it, and for nothing
else: the refused cells here open, the kept cells (the forbidden
direction, a standing record of another clone's cycle) stay refused, and
with team use off no answer moves.

The world is the team proof's own harness: bare remote, clones A and B,
team use on, one closed release cycle ``product-0`` (``v1.2.0``, closed
by the builder) and no open cycle; every command of the product runs
through the real ``bin/vsdd`` machinery as a child process in the clone's
closed environment (no caller's PATH, no real ``claude``). Nothing under
``rewrite/`` is read and no path above ``next/`` is built.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

from tests.team import walk as W
from tests.team.harness import make_team


def _project(directory):
    """The world's project: the story-ready sample whose product cycle is
    named ``product-0``, closed by the builder below at v1.2.0."""
    from tests.unit import story_ready

    return story_ready.make_project(directory, cycle="product-0")


def _world(directory) -> object:
    """Bare remote, clones A and B, team use on, the closed release cycle
    product-0 (released as v1.2.0) pushed, no open cycle."""
    team = make_team(directory, project=_project, team=True)
    _close_release(team)
    W.synced(team.a)
    W.synced(team.b)
    return team


def _close_release(team) -> None:
    """Close product-0 at 1.2.0 — the release the baseline reads, its tag
    spelled ``v1.2.0`` by the release tag format — and flush."""
    from vsdd.state.cycles import cycle_close, cycle_read
    from vsdd.state.commits import flush

    assert cycle_read(team.a.root, "product-0") is not None
    cycle_close(team.a.root, "product-0", version="1.2.0")
    flushed = flush(team.a.root, "plant: the closed release cycle")
    assert flushed.get("ok"), flushed


def _world_off(directory):
    """The same project and remote with team use off."""
    team = make_team(directory, project=_project, team=False)
    _close_release(team)
    W.synced(team.a)
    return team


def _feature(clone, text: str, *extra: str):
    """One ``vsdd survey feature`` through the real machinery, the caller
    an agent of one session."""
    return clone.vsdd("survey", "feature", "--request-uri", text, "--json",
                      *extra, who="agent", timeout=300.0)


def _cycles(clone) -> "list[str]":
    """The ids of the cycle records on the clone's mount, the standing
    cycle's own folder excepted (it is no cycle a survey opened)."""
    base = Path(clone.root) / ".factory" / "cycles"
    if not base.is_dir():
        return []
    return sorted(p.name for p in base.iterdir()
                  if p.name != "_standing"
                  and (p / "cycle.json").is_file())


def _request(clone, ident: str) -> "dict | None":
    from vsdd.state.requests import request_read

    return request_read(clone.root, ident)


def _open_json(answer) -> dict:
    assert answer.code == 0, (answer.code, answer.out[-400:], answer.err[-200:])
    return json.loads(answer.out)


def test_a_solo_feature_survey_opens_its_own_cycle(tmp_path):
    """Alone on clone A, the feature survey opens its cycle: exit 0, the
    cycle record stands, and its request is active (ORCH-2044, alone)."""
    team = _world(tmp_path / "team")
    try:
        assert _cycles(team.a) == ["product-0"]
        answer = _feature(team.a, "probe: A's change to tally")
        data = _open_json(answer)
        assert data.get("ok") is True, data
        assert _cycles(team.a) == ["feature-1", "product-0"], _cycles(team.a)
        record = _open_json(team.a.vsdd("status", "--json"))
        assert record.get("ok") is True, record
        from vsdd.state.cycles import cycle_read

        opened = cycle_read(team.a.root, "feature-1")
        assert opened is not None and not opened.get("closed"), opened
        request = _request(team.a, str(opened.get("request", "")))
        assert request is not None, opened
        assert request.get("status") == "active", request
    finally:
        team.close()


def test_two_feature_surveys_behind_one_barrier_open_one_cycle(tmp_path):
    """Two surveys at once: one cycle exists at the end; the winner's
    request is active and the loser's request stands queued; the loser's
    second try reads the queued sentence its begin step words (PT 31,
    plain)."""
    team = _world(tmp_path / "team")
    try:
        one, two = W.at_once(
            lambda: _feature(team.a, "probe: A's change to tally"),
            lambda: _feature(team.b, "probe: B's change to stats"),
        )
        clones = [team.a, team.b]
        answers = [one, two]
        winners = [i for i, answer in enumerate(answers) if answer.code == 0]
        assert len(winners) == 1, [a.out[-200:] for a in answers]
        winner, loser = clones[winners[0]], clones[1 - winners[0]]
        losing = answers[1 - winners[0]]
        assert losing.code == 1, (losing.out or "")[-200:]

        # ORCH-2044: the loser's answer names a way on. Its take either
        # lost the push race — answered with the queued sentence its begin
        # step words — or arrived after the winner's claim and reads the
        # holder's M-HELD words; never the bare code alone.
        losing_text = (losing.out or "") + (losing.err or "")
        assert "the feature survey could not finish: claim_held" \
            not in losing_text, losing_text[-400:]
        assert ("starts when cycle feature-1 closes" in losing_text
                or "is held on another clone" in losing_text), \
            losing_text[-400:]

        # one cycle exists on both clones, the winner's request active
        W.synced(team.a)
        W.synced(team.b)
        assert _cycles(team.a) == ["feature-1", "product-0"], _cycles(team.a)
        assert _cycles(team.b) == ["feature-1", "product-0"], _cycles(team.b)
        from vsdd.state.cycles import cycle_read

        opened = cycle_read(winner.root, "feature-1")
        assert opened is not None and not opened.get("closed"), opened
        winner_request = str(opened.get("request", ""))
        active = _request(winner, winner_request)
        assert active is not None and active.get("status") == "active", active

        # the loser's own request stayed queued through the lost race
        loser_request = _request(loser, _loser_request_id(
            loser, {winner_request}))
        assert loser_request is not None
        assert loser_request.get("status") == "queued", loser_request

        # and the loser's second try reads the queued sentence the begin
        # step words, naming the cycle that won
        again = _feature(loser, "probe: the loser's second try")
        text = (again.out or "") + (again.err or "")
        assert again.code == 1, text[-400:]
        assert "starts when cycle feature-1 closes" in text, text[-400:]
    finally:
        team.close()


def _loser_request_id(clone, taken: "set[str]") -> str:
    """The one queued change request on the clone's mount that is not the
    winner's."""
    from vsdd.state.requests import requests_list

    queued = [one["id"] for one in requests_list(clone.root)
              if one.get("status") == "queued"
              and one["id"] not in taken]
    assert len(queued) == 1, queued
    return queued[0]


def test_a_critical_request_beside_an_open_cycle_opens_the_hotfix(tmp_path):
    """With feature-1 open, a critical request on clone B opens the hotfix
    cycle beside it (the ``open.hotfix`` scope's opening)."""
    team = _world(tmp_path / "team")
    try:
        _open_json(_feature(team.a, "probe: A's change to tally"))
        assert _cycles(team.a) == ["feature-1", "product-0"]
        # the release the hotfix cuts from: the tag its target reads, at
        # the head both clones share (the real git binary, the wrapper's
        # log left alone)
        real = team.b.env()["TEAM_REAL_GIT"]
        subprocess.run([real, "tag", "v1.2.0"], cwd=str(team.b.root),
                       env=team.b.env(), check=True, timeout=60.0)
        answer = _feature(team.b, "probe: B's critical change", "--severity",
                          "critical")
        data = _open_json(answer)
        assert data.get("ok") is True, data
        hotfix = [one for one in _cycles(team.b) if one.startswith("hotfix-")]
        assert len(hotfix) == 1, _cycles(team.b)
        assert _cycles(team.b) == sorted(["feature-1", "product-0", hotfix[0]])
    finally:
        team.close()


def test_the_maintenance_opening_by_the_story_command(tmp_path):
    """``vsdd story new-fix --maintain`` opens the maintenance cycle for
    its team-era run (the story command's own opening): the run carries a
    finding to serve, the one state the command opens a cycle in."""
    team = _world(tmp_path / "team")
    try:
        survey = _open_json(team.a.vsdd("survey", "maintain", "--json",
                                        who="agent", timeout=300.0))
        run = str(survey.get("run_id", "") or "")
        assert run, survey
        from tests.unit import delivery_governed_fixtures as gf

        gf.store_sweep_step(
            team.a.root, run, "sweep-a", "audit",
            [gf.finding("audit:1", owner="devops")], ["audit:1"])
        answer = team.a.vsdd("story", "new-fix", "--maintain", "--run", run,
                             "--json", who="agent", timeout=300.0)
        assert answer.code == 0, (answer.out or "")[-400:] + (answer.err or "")[-200:]
        ids = _cycles(team.a)
        assert "maintenance-1" in ids, ids
    finally:
        team.close()


def test_the_brief_checkpoint_opens_where_the_guard_never_judges(tmp_path):
    """The brief checkpoint's opening passes on a team — on the base too:
    the checkpoint takes no run, so case 2's first condition never holds
    (``cmd_checkpoint_brief``: it ``takes no run and opens the cycle``)."""
    team = _world(tmp_path / "team")
    try:
        brief = Path(team.a.root) / ".factory" / "specs" / "product"
        brief.mkdir(parents=True, exist_ok=True)
        (brief / "brief.md").write_text(
            "---\nstatus: draft\n---\n# the next release's brief\n",
            encoding="utf-8")
        answer = team.a.vsdd("checkpoint", "brief", "--json", who="person",
                             timeout=300.0)
        assert answer.code == 0, (answer.out or "")[-400:]
        data = json.loads(answer.out)
        assert data.get("ok") is True, data
        assert data.get("cycle", ""), data
    finally:
        team.close()


def test_with_team_use_off_the_survey_opens_as_before(tmp_path):
    """With team use off no answer moves: the same solo survey opens the
    cycle with the guard silent (the cure judges nothing)."""
    team = _world_off(tmp_path / "team-off")
    try:
        answer = _feature(team.a, "probe: no team here")
        data = _open_json(answer)
        assert data.get("ok") is True, data
        assert _cycles(team.a) == ["feature-1", "product-0"], _cycles(team.a)
    finally:
        team.close()


def test_a_claimless_bound_run_may_not_write_a_standing_cycle_record(tmp_path):
    """The kept cell, on both arms: a claimless clone's change of a
    standing cycle record of another clone's cycle under a bound team-era
    run is refused, and it stays refused while the clone's OWN standing
    ``open`` claim is planted — the cure's pass is for the opening's own
    creation, never for a path of a cycle that stands."""
    from vsdd.state import claims
    from vsdd.state.cycles import cycle_read
    from vsdd.state.runs import run_open
    from vsdd.state.store import StoreRefused, write_record

    team = _world(tmp_path / "team")
    try:
        _open_json(_feature(team.a, "probe: A's change to tally"))
        W.synced(team.b)
        record = cycle_read(team.b.root, "feature-1")
        assert record is not None
        run = run_open(team.b.root, workflow="maintain", cycle="_standing",
                       session="417-bound", subject="")
        claims.bind(team.b.root, str(run.get("id", "")))
        target = Path(team.b.root) / ".factory" / "cycles" / "feature-1" \
            / "cycle.json"
        try:
            write_record(target, dict(record), cap=2000,
                         schema="cycle-record")
            raise AssertionError("the standing write was not refused")
        except StoreRefused as exc:
            assert exc.code == "claim_not_held", exc.code

        # the closed release cycle's record stands with no claim of the
        # cycle scope covering it: case 2 refuses the claimless bound run
        released = cycle_read(team.b.root, "product-0")
        assert released is not None and released.get("closed"), released
        released_target = (Path(team.b.root) / ".factory" / "cycles"
                           / "product-0" / "cycle.json")
        try:
            write_record(released_target, dict(released), cap=2000,
                         schema="cycle-record")
            raise AssertionError("the standing write was not refused")
        except StoreRefused as exc:
            assert exc.code == "claim_not_held", exc.code

        # the same standing write beside the clone's own planted claim: the
        # closed release cycle's record stands, no claim of the cycle scope
        # covers it, and the pass stays a creation's alone
        claim_record = claims.build_record(
            team.b.root, scope="open", cycle=claims.STANDING, run="",
            workflow="", subject="")
        write_record(
            Path(team.b.root) / ".factory" / "cycles" / "_standing"
            / "claims" / "open.json",
            claim_record, cap=2000, schema="work-claim")
        planted = claims.read(team.b.root, claims.STANDING, "open")
        assert planted is not None and not planted.get("unreadable"), planted
        holder = planted.get("holder") or {}
        assert holder.get("clone", "") == claims.clone_id(team.b.root), planted
        released = cycle_read(team.b.root, "product-0")
        assert released is not None and released.get("closed"), released
        released_target = (Path(team.b.root) / ".factory" / "cycles"
                           / "product-0" / "cycle.json")
        try:
            write_record(released_target, dict(released), cap=2000,
                         schema="cycle-record")
            raise AssertionError("the standing write was not refused")
        except StoreRefused as exc:
            assert exc.code == "claim_not_held", exc.code

        # under the opening's mark the pass still takes a creation alone:
        # the closed release cycle's standing record is refused with the
        # mark up too (ORCH-2160) — the record of feature-1 itself stays
        # shadowed by the winner's standing cycle-scope claim, a holder
        # question the clause never reaches
        claims._opening_mark(team.b.root, True)
        try:
            try:
                write_record(released_target, dict(released), cap=2000,
                             schema="cycle-record")
                raise AssertionError(
                    "the standing write passed the gate under the mark")
            except StoreRefused as exc:
                assert exc.code == "claim_not_held", exc.code
        finally:
            claims._opening_mark(team.b.root, False)
    finally:
        team.close()


def test_a_foreign_open_claim_does_not_pass_a_creation(tmp_path):
    """C1-1 (a): the pass reads the holder. With another clone's standing
    ``open`` claim planted in clone B's mount, a bound team-era
    ``feature`` run's creation of a new cycle record is refused
    ``claim_not_held`` — the standing claim names another clone (the
    holder check of ``_opening_claim_held``, row
    ``417-clause-own-clone-gone``)."""
    from vsdd.state import claims
    from vsdd.state.cycles import cycle_read
    from vsdd.state.runs import run_open
    from vsdd.state.store import StoreRefused, write_record

    team = _world(tmp_path / "team")
    try:
        foreign = claims.build_record(
            team.a.root, scope="open", cycle=claims.STANDING, run="",
            workflow="", subject="")
        write_record(
            Path(team.b.root) / ".factory" / "cycles" / "_standing"
            / "claims" / "open.json",
            foreign, cap=2000, schema="work-claim")
        planted = claims.read(team.b.root, claims.STANDING, "open")
        assert planted is not None and not planted.get("unreadable"), planted
        holder = planted.get("holder") or {}
        assert holder.get("clone", "") != claims.clone_id(team.b.root), \
            planted

        run = run_open(team.b.root, workflow="feature", cycle="_standing",
                       session="417-cell-a", subject="")
        claims.bind(team.b.root, str(run.get("id", "")))
        record = dict(cycle_read(team.b.root, "product-0"))
        record["id"] = "feature-8"
        record["kind"] = "feature"
        try:
            write_record(
                Path(team.b.root) / ".factory" / "cycles" / "feature-8"
                / "cycle.json",
                record, cap=2000, schema="cycle-record")
            raise AssertionError("the foreign claim did not stop the creation")
        except StoreRefused as exc:
            assert exc.code == "claim_not_held", exc.code

        # the pass reads the holder while the opening's mark stands too:
        # a foreign claim under the mark passes nothing (ORCH-2160 — the
        # holder check is the pass's second question)
        claims._opening_mark(team.b.root, True)
        try:
            try:
                write_record(
                    Path(team.b.root) / ".factory" / "cycles" / "feature-8"
                    / "cycle.json",
                    record, cap=2000, schema="cycle-record")
                raise AssertionError(
                    "the foreign claim passed the creation under the mark")
            except StoreRefused as exc:
                assert exc.code == "claim_not_held", exc.code
        finally:
            claims._opening_mark(team.b.root, False)
    finally:
        team.close()


def test_an_owned_open_claim_passes_only_the_cycle_records_creation(tmp_path):
    """C1-1 (b): the pass is for the creation of the cycle record itself.
    With clone B's OWN standing ``open`` claim planted, a bound team-era
    ``feature`` run's creation of ``cycles/feature-7/units/S-1.json`` — a
    covered path of the cycle scope that is no cycle record — is refused
    ``claim_not_held`` (row ``417-clause-cycle-record-gone``)."""
    from vsdd.state import claims
    from vsdd.state.runs import run_open
    from vsdd.state.store import StoreRefused, write_record

    team = _world(tmp_path / "team")
    try:
        mine = claims.build_record(
            team.b.root, scope="open", cycle=claims.STANDING, run="",
            workflow="", subject="")
        write_record(
            Path(team.b.root) / ".factory" / "cycles" / "_standing"
            / "claims" / "open.json",
            mine, cap=2000, schema="work-claim")
        planted = claims.read(team.b.root, claims.STANDING, "open")
        assert planted is not None and not planted.get("unreadable"), planted
        holder = planted.get("holder") or {}
        assert holder.get("clone", "") == claims.clone_id(team.b.root), \
            planted

        run = run_open(team.b.root, workflow="feature", cycle="_standing",
                       session="417-cell-b", subject="")
        claims.bind(team.b.root, str(run.get("id", "")))
        closure = {"schema": 1, "workflow": "feature", "subject": "S-1",
                   "cycle": "feature-7", "state": "open", "stages": {}}
        try:
            write_record(
                Path(team.b.root) / ".factory" / "cycles" / "feature-7"
                / "units" / "S-1.json",
                closure, cap=2000, schema="closure-record")
            raise AssertionError(
                "the covered non-record path passed the opening's gate")
        except StoreRefused as exc:
            assert exc.code == "claim_not_held", exc.code

        # the pass stays the cycle record's creation alone while the
        # opening's mark stands: the covered path that is no cycle record
        # is refused under the mark too (ORCH-2160)
        claims._opening_mark(team.b.root, True)
        try:
            try:
                write_record(
                    Path(team.b.root) / ".factory" / "cycles" / "feature-7"
                    / "units" / "S-1.json",
                    closure, cap=2000, schema="closure-record")
                raise AssertionError(
                    "the covered non-record path passed under the mark")
            except StoreRefused as exc:
                assert exc.code == "claim_not_held", exc.code
        finally:
            claims._opening_mark(team.b.root, False)
    finally:
        team.close()


def test_a_lost_claim_take_names_the_race_and_a_way_on(tmp_path, monkeypatch):
    """ORCH-2044: the claim take's lost push race never answers in the
    bare code. ``push_commit`` answers ``lost_race`` with no words of its
    own; the opening's refusal then carries the mark of the lost race and
    a way on (row ``417-lost-take-words-gone``)."""
    import vsdd.state.sync_push as sync_push
    from vsdd.state.cycles import cycle_open
    from vsdd.state.store import StoreRefused

    team = _world(tmp_path / "team")
    try:
        monkeypatch.setattr(sync_push, "push_commit",
                            lambda *a, **k: {"verdict": "lost_race",
                                             "error": ""})
        try:
            cycle_open(team.b.root, kind="feature", title="probe",
                       request="CR-417", id="feature-1", baseline="")
            raise AssertionError("the lost take was not refused")
        except StoreRefused as exc:
            assert exc.code == "claim_held", exc.code
            text = str(exc)
            assert text and text != "claim_held", text
            assert "the claim take lost its race" in text, text
            assert "vsdd status" in text, text
    finally:
        team.close()


def test_the_lost_take_races_answer_is_the_queued_stop(tmp_path, monkeypatch):
    """ORCH-2044: ``survey_begin`` maps the opening's lost claim-take race
    to the queued Stop its begin step words, the reserve cleared — the
    winner named by the reserved id, and the run record stopping to name
    the cycle that never opened (row ``417-race-queuing-gone``)."""
    from types import SimpleNamespace
    import vsdd.state.sync_push as sync_push
    from vsdd.state import claims, runs
    from vsdd.state.cycles import cycle_next_id
    from vsdd.state.surveys import Ctx, Stop
    from vsdd.state.surveys.feature import survey_begin

    team = _world(tmp_path / "team")
    try:
        reserved = cycle_next_id(team.b.root, "feature")
        assert reserved == "feature-1", reserved
        run = runs.run_open(team.b.root, workflow="feature",
                            cycle=reserved, session="417-race", subject="")
        claims.bind(team.b.root, str(run.get("id", "")))
        monkeypatch.setattr(sync_push, "push_commit",
                            lambda *a, **k: {"verdict": "lost_race",
                                             "error": ""})
        ctx = Ctx(root=Path(team.b.root),
                  frame=SimpleNamespace(workflow="feature"),
                  cycle=reserved, subject="", run_id=str(run.get("id", "")))
        ctx.feature_title = "probe"
        ctx.feature_reserve = reserved
        ctx.feature_cycle = ""
        ctx.request_id = "CR-417"
        try:
            survey_begin(ctx)
            raise AssertionError(
                "the lost take did not answer the queued stop")
        except Stop as stop:
            assert "queued: CR-417 starts when cycle feature-1 closes" \
                in stop.error, stop.error
            assert "config" in stop.fields, stop.fields
        record = runs.run_read(team.b.root, str(run.get("id", "")))
        assert record is not None and record.get("cycle", "") == "", record
    finally:
        team.close()


def _plant_claim(team, scope: str, holder_root=None) -> None:
    """Plant a standing claim of ``scope`` on clone B's mount, held by the
    clone ``holder_root`` names (B's own by default): the state a take-in
    sync leaves, an opening running or not."""
    from vsdd.state import claims
    from vsdd.state.store import write_record

    record = claims.build_record(
        holder_root or team.b.root, scope=scope, cycle=claims.STANDING,
        run="", workflow="", subject="")
    path = (Path(team.b.root) / ".factory" / "cycles" / "_standing"
            / "claims" / f"{scope}.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    write_record(path, record, cap=2000, schema="work-claim")
    planted = claims.read(team.b.root, claims.STANDING, scope)
    assert planted is not None and not planted.get("unreadable"), planted
    holder = planted.get("holder") or {}
    expected = claims.clone_id(holder_root or team.b.root)
    assert holder.get("clone", "") == expected, planted


def test_an_owned_opening_claim_without_an_opening_creates_nothing(
        tmp_path):
    """ORCH-2160 (the report's cells c07, c08 and c13): with clone B's OWN
    standing opening claim planted on its mount and NO opening running in
    this process, a bound team-era run's creation of a cycle record that
    no opening asked for is refused ``claim_not_held`` — the guard asks
    the opening's own mark of this process beside the claim, so no state
    between two commands reads as a pass (row
    ``417-mark-guard-never-asks``)."""
    from vsdd.state import claims
    from vsdd.state.cycles import cycle_read
    from vsdd.state.runs import run_open
    from vsdd.state.store import StoreRefused, write_record

    team = _world(tmp_path / "team")
    try:
        template = dict(cycle_read(team.b.root, "product-0"))

        def create(workflow: str, ident: str) -> str:
            run = run_open(team.b.root, workflow=workflow,
                           cycle="_standing", session="417-or2160",
                           subject="")
            claims.bind(team.b.root, str(run.get("id", "")))
            record = dict(template)
            record["id"] = ident
            record["kind"] = "feature"
            try:
                write_record(
                    Path(team.b.root) / ".factory" / "cycles" / ident
                    / "cycle.json", record, cap=2000,
                    schema="cycle-record")
                return "passed"
            except StoreRefused as exc:
                return f"refused:{exc.code}"

        # c07: the own open claim, no opening running, a bound feature run
        _plant_claim(team, "open")
        assert not claims._opening_marked(team.b.root), \
            "no opening runs in this process"
        assert create("feature", "feature-9") == "refused:claim_not_held"
        # c08: the same under the own open.hotfix claim ALONE — c07's open
        # claim is unlinked first, so the cell stands as the report's c08
        # does: no open claim on the mount, only open.hotfix, no opening
        # running (row ``417-mark-asked-only-under-open``)
        (Path(team.b.root) / ".factory" / "cycles" / "_standing" / "claims"
         / "open.json").unlink()
        assert claims.read(team.b.root, claims.STANDING, "open") is None
        _plant_claim(team, "open.hotfix")
        assert create("feature", "feature-13") == "refused:claim_not_held"
        (Path(team.b.root) / ".factory" / "cycles" / "_standing" / "claims"
         / "open.hotfix.json").unlink()
        # c13: the same for a bound maintain run, the own open claim back
        _plant_claim(team, "open")
        assert create("maintain", "feature-11") == "refused:claim_not_held"
    finally:
        team.close()


def test_a_second_process_does_not_pass_while_an_opening_runs(tmp_path):
    """ORCH-2160: the mark is the first process's alone. With the opening's
    mark standing in this process and the own claim on the mount, this
    process's guard passes — and a second process of clone B, a fresh
    interpreter whose mark is empty, has the same creation refused (row
    ``417-mark-guard-never-asks``)."""
    import vsdd
    from vsdd.state import claims
    from vsdd.state.runs import run_open
    from vsdd.state.store import StoreRefused

    team = _world(tmp_path / "team")
    try:
        _plant_claim(team, "open")
        run = run_open(team.b.root, workflow="feature", cycle="_standing",
                       session="417-second", subject="")
        run_id = str(run.get("id", ""))
        claims.bind(team.b.root, run_id)
        target = (Path(team.b.root) / ".factory" / "cycles" / "feature-9"
                  / "cycle.json")
        # the first process stands inside its opening's call: the mark and
        # the claim stand together, and its own guard passes
        claims._opening_mark(team.b.root, True)
        try:
            claims.guard(target)
            child = (
                "import sys\n"
                "from pathlib import Path\n"
                "from vsdd.state import claims\n"
                "root = Path(sys.argv[1])\n"
                "claims.bind(root, sys.argv[2])\n"
                "try:\n"
                "    claims.guard(Path(sys.argv[3]))\n"
                "    print('PASSED')\n"
                "except Exception as exc:\n"
                "    print('REFUSED:' + str(getattr(exc, 'code', '?')))\n"
            )
            env = dict(os.environ)
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            env["PYTHONPATH"] = str(
                Path(vsdd.__file__).resolve().parent.parent)
            done = subprocess.run(
                [sys.executable, "-B", "-c", child, str(team.b.root),
                 run_id, str(target)],
                capture_output=True, text=True, timeout=120.0, env=env)
            assert done.returncode == 0, done.stderr[-300:]
            assert "REFUSED:claim_not_held" in done.stdout, done.stdout
        finally:
            claims._opening_mark(team.b.root, False)
        # and with the mark taken back, this process is a second process
        # too: the creation no opening asked for is refused again
        try:
            claims.guard(target)
        except StoreRefused as exc:
            assert exc.code == "claim_not_held", exc.code
        else:
            raise AssertionError(
                "the standing claim alone passed the creation again")
    finally:
        team.close()


def test_the_mark_is_taken_back_when_the_opening_raises(
        tmp_path, monkeypatch):
    """ORCH-2160: the mark is taken back when the opening's call raises,
    before the claim is unlinked. An opening that died leaves the claim
    the next full sync removes — and no mark: the replanted claim passes
    nothing (row ``417-mark-not-taken-back``)."""
    import vsdd.state.cycles as cycles_module
    from vsdd.state import claims
    from vsdd.state.cycles import cycle_open, cycle_read
    from vsdd.state.runs import run_open
    from vsdd.state.store import StoreRefused, write_record

    team = _world(tmp_path / "team")
    try:
        template = dict(cycle_read(team.b.root, "product-0"))

        def broken(*args, **kwargs):
            raise StoreRefused("probe_raised", "the opening's own raise")

        monkeypatch.setattr(cycles_module, "_check_cycle_id", broken)
        try:
            cycle_open(team.b.root, kind="feature", title="probe",
                       request="CR-417", id="feature-1", baseline="")
            raise AssertionError("the broken opening did not raise")
        except StoreRefused as exc:
            assert exc.code == "probe_raised", exc.code
        monkeypatch.undo()
        # the claim the killed opening took is gone from the mount
        assert claims.read(team.b.root, claims.STANDING, "open") is None
        # the state the killed opening leaves behind — its claim, still on
        # the mount until a sync removes it — passes nothing: no mark stands
        _plant_claim(team, "open")
        assert not claims._opening_marked(team.b.root), \
            "the killed opening took its mark back"
        run = run_open(team.b.root, workflow="feature", cycle="_standing",
                       session="417-killed", subject="")
        claims.bind(team.b.root, str(run.get("id", "")))
        record = dict(template)
        record["id"] = "feature-9"
        record["kind"] = "feature"
        try:
            write_record(
                Path(team.b.root) / ".factory" / "cycles" / "feature-9"
                / "cycle.json", record, cap=2000, schema="cycle-record")
            raise AssertionError(
                "the killed opening's replanted claim passed the creation")
        except StoreRefused as exc:
            assert exc.code == "claim_not_held", exc.code
    finally:
        team.close()


def test_the_mark_is_taken_back_when_the_opening_is_interrupted(
        tmp_path, monkeypatch):
    """ORCH-2211: the mark is taken back when the opening's call ends by
    a KeyboardInterrupt — a BaseException the opening's ``except
    Exception`` never sees. The claim the interrupted opening took stays
    on the mount (the next full sync removes it, as for a killed
    process), and with no mark in this process a bound feature run's
    creation of a cycle record that no opening asked for is refused
    ``claim_not_held`` (row ``417-opening-finally-gone``)."""
    import vsdd.state.cycles as cycles_module
    from vsdd.state import claims
    from vsdd.state.cycles import cycle_open, cycle_read
    from vsdd.state.runs import run_open
    from vsdd.state.store import StoreRefused, write_record

    team = _world(tmp_path / "team")
    try:
        template = dict(cycle_read(team.b.root, "product-0"))

        def broken(*args, **kwargs):
            raise KeyboardInterrupt("the opening's own interrupt")

        monkeypatch.setattr(cycles_module, "_check_cycle_id", broken)
        try:
            cycle_open(team.b.root, kind="feature", title="probe",
                       request="CR-417", id="feature-1", baseline="")
            raise AssertionError("the interrupted opening did not raise")
        except KeyboardInterrupt:
            pass
        # the interrupted opening's claim stands on the mount; its mark
        # does not stand in this process
        assert claims.read(team.b.root, claims.STANDING, "open") is not None
        assert not claims._opening_marked(team.b.root), \
            "the interrupted opening took its mark back"
        run = run_open(team.b.root, workflow="feature", cycle="_standing",
                       session="417-interrupted", subject="")
        claims.bind(team.b.root, str(run.get("id", "")))
        record = dict(template)
        record["id"] = "feature-9"
        record["kind"] = "feature"
        try:
            write_record(
                Path(team.b.root) / ".factory" / "cycles" / "feature-9"
                / "cycle.json", record, cap=2000, schema="cycle-record")
            raise AssertionError(
                "the interrupted opening's claim passed the creation")
        except StoreRefused as exc:
            assert exc.code == "claim_not_held", exc.code
    finally:
        team.close()


def test_the_mark_is_taken_back_when_the_opening_exits(
        tmp_path, monkeypatch):
    """ORCH-2211: the mark is taken back when the opening's call ends by
    a SystemExit — like the interrupt, a BaseException the opening's
    ``except Exception`` never sees. The claim the exiting opening took
    stays on the mount, and with no mark in this process a bound feature
    run's creation of a cycle record that no opening asked for is refused
    ``claim_not_held`` (row ``417-opening-finally-gone``)."""
    import vsdd.state.cycles as cycles_module
    from vsdd.state import claims
    from vsdd.state.cycles import cycle_open, cycle_read
    from vsdd.state.runs import run_open
    from vsdd.state.store import StoreRefused, write_record

    team = _world(tmp_path / "team")
    try:
        template = dict(cycle_read(team.b.root, "product-0"))

        def broken(*args, **kwargs):
            raise SystemExit(3)

        monkeypatch.setattr(cycles_module, "_check_cycle_id", broken)
        try:
            cycle_open(team.b.root, kind="feature", title="probe",
                       request="CR-417", id="feature-1", baseline="")
            raise AssertionError("the exiting opening did not raise")
        except SystemExit:
            pass
        # the exiting opening's claim stands on the mount; its mark does
        # not stand in this process
        assert claims.read(team.b.root, claims.STANDING, "open") is not None
        assert not claims._opening_marked(team.b.root), \
            "the exiting opening took its mark back"
        run = run_open(team.b.root, workflow="feature", cycle="_standing",
                       session="417-exited", subject="")
        claims.bind(team.b.root, str(run.get("id", "")))
        record = dict(template)
        record["id"] = "feature-9"
        record["kind"] = "feature"
        try:
            write_record(
                Path(team.b.root) / ".factory" / "cycles" / "feature-9"
                / "cycle.json", record, cap=2000, schema="cycle-record")
            raise AssertionError(
                "the exiting opening's claim passed the creation")
        except StoreRefused as exc:
            assert exc.code == "claim_not_held", exc.code
    finally:
        team.close()


def test_a_spent_take_budget_is_not_the_queued_stop(tmp_path, monkeypatch):
    """C2-1 (a): the narrowing of ``survey_begin`` keeps the opening's own
    ``claim_held`` refusals that are no lost take from the queued answer.
    With the take budget spent, ``survey_begin`` raises the opening's own
    refusal that names the budget, and no queued stop answers (row
    ``417-narrowing-unguarded``)."""
    from types import SimpleNamespace
    from vsdd.state import claims, runs
    from vsdd.state.cycles import cycle_next_id
    from vsdd.state.surveys import Ctx, Stop
    from vsdd.state.surveys.feature import survey_begin
    from vsdd.state.store import StoreRefused

    team = _world(tmp_path / "team")
    try:
        reserved = cycle_next_id(team.b.root, "feature")
        assert reserved == "feature-1", reserved
        run = runs.run_open(team.b.root, workflow="feature",
                            cycle=reserved, session="417-budget",
                            subject="")
        claims.bind(team.b.root, str(run.get("id", "")))
        monkeypatch.setattr(claims, "_budget", lambda: 0.0)
        ctx = Ctx(root=Path(team.b.root),
                  frame=SimpleNamespace(workflow="feature"),
                  cycle=reserved, subject="", run_id=str(run.get("id", "")))
        ctx.feature_title = "probe"
        ctx.feature_reserve = reserved
        ctx.feature_cycle = ""
        ctx.request_id = "CR-417"
        try:
            survey_begin(ctx)
            raise AssertionError("the spent budget did not refuse")
        except Stop as stop:
            raise AssertionError(
                f"the spent budget answered the queued stop: {stop.error}")
        except StoreRefused as exc:
            assert exc.code == "claim_held", exc.code
            assert "take budget" in str(exc), str(exc)
    finally:
        team.close()


def test_the_holders_sentence_is_not_the_queued_stop(
        tmp_path, monkeypatch):
    """C2-1 (b): a ``claim_held`` that is the holder's M-HELD sentence —
    another clone's standing open claim on the mount, the sync stubbed —
    is raised out of ``survey_begin``, and no queued stop answers (row
    ``417-narrowing-unguarded``; the sentence itself is Q3's ruling)."""
    from types import SimpleNamespace
    import vsdd.state.sync as sync_module
    from vsdd.state import claims, runs
    from vsdd.state.cycles import cycle_next_id
    from vsdd.state.surveys import Ctx, Stop
    from vsdd.state.surveys.feature import survey_begin
    from vsdd.state.store import StoreRefused

    team = _world(tmp_path / "team")
    try:
        reserved = cycle_next_id(team.b.root, "feature")
        assert reserved == "feature-1", reserved
        _plant_claim(team, "open", holder_root=team.a.root)
        run = runs.run_open(team.b.root, workflow="feature",
                            cycle=reserved, session="417-held", subject="")
        claims.bind(team.b.root, str(run.get("id", "")))
        monkeypatch.setattr(sync_module, "sync",
                            lambda *a, **k: {"ok": True})
        ctx = Ctx(root=Path(team.b.root),
                  frame=SimpleNamespace(workflow="feature"),
                  cycle=reserved, subject="", run_id=str(run.get("id", "")))
        ctx.feature_title = "probe"
        ctx.feature_reserve = reserved
        ctx.feature_cycle = ""
        ctx.request_id = "CR-417"
        try:
            survey_begin(ctx)
            raise AssertionError("the holder's sentence did not rise")
        except Stop as stop:
            raise AssertionError(
                f"M-HELD answered the queued stop: {stop.error}")
        except StoreRefused as exc:
            assert exc.code == "claim_held", exc.code
            assert "is held on another clone" in str(exc), str(exc)
    finally:
        team.close()


def test_a_lost_race_names_what_the_push_met(tmp_path, monkeypatch):
    """C2-2: the lost take's words say what the push met — the state
    branch on the remote moved while the claim was pushed — and the way
    on, with no word of a request or of a survey (the brief's checkpoint
    reads the same sentence)."""
    import vsdd.state.sync_push as sync_push
    from vsdd.state.cycles import cycle_open
    from vsdd.state.store import StoreRefused

    team = _world(tmp_path / "team")
    try:
        monkeypatch.setattr(sync_push, "push_commit",
                            lambda *a, **k: {"verdict": "lost_race",
                                             "error": ""})
        try:
            cycle_open(team.b.root, kind="feature", title="probe",
                       request="CR-417", id="feature-1", baseline="")
            raise AssertionError("the lost take was not refused")
        except StoreRefused as exc:
            assert exc.code == "claim_held", exc.code
            text = str(exc)
            assert "the claim take lost its race" in text, text
            assert "the state branch on the remote moved while the claim " \
                "was pushed" in text, text
            assert "run the command again" in text, text
            assert "vsdd status" in text, text
            assert "request" not in text, text
            assert "survey" not in text, text
            assert "queued" not in text, text
    finally:
        team.close()


def test_a_vanished_state_branch_has_its_own_sentence(
        tmp_path, monkeypatch):
    """C2-2: the push's verdict ``missing`` — the state branch gone from
    the remote — answers a sentence of its own that names the branch that
    is gone, and never the lost race's words (row
    ``417-missing-branch-sentence-gone``)."""
    import vsdd.state.sync_push as sync_push
    from vsdd.state.cycles import cycle_open
    from vsdd.state.mount import STATE_BRANCH
    from vsdd.state.store import StoreRefused

    team = _world(tmp_path / "team")
    try:
        monkeypatch.setattr(sync_push, "push_commit",
                            lambda *a, **k: {"verdict": "missing",
                                             "remote_head": "",
                                             "error": ""})
        try:
            cycle_open(team.b.root, kind="feature", title="probe",
                       request="CR-417", id="feature-1", baseline="")
            raise AssertionError("the vanished branch was not refused")
        except StoreRefused as exc:
            assert exc.code == "claim_held", exc.code
            text = str(exc)
            assert STATE_BRANCH in text, text
            assert "is gone from the remote" in text, text
            assert "the claim take lost its race" not in text, text
    finally:
        team.close()


def test_a_refused_push_is_not_read_as_taken(tmp_path, monkeypatch):
    """r2-C1-1: the push's catch-all. A claim push the remote refused
    (``verdict`` ``refused``) raises the opening's ``claim_held`` refusal
    whose text is the push's error, and no cycle record stands. The cell
    queues a real request on the mount and passes its id, so the record's
    absence measures the claim and not a missing request (r2-C2-1; row
    ``417-push-refusal-unguarded``)."""
    import vsdd.state.sync_push as sync_push
    from vsdd.state.cycles import cycle_open, cycle_read
    from vsdd.state.requests import request_new
    from vsdd.state.store import StoreRefused

    team = _world(tmp_path / "team")
    try:
        queued = request_new(team.b.root, title="probe: the refused change",
                             body="the change the opening serves")
        assert queued.get("status") == "queued", queued
        monkeypatch.setattr(
            sync_push, "push_commit",
            lambda *a, **k: {"verdict": "refused", "remote_head": "",
                             "error": "the push was not taken"})
        try:
            cycle_open(team.b.root, kind="feature", title="probe",
                       request=str(queued.get("id", "")),
                       id="feature-1", baseline="")
            raise AssertionError("the refused push was read as taken")
        except StoreRefused as exc:
            assert exc.code == "claim_held", exc.code
            assert "the push was not taken" in str(exc), str(exc)
        assert cycle_read(team.b.root, "feature-1") is None
    finally:
        team.close()


def test_an_unjudged_push_is_not_read_as_taken(tmp_path, monkeypatch):
    """r2-C1-1: the push's catch-all. A push whose verdict could not be
    measured (``verdict`` ``unknown``) raises the opening's ``claim_held``
    refusal whose text is the push's error, and no cycle record stands.
    The cell queues a real request on the mount and passes its id, so the
    record's absence measures the claim and not a missing request
    (r2-C2-1; row ``417-push-refusal-unguarded``)."""
    import vsdd.state.sync_push as sync_push
    from vsdd.state.cycles import cycle_open, cycle_read
    from vsdd.state.requests import request_new
    from vsdd.state.store import StoreRefused

    team = _world(tmp_path / "team")
    try:
        queued = request_new(team.b.root, title="probe: the unjudged change",
                             body="the change the opening serves")
        assert queued.get("status") == "queued", queued
        monkeypatch.setattr(
            sync_push, "push_commit",
            lambda *a, **k: {"verdict": "unknown", "remote_head": "",
                             "error": "the push could not be judged"})
        try:
            cycle_open(team.b.root, kind="feature", title="probe",
                       request=str(queued.get("id", "")),
                       id="feature-1", baseline="")
            raise AssertionError("the unjudged push was read as taken")
        except StoreRefused as exc:
            assert exc.code == "claim_held", exc.code
            assert "the push could not be judged" in str(exc), str(exc)
        assert cycle_read(team.b.root, "feature-1") is None
    finally:
        team.close()


def test_a_rewritten_push_is_not_read_as_taken(tmp_path, monkeypatch):
    """r2-C2-1: the push's third verdict. A claim push the remote judged
    ``rewritten`` — the state branch on the remote no longer contains the
    commit the claim was built on — reaches the opening's catch-all and
    raises its ``claim_held`` refusal whose text is the push's error, and
    no cycle record stands (row ``417-push-rewritten-read-as-taken``)."""
    import vsdd.state.sync_push as sync_push
    from vsdd.state.cycles import cycle_open, cycle_read
    from vsdd.state.requests import request_new
    from vsdd.state.store import StoreRefused

    team = _world(tmp_path / "team")
    try:
        queued = request_new(team.b.root,
                             title="probe: the rewritten change",
                             body="the change the opening serves")
        assert queued.get("status") == "queued", queued
        monkeypatch.setattr(
            sync_push, "push_commit",
            lambda *a, **k: {"verdict": "rewritten", "remote_head": "",
                             "error": "the state branch on origin no "
                                      "longer contains 0123456789ab"})
        try:
            cycle_open(team.b.root, kind="feature", title="probe",
                       request=str(queued.get("id", "")),
                       id="feature-1", baseline="")
            raise AssertionError("the rewritten push was read as taken")
        except StoreRefused as exc:
            assert exc.code == "claim_held", exc.code
            assert "the state branch on origin no longer contains " \
                "0123456789ab" in str(exc), str(exc)
        assert cycle_read(team.b.root, "feature-1") is None
    finally:
        team.close()


def test_the_mark_is_taken_back_when_the_opening_returns(tmp_path):
    """ORCH-2160: the mark is taken back when the opening's call returns.
    An opening that went through leaves no mark on this process — and the
    state between two commands, B's own open claim planted on the mount
    with no opening running, passes nothing (row
    ``417-mark-not-taken-back-on-return``)."""
    from vsdd.state import claims
    from vsdd.state.cycles import cycle_open, cycle_read
    from vsdd.state.requests import request_new
    from vsdd.state.runs import run_open
    from vsdd.state.store import StoreRefused, write_record

    team = _world(tmp_path / "team")
    try:
        queued = request_new(team.b.root, title="probe: the return's change",
                             body="the change the opening serves")
        assert queued.get("status") == "queued", queued
        record = cycle_open(team.b.root, kind="feature", title="probe",
                            request=str(queued.get("id", "")),
                            id="feature-1", baseline="")
        assert record.get("id") == "feature-1", record
        assert cycle_read(team.b.root, "feature-1") is not None
        # the opening returned and takes its mark back with it
        assert not claims._opening_marked(team.b.root), \
            "the opening that returned took its mark back"
        # the state between two commands: B's own open claim on the mount,
        # no mark in this process — a bound feature run's creation of a
        # cycle record no opening asked for is refused
        _plant_claim(team, "open")
        run = run_open(team.b.root, workflow="feature", cycle="_standing",
                       session="417-returned", subject="")
        claims.bind(team.b.root, str(run.get("id", "")))
        template = dict(record)
        template["id"] = "feature-9"
        template["kind"] = "feature"
        try:
            write_record(
                Path(team.b.root) / ".factory" / "cycles" / "feature-9"
                / "cycle.json", template, cap=2000, schema="cycle-record")
            raise AssertionError(
                "the state between two commands passed the creation")
        except StoreRefused as exc:
            assert exc.code == "claim_not_held", exc.code
    finally:
        team.close()


def test_the_mark_is_taken_back_before_the_claim_is_unlinked(
        tmp_path, monkeypatch):
    """r3-C1-1: the mark is taken back BEFORE the claim is unlinked — on
    the raise path and on the return path — the order the second pass's
    ruling words (`before the claim is unlinked`) holds, and the order a
    ``finally`` around the whole ``try``/``except`` would break (row
    ``417-take-back-after-the-unlink``). The claim's unlink itself
    reports whether the opening's mark still stood at its instant."""
    import vsdd.state.cycles as cycles_module
    from vsdd.state import claims
    from vsdd.state.cycles import cycle_open, cycle_read
    from vsdd.state.requests import request_new
    from vsdd.state.store import StoreRefused

    team = _world(tmp_path / "team")
    try:
        seen = []
        real_unlink = claims._unlink_claim

        def recording_unlink(root, scope, cycle):
            seen.append(claims._opening_marked(root))
            real_unlink(root, scope, cycle)

        monkeypatch.setattr(claims, "_unlink_claim", recording_unlink)

        def broken(*args, **kwargs):
            raise StoreRefused("probe_raised", "the opening's own raise")

        real_check = cycles_module._check_cycle_id
        monkeypatch.setattr(cycles_module, "_check_cycle_id", broken)
        try:
            cycle_open(team.b.root, kind="feature", title="probe",
                       request="CR-417", id="feature-1", baseline="")
            raise AssertionError("the broken opening did not raise")
        except StoreRefused as exc:
            assert exc.code == "probe_raised", exc.code
        # the raise path: the mark was already taken back when the claim
        # was unlinked
        assert seen == [False], seen
        # the return path: a real queued request, the opening returns, and
        # the claim's unlink finds the mark gone there too
        monkeypatch.setattr(cycles_module, "_check_cycle_id", real_check)
        queued = request_new(team.b.root, title="probe: the return's change",
                             body="the change the opening serves")
        assert queued.get("status") == "queued", queued
        record = cycle_open(team.b.root, kind="feature", title="probe",
                            request=str(queued.get("id", "")),
                            id="feature-1", baseline="")
        assert record.get("id") == "feature-1", record
        assert cycle_read(team.b.root, "feature-1") is not None
        assert seen == [False, False], seen
    finally:
        team.close()
