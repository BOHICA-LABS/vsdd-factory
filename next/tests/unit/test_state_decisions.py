"""The decision store (plan records.md 7): the grammar's seven lines, the
kinds table, resolution preference, every settle refusal in order, the one
meaning of "the specification is approved", the refused settlement's
take-back of its unpublished id (ORCH-572), and the interrupted settlement
that keeps its id listed (co-final-product-48-C1-1)."""

from __future__ import annotations

import errno
import os
import re
import tomllib
from pathlib import Path

import pytest

from tests.design import design_path

from .state_fixtures import make_project, open_release, spec_file
from vsdd.state import decisions, digests
from vsdd.state.requests import requests_list
from vsdd.state.gitrun import git as _REAL_GIT
from vsdd.state.store import DecisionRefused, StoreRefused

DECISION_KINDS = design_path("tables/decision-kinds.toml")




def test_grammar():
    # The seven parser fixtures of rules/decisions.md, one per line.
    assert decisions.parse_decide(["spec", "approve", "variant=B", "topology=split"]) == (
        "spec",
        "approve",
        [("variant", "B"), ("topology", "split")],
        "",
    )
    assert decisions.parse_decide(["spec", "revise", "stage=contracts", "--", "cover the offline case"]) == (
        "spec",
        "revise",
        [("stage", "contracts")],
        "cover the offline case",
    )
    assert decisions.parse_decide(["ideas", "select", "pursue=ID-003,ID-007", "reject=ID-004"]) == (
        "ideas",
        "select",
        [("pursue", "ID-003,ID-007"), ("reject", "ID-004")],
        "",
    )
    assert decisions.parse_decide([
        "finding.S-7.04", "waive", "key=code:src/auth.rs:lockout",
        "key=test:tests/auth.rs:lockout_race", "--", "accepted for the beta",
    ]) == (
        "finding.S-7.04",
        "waive",
        [("key", "code:src/auth.rs:lockout"), ("key", "test:tests/auth.rs:lockout_race")],
        "accepted for the beta",
    )
    assert decisions.parse_decide(["finding.W-02", "waive-coverage", "item=AC-3", "--", "covered by the manual check"]) == (
        "finding.W-02",
        "waive-coverage",
        [("item", "AC-3")],
        "covered by the manual check",
    )
    assert decisions.parse_decide(["blocked.S-7.04", "open-spike", "name=lockout-timing"]) == (
        "blocked.S-7.04",
        "open-spike",
        [("name", "lockout-timing")],
        "",
    )
    assert decisions.parse_decide(["release", "hold", "--", "wait for the security fix"]) == (
        "release",
        "hold",
        [],
        "wait for the security fix",
    )
    # A qualified id is one token; a repeated key survives as typed pairs.
    ident, choice, pairs, note = decisions.parse_decide(["release@hotfix-1.2.1", "hold", "--", "later"])
    assert (ident, choice, note) == ("release@hotfix-1.2.1", "hold", "later")

    # A positional value refuses; so does a malformed key and an empty value.
    with pytest.raises(StoreRefused) as exc:
        decisions.parse_decide(["release", "approve", "B"])
    assert exc.value.code == "bad_grammar"
    with pytest.raises(StoreRefused):
        decisions.parse_decide(["release", "approve", "Variant=big"])
    with pytest.raises(StoreRefused):
        decisions.parse_decide(["release", "approve", "variant="])
    with pytest.raises(StoreRefused):
        decisions.parse_decide(["release"])


def test_kinds_table():
    assert len(decisions.KINDS) == 9
    for kind, groups in decisions.KINDS.items():
        assert set(groups) == {"approved", "revise", "rejected"}, kind
        for status, choices in groups.items():
            for choice in choices:
                assert choice.status == status, (kind, choice.verb)
    # The mapping of topic decisions, spot-checked on every verb that appears.
    verbs = {
        "approve": "approved",
        "hold": "revise",
        "drop": "rejected",
        "reject": "rejected",
        "descope": "rejected",
        "waive": "approved",
        "waive-coverage": "approved",
        "direct": "revise",
        "amend": "approved",
        "open-spike": "approved",
        "skip": "approved",
        "retry": "approved",
        "select": "approved",
        "revise": "revise",
        "not-a-gap": "revise",
    }
    seen: dict[str, str] = {}
    for kind, groups in decisions.KINDS.items():
        for status, choices in groups.items():
            for choice in choices:
                seen[choice.verb] = status
    assert seen == verbs
    # amend and open-spike settle, with their request files (P3OPS-14
    # part 1): the two choices this wave built, named — not a listing pin a
    # later unit's addition would break (WR-survey-story-15).
    built_verbs = {
        (kind, choice.verb)
        for kind, groups in decisions.KINDS.items()
        for choices in groups.values()
        for choice in choices
        if choice.built
    }
    assert {("spec-gap", "amend"), ("blocked", "open-spike")} <= built_verbs


def test_not_built_choice_refuses(tmp_path, monkeypatch):
    """The general ``not_built`` guard of ``settle_decision``
    (WR-survey-story-15): a choice declared ``built=False`` refuses, hidden
    in its packet or not."""
    from vsdd.state.decisions import Choice, KINDS

    root = make_project(tmp_path)
    from vsdd.state.decisions import decision_open

    decision_open(root, cycle="product-1", kind="brief", packet="# the brief")
    monkeypatch.setitem(
        KINDS, "brief", {"approved": (Choice(verb="approve", status="approved",
                                       built=False),),
                         "revise": (), "rejected": ()}
    )
    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(root, "brief@product-1", "approve", [], "", "sess-x")
    assert exc.value.code == "not_built"
    assert decisions.decision_read(root, "brief@product-1")["status"] == "open"


def test_kinds_packet_over_cap(tmp_path):
    root = make_project(tmp_path)
    with pytest.raises(StoreRefused) as exc:
        open_release(root, packet="# Packet\n" + "x" * 13_000)
    assert exc.value.code == "over_cap"
    written = root / ".factory" / "cycles" / "product-1" / "decisions"
    assert not (written / "release.json").exists(), "the record rides with the packet"
    assert not (written / "release.md").exists()


def test_packet_written_before_the_record(tmp_path, monkeypatch):
    """The packet goes first, and the record is the commit point: a packet
    write killed between the two leaves no open record (S3R-records-20)."""
    root = make_project(tmp_path)
    from vsdd.state import store

    real = store.write_via_tmp

    def killing(path, data):
        if str(path).endswith(".md"):
            raise RuntimeError("killed between packet and record")
        return real(path, data)

    monkeypatch.setattr(store, "write_via_tmp", killing)
    with pytest.raises(RuntimeError):
        open_release(root)
    monkeypatch.undo()

    directory = root / ".factory" / "cycles" / "product-1" / "decisions"
    assert not (directory / "release.md").exists()
    assert not (directory / "release.json").exists(), "no open record without its packet"
    with pytest.raises(StoreRefused) as exc:
        decisions.decision_read(root, "release")
    assert exc.value.code == "unknown"


