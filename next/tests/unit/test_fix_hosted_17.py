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

The split of 2026-12-09 (ORCH-1969): the hosted macOS leg of ``unit-1`` of run
48234731037 was cancelled at the bound of 75 minutes with its pytest line at 96
per cent, the whole part projecting to about 79 minutes there. The cut stands
inside the ``test_c`` names, by the digits behind ``test_co_final_product_``:
unit-1 keeps the names before ``test_c``, the ``test_c`` names with a character
other than ``o`` behind ``test_c``, the ``test_co`` names with a character
other than ``_`` behind ``test_co``, the ``test_co_`` names with a character
other than ``f`` behind the underscore, and the product's ``1*`` files;
``unit-7`` takes
the ``2*`` products; ``unit-8`` the ``3*`` to ``9*`` products and the seed ``r``
(``test_co_final_product_round.py``) with the ``test_d`` names. Measured on the
run's log against the collection of the tree it built (3,422 cases in 235
files): unit-1 about 24.2 minutes of that leg, unit-7 about 22.5, unit-8 about
32.6, each inside half the bound (37.5). Recorded here as measured, not
asserted: no count of the collected files or of the parts is pinned in this
file, only the shape of the cuts.

The split of 2026-12-10 (ORCH-2269): the hosted macOS leg of ``unit-8`` of run
48513696398 (check/22) was cancelled at the bound of 75 minutes with its pytest
line at 97 per cent and no failure; the same leg of run 48478930774 (check/21)
had ended at 73.1 minutes of test time. The cut stands at the first digit
behind ``test_co_final_product_``: ``unit-8`` keeps the ``3*`` products; the
new part ``unit-9`` takes the ``4*`` to ``9*`` products and the seed ``r`` with
the ``test_d`` names. The two words take together exactly the names the one
word ``[3-9r]*`` took, each name once, so the names the cut of 2026-12-09
leaves in no part stay in no part. Measured on the two runs' progress lines
against the order collected on the check/22 commit: the ``3*`` products about
41 minutes of the leg (one stretch of 1,214 seconds among them in both runs: a
case that waits about twenty minutes on macOS and passes), the ``4*`` to ``9*``
products about 16, the ``test_d`` names 17 or more. Recorded as measured, not
asserted.

The split of 2026-12-12 (ORCH-2543): the two macOS legs of run 48952535521
(check/34) that stood nearest the bound of 75, ``unit-5`` at 62.3 minutes and
``unit-9`` at 56.0, are each cut in two by file-name patterns, the new parts
named ``unit-10`` and ``unit-11``. The cut of ``unit-5`` stands at the letter
behind ``test_team_``: ``unit-5`` keeps ``test_s*.py`` and
``test_team_[!e-z]*.py``, ``unit-10`` takes ``test_team_[e-z]*.py`` with
``test_[u-z]*.py``. The cut of ``unit-9`` stands at the digit behind
``test_co_final_product_`` between 4 and 5: ``unit-9`` keeps
``test_co_final_product_[46-9r]*.py``, ``unit-11`` takes
``test_co_final_product_5*.py`` with ``test_d*.py``, the part that grows with
every round starting at the smaller figure. Projected on the two legs' own
logs of that run, not measured: unit-5 about 30.5 minutes, unit-10 about 33.1,
unit-9 about 35.0, unit-11 about 22.3, each inside half the bound (37.5).
Recorded here as measured, not asserted: no count of the collected files or of
the parts is pinned in this file, only the shape of the cuts.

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

