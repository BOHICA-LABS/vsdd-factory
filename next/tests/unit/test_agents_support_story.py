"""Unit agents-support story tests: a chore or docs story reaches its agent
and a method that exists and is listed (wave-2 plan agents-support.md, rows 1
to 7 and 13; section 7, ``U::served`` and ``U::unknown``).

Every case goes through the real survey (``vsdd survey story --json`` on the
story-ready project) and ``AF.listed_methods``; no process is started and no
test reads ``rewrite/spec``. Row 13's story names a method no agent lists: since
ORCH-526 the one home ``state/artifacts.py::check_text`` reads a story's
method keys for the write, ``vsdd validate``, the plan gate and the flush
alike, so the survey refuses the row-13 story at its flush and answers
``ok`` false with the story's file among the files refused (brought level
by ORCH-688; the served rows one to seven are untouched by it).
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
        # Brought level by ORCH-688: since ORCH-526 the flush is a fourth
        # reader of a story's method keys (way (A), one home), so the old
        # body -- the survey carries `impl_method: no-such-method` through
        # to a unit and the no-file half of _served_checks fails loudly, the
        # interim design of plan row 13 that left the case to G5's plan gate
        # (AS-1) -- is not what is any more. What is so now, asserted below:
        # the survey ends exit 1, `ok` false, no run id, no unit, the
        # story's file named among the files refused; `vsdd status --json`
        # names a problem validate_failed whose text holds impl_method, the
        # word no-such-method and the devops' own list. The old body's
        # no-file and no-listing halves stand word for word beneath them.
        with tempfile.TemporaryDirectory(prefix="vsdd-agents-support-") as td:
            base = Path(td)
            root = _rewritten_project(base / "proj", "chore", "no-such-method")
            key = story_ready.write_caller(root)
            code, out, err = story_ready.run_vsdd(
                root, "survey", "story", "--subject", "S-9.01", "--json",
                environ={"HOME": str(base), "VSDD_CALLER": key},
            )
            answer = json.loads(out)
            self.assertEqual(code, 1, err)
            self.assertFalse(answer["ok"], answer)
            self.assertEqual(answer["run_id"], "", answer)
            self.assertEqual(answer["units"], [], answer)
            self.assertIn(".factory/stories/E-9/S-9.01.md", answer["error"], answer)
            self.assertIn("the files refused", answer["error"], answer)
            _code, status_out, status_err = story_ready.run_vsdd(
                root, "status", "--json",
                environ={"HOME": str(base), "VSDD_CALLER": key},
            )
            problems = json.loads(status_out).get("problems", [])
            mine = [p for p in problems if p.get("code") == "validate_failed"]
            self.assertTrue(mine, (problems, status_err))
            text = " ".join(p.get("text", "") for p in mine)
            self.assertIn("impl_method", text, text)
            self.assertIn("no-such-method", text, text)
            self.assertIn("no method of the devops", text, text)
            self.assertIn("repo-setup", text, text)
            # the halves that read the shipped tree, kept word for word from
            # the old body
            self.assertFalse(
                (PLUGIN / "methods" / "no-such-method.md").is_file(),
                "the method file must not exist",
            )
            listed = AF.listed_methods(
                (PLUGIN / "agents" / "devops.md").read_text(encoding="utf-8"))
            self.assertNotIn("no-such-method", listed,
                             "no agent may list the unknown method")


class TestUnknownMethod(unittest.TestCase):
    """U::unknown, row 13: the survey names the method; no file, no listing."""

    def test_impl_method_no_such_method_has_no_file_and_no_listing(self):
        # Brought level by ORCH-688 (ORCH-526's flush, the one home serving
        # the flush too): the old body read the survey's unit and asserted
        # impl_agent devops and impl_method no-such-method carried through
        # to a unit -- the interim design of plan row 13. What is so now:
        # the survey's flush refuses the changed story, and `vsdd validate
        # --json` exits 1 with frontmatter_invalid for the key. The no-file
        # and no-listing halves of the old body stand word for word.
        with tempfile.TemporaryDirectory(prefix="vsdd-agents-support-") as td:
            base = Path(td)
            root = _rewritten_project(base / "proj", "chore", "no-such-method")
            key = story_ready.write_caller(root)
            code, out, err = story_ready.run_vsdd(
                root, "survey", "story", "--subject", "S-9.01", "--json",
                environ={"HOME": str(base), "VSDD_CALLER": key},
            )
            answer = json.loads(out)
            self.assertEqual(code, 1, err)
            self.assertFalse(answer["ok"], answer)
            self.assertEqual(answer["run_id"], "", answer)
            self.assertEqual(answer["units"], [], answer)
            self.assertIn(".factory/stories/E-9/S-9.01.md", answer["error"], answer)
            vcode, v_out, v_err = story_ready.run_vsdd(
                root, "validate", "--json",
                environ={"HOME": str(base), "VSDD_CALLER": key},
            )
            self.assertEqual(vcode, 1, (v_out, v_err))
            payload = json.loads(v_out)
            self.assertFalse(payload["ok"], payload)
            self.assertTrue(
                any(p["code"] == "frontmatter_invalid"
                    and "impl_method" in p["message"]
                    and "no-such-method" in p["message"]
                    for p in payload["problems"]),
                payload,
            )
            # the halves that read the shipped tree, kept word for word from
            # the old body
            self.assertFalse(
                (PLUGIN / "methods" / "no-such-method.md").is_file(),
                "row 13: the method file must not exist",
            )
            listed = AF.listed_methods(
                (PLUGIN / "agents" / "devops.md").read_text(encoding="utf-8"))
            self.assertNotIn("no-such-method", listed,
                             "row 13: no agent may list the unknown method")

    def test_break_adding_the_name_to_the_agent_file_fails_the_listing_half(self):
        # Break (plan section 7): add the name to A/devops.md, on a scratch
        # copy of its text -- the listing half of row 13 must then fail.
        text = (PLUGIN / "agents" / "devops.md").read_text(encoding="utf-8")
        broken = text.replace("`repo-setup`", "`repo-setup`, `no-such-method`", 1)
        self.assertIn("no-such-method", AF.listed_methods(broken))


if __name__ == "__main__":
    unittest.main()
