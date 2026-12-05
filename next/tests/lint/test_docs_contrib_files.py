"""The five root documents hold to the tree (package D3, docs-contrib).

The live tests read the real documents from ``SL.NEXT``; the worked cases
build their trees with ``SL.plugin_tree`` over a temporary directory the test
made and removes by its own path (E17) -- no factory project is needed. A
child is ``sys.executable -B``, a closed input, ``LC_ALL=C``: no test here
starts ``uv``, ``gh`` or ``claude``, and no test writes in the repository.
Every break of ``docs_contrib_breaks.json`` must make the test it names fail.
"""

from __future__ import annotations

import contextlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import tomllib
import unittest
from unittest import mock
from pathlib import Path

from tests.tree import tree_path

NEXT = Path(__file__).resolve().parents[2]

_LINT = NEXT / "tests" / "lint"
if str(_LINT) not in sys.path:
    sys.path.insert(0, str(_LINT))


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


DL = _load("vsdd_docs_contrib_lint", _LINT / "docs_contrib_lint.py")
SL = _load("vsdd_shipped_lint_docs", _LINT / "shipped_lint.py")
CK = _load("vsdd_check_docs_contrib", NEXT / "tools" / "check.py")
RL = _load("vsdd_roster_lint_docs_contrib", _LINT / "test_roster_lint.py")
CIW = _load("vsdd_ci_workflow_docs_contrib", _LINT / "test_ci_workflow.py")

_ROSTER = tomllib.loads((_LINT / "roster.toml").read_text(encoding="utf-8"))
_DEAD_WORDS = SL.dead_words()

_BREAKS_TABLE = _LINT / "docs_contrib_breaks.json"


@contextlib.contextmanager
def _tree(files):
    """A plugin-shaped tree under a temporary directory of the test's own."""
    with tempfile.TemporaryDirectory(prefix="vsdd-docs-contrib-") as holder:
        yield SL.plugin_tree(Path(holder), files)


@contextlib.contextmanager
def _trees(*file_sets):
    holders = [tempfile.TemporaryDirectory(prefix=f"vsdd-docs-contrib-{index}-") for index in range(len(file_sets))]
    try:
        yield [SL.plugin_tree(Path(holder.name), files) for holder, files in zip(holders, file_sets)]
    finally:
        for holder in holders:
            holder.cleanup()


def _child(*argv: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-B", *argv],
        capture_output=True, text=True, cwd=str(NEXT),
        stdin=subprocess.DEVNULL,
        env={**os.environ, "LC_ALL": "C", "PYTHONDONTWRITEBYTECODE": "1"},
    )


def _documents() -> dict:
    texts, problems = DL.read_documents(SL.NEXT)
    assert problems == [], problems
    return texts


class TestPathExamples(unittest.TestCase):
    """R1; G-PATH and G-ROW worked over fixtures (B1)."""

    FILES = {
        "tools/check.py": "",
        "tools/build.py": "",
        "tests/unit/test_x.py": "",
        "tests/workflows/harness.mjs": "",
        "tests/lint/roster.toml": "",
        "plugins/vsdd-factory/agents/clerk.md": "",
        "workflow-lib/prelude.js": "",
        "docs/readme.md": "",
    }

    def test_a_tree_there_and_absent(self):
        with _tree(self.FILES) as root:
            text = "Run `uv run --no-sync python tools/check.py`.\n"
            self.assertEqual(DL.path_problems({"CLAUDE.md": text}, root), [])
            text = "Run `tools/chekc.py`.\n"
            self.assertEqual(
                DL.path_problems({"CLAUDE.md": text}, root),
                ["CLAUDE.md: the path tools/chekc.py exists nowhere"],
            )

    def test_placeholders_cut_to_their_directory(self):
        with _tree(self.FILES) as root:
            text = "Copy `tests/workflows/<name>.test.mjs` and `tests/lint/test_<name>_workflow.py`.\n"
            self.assertEqual(DL.named_paths(text, DL.ANCHORS), ["tests/workflows/", "tests/lint/"])
            self.assertEqual(DL.path_problems({"CONTRIBUTING.md": text}, root), [])

    def test_a_trailing_full_stop_is_no_part_of_the_path(self):
        with _tree(self.FILES) as root:
            text = "Run `tools/check.py`.\n"
            self.assertEqual(DL.named_paths(text, DL.ANCHORS), ["tools/check.py"])
            self.assertEqual(DL.path_problems({"CLAUDE.md": text}, root), [])

    def test_a_web_address_and_a_repo_placeholder_are_unread(self):
        with _tree(self.FILES) as root:
            text = "Clone https://github.com/bohica-labs/vsdd-factory and read `<repo>/plugins/vsdd-factory/agents/clerk.md`.\n"
            self.assertEqual(DL.named_paths(text, DL.ANCHORS), [])
            self.assertEqual(DL.path_problems({"CLAUDE.md": text}, root), [])

    def test_a_pattern_character_cuts_back_to_the_directory(self):
        with _tree(self.FILES) as root:
            text = "Generate `tools/build*` names.\n"
            self.assertEqual(DL.named_paths(text, DL.ANCHORS), ["tools/"])
            self.assertEqual(DL.path_problems({"CLAUDE.md": text}, root), [])

    def test_a_path_with_a_space_is_read_up_to_it(self):
        with _tree(self.FILES) as root:
            text = "Copy `tests/unit/test_x.py (copy)` aside.\n"
            self.assertEqual(DL.named_paths(text, DL.ANCHORS), ["tests/unit/test_x.py"])
            self.assertEqual(DL.path_problems({"CLAUDE.md": text}, root), [])

    def test_a_leading_dot_slash_is_read(self):
        with _tree(self.FILES) as root:
            text = "Run `./tools/check.py` from `./tests/`.\n"
            self.assertEqual(
                DL.named_paths(text, DL.ANCHORS), ["./tools/check.py", "./tests/"]
            )
            self.assertEqual(DL.path_problems({"CLAUDE.md": text}, root), [])
            absent = "Read `./tools/absent.py`.\n"
            self.assertEqual(
                DL.path_problems({"CLAUDE.md": absent}, root),
                ["CLAUDE.md: the path ./tools/absent.py exists nowhere"],
            )

    def test_a_table_row_resolves_its_names(self):
        with _tree(self.FILES) as root:
            table = "| Path | What |\n|---|---|\n| `tools/` | `check.py`, `build.py` |\n"
            self.assertEqual(
                DL.named_paths(table, DL.ANCHORS), ["tools/check.py", "tools/build.py", "tools/"]
            )
            self.assertEqual(DL.path_problems({"CLAUDE.md": table}, root), [])
            broken = table.replace("`build.py`", "`buld.py`")
            self.assertEqual(
                DL.path_problems({"CLAUDE.md": broken}, root),
                ["CLAUDE.md: the path tools/buld.py exists nowhere"],
            )

    def test_directories_and_files_are_judged_as_they_end(self):
        with _tree(self.FILES) as root:
            text = "`tests/workflows/` and `workflow-lib/prelude.js` stand.\n"
            self.assertEqual(DL.path_problems({"CLAUDE.md": text}, root), [])
            text = "`workflow-lib/prelude.js/` stands.\n"
            self.assertEqual(
                DL.path_problems({"CLAUDE.md": text}, root),
                ["CLAUDE.md: the directory workflow-lib/prelude.js/ exists nowhere"],
            )


