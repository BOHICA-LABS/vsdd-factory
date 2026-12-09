"""test_run_breaks.py: the breaks tool counts a row whose broken text is no Python apart and never as held (ORCH-1541).

Run: python3 -B rewrite/tools/test_run_breaks.py   (standard library only; exit 0 when every case passes).
It builds a small unit of its own under a temp folder (a git work tree with next/, one module, one test file and a
link to the main checkout's interpreter, which holds pytest), names that folder to the tool as UNIT_ROOT, and runs
the tool as a person does. Git is asked with a configuration of the test's own (GIT_CONFIG_GLOBAL in the temp
folder, GIT_CONFIG_NOSYSTEM=1): nothing of the person's configuration is read or written. RUN_BREAKS_TOOL names
another copy of the tool to measure (the test of a change before it is laid in)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = Path(os.environ.get("RUN_BREAKS_TOOL") or HERE / "run_breaks.py")
VENV = Path(os.environ.get("RUN_BREAKS_VENV") or "/Users/jmagady/dev2/vsdd-factory/next/.venv")

MODULE = '''def kind(n):
    if n > 0:
        return "positive"
    return "other"


def twice(n):
    return n * 2
'''
TESTS = '''import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_positive():
    import m  # loaded inside the test, as many landed tests load the product: a module that is no Python fails here
    assert m.kind(3) == "positive"


def test_twice():
    import m
    assert m.twice(2) == 4


def test_note():
    assert (Path(__file__).resolve().parents[1] / "note.txt").read_text() == "kept\\n"
'''
ROWS = [
    {"id": "parses-and-is-held", "file": "next/m.py", "old": 'return "positive"', "new": 'return "negative"',
     "tests": ["tests/test_m.py::test_positive"], "why": "the answer for a positive number"},
    {"id": "does-not-parse", "file": "next/m.py", "old": '        return "positive"\n', "new": "",
     "tests": ["tests/test_m.py::test_positive"], "why": "an if left with no body: no Python"},
    {"id": "parses-and-is-not-held", "file": "next/m.py", "old": "return n * 2", "new": "return n + n",
     "tests": ["tests/test_m.py::test_twice"], "why": "the same answer by another spelling"},
    {"id": "no-python-file", "file": "next/note.txt", "old": "kept", "new": "lost (",
     "tests": ["tests/test_m.py::test_note"], "why": "a file that is no Python is not parsed"},
]


class BreaksTool(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(tempfile.mkdtemp(prefix="test-run-breaks-"))
        cls.env = dict(os.environ, UNIT_ROOT=str(cls.root), GIT_CONFIG_GLOBAL=str(cls.root / "gitconfig"),
                       GIT_CONFIG_NOSYSTEM="1", PYTHONDONTWRITEBYTECODE="1", TMPDIR=str(cls.root / "tmp"))
        (cls.root / "gitconfig").write_text("[user]\n\tname = test\n\temail = test@example.invalid\n"
                                            "[commit]\n\tgpgsign = false\n", encoding="utf-8")
        (cls.root / "tmp").mkdir()
        unit = cls.root / "unit-a"
        (unit / "next" / "tests").mkdir(parents=True)
        (unit / "next" / "m.py").write_text(MODULE, encoding="utf-8")
        (unit / "next" / "note.txt").write_text("kept\n", encoding="utf-8")
        (unit / "next" / "tests" / "test_m.py").write_text(TESTS, encoding="utf-8")
        (unit / ".gitignore").write_text(".venv\n", encoding="utf-8")
        (unit / "next" / ".venv").symlink_to(VENV, target_is_directory=True)
        for args in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "a unit of the test's own"]):
            subprocess.run(["git", *args], cwd=unit, env=cls.env, check=True, capture_output=True)
        cls.table = cls.root / "rows.json"
        cls.table.write_text(json.dumps(ROWS), encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root, ignore_errors=True)

    def tool(self, *only):
        cmd = [sys.executable, "-B", str(TOOL), "unit-a", str(self.table)]
        if only:
            cmd += ["--only", *only]
        done = subprocess.run(cmd, env=self.env, capture_output=True, text=True, timeout=600)
        lines = [line for line in done.stdout.splitlines() if line.strip()]
        self.assertTrue(lines, done.stderr[-600:])
        return done.returncode, lines, json.loads(lines[-1])

    def test_a_row_whose_broken_text_is_no_python_is_counted_apart_and_never_held(self):
        code, lines, counts = self.tool("does-not-parse")
        self.assertEqual(counts.get("does_not_parse"), 1, lines)
        self.assertEqual(counts["held"], 0, lines)
        self.assertEqual(counts.get("does_not_parse_rows"), ["does-not-parse"], lines)
        self.assertEqual(code, 1)
        self.assertTrue(any(line.startswith("does-not-parse DOES NOT PARSE") for line in lines), lines)

    def test_the_whole_table_counts_each_row_once(self):
        code, lines, counts = self.tool()
        self.assertEqual({k: counts.get(k) for k in ("breaks", "held", "not_held", "does_not_parse", "control_failed",
                                                     "cannot_apply", "not_run")},
                         {"breaks": 4, "held": 2, "not_held": 1, "does_not_parse": 1, "control_failed": 0,
                          "cannot_apply": 0, "not_run": 0}, lines)
        self.assertEqual(code, 1)

    def test_a_row_that_parses_is_measured_as_before(self):
        code, lines, counts = self.tool("parses-and-is-held", "no-python-file")
        self.assertEqual((counts["held"], counts.get("does_not_parse", 0), code), (2, 0, 0), lines)
        self.assertNotIn("does_not_parse_rows", counts)

    def test_the_unit_is_left_as_it_stood(self):
        self.tool()
        unit = self.root / "unit-a"
        self.assertEqual((unit / "next" / "m.py").read_text(encoding="utf-8"), MODULE)
        status = subprocess.run(["git", "status", "--porcelain"], cwd=unit, env=self.env, capture_output=True, text=True)
        self.assertEqual(status.stdout.strip(), "")


if __name__ == "__main__":
    unittest.main(verbosity=1)
