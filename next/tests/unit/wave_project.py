"""The wave-gate sample: a project with a wave whose stories are admitted and
delivered on demand (plan gate-wave.md 3.3 ``U/wave_project.py``; the builder
of the ``test_gate_wave_*`` files).

Built on :mod:`tests.unit.gate_project` (and through it on ``story_ready``):
the tally sample, real init, real stores, real worktrees — no record JSON by
hand, fixtures tracked. The providers this unit waits for (P4's ``schedule``,
P3's ``baseline``) are stood in with :func:`schedule_stub` and
:func:`baseline_stub`, injected through ``sys.modules``, built to the
promise.
"""

from __future__ import annotations

import subprocess
import sys
import types
from dataclasses import dataclass, field
from pathlib import Path

from tests.unit import gate_project
from tests.unit.gate_project import STORY

CYCLE = "c-1"
IMPL = gate_project.IMPLEMENTER

STORY_TEMPLATE = """---
id: {ident}
title: "{title}"
status: draft
cycle: {cycle}
kind: fix
priority: P1
criticality: {criticality}
contracts: []
{extras}---
## Acceptance criteria

### AC-1

The wave gate passes with this story delivered.
"""


@dataclass
class Wave:
    """The sample project and everything a test needs to steer it."""

    root: Path
    run: str
    cycle: str = CYCLE
    wave: str = "W-01"
    stories: list = field(default_factory=list)

    @property
    def integration(self) -> Path:
        return self.root / ".worktrees" / "_integration"

    def env(self, agent_type: str = IMPL) -> dict:
        return gate_project.env_with(self.root, agent_type)


def make(tmp_path, stories, wave: str = "W-01", deps=None, *, name: str = "proj") -> Wave:
    """The project with ``stories`` admitted into ``wave`` (by the plan
    closure's ``waves``, written by ``closure_update``)."""
    root, run = gate_project.make_project(Path(tmp_path) / name)
    ns = Wave(root=root, run=run, wave=wave)
    for story in stories:
        if story != STORY:
            _story_file(root, story, cycle=ns.cycle, deps=(deps or {}).get(story))
    if deps and STORY in deps and STORY in stories:
        _add_deps(root, STORY, deps[STORY])
    _place(root, ns.cycle, wave, stories)
    for story in stories:
        if story != STORY:
            _admit(root, ns.cycle, story, run)
    ns.stories = list(stories)
    return ns


def _add_deps(root, story: str, wanted: list[str]) -> None:
    """Add a ``depends_on`` line to an already-written story file."""
    path = next((Path(root) / ".factory" / "stories").glob(f"*/{story}.md"))
    text = path.read_text()
    line = "depends_on: [" + ", ".join(f'"{one}"' for one in wanted) + "]"
    if "depends_on:" not in text:
        text = text.replace("kind: fix", f"kind: fix\n{line}", 1)
        path.write_text(text)


def _place(root, cycle: str, wave: str, stories: list) -> None:
    from vsdd.state.cycles import closure_update

    def mutate(record: dict) -> None:
        # the fixture owns the plan closure's waves: the loader's seeding
        # (w1) is replaced, so the wave under test is the only one
        record["waves"] = {wave: list(stories)}

    closure_update(root, cycle, "plan", "", mutate)


def _story_file(root, story: str, *, cycle: str, deps=None) -> None:
    epic = f"E-{story[2:].split('.', 1)[0]}" if story.startswith("S-") else "E-1"
    rel = root / ".factory" / "stories" / epic / f"{story}.md"
    rel.parent.mkdir(parents=True, exist_ok=True)
    extras = ""
    if deps:
        extras += "depends_on: [" + ", ".join(f'"{one}"' for one in deps) + "]\n"
    rel.write_text(
        STORY_TEMPLATE.format(ident=story, title=f"Story {story}", cycle=cycle,
                               criticality="medium", extras=extras),
        encoding="utf-8",
    )


def _admit(root, cycle: str, story: str, run: str) -> None:
    from vsdd.state import admission

    admission.admit(root, cycle=cycle, story=story, run=run, admitted_by=run)


def deliver(ns: Wave, story: str, files: dict[str, str] | None = None, *, message: str = "") -> str:
    """Merge the story branch into the integration branch (``develop``, in
    the project root, local mode) and set ``delivery.merged_sha`` by
    ``closure_update``. Answers the merged head."""
    from vsdd.state import worktrees
    from vsdd.state.cycles import closure_update
    from vsdd.state.store import git

    tree = worktrees.story_path(ns.root, story)
    for relative, text in (files or {}).items():
        path = tree / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    branch = worktrees.branch_name(None, story)
    _git(tree, "add", "-A")
    _git(tree, "commit", "-q", "--allow-empty", "-m", message or f"deliver {story}")
    # squash the story into develop in the root worktree, which sits on it
    _git(ns.root, "merge", "--squash", branch)
    _git(ns.root, "commit", "-q", "--allow-empty", "-m", message or f"merge {story}")
    merged = git(ns.root, "rev-parse", "HEAD").strip()

    def mutate(record: dict) -> None:
        record.setdefault("delivery", {})["merged_sha"] = merged

    closure_update(ns.root, ns.cycle, "story", story, mutate)
    return merged


