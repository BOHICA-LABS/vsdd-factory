"""T-HOLD for a story scope through the real sync (finding ORCH-576, round
fix-claims-sync-holder): two clones of one bare repository, the real
``claims.take`` and ``claims.takeover``, the real ``sync`` — a set-aside
never stood for a path of a story another clone holds, because the sync's
covering read the scope's template id (``story.<id>``), whose claim file
never exists. The design (rewrite/spec/tables/work-claim-checks.toml,
[T-HOLD]): the remote's version of each such path stands, and this clone's
is set aside and listed as T-COMBINE lists a record; a decision's
settlement is never withheld; [T-TAKEOVER]: T-HOLD withholds what the old
holder writes to the unit from its next sync on.

Measured on the base this round is cut from (ba27e078, 2026-12-05, the
round's probes through the queue): A's story-unit write under B's take
published with ``aside: []`` and ``_holder_covering`` answering
``("", "")``; a decision A opened for the story published too; the
control — B holding the cycle's claim — set the plan record aside with
``claim_held_elsewhere``. Cases (i), (ii) and (iii) are red without the
binding of the story scope to the story the path names; cases (iv) to
(vii) are the controls that must stay green on both.
"""

from __future__ import annotations

import json
import subprocess as sp

import pytest

from tests.unit._fresh_repo import F
from tests.unit._team_claims import CYCLE, catch_up, stories
from tests.unit.test_team_claims_hold import _pair
from vsdd.state import claims
from vsdd.state.sync import sync as run_sync


@pytest.fixture(autouse=True)
def _fresh_budget(monkeypatch):
    monkeypatch.setattr(claims, "_budget_until", 0.0)


def _ready(tmp_path, *, how_many: int = 1):
    """The pair, stories, the cycle, and both clones synced — B's tree is
    as far as the remote, A's last fetch predates every claim below."""
    from vsdd.state.cycles import cycle_open

    ns = _pair(tmp_path)
    made = stories(ns, how_many)
    try:
        cycle_open(ns.origin, kind="product", title="the holder round",
                   request="brief", id=CYCLE)
    except Exception:
        pass  # the cycle may stand already
    first = run_sync(ns.origin, "sync")
    assert first["ok"] is True, first["error"]
    caught = catch_up(ns.clone)
    assert caught["ok"] is True, caught["error"]
    return ns, made


def _remote_show(ns, path: str) -> sp.CompletedProcess:
    return sp.run(["git", "-C", str(ns.bare), "show", f"{F}:{path}"],
                  capture_output=True, text=True)


def _aside_for(answer, path: str) -> dict:
    return [entry for entry in answer.get("aside", [])
            if entry.get("path") == path]


def test_a_held_storys_unit_is_set_aside(tmp_path):
    """(i) A's unit of a story B holds, written before A fetched: A's sync
    answers ok, the path is set aside ``claim_held_elsewhere`` naming B's
    clone, A's version is kept under ``local/aside``, and the remote holds
    no version of A's."""
    from vsdd.state.cycles import closure_update

    ns, made = _ready(tmp_path)
    story = made[0]
    b_clone = claims.clone_id(ns.clone)
    assert b_clone != claims.clone_id(ns.origin)
    taken = claims.take(ns.clone, [(f"story.{story}", CYCLE)], run="r-B",
                        workflow="story", subject=story)
    assert taken["ok"] is True, taken["error"]

    def prepare(record):
        record["probe"] = "A's version"

    closure_update(ns.origin, CYCLE, "story", story, prepare)
    unit = f"cycles/{CYCLE}/units/story.{story}.json"
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, (answer.get("error"), answer.get("rejected"))

    asides = _aside_for(answer, unit)
    assert len(asides) == 1, answer.get("aside")
    entry = asides[0]
    assert entry["reason"] == "claim_held_elsewhere", entry
    assert entry["theirs_by"] == b_clone, entry
    kept = ns.origin / ".factory" / entry["kept"]
    assert "A's version" in kept.read_text(encoding="utf-8"), kept
    on_remote = _remote_show(ns, unit)
    assert on_remote.returncode != 0, on_remote.stdout


