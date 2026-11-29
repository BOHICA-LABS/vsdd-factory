"""The three lock predicates (plan records-locks 3.1 and 7; topics/state-api.md,
topics/spec-lock.md). Measured answers; ``StoreCorrupt`` for a record that
does not parse; ``False`` for a path they cannot place — which is "not
locked", never "writable"."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

import tests.unit.state_fixtures as fx
from vsdd.policy import load as load_policy
from vsdd.state import decisions, locks, runs
from vsdd.state.decisions import FROZEN_KINDS, PROVEN_KEY
from vsdd.state.store import StoreCorrupt  # noqa: F401 - raised, and named here once

AMEND_SESSION = "sess_amend"


def _begin(root, session, *, amendment=True, cycle=fx.CYCLE, workflow="feature"):
    return locks.run_begin(
        root,
        scope=locks.lock_scope(root),
        workflow=workflow,
        subject="R-1",
        session=session,
        cycle=cycle,
        amendment=amendment,
    )


def _age_seen(root, entry, *, hours=1.0):
    """Rewrite ``lock.json`` with the entry's ``seen`` an hour in the past."""
    path = root / ".factory" / "local" / "lock.json"
    record = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"locks": []}
    stamp = (
        datetime.now(timezone.utc) - timedelta(hours=hours)
    ).strftime("%Y-%m-%dT%H:%M:%SZ")
    for item in record["locks"]:
        if item.get("run") == entry.get("run"):
            item["seen"] = stamp
    path.write_text(json.dumps(record, separators=(",", ":")), encoding="utf-8")
    return path


def test_spec_locked_examples(tmp_path):
    root = fx.make_project(tmp_path)
    assert decisions.spec_locked(root) is False  # no decision: F

    fx.approve_spec(root)
    assert decisions.spec_locked(root) is True  # approved: T

    # A live run without an amendment holds the set no tighter: T.
    plain = _begin(root, AMEND_SESSION, amendment=False)
    assert decisions.spec_locked(root) is True
    runs.run_end(root, plain["run"]["id"])

    amendment = _begin(root, AMEND_SESSION, amendment=True)
    assert decisions.spec_locked(root) is False  # a live amendment: F

    # Its lock entry stale: T — a killed run must leave the set unlocked (D8).
    entry = locks.lock_entries(root)[0]
    _age_seen(root, entry)
    assert decisions.spec_locked(root) is True

    # Seen again: F.
    assert locks.lock_seen(root, session_id=AMEND_SESSION, agent_id="agent-1") is True
    assert decisions.spec_locked(root) is False

    # The amendment run ended: T.
    runs.run_end(root, amendment["run"]["id"])
    assert decisions.spec_locked(root) is True

    # A child amendment hangs off its parent's entry (decision D8's parent
    # fallback): F while that entry is fresh, T once it is stale.
    root2 = fx.make_project(tmp_path / "child-amend")
    fx.approve_spec(root2)
    parent = _begin(root2, AMEND_SESSION, amendment=False)
    child = locks.run_begin(
        root2,
        scope=locks.lock_scope(root2),
        workflow="story",
        subject="S-1.01",
        session=AMEND_SESSION,
        cycle=fx.CYCLE,
        parent=parent["run"]["id"],
        amendment=True,
    )
    assert child["entered"] == "child"
    assert decisions.spec_locked(root2) is False  # the parent's entry holds it

    _age_seen(root2, next(
        entry for entry in locks.lock_entries(root2) if entry["run"] == parent["run"]["id"]
    ))
    assert decisions.spec_locked(root2) is True  # a stale parent entry unlocks (D8)


def test_spec_locked_latest_decision(tmp_path):
    """An older approval stays approved while the latest decision is open: F
    until the latest one is approved (the lock follows the latest)."""
    root = fx.make_project(tmp_path)
    decisions.decision_open(
        root, cycle=fx.CYCLE, kind="spec", packet="# old\n", now="2026-01-01T00:00:00Z"
    )
    decisions.settle_decision(root, "spec", "approve", [], "", "s", now="2026-01-01T00:00:01Z")
    assert decisions.spec_locked(root) is True

    fx.open_cycle(root, "product-2")
    decisions.decision_open(root, cycle="product-2", kind="spec", packet="# new\n")
    assert decisions.spec_locked(root) is False  # the latest is open

    decisions.settle_decision(root, "spec@product-2", "approve", [], "", "s")
    assert decisions.spec_locked(root) is True

    # An edit behind the hook makes the digest stale and leaves the set
    # locked: the stored status is the answer (decision D1). A covered file
    # added after the approval stales it.
    added = ".factory/specs/product/contracts/1.00/BC-1.00.001.md"
    (root / added).parent.mkdir(parents=True, exist_ok=True)
    (root / added).write_text("# BC\n", encoding="utf-8")
    assert decisions.spec_locked(root) is True
    assert decisions.decision_status(root, "spec@product-2") == "stale"


