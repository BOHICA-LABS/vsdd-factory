"""ORCH-504: the ``descope`` a person settles on the feature frame's
``blocked.feature`` decision takes the cycle's undelivered stories out, and a
fast-route cycle with nothing delivered closes with no release.

Measured on the base 8c222376 (2026-12-05, and by this file red there): a
fast route whose one story's implement step blocked in two runs opens
``blocked.feature`` with the reason ``stuck``; the person's ``vsdd decide
blocked.feature descope`` stores the decision ``rejected`` and nothing else
changes — the story stands open and admitted, ``cycle close`` answers that
the released version is needed (and with one, that no release was
approved), and a second request is queued behind a cycle that cannot close.
The frame's opening of the decision (``surveys/outcome.py``) is not this
round's and is only rehearsed here through the machine's own
``open_unit_decision``.

The story act is the one rule the story decisions already use
(``surveys/units.py::descope``); the close with no version is decision
D39's, whose one home ``cycles.cycle_dropped`` gains a clause.
"""

from __future__ import annotations

import io
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from . import survey_build_project as sbp
from .state_fixtures import caller_marker
from .story_ready import _story_file, make_project as make_story_project
from .survey_plan_project import encode
from .test_route_row12_fast import _feature_cycle

from tests.design import design_path

from vsdd.state.cycles import (
    closure_read,
    cycle_close,
    cycle_dropped,
    cycle_read,
)
from vsdd.state.decisions import decision_read, settle_decision
from vsdd.state.requests import request_read
from vsdd.state.store import StoreRefused

STORY = "S-9.01"
SECOND_STORY = "S-9.02"
PERSON = "person-dead-end"


# ------------------------------------------------------------ the worlds ---


def _block(root, cid: str, *, choice: str = "") -> None:
    """The frame's ``blocked.feature`` decision, opened the way the frame
    machine opens it (its own packet step), then — with a choice — settled
    the way the person's ``vsss decide`` settles it: the store's own
    settle."""
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle=cid, kind="blocked", unit="feature",
        detail={
            "reason": "stuck",
            "summary": "2 runs without a stage entry and without a decision",
            "detail": "the feature unit is at 2 runs without progress",
        },
    )
    if choice:
        settle_decision(root, f"blocked.feature@{cid}", choice, [], "", PERSON)


def _world(tmp_path, route: str = "trivial", *, story: str = STORY,
           name: str = "", merged: bool = False):
    """The fast-route feature cycle of the row-12 builder: the product cycle
    closed at 1.0.0, a feature cycle on ``route`` with its change request
    active, the story admitted to it."""
    root = make_story_project(tmp_path / (name or f"world-{route}"))
    cid = _feature_cycle(root, route)
    sbp.admit(root, cid, story)
    if merged:
        sbp.deliver(root, cid, story)
    return root, cid


def _unrouted_cycle(root) -> tuple[str, str]:
    """The dead end one step earlier (d2): the delta step itself blocked, so
    ``vsdd feature route`` never ran and the record's route is empty."""
    from vsdd.state.cycles import cycle_close, cycle_open
    from vsdd.state.requests import request_new

    cycle_close(root, "c-1", version="1.0.0")
    req = request_new(root, title="The blocked change", body="A change request\n")
    record = cycle_open(root, kind="feature", title="The blocked change",
                        request=str(req["id"]))
    return str(record["id"]), str(req["id"])


def _cli(root, *args: str, marker: str = "sess-fde") -> tuple[int, dict, str]:
    """One in-process run of ``vsdd`` through the dispatcher, HOME outside
    the project; never a person's session and never the real claude."""
    from vsdd.cli.dispatch import main as dispatch_main

    out, err = io.StringIO(), io.StringIO()
    code = dispatch_main(
        ["-C", str(root), *args],
        stdout=out, stderr=err, stdin_tty=True,
        environ={"HOME": str(root.parent), "TERM": "dumb",
                 "VSDD_CALLER": caller_marker(root, marker)},
    )
    data = json.loads(out.getvalue()) if out.getvalue().strip() else {}
    return code, data, err.getvalue()


