"""T10 and T11: the settlement requests and ``requests_reconcile``."""

from __future__ import annotations

import pytest

from .test_cycles_support import request_row, spikes_absent, spikes_stub
from vsdd import policy
from vsdd.state import decisions, requests
from vsdd.state.store import StoreRefused

_SETTLED = "2026-11-26T10:00:00Z"


def _settled_record(kind: str, choice: str, values: dict | None = None) -> dict:
    return {
        "id": kind,
        "kind": kind,
        "status": "approved",
        "choice": choice,
        "values": values or {},
        "note": "the gaps it covers",
        "digest": "0123456789abcdef",
        "opened": "2026-11-20T10:00:00Z",
        "settled": _SETTLED,
    }


def test_t10_settlement_wants_and_sync(tmp_path, monkeypatch):
    root = tmp_path / "proj"
    root.mkdir()
    with request_row(with_d3=True):
        # Every (kind, choice) of decisions.KINDS: exactly two want something.
        # The stub stands in for the not-yet-built spike register.
        with spikes_stub(monkeypatch, ledger={}):
            for kind, groups in decisions.KINDS.items():
                for _status, choices in groups.items():
                    for choice in choices:
                        values = {"name": "probe"} if (kind, choice.verb) == ("blocked", "open-spike") else {}
                        wanted = requests.settlement_wants(kind, choice.verb, values)
                        expected = (
                            "amendment" if (kind, choice.verb) == ("spec-gap", "amend")
                            else "spike" if (kind, choice.verb) == ("blocked", "open-spike")
                            else ""
                        )
                        assert wanted == expected, (kind, choice.verb)

        # Spike names: bad_name against the stub; the names of 5.1.
        with spikes_stub(monkeypatch, ledger={}):
            assert requests.settlement_wants("blocked", "open-spike", {"name": "a-b"}) == "spike"
            for bad in ("../x", "a.b", "with space", "a" * 49):
                with pytest.raises(StoreRefused) as exc:
                    requests.settlement_wants("blocked", "open-spike", {"name": bad})
                assert exc.value.code == "bad_name", bad
            assert requests.settlement_wants("blocked", "open-spike", {"name": "a" * 48}) == "spike"
        # not_built without the module. The register is built here, so the
        # absence is staged: sys.modules holds None under the module's name,
        # which the import refuses, as it would when the module is missing
        # altogether.
        with spikes_absent(monkeypatch):
            with pytest.raises(StoreRefused) as exc:
                requests.settlement_wants("blocked", "open-spike", {"name": "a-b"})
            assert exc.value.code == "not_built"

        # 1.4 row 8: settlement_sync for amend, for open-spike name=x.
        record = _settled_record("spec-gap", "amend")
        first = requests.settlement_sync(root, "product-1", record)
        assert first["status"] == "active"
        assert first["kind"] == "amendment"
        assert first["decision"] == "spec-gap"
        assert first["received"] == _SETTLED
        assert first["cycle"] == "product-1"
        text = (root / ".factory" / "requests" / f"{first['id']}.md").read_text(encoding="utf-8")
        # The note and the packet text are in the body; no derived key.
        assert "the gaps it covers" in text
        assert "Decision spec-gap@product-1, settled " + _SETTLED in text
        for derived in ("kind:", "body:", "rel:"):
            assert derived not in text
        # The D3 keys are in the file; a second call writes nothing.
        assert "decision:" in text and "amendment: true" in text

        with spikes_stub(monkeypatch, ledger={}):
            spike_record = _settled_record(
                "blocked", "open-spike", {"name": "profile-storage"}
            )
            spike = requests.settlement_sync(root, "product-1", spike_record)
            assert spike["kind"] == "spike" and spike["spike"] == "profile-storage"
            assert spike["status"] == "active"
            spike_text = (
                root / ".factory" / "requests" / f"{spike['id']}.md"
            ).read_text(encoding="utf-8")
            assert "spike:" in spike_text and "amendment: false" in spike_text

        # A second call writes nothing: the same request comes back.
        again = requests.settlement_sync(root, "product-1", record)
        assert again["id"] == first["id"]

        # An older settlement's active request is dropped; a done one left.
        older = dict(record, settled="2026-11-25T10:00:00Z")
        older_first = requests.settlement_sync(root, "product-1", older)
        assert older_first["id"] != first["id"]
        # The re-settled decision replaces the request (D3): the old is dropped.
        assert requests.request_read(root, first["id"])["status"] == "dropped"
        requests.request_set(root, older_first["id"], status="done")
        stale = requests.settlement_sync(root, "product-1", older)
        assert stale["id"] == older_first["id"]
        assert requests.request_read(root, stale["id"])["status"] == "done"

        # A settled record without the keys of the settlement refuses.
        bare = {"id": "spec-gap", "kind": "spec-gap", "status": "approved", "choice": "amend"}
        with pytest.raises(StoreRefused) as exc:
            requests.settlement_sync(root, "product-1", dict(bare, settled=""))
        assert exc.value.code == "request_invalid"


