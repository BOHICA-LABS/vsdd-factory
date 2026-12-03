"""The cross test of promise 5 ([[Q7]] of RESOLUTIONS-gates.md; survey-build
provides, delivery-governed consumes): a wait, the real story checkpoint run
through dispatch — whose merge packet row of ``state/surveys/row_packets.py``
opens `merge.<story>` with the wait's digest and dependencies —, `decide`,
`merged`; one more commit and the checkpoint reopens the decision with the
new digest; a `reject`, the real descope of ``state/surveys/units.py`` in
`pr` mode, `close_pull` closing the pull request.

Skips, naming the unit and the promise, while `survey-build` is not on the
tree: the story checkpoint's merge packet row and the descope are its to
build (its own modules hold the story rows and the descope). The names the
Q8 test reads off `units` are checked against survey-build's code when the
unit is stacked.
"""

from __future__ import annotations

import importlib.util

import pytest

from tests.unit import delivery_fixtures as fx

STORY = fx.STORY


def _survey_build():
    spec = importlib.util.find_spec("vsdd.state.surveys.story")
    if spec is None:
        pytest.skip("survey-build is not on the tree yet: the promise is Q7 "
                    "(the story checkpoint opens merge.<story> with the "
                    "wait's digest and dependencies)")


def _survey_units():
    spec = importlib.util.find_spec("vsdd.state.surveys.units")
    if spec is None:
        pytest.skip("survey-build is not on the tree yet: the promise is Q8 "
                    "(the descope's first write is close_pull)")


def test_wait_checkpoint_approve_merged(tmp_path):
    """Q7: a wait; the real story checkpoint, through dispatch, opens
    `merge.<story>` with the wait's patch id as its digest and those
    dependencies; `decide`; the next delivery merges; one more commit and
    the delivery waits again, the checkpoint reopening with the new
    digest."""
    _survey_build()
    from tests.unit import story_ready
    from tests.unit._repo import set_keys
    from vsdd.delivery import deliver
    from vsdd.state.decisions import decision_read, settle_decision

    ns = fx.deliverable(tmp_path)
    set_keys(ns.root, "delivery", merge="human")
    out = deliver.work(_context(ns))
    assert out["state"] == "awaiting_merge"
    delivery = fx.closure_of(ns.root, STORY)["delivery"]
    assert delivery["patch_id"]

    code, _out, err = story_ready.run_vsdd(
        ns.root, "checkpoint", "story", "--run", ns.run, "--subject", STORY,
        environ={"HOME": str(tmp_path), "VSDD_CALLER": story_ready.write_caller(ns.root)})
    assert code == 0, err
    record = decision_read(ns.root, f"merge.{STORY}@{ns.cycle}")
    assert record["status"] == "open"
    assert record["digest"] == delivery["patch_id"]
    assert list(record.get("dependencies") or ()) == list(delivery["dependencies"])

    settle_decision(ns.root, f"merge.{STORY}@{ns.cycle}", "approve", [], "", "sess-x")
    fx.refresh(ns.root, STORY)
    # the checkpoint ended the run: the next delivery works on a live one
    ns.run = fx.run_survey(ns.root, STORY)
    out = deliver.work(_context(ns))
    assert out["state"] == "merged"

    # Q7's second half in a world of its own: the one more commit comes after
    # the approval and BEFORE the delivery that would merge, not after a
    # merge — there the story has not merged, and the commit is made in the
    # story's worktree, where the story's work still lives
    # (RESOLUTIONS-gates.md Q7; the ruling of widen-survey-build-r3-C1-5).
    ns = fx.deliverable(tmp_path / "reopen")
    set_keys(ns.root, "delivery", merge="human")
    out = deliver.work(_context(ns))
    assert out["state"] == "awaiting_merge"
    delivery = fx.closure_of(ns.root, STORY)["delivery"]
    assert delivery["patch_id"]

    code, _out, err = story_ready.run_vsdd(
        ns.root, "checkpoint", "story", "--run", ns.run, "--subject", STORY,
        environ={"HOME": str(tmp_path), "VSDD_CALLER": story_ready.write_caller(ns.root)})
    assert code == 0, err
    record = decision_read(ns.root, f"merge.{STORY}@{ns.cycle}")
    assert record["status"] == "open"
    assert record["digest"] == delivery["patch_id"]

    settle_decision(ns.root, f"merge.{STORY}@{ns.cycle}", "approve", [], "", "sess-x")
    # the checkpoint ended the run: the next delivery works on a live one
    ns.run = fx.run_survey(ns.root, STORY)
    # one more commit in the story's worktree: the patch changes, the next
    # delivery waits again (the approval is another patch's), and the
    # checkpoint reopens the decision with the new digest.
    fx.commit_story_change(ns.root, STORY)
    fx.refresh(ns.root, STORY)
    out = deliver.work(_context(ns))
    assert out["state"] == "awaiting_merge"
    delivery = fx.closure_of(ns.root, STORY)["delivery"]
    assert delivery["patch_id"] != record["digest"]
    code, _out, err = story_ready.run_vsdd(
        ns.root, "checkpoint", "story", "--run", ns.run, "--subject", STORY,
        environ={"HOME": str(tmp_path), "VSDD_CALLER": story_ready.write_caller(ns.root)})
    assert code == 0, err
    reopened = decision_read(ns.root, f"merge.{STORY}@{ns.cycle}")
    assert reopened["status"] == "open"
    assert reopened["digest"] == delivery["patch_id"]


def test_reject_runs_the_real_descope(tmp_path, monkeypatch):
    """Q8: a `reject`, the survey's real descope (`units.descope`) in `pr`
    mode with an open pull request: `close_pull` is its first write — one
    `pr close` in the double's log; the descope answers `state: descoped`
    and the closure reads descoped (WR-delivery-governed-8): `state`
    `closed`, `descoped` the decision's key (survey-build D2), nothing
    merged."""
    _survey_build()
    _survey_units()
    from tests.unit import delivery_governed_fixtures as gf
    from tests.unit import delivery_pr_fixtures as fp
    from tests.unit.test_delivery_pr_flow import _open_pull, _push_story
    from vsdd.config import load
    from vsdd.state.decisions import decision_read
    from vsdd.state.surveys.units import descope

    ns = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    _push_story(ns, ns.head)
    _open_pull(ns, with_trailer=True)
    gf.decide_merge(ns.root, STORY, choice="reject")

    decision = decision_read(ns.root, f"merge.{STORY}@{ns.cycle}")
    config = load(ns.root / ".factory" / "factory.toml")
    answer = descope(ns.root, ns.cycle, STORY, decision, config=config)
    assert answer["state"] == "descoped"

    from tests.doubles.gh import control

    closed = [one for one in control.calls(ns.state_dir)
              if one.get("argv", ["", ""])[:2] == ["pr", "close"]]
    assert len(closed) == 1
    closure = fx.closure_of(ns.root, STORY)
    assert closure["state"] == "closed"
    assert closure["descoped"] == f"merge.{STORY}@{ns.cycle}"
    delivery = closure.get("delivery") or {}
    assert not delivery.get("merged_sha")  # a descope merges nothing


def _context(ns):
    from tests.unit import delivery_fixtures as fx

    return fx.job_context(ns.root, STORY, ns.run)
