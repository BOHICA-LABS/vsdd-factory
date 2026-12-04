"""T8 to T10 of the survey-plan build: the feature request written before
any lock (D6, P3OPS-24), the queue and its activation once (P3REQ-01), and
the amendment mark (P3REQ-08)."""

from __future__ import annotations

import pytest

import json

from . import survey_plan_project as spp
from .state_fixtures import CYCLE

from vsdd.state.cycles import cycle_read
from vsdd.state.locks import lock_entries
from vsdd.state.requests import request_read, requests_list, requests_queued
from vsdd.state.runs import run_path, run_read, runs_list


def _survey_feature(root, key, text="", tmp=None, *extra):
    args = ["survey", "feature"]
    if text:
        args += ["--request-uri", spp.encode(text)]
    args += ["--json", *extra]
    return spp.vsdd(root, *args, key=key, tmp=tmp)


def test_t8_new_request_opens_cycle_and_runs(tmp_path):
    root = spp.make(tmp_path, with_cycle=False)
    spp.release_baseline(root)
    key = spp.caller_key(root)
    code, out, _err = _survey_feature(root, key, "add a queue depth setting", tmp_path)
    data = json.loads(out)
    assert code == 0, data
    assert data["cycle"].startswith("feature-")
    assert data["config"]["frame"]["request"].startswith("CR-")
    queued = requests_queued(root)
    assert queued == []  # the request is active in its cycle
    active = requests_list(root, status="active")
    assert len(active) == 1 and active[0]["cycle"] == data["cycle"]
    cycle = cycle_read(root, data["cycle"])
    assert cycle["kind"] == "feature" and cycle["request"] == active[0]["id"]
    assert any(entry.get("run") == data["run_id"] for entry in lock_entries(root))

    # T8, the baseline leg: the cycle opens carrying the newest release as
    # its baseline, and the survey's scope is delta with one (P2;
    # WR-survey-plan-11).
    assert cycle["baseline"] == "v1.2.0", cycle
    assert data["scope"] == "delta", data

    # The takeover leg: the run names its cycle on disk (5.2's write
    # order), and a review its records hold counts for the next run of the
    # cycle (P3OPS-08; WR-survey-plan-C1-1).
    from vsdd.state.locks import lock_release
    from vsdd.state.runs import run_end

    first_run = data["run_id"]
    assert run_read(root, first_run)["cycle"] == data["cycle"]
    spp.step_record(root, first_run, "review", workflow="feature", subject="")
    lock_release(root, run=first_run)
    run_end(root, first_run)
    code, out, _err = _survey_feature(root, key, active[0]["id"], tmp_path)
    resumed = json.loads(out)
    assert code == 0, resumed
    assert "review" in resumed["done"], resumed
    assert resumed["done"] == ["review"], resumed

    # The same text twice: one request, read back equal — never minted again.
    root2 = spp.make(tmp_path / "twice", with_cycle=False)
    spp.release_baseline(root2)
    key2 = spp.caller_key(root2)
    text = "a request\n---\nwith é and newlines"
    code, out, _err = _survey_feature(root2, key2, text, tmp_path)
    assert code == 0
    first = json.loads(out)["config"]["frame"]["request"]
    code, out, _err = _survey_feature(root2, key2, text, tmp_path)
    again = json.loads(out)["config"]["frame"]["request"]
    assert first == again
    assert len(requests_list(root2)) == 1
    body = request_read(root2, first)["body"]
    assert body.encode("utf-8").rstrip(b"\n") == text.encode("utf-8")


def test_t8_a_dropped_requests_body_mints_anew(tmp_path):
    """D6's body match covers only requests in flight: a queued or active
    request's body takes that request; a dropped one's body mints new."""
    root = spp.make(tmp_path, with_cycle=False)
    spp.release_baseline(root)
    from vsdd.state.requests import request_new, request_set

    dropped = request_new(root, title="The wish", body="a beautiful wish")
    request_set(root, dropped["id"], status="dropped")
    key = spp.caller_key(root)
    code, out, _err = _survey_feature(root, key, "a beautiful wish", tmp_path)
    data = json.loads(out)
    assert code == 0, data
    minted = data["config"]["frame"]["request"]
    assert minted != dropped["id"]
    assert request_read(root, minted)["body"].rstrip("\n") == "a beautiful wish"


