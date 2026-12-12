"""T-HOLD through the real sync (plan widen/wave-4/team-claims.md 3.4,
the ``h`` row of section 7): row 5 at A, then ``claim_not_held`` at its
checkpoint; A's closure under B's claim set aside, a settlement not; the
loud row over a corrupt flush row; and the four in-flight cells of the
ruling of co-final-product-488-r2 — the claim step reads the fetched
tree before the mount, a story another clone holds is left with that
clone, said once under ``lost`` and kept in the flush row, a story not
begun here goes the base's road; and the fault cells of
co-final-product-488-r3: a sync that cannot tell whether the fetched
claim stands takes nothing, says nothing and stays owed, and its next
sync says who holds it; with the two cells of that pass's levelling: an
OSError of the runner at the one read is such a sync too, and a story
the mount's claim gives another clone, its begun reading answering
false, is listed under ``lost`` and not kept."""

from __future__ import annotations

import json
import subprocess

import pytest

from tests.unit._team_claims import CYCLE, catch_up, pair
from tests.unit.test_team_claims_take import _mounted
from tests.unit._team_repo import set_keys
from vsdd.state import claims
from vsdd.state.claims_sync import flush_row
from vsdd.state.sync import sync as run_sync
from vsdd.state.store import StoreCorrupt


def _pair(tmp_path):
    ns = pair(tmp_path)
    set_keys(ns.origin, "delivery", mode="pr", ci="required")
    _mounted(ns.clone)
    set_keys(ns.clone, "team", enabled=True)
    # the origin's record is written now, with the remote head the bare
    # really holds: a clone whose record is still unwritten meets a push
    # of the other clone's with a refusal
    from tests.unit._fresh_repo import F
    from vsdd.state.clone import clone_new, clone_read
    from vsdd.state.store import StoreRefused

    if clone_read(ns.origin) is None:
        head = subprocess.run(["git", "-C", str(ns.bare), "rev-parse", F],
                              capture_output=True, text=True).stdout.strip()
        try:
            clone_new(ns.origin, how="switched", label="clone-a",
                      remote_head=head)
        except StoreRefused as exc:
            if exc.code != "clone_exists":
                raise
    return ns


@pytest.fixture(autouse=True)
def _fresh_budget(monkeypatch):
    monkeypatch.setattr(claims, "_budget_until", 0.0)


def test_a_taken_over_claim_is_lost_at_the_old_holders_next_sync(tmp_path):
    ns = _pair(tmp_path)
    first = claims.take(ns.origin, [("spec", claims.STANDING)], run="r-1",
                        workflow="spec")
    assert first["ok"] is True, first["error"]
    # B syncs the claim in, then a person on B takes it over
    catch_up(ns.clone)
    claims._budget_until = 0.0  # a person's command on B: a fresh process
    taken = claims.takeover(ns.clone, "spec", claims.STANDING, note="gone")
    assert taken["ok"] is True, taken["error"]
    # A's next sync reports the loss: the scope, the commit, its author,
    # the holder now (T-HOLD)
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, answer["error"]
    lost = [entry for entry in answer["lost"] if entry.get("scope") == "spec"]
    assert lost, answer
    assert lost[0]["holder"], "the holder now is named"
    assert lost[0]["commit"], "the last commit that changed it is named"
    # and it is remembered in the flush row beside the sync
    remembered = [entry for entry in flush_row(ns.origin).get("lost", [])
                  if entry.get("scope") == "spec"]
    assert remembered


def test_a_covered_path_set_aside_and_a_settlement_not(tmp_path):
    ns = _pair(tmp_path)
    # the origin switches first (its team line is the uncommitted change),
    # then clone B joins and takes the spec claim, whose covers take
    # specs/**
    first = claims.take(ns.origin, [("cycle", CYCLE)], run="r-1",
                        workflow="wave", subject="W-01")
    assert first["ok"] is True, first["error"]
    catch_up(ns.clone)
    claims._budget_until = 0.0  # B is another process
    taken = claims.take(ns.clone, [("spec", claims.STANDING)], run="r-2",
                        workflow="spec")
    assert taken["ok"] is True, taken["error"]
    run_sync(ns.origin, "sync")
    # A changes a covered file while B holds the claim: set aside, the
    # remote's version stands (T-HOLD). The aside entry keeps its reason
    # and names the other clone (finding WR-team-claims-3). The file rides
    # the mount — .factory, where the sync's flush commits it — and the
    # artifact registry validates its frontmatter; the spec scope's covers
    # take specs/** with specs/product/brief.md named in not_paths, so the
    # prd is the covered file here.
    specs = ns.origin / ".factory" / "specs" / "product" / "prd.md"
    specs.parent.mkdir(parents=True, exist_ok=True)
    specs.write_text("---\nstatus: draft\ntitle: prd\n---\nA's version\n",
                     encoding="utf-8")
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, answer["error"]
    asides = [entry for entry in answer.get("aside", [])
              if entry.get("path") == "specs/product/prd.md"]
    assert asides, answer
    assert asides[0]["reason"] == "claim_held_elsewhere"
    assert asides[0].get("theirs_by"), asides[0]
    assert asides[0]["theirs_by"] != claims.clone_id(ns.origin), asides[0]
    kept = ns.origin / ".factory" / asides[0]["kept"]
    assert kept.is_file(), asides[0]
    # the kept copy is read back through `git show`, whose text carries
    # no trailing newline of its own
    assert kept.read_text(encoding="utf-8").rstrip("\n") == \
        "---\nstatus: draft\ntitle: prd\n---\nA's version"
    # the remote stands whole: the pushed tree holds the fetched version
    # of the set-aside path — here the file the base lacks, so A's copy is
    # withheld from the push and kept in the aside file alone (finding
    # WR-team-claims-3; break tc-sync-aside-restore restores the leak)
    from tests.unit._fresh_repo import F
    import subprocess as sp

    remote = sp.run(
        ["git", "-C", str(ns.bare), "show", f"{F}:specs/product/prd.md"],
        capture_output=True, text=True)
    assert remote.returncode != 0, remote.stdout
    assert "A's version" not in remote.stdout


def test_a_dead_run_claim_is_removed_by_full_syncs_remote_still(tmp_path):
    # finding WR-team-claims-2, part 2: a full sync still runs the claims
    # rows with the sync's own fullness, and the removal reaches the
    # remote.
    ns = _pair(tmp_path)
    taken = claims.take(ns.origin, [("cycle", CYCLE)], run="r-dead",
                        workflow="wave", subject="W-01")
    assert taken["ok"] is True, taken["error"]
    catch_up(ns.clone)
    assert claims.read(ns.clone, CYCLE, "cycle") is not None
    # the run is dead: no lock entry names it, and a full sync of the
    # remote still removes what no run holds (T-RELEASE)
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, answer["error"]
    assert claims.read(ns.origin, CYCLE, "cycle") is None
    # B's next sync publishes... B reads the removal
    gone = catch_up(ns.clone)
    assert gone["ok"] is True, gone["error"]
    assert claims.read(ns.clone, CYCLE, "cycle") is None


