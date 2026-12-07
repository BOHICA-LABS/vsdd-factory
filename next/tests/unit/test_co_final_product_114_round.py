"""The close-out round co-final-product-114 (2026-12-06):
co-final-product-79-C2-2, ``status_claims.problems`` — after this clone
takes a lost claim back, ``vsdd status`` still prints ``[claim_lost] the
claim for <scope> of <cycle> is held by another clone`` beside its own
``Yours:`` line for that same claim, and ``vsdd status --fix`` leaves the
line standing (measured on the base, commit 4b3f6845, by this file's red
run: the first plain status carried ``[claim_lost] the claim for
story.S-1.01 of 1.0 is held by another clone (...)`` while the Claims
block read ``Yours: story.S-1.01 of 1.0``).

The fix under test: a remembered loss whose scope and cycle the claims'
own reader (:func:`vsdd.state.claims.read`) says this clone now holds is
not told — the take-over in ``claims.py`` is not touched, and the record
keeps ``lost`` as the last ten losses a sync reported
(``rewrite/spec/records/work-claim.md``, read and unchanged: not on this
round's lines, and its sentences stay true — status still reads the
losses, each one this clone does not hold). The words are never few where
a fault stands: a loss whose claim record cannot be read, names no
holder, or names another clone keeps today's line word for word, plain
and in ``--json``; no claim text, exit code or JSON key moves.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.unit._fresh_repo import launcher
from tests.unit._team_claims import CYCLE, catch_up, stories
from tests.unit._team_repo import no_person_environment  # noqa: F401 - autouse
from tests.unit.test_team_claims_hold import _pair
from vsdd.state import claims
from vsdd.state.claims_sync import flush_row
from vsdd.state.handoff import release as release_claim
from vsdd.state.sync import sync as run_sync


@pytest.fixture(autouse=True)
def _fresh_budget(monkeypatch):
    monkeypatch.setattr(claims, "_budget_until", 0.0)
    monkeypatch.delenv("VSDD_CALLER", raising=False)


# ------------------------------------------------------------- helpers ----


def _env(tmp_path) -> dict:
    """A scratch home for every launcher call; no bytecode under the tree."""
    home = Path(tmp_path) / "home"
    home.mkdir(exist_ok=True)
    return {"HOME": str(home), "PYTHONDONTWRITEBYTECODE": "1"}


def _write_unit(root, story: str, probe: str) -> None:
    from vsdd.state.cycles import closure_update

    closure_update(root, CYCLE, "story", story,
                   lambda record: record.__setitem__("probe", probe))


def _a_lost_two_claims(tmp_path):
    """A held story.S-1.01 and the standing spec claim, both published;
    B took both over ([T-TAKEOVER]); A's next sync remembered both
    losses in the flush row (the landed play of
    test_team_claims_hold.py::test_a_taken_over_claim_is_lost_...,
    doubled; the story's play is the 79 round's, unit written before
    A's sync). Answers ``(ns, story)``."""
    story = "S-1.01"
    ns = _pair(tmp_path)
    stories(ns, 1)
    taken = claims.take(ns.origin, [(f"story.{story}", CYCLE)], run="r-A",
                        workflow="story", subject=story)
    assert taken["ok"] is True, taken["error"]
    spec = claims.take(ns.origin, [("spec", claims.STANDING)], run="",
                       workflow="spec")  # a person's claim: no sync releases it
    assert spec["ok"] is True, spec["error"]
    _write_unit(ns.origin, story, "A first")
    first = run_sync(ns.origin, "sync")
    assert first["ok"] is True, (first.get("error"), first.get("rejected"))
    caught = catch_up(ns.clone)
    assert caught["ok"] is True, caught["error"]
    claims._budget_until = 0.0  # a person's command on B: a fresh process
    over_spec = claims.takeover(ns.clone, "spec", claims.STANDING, note="to B")
    assert over_spec["ok"] is True, over_spec["error"]
    claims._budget_until = 0.0
    over = claims.takeover(ns.clone, f"story.{story}", CYCLE, note="the take-over")
    assert over["ok"] is True, over["error"]
    answer = run_sync(ns.origin, "sync")
    assert answer["ok"] is True, (answer.get("error"), answer.get("rejected"))
    remembered = {(entry["scope"], entry["cycle"])
                  for entry in flush_row(ns.origin).get("lost", [])}
    assert (f"story.{story}", CYCLE) in remembered, answer
    assert ("spec", claims.STANDING) in remembered, answer
    return ns, story


def _take_story_back(ns, story: str) -> None:
    """What ``vsdd claim take story.S-1.01 --cycle 1.0`` runs
    (state/cmd_claim.py: the claim sync, then the take-over)."""
    run_sync(ns.origin, "claim")
    back = claims.takeover(ns.origin, f"story.{story}", CYCLE,
                           note="taking it back")
    assert back["ok"] is True, back["error"]
    mine = claims.read(ns.origin, CYCLE, f"story.{story}") or {}
    holder = (mine.get("holder") or {}).get("clone", "")
    assert holder and holder == claims.clone_id(ns.origin), mine


def _remember_extra_loss(ns, entry: dict) -> None:
    """One more loss remembered in A's flush row, the way the sync's own
    writer lays one in (:func:`write_flush_row`)."""
    from vsdd.state.claims_sync import write_flush_row

    written = write_flush_row(
        ns.origin, lambda row: row.setdefault("lost", []).insert(0, entry))
    assert written is not None


def _set_lost_holder(ns, scope: str, holder: str) -> None:
    """Rewrite the ``holder`` of one remembered loss in the flush row."""
    from vsdd.state.claims_sync import write_flush_row

    def mutate(row: dict) -> None:
        for entry in row.get("lost", []):
            if entry.get("scope") == scope:
                entry["holder"] = holder

    assert write_flush_row(ns.origin, mutate) is not None


def _blank_mounted_holder(root, story: str) -> None:
    """Set ``holder.clone`` of the mounted claim to ``""`` — a record the
    claim's schema takes (it sets no minimum on the id)."""
    path = claims.claim_path(root, CYCLE, f"story.{story}")
    record = json.loads(path.read_text(encoding="utf-8"))
    record["holder"]["clone"] = ""
    path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")


def _forget_this_clone(root) -> None:
    """Take the clone record away: the claims reader answers ``''`` for
    this clone's id."""
    record = Path(root) / ".factory" / "local" / "clone.json"
    record.unlink()


def _claim_lost_lines(out: str) -> list[str]:
    return [line for line in out.splitlines()
            if line.lstrip().startswith("[claim_lost]")]


def _story_line(story: str) -> str:
    return f"the claim for story.{story} of {CYCLE} is held by another clone"


# -------------------------------------- co-final-product-79-C2-2: the skip ----


def test_a_claim_taken_back_is_not_told_as_held_by_another_clone(tmp_path):
    """The finding's play through the shipped launcher: A takes the story
    back (what ``vsdd claim take`` runs), syncs, and reads
    ``vsdd status``, ``vsdd status --fix`` and ``vsdd status`` again. The
    claim the Claims section lists as Yours gains no ``claim_lost`` line
    in any of the answers, plain or ``--json``; the loss another clone
    still keeps (spec, held by B) is told exactly as today."""
    story = "S-1.01"
    ns, story = _a_lost_two_claims(tmp_path)
    _take_story_back(ns, story)
    done = run_sync(ns.origin, "sync")
    assert done["ok"] is True, (done.get("error"), done.get("rejected"))

    plain = launcher(ns.origin, "status", env=_env(tmp_path))
    assert plain.returncode == 0, (plain.stdout[-600:], plain.stderr[-600:])
    out = plain.stdout
    assert f"Yours: story.{story} of {CYCLE} " in out, out
    lost = _claim_lost_lines(out)
    assert lost, out
    assert all(_story_line(story) not in line for line in lost), out
    spec_held = [line for line in lost if "the claim for spec of" in line
                 and "is held by another clone (" in line]
    assert len(spec_held) == 1, out
    # B's own take-over of spec traces in the taken_from problem, as today
    assert any("the claim for spec of" in line
               and "was taken from this clone" in line for line in lost), out
    remedies = [line for line in out.splitlines()
                if line.lstrip().startswith("Fix:")
                and "vsdd claim take takes one over" in line]
    assert len(remedies) == 1, out
    # nowhere else in the answer either (the briefing block included)
    assert _story_line(story) not in out, out

    # the base's own remedy run: --fix (team_sync done, flush done), then
    # the status again — the taken-back claim is still not told
    fix = launcher(ns.origin, "status", "--fix", env=_env(tmp_path))
    assert fix.returncode == 0, (fix.stdout[-600:], fix.stderr[-600:])
    after = launcher(ns.origin, "status", env=_env(tmp_path))
    assert after.returncode == 0, (after.stdout[-600:], after.stderr[-600:])
    assert f"Yours: story.{story} of {CYCLE} " in after.stdout, after.stdout
    after_lost = _claim_lost_lines(after.stdout)
    assert all(_story_line(story) not in line
               for line in after_lost), after.stdout
    assert any("the claim for spec of" in line
               and "is held by another clone (" in line
               for line in after_lost), after.stdout

    # --json lists the same single held-elsewhere loss, and the story
    # under this clone
    js = launcher(ns.origin, "status", "--json", env=_env(tmp_path))
    assert js.returncode == 0, (js.stdout[-600:], js.stderr[-600:])
    answer = json.loads(js.stdout)
    held_json = [p for p in answer.get("problems", [])
                 if p.get("code") == "claim_lost"
                 and "is held by another clone" in p.get("text", "")]
    assert len(held_json) == 1, answer.get("problems")
    assert "the claim for spec of" in held_json[0]["text"], held_json
    mine = [entry for entry in answer.get("work_claims", [])
            if entry.get("scope") == f"story.{story}"
            and entry.get("cycle") == CYCLE]
    assert mine and mine[0]["mine"] is True, answer.get("work_claims")


def test_a_loss_whose_record_does_not_read_keeps_its_line(tmp_path):
    """The narrow words: the spec claim's file in A's mount does not read
    — the claims reader gives no plain answer, so the remembered loss
    keeps today's ``claim_lost`` line (never fewer words on a fault), and
    the ``claim_unreadable`` problem stands beside it, word for word."""
    ns, _story = _a_lost_two_claims(tmp_path)
    path = claims.claim_path(ns.origin, claims.STANDING, "spec")
    path.write_text("{oops", encoding="utf-8")
    plain = launcher(ns.origin, "status", env=_env(tmp_path))
    assert plain.returncode == 0, (plain.stdout[-600:], plain.stderr[-600:])
    lost = _claim_lost_lines(plain.stdout)
    assert any("the claim for spec of" in line for line in lost), plain.stdout
    assert any("is held by another clone (" in line for line in lost), plain.stdout
    unreadable = [line for line in plain.stdout.splitlines()
                  if line.lstrip().startswith("[claim_unreadable]")]
    assert len(unreadable) == 1, plain.stdout
    assert "spec.json" in unreadable[0] and "does not read" in unreadable[0], \
        plain.stdout


# ---------------------- co-final-product-114-C1-1: the skip, narrowed ----


def test_a_loss_with_a_scope_that_is_no_string_keeps_its_line(tmp_path):
    """A remembered loss whose scope is not a string — a ``"scope": null``
    in ``.factory/local/claims.json`` — is told exactly as the base told
    it (``the claim for None of 1.0 is held by another clone (B)``), the
    ``claim_unreadable`` line of the same answer stands beside it, and no
    ``section_failed`` appears for the claims section: the reader's plain
    answer is never asked for a scope that does not parse."""
    ns, _story = _a_lost_two_claims(tmp_path)
    path = claims.claim_path(ns.origin, claims.STANDING, "spec")
    path.write_text("{oops", encoding="utf-8")
    _remember_extra_loss(ns, {"scope": None, "cycle": CYCLE, "holder": "B"})

    plain = launcher(ns.origin, "status", env=_env(tmp_path))
    assert plain.returncode == 0, (plain.stdout[-600:], plain.stderr[-600:])
    out = plain.stdout
    assert "the claim for None of 1.0 is held by another clone (B)" in out, out
    lost = _claim_lost_lines(out)
    assert any("the claim for spec of" in line for line in lost), out
    unreadable = [line for line in out.splitlines()
                  if line.lstrip().startswith("[claim_unreadable]")]
    assert len(unreadable) == 1, out
    assert "the claims section's problems raised" not in out, out


def test_a_loss_when_this_clone_names_no_id_keeps_its_line(tmp_path):
    """No readable clone record (``clone_id`` answers ``""``) and a claim
    whose ``holder.clone`` is the empty string — a record the schema
    takes: the loss is still told, as the base told it (``... is held by
    another clone (no clone)``). An empty id on either side is never the
    claims reader's plain yes."""
    ns, story = _a_lost_two_claims(tmp_path)
    _set_lost_holder(ns, f"story.{story}", "")
    _blank_mounted_holder(ns.origin, story)
    _forget_this_clone(ns.origin)

    plain = launcher(ns.origin, "status", env=_env(tmp_path))
    assert plain.returncode == 0, (plain.stdout[-600:], plain.stderr[-600:])
    out = plain.stdout
    lost = _claim_lost_lines(out)
    assert (f"the claim for story.{story} of {CYCLE} "
            f"is held by another clone (no clone)") in out, out
    assert any("the claim for spec of" in line
               and "is held by another clone (" in line for line in lost), out


def test_a_claim_released_by_its_holder_is_still_told_as_held(tmp_path):
    """The holder of the taken-over claim gives it up (what
    ``vsdd claim release`` runs), A's sync takes the removal in, and the
    claims reader answers ``None`` for the scope: the remembered loss is
    still told word for word as the row recorded it — an absent record is
    not this clone's holding."""
    ns, story = _a_lost_two_claims(tmp_path)
    row = flush_row(ns.origin)
    holder = next(entry["holder"] for entry in row["lost"]
                  if entry.get("scope") == f"story.{story}"
                  and entry.get("cycle") == CYCLE)
    claims._budget_until = 0.0  # a person's command on B: a fresh process
    given_up = release_claim(ns.clone, f"story.{story}", CYCLE)
    assert given_up.get("ok") is True, given_up
    done = run_sync(ns.origin, "sync")
    assert done["ok"] is True, (done.get("error"), done.get("rejected"))
    assert claims.read(ns.origin, CYCLE, f"story.{story}") is None, done

    plain = launcher(ns.origin, "status", env=_env(tmp_path))
    assert plain.returncode == 0, (plain.stdout[-600:], plain.stderr[-600:])
    lost = _claim_lost_lines(plain.stdout)
    assert any(f"the claim for story.{story} of {CYCLE} "
               f"is held by another clone ({holder})" in line
               for line in lost), plain.stdout
    assert any("the claim for spec of" in line for line in lost), plain.stdout
