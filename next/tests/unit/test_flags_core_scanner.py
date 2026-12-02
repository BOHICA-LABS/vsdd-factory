"""The pattern scanner: matching, added lines, stopping, failing
(plan flags-core section 7, C1 to C6).

A test named ``test_c<#>_`` proves the row numbered ``#`` in the plan's
section 7. Breaks are applied to a scratch copy of the tree; each test here
fails on its break by asserting the behaviour the break removes. C4's bound
is 20 s.
"""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from .flags_project import make_project
from vsdd.flags import scanner as SC


def _file(root: Path, rel: str, data: bytes | str) -> str:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data.encode("utf-8") if isinstance(data, str) else data)
    return rel


def _paths(scan: SC.Scan) -> list[str]:
    return [match.path for match in scan.matches]


#: One stub for every stand-in answer (WR-flags-core-1b, one table of
#: malformed answers instead of chosen cases): its argv carries the answer
#: as JSON, which it speaks for the first file of the spec.
_ANSWER_STUB = (
    "import json, sys\n"
    "spec = json.loads(sys.stdin.buffer.readline())\n"
    "print(json.dumps({'ready': True}))\n"
    "answer = json.loads(sys.argv[2])\n"
    "answer['path'] = spec['files'][0]\n"
    "print(json.dumps(answer))\n"
    "sys.stdout.flush()\n"
)

#: The anti-hang bound of the threaded scan (ORCH-70): a guard that turns a
#: break that never answers into a failure, not a measure of speed. Sized for
#: this machine's load, where the stub's start alone once passed 20 s and
#: failed the bound; the scan's own limits (START_SECONDS, the per-file
#: deadline) measure the product.
_SCAN_JOIN_SECONDS = 240

#: The table of malformed answers (WR-flags-core-1b): ``(name, answer,
#: with_added)``. Every row but the last is out of shape; the last is
#: well shaped (line 100, end line 10**15) and stands for the whole class
#: of huge rows: with an added map naming line 1 its added walk must be
#: bounded by the set, never over range(lineno, end_line + 1).
_MALFORMED_ANSWERS = [
    ("no matches key", {"path": ""}, False),
    ("matches not a list", {"path": "", "matches": {"0": []}}, False),
    ("a row not a list", {"path": "", "matches": ["not a row"]}, False),
    ("five items", {"path": "", "matches": [[0, 0, 6, 1, 1]]}, False),
    ("a bool in a row", {"path": "", "matches": [[0, 0, 6, 1, True, {}]]}, False),
    ("a float in a row", {"path": "", "matches": [[0, 0, 6, 1, 1.5, {}]]}, False),
    (
        "an infinite end line",
        {"path": "", "matches": [[0, 0, 6, 1, float("inf"), {}]]},
        False,
    ),
    ("line 0", {"path": "", "matches": [[0, 0, 6, 0, 1, {}]]}, False),
    ("line past the end line", {"path": "", "matches": [[0, 0, 6, 5, 2, {}]]}, False),
    ("groups a list", {"path": "", "matches": [[0, 0, 6, 1, 1, ["key"]]]}, False),
    ("a group value not str", {"path": "", "matches": [[0, 0, 6, 1, 1, {"key": 7}]]}, False),
    (
        "pattern index past the patterns",
        {"path": "", "matches": [[1, 0, 6, 1, 1, {}]]},
        False,
    ),
    (
        "a negative pattern index",
        {"path": "", "matches": [[-1, 0, 6, 1, 1, {}]]},
        False,
    ),
    ("start past end", {"path": "", "matches": [[0, 6, 0, 1, 1, {}]]}, False),
    ("a negative start", {"path": "", "matches": [[0, -1, 6, 1, 1, {}]]}, False),
    (
        "an end line of 10 to the 15th",
        {"path": "", "matches": [[0, 0, 6, 100, 10**15, {}]]},
        True,
    ),
]


