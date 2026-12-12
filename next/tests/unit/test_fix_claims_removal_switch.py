"""The round fix-claims-removal-switch (2026-12-06): two entries of the team's
sync, both in ``state/claims_sync.py``, each played through two real clones
of one bare repository (or one clone and its bare remote), the real
``claims.take`` / ``claims.takeover`` and the real sync; where a person's or
a clerk's answer is read, through the shipped launcher.

ORCH-776, ``_set_asides``: a removal this clone made of a path a scope
covers (``covers_paths``) while the claim at the fetched head names ANOTHER
clone is set aside ``claim_held_elsewhere`` exactly as a modification is —
the removal is not published, the remote's version stands in the combined
tree and is restored in this clone's mount, and the clone record lists the
entry (rewrite/spec/tables/work-claim-checks.toml, [T-HOLD]: a removal is a
change). One rule for the story's, the cycle's and the spec's claim. A
removal of a ``covers_new`` path stays the combine's; this clone's own claim
never sets its own removal aside; a removal under no claim publishes; a path
both sides removed stands removed, as the combine's both-sides rule has it.
The second pass (finding fix-claims-removal-switch-C1-2): that check reads
the fetched head alone, and a git that cannot answer it withholds the
removal. The question is asked with its check and its status read, as
``_fetched_loss`` asks its read (ORCH-2482): only git's exit 1 is git's own
answer that the fetched tree lacks the path — every other failure of the
read, a failed child included, withholds the removal as a timeout does.

The narrow second pass of the unit (ORCH-2517, ORCH-2518, ORCH-2519), one
uniform rule over the three reads of git the removal guard rests on: where
git fails instead of answering — the restore's read of the fetched blob
(``_restore_their_versions``, on the road where only this clone moved), the
guard's own read of the claim and the read of what changed between the base
and this clone's head (both in ``_set_asides``) — the failure rises, the
sync answers ``failed``, and nothing is merged, set aside or pushed by that
sync; the person runs the sync again, and once git answers the removal is
held back. In the guard alone the read of the claim stands first, as on the
base: only where the read gives nothing is the checked question asked, git's
own exit 1 is no claim, and a claim that stands on the fetched head and yet
reads not, or answers no record, raises. No answer moves where git answers.

Measured on the base this round is cut from (925ac88a, 2026-12-06, the
fork's probes through the queue): the old holder's removal of a held
story's unit published (``aside: []``, the remote answers exit 128 for the
unit); in the probe tables of 684 and 798 cells no removal was set aside.

ORCH-713, ``switch_refusal``: T-SWITCH's first refusal — team use is not
turned on while ``state.push`` is false (the key read as the configuration
holds it: a boolean false; absent means true). Measured on the base: the
world W4 (a remote on a served address, delivery.mode pr, delivery.ci
required, ``vsdd config set state.push false``, ``vsdd config set
team.enabled true``, ``vsdd status --fix``) answered exit 0 and 'team_sync:
done the sync ended synced', and the remote's state branch held the new
commit with ``[state] push = false`` beside ``[team] enabled = true``.
"""

from __future__ import annotations

import json
import subprocess as sp
import sys
from pathlib import Path

import pytest

from tests.unit._fresh_repo import F, launcher
from tests.unit._repo import make_project, set_keys
from tests.unit._team_claims import CYCLE, _commit_state, catch_up, pair, person, stories
from tests.unit._team_repo import no_person_environment  # noqa: F401 - autouse
from tests.unit.test_team_claims_hold import _pair
from vsdd.state import claims
from vsdd.state.clone import clone_read
from vsdd.state.gitrun import GitError
from vsdd.state.sync import sync as run_sync


@pytest.fixture(autouse=True)
def _fresh_budget(monkeypatch):
    monkeypatch.setattr(claims, "_budget_until", 0.0)
    monkeypatch.delenv("VSDD_CALLER", raising=False)


# ------------------------------------------------------------- helpers ----


def _ready(tmp_path, *, how_many: int = 1):
    """The pair, stories, the cycle, and both clones synced (the landed
    shape of tests/unit/test_fix_claims_sync_holder.py)."""
    from vsdd.state.cycles import cycle_open

    ns = _pair(tmp_path)
    made = stories(ns, how_many)
    try:
        cycle_open(ns.origin, kind="product", title="the removal round",
                   request="brief", id=CYCLE)
    except Exception:
        pass  # the cycle may stand already
    first = run_sync(ns.origin, "sync")
    assert first["ok"] is True, first["error"]
    caught = catch_up(ns.clone)
    assert caught["ok"] is True, caught["error"]
    return ns, made


def _env(tmp_path) -> dict:
    """A scratch home for every launcher call; no bytecode under the tree."""
    home = Path(tmp_path) / "home"
    home.mkdir(exist_ok=True)
    return {"HOME": str(home), "PYTHONDONTWRITEBYTECODE": "1"}


def _remote_show(bare, path: str) -> sp.CompletedProcess:
    return sp.run(["git", "-C", str(bare), "show", f"{F}:{path}"],
                  capture_output=True, text=True)


def _remote_head(bare) -> str:
    return sp.run(["git", "-C", str(bare), "rev-parse", F],
                  capture_output=True, text=True).stdout.strip()


def _aside_for(answer, path: str) -> list:
    return [entry for entry in answer.get("aside", [])
            if isinstance(entry, dict) and entry.get("path") == path]


def _remove_by_hand(root, *rels: str) -> None:
    """A removal committed in the mount by hand, as the finding's play
    made it (no command of the product removes such a path)."""
    for rel in rels:
        (Path(root) / ".factory" / rel).unlink()
    _commit_state(root, "a removal made by hand")


def _mount_status(root) -> str:
    return sp.run(["git", "-C", str(Path(root) / ".factory"), "status", "--porcelain"],
                  capture_output=True, text=True).stdout


def _head_holds(root, path: str) -> bool:
    done = sp.run(["git", "-C", str(Path(root) / ".factory"), "cat-file", "-e",
                   f"HEAD:{path}"], capture_output=True)
    return done.returncode == 0


def _probe_of(text: str):
    try:
        return json.loads(text).get("probe")
    except (ValueError, AttributeError):
        return None


def _write_unit(root, story: str, probe: str) -> None:
    from vsdd.state.cycles import closure_update

    closure_update(root, CYCLE, "story", story, lambda record: record.__setitem__("probe", probe))


def _a_held_then_b_took_over(tmp_path, *, how_many: int = 1):
    """A held the story and published its unit; B took the claim over
    ([T-TAKEOVER]); A has not fetched since."""
    ns, made = _ready(tmp_path, how_many=how_many)
    story = made[0]
    taken = claims.take(ns.origin, [(f"story.{story}", CYCLE)], run="r-A",
                        workflow="story", subject=story)
    assert taken["ok"] is True, taken["error"]
    _write_unit(ns.origin, story, "A first")
    first = run_sync(ns.origin, "sync")
    assert first["ok"] is True, (first.get("error"), first.get("rejected"))
    unit = f"cycles/{CYCLE}/units/story.{story}.json"
    assert _remote_show(ns.bare, unit).returncode == 0, "the unit was published"
    caught = catch_up(ns.clone)
    assert caught["ok"] is True, caught["error"]
    claims._budget_until = 0.0  # a person's command on B: a fresh process
    over = claims.takeover(ns.clone, f"story.{story}", CYCLE, note="the take-over")
    assert over["ok"] is True, over["error"]
    return ns, made, unit


def _assert_set_aside_and_standing(ns, answer, path: str, holder: str) -> None:
    """The removal set aside under ``holder``'s claim: the entry listed,
    the remote's version standing, A's mount holding it again, clean."""
    entries = _aside_for(answer, path)
    assert len(entries) == 1, answer.get("aside")
    assert entries[0]["reason"] == "claim_held_elsewhere", entries[0]
    assert entries[0]["theirs_by"] == holder, entries[0]
    # A removal's entry says it is one (fix-claims-removal-switch-C1-1):
    # the kept copy of a removal holds no bytes, so the entry carries the
    # key beside path, reason, who, theirs_by, kept and at.
    assert entries[0].get("removed") is True, entries[0]
    assert _remote_show(ns.bare, path).returncode == 0, "the remote lost the file"
    assert (ns.origin / ".factory" / path).is_file(), "A's mount did not get the file back"
    assert _head_holds(ns.origin, path), "A's head does not hold the file"
    assert _mount_status(ns.origin) == "", _mount_status(ns.origin)
    record = clone_read(ns.origin) or {}
    listed = [entry for entry in record.get("aside") or [] if entry.get("path") == path]
    assert len(listed) == 1, record.get("aside")
    assert listed[0]["reason"] == "claim_held_elsewhere", listed[0]
    assert listed[0].get("removed") is True, listed[0]


# ------------------------------------------- ORCH-776: the removal's rule ----


