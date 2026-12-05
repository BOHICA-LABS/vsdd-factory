"""ORCH-551: the verify close's closure form on the empty subject.

The verify unit's subject is the empty string (D1) and the close of a run
that holds a counted review record reads ``verdicts.summary(root, '',
workflow='verify')``; ``_closure_form`` asked ``_story_tree`` for a story
worktree of that subject for every workflow and ``story_path`` refuses the
empty segment, so the closure step raised into ``run_checkpoint``'s
catch-all. Every record here is stored through the real ``store_step`` and
the verdict is stood in nowhere: the cases read what
``verdicts.verdict(root, '', workflow='verify')`` itself answers.
"""

from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

import pytest

from tests.unit import story_progress
from tests.unit import survey_build_project as sbp
from tests.unit import verdicts_rest_fixtures as support
from tests.unit.survey_plan_project import caller_key

STORY, CYCLE, WAVE = story_progress.STORY, story_progress.CYCLE, "w1"

#: The one verification property the standing gate proves (unknown to the
#: registry of a fresh project: the closure's ``proven`` is the empty list).
PROP = "prop-1"


def _round(run: str, head: str) -> dict:
    """One passed measured round at ``head`` (the release row's shape)."""
    return {"run": run, "round": 1, "sha": head, "passed": True,
            "findings": [], "needs": {"security": False, "ui": False},
            "batches": 0, "holdout": {"seed": "", "contracts": {}}}


def _prepare(tmp_path, monkeypatch, *, standing: dict | None = None) -> Path:
    """The verify-ready project of the landed frames tests: the plan closed,
    the wave closed, the story admitted, the release gate standing."""
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [STORY]})
    sbp.admit(root, CYCLE, STORY)
    sbp.wave_closed(root, WAVE)
    if standing is not False:
        sbp.gr_stand_in(monkeypatch, standing={
            "ok": True, "error": "", "cycle": CYCLE, "sha": sbp.head_of(root),
            "base": "", "route": "standard", "required": (), "checks": {},
            "out_of_date": [], "complete": True, "proven": [PROP], "flaky": [],
        } if standing is None else standing)
    return root


def _store_review(root, run: str, head: str, findings: list | None = None):
    """One counted verify review pass, stored through the real store."""
    support.store_pass(root, run, head, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       name="review-adversary-l1-p1", findings=list(findings or []))


def _notify_probe(root, monkeypatch) -> Path:
    """The [notify] command channel of tests/unit/test_survey_plan_notify.py:
    a command that writes the decision's id to a file of the project."""
    from tests.unit._repo import set_keys

    out = root / "notify-out.txt"
    script = root / "notify-probe.sh"
    script.write_text(
        f'printf "%s" "$VSDD_DECISION_ID" > "{out}"\n', encoding="utf-8")
    set_keys(root, "notify", channel="command", command=f'sh "{script}"')
    return out


def _wait_for(predicate, seconds: float = 20.0) -> bool:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.2)
    return False


def _survey(root):
    """One ``survey verify`` through the dispatcher, answer parsed."""
    code, out, err = sbp.vsdd(root, "survey", "verify", "--json")
    return code, (json.loads(out) if out.strip() else {}), err


def _checkpoint(root, run_id: str):
    """One ``checkpoint verify`` through the dispatcher, answer parsed."""
    code, out, err = sbp.vsdd(root, "checkpoint", "verify", "--run", run_id,
                              "--json")
    return code, (json.loads(out) if out.strip() else {}), err


def _state(root, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(Path(root) / ".factory"), *args],
        check=True, capture_output=True, text=True).stdout


def _flush_is_current(root) -> bool:
    """The state's last commit is the checkpoint's own and nothing is left."""
    return (_state(root, "log", "--format=%s", "-1").strip()
            == "factory: checkpoint verify") and _state(
        root, "status", "--porcelain").strip() == ""


def test_verify_close_holds_the_verdict_and_proves(tmp_path, monkeypatch):
    """A converged verify verdict and a standing gate, one counted review
    record stored through the real store: the close answers 0, the closure
    is closed and holds ``verdict`` (perimeter release, the outcome the
    checkpoint read, the head) and ``proven``; the flush made its commit and
    the state is clean; the release decision's notification was asked."""
    root = _prepare(tmp_path, monkeypatch)
    head = sbp.head_of(root)
    probe = _notify_probe(root, monkeypatch)
    code, survey, err = _survey(root)
    assert code == 0, err
    run = survey["run_id"]
    _store_review(root, run, head)
    support.use_rounds(monkeypatch, [_round(run, head)], workflow="release")

    code, data, err = _checkpoint(root, run)
    assert code == 0, (err, data)
    assert data["ok"] is True, data
    assert data["status"] == "needs_human", data

    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_read

    closure = closure_read(root, CYCLE, "verify", "") or {}
    assert closure.get("state") == "closed", closure
    form = closure.get("verdict") or {}
    assert form.get("perimeter") == "release", closure
    assert form.get("outcome") == "converged", closure
    assert form.get("head") == head, closure
    assert form.get("passes") == 1 and form.get("rounds_used") == 1, closure
    assert closure.get("proven") == [], closure
    record = decision_read(root, f"release@{CYCLE}")
    assert record is not None and record["status"] == "open", data
    assert _flush_is_current(root), _state(root, "status", "--porcelain")
    assert _wait_for(lambda: probe.exists()), "the notification never ran"
    assert probe.read_text(encoding="utf-8") == "release"


