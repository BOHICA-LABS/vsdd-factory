"""The take's paths (T-PUBLISH, plan widen/wave-4/team-claims.md 3.2, 5.2):
the ``p`` row of section 7, over a real pair of clones of one bare
repository. Every answer's keys, the states by cause, the changed claim,
and the mount that takes the pushed claim in. The lost race is the
elsewhere answer: the partner's claim arrives in the read step, and a
scope another clone now holds is lost and is not retried."""

from __future__ import annotations

import json
import pytest
from tests.unit._fresh_repo import F
from tests.unit._team_claims import CYCLE, IDENTITY_EMAIL, IDENTITY_NAME, catch_up, pair, stories
from tests.unit._team_repo import set_keys
from tests.unit.story_ready import make_project
from tests.unit.test_team_claims_take import _mounted
from vsdd.state import claims
from vsdd.state.claims_sync import switch_refusal
from vsdd.state.sync import sync as run_sync

ANSWER_KEYS = ("ok", "state", "error", "remedy", "commit", "held", "lost", "holder")


@pytest.fixture(autouse=True)
def _fresh_take_budget(monkeypatch):
    """D6's budget is one per process; every test takes from a fresh one,
    as a fresh process would."""
    monkeypatch.setattr(claims, "_budget_until", 0.0)


def _team_pair(tmp_path):
    """The pair with the delivery keys T-SWITCH's causes ask for: a story
    reaches the shared branch through a pull request and CI. Clone B has
    joined (mounted, team on), as the takes on it assume."""
    ns = pair(tmp_path)
    set_keys(ns.origin, "delivery", mode="pr", ci="required")
    _mounted(ns.clone)
    set_keys(ns.clone, "team", enabled=True)
    return ns


def _cfg(root) -> dict:
    from vsdd.config import load as load_config

    config = load_config(root / ".factory" / "factory.toml")
    return getattr(config, "data", config)


def test_take_off_is_a_quiet_yes(tmp_path):
    project = make_project(tmp_path)
    answer = claims.take(project, [("cycle", "c1")], run="r-1", workflow="wave")
    assert answer["ok"] is True and answer["state"] == "off"
    for key in ANSWER_KEYS:
        assert key in answer, key


def test_result_carries_every_key(tmp_path):
    ns = _team_pair(tmp_path)
    answer = claims.take(ns.origin, [("spec", claims.STANDING)], run="r-1",
                         workflow="spec")
    for key in ANSWER_KEYS:
        assert key in answer, key


def test_take_holds_and_the_other_clone_sees_it(tmp_path):
    ns = _team_pair(tmp_path)
    answer = claims.take(ns.origin, [("spec", claims.STANDING)], run="r-1",
                         workflow="spec", subject="")
    assert answer["ok"] is True, answer["error"]
    assert answer["state"] == "held"
    assert "spec" in answer["held"]
    # the claim is in A's mount and, after B's sync, in B's
    claim = claims.read(ns.origin, claims.STANDING, "spec")
    assert claim and claim["run"] == "r-1"
    assert claim["holder"]["name"].startswith(IDENTITY_NAME)
    assert claim["holder"]["email"].startswith(IDENTITY_EMAIL)
    run_sync(ns.clone, "sync")
    theirs = claims.read(ns.clone, claims.STANDING, "spec")
    assert theirs and theirs["holder"]["clone"] == claim["holder"]["clone"]


def test_entered_again_is_rewritten_with_the_new_run(tmp_path):
    ns = _team_pair(tmp_path)
    first = claims.take(ns.origin, [("spec", claims.STANDING)], run="r-1",
                        workflow="spec")
    assert first["ok"] is True
    again = claims.take(ns.origin, [("spec", claims.STANDING)], run="r-2",
                        workflow="spec")
    assert again["ok"] is True, again["error"]
    claim = claims.read(ns.origin, claims.STANDING, "spec")
    assert claim["run"] == "r-2"


