"""The status section ``claims`` (plan widen/wave-4/team-claims.md 3.6):
the ``rp`` row of section 7 — collect by key and line, thirty claims under
the bound, the cut, the problems, the briefing's two lines and the
report's block."""

from __future__ import annotations

import json

import pytest

from tests.unit._team_repo import set_keys
from tests.unit.story_ready import make_project
from vsdd.state import claims, status_claims

HOLDER_A = {"name": "Ada Example", "email": "ada@example.invalid",
            "clone": "aaaaaaaaaaaaaaaa", "label": "ada-laptop"}
HOLDER_B = {"name": "Bob Example", "email": "bob@example.invalid",
            "clone": "bbbbbbbbbbbbbbbb", "label": "bob-laptop"}


@pytest.fixture()
def project(tmp_path):
    root = make_project(tmp_path)
    set_keys(root, "team", enabled=True)
    from vsdd.state.clone import clone_new, clone_update
    from vsdd.state.store import StoreRefused

    try:
        clone_new(root, how="joined", label="ada-laptop", remote_head="0" * 64)
    except StoreRefused as exc:
        if exc.code != "clone_exists":
            raise
    clone_update(root, lambda record: record.update({"id": HOLDER_A["clone"]}))
    return root


def _write(root, scope, cycle, holder, *, run="r-1", unreadable=False):
    path = claims.claim_path(root, cycle, scope)
    path.parent.mkdir(parents=True, exist_ok=True)
    if unreadable:
        path.write_text("{oops", encoding="utf-8")
        return
    record = {"schema": 1, "scope": scope, "cycle": cycle, "workflow": "wave",
              "subject": "", "holder": holder, "run": run,
              "at": "2026-11-26T14:02:11Z", "plugin": "1.0.0"}
    path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


def test_collect_empty_without_team_use(tmp_path):
    project = make_project(tmp_path)
    assert status_claims.collect(project, {}) == {}
    assert status_claims.problems(project, {}) == []


def test_collect_by_key_this_clone_first(project):
    _write(project, "cycle", "c1", HOLDER_A)
    _write(project, "story.S-9.01", "c1", HOLDER_B)
    key = status_claims.collect(project, {})
    entries = key["work_claims"]
    assert [entry["scope"] for entry in entries] == ["cycle", "story.S-9.01"]
    assert entries[0]["mine"] is True and entries[1]["mine"] is False
    for entry in entries:
        for field in ("scope", "cycle", "name", "email", "clone", "label",
                      "at", "run", "mine", "unreadable"):
            assert field in entry, field
    assert "work_claims_more" not in key


def test_thirty_claims_under_the_bound(project):
    for index in range(30):
        _write(project, f"story.S-1.{index:02d}", "c1", HOLDER_A, run=f"r-{index}")
    key = status_claims.collect(project, {})
    encoded = json.dumps(key, separators=(",", ":"), ensure_ascii=False)
    assert len(encoded.encode("utf-8")) <= status_claims.CLAIMS_BYTES
    listed = key["work_claims"]
    more = key.get("work_claims_more", 0)
    assert len(listed) + more == 30
    assert listed[0]["scope"] == "story.S-1.00"  # this clone's first


def test_cut_counts_beside_work_claims_more(project):
    entries = [{"scope": f"story.S-1.{i:02d}", "cycle": "c1", "mine": True,
                "unreadable": ""} for i in range(200)]
    key = {"work_claims": entries}
    status_claims._fit(key)
    assert len(json.dumps(key, separators=(",", ":"))) <= status_claims.CLAIMS_BYTES
    assert key["work_claims_more"] == 200 - len(key["work_claims"])


def test_problems_name_lost_unreadable_and_taken_from(project):
    _write(project, "cycle", "c1", HOLDER_B, unreadable=True)
    record = {"schema": 1, "scope": "story.S-9.01", "cycle": "c1",
              "workflow": "story", "subject": "S-9.01", "holder": HOLDER_B,
              "run": "", "at": "2026-11-26T14:02:11Z", "plugin": "1.0.0",
              "taken_from": {"name": "A", "email": "a@x.invalid",
                             "clone": claims.clone_id(project)}}
    path = claims.claim_path(project, "c1", "story.S-9.01")
    path.write_text(json.dumps(record), encoding="utf-8")
    problems = status_claims.problems(project, {})
    codes = {problem["code"] for problem in problems}
    assert "claim_unreadable" in codes
    assert "claim_lost" in codes