def test_r_the_old_holders_removal_of_a_held_storys_unit_is_set_aside(tmp_path):
    """(1) The play R: B took A's story over; A removes the story's unit by a
    commit in its mount and syncs through the shipped launcher. The sync
    answers ok and synced, the entry is listed ``claim_held_elsewhere``
    naming B, the remote still holds the unit as A published it, A's mount
    holds it again and is clean, and ``vsdd status --json`` names
    ``sync_aside``. A second sync pushes nothing and sets nothing aside
    again. Red on the base: the removal published (exit 128 on the remote)."""
    ns, _made, unit = _a_held_then_b_took_over(tmp_path)
    b_clone = claims.clone_id(ns.clone)
    _remove_by_hand(ns.origin, unit)
    env = _env(tmp_path)
    done = launcher(ns.origin, "sync", "--json", env=env)
    answer = json.loads(done.stdout)
    assert done.returncode == 0, (done.stdout[-600:], done.stderr[-600:])
    assert answer["ok"] is True and answer["state"] == "synced", answer
    _assert_set_aside_and_standing(ns, answer, unit, b_clone)
    on_remote = _remote_show(ns.bare, unit)
    assert _probe_of(on_remote.stdout) == "A first", on_remote.stdout[:200]
    mounted = (ns.origin / ".factory" / unit).read_text(encoding="utf-8")
    assert _probe_of(mounted) == "A first", mounted[:200]
    status = json.loads(launcher(ns.origin, "status", "--json", env=env).stdout)
    codes = [problem.get("code") for problem in status.get("problems") or []]
    assert "sync_aside" in codes, codes
    listed = [entry for entry in ((status.get("sync") or {}).get("aside") or [])
              if entry.get("path") == unit]
    assert listed and listed[0]["reason"] == "claim_held_elsewhere", status.get("sync")
    assert listed[0].get("removed") is True, listed[0]
    # a second sync: nothing pushed, nothing set aside again
    again_done = launcher(ns.origin, "sync", "--json", env=env)
    again = json.loads(again_done.stdout)
    assert again["ok"] is True, again
    assert again["pushed"] == 0, again
    assert _aside_for(again, unit) == [], again.get("aside")
    assert _remote_show(ns.bare, unit).returncode == 0, "the second sync removed the unit"
    record = clone_read(ns.origin) or {}
    assert len([entry for entry in record.get("aside") or []
                if entry.get("path") == unit]) == 1, record.get("aside")


def test_a_modifications_aside_entry_carries_no_removed_key(tmp_path):
    """A modification set aside ``claim_held_elsewhere`` is not a removal:
    its entry carries no ``removed`` (fix-claims-removal-switch-C1-1). The
    play is the modification one of
    tests/unit/test_team_claims_hold.py::test_a_covered_path_set_aside_and_
    a_settlement_not, whose entry is read here for the key."""
    ns = _pair(tmp_path)
    first = claims.take(ns.origin, [("cycle", CYCLE)], run="r-1",
                        workflow="wave", subject="W-01")
    assert first["ok"] is True, first["error"]
    catch_up(ns.clone)
    claims._budget_until = 0.0  # B is another process
    taken = claims.take(ns.clone, [("spec", claims.STANDING)], run="r-2",
                        workflow="spec")
    assert taken["ok"] is True, taken["error"]
    run_sync(ns.origin, "sync")
    # A modifies a covered file while B holds the claim: set aside, A's
    # version kept whole in the aside file, the remote's standing.
    prd = ns.origin / ".factory" / "specs" / "product" / "prd.md"
    prd.parent.mkdir(parents=True, exist_ok=True)
    prd.write_text("---\nstatus: draft\ntitle: prd\n---\nA's version\n",
                   encoding="utf-8")
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, answer["error"]
    asides = [entry for entry in answer.get("aside", [])
              if entry.get("path") == "specs/product/prd.md"]
    assert asides, answer
    assert asides[0]["reason"] == "claim_held_elsewhere", asides[0]
    kept = ns.origin / ".factory" / asides[0]["kept"]
    assert "A's version" in kept.read_text(encoding="utf-8"), asides[0]
    assert "removed" not in asides[0], asides[0]


def test_a_modification_the_walk_meets_first_keeps_no_removed_key(tmp_path):
    """ORCH-1021: the key ``removed: true`` lands on the removal's aside
    entry alone. A modification of a covered path that SORTS BEFORE the
    removed covered path (cycles/... before specs/...) is met first by the
    walk of ``_set_asides``: its entry carries no ``removed`` — in the
    sync's answer and in the clone record — while the removal's entry
    carries ``removed: true``. Red with the path condition of the key's
    write taken out: the walk marks every aside entry of the plan, so a
    modification is told as a removal (the play w13 of co-final-product-112's
    report, measured on the mark 4ee9c400, 2026-12-06)."""
    from vsdd.state.cycles import closure_update

    ns, _made = _ready(tmp_path)
    # a spec file published by A, then B takes the spec's standing claim
    prd = "specs/product/prd.md"
    target = ns.origin / ".factory" / prd
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("---\nstatus: draft\ntitle: prd\n---\nA's version\n",
                      encoding="utf-8")
    published = run_sync(ns.origin, "sync")
    assert published["ok"] is True, published["error"]
    caught = catch_up(ns.clone)
    assert caught["ok"] is True, caught["error"]
    claims._budget_until = 0.0  # B is another process
    taken = claims.take(ns.clone, [("spec", claims.STANDING)], run="r-B",
                        workflow="spec")
    assert taken["ok"] is True, taken["error"]
    # B holds the cycle's claim over the plan too
    claims._budget_until = 0.0
    cycle_taken = claims.take(ns.clone, [("cycle", CYCLE)], run="r-B2",
                              workflow="wave", subject="W-01")
    assert cycle_taken["ok"] is True, cycle_taken["error"]
    # A: the modification (cycles/... sorts before specs/...), then the removal
    plan = f"cycles/{CYCLE}/units/plan.json"
    closure_update(ns.origin, CYCLE, "plan", "",
                   lambda record: record.__setitem__("probe", "A's"))
    _remove_by_hand(ns.origin, prd)
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True and answer["state"] == "synced", answer
    # the walk met the modification first: its entry is listed before the
    # removal's, and it is no removal
    order = [entry.get("path") for entry in answer.get("aside") or []]
    assert plan in order and prd in order, answer.get("aside")
    assert order.index(plan) < order.index(prd), order
    entries = {entry.get("path"): entry for entry in answer.get("aside") or []}
    assert entries[plan]["reason"] == "claim_held_elsewhere", entries[plan]
    assert "removed" not in entries[plan], entries[plan]
    assert entries[prd]["reason"] == "claim_held_elsewhere", entries[prd]
    assert entries[prd]["removed"] is True, entries[prd]
    # the clone record says the same
    record = clone_read(ns.origin) or {}
    listed = {entry.get("path"): entry for entry in record.get("aside") or []}
    assert plan in listed and prd in listed, record.get("aside")
    assert "removed" not in listed[plan], listed[plan]
    assert listed[prd]["removed"] is True, listed[prd]


def test_the_clone_schema_refuses_a_removed_that_is_no_boolean():
    """The aside item's ``removed`` is an optional boolean in the shipped
    schema (fix-claims-removal-switch-C1-1): the checker refuses a value
    that is no boolean, and an entry without the key stands."""
    from vsdd.schema import load_registry, validate
    from vsdd.state.store import SCHEMA_DIR

    registry = load_registry(SCHEMA_DIR)
    item = registry["clone.schema.json"]["properties"]["aside"]["items"]
    entry = {"path": "cycles/c/units/story.s.json", "kept": "local/aside/x",
             "reason": "claim_held_elsewhere", "theirs_by": "t",
             "at": "2026-12-06T00:00:00Z"}
    assert validate(dict(entry), item, registry) == []
    assert validate(dict(entry, removed=True), item, registry) == []
    problems = validate(dict(entry, removed="yes"), item, registry)
    assert problems, problems


def test_a_removal_under_the_cycles_claim_is_set_aside(tmp_path):
    """(2a) B holds the cycle; A removes cycles/<cycle>/units/plan.json by a
    commit in its mount: set aside, the remote's file stands. Red on the
    base."""
    ns, _made = _ready(tmp_path)
    plan = f"cycles/{CYCLE}/units/plan.json"
    assert _remote_show(ns.bare, plan).returncode == 0, "the plan closure was published"
    claims._budget_until = 0.0  # B is another process
    taken = claims.take(ns.clone, [("cycle", CYCLE)], run="r-B", workflow="wave",
                        subject="W-01")
    assert taken["ok"] is True, taken["error"]
    _remove_by_hand(ns.origin, plan)
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, (answer.get("error"), answer.get("rejected"))
    _assert_set_aside_and_standing(ns, answer, plan, claims.clone_id(ns.clone))


def test_a_removal_under_the_specs_claim_is_set_aside(tmp_path):
    """(2b) B holds the spec; A removes a file under specs/ by a commit in
    its mount: set aside, the remote's file stands. Red on the base."""
    ns, _made = _ready(tmp_path)
    prd = "specs/product/prd.md"
    target = ns.origin / ".factory" / prd
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("---\nstatus: draft\ntitle: prd\n---\nA's version\n", encoding="utf-8")
    published = run_sync(ns.origin, "sync")
    assert published["ok"] is True, published["error"]
    assert _remote_show(ns.bare, prd).returncode == 0, "the prd was published"
    caught = catch_up(ns.clone)
    assert caught["ok"] is True, caught["error"]
    claims._budget_until = 0.0  # B is another process
    taken = claims.take(ns.clone, [("spec", claims.STANDING)], run="r-B", workflow="spec")
    assert taken["ok"] is True, taken["error"]
    _remove_by_hand(ns.origin, prd)
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, (answer.get("error"), answer.get("rejected"))
    _assert_set_aside_and_standing(ns, answer, prd, claims.clone_id(ns.clone))
    assert "A's version" in _remote_show(ns.bare, prd).stdout