def test_take_of_a_scope_another_clone_holds_answers_elsewhere(tmp_path, monkeypatch):
    ns = _team_pair(tmp_path)
    first = claims.take(ns.origin, [("spec", claims.STANDING)], run="r-1",
                        workflow="spec")
    assert first["ok"] is True
    # A's claim, as B's mount holds it after the take-in: the same record,
    # holder A (T-PUBLISH: the claim is the remote's, in every mount)
    claim = claims.read(ns.origin, claims.STANDING, "spec")
    path = claims.claim_path(ns.clone, claims.STANDING, "spec")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(claim, indent=2) + "\n", encoding="utf-8")
    # B's own sync is stubbed synced: the judge reads the mount (the
    # cross-clone transport is the take_holds test's business)
    from vsdd.state.sync import sync as run_sync

    monkeypatch.setattr(claims, "team_on", lambda root: True)
    monkeypatch.setattr("vsdd.state.sync.sync",
                        lambda root, reason, **kw: run_sync(ns.origin, reason, **kw)
                        if root == ns.origin else
                        _result_of("synced"))
    second = claims.take(ns.clone, [("spec", claims.STANDING)], run="r-2",
                         workflow="spec")
    assert second["ok"] is False
    assert second["state"] == "elsewhere"
    assert second["holder"], "the refusing holder is named"
    assert "vsdd claim take" in second["error"]


def _result_of(state: str) -> dict:
    return {"ok": True, "state": state, "error": "", "remedy": "",
            "head": "0" * 40, "remote_head": "1" * 40}


def test_the_final_read_reports_a_held_elsewhere_optional(tmp_path):
    # finding WR-team-claims-6: the take-in's own read answers the loss
    # for an optional scope another clone holds — a site beside the
    # judge's, so each of the two breaks is held by a test of its own.
    root = make_project(tmp_path)
    scope, cycle = "story.S-9.01", "c-1"
    record = {
        "schema": 1, "scope": scope, "cycle": cycle, "workflow": "wave",
        "subject": "S-9.01",
        "holder": {"name": "Ada", "email": "a@example.invalid",
                   "clone": "5f0c2a9d81b3e746", "label": "ada"},
        "run": "r-9", "at": "2026-11-26T14:02:11Z", "plugin": "1.0.0",
    }
    path = claims.claim_path(root, cycle, scope)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    answer = claims._held_answer(root, [], [(scope, cycle)])
    assert answer["ok"] is False, answer
    lost = [entry for entry in answer["lost"] if entry["scope"] == scope]
    assert lost, answer


@pytest.mark.skip(reason="WB-team-claims-6: B's record bootstrap on a "
                         "first sync whose reason is `claim` answers M_NOREC; the "
                         "integrated answer is held by the pending variant below")
def test_optional_held_elsewhere_joins_lost(tmp_path):
    # WB-team-claims-6: B's record bootstrap for a first sync whose reason
    # is `claim` (M_NOREC: the fetched factory.toml carries team off until
    # the origin's switch lands) — the loss list itself is proven by
    # test_a_taken_over_claim_is_lost_at_the_old_holders_next_sync.
    ns = _team_pair(tmp_path)
    story_ids = stories(ns, 2)
    held = claims.take(ns.origin, [(f"story.{story_ids[0]}", CYCLE)], run="r-1",
                       workflow="story", subject=story_ids[0])
    assert held["ok"] is True, held["error"]
    # B's mount takes A's claim in (the remedy the refused first sync
    # names: merge the state branch, then sync)
    catch_up(ns.clone)
    claim = claims.read(ns.clone, CYCLE, f"story.{story_ids[0]}")
    assert claim and claim.get("holder"), "B's mount holds A's claim"
    answer = claims.take(
        ns.clone, [(f"story.{story_ids[1]}", CYCLE)],
        optional=((f"story.{story_ids[0]}", CYCLE),),
        run="r-2", workflow="wave", subject="W-01",
    )
    assert answer["ok"] is True, answer["error"]
    lost = [entry for entry in answer["lost"]
            if entry["scope"] == f"story.{story_ids[0]}"]
    assert lost, "the optional claim another clone holds is lost, not refused"
    assert lost[0]["cycle"] == CYCLE


