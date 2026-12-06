"""The survey's leftovers row (ORCH-182): through the real ``vsdd survey
ingest``, the way the measured case met it — an unrecorded file of a killed
attempt under ``.factory/analysis``, the opening flush that would commit it,
and the create-only wall the next attempt's write meets."""

from __future__ import annotations

import json
import os
import re
import stat
import subprocess
from pathlib import Path

import pytest

from tests.unit import state_fixtures
from tests.unit import survey_plan_project as spp

FOLDER_RE = re.compile(r"^svy-\d{8}T\d{6}-[0-9a-z]{4}$")
SECURITY_MD = ".factory/analysis/codebase/security.md"


def _write_audit(root: Path, text: str = "# audit\n\nCWE-754, CWE-427, CWE-209.\n") -> Path:
    path = root / SECURITY_MD
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _survey(root: Path) -> dict:
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "ingest", "--wait", "60", "--json",
                              key=key, tmp=root.parent)
    assert code == 0, f"the real survey failed: {out}\n{err}"
    return json.loads(out)


def _state_tree(root: Path) -> str:
    done = subprocess.run(
        ["git", "-C", str(root / ".factory"), "ls-tree", "-r", "HEAD", "--name-only"],
        capture_output=True, text=True, check=True,
    )
    return done.stdout


def _state_git(root: Path, *args: str, dated: str = "") -> str:
    env = dict(os.environ)
    if dated:
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = dated
    env.update({"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"})
    done = subprocess.run(["git", "-C", str(root / ".factory"), *args],
                          capture_output=True, text=True, env=env)
    assert done.returncode == 0, done.stderr
    return done.stdout


def test_killed_attempt_file_is_set_aside(tmp_path: Path) -> None:
    """The measured case: the file of an attempt that stored no result is
    moved before the flush, listed in the answer, and the state repository's
    commit is clean of it."""
    root = state_fixtures.make_project(tmp_path)
    audit = _write_audit(root)

    answer = _survey(root)

    assert answer["ok"] is True
    leftovers = answer["leftovers"]
    assert leftovers, "the survey lists no leftover"
    assert leftovers[0]["from"] == SECURITY_MD
    target = leftovers[0]["to"]
    parts = Path(target).parts
    assert parts[:3] == (".factory", "local", "leftovers")
    assert FOLDER_RE.match(parts[3]), target  # the stamp folder, path kept below it
    assert parts[4:] == ("analysis", "codebase", "security.md")
    assert not audit.exists(), "the file stayed at the attempt's path"
    moved = root / target
    assert moved.is_file()
    assert "CWE-209" in moved.read_text(encoding="utf-8")
    # the flush after the set-aside is clean of the file
    assert "analysis/codebase/security.md" not in _state_tree(root)


def test_tracked_file_stays(tmp_path: Path) -> None:
    """A tracked file of the analysis class is never moved — clean or
    modified after its commit."""
    root = state_fixtures.make_project(tmp_path)
    audit = _write_audit(root)
    _state_git(root, "add", "analysis/codebase/security.md")
    _state_git(root, "commit", "-qm", "a tracked audit", dated="2020-01-01T00:00:00Z")
    dirty = root / ".factory" / "analysis" / "edited" / "other.md"
    dirty.parent.mkdir(parents=True, exist_ok=True)
    dirty.write_text("# tracked\n", encoding="utf-8")
    _state_git(root, "add", "analysis/edited/other.md")
    _state_git(root, "commit", "-qm", "a second tracked audit", dated="2020-01-01T00:00:00Z")
    dirty.write_text("# tracked and left dirty\n", encoding="utf-8")

    answer = _survey(root)

    assert answer["leftovers"] == []
    assert audit.is_file()
    assert dirty.is_file() and "left dirty" in dirty.read_text(encoding="utf-8")
    assert "analysis/codebase/security.md" in _state_tree(root)


