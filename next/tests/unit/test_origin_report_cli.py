"""``vsdd status`` and ``vsdd doctor`` through the real dispatcher, with the
section ``origin`` (plan widen/wave-4/origin-report.md 7; the rows 1 to 3 of
1.4). tc. The environment is the template's; one project is at ``pro j é``.
"""

from __future__ import annotations

import io
import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from tests.unit import origin_report_project as ORP  # noqa: E402
from tests.unit import story_ready  # noqa: E402
from tests.unit.caller_markers import verdict, write  # noqa: E402
from vsdd.cli import dispatch  # noqa: E402
from vsdd.schema import load_registry, validate  # noqa: E402
from vsdd.state import status_origin as SO  # noqa: E402

NEXT = Path(__file__).resolve().parents[2]
SCHEMAS = NEXT / "plugins" / "vsdd-factory" / "schemas"
REGISTRY = load_registry(SCHEMAS)

SESSION = "sess-origin-cli"

_STORY = "S-9.01"


def _project(tmp_path, name: str = "pro j é"):
    root = story_ready.make_project(Path(tmp_path) / name, story=_STORY)
    return root, ORP.events_dir_for(root)


def _run(root, *args, key: str | None = None, environ=None, tty=False) -> tuple:
    out, err = io.StringIO(), io.StringIO()
    environment = {"HOME": str(root.parent), "PATH": os.environ.get("PATH", "")}
    if key is not None:
        environment["VSDD_CALLER"] = key
    environment.update(environ or {})
    code = dispatch.main(
        [str(one) for one in args],
        cwd=str(root),
        stdout=out,
        stderr=err,
        stdin_tty=tty,
        environ=environment,
    )
    text = out.getvalue()
    data = json.loads(text) if text.strip().startswith("{") else {}
    return code, data, err.getvalue(), text


# ------------------------------------------------------------------ status ---


@pytest.mark.origin_refused
def test_status_lines_and_json(tmp_path):
    """Rows 1 and 2: after refused calls the D36 lines stand under the
    sections, ``--json``'s ``origin`` is ``origin_report``'s and passes the
    shipped schema; with nothing refused the origin key is zeros."""
    root, events = _project(tmp_path)
    # Row 2 first: nothing refused, no D36 line, origin with zeros.
    code, data, err, text = _run(root, "-C", root, "status", "--json", environ={
        "VSDD_EVENTS_DIR": str(events),
    })
    assert code == 0, err
    rep = data["origin"]
    assert rep["refused"] == 0 and rep["events"] == "read"
    assert rep["launches"] is None
    _code, _data, _err, text = _run(root, "-C", root, "status", environ={
        "VSDD_EVENTS_DIR": str(events),
    })
    assert "Script origin (decision D36):" not in text

    # Row 1: three refusals of one code, the newest with a run, and one
    # unread launch; the section's lines stand in the text and the object.
    for number in range(3):
        ORP.refuse(root, SESSION, code="unjudged", run=f"r-{number}",
                   command=f"gate red --run r-{number}")
    ORP.unread(root, reason="script")
    code, data, err, text = _run(root, "-C", root, "status", "--json", environ={
        "VSDD_EVENTS_DIR": str(events),
    })
    assert code == 0, err
    rep = data["origin"]
    assert rep["refused"] == 3 and rep["unread"] == 1
    assert rep["codes"][0]["code"] == "unjudged"
    assert rep["newest"]["what"] == "gate red --run r-2"
    assert validate(data, REGISTRY["status.schema.json"], REGISTRY) == []
    expected = SO.origin_report(root, events_dir=events, session_id="")
    assert rep == expected
    _code, _data, _err, text = _run(root, "-C", root, "status", environ={
        "VSDD_EVENTS_DIR": str(events),
    })
    assert "Script origin (decision D36):" in text
    assert "Calls refused, run not judged shipped (two newest days): 3: unjudged 3" in text
    assert "Launches not read: 1 (script 1)" in text

    # The briefing's problem line: vsdd status lists it too (D1).
    assert any(problem["code"] == "origin_refused" for problem in data["problems"])


