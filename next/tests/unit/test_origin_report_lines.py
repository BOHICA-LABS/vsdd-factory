"""The section ``origin``'s one function (plan widen/wave-4/origin-report.md
7; the rows of 1.4 and the seams). tl.

Every record here is written by the real writers: events through
:class:`vsdd.events.EventLog`, launches through
:func:`vsdd.hooks.launches.append`, refusals through the dispatcher's own
door for ``F::event_seam``. No record is typed by hand.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import origin_report_project as ORP  # noqa: E402
from vsdd.hooks import launches as LN  # noqa: E402
from vsdd.hooks import origin as OR  # noqa: E402
from vsdd.schema import load_registry, validate  # noqa: E402
from vsdd.state import status_origin as SO  # noqa: E402
from vsdd.state import status_report as SR  # noqa: E402
from vsdd.state.origin_refusal import (  # noqa: E402
    ALL_CODES,
    LEAD_CHARS,
    code_of,
    do_of,
    parts,
    start_line,
)
from vsdd.state.status_rule_errors import one_line  # noqa: E402

NEXT = Path(__file__).resolve().parents[2]
SCHEMAS = NEXT / "plugins" / "vsdd-factory" / "schemas"
REGISTRY = load_registry(SCHEMAS)

SESSION = "sess-origin-lines"

_VALID_MINIMAL = json.loads(
    (Path(__file__).parent / "fixtures" / "schemas" / "status" / "valid_minimal.json").read_text(
        encoding="utf-8"
    )
)


def _project(tmp_path, name="proj") -> tuple:
    """One scratch project and its own events directory: the events of one
    case never reach another's."""
    base = Path(tmp_path) / name
    (base / ".factory" / "local").mkdir(parents=True, exist_ok=True)
    return base, ORP.events_dir_for(base)


def _schema_errors(obj: dict) -> list:
    return validate(obj, REGISTRY["status.schema.json"], REGISTRY)


# --------------------------------------------------------------- path_table ---


@pytest.mark.origin_refused
def test_path_table(tmp_path):
    """3.1: on each path the nine keys and their types, and the report rides
    in the shipped status schema beside ``valid_minimal``."""
    root, events = _project(tmp_path)
    # Read; no events directory yet: the counts, launches null without a
    # session, and the whole object passes the shipped schema.
    rep = SO.origin_report(root, events_dir=events, session_id="")
    assert set(rep) == {
        "events", "refused", "malformed", "codes", "codes_more", "newest",
        "unread", "unread_reasons", "launches",
    }
    assert rep["events"] == "read"
    assert rep["launches"] is None
    assert rep["newest"] is None
    assert rep["codes"] == [] and rep["codes_more"] == 0
    obj = {**_VALID_MINIMAL, "origin": rep}
    assert _schema_errors(obj) == [], _schema_errors(obj)

    ORP.refuse(root, SESSION, code="unjudged", command="gate red --run r-1")
    ORP.launch(root, SESSION)
    rep = SO.origin_report(root, events_dir=events, session_id=SESSION)
    assert rep["refused"] == 1
    assert set(rep["codes"][0]) == {"code", "count", "since", "workflow"}
    assert rep["newest"]["start"] == start_line(rep["newest"]["workflow"])
    assert set(rep["newest"]) == {
        "ts", "check", "code", "run", "workflow", "agent_type", "what", "start",
        "session_id", "unread",
    }
    assert rep["launches"]["state"] == "read"
    assert set(rep["launches"]) == {
        "state", "recorded", "judged_shipped", "unread", "unread_reasons", "reason",
    }
    assert rep["launches"]["unread"] == 0 and rep["launches"]["unread_reasons"] == {}
    assert _schema_errors({**_VALID_MINIMAL, "origin": rep}) == []

    # A session with no record yet: read, zeros.
    assert SO.launches(root, "sess-without-record") == {
        "state": "read", "recorded": 0, "judged_shipped": 0,
        "unread": 0, "unread_reasons": {}, "reason": "",
    }


# -------------------------------------------------------------------- lines ---


