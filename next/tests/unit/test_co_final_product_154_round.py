"""The close-out round co-final-product-154's own tests.

The round's entry ORCH-688: the flush's refusal sentence named the file and
not the reason. A hand-edited chore story whose ``impl_method`` names no
method was refused by the whole flush like any other changed file, and the
one sentence a person was told answered ``nothing committed; every changed
file was refused; the files refused: .factory/stories/E-9/S-9.01.md`` —
the file, with the key and the word only ``vsdd status`` and ``vsdd
validate`` carried. After the fix the sentence carries, for each file
refused, the first problem's code and message, exactly as
``commits.refused_paths`` hands them to ``_flush_locked``; what the flush
refuses does not move (its one home stays ``state/artifacts.py::
check_text``), and a flush that refuses nothing reads as before.

Measured while the tests were written (the longest answer the round's
plays make, this tree before its mark, 2026-12-07): the survey's answer in
the second test below carries an ``error`` sentence of 550 characters
(the single-refusal world's is 332), the whole --json answer 1,655 —
inside the survey answer's length; the flush's ``rejected`` rows are byte
for byte the base's.

The pass co-final-product-154-r2 (ORCH-1236, its join's whole suite read
three landed tests of the walls red): a refused file INSIDE the holdout
wall adds nothing to any sentence — the flush's, the survey's relayed one,
the close's — where the base named no file at all; a refused file OUTSIDE
the wall keeps its reason, and the status's ``validate_failed`` line keeps
the base's own naming, a walled file's included (state/status_checks.py
moves by no line of the pass; the survey's own list of the files refused
names a walled path on the base and folds it for a caller the wall does
not admit — the count and the wall's word, the one home asked with the
survey's own caller, co-final-product-154-r2-C1-3). The one question ``is
this path inside a wall`` is the state layer's own,
``state/steps.py::under_holdout``, asked as ``verdicts.is_walled`` asks it.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

from vsdd.state import commits


def _method_story_project(base: Path) -> Path:
    """The rider's world: a story-ready project whose one changed story is
    the hand-written chore with ``impl_method: no-such-method`` — the
    invented method word no agent of the devops bears."""
    from tests.unit import story_ready

    root = story_ready.make_project(base / "proj")
    story = root / ".factory" / "stories" / "E-9" / "S-9.01.md"
    lines = []
    for line in story.read_text(encoding="utf-8").splitlines():
        if line == "kind: fix":
            lines.append("kind: chore")
            lines.append("impl_method: no-such-method")
        else:
            lines.append(line)
    story.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return root


def _touched_story_project(base: Path) -> Path:
    """The reference-only story: touched, otherwise valid — the flush
    commits it (the control world where nothing is refused)."""
    from tests.unit import story_ready

    root = story_ready.make_project(base / "proj")
    story = root / ".factory" / "stories" / "E-9" / "S-9.01.md"
    story.write_text(
        story.read_text(encoding="utf-8") + "\nOne more sentence.\n",
        encoding="utf-8",
    )
    return root


def _fresh_project(base: Path) -> Path:
    """The story-ready project as ``make_project`` leaves it: a clean
    tree, the story tracked at HEAD, so a test below changes only what it
    names."""
    from tests.unit import story_ready

    return story_ready.make_project(base / "proj")


def _stale_story_lock(root, session: str = "sess-gone") -> None:
    """A real story lock whose holder was last seen an hour ago, past the
    stale minutes: no live holder stands between the caller and the
    opening flush."""
    from vsdd.state import locks

    stamp = (datetime.now(timezone.utc) - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    taken = locks.run_begin(
        root,
        scope=locks.lock_scope(root),
        workflow="story",
        subject="S-9.01",
        session=session,
        cycle="c-1",
        now=stamp,
    )
    assert taken.get("ok"), taken


def _type_the_survey(root, key: str, *args: str):
    """The command typed through the dispatcher, in process, the caller
    marker's key, a scratch HOME."""
    from tests.unit import story_ready

    return story_ready.run_vsdd(
        root, *args, environ={"HOME": str(Path(root).parent), "VSDD_CALLER": key}
    )


def test_the_refusal_sentence_holds_the_key_and_the_word(tmp_path):
    """The flush's refusal sentence, relayed by the survey that stops at
    its opening flush, carries the first problem's code and message: the
    key ``impl_method`` and the invented word ``no-such-method`` stand in
    the answer, where only the file stood before (ORCH-688)."""
    from tests.unit import story_ready

    root = _method_story_project(tmp_path)
    _stale_story_lock(root)
    key = story_ready.write_caller(root, session_id=story_ready.SESSION)
    code, out, err = _type_the_survey(
        root, key, "survey", "story", "--subject", "S-9.01", "--json"
    )
    assert code == 1, out or err
    answer = out + err
    # the base's words stand
    assert "nothing committed; every changed file was refused" in answer, answer
    assert "the files refused" in answer, answer
    assert ".factory/stories/E-9/S-9.01.md" in answer, answer
    # the reason now rides the sentence, first problem's code and message
    assert "frontmatter_invalid" in answer, answer
    assert "impl_method" in answer, answer
    assert "no-such-method" in answer, answer


