"""The tier command: the retry, the time window and the refusals, over a
stood-in driver (plan e2e-story.md 3.6; RE 3.4, 4.2).

The stood-in plays :func:`tests.e2e.run.main`: it writes the run record and
report a leg's try leaves behind and answers the queued exit code, so the
tests never start a session.
"""

from __future__ import annotations

import json
import shlex
from pathlib import Path

import pytest

from tests.e2e import tier

LEGS = ("plain", "boundary", "midstep", "pr", "ciwait", "gate11")


class StandIn:
    """The driver stood in: writes what a try leaves, answers the next code,
    and advances the stood-in clock when one is installed."""

    def __init__(self, monkeypatch, codes: list[int], *, failed=None, cause="timeout",
                 minutes_per_call: float | None = None, timed_out: bool = False,
                 kill_fired: bool = False,
                 attempts: list[dict] | None = None,
                 attempts_by_call: list[list[dict]] | None = None):
        self.codes = list(codes)
        self.calls: list[list[str]] = []
        self.failed = failed or ["session_ended"]
        self.cause = cause
        self.timed_out = timed_out
        self.kill_fired = kill_fired
        # The attempt entries the run record holds, laid whole by a test
        # that needs them (the platform's run record's key among them);
        # the default is the one entry the driver leaves for one attempt.
        self.attempts = attempts
        # The attempt entries of each call in turn, for a test whose first
        # and second try leave different records; the last list stands for
        # every call behind it.
        self.attempts_by_call = attempts_by_call

        if minutes_per_call is not None:
            clock = {"now": 0.0}
            self.clock = clock
            monkeypatch.setattr(tier.time, "monotonic", lambda: clock["now"])

            def advance() -> None:
                clock["now"] += minutes_per_call * 60.0
        else:
            def advance() -> None:
                return None

        def fake(argv: list[str]) -> int:
            self.calls.append(list(argv))
            advance()
            run_dir = Path(argv[argv.index("--dir") + 1])
            run_dir.mkdir(parents=True, exist_ok=True)
            code = self.codes.pop(0) if len(self.codes) > 1 else self.codes[0]
            if self.attempts_by_call is not None:
                turn = min(len(self.calls), len(self.attempts_by_call)) - 1
                entries = [dict(one) for one in self.attempts_by_call[turn]]
            elif self.attempts is not None:
                entries = [dict(one) for one in self.attempts]
            else:
                entries = [{
                    "n": 1, "agent_starts": 4, "cost_usd": 0.4,
                    "timed_out": self.timed_out,
                }]
            record = {"cost_usd": 0.4, "attempts": entries}
            if self.kill_fired:
                (run_dir / "kill.json").write_text(json.dumps({
                    "kill": "midstep", "lock": [], "run_record": True,
                    "recorded": ["tests"], "trigger": "the point",
                }), encoding="utf-8")
            (run_dir / "run.json").write_text(json.dumps(record), encoding="utf-8")
            attempt = run_dir / "attempt-1"
            attempt.mkdir(parents=True, exist_ok=True)
            (attempt / "report.json").write_text(json.dumps({
                "ok": code == 0, "failed": [] if code == 0 else self.failed,
                "attempts": [{"n": 1, "cause": None if code == 0 else self.cause}],
            }), encoding="utf-8")
            return code

        monkeypatch.setattr(tier, "run_main", fake)


def test_a_leg_that_passes_runs_once(tmp_path, monkeypatch):
    stand_in = StandIn(monkeypatch, [0])
    code = tier.main(["--legs", "plain", "--out", str(tmp_path / "out"),
                      "--claude", "claude-bin"])
    assert code == 0
    assert len(stand_in.calls) == 1
    record = json.loads((tmp_path / "out" / "tier.json").read_text())
    assert record["ok"] is True
    assert [one["leg"] for one in record["legs"]] == ["plain"]
    try_record = record["legs"][0]["tries"][0]
    assert try_record["dir"] == str(tmp_path / "out" / "plain-1")
    assert try_record["exit"] == 0 and try_record["cost_usd"] == pytest.approx(0.4)
    assert try_record["agent_starts"] == 4
    # The driver's flags the tier passes through.
    assert "story" in stand_in.calls[0][0:2]
    assert "--tier" not in stand_in.calls[0]
    assert "--timeout" not in stand_in.calls[0]  # without --within no timeout is passed