#: The words of the split of 2026-12-09, part by part: unit-1 keeps the names
#: before ``test_c``, the ``test_c`` names with a character other than ``o``
#: behind ``test_c``, the ``test_co`` names with a character other than ``_``
#: behind ``test_co``, the ``test_co_`` names with a character other than
#: ``f`` behind the underscore, and the product's ``1*`` files; ``unit-7``
#: takes the ``2*`` products; the ``3*`` to ``9*`` products and the seed ``r``
#: with the ``test_d`` names, one part by that cut, are two since the cut of
#: 2026-12-10 (ORCH-2269): ``unit-8`` keeps the ``3*`` products, ``unit-9``
#: takes the ``4*`` to ``9*`` products and the seed ``r`` with the ``test_d``
#: names. That last part is cut again by the split of 2026-12-12 (ORCH-2543):
#: ``unit-9`` keeps the ``4*`` and the ``6*`` to ``9*`` products with the seed
#: ``r``, ``unit-11`` takes the ``5*`` products with the ``test_d`` names.
WORDS_OF_TEST_C_AND_THE_FIRST_PRODUCT_DIGIT = [
    "tests/unit/test_[!c-z]*.py",
    "tests/unit/test_c[!o]*.py",
    "tests/unit/test_co[!_]*.py",
    "tests/unit/test_co_[!f]*.py",
    "tests/unit/test_co_final_product_1*.py",
]
WORDS_OF_THE_SECOND_PRODUCT_DIGIT = ["tests/unit/test_co_final_product_2*.py"]
WORDS_OF_THE_THIRD_PRODUCT_DIGIT = ["tests/unit/test_co_final_product_3*.py"]
WORDS_OF_THE_LAST_PRODUCT_DIGITS_AND_TEST_D = [
    "tests/unit/test_co_final_product_[4-9r]*.py",
    "tests/unit/test_d*.py",
]

#: The one word the cut of 2026-12-10 divides: what it took, the two words
#: take together, each name once.
WORD_OF_THE_2026_12_09_LAST_PART = "tests/unit/test_co_final_product_[3-9r]*.py"

#: The words of the split of 2026-12-12, part by part: unit-9 keeps the 4*
#: and the 6* to 9* products with the seed r, unit-11 takes the 5* products
#: with the test_d names; unit-5 keeps the test_s names and the test_team_
#: names with a character other than e to z behind test_team_, unit-10 takes
#: the test_team_ names with e to z behind it and the test_ names from u to z.
WORDS_OF_THE_PRODUCT_DIGITS_BUT_THE_FIFTH = ["tests/unit/test_co_final_product_[46-9r]*.py"]
WORDS_OF_THE_FIFTH_PRODUCT_DIGIT_AND_TEST_D = [
    "tests/unit/test_co_final_product_5*.py",
    "tests/unit/test_d*.py",
]
WORDS_OF_TEST_S_AND_TEST_TEAM_NOT_E_TO_Z = [
    "tests/unit/test_s*.py",
    "tests/unit/test_team_[!e-z]*.py",
]
WORDS_OF_TEST_TEAM_E_TO_Z_AND_TEST_U_TO_Z = [
    "tests/unit/test_team_[e-z]*.py",
    "tests/unit/test_[u-z]*.py",
]

#: The one word the cut of 2026-12-12 divides for unit-5: what it took on the
#: tree, the four words of unit-5 and unit-10 take together, each name once.
WORD_OF_THE_2026_12_04_UNIT_5_PART = "tests/unit/test_[s-z]*.py"

#: The families at the edges of the cut of 2026-12-12: the character behind
#: ``test_team_`` (a to d, or e to z) and the character behind
#: ``test_co_final_product_`` (4, 6 to 9 and r, or 5 and the ``test_d`` names)
#: decide the part. A name of a family left out of every part fails the family
#: loop of the test below; a name taken by two parts fails it as a
#: twice-covered name.
EDGE_OF_TEST_TEAM_NOT_E_TO_Z = (
    "tests/unit/test_team_a.py",
    "tests/unit/test_team_d.py",
    "tests/unit/test_team_0.py",
    "tests/unit/test_team_am.py",
)
EDGE_OF_TEST_TEAM_E_TO_Z = (
    "tests/unit/test_team_e.py",
    "tests/unit/test_team_h.py",
    "tests/unit/test_team_s.py",
    "tests/unit/test_team_z.py",
)
EDGE_OF_THE_PRODUCT_DIGITS_BUT_THE_FIFTH = (
    "tests/unit/test_co_final_product_4.py",
    "tests/unit/test_co_final_product_40_round.py",
    "tests/unit/test_co_final_product_93_round.py",
    "tests/unit/test_co_final_product_r.py",
    "tests/unit/test_co_final_product_round.py",
)
EDGE_OF_THE_FIFTH_PRODUCT_DIGIT_AND_TEST_D = (
    "tests/unit/test_co_final_product_5.py",
    "tests/unit/test_co_final_product_50_round.py",
    "tests/unit/test_co_final_product_598_round.py",
    "tests/unit/test_d.py",
    "tests/unit/test_deltas.py",
)