def test_named_by_a_done_record_stays(tmp_path: Path) -> None:
    """A file a stored step record of a done stage names in ``artifacts`` is
    not moved, whoever else left it there."""
    from vsdd.state import runs as runs_store
    from vsdd.state import steps

    root = state_fixtures.make_project(tmp_path)
    audit = _write_audit(root)
    run = runs_store.run_open(
        root, workflow="ingest", cycle="", session=spp.SESSION_ID,
    )
    result = {
        "step": {"run": run["id"], "name": "synthesize", "workflow": "ingest",
                 "subject": "", "attempt": 1, "method": "tdd"},
        "status": "done",
        "summary": "the audit stood",
        "head": "",
        "artifacts": [SECURITY_MD],
        "gates": [],
        "data": {},
    }
    steps.store_step(root, result, "clerk", "")

    answer = _survey(root)

    assert answer["leftovers"] == []
    assert audit.is_file()


def test_person_spec_file_stays_and_commits(tmp_path: Path) -> None:
    """A person's own new file under ``.factory/specs`` between two runs
    stays where it is and is committed by the flush, tracked."""
    root = state_fixtures.make_project(tmp_path)
    note = root / ".factory" / "specs" / "architecture" / "SS-90.md"
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text(
        "---\nid: SS-90\ntitle: A person's note\nstatus: active\n---\n# SS-90\n",
        encoding="utf-8",
    )

    answer = _survey(root)

    assert answer["ok"] is True
    assert note.is_file()
    assert "specs/architecture/SS-90.md" in _state_tree(root)


def test_second_survey_lists_nothing(tmp_path: Path) -> None:
    """A second survey with nothing left over lists nothing."""
    root = state_fixtures.make_project(tmp_path)
    _write_audit(root)
    first = _survey(root)
    assert first["leftovers"], "the first survey lists no leftover"

    second = _survey(root)

    assert second["ok"] is True
    assert second["leftovers"] == []


def test_unmovable_file_refuses_the_survey(tmp_path: Path) -> None:
    """A file that cannot be moved is a refusal that names it, and nothing
    is half moved."""
    if os.getuid() == 0:  # root writes through a mode wall: the test means nothing
        pytest.skip("root ignores the write wall this test plants")
    root = state_fixtures.make_project(tmp_path)
    audit = _write_audit(root)
    locals_dir = root / ".factory" / "local" / "leftovers"
    locals_dir.mkdir(parents=True, exist_ok=True)
    locals_dir.chmod(stat.S_IRUSR | stat.S_IXUSR)
    try:
        key = spp.caller_key(root)
        code, out, err = spp.vsdd(root, "survey", "ingest", "--wait", "60", "--json",
                                  key=key, tmp=root.parent)
        assert code != 0, out
        answer = json.loads(out)
        assert answer["ok"] is False
        assert "could not be moved" in answer["error"], answer["error"]
        assert SECURITY_MD in answer["error"]
        # nothing is half moved: the file stands where the attempt left it
        assert audit.is_file()
        assert list(locals_dir.glob("svy-*")) == []
    finally:
        locals_dir.chmod(stat.S_IRWXU)


def test_failed_checkpoint_leaves_the_attempt_file_untracked(tmp_path: Path) -> None:
    """The refusal-twice path (ORCH-182): an attempt's file with no stored
    result survives its own run's failed checkpoint untracked — the closing
    flush leaves the candidates out — and the next survey sets it aside."""
    root = state_fixtures.make_project(tmp_path)
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "ingest", "--wait", "60", "--json",
                              key=key, tmp=root.parent)
    assert code == 0, err
    run_id = json.loads(out)["run_id"]
    audit = _write_audit(root)  # the attempt writes its file, no result stored

    code, out, err = spp.vsdd(root, "checkpoint", "ingest", "--run", run_id,
                              "--outcome", "failed", "--wait", "60", "--json",
                              key=key, tmp=root.parent)
    assert code in (0, 1), err  # failed or partial: the flush ran either way
    assert audit.is_file()
    status = subprocess.run(
        ["git", "-C", str(root / ".factory"), "status", "--porcelain=v1", "-uall"],
        capture_output=True, text=True, check=True,
    ).stdout
    assert f"?? {SECURITY_MD.removeprefix('.factory/')}" in status, status  # still untracked, the row's to move
    assert "analysis/codebase/security.md" not in _state_tree(root)  # the break

    answer = _survey(root)

    assert answer["ok"] is True
    assert answer["leftovers"], "the next survey lists no leftover"
    assert answer["leftovers"][0]["from"] == SECURITY_MD
    assert not audit.is_file()


