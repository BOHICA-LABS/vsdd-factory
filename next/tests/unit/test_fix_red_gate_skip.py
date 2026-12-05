"""ORCH-528: the red gate's first freeze names a skipped new test as a
failure of its own, as the re-freeze does. Every form is measured with the
builders of ``tests/unit/test_gate_red.py`` and ``tests/unit/test_gate_refreeze.py``
(stand-in reports: the sample's own junit runner is the test command; nothing
of a real project is run and no session is started).

Measured on the base b6dd1edb before the change (round fix-red-gate-skip,
2026-12-05): the leg's case (one red, one skipped) PASSED and froze the
skipped test; a skipped ``green_by_design`` beside a red test froze it too;
both skipped failed with ``no red test`` alone; a skipped base test was
never counted; the re-freeze refused a skipped frozen test. Here the first
four are held against the rule of ORCH-528 and the last two against the
bound: with no skipped new test the gate answers as on the base."""

import json
from pathlib import Path

from tests.unit import gate_project
from tests.unit.gate_project import STORY, run_gate
from tests.unit.test_gate_refreeze import refreeze, setup_red

IMPL = gate_project.IMPLEMENTER

RED_LINE = "    def test_one_red(self):\n        assert False\n"
PASS_LINE = "    def test_one_passes(self):\n        assert True\n"
SKIP_LINE = (
    "    @unittest.skip('mypy binary absent in this env')\n"
    "    def test_one_skipped(self):\n        assert False\n"
)
SKIP_SECOND = (
    "    @unittest.skip('mypy binary absent in this env')\n"
    "    def test_two_skipped(self):\n        assert False\n"
)
SKIP_EXEMPT = (
    "    @unittest.skip('mypy binary absent in this env')\n"
    "    def test_skipped_GREEN_BY_DESIGN(self):\n        assert False\n"
)
PRE_SKIPPED = (
    "import unittest\n\n\nclass TestPre(unittest.TestCase):\n"
    "    def test_always_passes(self):\n        assert True\n\n"
    "    @unittest.skip('absent at base')\n"
    "    def test_pre_skipped(self):\n        assert False\n"
)


def _tests_file(body: str) -> str:
    return (
        '"""The story\'s new tests: red first, the freeze at the red gate."""\n\n'
        "import unittest\n\nfrom tally.blade import sharpen\n\n\n"
        "class TestSharp(unittest.TestCase):\n" + body +
        "\n\nif __name__ == '__main__':\n    unittest.main()\n"
    )


def _red(tmp_path, body: str, *, product_extra: str | None = None):
    """A project whose story commits the given tests; optionally a test file
    that already stood in the base (copied into the product before it is
    committed, so the base report holds it)."""
    saved = gate_project.SAMPLE
    if product_extra is not None:
        import shutil

        product = Path(tmp_path) / "product"
        shutil.copytree(gate_project.SAMPLE, product,
                        ignore=shutil.ignore_patterns(".git"))
        (product / "tests" / "test_pre.py").write_text(product_extra, encoding="utf-8")
        gate_project.SAMPLE = product
    try:
        root, run = gate_project.make_project(Path(tmp_path) / "proj")
    finally:
        gate_project.SAMPLE = saved
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_WITH_STUB,
                                     "tests/test_blade.py": _tests_file(body)}, "red commit")
    env = gate_project.env_with(root, IMPL)
    code, result, _err = run_gate(root, "gate", "red", "--story", STORY, "--run", run, env=env)
    return root, code, result


def _record(result) -> dict:
    return json.loads(Path(result["evidence"]).read_text())


def test_leg_skipped_new_test_fails_and_freezes_nothing(tmp_path):
    """The leg's case: one red and one skipped new test. The gate fails the
    first freeze and names the skipped test; no frozen set is written."""
    _root, code, result = _red(tmp_path, RED_LINE + SKIP_LINE)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert result["ok"] is True
    assert any(
        "new test is skipped: tests.test_blade.TestSharp::test_one_skipped: "
        "it cannot be judged; make it run or take it out" in one
        for one in result["failures"]
    ), result["failures"]
    record = _record(result)
    assert record["passed"] is False
    assert not record.get("frozen"), "a failing measurement freezes nothing"
    assert not record.get("tests")
    assert result["metrics"]["skipped"] == 1


def test_all_skipped_names_each_beside_no_red_test(tmp_path):
    """Two new tests, both skipped: one line a test, beside ``no red test``."""
    _root, code, result = _red(tmp_path, SKIP_LINE + SKIP_SECOND)
    assert code == 1 and result["passed"] is False
    named = [one for one in result["failures"] if one.startswith("new test is skipped:")]
    assert any("::test_one_skipped" in one for one in named), result["failures"]
    assert any("::test_two_skipped" in one for one in named), result["failures"]
    assert any("no red test" in one for one in result["failures"]), result["failures"]
    assert result["metrics"]["skipped"] == 2


def test_skipped_green_by_design_is_named(tmp_path):
    """A skipped exempt test is named too: exempt or not, it cannot be
    judged. Beside a red test the gate would otherwise pass and freeze it."""
    _root, code, result = _red(tmp_path, RED_LINE + PASS_LINE + SKIP_EXEMPT)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert any(
        "new test is skipped: tests.test_blade.TestSharp::test_skipped_GREEN_BY_DESIGN"
        in one for one in result["failures"]
    ), result["failures"]
    record = _record(result)
    assert not record.get("frozen")
    assert result["metrics"]["skipped"] == 1
    assert result["metrics"]["exempt"] == 1


def test_base_skipped_test_is_not_named(tmp_path):
    """A skipped test that stands in the base report is the project's own:
    not counted, not named, the gate passes as on the base."""
    _root, code, result = _red(tmp_path, RED_LINE + PASS_LINE,
                               product_extra=PRE_SKIPPED)
    assert code == 0 and result["passed"] is True, result["failures"]
    assert not any("new test is skipped" in one for one in result["failures"])
    assert result["metrics"]["skipped"] == 0
    record = _record(result)
    assert record["passed"] is True
    assert [entry["file"] for entry in record["frozen"]] == ["tests/test_blade.py"]
    assert not any("test_pre" in one for one in record["tests"])
    assert result["metrics"]["base_tests"] >= 2


def test_refreeze_refusal_of_a_skip_unchanged(tmp_path):
    """The bound at the re-freeze: a changed frozen test that is skipped is
    refused as before ('frozen test is skipped')."""
    root, run = setup_red(tmp_path)
    tw_env = gate_project.env_with(root, gate_project.TEST_WRITER)
    skipped = gate_project.NEW_TESTS.replace(
        "    def test_sharpens_by_one(self):",
        "    @unittest.skip('later')\n    def test_sharpens_by_one(self):",
    )
    gate_project.commit_story(root, {"tests/test_blade.py": skipped}, "skipping a frozen test")
    code, result = refreeze(root, run, tw_env)
    assert code == 1 and result["passed"] is False
    assert any(
        "frozen test is skipped: tests.test_blade.TestSharpen::test_sharpens_by_one" in one
        for one in result["failures"]
    ), result["failures"]
