"""The hub-state seam (wave-4/ORDER.md 6.1 row 6, 9.7): ``survey verify``
refuses ``--repo`` in a single project (M1) and at a hub (M9), and the
script relays each refusal as its run's, ``blocked``, with one clerk step
and no other.

The single project is this unit's own sample (``release_project.make``,
WR-wf-verify-8: no guessed attribute); its relay is measured now, whatever
refusal the survey of the tree at hand answers. The M1/M9 texts and the hub
leg skip, naming hub-state and the promise, until
``tests/unit/hub_project.py`` is on the tree (a hub with the members ``api``
and ``web`` at ``repos/api`` and ``repos/web é``)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from tests.unit.test_registers_ideas_support import environ_for

NEXT = Path(__file__).resolve().parents[2]
SCENARIO = NEXT / "tests" / "workflows" / "verify_scenario.mjs"
HUB_PROJECT = NEXT / "tests" / "unit" / "hub_project.py"
BIN_VSDD = NEXT / "plugins" / "vsdd-factory" / "bin" / "vsdd"

M1 = "this project is not a hub"
M9 = "survey verify runs once at the hub: run it without --repo"
PROMISE = "hub-state 3.6 (RX P8): survey verify refuses --repo at a hub (M9) and in a single project (M1)"

# The one attribute the fixture namespaces of the wave carry: ``root``. hub-state's plan names
# no attribute of ``hub_project.make``'s return beyond the module; where the tree's maker
# carries none, the hub leg is skipped naming the need, never guessed (WR-wf-verify-8).
_NEED = ("hub-state's plan names no attribute of hub_project.make's return for the hub root; "
         "recorded in wf-verify's fix-2 outcome: it is hub-state's to name")


def _vsdd(root, *words: str):
    """One real ``vsdd`` call through ``bin/vsdd``, with the caller marker
    the hook runner writes (9.7: ``story_ready.write_caller``)."""
    from tests.unit.story_ready import write_caller

    env = dict(environ_for(root), VSDD_CALLER=write_caller(root, session_id="sess-hub-verify"))
    proc = subprocess.run(
        [str(BIN_VSDD), "-C", str(root), *words, "--json"],
        capture_output=True, text=True, env=env, timeout=120,
    )
    payload = json.loads(proc.stdout) if proc.stdout.strip() else {}
    return proc.returncode, payload, proc.stderr


def _relayed(tmp_path, refusal) -> None:
    """One refused survey answer, given to the shipped script as its survey's
    answer, ends the run blocked with the refusal's word, one clerk relay and
    no step at all. The script asks a survey that names no workflow twice: the
    refusal answers both asks."""
    answers = {"answers": [{"command": "survey verify", "result": refusal},
                           {"command": "survey verify", "result": refusal}]}
    answers_file = tmp_path / "answers.json"
    dump_file = tmp_path / "dump.json"
    answers_file.write_text(json.dumps(answers), encoding="utf-8")
    proc = subprocess.run(
        ["node", str(SCENARIO), "dump", str(answers_file), str(dump_file)],
        cwd=NEXT, capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    dump = json.loads(dump_file.read_text(encoding="utf-8"))
    assert dump["error"] is None, dump["error"]
    assert dump["result"]["status"] == "blocked", dump["result"]["summary"]
    assert refusal["error"] in dump["result"]["summary"], dump["result"]["summary"]
    # The clerk's calls are the survey's asks (a survey that names no workflow is asked
    # twice, 3.4) and nothing else: step results sit in calls, relays in relays.
    relays = [c for c in dump["relays"] if c["agent_type"] == "vsdd-factory:clerk"]
    assert len(relays) == 2, [c["label"] for c in relays]
    assert all("survey verify" in c["prompt"].split("\n").pop() for c in relays), \
        [c["prompt"].split("\n").pop() for c in relays]
    assert dump["calls"] == [], "a refused survey starts no step"
    assert refusal["error"] in json.dumps(dump["result"].get("next", {})) \
        or dump["result"].get("next") == refusal.get("next", {"kind": ""})


def test_verify_relays_the_single_project_refusal(tmp_path):
    """The single project's real refusal of ``--repo``, relayed as the run's:
    exit 2, ``ok`` false, one clerk relay, no step. The refusal's text is
    hub-state's promise (M1); whichever word the tree's survey answers, the
    script relays it whole."""
    from tests.unit import release_project

    root = release_project.make(tmp_path, route="standard", commands={
        "build": "true",
        "lint": "true",
    })
    code, refusal, err = _vsdd(root.root, "survey", "verify", "--repo", "api")
    assert code == 2, err
    assert refusal["ok"] is False, refusal
    assert refusal["error"], refusal
    _relayed(tmp_path, refusal)


@pytest.mark.skipif(not HUB_PROJECT.exists(), reason=f"skipped until hub-state lands (needs {HUB_PROJECT}): {PROMISE}")
def test_verify_relays_the_repo_refusal_texts(tmp_path):
    """The promised texts: M1 in a single project, M9 at the hub, each relayed
    as the run's."""
    from tests.unit import release_project

    single = release_project.make(tmp_path / "single", route="standard", commands={
        "build": "true",
        "lint": "true",
    })
    code, single_refusal, err = _vsdd(single.root, "survey", "verify", "--repo", "api")
    assert code == 2, err
    assert single_refusal["ok"] is False
    assert M1 in single_refusal["error"], single_refusal["error"]

    from tests.unit import hub_project

    world = hub_project.make(tmp_path / "hub")
    hub = getattr(world, "root", None)
    if not hub:
        # No guessed attribute: the need is recorded, and the leg is skipped naming it.
        pytest.skip(_NEED)
    code, hub_refusal, err = _vsdd(hub, "survey", "verify", "--repo", "api")
    assert code == 2, err
    assert hub_refusal["ok"] is False
    assert M9 in hub_refusal["error"], hub_refusal["error"]
    _relayed(tmp_path, hub_refusal)