def test_t8_kill_points_leave_a_queue_or_a_resumable_run(tmp_path):
    # A kill after write 1 (the request) leaves a queued request.
    root = spp.make(tmp_path, with_cycle=False)
    spp.release_baseline(root)
    from vsdd.state.requests import request_new

    written = request_new(root, title="Queued wish", body="wish body")
    assert request_read(root, written["id"])["status"] == "queued"
    # D6 finds the request by its body: the next survey takes it.
    key = spp.caller_key(root)
    code, out, _err = _survey_feature(root, key, "wish body", tmp_path)
    data = json.loads(out)
    assert code == 0
    assert data["config"]["frame"]["request"] == written["id"]
    # A kill after write 3 (the run, lock) leaves a run naming no cycle on
    # disk: the takeover repeats write 4 (cycle.json) by re-entry.
    run = run_read(root, data["run_id"])
    assert run["request"] == written["id"]


def test_t9_queued_beside_an_open_cycle_activated_once(tmp_path):
    root = spp.make(tmp_path)
    key = spp.caller_key(root)
    # A cycle is open: the request is queued, no lock, M2's line.
    code, out, _err = _survey_feature(root, key, "the next wish", tmp_path)
    data = json.loads(out)
    assert code == 1 and data["ok"] is False
    assert data["run_id"] == ""
    assert lock_entries(root) == []  # P3OPS-24: queued before the lock
    assert list(runs_list(root, workflow="feature")) == []
    ident = data["config"]["frame"]["queued"]
    assert ident.startswith("CR-")
    assert f"queued: {ident} starts when cycle {CYCLE} closes" in data["error"]
    assert f"/vsdd-factory:feature {ident}" in data["error"]
    assert requests_queued(root)[0]["id"] == ident

    # The queue's order is the number's order; a second request queues behind.
    code, out, _err = _survey_feature(root, key, "the first wish", tmp_path)
    ident2 = json.loads(out)["config"]["frame"]["queued"]
    assert ident2 != ident
    order = [r["id"] for r in requests_queued(root)]
    assert order == sorted(order) and set(order) == {ident, ident2}

    # --subject names the request too (D6): a bad id is exit 2, a queued id
    # queues it again — the run carries subject "" (D4).
    code, out, _err = spp.vsdd(root, "survey", "feature", "--subject", "CR-1",
                               "--json", key=key, tmp=tmp_path)
    assert code == 2, out
    code, out, _err = spp.vsdd(root, "survey", "feature", "--subject", ident2,
                               "--json", key=key, tmp=tmp_path)
    data = json.loads(out)
    assert code == 1 and data["subject"] == ""
    assert data["config"]["frame"]["queued"] == ident2

    # Activated once: the request runs, not minted again (P3REQ-01).
    from vsdd.state.cycles import cycle_close

    cycle_close(root, CYCLE, version="v1.0.0")
    code, out, _err = _survey_feature(root, key, ident, tmp_path)
    data = json.loads(out)
    assert code == 0, data
    assert data["config"]["frame"]["request"] == ident
    assert request_read(root, ident)["status"] == "active"


def test_t9_critical_severity_queues_with_m5(tmp_path):
    """The hotfix opening is built (survey-upkeep 3.1): a critical request
    beside an open cycle opens the hotfix cycle when a release stands; with
    no released version M9 queues it, naming the remedy."""
    root = spp.make(tmp_path)
    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(
        root, "survey", "feature", "--request-uri", spp.encode("urgent fix"),
        "--severity", "critical", "--json", key=key, tmp=tmp_path,
    )
    data = json.loads(out)
    assert code == 1
    assert "no released version to cut a hotfix from" in data["error"]
    assert "/vsdd-factory:feature" in data["error"]
    assert data["config"]["frame"]["queued"].startswith("CR-")


