"""Round co-final-product-275, second pass: the two printers' fold made
whole, the spikes reader's own answer, and the artifact rules' words.

- ORCH-1291, the ruling (Y1): ``vsdd validate`` and ``vsdd status`` fold
  what stands behind the holdout wall for a caller the wall does not admit
  — a count and the wall's word, no name, no word of a problem's text, no
  absolute place; a caller the wall admits reads what the base printed,
  byte for byte. One home, :func:`vsdd.state.artifacts.fold_behind_holdout`
  (root, items, inv), where the predicate is the spec gate's own
  (:func:`vsdd.state.artifacts.behind_holdout` asks
  ``gates.gate_spec._walled``) and each file is judged where it resolves —
  a state file that is a symbolic link to a holdout file folds with it.
  The survey's list of refused files asks the same home in the round
  behind co-final-product-266.
- ORCH-1291's part the round-2 check reopened: the uncommitted line folds
  its porcelain lines the same way (a TRACKED holdout file named the file,
  where the untracked world only named the folder); and the validate check
  that cannot measure because a walled file refuses the ask answers the
  gate's refusal line — the error's class and the folder alone — where the
  interpreter's text leaked the absolute place.
- ORCH-962: the status's ``validate_failed`` line is (Y1)'s fold seen from
  that line — the files behind the wall counted, the others named as today,
  and a status with no changed holdout file byte for byte the base's.
- ORCH-1383: the spikes reader asks its walled place without raising under
  3.11 to 3.13 — but only for the caller that judges (the status passes
  ``unreadable``); without the list the reader answers as the base does and
  a standing place whose listing cannot be read raises ``StoreCorrupt``
  (the round-2 finding co-final-product-275-C1-1), so no caller reads a
  silently empty ledger.
- ORCH-1462: the refusal of a criterion's heading names what the line
  holds beyond the form — words between the id and the bracket, a square
  bracket for the round one, words after the bracket — and gives the
  heading as it must read, its contract taken from the line, so following
  the advice answers no second refusal.

The real-command worlds are the specification worlds of the round
co-final-product-78 (its helpers, unedited). The staged worlds raise on
stand-ins whose ``is_dir`` or ``exists`` is made to refuse — no real folder
needs its mode taken away, and the real-mode tests put the mode back in a
``finally`` and are skipped where the tests run as uid 0. No assertion of a
landed test is touched; the three spikes tests stand here since the second
pass (co-final-product-275-C1-2), in the round's own file.

The repair's further form, at the end of the file (made at the report of
the second ruled pass, after the independent reviewer's first look at the
report's repair): the wall's admission walked over every row of the
shipped wall table and every shape of a caller's key, the project's
place over every way it can be named, and the boundaries behind which
an error's text names a holdout place. Tests alone.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from .caller_markers import write as write_marker
from . import survey_plan_project as spp
from .test_co_final_product_78_round import _world, real, _answer

#: The wall the fold answers at: what lies under it is folded.
HOLDOUT = ".factory/holdout"
SCENARIO = HOLDOUT + "/HS-77.md"

#: The wall's word for one file's checks (the fold of one changed file);
#: a folder that cannot be listed counts with the files, and the word calls
#: it no file (ORCH-1650, the pass's (G7)).
WALL_WORD = ("1 file(s) or folder(s) inside the holdout wall fail their "
             "checks; the product-owner runs: vsdd validate")

_IMPL = "vsdd-factory:implementer"
_OWNER = "vsdd-factory:product-owner"

_ROOT_SKIP = "the process is root: a folder's mode does not hold"


def _skip_if_root() -> None:
    if hasattr(os, "getuid") and os.getuid() == 0:
        pytest.skip(_ROOT_SKIP)


def _inv(root, key, tty=False):
    """A stand-in of the dispatcher's invocation: the three keys the fold's
    admission asks. An empty key with the stdin a tty reads as the
    terminal's own call — the caller the wall admits."""
    return SimpleNamespace(root=root, caller_key=key, stdin_tty=tty)


def _mounted(tmp_path, name="proj"):
    """The minimal mounted project, the landed helper of
    tests/unit/test_status_checks.py laid in the round's own file."""
    from _fresh_repo import repo
    from _repo import run_init

    root = repo(tmp_path, name)
    run_init(root, "init")
    return root


# ------------------------------------------------------- ORCH-1291: validate ---


def test_validate_folds_the_holdout_for_a_walled_caller(tmp_path):
    """ORCH-1291 through the real ``bin/vsdd``: the scenario inside the
    holdout, its frontmatter short, is validated to a caller the wall does
    not admit as a count and the wall's word — no name, no word of a
    problem's text, no absolute place — and the answer still fails. RED with
    the fold out (the base prints the file's path and its three problems to
    every caller, measured on the base)."""
    _skip_if_root()
    root, home, _run_id = _world(tmp_path)
    impl_key = write_marker(root, session_id="sess-275-impl",
                            agent_type=_IMPL)
    code, out, err = real(root, home, "validate", "--json", key=impl_key)
    assert code == 1, (code, out, err)
    assert "HS-77" not in out, out  # no name inside the wall
    assert str(root) not in out, out  # no absolute place
    data = _answer(out)
    assert data["ok"] is False, data
    lines = [(p["path"], p["code"], p["severity"])
             for p in data["problems"]]
    assert lines == [(HOLDOUT, "holdout_walled", "error")], (lines, data)
    word = data["problems"][0]["message"]
    assert word == WALL_WORD, (word, data)


def test_validate_shows_the_walled_findings_to_an_admitted_caller(tmp_path):
    """The other half of the fold (ORCH-1291's bound): a caller the wall
    admits — the product-owner writes the holdout scenarios, so it may read
    them — reads what the base printed, byte for byte: the file's path, its
    three problems, no fold line invented."""
    root, home, _run_id = _world(tmp_path)
    owner_key = write_marker(root, session_id="sess-275-owner",
                             agent_type=_OWNER)
    code, out, err = real(root, home, "validate", "--json", key=owner_key)
    assert code == 1, (code, out, err)
    data = _answer(out)
    lines = [(p["path"], p["code"]) for p in data["problems"]]
    assert lines == [
        (SCENARIO, "frontmatter_invalid"),
        (SCENARIO, "frontmatter_invalid"),
        (SCENARIO, "id_mismatch"),
    ], (lines, data)
    assert "holdout_walled" not in out, out


def test_the_link_into_the_holdout_folds(tmp_path):
    """ORCH-1291, the link world of the round-2 check's part 2: a state
    file that is a symbolic link to a holdout file is judged where it
    resolves — the link's problems fold with the file's own, and no answer
    to a caller the wall does not admit carries the link's name or the
    file's. RED with the fold judging lexically (the link's name stood in
    the answer, measured)."""
    _skip_if_root()
    root, home, _run_id = _world(tmp_path)
    place = root / ".factory" / "stories" / "E-9"
    place.mkdir(parents=True)
    (place / "S-9.77.md").symlink_to(
        Path("..", "..", "holdout", "HS-77.md"))
    impl_key = write_marker(root, session_id="sess-275-link-impl",
                            agent_type=_IMPL)
    code, out, err = real(root, home, "validate", "--json", key=impl_key)
    assert code == 1, (code, out, err)
    assert "HS-77" not in out, out  # no name inside the wall
    assert "S-9.77" not in out, out  # the link's own name folds with it
    data = _answer(out)
    lines = [(p["path"], p["code"]) for p in data["problems"]]
    assert lines == [(HOLDOUT, "holdout_walled")], (lines, data)
    word = data["problems"][0]["message"]
    # the counts are true: the walled file and the link to it
    assert word.startswith(
        "2 file(s) or folder(s) inside the holdout wall fail their checks"), word
    # a caller the wall admits reads both files' problems
    owner_key = write_marker(root, session_id="sess-275-link-owner",
                             agent_type=_OWNER)
    code, out, err = real(root, home, "validate", "--json", key=owner_key)
    assert code == 1, (code, out, err)
    assert "S-9.77" in out and "HS-77" in out, out
    assert "holdout_walled" not in out, out
    # ORCH-1291's part 1, the status leg the pass's ruling asks for: the
    # implementer's status names neither the file nor the link, and its
    # validate_failed line counts both as the wall's word
    impl_key = write_marker(root, session_id="sess-275-link-stat",
                            agent_type=_IMPL)
    code, out, err = real(root, home, "status", "--json", key=impl_key)
    assert code == 0, (code, out, err)
    assert "HS-77" not in out and "S-9.77" not in out, out
    assert str(root) not in out, out
    data = _answer(out)
    lines = [p["text"] for p in data["problems"]
             if p["code"] == "validate_failed"]
    assert lines == [WALL_WORD.replace("1 ", "2 ", 1)], (lines, data)


# ------------------------------------------------- ORCH-1291: the uncommitted ---


def test_the_tracked_holdout_folds_in_the_uncommitted_line(tmp_path):
    """ORCH-1291, part 1 of the round-2 check: where the holdout is TRACKED
    on the state branch, the porcelain lines name holdout files
    (`M holdout/HS-77.md`), and the uncommitted line folded nothing — the
    implementer and the main session's own caller read the file's name in
    clear, measured on the mark. The lines are asked by the same fold:
    a caller the wall does not admit reads the ones behind the wall
    counted, the wall's word, and the product-owner reads the base's
    line."""
    _skip_if_root()
    root, home, _run_id = _world(tmp_path)
    # the holdout scenario committed on the state branch, then one change
    # to it and one new scenario beside it
    from .state_fixtures import git as state_git

    state_git(root / ".factory", "add", "-A", "--", "holdout")
    state_git(root / ".factory", "-c", "user.name=Factory Test",
              "-c", "user.email=factory@example.test",
              "commit", "-qm", "factory: the holdout scenario")
    (root / SCENARIO).write_text(
        "---\nid: HS-77\ntitle: the queue drains out of order\n---\n"
        "# HS-77\n\nChanged after the commit.\n", encoding="utf-8")
    (root / HOLDOUT / "HS-78.md").write_text(
        "---\nid: HS-78\ntitle: a second scenario\n---\n# HS-78\n",
        encoding="utf-8")

    base = "the state directory holds uncommitted changes: " \
           "M holdout/HS-77.md, ?? holdout/HS-78.md"
    word = ("2 path(s) inside the holdout wall hold uncommitted changes; "
            "the product-owner runs: vsdd status")
    walled_keys = [
        write_marker(root, session_id="sess-275-track-impl",
                     agent_type=_IMPL),          # the implementer
        spp.caller_key(root),                    # the main session's own caller
    ]
    for key in walled_keys:
        code, out, err = real(root, home, "status", "--json", key=key)
        assert code == 0, (code, out, err)
        data = _answer(out)
        lines = [p["text"] for p in data["problems"]
                 if p["code"] == "uncommitted_state"]
        assert lines == [word], (lines, data)
        assert "HS-77" not in lines[0] and "HS-78" not in lines[0], lines
    # the product-owner reads the base's line, byte for byte
    owner_key = write_marker(root, session_id="sess-275-track-owner",
                             agent_type=_OWNER)
    code, out, err = real(root, home, "status", "--json", key=owner_key)
    data = _answer(out)
    lines = [p["text"] for p in data["problems"]
             if p["code"] == "uncommitted_state"]
    assert lines == [base], (lines, data)


# ---------------------------------------------------------- ORCH-962: status ---


