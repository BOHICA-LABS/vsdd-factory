"""The round co-final-product-336's own tests: the prelude's cap of 400 counts code
lines alone (ORCH-1706), and the story's end names a step whose agent ended without
a recorded result (ORCH-1552), through the scripts' own scenario harness."""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]

_SYNTHETIC_HEAD = "// workflow-lib/prelude.js — synthetic, for the cap's arithmetic only.\n"


def _load_check(tree: Path):
    """tools/check.py, loaded fresh, its NEXT pointed at ``tree``."""
    spec = importlib.util.spec_from_file_location(f"vsdd_check_{abs(hash(str(tree)))}", NEXT / "tools" / "check.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    mod.NEXT = tree
    return mod


def _write_prelude(tree: Path, body: str) -> None:
    directory = tree / "workflow-lib"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "prelude.js").write_text(body, encoding="utf-8")


def test_orch_1706_the_cap_counts_code_lines_alone(tmp_path):
    """ORCH-1706: the cap of 400 counts code lines alone — a whole-line comment and
    a blank line cost nothing (packaging/build-step.md 2.5, as ruled (C-1)). Through
    the check's own function: a prelude at 400 code lines with 25 comments and blanks
    beside them passes at 431 total lines; a 401st code line is refused, with its
    count; and the shipped prelude passes with its comments standing."""
    comments = [f"// filler {i}: a whole-line comment costs nothing" for i in range(25)]
    code = [f"const N{i} = {i}" for i in range(400)]
    body = (
        _SYNTHETIC_HEAD
        + "\n".join(comments[:12])
        + "\n\n"
        + "\n".join(code)
        + "\n\n"
        + "\n".join(comments[12:])
        + "\n"
    )
    _write_prelude(tmp_path, body)
    mod = _load_check(tmp_path)
    # 400 code lines, 431 lines counted the old way: green under the code-lines cap.
    mod.prelude_respects_platform_constraints()
    # A 401st code line is refused, and the message names its count.
    _write_prelude(tmp_path, body + "const ONE_MORE = 1\n")
    import pytest

    with pytest.raises(BaseException) as raised:
        mod.prelude_respects_platform_constraints()
    assert "400 code lines (401" in str(raised.value), str(raised.value)
    # The shipped prelude, comments standing, is green — 376 code lines on this base.
    real = _load_check(NEXT)
    real.prelude_respects_platform_constraints()


def test_orch_1552_the_storys_end_names_the_lost_step(tmp_path):
    """ORCH-1552 (S3): a step whose agent ended without a recorded result is never
    passed over in silence. The story's end names the step, the attempt that lost it
    and the refusal's sentence the record carries. Measured through the story's own
    scenario harness: the deadStep world (tests/workflows/story_scenario.mjs), whose
    tests step's agent is dead twice, so the step's second attempt ends without a
    result too."""
    node = shutil.which("node")
    if not node:
        raise AssertionError("node is not on PATH; the scenario harness cannot run")
    script = tmp_path / "lost_step.mjs"
    script.write_text(
        "import { pathToFileURL } from 'node:url'\n"
        "const NEXT = '__TREE__'\n"
        "const scenario = await import(pathToFileURL(NEXT + '/tests/workflows/story_scenario.mjs').href)\n"
        "const run = await scenario.runStory({ ...scenario.SCENARIOS.deadStep })\n"
        "process.stdout.write(JSON.stringify({ status: run.result.status, summary: run.result.summary }))\n"
        .replace("__TREE__", str(NEXT)),
        encoding="utf-8")
    proc = subprocess.run([node, str(script)], cwd=NEXT, capture_output=True,
                          text=True, timeout=120, stdin=subprocess.DEVNULL,
                          env={**os.environ, "HOME": str(tmp_path)})
    assert proc.returncode == 0, f"the node harness failed:\n{proc.stdout}\n{proc.stderr}"
    out = json.loads(proc.stdout)
    assert out["status"] == "failed", out
    assert out["summary"] == (
        "The step returned no usable result. (step tests, attempt 2: the agent ended without a recorded result)"
    ), out["summary"]