def test_t9_a_cycle_won_the_race_names_itself_in_m2(tmp_path):
    """A cycle opened between the request step and the begin step: exit 1,
    M2 naming the cycle that won, no lock, the request still queued
    (WR-survey-plan-8). The probe row lands after the frame load
    (WR-survey-plan-C2-2), and the losing run keeps naming no cycle
    (WR-survey-plan-C2-4)."""
    from vsdd.state.requests import request_new, request_read

    root = spp.make(tmp_path, with_cycle=False)
    spp.release_baseline(root)
    winner_request = request_new(root, title="The winner", body="the winner body")

    def racer(ctx):
        """Wins the race: opens the cycle the survey reserved."""
        from vsdd.state.cycles import cycle_open

        cycle_open(ctx.root, kind="feature", title="The winner",
                   request=winner_request["id"], id=ctx.feature_reserve)

    with spp.probe_row("survey", "preconditions", "race_opener", racer):
        key = spp.caller_key(root)
        code, out, _err = _survey_feature(root, key, "a racing wish", tmp_path)
        data = json.loads(out)
        assert code == 1, data
        assert "queued: CR-" in data["error"], data
        assert "starts when cycle feature-1 closes" in data["error"], data
        assert "/vsdd-factory:feature " in data["error"], data
        assert lock_entries(root) == []  # no lock is left held
        assert request_read(root, data["config"]["frame"]["queued"])["status"] == "queued"


def test_t9_a_later_cycle_taking_the_id_inherits_no_dead_run(tmp_path):
    """A run that lost the race stops naming the cycle that never opened
    for it: the next feature cycle's first runless checkpoint answers
    partial, its runless streak its own (WR-survey-plan-C2-4)."""
    from vsdd.state.requests import request_new

    root = spp.make(tmp_path, with_cycle=False)
    spp.release_baseline(root)
    winner_request = request_new(root, title="The winner", body="the winner body")

    def racer(ctx):
        """Wins the race with a PRODUCT cycle, leaving feature-1 untaken."""
        from vsdd.state.cycles import cycle_open

        cycle_open(ctx.root, kind="product", title="The winner", request="brief")

    with spp.probe_row("survey", "preconditions", "race_opener", racer):
        key = spp.caller_key(root)
        code, out, _err = _survey_feature(root, key, "a racing wish", tmp_path)
        data = json.loads(out)
        assert code == 1, data

    # The ended run of the lost race names no cycle.
    from vsdd.state.runs import runs_list

    records = list(runs_list(root, workflow="feature"))
    assert len(records) == 1, records
    assert records[0].get("cycle", "") == "", records

    # A later feature-1 takes the id once the product cycle closed; its
    # first runless checkpoint is partial — the dead run is not in its
    # run set.
    from vsdd.state.cycles import cycle_close, cycle_open

    cycle_close(root, "product-1", version="v1.0.0")
    cycle = cycle_open(root, kind="feature", title="Later",
                       request=winner_request["id"], id="feature-1")
    code, out, _err = _survey_feature(root, key, winner_request["id"], tmp_path)
    data = json.loads(out)
    assert code == 0, data
    assert data["cycle"] == cycle["id"], data
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run",
                               data["run_id"], "--json",
                               key=spp.caller_key(root), tmp=tmp_path)
    checkpoint = json.loads(out)
    assert code == 0, checkpoint
    assert checkpoint["status"] == "partial", checkpoint  # not blocked
    assert checkpoint["decisions"] == [], checkpoint