def test_resolve_prefers_open(tmp_path):
    root = make_project(tmp_path)
    open_release(root)
    settled = root / ".factory" / "cycles" / "product-1" / "decisions" / "release.json"
    record = decisions.decision_read(root, "release")
    assert record["status"] == "open"

    # A second open cycle: one open among two is found; two open are ambiguous.
    cycles_dir = root / ".factory" / "cycles"
    (cycles_dir / "hotfix-2").mkdir(parents=True, exist_ok=True)
    (cycles_dir / "hotfix-2" / "cycle.json").write_text(
        '{"id": "hotfix-2", "kind": "hotfix", "title": "Hotfix", "route": "", '
        '"opened": "2026-11-24T09:00:00Z", "baseline": "", "request": "CR-001"}',
        encoding="utf-8",
    )
    import json

    open_record = json.loads(settled.read_text(encoding="utf-8"))
    second = cycles_dir / "hotfix-2" / "decisions" / "release.json"
    second.parent.mkdir(parents=True, exist_ok=True)

    settled_record = dict(open_record, status="approved", choice="approve", settled="2026-11-24T10:00:00Z",
                          settled_by="terminal", settled_by_session="")
    second.write_text(json.dumps(settled_record), encoding="utf-8")
    cycle, _ = decisions.resolve_decision(root, "release")
    assert cycle == "product-1"

    settled_record = dict(open_record)
    second.write_text(json.dumps(settled_record), encoding="utf-8")
    with pytest.raises(DecisionRefused) as exc:
        decisions.resolve_decision(root, "release")
    assert exc.value.code == "ambiguous"
    assert sorted(exc.value.choices) == ["release@hotfix-2", "release@product-1"]

    # Nothing anywhere is unknown.
    with pytest.raises(StoreRefused) as exc:
        decisions.resolve_decision(root, "plan")
    assert exc.value.code == "unknown"
    # As written: id@cycle.
    cycle, bare = decisions.resolve_decision(root, "release@hotfix-2")
    assert (cycle, bare) == ("hotfix-2", "release")


def test_settle(tmp_path, monkeypatch):
    root = make_project(tmp_path)
    open_release(root)

    # Settling runs no git, but for the one `git rev-parse` a release
    # decision's staleness needs (records/decision.md; plan records-locks 2).
    rev_parses = []

    def one_rev_parse(cwd, *args, **kwargs):
        if args and args[0] == "rev-parse":
            rev_parses.append(args)
            return _REAL_GIT(cwd, *args, **kwargs)
        raise AssertionError(f"settle_decision ran git {args}")

    monkeypatch.setattr("vsdd.state.gitrun.git", one_rev_parse)
    monkeypatch.setattr("vsdd.state.store.git", one_rev_parse)

    # Refusals, in order: unknown, ambiguous, not_open, stale, bad_choice,
    # bad_key, note_required, bad_name.
    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(root, "plan", "approve", {}, "", "")
    assert exc.value.code == "unknown"

    # A settle that must judge a `release` decision's staleness reads the
    # ref once, with the one rev-parse of the exact form records/decision.md
    # names: "but one `git rev-parse` for a `release` decision" (finding
    # WR-records-locks-4). The staleness is judged before the choice.
    release_rev_parse = ("rev-parse", "--verify", "--quiet", "refs/heads/develop^{commit}")

    with pytest.raises(DecisionRefused) as exc:
        decisions.settle_decision(root, "release", "nonsense", {}, "", "")
    assert exc.value.code == "bad_choice"
    assert "approve" in exc.value.choices
    assert rev_parses == [release_rev_parse], rev_parses

    rev_parses.clear()
    settled = decisions.settle_decision(root, "release", "approve", {}, "", "")
    assert settled["status"] == "approved"
    assert rev_parses == [release_rev_parse], rev_parses
    # Settling again is refused: not_open.
    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(root, "release", "approve", {}, "", "")
    assert exc.value.code == "not_open"
    assert decisions.decision_read(root, "release")["status"] == "approved"

    # A brief decision needs its note; direct carries guidance.
    decisions.decision_open(root, cycle="product-1", kind="brief", packet="# Brief\n")
    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(root, "brief", "revise", {}, "", "")
    assert exc.value.code == "note_required"

    # A finding waive needs its key.
    decisions.decision_open(root, cycle="product-1", kind="finding", packet="# Finding\n", subject="S-7.04")
    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(root, "finding.S-7.04", "waive", {}, "note", "")
    assert exc.value.code == "bad_key"

    # spec-gap amend settles, with its request file (P3OPS-14 part 1).
    decisions.decision_open(root, cycle="product-1", kind="spec-gap", packet="# Gap\n")
    settled = decisions.settle_decision(root, "spec-gap", "amend", {}, "", "")
    assert settled["status"] == "approved" and settled["choice"] == "amend"
    amendment = requests_list(root, kind="amendment")
    assert amendment and amendment[0]["decision"] == "spec-gap"
    assert amendment[0]["status"] == "active"

    # Stale: a spec decision whose file changed since it was opened.
    spec_file(root, ".factory/specs/product/prd.md", "# PRD v1\n")
    digest, files = digests.spec_digest(root)
    decisions.decision_open(
        root, cycle="product-1", kind="spec", packet="# Spec\n", digest=digest, files=files
    )
    # An unrelated edit (not in the file set) does not stale it.
    settled = decisions.settle_decision(
        root, "spec", "approve", {"variant": "B"}, "ship it", "sess-1"
    )
    assert settled["status"] == "approved"
    assert settled["settled_by"] == "session"  # a session id was given
    assert settled["values"] == {"variant": "B"}
    # A repeated key is stored as its values joined by one space.
    decisions.decision_open(root, cycle="product-1", kind="finding", packet="# F\n", subject="W-1")
    joined = decisions.settle_decision(
        root, "finding.W-1", "waive", [("key", "a:b:c"), ("key", "d:e:f")], "because", ""
    )
    assert joined["values"] == {"key": "a:b:c d:e:f"}
    assert joined["settled_by"] == "terminal"  # no session id: the person's terminal

    # Combined refusals hold the promised order: not_open before bad_choice,
    # stale before bad_choice, bad_choice before bad_key, bad_key before
    # note_required.
    with pytest.raises(StoreRefused) as exc:  # release is settled by now: not_open
        decisions.settle_decision(root, "release", "nonsense", {"junk": "x"}, "", "")
    assert exc.value.code == "not_open"

    spec_file(root, ".factory/specs/product/prd.md", "# PRD moved on\n")
    digest, files = digests.spec_digest(root)
    decisions.decision_open(
        root, cycle="product-1", kind="spec", packet="# Spec\n", digest=digest, files=files
    )
    spec_file(root, ".factory/specs/product/prd.md", "# PRD moved on again\n")
    with pytest.raises(StoreRefused) as exc:  # the second spec decision is stale now
        decisions.settle_decision(root, "spec", "nonsense", {}, "", "")
    assert exc.value.code == "stale", "stale is refused before the choice is judged"

    decisions.decision_open(root, cycle="product-1", kind="brief", packet="# Brief\n")
    with pytest.raises(StoreRefused) as exc:  # bad_choice before bad_key
        decisions.settle_decision(root, "brief", "nonsense", {"junk": "x"}, "", "")
    assert exc.value.code == "bad_choice"
    with pytest.raises(StoreRefused) as exc:  # bad_key before note_required
        decisions.settle_decision(root, "brief", "revise", {"junk": "x"}, "", "")
    assert exc.value.code == "bad_key"