def test_a_leg_that_fails_then_passes_runs_twice(tmp_path, monkeypatch):
    stand_in = StandIn(monkeypatch, [1, 0])
    code = tier.main(["--legs", "midstep", "--out", str(tmp_path / "out")])
    assert code == 0
    assert len(stand_in.calls) == 2
    assert stand_in.calls[0][stand_in.calls[0].index("--dir") + 1].endswith("midstep-1")
    assert stand_in.calls[1][stand_in.calls[1].index("--dir") + 1].endswith("midstep-2")
    record = json.loads((tmp_path / "out" / "tier.json").read_text())
    assert record["ok"] is True
    assert len(record["legs"][0]["tries"]) == 2


def test_a_leg_that_fails_twice_fails_the_tier(tmp_path, monkeypatch):
    StandIn(monkeypatch, [1, 1])
    code = tier.main(["--legs", "boundary", "--out", str(tmp_path / "out")])
    assert code == 1
    record = json.loads((tmp_path / "out" / "tier.json").read_text())
    assert record["ok"] is False
    tries = record["legs"][0]["tries"]
    assert len(tries) == 2 and all(one["exit"] == 1 for one in tries)


def test_a_refused_leg_is_not_retried(tmp_path, monkeypatch):
    StandIn(monkeypatch, [2])
    code = tier.main(["--legs", "pr", "--out", str(tmp_path / "out")])
    assert code == 2
    record = json.loads((tmp_path / "out" / "tier.json").read_text())
    assert len(record["legs"][0]["tries"]) == 1


def test_the_within_window_sizes_the_retry(tmp_path, monkeypatch):
    """RE 4.2's table, over a stood-in clock: a second try starts only when
    the time left covers two attempts, with the leg's own attempt limit;
    without `--within` no `--timeout` is passed."""
    # The plain leg at 26 minutes spent: 24 left, 24 needed -- it starts.
    stand_in = StandIn(monkeypatch, [1, 0], minutes_per_call=26.0)
    code = tier.main(["--legs", "plain", "--out", str(tmp_path / "plain26"),
                      "--within", "50"])
    assert code == 0
    assert len(stand_in.calls) == 2
    timeouts = [argv[argv.index("--timeout") + 1] for argv in stand_in.calls]
    assert timeouts == ["12", "12"], stand_in.calls

    # The plain leg at 27 minutes spent: 23 left -- the leg fails, no_time.
    stand_in = StandIn(monkeypatch, [1, 0], minutes_per_call=27.0)
    code = tier.main(["--legs", "plain", "--out", str(tmp_path / "plain27"),
                      "--within", "50"])
    assert code == 1
    assert len(stand_in.calls) == 1
    record = json.loads((tmp_path / "plain27" / "tier.json").read_text())
    last = record["legs"][0]["tries"][-1]
    assert last["cause"] == "no_time" and last["exit"] == 1

    # The gate11 leg at 2 minutes spent: 48 left, 48 needed -- it starts,
    # and the attempt limit is 24.
    stand_in = StandIn(monkeypatch, [1, 0], minutes_per_call=2.0)
    tier.main(["--legs", "gate11", "--out", str(tmp_path / "gate2"), "--within", "50"])
    timeouts = [argv[argv.index("--timeout") + 1] for argv in stand_in.calls]
    assert timeouts == ["24", "24"], stand_in.calls

    # The gate11 leg at 17 minutes spent: 33 left -- no second try.
    stand_in = StandIn(monkeypatch, [1, 0], minutes_per_call=17.0)
    tier.main(["--legs", "gate11", "--out", str(tmp_path / "gate17"), "--within", "50"])
    assert len(stand_in.calls) == 1

    # Without --within no --timeout is passed at all.
    stand_in = StandIn(monkeypatch, [1, 0])
    tier.main(["--legs", "plain", "--out", str(tmp_path / "untimed")])
    assert len(stand_in.calls) == 2
    for argv in stand_in.calls:
        assert "--timeout" not in argv


