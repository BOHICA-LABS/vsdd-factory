"""The build's widen duties (prelude.md section 7, b1 to b4): the generated
`CLOSE_RESERVE`, the `## Severity` heading as the reviewer mark, and the ties
of `HOLDERS` and `JOB_COMMANDS` to the tables they are views of.

Standard library only; run from ``next/``: ``uv run --no-sync python -B -m pytest
-q tests/lint/test_prelude_build.py``.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

_spec = importlib.util.spec_from_file_location("vsdd_build", NEXT / "tools" / "build.py")
build = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(build)


PRELUDE = NEXT / "workflow-lib" / "prelude.js"



def _strip_region(text: str, markers: tuple[str, str]) -> str:
    start = text.find(markers[0])
    end = text.find(markers[1])
    if start < 0 or end < 0:
        return text
    return text[:start].rstrip("\n") + "\n\n" + text[end + len(markers[1]):].lstrip("\n")


def _hand_lines(text: str) -> int:
    """The prelude's own lines, generated blocks out, as tools/check.py counts them."""
    body = _strip_region(_strip_region(text, build.TABLE_MARKERS), build.SCHEMA_MARKERS)
    return len(body.splitlines())


class TestReserve(unittest.TestCase):
    """b1: the reserve is generated from V/config.py and declared nowhere else."""

    def test_the_generated_block_carries_the_reserve(self):
        text = PRELUDE.read_text(encoding="utf-8")
        tables = build._generate_tables()
        match = re.search(r"^const CLOSE_RESERVE = (\d+);$", tables, re.M)
        self.assertIsNotNone(match, "the generated tables block carries const CLOSE_RESERVE")
        from vsdd.config import CLOSE_RESERVE as reserve

        self.assertEqual(int(match.group(1)), reserve, "the generated value is the configuration's")
        # PR declares it nowhere else (b1's break: write it by hand and the build drifts).
        hand = _strip_region(_strip_region(text, build.TABLE_MARKERS), build.SCHEMA_MARKERS)
        self.assertNotIn("const CLOSE_RESERVE", hand, "the prelude declares CLOSE_RESERVE by hand")

    def test_the_generate_reads_the_configuration_alive(self):
        """b1: the generated value follows the configuration when the build runs."""
        import vsdd.config as config

        saved = config.CLOSE_RESERVE
        try:
            config.CLOSE_RESERVE = 31
            self.assertIn("const CLOSE_RESERVE = 31;", build._generate_tables())
        finally:
            config.CLOSE_RESERVE = saved

    def test_a_bad_reserve_is_a_build_problem(self):
        """No int of 0 or more in the configuration: a build problem, nothing written."""
        import vsdd.config as config

        saved = config.CLOSE_RESERVE
        try:
            config.CLOSE_RESERVE = -1
            with self.assertRaises(build.MarkerProblem):
                build._generate_tables()
            config.CLOSE_RESERVE = "thirty"
            with self.assertRaises(build.MarkerProblem):
                build._generate_tables()
        finally:
            config.CLOSE_RESERVE = saved
        tables = build._generate_tables()
        self.assertIn("const CLOSE_RESERVE = 30;", tables)

    def test_build_check_reports_the_drift_and_the_problem_instead_of_a_traceback(self):
        """The build's own path: 31 in the configuration and no build is drift;
        a reserve that is no non-negative int is one problem line -- and
        ``--check`` writes nothing either way (WR-prelude-16)."""
        import vsdd.config as config

        before = PRELUDE.read_bytes()
        saved = config.CLOSE_RESERVE
        try:
            config.CLOSE_RESERVE = 31
            drifted, problems = build.build(check_only=True)
            self.assertEqual(problems, [], problems)
            self.assertIn("workflow-lib/prelude.js", drifted, "the generated reserve moved: --check names the drift")
            self.assertEqual(PRELUDE.read_bytes(), before, "check_only must not write the prelude")
            config.CLOSE_RESERVE = -1
            drifted, problems = build.build(check_only=True)
            self.assertEqual(drifted, [], drifted)
            self.assertEqual(len(problems), 1, problems)
            self.assertIn("CLOSE_RESERVE", problems[0])
            self.assertEqual(PRELUDE.read_bytes(), before, "check_only must not write the prelude")
        finally:
            config.CLOSE_RESERVE = saved