#: The names the cut of 2026-12-12 leaves in no part, said by name with its
#: reason, as the ruling of the split asks: ``test_t.py`` and every ``test_t``
#: name that does not go on with ``eam_`` and one more character — no
#: character stands behind ``test_team_`` in ``test_team.py``, and behind
#: ``test_t`` a character other than ``e`` (``test_tools.py``) or a ``test_te``
#: name that does not go on with ``am_`` and one more character
#: (``test_te.py``, ``test_tea.py``) — so no word of unit-5 or unit-10 takes
#: it. None stands on the tree; a word that took them would match no file
#: today, which L2 and the leg's failglob refuse; L1 turns red the day such a
#: file appears. The cut of unit-9 leaves no name newly in no part: its two
#: classes take together the characters 4 to 9 and r, each once, and
#: ``test_d*.py`` stays one word.
LEFT_IN_NO_PART_BY_THE_2026_12_12_CUT = (
    "tests/unit/test_t.py",
    "tests/unit/test_te.py",
    "tests/unit/test_tea.py",
    "tests/unit/test_team.py",
    "tests/unit/test_teams.py",
    "tests/unit/test_team_.py",
    "tests/unit/test_tools.py",
)

#: The families at the edge of the cut of 2026-12-10: the first character
#: behind ``test_co_final_product_`` decides the part, ``3`` or one of ``4`` to
#: ``9`` and ``r``.
EDGE_OF_THE_THIRD_PRODUCT_DIGIT = (
    "tests/unit/test_co_final_product_3.py",
    "tests/unit/test_co_final_product_30_round.py",
    "tests/unit/test_co_final_product_399_round.py",
    "tests/unit/test_co_final_product_3r.py",
)
EDGE_OF_THE_LAST_PRODUCT_DIGITS_AND_TEST_D = (
    "tests/unit/test_co_final_product_4.py",
    "tests/unit/test_co_final_product_40_round.py",
    "tests/unit/test_co_final_product_93_round.py",
    "tests/unit/test_co_final_product_r.py",
    "tests/unit/test_co_final_product_round.py",
    "tests/unit/test_d.py",
    "tests/unit/test_deltas.py",
)

#: The names the cut of 2026-12-09 leaves in no part, said by name with its
#: reason, as the ruling of the split asks: a character behind ``test_c`` or
#: behind ``test_co`` that no word of the three parts takes — the ``.`` of
#: ``test_c.py`` and ``test_co.py`` (the ``[!c-z]`` and the ``[!o]`` take the
#: ``.``), and every ``test_co_f`` name other than a ``test_co_final_product``
#: word with a digit from 1 to 9 or an ``r`` behind ``product_`` (unit-1's
#: ``[!_]`` takes no underscore and its ``[!f]`` no ``f`` behind it: the
#: ``_f`` of ``test_co_f.py``, the families of ``test_co_fix_1.py`` and
#: ``test_co_final_spec_27_round.py``, the no-tail
#: ``test_co_final_product.py`` and ``test_co_final_product_0.py`` among
#: them). One more name of the kind stands in no part and is not held by the
#: tuple below: ``tests/unit/test_co_.py``, with nothing behind the underscore
#: (unit-1's ``[!_]`` takes no underscore, and behind the underscore its
#: ``[!f]`` would take the ``.`` and leave no ``.py``); L1 holds it as it holds
#: every file of the tree. ``tests/unit/test_f.py`` and
#: ``tests/unit/test_.py``, the names the cut of 2026-12-07 already leaves
#: out, stay out; L1 turns red the day any of the files appears.
LEFT_IN_NO_PART_BY_THE_2026_12_09_CUT = (
    "tests/unit/test_c.py",
    "tests/unit/test_co.py",
    "tests/unit/test_co_f.py",
    "tests/unit/test_co_fix_1.py",
    "tests/unit/test_co_final_spec_27_round.py",
    "tests/unit/test_co_final_product.py",
    "tests/unit/test_co_final_product_0.py",
)

