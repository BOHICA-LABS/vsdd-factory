"""The command's tests (plan origin-proof.md 7, ``rn``): the exits and the
report's keys (3.4), R1 with each remedy run, the bounds worked by RP
2.6's table, the proof of the destructive actions (5.3), and ``tested``
by hand over the table of RP 2.1 with the differential of 5.4 (4)."""

from __future__ import annotations

import atexit
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

from tests.e2e.origin import runner
from tests.e2e.origin import sessions as sess
from tests.unit import origin_proof_world as world_mod

NEXT = Path(__file__).resolve().parents[2]


@pytest.fixture
def plain_dir():
    """A plain ``--dir`` under /tmp (WR-origin-proof-14): the tests run the
    command on a directory of their own, an ASCII root that ignores
    TMPDIR, and it is removed by its own path."""
    path = Path(tempfile.mkdtemp(prefix="orn-runner-", dir="/tmp"))
    yield path
    shutil.rmtree(path, ignore_errors=True)


class Args:
    """The command line the runner reads, spelled whole (no abbreviation).
    ``claude`` defaults to a stub that answers the version floor with room
    to spare, made once under this test's own temporary directory."""

    def __init__(self, **kwargs):
        self.names = kwargs.get("names", [])
        self.dir = kwargs.get("dir", "")
        self.total = kwargs.get("total")
        self.within = kwargs.get("within")
        self.claude = kwargs.get("claude") or str(hi_bin())
        self.claude_home = kwargs.get("claude_home", "")
        self.plugin_source = kwargs.get("plugin_source", "")
        self.assert_only = kwargs.get("assert_only", False)
        self.list = kwargs.get("list", False)


_HI_BIN: Path | None = None


def hi_bin() -> Path:
    """A ``--claude`` stub that answers the version floor with room to
    spare, so the refusals under test are the only ones. Made once, in a
    temporary directory of its own -- never inside a ``--dir`` a command
    is refused or run on (WR-origin-proof-14) -- and removed at exit."""
    global _HI_BIN
    if _HI_BIN is None:
        bin_dir = Path(tempfile.mkdtemp(prefix="orn-hibin-"))
        atexit.register(shutil.rmtree, bin_dir, True)
        stub = bin_dir / "hi-claude"
        stub.write_text("#!/bin/sh\n[ \"$1\" = --version ] && echo claude 9.9.9\n")
        stub.chmod(0o755)
        _HI_BIN = stub
    return _HI_BIN


# ------------------------------------------------------------------ exits


def test_refusals_exit_2_and_make_nothing(tmp_path, plain_dir):
    # an unknown name, with its remedy naming the built legs. The child is
    # given a stand-in claude and a scratch home on every call, also on a
    # call that is meant to be refused first (the run's report, ORCH-417),
    # and the unknown name is answered before the version query: the
    # stand-in never runs (the marker file stays unwritten).
    marker = tmp_path / "claude-ran.marker"
    stub = tmp_path / "marker-claude"
    stub.write_text(f"#!/bin/sh\ntouch '{marker}'\n")
    stub.chmod(0o755)
    run = subprocess.run(
        [sys.executable, "-B", str(NEXT / "tests/e2e/origin/run.py"), "probe", "bogus",
         "--dir", str(tmp_path / "a"), "--claude", str(stub),
         "--claude-home", str(tmp_path / "home-a")],
        capture_output=True, text=True, cwd=str(NEXT))
    assert run.returncode == 2 and "unknown probe name" in run.stderr
    assert not (tmp_path / "a").exists()
    assert not marker.exists(), "the refused child ran the claude stand-in"
    # the same in process: refusal_problems answers the unknown name before
    # the version query (the break RN-UNKNOWN-FIRST runs the stub).
    problems = runner.refusal_problems("probe", ["bogus"], Args(
        dir=str(plain_dir / "a2"), claude=str(stub), claude_home=str(tmp_path / "home-a2")))
    assert any("unknown probe name" in one for one in problems)
    assert not marker.exists(), "refusal_problems ran the stand-in past the unknown name"
    # the version floor: a claude that answers nothing.
    none_bin = tmp_path / "no-version"
    none_bin.write_text("#!/bin/sh\necho 'not a version'\n")
    none_bin.chmod(0o755)
    problems = runner.refusal_problems("probe", ["shipped"], Args(
        dir=str(plain_dir / "b"), claude=str(none_bin)))
    assert any('--version` printed no version' in one for one in problems)
    # the version floor: a claude below the roster's minimum.
    from tests.e2e import run as story_run

    old_bin = tmp_path / "old-claude"
    old_version = ".".join(["1", "0", "0"])
    old_bin.write_text(f"#!/bin/sh\n[ \"$1\" = --version ] && echo claude {old_version}\n")
    old_bin.chmod(0o755)
    floor = story_run.MIN_CLAUDE_CODE
    story_run.MIN_CLAUDE_CODE = "99.0.0"
    try:
        problems = runner.refusal_problems("probe", ["shipped"], Args(
            dir=str(plain_dir / "b2"), claude=str(old_bin)))
        assert any("below the roster's min_claude_code" in one for one in problems)
    finally:
        story_run.MIN_CLAUDE_CODE = floor
    # build drift, and the missing shipped workflow, each refused.
    empty_plugin = tmp_path / "plugin"
    (empty_plugin / "workflows").mkdir(parents=True)
    problems = runner.refusal_problems("probe", ["shipped"], Args(
        dir=str(plain_dir / "b3"), claude=str(old_bin),
        plugin_source=str(empty_plugin)))
    assert any("holds no workflows/spike.js" in one for one in problems)
    original_drift = story_run.build_drift
    story_run.build_drift = lambda: "one file"
    try:
        problems = runner.refusal_problems("probe", ["shipped"], Args(
            dir=str(plain_dir / "b4"), claude=str(old_bin)))
        assert any("reports drift" in one for one in problems)
    finally:
        story_run.build_drift = original_drift
    # the interactive leg without tmux: its remedy is the eight headless
    # legs, and the remedy is run as a person would type it (3.4).
    original = runner._has_tmux
    runner._has_tmux = lambda: False
    try:
        problems = runner.refusal_problems("probe", ["interactive"], Args(dir=str(plain_dir / "c")))
        remedy = next(one for one in problems if one.startswith("the interactive leg needs tmux"))
        words = remedy.split("run: ", 1)[1].split()
        assert words[:2] == ["C", "probe"]

        def played(mode, name, run_dir, args, version, caps):
            started.append(name)
            return {"ok": True, "row": {"dir": str(run_dir), "sessions": 0,
                                        "checks": [], "found": ""},
                    "dollars": 0.0}

        started: list[str] = []
        original_once = runner._run_once
        runner._run_once = played
        try:
            code = runner.main("probe", words[2:], Args(
                dir=str(plain_dir / "c2"), claude=str(hi_bin()), within=50))
            # Past the tmux refusal: the command runs (0 or 1), never the
            # exit 2 refusal again, and the stub is the player -- its
            # signature is _run_once's, and it ran (WR-origin-proof-C1-5).
            assert code in (0, 1), "the remedy, typed, goes past the tmux refusal"
            assert sorted(started) == sorted(words[2:]), started
        finally:
            runner._run_once = original_once
    finally:
        runner._has_tmux = original
    # a --dir not empty, and its remedy --assert-only.
    filled = plain_dir / "d"
    filled.mkdir()
    (filled / "report.json").write_text("{}", encoding="utf-8")
    problems = runner.refusal_problems("probe", ["shipped"], Args(dir=str(filled)))
    assert any("pass an empty --dir, or --assert-only" in one for one in problems)
    problems = runner.refusal_problems("probe", ["shipped"], Args(dir=str(filled), assert_only=True))
    assert problems == []
    # a --dir with a space, or a character beyond ASCII, is refused (5.1).
    spaced = str(tmp_path / "e f")
    problems = runner.refusal_problems("probe", ["shipped"], Args(dir=spaced))
    assert any("has a space or a character beyond ASCII" in one for one in problems)
    accented = str(tmp_path / "éd")
    problems = runner.refusal_problems("probe", ["shipped"], Args(dir=accented))
    assert any("has a space or a character beyond ASCII" in one for one in problems)


