"""ORCH-113: with no cycle open the status still lists the standing cycle's
open decisions — the ingest's spec decision — in the JSON and in the
briefing (launch fix-status-standing). tr.

The base behaviour these cases hold: ``_cycle_part`` returned before its
decisions part, so ``vsdd status --json`` answered ``"decisions": []`` while
the same object's ``next`` named the decision (args.decisions ``["spec"]``),
and the text report printed no waiting line.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _fresh_repo import repo  # noqa: E402
from vsdd.state import status_report  # noqa: E402

SUMMARY = "Does the recovered baseline stand as the specification?"
PACKET = ".factory/cycles/_standing/decisions/spec.md"


def _mounted(tmp_path, name="proj"):
    root = repo(tmp_path, name)
    from _repo import run_init

    run_init(root, "init")
    return root


def _open_ingest_spec(root):
    """The ingest's own decision, opened the way the import opens it: kind
    spec, no subject (the id is the kind), the digest of the project's spec
    set bound so the decision reads open and not stale."""
    from vsdd.state.decisions import decision_open
    from vsdd.state.digests import spec_digest

    decision_open(
        root,
        cycle="_standing",
        kind="spec",
        packet=f"# spec\n\n{SUMMARY}\n",
        digest=spec_digest(root)[0],
    )


def _text(root, *args):
    """The plain text command in process, its own environment: HOME is the
    project's parent, never a person's home (test_status_cmd's pattern)."""
    import io

    from vsdd.cli.dispatch import main as dispatch_main

    out, err = io.StringIO(), io.StringIO()
    code = dispatch_main(
        ["-C", str(root), *args],
        stdout=out,
        stderr=err,
        stdin_tty=True,
        environ={"HOME": str(root.parent)},
    )
    return code, out.getvalue(), err.getvalue()


# (a) the object -------------------------------------------------------------


def test_standing_decision_listed_with_no_cycle_open(tmp_path):
    root = _mounted(tmp_path)
    _open_ingest_spec(root)
    obj = status_report.status(root)
    assert obj["cycle"] is None
    assert obj["others"] == []
    rows = obj["decisions"]
    assert len(rows) == 1, rows
    row = rows[0]
    assert row["id"] == "spec"
    assert row["kind"] == "spec"
    assert row["question"] == SUMMARY
    assert row["packet"] == PACKET
    assert row["blocked"] is False


def test_no_decision_no_change(tmp_path, monkeypatch):
    """(c) with no cycle open and no open decision, the object is what the
    base computes: the decisions part adds no row, no problem and no key.
    The base's behaviour is computed on the same project with the decisions
    part made a no-op, and the two objects are held equal key for key with
    ``now`` fixed — not by pinning the object's whole ``problems`` list,
    which every SECTIONS row's ``collect`` and ``problems`` verbs feed (the
    class of ORCH-69; finding fix-status-standing-C1-1)."""
    from vsdd.schema import load_registry, validate

    root = _mounted(tmp_path)
    obj = status_report.status(root, now="2026-12-02T00:00:00Z")
    assert obj["decisions"] == []
    assert obj["decisions_more"] == 0
    assert obj["cycle"] is None
    assert obj["others"] == []
    assert obj["stories"] == []
    # every key the shipped status schema requires is carried, and the
    # object validates against it — no key lost or added on this path
    registry = load_registry(Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "schemas")
    assert validate(obj, registry["status.schema.json"], registry) == []
    again = status_report.status(root, now="2026-12-02T00:00:00Z")
    assert again == obj

    # the base: the same project, its decisions part a no-op
    def silent(_obj, _root, _cycle_id, _problems):
        return None

    monkeypatch.setattr(status_report, "_decisions_part", silent)
    base = status_report.status(root, now="2026-12-02T00:00:00Z")
    assert base == obj


def test_the_decisions_part_runs_once(monkeypatch, tmp_path):
    """(fix-status-standing-C1-1) the decisions part runs exactly once, with
    no cycle open and with one open: the round's break M1 — the call moved
    above the ``if not open_cycles`` branch — runs it a second time with a
    cycle open and is caught here."""
    from .state_fixtures import open_cycle

    calls = []
    real = status_report._decisions_part

    def counting(obj, root, cycle_id, problems):
        calls.append(cycle_id)
        real(obj, root, cycle_id, problems)

    monkeypatch.setattr(status_report, "_decisions_part", counting)
    root = _mounted(tmp_path)
    status_report.status(root)
    assert calls == ["_standing"], calls
    calls.clear()
    open_cycle(root, "auth-sso")
    status_report.status(root)
    assert calls == ["auth-sso"], calls


def test_unreadable_standing_record_one_failure_with_a_cycle_open(tmp_path):
    """(f) with a cycle open too, an unreadable standing record is exactly
    one decisions ``section_failed`` — the round's break M1 (the call moved
    above the branch) answers two, once for ``_standing`` and once for the
    open cycle (finding fix-status-standing-C1-1)."""
    from .state_fixtures import open_cycle

    root = _mounted(tmp_path)
    open_cycle(root, "auth-sso")
    directory = root / ".factory" / "cycles" / "_standing" / "decisions"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "oops.json").write_text("{not json", encoding="utf-8")
    obj = status_report.status(root)
    named = [
        problem
        for problem in obj["problems"]
        if problem.get("code") == "section_failed"
        and problem.get("text", "").startswith("the decisions could not be listed")
    ]
    assert len(named) == 1, obj["problems"]
    assert obj["condition"] == "ready"