def test_t9_a_fault_before_cycle_open_leaves_no_dead_named_run(tmp_path, monkeypatch):
    """A fault before ``cycle_open`` returned — path H: exit 1, the ended
    run stops naming the cycle that never opened, and a later feature-1's
    first runless checkpoint answers partial (WR-survey-plan-C2-4)."""
    root = spp.make(tmp_path, with_cycle=False)
    spp.release_baseline(root)

    def broken_open(*args, **kwargs):
        raise RuntimeError("the cycle record is unreachable")

    monkeypatch.setattr("vsdd.state.cycles.cycle_open", broken_open)
    key = spp.caller_key(root)
    code, out, _err = _survey_feature(root, key, "a faulting wish", tmp_path)
    data = json.loads(out)
    assert code == 1, data
    assert "the feature survey could not finish" in data["error"], data
    assert "the cycle record is unreachable" in data["error"], data
    assert data["run_id"] == "", data
    records = list(runs_list(root, workflow="feature"))
    assert len(records) == 1, records
    ended = run_read(root, records[0]["id"])
    assert ended.get("ended", ""), records
    assert ended.get("cycle", "") == "", records  # names no cycle on disk

    # A later feature cycle takes the id; its first runless checkpoint is
    # partial — the dead run joined no run set.
    monkeypatch.undo()
    ident = requests_queued(root)[0]["id"]
    from vsdd.state.cycles import cycle_open

    opened = cycle_open(root, kind="feature", title="Later", request=ident,
                        id="feature-1")
    code, out, _err = _survey_feature(root, key, ident, tmp_path)
    data = json.loads(out)
    assert code == 0, data
    assert data["cycle"] == opened["id"], data
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run",
                               data["run_id"], "--json",
                               key=spp.caller_key(root), tmp=tmp_path)
    checkpoint = json.loads(out)
    assert code == 0, checkpoint
    assert checkpoint["status"] == "partial", checkpoint  # not blocked
    assert checkpoint["decisions"] == [], checkpoint


def test_t9_a_store_fault_of_the_reserve_clear_stays_path_h(tmp_path, monkeypatch):
    """The clear hook's own store fault does not escape path H: the fault
    handler releases the lock, ends the run and appends the clear's fault
    text — never the dispatcher's internal error
    (widen-survey-plan-r3-C1-1)."""
    from vsdd.state.store import StoreCorrupt

    root = spp.make(tmp_path, with_cycle=False)
    spp.release_baseline(root)

    def broken_open(*args, **kwargs):
        raise RuntimeError("the cycle record is unreachable")

    def unreadable(project, run_id):
        raise StoreCorrupt("corrupt", f"{run_path(project, run_id)}: does not parse")

    monkeypatch.setattr("vsdd.state.cycles.cycle_open", broken_open)
    monkeypatch.setattr("vsdd.state.runs.run_read", unreadable)
    key = spp.caller_key(root)
    code, out, _err = _survey_feature(root, key, "a faulting wish", tmp_path)
    data = json.loads(out)
    assert code == 1, data  # path H, not the dispatcher's exit 2
    assert "the feature survey could not finish" in data["error"], data
    assert "the cycle record is unreachable" in data["error"], data
    assert "the reserve could not be cleared" in data["error"], data
    assert "the run record could not be read" in data["error"], data
    assert "does not parse" in data["error"], data
    assert data["run_id"] == "", data
    assert lock_entries(root) == [], data  # released despite the clear's fault
    records = list(runs_list(root, workflow="feature"))
    assert len(records) == 1 and records[0].get("ended", ""), records