def test_t10_drop_pass_cap_cut_and_shipped_row(tmp_path):
    root = tmp_path / "proj"
    root.mkdir()
    from vsdd.state import artifacts

    with request_row(with_d3=True):
        # 5.2's drop pass runs for every settled record: a decision
        # re-settled from amend to not-a-gap drops its amendment request.
        record = _settled_record("spec-gap", "amend")
        first = requests.settlement_sync(root, "product-1", record)
        assert first["status"] == "active"
        re_settled = _settled_record("spec-gap", "not-a-gap")
        re_settled["settled"] = "2026-11-27T10:00:00Z"
        assert requests.settlement_sync(root, "product-1", re_settled) is None
        assert requests.request_read(root, first["id"])["status"] == "dropped"

        # D3's cut: a packet bigger than the request cap (12,000 against
        # 8,000) is cut, the note after it, the first line kept — the file
        # fits the cap and over_cap is not raised.
        packet_path = root / ".factory" / "cycles" / "product-1" / "decisions" / "spec-gap.md"
        packet_path.parent.mkdir(parents=True, exist_ok=True)
        packet_path.write_text("P" * 10_000, encoding="utf-8")
        fat = dict(_settled_record("spec-gap", "amend"), settled="2026-11-28T10:00:00Z")
        fat["note"] = "n" * 3_000
        made = requests.settlement_sync(root, "product-1", fat)
        assert made is not None and made["status"] == "active"
        text = (root / ".factory" / "requests" / f"{made['id']}.md").read_text(encoding="utf-8")
        cap = artifacts.registry().kinds["change-request"].max_bytes
        assert len(text.encode("utf-8")) <= cap, len(text)
        assert "Decision spec-gap@product-1, settled 2026-11-28T10:00:00Z" in text
        assert "PPPP" in text  # some of the packet survives the cut
        # The older settlement's request was dropped by the new one.
        assert requests.request_read(root, first["id"])["status"] == "dropped"

        # WR-cycles-4: the measure is the folded bytes. A one-line packet
        # whose unfolded size slips under the cap must not be refused
        # over_cap once the fold's bytes are counted.
        packet_path.write_text("Q" * 7_770, encoding="utf-8")
        thin = dict(_settled_record("spec-gap", "amend"), settled="2026-11-29T10:00:00Z")
        thin["note"] = "n" * 40
        made_thin = requests.settlement_sync(root, "product-1", thin)
        assert made_thin is not None and made_thin["status"] == "active", made_thin
        thin_text = (
            root / ".factory" / "requests" / f"{made_thin['id']}.md"
        ).read_text(encoding="utf-8")
        assert len(thin_text.encode("utf-8")) <= cap, len(thin_text)

        # The cut is to the byte budget, never a half: a 12,000-byte packet
        # leaves a file within one folded line of the cap, the note whole.
        packet_path.write_text("R" * 12_000, encoding="utf-8")
        fat_note = dict(_settled_record("spec-gap", "amend"), settled="2026-11-30T10:00:00Z")
        fat_note["note"] = "n" * 3_000
        made_fat = requests.settlement_sync(root, "product-1", fat_note)
        assert made_fat is not None and made_fat["status"] == "active", made_fat
        fat_text = (
            root / ".factory" / "requests" / f"{made_fat['id']}.md"
        ).read_text(encoding="utf-8")
        size = len(fat_text.encode("utf-8"))
        assert size <= cap, size
        assert size >= cap - 1_100, size  # a half-cut would sit near the middle
        # The note is kept whole — read back in its folded form, one line of
        # 3,000 characters becomes three of 1,000.
        assert ("n" * 1_000 + "\n") * 2 + "n" * 1_000 in fat_text
        assert "RRRR" in fat_text  # some of the packet survives the cut

    with request_row(with_d3=False):
        # Under a row without the decision and spike keys a settlement's
        # file cannot validate: request_invalid, nothing written.
        before = sorted(path.name for path in (root / ".factory" / "requests").glob("*.md"))
        with pytest.raises(StoreRefused) as exc:
            requests.settlement_sync(root, "product-1", _settled_record("spec-gap", "amend"))
        assert exc.value.code == "request_invalid"
        assert "unknown key" in str(exc.value)
        after = sorted(path.name for path in (root / ".factory" / "requests").glob("*.md"))
        assert after == before

    # The tree's own fact, so the next change of the shipped row is seen:
    # where the shipped row carries the decision and spike keys, a
    # settlement validates under it with no fixture at all — the real
    # registry, nothing patched. Skipped, by reading the row, where the
    # shipped row does not carry the keys.
    shipped = policy.load("artifacts")["change-request"]["frontmatter"]
    if "decision" in shipped and "spike" in shipped:
        stamped = dict(_settled_record("spec-gap", "amend"), settled="2026-12-02T10:00:00Z")
        plain = requests.settlement_sync(root, "product-1", stamped)
        assert plain is not None and plain["status"] == "active"
        plain_text = (root / ".factory" / "requests" / f"{plain['id']}.md").read_text(
            encoding="utf-8"
        )
        assert "decision:" in plain_text
        assert "spike:" not in plain_text


