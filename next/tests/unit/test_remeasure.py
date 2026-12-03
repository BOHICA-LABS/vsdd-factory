"""The survey's re-measure (plan survey-2.md 3.4, section 7; P3REQ-06, D2,
D3). The gates are fakes here; the real green gate answers in
``test_survey_remeasures_with_real_green_gate`` (test_survey_decisions.py)."""

from __future__ import annotations

import pytest

from . import story_progress, story_ready
from .story_ready import make_project as make_story_project

from vsdd.state import remeasure
from vsdd.state.cycles import closure_update
from vsdd.state.story_unit import position

STORY = story_progress.STORY
CYCLE = story_progress.CYCLE


def _ready(tmp_path, *, stages: bool = True):
    root = make_story_project(tmp_path)
    key = story_ready.write_caller(root)
    from pathlib import Path

    environ = {"HOME": str(Path(root).parent), "VSDD_CALLER": key}
    code, out, err = story_ready.run_vsdd(
        root, "survey", "story", "--subject", STORY, "--json", environ=environ
    )
    assert code == 0, err
    run_id = __import__("json").loads(out)["run_id"]
    if stages:
        sha = story_progress.head(root)
        closure_update(
            root,
            CYCLE,
            "story",
            STORY,
            lambda record: record.update(
                {
                    "stages": {
                        "tests": {"state": "done", "sha": sha},
                        "implement": {"state": "done", "sha": sha},
                    }
                }
            ),
        )
    return root, run_id


def _results(**by_gate):
    """Fake gate results: ``{name: result}``; the recording ``calls`` list."""

    def make():
        calls = []

        def fn(root, subject, run, *, wait=None, retry=""):
            calls.append({"subject": subject, "run": run, "wait": wait, "retry": retry,
                          "name": fn.gate})
            result = by_gate[fn.gate]
            return dict(result) if isinstance(result, dict) else result()

        fn.calls = calls
        return fn

    fns = {name: make() for name in by_gate}
    for name, fn in fns.items():
        fn.gate = name
    return fns


def _gates(monkeypatch, **by_gate):
    fns = _results(**by_gate)
    story_progress.fake_gate(monkeypatch, **fns)
    return fns


def test_nothing_to_restore_calls_no_gate(tmp_path, monkeypatch):
    root, run_id = _ready(tmp_path, stages=False)
    fns = _gates(monkeypatch, red={"ok": True}, green={"ok": True})
    result = remeasure.settle(root, cycle=CYCLE, story=STORY, run=run_id, wait=30)
    assert result == {"state": "ok", "gate": "", "error": ""}
    assert all(not fn.calls for fn in fns.values())


def test_missing_green_is_measured_again(tmp_path, monkeypatch):
    root, run_id = _ready(tmp_path)
    story_progress.evidence(root, "red")  # the tests stage holds at the head

    def green(root, subject, run, *, wait=None, retry=""):
        story_progress.evidence(root, "green", patch_id="p" * 40)
        return {"ok": True, "gate": "green", "subject": subject, "passed": True,
                "sha": story_progress.head(root), "evidence": "", "failures": []}

    story_progress.fake_gate(monkeypatch, green=green)
    assert position(root, CYCLE, STORY) == "red"  # nothing covers the head yet
    result = remeasure.settle(
        root, cycle=CYCLE, story=STORY, run=run_id, wait=90, retry="vsdd survey story"
    )
    assert result["state"] == "ok"
    assert position(root, CYCLE, STORY) == "green"


def test_the_gate_gets_the_wait_left_and_the_retry_line(tmp_path, monkeypatch):
    root, run_id = _ready(tmp_path)
    story_progress.evidence(root, "red")
    seen = {}

    def green(root, subject, run, *, wait=None, retry=""):
        seen.update(wait=wait, retry=retry)
        return {"ok": False, "error": "no"}

    story_progress.fake_gate(monkeypatch, green=green)
    remeasure.settle(root, cycle=CYCLE, story=STORY, run=run_id, wait=17,
                     retry="vsdd survey story --subject S-9.01")
    assert seen == {"wait": 17, "retry": "vsdd survey story --subject S-9.01"}


def test_pending_then_done(tmp_path, monkeypatch):
    root, run_id = _ready(tmp_path)
    story_progress.evidence(root, "red")
    calls = []

    def green(root, subject, run, *, wait=None, retry=""):
        calls.append(run)
        return {"ok": True, "state": "pending", "retry": retry}

    story_progress.fake_gate(monkeypatch, green=green)
    first = remeasure.settle(root, cycle=CYCLE, story=STORY, run=run_id, wait=100)
    assert first == {"state": "pending", "gate": "green", "error": ""}
    # The job finishes and records the pass; the survey is called again.
    story_progress.evidence(root, "green", patch_id="p" * 40)
    second = remeasure.settle(root, cycle=CYCLE, story=STORY, run=run_id, wait=100)
    assert second["state"] == "ok" and second["gate"] == ""
    assert len(calls) == 1  # the finished lookup is served, not measured again


