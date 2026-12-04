"""Cross test: `origin-report` provides `team-claims` the status schema's
three properties (wave-4/ORDER.md 6.1, row 2; RS P6, P7): the shipped
`status.schema.json` declares `work_claims` (array of objects),
`work_claims_more` (integer, minimum 0) and `sync` (object or null), none
in `required`, and `SR._fit` has P7's loop.

Skips, naming the promise, until the shipped schema declares
`work_claims` — `origin-report` is the wave's one editor of that file."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

SCHEMA = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" \
    / "schemas" / "status.schema.json"


def _work_claims_declared() -> dict | None:
    if not SCHEMA.is_file():
        return None
    schema = json.loads(SCHEMA.read_text())
    return (schema.get("properties") or {}).get("work_claims")


def test_the_status_schema_declares_work_claims():
    found = _work_claims_declared()
    if found is None:
        pytest.skip("origin-report has not edited the status schema yet "
                    "(RS P6: the wave's one editor declares work_claims, "
                    "work_claims_more and sync; none in required)")
    assert found.get("type") == "array"


def test_what_the_sections_answer_passes_the_schema():
    found = _work_claims_declared()
    if found is None:
        pytest.skip("origin-report has not edited the status schema yet "
                    "(RS P6)")
    from vsdd.cli.dispatch import empty_of
    from vsdd.schema import load_registry, validate

    registry = load_registry(SCHEMA.parent)
    schema = registry["status.schema.json"]
    claims = [{"scope": f"story.S-1.{i:02d}", "cycle": "c1", "name": "A",
               "email": "a@x.invalid", "clone": "aaaaaaaaaaaaaaaa",
               "label": "lab", "at": "2026-11-26T14:02:11Z", "run": "r-1",
               "mine": True, "unreadable": ""} for i in range(30)]
    sync = {
        "state": "synced", "at": "2026-11-26T14:02:11Z",
        "remote": "shared", "head": "0" * 40, "remote_head": "1" * 40,
        "error": "", "pulled": 0, "pushed": 1,
        "aside": [{"path": "cycles/c1/cycle.json", "reason": "r",
                   "who": "the remote's", "kept": "local/aside/x", "at": ""}],
        "settled": [], "lost": [], "hand_edits": [], "remedy": "",
        "unpublished": ["2" * 40], "unknown": [],
        "clone": "aaaaaaaaaaaaaaaa", "label": "lab", "how": "switched",
        "ahead": 0, "newer_plugin": "",
    }
    # the status object is built over the schema's own empty object, so
    # the object carries every required key the schema asks (finding
    # WR-team-claims-17: without them the test failed on the promise); the
    # empty object's condition is the empty string, which the schema's own
    # enum refuses, so the value is read from that enum (ORCH-261)
    obj = empty_of("status")
    obj.update({
        "condition": schema["properties"]["condition"]["enum"][0],
        "work_claims": claims, "work_claims_more": 0, "sync": sync,
    })
    assert validate(obj, schema, registry) == []
    # the negatives of the promise
    for bad in (
        {"work_claims": "a string"},
        {"work_claims_more": -1},
        {"sync": ["a", "list"]},
    ):
        broken = dict(obj, **bad)
        assert validate(broken, schema, registry), bad


def _compact_bytes(obj) -> int:
    return len(json.dumps(obj, separators=(",", ":"),
                          ensure_ascii=False).encode("utf-8"))


def test_fit_shortens_the_section_lists_first():
    # P7's case, run against the shipped SR._fit once origin-report is on
    # the tree: the core's three lists are whole while a claim is listed.
    # The object is made larger than the fitter's bound by its claims, the
    # count computed from sr.OBJECT_BYTES, never a typed number (ORCH-261)
    found = _work_claims_declared()
    if found is None:
        pytest.skip("origin-report has not edited the status schema yet "
                    "(RS P6)")
    from copy import deepcopy

    from vsdd.state import status_report as sr

    one = {"scope": "story.S-1.000", "cycle": "c1"}
    count = 2 * sr.OBJECT_BYTES // _compact_bytes(one) + 30
    claims = [{"scope": f"story.S-1.{i:03d}", "cycle": "c1"} for i in range(count)]
    obj = {
        "stories": [{"id": f"S-{i:03d}"} for i in range(30)],
        "problems": [{"code": f"p{i}", "text": "t", "fix": "f"}
                     for i in range(30)],
        "decisions": [{"id": f"d{i}", "kind": "merge"} for i in range(30)],
        "work_claims": claims, "work_claims_more": 0,
    }
    assert _compact_bytes(obj) > sr.OBJECT_BYTES, "the object is over the bound"
    # _fit fits its argument in place and returns None: the copy is fitted
    # and read, the given object keeps the originals for the comparison
    fitted = deepcopy(obj)
    assert sr._fit(fitted) is None, "the fitter works in place"
    for key in ("stories", "problems", "decisions"):
        assert fitted[key] == obj[key], f"the core's {key} survive the cut"
        assert not fitted.get(f"{key}_more"), key
    cut = len(claims) - len(fitted["work_claims"])
    assert cut > 0 and fitted["work_claims_more"] == cut, \
        "the claims' list shortened first, the cut counted in work_claims_more"
    assert _compact_bytes(fitted) <= sr.OBJECT_BYTES, "the fitted size is at most the bound"
