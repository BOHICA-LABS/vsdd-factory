"""The packet rows (D10, RR L3): the ``spec`` and ``plan`` lines, the
 packet of any other kind byte for byte the base's, and the flag lines'
 place in the ingest frame's ``spec`` decision. Until flags-plan is on the
 tree the counts and the departures are read through a stand-in module
 carrying the promise's names, patched where the rows read it (FP-3;
 no ``sys.modules`` stand-in, E11)."""

from __future__ import annotations

import pytest

from . import flags_lifecycle_project as FL


@pytest.fixture
def pc_standin(monkeypatch):
    """The plan module flags-plan promises: ``PC.choice`` with counts and
    ``PC.departures`` with rows, as FP-3's cells name them, hung where the
    rows read the plan module."""
    import types
    from types import SimpleNamespace

    import vsdd.flags.lifecycle as lifecycle

    module = types.ModuleType("vsdd.flags.plan_checks")
    module.choice = lambda root: SimpleNamespace(
        metrics={"counts": {"seats": 3, "flags": 1}})
    module.departures = lambda root, cycle: [
        {"story": "S-2.01", "reason": "the seat is behind the flag",
         "flag": "checkout-v2"}]
    monkeypatch.setattr(lifecycle, "_plan_checks", lambda: module)
    return module


def test_spec(pc_standin, tmp_path):
    """pk::spec — D10's lines and L3's two endings, held by both; the
    counts line from ``PC.choice``, the record's title, the declined
    line."""
    root = FL.project(tmp_path)
    from vsdd.flags.lifecycle import packet_spec

    detail = {"_kind": "spec", "accepted": ["ADR-007"]}
    lines = packet_spec(root, "c-1", detail)
    assert lines[-1] == ("- spec confirms the flag system of ADR-007: "
                         "`spec approve flags=named`")
    text = "\n".join(lines)
    assert "- the flag system: source named, standard openfeature, " \
           "removal answered by human" in text
    assert "- the record ADR-007" in text
    assert "- the proposal's counts: seats 3, flags 1" in text

    # the opposite line: nothing to confirm
    FL.write_toolchain(root, FL.toolchain_text(enabled=False))
    lines = packet_spec(root, "c-1", {"_kind": "spec", "accepted": []})
    assert lines[-1] == ("- This approval confirms no flag system: a plain "
                         "approve; flags= is refused.")

    # no [flags] table: the row prints nothing
    FL.write_toolchain(root, "[commands]\ntest = \"pytest -q\"\n")
    assert packet_spec(root, "c-1", {"_kind": "spec", "accepted": []}) == []

    # the proposal unreadable: M5 with its bullet and the relative path
    root2 = FL.project(tmp_path / "unreadable")
    (root2 / ".factory/specs/architecture/toolchain.toml").write_text(
        "[flags\nbroken", encoding="utf-8")
    lines = packet_spec(root2, "c-1", {"_kind": "spec",
                                       "accepted": ["ADR-007"]})
    assert len(lines) == 1
    assert lines[0].startswith(
        "- the flag proposal in .factory/specs/architecture/toolchain.toml"
        " cannot be read (")
    assert lines[0].endswith("vsdd gate spec --only flags names the fault")

    # a project with no toolchain file: the row prints no fault
    root3 = FL.project(tmp_path / "bare")
    (root3 / ".factory/specs/architecture/toolchain.toml").unlink()
    assert packet_spec(root3, "c-1", {"_kind": "spec",
                                      "accepted": ["ADR-007"]}) == []


def test_plan(pc_standin, tmp_path):
    """pk::plan — a line a departure, read from ``PC.departures``."""
    root = FL.project(tmp_path)
    from vsdd.flags.lifecycle import packet_plan

    lines = packet_plan(root, "c-1", {"_kind": "plan"})
    assert lines == ["- S-2.01: the seat is behind the flag "
                     "(flag checkout-v2)"]


def test_plan_without_the_module(tmp_path, monkeypatch):
    """Until flags-plan is on the tree, the line names the promise."""
    import vsdd.flags.lifecycle as lifecycle

    monkeypatch.setattr(lifecycle, "_plan_checks", lambda: None)
    from vsdd.flags.lifecycle import packet_plan

    lines = packet_plan(FL.project(tmp_path), "c-1", {"_kind": "plan"})
    assert lines == ["- the flag departures wait for flags-plan (F-FILL)"]