def test_a_second_refused_file_is_named_with_its_own_reason(tmp_path):
    """Two refused files: each is named with its own first problem — the
    story's method key, the corrupt record's ``corrupt`` — in one
    sentence, the files refused listed after them as before (ORCH-688)."""
    from tests.unit import story_ready

    root = _method_story_project(tmp_path)
    notes = root / ".factory" / "notes.json"
    notes.write_text("{not json", encoding="utf-8")
    _stale_story_lock(root)
    key = story_ready.write_caller(root, session_id=story_ready.SESSION)
    code, out, err = _type_the_survey(
        root, key, "survey", "story", "--subject", "S-9.01", "--json"
    )
    assert code == 1, out or err
    answer = out + err
    assert ".factory/stories/E-9/S-9.01.md: frontmatter_invalid:" in answer, answer
    assert ".factory/notes.json: corrupt:" in answer, answer
    # the closing list names both; the walk's order is the changed paths',
    # never the sentence's
    listed = answer.split("the files refused:", 1)[1]
    assert ".factory/stories/E-9/S-9.01.md" in listed, answer
    assert ".factory/notes.json" in listed, answer


def test_a_flush_that_refuses_nothing_reads_as_today(tmp_path):
    """The control: no changed file refused — the flush commits the story
    and the survey's answer carries no refusal at all, word for word as
    before the round (ORCH-688's bound on the fix)."""
    import json as _json

    from tests.unit import story_ready

    root = _touched_story_project(tmp_path)
    _stale_story_lock(root)
    key = story_ready.write_caller(root, session_id=story_ready.SESSION)
    code, out, err = _type_the_survey(
        root, key, "survey", "story", "--subject", "S-9.01", "--json"
    )
    assert code == 0, err or out
    answer = _json.loads(out)
    assert answer.get("ok") is True, answer
    assert answer.get("run_id"), answer
    assert "refused" not in out + err, out + err


def test_the_sentence_carries_the_first_problem_and_not_the_second(tmp_path):
    """A refused record whose problems list holds several entries — a
    work-claim that parses but misses its schema's required properties —
    is named in the sentence with its FIRST problem alone: the second
    problem stays out of the sentence. The sentence carries ``problems[0]``
    as ``refused_paths`` hands it over, not the last (ORCH-688's rider:
    the first problem)."""
    root = _fresh_project(tmp_path)
    claim = root / ".factory" / "cycles" / "c-1" / "claims" / "x.json"
    claim.parent.mkdir(parents=True, exist_ok=True)
    claim.write_text('{"nope": true}\n', encoding="utf-8")
    refused = commits.flush(root, "the test's flush")
    assert refused["ok"] is False and refused["state"] == "partial", refused
    rows = [
        one for one in refused["rejected"]
        if one["path"] == ".factory/cycles/c-1/claims/x.json"
    ]
    assert rows and len(rows[0]["problems"]) >= 2, refused
    problems = rows[0]["problems"]
    assert problems[0] in refused["error"], refused
    assert problems[1] not in refused["error"], refused


def test_the_staging_cancelled_sentence_carries_the_reason_too(tmp_path):
    """The partial answer of a flush whose staging cancels every valid
    change — a story staged in the index alone, its worktree text back at
    HEAD's, beside a corrupt ``notes.json`` — commits nothing and carries
    the refused file's first problem like every other refusal sentence
    (ORCH-688: the branch is reached, its sentence is pinned)."""
    root = _fresh_project(tmp_path)
    notes = root / ".factory" / "notes.json"
    notes.write_text("{not json", encoding="utf-8")
    story = root / ".factory" / "stories" / "E-9" / "S-9.01.md"
    head_text = story.read_text(encoding="utf-8")
    story.write_text(head_text + "\nOne more line for the index alone.\n", encoding="utf-8")
    subprocess.run(
        ["git", "-C", str(root / ".factory"), "add", "stories/E-9/S-9.01.md"],
        check=True, capture_output=True,
    )
    story.write_text(head_text, encoding="utf-8")
    refused = commits.flush(root, "the test's flush")
    assert refused["ok"] is False and refused["state"] == "partial", refused
    # staging cancelled every valid change: nothing was committed
    assert refused["commit"] == "" and refused["files"] == [], refused
    assert refused["error"].startswith(
        "some changed files stay uncommitted"
    ), refused
    assert ".factory/notes.json: corrupt:" in refused["error"], refused


