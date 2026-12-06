"""The mint's callers at the hook tier (plan widen/wave-5/team-mint.md 7,
the ``g`` row): a typed settlement's hook mints nothing — the reconcile
does — and the reviewer's Write of its report over the minted skeleton
passes the artifacts rule."""

from __future__ import annotations

from tests.unit.test_team_mint_sites import run_vsdd

pytest_plugins = ["tests.unit.team_mint_fixtures"]


DECISION = {
    "schema": 1, "id": "spec-gap.S-1.01", "kind": "spec-gap",
    "status": "open", "cycle": "c-1", "choice": "", "values": {},
    "note": "", "opened": "2026-12-01T00:00:00Z",
    "digest": "a" * 64,
}


def _plant_open_decision(root, ident="spec-gap.S-1.01"):
    from vsdd.state.store import write_record

    cycle_path = root / ".factory" / "cycles" / "c-1" / "cycle.json"
    cycle_path.parent.mkdir(parents=True, exist_ok=True)
    write_record(cycle_path, {
        "schema": 1, "id": "c-1", "kind": "product", "title": "Hook cycle",
        "route": "standard", "opened": "2026-12-01T00:00:00Z",
        "baseline": "0" * 40, "request": "fixture",
    }, cap=4000, schema="cycle-record")
    record = dict(DECISION)
    record["id"] = ident
    path = (root / ".factory" / "cycles" / "c-1" / "decisions"
            / f"{ident}.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    write_record(path, record, cap=8000, schema="decision-record")
    return record


def test_g_settle_hook(mint_pair, monkeypatch):
    """Row 4 through the settle the decisions rule runs: a typed amend on a
    team clone settles, mints nothing and writes no request file (the
    hook's deadline and no network hold); the next reconcile mints it."""
    from vsdd.state import decisions, minting, requests as requests_store

    ns = mint_pair
    root = ns.origin
    _plant_open_decision(root)
    calls = []
    real_mint = minting.mint

    def spying_mint(*a, **k):
        calls.append(1)
        return real_mint(*a, **k)

    monkeypatch.setattr(minting, "mint", spying_mint)
    settled = decisions.settle_decision(
        root, "spec-gap.S-1.01", "amend", {}, "the scenario misses a case",
        session_id="sess-hook", person="Ada", clone="clone-a",
        now="2026-12-02T00:00:00Z",
    )
    assert settled["status"] == "approved", settled
    assert settled["settled"] == "2026-12-02T00:00:00Z", settled
    assert calls == [], "the settle mints nothing on a team clone"
    assert not (root / ".factory" / "requests" / "CR-001.md").exists()
    # until the settlement is published the doors read it open, so the
    # reconcile does not mint yet
    assert requests_store.requests_reconcile(root, "c-1") == [], "not owed yet"
    # the publication: the sweep that takes the id out of the clone
    # record's ``sync.unpublished`` when the remote holds the record
    # (T-SETTLE; the sweep's keeper is wave 6's delivery unit)

    def _publish(record: dict) -> None:
        view = record.setdefault("sync", {})
        view["unpublished"] = [
            one for one in (view.get("unpublished") or [])
            if one != "spec-gap.S-1.01@c-1"
        ]

    from vsdd.state.clone import clone_update

    clone_update(root, _publish)
    made = requests_store.requests_reconcile(root, "c-1")
    assert made == ["CR-001"], made
    record = requests_store.request_read(root, "CR-001")
    assert record["decision"] == "spec-gap.S-1.01", record
    assert record["received"] == "2026-12-02T00:00:00Z", record


def test_g_review_write(mint_pair):
    """Row 6: the reviewer's Write of its report over the minted skeleton
    passes the artifacts rule."""
    from tests.hooks import runner_helpers as helpers
    from tests.hooks.test_runner import base_env
    from vsdd.hooks import registry

    ns = mint_pair
    root = ns.origin
    code, reply = run_vsdd(root, "review", "prepare", "security", "--json")
    assert code == 0, reply
    report = root / reply["report"]
    assert report.exists(), reply

    row = {one.id: one for one in registry.RULES}["artifacts"]
    text = ("---\ncommit: abc123\n---\n"
            "## Findings\n\n- one finding of the security review.\n")
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Write",
        "session_id": "sess_rev",
        "agent_type": "vsdd-factory:product-owner",
        "agent_id": "agent-rev",
        "cwd": str(root),
        "tool_input": {"file_path": str(report), "content": text},
    }
    hook_code, _out, err = helpers.run_hook(payload, "gate", entries=(row,),
                                            env=base_env(root))
    assert hook_code == 0, err
    assert "[artifacts/" not in err, err
    # the reviewer's own write, permitted by the rule
    report.write_text(text, encoding="utf-8")
    assert report.read_text(encoding="utf-8") == text
