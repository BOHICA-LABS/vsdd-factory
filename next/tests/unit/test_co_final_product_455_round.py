"""co-final-product-455: the close-out's round on the second typing.

On a fast route the story's own run typed again after the story is out
ran the taking-out again under a new run's lock (ORCH-2259): the
closure's ``closed`` time moved to the later typing, and in a project
that delivers by pull request the host was asked for the story's pull
request again. The cure stands in the story frame's waits step
(:func:`vsdd.state.surveys.story._story_waits`, behind its fast-route
question, ahead of the frame's ``run_begin`` and lock): a story whose
closure already reads descoped by that decision is answered with the
same sentence and nothing is written again.

The bugfix-route cell and the pr-mode cell of the answer are held by
``test_co_final_product_428_round.py`` (the rider's named home); this
file holds the breadth: the same answer in the three fast shapes the
taking-out is reached in — the bugfix and trivial routes and the
maintenance kind (the hotfix kind's story run is refused outright).

The reds are held by next/tests/unit/co_final_product_455_breaks.json
(the row ``the-second-typing-runs-the-taking-out-again``, measured red on
b80b9669: the closure rewritten with a later ``closed``, one more ended
story run, the stand-in's ``pr list`` asked again).

The second pass (ORCH-2294): the head answer stands only where the
taking-out left nothing undone — the story's worktree does not stand —
and carries the dependents sentence the first typing's carried. The
three typed-twice tests below walk the landed worlds of
co-final-product-428 twice; where the first typing left the taking-out
half done the run typed again finishes it, as on the base.
"""

from __future__ import annotations

from tests.unit import test_co_final_product_299_round as r299
from tests.unit import test_co_final_product_418_round as r418

CYCLE = r299.CYCLE
FIX = r299.FIX


def test_the_same_answer_in_the_three_fast_shapes(tmp_path, monkeypatch):
    """(ORCH-2259) the second typing answers the first typing's sentence
    and holds the closure's bytes and ``closed`` time, and no second run
    begins and no lock is taken, in the bugfix and trivial routes and the
    maintenance kind alike — the fast shapes the story's own run is
    reached in. Red before the row
    ``the-second-typing-runs-the-taking-out-again`` in each shape: the
    closure's ``closed`` moved to the later typing and a second run
    began."""
    import time

    from vsdd.state.cycles import closure_path, closure_read
    from vsdd.state.locks import lock_entries
    from vsdd.state.runs import runs_list

    for name in ("bugfix", "trivial", "maintenance"):
        world = tmp_path / name
        world.mkdir()
        root = r299._prepare(world, monkeypatch)
        r299._ended_verify_run(root)
        r299._write_fix_story(root)
        if name == "maintenance":
            r418._flip_kind(root, name)
        else:
            r418._flip_route(root, name)
        r299._settle_blocked_descope(root)

        code, body, err = r418._story_survey(root)
        assert code == 1, (name, code, body, err)
        sentence = f"story {FIX} was descoped by decision blocked.{FIX}"
        assert sentence in str(body.get("error", "")), (name, body, err)

        closure = closure_read(root, CYCLE, "story", FIX) or {}
        assert closure.get("descoped") == f"blocked.{FIX}@{CYCLE}", (name,
                                                                     closure)
        path = closure_path(root, CYCLE, "story", FIX)
        bytes_after_first = path.read_bytes()
        runs_after_first = [r.get("id", "")
                            for r in runs_list(root, workflow="story")]

        time.sleep(1.1)
        code, body, err = r418._story_survey(root)
        assert code == 1, (name, code, body, err)
        assert str(body.get("error", "")) .startswith(sentence), (name, body,
                                                                  err)
        closure_again = closure_read(root, CYCLE, "story", FIX) or {}
        assert closure_again.get("closed", "") == closure.get("closed", ""), \
            (name, closure, closure_again)
        assert path.read_bytes() == bytes_after_first, \
            (name, "the closure was rewritten")
        assert [r.get("id", "")
                for r in runs_list(root, workflow="story")] == \
            runs_after_first, (name, "a second run began")
        assert lock_entries(root) == [], (name, lock_entries(root))


def test_the_second_typing_says_the_removals_refusal_again(
        tmp_path, monkeypatch):
    """(ORCH-2294 (1)) the world of
    test_a_worktree_the_removal_could_not_take_rides_the_stop typed twice:
    the first typing's stop carries the removal's refusal and the worktree
    stands, so the head answer does not stand — the taking-out runs again
    under the new run's lock, as on the base, and says the removal's
    refusal again. Red on the last mark: the second typing answered at the
    head with empty errors and the worktree stood unsaid."""
    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    r418._flip_route(root, "bugfix")
    from tests.unit import test_fix_frame_descope_pr as pr_world

    pr_world._worktree(root, FIX)
    r299._dirty_worktree(root)
    r299._settle_blocked_descope(root)
    code, body, err = r418._story_survey(root)
    assert code == 1, (code, body, err)
    assert any("the worktree could not be removed" in str(one)
               for one in body.get("errors") or []), body

    from vsdd.state.cycles import closure_read
    from vsdd.state.runs import runs_list
    from vsdd.state.worktrees import story_path

    first_runs = [r.get("id", "") for r in runs_list(root, workflow="story")]
    code, body, err = r418._story_survey(root)
    assert code == 1, (code, body, err)
    assert f"story {FIX} was descoped by decision blocked.{FIX}" in \
        str(body.get("error", "")), (body, err)
    assert any("the worktree could not be removed" in str(one)
               for one in body.get("errors") or []), body
    assert story_path(root, FIX).exists(), "the worktree stands"
    second_runs = [r.get("id", "") for r in runs_list(root, workflow="story")]
    assert len(second_runs) == len(first_runs) + 1, (first_runs, second_runs)
    closure = closure_read(root, CYCLE, "story", FIX) or {}
    assert closure.get("descoped") == f"blocked.{FIX}@{CYCLE}", closure