def test_settled_standing_decision_not_listed(tmp_path):
    """(d) a settled standing decision is not an open one."""
    from vsdd.state.decisions import settle_decision

    root = _mounted(tmp_path)
    _open_ingest_spec(root)
    settle_decision(root, "spec@_standing", "approve", {}, "", "sess_terminal")
    obj = status_report.status(root)
    assert obj["decisions"] == []


def test_cycle_open_and_standing_decision_both_listed(tmp_path):
    """(e) with a cycle open, its decisions and the standing one are both
    listed — the hunk changes only the no-cycle path."""
    from .state_fixtures import open_cycle
    from vsdd.state.decisions import decision_open

    root = _mounted(tmp_path)
    open_cycle(root, "auth-sso")
    decision_open(
        root,
        cycle="auth-sso",
        kind="blocked",
        reason="stuck",
        packet="# blocked.s-9.01\n\nWaive the lockout race?\n",
        subject="s-9.01",
    )
    decision_open(
        root,
        cycle="_standing",
        kind="brief",
        packet="# brief.q-1\n\nStanding question?\n",
        subject="q-1",
    )
    obj = status_report.status(root)
    ids = [row["id"] for row in obj["decisions"]]
    assert "blocked.s-9.01" in ids
    assert "brief.q-1" in ids
    assert obj["cycle"]["id"] == "auth-sso"


def test_unreadable_standing_record_names_the_decisions(tmp_path):
    """(f) a standing decision record that cannot be read is a
    ``section_failed`` naming the decisions, as it is with a cycle open,
    and the report still answers."""
    root = _mounted(tmp_path)
    directory = root / ".factory" / "cycles" / "_standing" / "decisions"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "oops.json").write_text("{not json", encoding="utf-8")
    obj = status_report.status(root)
    named = [
        problem
        for problem in obj["problems"]
        if problem.get("code") == "section_failed"
        and problem.get("text", "").startswith("the decisions could not be listed")
    ]
    assert named, obj["problems"]
    assert obj["condition"] == "ready"


# (b) the briefing -----------------------------------------------------------


def test_standing_decision_in_the_text_report(tmp_path):
    root = _mounted(tmp_path)
    _open_ingest_spec(root)
    obj = status_report.status(root)
    text = status_report.render(obj, "sess_1")
    assert "No cycle is open." in text
    assert "Waiting on you (1)" in text
    assert "spec" in text
    assert PACKET in text
    assert "/vsdd-factory:decide spec" in text


# (g) the real command -------------------------------------------------------


def test_command_json_lists_the_standing_decision(tmp_path):
    from _fresh_repo import cli
    from vsdd.schema import load_registry, validate

    root = _mounted(tmp_path)
    _open_ingest_spec(root)
    code, data, err = cli(root, "status", "--json")
    assert code == 0, err
    rows = data["decisions"]
    assert [row["id"] for row in rows] == ["spec"]
    assert rows[0]["packet"] == PACKET
    # the route's answer and the report agree: an id the Next line names is
    # listed among the open decisions, whichever way the route answers
    nxt = data["next"]
    named = list((nxt.get("args") or {}).get("decisions") or [])
    listed = {row["id"] for row in rows}
    assert named == ["spec"]
    assert set(named) <= listed
    registry = load_registry(Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "schemas")
    assert validate(data, registry["status.schema.json"], registry) == []
    # and the text command prints the waiting line for it
    tcode, tout, terr = _text(root, "status")
    assert tcode == 0, terr
    assert "Waiting on you (1)" in tout
    assert PACKET in tout
