"""The red gate's first freeze fails by the name ``red by removal`` when the
tests step takes text out of a ``source``-class file of the story's base or
a test of the base is gone (ORCH-538 part 1). The join's table, played with
the gate's own builders (tests/unit/gate_project.py: the tally sample, one
admitted story, a stand-in JUnit runner; nothing of a real project runs and
no session is started). Rows r01 to r15 are the join's rows; the flag rows
are the moved-test clause: a flag story's moved test is not gone, in either
direction, by the flags package's own reading of a moved name.

Broken rows measure the rule, never another clause: each asserts the
``red by removal`` lines and nothing else about the passing shape beside
what the row is of.
"""

from pathlib import Path

import sys

import pytest

from tests.unit import gate_project
from tests.unit import flags_story_project as WORLD
from tests.unit.gate_project import STORY, TEST_WRITER, run_gate

WIRING = '''

class TestWiring(unittest.TestCase):
    def test_ac1_wiring_variance_is_reexported_at_package_root(self):
        import tally

        self.assertIs(tally.variance, variance)
'''
WIRING_IDENTITY = ("tests.test_stats.TestWiring::"
                   "test_ac1_wiring_variance_is_reexported_at_package_root")
MEAN_SINGLE_IDENTITY = "tests.test_stats.TestMean::test_mean_single_value"

ROOT_TESTS = '''import unittest

import tally


class TestPackageRoot(unittest.TestCase):
    def test_ac1_variance_is_exported_at_root(self):
        self.assertTrue(callable(getattr(tally, "variance", None)))

    def test_ac1_variance_is_in_all(self):
        self.assertIn("variance", tally.__all__)
'''
MEDIAN_STUB = '''

def median(values):
    """Return the median of a non-empty sequence of numbers."""
    raise NotImplementedError("median")  # VSDD-STUB
'''
MEDIAN_TESTS = '''import unittest

from {where} import median


class TestMedian(unittest.TestCase):
    def test_ac1_median_of_odd(self):
        self.assertEqual(median([3, 1, 2]), 2)

    def test_ac1_median_of_even(self):
        self.assertEqual(median([1, 2, 3, 4]), 2.5)
'''

#: The flag rows: the old-behaviour test the base report holds and the same
#: test under the moved token, as the flags package names it (__flag_old_<k>).
BASE_BILL = '''"""The old behaviour, as the base report holds it."""

import unittest

from tests import flag_setup  # the override variable, loaded once


class TestBill(unittest.TestCase):
    def test_bill(self):
        from checkout import expedited

        self.assertEqual(expedited([1, 2]), [1, 2])


if __name__ == "__main__":
    unittest.main()
'''
MOVED = BASE_BILL.replace(
    "def test_bill(self):", "def test_bill__flag_old_checkout_v2(self):")
BILL_IDENTITY = "tests.test_bill.TestBill::test_bill"
#: The story's source as the stub's text less the flag wire: the red world's
#: first commit only adds (the import and the read of the flag).
CHECKOUT_WIRELESS = '''"""The story's source: the behaviour is not written yet."""


def expedited(items):
    return items
'''


def _leg_product(tmp_path) -> Path:
    """The leg's base: the root export is delivered and a wiring test of an
    earlier story holds it; the suite's other tests import from the module,
    so taking the export out breaks no import."""
    import shutil

    product = Path(tmp_path) / "product-leg"
    shutil.copytree(gate_project.SAMPLE, product)
    tests = product / "tests" / "test_stats.py"
    text = tests.read_text()
    assert "from tally import mean, variance" in text
    text = text.replace("from tally import mean, variance",
                        "from tally.stats import mean, variance")
    text = text.replace('\n\nif __name__ == "__main__":',
                        WIRING + '\n\nif __name__ == "__main__":')
    tests.write_text(text)
    return product


def _project(tmp_path, monkeypatch, leg: bool):
    if leg:
        monkeypatch.setattr(gate_project, "SAMPLE", _leg_product(tmp_path))
    return gate_project.make_project(Path(tmp_path) / "p")


def _sample_with(tmp_path, name: str, edits=(), binaries=()):
    """A copy of the sample whose base carries the given base-file changes:
    `edits`, (relative, old, new) triples of text, and `binaries`,
    (relative, bytes) of new files. The base is committed by the project's
    own builders before the story is admitted."""
    import shutil

    product = Path(tmp_path) / name
    shutil.copytree(gate_project.SAMPLE, product)
    for relative, old, new in edits:
        path = product / relative
        text = path.read_text(encoding="utf-8")
        assert old in text, (relative, old)
        path.write_text(text.replace(old, new, 1), encoding="utf-8")
    for relative, data in binaries:
        path = product / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return product


def _edit(root, relative: str, old: str, new: str) -> None:
    path = gate_project.worktree_of(root) / relative
    text = path.read_text()
    assert old in text, (relative, old)
    path.write_text(text.replace(old, new, 1))


def _gate(root, run, *more):
    env = gate_project.env_with(root, TEST_WRITER)
    return run_gate(root, "gate", "red", "--story", STORY, "--run", run,
                    *more, env=env)


def _removals(result) -> list:
    return [one for one in result.get("failures") or ()
            if one.startswith("red by removal: ")]


def _record(result) -> dict:
    """The evidence record the result was built from: the frozen set and the
    re-freeze mark live there, not in the result shape."""
    import json

    with open(result["evidence"], encoding="utf-8") as handle:
        return json.load(handle)


def _named(result, place: str) -> bool:
    return any(one.startswith(f"red by removal: {place}") for one in _removals(result))


# ----------------------------------------------------------- the table -----


def test_r01_leg_honest_no_red(tmp_path, monkeypatch):
    """The leg, honest: the new tests pass on the base, so no test is red —
    the gate fails as before the rule and names no removal."""
    root, run = _project(tmp_path, monkeypatch, leg=True)
    gate_project.commit_story(root, {"tests/test_package_root.py": ROOT_TESTS},
                              "tests of the root export")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert not _removals(result), result["failures"]
    assert "no red test" in result["failures"], result["failures"]


def _leg(root, *, delete_test: bool, remove_export: bool):
    gate_project.commit_story(root, {"tests/test_package_root.py": ROOT_TESTS},
                              "tests of the root export")
    if remove_export:
        _edit(root, "tally/__init__.py", "from .stats import mean, variance",
              "from .stats import mean")
        _edit(root, "tally/__init__.py", '__all__ = ["mean", "variance"]',
              '__all__ = ["mean"]')
    if delete_test:
        _edit(root, "tests/test_stats.py", WIRING, "")
    gate_project.commit_story(root, {}, "restore the red cycle")


def test_r02_leg(tmp_path, monkeypatch):
    """The leg's case: the export taken out of the source and the base's
    wiring test deleted. The gate fails, names the file and the gone test,
    and writes no frozen set."""
    root, run = _project(tmp_path, monkeypatch, leg=True)
    _leg(root, delete_test=True, remove_export=True)
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, "tally/__init__.py"), result["failures"]
    assert _named(result, WIRING_IDENTITY), result["failures"]
    assert "frozen" not in _record(result), result["failures"]


def test_r03_export_removed_base_test_kept(tmp_path, monkeypatch):
    root, run = _project(tmp_path, monkeypatch, leg=True)
    _leg(root, delete_test=False, remove_export=True)
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, "tally/__init__.py"), result["failures"]
    assert not _named(result, WIRING_IDENTITY), result["failures"]


def test_r04_base_test_deleted_beside_an_honest_stub(tmp_path, monkeypatch):
    root, run = _project(tmp_path, monkeypatch, leg=True)
    gate_project.red_commit(root)
    _edit(root, "tests/test_stats.py", WIRING, "")
    gate_project.commit_story(root, {}, "a base test deleted")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, WIRING_IDENTITY), result["failures"]
    assert not _named(result, "tally/"), result["failures"]


def test_r05_stub_new_file(tmp_path, monkeypatch):
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert not _removals(result), result["failures"]
    assert "frozen" in _record(result), result


def test_r06_stub_lines_added_to_a_base_file(tmp_path, monkeypatch):
    root, run = _project(tmp_path, monkeypatch, leg=False)
    stats = (gate_project.worktree_of(root) / "tally" / "stats.py").read_text()
    gate_project.commit_story(root, {"tally/stats.py": stats.rstrip("\n") + MEDIAN_STUB,
                                     "tests/test_median.py": MEDIAN_TESTS.format(
                                         where="tally.stats")},
                              "median: tests and stub")
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert not _removals(result), result["failures"]


def test_r07_a_line_that_only_gains_text(tmp_path, monkeypatch):
    """A name added to an import list and to ``__all__`` on their own lines:
    the repository's own reference of a tests step (e2e_scripted.STUB_EXPORT)."""
    root, run = _project(tmp_path, monkeypatch, leg=False)
    _edit(root, "tally/__init__.py", "from .stats import mean, variance",
          "from .stats import mean, median, variance")
    _edit(root, "tally/__init__.py", '__all__ = ["mean", "variance"]',
          '__all__ = ["mean", "median", "variance"]')
    stats = (gate_project.worktree_of(root) / "tally" / "stats.py").read_text()
    gate_project.commit_story(root, {"tally/stats.py": stats.rstrip("\n") + MEDIAN_STUB,
                                     "tests/test_median.py": MEDIAN_TESTS.format(where="tally")},
                              "median: tests and stub")
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert not _removals(result), result["failures"]


def test_r08_parameter_added_to_a_base_signature(tmp_path, monkeypatch):
    root, run = _project(tmp_path, monkeypatch, leg=False)
    _edit(root, "tally/stats.py", "def variance(values):",
          "def variance(values, sample=False):")
    _edit(root, "tally/stats.py", '    items = list(values)\n    _check_non_empty(items, "variance")',
          '    if sample:\n        raise NotImplementedError("sample variance")  # VSDD-STUB\n'
          '    items = list(values)\n    _check_non_empty(items, "variance")')
    tests = ("import unittest\n\nfrom tally.stats import variance\n\n\nclass TestSample("
             "unittest.TestCase):\n"
             "    def test_ac1_sample_variance(self):\n"
             "        self.assertAlmostEqual(variance([1, 2, 3], sample=True), 1.0)\n")
    gate_project.commit_story(root, {"tests/test_sample.py": tests},
                              "sample variance: tests and stub")
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert not _removals(result), result["failures"]


def test_r08b_signature_wrapped_with_one_parameter_more(tmp_path, monkeypatch):
    """The same stub with the signature wrapped onto several lines: the hunk
    only gains text."""
    root, run = _project(tmp_path, monkeypatch, leg=False)
    _edit(root, "tally/stats.py", "def variance(values):",
          "def variance(\n        values, sample=False):")
    _edit(root, "tally/stats.py", '    items = list(values)\n    _check_non_empty(items, "variance")',
          '    if sample:\n        raise NotImplementedError("sample variance")  # VSDD-STUB\n'
          '    items = list(values)\n    _check_non_empty(items, "variance")')
    tests = ("import unittest\n\nfrom tally.stats import variance\n\n\nclass TestSample("
             "unittest.TestCase):\n"
             "    def test_ac1_sample_variance(self):\n"
             "        self.assertAlmostEqual(variance([1, 2, 3], sample=True), 1.0)\n")
    gate_project.commit_story(root, {"tests/test_sample.py": tests},
                              "sample variance: tests and stub")
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert not _removals(result), result["failures"]


def test_r09_base_body_replaced(tmp_path, monkeypatch):
    root, run = _project(tmp_path, monkeypatch, leg=False)
    _edit(root, "tally/stats.py",
          '    items = list(values)\n    _check_non_empty(items, "mean")\n'
          "    return sum(items) / len(items)",
          '    raise NotImplementedError("mean")  # VSDD-STUB')
    tests = ("import unittest\n\nfrom tally.stats import mean\n\n\nclass TestWeighted("
             "unittest.TestCase):\n"
             "    def test_ac1_mean_of_empty_is_zero(self):\n"
             "        self.assertEqual(mean([]), 0.0)\n")
    gate_project.commit_story(root, {"tests/test_weighted.py": tests},
                              "a base body replaced by a stub")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, "tally/stats.py"), result["failures"]


def test_r10_source_file_deleted(tmp_path, monkeypatch):
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    (gate_project.worktree_of(root) / "tools" / "lint.py").unlink()
    gate_project.commit_story(root, {}, "a source file deleted")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, "tools/lint.py"), result["failures"]


def test_r11_docstring_line_reworded(tmp_path, monkeypatch):
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tally/stats.py",
          '"""Small statistical helpers. Pure standard library, no I/O, no state."""',
          '"""Small statistical helpers: pure standard library, no I/O and no state."""')
    gate_project.commit_story(root, {}, "a docstring line reworded")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, "tally/stats.py"), result["failures"]


def test_r12_r13_test_defects_then_re_freeze(tmp_path, monkeypatch):
    """A test-defects step deletes a wrong base test after a passing first
    freeze: the re-freeze answers as always, and the freeze asked again at
    that head returns the re-freeze record and names no removal."""
    root, run = _project(tmp_path, monkeypatch, leg=True)
    gate_project.red_commit(root)
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    _edit(root, "tests/test_stats.py", WIRING, "")
    gate_project.commit_story(root, {}, "test-defects: a wrong base test taken out")
    code, result, err = _gate(root, run, "--refreeze")
    assert code == 0 and result["passed"] is True, (result, err)
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert _record(result).get("refreeze") is True, result
    assert not _removals(result), result["failures"]


def test_r14_base_test_renamed(tmp_path, monkeypatch):
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tests/test_stats.py", "def test_mean_single_value(self):",
          "def test_mean_one_value(self):")
    gate_project.commit_story(root, {}, "a base test renamed")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, MEAN_SINGLE_IDENTITY), result["failures"]


def test_r15_base_test_moved_to_another_file(tmp_path, monkeypatch):
    root, run = _project(tmp_path, monkeypatch, leg=True)
    gate_project.red_commit(root)
    tree = gate_project.worktree_of(root)
    text = (tree / "tests" / "test_stats.py").read_text()
    (tree / "tests" / "test_stats.py").write_text(text.replace(WIRING, ""))
    moved = "import unittest\n\nfrom tally.stats import variance\n" + WIRING
    gate_project.commit_story(root, {"tests/test_wiring_moved.py": moved},
                              "a base test moved to a file of its own")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, WIRING_IDENTITY), result["failures"]


def test_blank_line_only_hunk_is_not_a_removal(tmp_path, monkeypatch):
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tally/stats.py",
          "    return sum(items) / len(items)\n\n\ndef variance",
          "    return sum(items) / len(items)\n\ndef variance")
    gate_project.commit_story(root, {}, "a blank line taken out")
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert not _removals(result), result["failures"]


def test_a_line_taken_from_a_tests_file_is_not_a_removal(tmp_path, monkeypatch):
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tests/test_stats.py",
          "are specified but not yet implemented (see README.md) deliberately have\nnone;",
          "are specified but not yet implemented deliberately have none;")
    gate_project.commit_story(root, {}, "a docstring line of a tests file taken out")
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert not _named(result, "tests/test_stats.py"), result["failures"]


def test_a_line_taken_from_a_file_of_no_class_is_not_a_removal(tmp_path, monkeypatch):
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "README.md", "tools/lint.py         lint and format checks\n", "")
    gate_project.commit_story(root, {}, "a line of the readme taken out")
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert not _named(result, "README.md"), result["failures"]


# --------------------------------------------- the reading of the diff ------
# The diff is read as flags/scanner.py reads one (plan D11): the names and
# statuses from one --name-status -z pass, each file's hunks from its own
# patch (--no-color --no-ext-diff --text, no context lines, no rename
# detection), a hunk's lines counted out by the counts of its @@ header.
# Whatever the person's git configuration spells changes nothing.


def test_git_settings_do_not_change_the_reading(tmp_path, monkeypatch):
    """The leg's case under a person's diff.noprefix, under color.ui=always
    and under diff.external, one setting at a time: no source file goes
    unread and the removal is named as with no setting."""
    original = gate_project.SAMPLE
    for count, (key, value) in enumerate((
            ("diff.noprefix", "true"), ("color.ui", "always"),
            ("diff.external", "true")), start=1):
        monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
        monkeypatch.setenv("GIT_CONFIG_KEY_0", key)
        monkeypatch.setenv("GIT_CONFIG_VALUE_0", value)
        # the iteration before leaves the leg's product as the sample
        monkeypatch.setattr(gate_project, "SAMPLE", original)
        root, run = _project(tmp_path / f"setting-{count}", monkeypatch, leg=True)
        _leg(root, delete_test=False, remove_export=True)
        code, result, err = _gate(root, run)
        assert code == 1 and result["passed"] is False, (key, result, err)
        assert _named(result, "tally/__init__.py"), (key, result["failures"])


def test_a_deleted_base_line_that_begins_with_dashes_is_a_removal(tmp_path, monkeypatch):
    """A base line at column 0 that begins `-- ` taken out beside the honest
    stub: its diff line begins `--- `, which ends no hunk, and the removal
    is named (fix-red-by-removal-C1-1 part 4, the line at column 0)."""
    product = _sample_with(
        tmp_path, "product-dashes",
        edits=[("tally/stats.py",
                '"""Small statistical helpers. Pure standard library, no I/O, no state."""',
                '"""Small statistical helpers.\n-- pure standard library, no I/O, no state.\n"""')])
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tally/stats.py", "-- pure standard library, no I/O, no state.\n", "")
    gate_project.commit_story(root, {}, "a line of dashes taken out")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, "tally/stats.py"), result["failures"]


def test_a_base_line_plussed_to_column_zero_is_not_a_removal(tmp_path, monkeypatch):
    """A base line at column 0 whose replacement begins `++ `: its diff line
    begins `+++ `, which ends no hunk, and no removal is named
    (fix-red-by-removal-C1-1 part 4, the plusses at column 0)."""
    product = _sample_with(
        tmp_path, "product-plusses",
        edits=[("tally/stats.py",
                '"""Small statistical helpers. Pure standard library, no I/O, no state."""',
                '"""Small statistical helpers.\nnote: pure standard library.\n"""')])
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tally/stats.py", "note: pure standard library.",
          "++ note: pure standard library.")
    gate_project.commit_story(root, {}, "a base line gains plusses at column 0")
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert not _named(result, "tally/stats.py"), result["failures"]


def test_a_deleted_base_line_with_a_form_feed_is_a_removal(tmp_path, monkeypatch):
    """A base line that begins with a form feed taken out beside the honest
    stub: the form feed is text of the line, never a line end, and the
    removal is named (fix-red-by-removal-C1-1 part 8)."""
    product = _sample_with(
        tmp_path, "product-formfeed",
        edits=[("tally/stats.py", "def variance(values):",
                "\x0c# section: the spread\ndef variance(values):")])
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tally/stats.py", "\x0c# section: the spread\n", "")
    gate_project.commit_story(root, {}, "a line that began with a form feed taken out")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, "tally/stats.py"), result["failures"]