class TestLivePaths(unittest.TestCase):
    """U3 and R1 over the real tree; D4's waivers (B2, B3, B4)."""

    def test_paths_live(self):
        texts = _documents()
        problems = DL.path_problems(texts, SL.NEXT, complete=SL.COMPLETE)
        self.assertEqual(problems, [])

    def test_u3_examples_are_named_and_stand(self):
        texts = _documents()
        waived = DL.waived_paths(SL.NEXT, complete=SL.COMPLETE)
        for path in (
            "tests/unit/test_dispatch.py",
            "plugins/vsdd-factory",
            "tests/workflows/harness.mjs",
        ):
            named = any(path in DL.named_paths(text, DL.ANCHORS) for text in texts.values())
            self.assertTrue(named or path in waived, f"{path} is named by no document")

    def test_waits(self):
        with _tree({"tools/check.py": ""}) as root:
            # The marker absent: a row's missing path passes.
            text = {"CLAUDE.md": "Run `tools/release.py prepare 1.0.0` over `tests/design/`.\n"}
            self.assertEqual(DL.path_problems(text, root, waits=DL.WAITS), [])
            # The marker present: the row's still-missing path is a problem.
            (root / "tools" / "release.py").write_text("#\n", encoding="utf-8")
            problems = DL.path_problems(text, root, waits=DL.WAITS)
            self.assertEqual(problems, ["CLAUDE.md: the directory tests/design/ exists nowhere"])
            # An unlisted missing path fails while the marker stands.
            text = {"CLAUDE.md": "Read `tools/absent.py`.\n"}
            self.assertEqual(
                DL.path_problems(text, root, waits=DL.WAITS),
                ["CLAUDE.md: the path tools/absent.py exists nowhere"],
            )
            # With complete, the first row waives nothing.
            (root / "tools" / "release.py").unlink()
            text = {"CLAUDE.md": "Run `tools/release.py prepare 1.0.0`.\n"}
            self.assertEqual(DL.path_problems(text, root, waits=DL.WAITS), [])
            self.assertNotEqual(DL.path_problems(text, root, waits=DL.WAITS, complete=True), [])
            # ... and the second row still waives while its marker is absent.
            text = {"CLAUDE.md": "Read `docs/getting-started.md`.\n"}
            self.assertEqual(DL.path_problems(text, root, waits=DL.WAITS, complete=True), [])


