"""The rules of the ``unit`` job's split, held apart from the grammar (CI-10).

``tests/lint/test_ci_workflow.py`` holds the workflow's grammar; this file
holds the split itself, each rule with a break in the table of
``next/tests/unit/ci_legs_breaks.json`` (the tool over the table is the
round's proof that the break reddens the rule's test):

- L1  every file pytest collects under the testpaths directories other than
      tests/lint is in exactly one part, computed with fnmatch over the listing;
- L2  every word of a part is a testpaths directory or a pattern with a
      wildcard in one, never a plain file name, and every pattern matches a
      file today;
- L3  every leg takes its words from the one table of parts, whatever its
      system and its Python: no part is defined for one system;
- L4  the matrix is the ruled one: the two systems, the Python list over the
      roster's floor, the parts, one exclude row that names macos-latest with
      the last Python of the list, one include row a part, and the legs that
      follow; the limit of 75 minutes, fail-fast false;
- L5  bash expands every pattern to the files fnmatch gives it, run as the
      step runs it (failglob, LC_ALL=C), and a pattern that matches nothing
      exits non-zero;
- L6  a new file made in a scratch copy of the listing falls in exactly one
      part.

No test here pins the number of the unit patterns: another pattern passes
with the ranges changed and nothing else.
"""

from __future__ import annotations

import fnmatch
import json
import re
import subprocess
import tomllib

from test_ci_validate import ROSTER_PATH  # one home for the roster's path (WR-ci-12)
from test_ci_workflow import NEXT, load_ci, leg_matrices, pyproject_testpaths
from tests.tree import tree_path

BREAKS_PATH = NEXT / "tests" / "unit" / "ci_legs_breaks.json"

UNIT_STEP_NAME = "Python tests"
COLLECTED_NAMES = ("test_*.py", "*_test.py")


def collected_files() -> list[str]:
    """Every file pytest collects under the testpaths directories but tests/lint."""
    testpaths = [tp for tp in pyproject_testpaths() if tp != "tests/lint"]
    files: set[str] = set()
    for tp in testpaths:
        for name in COLLECTED_NAMES:
            files.update(p.relative_to(NEXT).as_posix() for p in (NEXT / tp).rglob(name))
    return sorted(files)


def parts_of(matrix: dict) -> dict[str, list[str]]:
    """The one table of parts: the include rows' words, keyed by the part axis
    in its order — a part the axis lost is no part, whatever its row says."""
    rows = {str(row["part"]): str(row["tests"]).split() for row in matrix["include"]}
    axis = [str(v) for v in matrix["part"]]
    return {part: rows[part] for part in axis if part in rows}


def covering_parts(relpath: str, parts: dict[str, list[str]]) -> list[str]:
    """The parts whose words take the file: a directory word takes what lies
    under it, a pattern what fnmatch matches against the path."""
    hit: list[str] = []
    for part, words in parts.items():
        if any(fnmatch.fnmatch(relpath, word) or relpath == word
               or relpath.startswith(word.rstrip("/") + "/") for word in words):
            hit.append(part)
    return hit


def unit_job() -> dict:
    return load_ci()["jobs"]["unit"]


def test_L1_every_collected_file_in_exactly_one_part() -> None:
    """L1: the split leaves no test file uncovered and none twice-covered."""
    parts = parts_of(unit_job()["strategy"]["matrix"])
    files = collected_files()
    assert files, "the listing of test files is not empty"
    for relpath in files:
        hit = covering_parts(relpath, parts)
        assert len(hit) == 1, f"{relpath} falls in {hit or 'no'} part"


def test_L2_words_are_directories_or_patterns() -> None:
    """L2: a word is a testpaths directory or a wildcarded pattern in one,
    never a plain file name; every pattern matches a file today."""
    testpaths = pyproject_testpaths()
    files = collected_files()
    words = [word for words in parts_of(unit_job()["strategy"]["matrix"]).values()
             for word in words]
    assert words, "the table of parts has words"
    for word in words:
        if word in testpaths:
            continue
        assert word.startswith("tests/"), f"the word {word} is outside tests/"
        assert any(ch in word for ch in "*?["), \
            f"the word {word} is a plain file name, not a pattern (CI-10)"
        assert any(fnmatch.fnmatch(relpath, word) for relpath in files), \
            f"the pattern {word} matches no collected file today"


def test_L3_same_words_on_both_systems() -> None:
    """L3: one table of parts serves every leg; no include row names a system."""
    job = unit_job()
    matrix = job["strategy"]["matrix"]
    for row in matrix["include"]:
        assert set(row) == {"part", "tests"}, \
            f"an include row names its part and its words and no system: {row}"
    parts = parts_of(matrix)
    assert parts, "the table of parts is not empty"
    legs = leg_matrices(job)
    assert legs, "the unit job has legs"
    for leg in legs:
        assert str(leg["tests"]).split() == parts[str(leg["part"])], \
            f"leg {leg} takes its words from the one table of parts"


