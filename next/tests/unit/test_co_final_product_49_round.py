"""This round's tests (fix-run-leftovers-r3-C2-3): the runs store's list.

``state/runs.py::runs_list`` passes an entry of the runs' directory that is
neither a directory nor a symlink — a Finder ``.DS_Store`` — over, keeps
raising for a run directory's own damaged record, and reads a symlinked
entry as it always has (a symlink to a directory through the link, a
symlink to a file still loudly, a broken symlink silently). Every survey
begins in ``surveys/steps.py::resumable``, which asks ``runs_list`` first:
with the stray file the real ``vsdd survey ingest`` answers ok instead of
'the ingest survey could not finish'.

The second round (co-final-product-49-r2, ORCH-877): the telling is the
entry's own ``lstat``. Where the runs' folder can be listed and its
entries cannot be stat'ed (mode 0444), no entry is passed over: the read
of the record rises as ``StoreCorrupt``, the row's contest raises and the
whole flush stands its selection down — under every Python, never a bare
``PermissionError`` (3.11, 3.12) and never a silent pass-over (3.14,
3.15), the mark's answers.
"""

from __future__ import annotations

import builtins
import errno
import io
import json
import os
import pathlib

import pytest

from vsdd.state import runs
from vsdd.state.store import StoreCorrupt

from tests.unit import state_fixtures
from tests.unit import survey_plan_project as spp


def _project(tmp_path, name: str):
    """A scratch root whose runs' directory exists."""
    root = tmp_path / name
    folder = root / ".factory" / "local" / "runs"
    folder.mkdir(parents=True)
    return root, folder


def _an_ended_and_a_live_run(root) -> None:
    """The 0444 world's population (ORCH-877): one live run and one
    ended run stand in the runs' folder when its mode drops."""
    runs.run_open(root, workflow="ingest", cycle="_standing",
                  session="sess-live", now="2026-12-06T05:00")
    ended = runs.run_open(root, workflow="discover", cycle="_standing",
                          session="sess-earlier", now="2026-12-06T05:10")
    runs.run_end(root, ended["id"], now="2026-12-06T05:20")


def test_runs_list_answers_the_real_runs_with_a_stray_file_among_them(tmp_path):
    """A plain file among the runs (.DS_Store) is passed over: the real runs
    are answered, also through resumable's filtered call, and nothing is
    raised (fix-run-leftovers-r3-C2-3; on the base the answer was
    StoreCorrupt '.../.DS_Store/run.json: cannot be read: [Errno 20]')."""
    root, folder = _project(tmp_path, "stray-file")
    seeded = runs.run_open(root, workflow="ingest", cycle="_standing",
                           session="sess-a", now="2026-12-06T05:00")
    (folder / ".DS_Store").write_bytes(b"\x00\x01 dsstore")

    listed = runs.runs_list(root)
    assert [record["id"] for record in listed] == [seeded["id"]]

    resumed = runs.runs_list(root, live=True, workflow="ingest", subject="")
    assert [record["id"] for record in resumed] == [seeded["id"]]


def test_a_run_directory_whose_record_does_not_parse_still_raises(tmp_path):
    """The bound: no corrupt record is passed over in silence. A run
    directory's own damaged run.json raises StoreCorrupt even beside a
    stray file, as it did on the base."""
    root, folder = _project(tmp_path, "corrupt-record")
    runs.run_open(root, workflow="ingest", cycle="_standing",
                  session="sess-a", now="2026-12-06T05:00")
    bad = folder / "r-2026120623590-bad001"
    bad.mkdir()
    (bad / "run.json").write_text("{not json", encoding="utf-8")
    (folder / ".DS_Store").write_bytes(b"\x00\x01 dsstore")

    try:
        runs.runs_list(root)
    except StoreCorrupt as exc:
        assert "does not parse" in str(exc)
    else:
        raise AssertionError("a corrupt run record was passed over in silence")


def test_a_run_directory_without_a_record_is_skipped(tmp_path):
    """A run directory that holds no run.json at all stays no answer — the
    base skipped it, and the stray-file guard must not widen past it."""
    root, folder = _project(tmp_path, "empty-run-folder")
    seeded = runs.run_open(root, workflow="ingest", cycle="_standing",
                           session="sess-a", now="2026-12-06T05:00")
    (folder / "r-2026120623591-emp0001").mkdir()

    listed = runs.runs_list(root)
    assert [record["id"] for record in listed] == [seeded["id"]]