@pytest.mark.origin_refused
def test_lines(tmp_path):
    """3.3: each of the seven lines from its cause, none without it."""
    root, events = _project(tmp_path)
    # Nothing at all: no line.
    rep = SO.origin_report(root, events_dir=events, session_id="")
    assert SO.lines(rep) == []

    # Line 1: the log could not be read (the directory is a file).
    as_file = Path(tmp_path) / "events-file"
    as_file.write_text("not a directory", encoding="utf-8")
    rep = SO.origin_report(root, events_dir=as_file, session_id="")
    assert rep["events"] == "unreadable"
    assert SO.lines(rep) == ["Refused calls: the event log could not be read"]

    # Lines 2 and 3: refusals, with the newest in full.
    for _ in range(4):
        ORP.refuse(root, SESSION, code="unjudged", command="gate red --run r-1")
    ORP.refuse(root, SESSION, code="not_shipped", step="step-one")
    rep = SO.origin_report(root, events_dir=events, session_id="")
    lines = SO.lines(rep)
    assert lines[0].startswith("Calls refused, run not judged shipped (two newest days): 5: ")
    assert "unjudged 4" in lines[0] and "not_shipped 1" in lines[0]
    assert lines[1].startswith("Newest: ")
    assert "[origin/not_shipped] run by builder: step-one" in lines[1]
    assert ". Run instead: " in lines[1]

    # A run on the newest adds ", run <run>"; a main-session agent is named.
    ORP.refuse(root, SESSION, code="unjudged", run="r-9", command="checkpoint story",
               agent_type="")
    lines = SO.lines(SO.origin_report(root, events_dir=events, session_id=""))
    assert ", run r-9" in lines[1]
    assert "by the main session" in lines[1]

    # Line 4: malformed lines are counted and said.
    daily = ORP.file_under(root, "today")
    daily.open("a", encoding="utf-8").write(
        json.dumps({"type": "origin.refused", "ts": "2026-12-01T09:00:00Z", "code": "x"}) + "\n"
    )
    rep = SO.origin_report(root, events_dir=events, session_id="")
    assert f"Refusal lines not read: {rep['malformed']}" in SO.lines(rep)

    # Line 5: unread launches, by reason, in the reason's order; an unknown
    # reason is other (WR-origin-report-4).
    ORP.unread(root, reason="run")
    ORP.unread(root, reason="script")
    ORP.unread(root, reason="line")
    rep = SO.origin_report(root, events_dir=events, session_id="")
    assert "Launches not read: 3 (run 1, script 1, other 1)" in SO.lines(rep)

    # Line 6: the session's launches; a record with none says nothing.
    ORP.shift_today_to(root, "2026-01-01")
    ORP.launch(root, SESSION)
    rep = SO.origin_report(root, events_dir=events, session_id=SESSION)
    assert "Launches this session: 1, 1 judged shipped" in SO.lines(rep)
    launchless = SO.origin_report(root, events_dir=events, session_id="sess-empty")
    assert not any(row.startswith("Launches this session:") for row in SO.lines(launchless))

    # Line 6 again (ORCH-114): the record's own unread line is counted and
    # said, so a session whose only launch was not read is not silent; a
    # write fault is the event's, which no record line can carry. A fault
    # that was no launch — the clear's began line — is not counted
    # (WR-origin-report-C1-4). The evidence lands in today's file, where
    # the pairing reads it beside the refusals that follow.
    ORP.launch_unread(root, "sess-missed", reason="script")
    ORP.unread(root, "sess-missed", reason="write", failed="launch")
    rep = SO.origin_report(root, events_dir=events, session_id="sess-missed")
    assert rep["launches"]["unread"] == 2
    assert rep["launches"]["unread_reasons"] == {"script": 1, "write": 1}
    assert "Launches this session: 0, 0 judged shipped, 2 not read (script 1, write 1)" \
        in SO.lines(rep)
    ORP.unread(root, "sess-clear", reason="write", failed="launch")
    ORP.unread(root, "sess-clear", reason="write", failed="began")
    rep = SO.origin_report(root, events_dir=events, session_id="sess-clear")
    assert rep["launches"]["unread"] == 1, rep["launches"]
    assert rep["launches"]["unread_reasons"] == {"write": 1}
    assert "Launches this session: 0, 0 judged shipped, 1 not read (write 1)" \
        in SO.lines(rep)
    # A began fault alone is no unread launch anywhere
    # (WR-origin-report-C1-4): no count, no line, and no launches row.
    only_root, only_events = _project(tmp_path, "only-began")
    ORP.unread(only_root, "sess-only-began", reason="write", failed="began")
    rep = SO.origin_report(only_root, events_dir=only_events, session_id="")
    assert rep["unread"] == 0, rep
    assert not any(row.startswith("Launches not read") for row in SO.lines(rep))
    only = SO.origin_report(only_root, events_dir=only_events, session_id="sess-only-began")
    assert only["launches"]["unread"] == 0, only["launches"]
    # A write event that carries no failed field is a fault of the launch
    # line, the careful reading (WR-origin-report-C1-4): counted and paired
    # by all three readers.
    ORP.unread(only_root, "sess-nofield", reason="write")
    rep = SO.origin_report(only_root, events_dir=only_events, session_id="sess-nofield")
    assert rep["unread"] == 1 and rep["unread_reasons"] == {"write": 1}, rep
    assert rep["launches"]["unread"] == 1, rep["launches"]
    assert rep["launches"]["unread_reasons"] == {"write": 1}, rep["launches"]

    # The pairing reader is the third reader on the one predicate
    # (WR-origin-report-C1-4): a began fault pairs nothing — a refusal of
    # the session whose only launch_unread event is the clear's own line is
    # the person's, unsaid and unsoftened — and a write event that carries
    # no failed field is a fault of the launch line, counted and paired
    # like one.
    pair_root, pair_events = _project(tmp_path, "only-began-pair")
    ORP.unread(pair_root, "sess-began-pair", reason="write", failed="began")
    ORP.refuse(pair_root, "sess-began-pair", code="platform_unrecognised", workflow="ingest",
               step="review-adversary", run="", agent_type="vsdd-factory:adversary")
    rep = SO.origin_report(pair_root, events_dir=pair_events, session_id="")
    assert rep["newest"]["unread"] == "", rep["newest"]
    assert "was not at fault" not in " ".join(SO.lines(rep, reader=""))
    nofield_root, nofield_events = _project(tmp_path, "only-nofield-pair")
    ORP.unread(nofield_root, "sess-nofield", reason="write")
    ORP.refuse(nofield_root, "sess-nofield", code="platform_unrecognised", workflow="ingest",
               step="review-adversary", run="", agent_type="vsdd-factory:adversary")
    rep = SO.origin_report(nofield_root, events_dir=nofield_events, session_id="sess-nofield")
    assert rep["newest"]["unread"] == "write 1", rep["newest"]
    assert "This session's launch was not read (write 1)," \
        " so its steps could not be judged; the launch was not at fault." \
        in " ".join(SO.lines(rep, reader="sess-nofield"))

    # The pairing reader is the reader measured (WR-origin-report-C1-4,
    # part 2): the same no-field write event read with no session named —
    # the pairing from the log alone, the reader a status call with no
    # marker and the briefing use — marks the newest row by the refusal's
    # own session and says the sentence naming it. Skipped by the pairing,
    # the row loses the mark and the sentence both.
    rep = SO.origin_report(nofield_root, events_dir=nofield_events, session_id="")
    assert rep["newest"]["unread"] == "write 1", rep["newest"]
    assert "The launch of session sess-nofield was not read (write 1)," \
        in " ".join(SO.lines(rep, reader=""))

    # Line 3 (ORCH-114): with the session's unread launch beside refusals,
    # the newest line says the launch was not read and why, in SO's words,
    # and the report ties them by the refusal's own session. The evidence
    # stands in the two newest files, where the pairing reads it.
    ORP.refuse(root, "sess-missed", code="platform_unrecognised", workflow="ingest",
               step="review-adversary", run="", agent_type="vsdd-factory:adversary")
    rep = SO.origin_report(root, events_dir=events, session_id="sess-missed")
    lines = SO.lines(rep, reader="sess-missed")
    assert ". Run instead: " in lines[1]
    assert "This session's launch was not read (script 1, write 1)," \
        " so its steps could not be judged; the launch was not at fault." in lines[1]
    # The pairing follows the refusal's own session (WR-origin-report-1,
    # case C): seen from a new session with no unread launch of its own,
    # the refusal of the session that had one is still told, and the
    # sentence names the session it speaks of
    # (WR-origin-report-C2-1).
    stranger = SO.origin_report(root, events_dir=events, session_id="sess-empty")
    assert "The launch of session sess-missed was not read (script 1, write 1)," \
        " so its steps could not be judged; the launch was not at fault." \
        in " ".join(SO.lines(stranger, reader="sess-empty"))
    # Cases A and D of WR-origin-report-1: a newest refusal the person
    # caused — the edited copy's not_shipped, another session's unjudged —
    # keeps the start line alone, whoever holds an unread launch.
    ORP.refuse(root, "sess-missed", code="not_shipped", step="edited-copy")
    rep = SO.origin_report(root, events_dir=events, session_id="sess-missed")
    lines = SO.lines(rep)
    assert "[origin/not_shipped]" in lines[1]
    assert "was not at fault" not in lines[1]
    ORP.refuse(root, "sess-other", code="unjudged", command="vsdd")
    rep = SO.origin_report(root, events_dir=events, session_id="sess-missed")
    lines = SO.lines(rep)
    assert "[origin/unjudged]" in lines[1]
    assert "was not at fault" not in lines[1]
    # And the newest refusal of a session that holds no unread launch is
    # unmarked however many unread launches the other sessions hold: the
    # pairing reads the refusal's own session, never the first in the log.
    ORP.refuse(root, "sess-quiet", code="platform_unrecognised", workflow="ingest",
               step="review-adversary", run="", agent_type="vsdd-factory:adversary")
    rep = SO.origin_report(root, events_dir=events, session_id="sess-quiet")
    lines = SO.lines(rep)
    assert "[origin/platform_unrecognised]" in lines[1]
    assert "was not at fault" not in lines[1]

    # ORCH-246: a refusal no session wrote — the dispatcher's own door
    # writes it under the session the provider names — is counted like any
    # other and is never paired with a launch. Beside one session's refusal
    # it rides in the same counts; the session's newest line keeps its
    # sentence, the terminal's newest keeps none, whatever the log holds.
    from vsdd.events import TERMINAL_SESSION, EventLog

    fresh_root, fresh_events = _project(tmp_path, "terminal")
    EventLog(fresh_events, TERMINAL_SESSION).log(
        "origin.refused", "warn", check="run", code="unjudged", run="r-2",
        agent_type="", command="checkpoint story --run r-2",
    )
    ORP.refuse(fresh_root, "sess-paired", code="platform_unrecognised", workflow="ingest",
               step="review-adversary", run="", agent_type="vsdd-factory:adversary")
    ORP.unread(fresh_root, "sess-paired", reason="script")
    rep = SO.origin_report(fresh_root, events_dir=fresh_events, session_id="")
    assert rep["refused"] == 2, rep
    assert rep["newest"]["session_id"] == "sess-paired", rep["newest"]
    assert rep["newest"]["unread"] == "script 1", rep["newest"]
    joined = " ".join(SO.lines(rep, reader=""))
    assert "The launch of session sess-paired was not read (script 1)," in joined
    ORP.unread(fresh_root, TERMINAL_SESSION, reason="script")
    EventLog(fresh_events, TERMINAL_SESSION).log(
        "origin.refused", "warn", check="run", code="platform_unrecognised", run="r-3",
        agent_type="", command="checkpoint story --run r-3",
    )
    rep = SO.origin_report(fresh_root, events_dir=fresh_events, session_id="")
    assert rep["refused"] == 3 and rep["newest"]["session_id"] == TERMINAL_SESSION, rep
    assert rep["newest"]["unread"] == "", rep["newest"]
    assert "was not at fault" not in " ".join(SO.lines(rep, reader=""))

    # A report's lines are the report's own (widen-origin-report-r2-C1-2):
    # two reports built in turn keep their own wording when read back with
    # their own reader — the wording is a function of the report and the
    # reader, never of which report was built last. The slot is the status
    # verbs': collect resets it, checks sets it, and no report builds a
    # reader as a side effect.
    own_root, own_events = _project(tmp_path, "lines-own")
    ORP.unread(own_root, "sess-owner", reason="script")
    ORP.refuse(own_root, "sess-owner", code="platform_unrecognised", workflow="ingest",
               step="review-adversary", run="", agent_type="vsdd-factory:adversary")
    held_slot = SO._READER["session"]
    try:
        SO._READER["session"] = "sess-owner"  # what collect resets and checks sets
        own = SO.origin_report(own_root, events_dir=own_events, session_id="sess-owner")
        other = SO.origin_report(own_root, events_dir=own_events, session_id="sess-stranger")
        assert other["launches"]["recorded"] == 0, other["launches"]
        assert "This session's launch was not read (script 1)," \
            " so its steps could not be judged; the launch was not at fault." \
            in " ".join(SO.lines(own))
        assert "The launch of session sess-owner was not read (script 1)," \
            in " ".join(SO.lines(own, reader="sess-stranger"))
    finally:
        SO._READER["session"] = held_slot

    # Line 7: the record could not be read.
    ORP.began(root, "sess-bad")
    with LN.path(root, "sess-bad").open("a", encoding="utf-8") as handle:
        handle.write("{not json}\n")
    broken = SO.launches(root, "sess-bad")
    assert broken["state"] == "unreadable"
    assert SO.lines({"events": "read", "launches": broken}) == [
        "Launches this session: the record could not be read (malformed)"
    ]