def test_the_window_cases_with_the_caller_s_flags(tmp_path, monkeypatch):
    """The window's cases as the first pass of ORCH-376 carried them, with
    the caller's own flags (`--attempt-minutes`,
    `--gate-attempt-minutes` for the gate) at the constants' values: the
    flags answer above the floor and the constants, and the landed test
    beside this one reads the same sizes with `--within` alone."""
    # The plain leg at 26 minutes spent: 24 left, 24 needed -- it starts.
    stand_in = StandIn(monkeypatch, [1, 0], minutes_per_call=26.0)
    code = tier.main(["--legs", "plain", "--out", str(tmp_path / "plain26"),
                      "--within", "50", "--attempt-minutes", "12"])
    assert code == 0
    assert len(stand_in.calls) == 2
    timeouts = [argv[argv.index("--timeout") + 1] for argv in stand_in.calls]
    assert timeouts == ["12", "12"], stand_in.calls

    # The plain leg at 27 minutes spent: 23 left -- the leg fails, no_time.
    stand_in = StandIn(monkeypatch, [1, 0], minutes_per_call=27.0)
    code = tier.main(["--legs", "plain", "--out", str(tmp_path / "plain27"),
                      "--within", "50", "--attempt-minutes", "12"])
    assert code == 1
    assert len(stand_in.calls) == 1
    record = json.loads((tmp_path / "plain27" / "tier.json").read_text())
    last = record["legs"][0]["tries"][-1]
    assert last["cause"] == "no_time" and last["exit"] == 1

    # The gate11 leg at 2 minutes spent: 48 left, 48 needed -- it starts,
    # and the attempt limit is 24.
    stand_in = StandIn(monkeypatch, [1, 0], minutes_per_call=2.0)
    tier.main(["--legs", "gate11", "--out", str(tmp_path / "gate2"),
               "--within", "50", "--gate-attempt-minutes", "24"])
    timeouts = [argv[argv.index("--timeout") + 1] for argv in stand_in.calls]
    assert timeouts == ["24", "24"], stand_in.calls

    # The gate11 leg at 17 minutes spent: 33 left -- no second try.
    stand_in = StandIn(monkeypatch, [1, 0], minutes_per_call=17.0)
    tier.main(["--legs", "gate11", "--out", str(tmp_path / "gate17"),
               "--within", "50", "--gate-attempt-minutes", "24"])
    assert len(stand_in.calls) == 1


def test_the_within_floor_is_the_probe_s_own_default(tmp_path, monkeypatch):
    """ORCH-376, the second pass's ruling: with `--within`, no flag and a
    tier named, an attempt's minutes are the larger of the constant and
    the story probe's own TIMEOUT_MINUTES for that tier -- 45 at the cheap
    tier, 120 at a tier the table does not name; gate11 sits on the same
    floor (the break rows PT2-orch376-floor-row and
    CFP482-floor-gated-on-the-tier-row). The floor is asked for by naming
    the tier; the hosted story job's call, which names neither tier nor
    flag, keeps the base's sizing."""
    # The plain leg at the cheap tier: the floor 45; try 1 spends 46
    # minutes, 94 are left and 90 are needed -- the second try starts.
    stand_in = StandIn(monkeypatch, [1, 0], minutes_per_call=46.0)
    code = tier.main(["--legs", "plain", "--out", str(tmp_path / "cheap"),
                      "--within", "140", "--tier", "cheap"])
    assert code == 0
    assert len(stand_in.calls) == 2
    timeouts = [argv[argv.index("--timeout") + 1] for argv in stand_in.calls]
    assert timeouts == ["45", "45"], stand_in.calls

    # A tier TIMEOUT_MINUTES does not name takes its "*" of 120.
    stand_in = StandIn(monkeypatch, [1, 0], minutes_per_call=130.0)
    code = tier.main(["--legs", "plain", "--out", str(tmp_path / "roster"),
                      "--within", "400", "--tier", "roster"])
    assert code == 0
    assert len(stand_in.calls) == 2
    timeouts = [argv[argv.index("--timeout") + 1] for argv in stand_in.calls]
    assert timeouts == ["120", "120"], stand_in.calls

    # gate11 on the same floor: 45, not 24.
    stand_in = StandIn(monkeypatch, [1, 0], minutes_per_call=46.0)
    code = tier.main(["--legs", "gate11", "--out", str(tmp_path / "gate"),
                      "--within", "140", "--tier", "cheap"])
    assert code == 0
    assert len(stand_in.calls) == 2
    timeouts = [argv[argv.index("--timeout") + 1] for argv in stand_in.calls]
    assert timeouts == ["45", "45"], stand_in.calls