class TestCounts(unittest.TestCase):
    """R3 worked, then live (B5)."""

    def test_count_examples(self):
        for bad in (
            "20 agents",
            "twelve workflows",
            "13 model-visible skills",
            "2 rules",
            "20 shipped Python rules",
            "12 model-visible user skills",
            "**20** agents",
            "`20` agents",
            "twenty-one agents",
        ):
            self.assertNotEqual(DL.count_problems({"README.md": f"It has {bad}.\n"}), [], bad)
        for good in (
            "1 agent",
            "Python 3.11",
            "the four test layers",
            "",
            "The four test layers come first.",
            # WR-docs-contrib-C1-2: prose that states no count, a function word
            # of _FUNCTION_WORDS between the number and the noun.
            "Node 24 runs the workflows.",
            "step 2 runs the hooks.",
            "exit 2 when the hooks.",
            "line 12 of the checks.",
            "Python 3 and the rules.",
            "the 2 tiers and the checks.",
        ):
            self.assertEqual(DL.count_problems({"README.md": good}), [], good)

    def test_counts_live(self):
        self.assertEqual(DL.count_problems(_documents()), [])


class TestStagingAndTokens(unittest.TestCase):
    """R5 and R4, by example and live (B6)."""

    def test_staging_example(self):
        self.assertNotEqual(DL.staging_problems({"CONTRIBUTING.md": "Read `rewrite/spec/tables/rules.toml`.\n"}), [])
        self.assertNotEqual(DL.staging_problems({"CONTRIBUTING.md": "Work under `next/`.\n"}), [])
        self.assertNotEqual(DL.staging_problems({"CONTRIBUTING.md": "Work under `./next/` until the cutover.\n"}), [])
        self.assertEqual(DL.staging_problems({"CONTRIBUTING.md": "Read `tests/lint/roster.toml`.\n"}), [])
        # DC-OPEN-1, held by review: the tree named without a slash is unread
        # (WR-docs-contrib-11); the reviewer of the document holds the form.
        self.assertEqual(DL.staging_problems({"CONTRIBUTING.md": "the `next` tree holds it.\n"}), [])
        self.assertEqual(DL.staging_problems({"CONTRIBUTING.md": "Work under `next` until the cutover.\n"}), [])

    def test_staging_live(self):
        self.assertEqual(DL.staging_problems(_documents()), [])

    def test_token_live_and_example(self):
        self.assertEqual(DL.token_problems(_documents()), [])
        shaped = "ghp_" + "a1" * 12
        self.assertNotEqual(DL.token_problems({"RELEASING.md": f"The token is {shaped}.\n"}), [])

    def test_token_bearer_line(self):
        """The ``Bearer ...`` shape spans a space, so only a call of
        ``token_format`` on the line itself can catch it."""
        bearer = "Bearer " + "a1" * 9
        self.assertNotEqual(
            DL.token_problems({"RELEASING.md": f"Send `Authorization: {bearer}` north.\n"}),
            [],
        )

    def test_token_import_restores_sys_path(self):
        """The import of the token shapes takes its ``py/`` entry off
        ``sys.path`` again when it added one (WR-docs-contrib-6): under the
        suite the entry is already there, the restore never runs, and only
        this case holds it."""
        plugin_py = str(DL.NEXT / "plugins" / "vsdd-factory" / "py")
        without = [each for each in sys.path if each != plugin_py]
        with mock.patch.object(sys, "path", without), mock.patch.object(DL, "_TOKEN_FORMAT", None):
            self.assertEqual(DL.token_problems(_documents()), [])
            self.assertNotIn(plugin_py, sys.path, "the import left its path entry behind")


class TestCapsAndHeadings(unittest.TestCase):
    """R6 at both sides of each cap of the table, and the headings in order,
    fixture and live (B8, B9)."""

    def test_caps_both_sides(self):
        """149, 150 lines; 60, 61; 4,096, 4,097 bytes; 80, 81 -- the numbers
        pinned, so a moved cap is the break it is."""
        cases = (("README.md", 149, None), ("CLAUDE.md", 60, 4096), ("RELEASING.md", 80, None))
        for name, line_cap, byte_cap in cases:
            with self.subTest(document=name):
                if line_cap is not None:
                    self.assertEqual(DL.cap_problems({name: "\n" * (line_cap - 1) + "x"}, DL.CAPS), [])
                    self.assertNotEqual(DL.cap_problems({name: "\n" * line_cap + "x"}, DL.CAPS), [])
                if byte_cap is not None:
                    self.assertEqual(DL.cap_problems({name: "x" * byte_cap}, DL.CAPS), [])
                    self.assertNotEqual(DL.cap_problems({name: "x" * (byte_cap + 1)}, DL.CAPS), [])

    def test_caps_live(self):
        self.assertEqual(DL.cap_problems(_documents(), DL.CAPS), [])

    def test_headings_examples(self):
        headings = {"CLAUDE.md": ("Check your work", "Git")}
        self.assertEqual(DL.heading_problems({"CLAUDE.md": "## Check your work\n\n## Git\n"}, headings), [])
        self.assertEqual(
            DL.heading_problems({"CLAUDE.md": "## Check your work\n\n## More\n\n## Git\n"}, headings),
            [],
            "a heading more may stand between",
        )
        self.assertNotEqual(DL.heading_problems({"CLAUDE.md": "## Check your work\n"}, headings), [])
        self.assertNotEqual(DL.heading_problems({"CLAUDE.md": "## Git\n\n## Check your work\n"}, headings), [])

    def test_headings_live(self):
        self.assertEqual(DL.heading_problems(_documents(), DL.HEADINGS), [])


