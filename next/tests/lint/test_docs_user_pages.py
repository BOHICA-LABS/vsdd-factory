"""The pages a person reads, held to the tree (docs-user-1 plan 1.3, 3.5,
7; W4, R2, R3 and the fixed sentences).

The pages this lint reads are the seven hand-written ones, the generated
six, the plugin's README and, when it stands, ``docs/team.md`` — never the
migration page, whose finding is not this unit's.

One design home is read, through ``check.design_path`` loaded by path
(release-tools' rule): ``packaging/script-origin-docs.md``, for the fixed
sentences. The tree is the gate: names come from the generator's own
readers, commands from the registered set, the version floor from the
roster.
"""

from __future__ import annotations

import importlib.util
import re
import unittest
from pathlib import Path
from unittest import mock
import sys

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
DOC = NEXT / "docs"
REFERENCE = DOC / "reference"
README = PLUGIN / "README.md"

_spec = importlib.util.spec_from_file_location("vsdd_sl_dp", NEXT / "tests" / "lint" / "shipped_lint.py")
SL = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(SL)

CK = importlib.util.module_from_spec(importlib.util.spec_from_file_location(
    "vsdd_ck_dp", NEXT / "tools" / "check.py"))
assert CK.__spec__.loader is not None
CK.__spec__.loader.exec_module(CK)

GR = importlib.util.module_from_spec(importlib.util.spec_from_file_location(
    "vsdd_gr_dp", NEXT / "tools" / "gen_reference.py"))
assert GR.__spec__.loader is not None
GR.__spec__.loader.exec_module(GR)

def _load_module(name, relative):
    spec = importlib.util.spec_from_file_location(name, NEXT / relative)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


RL = _load_module("vsdd_rl_dp", "tests/lint/test_roster_lint.py")

#: The seven hand-written pages, each held to these ``##`` headings in order.
SKELETON = {
    "getting-started.md": ["Requirements", "Install", "Set up a project",
                           "The session briefing", "Check the install"],
    "concepts.md": ["The specification chain", "Stories and waves",
                    "Tests before code", "Review and convergence",
                    "Holdout scenarios", "Spikes", "Glossary"],
    "running-the-pipeline.md": ["The commands", "Where a run stops", "Resuming",
                                "Driving", "Your own workflows"],
    "configuration.md": ["The project file", "API keys", "Tuning a rule",
                         "Delivery mode", "What no setting changes"],
    "observability.md": ["The event log", "Reading it", "The dashboards",
                         "Sending events elsewhere"],
    "troubleshooting.md": ["A tool call was blocked", "uv is missing",
                           "The plugin did not load", "Old state found"],
    "architecture.md": ["The parts", "How one story travels",
                        "Decisions that shaped 1.0"],
}

_PAGES_DUE = sorted(SKELETON) + sorted(f"{page}.md" for page in GR.PAGES)

#: The pages this lint never reads. The migration page is release-tools'
#: (CO1); its finding is not this unit's, and R2's rules judge it nowhere
#: (RESOLUTIONS-docs R3, ORDER.md 10.4, the module's docstring).
_EXCLUDED = ("migrating-from-rc.md",)

_TEAM_TOKENS = ("[team]", "team.enabled", "team.min_plugin")


def _pages(self) -> dict[str, str]:
    """Every page this lint reads, by repository-relative name: the pages
    due, never the excluded ones."""
    texts = {f"docs/{path.name}": path.read_text(encoding="utf-8")
             for path in sorted(DOC.glob("*.md"))
             if path.name not in _EXCLUDED}
    texts.update({f"docs/reference/{path.name}": path.read_text(encoding="utf-8")
                  for path in sorted(REFERENCE.glob("*.md"))})
    texts["plugins/vsdd-factory/README.md"] = README.read_text(encoding="utf-8")
    return texts


