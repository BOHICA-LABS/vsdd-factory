"""The round's own test: ORCH-2446, the opening's change request travels
in the opening's own push.

On a team, when one clone opens a feature, hotfix or maintenance cycle
from a change request, the request is marked active on that clone's
mount, but until this pass that change was no part of what the opening
pushed: a teammate who synced saw the new cycle open and its own request
still queued, and was told that a change request waits for the cycle to
close, until the opener's next whole flush. The tests here hold the
cured cells through the product's real commands, on the landed builders
alone: the team proof's feature world (scenario 31), the round 417's
world (its hotfix, maintenance and brief cells) and the landed form of a
kill between the opening's two writes (``tests/unit/test_cycles_open.py``).
A product cycle's opening, which opens with the brief, names no request
file; the two roads of the opening called again — the record published
first, and the record uncommitted behind the kill — push the request's
file too.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from tests.team import walk as W
from tests.team.test_proof_team_handoff import (
    _feature_survey, _race_project)
from tests.unit.test_co_final_product_417_round import (
    _cycles, _feature, _open_json, _world)


def _mount_status(clone) -> str:
    """The clone's mount ``git status --short``, through the clone's own
    closed environment: the state the closing sync left behind."""
    done = subprocess.run(["git", "status", "--short"],
                          cwd=str(Path(clone.root) / ".factory"),
                          env=clone.env(), capture_output=True, text=True,
                          timeout=60.0)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def _remote_request(team, ident: str) -> str:
    """The request's file as the remote's state branch holds it."""
    text = W._bare_show(team.bare, f"{W.F}:requests/{ident}.md")
    assert text is not None, f"requests/{ident}.md is not on the remote"
    return text


def _open_request(clone, cycle_id: str) -> str:
    """The request id the cycle record names — a request id, never
    ``brief`` — read from the clone's own mount."""
    from vsdd.state.cycles import cycle_read

    record = cycle_read(clone.root, cycle_id) or {}
    rid = str(record.get("request", ""))
    assert rid and rid != "brief", record
    return rid


def _assert_active_on_remote(team, ident: str, cycle_id: str) -> None:
    text = _remote_request(team, ident)
    fields = {}
    for line in text.splitlines():
        for key in ("id", "status", "cycle"):
            if line.startswith(f"{key}: "):
                fields[key] = line[len(key) + 2:].strip().strip('"')
    assert fields.get("status") == "active", (fields, text)
    assert fields.get("cycle") == cycle_id, (fields, text)


def _assert_no_uncommitted(clone) -> None:
    seen = clone.vsdd("status", "--json", who="person", timeout=300)
    dumped = json.dumps(seen.data or {})
    assert "uncommitted_state" not in dumped, dumped[:400]


def _opening_commit(team) -> str:
    """The state branch's newest ``factory: open`` commit — the opening's
    own — as name-status text. A later commit of a per-cycle claim may
    stand above it on the branch, so the commit is read by its subject."""
    log = W.bare_git(team.bare, "log", "-8", "--format=%H %s", W.F)
    hashed = next(line.split()[0] for line in log.splitlines()
                  if line.endswith(" factory: open"))
    return W.bare_git(team.bare, "show", "--name-status",
                      "--format=%s", hashed)


def _waiting(clone) -> "tuple[int, str]":
    seen = clone.vsdd("status", "--json", who="person", timeout=300)
    plain = clone.vsdd("status", who="person", timeout=300)
    queued = (seen.data or {}).get("requests_queued")
    return queued, plain.out or ""


def test_the_feature_opening_pushes_its_request(tmp_path):
    """T1, the feature opening on scenario 31's world: right behind A's
    opening, and before any other command of A, the remote's request
    reads active with the cycle and the opening's own commit holds the
    request's file beside the cycle record and the claim's removal; A's
    mount is clean and its status names no uncommitted_state; B behind
    its sync counts no waiting request."""
    team = W.team(tmp_path, project=_race_project(feature=True))
    try:
        answer = _feature_survey(team.a, "s31: A's change to tally")
        assert answer.code == 0, json.dumps(answer.data or {})[:400]
        assert (answer.data or {}).get("cycle") == "feature-1", answer.data
        rid = _open_request(team.a, "feature-1")
        _assert_active_on_remote(team, rid, "feature-1")
        # the opening's own commit: request, cycle record, claim's
        # removal, in the one commit
        head = _opening_commit(team)
        assert f"requests/{rid}.md" in head, head
        assert "cycles/feature-1/cycle.json" in head, head
        assert "cycles/_standing/claims/open.json" in head, head
        assert _mount_status(team.a) == "", "the opening's mount is dirty"
        _assert_no_uncommitted(team.a)
        synced = W.synced(team.b)
        assert synced.get("state") == "synced", synced
        queued, plain = _waiting(team.b)
        assert queued == 0, (queued, plain[-400:])
        assert "waits for the cycle to close" not in plain, plain[-400:]
    finally:
        team.close()


