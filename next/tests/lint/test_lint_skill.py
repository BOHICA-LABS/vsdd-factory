"""T10, T11, T12: L-SKILL a case per clause, L-BUDGET worked, both live
(lint.md sections 3.2 and 7). The tree builder is ``shipped_lint.plugin_tree``;
no fixture file ships."""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

_spec = importlib.util.spec_from_file_location("vsdd_sl_skill", NEXT / "tests" / "lint" / "shipped_lint.py")
SL = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(SL)

ROSTER = {
    "agents": {"researcher": "planner"},
    "workflows": {"story": {"calls": []}},
    "skills": {"x": "person", "status": "both"},
    "budgets": {"model_visible_skills": 1, "listed_description_chars": 4400, "skill_file_lines": 150},
}

DESCRIPTION = "d" * 200


def skill_text(name="x", **overrides):
    person = overrides.pop("person", True)
    keys = {
        "name": name,
        "description": DESCRIPTION,
        "disable-model-invocation": "true" if person else None,
    }
    keys = {k: v for k, v in {**keys, **overrides}.items() if v is not None}
    body = "\n".join(
        f"{k}: {'true' if v is True else 'false' if v is False else v}"
        for k, v in keys.items()
    )
    return f"---\n{body}\n---\n# {name}\nRead the thing.\n"


def write_skill(files, name, text, extra=None):
    files[f"skills/{name}/SKILL.md"] = text
    files.update(extra or {})


class SkillCase(unittest.TestCase):
    def problems(self, files, roster=ROSTER):
        with tempfile.TemporaryDirectory(prefix="vsdd-skill-case-") as td:
            plugin = SL.plugin_tree(td, files)
            return SL.skill_problems(plugin, roster)


class TestSkillCases(SkillCase):
    def test_a_clean_person_skill_passes(self):
        files = {}
        write_skill(files, "x", skill_text())
        self.assertEqual(self.problems(files), [])

    def test_a_missing_skill_md_is_named(self):
        with tempfile.TemporaryDirectory(prefix="vsdd-skill-case-") as td:
            plugin = SL.plugin_tree(td, {"skills/x/other.md": "hi\n"})
            problems = SL.skill_problems(plugin, ROSTER)
        self.assertTrue(any("skills/x/SKILL.md: absent" in p for p in problems))

    def test_unparsable_frontmatter_cannot_measure(self):
        problems = self.problems({"skills/x/SKILL.md": "---\nratio: 1.5\n---\nbody"})
        self.assertTrue(any("cannot measure" in p and "does not parse" in p for p in problems))

    def test_an_unknown_key_is_outside_the_topic(self):
        problems = self.problems({"skills/x/SKILL.md": skill_text() + "\n", "skills/y/SKILL.md": skill_text()})
        plain = self.problems({"skills/x/SKILL.md": skill_text()})
        extra = skill_text().replace("---\n", "---\npermissionMode: something\n", 1)
        problems = self.problems({"skills/x/SKILL.md": extra})
        self.assertTrue(any("permissionMode" in p for p in problems))
        self.assertEqual(plain, [])

    def test_a_foreign_name_and_a_workflows_name_fail(self):
        problems = self.problems({"skills/x/SKILL.md": skill_text(name="y")})
        self.assertTrue(any("name 'y' is not the directory's" in p for p in problems))
        problems = self.problems({"skills/story/SKILL.md": skill_text(name="story")})
        self.assertTrue(any("names the workflow" in p for p in problems))

    def test_description_plus_when_to_use_is_capped(self):
        text = skill_text(when_to_use="w" * 1400)
        problems = self.problems({"skills/x/SKILL.md": text})
        self.assertTrue(any("1536" in p for p in problems))

    def test_person_skills_carry_disable_model_invocation(self):
        text = skill_text().replace("disable-model-invocation: true\n", "")
        problems = self.problems({"skills/x/SKILL.md": text})
        self.assertTrue(any("disable-model-invocation: true" in p for p in problems))

    def test_the_both_skill_drops_the_key_and_caps_its_description(self):
        roster = {**ROSTER, "skills": {"status": "both"}}
        clean = skill_text("status", person=False)
        self.assertEqual(self.problems({"skills/status/SKILL.md": clean}, roster), [])
        long = skill_text("status", person=False, description="d" * 401)
        problems = self.problems({"skills/status/SKILL.md": long}, roster)
        self.assertTrue(any("over the roster's 400" in p for p in problems))

    def test_fork_and_agent_name_one_another(self):
        alone = skill_text().replace("---\n", "---\ncontext: fork\n", 1)
        problems = self.problems({"skills/x/SKILL.md": alone})
        self.assertTrue(any("neither appears alone" in p for p in problems))
        agent_alone = skill_text().replace("---\n", "---\nagent: vsdd-factory:researcher\n", 1)
        problems = self.problems({"skills/x/SKILL.md": agent_alone})
        self.assertTrue(any("neither appears alone" in p for p in problems))
        both_bad = skill_text().replace("---\n", "---\ncontext: fork\nagent: vsdd-factory:stranger\n", 1)
        problems = self.problems({"skills/x/SKILL.md": both_bad})
        self.assertTrue(any("no roster agent" in p for p in problems))
        # WR-lint-8: an agent named without the vsdd-factory: prefix is a
        # problem even when the bare name is a roster agent's.
        unprefixed = skill_text().replace("---\n", "---\ncontext: fork\nagent: researcher\n", 1)
        problems = self.problems({"skills/x/SKILL.md": unprefixed})
        self.assertTrue(any("without the vsdd-factory: prefix" in p for p in problems), problems)
        both_good = skill_text().replace("---\n", "---\ncontext: fork\nagent: vsdd-factory:researcher\n", 1)
        self.assertEqual(self.problems({"skills/x/SKILL.md": both_good}), [])

    def test_the_line_budget_is_the_rosters(self):
        roster = {**ROSTER, "budgets": {**ROSTER["budgets"], "skill_file_lines": 2}}
        problems = self.problems({"skills/x/SKILL.md": skill_text()}, roster)
        self.assertTrue(any("over the roster's 2" in p for p in problems))

    def test_a_relative_links_target_exists(self):
        good = skill_text() + "See [it](guide.md).\n"
        bad = skill_text() + "See [it](gone.md).\n"
        files = {"skills/x/SKILL.md": good, "skills/x/guide.md": "guide\n"}
        self.assertEqual(self.problems(files), [])
        problems = self.problems({"skills/x/SKILL.md": bad})
        self.assertTrue(any("gone.md" in p for p in problems))