def _survey(root, *extra: str, marker: str = "sess-fde") -> tuple[int, dict, str]:
    return _cli(root, "survey", "feature", "--json", *extra, marker=marker)


def _person_cli(root, *args: str) -> tuple[int, dict, str]:
    """One in-process run with no caller marker: the person's own terminal
    shape, which the person-only commands require."""
    from vsdd.cli.dispatch import main as dispatch_main

    out, err = io.StringIO(), io.StringIO()
    code = dispatch_main(
        ["-C", str(root), *args], stdout=out, stderr=err, stdin_tty=True,
        environ={"HOME": str(root.parent), "TERM": "dumb"},
    )
    data = json.loads(out.getvalue()) if out.getvalue().strip() else {}
    return code, data, err.getvalue()


def _keep_story_worktree_elsewhere(root, story: str = STORY) -> str:
    """The story worktree stands but is not the story's work: a ``.git``
    pointer git does not write names no main checkout, which the descope's
    proof reads as kept (worktrees.story_path is the tree it looks at)."""
    from vsdd.state.worktrees import story_path

    tree = story_path(root, story)
    tree.mkdir(parents=True, exist_ok=True)
    (tree / ".git").write_text("gitdir:no-such-pointer\n", encoding="utf-8")
    return str(tree)


def _second_story(root, cid: str, story: str) -> None:
    """A second story artifact of the cycle, admitted like the first."""
    _story_file(root, story, cycle=cid)
    sbp.admit(root, cid, story)


def _standing_worktree(root, story: str = STORY):
    """The story's real worktree with an untracked file in it — the partial
    work a blocked implement step leaves — cut the way
    test_survey_build_units cuts one; the descope's gentle removal refuses
    it and keeps it standing."""
    import subprocess

    from vsdd.config import load as load_config
    from vsdd.state import worktrees

    config = load_config(root / ".factory" / "factory.toml")
    tree = worktrees.story_path(root, story)
    subprocess.run(["git", "worktree", "add", "-q", "-b",
                    worktrees.branch_name(config, story), str(tree)],
                   cwd=root, check=True, capture_output=True)
    (tree / "scratch.txt").write_text("untracked\n", encoding="utf-8")
    return tree


def _run_fast_close(root, cid: str) -> bool:
    """The frame's own close rule, at the survey's_inputs (the feature
    module's ``_fast_close`` reads the root and the cycle alone)."""
    from vsdd.state.surveys import feature as feature_frame

    return feature_frame._fast_close(SimpleNamespace(root=root, cycle=cid))


# -------------------------------------------------------------- the cases ---


def test_the_descope_takes_the_story_out_and_closes_the_cycle(tmp_path):
    """(a) fact 1 and the round's summary case: after the person settles
    ``descope`` on ``blocked.feature``, one feature survey takes the undelivered
    story out by the story rule, closes the cycle with no release and answers
    so; the named request reads ``dropped`` and status names no open cycle.
    Red on the base: the survey listed the story again and nothing changed."""
    root, cid = _world(tmp_path)
    _block(root, cid, choice="descope")

    code, data, err = _survey(root)
    assert "descoped" in str(data.get("error", "")), (code, data, err)
    assert cid in str(data.get("error", "")), data
    assert "no release" in str(data.get("error", "")), data
    # (e) with no request queued, no next command is named
    assert "/vsdd-factory:feature" not in str(data.get("error", "")), data
    assert data.get("run_id", "x") == "", data  # the script's clean blocked end

    closure = closure_read(root, cid, "story", STORY) or {}
    assert closure.get("state") == "closed", closure
    assert closure.get("descoped") == f"blocked.feature@{cid}", closure

    record = cycle_read(root, cid) or {}
    assert record.get("closed"), record
    assert record.get("version", None) == "", record
    assert len(str(record.get("archive_commit", ""))) == 40, record

    named = str(record.get("request", ""))
    assert request_read(root, named)["status"] == "dropped"

    _code, status, s_err = _cli(root, "status", "--json")
    assert status.get("cycle") is None, (status, s_err)