def _dl():
    """docs-contrib's lint module, required wherever this lint runs:
    docs-contrib is the second level of the stack, so its readers are
    owed, not waited for (ORCH-265)."""
    path = NEXT / "tests" / "lint" / "docs_contrib_lint.py"
    if not path.is_file():
        raise AssertionError(
            "tests/lint/docs_contrib_lint.py is missing: docs-contrib's "
            "heading and count readers are required here, not waited for")
    return _load_module("vsdd_dl_dp", "tests/lint/docs_contrib_lint.py")


class TestSkeleton(unittest.TestCase):
    """dp::skeleton: each page's ``##`` headings in order."""

    def test_the_skeleton_holds(self):
        dl = _dl()
        for name, wanted in SKELETON.items():
            text = (DOC / name).read_text(encoding="utf-8")
            found = [line[3:].strip() for line in text.splitlines()
                     if line.startswith("## ")]
            in_order = [heading for heading in found if heading in wanted]
            self.assertEqual(in_order, wanted, f"{name}: the headings in order")

            def judged(page_text, name=name, wanted=wanted):
                # One call expression judges both this page and its trimmed
                # copy below (ORCH-265): a call that hands the reader
                # nothing (`{}`) is noticed in the line the real page goes
                # through too.
                return dl.heading_problems({name: page_text}, {name: wanted})

            self.assertEqual(judged(text), [],
                             f"{name}: docs-contrib's heading reader agrees")
            # The negative control (ORCH-265): a copy of the page with one
            # wanted heading removed is judged by that same call
            # expression.
            lines = text.splitlines()
            drop = next(index for index, line in enumerate(lines)
                        if line.startswith("## ")
                        and line[3:].strip() in wanted)
            trimmed = "\n".join(lines[:drop] + lines[drop + 1:]) + "\n"
            self.assertNotEqual(judged(trimmed), [],
                                f"{name}: a page with one wanted heading removed is judged")

    def test_no_skeleton_heading_appears_twice_in_a_page(self):
        # the skeletons above are the promise; this row holds every page to
        # saying each of its skeleton headings once (WR-docs-user-1-7 (b)).
        for name in SKELETON:
            text = (DOC / name).read_text(encoding="utf-8")
            found = [line[3:].strip() for line in text.splitlines()
                     if line.startswith("## ")]
            doubles = sorted({heading for heading in found
                              if found.count(heading) > 1})
            self.assertEqual(doubles, [], name)


class TestSet(unittest.TestCase):
    """dp::set: the pages on disk are those due, no other but the migration
    page and, in the turned state, the team page."""

    def test_the_pages_due(self):
        on_disk = sorted(path.name for path in DOC.glob("*.md"))
        allowed = set(_PAGES_DUE) | {"migrating-from-rc.md", "team.md"}
        for name in on_disk:
            self.assertIn(name, allowed, f"docs/{name} is on disk, not due, and not exempt")


