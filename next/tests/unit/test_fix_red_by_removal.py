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