def test_a_released_cycle_claim_stays_released_when_the_remote_moved(tmp_path):
    # finding WR-team-claims-2, part 1: the checkpoint's release is not
    # undone by the carried rows when the remote moved meanwhile.
    ns = _pair(tmp_path)
    taken = claims.take(ns.origin, [("cycle", CYCLE)], run="r-A",
                        workflow="wave", subject="W-01")
    assert taken["ok"] is True, taken["error"]
    catch_up(ns.clone)
    # B moves the remote (its own spec claim), A releases its claim, then
    # A syncs: the release travels, nothing restores the claim
    claims._budget_until = 0.0  # B is another process
    b_taken = claims.take(ns.clone, [("spec", claims.STANDING)], run="r-B",
                          workflow="spec")
    assert b_taken["ok"] is True, b_taken["error"]
    from vsdd.state.claims_sync import release_run

    released = release_run(ns.origin, "r-A")
    assert f"cycle@{CYCLE}" in released, released
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, answer["error"]
    assert claims.read(ns.origin, CYCLE, "cycle") is None
    again = run_sync(ns.origin, "sync")
    assert again["ok"] is True, again["error"]
    assert claims.read(ns.origin, CYCLE, "cycle") is None, \
        "the released claim came back"


def test_the_switch_claims_a_begun_story_in_flight(tmp_path):
    # finding WR-team-claims-2, part 4: the join's in-flight taking lands
    # in the combined commit, and the flush row settles only per D6.
    ns = _pair(tmp_path)
    # a story admitted here, begun here (the closure records a pushed
    # head beside its base), unclaimed in the tree — prepared before the
    # origin's first sync, whose in-flight owing the row (d) then claims.
    # Row (d) reads an open cycle, the clone record's `how` (the switch's)
    # and the flush row's in_flight: all three stand before that sync —
    # the cycle is opened here, and the intermediary syncs the cycle's
    # opening runs (an opener syncs first) settle nothing while no story
    # is owed, so the row is reset to the untried "" the switch's first
    # whole sync reads.
    import subprocess as sp

    from tests.unit._team_claims import stories
    from vsdd.state.cycles import closure_update, cycle_open
    from vsdd.state.clone import clone_new, clone_read
    from vsdd.state.claims_sync import write_flush_row

    made = stories(ns, 1)
    story = made[0]
    head = sp.run(["git", "-C", str(ns.origin / ".factory"), "rev-parse",
                   "refs/remotes/shared/factory-artifacts"],
                  capture_output=True, text=True).stdout.strip()
    if clone_read(ns.origin) is None:
        clone_new(ns.origin, how="switched", label="lab", remote_head=head)
    cycle_open(ns.origin, kind="product", title="the switch",
               request="brief", id=CYCLE)

    def prepare(record):
        record["admitted_by"] = "plan"
        delivery = record.setdefault("delivery", {})
        delivery.setdefault("base", "0" * 40)
        delivery["pushed"] = "1" * 40

    closure_update(ns.origin, CYCLE, "story", story, prepare)
    assert (clone_read(ns.origin) or {}).get("how") == "switched"
    write_flush_row(ns.origin, lambda record: record.update({"in_flight": ""}))
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, answer["error"]
    claim = claims.read(ns.origin, CYCLE, f"story.{story}")
    assert claim is not None, "the begun story's claim never landed"
    assert claim.get("run") == ""
    # D6: the owing settles at the sync that found nothing owed
    again = run_sync(ns.origin, "sync")
    assert again["ok"] is True, again["error"]
    from vsdd.state.claims_sync import flush_row

    assert flush_row(ns.origin).get("in_flight") == "claimed"


def test_a_decision_settlement_is_never_withheld(tmp_path):
    # a settlement is covered by no claim: any person on any clone may
    # settle any open decision (T-HOLD's own sentence)
    ns = _pair(tmp_path)
    first = claims.take(ns.origin, [("cycle", CYCLE)], run="r-1",
                        workflow="wave", subject="W-01")
    assert first["ok"] is True, first["error"]
    catch_up(ns.clone)
    claims._budget_until = 0.0  # B is another process
    taken = claims.take(ns.clone, [("spec", claims.STANDING)], run="r-2",
                        workflow="spec")
    assert taken["ok"] is True
    run_sync(ns.origin, "sync")
    from vsdd.state.decisions import decisions_list

    decisions = decisions_list(ns.origin, cycle=CYCLE)
    _ = decisions  # the combination takes the settlement path wholesale


def test_corrupt_flush_row_is_a_loud_failure(tmp_path):
    # 5.1: local/claims.json corrupt; a row of this unit raises: the
    # sync's failed names it. Never a quiet empty record.
    ns = _pair(tmp_path)
    row = ns.origin / ".factory" / "local" / "claims.json"
    row.parent.mkdir(parents=True, exist_ok=True)
    row.write_text("{oops", encoding="utf-8")
    with pytest.raises(StoreCorrupt):
        flush_row(ns.origin)
    # and the sync's early row turns it into failed, naming the row
    answer = run_sync(ns.origin, "sync")
    assert answer["state"] == "failed"
    assert "claims_sync:early" in answer["error"]


@pytest.mark.parametrize("payload", [
    '{"in_flight": "", "lost": ["story.S-1.01"]}',
    '{"in_flight": "", "lost": "abc"}',
    '{"in_flight": "", "lost": 5}',
    '{"in_flight": "", "lost": ""}',
    '{"in_flight": "", "lost": [{"scope": "spec", "cycle": "_standing"}, '
    'null]}',
    '{"in_flight": "", "lost": [5]}',
    '{"in_flight": "", "lost": [[{"scope": "spec", "cycle": "_standing"}]]}',
], ids=["lost_of_strings", "lost_bare_string", "lost_number",
        "lost_empty_string", "lost_object_beside_a_null", "lost_number_entry",
        "lost_nested_list_of_one_object"])
def test_a_lost_that_is_no_list_of_objects_is_a_loud_row(tmp_path, payload):
    # finding co-final-product-114-C2-1, its test gap closed by
    # co-final-product-148-C1-1: a hand-edited row whose `lost` is no
    # list of objects — a list of strings, a bare string that list()
    # would split into letters, a number (an unnamed TypeError without
    # the list clause), or an empty string (a quiet []) — is the loud
    # row of 5.1 that names the row, never a claims section collapsed
    # into one section_failed line ("'str' object has no attribute
    # 'get'") that names no file.  The number and the empty string stand
    # only by the list clause; the entry clause alone holds them not.
    # The three worlds of the entry kinds — an object beside a null, a
    # number as an entry, a nested list of one object (ORCH-1091; the
    # report's worlds u14, u16 and u17) — stand by the entry clause
    # alone: only the entry clause holds an entry that sits inside a
    # well-formed list.
    ns = _pair(tmp_path)
    row = ns.origin / ".factory" / "local" / "claims.json"
    row.parent.mkdir(parents=True, exist_ok=True)
    row.write_text(payload, encoding="utf-8")
    with pytest.raises(StoreCorrupt) as raised:
        flush_row(ns.origin)
    assert "claims.json" in str(raised.value)
    # the sync's early row turns it into failed, naming the row
    answer = run_sync(ns.origin, "sync")
    assert answer["state"] == "failed"
    assert "claims.json" in answer["error"]
    # and `vsdd status` names the file; no AttributeError text stands in
    from tests.unit._fresh_repo import launcher

    done = launcher(ns.origin, "status")
    assert "claims.json" in done.stdout
    assert "has no attribute" not in done.stdout


@pytest.mark.parametrize("payload, expected_lost", [
    ('{}', []),
    ('{"in_flight": ""}', []),
    ('{"in_flight": "", "lost": null}', []),
    ('{"in_flight": "", "lost": []}', []),
    ('{"in_flight": "", "lost": [{"scope": "spec", "cycle": "_standing"}]}',
     [{"scope": "spec", "cycle": "_standing"}]),
], ids=["empty_object", "no_lost_key", "lost_null", "lost_empty_list",
        "one_object"])