class TestMentions(unittest.TestCase):
    """dp::mentions, ::references, ::links (W4), through the readers that
    stand: the tree is the gate."""

    def test_every_vsdd_mention_is_a_registered_command(self):
        texts = _pages(self)
        problems = SL.mention_problems(texts, SL.command_names_registered())
        self.assertEqual(problems, [])

    def test_every_reference_resolves(self):
        roster = {
            "agents": {entry["name"]: "" for entry in GR.agents()},
            "skills": {entry["name"]: "" for entry in GR.skills(PLUGIN)},
            "workflows": {entry["name"]: "" for entry in GR.workflows(PLUGIN)},
        }
        paths = [DOC / name for name in sorted(SKELETON)]
        problems = RL.reference_problems(paths, roster)
        self.assertEqual(problems, [], "every vsdd-factory:<name> resolves on the tree")
        # the generated pages hold the names too
        generated = [REFERENCE / f"{page}.md" for page in ("agents", "skills", "workflows")]
        self.assertEqual(RL.reference_problems(generated, roster), [])

    def test_mentions_fail_on_a_made_up_command(self):
        texts = _pages(self)
        first = sorted(texts)[0]
        texts[first] = texts[first] + "\nTry `vsdd not-a-command`.\n"
        problems = SL.mention_problems(texts, SL.command_names_registered())
        self.assertTrue(any("not-a-command" in problem for problem in problems))

    def test_references_fail_on_a_made_up_name(self):
        import tempfile
        roster = {
            "agents": {entry["name"]: "" for entry in GR.agents()},
            "skills": {entry["name"]: "" for entry in GR.skills(PLUGIN)},
            "workflows": {entry["name"]: "" for entry in GR.workflows(PLUGIN)},
        }
        with tempfile.TemporaryDirectory(prefix="dp-ref-") as holder:
            draft = Path(holder) / "concepts.md"
            draft.write_text((DOC / "concepts.md").read_text(encoding="utf-8")
                             + "\nAsk vsdd-factory:nobody.\n", encoding="utf-8")
            problems = RL.reference_problems([draft], roster)
            self.assertTrue(any("nobody" in problem for problem in problems))

    def test_links_resolve_when_the_reader_stands(self):
        # lint-close part A makes SL.link_targets public; until then this
        # row skips, naming it (EARLY CUT).
        if not hasattr(SL, "link_targets"):
            self.skipTest("lint-close 3.1 owes SL.link_targets; the link "
                          "reader is not public on this tree yet")
        for path in sorted(DOC.glob("*.md")) + sorted(REFERENCE.glob("*.md")):
            if path.name in _EXCLUDED:
                continue
            text = path.read_text(encoding="utf-8")
            for target in SL.link_targets(text):
                if "://" in target or target.startswith("#"):
                    continue
                bare = target.split("#", 1)[0]
                self.assertTrue(
                    (path.parent / bare).exists(),
                    f"{path.name}: the link {target} goes nowhere")


class TestCountsAndVersions(unittest.TestCase):
    """dp::counts, ::staging, ::versions, ::readme (R2)."""

    def test_no_hand_written_count(self):
        dl = _dl()
        texts = _pages(self)
        self.assertEqual(dl.count_problems(texts), [])
        self.assertEqual(dl.staging_problems(texts), [])

    def test_a_made_migration_page_is_outside_the_r2_rules(self):
        # WR-docs-user-1-2: the migration page is release-tools'; the guard
        # is the exclusion inside _pages itself. The module's DOC is pointed
        # at a copy of the real pages plus a made migration page, _pages()
        # reads that tree, and the R2 assertions run over what it returns:
        # the made page never enters them, and it would fail them.
        import shutil
        import tempfile
        import tomllib
        holder = tempfile.TemporaryDirectory(prefix="dp-mig-")
        self.addCleanup(holder.cleanup)
        docs = Path(holder.name) / "docs"
        reference = docs / "reference"
        reference.mkdir(parents=True)
        for path in sorted(DOC.glob("*.md")):
            shutil.copy2(path, docs / path.name)
        made = ("# Migrating from the RC\n\nMade for this test: the version "
                "1.0.0-rc, and a [team] token, team.enabled.\n")
        (docs / "migrating-from-rc.md").write_text(made, encoding="utf-8")
        roster = tomllib.loads(
            (NEXT / "tests" / "lint" / "roster.toml").read_text(encoding="utf-8"))
        floor = str(roster["platform"]["min_claude_code"])
        self.assertTrue(any(hit != floor
                            for hit in re.findall(r"\b\d+\.\d+\.\d+\b", made)),
                        "the made page holds a stranger version")
        self.assertTrue(any(token in made for token in _TEAM_TOKENS),
                        "the made page holds a token")
        module = sys.modules[__name__]
        with mock.patch.object(module, "DOC", docs), \
                mock.patch.object(module, "REFERENCE", reference):
            texts = _pages(self)
        self.assertNotIn("docs/migrating-from-rc.md", texts,
                         "_pages excludes the migration page")
        strangers = {name: [hit for hit in re.findall(r"\b\d+\.\d+\.\d+\b", text)
                            if hit != floor]
                     for name, text in texts.items()}
        self.assertEqual({name: hits for name, hits in strangers.items() if hits},
                         {}, "only the roster's floor stands on the pages _pages reads")
        tokens = [name for name, text in texts.items()
                  if any(token in text for token in _TEAM_TOKENS)]
        self.assertEqual(tokens, [], "no page _pages reads names team use")

    def test_the_floor_is_the_rosters_and_no_other_version_stands(self):
        import tomllib
        roster = tomllib.loads((NEXT / "tests" / "lint" / "roster.toml").read_text(encoding="utf-8"))
        floor = str(roster["platform"]["min_claude_code"])
        found: dict[str, list[str]] = {}
        for name, text in _pages(self).items():
            for hit in re.findall(r"\b\d+\.\d+\.\d+\b", text):
                if hit != floor:
                    found.setdefault(name, []).append(hit)
        self.assertEqual(found, {}, f"only the roster's floor {floor} may stand")

    def test_the_readme_stays_small_and_clean(self):
        text = README.read_text(encoding="utf-8")
        self.assertLessEqual(len(text.splitlines()), 30, "thirty lines at most")
        self.assertLessEqual(len(text.encode("utf-8")), 1600, "1,600 bytes at most")
        self.assertIn("https://github.com/bohica-labs/vsdd-factory", text)
        self.assertIn("https://github.com/bohica-labs/vsdd-factory/tree/main/docs", text)
        problems = SL.dead_word_problems({"README.md": text}, SL.dead_words())
        self.assertEqual(problems, [])
        for name, page in _pages(self).items():
            self.assertEqual(SL.dead_word_problems({name: page}, SL.dead_words()),
                             [], name)


