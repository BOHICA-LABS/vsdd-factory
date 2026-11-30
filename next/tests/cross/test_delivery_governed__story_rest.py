"""The governed delivery's waiting answer, read by the story unit (wave-3 `ORDER.md` 6.1 row 4;
`RW` S8): a wait leaves in the story closure's delivery, and ``story deliver`` answers
``ok: true``, exit 0, ``awaiting_merge`` with ``needs_person`` and the link or, without one, an
empty ``pr`` — no ``refused`` carries ``needs_person``. The real answer for a story on a protected
path is laid over the shipped scenario's ``clean`` through the dump's overlay file, and the
script's word is asserted: ``needs_human``, the summary of the plan's 3.3. First runs when both
units are on the trunk; here both are, so it runs with the story unit's own tests.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from tests.unit import delivery_fixtures as fx
from tests.unit import delivery_governed_fixtures as gf
from tests.unit.test_story_rest_seams import _unit

NEXT = Path(__file__).resolve().parents[2]
SCENARIO = NEXT / "tests" / "workflows" / "story_scenario.mjs"


def test_the_governed_wait_ends_needs_human_with_the_summary_of_3_3(tmp_path) -> None:
    ns = fx.deliverable(tmp_path)
    gf.worktree_write(ns.root, ".github/workflows/ci.yml", "ci: x\n")
    fx.refresh(ns.root, ns.story)
    answer = fx.work(ns.root, run=ns.run)
    assert answer["ok"] is True and answer["state"] == "awaiting_merge", answer
    assert answer["needs_person"] == "protected_path"
    assert answer["detail"]
    assert answer["reviewed_sha"]

    # The story script reads the real answer through a dump of `clean`: the unit, the delivery
    # answer, the run, the project and the waiting checkpoint are laid over the scenario.
    overlay = {
        "unit": dict(_unit(ns.root, ns.story), id=ns.story),
        "deliveries": [answer],
        "close": [{"ok": True, "error": "", "status": "needs_human", "progress": True,
                   "decisions": [], "next": {"kind": "human"}}],
        "run_id": ns.run,
        "project_dir": str(ns.root),
    }
    file = tmp_path / "overlay.json"
    file.write_text(json.dumps(overlay), encoding="utf-8")
    node = shutil.which("node")
    if not node:
        raise AssertionError("node is not on PATH; the scenario cannot be dumped")
    proc = subprocess.run(
        [node, str(SCENARIO), "dump", "clean", str(file)],
        cwd=NEXT, capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL,
    )
    out = (proc.stdout + proc.stderr)[-8000:]
    assert proc.returncode == 0, f"dump clean failed:\n{out}"
    dumped = json.loads(proc.stdout)

    result = dumped["result"]
    assert dumped["error"] is None, dumped["error"]
    assert result["status"] == "needs_human"
    # 3.3: the kind in parentheses, then the link when the answer names one, and the full stop.
    assert result["summary"] == (
        f"Story {ns.story} passed every gate and waits for a person's merge decision "
        f"({answer['needs_person']})."
    )
    assert result["pr"] == answer["pr"]
    # The end ran the checkpoint, never as a failed run.
    close = [c for c in dumped["calls"] if (c["label"] or "").startswith(f"{ns.story} · close")]
    assert close, [c["label"] for c in dumped["calls"]]
    assert "checkpoint story" in close[0]["prompt"]
    assert "--outcome failed" not in close[0]["prompt"]