def test_settle_stale_after_edit(tmp_path):
    root = make_project(tmp_path)
    spec_file(root, ".factory/specs/product/prd.md", "# PRD v1\n")
    digest, files = digests.spec_digest(root)
    decisions.decision_open(
        root, cycle="product-1", kind="spec", packet="# Spec\n", digest=digest, files=files
    )
    # One file differs.
    spec_file(root, ".factory/specs/product/prd.md", "# PRD v2\n")
    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(root, "spec", "approve", {}, "", "")
    assert exc.value.code == "stale"
    assert decisions.decision_status(root, "spec") == "stale"


def test_spec_approved(tmp_path):
    root = make_project(tmp_path)
    ok, detail = decisions.spec_approved(root)
    assert (ok, detail) == (False, "no spec decision")

    spec_file(root, ".factory/specs/product/prd.md", "# PRD v1\n")
    digest, files = digests.spec_digest(root)
    decisions.decision_open(
        root, cycle="product-1", kind="spec", packet="# Spec\n", digest=digest, files=files
    )
    ok, detail = decisions.spec_approved(root)
    assert (ok, detail) == (False, "open")

    decisions.settle_decision(root, "spec", "approve", {}, "", "")
    assert decisions.spec_approved(root) == (True, "")

    # A contract edit stales the approval; a brief or guidance edit does not.
    spec_file(root, ".factory/specs/product/prd.md", "# PRD v2\n")
    assert decisions.spec_approved(root) == (False, "stale")

    spec_file(root, ".factory/specs/product/prd.md", "# PRD v3\n")
    spec_file(root, ".factory/specs/architecture/SS-01.md", "# Edited after\n")
    digest, files = digests.spec_digest(root)
    fresh = decisions.decision_read(root, "spec")
    # Re-open a fresh spec decision for the edited set, approve it, then edit
    # only the brief and the guidance: neither makes the approval stale.
    decisions.decision_open(
        root, cycle="product-1", kind="spec", packet="# Spec\n", digest=digest, files=files
    )
    decisions.settle_decision(root, "spec", "approve", {}, "", "")
    spec_file(root, ".factory/specs/product/brief.md", "# Brief, changed\n")
    spec_file(root, ".factory/specs/architecture/conventions.md", "# Conventions, changed\n")
    spec_file(root, ".factory/specs/architecture/review-rules.md", "# Review rules, changed\n")
    assert decisions.spec_approved(root) == (True, "")
    del fresh


def test_topology_values_and_repetition(tmp_path):
    """Topology is single or split; only key and item may repeat; both refuse
    bad_key (probe: topology=banana variant=a variant=b was settled)."""
    root = make_project(tmp_path)
    spec_file(root, ".factory/specs/product/prd.md", "# PRD v1\n")
    digest, files = digests.spec_digest(root)
    decisions.decision_open(
        root, cycle="product-1", kind="spec", packet="# Spec\n", digest=digest, files=files
    )

    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(
            root, "spec", "approve", {"topology": "banana", "variant": "a b"}, "", ""
        )
    assert exc.value.code == "bad_key"
    assert "single" in exc.value.args[0] and "split" in exc.value.args[0]

    # A non-repeatable key refuses to repeat; key and item may.
    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(
            root, "spec", "approve", [("variant", "a"), ("variant", "b")], "", ""
        )
    assert exc.value.code == "bad_key"
    settled = decisions.settle_decision(root, "spec", "approve", {"topology": "split"}, "", "")
    assert settled["values"] == {"topology": "split"}

    decisions.decision_open(root, cycle="product-1", kind="finding", packet="# F\n", subject="R")
    ok = decisions.settle_decision(
        root, "finding.R", "waive", [("key", "a:1"), ("key", "b:2")], "why", ""
    )
    assert ok["values"]["key"] == "a:1 b:2"
    decisions.decision_open(root, cycle="product-1", kind="finding", packet="# C\n", subject="Q")
    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(
            root, "finding.Q", "waive-coverage", [("key", "a:1"), ("key", "b:2")], "why", ""
        )
    assert exc.value.code == "bad_key"  # waive-coverage takes item, not key


def test_blocked_reason_gates(tmp_path):
    """open-spike is for spike_limit, skip for environment; a reason outside
    the four refuses at open (probe: skip settled a stuck decision)."""
    root = make_project(tmp_path)
    with pytest.raises(StoreRefused) as exc:
        decisions.decision_open(
            root, cycle="product-1", kind="blocked", packet="# B\n", reason="nonsense-reason"
        )
    assert exc.value.code == "bad_reason"
    for reason in ("spike_limit", "environment", "stuck", "reviewer"):
        decisions.decision_open(
            root, cycle="product-1", kind="blocked", packet="# B\n", subject=reason, reason=reason
        )

    # A stuck decision refuses skip and open-spike; retry is always there.
    with pytest.raises(DecisionRefused) as exc:
        decisions.settle_decision(root, "blocked.stuck", "skip", {}, "", "")
    assert exc.value.code == "bad_choice"
    with pytest.raises(DecisionRefused) as exc:
        decisions.settle_decision(
            root, "blocked.spike_limit", "skip", {}, "", ""
        )
    assert exc.value.code == "bad_choice"
    settled = decisions.settle_decision(root, "blocked.stuck", "retry", {}, "", "")
    assert settled["status"] == "approved"

    # The environment decision skips only when its step was marked one the
    # script may leave out (ORCH-206: the decision record's `skips` field,
    # written from the detail at open; nothing marks one without it, and
    # the refusal is the packet's own words); the spike_limit one passes the
    # reason gate for open-spike, whose settlement writes the spike request
    # (P3OPS-14 part 1: the request follows the record).
    with pytest.raises(DecisionRefused) as exc:
        decisions.settle_decision(root, "blocked.environment", "skip", {}, "", "")
    assert exc.value.code == "bad_choice"
    assert "the script may leave out" in str(exc.value)
    decisions.decision_open(
        root, cycle="product-1", kind="blocked", packet="# O\n", subject="optional",
        reason="environment", skips=True,
    )
    settled = decisions.settle_decision(root, "blocked.optional", "skip", {}, "", "")
    assert settled["choice"] == "skip"
    decisions.decision_open(
        root, cycle="product-1", kind="blocked", packet="# S\n", subject="twice",
        reason="spike_limit",
    )
    settled = decisions.settle_decision(
        root, "blocked.twice", "open-spike", {"name": "lockout-timing"}, "", ""
    )
    assert settled["choice"] == "open-spike"
    spike_requests = [
        item for item in requests_list(root, kind="spike")
        if item["decision"] == "blocked.twice"
    ]
    assert spike_requests and spike_requests[0]["status"] == "active"
    # The reason gate holds before the choice is judged: skip on a
    # spike_limit record is
    # refused as bad_choice, not not_built.
    with pytest.raises(DecisionRefused) as exc:
        decisions.settle_decision(
            root, "blocked.spike_limit", "skip", {}, "", ""
        )
    assert exc.value.code == "bad_choice"