def test_a_removal_by_the_holder_itself_publishes(tmp_path):
    """(3) A holds its story itself (B holds another, so the remote moved):
    A's removal of its own story's unit publishes; nothing is set aside."""
    ns, made = _ready(tmp_path, how_many=2)
    own, other = made
    taken = claims.take(ns.origin, [(f"story.{own}", CYCLE)], run="", workflow="story",
                        subject=own)
    assert taken["ok"] is True, taken["error"]
    _write_unit(ns.origin, own, "A's own")
    first = run_sync(ns.origin, "sync")
    assert first["ok"] is True, first["error"]
    unit = f"cycles/{CYCLE}/units/story.{own}.json"
    assert _remote_show(ns.bare, unit).returncode == 0
    caught = catch_up(ns.clone)
    assert caught["ok"] is True, caught["error"]
    claims._budget_until = 0.0  # B is another process
    b_taken = claims.take(ns.clone, [(f"story.{other}", CYCLE)], run="r-B",
                          workflow="story", subject=other)
    assert b_taken["ok"] is True, b_taken["error"]
    _remove_by_hand(ns.origin, unit)
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, (answer.get("error"), answer.get("rejected"))
    assert _aside_for(answer, unit) == [], answer.get("aside")
    assert _remote_show(ns.bare, unit).returncode != 0, "the holder's removal was withheld"
    assert not (ns.origin / ".factory" / unit).exists()


def test_a_removal_under_no_claim_publishes(tmp_path):
    """(4) B holds S-1.01; A removes the unit of S-1.02, which no claim
    covers: published, nothing set aside."""
    ns, made = _ready(tmp_path, how_many=2)
    held, free = made
    _write_unit(ns.origin, free, "nobody's")
    first = run_sync(ns.origin, "sync")
    assert first["ok"] is True, first["error"]
    unit = f"cycles/{CYCLE}/units/story.{free}.json"
    assert _remote_show(ns.bare, unit).returncode == 0
    caught = catch_up(ns.clone)
    assert caught["ok"] is True, caught["error"]
    claims._budget_until = 0.0  # B is another process
    taken = claims.take(ns.clone, [(f"story.{held}", CYCLE)], run="r-B", workflow="story",
                        subject=held)
    assert taken["ok"] is True, taken["error"]
    _remove_by_hand(ns.origin, unit)
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, (answer.get("error"), answer.get("rejected"))
    assert answer.get("aside") == [], answer.get("aside")
    assert _remote_show(ns.bare, unit).returncode != 0, "a removal under no claim was withheld"


def test_a_removal_of_a_covers_new_path_stays_the_combines(tmp_path):
    """(5) A decision record of the story (a ``covers_new`` path), opened
    and published while A held the story; B took the story over; A removes
    the record and its packet: not set aside by this rule, the removal
    publishes, as on the base (a novelty's rule is the creation's)."""
    from vsdd.state.decisions import decision_open

    ns, made = _ready(tmp_path)
    story = made[0]
    taken = claims.take(ns.origin, [(f"story.{story}", CYCLE)], run="r-A",
                        workflow="story", subject=story)
    assert taken["ok"] is True, taken["error"]
    _write_unit(ns.origin, story, "A first")
    opened = decision_open(ns.origin, cycle=CYCLE, kind="blocked", subject=story,
                           reason="environment",
                           packet="# blocked\n\nA's decision of its own story.\n")
    assert opened.get("status") == "open", opened
    first = run_sync(ns.origin, "sync")
    assert first["ok"] is True, first["error"]
    record = f"cycles/{CYCLE}/decisions/blocked.{story}.json"
    packet = f"cycles/{CYCLE}/decisions/blocked.{story}.md"
    assert _remote_show(ns.bare, record).returncode == 0
    assert _remote_show(ns.bare, packet).returncode == 0
    caught = catch_up(ns.clone)
    assert caught["ok"] is True, caught["error"]
    claims._budget_until = 0.0  # a person's command on B
    over = claims.takeover(ns.clone, f"story.{story}", CYCLE, note="the take-over")
    assert over["ok"] is True, over["error"]
    _remove_by_hand(ns.origin, record, packet)
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, (answer.get("error"), answer.get("rejected"))
    assert _aside_for(answer, record) == [], answer.get("aside")
    assert _aside_for(answer, packet) == [], answer.get("aside")
    assert _remote_show(ns.bare, record).returncode != 0
    assert _remote_show(ns.bare, packet).returncode != 0


def test_a_removal_of_the_claim_file_itself_answers_as_on_the_base(tmp_path):
    """(6) A removes the story's claim file itself after B took it over:
    the lost-claim report names the scope and B, nothing is set aside, and
    B's claim stands on the remote — as on the base (no scope covers a
    claim file; the claims unit's carried row reconciles it)."""
    ns, made, _unit = _a_held_then_b_took_over(tmp_path)
    story = made[0]
    b_clone = claims.clone_id(ns.clone)
    claim_file = claims.rel(f"story.{story}", CYCLE)
    _remove_by_hand(ns.origin, claim_file)
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, (answer.get("error"), answer.get("rejected"))
    assert answer["state"] == "synced", answer
    assert answer.get("aside") == [], answer.get("aside")
    lost = [entry for entry in answer.get("lost", [])
            if isinstance(entry, dict) and entry.get("scope") == f"story.{story}"]
    assert lost and lost[0]["holder"] == b_clone, answer.get("lost")
    on_remote = _remote_show(ns.bare, claim_file)
    assert on_remote.returncode == 0, on_remote.stderr
    assert json.loads(on_remote.stdout)["holder"]["clone"] == b_clone


def test_a_path_both_sides_removed_answers_as_on_the_base(tmp_path):
    """(7) B, the holder now, removes the unit and publishes the removal;
    A, which has not fetched, removed it too: the path stands removed,
    nothing is set aside, A's mount lacks it — as on the base (the
    combine's rule for a path deleted on both sides: the fetched tree
    already lacks it, and no version of the remote's is withheld)."""
    ns, _made, unit = _a_held_then_b_took_over(tmp_path)
    _remove_by_hand(ns.clone, unit)
    b_sync = run_sync(ns.clone, "sync")
    assert b_sync["ok"] is True, (b_sync.get("error"), b_sync.get("rejected"))
    assert _remote_show(ns.bare, unit).returncode != 0, "the holder's removal published"
    _remove_by_hand(ns.origin, unit)
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, (answer.get("error"), answer.get("rejected"))
    assert answer["state"] == "synced", answer
    assert answer.get("aside") == [], answer.get("aside")
    assert _remote_show(ns.bare, unit).returncode != 0
    assert not (ns.origin / ".factory" / unit).exists()
    record = clone_read(ns.origin) or {}
    assert [entry for entry in record.get("aside") or []
            if entry.get("path") == unit] == [], record.get("aside")


def _spans_of_a_removal(ns, unit: str) -> tuple:
    """The spans of A's next sync after A removes ``unit`` by hand: the
    base is A's head as it last synced, ours A's head after the removal,
    theirs the remote's head, fetched into A's mount from the bare."""
    def head(at) -> str:
        return sp.run(["git", "-C", str(at), "rev-parse", "HEAD"], capture_output=True,
                      text=True, check=True).stdout.strip()

    base = head(ns.origin / ".factory")
    _remove_by_hand(ns.origin, unit)
    ours = head(ns.origin / ".factory")
    theirs = _remote_head(ns.bare)
    sp.run(["git", "-C", str(ns.origin / ".factory"), "fetch", "-q", str(ns.bare), F],
           capture_output=True, check=True)
    assert base != ours != theirs, (base, ours, theirs)
    return base, ours, theirs


def _git_that_cannot_read(monkeypatch, spec: str) -> list:
    """``claims_sync.git`` answering every call as git does, but raising
    :class:`GitError` (a timeout: code 124) for a ``rev-parse`` of
    ``spec``. Answers the list of the refused calls."""
    from vsdd.state import claims_sync
    from vsdd.state.gitrun import GitError

    real = claims_sync.git
    refused: list = []

    def git(cwd, *args, **kwargs):
        if args and args[0] == "rev-parse" and args[-1] == spec:
            refused.append(args)
            raise GitError(f"git {' '.join(args)} timed out after 30 s: ", 124, "")
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(claims_sync, "git", git)
    return refused


def test_a_git_that_cannot_read_the_fetched_head_withholds_the_removal(tmp_path, monkeypatch):
    """(C1-2) The both-sides check reads the fetched head alone, and where
    git cannot answer it (its read of ``<theirs>:<path>`` raises GitError,
    as a timeout or a missing git does) the removal is withheld: B took
    A's story over, A removed the story's unit, and ``_set_asides`` on the
    plan the combine built (the removal among its removals, a path only
    this clone changed) sets the unit aside ``claim_held_elsewhere`` under
    B's claim and takes it out of the removals, so the remote's version
    stands. Break fcrs-unread-fetched-head-published (the fallback made
    ``continue``): the removal stays in the plan and is published."""
    from vsdd.state import claims_sync
    from vsdd.state.sync_combine import Plan

    ns, _made, unit = _a_held_then_b_took_over(tmp_path)
    base, ours, theirs = _spans_of_a_removal(ns, unit)
    refused = _git_that_cannot_read(monkeypatch, f"{theirs}:{unit}")
    plan = Plan()
    plan.root = ns.origin
    plan.remove(unit)  # the combine's listing: a path only this clone changed
    claims_sync._set_asides(ns.origin, plan, base, ours, theirs)
    assert refused, "the fetched head's read of the removed path was never asked"
    entries = [entry for entry in plan.aside if entry.get("path") == unit]
    assert len(entries) == 1, plan.aside
    assert entries[0]["reason"] == "claim_held_elsewhere", entries[0]
    assert entries[0]["who"] == claims.clone_id(ns.clone), entries[0]
    assert unit not in plan.removals, plan.removals
    assert unit in plan.take, "the remote's version does not stand"


