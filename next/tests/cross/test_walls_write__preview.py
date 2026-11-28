"""Cross test: ``write-scopes`` versus the preview's screens (promise P14).

Runs when ``preview`` is stacked above ``walls-write``: the main session's
Write of a screen file into the preview's session directory — a path in
region ``tmp`` — passes for every caller, and the same Write outside the
temporary directory is blocked with ``write-scopes/outside_project``. The
screen directory comes from the preview app's own code (its
``lib/paths.mjs``), not from a copy of the computation.

The node child that computes the paths gets a ``HOME`` outside every
temporary root, so the plan's break — a ``tempRoot`` computed from
``HOME`` — moves the screen directory out of the class ``tmp`` and the
hook blocks: the test can fail on it.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from tests.hooks import runner_helpers as helpers

APP = helpers.PLUGIN / "skills" / "preview" / "app"

OUTSIDE_TARGET = Path("/opt/vsdd-preview-probe/a.html")
# A HOME outside every temporary root: not the process's temp directory
# and not the TMPDIR below. It need not exist.
FOREIGN_HOME = Path("/opt/vsdd-preview-cross-home")


def _paths_via_app(project: Path, tmpdir: Path) -> dict:
    """The session paths the preview app computes for ``project`` under
    ``tmpdir`` — the unit's real entry point, run through node."""
    node = shutil.which("node")
    assert node is not None, "the preview's paths need node to compute"
    script = (
        "import { sessionDir, contentDir } from "
        + json.dumps(str(APP / "lib" / "paths.mjs"))
        + ";\n"
        + "const session = sessionDir(process.argv[1]);\n"
        + "console.log(JSON.stringify({ session_dir: session, screen_dir: contentDir(session) }));\n"
    )
    environment = dict(os.environ)
    environment["TMPDIR"] = str(tmpdir)
    environment["HOME"] = str(FOREIGN_HOME)
    proc = subprocess.run(
        [node, "-e", script, str(project)],
        env=environment,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def _write_payload(project: Path, file_path: Path) -> dict:
    return {
        "hook_event_name": "PreToolUse",
        "tool_name": "Write",
        "session_id": "sess_preview_cross",
        "cwd": str(project),
        "permission_mode": "default",
        "tool_input": {"file_path": str(file_path), "content": "<h2>screen</h2>"},
    }


def test_write_allowed(tmp_path: Path):
    """P14, test 29: a screen write in tmp passes for the main session
    under the same temporary root the hook runner's classifier uses; the
    same write outside the temporary directory is blocked."""
    project = helpers.make_project(tmp_path)
    # The hook runner reads its temp directory in process (gettempdir is
    # cached; the TMPDIR of `env` below does not move it), so the node
    # child's TMPDIR must sit under that very root for a screen to be
    # class `tmp`.
    tmpdir = Path(tempfile.gettempdir()).resolve() / f"vsdd-preview-cross-{os.getpid()}"
    shutil.rmtree(tmpdir, ignore_errors=True)
    tmpdir.mkdir(parents=True)
    events_dir = tmp_path / "hook-events"
    events_dir.mkdir(exist_ok=True)
    try:
        paths = _paths_via_app(project, tmpdir)
        screen_dir = Path(paths["screen_dir"])
        # The reality the promise rests on, before any hook runs: the
        # screen directory the app computes lies under the runner's own
        # temporary root — under the TMPDIR, not under HOME.
        assert screen_dir.is_relative_to(tmpdir), screen_dir
        assert not screen_dir.is_relative_to(FOREIGN_HOME), screen_dir
        # The runner needs its factory context (STACK-preview-1): without
        # VSDD_FACTORY_ROOT the call is made outside any factory project
        # and the runner answers 0 for everything — the rule is never
        # measured. VSDD_EVENTS_DIR is the runner's own events sink.
        env = {
            "TMPDIR": str(tmpdir),
            "HOME": str(FOREIGN_HOME),
            "VSDD_FACTORY_ROOT": str(project),
            "VSDD_EVENTS_DIR": str(events_dir),
        }

        code, out, err = helpers.run_hook(
            _write_payload(project, screen_dir / "a.html"),
            "gate",
            env=env,
        )
        assert code == 0, f"a write into the session's screen dir must pass: {out + err}"

        code, out, err = helpers.run_hook(
            _write_payload(project, OUTSIDE_TARGET),
            "gate",
            env=env,
        )
        assert code == 10, f"a write outside tmp must be blocked: {out + err}"
        assert "write-scopes/outside_project" in out + err, out + err
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
