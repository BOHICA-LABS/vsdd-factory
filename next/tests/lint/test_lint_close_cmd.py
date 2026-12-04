"""T12: ``check.py e2e-smoke``, the table of lint-close.md 3.2 through
``main``, a stub runner under ``tmp_path`` (the plan's section 7). Every
row of the table runs through ``main``, the child's argv, cwd and closed
standard input are held, and a real SIGINT to the process group takes the
runner's own interrupt path and answers 130 (WR-lint-first-1)."""

from __future__ import annotations

import importlib.util
import io
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]

_ck_spec = importlib.util.spec_from_file_location("vsdd_ck_cmd_close", NEXT / "tools" / "check.py")
CK = importlib.util.module_from_spec(_ck_spec)
assert _ck_spec.loader is not None
_ck_spec.loader.exec_module(CK)

#: The exit of the stub runner, set by each case.
STUB_EXIT = 0


def _stub_runner(path: Path, body: str) -> Path:
    """The stub runner is a Python file: the child is
    ``[sys.executable, -B, runner]`` (3.2)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    return path


class SmokeTable(unittest.TestCase):
    """Each row of 3.2's table, with a stub runner the child runs."""

    def setUp(self):
        self.holder = tempfile.TemporaryDirectory(prefix="vsdd-cmd-smoke-")
        self.addCleanup(self.holder.cleanup)
        self.original_next = CK.NEXT
        self.original_runner = CK.SMOKE_RUNNER
        self.buffer = io.StringIO()
        self.stdout = sys.stdout

    def tearDown(self):
        CK.NEXT = self.original_next
        CK.SMOKE_RUNNER = self.original_runner
        sys.stdout = self.stdout

    def _runner(self, body: str) -> Path:
        runner = _stub_runner(Path(self.holder.name) / "tests" / "e2e" / "smoke" / "run.py", body)
        CK.SMOKE_RUNNER = runner
        CK.NEXT = Path(self.holder.name)
        return runner

    def _smoke_lines(self) -> tuple[int, str]:
        """Every row of 3.2 travels through ``main`` (WR-lint-first-11): the
        exit and the last line are the command's own."""
        sys.stdout = self.buffer
        try:
            code = CK.main(["e2e-smoke"])
        finally:
            sys.stdout = self.stdout
        return code, self.buffer.getvalue().strip().splitlines()[-1]

    def test_an_absent_runner_refuses_with_the_remedy(self):
        CK.SMOKE_RUNNER = Path(self.holder.name) / "nowhere" / "run.py"
        CK.NEXT = Path(self.holder.name)
        code, last = self._smoke_lines()
        self.assertEqual(code, 2)
        self.assertEqual(
            last,
            "check.py e2e-smoke cannot run: tests/e2e/smoke/run.py is absent (package E1). Nothing was run.",
        )

    def test_exit_zero_and_one_pass_and_fail(self):
        for exit_code, word in ((0, "passed"), (1, "failed")):
            with self.subTest(exit_code=exit_code):
                self._runner(f"import sys; sys.exit({exit_code})\n")
                self.buffer = io.StringIO()
                code, last = self._smoke_lines()
                self.assertEqual(code, exit_code)
                self.assertEqual(last, f"check: e2e-smoke {word}")

    def test_refused_and_interrupted_keep_their_codes(self):
        for exit_code, last_line in (
            (2, "check: e2e-smoke refused: see the runner's line above"),
            (130, "check: e2e-smoke interrupted"),
        ):
            with self.subTest(exit_code=exit_code):
                self._runner(f"print('runner says'); import sys; sys.exit({exit_code})\n")
                self.buffer = io.StringIO()
                code, last = self._smoke_lines()
                self.assertEqual(code, exit_code)
                self.assertEqual(last, last_line)

    def test_any_other_code_cannot_measure(self):
        self._runner("import sys; sys.exit(7)\n")
        code, last = self._smoke_lines()
        self.assertEqual(code, 1)
        self.assertIn("FAIL e2e-smoke: cannot measure: the runner exited 7", last)

    def test_a_child_that_cannot_start_cannot_measure(self):
        # An OSError from the child's start cannot measure (5.1), exit 1.
        runner = Path(self.holder.name) / "tests" / "e2e" / "smoke" / "run.py"
        runner.parent.mkdir(parents=True, exist_ok=True)
        runner.write_text("import sys; sys.exit(0)\n", encoding="utf-8")
        CK.SMOKE_RUNNER = runner
        CK.NEXT = Path(self.holder.name)

        def raising_popen(*args, **kwargs):
            raise OSError("spawn failed")

        original = CK.subprocess.Popen
        CK.subprocess.Popen = raising_popen
        try:
            code, last = self._smoke_lines()
        finally:
            CK.subprocess.Popen = original
        self.assertEqual(code, 1)
        self.assertIn("FAIL e2e-smoke: cannot measure", last)

    def test_main_returns_the_runners_code(self):
        self._runner("import sys; sys.exit(130)\n")
        code = CK.main(["e2e-smoke"])
        self.assertEqual(code, 130)

    def test_the_codes_returned_are_smoke_exits_keys(self):
        # The child runs with -B, a closed standard input and the root as
        # its working directory (3.1); the codes are SMOKE_EXITS' keys.
        self._runner("import sys; sys.exit(0)\n")
        captured = {}

        class FakePopen:
            def __init__(self, command, **kwargs):
                captured["command"] = command
                captured["kwargs"] = kwargs

            def wait(self):
                return 0

        original = CK.subprocess.Popen
        CK.subprocess.Popen = FakePopen
        try:
            CK._smoke()
        finally:
            CK.subprocess.Popen = original
        self.assertEqual(set(CK.SMOKE_EXITS), {0, 1, 2, 130})
        self.assertIn("-B", captured["command"])
        self.assertEqual(captured["kwargs"].get("stdin"), subprocess.DEVNULL)
        # The runner runs at the tree's root: its own relative paths resolve.
        self.assertEqual(captured["kwargs"].get("cwd"), str(Path(self.holder.name)))

    def test_the_usage_line_holds_with_e2e_smoke(self):
        self.assertEqual(CK.main(["nope"]), 2)
        self.assertEqual(CK.main(["static", "e2e-smoke"]), 2)