def test_closed_cycles_are_not_searched(tmp_path):
    """A bare id resolves over the open cycles and _standing only (decision
    D9): a closed cycle's copy stays out, so a settled release there never
    makes the bare read ambiguous."""
    import json

    root = make_project(tmp_path)
    cycles_dir = root / ".factory" / "cycles"
    # product-1 is open and holds an open release; hotfix-1.2 and hotfix-2
    # are closed by their cycle records and each holds a release too.
    open_release(root)
    for closed, seed in (("hotfix-1.2", "a"), ("hotfix-2", "b")):
        (cycles_dir / closed).mkdir(parents=True, exist_ok=True)
        (cycles_dir / closed / "cycle.json").write_text(
            json.dumps(
                {
                    "id": closed, "kind": "hotfix", "title": closed, "route": "",
                    "opened": "2026-11-01T09:00:00Z", "baseline": "", "request": "CR-1",
                    "closed": "2026-11-20T09:00:00Z",
                }
            ),
            encoding="utf-8",
        )
        open_release(root, cycle=closed, packet=f"# R {seed}\n")

    # A bare id found only in a CLOSED cycle is unknown, not resolved there.
    decisions.decision_open(root, cycle="hotfix-1.2", kind="plan", packet="# P\n")
    with pytest.raises(StoreRefused) as exc:
        decisions.resolve_decision(root, "plan")
    assert exc.value.code == "unknown"

    # Two closed copies and one open: the bare read takes the open one.
    decisions.settle_decision(root, "release@hotfix-1.2", "approve", {}, "", "")
    decisions.settle_decision(root, "release@hotfix-2", "approve", {}, "", "")
    decisions.settle_decision(root, "release", "approve", {}, "", "")
    cycle, bare = decisions.resolve_decision(root, "release")
    assert (cycle, bare) == ("product-1", "release")

    # The bare read of release stays unambiguous after the cycle closes: the
    # closed copies never enter the search.
    qualified = decisions.decision_read(root, "release")
    assert qualified["status"] == "approved"


def test_decision_ids_are_path_segments(tmp_path):
    """Ids and subjects are validated as path segments before any path is
    built: traversal refuses unsafe_id and writes nothing (probe: a subject
    of '../../../escape' escaped the decisions directory)."""
    root = make_project(tmp_path)
    with pytest.raises(StoreRefused) as exc:
        open_release(root, subject="../../../escape")
    assert exc.value.code == "unsafe_id"
    assert not (root / ".factory" / "escape").exists()
    stray = [p for p in (root / ".factory").rglob("*escape*")]
    assert stray == []

    with pytest.raises(StoreRefused) as exc:
        open_release(root, cycle="../outside")
    assert exc.value.code == "unsafe_id"

    # The commands reach the same refusals: decide resolves over ids, and
    # '../..' is unsafe, not unknown.
    with pytest.raises(StoreRefused) as exc:
        decisions.resolve_decision(root, "../../x")
    assert exc.value.code == "unsafe_id"
    with pytest.raises(StoreRefused) as exc:
        decisions.decision_read(root, "release@../../x")
    assert exc.value.code == "unsafe_id"

    # A '..' inside an otherwise valid segment is refused too.
    with pytest.raises(StoreRefused) as exc:
        open_release(root, subject="a..b")
    assert exc.value.code == "unsafe_id"


def test_spec_staleness_follows_the_current_set(tmp_path):
    """A spec approval is bound to the current specification file set: a
    contract added after the approval stales it, a covered file deleted since
    reads as stale (never as a missing-file error), and edits to brief and
    guidance files that existed at approval do not stale it."""
    root = make_project(tmp_path)
    spec_file(root, ".factory/specs/product/prd.md", "# PRD v1\n")
    digest, files = digests.spec_digest(root)
    decisions.decision_open(
        root, cycle="product-1", kind="spec", packet="# Spec\n", digest=digest, files=files
    )
    decisions.settle_decision(root, "spec", "approve", {}, "", "")

    # A NEW contract added after the approval stales the approval.
    spec_file(root, ".factory/specs/architecture/SS-09.md", "# Added after\n")
    assert decisions.spec_approved(root) == (False, "stale")
    assert decisions.decision_status(root, "spec") == "stale"

    # Re-open over the now-current set, then DELETE a covered file while the
    # decision is open: stale, and settling refuses stale instead of raising
    # digest_missing_file.
    digest, files = digests.spec_digest(root)
    decisions.decision_open(
        root, cycle="product-1", kind="spec", packet="# Spec\n", digest=digest, files=files
    )
    (root / ".factory" / "specs" / "architecture" / "SS-09.md").unlink()
    assert decisions.decision_status(root, "spec") == "stale"
    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(root, "spec", "approve", {}, "", "")
    assert exc.value.code == "stale"

    # The brief and the guidance files that existed at approval are outside
    # the set: editing them leaves the approval standing.
    digest, files = digests.spec_digest(root)
    decisions.decision_open(
        root, cycle="product-1", kind="spec", packet="# Spec\n", digest=digest, files=files
    )
    decisions.settle_decision(root, "spec", "approve", {}, "", "")
    spec_file(root, ".factory/specs/product/brief.md", "# Brief, changed\n")
    spec_file(root, ".factory/specs/architecture/conventions.md", "# Conventions, changed\n")
    assert decisions.spec_approved(root) == (True, "")


def test_kinds_match_the_shipped_table():
    """KINDS is tables/decision-kinds.toml as data: the table and the
    enforcing code cannot drift apart silently."""
    table = tomllib.loads(DECISION_KINDS.read_text(encoding="utf-8"))
    assert len(table["kind"]) == 9
    for row in table["kind"]:
        kind = row["id"]
        assert kind in decisions.KINDS, kind
        assert set(decisions.KINDS[kind]) == {"approved", "revise", "rejected"}, kind
        for status in ("approved", "revise", "rejected"):
            lines = row.get(status, [])
            coded = decisions.KINDS[kind][status]
            assert [line.split(" ")[0] for line in lines] == [c.verb for c in coded], (
                kind,
                status,
            )
            for line, choice in zip(lines, coded):
                # The keys the line shows are the keys the choice takes.
                shown = re.findall(r"\[?([a-z][a-z0-9_-]*)=", line)
                assert set(shown) == set(choice.keys), (kind, line)
                for key in shown:
                    bracketed = f"[{key}=" in line
                    repeated = len(re.findall(rf"\[?{key}=", line)) > 1
                    if repeated:
                        assert choice.keys[key] == decisions._REPEAT, (kind, line)
                    elif bracketed:
                        assert choice.keys[key] == decisions._OPTIONAL, (kind, line)
                    else:
                        assert choice.keys[key] in (decisions._REQUIRED, decisions._OPTIONAL), (
                            kind,
                            line,
                        )
                # A note is required exactly where the line shows -- <text>.
                assert choice.note_required == ("-- " in line), (kind, line)
                # The (for <reason>) annotations are the reason gates.
                gated = re.search(r"\(for ([a-z_ ]+)\)", line)
                expected = (
                    frozenset(w for w in decisions.BLOCKED_REASONS if w in gated.group(1))
                    if gated
                    else frozenset()
                )
                assert choice.reasons == expected, (kind, line)
                # The values a key may take are stated in the line as
                # '<key>=<a> or <b>', and the code carries no others.
                stated: set[str] = set()
                for key, first, second in re.findall(r"(\w+)=([A-Za-z_-]+) or ([A-Za-z_-]+)", line):
                    stated.add(key)
                    assert choice.values.get(key) == (first, second), (kind, line, key)
                assert set(choice.values) == stated, (kind, line, choice.values)
    # The one property the table's select line does not hold: at least one
    # list is required, which the code carries as any_of.
    for choice in decisions.KINDS["ideas"]["approved"]:
        if choice.verb == "select":
            assert choice.any_of == frozenset({"pursue", "research", "defer", "reject"})