def test_status_folds_the_walled_files_in_validate_failed(tmp_path):
    """ORCH-962 through the real ``bin/vsdd``: the status's
    ``validate_failed`` line counts the changed files behind the holdout
    wall and names no path, no check's word and no place of theirs, to a
    caller the wall does not admit. RED with the fold out (the base's line
    names ``.factory/holdout/HS-77.md`` and its checks in clear, measured)."""
    root, home, _run_id = _world(tmp_path)
    impl_key = write_marker(root, session_id="sess-275-impl",
                            agent_type=_IMPL)
    code, out, err = real(root, home, "status", "--json", key=impl_key)
    data = _answer(out)
    lines = [p for p in data["problems"]
             if p["code"] == "validate_failed"]
    assert len(lines) == 1, (lines, data)
    text = lines[0]["text"]
    assert "HS-77" not in text, (text, data)  # no name inside the wall
    assert str(root) not in text, (text, data)  # no absolute place
    assert text == WALL_WORD, (text, data)
    # the uncommitted line keeps the base's folder-alone answer
    uncommitted = [p["text"] for p in data["problems"]
                   if p["code"] == "uncommitted_state"]
    assert uncommitted == ["the state directory holds uncommitted changes: "
                           "?? holdout/"], (uncommitted, data)


def test_status_without_a_walled_changed_file_answers_as_the_base(tmp_path):
    """The fold adds nothing where it folds nothing (ORCH-962's bound): a
    status with no changed holdout file answers byte for byte the base's —
    here, the plain world's: no ``validate_failed`` line at all."""
    root, home, _run_id = _world(tmp_path)
    (root / HOLDOUT / "HS-77.md").unlink()  # the world's scenario, taken away
    impl_key = write_marker(root, session_id="sess-275-impl",
                            agent_type=_IMPL)
    code, out, err = real(root, home, "status", "--json", key=impl_key)
    data = _answer(out)
    codes = [p["code"] for p in data["problems"]]
    assert "validate_failed" not in codes, (codes, data)
    assert "inside the holdout wall" not in out, out


def test_status_names_the_others_and_counts_the_walled(tmp_path, monkeypatch):
    """Both halves of one line: a changed file outside the wall is named as
    today, the changed file behind the wall is counted — and where no file
    stands behind the wall the line is byte for byte the base's, for a
    walled caller too. Read in process at
    :func:`vsdd.state.status_checks._check_validate`, the fold asked with
    each caller."""
    from vsdd.state import status_checks

    root = _mounted(tmp_path, "foldworld")
    architecture = root / ".factory" / "specs" / "architecture"
    architecture.mkdir(parents=True)
    (architecture / "SS-02.md").write_text(
        "---\nid: SS-02\n---\n# no title, no status: the check refuses\n",
        encoding="utf-8")
    hold = root / HOLDOUT
    hold.mkdir()
    (hold / "HS-77.md").write_text("---\nid: HS-77\n---\n# HS-77\n",
                                   encoding="utf-8")

    impl_key = write_marker(root, session_id="sess-275-fold-impl",
                            agent_type=_IMPL)
    admitted_inv = _inv(root, "", tty=True)
    walled_inv = _inv(root, impl_key)
    admitted = status_checks.checks(root, {}, admitted_inv)
    walled = status_checks.checks(root, {}, walled_inv)
    shown = [p["text"] for p in admitted if p["code"] == "validate_failed"]
    assert len(shown) == 1, (shown, admitted)
    # the admitted caller reads the base's line: every file named
    assert shown[0].startswith(
        "2 changed file(s) fail their checks: "), shown
    assert "SS-02" in shown[0] and "holdout/HS-77" in shown[0], shown
    folded = [p["text"] for p in walled if p["code"] == "validate_failed"]
    assert len(folded) == 1, (folded, walled)
    assert folded[0].startswith(
        "1 changed file(s) fail their checks: "
        ".factory/specs/architecture/SS-02.md: frontmatter_invalid: "
    ), folded
    assert folded[0].endswith(f". {WALL_WORD}"), folded
    assert "HS-77" not in folded[0], folded

    # the same world with the holdout file taken away: byte for byte the
    # base's line, no wall's word invented
    (hold / "HS-77.md").unlink()
    only_shown = [p["text"] for p in
                  status_checks.checks(root, {}, walled_inv)
                  if p["code"] == "validate_failed"]
    assert len(only_shown) == 1, (only_shown,)
    assert only_shown[0].startswith(
        "1 changed file(s) fail their checks: "
        ".factory/specs/architecture/SS-02.md: "), only_shown
    assert "inside the holdout wall" not in only_shown[0], only_shown


# --------------------------------------------- ORCH-1291: the refused measure ---


def test_the_validate_check_hears_a_refused_walled_file(tmp_path, monkeypatch):
    """ORCH-1291, part 3 of the round-2 check, the pass's sentence B: under
    3.11 to 3.13 the ask of a walled file can refuse, and the check cannot
    measure. The error rises to the checks' ONE handler: a caller the wall
    does not admit, whose error text names the holdout, reads
    ``check_failed`` with ``the validate check could not run: `` and the
    gate's refusal line — the error's class and the folder alone — and the
    remedy that gives the folder its permission back; an admitted caller's
    error reads the base's own handler line, the interpreter's text and the
    absolute place in it. RED with the one home asked for the other checks
    alone (the walled caller then reads the interpreter's text in the
    ``check_failed`` line). The walled caller's refusal is staged on both
    pathlib asks of the scenario, ``Path.exists`` and ``Path.is_file``, and
    the admitted caller's at ``commits.refused_paths`` itself (ORCH-1871):
    ``commits.refused_paths`` asks ``Path.exists`` of a changed file only
    until ORCH-1382's cure, which asks without raising — above it the
    walled caller's error rises from the fold's own ``Path.is_file`` (the
    choice of the fix's words) and an admitted caller's check measures. On a
    tree with ORCH-1382's cure nothing asks Path.exists of the scenario, so
    that stand-in holds no assertion there; it stays so that the staged file
    refuses both asks, as a file behind a folder that cannot be entered does."""
    from vsdd.state import commits, status_checks

    root = _mounted(tmp_path, "hearworld")
    hold = root / HOLDOUT
    hold.mkdir()
    (hold / "HS-77.md").write_text("---\nid: HS-77\n---\n# HS-77\n",
                                   encoding="utf-8")

    real_exists = Path.exists
    real_is_file = Path.is_file
    real_refused_paths = commits.refused_paths

    def refusing(real):
        def ask(self, *a, **k):
            if str(self) == str(root / SCENARIO):
                # the interpreter's own form: the errno, the reason, the
                # place
                raise PermissionError(13, "Permission denied", str(self))
            return real(self, *a, **k)
        return ask

    monkeypatch.setattr(Path, "exists", refusing(real_exists))
    monkeypatch.setattr(Path, "is_file", refusing(real_is_file))

    impl_key = write_marker(root, session_id="sess-275-hear-impl",
                            agent_type=_IMPL)
    walled = status_checks.checks(root, {}, _inv(root, impl_key))
    failed = [p for p in walled if p["code"] == "check_failed"]
    assert len(failed) == 1, (failed, walled)
    assert failed[0]["text"] == (
        "the validate check could not run: PermissionError: .factory/"
        "holdout: a file inside the holdout cannot be read"), failed
    assert failed[0]["fix"] == (
        "the product-owner gives the folder read and search permission "
        "again"), failed
    assert "HS-77" not in failed[0]["text"], failed
    assert str(root) not in failed[0]["text"], failed
    # ORCH-1896: the whole walled answer, read as JSON, carries no
    # interpreter's text — no root, no scenario's name, no errno — so an
    # extra key on the walled problem, or a second problem beside it, that
    # carries ``str(exc)`` is seen by no field-shaped assertion
    dumped = json.dumps(walled, default=str)
    assert "HS-77" not in dumped, dumped
    assert str(root) not in dumped, dumped
    assert "Errno" not in dumped, dumped

    # an admitted caller's error reads the base's check_failed answer, the
    # interpreter's text and the absolute place in it; its refusal is
    # staged at ``commits.refused_paths``
    def refusing_refused_paths(*a, **k):
        raise PermissionError(13, "Permission denied", str(root / SCENARIO))

    monkeypatch.setattr(commits, "refused_paths", refusing_refused_paths)
    admitted = status_checks.checks(root, {}, _inv(root, "", tty=True))
    failed = [p for p in admitted if p["code"] == "check_failed"]
    assert failed, admitted
    assert "the validate check could not run" in failed[0]["text"], failed
    assert "[Errno 13]" in failed[0]["text"], failed

    # the fold's other branch is untouched by the handler: a walled file
    # whose checks measure answers the fold line, not the refusal line
    monkeypatch.setattr(Path, "exists", real_exists)
    monkeypatch.setattr(Path, "is_file", real_is_file)
    monkeypatch.setattr(commits, "refused_paths", real_refused_paths)
    folded = status_checks._check_validate(root, {}, _inv(root, impl_key))
    assert len(folded) == 1, (folded,)
    assert folded[0]["text"] == WALL_WORD, folded


# ----------------------------------------------------- ORCH-1383: the spikes ---
# The walled place is asked without raising only for the caller that judges:
# the status passes ``unreadable``, the plain readers do not, and a standing
# place whose listing cannot be read raises ``StoreCorrupt`` for them, the
# base's own answer (the round-2 finding co-final-product-275-C1-1). The ask
# is staged on a ``Path.is_dir`` stand-in, so no test here needs a folder's
# mode taken away — but the raise-without-a-judging-caller test takes the
# real mode away, as the landed test_spike_walled_ledger.py::test_corrupt
# does, and is skipped where the tests run as uid 0.


def _spike_world(tmp_path):
    """The minimal mounted project with the walled place standing and no
    ledger entry in it: what the staged ask refuses."""
    root = _mounted(tmp_path, "spikeworld")
    place = root / ".factory" / "holdout" / "evaluations" / "_spikes"
    place.mkdir(parents=True)
    return root, place


def _stage_the_walled_ask(place, monkeypatch):
    """The 3.11 to 3.13 ask: every other `Path.is_dir` answers, the walled
    place's own raises."""
    real_is_dir = Path.is_dir

    def raising_is_dir(self, *a, **k):
        if str(self) == str(place):
            raise PermissionError(13, "Permission denied")
        return real_is_dir(self, *a, **k)

    monkeypatch.setattr(Path, "is_dir", raising_is_dir)


def test_the_spikes_reader_names_the_walled_place_once(tmp_path, monkeypatch):
    """ORCH-1383, the reader: the walled place's ask refuses and
    ``spikes_list`` answers without raising, the folder recorded once, named
    alone, project-relative. RED with the raise in (the base's ask leaves by
    the interpreter's error)."""
    from vsdd.state import spikes

    root, place = _spike_world(tmp_path)
    _stage_the_walled_ask(place, monkeypatch)

    unreadable: list[str] = []
    entries = spikes.spikes_list(root, open_only=True, named_only=True,
                                 unreadable=unreadable)
    assert entries == [], entries
    assert unreadable == [".factory/holdout/evaluations/_spikes"], unreadable
    again: list[str] = []
    spikes.spikes_list(root, open_only=True, named_only=True,
                       unreadable=again)
    assert again == [".factory/holdout/evaluations/_spikes"], again  # once


def test_the_walled_place_raises_without_a_judging_caller(tmp_path):
    """C1-1 of the round-2 check: the tolerance is the status's alone. A
    caller that passes no ``unreadable`` list — ``spikes_list`` plain, and
    every reader beside it — reads the base's answer: a place that stands
    and cannot be listed raises ``StoreCorrupt`` naming it, nothing is
    silently an empty ledger (WR-spike-walled-4). RED with the unlistable
    branch answering ``[]`` whatever the caller passes (the landed
    test_spike_walled_ledger.py::test_corrupt with it)."""
    _skip_if_root()
    from vsdd.state import spikes
    from vsdd.state.store import StoreCorrupt

    root, place = _spike_world(tmp_path)
    os.chmod(place, 0o000)
    try:
        with pytest.raises(StoreCorrupt) as raised:
            spikes.spikes_list(root)
        assert "cannot be listed" in str(raised.value), raised
        assert "_spikes" in str(raised.value), raised
        # the judging caller, the status's, is spared the raise
        unreadable: list[str] = []
        entries = spikes.spikes_list(root, open_only=True, named_only=True,
                                     unreadable=unreadable)
        assert entries == [], entries
        assert unreadable == [
            ".factory/holdout/evaluations/_spikes"], unreadable
    finally:
        os.chmod(place, 0o755)