def test_the_fetched_head_alone_decides_a_removal_both_sides_made(tmp_path, monkeypatch):
    """(C1-2) A ``D`` of base..ours always stood at the base, so the base is
    not read: B, the holder now, removed the unit and published the
    removal; A removed it too; ``_set_asides`` on the plan the combine
    built sets nothing aside and leaves the removal among the plan's
    removals, even where git cannot read the base (its read of
    ``<base>:<path>`` raises GitError here): the fetched head lacks the
    path, and nothing of the remote's is withheld. Break
    fcrs-base-read-put-back (round 1's check, which read the base and fell
    back to a set-aside when it could not): an entry for a file neither
    side holds."""
    from vsdd.state import claims_sync
    from vsdd.state.sync_combine import Plan

    ns, _made, unit = _a_held_then_b_took_over(tmp_path)
    _remove_by_hand(ns.clone, unit)
    b_sync = run_sync(ns.clone, "sync")
    assert b_sync["ok"] is True, (b_sync.get("error"), b_sync.get("rejected"))
    assert _remote_show(ns.bare, unit).returncode != 0, "the holder's removal published"
    base, ours, theirs = _spans_of_a_removal(ns, unit)
    _git_that_cannot_read(monkeypatch, f"{base}:{unit}")
    plan = Plan()
    plan.root = ns.origin
    plan.remove(unit)
    claims_sync._set_asides(ns.origin, plan, base, ours, theirs)
    assert [entry for entry in plan.aside if entry.get("path") == unit] == [], plan.aside
    assert plan.removals == [unit], plan.removals


def _git_failed_child(monkeypatch, spec: str, status: int) -> list:
    """``claims_sync.git`` answering every call as the runner does for a git
    child that starts and fails with ``status`` (ORCH-2482): a GitError that
    carries the status where the call asks with a check, the empty output
    where it asks without one. Answers the list of the refused calls."""
    from vsdd.state import claims_sync
    from vsdd.state.gitrun import GitError

    real = claims_sync.git
    refused: list = []

    def git(cwd, *args, **kwargs):
        if args and args[0] == "rev-parse" and args[-1] == spec:
            refused.append(args)
            if kwargs.get("check", True):
                raise GitError(f"git {' '.join(args)} exited {status}: ", status, "")
            # this layer is the text wrapper: the runner's CompletedProcess
            # under check=False carried the status and empty streams, decoded
            # and newline-stripped to the empty string
            return ""
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(claims_sync, "git", git)
    return refused


@pytest.mark.parametrize("status", [128, -15])
def test_a_git_child_that_fails_with_a_status_withholds_the_removal(tmp_path, monkeypatch, status):
    """(ORCH-2482) A git child that starts and fails with a status at the
    both-sides question is no answer of git's: only the exit 1 is (a signal's
    death answers negative, a fatal error of the repository 128). The removal
    is withheld as at a timeout — set aside ``claim_held_elsewhere`` with
    ``removed: true``, out of the plan's removals, the remote's version
    standing (``plan.take``). B took A's story over, A removed the story's
    unit, and ``_set_asides`` on the plan the combine built sets the unit
    aside under B's claim. Break fcrs-unread-fetched-head-published (the
    fallback made ``continue``): the removal is published."""
    from vsdd.state import claims_sync
    from vsdd.state.sync_combine import Plan

    ns, _made, unit = _a_held_then_b_took_over(tmp_path)
    base, ours, theirs = _spans_of_a_removal(ns, unit)
    refused = _git_failed_child(monkeypatch, f"{theirs}:{unit}", status)
    plan = Plan()
    plan.root = ns.origin
    plan.remove(unit)  # the combine's listing: a path only this clone changed
    claims_sync._set_asides(ns.origin, plan, base, ours, theirs)
    assert refused, "the fetched head's read of the removed path was never asked"
    entries = [entry for entry in plan.aside if entry.get("path") == unit]
    assert len(entries) == 1, plan.aside
    assert entries[0]["reason"] == "claim_held_elsewhere", entries[0]
    assert entries[0]["who"] == claims.clone_id(ns.clone), entries[0]
    assert entries[0]["removed"] is True, entries[0]
    assert unit not in plan.removals, plan.removals
    assert unit in plan.take, "the remote's version does not stand"


def _git_that_raises_an_oserror(monkeypatch, spec: str) -> list:
    """``claims_sync.git`` answering every call as git does, but raising an
    :class:`OSError` (``PermissionError(13, "Permission denied")``) for a
    ``rev-parse`` of ``spec`` (entry co-final-product-493-C1-1: the same one
    call as ``_git_that_cannot_read`` refuses, laid in the form of the landed
    helper ``test_team_claims_hold._git_that_raises_an_oserror``). Answers
    the list of the refused calls."""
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


def test_a_git_that_raises_an_oserror_withholds_the_removal(tmp_path, monkeypatch):
    """(co-final-product-493-C1-1) A git that raises an OSError at the
    both-sides question is no answer of git's either: the removal is
    withheld as at a timeout — set aside ``claim_held_elsewhere`` with
    ``removed: true``, out of the plan's removals, the remote's version
    standing (``plan.take``). B took A's story over, A removed the story's
    unit, and ``_set_asides`` on the plan the combine built sets the unit
    aside under B's claim. Break fcrs-oserror-read-as-lacks (the clause's
    answer made ``lacks``): the removal stays in the plan and is
    published."""
    from vsdd.state import claims_sync
    from vsdd.state.sync_combine import Plan

    ns, _made, unit = _a_held_then_b_took_over(tmp_path)
    base, ours, theirs = _spans_of_a_removal(ns, unit)
    refused = _git_that_raises_an_oserror(monkeypatch, f"{theirs}:{unit}")
    plan = Plan()
    plan.root = ns.origin
    plan.remove(unit)  # the combine's listing: a path only this clone changed
    claims_sync._set_asides(ns.origin, plan, base, ours, theirs)
    assert refused, "the fetched head's read of the removed path was never asked"
    entries = [entry for entry in plan.aside if entry.get("path") == unit]
    assert len(entries) == 1, plan.aside
    assert entries[0]["reason"] == "claim_held_elsewhere", entries[0]
    assert entries[0]["who"] == claims.clone_id(ns.clone), entries[0]
    assert entries[0]["removed"] is True, entries[0]
    assert unit not in plan.removals, plan.removals
    assert unit in plan.take, "the remote's version does not stand"


# -------------------- ORCH-2517/2518/2519: the three reads of the guard ----

#: The forms of a read of git that ends without git's answer, as the
#: measure of the unit's first pass laid them: a timeout, a git child that
#: starts and fails with a status (128 a fatal error of the repository, -15
#: a death by a signal), and an OSError. The claim's read is faulted in two
#: forms beside them whose output is no record: a JSON list, and a text
#: that does not parse — a claim file that stands on the fetched head and
#: gives no record.
FORMS = [("giterror", 124), ("child", 128), ("child", -15), ("oserror", 0)]
FORM_IDS = ["timeout-124", "child-128", "child--15", "oserror"]
CLAIM_READ_FORMS = FORMS + [("output", "[]"), ("output", "{ no record")]
CLAIM_READ_IDS = FORM_IDS + ["a-list", "no-json"]
ERROR_PREFIX_LOCAL_ROW = "the local row vsdd.state.claims_sync:local failed: "


def _git_call_fails(monkeypatch, module, *, word: str, spec, form: tuple, caller: str) -> list:
    """A stand-in for ``module.git`` that answers every call as the runner
    does and, at the one named call — ``word`` of ``spec`` (one spec or a
    set of them), asked from ``caller`` — lays one fault: a timeout
    (GitError 124), a git child that starts and fails with a status (raised
    where the call asks with a check, the empty output where it asks
    without one), an OSError, or an output that answers instead of git.
    The fault is taken away when the monkeypatch ends, before a next sync.
    Answers the list of the refused calls."""
    from vsdd.state.gitrun import GitError

    real = module.git
    refused: list = []
    hit = (lambda last: last == spec) if isinstance(spec, str) else (lambda last: last in spec)

    def git(cwd, *args, **kwargs):
        if (args and args[0] == word and hit(args[-1])
                and sys._getframe(1).f_code.co_name == caller):
            refused.append(args)
            if form[0] == "giterror":
                raise GitError(f"git {' '.join(map(str, args))} timed out after 30 s: ", 124, "")
            if form[0] == "child":
                if kwargs.get("check", True):
                    raise GitError(f"git {' '.join(map(str, args))} exited {form[1]}: ", form[1], "")
                return ""
            if form[0] == "oserror":
                raise PermissionError(13, "Permission denied")
            return form[1]
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(module, "git", git)
    return refused


def _changed_between_raises(monkeypatch, exc) -> list:
    """A bridge over ``sync_combine.changed_between`` that answers every
    caller as the function does and raises ``exc`` at its one call from
    ``_set_asides`` and from no other caller. Answers the refused calls."""
    from vsdd.state import sync_combine

    real = sync_combine.changed_between
    refused: list = []

    def bridge(repo, old, new):
        frame = sys._getframe(1)
        if (frame is not None and frame.f_code.co_name == "_set_asides"
                and frame.f_globals.get("__name__") == "vsdd.state.claims_sync"):
            refused.append(f"{old}..{new}")
            raise exc
        return real(repo, old, new)

    monkeypatch.setattr(sync_combine, "changed_between", bridge)
    return refused


