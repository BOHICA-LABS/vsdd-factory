"""The settlement of ``amend`` and ``open-spike``, the story's hold and its
refusals (plan widen/wave-2/survey-story.md sections 3.1, 5.1, 5.2, 7; rows
1, 2 and 7 of the plan's ordinary use; findings P3OPS-14 parts 1 and 2,
widen-cycles-r4-C2-1).

The M3 remedy is run through the store API the ``spike`` commands front:
the command's own asker establishment is spike-bounds' and registers-spikes'
covered ground (the plan's section 6 marks no cross test here); what this
file proves is that the command line M3 prints — the spike's name, the
request body's first line, the release — is the one that ends the hold.
"""

from __future__ import annotations

import json
import re

import pytest

from . import story_ready
from .story_ready import make_project as make_story_project
from .state_fixtures import make_project
from vsdd.state import decisions, requests
from vsdd.state.decisions import decision_open, settle_decision
from vsdd.state.store import StoreRefused

STORY = "S-9.01"
STORY_CYCLE = "c-1"  # the story-ready project's cycle
PLAIN_CYCLE = "product-1"  # the plain fixture's cycle

# The fixture's fixed stamps: the request's received stamp is the real
# now_stamp(), so the close-times around it are far on either side.
_BEFORE = "2020-01-01T00:00:00Z"
_AFTER = "2040-01-01T00:00:00Z"
# The two settlements of test_hold, distinct past stamps: a request is keyed
# on (cycle, decision, received), so two settles in one second are one.
_FIRST = "2026-11-20T10:00:00Z"
_SECOND = "2026-11-20T10:05:00Z"


def _env(root, session=story_ready.SESSION):
    key = story_ready.write_caller(root, session_id=session)
    from pathlib import Path

    return {"HOME": str(Path(root).parent), "VSDD_CALLER": key}


def _survey(root, environ, subject=STORY):
    code, out, err = story_ready.run_vsdd(
        root, "survey", "story", "--subject", subject, "--json", environ=environ
    )
    return code, (json.loads(out) if out else {}), err


def _open_blocked(root, story: str = STORY, cycle: str = STORY_CYCLE,
                  reason: str = "spike_limit", packet: str = "# blocked\n") -> None:
    decision_open(
        root, cycle=cycle, kind="blocked", packet=packet, subject=story, reason=reason,
    )


def _request(root, needle: str) -> dict:
    found = [item for item in requests.requests_list(root) if item["id"] == needle]
    assert found, f"no request {needle}"
    return found[0]