def test_the_hotfix_opening_pushes_its_request(tmp_path):
    """T2, the hotfix opening on the round 417's landed cell: B's
    critical request travels in B's own opening."""
    team = _world(tmp_path / "team")
    try:
        _open_json(_feature(team.a, "probe: A's change to tally"))
        real = team.b.env()["TEAM_REAL_GIT"]
        subprocess.run([real, "tag", "v1.2.0"], cwd=str(team.b.root),
                       env=team.b.env(), check=True, timeout=60.0)
        answer = _feature(team.b, "probe: B's critical change", "--severity",
                          "critical")
        _open_json(answer)
        hotfix = [one for one in _cycles(team.b) if one.startswith("hotfix-")]
        assert len(hotfix) == 1, _cycles(team.b)
        rid = _open_request(team.b, hotfix[0])
        _assert_active_on_remote(team, rid, hotfix[0])
        assert _mount_status(team.b) == "", "the opening's mount is dirty"
        _assert_no_uncommitted(team.b)
        synced = W.synced(team.a)
        assert synced.get("state") == "synced", synced
        queued, _plain = _waiting(team.a)
        assert queued == 0, queued
    finally:
        team.close()


def test_the_maintenance_opening_pushes_its_request(tmp_path):
    """T3, the maintenance opening on the round 417's landed cell
    (``vsdd story new-fix --maintain``): the maintenance cycle's request
    travels in the opening."""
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
        assert answer.code == 0, (answer.out or "")[-400:] + \
            (answer.err or "")[-200:]
        assert "maintenance-1" in _cycles(team.a), _cycles(team.a)
        rid = _open_request(team.a, "maintenance-1")
        _assert_active_on_remote(team, rid, "maintenance-1")
        # the run's own untracked units folder stands beside the opening;
        # the request's file itself is committed and pushed
        status = _mount_status(team.a).splitlines()
        assert all(line == "?? cycles/maintenance-1/units/"
                   for line in status), status
        # the uncommitted_state problem, where that folder earns one,
        # names the folder — never the request
        seen = team.a.vsdd("status", "--json", who="person", timeout=300)
        problems = (seen.data or {}).get("problems") or []
        state_problems = [one.get("text", "") for one in problems
                          if one.get("code") == "uncommitted_state"]
        assert all("requests/" not in text for text in state_problems), \
            state_problems
        synced = W.synced(team.b)
        assert synced.get("state") == "synced", synced
        queued, plain = _waiting(team.b)
        assert queued == 0, (queued, plain[-400:])
        assert "waits for the cycle to close" not in plain, plain[-400:]
    finally:
        team.close()


def _plant_killed_opening(team) -> str:
    """The landed form of a kill between the opening's two writes
    (``tests/unit/test_cycles_open.py``): the record written by the
    product's own writer, the request still queued, the opening then
    called again with the same arguments. Answers the request's id."""
    from vsdd.state import cycles, requests

    queued = requests.request_new(team.b.root,
                                  title="probe: the recovery's change",
                                  body="the change the opening serves")
    rid = str(queued["id"])
    cycles.cycle_write(team.b.root, {
        "id": "feature-1", "kind": "feature", "title": "probe", "route": "",
        "opened": "2026-11-26T00:00:01Z", "baseline": "", "request": rid,
    })
    return rid


def test_the_recovery_opening_pushes_its_request_the_record_published_first(
        tmp_path):
    """T4, road 1: the opening called again for its open cycle, on the
    landed kill form, with the record published first. The road pushes
    the request's file: the remote reads it active with the cycle and
    the mount is clean. The two roads are a test each
    (co-final-product-487-r2-C1-2): the take budget is one deadline a
    process, which the conftest starts afresh at every test's edge, so
    each road's opening takes from a budget of its own, as each command
    of the product does."""
    from vsdd.state import cycles

    # road 1: the record published first (the product's own sync in
    # front of the second call)
    team = _world(tmp_path / "published")
    try:
        rid = _plant_killed_opening(team)
        synced = W.synced(team.b)
        assert synced.get("state") == "synced", synced
        record = cycles.cycle_open(team.b.root, kind="feature",
                                   title="probe", request=rid,
                                   id="feature-1", baseline="")
        assert record.get("id") == "feature-1", record
        _assert_active_on_remote(team, rid, "feature-1")
        assert _mount_status(team.b) == "", "the recovery's mount is dirty"
    finally:
        team.close()


def test_the_recovery_opening_pushes_its_request_behind_the_kill(tmp_path):
    """T4, road 2: the opening called again for its open cycle, on the
    landed kill form, with the record uncommitted behind the kill. The
    road pushes the request's file: the remote reads it active with the
    cycle and the mount is clean."""
    from vsdd.state import cycles

    # road 2: the record uncommitted behind the kill — the one commit
    # carries the cycle record, the claim's removal and the request
    team = _world(tmp_path / "kill")
    try:
        rid = _plant_killed_opening(team)
        record = cycles.cycle_open(team.b.root, kind="feature",
                                   title="probe", request=rid,
                                   id="feature-1", baseline="")
        assert record.get("id") == "feature-1", record
        _assert_active_on_remote(team, rid, "feature-1")
        assert _mount_status(team.b) == "", "the recovery's mount is dirty"
    finally:
        team.close()


def test_the_product_opening_names_no_request_path(tmp_path):
    """T5, a product cycle's opening on the landed brief cell: the
    opening's commit holds the cycle record and the claim's removal and
    no path under requests/ — a product cycle opens with the brief, and
    the brief is no request id."""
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
        data = answer.data or {}
        assert data.get("ok") is True, data
        cycle = str(data.get("cycle", "") or "")
        assert cycle.startswith("product-"), data
        head = _opening_commit(team)
        assert f"cycles/{cycle}/cycle.json" in head, head
        assert "cycles/_standing/claims/open.json" in head, head
        moved = [line for line in head.splitlines()
                 if line.startswith(("A\t", "M\t", "D\t"))
                 and "requests/" in line]
        assert moved == [], (head,)
    finally:
        team.close()