def test_a_held_storys_standing_unit_is_set_aside_when_only_a_changed_it(tmp_path):
    """(ii) A held the story and published its unit; B took the claim over
    ([T-TAKEOVER]) and left the unit alone; A, which has not fetched,
    changes the standing unit. Since the common base only A changed it, so
    the set-aside is the claims row's own ``claim_held_elsewhere`` (where
    both changed it, the combine's ``record_changed_on_both`` stands —
    measured on the base, the round's probes)."""
    from vsdd.state.cycles import closure_update

    ns, made = _ready(tmp_path)
    story = made[0]
    a_clone = claims.clone_id(ns.origin)
    b_clone = claims.clone_id(ns.clone)
    taken = claims.take(ns.origin, [(f"story.{story}", CYCLE)], run="r-A",
                        workflow="story", subject=story)
    assert taken["ok"] is True, taken["error"]

    def write_first(record):
        record["probe"] = "A's first version"

    closure_update(ns.origin, CYCLE, "story", story, write_first)
    first = run_sync(ns.origin, "sync")
    assert first["ok"] is True, (first.get("error"), first.get("rejected"))
    assert _aside_for(first, f"cycles/{CYCLE}/units/story.{story}.json") == []

    caught = catch_up(ns.clone)
    assert caught["ok"] is True, caught["error"]
    overtook = claims.takeover(ns.clone, f"story.{story}", CYCLE,
                               note="the take-over")
    assert overtook["ok"] is True, overtook["error"]

    def write_second(record):
        record["probe"] = "A's second version"

    closure_update(ns.origin, CYCLE, "story", story, write_second)
    unit = f"cycles/{CYCLE}/units/story.{story}.json"
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, (answer.get("error"), answer.get("rejected"))

    asides = _aside_for(answer, unit)
    assert len(asides) == 1, answer.get("aside")
    entry = asides[0]
    assert entry["reason"] == "claim_held_elsewhere", entry
    assert entry["theirs_by"] == b_clone, entry
    assert entry["theirs_by"] != a_clone
    kept = ns.origin / ".factory" / entry["kept"]
    assert "A's second version" in kept.read_text(encoding="utf-8"), kept
    on_remote = _remote_show(ns, unit)
    assert on_remote.returncode == 0, on_remote.stderr
    assert "A's second version" not in on_remote.stdout, on_remote.stdout


def test_a_decision_a_added_for_a_held_story_is_set_aside(tmp_path):
    """(iii) A decision A newly opened for a story B holds: the record and
    its packet are both set aside, and neither stands on the remote."""
    from vsdd.state.decisions import decision_open

    ns, made = _ready(tmp_path)
    story = made[0]
    b_clone = claims.clone_id(ns.clone)
    taken = claims.take(ns.clone, [(f"story.{story}", CYCLE)], run="r-B",
                        workflow="story", subject=story)
    assert taken["ok"] is True, taken["error"]

    opened = decision_open(ns.origin, cycle=CYCLE, kind="blocked",
                           subject=story, reason="environment",
                           packet="# blocked\n\nA's decision of a story B holds.\n")
    assert opened.get("status") == "open", opened
    record = f"cycles/{CYCLE}/decisions/blocked.{story}.json"
    packet = f"cycles/{CYCLE}/decisions/blocked.{story}.md"
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, (answer.get("error"), answer.get("rejected"))

    record_asides = _aside_for(answer, record)
    assert len(record_asides) == 1, answer.get("aside")
    assert record_asides[0]["reason"] == "claim_held_elsewhere"
    assert record_asides[0]["theirs_by"] == b_clone
    packet_asides = _aside_for(answer, packet)
    assert len(packet_asides) == 1, answer.get("aside")
    assert packet_asides[0]["reason"] == "claim_held_elsewhere"
    assert packet_asides[0]["theirs_by"] == b_clone
    assert _remote_show(ns, record).returncode != 0
    assert _remote_show(ns, packet).returncode != 0