def test_the_spikes_check_folds_the_place_it_cannot_enter(
        tmp_path, monkeypatch):
    """ORCH-1383, the status: with the walled place's ask staged to refuse,
    the spikes check manufactures no problem line that carries a place
    inside the holdout — a caller the wall does not admit reads the wall's
    word alone; a caller the wall admits reads the folder named once, the
    interpreter's error and the absolute place in neither, and the remedy
    is the cure (the folder's read and search permission given back, C1-4
    of the round-2 check: git keeps no folder modes, so the restoration the
    base named could not cure the fault). RED with the raise in: the check
    then answers ``check_failed`` with the interpreter's error, the base's
    own-made line."""
    from vsdd.state import status_checks

    root, place = _spike_world(tmp_path)
    _stage_the_walled_ask(place, monkeypatch)

    impl_key = write_marker(root, session_id="sess-275-spike-impl",
                            agent_type=_IMPL)
    admitted_inv = SimpleNamespace(root=root, caller_key="", stdin_tty=True)
    walled_inv = SimpleNamespace(root=root, caller_key=impl_key,
                                 stdin_tty=False)

    admitted = status_checks._check_spikes(root, {}, admitted_inv)
    assert len(admitted) == 1, (admitted,)
    assert admitted[0]["code"] == "spikes_unreadable", admitted
    assert (".factory/holdout/evaluations/_spikes") in admitted[0]["text"], \
        admitted
    assert "[Errno 13]" not in admitted[0]["text"], admitted
    assert str(root) not in admitted[0]["text"], admitted
    assert admitted[0]["fix"] == (
        "give the folder read and search permission again, then run vsdd "
        "status again"), admitted

    walled = status_checks._check_spikes(root, {}, walled_inv)
    assert len(walled) == 1, (walled,)
    assert walled[0]["text"] == (
        "1 place inside the holdout wall cannot be read; the product-owner "
        "runs: vsdd status"), walled
    assert "_spikes" not in walled[0]["text"], walled
    assert str(root) not in walled[0]["text"], walled
    assert walled[0]["fix"] == (
        "the product-owner gives the folder read and search permission "
        "again, then runs vsdd status again"), walled

    # the same no-key, no-terminal caller among the walled ones (B7 of the
    # r2 review: the spikes check's own ask of the admission hears it too)
    no_key = status_checks._check_spikes(
        root, {},
        SimpleNamespace(root=root, caller_key="", stdin_tty=False))
    assert len(no_key) == 1, (no_key,)
    assert no_key[0]["code"] == "spikes_unreadable", no_key
    assert no_key[0]["text"] == (
        "1 place inside the holdout wall cannot be read; the product-owner "
        "runs: vsdd status"), no_key
    assert "_spikes" not in no_key[0]["text"], no_key
    assert str(root) not in no_key[0]["text"], no_key
    assert no_key[0]["fix"] == (
        "the product-owner gives the folder read and search permission "
        "again, then runs vsdd status again"), no_key
    # the roster walk (the confirm's M-B7: the spikes check's own ask over
    # every row of the shipped wall table): a walled row reads the wall's
    # word, an admitted row the folder-named line; beside the rows an agent
    # type with no row and a well-formed key that names no marker, both
    # walled
    roster = _roster()
    assert _ADMITTED_ROWS <= set(roster), roster
    walled_walkers: list = []
    admitted_walkers: list = []
    for number, row in enumerate(roster):
        key = (spp.caller_key(root) if row == "main" else
               write_marker(root, session_id="sess-383-spikes-%d" % number,
                            agent_type=row))
        (admitted_walkers if row in _ADMITTED_ROWS else walled_walkers).append(
            (row, _inv(root, key)))
    walled_walkers.append(("an agent type with no row", _inv(
        root, write_marker(root, session_id="sess-383-spikes-no-row",
                           agent_type="vsdd-factory:no-such-row"))))
    walled_walkers.append(("a well-formed key that names no marker",
                           _inv(root, "0123456789abcdef" * 2)))
    walker_answers: list = []
    for who, asking in walled_walkers:
        walled_walked = status_checks._check_spikes(root, {}, asking)
        walker_answers += walled_walked
        assert len(walled_walked) == 1, (who, walled_walked)
        assert walled_walked[0]["text"] == (
            "1 place inside the holdout wall cannot be read; the "
            "product-owner runs: vsdd status"), (who, walled_walked)
        assert "_spikes" not in walled_walked[0]["text"], (who, walled_walked)
        assert str(root) not in walled_walked[0]["text"], (who, walled_walked)
    for who, asking in admitted_walkers:
        admitted_walked = status_checks._check_spikes(root, {}, asking)
        assert len(admitted_walked) == 1, (who, admitted_walked)
        assert ".factory/holdout/evaluations/_spikes" in \
            admitted_walked[0]["text"], (who, admitted_walked)
    # ORCH-1896's hold over the whole walled answer, the two callers' both
    # and every walked walled row with them: no folder's name, no root, no
    # errno in any field or problem of them
    dumped = json.dumps(walled + no_key + walker_answers, default=str)
    assert "_spikes" not in dumped, dumped
    assert str(root) not in dumped, dumped
    assert "Errno" not in dumped, dumped


def test_the_spikes_check_is_silent_on_a_readable_tree(tmp_path):
    """No answer of a readable tree moves: a mounted project whose walled
    place is absent answers exactly as the base does — nothing (the answer
    the readable world of the finding's play gives under 3.14)."""
    from vsdd.state import status_checks

    root = _mounted(tmp_path, "quietworld")
    assert status_checks._check_spikes(root, {}, None) == []


# ------------------------------------------------------ ORCH-1462: the words ---


_STORY_HEAD = (
    "---\nid: S-9.01\ntitle: T\nstatus: draft\ncycle: C-1\nkind: feature\n"
    "priority: P1\ncriticality: high\ncontracts: [BC-1.01.005]\n---\n\n"
    "## Acceptance criteria\n"
)


@pytest.mark.parametrize("heading,advised", [
    ("AC-01: Median under the odd/even rule [BC-1.01.005]",
     "### AC-01 (BC-1.01.005)"),
    ("AC-1 (BC-1.01.005): Median under the odd/even rule",
     "### AC-1 (BC-1.01.005)"),
    ("AC-1 (BC-1.01.005) Median under the odd/even rule",
     "### AC-1 (BC-1.01.005)"),
    ("AC-01 (BC-1.01.005): Median under the odd/even rule",
     "### AC-01 (BC-1.01.005)"),
    ("AC-1: Title (BC-1.01.005)", "### AC-1 (BC-1.01.005)"),
])
def test_the_criterion_refusal_names_what_stands_behind_the_bracket(
        heading, advised):
    """ORCH-1462: the refusal of a criterion's heading names what the line
    holds beyond the form — words between the id and the bracket, a square
    bracket for the round one, words after the bracket — and gives the
    heading as it must read for that criterion, its contract taken from the
    line. The round-2 check's bound: the heading the refusal advises, WRITTEN,
    answers no ``criterion_contract`` — where the advice of the pass-1 mark
    for the first spelling ('### AC-01') drew a second refusal at once
    (measured). Red first on the five spellings the leg's agent wrote."""
    from vsdd.state import artifacts

    body = f"{_STORY_HEAD}### {heading}\nThe criterion's words.\n"
    problems = artifacts._check_criteria(
        ".factory/stories/E-9/S-9.01.md", {"contracts": ["BC-1.01.005"]},
        body)
    refusals = [p for p in problems if p.code == "criterion_contract"]
    assert len(refusals) == 1, [(p.code, p.message) for p in problems]
    message = refusals[0].message
    assert heading in message, message  # the line quoted as it was written
    assert ("The heading line ends with the bracket; the "
            "criterion's words go on the next line") in message, message
    assert f"Write the heading alone as '{advised}'." in message, message
    assert message.startswith(
        f"'{heading}' is not an '### AC-N (<contract>)' heading: "), message
    # the bound: the advised heading, written, is taken
    rewritten = f"{_STORY_HEAD}{advised}\nThe criterion's words.\n"
    taken = artifacts._check_criteria(
        ".factory/stories/E-9/S-9.01.md", {"contracts": ["BC-1.01.005"]},
        rewritten)
    assert taken == [], [(p.code, p.message) for p in taken]


def test_the_criterion_refusal_words_the_lines_own_fault(tmp_path):
    """The reason words what the line holds beyond the form, line by line:
    the square bracket named a square one, the words between the id and the
    bracket named there, the words after the bracket named there — where
    the pass-1 mark said 'nothing follows the bracket' of a line that ENDS
    with its bracket (the round-2 check's measure)."""
    from vsdd.state import artifacts

    def refusal(heading):
        body = f"{_STORY_HEAD}### {heading}\nThe words.\n"
        problems = artifacts._check_criteria(
            ".factory/stories/E-9/S-9.01.md", {"contracts": ["BC-1.01.005"]},
            body)
        return [p for p in problems if p.code == "criterion_contract"][0]

    square = refusal("AC-01: Median under the odd/even rule [BC-1.01.005]")
    assert "the bracket is a square one, where the form takes a round one" \
        in square.message, square
    assert "nothing follows the bracket" not in square.message, square
    between = refusal("AC-1: Title (BC-1.01.005)")
    assert "the words ': Title' stand between the id and the bracket" \
        in between.message, between
    after = refusal("AC-1 (BC-1.01.005): Median under the odd/even rule")
    assert "the words ': Median under the odd/even rule' follow the bracket" \
        in after.message, after


def test_the_criterion_refusal_takes_no_taken_heading():
    """No heading that is taken today is refused: the formed headings answer
    no ``criterion_contract`` at all, where the five spellings above do."""
    from vsdd.state import artifacts

    body = (f"{_STORY_HEAD}### AC-1 (BC-1.01.005)\nThe words.\n"
            "### AC-2 (BC-1.01.005)\nMore words.\n")
    problems = artifacts._check_criteria(
        ".factory/stories/E-9/S-9.01.md", {"contracts": ["BC-1.01.005"]},
        body)
    assert problems == [], [(p.code, p.message) for p in problems]


# ------------------------------------- the report's repair: the fold's reach ---


def test_the_fold_holds_for_a_record_one_path_and_a_call_with_no_key(tmp_path):
    """The report's own breaks, each of which left every test of the round
    green (the table's four rows ``co-final-product-275-x1-...``), through
    the real ``bin/vsdd``: a file behind the wall that is no scenario and
    whose name is no ``HS-...`` (a JSON file under ``holdout/evaluations``
    whose name fits no artifact kind: the registry reads it as an unknown
    artifact path) folds as a scenario does; ONE path behind the wall folds in the uncommitted line as two do;
    and a call with NO caller key and no terminal reads the wall's word as
    the implementer does (rule R1 admits a call without a key on a terminal
    alone). No name, no word of the record's problem, no absolute place."""
    _skip_if_root()
    root, home, _run_id = _world(tmp_path)
    from .state_fixtures import git as state_git

    state_git(root / ".factory", "add", "-A", "--", "holdout")
    state_git(root / ".factory", "-c", "user.name=Factory Test",
              "-c", "user.email=factory@example.test",
              "commit", "-qm", "factory: the holdout scenario")
    record = root / HOLDOUT / "evaluations" / "c-1" / "x.json"
    record.parent.mkdir(parents=True)
    record.write_text('{"nope": true, "marker": "ZEBRA-QUARTZ"}\n',
                      encoding="utf-8")
    one_path = ("1 path(s) inside the holdout wall hold uncommitted changes; "
                "the product-owner runs: vsdd status")
    secrets = ("x.json", "evaluations", "unknown_artifact", "ZEBRA",
               "HS-77", str(root))
    for walled in ("the implementer", "no key and no terminal"):
        def key():
            # a marker is read once: one a command; no key at all for the
            # call that carries none
            if walled == "no key and no terminal":
                return ""
            return write_marker(root, session_id="sess-275-reach",
                                agent_type=_IMPL)
        code, out, err = real(root, home, "validate", "--json", key=key())
        assert code == 1, (walled, code, out, err)
        for secret in secrets:
            assert secret not in out, (walled, secret, out)
        data = _answer(out)
        lines = [(p["path"], p["code"]) for p in data["problems"]]
        assert lines == [(HOLDOUT, "holdout_walled")], (walled, data)
        assert data["problems"][0]["message"] == WALL_WORD.replace(
            "1 ", "2 ", 1), (walled, data)
        code, out, err = real(root, home, "status", "--json", key=key())
        assert code == 0, (walled, code, out, err)
        for secret in secrets:
            assert secret not in out, (walled, secret, out)
        texts = {p["code"]: p["text"] for p in _answer(out)["problems"]}
        assert texts.get("validate_failed") == WALL_WORD, (walled, texts)
        assert texts.get("uncommitted_state") == one_path, (walled, texts)