def test_guidance_locked_examples(tmp_path):
    root = fx.make_project(tmp_path)
    fx.approve_spec(root)
    fx.open_cycle(root, "later-cycle")  # two cycles open
    assert decisions.guidance_locked(root) is True  # locked, a cycle open: T

    # No cycle open: F. Closing both leaves the approval standing.
    for cycle in (fx.CYCLE, "later-cycle"):
        _close_cycle(root, cycle)
    assert decisions.spec_locked(root) is True
    assert decisions.guidance_locked(root) is False

    # A cycle open, no spec decision: F.
    root = fx.make_project(tmp_path / "second")
    fx.open_cycle(root)
    assert decisions.guidance_locked(root) is False

    # A cycle open, an amendment live: F — the guidance files are writable
    # while the specification itself is being amended.
    fx.approve_spec(root)
    _begin(root, AMEND_SESSION, amendment=True)
    assert decisions.guidance_locked(root) is False


def _close_cycle(root, cycle):
    from vsdd.state import cycles

    record = cycles.cycle_read(root, cycle)
    record["closed"] = "2026-11-25T00:00:00Z"
    cycles.cycle_write(root, record)


def _accepting_spec(root, cycle, *, accepted, now=None, approve=True, subject=""):
    from vsdd.state import digests

    digest, files = digests.spec_digest(root)
    kwargs = {"now": now} if now else {}
    decisions.decision_open(
        root,
        cycle=cycle,
        kind="spec",
        subject=subject,
        packet="# s\n",
        digest=digest,
        files=files,
        accepted=list(accepted),
        **kwargs,
    )
    ident = "spec" if not subject else f"spec.{subject}"
    if approve:
        decisions.settle_decision(root, f"{ident}@{cycle}", "approve", [], "", "s")


def _verify_closure(root, cycle, workflow, subject, proven):
    from vsdd.state import cycles

    def mutate(record):
        record[PROVEN_KEY] = list(proven)

    return cycles.closure_update(root, cycle, workflow, subject, mutate)


def test_artifact_locked_examples(tmp_path):
    root = fx.make_project(tmp_path)
    adr = ".factory/specs/architecture/decisions/ADR-001.md"
    adr_path = root / adr
    adr_path.parent.mkdir(parents=True, exist_ok=True)
    adr_path.write_text("---\nid: ADR-001\ntitle: A\n---\n\n# ADR-001\n", encoding="utf-8")

    # In no decision's accepted: F.
    assert decisions.artifact_locked(root, adr) is False

    # In an open decision's accepted: F.
    _accepting_spec(root, fx.CYCLE, accepted=["ADR-001"], approve=False)
    assert decisions.artifact_locked(root, adr) is False

    # In an approved decision's accepted: T.
    fx.approve_spec(root, accepted=["ADR-001"])
    assert decisions.artifact_locked(root, adr) is True

    # In an approved one of a closed cycle while the latest decision is open:
    # T — frozen is for good (decision D3).
    fx.open_cycle(root, "product-2")
    _accepting_spec(
        root, "product-2", accepted=["ADR-010"], now="2026-02-01T00:00:00Z"
    )
    adr10 = ".factory/specs/architecture/decisions/ADR-010.md"
    (root / adr10).write_text("---\nid: ADR-010\ntitle: B\n---\n\n# B\n", encoding="utf-8")
    _close_cycle(root, "product-2")
    _accepting_spec(root, "product-1", accepted=[], now="2026-03-01T00:00:00Z", subject="rev2")
    assert decisions.artifact_locked(root, adr10) is True

    # The properties: a verify closure's proven list, and _standing's import.
    vp = ".factory/specs/architecture/properties/VP-001.md"
    (root / vp).parent.mkdir(parents=True, exist_ok=True)
    (root / vp).write_text("---\nid: VP-001\ntitle: P\n---\n\n# P\n", encoding="utf-8")
    assert decisions.artifact_locked(root, vp) is False  # in none: F
    _verify_closure(root, fx.CYCLE, "verify", "", ["VP-001"])
    assert decisions.artifact_locked(root, vp) is True

    vp2 = ".factory/specs/architecture/properties/VP-002.md"
    (root / vp2).parent.mkdir(parents=True, exist_ok=True)
    (root / vp2).write_text("---\nid: VP-002\ntitle: Q\n---\n\n# Q\n", encoding="utf-8")
    _verify_closure(root, "_standing", "import", "", ["VP-002"])
    assert decisions.artifact_locked(root, vp2) is True

    # A done story: a story closure with delivery.merged_sha in any cycle.
    story = ".factory/stories/E-1/S-1.01.md"
    (root / story).parent.mkdir(parents=True, exist_ok=True)
    (root / story).write_text("---\nid: S-1.01\ntitle: S\n---\n\n# S\n", encoding="utf-8")
    assert decisions.artifact_locked(root, story) is False  # no closure: F
    from vsdd.state import cycles

    def without_merged_sha(record):
        record["delivery"] = {"state": "merged"}

    cycles.closure_update(root, fx.CYCLE, "story", "S-1.01", without_merged_sha)
    assert decisions.artifact_locked(root, story) is False  # without merged_sha: F

    def with_merged_sha(record):
        record["delivery"] = {"state": "merged", "merged_sha": "0123456789abcdef"}

    cycles.closure_update(root, "product-2", "story", "S-1.01", with_merged_sha)
    _close_cycle(root, "product-2")
    assert decisions.artifact_locked(root, story) is True  # a closed cycle: T

    # A contract is not one of the frozen kinds: F.
    contract = ".factory/specs/product/contracts/1.00/BC-1.00.001.md"
    (root / contract).parent.mkdir(parents=True, exist_ok=True)
    (root / contract).write_text("# BC\n", encoding="utf-8")
    assert decisions.artifact_locked(root, contract) is False

    # The same answers under a live amendment: frozen whatever the amendment.
    _begin(root, AMEND_SESSION, amendment=True)
    assert decisions.artifact_locked(root, adr) is True
    assert decisions.artifact_locked(root, vp) is True
    assert decisions.artifact_locked(root, story) is True