def test_verify_close_holds_a_blocked_verdict_at_the_release(tmp_path,
                                                             monkeypatch):
    """A verdict that did not converge — one spec finding no fix story can
    cure — closes at the release perimeter (the release decision is the
    stop): the frame answers its own close, never the fault's sentence; the
    closure holds ``verdict`` with the blocked outcome, the packet names
    what is open, the flush made its commit and the notification was
    asked."""
    root = _prepare(tmp_path, monkeypatch)
    head = sbp.head_of(root)
    probe = _notify_probe(root, monkeypatch)
    code, survey, err = _survey(root)
    assert code == 0, err
    run = survey["run_id"]
    _store_review(root, run, head, findings=[{
        "key": "spec:gap", "title": "the gap", "severity": "high",
        "category": "spec", "scope": "spec", "owner": "implementer",
        "location": {"path": "docs/spec.md", "line_start": 1, "line_end": 2},
        "spec_ref": "BC-1.00.001", "repro": "the command; run: vsdd",
        "observed": "o", "expected": "e",
    }])
    support.use_rounds(monkeypatch, [_round(run, head)], workflow="release")

    code, data, err = _checkpoint(root, run)
    assert code == 0, (err, data)
    assert data["ok"] is True, data
    assert data["status"] == "needs_human", data
    assert [row["id"] for row in data["decisions"]] == ["release"], data

    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_read

    closure = closure_read(root, CYCLE, "verify", "") or {}
    assert closure.get("state") == "closed", closure
    form = closure.get("verdict") or {}
    assert form.get("outcome") == "blocked", closure
    packet = root / ".factory" / "cycles" / CYCLE / "decisions" / "release.md"
    assert "did not converge" in packet.read_text(encoding="utf-8"), packet
    record = decision_read(root, f"release@{CYCLE}")
    assert record is not None and record["status"] == "open", data
    assert _flush_is_current(root), _state(root, "status", "--porcelain")
    assert _wait_for(lambda: probe.exists()), "the notification never ran"
    assert probe.read_text(encoding="utf-8") == "release"


def test_verify_close_without_a_record_answers_as_before(tmp_path, monkeypatch):
    """The close with no counted record — ``summary`` answers None and the
    real verdict is ``failed`` — is held at its own line and the frame
    answers `partial`: measured on the base (b5447b49) as exit 1, ok false,
    status ``partial`` with the hold's sentence, and that answer is kept;
    the closure stays open with no ``verdict`` and the flush still made its
    commit."""
    root = _prepare(tmp_path, monkeypatch)
    code, survey, err = _survey(root)
    assert code == 0, err
    run = survey["run_id"]
    code, data, err = _checkpoint(root, run)
    assert code == 1, (err, data)
    assert data["ok"] is False, data
    assert data["status"] == "partial", data
    assert data["error"] == ("the review verdict is failed (no_result): "
                             "the cycle is not verified"), data
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, CYCLE, "verify", "") or {}
    assert closure.get("state") != "closed", closure
    assert "verdict" not in closure, closure
    assert _flush_is_current(root), _state(root, "status", "--porcelain")


