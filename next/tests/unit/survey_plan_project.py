"""The project builder the survey-plan tests start from (plan
widen/wave-2/survey-plan.md section 2).

Real stores throughout: ``state_fixtures.make_project`` runs S1's real
``init`` and opens one product cycle; the brief and spec decisions are
opened and settled through the record stores; a step record is written
through ``steps.store_step``; a stage entry through ``cycles.closure_update``.
Free text rides percent-encoded, as the prelude sends it.
"""

from __future__ import annotations
import base64
import pytest
from pathlib import Path

from ._repo import set_keys
from . import state_fixtures
from .state_fixtures import CYCLE, git_env, open_cycle, spec_file  # noqa: F401
from .story_ready import run_vsdd, write_caller

SESSION_ID = "sess-survey-plan"


def make(tmp_path, *, cycle: str = CYCLE, brief: bool = True,
         with_cycle: bool = True) -> Path:
    """One open product cycle with the brief approved: what every frame
    survey starts from. With ``brief=False`` the brief decision is left
    unsettled; with ``with_cycle=False`` no cycle is open."""
    root = state_fixtures.make_project(Path(tmp_path), )
    if brief:
        approve_brief(root, cycle)
    if not with_cycle:
        import shutil

        shutil.rmtree(root / ".factory" / "cycles" / cycle)
    return root


def approve_brief(root, cycle: str = CYCLE, session: str = SESSION_ID) -> None:
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.digests import digest

    files: list[str] = []
    file_digest = ""
    brief = root / ".factory" / "specs" / "product" / "brief.md"
    if brief.is_file():
        files = [".factory/specs/product/brief.md"]
        file_digest = digest(files, root=root)
    decision_open(root, cycle=cycle, kind="brief", packet="# the brief",
                  files=files, digest=file_digest)
    settle_decision(root, f"brief@{cycle}", "approve", [], "", session)


def release_baseline(root, version: str = "v1.2.0", cycle: str = "product-0") -> None:
    """A released cycle: the newest closed cycle with a version is the
    baseline ``baseline_of`` returns."""
    from vsdd.state.cycles import cycle_write

    cycle_write(
        root,
        {
            "id": cycle,
            "kind": "product",
            "title": "The release cycle",
            "route": "standard",
            "opened": "2026-11-01T08:00:00Z",
            "baseline": "",
            "request": "brief",
            "closed": "2026-11-02T08:00:00Z",
            "version": version,
        },
    )


def approve_spec(root, cycle: str = CYCLE, session: str = SESSION_ID,
                 *, standing: bool = False) -> None:
    """Open and approve the ``spec`` decision on the specification set as
    it stands."""
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.digests import spec_digest

    digest, files = spec_digest(root)
    cycle_id = "_standing" if standing else cycle
    decision_open(
        root, cycle=cycle_id, kind="spec",
        packet="# the specification", digest=digest, files=files,
    )
    settle_decision(root, f"spec@{cycle_id}", "approve", [], "", session)


def revise_spec(root, cycle: str = CYCLE, session: str = SESSION_ID,
                stage: str = "review") -> None:
    """Settle the cycle's open ``spec`` decision as ``revise``."""
    from vsdd.state.decisions import decision_open, settle_decision

    decision_open(root, cycle=cycle, kind="spec", packet="# the specification")
    settle_decision(
        root, f"spec@{cycle}", "revise", [("stage", stage)],
        f"redo {stage}", session,
    )


def open_brief_file(root, text: str = "# the brief\n\nWhat the product is.\n") -> Path:
    path = root / ".factory" / "specs" / "product" / "brief.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("---\ntitle: The brief\nstatus: draft\n---\n" + text,
                    encoding="utf-8")
    return path


def stage_entry(root, cycle: str, workflow: str, unit: str, stage: str,
                *, at: str, sha: str = "", artifacts=()) -> None:
    """One done stage entry, the way a checkpoint stores it."""
    from vsdd.state.cycles import closure_update

    def mutate(record: dict) -> None:
        record.setdefault("stages", {})[stage] = {
            "state": "done", "sha": sha, "artifacts": list(artifacts), "at": at,
        }

    closure_update(root, cycle, workflow, unit, mutate)


