"""The job ``team`` held to the tree (plan team-harness 3.6, Q14): the one
job that runs ``tests/team``, its Linux leg at the git floor, and the suite
that a bare ``pytest`` does not collect."""

from __future__ import annotations

import ast
import re
import subprocess
import sys
import tomllib
from pathlib import Path

from test_ci_workflow import (
    MARKER_LINE,
    NEXT,
    action_name,
    child_env,
    leg_matrices,
    load_ci,
    pytest_calls,
    render,
    run_step,
)

TEAM_ID = "team"
TEAM_PATTERN = re.compile(r"^tests/team$")
FLOOR_STEP = "The git this leg measures, at the floor"


def _team_job(doc=None) -> dict:
    doc = doc if doc is not None else load_ci()
    jobs = doc["jobs"]
    assert TEAM_ID in jobs, sorted(jobs)
    return jobs[TEAM_ID]


def _team_pytest_lines(doc=None) -> list[dict]:
    """Every pytest call of the workflow over ``tests/team``
    (3.6: one job; one call for each leg of its matrix)."""
    return [
        call
        for call in pytest_calls(doc if doc is not None else load_ci())
        if any(TEAM_PATTERN.fullmatch(word) for word in call["dirs"])
    ]


def test_tl_job():
    """Row 11: ``tests/team`` is no entry of ``testpaths`` and exactly one
    job names it, on every leg of its matrix; the job stands below
    ``git-floor`` and below the marker."""
    testpaths = tomllib.loads((NEXT / "pyproject.toml").read_text(encoding="utf-8"))[
        "tool"
    ]["pytest"]["ini_options"]["testpaths"]
    assert "tests/team" not in testpaths, testpaths

    text = (NEXT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert MARKER_LINE in text
    assert text.index(MARKER_LINE) < text.index("\n  git-floor:") < text.index(
        "\n  team:"
    ), "the job `team` stands below the marker, after `git-floor`"

    calls = _team_pytest_lines()
    assert calls, "the job's legs were not read from the workflow"
    assert {call["job"] for call in calls} == {TEAM_ID}, calls
    assert len(calls) == len(leg_matrices(_team_job())), calls
    for call in calls:
        assert call["dirs"] == ["tests/team"], call
        assert call["ignores"] == [], call


def test_tl_collects_not():
    """Row 11, measured: a bare ``pytest`` over the default testpaths
    collects no ``tests/team`` node — the suite is run by the job alone
    (WR-team-harness-12)."""
    done = subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "--collect-only", "-q",
         "-p", "no:cacheprovider"],
        cwd=str(NEXT), capture_output=True, text=True, timeout=900,
    )
    assert done.returncode == 0, done.stderr[-2000:]
    nodes = [
        line for line in done.stdout.splitlines() if line.startswith("tests/team")
    ]
    assert nodes == [], f"a bare pytest collected tests/team: {nodes[:3]}"


def test_tl_job_shape():
    """3.6's shape: the two legs with the `unit` job's Pythons, the floor
    container, ``fail-fast: false`` and the bounded clock."""
    job = _team_job()
    axes = job["strategy"]["matrix"]
    assert set(axes) <= {"leg", "python", "include", "exclude"}, sorted(axes)
    assert axes["leg"] == ["linux-git-floor", "macos"]
    unit = load_ci()["jobs"]["unit"]["strategy"]["matrix"]["python"]
    assert list(axes["python"]) == list(unit), "the `unit` job's two Pythons"
    assert axes["leg"] == ["linux-git-floor", "macos"]
    includes = {(row["leg"], row["os"], row["image"]) for row in axes["include"]}
    assert ("linux-git-floor", "ubuntu-latest", "ubuntu:22.04") in includes
    assert ("macos", "macos-latest", "") in includes
    assert job["timeout-minutes"] == 90
    assert job["strategy"]["fail-fast"] is False
    assert str(job["container"]) == "${{ matrix.image }}"
    assert "working-directory" not in job
    run_lines = [
        step["run"]
        for step in job["steps"]
        if isinstance(step, dict) and isinstance(step.get("run"), str)
    ]
    joined = "\n".join(run_lines)
    assert "pytest -q tests/team" in joined
    assert "mkdir -p /run/sshd" in joined, "the sshd's runtime directory"