def test_reads_no_spec_file(tmp_path, monkeypatch):
    """The predicates read no specification file: the answers stand while the
    digest reader explodes (decision D1 — the stored status, never the
    digest)."""
    from vsdd.state import digests

    root = fx.make_project(tmp_path)
    fx.approve_spec(root, accepted=["ADR-001"])
    adr = ".factory/specs/architecture/decisions/ADR-001.md"
    (root / adr).parent.mkdir(parents=True, exist_ok=True)
    (root / adr).write_text("---\nid: ADR-001\ntitle: A\n---\n", encoding="utf-8")
    plain_locked = decisions.spec_locked(root)
    plain_artifact = decisions.artifact_locked(root, adr)

    def boom(*args, **kwargs):
        raise RuntimeError("the predicate must not compute a digest")

    monkeypatch.setattr(digests, "digest", boom)
    monkeypatch.setattr(digests, "spec_digest", boom)
    assert decisions.spec_locked(root) is plain_locked is True
    assert decisions.artifact_locked(root, adr) is plain_artifact is True


def test_cannot_measure_raises(tmp_path):
    """A record the answer must read, corrupt: ``StoreCorrupt`` with the
    path — nothing else leaves the predicates (plan records-locks 5.1)."""
    root = fx.make_project(tmp_path)
    fx.approve_spec(root)
    begun = _begin(root, AMEND_SESSION, amendment=True)

    # A corrupt decision record.
    decision_path = root / ".factory" / "cycles" / fx.CYCLE / "decisions" / "spec.json"
    saved = decision_path.read_bytes()
    decision_path.write_text("{ not json", encoding="utf-8")
    with pytest.raises(StoreCorrupt) as exc:
        decisions.spec_locked(root)
    assert "spec.json" in str(exc.value)
    decision_path.write_bytes(saved)  # restored: the later blocks still reach the runs

    # A corrupt run record.
    run_path = root / ".factory" / "local" / "runs" / begun["run"]["id"] / "run.json"
    saved_run = run_path.read_bytes()
    run_path.write_text("{ not json", encoding="utf-8")
    with pytest.raises(StoreCorrupt):
        decisions.spec_locked(root)
    run_path.write_bytes(saved_run)  # restored: the lock block still reaches the runs

    # A corrupt lock file.
    lock_path = root / ".factory" / "local" / "lock.json"
    lock_path.write_text("{ not json", encoding="utf-8")
    with pytest.raises(StoreCorrupt):
        decisions.spec_locked(root)
    lock_path.unlink()

    # A corrupt closure record: the property's answer must read it.
    vp = ".factory/specs/architecture/properties/VP-001.md"
    (root / vp).parent.mkdir(parents=True, exist_ok=True)
    (root / vp).write_text("---\nid: VP-001\ntitle: P\n---\n", encoding="utf-8")
    _verify_closure(root, fx.CYCLE, "verify", "", ["VP-001"])
    closure_path = root / ".factory" / "cycles" / fx.CYCLE / "units" / "verify.json"
    closure_path.write_text("{ not json", encoding="utf-8")
    with pytest.raises(StoreCorrupt) as exc:
        decisions.artifact_locked(root, vp)
    assert "verify.json" in str(exc.value)