def test_L4_the_ruled_matrix() -> None:
    """L4: the matrix of the ruling — two systems, the Pythons over the
    roster's floor, the parts, the one exclude row on the newest Python, one
    include row a part — and the legs that follow from it."""
    job = unit_job()
    matrix = job["strategy"]["matrix"]
    assert job["timeout-minutes"] == 75, "the limit of 75 minutes is kept"
    assert job["strategy"]["fail-fast"] is False
    assert list(matrix["os"]) == ["ubuntu-latest", "macos-latest"]
    pythons = [str(v) for v in matrix["python"]]
    roster = tomllib.loads(ROSTER_PATH.read_text(encoding="utf-8"))["platform"]
    assert len(pythons) == 2 and pythons[0] == roster["python_floor"], \
        f"the Python list opens at the roster's floor {roster['python_floor']}: {pythons}"
    parts = [str(v) for v in matrix["part"]]
    assert parts == [str(row["part"]) for row in matrix["include"]], \
        "one include row a part, in the part axis's order"
    assert matrix["exclude"] == [{"os": "macos-latest", "python": pythons[-1]}], \
        "the one exclude row takes macOS off the last Python of the list"
    legs = {(leg["os"], str(leg["python"]), str(leg["part"])) for leg in leg_matrices(job)}
    expected = {("ubuntu-latest", python, part) for python in pythons for part in parts}
    expected |= {("macos-latest", pythons[0], part) for part in parts}
    assert legs == expected, "every part on ubuntu on each Python, every part on macOS on the floor"


def test_L5_bash_expands_patterns_as_fnmatch(tmp_path) -> None:
    """L5: the step's own shell settings expand every pattern to the files
    fnmatch gives, and a pattern that matches nothing fails the leg."""
    job = unit_job()
    step = next(s for s in job["steps"] if s.get("name") == UNIT_STEP_NAME)
    assert "shopt -s failglob" in step["run"], "a pattern matching nothing fails the leg"
    assert re.search(r"^LC_ALL=C\s*$", step["run"], re.M), "a range means the same bytes everywhere"

    files = collected_files()
    words = [word for words in parts_of(job["strategy"]["matrix"]).values() for word in words]
    patterns = [word for word in words if any(ch in word for ch in "*?[")]
    assert patterns, "the table of parts has patterns"
    script = tmp_path / "step.sh"
    for pattern in patterns + ["tests/unit/test_[e-f]*.zzz"]:  # the last matches nothing
        script.write_text(
            "shopt -s failglob\nLC_ALL=C\nprintf '%s\\n' " + pattern + "\n", encoding="utf-8"
        )
        done = subprocess.run(
            ["bash", "--noprofile", "--norc", "-eo", "pipefail", str(script)],
            cwd=str(NEXT), capture_output=True, text=True, timeout=60,
        )
        if pattern.endswith(".zzz"):
            assert done.returncode != 0, f"failglob fails a pattern that matches nothing: {pattern}"
            continue
        assert done.returncode == 0, done.stdout + done.stderr
        expanded = {line for line in done.stdout.splitlines() if line.strip()}
        expected = {relpath for relpath in files if fnmatch.fnmatch(relpath, pattern)}
        assert expanded == expected, f"bash expands {pattern} as fnmatch does"


def test_L6_a_new_file_falls_in_one_part() -> None:
    """L6: a new test file, in a scratch copy of the listing, falls in exactly
    one part by its name — digit, capital or late letter, in unit or hooks."""
    parts = parts_of(unit_job()["strategy"]["matrix"])
    scratch_listing = [
        "tests/unit/test_zz_new.py",
        "tests/unit/test_0new.py",
        "tests/unit/test_Enew.py",
        "tests/hooks/test_zz_new.py",
        "tests/unit/test_comark.py",
        "tests/unit/test_co_axle.py",
        "tests/unit/test_co_final_product_7_case.py",
    ] + collected_files()
    for relpath in scratch_listing:
        hit = covering_parts(relpath, parts)
        assert len(hit) == 1, f"{relpath} falls in {hit or 'no'} part"


def test_breaks_table_wellformed() -> None:
    """Every break's `old` stands exactly once in its file, so the tool over
    the table applies each break where it says it does."""
    entries = json.loads(BREAKS_PATH.read_text(encoding="utf-8"))
    assert entries, "the table of breaks is not empty"
    for entry in entries:
        assert set(entry) == {"id", "file", "old", "new", "tests", "why"}, \
            f"break {entry.get('id')} carries {sorted(entry)}"
        text = tree_path(entry["file"]).read_text(encoding="utf-8")
        assert text.count(entry["old"]) == 1, \
            f"break {entry['id']}: the old text stands once in {entry['file']}"
        assert entry["tests"], f"break {entry['id']} names the tests it must redden"
