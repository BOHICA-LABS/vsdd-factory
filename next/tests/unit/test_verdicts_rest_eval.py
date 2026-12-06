"""The evaluation file (``vsdd.state.evaluations``; plan widen wave-2
verdicts-rest.md 3.4): written once per content inside the holdout wall,
numbered, capped by the artifacts table, and committed by the real flush."""

from __future__ import annotations

import json
import pathlib
import subprocess

import pytest

from vsdd.policy import load as load_policy
from vsdd.state import commits as commits_module
from vsdd.state import evaluations, runs
from vsdd.state.store import StoreBusy, StoreCorrupt, StoreRefused

from . import story_ready, verdicts_rest_fixtures as support

SUBJECT = "S-9.01"


def _git(root, *args: str):
    proc = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    return proc.returncode, proc.stdout, proc.stderr


def _commit(root, message="work"):
    _git(root, "add", "-A")
    _git(root, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", message)
    return subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True
    ).stdout.strip()


def _walled_run(root, run_id=None):
    if run_id is None:
        run_id = runs.run_open(
            root, workflow="story", cycle="c-1", session="sess", subject=SUBJECT
        )["id"]
    support.store_pass(
        root, run_id, "", SUBJECT, method="review-story-diff",
        agent_type="vsdd-factory:scenario-reviewer",
        findings=[
            {
                "key": "holdout/HS-001.md#3: two readings",
                "title": "Ambiguous clause",
                "severity": "high",
                "category": "code",
                "scope": "unit",
                "owner": "product-owner",
                "location": {"path": ".factory/holdout/HS-001.md"},
                "spec_ref": "BC-1.00.001",
                "repro": "vsdd gate wave",
                "observed": "Two readings.",
                "expected": "One.",
            }
        ],
    )
    return run_id


def test_paths(tmp_path):
    """The evaluation file is written once, numbered one above every one
    there, and a second write of the same content is not written (3.4)."""
    root = story_ready.make_project(tmp_path)
    run = _walled_run(root)
    answer = evaluations.evaluation_write(
        root, cycle="c-1", workflow="story", subject=SUBJECT, run=run, commit="abc", seed=""
    )
    assert answer["written"] is True
    assert answer["walled"] == ["holdout/HS-001.md#3: two readings"]
    assert answer["scores"] == 0
    path = root / ".factory" / "holdout" / "evaluations" / "c-1" / f"story.{SUBJECT}-1.json"
    assert answer["path"] == str(path)
    content = json.loads(path.read_text(encoding="utf-8"))
    assert content["commit"] == "abc" and content["seed"] == ""
    assert content["scores"] == [] and content["symptoms"] == []
    assert content["walled_findings"][0]["key"] == "holdout/HS-001.md#3: two readings"

    # The newest file already holds this content: not written, its path.
    again = evaluations.evaluation_write(
        root, cycle="c-1", workflow="story", subject=SUBJECT, run=run, commit="abc", seed=""
    )
    assert again["written"] is False and again["path"] == str(path)

    # Different content: one above the highest number there.
    support.store_pass(
        root, run, "", SUBJECT, name="review-a-l1-p2", pass_=2,
        method="review-story-diff", agent_type="vsdd-factory:scenario-reviewer",
        findings=[
            {
                "key": "holdout/HS-002.md#1: late",
                "title": "Late", "severity": "high", "category": "code", "scope": "unit",
                "owner": "product-owner", "location": {"path": ".factory/holdout/HS-002.md"},
                "spec_ref": "", "repro": "", "observed": "o", "expected": "e",
            }
        ],
    )
    third = evaluations.evaluation_write(
        root, cycle="c-1", workflow="story", subject=SUBJECT, run=run, commit="abc", seed=""
    )
    assert third["written"] is True
    assert third["path"].endswith(f"story.{SUBJECT}-2.json")


def test_nothing_to_write(tmp_path):
    """No scores and no walled finding in the run's records: nothing to
    write, no path."""
    root = story_ready.make_project(tmp_path)
    run = runs.run_open(root, workflow="story", cycle="c-1", session="sess", subject=SUBJECT)
    support.store_pass(root, run["id"], "", SUBJECT)
    answer = evaluations.evaluation_write(
        root, cycle="c-1", workflow="story", subject=SUBJECT, run=run["id"]
    )
    assert answer == {"written": False, "path": "", "walled": [], "scores": 0}


