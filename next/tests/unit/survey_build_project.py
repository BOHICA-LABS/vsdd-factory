"""The project builder the survey-build tests start from (plan
widen/wave-3/survey-build.md section 2).

On ``survey_plan_project``, ``story_ready``, ``state_fixtures`` and
``wave_project``. Real stores throughout; every project lives under
``tmp_path``.
"""

from __future__ import annotations
import subprocess
from pathlib import Path

from .story_ready import make_project as _story_ready_project
from .story_progress import STORY, CYCLE  # noqa: F401
from .survey_plan_project import (  # noqa: F401
    approve_brief, approve_spec, caller_key, encode, stage_entry, step_record,
)

SESSION = "sess-survey-build"

VERSION = "1.2.1"
TAG = "v1.2.0"


def make(tmp_path, *, story: str = STORY, cycle: str = CYCLE) -> Path:
    """The story-ready project: brief and spec approved, one open product
    cycle, the story file on disk."""
    return _story_ready_project(Path(tmp_path), story=story, cycle=cycle)


def plan_waves(root, waves: dict[str, list[str]], cycle: str = CYCLE,
               *, closed: bool = True) -> None:
    """Write the plan closure's waves (D5's reader) and close the plan
    unit, which a wave survey's plan_ready row needs."""
    from vsdd.state.cycles import closure_update

    def mutate(record: dict) -> None:
        record["waves"] = dict(waves)

    closure_update(root, cycle, "plan", "", mutate)
    stage_entry(root, cycle, "plan", "", "schedule", at="2026-11-20T08:00:00Z")
    if closed:
        closure_update(
            root, cycle, "plan", "",
            lambda record: record.update({"state": "closed",
                                          "closed": "2026-11-20T08:01:00Z"}),
        )


def wave_closed(root, wave: str, cycle: str = CYCLE, *, closed: bool = True) -> None:
    """The wave closure's ``closed`` mark, or its removal."""
    from vsdd.state.cycles import closure_update

    if closed:
        closure_update(
            root, cycle, "wave", wave,
            lambda record: record.update({"state": "closed",
                                          "closed": "2026-11-21T08:00:00Z"}),
        )
    else:
        from vsdd.state.cycles import closure_path

        closure_path(root, cycle, "wave", wave).unlink(missing_ok=True)


def admit(root, cycle: str = CYCLE, story: str = STORY,
          *, admitted_by: str = "plan") -> None:
    """The closure side of an admission, without the worktree: the surveys
    that take the lock admit through ``vsdd.state.admission.admit`` and cut
    the branch; the tests that need the worktree run the survey."""
    from vsdd.state.cycles import closure_update

    def mutate(record: dict) -> None:
        record["admitted_by"] = admitted_by
        record.setdefault("position", "ready")

    closure_update(root, cycle, "story", story, mutate)


def deliver(root, cycle: str = CYCLE, story: str = STORY, *, head: str = "",
            patch_id: str = "patch-1", base: str = "", extra: dict | None = None,
            merged_sha: str = "merged-1") -> None:
    """A delivered story closure, with the delivery keys a wait or a descope
    reads."""
    from vsdd.state.cycles import closure_update

    def mutate(record: dict) -> None:
        delivery = record.setdefault("delivery", {})
        delivery.update({
            "merged_sha": merged_sha,
            "head": head,
            "patch_id": patch_id,
            "base": base or delivery.get("base", ""),
        })
        delivery.update(extra or {})
        record["position"] = "delivered"

    closure_update(root, cycle, "story", story, mutate)


def await_merge(root, cycle: str = CYCLE, story: str = STORY, *, detail: str = "",
                needs_person: str = "configured", patch_id: str = "patch-1",
                dependencies: list[str] | None = None, at: str = "",
                pr: str = "", head: str = "abc123") -> None:
    """The closure of a delivery that waits: the keys RS P3's first bullet
    lists, written by one ``closure_update``."""
    deliver(root, cycle, story, patch_id=patch_id, head=head, merged_sha="",
            extra={
                "state": "awaiting_merge",
                "needs_person": needs_person,
                "detail": detail,
                "at": at,
                "dependencies": list(dependencies or []),
                "pr": pr,
            })


def head_of(root) -> str:
    done = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root,
                          capture_output=True, text=True)
    return done.stdout.strip()


def tag_at_head(root, name: str = TAG) -> None:
    subprocess.run(["git", "tag", "-a", name, "-m", name], cwd=root,
                   capture_output=True, text=True, check=True)


def open_hotfix(root, version: str = VERSION, tag: str = TAG) -> str:
    """D3: the hotfix cycle, its id ``hotfix-<version>`` and its baseline
    the tag; the tag annotated at the current head. The cycle's request is
    a queued change request, as ``cycle_open`` requires of every non-product
    kind."""
    from vsdd.state.cycles import cycle_open
    from vsdd.state.requests import request_new

    queued = request_new(root, title="the hotfix request", body="A change request\n")
    tag_at_head(root, tag)
    cycle_id = f"hotfix-{version}"
    cycle_open(root, kind="hotfix", title="the hotfix",
               request=queued.get("id", "CR-001"), id=cycle_id, baseline=tag)
    return cycle_id