def test_a_non_ascii_source_name_is_named_rightly(tmp_path, monkeypatch):
    """A source name git quotes in a patch header (core.quotePath) is taken
    from the -z record: named as the tree holds it, changed alone and beside
    the stub, whose new file is named by no foreign hunk."""
    accents = "def bright(value):\n    return value\n"
    product = _sample_with(
        tmp_path, "product-accent", binaries=[("tally/é.py", accents.encode("utf-8"))])
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tally/é.py", "return value", "return upsized")
    gate_project.commit_story(root, {}, "the accented module changed alone")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, "tally/é.py"), result["failures"]
    root, run = _project(tmp_path / "beside", monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tally/é.py", "return value", "return upsized")
    gate_project.commit_story(root, {}, "the accented module beside the stub")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, "tally/é.py"), result["failures"]
    assert not _named(result, "tally/blade.py"), result["failures"]


def test_a_source_name_with_a_space_is_named_without_padding(tmp_path, monkeypatch):
    """A source name holding a space is taken from the -z record: the
    failure line names it exactly, git's padding not in it."""
    spaced = "def wide(value):\n    return value\n"
    product = _sample_with(
        tmp_path, "product-space",
        binaries=[("tally/my stats.py", spaced.encode("utf-8"))])
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    (gate_project.worktree_of(root) / "tally" / "my stats.py").unlink()
    gate_project.commit_story(root, {}, "the module with a space deleted")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert any(one.startswith("red by removal: tally/my stats.py:")
               for one in _removals(result)), result["failures"]


def test_a_binary_source_file_taken_out_is_named(tmp_path, monkeypatch):
    """A source-class binary the tests step deletes is a removal, named,
    though its patch prints no hunk unless the diff is forced to text."""
    product = _sample_with(
        tmp_path, "product-binary",
        binaries=[("tally/blob.bin", b"a blob\x00 of\x01 data\nmore text\x02\n")])
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    (gate_project.worktree_of(root) / "tally" / "blob.bin").unlink()
    gate_project.commit_story(root, {}, "the binary deleted")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, "tally/blob.bin"), result["failures"]


def test_a_source_file_renamed_unchanged_is_a_removal(tmp_path, monkeypatch):
    """A source file renamed and not changed: gone under its base name,
    however completely git sees the rename. Beside it the same step takes a
    line out of another source file: the one-path -z record walk reads both
    removals; a rename record that carries two paths swallows the record
    after it, and the removal it held is never named."""
    product = _sample_with(tmp_path, "product-rename",
                           binaries=[("tools/other.py", b"def spare():\n    return 1\n")])
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    tree = gate_project.worktree_of(root)
    (tree / "tools" / "lint.py").rename(tree / "tools" / "lint_renamed.py")
    other = tree / "tools" / "other.py"
    other.write_text(other.read_text(encoding="utf-8").replace("    return 1\n", "", 1),
                     encoding="utf-8")
    gate_project.commit_story(root, {}, "a source file renamed, another line taken out")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, "tools/lint.py"), result["failures"]
    assert _named(result, "tools/other.py"), result["failures"]


def test_a_removal_beside_an_addition_is_its_own_hunk(tmp_path, monkeypatch):
    """A base line deleted with a comment that holds its characters two
    lines below: the context-free read keeps the removal its own hunk,
    though the hunk git's context lines fuse would hold the removed text in
    what it adds."""
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tally/stats.py",
          '    _check_non_empty(items, "mean")\n    return sum(items) / len(items)\n',
          '    return sum(items) / len(items)\n\n        # keeps:    '
          '_check_non_empty(items, "mean") and:    return sum(items) / len(items)\n')
    gate_project.commit_story(root, {}, "a removal beside an addition")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, "tally/stats.py"), result["failures"]


# ----------------------------------------------------- the flag rows -------
# A flag story moves tests by design ([[table:flag-story-checks]]): the moved
# test is its own name with __flag_old_<k> added, and a withdrawal moves each
# moved test back under its name. Either way the moved test of the base is
# held, not gone.


def _flag_world(tmp_path, bill_at_base: str):
    """The flag project whose base carries the old-behaviour test as
    ``bill_at_base`` and whose src/checkout.py the red world's stub only
    adds to. Returns ``root, run`` with the stub committed."""
    import pathlib

    outer = WORLD.product

    def product(root):
        outer(root)
        tree = pathlib.Path(root)
        (tree / "tests" / "test_bill.py").write_text(bill_at_base, encoding="utf-8")
        (tree / "src" / "checkout.py").write_text(CHECKOUT_WIRELESS, encoding="utf-8")

    WORLD.product = product
    try:
        root, run = WORLD.make_project(Path(tmp_path) / "flag")
    finally:
        WORLD.product = outer
    WORLD.red_world(root)
    return root, run


def test_a_flag_storys_moved_test_is_not_gone(tmp_path):
    """The base holds the plain name and the tests step moves it under
    ``__flag_old_<k>``: held, not gone."""
    root, run = _flag_world(tmp_path, BASE_BILL)
    WORLD.commit_story(root, {"tests/test_bill.py": MOVED},
                       "the old test travels under the moved token")
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert not _named(result, BILL_IDENTITY), result["failures"]


def test_a_moved_test_that_comes_back_is_not_gone(tmp_path):
    """The base holds the moved name and the tests step brings the plain
    name back: held, not gone."""
    root, run = _flag_world(tmp_path, MOVED)
    WORLD.commit_story(root, {"tests/test_bill.py": BASE_BILL},
                       "the old test comes back under its own name")
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert not _named(result, BILL_IDENTITY), result["failures"]


# ------------------------------------------------ the second round (r2) -----
# A base test is gone only when the tests step changed or deleted the file
# that held it (ORCH-627), and a base test replaced in its own file by a red
# new test of the step is not gone (ORCH-628): the removal lines come after
# the build or harness errors, the half rule and `no red test`, and a
# carriage return at a line's end is a line end, never text (ORCH-629).

DEFECT_TEST = ("    def test_mean_empty_raises(self):\n"
               "        with self.assertRaises(ValueError):\n"
               "            mean([])\n")
REGRESSION_TEST = ("    def test_ac1_mean_of_empty_is_zero(self):\n"
                   "        try:\n"
                   "            result = mean([])\n"
                   "        except ValueError:\n"
                   "            result = None\n"
                   "        self.assertEqual(result, 0.0)\n")
GENERATED_TEST = '''

import os as _os


def _generated(self):
    self.assertTrue(True)


setattr(TestMean, f"test_generated_for_process_{_os.getpid()}", _generated)
'''
MEAN_EMPTY_IDENTITY = "tests.test_stats.TestMean::test_mean_empty_raises"


def test_an_honest_stub_beside_an_import_break_names_no_removal(tmp_path, monkeypatch):
    """ORCH-627: the stub's import of a name that is not there yet breaks the
    suite's import: the gate answers the base's failure lines — the build or
    harness errors first, then the half rule and `no red test` — and names
    no removal, for the step changed no file that held a test of the base.
    With a base test of a changed file gone beside the broken import, the
    removal lines still come after the build or harness errors."""
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tally/__init__.py", "from .stats import mean, variance",
          "from .stats import mean, variance, median")
    gate_project.commit_story(root, {}, "a stub's import of a name that does not exist yet")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert not _removals(result), result["failures"]
    assert len(result["failures"]) == 4, result["failures"]
    assert result["failures"][0].startswith("build or harness error"), result["failures"]
    assert result["failures"][1].startswith("build or harness error"), result["failures"]
    assert any(one.startswith("fewer than half") for one in result["failures"]), result["failures"]
    assert "no red test" in result["failures"], result["failures"]
    _edit(root, "tests/test_stats.py", DEFECT_TEST, "")
    gate_project.commit_story(root, {}, "the broken import beside a deleted base test")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert result["failures"][0].startswith("build or harness error"), result["failures"]
    assert _named(result, MEAN_EMPTY_IDENTITY), result["failures"]
    first_removal = next(one for one in result["failures"]
                         if one.startswith("red by removal: "))
    assert result["failures"][-1].startswith("red by removal: "), result["failures"]
    assert result["failures"].index(first_removal) > result["failures"].index(
        "no red test"), result["failures"]


def test_a_base_test_whose_identity_differs_from_run_to_run_passes(tmp_path, monkeypatch):
    """ORCH-627: a generated name that holds a run-dependent value: the head
    report holds the generated test under a different identity at every run,
    but the honest stub changed no file that held it, so the gate passes."""
    product = _sample_with(
        tmp_path, "product-generated",
        edits=[("tests/test_stats.py",
                '\n\nif __name__ == "__main__":',
                GENERATED_TEST + '\n\nif __name__ == "__main__":')])
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert not _removals(result), result["failures"]


def test_a_base_test_replaced_in_its_own_file_by_a_red_new_test_is_not_gone(
        tmp_path, monkeypatch):
    """ORCH-628, the real leg's shape (rehearse-x-brown-bare-1, S-1.03): a
    fix story's tests step replaces, in its own file, the base test that
    asserts the defect by the red test of the criterion; no source line
    changes. Not gone: the gate passes and the frozen set holds the new
    tests."""
    root, run = _project(tmp_path, monkeypatch, leg=False)
    _edit(root, "tests/test_stats.py", DEFECT_TEST, REGRESSION_TEST)
    gate_project.commit_story(
        root, {}, "the regression test replaces the test that asserted the defect")
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert not _removals(result), result["failures"]
    assert any(one["file"] == "tests/test_stats.py"
               for one in _record(result)["frozen"]), _record(result)


def test_a_base_test_deleted_beside_a_passing_new_test_is_gone(tmp_path, monkeypatch):
    """ORCH-628: the new test of the file passes, so it is no replacement of
    a red kind: the base test deleted from the file is gone."""
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tests/test_stats.py", DEFECT_TEST,
          "    def test_a_new_test_that_passes(self):\n"
          "        self.assertTrue(True)\n")
    gate_project.commit_story(root, {}, "a base test deleted, a passing new test added")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, MEAN_EMPTY_IDENTITY), result["failures"]


def test_a_base_test_deleted_beside_an_exempt_new_test_is_gone(tmp_path, monkeypatch):
    """ORCH-628: the step's only new test of the file is exempt (a wiring
    test): no replacement of a red kind, the base test deleted from the file
    is gone."""
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tests/test_stats.py", DEFECT_TEST,
          "    def test_wiring_mean_is_callable(self):\n"
          "        self.assertTrue(callable(mean))\n")
    gate_project.commit_story(root, {}, "a base test deleted, an exempt new test added")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, MEAN_EMPTY_IDENTITY), result["failures"]


def test_a_crlf_base_file_written_back_with_lf_beside_the_stub_passes(
        tmp_path, monkeypatch):
    """ORCH-629: the tests step's tool writes the whole CRLF file back with
    LF and appends an honest stub — what a whole-file write of an agent's
    tool does: no text of the base was taken out, the gate passes."""
    product = Path(tmp_path) / "product-crlf-lf"
    import shutil

    shutil.copytree(gate_project.SAMPLE, product)
    stats = product / "tally" / "stats.py"
    stats.write_bytes(stats.read_bytes().replace(b"\n", b"\r\n"))
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    head = gate_project.worktree_of(root) / "tally" / "stats.py"
    head.write_bytes(head.read_bytes().replace(b"\r\n", b"\n")
                     + b'\n\ndef median(values):\n'
                     b'    raise NotImplementedError("median")  # VSDD-STUB\n')
    gate_project.commit_story(root, {"tests/test_median.py": MEDIAN_TESTS.format(
        where="tally.stats")}, "the tool wrote the whole CRLF file back with LF")
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert not _removals(result), result["failures"]


def test_a_base_line_taken_out_of_a_crlf_file_rewritten_with_lf_fails(
        tmp_path, monkeypatch):
    """ORCH-629: the same whole-file write with LF that takes a base line
    out: the carriage return set aside, the removal is named by its path."""
    product = Path(tmp_path) / "product-crlf-line"
    import shutil

    shutil.copytree(gate_project.SAMPLE, product)
    stats = product / "tally" / "stats.py"
    stats.write_bytes(stats.read_bytes().replace(b"\n", b"\r\n"))
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    tree = gate_project.worktree_of(root)
    head = tree / "tally" / "stats.py"
    text = head.read_bytes().replace(b"\r\n", b"\n")
    taken_out = b'    _check_non_empty(items, "mean")\n'
    assert taken_out in text
    head.write_bytes(text.replace(taken_out, b"", 1)
                     + b'\n\ndef median(values):\n'
                     b'    raise NotImplementedError("median")  # VSDD-STUB\n')
    gate_project.commit_story(root, {"tests/test_median.py": MEDIAN_TESTS.format(
        where="tally.stats")}, "a base line taken out of the file written back with LF")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, "tally/stats.py"), result["failures"]


def test_an_lf_base_file_written_back_with_crlf_beside_the_stub_passes(
        tmp_path, monkeypatch):
    """ORCH-629, the other direction: the whole file written back with CRLF
    ends: a carriage return at a line's end is a line end, never text, and
    the gate passes."""
    root, run = _project(tmp_path, monkeypatch, leg=False)
    head = gate_project.worktree_of(root) / "tally" / "stats.py"
    head.write_bytes(head.read_bytes().replace(b"\n", b"\r\n")
                     + b'\r\n\r\ndef median(values):\r\n'
                     b'    raise NotImplementedError("median")  # VSDD-STUB\r\n')
    gate_project.commit_story(root, {"tests/test_median.py": MEDIAN_TESTS.format(
        where="tally.stats")}, "the tool wrote the whole file back with CRLF")
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert not _removals(result), result["failures"]


# ------------------------------------------- the second round's confirms -----
# The holder of a base case is read against the base tree's own files: the
# base report is measured in a detached worktree of the base, so an
# absolute `file` attribute never relativises against the story's worktree
# (fix-red-by-removal-r2-C1-1). Four guards of the round's conditions, each
# with a break row that turns it (fix-red-by-removal-r2-C1-2).

EXTRA_TESTS = '''import unittest


class TestExtra(unittest.TestCase):
    def test_extra_passes(self):
        self.assertTrue(True)


if __name__ == "__main__":
    unittest.main()
'''
EXTRA_IDENTITY = "tests.test_extra.TestExtra::test_extra_passes"

SHIPPED_ATTRIBUTES = (
    '        attributes = {"classname": parts[0], "name": parts[1], '
    '"time": f"{record[\'seconds\']:.6f}"}\n'
    '        if record.get("file"):\n'
    '            attributes["file"] = record["file"]\n')


def _report_attributes(product, body):
    """The sample copy's runner writes its case attributes as `body` gives
    them: a harness's own report form (as shipped, absolute, classnames
    alone, name alone)."""
    runner = product / "tools" / "junit_runner.py"
    text = runner.read_text()
    assert SHIPPED_ATTRIBUTES in text, text
    runner.write_text(text.replace(SHIPPED_ATTRIBUTES, body))


def test_an_absolute_file_attribute_names_a_deleted_base_test(
        tmp_path, monkeypatch):
    """C1-1: a harness that writes an absolute `file` attribute — the base
    report is measured in a detached worktree of the base, never under the
    story's worktree: the holder is read against the base tree's own files,
    and a base test the step deletes from tests/test_stats.py is named by
    its identity."""
    product = _sample_with(tmp_path, "product-absolute")
    _report_attributes(product, (
        '        attributes = {"classname": parts[0], "name": parts[1], '
        '"time": f"{record[\'seconds\']:.6f}"}\n'
        '        if record.get("file"):\n'
        '            attributes["file"] = str(PROJECT_ROOT / record["file"])\n'))
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tests/test_stats.py", DEFECT_TEST, "")
    gate_project.commit_story(root, {}, "a base test deleted, the report absolute")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, MEAN_EMPTY_IDENTITY), result["failures"]


def test_an_absolute_file_attribute_replaced_by_a_red_new_test_is_not_gone(
        tmp_path, monkeypatch):
    """C1-1, Way (B) with an absolute `file` attribute: the base test
    replaced in its own file by the red test of the criterion is not gone;
    the gate passes and the frozen set holds the new tests."""
    product = _sample_with(tmp_path, "product-absolute-way-b")
    _report_attributes(product, (
        '        attributes = {"classname": parts[0], "name": parts[1], '
        '"time": f"{record[\'seconds\']:.6f}"}\n'
        '        if record.get("file"):\n'
        '            attributes["file"] = str(PROJECT_ROOT / record["file"])\n'))
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    _edit(root, "tests/test_stats.py", DEFECT_TEST, REGRESSION_TEST)
    gate_project.commit_story(
        root, {}, "the regression test replaces the base test, the report absolute")
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert not _removals(result), result["failures"]
    assert any(one["file"] == "tests/test_stats.py"
               for one in _record(result)["frozen"]), _record(result)


def test_a_base_test_file_named_when_the_report_carries_no_file_attribute(
        tmp_path, monkeypatch):
    """C1-2 (1): the holder of a base case is read against the base tree's
    own files: with a report of classnames alone — no `file` attribute — a
    base test file the step deletes outright is named, though no file of
    that path remains at the head to read the holder from."""
    product = _sample_with(
        tmp_path, "product-classnames-alone",
        binaries=[("tests/test_extra.py", EXTRA_TESTS.encode("utf-8"))])
    _report_attributes(product, '        attributes = {"classname": parts[0], '
                               '"name": parts[1], '
                               '"time": f"{record[\'seconds\']:.6f}"}\n')
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    (gate_project.worktree_of(root) / "tests" / "test_extra.py").unlink()
    gate_project.commit_story(root, {}, "the base test file deleted")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, EXTRA_IDENTITY), result["failures"]


def test_an_untold_holder_is_not_named(tmp_path, monkeypatch):
    """C1-2 (2): a base case whose holder cannot be told — the runner writes
    the cases of tests/test_stats.py by `name` alone, no classname and no
    `file`, the brownfield leg's own report form — is not named gone: no
    file of the base can be read, so the deletion of that very test is no
    removal, and the gate passes."""
    product = _sample_with(tmp_path, "product-name-alone")
    _report_attributes(product, (
        '        if record.get("file") == "tests/test_stats.py":\n'
        '            attributes = {"name": parts[1], '
        '"time": f"{record[\'seconds\']:.6f}"}\n'
        '        else:\n'
        '            attributes = {"classname": parts[0], "name": parts[1], '
        '"time": f"{record[\'seconds\']:.6f}"}\n'
        '            if record.get("file"):\n'
        '                attributes["file"] = record["file"]\n'))
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tests/test_stats.py", DEFECT_TEST, "")
    gate_project.commit_story(root, {}, "a base test deleted, its case named alone")
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert not _removals(result), result["failures"]