# ---------------------------------------------------------------------------
# The pass co-final-product-154-r2 (ORCH-1236): a refused file inside the
# holdout wall is silent in every sentence. The world's walled file is the
# third landed red test's own: .factory/holdout/HS-001.md, a hidden scenario
# whose front matter holds no ``status`` — refused like any other changed
# file, its rejection row standing (the rows are the base's), its name and
# the words of its problem absent from the sentence.


_HOLDOUT_SCENARIO = "---\nid: HS-001\ntitle: a hidden scenario\n---\n# HS-001\n\n"

#: The flush's base sentence, byte for byte (the base f61da9b9 names no
#: file at all): a flush whose refused files all stand inside the wall.
_NOTHING_REFUSED = "nothing committed; every changed file was refused"

#: The flush's partial sentence, byte for byte before the first reason.
_SOME_STAY = "some changed files stay uncommitted"

#: The words of the walled file's own identity and problem: no sentence of
#: the flush, the survey or the close may carry them.
_WALL_SECRETS = ("HS-001", ".factory/holdout", "frontmatter_invalid",
                 "status is required")


def _walled_story_project(base: Path, *, notes_too: bool = False) -> Path:
    """The story-ready project with one refused file INSIDE the holdout
    wall; with ``notes_too``, the corrupt notes record stands OUTSIDE the
    wall beside it (its reason stands in every sentence, the sealed unit's
    cell)."""
    from tests.unit import story_ready

    root = story_ready.make_project(base / "proj")
    place = root / ".factory" / "holdout" / "HS-001.md"
    place.parent.mkdir(parents=True, exist_ok=True)
    place.write_text(_HOLDOUT_SCENARIO, encoding="utf-8")
    if notes_too:
        (root / ".factory" / "notes.json").write_text("{not json", encoding="utf-8")
    return root


def test_a_walled_refused_file_adds_nothing_to_the_sentence(tmp_path):
    """A refused file inside the wall alone: the flush refuses it (its
    rejection row stands, the rows are the base's) and the sentence is the
    base's, byte for byte — no name, no problem (ORCH-1236). RED on the
    sealed unit: the sentence carried the file's name, its problem and the
    file's absolute place."""
    root = _walled_story_project(tmp_path)
    refused = commits.flush(root, "the test's flush")
    rows = [
        one for one in refused["rejected"]
        if one["path"] == ".factory/holdout/HS-001.md"
    ]
    assert rows, refused
    assert refused["error"] == _NOTHING_REFUSED, refused


def test_the_walled_file_is_silent_beside_a_refused_file_outside(tmp_path):
    """With a second refused file OUTSIDE the wall beside it, that file's
    reason stands in the sentence (the sealed unit's moved cell) and the
    walled file adds nothing: the sentence says the notes record alone
    (ORCH-1236)."""
    root = _walled_story_project(tmp_path, notes_too=True)
    refused = commits.flush(root, "the test's flush")
    error = refused["error"]
    assert error.startswith(_NOTHING_REFUSED + "; .factory/notes.json: corrupt:"), error
    for secret in _WALL_SECRETS:
        assert secret not in error, (secret, error)


#: A file of the wall that is no scenario: an evaluation record of a cycle
#: and a walled spike's entry. The flush refuses each as it refuses every
#: file of the state directory it matches no artifact kind for — and the
#: clause keeps the whole tree silent, the scenarios' corner not a second,
#: narrower list of walled places (co-final-product-154-r2-C1-1).
_WALL_RECORD_TEXT = '{"nope": true}\n'


def _walled_record_project(base: Path, rel: str, *, notes_too: bool = False) -> Path:
    """The story-ready project with one refused file inside the wall at
    ``rel`` under ``.factory/holdout/evaluations/`` — a cycle's evaluation
    record or a walled spike's entry; with ``notes_too``, the corrupt notes
    record stands OUTSIDE the wall beside it."""
    from tests.unit import story_ready

    root = story_ready.make_project(base / "proj")
    place = root / ".factory" / "holdout" / "evaluations" / rel
    place.parent.mkdir(parents=True, exist_ok=True)
    place.write_text(_WALL_RECORD_TEXT, encoding="utf-8")
    if notes_too:
        (root / ".factory" / "notes.json").write_text("{not json", encoding="utf-8")
    return root