def test_a_settlement_of_a_standing_decision_is_published(tmp_path):
    """(iv) A decision of the story that stands on the remote, settled by
    A (the record rewritten as the landed test
    ``test_a_modified_not_added_novelty_is_not_set_aside`` rewrites it): A's
    sync publishes it, ``aside`` holds nothing of it, the remote reads the
    settlement."""
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_open

    ns, made = _ready(tmp_path)
    story = made[0]
    taken = claims.take(ns.clone, [(f"story.{story}", CYCLE)], run="r-B",
                        workflow="story", subject=story)
    assert taken["ok"] is True, taken["error"]

    # B's own work on the story keeps its claim standing while A settles:
    # the story's unit record exists, so no full sync releases the claim
    # before A's settlement reaches the sync (measured on the base: with
    # no unit record the release duty takes the claim away).
    def hold_work(record):
        record["probe"] = "B's version"

    closure_update(ns.clone, CYCLE, "story", story, hold_work)
    opened = decision_open(ns.clone, cycle=CYCLE, kind="blocked",
                           subject=story, reason="environment",
                           packet="# blocked\n\nB's decision of its own story.\n")
    assert opened.get("status") == "open", opened
    published = run_sync(ns.clone, "sync")
    assert published["ok"] is True, (published.get("error"),
                                     published.get("rejected"))
    caught = catch_up(ns.origin)
    assert caught["ok"] is True, caught["error"]

    record = ns.origin / ".factory" / "cycles" / CYCLE / "decisions" / f"blocked.{story}.json"
    standing = json.loads(record.read_text(encoding="utf-8"))
    record.write_text(
        json.dumps({**standing, "choice": "yes", "status": "approved"},
                   indent=2) + "\n", encoding="utf-8")
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, (answer.get("error"), answer.get("rejected"))
    remote_record = f"cycles/{CYCLE}/decisions/blocked.{story}.json"
    assert _aside_for(answer, remote_record) == [], answer.get("aside")
    on_remote = _remote_show(ns, remote_record)
    assert on_remote.returncode == 0, on_remote.stderr
    assert "approved" in on_remote.stdout, on_remote.stdout


def test_a_holding_storys_own_work_publishes(tmp_path):
    """(v) A holds the story itself: nothing of its own story is set aside
    and its unit reaches the remote."""
    from vsdd.state.cycles import closure_update

    ns, made = _ready(tmp_path)
    story = made[0]
    taken = claims.take(ns.origin, [(f"story.{story}", CYCLE)], run="r-A",
                        workflow="story", subject=story)
    assert taken["ok"] is True, taken["error"]

    def prepare(record):
        record["probe"] = "A's own work"

    closure_update(ns.origin, CYCLE, "story", story, prepare)
    unit = f"cycles/{CYCLE}/units/story.{story}.json"
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, (answer.get("error"), answer.get("rejected"))
    assert _aside_for(answer, unit) == [], answer.get("aside")
    on_remote = _remote_show(ns, unit)
    assert on_remote.returncode == 0, on_remote.stderr
    assert "A's own work" in on_remote.stdout, on_remote.stdout


def test_another_storys_unit_is_published(tmp_path):
    """(vi) Another story's unit — S-1.02, held by nobody — written by A
    while B holds S-1.01: published."""
    from vsdd.state.cycles import closure_update

    ns, made = _ready(tmp_path, how_many=2)
    held, free = made
    taken = claims.take(ns.clone, [(f"story.{held}", CYCLE)], run="r-B",
                        workflow="story", subject=held)
    assert taken["ok"] is True, taken["error"]

    def prepare(record):
        record["probe"] = "A's other story"

    closure_update(ns.origin, CYCLE, "story", free, prepare)
    unit = f"cycles/{CYCLE}/units/story.{free}.json"
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, (answer.get("error"), answer.get("rejected"))
    assert _aside_for(answer, unit) == [], answer.get("aside")
    on_remote = _remote_show(ns, unit)
    assert on_remote.returncode == 0, on_remote.stderr
    assert "A's other story" in on_remote.stdout, on_remote.stdout


