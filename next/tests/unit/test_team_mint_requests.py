"""The change-request site (plan widen/wave-5/team-mint.md 7, the ``q``
row): the race, the callers, the settlement owed at the reconcile, the
lost answer, the refusals and the odd input."""

from __future__ import annotations

import pytest

from tests.unit.test_team_mint_sites import git, run_vsdd

pytest_plugins = ["tests.unit.team_mint_fixtures"]


def _sync_all(ns):
    from vsdd.state.sync import sync as run_sync

    for tree in (ns.origin, ns.clone):
        assert run_sync(tree, "sync")["state"] == "synced"


def test_q_request_race(mint_pair):
    """Ordinary use 3: a new request text on A and B; two ids, no path
    added twice; both files reach both clones."""
    from vsdd.config import load as load_config
    from vsdd.state import requests as requests_store

    ns = mint_pair
    config = load_config(ns.origin / ".factory" / "factory.toml")
    first = requests_store.request_new(ns.origin, title="Feature: fold",
                                       body="Fold it.\n")
    assert first["id"] == "CR-001" and first["status"] == "queued"
    second = requests_store.request_new(ns.clone, title="Feature: fold again",
                                        body="Again.\n")
    assert second["id"] == "CR-002", second
    _sync_all(ns)
    for tree in (ns.origin, ns.clone):
        for record in (first, second):
            assert (tree / record["rel"]).exists(), record
    _ = config


def test_q_callers(mint_pair, monkeypatch):
    """Ordinary use 3: the maintenance request of ``new-fix --maintain``
    through ``delivery.newfix._maintain_cycle``, its refused mint answered
    with an error line, never a traceback (WR-team-mint-5). The importer's
    ``_guarded`` and the feature survey's stages thread a refused mint as
    they thread ``over_cap`` — nothing of theirs catches it, and the survey
    runner answers any exception exit 1 with its text; that threading is
    read, not asserted here."""
    from vsdd.delivery import newfix

    ns = mint_pair
    root = ns.origin
    # a refused mint answers an error line, never a traceback out of the
    # command (WR-team-mint-5); no open maintenance cycle yet, so the
    # request is the call's own
    from vsdd.state import minting

    def refused_mint(*a, **k):
        return {"ok": False, "state": "refused", "id": "", "path": "",
                "commit": "", "error": "the remote is away",
                "remedy": "vsdd sync"}

    monkeypatch.setattr(minting, "mint", refused_mint)
    new_cycle, error = newfix._maintain_cycle(root, "r-refused")
    assert new_cycle == "" and error, (new_cycle, error)
    assert "no id was taken" in error, error
    monkeypatch.undo()
    # the cycle's opening below takes a claim in this process, and the
    # take's deadline is one a process (ORCH-159): it starts anew here,
    # whatever an earlier test file left of it (ORCH-824)
    from vsdd.state import claims

    monkeypatch.setattr(claims, "_budget_until", 0.0)
    cycle_id, error = newfix._maintain_cycle(root, "r-maintain")
    assert error == "", cycle_id
    assert cycle_id, cycle_id
    found = None
    from vsdd.state import requests as requests_store

    for record in requests_store.requests_list(root):
        if record["title"] == "Maintenance fixes of run r-maintain":
            found = record
    assert found is not None and found["kind"] == "change", found
    # the second call joins the open cycle, no second request
    again, error = newfix._maintain_cycle(root, "r-maintain")
    assert error == "" and again == cycle_id
    titles = [one["title"] for one in requests_store.requests_list(root)]
    assert titles.count("Maintenance fixes of run r-maintain") == 1


def test_q_spike_request_done_in_one_pass(mint_pair, monkeypatch):
    """D10 over what the mint just wrote (WR-team-mint-9): a spike request
    minted by the reconcile whose spike already holds a verdict is marked
    ``done`` by the same reconcile, not at the next one."""
    from vsdd.state import requests as requests_store
    from vsdd.state.store import write_record

    ns = mint_pair
    root = ns.origin
    record = {
        "schema": 1, "id": "blocked.S-1.02", "kind": "blocked",
        "status": "approved", "cycle": "c-1", "choice": "open-spike",
        "values": {"name": "look-into"}, "note": "needs a spike",
        "opened": "2026-12-01T00:00:00Z", "settled": "2026-12-02T00:00:00Z",
        "settled_by": "session", "settled_by_session": "sess",
        "digest": "b" * 64,
    }
    path = root / ".factory" / "cycles" / "c-1" / "decisions" / "blocked.S-1.02.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    write_record(path, record, cap=8000, schema="decision-record")
    # the spike's verdict stands before the request does: the ledger says so
    monkeypatch.setattr(requests_store, "spike_release_due", lambda *a, **k: True)
    changed = requests_store.requests_reconcile(root, "c-1")
    assert "CR-001" in changed, changed
    minted = requests_store.request_read(root, "CR-001")
    assert minted["decision"] == "blocked.S-1.02", minted
    assert minted["status"] == "done", minted


