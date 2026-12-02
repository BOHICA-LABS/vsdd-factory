"""The release workflow at a hub of one and of more, through the real survey
(widen wave-5 wf-release.md 7, cross test of ``hub-state``; wave-4 ORDER.md
9.7's row for ``verify`` and ``feature``, which ``release`` shares).

A real ``survey release --repo api --wait 540 --json``, the command the
script's survey step dictates (9.7), run through ``bin/vsdd`` with a caller
marker of ``story_ready.write_caller``: refused in a single project with M1
(``--repo <x>: this project is not a hub``) and at a hub of ``api`` and
``web`` with M9 (``survey release runs once at the hub: run it without
--repo``) - exit 2, ``ok`` false, the M-text in ``error``. Each refusal is
then given to the shipped ``release.js`` through the dump's overlay form
(wf-release.md 3.6): ``blocked``, the M-text in the summary, ``next`` the
answer's, and one clerk step and no other. Skips until ``hub-state``'s
``tests/unit/hub_project.py`` is on the tree; the builder's names for the
single project and the hub are read from it at the meeting (ORDER.md 8), the
call below carrying none of 9.7's options invented.
"""

import json
import subprocess
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
SCENARIO = NEXT / "tests" / "workflows" / "release_scenario.mjs"


def _hub_project():
    try:
        from tests.unit import hub_project
    except ImportError:
        pytest.skip("hub-state: tests/unit/hub_project.py is not on the tree (wave-4 ORDER.md 9.7)")
    return hub_project


def _vsdd(root, *args):
    from tests.unit.story_ready import write_caller

    write_caller(root)
    proc = subprocess.run(
        [str(NEXT / "plugins" / "vsdd-factory" / "bin" / "vsdd"), "-C", str(root), *args],
        capture_output=True, text=True, timeout=600,
    )
    return proc.returncode, proc.stdout


def _given_to_the_script(tmp_path, name, answer):
    """The refusal, laid over ``clean`` through the dump's overlay form: the
    run's result reads the refusal as its own."""
    overlay = {
        "survey": {
            "ok": False, "error": answer["error"], "run_id": "", "workflow": "release",
            "next": answer.get("next", {"kind": ""}),
        },
    }
    overlay_file = tmp_path / f"overlay-{name}.json"
    overlay_file.write_text(json.dumps(overlay), encoding="utf-8")
    proc = subprocess.run(
        ["node", str(SCENARIO), "dump", "clean", str(overlay_file)],
        capture_output=True, text=True, timeout=300,
    )
    assert proc.returncode == 0, (proc.stdout, proc.stderr)
    return json.loads(proc.stdout)


@pytest.mark.parametrize("where,expected", [("single", "M1"), ("hub", "M9")])
def test_repo_refusal_reads_as_the_runs_blocked(where, expected, tmp_path):
    hp = _hub_project()
    single, hub = hp.single(tmp_path / "single"), hp.hub(tmp_path / "hub")
    root = single[0] if isinstance(single, tuple) else single
    if where == "hub":
        root = hub[0] if isinstance(hub, tuple) else hub
    code, out = _vsdd(root, "survey", "release", "--repo", "api", "--wait", "540", "--json")
    assert code == 2, out
    answer = json.loads(out)
    assert answer["ok"] is False
    if expected == "M1":
        assert answer["error"] == "--repo api: this project is not a hub"
    else:
        assert answer["error"] == "survey release runs once at the hub: run it without --repo"

    # The refusal is the run's: given to the shipped script as its survey's
    # answer, it reads blocked, the M-text in the summary, nothing started
    # beyond the one clerk step (9.7).
    dumped = _given_to_the_script(tmp_path, where, answer)
    assert dumped["result"]["status"] == "blocked"
    assert answer["error"] in dumped["result"]["summary"]
    assert dumped["result"]["next"] == answer.get("next", {"kind": ""})
    assert len(dumped["prompts"]) == 1, f"more than the one clerk step ran: {dumped['prompts']}"
    assert "vsdd survey release" in dumped["prompts"][0]