def test_the_attempt_minutes_flag_sizes_the_attempts(tmp_path, monkeypatch):
    """ORCH-376: `--attempt-minutes` (`--gate-attempt-minutes` for gate11)
    takes the attempt's minutes from the caller, above the floor and the
    constants; the flag alone passes `--timeout` though no `--within` was
    given (the break row PT2-orch376-flag-row)."""
    # Above the floor: the caller's 60 minutes at the cheap tier.
    stand_in = StandIn(monkeypatch, [1, 0], minutes_per_call=61.0)
    code = tier.main(["--legs", "plain", "--out", str(tmp_path / "sixty"),
                      "--within", "190", "--attempt-minutes", "60"])
    assert code == 0
    assert len(stand_in.calls) == 2
    timeouts = [argv[argv.index("--timeout") + 1] for argv in stand_in.calls]
    assert timeouts == ["60", "60"], stand_in.calls

    # The flag alone, no --within: --timeout is passed all the same.
    stand_in = StandIn(monkeypatch, [1, 0])
    code = tier.main(["--legs", "plain", "--out", str(tmp_path / "alone"),
                      "--attempt-minutes", "9"])
    assert code == 0
    assert len(stand_in.calls) == 2
    timeouts = [argv[argv.index("--timeout") + 1] for argv in stand_in.calls]
    assert timeouts == ["9", "9"], stand_in.calls

    # The gate's own flag stands above the gate's floor.
    stand_in = StandIn(monkeypatch, [1, 0], minutes_per_call=2.0)
    code = tier.main(["--legs", "gate11", "--out", str(tmp_path / "gatem"),
                      "--within", "100", "--gate-attempt-minutes", "30"])
    assert code == 0
    assert len(stand_in.calls) == 2
    timeouts = [argv[argv.index("--timeout") + 1] for argv in stand_in.calls]
    assert timeouts == ["30", "30"], stand_in.calls


def test_a_timed_out_try_before_the_point_is_not_tried_again(tmp_path, monkeypatch):
    """ORCH-376: a first try whose every attempt ended timed out before the
    leg's point -- no kill fired in a kill leg -- is not tried again within
    the same call, and its cause reads `timeout_before_point`. The
    suppression is the caller's asking: the calls here ask, by the flag
    and by naming the tier (the second pass's ruling)."""
    stand_in = StandIn(monkeypatch, [1, 1], timed_out=True)
    code = tier.main(["--legs", "plain", "--out", str(tmp_path / "out"),
                      "--within", "50", "--attempt-minutes", "12"])
    assert code == 1
    assert len(stand_in.calls) == 1, stand_in.calls
    record = json.loads((tmp_path / "out" / "tier.json").read_text())
    only = record["legs"][0]["tries"]
    assert len(only) == 1 and only[-1]["cause"] == "timeout_before_point", record

    # A kill leg whose kill fired -- its point was reached -- is retried,
    # as the base retries it.
    stand_in = StandIn(monkeypatch, [1, 0], timed_out=True, kill_fired=True)
    code = tier.main(["--legs", "midstep", "--out", str(tmp_path / "fired"),
                      "--within", "100", "--tier", "cheap"])
    assert code == 0
    assert len(stand_in.calls) == 2, stand_in.calls
    record = json.loads((tmp_path / "fired" / "tier.json").read_text())
    tries = record["legs"][0]["tries"]
    assert tries[-1]["cause"] != "timeout_before_point", record