def test_a_symlinked_entry_is_read_as_the_base_read_it(tmp_path):
    """The three symlink answers are the base's: through the link to a
    directory, loudly for a link to a file, silently for a broken link."""
    root, folder = _project(tmp_path, "links-readable")
    seeded = runs.run_open(root, workflow="ingest", cycle="_standing",
                           session="sess-a", now="2026-12-06T05:00")

    target = tmp_path / "linked-run"
    target.mkdir()
    linked = {
        "id": "r-2026120623592-lin0001",
        "workflow": "ingest",
        "subject": "",
        "cycle": "_standing",
        "session": "sess-linked",
        "start": "2026-12-06T06:00",
        "agents": 0,
        "parent": "",
        "stories": [],
        "request": "",
        "amendment": False,
        "ended": "",
    }
    (target / "run.json").write_text(json.dumps(linked), encoding="utf-8")
    (folder / "linked").symlink_to(target)
    (folder / "dead").symlink_to(tmp_path / "nowhere-gone")

    listed = runs.runs_list(root)
    assert [record["id"] for record in listed] == [seeded["id"], linked["id"]]

    file_root, file_folder = _project(tmp_path, "link-to-file")
    runs.run_open(file_root, workflow="ingest", cycle="_standing",
                  session="sess-b", now="2026-12-06T07:00")
    plain = tmp_path / "plain.json"
    plain.write_text("{}", encoding="utf-8")
    (file_folder / "flink").symlink_to(plain)

    try:
        runs.runs_list(file_root)
    except StoreCorrupt as exc:
        assert "flink" in str(exc)
    else:
        raise AssertionError("a symlink to a file was read quietly, unlike the base")


def test_the_survey_answers_ok_with_a_stray_file_among_the_runs(tmp_path):
    """Through the real ``vsdd survey ingest``: with a ``.DS_Store`` among
    the runs the survey answers ok (on the base it answered exit 1, ok
    false, 'the ingest survey could not finish')."""
    root = state_fixtures.make_project(tmp_path)
    (root / ".factory" / "local" / "runs").mkdir(parents=True, exist_ok=True)
    (root / ".factory" / "local" / "runs" / ".DS_Store").write_bytes(b"\x00\x01")

    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "ingest", "--wait", "60", "--json",
                              key=key, tmp=root.parent)
    assert code == 0, f"the real survey failed: {out}\n{err}"
    answer = json.loads(out)
    assert answer["ok"] is True, answer["error"]
    assert "could not finish" not in answer["error"]


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads any file")
def test_runs_list_raises_when_the_runs_folder_cannot_be_entered(tmp_path):
    """The folder can be listed and its entries cannot be stat'ed (mode
    0444, ORCH-877): no entry's lstat can be taken, so nothing is passed
    over and the read of the first run record raises ``StoreCorrupt``, as
    on the base — never a bare ``PermissionError`` (the mark under 3.11
    and 3.12) and never a silent empty list (the mark under 3.14, 3.15)."""
    root, folder = _project(tmp_path, "listed-not-entered")
    _an_ended_and_a_live_run(root)

    folder.chmod(0o444)
    try:
        try:
            runs.runs_list(root)
        except StoreCorrupt as exc:
            assert "cannot be read" in str(exc)
        else:
            raise AssertionError("an entry that cannot be told was passed over in silence")
    finally:
        folder.chmod(0o755)


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads any file")
def test_the_whole_flush_stands_its_selection_down(tmp_path):
    """The 0444 world through a whole flush (ORCH-877): the selection's
    record walk cannot be read, so the flush stands its selection down to
    the classified half, commits the rest or nothing, names the fault and
    fails on nothing — it never answers ``failed`` with a bare
    ``PermissionError``, as the mark did under 3.11 and 3.12."""
    from vsdd.state.commits import flush

    root = state_fixtures.make_project(tmp_path)
    folder = root / ".factory" / "local" / "runs"
    _an_ended_and_a_live_run(root)
    audit = root / ".factory" / "analysis" / "codebase" / "security.md"
    audit.parent.mkdir(parents=True, exist_ok=True)
    audit.write_text("# audit\n", encoding="utf-8")

    folder.chmod(0o444)
    try:
        result = flush(root, "probe")
    finally:
        folder.chmod(0o755)

    assert result["state"] in ("committed", "clean"), result
    assert "stood down" in result["error"], result


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads any file")
def test_the_rows_contest_raises_for_a_frame_without_a_lock(tmp_path):
    """The 0444 world at the leftovers row (ORCH-877): a frame without a
    lock is contested by any live run, and the contest reads the runs
    through ``runs_list`` — its fault rises as ``StoreCorrupt``, which
    ``set_aside`` takes and the row stands down. The mark answered 'no
    contest' under 3.14 and 3.15 and raised a bare ``PermissionError``
    under 3.11 and 3.12."""
    from vsdd.state.surveys.row_leftovers import _contested

    root, folder = _project(tmp_path, "contest-not-entered")
    _an_ended_and_a_live_run(root)

    folder.chmod(0o444)
    try:
        try:
            _contested(root, "spike", "", "sess-third", False)
        except StoreCorrupt as exc:
            assert "cannot be read" in str(exc)
        else:
            raise AssertionError("the contest read past a store it could not be told about")
    finally:
        folder.chmod(0o755)