def test_q_settlement(mint_pair, monkeypatch):
    """Ordinary use 4: a settled decision owes no request at the settle
    (``settle_decision`` mints nothing on a team clone); the reconcile
    mints it once; a second reconcile finds it standing."""
    from vsdd.state import minting, requests as requests_store
    from vsdd.state.store import write_record

    ns = mint_pair
    root = ns.origin
    record = {
        "schema": 1, "id": "spec-gap.S-1.01", "kind": "spec-gap",
        "status": "approved", "cycle": "c-1", "choice": "amend",
        "values": {}, "note": "the scenario misses a case",
        "opened": "2026-12-01T00:00:00Z", "settled": "2026-12-02T00:00:00Z",
        "settled_by": "session", "settled_by_session": "sess",
        "digest": "a" * 64,
    }
    path = root / ".factory" / "cycles" / "c-1" / "decisions" / "spec-gap.S-1.01.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    write_record(path, record, cap=8000, schema="decision-record")
    # the decision travels to B before either clone mints: B's mount stays
    # one push behind A's request for the race leg below
    from tests.unit._team_claims import catch_up
    from tests.unit.test_team_mint_sites import git as _git

    _git(root / ".factory", "add",
         "cycles/c-1/decisions/spec-gap.S-1.01.json")
    _git(root / ".factory", "-c", "user.name=A",
         "-c", "user.email=a@example.invalid",
         "commit", "-qm", "the settle, published")
    from vsdd.state.sync import sync as run_sync

    answer = run_sync(root, "claim")
    assert answer["state"] == "synced", answer
    catch_up(ns.clone)

    calls = []
    real_mint = minting.mint

    def spying_mint(*a, **k):
        calls.append(1)
        return real_mint(*a, **k)

    monkeypatch.setattr(minting, "mint", spying_mint)
    # the settle's own second half: on a team clone it mints nothing
    wanted = requests_store.settlement_wants("spec-gap", "amend", {})
    assert wanted == "amendment"
    assert requests_store.settlement_sync(root, "c-1", record) is None
    assert not (root / ".factory" / "requests" / "CR-001.md").exists()
    # the reconcile, which every story survey and every close calls, mints
    made = requests_store.requests_reconcile(root, "c-1")
    assert made == ["CR-001"], made
    minted = requests_store.request_read(root, "CR-001")
    assert minted["decision"] == "spec-gap.S-1.01", minted
    assert minted["received"] == "2026-12-02T00:00:00Z", minted
    assert minted["amendment"] is True and minted["cycle"] == "c-1", minted
    assert calls, "the reconcile, not the settle, mints"
    calls.clear()
    again = requests_store.requests_reconcile(root, "c-1")
    assert "CR-001" not in again, again
    assert calls == [], "a request of that decision and stamp stands"
    # B reconciles the same settled decision with a mount that predates
    # A's request: the mint's own sync brings A's request in, the render
    # finds the mint needless, and B answers A's id
    made_b = requests_store.requests_reconcile(ns.clone, "c-1")
    assert made_b == [], "B made nothing: A's request is the answer"
    standing = requests_store.requests_list(ns.clone, cycle="c-1")
    assert [(one["id"], one["decision"]) for one in standing] == \
        [("CR-001", "spec-gap.S-1.01")], standing
    assert not (ns.clone / ".factory" / "requests" / "CR-002.md").exists(), \
        "one request a decision and stamp"