def test_a_path_that_names_no_story_publishes_under_a_story_claim(tmp_path):
    """(vii) Paths that name no story — a decision named for no story, and
    a demo folder of another cycle — under B's story claim: published, as
    on the base."""
    from tests.unit._team_claims import _commit_state

    ns, made = _ready(tmp_path)
    story = made[0]
    taken = claims.take(ns.clone, [(f"story.{story}", CYCLE)], run="r-B",
                        workflow="story", subject=story)
    assert taken["ok"] is True, taken["error"]

    decision = ns.origin / ".factory" / "cycles" / CYCLE / "decisions" / "nostory.json"
    decision.parent.mkdir(parents=True, exist_ok=True)
    decision.write_text(json.dumps(
        {"id": "D-9", "kind": "brief", "status": "open", "choice": "",
         "values": {}, "note": "", "digest": "",
         "opened": "2026-11-26T14:02:11Z"}, indent=2) + "\n", encoding="utf-8")
    _commit_state(ns.origin, "the decision named for no story")

    page = ns.origin / ".factory" / "demo" / "2.0" / story / "page.md"
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text("# another cycle's demo folder\n", encoding="utf-8")
    _commit_state(ns.origin, "the demo folder of another cycle")

    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, (answer.get("error"), answer.get("rejected"))
    remote_decision = f"cycles/{CYCLE}/decisions/nostory.json"
    remote_page = f"demo/2.0/{story}/page.md"
    assert _aside_for(answer, remote_decision) == [], answer.get("aside")
    assert _aside_for(answer, remote_page) == [], answer.get("aside")
    assert _remote_show(ns, remote_decision).returncode == 0
    assert _remote_show(ns, remote_page).returncode == 0


# ----- the sync's bound reading and the guard's stand or fall together -----

#: The paths on which the sync's reading of the covering is held equal to
#: the write-path guard's. The first 33 are the paths of the round's
#: set-aside table (six holders x 33 paths x added and modified, base
#: ba27e078, measured 2026-12-05); nine forms beside them cover the shapes
#: the table does not: a story id with a hyphen and a letter suffix, an
#: evaluation whose suffix itself holds a hyphen, a decision named for no
#: story. The binding's one home is claims.bound_covering (finding
#: fix-claims-sync-holder-C1-1): the guard's ``claims._guard_targets`` is
#: its alias and the sync's ``covering_candidates`` reads it, so the two
#: spellings cannot drift apart.
_FORMS = (
    "cycles/{cycle}/units/story.S-1.01a.json",
    "cycles/{cycle}/red/S-1.01a.json",
    "cycles/{cycle}/decisions/blocked.S-1.01a.json",
    "holdout/evaluations/{cycle}/story.S-1.01-a-b.json",
    "demo/{cycle}/S-1.01a/shots/two.png",
    "cycles/{cycle}/decisions/nostory.json",
    "stories/E-1/S-1.01a.md",
    "cycles/{cycle}/units/wave.W-2.json",
    "requests/R-2.json",
)


def _table_paths() -> list:
    first, second = "S-1.01", "S-1.02"
    table = (
        f"cycles/{CYCLE}/units/story.{first}.json",
        f"cycles/{CYCLE}/red/{first}.json",
        f"demo/{CYCLE}/{first}/page.md",
        f"demo/{CYCLE}/{first}/shots/one.png",
        f"holdout/evaluations/{CYCLE}/story.{first}-a.json",
        f"cycles/{CYCLE}/decisions/blocked.{first}.json",
        f"cycles/{CYCLE}/decisions/blocked.{first}.md",
        f"cycles/{CYCLE}/decisions/review.{first}.json",
        f"cycles/{CYCLE}/decisions/finding.{first}.json",
        f"cycles/{CYCLE}/units/story.{second}.json",
        f"cycles/{CYCLE}/red/{second}.json",
        f"cycles/{CYCLE}/decisions/blocked.{second}.json",
        f"holdout/evaluations/{CYCLE}/story.{second}-a.json",
        f"cycles/{CYCLE}/cycle.json",
        f"cycles/{CYCLE}/units/plan.json",
        f"cycles/{CYCLE}/units/wave.W-01.json",
        f"cycles/{CYCLE}/units/spike-x.json",
        f"cycles/{CYCLE}/units/discover-y.json",
        f"holdout/evaluations/{CYCLE}/wave.W-01.json",
        f"cycles/{CYCLE}/decisions/spec.json",
        f"cycles/{CYCLE}/decisions/merge.json",
        f"cycles/{CYCLE}/decisions/plan.json",
        f"cycles/{CYCLE}/decisions/brief.json",
        f"cycles/{CYCLE}/decisions/ideas.json",
        f"cycles/{CYCLE}/decisions/blocked.feature.json",
        "specs/product/prd.md",
        "specs/product/brief.md",
        "holdout/HS-001.md",
        f"stories/E-1/{first}.md",
        f"cycles/{CYCLE}/claims/story.{first}.json",
        "cycles/2.0/units/story.S-1.01.json",
        "cycles/2.0/decisions/blocked.S-1.01.json",
        "requests/R-1.json",
    )
    forms = tuple(form.format(cycle=CYCLE) for form in _FORMS)
    return [*table, *forms]