def test_live_run_audit_survives_a_spike_survey(tmp_path: Path) -> None:
    """A live run's in-flight audit stays at its path and out of the commit
    through ``vsdd survey spike``, whose frame runs while any other
    workflow runs: the row stands down and the flush leaves the file out."""
    root = state_fixtures.make_project(tmp_path)
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "ingest", "--wait", "60", "--json",
                              key=key, tmp=root.parent)
    assert code == 0, err
    _write_audit(root)  # the live run's reviewer is mid-write

    code, out, err = spp.vsdd(root, "survey", "spike", "--wait", "60", "--json",
                              key=key, tmp=root.parent)
    assert code == 0, f"the spike survey failed: {out}\n{err}"
    answer = json.loads(out)

    assert answer["leftovers"] == []
    assert (root / SECURITY_MD).is_file()
    status = subprocess.run(
        ["git", "-C", str(root / ".factory"), "status", "--porcelain=v1", "-uall"],
        capture_output=True, text=True, check=True,
    ).stdout
    assert f"?? {SECURITY_MD.removeprefix('.factory/')}" in status, status
    assert "analysis/codebase/security.md" not in _state_tree(root)


def test_refused_survey_of_another_session_moves_nothing(tmp_path: Path) -> None:
    """Another session's survey, refused for the lock after the row ran,
    moved nothing and committed nothing: the audit stays untracked."""
    root = state_fixtures.make_project(tmp_path)
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "ingest", "--wait", "60", "--json",
                              key=key, tmp=root.parent)
    assert code == 0, err
    _write_audit(root)

    other = spp.caller_key(root, session="sess-other")
    code, out, err = spp.vsdd(root, "survey", "ingest", "--wait", "60", "--json",
                              key=other, tmp=root.parent)
    assert code != 0
    answer = json.loads(out)
    assert "the lock is held by a live run" in (answer.get("error") or ""), answer
    assert answer["leftovers"] == []
    assert (root / SECURITY_MD).is_file()
    status = subprocess.run(
        ["git", "-C", str(root / ".factory"), "status", "--porcelain=v1", "-uall"],
        capture_output=True, text=True, check=True,
    ).stdout
    assert f"?? {SECURITY_MD.removeprefix('.factory/')}" in status, status
    assert "analysis/codebase/security.md" not in _state_tree(root)


def test_reentry_moves_nothing(tmp_path: Path) -> None:
    """The same session's survey returns the same live run (a re-entry) and
    moves nothing; the flush leaves the run's own file uncommitted."""
    root = state_fixtures.make_project(tmp_path)
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "ingest", "--wait", "60", "--json",
                              key=key, tmp=root.parent)
    assert code == 0, err
    run_id = json.loads(out)["run_id"]
    _write_audit(root)

    code, out, err = spp.vsdd(root, "survey", "ingest", "--wait", "60", "--json",
                              key=key, tmp=root.parent)
    assert code == 0, f"the re-entry failed: {out}\n{err}"
    answer = json.loads(out)

    assert answer["run_id"] == run_id  # the same run returned
    assert answer["leftovers"] == []
    assert (root / SECURITY_MD).is_file()
    status = subprocess.run(
        ["git", "-C", str(root / ".factory"), "status", "--porcelain=v1", "-uall"],
        capture_output=True, text=True, check=True,
    ).stdout
    assert f"?? {SECURITY_MD.removeprefix('.factory/')}" in status, status
    assert "analysis/codebase/security.md" not in _state_tree(root)