def test_t11_reconcile_and_not_built(tmp_path, monkeypatch):
    root = tmp_path / "proj"
    root.mkdir()
    with request_row(with_d3=True):
        # requests_reconcile writes the request a settled record lacks.
        record = _settled_record("spec-gap", "amend")
        ids = requests.requests_reconcile(root, "product-1")
        assert ids == []
        from vsdd.state.store import write_record

        # A settled spec-gap decision record in the cycle: the packet first.
        decision_dir = root / ".factory" / "cycles" / "product-1" / "decisions"
        decision_dir.mkdir(parents=True, exist_ok=True)
        write_record(
            decision_dir / "spec-gap.json",
            record,
            cap=4_000,
            schema="decision-record",
        )
        (decision_dir / "spec-gap.md").write_text("Gap: A1.\n", encoding="utf-8")
        ids = requests.requests_reconcile(root, "product-1")
        assert len(ids) == 1
        made = requests.request_read(root, ids[0])
        assert made["status"] == "active" and made["kind"] == "amendment"
        assert "Gap: A1." in made["body"]
        # Idempotent.
        assert requests.requests_reconcile(root, "product-1") == []

        # The same through the reconcile: a decision re-settled to a choice
        # that wants no request has its active request dropped by the sync's
        # drop pass, although the record's choice is no longer one
        # settlement_wants answers (WR-cycles-4; break: filtering the
        # decisions by their choice before the sync).
        record["choice"] = "drop"
        record["settled"] = "2026-11-27T10:00:00Z"
        write_record(
            decision_dir / "spec-gap.json",
            record,
            cap=4_000,
            schema="decision-record",
        )
        ids = requests.requests_reconcile(root, "product-1")
        assert made["id"] in ids, ids
        assert requests.request_read(root, made["id"])["status"] == "dropped"

        # D10 by hand with the stub: the ledger is the truth, an older spike
        # of the name releases nothing.
        spike_record = _settled_record("blocked", "open-spike", {"name": "cache"})
        write_record(
            decision_dir / "blocked.json", spike_record, cap=4_000, schema="decision-record"
        )
        (decision_dir / "blocked.md").write_text("Why: slow.\n", encoding="utf-8")
        with spikes_stub(monkeypatch, ledger={}):
            ids = requests.requests_reconcile(root, "product-1")
        assert len(ids) == 1
        spike_id = ids[0]
        assert requests.request_read(root, spike_id)["kind"] == "spike"

        # No entry, or an open one (verdict empty): the request stays active.
        with spikes_stub(monkeypatch, ledger={"cache": None}):
            assert requests.requests_reconcile(root, "product-1") == []
        with spikes_stub(monkeypatch, ledger={"cache": {"verdict": "", "recorded": ""}}):
            assert requests.requests_reconcile(root, "product-1") == []
        # A verdict recorded BEFORE the request: still active.
        with spikes_stub(
            monkeypatch,
            ledger={"cache": {"verdict": "worked", "recorded": "2026-11-25T00:00:00Z"}},
        ):
            assert requests.requests_reconcile(root, "product-1") == []
        # No spikes module at all — the absence is staged, since the
        # register is built here — and so every request stays as it is:
        # the active spike request stays active, status asserted
        # (widen-cycles-r4-C2-1; break: marking it done in the absence).
        with spikes_absent(monkeypatch):
            assert requests.requests_reconcile(root, "product-1") == []
            assert requests.request_read(root, spike_id)["status"] == "active"
        # Recorded after: done.
        with spikes_stub(
            monkeypatch,
            ledger={"cache": {"verdict": "worked", "recorded": "2026-11-27T00:00:00Z"}},
        ):
            ids = requests.requests_reconcile(root, "product-1")
        assert ids == [spike_id]
        assert requests.request_read(root, spike_id)["status"] == "done"

        # T11: the real settle_decision settles and writes the request
        # itself, through the settlement sync after the record (P3OPS-14
        # part 1); the reconcile stays idempotent on it.
        decisions.decision_open(
            root, cycle="product-1", kind="spec-gap", packet="Another gap."
        )
        files_before = sorted(p.name for p in (root / ".factory" / "requests").glob("*.md"))
        settled = decisions.settle_decision(root, "spec-gap@product-1", "amend", [], "", None)
        assert settled["status"] == "approved"
        assert "Another gap" in (decision_dir / "spec-gap.md").read_text(encoding="utf-8")
        made = [
            item for item in requests.requests_list(root, cycle="product-1")
            if item["decision"] == "spec-gap" and item["status"] == "active"
        ]
        superseded = [
            item for item in requests.requests_list(root, cycle="product-1")
            if item["decision"] == "spec-gap" and item["status"] == "dropped"
        ]
        assert len(superseded) == 1  # the reconcile's request, dropped by the sync
        assert len(made) == 1 and made[0]["status"] == "active"
        assert made[0]["id"] not in files_before  # written by this settle
        assert requests.requests_reconcile(root, "product-1") == []  # once, at the settle

        # 5.2 row 1's second recovery: the queued request an open cycle's
        # record names is made active by the reconcile.
        killed_open = requests.request_new(root, title="killed open", body="killed work")
        from vsdd.state import cycles as cycles_module

        cycles_module.cycle_write(
            root,
            {
                "id": "hotfix-9", "kind": "hotfix", "title": "K", "route": "",
                "opened": "2026-11-26T09:00:00Z", "baseline": "",
                "request": killed_open["id"],
            },
        )
        assert requests.request_read(root, killed_open["id"])["status"] == "queued"
        ids = requests.requests_reconcile(root, "hotfix-9")
        assert killed_open["id"] in ids
        assert requests.request_read(root, killed_open["id"])["status"] == "active"