class TestSeverityHeading(unittest.TestCase):
    """b2: the stamps follow the heading, and the tier no longer counts
    (WB-prelude-4: the tier clause went with the column ``findings`` of
    tables/methods.toml, lint-close D12)."""

    def setUp(self):
        roster = {"tiers": {"planner": {"model": "fable"}, "builder": {"model": "sonnet"}, "reviewer": {"model": "opus"}, "clerk": {"model": "sonnet"}},
                  "agents": {"adversary": "reviewer", "technical-writer": "builder"}}
        self.roster = roster

    def test_the_heading_marks_a_reviewer(self):
        text = "You are a builder.\n\n## Severity\n\nWrite findings.\n"
        self.assertTrue(build.is_reviewer("someone", self.roster, text))
        self.assertFalse(build.is_reviewer("someone", self.roster, "You are a builder.\n"))
        # An indented heading and a longer heading are not the heading (5.1).
        self.assertFalse(build.is_reviewer("someone", self.roster, "## Severity levels\n"))
        self.assertFalse(build.is_reviewer("someone", self.roster, "  ## Severity\n"))

    def test_a_rostered_agent_without_it_is_no_reviewer_whatever_its_tier(self):
        self.assertFalse(build.is_reviewer("adversary", self.roster, "no heading here\n"))
        self.assertFalse(build.is_reviewer("technical-writer", self.roster, "no heading here\n"))
        self.assertTrue(build.is_reviewer("adversary", self.roster, "## Severity\n"))

    def test_a_file_with_the_heading_gets_both_regions_under_it(self):
        severity = (NEXT / "workflow-lib" / "severity.md").read_text(encoding="utf-8")
        keyrule = (NEXT / "workflow-lib" / "finding-key.md").read_text(encoding="utf-8")
        body = "---\nname: someone\n---\n\n## Rules\n- Be exact.\n\n## Severity\n\n## Inputs\nThe tree.\n"
        stamped = build._stamp_under_heading(body, severity, keyrule)
        lines = stamped.split("\n")
        heading = lines.index("## Severity")
        self.assertEqual(lines[heading + 1], build.SEVERITY_MARKERS[0], "the severity stamp follows the heading")
        self.assertIn(build.KEYRULE_MARKERS[0], stamped)
        self.assertLess(stamped.index(build.SEVERITY_MARKERS[0]), stamped.index("## Inputs"))
        # Stable under a re-stamp: the markers now exist, the replace path keeps them in place.
        wanted = build._stamp_region(stamped, build.SEVERITY_MARKERS, severity)
        wanted = build._stamp_region(wanted, build.KEYRULE_MARKERS, keyrule)
        self.assertEqual(wanted, stamped, "a second build does not move the regions")
        # Without the heading a non-rostered file gets nothing (b2's break: decide by tier alone
        # would leave this file unstamped).
        no_heading = "---\nname: someone\n---\n\n## Rules\n- Be exact.\n"
        self.assertFalse(build.is_reviewer("someone", self.roster, no_heading))


class TestTies(unittest.TestCase):
    """b3 and b4: HOLDERS is the walls table; the job commands are the agent-file job gates."""

    def test_holders_are_the_rows_that_do_not_deny_holdout(self):
        walls = (PLUGIN / "py" / "vsdd" / "policy" / "walls.toml").read_text(encoding="utf-8")
        rows = []
        for block in re.split(r"\n(?=\[)", walls):
            head = re.match(r'\[([^\]]+)\]', block)
            if not head:
                continue
            agent = head.group(1).strip('"')
            if not agent.startswith("vsdd-factory:"):
                continue
            deny = re.search(r"read_deny\s*=\s*\[([^]]*)\]", block)
            if not deny or '"holdout"' not in deny.group(1):
                rows.append(agent)
        holders = json.loads(fs_read_holders())
        self.assertEqual(holders, rows, "HOLDERS is the walls table's rows whose read_deny lacks holdout")

    def test_job_commands_are_the_agent_file_job_gates(self):
        # E7: the real module's attribute, not a stand-in; reused from sys.modules
        # when the run has already imported it.
        if "test_agent_files" in sys.modules:
            af = sys.modules["test_agent_files"]
            names = sorted(af.JOB_GATE_NAMES)
        else:
            af_spec = importlib.util.spec_from_file_location("test_agent_files", NEXT / "tests" / "lint" / "test_agent_files.py")
            af = importlib.util.module_from_spec(af_spec)
            af_spec.loader.exec_module(af)
            names = sorted(af.JOB_GATE_NAMES)
        prelude = PRELUDE.read_text(encoding="utf-8")
        match = re.search(r"const JOB_COMMANDS = \[([^\]]*)\]", prelude)
        self.assertIsNotNone(match, "the prelude declares JOB_COMMANDS")
        listed = sorted(re.findall(r"'([^']+)'", match.group(1)))
        gate_jobs = [f"gate {name}" for name in names]
        for job in gate_jobs:
            self.assertIn(job, listed, f"gate {job} is a job")
        # and the non-gate rows: story deliver, release, plan schedule, sync.
        for job in ("story deliver", "release", "plan schedule", "sync"):
            self.assertIn(job, listed, f"{job} is a job")
        self.assertNotIn("gate demo", listed, "gate demo is not a job")
        self.assertNotIn("gate plan", listed, "gate plan is not a job")


def fs_read_holders() -> str:
    """HOLDERS as harness.mjs computes it, read through Node."""
    import subprocess

    harness_url = str(NEXT / "tests" / "workflows" / "harness.mjs")
    script = (
        "import { pathToFileURL } from 'node:url';\n"
        f"const m = await import(pathToFileURL({harness_url!r}).href);\n"
        "console.log(JSON.stringify(m.HOLDERS));\n"
    )
    done = subprocess.run(
        ["node", "--input-type=module", "-e", script],
        cwd=str(NEXT), capture_output=True, text=True, timeout=60,
    )
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


if __name__ == "__main__":
    unittest.main()
