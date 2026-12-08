"""ORCH-1191: a finding inside the holdout wall is walled whatever its key,
the empty text included — ``vsdd review show`` prints its walled key, its
severity and the wall's line, in the plain form and in ``--json``, the
waivers read the same set, and the outcome frame's naming line does the
same. Every world here is stored through the product's own ``store_step``
and read through the real launcher (``bin/vsdd``), the report of
co-final-product-189's play (worlds w6 and w8) as the model: an empty key IS
stored, a record whose key was emptied by hand answers the same, a key of
one blank and the landed key wall as they did, and a finding outside the
wall whose key is empty that the scenario reviewer did not return shows in
clear as on the base. Measured on the base at b7163bf9 on 2026-12-07: the
empty key's walled key is ``walled:e3b0c44298fc`` and the blank key's
``walled:36a9e7f1c95b``. The close packet's line masks through the
verdict's walled set and the outcome frame's naming line through
``public_verdict`` — both carried below. One surface answers ``none``
unchanged on the base and on the tree alike: the stuck line's own gather
(``state/surveys/packet.py::_last_pass_findings``) passes over an empty
key before the wall's set is asked — packet.py is S3's file; recorded as
co-final-product-228-C1-1."""

from __future__ import annotations

import json
import subprocess

from vsdd.state import verdicts
from vsdd.state.surveys import outcome
from vsdd.state.surveys.packet import WALL_LINE

from tests.tool_path import with_uv
from tests.unit import (
    story_ready,
    survey_build_project as sbp,
    test_verdicts_rest_review as landed,
)
from tests.unit import verdicts_rest_fixtures as support  # noqa: E402

SUBJECT = landed.SUBJECT
AGENT = "vsdd-factory:adversary"
SCENARIO = "vsdd-factory:scenario-reviewer"


def _finding(key: str, path: str = ".factory/holdout/HS-001.md") -> dict:
    """The landed walled finding with another key: the finding of the
    report's w8, titled ``Ambiguous clause``."""
    return {**landed.WALLED, "key": key, "location": {"path": path}}


def _show(root, *args):
    """One real launcher run of ``vsdd review show``, a fresh caller marker
    a call, ``$HOME`` outside the project, no terminal."""
    env = {
        "HOME": str(root.parent),
        "PATH": with_uv("/usr/bin:/bin"),
        "TERM": "dumb",
        "VSDD_CALLER": story_ready.write_caller(root),
    }
    proc = subprocess.run(
        [str(landed.PLUGIN / "bin" / "vsdd"), "-C", str(root),
         "review", "show", SUBJECT, *args],
        capture_output=True, text=True, env=env, timeout=120,
    )
    return proc.returncode, proc.stdout, proc.stderr


def test_the_empty_keys_hash_is_pinned():
    """The walled key of the empty text, measured on the base: the first
    twelve hex of SHA-256 of the empty text (zero bytes) — pins the
    constant this round's other tests read."""
    assert verdicts.walled_key("") == "walled:e3b0c44298fc"


def test_empty_key_inside_the_wall_is_walled_by_location(tmp_path):
    """One review pass whose finding lies under ``.factory/holdout/`` and
    carries ``"key": ""``: stored, and ``vsdd review show`` — plain and
    ``--json``, no caller's key and no terminal — answers the walled key of
    the empty text and nothing of the finding's own."""
    root, tree, base, run = landed._ready(tmp_path)
    head = landed._commit(tree)
    support.store_pass(root, run, head, SUBJECT, findings=[_finding("")])
    code, out, err = _show(root, "--json")
    assert code == 0, (out, err)
    reply = json.loads(out)
    assert reply["walled"] == 1
    assert reply["verdict"]["blocking"] == [
        {"key": verdicts.walled_key(""), "severity": "high", "walled": True}
    ]
    code, out, err = _show(root)
    assert code == 0, (out, err)
    assert f"- {verdicts.walled_key('')} [high] {WALL_LINE}" in out, out
    assert "Ambiguous clause" not in out, out