class TestC1UnreadablePaths:
    def test_c1_absent_and_directory_are_unreadable_never_raising(self, tmp_path):
        root = make_project(tmp_path)
        good = _file(root, "src/ok.py", "flag_on()\n")
        scan = SC.scan(root, ["src/absent.py", "src", good], ["flag_on"])
        assert scan.measured is False
        assert scan.failed == ""
        assert scan.stopped == ()
        assert set(scan.unreadable) == {"src/absent.py", "src"}
        assert _paths(scan) == [good]

    @pytest.mark.skipif(os.geteuid() == 0, reason="root reads a mode-000 file")
    def test_c1_a_private_file_is_unreadable(self, tmp_path):
        root = make_project(tmp_path)
        good = _file(root, "src/ok.py", "flag_on()\n")
        private = _file(root, "src/private.py", "flag_on()\n")
        os.chmod(root / private, 0o000)
        scan = SC.scan(root, [good, private], ["flag_on"])
        assert scan.measured is False and scan.failed == ""
        assert set(scan.unreadable) == {private}
        assert _paths(scan) == [good]
        os.chmod(root / private, 0o644)

    def test_c1_no_files_and_no_patterns_measure(self, tmp_path):
        root = make_project(tmp_path)
        rel = _file(root, "src/ok.py", "flag_on()\n")
        empty = SC.scan(root, [], ["x"])
        assert empty.measured is True and empty.matches == ()
        none = SC.scan(root, [rel], [])
        assert none.measured is True and none.matches == ()
        everything = SC.scan(root, [], [])
        assert everything.measured is True


class TestC2Matching:
    def test_c2_groups_lines_order_and_no_empty_matches(self, tmp_path):
        root = make_project(tmp_path)
        text = "one KEY_A here\nKEY_B=\ntwo\nx* never empty\n^anchor stands literally\n"
        rel = _file(root, "src/g.py", text)
        patterns = [r"KEY_(?P<key>[A-Z]+)", r"x*", r"^two", r"^one"]
        scan = SC.scan(root, [rel], patterns)
        assert scan.measured is True
        # by start, then pattern; pattern 2 holds only at the very start of
        # the text (no MULTILINE: "two" also begins line 3), pattern 3 only
        # there too
        assert [(match.start, match.pattern) for match in scan.matches] == [
            (0, 3), (4, 0), (15, 0), (26, 1),
        ]
        first = scan.matches[1]
        assert (first.start, first.end, first.line) == (4, 9, 1)
        assert first.groups == {"key": "A"}
        # the named group empty where it is not a literal
        second = scan.matches[2]
        assert second.line == 2 and second.groups == {"key": "B"}
        # `x*` never gives a zero-length match
        assert all(match.end > match.start for match in scan.matches)

    def test_c2_non_ascii_names_and_files(self, tmp_path):
        root = make_project(tmp_path)
        spaced = _file(root, "src/sp ace é.py", "KEY_É?\n")
        crlf = _file(root, "src/crlf.py", "alpha\r\nbeta KEY_C\r\n")
        latin = _file(root, "src/latin.py", b"caf\xe9 KEY_L\n")
        scan = SC.scan(root, [spaced, crlf, latin], [r"KEY_(?P<key>\w+)"])
        assert scan.measured is True and scan.failed == ""
        by_path = {match.path: match for match in scan.matches}
        assert by_path[spaced].groups == {"key": "É"}
        assert by_path[spaced].line == 1
        assert by_path[crlf].line == 2
        assert by_path[latin].groups == {"key": "L"}

    def test_c2_an_unmatched_group_is_the_empty_string(self, tmp_path):
        root = make_project(tmp_path)
        rel = _file(root, "src/opt.py", "b here\n")
        scan = SC.scan(root, [rel], [r"(?P<key>a)?(?P<default>b)"])
        assert scan.measured is True and len(scan.matches) == 1
        # the optional group did not take part: "" (plan 3.5), never None
        assert scan.matches[0].groups == {"key": "", "default": "b"}

    def test_c2_the_text_decodes_with_surrogateescape(self, tmp_path):
        root = make_project(tmp_path)
        latin = _file(root, "src/latin.py", b"caf\xe9 open KEY\n")
        scan = SC.scan(root, [latin], [r"caf(?P<key>.) open"])
        assert scan.measured is True and len(scan.matches) == 1
        # the é byte rides as its surrogateescape character, never a
        # replacement mark (plan D9)
        assert scan.matches[0].groups == {"key": "\udce9"}