def test_the_evaluations_and_spikes_of_the_wall_add_nothing_to_the_sentence(tmp_path):
    """The rest of the holdout tree: a refused evaluation record of a cycle
    and a refused walled spike's entry — no scenario files — each alone,
    the sentence the base's byte for byte, and each beside the corrupt
    notes record, whose ``corrupt`` reason stands while the walled record
    adds nothing at all: no ``holdout`` in the sentence (ORCH-1236's clause
    over the whole tree; co-final-product-154-r2-C1-1). RED under a clause
    narrowed to a second list of walled places."""
    for rel in ("c-1/x.json", "_spikes/s.json"):
        alone = _walled_record_project(
            tmp_path / ("alone-" + rel.replace("/", "-")), rel
        )
        refused = commits.flush(alone, "the test's flush")
        assert refused["ok"] is False, refused
        assert refused["error"] == _NOTHING_REFUSED, refused
    for rel in ("c-1/x.json", "_spikes/s.json"):
        beside = _walled_record_project(
            tmp_path / ("beside-" + rel.replace("/", "-")), rel, notes_too=True
        )
        refused = commits.flush(beside, "the test's flush")
        error = refused["error"]
        assert "; .factory/notes.json: corrupt:" in error, error
        assert "holdout" not in error, error


def test_the_walled_clause_asks_the_one_home_and_no_list_of_places(tmp_path, monkeypatch):
    """Four parts, each a measure of the clause of ``_refusal_reasons``
    that asks the one home, ``vsdd.state.steps.under_holdout``
    (co-final-product-154-r2-C1-1, the last confirmer's, and the looks of
    the repair's reviewer). (a) The one home bent to answer yes for the
    corrupt notes record: the flush's sentence is the base's, byte for
    byte; with the one home as it stands the same world says the notes
    record's reason. (b) A refused ``notes.txt``, ``index.json`` and
    ``drafts/HS-2.md`` under ``.factory/holdout/``, each alone: the base's
    sentence. (c) The one home's yes bent to no at three places inside the
    wall, one file a play: ``.factory/holdout/notes.txt``,
    ``.factory/holdout/HS-001.md`` and
    ``.factory/holdout/evaluations/c-1/x.json``: each file's reason comes
    back in the sentence. (d) Two refused files outside the wall by the
    one home, ``.factory/specs/holdout/x.json`` and
    ``.factory/specs/holdout/HS-1.json``, keep their reasons with the one
    home as it stands. With the notes record of (a) these are the three
    places outside the wall whose reasons the test reads.

    The test holds the import of the one home INSIDE the function, as the
    docstring of ``_refusal_reasons`` documents (``asked by an import
    inside the function``): the bends of (a) and (c) reach the clause
    through that import, and an import of the name at the module's head,
    bound once, turns (a) and (c) red. Each bend is undone where its
    ``with`` block ends."""
    from tests.unit import story_ready
    from vsdd.state import steps as steps_store

    def notes_world(name: str) -> Path:
        root = story_ready.make_project(tmp_path / name / "proj")
        (root / ".factory" / "notes.json").write_text("{not json", encoding="utf-8")
        return root

    plain = commits.flush(notes_world("plain"), "the test's flush")
    assert [one["path"] for one in plain["rejected"]] == [".factory/notes.json"], plain
    assert plain["error"].startswith(
        _NOTHING_REFUSED + "; .factory/notes.json: corrupt:"), plain
    with monkeypatch.context() as bent:
        bent.setattr(steps_store, "under_holdout",
                     lambda path: str(path) == ".factory/notes.json")
        refused = commits.flush(notes_world("bent"), "the test's flush")
    assert [one["path"] for one in refused["rejected"]] == [".factory/notes.json"], refused
    assert refused["error"] == _NOTHING_REFUSED, refused

    for rel in ("notes.txt", "index.json", "drafts/HS-2.md"):
        alone = story_ready.make_project(
            tmp_path / ("alone-" + rel.replace("/", "-")) / "proj")
        place = alone / ".factory" / "holdout" / rel
        place.parent.mkdir(parents=True, exist_ok=True)
        place.write_text(_WALL_RECORD_TEXT, encoding="utf-8")
        refused = commits.flush(alone, "the test's flush")
        assert [one["path"] for one in refused["rejected"]] == [
            ".factory/holdout/" + rel], refused
        assert refused["error"] == _NOTHING_REFUSED, refused

    def record_world(name: str, rel: str) -> Path:
        root = story_ready.make_project(tmp_path / name / "proj")
        place = root / ".factory" / rel
        place.parent.mkdir(parents=True, exist_ok=True)
        place.write_text(_WALL_RECORD_TEXT, encoding="utf-8")
        return root

    # (c) the bend to no: the one home's no brings the reason back
    inside = ".factory/holdout/notes.txt"
    one_home = steps_store.under_holdout
    assert one_home(inside) is True
    with monkeypatch.context() as bent:
        bent.setattr(steps_store, "under_holdout",
                     lambda path: False if str(path) == inside else one_home(path))
        refused = commits.flush(
            record_world("bent-to-no", "holdout/notes.txt"), "the test's flush")
    assert steps_store.under_holdout is one_home
    assert [one["path"] for one in refused["rejected"]] == [inside], refused
    assert refused["error"].startswith(
        _NOTHING_REFUSED + "; " + inside + ": unknown_artifact_path:"), refused

    # (c) again, at one file of each other place of the finding's own list
    for world, inside, code in (
            (_walled_story_project(tmp_path / "bent-to-no-scenario"),
             ".factory/holdout/HS-001.md", "frontmatter_invalid"),
            (_walled_record_project(tmp_path / "bent-to-no-evaluation", "c-1/x.json"),
             ".factory/holdout/evaluations/c-1/x.json", "unknown_artifact_path")):
        assert one_home(inside) is True
        with monkeypatch.context() as bent:
            bent.setattr(steps_store, "under_holdout",
                         lambda path, inside=inside: (
                             False if str(path) == inside else one_home(path)))
            refused = commits.flush(world, "the test's flush")
        assert steps_store.under_holdout is one_home
        assert [one["path"] for one in refused["rejected"]] == [inside], refused
        assert refused["error"].startswith(
            _NOTHING_REFUSED + "; " + inside + ": " + code + ":"), refused

    # (d) outside the wall by the one home, the word in its path: its reason
    outside = ".factory/specs/holdout/x.json"
    assert one_home(outside) is False
    refused = commits.flush(
        record_world("outside", "specs/holdout/x.json"), "the test's flush")
    assert [one["path"] for one in refused["rejected"]] == [outside], refused
    assert refused["error"].startswith(
        _NOTHING_REFUSED + "; " + outside + ": unknown_artifact_path:"), refused

    # (d) again: outside the wall by the one home, a scenario's name in its path
    outside = ".factory/specs/holdout/HS-1.json"
    assert one_home(outside) is False
    refused = commits.flush(
        record_world("outside-scenario-name", "specs/holdout/HS-1.json"),
        "the test's flush")
    assert [one["path"] for one in refused["rejected"]] == [outside], refused
    assert refused["error"].startswith(
        _NOTHING_REFUSED + "; " + outside + ": unknown_artifact_path:"), refused