def test_the_second_typing_finishes_what_the_removal_left(
        tmp_path, monkeypatch):
    """(ORCH-2294 (2)) the same world with the uncommitted file taken away
    between the typings: the second typing takes the worktree out — the
    base's own doing — and its errors are empty; the third typing then
    answers at the head and writes nothing again. Red on the last mark:
    the worktree stood after the second typing and no line said so."""
    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    r418._flip_route(root, "bugfix")
    from tests.unit import test_fix_frame_descope_pr as pr_world

    pr_world._worktree(root, FIX)
    r299._dirty_worktree(root)
    r299._settle_blocked_descope(root)
    code, body, err = r418._story_survey(root)
    assert code == 1, (code, body, err)
    assert any("the worktree could not be removed" in str(one)
               for one in body.get("errors") or []), body
    (root / ".worktrees" / FIX / "by_hand.txt").unlink()

    from vsdd.state.cycles import closure_path
    from vsdd.state.locks import lock_entries
    from vsdd.state.runs import runs_list
    from vsdd.state.worktrees import story_path

    code, body, err = r418._story_survey(root)
    assert code == 1, (code, body, err)
    assert f"story {FIX} was descoped by decision blocked.{FIX}" in \
        str(body.get("error", "")), (body, err)
    assert body.get("errors") == [], body
    assert not story_path(root, FIX).exists(), "the worktree is taken out"
    path = closure_path(root, CYCLE, "story", FIX)
    bytes_after_second = path.read_bytes()
    runs_after_second = [r.get("id", "")
                         for r in runs_list(root, workflow="story")]

    code, body, err = r418._story_survey(root)
    assert code == 1, (code, body, err)
    assert f"story {FIX} was descoped by decision blocked.{FIX}" in \
        str(body.get("error", "")), (body, err)
    assert body.get("errors") == [], body
    assert path.read_bytes() == bytes_after_second, \
        "the closure was rewritten"
    assert [r.get("id", "") for r in runs_list(root, workflow="story")] == \
        runs_after_second, "a third run began"
    assert lock_entries(root) == [], lock_entries(root)
    assert not story_path(root, FIX).exists(), "the worktree stands"


def test_the_second_typing_carries_the_dependents_sentence(
        tmp_path, monkeypatch):
    """(ORCH-2294 (3)) the world of test_the_dependents_sentence_rides_the_
    stop typed twice: the second typing's errors equal the sentence
    :func:`vsdd.state.surveys.units.dependents_sentence` composes for the
    road survey — what the first typing's answer carried — while the
    closure's bytes and closed time stand, no second run begins and no
    lock is taken. Red on the last mark: the second typing's errors were
    empty."""
    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    r418._flip_route(root, "bugfix")
    r299._write_dependent_story(root)
    r299._settle_blocked_descope(root)
    code, body, err = r418._story_survey(root)
    assert code == 1, (code, body, err)
    from vsdd.state.surveys.units import dependents_sentence

    want = dependents_sentence(root, CYCLE, FIX, road="survey")
    assert want, "the helper composes no sentence here"
    assert want in [str(one) for one in body.get("errors") or []], body

    from vsdd.state.cycles import closure_path, closure_read
    from vsdd.state.locks import lock_entries
    from vsdd.state.runs import runs_list

    closure = closure_read(root, CYCLE, "story", FIX) or {}
    path = closure_path(root, CYCLE, "story", FIX)
    bytes_after_first = path.read_bytes()
    runs_after_first = [r.get("id", "") for r in runs_list(root,
                                                           workflow="story")]

    code, body, err = r418._story_survey(root)
    assert code == 1, (code, body, err)
    assert f"story {FIX} was descoped by decision blocked.{FIX}" in \
        str(body.get("error", "")), (body, err)
    assert [str(one) for one in body.get("errors") or []] == [want], body
    closure_again = closure_read(root, CYCLE, "story", FIX) or {}
    assert closure_again.get("closed", "") == closure.get("closed", ""), \
        (closure, closure_again)
    assert path.read_bytes() == bytes_after_first, \
        "the closure was rewritten"
    assert [r.get("id", "") for r in runs_list(root, workflow="story")] == \
        runs_after_first, "a second run began"
    assert lock_entries(root) == [], lock_entries(root)