def test_q_owed_by_hand(mint_pair):
    """``owed``: settled and published, wanted, none standing: owed;
    unpublished reads open and is not; a choice that wants none is not."""
    from vsdd.state import requests as requests_store
    from vsdd.state.store import write_record

    ns = mint_pair
    root = ns.origin

    def plant(ident, status="approved", choice="amend", kind="spec-gap"):
        record = {
            "schema": 1, "id": ident, "kind": kind, "status": status,
            "cycle": "c-1", "choice": choice, "values": {},
            "note": "n", "opened": "2026-12-01T00:00:00Z",
            "settled": "2026-12-02T00:00:00Z", "digest": "a" * 64,
        }
        path = (root / ".factory" / "cycles" / "c-1" / "decisions"
                / f"{ident}.json")
        path.parent.mkdir(parents=True, exist_ok=True)
        write_record(path, record, cap=8000, schema="decision-record")

    plant("spec-gap.A")
    owed = requests_store.owed(root, "c-1")
    assert [one["id"] for one in owed] == ["spec-gap.A"], owed
    # a decision the doors read open (not settled) owes nothing
    plant("spec-gap.B", status="open")
    owed = requests_store.owed(root, "c-1")
    assert [one["id"] for one in owed] == ["spec-gap.A"], owed
    # a choice that wants no request
    plant("spec-gap.C", choice="withdraw")
    owed = requests_store.owed(root, "c-1")
    assert [one["id"] for one in owed] == ["spec-gap.A"], owed
    # the reconcile mints the owed request; a request of that decision and
    # stamp then stands: not owed
    made = requests_store.requests_reconcile(root, "c-1")
    assert made == ["CR-001"], made
    minted = requests_store.request_read(root, "CR-001")
    assert minted["decision"] == "spec-gap.A" and minted["amendment"] is True
    owed = requests_store.owed(root, "c-1")
    assert owed == [], owed


def test_q_lost(mint_pair, monkeypatch):
    """Ordinary use 7: the push's answer is lost at the request site; the
    command again returns the same id."""
    from vsdd.state import requests as requests_store
    from vsdd.state import sync_push

    ns = mint_pair
    real_push = sync_push.push_commit

    def pushing_then_unknown(inner_root, commit, *, built_on, remote, timeout):
        done = real_push(inner_root, commit, built_on=built_on, remote=remote,
                         timeout=timeout)
        if done["verdict"] == "accepted":
            return {"verdict": "unknown", "remote_head": done["remote_head"],
                    "error": "the answer was lost"}
        return done

    monkeypatch.setattr(sync_push, "push_commit", pushing_then_unknown)
    with pytest.raises(requests_store.StoreRefused) as raised:
        requests_store.request_new(ns.origin, title="Lost request",
                                   body="b\n")
    assert raised.value.code == "not_minted", raised.value
    assert "no id was taken (unpushed)" in str(raised.value), raised.value
    monkeypatch.undo()
    again = requests_store.request_new(ns.origin, title="Lost request",
                                       body="b\n")
    assert again["id"] == "CR-001" and again["status"] == "queued", again
    _sync_all(ns)
    assert (ns.clone / again["rel"]).exists()


def test_q_refused(mint_pair):
    """Ordinary use R at the request site: offline, ``not_minted`` with
    M-MINT and nothing in the mount; the remedy, then the command."""
    from vsdd.state import requests as requests_store

    ns = mint_pair
    root = ns.origin
    instead_of = f"url.{ns.bare}.insteadOf"
    held = git(root / ".factory", "config", "--get", instead_of)
    git(root / ".factory", "config", "--unset", instead_of)
    try:
        with pytest.raises(requests_store.StoreRefused) as raised:
            requests_store.request_new(root, title="Offline request",
                                       body="b\n")
        assert raised.value.code == "not_minted", raised.value
        assert "no id was taken" in str(raised.value), raised.value
        assert not (root / ".factory" / "requests" / "CR-001.md").exists()
    finally:
        git(root / ".factory", "config", instead_of, held)
    code, _ = run_vsdd(root, "sync", "--json")
    assert code == 0
    record = requests_store.request_new(root, title="Offline request",
                                        body="b\n")
    assert record["id"] == "CR-001", record


def test_q_blind(mint_pair):
    """5.1: a decision record that is corrupt leaves
    ``requests_reconcile`` as a ``StoreCorrupt``; the request store's own
    unreadable file as today."""
    from vsdd.state import requests as requests_store

    ns = mint_pair
    root = ns.origin
    directory = root / ".factory" / "cycles" / "c-1" / "decisions"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "spec-gap.Z.json").write_text("{not json", encoding="utf-8")
    from vsdd.state.store import StoreCorrupt

    with pytest.raises(StoreCorrupt):
        requests_store.requests_reconcile(root, "c-1")
    assert not (root / ".factory" / "requests" / "CR-001.md").exists()


