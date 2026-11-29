"""The baseline tests' project builder (the widen plan's ``U/baseline_project.py``):
a real repository, its fake suite and fake lint, and the one ingest run. The
records are made only through ``BL.create``, ``BL.take`` in a real job and
``runs.run_open`` — never hand-written.

The fake suite reads ``suite.json`` (committed) and writes the JUnit report;
the fake lint reads ``findings.json`` and writes the SARIF the configured
report key names. A commit that changes ``suite.json`` changes what fails,
so the comparison is exercised by ordinary commits.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from . import _repo
from ._repo import set_keys

FAKE_SUITE = '''"""The fake suite: build/junit.xml from suite.json."""
import json
import sys
from pathlib import Path

spec = json.loads(Path("suite.json").read_text(encoding="utf-8"))

flake = spec.get("flake", "")
failed_once = False
if flake:
    root = Path.cwd()
    while root.parent != root and not (root / ".factory" / "factory.toml").is_file():
        root = root.parent
    marker = root / ".factory" / "local" / "tmp" / f".flaked-{flake}"
    failed_once = marker.exists()
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text("seen")

vanish = spec.get("vanish", "")
if vanish:
    root = Path.cwd()
    while root.parent != root and not (root / ".factory" / "factory.toml").is_file():
        root = root.parent
    marker = root / ".factory" / "local" / "tmp" / f".vanished-{vanish}"
    if marker.exists():
        sys.exit(1)  # the second run writes no report at all
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text("seen")

lines = ['<testsuite name="suite">']
for case in spec["cases"]:
    outcome = case["outcome"]
    if flake and case["name"] == flake:
        outcome = "pass" if failed_once else "fail"  # the flake fails once
    attrs = f"classname='{case['classname']}' name='{case['name']}'"
    if outcome == "pass":
        lines.append(f"<testcase {attrs}/>")
    elif outcome == "fail":
        lines.append(f"<testcase {attrs}><failure message='asserted'/></testcase>")
    elif outcome == "error":
        lines.append(f"<testcase {attrs}><error type='{case.get('etype', 'KeyError')}'/></testcase>")
    else:
        lines.append(f"<testcase {attrs}><skipped/></testcase>")
lines.append("</testsuite>")
out = Path("build")
out.mkdir(parents=True, exist_ok=True)
(out / "junit.xml").write_text("\\n".join(lines), encoding="utf-8")
sys.exit(int(spec.get("exit", 1 if any(c["outcome"] != "pass" for c in spec["cases"]) else 0)))
'''

FAKE_LINT = '''"""The fake lint: the SARIF report from findings.json."""
import json
import sys
from pathlib import Path

findings = json.loads(Path("findings.json").read_text(encoding="utf-8"))
runs = [
    {
        "tool": {"driver": {"name": tool}},
        "results": [
            {
                "ruleId": one["rule"],
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {"uri": one["path"]},
                            "region": {"startLine": one["line"]},
                        }
                    }
                ],
            }
            for one in rows
        ],
    }
    for tool, rows in findings.items()
    if isinstance(rows, list)
]
report = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("build/lint.sarif")
report.parent.mkdir(parents=True, exist_ok=True)
report.write_text(json.dumps({"runs": runs}), encoding="utf-8")
sys.exit(int(findings.get("exit", 0)))
'''

#: Every test passing; the suite's exit code is 0.
QUIET = {"cases": [{"classname": "tests.mod", "name": "test_one", "outcome": "pass"}],
         "exit": 0}

#: A failing test on an assertion.
FAILED_A = {"cases": [{"classname": "tests.mod", "name": "test_one", "outcome": "pass"},
                      {"classname": "tests.mod", "name": "test_a", "outcome": "fail"}],
            "exit": 1}

NO_LINT_FINDINGS = {}


def make(tmp_path, *, name: str = "proj", suite=None, findings=None) -> Path:
    """The project: real init, the fake tools committed, commands configured,
    the source and its reports at the integration head."""
    root = _repo.make_project(Path(tmp_path) / name)
    tree = root
    tools = tree / "tools"
    tools.mkdir(exist_ok=True)
    (tools / "fake_suite.py").write_text(FAKE_SUITE, encoding="utf-8")
    (tools / "fake_lint.py").write_text(FAKE_LINT, encoding="utf-8")
    _write_suite(tree, suite if suite is not None else dict(QUIET))
    _write_findings(tree, findings if findings is not None else dict(NO_LINT_FINDINGS))
    (tree / "src").mkdir(exist_ok=True)
    (tree / "src" / "mod.py").write_text("value = 1\n", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "the fake tools and sources")
    set_keys(
        root,
        "commands",
        test=f"{sys.executable} tools/fake_suite.py",
        test_report="junit:build/junit.xml",
        lint=f"{sys.executable} tools/fake_lint.py",
        lint_report="sarif:build/lint.sarif",
        build="",
        format_check="",
        ui_check="",
        docs_check="",
    )
    set_keys(root, "paths", source=["src/**"], tests=["tests/**"])
    return root


def make_ingest_run(root, *, session: str = "baseline-session") -> str:
    """One live ``ingest`` run over the standing cycle."""
    from vsdd.state.runs import run_open

    record = run_open(root, workflow="ingest", cycle="_standing", session=session)
    return record["id"]


def _write_suite(tree: Path, spec: dict) -> None:
    (tree / "suite.json").write_text(json.dumps(spec), encoding="utf-8")


def _write_findings(tree: Path, findings: dict) -> None:
    (tree / "findings.json").write_text(json.dumps(findings), encoding="utf-8")


def commit_suite(root, spec: dict, message: str) -> str:
    """Commit a new suite result on the integration branch; returns the head."""
    _write_suite(root, spec)
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", message)
    return _git(root, "rev-parse", "HEAD").strip()


def commit_findings(root, findings: dict, message: str) -> str:
    _write_findings(root, findings)
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", message)
    return _git(root, "rev-parse", "HEAD").strip()


def set_scan(root, *, command: str = "", report: str = "") -> None:
    """Point ``scan`` (or silence it) without touching the other keys."""
    set_keys(root, "commands", scan=command, scan_report=report)


def head_of(root) -> str:
    return _git(root, "rev-parse", "HEAD").strip()


def job_context(root, key: str = "test-key", commit: str = "", log_name: str = "job.log"):
    """A real :class:`JobContext` for a direct ``BL.take`` call."""
    import time

    from vsdd.config import load
    from vsdd.gates.jobs import JobContext

    config = load(Path(root) / ".factory" / "factory.toml")
    log = Path(root) / ".factory" / "local" / "tmp" / log_name
    log.parent.mkdir(parents=True, exist_ok=True)
    return JobContext(
        root=Path(root),
        key=key,
        args={"commit": commit},
        config=config,
        log=log,
        deadline=time.monotonic() + 120.0,
        guard={},
    )


def git_error(root, *args: str) -> str:
    return _git(root, *args)


def _git(tree: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=tree, capture_output=True, text=True)
    if done.returncode != 0:
        raise AssertionError(f"git {args} failed: {done.stderr}")
    return done.stdout