def test_a_try_whose_platform_record_stands_is_tried_again(tmp_path, monkeypatch):
    """ORCH-376: the finding's own marker, `no run record`, is read. Where
    the caller asks, a first try whose every attempt ended timed out still
    gets its second try when an attempt's entry carries the platform's run
    record -- the one key the probe writes only where records exist --
    and its cause is not `timeout_before_point` (the break row
    CFP482-record-unread-row). The record of ANY attempt is enough: a try
    of two attempts, both timed out, of which the first alone carries the
    key is tried again too (the break row CFP482-record-any-attempt-row)."""
    stand_in = StandIn(monkeypatch, [1, 0], timed_out=True,
                       attempts=[{"n": 1, "timed_out": True, "agent_count": 4}])
    code = tier.main(["--legs", "plain", "--out", str(tmp_path / "out"),
                      "--within", "50", "--attempt-minutes", "12"])
    assert code == 0
    assert len(stand_in.calls) == 2, stand_in.calls
    record = json.loads((tmp_path / "out" / "tier.json").read_text())
    first = record["legs"][0]["tries"][0]
    assert first["cause"] != "timeout_before_point", record

    # Two attempts, both timed out, the first alone carrying the key: the
    # platform was reached, so the try is tried again.
    stand_in = StandIn(monkeypatch, [1, 0],
                       attempts=[{"n": 1, "timed_out": True, "agent_count": 4},
                                 {"n": 2, "timed_out": True}])
    code = tier.main(["--legs", "plain", "--out", str(tmp_path / "two"),
                      "--within", "50", "--attempt-minutes", "12"])
    assert len(stand_in.calls) == 2, stand_in.calls
    assert code == 0
    record = json.loads((tmp_path / "two" / "tier.json").read_text())
    first = record["legs"][0]["tries"][0]
    assert first["cause"] != "timeout_before_point", record


def test_a_partly_timed_out_try_is_tried_again(tmp_path, monkeypatch):
    """ORCH-376: the suppression needs EVERY attempt timed out. A try of
    two attempts of which one did not time out, in a leg whose kill never
    fired, is tried again (the break row CFP482-any-not-all-attempts-row)."""
    stand_in = StandIn(monkeypatch, [1, 0],
                       attempts=[{"n": 1, "timed_out": False},
                                 {"n": 2, "timed_out": True}])
    code = tier.main(["--legs", "plain", "--out", str(tmp_path / "out"),
                      "--within", "50", "--attempt-minutes", "12"])
    assert code == 0
    assert len(stand_in.calls) == 2, stand_in.calls
    record = json.loads((tmp_path / "out" / "tier.json").read_text())
    first = record["legs"][0]["tries"][0]
    assert first["cause"] != "timeout_before_point", record


def test_the_base_call_retries_a_timed_out_first_try(tmp_path, monkeypatch):
    """ORCH-376, the second pass: only where a limit is passed is the
    second try ever withheld. A call with neither `--within` nor the leg's
    flag whose first try timed out before its point is tried again, and
    passes no `--timeout`, as on the base. This call asks for nothing
    either, so the ask clause alone would keep it: the limit clause's own
    row, CFP482-limit-unheard-row, is held by the tier-named call of the
    test below."""
    stand_in = StandIn(monkeypatch, [1, 0], timed_out=True)
    code = tier.main(["--legs", "plain", "--out", str(tmp_path / "out")])
    assert code == 0
    assert len(stand_in.calls) == 2, stand_in.calls
    for argv in stand_in.calls:
        assert "--timeout" not in argv
    record = json.loads((tmp_path / "out" / "tier.json").read_text())
    first = record["legs"][0]["tries"][0]
    assert first["cause"] != "timeout_before_point", record


def test_a_tier_named_with_no_limit_retries_a_timed_out_first_try(
        tmp_path, monkeypatch):
    """ORCH-376, the limit clause alone: naming a tier asks, but a call
    with neither `--within` nor the leg's flag passes no limit, and its
    first try whose every attempt timed out before the point is tried
    again -- two calls, no `--timeout` in either, the first try's cause
    not `timeout_before_point` (the break row CFP482-limit-unheard-row,
    which drops the limit clause alone and reads red at the count of
    calls)."""
    stand_in = StandIn(monkeypatch, [1, 0], timed_out=True)
    code = tier.main(["--legs", "plain", "--out", str(tmp_path / "out"),
                      "--tier", "cheap"])
    assert len(stand_in.calls) == 2, stand_in.calls
    for argv in stand_in.calls:
        assert "--timeout" not in argv
    assert code == 0
    record = json.loads((tmp_path / "out" / "tier.json").read_text())
    first = record["legs"][0]["tries"][0]
    assert first["cause"] != "timeout_before_point", record