def test_scores_joined(tmp_path):
    """The scores records of the row join their scores and symptoms, the
    last record winning a key of the walled findings."""
    root = story_ready.make_project(tmp_path)
    run = runs.run_open(root, workflow="wave", cycle="c-1", session="sess", subject="W-01")
    steps = __import__("vsdd.state.steps", fromlist=["store_step"])
    head = ""
    for index, satisfaction in enumerate((0.5, 0.9)):
        steps.store_step(
            root,
            {
                "step": {"run": run["id"], "workflow": "wave", "name": f"hs-eval-{index}",
                         "subject": "W-01", "attempt": 1, "method": "holdout-eval",
                         "loop": 1, "pass": 1},
                "status": "done", "summary": "", "head": head,
                "data": {
                    "scores": [{"scenario": "HS-001", "satisfaction": satisfaction,
                                "must_pass": True, "ran": True}],
                    "symptoms": [],
                },
            },
            "vsdd-factory:holdout-evaluator",
            head,
        )
    answer = evaluations.evaluation_write(
        root, cycle="c-1", workflow="wave", subject="W-01", run=run["id"]
    )
    assert answer["scores"] == 2 and answer["walled"] == []
    content = json.loads(
        (root / ".factory" / "holdout" / "evaluations" / "c-1" / "wave.W-01-1.json").read_text(
            encoding="utf-8"
        )
    )
    assert [entry["satisfaction"] for entry in content["scores"]] == [0.5, 0.9]
    # The subject is empty for a wave-level unit: the stem is the workflow.
    assert answer["written"] is True


def test_refusals(tmp_path):
    """An unsafe cycle or unit refuses ``unsafe_id``; a content over the
    row's cap refuses ``over_cap`` and writes nothing."""
    root = story_ready.make_project(tmp_path)
    run = _walled_run(root)
    with pytest.raises(StoreRefused) as exc:
        evaluations.evaluation_write(
            root, cycle="../elsewhere", workflow="story", subject=SUBJECT, run=run
        )
    assert exc.value.code == "unsafe_id"
    with pytest.raises(StoreRefused) as exc:
        evaluations.evaluation_write(
            root, cycle="c-1", workflow="story", subject="a b", run=run
        )
    assert exc.value.code == "unsafe_id"
    with pytest.raises(StoreRefused) as exc:
        evaluations.evaluation_write(
            root, cycle="c-1", workflow="story", subject=SUBJECT + ".é", run=run
        )
    assert exc.value.code == "unsafe_id"

    # Over the cap: several walled findings, every string inside the caps of
    # the finding schema (key 200, title 160, repro 800, observed 600,
    # expected 600), that together pass the evaluation's 24,000-byte cap.
    # One finding with a padded title would be refused by the store's
    # review-data rule before the evaluation is asked.
    run_two = runs.run_open(
        root, workflow="story", cycle="c-1", session="sess", subject=SUBJECT
    )["id"]
    support.store_pass(
        root, run_two, "", SUBJECT, name="review-big-l1-p1",
        method="review-story-diff", agent_type="vsdd-factory:scenario-reviewer",
        findings=[
            {
                "key": f"holdout/big.md#{n}: padded",
                "title": "Padded " + "x" * 150,
                "severity": "high", "category": "code", "scope": "unit",
                "owner": "product-owner", "location": {"path": ".factory/holdout/big.md"},
                "spec_ref": "", "repro": "r" * 800,
                "observed": "o" * 600, "expected": "e" * 600,
            }
            for n in range(1, 16)
        ],
    )
    with pytest.raises(StoreRefused) as exc:
        evaluations.evaluation_write(
            root, cycle="c-1", workflow="story", subject=SUBJECT, run=run_two
        )
    assert exc.value.code == "over_cap"
    # Nothing was written: the next free number there would have been 1.
    assert not (
        root / ".factory" / "holdout" / "evaluations" / "c-1" / f"story.{SUBJECT}-1.json"
    ).exists()


def test_no_overwrite(tmp_path):
    """A name that exists is never written again: the next content lands one
    above, and the file there keeps its bytes (5.3)."""
    root = story_ready.make_project(tmp_path)
    run = _walled_run(root)
    first = evaluations.evaluation_write(
        root, cycle="c-1", workflow="story", subject=SUBJECT, run=run, commit="abc"
    )
    assert first["written"] is True
    path_one = root / ".factory" / "holdout" / "evaluations" / "c-1" / f"story.{SUBJECT}-1.json"
    bytes_one = path_one.read_bytes()

    support.store_pass(
        root, run, "", SUBJECT, name="review-a-l1-p2", pass_=2,
        method="review-story-diff", agent_type="vsdd-factory:scenario-reviewer",
        findings=[
            {
                "key": "holdout/HS-002.md#1: late",
                "title": "Late", "severity": "high", "category": "code", "scope": "unit",
                "owner": "product-owner", "location": {"path": ".factory/holdout/HS-002.md"},
                "spec_ref": "", "repro": "", "observed": "o", "expected": "e",
            }
        ],
    )
    second = evaluations.evaluation_write(
        root, cycle="c-1", workflow="story", subject=SUBJECT, run=run, commit="abc"
    )
    assert second["written"] is True
    assert second["path"].endswith(f"story.{SUBJECT}-2.json")
    assert path_one.read_bytes() == bytes_one


