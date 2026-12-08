"""ORCH-747, round co-final-product-41: the hotfix id as played through the
real survey.

Ruled (A) by the orchestrating session on 2026-12-06 04:03: the hotfix
opening passes over a version whose cycle id stands closed with no version
— a hotfix cycle descoped out of its release, which releases nothing — and
reserves the next (``hotfix-<next version>``, its branch
``hotfix/<that version>``); ``ids are never reused`` stays whole; with no
closed versionless hotfix cycle every answer of the feature survey is byte
for byte the base's. One reading in
``vsdd.state.surveys.feature._hotfix_intent``, measured on the base
e4198ce0 (2026-12-07): the second critical request after such a close was
answered word for word ``queued: CR-002 starts when cycle c-1 closes:
/vsdd-factory:feature CR-002`` and opened neither a cycle nor a branch.
"""

from __future__ import annotations

import json

from . import survey_upkeep_project as sup

from vsdd.state.cycles import cycle_read, cycle_write
from vsdd.state.decisions import settle_decision
from vsdd.state.gitrun import git
from vsdd.state.surveys.packet import open_unit_decision
from vsdd.state.worktrees import branch_exists

PERSON = "person-co-final-product-41"
BLOCK_DETAIL = {
    "reason": "stuck",
    "summary": "2 runs without a stage entry and without a decision",
    "detail": "the feature unit is at 2 runs without progress",
}


def _critical(root, body):
    return sup.vsdd(
        root, "survey", "feature", "--severity", "critical",
        "--request-uri", sup.spp.encode(body), "--json",
        key=sup.spp.caller_key(root),
    )


def _resume(root, body):
    return sup.vsdd(
        root, "survey", "feature",
        "--request-uri", sup.spp.encode(body), "--json",
        key=sup.spp.caller_key(root),
    )


def _descope_close(root, cycle_id: str) -> None:
    """The person's ``descope`` settled on the frame's ``blocked.feature``
    decision, then one real survey resumes the cycle: a fast route with
    nothing merged closes with no release (ORCH-504), the branch the
    opening made left standing."""
    from vsdd.state.requests import request_read

    written = dict(cycle_read(root, cycle_id))
    written["route"] = "hotfix"
    cycle_write(root, written)
    open_unit_decision(root, cycle=cycle_id, kind="blocked", unit="feature",
                       detail=dict(BLOCK_DETAIL))
    settle_decision(root, f"blocked.feature@{cycle_id}", "descope", [], "",
                    PERSON)
    named = str(written.get("request", ""))
    body = str(request_read(root, named).get("body", ""))
    code, out, err = _resume(root, body)
    assert code == 1, out or err
    data = json.loads(out)
    assert "descoped" in data["error"], data
    assert "the cycle is closed with no release" in data["error"], data
    record = cycle_read(root, cycle_id) or {}
    assert record.get("closed"), record
    assert record.get("version", "") == "", record


def test_descoped_hotfix_cycle_passes_over_its_version(tmp_path):
    """The ruled (A) world, through the real survey: a critical request
    beside the open product cycle opens hotfix-1.2.1; the cycle is descoped
    and closed with no release; a second critical request opens
    hotfix-1.2.2 with its branch hotfix/1.2.2 at the release tag's commit.
    Red on the base: the second request was refused
    (``cycle_exists: hotfix-1.2.1 is closed; ids are never reused``) and
    answered 'queued: ... starts when cycle c-1 closes'."""
    root = sup.make(tmp_path)
    code, out, err = _critical(root, "the sign endpoint leaks memory")
    assert code == 0, out or err
    first = str(json.loads(out)["cycle"])
    assert first == "hotfix-1.2.1", out
    assert branch_exists(root, "hotfix/1.2.1"), out

    _descope_close(root, first)

    code, out, err = _critical(root, "payments still double charge")
    assert code == 0, out or err
    data = json.loads(out)
    assert data["cycle"] == "hotfix-1.2.2", data
    record = cycle_read(root, "hotfix-1.2.2") or {}
    assert record.get("kind") == "hotfix", record
    assert record.get("baseline") == "v1.2.0", record
    assert branch_exists(root, "hotfix/1.2.2"), out
    tag_commit = git(root, "rev-parse", "refs/tags/v1.2.0^{commit}").strip()
    branch_head = git(root, "rev-parse", "refs/heads/hotfix/1.2.2").strip()
    assert branch_head == tag_commit
    # the branch the first opening made is left and blocks nothing
    assert branch_exists(root, "hotfix/1.2.1"), out