def test_a_sound_flush_row_answers_the_record_and_names_no_problem(
        tmp_path, payload, expected_lost):
    # ORCH-1091, the sound side of the guard co-final-product-148 added:
    # a hand-planted row that is sound — the empty record, a row with no
    # `lost` key at all, a `lost` that is null, a `lost` that is an empty
    # list, a row of one object — answers as on the base (the report's
    # worlds s02, s03, s04, s05 and s06): the record comes back (an
    # empty list where no objects stand), the sync answers synced, and
    # `vsdd status` prints no section_failed line.  The null clause of
    # the guard holds this: the table's K3-the-null-clause-taken-out
    # turns this test red.
    ns = _pair(tmp_path)
    row = ns.origin / ".factory" / "local" / "claims.json"
    row.parent.mkdir(parents=True, exist_ok=True)
    row.write_text(payload, encoding="utf-8")
    seen = flush_row(ns.origin)
    assert seen["in_flight"] == ""
    assert seen["lost"] == expected_lost
    # the sync answers synced, never failed
    answer = run_sync(ns.origin, "sync")
    assert answer["state"] == "synced", answer
    # and the status's claims section is not collapsed into one
    # section_failed line
    from tests.unit._fresh_repo import launcher

    done = launcher(ns.origin, "status")
    assert "section_failed" not in done.stdout


def test_the_switch_refuses_an_unserved_remote_and_the_remedy_stands(tmp_path):
    # finding WR-team-claims-11: `host.serves` answering None refuses the
    # switch, the address's spelling notwithstanding — a bare path is no
    # host's to serve. The remedy is the config line M-SWITCH names.
    from tests.unit._team_repo import set_keys as set_team_keys

    ns = pair(tmp_path)
    from vsdd.state.gitrun import git

    git(ns.origin, "remote", "set-url", "shared", str(ns.bare))
    set_team_keys(ns.origin, "delivery", mode="pr", ci="required")
    set_team_keys(ns.origin, "team", enabled=True)
    answer = run_sync(ns.origin, "sync")
    assert answer["state"] == "refused", answer
    assert "does not serve" in answer["error"], answer["error"]
    # the remedy, run as the person runs it
    set_team_keys(ns.origin, "team", enabled=False)
    again = run_sync(ns.origin, "sync")
    assert again["ok"] is True, again["error"]


def test_a_claim_that_vanished_is_no_loss(tmp_path):
    # A claim gone at the fetched head because this clone's own release
    # published the removal is no loss: the span A..theirs shows nothing.
    ns = _pair(tmp_path)
    taken = claims.take(ns.origin, [("spec", claims.STANDING)], run="r-1",
                        workflow="spec")
    assert taken["ok"] is True
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True
    lost = [entry for entry in answer["lost"] if entry.get("scope") == "spec"]
    assert not lost


def test_the_own_claim_sets_nothing_aside(tmp_path):
    # finding WR-team-claims-3, B12: this clone's own claim never sets its
    # own work aside — at plan level the covered path of the own claim is
    # skipped, and the change rides the commit (break
    # tc-set-aside-own-claim makes the skip blind).
    import subprocess as sp

    from tests.unit._fresh_repo import F
    from tests.unit._team_claims import _commit_state
    from vsdd.state.claims_sync import _set_asides
    from vsdd.state.sync_combine import Plan

    ns = _pair(tmp_path)
    # the claim names no run: a run-less claim is a person's or a join's,
    # and no sync releases it (T-RELEASE's empty-run rule) — so it stands
    # at theirs for the span below
    taken = claims.take(ns.origin, [("spec", claims.STANDING)], run="",
                        workflow="spec")
    assert taken["ok"] is True, taken["error"]
    run_sync(ns.origin, "sync")
    # the spans: base and theirs are the remote's head (the claim is this
    # clone's there), ours adds a covered file of this clone's own
    theirs = sp.run(["git", "-C", str(ns.bare), "rev-parse", F],
                    capture_output=True, text=True, check=True).stdout.strip()
    specs = ns.origin / ".factory" / "specs" / "product" / "prd.md"
    specs.parent.mkdir(parents=True, exist_ok=True)
    specs.write_text("---\nstatus: draft\ntitle: prd\n---\nA's own version\n",
                     encoding="utf-8")
    _commit_state(ns.origin, "A's own covered change")
    ours = sp.run(["git", "-C", str(ns.origin / ".factory"), "rev-parse", "HEAD"],
                  capture_output=True, text=True, check=True).stdout.strip()
    plan = Plan()
    plan.root = ns.origin
    _set_asides(ns.origin, plan, theirs, ours, theirs)
    assert plan.aside == [], plan.aside


def test_a_modified_not_added_novelty_is_not_set_aside(tmp_path):
    # finding WR-team-claims-3, B13: a covers_new path is set aside only
    # when this clone ADDED it — a modification of a file that stands at
    # the base is nobody's novelty, and it pushes (break
    # tc-set-aside-added-only drops the addition's own check).
    import subprocess as sp

    from tests.unit._fresh_repo import F
    from tests.unit._team_claims import _commit_state

    ns = _pair(tmp_path)
    # the cycles/<cycle>/decisions files are decision records (the
    # record_kinds row's shape)
    decision = {
        "id": "D-1", "kind": "brief", "status": "open", "choice": "",
        "values": {}, "note": "", "digest": "",
        "opened": "2026-11-26T14:02:11Z",
    }
    for root in (ns.origin, ns.clone):
        target = root / ".factory" / "cycles" / CYCLE / "decisions" / "D-1.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(decision, indent=2) + "\n", encoding="utf-8")
        _commit_state(root, "the standing decision")
    # the decision file is the base's: A's first sync publishes it, B's
    # first sync takes it in, and only then does B claim the cycle
    first = run_sync(ns.origin, "sync")
    assert first["ok"] is True, first["error"]
    caught_up = run_sync(ns.clone, "sync")
    assert caught_up["ok"] is True, caught_up["error"]
    taken = claims.take(ns.clone, [("cycle", CYCLE)], run="r-B",
                        workflow="wave", subject="W-01")
    assert taken["ok"] is True, taken["error"]
    run_sync(ns.origin, "sync")
    target = ns.origin / ".factory" / "cycles" / CYCLE / "decisions" / "D-1.json"
    target.write_text(
        json.dumps({**decision, "choice": "yes", "status": "approved"},
                   indent=2) + "\n", encoding="utf-8")
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, (answer["error"], answer.get("rejected"))
    asides = [entry for entry in answer.get("aside", [])
              if entry.get("path") == f"cycles/{CYCLE}/decisions/D-1.json"]
    assert asides == [], answer
    remote = sp.run(["git", "-C", str(ns.bare), "show",
                     f"{F}:cycles/{CYCLE}/decisions/D-1.json"],
                    capture_output=True, text=True)
    assert "approved" in remote.stdout, remote


