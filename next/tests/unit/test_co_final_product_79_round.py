"""The close-out round co-final-product-79 (2026-12-06): the plain answers
of the team sync name what was set aside (ORCH-816), played through the
shipped launcher on two real clones of one bare repository, the real
claims and the real take-over — the landed shape of
tests/unit/test_fix_claims_removal_switch.py.

ORCH-816, ``cmd_sync._reply`` and ``status_team.problems``: a person who
does not ask for JSON is told the count of what a sync set aside and never
the path, and the fix the status names (``vsdd status --fix``) leaves the
entry standing — on the base, the whole answer of the sync that set a file
aside is the one line ``sync: synced``, and ``vsdd status --fix`` answers
``team_aside: nothing`` for a fresh entry, the next status printing the
same problem with the same fix (measured on the base, commit 5ab7e497, by
this file's red run: the plain ``sync`` carried no ``aside:`` line, the
``sync_aside`` problem named no path, and the ``--fix`` answered nothing).

The fix under test: the plain answer of ``vsdd sync`` gains one line per
set-aside entry of that sync — the path, the reason in words (``held by
<holder>``; ``a removal`` where this clone's version was none, a removal's
kept copy being an empty file, the marker the tree writes since ORCH-776
and fix-claims-removal-switch-C1-1 named) — and where the kept copy lies;
and the ``sync_aside`` problem names the paths (the first three beside the
count) with a fix line that says what in fact clears an entry: measured on
the base, the entry stands until the retention ends (``vsdd status --fix``
then removes the kept copy and drops it), and nothing typed at ``--fix``
clears a fresh one. The JSON answers do not move.

And the fix line tells the truth where the truth is narrower: under
another clone's standing claim (the entry's reason ``claim_held_elsewhere``)
a kept copy restored by hand is set aside again at the next sync — measured
here by playing the restore — and ``vsdd claim take`` is the way back; no
sentence recommends a hand restore, which the play shows keeps nothing.
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import pytest

from tests.unit._fresh_repo import launcher
from tests.unit._team_claims import CYCLE, _commit_state, catch_up, stories
from tests.unit._team_repo import no_person_environment  # noqa: F401 - autouse
from tests.unit.test_team_claims_hold import _pair
from vsdd.state import claims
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


def _remove_by_hand(root, rel: str) -> None:
    """A removal committed in the mount by hand, as the finding's play
    made it (no command of the product removes such a path)."""
    (Path(root) / ".factory" / rel).unlink()
    _commit_state(root, "a removal made by hand")


def _a_held_then_b_took_over(tmp_path, story: str):
    """A held the story and published its unit; B took the claim over
    ([T-TAKEOVER]); A has not fetched since."""
    ns = _pair(tmp_path)
    stories(ns, 1)
    taken = claims.take(ns.origin, [(f"story.{story}", CYCLE)], run="r-A",
                        workflow="story", subject=story)
    assert taken["ok"] is True, taken["error"]
    _write_unit(ns.origin, story, "A first")
    first = run_sync(ns.origin, "sync")
    assert first["ok"] is True, (first.get("error"), first.get("rejected"))
    caught = catch_up(ns.clone)
    assert caught["ok"] is True, caught["error"]
    claims._budget_until = 0.0  # a person's command on B: a fresh process
    over = claims.takeover(ns.clone, f"story.{story}", CYCLE, note="the take-over")
    assert over["ok"] is True, over["error"]
    return ns


def _unit_of(story: str) -> str:
    return f"cycles/{CYCLE}/units/story.{story}.json"


def _flat_of(path: str) -> str:
    """The kept copy's file name: the path flattened as
    ``_write_aside_files`` flattens it, under the entry's own folder."""
    return f"00-{path.replace('/', '_')}"


def _assert_entry_line(line: str, *, unit: str, holder: str, removal: bool) -> None:
    """The one plain ``aside:`` line: the path, the reason in words and
    where the kept copy lies (the folder named by both heads, the entry's
    own flattened name)."""
    reason = f"a removal, held by {holder}" if removal else f"held by {holder}"
    pattern = (
        r"^aside: " + re.escape(unit) +
        r" \(" + re.escape(reason) + r"\): kept at \.factory/local/aside/"
        r"[0-9a-f]{12}-[0-9a-f]{12}/" + re.escape(_flat_of(unit)) + r"$"
    )
    assert re.match(pattern, line), line


def _assert_status_names_the_problem(out: str, *, unit: str) -> None:
    """The plain ``vsdd status``: the ``sync_aside`` problem names the path
    beside the count, and its fix line says what in fact clears an entry —
    the retention, and nothing typed at ``--fix`` before then."""
    assert f"[sync_aside] the clone record lists 1 aside entries: {unit}" in out, out
    fix_lines = [line for line in out.splitlines() if "Fix:" in line
                 and ("aside" in line or "retention" in line)]
    assert fix_lines, out
    assert "retention" in fix_lines[0], out
    assert "vsdd status --fix" in fix_lines[0], out


# ---------------------------------------- ORCH-816: the words of the sync ----


