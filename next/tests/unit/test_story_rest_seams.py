"""The story unit's seams (plan widen/wave-3/story-rest.md 7): the tool's ``ci_failed`` answer, the
three closings of a re-freeze repair round, and the spike runner's opening line. Each is dumped
from the shipped scenario module — the real project laid over the scenario through the dump's
overlay file — and driven through the real tool: the delivery answer validates as
``delivery-data`` and reaches ``repair-1``, the closings run by ``run_gate`` after a commit that
changes a frozen test, and the opening line opens a ledger entry whose asker is the step. One
project path holds a space and é: the directory enters each dictated command through the prelude's
shellWord (bare when it is a word of the safe set, single-quoted otherwise), is read back whole by
_dir_word, and only what follows it is split (WR-story-rest-5).
"""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
from pathlib import Path

from tests.doubles.gh import control
from tests.unit import delivery_pr_fixtures as fp
from tests.unit import gate_project
from tests.unit import test_registers_spikes_support as sup
from tests.unit.gate_project import STORY, run_gate
from vsdd.schema import load_registry, validate

NEXT = Path(__file__).resolve().parents[2]
SCENARIO = NEXT / "tests" / "workflows" / "story_scenario.mjs"
REGISTRY = load_registry(NEXT / "plugins" / "vsdd-factory" / "schemas")

TESTS_FILE_AMENDED = gate_project.NEW_TESTS + "\n# the test-writer touched the frozen file\n"


def _dump(name: str, overlay: dict, tmp_path: Path) -> dict:
    """One scenario dump with the overlay laid over it. node is started with a closed standard
    input, ``next/`` as its working directory, and this machine's bound of 600 seconds."""
    file = tmp_path / "overlay.json"
    file.write_text(json.dumps(overlay), encoding="utf-8")
    node = shutil.which("node")
    if not node:
        raise AssertionError("node is not on PATH; the scenario cannot be dumped")
    proc = subprocess.run(
        [node, str(SCENARIO), "dump", name, str(file)],
        cwd=NEXT, capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL,
    )
    out = (proc.stdout + proc.stderr)[-8000:]
    assert proc.returncode == 0, f"dump {name} failed:\n{out}"
    return json.loads(proc.stdout)


def _gh(world, *args: str) -> subprocess.CompletedProcess:
    """One call of the shipment's ``gh`` double against the world's recorded state."""
    return subprocess.run(
        [str(fp.DOUBLE_DIR / "gh"), *args], capture_output=True, text=True,
        env={**os.environ, "GH_DOUBLE_STATE": str(world.state_dir)},
    )


def _push_story(world, head=None) -> None:
    """Push the story branch by hand and record it as pushed (delivery-pr's fixture word)."""
    subprocess.run(["git", "push", "-q", "up", f"story/{world.story}"],
                   cwd=world.root, check=True, capture_output=True)
    from vsdd.state.cycles import closure_update

    if head is not None:
        def mutate(record):
            record.setdefault("delivery", {})["pushed"] = head

        closure_update(world.root, world.cycle, "story", world.story, mutate)


def _open_pull(world, *, with_trailer: bool) -> dict:
    """Open the pull request the delivery checks read, with the story trailer when asked."""
    body = world.root / ".factory" / "local" / "tmp" / "body.txt"
    body.parent.mkdir(parents=True, exist_ok=True)
    lines = ["a body"]
    if with_trailer:
        lines.append(f"Factory-Story: {world.story}")
    body.write_text("\n".join(lines) + "\n", encoding="utf-8")
    done = _gh(world, "pr", "create", "--head", f"story/{world.story}", "--base",
               "develop", "--title", "t", "--body-file", str(body))
    assert done.returncode == 0, done.stderr
    return {"number": 1, "url": "https://github.com/acme/tally/pull/1"}