@pytest.mark.origin_refused
def test_status_checks_resolve_the_events_dir(tmp_path):
    """WR-origin-report-1, the path of ordinary use: the checks verb reads
    the events though ``status`` popped the object's own key, so the newest
    line keeps its sentence with a second session's marker, and the
    caller's own write fault counts 1."""
    root, events = _project(tmp_path, name="checks-events")
    ORP.refuse(root, "sess-holder", code="platform_unrecognised", workflow="ingest",
               step="review-adversary", run="", agent_type="vsdd-factory:adversary")
    ORP.unread(root, "sess-holder", reason="script")
    key = write(root, session_id="sess-reader", origin=None)
    code, data, err, _text = _run(root, "-C", root, "status", "--json", key=key, environ={
        "VSDD_EVENTS_DIR": str(events),
    })
    assert code == 0, err
    rep = data["origin"]
    assert rep["newest"]["unread"] == "script 1", rep["newest"]
    assert validate(data, REGISTRY["status.schema.json"], REGISTRY) == []
    _code, _data, _err, text = _run(root, "-C", root, "status", key=key, environ={
        "VSDD_EVENTS_DIR": str(events),
    })
    assert "The launch of session sess-holder was not read (script 1)," \
        " so its steps could not be judged; the launch was not at fault." in text
    # The caller's own write fault — an event, no record line, the record
    # write having failed — counts through the same door.
    ORP.unread(root, "sess-reader", reason="write", failed="launch")
    code, data, err, _text = _run(root, "-C", root, "status", "--json", key=key, environ={
        "VSDD_EVENTS_DIR": str(events),
    })
    assert code == 0, err
    rep = data["origin"]
    assert rep["launches"]["state"] == "read", rep["launches"]
    assert rep["launches"]["unread"] == 1, rep["launches"]
    assert rep["launches"]["unread_reasons"] == {"write": 1}, rep["launches"]


def test_doctor_began_fault_alone_warns_nowhere(tmp_path, monkeypatch):
    """WR-origin-report-C1-4: a began fault alone gives no unread count, no
    ``Launches not read`` line and no warn on the doctor's rows."""
    from vsdd.doctor import table as doctor_table

    monkeypatch.setattr(doctor_table, "DEADLINE_SECONDS", 10_000.0)
    root, events = _project(tmp_path, name="doc-began")
    from tests.unit import _doctor_support as sup

    home = sup.make_home(tmp_path)
    ORP.began(root, "sess-began-only")
    ORP.unread(root, "sess-began-only", reason="write", failed="began")
    key = write(root, session_id="sess-began-only", origin=None)
    _code, out, _err = sup.doctor(root, "doctor", "--json", home=home, caller_key=key,
                                  environ={"VSDD_EVENTS_DIR": str(events)})
    built = json.loads(out)
    assert not sup.statuses_of(built, "origin.report.unread")
    launches = sup.find_line(built, "origin.report.launches")
    assert launches["status"] == "ok", launches["summary"]
    statuses = sup.statuses_of(built, "origin.report")
    assert "warn" not in statuses, statuses


def test_status_launches_with_a_marker(tmp_path):
    """``launches`` filled with a session's marker, ``null`` without one."""
    root, events = _project(tmp_path)
    ORP.launch(root, SESSION)
    key = write(root, session_id=SESSION, origin=None)
    code, data, err, _text = _run(root, "-C", root, "status", "--json", key=key, environ={
        "VSDD_EVENTS_DIR": str(events),
    })
    assert code == 0, err
    assert data["origin"]["launches"] == {
        "state": "read", "recorded": 1, "judged_shipped": 1,
        "unread": 0, "unread_reasons": {}, "reason": "",
    }
    code, data, err, _text = _run(root, "-C", root, "status", "--json", environ={
        "VSDD_EVENTS_DIR": str(events),
    })
    assert code == 0, err
    assert data["origin"]["launches"] is None