def _an_hour_after(root, request_id: str) -> str:
    """One hour after the request's received stamp: a stamp the amended
    specification's approval can carry, after the request's (the routes
    file's helper, for the settlement here too)."""
    from datetime import datetime, timedelta, timezone

    received = _request(root, request_id)["received"]
    moment = datetime.strptime(received, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    return (moment + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _marker() -> dict:
    return {
        "session_id": story_ready.SESSION,
        "agent_id": "agent-runner-1",
        "agent_type": "vsdd-factory:spike-runner",
    }


def _open_and_close(root, name: str, question: str, *, closed: str | None = None,
                    run_id: str = "", attempt: int = 1) -> None:
    """The remedy's two halves at the store: the named spike opened with the
    question the story step asks (the hook-written ``needs_spike`` record,
    through the real step store) and closed with its finding; ``closed``
    stamps the verdict for the D10 comparison with the request's received.
    The spike-bounds admission records the ``spike open`` command fronts are
    another unit's and are not on this tree yet (the plan's section 6 marks
    no cross test here)."""
    from vsdd.config import load
    from vsdd.state import steps as steps_store
    from vsdd.state.gitrun import git
    from vsdd.state.spikes import spike_close, spike_open

    config = load(root / ".factory" / "factory.toml")
    step = ""
    if run_id:
        head = git(root, "rev-parse", "HEAD")
        result = {
            "step": {"run": run_id, "name": "spike-hunt", "workflow": "story",
                     "subject": STORY, "attempt": attempt, "method": "tdd"},
            "status": "needs_spike",
            "summary": "the step asks for a spike",
            "head": head,
            "artifacts": [],
            "gates": [],
            "data": {},
            "spike_request": {"question": question, "why_blocking": "the step cannot continue without the answer", "kind": "experiment"},
            "agent_type": "vsdd-factory:implementer",
        }
        steps_store.store_step(root, result, "implementer", head)
        step = f"story/{STORY}/spike-hunt.{attempt}"
    from vsdd.state.spikes import SpikeRefused

    try:
        reply = spike_open(
            root, run_id=run_id, step=step, question_file=None,
            name=name, ref="", asker_type="", config=config, marker=_marker(),
        )
    except SpikeRefused as exc:
        # Without the worktree maker (survey-build, 3) the opening names the
        # person's git remedy; the person's command is run, the next open
        # adopts the worktree.
        if exc.code != "worktree_not_built":
            raise
        match = re.search(r"git worktree add .+?(?= in the project root)", str(exc))
        assert match, str(exc)
        import shlex

        command = shlex.split(match.group(0))
        git(root, *command[1:])
        reply = spike_open(
            root, run_id=run_id, step=step, question_file=None,
            name=name, ref="", asker_type="", config=config, marker=_marker(),
        )
    finding = {
        "ledger_id": reply["ledger_id"],
        "question": (reply.get("entry") or {}).get("question", question),
        "verdict": "answered",
        "answer": "measured in the spike: the suspicion does not hold",
        "method": "probe",
        "evidence": [],
        "confidence": 1,
        "cached": False,
    }
    spike_close(root, name=name, finding=finding, config=config, marker=_marker(),
                now=closed)


def test_spike(tmp_path):
    """Row 1: open-spike settled, the survey refused with M3, and after the
    spike is closed the story runs."""
    root = make_story_project(tmp_path)
    code, data, err = _survey(root, _env(root))
    assert code == 0, err  # the story runs before anything blocks
    run_id = data["run_id"]
    _open_blocked(root, packet="# blocked: the spike limit\n")
    settle_decision(
        root, "blocked.S-9.01", "open-spike", [("name", "cache-infra")],
        "the step needs one more spike", story_ready.SESSION,
    )
    held = _request(root, "CR-001")
    assert held["status"] == "active" and held["kind"] == "spike"
    assert held["spike"] == "cache-infra"
    code, data, err = _survey(root, _env(root))
    assert code == 1
    message = data["error"]
    assert message.startswith("story S-9.01 waits on spike cache-infra: ")
    assert "/vsdd-factory:spike open cache-infra -- " in message
    # The mission after `--` is the settlement note (WR-survey-story-6):
    # the body's Decision header never is.
    mission = message.split("-- ", 1)[1]
    assert mission == "the step needs one more spike"
    assert "Decision blocked.S-9.01@c-1" not in mission
    assert run_id, "the story run that asked is the spike's asker"
    _open_and_close(root, "cache-infra", message.split("-- ", 1)[1], run_id=run_id,
                    closed=_AFTER)
    code, data, err = _survey(root, _env(root))
    assert code == 0, err  # the spike is closed: the story runs
    assert data["ok"] is True
    assert _request(root, "CR-001")["status"] == "done"


def _plan_checkpoint(root) -> None:
    """The plan frame's survey and checkpoint over the project, through the
    real commands: the checkpoint's closure step runs the plan frame's own
    D10 (surveys.plan.checkpoint_closure), which settles the amendment
    request (WR-survey-story-1) — no hand-set request here."""
    import json

    environ = _env(root)
    code, out, err = story_ready.run_vsdd(root, "survey", "plan", "--json", environ=environ)
    assert code == 0, err or out
    run_id = json.loads(out)["run_id"]
    code, out, err = story_ready.run_vsdd(
        root, "checkpoint", "plan", "--run", run_id, "--json", environ=environ
    )
    assert code == 0, err or out


def test_amend(tmp_path):
    """Row 2: amend settled, the survey refused naming the amendment, and a
    done request holds no story (D2: the hold reads requests)."""
    from vsdd.state.surveys.settle import hold

    root = make_story_project(tmp_path)
    code, data, err = _survey(root, _env(root))
    assert code == 0, err
    first_run = data["run_id"]
    decision_open(
        root, cycle=STORY_CYCLE, kind="spec-gap", subject=STORY,
        packet="Gap: the spec is silent on X.\n",
    )
    settle_decision(root, "spec-gap.S-9.01", "amend", [], "fix the gap", story_ready.SESSION)
    held = _request(root, "CR-001")
    assert held["status"] == "active" and held["kind"] == "amendment"
    code, data, err = _survey(root, _env(root))
    assert code == 1
    assert data["error"] == (
        "story S-9.01 waits on amendment CR-001: /vsdd-factory:feature --amend"
    )
    # The plan's checkpoint marks the request done once the cycle's own spec
    # decision was approved after the request's received (the frame's D10,
    # run here through the real plan survey and checkpoint over the
    # story-ready product cycle); the request is the truth, so a done one
    # holds nothing. The approval is stamped an hour after the request's
    # received — the frame's stamps carry one second, and a same-second
    # approval is not after it. The story run's lock is live — in the real
    # flow its own checkpoint ended it — so the test releases it before the
    # plan frame.
    from vsdd.state.digests import spec_digest
    from vsdd.state.locks import lock_release

    digest, files = spec_digest(root)
    decision_open(
        root, cycle=STORY_CYCLE, kind="spec",
        packet="# the amended specification", digest=digest, files=files,
    )
    settle_decision(
        root, f"spec@{STORY_CYCLE}", "approve", [], "the amended spec",
        story_ready.SESSION, now=_an_hour_after(root, "CR-001"),
    )
    lock_release(root, run=first_run)
    _plan_checkpoint(root)
    assert _request(root, "CR-001")["status"] == "done"
    assert hold(root, STORY_CYCLE, STORY) is None
    code, data, err = _survey(root, _env(root))
    assert code == 0, err


def test_hold_busy_lock_is_exit_one(tmp_path):
    """WR-survey-story-3: with ``flush.lock`` held by another process, the
    hold's reconcile raises ``StoreBusy`` and the survey exits 1 naming it,
    writing nothing."""
    import subprocess
    import sys

    from vsdd.state.surveys.settle import hold
    from vsdd.state.store import StoreBusy

    root = make_story_project(tmp_path)
    code, data, err = _survey(root, _env(root))
    assert code == 0, err
    lock = root / ".factory" / "local" / "flush.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    holder = subprocess.Popen(
        [sys.executable, "-c",
         "import fcntl, sys, time; f = open(sys.argv[1], 'a+'); "
         "fcntl.flock(f, fcntl.LOCK_EX); print('held', flush=True); time.sleep(30)",
         str(lock)],
        stdout=subprocess.PIPE, text=True,
    )
    try:
        assert holder.stdout.readline().strip() == "held"

        def requests_listing():
            directory = root / ".factory" / "requests"
            return sorted(entry.name for entry in directory.iterdir()) \
                if directory.is_dir() else []

        def runs_listing():
            directory = root / ".factory" / "local" / "runs"
            return sorted(entry.name for entry in directory.iterdir()) \
                if directory.is_dir() else []

        before = (requests_listing(), runs_listing())
        with pytest.raises(StoreBusy):
            hold(root, STORY_CYCLE, STORY)
        code, data, err = _survey(root, _env(root))
        assert code == 1
        assert data["error"].startswith("the story's requests cannot be read: ")
        assert "flush.lock" in data["error"]
        # Nothing written: no request and no run record appeared.
        assert (requests_listing(), runs_listing()) == before
    finally:
        holder.kill()
        holder.wait()


def test_mission_without_note(tmp_path):
    """M3's mission with no settlement note (WR-survey-story-6): the
    packet's first line that is not a heading."""
    root = make_story_project(tmp_path)
    code, data, err = _survey(root, _env(root))
    assert code == 0, err
    _open_blocked(
        root, packet="# blocked: the spike limit\n\nWhy: the cache never warms.\n"
    )
    settle_decision(
        root, "blocked.S-9.01", "open-spike", [("name", "cache")], "", story_ready.SESSION
    )
    code, data, err = _survey(root, _env(root))
    assert code == 1
    mission = data["error"].split("-- ", 1)[1]
    assert mission == "Why: the cache never warms."


def test_remedy(tmp_path):
    """The remedy command M3 names, run as the refused caller: it opens the
    named spike; the closed spike's verdict, recorded after the request's
    received, marks the request done and the story is released."""
    root = make_story_project(tmp_path)
    code, data, err = _survey(root, _env(root))
    assert code == 0, err
    run_id = data["run_id"]
    _open_blocked(root, packet="# blocked: the step needs more spikes\n")
    settle_decision(
        root, "blocked.S-9.01", "open-spike", [("name", "slow-start")],
        "the step needs one more spike", story_ready.SESSION,
    )
    code, data, err = _survey(root, _env(root))
    assert code == 1
    message = data["error"]
    assert "/vsdd-factory:spike open slow-start -- " in message
    _open_and_close(root, "slow-start", message.split("-- ", 1)[1], run_id=run_id,
                    closed=_AFTER)
    code, data, err = _survey(root, _env(root))
    assert code == 0, err
    assert _request(root, "CR-001")["status"] == "done"


def test_hold(tmp_path):
    """D2 by hand: no request; an active one naming another story; an
    active one naming this story; a spike closed before the request's
    received; one closed after it; a done request."""
    from vsdd.state.locks import lock_scope, run_begin
    from vsdd.state.surveys.settle import hold

    root = make_project(tmp_path)
    begun = run_begin(
        root, scope=lock_scope(root), workflow="story", subject=STORY,
        session=story_ready.SESSION, cycle=PLAIN_CYCLE,
    )
    run_id = begun["run"]["id"]
    _open_blocked(root, cycle=PLAIN_CYCLE)
    # No request: nothing holds.
    assert hold(root, PLAIN_CYCLE, STORY) is None
    settle_decision(
        root, "blocked.S-9.01", "open-spike", [("name", "cache")], "",
        story_ready.SESSION, now=_FIRST,
    )
    # Active and naming this story.
    assert hold(root, PLAIN_CYCLE, STORY) == {
        "request": "CR-001", "decision": "blocked.S-9.01", "spike": "cache",
    }
    # Active but naming another story.
    assert hold(root, PLAIN_CYCLE, "S-9.02") is None
    # The spike closed before the request's received: the request stands
    # active, and the story is held still (CY D10).
    _open_and_close(
        root, "cache", "does the cache invalidate?", closed=_BEFORE, run_id=run_id
    )
    assert hold(root, PLAIN_CYCLE, STORY)["request"] == "CR-001"
    # Re-settled to a new request, whose spike closes after the request's
    # received: the story is released. The re-settlement drops the older
    # active request of the same decision.
    _open_blocked(root, cycle=PLAIN_CYCLE, packet="# blocked once more\n")
    settle_decision(
        root, "blocked.S-9.01", "open-spike", [("name", "cache-two")], "",
        story_ready.SESSION, now=_SECOND,
    )
    assert _request(root, "CR-001")["status"] == "dropped"
    assert hold(root, PLAIN_CYCLE, STORY) == {
        "request": "CR-002", "decision": "blocked.S-9.01", "spike": "cache-two",
    }
    _open_and_close(
        root, "cache-two", "does the cache invalidate twice?", closed=_AFTER,
        run_id=run_id, attempt=2,
    )
    # The hold's reconcile marks the request done: the story is released.
    assert hold(root, PLAIN_CYCLE, STORY) is None
    assert _request(root, "CR-002")["status"] == "done"


def test_refused(tmp_path):
    """Row 7: ``name=`` that is no spike name refuses ``bad_name`` with
    nothing written; a second settlement is the store's ``not_open``."""
    root = make_project(tmp_path)
    for index, bad in enumerate(("a" * 49, "a.b", "../x", "with space")):
        story = f"S-{index + 1}.01"
        _open_blocked(root, story=story, cycle=PLAIN_CYCLE)
        with pytest.raises(StoreRefused) as exc:
            settle_decision(
                root, f"blocked.{story}", "open-spike", [("name", bad)], "",
                story_ready.SESSION,
            )
        assert exc.value.code == "bad_name"
    assert requests.requests_list(root) == []
    # The store's not_open: a second settlement of a settled decision.
    _open_blocked(root, cycle=PLAIN_CYCLE)
    settle_decision(root, "blocked.S-9.01", "retry", [], "", story_ready.SESSION)
    settled = decisions.decision_read(root, "blocked.S-9.01")
    assert settled["status"] == "approved"
    with pytest.raises(StoreRefused) as exc:
        settle_decision(
            root, "blocked.S-9.01", "open-spike", [("name", "cache")], "",
            story_ready.SESSION,
        )
    assert exc.value.code == "not_open"
    assert requests.requests_list(root) == []


def test_sync_fault(tmp_path, monkeypatch):
    """5.1: a ``settlement_sync`` fault leaves the settlement standing; the
    next reconcile writes the request."""
    root = make_project(tmp_path)
    _open_blocked(root, cycle=PLAIN_CYCLE)
    calls = {"n": 0}

    def faulty_sync(project, cycle, record):
        calls["n"] += 1
        raise StoreRefused("busy", "flush.lock is held by another process")

    monkeypatch.setattr(requests, "settlement_sync", faulty_sync)
    settled = settle_decision(
        root, "blocked.S-9.01", "open-spike", [("name", "cache")], "", story_ready.SESSION
    )
    monkeypatch.undo()
    assert settled["status"] == "approved"
    assert calls["n"] == 1
    assert requests.requests_list(root) == []
    # The next reconcile writes the request, once.
    assert requests.requests_reconcile(root, PLAIN_CYCLE) == ["CR-001"]
    assert requests.requests_reconcile(root, PLAIN_CYCLE) == []


def test_kill(tmp_path, monkeypatch):
    """5.2: a kill between the record and the request leaves a settled
    decision with no request; the next survey's hold writes it, once."""
    root = make_story_project(tmp_path)
    _survey(root, _env(root))
    _open_blocked(root)
    from vsdd.state.store import StoreError
    from vsdd.state.surveys.settle import hold

    def killed_sync(project, cycle, record):
        raise StoreError("killed", "the process died between the two writes")

    monkeypatch.setattr(requests, "settlement_sync", killed_sync)
    settle_decision(
        root, "blocked.S-9.01", "open-spike", [("name", "cache")], "", story_ready.SESSION
    )
    monkeypatch.undo()
    assert decisions.decision_read(root, "blocked.S-9.01")["status"] == "approved"
    assert requests.requests_list(root) == []
    held = hold(root, STORY_CYCLE, STORY)
    assert held == {"request": "CR-001", "decision": "blocked.S-9.01", "spike": "cache"}
    assert _request(root, "CR-001")["received"]
    assert requests.requests_reconcile(root, STORY_CYCLE) == []  # once


def test_corrupt(tmp_path):
    """5.1: a request file that does not validate is the survey's exit 1,
    naming the file."""
    root = make_story_project(tmp_path)
    _survey(root, _env(root))
    _open_blocked(root)
    settle_decision(
        root, "blocked.S-9.01", "open-spike", [("name", "cache")], "", story_ready.SESSION
    )
    path = root / ".factory" / "requests" / "CR-001.md"
    path.write_text("---\nid: \"CR-001\"\nstatus: \"nonsense\"\n---\n\nbody\n", encoding="utf-8")
    code, data, err = _survey(root, _env(root))
    assert code == 1
    assert "CR-001.md" in data["error"]

@pytest.fixture(autouse=True)
def plan_review_ok_local(monkeypatch):
    """Module-local twin of survey_plan_project.plan_review_ok
    (WR-survey-build-4): the close is the verdict's; these tests stand the
    plan/spec/ingest/feature review verdict in converged so the close
    mechanics are what each test exercises. "scenarios" keeps the real
    verdict (RS P9 b)."""
    import vsdd.state as state_pkg
    from vsdd.state import verdicts as _verdicts

    real = _verdicts.verdict
    converged = {"outcome": "converged", "reason": "clean", "head": "h0",
                 "blocking": [], "advisory": [], "deferred": [],
                 "dismissed": [], "coverage_missing": []}

    def fake(project, subject, workflow="story", **_waivers):
        if workflow in ("plan", "spec", "ingest", "feature") and subject != "scenarios":
            return dict(converged, subject=subject)
        return real(project, subject, workflow=workflow)

    _verdicts.verdict = fake
    yield
    _verdicts.verdict = real
    # ORCH-263, the form the seven repairs of widen-origin-refusals-r4
    # gave the copies on that unit's lines: a read of
    # ``vsdd.state.verdict`` while the fake stood materialized the flat
    # name on the package, where it would outlive the test and stand for
    # a later test of another file in the same process; the fake is
    # lifted here (WB-origin-refusals-r4-1).
    state_pkg.__dict__.pop("verdict", None)