def test_the_survey_stops_on_a_walled_refusal_with_the_base_sentence(tmp_path):
    """The survey's relay: the opening flush refuses the walled file alone
    and the survey's error is the base's sentence with the survey's own
    list behind it — the list folds the walled path for the main session,
    a caller the wall does not admit: the count and the wall's word, the
    one home's, stand in the list (co-final-product-154-r2-C1-3), and
    between the sentence and its list no reason rides (ORCH-1236)."""
    from tests.unit import story_ready

    root = _walled_story_project(tmp_path)
    _stale_story_lock(root)
    key = story_ready.write_caller(root, session_id=story_ready.SESSION)
    code, out, err = _type_the_survey(
        root, key, "survey", "story", "--subject", "S-9.01", "--json"
    )
    assert code == 1, out or err
    answer = out + err
    assert ".factory/holdout/HS-001.md" not in answer, answer
    assert ( _NOTHING_REFUSED
            + "; the files refused: 1 file(s) or folder(s) inside the holdout "
            "wall fail their checks; the product-owner runs: vsdd validate") in answer, answer
    # the sentence's part is the base's alone: no problem's code anywhere
    # before the survey's own list
    sentence = answer.split("; the files refused:", 1)[0]
    for secret in ("frontmatter_invalid", "status is required"):
        assert secret not in sentence, (secret, sentence)


def _closed_walled_world(tmp_path, *, notes_too=False):
    """The specification world of the landed red tests (its own scenario
    file under ``.factory/holdout/``), the close asked through the real
    ``bin/vsdd`` as the main session: ``(root, code, answer)``."""
    from . import test_co_final_product_78_round as t78

    root, home, run_id = t78._world(tmp_path)
    if notes_too:
        (root / ".factory" / "notes.json").write_text("{not json", encoding="utf-8")
    code, data = t78._close(root, home, run_id)
    return root, code, data


def test_the_close_of_a_walled_refusal_names_no_walled_file(tmp_path):
    """The close's error, where the three landed tests read the leak: the
    flush's sentence at its end is the base's — the walled file's name
    (``HS-77``), its problem's code and its words are in no answer a walled
    caller reads (ORCH-1236). RED on the sealed unit."""
    _root, code, data = _closed_walled_world(tmp_path)
    assert code == 1, data
    assert data["status"] == "failed", data
    error = data["error"]
    assert "some changed files stay uncommitted" in error, error
    for secret in ("HS-77", "frontmatter_invalid", "status is required"):
        assert secret not in error, (secret, error)