@pytest.mark.origin_refused
def test_status_bound_with_a_marker(tmp_path):
    """WR-origin-report-7: the key is bounded again after the checks verb
    filled ``launches`` — through ``vsdd status --json`` with a caller
    marker, ``origin`` stays at :data:`SO.ORIGIN_BYTES` compact UTF-8
    bytes."""
    root, events = _project(tmp_path)
    events.mkdir(parents=True, exist_ok=True)
    daily = ORP.file_under(root, "today")
    long_command = "命令ワード " * 200
    from vsdd.state.origin_refusal import ALL_CODES

    for code_name in ALL_CODES:
        for number in range(4):
            daily.open("a", encoding="utf-8").write(
                json.dumps({
                    "type": "origin.refused",
                    "ts": f"2026-12-01T09:00:{number:02d}.000Z",
                    "check": "run",
                    "code": code_name,
                    "run": "r-" + "x" * 60,
                    "workflow": "w" * 32,
                    "agent_type": "a" * 64,
                    "command": long_command,
                }) + "\n"
            )
    key = write(root, session_id=SESSION, origin=None)
    code, data, err, _text = _run(root, "-C", root, "status", "--json", key=key, environ={
        "VSDD_EVENTS_DIR": str(events),
    })
    assert code == 0, err
    origin = data["origin"]
    assert origin["launches"]["state"] == "read", origin["launches"]
    size = len(json.dumps(origin, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    assert size <= SO.ORIGIN_BYTES, size
    assert origin["codes_more"] >= len(ALL_CODES) - 6


# ---------------------------------------------------------------- from_file ---


def _refused_survey(root: Path, *, state: str, workflow: str, session: str) -> None:
    """One real survey refused by the real row, its verdict a marker's."""
    origin = verdict(state, keys=["scriptPath"], name=f"vsdd-factory:{workflow}",
                     workflow=workflow)
    key = write(root, session_id=session, origin=origin)
    ORP.launch(root, session, workflow=workflow, name=f"vsdd-factory:{workflow}",
               keys=["args", "name", "scriptPath"])
    code, data, err, _text = _run(
        root, "-C", root, "survey", "story", "--subject", _STORY, "--json", key=key,
        environ={"VSDD_EVENTS_DIR": str(ORP.events_dir_for(root))},
    )
    assert code == 1, (code, data, err)
    rows = {row["name"]: row for row in data.get("preconditions", [])}
    assert rows["shipped_script"]["met"] is False, data


@pytest.mark.origin_refused
def test_from_file(tmp_path):
    """A copy and an edited copy, each refused by the real survey in its own
    project: the code is ``not_shipped`` in both, the lines are equal once
    ``newest.ts`` is replaced, and no launch is judged shipped. A second
    refusal of another code under the same workflow rides in the first
    project's log, so the rows count by code, never by workflow alone."""
    reports = []
    for name, state, workflow in (
        ("a copy", "no_saved_copy", "spike"),
        ("an edited copy", "not_shipped", ""),
    ):
        root, events = _project(tmp_path, name=name.replace(" ", "-"))
        _refused_survey(root, state=state, workflow=workflow, session=SESSION)
        rep = SO.origin_report(root, events_dir=events, session_id=SESSION)
        assert rep["refused"] == 1, (name, rep)
        assert rep["codes"][0]["code"] == "not_shipped", (name, rep)
        assert rep["launches"]["judged_shipped"] == 0, name
        # The event carries no state: the two reports are alike in words.
        reports.append(rep)
    equalized = []
    for rep in reports:
        newest = dict(rep["newest"])
        newest["ts"] = "2026-12-01T09:00:00.000Z"
        stripped = {**rep, "newest": newest}
        equalized.append(json.dumps(stripped, sort_keys=True))
    assert equalized[0] == equalized[1], equalized

    # Two codes, one workflow, one project: two rows (the break that counts
    # by workflow alone folds them into one).
    root, events = _project(tmp_path, name="two-codes")
    ORP.refuse(root, SESSION, code="not_shipped", run="r-1", workflow="spike",
               command="gate red --run r-1")
    ORP.refuse(root, SESSION, code="unjudged", run="r-2", workflow="spike",
               command="gate red --run r-2")
    rep = SO.origin_report(root, events_dir=events, session_id="")
    assert rep["refused"] == 2, rep
    assert [row["code"] for row in rep["codes"]] == ["not_shipped", "unjudged"], rep
    assert all(row["workflow"] == "spike" for row in rep["codes"]), rep


# ------------------------------------------------------------------- doctor ---


@pytest.mark.origin_refused
def test_doctor_rows(tmp_path, monkeypatch):
    """Row 3 through the real command: 3.4's ids and statuses, the exit
    status unchanged, ``launches`` with a marker ``ok`` and without one
    ``skipped``. The deadline of the table is lifted for the test: no test
    rests on the machine finishing a whole doctor inside 90 s."""
    from vsdd.doctor import table as doctor_table

    monkeypatch.setattr(doctor_table, "DEADLINE_SECONDS", 10_000.0)
    root, events = _project(tmp_path, name="doc-proj")
    from tests.unit import _doctor_support as sup

    home = sup.make_home(tmp_path)

    # Without refusals: the same exit status, refused and unmeasured none.
    key0 = write(root, session_id=SESSION, origin=None)
    code0, out0, err0 = sup.doctor(root, "doctor", "--json", home=home, caller_key=key0,
                                   environ={"VSDD_EVENTS_DIR": str(events)})
    built0 = json.loads(out0)
    statuses = sup.statuses_of(built0, "origin.report")
    assert "warn" not in statuses and "fail" not in statuses, statuses
    assert sup.find_line(built0, "origin.report.refused")["status"] == "ok"

    for number in range(3):
        ORP.refuse(root, SESSION, code="unjudged", run=f"r-{number}",
                   command=f"gate red --run r-{number}")
    ORP.unread(root, reason="both")
    ORP.launch(root, SESSION)
    # One launch the recorder could not read (ORCH-114): the launches line
    # warns while the session holds an unread launch, in the row's words.
    ORP.launch_unread(root, SESSION, reason="script")
    key = write(root, session_id=SESSION, origin=None)
    code1, out1, err1 = sup.doctor(root, "doctor", "--json", home=home, caller_key=key,
                                   environ={"VSDD_EVENTS_DIR": str(events)})
    built = json.loads(out1)
    assert code1 == code0, "a warn of the origin section changes the exit status"
    refused = sup.find_line(built, "origin.report.refused")
    assert refused["status"] == "warn"
    assert "Calls refused, run not judged shipped" in refused["summary"]
    assert refused["fix"].startswith("Start it by its command:")
    unread = sup.find_line(built, "origin.report.unread")
    assert unread["status"] == "warn"
    # The unread launches are two: the event `unread` logs, and the record's
    # `launch_unread` row with the event beside it that the real writer
    # always logs (ORCH-114).
    assert "Launches not read: 2 (script 1, both 1)" in unread["summary"]
    launches = sup.find_line(built, "origin.report.launches")
    launches_file = Path(root) / ".factory" / "local" / "hooks" / "launches" / f"{SESSION}.jsonl"
    assert launches["status"] == "warn", (
        launches["summary"], launches_file.exists(),
        launches_file.read_text(encoding="utf-8") if launches_file.exists() else "",
    )
    assert "judged shipped" in launches["summary"], (
        launches["summary"], launches_file.exists(),
        launches_file.read_text(encoding="utf-8") if launches_file.exists() else "",
    )
    assert "1 not read (script 1)" in launches["summary"], launches["summary"]
    for line in built["checks"]:
        if line["id"].startswith("origin.report"):
            assert line["status"] != "fail", line

    # Without a marker: the launches line is skipped.
    _code, out2, _err = sup.doctor(root, "doctor", "--json", home=home,
                                   environ={"VSDD_EVENTS_DIR": str(events)})
    built2 = json.loads(out2)
    skipped = sup.find_line(built2, "origin.report.launches")
    assert skipped["status"] == "skipped"
    # The session's record is empty (no launch line yet): still ok.
    key_other = write(root, session_id="sess-other", origin=None)
    _code, out3, _err = sup.doctor(root, "doctor", "--json", home=home,
                                   caller_key=key_other,
                                   environ={"VSDD_EVENTS_DIR": str(events)})
    empty = sup.find_line(json.loads(out3), "origin.report.launches")
    assert empty["status"] == "ok"
    assert "no launch" in empty["summary"]


@pytest.mark.origin_refused
def test_doctor_rows_read_with_the_row_own_session(tmp_path, monkeypatch):
    """The doctor's own reader (widen-origin-report-r2-C2-1): through the
    real ``bin/vsdd doctor --json``, the row built with the caller marker's
    session says ``This session's launch`` of that session's unread launch,
    and a row built with another session's marker names sess-u's — the
    reader is the row's own, named and not borrowed from the status verbs'
    slot. Read with the slot, a doctor process that never ran a status verb
    answers the named sentence for the row's own session too."""
    from vsdd.doctor import table as doctor_table

    monkeypatch.setattr(doctor_table, "DEADLINE_SECONDS", 10_000.0)
    root, events = _project(tmp_path, name="doc-own-reader")
    from tests.unit import _doctor_support as sup

    home = sup.make_home(tmp_path)
    ORP.refuse(root, "sess-u", code="platform_unrecognised", workflow="ingest",
               step="review-adversary", run="", agent_type="vsdd-factory:adversary")
    ORP.unread(root, "sess-u", reason="script")
    key = write(root, session_id="sess-u", origin=None)
    _code, out, _err = sup.doctor_binary(
        root, "doctor", "--json", home=home,
        environ={"VSDD_EVENTS_DIR": str(events), "VSDD_CALLER": key},
    )
    built = json.loads(out)
    refused = sup.find_line(built, "origin.report.refused")
    assert "This session's launch was not read (script 1)" in refused["summary"], \
        refused["summary"]

    # The same report read with another session's marker names sess-u.
    other = write(root, session_id="sess-v", origin=None)
    _code, out, _err = sup.doctor_binary(
        root, "doctor", "--json", home=home,
        environ={"VSDD_EVENTS_DIR": str(events), "VSDD_CALLER": other},
    )
    built = json.loads(out)
    refused = sup.find_line(built, "origin.report.refused")
    assert "The launch of session sess-u was not read (script 1)" in refused["summary"], \
        refused["summary"]


def test_doctor_unmeasured_and_raising(tmp_path, monkeypatch):
    """The event log unreadable: ``unmeasured``, the exit unchanged; a
    raising report: the one broad line, never ``fail``. The table's
    deadline is lifted: no test rests on the machine's speed."""
    from vsdd.doctor import table as doctor_table

    monkeypatch.setattr(doctor_table, "DEADLINE_SECONDS", 10_000.0)
    from tests.unit import _doctor_support as sup

    root, events = _project(tmp_path, name="doc-raising")
    home = sup.make_home(tmp_path)
    as_file = Path(tmp_path) / "events-file"
    as_file.write_text("x", encoding="utf-8")
    code0, out0, _err = sup.doctor(root, "doctor", "--json", home=home,
                                   environ={"VSDD_EVENTS_DIR": str(as_file)})
    built0 = json.loads(out0)
    refused = sup.find_line(built0, "origin.report.refused")
    assert refused["status"] == "unmeasured"
    assert "could not be read" in refused["summary"]
    assert not sup.statuses_of(built0, "origin.report.unread")

    # The row module's one broad except: a raising origin_report answers
    # ``unmeasured`` and leaves the exit alone.
    from vsdd.state import status_origin as SO

    code_before, out_before, _e = sup.doctor(root, "doctor", "--json", home=home,
                                             environ={"VSDD_EVENTS_DIR": str(events)})
    monkeypatch.setattr(SO, "origin_report", lambda *a, **k: (_ for _ in ()).throw(
        RuntimeError("boom")))
    code_after, out_after, _e = sup.doctor(root, "doctor", "--json", home=home,
                                           environ={"VSDD_EVENTS_DIR": str(events)})
    monkeypatch.undo()
    built = json.loads(out_after)
    line = sup.find_line(built, "origin.report")
    assert line["status"] == "unmeasured"
    assert "RuntimeError" in line["summary"]
    assert code_after == code_before


# ---------------------------------------------------------- reads_only, schema ---


@pytest.mark.origin_refused
def test_reads_only(tmp_path, monkeypatch):
    """``status`` and ``doctor`` change no file's time under ``.factory/``.
    The launch record is aged first: a refresh touches only a record older
    than its age, and a fresh one would hide it."""
    import time

    from vsdd.doctor import table as doctor_table
    from vsdd.hooks import launches as LN

    monkeypatch.setattr(doctor_table, "DEADLINE_SECONDS", 10_000.0)
    root, events = _project(tmp_path, name="reads-proj")
    ORP.refuse(root, SESSION, code="unjudged", command="vsdd")
    ORP.launch(root, SESSION)
    aged = time.time() - 2 * 86400
    os.utime(LN.path(root, SESSION), (aged, aged))

    def mtimes() -> dict:
        base = Path(root) / ".factory"
        return {
            str(p.relative_to(root)): p.stat().st_mtime_ns
            for p in sorted(base.rglob("*")) if p.is_file()
        }

    before = mtimes()
    code, data, err, _text = _run(root, "-C", root, "status", "--json",
                                  key=write(root, session_id=SESSION, origin=None),
                                  environ={"VSDD_EVENTS_DIR": str(events)})
    assert mtimes() == before, "vsdd status wrote or touched a file"
    assert code == 0, err
    assert data["origin"]["refused"] == 1, data["origin"]
    assert data["origin"]["codes"][0]["code"] == "unjudged", data["origin"]
    from tests.unit import _doctor_support as sup

    sup.doctor(root, "doctor", "--json", home=sup.make_home(tmp_path),
               caller_key=write(root, session_id=SESSION, origin=None),
               environ={"VSDD_EVENTS_DIR": str(events)})
    assert mtimes() == before, "vsdd doctor wrote or touched a file"


def test_schema():
    """``valid_origin`` passes the shipped schema; a ``newest`` with a
    ``state`` is refused."""
    fixtures = Path(__file__).parent / "fixtures" / "schemas" / "status"
    valid = json.loads((fixtures / "valid_origin.json").read_text(encoding="utf-8"))
    assert validate(valid, REGISTRY["status.schema.json"], REGISTRY) == []
    invalid = json.loads((fixtures / "invalid_origin_state.json").read_text(encoding="utf-8"))
    errors = validate(invalid, REGISTRY["status.schema.json"], REGISTRY)
    assert errors
    assert "state" in str(errors[0])
