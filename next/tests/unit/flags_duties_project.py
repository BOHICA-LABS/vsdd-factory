"""The flags-duties project worlds (plan widen/wave-6/flags-duties-b.md 2,
test support): the real-tool worlds the ``rl`` measurements of
``test_flags_duties_real.py`` run in, composed on the public builders of
``flags_{story,plan,jobs,lifecycle}_project`` — never a stand-in copied into
product code. Every command is the real ``bin/vsdd``, run with the environment
of O3 6.4: a scratch ``HOME``, the caller marker, and bytecode off, so no
``__pycache__`` is written under the shipped plugin.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from . import flags_project
from . import flags_story_project as STORY_WORLD
from .gate_project import env_with as _env_with

BIN = flags_project.BIN

#: The root of the built tree (``next/``), as the scenario harness names it.
PROJECT_ROOT = Path(__file__).resolve().parents[2]

__all__ = ["KEY", "STORY", "deposit_flags", "env_with", "make_removal_world",
           "make_story_world", "commit_in", "story_worktree", "vsdd", "vsdd_json"]

# The story world's identifiers, re-exported for the tests' readability.
KEY = STORY_WORLD.KEY
STORY = STORY_WORLD.STORY


#: The agent type of every caller marker this module's ``env_with`` made
#: (ORCH-407): on the landed fence a caller marker serves one call, so
#: ``vsdd`` takes a marker written for that call, of the type the
#: environment was handed out for, instead of replaying one key twice.
_AGENT_OF_KEY: dict[str, str] = {}


def env_with(root: Path, agent_type: str = "implementer") -> dict:
    """The command environment: the session's PATH (the gates' children run
    the toolchain's commands), a scratch HOME, the caller marker, and
    bytecode off (E11: no ``__pycache__`` under ``next/plugins``). The
    marker is written for the environment's first call; ``vsdd`` writes a
    fresh one for every call that follows."""
    base = _env_with(root, agent_type)
    key = base["VSDD_CALLER"]
    _AGENT_OF_KEY[key] = agent_type
    env = dict(os.environ)
    env["HOME"] = base["HOME"]
    env["VSDD_CALLER"] = key
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _call_env(root: Path, env: dict | None) -> dict:
    """The environment of one ``vsdd`` call: an environment this module
    handed out takes a caller marker written for this call (ORCH-407 — a
    marker serves one call, and the second call of a borrowed one is told
    ``[origin/unjudged]``); an environment built by hand stands exactly as
    it is given, a no-marker call among them."""
    if env is None:
        return env_with(root)
    agent_type = _AGENT_OF_KEY.get(env.get("VSDD_CALLER", ""))
    if agent_type:
        fresh = _env_with(root, agent_type)
        env = dict(env)
        env["HOME"] = fresh["HOME"]
        env["VSDD_CALLER"] = fresh["VSDD_CALLER"]
    return env


def vsdd(root: Path, *args: str, env: dict | None = None) -> tuple:
    """One real ``bin/vsdd -C <root>`` call as a child, the ordinary use of
    the tool: ``(code, out, err)``. The timeout clears the gates' own
    ``--wait 120`` with room to spare, so a job near its limit answers the
    gate's word and not the child's ``TimeoutExpired``."""
    proc = subprocess.run(
        [str(BIN), "-C", str(root), *args],
        capture_output=True,
        text=True,
        timeout=180,
        env=_call_env(root, env),
    )
    return proc.returncode, proc.stdout, proc.stderr


def vsdd_json(root: Path, *args: str, env: dict | None = None) -> tuple:
    """One real ``bin/vsdd`` call with ``--json``: ``(code, result, err)``."""
    import json

    code, out, err = vsdd(root, *args, "--json", env=env)
    return code, (json.loads(out) if out.strip() else {}), err


# ---------------------------------------------------------------- the story world


def make_story_world(tmp_path, *, change: str = "", world: str = "fixed") -> tuple:
    """The admitted story behind the flag, its worktree at the given stage:
    ``red`` (the stub and the three state tests, the on test red), ``fixed``
    (the behaviour written, so only the flag keeps the old behaviour off).
    Returns ``(root, run, tree)``."""
    root, run = STORY_WORLD.make_project(tmp_path)
    STORY_WORLD.red_world(root)
    if world != "red":
        STORY_WORLD.fixed_world(root)
    if change:
        STORY_WORLD.give_story_flag(root, STORY, KEY, change=change)
    return root, run, story_worktree(root)


def story_worktree(root: Path) -> Path:
    return STORY_WORLD.worktree_of(root)


def commit_in(tree: Path, files: dict, message: str) -> str:
    """Commit ``files`` in a worktree, as a step of the run would; the new
    head."""
    tree = Path(tree)
    for name, text in files.items():
        path = tree / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        subprocess.run(["git", "add", "-A", "--", name], cwd=tree,
                       check=True, capture_output=True)
    done = subprocess.run(
        ["git", "-c", "user.name=Factory Test", "-c", "user.email=f@example.com",
         "commit", "-m", message],
        cwd=tree, capture_output=True, text=True)
    if done.returncode != 0:
        raise AssertionError(f"the commit failed: {done.stderr}")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=tree,
                          capture_output=True, text=True)
    return head.stdout.strip()


# ---------------------------------------------------------------- the removal world

#: A read of the key, planted so the cleanup story's green gate has a read
#: left to refuse (F-DEFINITION d6) before the remedy deletes it.
READ_BODY = '''"""A read of the flag, planted for the removal's green."""