def test_plan_departure_faults(tmp_path, monkeypatch):
    """pk — ORCH-353: a fault ``PC.departures`` raises beside 5.1's tuple —
    a ``GitError`` of the store's reads, a ``ValueError`` of its own code —
    is the row's cannot-read line, never a survey row left unprinted."""
    import vsdd.flags.plan_checks as PC
    from vsdd.flags.lifecycle import packet_plan
    from vsdd.state.gitrun import GitError

    root = FL.project(tmp_path)

    def raises(exc):
        def inner(root, cycle):
            raise exc
        return inner

    monkeypatch.setattr(PC, "departures",
                        raises(GitError("the head is gone", 128, "fatal: x")))
    lines = packet_plan(root, "c-1", {"_kind": "plan"})
    assert lines == ["- the flag departures cannot be read: the head is gone"]

    monkeypatch.setattr(PC, "departures", raises(ValueError("bad row")))
    lines = packet_plan(root, "c-1", {"_kind": "plan"})
    assert lines == ["- the flag departures cannot be read: bad row"]


def test_off_same(tmp_path, monkeypatch):
    """pk::off_same — any other packet is byte for byte the base's: the
    packet of a project with no toolchain file, built with the flag rows,
    is the bytes the tree builds with the flag rows blinded (H4 removed),
    and no packet of another kind holds a flag line."""
    import vsdd.state.surveys as surveys
    import vsdd.state.surveys.packet as packet
    from vsdd.state.cycles import cycle_write

    root = FL.project(tmp_path)
    (root / ".factory/specs/architecture/toolchain.toml").unlink()
    cycle_write(root, {"id": "c-2", "kind": "product",
                       "title": "Second", "route": "standard",
                       "opened": "2026-12-01T00:00:00Z", "baseline": "",
                       "request": "brief"})
    bare = {"summary": "the specification is ready to approve",
            "accepted": ["ADR-007"]}

    def packet_bytes(cycle: str) -> bytes:
        row = packet.open_unit_decision(root, cycle=cycle, kind="spec",
                                        detail=dict(bare))
        path = (root / ".factory/cycles" / cycle / "decisions"
                / f"{row['id']}.md")
        return path.read_bytes()

    with_flags = packet_bytes("c-1")
    # the tree with H4 removed: every flag row blinded, the base's rows
    # building the packet's bytes
    real_rows_after = surveys.rows_after

    def without_flag_rows(table, step):
        return [(name, fn) for name, fn in real_rows_after(table, step)
                if not name.startswith("flag")]

    monkeypatch.setattr(surveys, "rows_after", without_flag_rows)
    without_flags = packet_bytes("c-2")
    monkeypatch.undo()
    assert with_flags == without_flags

    # and no packet of another kind holds a flag line
    from vsdd.flags.lifecycle import packet_plan, packet_release, packet_spec

    bare_detail = {"summary": "the unit needs a decision"}
    assert packet_spec(root, "c-1", bare_detail) == []
    assert packet_plan(root, "c-1", bare_detail) == []
    assert packet_release(root, "c-1", bare_detail) == []
    assert packet_spec(root, "c-1", {"_kind": "ingest"}) == []
    assert packet_release(root, "c-1", {"_kind": "spec"}) == []


def test_kinds(tmp_path):
    """pk::kinds — the ingest frame's ``spec`` decision: the flag lines and
    their place in the packet, between the toolchain's and the estimate's
    sections."""
    root = FL.project(tmp_path)
    from vsdd.state.surveys.packet import open_unit_decision

    row = open_unit_decision(
        root, cycle="c-1", kind="spec",
        detail={"summary": "the specification is ready to approve",
                "accepted": ["ADR-007"]})
    packet = (root / ".factory/cycles/c-1/decisions/spec.md").read_text(
        encoding="utf-8")
    assert row["id"] == "spec"
    # ORCH-469's ruling, reading (A): a declared section whose field is
    # empty and whose rows speak prints no empty line — the flag rows are
    # asked after the section `toolchain`, they speak, and the toolchain
    # section's empty line is not printed. The first anchor is the line of
    # the section before.
    recommended_at = packet.find("the recommended step returned no recommended")
    flags_at = packet.find("- the flag system: source named")
    estimate_at = packet.find("the estimate step returned no estimate")
    assert recommended_at > -1 and flags_at > -1 and estimate_at > -1
    assert "the toolchain step returned no toolchain" not in packet
    assert recommended_at < flags_at < estimate_at
