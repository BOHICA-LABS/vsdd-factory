"""Command tests for tools/gen_reference.py: the exits and both streams of
the generator's every row (docs-user-1 plan 3.1), through a child process on
a copy of the tree, as docs-user's plan 2 and its readings prescribe: the
copy is ``next/plugins/vsdd-factory`` with the generator beside it; an
unchanged copy is shared, a test that changes one has its own.

Children run with a closed standard input and ``LC_ALL=C``; nothing of the
real tree is written. R6 of the plan's resolutions: the remedy's line is
asserted and then run, with ``sys.executable`` and ``-B``.
"""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
GENERATOR = NEXT / "tools" / "gen_reference.py"

_spec = importlib.util.spec_from_file_location("vsdd_gen_reference_cmd", GENERATOR)
GR = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(GR)


def _child(tree: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-B", str(tree / "next" / "tools" / "gen_reference.py"), *args],
        capture_output=True, text=True, check=False, cwd=str(tree / "next"),
        env=dict(os.environ, LC_ALL="C"), stdin=subprocess.DEVNULL,
    )


class _Tree(unittest.TestCase):
    """The shared unchanged copy, and a fresh copy a test changes."""

    @classmethod
    def setUpClass(cls):
        cls.base = Path(tempfile.mkdtemp(prefix="gc-template-"))
        plugin = cls.base / "next" / "plugins" / "vsdd-factory"
        shutil.copytree(PLUGIN, plugin,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        (cls.base / "next" / "tools").mkdir()
        shutil.copy2(GENERATOR, cls.base / "next" / "tools" / "gen_reference.py")
        result = _child(cls.base)
        assert result.returncode == 0, result.stdout + result.stderr

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.base, ignore_errors=True)

    def fresh(self) -> Path:
        holder = Path(tempfile.mkdtemp(prefix="gc-copy-"))
        self.addCleanup(shutil.rmtree, holder, ignore_errors=True)
        shutil.copytree(self.base / "next", holder / "next",
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        return holder


class TestTheCommand(_Tree):
    """gc::write, ::idempotent, ::check_clean (W1, W2), by a child."""

    def test_write_reports_the_six_pages_once_and_is_silent_when_current(self):
        tree = self.fresh()
        for page in GR.PAGES:
            (tree / f"next/docs/reference/{page}.md").unlink()
        result = _child(tree)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            [line for line in result.stdout.splitlines()],
            [f"wrote docs/reference/{page}" for page in GR.PAGES],
        )
        again = _child(tree)
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual(again.stdout, "", "a second run writes nothing")

    def test_check_clean_on_the_copy_and_on_the_real_tree(self):
        result = _child(self.base, "--check")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout, "")
        # the real tree's committed pages are current, read-only
        real = subprocess.run(
            [sys.executable, "-B", str(GENERATOR), "--check"],
            capture_output=True, text=True, check=False, cwd=str(NEXT),
            env=dict(os.environ, LC_ALL="C"), stdin=subprocess.DEVNULL,
        )
        self.assertEqual(real.returncode, 0, real.stdout + real.stderr)
        self.assertEqual(real.stdout, "")