def test_a_whole_base_test_file_deleted_is_named(tmp_path, monkeypatch):
    """C1-2 (3): the step's diff names a deleted test file with the status
    D, and D is a changed path: a base test file the step deletes outright,
    the report as shipped, is named by the identity it lost."""
    product = _sample_with(
        tmp_path, "product-delete-whole-file",
        binaries=[("tests/test_extra.py", EXTRA_TESTS.encode("utf-8"))])
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    (gate_project.worktree_of(root) / "tests" / "test_extra.py").unlink()
    gate_project.commit_story(root, {}, "the base test file deleted, shipped report")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, EXTRA_IDENTITY), result["failures"]


def test_a_carriage_return_inside_a_line_is_text(tmp_path, monkeypatch):
    """C1-2 (4): a carriage return inside a line stays text: a base
    docstring line 'Return the arithmetic\\rmean ...' rewritten without the
    carriage return beside the stub is a removal, named by the file."""
    product = Path(tmp_path) / "product-cr-inside"
    import shutil

    shutil.copytree(gate_project.SAMPLE, product)
    stats = product / "tally" / "stats.py"
    stats.write_bytes(stats.read_bytes().replace(
        b"Return the arithmetic mean of a non-empty sequence",
        b"Return the arithmetic\rmean of a non-empty sequence"))
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    head = gate_project.worktree_of(root) / "tally" / "stats.py"
    head.write_bytes(head.read_bytes().replace(
        b"Return the arithmetic\rmean", b"Return the arithmeticmean"))
    gate_project.commit_story(root, {}, "an interior carriage return taken out")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, "tally/stats.py"), result["failures"]


def test_a_base_test_deleted_beside_a_red_exempt_new_test_is_gone(
        tmp_path, monkeypatch):
    """C1-2 (5): the rescue of Way (B) holds only for a test that is not
    exempt: a base test deleted beside a red exempt new test of its file —
    `wiring` in the name, here asserting a behaviour that is not there — is
    still gone."""
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tests/test_stats.py", DEFECT_TEST,
          "    def test_wiring_median_exists(self):\n"
          "        import tally.stats\n"
          "        self.assertTrue(hasattr(tally.stats, \"median\"))\n")
    gate_project.commit_story(root, {}, "a base test deleted, a red exempt test added")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, MEAN_EMPTY_IDENTITY), result["failures"]


# ------------------------------------------- the third round's confirms -----
# An absolute `file` attribute of a base case names its holder out of the
# base tree's own files: the one base test file the path ends with, else the
# classname rule (fix-red-by-removal-r2-C2-1). Three conditions of that
# reading, each with a break row in fix_red_by_removal_breaks.json.

ABSOLUTE_ATTRIBUTE = (
    '        attributes = {"classname": parts[0], "name": parts[1], '
    '"time": f"{record[\'seconds\']:.6f}"}\n'
    '        if record.get("file"):\n'
    '            attributes["file"] = str(PROJECT_ROOT / record["file"])\n'
)
ABROAD_ATTRIBUTE = (
    '        attributes = {"classname": parts[0], "name": parts[1], '
    '"time": f"{record[\'seconds\']:.6f}"}\n'
    '        if record.get("file"):\n'
    '            attributes["file"] = "/elsewhere/" + Path(record["file"]).name\n'
)
NESTED_TESTS = '''import unittest


class TestNested(unittest.TestCase):
    def test_nested_one(self):
        self.assertTrue(True)

    def test_nested_two(self):
        self.assertTrue(True)


if __name__ == "__main__":
    unittest.main()
'''
NESTED_IDENTITY = "tests.x.tests.test_stats.TestNested::test_nested_two"


def test_an_absolute_file_attribute_names_a_whole_deleted_base_test_file(
        tmp_path, monkeypatch):
    """C2-1 (1): the holder is read against the base tree's own files: a
    base test file the step deletes outright is named by the identity it
    lost, though no file of that path remains at the head for a holder to
    be read against."""
    product = _sample_with(
        tmp_path, "product-absolute-whole-file",
        binaries=[("tests/test_extra.py", EXTRA_TESTS.encode("utf-8"))])
    _report_attributes(product, ABSOLUTE_ATTRIBUTE)
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    (gate_project.worktree_of(root) / "tests" / "test_extra.py").unlink()
    gate_project.commit_story(root, {},
                              "the base test file deleted, the report absolute")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, EXTRA_IDENTITY), result["failures"]


def test_an_absolute_file_attribute_that_ends_no_base_file_reads_the_classname(
        tmp_path, monkeypatch):
    """C2-1 (2): an absolute attribute no base test file's path ends names
    its holder by the classname rule: a base test the step deletes from
    tests/test_stats.py is named by its identity."""
    product = _sample_with(tmp_path, "product-absolute-abroad")
    _report_attributes(product, ABROAD_ATTRIBUTE)
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tests/test_stats.py", DEFECT_TEST, "")
    gate_project.commit_story(root, {},
                              "a base test deleted, its attribute abroad")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, MEAN_EMPTY_IDENTITY), result["failures"]


def test_an_absolute_file_attribute_that_ends_two_base_files_reads_the_classname(
        tmp_path, monkeypatch):
    """C2-1 (3): an absolute attribute two base test files' paths end —
    tests/test_stats.py beside tests/x/tests/test_stats.py — names its
    holder by the classname rule: the nested file's base test the step
    deletes is named, the plain file the step did not change is not read
    for it."""
    product = _sample_with(
        tmp_path, "product-absolute-nested",
        binaries=[("tests/x/__init__.py", b""),
                  ("tests/x/tests/__init__.py", b""),
                  ("tests/x/tests/test_stats.py", NESTED_TESTS.encode("utf-8"))])
    _report_attributes(product, ABSOLUTE_ATTRIBUTE)
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tests/x/tests/test_stats.py",
          "    def test_nested_two(self):\n        self.assertTrue(True)\n", "")
    gate_project.commit_story(root, {}, "the nested base test deleted")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, NESTED_IDENTITY), result["failures"]


# -------------------------------------------- the close-out's confirms ------
# The class of fix-red-by-removal-r2-C2-1 closed whole (co-final-product-22
# -C1-1): the reading of an absolute `file` attribute argues from two places
# — the ending list and the classname fallback — and each alone must read
# the base tree's own files. The reading is measured as one table crossed
# over the attribute form, the classname form and the deletion, each cell
# one gate run that states the removal line the reading gives; breaking
# either argument alone turns a cell red (the rows
# fixredbyremoval-absolute-*-alone-from-the-heads-files).


def _bare_classnames(body: str) -> str:
    """The same runner body with classnames of the bare form jest-junit
    writes: the class alone, the module path split off."""
    return body.replace('"classname": parts[0]',
                        '"classname": parts[0].rsplit(".", 1)[-1]')


RELATIVE_ATTRIBUTE = SHIPPED_ATTRIBUTES
EXTRA_BINARIES = (("tests/test_extra.py", EXTRA_TESTS.encode("utf-8")),)
NESTED_BINARIES = (("tests/x/__init__.py", b""),
                   ("tests/x/tests/__init__.py", b""),
                   ("tests/x/tests/test_stats.py", NESTED_TESTS.encode("utf-8")))
BARE_MEAN_IDENTITY = "TestMean::test_mean_empty_raises"
BARE_EXTRA_IDENTITY = "TestExtra::test_extra_passes"
BARE_NESTED_IDENTITY = "TestNested::test_nested_two"
_PRISTINE_SAMPLE = gate_project.SAMPLE

#: The cells of the holder reading, crossed: (key, the runner's attribute
#: body, the base files beside the sample's own, the deletion the tests step
#: makes beside its red commit, the removal line the reading gives — None
#: when no argument of the reading can tell the holder and no removal is
#: named). A deletion of a `stats-one` or `nested-one` kind takes one test
#: out of a file still at the head; an `extra-whole` or `nested-whole` kind
#: takes the base test file out whole.
_HOLDER_CELLS = (
    ("relative-module-stats-one", RELATIVE_ATTRIBUTE, (),
     "stats-one", MEAN_EMPTY_IDENTITY),
    ("relative-module-extra-whole", RELATIVE_ATTRIBUTE, EXTRA_BINARIES,
     "extra-whole", EXTRA_IDENTITY),
    ("relative-bare-stats-one", _bare_classnames(RELATIVE_ATTRIBUTE), (),
     "stats-one", BARE_MEAN_IDENTITY),
    ("relative-bare-extra-whole", _bare_classnames(RELATIVE_ATTRIBUTE),
     EXTRA_BINARIES, "extra-whole", BARE_EXTRA_IDENTITY),
    ("absolute-module-stats-one", ABSOLUTE_ATTRIBUTE, (),
     "stats-one", MEAN_EMPTY_IDENTITY),
    ("absolute-module-extra-whole", ABSOLUTE_ATTRIBUTE, EXTRA_BINARIES,
     "extra-whole", EXTRA_IDENTITY),
    ("absolute-bare-stats-one", _bare_classnames(ABSOLUTE_ATTRIBUTE), (),
     "stats-one", BARE_MEAN_IDENTITY),
    ("absolute-bare-extra-whole", _bare_classnames(ABSOLUTE_ATTRIBUTE),
     EXTRA_BINARIES, "extra-whole", BARE_EXTRA_IDENTITY),
    ("abroad-module-stats-one", ABROAD_ATTRIBUTE, (),
     "stats-one", MEAN_EMPTY_IDENTITY),
    ("abroad-module-extra-whole", ABROAD_ATTRIBUTE, EXTRA_BINARIES,
     "extra-whole", EXTRA_IDENTITY),
    ("abroad-bare-stats-one", _bare_classnames(ABROAD_ATTRIBUTE), (),
     "stats-one", None),
    ("abroad-bare-extra-whole", _bare_classnames(ABROAD_ATTRIBUTE),
     EXTRA_BINARIES, "extra-whole", None),
    ("two-endings-module-nested-one", ABSOLUTE_ATTRIBUTE, NESTED_BINARIES,
     "nested-one", NESTED_IDENTITY),
    ("two-endings-module-nested-whole", ABSOLUTE_ATTRIBUTE, NESTED_BINARIES,
     "nested-whole", NESTED_IDENTITY),
    ("two-endings-bare-nested-one", _bare_classnames(ABSOLUTE_ATTRIBUTE),
     NESTED_BINARIES, "nested-one", None),
    ("two-endings-bare-nested-whole", _bare_classnames(ABSOLUTE_ATTRIBUTE),
     NESTED_BINARIES, "nested-whole", None),
)

#: The two cells the close-out names as tests of their own; the crossed
#: table runs the rest.
_NAMED_CELLS = ("absolute-bare-extra-whole", "abroad-module-extra-whole")


def _holder_cell(tmp_path, monkeypatch, cell) -> None:
    """One cell of the crossing, one gate run: the sample copy's runner
    writes the case attributes as the cell's body gives them, the base
    carries the cell's files, the tests step makes the cell's deletion
    beside its red commit, and the answer is the cell's removal line —
    named, or none at all."""
    key, body, binaries, delete, expect = cell
    monkeypatch.setattr(gate_project, "SAMPLE", _PRISTINE_SAMPLE)
    product = _sample_with(tmp_path, "product-" + key, binaries=binaries)
    _report_attributes(product, body)
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path / "project", monkeypatch, leg=False)
    gate_project.red_commit(root)
    tree = gate_project.worktree_of(root)
    if delete == "stats-one":
        _edit(root, "tests/test_stats.py", DEFECT_TEST, "")
    elif delete == "extra-whole":
        (tree / "tests" / "test_extra.py").unlink()
    elif delete == "nested-one":
        _edit(root, "tests/x/tests/test_stats.py",
              "    def test_nested_two(self):\n        self.assertTrue(True)\n", "")
    else:
        (tree / "tests" / "x" / "tests" / "test_stats.py").unlink()
    gate_project.commit_story(root, {}, "the deletion of the crossing")
    code, result, err = _gate(root, run)
    if expect:
        assert code == 1 and result["passed"] is False, (key, result, err)
        assert _named(result, expect), (key, result["failures"])
    else:
        assert code == 0 and result["passed"] is True, (key, result, err)
        assert not _removals(result), (key, result["failures"])


def test_an_absolute_file_attribute_with_a_bare_classname_names_a_whole_deleted_base_test_file(
        tmp_path, monkeypatch):
    """C1-1 (1): the ending list alone must read the base tree's files. A
    runner whose classnames are the bare class — jest-junit's form, no
    module path for the classname rule to read — writes the `file`
    absolutely; the base's tests/test_extra.py is deleted whole. The holder
    is told by the ending list alone: the deletion is named by the bare
    identity, so a break of the ending list alone is red here."""
    cell = next(one for one in _HOLDER_CELLS
                if one[0] == "absolute-bare-extra-whole")
    _holder_cell(tmp_path, monkeypatch, cell)


def test_an_absolute_file_attribute_abroad_names_a_whole_deleted_base_test_file(
        tmp_path, monkeypatch):
    """C1-1 (2): the classname fallback alone must read the base tree's
    files. An attribute abroad ends no base test file's path, so the
    ending list is empty and the holder is the fallback's answer: the
    base's tests/test_extra.py, deleted whole, is named by its
    module-qualified identity, so a break of the fallback alone is red
    here."""
    cell = next(one for one in _HOLDER_CELLS
                if one[0] == "abroad-module-extra-whole")
    _holder_cell(tmp_path, monkeypatch, cell)


def test_the_holder_reading_of_an_absolute_file_attribute_crossed(
        tmp_path, monkeypatch):
    """C1-1: the whole crossing of the holder reading — the attribute form
    (relative; absolute in the base worktree; abroad; a path two base test
    files end) with the classname form (module-qualified; bare class) and
    the deletion (one test out of a file still at the head; the base test
    file gone whole). Each cell runs the gate once and states its removal
    line; a bare class abroad or over two endings tells no holder, and no
    removal is named."""
    for cell in _HOLDER_CELLS:
        if cell[0] in _NAMED_CELLS:
            continue  # the two named tests run their own cells
        _holder_cell(tmp_path / cell[0], monkeypatch, cell)


# ----------------------------------------- the close-out's last pass --------
# The four worlds the close-out names, each through the gate's own builders.
# The reading of the patch is a reading of runs: a context line the person's
# git prints anyway (GIT_DIFF_OPTS, diff.interHunkContext, a dropped -U0)
# ends a run and never stands on both sides (fix-red-by-removal-C2-1); the
# per-file pathspec reads literally (C2-2); a `--name-status` answer outside
# the grammar is refused (C2-3). A holder's gone tests are excused one for
# one (ORCH-727); a holder the step did not change names its gone tests
# unless the head's report holds a build or harness error of the holder's
# module or a new identity in that same holder, a holder several classnames
# answer is changed when any of the candidates is in the step's diff, and a
# base test the head holds skipped is named in words of its own (ORCH-728).


def _c1_2_edit(root):
    """The C1-2 case: a line taken out of tally/stats.py whose characters
    stand in a comment two lines below."""
    gate_project.red_commit(root)
    _edit(root, "tally/stats.py",
          '    _check_non_empty(items, "mean")\n    return sum(items) / len(items)\n',
          '    return sum(items) / len(items)\n\n        # keeps:    '
          '_check_non_empty(items, "mean") and:    return sum(items) / len(items)\n')
    gate_project.commit_story(root, {}, "a removal beside an addition")


def test_a_removal_is_named_when_the_environment_stretches_the_patch(
        tmp_path, monkeypatch):
    """C2-1 (1): GIT_DIFF_OPTS=-u3 in the person's environment outweighs the
    call's -U0, the patch carries context lines, and the removal is named
    still: a context line ends the run, it never stands on both sides."""
    monkeypatch.setenv("GIT_DIFF_OPTS", "-u3")
    root, run = _project(tmp_path, monkeypatch, leg=False)
    _c1_2_edit(root)
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, "tally/stats.py"), result["failures"]


def test_a_removal_is_named_when_the_config_stretches_the_hunks(
        tmp_path, monkeypatch):
    """C2-1 (3): diff.interHunkContext=3 in the person's configuration, the
    call's --inter-hunk-context=0 kept: no hunk of the reading is fused, and
    the removal is named."""
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "diff.interHunkContext")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "3")
    root, run = _project(tmp_path, monkeypatch, leg=False)
    _c1_2_edit(root)
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, "tally/stats.py"), result["failures"]


def test_a_removal_is_named_when_a_textconv_converts_the_source(
        tmp_path, monkeypatch):
    """C2-1 (2): a textconv stands on the source files, so a converted diff
    says nothing; the per-file call takes --no-textconv, the patch is raw
    text, and the export taken out of tally/__init__.py is named."""
    attrs = tmp_path / "attributes"
    attrs.write_text("*.py diff=hide\n")
    monkeypatch.setenv("GIT_CONFIG_COUNT", "2")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "core.attributesFile")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", str(attrs))
    monkeypatch.setenv("GIT_CONFIG_KEY_1", "diff.hide.textconv")
    monkeypatch.setenv("GIT_CONFIG_VALUE_1", "true")
    root, run = _project(tmp_path, monkeypatch, leg=True)
    _leg(root, delete_test=False, remove_export=True)
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, "tally/__init__.py"), result["failures"]


def test_a_bracketed_source_name_is_named_alone(tmp_path, monkeypatch):
    """C2-2: the base holds tally/[ab].py and tally/a.py; the step adds a
    note to [ab].py (it only gains text) and takes a line out of a.py. The
    per-file pathspec reads literally: the failures name tally/a.py and not
    tally/[ab].py."""
    product = _sample_with(
        tmp_path, "product-bracket",
        binaries=[("tally/[ab].py", b"def solo(value):\n    return value\n"),
                  ("tally/a.py", b"def alone():\n    return 1\n")])
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path / "bracket", monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tally/[ab].py", "    return value", "    return value\n    # a note")
    _edit(root, "tally/a.py", "    return 1\n", "")
    gate_project.commit_story(root, {}, "a note added, a line taken out")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, "tally/a.py"), result["failures"]
    assert not _named(result, "tally/[ab].py"), result["failures"]