def test_the_close_keeps_the_outside_file_reason_alone(tmp_path):
    """The close with a refused file outside the wall beside the walled
    one: the outside file's reason stands in the close's error (the sealed
    unit's moved cell) and the walled file is silent (ORCH-1236)."""
    _root, code, data = _closed_walled_world(tmp_path, notes_too=True)
    assert code == 1, data
    error = data["error"]
    assert ".factory/notes.json: corrupt:" in error, error
    for secret in ("HS-77", "frontmatter_invalid", "status is required"):
        assert secret not in error, (secret, error)


def test_the_status_of_a_walled_refusal_reports_the_check_and_the_way_out(tmp_path):
    """What the pass holds of ``vsdd status`` in a walled refusal, no more
    (Q4): the ``validate_failed`` check is still reported and the reader is
    still sent to ``vsdd validate``. The naming of a walled file in that
    line — its code and its message, on that pass's base and on its sealed
    unit alike (ruling (R5)/E1) — is folded since ORCH-1291
    (co-final-product-275) for a caller the wall does not admit, this
    test's main session: the line is the count and the wall's word, and a
    caller the wall admits reads the file's name and its problems. No
    assertion here pins the walled file's name or its problem, so the fold
    inverts nothing in this file (co-final-product-154-r2-C1-2)."""
    import json as _json

    from tests.unit import story_ready

    root = _walled_story_project(tmp_path)
    _stale_story_lock(root)
    key = story_ready.write_caller(root, session_id=story_ready.SESSION)
    code, out, err = _type_the_survey(
        root, key, "status", "--json",
    )
    assert code == 0, out or err
    answer = _json.loads(out)
    text = _json.dumps(answer, default=str)
    assert "validate_failed" in text, text[:1200]
    assert "vsdd validate" in text, text[:1200]


# ---------------------------------------------------------------------------
# The pass co-final-product-154-r3 (ORCH-1319): a rejected file that is a
# symbolic link, or stands behind one below the state directory, says
# nothing in the sentence — whatever the link leads to — and a rejected
# regular file bearing more than one name is silent too. Every link of these
# worlds stands under the world's own tmp_path (the walled file and every
# link target are scratch files of that world); the first three tests are
# RED on the further pass's mark, where the sentence said the walled file's
# problem under the link's name, where the base named no file.

_LINK_PLACE = ".factory/stories/E-9/S-9.77.md"

#: Shapes the sealed sentence quoted (measured on the further pass's mark,
#: 2026-12-07): a status value, and front matter whose flow list does not
#: close.
_STATUS_VALUE = "---\nid: HS-001\ntitle: t\nstatus: garnet\n---\n# HS-001\n\n"
_FLOW_OPEN = "---\nid: HS-001\ntags: [open\n---\n# HS-001\n\n"


def _link_world(base: Path, *, content: str, link_target: str | None,
                notes_too: bool = False) -> Path:
    """The story-ready project with the walled file at
    ``.factory/holdout/HS-001.md`` holding ``content`` and, when
    ``link_target`` is given, the symbolic link of ORCH-1319's finding at
    the story's place ``S-9.77.md`` to it (a target beside the link, under
    the same world); with ``notes_too``, the corrupt notes record stands
    beside them outside the wall."""
    from tests.unit import story_ready

    root = story_ready.make_project(base / "proj")
    place = root / ".factory" / "holdout" / "HS-001.md"
    place.parent.mkdir(parents=True, exist_ok=True)
    place.write_text(content, encoding="utf-8")
    if link_target is not None:
        os.symlink(link_target, root / _LINK_PLACE)
    if notes_too:
        (root / ".factory" / "notes.json").write_text("{not json", encoding="utf-8")
    return root


def test_a_link_to_a_walled_file_adds_nothing_to_the_sentence(tmp_path):
    """A symbolic link whose own name stands OUTSIDE the holdout wall and
    whose target is the walled file: the flush refuses the link — its
    rejection row stands, the rows are the base's, the validators reading
    through a link being the base's own — and the sentence is the base's,
    byte for byte (ORCH-1319). RED on the further pass's mark: the sentence
    said the walled file's first problem under the link's name, where the
    base named no file."""
    for name, content in (("status-value", _STATUS_VALUE), ("flow-open", _FLOW_OPEN)):
        root = _link_world(tmp_path / name, content=content,
                           link_target="../../holdout/HS-001.md")
        refused = commits.flush(root, "the test's flush")
        rows = [one for one in refused["rejected"] if one["path"] == _LINK_PLACE]
        assert rows, refused
        assert refused["error"] == _NOTHING_REFUSED, refused


