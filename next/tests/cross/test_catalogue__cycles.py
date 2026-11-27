"""X1: the settlement requests pass the real ``catalogue`` registry
(promise P3, RESOLUTIONS-state.md section 3).

Runs only on a stack that holds seam 1, ``catalogue`` and ``cycles``: the
real ``[change-request]`` row carries the D3 keys and the id cell there."""

from __future__ import annotations

import subprocess

from tests.unit._repo import make_project
from vsdd.state import commits, requests
from vsdd.state.store import write_record

_SETTLED = "2026-11-26T10:00:00Z"


def _commit_all(root) -> None:
    subprocess.run(["git", "-C", str(root / ".factory"), "add", "-A"], check=True, capture_output=True)
    subprocess.run(
        [
            "git", "-C", str(root / ".factory"),
            "-c", "user.email=factory@example.test", "-c", "user.name=Factory Test",
            "commit", "-qm", "factory: cross",
        ],
        capture_output=True,
        check=True,
    )


def _settled(kind: str, choice: str, values: dict) -> dict:
    return {
        "id": kind,
        "kind": kind,
        "status": "approved",
        "choice": choice,
        "values": values,
        "note": "the note",
        "digest": "0123456789abcdef",
        "opened": "2026-11-20T10:00:00Z",
        "settled": _SETTLED,
    }


def test_x1_settlement_requests_pass_the_real_registry(tmp_path):
    root = make_project(tmp_path)
    from vsdd.state import artifacts

    row = artifacts.registry().kinds["change-request"]

    # The row's id cell ties REQUEST_ID_RE (promise P3): compared by
    # behaviour over the ids that matter, since the catalogue cell is
    # anchored and this store's is not.
    assert row.id_re is not None
    samples = ("CR-001", "CR-010", "CR-999", "CR-1000", "CR-123456",
               "CR-01", "cr-001", "CR-", "xCR-001", "CR-001x", "CR-1")
    for sample in samples:
        assert bool(row.id_re.match(sample)) == bool(requests.REQUEST_ID_RE.fullmatch(sample)), sample

    # The two settlement requests, written by the real settlement_sync, pass
    # the real registry: kind_of names the row, check_text is silent, flush
    # commits the files.
    decision_dir = root / ".factory" / "cycles" / "product-1" / "decisions"
    decision_dir.mkdir(parents=True, exist_ok=True)
    for ident, record, values in (
        ("spec-gap", _settled("spec-gap", "amend", {}), {}),
        ("blocked", _settled("blocked", "open-spike", {"name": "cache"}), {"name": "cache"}),
    ):
        write_record(
            decision_dir / f"{ident}.json", record, cap=4_000, schema="decision-record"
        )
        (decision_dir / f"{ident}.md").write_text("Packet.\n", encoding="utf-8")
    amendment = requests.settlement_sync(root, "product-1", _settled("spec-gap", "amend", {}))
    spike = requests.settlement_sync(
        root, "product-1", _settled("blocked", "open-spike", {"name": "cache"})
    )
    assert amendment["kind"] == "amendment" and spike["kind"] == "spike"
    for made in (amendment, spike):
        rel = made["rel"]
        assert artifacts.kind_of(rel) == "change-request"
        text = (root / rel).read_text(encoding="utf-8")
        problems = artifacts.check_text(rel, text, config=_config(root))
        assert [p.severity for p in problems if p.severity == "error"] == [], problems
    # The files hold no derived key.
    for made in (amendment, spike):
        text = (root / made["rel"]).read_text(encoding="utf-8")
        for derived in ("kind:", "body:", "rel:"):
            assert derived not in text

    # CR-1000 is minted, validated and listed: the id never fills up.
    seed = root / ".factory" / "requests" / "CR-999.md"
    seed.write_text(
        "---\n"
        'id: "CR-999"\n'
        'title: "seed"\n'
        'status: "queued"\n'
        'received: "2026-11-26T00:00:00Z"\n'
        'cycle: ""\n'
        "amendment: false\n"
        "---\n\n"
        "seed body\n",
        encoding="utf-8",
    )
    minted = requests.request_new(root, title="wide", body="the id never fills")
    assert minted["id"] == "CR-1000"
    minted_text = (root / minted["rel"]).read_text(encoding="utf-8")
    minted_problems = artifacts.check_text(minted["rel"], minted_text, config=_config(root))
    assert [p.severity for p in minted_problems if p.severity == "error"] == [], minted_problems
    assert minted["id"] in [item["id"] for item in requests.requests_list(root)]

    # The real flush commits the request files without a rejection.
    outcome = commits.flush(root, "cross: settlement requests")
    names = [entry["path"] for entry in outcome["rejected"]]
    assert not names or all("requests/" not in name for name in names), outcome
    assert outcome["state"] in ("committed", "partial")


def _config(root):
    from vsdd.config import load as load_config

    return getattr(load_config(root / ".factory" / "factory.toml"), "data", None)