# ---------------------------------------------- the pass's second ruled round ---


_LINK_OUT_TEXT = ("---\nid: %s\ntitle: the queue drains out of order\n---\n"
                  "# %s\n\nGiven two writers.\n")


def test_the_holdout_link_out_folds(tmp_path):
    """The pass's (G1), the link world of the round's report measured wider:
    a holdout file that is a link to a file OUTSIDE the holdout stands
    behind the wall BY ITS NAME, so a walled caller reads no name of it
    (the round's second pass judged the real path alone and named it —
    C2-1). A dangling link, and a link loop of two names inside the holdout,
    fold the same; a link from outside INTO the holdout stays folded by
    where it resolves (the landed test above). RED first through the real
    bin/vsdd: the implementer's and the main session's answers named
    '.factory/holdout/HS-82.md' with its three problems."""
    _skip_if_root()
    root, home, _run_id = _world(tmp_path)
    notes = root / "notes"
    notes.mkdir(exist_ok=True)
    (notes / "hs82.md").write_text(_LINK_OUT_TEXT % ("HS-82", "HS-82"),
                                   encoding="utf-8")
    (root / HOLDOUT / "HS-82.md").symlink_to(Path("..", "notes", "hs82.md"))
    (root / HOLDOUT / "HS-83.md").symlink_to(Path("..", "notes", "absent.md"))
    (root / HOLDOUT / "HS-84.md").symlink_to(Path("HS-85.md"))
    (root / HOLDOUT / "HS-85.md").symlink_to(Path("HS-84.md"))
    names = ("HS-82", "HS-83", "HS-84", "HS-85", "hs82")
    for caller, agent in (("impl", _IMPL), ("main", None)):
        key = (spp.caller_key(root) if agent is None else
               write_marker(root, session_id="sess-275-out-" + caller,
                            agent_type=agent))
        code, out, err = real(root, home, "validate", "--json", key=key)
        assert code == 1, (caller, code, out, err)
        for name in names:
            assert name not in out, (caller, name, out)
        assert str(root) not in out, (caller, out)
        data = _answer(out)
        word = data["problems"][0]["message"]
        # the counts are true: the wall's word counts the files the
        # product-owner is shown — the world's HS-77 alone; the links
        # cannot be read, and draw no problems of their own here
        assert word == WALL_WORD, (word, data)
        key = (spp.caller_key(root) if agent is None else
               write_marker(root, session_id="sess-275-outs-" + caller,
                            agent_type=agent))
        code, out, err = real(root, home, "status", "--json", key=key)
        assert code == 0, (caller, code, out, err)
        for name in names:
            assert name not in out, (caller, name, out)
        assert "[Errno 13]" not in out, (caller, out)
        assert str(root) not in out, (caller, out)


def test_the_quoted_names_and_renames_fold_in_the_uncommitted_line(tmp_path):
    """The pass's (G2), ORCH-1291's part 1 made whole: the uncommitted line
    judges each entry by its own record of `git status --porcelain=v1 -z` —
    names never C-quoted, an R or C record with the original path it is
    paired with — and folds an entry when ANY path of its record stands
    behind the wall. A tracked holdout with a new file whose name holds a
    blank, a letter that is not ASCII, the words ' -> ', a double quote; a
    staged rename into the holdout, one out of it, and a copy: no walled
    answer holds a name of the holdout, the counts are true, and the
    product-owner reads the base's line. RED first through the real
    bin/vsdd: the implementer read '?? "holdout/HS-79\\303\\251.md"' and
    'R  notes/draft.md -> holdout/HS-81.md' in clear."""
    _skip_if_root()
    root, home, _run_id = _world(tmp_path)
    from .state_fixtures import git as state_git

    state_git(root / ".factory", "add", "-A", "--", "holdout")
    state_git(root / ".factory", "-c", "user.name=Factory Test",
              "-c", "user.email=factory@example.test",
              "commit", "-qm", "factory: the holdout scenario")
    notes = root / ".factory" / "notes"
    notes.mkdir(exist_ok=True)
    (notes / "draft.md").write_text("draft\n", encoding="utf-8")
    state_git(root / ".factory", "add", "notes/draft.md")
    state_git(root / ".factory", "-c", "user.name=Factory Test",
              "-c", "user.email=factory@example.test",
              "commit", "-qm", "factory: the draft")
    for name in ["HS-79é.md", "HS-80 copy.md", "HS - a -> b.md",
                 'HS-"q".md']:
        (root / HOLDOUT / name).write_text(
            "---\nid: HS-77\ntitle: t\n---\n# t\n", encoding="utf-8")
    (root / HOLDOUT / "HS-86.md").write_text(
        "---\nid: HS-77\ntitle: t\n---\n# t\n", encoding="utf-8")
    state_git(root / ".factory", "add", "holdout/HS-86.md")
    state_git(root / ".factory", "mv", "notes/draft.md",
              "holdout/HS-81.md")
    state_git(root / ".factory", "mv", "holdout/HS-77.md", "fromhold.md")

    secrets = ("HS-79", "HS-80", "HS - a", "HS-81", "HS-86", "HS-77",
               "draft.md", "fromhold")
    word = ("7 path(s) inside the holdout wall hold uncommitted changes; "
            "the product-owner runs: vsdd status")
    walled_keys = [
        write_marker(root, session_id="sess-275-quoted-impl",
                     agent_type=_IMPL),
        spp.caller_key(root),
    ]
    for key in walled_keys:
        code, out, err = real(root, home, "status", "--json", key=key)
        assert code == 0, (code, out, err)
        for name in secrets:
            assert name not in out, (name, out)
        data = _answer(out)
        lines = [p["text"] for p in data["problems"]
                 if p["code"] == "uncommitted_state"]
        assert lines == [word], (lines, data)
    # the product-owner reads the base's line: the entries named as they
    # stand, no wall's word invented (the detail shows the first five)
    owner_key = write_marker(root, session_id="sess-275-quoted-owner",
                             agent_type=_OWNER)
    code, out, err = real(root, home, "status", "--json", key=owner_key)
    data = _answer(out)
    lines = [p["text"] for p in data["problems"]
             if p["code"] == "uncommitted_state"]
    assert len(lines) == 1, (lines, data)
    for name in ("HS-77", "HS-81", "HS-86"):
        assert name in lines[0], (name, lines)
    assert "inside the holdout wall" not in lines[0], lines


def test_the_checks_handler_hears_the_wall_for_every_check(
        tmp_path, monkeypatch):
    """The pass's (G3)(a), ONE home for every check: the handler of
    ``status_checks.checks`` answers a walled caller ``check_failed`` with
    the gate's refusal line wherever the error's text names a holdout
    place — the commands check and the records check among them, the
    validate check's own hearing no more (sentence B). Every error that
    names no holdout place, and every admitted caller's error, reads the
    base's line. RED with the home asked for the validate check alone."""
    from vsdd.state import status_checks

    root = _mounted(tmp_path, "handlerworld")
    exc = PermissionError(13, "Permission denied",
                          str(root / ".factory" / "holdout" / "HS-9.md"))
    impl_key = write_marker(root, session_id="sess-275-handler-impl",
                            agent_type=_IMPL)
    walled_inv = _inv(root, impl_key)
    admitted_inv = _inv(root, "", tty=True)
    # the roster walk (the confirm's M-B3, the reviewer's smallest cure: the
    # main session's key beside the no-key caller): EVERY row of the shipped
    # wall table through the same handler — the main row by its own marker,
    # each agent row by a marker of its own — and beside the rows an agent
    # type with no row and a well-formed key that names no marker. Every row
    # the wall denies reads the refusal line and the wall's remedy; the
    # admitted rows read the base's line.
    walled_walkers: list = []
    admitted_walkers: list = []
    roster = _roster()
    assert "main" in roster and _ADMITTED_ROWS <= set(roster), roster
    for number, row in enumerate(roster):
        key = (spp.caller_key(root) if row == "main" else
               write_marker(root, session_id="sess-383-handler-%d" % number,
                            agent_type=row))
        (admitted_walkers if row in _ADMITTED_ROWS else walled_walkers).append(
            (row, _inv(root, key)))
    walled_walkers.append(("an agent type with no row", _inv(
        root, write_marker(root, session_id="sess-383-handler-no-row",
                           agent_type="vsdd-factory:no-such-row"))))
    walled_walkers.append(("a well-formed key that names no marker",
                           _inv(root, "0123456789abcdef" * 2)))
    for check_id in ("commands", "records", "validate"):
        monkeypatch.setattr(status_checks, f"_check_{check_id}",
                            lambda *a, **k: (_ for _ in ()).throw(exc))
        # the walled callers walk the implementer, the call with no key and
        # no terminal (B3 of the r2 review: the one handler's own ask hears
        # that call too) and every denied row and key shape of the roster
        for who, asking in ([("the implementer", walled_inv),
                             ("no key and no terminal",
                              _inv(root, "", tty=False))] + walled_walkers):
            walled = status_checks.checks(root, {}, asking)
            failed = [p for p in walled if p["code"] == "check_failed"]
            assert len(failed) == 1, (check_id, who, failed, walled)
            assert failed[0]["text"] == (
                f"the {check_id} check could not run: PermissionError: "
                ".factory/holdout: a file inside the holdout cannot be "
                "read"), (check_id, who, failed)
            assert failed[0]["fix"] == (
                "the product-owner gives the folder read and search permission "
                "again"), (check_id, who, failed)
            # ORCH-1896's hold over the whole walled answer: no root, no
            # scenario's name, no errno in any field, key or problem of it
            dumped = json.dumps(walled, default=str)
            assert "HS-9" not in dumped and str(root) not in dumped, dumped
            assert "Errno" not in dumped, dumped
        for who, asking in ([("no key on a terminal", admitted_inv)]
                            + admitted_walkers):
            admitted = status_checks.checks(root, {}, asking)
            failed = [p for p in admitted if p["code"] == "check_failed"]
            assert len(failed) == 1, (check_id, who, failed, admitted)
            assert "[Errno 13]" in failed[0]["text"], (check_id, who, failed)
            assert str(root) in failed[0]["text"], (check_id, who, failed)
        monkeypatch.undo()
    # a walled error that names no holdout place is the base's line
    mute = PermissionError(13, "Permission denied",
                           str(root / ".factory" / "specs" / "x.md"))

    def refuses(*a, **k):
        raise mute

    monkeypatch.setattr(status_checks, "_check_commands", refuses)
    walled = status_checks.checks(root, {}, walled_inv)
    failed = [p for p in walled if p["code"] == "check_failed"]
    assert len(failed) == 1, (failed, walled)
    assert "fix what it names" in failed[0]["fix"], failed
    assert "PermissionError: .factory/holdout" not in failed[0]["text"], failed