def step_record(root, run_id: str, name: str, *, workflow: str, subject: str = "",
                status: str = "done", attempt: int = 1, session: str = SESSION_ID,
                data=None, summary: str = "") -> dict:
    """One step record through the real store."""
    from vsdd.state import steps

    result = {
        "step": {"run": run_id, "name": name, "workflow": workflow,
                 "subject": subject, "attempt": attempt, "method": "tdd"},
        "status": status,
        "summary": summary or f"{name} {status}",
        "head": _head(root),
        "artifacts": [],
        "gates": [],
        "data": dict(data or {}),
    }
    if data is not None:
        result["data"] = data
    return steps.store_step(root, result, "clerk", result["head"])


def encode(text: str) -> str:
    """The prelude's ``enc()``: percent-encoded UTF-8."""
    return "".join(
        character if character.isalnum() and character.isascii()
        else "".join(f"%{byte:02X}" for byte in character.encode("utf-8"))
        for character in text
    )


def caller_key(root, session: str = SESSION_ID) -> str:
    return write_caller(root, session_id=session)


def vsdd(root, *args: str, key: str = "", session: str = SESSION_ID,
         tmp: Path | None = None) -> tuple[int, str, str]:
    environ = {"HOME": str(tmp or root)}
    if key:
        environ["VSDD_CALLER"] = key
    return run_vsdd(root, *args, environ=environ)


def _head(root) -> str:
    import subprocess

    done = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True,
        env=git_env(),
    )
    return done.stdout.strip() if done.returncode == 0 else ""


def set_base64_environ() -> dict:
    return {"VSDD_TEST_TIER": "opus:low"}


def encode_b64(text: str) -> str:
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def set_delivery_local(root) -> None:
    set_keys(root, "delivery", mode="local")


class probe_row:
    """One added row, registered after the lazy frame load and removed at
    teardown (WR-survey-plan-C2-2). Appending to ``surveys._ROWS`` before
    the first frame use loses the row — the load replaces the table — so
    this loads the tables first, then appends::

        with spp.probe_row("survey", "settle", "probe", fn) as probe:
            ...  # the survey sees the row; the teardown removes it
    """

    def __init__(self, table: str, after: str, name: str, fn) -> None:
        import vsdd.state.surveys as surveys

        self._surveys = surveys
        self._row = surveys.Row(table, after, name, fn)

    def __enter__(self):
        self._surveys.tables()  # the one lazy load, before anything appends
        self._surveys._ROWS.append(self._row)
        return self._row

    def __exit__(self, *_exc) -> None:
        self._surveys._ROWS.remove(self._row)


@pytest.fixture(autouse=True)
def plan_review_ok(monkeypatch):
    """WR-survey-build-4 (RS P9 a, P15): the frame close is the tool
    verdict's, so a frame whose project holds no review record is held.
    These tests exercise the close mechanics without review records: the
    plan, spec and feature review verdict stands in converged. A test that
    needs the real verdict re-patches it."""
    import vsdd.state as state_pkg
    from vsdd.state import verdicts

    real = verdicts.verdict
    converged = {"outcome": "converged", "reason": "clean", "head": "h0",
                 "blocking": [], "advisory": [], "deferred": [],
                 "dismissed": [], "coverage_missing": []}

    def fake(project, subject, workflow="story", **_waivers):
        # "scenarios" is the specification's second unit (RS P9 b): it keeps
        # the real verdict, so a test's exact stage list holds.
        if workflow in ("plan", "spec", "ingest", "feature") and subject != "scenarios":
            return dict(converged, subject=subject)
        return real(project, subject, workflow=workflow)

    # Own patch and restore, not the shared monkeypatch: a test's
    # monkeypatch.undo() (t9's) would undo this patch with its own.
    verdicts.verdict = fake
    yield
    verdicts.verdict = real
    # ORCH-263 (WB-origin-refusals-r4-1): a read of ``vsdd.state.verdict``
    # while the fake stood materialized the facade's flat name on the
    # package, where it outlives the test; drop it, so a later test of
    # another file resolves the real function again.
    state_pkg.__dict__.pop("verdict", None)
