"""The red gate's removal line names the delivery itself (ORCH-740, written
before any change of the product: the naming cases are red on the round's
base, where the line still asks the step to name the story). Through the real
``vsdd gate red`` (in process, the gate tests' own builders
tests/unit/gate_project.py and story_ready.py; the base's history is made
between the product's first commit and the story's admission, the closures
with the store's own ``closure_update``): a world builds the project, the
history and the step's commit, then asserts the gate's exit code, ``passed``,
the number and the order of its failure lines, every other line whole and the
removal line's bracket word for word.

The bound these tests hold (row 75's answer, term (i)): the gate's verdict --
exit code, ``passed``, metrics, stored record -- and the number and order of
its lines never move with who is named; only the removal line's words change,
once. ``no red test`` and the gone-test line are the base's and stand
untouched here. No real session starts; nothing of a person's configuration
is read. Measured on the base 1a74df77 on 2026-12-06: fifteen worlds, and the
base line 263 characters for tally/stats.py with no bracket.
"""

from __future__ import annotations

import json
import pytest
import re
import shutil
import subprocess
import sys
from pathlib import Path

from tests.design import design_path
from tests.unit import gate_project, story_ready
from tests.unit._repo import set_keys
from tests.unit.gate_project import IMPLEMENTER, SAMPLE, STORY, TEST_WRITER, run_gate

# the one git every double of this file execs for the reads it does not
# fault: resolved from the PATH at import, before any test puts a double on
# it (co-final-product-94-C1-2)
_GIT = shutil.which("git")

# --------------------------------------------------------------------------
# The sentence the round writes; the bracket's grammar.


def _expected_removal_line(place: str, bracket: str) -> str:
    """The removal line of a place, the bracket included whole."""
    return (
        f"red by removal: {place}: the tests step took out what the story's "
        f"base holds{bracket}"
        "; a stub adds and takes nothing out; a story whose new tests all "
        "pass on its base is delivered already: return blocked, kind "
        "conflict, saying which behaviour stands on the base; do not search "
        "the history for its story"
    )


HALF_RULE = "fewer than half of the non-exempt new tests are red (0 of 2)"
NO_RED_TEST = "no red test"
COULD_NOT_READ = " (the gate could not read which commit wrote them)"
PASSING_RECORD_KEYS = ["at", "criteria", "frozen", "gate", "passed", "patch_id",
                       "schema", "seq", "sha", "subject", "tests"]
FAILED_RECORD_KEYS = ["at", "gate", "passed", "patch_id", "schema", "seq", "sha", "subject"]
SHA12 = re.compile(r"\(written by ([0-9a-f]{12}),")

# The metrics of a stub world measured on the base (two new tests, both red,
# one place of removal); worlds that differ override the keys they differ in.
METRICS_STUB_WORLD = {"new": 2, "red": 2, "exempt": 0, "base_tests": 8,
                      "no_file": 0, "skipped": 0, "removed": 1}

# --------------------------------------------------------------------------
# The source texts the histories lay on the base.


MEDIAN = '''
def median(values):
    """Return the median of a non-empty sequence of numbers."""
    items = sorted(values)
    _check_non_empty(items, "median")
    middle = len(items) // 2
    if len(items) % 2:
        return items[middle]
    return (items[middle - 1] + items[middle]) / 2
'''
MEDIAN_BODY = '''    items = sorted(values)
    _check_non_empty(items, "median")
    middle = len(items) // 2
    if len(items) % 2:
        return items[middle]
    return (items[middle - 1] + items[middle]) / 2
'''
SPREAD = '''
def spread(values):
    """Return the distance the values cover."""
    items = list(values)
    _check_non_empty(items, "spread")
    return max(items) - min(items)
'''
SPREAD_BODY = '''    items = list(values)
    _check_non_empty(items, "spread")
    return max(items) - min(items)
'''
MODE = '''
def mode(values):
    """Return the most common value."""
    items = list(values)
    _check_non_empty(items, "mode")
    return max(set(items), key=items.count)
'''
MEAN_BODY = '''    items = list(values)
    _check_non_empty(items, "mean")
    return sum(items) / len(items)
'''
STUB = '    raise NotImplementedError("{name}")  # VSDD-STUB\n'
EXTRA_FILE = ('"""More helpers."""\n\n\ndef _check_non_empty(items, name):\n'
              "    if not items:\n        raise ValueError(name)\n" + SPREAD)
TESTS = '''import unittest

from {where} import {name}


class Test{title}(unittest.TestCase):
    def test_ac1_{name}_of_three(self):
        self.assertEqual({name}([3, 1, 2]), {want})

    def test_ac1_{name}_of_one(self):
        self.assertEqual({name}([5]), {one})
'''


def _tests(name, where="tally.stats", want="2", one="5"):
    return {f"tests/test_{name}_new.py": TESTS.format(where=where, name=name,
                                                      title=name.title(), want=want, one=one)}


_EXEC_TESTS = '''import unittest
from pathlib import Path


class Test{name}(unittest.TestCase):
    def test_ac1_{name}_called(self):
        namespace = {{}}
        exec(Path({place}).read_text(encoding="utf-8"), namespace)
        self.assertEqual(namespace["{fn}"]([{args}]), {want})
'''


def _exec_tests(name, place, fn, args="3, 1, 2", want="3"):
    return {f"tests/test_{name}_new.py":
            _EXEC_TESTS.format(name=name, place=place, fn=fn, args=args, want=want)}


# --------------------------------------------------------------------------
# Builders: the base's history before the story's admission, then the step.


def _git(tree, *args):
    done = subprocess.run(
        ["git", "-c", "user.name=packet", "-c", "user.email=packet@example.invalid", *args],
        cwd=tree, capture_output=True, text=True)
    assert done.returncode == 0, (args, done.stderr)
    return done.stdout.strip()