def test_the_lock_problem_folds_when_its_message_names_the_wall(
        tmp_path, monkeypatch):
    """The pass's (G3)(b), validate's fold: a problem whose MESSAGE names a
    place under the wall while its own path lies outside it — the lock's
    ``lock_unreadable`` at ``.factory`` (state/artifact_lock._unreadable),
    measured, the one problem of the class on the unit's own files — folds
    with the others for a caller the wall does not admit, and an admitted
    caller reads the base's problem. The staged form of the 3.11 world
    (a staged PermissionError where the world cannot arise under 3.14)."""
    from vsdd.state import artifact_lock
    from vsdd.state import artifacts

    root = _mounted(tmp_path, "lockworld")
    message = ("the lock of the state directory cannot be read: [Errno 13] "
               "Permission denied: "
               f"'{root}/.factory/holdout/HS-9.md'")

    def staged_lock(project, rels=None, *, condition):
        return [artifacts.Problem(
            ".factory", "lock_unreadable", message, "error")]

    monkeypatch.setattr(artifact_lock, "tree_problems", staged_lock)
    impl_key = write_marker(root, session_id="sess-275-lock-impl",
                            agent_type=_IMPL)
    from _fresh_repo import cli

    code, data, err = cli(root, "validate", "--json", caller=impl_key)
    out = json.dumps(data, default=str)
    assert "HS-9" not in out and str(root) not in out, (out, err)
    assert "[Errno 13]" not in out, (out, err)
    word = [p for p in data["problems"] if p["code"] == "holdout_walled"]
    assert len(word) == 1, (word, data)
    owner_key = write_marker(root, session_id="sess-275-lock-owner",
                             agent_type=_OWNER)
    code, data, err = cli(root, "validate", "--json", caller=owner_key)
    locks = [p for p in data["problems"] if p["code"] == "lock_unreadable"]
    assert len(locks) == 1, (locks, data)
    assert locks[0]["message"] == message, (locks, data)
    assert not [p for p in data["problems"]
                if p["code"] == "holdout_walled"], data
    # the look-alike before the stem (M-D2 of the confirm): a staged
    # lock_unreadable whose message names a place under the wall behind a
    # folder named `.factory/holdout-old` — the stem twice in the text —
    # folds for a walled caller through cmd_validate._judged_path's
    # predicate, and the absolute place, the errno and the look-alike's own
    # name ride in no walled answer
    look = ("the lock of the state directory cannot be read: [Errno 13] "
            "Permission denied: "
            f"'{root}/.factory/holdout-old/proj/.factory/holdout/HS-9.md'")

    def staged_look(project, rels=None, *, condition):
        return [artifacts.Problem(
            ".factory", "lock_unreadable", look, "error")]

    monkeypatch.setattr(artifact_lock, "tree_problems", staged_look)
    look_key = write_marker(root, session_id="sess-383-lock-look",
                            agent_type=_IMPL)
    code, data, err = cli(root, "validate", "--json", caller=look_key)
    out = json.dumps(data, default=str)
    assert "HS-9" not in out and str(root) not in out, (out, err)
    assert "[Errno 13]" not in out and "holdout-old" not in out, (out, err)
    worded = [p for p in data["problems"] if p["code"] == "holdout_walled"]
    assert len(worded) == 1, (worded, data)


def _route_exc(root):
    return PermissionError(13, "Permission denied",
                           str(root / ".factory" / "holdout" / "HS-1.md"))


def test_the_route_raised_line_carries_the_walls_word(
        tmp_path, monkeypatch):
    """The pass's (G11) and sentence A: where the route's error names a
    holdout place, the status OBJECT carries the wall's word in the Next
    line's reason and the problem's text, and the full text rides beside
    them under a private key that ``status`` pops — the command, which
    holds the caller, puts the full text back for a caller the wall
    admits and no reader of the object but ::run ever sees the key. The
    briefing, which holds no caller, reads the wall's word. RED first
    under the staged ask: the object's reason and problem carried
    '[Errno 13] Permission denied' with the absolute place of a holdout
    file, and the key rode in the object every caller read."""
    from vsdd.state import route, status_report
    from vsdd.state import cmd_status

    root = _mounted(tmp_path, "routeworld")

    def faults(root_arg):
        raise _route_exc(root)

    monkeypatch.setattr(route, "next_step", faults)

    obj = status_report.status(root)
    reason = obj["next"]["args"]["reason"]
    assert reason == ("the route could not be computed: PermissionError: "
                      ".factory/holdout: a file inside the holdout cannot "
                      "be read"), reason
    assert "[Errno 13]" not in reason and str(root) not in reason, reason
    routed = [p for p in obj["problems"]
              if p["code"] == "section_failed"]
    assert len(routed) == 1, (routed, obj)
    assert routed[0]["text"] == ("the route raised: PermissionError: "
                                 ".factory/holdout: a file inside the "
                                 "holdout cannot be read"), routed
    assert "[Errno 13]" not in routed[0]["text"], routed
    # the object any plain caller reads holds no private key
    assert status_report._ROUTE_FAULT_FULL not in obj, obj.keys()

    # the briefing reads the wall's word
    brief = status_report.briefing(root, "sess-275-route", "startup")
    assert "[Errno 13]" not in brief and str(root) not in brief, brief
    assert ".factory/holdout: a file inside the holdout" in brief, brief

    # the command puts the full text back for a caller the wall admits
    impl_key = write_marker(root, session_id="sess-275-route-impl",
                            agent_type=_IMPL)
    walled_inv = SimpleNamespace(root=root, caller_key=impl_key, stdin_tty=False,
                                 environ={}, start=str(root))
    walled = cmd_status.run(walled_inv, SimpleNamespace(fix=False, wave=""))
    assert "[Errno 13]" not in walled.text, walled.text
    assert status_report._ROUTE_FAULT_FULL not in walled.data, walled.data.keys()
    admitted_inv = SimpleNamespace(root=root, caller_key="", stdin_tty=True,
                                   environ={}, start=str(root))
    admitted = cmd_status.run(admitted_inv, SimpleNamespace(fix=False,
                                                            wave=""))
    assert "[Errno 13]" in admitted.text, admitted.text
    assert str(root) in admitted.text, admitted.text
    admitted_obj = admitted.data
    assert status_report._ROUTE_FAULT_FULL not in admitted_obj, \
        admitted_obj.keys()
    assert admitted_obj["next"]["args"]["reason"] == (
        f"the route could not be computed: {_route_exc(root)}"), \
        admitted_obj["next"]
    assert status_report._ROUTE_FAULT_FULL not in obj
    # the admitted caller's problem is restored to the base's own line —
    # the text, the fix and nothing else (the pass's second check on
    # ORCH-1649, part 2: the restore's in-place update is pinned)
    restored = [p for p in admitted_obj["problems"]
                if p["code"] == "section_failed"]
    assert restored == [{"code": "section_failed",
                         "text": f"the route raised: {_route_exc(root)}",
                         "fix": "vsdd status"}], restored
    walled_obj = walled.data
    walled_problem = [p for p in walled_obj["problems"]
                      if p["code"] == "section_failed"]
    assert walled_problem == [{
        "code": "section_failed",
        "text": "the route raised: PermissionError: .factory/holdout: "
        "a file inside the holdout cannot be read",
        "fix": "vsdd status",
    }], walled_problem


def test_a_folder_whose_name_begins_like_the_wall_names_no_place(tmp_path,
                                                                 monkeypatch):
    """The pass's sentence C: an error names a holdout place where
    `.factory/holdout` stands in it as whole path parts — behind the stem a
    `/`, a quote, a blank, a bracket or the text's end. An error that names
    `.factory/holdout-notes/x.md`, a folder outside the wall, is the base's
    line for every caller."""
    from vsdd.state import route, status_report

    root = _mounted(tmp_path, "noteword")

    def faults(root_arg):
        raise RuntimeError("cannot read .factory/holdout-notes/x.md: boom")

    monkeypatch.setattr(route, "next_step", faults)
    obj = status_report.status(root)
    reason = obj["next"]["args"]["reason"]
    assert reason == ("the route could not be computed: cannot read "
                      ".factory/holdout-notes/x.md: boom"), reason
    routed = [p for p in obj["problems"] if p["code"] == "section_failed"]
    assert routed[0]["text"] == ("the route raised: cannot read "
                                 ".factory/holdout-notes/x.md: boom"), routed
    assert status_report._ROUTE_FAULT_FULL not in obj, obj.keys()


def test_the_validate_fix_of_a_folded_line_names_who_can_read(tmp_path):
    """The pass's (G7), ORCH-1650: the fix of a folded ``validate_failed``
    says who can see the files — `vsdd validate names each one` is not so
    for a caller the wall does not admit — and an admitted caller's fix is
    the base's. Words alone, read in process at the check."""
    from vsdd.state import status_checks

    root = _mounted(tmp_path, "fixworld")
    architecture = root / ".factory" / "specs" / "architecture"
    architecture.mkdir(parents=True, exist_ok=True)
    (architecture / "SS-02.md").write_text(
        "---\nid: SS-02\n---\n# no title, no status\n", encoding="utf-8")
    hold = root / HOLDOUT
    hold.mkdir(exist_ok=True)
    (hold / "HS-77.md").write_text("---\nid: HS-77\n---\n# HS-77\n",
                                   encoding="utf-8")
    impl_key = write_marker(root, session_id="sess-275-fix-impl",
                            agent_type=_IMPL)
    walled = status_checks.checks(root, {}, _inv(root, impl_key))
    failed = [p for p in walled if p["code"] == "validate_failed"]
    assert len(failed) == 1, (failed, walled)
    assert failed[0]["fix"] == (
        "the product-owner runs vsdd validate, which names each one; fix "
        "or waive the files, then flush"), failed
    admitted = status_checks.checks(root, {}, _inv(root, "", tty=True))
    shown = [p for p in admitted if p["code"] == "validate_failed"]
    assert len(shown) == 1, (shown, admitted)
    assert shown[0]["fix"] == status_checks._VALIDATE_FIX_BASE, shown


def test_the_fold_takes_a_walled_file_s_warning(tmp_path):
    """The pass's (G8), the report's one unheld mutant — a walled file's
    WARNING passing validate's fold, the fold made for errors alone.
    Measured: a file behind the wall CAN draw one — a story that is a
    link into the holdout, its target carrying no criteria heading, draws
    the ``criterion_unread`` warning at the link's own path, and the link
    resolves behind the wall. A walled caller reads the count and no word
    of the warning; a caller the wall admits reads the warning. RED with
    the fold letting warnings through."""
    _skip_if_root()
    root, home, _run_id = _world(tmp_path)
    # the link's target is the walled file; its content carries a story's
    # frontmatter whose kind has a tests stage and whose body holds no
    # criteria heading — the warning `criterion_unread` draws at the link's
    # own path, which resolves behind the wall
    (root / HOLDOUT / "HS-77.md").write_text(
        "---\nid: HS-77\ntitle: T\nkind: feature\npriority: P1\n"
        "criticality: high\ncontracts: [BC-1.01.005]\n---\n\n"
        "## Acceptance criteria\n\nThe words, and no heading of a "
        "criterion.\n", encoding="utf-8")
    place = root / ".factory" / "stories" / "E-9"
    place.mkdir(parents=True)
    (place / "S-9.77.md").symlink_to(
        Path("..", "..", "holdout", "HS-77.md"))
    impl_key = write_marker(root, session_id="sess-275-warn-impl",
                            agent_type=_IMPL)
    code, out, err = real(root, home, "validate", "--json", key=impl_key)
    assert code == 1, (code, out, err)
    assert "S-9.77" not in out, out
    assert "criterion_unread" not in out, out
    assert str(root) not in out, out
    data = _answer(out)
    word = data["problems"][0]["message"]
    assert word.startswith(
        "2 file(s) or folder(s) inside the holdout wall"), (word, data)
    owner_key = write_marker(root, session_id="sess-275-warn-owner",
                             agent_type=_OWNER)
    code, out, err = real(root, home, "validate", "--json", key=owner_key)
    data = _answer(out)
    warnings = [p for p in data.get("warnings", [])
                if p["path"] == ".factory/stories/E-9/S-9.77.md"]
    assert len(warnings) == 1, (warnings, data)