@pytest.mark.parametrize("path", _table_paths())
def test_the_syncs_covering_reads_as_the_guards_does(path):
    """fix-claims-sync-holder-C1-1, differential: the sync's
    ``covering_candidates`` answers exactly what the write-path guard's
    ``claims._guard_targets`` answers. Since fix-claims-sync-holder-C1-1
    both are ``claims.bound_covering`` — the bound reading's one home,
    with ``_guard_targets`` the guard's alias — so this test holds the
    sync to the guard's bound reading: a second copy that comes back and
    drifts from it fails here. A misspelled binding inside
    ``bound_covering`` itself is caught by the three set-aside cases
    (row fchs-guard-binding-spelling of
    fix_claims_sync_holder_breaks.json). Measured by the confirmer of
    the round on 42 paths (these 42, base ba27e078): the two readings
    agree on every one. The drop branch is reached by no path of the
    shipped scope table (every story glob carries ``<id>``); both
    readers answer from the one function, so the equality holds on
    paths that name no story as well."""
    from vsdd.state.claims_sync import covering_candidates

    mine = covering_candidates(path)
    guards = claims._guard_targets(path)
    assert mine == guards, f"{path}: the sync reads {mine}, the guard {guards}"


def test_a_story_scope_glob_without_an_id_group_drops_the_triple(monkeypatch):
    """fix-claims-sync-holder-C1-1, the drop branch: a story-scope glob
    whose shapes carry no ``<id>`` group names a story nowhere, so the
    bound reading drops the triple instead of keeping the template's
    ``story.<id>`` claim — read from both homes, the guard's
    ``claims._guard_targets`` and the sync's ``covering_candidates``.
    No glob of the shipped scope table reaches the branch (every story
    glob carries ``<id>``; measured on the 42 landed paths and the
    report's 38 further paths: none reaches it), so the test patches the
    typed view's story matchers with the same shapes, ``<id>`` renamed.
    Under the break that keeps the template triple (row
    fchs-drop-branch-keeps-template) both readers answer ``story.<id>``
    and the test fails."""
    from vsdd.state.claims import _Matcher, _compile
    from vsdd.state.claims_sync import covering_candidates

    path = f"cycles/{CYCLE}/units/story.S-1.01.json"
    assert ("story.<id>", CYCLE, "paths") in claims.covering(path)

    scope = claims._TEMPLATES["story.<id>"]
    for kind in ("paths", "new"):
        globs = scope.covers_paths if kind == "paths" else scope.covers_new
        unnamed = tuple(
            _compile(glob.replace("<sid>", "<no_id>").replace("<id>", "<no_id>"))
            for glob in globs)
        shipped = claims._MATCHERS[("story.<id>", kind)]
        monkeypatch.setitem(claims._MATCHERS, ("story.<id>", kind),
                            _Matcher(unnamed, shipped.not_patterns))

    assert claims._matched_story(path, "paths") == ""
    assert claims._guard_targets(path) == []
    assert covering_candidates(path) == []