def test_an_entry_whose_lstat_fails_for_another_reason_is_read_as_before(tmp_path, monkeypatch):
    """Ruling (T1) reads an entry whose ``lstat`` fails with any ``OSError``
    as the base read it — not only the ``EACCES`` of the 0444 world: with
    ``os.lstat`` failing ``EIO`` for the live run's entry alone,
    ``runs_list`` answers both runs; and when the record's own read fails
    with ``EIO`` too, it raises ``StoreCorrupt`` ('cannot be read:
    [Errno 5]') — never a bare ``OSError`` and never a silent pass-over.

    The read's fault stands at every door a reader opens the record's
    path through — ``os.open``, ``io.open``, ``builtins.open`` and
    ``Path.read_text`` — so the test holds whichever of them the store's
    reader takes (co-final-product-76-J1: the reader went from
    ``Path.read_text`` to ``os.open``, and a fault planted on
    ``read_text`` alone no longer reached the read). A reader that
    passes none of the four doors fails here by that name, not as a
    silent pass-over."""
    root, folder = _project(tmp_path, "lstat-io-error")
    _an_ended_and_a_live_run(root)
    whole = runs.runs_list(root)
    whole_ids = sorted(record["id"] for record in whole)
    live = next(record for record in whole if record.get("ended", "") == "")
    entry = folder / live["id"]
    record_file = entry / "run.json"

    real_lstat = os.lstat
    real_read_text = pathlib.Path.read_text
    real_os_open = os.open
    real_open = io.open
    doors: list[str] = []

    def io_lstat(path, *args, **kwargs):
        if str(path) == str(entry):
            raise OSError(errno.EIO, "Input/output error", str(entry))
        return real_lstat(path, *args, **kwargs)

    def is_the_record(path) -> bool:
        return isinstance(path, (str, os.PathLike)) and os.fspath(path) == str(record_file)

    def io_read_text(path, *args, **kwargs):
        if str(path) == str(record_file):
            doors.append("Path.read_text")
            raise OSError(errno.EIO, "Input/output error", str(record_file))
        return real_read_text(path, *args, **kwargs)

    def io_os_open(path, *args, **kwargs):
        if is_the_record(path):
            doors.append("os.open")
            raise OSError(errno.EIO, "Input/output error", str(record_file))
        return real_os_open(path, *args, **kwargs)

    def io_open(file, *args, **kwargs):
        if is_the_record(file):
            doors.append("open")
            raise OSError(errno.EIO, "Input/output error", str(record_file))
        return real_open(file, *args, **kwargs)

    with monkeypatch.context() as m:
        m.setattr(os, "lstat", io_lstat)
        listed = runs.runs_list(root)
        assert sorted(record["id"] for record in listed) == whole_ids

        m.setattr(pathlib.Path, "read_text", io_read_text)
        m.setattr(os, "open", io_os_open)
        m.setattr(io, "open", io_open)
        m.setattr(builtins, "open", io_open)
        try:
            runs.runs_list(root)
        except StoreCorrupt as exc:
            assert "cannot be read" in str(exc)
            assert "[Errno 5]" in str(exc)
        else:
            assert doors, (
                "the planted fault never reached the record's read: the reader opens "
                "the record through a door this test does not hold"
            )
            raise AssertionError("an unreadable run record was passed over in silence")