def test_two_leftovers_second_unmovable_undoes_the_first(tmp_path: Path) -> None:
    """Two leftovers, the second unmovable: the survey refuses naming it and
    the first file is back at its path — nothing is half moved."""
    if os.getuid() == 0:  # root writes through a mode wall: the test means nothing
        pytest.skip("root ignores the write wall this test plants")
    root = state_fixtures.make_project(tmp_path)
    first = _write_audit(root)
    deep = root / ".factory" / "analysis" / "deep" / "second.md"
    deep.parent.mkdir(parents=True, exist_ok=True)
    deep.write_text("# the second leftover\n", encoding="utf-8")
    deep.parent.chmod(0o555)  # the move out needs write on the source directory
    try:
        key = spp.caller_key(root)
        code, out, err = spp.vsdd(root, "survey", "ingest", "--wait", "60", "--json",
                                  key=key, tmp=root.parent)
        assert code != 0, out
        answer = json.loads(out)
        assert answer["ok"] is False
        assert "analysis/deep/second.md" in answer["error"], answer["error"]
        # nothing is half moved: every move already made is undone
        assert first.is_file()
        assert deep.is_file()
        leftovers = root / ".factory" / "local" / "leftovers"
        if leftovers.is_dir():
            assert list(leftovers.glob("svy-*")) == []
    finally:
        deep.parent.chmod(0o755)


def test_policy_fault_moves_nothing(tmp_path: Path, monkeypatch) -> None:
    """The policy fall-back, planted: a walls table that does not load
    leaves the class set empty and the row moves nothing, refusing
    nothing — the fault is the hooks' to surface."""
    from vsdd.hooks import policy
    from vsdd.state.surveys.row_leftovers import set_aside

    root = state_fixtures.make_project(tmp_path)
    audit = _write_audit(root)

    def planted():
        raise policy.PolicyInvalid("the walls table does not parse (planted)")

    monkeypatch.setattr(policy, "tables", planted)
    ctx = _RowContext(root)
    set_aside(ctx)

    assert ctx.output["leftovers"] == []
    assert ctx.errors == []
    assert audit.is_file()


class _RowContext:
    """The duck context the row's direct call reads."""

    def __init__(self, root: Path):
        from types import SimpleNamespace

        self.root = str(root)
        self.output: dict = {}
        self.errors: list = []
        self.subject = ""
        self.marker = {"session_id": "sess-row"}
        self.frame = SimpleNamespace(workflow="ingest", lock=True)


def test_an_on_demand_review_report_stays_and_is_committed(tmp_path: Path) -> None:
    """The replacement of test_reviews_width_is_the_page_s_ruling
    (fix-run-leftovers-C1-3): the report path ``vsdd review prepare``
    answers is an on-demand report no stage writes and no record names —
    the row leaves it alone, and the opening flush commits it, so it stays
    at its path through ``vsdd survey ingest`` and through ``vsdd survey
    spike``. The skill's step 5 keeps giving the person a path that holds
    the report."""
    root = state_fixtures.make_project(tmp_path)
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "review", "prepare", "security", "--json",
                              key=key, tmp=root.parent)
    assert code == 0, f"review prepare failed: {out}\n{err}"
    report_rel = json.loads(out)["report"]
    assert report_rel.startswith(".factory/reviews/"), report_rel
    report = root / report_rel
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("# the on-demand security review\n", encoding="utf-8")

    code, out, err = spp.vsdd(root, "survey", "ingest", "--wait", "60", "--json",
                              key=key, tmp=root.parent)
    assert code == 0, f"the ingest survey failed: {out}\n{err}"
    answer = json.loads(out)
    assert answer["ok"] is True
    assert answer["leftovers"] == [], answer["leftovers"]
    assert report.is_file()
    # the opening flush committed it: the report is tracked in the state HEAD
    assert report_rel.removeprefix(".factory/") in _state_tree(root)

    code, out, err = spp.vsdd(root, "survey", "spike", "--wait", "60", "--json",
                              key=key, tmp=root.parent)
    assert code == 0, f"the spike survey failed: {out}\n{err}"
    answer = json.loads(out)
    assert answer["leftovers"] == [], answer["leftovers"]
    assert report.is_file()


