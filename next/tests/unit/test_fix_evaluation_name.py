"""A unit's holdout evaluation is named by the unit's key (finding ORCH-782,
round fix-evaluation-name): ``holdout/evaluations/<cycle>/story.<id>-<n>.json``
for a story, ``wave.<id>-<n>.json`` for a wave — the names the claims' scope
table (rewrite/spec/tables/work-claim-scopes.toml, its typed view
``state/claims.py``) and the identifiers table give the file. The story scope
covers ``story.<sid>-<n>.json``, the writer's whole form (ORCH-800); the
cycle scope covers every other ``*.json`` of the folder. The writer named
a story's file by the bare story id (``S-1.01-1.json``), so it fell under
the cycle's claim and never under its story's.

Measured on the base this round is cut from (925ac88a, 2026-12-06, the fork's
probes through the queue): with A holding its own story and B the cycle, the
guard refused A's story run's write of ``S-1.01-1.json`` (claim_not_held) and
the real sync set that file aside; after B's take-over of A's story the guard
passed it and the sync published it. Every test below is red there.

Two real clones and a bare remote (the landed builders), the real
``claims.take`` and ``claims.takeover``, the real writer
(``evaluations.evaluation_write`` under a run bound as ``runs.run_require``
binds it, the run's step records stored through the real ``store_step`` in the
form of ``test_verdicts_rest_eval.py``'s builders) and the real sync. The story
perimeter takes no scores (the ``scores`` row is the wave's and the release's),
so a story run's evaluation holds its walled finding; a wave run's holds one
holdout score.
"""

from __future__ import annotations

import os
import subprocess as sp
from pathlib import Path

import pytest

from tests.unit import verdicts_rest_fixtures as support
from tests.unit._fresh_repo import F
from tests.unit._repo import set_keys
from tests.unit._team_claims import CYCLE, catch_up, stories
from tests.unit.test_team_claims_hold import _pair
from vsdd.state import claims, evaluations, runs
from vsdd.state import steps as steps_store
from vsdd.state.store import StoreRefused
from vsdd.state.sync import sync as run_sync

WAVE = "W-01"
SESSION = "sess-fevn"

