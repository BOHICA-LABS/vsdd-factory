"""dx: the schedule recipe of ``docs/running-the-pipeline.md``, held to the
line the orchestrating session's real run used (wave-7 ORDER.md 9, leg
D-R1; RESOLUTIONS-docs R8; the docs-user-2 plan 3.6, 5.1, 7).

The wrapper of ``## On a schedule`` runs under ``sh``, with a stand-in
``claude`` first on ``PATH``; the stand-in records where the run happened,
with which arguments and which environment, and the test reads that record:
the run in the project; ``-p`` and the command; the eight allowed tools,
``Workflow`` among them; the ceiling variable at ``0``; the skip variable
unset, so session records are kept. The cron line and the launchd property
list both send the wrapper's output to a file, and both are run here the
way the scheduler runs them: the cron job under a bare ``/usr/bin:/bin``
``PATH`` with the block's own ``NAME=value`` lines laid over that
environment the way cron lays them — each value one word, whatever it
holds, never shell text built from the block — and the property list's
program arguments under the ``PATH`` of its ``EnvironmentVariables``. The
stand-in lives in the home's ``.local/bin``, outside both bare paths, so a
recipe that leaves the scheduler's ``PATH`` out fails here as it fails
under cron and launchd; and the home the stand-in lives under is a folder
whose name holds a space, as the project's folder is (E17), so the
recipe's ``PATH`` is exercised where word splitting would break it. The
stand-in prints a line on standard output and one on standard error, so
``dx::cron`` reads the run's answer from the project's output file, both
streams of two runs. ``plistlib`` reads the list. Nothing here starts a
session.

Every child is ``sh`` with a closed standard input, ``LC_ALL=C`` and a
``PATH`` this test builds. The project's path holds a space and a
non-ASCII letter, the test's own case (5.1). No bound in seconds is taken:
the stand-in exits by itself.
"""

from __future__ import annotations

import json
import os
import plistlib
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
PAGE = NEXT / "docs" / "running-the-pipeline.md"
SCHEMA = PLUGIN / "schemas" / "config.schema.json"

#: A suite that arrives without ``-B`` still leaves no bytecode in the
#: plugin's package (the lint tier's own rule).
sys.dont_write_bytecode = True

CEILING = "CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS"


def _skip_variable() -> str:
    """The plugin's ``SKIP_VARIABLE``: the one home of the name is the
    shipped module (plan section 4), read here, never spelled again."""
    package = str(PLUGIN / "py")
    if package not in sys.path:
        sys.path.insert(0, package)
    from vsdd.hooks import workflow_manifest as manifest

    return manifest.SKIP_VARIABLE


SKIP = _skip_variable()

#: The wrapper, word for word as R8's three lines: what a break of the
#: recipe's block has to disturb.
WRAPPER = (
    "#!/bin/sh",
    'cd "<project>" || exit 1',
    'CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 exec claude -p '
    '"/vsdd-factory:maintain" --allowedTools '
    '"Workflow Agent Bash Read Write Edit Glob Grep"',
)

WRAPPER_NAME = "vsdd-maintain.sh"
OUTPUT_NAME = "vsdd-maintain.out"
PLACEHOLDER = "<project>"
PATH_PLACEHOLDER = "<your PATH>"
SUBJECT = "my prøject"

#: The two lines a scheduled run speaks (the page: the wrapper's output is
#: the only place a scheduled run speaks). The stand-in prints both, so the
#: recipe's redirections are measured by what lands in the file.
STDOUT_LINE = "dx stand-in: the session's last words"
STDERR_LINE = "dx stand-in: the session's complaint"

_STANDIN_SOURCE = """\
#!/bin/sh
{
    printf 'cwd %s\\n' "$PWD"
    for a in "$@"; do
        printf 'arg %s\\n' "$a"
    done
    if [ -n "${@CEILING@+x}" ]; then
        printf 'ceiling %s\\n' "$@CEILING@"
    fi
    if [ -n "${@SKIP@+x}" ]; then
        printf 'skip %s\\n' "$@SKIP@"
    fi
} >> "$DX_RECORD"
printf '%s\\n' "@STDOUT@"
printf '%s\\n' "@STDERR@" >&2
"""

