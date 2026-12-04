"""Status ``proven`` and the two repairs (plan widen/wave-3/
survey-upkeep.md 3.7, 5.3; the 1.4 row 14, the sr tests)."""

from __future__ import annotations

import time

import pytest

from . import survey_upkeep_project as sup
from .delivery_fixtures import CYCLE, STORY

from vsdd.state.cycles import closure_update
from vsdd.state.runs import run_path, run_read
from vsdd.state.store import write_record

RUN_CAP = 2_000


def _write_run(root, run_id: str, *, start: str, parent: str = "") -> None:
    record = {
        "workflow": "story", "subject": STORY, "repository": "", "cycle": CYCLE,
        "session": "s-1", "start": start, "agents": 0, "parent": parent,
        "stories": [STORY], "request": "", "amendment": False, "ended": "",
        "id": run_id,
    }
    path = run_path(root, run_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    write_record(path, record, cap=RUN_CAP, schema="run-record")


def _old_stamp(days: int = 40) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - days * 86400))


def test_repairs_end_the_dead_run(tmp_path):
    """Row 14: a live run older than the retention, named by no lock entry,
    is ended by ``--fix``; the section's collect reports it first."""
    root = sup.make(tmp_path)
    _write_run(root, "r-dead-01", start=_old_stamp())
    from vsdd.state import status_survey_build

    collected = status_survey_build.collect(root, {})
    assert "r-dead-01" in collected["survey_build"]["dead_runs"]
    problems = status_survey_build.problems(root, collected)
    assert any(problem["code"] == "dead_run" for problem in problems)
    answer = status_survey_build.repair_dead_runs(root, {})
    assert answer["state"] == "done" and answer["removed"] == 1
    assert (run_read(root, "r-dead-01") or {}).get("ended", "")
    # the second run: nothing to do
    assert status_survey_build.repair_dead_runs(root, {})["state"] == "nothing"


def _write_lock(root, runs: list[str]) -> None:
    """Real lock entries in the lock's own record, the entry's seven fields
    (the lock schema's item): the repair reads the lock's own record, never
    a collected copy (WR-survey-upkeep-12)."""
    import time as _time

    from vsdd.state.store import write_record

    stamp = _time.strftime("%Y-%m-%dT%H:%M:%SZ", _time.gmtime())
    entries = [
        {"scope": f"proj:{run}", "run": run, "workflow": "story",
         "subject": "product-work", "session": f"s-{run}",
         "taken": stamp, "seen": stamp}
        for run in runs
    ]
    path = root / ".factory" / "local" / "lock.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    write_record(path, {"locks": entries}, cap=None, schema="lock")


def test_a_locked_run_is_kept(tmp_path):
    """5.3: no lock entry names the run or its parent — a named one is
    kept, and the repair answers kept."""
    root = sup.make(tmp_path)
    _write_run(root, "r-live-01", start=_old_stamp())
    _write_lock(root, ["r-live-01"])
    from vsdd.state import status_survey_build

    answer = status_survey_build.repair_dead_runs(root, {})
    assert answer["state"] == "nothing"
    assert not (run_read(root, "r-live-01") or {}).get("ended", "")


def test_descoped_worktree_removed(tmp_path):
    """Row 14: the worktree a killed descope left is taken away, never
    forced, and a tree that is not the story's work is kept."""
    root = sup.make(tmp_path)
    closure_update(root, CYCLE, "story", STORY, lambda record: record.update(
        {"descoped": "merge." + STORY, "state": "closed"}))
    from vsdd.config import load
    from vsdd.state import worktrees

    branch = worktrees.branch_name(load(root / ".factory" / "factory.toml"), STORY)
    from vsdd.state.admission import record_base

    record_base(root, CYCLE, STORY, branch, sup.sb.head_of(root))
    worktrees.create_story(root, STORY, branch, sup.sb.head_of(root))
    from vsdd.state import status_survey_build

    answer = status_survey_build.repair_descoped_worktrees(root, {})
    assert answer["state"] == "done" and answer["removed"] == 1
    assert not (root / ".worktrees" / STORY).exists()
    # a tree that hangs off another checkout is kept with the reason
    closure_update(root, CYCLE, "story", STORY, lambda record: record.update(
        {"descoped": "merge." + STORY}))
    tree = root / ".worktrees" / STORY
    tree.mkdir(parents=True)
    elsewhere = root / "elsewhere" / "wt.git"
    elsewhere.mkdir(parents=True)
    (tree / ".git").write_text(f"gitdir: {elsewhere}\n", encoding="utf-8")
    (elsewhere / "HEAD").write_text(f"ref: refs/heads/{branch}\n", encoding="utf-8")
    answer = status_survey_build.repair_descoped_worktrees(root, {})
    assert answer["state"] == "kept" and STORY in answer["detail"]