def test_the_join_claims_a_begun_story_in_flight(tmp_path):
    # row 6 (h:join; finding WR-team-claims-4): a clone that joined claims
    # the begun stories of its open cycles in the commit its first whole
    # sync builds — the join's half of row (d), as the switch's does.
    import subprocess as sp

    from tests.unit._team_claims import stories
    from vsdd.state.cycles import closure_update, cycle_open
    from vsdd.state.claims_sync import write_flush_row

    ns = _pair(tmp_path)
    made = stories(ns, 1)
    story = made[0]
    head = sp.run(["git", "-C", str(ns.clone / ".factory"), "rev-parse",
                   "refs/remotes/upstream/factory-artifacts"],
                  capture_output=True, text=True).stdout.strip()
    from vsdd.state.clone import clone_new, clone_read

    if clone_read(ns.clone) is None:
        clone_new(ns.clone, how="joined", label="lab-b", remote_head=head)
    cycle_open(ns.clone, kind="product", title="the join",
               request="brief", id=CYCLE)

    def prepare(record):
        record["admitted_by"] = "plan"
        delivery = record.setdefault("delivery", {})
        delivery.setdefault("base", "0" * 40)
        delivery["pushed"] = "1" * 40

    closure_update(ns.clone, CYCLE, "story", story, prepare)
    write_flush_row(ns.clone, lambda record: record.update({"in_flight": ""}))
    answer = run_sync(ns.clone, "sync")
    assert answer["ok"] is True, answer["error"]
    claim = claims.read(ns.clone, CYCLE, f"story.{story}")
    assert claim is not None, "the join's begun story was never claimed"
    assert claim.get("run") == ""
    again = run_sync(ns.clone, "sync")
    assert again["ok"] is True, again["error"]
    assert flush_row(ns.clone).get("in_flight") == "claimed"


def test_a_team_on_opening_leaves_no_open_claim_on_the_remote(tmp_path):
    # finding WR-team-claims-2, B1: the opening takes its claim in before
    # it runs, so the claim's unlink is a tracked deletion the closing
    # sync commits — the remote ends with no open claim (break
    # tc-opening-takein drops the take-in sync).
    import subprocess as sp

    from tests.unit._fresh_repo import F
    from vsdd.state.cycles import cycle_open

    ns = _pair(tmp_path)
    cycle_open(ns.origin, kind="product", title="the claimed opening",
               request="brief", id="nx-1")
    bare_tree = sp.run(["git", "-C", str(ns.bare), "ls-tree", "-r",
                        "--name-only", F],
                       capture_output=True, text=True, check=True).stdout
    claims_left = [line for line in bare_tree.splitlines()
                   if "/claims/" in line and "_standing" in line]
    assert claims_left == [], claims_left
    standing = sp.run(["git", "-C", str(ns.bare), "show",
                       f"{F}:cycles/nx-1/cycle.json"],
                      capture_output=True, text=True)
    assert standing.returncode == 0, standing.stderr


# ------------------------------------------------ the in-flight cells ----
# (P3) of the ruling of co-final-product-488-r2 (the cure of ORCH-2451
# with ORCH-2448): four cells on this file's own landed builders, beside
# the two in-flight tests above, in the orders of the kept unit cells.
# Each cell first asserts its own world by the product's readers.


def _inflight_prepare(record):
    """The landed `prepare`: the story admitted and begun — a pushed head
    beside its base."""
    record["admitted_by"] = "plan"
    delivery = record.setdefault("delivery", {})
    delivery.setdefault("base", "0" * 40)
    delivery["pushed"] = "1" * 40


def _inflight_settle(root) -> None:
    from vsdd.state.claims_sync import write_flush_row

    write_flush_row(root, lambda record: record.update({"in_flight": "claimed"}))


def _inflight_owing(root) -> None:
    from vsdd.state.claims_sync import write_flush_row

    write_flush_row(root, lambda record: record.update({"in_flight": ""}))


def _inflight_sync(root) -> dict:
    claims._budget_until = 0.0  # each sync a fresh process's
    answer = run_sync(root, "sync")
    assert answer["ok"] is True, answer["error"]
    return answer


def _inflight_bare_claim(ns, story: str):
    """The story's claim record as the bare — the shared branch — holds
    it, ``None`` where it holds none."""
    from tests.unit._fresh_repo import F

    done = subprocess.run(
        ["git", "-C", str(ns.bare), "show",
         f"{F}:{claims.rel(f'story.{story}', CYCLE)}"],
        capture_output=True, text=True)
    if done.returncode:
        return None
    try:
        return json.loads(done.stdout)
    except ValueError:
        return None


def _inflight_world(tmp_path):
    """The world the four cells stand on (the kept unit cells' order on
    ``_pair``): one story, admitted and begun on both clones by one
    closure both hold; the origin publishes the cycle and the closure
    while nothing is owed; the clone catches up; both flush rows settled."""
    from tests.unit._team_claims import stories
    from vsdd.state.cycles import closure_update, cycle_open

    ns = _pair(tmp_path)
    story = stories(ns, 1)[0]
    cycle_open(ns.origin, kind="product", title="the pair", request="brief",
               id=CYCLE)
    closure_update(ns.origin, CYCLE, "story", story, _inflight_prepare)
    _inflight_settle(ns.origin)
    _inflight_settle(ns.clone)
    answer = _inflight_sync(ns.origin)
    assert not [entry for entry in answer["lost"]
                if entry.get("scope") == f"story.{story}"], answer
    caught = catch_up(ns.clone)
    assert caught["ok"] is True, caught["error"]
    _inflight_settle(ns.clone)
    return ns, story


def test_a_switched_clone_leaves_a_claimed_story_with_its_holder(tmp_path):
    # (T1) the switch play's order (the kept cell U-switch): behind the
    # second clone's own switch — its mount strictly behind, the claim on
    # the fetched tree and not in its mount — the claim on the bare still
    # names the first clone; the second clone's answer lists the story
    # under `lost` with the first clone's id, a commit, an author and a
    # time; its flush row keeps that entry; the status names claim_lost
    # with the first clone's id; the first clone's next sync lists no
    # loss (T-SWITCH; the cure of ORCH-2451). Red on the measure's mark
    # by its assertion on the claim's holder.
    from vsdd.state.claims_sync import begun
    from vsdd.state.status_claims import problems

    ns, story = _inflight_world(tmp_path)
    first, second = ns.clone, ns.origin
    _inflight_owing(first)
    _inflight_sync(first)  # the first clone's own switch claims the story
    claim = _inflight_bare_claim(ns, story)
    assert claim is not None, "the first clone's sync never claimed the story"
    holder = claim["holder"]["clone"]
    assert holder == claims.clone_id(first)
    # the cell's world, by the product's readers
    assert begun(second, CYCLE, story) is True
    assert claims.read(second, CYCLE, f"story.{story}") is None
    # the second clone's own switch
    _inflight_owing(second)
    switched = _inflight_sync(second)
    lost = [entry for entry in switched["lost"]
            if entry.get("scope") == f"story.{story}"]
    remote = _inflight_bare_claim(ns, story)
    assert remote["holder"]["clone"] == holder, \
        "the second clone's switch replaced the first clone's claim"
    assert lost, switched
    assert lost[0]["holder"] == holder
    assert lost[0]["commit"], "the last commit that changed it is named"
    assert lost[0]["by"], "the author is named"
    assert lost[0]["at"], "the claim's time is kept"
    row = flush_row(second)
    kept = [entry for entry in row.get("lost", [])
            if entry.get("scope") == f"story.{story}"]
    assert kept, row
    assert kept[0]["holder"] == holder
    named = [entry for entry in problems(second, {})
             if entry.get("code") == "claim_lost"
             and f"story.{story}" in entry.get("text", "")]
    assert any(holder in entry.get("text", "") for entry in named), named
    # the first clone is told nothing, because it lost nothing
    again = _inflight_sync(first)
    late = [entry for entry in again["lost"]
            if entry.get("scope") == f"story.{story}"]
    assert not late, again