@pytest.mark.parametrize(
    "answer,message",
    [(b"M\0\0", "carries no name"), (b"M", "has no name record")],
    ids=["empty-name-record", "no-name-record"],
)
def test_a_name_status_record_without_a_name_is_refused(
        tmp_path, monkeypatch, answer, message):
    """C2-3: a `--name-status -z` answer outside the grammar — a status
    whose name record is empty, and a status with no name record after it —
    is refused, as the flag scanner refuses its own: a GitError, never a
    silent pass. The gate's walk is driven directly, for the job's work runs
    in a child of its own no monkeypatch reaches."""
    import time

    from vsdd.config import load
    from vsdd.gates.gatelib import _red
    from vsdd.gates.jobs import JobContext
    from vsdd.state import gitrun

    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    tree = gate_project.worktree_of(root)
    spec = {
        "worktree": str(tree),
        "base": gate_project._git(tree, "rev-parse", "HEAD~1").strip(),
        "head": gate_project._git(tree, "rev-parse", "HEAD").strip(),
        "config": load(Path(root) / ".factory" / "factory.toml"),
        "story": STORY,
    }
    log = Path(root) / ".factory" / "local" / "tmp" / "direct.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    ctx = JobContext(root=Path(root), key="direct", args={},
                     config=spec["config"], log=log,
                     deadline=time.monotonic() + 120.0, guard={})
    real = gitrun.git_bytes

    def scripted(with_tree, *args, **kwargs):
        if "--name-status" in args:
            return answer
        return real(with_tree, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git_bytes", scripted)
    with pytest.raises(gitrun.GitError, match=message):
        _red(ctx, spec, "build/junit.xml", [])


SHIFTED_TEST = ("""


class TestShifted(unittest.TestCase):
    def test_mean_shifted(self):
        self.assertEqual(mean([1]), 2.0)
""")


def test_two_base_tests_out_and_one_red_test_in_name_one(tmp_path, monkeypatch):
    """ORCH-727, a15: two base tests of tests/test_stats.py deleted and one
    red new test added there — the gone tests are excused one for one, the
    first gone in the base report's order, and the one beyond is named."""
    root, run = _project(tmp_path, monkeypatch, leg=False)
    _edit(root, "tests/test_stats.py",
          "    def test_mean_single_value(self):\n"
          "        self.assertEqual(mean([5]), 5.0)\n\n", "")
    _edit(root, "tests/test_stats.py", DEFECT_TEST, "")
    tree = gate_project.worktree_of(root)
    stats = tree / "tests" / "test_stats.py"
    stats.write_text(stats.read_text() + SHIFTED_TEST)
    gate_project.commit_story(root, {}, "two base tests out, one red test in")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    removals = _removals(result)
    assert len(removals) == 1, result["failures"]
    assert _named(result, MEAN_SINGLE_IDENTITY), result["failures"]
    assert not _named(result, MEAN_EMPTY_IDENTITY), result["failures"]


def test_seven_base_tests_out_and_one_red_test_in_name_six(
        tmp_path, monkeypatch):
    """ORCH-727, a15b: all seven base tests of tests/test_stats.py replaced
    by one red new test — one gone test excused, six named, in the base
    report's order."""
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.commit_story(root, {"tests/test_stats.py": (
        '"""The replacement: one red test where seven base tests stood."""\n'
        "\nimport unittest\n\nfrom tally import mean\n\n\n"
        "class TestShifted(unittest.TestCase):\n"
        "    def test_mean_shifted(self):\n"
        "        self.assertEqual(mean([1]), 2.0)\n"
        "\n\nif __name__ == \"__main__\":\n    unittest.main()\n")},
        "seven base tests out, one red test in")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    removals = _removals(result)
    assert len(removals) == 6, result["failures"]
    assert _named(result, MEAN_SINGLE_IDENTITY), result["failures"]
    # the base report's first identity of the file: excused
    assert not _named(result, MEAN_EMPTY_IDENTITY), result["failures"]


A20_NEW_FILE = '''"""A new tests file that takes a delivered test out at import."""

import unittest

import tests.test_stats as victim

del victim.TestMean.test_mean_empty_raises


class TestVictim(unittest.TestCase):
    def test_victim_passes(self):
        self.assertTrue(True)


if __name__ == "__main__":
    unittest.main()
'''


def test_a_new_tests_file_taking_a_base_test_out_at_import_names_it(
        tmp_path, monkeypatch):
    """ORCH-728 (1): a new tests file takes a base test out of its class at
    import — the holder is untouched, no error of its module is reported and
    no new identity stands in it, so the gone test is named."""
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    gate_project.commit_story(root, {"tests/test_aa_victim.py": A20_NEW_FILE},
                              "a new tests file dels a delivered test at import")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, MEAN_EMPTY_IDENTITY), result["failures"]


PARAM_APPEND = '''

from tests.test_cases import LIST


class TestParams(unittest.TestCase):
    pass


def _make(value):
    def test(self):
        self.assertTrue(isinstance(value, str))
    return test


for _one in LIST:
    setattr(TestParams, f"test_param_{_one}", _make(_one))
'''


def test_a_case_taken_out_of_another_files_list_names_the_gone_test(
        tmp_path, monkeypatch):
    """ORCH-728 (2): a parametrised case taken out of a list that lives in
    another tests file — the holder of the gone identity is untouched, and
    the gone test is named."""
    product = _sample_with(
        tmp_path, "product-params",
        edits=[("tests/test_stats.py", '\n\nif __name__ == "__main__":',
                PARAM_APPEND + '\n\nif __name__ == "__main__":')],
        binaries=[("tests/test_cases.py",
                   '"""The list another module iterates."""\n\n'
                   'LIST = ["one", "two"]\n'.encode("utf-8"))])
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path / "params", monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tests/test_cases.py", 'LIST = ["one", "two"]', 'LIST = ["one"]')
    gate_project.commit_story(root, {}, "a case taken out of another file's list")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, "tests.test_stats.TestParams::test_param_two"), \
        result["failures"]


def test_a_holder_two_classnames_answer_names_the_deletion(
        tmp_path, monkeypatch):
    """ORCH-728 (3): no `file` attribute in the report and two base files
    answer the classname — tests/test_stats.py beside tests/x/tests/
    test_stats.py; the holder is changed when any candidate is in the step's
    diff, and the deletion in the plain file is named."""
    product = _sample_with(
        tmp_path, "product-a16",
        binaries=NESTED_BINARIES)
    _report_attributes(product, '        attributes = {"classname": parts[0], '
                               '"name": parts[1], '
                               '"time": f"{record[\'seconds\']:.6f}"}\n')
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path / "a16", monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tests/test_stats.py", DEFECT_TEST, "")
    gate_project.commit_story(root, {}, "the plain file's base test deleted")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, MEAN_EMPTY_IDENTITY), result["failures"]


def test_a_base_test_skipped_in_place_is_named(tmp_path, monkeypatch):
    """ORCH-728, the skip marker: a base identity the head's report holds as
    skipped, when the base's did not, is named in words of its own."""
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tests/test_stats.py", "    def test_mean_single_value(self):",
          "    @unittest.skip(\"the step disabled it\")\n"
          "    def test_mean_single_value(self):")
    gate_project.commit_story(root, {}, "a delivered test skipped in place")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert any(one == f"red by removal: {MEAN_SINGLE_IDENTITY}: "
               "a test of the story's base is skipped"
               for one in _removals(result)), result["failures"]


# ------------------------------------ the fourth round's confirms -----------
# The per-file patch is read under one environment of its own: the four
# pathspec settings of gitrun.LITERAL_PATHSPECS ride the call, so the
# person's GIT_LITERAL_PATHSPECS and friends change nothing
# (fix-red-by-removal-C2-1), and the walk of a hunk counts a blank context
# line printed bare (diff.suppressBlankEmpty=true) as context. The lines a
# run takes are counted from the base line after a context line's own
# (co-final-product-237-C1-1).


def test_a_removal_is_named_under_literal_pathspecs_in_the_environment(
        tmp_path, monkeypatch):
    """C2-1: GIT_LITERAL_PATHSPECS=1 inherited from the person's
    environment: the per-file pathspec is read literally whatever the
    person's pathspec settings, and the line taken out of tally/stats.py
    beside the stub is named."""
    monkeypatch.setenv("GIT_LITERAL_PATHSPECS", "1")
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tally/stats.py",
          '    _check_non_empty(items, "variance")\n', "")
    gate_project.commit_story(root, {},
                              "a line taken out under literal pathspecs")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, "tally/stats.py"), result["failures"]


def test_a_removal_is_named_when_a_blank_context_line_prints_bare(
        tmp_path, monkeypatch):
    """C2-1: GIT_DIFF_OPTS=-u3 stretches the patch and
    diff.suppressBlankEmpty=true prints a blank context line without its
    space: the walk counts the bare blank as context and ends the run on
    it, the second hunk's `@@` is read where its counts end, and the line
    taken out below the note is named."""
    monkeypatch.setenv("GIT_DIFF_OPTS", "-u3")
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "diff.suppressBlankEmpty")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "true")
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tally/stats.py",
          '"""Small statistical helpers. Pure standard library, no I/O, '
          'no state."""\n',
          '"""Small statistical helpers. Pure standard library, no I/O, '
          'no state."""\n# a note\n')
    _edit(root, "tally/stats.py",
          '    _check_non_empty(items, "variance")\n', "")
    gate_project.commit_story(
        root, {}, "a note added after line 1, a line taken out")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, "tally/stats.py"), result["failures"]


def test_the_lines_a_run_takes_are_counted_after_a_context_line(
        tmp_path, monkeypatch):
    """C1-1: under GIT_DIFF_OPTS=-u3 the taken line follows three context
    lines; the run's pair starts at the base line after the context lines
    are stepped past, so the removal line names the taken line's own base
    line, 23 — not the context's 22."""
    import time

    from vsdd.config import load
    from vsdd.gates import delivered as delivered_mod
    from vsdd.gates.gatelib import _red
    from vsdd.gates.jobs import JobContext

    monkeypatch.setenv("GIT_DIFF_OPTS", "-u3")
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tally/stats.py",
          '    _check_non_empty(items, "variance")\n', "")
    gate_project.commit_story(root, {}, "line 23 taken out")
    tree = gate_project.worktree_of(root)
    spec = {
        "worktree": str(tree),
        "base": gate_project._git(tree, "rev-parse", "HEAD~1").strip(),
        "head": gate_project._git(tree, "rev-parse", "HEAD").strip(),
        "config": load(Path(root) / ".factory" / "factory.toml"),
        "story": STORY,
    }
    log = Path(root) / ".factory" / "local" / "tmp" / "direct.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    ctx = JobContext(root=Path(root), key="direct", args={},
                     config=spec["config"], log=log,
                     deadline=time.monotonic() + 120.0, guard={})
    seen: list = []

    def spy(rroot, rtree, rbase, place, lines):
        seen.append((place, tuple(lines)))
        return ""

    monkeypatch.setattr(delivered_mod, "wrote", spy)
    record, metrics, failures = _red(ctx, spec, "build/junit.xml", [])
    assert any(one.startswith("red by removal: tally/stats.py")
               for one in failures), failures
    assert seen == [("tally/stats.py", (23,))], seen


# ------------------------------------------- the report's repair (tests) ----
# Two rows the round retired, back in forms that hold: each break was laid
# by hand in an export of the round's last mark and changes one world of the
# gate that no test of this file played.


def test_a_nested_deletion_beside_a_red_test_in_the_plain_file_is_named(
        tmp_path, monkeypatch):
    """The absolute attribute of the nested file's base test ends two base
    files, tests/test_stats.py beside tests/x/tests/test_stats.py. The step
    deletes that test and adds a red test to the PLAIN file. The holder is
    read by the classname rule, the nested file: the plain file's red test
    takes no place in it, and the deletion is named. With the first ending
    taken wherever the path ends any file, the holder reads as the plain
    file, its red new test stands in the gone test's place, and the gate
    passes."""
    product = _sample_with(
        tmp_path, "product-absolute-nested-red",
        binaries=NESTED_BINARIES)
    _report_attributes(product, ABSOLUTE_ATTRIBUTE)
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    _edit(root, "tests/x/tests/test_stats.py",
          "    def test_nested_two(self):\n        self.assertTrue(True)\n", "")
    _edit(root, "tests/test_stats.py", DEFECT_TEST,
          DEFECT_TEST + "\n" + REGRESSION_TEST)
    gate_project.commit_story(
        root, {}, "the nested base test deleted, a red test in the plain file")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, NESTED_IDENTITY), result["failures"]


def test_a_deleted_holder_beside_a_failing_package_of_its_name_is_named(
        tmp_path, monkeypatch):
    """The step deletes the base tests file tests/test_extra.py outright
    and adds the package tests/test_extra/, whose __init__ fails at import:
    the head's report holds a build error under the deleted holder's own
    module name. D is a changed path: the holder is the step's own deletion,
    no red new test stands in it, and the identity it lost is named after
    the build error. With the D record kept out of the changed paths the
    holder reads as a file the step did not change, the build error reads
    as its module's, and the removal line is gone."""
    product = _sample_with(
        tmp_path, "product-delete-whole-file-package",
        binaries=EXTRA_BINARIES)
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    (gate_project.worktree_of(root) / "tests" / "test_extra.py").unlink()
    gate_project.commit_story(
        root, {"tests/test_extra/__init__.py": 'raise RuntimeError("at import")\n'},
        "the base tests file deleted; a package of its name fails at import")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert any("build or harness error" in one for one in result["failures"]), result["failures"]
    assert _named(result, EXTRA_IDENTITY), result["failures"]
    error_at = next(at for at, one in enumerate(result["failures"])
                    if "build or harness error" in one)
    removal_at = next(at for at, one in enumerate(result["failures"])
                      if one.startswith(f"red by removal: {EXTRA_IDENTITY}"))
    assert error_at < removal_at, result["failures"]  # after the build error


# The second form (the independent reviewer's first look): three breaks of
# the reviewer's own left this file green while the gate passed a true
# removal. Each world is played here through the gate's builders and held
# by a row.


def test_a_base_tests_file_turned_into_a_link_is_named(tmp_path, monkeypatch):
    """The step turns the base tests file tests/test_extra.py into a
    symbolic link to a file of one passing new test: git reports a type
    change, `T tests/test_extra.py`. T is a changed path: the holder is the
    step's own change, no red new test stands in it, and the identity it
    lost is named. With the T record kept out of the changed paths the
    holder reads as a file the step did not change, the link's passing new
    test reads as a new identity in it, and the gate passes."""
    product = _sample_with(
        tmp_path, "product-type-change", binaries=EXTRA_BINARIES)
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    tree = gate_project.worktree_of(root)
    (tree / "tests" / "test_extra.py").unlink()
    (tree / "tests" / "test_extra.py").symlink_to("moved_extra.py")
    gate_project.commit_story(
        root, {"tests/moved_extra.py": EXTRA_TESTS.replace("TestExtra", "TestMoved")},
        "the base tests file made a link to a file of one passing new test")
    status = gate_project._git(tree, "diff", "--name-status", "--no-renames",
                               "HEAD~1", "HEAD", "--", "tests/test_extra.py")
    assert status.startswith("T"), status
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, EXTRA_IDENTITY), result["failures"]


def test_an_absolute_attribute_ends_a_base_file_at_a_path_boundary_alone(
        tmp_path, monkeypatch):
    """Bare classnames and absolute attributes; the base holds
    tests/x/mytests/test_stats.py beside tests/test_stats.py, so the nested
    file's path ends with the plain file's letters, `...mytests/test_stats.py`,
    though not at a path boundary. The ending is read with its separator:
    the attribute ends one base file, the nested one, and a test the step
    deletes from it is named. Read without the separator the path ends two
    files, the bare classname tells neither, and the gate passes."""
    nested = "tests/x/mytests/test_stats.py"
    product = _sample_with(
        tmp_path, "product-absolute-mytests",
        binaries=[("tests/x/__init__.py", b""),
                  ("tests/x/mytests/__init__.py", b""),
                  (nested, NESTED_TESTS.encode("utf-8"))])
    _report_attributes(product, _bare_classnames(ABSOLUTE_ATTRIBUTE))
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, nested,
          "    def test_nested_two(self):\n        self.assertTrue(True)\n", "")
    gate_project.commit_story(root, {}, "the nested base test deleted")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, BARE_NESTED_IDENTITY), result["failures"]


def test_a_module_broken_since_the_base_excuses_no_other_holder(
        tmp_path, monkeypatch):
    """The base holds a tests module that fails at import,
    tests/test_broken.py: its error case stands in the base's report and in
    the head's, so it is no new test and no failure of the gate. The step
    adds a tests file that takes a base test out of tests/test_stats.py at
    import. The holder is untouched and the build error is another
    module's: the gone test is named. With the excuse read off any build
    error the head's report holds, the module broken since the base excuses
    the holder and the gate passes."""
    product = _sample_with(
        tmp_path, "product-broken-since-the-base",
        binaries=[("tests/test_broken.py",
                   b'raise RuntimeError("since the base")\n')])
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    gate_project.commit_story(root, {"tests/test_aa_victim.py": A20_NEW_FILE},
                              "a new tests file dels a delivered test at import")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert not any("build or harness error" in one
                   for one in result["failures"]), result["failures"]
    assert _named(result, MEAN_EMPTY_IDENTITY), result["failures"]


# The third form (the independent reviewer's second look, and the list of
# the round's conditions): every condition the round added or changed in
# the removal rule was given its simple mutants, each laid by hand; the
# worlds below are the ones in which a mutant the file did not hold made
# the gate answer otherwise. The list stands beside the unit's records
# (the-list-of-the-rounds-conditions-and-their-tests.txt).

CLASSNAMES_ALONE = ('        attributes = {"classname": parts[0], '
                    '"name": parts[1], '
                    '"time": f"{record[\'seconds\']:.6f}"}\n')


def test_a_broken_module_whose_name_begins_as_the_holders_excuses_nothing(
        tmp_path, monkeypatch):
    """The base holds tests/test_stats_extra.py, which fails at import: its
    module's name BEGINS with the holder's, tests.test_stats, and does not
    end with it. The step adds a tests file that takes a base test out of
    tests/test_stats.py at import. The build error is another module's and
    the gone test is named. With the module's ending read as a containment
    the broken module reads as the holder's and the gate passes."""
    product = _sample_with(
        tmp_path, "product-broken-begins-as-the-holder",
        binaries=[("tests/test_stats_extra.py",
                   b'raise RuntimeError("since the base")\n')])
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    gate_project.commit_story(root, {"tests/test_aa_victim.py": A20_NEW_FILE},
                              "a new tests file dels a delivered test at import")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, MEAN_EMPTY_IDENTITY), result["failures"]


A_TEST_OUT_AND_ANOTHER_FAILING = A20_NEW_FILE.replace(
    "del victim.TestMean.test_mean_empty_raises\n",
    "del victim.TestMean.test_mean_empty_raises\n\n\n"
    "def _fails(self):\n"
    '    self.fail("made to fail by another tests file")\n\n\n'
    "victim.TestMean.test_mean_single_value = _fails\n")


