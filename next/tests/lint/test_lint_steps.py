"""T25, T26: the step-name lint (D10, S4B-verdicts-2) over fixtures and over
every shipped workflow script and toy. No test here starts Node."""

from __future__ import annotations

import importlib.util
import re
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

_spec = importlib.util.spec_from_file_location("vsdd_sl_steps", NEXT / "tests" / "lint" / "shipped_lint.py")
SL = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(SL)


def _converge(second_arg: str) -> str:
    return (
        "await converge({\n"
        "  review: async (pass) => {\n"
        f"    const r = await step('adversary', {second_arg}, 'S-1.01', 'task', {{}})\n"
        "  },\n"
        "})\n"
    )


class TestStepNameCases(unittest.TestCase):
    """T25: the three forms; the refuse cases; what is not read."""

    def test_the_three_forms(self):
        for name in (
            "`review-adversary-l${loop}-p${pass}`",
            "`review-${lens}-l${loop}-p${pass}`",
            "`fix-implementer-l1-p${fixPass}`",
            "`arbitrate-l${loop}`",
        ):
            self.assertEqual(SL.step_name_problems(_converge(name)), [], name)

    def test_a_word_slot_where_an_interpolation_belongs_fails(self):
        # WR-lint-7: the p slot, and arbitrate's l slot, are interpolations, so
        # no name repeats on every pass; the plan's break, `-p made optional`,
        # fails the missing-p case.
        for name in (
            "`review-adversary-l1-p2`",
            "`review-x-l1`",
            "`fix-x-l${l}-p1`",
            "`arbitrate-l1`",
        ):
            problems = SL.step_name_problems(_converge(name))
            self.assertTrue(any("not one of the three forms" in p for p in problems), name)

    def test_a_plain_word_fails(self):
        problems = SL.step_name_problems(_converge("`check`"))
        self.assertTrue(any("no template literal" in p or "not one of the three forms" in p for p in problems))

    def test_a_ternary_second_argument_fails(self):
        problems = SL.step_name_problems(_converge("cond ? `review-x-l${l}-p${p}` : `arbitrate-l${l}`"))
        self.assertTrue(problems, "a ternary is not one template literal")

    def test_a_missing_p_interpolation_fails(self):
        problems = SL.step_name_problems(_converge("`review-x-l${loop}pass`"))
        self.assertTrue(any("not one of the three forms" in p for p in problems))

    def test_a_step_outside_converge_is_not_read(self):
        script = "const r = await step('a', `totally-unchecked-${x}`, s, t, {})\n"
        self.assertEqual(SL.step_name_problems(script), [])

    def test_a_bad_prefixed_name_outside_converge_is_named(self):
        # WV-6/D10: outside converge(, a name that is a template literal
        # beginning review-, fix- or arbitrate- holds the same three forms;
        # a bad one is named.
        script = "const r = await step('a', `review-bad-name`, s, t, {})\n"
        problems = SL.step_name_problems(script)
        self.assertTrue(any("not one of the three forms" in p for p in problems), problems)

    def test_setup_outside_converge_passes(self):
        # 'setup' outside converge( is another name: not read, no problem.
        script = "const r = await step('a', `setup`, s, t, {})\n"
        self.assertEqual(SL.step_name_problems(script), [])

    def test_a_converge_that_never_closes_is_not_read(self):
        script = "await converge({\n  review: async () => {\n    await step('a', `check`, s)\n"
        self.assertEqual(SL.step_name_problems(script), [])


class TestLiveWorkflows(unittest.TestCase):
    """T26: every workflow script and toy passes; one with converge( yields a
    name."""

    def test_every_script_and_toy_is_clean(self):
        for directory in (PLUGIN / "workflows", NEXT / "tests" / "workflows" / "toys"):
            for path in sorted(directory.glob("*.js")):
                with self.subTest(script=path.name):
                    self.assertEqual(SL.step_name_problems(path.read_text(encoding="utf-8")), [], path)

    def test_one_script_with_a_converge_yields_a_name(self):
        body = (PLUGIN / "workflows" / "story.js").read_text(encoding="utf-8")
        self.assertIn("converge(", body)
        toy = (NEXT / "tests" / "workflows" / "toys" / "toy-build.js").read_text(encoding="utf-8")
        self.assertTrue(SL.step_name_problems(toy) == [], "the toy is clean")
        # the recognised names are really there: count them from the text, so
        # a vacuous reading -- one that answers [] whatever the script holds --
        # fails here (WR-lint-9).
        names = re.findall(
            r"`(?:review|fix)-(?:\$\{[^`]*\}|[A-Za-z0-9_]+)-l(?:\$\{[^`]*\}|[A-Za-z0-9_]+)-p\$\{[^`]*\}`"
            r"|`arbitrate-l\$\{[^`]*\}`",
            body,
        )
        self.assertGreaterEqual(len(names), 3, names)
        problems = SL.step_name_problems(body)
        self.assertEqual(problems, [], problems)
        corrupt = body.replace(names[0], "`broken-name`", 1)
        self.assertNotEqual(corrupt, body)
        self.assertTrue(SL.step_name_problems(corrupt), "the reading is not vacuous")


if __name__ == "__main__":
    unittest.main()