class TestNames(unittest.TestCase):
    """U4 and R8 over the live documents (B7)."""

    def test_names_live(self):
        texts = _documents()
        names = SL.command_names(SL.COMPLETE)
        self.assertEqual(SL.mention_problems(texts, names), [], texts.keys())
        roster_paths = [SL.NEXT / name for name in DL.DOCUMENTS]
        self.assertEqual(RL.reference_problems(roster_paths, _ROSTER), [])
        four = {name: texts[name] for name in DL.DOCUMENTS if name != "CHANGELOG.md"}
        self.assertEqual(SL.dead_word_problems(four, _DEAD_WORDS), [], four.keys())

    def test_a_wrong_command_is_named(self):
        names = SL.command_names(SL.COMPLETE)
        self.assertNotEqual(SL.mention_problems({"README.md": "Run `vsdd doctr`.\n"}, names), [])


class TestChangelog(unittest.TestCase):
    """R7: the bare heading of the manifest's version, with text (B10), and
    the dated heading of a later release read at its version."""

    def test_changelog(self):
        manifest = json.loads(
            (SL.PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8")
        )
        version = manifest["version"]
        texts = _documents()
        self.assertEqual(SL.changelog_problems(texts["CHANGELOG.md"], version, False, True), [])
        self.assertTrue(DL.section(texts["CHANGELOG.md"], version), "the heading holds the notes of 1.0.0")

    def test_changelog_dated_heading_over_bare(self):
        """The first release after 1.0.0: a dated `## 1.0.1 — <date>` above
        the bare `## 1.0.0`, which L-DOC's form admits and the lint reads."""
        text = (
            "# Changelog\n\nNewest first.\n\n"
            "## 1.0.1 — 2027-01-05\n\n- Fixed the widget.\n\n"
            "## 1.0.0\n\n- The first release.\n"
        )
        self.assertEqual(SL.changelog_problems(text, "1.0.1", False, True), [])
        self.assertEqual(DL.section(text, "1.0.1"), "- Fixed the widget.")
        self.assertEqual(
            DL.heading_problems({"CHANGELOG.md": text}, {"CHANGELOG.md": ("1.0.1", "1.0.0")}),
            [],
        )


class TestCheckWordsAndBuild(unittest.TestCase):
    """U1, U2 and R2, as children (B14, B11)."""

    def test_check_words(self):
        result = _child(str(NEXT / "tools" / "check.py"), "no-such-word")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        usage = DL.usage_words(result.stdout)
        self.assertTrue(usage, "the child prints a usage line")
        words = DL.check_words(_documents())
        self.assertTrue(
            words <= usage,
            f"the documents write words the usage line lacks: {sorted(words - usage)}",
        )

    def test_build(self):
        result = _child(str(NEXT / "tools" / "build.py"), "--check")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


class TestDurations(unittest.TestCase):
    """G-DURATION: no line that names the check command states a duration
    (ORCH-139); the measured figures have their one home on the design's page
    of the check command."""

    def test_duration_examples(self):
        line = "    uv run --no-sync python tools/check.py  # {0}\n"
        for bad in ("about three minutes", "3 minutes", "an hour", "5 seconds", "~45 min"):
            problems = DL.duration_problems({"CLAUDE.md": line.format(bad)})
            self.assertNotEqual(problems, [], bad)
            self.assertTrue(
                problems[0].startswith("CLAUDE.md: line 1 states a duration of the check"),
                problems,
            )
        for good in ("exit 2", "Python 3", "the three tiers"):
            self.assertEqual(
                DL.duration_problems({"CLAUDE.md": line.format(good)}),
                [],
                good,
            )
        # A duration on a line that does not name the command is unread: no
        # document line but a command line is policed here.
        self.assertEqual(
            DL.duration_problems(
                {
                    "RELEASING.md": "The tag job takes about a minute by itself.\n",
                    "CONTRIBUTING.md": "The hooks finish in seconds.\n",
                }
            ),
            [],
        )

    def test_durations_live(self):
        texts = _documents()
        self.assertEqual(DL.duration_problems(texts), [])
        # The emptiness above is measured, not vacuous: the same check over
        # the live documents with one duration seeded back names its line.
        seeded = dict(texts)
        seeded["README.md"] = (
            seeded["README.md"]
            + "\n    uv run --no-sync python tools/check.py  # about three minutes\n"
        )
        self.assertNotEqual(DL.duration_problems(seeded), [])


class TestSecretsAndJobs(unittest.TestCase):
    """R9 and U8 over the live workflows; the eight job ids (B12, B15, B16)."""

    def test_secrets(self):
        texts = _documents()
        self.assertEqual(
            DL.secret_problems(texts["RELEASING.md"], SL.NEXT / ".github" / "workflows"), []
        )
        for name in DL.secret_names(SL.NEXT / ".github" / "workflows"):
            self.assertIn(f"gh secret set {name}", texts["RELEASING.md"], name)
            self.assertIn("gh secret list", texts["RELEASING.md"])

    def test_a_secret_a_workflow_reads_but_the_document_lacks(self):
        with _tree({"ci.yml": "env:\n  KEY: ${{ secrets.SECOND_NAME }}\n"}) as workflows:
            text = "## Secrets\n\n- `FIRST_NAME` from the workflow\n\n```\ngh secret set FIRST_NAME --repo o/r\n```\n"
            problems = DL.secret_problems(text, workflows)
            self.assertEqual(
                problems,
                ["RELEASING.md: the workflow secret SECOND_NAME is not listed under ## Secrets"],
            )

    def test_check_exits(self):
        if not hasattr(CK, "SMOKE_EXITS"):
            self.skipTest("lint-first 3.2: CK.SMOKE_EXITS does not stand yet")
        codes = DL.exit_codes(_documents()["CONTRIBUTING.md"])
        self.assertEqual(codes, set(CK.SMOKE_EXITS))

    def test_exits_pin_the_command_sentence(self):
        """The four exits CONTRIBUTING writes are the command's own promise
        (G-EXIT, plan 3.2), pinned while the smoke constant is not on the
        tree; once ``CK.SMOKE_EXITS`` stands, test_check_exits holds the pin
        against the constant, and this case steps aside (WR-docs-contrib-7)."""
        if hasattr(CK, "SMOKE_EXITS"):
            self.skipTest("held by test_check_exits against CK.SMOKE_EXITS")
        codes = DL.exit_codes(_documents()["CONTRIBUTING.md"])
        self.assertEqual(codes, {0, 1, 2, 130})

    def test_jobs(self):
        texts = _documents()
        problems: list = []
        jobs = DL.job_names(texts["RELEASING.md"], problems)
        self.assertEqual(problems, [], "the live job list is measured")
        self.assertEqual(jobs, list(DL.RELEASE_JOBS))
        command_item = "## The procedure\n\n- `claude plugin tag plugins/vsdd-factory --push` makes the tag.\n"
        self.assertEqual(
            DL.job_names(command_item), [], "an item that opens with a backticked command gives no id"
        )

    def test_star_bullet_items(self):
        """G-JOBS and G-SECRET read an item opened with `*` or `+` too."""
        starred = "## The procedure\n\n* `check` — the tag absent: every job runs.\n"
        self.assertEqual(DL.job_names(starred), ["check"])
        plus = "## Secrets\n\n+ `A_NAME` — read by a job.\n"
        self.assertEqual(DL.listed_secrets(plus), ["A_NAME"])

    def test_job_list_absent_cannot_measure(self):
        problems: list = []
        names = DL.job_names("## What holds\n\nNothing here.\n", problems)
        self.assertEqual(names, [])
        self.assertEqual(problems, ["cannot measure: the ## The procedure section is absent"])


class TestTiesMapCannot(unittest.TestCase):
    """U5, U6, R10 and the rows of 5.1 (B13); each tie half proved, and every
    absent input of the tie given its ``cannot measure``."""

    def _tie_inputs(self):
        roster = {"platform": {"min_claude_code": "9.9.9", "python_floor": "3.11"}}
        install = "    /plugin marketplace add bohica-labs/claude-mp"
        plugin_readme = f"The plugin.\n\nInstall:\n\n{install}\n"
        readme = (
            f"{CK.MANIFEST_DESCRIPTION}\n\nClaude Code 9.9.9 or later, and Python 3.11 or "
            f"later.\n\nInstall:\n\n{install}\n"
        )
        node_line = "node --test tests/workflows/*.test.mjs"
        contributing = f"The workflow tier runs `{node_line}`.\n"
        ci_doc = {"jobs": {"workflows": {"steps": [{"run": node_line}]}}}
        return readme, contributing, plugin_readme, roster, ci_doc, node_line

    def test_ties(self):
        texts = _documents()
        readme = (SL.PLUGIN / "README.md").read_text(encoding="utf-8")
        problems = DL.tie_problems(texts, readme, _ROSTER, CK.MANIFEST_DESCRIPTION, CIW.load_ci())
        self.assertEqual(problems, [])

    def test_layout_covers_the_claude_table(self):
        """Every first cell of CLAUDE.md's table is a first cell of
        CONTRIBUTING's Layout table, and the tests/ row says the same of
        conformance in both (WR-docs-contrib-9)."""
        def first_cells(text, heading):
            rows = []
            for line in DL.section(text, heading).splitlines():
                stripped = line.strip()
                if not stripped.startswith("|"):
                    continue
                cell = stripped.strip("|").split("|")[0].strip()
                if "`" in cell:
                    rows.append(cell)
            return rows

        texts = _documents()
        claus = first_cells(texts["CLAUDE.md"], "Where things are")
        contributing = first_cells(texts["CONTRIBUTING.md"], "Layout")
        self.assertTrue(claus, "cannot measure: CLAUDE.md's table is absent")
        self.assertTrue(contributing, "cannot measure: CONTRIBUTING.md's Layout table is absent")
        missing = [cell for cell in claus if cell not in contributing]
        self.assertEqual(missing, [], "CONTRIBUTING's Layout lacks a row of CLAUDE.md's table")

        def second_cell(text, heading):
            for line in DL.section(text, heading).splitlines():
                stripped = line.strip()
                if not stripped.startswith("|"):
                    continue
                parts = [each.strip() for each in stripped.strip("|").split("|")]
                if parts and parts[0] == "`tests/`":
                    return parts[1] if len(parts) > 1 else ""
            return ""

        self.assertEqual(
            second_cell(texts["CLAUDE.md"], "Where things are"),
            second_cell(texts["CONTRIBUTING.md"], "Layout"),
            "the tests/ row's second cell must be equal in both tables",
        )

    def test_tie_description(self):
        readme, contributing, plugin_readme, roster, ci_doc, _node = self._tie_inputs()
        texts = {"README.md": readme, "CONTRIBUTING.md": contributing}
        self.assertEqual(DL.tie_problems(texts, plugin_readme, roster, CK.MANIFEST_DESCRIPTION, ci_doc), [])
        stripped = {"README.md": "Just a README.\n", "CONTRIBUTING.md": contributing}
        self.assertIn(
            "README.md: does not carry the manifest's description word for word",
            DL.tie_problems(stripped, plugin_readme, roster, CK.MANIFEST_DESCRIPTION, ci_doc),
        )

    def test_tie_floors(self):
        readme, contributing, plugin_readme, roster, ci_doc, _node = self._tie_inputs()
        texts = {"README.md": readme, "CONTRIBUTING.md": contributing}
        drifted = {"README.md": readme.replace("Python 3.11", "Python 3.12"), "CONTRIBUTING.md": contributing}
        self.assertIn(
            "README.md: does not name the Python floor 3.11",
            DL.tie_problems(drifted, plugin_readme, roster, CK.MANIFEST_DESCRIPTION, ci_doc),
        )
        self.assertEqual(DL.tie_problems(texts, plugin_readme, roster, CK.MANIFEST_DESCRIPTION, ci_doc), [])

    def test_tie_install_lines(self):
        _readme, contributing, plugin_readme, roster, ci_doc, _node = self._tie_inputs()
        description = CK.MANIFEST_DESCRIPTION
        full = {
            "README.md": (
                f"{description}\n\nClaude Code 9.9.9 or later, and Python 3.11 or later.\n\n"
                "Install:\n\n    /plugin marketplace add bohica-labs/claude-mp\n"
            ),
            "CONTRIBUTING.md": contributing,
        }
        missing = {
            "README.md": f"{description}\n\nClaude Code 9.9.9 or later, and Python 3.11 or later.\n",
            "CONTRIBUTING.md": contributing,
        }
        extra_readme = full["README.md"] + "\n    /plugin install other@somewhere\n"
        extra = {"README.md": extra_readme, "CONTRIBUTING.md": contributing}
        problems = DL.tie_problems(missing, plugin_readme, roster, description, ci_doc)
        self.assertIn(
            "README.md: the install line `/plugin marketplace add bohica-labs/claude-mp` is missing; "
            "plugins/vsdd-factory/README.md carries it",
            problems,
        )
        extra_problems = DL.tie_problems(extra, plugin_readme, roster, description, ci_doc)
        self.assertIn(
            "README.md: the install line `/plugin install other@somewhere` stands in no other document; "
            "plugins/vsdd-factory/README.md carries the install lines",
            extra_problems,
        )
        self.assertEqual(DL.tie_problems(full, plugin_readme, roster, description, ci_doc), [])

    def test_install_lines_are_read_only_when_indented(self):
        """An unindented install line after a blank line is no install line:
        a ``\\s+`` reader takes the newline before it for the indentation
        (WR-docs-contrib-11)."""
        readme, contributing, plugin_readme, roster, ci_doc, _node = self._tie_inputs()
        unindented = "The plugin.\n\n/plugin marketplace add bohica-labs/claude-mp\n"
        self.assertIn(
            "cannot measure: plugins/vsdd-factory/README.md: no indented `/plugin` install line stands",
            DL.tie_problems(
                {"README.md": readme, "CONTRIBUTING.md": contributing},
                unindented,
                roster,
                CK.MANIFEST_DESCRIPTION,
                ci_doc,
            ),
        )
        stray = readme + "\n/plugin install other@somewhere\n"
        problems = DL.tie_problems(
            {"README.md": stray, "CONTRIBUTING.md": contributing},
            plugin_readme,
            roster,
            CK.MANIFEST_DESCRIPTION,
            ci_doc,
        )
        self.assertEqual(
            [each for each in problems if "other@somewhere" in each],
            [],
            "a line not indented on its own line is read as an install line",
        )

    def test_tie_node_line(self):
        readme, _contributing, plugin_readme, roster, ci_doc, node_line = self._tie_inputs()
        texts = {"README.md": readme, "CONTRIBUTING.md": "The workflow tier runs some line.\n"}
        self.assertIn(
            f"CONTRIBUTING.md: the workflow tier's line `{node_line}` is not the line ci.yml runs",
            DL.tie_problems(texts, plugin_readme, roster, CK.MANIFEST_DESCRIPTION, ci_doc),
        )
        whole = {"README.md": readme, "CONTRIBUTING.md": f"Run `{node_line}` here.\n"}
        self.assertEqual(DL.tie_problems(whole, plugin_readme, roster, CK.MANIFEST_DESCRIPTION, ci_doc), [])

    def test_tie_cannot_measure(self):
        readme, contributing, plugin_readme, roster, ci_doc, _node = self._tie_inputs()
        texts = {"README.md": readme, "CONTRIBUTING.md": contributing}
        # Each floor key absent alone is its own cannot measure, with its
        # exact message (WR-docs-contrib-4); both absent gives both.
        empty_roster = {"platform": {}}
        self.assertEqual(
            [
                each
                for each in DL.tie_problems(texts, plugin_readme, empty_roster, CK.MANIFEST_DESCRIPTION, ci_doc)
                if "roster.toml" in each
            ],
            [
                "cannot measure: tests/lint/roster.toml [platform]: min_claude_code absent",
                "cannot measure: tests/lint/roster.toml [platform]: python_floor absent",
            ],
        )
        only_python = {"platform": {"python_floor": "3.11"}}
        self.assertIn(
            "cannot measure: tests/lint/roster.toml [platform]: min_claude_code absent",
            DL.tie_problems(texts, plugin_readme, only_python, CK.MANIFEST_DESCRIPTION, ci_doc),
        )
        only_claude = {"platform": {"min_claude_code": "2.1.0"}}
        self.assertIn(
            "cannot measure: tests/lint/roster.toml [platform]: python_floor absent",
            DL.tie_problems(texts, plugin_readme, only_claude, CK.MANIFEST_DESCRIPTION, ci_doc),
        )
        # A text without README.md, and one without CONTRIBUTING.md.
        self.assertEqual(
            DL.tie_problems(
                {"CONTRIBUTING.md": contributing}, plugin_readme, roster, CK.MANIFEST_DESCRIPTION, ci_doc
            ),
            ["cannot measure: README.md: absent or empty"],
        )
        self.assertEqual(
            DL.tie_problems({"README.md": readme}, plugin_readme, roster, CK.MANIFEST_DESCRIPTION, ci_doc),
            ["cannot measure: CONTRIBUTING.md: absent or empty"],
        )
        plain_readme = "No install line here.\n"
        self.assertIn(
            "cannot measure: plugins/vsdd-factory/README.md: no indented `/plugin` install line stands",
            DL.tie_problems(texts, plain_readme, roster, CK.MANIFEST_DESCRIPTION, ci_doc),
        )
        self.assertIn(
            "cannot measure: .github/workflows/ci.yml: the job workflows is absent",
            DL.tie_problems(texts, plugin_readme, roster, CK.MANIFEST_DESCRIPTION, {"jobs": {}}),
        )
        no_node = {"jobs": {"workflows": {"steps": [{"run": "echo done"}]}}}
        self.assertIn(
            "cannot measure: .github/workflows/ci.yml's job workflows: no node --test line stands",
            DL.tie_problems(texts, plugin_readme, roster, CK.MANIFEST_DESCRIPTION, no_node),
        )
        # The description absent is a cannot measure too.
        self.assertIn(
            "cannot measure: the manifest's description: absent",
            DL.tie_problems(texts, plugin_readme, roster, "", ci_doc),
        )

    def test_map(self):
        with _tree({"docs/extra-page.md": ""}) as root:
            mapped = "## Documentation\n\n- [Extra](docs/extra-page.md): for a user.\n"
            self.assertEqual(DL.map_problems(mapped, root), [])
            missing = "## Documentation\n\n- [Other](docs/other.md): for a user.\n"
            self.assertEqual(
                DL.map_problems(missing, root),
                ["README.md: docs/extra-page.md is not in the map under ## Documentation"],
            )

    def test_map_live(self):
        self.assertEqual(DL.map_problems(_documents()["README.md"], SL.NEXT), [])

    def test_cannot_empty_and_absent(self):
        with _trees({"README.md": ""}, {"tools/x": ""}) as trees:
            first, second = trees
            texts, problems = DL.read_documents(first)
            self.assertEqual(texts, {})
            self.assertEqual(len(problems), len(DL.DOCUMENTS), problems)
            self.assertTrue(all(each.startswith("cannot measure: ") for each in problems))
            self.assertIn("empty", " ".join(problems))

            absent, problems = DL.read_documents(second)
            self.assertEqual(absent, {})
            self.assertEqual(len(problems), len(DL.DOCUMENTS), problems)
            self.assertTrue(all(each.startswith("cannot measure: ") for each in problems))

    def test_cannot_unreadable_workflow(self):
        with _tree({"README.md": "## Secrets\n\n- `A_NAME` at ease\n"}) as holder:
            (holder / "workflow.yml").write_bytes(b"\xff\xfe")
            text = (holder / "README.md").read_text(encoding="utf-8")
            problems = DL.secret_problems(text, holder)
            self.assertEqual(len(problems), 1, problems)
            self.assertTrue(problems[0].startswith("cannot measure: workflow.yml: not UTF-8"), problems)

    def test_cannot_map_section_absent(self):
        with _tree({"README.md": "x\n", "docs/x.md": ""}) as root:
            problems = DL.map_problems("no ## Documentation here", root)
            self.assertEqual(problems, ["cannot measure: README.md: the ## Documentation section is absent"])

    def test_cannot_not_utf8_document(self):
        with _tree({"README.md": "x\n"}) as holder:
            (holder / "CLAUDE.md").write_bytes(b"\xff\xfe\xff")
            texts, problems = DL.read_documents(holder)
            self.assertNotIn("CLAUDE.md", texts)
            self.assertTrue(
                any(each.startswith("cannot measure: CLAUDE.md: not UTF-8: ") for each in problems),
                problems,
            )

    def test_cannot_secret_sections_absent(self):
        with _tree({"README.md": "## Secrets\n\n- `A_NAME` at ease\n"}) as holder:
            no_secrets = "## What holds\n\nNothing.\n"
            problems = DL.secret_problems(no_secrets, holder)
            self.assertEqual(problems, ["cannot measure: RELEASING.md: the ## Secrets section is absent"])

    def test_cannot_no_workflow_directory(self):
        with _tree({"README.md": "## Secrets\n\n- `A_NAME` at ease\n"}) as holder:
            text = (holder / "README.md").read_text(encoding="utf-8")
            problems = DL.secret_problems(text, holder / "nowhere")
            self.assertEqual(problems, ["cannot measure: .github/workflows: no workflow directory stands"])

    def test_cannot_no_workflow_file(self):
        with _tree({"README.md": "## Secrets\n\n- `A_NAME` at ease\n"}) as holder:
            text = (holder / "README.md").read_text(encoding="utf-8")
            problems = DL.secret_problems(text, holder)
            self.assertEqual(problems, ["cannot measure: .github/workflows: no workflow file stands"])

    def test_both_directions_of_the_secret_tie(self):
        text = (
            "## Secrets\n\n- `FIRST_NAME` from the workflow\n- `UNUSED_NAME` from nowhere\n\n"
            "```\ngh secret set FIRST_NAME --repo o/r\ngh secret set UNUSED_NAME --repo o/r\n```\n"
        )
        with _tree({"README.md": text}) as holder:
            (holder / "ci.yml").write_text("env:\n  KEY: ${{ secrets.FIRST_NAME }}\n", encoding="utf-8")
            problems = DL.secret_problems(text, holder, both=True)
            self.assertEqual(problems, ["RELEASING.md: the secret UNUSED_NAME is listed but no workflow reads it"])
            (holder / "unused.yml").write_text("env:\n  KEY: ${{ secrets.UNUSED_NAME }}\n", encoding="utf-8")
            self.assertEqual(DL.secret_problems(text, holder, both=True), [])

    def test_github_token_is_excluded(self):
        text = "## Secrets\n\n```\ngh secret list --repo o/r\n```\n"
        with _tree({"README.md": text}) as holder:
            (holder / "ci.yml").write_text(
                "env:\n  KEY: ${{ secrets.GITHUB_TOKEN }}\n", encoding="utf-8"
            )
            self.assertEqual(DL.secret_names(holder), set())
            self.assertEqual(DL.secret_problems(text, holder, both=True), [])

    def test_secret_names_reports_the_unreadable(self):
        with _tree({"seed.md": "x\n"}) as holder:
            (holder / "broken.yml").write_bytes(b"\xff\xfe")
            problems: list = []
            names = DL.secret_names(holder, problems)
            self.assertEqual(names, set())
            self.assertTrue(
                problems and problems[0].startswith("cannot measure: broken.yml: not UTF-8: "),
                problems,
            )
            (holder / "locked.yml").mkdir()  # a directory: reading it is an OSError
            unreadable: list = []
            DL.secret_names(holder, unreadable)
            self.assertTrue(
                any(each.startswith("cannot measure: locked.yml: unreadable: ") for each in unreadable),
                unreadable,
            )


class TestOneHome(unittest.TestCase):
    """The second homes are held to their originals (WR-docs-contrib-7)."""

    def test_anchor_tie(self):
        segments = {directive.split("/")[0] for directive in CK.SKELETON_DIRS}
        self.assertTrue(segments, "cannot measure: CK.SKELETON_DIRS is empty")
        self.assertEqual(set(DL.ANCHORS), segments)

    def test_next_tie(self):
        self.assertEqual(DL.NEXT, SL.NEXT)


class TestTheTable(unittest.TestCase):
    """The table of breaks parses and its targets stand."""

    def test_the_table_is_an_array_whose_entries_hold(self):
        table = json.loads(_BREAKS_TABLE.read_text(encoding="utf-8"))
        self.assertIsInstance(table, list)
        for entry in table:
            with self.subTest(brake=entry.get("id")):
                for key in ("id", "file", "old", "new", "tests", "why"):
                    self.assertIn(key, entry, entry.get("id"))
                self.assertTrue(tree_path(entry["file"]).is_file(), entry["file"])
                self.assertTrue(entry["tests"], entry["id"])
                self.assertNotEqual(entry["old"], entry["new"], entry["id"])


if __name__ == "__main__":
    unittest.main()