# ------------------------------------------------------------------ repeats ---


@pytest.mark.origin_refused
def test_repeats(tmp_path):
    """By hand from O-REPORT: one problem a code at :data:`SO.REPEATS`, the
    older files out of the count, malformed lines in no count."""
    counter = [0]

    def problem_count(refusals: dict, second_day: int = 0, third_day: bool = False) -> int:
        counter[0] += 1
        fresh, fresh_events = _project(tmp_path, f"case-{counter[0]}")
        for code, (count, fields) in refusals.items():
            for _ in range(count):
                ORP.refuse(fresh, SESSION, code=code, **fields)
        if second_day:
            ORP.shift_today_to(fresh, "2026-11-30")
            for _ in range(second_day):
                ORP.refuse(fresh, SESSION, command="vsdd")
        if third_day:
            # The refused lines move to the third-newest day; two newer, empty
            # days stand beside it.
            ORP.shift_today_to(fresh, "2026-11-29")
            ORP.file_under(fresh, "2026-11-30").write_text("", encoding="utf-8")
            ORP.file_under(fresh, "today").write_text("", encoding="utf-8")
        rep = SO.origin_report(fresh, events_dir=fresh_events, session_id="")
        return len(SO.problems(fresh, {"origin": rep}))

    assert problem_count({}) == 0
    assert problem_count({"unjudged": (2, {"command": "vsdd"})}) == 0
    assert problem_count({"unjudged": (3, {"command": "vsdd"})}) == 1
    assert problem_count({
        "unjudged": (2, {"command": "vsdd"}),
        "not_shipped": (2, {"step": "one"}),
    }) == 0
    assert problem_count({
        "unjudged": (3, {"command": "vsdd"}),
        "not_shipped": (1, {"step": "one"}),
    }) == 1
    # Two in the newest file, one in the second: the days count together.
    assert problem_count({"unjudged": (2, {"command": "vsdd"})}, second_day=1) == 1
    # Three in the third-newest file: out of the two-newest count entirely.
    assert problem_count({"unjudged": (3, {"command": "vsdd"})}, third_day=True) == 0

    # Malformed lines make no problem; three of each of two codes make two.
    fresh, events2 = _project(tmp_path, "case-good-malformed")
    # Two good and one malformed of one code: the malformed line is counted
    # and said, and no problem rides on it (the plan's own case).
    for _ in range(2):
        ORP.refuse(fresh, SESSION, code="unjudged", command="vsdd")
    ORP.file_under(fresh, "today").open("a", encoding="utf-8").write(
        json.dumps({"type": "origin.refused", "ts": "nope", "code": "unjudged"}) + "\n"
    )
    rep = SO.origin_report(fresh, events_dir=events2, session_id="")
    assert rep["malformed"] == 1
    assert SO.problems(fresh, {"origin": rep}) == []

    # Three of each of two codes make two problems.
    fresh, events2 = _project(tmp_path, "case-two-codes")
    for _ in range(3):
        ORP.refuse(fresh, SESSION, code="unjudged", command="vsdd")
        ORP.refuse(fresh, SESSION, code="not_shipped", step="one")
    rep = SO.origin_report(fresh, events_dir=events2, session_id="")
    found = SO.problems(fresh, {"origin": rep})
    assert len(found) == 2
    # Equal counts order alphabetically by code.
    assert found[0]["text"].startswith("3 calls were refused as origin/not_shipped since ")
    assert found[1]["text"].startswith("3 calls were refused as origin/unjudged since ")
    # The line a person reads is one line, and the fix is the code's do.
    assert "\n" not in found[0]["fix"]
    assert "start" in found[0]["fix"].lower()

    # Three refusals of one code, all from a session that holds an unread
    # launch: the fix is the launch's own words, not the code's two causes
    # (WR-origin-report-1, case B); one refusal of the code from a session
    # that holds none keeps the do.
    fresh, events3 = _project(tmp_path, "case-paired")
    for _ in range(3):
        ORP.refuse(fresh, SESSION, code="platform_unrecognised", workflow="ingest",
                   step="review-adversary", run="")
    ORP.unread(fresh, SESSION, reason="script")
    rep = SO.origin_report(fresh, events_dir=events3, session_id="")
    found = SO.problems(fresh, {"origin": rep, "_events_dir": events3})
    assert len(found) == 1, found
    assert "The launch of session sess-origin-lines was not read (script 1)" in found[0]["fix"]
    assert "the launch was not at fault" in found[0]["fix"]
    assert "Take the switch away" not in found[0]["fix"]
    ORP.refuse(fresh, "sess-quiet", code="platform_unrecognised", workflow="ingest",
               step="review-adversary", run="")
    rep = SO.origin_report(fresh, events_dir=events3, session_id="")
    found = SO.problems(fresh, {"origin": rep, "_events_dir": events3})
    assert len(found) == 1, found
    assert "Take the switch away" in found[0]["fix"]
    assert "the launch was not at fault" not in found[0]["fix"]

    # Two sessions hold the code between them, each with an unread launch:
    # the fix says the sessions it sums (WR-origin-report-C2-1).
    fresh, events4 = _project(tmp_path, "case-two-sessions")
    for _ in range(2):
        ORP.refuse(fresh, SESSION, code="platform_unrecognised", workflow="ingest",
                   step="review-adversary", run="")
        ORP.refuse(fresh, "sess-other-u", code="platform_unrecognised", workflow="ingest",
                   step="review-adversary", run="")
    ORP.unread(fresh, SESSION, reason="script")
    ORP.unread(fresh, "sess-other-u", reason="run")
    rep = SO.origin_report(fresh, events_dir=events4, session_id="")
    found = SO.problems(fresh, {"origin": rep, "_events_dir": events4})
    assert len(found) == 1, found
    assert "The launches of 2 sessions were not read (run 1, script 1)" in found[0]["fix"], \
        found[0]["fix"]
    assert "the launches were not at fault" in found[0]["fix"]

    # One project per code (WR-origin-report-1, the pairing's gate): three
    # refusals of each code the pairing does not soften, from a session that
    # holds an unread launch, keep the code's own do — the gate reads the
    # code and the reasons together, as the newest row's mark does, and not
    # the mere holding of a reason.
    for paired_code, fields in (
        ("not_shipped", {"step": "edited-copy"}),
        ("unjudged", {"command": "vsdd"}),
        ("launch_not_seen", {"command": "vsdd"}),
    ):
        fresh, events_code = _project(tmp_path, f"case-gate-{paired_code}")
        ORP.unread(fresh, SESSION, reason="script")
        for _ in range(3):
            ORP.refuse(fresh, SESSION, code=paired_code, **fields)
        rep = SO.origin_report(fresh, events_dir=events_code, session_id="")
        found = SO.problems(fresh, {"origin": rep, "_events_dir": events_code})
        assert len(found) == 1, (paired_code, found)
        assert found[0]["fix"] == SO._ellipsize(one_line(do_of(paired_code, workflow="story"))), \
            (paired_code, found[0]["fix"])
        assert "was not at fault" not in found[0]["fix"], (paired_code, found[0])

    # A refusal no session wrote is never paired (ORCH-246, the pairing's
    # own guard): three refusals the dispatcher logged under the provider's
    # constant keep the code's do, though an unread launch stands under the
    # same constant — the terminal has no launch record
    # (widen-origin-report-r2-C1-1).
    from vsdd.events import TERMINAL_SESSION

    fresh, events_terminal = _project(tmp_path, "case-terminal-guard")
    ORP.unread(fresh, TERMINAL_SESSION, reason="script")
    for _ in range(3):
        ORP.refuse(fresh, TERMINAL_SESSION, code="platform_unrecognised", workflow="ingest",
                   step="review-adversary", run="", agent_type="")
    rep = SO.origin_report(fresh, events_dir=events_terminal, session_id="")
    found = SO.problems(fresh, {"origin": rep, "_events_dir": events_terminal})
    assert len(found) == 1, found
    assert "Take the switch away" in found[0]["fix"], found[0]
    assert "was not at fault" not in found[0]["fix"], found[0]

    # The pairing reader is measured too (WR-origin-report-C1-4, part 2):
    # one session whose only unread event is a write with no ``failed``
    # field — a fault of the launch line, the careful reading — beside three
    # platform_unrecognised refusals of that session. Every refusal of the
    # code belongs to a session the pairing holds, so the fix is the
    # launch's own words and never the code's two causes; the pairing
    # skipping the no-field event leaves the code's do and the test reads
    # it.
    fresh, events_nofield = _project(tmp_path, "case-nofield-pair")
    for _ in range(3):
        ORP.refuse(fresh, SESSION, code="platform_unrecognised", workflow="ingest",
                   step="review-adversary", run="")
    ORP.unread(fresh, SESSION, reason="write")
    rep = SO.origin_report(fresh, events_dir=events_nofield, session_id="")
    found = SO.problems(fresh, {"origin": rep, "_events_dir": events_nofield})
    assert len(found) == 1, found
    assert "The launch of session sess-origin-lines was not read (write 1)" \
        in found[0]["fix"], found[0]["fix"]
    assert "Take the switch away" not in found[0]["fix"], found[0]["fix"]