def test_the_persons_close_repairs_a_killed_survey(tmp_path):
    """(a) fact 2: ``vsdd cycle close --cycle <id>`` with no version closes a
    descoped fast-route cycle that a killed survey left open; with the
    decision not rejected it still refuses. Red on the base: the command
    answered that the released version is needed."""
    root, cid = _world(tmp_path)
    _block(root, cid, choice="descope")
    from vsdd.config import load as load_config
    from vsdd.state.surveys.units import descope

    answer = descope(root, cid, STORY,
                     {"id": f"blocked.feature@{cid}", "kind": "blocked"},
                     config=load_config(root / ".factory" / "factory.toml"))
    assert answer.get("state") == "descoped", answer

    code, data, err = _person_cli(root, "cycle", "close", "--cycle", cid,
                                  "--json")
    assert code == 0, (code, data, err)
    assert data.get("state") == "closed", data
    assert data.get("version", None) == "", data
    assert len(str(data.get("archive_commit", ""))) == 40, data

    # The refusal beside it: an open fast cycle whose decision is not
    # rejected is not closable without the version, whatever the round did.
    root2, cid2 = _world(tmp_path, name="world-open-decision")
    _block(root2, cid2)  # open, not settled
    code2, data2, _err2 = _person_cli(root2, "cycle", "close", "--cycle", cid2,
                                      "--json")
    assert code2 != 0, data2
    assert "give the released version" in str(data2.get("error", "")), data2


def test_the_persons_close_after_the_descope_refuses_until_a_survey_ran(tmp_path):
    """C1-1: the close itself takes no story out. `vsdd cycle close` typed
    right after the person's `descope` refuses — the closure of the story
    still stands open — and one feature survey then descopes the story and
    closes the cycle. Red without the all-descoped condition of
    ``cycles._descoped_feature``: the close succeeded while the story was
    never taken out of the cycle."""
    root, cid = _world(tmp_path)
    _block(root, cid, choice="descope")

    code, data, err = _person_cli(root, "cycle", "close", "--cycle", cid,
                                  "--json")
    assert code == 2, (code, data, err)
    # fix-feature-dead-end-C2-3: in the window between the person's
    # `descope` and the next feature survey the refusal names the remedy
    # that works there — the feature survey with the cycle's own request
    # (co-final-product-273-r3) — no longer the version, whose
    # command the release checkpoint refuses. (The assertion this one
    # replaced read `"give the released version" in ...`, the base's
    # version remedy, in this window dead.)
    assert ("the descope is settled; the feature survey takes the stories "
            "out and closes the cycle, or names what still stands in its "
            "way: /vsdd-factory:feature "
            + str((cycle_read(root, cid) or {}).get("request", ""))
            in str(data.get("error", ""))), data
    assert "give the released version" not in str(data.get("error", "")), data
    closure = closure_read(root, cid, "story", STORY) or {}
    assert closure.get("state") == "open", closure
    assert closure.get("descoped", "") == "", closure
    assert not (cycle_read(root, cid) or {}).get("closed"), "nothing closed"

    _code, closed, c_err = _survey(root)
    assert "no release" in str(closed.get("error", "")), (closed, c_err)
    record = cycle_read(root, cid) or {}
    assert record.get("closed"), record
    closure = closure_read(root, cid, "story", STORY) or {}
    assert closure.get("descoped") == f"blocked.feature@{cid}", closure