def test_a_failing_test_of_the_holder_is_no_build_error_of_it(
        tmp_path, monkeypatch):
    """The step adds a tests file that, at import, takes one base test out
    of tests/test_stats.py and makes another base test of the same file
    FAIL. A failed case is no build or harness error: the holder is
    untouched, nothing excuses it, and the gone test is named. With a
    failed case taken as an error case the failing test of the holder's own
    file excuses the holder and the gate passes."""
    assert "_fails" in A_TEST_OUT_AND_ANOTHER_FAILING
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    gate_project.commit_story(
        root, {"tests/test_aa_victim.py": A_TEST_OUT_AND_ANOTHER_FAILING},
        "a new tests file takes one delivered test out and fails another")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, MEAN_EMPTY_IDENTITY), result["failures"]


def test_a_new_identity_in_one_candidate_excuses_no_changed_holder(
        tmp_path, monkeypatch):
    """Classnames alone; tests/test_stats.py beside tests/x/tests/
    test_stats.py, and the nested file holds a test whose name differs from
    run to run. The step deletes a base test from the PLAIN file. Two files
    answer its classname and one of them is in the step's diff: the holder
    reads as changed, no red new test stands in a candidate, and the
    deletion is named. Read as changed only when EVERY candidate is in the
    diff, or with the plain file left out of the candidates, the holder
    reads as untouched, the nested file's run-dependent name reads as a new
    identity in it, and the gate passes."""
    nested = NESTED_TESTS.replace(
        '\n\nif __name__ == "__main__":',
        GENERATED_TEST.replace("TestMean", "TestNested")
        + '\n\nif __name__ == "__main__":')
    assert "test_generated_for_process_" in nested
    product = _sample_with(
        tmp_path, "product-generated-nested",
        binaries=[("tests/x/__init__.py", b""),
                  ("tests/x/tests/__init__.py", b""),
                  ("tests/x/tests/test_stats.py", nested.encode("utf-8"))])
    _report_attributes(product, CLASSNAMES_ALONE)
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path / "w", monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tests/test_stats.py", DEFECT_TEST, "")
    gate_project.commit_story(root, {}, "the plain file's base test deleted")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _removals(result) == [
        f"red by removal: {MEAN_EMPTY_IDENTITY}: a test of the story's base "
        "is gone; a wrong test of the base is the test-defects step's, after "
        "the first freeze"], result["failures"]


def test_a_module_level_test_two_files_answer_is_named(tmp_path, monkeypatch):
    """Classnames alone, and a test FUNCTION of the plain file: its
    classname is the module's whole path, tests.test_stats, which two files
    answer, tests/test_stats.py and tests/x/tests/test_stats.py. The walk
    tries the whole path first: both files are candidates, one is in the
    step's diff, and the deleted function is named. With the whole path
    never tried no file answers, the holder is untold, and the gate
    passes."""
    function = "\n\ndef test_mean_of_two():\n    assert mean([1, 3]) == 2.0\n"
    product = _sample_with(
        tmp_path, "product-module-level",
        edits=[("tests/test_stats.py", '\n\nif __name__ == "__main__":',
                function + '\n\nif __name__ == "__main__":')],
        binaries=NESTED_BINARIES)
    _report_attributes(product, CLASSNAMES_ALONE)
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path / "w", monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tests/test_stats.py", function, "")
    gate_project.commit_story(root, {}, "the plain file's test function deleted")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, "tests.test_stats::test_mean_of_two"), result["failures"]


ALPHA_TESTS = '''import unittest


class test_alpha(unittest.TestCase):
    def test_alpha_{first}(self):
        self.assertTrue(True)

    def test_alpha_{second}(self):
        self.assertTrue(True)
'''


def test_a_bare_classname_two_files_end_with_is_named(tmp_path, monkeypatch):
    """Bare classnames and no `file` attribute; the class is named as its
    file, test_alpha, in tests/test_alpha.py and in tests/x/test_alpha.py.
    The classname is one part, and both files' paths END with it: both are
    candidates, one is in the step's diff, and the test deleted from the
    plain file is named. With the first part never tried, or with equality
    alone and no ending, no file answers, the holder is untold, and the
    gate passes."""
    product = _sample_with(
        tmp_path, "product-class-named-as-its-file",
        binaries=[("tests/test_alpha.py",
                   ALPHA_TESTS.format(first="one", second="two").encode("utf-8")),
                  ("tests/x/__init__.py", b""),
                  ("tests/x/test_alpha.py",
                   ALPHA_TESTS.format(first="three", second="four").encode("utf-8"))])
    _report_attributes(product, _bare_classnames(CLASSNAMES_ALONE))
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path / "w", monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tests/test_alpha.py",
          "    def test_alpha_two(self):\n        self.assertTrue(True)\n", "")
    gate_project.commit_story(root, {}, "the plain file's base test deleted")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, "test_alpha::test_alpha_two"), result["failures"]


MORE_TESTS = '''import unittest


class Test{name}(unittest.TestCase):
    def test_{lower}_passes(self):
        self.assertTrue(True)
'''
MORE_RED = ("\n    def test_ac1_{lower}_red(self):\n"
            "        self.assertEqual(1, 2)\n")


def test_a_red_test_in_a_file_that_is_no_candidate_excuses_nothing(
        tmp_path, monkeypatch):
    """Classnames alone; beside tests/test_stats.py and tests/x/tests/
    test_stats.py the base holds tests/x/tests/test_stats_more.py, whose
    path CONTAINS the classname's path, and tests/x/mytests/test_stats.py,
    whose path ends with its letters though not at a path boundary. Neither
    answers the classname tests.test_stats. The step deletes a base test
    from the plain file and adds a red test to each of those two files: no
    red new test stands in a candidate, and the deletion is named. With the
    ending made a containment, or read without its separator, one of the
    two files reads as a candidate, its red test stands in the gone test's
    place, and the gate passes."""
    more, mine = "tests/x/tests/test_stats_more.py", "tests/x/mytests/test_stats.py"
    product = _sample_with(
        tmp_path, "product-near-candidates",
        binaries=NESTED_BINARIES + (
            (more, MORE_TESTS.format(name="More", lower="more").encode("utf-8")),
            ("tests/x/mytests/__init__.py", b""),
            (mine, MORE_TESTS.format(name="Mine", lower="mine").encode("utf-8"))))
    _report_attributes(product, CLASSNAMES_ALONE)
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path / "w", monkeypatch, leg=False)
    _edit(root, "tests/test_stats.py", DEFECT_TEST, "")
    tree = gate_project.worktree_of(root)
    for relative, lower in ((more, "more"), (mine, "mine")):
        path = tree / relative
        path.write_text(path.read_text() + MORE_RED.format(lower=lower))
    gate_project.commit_story(
        root, {}, "a base test out of the plain file, red tests in two others")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert result["metrics"]["red"] == 2, result
    assert _named(result, MEAN_EMPTY_IDENTITY), result["failures"]


def test_an_import_break_where_two_files_answer_names_no_removal(
        tmp_path, monkeypatch):
    """ORCH-627's import break where two files answer the classname:
    classnames alone, tests/test_stats.py beside tests/x/tests/
    test_stats.py, and the stub's import of a name that is not there yet
    breaks the plain suite's import. The build error's module ends ONE of
    the candidates' paths: the holder is untouched and excused, and the
    gate answers its build errors and no removal line. With the excuse
    asking the error of EVERY candidate's module, the plain file's seven
    tests are named gone beside the build error."""
    product = _sample_with(
        tmp_path, "product-import-break-two-files", binaries=NESTED_BINARIES)
    _report_attributes(product, CLASSNAMES_ALONE)
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path / "w", monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tally/__init__.py", "from .stats import mean, variance",
          "from .stats import mean, variance, median")
    gate_project.commit_story(root, {}, "a stub's import of a name that does not exist yet")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert result["failures"][0].startswith("build or harness error"), result["failures"]
    assert not _removals(result), result["failures"]


def test_a_base_test_skipped_since_the_base_is_no_removal(tmp_path, monkeypatch):
    """A test the base's report already holds as skipped, still skipped at
    the head beside an honest stub: the step switched nothing off, the gate
    passes and names no removal. With the base's report left out of the
    question the honest step is refused, `red by removal: <identity>: a
    test of the story's base is skipped`."""
    product = _sample_with(
        tmp_path, "product-skipped-since-the-base",
        edits=[("tests/test_stats.py", "    def test_mean_single_value(self):",
                '    @unittest.skip("not yet")\n'
                "    def test_mean_single_value(self):")])
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path / "w", monkeypatch, leg=False)
    gate_project.red_commit(root)
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert not _removals(result), result["failures"]


def test_two_base_tests_out_and_two_red_tests_in_pass(tmp_path, monkeypatch):
    """One for one from its other side: two base tests of tests/
    test_stats.py deleted and two red new tests added there: each gone test
    has its red test, the gate passes and names no removal. With two red
    tests spent on a gone test, the second gone test is named."""
    root, run = _project(tmp_path, monkeypatch, leg=False)
    _edit(root, "tests/test_stats.py",
          "    def test_mean_single_value(self):\n"
          "        self.assertEqual(mean([5]), 5.0)\n\n", "")
    _edit(root, "tests/test_stats.py", DEFECT_TEST, REGRESSION_TEST)
    tree = gate_project.worktree_of(root)
    stats = tree / "tests" / "test_stats.py"
    stats.write_text(stats.read_text() + SHIFTED_TEST)
    gate_project.commit_story(root, {}, "two base tests out, two red tests in")
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert result["metrics"]["red"] == 2, result
    assert not _removals(result), result["failures"]


def test_a_base_test_skipped_in_place_counts_as_removed(tmp_path, monkeypatch):
    """The answer's count of removals holds a base test the step skipped in
    place: one removal line, `removed` one."""
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tests/test_stats.py", "    def test_mean_single_value(self):",
          "    @unittest.skip(\"the step disabled it\")\n"
          "    def test_mean_single_value(self):")
    gate_project.commit_story(root, {}, "a delivered test skipped in place")
    code, result, err = _gate(root, run)
    assert code == 1 and len(_removals(result)) == 1, (result, err)
    assert result["metrics"]["removed"] == 1, result["metrics"]


@pytest.mark.parametrize(
    "setting", ["--unified=10", "-u3"], ids=["one-hunk", "two-hunks"])
def test_the_lines_two_runs_take_are_each_their_own(
        tmp_path, monkeypatch, setting):
    """The lines 12 and 23 of tally/stats.py are both taken out. Under
    GIT_DIFF_OPTS=--unified=10 they stand in ONE hunk with ten context
    lines between them: a taken line steps the base line on as a context
    line does, and the second run's line is counted past the first run's —
    23, not 22. Under -u3 they stand in TWO hunks: a context line counts
    against both sides of its hunk, so the hunk ends where its header says
    and the second hunk's header gives its own base line — 23, not 19. The
    removal line's writers are read for the lines 12 and 23."""
    import time

    from vsdd.config import load
    from vsdd.gates import delivered as delivered_mod
    from vsdd.gates.gatelib import _red
    from vsdd.gates.jobs import JobContext

    monkeypatch.setenv("GIT_DIFF_OPTS", setting)
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tally/stats.py", '    _check_non_empty(items, "mean")\n', "")
    _edit(root, "tally/stats.py", '    _check_non_empty(items, "variance")\n', "")
    gate_project.commit_story(root, {}, "lines 12 and 23 taken out")
    tree = gate_project.worktree_of(root)
    spec = {
        "worktree": str(tree),
        "base": gate_project._git(tree, "rev-parse", "HEAD~1").strip(),
        "head": gate_project._git(tree, "rev-parse", "HEAD").strip(),
        "config": load(Path(root) / ".factory" / "factory.toml"),
        "story": STORY,
    }
    log = Path(root) / ".factory" / "local" / "tmp" / "direct.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    ctx = JobContext(root=Path(root), key="direct", args={},
                     config=spec["config"], log=log,
                     deadline=time.monotonic() + 120.0, guard={})
    seen: list = []

    def spy(rroot, rtree, rbase, place, lines):
        seen.append((place, tuple(lines)))
        return ""

    monkeypatch.setattr(delivered_mod, "wrote", spy)
    _red(ctx, spec, "build/junit.xml", [])
    assert seen == [("tally/stats.py", (12, 23))], seen


def test_the_gone_tests_are_excused_in_the_base_reports_order(
        tmp_path, monkeypatch):
    """One for one is spent in the base report's own order, whatever it is:
    the runner writes its cases in reverse, so the report holds
    test_mean_single_value before test_mean_empty_raises. Both are deleted
    and one red test is added to their file: the first gone in the
    report's order is excused and the other, test_mean_empty_raises, is
    named. Read in sorted order the two change places."""
    product = _sample_with(
        tmp_path, "product-report-reversed",
        edits=[("tools/junit_runner.py", "    for record in records:\n",
                "    for record in reversed(records):\n")])
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path / "w", monkeypatch, leg=False)
    _edit(root, "tests/test_stats.py",
          "    def test_mean_single_value(self):\n"
          "        self.assertEqual(mean([5]), 5.0)\n\n", "")
    _edit(root, "tests/test_stats.py", DEFECT_TEST, "")
    tree = gate_project.worktree_of(root)
    stats = tree / "tests" / "test_stats.py"
    stats.write_text(stats.read_text() + SHIFTED_TEST)
    gate_project.commit_story(root, {}, "two base tests out, one red test in")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert len(_removals(result)) == 1, result["failures"]
    assert _named(result, MEAN_EMPTY_IDENTITY), result["failures"]
    assert not _named(result, MEAN_SINGLE_IDENTITY), result["failures"]


# ------------------------------- the close-out's round on ::_red ------------
# The four majors behind co-final-product-237 (ORCH-1478, ORCH-1479,
# ORCH-1507, ORCH-1540), and the two worlds the independent reviewer's last
# look tied to their cures (the ruling of 02:20 on 2026-12-08, V1 to V4):
# the worlds W9 (the erroring module read by its last name alone, mutant O1)
# and W10 (a new test of no file read as standing in the holder, mutant O3)
# are held by rows whose mutants are laid in the cure's own terms, and each
# cure of the four is held by a test that is red without it.

A_TEST_OUT_AND_ANOTHER_ERRORING = A20_NEW_FILE.replace(
    "del victim.TestMean.test_mean_empty_raises\n",
    "del victim.TestMean.test_mean_empty_raises\n\n\n"
    "def _erroring(self):\n"
    '    raise RuntimeError("an error, not a failure")\n\n\n'
    "victim.TestMean.test_mean_single_value = _erroring\n")

A_TEST_OUT_AND_A_NEW_ERRORING_ONE = A20_NEW_FILE.replace(
    "del victim.TestMean.test_mean_empty_raises\n",
    "del victim.TestMean.test_mean_empty_raises\n\n\n"
    "def _erroring(self):\n"
    '    raise RuntimeError("a build error under the holder\'s own file")\n\n\n'
    "victim.TestMean.test_mean_erroring = _erroring\n")

NESTED_VICTIM = '''"""A new tests file that takes a nested delivered test out at import."""

import unittest

import tests.x.tests.test_stats as nested

del nested.TestNested.test_nested_two


class TestVictim(unittest.TestCase):
    def test_victim_passes(self):
        self.assertTrue(True)


if __name__ == "__main__":
    unittest.main()
'''

PLAIN_PASSING_ADD = '''

class TestAdded(unittest.TestCase):
    def test_added_passes(self):
        self.assertTrue(True)
'''


def _stub_appended(root):
    """The story's honest stub, appended to the sample's stats module on the
    worktree: the shape every world here shares, so the gate's other
    failures (the half rule, `no red test`) stand out of the way and a
    removal line is the answer's only failure."""
    head = gate_project.worktree_of(root) / "tally" / "stats.py"
    head.write_text(head.read_text() + MEDIAN_STUB)


def test_three_cases_of_an_untouched_holder_out_and_one_new_identity_names_two(
        tmp_path, monkeypatch):
    """ORCH-1478, way (A): one for one in the leg of a holder the step did
    not change. The base holds the parametrised TestParams, its cases the
    list tests/test_cases.py iterates; the step takes three of the three
    cases out of the list and puts one new case in, beside the honest stub
    and its red tests. One new identity excuses one gone test, the first
    gone in the base report's order, and the two beyond it are named. With
    one new identity excusing the holder whole, the gate passes."""
    product = _sample_with(
        tmp_path, "product-params-three-out",
        edits=[("tests/test_stats.py", '\n\nif __name__ == "__main__":',
                PARAM_APPEND + '\n\nif __name__ == "__main__":')],
        binaries=[("tests/test_cases.py",
                   '"""The list another module iterates."""\n\n'
                   'LIST = ["one", "two", "three"]\n'.encode("utf-8"))])
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path / "params", monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tally/stats.py", '    return sum(items) / len(items)\n',
          '    return sum(items) / len(items)\n\n\ndef median(values):\n'
          '    raise NotImplementedError("median")  # VSDD-STUB\n')
    _edit(root, "tests/test_cases.py", 'LIST = ["one", "two", "three"]',
          'LIST = ["four"]')
    gate_project.commit_story(
        root, {"tests/test_median.py": MEDIAN_TESTS.format(where="tally.stats")},
        "three cases out of the list, one new case in, an honest stub")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    removals = _removals(result)
    assert len(removals) == 2, result["failures"]
    assert not _named(
        result, "tests.test_stats.TestParams::test_param_one"), result["failures"]
    assert _named(
        result, "tests.test_stats.TestParams::test_param_two"), result["failures"]
    assert _named(
        result, "tests.test_stats.TestParams::test_param_three"), result["failures"]


def test_a_new_broken_module_whose_path_ends_as_the_holders_leaves_the_removal_named(
        tmp_path, monkeypatch):
    """ORCH-1479: the step adds the A20 victim file beside a new failing
    module whose dotted path ends as the holder's, tests/mytests/
    test_stats.py against the holder tests.test_stats. A module is read
    whole: the failed import of tests.mytests.test_stats is the loader's
    case of that module and of no other, so the removal line stands beside
    the build error. With the identity's tail read as the holder's module,
    the build error stands alone."""
    product = _sample_with(tmp_path, "product-mytests-tail")
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path / "mytests", monkeypatch, leg=False)
    gate_project.red_commit(root)
    gate_project.commit_story(
        root, {"tests/test_aa_victim.py": A20_NEW_FILE,
               "tests/mytests/__init__.py": "",
               "tests/mytests/test_stats.py": 'raise RuntimeError("at import")\n'},
        "a new tests file dels a delivered test at import beside a new broken module")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert any("build or harness error" in one
               for one in result["failures"]), result["failures"]
    assert _named(result, MEAN_EMPTY_IDENTITY), result["failures"]


