"""The ``report debt`` tests (plan 7, tests ``b``)."""

from __future__ import annotations

import json
import subprocess

from vsdd.state import registers

from .test_registers_ideas_support import closure, project, vsdd


def test_examples(tmp_path):
    """The worked examples, answered by hand from report-debt.md
    (b::examples)."""
    root = project(tmp_path)

    empty = registers.debt_report(root)
    assert set(empty) == {"ok", "units_read"} | {key for key, _ in registers.DEBT_ROWS}
    assert empty["ok"] and empty["units_read"] == 0
    assert empty["waivers"] == [] and empty["advisories"] == []
    assert empty["flags"] == []  # H7: flags off, the row is empty (3.5)

    # A closure with zero counts: no row, but counted as read.
    closure(root, "C1", "verify", "", verdict={"outcome": "converged", "waived": 0, "advisory": 0})
    zero = registers.debt_report(root)
    assert zero["units_read"] == 1
    assert zero["waivers"] == [] and zero["advisories"] == [] and zero["flaky"] == []

    # One waived finding: one waiver row.
    closure(root, "C1", "story", "S-1.01", verdict={"outcome": "converged", "waived": 1})
    one = registers.debt_report(root)
    assert one["waivers"] == [{"cycle": "C1", "unit": "story.S-1.01", "count": 1}]

    # Advisory 3, waived 2, flaky ["t::a"]: three rows.
    closure(
        root,
        "C2",
        "story",
        "S-1.02",
        verdict={"outcome": "converged", "waived": 2, "advisory": 3},
        flaky=["t::a"],
    )
    three = registers.debt_report(root)
    assert three["waivers"] == [
        {"cycle": "C1", "unit": "story.S-1.01", "count": 1},
        {"cycle": "C2", "unit": "story.S-1.02", "count": 2},
    ]
    assert three["advisories"] == [{"cycle": "C2", "unit": "story.S-1.02", "count": 3}]
    assert three["flaky"] == [{"cycle": "C2", "unit": "story.S-1.02", "tests": ["t::a"]}]
    assert three["units_read"] == 3

    # A closure with no verdict and no flaky: no rows.
    closure(root, "C2", "plan", "")
    bare = registers.debt_report(root)
    assert bare["units_read"] == 4
    assert all(row["unit"] != "plan" for row in bare["waivers"] + bare["advisories"])

    # A closed cycle is read; `_standing` with a baseline: one row.
    cycles_dir = root / ".factory/cycles"
    (cycles_dir / "C1").mkdir(exist_ok=True)
    (cycles_dir / "C1" / "cycle.json").write_text(
        json.dumps({"closed": "2026-11-20T00:00:00Z"}), encoding="utf-8"
    )
    closure(root, "C1", "cycle", "", closed_at="earlier")
    closure(root, "_standing", "ingest", "", baseline={"modules": 3})
    standing = registers.debt_report(root)
    assert standing["baselines"] == [
        {"cycle": "_standing", "unit": "ingest", "baseline": {"modules": 3}}
    ]

    # A baseline of {}: none.
    closure(root, "C1", "ingest", "", baseline={})
    none = registers.debt_report(root)
    assert none["baselines"] == [
        {"cycle": "_standing", "unit": "ingest", "baseline": {"modules": 3}}
    ]


def test_paths(tmp_path):
    """3.5; a corrupt closure exits 2 naming it; the state tree keeps its
    git status (b::paths)."""
    root = project(tmp_path)
    closure(root, "C1", "verify", "", verdict={"outcome": "converged", "waived": 4})

    code, payload, _err = vsdd(root, "report", "debt")
    assert (code, payload["ok"]) == (0, True)
    assert set(payload) == {"ok", "units_read"} | {key for key, _ in registers.DEBT_ROWS}
    assert payload["waivers"] == [{"cycle": "C1", "unit": "verify", "count": 4}]
    valid = sorted((root / ".factory/cycles/C1/units").glob("*.json"))[0]

    before = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=root / ".factory",
        capture_output=True,
        text=True,
    ).stdout
    code, payload, _err = vsdd(root, "report", "debt")
    after = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=root / ".factory",
        capture_output=True,
        text=True,
    ).stdout
    assert before == after

    units = root / ".factory/cycles/C1/units"
    (units / "corrupt.json").write_text("{not json", encoding="utf-8")
    code, payload, err = vsdd(root, "report", "debt")
    assert code == 2
    assert set(payload) == {"ok", "error"}
    assert "corrupt.json" in payload["error"]
    (units / "corrupt.json").unlink()

    # A closure that parses but fails the closure-record schema: exit 2
    # naming it (break: read a record without its schema).
    (units / "nosubject.json").write_text(
        json.dumps({"schema": 1, "workflow": "story", "cycle": "C1", "state": "open"}),
        encoding="utf-8",
    )
    code, payload, err = vsdd(root, "report", "debt")
    assert code == 2
    assert "nosubject.json" in payload["error"]
    (units / "nosubject.json").unlink()

    # A record that vanishes between the glob and the read is skipped: the
    # report goes out without it (break: an AttributeError on None).
    vanished = units / "vanished.json"
    vanished.symlink_to(units / "nowhere.json")
    code, payload, err = vsdd(root, "report", "debt")
    assert (code, payload["ok"]) == (0, True), (payload, err)
    assert payload["waivers"] == [{"cycle": "C1", "unit": "verify", "count": 4}]
    assert payload["units_read"] == 1

    # A directory whose name no safe segment allows is skipped, though a
    # valid closure inside it would be read if it were named — closure_path
    # builds every closure through safe_segment, so such a directory holds
    # no closure vsdd wrote (WR-registers-ideas-C1-1; break: call
    # closures_list without the guard).
    for name in ("C1 copy", ".trash"):
        visitor = root / ".factory/cycles" / name / "units"
        visitor.mkdir(parents=True)
        (visitor / valid.name).write_text(
            valid.read_text(encoding="utf-8"), encoding="utf-8"
        )
    code, payload, err = vsdd(root, "report", "debt")
    assert (code, payload["ok"]) == (0, True), (payload, err)
    assert payload["units_read"] == 1
    assert payload["waivers"] == [{"cycle": "C1", "unit": "verify", "count": 4}]