def test_path_forms(tmp_path):
    """``..`` and a symlinked root normalise away to the plain path's answer;
    a path outside the project and an unsafe stem give ``False`` (plan
    records-locks 5.1, 5.4)."""
    root = fx.make_project(tmp_path)
    fx.approve_spec(root, accepted=["ADR-001"])
    adr = ".factory/specs/architecture/decisions/ADR-001.md"
    (root / adr).parent.mkdir(parents=True, exist_ok=True)
    (root / adr).write_text("---\nid: ADR-001\ntitle: A\n---\n", encoding="utf-8")

    dotted = ".factory/specs/architecture/../architecture/decisions/ADR-001.md"
    assert decisions.artifact_locked(root, dotted) is True
    assert decisions.artifact_locked(root, root / dotted) is True

    link = Path(tmp_path) / "linked"
    link.symlink_to(root)
    assert decisions.artifact_locked(link, adr) is True

    outside = Path(tmp_path) / "outside.md"
    outside.write_text("---\nid: ADR-001\ntitle: A\n---\n", encoding="utf-8")
    assert decisions.artifact_locked(root, outside) is False
    assert decisions.artifact_locked(root, "../escape.md") is False

    spaced = ".factory/specs/architecture/decisions/ADR-00 1.md"
    (root / ".factory/specs/architecture/decisions" / "ADR-00 1.md").write_text(
        "---\nid: ADR-001\ntitle: A\n---\n", encoding="utf-8"
    )
    assert decisions.artifact_locked(root, spaced) is False
    starred = ".factory/specs/architecture/decisions/ADR-00*1.md"
    (root / ".factory/specs/architecture/decisions" / "ADR-00*1.md").write_text(
        "---\nid: ADR-001\ntitle: A\n---\n", encoding="utf-8"
    )
    assert decisions.artifact_locked(root, starred) is False

    # A stem the store's segment grammar refuses is not locked, whatever
    # characters the spot-check of two misses: every one of these classifies
    # as a story, and each would raise StoreRefused('unsafe_id') out of the
    # closure read were the answer not given here (promise 3.1; finding
    # WR-records-locks-3). story_done answers the refusal itself — its own
    # guard, held apart from the path's (finding WR-records-locks-3, round 2).
    story_dir = root / ".factory" / "stories" / "E-1"
    story_dir.mkdir(parents=True, exist_ok=True)
    for stem in ("S-a..b", "S-é", "S-1'x", "S-1#x", "S-1.01~", "S-(1)"):
        (story_dir / f"{stem}.md").write_text(
            "---\nid: x\ntitle: x\n---\n\n# s\n", encoding="utf-8"
        )
        assert decisions.artifact_locked(root, f".factory/stories/E-1/{stem}.md") is False, stem
        assert decisions.story_done(root, stem) is False, stem

    # The placement guard is held on an adr path too, whose stem the segment
    # grammar refuses while the kind still classifies the file: the stem
    # stands in an approved spec decision's `accepted`, and the answer is
    # False by promise 3.1, never a StoreRefused (finding
    # WR-records-locks-3, round 2: dropping the guard gives True here).
    tilde = ".factory/specs/architecture/decisions/ADR-1~.md"
    (root / ".factory/specs/architecture/decisions" / "ADR-1~.md").write_text(
        "---\nid: ADR-1~\ntitle: T\n---\n", encoding="utf-8"
    )
    fx.open_cycle(root, "tilde-cycle")
    fx.approve_spec(root, "tilde-cycle", accepted=["ADR-1~"])
    assert decisions.artifact_locked(root, tilde) is False
    assert decisions.accepted_records(root) >= frozenset({"ADR-1~"})


def test_frozen_kinds_tie(tmp_path):
    """Every shipped kind name ``FROZEN_KINDS`` holds is a row of the policy
    table, every locked row is a frozen kind, and the three names are
    exactly the plan's (plan records-locks 7, `frozen_kinds_tie`). The
    shipped table carries `lock = "done"` on the story row only so far: the
    adr and verification-property cells are the policy package's to add
    (finding WR-records-locks-10, extra-widen-records-locks-fix.json), and
    when they land the first assertion below tightens to
    ``locked_rows == set(FROZEN_KINDS)`` — the plan's two-way tie."""
    table = load_policy("artifacts")
    locked_rows = {
        kind
        for kind, row in table.items()
        if isinstance(row, dict) and row.get("lock", "spec") != "spec"
    }
    assert locked_rows <= set(FROZEN_KINDS)
    # flags-core adds the flag kind's computed state (its row's lock cell).
    assert set(FROZEN_KINDS) == {"adr", "verification-property", "story", "flag"}
    for kind in FROZEN_KINDS:
        assert kind in table, kind
    for kind in locked_rows:
        assert kind in FROZEN_KINDS, kind