# ----------------------------------------------------------- launch_examples ---


def test_launch_examples(tmp_path):
    """D4, by hand: recorded against judged, the run's first line deciding."""
    root, _ = _project(tmp_path)

    def counts(session: str) -> tuple:
        row = SO.launches(root, session)
        return row["recorded"], row["judged_shipped"]

    assert counts("sess-none") == (0, 0)

    ORP.launch(root, "sess-named")
    assert counts("sess-named") == (1, 1)

    ORP.launch(root, "sess-resume")
    ORP.launch(root, "sess-resume", resume=True, keys=["name", "resumeFromRunId", "scriptPath"])
    assert counts("sess-resume") == (2, 2)

    ORP.launch(root, "sess-file", workflow="spike", name="vsdd-factory:spike",
               keys=["args", "name", "scriptPath"])
    assert counts("sess-file") == (1, 0)

    ORP.launch(root, "sess-blind", workflow="", keys=["scriptPath"])
    assert counts("sess-blind") == (1, 0)

    ORP.launch(root, "sess-inline", workflow="", name="", keys=["resumeFromRunId"])
    assert counts("sess-inline") == (1, 0)

    ORP.launch(root, "sess-two")
    ORP.launch(root, "sess-two", workflow="", resume=True, keys=["resumeFromRunId"])
    assert counts("sess-two") == (2, 1)

    ORP.launch_unread(root, "sess-shapes")
    ORP.began(root, "sess-shapes")
    assert counts("sess-shapes") == (0, 0)
    row = SO.launches(root, "sess-shapes")
    assert row["unread"] == 1 and row["unread_reasons"] == {"script": 1}