def _removal_world(tmp_path, road: str):
    """The landed world of the removal under the teammate's claim, walked
    as the kept cells of the measure walk it: B took A's story over and A
    has not fetched; on the road where only this clone moved A fetches B's
    take-over first, so the remote sits at A's base and the sync reaches
    ``_restore_their_versions``; then A removes the unit by hand."""
    ns, _made, unit = _a_held_then_b_took_over(tmp_path)
    if road == "only-this-clone-moved":
        caught = catch_up(ns.origin)
        assert caught["ok"] is True, caught["error"]
    _remove_by_hand(ns.origin, unit)
    return ns, unit, _remote_head(ns.bare)


def _claim_specs(theirs: str, unit: str) -> set:
    """The fetched head's claim paths of the unit's covering candidates."""
    from vsdd.state import claims_sync

    return {f"{theirs}:{claims.rel(scope_id, cycle)}"
            for scope_id, cycle, _kind in claims_sync.covering_candidates(unit)}


def _assert_nothing_published(ns, unit: str, answer, error_starts: str) -> None:
    """The uniform rule's answer behind a read of git that did not answer:
    the sync failed and pushed nothing, the remote keeps the file, and no
    entry of the unit stands in the answer or in the clone record."""
    assert answer["state"] == "failed", (answer.get("state"), answer.get("error"))
    assert answer["ok"] is False, (answer.get("state"), answer.get("error"))
    assert answer.get("pushed", 0) == 0, answer.get("pushed")
    assert _remote_show(ns.bare, unit).returncode == 0, "the remote lost the file"
    assert _aside_for(answer, unit) == [], answer.get("aside")
    record = clone_read(ns.origin) or {}
    assert [entry for entry in record.get("aside") or []
            if entry.get("path") == unit] == [], record.get("aside")
    assert str(answer.get("error", "")).startswith(error_starts), answer.get("error")


def _assert_no_kept_copy(ns) -> None:
    """No kept copy stands under the aside folder: behind the claim's read,
    the question and the read of what changed, the set-aside's writer runs
    behind the step that failed. (The road where only this clone moved
    writes its kept copies one line before the restore runs, so the
    restore's read is the one fault behind which one kept copy stands.)"""
    aside_dir = ns.origin / ".factory" / "local" / "aside"
    kept = [p for p in aside_dir.rglob("*") if p.is_file()] if aside_dir.is_dir() else []
    assert kept == [], kept


@pytest.mark.parametrize("form", FORMS, ids=FORM_IDS)
def test_the_restores_read_failing_fails_the_whole_sync(tmp_path, monkeypatch, form):
    """(ORCH-2517) On the road where only this clone moved, a read of git
    that ends without git's answer at the restore — the read that puts the
    fetched version of a set-aside path back — rises: the sync answers
    ``failed`` with git's own words (an OSError under the standing
    unexpected-failure words), nothing is merged and nothing is pushed, and
    the remote keeps the file. No entry stands in the answer or in the
    clone record, for the record's entries are written behind the restore.
    One kept copy of the path stands under the aside folder, for the road
    writes its copies before the restore runs. Red on the mark the unit is
    cut from (91d58917) by the assertion on the state: there the sync
    answered ok and synced and the push published the removal."""
    from vsdd.state import sync as sync_module

    ns, unit, theirs = _removal_world(tmp_path, "only-this-clone-moved")
    with pytest.MonkeyPatch.context() as patch:
        refused = _git_call_fails(patch, sync_module, word="rev-parse",
                                  spec=f"{theirs}:{unit}", form=form,
                                  caller="_restore_their_versions")
        answer = run_sync(ns.origin, "sync")
    _assert_nothing_published(
        ns, unit, answer,
        "the combine failed unexpectedly" if form[0] == "oserror" else "git ")
    assert refused, "the restore's read of the fetched blob was never asked"


def test_the_restores_read_failing_raises_at_the_plans_level(tmp_path, monkeypatch):
    """(ORCH-2517) On the plan the guard made by real git — the unit set
    aside under B's claim, out of the plan's removals — a restore's read
    that ends without git's answer raises what the read raised, and the
    unit joins neither list: it is staged from no blob and stays out of the
    plan's removals."""
    from vsdd.state import claims_sync
    from vsdd.state import sync as sync_module
    from vsdd.state.gitrun import GitError
    from vsdd.state.sync_combine import Plan

    ns, _made, unit = _a_held_then_b_took_over(tmp_path)
    base, ours, theirs = _spans_of_a_removal(ns, unit)
    plan = Plan()
    plan.root = ns.origin
    plan.remove(unit)  # the combine's listing: a path only this clone changed
    claims_sync._set_asides(ns.origin, plan, base, ours, theirs)
    assert [entry for entry in plan.aside if entry.get("path") == unit], plan.aside
    with pytest.MonkeyPatch.context() as patch:
        refused = _git_call_fails(patch, sync_module, word="rev-parse",
                                  spec=f"{theirs}:{unit}", form=("giterror", 124),
                                  caller="_restore_their_versions")
        with pytest.raises(GitError):
            sync_module._restore_their_versions(ns.origin, plan, theirs)
    assert refused, "the restore's read of the fetched blob was never asked"
    assert unit not in plan.stage, plan.stage
    assert unit not in plan.removals, plan.removals


@pytest.mark.parametrize("form", CLAIM_READ_FORMS, ids=CLAIM_READ_IDS)
@pytest.mark.parametrize("road", ["combine", "only-this-clone-moved"])
def test_the_claims_read_failing_fails_the_whole_sync(tmp_path, monkeypatch, form, road):
    """(ORCH-2518) Where the guard's own read of the claim answers nothing,
    or answers a text that is no record, the guard's reader asks the fetched
    head whether the claim's path stands, and a claim that stands is a read
    that did not answer: the failure rises through the local row's refusal
    and the sync answers ``failed`` before anything is merged or pushed.
    Nothing is set aside — no entry of the answer, none of the clone
    record — and no kept copy stands under the aside folder, for the
    set-aside's writer runs behind the step that failed. Red on the mark
    the unit is cut from (91d58917) by the assertion on the state: there
    the guard saw no holder and the removal was published."""
    from vsdd.state import claims_sync

    ns, unit, theirs = _removal_world(tmp_path, road)
    with pytest.MonkeyPatch.context() as patch:
        refused = _git_call_fails(patch, claims_sync, word="show",
                                  spec=_claim_specs(theirs, unit), form=form,
                                  caller="_claim_at")
        answer = run_sync(ns.origin, "sync")
    _assert_nothing_published(ns, unit, answer, ERROR_PREFIX_LOCAL_ROW)
    _assert_no_kept_copy(ns)
    assert refused, "the claim's read was never asked"


def test_the_claims_read_failing_raises_before_any_set_aside(tmp_path, monkeypatch):
    """(ORCH-2518) On a plan as the combine lists it — the removal among the
    plan's removals, a path only this clone changed — a guard's read of the
    claim that answers nothing raises where a claim stands on the fetched
    head, and nothing is set aside."""
    from vsdd.state import claims_sync
    from vsdd.state.gitrun import GitError
    from vsdd.state.sync_combine import Plan

    ns, _made, unit = _a_held_then_b_took_over(tmp_path)
    base, ours, theirs = _spans_of_a_removal(ns, unit)
    plan = Plan()
    plan.root = ns.origin
    plan.remove(unit)  # the combine's listing: a path only this clone changed
    with pytest.MonkeyPatch.context() as patch:
        refused = _git_call_fails(patch, claims_sync, word="show",
                                  spec=_claim_specs(theirs, unit),
                                  form=("giterror", 124), caller="_claim_at")
        with pytest.raises(GitError):
            claims_sync._set_asides(ns.origin, plan, base, ours, theirs)
    assert refused, "the claim's read was never asked"
    assert [entry for entry in plan.aside if entry.get("path") == unit] == [], plan.aside


@pytest.mark.parametrize("form", FORMS, ids=FORM_IDS)
def test_the_guards_question_failing_for_an_absent_claim_fails_the_sync(tmp_path, monkeypatch, form):
    """(ORCH-2518) Under no claim, the guard's read of the absent claim's
    path gives nothing, and the checked question it then asks is the one
    call at which a read of git can fail alone: where that question ends
    without git's answer, the failure rises and the sync answers ``failed``
    where the base published the path by its unread answer. The next sync,
    git answering, publishes the removal as the landed cell says."""
    from vsdd.state import claims_sync

    ns, made = _ready(tmp_path, how_many=2)
    held, free = made
    _write_unit(ns.origin, free, "nobody's")
    first = run_sync(ns.origin, "sync")
    assert first["ok"] is True, first["error"]
    unit = f"cycles/{CYCLE}/units/story.{free}.json"
    assert _remote_show(ns.bare, unit).returncode == 0
    caught = catch_up(ns.clone)
    assert caught["ok"] is True, caught["error"]
    claims._budget_until = 0.0  # B is another process
    taken = claims.take(ns.clone, [(f"story.{held}", CYCLE)], run="r-B", workflow="story",
                        subject=held)
    assert taken["ok"] is True, taken["error"]
    _remove_by_hand(ns.origin, unit)
    theirs = _remote_head(ns.bare)
    with pytest.MonkeyPatch.context() as patch:
        refused = _git_call_fails(patch, claims_sync, word="rev-parse",
                                  spec=_claim_specs(theirs, unit), form=form,
                                  caller="_claim_at_covering")
        answer = run_sync(ns.origin, "sync")
    _assert_nothing_published(ns, unit, answer, ERROR_PREFIX_LOCAL_ROW)
    _assert_no_kept_copy(ns)
    assert refused, "the guard's checked question for the absent claim was never asked"