def test_naming_a_tier_asks_for_the_suppression(tmp_path, monkeypatch):
    """ORCH-376, the tier half of the ask: the finding's own call,
    `--legs midstep,ciwait,gate11 --tier cheap --within 240`, over a clock
    that spends each try's window. Every try ends timed out before its
    point and no kill fires: one call a leg at the tier's 45 minutes, each
    cause `timeout_before_point` (the break row
    CFP482-tier-ask-unheard-row: with the flag alone asking, the timed-out
    tries are tried again into the same limit and the three calls read
    five)."""
    stand_in = StandIn(monkeypatch, [1, 1], timed_out=True,
                       minutes_per_call=45.0)
    code = tier.main(["--legs", "midstep,ciwait,gate11",
                      "--out", str(tmp_path / "out"),
                      "--tier", "cheap", "--within", "240"])
    assert len(stand_in.calls) == 3, stand_in.calls
    timeouts = [argv[argv.index("--timeout") + 1] for argv in stand_in.calls]
    assert timeouts == ["45", "45", "45"], stand_in.calls
    assert code == 1
    record = json.loads((tmp_path / "out" / "tier.json").read_text())
    for one in record["legs"]:
        assert len(one["tries"]) == 1, record
        assert one["tries"][0]["cause"] == "timeout_before_point", record


def test_a_second_try_keeps_its_own_cause(tmp_path, monkeypatch):
    """co-final-product-482-r2-C1-1: the suppression is the FIRST try's
    alone. In a call that asks, a first try that fails with no attempt
    timed out is tried again; where that second try fails with every
    attempt timed out it keeps the cause its own report named, `timeout`,
    and is not renamed `timeout_before_point` (the break row
    CFP482-first-try-alone-row)."""
    stand_in = StandIn(monkeypatch, [1, 1],
                       attempts_by_call=[[{"n": 1, "timed_out": False}],
                                         [{"n": 1, "timed_out": True}]])
    code = tier.main(["--legs", "plain", "--out", str(tmp_path / "out"),
                      "--within", "500", "--attempt-minutes", "12"])
    assert code == 1
    assert len(stand_in.calls) == 2, stand_in.calls
    record = json.loads((tmp_path / "out" / "tier.json").read_text())
    tries = record["legs"][0]["tries"]
    assert len(tries) == 2 and tries[1]["cause"] == "timeout", record


def test_the_suppression_leaves_a_passing_and_a_refused_try_alone(
        tmp_path, monkeypatch):
    """co-final-product-482-C1-2: the suppression of the second try, and
    its cause `timeout_before_point`, applies only to a first try that
    failed and was not refused. Where the caller asks, a passing try with
    every attempt timed out keeps the cause empty and a refused one keeps
    the cause its report named (the break row
    CFP482-exit-not-guarded-row)."""
    StandIn(monkeypatch, [0], timed_out=True)
    code = tier.main(["--legs", "plain", "--out", str(tmp_path / "passed"),
                      "--within", "50", "--attempt-minutes", "12"])
    assert code == 0
    record = json.loads((tmp_path / "passed" / "tier.json").read_text())
    first = record["legs"][0]["tries"][0]
    assert first["exit"] == 0 and first["cause"] == "", record

    StandIn(monkeypatch, [2], timed_out=True, cause="refused_at_the_door")
    code = tier.main(["--legs", "pr", "--out", str(tmp_path / "refused"),
                      "--within", "50", "--attempt-minutes", "12"])
    assert code == 2
    record = json.loads((tmp_path / "refused" / "tier.json").read_text())
    first = record["legs"][0]["tries"][0]
    assert first["exit"] == 2 and first["cause"] == "refused_at_the_door", record


