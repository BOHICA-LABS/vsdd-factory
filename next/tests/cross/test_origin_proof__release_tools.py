"""The cross test of `origin-proof` providing to `release-tools` (wave-5
ORDER.md 6.1, row 2): the runner's `tested` command over a tree as the
download leaves it, the remedy through `prepare`, the shape of the called
`e2e.yml`, and the one home of the TESTED_THROUGH form's pattern.

It skips, naming the unit and its plan's 3.4, until
``tests/e2e/origin/run.py`` stands; its first run is owed at the meeting.
The runner's verdict is read through the origin driver's module, whose
``TESTED_THROUGH`` a test patches with ``monkeypatch.setattr`` — never a
rewrite of the real file (WR-release-tools-14)."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
ORIGIN_RUN = NEXT / "tests" / "e2e" / "origin" / "run.py"
ORIGIN_DRIVER = NEXT / "tests" / "e2e" / "origin_driver.py"
CO = NEXT / "plugins" / "vsdd-factory" / "py" / "vsdd" / "doctor" / "checks_origin.py"
LW = NEXT / "tests" / "lint" / "test_origin_proof_workflow.py"

pytestmark = pytest.mark.skipif(
    not (ORIGIN_RUN.is_file() and ORIGIN_DRIVER.is_file() and LW.is_file()),
    reason=(
        "origin-proof: tests/e2e/origin/run.py (origin-proof.md 3.4) and its lint "
        "(T/lint/test_origin_proof_workflow.py) are not built; this cross test first "
        "runs when origin-proof is on the tree"
    ),
)

_tool_spec = importlib.util.spec_from_file_location(
    "vsdd_release_tool_xo", NEXT / "tools" / "release.py"
)
RL = importlib.util.module_from_spec(_tool_spec)
assert _tool_spec is not None and _tool_spec.loader is not None
_tool_spec.loader.exec_module(RL)


def _constant() -> str:
    """The value the real CO carries, read from its text; never pinned."""
    code = CO.read_text(encoding="utf-8")
    found = re.search(r'(?m)^TESTED_THROUGH = "([^"]*)"$', code)
    assert found, "checks_origin.py holds no TESTED_THROUGH line"
    return found.group(1)


def _patch_constant(monkeypatch, runner, value: str) -> None:
    """The constant patched on the objects the runner reads it from (OPL
    3.4): the runner's own name, when it imported the value, and the loaded
    module of the package it holds -- never a fresh load of the file by
    path, whose module object the runner does not read
    (WR-release-tools-14). The anchoring fails loudly when the runner binds
    the constant nowhere: the meeting adjusts it to the runner's shape."""
    anchored = False
    if hasattr(runner, "TESTED_THROUGH"):
        monkeypatch.setattr(runner, "TESTED_THROUGH", value, raising=False)
        anchored = True
    loaded = [
        module for name, module in list(sys.modules.items())
        if name.rpartition(".")[2] == "checks_origin" and hasattr(module, "TESTED_THROUGH")
    ]
    if len(loaded) == 1:
        monkeypatch.setattr(loaded[0], "TESTED_THROUGH", value, raising=False)
        anchored = True
    assert anchored, (
        "the runner binds TESTED_THROUGH nowhere this test can patch: align "
        "the anchoring with OPL 3.4 at the meeting (WR-release-tools-14)"
    )


def _load_runner():
    spec = importlib.util.spec_from_file_location("vsdd_origin_run_xo", ORIGIN_RUN)
    runner = importlib.util.module_from_spec(spec)
    assert spec is not None and spec.loader is not None
    spec.loader.exec_module(runner)
    return runner


def _load_lw():
    spec = importlib.util.spec_from_file_location("vsdd_lw_xo", LW)
    module = importlib.util.module_from_spec(spec)
    assert spec is not None and spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _without_claude(tmp_path: Path) -> dict:
    """An environment whose PATH holds no `claude` (WR-release-tools-14):
    the runner starts nothing, and a real binary on the person's PATH must
    not be able to answer in its stead."""
    empty = tmp_path / "no-claude"
    empty.mkdir()
    environ = dict(os.environ)
    environ["PATH"] = str(empty)
    return environ


