"""The split of the ``unit`` job's part unit-2, held apart from the landed rules.

ORCH-1256 (fix-hosted-17): the hosted macOS leg ``unit-2`` of the check/10 run
47873764429 took 71.4 minutes of the job's 75, about twice every other part on
both systems, and the part held every ``tests/unit/test_fi*.py`` — every
``test_fix_*.py``, the fix rounds' files, the part that grows with every round.
The split of 2026-12-07 cuts at the letter behind ``test_f``:

- unit-2  ``tests/unit/test_e*.py tests/unit/test_f[!i]*.py``
- unit-6  ``tests/unit/test_fi*.py``

so a name with a character behind ``test_f`` — ``test_fi`` and what follows it
— falls in exactly one part, whatever stands behind the ``fi``. Measured on the
worker at commit ca58bdf1 on 2026-12-07: the two halves ran 1,294 and 1,339
seconds through the queue, 49.1 and 50.9 per cent of the part's measured time,
the cut nearest the halves that keeps every pattern live; the part collected
2,917 tests, 1,012 and 1,905 of them a half. Recorded here as measured, not
asserted: no count of the collected files or of the parts is pinned in this
file, only the shape of the cut.

This file is read alone in a fresh process, as a hosted leg runs it by its own
name's part: it imports no module of ``tests/lint`` and reads ``ci.yml``
through ``tests.tree`` and ``yaml`` itself. The landed rules of the split live
in ``tests/lint/test_ci_legs_split.py`` with their breaks in
``tests/unit/ci_legs_breaks.json``; this file's breaks live in
``tests/unit/fix_hosted_17_breaks.json``.
"""

from __future__ import annotations

import fnmatch
import tomllib

import yaml

from tests.tree import tree_path

WORKFLOW_ROW = "next/.github/workflows/ci.yml"
PYPROJECT_ROW = "next/pyproject.toml"

#: The words of the split of 2026-12-07, part by part, each word named for
#: what it matches and nothing else (no ordinal, no before, no after).
WORDS_OF_TEST_E_AND_TEST_F_NOT_I = ["tests/unit/test_e*.py", "tests/unit/test_f[!i]*.py"]
WORDS_OF_TEST_FI = ["tests/unit/test_fi*.py"]

#: The one name of the tree the cut leaves in no part, said by name with its
#: reason, as the ruling of the split asks ((f)(1)): no character stands
#: behind ``test_f`` in ``test_f.py``, so ``test_f[!i]*.py`` does not take it
#: (the ``[!i]`` takes the ``.``) and ``test_fi*.py`` does not either. A word
#: added for this name alone is the plain file name or a pattern that matches
#: nothing today, which L2 refuses; a widened word of unit-2 such as
#: ``test_f[!i]*py`` takes it, which the ruling of 2026-12-07 does not take;
#: L1 turns red the day such a file appears.
LEFT_IN_NO_PART = ("tests/unit/test_f.py",)

#: The family of names at the two edges of the cut: whether the character
#: directly behind ``test_f`` is ``i`` decides the part (``test_fi*.py`` or
#: ``test_f[!i]*.py``). A name of the family left out of every part fails the
#: family loop of the edge test below; a name taken by two parts fails it as
#: a twice-covered name.
EDGE_OF_TEST_F_NOT_I = (
    "tests/unit/test_fa.py",
    "tests/unit/test_fh.py",
    "tests/unit/test_fj.py",
    "tests/unit/test_f_.py",
    "tests/unit/test_f0.py",
    "tests/unit/test_fI.py",
)
EDGE_OF_TEST_FI = (
    "tests/unit/test_fi.py",
    "tests/unit/test_fix.py",
    "tests/unit/test_fix_.py",
    "tests/unit/test_fiz.py",
)


def _workflow() -> dict:
    return yaml.safe_load(tree_path(WORKFLOW_ROW).read_text(encoding="utf-8"))


def _parts() -> dict[str, list[str]]:
    """The one table of parts: the include rows' words, keyed by the part
    axis in its order."""
    matrix = _workflow()["jobs"]["unit"]["strategy"]["matrix"]
    rows = {str(row["part"]): str(row["tests"]).split() for row in matrix["include"]}
    axis = [str(value) for value in matrix["part"]]
    return {part: rows[part] for part in axis if part in rows}


def _collected() -> list[str]:
    """Every file pytest would collect under the testpaths directories but
    tests/lint, read from pyproject's testpaths and the tree's files."""
    pyproject = tomllib.loads(tree_path(PYPROJECT_ROW).read_text(encoding="utf-8"))
    testpaths = [path for path in pyproject["tool"]["pytest"]["ini_options"]["testpaths"]
                 if path != "tests/lint"]
    files: set[str] = set()
    for testpath in testpaths:
        for pattern in ("test_*.py", "*_test.py"):
            files.update(path.relative_to(tree_path("next")).as_posix()
                         for path in (tree_path("next") / testpath).rglob(pattern))
    return sorted(files)


def _hits(relpath: str, parts: dict[str, list[str]]) -> list[str]:
    """The parts whose words take the file, as the landed rule computes them:
    a directory word what lies under it, a pattern what fnmatch matches."""
    return [part for part, words in parts.items()
            if any(fnmatch.fnmatch(relpath, word) or relpath == word
                   or relpath.startswith(word.rstrip("/") + "/") for word in words)]