def test_newest_corrupt(tmp_path):
    """A file there that fails its schema raises ``StoreCorrupt`` (3.4): the
    newest one is read to compare content before anything is written."""
    root = story_ready.make_project(tmp_path)
    run = _walled_run(root)
    first = evaluations.evaluation_write(
        root, cycle="c-1", workflow="story", subject=SUBJECT, run=run, commit="abc"
    )
    newest = pathlib.Path(first["path"])
    newest.write_text("{not json", encoding="utf-8")

    support.store_pass(
        root, run, "", SUBJECT, name="review-a-l1-p2", pass_=2,
        method="review-story-diff", agent_type="vsdd-factory:scenario-reviewer",
        findings=[
            {
                "key": "holdout/HS-002.md#1: late",
                "title": "Late", "severity": "high", "category": "code", "scope": "unit",
                "owner": "product-owner", "location": {"path": ".factory/holdout/HS-002.md"},
                "spec_ref": "", "repro": "", "observed": "o", "expected": "e",
            }
        ],
    )
    with pytest.raises(StoreCorrupt):
        evaluations.evaluation_write(
            root, cycle="c-1", workflow="story", subject=SUBJECT, run=run, commit="abc"
        )


def test_busy(tmp_path, monkeypatch):
    """A held ``flush.lock`` answers ``StoreBusy`` (5.2)."""
    import threading

    root = story_ready.make_project(tmp_path)
    run = _walled_run(root)
    from vsdd.state.store import locked

    started = threading.Event()
    release = threading.Event()

    def hold():
        with locked(root, "flush.lock", wait=10.0):
            started.set()
            release.wait(10.0)

    thread = threading.Thread(target=hold)
    thread.start()
    try:
        assert started.wait(10.0)
        monkeypatch.setattr(evaluations, "EVALUATION_LOCK_WAIT", 0.2)
        with pytest.raises(StoreBusy):
            evaluations.evaluation_write(
                root, cycle="c-1", workflow="story", subject=SUBJECT, run=run
            )
    finally:
        release.set()
        thread.join()


def test_cap_tie():
    """The cap is the artifacts table's ``max_bytes`` for the evaluation
    file, and the module constant ties to it (one home)."""
    table = load_policy("artifacts")
    assert evaluations.EVALUATION_CAP == 24_000
    assert table["holdout-evaluation"]["max_bytes"] == evaluations.EVALUATION_CAP


def test_flushes(tmp_path):
    """The real flush commits the evaluation file: it lives in the tracked
    state (``eval::flushes``)."""
    root = story_ready.make_project(tmp_path)
    run = _walled_run(root)
    answer = evaluations.evaluation_write(
        root, cycle="c-1", workflow="story", subject=SUBJECT, run=run
    )
    assert answer["written"] is True
    result = commits_module.flush(root, "evaluation file")
    assert result["state"] == "committed", result
    code, out, _err = _git(root / ".factory", "status", "--porcelain")
    assert out.strip() == "", (code, out)


def test_scores_owner(tmp_path):
    """R2's owner test in the evaluation too (WR-verdicts-rest-5): a scores
    record stored by an agent that is not the row's evaluator joins nothing,
    while the evaluator's own record is."""
    root = story_ready.make_project(tmp_path)
    run = runs.run_open(root, workflow="wave", cycle="c-1", session="sess", subject="W-01")
    steps = __import__("vsdd.state.steps", fromlist=["store_step"])

    def scores(name, agent_type, satisfaction):
        steps.store_step(
            root,
            {
                "step": {"run": run["id"], "workflow": "wave", "name": name,
                         "subject": "W-01", "attempt": 1, "method": "holdout-eval",
                         "loop": 1, "pass": 1},
                "status": "done", "summary": "", "head": "",
                "data": {
                    "scores": [{"scenario": "HS-001", "satisfaction": satisfaction,
                                "must_pass": True, "ran": True}],
                    "symptoms": [],
                },
            },
            agent_type,
            "",
        )

    scores("hs-stranger-l1-p1", "vsdd-factory:implementer", 0.9)
    answer = evaluations.evaluation_write(
        root, cycle="c-1", workflow="wave", subject="W-01", run=run["id"]
    )
    assert answer == {"written": False, "path": "", "walled": [], "scores": 0}

    # The evaluator's own record joins.
    scores("hs-eval-l1-p1", "vsdd-factory:holdout-evaluator", 0.5)
    answer = evaluations.evaluation_write(
        root, cycle="c-1", workflow="wave", subject="W-01", run=run["id"]
    )
    assert answer["written"] is True
    assert answer["scores"] == 1
    content = json.loads(
        (root / ".factory" / "holdout" / "evaluations" / "c-1" / "wave.W-01-1.json").read_text(
            encoding="utf-8"
        )
    )
    assert [entry["satisfaction"] for entry in content["scores"]] == [0.5]


def test_cap_table_failure_raises(tmp_path, monkeypatch):
    """A policy table that cannot be read raises out of ``evaluation_write``:
    no silent default writes at 24,000 (WR-verdicts-rest-11 (6))."""
    root = story_ready.make_project(tmp_path)
    run = _walled_run(root)
    import vsdd.policy

    def broken(*args, **kwargs):
        raise OSError("the artifacts table is gone")

    monkeypatch.setattr(vsdd.policy, "load", broken)
    with pytest.raises(OSError):
        evaluations.evaluation_write(
            root, cycle="c-1", workflow="story", subject=SUBJECT, run=run
        )
    # Nothing was written under the default cap either.
    assert not (
        root / ".factory" / "holdout" / "evaluations" / "c-1" / f"story.{SUBJECT}-1.json"
    ).exists()
