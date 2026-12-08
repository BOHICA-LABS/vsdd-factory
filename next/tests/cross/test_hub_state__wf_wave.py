"""The hub-state cross test (wave-4 ORDER.md 6.1 promise 6, RX P8, 9.7).

The script relays the survey's ``--repo`` refusals as the run's. The test skips, naming
hub-state and the promise, until ``tests/unit/hub_project.py`` is on the tree (a hub with the
members ``api`` and ``web``). It then runs, through ``bin/vsdd`` with a caller marker of
``story_ready.write_caller``, the survey command the script's survey step dictates, with
``--json``: in a single project ``--repo api`` is refused with M1, and at a hub no ``--repo``
is refused with M3 while ``--repo api`` is accepted, the subject ``W-NN.api`` and the
``project_dir`` the member's directory. Each refused answer (M1 and M3) is then given to the
script in the harness as its survey's answer, through the ``dump`` form of its scenario module
with the answers in a file of the test's own temporary directory: the run's result is
``status: 'blocked'``, its ``summary`` holds the M-text, ``next`` is the answer's, and one
clerk step ran and no other. Standard library only.
"""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
SCENARIO = NEXT / "tests" / "workflows" / "wave_scenario.mjs"
HUB_PROJECT = NEXT / "tests" / "unit" / "hub_project.py"

M1 = "--repo {name}: this project is not a hub"
MISSING = (
    "hub-state is not on this tree: tests/unit/hub_project.py, the hub project builder of "
    "hub-state's 3.6, is absent, so the promise 'survey wave takes --repo <name>, required at a "
    "hub and refused in a single project, each refusal the dispatcher's Refuse' (wave-4 "
    "ORDER.md 6.1 row 6, 9.7) cannot be run"
)


def _node() -> str:
    node = shutil.which("node")
    if not node:
        raise AssertionError("node is not on PATH; the wave dump form cannot run")
    return node


def _run_script_with_refusal(answer: dict) -> None:
    """The dump form with the refusal laid over the scenario: blocked, the M-text, the
    answer's ``next``, one clerk step (the survey asked once more) and no other."""
    import tempfile

    overlay_file = Path(tempfile.mkdtemp(prefix="hub-overlay-")) / "overlay.json"
    overlay_file.write_text(json.dumps({"survey": {**answer, "workflow": ""}}), encoding="utf-8")
    try:
        proc = subprocess.run(
            [_node(), str(SCENARIO), "dump", "plain", str(overlay_file)],
            cwd=NEXT, capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL,
        )
        assert proc.returncode == 0, proc.stderr
        dumped = json.loads(proc.stdout)
    finally:
        overlay_file.unlink(missing_ok=True)
        overlay_file.parent.rmdir()
    result = dumped["result"]
    assert result["status"] == "blocked"
    assert M1.format(name="api") in result["summary"] or "needs --repo" in result["summary"], result["summary"]
    # The blocked run's next is the answer's own (9.7); the answer may name none, and then the
    # script's default stands.
    assert result["next"] == (answer.get("next") or {"kind": ""})
    clerk_calls = [c for c in dumped["calls"] if c["agent_type"] == "vsdd-factory:clerk"]
    assert len(dumped["calls"]) == 2 and len(clerk_calls) == 2, (
        "one clerk step (the survey asked once more) and no other ran"
    )


def test_survey_wave_refuses_repo_in_a_single_project(tmp_path) -> None:
    """M1 through ``bin/vsdd``, the command the script dictates; the refusal relayed."""
    if not HUB_PROJECT.exists():
        pytest.skip(MISSING)
    from tests.unit import survey_build_project as sbp
    from tests.unit._fresh_repo import launcher
    from tests.unit.survey_plan_project import caller_key

    root = sbp.make(tmp_path)
    # HOME above the root: the walk that finds the project stops below home,
    # so HOME=root would adopt nothing and the shim would refuse the project,
    # not the --repo (the feature seam's _survey_refusal reads the same).
    proc = launcher(root, "survey", "wave", "--repo", "api", "--json",
                    env={"VSDD_CALLER": caller_key(root), "HOME": str(tmp_path)})
    assert proc.returncode == 2, (proc.stdout, proc.stderr)
    data = json.loads(proc.stdout) if proc.stdout.strip() else {}
    assert data.get("ok") is False
    assert M1.format(name="api") in data.get("error", ""), data
    # The refused answer, relayed by the script: blocked, the M-text, one clerk step.
    _run_script_with_refusal(data)