def test_the_plain_reader_of_a_refused_walled_ask_answers_absent(
        tmp_path, monkeypatch):
    """The pass's (G4), the round's C1-1 measured to its end: under 3.11 to
    3.13 a plain reader of the waled place — ``spikes_list`` with no list,
    and ``spike_entry`` and ``named_entry`` where they read the walled
    place — whose ASK of the place itself refuses reads the 3.14 answer of
    an absent place: no raise and no entry; a list passed afterwards
    records the folder once. No line of the reader moves: the branch is
    held by tests alone. RED with the branch raising where no list is
    passed."""
    from vsdd.state import spikes

    root, place = _spike_world(tmp_path)
    _stage_the_walled_ask(place, monkeypatch)

    entries = spikes.spikes_list(root)
    assert entries == [], entries
    assert spikes.named_entry(root, "no-such-name") is None
    assert spikes.spike_entry(root, "no-such-agent", None) is None
    unreadable: list[str] = []
    again = spikes.spikes_list(root, unreadable=unreadable)
    assert again == [], again
    assert unreadable == [".factory/holdout/evaluations/_spikes"], unreadable


@pytest.mark.parametrize("heading", [
    "AC-1: Title",
    "AC-1: Title (BC-9.99.999)",
    "AC-1: Title (...)",
])
def test_the_criterion_refusal_advises_a_working_heading(heading):
    """The pass's (G6), ORCH-1462's words for the lines the round's words
    named twice or cured badly: a line with no bracket is told so — no
    bracket named where the line holds none, the words after the id named
    once — and where the line holds no contract the story lists, the
    advised heading carries the story's contract, so writing the advice
    draws no second refusal (540 of the round's 1,852 twice-refused
    advices). RED with the listed-contract fallback taken out and with the
    bracketless tail's words back."""
    from vsdd.state import artifacts

    body = f"{_STORY_HEAD}### {heading}\nThe criterion's words.\n"
    problems = artifacts._check_criteria(
        ".factory/stories/E-9/S-9.01.md", {"contracts": ["BC-1.01.005"]},
        body)
    refusals = [p for p in problems if p.code == "criterion_contract"]
    assert len(refusals) == 1, [(p.code, p.message) for p in problems]
    message = refusals[0].message
    assert "follow the bracket" not in message, message
    if "(" in heading or "[" in heading:
        # the bracket named where the line holds one, once
        assert "the words ': Title' stand between the id and the bracket" \
            in message, message
    else:
        assert "between the id and the bracket" not in message, message
        assert "the line holds no '(<contract>)' after the id" in message, \
            message
        assert "the words ': Title' follow the id" in message, message
    assert "names none of the story's contracts (BC-1.01.005)" in message, \
        message
    advised = "### AC-1 (BC-1.01.005)"
    assert f"Write the heading alone as '{advised}'." in message, message
    rewritten = f"{_STORY_HEAD}{advised}\nThe criterion's words.\n"
    taken = artifacts._check_criteria(
        ".factory/stories/E-9/S-9.01.md", {"contracts": ["BC-1.01.005"]},
        rewritten)
    assert taken == [], [(p.code, p.message) for p in taken]


def test_the_criterion_refusal_names_a_missing_number():
    """The pass's (G6): where the id has no number the reason says so and
    the advice is the form, not a literal the rule refuses — the round's
    advice for these lines was '### AC-N', which, written, drew the same
    refusal again (1,312 of the twice-refused advices)."""
    from vsdd.state import artifacts

    body = f"{_STORY_HEAD}### AC-X: Title\nThe criterion's words.\n"
    problems = artifacts._check_criteria(
        ".factory/stories/E-9/S-9.01.md", {"contracts": ["BC-1.01.005"]},
        body)
    refusals = [p for p in problems if p.code == "criterion_contract"]
    assert len(refusals) == 1, [(p.code, p.message) for p in problems]
    message = refusals[0].message
    assert "the id 'AC-X' holds no number" in message, message
    assert "Write the heading alone as '### AC-N'." not in message, message
    assert "The heading line ends with the bracket" in message, message


# ------------------------------------------------ the pass's second fixer ---


def test_the_worktree_rename_and_the_copy_fold_in_the_uncommitted_line(
        tmp_path):
    """The second check's part 1 on ORCH-1291, the -z grammar whole: a
    WORKTREE rename pairs the original path in the -z stream (git writes
    `XY new\\0old\\0` where the Y column is R), and a copy (C) record
    pairs it too. A tracked holdout with a staged change, a state file
    renamed in the worktree under `git add -N`, a copy staged out of the
    holdout under `status.renames copies`, measured through the real
    bin/vsdd: no walled answer holds a name of the holdout, the count is
    of entries, and the product-owner reads the base's line. RED with the
    pairing on the X column alone (the holdout's own record is judged by
    the wrong record and shown)."""
    _skip_if_root()
    root, home, _run_id = _world(tmp_path)
    from .state_fixtures import git as state_git

    state_git(root / ".factory", "add", "-A", "--", "holdout")
    state_git(root / ".factory", "-c", "user.name=Factory Test",
              "-c", "user.email=factory@example.test",
              "commit", "-qm", "factory: the holdout scenario")
    (root / ".factory" / "notes").mkdir(exist_ok=True)
    (root / ".factory" / "notes" / "a-old.md").write_text("draft\n",
                                                          encoding="utf-8")
    state_git(root / ".factory", "add", "notes/a-old.md")
    state_git(root / ".factory", "-c", "user.name=Factory Test",
              "-c", "user.email=factory@example.test",
              "commit", "-qm", "factory: the draft")
    (root / ".factory" / "notes" / "a-old.md").rename(
        root / ".factory" / "notes" / "a-new.md")
    state_git(root / ".factory", "add", "-N", "notes/a-new.md")
    (root / ".factory" / "out-copy.md").write_text(
        (root / SCENARIO).read_text(encoding="utf-8"), encoding="utf-8")
    (root / SCENARIO).write_text(
        "---\nid: HS-77\ntitle: the queue drains out of order\n---\n"
        "# HS-77\n\nChanged after the commit.\n", encoding="utf-8")
    state_git(root / ".factory", "config", "status.renames", "copies")
    state_git(root / ".factory", "add", "holdout/HS-77.md", "out-copy.md")

    word = ("2 path(s) inside the holdout wall hold uncommitted changes; "
            "the product-owner runs: vsdd status")
    walled_keys = [
        write_marker(root, session_id="sess-275-wtren-impl",
                     agent_type=_IMPL),
        spp.caller_key(root),
    ]
    for key in walled_keys:
        code, out, err = real(root, home, "status", "--json", key=key)
        assert code == 0, (code, out, err)
        for name in ("HS-77", "out-copy"):
            assert name not in out, (name, out)
        data = _answer(out)
        lines = [p["text"] for p in data["problems"]
                 if p["code"] == "uncommitted_state"]
        # the worktree rename outside the wall is named; the holdout's own
        # change and the copy out of it fold, the count of entries
        assert lines == [
            "the state directory holds uncommitted changes: "
            "R notes/a-old.md -> notes/a-new.md. " + word], (lines, data)
    owner_key = write_marker(root, session_id="sess-275-wtren-owner",
                             agent_type=_OWNER)
    code, out, err = real(root, home, "status", "--json", key=owner_key)
    data = _answer(out)
    lines = [p["text"] for p in data["problems"]
             if p["code"] == "uncommitted_state"]
    assert len(lines) == 1, (lines, data)
    for name in ("holdout/HS-77.md", "-> out-copy.md", "a-old.md"):
        assert name in lines[0], (name, lines)
    assert "inside the holdout wall" not in lines[0], lines


def test_the_uncommitted_line_folds_everything_when_the_records_disagree(
        tmp_path, monkeypatch):
    """The second check's fail-closed arm on ORCH-1291: the printed
    listing and the -z stream answer one record a line; where their
    numbers ever disagree, no entry is judged by the wrong record —
    EVERY entry folds, the count is of entries. Staged at the records
    (the listings agree in every world git writes). RED with the guard
    out: the ask leaves by the wrong record's index."""
    from vsdd.state import status_checks

    root = _mounted(tmp_path, "misaligned")
    hold = root / HOLDOUT
    hold.mkdir(exist_ok=True)
    (hold / "HS-9.md").write_text("---\nid: HS-9\n---\n# HS-9\n",
                                  encoding="utf-8")
    notes = root / ".factory" / "notes"
    notes.mkdir(exist_ok=True)
    (notes / "z.md").write_text("z\n", encoding="utf-8")
    monkeypatch.setattr(status_checks, "_porcelain_records",
                        lambda _root: [])
    impl_key = write_marker(root, session_id="sess-275-align-impl",
                            agent_type=_IMPL)
    problems = status_checks._check_uncommitted(
        root, {}, _inv(root, impl_key))
    texts = [p["text"] for p in problems if p["code"] == "uncommitted_state"]
    assert texts == [
        "2 path(s) inside the holdout wall hold uncommitted changes; "
        "the product-owner runs: vsdd status"], (texts, problems)


def test_the_sections_handler_hears_the_wall(tmp_path, monkeypatch):
    """The second check's part 1 on ORCH-1649, the (G11) line at the
    sections' loop: a section's checks that cannot run answer a caller
    the wall does not admit ``check_failed`` with the gate's refusal line
    and the wall's remedy — the one home of (G3)(a) — and an admitted
    caller reads the base's line. RED with ``line = None`` in the
    handler (the walled branch never taken)."""
    from vsdd.state import cmd_status, status_checks, status_report

    root = _mounted(tmp_path, "sections")
    exc = PermissionError(13, "Permission denied",
                          str(root / ".factory" / "holdout" / "HS-9.md"))

    def raising(root_arg, obj_arg, inv_arg):
        raise exc

    stub = SimpleNamespace(checks=raising)
    monkeypatch.setattr(status_report, "verbs_of", lambda section: stub)
    impl_key = write_marker(root, session_id="sess-275-section-impl",
                            agent_type=_IMPL)
    # the roster walk (the confirm's M-B3: the main session's key and every
    # row of the wall table at the sections' loop's own ask, beside the
    # no-key caller): every row the wall denies reads the refusal line and
    # the wall's remedy, the admitted rows the base's line
    walled_walkers: list = []
    admitted_walkers: list = []
    roster = _roster()
    assert "main" in roster and _ADMITTED_ROWS <= set(roster), roster
    for number, row in enumerate(roster):
        key = (spp.caller_key(root) if row == "main" else
               write_marker(root, session_id="sess-383-section-%d" % number,
                            agent_type=row))
        (admitted_walkers if row in _ADMITTED_ROWS else walled_walkers).append(
            (row, _inv(root, key)))
    walled_walkers.append(("an agent type with no row", _inv(
        root, write_marker(root, session_id="sess-383-section-no-row",
                           agent_type="vsdd-factory:no-such-row"))))
    walled_walkers.append(("a well-formed key that names no marker",
                           _inv(root, "0123456789abcdef" * 2)))
    # the walled callers walk the implementer and the call with no key and
    # no terminal (B3 of the r2 review, at the sections' loop's own ask)
    for who, asking in ([("the implementer", _inv(root, impl_key)),
                         ("no key and no terminal",
                          _inv(root, "", tty=False))] + walled_walkers):
        walled = cmd_status._section_checks(root, {}, asking)
        assert len(walled) == len(status_report.SECTIONS), (who, walled)
        for section, problem in zip(status_report.SECTIONS, walled):
            assert problem["code"] == "check_failed", (who, problem)
            assert problem["text"] == (
                f"the {section.id} section's checks could not run: "
                "PermissionError: .factory/holdout: a file inside the holdout "
                "cannot be read"), (who, problem)
            assert problem["fix"] == status_checks._WALL_REMEDY, (who, problem)
        # ORCH-1896's hold over the whole walled answer: an extra key on the
        # walled problem, or a second problem beside it, that carries
        # str(exc) is seen by no field-shaped assertion
        dumped = json.dumps(walled, default=str)
        assert "HS-9" not in dumped and str(root) not in dumped, dumped
        assert "Errno" not in dumped, dumped
    for who, asking in ([("no key on a terminal", _inv(root, "", tty=True))]
                        + admitted_walkers):
        admitted = cmd_status._section_checks(root, {}, asking)
        for section, problem in zip(status_report.SECTIONS, admitted):
            assert problem["text"] == (
                f"the {section.id} section's checks could not run: {exc}"), \
                (who, problem)
            assert "fix what it names" in problem["fix"], (who, problem)