# ------------------------------------------------------- no_state and wording ---


@pytest.mark.origin_refused
def test_no_state(tmp_path):
    """A state is never a code: no state name of the verdict stands in a
    line, a key or a problem."""
    root, events = _project(tmp_path)
    states = [state for state in OR.STATES if state not in ALL_CODES]
    assert states, "the verdict's states are reachable"
    for number, state in enumerate(states):
        session = f"sess-state-{number}"
        for _ in range(4):
            ORP.refuse(root, session, code="unjudged", state=state, command="vsdd")
        rep = SO.origin_report(root, events_dir=events, session_id=session)
        blob = json.dumps({"lines": SO.lines(rep), "rep": rep}) + json.dumps(
            SO.problems(root, {"origin": rep})
        )
        assert state not in blob, (state, blob)


def test_wording(tmp_path):
    """No line holds ``shipped`` without ``judged `` before it."""
    root, _ = _project(tmp_path)
    ORP.launch(root, "sess-word")
    rep = {"events": "read", "launches": SO.launches(root, "sess-word")}
    lines = SO.lines(rep)
    assert lines and "judged shipped" in lines[0]
    for row in lines:
        assert "judged shipped" in row or "shipped" not in row


# ------------------------------------------------- grammar, bound, unreadable ---


@pytest.mark.origin_refused
def test_grammar(tmp_path):
    """5.1: a refused input first read in its good form; the bad forms are
    malformed, the field empty, the line cut. Each field's grammar is read
    on the newest row too, and a ``run`` that is no string at all."""
    root, events = _project(tmp_path)
    events.mkdir(parents=True, exist_ok=True)
    daily = ORP.file_under(root, "today")
    long_what = "word " * 1200
    good = {"type": "origin.refused", "ts": "2026-12-01T09:00:00Z", "check": "run",
            "code": "unjudged", "command": "gate red --run r-1"}
    rows = [
        {**good, "ts": "yesterday noon"},
        {**good, "check": "jump"},
        {**good, "code": "several_ties"},
        {**good, "run": "../x", "workflow": "../x", "agent_type": "b@d"},
        {**good, "workflow": "story"},
        {**good, "command": "café " + "word" * 40 + "\n" + long_what},
    ]
    with daily.open("a", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row) + "\n")
    rep = SO.origin_report(root, events_dir=events, session_id="")
    assert rep["refused"] == 3
    assert rep["malformed"] == 3
    newest = rep["newest"]
    assert newest["run"] == "" and newest["agent_type"] == ""
    assert len(newest["what"]) <= 120 and "\n" not in newest["what"]
    assert "é" in newest["what"]

    # The newest row itself carries each bad field (the café row above is
    # not the newest): run, workflow and agent_type each read raw would
    # reach the lines. And `run` given as a list is emptied, never shown.
    for number, changes in enumerate((
        {"run": "../x"},
        {"workflow": "../x"},
        {"agent_type": "b@d"},
        {"run": ["a", "list"]},
    )):
        daily.open("a", encoding="utf-8").write(
            json.dumps({**good, "ts": f"2026-12-01T09:0{number + 1}:00Z", **changes}) + "\n"
        )
        rep = SO.origin_report(root, events_dir=events, session_id="")
        newest = rep["newest"]
        assert newest["run"] == "", (changes, newest)
        assert newest["workflow"] == "", (changes, newest)
        assert newest["agent_type"] == "", (changes, newest)
        assert rep["codes"][0]["workflow"] == "", (changes, rep["codes"])