def test_the_status_fix_leaves_the_attempt_file_untracked(tmp_path: Path) -> None:
    """The second measured flush of ORCH-182's class: ``vsdd status --fix``
    commits pending state, and an unrecorded attempt's file rides along no
    more — the whole flush leaves the row's candidates out, so the next
    survey can still set the file aside."""
    root = state_fixtures.make_project(tmp_path)
    audit = _write_audit(root)

    code, out, err = spp.vsdd(root, "status", "--fix", "--json", tmp=root.parent)
    assert code == 0, f"status --fix failed: {out}\n{err}"

    assert audit.is_file()
    status = subprocess.run(
        ["git", "-C", str(root / ".factory"), "status", "--porcelain=v1", "-uall"],
        capture_output=True, text=True, check=True,
    ).stdout
    assert f"?? {SECURITY_MD.removeprefix('.factory/')}" in status, status
    assert "analysis/codebase/security.md" not in _state_tree(root)

    answer = _survey(root)
    assert answer["leftovers"], "the next survey lists no leftover"
    assert answer["leftovers"][0]["from"] == SECURITY_MD


def test_the_stale_holders_run_is_judged_with_its_entry(tmp_path: Path) -> None:
    """A killed session's lock ages past the stale window while its run
    record stays live until ``begin`` takes it over: the entry is judged
    with its run, so no survey stands down for it — the lock-free spike's
    row sets the attempt's files aside (any live run contests there, so
    only the judged-with-its-entry rule frees the row), and the locking
    survey after it lists nothing (fix-run-leftovers-C2-1, the measured
    case)."""
    root = state_fixtures.make_project(tmp_path)
    key_a = spp.caller_key(root, session="sess-A")
    code, out, err = spp.vsdd(root, "survey", "ingest", "--wait", "60", "--json",
                              key=key_a, tmp=root.parent)
    assert code == 0, err
    audit = _write_audit(root)  # session A's attempt, no result stored
    deep = root / ".factory" / "analysis" / "deep" / "extra.md"
    deep.parent.mkdir(parents=True, exist_ok=True)
    deep.write_text("# the second file of the same attempt\n", encoding="utf-8")

    # the lock ages past the stale window; the run record stays live
    lock_path = root / ".factory" / "local" / "lock.json"
    record = json.loads(lock_path.read_text(encoding="utf-8"))
    aged = "1999-01-01T00:00:00Z"
    for entry in record.get("locks", []):
        entry["taken"] = aged
        entry["seen"] = aged
    lock_path.write_text(json.dumps(record), encoding="utf-8")

    # the lock-free spike's row knows the stale holder for no contest
    key_c = spp.caller_key(root, session="sess-C")
    code, out, err = spp.vsdd(root, "survey", "spike", "--wait", "60", "--json",
                              key=key_c, tmp=root.parent)
    assert code == 0, f"the spike survey failed: {out}\n{err}"
    spiked = json.loads(out)
    assert spiked["ok"] is True
    moved = {one["from"] for one in spiked["leftovers"]}
    assert moved == {SECURITY_MD, ".factory/analysis/deep/extra.md"}, spiked["leftovers"]
    assert not audit.exists() and not deep.exists()

    # the locking survey takes the stale holder over and lists nothing new
    answer = _survey(root)

    assert answer["ok"] is True
    assert answer["leftovers"] == []
    assert "analysis/codebase/security.md" not in _state_tree(root)