def test_the_wave_and_story_closures_keep_their_forms(tmp_path, monkeypatch):
    """The twins: a wave subject's and a story subject's closure forms are
    what the base answers, and a story that has a worktree and a delivery
    base keeps its ``patch_id``."""
    from vsdd.state import verdicts
    from vsdd.state.runs import run_open

    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [STORY]})
    sbp.admit(root, CYCLE, STORY)
    sbp.wave_closed(root, WAVE)
    head = sbp.head_of(root)
    wave_run = run_open(root, workflow="wave", cycle=CYCLE, session="sess",
                        subject=WAVE)["id"]
    support.store_pass(root, wave_run, head, WAVE, workflow="wave",
                       method="review-wave",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       name="review-a-l1-p1", findings=[])
    wave_form = verdicts.summary(root, WAVE, workflow="wave")
    assert wave_form == {"perimeter": "wave", "head": "", "patch_id": "",
                         "passes": 1, "rounds_used": 1, "outcome": "failed",
                         "advisory": 0, "dismissed": 0, "waived": 0}, wave_form

    base = subprocess.run(["git", "-C", str(root), "rev-parse", "develop"],
                          check=True, capture_output=True,
                          text=True).stdout.strip()
    tree = root / ".worktrees" / STORY
    subprocess.run(["git", "-C", str(root), "worktree", "add", "-b",
                    f"story/{STORY}", str(tree), base],
                   check=True, capture_output=True, text=True)
    (tree / "work.txt").write_text("work\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(tree), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(tree), "-c", "user.name=t",
                    "-c", "user.email=t@t", "commit", "-qm", "work"],
                   check=True)
    work_head = subprocess.run(["git", "-C", str(tree), "rev-parse", "HEAD"],
                               check=True, capture_output=True,
                               text=True).stdout.strip()
    story_run = run_open(root, workflow="story", cycle=CYCLE, session="sess",
                         subject=STORY)["id"]
    support.store_pass(root, story_run, work_head, STORY, pass_=1, findings=[])
    sbp.deliver(root, CYCLE, STORY, head=work_head, base=base)
    story_form = verdicts.summary(root, STORY)
    assert story_form["perimeter"] == "story", story_form
    assert story_form["outcome"] == "converged", story_form
    assert story_form["head"] == work_head, story_form
    assert story_form["patch_id"], story_form

    bare = sbp.make(tmp_path / "bare")
    bare_run = run_open(bare, workflow="story", cycle=CYCLE, session="sess",
                        subject=STORY)["id"]
    support.store_pass(bare, bare_run, sbp.head_of(bare), STORY, pass_=1,
                       findings=[])
    bare_form = verdicts.summary(bare, STORY)
    assert bare_form["patch_id"] == "", bare_form
    assert bare_form["outcome"] == "converged", bare_form


def test_story_tree_answers(tmp_path):
    """``_story_tree``: a subject that is no story id — empty, climbing, no
    safe segment, or a safe segment that is no story id (``w1``, the wave's:
    ``story_path`` refuses it with ``WorktreeError``) — is ``None``, like a
    story id without a worktree; a story id with a worktree gives the
    worktree's path."""
    from vsdd.state import verdicts

    root = sbp.make(tmp_path)
    for bad in ("", "../x", "no such story", "w1"):
        assert verdicts._story_tree(root, bad) is None, bad
    assert verdicts._story_tree(root, STORY) is None, STORY


def test_an_unsafe_id_answers_as_on_the_base(tmp_path):
    """An id that is no story id, past the round: ``covering`` answers
    ``None`` where the base (b5447b49) raised out of ``_story_tree``, and no
    caller of ``covering`` is reached with one — the evidence lookup refuses
    such an id first, in ``gate_evidence._worktree_of``, as on the base."""
    from vsdd.state import verdicts
    from vsdd.state.gate_evidence import evidence
    from vsdd.state.store import StoreRefused

    root = sbp.make(tmp_path)
    assert verdicts.covering(root, "../x") is None
    with pytest.raises(StoreRefused):
        evidence(root, "review", "../x")

    base = subprocess.run(["git", "-C", str(root), "rev-parse", "develop"],
                          check=True, capture_output=True, text=True).stdout
    subprocess.run(["git", "-C", str(root), "worktree", "add", "-b",
                    f"story/{STORY}", str(root / ".worktrees" / STORY),
                    base.strip()],
                   check=True, capture_output=True, text=True)
    tree = verdicts._story_tree(root, STORY)
    assert tree == root / ".worktrees" / STORY, tree
    assert (tree / ".git").exists(), tree


def test_the_shipped_launcher_closes_with_one_counted_record(tmp_path):
    """Through the shipped launcher, one counted review record and no
    measured round: the frame's own hold — the review verdict is failed —
    is the answer, the closure holds that verdict and the flush made its
    commit; the fault's sentence is gone."""
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [STORY]})
    sbp.admit(root, CYCLE, STORY)
    sbp.wave_closed(root, WAVE)
    head = sbp.head_of(root)
    launcher = Path(__file__).resolve().parents[2] / "plugins" \
        / "vsdd-factory" / "bin" / "vsdd"

    def vsdd(*args: str):
        env = dict(os.environ, HOME=str(root.parent),
                   VSDD_CALLER=caller_key(root))
        done = subprocess.run([str(launcher), "-C", str(root), *args, "--json"],
                              capture_output=True, text=True, env=env,
                              timeout=600)
        return (done.returncode, json.loads(out_of(done)),
                done.stderr)

    def out_of(done):
        return done.stdout if done.stdout.strip() else "{}"

    code, data, err = vsdd("survey", "verify")
    assert code == 0, err
    run = data["run_id"]
    _store_review(root, run, head)
    code, data, err = vsdd("checkpoint", "verify", "--run", run)
    assert code == 1, data
    assert data["ok"] is False, data
    assert data["error"] == ("the review verdict is failed (no_result): "
                             "the cycle is not verified"), data
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, CYCLE, "verify", "") or {}
    assert closure.get("verdict", {}).get("outcome") == "failed", closure
    assert (_state(root, "log", "--format=%s", "-1").strip()
            == "factory: checkpoint verify"), closure