def test_the_story_job_s_call_answers_as_the_base(tmp_path, monkeypatch):
    """co-final-product-482-C1-1 (ORCH-376): the words the story job of
    .github/workflows/e2e.yml types -- read from the workflow's own run
    line, never typed here -- name `--within 50` and neither a tier nor a
    flag; for them every story leg answers as the base answered: the
    window 12 (24 for gate11), a second try that starts at 26 minutes
    spent and not at 27 (gate11: at 2 and not at 3), and a first try whose
    every attempt timed out tried again, its cause not
    `timeout_before_point`. Of the team leg the window alone is pinned
    here, the base's 20 (ORCH-2407 stays open as numbered: one measured
    whole attempt took 20.6 minutes; the window's figure is the owner's,
    with the team proof's real leg). The break rows
    CFP482-floor-gated-on-the-tier-row and
    CFP482-suppression-gated-on-the-ask-row read red at this test."""
    words, legs_named = _story_job_call()

    assert "--within" in words and words[words.index("--within") + 1] == "50"
    assert "--tier" not in words
    assert "--attempt-minutes" not in words
    assert "--gate-attempt-minutes" not in words
    assert "team" in legs_named

    for leg in legs_named:
        if leg == "team":
            seen: list[list[str]] = []

            def fake(argv, seen=seen):
                seen.append(list(argv))
                run_dir = Path(argv[argv.index("--dir") + 1])
                run_dir.mkdir(parents=True, exist_ok=True)
                (run_dir / "run.json").write_text(
                    json.dumps({"cost_usd": 0.0}), encoding="utf-8")
                attempt = run_dir / "attempt-1"
                attempt.mkdir(exist_ok=True)
                (attempt / "report.json").write_text(
                    json.dumps({"ok": True, "failed": [],
                                "attempts": [{"cause": None}]}),
                    encoding="utf-8")
                return 0

            from tests.e2e import team_run
            monkeypatch.setattr(team_run, "main", fake)
            assert tier.main(_filled(words, leg, tmp_path, "team")) == 0
            assert seen[0][seen[0].index("--timeout") + 1] == "20", seen
            continue

        # At 26 minutes spent the second try starts (gate11: at 2), and
        # the window is the base's: 12 minutes an attempt, 24 for the gate.
        stand_in = StandIn(monkeypatch, [1, 0],
                           minutes_per_call=2.0 if leg == "gate11" else 26.0)
        assert tier.main(_filled(words, leg, tmp_path, "window")) == 0, leg
        timeouts = [one[one.index("--timeout") + 1] for one in stand_in.calls]
        assert timeouts == (["24", "24"] if leg == "gate11" else ["12", "12"]), leg

        # At 27 (gate11: 3) it does not: the leg fails, no_time.
        stand_in = StandIn(monkeypatch, [1, 0],
                           minutes_per_call=3.0 if leg == "gate11" else 27.0)
        assert tier.main(_filled(words, leg, tmp_path, "late")) == 1, leg
        assert len(stand_in.calls) == 1, leg

        # A first try whose every attempt timed out is tried again, its
        # cause not the suppression's.
        stand_in = StandIn(monkeypatch, [1, 0], timed_out=True)
        assert tier.main(_filled(words, leg, tmp_path, "timed")) == 0, leg
        assert len(stand_in.calls) == 2, (leg, stand_in.calls)
        record = json.loads(
            (tmp_path / f"{leg}-timed" / "tier.json").read_text())
        first = record["legs"][0]["tries"][0]
        assert first["cause"] != "timeout_before_point", (leg, record)


def _story_job_call() -> tuple[list[str], list[str]]:
    """The words behind ``tests/e2e/tier.py`` in the story job's run line
    of .github/workflows/e2e.yml, and the legs of the job's matrix. What
    cannot be read as expected raises: the test fails, it does not skip."""
    path = (Path(tier.__file__).resolve().parents[2]
            / ".github" / "workflows" / "e2e.yml")
    story = path.read_text(encoding="utf-8").split("  smoke-macos:")[0]
    matrix_line = next(line for line in story.splitlines()
                       if line.strip().startswith("leg: ["))
    legs_named = [one.strip() for one in
                  matrix_line.split("[", 1)[1].rstrip("]").split(",")]
    run_line = next(line for line in story.splitlines()
                    if "tests/e2e/tier.py" in line)
    words = shlex.split(run_line.split("tests/e2e/tier.py", 1)[1])
    return words, legs_named


def _filled(words: list[str], leg: str, tmp_path: Path, run: str) -> list[str]:
    """The job's words with the matrix leg filled in and the job's `--out`
    replaced by the test's own folder, one empty folder a play."""
    argv = []
    for one in words:
        if "matrix.leg" in one:
            argv.append(leg)
        elif "$HOME" in one or "vsdd-e2e" in one:
            argv.append(str(tmp_path / f"{leg}-{run}"))
        else:
            argv.append(one)
    return argv


