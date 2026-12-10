"""ORCH-619: the person's ``descope`` on the frame's ``blocked.feature``
takes the cycle's undelivered stories out in pull-request mode too.

The story rule's descope (``surveys/units.py::descope``) closes the story's
pull request first, through ``delivery.governed.close_pull``, whose one
predicate ``_rejected`` asked a rejected decision of the story itself: the
frame's own rejected decision was none, so in pull-request mode the feature
survey stopped at every run with ``<story> holds no rejected decision`` and
nothing a person could type moved the cycle (ORCH-504's landed repair works
in local delivery mode only, the mode of its tests). The round adds the
frame's case to the predicate: a cycle of the feature workflow — kind
``feature`` or ``hotfix``, the two kinds ``surveys/feature.py::
survey_begin`` opens (a critical request opens the hotfix cycle) — on a
fast route, or with no route written, whose ``blocked.feature`` decision
is stored ``rejected``.

Red first on the base ee09e0a6 (2026-12-05): every case that watches a
story taken out — the leg's shape, the positive pr twins, cell H's next
proof and the tie of the helper — is red on the base; the negatives
(nothing wider) hold on both sides.

Built on the landed fixtures (``delivery_pr_fixtures``, the gh double of
``tests/doubles/gh``) and the landed dead-end file's helpers; a real
``gh`` and a real ``claude`` are never reached.

The second round (ORCH-729, fix-frame-descope-pr-C1-3): with team use on,
``descope`` reads the story's claim first among its proofs and keeps a
story another clone holds with the claim's own refusal — no call of the
host, nothing of the story written; and the head of
``state.cycles._descoped_feature`` reads both kinds the feature survey
opens, so a descoped hotfix cycle closes with no release too, in local
delivery mode and in pull-request mode.
"""

from __future__ import annotations

import ast
import json
import os
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from . import _repo
from . import delivery_pr_fixtures as fp
from .story_ready import make_project as make_story_project
from .survey_build_project import admit as sbp_admit
from .survey_build_project import deliver as sbp_deliver
from .test_delivery_pr_flow import _open_pull, _push_story
from .test_fix_feature_dead_end import (
    SECOND_STORY,
    _block,
    _cli,
    _person_cli,
    _second_story,
    _survey,
    _unrouted_cycle,
)
from .test_route_row12_fast import _feature_cycle

from tests.design import design_path
from tests.doubles.gh import control

from vsdd.state.cycles import (
    closure_read,
    cycle_close,
    cycle_dropped,
    cycle_open,
    cycle_read,
    cycle_write,
)
from vsdd.state.requests import request_new, request_read

STORY = "S-9.01"
TARGET = "develop"
OTHER = "ffffffffffffffff"  # ANOTHER clone's id, in the measure worlds too


# ------------------------------------------------------------ the worlds ---


@pytest.fixture(autouse=True)
def _each_run_of_vsdd_is_a_fresh_process(monkeypatch):
    """The take's deadline is one a process and is never renewed (ORCH-159).
    This file runs ``vsdd`` in process, so every run through the dispatcher
    starts the deadline anew, as a command of its own would; without this a
    take made earlier in the same pytest process (another test file's)
    leaves every survey here answering 'the take budget of 30 s is spent'."""
    from vsdd.cli import dispatch
    from vsdd.state import claims

    real = dispatch.main

    def main(*args, **keywords):
        claims._budget_until = 0.0
        return real(*args, **keywords)

    monkeypatch.setattr(claims, "_budget_until", 0.0)
    monkeypatch.setattr(dispatch, "main", main)


