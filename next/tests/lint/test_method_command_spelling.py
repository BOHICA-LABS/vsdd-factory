"""The spelling of a project command, as the methods teach it (ORCH-312).

The auto-allow rule is a positive grammar on purpose (ORCH-3): what it does
not read meets the ordinary permission prompt. The methods therefore carry,
after their clause on project commands and git, the spelling the rule reads,
held by this lint: every method that carries ``Project commands run as``
carries the command sentence exactly once, and every method that carries
``Git writes:`` carries the git sentence exactly once and nowhere else — or
stands on the owed list ``method_command_spelling_owed.json``, which a unit
takes its row out of when it adds the sentence, so the list cannot go stale.
At the round's cut the list held toolchain.md; ci.md, observability.md,
claude-md.md and release-notes.md went owed in the round itself, where the
walker tests/lint/test_agents_support_files.py (lint-first's and
lint-close's, off this round's lines) reads the git sentence's teaching span
as a concrete call.
A method in neither set that names ``cd <worktree>`` or runs a configured
command of the shipped sample project in a Bash line is reported too: that
is the teaching gone missing where an agent would need it.

The one source of the two sentences is this module: the hook test
``tests/hooks/test_method_command_spelling_permits.py`` imports them and ties
every form they name to the rule's permit, through the real hook runner
(measured at commit 7adbeb59, 2026-12-04: every form below permitted at
``core`` and at ``extended`` for the implementer and the test-writer in a
story worktree, and every form the real run saw refused unmoved).
"""

from __future__ import annotations

import json
import re
import tomllib
import unittest
from pathlib import Path

from tests.tree import ROOT, tree_path

NEXT = ROOT
METHODS = NEXT / "plugins" / "vsdd-factory" / "methods"
OWED = Path(__file__).resolve().parent / "method_command_spelling_owed.json"
BREAKS = Path(__file__).resolve().parent / "fix_method_command_spelling_breaks.json"
SAMPLE_FACTORY = (
    NEXT / "tests" / "e2e" / "sample-project" / ".factory" / "factory.toml"
)

#: The command sentence, byte for byte as it stands in every carrier method.
COMMAND_SENTENCE = (
    "A project command is the whole command of its own Bash call, typed exactly as "
    "`cd <worktree> && <the command as the configuration prints it>`: nothing before it, "
    "and nothing after it but ` 2>&1` and one filter the approval rule reads "
    "(`| tail -n <N>`, `| head -n <N>`, `| wc -l`, `| grep <one pattern>`); "
    "no `;`, no `||`, no `echo $?` (the exit code is in the tool's answer), "
    "no redirect to a file."
)

#: The git sentence, byte for byte as it stands in every committing method.
#: The verbs it names as read are the keys of ``vsdd.rules.auto_allow.GIT``:
#: the hook test's tie holds the two equal (measured 2026-12-04, see there).
GIT_SENTENCE = (
    "Git is typed as `git -C <worktree> <verb> ...`, one verb a call, never after `cd`; "
    "the approval rule reads `add`, `commit`, `rm`, `mv`, `restore`, `status`, `diff` and `log` "
    "(the head's id: `git -C <worktree> log -1 --format=%H`); a file is removed or renamed by "
    "`rm` or `mv` of that form as the whole command, never by a plain `rm` or `mv`; "
    "`clean` is refused by the Bash wall, and `rev-parse` meets the prompt at `core` and is read "
    "at `extended`."
)

#: The clause whose presence puts a method under this lint.
MARKER = "Project commands run as `cd <worktree> && ...`"
GIT_MARKER = "Git writes:"

#: The one filter enumeration the sentence may name, as measured through the
#: real hook: this constant is its one home, and the hook test imports it
#: beside the sentences.
MEASURED_FILTERS = (
    "`| tail -n <N>`",
    "`| head -n <N>`",
    "`| wc -l`",
    "`| grep <one pattern>`",
)


def owed_rows() -> list[dict]:
    """The methods a run in flight still owes the sentence."""
    return json.loads(OWED.read_text(encoding="utf-8"))


def configured_commands(path: Path = SAMPLE_FACTORY) -> tuple[str, ...]:
    """The shipped sample project's configured command lines: the non-empty
    ``[commands]`` values that hold arguments (a real Bash call, not a report
    key), sorted, as the data the second detector half is grounded on."""
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    values = [
        value.strip()
        for value in data.get("commands", {}).values()
        if isinstance(value, str) and value.strip() and " " in value.strip()
    ]
    return tuple(sorted(values))


def _names_in_a_bash_line(text: str, command: str) -> bool:
    """Whether a code span of ``text`` names the configured ``command``."""
    return re.search(rf"`[^`]*{re.escape(command)}[^`]*`", text) is not None