def test_a_modification_set_aside_is_named_by_the_plain_answers(tmp_path):
    """The base's own play: A modifies the unit of a story whose claim B
    took over, and syncs through the shipped launcher. The plain answer
    carries one ``aside:`` line — the path, held by B, the kept copy —
    beside ``sync: synced``; ``vsdd status`` names the path in the
    ``sync_aside`` problem; and ``vsdd status --fix`` answers
    ``team_aside: nothing`` for the fresh entry, the problem standing
    after it (the measured gap ORCH-816 names). Red on the base."""
    story = "S-1.01"
    unit = _unit_of(story)
    ns = _a_held_then_b_took_over(tmp_path, story)
    holder = claims.clone_id(ns.clone)
    _write_unit(ns.origin, story, "A second")
    _commit_state(ns.origin, "A modifies the unit under B's claim")

    done = launcher(ns.origin, "sync", env=_env(tmp_path))
    assert done.returncode == 0, (done.stdout[-600:], done.stderr[-600:])
    lines = done.stdout.splitlines()
    assert lines[0] == "sync: synced", done.stdout
    aside_lines = [line for line in lines if line.startswith("aside: ")]
    assert len(aside_lines) == 1, done.stdout
    _assert_entry_line(aside_lines[0], unit=unit, holder=holder, removal=False)

    status = launcher(ns.origin, "status", env=_env(tmp_path))
    assert status.returncode == 0, (status.stdout[-600:], status.stderr[-600:])
    _assert_status_names_the_problem(status.stdout, unit=unit)

    # the fix the base named changes nothing while the entry is fresh:
    # ``team_aside: nothing``, and the problem stands after the run
    fix = launcher(ns.origin, "status", "--fix", env=_env(tmp_path))
    assert fix.returncode == 0, (fix.stdout[-600:], fix.stderr[-600:])
    assert "team_aside" in fix.stdout and "nothing" in fix.stdout, fix.stdout
    after = launcher(ns.origin, "status", env=_env(tmp_path))
    assert after.returncode == 0, (after.stdout[-600:], after.stderr[-600:])
    assert f"[sync_aside] the clone record lists 1 aside entries: {unit}" in after.stdout, \
        after.stdout


def test_a_removal_set_aside_is_named_a_removal_by_the_plain_answers(tmp_path):
    """The finding's play: B took A's story over; A removes the held
    story's unit by a commit in its mount and syncs through the shipped
    launcher. The plain answer's ``aside:`` line says ``a removal``, names
    the holder and the kept copy — a removal's kept copy is an empty file,
    the tree's own marker (fix-claims-removal-switch-C1-1) — and the
    ``sync_aside`` problem names the path. Red on the base."""
    story = "S-1.01"
    unit = _unit_of(story)
    ns = _a_held_then_b_took_over(tmp_path, story)
    holder = claims.clone_id(ns.clone)
    _remove_by_hand(ns.origin, unit)

    done = launcher(ns.origin, "sync", env=_env(tmp_path))
    assert done.returncode == 0, (done.stdout[-600:], done.stderr[-600:])
    lines = done.stdout.splitlines()
    assert lines[0] == "sync: synced", done.stdout
    aside_lines = [line for line in lines if line.startswith("aside: ")]
    assert len(aside_lines) == 1, done.stdout
    _assert_entry_line(aside_lines[0], unit=unit, holder=holder, removal=True)

    status = launcher(ns.origin, "status", env=_env(tmp_path))
    assert status.returncode == 0, (status.stdout[-600:], status.stderr[-600:])
    _assert_status_names_the_problem(status.stdout, unit=unit)