class TestDrift(_Tree):
    """gc::drift_each_source, ::remedy (W3): a source changed, --check names
    the page; the printed remedy, run, clears it."""

    def _one_drift(self, tree: Path) -> str:
        result = _child(tree, "--check")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(len(result.stdout.strip().splitlines()), 2, result.stdout)
        return result.stdout.strip().splitlines()[0]

    def test_an_agent_a_skill_a_script_and_a_key_in_turn(self):
        # each change lands inside a rendered line, where no trailing-space
        # strip of a comparison can smooth it away (a page line's trailing
        # whitespace is stripped at render, by design)
        cases = (
            (lambda tree: (tree / "next/plugins/vsdd-factory/agents/verifier.md")
                .write_text(
                    (tree / "next/plugins/vsdd-factory/agents/verifier.md")
                    .read_text(encoding="utf-8")
                    .replace("reports measurements.", "reports every measurement."),
                    encoding="utf-8"),
             "drift: docs/reference/agents.md"),
            (lambda tree: (tree / "next/plugins/vsdd-factory/skills/brief/SKILL.md")
                .write_text(
                    (tree / "next/plugins/vsdd-factory/skills/brief/SKILL.md")
                    .read_text(encoding="utf-8")
                    .replace("Guided creation of the product brief",
                             "Guided creation of a product brief"),
                    encoding="utf-8"),
             "drift: docs/reference/skills.md"),
            (lambda tree: (tree / "next/plugins/vsdd-factory/workflows/spec.js")
                .write_text(
                    (tree / "next/plugins/vsdd-factory/workflows/spec.js")
                    .read_text(encoding="utf-8").replace("the specification set",
                                                         "the specification srt"),
                    encoding="utf-8"),
             "drift: docs/reference/workflows.md"),
            (lambda tree: _reschema(tree),
             "drift: docs/reference/configuration-keys.md"),
        )
        for change, expected in cases:
            with self.subTest(expected=expected):
                tree = self.fresh()
                change(tree)
                line = self._one_drift(tree)
                self.assertTrue(line.startswith(expected), line)

    def test_a_rule_a_command_and_an_option_by_the_keyword_route(self):
        from vsdd.cli import dispatch as dispatch_module
        from vsdd.hooks import registry as registry_module
        import dataclasses

        altered = tuple(
            dataclasses.replace(entry, summary=entry.summary + " (revisited)")
            if entry.id == "merge-guard" else entry
            for entry in registry_module.RULES
        )
        copy = GR.check(NEXT, rules=altered)
        self.assertEqual([line.rsplit(" line ", 1)[0] for line in copy
                          if line.startswith("drift: ")],
                         ["drift: docs/reference/rules.md"], copy)

        original_configure = dispatch_module.commands()[("doctor",)].configure

        def with_spur(parser):
            if original_configure is not None:
                original_configure(parser)
            parser.add_argument("--spur", action="store_true", help="a spur")

        table = dict(dispatch_module.commands())
        doctor = table[("doctor",)]
        table[("doctor",)] = dataclasses.replace(doctor, configure=with_spur)
        copy = GR.check(NEXT, commands=table)
        self.assertEqual([line.rsplit(" line ", 1)[0] for line in copy
                          if line.startswith("drift: ")],
                         ["drift: docs/reference/cli.md"], copy)

        # the command case (WR-docs-user-1-7): a table that gains a command
        # drifts on cli.md, one line past the page on disk
        grown = dict(dispatch_module.commands())
        grown[("zz", "added")] = doctor
        copy = GR.check(NEXT, commands=grown)
        disk = (NEXT / "docs" / "reference" / "cli.md").read_text(encoding="utf-8")
        self.assertEqual([line for line in copy if line.startswith("drift: ")],
                         [f"drift: docs/reference/cli.md line {len(disk.splitlines()) + 1}"],
                         copy)

    def test_remedy(self):
        tree = self.fresh()
        (tree / "next/docs/reference/cli.md").write_text(
            "vandalised\n", encoding="utf-8")
        result = _child(tree, "--check")
        self.assertEqual(result.returncode, 1)
        lines = result.stdout.strip().splitlines()
        remedy = "run: uv run --no-sync python tools/gen_reference.py"
        self.assertEqual(lines[-1], remedy, result.stdout)
        # run what follows `python` in the copy, with sys.executable and -B
        run = subprocess.run(
            [sys.executable, "-B", str(tree / "next/tools/gen_reference.py")],
            capture_output=True, text=True, check=False, cwd=str(tree / "next"),
            env=dict(os.environ, LC_ALL="C"), stdin=subprocess.DEVNULL,
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        after = _child(tree, "--check")
        self.assertEqual(after.returncode, 0, after.stdout + after.stderr)


def _reschema(tree: Path) -> None:
    path = tree / "next/plugins/vsdd-factory/schemas/config.schema.json"
    schema = json.loads(path.read_text(encoding="utf-8"))
    schema["properties"]["branches"]["properties"]["story"]["type"] = "text"
    path.write_text(json.dumps(schema, indent=2, sort_keys=False) + "\n", encoding="utf-8")


class TestRefusals(_Tree):
    """gc::hand_edit, ::stray, ::missing, ::bytes, ::usage, ::paths,
    ::not_a_file (R1, 5.1, 5.3)."""

    def test_hand_edit_names_the_line(self):
        tree = self.fresh()
        page = tree / "next/docs/reference/agents.md"
        lines = page.read_text(encoding="utf-8").splitlines()
        index = next(i for i, line in enumerate(lines) if line.startswith("- "))
        lines[index] = "vandalised " + lines[index]
        page.write_text("\n".join(lines) + "\n", encoding="utf-8")
        result = _child(tree, "--check")
        self.assertEqual(result.returncode, 1)
        self.assertTrue(any(line.startswith(f"drift: docs/reference/agents.md line {index + 1}")
                            for line in result.stdout.splitlines()), result.stdout)

    def test_a_stray_file(self):
        tree = self.fresh()
        (tree / "next/docs/reference/notes.md").write_text("stray\n", encoding="utf-8")
        result = _child(tree, "--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("stray: docs/reference/notes.md", result.stdout)
        self.assertIn("run: uv run --no-sync python tools/gen_reference.py", result.stdout)

    def test_missing_page_and_missing_directory(self):
        tree = self.fresh()
        (tree / "next/docs/reference/cli.md").unlink()
        result = _child(tree, "--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("missing: docs/reference/cli.md", result.stdout)
        whole = self.fresh()
        shutil.rmtree(whole / "next/docs/reference")
        result = _child(whole, "--check")
        self.assertEqual(result.returncode, 1)
        for page in GR.PAGES:
            self.assertIn(f"missing: docs/reference/{page}.md", result.stdout)

    def test_bytes_trailing_space_crlf_and_final_newline_are_drift(self):
        page_rel = "next/docs/reference/rules.md"
        for label, mutate in (
            ("trailing space", lambda text: text.replace("## merge-guard", "## merge-guard ")),
            ("crlf", lambda text: text.replace("\n", "\r\n")),
            ("no final newline", lambda text: text.rstrip("\n")),
        ):
            with self.subTest(case=label):
                tree = self.fresh()
                page = tree / page_rel
                page.write_text(mutate(page.read_text(encoding="utf-8")), encoding="utf-8")
                result = _child(tree, "--check")
                self.assertEqual(result.returncode, 1, f"{label}: {result.stdout}")
                self.assertTrue(
                    any(line.startswith("drift: docs/reference/rules.md")
                        for line in result.stdout.splitlines()), result.stdout)

    def test_usage(self):
        result = _child(self.base, "--chekc")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stderr.strip(), "usage: gen_reference.py [--check]")

    def test_a_source_that_cannot_be_read(self):
        tree = self.fresh()
        (tree / "next/plugins/vsdd-factory/agents/verifier.md").write_text(
            "no frontmatter\n", encoding="utf-8")
        for args in ((), ("--check",)):
            result = _child(tree, *args)
            self.assertEqual(result.returncode, 2, result.stdout)
            self.assertIn("gen_reference: cannot read", result.stderr)
            self.assertIn("verifier.md", result.stderr)
            self.assertEqual(result.stdout, "")

    def test_a_target_that_is_no_regular_file(self):
        tree = self.fresh()
        target = tree / "next/docs/reference/cli.md"
        target.unlink()
        target.mkdir()
        result = _child(tree)
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("gen_reference: will not write", result.stderr)
        self.assertIn("not a regular file", result.stderr)
        self.assertEqual(result.stdout, "", "no page is written")

    def test_a_symlinked_target_is_refused(self):
        tree = self.fresh()
        target = tree / "next/docs/reference/cli.md"
        keeper = tree / "next/docs/reference/keepers.md"
        keeper.write_text("keep\n", encoding="utf-8")
        target.unlink()
        target.symlink_to(keeper)
        result = _child(tree)
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("gen_reference: will not write", result.stderr)

    def test_a_symlinked_reference_directory_is_refused(self):
        tree = self.fresh()
        elsewhere = tree / "next/elsewhere"
        elsewhere.mkdir()
        reference = tree / "next/docs/reference"
        shutil.move(str(reference), str(elsewhere / "reference"))
        reference.symlink_to(elsewhere / "reference")
        result = _child(tree)
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("gen_reference: will not write", result.stderr)


class TestErrorPaths(_Tree):
    """gc: the refusals of 5.1 and 5.3 beyond the frontmatter and the target
    guard (WR-docs-user-1-3): a source that is not UTF-8, a reference
    directory that cannot be made or filled, a temporary lost to a second
    writer; each exit 2 with nothing on standard output."""

    def test_a_source_that_is_not_utf8(self):
        tree = self.fresh()
        (tree / "next/plugins/vsdd-factory/agents/verifier.md").write_bytes(
            b"---\nname: verifier\ndescription: \xff\xfe bad\n---\n")
        for args in ((), ("--check",)):
            result = _child(tree, *args)
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("gen_reference: cannot read", result.stderr)
            self.assertIn("verifier.md", result.stderr)
            self.assertEqual(result.stdout, "", "no page is written")

    def test_a_workflow_that_is_not_utf8(self):
        # WR-docs-user-1-3: the reader of a workflow script refuses bytes
        # that are not UTF-8 as a cannot read, not a traceback.
        tree = self.fresh()
        (tree / "next/plugins/vsdd-factory/workflows/zz-bad.js").write_bytes(
            b"export const meta = {\n  name: 'zz-bad',\n"
            b"  description: '\xff\xfe bad',\n  phases: [],\n}\n")
        for args in ((), ("--check",)):
            result = _child(tree, *args)
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("gen_reference: cannot read", result.stderr)
            self.assertIn("zz-bad.js", result.stderr)
            self.assertEqual(result.stdout, "", "no page is written")

    def test_a_schema_that_is_not_utf8(self):
        # WR-docs-user-1-3: the schema read refuses bytes that are not UTF-8
        # as a cannot read, not a traceback. A decode failure is told as a
        # read failure, never as "not JSON": the two refusals are distinct.
        tree = self.fresh()
        (tree / "next/plugins/vsdd-factory/schemas/config.schema.json").write_bytes(
            b"\xff\xfe{\n")
        for args in ((), ("--check",)):
            result = _child(tree, *args)
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("gen_reference: cannot read", result.stderr)
            self.assertIn("config.schema.json", result.stderr)
            self.assertNotIn("not JSON", result.stderr,
                             "a decode failure is not a JSON failure")
            self.assertEqual(result.stdout, "", "no page is written")

    def test_a_dangling_symlink_reference_directory(self):
        tree = self.fresh()
        reference = tree / "next/docs/reference"
        shutil.rmtree(reference)
        reference.symlink_to(tree / "next/docs/nowhere")
        result = _child(tree)
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("gen_reference: will not write", result.stderr)
        self.assertEqual(result.stdout, "")

    @unittest.skipIf(os.geteuid() == 0, "root writes a mode-0555 directory")
    def test_a_reference_that_cannot_be_made(self):
        # WR-docs-user-1-3 (2): a reference directory that cannot be made is
        # a will not write, exit 2, not a traceback. The dangling symlink
        # above is refused before the mkdir; this state reaches it.
        tree = self.fresh()
        reference = tree / "next/docs/reference"
        shutil.rmtree(reference)
        docs = tree / "next/docs"
        mode = docs.stat().st_mode
        os.chmod(docs, 0o555)
        self.addCleanup(os.chmod, docs, mode)
        result = _child(tree)
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("gen_reference: will not write", result.stderr)
        self.assertEqual(result.stdout, "")

    @unittest.skipIf(os.geteuid() == 0, "root writes a mode-0555 directory")
    def test_a_read_only_reference_directory(self):
        tree = self.fresh()
        (tree / "next/docs/reference/cli.md").unlink()
        reference = tree / "next/docs/reference"
        mode = reference.stat().st_mode
        os.chmod(reference, 0o555)
        self.addCleanup(os.chmod, reference, mode)
        result = _child(tree)
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("gen_reference: will not write", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_a_tmp_lost_to_a_second_writer(self):
        # from the code, not reproduced: two writers at once can lose a .tmp;
        # the FileNotFoundError is a will-not-write, not a traceback
        tree = self.fresh()
        (tree / "next/docs/reference/rules.md").unlink()
        original = os.replace
        calls = []

        def stolen(src, dst):
            calls.append(dst)
            if len(calls) == 1:
                raise FileNotFoundError(f"lost: {src}")
            return original(src, dst)

        os.replace = stolen
        try:
            with self.assertRaises(GR.SourceError) as ctx:
                GR.write(tree / "next")
        finally:
            os.replace = original
        self.assertIn("will not write", str(ctx.exception))


class TestCheckAgreesWithWrite(_Tree):
    """gc: --check and write hold one idea of what stands at a page's place
    (WR-docs-user-1-9)."""

    def test_a_directory_named_like_a_page_is_stray(self):
        tree = self.fresh()
        page = tree / "next/docs/reference/cli.md"
        page.unlink()
        page.mkdir()
        result = _child(tree, "--check")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("stray: docs/reference/cli.md (not a regular file)", result.stdout)
        self.assertNotIn("missing: docs/reference/cli.md", result.stdout)

    def test_a_symlinked_page_with_right_bytes_is_stray(self):
        tree = self.fresh()
        text = (tree / "next/docs/reference/cli.md").read_text(encoding="utf-8")
        keeper = tree / "next/docs/reference/keeper.md"
        keeper.write_text(text, encoding="utf-8")
        (tree / "next/docs/reference/cli.md").unlink()
        (tree / "next/docs/reference/cli.md").symlink_to(keeper.name)
        result = _child(tree, "--check")
        self.assertEqual(result.returncode, 1, result.stderr)
        # the stray line names why: a symlink, not a regular file gone missing
        self.assertIn("stray: docs/reference/cli.md (a symlink)", result.stdout)
        stray = [line for line in result.stdout.splitlines()
                 if line.startswith("stray:")]
        self.assertIn("stray: docs/reference/keeper.md", stray)
        self.assertEqual([line for line in result.stdout.splitlines()
                          if line.startswith("missing:")], [])

    def test_a_symlinked_leftover_tmp_is_not_followed(self):
        # WR-docs-user-1-C1-3: nothing is deleted, so a symlinked leftover
        # temporary is refused, not unlinked and never written through.
        tree = self.fresh()
        reference = tree / "next/docs/reference"
        (reference / "rules.md").unlink()
        victim = reference / "victim.md"
        victim.write_text("do not touch\n", encoding="utf-8")
        tmp = reference / ".rules.tmp"
        tmp.symlink_to(victim)
        with self.assertRaises(GR.SourceError) as ctx:
            GR.write(tree / "next")
        self.assertIn("will not write", str(ctx.exception))
        self.assertIn("a symlink", str(ctx.exception))
        self.assertTrue(tmp.is_symlink(), "the symlinked leftover is kept")
        self.assertEqual(victim.read_text(encoding="utf-8"), "do not touch\n")
        # and --check says the same in its own words, a stray naming why
        complaints = GR.check(tree / "next")
        self.assertIn("stray: docs/reference/.rules.tmp (a symlink)", complaints)
        self.assertNotIn("run: uv run --no-sync python tools/gen_reference.py",
                         complaints, "no remedy is offered for a refusal")

    def test_check_and_write_agree_over_the_made_states(self):
        # WR-docs-user-1-9: one predicate decides the directory, a page and a
        # page's temporary for both, so --check exits 0 exactly when the
        # write exits 0, and no printed remedy then fails.
        reference_rel = "next/docs/reference"

        def baseline(tree: Path) -> None:
            pass

        def page_symlink(tree: Path) -> None:
            page = tree / f"{reference_rel}/cli.md"
            keeper = tree / f"{reference_rel}/keeper.md"
            keeper.write_text(page.read_text(encoding="utf-8"), encoding="utf-8")
            page.unlink()
            page.symlink_to(keeper)

        def page_directory(tree: Path) -> None:
            page = tree / f"{reference_rel}/cli.md"
            page.unlink()
            page.mkdir()

        def directory_symlink(tree: Path) -> None:
            reference = tree / reference_rel
            elsewhere = tree / "next/elsewhere"
            elsewhere.mkdir()
            shutil.move(str(reference), str(elsewhere / "reference"))
            reference.symlink_to(elsewhere / "reference")

        def dangling_symlink(tree: Path) -> None:
            reference = tree / reference_rel
            shutil.rmtree(reference)
            reference.symlink_to(tree / "next/docs/nowhere")

        def regular_file(tree: Path) -> None:
            reference = tree / reference_rel
            shutil.rmtree(reference)
            reference.write_text("a file, not a directory\n", encoding="utf-8")

        def tmp_symlink(tree: Path) -> None:
            reference = tree / reference_rel
            (reference / "rules.md").unlink()
            victim = reference / "victim.md"
            victim.write_text("do not touch\n", encoding="utf-8")
            (reference / ".rules.tmp").symlink_to(victim)

        remedy = "run: uv run --no-sync python tools/gen_reference.py"
        for state, build in (
            ("baseline", baseline),
            ("page symlink", page_symlink),
            ("page directory", page_directory),
            ("directory symlink", directory_symlink),
            ("dangling symlink", dangling_symlink),
            ("regular file", regular_file),
            ("tmp symlink", tmp_symlink),
        ):
            with self.subTest(state=state):
                tree = self.fresh()
                build(tree)
                complaints = GR.check(tree / "next")
                refused = False
                try:
                    GR.write(tree / "next")
                except GR.SourceError:
                    refused = True
                self.assertEqual(not complaints, not refused,
                                 f"--check and write disagree: {complaints}")
                # the remedy is printed exactly when a complaint stands that
                # a write would clear
                self.assertEqual(remedy in complaints, bool(complaints) and not refused,
                                 "the remedy is offered exactly when the write would run")

    def test_a_leftover_tmp_is_a_stray_the_write_clears(self):
        # a regular leftover temporary keeps the remedy: the next write
        # overwrites it (D5), and --check answers again after it
        tree = self.fresh()
        reference = tree / "next/docs/reference"
        (reference / "rules.md").unlink()
        (reference / ".rules.tmp").write_text("leftover\n", encoding="utf-8")
        complaints = GR.check(tree / "next")
        self.assertIn("stray: docs/reference/.rules.tmp", complaints)
        self.assertIn("run: uv run --no-sync python tools/gen_reference.py", complaints)
        self.assertEqual(GR.write(tree / "next"), ["rules"])
        self.assertEqual(GR.check(tree / "next"), [])


class TestThePathsTable(_Tree):
    """gc::paths: every row of the plan's 3.1, exit code and both streams."""

    def test_every_row_of_the_exit_table(self):
        # write, nothing differed
        result = _child(self.base)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "")
        # write, something differed
        tree = self.fresh()
        (tree / "next/docs/reference/rules.md").unlink()
        result = _child(tree)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "wrote docs/reference/rules\n")
        self.assertEqual(result.stderr, "")
        # --check, not current: drift, then the remedy, nothing on stderr
        tree = self.fresh()
        (tree / "next/docs/reference/rules.md").write_text("vandalised\n",
                                                           encoding="utf-8")
        result = _child(tree, "--check")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stderr, "")
        lines = result.stdout.strip().splitlines()
        self.assertEqual(lines[-1],
                         "run: uv run --no-sync python tools/gen_reference.py")
        self.assertIn("drift: docs/reference/rules.md line 1", lines)
        # --check, current
        result = _child(self.base, "--check")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "")
        # a source cannot be read
        tree = self.fresh()
        (tree / "next/plugins/vsdd-factory/skills/brief/SKILL.md").write_text(
            "broken frontmatter\n", encoding="utf-8")
        result = _child(tree)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertTrue(result.stderr.startswith("gen_reference: cannot read "),
                        result.stderr)
        # a target is no regular file
        tree = self.fresh()
        target = tree / "next/docs/reference/cli.md"
        target.unlink()
        target.mkdir()
        result = _child(tree)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertTrue(result.stderr.startswith("gen_reference: will not write "),
                        result.stderr)
        # usage
        result = _child(self.base, "--chekc")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "usage: gen_reference.py [--check]\n")


