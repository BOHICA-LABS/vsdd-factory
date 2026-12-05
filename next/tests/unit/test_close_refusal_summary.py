"""The close-refusal round's own guard (ORCH-115).

The node scenarios of the round run in node, every old line of the round's breaks table stands
exactly once in the file it names, and the relay's own sentence for a clerk that returned nothing
twice still stands in workflow-lib/prelude.js, the source the four workflow scripts are stamped
from. Standard library only.
"""

import json
import shutil
import subprocess
from pathlib import Path

from tests.tree import tree_path

NEXT = Path(__file__).resolve().parents[2]
TABLE = NEXT / "tests" / "unit" / "close_refusal_breaks.json"


def test_close_refusal_scenarios_pass_in_node() -> None:
    """The round's node suite: in all four landed scripts a close that refuses is an answer."""
    if not shutil.which("node"):
        raise AssertionError("node is not on PATH; the close-refusal scenarios cannot run")
    proc = subprocess.run(
        ["node", "--test", "tests/workflows/close_refusal.test.mjs"],
        cwd=NEXT,
        capture_output=True,
        text=True,
        timeout=600,
        stdin=subprocess.DEVNULL,
    )
    out = (proc.stdout + proc.stderr)[-8000:]
    assert proc.returncode == 0, f"node close-refusal tests failed:\n{out}"


def test_break_rows_stand_once_in_their_files() -> None:
    """Every old of the breaks table stands exactly once in the file the row names."""
    rows = json.loads(TABLE.read_text())
    assert len(rows) > 0, "the breaks table is empty"
    for row in rows:
        text = tree_path(row["file"]).read_text()
        count = text.count(row["old"])
        assert count == 1, f"{row['id']}: {row['file']} holds the old line {count} times"


def test_the_relays_own_sentence_stands_in_the_prelude() -> None:
    """The composer keeps the relay's own sentence out of a refusal's word, and the sentence
    itself stays in the prelude the four scripts are stamped from."""
    prelude = (NEXT / "workflow-lib" / "prelude.js").read_text()
    assert "The clerk step returned nothing, twice." in prelude