#: The families at the edges of the cut of 2026-12-09: the character behind
#: ``test_c`` (``o`` or not) and behind ``test_co`` (``_f``, another with the
#: underscore, none at all), and the character behind ``test_co_final_product_``
#: (``1``, ``2``, ``3`` to ``9``, ``r``) decide the part. A name of a family
#: left out of every part fails the family loop of the test below; a name taken
#: by two parts fails it as a twice-covered name.
EDGE_OF_TEST_C_NOT_O = (
    "tests/unit/test_ca.py",
    "tests/unit/test_cz.py",
    "tests/unit/test_c0.py",
    "tests/unit/test_cI.py",
)
EDGE_OF_TEST_CO_WITHOUT_UNDERSCORE = (
    "tests/unit/test_comb.py",
    "tests/unit/test_cone.py",
    "tests/unit/test_cof.py",
    "tests/unit/test_coffee.py",
    "tests/unit/test_coux.py",
)
EDGE_OF_TEST_CO_UNDERSCORE_NOT_F = (
    "tests/unit/test_co_ax.py",
    "tests/unit/test_co_z9.py",
    "tests/unit/test_co_0.py",
)
EDGE_OF_THE_PRODUCT_DIGITS = (
    "tests/unit/test_co_final_product_102.py",
    "tests/unit/test_co_final_product_2.py",
    "tests/unit/test_co_final_product_31.py",
    "tests/unit/test_co_final_product_round.py",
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


def test_unit_1_is_split_inside_the_test_c_names() -> None:
    """The words of the split of 2026-12-09 stand in the table of parts: one
    part keeps the names before ``test_c`` beside the product's ``1*`` files,
    one takes the ``2*`` products; the ``3*`` to ``9*`` products and the
    ``test_d`` names, the cut's third part, stand as the two parts of the cut
    of 2026-12-10 and, since the cut of 2026-12-12, as the parts of the fifth
    digit and of the digits but the fifth."""
    parts = _parts()
    _part_with_words(parts, WORDS_OF_TEST_C_AND_THE_FIRST_PRODUCT_DIGIT)
    _part_with_words(parts, WORDS_OF_THE_SECOND_PRODUCT_DIGIT)
    _part_with_words(parts, WORDS_OF_THE_THIRD_PRODUCT_DIGIT)
    _part_with_words(parts, WORDS_OF_THE_PRODUCT_DIGITS_BUT_THE_FIFTH)
    _part_with_words(parts, WORDS_OF_THE_FIFTH_PRODUCT_DIGIT_AND_TEST_D)


def test_the_edge_families_of_the_2026_12_09_cut_fall_in_one_part_each() -> None:
    """The families at the edges of the cut of 2026-12-09, named name by name:
    every one falls in exactly one part, the ``test_co_final_product_1*`` names
    and every ``test_c`` name the cut keeps with unit-1, the ``2*`` products in
    the part of the second digit, the ``3*`` products in the part of the third
    digit and the ``4*`` to ``9*`` and ``r`` products and the ``test_d`` names
    in the parts the cut of 2026-12-12 makes of the last part (the cut of
    2026-12-10); no name of a family is left in no
    part. The names the cut leaves in no part stand in
    LEFT_IN_NO_PART_BY_THE_2026_12_09_CUT, said by name with their reason, and
    stay in no part; that loop heads the test, so a break that gives a name to
    a part fails there and not beside."""
    parts = _parts()
    for relpath in LEFT_IN_NO_PART_BY_THE_2026_12_09_CUT:
        hit = _hits(relpath, parts)
        assert hit == [], \
            (f"{relpath} is to stay in no part (LEFT_IN_NO_PART_BY_THE_2026_12_09_CUT), "
             f"and {hit} takes it: no word of the three parts takes the character behind "
             "test_c, behind test_co or behind test_co_final_product_ in it, as the "
             "comment of the matrix says")
    keep = _part_with_words(parts, WORDS_OF_TEST_C_AND_THE_FIRST_PRODUCT_DIGIT)
    second = _part_with_words(parts, WORDS_OF_THE_SECOND_PRODUCT_DIGIT)
    third = _part_with_words(parts, WORDS_OF_THE_THIRD_PRODUCT_DIGIT)
    last = _part_with_words(parts, WORDS_OF_THE_PRODUCT_DIGITS_BUT_THE_FIFTH)
    fifth = _part_with_words(parts, WORDS_OF_THE_FIFTH_PRODUCT_DIGIT_AND_TEST_D)
    for relpath in (EDGE_OF_TEST_C_NOT_O + EDGE_OF_TEST_CO_WITHOUT_UNDERSCORE
                    + EDGE_OF_TEST_CO_UNDERSCORE_NOT_F + EDGE_OF_THE_PRODUCT_DIGITS):
        hit = _hits(relpath, parts)
        assert len(hit) == 1, \
            f"{relpath} falls in {hit or 'no'} part: the cut leaves no name of the family out"
    for relpath in EDGE_OF_TEST_C_NOT_O + EDGE_OF_TEST_CO_WITHOUT_UNDERSCORE \
            + EDGE_OF_TEST_CO_UNDERSCORE_NOT_F + ("tests/unit/test_co_final_product_102.py",):
        assert _hits(relpath, parts) == [keep], \
            f"{relpath} belongs with the names unit-1 keeps"
    for relpath in ("tests/unit/test_co_final_product_2.py",):
        assert _hits(relpath, parts) == [second], f"{relpath} belongs with the 2* products"
    for relpath in ("tests/unit/test_co_final_product_31.py",):
        assert _hits(relpath, parts) == [third], f"{relpath} belongs with the 3* products"
    for relpath in ("tests/unit/test_co_final_product_round.py",
                    "tests/unit/test_co_final_product_93_round.py"):
        assert _hits(relpath, parts) == [last], \
            f"{relpath} belongs with the last digits but the fifth"
    for relpath in ("tests/unit/test_deltas.py",):
        assert _hits(relpath, parts) == [fifth], \
            f"{relpath} belongs with the fifth digit and the test_d names"


def test_unit_8_is_split_at_the_third_product_digit() -> None:
    """The words of the split of 2026-12-10 (ORCH-2269) stand in the table of
    parts: one part keeps the ``3*`` products, and the ``4*`` to ``9*``
    products and the seed ``r`` with the ``test_d`` names stand, since the cut
    of 2026-12-10 and the cut of 2026-12-12, as the parts of the fifth digit
    and of the digits but the fifth. The words take together exactly what the
    one word of the cut of 2026-12-09 took, each name once: every collected
    file that word took falls in exactly one of the parts, no file it did not
    take falls in the part of the ``3*`` products, and the families at the
    edge of the cut fall in the part their first character names."""
    parts = _parts()
    third = _part_with_words(parts, WORDS_OF_THE_THIRD_PRODUCT_DIGIT)
    last = _part_with_words(parts, WORDS_OF_THE_PRODUCT_DIGITS_BUT_THE_FIFTH)
    fifth = _part_with_words(parts, WORDS_OF_THE_FIFTH_PRODUCT_DIGIT_AND_TEST_D)
    assert third != last and third != fifth and last != fifth, \
        "the cuts of 2026-12-10 and 2026-12-12 make three parts of the one"
    files = _collected()
    took = [relpath for relpath in files
            if fnmatch.fnmatch(relpath, WORD_OF_THE_2026_12_09_LAST_PART)]
    assert took, "the word of the cut of 2026-12-09 took files of the tree"
    for relpath in took:
        hit = _hits(relpath, parts)
        assert hit in ([third], [last], [fifth]), \
            f"{relpath}, a name the word [3-9r]* took, falls in {hit or 'no'} part"
    for relpath in files:
        if _hits(relpath, parts) == [third]:
            assert relpath in took, f"{relpath} is no name the word [3-9r]* took"
    for relpath in EDGE_OF_THE_THIRD_PRODUCT_DIGIT:
        assert _hits(relpath, parts) == [third], f"{relpath} belongs with the 3* products"
    for relpath in EDGE_OF_THE_LAST_PRODUCT_DIGITS_AND_TEST_D:
        if "test_d" in relpath:
            assert _hits(relpath, parts) == [fifth], \
                f"{relpath} belongs with the fifth digit and the test_d names"
        else:
            assert _hits(relpath, parts) == [last], \
                f"{relpath} belongs with the last digits but the fifth"


def test_the_cut_of_2026_12_12_splits_unit_5_and_unit_9() -> None:
    """The words of the split of 2026-12-12 (ORCH-2543) stand in the table of
    parts: unit-5 and unit-9 are each cut in two, the new parts named
    unit-10 and unit-11. The two word lists of each cut part take together
    exactly the files the one word list of the part took, each file once: no
    file the divided words took falls in no part or in both halves, and no
    file they did not take falls in a new part. Each family at the edges of
    the two cuts falls in the part its characters name, and the names the
    cut of unit-5 leaves in no part stand in
    LEFT_IN_NO_PART_BY_THE_2026_12_12_CUT and stay in no part."""
    parts = _parts()
    five = _part_with_words(parts, WORDS_OF_TEST_S_AND_TEST_TEAM_NOT_E_TO_Z)
    ten = _part_with_words(parts, WORDS_OF_TEST_TEAM_E_TO_Z_AND_TEST_U_TO_Z)
    nine = _part_with_words(parts, WORDS_OF_THE_PRODUCT_DIGITS_BUT_THE_FIFTH)
    eleven = _part_with_words(parts, WORDS_OF_THE_FIFTH_PRODUCT_DIGIT_AND_TEST_D)
    assert len({five, ten, nine, eleven}) == 4, "the four parts of the two cuts"
    files = _collected()
    took5 = [relpath for relpath in files
             if fnmatch.fnmatch(relpath, WORD_OF_THE_2026_12_04_UNIT_5_PART)]
    assert took5, "the word of unit-5 took files of the tree"
    for relpath in took5:
        hit = _hits(relpath, parts)
        assert hit in ([five], [ten]), \
            f"{relpath}, a name test_[s-z]*.py took, falls in {hit or 'no'} part"
    for relpath in files:
        if _hits(relpath, parts) in ([five], [ten]):
            assert relpath in took5, f"{relpath} is no name test_[s-z]*.py took"
    took9 = [relpath for relpath in files
             if any(fnmatch.fnmatch(relpath, word)
                    for word in WORDS_OF_THE_LAST_PRODUCT_DIGITS_AND_TEST_D)]
    assert took9, "the words of the last part took files of the tree"
    for relpath in took9:
        hit = _hits(relpath, parts)
        assert hit in ([nine], [eleven]), \
            f"{relpath}, a name the last part took, falls in {hit or 'no'} part"
    for relpath in files:
        if _hits(relpath, parts) in ([nine], [eleven]):
            assert relpath in took9, f"{relpath} is no name the last part took"
    for relpath in LEFT_IN_NO_PART_BY_THE_2026_12_12_CUT:
        hit = _hits(relpath, parts)
        assert hit == [], \
            (f"{relpath} is to stay in no part "
             f"(LEFT_IN_NO_PART_BY_THE_2026_12_12_CUT), and {hit} takes it: "
             "no character stands behind test_team_ in test_team.py, and behind "
             "test_t a character other than e, or behind test_te other than am_ "
             "and one more character, as the comment of the matrix says")
    for relpath in EDGE_OF_TEST_TEAM_NOT_E_TO_Z:
        assert _hits(relpath, parts) == [five], f"{relpath} belongs with test_team_[!e-z]*"
    for relpath in EDGE_OF_TEST_TEAM_E_TO_Z:
        assert _hits(relpath, parts) == [ten], f"{relpath} belongs with test_team_[e-z]*"
    for relpath in EDGE_OF_THE_PRODUCT_DIGITS_BUT_THE_FIFTH:
        assert _hits(relpath, parts) == [nine], \
            f"{relpath} belongs with the product digits but the fifth"
    for relpath in EDGE_OF_THE_FIFTH_PRODUCT_DIGIT_AND_TEST_D:
        assert _hits(relpath, parts) == [eleven], \
            f"{relpath} belongs with the fifth digit and the test_d names"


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