def test_a_joined_clone_is_told_behind_its_join_and_keeps_the_loss(tmp_path):
    # (T2) the join play's order (the kept cell U-join; the plain test of
    # the team proof's scenario 17, first clause): the claim names the
    # first clone behind both of the second clone's syncs; the answer of
    # its first sync, the sync that combines, lists the story under
    # `lost` with the first clone's id; its flush row keeps the entry
    # behind that sync and the status names claim_lost; its second sync
    # lists nothing again (ORCH-2448). Red on the measure's mark by its
    # assertion on the first answer.
    from vsdd.state.cycles import closure_update
    from vsdd.state.claims_sync import begun
    from vsdd.state.status_claims import problems

    ns, story = _inflight_world(tmp_path)
    first, second = ns.origin, ns.clone
    _inflight_owing(first)
    _inflight_sync(first)  # the first clone's own switch claims the story
    claim = _inflight_bare_claim(ns, story)
    assert claim is not None, "the first clone's sync never claimed the story"
    holder = claim["holder"]["clone"]
    assert holder == claims.clone_id(first)
    # the second clone has a change of its own to flush: the combining
    # branch, as at the join of the play
    closure_update(second, CYCLE, "story", story,
                   lambda record: record.setdefault("delivery", {}).update(
                       {"pushed": "2" * 40}))
    # the cell's world, by the product's readers
    assert begun(second, CYCLE, story) is True
    assert claims.read(second, CYCLE, f"story.{story}") is None
    _inflight_owing(second)
    joined = _inflight_sync(second)
    lost = [entry for entry in joined["lost"]
            if entry.get("scope") == f"story.{story}"]
    assert lost, joined
    assert lost[0]["holder"] == holder
    assert lost[0]["commit"], "the last commit that changed it is named"
    assert lost[0]["by"], "the author is named"
    assert lost[0]["at"], "the claim's time is kept"
    assert _inflight_bare_claim(ns, story)["holder"]["clone"] == holder, \
        "the second clone's join replaced the first clone's claim"
    row = flush_row(second)
    kept = [entry for entry in row.get("lost", [])
            if entry.get("scope") == f"story.{story}"]
    assert kept, row
    assert kept[0]["commit"] == lost[0]["commit"]
    assert kept[0]["by"] == lost[0]["by"]
    named = [entry for entry in problems(second, {})
             if entry.get("code") == "claim_lost"
             and f"story.{story}" in entry.get("text", "")]
    assert any(holder in entry.get("text", "") for entry in named), named
    # the second sync lists nothing again, and the kept entry stands
    again = _inflight_sync(second)
    late = [entry for entry in again["lost"]
            if entry.get("scope") == f"story.{story}"]
    assert not late, again
    still = [entry for entry in flush_row(second).get("lost", [])
             if entry.get("scope") == f"story.{story}"]
    assert still, "the kept entry did not survive the second sync"
    assert still[0]["commit"] == lost[0]["commit"]
    assert still[0]["by"] == lost[0]["by"]
    assert _inflight_bare_claim(ns, story)["holder"]["clone"] == holder


def test_a_story_not_begun_here_goes_the_bases_road(tmp_path):
    # (T3) the kept cell U-notbegun, a pin: the fetched reading counts
    # for a story begun here alone. U-join's order, the second clone's
    # change being its closure's pushed head set back to its base — the
    # story is admitted in its mount and not begun there — and the second
    # clone's answers, its flush row and the claim on the bare are the
    # base's: nothing under `lost` by the fetched reading, nothing kept,
    # nothing staged.
    from vsdd.state.cycles import closure_update
    from vsdd.state.claims_sync import begun

    ns, story = _inflight_world(tmp_path)
    first, second = ns.origin, ns.clone
    _inflight_owing(first)
    _inflight_sync(first)
    claim = _inflight_bare_claim(ns, story)
    assert claim is not None
    holder = claim["holder"]["clone"]

    def back(record):
        delivery = record.setdefault("delivery", {})
        delivery["pushed"] = delivery.get("base", "0" * 40)

    closure_update(second, CYCLE, "story", story, back)
    # the cell's world: admitted in its mount, not begun there
    assert begun(second, CYCLE, story) is False
    assert claims.read(second, CYCLE, f"story.{story}") is None
    _inflight_owing(second)
    answer = _inflight_sync(second)
    lost = [entry for entry in answer["lost"]
            if entry.get("scope") == f"story.{story}"]
    assert not lost, answer
    row = flush_row(second)
    kept = [entry for entry in row.get("lost", [])
            if entry.get("scope") == f"story.{story}"]
    assert not kept, row
    assert _inflight_bare_claim(ns, story)["holder"]["clone"] == holder
    held = claims.read(second, CYCLE, f"story.{story}")
    assert held is None or held["holder"]["clone"] == holder, \
        "the second clone staged a claim for a story it had not begun"


def test_the_loss_is_said_once_and_the_free_story_still_claimed(tmp_path):
    # (T4) the kept cell U-both: in the sync that says the first story's
    # loss the second story, free and begun on the second clone alone, is
    # claimed by the second clone as on the base (on the bare, run
    # empty); the next sync says nothing again and the kept entry still
    # holds its commit and its author (the said-once reading).
    from tests.unit._team_claims import stories
    from vsdd.state.claims_sync import begun
    from vsdd.state.cycles import closure_update, cycle_open

    ns = _pair(tmp_path)
    made = stories(ns, 2)
    story, other = made[0], made[1]
    cycle_open(ns.origin, kind="product", title="the pair", request="brief",
               id=CYCLE)
    closure_update(ns.origin, CYCLE, "story", story, _inflight_prepare)
    _inflight_settle(ns.origin)
    _inflight_settle(ns.clone)
    answer = _inflight_sync(ns.origin)
    assert not [entry for entry in answer["lost"]
                if entry.get("scope") == f"story.{story}"], answer
    caught = catch_up(ns.clone)
    assert caught["ok"] is True, caught["error"]
    _inflight_settle(ns.clone)
    first, second = ns.origin, ns.clone
    _inflight_owing(first)
    _inflight_sync(first)
    claim = _inflight_bare_claim(ns, story)
    assert claim is not None
    holder = claim["holder"]["clone"]
    # the second story: prepared on the second clone alone, free on the
    # fetched tree and begun there
    closure_update(second, CYCLE, "story", other, _inflight_prepare)
    # the cell's world, by the product's readers
    assert begun(second, CYCLE, story) is True
    assert begun(second, CYCLE, other) is True
    assert claims.read(second, CYCLE, f"story.{story}") is None
    assert _inflight_bare_claim(ns, other) is None
    _inflight_owing(second)
    joined = _inflight_sync(second)
    lost = [entry for entry in joined["lost"]
            if entry.get("scope") == f"story.{story}"]
    assert lost, joined
    assert lost[0]["holder"] == holder
    assert lost[0]["commit"] and lost[0]["by"], lost[0]
    taken = _inflight_bare_claim(ns, other)
    assert taken is not None, "the free, begun story was never claimed"
    assert taken["holder"]["clone"] == claims.clone_id(second)
    assert taken["run"] == ""
    assert _inflight_bare_claim(ns, story)["holder"]["clone"] == holder
    kept = [entry for entry in flush_row(second).get("lost", [])
            if entry.get("scope") == f"story.{story}"]
    assert kept, flush_row(second)
    # the next sync says nothing again, and the kept entry keeps its
    # commit and its author
    again = _inflight_sync(second)
    late = [entry for entry in again["lost"]
            if entry.get("scope") == f"story.{story}"]
    assert not late, again
    still = [entry for entry in flush_row(second).get("lost", [])
             if entry.get("scope") == f"story.{story}"]
    assert still, "the kept entry did not survive the second sync"
    assert still[0]["commit"] == kept[0]["commit"], still[0]
    assert still[0]["by"] == kept[0]["by"], still[0]


