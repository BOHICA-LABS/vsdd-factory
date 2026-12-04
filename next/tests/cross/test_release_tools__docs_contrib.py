"""The cross test of docs-contrib with release-tools (promise 6.4 of
wave-6/ORDER.md): RELEASING.md against `tools/release.py` and
`release.yml`, as release-tools 3.1 to 3.3 build them.

It skips, naming release-tools, until `tools/release.py` and
`.github/workflows/release.yml` stand on the tree; its first run is the
meeting of the two units. No test here starts a real release: the
first-release case runs `prepare` on a `git init` tree under the temporary
folder, with release-tools' own `claude` double of
`tests/doubles/claude_plugin/` as `--claude`, and touches no remote, no
tag, no push and no release page.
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

_LINT = NEXT / "tests" / "lint"
if str(_LINT) not in sys.path:
    sys.path.insert(0, str(_LINT))

_RELEASE = NEXT / "tools" / "release.py"
_RELEASE_YML = NEXT / ".github" / "workflows" / "release.yml"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


DL = _load("vsdd_docs_contrib_lint_xr", _LINT / "docs_contrib_lint.py")

_MESSAGES: list = []


def _require_release_tools() -> None:
    """Skip, naming the unit and the promise, until both files stand."""
    missing = [str(path.relative_to(NEXT)) for path in (_RELEASE, _RELEASE_YML) if not path.is_file()]
    if missing:
        raise unittest.SkipTest(
            "release-tools: " + " and ".join(missing) + " do not stand yet "
            "(wave-5 release-tools 3.1 to 3.3); xr first runs at the meeting"
        )


def _documents() -> dict:
    texts, problems = DL.read_documents(NEXT)
    assert problems == [], problems
    return texts


def _child(*argv: str, cwd: Path = NEXT) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-B", *argv],
        capture_output=True, text=True, cwd=str(cwd),
        stdin=subprocess.DEVNULL,
        env={**os.environ, "LC_ALL": "C", "PYTHONDONTWRITEBYTECODE": "1"},
    )


def _manifest_version() -> str:
    manifest = json.loads(
        (NEXT / "plugins" / "vsdd-factory" / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8")
    )
    return manifest["version"]


class TestReleaseToolsMeetsDocs(unittest.TestCase):
    """xr::prepare, notes, jobs, secrets, first_release (plan, section 7)."""

    def setUp(self):
        _require_release_tools()

    def test_prepare(self):
        result = _child(str(_RELEASE), "prepare")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("prepare", result.stdout + result.stderr, "the refusal names the verb")

    def test_notes(self):
        version = _manifest_version()
        texts = _documents()
        result = _child(str(_RELEASE), "notes", version)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        answer = json.loads(result.stdout)
        self.assertIsInstance(answer, dict, f"not one JSON object: {result.stdout!r}")
        self.assertIs(answer["ok"], True, answer)
        self.assertEqual(answer["version"], version, answer)
        self.assertEqual(
            answer["notes"].strip(),
            DL.section(texts["CHANGELOG.md"], version).strip(),
        )

    def test_notes_out_writes_the_section(self):
        """The release workflow's path (`tools/release.py notes "$VERSION"
        --out "$RUNNER_TEMP/notes.md"`): the section goes to the named file,
        and the tool writes nothing else into the tree it works on — the run
        happens on a copy that holds only CHANGELOG.md and the plugin
        manifest, and the copy's file listing afterwards is exactly the
        copied files; the five root documents' times are watched beside."""
        version = _manifest_version()
        texts = _documents()
        copied = ("CHANGELOG.md", "plugins/vsdd-factory/.claude-plugin/plugin.json")
        with tempfile.TemporaryDirectory(prefix="vsdd-xr-notes-out-") as holder:
            out = Path(holder) / "notes.md"
            root = Path(holder) / "repo"
            for relative in copied:
                source = NEXT / relative
                self.assertTrue(source.is_file(), relative)
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
            watched = {
                name: (NEXT / name).stat().st_mtime_ns
                for name in ("CHANGELOG.md", "CLAUDE.md", "CONTRIBUTING.md", "README.md", "RELEASING.md")
            }
            result = _child(str(_RELEASE), "notes", version, "--root", str(root), "--out", str(out), cwd=root)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            answer = json.loads(result.stdout)
            self.assertIs(answer["ok"], True, answer)
            self.assertEqual(
                out.read_text(encoding="utf-8"),
                DL.section(texts["CHANGELOG.md"], version).strip() + "\n",
            )
            listing = sorted(path.relative_to(root).as_posix() for path in root.rglob("*"))
            self.assertEqual(
                listing,
                sorted((*copied, "plugins", "plugins/vsdd-factory", "plugins/vsdd-factory/.claude-plugin")),
                "the tool wrote into the tree it worked on",
            )
            self.assertEqual(
                {name: (NEXT / name).stat().st_mtime_ns for name in watched},
                watched,
                "the tool rewrote a root document instead of the --out file",
            )

    def test_jobs(self):
        texts = _documents()
        jobs = DL.job_names(texts["RELEASING.md"])
        self.assertEqual(jobs, list(DL.RELEASE_JOBS))
        try:
            import yaml  # the lint suite's own reader of the workflow files
        except ImportError:  # pragma: no cover - yaml ships with the suite
            self.skipTest("pyyaml is absent, so release.yml cannot be read")
        doc = yaml.safe_load(_RELEASE_YML.read_text(encoding="utf-8"))
        defined = set(doc.get("jobs") or {})
        for job in jobs:
            self.assertIn(job, defined, f"{job} is no job of release.yml")
        triggers = doc.get("on") or (doc.get(True) if isinstance(doc.get(True), dict) else None)
        self.assertTrue(triggers, "release.yml names its triggers")
        branches = ((triggers.get("push") or {}).get("branches") or [])
        self.assertIn("main", branches, "release.yml runs on every push to main")
        self.assertIn("develop", branches, "release.yml runs on every push to develop")
        inputs = ((triggers.get("workflow_dispatch") or {}).get("inputs") or {})
        self.assertIn("skip_e2e", inputs, "skip_e2e is the manual run's input")

    def test_secrets(self):
        texts = _documents()
        self.assertEqual(
            DL.secret_problems(texts["RELEASING.md"], NEXT / ".github" / "workflows", both=True),
            [],
            "every secret the workflows read is listed with its hand command, and conversely",
        )

    def test_first_release(self):
        """P1: one bare `## 1.0.0`, `plugin.json` at 1.0.0, no tag: `prepared`,
        `files.changelog` `already`, the tested-through constant written.
        `git` runs as its own child under a bare configuration; the `--claude`
        double is release-tools' own, the executable `claude` of
        `tests/doubles/claude_plugin/`, whose `--version` prepare reads."""
        import re
        import tempfile

        co_relative = "plugins/vsdd-factory/py/vsdd/doctor/checks_origin.py"
        source_co = NEXT / co_relative
        self.assertTrue(source_co.is_file(), "CO (checks_origin.py) is absent from the tree")
        double = NEXT / "tests" / "doubles" / "claude_plugin" / "claude"
        self.assertTrue(double.is_file(), "release-tools' claude double is absent from the tree")
        probe = subprocess.run(
            [sys.executable, "-B", str(double), "--version"],
            capture_output=True, text=True, stdin=subprocess.DEVNULL,
            env={**os.environ, "LC_ALL": "C", "PYTHONDONTWRITEBYTECODE": "1"},
        )
        self.assertEqual(probe.returncode, 0, probe.stdout + probe.stderr)
        found = re.search(r"(\d+\.\d+\.\d+)", probe.stdout)
        self.assertIsNotNone(found, f"the double names no version: {probe.stdout!r}")
        tested_version = found.group(1)

        version = _manifest_version()
        if version != "1.0.0":
            self.skipTest(f"the manifest is at {version}; the case is the first release")
        with tempfile.TemporaryDirectory(prefix="vsdd-xr-first-release-") as holder:
            root = Path(holder) / "repo"
            root.mkdir()
            checked = subprocess.run(
                ["git", "init", "-q", str(root)],
                capture_output=True, text=True,
                env={**os.environ, "LC_ALL": "C", "GIT_CONFIG_GLOBAL": "/dev/null"},
            )
            self.assertEqual(checked.returncode, 0, checked.stderr)
            for relative in (
                "plugins/vsdd-factory/.claude-plugin/plugin.json",
                "CHANGELOG.md",
                co_relative,
            ):
                source = NEXT / relative
                self.assertTrue(source.is_file(), relative)
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
            result = _child(str(_RELEASE), "prepare", version, "--claude", str(double), "--root", str(root))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            try:
                answer = json.loads(result.stdout)
            except ValueError:
                answer = None
            self.assertIsInstance(answer, dict, f"prepare printed no JSON object: {result.stdout!r} {result.stderr!r}")
            self.assertEqual(answer.get("state"), "prepared", answer)
            self.assertEqual(
                (answer.get("files") or {}).get("changelog"),
                "already",
                "files.changelog is already, judged before R1",
            )
            rewritten = (root / co_relative).read_text(encoding="utf-8")
            self.assertIsNotNone(
                re.search(r'(?m)^TESTED_THROUGH = "%s"$' % re.escape(tested_version), rewritten),
                f"TESTED_THROUGH does not hold the double's version {tested_version}:\n{rewritten}",
            )


if __name__ == "__main__":
    unittest.main()