def test_a_live_spike_run_of_a_third_session_is_no_contest(tmp_path: Path) -> None:
    """A locking survey is not contested by a live lock-free run — a
    discover or spike run of a third session, which can hold no create-only
    file: discover dispatches only researcher, spike no agent. Only a live
    run whose parent is a non-stale entry's run contests (the ruling on
    fix-run-leftovers-C2-1)."""
    root = state_fixtures.make_project(tmp_path)
    key_b = spp.caller_key(root, session="sess-B")
    key_c = spp.caller_key(root, session="sess-C")

    # session B opens the run whose attempt writes the audit, no result
    code, out, err = spp.vsdd(root, "survey", "ingest", "--wait", "60", "--json",
                              key=key_b, tmp=root.parent)
    assert code == 0, err
    run_b = json.loads(out)["run_id"]
    audit = _write_audit(root)

    # session C's spike run opens live while B's run holds the lock
    code, out, err = spp.vsdd(root, "survey", "spike", "--wait", "60", "--json",
                              key=key_c, tmp=root.parent)
    assert code == 0, f"the spike survey failed: {out}\n{err}"
    assert json.loads(out)["leftovers"] == []  # the row stood down for B's run
    run_c = json.loads(out)["run_id"]
    assert run_c != run_b

    # B's attempt closes failed; the closing flush leaves the file untracked
    code, out, err = spp.vsdd(root, "checkpoint", "ingest", "--run", run_b,
                              "--outcome", "failed", "--wait", "60", "--json",
                              key=key_b, tmp=root.parent)
    assert code in (0, 1), err
    assert audit.is_file()

    # B's next survey: session C's live spike run is no contest
    answer = _survey(root)

    assert answer["ok"] is True
    assert answer["leftovers"], "the survey stood down for a live spike run"
    assert answer["leftovers"][0]["from"] == SECURITY_MD
    assert not audit.exists()


def test_the_store_fault_stands_the_row_down(tmp_path: Path, monkeypatch) -> None:
    """Planted: the store cannot be read. The row stands down — it moves
    nothing, refuses nothing, and the survey's page says so (the coverage
    the second round's finding named)."""
    from vsdd.state import locks
    from vsdd.state.store import StoreCorrupt

    def planted(*_args, **_kwargs):
        raise StoreCorrupt("the lock store does not parse (planted)")

    monkeypatch.setattr(locks, "lock_entries", planted)
    root = state_fixtures.make_project(tmp_path)
    audit = _write_audit(root)

    ctx = _RowContext(root)
    from vsdd.state.surveys.row_leftovers import set_aside

    set_aside(ctx)

    assert ctx.output["leftovers"] == []
    assert ctx.errors == []
    assert audit.is_file()


def test_a_stray_file_and_an_unreadable_run_entry_do_not_fail(tmp_path: Path) -> None:
    """A stray untracked file outside the create-only classes beside an
    unreadable entry under ``.factory/local/runs`` — a run directory whose
    record does not parse — fails neither the row nor a whole flush: with
    nothing of the classes untracked the record walk is never woken, and
    the classifying half alone already keeps the selection empty
    (fix-run-leftovers-r3-C1-1, the confirmed shape: the record's read
    raises, so the woken walk fails the test — the row is held; a plain
    file among the runs is passed over, fix-run-leftovers-r3-C2-3). The row
    drives directly, as the unit's planted-fault tests do: a corrupt record
    read rises through the survey's own stage walks (5.1), which are not
    this row's to stand."""
    root = state_fixtures.make_project(tmp_path)
    note = root / ".factory" / "specs" / "architecture" / "SS-92.md"
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text(
        "---\nid: SS-92\ntitle: A stray note\nstatus: active\n---\n# SS-92\n",
        encoding="utf-8",
    )
    stray = root / ".factory" / "local" / "runs" / "r-20261206-0000-zz" / "run.json"
    stray.parent.mkdir(parents=True, exist_ok=True)
    stray.write_text("{not json", encoding="utf-8")

    from vsdd.state.surveys.row_leftovers import set_aside

    ctx = _RowContext(root)
    set_aside(ctx)

    assert ctx.output["leftovers"] == []
    assert ctx.errors == []
    assert note.is_file()

    # the whole flush, direct and through `vsdd status --fix`, does not fail
    from vsdd.state.commits import flush

    result = flush(root, "probe")
    assert result["state"] != "failed", result
    assert result["error"] == "", result
    assert "specs/architecture/SS-92.md" in _state_tree(root)
    code, out, err = spp.vsdd(root, "status", "--fix", "--json", tmp=root.parent)
    assert code == 0, f"status --fix failed: {out}\n{err}"