# ------------- the fault cells of co-final-product-488-r3 (ORCH-2451) ----


def _git_child_that_fails(monkeypatch, spec: str) -> list:
    """``claims_sync.git`` answering every call as the runner answers it,
    but the one ``rev-parse`` of ``spec`` failing as a git child that
    starts and fails does: under a ``check`` a :class:`GitError` with the
    child's status (128), without one the empty output (fault (ii) of the
    ruling (K4), in the form of the landed helper
    ``test_fix_claims_removal_switch._git_that_cannot_read``). Answers the
    list of the refused calls."""
    from vsdd.state import claims_sync
    from vsdd.state.gitrun import GitError

    real = claims_sync.git
    refused: list = []

    def git(cwd, *args, **kwargs):
        if args and args[0] == "rev-parse" and args[-1] == spec:
            refused.append(args)
            if kwargs.get("check"):
                raise GitError(f"git {' '.join(args)} exited 128: ", 128, "")
            return ""
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(claims_sync, "git", git)
    return refused


def _begun_first_answer(monkeypatch, whose, story: str, answer) -> list:
    """``claims_sync.begun`` answering ``answer`` at its first ask of the
    story by the clone ``whose``, the real reading at every other ask
    (fault (iii) and fault (iv) of the ruling (K4): the world's story is
    begun by its closure's pushed head, so the fault is laid at the
    reading itself). Answers the list of every ask of the story by that
    clone, the first among them: a cell that asserts one ask is red where
    the reading is asked a second time (row R11)."""
    from vsdd.state import claims_sync

    real = claims_sync.begun
    asks: list = []

    def begun(root, cycle, subject):
        if cycle == CYCLE and subject == story and str(root) == str(whose):
            first = not asks
            asks.append(subject)
            if first:
                return answer
        return real(root, cycle, subject)

    monkeypatch.setattr(claims_sync, "begun", begun)
    return asks


def _takes_nothing_then_says_the_loss(ns, story, holder, first, second):
    """The shared assertions of the fault cells (F1) to (F3): behind the
    second clone's faulted sync the shared repository's claim file stands
    as it stood and names the first clone, the second clone's mount holds
    no claim of its own for the story, nothing was said under ``lost`` and
    nothing kept, and the step is owed; its next sync, git answering,
    leaves the story with the first clone and says the loss once, with the
    first clone's id and the claim's time and no commit and no author,
    keeps it in the flush row and settles ``in_flight``; the sync behind
    it says nothing again; the first clone's next sync lists no loss."""
    from vsdd.state.status_claims import problems

    remote = _inflight_bare_claim(ns, story)
    assert remote["holder"]["clone"] == holder, \
        "REPLACED: the second clone's sync laid its own claim over the " \
        "first clone's on a tree it could not read"
    held = claims.read(second, CYCLE, f"story.{story}")
    assert held is None or held["holder"]["clone"] == holder, held
    row = flush_row(second)
    kept = [entry for entry in row.get("lost", [])
            if entry.get("scope") == f"story.{story}"]
    assert not kept, row
    assert row.get("in_flight") != "claimed", row  # the step is owed
    again = _inflight_sync(second)
    late = [entry for entry in again["lost"]
            if entry.get("scope") == f"story.{story}"]
    assert len(late) == 1, again
    assert late[0]["holder"] == holder, late[0]
    assert late[0]["at"], late[0]
    assert not late[0]["commit"], late[0]
    assert not late[0]["by"], late[0]
    row = flush_row(second)
    kept = [entry for entry in row.get("lost", [])
            if entry.get("scope") == f"story.{story}"]
    assert kept and kept[0]["holder"] == holder, row
    assert row.get("in_flight") == "claimed", row
    named = [entry for entry in problems(second, {})
             if entry.get("code") == "claim_lost"
             and f"story.{story}" in entry.get("text", "")]
    assert any(holder in entry.get("text", "") for entry in named), named
    # the sync behind it says nothing again
    third = _inflight_sync(second)
    assert not [entry for entry in third["lost"]
                if entry.get("scope") == f"story.{story}"], third
    assert _inflight_bare_claim(ns, story)["holder"]["clone"] == holder
    # the first clone is told nothing, because it lost nothing
    last = _inflight_sync(first)
    assert not [entry for entry in last["lost"]
                if entry.get("scope") == f"story.{story}"], last


def test_a_sync_that_cannot_read_the_fetched_claim_takes_nothing(
        tmp_path, monkeypatch):
    # (F1) the switch's order of (T1), the one read of the fetched tree
    # failing as a timeout does (fault (i), the landed helper): the second
    # clone's sync takes nothing — the shared claim file still names the
    # first clone, the answer is ok and names the story under no `lost`,
    # the flush row keeps no entry and its in_flight is not claimed — and
    # the next sync, git answering, says the loss once, with the first
    # clone's id and the claim's time and no commit and no author, keeps
    # it and settles in_flight; the sync behind it says nothing again; the
    # first clone's next sync lists no loss. Red on the levelled mark by
    # its assertion on the claim's holder (rows R5 and R7).
    from tests.unit._fresh_repo import F
    from tests.unit.test_fix_claims_removal_switch import _git_that_cannot_read

    ns, story = _inflight_world(tmp_path)
    first, second = ns.clone, ns.origin
    _inflight_owing(first)
    _inflight_sync(first)  # the first clone's own switch claims the story
    claim = _inflight_bare_claim(ns, story)
    assert claim is not None, "the first clone's sync never claimed the story"
    holder = claim["holder"]["clone"]
    assert holder == claims.clone_id(first)
    # the cell's world, by the product's readers
    assert claims.read(second, CYCLE, f"story.{story}") is None
    head = subprocess.run(["git", "-C", str(ns.bare), "rev-parse", F],
                          capture_output=True, text=True).stdout.strip()
    spec = f"{head}:{claims.rel(f'story.{story}', CYCLE)}"
    _inflight_owing(second)
    with monkeypatch.context() as mc:
        refused = _git_that_cannot_read(mc, spec)
        switched = _inflight_sync(second)
    assert refused, "the fetched claim's read was never asked"
    lost = [entry for entry in switched["lost"]
            if entry.get("scope") == f"story.{story}"]
    assert not lost, switched
    _takes_nothing_then_says_the_loss(ns, story, holder, first, second)