def _git(root, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    if done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {done.stderr}")
    return done.stdout


def _overlay(root, area, monkeypatch, *, ci: str = "required") -> Path:
    """The pr overlay of ``delivery_pr_fixtures.deliverable_pr`` laid on a
    world another maker built: the bare remote, ``develop`` pushed, the
    double first on PATH with its state seeded, the mode, and the chosen
    remote answer (P10)."""
    root = Path(root)
    area = Path(area)
    bare = area / "remote.git"
    _git(root, "init", "--bare", "-b", "develop", str(bare))
    _git(root, "config", f"url.{bare}.insteadOf", fp.ADDRESS)
    _git(root, "remote", "add", "up", fp.ADDRESS)
    _git(root, "push", "-u", "up", "develop")
    _repo.set_keys(root, "delivery", mode="pr", ci=ci)
    _repo.set_keys(root, "state", push=False)
    state_dir = area / "gh-double"
    control.seed(state_dir, bare)
    monkeypatch.setenv(
        "PATH", f"{fp.DOUBLE_DIR}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setenv("GH_DOUBLE_STATE", str(state_dir))
    fp.remote_choice(monkeypatch)
    return state_dir


def _worktree(root, story: str) -> None:
    """The story's own worktree on its branch, cut as the real admission
    cuts it (``test_fix_feature_dead_end._standing_worktree`` without the
    untracked file)."""
    from vsdd.config import load as load_config
    from vsdd.state import worktrees

    config = load_config(Path(root) / ".factory" / "factory.toml")
    branch = worktrees.branch_name(config, story)
    tree = worktrees.story_path(root, story)
    _git(root, "worktree", "add", "-q", "-b", branch, str(tree))


def _stamp_target(root, cid: str, story: str, develop: str) -> None:
    """``delivery.branch`` and ``delivery.base`` through the one writer."""
    from vsdd.state.admission import record_base

    record_base(root, cid, story, TARGET, develop)


def _frame(root, cid: str, with_frame: str) -> None:
    """The frame's ``blocked.feature`` decision: opened the way the frame
    machine opens it; settled with a choice the way the store settles it —
    or, for ``descope-person``, settled by the person's own ``vsdd
    decide``."""
    if with_frame == "none":
        return
    if with_frame == "descope-person":
        _block(root, cid)
        code, data, err = _person_cli(root, "decide", "blocked.feature",
                                      "descope", "--", "the fix is given up")
        assert code == 0, (code, data, err)
        return
    choices = {"open": "", "rejected": "descope", "approved": "retry",
               "descope": "descope", "retry": "retry"}
    _block(root, cid, choice=choices[with_frame])


def _hotfix_cycle(root, route: str) -> str:
    """The hotfix cycle a critical request opens (``surveys/
    feature.py::survey_begin``: ``kind="hotfix"`` for a ``hotfix-``
    prefixed reservation, M5), with its route written. The sample's
    product cycle is closed at 1.0.0 first, as the landed
    ``test_route_row12_fast._feature_cycle`` does: the survey's chooser
    reads the one open cycle's own request."""
    cycle_close(root, "c-1", version="1.0.0")
    req = request_new(root, title="The hotfix", body="A hotfix request\n")
    record = cycle_open(root, kind="hotfix", title="The hotfix",
                        request=str(req["id"]), id="hotfix-1.0.1")
    cid = str(record["id"])
    written = dict(cycle_read(root, cid))
    written["route"] = route
    cycle_write(root, written)
    return cid


def _pr_world(tmp_path, monkeypatch, route="bugfix", *, kind="feature", name="",
              stories=(STORY,), merged=(), pulled=(), with_frame="descope",
              trailer=True):
    """The leg's world: the sample project flipped to pr mode with the bare
    remote and the double; a real cycle of ``kind`` (feature or hotfix) on
    ``route``; each story admitted to it with its worktree, its branch and
    the closure's target stamp; stories named in ``merged`` delivered;
    those in ``pulled`` pushed with an open pull request through the
    double; the frame's decision opened and settled."""
    name = name or f"pr-world-{kind}-{route or 'unrouted'}"
    root = make_story_project(tmp_path / name)
    state_dir = _overlay(root, tmp_path / f"{name}-overlay", monkeypatch)
    cid = (_hotfix_cycle(root, route) if kind == "hotfix"
           else _feature_cycle(root, route))
    develop = _git(root, "rev-parse", TARGET).strip()
    for story in stories:
        if story == STORY:
            sbp_admit(root, cid, story)
        else:
            _second_story(root, cid, story)
        _worktree(root, story)
        _stamp_target(root, cid, story, develop)
        if story in merged:
            sbp_deliver(root, cid, story)
        if story in pulled:
            world = SimpleNamespace(root=root, story=story, cycle=cid,
                                    state_dir=state_dir)
            _push_story(world)
            _open_pull(world, with_trailer=trailer)
    _frame(root, cid, with_frame)
    return root, cid, state_dir


def _closes(state_dir) -> int:
    """The ``pr close`` calls the double saw."""
    return len([one for one in control.calls(state_dir)
                if one.get("argv", ["", ""])[:2] == ["pr", "close"]])


def _pull_states(state_dir) -> dict:
    state = json.loads((Path(state_dir) / "state.json").read_text(encoding="utf-8"))
    pulls = state.get("pulls") or {}
    if isinstance(pulls, list):
        return {str(index): str(one.get("state", ""))
                for index, one in enumerate(pulls, start=1)}
    return {str(number): str(one.get("state", ""))
            for number, one in pulls.items()}


def _stored_frame(root, cid: str) -> dict:
    from vsdd.state.decisions import decision_read

    return dict(decision_read(root, f"blocked.feature@{cid}"),
                id=f"blocked.feature@{cid}")


# ------------------------------------------- the leg's shape, played (i-iii) ---


def test_the_legs_shape_one_survey_takes_the_undelivered_story_out(
        tmp_path, monkeypatch):
    """(i) A feature cycle on bugfix in pr mode, one story merged, one
    undelivered with its worktree, its branch and no pull request; the
    person's ``vsdd decide blocked.feature descope``: one feature survey
    exits 0 and begins a run, the undelivered story's closure reads closed
    with ``descoped blocked.feature@<cycle>`` and its worktree is gone; the
    checkpoint answers ``done``; status names ``verify`` and no decision.
    Red on the base: the survey stopped with ``holds no rejected
    decision``."""
    root, cid, state_dir = _pr_world(
        tmp_path, monkeypatch, route="bugfix", stories=(STORY, SECOND_STORY),
        merged=(STORY,), with_frame="descope-person")

    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    assert data.get("ok") is True, (data, err)
    run_id = str(data.get("run_id", ""))
    assert run_id, (data, err)
    assert _closes(state_dir) == 0  # the story had no pull request

    from vsdd.state.worktrees import story_path

    closure = closure_read(root, cid, "story", SECOND_STORY) or {}
    assert closure.get("state") == "closed", closure
    assert closure.get("descoped") == f"blocked.feature@{cid}", closure
    assert not story_path(root, SECOND_STORY).exists(), "the worktree is gone"

    kept = closure_read(root, cid, "story", STORY) or {}
    assert (kept.get("delivery") or {}).get("merged_sha"), kept
    assert kept.get("descoped", "") == "", kept

    _code, done, done_err = _cli(root, "checkpoint", "feature", "--run",
                                 run_id, "--json")
    assert done.get("status") == "done", (done, done_err)

    _code, status, s_err = _cli(root, "status", "--json")
    nxt = status.get("next") or {}
    assert nxt.get("kind") == "workflow" and nxt.get("command") == "verify", \
        (status, s_err)
    assert status.get("decisions") == [], (status, s_err)


def test_the_legs_shape_an_open_pull_request_is_closed_once(tmp_path, monkeypatch):
    """(ii) The same world with an open pull request of the undelivered
    story that holds the trailer line: exactly one ``pr close`` in the
    double's log, the pull request read back closed, the merged story's
    pull request untouched. Red on the base: the pull request stood open
    and the survey stopped."""
    root, cid, state_dir = _pr_world(
        tmp_path, monkeypatch, route="bugfix", stories=(STORY, SECOND_STORY),
        merged=(STORY,), pulled=(STORY,))
    control.force(state_dir, number=1, state="MERGED", merged="a" * 40)
    second = SimpleNamespace(root=root, story=SECOND_STORY, cycle=cid,
                             state_dir=state_dir)
    _push_story(second)
    _open_pull(second, with_trailer=True)

    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    assert data.get("ok") is True, (data, err)

    assert _closes(state_dir) == 1, (state_dir, control.calls(state_dir))
    states = _pull_states(state_dir)
    assert states.get("1") == "MERGED", (states, "the merged pull untouched")
    assert states.get("2") == "CLOSED", (states, "the story's pull closed")

    closure = closure_read(root, cid, "story", SECOND_STORY) or {}
    assert closure.get("state") == "closed", closure
    assert closure.get("descoped") == f"blocked.feature@{cid}", closure
    kept = closure_read(root, cid, "story", STORY) or {}
    assert (kept.get("delivery") or {}).get("merged_sha"), kept


def test_a_hotfix_cycle_takes_the_undelivered_story_out(tmp_path, monkeypatch):
    """The leg's shape on a HOTFIX cycle — the kind
    ``surveys/feature.py::survey_begin`` opens for a critical request: one
    story merged, one undelivered with its worktree and no pull request,
    the person's ``vsdd decide blocked.feature descope``: one feature
    survey exits 0 and begins a run, the checkpoint answers ``done``,
    status names ``verify`` and no decision. Red while the predicate asked
    kind ``feature`` alone."""
    root, cid, state_dir = _pr_world(
        tmp_path, monkeypatch, route="hotfix", kind="hotfix",
        name="pr-world-hotfix-leg", stories=(STORY, SECOND_STORY),
        merged=(STORY,), with_frame="descope-person")
    assert (cycle_read(root, cid) or {}).get("kind") == "hotfix"

    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    assert data.get("ok") is True, (data, err)
    run_id = str(data.get("run_id", ""))
    assert run_id, (data, err)
    assert _closes(state_dir) == 0  # the story had no pull request

    from vsdd.state.worktrees import story_path

    closure = closure_read(root, cid, "story", SECOND_STORY) or {}
    assert closure.get("state") == "closed", closure
    assert closure.get("descoped") == f"blocked.feature@{cid}", closure
    assert not story_path(root, SECOND_STORY).exists(), "the worktree is gone"

    kept = closure_read(root, cid, "story", STORY) or {}
    assert (kept.get("delivery") or {}).get("merged_sha"), kept
    assert kept.get("descoped", "") == "", kept

    _code, done, done_err = _cli(root, "checkpoint", "feature", "--run",
                                 run_id, "--json")
    assert done.get("status") == "done", (done, done_err)

    _code, status, s_err = _cli(root, "status", "--json")
    nxt = status.get("next") or {}
    assert nxt.get("kind") == "workflow" and nxt.get("command") == "verify", \
        (status, s_err)
    assert status.get("decisions") == [], (status, s_err)


def test_a_hotfix_cycle_an_open_pull_request_is_closed_once(tmp_path, monkeypatch):
    """The hotfix cycle's twin with an open pull request of the undelivered
    story that holds the trailer line: exactly one ``pr close`` in the
    double's log and the pull request read back closed, the merged story's
    pull request untouched. Red while the predicate asked kind ``feature``
    alone."""
    root, cid, state_dir = _pr_world(
        tmp_path, monkeypatch, route="hotfix", kind="hotfix",
        name="pr-world-hotfix-pull", stories=(STORY, SECOND_STORY),
        merged=(STORY,), pulled=(STORY,))
    assert (cycle_read(root, cid) or {}).get("kind") == "hotfix"
    control.force(state_dir, number=1, state="MERGED", merged="a" * 40)
    second = SimpleNamespace(root=root, story=SECOND_STORY, cycle=cid,
                             state_dir=state_dir)
    _push_story(second)
    _open_pull(second, with_trailer=True)

    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    assert data.get("ok") is True, (data, err)

    assert _closes(state_dir) == 1, (state_dir, control.calls(state_dir))
    states = _pull_states(state_dir)
    assert states.get("1") == "MERGED", (states, "the merged pull untouched")
    assert states.get("2") == "CLOSED", (states, "the story's pull closed")

    closure = closure_read(root, cid, "story", SECOND_STORY) or {}
    assert closure.get("state") == "closed", closure
    assert closure.get("descoped") == f"blocked.feature@{cid}", closure
    kept = closure_read(root, cid, "story", STORY) or {}
    assert (kept.get("delivery") or {}).get("merged_sha"), kept


def test_none_merged_the_cycle_closes_with_no_release(tmp_path, monkeypatch):
    """(iii) None merged: the survey takes the undelivered story out — no
    pull request in pr mode — and closes the cycle with no release in the
    landed dead-end sentence; the change request reads ``dropped``. Red on
    the base: the survey stopped with ``holds no rejected decision``."""
    root, cid, state_dir = _pr_world(tmp_path, monkeypatch, route="bugfix",
                                     stories=(STORY,))
    req = str((cycle_read(root, cid) or {}).get("request", ""))

    _code, data, err = _survey(root)
    assert "descoped" in str(data.get("error", "")), (data, err)
    assert "no release" in str(data.get("error", "")), (data, err)
    assert data.get("run_id", "") == "", data

    record = cycle_read(root, cid) or {}
    assert record.get("closed"), record
    assert record.get("version", None) == "", record
    closure = closure_read(root, cid, "story", STORY) or {}
    assert closure.get("descoped") == f"blocked.feature@{cid}", closure
    assert request_read(root, req)["status"] == "dropped"
    assert _closes(state_dir) == 0


# ------------------------- the landed file's twelve cases, pull-request twins ---


def _pr_twelve(tmp_path, monkeypatch) -> None:
    """The landed file's cases on a pull-request-mode world: the landed
    module's ``make_story_project`` name is wrapped so every world it
    builds gets the pr overlay, and the sample builder's ``admit`` stamps
    the story's target as the real admission does (pr mode's ``close_pull``
    reads it where local mode answers ``none``). The landed file itself is
    not edited."""
    import tests.unit.survey_build_project as sbp_module
    import tests.unit.test_fix_feature_dead_end as dead_end

    real_make = dead_end.make_story_project

    def pr_maker(*args, **kw):
        root = real_make(*args, **kw)
        _overlay(root, Path(root).parent / f"{Path(root).name}-overlay",
                 monkeypatch)
        return root

    monkeypatch.setattr(dead_end, "make_story_project", pr_maker)

    real_admit = sbp_module.admit

    def admit_with_target(root, cid, story, *, admitted_by="plan"):
        real_admit(root, cid, story, admitted_by=admitted_by)
        closure = closure_read(root, cid, "story", story) or {}
        if not (closure.get("delivery") or {}).get("branch"):
            _stamp_target(root, cid, story,
                          _git(root, "rev-parse", TARGET).strip())

    monkeypatch.setattr(sbp_module, "admit", admit_with_target)


def test_pr_the_descope_takes_the_story_out_and_closes_the_cycle(
        tmp_path, monkeypatch):
    """(iv) The landed case on a pr world: the descope stands, the cycle
    closes with no release. Red on the base: the survey stopped."""
    _pr_twelve(tmp_path, monkeypatch)
    import tests.unit.test_fix_feature_dead_end as dead_end

    dead_end.test_the_descope_takes_the_story_out_and_closes_the_cycle(
        tmp_path / "case")


def test_pr_the_persons_close_repairs_a_killed_survey(tmp_path, monkeypatch):
    """(iv) The landed case on a pr world."""
    _pr_twelve(tmp_path, monkeypatch)
    import tests.unit.test_fix_feature_dead_end as dead_end

    dead_end.test_the_persons_close_repairs_a_killed_survey(tmp_path / "case")


def test_pr_the_persons_close_after_the_descope_refuses_until_a_survey_ran(
        tmp_path, monkeypatch):
    """(iv) The landed case on a pr world. Red on the base: the survey never
    descoped."""
    _pr_twelve(tmp_path, monkeypatch)
    import tests.unit.test_fix_feature_dead_end as dead_end

    dead_end.test_the_persons_close_after_the_descope_refuses_until_a_survey_ran(
        tmp_path / "case")


def test_pr_a_worktree_the_removal_could_not_take_is_named_in_the_answer(
        tmp_path, monkeypatch):
    """(iv) The landed case on a pr world: a kept worktree is loud, the pr
    mode's close of no pull request notwithstanding."""
    _pr_twelve(tmp_path, monkeypatch)
    import tests.unit.test_fix_feature_dead_end as dead_end

    dead_end.test_a_worktree_the_removal_could_not_take_is_named_in_the_answer(
        tmp_path / "case")


def test_pr_a_request_typed_before_the_descope_starts_after_it(
        tmp_path, monkeypatch):
    """(iv) The landed case on a pr world."""
    _pr_twelve(tmp_path, monkeypatch)
    import tests.unit.test_fix_feature_dead_end as dead_end

    dead_end.test_a_request_typed_before_the_descope_starts_after_it(
        tmp_path / "case")


def test_pr_a_request_typed_after_the_close_opens_its_cycle_at_once(
        tmp_path, monkeypatch):
    """(iv) The landed case on a pr world."""
    _pr_twelve(tmp_path, monkeypatch)
    import tests.unit.test_fix_feature_dead_end as dead_end

    dead_end.test_a_request_typed_after_the_close_opens_its_cycle_at_once(
        tmp_path / "case")


def test_pr_one_merged_and_one_blocked_story_releases_the_merged_one(
        tmp_path, monkeypatch):
    """(iv) The landed case on a pr world: the merged story is released, its
    pull request — had it one — not the frame's to close."""
    _pr_twelve(tmp_path, monkeypatch)
    import tests.unit.test_fix_feature_dead_end as dead_end

    dead_end.test_one_merged_and_one_blocked_story_releases_the_merged_one(
        tmp_path / "case")


def test_pr_a_kept_story_stops_the_survey_and_the_next_survey_repeats(
        tmp_path, monkeypatch):
    """(iv) The landed case on a pr world: a story kept for a true reason
    still stops the survey, and the person is asked."""
    _pr_twelve(tmp_path, monkeypatch)
    import tests.unit.test_fix_feature_dead_end as dead_end

    dead_end.test_a_kept_story_stops_the_survey_and_the_next_survey_repeats(
        tmp_path / "case")


def test_pr_an_open_or_retry_decision_changes_nothing(tmp_path, monkeypatch):
    """(iv) The landed case on a pr world: the frame's ``retry`` and open
    answers are not touched."""
    _pr_twelve(tmp_path, monkeypatch)
    import tests.unit.test_fix_feature_dead_end as dead_end

    dead_end.test_an_open_or_retry_decision_changes_nothing(tmp_path / "case")


def test_pr_an_unrouted_cycle_rejected_decision_ends_like_a_fast_one(
        tmp_path, monkeypatch):
    """(iv) The landed case on a pr world: the route never written ends the
    same way."""
    _pr_twelve(tmp_path, monkeypatch)
    import tests.unit.test_fix_feature_dead_end as dead_end

    dead_end.test_an_unrouted_cycle_rejected_decision_ends_like_a_fast_one(
        tmp_path / "case")


def test_pr_a_standard_route_rejected_decision_changes_nothing(
        tmp_path, monkeypatch):
    """(iv) The landed case on a pr world: a standard route's stories ride
    the checkpoint."""
    _pr_twelve(tmp_path, monkeypatch)
    import tests.unit.test_fix_feature_dead_end as dead_end

    dead_end.test_a_standard_route_rejected_decision_changes_nothing(
        tmp_path / "case")


def test_pr_the_pages_state_the_dead_end_rule(tmp_path, monkeypatch):
    """(iv) The landed case on a pr world: the pages name the rule."""
    _pr_twelve(tmp_path, monkeypatch)
    import tests.unit.test_fix_feature_dead_end as dead_end

    dead_end.test_the_pages_state_the_dead_end_rule(tmp_path / "case")


# ----------------------------------------------------- nothing wider (v) ---


def test_nothing_wider_cells_a_b_c_e_f_g_keep_the_bases_answers(
        tmp_path, monkeypatch):
    """(v) Cells A, B, C, E, F and G of the launch measurement answer as on
    the base, word for word, and no ``pr close`` reaches the double: no
    decision (A); the frame's decision rejected on a product cycle (B); on
    a standard-route feature cycle (C); the frame's decision open (E); one
    settled ``retry`` (F); the story merged (G)."""
    root, cid, state_dir = _pr_world(tmp_path, monkeypatch, route="bugfix",
                                     pulled=(STORY,), with_frame="none")
    from vsdd.delivery.governed import close_pull

    # A: an open pull, no decision
    answer = close_pull(root, cid, STORY)
    assert answer == {"ok": False, "state": "kept", "pr": "",
                      "error": f"{STORY} holds no rejected decision"}, answer
    assert _closes(state_dir) == 0
    assert _pull_states(state_dir).get("1") == "OPEN"

    # C: a feature cycle on the standard route, frame rejected
    root, cid, state_dir = _pr_world(
        tmp_path, monkeypatch, route="standard", name="pr-world-standard",
        pulled=(STORY,), with_frame="descope")
    answer = close_pull(root, cid, STORY)
    assert answer["state"] == "kept", answer
    assert answer["error"] == f"{STORY} holds no rejected decision", answer
    assert _closes(state_dir) == 0

    # E: the frame's decision open
    root, cid, state_dir = _pr_world(tmp_path, monkeypatch, route="bugfix",
                                     name="pr-world-open", pulled=(STORY,),
                                     with_frame="open")
    answer = close_pull(root, cid, STORY)
    assert answer["state"] == "kept", answer
    assert answer["error"] == f"{STORY} holds no rejected decision", answer
    assert _closes(state_dir) == 0

    # F: the frame's decision settled retry (stored approved)
    root, cid, state_dir = _pr_world(tmp_path, monkeypatch, route="bugfix",
                                     name="pr-world-retry", pulled=(STORY,),
                                     with_frame="retry")
    answer = close_pull(root, cid, STORY)
    assert answer["state"] == "kept", answer
    assert answer["error"] == f"{STORY} holds no rejected decision", answer
    assert _closes(state_dir) == 0

    # G: the story merged
    root, cid, state_dir = _pr_world(tmp_path, monkeypatch, route="bugfix",
                                     name="pr-world-merged", pulled=(STORY,),
                                     merged=(STORY,))
    answer = close_pull(root, cid, STORY)
    assert answer == {"ok": False, "state": "kept", "pr": "",
                      "error": f"{STORY} is delivered"}, answer
    assert _closes(state_dir) == 0
    assert _pull_states(state_dir).get("1") == "OPEN"


def test_nothing_wider_cell_b_a_product_cycle(tmp_path, monkeypatch):
    """(v) Cell B: the frame's decision rejected on a PRODUCT cycle keeps
    the story — the kind condition, with the route and the target stamped
    so the kind is the one failing condition. Green on the base."""
    root = make_story_project(tmp_path / "product-world")
    _overlay(root, tmp_path / "product-world-overlay", monkeypatch)
    sbp_admit(root, "c-1", STORY)
    record = dict(cycle_read(root, "c-1"))
    record["route"] = ""  # the sample product cycle carries `standard`
    cycle_write(root, record)
    _stamp_target(root, "c-1", STORY, _git(root, "rev-parse", TARGET).strip())
    _block(root, "c-1", choice="descope")

    from vsdd.delivery.governed import close_pull

    answer = close_pull(root, "c-1", STORY)
    assert answer == {"ok": False, "state": "kept", "pr": "",
                      "error": f"{STORY} holds no rejected decision"}, answer


def test_nothing_wider_cell_h_the_trailer_proof_speaks(tmp_path, monkeypatch):
    """(v) Cell H: with the predicate held, the NEXT proof speaks — the
    pull request kept for lacking the story's trailer line, still kept,
    still no ``pr close``. Red on the base: the predicate spoke instead."""
    root, cid, state_dir = _pr_world(
        tmp_path, monkeypatch, route="bugfix", pulled=(STORY,),
        trailer=False)
    from vsdd.config import load
    from vsdd.state.surveys.units import descope

    answer = descope(root, cid, STORY, _stored_frame(root, cid),
                     config=load(Path(root) / ".factory" / "factory.toml"))
    assert answer["state"] == "kept", answer
    assert "lacks the story's trailer line" in answer["error"], answer
    assert _closes(state_dir) == 0
    assert _pull_states(state_dir).get("1") == "OPEN"


def test_nothing_wider_another_cycles_frame_decision_does_not_count(
        tmp_path, monkeypatch):
    """(v) A second feature cycle's rejected frame decision does not count
    for this cycle's story: a past feature cycle's frame stands rejected in
    the same store, and the live cycle's story is kept all the same."""
    from vsdd.delivery.governed import close_pull
    from vsdd.state.cycles import cycle_open
    from vsdd.state.requests import request_new

    root, cid, state_dir = _pr_world(tmp_path, monkeypatch, route="bugfix",
                                     with_frame="descope")
    _code, data, _err = _survey(root)  # the past cycle closes, descoped
    assert "descoped" in str(data.get("error", "")), (data, _err)
    record = cycle_read(root, cid) or {}
    assert record.get("closed"), record

    req = request_new(root, title="The next change", body="A change request\n")
    live = cycle_open(root, kind="feature", title="The next change",
                      request=str(req["id"]))
    live_cid = str(live["id"])
    live_record = dict(cycle_read(root, live_cid))
    live_record["route"] = "bugfix"
    cycle_write(root, live_record)
    _second_story(root, live_cid, SECOND_STORY)
    _worktree(root, SECOND_STORY)
    _stamp_target(root, live_cid, SECOND_STORY,
                  _git(root, "rev-parse", TARGET).strip())

    answer = close_pull(root, live_cid, SECOND_STORY)
    assert answer["state"] == "kept", answer
    assert answer["error"] == f"{SECOND_STORY} holds no rejected decision", answer
    assert _closes(state_dir) == 0


def test_nothing_wider_a_wave_story_of_a_standard_route_is_kept(
        tmp_path, monkeypatch):
    """(v) A story of a wave on a standard route — the frame's decision
    rejected — is closed on its own rejected decision or ``merge.<story>``
    alone."""
    root, cid, state_dir = _pr_world(tmp_path, monkeypatch, route="standard",
                                     name="pr-world-wave", with_frame="descope")
    admitted = closure_read(root, cid, "story", STORY) or {}
    assert admitted.get("admitted_by"), admitted  # a real story of the cycle

    from vsdd.delivery.governed import close_pull

    answer = close_pull(root, cid, STORY)
    assert answer["state"] == "kept", answer
    assert answer["error"] == f"{STORY} holds no rejected decision", answer
    assert _closes(state_dir) == 0


# ----------------------------------------------- the tie of the three places ---


def test_the_tie_helper_and_the_cycles_head_conditions(tmp_path):
    """(vi) Over every (kind, route, the frame decision's stored status)
    world — the kinds ``surveys/feature.py::survey_begin`` opens beside the
    product kind: ``hotfix`` and ``feature``: the helper holds exactly
    where the head of ``state.cycles._descoped_feature``'s three conditions
    hold, for every kind the survey opens beside the product kind, played
    through ``cycle_dropped`` on a cycle with no story. Red on the base:
    the helper is not there; red while the helper asked kind ``feature``
    alone: every hotfix world."""
    from vsdd.delivery.governed import _frame_descoped

    for kind in ("feature", "hotfix", "product"):
        for route in ("", "trivial", "bugfix", "hotfix", "standard"):
            for status in ("none", "open", "rejected", "approved"):
                name = f"tie-{kind}-{route or 'unrouted'}-{status}"
                root = make_story_project(tmp_path / name)
                if kind == "hotfix":
                    cid = _hotfix_cycle(root, route)
                elif kind == "feature" and route == "":
                    cid = _unrouted_cycle(root)[0]
                else:
                    cid = _feature_cycle(root, route)
                    if kind == "product":
                        record = dict(cycle_read(root, cid))
                        record["kind"] = "product"
                        record["route"] = route
                        cycle_write(root, record)
                _frame(root, cid, status)
                want = (kind in ("feature", "hotfix")
                        and route in ("", "trivial", "bugfix", "hotfix")
                        and status == "rejected")
                assert _frame_descoped(root, cid) is want, (name,)
                head = want
                assert cycle_dropped(root, cid) is head, (name,)


def test_the_tie_units_reaches_the_descope_exactly_there(tmp_path):
    """(vi) And over every (route, the frame decision's stored status)
    world of a cycle with one undelivered story, of every kind the feature
    survey opens — ``feature`` and ``hotfix``:
    ``surveys/feature.py::units`` reaches ``_descope_out`` exactly where the
    helper holds — the story's closure reads descoped there and stands
    elsewhere. Red on the base: the helper is not there; red while the
    helper asked kind ``feature`` alone: every hotfix world."""
    from vsdd.delivery.governed import _frame_descoped
    from vsdd.state.surveys import feature as feature_frame

    for kind in ("feature", "hotfix"):
        for route in ("", "trivial", "bugfix", "hotfix", "standard"):
            for status in ("none", "open", "rejected", "approved"):
                name = f"units-{kind}-{route or 'unrouted'}-{status}"
                root = make_story_project(tmp_path / name)
                if kind == "hotfix":
                    cid = _hotfix_cycle(root, route)
                elif route == "":
                    cid = _unrouted_cycle(root)[0]
                else:
                    cid = _feature_cycle(root, route)
                sbp_admit(root, cid, STORY)
                _stamp_target(root, cid, STORY,
                              _git(root, "rev-parse", TARGET).strip())
                _frame(root, cid, status)
                want = (route in ("", "trivial", "bugfix", "hotfix")
                        and status == "rejected")
                ctx = SimpleNamespace(root=root, cycle=cid,
                                      frame=SimpleNamespace(workflow="feature"),
                                      run_id="run-tie", errors=[])
                try:
                    feature_frame.units(ctx)
                    stopped = ""
                except Exception as exc:  # noqa: BLE001 - either ending is read
                    stopped = str(exc)
                closure = closure_read(root, cid, "story", STORY) or {}
                assert (closure.get("descoped") or "") == (
                    f"blocked.feature@{cid}" if want else ""), (name, stopped)
                assert (_frame_descoped(root, cid) is want), (name, stopped)
                if want:
                    # the descope itself went through on both kinds alike --
                    # the closure and the helper agree above; the survey's
                    # stop is only held to name one of the two endings: the
                    # dead end's own sentence where the cycle's close
                    # followed, and the older 'could not be closed' where
                    # the close refused (the sealed commit's answer for the
                    # hotfix worlds, kept standing here)
                    assert ("descoped" in stopped
                            or "could not be closed" in stopped), (name, stopped)


# ------------------------------------------------------- the callers (vii) ---


def _descope_and_close_call_sites(package_root=None) -> dict:
    """The (file, enclosing function) of every load of ``close_pull`` or
    ``descope`` in the plugin's Python, read with ast — a call, a reference
    or an attribute alike, through a plain name or through
    ``governed.close_pull(...)``, the form this module is called with —
    each credited to its innermost enclosing definition (a load inside a
    nested def is the nested def's, not the outer's), one outside any def
    to ``<module>`` or to the enclosing class's name. A load of a local
    name an ``import from`` bound to one of the two counts for the name it
    imported; the bindings are gathered per file, one pass over the whole
    tree before the owners are read, so a binding inside a try, an if or a
    with, or at module level after the def that loads it, reaches every
    load of the file (fix-frame-descope-pr-C2-1). A package root given in
    place of the plugin's own is walked the same way."""
    if package_root is None:
        import vsdd

        package_root = Path(vsdd.__file__).resolve().parent
    root = Path(package_root)
    names = ("close_pull", "descope")
    sites = {name: set() for name in names}

    def walk(node, owner, rel, aliased):
        for child in ast.iter_child_nodes(node):
            owning = owner
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                owning = child.name
            elif isinstance(child, ast.ClassDef):
                owning = child.name
            elif isinstance(child, ast.ImportFrom):
                local = {
                    alias.asname or alias.name: alias.name
                    for alias in child.names
                    if alias.name in names
                }
                if local:
                    aliased = {**aliased, **local}
            elif isinstance(child, ast.Name):
                if isinstance(child.ctx, ast.Load):
                    original = child.id if child.id in names else aliased.get(child.id)
                    if original:
                        sites[original].add((rel, owner))
            elif isinstance(child, ast.Attribute):
                if child.attr in names:
                    sites[child.attr].add((rel, owner))
            walk(child, owning, rel, aliased)

    for path in sorted(root.rglob("*.py")):
        rel = path.relative_to(root).as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8"))
        # per file, the bindings are gathered first, one pass over the whole
        # tree: wherever the file binds a local name for one of the two --
        # inside a try, an if or a with, at module level after the def that
        # loads it -- the binding reaches every load of the file
        # (fix-frame-descope-pr-C2-1)
        aliased = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                local = {
                    alias.asname or alias.name: alias.name
                    for alias in node.names
                    if alias.name in names
                }
                aliased.update(local)
        walk(tree, "<module>", rel, aliased)
    return sites


def test_the_callers_of_close_pull_and_descope_are_only_these(tmp_path):
    """(vii) ``close_pull`` is called from ``surveys/units.py::descope``
    alone, and ``descope`` from exactly five places — the story units' own
    rejected decision, the row's rejected ``merge.<story>``, the feature
    survey's ``_descope_out``, the verify survey's ``_admit_into_run``, and
    the story's own run at ``survey_begin`` (co-final-product-418-C2-1,
    Q1 way (i), T1: on a fast route a story whose blocking decision is
    stored rejected is taken out by its own run, the taking-out standing
    behind ``begin``, under the run's lock — ORCH-2196 N2)
    (co-final-product-299: a fix story an ended verify run admitted, whose
    blocking decision is stored rejected (a spec-gap, a blocked, a finding
    or a merge decision; a merge's reject among them), is taken out by the
    next verification's first step through the same ``descope``, which
    alone closes the story's pull request). The walk sees the attribute
    form too — the
    form the plugin calls this module with (``governed.measure``,
    ``governed.record``, ...) — and credits a load inside a nested def to
    the nested def, a load outside any def to ``<module>`` or the enclosing
    class's name, and a load of a local name an import bound to the name it
    imported, however the file binds it: under an alias inside a def, or
    lazily, inside a try (fix-frame-descope-pr-C2-1). A new caller turns
    this case red and is read before it lands."""
    sites = _descope_and_close_call_sites()
    assert sites["close_pull"] == {("state/surveys/units.py", "descope")}, sites
    assert sites["descope"] == {
        ("state/surveys/units.py", "admit_units"),
        ("state/surveys/row_units.py", "child_stories"),
        ("state/surveys/story.py", "survey_begin"),
        ("state/surveys/feature.py", "_descope_out"),
        ("state/surveys/verify.py", "_admit_into_run"),
    }, sites

    # the attribute form is seen (red while the walk counted plain names
    # only: this module found nothing), and the nested def's call is the
    # nested def's
    package = tmp_path / "pkg"
    package.mkdir()
    (package / "caller.py").write_text(
        "def caller(root, c, s):\n"
        "    from ..delivery import governed\n"
        "    return governed.close_pull(root, c, s)\n",
        encoding="utf-8")
    (package / "nested.py").write_text(
        "def outer(root, c, s):\n"
        "    def inner():\n"
        "        return governed.descope(root, c, s)\n"
        "    return inner()\n",
        encoding="utf-8")
    # the three spellings fix-frame-descope-pr-C2-1 measured as missed: a
    # module-level lambda, a lambda in a class body, and an import under
    # another name inside a def
    (package / "spellings.py").write_text(
        "CLOSERS = {'pr': lambda r, c, s: governed.close_pull(r, c, s)}\n"
        "class K:\n"
        "    shut = staticmethod(lambda r, c, s: governed.descope(r, c, s))\n"
        "def aliased(root, c, s):\n"
        "    from ..delivery.governed import close_pull as shut\n"
        "    return shut(root, c, s)\n",
        encoding="utf-8")
    # and the lazy import the confirmation of the round measured as still
    # missed: bound inside a try, read after the try is done -- seen with
    # its def as owner
    (package / "lazy.py").write_text(
        "def lazy(root, c, s):\n"
        "    try:\n"
        "        from ..delivery.governed import close_pull as shut\n"
        "    except ImportError:\n"
        "        return None\n"
        "    return shut(root, c, s)\n",
        encoding="utf-8")
    # and loads that are no call (co-final-product-82-C2-1): the walk counts
    # every load of either name, called or not -- an attribute kept in a
    # module-level table, a plain name handed to functools.partial inside a
    # def -- so a file that holds the function for a later call is named
    # too; a walk that counted calls alone passes this file unnamed
    (package / "loads.py").write_text(
        "from ..delivery import governed\n"
        "TABLE = {'pr': governed.descope}\n"
        "def bind(r):\n"
        "    import functools\n"
        "    from ..delivery.governed import close_pull\n"
        "    return functools.partial(close_pull, r)\n",
        encoding="utf-8")
    seen = _descope_and_close_call_sites(package)
    assert seen["close_pull"] == {
        ("caller.py", "caller"),
        ("lazy.py", "lazy"),
        ("loads.py", "bind"),
        ("spellings.py", "<module>"),
        ("spellings.py", "aliased"),
    }, seen
    assert seen["descope"] == {
        ("loads.py", "<module>"),
        ("nested.py", "inner"),
        ("spellings.py", "K"),
    }, seen


# -------------------------------------------------------- the page (viii) ---


def test_the_page_states_the_predicates_frame_case():
    """(viii) The page's predicate clause states the frame's case in the
    page's own words — and, since the second round (ORCH-729), that a
    story another clone holds is not descoped and the host is not asked —
    and stays one file under the size rule."""
    text = design_path("topics/governed-delivery.md").read_text(encoding="utf-8")
    joined = " ".join(text.split())  # the clause reads across the wrap
    assert "blocked.feature" in joined, text[-2000:]
    assert "[[workflow:feature]]" in joined
    assert "fast route" in joined
    assert "kind `feature` or `hotfix`" in joined, text[-2000:]
    assert "another clone holds is not descoped" in joined, text[-2000:]
    assert "the host is not asked" in joined, text[-2000:]
    assert "[[topic:team-claims]]" in joined, text[-2000:]
    assert "merged_sha" in joined  # the other readings stand beside the clause
    assert "trailer line" in text
    assert len(text.encode("utf-8")) < 16384


def test_the_merge_reject_clause_names_a_held_story():
    """fix-frame-descope-pr-r2-C1-2: the merge decision's `reject` sentence
    in topics/human-stops.md carries the clause for a story another clone
    holds — since ORCH-729 the survey's descope (``state/surveys/
    units.py::descope``) reads the claim first among its proofs, so a held
    story is kept with the claim's own refusal and the host is never asked
    to close its pull request. The clause is word for word the rider's."""
    text = design_path("topics/human-stops.md").read_text(encoding="utf-8")
    joined = " ".join(text.split())  # the clause reads across the wrap
    clause = ("`reject`: the next survey closes the pull request and the "
              "story is descoped; with team use on, a story another clone "
              "holds is kept with the claim's own refusal and its pull "
              "request is not touched ([[topic:team-claims]]).")
    assert clause in joined, joined[joined.index("`reject`:"):][:600]
    assert "[[topic:team-claims]]" in joined, text[-2000:]
    assert len(text.encode("utf-8")) < 16384


def test_the_pages_name_the_two_kinds_of_the_close():
    """The close of a descoped cycle with no version serves both kinds the
    feature survey opens (fix-frame-descope-pr-C1-3): each page says the
    two kinds where it said `a feature cycle` alone, and keeps the
    dead-end words the landed dead-end case reads."""
    topics = design_path("topics/cycles.md").read_text(encoding="utf-8")
    joined = " ".join(topics.split())
    assert "kind `feature` or `hotfix`" in joined, topics[-2000:]
    assert "descoped" in joined  # the dead-end case's words stand
    assert "no version" in joined

    command = design_path("commands/cycle-close.md").read_text(encoding="utf-8")
    joined = " ".join(command.split())
    assert "kind `feature` or `hotfix`" in joined, command[-2000:]
    assert "blocked.feature" in joined  # the dead-end case's words stand
    assert "fast" in joined
    for text in (topics, command):
        assert len(text.encode("utf-8")) < 16384
# ------------------------------------------------- the team's claim read ---
# The second round (ORCH-729): with team use on, nothing of a story another
# clone holds is touched by a descope. The claim is read FIRST among
# descope's proofs, before the worktree's and before close_pull is asked.


def _team(root, cid, sd, holders: dict) -> None:
    """Team use on, the state branch pushed, a clone record, one ``vsdd
    sync``, then the claims of ``holders`` (a story, who holds it:
    ``elsewhere`` — another clone's id —, ``here``, ``free``, or
    ``unreadable`` for a claim file that does not parse) written and
    pushed. The shape the round's measure worlds are built in."""
    from vsdd.state import claims
    from vsdd.state.clone import clone_new

    _repo.set_keys(root, "team", enabled=True)
    mount = Path(root) / ".factory"
    _git(mount, "add", "-A")
    _git(mount, "commit", "-qm", "vsdd test: team on")
    _git(mount, "push", "-q", "up",
         "refs/heads/factory-artifacts:refs/heads/factory-artifacts")
    clone_new(root, how="switched", label="clone-a",
              remote_head=_git(mount, "rev-parse", "HEAD").strip())
    code, data, err = _cli(root, "sync", "--json")
    assert code == 0 and data.get("state") == "synced", (code, data, err)
    mine = claims.clone_id(root)
    assert mine, "the clone record is read"
    wrote = False
    for story, holder in holders.items():
        if holder == "free":
            continue
        path = claims.claim_path(root, cid, f"story.{story}")
        path.parent.mkdir(parents=True, exist_ok=True)
        if holder == "unreadable":
            path.write_text("{ not json", encoding="utf-8")
            wrote = True
            continue
        record = {
            "schema": 1, "scope": f"story.{story}", "cycle": cid,
            "workflow": "story", "subject": story,
            "holder": {"name": "B", "email": "b@x.invalid",
                       "clone": mine if holder == "here" else OTHER},
            "run": "r-other", "at": "2026-11-26T14:02:11Z", "plugin": "1.0.0",
        }
        path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        wrote = True
    if not wrote:
        return
    _git(mount, "add", "-A")
    _git(mount, "commit", "-qm", "vsdd test: the claims")
    _git(mount, "push", "-q", "up",
         "refs/heads/factory-artifacts:refs/heads/factory-artifacts")


def _held_answer(root, cid, story: str) -> str:
    """The claim's own refusal for ``story``, the function's answer, never
    a literal (its words differ between trees)."""
    from vsdd.state import claims

    return claims.m_held(f"story.{story}", cid,
                         claims.read(root, cid, f"story.{story}") or {})


def test_the_teams_descope_keeps_a_story_held_elsewhere(tmp_path, monkeypatch):
    """ORCH-729 (i): the frame's descope, the story's claim held by ANOTHER
    clone: the survey exits 1 with the claim's own refusal, the double's
    log gains no call at all after the world is built (the sealed commit
    makes three: pr list, pr close, pr view), the pull request reads OPEN,
    the closure's file is byte for byte the file before the survey, the
    story's worktree stands and the claim's file is unchanged. Red on the
    sealed commit: one ``pr close`` and a survey that stopped in the
    store's claim guard."""
    root, cid, state_dir = _pr_world(tmp_path, monkeypatch, route="bugfix",
                                     pulled=(STORY,), with_frame="descope")
    _team(root, cid, state_dir, {STORY: "elsewhere"})
    from vsdd.state import claims
    from vsdd.state.worktrees import story_path

    claim_file = claims.claim_path(root, cid, f"story.{STORY}")
    claim_bytes = claim_file.read_bytes()
    closure_file = (Path(root) / ".factory" / "cycles" / cid / "units"
                    / f"story.{STORY}.json")
    closure_bytes = closure_file.read_bytes()
    calls_before = len(control.calls(state_dir))

    code, data, err = _survey(root)
    assert code == 1, (code, data, err)
    assert data.get("error") == _held_answer(root, cid, STORY), (data, err)
    assert len(control.calls(state_dir)) == calls_before, \
        (calls_before, control.calls(state_dir)[-3:])
    assert _pull_states(state_dir).get("1") == "OPEN"
    assert closure_file.read_bytes() == closure_bytes, "the closure moved"
    assert claim_file.read_bytes() == claim_bytes, "the claim moved"
    assert story_path(root, STORY).exists(), "the worktree stands"


def test_a_deadline_an_earlier_test_file_spent_does_not_reach_the_survey(
        tmp_path, monkeypatch):
    """ORCH-824's guard, in no order but its own: the take's deadline is
    one a process, and a test file that ran earlier in the same pytest
    process may have spent it. The world of the test above, then the
    deadline set a second into the past by hand, as such a file leaves it:
    the survey still exits 1 with the claim's own refusal, because every
    in-process run of ``vsdd`` in this file starts the deadline anew
    (``_each_run_of_vsdd_is_a_fresh_process``). Red without that fixture's
    wrapper: the survey answers 'the take budget of 30 s is spent'."""
    root, cid, state_dir = _pr_world(tmp_path, monkeypatch, route="bugfix",
                                     pulled=(STORY,), with_frame="descope")
    _team(root, cid, state_dir, {STORY: "elsewhere"})
    from vsdd.state import claims

    claims._budget_until = time.monotonic() - 1.0
    code, data, err = _survey(root)
    assert code == 1, (code, data, err)
    assert data.get("error") == _held_answer(root, cid, STORY), (data, err)


def test_the_teams_descope_two_stories_the_second_held_elsewhere(
        tmp_path, monkeypatch):
    """ORCH-729 (ii): two undelivered stories, the second held elsewhere:
    exactly one ``pr close`` — the first story's —, the second story's pull
    request OPEN and its closure untouched, and the survey's error is the
    second story's M-HELD. Red on the sealed commit: two closes."""
    root, cid, state_dir = _pr_world(
        tmp_path, monkeypatch, route="bugfix", name="pr-world-t2",
        stories=(STORY, SECOND_STORY), pulled=(STORY,), with_frame="descope")
    second = SimpleNamespace(root=root, story=SECOND_STORY, cycle=cid,
                             state_dir=state_dir)
    _push_story(second)
    _open_pull(second, with_trailer=True)
    _team(root, cid, state_dir, {STORY: "free", SECOND_STORY: "elsewhere"})

    code, data, err = _survey(root)
    assert code == 1, (code, data, err)
    assert data.get("error") == _held_answer(root, cid, SECOND_STORY), (data, err)
    assert _closes(state_dir) == 1, control.calls(state_dir)
    states = _pull_states(state_dir)
    assert states.get("1") == "CLOSED", states
    assert states.get("2") == "OPEN", states
    taken = closure_read(root, cid, "story", STORY) or {}
    assert taken.get("descoped") == f"blocked.feature@{cid}", taken
    held = closure_read(root, cid, "story", SECOND_STORY) or {}
    assert held.get("state") == "open", held
    assert held.get("descoped", "") == "", held


def test_the_teams_descope_on_a_hotfix_cycle_keeps_a_held_story(
        tmp_path, monkeypatch):
    """ORCH-729 (iii): the same on a HOTFIX cycle — no ``pr close``, the
    pull request OPEN, the survey's error the claim's own refusal. Red on
    the sealed commit: one ``pr close``."""
    root, cid, state_dir = _pr_world(
        tmp_path, monkeypatch, route="hotfix", kind="hotfix",
        name="pr-world-held-hotfix", pulled=(STORY,), with_frame="descope")
    _team(root, cid, state_dir, {STORY: "elsewhere"})
    calls_before = len(control.calls(state_dir))

    code, data, err = _survey(root)
    assert code == 1, (code, data, err)
    assert data.get("error") == _held_answer(root, cid, STORY), (data, err)
    assert len(control.calls(state_dir)) == calls_before
    assert _pull_states(state_dir).get("1") == "OPEN"
    held = closure_read(root, cid, "story", STORY) or {}
    assert held.get("state") == "open", held


def test_the_claim_read_is_the_first_of_the_proofs(tmp_path, monkeypatch):
    """ORCH-729 (iv): the claim elsewhere AND the story's worktree on
    another branch — the answer is the claim's sentence, not the
    worktree's: the claim is read first among descope's proofs. Red on the
    sealed commit: the worktree's sentence answers there."""
    root, cid, state_dir = _pr_world(tmp_path, monkeypatch, route="bugfix",
                                     name="pr-world-first-proof",
                                     pulled=(STORY,), with_frame="descope")
    _team(root, cid, state_dir, {STORY: "elsewhere"})
    from vsdd.config import load
    from vsdd.state.surveys.units import descope
    from vsdd.state.worktrees import story_path

    tree = story_path(root, STORY)
    _git(tree, "checkout", "-q", "-b", "a-branch-that-is-not-the-storys")

    answer = descope(root, cid, STORY, _stored_frame(root, cid),
                     config=load(Path(root) / ".factory" / "factory.toml"))
    assert answer.get("state") == "kept", answer
    assert answer.get("error") == _held_answer(root, cid, STORY), answer
    assert "is not the story's work" not in answer.get("error", ""), answer
    assert _closes(state_dir) == 0
    assert _pull_states(state_dir).get("1") == "OPEN"


def test_an_unreadable_claim_file_keeps_the_story(tmp_path, monkeypatch):
    """ORCH-729 (v): a claim file that does not parse reads ``elsewhere``
    (5.4 (1)) — the story is kept, no call of the host, and the answer
    carries M-HELD's own words for an unreadable claim."""
    root, cid, state_dir = _pr_world(tmp_path, monkeypatch, route="bugfix",
                                     name="pr-world-unreadable",
                                     pulled=(STORY,), with_frame="descope")
    _team(root, cid, state_dir, {STORY: "unreadable"})
    from vsdd.config import load
    from vsdd.state import claims
    from vsdd.state.surveys.units import descope

    claim = claims.read(root, cid, f"story.{STORY}")
    assert claim.get("unreadable"), claim
    calls_before = len(control.calls(state_dir))

    answer = descope(root, cid, STORY, _stored_frame(root, cid),
                     config=load(Path(root) / ".factory" / "factory.toml"))
    assert answer.get("state") == "kept", answer
    assert answer.get("error") == _held_answer(root, cid, STORY), answer
    assert "an unreadable claim" in answer.get("error", ""), answer
    assert len(control.calls(state_dir)) == calls_before
    assert _pull_states(state_dir).get("1") == "OPEN"


def test_a_claim_here_free_and_team_off_descope_as_sealed(
        tmp_path, monkeypatch):
    """ORCH-729 (vi): the claim ``here``, the claim ``free`` and team use
    off — each descopes as on the sealed commit: one ``pr close``, the
    pull request read back CLOSED, the closure closed with the frame's
    qualified id, the cycle closed with no release."""
    for holder in ("here", "free", "off"):
        name = f"pr-world-held-{holder}"
        root, cid, state_dir = _pr_world(
            tmp_path, monkeypatch, route="bugfix", name=name,
            pulled=(STORY,), with_frame="descope")
        if holder == "off":
            pass
        else:
            _team(root, cid, state_dir, {STORY: holder})

        code, data, err = _survey(root)
        assert "descoped" in str(data.get("error", "")), (holder, data, err)
        assert "no release" in str(data.get("error", "")), (holder, data)
        assert _closes(state_dir) == 1, (holder, control.calls(state_dir))
        assert _pull_states(state_dir).get("1") == "CLOSED", holder
        closure = closure_read(root, cid, "story", STORY) or {}
        assert closure.get("descoped") == f"blocked.feature@{cid}", closure
        record = cycle_read(root, cid) or {}
        assert record.get("closed"), record
        assert record.get("version", None) == "", record


def test_the_taken_claim_lets_the_next_survey_take_the_story_out(
        tmp_path, monkeypatch):
    """ORCH-729 (vii): the way on works — a person's ``vsdd claim take``
    story.<id> --cycle <cycle> makes the claim this clone's, and the next
    survey takes the story out: one ``pr close``, the closure descoped,
    the cycle closed with no release."""
    root, cid, state_dir = _pr_world(tmp_path, monkeypatch, route="bugfix",
                                     name="pr-world-way-on",
                                     pulled=(STORY,), with_frame="descope")
    _team(root, cid, state_dir, {STORY: "elsewhere"})

    code, data, err = _person_cli(root, "claim", "take", f"story.{STORY}",
                                  "--cycle", cid, "--json")
    assert code == 0, (code, data, err)
    assert data.get("ok") is True, (code, data, err)
    from vsdd.state import claims

    claim = claims.read(root, cid, f"story.{STORY}") or {}
    assert (claim.get("holder") or {}).get("clone") == claims.clone_id(root), claim

    code, data, err = _survey(root)
    assert "descoped" in str(data.get("error", "")), (data, err)
    assert "no release" in str(data.get("error", "")), (data, err)
    assert _closes(state_dir) == 1, control.calls(state_dir)
    assert _pull_states(state_dir).get("1") == "CLOSED"
    closure = closure_read(root, cid, "story", STORY) or {}
    assert closure.get("descoped") == f"blocked.feature@{cid}", closure
    record = cycle_read(root, cid) or {}
    assert record.get("closed"), record
    assert record.get("version", None) == "", record


def test_the_row_units_descope_keeps_a_story_held_elsewhere(
        tmp_path, monkeypatch):
    """ORCH-729 (viii), caller 2: a rejected ``merge.<story>`` of a story
    awaiting its merge, the claim held elsewhere — the row's own descope
    call (``row_units.child_stories``'s, on the delivery state its branch
    reads) is answered with M-HELD: no call of the host, the closure
    untouched, the pull request OPEN. Red on the sealed commit: the pull
    request is closed there, and the store's claim guard refuses the
    closure's write under the descope. Measured with it and named in the
    round's return: the story checkpoint's own ``apply_assessment`` writes
    the closure before the row, and under the claim's guard the write is
    refused for a held story — the full ``vsdd checkpoint`` ends in the
    guard's sentence before the row's descope is reached; that write is
    not this round's line to move."""
    import tests.unit.survey_build_project as sbp_module
    from vsdd.config import load
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.surveys.units import descope

    root, cid, state_dir = _pr_world(tmp_path, monkeypatch, route="bugfix",
                                     name="pr-world-row-held",
                                     pulled=(STORY,), with_frame="descope")
    sbp_module.await_merge(root, cid, STORY, patch_id="p1", detail="waits")
    decision_open(root, cycle=cid, kind="merge", subject=STORY,
                  packet="# the story waits to merge")
    settle_decision(root, f"merge.{STORY}@{cid}", "reject", [], "", "s-rej")
    _team(root, cid, state_dir, {STORY: "elsewhere"})
    calls_before = len(control.calls(state_dir))

    answer = descope(root, cid, STORY, {"id": f"merge.{STORY}", "kind": "merge"},
                     config=load(Path(root) / ".factory" / "factory.toml"))
    assert answer.get("state") == "kept", answer
    assert answer.get("error") == _held_answer(root, cid, STORY), answer
    held = closure_read(root, cid, "story", STORY) or {}
    assert held.get("state") == "open", held
    assert held.get("descoped", "") == "", held
    assert len(control.calls(state_dir)) == calls_before, \
        control.calls(state_dir)[-3:]
    assert _pull_states(state_dir).get("1") == "OPEN"


def test_admit_units_passes_a_held_story_over_and_descope_keeps_it(
        tmp_path, monkeypatch):
    """ORCH-729 (ix), caller 1: ``admit_units`` reads the claim before the
    admission and passes a story held elsewhere over before it reaches
    ``descope`` — no note, no call of the host, the closure untouched
    (green on the sealed commit too). And ``descope`` called directly with
    the story's own rejected decision and the claim elsewhere answers kept
    with M-HELD and no call — red on the sealed commit, where the pull
    request is closed and the store's claim guard refuses."""
    import tests.unit.survey_build_project as sbp_module
    from vsdd.config import load
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.surveys.units import admit_units, descope

    root, cid, state_dir = _pr_world(tmp_path, monkeypatch, route="bugfix",
                                     name="pr-world-admit-held",
                                     pulled=(STORY,), with_frame="descope")
    sbp_module.await_merge(root, cid, STORY, patch_id="p1", detail="waits")
    decision_open(root, cycle=cid, kind="merge", subject=STORY,
                  packet="# the story waits to merge")
    settle_decision(root, f"merge.{STORY}@{cid}", "reject", [], "", "s-rej")
    _team(root, cid, state_dir, {STORY: "elsewhere"})
    calls_before = len(control.calls(state_dir))

    answer = admit_units(root, cid, [STORY], "run-passes-over", wait=1)
    assert answer.get("units") == [], answer
    assert answer.get("notes") == [], answer
    held = closure_read(root, cid, "story", STORY) or {}
    assert held.get("state") == "open", held
    assert len(control.calls(state_dir)) == calls_before

    direct = descope(root, cid, STORY,
                     {"id": f"merge.{STORY}", "kind": "merge"},
                     config=load(Path(root) / ".factory" / "factory.toml"))
    assert direct.get("state") == "kept", direct
    assert direct.get("error") == _held_answer(root, cid, STORY), direct
    assert len(control.calls(state_dir)) == calls_before, \
        control.calls(state_dir)[-3:]
    assert _pull_states(state_dir).get("1") == "OPEN"


# ------------------------- the hotfix cycle's close (fix-frame-descope-pr-C1-3) ---


def test_a_descoped_hotfix_cycle_closes_with_no_release_pr(
        tmp_path, monkeypatch, route="hotfix"):
    """fix-frame-descope-pr-C1-3, pull-request mode: a hotfix cycle on
    route ``hotfix``, one undelivered story with an open pull request, the
    person's ``descope``: one feature survey closes the cycle with no
    release in the dead end's own sentence, the request reads ``dropped``,
    exactly one ``pr close`` read back CLOSED, and status names the next
    step. Red on the sealed commit: 'closing an open cycle needs the
    released version'."""
    root, cid, state_dir = _pr_world(
        tmp_path, monkeypatch, route=route, kind="hotfix",
        name=f"pr-world-hotfix-close-{route or 'unrouted'}",
        pulled=(STORY,), with_frame="descope-person")
    assert (cycle_read(root, cid) or {}).get("kind") == "hotfix"
    req = str((cycle_read(root, cid) or {}).get("request", ""))

    code, data, err = _survey(root)
    assert "descoped: the feature was taken out of cycle" in str(data.get("error", "")), (data, err)
    assert "the cycle is closed with no release" in str(data.get("error", "")), (data, err)
    record = cycle_read(root, cid) or {}
    assert record.get("closed"), record
    assert record.get("version", None) == "", record
    assert request_read(root, req)["status"] == "dropped"
    assert _closes(state_dir) == 1, control.calls(state_dir)
    assert _pull_states(state_dir).get("1") == "CLOSED"

    _code, status, s_err = _cli(root, "status", "--json")
    nxt = status.get("next") or {}
    assert nxt.get("kind") == "done", (status, s_err)
    assert status.get("decisions") == [], (status, s_err)


def test_a_descoped_hotfix_cycle_closes_with_no_release_pr_trivial(
        tmp_path, monkeypatch):
    """fix-frame-descope-pr-r2-C1-1: the ruled per-route case on route
    ``trivial`` — the pull-request close of the descoped hotfix cycle (the
    dead end's own sentence, the record closed with an empty version, the
    request dropped, one ``pr close`` read back CLOSED). Red on the sealed
    commit: 'closing an open cycle needs the released version'."""
    test_a_descoped_hotfix_cycle_closes_with_no_release_pr(
        tmp_path, monkeypatch, route="trivial")


def test_a_descoped_hotfix_cycle_closes_with_no_release_pr_bugfix(
        tmp_path, monkeypatch):
    """fix-frame-descope-pr-r2-C1-1: the ruled per-route case on route
    ``bugfix`` — the pull-request close of the descoped hotfix cycle (the
    dead end's own sentence, the record closed with an empty version, the
    request dropped, one ``pr close`` read back CLOSED). Red on the sealed
    commit: 'closing an open cycle needs the released version'."""
    test_a_descoped_hotfix_cycle_closes_with_no_release_pr(
        tmp_path, monkeypatch, route="bugfix")


def test_a_descoped_hotfix_cycle_closes_with_no_release_pr_unrouted(
        tmp_path, monkeypatch):
    """fix-frame-descope-pr-r2-C1-1: the ruled per-route case with no route
    written — the pull-request close of the descoped hotfix cycle (the dead
    end's own sentence, the record closed with an empty version, the
    request dropped, one ``pr close`` read back CLOSED). Red on the sealed
    commit: 'closing an open cycle needs the released version'."""
    test_a_descoped_hotfix_cycle_closes_with_no_release_pr(
        tmp_path, monkeypatch, route="")


def test_a_descoped_hotfix_cycle_closes_with_no_release_local(
        tmp_path, monkeypatch):
    """fix-frame-descope-pr-C1-3, local mode: the same world without the
    remote — one feature survey closes the hotfix cycle with no release,
    the request reads ``dropped``, status names the next step. Red on the
    sealed commit: 'closing an open cycle needs the released version'."""
    root = make_story_project(tmp_path / "local-hotfix-close")
    cid = _hotfix_cycle(root, "hotfix")
    sbp_admit(root, cid, STORY)
    _worktree(root, STORY)
    _frame(root, cid, "descope-person")
    req = str((cycle_read(root, cid) or {}).get("request", ""))

    code, data, err = _survey(root)
    assert "descoped: the feature was taken out of cycle" in str(data.get("error", "")), (data, err)
    assert "the cycle is closed with no release" in str(data.get("error", "")), (data, err)
    record = cycle_read(root, cid) or {}
    assert record.get("closed"), record
    assert record.get("version", None) == "", record
    assert request_read(root, req)["status"] == "dropped"

    _code, status, s_err = _cli(root, "status", "--json")
    nxt = status.get("next") or {}
    assert nxt.get("kind") == "done", (status, s_err)
    assert status.get("decisions") == [], (status, s_err)
