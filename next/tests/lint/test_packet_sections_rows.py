"""Every ``Row("packet", <section>, ...)`` of the surveys package names a
section some packet holds — one of :data:`vsdd.state.surveys.packet.
DEFAULT_SECTIONS` or one a frame's ``PACKET_SECTIONS`` declares (ORCH-284):
a row placed after a name no packet knows fails at once, at the lint, not
silently in some packet. Source-checked (ast), so the walk cannot miss a
registration; it is held non-empty by name, not by count (ORCH-69)."""

from __future__ import annotations

import ast
from pathlib import Path

SURVEYS = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py" / "vsdd" / "state" / "surveys"


def _tuple_of_strings(node) -> tuple[str, ...]:
    """The strings of a tuple literal of strings, or of a tuple literal
    whose entries are a string or a ``(string, string)`` pair — the shape of
    ``PACKET_SECTIONS``."""
    names: list[str] = []
    for entry in node.elts:
        if isinstance(entry, ast.Constant) and isinstance(entry.value, str):
            names.append(entry.value)
        elif isinstance(entry, ast.Tuple) and entry.elts and \
                isinstance(entry.elts[0], ast.Constant):
            names.append(entry.elts[0].value)
        else:
            raise AssertionError(f"unexpected section entry: {ast.dump(entry)}")
    return tuple(names)


def test_every_packet_row_names_a_known_section():
    """Each ``Row("packet", <section>, ...)`` names a section of
    ``DEFAULT_SECTIONS`` or of some frame's ``PACKET_SECTIONS``."""
    known: set[str] = set()
    rows: list[tuple[str, str]] = []
    for path in sorted(SURVEYS.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        known |= set(_sections_of(tree, "DEFAULT_SECTIONS"))
        known |= set(_sections_of(tree, "PACKET_SECTIONS"))
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id == "Row"):
                continue
            if len(node.args) < 2:
                continue
            table = node.args[0]
            if isinstance(table, ast.Constant) and table.value == "packet":
                section = node.args[1]
                assert isinstance(section, ast.Constant) and isinstance(section.value, str), (
                    f"{path.name}: the packet row's section is not a literal")
                rows.append((path.name, section.value))
    assert known, "DEFAULT_SECTIONS is gone from surveys/packet.py"
    # the walk is not empty, by name: the rows the round knows stand
    for module, section in (("row_conflict.py", "issues"),
                            ("row_packets.py", "assessment"),
                            ("row_packets.py", "issues"),
                            ("row_ingest_packet.py", "toolchain")):
        assert (module, section) in rows, (module, section)
    for module, section in rows:
        assert section in known, (
            f"{module}: the packet row placed after {section!r} names no "
            "section of DEFAULT_SECTIONS or of a frame's PACKET_SECTIONS")


def _sections_of(tree: ast.Module, name: str) -> tuple[str, ...]:
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == name
            for target in node.targets
        ) and isinstance(node.value, ast.Tuple):
            return _tuple_of_strings(node.value)
    return ()