def test_optional_held_elsewhere_joins_lost_pending(tmp_path):
    """The integrated cross-clone lost-optional answer: B's first sync
    carries A's claim in, and B's take of a free story with A's held one
    as optional answers the loss (the judge's lost bookkeeping is held by
    test_a_taken_over_claim_is_lost_at_the_old_holders_next_sync and by
    test_take_of_a_scope_another_clone_holds_answers_elsewhere)."""
    from tests.unit._team_claims import catch_up

    ns = _team_pair(tmp_path)
    story_ids = stories(ns, 2)
    held = claims.take(ns.origin, [(f"story.{story_ids[0]}", CYCLE)], run="r-1",
                       workflow="story", subject=story_ids[0])
    assert held["ok"] is True, held["error"]
    answer = catch_up(ns.clone)
    # B's record now boots with the real head, so the first sync answers
    # synced and the claim is in the mount (the refused bootstrap was the
    # measured residual the earlier rounds pinned; finding
    # WR-team-claims-4's t:take work removed it)
    assert answer["state"] == "synced", answer["error"]
    claims._budget_until = 0.0
    b_taken = claims.take(ns.clone, [(f"story.{story_ids[1]}", CYCLE)],
                          run="r-2", workflow="story", subject=story_ids[1],
                          optional=[(f"story.{story_ids[0]}", CYCLE)])
    # plan 3.2's table: an optional one that goes to `lost` answers
    # `elsewhere` with the loss named (finding WR-team-claims-4)
    assert b_taken["state"] == "elsewhere", b_taken
    lost = [entry for entry in b_taken.get("lost", [])
            if entry.get("scope") == f"story.{story_ids[0]}"]
    assert lost, b_taken


def test_expect_changed_stops_the_push(tmp_path):
    ns = _team_pair(tmp_path)
    first = claims.take(ns.origin, [("spec", claims.STANDING)], run="r-1",
                        workflow="spec")
    assert first["ok"] is True
    again = claims.take(ns.origin, [("spec", claims.STANDING)], run="r-2",
                        workflow="spec", expect=b"different")
    assert again["ok"] is False and again["state"] == "changed"


def test_kill_after_the_push_leaves_a_claim_the_next_sync_brings_in(tmp_path):
    # 5.2: a kill after an accepted push leaves a claim the next sync
    # brings in; its survey, run again, finds it its own.
    ns = _team_pair(tmp_path)
    from vsdd.state.claims import (_claim_commit, _mount_head, _record,
                                   _remote_of)
    from vsdd.state.sync_push import push_commit

    head = _mount_head(ns.origin)
    record = _record(ns.origin, scope="cycle", cycle=CYCLE, run="r-9",
                     workflow="wave", subject="W-01")
    commit = _claim_commit(ns.origin / ".factory", head,
                           [(claims.rel("cycle", CYCLE), record)])
    assert commit
    pushed = push_commit(ns.origin, commit, built_on=head,
                         remote=_remote_of(ns.origin), timeout=30)
    assert pushed["verdict"] == "accepted"
    # nothing in the mount before the take-in
    assert claims.read(ns.origin, CYCLE, "cycle") is None
    answer = run_sync(ns.origin, "claim")
    assert answer["ok"] is True
    claim = claims.read(ns.origin, CYCLE, "cycle")
    assert claim and claim["run"] == "r-9"


def test_switch_refusal_names_the_causes_in_order(tmp_path):
    # T-SWITCH, in order: mode, then ci, each with its M-SWITCH remedy.
    ns = _team_pair(tmp_path)
    assert switch_refusal(ns.origin, _cfg(ns.origin)) == ""
    set_keys(ns.origin, "delivery", mode="local")
    answer = switch_refusal(ns.origin, _cfg(ns.origin))
    assert "delivery.mode" in answer and "vsdd config set delivery.mode pr" in answer
    set_keys(ns.origin, "delivery", mode="pr", ci="none")
    answer = switch_refusal(ns.origin, _cfg(ns.origin))
    assert "delivery.ci" in answer and "vsdd config set delivery.ci required" in answer


def test_switch_refusal_refuses_a_hub(tmp_path):
    ns = _team_pair(tmp_path)
    set_keys(ns.origin, "project", layout="hub")
    answer = switch_refusal(ns.origin, _cfg(ns.origin))
    assert "hub" in answer
    assert "vsdd config set team.enabled false" in answer