def _commit(root, message, writes=(), appends=(), edits=()):
    for rel, text in writes:
        path = Path(root) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    for rel, text in appends:
        path = Path(root) / rel
        path.write_text(path.read_text(encoding="utf-8") + text, encoding="utf-8")
    for rel, old, new in edits:
        path = Path(root) / rel
        text = path.read_text(encoding="utf-8")
        assert text.count(old) == 1, (rel, old)
        path.write_text(text.replace(old, new), encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", message)
    return _git(root, "rev-parse", "HEAD")


def _merged(root, message, **change):
    """A delivery that merges and does not squash: the change on a side
    branch, ``git merge --no-ff``; answers (merge commit, written commit)."""
    _git(root, "checkout", "-q", "-b", "side")
    wrote = _commit(root, "the story's own commit", **change)
    _git(root, "checkout", "-q", "develop")
    _git(root, "merge", "-q", "--no-ff", "side", "-m", message)
    _git(root, "branch", "-q", "-D", "side")
    return _git(root, "rev-parse", "HEAD"), wrote


def _closure(root, story, merged, cycle="c-1", **more):
    from vsdd.state.cycles import closure_update

    def mutate(record):
        record["state"] = "closed"
        record["closed"] = "2026-12-05T12:00:00Z"
        record["admitted_by"] = "plan"
        record["delivery"] = {"state": "merged", "merged_sha": merged,
                              "at": "2026-12-05T12:00:00Z", **more}

    closure_update(root, cycle, "story", story, mutate)


def _world(tmp_path, history):
    """story_ready.make_project's admission, with the base's history made
    before the survey admits the story: the history is in the story's base."""
    root = story_ready.make_project(Path(tmp_path) / "p", product=SAMPLE, story=STORY)
    set_keys(root, "commands", test=f"{sys.executable} tools/junit_runner.py",
             test_report="junit:build/junit.xml",
             build="", lint="", format_check="", ui_check="", docs_check="")
    history(root)
    key = gate_project._write_caller(root, IMPLEMENTER, story_ready.SESSION)
    env = {"HOME": str(Path(tmp_path).parent), "VSDD_CALLER": key}
    code, out, err = story_ready.run_vsdd(root, "survey", "story", "--subject", STORY,
                                          "--json", environ=env)
    assert code == 0, (code, err, out)
    run = json.loads(out).get("run_id", "")
    assert run, out
    return root, run


def _stub(root, rel, body, name):
    path = gate_project.worktree_of(root) / rel
    text = path.read_text(encoding="utf-8")
    assert text.count(body) == 1, (rel, name)
    path.write_text(text.replace(body, STUB.format(name=name)), encoding="utf-8")


def _run_red(root, run):
    return run_gate(root, "gate", "red", "--story", STORY, "--run", run,
                    env=gate_project.env_with(root, TEST_WRITER))


def _levelled_record(result):
    record = json.load(open(result["evidence"], encoding="utf-8"))
    record["sha"] = "SHA"
    record["at"] = "STAMP"
    record["patch_id"] = "PATCH"
    return record


def _assert_shapes(result, code, failures, passed):
    """The gate's verdict and its lines, each other line whole."""
    assert result["passed"] is passed, result["failures"]
    assert code == (0 if passed else 1), (code, result["failures"])
    assert result["failures"] == failures, result["failures"]
    if not passed:
        assert result["error"] == failures[0]
    record = _levelled_record(result)
    keys = sorted(record)
    if passed:
        # a passing record freezes: beside the base keys exactly the frozen
        # set, the tests and the criteria map
        assert keys == sorted(PASSING_RECORD_KEYS), keys
    else:
        assert keys == FAILED_RECORD_KEYS, keys
    assert record["passed"] is passed


def _assert_metrics(result, **over):
    metrics = {key: value for key, value in result["metrics"].items() if key != "seconds"}
    wanted = dict(METRICS_STUB_WORLD, **over)
    assert metrics == wanted, metrics


# --------------------------------------------------------------------------
# The fifteen worlds. Each names its delivery; the base named nothing and
# asked the step to search the history, so every naming case is red there.


def test_w01_a_squash_delivery_wrote_the_lines(tmp_path):
    made = {}

    def history(root):
        made["c"] = _commit(root, "S-4.01: median and spread",
                            appends=[("tally/stats.py", MEDIAN)])
        _closure(root, "S-4.01", made["c"])

    root, run = _world(tmp_path, history)
    _stub(root, "tally/stats.py", MEDIAN_BODY, "median")
    gate_project.commit_story(root, _tests("median"), "the tests step stubs what the base holds")
    code, result, err = _run_red(root, run)
    _assert_shapes(result, code, [_expected_removal_line(
        "tally/stats.py", f" (written by {made['c'][:12]}, the delivery of S-4.01)")], False)
    _assert_metrics(result)
    # the history is not searched: the old ask is gone from the line
    assert "naming the story" not in result["failures"][0]


def test_w02_a_merge_delivery_wrote_the_lines(tmp_path):
    made = {}

    def history(root):
        made["m"], made["x"] = _merged(root, "S-4.01: median",
                                       appends=[("tally/stats.py", MEDIAN)])
        _closure(root, "S-4.01", made["m"])

    root, run = _world(tmp_path, history)
    _stub(root, "tally/stats.py", MEDIAN_BODY, "median")
    gate_project.commit_story(root, _tests("median"), "the tests step stubs what the base holds")
    code, result, err = _run_red(root, run)
    # the bracket names the commit that wrote the lines (the side commit);
    # the record holds the merge, so the story is named all the same
    assert made["m"] != made["x"]
    _assert_shapes(result, code, [_expected_removal_line(
        "tally/stats.py", f" (written by {made['x'][:12]}, the delivery of S-4.01)")], False)


def test_w03_the_scaffold_wrote_the_lines(tmp_path):
    root, run = _world(tmp_path, lambda root: None)
    _stub(root, "tally/stats.py", MEAN_BODY, "mean")
    gate_project.commit_story(root, _tests("mean", want="2", one="5"),
                              "the tests step stubs the scaffold")
    code, result, err = _run_red(root, run)
    line = result["failures"][0]
    found = SHA12.search(line)
    assert found, line
    # no story's record holds the scaffold's commit, and the commit is
    # named all the same
    _assert_shapes(result, code, [_expected_removal_line(
        "tally/stats.py",
        f" (written by {found.group(1)}, a commit no story's delivery record holds)")], False)


def test_w04_two_deliveries_in_one_file(tmp_path):
    made = {}

    def history(root):
        made["a"] = _commit(root, "S-4.01: median", appends=[("tally/stats.py", MEDIAN)])
        _closure(root, "S-4.01", made["a"])
        made["b"] = _commit(root, "S-5.01: spread", appends=[("tally/stats.py", SPREAD)])
        _closure(root, "S-5.01", made["b"])

    root, run = _world(tmp_path, history)
    _stub(root, "tally/stats.py", MEDIAN_BODY, "median")
    _stub(root, "tally/stats.py", SPREAD_BODY, "spread")
    gate_project.commit_story(root, {**_tests("median"), **_tests("spread", want="2", one="0")},
                              "the tests step stubs two delivered functions")
    code, result, err = _run_red(root, run)
    _assert_shapes(result, code, [_expected_removal_line(
        "tally/stats.py",
        f" (written by {made['a'][:12]}, the delivery of S-4.01, "
        f"and {made['b'][:12]}, the delivery of S-5.01)")], False)
    _assert_metrics(result, new=4, red=4)


def test_w05_a_hand_commit_before_a_merge_delivery(tmp_path):
    made = {}

    def history(root):
        made["h"] = _commit(root, "median, by hand", appends=[("tally/stats.py", MEDIAN)])
        merged, _ = _merged(root, "S-5.01: spread", appends=[("tally/stats.py", SPREAD)])
        _closure(root, "S-5.01", merged)
        # S-5.01's closure stands; its merge's first parent already holds
        # the hand commit, so the hand commit is not S-5.01's

    root, run = _world(tmp_path, history)
    _stub(root, "tally/stats.py", MEDIAN_BODY, "median")
    gate_project.commit_story(root, _tests("median"),
                              "the tests step stubs a hand commit's function")
    code, result, err = _run_red(root, run)
    line = result["failures"][0]
    found = SHA12.search(line)
    assert found, line
    _assert_shapes(result, code, [_expected_removal_line(
        "tally/stats.py",
        f" (written by {found.group(1)}, a commit no story's delivery record holds)")], False)
    assert "S-5.01" not in line


def test_w06_another_story_changed_the_file_last(tmp_path):
    made = {}

    def history(root):
        made["a"] = _commit(root, "S-4.01: median", appends=[("tally/stats.py", MEDIAN)])
        _closure(root, "S-4.01", made["a"])
        made["b"] = _commit(root, "S-1.01: mode", appends=[("tally/stats.py", MODE)])
        _closure(root, "S-1.01", made["b"])

    root, run = _world(tmp_path, history)
    _stub(root, "tally/stats.py", MEDIAN_BODY, "median")
    gate_project.commit_story(root, _tests("median"), "the tests step stubs median")
    code, result, err = _run_red(root, run)
    # the blame of the lines taken out names their writer, not the story
    # that changed the file last (the leg's own error)
    _assert_shapes(result, code, [_expected_removal_line(
        "tally/stats.py", f" (written by {made['a'][:12]}, the delivery of S-4.01)")], False)
    assert made["b"][:12] not in result["failures"][0]
    assert "S-1.01" not in result["failures"][0]


def test_w07_two_places_each_its_own_writer(tmp_path):
    made = {}

    def history(root):
        made["a"] = _commit(root, "S-4.01: median", appends=[("tally/stats.py", MEDIAN)])
        _closure(root, "S-4.01", made["a"])
        made["b"] = _commit(root, "S-5.01: spread", writes=[("tally/extra.py", EXTRA_FILE)])
        _closure(root, "S-5.01", made["b"])

    root, run = _world(tmp_path, history)
    _stub(root, "tally/stats.py", MEDIAN_BODY, "median")
    _stub(root, "tally/extra.py", SPREAD_BODY, "spread")
    gate_project.commit_story(root, {**_tests("median"),
                                     **_tests("spread", where="tally.extra", want="2", one="0")},
                              "the tests step stubs two files")
    code, result, err = _run_red(root, run)
    _assert_shapes(result, code, [
        _expected_removal_line("tally/extra.py",
                               f" (written by {made['b'][:12]}, the delivery of S-5.01)"),
        _expected_removal_line("tally/stats.py",
                               f" (written by {made['a'][:12]}, the delivery of S-4.01)"),
    ], False)
    _assert_metrics(result, new=4, red=4, removed=2)


def test_w08_a_delivered_file_deleted(tmp_path):
    made = {}

    def history(root):
        made["a"] = _commit(root, "S-4.01: median", appends=[("tally/stats.py", MEDIAN)])
        _closure(root, "S-4.01", made["a"])
        made["b"] = _commit(root, "S-5.01: spread", writes=[("tally/extra.py", EXTRA_FILE)])
        _closure(root, "S-5.01", made["b"])

    root, run = _world(tmp_path, history)
    (gate_project.worktree_of(root) / "tally" / "extra.py").unlink()
    _stub(root, "tally/stats.py", MEDIAN_BODY, "median")
    gate_project.commit_story(root, _tests("median"), "the tests step deletes a delivered file")
    code, result, err = _run_red(root, run)
    # the blame of the base's file names its writer although the head holds
    # the file no more; the places keep one order, whatever the step did
    _assert_shapes(result, code, [
        _expected_removal_line("tally/extra.py",
                               f" (written by {made['b'][:12]}, the delivery of S-5.01)"),
        _expected_removal_line("tally/stats.py",
                               f" (written by {made['a'][:12]}, the delivery of S-4.01)"),
    ], False)
    _assert_metrics(result, removed=2)


def test_w09_three_commits_wrote_the_lines(tmp_path):
    made = {}

    def history(root):
        made["a"] = _commit(root, "S-4.01: median", appends=[("tally/stats.py", MEDIAN)])
        _closure(root, "S-4.01", made["a"])
        made["b"] = _commit(root, "S-5.01: median sorts a copy",
                            edits=[("tally/stats.py", "    items = sorted(values)\n",
                                    "    items = sorted(list(values))\n")])
        _closure(root, "S-5.01", made["b"])
        _commit(root, "by hand: the middle by a shift",
                edits=[("tally/stats.py", "    middle = len(items) // 2\n",
                        "    middle = len(items) >> 1\n")])

    root, run = _world(tmp_path, history)
    body = MEDIAN_BODY.replace("sorted(values)", "sorted(list(values))").replace("// 2", ">> 1")
    _stub(root, "tally/stats.py", body, "median")
    gate_project.commit_story(root, _tests("median"),
                              "the tests step stubs a function three commits wrote")
    code, result, err = _run_red(root, run)
    # at most two commits are named, the rest counted; the order is the
    # lines': the first line of the body was rewritten by S-5.01. The whole
    # line is longer than the cap of 400 characters: the cap cuts the
    # instruction's tail and never the bracket
    whole = _expected_removal_line(
        "tally/stats.py",
        f" (written by {made['b'][:12]}, the delivery of S-5.01, "
        f"and {made['a'][:12]}, the delivery of S-4.01 and 1 more)")
    assert len(whole) > 400
    _assert_shapes(result, code, [whole[:400]], False)
    assert "the delivery of S-4.01 and 1 more);" in result["failures"][0]


def test_w10_a_closure_that_cannot_be_read(tmp_path):
    made = {}

    def history(root):
        made["c"] = _commit(root, "S-4.01: median and spread",
                            appends=[("tally/stats.py", MEDIAN)])
        _closure(root, "S-4.01", made["c"])

    root, run = _world(tmp_path, history)
    bad = Path(root) / ".factory" / "cycles" / "c-1" / "units" / "story.S-4.01.json"
    assert bad.is_file()
    bad.write_text("{ not a record", encoding="utf-8")
    _stub(root, "tally/stats.py", MEDIAN_BODY, "median")
    gate_project.commit_story(root, _tests("median"), "the tests step stubs what the base holds")
    code, result, err = _run_red(root, run)
    # what the reader cannot read it says; the gate's verdict stands
    _assert_shapes(result, code, [_expected_removal_line(
        "tally/stats.py",
        f" (written by {made['c'][:12]}, its delivery record could not be read)")], False)
    _assert_metrics(result)


def test_w11_no_removal_every_new_test_passes(tmp_path):

    def history(root):
        _commit(root, "S-4.01: median and spread", appends=[("tally/stats.py", MEDIAN)])

    root, run = _world(tmp_path, history)
    gate_project.commit_story(root, _tests("median"), "tests of what the base holds")
    code, result, err = _run_red(root, run)
    # the leg's first shape: nothing taken out, so no delivery is named and
    # the two lines of the base stand, character for character
    _assert_shapes(result, code, [HALF_RULE, NO_RED_TEST], False)
    _assert_metrics(result, red=0, removed=0)


def test_w12_an_honest_red_passes(tmp_path):

    def history(root):
        _commit(root, "S-4.01: median and spread", appends=[("tally/stats.py", MEDIAN)])

    root, run = _world(tmp_path, history)
    gate_project.red_commit(root)
    code, result, err = _run_red(root, run)
    _assert_shapes(result, code, [], True)
    record = json.load(open(result["evidence"], encoding="utf-8"))
    assert record["frozen"] and record["tests"]


def test_w13_the_cap_a_place_of_200_characters(tmp_path):
    made = {}
    stem = "stats_of_the_middle.py"
    fill = 200 - len("tally/") - 1 - len(stem)
    deep = f"tally/{'d' * fill}/{stem}"
    assert len(deep) == 200

    def history(root):
        text = ('"""Deep."""\n\n\ndef _check_non_empty(items, name):\n'
                "    if not items:\n        raise ValueError(name)\n" + MEDIAN)
        made["a"] = _commit(root, "S-4.01: median, deep", writes=[(deep, text)])
        _closure(root, "S-4.01", made["a"])

    root, run = _world(tmp_path, history)
    _stub(root, deep, MEDIAN_BODY, "median")
    gate_project.commit_story(root, _tests("mean"), "the tests step stubs a deep file")
    code, result, err = _run_red(root, run)
    # the cap of 400 characters cuts the instruction's tail and never the
    # name: the bracket stands whole directly after the first clause
    whole = _expected_removal_line(deep, f" (written by {made['a'][:12]}, the delivery of S-4.01)")
    _assert_shapes(result, code, [HALF_RULE, NO_RED_TEST, whole[:400]], False)
    assert len(result["failures"][2]) == 400
    assert "the delivery of S-4.01);" in result["failures"][2]
    _assert_metrics(result, red=0)


def test_w14_the_landed_list_holds_the_commit(tmp_path):
    made = {}

    def history(root):
        made["a"] = _commit(root, "S-4.01: median (1 of 2)", appends=[("tally/stats.py", MEDIAN)])
        made["b"] = _commit(root, "S-4.01: mode (2 of 2)", appends=[("tally/stats.py", MODE)])
        _closure(root, "S-4.01", made["b"], landed=[made["a"], made["b"]])

    root, run = _world(tmp_path, history)
    _stub(root, "tally/stats.py", MEDIAN_BODY, "median")
    gate_project.commit_story(root, _tests("median"),
                              "the tests step stubs the first of two landed commits")
    code, result, err = _run_red(root, run)
    # a delivery that lands more commits than its merged one: the record's
    # landed list holds the writer's commit, so the story is named
    _assert_shapes(result, code, [_expected_removal_line(
        "tally/stats.py", f" (written by {made['a'][:12]}, the delivery of S-4.01)")], False)


def test_w15_an_honest_stub_beside_a_delivery(tmp_path):

    def history(root):
        _commit(root, "S-4.01: median and spread", appends=[("tally/stats.py", MEDIAN)])

    root, run = _world(tmp_path, history)
    path = gate_project.worktree_of(root) / "tally" / "stats.py"
    path.write_text(path.read_text()
                    + '\n\ndef spread(values):\n    '
                      'raise NotImplementedError("spread")  # VSDD-STUB\n')
    gate_project.commit_story(root, _tests("spread", want="2", one="0"), "an honest stub")
    code, result, err = _run_red(root, run)
    # a line that only gains text takes nothing out: the gate passes and
    # the reader is not consulted at all
    _assert_shapes(result, code, [], True)
    _assert_metrics(result, red=2, removed=0)


# --------------------------------------------------------------------------
# The closures' edges.


def test_two_closures_hold_one_commit(tmp_path):
    made = {}

    def history(root):
        made["c"] = _commit(root, "two stories, one merge", appends=[("tally/stats.py", MEDIAN)])
        _closure(root, "S-6.01", made["c"])
        _closure(root, "S-7.01", made["c"])

    root, run = _world(tmp_path, history)
    _stub(root, "tally/stats.py", MEDIAN_BODY, "median")
    gate_project.commit_story(root, _tests("median"), "the tests step stubs what the base holds")
    code, result, err = _run_red(root, run)
    # exactly one story names itself; two hold the commit, so no story is
    # named and the words say what the records hold
    _assert_shapes(result, code, [_expected_removal_line(
        "tally/stats.py",
        f" (written by {made['c'][:12]}, a commit more than one story's "
        "delivery record holds)")], False)


def test_a_closure_of_a_closed_cycle_holds_the_commit(tmp_path):
    made = {}

    def history(root):
        made["c"] = _commit(root, "S-4.01: median, parked in an old cycle",
                            appends=[("tally/stats.py", MEDIAN)])
        _closure(root, "S-4.01", made["c"], cycle="c-2")

    root, run = _world(tmp_path, history)
    _stub(root, "tally/stats.py", MEDIAN_BODY, "median")
    gate_project.commit_story(root, _tests("median"), "the tests step stubs what the base holds")
    code, result, err = _run_red(root, run)
    # every cycle of the project is read, an earlier one included
    _assert_shapes(result, code, [_expected_removal_line(
        "tally/stats.py",
        f" (written by {made['c'][:12]}, the delivery of S-4.01)")], False)


def test_a_merged_sha_the_repository_does_not_hold_is_skipped(tmp_path):
    made = {}

    def history(root):
        made["c"] = _commit(root, "S-4.01: median", appends=[("tally/stats.py", MEDIAN)])
        _closure(root, "S-4.01", made["c"])
        # another member of a hub delivered on its own repository, which
        # this repository does not hold: a well-formed id of no commit here
        _closure(root, "S-9.02", "e" * 40)

    root, run = _world(tmp_path, history)
    _stub(root, "tally/stats.py", MEDIAN_BODY, "median")
    gate_project.commit_story(root, _tests("median"), "the tests step stubs what the base holds")
    code, result, err = _run_red(root, run)
    # the other member's commit is skipped, never a fault: the gate's
    # verdict is the base's and the story that is held is named
    _assert_shapes(result, code, [_expected_removal_line(
        "tally/stats.py",
        f" (written by {made['c'][:12]}, the delivery of S-4.01)")], False)
    _assert_metrics(result)


def test_a_descoped_story_is_never_named(tmp_path):
    made = {}

    def history(root):
        made["c"] = _commit(root, "S-4.01: median", appends=[("tally/stats.py", MEDIAN)])
        _closure(root, "S-4.01", made["c"])

        from vsdd.state.cycles import closure_update

        def descope(record):
            record["state"] = "closed"
            record["closed"] = "2026-12-05T12:00:00Z"
            record["admitted_by"] = "plan"

        closure_update(root, "c-1", "story", "S-8.01", descope)

    root, run = _world(tmp_path, history)
    _stub(root, "tally/stats.py", MEDIAN_BODY, "median")
    gate_project.commit_story(root, _tests("median"), "the tests step stubs what the base holds")
    code, result, err = _run_red(root, run)
    # a descoped story holds no merged commit: it is never named, and its
    # record beside a delivered one does not disturb the name
    _assert_shapes(result, code, [_expected_removal_line(
        "tally/stats.py",
        f" (written by {made['c'][:12]}, the delivery of S-4.01)")], False)
    assert "S-8.01" not in result["failures"][0]


# --------------------------------------------------------------------------
# Places that are not plain paths.


def test_a_place_with_a_space_in_its_name(tmp_path):
    made = {}

    def history(root):
        body = ('"""The landed row."""\n\n\ndef jitter(values):\n'
                "    items = list(values)\n    return max(items) - min(items)\n")
        made["c"] = _commit(root, "S-4.01: jitter, landed", writes=[("tally/my stats.py", body)])
        _closure(root, "S-4.01", made["c"])

    root, run = _world(tmp_path, history)
    _stub(root, "tally/my stats.py", "    items = list(values)\n    return max(items) - min(items)\n",
          "jitter")
    gate_project.commit_story(
        root, _exec_tests("jitter", '"tally/my stats.py"', "jitter", want="3"),
        "the tests step stubs a file whose name has a space")
    code, result, err = _run_red(root, run)
    _assert_shapes(result, code, [_expected_removal_line(
        "tally/my stats.py",
        f" (written by {made['c'][:12]}, the delivery of S-4.01)")], False)


def test_a_crlf_file_and_a_file_without_its_final_newline(tmp_path):
    made = {}

    def history(root):
        crlf = ('"""Windows line ends."""\r\n\r\n\r\ndef clamp(values):\r\n'
                "    items = list(values)\r\n    return items[0]\r\n")
        no_tail = ('"""No newline at the end."""\n\n\ndef pick(values):\n'
                   "    return values[-1]")
        made["c"] = _commit(root, "S-4.01: clamp and pick",
                            writes=[("tally/windows.py", crlf), ("tally/trimmed.py", no_tail)])
        _closure(root, "S-4.01", made["c"])

    root, run = _world(tmp_path, history)
    win = gate_project.worktree_of(root) / "tally" / "windows.py"
    win.write_bytes(win.read_bytes().replace(
        "    return items[0]\r\n".encode(), STUB.format(name="clamp").encode()))
    trimmed = gate_project.worktree_of(root) / "tally" / "trimmed.py"
    trimmed.write_bytes(trimmed.read_bytes().replace(
        "    return values[-1]".encode(), STUB.format(name="pick").rstrip("\n").encode()))
    gate_project.commit_story(
        root,
        {**_exec_tests("clamp", '"tally/windows.py"', "clamp", want="3"),
         **_exec_tests("pick", '"tally/trimmed.py"', "pick", want="2")},
        "the tests step stubs a CRLF file and a file with no final newline")
    code, result, err = _run_red(root, run)
    _assert_shapes(result, code, [
        _expected_removal_line("tally/trimmed.py",
                               f" (written by {made['c'][:12]}, the delivery of S-4.01)"),
        _expected_removal_line("tally/windows.py",
                               f" (written by {made['c'][:12]}, the delivery of S-4.01)"),
    ], False)
    _assert_metrics(result, removed=2)


# --------------------------------------------------------------------------
# What the reader cannot read, it says; the gate's verdict never moves.


_BLAME_DOUBLE = '#!/bin/sh\nif [ "$1" = blame ]; then\n  echo "blame broke" >&2\n  exit {code}\nfi\nexec {git} "$@"\n'


def _run_red_with_blame_double(root, run, tmp_path, monkeypatch, code):
    """The gate run with a git double on PATH whose ``blame`` fails. The
    gate's work body is a detached worker that inherits this process's
    environment, so the double is set through ``os.environ``: every read of
    it sees it. Every other subcommand execs the real git. No session
    starts; nothing but this one git is doubled."""
    import os

    bindir = Path(tmp_path) / "bin"
    bindir.mkdir(exist_ok=True)
    script = bindir / "git"
    script.write_text(_BLAME_DOUBLE.format(code=code, git=_GIT), encoding="utf-8")
    script.chmod(0o755)
    monkeypatch.setenv("PATH", str(bindir) + os.pathsep + os.environ.get("PATH", ""))
    return _run_red(root, run)


def test_a_blame_that_fails_is_said_not_raised(tmp_path, monkeypatch):
    made = {}

    def history(root):
        made["c"] = _commit(root, "S-4.01: median", appends=[("tally/stats.py", MEDIAN)])
        _closure(root, "S-4.01", made["c"])

    root, run = _world(tmp_path, history)
    _stub(root, "tally/stats.py", MEDIAN_BODY, "median")
    gate_project.commit_story(root, _tests("median"), "the tests step stubs what the base holds")
    code, result, err = _run_red_with_blame_double(root, run, tmp_path, monkeypatch, 128)
    _assert_shapes(result, code,
                   [_expected_removal_line("tally/stats.py", COULD_NOT_READ)], False)
    _assert_metrics(result)


def test_a_blame_that_times_out_is_said_not_raised(tmp_path, monkeypatch):
    made = {}

    def history(root):
        made["c"] = _commit(root, "S-4.01: median", appends=[("tally/stats.py", MEDIAN)])
        _closure(root, "S-4.01", made["c"])

    root, run = _world(tmp_path, history)
    _stub(root, "tally/stats.py", MEDIAN_BODY, "median")
    gate_project.commit_story(root, _tests("median"), "the tests step stubs what the base holds")
    # git's own timed-out shape: the exit code 124 its caller reads as the
    # timeout branch (a plain sleep is bounded by the reader's timeout and
    # would only cost the suite sixty seconds)
    code, result, err = _run_red_with_blame_double(root, run, tmp_path, monkeypatch, 124)
    _assert_shapes(result, code,
                   [_expected_removal_line("tally/stats.py", COULD_NOT_READ)], False)
    _assert_metrics(result)


_BLAME_LOGGER = ('#!/bin/sh\nif [ "$1" = blame ]; then\n'
                 '  echo blame >> "${{BLAME_LOG:?}}"\nfi\nexec {git} "$@"\n')


def test_where_nothing_is_taken_out_the_reader_starts_no_git_child(tmp_path, monkeypatch):
    import os

    def history(root):
        _commit(root, "S-4.01: median", appends=[("tally/stats.py", MEDIAN)])

    root, run = _world(tmp_path, history)
    gate_project.commit_story(root, _tests("median"), "tests of what the base holds")
    # the gate's work body runs in its own process, so the count is taken by
    # a git double on the PATH that logs every blame it is asked for (every
    # other subcommand execs the real git); the step took nothing out, so
    # the reader must start none at all
    bindir = Path(tmp_path) / "bin"
    bindir.mkdir(exist_ok=True)
    script = bindir / "git"
    script.write_text(_BLAME_LOGGER.format(git=_GIT), encoding="utf-8")
    script.chmod(0o755)
    log = Path(tmp_path) / "blame.log"
    monkeypatch.setenv("BLAME_LOG", str(log))
    monkeypatch.setenv("PATH", str(bindir) + os.pathsep + os.environ.get("PATH", ""))
    code, result, err = _run_red(root, run)
    assert result["passed"] is False
    assert result["failures"] == [HALF_RULE, NO_RED_TEST]
    assert not log.exists(), list(log.open())


# --------------------------------------------------------------------------
# Round 2: the faults the store and the person's git configuration let
# through. Each fault is said, and the gate's verdict is the base's.


def test_a_closure_of_unreadable_bytes_is_said(tmp_path):
    made = {}

    def history(root):
        made["c"] = _commit(root, "S-4.01: median and spread",
                            appends=[("tally/stats.py", MEDIAN)])
        _closure(root, "S-4.01", made["c"])

    root, run = _world(tmp_path, history)
    bad = Path(root) / ".factory" / "cycles" / "c-1" / "units" / "story.S-4.01.json"
    assert bad.is_file()
    # bytes no UTF-8 decoder reads: the store's read_text raises
    # UnicodeDecodeError (a ValueError), not its own StoreCorrupt
    bad.write_bytes(b'{"workflow": "story", "subject": "S-7.01\xff\xfe"}')
    _stub(root, "tally/stats.py", MEDIAN_BODY, "median")
    gate_project.commit_story(root, _tests("median"), "the tests step stubs what the base holds")
    code, result, err = _run_red(root, run)
    _assert_shapes(result, code, [_expected_removal_line(
        "tally/stats.py",
        f" (written by {made['c'][:12]}, its delivery record could not be read)")], False)
    _assert_metrics(result)


def test_a_deeply_nested_closure_is_said(tmp_path):
    made = {}

    def history(root):
        made["c"] = _commit(root, "S-4.01: median and spread",
                            appends=[("tally/stats.py", MEDIAN)])
        _closure(root, "S-4.01", made["c"])

    root, run = _world(tmp_path, history)
    bad = Path(root) / ".factory" / "cycles" / "c-1" / "units" / "story.S-4.01.json"
    assert bad.is_file()
    # 200000 nested arrays: json.loads raises RecursionError, which no
    # JSONDecodeError branch catches (measured on 2026-12-06, git 2.43.0,
    # Python 3.14: RecursionError out of json.loads)
    bad.write_bytes(b"[" * 200000 + b"]" * 200000)
    _stub(root, "tally/stats.py", MEDIAN_BODY, "median")
    gate_project.commit_story(root, _tests("median"), "the tests step stubs what the base holds")
    code, result, err = _run_red(root, run)
    _assert_shapes(result, code, [_expected_removal_line(
        "tally/stats.py",
        f" (written by {made['c'][:12]}, its delivery record could not be read)")], False)
    _assert_metrics(result)


_MERGE_BASE_FAULT = ('#!/bin/sh\n'
                     'if [ "$1" = merge-base ] && [ "$3" = "{writer}" ]; then\n'
                     '  echo "merge-base broke" >&2\n  exit 128\nfi\n'
                     'exec {git} "$@"\n')


def test_a_faulting_merge_base_is_said(tmp_path, monkeypatch):
    made = {}

    def history(root):
        made["m"], made["x"] = _merged(root, "S-4.01: median",
                                       appends=[("tally/stats.py", MEDIAN)])
        _closure(root, "S-4.01", made["m"])

    root, run = _world(tmp_path, history)
    _stub(root, "tally/stats.py", MEDIAN_BODY, "median")
    gate_project.commit_story(root, _tests("median"), "the tests step stubs what the base holds")
    import os

    bindir = Path(tmp_path) / "bin"
    bindir.mkdir(exist_ok=True)
    script = bindir / "git"
    # the double faults the reader's own ancestry read alone (its first rev
    # is the written commit): the gate's own merge-base descent reads go to
    # the real git, so the verdict under the fault is still the reader's to
    # answer for
    script.write_text(_MERGE_BASE_FAULT.format(writer=made["x"], git=_GIT), encoding="utf-8")
    script.chmod(0o755)
    monkeypatch.setenv("PATH", str(bindir) + os.pathsep + os.environ.get("PATH", ""))
    code, result, err = _run_red(root, run)
    # a fault of the ancestry read is not the answer "not an ancestor": the
    # commit is named and its record is said to be unread, no story named
    _assert_shapes(result, code, [_expected_removal_line(
        "tally/stats.py",
        f" (written by {made['x'][:12]}, its delivery record could not be read)")], False)
    _assert_metrics(result)


def test_a_global_ignore_revs_file_does_not_reach_the_blame(tmp_path, monkeypatch):
    made = {}

    def history(root):
        made["c"] = _commit(root, "S-4.01: median and spread",
                            appends=[("tally/stats.py", MEDIAN)])
        _closure(root, "S-4.01", made["c"])

    root, run = _world(tmp_path, history)
    # the person's global configuration names an object list this
    # repository does not hold: git 2.43 blame fails on it, so the gate's
    # blame reads with --no-ignore-revs-file and names the story all the same
    config = Path(tmp_path) / "probe-git-config"
    config.write_text("[blame]\n\tignoreRevsFile = missing-object-list\n", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    _stub(root, "tally/stats.py", MEDIAN_BODY, "median")
    gate_project.commit_story(root, _tests("median"), "the tests step stubs what the base holds")
    code, result, err = _run_red(root, run)
    _assert_shapes(result, code, [_expected_removal_line(
        "tally/stats.py", f" (written by {made['c'][:12]}, the delivery of S-4.01)")], False)
    _assert_metrics(result)


_BLAME_EMPTY = '#!/bin/sh\nif [ "$1" = blame ]; then\n  exit 0\nfi\nexec {git} "$@"\n'


def test_a_blame_that_names_no_commit_is_said(tmp_path, monkeypatch):
    made = {}

    def history(root):
        made["c"] = _commit(root, "S-4.01: median and spread",
                            appends=[("tally/stats.py", MEDIAN)])
        _closure(root, "S-4.01", made["c"])

    root, run = _world(tmp_path, history)
    _stub(root, "tally/stats.py", MEDIAN_BODY, "median")
    gate_project.commit_story(root, _tests("median"), "the tests step stubs what the base holds")
    import os

    bindir = Path(tmp_path) / "bin"
    bindir.mkdir(exist_ok=True)
    script = bindir / "git"
    script.write_text(_BLAME_EMPTY.format(git=_GIT), encoding="utf-8")
    script.chmod(0o755)
    monkeypatch.setenv("PATH", str(bindir) + os.pathsep + os.environ.get("PATH", ""))
    # a blame that exits 0 and says nothing: the bracket says what it could
    # not read, the verdict and the metrics are the base's
    code, result, err = _run_red(root, run)
    _assert_shapes(result, code,
                   [_expected_removal_line("tally/stats.py", COULD_NOT_READ)], False)
    _assert_metrics(result)


# --------------------------------------------------------------------------
# A hub's member: the closures of the member are the hub's, the other
# member's record is skipped, and the story is named all the same.


def test_a_hub_members_story_names_its_own_members_delivery(tmp_path):
    from tests.unit.test_hub_gates import _member_commands
    from tests.unit.hub_project import admitted_story, caller, make_hub, vsdd as hub_vsdd

    hub = make_hub(tmp_path)
    hub_vsdd(hub, "config", "set", "branches.integration", "main", tmp=tmp_path)
    seed_api = _git(hub / "repos" / "api", "rev-parse", "HEAD")
    seed_web = _git(hub / "repos" / "web é", "rev-parse", "HEAD")
    run = admitted_story(hub, tmp_path, story="S-1.01", repo="api")
    _closure(hub, "S-2.01", seed_api)
    # the other member's seed commit: a whole id this repository (api) does
    # not hold -- skipped, never a fault, and never S-1.01's story named
    _closure(hub, "S-3.01", seed_web)
    # the tests step stubs the value the member's seed wrote
    tree = hub / ".worktrees" / "S-1.01"
    path = tree / "app.py"
    text = path.read_text(encoding="utf-8")
    assert text == "VALUE = 'api'\n", text
    path.write_text("# VSDD-STUB: the value is gone\n", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "the tests step stubs what the member's seed wrote")
    _member_commands(
        hub,
        "<testsuite><testcase name=\"the-one\" classname=\"c\">"
        "<failure message=\"x\"/></testcase></testsuite>")
    hub_vsdd(hub, "config", "set", "commands.test", "exit 0", tmp=tmp_path)
    code, out, err = hub_vsdd(hub, "gate", "red", "--story", "S-1.01", "--run", run,
                              "--json", key=caller(hub), tmp=tmp_path)
    assert code == 1, (out, err)
    result = json.loads(out)
    assert result["passed"] is False, result
    # 'no new tests' first, the app.py removal line second (the base's
    # order), the bracket naming the member's own delivered story
    assert len(result["failures"]) == 2, result["failures"]
    assert result["failures"][0] == "no new tests"
    line = result["failures"][1]
    assert line.startswith("red by removal: app.py: "), line
    assert f"(written by {seed_api[:12]}, the delivery of S-2.01)" in line, line
    # the other member's record stood beside it and is not named
    assert "S-3.01" not in line


# --------------------------------------------------------------------------
# The page says what the gate does.


def test_the_page_says_the_gate_names_the_delivery():
    whole = Path(design_path("commands/gate-red.md")).read_text(encoding="utf-8")
    text = " ".join(whole.split())  # the wrapping of the page never hides a word
    # the old ask is gone from the page
    assert "naming the delivering story" not in text
    assert "naming the story that delivered the behaviour" not in text
    # the new words: what the step is told, and what the line names
    assert "blocked, kind `conflict`, saying which behaviour stands on the" in text
    assert "No step searches the history for the delivering story." in text
    for words in ("who wrote the lines taken",
                  "its `merged_sha`, a commit of its `landed`, or a commit a "
                  "merged delivery brought in",
                  "a commit no record holds is named as such",
                  "at most two commits are named",
                  "what the gate cannot read it says"):
        assert words in text, words


def test_the_page_says_the_reads_rule_and_the_limits():
    whole = Path(design_path("commands/gate-red.md")).read_text(encoding="utf-8")
    text = " ".join(whole.split())  # the wrapping of the page never hides a word
    # one rule for every git read of the reader (fix-red-gate-packet-words-C2-1)
    assert "git cat-file --batch-check" in text
    assert "never read as a fact of ancestry or of absence" in text
    # the shallow clone's limit (ORCH-825)
    assert "a commit at the cut is never named as the writer" in text
    assert "this clone's history is cut at it and the writer cannot be read" in text
    # the third way's limit, stated (ORCH-826)
    assert "the third way reads the merged commit's first parent as the integration side" in text
    # the named limit H4 (riding the round): the project's own ignore list reads too
    assert (", the project's own ignore list included: a commit that only "
            "rewrote the lines is named as their writer") in text
    # the two words of a fault (co-final-product-60-C1-2): the blame and the
    # shallowness read are said whole, a read about one commit is said of
    # that commit's part alone
    assert ("a fault of the blame or of the shallowness read as "
            "`the gate could not read which commit wrote them`") in text
    assert ("a fault of a read about one commit as "
            "`its delivery record could not be read`") in text
    # the named limit H7 (ORCH-922, way (B)): a history a person cut with
    # the repository's grafts file is read as git shows it, so the commit
    # at the cut may be named; a cut made with a replace ref is not, for
    # the tool's git children read history as the objects hold it
    # (ORCH-1429), and the true writer is named
    assert ("A history a person cut with the repository's grafts file "
            "is read as git shows it") in text
    assert ("the line may name the commit at the cut as the writer, and its "
            "story as the delivery") in text
    assert ("A cut made with a replace ref is not read as git shows it") in text
    assert "follow no replace ref" in text


# --------------------------------------------------------------------------
# Round 3 (co-final-product-60): one rule for every git read of the reader
# (fix-red-gate-packet-words-C2-1), the last resort's own test
# (fix-red-gate-packet-words-C2-2), and the shallow clone's limit (ORCH-825).


_READER_DOUBLES = {
    "blame": '[ "$1" = blame ]',
    "existence": '[ "$1" = cat-file ] && [ "$2" = --batch-check ]',
    "rev-list": '[ "$1" = rev-list ] && [ "$5" = "{merged}" ]',
    "ancestor": ('[ "$1" = merge-base ] && [ "$3" = "{written}" ]'
                 ' && [ "$4" = "{merged}" ]'),
    "first-parent": ('[ "$1" = merge-base ] && [ "$3" = "{written}" ]'
                     ' && [ "$4" = "{parent}" ]'),
    "shallow": '[ "$1" = rev-parse ] && [ "$2" = --path-format=absolute ]',
}

_READER_DOUBLE = ('#!/bin/sh\nif {condition}; then\n'
                  '  echo "git double: {read} broke" >&2\n  exit {code}\nfi\n'
                  'exec {git} "$@"\n')


@pytest.mark.parametrize(
    "read,code",
    [(read, code) for read in _READER_DOUBLES for code in (128, 124)],
    ids=[f"{read}-{code}" for read in _READER_DOUBLES for code in (128, 124)])
def test_a_faulting_read_is_said_never_a_fact(tmp_path, monkeypatch, read, code):
    """Each of the reader's git reads -- the blame, the existence read, the
    rev-list of the merged commit, merge-base on the commit, merge-base on
    its first parent, and the one shallowness read -- faults alone (exit 128,
    then the timed-out shape 124), through a double that faults that read and
    nothing else: the gate's verdict is the base's, and under a fault the
    bracket never states a fact of ancestry ('no story's delivery record
    holds', 'more than one') that a fault took away."""
    import os

    made = {}

    def history(root):
        made["m"], made["x"] = _merged(root, "S-4.01: median",
                                       appends=[("tally/stats.py", MEDIAN)])
        _closure(root, "S-4.01", made["m"])

    root, run = _world(tmp_path, history)
    _stub(root, "tally/stats.py", MEDIAN_BODY, "median")
    gate_project.commit_story(root, _tests("median"), "the tests step stubs what the base holds")
    made["parent"] = _git(root, "rev-parse", made["m"] + "^")
    bindir = Path(tmp_path) / "bin"
    bindir.mkdir(exist_ok=True)
    script = bindir / "git"
    script.write_text(_READER_DOUBLE.format(
        read=read, code=code, git=_GIT,
        condition=_READER_DOUBLES[read].format(merged=made["m"], written=made["x"],
                                               parent=made["parent"])),
        encoding="utf-8")
    script.chmod(0o755)
    monkeypatch.setenv("PATH", str(bindir) + os.pathsep + os.environ.get("PATH", ""))
    gate_code, result, err = _run_red(root, run)
    # the blame's and the shallowness read's faults cost the whole bracket;
    # a fault of any read behind them costs the record's answer and the
    # commit stays named, unread
    said_whole = read in ("blame", "shallow")
    bracket = (COULD_NOT_READ if said_whole
               else f" (written by {made['x'][:12]}, its delivery record could not be read)")
    _assert_shapes(result, gate_code,
                   [_expected_removal_line("tally/stats.py", bracket)], False)
    _assert_metrics(result)
    line = result["failures"][0]
    assert "no story's delivery record holds" not in line, line
    assert "more than one" not in line, line


def test_the_last_resort_answers_could_not_read(monkeypatch, tmp_path):
    from vsdd.gates import delivered

    def boom(*answer_args):
        raise TypeError("boom")

    monkeypatch.setattr(delivered, "_answer", boom)
    # the last resort of the body: a fault the reads do not name themselves
    # costs the bracket's words and never raises into the gate
    assert delivered.wrote(tmp_path, tmp_path, "HEAD", "tally/stats.py", [1]) \
        == COULD_NOT_READ


def _write_shallow(root, commit):
    """The file git reads to know the history is cut, written as
    ``git clone --depth`` writes it: the commit stands in it, a line."""
    found = _git(root, "rev-parse", "--git-common-dir")
    common = Path(found)
    if not common.is_absolute():
        common = Path(root) / common
    (common / "shallow").write_text(commit + "\n", encoding="utf-8")
    assert _git(root, "rev-parse", "--is-shallow-repository") == "true"


def test_a_shallow_history_names_the_cut_and_never_the_writer(tmp_path):
    made = {}

    def history(root):
        made["a"] = _commit(root, "S-4.01: median", appends=[("tally/stats.py", MEDIAN)])
        _closure(root, "S-4.01", made["a"])
        made["b"] = _commit(root, "S-5.01: spread", appends=[("tally/stats.py", SPREAD)])
        _closure(root, "S-5.01", made["b"])

    root, run = _world(tmp_path, history)
    # the clone is cut at S-5.01's delivery: the blame of the base's file
    # gives every line older than the cut to the commit at the cut, so the
    # medians' writer is named as S-5.01's commit
    _write_shallow(root, made["b"])
    _stub(root, "tally/stats.py", MEDIAN_BODY, "median")
    gate_project.commit_story(root, _tests("median"), "the tests step stubs what the base holds")
    exit_code, result, err = _run_red(root, run)
    # the commit at the cut is never named as the writer and no story is
    # named, S-5.01's record holding that very commit
    line = _expected_removal_line(
        "tally/stats.py",
        f" (written by {made['b'][:12]}, this clone's history is cut at it "
        "and the writer cannot be read)")
    _assert_shapes(result, exit_code, [line], False)
    _assert_metrics(result)
    assert "S-4.01" not in result["failures"][0], result["failures"]
    assert "S-5.01" not in result["failures"][0], result["failures"]


def test_a_shallow_history_cut_at_a_hand_commit_says_so(tmp_path):
    made = {}

    def history(root):
        made["a"] = _commit(root, "S-4.01: median", appends=[("tally/stats.py", MEDIAN)])
        _closure(root, "S-4.01", made["a"])
        made["h"] = _commit(root, "a hand commit", writes=[("notes.txt", "by hand\n")])

    root, run = _world(tmp_path, history)
    _write_shallow(root, made["h"])
    _stub(root, "tally/stats.py", MEDIAN_BODY, "median")
    gate_project.commit_story(root, _tests("median"), "the tests step stubs what the base holds")
    exit_code, result, err = _run_red(root, run)
    # the cut hides S-4.01's commit behind the hand commit: without the
    # shallow read the line said 'no story's delivery record holds' although
    # a record holds the writer; now the cut is named and no story is
    line = _expected_removal_line(
        "tally/stats.py",
        f" (written by {made['h'][:12]}, this clone's history is cut at it "
        "and the writer cannot be read)")
    _assert_shapes(result, exit_code, [line], False)
    _assert_metrics(result)
    assert "no story's delivery record holds" not in result["failures"][0]
    assert "S-4.01" not in result["failures"][0]


def test_the_same_history_in_a_full_clone_still_names_the_writer(tmp_path):
    made = {}

    def history(root):
        made["a"] = _commit(root, "S-4.01: median", appends=[("tally/stats.py", MEDIAN)])
        _closure(root, "S-4.01", made["a"])
        made["b"] = _commit(root, "S-5.01: spread", appends=[("tally/stats.py", SPREAD)])
        _closure(root, "S-5.01", made["b"])

    root, run = _world(tmp_path, history)
    assert _git(root, "rev-parse", "--is-shallow-repository") == "false"
    _stub(root, "tally/stats.py", MEDIAN_BODY, "median")
    gate_project.commit_story(root, _tests("median"), "the tests step stubs what the base holds")
    exit_code, result, err = _run_red(root, run)
    # no cut: the blame reads past S-5.01's delivery to the writer, and the
    # delivering story is named (the shallow limit never narrows a full clone)
    _assert_shapes(result, exit_code, [_expected_removal_line(
        "tally/stats.py", f" (written by {made['a'][:12]}, the delivery of S-4.01)")], False)
    _assert_metrics(result)


# the double execs the git the PATH holds -- resolved by the test before the
# double is put on the PATH (ORCH-928) -- never a git named by its full path
_CHILD_LOGGER = ('#!/bin/sh\nprintf \'%s\\n\' "$*" >> "${{CHILD_LOG:?}}"\n'
                 'exec {git} "$@"\n')


def test_a_shallow_file_that_cannot_be_read_is_said(tmp_path, monkeypatch):
    """The repository is shallow and the shallow file cannot be read: the
    read's fault is not the answer 'no cut' (the class of C2-1) -- it is
    said, the bracket answers could-not-read whole, and no writer and no
    story is named."""
    from vsdd.gates import delivered

    tree = tmp_path / "tree"
    tree.mkdir()
    _git(tree, "init", "-q", "-b", "develop")
    _commit(tree, "S-4.01: median, by hand", writes=[("tally/stats.py", MEDIAN)])
    _write_shallow(tree, _git(tree, "rev-parse", "HEAD"))

    real_path = delivered.Path

    class LockedPath(real_path):
        def read_text(self, *args, **kwargs):
            raise OSError("the shallow file is locked")

    monkeypatch.setattr(delivered, "Path", LockedPath)
    # an OSError of the file read is raised out of _cuts and said by the
    # caller: the bracket answers could-not-read whole, never a writer
    assert delivered.wrote(tree, tree, "HEAD", "tally/stats.py", [1]) == COULD_NOT_READ


_SHALLOW_PLAY = ('#!/bin/sh\n'
                 'if [ "$1" = rev-parse ] && [ "$2" = --path-format=absolute ]; then\n'
                 '    printf {answer}\n'
                 '    exit 0\n'
                 'fi\n'
                 'exec {git} "$@"\n')


def _play_shallow_answer(tmp_path, monkeypatch, answer, git):
    """A git on the PATH that answers the reader's one shallowness read with
    ``answer`` (a printf format and its arguments, so the crafted answer
    reaches the reader as real git's would) and hands every other read to
    the real ``git``."""
    import os

    bindir = tmp_path / "bin"
    bindir.mkdir()
    script = bindir / "git"
    script.write_text(_SHALLOW_PLAY.format(answer=answer, git=git), encoding="utf-8")
    script.chmod(0o755)
    monkeypatch.setenv("PATH", str(bindir) + os.pathsep + os.environ.get("PATH", ""))


def test_a_false_answer_with_an_empty_path_line_is_said(tmp_path, monkeypatch):
    """The shallowness read answers `false` and no path at all (ORCH-928):
    that is not the read's own no -- `false` and a path is -- so the answer
    faults in _cuts and the bracket answers could-not-read whole; no cut,
    no writer and no story is named. Measured on the base
    (co-final-product-94, 2026-12-06): the read's GitError, said whole."""
    from vsdd.gates import delivered

    tree = tmp_path / "tree"
    tree.mkdir()
    _git(tree, "init", "-q", "-b", "develop")
    _commit(tree, "S-4.01: median", writes=[("tally/stats.py", MEDIAN)])
    _play_shallow_answer(tmp_path, monkeypatch, "'false\\n\\n'", shutil.which("git"))
    written = delivered.wrote(tree, tree, "HEAD", "tally/stats.py", [1])
    assert written == COULD_NOT_READ, written


def test_a_false_answer_whose_path_names_no_file_reads_no_cut(tmp_path, monkeypatch):
    """The shallowness read answers `false` and a path that names no file
    (ORCH-928): the read's own no is taken without the file, so no cut is
    named and the writer is read as the full clone's. Measured on the base
    (co-final-product-94, 2026-12-06): the file is never read, and the
    writer is named without a story."""
    from vsdd.gates import delivered

    tree = tmp_path / "tree"
    tree.mkdir()
    _git(tree, "init", "-q", "-b", "develop")
    head = _commit(tree, "S-4.01: median", writes=[("tally/stats.py", MEDIAN)])
    missing = Path(tmp_path) / "no-such-shallow"
    assert not missing.exists()
    answer = f"'false\\n%s\\n' '{missing}'"
    _play_shallow_answer(tmp_path, monkeypatch, answer, shutil.which("git"))
    written = delivered.wrote(tree, tree, "HEAD", "tally/stats.py", [1])
    assert written == (f" (written by {head[:12]}, a commit no story's "
                       "delivery record holds)"), written
    assert "history is cut" not in written, written


def test_a_false_answer_with_an_empty_second_line_faults(tmp_path, monkeypatch):
    """The shallowness read answers `false` and an empty second line
    (ORCH-928: the raw answer is 'false\\n\\n\\n', and gitrun.git strips one
    trailing newline, so the reader sees `false` and an empty second line).
    The empty second line names no path, so the false branch's own guard
    (`and lines[1]`) holds the answer off and it faults in _cuts: the
    bracket answers could-not-read whole; no cut, no writer and no story is
    named. Measured on the base (co-final-product-94, 2026-12-06): the
    read's GitError, said whole."""
    from vsdd.gates import delivered

    tree = tmp_path / "tree"
    tree.mkdir()
    _git(tree, "init", "-q", "-b", "develop")
    _commit(tree, "S-4.01: median", writes=[("tally/stats.py", MEDIAN)])
    _play_shallow_answer(tmp_path, monkeypatch, "'false\\n\\n\\n'", shutil.which("git"))
    written = delivered.wrote(tree, tree, "HEAD", "tally/stats.py", [1])
    assert written == COULD_NOT_READ, written


def test_no_double_names_git_by_its_full_path():
    """Every git double of this file execs the git the module resolved from
    the PATH (_GIT, co-final-product-94-C1-2): no double hands on a git
    named by its full path, so the doubles hold on a machine whose git
    lives elsewhere. The needle is built from two pieces, or this file's
    own text would carry it and the test would fail."""
    mine = Path(__file__).read_text(encoding="utf-8")
    assert ("/" + "usr/bin/git") not in mine


def _verb(call):
    """The git verb of one logged child: its first word that is no option
    and no value of ``-c`` or ``-C``."""
    skip = False
    for word in call.split():
        if skip:
            skip = False
        elif word in ("-c", "-C"):
            skip = True
        elif not word.startswith("-"):
            return word
    return ""


@pytest.mark.parametrize("cut", [False, True], ids=["a-full-clone", "a-shallow-clone"])
def test_the_shallow_read_is_one_rev_parse_child(tmp_path, monkeypatch, cut):
    """The reader's shallowness read is one git child a place: a single
    rev-parse whose two answers -- the shallowness and the file's absolute
    path -- arrive in one call, never two rev-parse children. Counted in a
    full clone and in a shallow one (co-final-product-60-C1-1, part 4): only
    where the history is cut does a read split in two start its second
    child, so the full clone alone cannot measure it."""
    import os

    tree = tmp_path / "tree"
    tree.mkdir()
    _git(tree, "init", "-q", "-b", "develop")
    _commit(tree, "S-4.01: median", writes=[("tally/stats.py", MEDIAN)])
    head = _git(tree, "rev-parse", "HEAD")
    _closure(tree, "S-4.01", head)
    if cut:
        # the history is cut at the head, before the double goes on the PATH
        _write_shallow(tree, head)
    # every git child of the reader is logged by the double on the PATH
    # (it execs the real git), so the count is taken as the reads happen
    bindir = tmp_path / "bin"
    bindir.mkdir()
    script = bindir / "git"
    script.write_text(_CHILD_LOGGER.format(git=_GIT), encoding="utf-8")
    script.chmod(0o755)
    log = tmp_path / "children.log"
    monkeypatch.setenv("CHILD_LOG", str(log))
    monkeypatch.setenv("PATH", str(bindir) + os.pathsep + os.environ.get("PATH", ""))

    from vsdd.gates import delivered

    written = delivered.wrote(tree, tree, "HEAD", "tally/stats.py", [1])
    assert "written by" in written, written
    calls = log.read_text(encoding="utf-8").splitlines()
    shallow = [one for one in calls if "--path-format=absolute" in one]
    assert len(shallow) == 1, calls
    # every rev-parse child counts, however it is spelled: exactly one
    assert [_verb(one) for one in calls].count("rev-parse") == 1, calls
    if cut:
        # the one read named the cut: the commit at it is not named as the
        # writer and no story is named
        assert written == (f" (written by {head[:12]}, this clone's history is "
                           "cut at it and the writer cannot be read)"), written
