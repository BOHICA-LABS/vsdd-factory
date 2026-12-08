"""The round co-final-product-272: the spec frame's close packet prints
each planned toolchain line through the one helper the ingest row prints
through — :func:`vsdd.state.surveys.row_ingest_packet._planned_row_line` —
so both frames scrub the machine paths out (D33-21, ORCH-1369) and keep the
plan's note after the cut (ORCH-836's class).

The fix's own guards — the report of co-final-product-65's worlds s3, s2m
and s8m, played against the real close — stand in the landed file the
rider names, ``tests.unit.test_co_final_product_65_round``; the flags row's
guard (ORCH-1370) stands in ``tests.unit.test_orch_1370_flags_row_scrub``.
This file holds the tests that have no home there: the bound of the fix —
a close whose planned lines hold no machine path and no line over the cap
prints byte for byte the frame's own form, the helper's scrub and clip
being no-ops there — and the cap's edge whole (the round's second pass,
co-final-product-272-2): every noted planned line of 1,196 to 1,204
own-form bytes keeps its note through both frames' packets, the helper's
cap measured on the line as the packet prints it (the callers' room for
the ``- `` bullet). Measured on the base 7c3b2e05 (2026-12-07): the s3
line carried ``x<root>/**`` into the tracked packet, the s2m packet line
ended `` …`` with no note, and the s8m member's lines carried the hub's
absolute path; at the edge, own-form 1,199 and 1,200 came back whole from
the helper and the fit cut the note's tail to `` …``."""

from __future__ import annotations

from .survey_plan_project import CYCLE
from . import survey_plan_project as spp
from . import survey_upkeep_project as sup
from .test_fix_toolchain_source_catch_all import _close_catch_all
from .test_packet_sections_units import _run, _write_toolchain

NOTE = "replaces the catch-all init wrote"


def _planned_packet_lines(packet: str) -> list:
    """The packet's planned toolchain lines: the close detail's own
    sections (the rows' lines start ``- [[repo]]`` at a hub; the frame's
    list prints ``- [paths] ...`` and ``- [commands] ...``)."""
    return [line for line in packet.split("\n")
            if line.startswith(("- [paths] ", "- [commands] ", "- [[repo]] "))]


def test_the_spec_close_prints_a_pathless_line_byte_for_byte(
        tmp_path, monkeypatch):
    """The bound of ORCH-1369's fix through the real close: a planned
    [paths] line within the cap that holds no machine path is printed
    byte for byte the frame's own form — the note appended, the value
    whole, no cut and no other word moved."""
    root, _data = _close_catch_all(
        tmp_path, monkeypatch, '[paths]\nsource = ["tally/**"]\n')
    packet = (root / ".factory" / "cycles" / CYCLE / "decisions"
              / "spec.md").read_text(encoding="utf-8")
    lines = _planned_packet_lines(packet)
    assert lines == [f"- [paths] source = ['tally/**'] ({NOTE})"], lines
    assert str(root) not in "\n".join(lines), lines


# ------------------------------------------------- the cap's edge, whole ---
# co-final-product-272-2 (ORCH-1369's edge): the helper's cap is measured
# on the line as the packet prints it — the frames' calls leave the room
# the ``- `` bullet takes, and the fit's 1,200-character clip never
# reaches a planned line.


#: The longest stem of a padded glob of the edge's world: well inside the
#: 255 bytes a file name may have (co-final-product-272-X1).
_STEM_MAX = 200