def test_empty_key_returned_by_the_scenario_reviewer_is_walled(tmp_path):
    """The scenario reviewer's empty key, its location outside the wall: the
    agent clause walls it — the verdict's walled set holds the empty text,
    and the real command's count answers one."""
    root, tree, base, run = landed._ready(tmp_path)
    head = landed._commit(tree)
    support.store_pass(root, run, head, SUBJECT, findings=[_outside("code:kept")])
    support.store_pass(root, run, head, SUBJECT, pass_=2, agent_type=SCENARIO,
                       findings=[_outside("")])
    rebuilt = verdicts.rebuilt(root, SUBJECT)
    assert rebuilt["walled"] == [""]
    code, out, err = _show(root, "--json")
    assert code == 0, (out, err)
    assert json.loads(out)["walled"] == 1


def test_a_waiver_by_the_empty_keys_walled_key_frees_it(tmp_path):
    """The waivers read the verdict's walled set: a settled waiver word of
    the empty key's walled key frees the empty-key finding — it leaves
    blocking for advisory, through the product's own rebuild of the stored
    records."""
    root, tree, base, run = landed._ready(tmp_path)
    head = landed._commit(tree)
    support.store_pass(root, run, head, SUBJECT, findings=[_finding("")])
    rebuilt = verdicts.rebuild(
        verdicts._records(root, SUBJECT), subject=SUBJECT, cap=3,
        waived=[verdicts.walled_key("")], acs=["AC-1"], changed=lambda a, b: None,
    )
    assert rebuilt["verdict"]["blocking"] == [], rebuilt["verdict"]
    assert [entry["key"] for entry in rebuilt["verdict"]["advisory"]] == [""], rebuilt


def test_blank_and_landed_keys_wall_as_on_the_base(tmp_path):
    """A key of one blank and the landed key wall as they did: each by its
    own hash, in the plain form and in ``--json``."""
    for key in (" ", landed.WALLED_KEY):
        root, tree, base, run = landed._ready(tmp_path / f"key-{bool(key == landed.WALLED_KEY)}")
        head = landed._commit(tree)
        support.store_pass(root, run, head, SUBJECT, findings=[_finding(key)])
        code, out, err = _show(root, "--json")
        assert code == 0, (out, err)
        reply = json.loads(out)
        assert reply["walled"] == 1
        assert reply["verdict"]["blocking"] == [
            {"key": verdicts.walled_key(key), "severity": "high", "walled": True}
        ]
        code, out, err = _show(root)
        assert code == 0, (out, err)
        assert f"- {verdicts.walled_key(key)} [high] {WALL_LINE}" in out, out


def _outside(key: str) -> dict:
    """The finding outside the wall: the same shape, at ``src/app.py``."""
    return _finding(key, "src/app.py")


def test_empty_key_outside_the_wall_shows_in_clear(tmp_path):
    """The bound's other edge: a finding outside the wall whose key is empty
    that the scenario reviewer did not return — shown in clear, as on the
    base: the title stands, the count answers zero."""
    root, tree, base, run = landed._ready(tmp_path)
    head = landed._commit(tree)
    support.store_pass(root, run, head, SUBJECT, findings=[_outside("")])
    code, out, err = _show(root, "--json")
    assert code == 0, (out, err)
    reply = json.loads(out)
    assert reply["walled"] == 0
    blocking = reply["verdict"]["blocking"]
    assert len(blocking) == 1 and blocking[0]["key"] == ""
    assert blocking[0]["title"] == "Ambiguous clause"
    code, out, err = _show(root)
    assert code == 0, (out, err)
    assert "Ambiguous clause" in out, out


def test_a_stored_record_whose_key_was_emptied_by_hand(tmp_path):
    """The play's w6: a landed walled pass whose stored record's key is
    emptied by hand answers the empty key's walled key — the record that
    already stands does not open the wall."""
    root, tree, base, run = landed._ready(tmp_path)
    head = landed._commit(tree)
    landed._walled_pass(root, run, head)
    touched = 0
    for record_path in (root / ".factory").rglob("*.json"):
        record = json.loads(record_path.read_text(encoding="utf-8"))
        changed = False
        for finding in (record.get("data") or {}).get("findings") or []:
            if isinstance(finding, dict) and finding.get("key") == landed.WALLED_KEY:
                finding["key"] = ""
                changed = True
        if changed:
            record_path.write_text(json.dumps(record), encoding="utf-8")
            touched += 1
    assert touched == 1
    code, out, err = _show(root, "--json")
    assert code == 0, (out, err)
    reply = json.loads(out)
    assert reply["walled"] == 1
    assert reply["verdict"]["blocking"] == [
        {"key": verdicts.walled_key(""), "severity": "high", "walled": True}
    ]
    code, out, err = _show(root)
    assert code == 0, (out, err)
    assert f"- {verdicts.walled_key('')} [high] {WALL_LINE}" in out, out
    assert "Ambiguous clause" not in out, out