_STANDIN = (
    _STANDIN_SOURCE
    .replace("@CEILING@", CEILING)
    .replace("@SKIP@", SKIP)
    .replace("@STDOUT@", STDOUT_LINE)
    .replace("@STDERR@", STDERR_LINE)
)


def _section(text: str, title: str) -> str:
    body = text.split(f"## {title}\n", 1)
    assert len(body) == 2, f"no section ## {title}"
    body = body[1]
    following = re.search(r"(?m)^## ", body)
    if following:
        body = body[: following.start()]
    return body


def _fence(section: str, tag: str) -> str:
    """The first fenced block tagged `tag` under the section."""
    found = re.search(r"```%s\n(.*?)\n```" % tag, section, re.DOTALL)
    assert found is not None, f"no {tag} fence under the section: the recipe is unreadable"
    return found.group(1)


def _report_reader():
    package = str(PLUGIN / "py")
    if package not in sys.path:
        sys.path.insert(0, package)
    from vsdd.gates import gatelib

    return gatelib


class _Config:
    """The one method ``gatelib.report_relative`` reads."""

    def __init__(self, raw: str):
        self._raw = raw

    def command(self, _key: str) -> str:
        return self._raw


class RecipeTest(unittest.TestCase):
    """dx::recipe, ::plist, ::cron."""

    def setUp(self):
        self.holder = tempfile.TemporaryDirectory(prefix="dx-recipe-")
        self.addCleanup(self.holder.cleanup)
        self.tmp = Path(self.holder.name)
        # The home is a folder whose name holds a space, as the project's
        # folder is (E17): the recipe's PATH is exercised where a shell
        # word split would break it.
        self.home = self.tmp / "my høme"
        self.bin = self.home / ".local" / "bin"
        self.bin.mkdir(parents=True)
        standin = self.bin / "claude"
        standin.write_text(_STANDIN, encoding="utf-8")
        standin.chmod(0o755)
        self.project = self.tmp / SUBJECT
        self.project.mkdir()

    # -- the harness --------------------------------------------------------

    def _wrapper_path(self, wrapper: str) -> Path:
        """The wrapper saved in the project, as the page tells the person."""
        path = self.project / WRAPPER_NAME
        path.write_text(wrapper.replace(PLACEHOLDER, str(self.project)), encoding="utf-8")
        return path

    def _persons_path(self) -> str:
        """The PATH the test's stand-in sits on: a home-installed claude
        beside the system folders, the way the person's terminal PATH has
        one of its folders and not the other's."""
        return os.pathsep.join([str(self.bin), "/usr/bin", "/bin"])

    def _environment(self, record: Path, path: str | None = None,
                     home: str | None = None) -> dict:
        environment = {
            "PATH": self._persons_path() if path is None else path,
            "LC_ALL": "C",
            "DX_RECORD": str(record),
            "HOME": str(self.home) if home is None else home,
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        assert SKIP not in environment, "the test itself must not name the skip variable"
        return environment

    def _run(self, command: list, path: str | None = None) -> tuple[str, str]:
        record = self.tmp / "record.txt"
        if record.exists():
            record.unlink()
        done = subprocess.run(
            command,
            env=self._environment(record, path),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            cwd=self.tmp,  # outside the project: the wrapper cds itself
        )
        if not record.exists():
            self.fail(f"the stand-in was never reached; the child printed: {done.stdout}")
        return record.read_text(encoding="utf-8"), done.stdout

    def _assert_R8_record(self, record: str):
        """The things R8 lists, read from the stand-in's record."""
        lines = [line for line in record.splitlines() if line.strip()]
        cwd = [line[len("cwd "):] for line in lines if line.startswith("cwd ")]
        self.assertEqual(cwd, [str(self.project)], "the run happened in the project")
        args = [line[len("arg "):] for line in lines if line.startswith("arg ")]
        self.assertEqual(
            args,
            ["-p", "/vsdd-factory:maintain", "--allowedTools",
             "Workflow Agent Bash Read Write Edit Glob Grep"],
            "the command and the allowed tools, as R8's line holds them")
        self.assertIn("Workflow", " ".join(args), "the Workflow tool is allowed")
        ceilings = [line[len("ceiling "):] for line in lines if line.startswith("ceiling ")]
        self.assertEqual(ceilings, ["0"], "the ceiling variable is 0")
        skips = [line for line in lines if line.startswith("skip ")]
        self.assertEqual(skips, [], f"the skip variable {SKIP} is unset")

    # -- the wrappers -------------------------------------------------------

    def test_recipe(self):
        """dx::recipe: the fence is R8's wrapper, and it runs."""
        section = _section(PAGE.read_text(encoding="utf-8"), "On a schedule")
        wrapper = _fence(section, "sh")
        self.assertEqual(tuple(wrapper.splitlines()), WRAPPER,
                         "the wrapper is R8's three lines, word for word")
        record, _ = self._run(["/bin/sh", str(self._wrapper_path(wrapper))])
        self._assert_R8_record(record)

    def test_plist(self):
        """dx::plist: plistlib reads the list, and its program arguments run
        the wrapper under the PATH of its EnvironmentVariables — launchd
        gives the job no more than what the list carries."""
        section = _section(PAGE.read_text(encoding="utf-8"), "On a schedule")
        block = _fence(section, "xml")
        plist = plistlib.loads(block.encode("utf-8"))
        arguments = [str(item).replace(PLACEHOLDER, str(self.project))
                     for item in plist["ProgramArguments"]]
        self.assertEqual(arguments[0], "/bin/sh", "launchd starts the wrapper with sh")
        self.assertEqual(arguments[1], str(self.project / WRAPPER_NAME),
                         "the property list runs the wrapper saved in the project")
        for key in ("StandardOutPath", "StandardErrorPath"):
            self.assertEqual(plist[key].replace(PLACEHOLDER, str(self.project)),
                             str(self.project / OUTPUT_NAME),
                             f"{key} sends the answer to the file")
        self.assertIn("EnvironmentVariables", plist,
                      "the property list carries the job's environment: "
                      "launchd starts a user agent with a bare PATH")
        variables = plist["EnvironmentVariables"]
        self.assertIn("PATH", variables,
                      "the property list's environment carries the PATH")
        path = str(variables["PATH"])
        self.assertIn(PATH_PLACEHOLDER, path,
                      "the PATH is the person's to fill, as the cron block's line is")
        path = path.replace(PATH_PLACEHOLDER, self._persons_path())
        self._wrapper_path(_fence(section, "sh"))
        record, _ = self._run(arguments, path=path)
        self._assert_R8_record(record)

    def test_cron(self):
        """dx::cron: the cron line runs the wrapper as cron runs a job —
        under a bare PATH, with the block's own NAME=value lines laid over
        that environment the way cron lays them, each value one word,
        whatever it holds, never shell text built from the block — twice,
        and the project's output file holds both streams of both runs."""
        section = _section(PAGE.read_text(encoding="utf-8"), "On a schedule")
        assignments: list[tuple[str, str]] = []
        job = None
        for line in _fence(section, "text").strip().splitlines():
            head = re.match(r"([A-Za-z_][A-Za-z0-9_]*)=(.*)$", line)
            if head:
                assignments.append((head.group(1), head.group(2)))
            elif job is None:
                job = line
        self.assertIsNotNone(job, "the block holds no job line")
        fields = job.split(None, 5)
        self.assertEqual(fields[:5], ["0", "4", "*", "*", "*"],
                         "the line begins with cron's five time fields")
        command = fields[5]
        self.assertIn(WRAPPER_NAME, command, "the cron line runs the wrapper")
        names = [name for name, _value in assignments]
        self.assertIn("PATH", names,
                      "the block sets the job's PATH: cron starts a job with /usr/bin:/bin")
        command = command.replace(PLACEHOLDER, str(self.project))
        self._wrapper_path(_fence(section, "sh"))
        output = self.project / OUTPUT_NAME
        if output.exists():
            output.unlink()
        for _round in range(2):
            record = self.tmp / "record.txt"
            if record.exists():
                record.unlink()
            # cron starts the job under its bare PATH and lays the block's
            # NAME=value lines over that environment as given: each value
            # one word to cron, a folder of the person's PATH among them,
            # never shell text built from the block.
            environment = self._environment(record, path="/usr/bin:/bin",
                                            home=str(self.home))
            for name, value in assignments:
                environment[name] = (
                    value.replace(PATH_PLACEHOLDER, self._persons_path())
                    .replace(PLACEHOLDER, str(self.project)))
            done = subprocess.run(
                ["/bin/sh", "-c", command],
                env=environment,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                cwd=self.home,  # cron runs a job in the home directory
            )
            if not record.exists():
                self.fail(f"the stand-in was never reached; the job printed: {done.stdout}")
            self._assert_R8_record(record.read_text(encoding="utf-8"))
        self.assertTrue(output.exists(),
                        "the cron line sends the run's output to the project's file")
        spoken = output.read_text(encoding="utf-8")
        self.assertEqual(spoken.count(STDOUT_LINE), 2,
                         "both runs' last words reach the file")
        self.assertEqual(spoken.count(STDERR_LINE), 2,
                         "both runs' standard error reaches the file")

    def test_the_code_facts_stand(self):
        """The sentences of the section that are code facts (the notes of the
        recipe's run): the budget flag, the four command keys with their two
        forms each, the report-only state, and the two record-keeping
        facts — the keys read against the shipped configuration schema, the
        junit: form against the reader that takes it."""
        section = _section(PAGE.read_text(encoding="utf-8"), "On a schedule")
        flat = " ".join(section.split())
        for fact in (
            "--max-budget-usd",
            "report-only",
            "writes no fix story",
            CEILING,
            SKIP,
            "--no-session-persistence",
        ):
            self.assertIn(fact, section, f"the recipe names {fact}")
        # The keys and their forms, as adjacent spans, in the sentence's own
        # order: the wrong form beside the wrong key is the mistake the
        # rehearsal's session made (ORCH-307 (d)).
        self.assertIn("`commands.test` and `commands.lint` take a command", flat)
        self.assertIn("`commands.test_report` takes `junit:`", flat)
        self.assertIn("`commands.lint_report` takes `sarif:`", flat)
        # The four keys are the schema's: the page's keys are the schema's
        # commands properties, read here.
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        properties = schema["properties"]["commands"]["properties"]
        for key in ("test", "lint", "test_report", "lint_report"):
            self.assertIn(key, properties, f"commands.{key} is a schema key")
        # The junit: form is what the report reader takes: a junit: value is
        # read as a path, a sarif: value is no test report to it.
        gatelib = _report_reader()
        self.assertEqual(gatelib.report_relative(_Config("junit:reports/junit.xml")),
                         "reports/junit.xml",
                         "the reader takes a junit: value as the report path")
        self.assertEqual(gatelib.report_relative(_Config("sarif:reports/scan.sarif")),
                         "",
                         "the test-report reader takes no sarif: value")

    def test_report_only_sentence_matches_the_tree(self):
        """The report-only sentence says what the tree does, no more: the
        stale green-gate wording is gone (since ORCH-305 a run with no
        commands configured writes no fix story, so no gate stalls one);
        and should the section promise that the run's last words name the
        lines to add, the shipped maintain workflow reads the frame's
        ``report_only_lines`` — the promise is tied to the code that must
        carry it (fix-upkeep-riders-C1-4)."""
        section = _section(PAGE.read_text(encoding="utf-8"), "On a schedule")
        flat = " ".join(section.split())
        self.assertNotIn("the gate cannot measure", flat,
                         "the stale green-gate wording is back: with the "
                         "commands unset the run is report-only, it writes "
                         "no fix story for a gate to stall")
        self.assertIn("report-only", flat)
        self.assertIn("writes no fix story", flat)
        if "last words name the lines" not in flat:
            return
        source = (PLUGIN / "workflows" / "maintain.js").read_text(encoding="utf-8")
        self.assertTrue(
            "report_only_lines" in source or "report_only_reason" in source,
            "the section promises the lines in the run's last words, but the "
            "shipped maintain workflow reads neither report_only_lines nor "
            "report_only_reason (fix-upkeep-riders-C1-4)")


if __name__ == "__main__":
    unittest.main()