class TestBudgetExamples(unittest.TestCase):
    """T11: 0, 1, 2 visible against 1; 4,400 and 4,401 characters; no agent."""

    def _roster(self, visible, chars):
        return {"budgets": {"model_visible_skills": visible, "listed_description_chars": chars}}

    def _agent(self, description):
        return f"---\nname: a\ndescription: {description}\nomitClaudeMd: true\n---\nbody\n"

    def _run(self, files, roster):
        with tempfile.TemporaryDirectory(prefix="vsdd-budget-") as td:
            plugin = SL.plugin_tree(td, files)
            return SL.budget_problems(plugin, roster)

    def test_zero_one_two_visible_against_one(self):
        agent = {"agents/a.md": self._agent("d" * 200)}
        self.assertEqual(self._run(agent, self._roster(1, 4400)), [])
        one = {**agent, "skills/s/SKILL.md": skill_text("s", person=False)}
        self.assertEqual(self._run(one, self._roster(1, 4400)), [])
        two = {**one, "skills/t/SKILL.md": skill_text("t", person=False)}
        problems = self._run(two, self._roster(1, 4400))
        self.assertTrue(any("2 skills are model-visible" in p for p in problems))

    def test_the_character_total_at_the_cap_and_one_over(self):
        agent = {"agents/a.md": self._agent("d" * 4400)}
        self.assertEqual(self._run(agent, self._roster(1, 4400)), [])
        over = {"agents/a.md": self._agent("d" * 4401)}
        problems = self._run(over, self._roster(1, 4400))
        self.assertTrue(any("4401 characters" in p for p in problems))

    def test_no_agent_file_cannot_measure(self):
        problems = self._run({"skills/s/SKILL.md": skill_text("s")}, self._roster(1, 4400))
        self.assertTrue(any("cannot measure" in p for p in problems))


class TestLiveSkillsAndBudget(unittest.TestCase):
    """T12: the real tree is clean under both checks."""

    def test_the_real_tree_is_clean(self):
        self.assertEqual(SL.skill_problems(PLUGIN, SL._TRUTH), [])
        self.assertEqual(SL.budget_problems(PLUGIN, SL._TRUTH), [])


if __name__ == "__main__":
    unittest.main()