def test_t9_a_refused_clear_write_stays_path_h(tmp_path, monkeypatch):
    """The clear's write of the run record is guarded like its read: a
    store fault of that write comes back as text in path H's error, the
    run still ends and the lock is released — the unguarded write_record
    would escape path H (widen-survey-plan-r3-C1-1)."""
    import vsdd.state.store as store_module

    real_write_record = store_module.write_record

    def busy_clear_write(path, obj, **kwargs):
        """Only the clear's write is refused: a run record whose cycle is
        emptied; the release's run_end writes first, cycle still named."""
        if path.name == "run.json" and str(obj.get("cycle", "")) == "":
            raise store_module.StoreRefused("busy", "the run record is held")
        return real_write_record(path, obj, **kwargs)

    def broken_open(*args, **kwargs):
        raise RuntimeError("the cycle record is unreachable")

    monkeypatch.setattr(store_module, "write_record", busy_clear_write)
    monkeypatch.setattr("vsdd.state.cycles.cycle_open", broken_open)
    root = spp.make(tmp_path, with_cycle=False)
    spp.release_baseline(root)
    key = spp.caller_key(root)
    code, out, _err = _survey_feature(root, key, "a faulting wish", tmp_path)
    data = json.loads(out)
    assert code == 1, data  # path H, not the dispatcher's exit 2
    assert "the feature survey could not finish" in data["error"], data
    assert "the cycle record is unreachable" in data["error"], data
    assert "the reserve could not be cleared" in data["error"], data
    assert "the run record could not be written" in data["error"], data
    assert "the run record is held" in data["error"], data
    assert data["run_id"] == "", data
    assert lock_entries(root) == [], data
    records = list(runs_list(root, workflow="feature"))
    assert len(records) == 1 and records[0].get("ended", ""), records


def test_t9_a_lost_race_appends_the_clears_fault_text(tmp_path, monkeypatch):
    """The M2 race branch keeps what ``clear_reserved_cycle`` returns: a
    store fault of the clear's write is appended to the queued answer,
    never silence — the ended run may still name the reserved cycle, but
    the answer says so (widen-survey-plan-r3-C2-1)."""
    import vsdd.state.store as store_module

    real_write_record = store_module.write_record

    def busy_clear_write(path, obj, **kwargs):
        if path.name == "run.json" and str(obj.get("cycle", "")) == "":
            raise store_module.StoreRefused("busy", "the run record is held")
        return real_write_record(path, obj, **kwargs)

    def taken_open(*args, **kwargs):
        raise store_module.StoreRefused("cycle_exists", "the cycle id is taken")

    monkeypatch.setattr(store_module, "write_record", busy_clear_write)
    monkeypatch.setattr("vsdd.state.cycles.cycle_open", taken_open)
    root = spp.make(tmp_path, with_cycle=False)
    spp.release_baseline(root)
    key = spp.caller_key(root)
    code, out, _err = _survey_feature(root, key, "a racing wish", tmp_path)
    data = json.loads(out)
    assert code == 1, data
    assert "queued: CR-" in data["error"], data
    assert "the reserve could not be cleared" in data["error"], data
    assert "the run record could not be written" in data["error"], data
    assert "the run record is held" in data["error"], data
    assert data["run_id"] == "", data
    assert lock_entries(root) == [], data  # the race branch releases the lock
    records = list(runs_list(root, workflow="feature"))
    assert len(records) == 1 and records[0].get("ended", ""), records


def test_t10_a_missing_story_file_stops_naming_the_story(tmp_path):
    """A resumed trivial-route survey whose story file is gone stops with
    the story named, the lock released (WR-survey-plan-C2-3)."""
    root = spp.make(tmp_path, with_cycle=False)
    spp.release_baseline(root)
    key = spp.caller_key(root)
    code, out, _err = _survey_feature(root, key, "a fast wish", tmp_path)
    data = json.loads(out)
    assert code == 0, data
    cycle_id = data["cycle"]
    from vsdd.state.cycles import closure_update, cycle_write, cycle_read

    cycle = cycle_read(root, cycle_id)
    cycle["route"] = "trivial"
    cycle_write(root, cycle)
    story = "S-9.99"
    _story_artifact(root, story, cycle_id)
    closure_update(root, cycle_id, "story", story, lambda record: record.update(
        {"state": "closed", "closed": "2026-11-26T08:00:00Z",
         "delivery": {"merged_sha": "f" * 40}}))
    from vsdd.state.locks import lock_release
    from vsdd.state.runs import run_end

    spp.step_record(root, data["run_id"], "review", workflow="feature", subject="")
    lock_release(root, run=data["run_id"])
    run_end(root, data["run_id"])

    # The story file is gone: the resumed survey names it.
    import shutil

    shutil.rmtree(root / ".factory" / "stories" / "E-1")
    code, out, _err = _survey_feature(root, key, "a fast wish", tmp_path)
    data = json.loads(out)
    assert code == 1, data
    assert "S-9.99" in data["error"], data
    assert "could not be admitted" in data["error"], data
    assert lock_entries(root) == []  # the lock is released
    assert data["run_id"] == ""  # the run is ended, no run_id is named