def test_survey_wave_at_a_hub_requires_and_accepts_repo(tmp_path) -> None:
    """At a hub: no --repo is refused with M3, the answer relayed; --repo api is accepted, the
    subject ``W-NN.api`` and the ``project_dir`` the member's directory."""
    if not HUB_PROJECT.exists():
        pytest.skip(MISSING)
    from tests.unit._fresh_repo import launcher
    from tests.unit import hub_project
    from tests.unit.survey_plan_project import caller_key

    root = hub_project.make(tmp_path)
    # HOME above the hub: see the single-project leg.
    env = {"VSDD_CALLER": caller_key(root), "HOME": str(Path(root).parent)}
    refused = launcher(root, "survey", "wave", "--json", env=env)
    assert refused.returncode == 2, (refused.stdout, refused.stderr)
    data = json.loads(refused.stdout) if refused.stdout.strip() else {}
    assert data.get("ok") is False
    assert "needs --repo" in data.get("error", ""), data
    # The hub's M3 answer, relayed by the script like the single project's M1.
    _run_script_with_refusal(data)

    # The wave runs in an open cycle whose plan lists the wave, with one
    # member story naming api and the commands configured (the frames test's
    # arrangement, unclosed).
    from tests.e2e.fixtures.load import make_ready
    from tests.unit.hub_project import vsdd
    from tests.unit.test_hub_state_frames import _member_story

    make_ready(Path(root), cycle="c-1", title="Hub cycle",
               waves={"W-01": ["S-1.01"]}, session="sess-hub-wave", flush=False)
    _member_story(Path(root))
    for key_, value in (("commands.test", "true"),
                        ("commands.test_report", "junit:report.xml")):
        cfg = vsdd(Path(root), "config", "set", key_, value,
                   tmp=Path(root).parent)
        assert cfg[0] == 0, (cfg[1], cfg[2])

    accepted_proc = launcher(root, "survey", "wave", "--repo", "api", "--json", env=env)
    assert accepted_proc.returncode == 0, (accepted_proc.stdout, accepted_proc.stderr)
    accepted = json.loads(accepted_proc.stdout) if accepted_proc.stdout.strip() else {}
    assert accepted.get("ok") is True
    assert accepted.get("subject", "").startswith("W-") and ".api" in accepted.get("subject", "")
    # The run's project directory is the member's, not the hub's own (9.7).
    member_dir = accepted.get("project_dir", "")
    assert member_dir and Path(member_dir).is_dir(), accepted.get("project_dir")
    assert Path(member_dir).resolve() != Path(root).resolve(), accepted.get("project_dir")
    assert "api" in Path(member_dir).name, accepted.get("project_dir")


def _dictated_gate_line(answer: dict, tmp: Path) -> list[str]:
    """The gate command the script dictates for a real member survey's ``answer``, read off the
    harness (the dump form with the answer laid over the scenario) and returned as argv words
    after the leading ``vsdd``: the dictated ``-C <dir>`` stands first and the run id is the
    answer's own, the harness's canned ``r1`` never appearing in the dictation."""
    overlay = tmp / "gate-line-overlay.json"
    overlay.write_text(json.dumps({"survey": answer}), encoding="utf-8")
    proc = subprocess.run(
        [_node(), str(SCENARIO), "dump", "plain", str(overlay)],
        cwd=NEXT, capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL,
    )
    assert proc.returncode == 0, proc.stderr
    dumped = json.loads(proc.stdout)
    lines = [
        (c["prompt"].split("\n").pop() or "").strip()
        for c in dumped["calls"] if c["agent_type"] == "vsdd-factory:clerk"
    ]
    gate_lines = [line for line in lines if line.startswith("vsdd") and "gate wave" in line]
    assert gate_lines, lines
    return gate_lines[0].split()[1:]