def _release(root, *, cycle: str, version: str, tag: str) -> None:
    """A release stored the way the tool stores one, closed after the
    sample's 1.2.0 release: the release closure holds version and tag
    apart, the tag annotated at the head (``target_of`` resolves it)."""
    from vsdd.state.cycles import closure_update

    cycle_write(root, {
        "id": cycle,
        "kind": "product",
        "title": "The second release",
        "route": "standard",
        "opened": "2026-11-01T09:00:00Z",
        "baseline": "",
        "request": "brief",
        "closed": "2026-11-03T08:00:00Z",
        "version": version,
    })
    closure_update(root, cycle, "release", "",
                   lambda record: record.update({"version": version,
                                                 "tag": tag,
                                                 "state": "closed"}))
    sup.sb.tag_at_head(root, tag)


def test_third_request_after_a_release_reserves_as_today(tmp_path):
    """The pass-over is keyed to the closed versionless id alone: after a
    release the third critical request reserves as today — hotfix-<the
    release's version raised by one> — not one further, and not blocked by
    the older closed hotfix cycles. Red on the base e4198ce0 (measured
    2026-12-07 at the second request's assert: the base answers 'queued:
    CR-002 starts when cycle c-1 closes'), because the world goes through
    the second request, which only the ruled reading answers: the test
    pins only that a release resets the reservation."""
    root = sup.make(tmp_path)
    code, out, err = _critical(root, "the sign endpoint leaks memory")
    assert code == 0, out or err
    first = str(json.loads(out)["cycle"])
    _descope_close(root, first)
    code, out, err = _critical(root, "payments still double charge")
    assert code == 0, out or err
    second = str(json.loads(out)["cycle"])
    assert second == "hotfix-1.2.2", out
    _descope_close(root, second)
    _release(root, cycle="product-1", version="1.3.0", tag="v1.3.0")

    code, out, err = _critical(root, "invoices lose their tax line")
    assert code == 0, out or err
    data = json.loads(out)
    assert data["cycle"] == "hotfix-1.3.1", data
    record = cycle_read(root, "hotfix-1.3.1") or {}
    assert record.get("baseline") == "v1.3.0", record
    tag_commit = git(root, "rev-parse", "refs/tags/v1.3.0^{commit}").strip()
    branch_head = git(root, "rev-parse", "refs/heads/hotfix/1.3.1").strip()
    assert branch_head == tag_commit


def test_open_hotfix_at_the_id_is_not_passed_over(tmp_path):
    """The ``not record.get("closed")`` clause of the ruled reading, through
    the real survey: the reserved id stands open — the survey's own
    hotfix-1.2.1 — so the second critical request queues onto it word for
    word and no hotfix-1.2.2 is opened (nor its branch). Red without the
    clause: the walk passes the open cycle over and reserves 1.2.2."""
    root = sup.make(tmp_path)
    code, out, err = _critical(root, "the sign endpoint leaks memory")
    assert code == 0, out or err
    first = str(json.loads(out)["cycle"])
    assert first == "hotfix-1.2.1", out
    assert branch_exists(root, "hotfix/1.2.1"), out

    code, out, err = _critical(root, "payments still double charge")
    assert code == 1, out or err
    data = json.loads(out)
    assert data["error"] == (
        "queued: CR-002 starts when cycle hotfix-1.2.1 closes: "
        "/vsdd-factory:feature CR-002"
    ), data
    assert not cycle_read(root, "hotfix-1.2.2"), data
    assert not branch_exists(root, "hotfix/1.2.2"), out
    # the open hotfix cycle and its branch stand untouched
    record = cycle_read(root, "hotfix-1.2.1") or {}
    assert record.get("closed", "") == "", record
    assert branch_exists(root, "hotfix/1.2.1"), out


def test_released_cycle_at_the_id_is_not_passed_over(tmp_path):
    """The ``or record.get("version")`` clause of the ruled reading, through
    the real survey: the reserved id stands closed with a version — a
    released hotfix cycle — so the reading is not widened and the critical
    request queues onto the open product cycle word for word, no
    hotfix-1.2.2 opened (nor its branch). Red without the clause: the walk
    passes the released cycle over and reserves 1.2.2."""
    root = sup.make(tmp_path)
    cycle_write(root, {
        "id": "hotfix-1.2.1",
        "kind": "hotfix",
        "title": "The sign endpoint leaked memory",
        "route": "hotfix",
        "opened": "2026-10-01T08:00:00Z",
        "baseline": "v1.2.0",
        "request": "brief",
        "closed": "2026-10-02T08:00:00Z",
        "version": "1.2.1",
    })

    code, out, err = _critical(root, "the sign endpoint leaks memory")
    assert code == 1, out or err
    data = json.loads(out)
    assert data["error"] == (
        "queued: CR-001 starts when cycle c-1 closes: "
        "/vsdd-factory:feature CR-001"
    ), data
    assert not cycle_read(root, "hotfix-1.2.2"), data
    assert not branch_exists(root, "hotfix/1.2.2"), out
    # the released hotfix cycle stands untouched
    record = cycle_read(root, "hotfix-1.2.1") or {}
    assert record.get("version") == "1.2.1", record