def test_a_removal_under_no_claim_publishes_while_git_answers(tmp_path):
    """(ORCH-2518, control) git answering, the removal of a unit no claim
    covers publishes as the landed cell ``test_a_removal_under_no_claim_
    publishes`` says: the guard's read of the absent claim gives nothing,
    its checked question answers exit 1 — no claim — and the step goes
    on."""
    ns, made = _ready(tmp_path, how_many=2)
    held, free = made
    _write_unit(ns.origin, free, "nobody's")
    first = run_sync(ns.origin, "sync")
    assert first["ok"] is True, first["error"]
    unit = f"cycles/{CYCLE}/units/story.{free}.json"
    assert _remote_show(ns.bare, unit).returncode == 0
    caught = catch_up(ns.clone)
    assert caught["ok"] is True, caught["error"]
    claims._budget_until = 0.0  # B is another process
    taken = claims.take(ns.clone, [(f"story.{held}", CYCLE)], run="r-B", workflow="story",
                        subject=held)
    assert taken["ok"] is True, taken["error"]
    _remove_by_hand(ns.origin, unit)
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, (answer.get("error"), answer.get("rejected"))
    assert answer["state"] == "synced", answer
    assert _aside_for(answer, unit) == [], answer.get("aside")
    assert _remote_show(ns.bare, unit).returncode != 0, "a removal under no claim was withheld"


@pytest.mark.parametrize("record", ["{}", '{"unreadable": "x"}'],
                         ids=["an-empty-record", "marks-itself-unreadable"])
@pytest.mark.parametrize("road", ["combine", "only-this-clone-moved"])
def test_a_claims_read_that_answers_a_passed_over_record_fails_no_sync(tmp_path, road, record):
    """(ORCH-2518, finding co-final-product-499-r2-C1-1) Where the guard's
    own read of the claim answers a record — an empty one, or one that
    marks itself unreadable — the guard's reader passes it over as on the
    base and asks no question of the fetched head: the read answered, and
    the sync answers ok and synced, nothing raised. Under the break row
    that drops the pass-over, such a record goes on to the checked
    question, the claim stands, the reader raises and the sync answers
    ``failed`` where the base passed over."""
    from vsdd.state import claims_sync

    ns, unit, theirs = _removal_world(tmp_path, road)
    with pytest.MonkeyPatch.context() as patch:
        answered = _git_call_fails(patch, claims_sync, word="show",
                                   spec=_claim_specs(theirs, unit),
                                   form=("output", record), caller="_claim_at")
        answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, (answer.get("state"), answer.get("error"))
    assert answer["state"] == "synced", answer
    assert answered, "the claim's read was never asked"


def test_the_guards_question_answering_nothing_reads_as_no_claim(tmp_path):
    """(ORCH-2518, finding co-final-product-499-r2-C1-1) In the world of a
    removal under no claim, the guard's checked question for the absent
    claim's path answering exit 0 with an empty output reads as no claim,
    as the question's exit 1 does: the step goes on, the sync answers ok
    and synced and the removal publishes. Under the break row that raises
    there, the sync answers ``failed`` instead."""
    from vsdd.state import claims_sync

    ns, made = _ready(tmp_path, how_many=2)
    held, free = made
    _write_unit(ns.origin, free, "nobody's")
    first = run_sync(ns.origin, "sync")
    assert first["ok"] is True, first["error"]
    unit = f"cycles/{CYCLE}/units/story.{free}.json"
    assert _remote_show(ns.bare, unit).returncode == 0
    caught = catch_up(ns.clone)
    assert caught["ok"] is True, caught["error"]
    claims._budget_until = 0.0  # B is another process
    taken = claims.take(ns.clone, [(f"story.{held}", CYCLE)], run="r-B", workflow="story",
                        subject=held)
    assert taken["ok"] is True, taken["error"]
    _remove_by_hand(ns.origin, unit)
    theirs = _remote_head(ns.bare)
    with pytest.MonkeyPatch.context() as patch:
        answered = _git_call_fails(patch, claims_sync, word="rev-parse",
                                   spec=_claim_specs(theirs, unit), form=("output", ""),
                                   caller="_claim_at_covering")
        answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, (answer.get("state"), answer.get("error"))
    assert answer["state"] == "synced", answer
    assert _aside_for(answer, unit) == [], answer.get("aside")
    assert _remote_show(ns.bare, unit).returncode != 0, "a removal under no claim was withheld"
    assert answered, "the guard's checked question for the absent claim was never asked"


@pytest.mark.parametrize("road", ["combine", "only-this-clone-moved"])
@pytest.mark.parametrize("kind, exc", [
    ("giterror", lambda: GitError("git diff exited 128: ", 128, "")),
    ("oserror", lambda: PermissionError(13, "Permission denied")),
    ("valueerror", lambda: ValueError("no record")),
], ids=["giterror", "oserror", "valueerror"])
def test_the_read_of_what_changed_failing_fails_the_whole_sync(tmp_path, monkeypatch, road, kind, exc):
    """(ORCH-2519) Where the list of what changed between the base and this
    clone's head cannot be read, the step cannot judge any path, and the
    failure rises: the local row's refusal answers ``failed`` before
    anything is merged or pushed, the remote keeps the file, no entry of
    the unit stands anywhere and no kept copy is written. Red on the mark
    the unit is cut from (91d58917) by the assertion on the state: there
    the step returned with nothing set aside and the sync answered ok and
    synced, publishing every removal."""
    ns, unit, _theirs = _removal_world(tmp_path, road)
    with pytest.MonkeyPatch.context() as patch:
        refused = _changed_between_raises(patch, exc())
        answer = run_sync(ns.origin, "sync")
    _assert_nothing_published(ns, unit, answer, ERROR_PREFIX_LOCAL_ROW)
    _assert_no_kept_copy(ns)
    assert refused, "the read of what changed was never asked"


@pytest.mark.parametrize("kind, exc", [
    ("giterror", lambda: GitError("git diff exited 128: ", 128, "")),
    ("oserror", lambda: PermissionError(13, "Permission denied")),
    ("valueerror", lambda: ValueError("no record")),
], ids=["giterror", "oserror", "valueerror"])
def test_the_read_of_what_changed_failing_raises_at_the_plans_level(tmp_path, monkeypatch, kind, exc):
    """(ORCH-2519) On a plan as the combine lists it, a read of what changed
    that raises at its one call from ``_set_asides`` raises what it raised:
    the step judges no path and sets nothing aside."""
    from vsdd.state import claims_sync
    from vsdd.state.gitrun import GitError
    from vsdd.state.sync_combine import Plan

    ns, _made, unit = _a_held_then_b_took_over(tmp_path)
    base, ours, theirs = _spans_of_a_removal(ns, unit)
    plan = Plan()
    plan.root = ns.origin
    plan.remove(unit)  # the combine's listing: a path only this clone changed
    _changed_between_raises(monkeypatch, exc())
    with pytest.raises((GitError, OSError, ValueError)):
        claims_sync._set_asides(ns.origin, plan, base, ours, theirs)
    assert [entry for entry in plan.aside if entry.get("path") == unit] == [], plan.aside


@pytest.mark.parametrize("fault", ["claims-read", "changed-list"], ids=["claims-read", "changed-list"])
def test_a_failing_read_leaves_a_modification_unpublished(tmp_path, monkeypatch, fault):
    """(ORCH-2519, with ORCH-2518; the world of a modification) A writes the
    story's unit again under B's claim, and the combine road carries the
    change: where the claim's read or the read of what changed ends without
    git's answer, the sync answers ``failed`` and the remote holds the
    version it held — not A's new one. Red on the mark the unit is cut from
    (91d58917) by the assertion on the state."""
    from vsdd.state import claims_sync

    ns, made, unit = _a_held_then_b_took_over(tmp_path)
    story = made[0]
    _write_unit(ns.origin, story, "A second")
    with pytest.MonkeyPatch.context() as patch:
        if fault == "claims-read":
            _git_call_fails(patch, claims_sync, word="show",
                            spec=_claim_specs(_remote_head(ns.bare), unit),
                            form=("giterror", 124), caller="_claim_at")
        else:
            _changed_between_raises(patch, ValueError("no record"))
        answer = run_sync(ns.origin, "sync")
    assert answer["state"] == "failed", (answer.get("state"), answer.get("error"))
    assert answer["ok"] is False, (answer.get("state"), answer.get("error"))
    assert answer.get("pushed", 0) == 0, answer.get("pushed")
    shown = _remote_show(ns.bare, unit)
    assert shown.returncode == 0, "the remote lost the file"
    assert _probe_of(shown.stdout) == "A first", shown.stdout


def _first_sync_fails_then_git_answers(ns, unit, lay):
    """The faulted sync of the kept measure, then the next sync with git
    answering, on the world the caller built: the pair the next-sync cells
    are written from."""
    with pytest.MonkeyPatch.context() as patch:
        lay(patch)
        failed = run_sync(ns.origin, "sync")
    assert failed["state"] == "failed", (failed.get("state"), failed.get("error"))
    claims._budget_until = 0.0  # the next command: a fresh process
    second = run_sync(ns.origin, "sync")
    assert second["ok"] is True, (second.get("error"), second.get("rejected"))
    assert second["state"] == "synced", second
    _assert_set_aside_and_standing(ns, second, unit, claims.clone_id(ns.clone))


def test_after_a_failing_restore_read_the_next_sync_sets_the_removal_aside(tmp_path):
    """(ORCH-2517) The restore's read failing once, the next sync with git
    answering sets the removal aside under B — ``claim_held_elsewhere``,
    ``removed`` true — the remote keeping the file and A's mount holding it
    again."""
    from vsdd.state import sync as sync_module

    ns, unit, theirs = _removal_world(tmp_path, "only-this-clone-moved")

    def lay_bound(patch):
        _git_call_fails(patch, sync_module, word="rev-parse",
                        spec=f"{theirs}:{unit}", form=("giterror", 124),
                        caller="_restore_their_versions")

    _first_sync_fails_then_git_answers(ns, unit, lay_bound)


