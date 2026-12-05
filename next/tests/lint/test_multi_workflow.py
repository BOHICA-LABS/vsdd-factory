"""The multi workflow's lint: the node suite through pytest, the tie of the
script's stages to the hub's due table, the manifest's row, and the absence
of a dictated ``--head`` (plan widen/wave-5 hub-run.md 7, the ``lint::``
rows). Standard library only, plus the shipped package."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
SCRIPT = NEXT / "plugins" / "vsdd-factory" / "workflows" / "multi.js"
MANIFEST = NEXT / "plugins" / "vsdd-factory" / "py" / "vsdd" / "hooks" / "workflow-scripts.toml"

# The hand-written region of the script: everything outside the stamped prelude.
SOURCE = SCRIPT.read_text(encoding="utf-8")
_OPEN = ">" * 3 + " stamped:prelude"
_CLOSE = "<" * 3 + " stamped:prelude"
_START = SOURCE.index("// " + _OPEN)
_END = SOURCE.index("// " + _CLOSE)
HAND_WRITTEN = SOURCE[:_START] + SOURCE[_END + len("// " + _CLOSE):]


def test_lint_node() -> None:
    """The multi scenario suite passes in node (lint::node)."""
    proc = subprocess.run(
        ["node", "--test", "tests/workflows/multi.test.mjs"],
        cwd=NEXT,
        capture_output=True,
        text=True,
        timeout=600,
    )
    out = (proc.stdout + proc.stderr)[-8000:]
    assert proc.returncode == 0, f"node multi tests failed:\n{out}"


def test_lint_node_universal() -> None:
    """The universal tests run over the shipped script (the UNIVERSAL export)."""
    proc = subprocess.run(
        ["node", "--test", "tests/workflows/universal.test.mjs"],
        cwd=NEXT,
        capture_output=True,
        text=True,
        timeout=600,
    )
    out = (proc.stdout + proc.stderr)[-8000:]
    assert proc.returncode == 0, f"node universal tests failed:\n{out}"


def test_stages_tie_to_the_due_table() -> None:
    """The script's STAGES literal is the state's due table, in order (3.4):
    one list of the names, stated twice at most."""
    import sys

    sys.path.insert(0, str(NEXT / "plugins" / "vsdd-factory" / "py"))
    from vsdd.state import hub as SH

    match = re.search(
        r"^const STAGES = \[([^\]]*)\]", HAND_WRITTEN, re.M
    )
    assert match, "the script names no STAGES literal"
    stages = tuple(
        one.strip().strip("'\"") for one in match.group(1).split(",") if one.strip()
    )
    assert stages == tuple(SH.DUE)


def test_manifest_row_is_current() -> None:
    """The workflow manifest's multi row hashes the shipped bytes (O-MANIFEST)."""
    import tomllib

    manifest = tomllib.loads(MANIFEST.read_text(encoding="utf-8"))
    assert "multi" in manifest.get("scripts", {}), "the manifest holds no multi row"
    row = manifest["scripts"]["multi"]
    data = SCRIPT.read_bytes()
    assert row["bytes"] == len(data)
    assert row["sha256"] == hashlib.sha256(data).hexdigest()


def test_no_head_line_is_dictated() -> None:
    """No step starts a product, so no ``--head`` line is dictated
    (lint::no_env): the script names neither env start nor a --head."""
    assert "--head" not in HAND_WRITTEN
    assert "env start" not in HAND_WRITTEN


def test_every_option_is_spelled_whole() -> None:
    """Every option the script writes is a whole word (E14): the relayed
    commands carry no abbreviated long option."""
    for match in re.finditer(r"\s--[a-z][a-z0-9-]*", HAND_WRITTEN):
        option = match.group(0).strip()
        assert option in (
            "--json", "--wait", "--run", "--repo", "--outcome",
        ), option


def test_member_fields_the_script_reads_are_in_the_scenario_frame() -> None:
    """Each member field multi.js reads is a field the scenario's frame
    carries (lint::reads, WR-hub-run-11): the frame accesses of the hand
    written script resolve against `frame()` of multi_scenario.mjs, whose
    shape stubs the hub survey's frame. `name` and `path` — the members and
    paths the synthesis prompts read — are read by the script and required
    of every row."""
    proc = subprocess.run(
        ["node", "--input-type=module", "-e",
         "const m = await import('./tests/workflows/multi_scenario.mjs');"
         "process.stdout.write(JSON.stringify(m.frame()))"],
        cwd=NEXT, capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    frame = json.loads(proc.stdout)
    carried = set(frame["repos"][0])

    # the frame accesses the script makes (the hand written region)
    assert "frame.due" in HAND_WRITTEN and "frame.repos" in HAND_WRITTEN
    assert "due" in frame and isinstance(frame["repos"], list)
    # every member row field the script reads is carried by the frame's rows
    read = {match.group(1) for match in
            re.finditer(r"\bone\.(\w+)\b", HAND_WRITTEN)}
    known = {"name", "path", "state", "stories", "delivered", "part"}
    for field in read:
        assert field in known, f"unexpected member field read: {field}"
    for field in known & read | {"name", "path"}:
        assert field in carried, field