def test_proven_status_row(tmp_path):
    """3.7: the status table's ``proven`` row serves the
    verification-property kind and reads the one reader,
    ``decisions.proven_properties`` — a verify closure that lists the id
    proves it."""
    root = sup.make(tmp_path)
    prop_id = "VP-1"
    from vsdd.state.catalogue import STATUS_ROWS
    from vsdd.state.decisions import proven_properties

    assert prop_id not in proven_properties(root)
    closure_update(root, CYCLE, "verify", "", lambda record: record.update(
        {"proven": [prop_id]}))
    assert prop_id in proven_properties(root)
    rows = [row for row in STATUS_ROWS if row[1] == "proven"]
    assert len(rows) == 1 and rows[0][0] == frozenset({"verification-property"})


def test_section_row_is_registered():
    """One ``Section`` row between the markers: the module the section loop
    imports is this unit's."""
    from vsdd.state.status_report import SECTIONS

    rows = [section for section in SECTIONS if section.id == "survey_build"]
    assert len(rows) == 1
    assert rows[0].module == "vsdd.state.status_survey_build"


def test_a_parent_lock_and_a_young_run_are_kept(tmp_path):
    """5.3: no lock entry names the run or its parent — a parent's entry
    keeps a child run alive; a run younger than the retention keeps
    (WR-survey-upkeep-11: the parent proof, the age proof)."""
    root = sup.make(tmp_path)
    _write_run(root, "r-child-01", start=_old_stamp(), parent="r-parent-01")
    _write_run(root, "r-young-01", start=_old_stamp(days=1))
    _write_lock(root, ["r-parent-01"])
    from vsdd.state import status_survey_build

    answer = status_survey_build.repair_dead_runs(root, {})
    assert answer["removed"] == 0, answer
    assert not (run_read(root, "r-child-01") or {}).get("ended", "")
    assert not (run_read(root, "r-young-01") or {}).get("ended", "")


def test_descoped_removal_is_never_forced(tmp_path):
    """5.3: a descoped story's worktree that holds uncommitted changes is
    kept — the removal never forces (WR-survey-upkeep-11)."""
    root = sup.make(tmp_path)
    closure_update(root, CYCLE, "story", STORY, lambda record: record.update(
        {"descoped": "merge." + STORY, "state": "closed"}))
    from vsdd.config import load
    from vsdd.state import worktrees

    branch = worktrees.branch_name(load(root / ".factory" / "factory.toml"), STORY)
    from vsdd.state.admission import record_base

    record_base(root, CYCLE, STORY, branch, sup.sb.head_of(root))
    worktrees.create_story(root, STORY, branch, sup.sb.head_of(root))
    tree = root / ".worktrees" / STORY
    (tree / "UNCOMMITTED.md").write_text("uncommitted\n", encoding="utf-8")
    from vsdd.state import status_survey_build

    answer = status_survey_build.repair_descoped_worktrees(root, {})
    assert answer["state"] == "kept", answer
    assert tree.exists()


def test_proven_predicate_reads_the_one_reader(tmp_path):
    """3.7: the ``proven`` row's predicate is
    :func:`vsdd.state.decisions.proven_properties` — a verify closure that
    lists the id proves it, one that does not, does not
    (WR-survey-upkeep-11)."""
    from types import SimpleNamespace

    root = sup.make(tmp_path)
    prop_id = "VP-2"
    from vsdd.state.catalogue import STATUS_ROWS

    rows = [row for row in STATUS_ROWS if row[1] == "proven"]
    assert len(rows) == 1
    kinds, _status, predicate = rows[0]
    assert "verification-property" in kinds
    entry = SimpleNamespace(id=prop_id)
    assert predicate(root, entry, None) is False
    closure_update(root, CYCLE, "verify", "", lambda record: record.update(
        {"proven": [prop_id]}))
    assert predicate(root, entry, None) is True


# ------------------------- the fault paths (WR-survey-upkeep-12) ------------