from flagwire import enabled


def still_there():
    return enabled("removeme")
'''

#: The session of the maintain run, as the survey's own stamp reads.
MAINTAIN_SESSION = "0c1d2e3f4a5b6701"

#: The lock scope the maintain run holds.
MAINTAIN_SCOPE = "acme-api:develop"


def _enable_story(root: Path, key: str, story: str, cycle: str = "c-1") -> None:
    """A delivered story that names the key with ``flag_change: enable``:
    the fact the measured sweep reads (D7's ``on``)."""
    from .flags_project import deliver

    epic = f"E-{story[2:].split('.', 1)[0]}" if story.startswith("S-") else "E-1"
    rel = f".factory/stories/{epic}/{story}.md"
    from .flags_project import TEXT_STORY

    path = Path(root) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        TEXT_STORY.format(sid=story, flag=f'"{key}"', flag_change="enable")
        .replace("cycle: c1", f"cycle: {cycle}"),
        encoding="utf-8")
    deliver(root, story, cycle=cycle)


def _removal_flag_config(root: Path, removal: str = "human") -> None:
    """The approved proposal the tree carries, its ``removal`` key set: the
    table's keys edited in place, never a second table appended. Written
    after ``test_flags_lifecycle_rm``'s helper of the same office, which
    this module may not import (a test module, not a project builder)."""
    path = Path(root) / ".factory" / "factory.toml"
    wanted = {"decision": '"ADR-007"', "source": '"named"',
              "removal": f'"{removal}"'}
    lines = path.read_text(encoding="utf-8").splitlines()
    inside = False
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("["):
            inside = stripped == "[flags.approved]"
            continue
        if inside:
            key = line.split("=", 1)[0].strip()
            if key in wanted:
                lines[index] = f"{key} = {wanted.pop(key)}"
    if wanted:
        lines.extend(f"{key} = {value}" for key, value in wanted.items())
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


#: The removal world's definitions: the key under removal alone. The jobs
#: world's other entries stay out — an entry whose key has no record is
#: refused the green gate beside the story's own answer, and the cleanup
#: story's green must answer exactly what the removal left
#: (WR-flags-duties-b-C1-1). The remedy writes ``REMOVAL_DEFS_GONE``: the
#: entry gone and none in its place.
def _removal_defs(key: str) -> str:
    return f'{key} = "true"\n'


REMOVAL_DEFS_GONE = ""


def make_removal_world(tmp_path, *, removal: str = "human",
                       key: str = "removeme") -> tuple:
    """The flags-on project whose measured sweep finds a temporary flag due
    for removal, between cycles as a maintain run meets it: the feature
    cycle closed with a version before the sweep measures, the run begun
    through the survey's own ``run_begin`` in the standing cycle the real
    survey picks, the sweep's finding stored. Returns ``(tree, finding,
    run)``."""
    from . import flags_jobs_project as JOBS
    from ._repo import set_keys
    from vsdd.flags import tree_checks as TC
    from vsdd.state.cycles import STANDING, cycle_close
    from vsdd.state.locks import run_begin

    t = JOBS.tree(tmp_path, gate="sweep", records={
        key: {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    # The suite the cleanup story's gates run: the sample's junit runner,
    # as the story world sets it.
    set_keys(t.root, "commands", test=f"{sys.executable} tools/junit_runner.py",
             test_report="junit:build/junit.xml")
    _enable_story(t.root, key, "S-9.02")
    t.commit({"defs/flags.toml": _removal_defs(key),
              "src/removeme.py": READ_BODY})
    _removal_flag_config(t.root, removal)
    # The feature cycle closes with a version before the sweep measures:
    # the landed tree_checks reads a flag as on only when its enabling
    # story is released — the story's cycle has closed with a version
    # (D6, D7; WR-flags-jobs-2) — and the world's due finding is the one
    # the real sweep measures (ORCH-289).
    cycle_close(t.root, "c-1", version="1.0.0")
    outcome = TC.measure(t.scope)
    due = [f for f in outcome.findings
           if str(f.get("spec_ref", "")).startswith("remove-due")]
    assert due, f"the flag {key} is not due: {outcome.findings}"
    finding = due[0]

    # The world stands between cycles, in the standing cycle the real
    # survey picks where no maintenance cycle is open
    # (WR-flags-duties-b-8).
    begun = run_begin(t.root, scope=MAINTAIN_SCOPE, workflow="maintain",
                      subject="", session=MAINTAIN_SESSION, cycle=STANDING)
    run = begun.get("run")
    run = str(run["id"]) if isinstance(run, dict) else str(run)
    deposit_flags(t.root, run, finding)
    return t, finding, run


def deposit_flags(root, run: str, finding: dict) -> None:
    """The measured flags sweep's data for ``run``, in the shape
    ``gate_sweep.work`` deposits it. The sweep's data directory has no
    public helper yet; this write stands until flags-lifecycle exports one
    (WR-flags-duties-b-7), with the path and the record's keys read from
    ``vsdd.gates.gate_sweep`` as built."""
    from vsdd.gates.gate_sweep import _data_directory
    from vsdd.state.store import write_record

    _base, directory = _data_directory(root, run)
    write_record(directory / "flags.json", {
        "sweep": "flags", "findings": [finding],
        "fixable": [str(finding.get("key", ""))],
        "run": run, "sha": "", "truncated": False,
    }, cap=None, schema="sweep-data")