WALLED = {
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

LATE = {
    "key": "holdout/HS-002.md#1: late",
    "title": "Late",
    "severity": "high",
    "category": "code",
    "scope": "unit",
    "owner": "product-owner",
    "location": {"path": ".factory/holdout/HS-002.md"},
    "spec_ref": "",
    "repro": "",
    "observed": "o",
    "expected": "e",
}


@pytest.fixture(autouse=True)
def _fresh_budget(monkeypatch):
    monkeypatch.setattr(claims, "_budget_until", 0.0)


# ------------------------------------------------------------ the worlds ---


def _ready(tmp_path):
    """The pair, one story, the cycle, both clones synced (the form of
    test_fix_claims_sync_holder's ``_ready``)."""
    from vsdd.state.cycles import cycle_open

    ns = _pair(tmp_path)
    made = stories(ns, 1)
    try:
        cycle_open(ns.origin, kind="product", title="the evaluation's name",
                   request="brief", id=CYCLE)
    except Exception:
        pass  # the cycle may stand already
    first = run_sync(ns.origin, "sync")
    assert first["ok"] is True, first["error"]
    caught = catch_up(ns.clone)
    assert caught["ok"] is True, caught["error"]
    return ns, made[0]


def _a_holds_its_story(ns, story: str) -> None:
    """A takes its own story and begins work on it (its unit written), A
    syncs and B catches up — the claim stands on the remote."""
    from vsdd.state.cycles import closure_update

    taken = claims.take(ns.origin, [(f"story.{story}", CYCLE)], run="r-A",
                        workflow="story", subject=story)
    assert taken["ok"] is True, taken["error"]
    closure_update(ns.origin, CYCLE, "story", story,
                   lambda record: record.__setitem__("probe", "A's work"))
    synced = run_sync(ns.origin, "sync")
    assert synced["ok"] is True, (synced.get("error"), synced.get("rejected"))
    caught = catch_up(ns.clone)
    assert caught["ok"] is True, caught["error"]
    claims._budget_until = 0.0  # B's command: a fresh process


def _b_holds_the_cycle(ns) -> None:
    taken = claims.take(ns.clone, [("cycle", CYCLE)], run="r-B",
                        workflow="wave", subject=WAVE)
    assert taken["ok"] is True, taken["error"]


def _b_takes_the_story_over(ns, story: str) -> None:
    taken = claims.takeover(ns.clone, f"story.{story}", CYCLE,
                            note="the take-over")
    assert taken["ok"] is True, taken["error"]


def _a_fetches(ns) -> None:
    claims._budget_until = 0.0  # A's command: a fresh process
    caught = catch_up(ns.origin)
    assert caught["ok"] is True, caught["error"]


def _story_run(root, story: str) -> str:
    """A story run of ``story`` whose step records hold one walled finding,
    bound as ``runs.run_require`` binds it."""
    run_id = runs.run_open(root, workflow="story", cycle=CYCLE, session=SESSION,
                           subject=story, stories=(story,))["id"]
    support.store_pass(root, run_id, "", story, method="review-story-diff",
                       agent_type="vsdd-factory:scenario-reviewer",
                       findings=[WALLED])
    runs.run_require(root, run_id)
    return run_id


def _late_finding(root, run_id: str, story: str) -> None:
    """A second content for the story run: a later pass's walled finding."""
    support.store_pass(root, run_id, "", story, name="review-a-l1-p2", pass_=2,
                       method="review-story-diff",
                       agent_type="vsdd-factory:scenario-reviewer",
                       findings=[LATE])


def _wave_run(root, story: str) -> str:
    """A wave run whose step records hold one holdout score, stored by the
    row's evaluator, bound as ``runs.run_require`` binds it."""
    run_id = runs.run_open(root, workflow="wave", cycle=CYCLE, session=SESSION,
                           subject=WAVE, stories=(story,))["id"]
    _score(root, run_id, "hs-eval-l1-p1", 0.5)
    runs.run_require(root, run_id)
    return run_id


def _score(root, run_id: str, name: str, satisfaction: float) -> None:
    steps_store.store_step(
        root,
        {
            "step": {"run": run_id, "workflow": "wave", "name": name,
                     "subject": WAVE, "attempt": 1, "method": "holdout-eval",
                     "loop": 1, "pass": 1},
            "status": "done", "summary": "", "head": "",
            "data": {
                "scores": [{"scenario": "HS-001", "satisfaction": satisfaction,
                            "must_pass": True, "ran": True}],
                "symptoms": [],
            },
        },
        "vsdd-factory:holdout-evaluator",
        "",
    )


def _write_story(root, story: str, run_id: str) -> dict:
    return evaluations.evaluation_write(root, cycle=CYCLE, workflow="story",
                                        subject=story, run=run_id)


def _write_wave(root, run_id: str) -> dict:
    return evaluations.evaluation_write(root, cycle=CYCLE, workflow="wave",
                                        subject=WAVE, run=run_id)


def _folder(root) -> Path:
    return Path(root) / ".factory" / "holdout" / "evaluations" / CYCLE


def _names(root) -> list[str]:
    folder = _folder(root)
    return sorted(p.name for p in folder.glob("*.json")) if folder.is_dir() else []


def _rel(root, answer: dict) -> str:
    """The state-relative path the writer answers."""
    path = Path(answer["path"]).resolve()
    return path.relative_to((Path(root) / ".factory").resolve()).as_posix()


def _same(answer: dict, expected: Path) -> bool:
    return Path(answer["path"]).resolve() == expected.resolve()


def _remote_show(ns, rel: str) -> sp.CompletedProcess:
    return sp.run(["git", "-C", str(ns.bare), "show", f"{F}:{rel}"],
                  capture_output=True, text=True)


def _aside_for(answer: dict, rel: str) -> list:
    return [entry for entry in answer.get("aside", [])
            if isinstance(entry, dict) and entry.get("path") == rel]


# ------------------------------------------------------------- the cases ---


def test_a_storys_evaluation_is_written_and_published_while_b_holds_the_cycle(tmp_path):
    """(1) A holds its own story and B the cycle for a wave run: A's story
    run's evaluation is written (no claim_not_held), named
    ``story.<id>-1.json``, under its story's claim alone, and A's sync
    publishes it — nothing set aside, the remote holds it."""
    ns, story = _ready(tmp_path)
    _a_holds_its_story(ns, story)
    _b_holds_the_cycle(ns)
    _a_fetches(ns)
    assert claims.read(ns.origin, CYCLE, "cycle")["holder"]["clone"] == \
        claims.clone_id(ns.clone)

    run_id = _story_run(ns.origin, story)
    answer = _write_story(ns.origin, story, run_id)
    assert answer["written"] is True, answer
    assert answer["walled"] == [WALLED["key"]]
    assert _same(answer, _folder(ns.origin) / f"story.{story}-1.json"), answer
    rel = _rel(ns.origin, answer)
    assert rel == f"holdout/evaluations/{CYCLE}/story.{story}-1.json"
    # under its story's claim, not the cycle's
    assert claims.covering(rel) == [("story.<id>", CYCLE, "paths")]
    assert claims.matched_story(rel, "paths") == story

    synced = run_sync(ns.origin, "sync")
    assert synced["ok"] is True, (synced.get("error"), synced.get("rejected"))
    assert _aside_for(synced, rel) == [], synced.get("aside")
    on_remote = _remote_show(ns, rel)
    assert on_remote.returncode == 0, on_remote.stderr


def test_after_a_takeover_the_old_holders_write_is_refused(tmp_path):
    """(2) B took A's story over and A has fetched it: A's story run's
    evaluation is refused claim_not_held, and nothing is written."""
    ns, story = _ready(tmp_path)
    _a_holds_its_story(ns, story)
    _b_takes_the_story_over(ns, story)
    _a_fetches(ns)

    run_id = _story_run(ns.origin, story)
    with pytest.raises(StoreRefused) as refused:
        _write_story(ns.origin, story, run_id)
    assert refused.value.code == "claim_not_held", refused.value
    assert f"story.{story}" in str(refused.value)
    assert _names(ns.origin) == []


def test_after_a_takeover_the_old_holders_file_is_set_aside(tmp_path):
    """(2) B took A's story over before A fetched: the evaluation A's story
    run writes and commits in A's mount is set aside claim_held_elsewhere,
    naming B, at A's sync, and does not reach the remote."""
    ns, story = _ready(tmp_path)
    _a_holds_its_story(ns, story)
    _b_takes_the_story_over(ns, story)
    claims._budget_until = 0.0

    run_id = _story_run(ns.origin, story)
    answer = _write_story(ns.origin, story, run_id)  # A's mount: A's claim
    assert answer["written"] is True, answer
    rel = _rel(ns.origin, answer)
    assert rel == f"holdout/evaluations/{CYCLE}/story.{story}-1.json"

    synced = run_sync(ns.origin, "sync")
    assert synced["ok"] is True, (synced.get("error"), synced.get("rejected"))
    asides = _aside_for(synced, rel)
    assert len(asides) == 1, synced.get("aside")
    assert asides[0]["reason"] == "claim_held_elsewhere", asides[0]
    assert asides[0]["theirs_by"] == claims.clone_id(ns.clone), asides[0]
    on_remote = _remote_show(ns, rel)
    assert on_remote.returncode != 0, on_remote.stdout


def test_a_waves_evaluation_stays_under_the_cycles_claim(tmp_path):
    """(3) A wave's evaluation is named ``wave.<id>-1.json`` and is the
    cycle's: written and published by the cycle's holder, refused
    claim_not_held for another clone."""
    ns, story = _ready(tmp_path)
    _b_holds_the_cycle(ns)
    _a_fetches(ns)

    b_run = _wave_run(ns.clone, story)
    answer = _write_wave(ns.clone, b_run)
    assert answer["written"] is True and answer["scores"] == 1, answer
    assert _same(answer, _folder(ns.clone) / f"wave.{WAVE}-1.json"), answer
    rel = _rel(ns.clone, answer)
    assert claims.covering(rel) == [("cycle", CYCLE, "paths")]
    claims._budget_until = 0.0
    synced = run_sync(ns.clone, "sync")
    assert synced["ok"] is True, (synced.get("error"), synced.get("rejected"))
    assert _aside_for(synced, rel) == [], synced.get("aside")
    assert _remote_show(ns, rel).returncode == 0

    a_run = _wave_run(ns.origin, story)
    with pytest.raises(StoreRefused) as refused:
        _write_wave(ns.origin, a_run)
    assert refused.value.code == "claim_not_held", refused.value
    assert not (_folder(ns.origin) / f"wave.{WAVE}-1.json").exists()


def test_write_once_and_the_numbering_hold_under_the_new_name(tmp_path):
    """(4) The second write of the same content writes nothing and answers
    the newest file's path; a new content takes the next number, the file
    there keeping its bytes — for a story's file and for a wave's."""
    ns, story = _ready(tmp_path)
    _a_holds_its_story(ns, story)
    _b_holds_the_cycle(ns)
    _a_fetches(ns)

    run_id = _story_run(ns.origin, story)
    first = _write_story(ns.origin, story, run_id)
    one = _folder(ns.origin) / f"story.{story}-1.json"
    assert first["written"] is True and _same(first, one), first
    bytes_one = one.read_bytes()
    again = _write_story(ns.origin, story, run_id)
    assert again["written"] is False and _same(again, one), again
    _late_finding(ns.origin, run_id, story)
    second = _write_story(ns.origin, story, run_id)
    assert second["written"] is True, second
    assert _same(second, _folder(ns.origin) / f"story.{story}-2.json"), second
    assert one.read_bytes() == bytes_one
    assert _names(ns.origin) == [f"story.{story}-1.json", f"story.{story}-2.json"]

    b_run = _wave_run(ns.clone, story)
    wave_one = _write_wave(ns.clone, b_run)
    assert _same(wave_one, _folder(ns.clone) / f"wave.{WAVE}-1.json"), wave_one
    wave_again = _write_wave(ns.clone, b_run)
    assert wave_again["written"] is False and wave_again["path"] == wave_one["path"]
    _score(ns.clone, b_run, "hs-eval-l1-p2", 0.9)
    wave_two = _write_wave(ns.clone, b_run)
    assert wave_two["written"] is True, wave_two
    assert _same(wave_two, _folder(ns.clone) / f"wave.{WAVE}-2.json"), wave_two


def test_a_file_of_the_old_name_is_left_where_it_stands(tmp_path):
    """(5) A file an earlier version wrote under the bare name — the same
    content — stands in the folder: it is left as it is, not read as the
    newest and not counted; the first write under the new name is
    number 1."""
    ns, story = _ready(tmp_path)
    _a_holds_its_story(ns, story)
    _b_holds_the_cycle(ns)
    _a_fetches(ns)

    run_id = _story_run(ns.origin, story)
    b_run = _wave_run(ns.clone, story)
    for root, write, bare in (
        (ns.origin, lambda: _write_story(ns.origin, story, run_id), story),
        (ns.clone, lambda: _write_wave(ns.clone, b_run), WAVE),
    ):
        # The bytes an earlier version wrote: the same content, at the
        # bare names 1 and 7 (a numbering that read them would answer 8).
        made = Path(write()["path"])
        old_one = _folder(root) / f"{bare}-1.json"
        old_seven = _folder(root) / f"{bare}-7.json"
        text = made.read_bytes()
        os.replace(made, old_one)
        old_seven.write_bytes(text)
        before = {path.name: path.read_bytes() for path in (old_one, old_seven)}

        answer = write()
        assert answer["written"] is True, answer
        key = "story" if bare == story else "wave"
        new = _folder(root) / f"{key}.{bare}-1.json"
        assert _same(answer, new), answer
        assert new.read_bytes() == text
        assert {path.name: path.read_bytes() for path in (old_one, old_seven)} == before
        assert _names(root) == sorted([old_one.name, old_seven.name, new.name])


def test_with_team_use_off_every_write_passes(tmp_path):
    """(6) With team use off every write passes, as on the base: A's story
    run and A's wave run write their files although B holds the cycle and
    took A's story over — the same writes refused while team use is on."""
    ns, story = _ready(tmp_path)
    _a_holds_its_story(ns, story)
    _b_holds_the_cycle(ns)
    _b_takes_the_story_over(ns, story)
    _a_fetches(ns)

    story_run = _story_run(ns.origin, story)
    wave_run = _wave_run(ns.origin, story)
    for write in (lambda: _write_story(ns.origin, story, story_run),
                  lambda: _write_wave(ns.origin, wave_run)):
        with pytest.raises(StoreRefused) as refused:
            write()
        assert refused.value.code == "claim_not_held", refused.value

    set_keys(ns.origin, "team", enabled=False)
    assert claims.team_on(ns.origin) is False
    told = _write_story(ns.origin, story, story_run)
    assert told["written"] is True, told
    assert _same(told, _folder(ns.origin) / f"story.{story}-1.json"), told
    waved = _write_wave(ns.origin, wave_run)
    assert waved["written"] is True, waved
    assert _same(waved, _folder(ns.origin) / f"wave.{WAVE}-1.json"), waved
