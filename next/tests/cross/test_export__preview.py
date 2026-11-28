"""Cross test: ``export``'s Node floor versus the preview's (promise P15).

Runs when ``preview`` is stacked above ``export``: the Node floor of the
export engine is at least the preview server's, so a session that can run
the preview's commands can run the export's engines. The preview's floor
comes from its own code (``app/lib/rules.mjs``), read through node.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "skills" / "preview" / "app"


def test_node_floor_tie():
    """P15: export's NODE_FLOOR is at least the preview's NODE_MIN."""
    from vsdd.export.engine import NODE_FLOOR

    node = shutil.which("node")
    assert node is not None, "the preview's floor needs node to compute"
    script = (
        "import { NODE_MIN } from " + json.dumps(str(APP / "lib" / "rules.mjs")) + ";\n"
        "console.log(NODE_MIN);\n"
    )
    proc = subprocess.run([node, "-e", script], capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    preview_min = int(proc.stdout.strip())

    assert isinstance(NODE_FLOOR, tuple) and len(NODE_FLOOR) == 3
    assert preview_min <= NODE_FLOOR[0], (
        f"the preview needs Node {preview_min} but the export engine's floor "
        f"is {NODE_FLOOR[0]}: a session could run one and not the other"
    )