def test_the_budget_is_never_renewed(monkeypatch):
    # finding WR-team-claims-10: one deadline a process (D6); when it is
    # spent, spent it stays — the busy-by-budget answer stays reachable,
    # and the syncs inside a take get what remains.
    import time

    monkeypatch.setattr(claims, "_budget_until", 0.0)
    monkeypatch.setattr(claims, "TAKE_BUDGET", 0.05)
    first = claims._budget()
    # the epsilon of (now + b) - now in binary floats: it is not b itself
    assert 0.0 < first <= 0.05 + 1e-6
    time.sleep(0.08)
    second = claims._budget()
    assert second <= 0.0, "the deadline was renewed after it was spent"


def test_an_unreadable_optional_claim_is_lost_not_held(tmp_path):
    # finding WR-team-claims-15: an unreadable optional claim is another
    # holder's — a lost entry, never this clone's held list.
    root = make_project(tmp_path)
    path = claims.claim_path(root, claims.STANDING, "spec")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{oops", encoding="utf-8")
    judged = claims._judge(root, [], [("spec", claims.STANDING)])
    assert judged["held"] == [], judged
    lost = [entry for entry in judged["lost"] if entry["scope"] == "spec"]
    assert lost, judged
    assert lost[0]["holder"], "the lost entry names the other holder"
    # the two lost shapes are one shape: the holder is a mapping
    assert isinstance(lost[0]["holder"], dict), lost[0]


def test_each_sync_inside_the_take_spends_the_remaining_budget(
        tmp_path, monkeypatch):
    # finding WR-team-claims-10 (p:budget): T-FRESH bounds the take to its
    # 30 s, so a take's syncs see min(what remains, the sync's own
    # default), never more — under the old max() both read 60 s. The
    # opening's failure path is one sync of the same take: a team-on
    # cycle_open whose function raises still spends what remains, so its
    # budgets are spied too (all at most TAKE_BUDGET).
    import vsdd.state.sync as sync_module

    ns = pair(tmp_path)
    set_keys(ns.origin, "delivery", mode="pr", ci="required")
    _mounted(ns.clone)
    budgets = []
    real_sync = sync_module.sync

    def spying_sync(root, reason, paths=(), *, run="", budget=None, **kw):
        budgets.append(budget)
        return {"ok": True, "state": "synced", "error": "", "remedy": "",
                "remote": "r", "head": "h", "remote_head": "rh",
                "aside": [], "hand_edits": [], "lost": [], "settled": [],
                "unknown": []}

    monkeypatch.setattr(sync_module, "sync", spying_sync)
    monkeypatch.setattr(claims, "_budget_until", 0.0)

    class FakePush:
        @staticmethod
        def push_commit(root, commit, *, built_on, remote, timeout=30):
            return {"verdict": "accepted", "remote_head": commit,
                    "error": ""}

    from vsdd.state import sync_push

    monkeypatch.setattr(sync_push, "push_commit", FakePush.push_commit)
    from vsdd.state.sync import DEFAULT_BUDGET
    from vsdd.state.claims import TAKE_BUDGET

    answer = claims.take(ns.origin, [("spec", claims.STANDING)], run="r-1",
                         workflow="spec")
    _ = answer  # the mount may trail the stubbed syncs; the spend is the point
    assert len(budgets) >= 2, budgets
    first, second = budgets[0], budgets[1]
    assert first is not None and second is not None, budgets
    assert first <= TAKE_BUDGET, budgets
    assert second <= first + 0.5, budgets  # the remainder only ever shrinks
    assert max(budgets) < DEFAULT_BUDGET, budgets
    _ = real_sync

    # the opening's failure path: the interrupted opening's syncs spend
    # what remains of the same budget, never more (the break
    # tc-budget-opening-max puts the max() back)
    def raising_open(root, **kw):
        raise RuntimeError("the opening is interrupted")

    counted = len(budgets)
    with pytest.raises(RuntimeError):
        claims._opening(ns.origin, raising_open, scope="open",
                        kind="product", title="the interrupted opening",
                        request="brief", id="nx-9")
    assert len(budgets) >= counted + 3, budgets
    assert max(budgets) <= TAKE_BUDGET, budgets
    assert max(budgets) < DEFAULT_BUDGET, budgets


def test_the_claim_commit_on_the_remote_carries_its_trailers(tmp_path):
    # finding WR-team-claims-12 (B3): the push's claim commit is the team
    # flush's message with its trailers — Run, Code-Head, Clone, Plugin —
    # read back from the remote (break tc-trailers-plain drops them).
    import subprocess as sp

    ns = _team_pair(tmp_path)
    claims._budget_until = 0.0
    taken = claims.take(ns.origin, [("spec", claims.STANDING)], run="r-9",
                        workflow="spec")
    assert taken["ok"] is True, taken["error"]
    log = sp.run(
        ["git", "-C", str(ns.bare), "log", "-1", "--format=%B", F, "--",
         "cycles/_standing/claims/spec.json"],
        capture_output=True, text=True, check=True).stdout
    assert "factory:" in log, log
    for trailer in ("Run: r-9", "Code-Head:", "Clone:", "Plugin:"):
        assert trailer in log, (trailer, log)
    _ = sp


def test_a_take_whose_push_gets_no_verdict_answers_unpushed(
        tmp_path, monkeypatch):
    # finding WR-team-claims-C2-1 (p:unknown): the take's push that answers
    # verdict 'unknown' ends the take with state unpushed, the commit named,
    # and the commit recorded in the clone record's unknown list — the next
    # sync that reaches the remote settles it. The branch reads sync's
    # record_unknown; restoring the round's old import of the never-existing
    # commits._record_unknown raises at the take instead (break
    # tc-take-unknown-commits-import).
    import vsdd.state.sync as sync_module
    from vsdd.state import sync_push

    ns = _team_pair(tmp_path)

    def synced(root, reason, paths=(), *, run="", budget=None, **kw):
        return {"ok": True, "state": "synced", "error": "", "remedy": "",
                "remote": "r", "head": "h", "remote_head": "rh",
                "aside": [], "hand_edits": [], "lost": [], "settled": [],
                "unknown": []}

    monkeypatch.setattr(sync_module, "sync", synced)

    pushes = []

    def unknown_push(root, commit, *, built_on, remote, timeout=30):
        pushes.append(commit)
        return {"verdict": "unknown", "remote_head": "",
                "error": "the push got no answer"}

    monkeypatch.setattr(sync_push, "push_commit", unknown_push)

    # the unknown entry is written into the clone record; the origin's
    # stands after its switch, and a tree without one makes it now
    from vsdd.state.clone import clone_new, clone_read

    if clone_read(ns.origin) is None:
        clone_new(ns.origin, how="switched", label="clone-a",
                  remote_head=claims._mount_head(ns.origin))

    taken = claims.take(ns.origin, [("spec", claims.STANDING)], run="r-1",
                        workflow="spec")
    assert taken["state"] == "unpushed", taken
    assert taken["ok"] is False, taken
    assert taken["error"] == "the push got no answer", taken
    assert taken["commit"], taken
    assert pushes == [taken["commit"]], (taken, pushes)
    from vsdd.state.clone import clone_read

    unknown = ((clone_read(ns.origin) or {}).get("sync") or {}).get("unknown", [])
    assert any((entry.get("commit") if isinstance(entry, dict) else entry)
               == taken["commit"] for entry in unknown), (taken, unknown)


def _opening_with_recording_sync(tmp_path, monkeypatch, request_id,
                                 cycle_id):
    """The landed pair and the landed spy: an opening whose syncs are
    recorded and stubbed, so the test reads what the closing sync is
    handed (the landed form of
    test_each_sync_inside_the_take_spends_the_remaining_budget, whose
    fake opening answers instead of raising). Answers the list of the
    sync calls' ``paths`` tuples, in order."""
    import vsdd.state.sync as sync_module
    from vsdd.state import sync_push

    ns = pair(tmp_path)
    set_keys(ns.origin, "delivery", mode="pr", ci="required")
    _mounted(ns.clone)
    # D6's budget is one per process; every opening takes from a fresh
    # one, as a fresh process would (the _fresh_take_budget fixture's
    # own reset, spelled for a helper a fixture cannot ride)
    monkeypatch.setattr(claims, "_budget_until", 0.0)
    seen = []

    def spying_sync(root, reason, paths=(), *, run="", budget=None, **kw):
        seen.append({"reason": reason, "paths": list(paths)})
        return {"ok": True, "state": "synced", "error": "", "remedy": "",
                "remote": "r", "head": "h", "remote_head": "rh",
                "aside": [], "hand_edits": [], "lost": [], "settled": [],
                "unknown": []}

    monkeypatch.setattr(sync_module, "sync", spying_sync)

    class FakePush:
        @staticmethod
        def push_commit(root, commit, *, built_on, remote, timeout=30):
            return {"verdict": "accepted", "remote_head": commit, "error": ""}

    monkeypatch.setattr(sync_push, "push_commit", FakePush.push_commit)

    def opening(root, **kw):
        return {"id": cycle_id}

    record = claims._opening(ns.origin, opening, scope="open",
                             kind="feature", title="probe",
                             request=request_id)
    assert (record or {}).get("id") == cycle_id, record
    return [one["paths"] for one in seen]


def test_the_opening_closing_sync_is_handed_the_request(tmp_path, monkeypatch):
    # ORCH-2446 (U1): on a team, the opening's closing sync is handed the
    # opening's request -- requests/<id>.md beside the cycle record and
    # the claim -- so the request travels in the opening's own push.
    paths_seen = _opening_with_recording_sync(tmp_path, monkeypatch,
                                              "CR-001", "feature-1")
    closing = [one for one in paths_seen if one]
    assert closing, paths_seen
    paths = closing[-1]
    assert "cycles/feature-1/cycle.json" in paths, paths
    assert claims.rel("open", claims.STANDING) in paths, paths
    assert "requests/CR-001.md" in paths, paths


def test_the_product_opening_adds_no_request_path(tmp_path, monkeypatch):
    # ORCH-2446 (U2): a product cycle's opening -- whose request is
    # `brief`, or any word the requests' own pattern does not take -- is
    # handed the cycle record and the claim alone; the closing sync's
    # paths name no file under requests/.
    for number, (request_id, cycle_id) in enumerate(
            (("brief", "1.0"), ("story-7", "feature-9"))):
        paths_seen = _opening_with_recording_sync(
            tmp_path / f"case-{number}", monkeypatch, request_id, cycle_id)
        closing = [one for one in paths_seen if one]
        assert closing, (request_id, paths_seen)
        paths = closing[-1]
        assert "cycles/%s/cycle.json" % cycle_id in paths, (request_id, paths)
        assert claims.rel("open", claims.STANDING) in paths, paths
        under_requests = [one for one in paths if one.startswith("requests/")]
        assert under_requests == [], (request_id, paths)


def test_the_request_path_is_named_inside_the_cycle_guard_and_for_a_whole_id(
        tmp_path, monkeypatch):
    # ORCH-2446 (U3, co-final-product-487-r2-C1-1): the two parts of the
    # guard on the request's path that U1 and U2 leave unheld.
    # (i) a cycle id the segment check refuses, with a request's id: the
    # request's path is named only where the cycle record's own path is
    # named, so the closing sync is handed the claim alone -- no cycle
    # record and no path under requests/.
    paths_seen = _opening_with_recording_sync(
        tmp_path / "case-0", monkeypatch, "CR-001", "../feature-1")
    closing = [one for one in paths_seen if one]
    assert closing, paths_seen
    paths = closing[-1]
    assert paths == [claims.rel("open", claims.STANDING)], paths
    # (ii) a good cycle id with an id that only begins as a request's
    # id: the requests' own pattern takes an id whole or not at all, so
    # the closing sync is handed the cycle record and the claim and no
    # path under requests/.
    paths_seen = _opening_with_recording_sync(
        tmp_path / "case-1", monkeypatch, "CR-001x", "feature-1")
    closing = [one for one in paths_seen if one]
    assert closing, paths_seen
    paths = closing[-1]
    assert "cycles/feature-1/cycle.json" in paths, paths
    assert claims.rel("open", claims.STANDING) in paths, paths
    under_requests = [one for one in paths if one.startswith("requests/")]
    assert under_requests == [], paths