def _unit(root, story: str) -> dict:
    """The story unit the real project implies: the fields the script reads, pointed at the real
    worktree, story file and demo directory."""
    tree = gate_project.worktree_of(root, story)
    found = sorted((Path(root) / ".factory" / "stories").glob(f"*/{story}.md"))
    story_path = found[0] if found else Path(root) / ".factory" / "stories" / "E-1" / f"{story}.md"
    return {
        "id": story, "position": "ready", "worktree": str(tree), "tree": str(tree),
        "branch": f"story/{story}", "base": "b000", "head": "", "story_path": str(story_path),
        "bcs": ["BC-1.01.001"], "bc_paths": [], "acs": ["AC-1"], "conventions": "",
        "demo_dir": str(Path(root) / ".factory" / "demo" / "C-1" / story),
        "criticality": "medium", "kind": "feature", "tests_agent": "test-writer",
        "tests_method": "failing-tests", "impl_agent": "implementer", "impl_method": "tdd",
        "red_gate": True, "repo": "", "security": False, "ui": False, "demo_required": False,
        "waived": [], "guidance": "", "deferred": [], "diff_patch": "", "test_output": "",
        "review_rules": "", "dirty": False, "open_pr": "", "rounds_used": 0, "blocked": {},
        "fixes": [], "review_items": [],
        "descope_notes": [],
    }


def _dir_word(text: str) -> str:
    """The run directory as the prelude's shellWord left it on a dictated command: a word of the
    safe set as it is, any other single-quoted with each ' as '\'' - read back to the directory."""
    if len(text) > 1 and text[0] == "'" and text[-1] == "'":
        return text[1:-1].replace("'\\''", "'")
    return text


def _closing(prompt: str, root: Path) -> list[str]:
    """The step's closing command's arguments: ``vsdd -C <dir>`` stripped, the rest ready for
    ``run_gate``. The directory enters through the prelude's shellWord - bare when it is a word of
    the safe set, single-quoted otherwise - so it is read back whole through _dir_word, and only
    the gate command is shlexed."""
    for line in prompt.split("\n"):
        m = re.match(r"Finish by running: vsdd -C (.*?) (gate .*?) --wait 540 --json", line)
        if m:
            assert _dir_word(m.group(1)) == str(root), f"{m.group(1)} is not the project {root}"
            return shlex.split(m.group(2))
    raise AssertionError(f"no closing command in the prompt: {prompt[:200]}")


def _call(dumped: dict, name: str) -> dict:
    hits = [c for c in dumped["calls"] if (c["label"] or "").split(" · ")[-1].split(" #")[0] == name]
    assert hits, f"no {name} call in the dump: {[c['label'] for c in dumped['calls']]}"
    return hits[0]


def test_se_ci_failed(tmp_path, monkeypatch):
    """The real ``ci_failed`` answer validates as ``delivery-data`` and drives ``repair-1``: the
    dumped repair reads the real detail and closes with ``--since`` the real reviewed sha."""
    world = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _push_story(world, world.head)
    _open_pull(world, with_trailer=True)
    control.set_checks(world.state_dir, {"1": [fp.one_check("fail", "ci", "https://ci/9")]})
    answer = fp.work(world.root, run=world.run)
    assert answer["ok"] is True and answer["state"] == "ci_failed", answer
    errors = validate(answer, REGISTRY["delivery-data.schema.json"], REGISTRY)
    assert not errors, errors

    merged = {**answer, "state": "merged", "detail": "", "merged_sha": "m1"}
    dumped = _dump("ciFailed", {
        "unit": _unit(world.root, world.story),
        "deliveries": [answer, merged],
        "run_id": world.run,
        "project_dir": str(world.root),
    }, tmp_path)
    repair = _call(dumped, "repair-1")
    assert f"Delivery failed (ci_failed): {answer['detail']}" in repair["prompt"]
    assert f"--since {answer['reviewed_sha']}" in repair["prompt"]
    assert dumped["result"]["status"] == "done"
    assert dumped["result"]["pr"] == answer["pr"]
    assert dumped["error"] is None