def test_tl_floor():
    """The floor of the job's check is the product's: ``preflight.GIT_FLOOR``
    is the version the Linux leg grants (one home, read not retyped)."""
    from vsdd.state.preflight import GIT_FLOOR

    job = _team_job()
    steps = {step.get("name"): step for step in job["steps"] if isinstance(step, dict)}
    step = steps[FLOOR_STEP]["run"]
    rendered = render(
        step, {"leg": "linux-git-floor", "python": "3.11", "os": "x", "image": ""}
    )
    floor = f"{GIT_FLOOR[0]}.{GIT_FLOOR[1]}"
    assert floor in rendered, (floor, rendered)
    # the message of the refusal carries the floor itself, not only the
    # grant's case pattern beside it
    assert re.search(rf"must run git {re.escape(floor)}, the floor", rendered), rendered
    # the grant and the container are of one piece
    container = str(_team_job()["strategy"]["matrix"]["include"][0]["image"])
    assert container.endswith("22.04"), container


def _leg_case(stubs: Path, leg: str, version: str) -> subprocess.CompletedProcess:
    """The floor step, run against a stand-in ``git --version``."""
    job = _team_job()
    step = next(one for one in job["steps"] if one.get("name") == FLOOR_STEP)
    git_stub = stubs / "git"
    git_stub.write_text(f"#!/bin/sh\necho 'git version {version}'\n", encoding="utf-8")
    git_stub.chmod(0o755)
    matrix = {"leg": leg, "python": "3.11", "os": "ubuntu-latest", "image": ""}
    try:
        return run_step(
            step["run"], matrix=matrix, cwd=stubs,
            env=child_env(stubs, "bash", first=str(stubs)),
            script_home=stubs,
        )
    finally:
        git_stub.unlink(missing_ok=True)


def test_tl_git_step(tmp_path: Path):
    """K16, 5.4 (2): on a stand-in git, 2.33.8 fails; 2.34.0 and 2.34.1 pass;
    2.35.0 and 2.340.1 fail; the macOS leg passes any git."""
    for version, ok in (
        ("2.33.8", False),
        ("2.34.0", True),
        ("2.34.1", True),
        ("2.35.0", False),
        ("2.340.1", False),
    ):
        done = _leg_case(tmp_path, "linux-git-floor", version)
        assert (done.returncode == 0) is ok, (version, done.stdout, done.stderr)
        if not ok:
            assert "floor of team use" in done.stdout + done.stderr
    for version in ("2.33.8", "2.35.0"):
        done = _leg_case(tmp_path, "macos", version)
        assert done.returncode == 0, (version, done.stdout, done.stderr)


def _node_starters() -> list[str]:
    """The files under ``tests/team`` that start the program node themselves:
    every argv whose first word is ``node``, read from each file's own tree.
    The folder is read as text and parsed, and none of its modules is
    imported, so no code of the team suite runs in the lint's process (a
    bare pytest collects no tests/team node — test_tl_collects_not holds
    that)."""
    starters = []
    for path in sorted((NEXT / "tests" / "team").rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for written in ast.walk(tree):
            if isinstance(written, (ast.List, ast.Tuple)) and written.elts \
                    and isinstance(written.elts[0], ast.Constant) \
                    and written.elts[0].value == "node":
                starters.append(path.relative_to(NEXT).as_posix())
                break
    return starters


def test_tl_node():
    """ORCH-2432: the hosted job `team` runs the folder's own node calls on
    every leg, and the bare container of the floor leg ships no node — so
    where the folder starts node, the job holds exactly one setup-node step
    in front of the suite's step, with no ``if`` and reading ``.nvmrc`` (the
    unit job's step, whose macOS legs then read it as well); where the
    folder starts none, the step is owed to nobody."""
    starters = _node_starters()
    steps = [step for step in _team_job()["steps"] if isinstance(step, dict)]
    node_steps = [
        step for step in steps
        if action_name(step.get("uses", "")).rpartition("/")[2] == "setup-node"
    ]
    if not starters:
        assert node_steps == [], \
            "no file of tests/team starts node: the setup-node step is owed to nobody"
        return
    suite = [
        index for index, step in enumerate(steps)
        if isinstance(step.get("run"), str) and "pytest -q tests/team" in step["run"]
    ]
    assert suite, "the suite's step is read from the job"
    assert len(node_steps) == 1, \
        f"the job `team` holds {len(node_steps)} setup-node steps, one owed (ORCH-2432)"
    step = node_steps[0]
    assert steps.index(step) < suite[0], "the setup-node step stands in front of the suite's step"
    assert step.get("if") is None, "the step runs for every leg, no `if`"
    assert step.get("with") == {"node-version-file": ".nvmrc"}, step.get("with")