def _team_state_problems(*, tp: bool, withheld_empty: bool, team_page: bool,
                         token_pages: frozenset[str]) -> list[str]:
    """R3's rule, one pure function: the states are whole or half, and the
    tokens stand in the team page and the configuration keys alone."""
    problems: list[str] = []
    turned = withheld_empty and team_page
    withheld = not withheld_empty and not team_page
    if not (turned or withheld):
        problems.append("the tree stands halfway between the withheld and "
                        "the turned state")
    allowed = frozenset({"docs/team.md", "docs/reference/configuration-keys.md"}) \
        if turned else frozenset()
    for name in sorted(set(token_pages) - allowed):
        problems.append(f"{name} names team use")
    if not tp and (withheld_empty or team_page):
        problems.append("team use is named before the team proof has passed")
    return problems


class TestTeamWithheld(unittest.TestCase):
    """dp::team_withheld (R3): the five rows on made states, then the tree."""

    def test_the_five_rows_on_made_states(self):
        rows = (
            # (tp, withheld_empty, team_page, token_pages) -> held
            (False, False, False, frozenset()),
            (False, True, True, frozenset({"docs/team.md"})),
            (False, True, False, frozenset()),
            (True, False, False, frozenset()),
            (True, True, True, frozenset({"docs/team.md",
                                          "docs/reference/configuration-keys.md"})),
            (True, True, False, frozenset()),
            (True, False, True, frozenset()),
        )
        expectations = (True, False, False, True, True, False, False)
        for row, expected in zip(rows, expectations):
            with self.subTest(row=row):
                problems = _team_state_problems(
                    tp=row[0], withheld_empty=row[1], team_page=row[2],
                    token_pages=row[3])
                self.assertEqual(bool(problems), not expected, problems)

    def test_a_token_in_a_hand_written_page_is_a_half_state(self):
        problems = _team_state_problems(
            tp=False, withheld_empty=False, team_page=False,
            token_pages=frozenset({"docs/getting-started.md"}))
        self.assertTrue(any("getting-started" in problem for problem in problems))

    def test_the_tree(self):
        tp = (NEXT / "tests" / "team" / "PASSED").is_file()
        withheld_empty = GR.WITHHELD == ()
        team_page = DOC.joinpath("team.md").is_file() and \
            "## Turning it on" in DOC.joinpath("team.md").read_text(encoding="utf-8")
        token_pages = frozenset(
            name for name, text in _pages(self).items()
            if any(token in text for token in _TEAM_TOKENS))
        problems = _team_state_problems(
            tp=tp, withheld_empty=withheld_empty, team_page=team_page,
            token_pages=token_pages)
        self.assertEqual(problems, [], problems)