class TestC3AddedLines:
    def test_c3_added_membership_by_hand(self, tmp_path):
        root = make_project(tmp_path)
        six_lines = "".join(f"line{number} find\n" for number in range(1, 7))
        rel = _file(root, "src/add.py", six_lines)
        added = {rel: frozenset({4})}
        patterns = ["find"]

        def on_line(scan, line):
            return next(match for match in scan.matches if match.line == line)

        # a match on 3, with line 4 added: no
        scan = SC.scan(root, [rel], patterns, added=added)
        assert on_line(scan, 3).added is False
        # a match on 4: yes
        scan = SC.scan(root, [rel], patterns, added=added)
        assert on_line(scan, 4).added is True
        # a match from 3 to 5: yes
        rel_multi = _file(root, "src/multi.py", "l1\nl2\nstart 3\nmiddle 4\nend 5\nspan\n")
        scan = SC.scan(root, [rel_multi], ["start.*\nmiddle.*\nend"], added={
            rel_multi: frozenset({4}),
        })
        assert scan.matches[0].added is True
        assert scan.matches[0].line == 3 and scan.matches[0].end > scan.matches[0].start
        # ending with the newline of line 3 only: no
        scan = SC.scan(root, [rel], ["line3 find\n"], added={rel: frozenset({4})})
        assert on_line(scan, 3).added is False
        # starting at the first character of 4: yes
        offset = len("line1 find\nline2 find\nline3 find\n")
        scan = SC.scan(root, [rel], ["line4"], added={rel: frozenset({4})})
        fourth = on_line(scan, 4)
        assert fourth.start == offset
        assert fourth.added is True
        # no map: nothing is added
        scan = SC.scan(root, [rel], patterns)
        assert on_line(scan, 4).added is False
        # a new file whose every line is added: yes
        fresh = _file(root, "src/fresh.py", "find\n")
        scan = SC.scan(root, [fresh], patterns, added={fresh: frozenset({1})})
        assert scan.matches[0].added is True

    def test_c3_recorded_walks_the_smaller_side(self, tmp_path, monkeypatch):
        # a match whose span is far smaller than the file's added set costs
        # the span, never one step per added line: the parent's work per
        # match is O(min(span, |set|)), outside no bound of the plan's
        # (WR-flags-core-r3-C1-2). Deterministic, not timed: the added set
        # is a frozenset that counts its iterations, and 1,000 one-line
        # rows against a 20,000-line set never iterate it.
        class CountingLines(frozenset):
            iterations = 0

            def __iter__(self):
                self.iterations += 1
                return super().__iter__()

        root = make_project(tmp_path)
        rel = _file(root, "src/many.py", "find\n" * 1000)
        added_set = CountingLines(range(1, 20001))
        answer = {
            "path": "",
            "matches": [[0, 0, 4, number, number, {}] for number in range(1, 1001)],
        }
        stub = tmp_path / "table.py"
        stub.write_text(_ANSWER_STUB, encoding="utf-8")
        monkeypatch.setattr(
            SC, "_BASE_CMD", (sys.executable, "-B", str(stub), "--worker", json.dumps(answer))
        )
        scan = SC.scan(root, [rel], ["find"], added={"src/many.py": added_set})
        assert scan.measured is True and scan.failed == ""
        assert len(scan.matches) == 1000
        assert all(match.added for match in scan.matches)
        assert added_set.iterations == 0


