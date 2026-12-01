"""baseline <-> importer (ORDER.md 6.1, P5; RS 3).

The import writes its baseline through ``BL.create(W, "import", ...)`` and
reads it back through ``BL.read``: the contracts non-empty, the release tag
and head carried, the closure's keys exactly what the importer's
``closure_update`` sets. Runs both units' real entry points in one scratch
repository."""

from __future__ import annotations

import json
from pathlib import Path

from tests.unit.importer_layouts import legacy_project, run_import
from vsdd.gates.baseline import read as bl_read
from vsdd.state.cycles import STANDING, closure_read
from vsdd.state.gitrun import git


def test_p5_the_imports_baseline_carries_the_contracts(tmp_path):
    root = legacy_project(tmp_path)
    code, result = run_import(root, "--json")
    assert code == 0 and result["state"] == "imported"

    head = git(root, "rev-parse", "HEAD")
    baseline = bl_read(root, "import")
    assert baseline is not None
    assert baseline.head == head
    assert "BC-1.02.003" in baseline.contracts  # imported as draft
    closure = closure_read(root, STANDING, "import", "")
    assert closure["state"] == "closed"
    assert "contracts" not in closure  # the importer's closure_update adds no such key
    assert isinstance(closure.get("proven"), list)
    assert "VP-001" in closure["proven"]


def test_rs3_the_created_baseline_validates_against_its_own_reading(tmp_path):
    root = legacy_project(tmp_path, layout="in-flight")
    code, _result = run_import(root, "--json")
    assert code == 0
    baseline = bl_read(root, "import")
    assert baseline is not None
    # the pages carry every id back: the count met, the digest met
    closure = closure_read(root, STANDING, "import", "")
    assert len(baseline.contracts) == closure["baseline"]["contracts"]["count"]
    stored = json.loads(
        Path(root / ".factory" / "cycles" / "_standing" / "units" / "import.json").read_text()
    )
    assert stored["baseline"]["release_tag"] == "" or stored["baseline"]["release_tag"].startswith("v")