def test_after_a_failing_claims_read_the_next_sync_sets_the_removal_aside(tmp_path):
    """(ORCH-2518) The claim's read failing once, the next sync with git
    answering sets the removal aside under B, the remote keeping the file
    and A's mount holding it again."""
    from vsdd.state import claims_sync

    ns, unit, theirs = _removal_world(tmp_path, "combine")

    def lay_bound(patch):
        _git_call_fails(patch, claims_sync, word="show",
                        spec=_claim_specs(theirs, unit), form=("giterror", 124),
                        caller="_claim_at")

    _first_sync_fails_then_git_answers(ns, unit, lay_bound)


def test_after_a_failing_changed_read_the_next_sync_sets_the_removal_aside(tmp_path):
    """(ORCH-2519) The read of what changed failing once, the next sync with
    git answering sets the removal aside under B, the remote keeping the
    file and A's mount holding it again."""
    ns, unit, _theirs = _removal_world(tmp_path, "combine")

    def lay_bound(patch):
        _changed_between_raises(patch, ValueError("no record"))

    _first_sync_fails_then_git_answers(ns, unit, lay_bound)


def test_the_guards_question_stands_behind_the_claims_read(tmp_path, monkeypatch):
    """(ORCH-2518) The order the guard reads in, held by an answer: the
    claim's read answers and is used as on the base, so the checked
    question of the claim's path is never asked — and a git that cannot
    answer that rev-parse at all moves nothing: the sync answers ok and
    sets the removal aside under B, as on the base. Under the break row
    that asks the question before the read, the fault at the rev-parse is
    met and the sync answers ``failed`` instead."""
    ns, unit, theirs = _removal_world(tmp_path, "combine")
    story = unit.rpartition("/")[2][len("story."):-len(".json")]
    claim_spec = f"{theirs}:{claims.rel(f'story.{story}', CYCLE)}"
    _git_that_cannot_read(monkeypatch, claim_spec)
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, (answer.get("error"), answer.get("rejected"))
    assert answer["state"] == "synced", answer
    entries = _aside_for(answer, unit)
    assert len(entries) == 1, answer.get("aside")
    assert entries[0]["reason"] == "claim_held_elsewhere", entries[0]
    assert entries[0]["theirs_by"] == claims.clone_id(ns.clone), entries[0]
    assert entries[0].get("removed") is True, entries[0]
    assert _remote_show(ns.bare, unit).returncode == 0, "the remote lost the file"


# ------------------------- ORCH-817: the close under a standing claim ----



def test_the_cycles_close_under_a_standing_story_claim(tmp_path):
    """(ORCH-817, played) The ruled withholding stands in 1.0: the claim
    wall learns no exception for the close, so the close's own removal of
    the demo files a story claim of another clone covers is set aside like
    a hand's. The world on real clones: B takes the story of S-1.01, A
    closes the cycle and syncs. Measured on this base (2026-12-06): the
    close ends ``closed`` (its prune took the whole ``demo/<cycle>`` away);
    the sync then answers ok and synced, the covered demo file is set
    aside ``claim_held_elsewhere`` naming B, listed in A's clone record and
    named by ``status`` ``sync_aside``, B's claim file stands, and A's
    mount holds the file again, clean — while the demo file no claim
    covers leaves as the close removed it. B gives the claim up and A
    syncs again: the sync ends synced, pushes nothing and sets nothing
    aside; the record's entry stands (the record's aside is the retention
    repair's to drop, plan team-sync 3.7, WR-team-sync-5), and the restored
    file stands until a removal of its own: A's hand removal of it then
    publishes — the remote and A's mount lose it, nothing set aside. The
    entry's own clearer is then played: the record's entry aged a day past
    ``state.retain_runs_days``, the shipped repair ``team_aside`` answers
    ``done`` with one removed, deletes the kept file under
    ``.factory/local/aside/``, drops the entry from the record, and
    ``status --json`` no longer names ``sync_aside``."""
    from vsdd.state.claims_sync import release_run
    from vsdd.state.cycles import cycle_close

    ns, made = _ready(tmp_path, how_many=2)
    story = made[0]
    b_clone = claims.clone_id(ns.clone)
    covered = f"demo/{CYCLE}/{story}/note.md"
    uncovered = f"demo/{CYCLE}/shared.md"
    for rel in (covered, uncovered):
        target = ns.origin / ".factory" / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("# demo\n", encoding="utf-8")
    _commit_state(ns.origin, "the cycle's demo files")
    published = run_sync(ns.origin, "sync")
    assert published["ok"] is True, (published.get("error"), published.get("aside"))
    assert _remote_show(ns.bare, covered).returncode == 0, "the demo was not published"
    assert _remote_show(ns.bare, uncovered).returncode == 0
    caught = catch_up(ns.clone)
    assert caught["ok"] is True, caught["error"]

    claims._budget_until = 0.0  # B is another process
    taken = claims.take(ns.clone, [(f"story.{story}", CYCLE)], run="r-B",
                        workflow="story", subject=story)
    assert taken["ok"] is True, taken["error"]

    # A closes the cycle and syncs: the close's removal meets B's claim.
    closed = cycle_close(ns.origin, CYCLE, version="1.0.0")
    assert closed["state"] == "closed", (closed["state"], closed["error"])
    assert closed["error"] == "", closed
    assert not (ns.origin / ".factory" / covered).exists(), "the close did not prune"
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, (answer.get("error"), answer.get("rejected"))
    assert answer["state"] == "synced", answer
    _assert_set_aside_and_standing(ns, answer, covered, b_clone)
    # nothing is published under B's claim: the remote's version stands
    assert _remote_show(ns.bare, covered).returncode == 0, "B's claim did not withhold"
    claim_file = f"cycles/{CYCLE}/claims/story.{story}.json"
    assert _remote_show(ns.bare, claim_file).returncode == 0, "B's claim file is gone"
    # the close's own removal publishes where no claim covers the path
    assert _aside_for(answer, uncovered) == [], answer.get("aside")
    assert _remote_show(ns.bare, uncovered).returncode != 0, "the free removal withheld"
    assert not (ns.origin / ".factory" / uncovered).exists()
    # the person's report names the kept-back path
    env = _env(tmp_path)
    status = json.loads(launcher(ns.origin, "status", "--json", env=env).stdout)
    codes = [problem.get("code") for problem in status.get("problems") or []]
    assert "sync_aside" in codes, codes
    listed = [entry for entry in ((status.get("sync") or {}).get("aside") or [])
              if entry.get("path") == covered]
    assert listed and listed[0]["reason"] == "claim_held_elsewhere", status.get("sync")

    # B gives the claim up and A syncs again: the close's removal was
    # already turned in the phase-1 combine, so the sync clears nothing of
    # the tree, and the entry is the retention repair's to drop.
    released = release_run(ns.clone, "r-B")
    assert released == [f"story.{story}@{CYCLE}"], released
    b_sync = run_sync(ns.clone, "sync")
    assert b_sync["ok"] is True, (b_sync.get("error"), b_sync.get("aside"))
    assert _remote_show(ns.bare, claim_file).returncode != 0, "B's release unpublished"
    again = run_sync(ns.origin, "sync")
    assert again["ok"] is True, (again.get("error"), again.get("rejected"))
    assert again["state"] == "synced", again
    assert again["pushed"] == 0, again
    assert _aside_for(again, covered) == [], again.get("aside")
    record = clone_read(ns.origin) or {}
    assert len([entry for entry in record.get("aside") or []
                if entry.get("path") == covered]) == 1, record.get("aside")
    assert _remote_show(ns.bare, covered).returncode == 0
    assert (ns.origin / ".factory" / covered).is_file()

    # what clears the restored file: a removal of its own, now that no
    # claim covers it at the fetched head
    _remove_by_hand(ns.origin, covered)
    third = run_sync(ns.origin, "sync")
    assert third["ok"] is True, (third.get("error"), third.get("rejected"))
    assert third["state"] == "synced", third
    assert _aside_for(third, covered) == [], third.get("aside")
    assert _remote_show(ns.bare, covered).returncode != 0
    assert not (ns.origin / ".factory" / covered).exists()

    # what clears the record's own entry: the retention repair. The entry
    # is aged a day past ``state.retain_runs_days`` (through the public
    # ``clone_update``), then the shipped repair runs the way
    # tests/unit/test_team_sync_report.py runs it: it deletes the kept
    # file, drops the entry from the record, and the person's status stops
    # naming ``sync_aside`` (plan team-sync 3.7, WR-team-sync-5).
    import time

    from vsdd.state import status_team
    from vsdd.state.clone import clone_update, retention_days

    record = clone_read(ns.origin) or {}
    listed = [entry for entry in record.get("aside") or []
              if entry.get("path") == covered]
    assert len(listed) == 1, record.get("aside")
    kept_relative = str(listed[0].get("kept", ""))
    kept_file = Path(ns.origin) / ".factory" / kept_relative
    assert kept_relative.startswith("local/aside/"), kept_relative
    assert kept_file.is_file(), kept_file
    aged = time.strftime(
        "%Y-%m-%dT%H:%M:%SZ",
        time.gmtime(time.time() - (retention_days(ns.origin) + 1) * 86400.0),
    )

    def age_the_entry(rec: dict) -> None:
        for entry in rec.get("aside") or []:
            if entry.get("path") == covered and entry.get("kept") == kept_relative:
                entry["at"] = aged

    clone_update(ns.origin, age_the_entry)
    repairs = {repair.id: repair for repair in status_team.REPAIRS}
    answer = repairs["team_aside"].run(ns.origin, {})
    assert answer["state"] == "done", answer
    assert answer["removed"] == 1, answer
    record = clone_read(ns.origin) or {}
    assert [entry for entry in record.get("aside") or []
            if entry.get("path") == covered] == [], record.get("aside")
    assert not kept_file.exists(), kept_file
    status = json.loads(launcher(ns.origin, "status", "--json", env=env).stdout)
    codes = [problem.get("code") for problem in status.get("problems") or []]
    assert "sync_aside" not in codes, codes


