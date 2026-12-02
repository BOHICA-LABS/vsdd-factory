"""The round's own guards (fix-import-titles; fix-battery-import-C1-1).

The minted change request carries ids only: ``Resume E-<n>`` and one
``- <story id>`` line per story in flight (state/imports/plan.py
``_plan_requests``), so the stories marker the battery plants in an old
story's and an old epic's title rides in no request, and the titles stay in
the stories class. Here the real import runs over an old-layout source with
two epics in flight and the requests are read as a person reads them; a rule
row of the import's rules table is held covered only by the import's own
record (ORCH-71 part 2); and the round's own breaks table
(import_titles_breaks.json) is held to the honesty every breaks table is
held to.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.unit import test_index_wall_markers as batt
from vsdd.hooks.model import _HookProject
from vsdd.state.requests import request_read

ROOT = Path(__file__).resolve().parents[3]
NEXT = ROOT / "next"
TABLE = Path(__file__).resolve().parent / "import_titles_breaks.json"

#: A second epic in flight beside the battery's E-2: two stories, no marker
#: of their own beyond what ``import_plants`` already carries.
SECOND_EPIC = {
    "stories/E-3/epic.md": batt.fm_text(
        "document_type: epic\nepic_id: E-3\n",
        "\n# Epic E-3: the second epic\n\nbody of the second epic.\n",
    ),
    "stories/E-3/S-3.01.md": batt.fm_text(
        "document_type: story\nstory_id: S-3.01\nstatus: in-progress\n"
        "behavioral_contracts: [BC-1.02.003]\n",
        "\n# Story S-3.01: first of the second\n\nbody.\n\n"
        "## Acceptance criteria\n\n- works\n",
    ),
    "stories/E-3/S-3.02.md": batt.fm_text(
        "document_type: story\nstory_id: S-3.02\nstatus: in-progress\n"
        "behavioral_contracts: [BC-1.02.003]\n",
        "\n# Story S-3.02: second of the second\n\nbody.\n\n"
        "## Acceptance criteria\n\n- works\n",
    ),
}


def test_the_import_titles_breaks_table_is_honest():
    """Every entry of the round's own table names a file that exists, an old
    text that stands in it exactly once and differs from the break's new
    text, and pytest ids that name collected tests — the honesty
    battery_import_breaks.json is held to by
    tests/unit/test_battery_import_table.py."""
    entries = json.loads(TABLE.read_text(encoding="utf-8"))
    assert isinstance(entries, list) and len(entries) >= 3
    wanted: dict[str, list[str]] = {}
    for entry in entries:
        file = ROOT / entry["file"]
        assert file.exists(), (entry["id"], entry["file"])
        text = file.read_text(encoding="utf-8")
        assert text.count(entry["old"]) == 1, (
            entry["id"], f'{entry["old"]!r} stands {text.count(entry["old"])}x'
        )
        assert entry["old"] != entry["new"], entry["id"]
        assert entry["tests"], entry["id"]
        for test in entry["tests"]:
            assert test.startswith("tests/"), (entry["id"], test)
            wanted.setdefault(test, []).append(entry["id"])
    collected = _collected(sorted(wanted), sys.executable, os.environ.copy())
    for test, ids in sorted(wanted.items()):
        assert test in collected, (ids, test, "did not collect")


def _collected(test_ids: list[str], python: str, environment: dict) -> set[str]:
    """The node ids pytest collects of ``test_ids``, run by ``python`` —
    the interpreter running this test."""
    out = subprocess.run(
        [python, "-B", "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider",
         *test_ids],
        cwd=NEXT, capture_output=True, text=True, env=environment,
    )
    assert out.returncode == 0, out.stdout + out.stderr
    return {line for line in out.stdout.splitlines() if line.startswith("tests/")}


@pytest.fixture(scope="module")
def two_epic_scene(tmp_path_factory):
    """The real import over the marked plants plus a second epic in flight:
    built, imported, and read into class sources the battery's own way."""
    root = tmp_path_factory.mktemp("import-titles") / "factory-import"
    plants = batt.import_plants()
    plants.update(SECOND_EPIC)
    batt.build_import(root, plants)
    batt.battery_import(root)
    _HookProject.build(root, {"HOME": str(root.parent)})
    return root