def _tested_step_argv() -> list[str]:
    """The words of `release.yml`'s `tested` step after `python` — the
    runner's own invocation, the interpreter's business cut away
    (WR-release-tools-14)."""
    import yaml

    doc = yaml.safe_load((NEXT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8"))
    if True in doc and "on" not in doc:
        doc["on"] = doc.pop(True)
    for step in doc["jobs"]["tested"]["steps"]:
        run = str(step.get("run", ""))
        if "tests/e2e/origin/run.py tested" in run:
            words = run.strip().split()
            return words[words.index("python") + 1:]
    raise AssertionError("release.yml's tested job runs no tested step")


def test_tested(tmp_path, monkeypatch):
    """RP 2.1: RY's `tested` line over a tree as the download leaves it —
    `W.probe_tree` for the probe's leg, `build_scripted_run` for the story
    leg — with no `claude` on PATH: exit 2 while the constant is empty, else
    what the comparison gives."""
    from tests.unit.e2e_scripted import build_scripted_run

    from tests.unit import origin_proof_world as world  # noqa: F401  (origin-proof's)

    art = tmp_path / "e2e-artifacts"
    story_dir = art / "e2e-story-plain"
    story_dir.mkdir(parents=True)
    build_scripted_run(story_dir / "plain-1")
    story_version = json.loads((story_dir / "plain-1" / "run.json").read_text())["claude_version"]

    probe_dir = art / "e2e-origin-shipped-ubuntu-latest"
    world.probe_tree(probe_dir, version=story_version)

    argv = [word.replace("e2e-artifacts", str(art)) for word in _tested_step_argv()]
    done = subprocess.run(
        [sys.executable, "-B", *argv], cwd=str(NEXT), capture_output=True,
        text=True, env=_without_claude(tmp_path),
    )
    constant = _constant()
    if not constant:
        assert done.returncode == 2, done.stdout + done.stderr
    else:
        assert done.returncode in (0, 1), done.stdout + done.stderr

    # The runner's own main, the constant patched on the module object the
    # runner itself reads -- the real file is never rewritten, and the
    # comparison holds by the patch, so removing it at the meeting makes the
    # test fail at exit 2 (the empty constant) -- WR-release-tools-14.
    runner = _load_runner()
    _patch_constant(monkeypatch, runner, story_version)
    assert runner.main(["tested", "--artifacts", str(art)]) == 0
    # One run.json changed in a copy of the artifact tree: 1.
    changed_copy = art / "e2e-story-changed"
    shutil_copytree(art, changed_copy)
    changed = json.loads((changed_copy / "e2e-story-plain" / "plain-1" / "run.json").read_text())
    changed["claude_version"] = "8.8.8"
    (changed_copy / "e2e-story-plain" / "plain-1" / "run.json").write_text(
        json.dumps(changed, indent=2)
    )
    assert runner.main(["tested", "--artifacts", str(changed_copy)]) == 1


def shutil_copytree(source: Path, dest: Path) -> None:
    import shutil

    shutil.copytree(source, dest, symlinks=True,
                    ignore=shutil.ignore_patterns(".venv", "__pycache__", "*.pyc", ".git"))


def test_remedy(tmp_path, monkeypatch):
    """The remedy of the exit-1 path, run as the message's first remedy says:
    `prepare` again, with a double that prints the found version, rewrites the
    line; the value read back with RL.TESTED_RE and patched into CO gives 0.
    The tool runs on a laid-out git repository (plan 8's command), with an
    entry under `## [Unreleased]` (WR-release-tools-14)."""
    from tests.unit.e2e_scripted import build_scripted_run
    from tests.tree import copy_tree

    art = tmp_path / "e2e-artifacts"
    story_dir = art / "e2e-story-plain"
    story_dir.mkdir(parents=True)
    build_scripted_run(story_dir / "plain-1")
    story_version = json.loads((story_dir / "plain-1" / "run.json").read_text())["claude_version"]

    root = copy_tree(tmp_path / "repo")
    changelog = root / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8")
    if "## [Unreleased]" in text:
        changelog.write_text(
            text.replace("## [Unreleased]", "## [Unreleased]\n- fixed the widget", 1),
            encoding="utf-8",
        )
    else:
        head, _, rest = text.partition("\n## ")
        changelog.write_text(
            head + "\n\n## [Unreleased]\n- fixed the widget\n\n## " + rest, encoding="utf-8"
        )

    double = root / "bin" / "claude"
    double.parent.mkdir(parents=True, exist_ok=True)
    double.write_text(f"#!/bin/sh\nprintf '%s (Claude Code)\\n' '{story_version}'\n", encoding="utf-8")
    double.chmod(0o755)

    result = RL.prepare(root, "1.0.1", claude=str(double))
    assert result["ok"] is True, result["problems"]
    assert result["files"]["tested_through"] == "written"
    # The remedy tested through the tool: the value read back with
    # RL.TESTED_RE from the laid-out root's checks_origin.py -- what prepare
    # wrote -- is the double's version, and the runner answers 0 with it
    # (WR-release-tools-14).
    origin_text = (root / RL.ORIGIN_REL).read_text(encoding="utf-8")
    written = RL.TESTED_RE.search(origin_text)
    assert written and written.group(1) == story_version, (
        f"prepare wrote {written.group(1) if written else 'nothing'!r}, "
        f"the double prints {story_version}"
    )
    runner = _load_runner()
    _patch_constant(monkeypatch, runner, written.group(1))
    assert runner.main(["tested", "--artifacts", str(art)]) == 0


def test_shape():
    """RP 2.2: e2e.yml as called — no input, the one secret; a release runs
    `story` and `origin`, not `conformance`; every artifact a job uploads is
    named e2e-*, every upload guarded to run also on failure
    (WR-release-tools-14)."""
    import yaml

    doc = yaml.safe_load((NEXT / ".github" / "workflows" / "e2e.yml").read_text(encoding="utf-8"))
    if True in doc and "on" not in doc:
        doc["on"] = doc.pop(True)
    call = doc["on"]["workflow_call"]
    assert not call.get("inputs"), "the called workflow takes no input"
    secrets = call.get("secrets") or {}
    assert set(secrets) == {"ANTHROPIC_API_KEY"}
    text = (NEXT / ".github" / "workflows" / "e2e.yml").read_text(encoding="utf-8")
    assert re.search(r"(?m)^  origin:", text), "the ten origin jobs are e2e.yml's"
    assert re.search(r"(?m)^  conformance:", text)
    clause = "contains(github.workflow_ref, '/.github/workflows/release.yml@')"
    assert clause in text, "conformance leaves a called release out"
    # Every upload step of every job: its artifact is named e2e-*, and it
    # carries `if: always()` so a failed leg still hands its records over.
    checked = 0
    uploads = []
    for name, entry in doc["jobs"].items():
        for step in entry.get("steps") or []:
            if not isinstance(step, dict):
                continue
            uses = str(step.get("uses", ""))
            if "upload-artifact" in uses:
                checked += 1
                assert step.get("if") == "always()", (name, step.get("name"))
                artifact = (step.get("with") or {}).get("name", "")
                assert artifact.startswith("e2e-"), (name, artifact)
                uploads.append(str(artifact))
    assert checked, "e2e.yml uploads no artifacts: the walk is broken"
    # The uploads' names are read from the parsed document the walk judged
    # (ORCH-379: the text's own regex stopped at the first space of a
    # matrix name and could not hold the count against the walk's). The
    # rule the test states is not weakened: every upload is named e2e-*.
    assert uploads, "every artifact a release runs under is named e2e-*"
    assert all(one.startswith("e2e-") for one in uploads)
    assert len(uploads) == checked, (uploads, checked)


def test_line():
    """RP 2.5: one home of the form — the lint's LINE is RL.TESTED_RE's
    pattern, and no test file pins the constant's value."""
    lw = _load_lw()
    assert lw.LINE == RL.TESTED_RE.pattern
    constant = _constant()
    if not constant:
        return
    offenders = []
    for path in (NEXT / "tests").rglob("*"):
        if path.suffix not in (".py", ".mjs") or not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        if f'TESTED_THROUGH = "{constant}"' in text and "checks_origin" not in path.name:
            offenders.append(path)
    assert offenders == [], offenders