def spelling_violations(
    methods: dict[str, str],
    owed: list[dict],
    configured: tuple[str, ...] = (),
) -> list[str]:
    """The lint over ``methods`` (name to text) against ``owed`` rows, and
    over the configured commands' spellings (``cd <worktree>`` or a configured
    command in a Bash line, without the sentence: neither set)."""
    found: list[str] = []
    owed_names = {row["method"] for row in owed}
    for name, text in sorted(methods.items()):
        carrier = MARKER in text
        has_command = COMMAND_SENTENCE in text
        on_owed = name in owed_names
        if on_owed and has_command:
            found.append(f"{name}: stands on the owed list and already carries the "
                         "sentence: its row is stale and is to be taken out")
        if carrier and not on_owed:
            if text.count(COMMAND_SENTENCE) != 1:
                found.append(f"{name}: carries {MARKER!r} without the command "
                             "sentence exactly once")
            if GIT_MARKER in text and text.count(GIT_SENTENCE) != 1:
                found.append(f"{name}: carries {GIT_MARKER!r} without the git "
                             "sentence exactly once")
        if GIT_SENTENCE in text and GIT_MARKER not in text:
            found.append(f"{name}: carries the git sentence where no "
                         f"{GIT_MARKER!r} stands")
        if not carrier and not on_owed:
            if "cd <worktree>" in text:
                found.append(f"{name}: names `cd <worktree>` and stands in neither "
                             "set: the carrier set or the owed list")
            named = [cmd for cmd in configured
                     if _names_in_a_bash_line(text, cmd)]
            if named:
                found.append(
                    f"{name}: runs the configured command {named[0]!r} in a Bash "
                    "line and stands in neither set: the carrier set or the "
                    "owed list")
    return found