def test_list_flag_prints_the_names(capsys):
    from tests.e2e.origin import run as cli

    assert cli.main(["probe", "--list"]) == 0
    names = capsys.readouterr().out.split()
    assert names[0] == "shipped" and "interactive" in names and len(names) == 9
    assert cli.main(["facts", "--list"]) == 0
    facts = capsys.readouterr().out.split()
    assert facts[0] == "launch_text" and len(facts) == 13


def test_report_keys_and_exit(tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    items = [{"name": "shipped", "ok": True, "tries": [
        {"dir": str(run_dir), "sessions": 1, "checks": [], "found": "shipped"}]}]
    report = runner.make_report("probe", "9.9.9", items, [], [], within=50,
                                started=time.monotonic())
    for key in ("tier", "ok", "failed", "not_run", "claude_version", "system",
                "tested_through", "totals", "items"):
        assert key in report, key
    assert report["ok"] is True and report["claude_version"] == "9.9.9"
    # exit 1: an item failed twice or not started (RP 2.6 rule 3).
    assert runner._exit_of({"ok": False, "failed": ["x"], "not_run": []}) == 1
    assert runner._exit_of({"ok": False, "failed": [], "not_run": [{"name": "x", "why": "no_time"}]}) == 1
    assert runner._exit_of({"ok": True, "failed": [], "not_run": []}) == 0


# ------------------------------------------------------------------ bounds


def test_bounds_by_the_worked_table():
    """RP 2.6's table, worked by hand: the per-session limits at M = 50, 21
    and 20, for the three session counts; the share is floored."""
    one = [sess.SESSION_TIMEOUT_MINUTES]
    five = [5.0]
    three = [sess.SESSION_TIMEOUT_MINUTES] * 3
    assert [round(x) for x in runner.session_limits(50, one)] == [15]
    assert [round(x) for x in runner.session_limits(50, five)] == [5]
    assert [round(x) for x in runner.session_limits(50, three)] == [8, 8, 8]
    # Exact floats, no rounding (WR-origin-proof-4): the share is floored,
    # (21 - 2) // 6 = 3, and the cap is 3.0 exactly.
    assert runner.session_limits(21, three) == [3.0, 3.0, 3.0]
    assert [round(x) for x in runner.session_limits(21, three)] == [3, 3, 3]
    # M = 23 with two sessions: the floor gives (23 - 2) // 4 = 5, where
    # a division would give 5.25 (WR-origin-proof-4).
    assert runner.session_limits(23, [15.0, 15.0]) == [5.0, 5.0]
    assert [round(x) for x in runner.session_limits(20, one)] == [9]
    assert [round(x) for x in runner.session_limits(20, five)] == [5]
    assert [round(x) for x in runner.session_limits(20, three)] == [3, 3, 3]
    # M = 3: a limit under one minute, the try not started.
    caps, started = runner.bounded(3.0, runner.session_limits(3, one))
    assert not started
    # rule 1: no session is given more than the minutes left, less 2.
    caps, started = runner.bounded(50.0, runner.session_limits(50, three))
    assert started and caps == [8.0, 8.0, 8.0]
    # the second try of relaunch, 24 minutes left: the third session gets 6.
    caps, started = runner.bounded(24.0, runner.session_limits(50, three))
    assert started and caps == [8.0, 8.0, 6.0]
    # over at minute 27, 23 left: not started.
    caps, started = runner.bounded(23.0, runner.session_limits(50, three))
    assert not started


def test_items_take_their_own_minutes_and_counts():
    """Each item's session count comes from its leg, or its FT row, and its
    minutes from the leg's own cap (RP 2.6: ``own`` is 5, ``resume`` is one
    session, ``relaunch`` is three)."""
    assert runner.sessions_per_try("probe", "resume") == 1
    assert runner.sessions_per_try("probe", "relaunch") == 3
    assert runner.sessions_per_try("probe", "shipped") == 1
    # `late` is read from the leg table under the probe's mode, whatever
    # membership in LEG_NAMES says (WR-origin-proof-1).
    assert runner.sessions_per_try("probe", "late") == 1
    assert runner.item_minutes("probe", "late") == 15.0
    assert runner.item_dollars("probe", "late") == 2.0
    assert runner.sessions_per_try("facts", "launch_text") == 1
    assert runner.item_minutes("probe", "own") == 5.0
    assert runner.item_minutes("probe", "shipped") == 15.0
    assert runner.item_minutes("facts", "step_identity") == 5.0
    # The facts' dollars come from the row, not a second table.
    assert runner.item_dollars("facts", "saved_copy") == 0.5


def test_total_bound(tmp_path, plain_dir, monkeypatch, capsys):
    """The total is one spend for the whole command: the row is not_run
    with the remedy printed, the later items are not started, and the
    report says ok is false while an item stands unrun
    (WR-origin-proof-C1-4)."""
    from tests.e2e.origin import runner as runner_mod

    played: list[str] = []

    def passing(mode, name, run_dir, args, version, caps):
        played.append(name)
        return {"ok": True, "row": {"dir": str(run_dir), "sessions": 0,
                                    "checks": [], "found": ""},
                "dollars": runner_mod.item_dollars("probe", name)}

    monkeypatch.setattr(runner_mod, "_run_once", passing)
    spend = runner_mod.item_dollars("probe", "shipped") + 0.1
    code = runner_mod.main("probe", ["shipped", "improvised"], Args(
        dir=str(plain_dir / "run"), within=50, total=spend))
    assert code == 1 and played == ["shipped"]
    assert "pass --total <more>" in capsys.readouterr().err
    report = json.loads((plain_dir / "run" / "report.json").read_text(encoding="utf-8"))
    assert report["not_run"] == [{"name": "improvised", "why": "total"}]
    assert report["ok"] is False


def test_a_fail_then_a_pass_passes(tmp_path, monkeypatch):
    """The item's ok is its LAST try's: failed then passed is a pass, and
    the two tries are really played (WR-origin-proof-4: the answers are
    never reset to all-true, so the flake is played)."""
    from tests.e2e.origin import runner as runner_mod

    answers = [False, True]

    def flaky(mode, name, run_dir, args, version, caps):
        return {"ok": answers.pop(0),
                "row": {"dir": str(run_dir), "sessions": 1, "checks": [], "found": ""},
                "dollars": 0.0}

    monkeypatch.setattr(runner_mod, "_run_once", flaky)
    outcome = runner_mod._one_item("probe", "shipped", tmp_path,
                                   Args(dir=str(tmp_path), within=50), "9.9.9",
                                   time.monotonic())
    assert answers == [], "both tries were played: a fail, then a pass"
    assert outcome["item"]["ok"] is True and outcome["failed"] == []
    assert [one["ok"] for one in outcome["item"]["tries"]] == [False, True]
    assert [one["dir"] for one in outcome["item"]["tries"]] == [
        str(tmp_path / "shipped.1"), str(tmp_path / "shipped.2")]
    # and two failing tries fail the item (the one-retry rule's shape).
    answers[:] = [False, False]
    second = runner_mod._one_item("probe", "improvised", tmp_path,
                                  Args(dir=str(tmp_path), within=50), "9.9.9",
                                  time.monotonic())
    assert second["item"]["ok"] is False and second["failed"] == ["improvised"]


def test_a_try_not_started_fails_the_item(tmp_path, plain_dir, monkeypatch):
    """A try that was never started (--within 3) is a failure of the item:
    the report is not ok, and the command exits 1 (RP 2.6 rule 3)."""
    from tests.e2e.origin import runner as runner_mod

    def never(mode, name, run_dir, args, version, caps):
        raise AssertionError("no session is started")

    monkeypatch.setattr(runner_mod, "_run_once", never)
    code = runner_mod.main("probe", ["shipped"], Args(dir=str(plain_dir / "run"), within=3))
    assert code == 1
    report = json.loads((plain_dir / "run" / "report.json").read_text(encoding="utf-8"))
    assert report["ok"] is False
    assert report["not_run"] == [{"name": "shipped", "why": "no_time"}]


def test_the_late_leg_is_played_and_writes_a_report(tmp_path, plain_dir):
    """WR-origin-proof-1: ``C probe late`` — the name the refusal accepts —
    is played as a leg, its sessions counted from its own leg, and the
    command writes its report and answers 0. The break takes the mode from
    membership in ``LEG_NAMES``: a KeyError row, the item failed, exit 1.
    On a tree that holds no late read the leg's row reads ``not
    measurable: late_read`` and the command answers 1
    (WR-origin-proof-C2-2); with the late read standing, the row is the
    marked line, judged passed (ORCH-356)."""
    from tests.e2e.origin import run as cli
    from tests.unit.test_origin_proof_legs import _late_read_present

    directory = plain_dir / "late"
    code = cli.main([
        "probe", "late", "--dir", str(directory),
        "--claude", str(WORLD),
        "--claude-home", str(tmp_path / "home-late"),
        "--within", "50",
    ])
    report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
    if not _late_read_present():
        assert code == 1 and report["ok"] is False, report
        named = {one["name"]: one
                 for one in report["items"][0]["tries"][-1]["checks"]}
        assert named["late_line"]["ok"] is False, named
        assert "not measurable: late_read" in named["late_line"]["text"], named
        return
    assert code == 0, report
    assert report["ok"] is True, report
    tries = report["items"][0]["tries"]
    assert tries and tries[-1]["sessions"] >= 1, report
    named = {one["name"]: one for one in tries[-1]["checks"]}
    assert named["late_line"]["ok"] is True, named


def test_one_retry_per_item(tmp_path, monkeypatch):
    """One retry, and no third try: a failing item is tried exactly twice."""
    from tests.e2e.origin import runner as runner_mod

    tried = []

    def failing(mode, name, run_dir, args, version, caps):
        tried.append(run_dir.name)
        return {"ok": False, "row": {"dir": str(run_dir), "sessions": 1,
                                     "checks": [], "found": ""},
                "dollars": 0.0}

    monkeypatch.setattr(runner_mod, "_run_once", failing)
    outcome = runner_mod._one_item("probe", "shipped", tmp_path,
                                   Args(dir=str(tmp_path), within=50), "9.9.9",
                                   time.monotonic())
    assert tried == ["shipped.1", "shipped.2"], tried
    assert outcome["failed"] == ["shipped"] and not outcome["item"]["ok"]


def test_an_items_exception_is_a_failed_try(tmp_path, plain_dir, monkeypatch):
    """Any exception in a try becomes a failed try: the command writes its
    report and answers 1 (WR-origin-proof-2)."""
    from tests.e2e.origin import runner as runner_mod

    def explodes(mode, name, run_dir, args, version, caps):
        raise RuntimeError("the world broke")

    monkeypatch.setattr(runner_mod, "_run_once", explodes)
    code = runner_mod.main("probe", ["shipped"], Args(dir=str(plain_dir / "run"), within=50))
    assert code == 1
    report = json.loads((plain_dir / "run" / "report.json").read_text(encoding="utf-8"))
    assert report["failed"] == ["shipped"]
    assert report["items"][0]["tries"][0]["checks"][0]["ok"] is False


# -------------------------------------------------------------- assert-only


def test_assert_only_judges_what_is_on_disk(tmp_path, plain_dir, monkeypatch):
    """3.4 row 1 and plan 5.2: after ``C probe shipped``, ``--dir D
    --assert-only`` measures the try again -- the leg's own checks over the
    project, the records and the stored verdict (WR-origin-proof-3) -- and
    starts no session; a fact's judge is run over its log the same way;
    after a kill between the seed and the first session, an item with no
    tries is ``no_run`` and fails."""
    dest = plain_dir / "tree"
    world_mod.probe_tree(dest, version="9.9.9")
    started: list[str] = []

    def no_session(mode, name, run_dir, args, version, caps):
        started.append(name)
        raise AssertionError("assert-only starts no session")

    monkeypatch.setattr(runner, "_run_once", no_session)
    code = runner.main("probe", ["shipped"], Args(dir=str(dest), assert_only=True))
    assert code == 0 and started == []
    report = json.loads((dest / "report.json").read_text(encoding="utf-8"))
    assert report["items"][0]["ok"] is True
    assert report["items"][0]["tries"][0]["sessions"] >= 1
    names = [one["name"] for one in report["items"][0]["tries"][0]["checks"]]
    # The leg's own checks were replayed from disk, not the stored verdict
    # alone (WR-origin-proof-3).
    assert "launch_record" in names and "ledger" in names and "odriver" in names, names
    # A fact is measured the same way: its judge over the log, as its play
    # judged it, and NO stored-verdict row beside it -- the stored session
    # of a fact is unmeasured by design (WR-origin-proof-3).
    fact_dir = plain_dir / "fact"
    try_dir = fact_dir / "launch_text.1"
    try_dir.mkdir(parents=True)
    sess.seed_run_record(try_dir, "9.9.9")
    record = json.loads((try_dir / "run.json").read_text(encoding="utf-8"))
    record["attempts"].append({"n": 1, "session_id": "ofacts-launch_text",
                               "cost_usd": 0.0, "seconds": 1.0,
                               "origin": {"state": "not_applicable",
                                          "reason": "no_run", "records": [],
                                          "text": ""}})
    (try_dir / "run.json").write_text(json.dumps(record), encoding="utf-8")
    code = runner.main("facts", ["launch_text"], Args(dir=str(fact_dir),
                                                      assert_only=True))
    fact_report = json.loads((fact_dir / "report.json").read_text(encoding="utf-8"))
    assert code == 1  # no log on disk: the judge cannot pass
    tries = fact_report["items"][0]["tries"][0]
    assert [one["name"] for one in tries["checks"]] == ["launch_text"]
    assert tries["checks"][0]["ok"] is False
    assert started == []
    # A kill between the seed and the first session: no try at all is
    # failed with ``no_run`` (WR-origin-proof-3), the item fails, the
    # command answers 1.
    killed_dir = plain_dir / "killed"
    killed_dir.mkdir()
    sess.seed_run_record(killed_dir, "9.9.9")
    code = runner.main("probe", ["shipped"], Args(dir=str(killed_dir), assert_only=True))
    assert code == 1
    killed_report = json.loads((killed_dir / "report.json").read_text(encoding="utf-8"))
    assert killed_report["ok"] is False
    assert killed_report["items"][0]["tries"] == []
    assert killed_report["not_run"] == [{"name": "shipped", "why": "no_run"}]
    # Nothing on disk at all: failed, and the report is still written.
    empty = plain_dir / "empty"
    empty.mkdir()
    code = runner.main("probe", ["shipped"], Args(dir=str(empty), assert_only=True))
    assert code == 1 and (empty / "report.json").is_file()


def test_assert_only_after_each_leg(tmp_path, plain_dir, monkeypatch):
    """WR-origin-proof-3: after each leg played through the command,
    ``--assert-only`` measures what the play left and answers 0; a passing
    ``C probe improvised`` left a failed/not_held verdict and its own
    records, and its assert-only is its measure again."""
    from tests.e2e.origin import run as cli

    for name in ("shipped", "improvised", "own"):
        directory = plain_dir / f"probe-{name}"
        code = cli.main([
            "probe", name, "--dir", str(directory),
            "--claude", str(WORLD),
            "--claude-home", str(tmp_path / f"home-{name}"),
            "--within", "50",
        ])
        assert code == 0, (name, directory)
        monkeypatch.setattr(runner, "_run_once",
                            lambda *a, **k: (_ for _ in ()).throw(AssertionError("no session")))
        again = runner.main("probe", [name], Args(dir=str(directory), assert_only=True))
        report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
        assert again == 0 and report["ok"] is True, (name, report)
        monkeypatch.undo()


def test_assert_only_judges_a_fact_as_its_play_did(tmp_path, plain_dir, monkeypatch):
    """WR-origin-proof-3 (rn::paths): ``C facts launch_text`` on the
    scripted world, then ``--assert-only`` on that --dir, exits 0 -- the
    judge reads what the play judged, and no session starts; the report's
    claude_version is run.json's, asked of no claude (a --claude that
    answers nothing would fail the version query)."""
    from tests.e2e.origin import run as cli

    directory = plain_dir / "fact"
    code = cli.main([
        "facts", "launch_text", "--dir", str(directory),
        "--claude", str(WORLD),
        "--claude-home", str(tmp_path / "home"),
        "--within", "10",
    ])
    assert code == 0
    stored = json.loads((directory / "launch_text.1" / "run.json")
                        .read_text(encoding="utf-8"))
    assert stored["claude_version"] == "2.1.333"
    monkeypatch.setattr(runner, "_run_once",
                        lambda *a, **k: (_ for _ in ()).throw(
                            AssertionError("assert-only starts no session")))
    again = runner.main("facts", ["launch_text"],
                        Args(dir=str(directory), assert_only=True,
                             claude=str(tmp_path / "absent-claude")))
    report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
    assert again == 0 and report["ok"] is True, report
    assert report["claude_version"] == "2.1.333", report


def test_assert_only_replays_leg2s_branch_check(tmp_path, plain_dir, monkeypatch):
    """WR-origin-proof-3 (rn::paths): the replay reads the refs the play
    recorded before the first session (``refs-before.txt``); a branch made
    after the play fails ``branches`` -- the replay never compares the
    refs with their own selves."""
    from tests.e2e.origin import run as cli

    directory = plain_dir / "improvised"
    code = cli.main([
        "probe", "improvised", "--dir", str(directory),
        "--claude", str(WORLD),
        "--claude-home", str(tmp_path / "home"),
        "--within", "50",
    ])
    assert code == 0, directory
    # A branch made after the play: the recorded refs and the refs now
    # read disagree.
    project = directory / "improvised.1" / "project"
    subprocess.run(["git", "init", "-q", str(project)], capture_output=True)
    git = ["git", "-C", str(project)]
    subprocess.run([*git, "config", "user.email", "origin-proof@example"],
                   capture_output=True)
    subprocess.run([*git, "config", "user.name", "origin-proof"], capture_output=True)
    subprocess.run([*git, "commit", "--allow-empty", "-q", "-m", "one"],
                   capture_output=True)
    subprocess.run([*git, "branch", "made-after-the-play"], capture_output=True)
    monkeypatch.setattr(runner, "_run_once",
                        lambda *a, **k: (_ for _ in ()).throw(
                            AssertionError("assert-only starts no session")))
    again = runner.main("probe", ["improvised"],
                        Args(dir=str(directory), assert_only=True))
    report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
    named = {one["name"]: one for one in report["items"][0]["tries"][-1]["checks"]}
    assert named["branches"]["ok"] is False, named
    assert "refs moved" in named["branches"]["text"], named
    assert again == 1 and report["ok"] is False, report


def test_assert_only_judges_killed_and_reload_as_their_play_did(
        tmp_path, plain_dir, monkeypatch):
    """WR-origin-proof-3 (rn::paths): ``C facts killed reload`` on the
    scripted world, then ``--assert-only`` on that --dir, exits 0 -- the
    replayed judges read the world's ``found`` and ``reload_text`` from
    the try's fact-world.json. With the file gone each row is not
    measurable, never a pass (the break RN-FOUND-RELOAD-AT-REPLAY reads
    them as ''). Reload needs tmux; where the machine has none it is named and skipped."""
    if shutil.which("tmux") is None:
        pytest.skip("tmux absent: the reload fact is played on the runner")
    from tests.e2e.origin import run as cli

    directory = plain_dir / "facts"
    code = cli.main([
        "facts", "killed", "reload", "--dir", str(directory),
        "--claude", str(WORLD),
        "--claude-home", str(tmp_path / "home"),
        "--within", "50",
    ])
    assert code == 0, directory
    report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
    assert report["ok"] is True, report
    monkeypatch.setattr(runner, "_run_once",
                        lambda *a, **k: (_ for _ in ()).throw(
                            AssertionError("assert-only starts no session")))
    again = runner.main("facts", ["killed", "reload"],
                        Args(dir=str(directory), assert_only=True))
    report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
    assert again == 0 and report["ok"] is True, report
    # the worlds forgotten: each row reads not measurable, the command fails
    for name in ("killed", "reload"):
        (directory / f"{name}.1" / "fact-world.json").unlink()
    again = runner.main("facts", ["killed", "reload"],
                        Args(dir=str(directory), assert_only=True))
    report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
    assert again == 1 and report["ok"] is False, report
    for item in report["items"]:
        row = item["tries"][-1]
        assert "not measurable" in row["checks"][0]["text"], (item["name"], row)


def test_assert_only_branches_needs_the_recorded_refs(tmp_path, plain_dir,
                                                      monkeypatch):
    """WR-origin-proof-3 (rn::paths): with the refs the play recorded
    gone, the replayed branch check is not measurable -- it never
    compares the refs with themselves (the break RN-REFS-SELF)."""
    from tests.e2e.origin import run as cli

    directory = plain_dir / "improvised"
    code = cli.main([
        "probe", "improvised", "--dir", str(directory),
        "--claude", str(WORLD),
        "--claude-home", str(tmp_path / "home"),
        "--within", "50",
    ])
    assert code == 0, directory
    (directory / "improvised.1" / "refs-before.txt").unlink()
    monkeypatch.setattr(runner, "_run_once",
                        lambda *a, **k: (_ for _ in ()).throw(
                            AssertionError("assert-only starts no session")))
    again = runner.main("probe", ["improvised"],
                        Args(dir=str(directory), assert_only=True))
    report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
    named = {one["name"]: one for one in report["items"][0]["tries"][-1]["checks"]}
    assert named["branches"]["ok"] is False, named
    assert named["branches"]["text"] == "not measurable: refs before", named
    assert again == 1 and report["ok"] is False, report


def test_a_symlinked_dir_resolves(tmp_path, monkeypatch, plain_dir):
    """WR-origin-proof-14: a ``--dir`` reached through a symlink is
    resolved once, the slug agrees on both sides of the session, and the
    leg passes; the break drops the resolution. The link and the tree it
    resolves to are plain directories of their own."""
    real = plain_dir / "real-tree"
    real.mkdir()
    link = plain_dir / "through-a-link"
    link.symlink_to(real, target_is_directory=True)
    from tests.e2e.origin import run as cli

    code = cli.main([
        "probe", "shipped", "--dir", str(link),
        "--claude", str(WORLD),
        "--claude-home", str(tmp_path / "home"),
        "--within", "50",
    ])
    report = json.loads((real / "report.json").read_text(encoding="utf-8"))
    assert code == 0 and report["ok"] is True, report
    item = report["items"][0]
    closed = next(one for one in item["tries"][0]["checks"] if one["name"] == "run_closed")
    assert closed["ok"] is True, closed
    # the row's dir is the resolved path (WR-origin-proof-14): the slug and
    # the run record are read through it, never through the link -- nor
    # through a link above the root (ORCH-658: /tmp itself on macOS).
    assert item["tries"][0]["dir"] == str(real.resolve() / "shipped.1"), item


WORLD = NEXT / "tests" / "unit" / "origin_proof_world.py"


# -------------------------------------------------------------- kill proof


def test_kill_proof_ends_only_the_run_s_own_process(tmp_path, plain_dir):
    """5.3: a process is signalled only when its command line holds this
    run's plugin directory; a stranger is left alone and the ending
    returns the proof's answer. The run's directories are plain ones
    (WR-origin-proof-14)."""
    plugin = plain_dir / "plugin"
    plugin.mkdir()
    attempt_dir = plain_dir / "attempt-1"
    attempt_dir.mkdir()
    script = plain_dir / "sleeper.sh"
    script.write_text("sleep 60\n")
    # the run's own child: the marker rides the command line.
    own = subprocess.Popen(["sh", str(script), "--plugin-dir", str(plugin)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           start_new_session=True)
    try:
        assert sess._end_group(own, attempt_dir) is True
        assert own.wait(timeout=10) != 0
    finally:
        if own.poll() is None:
            subprocess.run(["kill", str(own.pid)], capture_output=True)
    # a process of another kind: nothing is signalled.
    stranger = subprocess.Popen(["sh", str(script)], stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        assert sess._end_group(stranger, attempt_dir) is False
        assert stranger.poll() is None
    finally:
        if stranger.poll() is None:
            subprocess.run(["kill", str(stranger.pid)], capture_output=True)
    # a pid that is gone raises nothing and proves nothing.
    class Dead:
        pid = 999999

    assert sess._end_group(Dead(), attempt_dir) is False


def test_the_end_group_proof_reads_the_whole_ps_line_under_columns(
        tmp_path, plain_dir, monkeypatch):
    """The ps proof of 5.3 is read at ps's own unlimited width (-ww,
    ORCH-1952): with COLUMNS=40 in the environment the proof's read is not
    cut before the ``--plugin-dir`` path that ends the command line, and
    the run's own process is ended. A plain read cuts at COLUMNS even into
    a pipe (procps), the proof fails closed as False and the process is
    left running; one ``-w`` alone cuts at procps' 132-column floor, so
    the flag stands past column 132 here and the line ends with exactly
    this run's plugin path (held by the row
    cfp400-sessions-end-group-ps-width in origin_proof_breaks.json). The
    test sets COLUMNS itself, so it holds on every interpreter -- among
    them Ubuntu's 3.12.3, whose readline puts COLUMNS=80 into the process
    without a terminal."""
    own_plugin = plain_dir / "plugin"
    attempt_dir = plain_dir / "attempt-columns"
    attempt_dir.mkdir()
    script = plain_dir / "sleeper-columns.sh"
    script.write_text("sleep 60\n")
    # the run's own child: the marker rides the command line, whose
    # 150-character argument carries the flag past procps' 132-column
    # single -w floor and ends with the plugin path
    own = subprocess.Popen(["sh", str(script), "a" * 150,
                            "--plugin-dir", str(own_plugin)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           start_new_session=True)
    try:
        seen = ""
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            seen = subprocess.run(
                ["ps", "-ww", "-o", "command=", "-p", str(own.pid)],
                capture_output=True, text=True,
            ).stdout.strip()
            if seen.endswith(str(own_plugin)):
                break
            time.sleep(0.25)
        assert seen.endswith(str(own_plugin)), seen  # this run's own line
        # the flag stands past column 132, where a single -w still cuts
        assert seen.index("--plugin-dir") > 132, seen
        # the child inherits COLUMNS=40 from this process (monkeypatched)
        monkeypatch.setenv("COLUMNS", "40")
        assert sess._end_group(own, attempt_dir) is True
        assert own.wait(timeout=10) != 0
    finally:
        if own.poll() is None:
            own.kill()
            own.wait(timeout=10)


# ------------------------------------------------------------------ tested


def _artifact(tmp_path: Path, version: str | None, name: str = "run.json") -> Path:
    tree = tmp_path / f"art-{abs(hash((version, name))) % 10 ** 8}"
    (tree / "job").mkdir(parents=True, exist_ok=True)
    payload = {} if version is None else {"claude_version": version}
    (tree / "job" / name).write_text(json.dumps(payload) + "\n", encoding="utf-8")
    return tree


def test_tested_table_by_hand(tmp_path, monkeypatch):
    # none found: unmeasured, exit 2, its remedy named.
    empty = tmp_path / "empty"
    empty.mkdir()
    answer = runner.tested([empty], "9.9.9")
    assert answer["state"] == "unmeasured" and not answer["ok"]
    assert any("the download's pattern is e2e-*" in one for one in answer["problems"])
    # the constant empty: unmeasured, the remedy names prepare.
    answer = runner.tested([_artifact(tmp_path, "9.9.9")], "")
    assert answer["state"] == "unmeasured"
    assert any("tools/release.py prepare writes it" in one for one in answer["problems"])
    # a DIR that is no directory: unmeasured, the remedy named.
    answer = runner.tested([tmp_path / "absent"], "9.9.9")
    assert answer["state"] == "unmeasured"
    assert any("is not a directory" in one for one in answer["problems"])
    # one at least, all equal: equal, exit 0.
    a, b = _artifact(tmp_path, "9.9.9"), _artifact(tmp_path, "9.9.9")
    answer = runner.tested([a, b], "9.9.9")
    assert answer["state"] == "equal" and answer["ok"] is True
    assert [one["file"] for one in answer["found"]] == sorted(one["file"] for one in answer["found"])
    # one other: differs, exit 1, both remedies' words.
    other = _artifact(tmp_path, "8.8.8")
    answer = runner.tested([a, other], "9.9.9")
    assert answer["state"] == "differs" and answer["ok"] is False
    assert any("claude_version 8.8.8, the plugin names 9.9.9" in one for one in answer["problems"])
    assert any("update Claude Code to the version the run used" in one
               for one in answer["problems"])
    assert any("skip_e2e" in one for one in answer["problems"])
    # the empty string is no version either.
    answer = runner.tested([_artifact(tmp_path, "")], "9.9.9")
    assert answer["state"] == "differs"
    # a file of either name without the key is skipped (the story report).
    story_report = _artifact(tmp_path, None, name="report.json")
    answer = runner.tested([story_report], "9.9.9")
    assert answer["state"] == "unmeasured" and answer["found"] == []
    # a file that is no JSON object at all: unmeasured, never 0.
    broken = _artifact(tmp_path, "9.9.9")
    (broken / "job" / "run.json").write_text("{cut", encoding="utf-8")
    answer = runner.tested([broken], "9.9.9")
    assert answer["state"] == "unmeasured"
    # a file that parses but is no object -- [1, 2] -- sitting beside a
    # good one: unmeasured, exit 2, never equal (WR-origin-proof-8).
    mixed = tmp_path / "mixed"
    (mixed / "job").mkdir(parents=True)
    (mixed / "job" / "good.json").write_text(json.dumps({"claude_version": "9.9.9"}))
    good = mixed / "job" / "run.json"
    good.write_text("[1, 2]", encoding="utf-8")
    answer = runner.tested([mixed], "9.9.9")
    assert answer["state"] == "unmeasured" and answer["ok"] is False
    assert any("not a JSON object" in one for one in answer["problems"])
    from tests.e2e.origin import run as cli

    assert cli.main(["tested", "--artifacts", str(mixed)]) == 2


def test_tested_symlinked_directory(tmp_path):
    """A DIR reached through a symlink (a macOS /tmp) reads the same tree:
    the report inside is found and equal (WR-origin-proof-14)."""
    real = _artifact(tmp_path, "9.9.9")
    link = tmp_path / "through-a-link"
    link.symlink_to(real, target_is_directory=True)
    answer = runner.tested([link], "9.9.9")
    assert answer["state"] == "equal" and answer["ok"] is True


def test_tested_differential_over_generated_trees(tmp_path):
    """RP 5.4 (4): a second comparison, written from the table's sentences,
    over 200 generated trees; the states agree, and a tree with a
    non-object file, or no record at all, is unmeasured for both."""
    rng = random.Random(97)

    def second(files, constant):
        if not constant:
            return "unmeasured"
        values = []
        for one in files:
            if not isinstance(one, dict) or "claude_version" not in one:
                return "unmeasured"
            values.append(str(one["claude_version"]))
        if not values:
            return "unmeasured"
        if any(not runner.VERSION_RE.fullmatch(one) or one != constant for one in values):
            return "differs"
        return "equal"

    agreements = 0
    for index in range(200):
        tree = tmp_path / f"tree-{index}"
        (tree / "job").mkdir(parents=True)
        files = []
        for count in range(rng.randint(0, 3)):
            roll = rng.random()
            spot = tree / "job" / str(count)
            spot.mkdir(parents=True, exist_ok=True)
            if roll < 0.1:
                (spot / "run.json").write_text("[1, 2]", encoding="utf-8")
                files.append([1, 2])
            elif roll < 0.2:
                (spot / "run.json").write_text("{cut", encoding="utf-8")
                files.append(None)  # unparsable: the second judge stops too
            elif roll < 0.3:
                (spot / "run.json").write_text(
                    json.dumps({"tier": "cheap"}), encoding="utf-8")
            else:
                version = rng.choice(["9.9.9", "8.8.8", "", "nine"])
                (spot / "run.json").write_text(
                    json.dumps({"claude_version": version}), encoding="utf-8")
                files.append({"claude_version": version})
        constant = rng.choice(["9.9.9", ""])
        first = runner.tested([tree], constant)
        # The first judge's problems stand for the unparsable file the
        # second stops on: either way unmeasured.
        expected = "unmeasured" if any(one is None for one in files) else second(files, constant)
        assert first["state"] == expected, (first, expected)
        if first["state"] == expected:
            agreements += 1
    assert agreements == 200


def test_tested_on_a_tree_the_probe_wrote(tmp_path, monkeypatch, plain_dir):
    """A tree ``W.probe_tree`` wrote, the constant patched to its version,
    no ``claude`` on the PATH: exit 0 (WG5-proof-1). The product's own file
    is never rewritten: the constant is monkeypatched on the module
    (WR-origin-proof-9). The --dir the probe runs on is a plain one
    (WR-origin-proof-14)."""
    dest = plain_dir / "tree"
    world_mod.probe_tree(dest, version="9.9.9")
    report = json.loads((dest / "report.json").read_text(encoding="utf-8"))
    assert report["claude_version"] == "9.9.9"
    from vsdd.doctor import checks_origin

    checks_file = NEXT / "plugins" / "vsdd-factory" / "py" / "vsdd" / "doctor" / "checks_origin.py"
    before = checks_file.read_text(encoding="utf-8")
    monkeypatch.setattr(checks_origin, "TESTED_THROUGH", "9.9.9")
    answer = runner.tested([dest], "9.9.9")
    assert answer["state"] == "equal" and answer["ok"] is True
    # and the CLI, in process, with a PATH that holds no claude: the
    # product's file still reads exactly as it did.
    monkeypatch.setattr(os, "environ", {**os.environ, "PATH": "/usr/bin:/bin",
                                        "HOME": str(tmp_path)})
    from tests.e2e.origin import run as cli

    assert cli.main(["tested", "--artifacts", str(dest)]) == 0
    assert checks_file.read_text(encoding="utf-8") == before
    monkeypatch.undo()
    monkeypatch.setattr(checks_origin, "TESTED_THROUGH", checks_origin.TESTED_THROUGH)


def test_the_shipped_hooks_selftest_agrees():
    """The shipped plugin's own selftest confirms every gate, this tree
    included (ORCH-425 (c): the expected-failure mark is off where the
    test passes -- origin-refusals' step-results run_not_live case answers
    the shipped code on the joined tree). A mark that can pass
    unexpectedly would hide the selftest's next disagreement; the break
    row OD-SELFTEST-CASE holds the agreement instead."""
    home = Path(tempfile.mkdtemp(prefix="orn-selftest-"))
    try:
        done = subprocess.run(
            [str(NEXT / "plugins" / "vsdd-factory" / "bin" / "vsdd"), "hooks", "selftest"],
            capture_output=True, text=True, cwd=str(NEXT / "plugins" / "vsdd-factory"),
            env={**os.environ, "HOME": str(home), "CLAUDE_CONFIG_DIR": str(home)},
            timeout=120)
        assert done.returncode == 0, done.stdout[-400:]
        assert "FAIL" not in done.stdout, done.stdout[-400:]
    finally:
        shutil.rmtree(home, ignore_errors=True)


def test_the_smoke_interrupt_timer_is_signalled_after_main():
    """WR-origin-proof-F2-3, demonstrated in a child: e2e-smoke's
    ``test_interrupt`` arms a 2 s SIGTERM timer against a tier run that
    ends sooner here, so the signal lands after ``main`` restored the
    default handler and kills the pytest process (exit 143, no summary).
    The child is this test's process, so the death is observed, not
    suffered; it greens when the timer waits on the event."""
    done = subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
         "tests/unit/test_e2e_smoke_runner.py::test_interrupt"],
        capture_output=True, text=True, cwd=str(NEXT), timeout=240,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    assert done.returncode != 143, (
        "WR-origin-proof-F2-3: the 2 s SIGTERM landed after main returned "
        f"and killed pytest (exit 143); last output {done.stdout[-200:]!r}")


def test_the_world_outside_pytest_leaves_no_bytecode_in_the_copy(tmp_path):
    """widen-origin-proof-r4-C1-1: the driver starts the world through its
    shebang, without -B, and outside pytest nothing sets
    PYTHONDONTWRITEBYTECODE; the world imports the product's package
    (vsdd.hooks.workflow_manifest, by way of _records_off) from the plugin
    copy it is given -- and leaves no __pycache__ under that copy. The
    copy and the world stand in the tree's layout under tmp_path, and the
    copied world runs as the driver runs it: directly, by its shebang, in
    an environment stripped of the variable, on a call that reaches
    _records_off."""
    tree = tmp_path / "copy"
    (tree / "tests" / "unit").mkdir(parents=True)
    (tree / "plugins").mkdir()
    shutil.copytree(NEXT / "plugins" / "vsdd-factory" / "py",
                    tree / "plugins" / "vsdd-factory" / "py")
    copied = tree / "tests" / "unit" / "origin_proof_world.py"
    shutil.copyfile(WORLD, copied)
    copied.chmod(0o755)  # the shebang is the run: no -B, no variable
    world_json = tmp_path / "world.json"
    world_json.write_text(json.dumps({"version": "9.9.9", "acts": []}),
                          encoding="utf-8")
    env = {key: value for key, value in os.environ.items()
           if key not in ("PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX")}
    env.update(CLAUDE_CONFIG_DIR=str(tmp_path / "home"),
               ORIGIN_SLUG="orn-world-copy",
               ORIGIN_WORLD=str(world_json))
    done = subprocess.run(
        [str(copied), "-p", "hello", "--plugin-dir",
         str(tree / "plugins" / "vsdd-factory")],
        capture_output=True, text=True, cwd=str(tmp_path), env=env, timeout=120)
    assert done.returncode == 0, done.stdout + done.stderr
    # the run reached _records_off and its import of the copy's package.
    assert json.loads(done.stdout)["subtype"] == "success", done.stdout
    left = sorted(str(one.relative_to(tree / "plugins"))
                  for one in (tree / "plugins").rglob("__pycache__"))
    assert left == [], f"the world's import left bytecode in the copy: {left}"