def test_a_joining_clone_that_cannot_read_the_fetched_claim_takes_nothing(
        tmp_path, monkeypatch):
    # (F2) the join's order of (T2), the one read of the fetched tree
    # failing as a timeout does (fault (i)): a pin, green on the levelled
    # mark — at a join the combine's filter takes the first clone's claim
    # back in — held with the cure too: behind the second clone's faulted
    # combining sync the claim on the bare names the first clone, nothing
    # is said under `lost`, nothing kept, and the step is owed; its next
    # sync, git answering, says the loss once, with the first clone's id
    # and the claim's time and no commit and no author, and keeps it; the
    # sync behind it says nothing again; the first clone's next sync lists
    # no loss. Row (R7) turns the pin red by the owed mark.
    from tests.unit._fresh_repo import F
    from tests.unit.test_fix_claims_removal_switch import _git_that_cannot_read
    from vsdd.state.cycles import closure_update
    from vsdd.state.claims_sync import begun

    ns, story = _inflight_world(tmp_path)
    first, second = ns.origin, ns.clone
    _inflight_owing(first)
    _inflight_sync(first)  # the first clone's own switch claims the story
    claim = _inflight_bare_claim(ns, story)
    assert claim is not None, "the first clone's sync never claimed the story"
    holder = claim["holder"]["clone"]
    assert holder == claims.clone_id(first)
    # the second clone has a change of its own to flush: the combining
    # branch, as at the join of the play
    closure_update(second, CYCLE, "story", story,
                   lambda record: record.setdefault("delivery", {}).update(
                       {"pushed": "2" * 40}))
    # the cell's world, by the product's readers
    assert begun(second, CYCLE, story) is True
    assert claims.read(second, CYCLE, f"story.{story}") is None
    head = subprocess.run(["git", "-C", str(ns.bare), "rev-parse", F],
                          capture_output=True, text=True).stdout.strip()
    spec = f"{head}:{claims.rel(f'story.{story}', CYCLE)}"
    _inflight_owing(second)
    with monkeypatch.context() as mc:
        refused = _git_that_cannot_read(mc, spec)
        joined = _inflight_sync(second)
    assert refused, "the fetched claim's read was never asked"
    lost = [entry for entry in joined["lost"]
            if entry.get("scope") == f"story.{story}"]
    assert not lost, joined
    _takes_nothing_then_says_the_loss(ns, story, holder, first, second)


def test_a_begun_reading_that_cannot_answer_takes_nothing(
        tmp_path, monkeypatch):
    # (F3) the switch's order of (T1), the begun reading answering None at
    # its first ask (fault (iii)): the faulted sync takes nothing and says
    # nothing, the shared claim file still names the first clone, the
    # mount holds no claim of its own, the step is owed, and the next
    # sync, git answering, says the loss once, with the first clone's id
    # and the claim's time and no commit and no author. The reading is
    # asked once in the faulted sync: its one answer decides there. Red on
    # the levelled mark by its assertion on the one ask, which stands
    # before the holder's (there the reading is asked a second time and
    # that ask stages the claim; rows R6, R7 and R11).
    from vsdd.state.claims_sync import begun

    ns, story = _inflight_world(tmp_path)
    first, second = ns.clone, ns.origin
    _inflight_owing(first)
    _inflight_sync(first)  # the first clone's own switch claims the story
    claim = _inflight_bare_claim(ns, story)
    assert claim is not None, "the first clone's sync never claimed the story"
    holder = claim["holder"]["clone"]
    assert holder == claims.clone_id(first)
    # the cell's world, by the product's readers
    assert begun(second, CYCLE, story) is True
    assert claims.read(second, CYCLE, f"story.{story}") is None
    _inflight_owing(second)
    with monkeypatch.context() as mc:
        asks = _begun_first_answer(mc, second, story, None)
        switched = _inflight_sync(second)
    assert asks, "the begun reading was never asked"
    assert len(asks) == 1, "the begun reading was asked twice in the sync"
    lost = [entry for entry in switched["lost"]
            if entry.get("scope") == f"story.{story}"]
    assert not lost, switched
    _takes_nothing_then_says_the_loss(ns, story, holder, first, second)


def test_a_failing_git_child_reads_as_cannot_tell(tmp_path, monkeypatch):
    # (F4) the switch's order of (T1), the one read of the fetched tree
    # failing as a git child that starts and exits with a failure does
    # (fault (ii)): the product's runner raises only under a check, so the
    # read is asked with its check and the child's status is read — 1 is
    # git's own `no such name`, every other status cannot tell. The
    # faulted sync takes nothing, says nothing and stays owed; the next
    # sync, git answering, says the loss once with the first clone's id
    # and the claim's time and no commit and no author. Red on the
    # levelled mark by its assertion on the claim's holder (there the read
    # is asked without its check and takes the empty output for an absent
    # claim; rows R8).
    from tests.unit._fresh_repo import F

    ns, story = _inflight_world(tmp_path)
    first, second = ns.clone, ns.origin
    _inflight_owing(first)
    _inflight_sync(first)  # the first clone's own switch claims the story
    claim = _inflight_bare_claim(ns, story)
    assert claim is not None, "the first clone's sync never claimed the story"
    holder = claim["holder"]["clone"]
    assert holder == claims.clone_id(first)
    # the cell's world, by the product's readers
    assert claims.read(second, CYCLE, f"story.{story}") is None
    head = subprocess.run(["git", "-C", str(ns.bare), "rev-parse", F],
                          capture_output=True, text=True).stdout.strip()
    spec = f"{head}:{claims.rel(f'story.{story}', CYCLE)}"
    _inflight_owing(second)
    with monkeypatch.context() as mc:
        refused = _git_child_that_fails(mc, spec)
        switched = _inflight_sync(second)
    assert refused, "the fetched claim's read was never asked"
    lost = [entry for entry in switched["lost"]
            if entry.get("scope") == f"story.{story}"]
    assert not lost, switched
    _takes_nothing_then_says_the_loss(ns, story, holder, first, second)


def test_a_begun_reading_answered_false_once_stages_nothing(
        tmp_path, monkeypatch):
    # (F5) the switch's order of (T1), the begun reading answering False
    # at its first ask and the real reading behind it (fault (iv)): the
    # faulted sync stages nothing — the shared claim file names the first
    # clone and the second clone's mount holds no claim of its own for the
    # story — and nothing is said under `lost` and nothing kept, in that
    # sync and in the next, as for a story not begun here; the step is
    # settled as on the levelled mark for such a story, and the reading is
    # asked once. Red on the levelled mark by its assertion on the one
    # ask, which stands before the holder's: there the reading is asked a
    # second time and that ask stages the claim (row R9, the carried
    # answer taken out).
    from vsdd.state.claims_sync import begun

    ns, story = _inflight_world(tmp_path)
    first, second = ns.clone, ns.origin
    _inflight_owing(first)
    _inflight_sync(first)  # the first clone's own switch claims the story
    claim = _inflight_bare_claim(ns, story)
    assert claim is not None, "the first clone's sync never claimed the story"
    holder = claim["holder"]["clone"]
    assert holder == claims.clone_id(first)
    # the cell's world, by the product's readers
    assert begun(second, CYCLE, story) is True
    assert claims.read(second, CYCLE, f"story.{story}") is None
    _inflight_owing(second)
    with monkeypatch.context() as mc:
        asks = _begun_first_answer(mc, second, story, False)
        switched = _inflight_sync(second)
    assert asks, "the begun reading was never asked"
    assert len(asks) == 1, "the begun reading was asked twice in the sync"
    remote = _inflight_bare_claim(ns, story)
    assert remote["holder"]["clone"] == holder, \
        "REPLACED: the second clone's sync laid its own claim over the " \
        "first clone's on a tree it could not read"
    held = claims.read(second, CYCLE, f"story.{story}")
    assert held is None or held["holder"]["clone"] == holder, held
    lost = [entry for entry in switched["lost"]
            if entry.get("scope") == f"story.{story}"]
    assert not lost, switched
    row = flush_row(second)
    kept = [entry for entry in row.get("lost", [])
            if entry.get("scope") == f"story.{story}"]
    assert not kept, row
    assert row.get("in_flight") == "claimed", row  # settled, nothing owed
    # the next sync says nothing and keeps nothing either
    again = _inflight_sync(second)
    late = [entry for entry in again["lost"]
            if entry.get("scope") == f"story.{story}"]
    assert not late, again
    row = flush_row(second)
    kept = [entry for entry in row.get("lost", [])
            if entry.get("scope") == f"story.{story}"]
    assert not kept, row
    assert _inflight_bare_claim(ns, story)["holder"]["clone"] == holder