def test_se_refreeze(tmp_path):
    """The three closings of ``refreezeAfterRepair``, dumped with a real run and story, run by
    ``run_gate``: the repair's green fails naming the frozen file, the test-writer's re-freeze
    passes, and the same green ``--since`` then passes with the file in ``changed_files``."""
    root, run = gate_project.make_project(Path(tmp_path) / "proj vals é space")
    gate_project.red_commit(root)
    impl_env = gate_project.env_with(root, gate_project.IMPLEMENTER)
    code, red, _err = run_gate(root, "gate", "red", "--story", STORY, "--run", run, env=impl_env)
    assert code == 0 and red["passed"] is True, red["failures"]
    reviewed = gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED}, "the fix")
    gate_project.commit_story(root, {"tests/test_blade.py": TESTS_FILE_AMENDED}, "the frozen test is amended")

    dumped = _dump("refreezeAfterRepair", {
        "unit": _unit(root, STORY),
        "deliveries": [
            {"ok": True, "error": "", "state": "conflict", "pr": "", "merged_sha": "", "detail": "behind",
             "reviewed_sha": reviewed, "changed_files": [], "diff_patch": "", "needs_person": "", "hand_items": []},
            {"ok": True, "error": "", "state": "merged", "pr": "", "merged_sha": "m1", "detail": "",
             "reviewed_sha": reviewed, "changed_files": [], "diff_patch": "", "needs_person": "", "hand_items": []},
        ],
        "run_id": run,
        "project_dir": str(root),
    }, tmp_path)
    green_repair = _closing(_call(dumped, "repair-1")["prompt"], root)
    refreeze = _closing(_call(dumped, "test-defects-r1")["prompt"], root)
    green_again = _closing(_call(dumped, "repair-1-again")["prompt"], root)
    for args in (green_repair, green_again):
        assert "--since" in args, args
        assert "gate" in args[0]

    code, green, _err = run_gate(root, *green_repair, env=impl_env)
    assert green["passed"] is False, green
    assert any("frozen test changed: tests/test_blade.py" in f for f in green["failures"]), green["failures"]

    tw_env = gate_project.env_with(root, gate_project.TEST_WRITER)
    code, refroze, _err = run_gate(root, *refreeze, env=tw_env)
    assert code == 0 and refroze["passed"] is True, refroze["failures"]

    code, again, _err = run_gate(root, *green_again, env=impl_env)
    assert code == 0 and again["passed"] is True, again["failures"]
    assert "tests/test_blade.py" in (again.get("changed_files") or []), again


def test_se_spike_open(tmp_path):
    """The runner's opening line of ``spikeServed``, dumped with a real run, opens an entry whose
    asker is the asking step, once ``steps.store_step`` holds the asking result."""
    from tests.unit._repo import make_project

    root = make_project(tmp_path / "p")
    run_id, key = sup.prepare(root, "Does the fold hold?", key=f"story/{STORY}/tests.1")
    dumped = _dump("spikeServed", {
        "unit": _unit(root, STORY),
        "run_id": run_id,
        "project_dir": str(root),
    }, tmp_path)
    assert dumped["spikes"], "the dump holds no spike runner call"
    prompt = dumped["spikes"][0]["prompt"]
    line = next(ln for ln in prompt.split("\n") if "spike open" in ln)
    # The directory enters through the prelude's shellWord - bare when it is a word of the safe
    # set, single-quoted otherwise - and is read back whole by _dir_word; only the spike words
    # after it are split, so a temporary root whose path holds a space reads the same
    # (WR-story-rest-5).
    m = re.match(r"First run: vsdd -C (.*?) (spike open .*)$", line)
    assert m, f"no opening line in {line}"
    assert _dir_word(m.group(1)) == str(root), f"{m.group(1)} is not the project {root}"
    argv = ["vsdd", "-C", _dir_word(m.group(1))] + shlex.split(m.group(2))
    assert argv[0] == "vsdd" and argv[1] == "-C" and argv[2] == str(root)
    env = sup.marker_for(root, cwd=root)
    code, reply = sup.spike(root, *argv[3:], environ=env)
    assert code == 0, reply
    assert reply["entry"]["asker"] == key, reply["entry"]
    assert reply["entry"]["asker_type"] == "vsdd-factory:implementer"
    assert reply["entry"]["question"] == "Does the fold hold?"
    assert dumped["result"]["status"] == "done" and dumped["result"]["spikes"] == 1
