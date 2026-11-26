"""The ``release`` digest (plan records-locks 3.2 and 7; topics/digests.md
"For ``release``, the digest is the commit"). The whole commit id the record's
``ref`` names; stale when it names another commit, cannot be read, or is
missing."""

from __future__ import annotations

import pytest

import tests.unit.state_fixtures as fx
from vsdd.state import decisions, digests
from vsdd.state.store import StoreRefused


def _branch_head(root, branch):
    return fx.git_out(root, "rev-parse", "refs/heads/" + branch).strip()


def test_release_digest(tmp_path):
    root = fx.make_project(tmp_path, remote=True)
    ref = "refs/heads/develop"
    commit = _branch_head(root, "develop")

    # The whole 40-digit commit id the ref names.
    assert digests.release_digest(root, ref) == commit
    assert len(commit) == 40

    # bad_ref: anything that is not an ordinary refs/ name, and ..
    for bad in ("develop", "refs/heads/../evil", "refs/", "heads/develop",
                "refs/heads/x y", ""):
        with pytest.raises(StoreRefused) as exc:
            digests.release_digest(root, bad)
        assert exc.value.code == "bad_ref"

    # digest_missing_ref: a well-formed ref git cannot resolve.
    with pytest.raises(StoreRefused) as exc:
        digests.release_digest(root, "refs/heads/no-such-branch")
    assert exc.value.code == "digest_missing_ref"


def test_open_needs_ref_and_commit(tmp_path):
    root = fx.make_project(tmp_path, remote=True)
    commit = _branch_head(root, "develop")

    # Without ref and a whole commit id: bad_digest, and nothing written —
    # no record, no packet.
    for kwargs in (
        {},
        {"ref": "refs/heads/develop"},
        {"ref": "refs/heads/develop", "digest": "abc123"},
        {"digest": commit},
        {"ref": "develop", "digest": commit},
    ):
        with pytest.raises(StoreRefused) as exc:
            decisions.decision_open(
                root, cycle=fx.CYCLE, kind="release", packet="# R\n", **kwargs
            )
        assert exc.value.code == "bad_digest"
    directory = root / ".factory" / "cycles" / fx.CYCLE / "decisions"
    assert not directory.exists() or not list(directory.glob("release.*"))

    # The well-formed open: the record carries ref and digest.
    record = fx.open_release(root)
    assert record["ref"] == "refs/heads/develop"
    assert record["digest"] == commit
    assert decisions.decision_read(root, "release")["status"] == "open"


def test_staleness_examples(tmp_path, monkeypatch):
    """Ref at the digest: ``open`` settles and stays ``approved``; one commit
    on, ref deleted or no ``ref``: ``stale``, the stored status still
    ``approved``; settling a ``spec`` decision starts no process (the release
    branch reads no digest file)."""
    root = fx.make_project(tmp_path, remote=True)
    fx.open_release(root)
    assert decisions.decision_status(root, "release") == "open"  # ref at the digest
    decisions.settle_decision(root, "release", "approve", [], "", "s")
    assert decisions.decision_status(root, "release") == "approved"

    # One commit on: stale on the read, the stored status still approved.
    fx.git(root, "commit", "--allow-empty", "-qm", "the release moves on")
    assert decisions.decision_status(root, "release") == "stale"
    assert decisions.decision_read(root, "release")["status"] == "approved"

    # The ref deleted: stale.
    ref = "refs/tags/gone"
    fx.git(root, "tag", "gone")
    from vsdd.state import digests as dg

    record = decisions.decision_read(root, "release")
    stale = dict(record)
    stale["ref"] = ref
    from vsdd.state.store import write_record

    write_record(
        root / ".factory" / "cycles" / fx.CYCLE / "decisions" / "release.json",
        stale,
        cap=4_000,
        schema="decision-record",
    )
    fx.git(root, "tag", "-d", "gone")
    assert decisions.decision_status(root, "release") == "stale"
    assert decisions.decision_read(root, "release")["status"] == "approved"

    # No ``ref`` in the record: stale.
    stale = dict(decisions.decision_read(root, "release"))
    stale.pop("ref")
    write_record(
        root / ".factory" / "cycles" / fx.CYCLE / "decisions" / "release.json",
        stale,
        cap=4_000,
        schema="decision-record",
    )
    assert decisions.decision_status(root, "release") == "stale"

    # A settled release cannot be settled again either way (settle_decision
    # refuses it while it reads stale).

    # A spec settle starts no release digest measurement: the release branch
    # of the staleness check does not run for other kinds.
    calls = []
    original = digests.release_digest

    def counted(*args, **kwargs):
        calls.append(args)
        return original(*args, **kwargs)

    monkeypatch.setattr(digests, "release_digest", counted)
    decisions.decision_open(root, cycle=fx.CYCLE, kind="spec", packet="# S\n")
    decisions.settle_decision(root, "spec", "approve", [], "", "s")
    assert calls == []  # no release measurement on a spec settle