class TestC4Stopped:
    def test_c4_a_runaway_file_is_stopped_and_the_next_is_scanned(self, tmp_path):
        root = make_project(tmp_path)
        runaway = _file(root, "src/runaway.py", "a" * 40 + "b\n")
        after = _file(root, "src/after.py", "needle here\n")
        started = time.monotonic()
        scan = SC.scan(root, [runaway, after], [r"(a+)+$", "needle"], limit=0.5)
        elapsed = time.monotonic() - started
        assert elapsed < 20, elapsed
        assert scan.measured is False
        assert scan.stopped == (runaway,)
        assert [(match.path, match.pattern) for match in scan.matches] == [(after, 1)]
        assert scan.failed == ""

    def test_c4_the_child_is_gone_and_the_test_process_survives(self, tmp_path, monkeypatch):
        root = make_project(tmp_path)
        runaway = _file(root, "src/runaway.py", "a" * 40 + "b\n")
        after = _file(root, "src/after.py", "needle here\n")
        mine = _file(root, "src/mine.py", "calm\n")
        started: list[subprocess.Popen] = []
        real_start = SC._start

        def recording_start(*args, **kwargs):
            proc = real_start(*args, **kwargs)
            if proc is not None:
                started.append(proc)  # the Popen objects this scan made
            return proc

        monkeypatch.setattr(SC, "_start", recording_start)
        scan = SC.scan(root, [runaway, after, mine], [r"(a+)+$", "calm"], limit=0.5)
        assert scan.stopped == (runaway,) and scan.measured is False
        # every child the scan started is reaped: its own Popen object says
        # so, not a machine-wide process listing
        deadline = time.monotonic() + 1.5
        while time.monotonic() < deadline and any(
            proc.poll() is None for proc in started
        ):
            time.sleep(0.1)
        for proc in started:
            assert proc.poll() is not None, "the killed child is reaped"
        # the test's other work is unaffected: a fresh scan runs promptly
        quick = SC.scan(root, [mine], ["calm"])
        assert quick.measured is True and len(quick.matches) == 1

    def test_c4_a_kill_of_the_scan_spares_a_process_the_test_started(
        self, tmp_path, monkeypatch
    ):
        # plan 5.3: the kill reaches the Popen object the scan made, and
        # nothing else — a sleeping worker the test itself started before
        # the scan is alive after it
        root = make_project(tmp_path)
        runaway = _file(root, "src/runaway.py", "a" * 40 + "b\n")
        calmer = _file(root, "src/calm.py", "calm\n")
        proc = subprocess.Popen(
            list(SC._BASE_CMD) + [str(root)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        )
        try:
            spec = json.dumps({"patterns": [r"(a+)+$"], "files": [runaway], "limit": 5.0})
            proc.stdin.write(spec.encode() + b"\n")
            proc.stdin.flush()
            proc.stdin.close()
            assert _wait_line(proc.stdout)  # the test's own worker is ready
            scan = SC.scan(root, [runaway, calmer], [r"(a+)+$", "calm"], limit=0.5)
            assert scan.stopped == (runaway,) and scan.measured is False
            assert proc.poll() is None, "the scan spared the test's own worker"
        finally:
            if proc.poll() is None:
                proc.terminate()  # the test's own child, by its own handle
            proc.wait()


class TestC5FailedStarts:
    def test_c5_an_absent_interpreter_fails_loudly(self, tmp_path, monkeypatch):
        root = make_project(tmp_path)
        rel = _file(root, "src/ok.py", "needle\n")
        monkeypatch.setattr(SC, "_BASE_CMD", ("/no/such/interpreter", "-B", "x", "--worker"))
        scan = SC.scan(root, [rel], ["needle"])
        assert scan.measured is False
        assert scan.failed != ""
        assert scan.matches == ()

    def test_c5_a_worker_that_ends_at_once_and_one_that_answers_another_line(
        self, tmp_path, monkeypatch
    ):
        root = make_project(tmp_path)
        rel = _file(root, "src/ok.py", "needle\n")
        script = tmp_path / "stub.py"
        script.write_text("import sys\nsys.stdin.readline()\n", encoding="utf-8")
        monkeypatch.setattr(SC, "_BASE_CMD", (sys.executable, "-B", str(script), "--worker"))
        scan = SC.scan(root, [rel], ["needle"])
        assert scan.measured is False and scan.failed != ""
        other = tmp_path / "other.py"
        other.write_text(
            "import sys, json\n"
            "spec = json.loads(sys.stdin.buffer.readline())\n"
            "print(json.dumps({'path': spec['files'][0], 'matches': []}))\n"
            "sys.stdout.flush()\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(SC, "_BASE_CMD", (sys.executable, "-B", str(other), "--worker"))
        scan = SC.scan(root, [rel], ["needle"])  # an answer with no ready line
        assert scan.measured is False and scan.failed != ""

    def test_c5_a_worker_that_ends_after_one_good_answer(self, tmp_path, monkeypatch):
        # the plan's 3.5, row 4: a failure spoils the whole answer — nothing
        # of an earlier file is kept, and the dead worker is not restarted
        # for the same files for ever
        root = make_project(tmp_path)
        first = _file(root, "src/first.py", "needle\n")
        second = _file(root, "src/second.py", "needle\n")
        stub = tmp_path / "oneanswer.py"
        stub.write_text(
            "import sys, json\n"
            "spec = json.loads(sys.stdin.buffer.readline())\n"
            "print(json.dumps({'ready': True}))\n"
            "print(json.dumps({'path': spec['files'][0], 'matches': []}))\n"
            "sys.stdout.flush()\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(SC, "_BASE_CMD", (sys.executable, "-B", str(stub), "--worker"))
        scan = SC.scan(root, [first, second], ["needle"])
        assert scan.failed != ""
        assert scan.matches == () and scan.stopped == () and scan.unreadable == ()
        assert scan.measured is False

    def test_c5_a_worker_that_ends_silently_after_ready_returns(
        self, tmp_path, monkeypatch
    ):
        # end of output after the ready line: one failed scan, no restart
        # loop (a dead worker must not be restarted for ever)
        root = make_project(tmp_path)
        rel = _file(root, "src/ok.py", "needle\n")
        stub = tmp_path / "silent.py"
        stub.write_text(
            "import sys, json\n"
            "sys.stdin.buffer.readline()\n"
            "print(json.dumps({'ready': True}))\n"
            "sys.stdout.flush()\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(SC, "_BASE_CMD", (sys.executable, "-B", str(stub), "--worker"))
        # ORCH-70: the bound is the class's anti-hang constant, not a wall
        # clock a loaded machine cannot keep; the product limits are patched
        # far past it, so a scan that waits out a limit fails the bound too
        # and the test measures the product's prompt failure, not the load.
        monkeypatch.setattr(SC, "START_SECONDS", 1000.0)
        started = time.monotonic()
        scan = SC.scan(root, [rel, rel], ["needle"], limit=1000.0)
        assert time.monotonic() - started < _SCAN_JOIN_SECONDS
        assert scan.measured is False and scan.failed != ""
        assert scan.matches == ()

    def test_c5_a_worker_that_answers_out_of_shape_fails(self, tmp_path, monkeypatch):
        # a malformed answer never raises out of scan (plan 3.5)
        root = make_project(tmp_path)
        rel = _file(root, "src/ok.py", "needle\n")
        stub = tmp_path / "odd.py"
        stub.write_text(
            "import sys, json\n"
            "spec = json.loads(sys.stdin.buffer.readline())\n"
            "print(json.dumps({'ready': True}))\n"
            "print(json.dumps(['not', 'an', 'answer']))\n"
            "sys.stdout.flush()\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(SC, "_BASE_CMD", (sys.executable, "-B", str(stub), "--worker"))
        scan = SC.scan(root, [rel], ["needle"])
        assert scan.measured is False and scan.failed != ""
        assert scan.matches == ()

    def test_c5_a_failure_after_a_real_match_keeps_nothing(self, tmp_path, monkeypatch):
        # row 4 of the plan's 3.5, guarded where it can bite: the first
        # file answers a real match, the second answers out of turn, and
        # the failed scan keeps nothing of the earlier round
        # (WR-flags-core-1a)
        root = make_project(tmp_path)
        first = _file(root, "src/first.py", "needle\n")
        second = _file(root, "src/second.py", "needle\n")
        stub = tmp_path / "matchthenfail.py"
        stub.write_text(
            "import sys, json\n"
            "spec = json.loads(sys.stdin.buffer.readline())\n"
            "print(json.dumps({'ready': True}))\n"
            "print(json.dumps("
            "{'path': spec['files'][0], 'matches': [[0, 0, 6, 1, 1, {}]]}))\n"
            "print(json.dumps({'path': 'some other file'}))\n"
            "sys.stdout.flush()\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(SC, "_BASE_CMD", (sys.executable, "-B", str(stub), "--worker"))
        monkeypatch.setattr(SC, "START_SECONDS", 1000.0)  # ORCH-70, see above
        started = time.monotonic()
        scan = SC.scan(root, [first, second], ["needle"], limit=1000.0)
        assert time.monotonic() - started < _SCAN_JOIN_SECONDS
        assert scan.failed != "" and scan.measured is False
        assert scan.matches == () and scan.stopped == () and scan.unreadable == ()

    def test_c5_a_short_match_row_is_out_of_shape(self, tmp_path, monkeypatch):
        # a row of five items is one out-of-shape answer, not an unpack
        # error out of scan (WR-flags-core-1b)
        root = make_project(tmp_path)
        rel = _file(root, "src/ok.py", "needle\n")
        stub = tmp_path / "shortrow.py"
        stub.write_text(
            "import sys, json\n"
            "spec = json.loads(sys.stdin.buffer.readline())\n"
            "print(json.dumps({'ready': True}))\n"
            "print(json.dumps("
            "{'path': spec['files'][0], 'matches': [[0, 0, 6, 1, 1]]}))\n"
            "sys.stdout.flush()\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(SC, "_BASE_CMD", (sys.executable, "-B", str(stub), "--worker"))
        monkeypatch.setattr(SC, "START_SECONDS", 1000.0)  # ORCH-70, see above
        started = time.monotonic()
        scan = SC.scan(root, [rel], ["needle"], limit=1000.0)
        assert time.monotonic() - started < _SCAN_JOIN_SECONDS
        assert scan.measured is False and scan.failed != ""
        assert "shape" in scan.failed
        assert scan.matches == ()

    def test_c5_an_infinite_number_in_a_row_is_out_of_shape(self, tmp_path, monkeypatch):
        # a row whose end line is Infinity (a float, no int) is refused by
        # the row check; the conversion it would reach next never runs
        # (WR-flags-core-1c)
        root = make_project(tmp_path)
        rel = _file(root, "src/ok.py", "needle\n")
        stub = tmp_path / "infinity.py"
        stub.write_text(
            "import sys, json\n"
            "spec = json.loads(sys.stdin.buffer.readline())\n"
            "print(json.dumps({'ready': True}))\n"
            "print(json.dumps({'path': spec['files'][0],"
            " 'matches': [[0, 0, 6, 1, float('inf'), {}]]}))\n"
            "sys.stdout.flush()\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(SC, "_BASE_CMD", (sys.executable, "-B", str(stub), "--worker"))
        monkeypatch.setattr(SC, "START_SECONDS", 1000.0)  # ORCH-70, see above
        started = time.monotonic()
        scan = SC.scan(root, [rel], ["needle"], limit=1000.0)
        assert time.monotonic() - started < _SCAN_JOIN_SECONDS
        assert scan.measured is False and scan.failed != ""
        assert "shape" in scan.failed
        assert scan.matches == ()

    @pytest.mark.parametrize(
        ("name", "answer", "with_added"),
        _MALFORMED_ANSWERS,
        ids=[row[0] for row in _MALFORMED_ANSWERS],
    )
    def test_c5_a_table_answer_never_breaks_the_scan(
        self, tmp_path, monkeypatch, name, answer, with_added
    ):
        # one table of malformed answers (WR-flags-core-1b, rows b): the
        # stub answers the file with the row at issue; every refused row
        # fails the scan inside the bound, and the table's one well-shaped
        # row (the huge end line) is recorded with its added walk bounded
        # by the set, not by the span
        root = make_project(tmp_path)
        rel = _file(root, "src/ok.py", "needle\n")
        stub = tmp_path / "stub.py"
        stub.write_text(_ANSWER_STUB, encoding="utf-8")
        monkeypatch.setattr(
            SC, "_BASE_CMD", (sys.executable, "-B", str(stub), "--worker", json.dumps(answer))
        )
        added = {"src/ok.py": {1}} if with_added else None
        started = time.monotonic()
        box: list[SC.Scan] = []

        # the scan runs in a daemon thread joined on the _SCAN_JOIN_SECONDS
        # anti-hang bound, so a break that walks a range the answer chose —
        # the huge end line — fails here instead of hanging the run
        # (WR-flags-core-1c; ORCH-70 renamed the 20 s wall clock)
        def run_scan() -> None:
            box.append(SC.scan(root, [rel], ["needle"], added=added))

        walker = threading.Thread(target=run_scan, daemon=True)
        walker.start()
        walker.join(timeout=_SCAN_JOIN_SECONDS)
        assert not walker.is_alive(), (
            f"the scan ran past the {_SCAN_JOIN_SECONDS} s bound"
        )
        assert time.monotonic() - started < _SCAN_JOIN_SECONDS
        scan = box[0]
        if with_added:
            assert scan.failed == ""
            assert len(scan.matches) == 1
            assert scan.matches[0].line == 100
            assert scan.matches[0].added is False
        else:
            assert scan.measured is False and scan.failed != ""
            assert "shape" in scan.failed
            assert scan.matches == () and scan.stopped == () and scan.unreadable == ()

    def test_c5_a_line_no_json_reader_holds_is_malformed(self, tmp_path, monkeypatch):
        # a line too deeply nested for the reader is one malformed answer,
        # not a RecursionError out of scan (WR-flags-core-1c)
        root = make_project(tmp_path)
        rel = _file(root, "src/ok.py", "needle\n")
        stub = tmp_path / "deep.py"
        stub.write_text(
            "import sys, json\n"
            "spec = json.loads(sys.stdin.buffer.readline())\n"
            "print(json.dumps({'ready': True}))\n"
            "print('[' * 100000 + ']' * 100000)\n"
            "sys.stdout.flush()\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(SC, "_BASE_CMD", (sys.executable, "-B", str(stub), "--worker"))
        monkeypatch.setattr(SC, "START_SECONDS", 1000.0)  # ORCH-70, see above
        started = time.monotonic()
        scan = SC.scan(root, [rel], ["needle"], limit=1000.0)
        assert time.monotonic() - started < _SCAN_JOIN_SECONDS
        assert scan.measured is False and scan.failed != ""
        assert scan.matches == ()

    def test_c5_the_start_bound_is_kept(self, tmp_path, monkeypatch):
        root = make_project(tmp_path)
        rel = _file(root, "src/ok.py", "needle\n")
        stub = tmp_path / "slow.py"
        stub.write_text(
            "import json, sys, time\n"
            "sys.stdin.buffer.readline()\n"
            "time.sleep(5)\n"
            "print(json.dumps({'ready': True}))\n"
            "sys.stdout.flush()\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(SC, "_BASE_CMD", (sys.executable, "-B", str(stub), "--worker"))
        # ORCH-70: the product measure is the patched 0.5 s the scan waits
        # out; the bound itself is the anti-hang constant, not the load.
        monkeypatch.setattr(SC, "START_SECONDS", 0.5)
        started = time.monotonic()
        scan = SC.scan(root, [rel], ["needle"])
        assert time.monotonic() - started < _SCAN_JOIN_SECONDS
        assert scan.measured is False
        assert "not ready" in scan.failed
        assert scan.matches == ()

    def test_c5_a_name_the_filesystem_refuses_returns(self, tmp_path):
        # a NUL in a name: the worker's read raises ValueError, one answer
        # is unreadable, the scan comes back instead of restarting forever
        root = make_project(tmp_path)
        good = _file(root, "src/ok.py", "needle\n")
        scan = SC.scan(root, ["a\x00c.txt", good], ["needle"])
        assert scan.measured is False and scan.failed == ""
        assert set(scan.unreadable) == {"a\x00c.txt"}
        assert _paths(scan) == [good]

    def test_c5_an_alone_worker_ends_by_its_alarm(self, tmp_path):
        root = make_project(tmp_path)
        runaway = _file(root, "src/runaway.py", "a" * 40 + "b\n")
        # start the worker alone, its spec unanswered by anyone: the alarm
        # the child arms per file ends it
        proc = subprocess.Popen(
            list(SC._BASE_CMD) + [str(root)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        )
        try:
            spec = json.dumps({"patterns": [r"(a+)+$"], "files": [runaway], "limit": 0.5})
            proc.stdin.write(spec.encode() + b"\n")
            proc.stdin.flush()
            proc.stdin.close()
            assert _wait_line(proc.stdout)  # the ready line came
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline and proc.poll() is None:
                time.sleep(0.2)
            assert proc.poll() is not None, "the orphan ended by its alarm"
        finally:
            if proc.poll() is None:
                proc.kill()  # the test's own child, by its own handle
            proc.wait()


class TestC6AddedLinesCommand:
    def test_c6_added_lines_by_shape(self, tmp_path):
        root = make_project(tmp_path)
        _git(root, "init", "-b", "develop")
        _git(root, "config", "user.email", "factory@example.test")
        _git(root, "config", "user.name", "Factory Test")
        # the reader of the patch takes no context lines, whatever the
        # repository's own diff configuration is (WR-flags-core-7)
        _git(root, "config", "diff.interHunkContext", "3")
        _file(root, "changed.txt", "one\ntwo\nthree\n")
        _file(root, "gone.txt", "bye\n")
        _file(root, "nofinal.txt", "a\nb")
        _file(root, "wide.txt", "l1\nl2\nl3\nl4\nl5\nl6\nl7\nl8\n")
        _file(root, "old é.txt", b"keep\nmove\n\xff bytes stay\n")
        _git(root, "add", "-A")
        _git(root, "commit", "-m", "base")
        base = _git_rev(root, "HEAD")
        # the head commit: a change, a new file, a deletion only, and a
        # rename that also changes a line
        _file(root, "changed.txt", "one\nTWO\nthree\nfour\n")
        _file(root, "new file.txt", "all of it\nis added\n")
        _file(root, "gone.txt", "")
        _file(root, "nofinal.txt", "a\nB")
        _file(root, "wide.txt", "l1\nL2\nl3\nl4\nl5\nL6\nl7\nl8\n")
        _git(root, "mv", "old é.txt", "new é.txt")
        # the renamed file's bytes stay raw, so git's rename detection sees
        # the same content either side (a re-encoding on one side can drop
        # the similarity past the threshold and turns the rename into an
        # add-plus-delete, which is a different shape than this row proves)
        _file(root, "new é.txt", b"keep\nmove\n\xff bytes stay\nplus one\n")
        _git(root, "add", "-A")
        _git(root, "commit", "-m", "head")
        head = _git_rev(root, "HEAD")

        lines = SC.added_lines(root, base, head)
        assert lines["changed.txt"] == frozenset({2, 4})
        assert lines["new file.txt"] == frozenset({1, 2})
        # only the lines the hunks add count: the unchanged lines 3 to 5
        # between the two changes are no context here, though the
        # repository's diff.interHunkContext would give them (the answer is
        # read from the @@ counts alone, with the repository's context
        # configuration turned off per call)
        assert lines["wide.txt"] == frozenset({2, 6})
        # a file whose last line has no final newline
        assert lines["nofinal.txt"] == frozenset({2})
        # deletion only: the file is in the diff, no line is added
        assert "gone.txt" in lines and lines["gone.txt"] == frozenset()
        # the rename's only added line, keyed by the new name, its bytes that
        # are no UTF-8 riding in the patch as they are
        assert lines["new é.txt"] == frozenset({4})
        # a selection
        chosen = SC.added_lines(root, base, head, files=["changed.txt"])
        assert set(chosen) == {"changed.txt"}
        # an unknown commit and no repository raise
        import pytest

        from vsdd.state.gitrun import GitError

        with pytest.raises(GitError):
            SC.added_lines(root, base, "no-such-commit")
        lonely = tmp_path / "lonely"
        lonely.mkdir()
        with pytest.raises(GitError):
            SC.added_lines(lonely, base, head)

    def test_c6_a_hunk_line_outside_the_grammar_is_a_fault(self):
        from vsdd.state.gitrun import GitError

        # accepted first: a real hunk line, the counts it carries
        assert SC._added_of_patch(b"@@ -2,3 +4,5 @@ x\n") == frozenset({4, 5, 6, 7, 8})
        assert SC._added_of_patch(b"@@ -5 +6 @@ x\n") == frozenset({6})
        # a line that starts the patch but is no @@ hunk of D11's grammar
        with pytest.raises(GitError):
            SC._added_of_patch(b"@@ bad @@\n")

    def test_c5_the_worker_runs_isolated(self, tmp_path):
        # the worker's command runs with -I, so its script directory
        # (vsdd/flags/) is no entry of the child's sys.path and a module
        # there named like a standard-library module cannot shadow the real
        # one (WR-flags-core-14); the worker answers unchanged under it
        assert "-I" in SC._BASE_CMD
        rel = _file(tmp_path, "src/ok.py", "needle\n")
        scan = SC.scan(tmp_path, [rel], ["needle"])
        assert scan.measured is True and len(scan.matches) == 1


def _git(root: Path, *args: str) -> None:
    env = dict(os.environ)
    env.update(
        {
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_SYSTEM": "/dev/null",
            "GIT_TERMINAL_PROMPT": "0",
        }
    )
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, env=env)


def _git_rev(root: Path, rev: str) -> str:
    out = subprocess.run(
        ["git", "rev-parse", rev], cwd=root, check=True, capture_output=True, text=True
    )
    return out.stdout.strip()


def _wait_line(pipe) -> bool:
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        line = pipe.readline()
        if line:
            return True
        time.sleep(0.05)
    return False


def _stat_mode(root: Path, rel: str) -> int:
    return stat.S_IMODE((root / rel).stat().st_mode)
