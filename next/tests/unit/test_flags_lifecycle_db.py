"""The debt rows (3.5; H6, H7): ``vsdd report debt`` carries ``flags``,
the sweep's figure counts them, off they are empty; the figures of the
last check and the past-removal rows, read from the project's records."""

from __future__ import annotations

from .state_fixtures import make_project


def _off_or_on(tmp_path, *, on: bool):
    root = make_project(tmp_path)
    path = root / ".factory" / "factory.toml"
    text = path.read_text(encoding="utf-8")
    if on:
        text += ("\n[flags]\nenabled = true\n"
                 "[flags.approved]\ndecision = \"ADR-007\"\nsource = \"named\"\n"
                 "removal = \"human\"\n")
    else:
        text += "\n[flags]\nenabled = false\n"
    path.write_text(text, encoding="utf-8")
    return root


def _plant_memory(root) -> None:
    """The last flags check's figures, in the memory ``TC.last`` reads —
    the record the check itself writes, no schema name, capped."""
    from vsdd.flags.tree_checks import mem_path
    from vsdd.state.store import write_record

    mem_path(root).parent.mkdir(parents=True, exist_ok=True)
    write_record(mem_path(root), {
        "schema": 1,
        "checks": {"flags": {
            "gate": "release", "sha": "a" * 40,
            "flags": {"bypasses_n": 2, "defaults_n": 1,
                      "reads": {"unkeyed": 4}, "unknown": ["legacy"],
                      "unmeasured": ["the kill switch's seconds"]},
        }},
    }, cap=6000)


def test_rows_and_figure(tmp_path):
    """db::rows, ::figure — H6: ``report debt`` answers the ``flags`` rows
    read from the root, the closures serving the other rows; the rows
    carry the last check's figures and a past-removal row a due and a
    not-on flag each, with the flag's on state (3.5); the sweep's figure
    counts them as their number of rows; H7's landed tests read
    ``DEBT_ROWS``."""
    from tests.unit import flags_jobs_project as F
    from tests.unit.test_flags_lifecycle_rm import _enable
    from vsdd.flags import lifecycle as LC
    from vsdd.gates.sweeps.debt import figure
    from vsdd.state import registers

    root = _off_or_on(tmp_path, on=True)
    _plant_memory(root)

    # a due flag that is on, and a met flag that is not on
    t = F.tree(tmp_path / "tree", gate="sweep", records={
        "dueme": {"story": "S-9.01", "remove_when": "date:2026-01-01"},
        "offme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _enable(t.root, "dueme")
    t.commit({"defs/flags.toml": F.DEFS_BODY + 'dueme = "true"\n'})
    # the tree the removal rows read stands: the integration worktree at
    # the head the test built (the definitions cannot be listed without it)
    from vsdd.state import worktrees

    # before the worktree stands, the debt answer names the way on, not
    # git's complaint at a path that is not there (r2-C1-1)
    early = registers.debt_report(t.root)["flags"]
    assert any(row["what"] == "not-measured"
               and "the integration worktree is not there yet" in row["why"]
               for row in early), early
    assert not any("git is not available" in row.get("why", "")
                   for row in early), early

    worktrees.set_integration(t.root, t.head)
    _plant_memory(t.root)
    report = registers.debt_report(t.root)
    rows = report["flags"]
    assert set(report) == {"ok", "units_read"} | {k for k, _ in registers.DEBT_ROWS}
    assert rows == LC.debt(t.root)
    assert {"what": "bypasses", "count": 2} in rows
    assert {"what": "unkeyed", "count": 4} in rows
    assert {"what": "defaults", "count": 1} in rows
    assert {"what": "unknown", "count": 1} in rows
    assert any(row["what"] == "not-measured"
               and "kill switch" in row["why"] for row in rows)
    past = [row for row in rows if row["what"] == "past-removal"]
    assert {row["flag"]: (row["on"], row["decision"]) for row in past} == {
        "dueme": (True, "none"), "offme": (False, "none")}

    counted = figure(report)
    assert counted["flags"] == len(rows)

    # the figures stand alone where the tree holds no flag records
    report_root = registers.debt_report(root)
    assert {"what": "bypasses", "count": 2} in report_root["flags"]
    assert not [row for row in report_root["flags"]
                if row["what"] == "past-removal"]

    # off: the row is empty (3.5)
    off = _off_or_on(tmp_path / "off", on=False)
    assert registers.debt_report(off)["flags"] == []


def test_configuration_fault(tmp_path):
    """db — the configuration cannot be read: a not-measured row naming
    the fault, never a silent nothing (5.1 row 2;
    WR-flags-lifecycle-8)."""
    from vsdd.flags.lifecycle import debt

    root = _off_or_on(tmp_path, on=True)
    (root / ".factory" / "factory.toml").write_text("[flags\nbroken",
                                                    encoding="utf-8")
    rows = debt(root)
    assert rows and rows[0]["what"] == "not-measured"
    assert "configuration" in rows[0]["why"]