def test_q_odd(mint_pair):
    """5.1: a request body at the cap is refused ``over_cap`` exactly as
    today, before any file is written — offline too, where no mint can run
    (WR-team-mint-9)."""
    from vsdd.state import requests as requests_store
    from vsdd.state.artifacts import LINE_LIMIT

    ns = mint_pair
    root = ns.origin
    cap = requests_store._cap()
    body = ("x" * (LINE_LIMIT - 1) + "\n") * ((cap or 16000) // LINE_LIMIT + 2)
    with pytest.raises(requests_store.StoreRefused) as raised:
        requests_store.request_new(root, title="Cap request", body=body)
    assert raised.value.code == "over_cap", raised.value
    assert (root / ".factory" / "requests" / "CR-001.md").exists() is False
    # offline: the cap is judged before the mint, so the refusal is the
    # store's own over_cap, not a mint that cannot run
    instead_of = f"url.{ns.bare}.insteadOf"
    held = git(root / ".factory", "config", "--get", instead_of)
    git(root / ".factory", "config", "--unset", instead_of)
    try:
        with pytest.raises(requests_store.StoreRefused) as raised:
            requests_store.request_new(root, title="Cap request offline",
                                       body=body)
        assert raised.value.code == "over_cap", raised.value
        assert "no id was taken" not in str(raised.value), raised.value
    finally:
        git(root / ".factory", "config", instead_of, held)


def test_q_lock_order(mint_pair, monkeypatch):
    """The reconcile holds no ``flush.lock`` when it mints."""
    from vsdd.config import load as load_config
    from vsdd.state import minting, requests as requests_store, store
    from vsdd.state.store import write_record

    ns = mint_pair
    root = ns.origin
    record = {
        "schema": 1, "id": "spec-gap.S-1.01", "kind": "spec-gap",
        "status": "approved", "cycle": "c-1", "choice": "amend",
        "values": {}, "note": "n", "opened": "2026-12-01T00:00:00Z",
        "settled": "2026-12-02T00:00:00Z", "digest": "a" * 64,
    }
    path = root / ".factory" / "cycles" / "c-1" / "decisions" / "spec-gap.S-1.01.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    write_record(path, record, cap=8000, schema="decision-record")
    seen = []
    real_mint = minting.mint

    def spying_mint(*a, **k):
        seen.append(store.holds(a[0], "flush.lock"))
        return real_mint(*a, **k)

    monkeypatch.setattr(minting, "mint", spying_mint)
    made = requests_store.requests_reconcile(root, "c-1")
    assert made == ["CR-001"], made
    assert seen == [False], seen
    _ = load_config


def test_q_settle_hold_refused(mint_pair, monkeypatch):
    """The story survey's hold on a reconcile it cannot complete
    (WR-team-mint-8): the mint's refusal is named as what it is — the
    story's requests are refused — never a read that failed."""
    from types import SimpleNamespace

    from vsdd.state import minting
    from vsdd.state.clone import clone_update
    from vsdd.state.store import write_record
    from vsdd.state.surveys import story

    ns = mint_pair
    root = ns.origin
    record = {
        "schema": 1, "id": "spec-gap.S-1.01", "kind": "spec-gap",
        "status": "approved", "cycle": "c-1", "choice": "amend",
        "values": {}, "note": "the scenario misses a case",
        "opened": "2026-12-01T00:00:00Z", "settled": "2026-12-02T00:00:00Z",
        "settled_by": "session", "settled_by_session": "sess",
        "digest": "a" * 64,
    }
    path = root / ".factory" / "cycles" / "c-1" / "decisions" / "spec-gap.S-1.01.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    write_record(path, record, cap=8000, schema="decision-record")

    def _publish(view_record: dict) -> None:
        view = view_record.setdefault("sync", {})
        view["unpublished"] = [
            one for one in (view.get("unpublished") or [])
            if one != "spec-gap.S-1.01@c-1"
        ]

    clone_update(root, _publish)

    def refused_mint(*a, **k):
        return {"ok": False, "state": "refused", "id": "", "path": "",
                "commit": "", "error": "the remote is away",
                "remedy": "vsdd sync"}

    monkeypatch.setattr(minting, "mint", refused_mint)
    ctx = SimpleNamespace(root=root, cycle="c-1", subject="S-1.01")
    with pytest.raises(story.Stop) as stop:
        story.settle_hold(ctx)
    assert "the story's requests are refused" in str(stop.value), stop.value
    assert "no id was taken" in str(stop.value), stop.value


def test_q_second_pass_single(tmp_path, monkeypatch):
    """With team use off the reconcile runs D10 once: the second pass over
    what the mint wrote is guarded on the mint having made ids, so nothing
    runs differently from the site as it was built (WR-team-mint-C1-2)."""
    from tests.unit._repo import make_project, set_keys
    from vsdd.state import requests as requests_store

    root = make_project(tmp_path / "solo")
    set_keys(root, "team", enabled=False)
    calls = []
    real_pass = requests_store._reconcile_spikes

    def counting(project, cycle):
        calls.append(1)
        return real_pass(project, cycle)

    monkeypatch.setattr(requests_store, "_reconcile_spikes", counting)
    requests_store.requests_reconcile(root, "c-1")
    assert len(calls) == 1, calls