# --- the refused settlement's take-back of its unpublished id (ORCH-572,
# --- widen-team-handoff-r4-C1-2, one repair): the list names no settlement
# --- the store answers it does not hold (a record that cannot be read
# --- keeps its listing).


def _team_clone(root) -> None:
    """Team use on and one clone record, the settle's precondition (3.1) —
    the two calls test_team_records_decisions.py stages the same shape
    with."""
    from ._repo import set_keys
    from vsdd.state.clone import clone_new

    set_keys(root, "team", enabled=True)
    clone_new(root, how="joined", label="test", remote_head="0" * 40)


def _status_unpublished_rows(root) -> list:
    from vsdd.state import status_records

    return [
        row for row in status_records.problems(root, {})
        if row["code"] == "decision_unpublished"
    ]


def _names_settlement(rows, qualified: str) -> bool:
    """Whether any ``decision_unpublished`` row names ``qualified`` — the
    line ``vsdd status`` shows for a listed settlement."""
    return any(row["text"].startswith(f"{qualified} is settled here") for row in rows)


def test_refused_settlement_takes_its_id_back_out(tmp_path, monkeypatch):
    """A settlement whose record write the claim guard refuses answers
    ``claim_not_held``, leaves ``sync.unpublished`` as it was, and the next
    settle answers (ORCH-572: on the base the id stayed listed, `vsdd
    status` named a settlement that was never made, and the next settle was
    refused ``unpublished``)."""
    root = make_project(tmp_path)
    open_release(root)
    _team_clone(root)
    # An id listed before the call — an earlier settle's — stays listed
    # whatever this settle answers.
    decisions._list(root, "product-1", "other")
    assert decisions.unpublished_ids(root) == frozenset({"other@product-1"})

    import vsdd.state.claims as claims

    def refusing_guard(path):
        # The real guard's reach: the covers lie over the state tree's
        # tracked records, never over the clone record itself.
        if "decisions" in Path(path).parts:
            raise StoreRefused("claim_not_held", "the guard stood in to refuse")

    monkeypatch.setattr(claims, "guard", refusing_guard)
    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(
            root, "release", "approve", {}, "", "sess-1",
            person="A Person <a@example.test>", clone="0123456789abcdef",
        )
    assert exc.value.code == "claim_not_held"
    assert decisions.unpublished_ids(root) == frozenset({"other@product-1"})
    assert not _names_settlement(_status_unpublished_rows(root), "release@product-1")
    record = decisions.decision_read(root, "release")
    assert record["status"] == "open" and record["choice"] == ""
    assert "unpublished" not in record, "a settlement that never happened names none"
    monkeypatch.undo()

    # The next settle answers, and its own listing stands beside the one
    # the list held before.
    settled = decisions.settle_decision(
        root, "release", "approve", {}, "", "sess-1",
        person="A Person <a@example.test>", clone="0123456789abcdef",
    )
    assert settled["status"] == "approved"
    assert decisions.unpublished_ids(root) == frozenset(
        {"other@product-1", "release@product-1"}
    )


def test_over_cap_settlement_takes_its_id_back_out(tmp_path):
    """The ``over_cap`` refusal of the record's write takes its id back out
    too (the third reading's play: a note long enough to push the stored
    record past the 4,000-byte cap needs no claim at all). The list stays
    as it was and the second settle answers."""
    root = make_project(tmp_path)
    open_release(root)
    _team_clone(root)
    decisions._list(root, "product-1", "other")

    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(
            root, "release", "approve", {}, "note " + "x" * 4200, "sess-1",
            person="A Person <a@example.test>", clone="0123456789abcdef",
        )
    assert exc.value.code == "over_cap"
    assert decisions.unpublished_ids(root) == frozenset({"other@product-1"})
    assert not _names_settlement(_status_unpublished_rows(root), "release@product-1")

    settled = decisions.settle_decision(
        root, "release", "approve", {}, "fits", "sess-1",
        person="A Person <a@example.test>", clone="0123456789abcdef",
    )
    assert settled["status"] == "approved"
    assert decisions.unpublished_ids(root) == frozenset(
        {"other@product-1", "release@product-1"}
    )


def test_faulted_settlement_takes_its_id_back_out(tmp_path, monkeypatch):
    """A settlement whose record write faults (a full disk: ``os.replace``
    answers ``ENOSPC``) raises the fault, takes its id back out of
    ``sync.unpublished`` — the stored record still reads open, so the list
    must not name the settlement — and the next settle answers (ORCH-572's
    fault half: a fault of the record's write after the id is written gives
    the same state as a refusal)."""
    root = make_project(tmp_path)
    open_release(root)
    _team_clone(root)
    decisions._list(root, "product-1", "other")
    assert decisions.unpublished_ids(root) == frozenset({"other@product-1"})

    import errno

    import vsdd.state.store as store

    real_replace = store.os.replace

    def full_disk(src, dst, *args, **kwargs):
        if "decisions" in Path(dst).parts:
            raise OSError(errno.ENOSPC, "the stand-in stood in to fault")
        return real_replace(src, dst, *args, **kwargs)

    monkeypatch.setattr(store.os, "replace", full_disk)
    with pytest.raises(OSError) as exc:
        decisions.settle_decision(
            root, "release", "approve", {}, "", "sess-1",
            person="A Person <a@example.test>", clone="0123456789abcdef",
        )
    assert exc.value.errno == errno.ENOSPC
    assert decisions.unpublished_ids(root) == frozenset({"other@product-1"})
    assert not _names_settlement(_status_unpublished_rows(root), "release@product-1")
    monkeypatch.undo()

    # The next settle answers, its own listing standing beside the one the
    # list held before.
    settled = decisions.settle_decision(
        root, "release", "approve", {}, "", "sess-1",
        person="A Person <a@example.test>", clone="0123456789abcdef",
    )
    assert settled["status"] == "approved"
    assert decisions.unpublished_ids(root) == frozenset(
        {"other@product-1", "release@product-1"}
    )