def scenarios(ns: Wave, ids: list[str], *, contracts=None, must_pass=None) -> None:
    """Real holdout-scenario artifacts the rotation can load."""
    contracts = contracts or {}
    must_pass = must_pass or set()
    for ident in ids:
        path = ns.root / ".factory" / "holdout" / f"{ident}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        listed = ", ".join(f'"{one}"' for one in contracts.get(ident, []))
        path.write_text(
            "\n".join(
                [
                    "---",
                    f"id: {ident}",
                    f'title: "Scenario {ident}"',
                    "status: active",
                    f"contracts: [{listed}]",
                    f"must_pass: {'true' if ident in must_pass else 'false'}",
                    "---",
                    "",
                    f"The scenario {ident} exercises the wave.",
                    "",
                ]
            ),
            encoding="utf-8",
        )


def _git(tree, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=tree, capture_output=True, text=True)
    if done.returncode != 0:
        raise AssertionError(f"git {args} failed: {done.stderr}")
    return done.stdout


# --------------------------------------------------------------- stand-ins ---


def schedule_stub(monkeypatch, *, move=None, wave_scenarios=None) -> types.ModuleType:
    """N1 (P4) stood in through ``sys.modules``: ``vsdd.gates.schedule``."""
    module = types.ModuleType("vsdd.gates.schedule")

    def _move(root, cycle, wave, stories):
        if move is None:
            return wave
        return move(root, cycle, wave, stories)

    def _scenarios(root, cycle, wave):
        if wave_scenarios is None:
            return []
        return list(wave_scenarios(root, cycle, wave))

    module.move_stories = _move
    module.wave_scenarios = _scenarios
    monkeypatch.setitem(sys.modules, "vsdd.gates.schedule", module)
    return module


class _Part:
    def __init__(self, name: str):
        self.name = name


class Verdict:
    """A stand-in ``TestVerdict`` (P3): new, failed, inherited, flaky, rerun."""

    def __init__(self, *, new=(), failed=(), inherited=(), flaky=(), rerun=(), note=""):
        self.new = list(new)
        self.failed = list(failed)
        self.inherited = list(inherited)
        self.flaky = list(flaky)
        self.rerun = rerun
        self.note = note


class _FindingVerdict:
    def __init__(self, *, failed=(), new=(), note=""):
        self.failed = list(failed)
        self.new = list(new)
        self.note = note


def baseline_stub(monkeypatch, *, judge_tests=None, judge_findings=None, load=None,
                  baseline_error=False) -> types.ModuleType:
    """N2 (P3) stood in through ``sys.modules``: ``vsdd.gates.baseline``.

    ``judge_tests(part, first, second=None, *, reference=None, own=...,
    exit_code=None)``
    answers ``_Verdict(new, flaky, inherited, rerun, note)`` from the stub's
    rule, default: a test whose identity holds ``new`` is new, one holding
    ``flaky`` is flaky, everything else inherited and passing. The wave's
    suite hands the judge the suite's present status (the fourth round's
    (Y3)); the stub accepts it and answers from its rule as before.
    """
    module = types.ModuleType("vsdd.gates.baseline")

    class BaselineError(Exception):
        pass

    module.BaselineError = BaselineError

    class _Baseline:
        def __init__(self):
            self.parts = {"tests": _Part("tests"), "lint": _Part("lint")}

    def _load(root, cycle):
        if baseline_error:
            raise BaselineError("the stub's record is broken")
        if load is not None:
            return load(root, cycle)
        return _Baseline()

    def _judge_tests(part, first, second=None, *, reference=None, own=frozenset(),
                     exit_code=None):
        if judge_tests is not None:
            return judge_tests(part, first, second, reference=reference, own=own)
        new = [one for one in first if "new" in one]
        flaky = [one for one in first if "flaky" in one]
        inherited = [one for one in first if one not in new + flaky]
        return Verdict(new=new, flaky=flaky, inherited=inherited)

    def _judge_findings(part, *, exit_code, now=None):
        if judge_findings is not None:
            return judge_findings(part, exit_code=exit_code, now=now)
        return _FindingVerdict()

    module.load = _load
    module.Baseline = _Baseline
    module.judge_tests = _judge_tests
    module.judge_findings = _judge_findings

    def _read_sarif(path, tree):
        return []

    def _sarif_relative(config, key):
        return ""

    module.read_sarif = _read_sarif
    module.sarif_relative = _sarif_relative
    # Stood in on both roads a consumer may take (the review's finding 21
    # part 2): ``from . import baseline`` takes the package attribute the real
    # import set, and sys.modules is the fallback.
    import vsdd.gates

    monkeypatch.setattr(vsdd.gates, "baseline", module, raising=False)
    monkeypatch.setitem(sys.modules, "vsdd.gates.baseline", module)
    return module


def job_context(root, **args) -> "object":
    """A real :class:`vsdd.gates.jobs.JobContext` for an in-process ``work``."""
    import time

    from vsdd.config import load
    from vsdd.gates.jobs import JobContext

    key = args.setdefault("key", "wave0000testing00")
    log = Path(root) / ".factory" / "local" / "jobs" / f"{key}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.touch()
    return JobContext(
        root=Path(root),
        key=key,
        args=args,
        config=load(Path(root) / ".factory" / "factory.toml"),
        log=log,
        deadline=time.monotonic() + 3600.0,
        guard={"pgid": None},
        limit_seconds=3600,
    )


def set_keys(root, section: str, **keys) -> None:
    from tests.unit._repo import set_keys as _set

    _set(root, section, **keys)