def test_t10_note_alone_over_the_budget_is_cut(tmp_path):
    """The note alone over the budget: the note is cut to a prefix, the
    packet goes, and the file sits within one folded line of the cap
    (WR-cycles-C2-3; break: dropping the note's cut)."""
    root = tmp_path / "proj"
    root.mkdir()
    from vsdd.state import artifacts

    with request_row(with_d3=True):
        cap = artifacts.registry().kinds["change-request"].max_bytes
        packet_path = root / ".factory" / "cycles" / "product-1" / "decisions" / "spec-gap.md"
        packet_path.parent.mkdir(parents=True, exist_ok=True)
        packet_path.write_text("P" * 9_000, encoding="utf-8")
        fat = dict(_settled_record("spec-gap", "amend"), settled="2026-12-01T10:00:00Z")
        fat["note"] = "n" * 9_000
        made = requests.settlement_sync(root, "product-1", fat)
        assert made is not None and made["status"] == "active"
        text = (root / ".factory" / "requests" / f"{made['id']}.md").read_text(encoding="utf-8")
        size = len(text.encode("utf-8"))
        assert size <= cap, size
        assert size >= cap - 1_100, size  # a note left nearly whole would sit far lower
        # The first line is always kept, a prefix of the note after it, and
        # the packet — which the budget cannot hold beside the note — is gone.
        assert "Decision spec-gap@product-1, settled 2026-12-01T10:00:00Z" in text
        assert "nnnn" in text
        assert "PPPP" not in text


def test_t11_reconcile_counts_a_created_request_once(tmp_path, monkeypatch):
    """One reconcile that both creates a spike request — the settled decision
    with no request file — and makes it done — the ledger's verdict recorded
    after the settled stamp — returns the id exactly once, in first-seen
    order (WR-cycles-C2-4; break: dropping the de-duplication)."""
    root = tmp_path / "proj"
    root.mkdir()
    from vsdd.state.store import write_record

    with request_row(with_d3=True):
        decision_dir = root / ".factory" / "cycles" / "product-1" / "decisions"
        decision_dir.mkdir(parents=True, exist_ok=True)
        record = _settled_record("blocked", "open-spike", {"name": "once"})
        write_record(decision_dir / "blocked.json", record, cap=4_000, schema="decision-record")
        (decision_dir / "blocked.md").write_text("Why: once.\n", encoding="utf-8")
        with spikes_stub(
            monkeypatch,
            ledger={"once": {"verdict": "worked", "recorded": "2026-11-27T00:00:00Z"}},
        ):
            ids = requests.requests_reconcile(root, "product-1")
        assert len(ids) == 1, ids
        assert requests.request_read(root, ids[0])["status"] == "done"
        # Level now: a second reconcile has nothing to change.
        with spikes_stub(
            monkeypatch,
            ledger={"once": {"verdict": "worked", "recorded": "2026-11-27T00:00:00Z"}},
        ):
            assert requests.requests_reconcile(root, "product-1") == []