def test_a_link_adds_nothing_beside_a_refused_file_outside_the_wall(tmp_path):
    """The link's world with a refused file OUTSIDE the wall beside it: that
    file's reason stands byte for byte and the link adds nothing — the
    whole sentence is the base's two words and the notes record's reason
    (ORCH-1319). RED on the mark, where the link's reason rode between
    them."""
    root = _link_world(tmp_path / "beside", content=_STATUS_VALUE,
                       link_target="../../holdout/HS-001.md", notes_too=True)
    refused = commits.flush(root, "the test's flush")
    error = refused["error"]
    assert error.startswith(
        _NOTHING_REFUSED + "; .factory/notes.json: corrupt:"), error
    for secret in (_LINK_PLACE, "frontmatter_invalid"):
        assert secret not in error, (secret, error)
    assert [one["path"] for one in refused["rejected"]].count(_LINK_PLACE) == 1, refused


def test_the_survey_relays_a_link_worlds_base_sentence(tmp_path):
    """The survey's relay in a link world: the sentence — the part of the
    survey's error before the survey's own list of the files refused, which
    named the link's path on the base to every caller and now folds it, with
    the walled file behind it, into the count and the wall's word for a
    caller the wall does not admit (this test's main session) and names both
    for a caller the wall admits (co-final-product-154-r2-C1-3) — is the
    base's, and the answer still stops (ORCH-1319). RED on the mark, where
    the link's reason rode in the relayed sentence."""
    from tests.unit import story_ready

    root = _link_world(tmp_path / "relay", content=_STATUS_VALUE,
                       link_target="../../holdout/HS-001.md")
    _stale_story_lock(root)
    key = story_ready.write_caller(root, session_id=story_ready.SESSION)
    code, out, err = _type_the_survey(
        root, key, "survey", "story", "--subject", "S-9.01", "--json"
    )
    assert code == 1, out or err
    answer = out + err
    assert (_NOTHING_REFUSED + "; the files refused:") in answer, answer
    sentence = answer.split("; the files refused:", 1)[0]
    for secret in ("S-9.77.md", "frontmatter_invalid", "garnet"):
        assert secret not in sentence, (secret, sentence)


def test_a_link_whatever_its_target_is_silent(tmp_path):
    """One condition, no question about which wall a target lies behind: a
    link to a file of another class a caller is denied — the corrupt notes
    record — is silent with it; a link that leads OUTSIDE the state
    directory is silent with its ``unknown_artifact_path``; a link that
    leads nowhere is taken by the flush as the base takes it, with no word
    in any sentence. Each refused link's row stands. The first two RED on
    the mark, where each target's problem said the link's name."""
    # (a) another class: the corrupt notes record behind the story's place
    root = _link_world(tmp_path / "other-class", content=_HOLDOUT_SCENARIO,
                       link_target="../../notes.json", notes_too=True)
    refused = commits.flush(root, "the test's flush")
    error = refused["error"]
    assert error.startswith(
        _NOTHING_REFUSED + "; .factory/notes.json: corrupt:"), error
    assert _LINK_PLACE not in error, error
    assert [one["path"] for one in refused["rejected"]].count(_LINK_PLACE) == 1, refused

    # (b) outside the state directory: a plain neighbour file of the project.
    # This flush names its paths, its caller choosing (the selection the
    # whole-changing flush makes in answers its own): the leftovers
    # selection that a whole flush walks reads through such a link to a
    # place outside the state directory and fails on this tree before any
    # sentence is made, alike on the base, on the mark and after — named in
    # the pass's record, not this pass's to repair.
    root = _link_world(tmp_path / "outside", content=_HOLDOUT_SCENARIO,
                       link_target=None)
    (root / "peer.txt").write_text("# a neighbour file\n", encoding="utf-8")
    os.symlink("../../../peer.txt", root / _LINK_PLACE)
    refused = commits.flush(
        root, "the test's flush",
        paths=["stories/E-9/S-9.77.md", "holdout/HS-001.md"])
    assert [one["path"] for one in refused["rejected"]].count(_LINK_PLACE) == 1, refused
    assert [one["path"] for one in refused["rejected"]].count(
        ".factory/holdout/HS-001.md") == 1, refused
    assert refused["error"] == _NOTHING_REFUSED, refused

    # (c) nowhere: measured on the mark 2026-12-07, the flush takes the
    # dangling link — no row of it, no word of it. The world's walled file
    # beside it is refused and stays silent, so the whole sentence is the
    # partial one with no segment.
    root = _link_world(tmp_path / "nowhere", content=_HOLDOUT_SCENARIO,
                       link_target="../../nowhere/x.md")
    refused = commits.flush(root, "the test's flush")
    assert [one["path"] for one in refused["rejected"]] == [
        ".factory/holdout/HS-001.md"], refused
    assert refused["error"] == _SOME_STAY, refused
    assert _LINK_PLACE not in refused["error"], refused