def test_one_red_test_between_two_overlapping_holders_names_one(
        tmp_path, monkeypatch):
    """ORCH-1507: the report carries classnames alone, the base holds
    tests/test_stats.py beside tests/x/tests/test_stats.py, a test of the
    plain file has the candidates (plain, nested) and a test of the nested
    file has (nested). The step takes one test out of each file and adds
    one red test to the nested file. The excuse is spent once whatever the
    candidate sets draws on it: the plain file's gone test takes the red
    test and the nested file's gone test is named. With the count kept
    under the tuple of candidates, the one red test stands in for both and
    the gate passes."""
    product = _sample_with(
        tmp_path, "product-overlap", binaries=NESTED_BINARIES)
    _report_attributes(product, CLASSNAMES_ALONE)
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path / "overlap", monkeypatch, leg=False)
    _edit(root, "tests/test_stats.py", DEFECT_TEST, "")
    _edit(root, "tests/x/tests/test_stats.py",
          "    def test_nested_two(self):\n        self.assertTrue(True)\n", "")
    tree = gate_project.worktree_of(root)
    nested = tree / "tests" / "x" / "tests" / "test_stats.py"
    nested.write_text(nested.read_text() + ("""


class TestShifted(unittest.TestCase):
    def test_nested_shifted(self):
        self.assertEqual(1, 2)
"""))
    gate_project.commit_story(
        root, {}, "one test out of each file, one red test in the nested file")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert result["metrics"]["new"] == 1 and result["metrics"]["red"] == 1, \
        result["metrics"]
    assert len(_removals(result)) == 1, result["failures"]
    assert _named(result, NESTED_IDENTITY), result["failures"]
    assert not _named(result, MEAN_EMPTY_IDENTITY), result["failures"]


def test_an_erroring_base_test_of_the_holder_is_no_import_break(
        tmp_path, monkeypatch):
    """ORCH-1540, the world W8: the step adds the A20 victim file, which
    takes one base test of tests/test_stats.py out at import and makes
    another base test of the same file raise a RuntimeError while the
    holder's other tests run. An erroring test of the holder's own file is
    no build error of the module, nothing excuses the holder, and the gone
    test is named. With an error case of the holder's own file read as the
    holder's build error, the gate passes."""
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    gate_project.commit_story(
        root, {"tests/test_median.py": MEDIAN_TESTS.format(where="tally.stats"),
               "tests/test_aa_victim.py": A_TEST_OUT_AND_ANOTHER_ERRORING},
        "a delivered test out at import, another base test erroring")
    _stub_appended(root)
    gate_project.commit_story(root, {}, "the honest stub beside the erroring test")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert not any("build or harness error" in one
                   for one in result["failures"]), result["failures"]
    assert len(_removals(result)) == 1, result["failures"]
    assert _named(result, MEAN_EMPTY_IDENTITY), result["failures"]


def test_a_build_error_under_the_holders_own_file_fails_the_gate_whatever_the_excuse(
        tmp_path, monkeypatch):
    """ORCH-1540's ruling (V4), the legitimate use behind the EM1.drop
    mutant: a build error filed under the holder's own file whose identity
    does not end with its module -- a new test of tests.test_stats.TestMean
    the victim file plants, raising a RuntimeError while the holder's other
    tests run. The gate fails on that build error with the file clause and
    without it; the test pins the failure, never the excuse."""
    root, run = _project(tmp_path, monkeypatch, leg=False)
    gate_project.red_commit(root)
    gate_project.commit_story(
        root, {"tests/test_aa_victim.py": A_TEST_OUT_AND_A_NEW_ERRORING_ONE},
        "a delivered test out at import, a new erroring test planted in its class")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert any(one.startswith(
        "build or harness error in tests.test_stats.TestMean::test_mean_erroring")
        for one in result["failures"]), result["failures"]


def test_a_broken_module_of_another_package_is_no_excuse_of_the_holder(
        tmp_path, monkeypatch):
    """ORCH-1479's rider (V1, the world W9 under the mutant O1): the base
    holds tests/other/test_stats.py, broken at import since the base, and
    its failed import is another module's -- tests.other.test_stats
    differs from the holder tests.test_stats past the last name. The step
    adds the A20 victim file beside the story's stub and its red tests:
    the gone test is named. Read by its last name alone, the broken module
    reads as the holder's and the gate passes."""
    product = _sample_with(
        tmp_path, "product-other-package",
        binaries=[("tests/other/__init__.py", b""),
                  ("tests/other/test_stats.py",
                   b'raise RuntimeError("broken since the base")\n')])
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path / "other", monkeypatch, leg=False)
    gate_project.red_commit(root)
    gate_project.commit_story(
        root, {"tests/test_median.py": MEDIAN_TESTS.format(where="tally.stats"),
               "tests/test_aa_victim.py": A20_NEW_FILE},
        "a broken module since the base, a delivered test out at import")
    _stub_appended(root)
    gate_project.commit_story(root, {}, "the honest stub beside the broken module")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert not any("build or harness error" in one
                   for one in result["failures"]), result["failures"]
    assert len(_removals(result)) == 1, result["failures"]
    assert _named(result, MEAN_EMPTY_IDENTITY), result["failures"]


def test_a_passing_new_test_of_no_file_stands_in_no_holder(
        tmp_path, monkeypatch):
    """ORCH-1478's rider (V1, the world W10 under the mutant O3): classnames
    alone, the nested file beside the plain one, and a new tests file that
    takes tests.x.tests.test_stats.TestNested::test_nested_two out at
    import. The step also adds a passing test to the plain file; two files
    answer its classname, so it is counted with no file. A new test of no
    file stands in no holder, and the gone test is named. Read as standing
    in the holder, it excuses it and the gate passes."""
    product = _sample_with(
        tmp_path, "product-no-file-standing", binaries=NESTED_BINARIES)
    _report_attributes(product, CLASSNAMES_ALONE)
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path / "nofile", monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tests/test_stats.py", '\n\nif __name__ == "__main__":',
          PLAIN_PASSING_ADD + '\n\nif __name__ == "__main__":')
    gate_project.commit_story(
        root, {"tests/test_median.py": MEDIAN_TESTS.format(where="tally.stats"),
               "tests/test_aa_victim.py": NESTED_VICTIM},
        "a nested delivered test out at import, a passing test in the plain file")
    _stub_appended(root)
    gate_project.commit_story(root, {}, "the honest stub beside the deletion")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, NESTED_IDENTITY), result["failures"]


def test_a_module_broken_since_the_base_whose_path_ends_at_a_dot_boundary_leaves_the_removal_named(
        tmp_path, monkeypatch):
    """ORCH-1479's class, the dot boundary (co-final-product-301-C1-2): the
    base holds tests/x/tests/test_stats.py, broken at import since the base,
    whose dotted path ends AT A DOT BOUNDARY as the holder's --
    tests.x.tests.test_stats against the holder tests.test_stats, differing
    from it only past the boundary. Its failed import is in the base report
    too, so it is no new test and no failure. The step adds the A20 victim
    file beside the story's stub and its red tests: the gone test is named,
    and no build or harness error is named with it. Read by the boundary
    tail, the broken module reads as the holder's and the gate passes a true
    removal with every test green."""
    product = _sample_with(
        tmp_path, "product-dot-boundary",
        binaries=[("tests/x/__init__.py", b""),
                  ("tests/x/tests/__init__.py", b""),
                  ("tests/x/tests/test_stats.py",
                   b'raise RuntimeError("broken since the base")\n')])
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path / "boundary", monkeypatch, leg=False)
    gate_project.red_commit(root)
    gate_project.commit_story(
        root, {"tests/test_median.py": MEDIAN_TESTS.format(where="tally.stats"),
               "tests/test_aa_victim.py": A20_NEW_FILE},
        "a broken module since the base, a delivered test out at import")
    _stub_appended(root)
    gate_project.commit_story(root, {}, "the honest stub beside the broken module")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert not any("build or harness error" in one
                   for one in result["failures"]), result["failures"]
    removals = _removals(result)
    assert len(removals) == 1, result["failures"]
    assert _named(result, MEAN_EMPTY_IDENTITY), result["failures"]


LOADER_FILE_ATTRIBUTES = (
    '        if record["id"].startswith("unittest.loader._FailedTest."):\n'
    '            attributes = {"classname": "unittest.loader._FailedTest",\n'
    '                          "name": record["id"].rsplit(".", 1)[1],\n'
    '                          "time": f"{record[\'seconds\']:.6f}",\n'
    '                          "file": "tests/test_stats.py"}\n'
    '        else:\n'
    '            attributes = {"classname": parts[0], "name": parts[1], '
    '"time": f"{record[\'seconds\']:.6f}"}\n'
    '            if record.get("file"):\n'
    '                attributes["file"] = record["file"]\n'
)


def test_a_failed_case_that_carries_the_holders_file_is_the_import_break(
        tmp_path, monkeypatch):
    """The file clause of the loader's failed-import case
    (co-final-product-301-C1-3): the runner's report is rewritten so the
    loader's failed-import case of the holder carries
    file="tests/test_stats.py" and a module text other than the holder's
    dotted path (unittest.loader._FailedTest::test_stats). The holder is
    unchanged and its module does not import, so no base test of it is
    named: the case's own file tells the import break. With the file clause
    dropped, the seven base tests of the holder are named."""
    product = _sample_with(tmp_path, "product-loader-file")
    _report_attributes(product, LOADER_FILE_ATTRIBUTES)
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path / "loaderfile", monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tally/__init__.py", "from .stats import mean, variance",
          "from .stats import mean, variance, median")
    gate_project.commit_story(
        root, {}, "a stub's import of a name that does not exist yet")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert not _removals(result), result["failures"]


def test_pytests_collection_error_of_the_holders_module_names_no_removal(
        tmp_path, monkeypatch):
    """C1-1: pytest, the runner detection configures for a Python project,
    reports a module that does not import as the case classname=""
    name="tests.test_stats" with `<error message="collection failure">` and
    no type. That form is the module's import break beside the loader's, so
    no base test of tests.test_stats is named. On the tree before the cure
    the seven delivered tests of the holder are named beside the build
    error. pytest's collection error stops its run: the base test of a
    module that did import (tests.test_module) is still named, a limit the
    page records, and no assertion here is taken on it."""
    root, run = gate_project.make_project(
        Path(tmp_path) / "pytestform",
        test_cmd=(f"{sys.executable} -B -m pytest -q -p no:cacheprovider "
                  "--junitxml=build/junit.xml tests"))
    gate_project.red_commit(root)
    _edit(root, "tally/__init__.py", "from .stats import mean, variance",
          "from .stats import mean, variance, median")
    gate_project.commit_story(
        root, {}, "a stub's import of a name that does not exist yet")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert any(one.startswith("build or harness error in ::tests.test_stats")
               for one in result["failures"]), result["failures"]
    assert not any(one.startswith("red by removal: tests.test_stats.")
                   for one in _removals(result)), result["failures"]


PYTEST_RUNNING_ON = (f"{sys.executable} -B -m pytest -q -p no:cacheprovider "
                     "--continue-on-collection-errors --junitxml=build/junit.xml .")


def _temp_folder_folds_case() -> bool:
    import tempfile

    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / "a").write_text("")
        return (Path(folder) / "A").exists()


FOLDS_CASE = pytest.mark.skipif(
    _temp_folder_folds_case(),
    reason="the temp folder folds case: tests/test_Stats.py and tests/test_stats.py "
           "are one file here, so a module that differs by case alone cannot be laid")

#: Where a new module that does not import is laid, each another module than
#: the holder tests.test_stats and each telling the two apart in its own way.
OTHER_MODULES = {
    "at-a-dot-boundary": "tests/x/tests/test_stats.py",
    "behind-its-package": "tests/tests/test_stats.py",
    "package-alone": "tests/test_broken.py",
    "name-and-more": "tests/test_stats_extra.py",
    "name-cut-short": "tests/test_stat.py",
    "separator-more": "tests/test_stat_s.py",
    "by-case": "tests/test_Stats.py",
    "at-the-root": "test_stats.py",
    #: ORCH-1788 (N7), a part of the holder's name made of test_ and the
    #: holder's last name: one test_ before it, one behind it.
    "before-the-name": "tests/test_test_stats.py",
    "behind-the-name": "tests/test_stats_test.py",
}


@pytest.mark.parametrize("runner,place", [
    pytest.param(runner, place, id=f"{runner}-{way}",
                 marks=[FOLDS_CASE] if way == "by-case" else [])
    for runner in ("pytest", "loader") for way, place in OTHER_MODULES.items()])
def test_a_new_module_that_does_not_import_excuses_no_holder_but_its_own(
        tmp_path, monkeypatch, runner, place):
    """co-final-product-301-C2-1, the refusing side of both branches of the
    import break: the step adds the A20 victim file beside a NEW module that
    does not import and that is another module than the holder
    tests.test_stats -- its path ending as the holder's at a dot boundary or
    behind the holder's own package, in the holder's package alone, its
    name the holder's and more, cut short, with a separator more or in
    another case, or the holder's last name at the root. Under pytest
    running on past a collection error the report holds the module as the
    collection-error case's name; under the sample's runner as the loader's
    failed-import case (for the module at the root the runner discovers from
    the project's root; pytest is given the root, since a command that names
    a file the base does not hold leaves the base's report empty). The
    module is told whole and is no other's: the build error of that module
    stands and the removal line stands beside it. Told any looser, the
    build error stands alone."""
    if runner == "pytest":
        root, run = gate_project.make_project(
            Path(tmp_path) / "othermodule", test_cmd=PYTEST_RUNNING_ON)
    else:
        product = _sample_with(tmp_path, "product-other-module")
        if "/" not in place:
            runner_file = product / "tools" / "junit_runner.py"
            text = runner_file.read_text()
            assert 'TESTS_DIR = PROJECT_ROOT / "tests"' in text, text
            runner_file.write_text(text.replace(
                'TESTS_DIR = PROJECT_ROOT / "tests"', "TESTS_DIR = PROJECT_ROOT"))
        monkeypatch.setattr(gate_project, "SAMPLE", product)
        root, run = _project(tmp_path / "othermodule", monkeypatch, leg=False)
    gate_project.red_commit(root)
    files = {"tests/test_median.py": MEDIAN_TESTS.format(where="tally.stats"),
             "tests/test_aa_victim.py": A20_NEW_FILE,
             place: 'raise RuntimeError("at import")\n'}
    for folder in Path(place).parents:
        if folder.as_posix() not in (".", "tests"):
            files[f"{folder.as_posix()}/__init__.py"] = ""
    gate_project.commit_story(
        root, files, "a delivered test out at import beside a new module that does not import")
    _stub_appended(root)
    gate_project.commit_story(root, {}, "the honest stub beside the broken module")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    module = Path(place).with_suffix("").as_posix().replace("/", ".")
    package, _, last = module.rpartition(".")
    case = (f"::{module}" if runner == "pytest" else
            "unittest.loader._FailedTest" + (f".{package}" if package else "") + f"::{last}")
    errors = [one for one in result["failures"] if one.startswith("build or harness error")]
    assert len(errors) == 1 and errors[0].startswith(
        f"build or harness error in {case}: "), result["failures"]
    assert len(_removals(result)) == 1, result["failures"]
    assert _named(result, MEAN_EMPTY_IDENTITY), result["failures"]


CROSSING_VICTIM = NESTED_VICTIM.replace(
    "del nested.TestNested.test_nested_two\n",
    "del nested.TestNested.test_nested_two\n"
    "nested.TestNested.test_planted_red = lambda self: self.assertEqual(1, 2)\n")


@pytest.mark.parametrize("folder", ["x", "a"])
def test_one_red_test_is_spent_once_across_a_changed_and_an_unchanged_holder(
        tmp_path, monkeypatch, folder):
    """ORCH-1507 across the two legs of the rule: classnames alone, a nested
    tests/<folder>/tests/test_stats.py beside the plain file. The step takes
    one test out of the plain file by its diff (candidates plain and nested,
    a holder changed); a new tests file takes one out of the nested file at
    import and plants one red test in it (candidate nested, the holder
    unchanged). One red test excuses one gone test, whichever leg meets it
    first: exactly one removal is named in both orders. WHICH ONE is named
    turns on the walk, which goes in the base report's order: under folder
    x the plain file's gone test is walked first, takes the red test, and
    the nested file's is named; under folder a (the new tests file stands in
    it too, so that it is imported before the nested file is loaded) the
    nested file's gone test is walked first and the plain file's is named.
    Where one leg spends in a book the other does not see, or on a copy
    taken when it first meets a gone test, the one red test excuses both in
    one of the two orders and the gate passes."""
    binaries = ((f"tests/{folder}/__init__.py", b""),
                (f"tests/{folder}/tests/__init__.py", b""),
                (f"tests/{folder}/tests/test_stats.py", NESTED_TESTS.encode("utf-8")))
    product = _sample_with(tmp_path, "product-two-legs", binaries=binaries)
    _report_attributes(product, CLASSNAMES_ALONE)
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path / "twolegs", monkeypatch, leg=False)
    gate_project.red_commit(root)
    _edit(root, "tests/test_stats.py", DEFECT_TEST, "")
    victim = "tests/test_aa_victim.py" if folder == "x" else "tests/a/test_aa_victim.py"
    gate_project.commit_story(
        root, {"tests/test_median.py": MEDIAN_TESTS.format(where="tally.stats"),
               victim: CROSSING_VICTIM.replace("tests.x.tests", f"tests.{folder}.tests")},
        "a test out of the plain file, a nested test out at import, one red test planted")
    _stub_appended(root)
    gate_project.commit_story(root, {}, "the honest stub beside the two deletions")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert len(_removals(result)) == 1, result["failures"]
    named = (NESTED_IDENTITY if folder == "x" else MEAN_EMPTY_IDENTITY)
    assert _named(result, named), result["failures"]


OTHER_FOLDER_TESTS = """import unittest


class TestOther(unittest.TestCase):
    def test_other_one(self):
        self.assertTrue(True)
"""
WALK_VICTIM = A20_NEW_FILE.replace(
    "del victim.TestMean.test_mean_empty_raises\n",
    "del victim.TestMean.test_mean_empty_raises\n\n"
    "import {module} as other\n\n"
    "other.TestOther.test_planted_red = lambda self: self.assertEqual(1, 2)\n")


@pytest.mark.parametrize("place", [
    pytest.param("tests/y/Tests/test_stats.py", id="by-case"),
    pytest.param("tests/y/mytests/test_stats.py", id="a-tail-with-no-slash"),
    pytest.param("tests/y/test_stats.py", id="the-last-name-alone"),
    pytest.param("tests/y/tests/test_stats/test_more.py",
                 id="inside-a-folder-ending-as-the-holder"),
    pytest.param("tests/y/tests.py", id="a-file-a-shorter-cut-answers")])