def test_t10_amend_runs_inside_the_open_cycle_with_the_mark(tmp_path):
    root = spp.make(tmp_path)
    from vsdd.state.decisions import decision_open
    from vsdd.state.requests import request_read

    amendment = _write_amendment_request(root)
    assert request_read(root, amendment)["kind"] == "amendment"
    # The spec-gap decision the amendment came from; settling `amend`
    # itself is survey-story's hunk (note 1), so the record stays open.
    decision_open(root, cycle=CYCLE, kind="spec-gap", subject="delta",
                  packet="# the gaps")
    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(
        root, "survey", "feature", "--amend", "--json", key=key, tmp=tmp_path,
    )
    data = json.loads(out)
    assert code == 0, data
    assert data["cycle"] == CYCLE
    assert data["config"]["frame"]["amendment"] is True
    run = run_read(root, data["run_id"])
    assert run["amendment"] is True  # the mark of P3REQ-08


def _write_amendment_request(root, ident: str = "CR-001") -> str:
    """An amendment request in the store's own file grammar, active in the
    open cycle: what a settled spec-gap amendment wrote."""
    path = root / ".factory" / "requests" / f"{ident}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "---\n"
        f"id: {ident}\n"
        "title: Amend the specification\n"
        "status: active\n"
        "received: 2026-11-25T08:00:00Z\n"
        f"cycle: {CYCLE}\n"
        "amendment: true\n"
        "decision: spec-gap.delta\n"
        "---\n"
        "the gaps the amendment covers\n",
        encoding="utf-8",
    )
    return ident


def test_t10_fast_route_closes_when_every_story_is_merged(tmp_path):
    """D8's fast route: a trivial-route cycle closes when every story
    closure is merged and there is at least one — one of two merged closes
    nothing."""
    root = spp.make(tmp_path, with_cycle=False)
    spp.release_baseline(root)
    key = spp.caller_key(root)
    code, out, _err = _survey_feature(root, key, "a fast wish", tmp_path)
    data = json.loads(out)
    assert code == 0, data
    cycle_id = data["cycle"]
    from vsdd.state.cycles import closure_update, cycle_write, cycle_read

    cycle = cycle_read(root, cycle_id)
    cycle["route"] = "trivial"
    cycle_write(root, cycle)
    run_id = data["run_id"]

    def story(story: str, merged: bool) -> None:
        _story_artifact(root, story, cycle_id)
        closure_update(root, cycle_id, "story", story, lambda record: record.update(
            {"state": "closed", "closed": "2026-11-26T08:00:00Z",
             "delivery": {"merged_sha": "f" * 40 if merged else ""}}))

    story("S-1.01", True)
    story("S-1.02", False)
    # A review record: the first run's checkpoint stores the entry, so the
    # resumed run's runless streak is 1, not 2 (the stuck limit).
    spp.step_record(root, run_id, "review", workflow="feature", subject="")
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_id,
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    checkpoint = json.loads(out)
    assert code == 0, checkpoint
    assert checkpoint["status"] == "partial", checkpoint  # one of two merged
    assert checkpoint["progress"] is False

    # T10, the units leg: a resumed survey of a fast route lists the
    # cycle's story units, admitted to the run; a standard route's
    # survey lists none (WR-survey-plan-12).
    story("S-1.02", True)
    code, out, _err = _survey_feature(root, key, data["config"]["frame"]["request"],
                                      tmp_path)
    resumed = json.loads(out)
    assert code == 0, resumed
    run_id = resumed["run_id"]  # the active request resumes in the cycle
    assert [unit.get("id") for unit in resumed["units"]] == ["S-1.01", "S-1.02"]
    from vsdd.state.runs import run_read

    assert "S-1.01" in (run_read(root, run_id).get("stories") or [])
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_id,
                               "--json", key=spp.caller_key(root), tmp=tmp_path)
    checkpoint = json.loads(out)
    assert checkpoint["status"] == "done", checkpoint  # every story merged
    assert checkpoint["decisions"] == []  # a fast route closes with no decision
    from vsdd.state.cycles import closure_read

    assert (closure_read(root, cycle_id, "feature", "") or {})["state"] == "closed"