def test_two_epics_in_flight_mint_requests_carrying_ids_only(two_epic_scene):
    """Each minted request reads ``Resume E-<n>`` and one ``- <story id>``
    line per story, nothing else: the stories marker rides in no request,
    and the titles stay in the converted stories where the rows allowed to
    read them still can."""
    root = two_epic_scene
    m = batt.MARKERS
    first = request_read(root, "CR-001")
    second = request_read(root, "CR-002")
    assert first is not None and second is not None, (first, second)
    assert first["title"] == "Resume E-2", first["title"]
    assert second["title"] == "Resume E-3", second["title"]
    assert [line for line in first["body"].splitlines() if line.strip()] == ["- S-2.01"]
    assert [line for line in second["body"].splitlines() if line.strip()] == [
        "- S-3.01", "- S-3.02",
    ]
    for record in (first, second):
        text = (root / ".factory" / "requests" / ("%s.md" % record["id"])).read_text(
            encoding="utf-8")
        assert m["stories"] not in text, record["id"]
    # the titles stay in the stories class: the converted story keeps its
    # marked title, which the rows allowed to read stories still read
    story = (root / ".factory" / "stories" / "E-2" / "S-2.01.md").read_text(
        encoding="utf-8")
    assert m["stories"] in story


def test_a_move_row_is_covered_only_by_a_converted_entry_of_its_own_kind():
    """ORCH-71 part 2: the epic row's glob matches the story's plant too, so
    coverage by path alone would count the epic row covered by another row's
    plant; the check reads the import's own record and names the row by kind
    and glob."""
    from tests.unit.test_index_wall_markers import uncovered_rows
    from vsdd.state.imports import rules as import_rules

    move_rows = import_rules.load()["move"]
    epic = next(row for row in move_rows if row["kind"] == "epic")
    story = next(row for row in move_rows if row["kind"] == "story")
    report = {
        "converted": [
            {"from": "stories/E-2/S-2.01.md", "to": ".factory/stories/E-2/S-2.01.md",
             "kind": "story", "id": "S-2.01"},
        ],
        "not_imported": [],
    }
    missing = uncovered_rows([epic, story], [], report)
    assert missing == ["epic: %s" % epic["from"]], missing
    ridden = dict(report, converted=report["converted"] + [
        {"from": "stories/E-2/epic.md", "to": ".factory/stories/E-2/epic.md",
         "kind": "epic", "id": "E-2"},
    ])
    assert uncovered_rows([epic, story], [], ridden) == []


def test_a_move_row_of_a_shared_kind_is_covered_by_no_other_rows_entry():
    """ORCH-71: rows share a kind -- the two verification-property rows do
    -- so a kind match alone would cover the lower row from VP-001's
    converted entry; the check reads each row's own glob too, and a report
    whose only converted entry is VP-001's leaves the lower row uncovered by
    name."""
    from tests.unit.test_index_wall_markers import uncovered_rows
    from vsdd.state.imports import rules as import_rules

    wanted = ("specs/verification-properties/VP-*.md",
              "specs/verification-properties/vp-*.md")
    rows = [row for row in import_rules.load()["move"] if row["from"] in wanted]
    assert [row["from"] for row in rows] == list(wanted)
    report = {
        "converted": [
            {"from": "specs/verification-properties/VP-001.md",
             "to": ".factory/specs/verification-properties/VP-001.md",
             "kind": "verification-property", "id": "VP-001"},
        ],
        "not_imported": [],
    }
    missing = uncovered_rows(rows, [], report)
    assert missing == [
        "verification-property: specs/verification-properties/vp-*.md"], missing


def test_a_leave_row_is_covered_only_by_a_not_imported_path_of_its_own():
    """ORCH-71: the three leave rows of the rules table stand covered only
    when a ``not_imported`` path each glob matches rides in the import's own
    record; with the index plant alone the gitkeep and the evaluations rows
    are named."""
    from tests.unit.test_index_wall_markers import uncovered_rows
    from vsdd.state.imports import rules as import_rules

    rows = import_rules.load()["leave"]
    report = {"converted": [], "not_imported": ["specs/INDEX.md"]}
    missing = uncovered_rows([], rows, report)
    assert missing == ["leave **/.gitkeep",
                       "leave holdout-scenarios/evaluations/**"], missing
