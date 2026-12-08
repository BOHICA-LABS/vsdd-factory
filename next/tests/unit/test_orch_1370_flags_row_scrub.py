"""ORCH-1370: the ``flags_spec`` packet row of the ingest packet scrubs
its lines through :func:`vsdd.state.packets._scrub` with the project's
root, as the rows of ``row_ingest_packet.py`` scrub theirs (D33-21). The
world is the report of co-final-product-65's u2: with
``.factory/specs/architecture/toolchain.toml`` unreadable (mode 000), the
system's ``PermissionError`` text carries the file's absolute path, and the
unsrubbed row printed it into the tracked packet. Measured on the base
7c3b2e05 (2026-12-07)."""

from __future__ import annotations

import os

import pytest

from .test_packet_sections_units import _write_toolchain


def _flags_row(root, detail):
    from vsdd.state.surveys.row_flags_life import _spec

    return _spec(root, "_standing", detail)


def test_the_flags_row_of_an_unreadable_toolchain_file_holds_no_machine_path(
        tmp_path):
    """World u2: the toolchain file at mode 000 — the row answers the
    cannot-be-read sentence, and the sentence holds no absolute path. Red
    on the base: the system's error text rode into the line unsrubbed."""
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        pytest.skip("the tests run as uid 0: a mode-0 file is still readable")
    from tests.unit import survey_upkeep_project as sup

    root = sup.make(tmp_path / "proj")
    _write_toolchain(root)
    path = root / ".factory" / "specs" / "architecture" / "toolchain.toml"
    path.chmod(0o000)
    try:
        lines = _flags_row(root, {"_kind": "spec"})
    finally:
        path.chmod(0o644)
    assert len(lines) == 1, lines
    line = lines[0]
    assert line.startswith(
        "- the flag proposal in .factory/specs/architecture/toolchain.toml "
        "cannot be read ("), line
    assert "[Errno 13] Permission denied: " \
           "'.factory/specs/architecture/toolchain.toml'" in line, line
    assert str(root) not in line, line
    assert str(tmp_path) not in line, line
    assert line.endswith("vsdd gate spec --only flags names the fault"), line


def test_the_flags_row_without_a_machine_path_prints_as_before(tmp_path):
    """The bound: a world whose flag lines hold no machine path is printed
    byte for byte as the lifecycle module wrote it — the scrub is a no-op
    there."""
    from tests.unit import survey_upkeep_project as sup
    from vsdd.flags import lifecycle

    root = sup.make(tmp_path / "plain")
    detail = {"_kind": "spec"}
    direct = lifecycle.packet_spec(root, "_standing", detail)
    assert not any(str(root) in line for line in direct), direct
    assert _flags_row(root, detail) == direct