def test_interrupted_settlement_keeps_its_listing(tmp_path, monkeypatch):
    """A settlement whose record write completes and whose write then
    raises a ``BaseException`` — the hook's deadline at the next bytecode,
    a KeyboardInterrupt — keeps its id listed: the stored record is the
    settlement, and every reader treats the decision as open until the sync
    publishes it (T-SETTLE, co-final-product-48-C1-1). A take-back decided
    by the exception's class takes the id out here, and ``decision_read``
    then answers a settlement the remote does not hold."""
    root = make_project(tmp_path)
    open_release(root)
    _team_clone(root)
    decisions._list(root, "product-1", "other")
    assert decisions.unpublished_ids(root) == frozenset({"other@product-1"})

    import vsdd.state.store as store

    real_write_via_tmp = store.write_via_tmp

    class Interrupted(BaseException):
        pass

    def write_then_interrupted(path, data):
        count = real_write_via_tmp(path, data)
        if "decisions" in Path(path).parts:
            raise Interrupted("the record is in place; the write's return is cut short")
        return count

    monkeypatch.setattr(store, "write_via_tmp", write_then_interrupted)
    with pytest.raises(Interrupted):
        decisions.settle_decision(
            root, "release", "approve", {}, "", "sess-1",
            person="A Person <a@example.test>", clone="0123456789abcdef",
        )
    assert decisions.unpublished_ids(root) == frozenset(
        {"other@product-1", "release@product-1"}
    )
    view = decisions.decision_read(root, "release")
    assert view["status"] == "open"
    assert view["unpublished"] is True
    monkeypatch.undo()

    # The listed settlement is refused a second settle (T-SETTLE): the sync
    # publishes it, nothing re-settles over it.
    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(
            root, "release", "approve", {}, "", "sess-1",
            person="A Person <a@example.test>", clone="0123456789abcdef",
        )
    assert exc.value.code == "unpublished"


def test_solo_refused_settlement_lists_nothing(tmp_path):
    """The bound: a solo project never lists, a refused settle included
    (ruling 4 of the round; the base's answer, pinned)."""
    root = make_project(tmp_path)
    open_release(root)
    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(
            root, "release", "approve", {}, "note " + "x" * 4200, "sess-1"
        )
    assert exc.value.code == "over_cap"
    assert decisions.unpublished_ids(root) == frozenset()


def test_unreadable_record_keeps_its_listing(tmp_path, monkeypatch):
    """A settlement whose record write completes and whose read of the
    stored record then fails in that same call — the store's own error, a
    ``StoreCorrupt`` — keeps its id listed and lets the write's own
    exception out (co-final-product-48-C2-1): what cannot be read keeps its
    listing, as on the base; a take-back decided by a failed read leaves a
    stored settlement standing unlisted once its record reads again, and
    the door, the status and the next decide act on it before the remote
    holds it (T-SETTLE's one forbidden state)."""
    root = make_project(tmp_path)
    open_release(root)
    _team_clone(root)
    decisions._list(root, "product-1", "other")
    assert decisions.unpublished_ids(root) == frozenset({"other@product-1"})

    import vsdd.state.store as store

    real_write_via_tmp = store.write_via_tmp
    real_read_record = decisions.read_record
    state = {"written": False, "read": False}

    class Faulted(BaseException):
        pass

    def write_then_fault(path, data):
        count = real_write_via_tmp(path, data)
        if "decisions" in Path(path).parts:
            state["written"] = True
            raise Faulted("the record is in place; the write's return is cut short")
        return count

    def read_corrupt_once(path, schema=None):
        if state["written"] and not state["read"] and "decisions" in Path(path).parts:
            state["read"] = True
            raise decisions.StoreCorrupt(
                "corrupt", f"{path}: cannot be read: the stand-in stood in"
            )
        return real_read_record(path, schema)

    monkeypatch.setattr(store, "write_via_tmp", write_then_fault)
    monkeypatch.setattr(decisions, "read_record", read_corrupt_once)
    with pytest.raises(Faulted):
        decisions.settle_decision(
            root, "release", "approve", {}, "", "sess-1",
            person="A Person <a@example.test>", clone="0123456789abcdef",
        )
    assert decisions.unpublished_ids(root) == frozenset(
        {"other@product-1", "release@product-1"}
    )
    monkeypatch.undo()

    # The stored settlement stands and its id is listed: the reader treats
    # the decision as open until the sync publishes it, the status names
    # it, and T-SETTLE refuses a second settle.
    view = decisions.decision_read(root, "release")
    assert view["status"] == "open"
    assert view["unpublished"] is True
    assert _names_settlement(_status_unpublished_rows(root), "release@product-1")
    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(
            root, "release", "approve", {}, "", "sess-1",
            person="A Person <a@example.test>", clone="0123456789abcdef",
        )
    assert exc.value.code == "unpublished"


def test_unreadable_bytes_keep_the_listing(tmp_path, monkeypatch):
    """The raw-failure half of co-final-product-48-C2-1: the stored
    record's bytes do not decode in that call — a ``UnicodeDecodeError`` the
    store does not wrap — so the id stays listed and the write's own
    exception, not the read's, leaves the settle; a catch narrowed to the
    store's own error lets the read's error replace the write's and takes
    this test red."""
    root = make_project(tmp_path)
    open_release(root)
    _team_clone(root)
    decisions._list(root, "product-1", "other")
    assert decisions.unpublished_ids(root) == frozenset({"other@product-1"})

    import vsdd.state.store as store

    real_write_via_tmp = store.write_via_tmp
    state = {}

    class Faulted(BaseException):
        pass

    def write_scramble_then_fault(path, data):
        count = real_write_via_tmp(path, data)
        if "decisions" in Path(path).parts:
            record_path = Path(path)
            state["good"] = record_path.read_bytes()
            state["path"] = record_path
            record_path.write_bytes(b"\xff\xfe not utf-8")
            raise Faulted("the record is in place; the write's return is cut short")
        return count

    monkeypatch.setattr(store, "write_via_tmp", write_scramble_then_fault)
    with pytest.raises(Faulted):
        decisions.settle_decision(
            root, "release", "approve", {}, "", "sess-1",
            person="A Person <a@example.test>", clone="0123456789abcdef",
        )
    assert decisions.unpublished_ids(root) == frozenset(
        {"other@product-1", "release@product-1"}
    )
    monkeypatch.undo()

    # The record's bytes are back: the settlement stands, its id is listed,
    # the status names it, and T-SETTLE refuses a second settle.
    state["path"].write_bytes(state["good"])
    view = decisions.decision_read(root, "release")
    assert view["status"] == "open"
    assert view["unpublished"] is True
    assert _names_settlement(_status_unpublished_rows(root), "release@product-1")
    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(
            root, "release", "approve", {}, "", "sess-1",
            person="A Person <a@example.test>", clone="0123456789abcdef",
        )
    assert exc.value.code == "unpublished"


