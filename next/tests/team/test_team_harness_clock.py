"""The clock (plan team-harness 3.4, K16): every read the sitecustomize
shifts, a job worker, git's dates, the product's record, the refusals."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from tests.team.harness import B_SKEW, make_team

_PROBE = """
import datetime, json, time
now = time.time()
print(json.dumps({
    "time": now,
    "time_ns": time.time_ns(),
    "gmtime_now": time.gmtime(),
    "gmtime_zero": time.gmtime(0),
    "localtime": time.localtime(),
    "ctime": time.ctime(),
    "asctime": time.asctime(),
    "strftime": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "strftime_bare": time.strftime("%a %b %d %H:%M:%S %Y"),
    "dt_now": datetime.datetime.now().timestamp(),
    "dt_utcnow": datetime.datetime.utcnow().timestamp(),
    "dt_today": datetime.datetime.today().timestamp(),
    "date_today": datetime.datetime.combine(
        datetime.date.today(), datetime.time.min).timestamp(),
    "date_today_kind": type(datetime.date.today()).__name__,
    "is_dt_date": isinstance(datetime.datetime.now(), datetime.date),
    "is_date_instance": isinstance(datetime.date.today(), datetime.date),
    "is_now_date": isinstance(datetime.datetime.now().date(), datetime.date),
    "is_date_min": isinstance(datetime.date.min, datetime.date),
    "is_datetime_max": isinstance(datetime.datetime.max, datetime.date),
    "monotonic": time.monotonic(),
}))
"""

# A grandchild started the way gates.jobs._spawn_worker starts one: a Popen
# with no env= of its own and a session of its own, so the parent's
# environment — the clock path among it — is what the grandchild inherits.
_SPAWN = """
import subprocess, sys
grand = subprocess.Popen(
    [sys.executable, "-c", sys.argv[1]],
    start_new_session=True,
    stdin=subprocess.DEVNULL,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
)
out, err = grand.communicate(timeout=90)
print(out.decode(), end="")
"""


def _child(tmp_path: Path, skew: "int | None", isolated=False):
    team = make_team(tmp_path / f"t{skew}")
    env = dict(team.b.env())
    team.close()
    if skew is not None:
        env["TEAM_CLOCK_SKEW"] = str(skew)
    args = [sys.executable]
    if isolated:
        args.append("-I")
    args += ["-c", _PROBE]
    # the real-now window the child's readings must land in: taken before
    # and after the run, so the machine's load stretches the window instead
    # of breaking the measure (every wait is a wait for an event)
    before = time.time()
    done = subprocess.run(args, env=env, capture_output=True, text=True, timeout=60)
    after = time.time()
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout), before, after


def _behind(reading: float, skew: int, window, bound: float = 90.0) -> bool:
    before, after = window
    return (before + skew - bound) <= reading <= (after + skew + bound)


def _days_of_shifted_ends(before: float, after: float, skew: int):
    """The days the shifted clock's own ``date.today()`` may name for a run
    that spans the window: the local day of each end's moment carried by
    the shift — exactly the moment the shim answers (fix-team-hosted
    C1-3), so a DST change inside the span is covered where whole days
    subtracted from the unshifted day are not."""
    from datetime import date

    return (date.fromtimestamp(before + skew), date.fromtimestamp(after + skew))


_ZONE = "America/New_York"


def _zone_installed() -> bool:
    try:
        from zoneinfo import ZoneInfo

        ZoneInfo(_ZONE)
    except Exception:
        return False
    return True


# the shim measured as the finding measured it: time fixed at 1773028800
# (2026-03-09 00:00 in New York; the change came the night before), then
# the shim imported by hand over the fixed read
_MEASURED_SHIM_DAY = """
import time
time.time = lambda: 1773028800.0
import sitecustomize
import datetime
print(datetime.date.today().isoformat())
"""


@pytest.mark.parametrize("skew", [0, -10800, -172800])
def test_tk_covered(tmp_path: Path, skew: int):
    """K16: each read of 3.4 within the run's window less the skew;
    ``monotonic`` and ``gmtime(0)`` untouched; every instance check stays
    true with the clock loaded; the texts of ``ctime``, ``asctime`` and
    ``strftime`` parse to the shifted moment — ``strftime`` probed without
    a time argument too (WR-team-harness-7)."""
    import calendar
    from datetime import date, datetime

    # a naive utcnow's timestamp reads as local time; measure the reader's
    # own delta once, here in the runner's zone — and the zone itself, for
    # the texts, which are local words
    delta = datetime.now().timestamp() - datetime.utcnow().timestamp()
    zone = time.mktime(time.localtime()) - calendar.timegm(time.localtime())
    seen, before, after = _child(tmp_path, skew)
    window = (before, after)
    assert _behind(seen["time"], skew, window)
    assert _behind(seen["time_ns"] / 1_000_000_000, skew, window)
    assert _behind(seen["dt_now"], skew, window)
    assert _behind(seen["dt_utcnow"] + delta, skew, window)
    assert _behind(seen["dt_today"], skew, window)
    # date.today() is the midnight of the shifted day: one day of grace
    assert _behind(seen["date_today"], skew, window, bound=86400 + 90)
    if skew:
        # the day itself is the shim's: the cover of ORCH-211 answers
        # date.today() from the shifted clock on every Python the roster
        # names (up to 3.14 CPython follows the patched time.time, from
        # 3.15 it reads the real clock — the class read shows the shim's
        # own answer on every one of them)
        assert seen["date_today_kind"] == "_Date", seen["date_today_kind"]
    if skew % 86400 == 0:
        # a whole-day skew names exactly the shifted day: the child reads
        # its day at some instant of the run's window, and on a run that
        # crosses local midnight the two ends of the window name different
        # days, so the day of either end is accepted — the accepted day is
        # the local day of the shifted end itself, the shim's own answer,
        # a DST change inside the span included — the reading itself is
        # not loosened
        named = date.fromtimestamp(seen["date_today"])
        assert named in _days_of_shifted_ends(before, after, skew), (
            named, before, after,
        )
    assert _behind(time.mktime(tuple(seen["localtime"])), skew, window)
    assert _behind(calendar.timegm(tuple(seen["gmtime_now"])), skew, window)
    # untouched readers
    assert list(seen["gmtime_zero"][:3]) == [1970, 1, 1]
    assert seen["monotonic"] <= time.monotonic()
    # every instance is of the classes the datetime module itself ships
    # (WR-team-harness-10: a replaced date made isinstance false), the
    # class constants among them — the shim rebuilds date.min, date.max,
    # datetime.min and datetime.max on its own classes (ORCH-211)
    assert seen["is_dt_date"], "datetime.now() is no datetime.date"
    assert seen["is_date_instance"], "date.today() is no datetime.date"
    assert seen["is_now_date"], "now().date() is no datetime.date"
    assert seen["is_date_min"], "date.min is no datetime.date"
    assert seen["is_datetime_max"], "datetime.max is no datetime.date"
    # the texts parse to the shifted moment (second truncation: 1 s of
    # grace over the window's own bound)
    parsed_ctime = calendar.timegm(time.strptime(seen["ctime"], "%a %b %d %H:%M:%S %Y"))
    assert _behind(parsed_ctime + zone, skew, window, bound=91.0), seen["ctime"]
    parsed_asctime = calendar.timegm(time.strptime(seen["asctime"], "%a %b %d %H:%M:%S %Y"))
    assert _behind(parsed_asctime + zone, skew, window, bound=91.0), seen["asctime"]
    parsed_strftime = calendar.timegm(
        time.strptime(seen["strftime"], "%Y-%m-%dT%H:%M:%SZ")
    )
    assert _behind(parsed_strftime, skew, window, bound=91.0), seen["strftime"]
    # the call without a time argument reads the shifted local time, parsed
    # with the runner's zone as ctime is (WR-team-harness-7)
    parsed_bare = calendar.timegm(
        time.strptime(seen["strftime_bare"], "%a %b %d %H:%M:%S %Y")
    )
    assert _behind(parsed_bare + zone, skew, window, bound=91.0), seen["strftime_bare"]


@pytest.mark.skipif(
    not _zone_installed(),
    reason=f"the zone {_ZONE} is not installed on this machine",
)
def test_tk_whole_day_across_dst(tmp_path: Path):
    """The whole-day row measured across a DST change (fix-team-hosted
    C1-3): under New York, with the moment fixed at 1773028800 (2026-03-09
    00:00 EDT; the change came the night before) and a skew of -172800, the
    shim answers 2026-03-06, and the day is one the row's helper accepts —
    the calendar arithmetic of the old row answered 2026-03-07 and failed
    a correct shim."""
    from datetime import date

    saved = os.environ.get("TZ")
    os.environ["TZ"] = _ZONE
    time.tzset()
    try:
        env = {
            **os.environ,
            "PYTHONPATH": str(Path(__file__).resolve().parent / "clockpath"),
            "TEAM_CLOCK_SKEW": "-172800",
            "TZ": _ZONE,
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        done = subprocess.run(
            [sys.executable, "-S", "-c", _MEASURED_SHIM_DAY],
            env=env, capture_output=True, text=True, timeout=60,
        )
        assert done.returncode == 0, done.stderr
        named = date.fromisoformat(done.stdout.strip())
        moment = 1773028800.0
        assert named in _days_of_shifted_ends(moment, moment, -172800), named
    finally:
        if saved is None:
            os.environ.pop("TZ", None)
        else:
            os.environ["TZ"] = saved
        time.tzset()


def test_tk_zero_means_real(tmp_path: Path):
    """Skew 0 shifts nothing (3.4: unset or 0, nothing)."""
    seen, before, after = _child(tmp_path, 0)
    assert _behind(seen["time"], 0, (before, after))


def test_tk_worker(tmp_path: Path):
    """A grandchild started the way ``jobs._spawn_worker`` starts one — a
    ``Popen`` with no ``env=`` of its own and a session of its own —
    inherits the shift through its parent, and ``-I`` does not (T4)."""
    team = make_team(tmp_path / "whole")
    try:
        child_env = dict(team.b.env())
        before = time.time()
        inner = subprocess.run(
            [sys.executable, "-B", "-c", _SPAWN, _PROBE], env=child_env,
            capture_output=True, text=True, timeout=90,
        )
        after = time.time()
        assert inner.returncode == 0, inner.stderr
        seen = json.loads(inner.stdout)
        assert _behind(seen["time"], B_SKEW, (before, after)), (
            "the grandchild of B does not carry the shift"
        )
    finally:
        team.close()
    isolated_before = time.time()
    isolated = subprocess.run(
        [sys.executable, "-I", "-c", _PROBE],
        env=child_env, capture_output=True, text=True, timeout=90,
    )
    isolated_after = time.time()
    assert isolated.returncode == 0, isolated.stderr
    seen = json.loads(isolated.stdout)
    assert _behind(seen["time"], 0, (isolated_before, isolated_after)), (
        "-I leaves the real clock"
    )


def test_tk_git(tmp_path: Path):
    """The wrapper exports the shifted dates; a date the caller gave stands."""
    team = make_team(tmp_path)
    try:
        out = team.b.git("log", "-1", "--format=%ad|%cd")
        moment = time.time() + B_SKEW
        stamp = time.strftime("%Y", time.gmtime(moment))
        assert stamp in out, (out, stamp)
        given = team.b.git(
            "-c", "user.email=g@t", "-c", "user.name=G",
            "commit", "--allow-empty", "-qm", "dated",
            extra={
                "GIT_AUTHOR_DATE": "@1500000000 +0000",
                "GIT_COMMITTER_DATE": "@1500000000 +0000",
            },
        )
        assert given is not None
        exact = team.b.git("log", "-1", "--format=%ct")
        assert exact.strip().startswith("1500000000"), exact
    finally:
        team.close()


def test_tk_product(tmp_path: Path):
    """``created`` in B's record is three hours behind A's (spec PT)."""
    team = make_team(tmp_path / "clocked", team=True)
    try:
        team.require_records()
        a_at = team.a.record()["created"]
        b_at = team.b.record()["created"]

        def epoch(text: str) -> float:
            from datetime import datetime

            return datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()

        assert abs(epoch(b_at) - epoch(a_at) - B_SKEW) < 120
    finally:
        team.close()


def test_tk_refused(tmp_path: Path):
    """A skew above 0 exits 97; 0 and -60 do not (3.4, 5.1)."""
    for skew, expected in ((60, 97), (-60, 0), (0, 0)):
        team = make_team(tmp_path / f"r{skew}")
        try:
            done = subprocess.run(
                [sys.executable, "-B", "-c", "print('hello')"],
                env={**team.b.env(), "TEAM_CLOCK_SKEW": str(skew)},
                capture_output=True, text=True, timeout=60,
            )
            assert done.returncode == expected, done.stderr
            if expected == 97:
                assert "team-harness:" in done.stderr
            else:
                assert "hello" in done.stdout
        finally:
            team.close()