# ------------------------------------------ ORCH-713: the switch's refusal ----

#: M-SWITCH for state.push, word for word (claims.m_switch's form).
REFUSAL = ("team use cannot be turned on while state.push is false. "
           "In your own terminal: vsdd config set state.push true")

#: The address a team's delivery host serves; git's insteadOf rewrite puts
#: the bare repository under it, so no test reaches a network host.
SERVED_W4 = "git@github.com:vsdd-factory/switch.git"


def _git(root, *args) -> sp.CompletedProcess:
    return sp.run(["git", *args], cwd=root, check=True, capture_output=True, text=True)


def _w4(tmp_path, *, mode: str = "pr"):
    """The world W4 of the fork's play: a project with a remote on a served
    address, ``delivery.mode`` ``mode`` (``pr`` in W4) and ``delivery.ci``
    required, set by a person's ``vsdd config set``. Answers ``(root, bare,
    env)``."""
    top = Path(tmp_path) / "w4"
    root = make_project(top, remote=True)
    bare = top / "remote.git"
    _git(root / ".factory", "push", "origin", F)
    _git(root, "remote", "set-url", "origin", SERVED_W4)
    _git(root, "config", f"url.{bare}.insteadOf", SERVED_W4)
    env = _env(tmp_path)
    for key, value in (("delivery.mode", mode), ("delivery.ci", "required")):
        code, out = person(root, "config", "set", key, value, env=env)
        assert code == 0, out
    return root, bare, env


def _words(text: str) -> str:
    return " ".join(str(text).split())


def test_w4_status_fix_refuses_the_switch_and_pushes_nothing(tmp_path):
    """The world W4 through the person's terminal: ``vsdd config set
    state.push false``, ``vsdd config set team.enabled true``, ``vsdd
    status --fix``: exit 1 with the refusal's sentence, the remote's state
    branch where it was, no clone record written as switched. With
    ``state.push`` set back to true the same switch succeeds. Red on the
    base (exit 0, 'the sync ended synced', the state branch pushed)."""
    root, bare, env = _w4(tmp_path)
    before = _remote_head(bare)
    for key, value in (("state.push", "false"), ("team.enabled", "true")):
        code, out = person(root, "config", "set", key, value, env=env)
        assert code == 0, out
    code, out = person(root, "status", "--fix", env=env)
    assert code == 1, out
    assert _words(f"team_sync: failed the sync ended refused: {REFUSAL}") in _words(out), out
    assert _remote_head(bare) == before, "the refused switch pushed the state branch"
    record = clone_read(root)
    assert record is None or record.get("how") != "switched", record
    # the way on is in the sentence
    code, out = person(root, "config", "set", "state.push", "true", env=env)
    assert code == 0, out
    code, out = person(root, "status", "--fix", env=env)
    assert code == 0, out
    assert "team_sync: done the sync ended synced" in _words(out), out
    assert "state.push is false" not in out
    record = clone_read(root) or {}
    assert record.get("how") == "switched", record
    assert _remote_head(bare) != before, "the switch did not push"
    published = _remote_show(bare, "factory.toml").stdout
    assert "enabled = true" in published, published


def test_w4_the_real_sync_refuses_the_switch(tmp_path):
    """The world W4 through the real sync in process: ``refused`` with the
    sentence, nothing pushed, no clone record. Red on the base."""
    root, bare, _env_ = _w4(tmp_path)
    before = _remote_head(bare)
    set_keys(root, "state", push=False)
    set_keys(root, "team", enabled=True)
    answer = run_sync(root, "sync")
    assert answer["state"] == "refused", answer
    assert answer["ok"] is False, answer
    assert answer["error"] == REFUSAL, answer["error"]
    assert _remote_head(bare) == before
    assert clone_read(root) is None


def test_the_state_push_refusal_is_the_first(tmp_path):
    """The refusal's place is the first: with ``delivery.mode`` local AND
    ``state.push`` false the sentence names state.push; with state.push
    true again the mode's refusal answers as today. Red on the base (the
    mode's sentence)."""
    root, bare, _env_ = _w4(tmp_path, mode="local")
    before = _remote_head(bare)
    set_keys(root, "state", push=False)
    set_keys(root, "team", enabled=True)
    answer = run_sync(root, "sync")
    assert answer["state"] == "refused", answer
    assert answer["error"] == REFUSAL, answer["error"]
    assert "delivery.mode" not in answer["error"]
    set_keys(root, "state", push=True)
    answer = run_sync(root, "sync")
    assert answer["state"] == "refused", answer
    assert "delivery.mode is not pr" in answer["error"], answer["error"]
    assert "vsdd config set delivery.mode pr" in answer["error"], answer["error"]
    assert _remote_head(bare) == before
    assert clone_read(root) is None


def test_the_four_refusals_answer_as_today_and_in_their_order(tmp_path):
    """With ``state.push`` true, or absent from the mapping (absent means
    true: a project that never set it is not refused), switch_refusal
    answers today's four in today's order — mode, then ci, then the hub —
    and ``""`` when every need is met; state.push false is refused before
    each of them."""
    from vsdd.config import load as load_config
    from vsdd.state.claims_sync import switch_refusal

    root, _bare, _env_ = _w4(tmp_path)
    cfg = dict(getattr(load_config(root / ".factory" / "factory.toml"), "data", {}))
    never_set = {key: value for key, value in cfg.items() if key != "state"}
    assert switch_refusal(root, never_set) == ""
    assert switch_refusal(root, {**cfg, "state": {}}) == ""
    assert switch_refusal(root, {**cfg, "state": {"push": True}}) == ""
    rows = (
        ({"mode": "local", "ci": "required"}, {}, "delivery.mode is not pr"),
        ({"mode": "pr", "ci": "none"}, {}, "delivery.ci is not required"),
        ({"mode": "local", "ci": "none"}, {}, "delivery.mode is not pr"),
        ({"mode": "pr", "ci": "required"}, {"layout": "hub"}, "the project is a hub"),
    )
    for delivery, project, cause in rows:
        world = {**never_set, "delivery": {**(cfg.get("delivery") or {}), **delivery},
                 "project": {**(cfg.get("project") or {}), **project}}
        assert cause in switch_refusal(root, world), (delivery, project)
        assert cause in switch_refusal(root, {**world, "state": {"push": True}})
        assert switch_refusal(root, {**world, "state": {"push": False}}) == REFUSAL


def test_state_push_false_with_team_never_on_answers_as_on_the_base(tmp_path):
    """state.push false while team use is never turned on: no switch is
    asked, nothing names state.push, the push is ``off`` and the remote's
    state branch does not move — as on the base."""
    from vsdd.state import commits

    root, bare, env = _w4(tmp_path)
    before = _remote_head(bare)
    code, out = person(root, "config", "set", "state.push", "false", env=env)
    assert code == 0, out
    code, out = person(root, "status", "--fix", env=env)
    assert code == 0, out
    assert "state.push is false" not in out, out
    assert "cannot be turned on" not in out, out
    result = commits.push(root)
    assert result["state"] == "off", result
    assert _remote_head(bare) == before
    assert clone_read(root) is None


def test_on_the_team_first_state_push_false_still_syncs_and_a_joiner_joins(tmp_path):
    """The refusal bites at the switch alone. A clone ALREADY ON THE TEAM
    (its record says switched) that then sets state.push false syncs and
    publishes it (P7, WR-team-core-9: team beats state.push off); a clone
    that JOINS that team — the remote has team use on, and its shared
    factory.toml says state.push false — is not judged by the switch's row:
    it mounts by the real init as the agent runs it (the landed join row),
    its record says joined, and its sync ends synced. As on the base."""
    from tests.unit._fresh_repo import cli

    ns = pair(tmp_path)
    switched = run_sync(ns.origin, "sync")
    assert switched["ok"] is True, switched["error"]
    assert (clone_read(ns.origin) or {}).get("how") == "switched"
    set_keys(ns.origin, "state", push=False)
    after = run_sync(ns.origin, "sync")
    assert after["ok"] is True and after["state"] == "synced", after
    assert "state.push" not in after["error"]
    shared = _remote_show(ns.bare, "factory.toml").stdout
    assert "push = false" in shared and "enabled = true" in shared, shared
    # B takes the team's head in, then joins by the real init
    _git(ns.clone, "fetch", "-q", "upstream")
    code, data, err = cli(ns.clone, "init", "--auto-allow", "off", tty=False,
                          caller="agent-test")
    assert code == 0, (data, err)
    assert (clone_read(ns.clone) or {}).get("how") == "joined", clone_read(ns.clone)
    joined = run_sync(ns.clone, "sync")
    assert joined["ok"] is True and joined["state"] == "synced", joined
    assert "state.push" not in joined["error"]
    assert (clone_read(ns.clone) or {}).get("how") == "joined", clone_read(ns.clone)