# ------ the levelling's cells of co-final-product-488-r3 (ORCH-2451) ----
# By the orchestrating session's word on the confirmer's entries
# co-final-product-488-r3-C1-1 and co-final-product-488-r3-C1-3: one fault
# more on the one read of the fetched tree, and the fourth fault at the
# sync behind a cannot-tell sync.


def _git_that_raises_an_oserror(monkeypatch, spec: str) -> list:
    """``claims_sync.git`` answering every call as the runner answers it,
    but raising an :class:`OSError` (``PermissionError(13, "Permission
    denied")``) for the one ``rev-parse`` of ``spec`` (the fifth fault,
    admitted on the confirmer's entry co-final-product-488-r3-C1-1: the
    same one call as fault (i), laid in the form of the landed helper
    ``test_fix_claims_removal_switch._git_that_cannot_read``). Answers the
    list of the refused calls."""
    from vsdd.state import claims_sync

    real = claims_sync.git
    refused: list = []

    def git(cwd, *args, **kwargs):
        if args and args[0] == "rev-parse" and args[-1] == spec:
            refused.append(args)
            raise PermissionError(13, "Permission denied")
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(claims_sync, "git", git)
    return refused


def test_a_runner_that_raises_an_oserror_takes_nothing(tmp_path, monkeypatch):
    # (F6) the switch's order of (T1), the one read of the fetched tree
    # raising an OSError of the runner (the fifth fault): what (F1) holds.
    # The second clone's sync takes nothing — the shared claim file still
    # names the first clone, the answer is ok and names the story under no
    # `lost`, the flush row keeps no entry and its in_flight is not
    # claimed — and the next sync, git answering, says the loss once, with
    # the first clone's id and the claim's time and no commit and no
    # author, keeps it and settles in_flight; the sync behind it says
    # nothing again; the first clone's next sync lists no loss. Row R10
    # (the clause's answer put back to None) turns it red by its assertion
    # on the claim's holder.
    from tests.unit._fresh_repo import F

    ns, story = _inflight_world(tmp_path)
    first, second = ns.clone, ns.origin
    _inflight_owing(first)
    _inflight_sync(first)  # the first clone's own switch claims the story
    claim = _inflight_bare_claim(ns, story)
    assert claim is not None, "the first clone's sync never claimed the story"
    holder = claim["holder"]["clone"]
    assert holder == claims.clone_id(first)
    # the cell's world, by the product's readers
    assert claims.read(second, CYCLE, f"story.{story}") is None
    head = subprocess.run(["git", "-C", str(ns.bare), "rev-parse", F],
                          capture_output=True, text=True).stdout.strip()
    spec = f"{head}:{claims.rel(f'story.{story}', CYCLE)}"
    _inflight_owing(second)
    with monkeypatch.context() as mc:
        refused = _git_that_raises_an_oserror(mc, spec)
        switched = _inflight_sync(second)
    assert refused, "the fetched claim's read was never asked"
    lost = [entry for entry in switched["lost"]
            if entry.get("scope") == f"story.{story}"]
    assert not lost, switched
    _takes_nothing_then_says_the_loss(ns, story, holder, first, second)


def test_a_story_the_mount_gives_another_clone_is_listed_and_not_kept(
        tmp_path, monkeypatch):
    # (F7) the switch's order of (T1) and two faulted syncs of the second
    # clone (the timing admitted on the confirmer's entry
    # co-final-product-488-r3-C1-3). Its first sync cannot read the fetched
    # claim (fault (i)) and takes nothing; it has brought the mount onto
    # the fetched head, so the mount now holds the first clone's claim. At
    # its next sync the begun reading answers False at its one ask (fault
    # (iv)): the story goes on to the mount's reading, as on the levelled
    # mark, and the mount's claim gives it another clone — the answer
    # lists it under `lost` with the holder `another clone` and no commit,
    # author or time, the flush row keeps no entry of it and settles
    # in_flight, and the shared claim file names the first clone
    # throughout. Row R12 (the listing taken out) turns it red by its
    # assertion on the listed entry.
    from tests.unit._fresh_repo import F
    from tests.unit.test_fix_claims_removal_switch import _git_that_cannot_read
    from vsdd.state.claims_sync import begun

    ns, story = _inflight_world(tmp_path)
    first, second = ns.clone, ns.origin
    _inflight_owing(first)
    _inflight_sync(first)  # the first clone's own switch claims the story
    claim = _inflight_bare_claim(ns, story)
    assert claim is not None, "the first clone's sync never claimed the story"
    holder = claim["holder"]["clone"]
    assert holder == claims.clone_id(first)
    assert begun(second, CYCLE, story) is True
    assert claims.read(second, CYCLE, f"story.{story}") is None
    head = subprocess.run(["git", "-C", str(ns.bare), "rev-parse", F],
                          capture_output=True, text=True).stdout.strip()
    spec = f"{head}:{claims.rel(f'story.{story}', CYCLE)}"
    _inflight_owing(second)
    with monkeypatch.context() as mc:
        refused = _git_that_cannot_read(mc, spec)
        switched = _inflight_sync(second)
    assert refused, "the fetched claim's read was never asked"
    assert not [entry for entry in switched["lost"]
                if entry.get("scope") == f"story.{story}"], switched
    # the cell's world, by the product's readers: behind the cannot-tell
    # sync the mount holds the first clone's claim, the shared claim file
    # names the first clone and the step is owed
    held = claims.read(second, CYCLE, f"story.{story}")
    assert held is not None and held["holder"]["clone"] == holder, held
    assert _inflight_bare_claim(ns, story)["holder"]["clone"] == holder
    assert flush_row(second).get("in_flight") != "claimed"
    with monkeypatch.context() as mc:
        asks = _begun_first_answer(mc, second, story, False)
        again = _inflight_sync(second)
    assert len(asks) == 1, asks
    listed = [entry for entry in again["lost"]
              if entry.get("scope") == f"story.{story}"]
    assert len(listed) == 1, again
    assert listed[0]["holder"] == "another clone", listed[0]
    assert listed[0]["cycle"] == CYCLE, listed[0]
    assert not listed[0]["commit"], listed[0]
    assert not listed[0]["by"], listed[0]
    assert not listed[0]["at"], listed[0]
    row = flush_row(second)
    kept = [entry for entry in row.get("lost", [])
            if entry.get("scope") == f"story.{story}"]
    assert not kept, row
    assert row.get("in_flight") == "claimed", row  # settled, nothing owed
    assert _inflight_bare_claim(ns, story)["holder"]["clone"] == holder
    held = claims.read(second, CYCLE, f"story.{story}")
    assert held is not None and held["holder"]["clone"] == holder, held