@pytest.mark.parametrize("reader", ["lock", "runs", "closures", "closure"])
def test_a_reader_fault_is_the_sections_corrupt_state(tmp_path, monkeypatch,
                                                      reader):
    """5.1: a reader the section calls cannot serve — one case per reader,
    patched on the reader's real module (WR-survey-upkeep-C2-1). The
    collect answers ``corrupt``, the status object ``vsdd status --json``
    prints lists ``survey_build_corrupt``, the repair a proof cannot
    measure is ``kept`` (the descoped repair ``failed`` in the runner),
    and no run gains ``ended``.

    The cases carry the assertions of the fault tests they replace:
    ``lock``     — locks.lock_entries, the repair's lock proof and its
                   detail naming the lock (the replaced fault-path test
                   test_a_corrupt_lock_keeps_every_run's ``'lock' in
                   detail``, widen-survey-upkeep-r3-C1-1);
    ``runs``     — runs.runs_list, the collect's corrupt state and the
                   repair's ``kept`` (the two run-fault tests);
    ``closures`` and ``closure`` — cycles.closures_list and
                   cycles.closure_read, the descoped walk's corrupt state
                   and the ``failed`` row in the runner (the closure-fault
                   test)."""

    from vsdd.state import cmd_status
    from vsdd.state import cycles as cycles_store
    from vsdd.state import locks as locks_store
    from vsdd.state import runs as runs_store
    from vsdd.state import status_survey_build
    from vsdd.state.status_report import status
    from vsdd.state.store import StoreCorrupt

    root = sup.make(tmp_path)
    _write_run(root, "r-live-01", start=_old_stamp())
    if reader in ("closures", "closure"):
        closure_update(root, CYCLE, "story", STORY, lambda record: record.update(
            {"descoped": "merge." + STORY, "state": "closed"}))

    def broken(*_a, **_k):
        # a neutral message: the detail words the test asserts must come
        # from the repair, not from the double (widen-survey-upkeep-r3-C1-1)
        raise StoreCorrupt("corrupt", "unreadable")

    module, name = {
        "lock": (locks_store, "lock_entries"),
        "runs": (runs_store, "runs_list"),
        "closures": (cycles_store, "closures_list"),
        "closure": (cycles_store, "closure_read"),
    }[reader]
    monkeypatch.setattr(module, name, broken)

    collected = status_survey_build.collect(root, {})
    assert collected["survey_build"].get("state") == "corrupt", collected
    problems = status_survey_build.problems(root, collected)
    assert any(problem["code"] == "survey_build_corrupt"
               for problem in problems), problems
    # the object the command prints: the corrupt problem rides in it
    printed = status(root)
    assert any(problem["code"] == "survey_build_corrupt"
               for problem in printed["problems"]), printed["problems"]

    repairs = {row["id"]: row for row in cmd_status._repairs(root, {})}
    if reader in ("lock", "runs"):
        row = repairs["dead_runs"]
        assert row["state"] == "kept", row
        assert row["removed"] == 0, row
        # the detail names the fault, the lock or the runs, whichever
        # cannot be read (the replaced test_a_corrupt_lock_keeps_every_run)
        assert {"lock": "the run lock cannot be read",
                "runs": "the runs cannot be read"}[reader] in row["detail"], row
        assert not (run_read(root, "r-live-01") or {}).get("ended", "")
    else:
        assert repairs["descoped_worktrees"]["state"] == "failed", repairs


def test_a_real_corrupt_lock_through_the_command(tmp_path):
    """Beside the parametrized fault test (ORCH-221): a real unparseable
    ``.factory/local/lock.json`` beside an old live run, through the real
    dispatcher — ``vsdd status --json`` lists ``survey_build_corrupt``, and
    ``vsdd status --fix --json`` keeps the ``dead_runs`` row (state ``kept``,
    nothing removed, the detail naming the unreadable lock) and ends no
    run. Measured at the round co-tests-late-2 (2026-12-04): ``--fix``
    answers exit 1, the ``lock`` row having failed on the same corrupt
    file; the test holds the observed answer."""

    def cli(root, *args):
        from ._fresh_repo import cli as dispatch_cli

        return dispatch_cli(root, *args)

    root = sup.make(tmp_path)
    _write_run(root, "r-live-01", start=_old_stamp())
    (root / ".factory" / "local" / "lock.json").write_text("{ not json", encoding="utf-8")
    code, data, err = cli(root, "status", "--json")
    assert code == 0, err
    assert any(problem["code"] == "survey_build_corrupt"
               for problem in data["problems"]), data["problems"]
    code, data, err = cli(root, "status", "--fix", "--json")
    assert code == 1, err
    assert any(problem["code"] == "survey_build_corrupt"
               for problem in data["problems"]), data["problems"]
    repairs = {row["id"]: row for row in data["repairs"]}
    row = repairs["dead_runs"]
    assert row["state"] == "kept", row
    assert row["removed"] == 0, row
    assert "the run lock cannot be read" in row["detail"], row
    assert not (run_read(root, "r-live-01") or {}).get("ended", "")


def test_spike_retain_days_reads_the_tables_default(tmp_path):
    """5.1: a configuration that cannot serve reads the window from the
    key's default in the configuration's own table, never a retyped literal
    (WR-survey-upkeep-12)."""
    from vsdd.config import SPECS
    from vsdd.state.status_fix import _spike_retain_days

    root = sup.make(tmp_path)
    assert _spike_retain_days(root) == int(SPECS["spikes"]["retain_days"][0])
    (root / ".factory" / "factory.toml").write_text("= not toml\n",
                                                    encoding="utf-8")
    assert _spike_retain_days(root) == int(SPECS["spikes"]["retain_days"][0])