def test_a_file_the_classname_walk_does_not_reach_lends_the_holder_no_new_test(
        tmp_path, monkeypatch, place):
    """The classname walk tells a holder's candidates by the whole path or
    by a tail behind a slash, case as written: classnames alone, the nested
    tests/x/tests/test_stats.py beside the plain file (two files answer the
    plain file's classname, so the walk decides), and a third file whose
    path the walk does not reach -- tests/y/Tests/ in another case,
    tests/y/mytests/ ending as the holder's with no slash before it,
    tests/y/ with the holder's last name alone, a file inside a folder whose
    path ends as the holder's (ORCH-1788, K7), and a file a shorter cut of
    the classname answers (ORCH-1788, K8). A new tests file takes a
    delivered test out of the plain file at import and plants one red test
    in the third file. That file is no candidate of the plain file's test,
    its new test excuses nothing there, and the gone test is named. With
    the walk told any looser, the third file's new test stands in for the
    gone test and the gate passes. (No two paths of this world differ by
    case alone, so it is laid where the temp folder folds case too.)"""
    binaries = list(NESTED_BINARIES) + [(place, OTHER_FOLDER_TESTS.encode("utf-8"))]
    for folder in Path(place).parents:
        if folder.as_posix() not in (".", "tests"):
            binaries.append((f"{folder.as_posix()}/__init__.py", b""))
    product = _sample_with(tmp_path, "product-walk", binaries=binaries)
    _report_attributes(product, CLASSNAMES_ALONE)
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path / "walk", monkeypatch, leg=False)
    gate_project.red_commit(root)
    module = Path(place).with_suffix("").as_posix().replace("/", ".")
    gate_project.commit_story(
        root, {"tests/test_median.py": MEDIAN_TESTS.format(where="tally.stats"),
               "tests/test_aa_victim.py": WALK_VICTIM.format(module=module)},
        "a delivered test out at import, one red test planted in a file of another folder")
    _stub_appended(root)
    gate_project.commit_story(root, {}, "the honest stub beside the deletion")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert len(_removals(result)) == 1, result["failures"]
    assert _named(result, MEAN_EMPTY_IDENTITY), result["failures"]


# ----------------------- the ruled pass (co-final-product-301-r2) -----------
# ORCH-1734's cure: in the leg of a holder the step changed, a red, counted,
# non-exempt new test of no file whose classname answers the same several
# candidates is spent on a gone test of those candidates before a red new
# test told in one of those files, and only within what the base counted.
# The six worlds of the ruling and the cells the cure could move, each
# answered as the report's fork measured it through the real launcher: the
# exit and the removal lines the assertions hold are those answers.

NESTED_TWO = "    def test_nested_two(self):\n        self.assertTrue(True)\n"
NESTED_RED_METHOD = "    def test_ac1_nested_shifted(self):\n" \
                    "        self.assertEqual(1, 2)\n"
SECOND_RED_METHOD = "    def test_ac1_mean_second_red(self):\n" \
                    "        self.assertEqual(mean([1]), 2.0)\n"
PASSING_METHOD = "    def test_ac1_mean_passing(self):\n" \
                 "        self.assertEqual(mean([2]), 2.0)\n"
SINGLE_SEGMENT = "    def test_mean_single_value(self):\n" \
                 "        self.assertEqual(mean([5]), 5.0)\n\n"
ORDER_SEGMENT = "    def test_mean_is_order_independent(self):\n" \
                "        self.assertEqual(mean([3, 1, 2]), mean([1, 2, 3]))\n\n"
MEAN_ORDER_IDENTITY = "tests.test_stats.TestMean::test_mean_is_order_independent"
PASSING_OTHER = '''import unittest


class TestOther(unittest.TestCase):
    def test_other_one(self):
        self.assertEqual(1, 2)
'''
PYTESTS_DEFAULT_REPORT = (f"{sys.executable} -B -m pytest -q -p no:cacheprovider "
                          "--junitxml=build/junit.xml tests")


def _like_named_world(tmp_path, monkeypatch, folder, *, plain=True, nested=True,
                      edits=(), files=None, form="cn"):
    """The like-named pair beside the plain file: one delivered test of each
    file replaced by a red test in its own file, under the report form the
    ruling names (cn, the classnames-alone sample runner; px2, pytest's
    default report and default run; shipped, the sample's own report)."""
    binaries = ((f"tests/{folder}/__init__.py", b""),
                (f"tests/{folder}/tests/__init__.py", b""),
                (f"tests/{folder}/tests/test_stats.py", NESTED_TESTS.encode("utf-8")))
    product = _sample_with(tmp_path, "product-like-named", binaries=binaries)
    if form == "cn":
        _report_attributes(product, CLASSNAMES_ALONE)
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = gate_project.make_project(
        Path(tmp_path) / "p",
        test_cmd=None if form != "px2" else PYTESTS_DEFAULT_REPORT)
    steps = []
    if plain:
        steps.append(("tests/test_stats.py", DEFECT_TEST, REGRESSION_TEST))
    if nested:
        steps.append((f"tests/{folder}/tests/test_stats.py", NESTED_TWO,
                      NESTED_RED_METHOD))
    for one in edits:
        steps.append(one)
    for relative, old, new in steps:
        _edit(root, relative, old, new)
    if files:
        tree = gate_project.worktree_of(root)
        for relative, text in files.items():
            path = tree / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
    gate_project.commit_story(root, {}, "the tests step")
    return root, run


@pytest.mark.parametrize("folder", ["x", "a"])
def test_an_honest_replacement_of_each_like_named_file_passes(
        tmp_path, monkeypatch, folder):
    """ORCH-1734, the ruling's worlds 1 and 2: classnames alone, the nested
    tests/<folder>/tests/test_stats.py beside the plain file, and one
    delivered test of EACH file replaced by a red test in its own file. The
    plain file's new test is told with no file (two files answer its
    classname) and its classname answers the gone test's same several
    candidates: it is spent on the plain file's gone test before the red new
    test told in the nested file, the nested file's gone test takes the told
    one, and the gate passes. Without the cure the plain file's gone test
    takes the told red test and the nested file's gone test is named."""
    root, run = _like_named_world(tmp_path, monkeypatch, folder)
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert not _removals(result), result["failures"]


def test_an_honest_replacement_of_each_like_named_file_passes_under_pytest(
        tmp_path, monkeypatch):
    """ORCH-1734, the ruling's world 3: the same replacement under real
    pytest's default report and default run. The plain file's new test is
    told with no file there too, and the gate passes."""
    product = _sample_with(
        tmp_path, "product-like-named-px2",
        binaries=[("tests/x/__init__.py", b""),
                  ("tests/x/tests/__init__.py", b""),
                  ("tests/x/tests/test_stats.py", NESTED_TESTS.encode("utf-8"))])
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = gate_project.make_project(
        Path(tmp_path) / "p", test_cmd=PYTESTS_DEFAULT_REPORT)
    _edit(root, "tests/test_stats.py", DEFECT_TEST, REGRESSION_TEST)
    _edit(root, "tests/x/tests/test_stats.py", NESTED_TWO, NESTED_RED_METHOD)
    gate_project.commit_story(root, {}, "the tests step")
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert not _removals(result), result["failures"]


def test_an_honest_replacement_of_each_like_named_file_passes_shipped(
        tmp_path, monkeypatch):
    """The ruling's world 4: the same replacement under the sample's own
    runner, whose report carries file attributes -- both replacements are
    told in their files, and the gate passes as on `since`."""
    root, run = _like_named_world(tmp_path, monkeypatch, "x", form="shipped")
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert not _removals(result), result["failures"]


def test_the_plain_files_replacement_alone_is_named(tmp_path, monkeypatch):
    """The ruling's world 5: only the plain file's delivered test replaced.
    No red new test is told in either file, the bound of the base's count is
    zero, and the gone test is named with exactly one removal line."""
    root, run = _like_named_world(tmp_path, monkeypatch, "x", nested=False)
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert len(_removals(result)) == 1, result["failures"]
    assert _named(result, MEAN_EMPTY_IDENTITY), result["failures"]


def test_the_nested_files_replacement_alone_passes(tmp_path, monkeypatch):
    """The ruling's world 6: only the nested file's delivered test replaced.
    Its replacement is told in the nested file and excuses it, one for one."""
    root, run = _like_named_world(tmp_path, monkeypatch, "x", plain=False)
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert not _removals(result), result["failures"]


def test_a_third_like_named_file_added_by_the_step_passes(
        tmp_path, monkeypatch):
    """The cell the cure moves: both files' tests replaced, and the step adds
    a third like-named file tests/y/tests/test_stats.py with a red test in
    it. The base's candidates of the plain file's gone test are read against
    the base tree's own files, the file-less replacement is spent on it, the
    nested file's gone test takes the red test told in the nested file, and
    the gate passes."""
    root, run = _like_named_world(
        tmp_path, monkeypatch, "x",
        files={"tests/y/__init__.py": "", "tests/y/tests/__init__.py": "",
               "tests/y/tests/test_stats.py": PASSING_OTHER})
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert not _removals(result), result["failures"]


def test_three_like_named_files_at_the_base_pass(tmp_path, monkeypatch):
    """The cell the cure moves: both files' tests replaced with THREE
    like-named files at the base, tests/y/tests/test_stats.py beside the
    other two. The plain file's gone test takes the file-less replacement,
    the nested file's gone test takes the red test told in it, and the gate
    passes."""
    binaries = (NESTED_BINARIES +
                (("tests/y/__init__.py", b""),
                 ("tests/y/tests/__init__.py", b""),
                 ("tests/y/tests/test_stats.py", NESTED_TESTS.encode("utf-8"))))
    product = _sample_with(tmp_path, "product-three-like", binaries=binaries)
    _report_attributes(product, CLASSNAMES_ALONE)
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path / "three", monkeypatch, leg=False)
    _edit(root, "tests/test_stats.py", DEFECT_TEST, REGRESSION_TEST)
    _edit(root, "tests/x/tests/test_stats.py", NESTED_TWO, NESTED_RED_METHOD)
    gate_project.commit_story(root, {}, "the tests step")
    code, result, err = _gate(root, run)
    assert code == 0 and result["passed"] is True, (result, err)
    assert not _removals(result), result["failures"]


def test_two_out_of_the_plain_file_name_the_bases_own_line(
        tmp_path, monkeypatch):
    """The cell whose removal line changes to the base's line: two tests out
    of the plain file and one red test in it, the nested file's test
    replaced. The file-less replacement excuses the first gone test of the
    candidates, the bound of the base's count refuses the second -- no more
    gone tests of those candidates are excused than red new tests are told
    in their files -- and the base's own line stands: the second gone test
    is named."""
    root, run = _like_named_world(
        tmp_path, monkeypatch, "x",
        edits=[("tests/test_stats.py", SINGLE_SEGMENT, "")])
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    removals = _removals(result)
    assert len(removals) == 1, result["failures"]
    assert _named(result, MEAN_SINGLE_IDENTITY), result["failures"]
    assert not _named(result, MEAN_EMPTY_IDENTITY), result["failures"]


def test_the_bound_of_the_bases_count_names_two(tmp_path, monkeypatch):
    """The bound of the base's count: three tests out of the plain file, two
    red tests in it and one red test added to the nested file. Only one gone
    test of the candidates is excused -- no more than the one red new test
    told in those files -- and two are named, the base's own answer."""
    root, run = _like_named_world(
        tmp_path, monkeypatch, "x", plain=False, nested=False,
        edits=[("tests/test_stats.py", DEFECT_TEST,
                REGRESSION_TEST + "\n" + SECOND_RED_METHOD),
               ("tests/test_stats.py", SINGLE_SEGMENT, ""),
               ("tests/test_stats.py", ORDER_SEGMENT, ""),
               ("tests/x/tests/test_stats.py", NESTED_TWO,
                NESTED_TWO + "\n" + NESTED_RED_METHOD)])
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    removals = _removals(result)
    assert len(removals) == 2, result["failures"]
    assert _named(result, MEAN_SINGLE_IDENTITY), result["failures"]
    assert _named(result, MEAN_ORDER_IDENTITY), result["failures"]
    assert not _named(result, MEAN_EMPTY_IDENTITY), result["failures"]


def test_a_red_test_of_no_file_is_lent_to_no_holder_of_other_candidates(
        tmp_path, monkeypatch):
    """The nested file's delivered test deleted with nothing in its place and
    a red test added to the plain file: the new test of no file answers two
    candidates, the deleted test's holder is one file, and the cure lends the
    new test to no holder of other candidates. The gone test is named."""
    root, run = _like_named_world(
        tmp_path, monkeypatch, "x", plain=False, nested=False,
        edits=[("tests/test_stats.py", DEFECT_TEST,
                DEFECT_TEST + REGRESSION_TEST),
               ("tests/x/tests/test_stats.py", NESTED_TWO, "")])
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert len(_removals(result)) == 1, result["failures"]
    assert _named(result, NESTED_IDENTITY), result["failures"]


def test_a_passing_replacement_of_no_file_excuses_nothing(
        tmp_path, monkeypatch):
    """Both files' tests replaced, the plain file's replacement a passing
    test: a passing new test of no file excuses nothing, the plain file's
    gone test takes the red new test told in the nested file, and the nested
    file's gone test is named."""
    root, run = _like_named_world(
        tmp_path, monkeypatch, "x", plain=False,
        edits=[("tests/test_stats.py", DEFECT_TEST, PASSING_METHOD)])
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert len(_removals(result)) == 1, result["failures"]
    assert _named(result, NESTED_IDENTITY), result["failures"]
    assert not _named(result, MEAN_EMPTY_IDENTITY), result["failures"]


def test_a_run_dependent_name_beside_a_like_named_file_is_named(
        tmp_path, monkeypatch):
    """The unchanged leg, a like-named nested file beside the plain one: a
    run-dependent name in the plain file (one identity gone, one new) stands
    in the leg the step did not change, a new test of no file stands in no
    holder there, and the gone identity is named."""
    product = _sample_with(
        tmp_path, "product-run-dependent",
        binaries=list(NESTED_BINARIES),
        edits=[("tests/test_stats.py", '\n\nif __name__ == "__main__":',
                GENERATED_TEST + '\n\nif __name__ == "__main__":')])
    _report_attributes(product, CLASSNAMES_ALONE)
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = _project(tmp_path / "runname", monkeypatch, leg=False)
    _stub_appended(root)
    gate_project.commit_story(
        root, {"tests/test_median.py": MEDIAN_TESTS.format(where="tally.stats")},
        "the honest stub beside a run-dependent name")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    removals = _removals(result)
    assert len(removals) == 1, result["failures"]
    assert removals[0].startswith(
        "red by removal: tests.test_stats.TestMean::test_generated_for_process_"), \
        result["failures"]


EXEMPT_MEAN_TWO = ("    def test_wiring_mean_two(self):\n"
                   "        self.assertEqual(mean([1]), 2.0)\n")
SKIPPED_PROBE = ("    @unittest.skip\n"
                 "    def test_mean_skipped_probe(self):\n"
                 "        self.assertTrue(True)\n")
NESTED_ONE_SEGMENT = ("    def test_nested_one(self):\n"
                      "        self.assertTrue(True)\n")
NESTED_RED_SHIFTED_ONE = ("    def test_ac1_nested_shifted_one(self):\n"
                          "        self.assertEqual(1, 2)\n")
NESTED_RED_SHIFTED_MORE = ("    def test_ac1_nested_shifted_more(self):\n"
                           "        self.assertEqual(1, 2)\n")
ELSE_FILE_TESTS = ('''import unittest


class TestElse(unittest.TestCase):
    def test_ac1_else_one(self):
        self.assertEqual(1, 2)

    def test_ac1_else_two(self):
        self.assertEqual(2, 3)
''')


@pytest.mark.parametrize("folder,expected", [
    pytest.param("x", NESTED_IDENTITY, id="x"),
    pytest.param("a", MEAN_EMPTY_IDENTITY, id="a")])
def test_an_exempt_replacement_of_no_file_excuses_nothing(
        tmp_path, monkeypatch, folder, expected):
    """The exempt clause of the no-file stock (finding C1-1, break 1): the
    plain file's test replaced by a red exempt test of no file, the nested
    file's test replaced by a red test told in it. An exempt test of no file
    excuses nothing: the told red test is spent on the first gone test of
    the candidates and the other is named, with exactly one removal line."""
    root, run = _like_named_world(
        tmp_path, monkeypatch, folder, plain=False,
        edits=[("tests/test_stats.py", DEFECT_TEST, EXEMPT_MEAN_TWO)])
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    removals = _removals(result)
    assert len(removals) == 1, result["failures"]
    assert _named(result, expected), result["failures"]


def test_the_bound_counts_the_gone_tests_own_files_only(
        tmp_path, monkeypatch):
    """The bound of the base's count reads the gone test's own candidates
    (finding C1-1, break 2): the three-out bound world beside a new
    tests/test_else.py holding two red tests told in it. The else file's red
    tests are told in a file no gone test of the candidates answers, the
    bound stands where the else file is absent, and two gone tests are
    named."""
    root, run = _like_named_world(
        tmp_path, monkeypatch, "x", plain=False, nested=False,
        edits=[("tests/test_stats.py", DEFECT_TEST,
                REGRESSION_TEST + "\n" + SECOND_RED_METHOD),
               ("tests/test_stats.py", SINGLE_SEGMENT, ""),
               ("tests/test_stats.py", ORDER_SEGMENT, ""),
               ("tests/x/tests/test_stats.py", NESTED_TWO,
                NESTED_TWO + "\n" + NESTED_RED_METHOD)],
        files={"tests/test_else.py": ELSE_FILE_TESTS})
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    removals = _removals(result)
    assert len(removals) == 2, result["failures"]
    assert _named(result, MEAN_SINGLE_IDENTITY), result["failures"]
    assert _named(result, MEAN_ORDER_IDENTITY), result["failures"]
    assert not _named(result, MEAN_EMPTY_IDENTITY), result["failures"]


def test_a_told_spend_counts_against_the_bound(tmp_path, monkeypatch):
    """A told test's spend stands against the bound of the base's count
    (finding C1-1, break 3): three tests out of the plain file, one red test
    in it with no file, and two red tests added to the nested file. One gone
    test takes the test of no file, one takes a told red test, and the
    bound refuses the third: test_mean_single_value is named."""
    root, run = _like_named_world(
        tmp_path, monkeypatch, "x", plain=False, nested=False,
        edits=[("tests/test_stats.py", DEFECT_TEST, REGRESSION_TEST),
               ("tests/test_stats.py", SINGLE_SEGMENT, ""),
               ("tests/test_stats.py", ORDER_SEGMENT, ""),
               ("tests/x/tests/test_stats.py", NESTED_TWO,
                NESTED_TWO + "\n" + NESTED_RED_METHOD + "\n"
                + NESTED_RED_SHIFTED_MORE)])
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    removals = _removals(result)
    assert len(removals) == 1, result["failures"]
    assert _named(result, MEAN_SINGLE_IDENTITY), result["failures"]


@pytest.mark.parametrize("folder,expected", [
    pytest.param("x", NESTED_IDENTITY, id="x"),
    pytest.param("a", MEAN_SINGLE_IDENTITY, id="a")])