def test_the_machine_fault_s_detail_carries_the_walls_word(
        tmp_path, monkeypatch):
    """The second check's part 3 on ORCH-1649, the machine arm of the
    route's fold: a git fault whose own text names a holdout place (the
    interpreter's error under 3.11 to 3.13 carries the absolute place)
    rides to every reader with the wall's word in the problem's detail,
    and the command puts the interpreter's text back for a caller the
    wall admits. RED with the arm out (the detail is the interpreter's,
    the absolute place, for every reader)."""
    import subprocess

    from vsdd.state import cmd_status, route, status_report

    root = _mounted(tmp_path, "machineworld")
    fault = subprocess.CalledProcessError(
        1, ["git", "ls-files", "--",
            str(root / ".factory" / "holdout" / "HS-9.md")])

    def faults(root_arg):
        raise fault

    monkeypatch.setattr(route, "next_step", faults)
    obj = status_report.status(root)
    reason = obj["next"]["args"]["reason"]
    assert reason == ("the route could not be computed: a git command "
                      "failed (exit 1); check the repository, then run "
                      "vsdd status again"), reason
    problem = [p for p in obj["problems"] if p["code"] == "section_failed"]
    assert len(problem) == 1, (problem, obj)
    assert problem[0]["detail"] == (
        "CalledProcessError: .factory/holdout: a file inside the holdout "
        "cannot be read"), problem
    assert "HS-9" not in problem[0]["detail"], problem

    impl_key = write_marker(root, session_id="sess-275-machine-impl",
                            agent_type=_IMPL)
    walled = cmd_status.run(
        SimpleNamespace(root=root, caller_key=impl_key, stdin_tty=False,
                        environ={}, start=str(root)),
        SimpleNamespace(fix=False, wave=""))
    assert "[Errno 13]" not in walled.text, walled.text
    assert str(root) not in walled.text, walled.text
    admitted = cmd_status.run(
        SimpleNamespace(root=root, caller_key="", stdin_tty=True,
                        environ={}, start=str(root)),
        SimpleNamespace(fix=False, wave=""))
    admitted_problem = [p for p in admitted.data["problems"]
                        if p["code"] == "section_failed"]
    assert admitted_problem[0]["detail"] == str(fault), admitted_problem
    assert str(root) in admitted_problem[0]["detail"], admitted_problem


def test_the_route_fault_s_full_text_rides_in_no_object(tmp_path,
                                                        monkeypatch):
    """The second check's r2-C1-1: the full text never rides IN the
    object under a key — the route's part lays it straight onto the
    one-slot channel and clears the channel at its own start, so every
    builder of the object (the command's own ::status, and the builder
    of the round behind co-final-product-144, which builds with
    ``_object`` and ``fit`` and pops nothing) answers an object with no
    key, and :func:`take_route_fault` still hands the command the full
    text. RED with the text stored in the object again."""
    from vsdd.state import cmd_status, route, status_report

    root = _mounted(tmp_path, "objectworld")

    def faults(root_arg):
        raise _route_exc(root)

    monkeypatch.setattr(route, "next_step", faults)
    obj = status_report._object(root, events_dir=None, now=None)
    dumped = json.dumps({key: value for key, value in obj.items()
                         if key != "_events_dir"}, default=str)
    assert status_report._ROUTE_FAULT_FULL not in obj, obj.keys()
    assert "[Errno 13]" not in dumped, dumped
    assert str(root) not in dumped, dumped
    assert ".factory/holdout: a file inside the holdout" in dumped, dumped
    full = status_report.take_route_fault()
    assert full["problem"]["text"] == f"the route raised: {_route_exc(root)}", \
        full
    assert status_report.take_route_fault() is None
    # the command still restores it, for an admitted caller
    obj = status_report.status(root)
    restored = cmd_status._restore_route_fault(obj, _inv(root, "", tty=True))
    assert restored["next"]["args"]["reason"] == (
        f"the route could not be computed: {_route_exc(root)}"), restored[
        "next"]
    problem = [p for p in restored["problems"]
               if p["code"] == "section_failed"]
    assert problem == [{"code": "section_failed",
                        "text": f"the route raised: {_route_exc(root)}",
                        "fix": "vsdd status"}], problem


def test_the_lock_row_s_fix_stands_over_the_folds_word(tmp_path):
    """The second check's part 1 on r2-C2-1: the folded line's fix
    replaces the base line only — where a locking survey's lock row
    stands, the fix is the lock sentence and the fold's word leaves it
    (the arm's condition pinned). The walled file draws a problem the
    flush's per-file refusal does not (a dangling contract reference,
    `refused_paths` asking the checks with the references off), so the
    lock sentence is what the check gives. RED with the condition made
    True (the lock sentence replaced by the fold's word)."""
    from vsdd.state import status_checks

    root = _mounted(tmp_path, "lockrow")
    hold = root / HOLDOUT
    hold.mkdir(exist_ok=True)
    (hold / "HS-777.md").write_text(
        "---\nid: HS-777\ntitle: T\nstatus: active\n"
        "contracts: [BC-1.01.007]\n---\n# HS-777\n\nWords.\n",
        encoding="utf-8")
    impl_inv = _inv(root, write_marker(root, session_id="sess-275-lockrow",
                                       agent_type=_IMPL))
    without_lock = status_checks._check_validate(root, {}, impl_inv)
    assert without_lock[0]["fix"] == (
        "the product-owner runs vsdd validate, which names each one; fix "
        "or waive the files, then flush"), without_lock
    locks = {"locks": [{"workflow": "maintain", "stale": False,
                        "run": "r-275", "subject": "S-9",
                        "session": "sess-275-lockrow", "seen": "just now",
                        "stale_at": "2026-12-09T12:00:00"}]}
    with_lock = status_checks._check_validate(root, locks, impl_inv)
    assert with_lock[0]["text"].endswith(WALL_WORD), with_lock
    assert with_lock[0]["fix"] == (
        "a run of maintain is unfinished: its files are checked when it "
        "ends; it continues when /vsdd-factory:maintain is typed again "
        "in its own session, or in any session after "
        "2026-12-09T12:00:00"), with_lock


def test_the_checks_home_hears_a_call_with_no_inv(tmp_path, monkeypatch):
    """The second check's part 2 on r2-C2-1: the one home answers one way
    for one call — a call with no invocation object reads as the
    terminal's own call (the admitted one), so an error that names the
    holdout reads the base's line. RED with ``inv is not None`` in the
    home's question (the one call answered two ways)."""
    from vsdd.state import status_checks

    root = _mounted(tmp_path, "noinv")
    exc = PermissionError(13, "Permission denied",
                          str(root / ".factory" / "holdout" / "HS-9.md"))

    def refuses(*a, **k):
        raise exc

    monkeypatch.setattr(status_checks, "_check_commands", refuses)
    failed = [p for p in status_checks.checks(root, {}, None)
              if p["code"] == "check_failed"]
    assert len(failed) == 1, (failed,)
    assert failed[0]["text"] == f"the commands check could not run: {exc}", \
        failed
    assert failed[0]["fix"] == "fix what it names, then run vsdd status " \
        "again", failed


def test_names_place_under_holdout_takes_no_backslash_folder():
    """The second check's part 4 on r2-C2-1: a backslash in an error's
    text names a file of its own, no folder of the wall — the product
    runs on macOS and Linux, where the backslash is the name's own
    letter. ``.factory\\holdout-notes`` is a folder outside the wall. And
    the look-alike BEFORE the stem (M-D2 of the confirm, the r2 review's
    D2): the stem stands twice in the text, a folder named
    ``.factory/holdout-old`` before it, and the place under the wall is
    named all the same — the predicate ``cmd_validate._judged_path`` asks."""
    from vsdd.state.artifacts import names_place_under_holdout

    assert names_place_under_holdout(
        "cannot read .factory\\holdout-notes/x.md: boom") is False
    assert names_place_under_holdout(
        "cannot read .factory\\holdout\\x.md: boom") is False
    assert names_place_under_holdout(
        "cannot read '<root>/.factory/holdout/x.md': boom") is True
    assert names_place_under_holdout(
        "[Errno 13] Permission denied: "
        "'/p/.factory/holdout-old/proj/.factory/holdout/HS-9.md'") is True
    assert names_place_under_holdout(
        "cannot read "
        ".factory/holdout-old/proj/.factory/holdout/HS-9.md") is True
    assert names_place_under_holdout(
        "cannot read .factory/holdout/HS-9.md beside "
        ".factory/holdout-old/x.md") is True


def test_the_folded_fix_promises_the_reading_where_validate_sees_not(
        tmp_path):
    """The second check's part 5 on r2-C2-1, through the real bin/vsdd:
    where a walled item is a dangling link, the status's folded fix
    promises no naming — the product-owner's own `vsdd validate` names
    no such file (the walk sees it not, measured) — and reads the
    holdout instead; where every walled item stands, the fix is the
    base's naming promise (the landed test above). RED with the naming
    promised in the dangling world."""
    _skip_if_root()
    root, home, _run_id = _world(tmp_path)
    (root / HOLDOUT / "HS-83.md").symlink_to(Path("..", "notes",
                                                  "absent.md"))
    impl_key = write_marker(root, session_id="sess-275-dangle-impl",
                            agent_type=_IMPL)
    code, out, err = real(root, home, "status", "--json", key=impl_key)
    assert code == 0, (code, out, err)
    data = _answer(out)
    problems = [p for p in data["problems"]
                if p["code"] == "validate_failed"]
    assert len(problems) == 1, (problems, data)
    assert problems[0]["fix"] == (
        "the product-owner runs vsdd validate and reads the holdout; fix "
        "or waive the files, then flush"), problems
    owner_key = write_marker(root, session_id="sess-275-dangle-owner",
                             agent_type=_OWNER)
    code, out, err = real(root, home, "validate", "--json", key=owner_key)
    assert code == 1, (code, out, err)
    data = _answer(out)
    paths = {p["path"] for p in data["problems"]}
    assert (HOLDOUT + "/HS-77.md") in paths, (paths, data)
    assert not any(path.endswith("HS-83.md") for path in paths), (paths, data)


# ------------------- the repair's further form: the wall's admission walked ---
#
# The independent reviewer's first look at the report's repair laid breaks of
# its own that passed a true forbidden cell while every test of the round
# stayed green: five of them in the fold's own ask of the admission
# (``state/artifacts.py::reads_holdout``, which asks the gate's rule R1,
# ``gates/planlib.py::reads_holdout``, and never copies it). The table's
# five rows lay the same breaks in the gate's function; both spellings are
# held. The tests below walk the class, not that list: WHO the wall admits,
# over every row of the shipped wall table and every shape a caller's key
# can take, and WHERE the project stands, over every way its place can be
# named.


#: The rows of the wall table whose agents rule R1 admits behind the holdout
#: wall. Said here, never read from the table: every other row is denied.
_ADMITTED_ROWS = frozenset({
    "vsdd-factory:holdout-evaluator",
    "vsdd-factory:product-owner",
    "vsdd-factory:scenario-reviewer",
})

#: What a caller the wall admits reads of the 78 world's scenario: the
#: base's three lines.
_OPEN_LINES = [
    (SCENARIO, "frontmatter_invalid"),
    (SCENARIO, "frontmatter_invalid"),
    (SCENARIO, "id_mismatch"),
]

