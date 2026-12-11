"""Round co-final-product-469: the last close-out round — the status's fold
keeps the tool's own store named on a root whose spelling folds case
(ORCH-2408), where the walls' own reading of a path's classes respells every
component on disk and so cannot spell a record's own folder below a runs
folder that can be listed and not searched.

The measure on the base 0c37418b, a git archive export under a temp root,
2026-12-11: the landed test of the co-final-product-96 round
(test_a_runs_folder_that_cannot_be_searched_keeps_its_records_loud) with the
mechanism agent's stand-in conftest laid (one relative link
``<root>/.FACTORY -> .factory``, the Linux stand-in of a folding volume,
U/.orch/hosted-run-48722805377/mechanism/the-stand-in/conftest.py) reads
``1 failed in 2.20s``, red at the test's line 177 with the fold's classless
sentence in the failure, character for character the hosted leg's line
(check/29, unit-9, macos-latest, py3.11); with the conftest taken out it
reads ``1 passed in 3.49s``. The helper here lays the same one link itself,
only where the root does not fold already (the hosted macOS leg folds: there
the link's laying is skipped and said in the printed line), and prints
``folds=`` — with, where the fold answers a count on a root that folds, the
type, the errno and the file name of the fault the walls' class reading
raised beside it, so the hosted leg makes the mechanism a measure.

The levelling of 2026-12-11 (the confirmer's two entries, tests alone): the
first test takes each mode's list BEFORE the link is laid and prints the
probe's line before any assertion, so a red run of a hosted leg shows the
fault; its line ``folds=`` is written once more with pytest's capture
switched off, behind the words ``ORCH-2408 measure:``, because a hosted leg
runs ``pytest -q`` and shows captured output for a red test alone: a GREEN
hosted macOS leg says by that line whether its root folds by itself; and
the last test here holds that the walk asks the fold's joined deny list
(co-final-product-469-C1-1).

The worlds are the landed helpers of the co-final-product-96 round (their
own, unedited) and the co-final-product-459 round's form
(test_the_tools_own_store_stays_loud_for_every_row); every call carries a
fresh caller marker of its own.
"""

from __future__ import annotations

import json
import os
import pytest
import secrets
import sys
from pathlib import Path, PurePosixPath
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))

from . import test_registers_spikes_support as rs_sup
from .caller_markers import write as write_marker
from .test_co_final_product_443_round import _CR, _PO, _SPIKE, _home
from .test_co_final_product_459_round import _CW, _damaged_run_record
from .test_co_final_product_78_round import _answer, real
from .test_co_final_product_96_round import _real_status_json, _world_with_runs

#: The fix of the fold's classless line (landed, byte for byte:
#: status_checks._fold_problem_text's keyless reader).
_KEYLESS_FIX = ("a call with no caller key runs vsdd "
                "validate, which names each one")


def _lay_fold_stand_in(root, capsys=None):
    """Lay the one-entry stand-in of a root whose spelling folds case — one
    relative link ``.FACTORY`` to ``.factory`` — where the root does not
    fold already, and print ``folds=`` with the answer before and after (on
    the hosted macOS leg the root folds already: no link is laid, and the
    printed line says so). With ``capsys`` (the round's first test alone)
    the same line is written once more with pytest's capture switched off,
    at a line's start and behind the words ``ORCH-2408 measure:``: a hosted
    leg runs ``pytest -q`` and shows captured output for a red test alone,
    so this is the one line by which a green hosted leg says whether its
    root folds by itself. The line holds none of the words a run's summary
    line is read by."""
    from vsdd.hooks import paths as hooks_paths

    folds_before = hooks_paths._folds(Path(os.path.realpath(root)))
    laid = False
    if not folds_before:
        (root / ".FACTORY").symlink_to(".factory", target_is_directory=True)
        laid = True
    folds_after = hooks_paths._folds(Path(os.path.realpath(root)))
    line = (f"folds={folds_before} -> {folds_after} "
            f"link={'laid' if laid else 'not laid (the root folds already)'}")
    print(line)
    if capsys is not None:
        with capsys.disabled():
            print(f"\nORCH-2408 measure: {line}", flush=True)
    assert folds_after is True, (folds_before, folds_after)
    return folds_after