def test_the_store_fault_stands_the_selection_down(tmp_path: Path) -> None:
    """A run record that does not parse makes the done-record
    walk unreadable (a whole flush fails on it no more,
    fix-run-leftovers-r3-C1-2): the flush stands the selection down to its
    classified half, commits the rest — the person's spec file — and names
    the fault in its answer, while the analysis file stays untracked for
    the next survey's row, through the compaction flush and
    ``vsdd status --fix`` alike."""
    from vsdd.state.commits import flush

    root = state_fixtures.make_project(tmp_path)
    audit = _write_audit(root)
    note = root / ".factory" / "specs" / "architecture" / "SS-91.md"
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text(
        "---\nid: SS-91\ntitle: A person's note\nstatus: active\n---\n# SS-91\n",
        encoding="utf-8",
    )
    corrupt = root / ".factory" / "local" / "runs" / "r-20261206-0000-zz" / "run.json"
    corrupt.parent.mkdir(parents=True, exist_ok=True)
    corrupt.write_text("{not json", encoding="utf-8")

    result = flush(root, "probe")

    assert result["state"] == "committed", result
    assert "stood down" in result["error"], result
    assert "specs/architecture/SS-91.md" in _state_tree(root)
    status = subprocess.run(
        ["git", "-C", str(root / ".factory"), "status", "--porcelain=v1", "-uall"],
        capture_output=True, text=True, check=True,
    ).stdout
    assert f"?? {SECURITY_MD.removeprefix('.factory/')}" in status, status
    assert audit.is_file()

    # the compaction flush answers the same way through the real launcher
    from tests.hooks import runner_helpers as rh

    launch_sh = rh.PLUGIN / "py" / "launch.sh"
    precompact = rh.payload("PreCompact/session-rules-automatic.json")
    precompact["cwd"] = str(root)
    fired = rh.launch("sh", launch_sh, ["hook", "notify"], root,
                      stdin_text=json.dumps(precompact))
    assert fired.returncode == 0, fired.stderr
    assert f"?? {SECURITY_MD.removeprefix('.factory/')}" in subprocess.run(
        ["git", "-C", str(root / ".factory"), "status", "--porcelain=v1", "-uall"],
        capture_output=True, text=True, check=True,
    ).stdout
    assert audit.is_file()

    # and `vsdd status --fix` commits the rest and fails on nothing
    code, out, err = spp.vsdd(root, "status", "--fix", "--json", tmp=root.parent)
    assert code == 0, f"status --fix failed: {out}\n{err}"
    assert f"?? {SECURITY_MD.removeprefix('.factory/')}" in subprocess.run(
        ["git", "-C", str(root / ".factory"), "status", "--porcelain=v1", "-uall"],
        capture_output=True, text=True, check=True,
    ).stdout
    assert audit.is_file()


def test_a_stray_file_among_the_runs_stands_nothing_down(tmp_path: Path) -> None:
    """A plain file among the run records — Finder's ``.DS_Store`` — is no
    store fault (fix-run-leftovers-r3-C2-3): the walk passes it over, so a
    whole flush keeps its full selection and names no fault. The file a
    done record names is committed, which the stood-down classified half
    would have left out; the unrecorded attempt file stays untracked."""
    from vsdd.state import runs as runs_store
    from vsdd.state import steps
    from vsdd.state.commits import flush

    root = state_fixtures.make_project(tmp_path)
    audit = _write_audit(root)
    named = audit.with_name("named.md")
    named.write_text("# named by a done record\n", encoding="utf-8")
    run = runs_store.run_open(root, workflow="ingest", cycle="", session=spp.SESSION_ID)
    steps.store_step(root, {
        "step": {"run": run["id"], "name": "synthesize", "workflow": "ingest",
                 "subject": "", "attempt": 1, "method": "tdd"},
        "status": "done", "summary": "the file stood", "head": "",
        "artifacts": [".factory/analysis/codebase/named.md"], "gates": [], "data": {},
    }, "clerk", "")
    (root / ".factory" / "local" / "runs" / ".DS_Store").write_bytes(b"junk\n")

    result = flush(root, "probe")

    assert result["state"] == "committed", result
    assert result["error"] == "", result
    tree = _state_tree(root)
    assert "analysis/codebase/named.md" in tree, tree
    assert SECURITY_MD.removeprefix(".factory/") not in tree, tree
    assert audit.is_file()