#: What a caller the wall does not admit reads: the fold's one line.
_FOLD_LINES = [(HOLDOUT, "holdout_walled")]


def _roster() -> list[str]:
    """Every row of the shipped wall table that stands for a caller:
    ``main``, ``other`` and each agent type. A caller's row carries
    ``read_deny``; the table ``[callers]`` beside them carries none."""
    from vsdd.hooks.policy import tables

    return sorted(name for name, data in tables().walls.items()
                  if isinstance(data, dict) and "read_deny" in data)


def _ask(place, home, *args, key="", cwd=None, terminal=False):
    """One run of the real ``bin/vsdd`` as the 78 round's ``real`` makes it,
    with the three things that helper fixes left to the caller: how the
    project's place is named, the working folder, and whether the standard
    input is a terminal (the slave end of a pseudo-terminal)."""
    import subprocess

    from .test_co_final_product_78_round import BIN

    env = {"HOME": str(home), "PATH": os.environ["PATH"],
           "PYTHONDONTWRITEBYTECODE": "1"}
    for name in ("UV_CACHE_DIR", "UV_PYTHON", "LANG", "LC_ALL", "TMPDIR"):
        if os.environ.get(name):
            env[name] = os.environ[name]
    if key:
        env["VSDD_CALLER"] = key
    master = slave = None
    try:
        if terminal:
            import pty

            master, slave = pty.openpty()
        done = subprocess.run(
            [str(BIN), "-C", str(place), *args], env=env,
            stdin=slave if terminal else subprocess.DEVNULL,
            capture_output=True, text=True, timeout=300, cwd=cwd)
    finally:
        for end in (master, slave):
            if end is not None:
                os.close(end)
    return done.returncode, done.stdout, done.stderr


def _validate_lines(place, home, key="", **how):
    code, out, err = _ask(place, home, "validate", "--json", key=key, **how)
    assert code == 1, (code, out, err)
    data = _answer(out)
    return [(p["path"], p["code"]) for p in data["problems"]], data, out


def test_the_wall_admits_by_the_row_for_every_row_and_every_key(tmp_path):
    """Rule R1 through the real ``bin/vsdd``, the class and not a list: of
    EVERY row of the shipped wall table, the three that hold no ``holdout``
    in ``read_deny`` read the 78 world's scenario as the base printed it,
    and every other row — the spike row and the three other reviewers
    among them — reads the fold's one line, the wall's word, no name and
    no place. And every shape of a key: an agent type that has no row, a
    well-formed key that names no marker, no key without a terminal, and a
    key whose marker was already read once all read the fold; the
    product-owner's key on its first call and a call with no key on a
    terminal read the base's lines."""
    root, home, _run_id = _world(tmp_path)
    roster = _roster()
    assert {"main", "other", _IMPL, "vsdd-factory:spike-runner",
            "vsdd-factory:code-reviewer"} <= set(roster), roster
    assert _ADMITTED_ROWS <= set(roster), roster

    def folded(who, key="", **how):
        lines, data, out = _validate_lines(root, home, key, **how)
        assert lines == _FOLD_LINES, (who, lines, data)
        assert data["problems"][0]["message"] == WALL_WORD, (who, data)
        assert "HS-77" not in out and str(root) not in out, (who, out)

    def opened(who, key="", **how):
        lines, data, out = _validate_lines(root, home, key, **how)
        assert lines == _OPEN_LINES, (who, lines, data)
        assert "holdout_walled" not in out, (who, out)

    for number, row in enumerate(roster):
        key = (spp.caller_key(root) if row == "main" else
               write_marker(root, session_id="sess-275-walk-%d" % number,
                            agent_type=row))
        (opened if row in _ADMITTED_ROWS else folded)(row, key)

    folded("an agent type that has no row",
           write_marker(root, session_id="sess-275-walk-no-row",
                        agent_type="vsdd-factory:no-such-row"))
    folded("a well-formed key that names no marker", "0123456789abcdef" * 2)
    folded("no key and no terminal")
    once = write_marker(root, session_id="sess-275-walk-once",
                        agent_type=_OWNER)
    opened("the product-owner's key on its first call", once)
    folded("the same key again: a marker is read once", once)
    opened("no key on a terminal", terminal=True)


def _status_texts(place, home, key="", **how):
    code, out, err = _ask(place, home, "status", "--json", key=key, **how)
    assert code == 0, (code, out, err)
    return {p["code"]: p["text"] for p in _answer(out)["problems"]}, out


def test_the_wall_holds_however_the_project_s_place_is_named(tmp_path):
    """Where the project stands, over every way its place can be named,
    through the real ``bin/vsdd``: the 78 world with a state file that is a
    link INTO the holdout (judged where it resolves) is asked by its own
    path, through a symbolic link to the project, with a trailing slash,
    by a relative path from the folder above it, and through ``..``: a
    caller the wall does not admit reads the fold's one line with both
    files counted, and neither the scenario's name nor the link's. RED
    where the project's place is taken as it is written and not where it
    resolves (the link's problems are then shown through the linked
    place)."""
    root, home, _run_id = _world(tmp_path)
    place = root / ".factory" / "stories" / "E-9"
    place.mkdir(parents=True)
    (place / "S-9.77.md").symlink_to(Path("..", "..", "holdout", "HS-77.md"))
    by_link = tmp_path / "by-link"
    by_link.symlink_to(root, target_is_directory=True)
    above = root.parent
    ways = [
        ("its own path", str(root), None),
        ("a symbolic link to the project", str(by_link), None),
        ("the link with a trailing slash", str(by_link) + "/", None),
        ("its own path with a trailing slash", str(root) + "/", None),
        ("a relative path from the folder above", root.name, str(above)),
        ("a relative path with a dot and a slash", "./" + root.name + "/",
         str(above)),
        ("a path through two dots", str(root / ".factory" / ".."), None),
    ]
    both = WALL_WORD.replace("1 ", "2 ", 1)
    for number, (way, named, cwd) in enumerate(ways):
        key = write_marker(root, session_id="sess-275-way-%d" % number,
                           agent_type=_IMPL)
        lines, data, out = _validate_lines(named, home, key, cwd=cwd)
        assert lines == _FOLD_LINES, (way, lines, data)
        assert data["problems"][0]["message"] == both, (way, data)
        assert "HS-77" not in out and "S-9.77" not in out, (way, out)
    key = write_marker(root, session_id="sess-275-way-status",
                       agent_type=_IMPL)
    texts, out = _status_texts(by_link, home, key)
    assert texts.get("validate_failed") == both, texts
    assert "HS-77" not in out and "S-9.77" not in out, out


def test_the_uncommitted_line_walks_the_rows_and_the_keys(tmp_path):
    """The uncommitted line's own admission, walked over every row of the
    shipped wall table and every shape of a key through ``status --json``
    in the record world (the reviewer's K1u and K4u of the r2 review): a
    caller the wall does not admit reads ``1 path(s) inside the holdout
    wall ...`` and no name of the record; a caller the wall admits reads
    the base's line that names ``holdout/evaluations/``. RED first with
    the line's own ask widened to admit the ``-reviewer`` rows (the three
    reviewer rows then read the base's line, K1u), and with the line
    admitting the product-owner alone among the callers that carry a key
    (the holdout evaluator and the scenario reviewer then read the wall's
    word, K4u, which opens no walled cell and is held all the same once
    the admitted callers' lines are pinned here)."""
    root, home, _run_id = _world(tmp_path)
    from .state_fixtures import git as state_git

    state_git(root / ".factory", "add", "-A", "--", "holdout")
    state_git(root / ".factory", "-c", "user.name=Factory Test",
              "-c", "user.email=factory@example.test",
              "commit", "-qm", "factory: the holdout scenario")
    record = root / HOLDOUT / "evaluations" / "c-1" / "x.json"
    record.parent.mkdir(parents=True)
    record.write_text('{"nope": true, "marker": "ZEBRA-QUARTZ"}\n',
                      encoding="utf-8")
    base = ("the state directory holds uncommitted changes: "
            "?? holdout/evaluations/")
    word = ("1 path(s) inside the holdout wall hold uncommitted changes; "
            "the product-owner runs: vsdd status")

    def walked(who, key="", **how):
        texts, out = _status_texts(root, home, key, **how)
        return texts.get("uncommitted_state"), out, who

    roster = _roster()
    assert {"vsdd-factory:code-reviewer", "vsdd-factory:security-reviewer",
            "vsdd-factory:ui-reviewer"} <= set(roster), roster
    for number, row in enumerate(roster):
        key = (spp.caller_key(root) if row == "main" else
               write_marker(root, session_id="sess-383-walk-%d" % number,
                            agent_type=row))
        text, out, who = walked(row, key)
        if row in _ADMITTED_ROWS:
            assert text == base, (who, text)
        else:
            assert text == word, (who, text)
            assert "x.json" not in out, (who, out)
            assert "evaluations" not in out, (who, out)
            assert str(root) not in out, (who, out)
    # the key shapes beside the rows
    # M-K1u of the confirm: an agent type with no row of the wall table —
    # the "other" row the shipped table denies — reads the wall's word
    text, out, who = walked("an agent type with no row",
                            write_marker(root, session_id="sess-383-walk-norow",
                                         agent_type="vsdd-factory:no-such-row"))
    assert text == word, (who, text)
    assert "evaluations" not in out and str(root) not in out, (who, out)
    text, out, who = walked("no key and no terminal")
    assert text == word, (who, text)
    assert "evaluations" not in out and str(root) not in out, (who, out)
    text, _out, who = walked("no key on a terminal", terminal=True)
    assert text == base, (who, text)
    text, out, who = walked("a well-formed key that names no marker",
                            "0123456789abcdef" * 2)
    assert text == word, (who, text)
    assert "evaluations" not in out, (who, out)
    once = write_marker(root, session_id="sess-383-walk-owner",
                        agent_type=_OWNER)
    text, _out, who = walked("the product-owner's key on its first call",
                             once)
    assert text == base, (who, text)
    text, _out, who = walked("the same key again: a marker is read once",
                             once)
    assert text == word, (who, text)


def test_an_error_names_the_holdout_behind_every_boundary_the_ruling_lists():
    """The pass's sentence C held for each boundary, not for the slash
    alone: an error names a holdout place where ``.factory/holdout`` stands
    in it as whole path parts and behind the stem stands a ``/``, a single
    or a double quote (how the interpreter quotes the name an ``OSError``
    carries), a blank, a tab, a bracket or the text's end, relative or
    behind a project's place; a letter, a digit, a dash, a dot or an
    underscore behind the stem is another folder's name and names none.
    RED where a quote behind the stem names no place: the interpreter's
    ``Permission denied: '<root>/.factory/holdout'`` would then keep the
    base's line for a caller the wall does not admit."""
    from vsdd.state.artifacts import names_holdout_place

    for behind in ("/HS-77.md", "'", '"', " is locked", "\tx", "(", ")",
                   "[", "]", ""):
        for before in ("cannot read ", "[Errno 13] Permission denied: '/p/"):
            text = before + ".factory/holdout" + behind
            assert names_holdout_place(text) is True, text
    for behind in ("-notes/x.md", "s/x.md", ".bak/x.md", "_old", "2/x.md"):
        text = "cannot read .factory/holdout" + behind
        assert names_holdout_place(text) is False, text
    # the look-alike before the stem (D2 of the r2 review): a project
    # placed under a folder named `.factory/holdout-old/` — the stem then
    # stands twice in the text, the look-alike first, the wall's second,
    # and the place is named all the same
    for text in ("[Errno 13] Permission denied: "
                 "'/p/.factory/holdout-old/proj/.factory/holdout/"
                 "HS-77.md'",
                 "cannot read "
                 ".factory/holdout-old/proj/.factory/holdout/HS-77.md"):
        assert names_holdout_place(text) is True, text