# Recorded as co-final-product-228-C1-1 (packet.py, S3's file), no test: the
# stuck line's own gather (packet._last_pass_findings) passes over an empty
# key before the wall's set is asked (`if not key: continue`), so the stuck
# line answers 'none' on the base and on the tree alike.
def test_the_close_packet_names_the_empty_walled_key(tmp_path, monkeypatch):
    """The close packet (the ``spec`` close through the real survey and the
    real checkpoint, the landed world of test_fix_spec_close_packet): a
    blocking finding of the specification loop inside the holdout wall whose
    key is the empty text is printed as its walled key, its severity and the
    wall's line, and no title or holdout path of its own stands in the
    packet. RED ON THE BASE b7163bf9: ``- blocking:  (high): the clause of
    .factory/holdout/HS-001.md reads two ways``."""
    from tests.unit import test_fix_spec_close_packet as fscp

    root, code, data = fscp._spec_world(
        tmp_path, monkeypatch,
        fscp._capped(
            fscp._finding(fscp.ITER, fscp.ITER_TITLE),
            fscp._finding(
                "", "the clause of .factory/holdout/HS-001.md reads two ways",
                path=".factory/holdout/HS-001.md"),
        ),
    )
    assert code == 0, data
    packet = fscp._packet(root)
    section = fscp._review_section(packet)
    assert ("- blocking: walled:e3b0c44298fc (high): details are inside the "
            "holdout wall") in section, packet
    for secret in ("HS-001", "reads two ways", ".factory/holdout"):
        assert secret not in packet, (secret, packet)


def test_the_outcome_frame_names_the_empty_walled_key(tmp_path):
    """The outcome frame's naming line (``outcome._child_stop_lines``
    through the real ``public_verdict``): a stopped child whose last review
    left a blocking finding inside the wall whose key is the empty text is
    named by the walled key and its severity with the wall's line, and no
    title of its own stands in the lines. RED ON THE BASE b7163bf9: ``its
    last review left blocking:  [high] on BC-1.00.001: Ambiguous
    clause``."""
    root, tree, base, run = landed._ready(tmp_path)
    support.store_pass(root, run, landed._commit(tree), SUBJECT,
                       findings=[_finding("")])
    lines = outcome._child_stop_lines(
        root,
        [(SUBJECT, {"id": "finding.S-9.01",
                    "detail": "the review verdict is blocked: cap",
                    "kind": ""})],
        "feature",
    )
    assert ("its last review left blocking: walled:e3b0c44298fc [high] "
            "(details are inside the holdout wall)") in lines, lines
    assert not any("Ambiguous clause" in line for line in lines), lines


def test_the_release_decisions_blocking_line_names_the_empty_walled_key(
        tmp_path, monkeypatch):
    """The release decision's blocking line (``verify.py::_blocking_line``
    through the real dispatcher, the landed arrangement of
    test_fix_release_decision_ref, at the cap so the close opens): a
    blocking finding inside the wall whose key is the empty text is named by
    its walled key and its severity with the wall's line, and no title of
    its own stands beside it. Another surface from the outcome frame's
    naming line, which is the test before."""
    from tests.unit import test_fix_release_decision_ref as rdr

    root = rdr._prepare(tmp_path, monkeypatch)
    head = sbp.head_of(root)
    finding = {"key": "", "title": "HS-005 empty-key title", "severity": "high",
               "category": "holdout", "scope": "system", "owner": "implementer",
               "location": {"path": ".factory/holdout/HS-005.md",
                            "line_start": 1, "line_end": 2},
               "spec_ref": "BC-1.01.003", "repro": "play HS-005",
               "observed": "a quokka", "expected": "no quokka"}
    code, data, err = rdr._close_with(root, monkeypatch, [finding], head=head,
                                      cap=True)
    assert code == 0, (err, data)
    packet = rdr._packet(root)
    line = (f"- blocking: {verdicts.walled_key('')} (high): "
            "details are inside the holdout wall")
    assert line in packet, packet
    assert "HS-005" not in packet, packet
    assert "empty-key title" not in packet, packet