def _release_approved(root: Path, cycle: str) -> None:
    """The cycle's release decision approved and committed, as
    test_cycles_close's own helper plants it — the close command's
    authority (commands/cycle.md)."""
    from vsdd.state import decisions
    from vsdd.state.store import write_record

    from .test_cycles_support import approved_release

    approved_release(root, cycle)
    record = decisions.decision_read(root, f"release@{cycle}")
    record["status"] = "approved"
    write_record(
        root / ".factory" / "cycles" / cycle / "decisions" / "release.json",
        record,
        cap=4_000,
        schema="decision-record",
    )
    subprocess.run(
        ["git", "-C", str(root / ".factory"), "add", "-A"], check=True
    )
    staged = subprocess.run(
        ["git", "-C", str(root / ".factory"), "diff", "--cached", "--quiet"],
        capture_output=True,
    )
    if staged.returncode != 0:
        subprocess.run(
            ["git", "-C", str(root / ".factory"), "-c", "user.email=t@t",
             "-c", "user.name=t", "commit", "-qm", "factory: work"],
            capture_output=True, check=True,
        )


def test_the_cycle_close_leaves_the_attempt_file_untracked(tmp_path: Path) -> None:
    """The cycle close's whole flush commits no unrecorded attempt's file
    (ORCH-182, the ruled tests): an attempt file with no stored result
    stays untracked through ``vsdd cycle close`` — run through the
    dispatcher a person's terminal runs — and the next survey lists it."""
    root = state_fixtures.make_project(tmp_path)
    _release_approved(root, state_fixtures.CYCLE)
    audit = _write_audit(root)

    code, out, err = spp.vsdd(root, "cycle", "close", "--version", "1.2.3", tmp=root.parent)
    assert code == 0, f"the cycle close failed: {out}\n{err}"

    assert audit.is_file()
    assert "analysis/codebase/security.md" not in _state_tree(root)

    answer = _survey(root)

    assert answer["ok"] is True
    assert answer["leftovers"], "the next survey lists no leftover"
    assert answer["leftovers"][0]["from"] == SECURITY_MD
    assert not audit.exists()


def test_the_briefs_checkpoint_leaves_the_attempt_file_untracked(tmp_path: Path) -> None:
    """The brief's checkpoint (``vsdd checkpoint brief``, the ruled tests
    of ORCH-182): its whole flush leaves the unrecorded attempt's file out
    of the commit, and the next survey lists it."""
    root = state_fixtures.make_project(tmp_path)
    audit = _write_audit(root)
    draft = root / ".factory" / "specs" / "product" / "brief.md"
    draft.parent.mkdir(parents=True, exist_ok=True)
    draft.write_text(BRIEF_DRAFT, encoding="utf-8")

    code, out, err = spp.vsdd(root, "checkpoint", "brief", "--json", tmp=root.parent)
    assert code == 0, f"checkpoint brief failed: {out}\n{err}"
    assert json.loads(out)["ok"] is True, out

    assert audit.is_file()
    assert "analysis/codebase/security.md" not in _state_tree(root)

    answer = _survey(root)

    assert answer["ok"] is True
    assert answer["leftovers"], "the next survey lists no leftover"
    assert answer["leftovers"][0]["from"] == SECURITY_MD
    assert not audit.exists()


BRIEF_DRAFT = """\
---
title: "The rig bench"
status: draft
---
## What it is
A bench that measures the one number.
## Who it is for
The bench engineer who waits for the rig.
## Why it matters
The rig waits hours for a number a minute buys.
## What makes it different
The existing benches measure three things, slowly.
## Scope
In: the rig driver, the one number, the report page
Out: the rig firmware
## Success
The rig's wait drops from hours to minutes on two tracked runs.
## Constraints
The rig's protocol is closed; the number is the protocol's own.
"""
