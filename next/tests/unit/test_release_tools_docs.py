"""The migration page held to the code (plan release-tools.md 2, MG; dc).
`docs/migrating-from-rc.md` is written for a person on a release candidate
elsewhere; its fenced `vsdd` lines, run in order on the importer's legacy
layout, end `ready`, and its update line is the tool's UPDATE_ARGV, one
home."""

from __future__ import annotations

import importlib.util
import re
from io import StringIO
from pathlib import Path

from tests.unit.importer_layouts import legacy_project, run_import

NEXT = Path(__file__).resolve().parents[2]
MG = NEXT / "docs" / "migrating-from-rc.md"

_cu_spec = importlib.util.spec_from_file_location("vsdd_cutover_dc", NEXT / "tools" / "cutover.py")
CU = importlib.util.module_from_spec(_cu_spec)
assert _cu_spec is not None and _cu_spec.loader is not None
_cu_spec.loader.exec_module(CU)


def _fenced(lines_predicate) -> list[str]:
    """The fenced shell lines of the page that pass the predicate, in order."""
    found = []
    for block in re.findall(r"```sh\n(.*?)```", MG.read_text(encoding="utf-8"), re.S):
        for line in block.strip().splitlines():
            line = line.strip()
            if line and lines_predicate(line):
                found.append(line)
    return found


def test_the_update_line_is_the_tool_s():
    # The one update line of the page is the argv the tool runs (co::apply).
    update = next(
        line for line in _fenced(lambda line: line.startswith("claude "))
        if "update" in line
    )
    assert update == "claude plugin update " + CU.NAME + " --scope project"
    assert update.split()[1:] == list(CU.UPDATE_ARGV)


def test_the_leaving_line_uninstalls():
    leaving = [line for line in _fenced(lambda line: line.startswith("claude ")) if "uninstall" in line]
    assert leaving == ["claude plugin uninstall " + CU.NAME + " --scope project"]
    assert leaving[0].split()[1:] == list(CU.UNINSTALL_ARGV)


def test_the_fenced_vsdd_lines_end_ready(tmp_path):
    # MG's fenced `vsdd` lines for a project with state, run in order on the
    # legacy layout, end ready: the dry run, then the import the person
    # types. `vsdd init` is fenced for the project that has no state.
    lines = _fenced(lambda line: line.startswith("vsdd "))
    assert lines == ["vsdd import --dry-run", "vsdd import", "vsdd init"], lines
    project = legacy_project(tmp_path)
    for line in lines[:2]:
        words = line.split()[2:]  # "vsdd import ..." less the two words run_import adds
        code, report = run_import(project, *words)
        assert code == 0, report
    from vsdd.state import mount

    assert mount.detect(project) == "ready"


def test_the_init_line_initialises_a_bare_project(tmp_path):
    # WR-release-tools-22: the page's `vsdd init` line, run as typed through
    # the dispatcher on a bare scratch repository -- a fresh clone with no
    # state at all -- initialises it.
    import subprocess

    from vsdd.cli import dispatch
    from vsdd.state import mount

    bare = tmp_path / "fresh-clone"
    bare.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=str(bare), check=True,
                   capture_output=True)
    subprocess.run(["git", "config", "user.email", "migration@example.test"],
                   cwd=str(bare), check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Migration Test"],
                   cwd=str(bare), check=True, capture_output=True)
    (bare / "README.md").write_text("# a fresh clone\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=str(bare), check=True, capture_output=True)
    subprocess.run(["git", "commit", "-qm", "a fresh clone"], cwd=str(bare),
                   check=True, capture_output=True)
    assert mount.detect(bare) == "none"

    line = _fenced(lambda line: line.startswith("vsdd init"))
    assert line == ["vsdd init"], line
    out, err = StringIO(), StringIO()
    code = dispatch.main(
        ["-C", str(bare), "init"], stdout=out, stderr=err,
        environ={"HOME": str(tmp_path)},
    )
    assert code == 0, err.getvalue() or out.getvalue()
    assert mount.detect(bare) == "ready", "the bare project is initialised"


def test_the_page_names_the_once_seen_and_the_leaving():
    text = MG.read_text(encoding="utf-8")
    assert "settings.local.json" in text
    assert "agent" in text and "vsdd-factory" in text, "the two settings, by name"
    assert "/vsdd-factory:setup" in text
    assert "vsdd init" in text, "initialising where there is no state"
    assert "API keys" in text or "api keys" in text.lower(), "the once-seen prompts"
    assert "approval" in text.lower()
