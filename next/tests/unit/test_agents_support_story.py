"""Unit agents-support story tests: a chore or docs story reaches its agent
and a method that exists and is listed (wave-2 plan agents-support.md, rows 1
to 7 and 13; section 7, ``U::served`` and ``U::unknown``).

Every case goes through the real survey (``vsdd survey story --json`` on the
story-ready project) and ``AF.listed_methods``; no process is started and no
test reads ``rewrite/spec``. Row 13's story names a method no agent lists:
the survey still resolves it, and the same two checks find no method file and
no listing -- the frame's Method sentence is what answers the agent, and the
plan gate (AS-1) is left to G5.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

from tests.unit import story_ready

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
sys.path.insert(0, str(PLUGIN / "py"))


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


AF = _load_module("test_agent_files_support_story", NEXT / "tests" / "lint" / "test_agent_files.py")

#: Rows 1 to 7: kind, impl_method, the agent, the method the story is served by.
SERVED = [
    ("chore", None, "devops", "repo-setup"),
    ("chore", "ci", "devops", "ci"),
    ("chore", "toolchain", "devops", "toolchain"),
    ("chore", "observability", "devops", "observability"),
    ("docs", None, "technical-writer", "docs"),
    ("docs", "claude-md", "technical-writer", "claude-md"),
    ("docs", "release-notes", "technical-writer", "release-notes"),
]


def _rewritten_project(root: Path, kind: str, impl_method) -> Path:
    """A story-ready project whose story names the kind and, when given, the
    stage method; the story file stays valid under the registry (id and title
    quoted by the loader this builder rides on)."""
    root = story_ready.make_project(root, story="S-9.01")
    story = root / ".factory" / "stories" / "E-9" / "S-9.01.md"
    lines = []
    for line in story.read_text(encoding="utf-8").splitlines():
        if line == "kind: fix":
            lines.append(f"kind: {kind}")
            if impl_method:
                lines.append(f"impl_method: {impl_method}")
        else:
            lines.append(line)
    story.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return root


def _survey_unit(root: Path, home: Path) -> dict:
    key = story_ready.write_caller(root)
    code, out, err = story_ready.run_vsdd(
        root, "survey", "story", "--subject", "S-9.01", "--json",
        environ={"HOME": str(home), "VSDD_CALLER": key},
    )
    if code != 0:
        raise AssertionError(f"the survey refused: {code} {err} {out}")
    units = json.loads(out)["units"]
    if not units:
        raise AssertionError("the survey answered no unit")
    return units[0]


def _served_checks(unit: dict, agent: str, method: str) -> list:
    """Rows 1 to 7, as checks over one survey unit: the survey names the agent
    and the method, the method has a file, and the agent lists it."""
    problems = []
    if unit["impl_agent"] != agent:
        problems.append(f"impl_agent {unit['impl_agent']!r}, expected {agent!r}")
    if unit["impl_method"] != method:
        problems.append(f"impl_method {unit['impl_method']!r}, expected {method!r}")
    if not (PLUGIN / "methods" / f"{method}.md").is_file():
        problems.append(f"methods/{method}.md is missing")
    listed = AF.listed_methods((PLUGIN / "agents" / f"{agent}.md").read_text(encoding="utf-8"))
    if method not in listed:
        problems.append(f"agents/{agent}.md does not list {method}")
    return problems


class TestStoryReachesItsMethod(unittest.TestCase):
    """U::served, rows 1 to 7."""

    def test_rows_one_to_seven_are_served(self):
        for kind, impl_method, agent, method in SERVED:
            with self.subTest(kind=kind, method=method):
                with tempfile.TemporaryDirectory(prefix="vsdd-agents-support-") as td:
                    base = Path(td)
                    root = _rewritten_project(base / f"proj-{method}", kind, impl_method)
                    unit = _survey_unit(root, base)
                    problems = _served_checks(unit, agent, method)
                self.assertEqual(problems, [], f"{method}: the story is not served")

    def test_break_a_method_with_no_file_ends_the_service(self):
        # Break (plan section 7): delete M/ci.md -- the survey still resolves
        # the override, and the file half of the check fails loudly. Shown on
        # the no-file case itself, since the shipped tree is not touched.
        with tempfile.TemporaryDirectory(prefix="vsdd-agents-support-") as td:
            base = Path(td)
            root = _rewritten_project(base / "proj", "chore", "no-such-method")
            unit = _survey_unit(root, base)
            problems = _served_checks(unit, "devops", "no-such-method")
        self.assertTrue(any("is missing" in p for p in problems), problems)


class TestUnknownMethod(unittest.TestCase):
    """U::unknown, row 13: the survey names the method; no file, no listing."""

    def test_impl_method_no_such_method_has_no_file_and_no_listing(self):
        with tempfile.TemporaryDirectory(prefix="vsdd-agents-support-") as td:
            base = Path(td)
            root = _rewritten_project(base / "proj", "chore", "no-such-method")
            unit = _survey_unit(root, base)
        self.assertEqual(unit["impl_agent"], "devops")
        self.assertEqual(unit["impl_method"], "no-such-method", "the survey must carry the story's override through")
        self.assertFalse(
            (PLUGIN / "methods" / "no-such-method.md").is_file(),
            "row 13: the method file must not exist",
        )
        listed = AF.listed_methods((PLUGIN / "agents" / "devops.md").read_text(encoding="utf-8"))
        self.assertNotIn("no-such-method", listed, "row 13: no agent may list the unknown method")

    def test_break_adding_the_name_to_the_agent_file_fails_the_listing_half(self):
        # Break (plan section 7): add the name to A/devops.md, on a scratch
        # copy of its text -- the listing half of row 13 must then fail.
        text = (PLUGIN / "agents" / "devops.md").read_text(encoding="utf-8")
        broken = text.replace("`repo-setup`", "`repo-setup`, `no-such-method`", 1)
        self.assertIn("no-such-method", AF.listed_methods(broken))


if __name__ == "__main__":
    unittest.main()