def test_absent_record_takes_its_id_back_out(tmp_path, monkeypatch):
    """The second answer of co-final-product-48-C2-1: the store answers and
    holds no record at all — ``read_record`` answers ``None``, the file gone
    from outside — so the id is taken back out, as after a refusal; the
    write's own exception still leaves the settle."""
    root = make_project(tmp_path)
    open_release(root)
    _team_clone(root)
    decisions._list(root, "product-1", "other")
    assert decisions.unpublished_ids(root) == frozenset({"other@product-1"})

    import vsdd.state.store as store

    real_write_via_tmp = store.write_via_tmp
    real_read_record = decisions.read_record
    state = {"written": False, "read": False}

    class Faulted(BaseException):
        pass

    def write_then_fault(path, data):
        count = real_write_via_tmp(path, data)
        if "decisions" in Path(path).parts:
            state["written"] = True
            raise Faulted("the record is in place; the write's return is cut short")
        return count

    def read_none_once(path, schema=None):
        if state["written"] and not state["read"] and "decisions" in Path(path).parts:
            state["read"] = True
            return None  # the file is gone from outside
        return real_read_record(path, schema)

    monkeypatch.setattr(store, "write_via_tmp", write_then_fault)
    monkeypatch.setattr(decisions, "read_record", read_none_once)
    with pytest.raises(Faulted):
        decisions.settle_decision(
            root, "release", "approve", {}, "", "sess-1",
            person="A Person <a@example.test>", clone="0123456789abcdef",
        )
    assert decisions.unpublished_ids(root) == frozenset({"other@product-1"})
    monkeypatch.undo()

    # The record stands settled on disk with its id out of the list: the
    # reader answers approved, and the next settle is refused ``not_open``.
    view = decisions.decision_read(root, "release")
    assert view["status"] == "approved"
    assert view.get("unpublished", False) is False
    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(
            root, "release", "approve", {}, "", "sess-1",
            person="A Person <a@example.test>", clone="0123456789abcdef",
        )
    assert exc.value.code == "not_open"


def test_unreadable_deep_nesting_keeps_the_listing(tmp_path, monkeypatch):
    """The any-reason half of co-final-product-48-C2-1: the stored record's
    bytes are too deep for the json reader in that call — a
    ``RecursionError``, a class of read failure the store does not wrap and
    no list of three classes catches — so the id stays listed and the
    write's own exception, not the read's, leaves the settle; a catch
    narrowed to a list of error classes lets the read's error replace the
    write's and takes this test red."""
    root = make_project(tmp_path)
    open_release(root)
    _team_clone(root)
    decisions._list(root, "product-1", "other")
    assert decisions.unpublished_ids(root) == frozenset({"other@product-1"})

    import vsdd.state.store as store

    real_write_via_tmp = store.write_via_tmp
    state = {}

    class Faulted(BaseException):
        pass

    def write_deepen_then_fault(path, data):
        count = real_write_via_tmp(path, data)
        if "decisions" in Path(path).parts:
            record_path = Path(path)
            state["good"] = record_path.read_bytes()
            state["path"] = record_path
            record_path.write_bytes(b"[" * 200000 + b"]" * 200000)
            raise Faulted("the record is in place; the write's return is cut short")
        return count

    monkeypatch.setattr(store, "write_via_tmp", write_deepen_then_fault)
    with pytest.raises(Faulted):
        decisions.settle_decision(
            root, "release", "approve", {}, "", "sess-1",
            person="A Person <a@example.test>", clone="0123456789abcdef",
        )
    assert decisions.unpublished_ids(root) == frozenset(
        {"other@product-1", "release@product-1"}
    )
    monkeypatch.undo()

    # The record's bytes are back: the settlement stands, its id is listed,
    # the status names it, and T-SETTLE refuses a second settle.
    state["path"].write_bytes(state["good"])
    view = decisions.decision_read(root, "release")
    assert view["status"] == "open"
    assert view["unpublished"] is True
    assert _names_settlement(_status_unpublished_rows(root), "release@product-1")
    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(
            root, "release", "approve", {}, "", "sess-1",
            person="A Person <a@example.test>", clone="0123456789abcdef",
        )
    assert exc.value.code == "unpublished"


def test_other_stamp_takes_its_id_back_out(tmp_path, monkeypatch):
    """The stamp clause of co-final-product-48-r2-C1-1: the store answers
    and the record reads, its status names the settlement and its
    ``settled`` stamp does not — another settlement — so the id is taken
    back out; the write's own exception still leaves the settle. Dropping
    the stamp clause answers ``this settlement`` there and takes this test
    red."""
    root = make_project(tmp_path)
    open_release(root)
    _team_clone(root)
    decisions._list(root, "product-1", "other")
    assert decisions.unpublished_ids(root) == frozenset({"other@product-1"})

    import vsdd.state.store as store

    real_write_via_tmp = store.write_via_tmp
    real_read_record = decisions.read_record
    state = {"written": False, "read": False}

    class Faulted(BaseException):
        pass

    def write_then_fault(path, data):
        count = real_write_via_tmp(path, data)
        if "decisions" in Path(path).parts:
            state["written"] = True
            raise Faulted("the record is in place; the write's return is cut short")
        return count

    def read_other_stamp_once(path, schema=None):
        if state["written"] and not state["read"] and "decisions" in Path(path).parts:
            state["read"] = True
            record = real_read_record(path, schema)
            assert record is not None
            stamped = dict(record)
            stamped["settled"] = f"{stamped['settled']} (another settlement's stamp)"
            return stamped
        return real_read_record(path, schema)

    monkeypatch.setattr(store, "write_via_tmp", write_then_fault)
    monkeypatch.setattr(decisions, "read_record", read_other_stamp_once)
    with pytest.raises(Faulted):
        decisions.settle_decision(
            root, "release", "approve", {}, "", "sess-1",
            person="A Person <a@example.test>", clone="0123456789abcdef",
        )
    assert decisions.unpublished_ids(root) == frozenset({"other@product-1"})
    monkeypatch.undo()

    # The record on disk is the settlement and only its read answered with
    # another stamp: the record stands settled with its id out of the list,
    # the reader answers approved, and the next settle is ``not_open``.
    view = decisions.decision_read(root, "release")
    assert view["status"] == "approved"
    assert view.get("unpublished", False) is False
    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(
            root, "release", "approve", {}, "", "sess-1",
            person="A Person <a@example.test>", clone="0123456789abcdef",
        )
    assert exc.value.code == "not_open"