def test_lost_entries_become_problems(project):
    from vsdd.state.claims_sync import write_flush_row

    write_flush_row(project, lambda record: record["lost"].append(
        {"scope": "story.S-9.01", "cycle": "c1", "commit": "0" * 40,
         "by": "Bob", "holder": "ffffffffffffffff", "at": ""}))
    problems = status_claims.problems(project, {})
    lost = [p for p in problems if p["code"] == "claim_lost"]
    assert lost and "S-9.01" in lost[0]["text"]


def test_brief_yours_and_elsewhere_lines(project):
    _write(project, "cycle", "c1", HOLDER_A)
    _write(project, "story.S-9.01", "c1", HOLDER_B)
    key = status_claims.collect(project, {})
    lines = status_claims.brief(key, "sess")
    slots = {slot for slot, _line in lines}
    assert slots <= {"running"}
    text = " | ".join(line for _slot, line in lines)
    assert "Yours:" in text and "Elsewhere:" in text
    assert "ada-laptop" in text and "bob-laptop" in text


def test_brief_quiet_without_claims(project):
    assert status_claims.brief({}, "sess") == []


def test_report_claims_block(project):
    _write(project, "cycle", "c1", HOLDER_A)
    _write(project, "story.S-9.01", "c1", HOLDER_B)
    key = status_claims.collect(project, {})
    lines = status_claims.report(key)
    assert lines and lines[0] == "Claims:"
    assert any("Elsewhere:" in line for line in lines)


def test_check_claim_release_unpublished(project):
    _write(project, "cycle", "c1", HOLDER_A)
    # a claim present at the record's remote head, absent at the mount's
    # head: the release the next sync publishes
    from tests.unit._team_claims import _commit_state

    _commit_state(project, "with the claim")
    remote_head = _head(project)
    claims.claim_path(project, "c1", "cycle").unlink()
    _commit_state(project, "the release")
    from vsdd.state.clone import clone_update

    clone_update(project, lambda record: record["sync"].update(
        {"remote_head": remote_head}))
    checks = status_claims.checks(project, {}, None)
    codes = [check["code"] for check in checks]
    assert "claim_release_unpublished" in codes


def _head(root) -> str:
    from vsdd.state.gitrun import git

    return git(root / ".factory", "rev-parse", "HEAD").strip()


def test_lost_entry_of_a_cycle_the_mount_does_not_hold_keeps_the_held_fix(project):
    """(U1) co-final-product-490-r2: the landed entry names the cycle c1,
    of which this mount holds no record, and a named holder — the fix is
    the held text word for word, not the close."""
    from vsdd.state.claims_sync import write_flush_row

    write_flush_row(project, lambda record: record["lost"].append(
        {"scope": "story.S-9.01", "cycle": "c1", "commit": "0" * 40,
         "by": "Bob", "holder": "ffffffffffffffff", "at": ""}))
    problems = status_claims.problems(project, {})
    lost = [p for p in problems if p["code"] == "claim_lost"]
    assert len(lost) == 1, problems
    assert lost[0]["fix"] == (
        "vsdd status --json lists the holders; vsdd claim take takes one over")


def test_lost_entry_of_a_cycle_the_mount_does_not_hold_keeps_the_free_fix(project):
    """(U2) The same entry with an empty holder — the fix is the free
    text word for word, not the close."""
    from vsdd.state.claims_sync import write_flush_row

    write_flush_row(project, lambda record: record["lost"].append(
        {"scope": "story.S-9.01", "cycle": "c1", "commit": "0" * 40,
         "by": "Bob", "holder": "", "at": ""}))
    problems = status_claims.problems(project, {})
    lost = [p for p in problems if p["code"] == "claim_lost"]
    assert len(lost) == 1, problems
    assert lost[0]["fix"] == "start the workflow that takes the scope; vsdd status"


def test_claims_old_record_matches_the_label_and_person(
        project, monkeypatch):
    # finding WR-team-claims-13: on a remade clone, claims_old_record
    # names only the claims whose label and person this clone also
    # carries — not every other clone's claim.
    monkeypatch.setattr(status_claims, "_clone_how", lambda base: "remade")
    monkeypatch.setattr(claims, "clone_id", lambda base: "c-new")
    monkeypatch.setattr(claims, "identity", lambda base: dict(
        HOLDER_A, clone="c-new"))
    rows = [
        {"scope": "spec", "cycle": "c1",
         "holder": dict(HOLDER_A, clone="c-old")},
        {"scope": "cycle", "cycle": "c1", "holder": dict(HOLDER_B)},
    ]
    monkeypatch.setattr(status_claims, "_rows", lambda base: rows)
    problems = status_claims.problems(project, {})
    named = [p for p in problems if p["code"] == "claims_old_record"]
    assert len(named) == 1, problems
    assert "spec" in named[0]["text"]