def test_the_clauses_walk_of_a_row_behind_a_linked_folder(tmp_path):
    """The rows no flush hands the clause: one BEHIND a linked folder — git
    lists the files behind a linked folder under the link's own name, so a
    row with a link at a part before the last has no flush, and the row is
    handed to ``_refusal_reasons`` directly — is silent; one whose file is
    gone at that moment keeps its reason as today (RED on the mark for the
    linked folder, where the row spoke)."""
    root = _link_world(tmp_path / "rows", content=_HOLDOUT_SCENARIO,
                       link_target="../../holdout/HS-001.md")
    records = tmp_path / "records-plain"
    records.mkdir(exist_ok=True)
    (records / "x.json").write_text('{"nope": true}\n', encoding="utf-8")
    os.symlink(records, root / ".factory" / "records", target_is_directory=True)
    reasons = commits._refusal_reasons(
        [{"path": ".factory/records/x.json", "problems": ["corrupt: trouble"]}], root)
    assert reasons == "", reasons
    reasons = commits._refusal_reasons(
        [{"path": ".factory/gone/x.json", "problems": ["corrupt: trouble"]}], root)
    assert reasons == "; .factory/gone/x.json: corrupt: trouble", reasons


def test_a_root_reached_through_a_link_keeps_the_outside_reason(tmp_path):
    """The project's root itself reached through a symbolic link — as every
    temp folder is on a macOS machine — with a refused plain file outside
    the wall: the file's reason stands, byte for byte. Guards the clause
    against comparing a whole path's real place with its spelling from the
    root, which would silence every file of such a project (nothing at or
    above the state directory is asked)."""
    from tests.unit import story_ready

    root = story_ready.make_project(tmp_path / "proj")
    (root / ".factory" / "notes.json").write_text("{not json", encoding="utf-8")
    linked = tmp_path / "proj-linked"
    linked.symlink_to(root, target_is_directory=True)
    refused = commits.flush(linked, "the test's flush")
    assert refused["error"].startswith(
        _NOTHING_REFUSED + "; .factory/notes.json: corrupt:"), refused


def test_a_second_name_of_a_file_is_silent_too(tmp_path):
    """A regular file with more than one name: a second name of the walled
    file at a story's place — a hard link, the same file under another name
    — adds nothing to the sentence, its row standing, wherever its other
    name stands (ORCH-1319's rider). A COPY of the walled file is no link
    and no second name: its own reason stands byte for byte. RED on the
    mark, where the second name said the walled file's problem."""
    root = _link_world(tmp_path / "second-name", content=_STATUS_VALUE,
                       link_target=None)
    os.link(root / ".factory" / "holdout" / "HS-001.md", root / _LINK_PLACE)
    shutil.copy2(root / ".factory" / "holdout" / "HS-001.md",
                 root / ".factory" / "stories" / "E-9" / "S-9.99.md")
    refused = commits.flush(root, "the test's flush")
    error = refused["error"]
    assert error.startswith(
        _NOTHING_REFUSED + "; .factory/stories/E-9/S-9.99.md: frontmatter_invalid:"), error
    assert _LINK_PLACE not in error and "HS-001" not in error, error
    rows = [one["path"] for one in refused["rejected"]]
    assert rows.count(_LINK_PLACE) == 1, refused
    assert rows.count(".factory/holdout/HS-001.md") == 1, refused


def test_the_close_of_a_link_refusal_names_no_link(tmp_path):
    """The close in a link world: the specification world of the walls
    tests, with a symbolic link outside the wall to its scenario file at a
    story's place. The close through the real ``bin/vsdd`` as the main
    session and as one walled caller — a marker of the product-owner's own
    type, a marker a call: the close's error carried the link's reason on
    the mark (measured 2026-12-07); after the fix every closer's error is
    the base's."""
    from . import test_co_final_product_78_round as t78
    from tests.unit import caller_markers, survey_plan_project as spp

    for name, kind in (("main", "main"), ("called", "walled caller")):
        root, home, run_id = t78._world(tmp_path / name)
        place = root / ".factory" / "stories" / "E-9"
        place.mkdir(parents=True, exist_ok=True)
        os.symlink("../../holdout/HS-77.md", place / "S-9.77.md")
        if kind == "main":
            code, data = t78._close(root, home, run_id)
        else:
            marker = caller_markers.write(
                root, session_id=spp.SESSION_ID,
                agent_type="vsdd-factory:product-owner")
            code, data = t78._close_as(root, home, run_id, marker)
        assert code == 1, data
        error = data["error"]
        assert "some changed files stay uncommitted" in error, error
        for secret in ("S-9.77.md", "frontmatter_invalid", "status is required"):
            assert secret not in error, (secret, error)