def test_wave_gate_at_a_member_gates_with_the_frames_wave(tmp_path) -> None:
    """The gate line the script dictates for the real member survey's answer carries the frame's
    wave id and no ``--repo``, and played through the real tool on the run the survey began it
    passes: exit 0, ``ok``, the part as the subject, the member's integration worktree, the
    member's story alone (ORCH-1231)."""
    if not HUB_PROJECT.exists():
        pytest.skip(MISSING)
    from tests.unit import hub_project
    from tests.unit._fresh_repo import launcher
    from tests.unit.survey_plan_project import caller_key
    from vsdd.state import locks
    from vsdd.state.cycles import closure_update

    root = hub_project.make(tmp_path)
    env = {"VSDD_CALLER": caller_key(root), "HOME": str(Path(root).parent)}

    # The world of the sighting (the bodies of test_hub_gates._admitted_pair and ._deliver,
    # as the report's build_world.py builds it): both members' stories admitted, the plan
    # closure placing both into W-01, S-1.01 of api delivered at its member's own head, and the
    # builder's live story run of S-1.01 ended, so the member's scope is free.
    hub_project.admitted_story(root, tmp_path, story="S-1.01", repo="api")
    hub_project.admitted_story(root, tmp_path, story="S-2.01", repo="web")
    closure_update(root, "c-1", "plan", "",
                   lambda r: r.setdefault("waves", {}).update({"W-01": ["S-1.01", "S-2.01"]}))
    for entry in [e for e in locks.lock_entries(root)
                  if e.get("workflow") == "story" and e.get("subject") == "S-1.01"]:
        locks.lock_release(root, run=entry["run"], reason="the story's run ended at its delivery")
    head = subprocess.run(
        ["git", "-C", str(root / "repos" / "api"), "rev-parse", "HEAD"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    closure_update(root, "c-1", "story", "S-1.01",
                   lambda r: r.setdefault("delivery", {}).update(merged_sha=head))

    # The real survey at the member, the answer whose shape dictates the gate line.
    accepted_proc = launcher(root, "survey", "wave", "--repo", "api", "--json", env=env)
    assert accepted_proc.returncode == 0, (accepted_proc.stdout, accepted_proc.stderr)
    accepted = json.loads(accepted_proc.stdout)
    assert accepted.get("ok") is True
    frame = (accepted.get("config") or {}).get("frame") or {}
    assert frame.get("wave") == "W-01" and frame.get("repo") == "api", accepted.get("config")
    assert accepted.get("subject") == "W-01.api", accepted.get("subject")

    gate_words = _dictated_gate_line(accepted, tmp_path)
    assert "gate" in gate_words and "wave" in gate_words, gate_words
    assert "--repo" not in gate_words, gate_words
    # The wave word itself, by exact word (C1-2: a substring test also holds for the part
    # W-01.api, which the gate refuses): what stands beside --wave is the frame's wave id.
    assert gate_words[gate_words.index("--wave") + 1] == frame["wave"], gate_words
    # The dictation carries its own -C, the member's project directory the survey answered.
    assert gate_words[0] == "-C", gate_words
    assert Path(gate_words[1]).resolve() == Path(accepted["project_dir"]).resolve(), gate_words

    # A caller marker is read once (state/callers.py): the gate's play carries its own. The line
    # is played as the script dictates it, its own -C included: the plugin's bin/vsdd with the
    # words after `vsdd`.
    played = subprocess.run(
        [str(NEXT / "plugins" / "vsdd-factory" / "bin" / "vsdd"), *gate_words],
        capture_output=True, text=True,
        env={"PATH": os.environ.get("PATH", ""), "HOME": str(Path(root).parent),
             "VSDD_CALLER": caller_key(root)},
    )
    assert played.returncode == 0, (played.stdout, played.stderr)
    data = json.loads(played.stdout) if played.stdout.strip() else {}
    assert data.get("ok") is True and data.get("passed") is True, data
    assert data.get("subject") == "W-01.api", data
    assert [u.get("id") for u in data.get("stories") or []] == ["S-1.01"], data
    assert (data.get("worktree") or "").endswith("_integration/api"), data

_START_LINE = re.compile(r"`(vsdd -C \S+ env start [^`]*)`")


def _dictated_start_line(answer: dict, head: str, tmp: Path) -> list[str]:
    """The env start command the script dictates for a real member survey's ``answer``, read off
    the harness (the dump form, the prompt of a review step that holds it) and returned as argv
    words after the leading ``vsdd``: its own ``-C`` stands first. The gate answer the scenario
    is laid with carries the real ``head``, so the dictated line holds a commit the tool takes
    (the harness's own heads are canned words) and is played as dictated."""
    # The survey's config keeps the harness's holdout floors beside the answer's own keys: the
    # reviews (whose prompts hold the start line) measure nothing without them (D8).
    survey = {**answer, "config": {**(answer.get("config") or {}),
                                   "holdout": {"mean_min": 0.9, "must_pass_min": 0.7, "stddev_max": 0.2}}}
    gate = {"sha": head, "needs": {"security": True, "ui": True},
            "holdout_batches": [["HS-1", "HS-2"], ["HS-3"]]}
    overlay = tmp / "start-line-overlay.json"
    overlay.write_text(json.dumps({"survey": survey, "gate": [gate]}), encoding="utf-8")
    proc = subprocess.run(
        [_node(), str(SCENARIO), "dump", "clean", str(overlay)],
        cwd=NEXT, capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL,
    )
    assert proc.returncode == 0, proc.stderr
    dumped = json.loads(proc.stdout)
    lines = []
    for call in dumped["calls"]:
        for match in _START_LINE.finditer(call.get("prompt", "")):
            line = match.group(1)
            if line not in lines:
                lines.append(line)
    assert lines, [c.get("prompt", "")[:200] for c in dumped["calls"]]
    return lines[0].split()[1:]


def test_wave_start_at_a_member_names_the_member(tmp_path) -> None:
    """The start line the script dictates for the real member survey's answer names the member
    (``--repo api``), and played as dictated through the real tool, its own ``-C`` first, in a
    hub whose member has no run command it answers the launch's own empty-command refusal and
    not the usage error that a memberless start meets (ORCH-1292). No product process is
    started or stopped: the world's run command is empty."""
    if not HUB_PROJECT.exists():
        pytest.skip(MISSING)
    from tests.unit import hub_project
    from tests.unit._fresh_repo import launcher
    from tests.unit.survey_plan_project import caller_key
    from vsdd.state import locks
    from vsdd.state.cycles import closure_update

    root = hub_project.make(tmp_path)
    env = {"VSDD_CALLER": caller_key(root), "HOME": str(Path(root).parent)}

    # The sighting's world (see test_wave_gate_at_a_member_gates_with_the_frames_wave), with
    # commands.run left unset: the member answers a start with the empty-command refusal.
    hub_project.admitted_story(root, tmp_path, story="S-1.01", repo="api")
    hub_project.admitted_story(root, tmp_path, story="S-2.01", repo="web")
    closure_update(root, "c-1", "plan", "",
                   lambda r: r.setdefault("waves", {}).update({"W-01": ["S-1.01", "S-2.01"]}))
    for entry in [e for e in locks.lock_entries(root)
                  if e.get("workflow") == "story" and e.get("subject") == "S-1.01"]:
        locks.lock_release(root, run=entry["run"], reason="the story's run ended at its delivery")
    head = subprocess.run(
        ["git", "-C", str(root / "repos" / "api"), "rev-parse", "HEAD"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    closure_update(root, "c-1", "story", "S-1.01",
                   lambda r: r.setdefault("delivery", {}).update(merged_sha=head))

    # The real survey at the member, the answer whose shape dictates the start line.
    accepted_proc = launcher(root, "survey", "wave", "--repo", "api", "--json", env=env)
    assert accepted_proc.returncode == 0, (accepted_proc.stdout, accepted_proc.stderr)
    accepted = json.loads(accepted_proc.stdout)
    assert accepted.get("ok") is True
    frame = (accepted.get("config") or {}).get("frame") or {}
    assert frame.get("wave") == "W-01" and frame.get("repo") == "api", accepted.get("config")
    assert accepted.get("subject") == "W-01.api", accepted.get("subject")

    start_words = _dictated_start_line(accepted, head, tmp_path)
    assert start_words[0] == "-C", start_words
    assert Path(start_words[1]).resolve() == Path(accepted["project_dir"]).resolve(), start_words
    assert "--repo" in start_words, start_words
    assert start_words[start_words.index("--repo") + 1] == "api", start_words
    assert start_words[start_words.index("--subject") + 1] == "W-01.api", start_words

    # Played as dictated: the tool answers the launch's own refusal (exit 1), not the usage
    # error of a memberless start at a hub (exit 2).
    played = subprocess.run(
        [str(NEXT / "plugins" / "vsdd-factory" / "bin" / "vsdd"), *start_words],
        capture_output=True, text=True,
        env={"PATH": os.environ.get("PATH", ""), "HOME": str(Path(root).parent),
             "VSDD_CALLER": caller_key(root)},
    )
    assert played.returncode == 1, (played.stdout, played.stderr)
    data = json.loads(played.stdout) if played.stdout.strip() else {}
    assert data.get("ok") is False, data
    assert data.get("error", "").startswith("commands.run is empty"), data