class TestFixedSentences(unittest.TestCase):
    """dp::d38, ::origin_limit, ::own_workflows: the fixed sentences of 3.5,
    read from script-origin-docs.md through design_path."""

    @classmethod
    def setUpClass(cls):
        cls.origin_doc = CK.design_path("packaging/script-origin-docs.md") \
            .read_text(encoding="utf-8")
        cls.configuration = (DOC / "configuration.md").read_text(encoding="utf-8")
        cls.pipeline = (DOC / "running-the-pipeline.md").read_text(encoding="utf-8")
        cls.troubleshooting = (DOC / "troubleshooting.md").read_text(encoding="utf-8")

    @staticmethod
    def _flat(text: str) -> str:
        return " ".join(text.split())

    def test_d38_local_words_come_from_the_call(self):
        from vsdd.doctor import checks_delivery
        import types
        import tempfile
        holder = tempfile.TemporaryDirectory(prefix="dp-d38-")
        self.addCleanup(holder.cleanup)
        env = types.SimpleNamespace(
            root=Path(holder.name),
            config=types.SimpleNamespace(data={}),
            environ={})
        words = [line.summary for line in checks_delivery.mode(env)
                 if line.id == "delivery.mode"]
        self.assertTrue(words, "doctor answers a delivery.mode line in local mode")
        page = self._flat(self.configuration)
        for text in words:
            self.assertIn(self._flat(text), page,
                          f"the local words of checks_delivery.mode stand: {text}")

    def test_d38_pr_answers_are_named(self):
        for answer in ("protected", "not protected", "unmeasured"):
            self.assertIn(f"`{answer}`", self.configuration,
                          f"the pr answer {answer} is named with what it asks")

    def test_setup_sandbox_words_come_from_the_doctor(self):
        # ORCH-283: the sandbox words on the getting-started page are the
        # doctor's SANDBOX_FIX, not a second wording; the setup offers no
        # sandbox write, so the sentence that said it asks does not stand.
        from vsdd.doctor.checks_sandbox import SANDBOX_FIX
        page = self._flat((DOC / "getting-started.md").read_text(encoding="utf-8"))
        self.assertIn(self._flat(SANDBOX_FIX.format(path="<path>")), page,
                      "the sandbox words are the doctor's")
        self.assertNotIn(
            self._flat("The setup shows you the settings it means and asks "
                       "before it writes them."),
            page, "the setup asks before no sandbox write: the old sentence is gone")

    def test_setup_asks_the_scope_question_alone(self):
        # ORCH-287: the page names the three scopes as the skill's step 3
        # does, read here from vsdd.config, and points at the two lines that
        # hold the scope; the delivery mode is named a person's setting.
        from vsdd.config import _AUTO_ALLOW_SCOPES
        page = self._flat((DOC / "getting-started.md").read_text(encoding="utf-8"))
        for scope in _AUTO_ALLOW_SCOPES:
            self.assertIn(f"`{scope}`", page, f"the scope {scope} is named")
        self.assertIn(".factory/factory.toml", page,
                      "the file whose two lines hold the scope is named")
        self.assertIn("[hooks.rules.auto-allow]", page,
                      "the table that holds the scope is named")
        self.assertIn("and the read-only commands inside the caller's own worktree",
                      page, "extended approves the read-only commands too")
        self.assertIn("`vsdd init --auto-allow <scope>`", page,
                      "the setup passes the answer to vsdd init --auto-allow, "
                      "which writes the two lines")
        self.assertIn("a person sets and the setup shows", page,
                      "the delivery mode is a person's setting the setup shows")

    def test_origin_limit_whole(self):
        # WR-docs-user-1-7 (c): OD's limit paragraph stands in the page whole,
        # every sentence of it, not four kernels.
        page = self._flat(self.configuration)
        od_limit = self._flat(self.origin_doc)
        for kernel in (
            "No setting relaxes this rule, and the two emergency switches "
            "stop the factory and do not open it",
        ):
            self.assertIn(self._flat(kernel), page, kernel)
            self.assertIn(self._flat(kernel), od_limit,
                          f"OD's text holds it: {kernel}")
        start = od_limit.find('"This check stops')
        end = od_limit.find("([[topic:script-origin-limit]])")
        self.assertGreater(start, -1, "OD quotes the limit paragraph")
        self.assertGreater(end, start, "OD closes the quotation at the topic link")
        whole = od_limit[start + 1:end].strip().rstrip('"').strip()
        self.assertTrue(whole.startswith("This check stops Claude"), whole)
        self.assertTrue(whole.endswith("an interactive session is not."), whole)
        self.assertIn("Bash sandbox off", whole,
                      "the sandbox sentence of the limit is guarded too")
        self.assertIn(whole, page, "OD's limit paragraph stands in the page whole")

    def test_judged_shipped_where_a_run_is_told(self):
        self.assertIn("judged shipped", self.troubleshooting,
                      "a page that tells what a run was says judged shipped")

    def test_setup_says_what_init_writes_and_names_who_sets_them(self):
        # ORCH-308: the setup runs vsdd init, which writes into [commands]
        # only what it detects in the project's build files and saw start in
        # one trial run; the page says so, names the four command keys a
        # person sets or corrects on an existing codebase -- each read here
        # from vsdd.config, never typed a second time -- with both report
        # forms, the person-only rule, the approved specification's
        # toolchain for a new product, and the gate's own line while the
        # test command is unset.
        from vsdd.config import _COMMAND_KEYS
        page = self._flat((DOC / "getting-started.md").read_text(encoding="utf-8"))
        for leaf in ("test", "test_report", "lint", "lint_report"):
            self.assertIn(leaf, _COMMAND_KEYS,
                          f"commands.{leaf} is a key of the project's configuration")
            self.assertIn(f"`vsdd config set commands.{leaf}", page,
                          f"commands.{leaf} is named with vsdd config set")
        self.assertIn("junit:<path>", page, "the test report's form")
        self.assertIn("sarif:<path>", page, "the lint report's form")
        self.assertIn("writes into `[commands]` only what it detects", page,
                      "the page says what init writes by detection, "
                      "not that it writes no key")
        self.assertIn("the approved specification's toolchain supplies them",
                      page, "a new product's commands come from the approved toolchain")
        self.assertIn('"commands.test is not configured; the gate cannot measure"',
                      page, "the gate's own line, quoted as the code holds it")

    def test_own_workflows_points_stand(self):
        page = self._flat(self.pipeline)
        od = self._flat(self.origin_doc)
        for kernel in (
            "cannot open a factory run, pass a gate for one or deliver a story",
            "refuses at its first step",
            "shows the script as `differs`",
            "continues from what is on disk",
        ):
            self.assertIn(self._flat(kernel), page, kernel)
            self.assertIn(self._flat(kernel), od, f"OD names it: {kernel}")
        for kernel in ("an improvised run", "Type the command"):
            self.assertIn(self._flat(kernel), od, f"OD names it: {kernel}")


if __name__ == "__main__":
    unittest.main()