class TestShippedMethods(unittest.TestCase):
    """The lint over the shipped methods, and the fixtures for its reports."""

    @staticmethod
    def _shipped() -> dict[str, str]:
        return {
            path.name: path.read_text(encoding="utf-8")
            for path in sorted(METHODS.glob("*.md"))
        }

    def test_every_carrier_carries_the_spelling(self):
        """Every method in neither gap carries both sentences where owed, and
        no method runs a configured command without the sentence."""
        self.assertEqual(
            spelling_violations(self._shipped(), owed_rows(), configured_commands()),
            [],
        )

    def test_the_sample_grounding_holds_commands(self):
        """The detector's data is the shipped sample's real configured command
        lines — named, never counted (ORCH-69)."""
        commands = configured_commands()
        self.assertIn("uv run --no-project python tools/junit_runner.py", commands)
        self.assertNotIn("", commands)

    def test_the_walk_is_not_empty(self):
        """The walk reads the carriers by name: 27 on the base (7adbeb59,
        2026-12-04), one of them on the owed list — a later unit may grow the
        set, never shrink it."""
        methods = self._shipped()
        carriers = [name for name, text in methods.items() if MARKER in text]
        self.assertGreaterEqual(len(carriers), 27, carriers)
        for name in ("tdd.md", "failing-tests.md", "ci.md", "demo.md"):
            self.assertIn(name, carriers)
        git_writers = [name for name, text in methods.items() if GIT_MARKER in text]
        self.assertGreaterEqual(len(git_writers), 25, git_writers)
        self.assertIn("failing-tests.md", git_writers)
        self.assertNotIn("demo.md", git_writers)

    def test_the_shipped_finding_files_carry_both_sentences(self):
        """tdd.md, the finding's file, carries both; failing-tests.md too."""
        for name in ("tdd.md", "failing-tests.md"):
            text = (METHODS / name).read_text(encoding="utf-8")
            self.assertIn(COMMAND_SENTENCE, text, name)
            self.assertIn(GIT_SENTENCE, text, name)

    def test_the_owed_row_is_live(self):
        """Every owed row names a carrier method that stands without the
        sentence, with a holder and a reason: when its holder adds the
        sentence, the walk goes red until the row is taken out, so the list
        cannot go stale. toolchain.md was owed at the round's cut; ci,
        observability, claude-md and release-notes went owed in the round
        itself (2026-12-04): the walker
        tests/lint/test_agents_support_files.py::TestCommands -- a file off
        this round's lines -- reads the git sentence's teaching span as a
        concrete call."""
        for row in owed_rows():
            for field in ("method", "holder", "why"):
                self.assertTrue(row[field], row)
            text = (METHODS / row["method"]).read_text(encoding="utf-8")
            with self.subTest(method=row["method"]):
                self.assertIn(MARKER, text)
                self.assertNotIn(COMMAND_SENTENCE, text)
                self.assertNotIn(GIT_SENTENCE, text)

    #: The retired state, simulated: toolchain.md carries the sentence (so its
    #: holder's ruled step has landed) and its row is gone from the list —
    #: exactly the state the holder of the owed row brings about (ORCH-69: no
    #: test here pins the shipped listing, so the step turns nothing red).
    def test_the_retired_state_reports_nothing(self):
        """The state after the holder's step — the sentence in toolchain.md,
        the owed list without its row — passes the lint."""
        rows = [r for r in owed_rows() if r["method"] != "toolchain.md"]
        self.assertEqual(
            spelling_violations({"toolchain.md": self.RETIRED}, rows), [])

    # --- the fixtures: one per report the lint can give -------------------

    GOOD = (
        "# tdd\n\n## Inputs\nThe worktree path. " + MARKER
        + " Git writes: `add`, `commit` and read commands only. "
        + COMMAND_SENTENCE + " " + GIT_SENTENCE + "\n\n## Steps\n1. Do it.\n"
    )

    #: toolchain.md as its holder's ruled step leaves it: both sentences in.
    RETIRED = (
        "# toolchain\n\n## Inputs\nThe worktree path. " + MARKER
        + " Git writes: `add`, `commit` and read commands only. "
        + COMMAND_SENTENCE + " " + GIT_SENTENCE + "\n\n## Steps\n1. Do it.\n"
    )

    def test_the_clean_fixture_reports_nothing(self):
        self.assertEqual(spelling_violations({"tdd.md": self.GOOD}, owed_rows()), [])

    def test_a_carrier_without_the_sentence_is_reported(self):
        stripped = self.GOOD.replace(" " + COMMAND_SENTENCE, "").replace(
            " " + GIT_SENTENCE, "")
        found = spelling_violations({"tdd.md": stripped}, owed_rows())
        self.assertEqual(len(found), 2, found)
        self.assertIn("command", found[0])
        self.assertIn("git", found[1])
        self.assertTrue(all("tdd.md" in p for p in found), found)

    def test_the_sentence_twice_is_reported(self):
        doubled = self.GOOD.replace(GIT_SENTENCE, GIT_SENTENCE + " " + COMMAND_SENTENCE)
        found = spelling_violations({"tdd.md": doubled}, owed_rows())
        self.assertTrue(any("exactly once" in p for p in found), found)

    def test_a_stale_owed_row_is_reported(self):
        owed = [{"method": "tdd.md", "holder": "x", "why": "y"}]
        found = spelling_violations({"tdd.md": self.GOOD}, owed)
        self.assertTrue(any("stale" in p for p in found), found)

    def test_the_git_sentence_nowhere_else(self):
        without_git_writes = self.GOOD.replace(
            " Git writes: `add`, `commit` and read commands only.", "")
        found = spelling_violations({"tdd.md": without_git_writes}, owed_rows())
        self.assertTrue(any("where no" in p for p in found), found)

    def test_an_unreported_carrier_is_reported(self):
        bare = "# x\n\n## Inputs\ncd <worktree> is the spelling.\n"
        found = spelling_violations({"new.md": bare}, owed_rows())
        self.assertTrue(any("neither" in p for p in found), found)

    def test_a_configured_command_in_a_bash_line_is_reported(self):
        """The second detector half: a method with no marker and no owed row
        that runs a configured command in a Bash line is reported."""
        bare = "# x\n\n## Inputs\nRun `uv run --no-project python tools/lint.py` now.\n"
        found = spelling_violations(
            {"new.md": bare}, owed_rows(),
            ("uv run --no-project python tools/lint.py",))
        self.assertTrue(any("configured command" in p for p in found), found)
        # the span matters: the same command in plain prose is no Bash line
        prose = "# x\n\n## Inputs\nuv run --no-project python tools/lint.py runs.\n"
        self.assertEqual(
            spelling_violations({"new.md": prose}, owed_rows(),
                                ("uv run --no-project python tools/lint.py",)),
            [])


class TestTheBreaksTable(unittest.TestCase):
    """The table of breaks is data: each row's ``old`` stands exactly once in
    its file, so the breaks tool can apply it, and each row names its proof."""

    def test_each_old_stands_exactly_once(self):
        rows = json.loads(BREAKS.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(rows), 5)
        for row in rows:
            text = tree_path(row["file"]).read_text(encoding="utf-8")
            self.assertEqual(text.count(row["old"]), 1, row["id"])

    def test_each_row_names_a_proof(self):
        rows = json.loads(BREAKS.read_text(encoding="utf-8"))
        for row in rows:
            self.assertTrue(row["tests"], row["id"])
            self.assertTrue(row["why"], row["id"])


if __name__ == "__main__":
    unittest.main()