def test_other_status_takes_its_id_back_out(tmp_path, monkeypatch):
    """The status clause of co-final-product-48-r2-C2-1: the store answers
    and the record reads, its ``settled`` stamp names this settlement and
    its status does not — another settled state — so the id is taken back
    out; the write's own exception still leaves the settle. Turning the
    status clause of ``_stored_settlement`` into ``True`` answers ``this
    settlement`` there and takes this test red (the row
    co48-status-mismatch-takes-its-id-back-out)."""
    root = make_project(tmp_path)
    open_release(root)
    _team_clone(root)
    decisions._list(root, "product-1", "other")
    assert decisions.unpublished_ids(root) == frozenset({"other@product-1"})

    import vsdd.state.store as store

    real_write_via_tmp = store.write_via_tmp
    real_read_record = decisions.read_record
    state = {"written": False, "read": False}

    class Faulted(BaseException):
        pass

    def write_then_fault(path, data):
        count = real_write_via_tmp(path, data)
        if "decisions" in Path(path).parts:
            state["written"] = True
            raise Faulted("the record is in place; the write's return is cut short")
        return count

    def read_other_status_once(path, schema=None):
        if state["written"] and not state["read"] and "decisions" in Path(path).parts:
            state["read"] = True
            record = real_read_record(path, schema)
            assert record is not None
            rejected = dict(record)
            rejected["status"] = "rejected"  # another settled state; the stamp kept
            return rejected
        return real_read_record(path, schema)

    monkeypatch.setattr(store, "write_via_tmp", write_then_fault)
    monkeypatch.setattr(decisions, "read_record", read_other_status_once)
    with pytest.raises(Faulted):
        decisions.settle_decision(
            root, "release", "approve", {}, "", "sess-1",
            person="A Person <a@example.test>", clone="0123456789abcdef",
        )
    assert decisions.unpublished_ids(root) == frozenset({"other@product-1"})
    monkeypatch.undo()

    # The record on disk is the settlement and only its read answered with
    # another status: the record stands settled with its id out of the list,
    # the reader answers approved, and the next settle is ``not_open``.
    view = decisions.decision_read(root, "release")
    assert view["status"] == "approved"
    assert view.get("unpublished", False) is False
    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(
            root, "release", "approve", {}, "", "sess-1",
            person="A Person <a@example.test>", clone="0123456789abcdef",
        )
    assert exc.value.code == "not_open"


def test_unwritten_settlement_unreadable_keeps_its_listing(tmp_path, monkeypatch):
    """co-final-product-48-r2-C2-2: a record write that raises before the
    settled record is in place — ``os.replace`` refused with ``ENOSPC`` —
    and a read of the stored record that fails in that same call, the
    store's own ``StoreCorrupt``: the write's own exception leaves the
    settle, the id keeps its listing over the open record, and T-SETTLE
    refuses the next settle until the sweep takes the id out. Answering
    "not this settlement" for a record that cannot be read (the row
    co48-unreadable-record-keeps-its-listing) takes the id back out and
    this test red."""
    root = make_project(tmp_path)
    open_release(root)
    _team_clone(root)
    decisions._list(root, "product-1", "other")
    assert decisions.unpublished_ids(root) == frozenset({"other@product-1"})

    real_replace = os.replace
    real_read_record = decisions.read_record
    state = {"faulted": False, "read": False}

    def replace_enospc(src, dst):
        if "decisions" in Path(dst).parts:
            state["faulted"] = True
            raise OSError(errno.ENOSPC, "the disk is full; the replace is refused")
        return real_replace(src, dst)

    def read_corrupt_once_after_fault(path, schema=None):
        if state["faulted"] and not state["read"] and "decisions" in Path(path).parts:
            state["read"] = True
            raise decisions.StoreCorrupt(
                "corrupt", f"{path}: cannot be read: the stand-in stood in"
            )
        return real_read_record(path, schema)

    monkeypatch.setattr(os, "replace", replace_enospc)
    monkeypatch.setattr(decisions, "read_record", read_corrupt_once_after_fault)
    with pytest.raises(OSError) as fault:
        decisions.settle_decision(
            root, "release", "approve", {}, "", "sess-1",
            person="A Person <a@example.test>", clone="0123456789abcdef",
        )
    assert fault.value.errno == errno.ENOSPC
    assert decisions.unpublished_ids(root) == frozenset(
        {"other@product-1", "release@product-1"}
    )
    monkeypatch.undo()

    # The open record stands and its id is listed: the reader answers open,
    # and T-SETTLE refuses the next settle until the sweep takes the id out.
    view = decisions.decision_read(root, "release")
    assert view["status"] == "open"
    assert view["unpublished"] is True
    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(
            root, "release", "approve", {}, "", "sess-1",
            person="A Person <a@example.test>", clone="0123456789abcdef",
        )
    assert exc.value.code == "unpublished"


# ------------------------------------------------------- latest_decision's key ---

def test_latest_decision_answers_the_later_write_of_one_second(tmp_path):
    """widen-hub-run-r1-C2-2: two spec decisions of different cycles opened
    in the same second are ordered by the record's stored place (T-ORDER),
    never by the text of their qualified ids: the standing decision opened
    after the cycle's approved one is the latest (order_key, D4). Measured
    here under one fixed stamp through the real decision_open and
    settle_decision."""
    root = make_project(tmp_path)
    spec_file(root, ".factory/specs/product/prd.md", "# PRD v1\n")
    digest, files = digests.spec_digest(root)
    stamp = "2026-12-06T10:00:00Z"
    first = decisions.decision_open(
        root, cycle="product-1", kind="spec", packet="# Spec\n",
        digest=digest, files=files, now=stamp,
    )
    decisions.settle_decision(
        root, "spec", "approve", {"variant": "B"}, "ship it", "sess-1")
    second = decisions.decision_open(
        root, cycle="_standing", kind="spec", packet="# Standing\n", now=stamp)
    # the opening wrote the stored places: the later open stands one past
    # the earlier one, and that link, not the second-precision `opened` the
    # two records share, orders the kind
    assert second["follows"] > first["follows"]
    qualified, record = decisions.latest_decision(root, "spec")
    assert qualified == "spec@_standing", (qualified, record)
    assert record["status"] == "open"


def test_latest_decision_without_places_orders_by_the_documented_tie_break(tmp_path):
    """A record a single clone stored before the places key existed carries
    no ``follows``; the time orders those, and the qualified id breaks a tie
    of one second (order_key, D5) — of spec@product-1 approved and
    spec@_standing open, opened in the same second, the function answers
    spec@product-1, the documented answer, measured here."""
    import json

    from vsdd.state.cycles import cycle_dir

    root = make_project(tmp_path)
    spec_file(root, ".factory/specs/product/prd.md", "# PRD v1\n")
    digest, files = digests.spec_digest(root)
    stamp = "2026-12-06T10:00:00Z"
    decisions.decision_open(
        root, cycle="product-1", kind="spec", packet="# Spec\n",
        digest=digest, files=files, now=stamp,
    )
    decisions.settle_decision(
        root, "spec", "approve", {"variant": "B"}, "ship it", "sess-1")
    decisions.decision_open(
        root, cycle="_standing", kind="spec", packet="# Standing\n", now=stamp)
    for cycle in ("product-1", "_standing"):
        path = cycle_dir(root, cycle) / "decisions" / "spec.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        record.pop("follows", None)
        path.write_text(json.dumps(record), encoding="utf-8")
    qualified, record = decisions.latest_decision(root, "spec")
    assert qualified == "spec@product-1", (qualified, record)
    assert record["status"] == "approved"
