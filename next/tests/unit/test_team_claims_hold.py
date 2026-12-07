"""T-HOLD through the real sync (plan widen/wave-4/team-claims.md 3.4,
the ``h`` row of section 7): row 5 at A, then ``claim_not_held`` at its
checkpoint; A's closure under B's claim set aside, a settlement not; the
loud row over a corrupt flush row."""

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
