"""The close-out round co-final-product-413, its own tests: the packet's
line for the tests part of the ingest's baseline measured `exit` by a
failing status (ORCH-1025, the rider of U/.orch/leftovers; the ingest gate's
verdict does not move). The round's product hunk stands in
``vsdd/state/surveys/row_ingest_packet.py``; the landed C1-1 test it turns is
``test_fix_baseline_exit.py::test_packet_tests_part_gets_its_own_exit_line``
(named old then new there), which plays the positive status through the real
close. Here: the death by signal through the real close, the shell's
128-above shape and the packet's words for a record that holds the runner's
negative value -- the shape the fourth round's report read in the code alone
-- and the two cannot-start codes.

Every real world is closed through the real take and the real spec decision,
as ``test_fix_baseline_exit`` closes them; the packet-layer negative record
is read through the row function itself, the stored record's reader taken by
a stand-in.
"""

from __future__ import annotations

import sys

from tests.unit import survey_upkeep_project as sup
from tests.unit._repo import set_keys


def _closed_packet(tmp_path, test_command: str):
    """A project taken through the real ingest close with `commands.test`
    the command given and `commands.test_report` naming a report the command
    never writes: the take's tests part, and the decision packet's text."""
    from tests.unit.survey_plan_project import step_record
    from vsdd.gates.baseline import create, take_job
    from vsdd.state.runs import run_open
    from vsdd.state.surveys import ingest as ingest_frame
    from vsdd.state.surveys.packet import open_unit_decision

    root = sup.make(tmp_path)
    record = run_open(root, workflow="ingest", cycle="_standing",
                      session="sess-c413", subject="", request="")
    run_id = str(record["id"])
    step_record(root, run_id, "synthesis", workflow="ingest", status="done",
                summary="the recovered shape")
    step_record(root, run_id, "security", workflow="ingest", status="done",
                data={"findings": []})
    create(root, "ingest", head=sup.sb.head_of(root))
    set_keys(root, "commands", test=test_command,
             test_report="junit:build/never.xml")
    taken = take_job(root, "ingest", sup.sb.head_of(root), wait=180)
    assert taken.get("ok") is True, taken.get("error")
    built = open_unit_decision(
        root, cycle="_standing", kind="spec", unit="",
        detail={"summary": "the recovered baseline is ready to approve"},
        frame=ingest_frame)
    packet = (root / ".factory" / "cycles" / "_standing" / "decisions"
              / f"{built['id']}.md").read_text(encoding="utf-8")
    return taken["parts"]["tests"], packet


def test_packet_tests_part_shell_killed_line_through_the_real_close(tmp_path):
    """The shell's shape of a death by signal, through the real close: the
    suite's command exits 137 -- 128 above SIGKILL's 9, what the lane's shell
    answers a program it did not exec -- and writes no report, so the record
    holds {mode exit, exit 137}. The packet says `- tests: exit` and, in
    words of its own, that the suite was killed by signal 9 at the baseline,
    that every failing case of a story is new until a story's green gate
    measures the part again, and nothing of a report key."""
    said_command = (f"{sys.executable} -c 'print(\"the suite was torn "
                    "down\"); import sys; sys.exit(137)'")
    tests, packet = _closed_packet(tmp_path, said_command)
    assert tests["mode"] == "exit", tests
    assert tests["exit"] == 137, tests
    assert "- tests: exit" in packet, packet
    assert ("- [commands] test was killed by signal 9 at the baseline: every "
            "failing case of a story is new until a story's green gate "
            "measures the part again, once it has kept a readable report of "
            "the suite at that story's base; the command said at the base: "
            "the suite was torn down") in packet, packet
    # the positive-status line and the finding parts' sentence are never
    # written for a record that holds a death by signal
    assert "wrote no readable report" not in packet, packet
    assert "excused, while test exits" not in packet, packet


def test_packet_tests_part_cannot_start_line_through_the_real_close(tmp_path):
    """The cannot-start code, through the real close: the suite's command
    exits 127 with its report key configured -- a report it never writes --
    and the record holds {mode exit, exit 127}. The packet says the command
    did not run at the baseline, cannot start, and that every failing case
    of a story is new until a story's green gate measures the part
    again."""
    cannot_start = f"{sys.executable} -c 'import sys; sys.exit(127)'"
    tests, packet = _closed_packet(tmp_path, cannot_start)
    assert tests["mode"] == "exit", tests
    assert tests["exit"] == 127, tests
    assert "- tests: exit" in packet, packet
    assert ("- [commands] test did not run at the baseline (cannot start, "
            "exit 127): every failing case of a story is new until a story's "
            "green gate measures the part again, once it has kept a readable "
            "report of the suite at that story's base") in packet, packet


def test_packet_tests_part_negative_record_takes_the_killed_line(
        monkeypatch, tmp_path):
    """The runner's shape of a death by signal -- a record that holds a
    negative value, the fourth round's (Y1) -- read at the packet: the
    stored record's reader takes a stand-in whose tests part holds the
    negative status, and the packet's row answers the killed line with the
    signal's number the magnitude carries; the shell's 129 reads as signal 1,
    the boundary value -1 keeps the judge's own words, did not run or killed
    by signal 1, and a record that holds a passing status takes no line."""
    from types import SimpleNamespace

    import vsdd.gates.baseline as BL
    from vsdd.state.runs import run_open
    from vsdd.state.surveys.row_ingest_packet import baseline_parts

    root = sup.make(tmp_path)
    run_open(root, workflow="ingest", cycle="_standing",
             session="sess-c413", subject="", request="")

    def record_with(exit_value: int, reason: str):
        return SimpleNamespace(parts={
            "tests": SimpleNamespace(name="tests", mode="exit",
                                     exit=exit_value, reason=reason),
        })

    killed = ("no readable tests report at build/never.xml: the take was "
              "killed")
    cases = [
        (-9, f"{killed}; the command said: the suite was torn down",
         "- [commands] test was killed by signal 9 at the baseline: every "
         "failing case of a story is new until a story's green gate measures "
         "the part again, once it has kept a readable report of the suite at "
         "that story's base; the command said at the base: the suite was "
         "torn down"),
        (-1, killed,
         "- [commands] test did not run at the baseline, or was killed by "
         "signal 1: every failing case of a story is new until a story's "
         "green gate measures the part again, once it has kept a readable "
         "report of the suite at that story's base"),
        (129, killed,
         "- [commands] test was killed by signal 1 at the baseline: every "
         "failing case of a story is new until a story's green gate measures "
         "the part again, once it has kept a readable report of the suite at "
         "that story's base"),
    ]
    for exit_value, reason, expected in cases:
        stub = record_with(exit_value, reason)
        monkeypatch.setattr(BL, "read", lambda project, name, _s=stub: _s)
        lines = baseline_parts(root, "_standing", {})
        assert "- tests: exit" in lines, lines
        assert expected in lines, lines
    # a record that holds a passing status takes no line of its own
    monkeypatch.setattr(BL, "read",
                        lambda project, name: record_with(0, ""))
    assert baseline_parts(root, "_standing", {}) == ["- tests: exit"]