class SmokeInterrupt(unittest.TestCase):
    """cmd::interrupt (WR-lint-first-1): Ctrl-C sends SIGINT to the whole
    foreground group. The parent ignores it while the runner runs, the
    runner's own interrupt path finishes -- its report is written -- and
    ``check.py e2e-smoke`` answers with the runner's 130 and its last line.
    The break, the parent's SIG_IGN dropped, leaves the parent dead of the
    KeyboardInterrupt and this test red."""

    def test_ctrl_c_interrupts_through_the_group(self):
        holder = tempfile.TemporaryDirectory(prefix="vsdd-cmd-interrupt-")
        self.addCleanup(holder.cleanup)
        root = Path(holder.name)
        start = root / "started.flag"
        report = root / "report.json"
        runner = root / "tests" / "e2e" / "smoke" / "run.py"
        runner.parent.mkdir(parents=True)
        # The runner writes its start flag (the handler installed), sleeps
        # like a leg would, and on SIGINT writes the report, lingers a
        # moment -- the parent must be inside its wait when its own copy of
        # the signal lands, never already unwound -- and exits 130.
        runner.write_text(
            "import signal, sys\n"
            f"def handler(signum, frame):\n"
            f"    open({str(report)!r}, 'w').write('interrupted')\n"
            "    import time\n"
            "    time.sleep(0.5)\n"
            "    sys.exit(130)\n"
            "signal.signal(signal.SIGINT, handler)\n"
            f"open({str(start)!r}, 'w').close()\n"
            "import time\n"
            "time.sleep(60)\n",
            encoding="utf-8",
        )
        driver = root / "driver.py"
        driver.write_text(
            "import importlib.util, signal, sys\n"
            "from pathlib import Path\n"
            "# A plain foreground parent: SIGINT raises, whoever ran us.\n"
            "signal.signal(signal.SIGINT, signal.default_int_handler)\n"
            "spec = importlib.util.spec_from_file_location(\n"
            f"    'ck', {str(NEXT / 'tools' / 'check.py')!r})\n"
            "ck = importlib.util.module_from_spec(spec)\n"
            "spec.loader.exec_module(ck)\n"
            f"ck.SMOKE_RUNNER = Path({str(runner)!r})\n"
            f"ck.NEXT = Path({str(root)!r})\n"
            "sys.exit(ck.main(['e2e-smoke']))\n",
            encoding="utf-8",
        )
        proc = subprocess.Popen(
            [sys.executable, "-B", str(driver)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            start_new_session=True,
        )
        try:
            # The event, not a sleep: the runner signals its handler is
            # installed by writing the start file.
            limit = time.monotonic() + 60
            while time.monotonic() < limit and not start.exists():
                if proc.poll() is not None:
                    break
                time.sleep(0.05)
            self.assertTrue(start.exists(), "the stub runner never signalled its start")
            os.killpg(proc.pid, signal.SIGINT)
            code = proc.wait(timeout=180)
            out = proc.stdout.read().decode()
            err = proc.stderr.read().decode()
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=30)
        self.assertEqual(code, 130, out + err)
        self.assertEqual(
            out.strip().splitlines()[-1] if out.strip() else "", "check: e2e-smoke interrupted"
        )
        # The runner's interrupt path finished: the report is on the disk.
        self.assertTrue(report.is_file(), err)


if __name__ == "__main__":
    unittest.main()