def test_a_hand_restore_under_a_standing_claim_is_set_aside_again(tmp_path):
    """ORCH-816, the restore play: A's modification of a unit whose claim B
    took over is set aside; A copies the kept copy back over the path,
    commits, and syncs through the shipped launcher. The play measured on
    this tree (and by the round's check): the sync answers ``sync: synced``
    and sets the restored copy aside again — a second ``aside:`` line, the
    mount keeping the remote's version — so a hand restore keeps nothing
    while the claim stands. ``vsdd status`` then shows both entries and a
    fix line whose words say so: a copy restored by hand is set aside again
    while the other clone's claim holds, and ``vsdd claim take`` is the way
    back; no Fix line recommends the hand restore."""
    story = "S-1.01"
    unit = _unit_of(story)
    ns = _a_held_then_b_took_over(tmp_path, story)
    holder = claims.clone_id(ns.clone)
    _write_unit(ns.origin, story, "A second")
    _commit_state(ns.origin, "A modifies the unit under B's claim")
    done = launcher(ns.origin, "sync", env=_env(tmp_path))
    assert done.returncode == 0, (done.stdout[-600:], done.stderr[-600:])
    assert sum(1 for line in done.stdout.splitlines() if line.startswith("aside: ")) == 1, \
        done.stdout

    from vsdd.state.clone import clone_read

    entry = clone_read(ns.origin)["aside"][0]
    kept = Path(ns.origin) / ".factory" / entry["kept"]
    unit_file = Path(ns.origin) / ".factory" / unit
    shutil.copyfile(kept, unit_file)
    assert json.loads(unit_file.read_text(encoding="utf-8"))["probe"] == "A second"
    _commit_state(ns.origin, "A restores the kept copy by hand")

    done = launcher(ns.origin, "sync", env=_env(tmp_path))
    assert done.returncode == 0, (done.stdout[-600:], done.stderr[-600:])
    lines = done.stdout.splitlines()
    assert lines[0] == "sync: synced", done.stdout
    aside_lines = [line for line in lines if line.startswith("aside: ")]
    assert len(aside_lines) == 1, done.stdout  # the restore is set aside again
    _assert_entry_line(aside_lines[0], unit=unit, holder=holder, removal=False)
    # the mount keeps the remote's version: the restore kept nothing
    assert json.loads(unit_file.read_text(encoding="utf-8"))["probe"] == "A first"

    status = launcher(ns.origin, "status", env=_env(tmp_path))
    assert status.returncode == 0, (status.stdout[-600:], status.stderr[-600:])
    out = status.stdout
    assert f"[sync_aside] the clone record lists 2 aside entries: {unit}, {unit}" in out, out
    at = next(index for index, line in enumerate(out.splitlines()) if "[sync_aside]" in line)
    aside_fix = out.splitlines()[at + 1]
    assert "Fix:" in aside_fix, out
    assert "set aside again" in aside_fix, out
    assert "vsdd claim take" in aside_fix, out
    for line in (line for line in out.splitlines() if "Fix:" in line):
        assert "restore the kept copy" not in line, out


# ------------------- co-final-product-79-C2-1: the two branches of the problem ----


def _record_with_asides(tmp_path, reasons):
    """A clone record that lists one aside entry a reason, written the way
    tests/unit/test_team_sync_report.py writes its record: the status reads
    it through ``collect``, which cuts each list to five beside its
    ``_more`` count."""
    from vsdd.state.clone import CLONE_CAP
    from vsdd.state.store import state_dir_of, write_record

    root = tmp_path / "proj"
    root.mkdir()
    (root / ".factory" / "local").mkdir(parents=True)
    record = {
        "schema": 1,
        "id": "0123456789abcdef",
        "label": "lab",
        "created": "2026-11-30T00:00:00Z",
        "how": "joined",
        "sync": {
            "state": "synced",
            "at": "2026-11-30T00:00:00Z",
            "remote_head": "a" * 40,
            "ahead": 0,
            "unpublished": [],
            "unknown": [],
            "error": "",
        },
        "aside": [
            {"path": f"p{index}", "kept": f"local/aside/{index}", "reason": reason,
             "theirs_by": "t", "at": "2026-11-30T00:00:00Z"}
            for index, reason in enumerate(reasons)
        ],
        "settled": [],
    }
    write_record(state_dir_of(root) / "local" / "clone.json", record, cap=CLONE_CAP,
                 schema="clone")
    return root


def _aside_problem_of(root) -> dict:
    from vsdd.state import status_team

    key = status_team.collect(root, {})["sync"]
    found = [one for one in status_team.problems(root, {"sync": key})
             if one["code"] == "sync_aside"]
    assert len(found) == 1, found
    return found[0]


_PLAIN_FIX = (
    "an entry stands until the retention ends: vsdd status --fix then removes "
    "the kept copy and drops it; nothing typed there clears a fresh entry"
)
_CLAIM_CLAUSE = (
    "; a copy restored by hand is set aside again while the other clone's "
    "claim holds: vsdd claim take is the way back"
)


def test_the_aside_problem_counts_every_entry_and_names_the_first_three(tmp_path):
    """co-final-product-79-C2-1, part (2) — seven entries no claim was
    involved in: the problem says SEVEN (the five the status lists and the
    two its ``aside_more`` counts), names the first three paths and no
    fourth, and its fix line is the plain one, whole: no word of a claim
    for entries that stand because both sides changed a record."""
    root = _record_with_asides(tmp_path, ["record_changed_on_both"] * 7)
    problem = _aside_problem_of(root)
    assert problem["text"] == "the clone record lists 7 aside entries: p0, p1, p2", problem
    assert problem["fix"] == _PLAIN_FIX, problem
    assert "vsdd claim take" not in problem["fix"], problem
    assert "set aside again" not in problem["fix"], problem


def test_the_claim_clause_stands_only_where_a_listed_entry_is_under_a_claim(tmp_path):
    """co-final-product-79-C2-1, part (1) — the same seven entries, one of
    the listed five standing because another clone's claim held its path:
    the claim clause is appended to the same plain fix line, and the text
    is the same count and the same three paths."""
    reasons = ["record_changed_on_both"] * 7
    reasons[4] = "claim_held_elsewhere"
    root = _record_with_asides(tmp_path, reasons)
    problem = _aside_problem_of(root)
    assert problem["text"] == "the clone record lists 7 aside entries: p0, p1, p2", problem
    assert problem["fix"] == _PLAIN_FIX + _CLAIM_CLAUSE, problem
