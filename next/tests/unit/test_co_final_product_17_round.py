"""The close-out round co-final-product-17 (widen-hand-commits-1-r2-C1-4):
a record file whose bytes are not UTF-8 is a corrupt record that names the
path, not a bare ``UnicodeDecodeError``, and an opening of a decision passes
over such a sibling the way it passes over a sibling that does not parse."""

from __future__ import annotations

import pytest

from .state_fixtures import make_project
from vsdd.state import decisions
from vsdd.state.store import StoreCorrupt, read_record

# The finding's bytes: JSON-shaped text the decoder refuses at position 9.
BAD_BYTES = b'{"run": "\xff\xfe"}'


def test_read_record_bad_bytes_are_corrupt(tmp_path):
    """Record bytes that are not UTF-8 raise ``StoreCorrupt`` naming the
    path, as a file that does not parse does (widen-hand-commits-1-r2-C1-4);
    a caller that catches ``StoreError`` alone around ``read_record`` no
    longer faults on such a file."""
    path = tmp_path / "record.json"
    path.write_bytes(BAD_BYTES)
    with pytest.raises(StoreCorrupt) as exc:
        read_record(path)
    assert exc.value.code == "corrupt"
    assert str(path) in str(exc.value)


def test_open_decision_passes_over_undecodable_sibling(tmp_path):
    """An opening passes over a sibling whose bytes are not UTF-8 and names
    its path among the skipped ones, as for a sibling that does not parse
    (the remainder of ORCH-413 part (1)); the readable listing catches the
    corrupt-record error alone, so the mapping in ``read_record`` is the
    whole repair. The builders are the decisions' landed ones
    (``test_unreadable_sibling_stops_no_opening``)."""
    root = make_project(tmp_path)
    corrupt = decisions._decision_path(root, "product-1", "spec.wrecked")
    corrupt.parent.mkdir(parents=True, exist_ok=True)
    corrupt.with_suffix(".json").write_bytes(BAD_BYTES)

    opened = decisions.decision_open(root, cycle="product-1", kind="spec",
                                     packet="# again\n",
                                     now="2026-12-01T12:00:00Z")
    assert opened["follows"] == 0  # no readable spec record anywhere
    assert "cycles/product-1/decisions/spec.wrecked.json" in (
        opened["unreadable_siblings"]), opened