def test_failing_measure_moves_position_back(tmp_path, monkeypatch):
    """A measurement that ran and did not pass is not an error: the stage
    goes back to an agent, and the position says what is left (plan 3.4)."""
    root, run_id = _ready(tmp_path)
    story_progress.evidence(root, "red")
    story_progress.fake_gate(
        monkeypatch,
        green=lambda *a, **kw: {
            "ok": True, "gate": "green", "subject": kw.get("subject", STORY),
            "passed": False, "sha": story_progress.head(root), "evidence": "", "failures": [],
        },
    )
    result = remeasure.settle(root, cycle=CYCLE, story=STORY, run=run_id, wait=10)
    assert result["state"] == "ok"
    assert position(root, CYCLE, STORY) == "red"


def test_gate_could_not_run(tmp_path, monkeypatch):
    """ok false is `failed`, naming the gate and its error — loud."""
    root, run_id = _ready(tmp_path)
    story_progress.evidence(root, "red")
    story_progress.fake_gate(
        monkeypatch,
        green=lambda *a, **kw: {"ok": False, "error": "the suite would not start"},
    )
    result = remeasure.settle(root, cycle=CYCLE, story=STORY, run=run_id, wait=10)
    assert result["state"] == "failed"
    assert result["gate"] == "green"
    assert "the suite would not start" in result["error"]


def test_red_at_earlier_commit_is_unrestorable(tmp_path, monkeypatch):
    """D3, with the survey-upkeep measure (S4B-survey-2-1 part 2): the
    closure says the tests were done at an earlier commit still on the
    branch, so the survey measures red at that commit (`at=`); red that does
    not pass there stays unrestorable, naming the commit."""
    root, run_id = _ready(tmp_path)
    earlier = story_progress.head(root)
    story_progress.commit(root, {"notes/one.txt": "one"}, "a later commit")
    later = story_progress.head(root)
    seen = {}

    def red(root, subject, run, *, wait=None, retry="", at=""):
        seen.update(at=at, run=run)
        return {"ok": False, "error": "the job would not start"}

    story_progress.fake_gate(monkeypatch, red=red)
    result = remeasure.settle(root, cycle=CYCLE, story=STORY, run=run_id, wait=10)
    assert seen["at"] == earlier and seen["run"] == run_id
    assert result["state"] == "unrestorable"
    assert result["gate"] == "red"
    assert f"at {earlier[:12]}" in result["error"] and later[:12] not in result["error"]


def test_rewritten_history_is_not_unrestorable(tmp_path, monkeypatch):
    """A stage entry at a commit the branch no longer carries is simply not
    done at the head: the stage runs again (D3 stops only on the branch)."""
    root, run_id = _ready(tmp_path)
    closure_update(
        root,
        CYCLE,
        "story",
        STORY,
        lambda record: record["stages"].update(
            {"tests": {"state": "done", "sha": "b" * 40}}
        ),
    )
    fns = _gates(monkeypatch, red={"ok": True})
    result = remeasure.settle(root, cycle=CYCLE, story=STORY, run=run_id, wait=10)
    assert result["state"] == "ok"
    assert all(not fn.calls for fn in fns.values())


def test_unregistered_gate_is_skipped(tmp_path, monkeypatch):
    """No registered function: the stage goes back to an agent, not an
    error; only `demo` stays unmeasured for a story with no demo."""
    root, run_id = _ready(tmp_path)
    story_progress.evidence(root, "red")
    story_progress.fake_gate(monkeypatch, red=None, green=None)
    result = remeasure.settle(root, cycle=CYCLE, story=STORY, run=run_id, wait=10)
    assert result["state"] == "ok"
    assert position(root, CYCLE, STORY) == "red"  # the position says what is left


def test_delivered_story_is_ok_without_evidence(tmp_path, monkeypatch):
    root, run_id = _ready(tmp_path)
    closure_update(
        root,
        CYCLE,
        "story",
        STORY,
        lambda record: record.setdefault("delivery", {}).update({"merged_sha": "a" * 40}),
    )
    fns = _gates(monkeypatch, red={"ok": True}, green={"ok": True})
    result = remeasure.settle(root, cycle=CYCLE, story=STORY, run=run_id, wait=10)
    assert result["state"] == "ok"
    assert all(not fn.calls for fn in fns.values())