def _story_artifact(root, story: str, cycle_id: str) -> None:
    """A real story artifact the admission checks: draft, known kind,
    known criticality (the story_ready template's shape)."""
    rel = root / ".factory" / "stories" / "E-1" / f"{story}.md"
    rel.parent.mkdir(parents=True, exist_ok=True)
    rel.write_text(
        "\n".join(
            [
                "---",
                f"id: {story}",
                "title: Sample story",
                "status: draft",
                f"cycle: {cycle_id}",
                "kind: fix",
                "priority: P1",
                "criticality: medium",
                "contracts: [BC-1.00.001]",
                "demo: false",
                "---",
                "",
                "## Acceptance criteria",
                "",
                "### AC-1 (BC-1.00.001)",
                "",
                "The sample behaves as the contract says.",
                "",
            ]
        )
        + "\n",
        encoding="utf-8",
    )


def test_t10_standard_route_resume_carries_the_mark(tmp_path):
    """P3OPS-08: a standard-route run killed after delta, resumed — the new
    run holds the amendment, so the planners' writes stay unlocked."""
    root = spp.make(tmp_path)
    from vsdd.state.cycles import cycle_write
    from vsdd.state.runs import run_open

    cycle_write(root, dict(cycle_read(root, CYCLE), route="standard"))
    dead = run_open(root, workflow="feature", cycle=CYCLE, session="s", subject="")
    spp.step_record(root, dead["id"], "delta", workflow="feature", subject="",
                    data={"covers": []})

    _write_amendment_request(root)
    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(
        root, "survey", "feature", "--json", key=key, tmp=tmp_path,
    )
    data = json.loads(out)
    assert code == 0, data
    assert run_read(root, data["run_id"])["amendment"] is True
    assert data["config"]["frame"]["amendment"] is True
    assert data["units"] == []  # a standard route lists no units (T10)

@pytest.fixture(autouse=True)
def plan_review_ok_local(monkeypatch):
    """Module-local twin of survey_plan_project.plan_review_ok
    (WR-survey-build-4): the close is the verdict's; these tests stand the
    plan/spec/feature review verdict in converged so the close mechanics are
    what each test exercises. "scenarios" keeps the real verdict (RS P9 b)."""

    import vsdd.state as state_pkg
    from vsdd.state import verdicts as _verdicts

    real = _verdicts.verdict
    converged = {"outcome": "converged", "reason": "clean", "head": "h0",
                 "blocking": [], "advisory": [], "deferred": [],
                 "dismissed": [], "coverage_missing": []}

    def fake(project, subject, workflow="story", **_waivers):
        if workflow in ("plan", "spec", "ingest", "feature") and subject != "scenarios":
            return dict(converged, subject=subject)
        return real(project, subject, workflow=workflow)

    _verdicts.verdict = fake
    yield
    _verdicts.verdict = real
    # ORCH-263: a read of ``vsdd.state.verdict`` while the fake stood
    # materialized the flat name from the module; the fake is lifted here, so
    # the cached flat name goes with it and the next read in this process
    # resolves the real function again — nothing of the fake outlives the
    # test on the package.
    state_pkg.__dict__.pop("verdict", None)