def test_the_close_refuses_while_a_second_story_is_not_descoped(tmp_path):
    """C2-1: two stories — S-9.01 descoped by the first survey, S-9.02 kept
    because its worktree is not the story's work — the person's
    ``vsdd cycle close`` with no version still refuses (exit 2): the
    all-descoped guard of ``cycles._descoped_feature`` reads every story of
    the cycle, not one. Red with ``all`` read as ``any`` (the break row):
    the close closes with no version while S-9.02 stays open, admitted.
    Then the stand-in tree is removed and one survey descopes S-9.02 and
    closes the cycle."""
    root, cid = _world(tmp_path)
    _second_story(root, cid, SECOND_STORY)
    _block(root, cid, choice="descope")
    _keep_story_worktree_elsewhere(root, SECOND_STORY)

    code, data, err = _survey(root)
    assert data.get("ok") is False, (code, data, err)
    assert "S-9.02" in str(data.get("error", "")), data
    first = closure_read(root, cid, "story", STORY) or {}
    assert first.get("descoped") == f"blocked.feature@{cid}", first

    code, data, err = _person_cli(root, "cycle", "close", "--cycle", cid,
                                  "--json")
    assert code == 2, (code, data, err)
    # the second story not descoped yet: still C2-3's window, the refusal
    # naming the survey that closes the cycle once the kept story is out,
    # the cycle's own request behind the command
    # (co-final-product-273-r3), read from the world's cycle record
    assert ("the descope is settled; the feature survey takes the stories "
            "out and closes the cycle, or names what still stands in its "
            "way: /vsdd-factory:feature "
            + str((cycle_read(root, cid) or {}).get("request", ""))
            in str(data.get("error", ""))), data
    second = closure_read(root, cid, "story", SECOND_STORY) or {}
    assert second.get("state") == "open", second
    assert second.get("descoped", "") == "", second
    assert not (cycle_read(root, cid) or {}).get("closed"), "nothing closed"

    import shutil as _shutil

    from vsdd.state.worktrees import story_path

    _shutil.rmtree(story_path(root, SECOND_STORY))
    _code, closed, c_err = _survey(root)
    assert "no release" in str(closed.get("error", "")), (closed, c_err)
    record = cycle_read(root, cid) or {}
    assert record.get("closed"), record
    assert record.get("version", None) == "", record
    second = closure_read(root, cid, "story", SECOND_STORY) or {}
    assert second.get("descoped") == f"blocked.feature@{cid}", second


def test_a_worktree_the_removal_could_not_take_is_named_in_the_answer(tmp_path):
    """C1-2: the story's worktree holds an untracked file, so the descope's
    gentle removal keeps it standing — and the survey's answer names it,
    loud as the story and row surveys make the same answer
    (WR-survey-build-14). The story is still descoped and the cycle still
    closes; the worktree waits for upkeep. Red with the error dropped: the
    answer said nothing about the standing worktree."""
    root, cid = _world(tmp_path)
    tree = _standing_worktree(root)
    _block(root, cid, choice="descope")

    code, data, err = _survey(root)
    assert "descoped" in str(data.get("error", "")), (code, data, err)
    assert "the worktree of S-9.01 stands" in str(data.get("error", "")), data
    # the sentence names the standing worktree shortly
    # (fix-feature-dead-end-C2-2); the whole git error keeps in the notes
    # (ctx.errors), no longer in the sentence — the old assertion here read
    # `"could not be removed" in ...`, the long error's words, which the
    # short naming drops from the sentence. ORCH-689's round moved this
    # assertion once more: it read `"survey-upkeep repairs it" in ...`, a
    # name of the rewrite's plan no word of the product, and now asserts
    # the product's own words — the worktree stands with files in it, and
    # /vsdd-factory:status is where the product names it.
    assert ("the worktree of S-9.01 stands with files in it" in str(data.get("error", ""))
            and "/vsdd-factory:status" in str(data.get("error", ""))), data
    assert tree.exists(), "the worktree stands until upkeep"

    closure = closure_read(root, cid, "story", STORY) or {}
    assert closure.get("descoped") == f"blocked.feature@{cid}", closure
    assert (cycle_read(root, cid) or {}).get("closed"), "the cycle closed"


def test_the_close_answer_carries_the_whole_worktree_error(tmp_path):
    """co-final-product-8-C1-2: the close path's stop carries the whole
    WorktreeError in the answer's ``errors`` field — git's own message,
    the worktree's path among it — while the sentence keeps the short
    naming. Red with the append dropped (the breaks row): the field
    carries nothing, the append being its only source."""
    root, cid = _world(tmp_path)
    tree = _standing_worktree(root)
    _block(root, cid, choice="descope")

    code, data, err = _survey(root)
    assert "descoped" in str(data.get("error", "")), (code, data, err)
    errors = [str(one) for one in data.get("errors", [])]
    assert any("could not be removed" in one and str(tree) in one
               for one in errors), (data, errors)