class TestKillPoint(_Tree):
    """gc::kill (5.2): a kill between pages leaves the earlier pages new, the
    later ones old, at most one .tmp; --check answers; the next write
    finishes it."""

    def test_a_kill_between_pages(self):
        tree = self.fresh()
        for page in ("rules", "cli", "configuration-keys"):
            (tree / f"next/docs/reference/{page}.md").unlink()
        original = os.replace
        calls = []

        def third_replace(src, dst):
            calls.append(dst)
            if len(calls) == 3:
                raise RuntimeError("killed between pages")
            return original(src, dst)

        os.replace = third_replace
        try:
            try:
                GR.write(tree / "next")
            except RuntimeError as exc:
                self.assertEqual(str(exc), "killed between pages")
            else:
                self.fail("the injected kill did not fire")
        finally:
            os.replace = original
        # agents, skills and workflows were current and untouched; rules and
        # cli were replaced; the third died between its tmp and its replace
        complaints = GR.check(tree / "next")
        self.assertTrue(any(line == "missing: docs/reference/configuration-keys.md"
                            for line in complaints), complaints)
        self.assertTrue(any(line == "stray: docs/reference/.configuration-keys.tmp"
                            for line in complaints), complaints)
        self.assertIn("run: uv run --no-sync python tools/gen_reference.py", complaints)
        written = GR.write(tree / "next")
        self.assertEqual(written, ["configuration-keys"])
        self.assertEqual(GR.check(tree / "next"), [], "the next write finishes it")


if __name__ == "__main__":
    unittest.main()