def _probe_classes_fault(root, rel):
    """Beside the line ``folds=``, where the fold answers a count on a root
    that folds: the type, the errno and the file name of the fault the
    walls' own class reading raises for ``rel`` — the mechanism, made a
    measure of the hosted leg."""
    from vsdd.hooks import paths as hooks_paths
    from vsdd.state.artifacts import _fold_project

    try:
        names = hooks_paths.classes_of(
            str(Path(os.path.realpath(root)) / rel), _fold_project(root))
    except OSError as fault:
        print(f"probe={type(fault).__name__} errno={fault.errno} "
              f"filename={fault.filename!r}")
        return
    print(f"probe=ok names={list(names)}")


def _damaged_dir(root):
    """The run directory of the landed world's damaged record, project
    relative, read from the store's own path for the record: no run id
    typed."""
    return PurePosixPath(_damaged_run_record(root)).parent


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads any mode")
def test_a_folding_root_keeps_the_records_of_an_unsearchable_runs_folder_loud(
        tmp_path, capsys):
    """ORCH-2408, T1, through the real ``bin/vsdd status --json`` with a
    caller's marker, in the landed world of the co-final-product-96 round:
    with the runs' folder at 0o600 and again at 0o444, a root whose spelling
    folds case names the damaged run and the healthy run in its
    ``unreadable`` lines, each with the base's fix, and the list of problems
    equals, byte for byte, the list the same call gave for that mode before
    the link was laid. Both modes' lists are taken first, the link is laid
    once, and for each mode the probe's line (the type, the errno and the
    file name of the fault the walls' class reading raised) is printed
    before any assertion wherever an ``unreadable`` line is the classless
    count. On a root that folds by itself (the hosted macOS leg) no link is
    laid: the lists taken first are then that root's own, the comparison
    holds only that two calls on it answer alike, and what holds the cure
    there is that both runs are named with the base's fix. RED on the base
    0c37418b (the leg's own words: the classless count, ``1 file(s...``,
    where the records must be named)."""
    from vsdd.hooks import paths as hooks_paths
    from vsdd.state import runs as runs_store

    root = _world_with_runs(tmp_path)
    healthy = runs_store.run_open(
        root, workflow="spec", cycle="c-1", session="sess-469")["id"]
    directory = runs_store.runs_dir(root)
    damaged = _damaged_run_record(root)
    damaged_dir = _damaged_dir(root)
    saved = os.stat(directory).st_mode & 0o7777
    modes = (0o600, 0o444)
    try:
        # each mode's call BEFORE the link is laid: the list that mode's
        # answer behind the link is held against
        before = {}
        for mode in modes:
            os.chmod(directory, mode)
            print(f"before mode={mode:o} folds="
                  f"{hooks_paths._folds(Path(os.path.realpath(root)))}")
            before[mode] = _real_status_json(root)["problems"]
        _lay_fold_stand_in(root, capsys=capsys)
        for mode in modes:
            os.chmod(directory, mode)
            after = _real_status_json(root)["problems"]
            named = [p["text"] for p in after if p["code"] == "unreadable"]
            # BEFORE any assertion: where the fold answers the classless
            # count, the fault the walls' class reading raised is printed
            if any("fail their checks" in text and "cannot read" in text
                   for text in named):
                _probe_classes_fault(root, damaged)
            assert any(str(damaged_dir) in text for text in named), named
            assert any(healthy in text for text in named), named
            for problem in after:
                if problem["code"] == "unreadable":
                    assert problem["fix"] != _KEYLESS_FIX, problem
            # the list of problems equals that mode's list from before the
            # link, byte for byte
            assert json.dumps(after) == json.dumps(before[mode]), (
                mode, before[mode], after)
    finally:
        os.chmod(directory, saved)


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads any mode")
def test_the_tools_own_store_stays_loud_on_a_folding_root_for_each_row(
        tmp_path):
    """ORCH-2408, T2, the form of the co-final-product-459 round's
    test_the_tools_own_store_stays_loud_for_every_row, under the stand-in
    and with the runs' folder at 0o600 and again at 0o444: the main
    session's row denies of the record only classes every row denies, and
    its ``unreadable`` lines are the keyless call's, text and fix, byte for
    byte; the code-reviewer, whose row denies a further class of the record
    that some row admits, still reads a count, no place and no word of the
    record's error. RED on the base (the main session read the classless
    count)."""
    from vsdd.state import artifacts, runs as runs_store

    root = _world_with_runs(tmp_path)
    home = _home(tmp_path)
    directory = runs_store.runs_dir(root)
    damaged_dir = _damaged_dir(root)
    saved = os.stat(directory).st_mode & 0o7777
    try:
        for mode in (0o600, 0o444):
            os.chmod(directory, mode)
            _lay_fold_stand_in(root)
            # the keyless call reads the base's full forms
            _code, none_out, _err = real(root, home, "status", "--json")
            none_problems = {(p["text"], p["fix"])
                             for p in _answer(none_out)["problems"]
                             if p["code"] == "unreadable"}
            assert any(str(damaged_dir) in text
                       for text, _fix in none_problems), none_problems
            # the main session's row denies of the record only classes every
            # row denies: its lines are the keyless call's, byte for byte
            main_key = write_marker(root, session_id="sess-469-m")
            _code, main_out, _err = real(root, home, "status", "--json",
                                         key=main_key)
            main_problems = {(p["text"], p["fix"])
                             for p in _answer(main_out)["problems"]
                             if p["code"] == "unreadable"}
            assert main_problems == none_problems, (main_problems,
                                                    none_problems)
            # the code-reviewer's row denies a further class of the record
            # that some row admits: a count, no place, no error's word
            key = write_marker(root, session_id="sess-469-c", agent_type=_CR)
            _code, cr_out, _err = real(root, home, "status", "--json", key=key)
            cr_problems = [p for p in _answer(cr_out)["problems"]
                           if p["code"] == "unreadable"]
            assert cr_problems, cr_out
            for problem in cr_problems:
                assert problem["text"] == artifacts.class_wall_word("", 1), (
                    problem,)
                assert str(damaged_dir) not in problem["text"], problem
                assert "does not parse" not in problem["text"], problem
    finally:
        os.chmod(directory, saved)


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads any mode")
def test_a_record_one_folder_deeper_keeps_its_full_line(tmp_path):
    """ORCH-2408, the walk's depth: a step file of a run, one folder deeper
    than the record the readers read — the walk asks the next folder on the
    file's way when the nearest one's classes cannot be read either, so the
    main session's fold keeps the full line for a failing file at
    ``.factory/local/runs/<run>/steps/step.json`` too. RED on the base
    (the classless count)."""
    from vsdd.state import artifacts, runs as runs_store

    root = _world_with_runs(tmp_path)
    runs_dir = runs_store.runs_dir(root)
    deep = runs_dir / _damaged_dir(root).name / "steps"
    deep.mkdir()
    (deep / "step.json").write_text("{not json", encoding="utf-8")
    rel = f"{_damaged_run_record(root).rsplit('/run.json', 1)[0]}/steps/step.json"
    directory = runs_dir
    saved = os.stat(directory).st_mode & 0o7777
    try:
        os.chmod(directory, 0o600)
        _lay_fold_stand_in(root)
        key = write_marker(root, session_id="sess-469-d")
        problems = [SimpleNamespace(rel=rel, code="frontmatter_invalid")]
        kept, buckets = artifacts.fold_denied(
            root, list(problems), SimpleNamespace(caller_key=key, root=root),
            keep_own_store=True)
        assert kept == list(problems), (kept, buckets)
        assert buckets == [], (kept, buckets)
    finally:
        os.chmod(directory, saved)


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads any mode")
def test_the_bound_on_a_folding_root(tmp_path):
    """ORCH-2408, T3, the bound under the stand-in: a key that names no
    marker still folds every line; a failing file below a folder that is
    not the tool's own store and cannot be listed or entered — the page's
    own holdout world — reads the classless count for the main session and
    for the product-owner, byte for byte as on the base; and ``vsdd
    validate`` with the status's ``validate_failed`` line, the fold without
    the store kept, answers as on the base with the runs' folder at 0o600."""
    from vsdd.state import artifacts
    from vsdd.state import runs as runs_store

    root = _world_with_runs(tmp_path)
    healthy = runs_store.run_open(
        root, workflow="spec", cycle="c-1", session="sess-469")["id"]
    damaged = _damaged_run_record(root)
    healthy_rel = str(runs_store.run_path(root, healthy)
                      .relative_to(root).as_posix())
    directory = runs_store.runs_dir(root)
    saved = os.stat(directory).st_mode & 0o7777
    holdout = root / ".factory" / "holdout"
    holdout.mkdir(exist_ok=True)
    (holdout / "s-469.md").write_text(
        "---\nzz469 = [ZZ469V-record\n---\nZZ469B-record\n", encoding="utf-8")
    holdout_saved = os.stat(holdout).st_mode & 0o7777
    try:
        os.chmod(directory, 0o600)
        os.chmod(holdout, 0o300)
        _lay_fold_stand_in(root)
        # (a) a key that names no marker folds every line, closed
        key = secrets.token_hex(16)
        problems = [SimpleNamespace(rel=damaged, code="frontmatter_invalid"),
                    SimpleNamespace(rel=healthy_rel,
                                    code="frontmatter_invalid")]
        kept, buckets = artifacts.fold_denied(
            root, list(problems), SimpleNamespace(caller_key=key, root=root),
            keep_own_store=True)
        assert kept == [], (kept, buckets)
        assert [(cls, list(items)) for cls, items in buckets] == [
            ("", list(problems))], (kept, buckets)
        # (b) the page's holdout world, the main session and the
        # product-owner: the classless count, byte for byte as on the base
        for agent_type, session in ((None, "sess-469-hm"), (_PO, "sess-469-hp")):
            marker = write_marker(root, session_id=session,
                                  agent_type=agent_type)
            holdout_problems = [SimpleNamespace(
                rel=".factory/holdout/s-469.md",
                code="frontmatter_invalid")]
            kept, buckets = artifacts.fold_denied(
                root, list(holdout_problems),
                SimpleNamespace(caller_key=marker, root=root),
                keep_own_store=True)
            assert kept == [], (kept, buckets)
            assert [(cls, list(items)) for cls, items in buckets] == [
                ("", list(holdout_problems))], (kept, buckets)
            assert artifacts.class_wall_word("", 1) == _CW
        # (c) vsdd validate and the validate_failed line, the fold without
        # the store kept: as on the base
        marker = write_marker(root, session_id="sess-469-v")
        validate_problems = [SimpleNamespace(rel=damaged,
                                             code="frontmatter_invalid")]
        kept, buckets = artifacts.fold_denied(
            root, list(validate_problems),
            SimpleNamespace(caller_key=marker, root=root))
        assert kept == [], (kept, buckets)
        assert [(cls, list(items)) for cls, items in buckets] == [
            ("", list(validate_problems))], (kept, buckets)
    finally:
        os.chmod(holdout, holdout_saved)
        os.chmod(directory, saved)


