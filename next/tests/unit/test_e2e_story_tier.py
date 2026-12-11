"""The tier command: the retry, the time window and the refusals, over a
stood-in driver (plan e2e-story.md 3.6; RE 3.4, 4.2).

The stood-in plays :func:`tests.e2e.run.main`: it writes the run record and
report a leg's try leaves behind and answers the queued exit code, so the
tests never start a session.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.e2e import tier

LEGS = ("plain", "boundary", "midstep", "pr", "ciwait", "gate11")


class StandIn:
    """The driver stood in: writes what a try leaves, answers the next code,
    and advances the stood-in clock when one is installed."""

    def __init__(self, monkeypatch, codes: list[int], *, failed=None, cause="timeout",
                 minutes_per_call: float | None = None):
        self.codes = list(codes)
        self.calls: list[list[str]] = []
        self.failed = failed or ["session_ended"]
        self.cause = cause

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
            record = {
                "cost_usd": 0.4,
                "attempts": [{"n": 1, "agent_starts": 4, "cost_usd": 0.4}],
            }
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
