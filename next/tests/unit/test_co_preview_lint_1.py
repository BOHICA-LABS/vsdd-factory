"""The co-preview-lint round's own records: its table of breaks is sound."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

TABLE = ROOT / "next" / "tests" / "unit" / "co_preview_lint_breaks.json"


def test_each_break_old_stands_exactly_once():
    """Every break's ``old`` is text that stands exactly once in its file,
    so the breaker applies each break where it means to (the walk over the
    table is not empty)."""
    entries = json.loads(TABLE.read_text(encoding="utf8"))
    assert entries, "the table of breaks is empty"
    for entry in entries:
        text = (ROOT / entry["file"]).read_text(encoding="utf8")
        standing = text.count(entry["old"])
        assert standing == 1, (
            f"{entry['id']}: the break's old stands {standing} times "
            f"in {entry['file']}"
        )


def test_each_break_names_its_tests():
    """Every break names the tests that hold it and the file it breaks,
    so a held break is tied to the line it guards."""
    entries = json.loads(TABLE.read_text(encoding="utf8"))
    for entry in entries:
        assert entry["tests"], f"{entry['id']}: no tests named"
        assert entry["file"], f"{entry['id']}: no file named"
        assert entry["why"], f"{entry['id']}: no why given"