@pytest.mark.origin_refused
def test_bound(tmp_path):
    """Every code, four lines each, the longest fields and a command of
    wide characters: the whole key stays under :data:`SO.ORIGIN_BYTES`
    measured in UTF-8 bytes, and ``codes_more`` counts what was cut."""
    root, events = _project(tmp_path)
    events.mkdir(parents=True, exist_ok=True)
    daily = ORP.file_under(root, "today")
    long_command = "命令ワード " * 200
    for code in ALL_CODES:
        for number in range(4):
            daily.open("a", encoding="utf-8").write(
                json.dumps({
                    "type": "origin.refused",
                    "ts": f"2026-12-01T09:00:{number:02d}.000Z",
                    "check": "run",
                    "code": code,
                    "run": "r-" + "x" * 60,
                    "workflow": "w" * 32,
                    "agent_type": "a" * 64,
                    "command": long_command,
                }) + "\n"
            )
    rep = SO.origin_report(root, events_dir=events, session_id="")
    size = len(json.dumps(rep, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    assert size <= SO.ORIGIN_BYTES, size
    # Whatever the bound dropped stands counted beside what stayed.
    assert rep["codes_more"] >= len(ALL_CODES) - 6
    assert rep["codes_more"] + len(rep["codes"]) == len(ALL_CODES)
    assert len(rep["codes"]) <= 6
    # The bytes hold while the session's launches row rides in the key too.
    rep = SO.origin_report(root, events_dir=events, session_id="sess-bound")
    size = len(json.dumps(rep, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    assert size <= SO.ORIGIN_BYTES, size


def test_unreadable(tmp_path):
    """No events directory; ``events_dir`` None; a torn line; an unreadable
    daily file; ``events_dir`` a file; the launch record with a foreign
    line; a session id ``../x``."""
    root, events = _project(tmp_path)
    # No events directory yet: read, zeros.
    rep = SO.origin_report(root, events_dir=events, session_id="")
    assert rep == {
        "events": "read", "refused": 0, "malformed": 0, "codes": [], "codes_more": 0,
        "newest": None, "unread": 0, "unread_reasons": {}, "launches": None,
    }
    # ``events_dir`` None: unreadable, never "no call was refused".
    rep = SO.origin_report(root, events_dir=None, session_id="")
    assert rep["events"] == "unreadable"
    assert SO.lines(rep) == ["Refused calls: the event log could not be read"]
    # An empty file and a torn line: read, zeros.
    events.mkdir(parents=True, exist_ok=True)
    daily = ORP.file_under(root, "today")
    daily.write_text("", encoding="utf-8")
    rep = SO.origin_report(root, events_dir=events, session_id="")
    assert rep["refused"] == 0 and rep["events"] == "read"
    with daily.open("a", encoding="utf-8") as handle:
        handle.write('{"type": "origin.refused", "ts": "2026-12-01T09:00:00.000Z", '
                     '"check": "run", "code": "unj')
    rep = SO.origin_report(root, events_dir=events, session_id="")
    assert rep["events"] == "read" and rep["refused"] == 0
    # A daily file that cannot be read: unreadable, never the zeros of a
    # quiet log (skipped as root, which reads regardless of the bits).
    import os

    daily.write_text("x", encoding="utf-8")
    daily.chmod(0o000)
    try:
        rep = SO.origin_report(root, events_dir=events, session_id="")
    finally:
        daily.chmod(0o644)
    if os.getuid() != 0:
        assert rep["events"] == "unreadable", rep
        assert "no call was refused" not in " ".join(SO.lines(rep))
    # ``events_dir`` a file: unreadable, never "no call was refused".
    as_file = Path(tmp_path) / "events-file"
    as_file.write_text("x", encoding="utf-8")
    rep = SO.origin_report(root, events_dir=as_file, session_id="")
    assert rep["events"] == "unreadable"
    assert "no call was refused" not in " ".join(SO.lines(rep))
    # A session id that is no safe segment; a record with a foreign line.
    broken = SO.launches(root, "../x")
    assert broken["state"] == "unreadable" and broken["reason"] == "unsafe_id"
    record = LN.path(root, "sess-foreign")
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text(
        json.dumps({"v": 1, "ts": "2026-12-01T09:14:03.118Z", "began": "clear"})
        + "\n{\"foreign\": true}\n",
        encoding="utf-8",
    )
    assert SO.launches(root, "sess-foreign") == {
        "state": "unreadable", "recorded": 0, "judged_shipped": 0,
        "unread": 0, "unread_reasons": {}, "reason": "malformed",
    }


# --------------------------------------------------------------------- fit ---


def test_fit():
    """RS P7's loop through ``SR.fit``: the sections' counted lists shorten
    before the core's three, longest first; a list without a counter, a
    truthy counter and a dict are untouched."""
    def lister(count: int, size: int = 100) -> list:
        return ["x" * size for _ in range(count)]

    obj = {
        "schema": 1,
        "updated": "2026-12-01T00:00:00Z",
        "stories": lister(10, 300),
        "stories_more": 0,
        "problems": lister(10, 300),
        "problems_more": 0,
        "decisions": lister(10, 300),
        "decisions_more": 0,
        "claims": lister(20, 160),
        "claims_more": 0,
        "origin": {"codes": lister(12, 200), "codes_more": 0, "newest": None},
        "sync": {"aside": lister(12, 100), "aside_more": 0},
        "plain": {"no_counter": lister(10, 40)},
        "odd": {"truthy": lister(5, 40), "truthy_more": True},
    }
    SR.fit(obj)

    def compact(value) -> int:
        return len(json.dumps(value, separators=(",", ":"), ensure_ascii=False))

    assert compact(obj) <= SR.OBJECT_BYTES
    # No story, problem or decision left while a section list held an entry.
    if obj["stories"]:
        assert not obj["origin"]["codes"] and not obj["sync"]["aside"]
    # Longest first: ``codes`` (the longest entry) drained before ``claims``
    # and before ``aside``.
    if obj["sync"]["aside"]:
        assert not obj["origin"]["codes"]
    # A top-level counted list is a holder too (RS P7; team-claims'
    # ``work_claims``): drained with the sections, before the core's three,
    # so core entries in hand oblige an empty claims.
    if obj["stories"] or obj["problems"] or obj["decisions"]:
        assert not obj["claims"]
    if obj["sync"]["aside"]:
        assert not obj["claims"]
    # Each counter rose by what left; the untouched shapes are whole.
    assert obj["origin"]["codes_more"] + len(obj["origin"]["codes"]) == 12
    assert obj["sync"]["aside_more"] + len(obj["sync"]["aside"]) == 12
    assert obj["claims_more"] + len(obj["claims"]) == 20
    assert obj["plain"]["no_counter"], "a list without a counter must survive"
    assert len(obj["odd"]["truthy"]) == 5, "a truthy counter's list is never read"

    whole = {"schema": 1, "stories": ["a", "b"], "stories_more": 0,
             "origin": {"codes": ["a"], "codes_more": 0}}
    before = json.dumps(whole, sort_keys=True)
    SR.fit(whole)
    assert json.dumps(whole, sort_keys=True) == before


# ------------------------------------------------------------- remedy_is_ox ---


@pytest.mark.origin_refused
def test_remedy_is_ox(tmp_path):
    """``newest.start`` is ``OX.start_line(workflow)``; ``fix`` is
    ``OX.do_of(...)``, cut; ``OC``'s ``HEAD`` is ``OX.LEAD_CHARS``."""
    root, events = _project(tmp_path)
    for _ in range(3):
        ORP.refuse(root, SESSION, code="not_shipped", workflow="story", command="vsdd")
    rep = SO.origin_report(root, events_dir=events, session_id="")
    assert rep["newest"]["start"] == start_line("story")
    problems = SO.problems(root, {"origin": rep})
    assert problems, "three refusals make one problem"
    expected = do_of("not_shipped", workflow="story")
    assert problems[0]["fix"] == SO._ellipsize(expected)
    assert len(problems[0]["fix"]) <= SO.FIX_CHARS
    # RS P2's tie of ``do_of`` to ``parts``, for a verdict of each state
    # (``shipped`` is no refusal; for ``not_shipped`` one whose keys hold
    # ``scriptPath``; for ``unjudged``, no verdict): ``parts(...)[1]``
    # begins with ``do_of`` of the code that verdict is told as.
    for state in [state for state in OR.STATES if state != "shipped"]:
        verdict = {"state": state, "keys": ["scriptPath"]} if state == "not_shipped" else (
            {"state": state, "keys": ["scriptPath"]} if state == "no_saved_copy" else
            {"state": state}
        )
        code = code_of(verdict)
        filled = do_of(code, workflow="story")
        _why, instead = parts(verdict, workflow="story")
        assert instead.startswith(filled), (state, code)
    filled = do_of("unjudged", workflow="story")
    _why, instead = parts({}, workflow="story")
    assert instead.startswith(filled)
    # RS P4's tie: OC's HEAD is OX.LEAD_CHARS, read from the tree, and the
    # test fails when the checks module does not stand (WR-origin-report-4).
    assert _oc_head() == LEAD_CHARS


def _oc_head() -> int:
    """OC's own ``HEAD``, read from the tree. No module, no tie."""
    text = (NEXT / "tests" / "workflows" / "origin_report_checks.mjs").read_text(
        encoding="utf-8"
    )
    for line in text.splitlines():
        if line.startswith("export const HEAD = "):
            return int(line.split("=", 1)[1].strip())
    raise AssertionError("origin_report_checks.mjs has no HEAD")


# --------------------------------------------------------------- event_seam ---


@pytest.mark.origin_refused
def test_event_seam(tmp_path, monkeypatch):
    """Through the real dispatcher: a run command refused with no verdict
    writes one event, and the report reads it. A call with no marker at all
    is refused too, and its event stands under the session the provider
    names (ORCH-246), read from the tree, never typed."""
    from _repo import make_project
    from vsdd.cli import dispatch

    root = make_project(tmp_path)
    events_dir = ORP.events_dir_for(root)
    monkeypatch.setenv("VSDD_EVENTS_DIR", str(events_dir))
    monkeypatch.setenv("HOME", str(tmp_path))

    def refused_json() -> int:
        import io

        out, err = io.StringIO(), io.StringIO()
        code = dispatch.main(
            ["-C", str(root), "checkpoint", "story", "--run", "r-0", "--json"],
            stdout=out,
            stderr=err,
            stdin_tty=True,
            environ={
                "HOME": str(tmp_path),
                "VSDD_EVENTS_DIR": str(events_dir),
                "VSDD_CALLER": caller_key,
            },
        )
        return code

    # No marker: refused, and the one event stands under the provider's own
    # session; the report reads it, and pairs it with no launch.
    from vsdd.events import TERMINAL_SESSION

    caller_key = ""
    assert refused_json() == 2
    assert events_dir.is_dir(), "the refusal wrote no event"
    logged = [
        json.loads(row)
        for path in sorted(events_dir.glob("*.jsonl"))
        for row in path.read_text(encoding="utf-8").splitlines()
        if row.strip()
    ]
    assert len(logged) == 1, logged
    assert logged[0]["type"] == "origin.refused"
    assert logged[0]["session_id"] == TERMINAL_SESSION, logged[0]
    assert logged[0]["check"] == "run" and logged[0]["code"] == "unjudged"
    rep = SO.origin_report(root, events_dir=events_dir, session_id=TERMINAL_SESSION)
    assert rep["events"] == "read"
    assert rep["refused"] == 1
    assert rep["codes"][0]["code"] == "unjudged"
    assert rep["newest"]["check"] == "run"
    assert rep["newest"]["session_id"] == TERMINAL_SESSION, rep["newest"]
    assert rep["newest"]["unread"] == "", rep["newest"]
    # A marker that carries no verdict — the Bash tool's step call — is
    # refused as unjudged, and the event the door wrote is the report's:
    # two refusals now, the terminal's beside the session's.
    from caller_markers import write as cm_write

    caller_key = cm_write(root, session_id="sess-seam", origin=None)
    monkeypatch.setenv("VSDD_CALLER", caller_key)
    assert refused_json() == 2
    rep = SO.origin_report(root, events_dir=events_dir, session_id="sess-seam")
    assert rep["events"] == "read"
    assert rep["refused"] == 2, rep
    assert rep["codes"][0]["code"] == "unjudged" and rep["codes"][0]["count"] == 2
    assert rep["newest"]["check"] == "run"
    assert rep["newest"]["session_id"] == "sess-seam", rep["newest"]


# -------------------------------------------------------------- foreign P2 ---


def test_start_line_has_no_space_before_the_comma():
    """The start line of the workflow alone reads whole: no `` ,`` from a
    subject the event never logs (D3). WR-origin-report-13 was repaired
    below the unit (ORCH-246); the test stays, a plain guard of the line."""
    for workflow in ("story", "plan", "ingest", "spec", "verify"):
        line = start_line(workflow)
        assert " ," not in line, (workflow, line)