def _part_with_words(parts: dict[str, list[str]], words: list[str]) -> str:
    found = [part for part, held in parts.items() if held == words]
    assert len(found) == 1, f"exactly one part holds the words {words}: {found}"
    return found[0]


def test_unit_2_is_split_at_the_letter_behind_test_f() -> None:
    """The words of the split of 2026-12-07 stand in the table of parts: one
    part keeps ``test_e*`` beside ``test_f[!i]*``, one takes ``test_fi*``."""
    parts = _parts()
    _part_with_words(parts, WORDS_OF_TEST_E_AND_TEST_F_NOT_I)
    _part_with_words(parts, WORDS_OF_TEST_FI)


def test_every_test_file_is_in_exactly_one_part() -> None:
    """By the files on the tree, every collected test file falls in exactly
    one part's words — none uncovered, none twice-covered."""
    parts = _parts()
    files = _collected()
    assert files, "the listing of test files is not empty"
    for relpath in files:
        hit = _hits(relpath, parts)
        assert len(hit) == 1, f"{relpath} falls in {hit or 'no'} part"


def test_the_edge_family_of_the_cut_falls_in_one_part_each() -> None:
    """The family at the two edges of the cut, named name by name: every one
    falls in exactly one part, the ``test_fi`` names and what stands behind
    ``fi`` in the part of ``test_fi*``, the names with a character other than
    ``i`` behind ``test_f`` in the part of ``test_f[!i]*.py``; no name of the
    family is left in no part. The one name of the tree that is left in no
    part stands in LEFT_IN_NO_PART, said by name with its reason, and stays
    in no part; its loop heads the test, so a break that gives the name to a
    part fails there and not beside."""
    parts = _parts()
    for relpath in LEFT_IN_NO_PART:
        hit = _hits(relpath, parts)
        assert _hits(relpath, parts) == [], \
            (f"{relpath} is to stay in no part (LEFT_IN_NO_PART), and {hit} takes it: "
             "no character stands behind test_f, so test_f[!i]*.py does not take it "
             "(the [!i] takes the '.') and test_fi*.py does not either; a word added "
             "for this name alone is the plain file name or a pattern that matches "
             "nothing today, which L2 refuses; a widened word of unit-2 such as "
             "test_f[!i]*py takes it, which the ruling of 2026-12-07 does not take")
    rest = _part_with_words(parts, WORDS_OF_TEST_E_AND_TEST_F_NOT_I)
    fi = _part_with_words(parts, WORDS_OF_TEST_FI)
    for relpath in EDGE_OF_TEST_F_NOT_I + EDGE_OF_TEST_FI:
        hit = _hits(relpath, parts)
        assert len(hit) == 1, \
            f"{relpath} falls in {hit or 'no'} part: the cut leaves no name of the family out"
    for relpath in EDGE_OF_TEST_F_NOT_I:
        assert _hits(relpath, parts) == [rest], f"{relpath} belongs with test_f[!i]*"
    for relpath in EDGE_OF_TEST_FI:
        assert _hits(relpath, parts) == [fi], f"{relpath} belongs with test_fi*"


def test_no_parts_words_match_nothing() -> None:
    """Every word of every part takes at least one collected file today (a
    pattern matching nothing would fail the leg under failglob); a directory
    word is a directory of the tree."""
    parts = _parts()
    files = _collected()
    for part, words in parts.items():
        for word in words:
            if any(character in word for character in "*?["):
                assert any(fnmatch.fnmatch(relpath, word) for relpath in files), \
                    f"the pattern {word} of {part} matches no collected file today"
            else:
                assert (tree_path("next") / word).is_dir(), \
                    f"the directory word {word} of {part} is not in the tree"


def test_the_legs_follow_from_the_matrix() -> None:
    """Every part runs on ubuntu on both Pythons and on macOS on the floor:
    the one exclude row takes macOS off the newest Python of the list, the
    legs are the axes' product less that row, and their set is held against
    the pairs the matrix names, the count read from the matrix and said in
    the message."""
    matrix = _workflow()["jobs"]["unit"]["strategy"]["matrix"]
    parts = [str(value) for value in matrix["part"]]
    systems = [str(value) for value in matrix["os"]]
    pythons = [str(value) for value in matrix["python"]]
    assert systems == ["ubuntu-latest", "macos-latest"], "the two systems of the split"
    assert matrix["exclude"] == [{"os": "macos-latest", "python": pythons[-1]}], \
        "the one exclude row takes macOS off the newest Python of the list"
    excluded = {(str(row["os"]), str(row["python"])) for row in matrix["exclude"]}
    assert len(excluded) == 1, "the one exclude row stands"
    legs = [(os_value, python, part)
            for os_value in systems for python in pythons for part in parts
            if (os_value, python) not in excluded]
    expected_count = len(parts) * len(systems) * len(pythons) - len(excluded) * len(parts)
    assert len(legs) == expected_count, \
        f"{len(legs)} legs: every part on ubuntu on both Pythons and on macOS on the floor"
    expected_legs = {("ubuntu-latest", python, part) for python in pythons for part in parts}
    expected_legs |= {("macos-latest", pythons[0], part) for part in parts}
    assert set(legs) == expected_legs, \
        "the legs are every part on ubuntu on each Python and on macOS on the floor"
    assert len(set(legs)) == len(legs), "every leg one distinct check name"
