"""The close-out's last product round (co-final-product-179): two riders on
the release's last part, both ruled by the orchestrating session at 01:13 on
2026-12-07.

ORCH-752: the change log's day is the UTC day of the approval. ``Rel.day``
reads the first ten characters of the release decision's ``settled`` — a
UTC stamp — so a release approved late in the local evening west of
Greenwich is dated the UTC day. The same release's retrospective is named
with that same day once the release workflow's task hands the writer the
release's day: the method takes the day the task hands on, and until the
task carries it the writer names the report with its own date (the page's
named limit, co-final-product-179-C1-2). No line that computes the day
moves; the page says the day is the UTC day of the approval.

ORCH-786: in a single project the release's closure record holds
``release.done = {version, tag}`` beside its top-level ``version`` and
``tag`` — one form of the last part's write for both layouts, ratified;
the page says so.

Measured on the base 1d17eecf before the change (probe, 2026-12-07): with
``TZ=Etc/GMT+6`` and the decision settled ``2026-12-06T03:58:39Z`` the
change log heading reads ``## 1.3.0 - 2026-12-06`` (the local day at that
instant is 2026-12-05), ``release.done`` is written, and neither the page
sentence nor the method's hand-off stands.
"""

from __future__ import annotations

import os
import subprocess
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import pytest

from tests.design import design_path

from vsdd.gates import release as RL

from . import release_cmd_project as rcp

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
METHOD = PLUGIN / "methods" / "retrospective.md"

#: The approval the finding measured: 21:58:39 on 2026-12-05 by the machine's
#: clock at UTC-6, 2026-12-06T03:58:39Z as stored.
SETTLED = "2026-12-06T03:58:39Z"
UTC_DAY = "2026-12-06"
LOCAL_DAY = "2026-12-05"