def _caps_edge_body(length: int) -> str:
    """A toolchain plan whose noted [paths] source line's own form — the
    planned line as :func:`spec._planned_line` gives it, note and all — is
    exactly ``length`` bytes: the catch-all's replacement beside padded
    globs that carry the difference, written over many TOML lines (the
    state validator refuses a body line of more than 1,000 characters).
    No padded glob's stem is longer than 200 characters, and no two are
    equal: the plan's class check asks the file system for each glob's
    literal stem, and a name longer than a file name may be (255 bytes)
    is an error of the system's own there — under Python 3.11 and 3.12
    the check raises on it and the close prints the file's refusal in
    place of the planned line, so the edge was never reached
    (co-final-product-272-X1: red in the hosted shape under 3.11)."""
    noted_tail = 36  # " (replaces the catch-all init wrote)"
    base = f"[paths] source = {['tally/**']}"
    deficit = length - len(base) - noted_tail
    # one padded glob adds 7 bytes (two quotes, the separator, /**)
    count = -(-deficit // (_STEM_MAX + 7))
    pad = deficit - 7 * count
    splits = [pad // count + (1 if at < pad % count else 0)
              for at in range(count)]
    assert all(1 <= one <= _STEM_MAX for one in splits), (length, splits)
    value = ["tally/**"] + [
        "qrstuvwxyz"[at] * one + "/**" for at, one in enumerate(splits)]
    own = f"[paths] source = {value}"
    assert len(f"{own} ({NOTE})".encode("utf-8")) == length, length
    lines = "".join(f' "{one}",\n' for one in value)
    return f"[paths]\nsource = [\n{lines}]\n"


def test_the_edges_world_asks_the_file_system_for_no_name_it_cannot_hold():
    """co-final-product-272-X1: every glob of the edge's world has a stem
    of at most 200 bytes and no two globs are equal, at every length the
    edge test walks — so the plan's class check, which asks the file
    system for each literal stem, meets no name longer than a file name
    may be, under any interpreter. Red on the world as first written (one
    or two stems of up to 795 characters): under Python 3.11 the real
    close printed '[Errno 36] File name too long' in place of the planned
    line and the edge test failed at its first length."""
    for length in range(1_196, 1_205):
        body = _caps_edge_body(length)
        globs = [line.strip().rstrip(",").strip('"')
                 for line in body.splitlines() if line.startswith(' "')]
        assert len(globs) == len(set(globs)) >= 2, (length, globs)
        for one in globs:
            for part in one.split("/"):
                assert len(part.encode("utf-8")) <= _STEM_MAX, (length, part)


def _the_noted_source_line(lines: list, length: int) -> str:
    noted = [one for one in lines if one.startswith("- [paths] source")]
    assert len(noted) == 1, (length, noted)
    return noted[0]


def test_every_noted_line_along_the_caps_edge_keeps_its_note(
        tmp_path, monkeypatch):
    """ORCH-1369's cap edge, the whole edge and not chosen cases: every
    noted planned line of 1,196 to 1,204 own-form bytes keeps its note —
    through the real spec close and through the ingest frame's packet —
    and the packet line is at most 1,200 characters and 1,202 bytes. Red
    on the helper's whole-form cap (either caller's room back to the
    default): at 1,199 and 1,200 own-form bytes the ``- `` bullet pushed
    the printed line past the fit's 1,200 characters and the packet cut
    the note's tail to `` …``."""
    for length in range(1_196, 1_205):
        body = _caps_edge_body(length)
        # the spec frame, through the real close
        root, _data = _close_catch_all(
            tmp_path / f"spec-{length}", monkeypatch, body)
        packet = (root / ".factory" / "cycles" / CYCLE / "decisions"
                  / "spec.md").read_text(encoding="utf-8")
        line = _the_noted_source_line(_planned_packet_lines(packet), length)
        assert line.endswith(f" ({NOTE})"), (length, line[-90:])
        assert len(line) <= 1_200, (length, len(line))
        assert len(line.encode("utf-8")) <= 1_202, (length, len(line))

        # the ingest frame, through the packet's own builder
        iroot = sup.make(tmp_path / f"ingest-{length}")
        from ._repo import set_keys

        set_keys(iroot, "paths", source=["**"])
        (iroot / "tally").mkdir(exist_ok=True)
        (iroot / "tally" / "stats.py").write_text("X = 1\n", encoding="utf-8")
        run_id = _run(iroot)
        spp.step_record(iroot, run_id, "synthesis", workflow="ingest",
                        status="done", summary="the recovered shape")
        spp.step_record(iroot, run_id, "security", workflow="ingest",
                        status="done", data={"findings": []})
        _write_toolchain(iroot, body)
        from vsdd.gates.baseline import create
        from vsdd.state.surveys import ingest as ingest_frame
        from vsdd.state.surveys.packet import open_unit_decision

        create(iroot, "ingest", head=sup.sb.head_of(iroot))
        open_unit_decision(
            iroot, cycle="_standing", kind="spec", unit="",
            detail={"summary": "the recovered baseline is ready to approve"},
            frame=ingest_frame)
        ipacket = ((iroot / ".factory" / "cycles" / "_standing" / "decisions")
                   / "spec.md").read_text(encoding="utf-8")
        iline = _the_noted_source_line(
            _planned_packet_lines(ipacket), length)
        assert iline.endswith(f" ({NOTE})"), (length, iline[-90:])
        assert len(iline) <= 1_200, (length, len(iline))
        assert len(iline.encode("utf-8")) <= 1_202, (length, len(iline))
