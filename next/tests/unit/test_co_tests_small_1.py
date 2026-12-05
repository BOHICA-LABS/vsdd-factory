"""The close-out round co-tests-small's own guards (launch co-tests-small.json).

One test per entry of the round that asks for one, and the round's break
table (``next/tests/unit/co_tests_small_breaks.json``) held honest:

- **WB-doctor-2**: the gh double's one-word lookup answers every path of
  the verb, so a future rewrite of the dispatch is measured.
- **WB-flags-core-2**: the parity helper's wrong-type walk over a sampled
  open-map member reports no phantom finding and still measures the member
  paths.
- **fix-gate-registry-r2-C1-1**: the gate-evidence test file is clean
  under ruff's default rule set, whose F841 the dead reload it had drew.

The breaks themselves are measured by the round's tool
(``rewrite/tools/run_breaks.py``), never by this file; the last test keeps
the table honest, as ``test_story_resume_table`` does for its round's.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from tests.tree import tree_path

HERE = Path(__file__).resolve().parent
NEXT = HERE.parents[1]
TABLE = HERE / "co_tests_small_breaks.json"


# ------------------------------------------------------------ WB-doctor-2 ---


def test_gh_double_answers_a_one_word_key_for_every_path_of_that_verb(tmp_path, monkeypatch, capsys):
    """``api`` carries its path as its next word, so the double's dispatch
    falls back to the one-word key: the answer comes from the api row for
    any path, and a one-word verb with no row is still unsupported."""
    from tests.doubles.gh import control, gh_double

    state = tmp_path / "state"
    control.seed(state, repo=tmp_path)
    control.set_api(state, {"/repos/acme/tally/rulesets/7": [200, '{"rules":[]}']})
    monkeypatch.setenv("GH_DOUBLE_STATE", str(state))

    code = gh_double.main(["api", "-i", "/repos/acme/tally/rulesets/7"])
    captured = capsys.readouterr()
    assert code == 0, captured.err
    assert captured.out.startswith("HTTP/2.0 200"), captured.out
    assert '"rules":[]' in captured.out

    code = gh_double.main(["ceremony"])
    captured = capsys.readouterr()
    assert code == 1
    assert "unsupported in the test double" in captured.err


# -------------------------------------------------------- WB-flags-core-2 ---


def test_parity_reports_no_member_phantoms_for_sampled_open_maps():
    """The wrong-type walk resolves a sampled open-map member's leaf through
    the member's own schema: no phantom finding for flags.approved.repo.x,
    and the member paths stay measured, not skipped (WB-flags-core-2)."""
    from tests.unit.config_schema_parity import MEASURED, problems
    from vsdd.flags import settings as ST

    found = problems(sections=("flags", "repo"), samples=ST.samples())
    assert found == [], found
    assert "flags.approved.repo.x" in MEASURED
    assert "flags.approved.repo.x.definitions_check" in MEASURED
    assert "flags.approved.repo.x.runbook" in MEASURED


# --------------------------------------------- fix-gate-registry-r2-C1-1 ---


def test_gate_evidence_test_file_is_ruff_clean():
    """The gate-evidence test file carries no dead local (ruff's default
    rule set, whose F841 the deleted reload drew): ruff passes by name."""
    target = HERE / "test_state_gate_evidence.py"
    done = subprocess.run(
        [sys.executable, "-m", "ruff", "check", "--no-cache", str(target)],
        capture_output=True, text=True, timeout=300,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    assert "All checks passed!" in done.stdout


# ------------------------------------------------------------ the table ---


def test_the_break_table_keeps_itself_honest():
    """The round's break table (``next/tests/unit/co_tests_small_breaks.json``):
    every entry's file exists, the old text stands in it exactly once, old
    and new differ, and every named test names a test of this tree."""
    table = json.loads(TABLE.read_text(encoding="utf-8"))
    assert isinstance(table, list) and table, "the break table is a non-empty array"
    ids = [entry["id"] for entry in table]
    assert len(ids) == len(set(ids)), "every break is named once"
    for entry in table:
        target = tree_path(entry["file"])
        assert target.is_file(), f"{entry['id']}: {entry['file']} does not exist"
        text = target.read_text(encoding="utf-8")
        assert entry["old"] != entry["new"], f"{entry['id']}: old and new are the same"
        found = text.count(entry["old"])
        assert found == 1, f"{entry['id']}: the old text stands {found} times, not once"
        assert entry["tests"], f"{entry['id']}: names no test"
        runner = entry.get("runner", "pytest")
        assert runner in ("node", "pytest"), f"{entry['id']}: runner {runner}"
        for test_id in entry["tests"]:
            path = NEXT / test_id.split("::")[0]
            assert path.is_file(), f"{entry['id']}: {test_id} does not exist"
            source = path.read_text(encoding="utf-8")
            if runner == "node":
                assert "test(" in source, f"{entry['id']}: {test_id} collects no node test"
            else:
                assert "def test_" in source, f"{entry['id']}: {test_id} is not a test of the tree"