def _git(root, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


@contextmanager
def tz_env(name: str):
    """The named zone for the body — TZ set and the C library told with
    ``tzset`` — then both back exactly as they were found: the environment's
    TZ restored (dropped when it was absent) and only then ``tzset``, so the
    C library's zone follows the environment back and nothing leaks past the
    body."""
    saved = os.environ.get("TZ")
    os.environ["TZ"] = name  # POSIX: Etc/GMT+6 is UTC-6
    time.tzset()
    try:
        yield
    finally:
        if saved is None:
            os.environ.pop("TZ", None)
        else:
            os.environ["TZ"] = saved
        time.tzset()


def _evening():
    """The body of the fixture ``utc_evening``: the machine at UTC-6 for the
    length of the test, restored after. A module generator, so that a test
    can drive the fixture's own body through its yield and its end."""
    with tz_env("Etc/GMT+6"):
        yield


#: The fixture itself, registered from the generator above (C2-1: the
#: fixture's restore is held by a test of its own, not only through tz_env).
utc_evening = pytest.fixture(name="utc_evening")(_evening)


def test_tz_env_restores_the_zone_it_found():
    """C1-1: the contextmanager behind utc_evening puts both the
    environment's TZ and the C library's zone back — a test that follows an
    evening run reads the zone it found, not the zone the evening set (the
    old fixture told the C library ``tzset`` while its TZ was still set, so
    every later test in the process read local time at UTC-6)."""
    before = (os.environ.get("TZ"), time.timezone, time.tzname)
    with tz_env("Etc/GMT+6"):
        inside = (os.environ.get("TZ"), time.timezone)
    after = (os.environ.get("TZ"), time.timezone, time.tzname)
    # the body ran under the evening zone: UTC-6, six hours west
    assert inside == ("Etc/GMT+6", 21600), inside
    assert after == before, (before, after)


def test_the_evening_fixture_restores_the_zone_it_found():
    """C2-1: the body of ``utc_evening`` itself, driven through its yield and
    its end as pytest drives a fixture, leaves the environment's TZ and the
    C library's zone exactly as it found them. With the first pass's body
    back (TZ set, ``tzset``, yield, ``tzset`` while TZ is still set) every
    other test of this file stays green and every later test of the process
    reads local time at UTC-6: this test is the one that fails."""
    # the fixture the evening test takes by its name is registered from this
    # very generator: another function put back at the name fails here
    assert utc_evening.__wrapped__ is _evening, utc_evening
    before = (os.environ.get("TZ"), time.timezone, time.tzname)
    body = _evening()
    next(body)
    inside = (os.environ.get("TZ"), time.timezone)
    with pytest.raises(StopIteration):
        next(body)
    after = (os.environ.get("TZ"), time.timezone, time.tzname)
    # the test's length ran under the evening zone: UTC-6, six hours west
    assert inside == ("Etc/GMT+6", 21600), inside
    assert after == before, (before, after)


def test_the_fixture_pytest_gives_as_utc_evening_restores_the_zone(request):
    """C2-1, the tie by the name: the fixture pytest gives under the name
    ``utc_evening`` — whatever it is registered from — leaves the zone as it
    found it. The check is registered as a finalizer BEFORE the fixture is
    asked for, so pytest runs it AFTER the fixture's own end (finalizers run
    last in, first out): a leaking fixture at that name ends this test in an
    error at its teardown, though the generator above is sound."""
    before = (os.environ.get("TZ"), time.timezone, time.tzname)

    def the_zone_is_as_found():
        after = (os.environ.get("TZ"), time.timezone, time.tzname)
        assert after == before, (before, after)

    request.addfinalizer(the_zone_is_as_found)
    request.getfixturevalue("utc_evening")
    # the named fixture is in force for the rest of this test: UTC-6
    assert (os.environ.get("TZ"), time.timezone) == ("Etc/GMT+6", 21600)


def _plant_settled(monkeypatch, ns):
    """Plant the ``settled`` stamp of the approval the finding measured:
    the real decision record keeps its status and digest, so the approval
    precondition measures as it does in the real run."""
    real_read = RL._decision_read
    qualified = f"release@{ns.cycle}"

    def read(root, name):
        record = dict(real_read(root, name) or {})
        if name == qualified:
            record["settled"] = SETTLED
        return record

    monkeypatch.setattr(RL, "_decision_read", read)


def test_change_logs_day_is_the_utc_day_of_the_approval(tmp_path, monkeypatch,
                                                        utc_evening):
    """ORCH-752, the product half: a release approved at 2026-12-06T03:58:39Z
    on a machine at UTC-6 (2026-12-05 21:58:39 local, late in the local
    evening) is dated 2026-12-06 in the change log — the UTC day, not the
    day the machine's local clock keeps."""
    ns = rcp.make(tmp_path)
    _plant_settled(monkeypatch, ns)
    answer = rcp.work(ns.root, ns.cycle, ns.run)
    assert answer["ok"] and answer["state"] == "published", answer

    release_commit = rcp.release_of(ns.root)["commit"]
    log = _git(ns.root, "show", f"{release_commit}:{rcp.CHANGELOG_MD}")
    head = next(line for line in log.splitlines() if line.startswith("## "))
    assert head == f"## 1.3.0 - {UTC_DAY}", head
    # the local day of that instant on this machine is the day before
    instant = datetime.fromisoformat(SETTLED.replace("Z", "+00:00"))
    assert instant.astimezone().date().isoformat() == LOCAL_DAY
    assert head != f"## 1.3.0 - {LOCAL_DAY}", head
    # Rel.day itself: the same day the heading carries
    from vsdd.config import load as _load

    rel = RL.Rel(ctx=rcp.job_of(ns.root, ns.run, ns.cycle),
                 config=_load(ns.root / ".factory" / "factory.toml"),
                 cycle=ns.cycle, run_id=ns.run, session="s")
    assert rel.day == UTC_DAY, rel.day


def test_the_retrospective_method_hands_the_writer_the_releases_day():
    """ORCH-752, the method half: the retrospective's file name takes the
    release's day — the UTC day of the release decision's ``settled`` —
    handed to the writer by the task; only a task that names no release day
    falls back to the writer's own date."""
    text = METHOD.read_text(encoding="utf-8")
    step4 = next(line for line in text.splitlines()
                 if line.startswith("4. Write the one report"))
    assert "the release's day" in step4, step4
    assert "the UTC day of the release decision's `settled`" in step4, step4
    assert "handed to you by the task" in step4, step4
    # the bare "today" rule is gone from the write step; the cap sentence's
    # "report of today's date" (another ruling's anchor) stays untouched
    assert "(today;" not in text, text[text.find("(today;"):][:120]
    assert "A report of today's date and your slug is your earlier attempt" in text


def test_the_release_page_says_the_day_is_utc_and_single_project_holds_done():
    """The page sentences of both rulings: the change log's day is the UTC
    day of the approval, with the retrospective's report named from that day
    only as the release workflow's task hands it — the writer's own date
    until the task carries it, the hand-off named as W7's limit
    (co-final-product-179-C1-2); and a single project's ``release`` table
    holds ``done`` too, the one form of the last part's write."""
    page = " ".join(
        design_path("commands/release.md").read_text(encoding="utf-8").split())
    assert "The change log's day is the UTC day of the approval" in page, page
    assert ("The retrospective's method names its report with that same day "
            "once the release workflow's task hands the writer the release's day") \
        in page, page
    assert ("until the task carries the day, the writer names the report "
            "with its own date") in page, page
    assert ("That hand-off is a named limit of this page, owned by W7 "
            "(co-final-product-179-C1-2)") in page, page
    assert "the closure's `release` table holds `done`" in page, page


def test_a_single_projects_release_closure_holds_done(tmp_path):
    """ORCH-786, the pin: in a single project the last part writes
    ``release.done = {version, tag}`` beside the closure's top-level
    ``version`` and ``tag`` — the ratified one form of the write."""
    ns = rcp.make(tmp_path)
    answer = rcp.work(ns.root, ns.cycle, ns.run)
    assert answer["ok"] and answer["state"] == "published", answer
    release = rcp.release_of(ns.root)
    assert release["done"] == {"version": "1.3.0", "tag": "v1.3.0"}, release
    closure = rcp.closure(ns.root)
    assert closure["version"] == "1.3.0" and closure["tag"] == "v1.3.0", closure