def close_cycle(root, cycle: str = CYCLE) -> None:
    """Mark the cycle closed through the store, as ``cycle_close`` would
    write it: no open product cycle remains (the hotfix world's premise)."""
    from vsdd.state.cycles import CYCLE_CAP, cycle_dir
    from vsdd.state.store import read_record, write_record

    path = cycle_dir(root, cycle) / "cycle.json"
    record = read_record(path, "cycle-record")
    record["closed"] = "2000-01-01T00:00:00Z"
    write_record(path, record, cap=CYCLE_CAP, schema="cycle-record")


def integration_tree(root, commit: str | None = None):
    """The integration worktree at ``commit`` (the head by default)."""
    from vsdd.state import worktrees

    return worktrees.set_integration(root, commit or head_of(root))


def vsdd(root, *args: str, key: str | None = None, home=None):
    """One ``vsdd`` call through the dispatcher, HOME outside the project:
    the state directory must not see the home's git configuration."""
    from tests.unit.story_ready import run_vsdd

    environ = {"HOME": str(home or Path(root).parent),
               "VSDD_CALLER": key or caller_key(root)}
    return run_vsdd(root, *args, environ=environ)


def stand_verdict(monkeypatch, stand_in) -> None:
    """Stand ``verdicts.verdict`` in and, through the same monkeypatch, the
    facade's flat name ``vsdd.state.verdict`` the code under test reads
    (``story_unit.tool_verdict``): the facade's ``__getattr__`` caches its
    first resolve, so a stand-in of the module name alone leaks into later
    readers of the process (widen-survey-build-r4-C1-6). The facade's name
    is registered first, while ``verdicts.verdict`` is still real: its
    recorded undo value is the facade's resolve of the real function, so
    monkeypatch's undo restores what a later reader gets."""
    import vsdd.state
    from vsdd.state import verdicts as verdicts_mod

    monkeypatch.setattr(vsdd.state, "verdict", stand_in, raising=False)
    monkeypatch.setattr(verdicts_mod, "verdict", stand_in, raising=False)


def gr_stand_in(monkeypatch, *, standing: dict | None = None,
                required: tuple = (), reviews: frozenset = frozenset(),
                review_rounds=None):
    """Stand the gate-release promise in for the verify and release closes
    (RS P2's shape). When ``vsdd.gates.gate_release`` is on the tree its
    functions are patched by attribute; while it is absent — gate-release is
    cut beside this unit — the test skips, naming the unit and the promise
    (E7, WR-survey-build-28: no whole module is installed in
    ``sys.modules``). Either way the tests state what the real gate does."""
    import pytest

    captured: dict = {}

    def _standing(project, cycle, *, head=""):
        captured["standing"] = (project, cycle, head)
        return dict(standing or {"ok": True, "error": "", "cycle": cycle,
                                 "sha": head, "base": "", "route": "standard",
                                 "required": (), "checks": {}, "out_of_date": [],
                                 "complete": True, "proven": [], "flaky": []})

    def _required(route):
        return required

    def _reviews(route):
        return reviews

    def _review_rounds(project, subject):
        captured["review_rounds"] = (project, subject)
        return list(review_rounds or [])

    try:
        from vsdd.gates import gate_release as GR
    except ImportError:
        pytest.skip(
            "gate-release (G6b) is not on the tree yet: the promise is RS P2 "
            "(the verify close's standing, proven and required checks)"
        )
    monkeypatch.setattr(GR, "standing", _standing, raising=False)
    monkeypatch.setattr(GR, "required", _required, raising=False)
    monkeypatch.setattr(GR, "reviews", _reviews, raising=False)
    monkeypatch.setattr(GR, "review_rounds", _review_rounds, raising=False)
    monkeypatch.setattr(GR, "DESIGN_CHECKS",
                        ("baseline", "formal", "perf", "ui", "flags"),
                        raising=False)
    return captured


class _NullMonkeys:
    """A monkeypatch-less stand-in for hand runs; the tests pass a real one."""

    def setattr(self, *a, **k):
        pass

    def setitem(self, *a, **k):
        pass

    def undo(self):
        pass


def sweeps_stand_in(monkeypatch=None, *, data=None):
    monkeypatch = monkeypatch or _NullMonkeys()
    """The gate-sweep promise (RS P9 c) stood in for the ``maintain`` close:
    ``sweep_data(project, run)`` and ``drop_run(project, run)``. Patched by
    attribute on the real module; while the module is absent the test skips,
    naming the unit and the promise (E7, WR-survey-build-28)."""
    import pytest

    calls: dict = {"dropped": []}

    def _sweep_data(project, run):
        return list(data or [])

    def _drop_run(project, run):
        calls["dropped"].append(run)

    try:
        from vsdd.gates import gate_sweep as GS
    except ImportError:
        pytest.skip(
            "gate-sweep is not on the tree yet: the promise is RS P9 c "
            "(the maintain close's sweep_data and drop_run, RG3 Q6)"
        )
    monkeypatch.setattr(GS, "sweep_data", _sweep_data, raising=False)
    monkeypatch.setattr(GS, "drop_run", _drop_run, raising=False)
    return calls