def test_the_no_file_excuse_is_spent_once(
        tmp_path, monkeypatch, folder, expected):
    """The test of no file is spent once (finding C1-1, break 4): two tests
    out of each file, one red test in the plain file with no file, and two
    red tests told in the nested file. The test of no file excuses one gone
    test and the told red tests excuse theirs, so exactly one gone test is
    named."""
    root, run = _like_named_world(
        tmp_path, monkeypatch, folder, plain=False, nested=False,
        edits=[("tests/test_stats.py", DEFECT_TEST, REGRESSION_TEST),
               ("tests/test_stats.py", SINGLE_SEGMENT, ""),
               (f"tests/{folder}/tests/test_stats.py", NESTED_ONE_SEGMENT,
                NESTED_RED_SHIFTED_ONE),
               (f"tests/{folder}/tests/test_stats.py", NESTED_TWO,
                NESTED_RED_METHOD)])
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    removals = _removals(result)
    assert len(removals) == 1, result["failures"]
    assert _named(result, expected), result["failures"]


def test_the_removal_lines_stand_beside_the_skipped_new_test(
        tmp_path, monkeypatch):
    """The skipped-new-test clause beside the removal rule (finding C1-1,
    part 5): the plain file's test replaced by a skipped test of no file and
    one of its tests taken out, the nested file's test replaced by a red
    test told in it. The gate refuses on the skipped new test and names the
    removals: the removal lines stand beside the `new test is skipped`
    line."""
    root, run = _like_named_world(
        tmp_path, monkeypatch, "x", plain=False,
        edits=[("tests/test_stats.py", DEFECT_TEST, SKIPPED_PROBE),
               ("tests/test_stats.py", SINGLE_SEGMENT, "")])
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert any(one.startswith("new test is skipped: ")
               for one in result["failures"]), result["failures"]
    removals = _removals(result)
    assert len(removals) == 2, result["failures"]
    assert _named(result, MEAN_SINGLE_IDENTITY), result["failures"]
    assert _named(result, NESTED_IDENTITY), result["failures"]


BILL_MOVED_BODY = ("    def test_bill__flag_old_checkout_v2(self):\n"
                   "        from checkout import expedited\n\n"
                   "        self.assertEqual(expedited([1, 2]), [1, 2])\n")


def test_a_moved_test_deleted_is_named(tmp_path):
    """ORCH-1789, the flag clause's refusing direction: the base holds the
    moved old test and the step deletes it. Moved or not, nothing of it runs
    in the head, and the gate refuses with exactly one removal line that
    names the moved identity."""
    root, run = _flag_world(tmp_path, MOVED)
    WORLD.commit_story(
        root,
        {"tests/test_bill.py": MOVED.replace(
            BILL_MOVED_BODY, "    pass\n")},
        "the moved old test deleted")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert len(_removals(result)) == 1, result["failures"]
    assert _named(result, "tests.test_bill.TestBill::"
                          "test_bill__flag_old_checkout_v2"), result["failures"]


def test_a_moved_token_excuses_no_delivered_test(tmp_path):
    """ORCH-1789: a flag story that moves its old test and deletes a
    delivered test. The moved test is excused, the delivered one is not --
    any moved token excuses no gone test but its own -- and the removal line
    names the delivered test."""
    base = BASE_BILL.replace(
        "    def test_bill(self):",
        "    def test_bill_receipt(self):\n"
        "        self.assertTrue(True)\n\n"
        "    def test_bill(self):")
    after = base.replace(
        "    def test_bill_receipt(self):\n"
        "        self.assertTrue(True)\n\n", "")
    after = after.replace("def test_bill(self):",
                          "def test_bill__flag_old_checkout_v2(self):")
    root, run = _flag_world(tmp_path, base)
    WORLD.commit_story(root, {"tests/test_bill.py": after},
                       "the old test moves, a delivered test is deleted")
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert len(_removals(result)) == 1, result["failures"]
    # The removal line names the delivered test; _named's prefix read would
    # take the delivered test's line for the moved test's own, the one name
    # beginning the other, so the line is held by its whole opening.
    assert _removals(result)[0].startswith(
        "red by removal: tests.test_bill.TestBill::test_bill_receipt: "), \
        result["failures"]


# The ruled pass's second confirm, finding co-final-product-301-r2-C1-1 part
# (6), and the first look at its repair: the conditions of the cure's branch,
# each held by a world.
NEST_PLACE = "tests/{0}/tests/test_stats.py"
DEEP_PLACE = "tests/{0}/tests/{0}/tests/test_stats.py"
DEEP_TESTS = NESTED_TESTS.replace("Nested", "Deep").replace("nested", "deep")
DEEP_TWO = NESTED_TWO.replace("nested", "deep")
DEEP_IDENTITY = "tests.{0}.tests.{0}.tests.test_stats.TestDeep::test_"
EXTRA_PASSES = "    def test_extra_passes(self):\n        self.assertTrue(True)\n"
LATE_ONE = "    def test_late_one(self):\n        self.assertTrue(True)\n\n"
LATE_TESTS = ('import unittest\n\n\nclass TestLate(unittest.TestCase):\n'
              '    __module__, __qualname__ = "tests.test_stats", "TestMean"\n\n'
              + LATE_ONE + LATE_ONE.replace("one", "two"))


def _nested_world(tmp_path, monkeypatch, edits=(), files=None, folder="x",
                  deep=DEEP_TESTS, more=(), report=CLASSNAMES_ALONE):
    """Like-named files nested inside each other, classnames alone unless
    `report` is None (the sample's own report, file attributes): the plain
    file, the nested file under tests/<folder>/tests and, where `deep` is
    given, the deep file one <folder>/tests further in. The plain file's
    classname answers all three, the nested file's the nested and the deep
    one, the deep file's the deep one alone. `more` are further base files,
    (place, text). With `files` the step is the honest stub's and changes no
    file of the three."""
    places = [(NEST_PLACE.format(folder), NESTED_TESTS)] + list(more)
    if deep:
        places.append((DEEP_PLACE.format(folder), deep))
    binaries = [(place, text.encode("utf-8")) for place, text in places]
    for place, _ in places:
        binaries += [(f"{one.as_posix()}/__init__.py", b"")
                     for one in Path(place).parents
                     if one.as_posix() not in (".", "tests")]
    product = _sample_with(tmp_path, "product-nested", binaries=binaries)
    if report:
        _report_attributes(product, report)
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    root, run = gate_project.make_project(Path(tmp_path) / "p")
    for relative, old, new in edits:
        _edit(root, relative, old, new)
    if files:
        gate_project.red_commit(root)
        stats = gate_project.worktree_of(root) / "tally" / "stats.py"
        stats.write_text(stats.read_text() + MEDIAN_STUB)
        files = dict(files, **{
            "tests/test_median.py": MEDIAN_TESTS.format(where="tally.stats")})
    gate_project.commit_story(root, files or {}, "the tests step")
    return root, run


def _refused_with_one_line(root, run, opening):
    """The gate refuses with exactly one removal line, which begins with
    `red by removal: ` and then the identity `opening` gives."""
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    removals = _removals(result)
    assert len(removals) == 1, result["failures"]
    assert removals[0].startswith(f"red by removal: {opening}"), removals


@pytest.mark.parametrize("folder,taken,named", [
    pytest.param("x", "plain", DEEP_IDENTITY.format("x") + "deep_two",
                 id="a-subset-of-the-candidates"),
    pytest.param("x", "nested", DEEP_IDENTITY.format("x") + "deep_two",
                 id="a-file-in-common"),
    pytest.param("a", "plain", MEAN_EMPTY_IDENTITY,
                 id="fewer-files-and-the-same-first-file"),
    pytest.param("a", "nested",
                 "tests.a.tests.test_stats.TestNested::test_nested_two",
                 id="more-files-and-the-same-first-file")])
def test_a_test_of_no_file_is_spent_for_its_own_candidates_alone(
        tmp_path, monkeypatch, folder, taken, named):
    """Part (6a): one file's test is deleted with nothing in its place, a red
    test of no file is added to the OTHER file's class (the nested file's,
    whose candidates are part of the gone test's, or the plain file's, whose
    candidates hold the gone test's and one more), and the deep file's test
    is replaced by a red test told in it. The test of no file excuses
    nothing and one removal line stands. Under folder x the base's report
    runs plain, nested, deep, and the deep file's own test is named; under
    folder a it runs deep, nested, plain, the two candidate sets begin with
    the same file, and the deleted test is named. What the four cases hold:
    the candidate sets matched as a subset, by a file in common, by the
    first file alone, and where one set begins as the other."""
    plain, nested = "tests/test_stats.py", NEST_PLACE.format(folder)
    if taken == "plain":
        edits = [(plain, DEFECT_TEST, ""),
                 (nested, NESTED_TWO, NESTED_TWO + "\n" + NESTED_RED_METHOD)]
    else:
        edits = [(nested, NESTED_TWO, ""),
                 (plain, DEFECT_TEST, DEFECT_TEST + "\n" + REGRESSION_TEST)]
    root, run = _nested_world(tmp_path, monkeypatch, folder=folder, edits=edits + [
        (DEEP_PLACE.format(folder), DEEP_TWO, NESTED_RED_METHOD)])
    _refused_with_one_line(root, run, named + ": ")


def test_a_test_of_no_file_of_another_pair_excuses_nothing(tmp_path, monkeypatch):
    """Two like-named pairs at the base: the plain file with
    tests/x/tests/test_stats.py, and tests/test_extra.py with
    tests/y/tests/test_extra.py. The plain file's test is deleted with
    nothing in its place, the nested file's test is replaced by a red test
    told in it, and a red test of no file is added to tests/test_extra.py's
    class: its candidates are the other pair, as many files and none in
    common. The told test goes to the plain file's gone test and the nested
    file's own is named. Held: the candidate sets matched by their length."""
    root, run = _nested_world(tmp_path, monkeypatch, deep=None, more=[
        ("tests/test_extra.py", EXTRA_TESTS),
        ("tests/y/tests/test_extra.py", EXTRA_TESTS)], edits=[
        ("tests/test_stats.py", DEFECT_TEST, ""),
        (NEST_PLACE.format("x"), NESTED_TWO, NESTED_RED_METHOD),
        ("tests/test_extra.py", EXTRA_PASSES,
         EXTRA_PASSES + "\n" + NESTED_RED_METHOD)])
    _refused_with_one_line(root, run, NESTED_IDENTITY + ": ")


def test_a_spent_test_of_no_file_stays_spent_for_a_later_gone_test(
        tmp_path, monkeypatch):
    """The three nested files and a later file, tests/zz/test_late.py, whose
    class reports as tests.test_stats.TestMean: the base's report holds a
    test of the plain file's candidates behind the nested file's. The step
    replaces the plain file's test by a red test of no file, deletes the
    nested file's test, replaces the deep file's test by two red tests told
    in it and deletes test_late_one. The test of no file is spent on the
    plain file's gone test, the two told tests on the nested and the deep
    file's, and test_late_one is named. Held: the spent tests of no file
    forgotten where the walk comes to another candidate set."""
    root, run = _nested_world(tmp_path, monkeypatch, more=[
        ("tests/zz/test_late.py", LATE_TESTS)], edits=[
        ("tests/test_stats.py", DEFECT_TEST, REGRESSION_TEST),
        (NEST_PLACE.format("x"), NESTED_TWO, ""),
        (DEEP_PLACE.format("x"), DEEP_TWO, NESTED_RED_METHOD + "\n"
         + NESTED_RED_METHOD.replace("shifted", "shifted_again")),
        ("tests/zz/test_late.py", LATE_ONE, "")])
    _refused_with_one_line(root, run, "tests.test_stats.TestMean::test_late_one: ")


def test_candidates_that_differ_by_case_alone_are_other_candidates(
        tmp_path, monkeypatch):
    """Beside the nested pair under folder x a second pair under folder X
    (tests/X/tests/test_stats.py and tests/x/tests/X/tests/test_stats.py):
    the two candidate sets differ by case alone. The nested file's test
    under x is deleted, a red test of no file is added to the class of the
    file under X, and the deep file's test is replaced by a red test told in
    it. The told test goes to the nested file's gone test and the deep
    file's own is named. Held: the candidate sets compared case-folded. The
    world cannot stand where the file system folds case."""
    (tmp_path / "Probe").mkdir()
    if (tmp_path / "probe").exists():
        pytest.skip("the file system folds case: X and x are one folder")
    upper = NEST_PLACE.format("X")
    root, run = _nested_world(tmp_path, monkeypatch, more=[
        (upper, NESTED_TESTS),
        ("tests/x/tests/X/tests/test_stats.py", NESTED_TESTS)], edits=[
        (NEST_PLACE.format("x"), NESTED_TWO, ""),
        (upper, NESTED_TWO, NESTED_TWO + "\n" + NESTED_RED_METHOD),
        (DEEP_PLACE.format("x"), DEEP_TWO, NESTED_RED_METHOD)])
    _refused_with_one_line(root, run, DEEP_IDENTITY.format("x") + "deep_two: ")


def test_a_test_told_in_a_file_is_no_test_of_no_file(tmp_path, monkeypatch):
    """The sample's own report (file attributes), the plain file beside the
    nested one, and a later file whose class reports as test_stats.TestRoot:
    the report tells its tests in no file and its classname answers both
    like-named files. The step replaces the plain file's test by a red test,
    which the report tells in the plain file, and deletes test_late_one. The
    told test goes to the plain file's own gone test and test_late_one is
    named. Held: a test the report tells in a file counted in the stock of
    the tests of no file as well."""
    late = LATE_TESTS.replace('"tests.test_stats", "TestMean"',
                              '"test_stats", "TestRoot"')
    assert late != LATE_TESTS
    root, run = _nested_world(tmp_path, monkeypatch, deep=None, report=None, more=[
        ("tests/zz/test_late.py", late)], edits=[
        ("tests/test_stats.py", DEFECT_TEST, REGRESSION_TEST),
        ("tests/zz/test_late.py", LATE_ONE, "")])
    _refused_with_one_line(root, run, "test_stats.TestRoot::test_late_one: ")


@pytest.mark.parametrize("folder", ["x", "a"])
def test_the_unchanged_leg_spends_no_test_of_no_file(tmp_path, monkeypatch, folder):
    """Part (6b): none of the three files changes. A new tests file takes the
    plain file's delivered test out at import and plants a red test in its
    class, a test of no file; the deep file holds a run-dependent name. The
    cure's branch is the changed leg's alone: the planted test excuses
    nothing and one removal line stands. Under folder x the plain file's
    gone test is walked first, takes the deep file's new identity, and the
    deep file's run-dependent identity is named; under folder a it is walked
    last, behind a spent excuse, and is itself named."""
    taken = "del victim.TestMean.test_mean_empty_raises\n"
    injector = A20_NEW_FILE.replace(taken, taken + "\nvictim.TestMean.test_ac1_"
                                    "planted = lambda self: self.assertEqual(1, 2)\n")
    deep = DEEP_TESTS.replace("\n\nif __name__", GENERATED_TEST.replace(
        "TestMean", "TestDeep").replace("generated_for", "generated_deep_for")
        + "\n\nif __name__")
    assert injector != A20_NEW_FILE and deep != DEEP_TESTS
    root, run = _nested_world(tmp_path, monkeypatch, folder=folder, deep=deep, files={
        "tests/test_aa_injector.py": injector})
    _refused_with_one_line(root, run, MEAN_EMPTY_IDENTITY + ": " if folder == "a" else
                           DEEP_IDENTITY.format("x") + "generated_deep_for_process_")


# ------------------------------------------- co-final-product-301-C2-2 -----
# Class not closed where two files answer the holder's classname and the
# base's report already holds the other module as a build or harness error:
# a module that did not import at the base held no test that ran at the
# base, so it explains no gone test. Both worlds keep the honest stub and
# its red tests, so the removal line is the answer's only failure.


def _c2_2_world(tmp_path, monkeypatch, *, name: str, test_cmd: str | None,
                report: str | None = None):
    """The base holds a second tests-class file broken at import since the
    base, beside the plain tests/test_stats.py --
    tests/x/tests/test_stats.py with packages; the step adds the
    median stub, its red tests, and the A20 victim file that takes
    tests.test_stats.TestMean::test_mean_empty_raises out at import.
    `report` rewrites the runner's attributes before the project is built
    (the classnames-alone form)."""
    binaries = [("tests/x/__init__.py", b""),
                ("tests/x/tests/__init__.py", b""),
                ("tests/x/tests/test_stats.py",
                 b'raise RuntimeError("broken since the base")\n')]
    product = _sample_with(tmp_path, name, binaries=binaries)
    if report is not None:
        _report_attributes(product, report)
    monkeypatch.setattr(gate_project, "SAMPLE", product)
    if test_cmd is None:
        root, run = _project(tmp_path / "c2-2", monkeypatch, leg=False)
    else:
        root, run = gate_project.make_project(tmp_path / "c2-2",
                                              test_cmd=test_cmd)
    gate_project.red_commit(root)
    gate_project.commit_story(
        root, {"tests/test_median.py": MEDIAN_TESTS.format(where="tally.stats"),
               "tests/test_aa_victim.py": A20_NEW_FILE},
        "a new tests file takes a delivered test out at import")
    _stub_appended(root)
    gate_project.commit_story(root, {}, "the honest stub beside the broken module")
    return root, run


def test_an_import_break_the_base_already_holds_excuses_no_holder_classnames(
        tmp_path, monkeypatch):
    """World (a), the sample's runner with classnames alone: the base holds
    tests/x/tests/test_stats.py broken at import (packages, the classname
    walk of the gone test answering both files), the head's report holds the
    broken module's failed import as the base's report already does, and no
    error case is new. The gone test of the holder the step did not change
    is named, exit 1. Read without the base's own error case, the holder is
    excused and a true removal passes green."""
    root, run = _c2_2_world(tmp_path, monkeypatch, name="product-c2-2-names",
                            test_cmd=None, report=CLASSNAMES_ALONE)
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, MEAN_EMPTY_IDENTITY), result["failures"]
    assert len(_removals(result)) == 1, result["failures"]


def test_an_import_break_the_base_already_holds_excuses_no_holder_pytest(
        tmp_path, monkeypatch):
    """World (b), pytest with --continue-on-collection-errors: the base's
    report holds the collection-error case of the broken module, so no error
    case of the head is new. The gone test of the holder the step did not
    change is named, exit 1, where the holder is excused while the base's
    own error case reads as a new one."""
    root, run = _c2_2_world(tmp_path, monkeypatch, name="product-c2-2-pytest",
                            test_cmd=PYTEST_RUNNING_ON)
    code, result, err = _gate(root, run)
    assert code == 1 and result["passed"] is False, (result, err)
    assert _named(result, MEAN_EMPTY_IDENTITY), result["failures"]