def test_the_notes_hold_the_worktree_error_on_the_merged_path(tmp_path):
    """co-final-product-8-C1-2: on the merged path — a merged story rode
    out of the descope — the whole error reaches ``config.notes``, as the
    story and row surveys answer theirs (WR-survey-build-14). Red with the
    append dropped: the notes say nothing of the standing worktree."""
    root, cid = _world(tmp_path, merged=True)
    _second_story(root, cid, SECOND_STORY)
    tree = _standing_worktree(root, SECOND_STORY)
    _block(root, cid, choice="descope")

    code, data, err = _survey(root)
    assert data.get("ok") is True, (code, data, err)
    notes = [str(one) for one in (data.get("config") or {}).get("notes", [])]
    assert any("could not be removed" in one and str(tree) in one
               for one in notes), (data, notes)
    assert tree.exists(), "the worktree stands until upkeep"


def test_no_stop_sentence_carries_a_name_of_the_plan(tmp_path):
    """ORCH-689: no stop sentence this survey can raise carries a name of
    this rewrite's plan — ``survey-upkeep`` is a unit's name and no word of
    the product — read from the module's own source: the string literals of
    ``_descope_out`` and ``_dead_end_sentence`` hold none. Red with the old
    words put back (the round's row
    ORCH-689-survey-upkeep-words-back)."""
    import ast

    from vsdd.state.surveys import feature as feature_frame

    source = Path(feature_frame.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    watched = {"_descope_out", "_dead_end_sentence"}
    carried: dict = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in watched:
            carried[node.name] = " ".join(
                one.value for one in ast.walk(node)
                if isinstance(one, ast.Constant) and isinstance(one.value, str)
            )
    assert set(carried) == watched, sorted(carried)
    for name, words in sorted(carried.items()):
        assert "survey-upkeep" not in words, (name, words)


def test_a_request_typed_before_the_descope_starts_after_it(tmp_path):
    """(a) fact 3: a second request typed beside the open cycle is queued,
    and it is the one the route starts after the descope closed the cycle.
    Red on the base: it waited behind a cycle that could never close."""
    root, cid = _world(tmp_path)
    _block(root, cid)  # the decision open: the cycle is stuck already
    _code, queued, q_err = _survey(root, "--request-uri", encode("please also do X\n"))
    assert "queued" in str(queued.get("error", "")), (queued, q_err)
    second = request_read(root, "CR-002")
    assert second is not None and second["status"] == "queued", second

    settle_decision(root, f"blocked.feature@{cid}", "descope", [], "", PERSON)
    _code, closed, _c_err = _survey(root)
    assert "no release" in str(closed.get("error", "")), closed
    # (e) the sentence names the next queued request with its command
    assert "CR-002" in str(closed.get("error", "")), closed
    assert "/vsdd-factory:feature CR-002" in str(closed.get("error", "")), closed
    assert request_read(root, "CR-002")["status"] == "queued"

    _code, after, a_err = _survey(root)
    assert after.get("ok") is True, (after, a_err)
    new_cycle = str(after.get("cycle", ""))
    assert new_cycle and new_cycle != cid, after
    assert request_read(root, "CR-002")["status"] == "active"
    assert request_read(root, "CR-002")["cycle"] == new_cycle


def test_a_request_typed_after_the_close_opens_its_cycle_at_once(tmp_path):
    """A second request typed after the descope close never waits: the next
    survey opens its own cycle. Red on the base: it was queued for ever."""
    root, cid = _world(tmp_path)
    _block(root, cid, choice="descope")
    _code, _closed, _c_err = _survey(root)
    assert cycle_read(root, cid).get("closed"), "the cycle did not close"

    _code, data, err = _survey(root, "--request-uri", encode("and one more thing\n"))
    assert data.get("ok") is True, (data, err)
    new_cycle = str(data.get("cycle", ""))
    assert new_cycle and new_cycle != cid, data
    named = str((cycle_read(root, new_cycle) or {}).get("request", ""))
    assert named.startswith("CR-"), (new_cycle, named)
    assert request_read(root, named)["status"] == "active"


def test_one_merged_and_one_blocked_story_releases_the_merged_one(tmp_path):
    """(c) A fast route with one merged and one blocked story: the descope
    takes the blocked one out and the merged one is released — the frame's
    close rule reads true again, the cycle goes on, and its close still
    wants the version (the clause needs no story merged)."""
    root, cid = _world(tmp_path, merged=True)
    _second_story(root, cid, SECOND_STORY)
    _block(root, cid, choice="descope")

    code, data, err = _survey(root)
    assert data.get("ok") is True, (code, data, err)

    kept = closure_read(root, cid, "story", SECOND_STORY) or {}
    assert kept.get("descoped") == f"blocked.feature@{cid}", kept
    assert (closure_read(root, cid, "story", STORY) or {}).get("delivery", {}).get(
        "merged_sha"), "the merged story stayed as it was"

    record = cycle_read(root, cid) or {}
    assert not record.get("closed"), record  # it goes on to its release
    assert _run_fast_close(root, cid) is True
    assert cycle_dropped(root, cid) is False
    with pytest.raises(StoreRefused) as exc:
        cycle_close(root, cid)
    assert exc.value.code == "version_required"


def test_a_kept_story_stops_the_survey_and_the_next_survey_repeats(tmp_path):
    """A story the story rule keeps — its worktree is not the story's work —
    stops the survey with the rule's own error; nothing closes and the next
    survey repeats. Red on the base: no survey stopped, nothing was kept."""
    root, cid = _world(tmp_path)
    _block(root, cid, choice="descope")
    _keep_story_worktree_elsewhere(root)

    code, data, err = _survey(root)
    assert data.get("ok") is False, (code, data, err)
    assert "is not the story's work" in str(data.get("error", "")), data

    closure = closure_read(root, cid, "story", STORY) or {}
    assert closure.get("descoped", "") == "", closure
    assert not (cycle_read(root, cid) or {}).get("closed"), "nothing closed"

    _code, again, a_err = _survey(root)
    assert "is not the story's work" in str(again.get("error", "")), (again, a_err)


def test_an_open_or_retry_decision_changes_nothing(tmp_path):
    """The decision open — the survey waits on it, word for word — or one
    settled ``retry``, descopes nothing and closes nothing: the descope is
    the rejected decision's act alone."""
    root, cid = _world(tmp_path)
    _block(root, cid)  # open
    code, data, err = _survey(root)
    assert data.get("ok") is False, (code, data, err)
    assert "waits on decision blocked.feature" in str(data.get("error", "")), data
    closure = closure_read(root, cid, "story", STORY) or {}
    assert closure.get("descoped", "") == "", closure
    assert not (cycle_read(root, cid) or {}).get("closed")

    settle_decision(root, f"blocked.feature@{cid}", "retry", [], "", PERSON)
    assert decision_read(root, f"blocked.feature@{cid}")["status"] == "approved"
    _code, data2, err2 = _survey(root)
    assert data2.get("ok") is True, (data2, err2)
    closure = closure_read(root, cid, "story", STORY) or {}
    assert closure.get("descoped", "") == "", closure
    assert not (cycle_read(root, cid) or {}).get("closed")


def test_an_unrouted_cycle_rejected_decision_ends_like_a_fast_one(tmp_path):
    """(d2) The same dead end one step earlier: the route was never written
    (the delta step blocked first), so no story can exist and nothing is
    merged — the rejected decision ends the cycle with no version. A route
    written ``standard`` is untouched: its stories ride the checkpoint."""
    root = make_story_project(tmp_path / "world-unrouted")
    cid, _req = _unrouted_cycle(root)
    sbp.admit(root, cid, STORY)
    _block(root, cid, choice="descope")

    code, data, err = _survey(root)
    assert "no release" in str(data.get("error", "")), (code, data, err)
    record = cycle_read(root, cid) or {}
    assert record.get("closed"), record
    assert record.get("version", None) == "", record
    assert cycle_dropped(root, cid) is True


def test_a_standard_route_rejected_decision_changes_nothing(tmp_path):
    """A standard route's ``blocked.feature`` rejected changes nothing: its
    stories ride the checkpoint and its own ``spec`` decision has ``drop``.
    Red on the base the other way round: this holds before and after, and
    the round's break takes the route guard out to prove the test guards
    it."""
    root, cid = _world(tmp_path, route="standard")
    _block(root, cid, choice="descope")

    code, data, err = _survey(root)
    assert data.get("ok") is True, (code, data, err)
    closure = closure_read(root, cid, "story", STORY) or {}
    assert closure.get("descoped", "") == "", closure
    record = cycle_read(root, cid) or {}
    assert not record.get("closed"), record
    with pytest.raises(StoreRefused) as exc:
        cycle_close(root, cid)
    assert exc.value.code == "version_required"


# ---------------------------------------------------------------- pages ----


def test_the_next_request_is_named_inside_the_scripts_first_600_characters(tmp_path):
    """C2-2: two stories with standing worktrees and a request queued
    behind the cycle — the closing survey's answer names the next request
    with its command inside the 600 characters the shipped feature script
    keeps of a stop with no run id (why.slice(0, 600)). Red with the
    naming put after the reasons (the break row
    ORCH-504-request-naming-after-the-reasons): the first reason alone,
    git's message three times over, pushes the naming past the cut. With
    the whole WorktreeError back in the sentence
    (ORCH-504-whole-worktree-error-back-in-the-sentence) the naming still
    stands first and this test passes; that row's own case reads the
    sentence."""
    root, cid = _world(tmp_path)
    _second_story(root, cid, SECOND_STORY)
    _standing_worktree(root, STORY)
    _standing_worktree(root, SECOND_STORY)
    _block(root, cid)  # the decision open, as the queueing world holds it
    _code, queued, q_err = _survey(root, "--request-uri", encode("please also do X\n"))
    assert "queued" in str(queued.get("error", "")), (queued, q_err)
    settle_decision(root, f"blocked.feature@{cid}", "descope", [], "", PERSON)

    _code, closed, c_err = _survey(root)
    error = str(closed.get("error", ""))
    assert "no release" in error, (closed, c_err)
    assert "/vsdd-factory:feature CR-002" in error[:600], (error[:600], len(error))
    # and the naming stands right after the base sentence, the standing
    # worktrees after it — the order the break row puts back
    assert error.index("/vsdd-factory:feature CR-002") < error.index(
        "the worktree of"), error


def test_the_pages_state_the_dead_end_rule(tmp_path):
    """The four pages say what the code now does, each in its one place:
    the command's clause (D39's close), the topic's close paragraph, the
    change request's D7 sentence and the feature page's Ends paragraph."""
    close_page = design_path("commands/cycle-close.md").read_text(encoding="utf-8")
    assert "blocked.feature" in close_page, close_page
    assert "fast" in close_page, close_page

    cycles_page = design_path("topics/cycles.md").read_text(encoding="utf-8")
    assert "descoped" in cycles_page, cycles_page
    assert "no version" in cycles_page, cycles_page
    # ORCH-1484: the phrase of the breaks row
    # ORCH-504-cycles-page-sentence-reverted that stands nowhere else on
    # the page, so the row's break — the paragraph taken out — turns this
    # case red and the row holds
    assert "the feature survey closes the cycle itself" in cycles_page, cycles_page

    request_page = design_path("artifacts/change-request.md").read_text(
        encoding="utf-8")
    assert "dropped" in request_page, request_page
    assert "blocked.feature" in request_page, request_page

    feature_page = design_path("workflows/feature.md").read_text(encoding="utf-8")
    assert "blocked.feature" in feature_page, feature_page
    assert "no release" in feature_page, feature_page