def test_the_walks_premise_over_the_shipped_tables():
    """ORCH-2408, T4, what the walk rests on, over the shipped tables, read
    at the test and never typed. CHECKED HERE: of the classes every row of
    the shipped walls table denies (as shipped ``runs`` and ``cache``),
    exactly one covers a folder's whole subtree (its glob ends in ``/**``),
    and no other class, inside that set or outside it, ships a glob that
    begins below that subtree's literal stem: no class is laid on a part of
    the store's subtree by a glob spelled from its stem. A file below a
    folder of the store IS of a further class all the same: as shipped the
    class ``local``, whose glob begins above the stem and covers the
    store's folders with their files. That is why the walk asks the
    FOLDER's classes and not the store's name: a row that denies that
    further class sees it among the folder's hits and gets no; a row that
    denies of the folder only classes every row denies gets yes. NOT
    CHECKED HERE (read on the shipped tables at 0c37418b, 2026-12-11: none
    stands; the test's strength, left open): a glob that reaches below the
    stem through a wildcard without covering the folder itself, a class
    the walls compute with no glob (the holdout class of a walled spike's
    recorded worktree, which stands outside the factory folder), and a
    folder named as the cache's one file."""
    from vsdd.hooks import reads as hooks_reads
    from vsdd.hooks.policy import tables
    from vsdd.state.artifacts import _every_row_denies

    classes = tables().classes
    universal = _every_row_denies()
    assert universal, universal

    def globs_of(cls):
        spec = classes.get(cls) if isinstance(classes, dict) else None
        globs = spec.get("globs") if isinstance(spec, dict) else None
        return [str(glob) for glob in globs] if isinstance(globs, list) else []

    folder = [cls for cls in universal
              if any(glob.endswith("/**") for glob in globs_of(cls))]
    assert len(folder) == 1, sorted(universal)
    stem = hooks_reads.glob_stem(
        next(glob for glob in globs_of(folder[0]) if glob.endswith("/**")))
    assert stem, stem
    for cls in universal - {folder[0]}:
        for glob in globs_of(cls):
            assert not glob.startswith(f"{stem}/"), (cls, glob)
    names = [str(name) for name in classes if not str(name).startswith("_")]
    for cls in names:
        if cls in universal:
            continue
        for glob in globs_of(cls):
            assert not glob.startswith(f"{stem}/"), (cls, glob)


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads any mode")
def test_a_spike_runner_reads_a_count_where_its_asker_is_denied_more(tmp_path):
    """co-final-product-469-C1-1 (the confirmer's own break, which the
    round's other tests left green): the walk asks the fold's JOINED deny
    list — for the spike row the row's own list and the ``read_deny`` of the
    asker recorded in the runner's open ledger entry — never the row's own
    list alone. The form of the co-final-product-443 round's
    test_the_spike_runner_folds_its_askers_classes, in the landed world of
    the co-final-product-96 round: a code-reviewer's step asked the spike.
    The spike row's own list denies of the record's folder only a class
    every row denies; the asker's list denies a further class of that
    folder (both read here from the shipped tables and the ledger entry,
    neither typed). So under the stand-in, with the runs' folder at 0o600,
    the fold with the store kept answers nothing kept and one classless
    bucket for the runner's marker. RED with the row's own list handed to
    the walk (the record kept, its line the base's): the table's row
    orch-2408-walk-asks-the-rows-own-list."""
    from vsdd.hooks import paths as hooks_paths
    from vsdd.hooks import reads as hooks_reads
    from vsdd.hooks.policy import tables
    from vsdd.state import artifacts, runs as runs_store

    root = _world_with_runs(tmp_path)
    run_id, step = rs_sup.prepare(root, "The walk asks the walls' join",
                                  agent_type=_CR)
    env = rs_sup.marker_for(root, agent_id="a-runner", cwd=root)
    ocode, reply = rs_sup.spike(
        root, "spike", "open", "--run", run_id, "--step", step, "--json",
        environ=env)
    assert ocode == 0 and reply["state"] == "opened", reply
    damaged = _damaged_run_record(root)
    # the world's premise, read before the folder is closed and never typed:
    # of the record's own folder the spike row's own list denies only
    # classes every row denies, and the asker's list denies a further one
    universal = artifacts._every_row_denies()
    folder_classes = hooks_paths.classes_of(
        str(Path(os.path.realpath(root)) / _damaged_dir(root)),
        artifacts._fold_project(root))
    row = tables().row(_SPIKE)
    own_hits = hooks_reads.denied(
        folder_classes, list(row.get("read_deny", []) or []),
        row.get("read_allow", []) or [], tables().classes)
    assert own_hits and all(cls in universal for cls in own_hits), (
        own_hits, universal)
    further = [cls for cls in reply["entry"]["read_deny"]
               if cls in folder_classes and cls not in universal]
    assert further, (reply["entry"]["read_deny"], folder_classes, universal)
    directory = runs_store.runs_dir(root)
    saved = os.stat(directory).st_mode & 0o7777
    try:
        os.chmod(directory, 0o600)
        _lay_fold_stand_in(root)
        key = write_marker(root, session_id="sess-469-sr",
                           agent_id="a-runner", agent_type=_SPIKE)
        problems = [SimpleNamespace(rel=damaged, code="frontmatter_invalid")]
        kept, buckets = artifacts.fold_denied(
            root, list(problems), SimpleNamespace(caller_key=key, root=root),
            keep_own_store=True)
        assert kept == [], (kept, buckets)
        assert [(cls, list(items)) for cls, items in buckets] == [
            ("", list(problems))], (kept, buckets)
    finally:
        os.chmod(directory, saved)