def test_the_team_leg_s_window_is_the_base_s_twenty(tmp_path, monkeypatch):
    """ORCH-2407 stays open as numbered: the team leg's attempt window is
    the base's 20 minutes (one measured whole attempt took 20.6; the
    window's figure is the owner's, with the team proof's real leg), and
    the tier passes it to the team's driver under `--within`."""
    from tests.e2e import legs as legs_module
    from tests.e2e import team_run

    assert legs_module.MINUTES["team"] == 20

    seen: list[list[str]] = []

    def fake(argv):
        seen.append(list(argv))
        run_dir = Path(argv[argv.index("--dir") + 1])
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / "run.json").write_text(json.dumps({"cost_usd": 0.0}), encoding="utf-8")
        attempt = run_dir / "attempt-1"
        attempt.mkdir(exist_ok=True)
        (attempt / "report.json").write_text(
            json.dumps({"ok": True, "failed": [], "attempts": [{"cause": None}]}),
            encoding="utf-8",
        )
        return 0

    monkeypatch.setattr(team_run, "main", fake)
    code = tier.main(["--legs", "team", "--out", str(tmp_path / "team"),
                      "--within", "65"])
    assert code == 0
    assert seen[0][seen[0].index("--timeout") + 1] == "20", seen


def test_the_default_out_lies_under_the_cache(tmp_path, monkeypatch):
    """With HOME a temporary directory and no --out, the tier's directory is
    made under `$HOME/.cache/vsdd-factory/e2e/` and its name begins
    `tier-` (PR3-1)."""
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    (tmp_path / "home").mkdir()
    StandIn(monkeypatch, [0])
    code = tier.main(["--legs", "plain"])
    assert code == 0
    made = list((tmp_path / "home" / ".cache" / "vsdd-factory" / "e2e").iterdir())
    assert len(made) == 1 and made[0].name.startswith("tier-"), made


def test_tier_refusals(tmp_path, monkeypatch):
    """Row 9: an unknown leg (`conformance` among them), a used --out."""
    StandIn(monkeypatch, [0])
    code, _ = _capture(tier.main, ["--legs", "conformance", "--out", str(tmp_path / "a")])
    assert code == 2
    code, _ = _capture(tier.main, ["--legs", "nosuch"])
    assert code == 2

    used = tmp_path / "used"
    used.mkdir()
    (used / "taken.txt").write_text("x", encoding="utf-8")
    code, out = _capture(tier.main, ["--legs", "plain", "--out", str(used)])
    assert code == 2 and "not empty" in out and "--legs" in out, out
    assert not (used / "tier.json").exists()


def test_list_legs_matches_the_built_legs(capsys):
    """`--list-legs` prints the built legs, one a line: what `legs.LEGS`
    holds, the six plan legs among them. It never pins the whole list -- a
    later unit's leg (origin-proof's conformance job) appends itself
    (WR-e2e-story-18)."""
    assert tier.main(["--list-legs"]) == 0
    printed = capsys.readouterr().out.split()
    from tests.e2e import legs as legs_module

    assert tuple(printed) == legs_module.LEGS
    for leg in LEGS:
        assert leg in printed, leg


def _capture(fn, argv) -> tuple[int, str]:
    import contextlib
    import io

    out_io, err_io = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out_io), contextlib.redirect_stderr(err_io):
        code = fn(argv)
    return code, out_io.getvalue() + err_io.getvalue()


def test_flags_and_leg_of_round_trip():
    """FLAGS and leg_of are one mapping read both ways (WR-e2e-story-21):
    every built leg's flags parse to values that name the same leg, and the
    empty set names no leg."""
    from types import SimpleNamespace

    from tests.e2e import legs as legs_module

    for leg in legs_module.LEGS:
        if leg in legs_module.RUNNERS:
            continue  # U1: a runner leg rides no flag set; the tier names it
        values = legs_module._flags_values(leg)
        assert legs_module.leg_of(**legs_module.values_of(SimpleNamespace(**values))) == leg, leg
    assert legs_module.leg_of() == ""
