"""T18, T19, T21: L-METHOD's tie and reach, and L-TEMPLATE's citations, over
the real tables and over plugin_trees (lint.md 3.2)."""

from __future__ import annotations

import importlib.util
import tempfile
import tomllib
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

_spec = importlib.util.spec_from_file_location("vsdd_sl_method", NEXT / "tests" / "lint" / "shipped_lint.py")
SL = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(SL)


def _tables():
    methods = tomllib.loads(SL._check.design_path("tables/methods.toml").read_text())
    steps = tomllib.loads(SL._check.design_path("tables/step-methods.toml").read_text())
    methods_by_name = {row["name"]: row for row in methods["method"]}
    return methods_by_name, steps["step"]


def _kinds():
    arts = tomllib.loads((PLUGIN / "py" / "vsdd" / "policy" / "artifacts.toml").read_text())
    return arts.get("story-kind") or []


class TestStepTableTie(unittest.TestCase):
    """T18: the two real tables tie; a broken row is loud."""

    def test_the_real_tables_tie(self):
        methods, steps = _tables()
        self.assertEqual(SL.step_tie_problems(methods, steps), [])

    def test_a_broken_positional_row_is_named(self):
        methods, steps = _tables()
        broken = [dict(row) for row in steps]
        for row in broken:
            if row.get("stage") == "fix":
                row["methods"] = list(reversed(row["methods"]))
        problems = SL.step_tie_problems(methods, broken)
        self.assertTrue(any("positional agent" in p for p in problems), problems)

    def test_a_method_with_no_owner_in_the_row_is_named(self):
        methods, steps = _tables()
        row = {"workflow": "story", "stage": "evolve", "agents": ["architect"], "methods": ["domain-spec"], "note": ""}
        problems = SL.step_tie_problems(methods, [row])
        self.assertTrue(any("'domain-spec'" in p and "no agent of the row" in p for p in problems), problems)

    def test_the_positional_pairing_is_the_break(self):
        # break: dropping the positional pairing demotes the positional rows to
        # the any-owner rule, which the reversed row then satisfies.
        methods, steps = _tables()
        for row in steps:
            row.setdefault("note", "")
        problems = SL.step_tie_problems(methods, steps)
        self.assertEqual(problems, [])


class TestReachExamples(unittest.TestCase):
    """T19: every method file in a row, or a story kind's stage, or a skill's
    naming -- with the switch on; off, no problem."""

    def setUp(self):
        self.methods, self.steps = _tables()
        self.kinds = _kinds()

    def _plugin(self, files):
        holder = tempfile.TemporaryDirectory(prefix="vsdd-reach-")
        self.addCleanup(holder.cleanup)
        return SL.plugin_tree(Path(holder.name), files)

    def test_the_switch_off_is_silent(self):
        plugin = self._plugin({"methods/unreached.md": "body\n"})
        self.assertEqual(SL.reach_problems(plugin, self.methods, self.steps, self.kinds, False), [])

    def test_in_a_row(self):
        reached = None
        for row in self.steps:
            if row.get("methods"):
                reached = row["methods"][0]
                break
        assert reached
        text = "---\nname: a\ndescription: d\nomitClaudeMd: true\n---\n"
        plugin = self._plugin({
            f"methods/{reached}.md": "body\n",
            "agents/a.md": text,
            "skills/x/SKILL.md": "---\nname: x\ndescription: d\ndisable-model-invocation: true\n---\n",
        })
        self.assertEqual(SL.reach_problems(plugin, self.methods, self.steps, self.kinds, True), [])

    def test_a_stage_agents_kind_reaches(self):
        kind_method = self.kinds[0].get("tests_method")
        assert kind_method
        plugin = self._plugin({f"methods/{kind_method}.md": "body\n"})
        problems = SL.reach_problems(plugin, self.methods, self.steps, self.kinds, True)
        self.assertTrue(all(kind_method not in p for p in problems), problems)

    def test_a_stage_agents_ownership_reaches_even_outside_the_method_slots(self):
        # WR-lint-8: the reach half counts methods a story kind's stage agent
        # owns (its tests_agent or implement_agent), not the kinds' *_method
        # values alone: devops owns no stage method of a kind, but the chore
        # kind's implement_agent is devops, so devops's methods are reached.
        in_a_row = {method for row in self.steps for method in (row.get("methods") or [])}
        stage_agents = {
            kind[key] for kind in self.kinds for key in ("tests_agent", "implement_agent")
            if isinstance(kind.get(key), str) and kind[key]
        }
        reached = next(
            name for name, row in self.methods.items()
            if stage_agents & set(row.get("owner") or []) and name not in in_a_row
            and name not in {kind[m] for kind in self.kinds for m in ("tests_method", "implement_method")
                             if isinstance(kind.get(m), str)}
        )
        plugin = self._plugin({f"methods/{reached}.md": "body\n"})
        problems = SL.reach_problems(plugin, self.methods, self.steps, self.kinds, True)
        self.assertTrue(all(reached not in p for p in problems), problems)

    def test_a_skill_names_it(self):
        unreached = "zz-unreached-probe"
        skill = f"---\nname: x\ndescription: d\ndisable-model-invocation: true\n---\nRead methods/{unreached}.md.\n"
        plugin = self._plugin({
            f"methods/{unreached}.md": "body\n",
            "skills/x/SKILL.md": skill,
        })
        problems = SL.reach_problems(plugin, self.methods, self.steps, self.kinds, True)
        self.assertTrue(all(unreached not in p for p in problems), problems)

    def test_the_real_methods_are_reached_with_complete_true(self):
        # D2 of the lint's close: the live tree satisfies the reach half with
        # the switch on -- the plan's fact 3.
        methods, steps = _tables()
        problems = SL.reach_problems(PLUGIN, methods, steps, _kinds(), True)
        self.assertEqual(problems, [], "\n".join(problems))

    def test_an_unreached_method_is_named(self):
        plugin = self._plugin({"methods/zz-unreached-probe.md": "body\n"})
        problems = SL.reach_problems(plugin, self.methods, self.steps, self.kinds, True)
        self.assertTrue(any("zz-unreached-probe" in p for p in problems), problems)


class TestCitationCases(unittest.TestCase):
    """T21: each assets/<path> and templates/<file>.md a method cites exists;
    nothing is copied from a skill's folder; the real tree is clean."""

    def test_the_real_tree_is_clean(self):
        self.assertEqual(SL.citation_problems(PLUGIN), [])

    def test_an_existing_and_a_missing_citation(self):
        with tempfile.TemporaryDirectory(prefix="vsdd-cite-") as td:
            good = SL.plugin_tree(td, {
                "assets/design-system/tokens.css": "b{}\n",
                "templates/note.md": "# note\n",
                "methods/a.md": "cite `assets/design-system/tokens.css` and `templates/note.md`.\n",
            })
            self.assertEqual(SL.citation_problems(good), [])
            bad = SL.plugin_tree(Path(td) / "two", {
                "methods/b.md": "cite `assets/design-system/missing.css`.\n",
            })
            problems = SL.citation_problems(bad)
            self.assertTrue(any("missing.css" in p for p in problems), problems)

    def test_a_skills_folder_path_is_refused(self):
        with tempfile.TemporaryDirectory(prefix="vsdd-cite-") as td:
            plugin = SL.plugin_tree(td, {"methods/a.md": "copy from `skills/preview/app.js`.\n"})
            problems = SL.citation_problems(plugin)
            self.assertTrue(any("skills/" in p for p in problems), problems)


if __name__ == "__main__":
    unittest.main()
