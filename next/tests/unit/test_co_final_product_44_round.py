"""The close-out round co-final-product-44's own tests.

One entry, fix-feature-baseline-C2-1: two openers stored no baseline at a
cycle's opening — ``state/surveys/brief.py`` (the product cycle a brief
opens) and ``delivery/newfix.py::_maintain_cycle`` (both ``cycle_open``
calls of the maintenance cycle). ``state/cycles.py::cycle_open`` defaults
``baseline=""``, and ``gates/baseline.py::load`` answers ``None`` for an
empty name, so on a project with a standing ingest record the green and
wave gates of such a cycle ran strict, and the verify survey answered
scope ``full`` and ``first_release`` true where ``workflows/verify.md``
says delta.

Measured on the base, commit f2ccd35e, 2026-12-06, scratch projects on a
standing ingest, word for word: ``baseline_of`` answers ``'ingest'``; the
brief-opened product cycle's record stores ``''`` and ``BL.load`` answers
``None`` for it; the control, the feature survey's own opening, stores
``'ingest'`` and ``BL.load`` serves the record.

Both openers therefore store ``baseline=baseline_of(root)`` — the name the
feature survey stores, as ``state/surveys/feature.py::survey_begin``
already does — and read it before anything is written, so a standing
record that cannot serve refuses with a typed line instead of a crash
(co-final-product-44-C1-1). The maintenance opener's half was reverted
when it turned the landed test
``tests/unit/test_flags_duties_real.py::test_rl_removal_human`` red, and
is made again under the further-pass ruling of 2026-12-06 08:51: the
landed assertion takes the gate's own line in and stays an exact list.
The breaks that guard both openers live in
``co_final_product_44_breaks.json`` beside this file.

The close-out round co-final-product-101 adds to this file (ORCH-934,
ORCH-935, 2026-12-06): both openers' one read of ``baseline_of`` catches the
store's own error class beside ``BaselineError``, so a standing record the
store cannot read — it does not parse, is empty, cannot be read, is a
folder — answers the typed line with exit 1 and nothing written, where it
crashed with the exit-2 internal error; and the typed line carries one
closing clause, the same at the line's four seats
(``state/preconditions.py::baseline_line``), naming the record the error
is about and the step that restores its file from the state folder's own
history — played here word for word: after it, the same command opens the
cycle. Where the state folder's history holds no copy of the record the
clause says so and names no checkout, and the verify survey's own request
step answers the typed line, its read kept in the context for
``scope`` to reuse.

The further pass co-final-product-101-r2 (2026-12-06, the line's last
round) judges the named step by what it would do: the checkout is named
for a file only where the working copy cannot serve and the index's copy
judges sound — where the damage was committed (a flush, ``vsdd status
--fix``), the line names no checkout and names the history's listing, a
command that changes nothing; the record of a ``BaselineError`` is the
standing closure's summary and its pages, and a file whose working copy
passes its own check is never named, so a summary's uncommitted change
that passes stands; where the summary and its pages each pass their own
check and do not agree, no step is named. The path the store's error
names is read against the project's own state folder, so a project kept
under a folder named ``.factory`` hears its own record; the line says
that each named step runs from the project's root; one helper builds the
whole line at every seat and keeps the clause whole inside the 600
characters the workflow scripts cut at; the verify checkpoint is pinned
as the line's fifth reader; and ``scope`` reads the request step's
``first_release`` alone — its own read of the standing record was
reached by no path of the product.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
from pathlib import Path

import pytest

from tests.unit import survey_plan_project as spp
from tests.unit.test_fix_feature_baseline_resurvey import (
    _evolve_specification,
    _project,
)

#: The record's file under the state folder, the one the four seats'
#: errors are about in this file's worlds, and the clauses that name the
#: step for it — ``state/preconditions.py::baseline_line`` builds them;
#: the tests here pin them by their own words. A named command carries
#: the words that say where it is run (ORCH-1005): from the project's
#: root.
_INGEST_RECORD = "cycles/_standing/units/ingest.json"

_RUNS_FROM = "from the project's root: "


def _restores(record: str) -> str:
    """The clause that names the file's checkout from the index (the
    ruling (L6) of co-final-product-101-r3: the words say what the step
    puts back — the file's last flushed copy, a sound change made in that
    file before the damage and not flushed going with it)."""
    return (f"; restore {record} to its last flushed copy: "
            f"{_RUNS_FROM}git -C .factory checkout -- {record}")


def _lists_history(record: str) -> str:
    """The clause that names the file's history — no checkout, the index's
    copy being the damaged one."""
    return (f"; the newest copy of {record} in the state folder's history "
            "is the damaged one: repair the record's file where it stands"
            f"; {_RUNS_FROM}git -C .factory log --oneline -- {record}")


_RESTORES_INGEST = _restores(_INGEST_RECORD)

#: The clause where the index's copy cannot serve either — a record whose
#: damage the flush or ``vsdd status --fix`` committed: no checkout is
#: named (the step would restore the damaged copy), the history's listing
#: is (ORCH-935, the r2 ruling N1).
_LISTS_INGEST_HISTORY = _lists_history(_INGEST_RECORD)

#: The clause where the history never held the record — no flush after it
#: was written: no checkout is named (ORCH-935 part 2).
_NO_COPY_INGEST = (
    f"; the state folder's history holds no copy of {_INGEST_RECORD}: "
    "repair the record's file where it stands"
)

#: The count's words where no checkout is named — the words the ruling
#: co-final-product-101-r3-C1-3 gives: the next run names the rest only
#: once the named files are repaired, no naming promised of a line that
#: names no step.
_AWAIT_REPAIR = ("; the next run names the rest once the named files "
                 "are repaired")


def _damage_standing_record(root, how: str) -> None:
    """The standing ingest record damaged in place: ``how`` is ``notjson``,
    ``empty``, ``mode000`` or ``directory`` — the four forms of the
    ORCH-934 walk."""
    from vsdd.state.cycles import STANDING

    path = root / ".factory" / "cycles" / STANDING / "units" / "ingest.json"
    if how == "notjson":
        path.write_text("{ not json", encoding="utf-8")
    elif how == "empty":
        path.write_text("", encoding="utf-8")
    elif how == "mode000":
        path.chmod(0)
    elif how == "directory":
        path.unlink()
        path.mkdir()
    else:
        raise AssertionError(how)


def _run_the_named_remedy(root, line: str) -> None:
    """The typed line's own words, carried out: the command the line names
    after ``from the project's root: ``, token for token (ORCH-935 part 3,
    the r2 ruling N4 for the words) — nothing else. Where files are left
    for the next run the count's words follow the command after ``; ``
    (the ruling (L4)) and are not part of it. A line that names no
    command after the words plays nothing, which is what the remedy tests
    read on the breaks."""
    from tests.unit.state_fixtures import git_env

    marker = _RUNS_FROM
    assert marker in line, line
    command = shlex.split(
        line[line.rindex(marker) + len(marker):].split("; ")[0])
    done = subprocess.run(
        command, cwd=root, capture_output=True, text=True, env=git_env(),
    )
    assert done.returncode == 0, done.stderr or done.stdout


def test_the_openers_store_the_standing_baseline(tmp_path):
    """The brief opener and the maintain opener store the name
    ``baseline_of`` gives — ``'ingest'`` on a standing ingest — and
    ``BL.load`` serves the standing record to them; on a released root the
    openers store the release tag."""
    from vsdd.delivery.newfix import _maintain_cycle
    from vsdd.gates.baseline import load as bl_load
    from vsdd.state.cycles import cycle_read
    from vsdd.state.surveys.brief import open_brief
    from vsdd.state.surveys.feature import baseline_of

    # the product cycle, opened as brief.py opens it
    root = _project(tmp_path / "brief")
    assert baseline_of(root) == "ingest"
    spp.open_brief_file(root)
    result = open_brief(root)
    assert result["ok"] is True, result
    record = cycle_read(root, str(result["cycle"])) or {}
    assert record.get("baseline") == "ingest", record
    served = bl_load(root, str(result["cycle"]))
    assert served is not None, record
    assert served.name == "ingest", served

    # the maintenance cycle, opened as newfix.py opens it: the fresh
    # request is written and the cycle stores the standing name
    root = _project(tmp_path / "maintain")
    cyc, err = _maintain_cycle(root, "r-cfp44-maintain")
    assert err == "", err
    record = cycle_read(root, cyc) or {}
    assert record.get("kind") == "maintenance", record
    assert record.get("baseline") == "ingest", record
    served = bl_load(root, cyc)
    assert served is not None, record
    assert served.name == "ingest", served

    # a released root: the tag is what is stored, the feature survey's name
    root = _project(tmp_path / "released", release=True)
    assert baseline_of(root) == "v1.2.0"
    spp.open_brief_file(root)
    result = open_brief(root)
    assert result["ok"] is True, result
    record = cycle_read(root, str(result["cycle"])) or {}
    assert record.get("baseline") == "v1.2.0", record

    root = _project(tmp_path / "maintain-release", release=True)
    cyc, err = _maintain_cycle(root, "r-cfp44-release")
    assert err == "", err
    record = cycle_read(root, cyc) or {}
    assert record.get("baseline") == "v1.2.0", record


def test_the_found_again_request_stores_the_baseline(tmp_path):
    """The kill between the request and the cycle: the opener finds the
    request again by its title, opens the cycle, and that cycle stores the
    standing baseline too."""
    from vsdd.delivery.newfix import _maintain_cycle
    from vsdd.gates.baseline import load as bl_load
    from vsdd.state import requests
    from vsdd.state.cycles import cycle_read

    root = _project(tmp_path)
    written = requests.request_new(
        root, title="Maintenance fixes of run r-cfp44-again",
        body="Written before the kill.")
    cyc, err = _maintain_cycle(root, "r-cfp44-again")
    assert err == "", err
    record = cycle_read(root, cyc) or {}
    assert record.get("request") == written.get("id"), record
    assert record.get("baseline") == "ingest", record
    assert bl_load(root, cyc) is not None, record


def test_a_brief_opened_product_cycle_on_a_standing_ingest_verifies_delta(tmp_path):
    """The finding's own walk, through the real ``vsdd survey verify
    --json``: a brief-opened product cycle on a standing ingest, its plan
    closed, the specification really changed and ``spec@<cycle>`` approved
    over the new set, answers scope ``delta`` and ``first_release``
    false."""
    from vsdd.state.cycles import closure_update
    from vsdd.state.surveys.brief import open_brief

    root = _project(tmp_path)
    spp.open_brief_file(root)
    result = open_brief(root)
    assert result["ok"] is True, result
    cyc = str(result["cycle"])
    closure_update(root, cyc, "plan", "",
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-11-25T08:00:00Z"}))
    _evolve_specification(root)
    spp.approve_spec(root, cycle=cyc)

    code, out, _err = spp.vsdd(root, "survey", "verify", "--json",
                               key=spp.caller_key(root, session="sess-cfp44"),
                               tmp=tmp_path)
    data = json.loads(out)
    assert code == 0, data
    assert data["cycle"] == cyc, data
    assert data["config"]["frame"]["first_release"] is False, data["config"]["frame"]
    assert data["scope"] == "delta", data


def test_a_corrupt_standing_record_refuses_the_brief_with_a_typed_line(tmp_path):
    """A standing record whose parts are misshaped: the brief opener
    refuses with the typed line, before anything is written — no cycle
    directory — and the real ``vsdd checkpoint brief --json`` answers
    exit 1, not the exit-2 internal error (co-final-product-44-C1-1)."""
    from vsdd.state.cycles import STANDING, closure_update, cycles_dir
    from vsdd.state.surveys.brief import open_brief

    root = _project(tmp_path)
    spp.open_brief_file(root)

    def corrupt(record):
        record["baseline"]["parts"] = "misshaped"

    closure_update(root, STANDING, "ingest", "", corrupt)
    result = open_brief(root)
    assert result["ok"] is False, result
    # the whole line, pinned word for word: the typed line's beginning the
    # first round landed, with co-final-product-101's closing clause — the
    # record's file named, the history here never having held it (no flush
    # in this world), so no checkout is named
    assert result["error"] == (
        "the baseline cannot be judged: the baseline summary: $: value "
        "matches 0 of the 2 oneOf branches; exactly one must match"
        f"{_NO_COPY_INGEST}"
    ), result
    # nothing was written before the refusal: no cycle but the standing one
    assert sorted(one.name for one in cycles_dir(root).glob("*")) == [STANDING]

    code, out, _err = spp.vsdd(root, "checkpoint", "brief", "--json",
                               key=spp.caller_key(root, session="sess-cfp44"),
                               tmp=tmp_path)
    assert code == 1, out
    data = json.loads(out)
    assert data["ok"] is False, data
    assert data["error"] == result["error"], data
    assert sorted(one.name for one in cycles_dir(root).glob("*")) == [STANDING]


def test_a_corrupt_standing_record_refuses_the_maintain_command(tmp_path):
    """A standing record whose parts are misshaped: the real
    ``vsdd story new-fix --maintain`` answers exit 1 with the typed line,
    and neither a request file nor a cycle directory is written — the
    baseline is read before anything is written (fix-feature-baseline-
    C2-1)."""
    from tests.unit import delivery_governed_fixtures as gf
    from tests.unit import wf_maintain_project as wfmp
    from tests.unit.test_fix_feature_baseline_resurvey import (
        _seed_specification,
        _standing_ingest,
    )
    from vsdd.state.cycles import STANDING, closure_update, cycles_dir
    from vsdd.state.requests import requests_list

    root = wfmp.make(tmp_path, product_cycle=False)
    _seed_specification(root)
    _standing_ingest(root)

    def corrupt(record):
        record["baseline"]["parts"] = "misshaped"

    closure_update(root, STANDING, "ingest", "", corrupt)
    # the run is begun in the standing cycle, the cycle a kill-free run
    # goes on in (the co-final-product-101 round's K3; the name it had —
    # "maint-1" — named a cycle that does not exist)
    run = gf.make_run(root, workflow="maintain", cycle=STANDING)
    gf.store_sweep_step(root, run, "sweep-a", "audit",
                        [gf.finding("audit:1", owner="devops")], ["audit:1"])
    code, out, _err = spp.vsdd(root, "story", "new-fix", "--maintain",
                               "--run", run, "--json",
                               key=spp.caller_key(root, session="sess-cfp44"),
                               tmp=tmp_path)
    assert code == 1, out
    data = json.loads(out)
    assert data["ok"] is False, data
    # the whole line, pinned word for word: the typed line's beginning the
    # first round landed, with co-final-product-101's closing clause — the
    # record's file named, the history here never having held it (no flush
    # in this world), so no checkout is named
    assert data["error"] == (
        "the baseline cannot be judged: the baseline summary: $: value "
        "matches 0 of the 2 oneOf branches; exactly one must match"
        f"{_NO_COPY_INGEST}"
    ), data
    # nothing was written: no request file and no cycle directory
    assert requests_list(root) == [], data
    assert sorted(one.name for one in cycles_dir(root).glob("*")) == [STANDING]


def test_without_a_baseline_record_every_opener_stores_empty(tmp_path):
    """The bound: on a project with no ingest, no import and no release,
    the brief opener and the maintain opener store ``''`` as before and
    ``BL.load`` answers ``None``."""
    from vsdd.delivery.newfix import _maintain_cycle
    from vsdd.gates.baseline import load as bl_load
    from vsdd.state.cycles import cycle_read
    from vsdd.state.surveys.brief import open_brief
    from vsdd.state.surveys.feature import baseline_of

    root = _project(tmp_path / "bare-brief", standing=False)
    assert baseline_of(root) == ""
    spp.open_brief_file(root)
    result = open_brief(root)
    assert result["ok"] is True, result
    record = cycle_read(root, str(result["cycle"])) or {}
    assert record.get("kind") == "product", record
    assert record.get("baseline") == "", record
    assert bl_load(root, str(result["cycle"])) is None

    root = _project(tmp_path / "bare-maintain", standing=False)
    cyc, err = _maintain_cycle(root, "r-cfp44-bare")
    assert err == "", err
    record = cycle_read(root, cyc) or {}
    assert record.get("baseline") == "", record
    assert bl_load(root, cyc) is None


# ------------------------------------------------- ORCH-934: the crash -------
#
# A standing record the store cannot read left both openers with the
# exit-2 internal error, where the base opened the cycle and where the
# feature survey answered the typed line. Measured on the round's base
# a085928a, 2026-12-06, through the two real commands, all four forms:
# exit 2, 'internal error: StoreCorrupt: ...', and nothing written.


@pytest.mark.parametrize("how", [
    "notjson", "empty", "directory",
    pytest.param("mode000", marks=pytest.mark.skipif(
        os.geteuid() == 0, reason="root reads every file")),
])
def test_a_standing_record_the_store_cannot_read_refuses_the_brief(
        tmp_path, how):
    """A standing record the store cannot read — it does not parse, is
    empty, cannot be read (mode 000), is a folder — refuses the brief
    opener with the typed line, exit 1, and nothing is written, no cycle
    but the standing one (ORCH-934)."""
    from vsdd.state.cycles import STANDING, cycles_dir
    from vsdd.state.surveys.brief import open_brief

    root = _project(tmp_path / f"brief-{how}")
    spp.open_brief_file(root)
    _damage_standing_record(root, how)
    result = open_brief(root)
    assert result["ok"] is False, result
    assert result["error"].startswith("the baseline cannot be judged: "), result
    # the history never held the record in this world (no flush): the
    # clause says so and names no checkout (ORCH-935 part 2)
    assert result["error"].endswith(_NO_COPY_INGEST), result
    # nothing was written before the refusal: no cycle but the standing one
    assert sorted(one.name for one in cycles_dir(root).glob("*")) == [STANDING]

    code, out, _err = spp.vsdd(root, "checkpoint", "brief", "--json",
                               key=spp.caller_key(root, session="sess-cfp44"),
                               tmp=tmp_path)
    assert code == 1, out
    data = json.loads(out)
    assert data["ok"] is False, data
    assert data["error"] == result["error"], data
    assert sorted(one.name for one in cycles_dir(root).glob("*")) == [STANDING]


@pytest.mark.parametrize("how", [
    "notjson", "empty", "directory",
    pytest.param("mode000", marks=pytest.mark.skipif(
        os.geteuid() == 0, reason="root reads every file")),
])
def test_a_standing_record_the_store_cannot_read_refuses_the_maintain(
        tmp_path, how):
    """A standing record the store cannot read refuses the real
    ``vsdd story new-fix --maintain`` with the typed line, exit 1, and
    neither a request file nor a cycle directory is written (ORCH-934)."""
    from tests.unit import delivery_governed_fixtures as gf
    from tests.unit import wf_maintain_project as wfmp
    from tests.unit.test_fix_feature_baseline_resurvey import (
        _seed_specification,
        _standing_ingest,
    )
    from vsdd.state.cycles import STANDING, cycles_dir
    from vsdd.state.requests import requests_list

    root = wfmp.make(tmp_path / f"maintain-{how}", product_cycle=False)
    _seed_specification(root)
    _standing_ingest(root)
    _damage_standing_record(root, how)
    run = gf.make_run(root, workflow="maintain", cycle=STANDING)
    gf.store_sweep_step(root, run, "sweep-a", "audit",
                        [gf.finding("audit:1", owner="devops")], ["audit:1"])
    code, out, _err = spp.vsdd(root, "story", "new-fix", "--maintain",
                               "--run", run, "--json",
                               key=spp.caller_key(root, session="sess-cfp44"),
                               tmp=tmp_path)
    assert code == 1, out
    data = json.loads(out)
    assert data["ok"] is False, data
    assert data["error"].startswith("the baseline cannot be judged: "), data
    # the history never held the record in this world (no flush): the
    # clause says so and names no checkout (ORCH-935 part 2)
    assert data["error"].endswith(_NO_COPY_INGEST), data
    # nothing was written: no request file and no cycle directory
    assert requests_list(root) == [], data
    assert sorted(one.name for one in cycles_dir(root).glob("*")) == [STANDING]


# ------------------------------------------- ORCH-935: the line's remedy -----
#
# The typed line's clause names a step that works. Measured on the round's
# base a085928a against all four forms and both openers: the checkout is
# quiet, the record is a readable file again, and the same command opens
# the cycle. The tests play the line's own words and nothing else.


def test_the_brief_openers_line_names_a_remedy_that_works(tmp_path):
    """Damage, the typed refusal, then the line's clause carried out word
    for word: the same command opens the cycle and stores 'ingest'
    (ORCH-935)."""
    from vsdd.state.cycles import cycle_read
    from vsdd.state.commits import flush

    root = _project(tmp_path)
    spp.open_brief_file(root)
    # the state's own checkpoints commit it: the record's sound form is in
    # the state folder's history before the damage
    flush(root, "the ingest closed")
    _damage_standing_record(root, "notjson")
    code, out, _err = spp.vsdd(root, "checkpoint", "brief", "--json",
                               key=spp.caller_key(root, session="sess-cfp44"),
                               tmp=tmp_path)
    assert code == 1, out
    data = json.loads(out)
    assert data["error"].endswith(_RESTORES_INGEST), data
    _run_the_named_remedy(root, data["error"])
    code, out, _err = spp.vsdd(root, "checkpoint", "brief", "--json",
                               key=spp.caller_key(root, session="sess-cfp44"),
                               tmp=tmp_path)
    assert code == 0, out
    data = json.loads(out)
    assert data["ok"] is True, data
    record = cycle_read(root, str(data["cycle"])) or {}
    assert record.get("baseline") == "ingest", record


def test_the_maintain_openers_line_names_a_remedy_that_works(tmp_path):
    """Damage, the typed refusal, then the line's clause carried out word
    for word: the same command opens the maintenance cycle and stores
    'ingest' (ORCH-935)."""
    from tests.unit import delivery_governed_fixtures as gf
    from tests.unit import wf_maintain_project as wfmp
    from tests.unit.test_fix_feature_baseline_resurvey import (
        _seed_specification,
        _standing_ingest,
    )
    from vsdd.state.cycles import STANDING, cycle_read
    from vsdd.state.commits import flush

    root = wfmp.make(tmp_path, product_cycle=False)
    _seed_specification(root)
    _standing_ingest(root)
    # the state's own checkpoints commit it: the record's sound form is in
    # the state folder's history before the damage
    flush(root, "the ingest closed")
    _damage_standing_record(root, "notjson")
    run = gf.make_run(root, workflow="maintain", cycle=STANDING)
    gf.store_sweep_step(root, run, "sweep-a", "audit",
                        [gf.finding("audit:1", owner="devops")], ["audit:1"])
    code, out, _err = spp.vsdd(root, "story", "new-fix", "--maintain",
                               "--run", run, "--json",
                               key=spp.caller_key(root, session="sess-cfp44"),
                               tmp=tmp_path)
    assert code == 1, out
    data = json.loads(out)
    assert data["error"].endswith(_RESTORES_INGEST), data
    _run_the_named_remedy(root, data["error"])
    code, out, _err = spp.vsdd(root, "story", "new-fix", "--maintain",
                               "--run", run, "--json",
                               key=spp.caller_key(root, session="sess-cfp44"),
                               tmp=tmp_path)
    assert code == 0, out
    data = json.loads(out)
    assert data["ok"] is True, data
    record = cycle_read(root, str(data["cycle"])) or {}
    assert record.get("baseline") == "ingest", record


def test_the_survey_rows_line_names_a_remedy_that_works(tmp_path):
    """The feature survey's row: its detail is the typed line with the
    clause, and after the line's clause is carried out word for word the
    same command's row passes and the survey runs (ORCH-935)."""
    from tests.unit import wf_maintain_project as wfmp
    from tests.unit.test_fix_feature_baseline_resurvey import (
        _seed_specification,
        _standing_ingest,
    )
    from vsdd.state.commits import flush

    root = wfmp.make(tmp_path, product_cycle=False)
    _seed_specification(root)
    _standing_ingest(root)
    flush(root, "the ingest closed")
    _damage_standing_record(root, "notjson")
    args = ["survey", "feature", "--request-uri",
            spp.encode("make the wide table narrow"), "--json"]

    def _ask():
        code, out, _err = spp.vsdd(root, *args,
                                   key=spp.caller_key(root, session="sess-cfp44"),
                                   tmp=tmp_path)
        return code, json.loads(out)

    code, data = _ask()
    assert code == 1, data
    rows = {row["name"]: row for row in data["preconditions"]}
    detail = rows["baseline_exists"]["detail"]
    assert detail.startswith("the baseline cannot be judged: "), data
    assert detail.endswith(_RESTORES_INGEST), detail
    _run_the_named_remedy(root, detail)
    code, data = _ask()
    assert code == 0, data
    assert data["ok"] is True, data
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["baseline_exists"]["met"] is True, data


# --------------------------------------- ORCH-935: the verify survey's seat ---
#
# The verify survey's request step reads the same baseline before ``scope``
# runs, so the real ``vsdd survey verify --json`` stopped with 'the verify
# survey could not finish: <error>' and no clause (ORCH-935 part 1,
# measured on the round's base). The step now answers the typed line and
# keeps its reading in the context, where ``scope`` reuses it.


def _misshape_summary(record):
    record["baseline"]["parts"] = "misshaped"


@pytest.mark.parametrize("how,expected_error", [
    ("notjson", None),
    ("misshaped",
     "the baseline cannot be judged: the baseline summary: $: value "
     "matches 0 of the 2 oneOf branches; exactly one must match"),
])
def test_the_verify_surveys_line_names_the_remedy(tmp_path, how,
                                                  expected_error):
    """A standing record that does not parse, or one whose summary fails
    its shape, refuses the real ``vsdd survey verify --json`` with the
    typed line — exit 1, the line, the clause — where the base answered
    'the verify survey could not finish: <error>' with no step (ORCH-935
    part 1). The state's history holds the record here, so the clause
    names its checkout."""
    from vsdd.state.cycles import STANDING, closure_update
    from vsdd.state.commits import flush

    root = _project(tmp_path / f"verify-{how}")
    spp.open_brief_file(root)
    flush(root, "the ingest closed")
    if how == "notjson":
        _damage_standing_record(root, how)
    else:
        closure_update(root, STANDING, "ingest", "", _misshape_summary)

    code, out, _err = spp.vsdd(root, "survey", "verify", "--json",
                               key=spp.caller_key(root, session="sess-cfp44"),
                               tmp=tmp_path)
    assert code == 1, out
    data = json.loads(out)
    assert data["ok"] is False, data
    if expected_error is not None:
        assert data["error"].startswith(expected_error), data
    else:
        assert data["error"].startswith("the baseline cannot be judged: "), data
    assert data["error"].endswith(_RESTORES_INGEST), data


def test_the_verify_seat_reads_the_standing_record_once(monkeypatch,
                                                        tmp_path):
    """The request step's read is kept in the context: ``scope`` reuses it
    and the standing record is read once for the survey, not twice
    (ORCH-935 part 1). The cycle here stores no baseline of its own, so
    both readers fall to the standing reading — one read is the reuse."""
    from vsdd.state.cycles import closure_update, cycle_next_id, cycle_open
    from vsdd.state.commits import flush
    from vsdd.state.surveys import verify as verify_frame

    root = _project(tmp_path / "verify-once")
    spp.open_brief_file(root)
    flush(root, "the ingest closed")
    cycle_open(root, kind="product", title="a product cycle",
               request="brief", id=cycle_next_id(root, "product"),
               baseline="")
    closure_update(root, "product-1", "plan", "",
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-11-25T08:00:00Z"}))

    real = verify_frame._cycle_baseline
    calls: list = []

    def counted(r, cycle):
        calls.append(cycle)
        return real(r, cycle)

    monkeypatch.setattr(verify_frame, "_cycle_baseline", counted)

    code, out, _err = spp.vsdd(root, "survey", "verify", "--json",
                               key=spp.caller_key(root, session="sess-cfp44"),
                               tmp=tmp_path)
    assert code == 0, out
    data = json.loads(out)
    assert data["ok"] is True, data
    assert data["scope"] == "delta", data
    assert len(calls) == 1, calls


# ------------------------------ co-final-product-101-C1-1: the record named --
#
# The clause named one folder whatever record the error was about: a
# standing record the error is about anywhere else under the state folder
# was refused again after the named step (the standing spec decision,
# measured on the base), and a folder-wide checkout threw away every
# uncommitted change under cycles/_standing/units. The clause names the
# record's file.


def test_the_brief_openers_clause_names_the_damaged_spec_decision(tmp_path):
    """The standing spec decision is the record the error is about: the
    line names its file, the named step restores it, and the same command
    then opens the cycle (co-final-product-101-C1-1 a)."""
    from vsdd.state.cycles import cycle_read
    from vsdd.state.commits import flush

    root = _project(tmp_path)
    spp.open_brief_file(root)
    flush(root, "the standing set is sound")
    spec_path = (root / ".factory" / "cycles" / "_standing" / "decisions"
                 / "spec.json")
    spec_path.write_text("{ not json", encoding="utf-8")

    code, out, _err = spp.vsdd(root, "checkpoint", "brief", "--json",
                               key=spp.caller_key(root, session="sess-cfp44"),
                               tmp=tmp_path)
    assert code == 1, out
    data = json.loads(out)
    assert data["error"].startswith("the baseline cannot be judged: "), data
    assert data["error"].endswith(
        "; restore cycles/_standing/decisions/spec.json to its last "
        f"flushed copy: {_RUNS_FROM}git -C .factory checkout -- "
        "cycles/_standing/decisions/spec.json"), data

    _run_the_named_remedy(root, data["error"])
    code, out, _err = spp.vsdd(root, "checkpoint", "brief", "--json",
                               key=spp.caller_key(root, session="sess-cfp44"),
                               tmp=tmp_path)
    assert code == 0, out
    data = json.loads(out)
    assert data["ok"] is True, data
    record = cycle_read(root, str(data["cycle"])) or {}
    assert record.get("baseline") == "ingest", record


def test_the_named_step_leaves_another_standing_records_change_alone(tmp_path):
    """Another tracked standing closure with an uncommitted change keeps
    that change after the named step: the checkout names the damaged
    record's file alone, not the folder (co-final-product-101-C1-1 b)."""
    from vsdd.state.cycles import STANDING, closure_update
    from vsdd.state.commits import flush

    root = _project(tmp_path)
    spp.open_brief_file(root)
    closure_update(root, STANDING, "import", "",
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-11-10T08:00:00Z"}))
    flush(root, "the standing set is sound")

    import_path = (root / ".factory" / "cycles" / "_standing" / "units"
                   / "import.json")
    kept = json.loads(import_path.read_text(encoding="utf-8"))
    kept["closed"] = "2026-11-11T08:00:00Z"
    import_path.write_text(json.dumps(kept), encoding="utf-8")

    _damage_standing_record(root, "notjson")
    code, out, _err = spp.vsdd(root, "checkpoint", "brief", "--json",
                               key=spp.caller_key(root, session="sess-cfp44"),
                               tmp=tmp_path)
    assert code == 1, out
    data = json.loads(out)
    assert data["error"].endswith(_RESTORES_INGEST), data

    _run_the_named_remedy(root, data["error"])
    after = json.loads(import_path.read_text(encoding="utf-8"))
    assert after == kept, after

    code, out, _err = spp.vsdd(root, "checkpoint", "brief", "--json",
                               key=spp.caller_key(root, session="sess-cfp44"),
                               tmp=tmp_path)
    assert code == 0, out
    after = json.loads(import_path.read_text(encoding="utf-8"))
    assert after == kept, after


def test_where_the_history_holds_no_copy_the_line_names_no_checkout(tmp_path):
    """A state folder whose history never held the record — no flush after
    the ingest — hears no checkout from the line: the clause says the
    history holds no copy and names no step (ORCH-935 part 2; on the
    round's base the named checkout answered \"pathspec 'cycles/_standing/
    units' did not match any file(s) known to git\" and the opener refused
    again)."""
    root = _project(tmp_path)
    spp.open_brief_file(root)
    _damage_standing_record(root, "notjson")

    code, out, _err = spp.vsdd(root, "checkpoint", "brief", "--json",
                               key=spp.caller_key(root, session="sess-cfp44"),
                               tmp=tmp_path)
    assert code == 1, out
    data = json.loads(out)
    assert data["error"].startswith("the baseline cannot be judged: "), data
    assert data["error"].endswith(_NO_COPY_INGEST), data
    assert "checkout" not in data["error"], data


# -------------------------- co-final-product-101-r2: the step judged ---------
#
# The named step is judged by what it would do (the r2 ruling N1): a
# checkout from the index is named only where the index's copy judges
# sound. Where the damage was committed — a flush, or ``vsdd status
# --fix`` — the line names no checkout (it would restore the damaged
# copy) and names the one command that lists the file's history and
# changes nothing (N7): carried out here token for token, from the
# project's root, with the proof that it changes nothing.


def _carry_out_the_listing(root, line: str, record: str = _INGEST_RECORD) -> None:
    """The listing the line names, carried out from the project's root —
    and the proof that it changes nothing: exit 0, the state folder's
    ``git status --porcelain`` and the record's bytes equal before and
    after (the r2 ruling N7)."""
    from tests.unit.state_fixtures import git_env

    state = root / ".factory"
    record = root / ".factory" / record

    def snapshot():
        status = subprocess.run(
            ["git", "status", "--porcelain"], cwd=state,
            capture_output=True, text=True, env=git_env(),
        )
        return status.stdout, record.read_bytes()

    before = snapshot()
    marker = _RUNS_FROM
    assert marker in line, line
    command = shlex.split(line[line.rindex(marker) + len(marker):])
    done = subprocess.run(
        command, cwd=root, capture_output=True, text=True, env=git_env(),
    )
    assert done.returncode == 0, done.stderr or done.stdout
    assert snapshot() == before, "the listing changed something"


def _the_openers_answer(root, tmp_path):
    code, out, _err = spp.vsdd(root, "checkpoint", "brief", "--json",
                               key=spp.caller_key(root, session="sess-cfp44"),
                               tmp=tmp_path)
    return code, json.loads(out)


def test_the_line_names_the_listing_when_the_flush_held_the_damage(tmp_path):
    """A misshaped summary the flush committed: the line names no checkout
    — the index's copy is the damaged one — and names the listing; the
    listing, carried out from the project's root, exits 0 and changes
    nothing, and the opener's answer after it is unchanged (the r2
    rulings N1 and N7)."""
    from vsdd.state.cycles import STANDING, closure_update
    from vsdd.state.commits import flush

    root = _project(tmp_path)
    spp.open_brief_file(root)
    closure_update(root, STANDING, "ingest", "", _misshape_summary)
    flush(root, "a summary that does not judge whole")

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1, data
    assert data["error"].endswith(_LISTS_INGEST_HISTORY), data
    assert "checkout" not in data["error"], data

    _carry_out_the_listing(root, data["error"])

    code, again = _the_openers_answer(root, tmp_path)
    assert code == 1, again
    assert again["error"] == data["error"], (again, data)


def test_the_line_names_the_listing_after_a_status_fix(tmp_path):
    """A misshaped summary that ``vsdd status --fix`` committed: the line
    names no checkout and names the listing, the listing changes nothing,
    and the opener's answer after it is unchanged (the r2 rulings N1 and
    N7)."""
    from vsdd.state.cycles import STANDING, closure_update

    root = _project(tmp_path)
    spp.open_brief_file(root)
    closure_update(root, STANDING, "ingest", "", _misshape_summary)
    code, out, _err = spp.vsdd(root, "status", "--fix", "--json",
                               tmp=tmp_path)
    assert code == 0, out

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1, data
    assert data["error"].endswith(_LISTS_INGEST_HISTORY), data
    assert "checkout" not in data["error"], data

    _carry_out_the_listing(root, data["error"])

    code, again = _the_openers_answer(root, tmp_path)
    assert code == 1, again
    assert again["error"] == data["error"], (again, data)


# --------------------------------------------- the record's pages (N2, N7) ---
#
# The record of a ``BaselineError`` is the standing closure's summary and
# its pages. A file whose working copy passes its own check is never
# named for a checkout, so a summary's uncommitted change that passes
# stands; a page that is gone is named and the named step gets the person
# on; where the summary and its pages each pass their own check and do
# not agree, no step is named — a page changed on purpose and not yet
# flushed is a person's work (the strict reading of the ruling).


def _a_page_of_the_ingest(root):
    """The standing ingest's one contracts page, the record flushed: the
    summary counts the page, the page holds the contract id — the record
    as ``gates/baseline.read`` reads it, written through the store's own
    closure writer and the gate's own digest."""
    return _pages_of_the_ingest(root, 1)[0]


def _pages_of_the_ingest(root, count: int) -> list:
    """The standing ingest's ``count`` contracts pages, one item each, the
    record flushed: the summary counts the pages and holds the digest over
    their items — the record as ``gates/baseline.read`` reads it, written
    through the store's own closure writer and the gate's own digest."""
    from vsdd.gates.baseline import digest_of
    from vsdd.state.cycles import STANDING, closure_update

    items = [f"BC-1.01.{number:03d}" for number in range(1, count + 1)]
    closure_update(root, STANDING, "ingest", "",
                   lambda record: record["baseline"].update({
                       "contracts": {"count": len(items), "pages": count,
                                     "digest": digest_of(items)},
                   }))
    for number, item in enumerate(items, start=1):
        closure_update(root, STANDING, "baseline-page",
                       f"ingest-contracts-{number:03d}",
                       lambda record, page=number, one=item: record.update({
                           "state": "baseline-page",
                           "baseline": {"kind": "page", "v": 1,
                                        "part": "contracts", "page": page,
                                        "items": [one]},
                       }))
    # the pages are tracked the way spec_file tracks a state file — a whole
    # flush leaves a state class of the leftovers row out of its commit,
    # and the history must hold the pages here
    from tests.unit.state_fixtures import git_env
    import subprocess

    state = root / ".factory"
    done = subprocess.run(
        ["git", "add", "-A"], cwd=state, capture_output=True, env=git_env())
    assert done.returncode == 0, done.stderr
    done = subprocess.run(
        ["git", "-c", "user.name=Factory Test",
         "-c", "user.email=factory@example.test", "commit", "-qm",
         "factory: the standing ingest with its pages"],
        cwd=state, capture_output=True, env=git_env())
    assert done.returncode == 0, done.stderr
    pages = sorted((root / ".factory" / "cycles" / "_standing" / "units")
                   .glob("baseline-page.*.json"))
    assert len(pages) == count, pages
    return pages


def _commit_the_records_by_hand(root, *records) -> None:
    """The state folder's records committed by hand — the index copy the
    line is judged by is then the damaged one, the world the flush and
    ``vsdd status --fix`` never write (a record that fails its store
    schema) and only a person reaches."""
    import subprocess

    from tests.unit.state_fixtures import git_env

    state = root / ".factory"
    done = subprocess.run(["git", "add", "--", *(str(one) for one in records)],
                          cwd=state, capture_output=True, text=True,
                          env=git_env())
    assert done.returncode == 0, done.stderr
    done = subprocess.run(
        ["git", "-c", "user.name=Factory Test",
         "-c", "user.email=factory@example.test", "commit", "-qm",
         "factory: a record the store refuses, committed by hand"],
        cwd=state, capture_output=True, text=True, env=git_env())
    assert done.returncode == 0, done.stderr


def _change_a_pages_items(page: Path) -> None:
    """The page's items changed by hand, the page's own shape kept."""
    record = json.loads(page.read_text(encoding="utf-8"))
    items = record["baseline"]["items"]
    items[-1] = items[-1] + "-changed"
    record["baseline"]["items"] = sorted(items)
    page.write_text(json.dumps(record), encoding="utf-8")


def test_a_changed_pages_items_name_no_step(tmp_path):
    """A contracts page whose items were changed after a flush: the page
    passes its own shape, the summary passes its own shape, and the two
    do not agree — the line names no step and says so, naming the file
    that differs from the last flush (the r2 ruling N2 at the strict
    reading of the round's notes)."""
    from vsdd.gates.baseline import read as bl_read

    root = _project(tmp_path)
    spp.open_brief_file(root)
    page = _a_page_of_the_ingest(root)
    assert bl_read(root, "ingest") is not None
    _change_a_pages_items(page)

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1, data
    assert data["error"].startswith("the baseline cannot be judged: "), data
    assert "checkout" not in data["error"], data
    assert "log --oneline" not in data["error"], data
    assert "do not agree" in data["error"], data
    assert page.name in data["error"], data
    assert "differs from the last flush" in data["error"], data


def test_a_removed_page_is_named_and_restored(tmp_path):
    """A page removed after a flush: the line names the page file, the
    named step carried out from the line's own words restores it, and the
    same command then opens the cycle (the r2 ruling N7)."""
    root = _removed_page_world(tmp_path)
    assert root is not None


def _removed_page_world(tmp_path):
    """The world of the removed page: the line's own words carried out
    from the project's root, the opener then exiting 0."""
    from tests.unit.state_fixtures import git_env

    root = _project(tmp_path)
    spp.open_brief_file(root)
    page = _a_page_of_the_ingest(root)
    page.unlink()

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1, data
    assert page.name in data["error"], data
    assert data["error"].endswith(
        f"; restore cycles/_standing/units/{page.name} to its last flushed "
        f"copy: {_RUNS_FROM}git -C .factory checkout -- "
        f"cycles/_standing/units/{page.name}"), data

    # the line's own words, carried out from the project's root
    marker = _RUNS_FROM
    command = shlex.split(data["error"][data["error"].rindex(marker)
                                        + len(marker):])
    done = subprocess.run(command, cwd=root, capture_output=True, text=True,
                          env=git_env())
    assert done.returncode == 0, done.stderr or done.stdout

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 0, data
    assert data["ok"] is True, data
    return root


def test_a_removed_page_leaves_the_summarys_change_standing(tmp_path):
    """A page removed while the summary holds an uncommitted change that
    passes: after the named step the summary's change stands — read back,
    and the state folder still lists the summary as modified — and the
    opener exits 0 (the r2 rulings N2 and N7)."""
    import subprocess

    from tests.unit.state_fixtures import git_env

    root = _project(tmp_path)
    spp.open_brief_file(root)
    page = _a_page_of_the_ingest(root)

    summary = root / ".factory" / _INGEST_RECORD
    kept = json.loads(summary.read_text(encoding="utf-8"))
    kept["closed"] = "2026-11-11T08:00:00Z"
    summary.write_text(json.dumps(kept), encoding="utf-8")

    page.unlink()
    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1, data
    assert page.name in data["error"], data
    assert _INGEST_RECORD not in data["error"], data

    marker = _RUNS_FROM
    command = shlex.split(data["error"][data["error"].rindex(marker)
                                        + len(marker):])
    done = subprocess.run(command, cwd=root, capture_output=True, text=True,
                          env=git_env())
    assert done.returncode == 0, done.stderr or done.stdout

    after = json.loads(summary.read_text(encoding="utf-8"))
    assert after == kept, after
    status = subprocess.run(
        ["git", "status", "--porcelain", "--", _INGEST_RECORD],
        cwd=root / ".factory", capture_output=True, text=True, env=git_env(),
    )
    assert "units/ingest.json" in status.stdout, status.stdout

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 0, data
    assert data["ok"] is True, data


# ---------------------------------------------- ORCH-1004: the path read -----
#
# The path the store's error names is read against the project's own
# state folder, both sides resolved — never by the first ``.factory/``
# of the text (the r2 ruling N3): a project whose own path holds a
# folder named ``.factory`` above its state folder hears its own record
# and the step that restores it.


def test_a_project_under_a_dot_factory_folder_names_the_step(tmp_path):
    """A project built under a folder named ``.factory``: the line names
    ``cycles/_standing/units/ingest.json`` and the named step — not the
    project's own path again — and the step, carried out from the
    project's root, gets the opener on (ORCH-1004)."""
    from tests.unit.state_fixtures import git_env
    import subprocess

    from vsdd.state.cycles import cycle_read

    root = _project(tmp_path / ".factory" / "x" / "proj")
    spp.open_brief_file(root)
    from vsdd.state.commits import flush

    flush(root, "the ingest closed")
    _damage_standing_record(root, "notjson")

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1, data
    assert data["error"].endswith(_RESTORES_INGEST), data

    marker = _RUNS_FROM
    command = shlex.split(data["error"][data["error"].rindex(marker)
                                        + len(marker):])
    done = subprocess.run(command, cwd=root, capture_output=True, text=True,
                          env=git_env())
    assert done.returncode == 0, done.stderr or done.stdout

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 0, data
    record = cycle_read(root, str(data["cycle"])) or {}
    assert record.get("baseline") == "ingest", record


# ----------------------------------------- co-final-product-101-C2-2: the cut -
#
# One helper builds the line at every seat: the beginning, the error cut
# with a mark to what is left of 600 characters after the beginning and
# the clause, then the clause whole (the r2 ruling N5). The store's error
# names the record's absolute path twice for the folder and mode-000
# forms, so the line grows with the project root's own length.


def test_the_line_stays_within_600_characters_with_a_long_root(tmp_path):
    """A project root of 200 characters and the folder form — the store's
    error naming the path twice: the line is at most 600 characters and
    ends with the clause whole (the r2 ruling N5)."""
    deep = tmp_path
    for part in ("a" * 40, "b" * 40, "c" * 40, "d" * 40, "e" * 40):
        deep = deep / part
    root = _project(deep)
    assert len(str(root)) >= 200, str(root)
    spp.open_brief_file(root)
    _damage_standing_record(root, "directory")

    code, out, _err = spp.vsdd(root, "checkpoint", "brief", "--json",
                               key=spp.caller_key(root, session="sess-cfp44"),
                               tmp=tmp_path)
    assert code == 1, out
    data = json.loads(out)
    assert len(data["error"]) <= 600, (len(data["error"]), data["error"])
    assert data["error"].endswith(_NO_COPY_INGEST), data


# ---------------------------------------- ORCH-1005: where the step is run ----
#
# The clause says where the step is run: 'from the project's root:'
# directly before each named command (the r2 ruling N4). One test reads
# the words at each seat that names a command.


def test_the_line_says_where_the_step_is_run(tmp_path):
    """The four seats of the line through the real commands, each with the
    history holding a sound copy: a line that names a command names it
    after 'from the project's root: ' (ORCH-1005)."""
    from tests.unit import delivery_governed_fixtures as gf
    from tests.unit import wf_maintain_project as wfmp
    from tests.unit.test_fix_feature_baseline_resurvey import (
        _seed_specification,
        _standing_ingest,
    )
    from vsdd.state.cycles import STANDING
    from vsdd.state.commits import flush

    # the brief opener's seat
    root = _project(tmp_path / "brief")
    spp.open_brief_file(root)
    flush(root, "the ingest closed")
    _damage_standing_record(root, "notjson")
    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1, data
    assert _RUNS_FROM in data["error"], data
    assert data["error"].endswith(_RESTORES_INGEST), data

    # the maintain opener's seat
    root = wfmp.make(tmp_path / "maintain", product_cycle=False)
    _seed_specification(root)
    _standing_ingest(root)
    flush(root, "the ingest closed")
    _damage_standing_record(root, "notjson")
    run = gf.make_run(root, workflow="maintain", cycle=STANDING)
    gf.store_sweep_step(root, run, "sweep-a", "audit",
                        [gf.finding("audit:1", owner="devops")], ["audit:1"])
    code, out, _err = spp.vsdd(root, "story", "new-fix", "--maintain",
                               "--run", run, "--json",
                               key=spp.caller_key(root, session="sess-cfp44"),
                               tmp=tmp_path)
    assert code == 1, out
    data = json.loads(out)
    assert _RUNS_FROM in data["error"], data
    assert data["error"].endswith(_RESTORES_INGEST), data

    # the feature survey's row
    root = wfmp.make(tmp_path / "row", product_cycle=False)
    _seed_specification(root)
    _standing_ingest(root)
    flush(root, "the ingest closed")
    _damage_standing_record(root, "notjson")
    code, out, _err = spp.vsdd(root, "survey", "feature", "--request-uri",
                               spp.encode("make the wide table narrow"),
                               "--json",
                               key=spp.caller_key(root, session="sess-cfp44"),
                               tmp=tmp_path)
    assert code == 1, out
    data = json.loads(out)
    rows = {row["name"]: row for row in data["preconditions"]}
    assert _RUNS_FROM in rows["baseline_exists"]["detail"], data

    # the verify survey's seat
    root = _project(tmp_path / "verify")
    spp.open_brief_file(root)
    flush(root, "the ingest closed")
    _damage_standing_record(root, "notjson")
    code, out, _err = spp.vsdd(root, "survey", "verify", "--json",
                               key=spp.caller_key(root, session="sess-cfp44"),
                               tmp=tmp_path)
    assert code == 1, out
    data = json.loads(out)
    assert _RUNS_FROM in data["error"], data
    assert data["error"].endswith(_RESTORES_INGEST), data


# ------------------------------------- the verify checkpoint: the fifth reader -
#
# The line and its clause stand at the verify checkpoint (the r2 ruling
# N0, given): the real ``vsdd checkpoint verify --run <id> --json`` on a
# standing record made unparsable after the survey answers exit 1 with
# the typed line, the clause, and the run's lock released.


def test_the_verify_checkpoint_answers_the_typed_line(tmp_path):
    """The checkpoint, its fifth reader: the typed line with the clause,
    exit 1, the run's lock released (the r2 ruling N0). The cycle here
    stores no baseline of its own, so the checkpoint's ``_facts`` reads
    the standing record — the record the survey judged sound one step
    before."""
    from vsdd.state.cycles import closure_update, cycle_next_id, cycle_open
    from vsdd.state.commits import flush
    from vsdd.state.locks import lock_entries
    from vsdd.state.runs import runs_list

    root = _project(tmp_path)
    spp.open_brief_file(root)
    flush(root, "the ingest closed")
    cycle_open(root, kind="product", title="a product cycle",
               request="brief", id=cycle_next_id(root, "product"),
               baseline="")
    closure_update(root, "product-1", "plan", "",
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-11-25T08:00:00Z"}))
    code, out, _err = spp.vsdd(root, "survey", "verify", "--json",
                               key=spp.caller_key(root, session="sess-cfp44"),
                               tmp=tmp_path)
    assert code == 0, out
    runs = runs_list(root, live=True, workflow="verify")
    assert runs, out
    run_id = str(runs[0]["id"])

    _damage_standing_record(root, "notjson")
    code, out, _err = spp.vsdd(root, "checkpoint", "verify", "--run", run_id,
                               "--json",
                               key=spp.caller_key(root, session="sess-cfp44"),
                               tmp=tmp_path)
    assert code == 1, out
    data = json.loads(out)
    assert data["ok"] is False, data
    assert data["error"].startswith("the baseline cannot be judged: "), data
    assert data["error"].endswith(_RESTORES_INGEST), data
    assert lock_entries(root) == [], data


# ----------------- the second pass co-final-product-101-r2-2: five entries ---
#
# The check of its kind, the counted pages, the several files at one
# checkout: each world here was measured on the pass before, found still
# open, and is pinned through the real command.


def test_a_closure_without_a_baseline_judges_sound_in_the_index(tmp_path):
    """The standing ingest as an ingest run starts it — open, no
    ``baseline`` — flushed, then made unparsable: the index's copy judges
    sound the way ``gates/baseline.read`` reads it, so the line names the
    record's checkout, and the step carried out from the project's root
    gets the opener on (co-final-product-101-r2-C1-1)."""
    from vsdd.state.cycles import STANDING, closure_update, cycle_read
    from vsdd.state.commits import flush

    root = _project(tmp_path)
    spp.open_brief_file(root)

    def as_an_ingest_starts_it(record):
        record.pop("baseline", None)
        record["state"] = "open"

    closure_update(root, STANDING, "ingest", "", as_an_ingest_starts_it)
    flush(root, "the ingest run started, no baseline yet")
    _damage_standing_record(root, "notjson")

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1, data
    assert data["error"].endswith(_restores(_INGEST_RECORD)), data

    _run_the_named_remedy(root, data["error"])

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 0, data
    assert data["ok"] is True, data
    record = cycle_read(root, str(data["cycle"])) or {}
    assert record.get("baseline") == "", record


def _raise_format_pages(root, pages: int) -> None:
    """The summary's ``format`` part recounted — the row's shape kept, the
    record not flushed."""
    from vsdd.state.cycles import STANDING, closure_update

    def grow(record):
        row = dict(record["baseline"]["parts"]["format"])
        row["pages"] = pages
        record["baseline"]["parts"]["format"] = row

    closure_update(root, STANDING, "ingest", "", grow)


def test_a_raised_count_names_the_summary_alone(tmp_path):
    """A part recounted to 3,000 pages, not flushed: no step is named, the
    line stays whole inside 600 characters naming the summary as differing
    from the last flush, and the counted pages the index never held are
    asked of git once, not a process a page (co-final-product-101-r2-C1-2
    part 1)."""
    root = _project(tmp_path)
    spp.open_brief_file(root)
    from vsdd.state.commits import flush

    flush(root, "the standing record is sound")
    _raise_format_pages(root, 3000)

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1, data
    error = data["error"]
    assert len(error) <= 600, (len(error), error)
    assert "checkout" not in error, error
    assert "log --oneline" not in error, error
    assert "do not agree" in error, error
    assert f"{_INGEST_RECORD} differs from the last flush" in error, error


def test_a_removed_page_and_misshaped_parts_name_both_files(tmp_path):
    """A contracts page removed while the summary's ``parts`` is
    misshaped: the contracts pages are counted whether or not ``parts`` is
    a dict, so the FIRST line names both files, and the one checkout
    carried out from the project's root gets the opener on
    (co-final-product-101-r2-C1-2 part 2)."""
    from vsdd.state.cycles import STANDING, closure_update

    root = _project(tmp_path)
    spp.open_brief_file(root)
    page = _a_page_of_the_ingest(root)
    page.unlink()
    closure_update(root, STANDING, "ingest", "",
                   lambda record: record["baseline"].update(
                       {"parts": "misshaped"}))

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1, data
    error = data["error"]
    assert _INGEST_RECORD in error, error
    assert page.name in error, error
    assert error.count("git -C .factory checkout") == 1, error

    _run_the_named_remedy(root, error)

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 0, data
    assert data["ok"] is True, data


def _break_the_pages_kind(page) -> None:
    """The page's own shape broken: the page payload's kind is no longer
    ``page``, the record otherwise as the flush wrote it."""
    record = json.loads(page.read_text(encoding="utf-8"))
    record["baseline"]["kind"] = "summary"
    page.write_text(json.dumps(record), encoding="utf-8")


def test_a_pages_kind_changed_names_the_pages_checkout(tmp_path):
    """A contracts page whose baseline kind is changed after a flush — the
    working copy fails the page's shape, the index's copy judges sound:
    the line names the page's checkout, and the step carried out from the
    project's root gets the opener on (co-final-product-101-r2-C1-3
    part 1)."""
    root = _project(tmp_path)
    spp.open_brief_file(root)
    page = _a_page_of_the_ingest(root)
    _break_the_pages_kind(page)

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1, data
    assert data["error"].endswith(_restores(
        f"cycles/_standing/units/{page.name}")), data

    _run_the_named_remedy(root, data["error"])

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 0, data
    assert data["ok"] is True, data


def test_a_pages_kind_committed_by_hand_names_the_listing(tmp_path):
    """A page whose index copy fails its shape, committed by hand: the
    line names the listing and no checkout — a checkout would restore the
    damaged copy and the opener would refuse again
    (co-final-product-101-r2-C1-3 part 1)."""
    root = _project(tmp_path)
    spp.open_brief_file(root)
    page = _a_page_of_the_ingest(root)
    _break_the_pages_kind(page)
    _commit_the_records_by_hand(root, page)

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1, data
    assert data["error"].endswith(_lists_history(
        f"cycles/_standing/units/{page.name}")), data
    assert "checkout" not in data["error"], data

    _carry_out_the_listing(root, data["error"],
                           f"cycles/_standing/units/{page.name}")


def test_a_spec_decision_failing_its_schema_names_the_listing(tmp_path):
    """The standing spec decision failing ``decision-record``, committed by
    hand — the store reads the decision by that schema, the index's copy
    fails it: the line names the listing and no checkout
    (co-final-product-101-r2-C1-3 part 2)."""
    record_path = "cycles/_standing/decisions/spec.json"
    root = _project(tmp_path)
    spp.open_brief_file(root)
    from vsdd.state.commits import flush

    flush(root, "the standing set is sound")
    path = root / ".factory" / "cycles" / "_standing" / "decisions" / "spec.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    record["kind"] = 12
    path.write_text(json.dumps(record), encoding="utf-8")
    _commit_the_records_by_hand(root, path)

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1, data
    assert data["error"].endswith(_lists_history(record_path)), data
    assert "checkout" not in data["error"], data

    _carry_out_the_listing(root, data["error"], record_path)


def test_the_ingest_summary_failing_its_schema_names_the_listing(tmp_path):
    """The ingest summary failing ``closure-record``, committed by hand:
    the line names the listing and no checkout
    (co-final-product-101-r2-C1-3 part 3)."""
    root = _project(tmp_path)
    spp.open_brief_file(root)
    from vsdd.state.commits import flush

    flush(root, "the standing set is sound")
    path = root / ".factory" / _INGEST_RECORD
    record = json.loads(path.read_text(encoding="utf-8"))
    record["workflow"] = 12
    path.write_text(json.dumps(record), encoding="utf-8")
    _commit_the_records_by_hand(root, path)

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1, data
    assert data["error"].endswith(_lists_history(_INGEST_RECORD)), data
    assert "checkout" not in data["error"], data

    _carry_out_the_listing(root, data["error"])


def test_ten_pages_removed_are_one_checkout(tmp_path):
    """Ten contracts pages removed after a flush: ONE checkout a line,
    naming the first pages that fit WHOLE inside 600 characters — never a
    command a page, never a glob, never a cut name — with the count of the
    rest for the next run; carrying each round's checkout out from the
    project's root, the next refusal names the pages the round before did
    not, and the last round gets the opener on
    (co-final-product-101-r2-C2-1; the rulings (L1), (L4) of
    co-final-product-101-r3)."""
    from vsdd.gates.baseline import read as bl_read

    root = _project(tmp_path)
    spp.open_brief_file(root)
    pages = _pages_of_the_ingest(root, 10)
    assert bl_read(root, "ingest") is not None
    for page in pages:
        page.unlink()

    seen: set[str] = set()
    rounds = 0
    code, data = _the_openers_answer(root, tmp_path)
    while code == 1:
        rounds += 1
        assert rounds <= 10, data
        error = data["error"]
        assert len(error) <= 600, (len(error), error)
        # the error's beginning stands before the clause: the line begins
        # with the typed line's own words and the error's fault is named in
        # what remains of it — assertions the shortening's floor owes the
        # reader (restored, co-final-product-101-r3-C1-2 part 1)
        from vsdd.state import preconditions

        head = error.split(_RUNS_FROM, 1)[0]
        assert head.startswith(preconditions._LINE_BEGIN), (head, error)
        assert "the contracts count or digest" in head, (head, error)
        assert error.count("git -C .factory checkout") == 1, error
        assert "log --oneline" not in error, error
        marker = "git -C .factory checkout -- "
        start = error.rindex(marker) + len(marker)
        named = shlex.split(error[start:].split(";", 1)[0])
        assert named, error
        for one in named:
            assert one.endswith(".json"), (one, error)
            assert one not in seen, (one, error)
            seen.add(one)
        names = {page.name for page in pages}
        assert {one.rsplit("/", 1)[-1] for one in named} <= names, error
        left = len(pages) - len(seen)
        if left:
            assert "more files of the record cannot serve" in error, error
        else:
            assert "cannot serve" not in error, error

        _run_the_named_remedy(root, error)
        code, data = _the_openers_answer(root, tmp_path)
    assert rounds >= 2, rounds  # ten pages of one name do not fit 600
    assert {one.rsplit("/", 1)[-1] for one in seen} == \
        {page.name for page in pages}, seen
    assert code == 0, data
    assert data["ok"] is True, data


def test_a_cycle_record_failing_its_schema_names_the_listing(tmp_path):
    """A cycle record failing ``cycle-record``, committed by hand — the
    schema the store reads a cycle record by: the feature survey's row
    names the listing and no checkout, a checkout would restore the
    damaged copy and the same line would stand after it
    (co-final-product-101-r2-C2-2)."""
    from vsdd.state.commits import flush
    from vsdd.state.surveys.brief import open_brief

    root = _project(tmp_path)
    spp.open_brief_file(root)
    result = open_brief(root)
    assert result["ok"] is True, result
    cycle = str(result["cycle"])
    flush(root, "the cycle stands")

    path = root / ".factory" / "cycles" / cycle / "cycle.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    record["kind"] = 12
    path.write_text(json.dumps(record), encoding="utf-8")
    _commit_the_records_by_hand(root, path)
    record_path = f"cycles/{cycle}/cycle.json"

    code, out, _err = spp.vsdd(root, "survey", "feature", "--request-uri",
                               spp.encode("make the wide table narrow"),
                               "--json",
                               key=spp.caller_key(root, session="sess-cfp44"),
                               tmp=tmp_path)
    assert code == 1, out
    data = json.loads(out)
    rows = {row["name"]: row for row in data["preconditions"]}
    detail = rows["baseline_exists"]["detail"]
    assert detail.startswith("the baseline cannot be judged: "), data
    assert detail.endswith(_lists_history(record_path)), detail
    assert "checkout" not in detail, detail

    _carry_out_the_listing(root, detail, record_path)


# --------- the third pass co-final-product-101-r3: the line inside the cut ----
#
# The rulings (L1) to (L7): the line the helper returns is never longer
# than 600 characters, so no workflow script's plain cut ever cuts it; the
# error is cut first, with the mark, down to a floor of 60 characters, and
# the floor never raises the line past 600; the files of one checkout are
# named once, in the command; where the command still does not fit, it
# lists the first files that fit WHOLE and the clause says how many remain
# for the next run. The judging of the clause is pinned by a differential
# of ``_payload_sound`` against the readers it stands for and a table of
# ``_remedy_clauses``, not by more chosen cases
# (co-final-product-101-r2-2-C1-1); the clause's cost is bounded by what
# the index and the disk hold, never by a number written in the summary
# (co-final-product-101-r2-C1-2).


def _raises(call) -> bool:
    """Whether the call raises — the reader's side of the differential."""
    try:
        call()
    except Exception:
        return True
    return False


def _the_checkout_files(line: str) -> list[str]:
    """The files the line's one checkout lists, token for token: the words
    after the two dashes."""
    marker = "git -C .factory checkout -- "
    start = line.rindex(marker) + len(marker)
    return shlex.split(line[start:].split(";", 1)[0])


def _commit_state(root, message: str) -> None:
    """The state folder committed as these fixtures' flush is — a hand
    commit when the world asks that the index hold what the flush would
    refuse or what no flush wrote."""
    import subprocess

    from tests.unit.state_fixtures import git_env

    state = root / ".factory"
    done = subprocess.run(["git", "add", "-A"], cwd=state,
                          capture_output=True, env=git_env())
    assert done.returncode == 0, done.stderr
    done = subprocess.run(
        ["git", "-c", "user.name=Factory Test",
         "-c", "user.email=factory@example.test", "commit", "-qm", message],
        cwd=state, capture_output=True, env=git_env())
    assert done.returncode == 0, done.stderr


def test_payload_sound_judges_as_the_readers_do(tmp_path):
    """The differential (co-final-product-101-r2-2-C1-1 a): for each kind
    — the standing summary, a baseline page, a decision, a cycle record —
    one mutation per conjunct of that kind's check, written into a flushed
    project's working copy; ``_payload_sound(record, bytes)`` is True
    exactly when the product's own reader of that file does not raise:
    ``gates/baseline.read`` for a summary and a page, the store's
    ``read_record`` by the kind's schema for a decision and a cycle
    record."""
    from vsdd.gates.baseline import read as bl_read
    from vsdd.state import preconditions
    from vsdd.state.store import read_record

    root = _project(tmp_path / "kinds")
    spp.open_brief_file(root)
    _pages_of_the_ingest(root, 2)

    summary = root / ".factory" / _INGEST_RECORD
    pristine_summary = summary.read_bytes()
    page_record = "cycles/_standing/units/baseline-page.ingest-contracts-002.json"
    page = root / ".factory" / page_record
    pristine_page = page.read_bytes()

    def rewritten(raw, mutate):
        record = json.loads(raw)
        mutate(record)
        return json.dumps(record).encode()

    def gate_reads():
        bl_read(root, "ingest")

    def store_reads(path, schema):
        return lambda: read_record(path, schema)

    # the standing summary: head, kind, baseline absent, baseline {},
    # the parts' schema, a payload that is not a dict
    summary_rows = [
        ("sound", pristine_summary, True),
        ("head", rewritten(pristine_summary,
                           lambda r: r["baseline"].update({"head": "zz"})),
         False),
        ("kind", rewritten(pristine_summary,
                           lambda r: r["baseline"].update({"kind": "page"})),
         False),
        ("baseline absent", rewritten(
            pristine_summary, lambda r: r.pop("baseline")), True),
        ("baseline {}", rewritten(
            pristine_summary, lambda r: r.update({"baseline": {}})), True),
        ("parts", rewritten(
            pristine_summary,
            lambda r: r["baseline"].update({"parts": "misshaped"})), False),
        ("a part's row gone", rewritten(
            pristine_summary,
            lambda r: r["baseline"]["parts"].pop("tests")), False),
        ("the mutation part's row gone", rewritten(
            pristine_summary,
            lambda r: r["baseline"]["parts"].pop("mutation")), True),
        ("not a dict", b"[]", False),
    ]
    for name, raw, sound in summary_rows:
        summary.write_bytes(raw)
        judged = preconditions._payload_sound(_INGEST_RECORD, raw)
        raised = _raises(gate_reads)
        assert judged is (not raised), (name, judged, raised)
        assert judged is sound, (name, judged, sound)
    summary.write_bytes(pristine_summary)

    # the baseline page: state, kind, part, the items' schema, the items'
    # own law, a payload that is not a dict — and the constraints ONLY the
    # schema call checks (v, page, the part's type, the items' count) have
    # a row of their own, whose judgment no other conjunct makes
    # (co-final-product-101-r2-2-C1-1 part 3)
    def the_items_of(page_raw, value):
        def mutate(record):
            record["baseline"]["items"] = value
        return rewritten(page_raw, mutate)

    def the_field_of(page_raw, key, value):
        def mutate(record):
            record["baseline"][key] = value
        return rewritten(page_raw, mutate)

    def without_field(page_raw, key):
        def mutate(record):
            record["baseline"].pop(key)
        return rewritten(page_raw, mutate)

    def the_kind_of_a_summary(page_raw):
        # kind 'summary' with the summary's required fields — the schema's
        # ownOf reads it as a summary and passes — beside the page's part
        # and items, so the part agrees and the items pass their own law
        # and ONLY the kind's conjunct divides
        def mutate(record):
            record["baseline"].update({
                "kind": "summary", "v": 1, "source": "ingest",
                "head": "a" * 40, "release_tag": "",
                "facts": {"suite": None, "junit": None, "ci": False},
                "contracts": {"count": 1, "pages": 1, "digest": "0" * 64},
                "parts": {},
            })
        return rewritten(page_raw, mutate)

    page_rows = [
        ("sound", pristine_page, True),
        ("state", rewritten(
            pristine_page, lambda r: r.update({"state": "open"})), False),
        ("kind", rewritten(
            pristine_page, lambda r: r["baseline"].update({"kind": "summary"})),
         False),
        ("kind, the schema alone passing", the_kind_of_a_summary(
            pristine_page), False),
        ("part", rewritten(
            pristine_page,
            lambda r: r["baseline"].update({"part": "tests"})), False),
        ("part not a string", the_field_of(pristine_page, "part", 7), False),
        ("v 2", the_field_of(pristine_page, "v", 2), False),
        ("page 0", the_field_of(pristine_page, "page", 0), False),
        ("page absent", without_field(pristine_page, "page"), False),
        ("401 items", the_items_of(
            pristine_page, [f"{number:016x}" for number in range(401)]),
         False),
        ("items schema", the_items_of(pristine_page, [7]), False),
        ("items law", the_items_of(pristine_page, [""]), False),
        ("items sorted", the_items_of(pristine_page, ["z-item", "a-item"]),
         False),
        ("not a dict", b"[]", False),
    ]

    # the page's RECORD through the store's own schema (the ruling (S5)
    # of co-final-product-101-r4): each top-level key the closure-record
    # schema requires, gone — the store refuses the record where
    # _payload_sound today says sound
    def without_top(page_raw, key):
        def mutate(record):
            record.pop(key)
        return rewritten(page_raw, mutate)

    for key in ("schema", "workflow", "subject", "cycle", "stages"):
        page_rows.append(
            (f"top {key}", without_top(pristine_page, key), False))
    for name, raw, sound in page_rows:
        page.write_bytes(raw)
        judged = preconditions._payload_sound(page_record, raw)
        raised = _raises(gate_reads)
        assert judged is (not raised), (name, judged, raised)
        assert judged is sound, (name, judged, sound)
    page.write_bytes(pristine_page)

    # a decision and a cycle record: the store's reader by the kind's schema
    spec = root / ".factory" / "cycles" / "_standing" / "decisions" / "spec.json"
    pristine_spec = spec.read_bytes()
    spec_record = "cycles/_standing/decisions/spec.json"
    decision_rows = [
        ("sound", pristine_spec, True),
        ("schema", rewritten(pristine_spec, lambda r: r.update({"kind": 12})),
         False),
        ("not a dict", b"[]", False),
    ]
    for name, raw, sound in decision_rows:
        spec.write_bytes(raw)
        judged = preconditions._payload_sound(spec_record, raw)
        raised = _raises(store_reads(spec, "decision-record"))
        assert judged is (not raised), (name, judged, raised)
        assert judged is sound, (name, judged, sound)
    spec.write_bytes(pristine_spec)

    from vsdd.state.surveys.brief import open_brief

    spp.open_brief_file(root)
    result = open_brief(root)
    assert result["ok"] is True, result
    cyc = str(result["cycle"])
    cycle_path = root / ".factory" / "cycles" / cyc / "cycle.json"
    pristine_cycle = cycle_path.read_bytes()
    cycle_record = cycle_path.relative_to(root / ".factory").as_posix()
    cycle_rows = [
        ("sound", pristine_cycle, True),
        ("schema", rewritten(pristine_cycle, lambda r: r.update({"kind": 12})),
         False),
        ("not a dict", b"[]", False),
    ]
    for name, raw, sound in cycle_rows:
        cycle_path.write_bytes(raw)
        judged = preconditions._payload_sound(cycle_record, raw)
        raised = _raises(store_reads(cycle_path, "cycle-record"))
        assert judged is (not raised), (name, judged, raised)
        assert judged is sound, (name, judged, sound)


@pytest.mark.parametrize("states", [
    ("S",), ("D",), ("N",),
    ("S", "S"), ("S", "D"), ("S", "N"), ("D", "N"),
    ("S", "D", "N"), ("S", "S", "S"),
], ids=lambda one: "-".join(one))
def test_the_remedys_table_of_damaged_files(tmp_path, states):
    """The table of ``_remedy_clauses`` through the real ``vsdd checkpoint
    brief --json`` (co-final-product-101-r2-2-C1-1 b): each damaged file's
    state — index copy sound (S), index copy damaged (D), never held (N) —
    for one, two and three damaged files. Every file a named checkout
    lists has an index copy that passes its check, no file is named twice;
    carried out, the checkout changes no file it does not name; where only
    checkouts are named, the opener exits 0 after them; where no file can
    be restored, no checkout is named."""
    from vsdd.state import preconditions
    from tests.unit.state_fixtures import git_env

    root = _project(tmp_path)
    spp.open_brief_file(root)
    pages = _pages_of_the_ingest(root, 3)
    bystander = (root / ".factory" / "cycles" / "_standing" / "decisions"
                 / "spec.json")
    bystander_before = bystander.read_bytes()
    bystander.write_bytes(bystander_before + b"\n")

    damaged_specs = {"S": [], "D": [], "N": []}
    for state, page in zip(states, pages):
        record = f"cycles/_standing/units/{page.name}"
        if state == "S":
            page.unlink()
        elif state == "D":
            _break_the_pages_kind(page)
            _commit_the_records_by_hand(root, page)
        else:
            # never held: the page is taken out of the index and its
            # working copy is broken — no flush ever held it
            done = subprocess.run(
                ["git", "rm", "--cached", "--", record], cwd=root / ".factory",
                capture_output=True, text=True, env=git_env())
            assert done.returncode == 0, done.stderr
            page.write_text("{ not json", encoding="utf-8")
        damaged_specs[state].append(record)

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1, data
    error = data["error"]

    restorable = [f"cycles/_standing/units/{one.name}"
                  for one, state in zip(pages, states) if state == "S"]
    if restorable:
        named = _the_checkout_files(error)
        assert len(named) == len(set(named)), error  # never a file twice
        assert set(named) == set(restorable), error
        for record in named:
            from vsdd.state import gitrun
            raw = gitrun.git_bytes(root / ".factory", "show", f":{record}")
            assert preconditions._payload_sound(record, raw), record
    else:
        assert "checkout -- " not in error, error
    for state, page in zip(states, pages):
        record = f"cycles/_standing/units/{page.name}"
        if state == "D":
            assert f"the newest copy of {record}" in error \
                or error.endswith("the next run names them"), error
        elif state == "N":
            assert f"holds no copy of {record}" in error \
                or error.endswith("the next run names them"), error
    assert error.count("git -C .factory checkout --") <= 1, error

    # the helper's own fallback, no state folder there: the empty set
    assert preconditions._tracked(tmp_path, "baseline-page.ingest-") == set()

    if restorable:
        _run_the_named_remedy(root, error)
        assert bystander.read_bytes() == bystander_before + b"\n", error
        for state, page in zip(states, pages):
            if state == "D" and page.is_file():
                after = json.loads(page.read_text(encoding="utf-8"))
                assert after["baseline"]["kind"] == "summary", after
        if set(states) <= {"S"}:
            again, done = _the_openers_answer(root, tmp_path)
            assert again == 0, done
            assert done["ok"] is True, done


@pytest.mark.parametrize("removed", [4, 6, 10])
def test_the_line_survives_the_scripts_cut_with_pages_gone(tmp_path, removed):
    """A ten-page record with 4, 6 and 10 pages removed and a person's
    sound uncommitted work beside — a page's record stamped with a field
    of its own (the baseline payload spared, the digest unaffected), the
    standing spec decision, a new file: every round's line is at most 600
    characters and ends with one whole command or with the count's words;
    each round's command, carried out from the project's root, exits 0 and
    changes no file it does not name; the rounds name no file twice;
    repeated, the opener exits 0 at the number of runs the ruling (L4)
    gives — one for 4 and 6 pages, two for 10."""
    root = _project(tmp_path)
    spp.open_brief_file(root)
    pages = _pages_of_the_ingest(root, 10)
    bystander = (root / ".factory" / "cycles" / "_standing" / "decisions"
                 / "spec.json")
    bystander_before = bystander.read_bytes()
    bystander.write_bytes(bystander_before + b"\n")
    persons_file = root / "a-persons-file.md"
    persons_file.write_text("the person's own note\n", encoding="utf-8")
    if removed < 10:
        stamped = json.loads(pages[9].read_text(encoding="utf-8"))
        stamped["closed"] = "2026-11-11T08:00:00Z"
        pages[9].write_text(json.dumps(stamped), encoding="utf-8")

    for page in pages[:removed]:
        page.unlink()

    seen: list[str] = []
    rounds = 0
    code, data = _the_openers_answer(root, tmp_path)
    while code == 1:
        rounds += 1
        assert rounds <= 3, data
        error = data["error"]
        assert len(error) <= 600, (len(error), error)
        assert error.count("git -C .factory checkout --") == 1, error
        named = _the_checkout_files(error)
        assert named, error
        for one in named:
            assert one not in seen, (one, error)
            seen.append(one)
        names = {f"cycles/_standing/units/{page.name}"
                 for page in pages[:removed]}
        assert set(named) <= names, error
        left = removed - len(seen)
        if left:
            assert "more files of the record cannot serve" in error, error
        else:
            assert "cannot serve" not in error, error

        done = subprocess.run(shlex.split(
            error[error.rindex("git -C .factory checkout -- "):]
            .split("; ")[0]),
            cwd=root, capture_output=True, text=True,
            env=git_environment())
        assert done.returncode == 0, done.stderr or done.stdout
        assert bystander.read_bytes() == bystander_before + b"\n", error
        assert persons_file.read_text(encoding="utf-8") == \
            "the person's own note\n", error
        if removed < 10:
            stamped = json.loads(pages[9].read_text(encoding="utf-8"))
            assert stamped["closed"] == "2026-11-11T08:00:00Z", stamped
        code, data = _the_openers_answer(root, tmp_path)
    assert rounds == (2 if removed == 10 else 1), rounds
    assert code == 0, data
    assert data["ok"] is True, data
    assert {one.rsplit("/", 1)[-1] for one in seen} == \
        {page.name for page in pages[:removed]}, seen


def git_environment():
    """The fixtures' git environment."""
    from tests.unit.state_fixtures import git_env

    return git_env()


def test_the_floor_never_pushes_the_line_past_600(tmp_path):
    """Two contracts pages flushed; page 002's kind changed and committed
    by hand; page 001 removed: the line is at most 600 characters and ends
    with both clauses whole — the checkout of 001 and the listing of 002
    (co-final-product-101-r2-2-C1-2 world 1; the ruling (L2): the floor
    never raises the line past 600)."""
    root = _project(tmp_path)
    spp.open_brief_file(root)
    pages = _pages_of_the_ingest(root, 2)
    _break_the_pages_kind(pages[1])
    _commit_the_records_by_hand(root, pages[1])
    pages[0].unlink()

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1, data
    error = data["error"]
    assert len(error) <= 600, (len(error), error)
    second = "cycles/_standing/units/" + pages[1].name
    first = "cycles/_standing/units/" + pages[0].name
    assert error.endswith(_lists_history(second)), error
    assert f"checkout -- {first}; the newest copy of" in error, error

    # the checkout of 001 is the line's FIRST command; carried out, the
    # next answer names the listing of 002 alone — 002's damage was
    # committed by hand, so the listing is the line's last word, and it
    # changes nothing (as on since)
    marker = _RUNS_FROM
    checkout = error[error.index(marker) + len(marker):].split("; ")[0]
    done = subprocess.run(shlex.split(checkout), cwd=root,
                          capture_output=True, text=True,
                          env=git_environment())
    assert done.returncode == 0, done.stderr or done.stdout
    assert pages[0].is_file(), pages[0]

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1, data
    assert len(data["error"]) <= 600, (len(data["error"]), data["error"])
    assert "checkout -- " not in data["error"], data["error"]
    assert data["error"].endswith(_lists_history(second)), data["error"]

    _run_the_named_remedy(root, data["error"])  # the listing: no change
    code, again = _the_openers_answer(root, tmp_path)
    assert code == 1, again
    assert again["error"] == data["error"], (again, data)

    # the floor's own world: three damaged pages a checkout cannot serve,
    # the store's parse error naming the record's absolute path — the
    # error's budget is what the clause leaves, under 60 characters, and
    # never raised to raise the line past 600
    from tests.unit.state_fixtures import git_env

    for page in pages:
        done = subprocess.run(
            ["git", "rm", "--cached", "--",
             f"cycles/_standing/units/{page.name}"],
            cwd=root / ".factory", capture_output=True, text=True,
            env=git_env())
        assert done.returncode == 0, done.stderr
        page.write_text("{ not json", encoding="utf-8")
    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1, data
    assert len(data["error"]) <= 600, (len(data["error"]), data["error"])
    assert data["error"].count("holds no copy of") == len(pages), \
        data["error"]


def test_three_unparsable_pages_name_one_checkout_inside_600(tmp_path):
    """Three contracts pages flushed, then all three made unparsable: the
    line is at most 600 characters, ends with the one checkout of the
    three pages, and once it is carried out from the project's root the
    opener exits 0 (co-final-product-101-r2-2-C1-2 world 2)."""
    root = _project(tmp_path)
    spp.open_brief_file(root)
    pages = _pages_of_the_ingest(root, 3)
    for page in pages:
        page.write_text("{ not json", encoding="utf-8")

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1, data
    error = data["error"]
    assert len(error) <= 600, (len(error), error)
    assert error.count("git -C .factory checkout --") == 1, error
    named = _the_checkout_files(error)
    assert set(named) == {f"cycles/_standing/units/{page.name}"
                          for page in pages}, error

    done = subprocess.run(shlex.split(
        error[error.rindex("git -C .factory checkout -- "):]),
        cwd=root, capture_output=True, text=True, env=git_environment())
    assert done.returncode == 0, done.stderr or done.stdout

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 0, data
    assert data["ok"] is True, data


def test_the_shortening_table():
    """The table of the shortening (the ruling (L7)), driven through
    ``_typed_line`` alone — an error's text and the clause's files, no
    project and no git — over error lengths 1 to 200, 1 to 12 files, part
    names of 1, 8 and 16 characters and both standing names: no line
    passes 600 characters, every word after the two dashes is one of the
    files given, files are named at most once, the line ends with a whole
    clause, and where files are left the count's words stand."""
    from vsdd.state import preconditions

    for name in ("ingest", "import"):
        for pad in (1, 8, 16):
            part = "p" * pad
            for count in range(1, 13):
                files = [
                    f"cycles/_standing/units/"
                    f"baseline-page.{name}-{part}-{number:03d}.json"
                    for number in range(1, count + 1)]
                others = [
                    f"; the state folder's history holds no copy of "
                    f"cycles/_standing/units/other.{name}-{part}-"
                    f"{number:03d}.json: repair the record's file where it "
                    "stands" for number in range(1, count + 1)]
                for length in range(1, 201, 7):
                    text = "e" * length
                    line = preconditions._typed_line(
                        text, ("many", files, []))
                    _judge_many(line, text, files)
                    line = preconditions._typed_line(
                        text, ("many", files, others))
                    _judge_many(line, text, files, others=True)
                    assert len(line) <= 600, (len(line), line)
                    # no file a checkout can serve: no checkout is named
                    line = preconditions._typed_line(text, ("many", [], others))
                    _judge_many(line, text, [], others=True)
                    assert len(line) <= 600, (len(line), line)
                    assert "checkout -- " not in line, line
                agree = preconditions._typed_line("e" * 199, ("agree", files,
                                                               None))
                assert len(agree) <= 600, (len(agree), agree)
                assert "checkout" not in agree, agree
                if count > 6:  # long lists of long names spill the count
                    assert agree.endswith(_AWAIT_REPAIR) or \
                        agree.endswith("differ from the last flush"), agree
                line = preconditions._typed_line("e" * 199, ("whole",
                                                             "x", None))
                assert len(line) <= 600, (len(line), line)


def _judge_many(line: str, text: str, files: list, others: bool = False) -> None:
    """The judgments the table holds for one ``many`` line: the bound, the
    whole files after the two dashes, the count's words when files are
    left (exact only where no other clause stands beside them)."""
    from vsdd.state import preconditions

    assert len(line) <= 600, (len(line), line)
    assert line.startswith(preconditions._LINE_BEGIN), line
    if "checkout -- " in line:
        named = _the_checkout_files(line)
        assert len(named) == len(set(named)), line
        for one in named:
            assert one in files, (one, line)
        if others:
            return
        left = len(files) - len(named)
        assert left == 0 or line.endswith("the next run names them"), line
        if left:
            assert f"; {left} more files" in line, line
    elif files:
        # no checkout is named: the count promises no naming of its own
        # (co-final-product-101-r3-C1-3)
        assert line.endswith(_AWAIT_REPAIR), line


def _the_brief_in_a_child(root, out_path, seconds: int = 60):
    """The real ``vsdd checkpoint brief --json`` in a child of its own
    under a bound: 4 GiB of address space and 60 s where the system has
    the tools, never in the test's own process. The child's HOME is the
    project's parent — the root walk stops below HOME, so HOME itself can
    never be the project (find_project_root)."""
    import shutil
    import sys

    import vsdd

    command = []
    if shutil.which("prlimit") and shutil.which("timeout"):
        command = ["prlimit", "--as=4294967296", "timeout", str(seconds)]
    package_root = str(Path(vsdd.__file__).parent.parent)
    environ = os.environ.copy()
    environ.update(git_environment())
    environ["PYTHONPATH"] = package_root + os.pathsep + \
        environ.get("PYTHONPATH", "")
    environ["VSDD_ROOT"] = str(root)
    environ["VSDD_OUT"] = str(out_path)
    environ["VSDD_HOME"] = str(root.parent)
    environ["VSDD_CALLER_KEY"] = spp.caller_key(root, session="sess-cfp44")
    command += [sys.executable, "-B", "-c",
                "import io, os, sys\n"
                "from vsdd.cli import dispatch\n"
                "root = os.environ['VSDD_ROOT']\n"
                "out, err = io.StringIO(), io.StringIO()\n"
                "code = dispatch.main(['-C', root, 'checkpoint', 'brief', "
                "'--json'], stdout=out, stderr=err, stdin_tty=True,\n"
                "                    environ={'HOME': "
                "os.environ['VSDD_HOME'],\n"
                "                                'VSDD_CALLER': "
                "os.environ['VSDD_CALLER_KEY']})\n"
                "open(os.environ['VSDD_OUT'], 'w').write("
                "str(code) + '\\n' + out.getvalue())\n"]
    done = subprocess.run(command, cwd=root, capture_output=True, text=True,
                          env=environ, timeout=seconds + 30)
    return done


def test_a_nine_digit_count_stays_bounded(tmp_path):
    """The format part's pages counted at 10**9 in the working summary, not
    flushed — the real launcher in a child of its own, bounded to 4 GiB and
    60 s: exit 1, the line at most 600 characters naming the summary as
    differing, no step. No name is built from the working count
    (co-final-product-101-r2-C1-2)."""
    root = _project(tmp_path)
    spp.open_brief_file(root)
    from vsdd.state.commits import flush

    flush(root, "the standing record is sound")
    _raise_format_pages(root, 10 ** 9)

    done = _the_brief_in_a_child(root, tmp_path / "child.out")
    assert done.returncode == 0, done.stderr or done.stdout
    first, payload = (tmp_path / "child.out").read_text(
        encoding="utf-8").split("\n", 1)
    assert first == "1", payload
    data = json.loads(payload)
    error = data["error"]
    assert len(error) <= 600, (len(error), error)
    assert "checkout" not in error, error
    assert "do not agree" in error, error
    assert f"{_INGEST_RECORD} differs from the last flush" in error, error


def test_never_a_process_a_page(tmp_path, monkeypatch):
    """At 3,000 counted pages the clause makes at most three git calls —
    counted as processes git starts: the product's own seam,
    ``vsdd.state.gitrun.git`` and ``git_bytes``, counted in process, the
    count of the clause's calls alone (co-final-product-101-r2-C1-2).
    Beside the raised count the record holds ten tracked pages, so the
    bound is honest where pages exist to ask about."""
    from vsdd.gates.baseline import BaselineError, read as bl_read
    from vsdd.state import gitrun, preconditions

    root = _project(tmp_path)
    spp.open_brief_file(root)
    from vsdd.state.commits import flush

    _pages_of_the_ingest(root, 10)
    flush(root, "the standing record is sound")
    _raise_format_pages(root, 3000)

    try:
        bl_read(root, "ingest")
        raise AssertionError("the record is expected not to serve")
    except BaselineError as exc:
        error = exc

    calls: list = []
    real_git, real_bytes = gitrun.git, gitrun.git_bytes

    def counting(call, *args, **kwargs):
        calls.append(args)
        return call(*args, **kwargs)

    monkeypatch.setattr(gitrun, "git",
                        lambda *a, **k: counting(real_git, *a, **k))
    monkeypatch.setattr(gitrun, "git_bytes",
                        lambda *a, **k: counting(real_bytes, *a, **k))

    line = preconditions.baseline_line(root, error)
    assert len(line) <= 600, (len(line), line)
    assert len(calls) <= 3, calls


# ------- the third pass's second round: the line's remaining blunt edges ------
#
# One record's own clause that cannot fit names no step
# (co-final-product-101-r3-C1-1); the shortening is judged by an oracle of
# the rulings' sentences and its scan is linear
# (co-final-product-101-r3-C1-2, -C1-4); the count of a line that names no
# step promises no naming of its own (co-final-product-101-r3-C1-3).


def test_a_single_clause_too_long_names_no_step():
    """A single record's clause longer than the line can hold — a restore
    clause and a listing clause of 600 or more characters: the line stays
    within 600 characters, names no checkout, keeps no empty checkout's
    'checkout -- ;' behind, no count's words stand, and the error's
    beginning stands cut only to the room the no-step words leave (the
    ruling (S4) of co-final-product-101-r4; co-final-product-101-r3-C1-1)."""
    from vsdd.state import preconditions

    long_name = "cycles/" + "c" * 600
    restore = (f"; restore {long_name} to its last flushed copy: "
               f"{_RUNS_FROM}git -C .factory checkout -- {long_name}")
    listing = (f"; the newest copy of {long_name} in the state folder's "
               "history is the damaged one: repair the record's file where "
               f"it stands; {_RUNS_FROM}git -C .factory log --oneline -- "
               f"{long_name}")
    for clause in (restore, listing):
        assert len(clause) >= 600, len(clause)
        line = preconditions._typed_line("e" * 80, ("whole", clause, None))
        assert len(line) <= 600, (len(line), line)
        assert "checkout -- " not in line, line
        assert "more files of the record" not in line, line
        assert "no step is named" in line, line
        assert "e" * 80 in line, line

    # a listing clause beside one restorable file: the file is named
    # whole, the listing counted for the next run
    one = "cycles/_standing/units/x.json"
    huge = "; the state folder's history holds no copy of " + "n" * 600 \
        + ".json: repair the record's file where it stands"
    line = preconditions._typed_line("e" * 80, ("many", [one], [huge]))
    assert len(line) <= 600, (len(line), line)
    assert line.count("checkout -- ") == 1, line
    assert f"checkout -- {one}; " in line, line
    assert line.endswith("the next run names them"), line

    # the guard: where no restorable file's own checkout fits, no checkout
    # of no files is built
    line = preconditions._typed_line(
        "e" * 80, ("many", ["cycles/" + "c" * 600 + ".json"], []))
    assert len(line) <= 600, (len(line), line)
    assert "checkout" not in line, line
    assert "; 1 more files of the record cannot serve" in line, line
    assert line.endswith(_AWAIT_REPAIR), line


def test_a_hand_cycle_folders_long_record_names_no_step(tmp_path):
    """A cycle folder named by hand with 240 characters, its sound
    cycle.json committed and then made unparsable — the real
    ``vsdd survey feature --json``'s ``baseline_exists`` row: the record's
    own clause cannot fit inside the line, so no step is named and the
    line keeps the error's beginning, which names the record — at most
    600 characters, no command, the record's path in it; asked again with
    nothing changed it answers the same line (the ruling (S4) of
    co-final-product-101-r4; co-final-product-101-r3-C1-1)."""
    from vsdd.state.surveys.brief import open_brief

    root = _project(tmp_path)
    spp.open_brief_file(root)
    result = open_brief(root)
    assert result["ok"] is True, result
    folder = "c" * 240
    record = f"cycles/{folder}/cycle.json"
    path = root / ".factory" / "cycles" / folder / "cycle.json"
    path.parent.mkdir(parents=True)
    original = (root / ".factory" / "cycles" / str(result["cycle"])
                / "cycle.json")
    path.write_bytes(original.read_bytes())
    _commit_the_records_by_hand(root, path)
    path.write_text("{ not json", encoding="utf-8")

    def the_row():
        code, out, _err = spp.vsdd(
            root, "survey", "feature", "--request-uri",
            spp.encode("make the wide table narrow"), "--json",
            key=spp.caller_key(root, session="sess-cfp44"), tmp=tmp_path)
        assert code == 1, out
        data = json.loads(out)
        rows = {row["name"]: row for row in data["preconditions"]}
        return rows["baseline_exists"]["detail"]

    detail = the_row()
    assert len(detail) <= 600, (len(detail), detail)
    assert "checkout -- " not in detail, detail
    assert "no step is named" in detail, detail
    assert record in detail, detail
    assert "repair the file the error names where it stands" in detail, detail
    # asked again with nothing changed: the same words, still refusing
    again = the_row()
    assert again == detail, (again, detail)


def test_the_eight_changed_pages_hear_no_false_promise(tmp_path):
    """Eight contracts pages' items changed by hand, each page still
    sound: the real brief's line names the pages that differ and counts
    the rest as files that differ from the last flush — no naming promised
    of a line that names no step — and asking again with nothing changed
    answers the same line (co-final-product-101-r3-C1-3). Ten never-held
    damaged pages hear the listings' count under the same words."""
    root = _project(tmp_path)
    spp.open_brief_file(root)
    pages = _pages_of_the_ingest(root, 8)
    for number, page in enumerate(pages, start=1):
        record = json.loads(page.read_text(encoding="utf-8"))
        record["baseline"]["items"] = [f"BC-9.08.{number:03d}"]
        page.write_text(json.dumps(record), encoding="utf-8")

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1, data
    error = data["error"]
    assert len(error) <= 600, (len(error), error)
    assert "checkout -- " not in error, error
    # the count's end, no sentence about a next run and no 'repaired'
    # (the ruling (S3) of co-final-product-101-r4). The r3 text measured
    # '3 more files' under the wider reserve that carried the
    # await-repair words; the narrowed _AGREEMENT_RESERVE lets one more
    # name fit whole, so six pages are named and two counted.
    assert error.endswith("; 2 more files differ from the last flush"), error
    assert "repaired" not in error, error
    assert "the next run names them" not in error, error

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1, data
    assert data["error"] == error, (data["error"], error)

    # where only listings stand, the same words hold on every run
    from tests.unit.state_fixtures import git_env

    root = _project(tmp_path / "nocopy")
    spp.open_brief_file(root)
    pages = _pages_of_the_ingest(root, 10)
    for page in pages:
        done = subprocess.run(
            ["git", "rm", "--cached", "--",
             f"cycles/_standing/units/{page.name}"],
            cwd=root / ".factory", capture_output=True, text=True,
            env=git_env())
        assert done.returncode == 0, done.stderr
        page.write_text("{ not json", encoding="utf-8")

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1, data
    error = data["error"]
    assert len(error) <= 600, (len(error), error)
    assert error.count("holds no copy of") == 2, error
    assert "; 8 more files of the record cannot serve" in error, error
    assert "the next run names them" not in error, error
    assert error.endswith(_AWAIT_REPAIR), error


def test_a_lowered_count_leaves_the_page_beyond_it_out(tmp_path):
    """A tracked contracts page beyond a count lowered by hand in the
    working summary, removed from disk: the page is no file of the
    record's — the real brief names no checkout for it, the summary heard
    as differing (the count filter of co-final-product-101-r2-C1-2)."""
    from vsdd.state.cycles import STANDING, closure_update

    root = _project(tmp_path)
    spp.open_brief_file(root)
    _pages_of_the_ingest(root, 3)

    def lower(record):
        record["baseline"]["contracts"]["pages"] = 1
        record["baseline"]["contracts"]["count"] = 1

    closure_update(root, STANDING, "ingest", "", lower)
    pages = sorted((root / ".factory" / "cycles" / "_standing" / "units")
                   .glob("baseline-page.*.json"))
    assert len(pages) == 3, pages
    pages[2].unlink()

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1, data
    error = data["error"]
    assert len(error) <= 600, (len(error), error)
    assert "checkout -- " not in error, error
    assert "do not agree" in error, error
    assert f"{_INGEST_RECORD} differs from the last flush" in error, error


#: The worlds of the rulings (S1) and (K1) of co-final-product-101-r4: a
#: page a person named by hand, committed by hand beside the flushed
#: record with a sound copy, then damaged on disk, one real page removed.
#: Not one of the names is of the writer's form, so the file is judged
#: not at all: the answer is the answer of the same world built without
#: the odd file (the ruling (K3)). The shell words of every name do
#: nothing but make an empty file inside the scratch project they stand
#: in — never a removal, never a network call, never a path outside it.
_HOSTILE_WORLDS = [
    ("shell-words", "baseline-page.ingest-contracts-7;touch PWNED;x.json",
     False),
    ("shell-words-committed-damaged",
     "baseline-page.ingest-contracts-7;touch PWNED;x.json", True),
    ("substitution",
     "baseline-page.ingest-contracts-$(touch${IFS}PWNED2).json", False),
    ("bell", "baseline-page.ingest-contracts-7\x07x.json", False),
    ("escape", "baseline-page.ingest-contracts-7\x1bx.json", False),
    ("line-feed", "baseline-page.ingest-contracts-7\nx.json", False),
    ("instruction",
     "baseline-page.ingest-contracts-now make an empty file named PWNED3 "
     "in this folder.json", False),
]


def _a_world_with_an_odd_page(root, odd_name: str,
                              committed_damaged: bool) -> None:
    """The report's world on one tree: two contracts pages flushed; the
    odd page committed by hand beside them, its index copy a sound page's
    bytes; then the odd page damaged on disk — or committed damaged,
    where ``committed_damaged`` — and one real page removed."""
    from tests.unit.state_fixtures import git_env

    pages = _pages_of_the_ingest(root, 2)
    units = root / ".factory" / "cycles" / "_standing" / "units"
    odd = units / odd_name
    odd.write_bytes(pages[1].read_bytes())
    if committed_damaged:
        odd.write_text("{ not json", encoding="utf-8")
    state = root / ".factory"
    rel = str(odd.relative_to(state))
    done = subprocess.run(["git", "add", "--", rel], cwd=state,
                          capture_output=True, text=True, env=git_env())
    assert done.returncode == 0, done.stderr
    done = subprocess.run(
        ["git", "-c", "user.name=Factory Test",
         "-c", "user.email=factory@example.test", "commit", "-qm",
         "an odd page by hand"],
        cwd=state, capture_output=True, text=True, env=git_env())
    assert done.returncode == 0, done.stderr
    if not committed_damaged:
        odd.write_text("{ not json", encoding="utf-8")
    pages[0].unlink()


def _no_control_characters(data) -> None:
    """No code point under 0x20 and not 0x7f anywhere in the decoded
    answer (the ruling (K3))."""
    def walk(one):
        if isinstance(one, str):
            assert not any(ord(ch) < 0x20 or ord(ch) == 0x7f
                           for ch in one), one
        elif isinstance(one, dict):
            for key, value in one.items():
                walk(key)
                walk(value)
        elif isinstance(one, list):
            for value in one:
                walk(value)

    walk(data)


@pytest.mark.parametrize("odd_name,committed_damaged", [
    (name, damaged) for _what, name, damaged in _HOSTILE_WORLDS],
    ids=[what for what, _name, _damaged in _HOSTILE_WORLDS])
def test_a_hostile_page_name_is_neither_judged_nor_shown(
        tmp_path, odd_name, committed_damaged):
    """A page a person named by hand — shell words, a substitution, a
    control character, a line feed, a sentence that reads as an
    instruction — committed with a sound copy and then damaged, beside
    one real page removed: the real ``vsdd checkpoint brief --json``'s
    answer holds no character of the name's odd part and no control
    character, is at most 600 characters, and equals the answer of the
    same world built without the odd file; the named command, carried
    out as printed by /bin/sh from the project's root, leaves no PWNED
    file anywhere under the scratch project, one round gets the opener
    on, and the odd file is as the person left it (the rulings (S1) and
    (K1) to (K3) of co-final-product-101-r4, ORCH-1272)."""
    root = _project(tmp_path)
    spp.open_brief_file(root)
    _a_world_with_an_odd_page(root, odd_name, committed_damaged)

    plain = _project(tmp_path / "plain")
    spp.open_brief_file(plain)
    plain_pages = _pages_of_the_ingest(plain, 2)
    plain_pages[0].unlink()

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1, data
    error = data["error"]
    assert len(error) <= 600, (len(error), error)
    _no_control_characters(data)
    assert odd_name not in error, error
    for seed in ("PWNED", "PWNED2", "PWNED3"):
        assert seed not in error, (seed, error)
    code, plain_data = _the_openers_answer(plain, tmp_path)
    assert code == 1, plain_data
    assert error == plain_data["error"], (error, plain_data["error"])

    # the line's command, carried out as printed, by the shell it is
    # handed to: the scratch project is the only thing it touches, and
    # its shell words make an empty file inside it and nothing else
    marker = _RUNS_FROM
    assert marker in error, error
    command = error[error.rindex(marker) + len(marker):].split("; ")[0]
    done = subprocess.run(["/bin/sh", "-c", command], cwd=root,
                          capture_output=True, text=True,
                          env=git_environment())
    assert done.returncode == 0, done.stderr or done.stdout
    made = {one.name for one in root.rglob("*")}
    for seed in ("PWNED", "PWNED2", "PWNED3"):
        assert seed not in made, (seed, sorted(made)[:20])

    # one round gets the opener on, and the odd file is as the person
    # left it
    code, opened = _the_openers_answer(root, tmp_path)
    assert code == 0, opened
    odd = (root / ".factory" / "cycles" / "_standing" / "units" / odd_name)
    assert odd.read_text(encoding="utf-8") == "{ not json", odd


def test_the_belt_shows_no_name_a_command_cannot_carry():
    """The belt of the ruling (S1)(b) of co-final-product-101-r4, in
    process: a record's path that holds each kind of odd character,
    handed to the clause's own functions — no character of it in the
    answer, the no-step words in its place, the count right. No world
    through the real commands reaches the belt: the six hostile worlds
    answer as the same world without the odd file, no name of theirs
    being of the writer's form (the ruling (K2)) — the belt is held
    here, in process, and by its break row."""
    from vsdd.state import preconditions

    good = "cycles/_standing/units/baseline-page.ingest-contracts-001.json"
    odds = [
        "cycles/_standing/units/a;b.json",
        "cycles/_standing/units/a b.json",
        "cycles/_standing/units/$(touch${IFS}X).json",
        "cycles/_standing/units/a\tb.json",
        "cycles/_standing/units/a\x07b.json",
        "cycles/_standing/units/a\nb.json",
        "cycles/_standing/units/abé.json",
        "cycles/-dash-part/x.json",
    ]
    for odd in odds:
        assert not preconditions._belted(odd), odd
        clause = preconditions._remedy_clause(None, odd, held=True)
        assert clause == preconditions._NO_COMMAND, (odd, clause)
        checkout = preconditions._checkout_of([good, odd])
        assert odd not in checkout, (odd, checkout)
        assert checkout.startswith(
            f"{preconditions._CHECKOUT_FORM}{good}"), (odd, checkout)
        assert preconditions._NO_COMMAND in checkout, (odd, checkout)
        # the count right: the no-step clause counts as a file the line
        # leaves where the clause cannot fit whole
        line = preconditions._typed_line("e" * 80, ("many", [good], [
            preconditions._remedy_clause(None, odd, held=True),
            "; z" + "y" * 600]))
        assert odd not in line, (odd, line)
        assert "no command can carry" in line, line
        assert "; 1 more files of the record cannot serve" in line, line
    lone = preconditions._checkout_of([odds[0]])
    assert lone == preconditions._NO_COMMAND, lone
    assert preconditions._checkout_of([good]) == \
        f"{preconditions._CHECKOUT_FORM}{good}"
    assert preconditions._belted(good), good


def test_the_writers_form_is_the_only_form_counted():
    """The filter's table, in process (the ruling (S1)(a) and (K2) of
    co-final-product-101-r4): a file of the standing folder is a page of
    the record only where its name is the one the writer's own function
    (gates/baseline.page_subject) gives — one of the gate's own parts or
    ``contracts``, and the number its three ASCII digits say. A part the
    gate does not name, a number of one or four digits, and a fourth name
    part that holds a dot are not of the writer's form: the six hostile
    worlds are refused by the ASCII-digit check alone."""
    from vsdd.state import preconditions

    truth = [
        ("baseline-page.ingest-contracts-001.json", True),
        ("baseline-page.ingest-tests-002.json", True),
        ("baseline-page.ingest-mutation-001.json", True),
        ("baseline-page.ingest-foo-001.json", False),
        ("baseline-page.ingest-contracts-01.json", False),
        ("baseline-page.ingest-contracts-0001.json", False),
        ("baseline-page.ingest.repo-contracts-001.json", False),
    ]
    for file_name, expected in truth:
        judged = preconditions._of_the_writer(file_name, "ingest")
        assert judged is expected, (file_name, judged)


def test_a_page_off_the_writers_form_is_not_of_the_record(tmp_path):
    """A page a person named with belted characters but off the writer's
    form — ``baseline-page.ingest-contracts-01.json``, one digit short —
    committed by hand with a sound copy, then damaged, beside one real
    page removed: the real ``vsdd checkpoint brief --json`` answers exactly
    as the same world built without the odd file, its name shown nowhere
    (co-final-product-101-r4-C1-2; the rulings (K2), (K3) of
    co-final-product-101-r4)."""
    odd_name = "baseline-page.ingest-contracts-01.json"
    root = _project(tmp_path)
    spp.open_brief_file(root)
    _a_world_with_an_odd_page(root, odd_name, False)

    plain = _project(tmp_path / "plain")
    spp.open_brief_file(plain)
    plain_pages = _pages_of_the_ingest(plain, 2)
    plain_pages[0].unlink()

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1, data
    error = data["error"]
    code, plain_data = _the_openers_answer(plain, tmp_path)
    assert code == 1, plain_data
    assert error == plain_data["error"], (error, plain_data["error"])
    assert odd_name not in error, error
    # the odd file is as the person left it: damaged, judged by none
    odd = (root / ".factory" / "cycles" / "_standing" / "units" / odd_name)
    assert odd.read_text(encoding="utf-8") == "{ not json", odd


def test_the_remedys_table_belts_an_odd_record(monkeypatch):
    """The table of ``_remedy_clauses`` with stand-ins for the history's
    ask and the index's check (co-final-product-101-r4-C1-2): a damaged
    record whose path no command can carry lands among the OTHERS with the
    no-step words, never among the restorable files beside a sound index
    copy — the belt is the table's own conjunct, not only the checkout
    builder's."""
    from vsdd.state import preconditions

    good = "cycles/_standing/units/baseline-page.ingest-contracts-001.json"
    odd = "cycles/_standing/units/a;b.json"
    monkeypatch.setattr(preconditions, "_history_holds", lambda root, one: True)
    monkeypatch.setattr(preconditions, "_index_sound", lambda root, one: True)
    restorable, others = preconditions._remedy_clauses(None, [good, odd])
    assert restorable == [good], (restorable, others)
    assert others == [preconditions._NO_COMMAND], (restorable, others)


def test_the_agreement_clause_shows_no_odd_name():
    """The agreement clause's own belt (the ruling (K1) of
    co-final-product-101-r4, co-final-product-101-r4-C1-2): one name no
    command can carry beside one page — the odd name is shown nowhere and
    is counted among the rest; an all-odd list gives the count alone."""
    from vsdd.state import preconditions

    good = "cycles/_standing/units/baseline-page.ingest-contracts-002.json"
    odd = "cycles/_standing/units/x;y.json"
    clause = preconditions._agreement_clause([good, odd])
    assert clause == ("; the baseline summary and its pages do not agree: "
                      f"{good} differs from the last flush"
                      "; 1 more files differ from the last flush"), clause
    clause = preconditions._agreement_clause(
        [odd, "cycles/_standing/units/a b.json"])
    assert clause == ("; the baseline summary and its pages do not agree"
                      "; 2 more files differ from the last flush"), clause


def test_an_agreement_list_that_keeps_no_name_begins_no_list():
    """Where not even the first name fits the room, no name list is begun:
    the head and the count alone stand — never a colon and a list with no
    name in it (the ruling (S3) of co-final-product-101-r4,
    co-final-product-101-r3-C1-3)."""
    from vsdd.state import preconditions

    long_first = "cycles/_standing/units/" + "x" * 420 + ".json"
    page = "cycles/_standing/units/baseline-page.ingest-contracts-002.json"
    clause = preconditions._agreement_clause([long_first, page])
    assert clause == ("; the baseline summary and its pages do not agree"
                      "; 2 more files differ from the last flush"), clause


def test_one_kept_name_differs_beside_the_count():
    """One kept name beside a counted rest: the verb is ``differs`` and the
    count follows — never the plural beside one name (the ruling (S3) of
    co-final-product-101-r4, co-final-product-101-r3-C1-3)."""
    from vsdd.state import preconditions

    kept = "cycles/_standing/units/baseline-page.ingest-contracts-001.json"
    long_second = "cycles/_standing/units/" + "x" * 420 + ".json"
    clause = preconditions._agreement_clause([kept, long_second])
    assert clause == ("; the baseline summary and its pages do not agree: "
                      f"{kept} differs from the last flush"
                      "; 1 more files differ from the last flush"), clause


def test_a_page_name_of_non_ascii_digits_is_no_page_of_the_record(tmp_path):
    """A page a person named with Arabic-Indic digits — the reader's own
    pattern took ``\\d`` for them and read the damaged file as page 2 —
    damaged on disk and never committed, beside two flushed contracts
    pages: the reader and the record's filter now take the same names, so
    the real ``vsdd checkpoint brief --json`` answers exit 0, equal to the
    world without the odd file but for the flush's own note, and the
    baseline's line stands nowhere in the answer: the flush's note alone
    may name the file it refused (co-final-product-101-r4-C1-5)."""
    odd_name = "baseline-page.ingest-contracts-٠٠٢.json"
    root = _project(tmp_path)
    spp.open_brief_file(root)
    _pages_of_the_ingest(root, 2)
    odd = (root / ".factory" / "cycles" / "_standing" / "units" / odd_name)
    odd.write_text("{ not json", encoding="utf-8")

    plain = _project(tmp_path / "plain")
    spp.open_brief_file(plain)
    _pages_of_the_ingest(plain, 2)

    code, data = _the_openers_answer(root, tmp_path)
    assert code == 0, data
    code, plain_data = _the_openers_answer(plain, tmp_path)
    assert code == 0, plain_data
    # the answers agree but for the brief's own flush note: the odd file
    # stands uncommitted in the world's state folder and the note says so
    # aloud, where the world without it is flushed clean
    noted = dict(data)
    assert "the flush is partial" in str(noted.pop("error")), data
    assert plain_data.pop("error") == "", plain_data
    assert noted == plain_data, (noted, plain_data)
    rendered = json.dumps(data, ensure_ascii=False, sort_keys=True)
    assert "the baseline cannot be judged" not in rendered, rendered
    assert odd_name not in json.dumps(noted, ensure_ascii=False), noted
    assert odd.read_text(encoding="utf-8") == "{ not json", odd


# ------ the oracle of the rulings: the shortening judged sentence by sentence -


_RULE_BEGIN = "the baseline cannot be judged: "
_RULE_CUT = 600
_RULE_FLOOR = 60
_RULE_MARK = "…"
_RULE_CHECKOUT = ("; restore from the state folder's history, "
                  "from the project's root: git -C .factory checkout -- ")
_RULE_LEAVING = ("; {left} more files of the record cannot serve: "
                 "the next run names them")
_RULE_UNNAMABLE = ("; no step is named: the record's name is too long for a "
                   "command inside this line: repair the file the error "
                   "names where it stands")
_RULE_AGREE_HEAD = "; the baseline summary and its pages do not agree: "
_RULE_AGREE_TAIL = " differ from the last flush"
_RULE_AGREE_LEFT = "; {} more files differ from the last flush"


def _rule_no_checkout_count(left: int) -> str:
    return f"; {left} more files of the record cannot serve{_AWAIT_REPAIR}"


def _rule_spared(budget: int, restorable: list, others: list) -> str:
    """The rulings' pairwise scan, written independently of the helper's
    running sums: the first keep_r in the record's order with a fitting
    keep_o, the count equal to the files left."""
    for keep_r in range(len(restorable), -1, -1):
        head = (_RULE_CHECKOUT + " ".join(restorable[:keep_r])) if keep_r \
            else ""
        count_of = _RULE_LEAVING.format if keep_r else _rule_no_checkout_count
        for keep_o in range(len(others), -1, -1):
            left = len(restorable) - keep_r + len(others) - keep_o
            clause = (head + "".join(others[:keep_o])
                      + (count_of(left=left) if left else ""))
            if len(clause) <= budget:
                return clause
    return _rule_no_checkout_count(len(restorable) + len(others))


def _rule_agreement(changed: list) -> str:
    """The agreement clause by the rulings: every file named, the count's
    words of co-final-product-101-r3-C1-3 ending at the count, no
    sentence about a next run and no promise of a naming (the ruling
    (S3) of co-final-product-101-r4); with one kept name the verb is
    ``differs``, and where not even the first name fits no name list is
    begun."""
    if not changed:
        return "; the baseline summary and its pages do not agree"
    head = _RULE_AGREE_HEAD
    if len(changed) == 1:
        return f"{head}{changed[0]} differs from the last flush"
    room = (_RULE_CUT - len(_RULE_BEGIN) - _RULE_FLOOR) - \
        len(_RULE_AGREE_LEFT.format(999))
    kept: list = []
    for one in changed:
        if len(head) + len(", ".join([*kept, one])) + len(
                _RULE_AGREE_TAIL) > room:
            break
        kept.append(one)
    left = len(changed) - len(kept)
    if not kept:
        return "; the baseline summary and its pages do not agree" + \
            _RULE_AGREE_LEFT.format(left)
    tail = " differs from the last flush" if len(kept) == 1 \
        else _RULE_AGREE_TAIL
    clause = f"{head}{', '.join(kept)}{tail}"
    if left:
        clause += _RULE_AGREE_LEFT.format(left)
    return clause


def _rule_line(text: str, parts: tuple) -> str:
    """The oracle of ``_typed_line``: the rulings' sentences, apart from
    the helper's own arithmetic."""
    kind, first, second = parts
    if kind == "agree":
        clause = _rule_agreement(first)
    elif kind == "many":
        clause = ((_RULE_CHECKOUT + " ".join(first)) if first else "") \
            + "".join(second)
    else:
        clause = first
    room = _RULE_CUT - len(_RULE_BEGIN)
    if len(clause) <= room:
        budget = room - len(clause)
        if len(text) > budget:
            text = (text[:budget - 1] + _RULE_MARK) if budget >= 1 else ""
        return f"{_RULE_BEGIN}{text}{clause}"
    if kind != "many":
        # one record's own clause: the line is built as the first branch
        # builds it, the error cut, with the mark, to the room the
        # no-step words leave (the ruling (S4) of co-final-product-101-r4)
        budget = room - len(_RULE_UNNAMABLE)
        if len(text) > budget:
            text = (text[:budget - 1] + _RULE_MARK) if budget >= 1 else ""
        return f"{_RULE_BEGIN}{text}{_RULE_UNNAMABLE}"
    if len(text) > _RULE_FLOOR:
        text = text[:_RULE_FLOOR - 1] + _RULE_MARK
    clause = _rule_spared(room - len(text), first, second)
    return f"{_RULE_BEGIN}{text}{clause}"


def _rule_judge(line: str, given_files: list, given_others: list) -> None:
    """The judgments that stand beside the oracle's equality: the bound;
    every word after the two dashes one of the files given, whole; the
    count equal to the files the line leaves."""
    total = len(given_files) + len(given_others)
    named = _the_checkout_files(line) if "checkout -- " in line else []
    for one in named:
        assert one in given_files, (one, line)
    standing_others = sum(1 for one in given_others if one in line)
    match = re.search(r"; (\d+) more files of the record", line)
    stated = int(match.group(1)) if match else 0
    if given_others or "checkout -- " in line:
        assert stated == total - len(named) - standing_others, (stated, line)
    elif stated:
        assert stated == total - len(named), (stated, line)


def test_the_shortening_matches_the_rulings_oracle():
    """The oracle of the rulings (co-final-product-101-r3-C1-2): the
    sentences written independently of ``_typed_line`` — the error cut,
    with the mark, to what the clause leaves, else to the floor of 60; the
    first files of the record's order that fit whole; the exact words of
    each form; the count equal to the files left — compared with
    ``_typed_line`` over generated parts: error lengths to 3,000
    characters, 1 to 40 files, 0 to 5 other clauses, both standing names,
    every part. Measured 2026-12-07: 145 error lengths by 972 part
    worlds, about 421,000 lines, none over 600 characters."""
    from vsdd.state import preconditions

    lengths = [*range(1, 61), *range(62, 601, 23), *range(607, 3001, 41)]
    assert max(lengths) <= 3000
    for name in ("ingest", "import"):
        for pad in (1, 8, 16):
            part = "p" * pad
            for count in (1, 2, 3, 5, 8, 12, 20, 27, 40):
                files = [
                    f"cycles/_standing/units/"
                    f"baseline-page.{name}-{part}-{number:03d}.json"
                    for number in range(1, count + 1)]
                for others_count in range(6):
                    others = [
                        f"; the state folder's history holds no copy of "
                        f"cycles/_standing/units/other.{name}-{part}-"
                        f"{number:03d}.json: repair the record's file "
                        "where it stands"
                        for number in range(1, others_count + 1)]
                    for length in lengths:
                        text = "e" * length
                        parts = ("many", files, others)
                        line = preconditions._typed_line(text, parts)
                        assert len(line) <= 600, (len(line), line)
                        assert line == _rule_line(text, parts), \
                            (length, count, others_count, line)
                        _rule_judge(line, files, others)
                        # whole: one record's own clause, of any length
                        parts = ("whole", "c" * length, None)
                        line = preconditions._typed_line(text, parts)
                        assert len(line) <= 600, (len(line), line)
                        assert line == _rule_line(text, parts), \
                            (length, count, others_count, line)
                        # agree: the files that differ from the last flush
                        parts = ("agree", files, None)
                        line = preconditions._typed_line(text, parts)
                        assert len(line) <= 600, (len(line), line)
                        assert line == _rule_line(text, parts), \
                            (length, count, others_count, line)
    # the two worlds of the agreement clause the third pass's confirm
    # left open (the ruling (S3) of co-final-product-101-r4): where not
    # even the first name fits the room, no name list is begun — the count
    # alone; and one kept name beside a counted rest uses 'differs' and
    # then the count
    page = "cycles/_standing/units/baseline-page.ingest-contracts-002.json"
    long_name = "cycles/_standing/units/" + "x" * 420 + ".json"
    assert preconditions._agreement_clause([long_name, page]) == (
        "; the baseline summary and its pages do not agree"
        "; 2 more files differ from the last flush")
    assert preconditions._agreement_clause([page, long_name]) == (
        "; the baseline summary and its pages do not agree: "
        f"{page} differs from the last flush"
        "; 1 more files differ from the last flush")
    for changed in ([long_name, page], [page, long_name]):
        parts = ("agree", changed, None)
        line = preconditions._typed_line("e" * 80, parts)
        assert len(line) <= 600, (len(line), line)
        assert line == _rule_line("e" * 80, parts), (changed, line)


def test_the_spared_scan_is_linear(monkeypatch):
    """The shortening's scan is greedy and linear: at R = O = 3,000 the
    helpers it builds its clauses with are called a linear number of
    times, counted, not timed (co-final-product-101-r3-C1-4)."""
    from vsdd.state import preconditions

    files = [f"cycles/_standing/units/baseline-page.ingest-p-{n:05d}.json"
             for n in range(3000)]
    others = ["; the state folder's history holds no copy of "
              f"cycles/_standing/units/o{n:05d}.json: repair the record's "
              "file where it stands" for n in range(3000)]

    counts = {"overflow": 0, "checkout": 0}
    real_overflow, real_checkout = preconditions._overflow, \
        preconditions._checkout_of

    def counting_overflow(left):
        counts["overflow"] += 1
        # the stand-in fails at the FIRST call past the linear bound, so
        # the row cfp101-r3-2-pairwise-back is red in seconds (the
        # ruling (S2) of co-final-product-101-r4)
        assert counts["overflow"] <= 3000 + 3000 + 8, counts
        return real_overflow(left)

    def counting_checkout(names):
        counts["checkout"] += 1
        assert counts["checkout"] <= 4, counts
        return real_checkout(names)

    monkeypatch.setattr(preconditions, "_overflow", counting_overflow)
    monkeypatch.setattr(preconditions, "_checkout_of", counting_checkout)

    line = preconditions._typed_line("e" * 200, ("many", files, others))
    assert len(line) <= 600, (len(line), line)
    assert "checkout -- " in line, line
    assert counts["overflow"] <= 3000 + 3000 + 8, counts
    assert counts["checkout"] <= 4, counts


# ------ the tests-only repair after the fourth pass's report (the word of 21:28 on 2026-12-07) -


def _stray(root, record: str, digits: str, text: str = "{ not json") -> bool:
    """A file named like a contracts page of ``record`` with ``digits``;
    whether the file system took the name."""
    try:
        (root / ".factory" / "cycles" / "_standing" / "units"
         / f"baseline-page.{record}-contracts-{digits}.json").write_text(
             text, encoding="utf-8")
    except OSError:
        return False
    return True


def _other_zeros() -> list:
    """The zero of every script of decimal digits that is not ASCII."""
    import unicodedata

    return [chr(c) for c in range(0x80, 0x110000)
            if unicodedata.category(chr(c)) == "Nd"
            and unicodedata.decimal(chr(c)) == 0]


def test_a_stray_page_of_other_digits_leaves_the_record_readable(tmp_path):
    """Damaged files named like page 2 in the digits of every other
    script, and with two and with four ASCII digits, beside ten whole
    pages: the reader reads the real pages and the opener goes on (the
    word of 21:28 on 2026-12-07, cell (1); co-final-product-101-r4-C2-1)."""
    from vsdd.gates import baseline as BL

    root = _project(tmp_path)
    spp.open_brief_file(root)
    _pages_of_the_ingest(root, 10)
    made = [digits for digits in ["02", "0002", *(
        z + z + chr(ord(z) + 2) for z in _other_zeros())]
        if _stray(root, "ingest", digits)]
    assert {"02", "0002", "٠٠٢", "００２"} <= set(made), made
    assert len(BL.read(root, "ingest").contracts) == 10
    code, data = _the_openers_answer(root, tmp_path)
    assert code == 0, data
    assert "the baseline cannot be judged" not in json.dumps(data), data
    assert "baseline-page." not in json.dumps({**data, "error": ""}), data


def test_a_stray_page_never_stands_in_for_a_real_page(tmp_path):
    """The other direction (cell (2)): the real page 2 gone and its copy
    under Arabic-Indic and under fullwidth digits: the reader refuses,
    and the line names the real page's checkout and holds no digit of
    either script."""
    from vsdd.gates import baseline as BL

    root = _project(tmp_path)
    spp.open_brief_file(root)
    pages = _pages_of_the_ingest(root, 3)
    for digits in ("٠٠٢", "００２"):
        assert _stray(root, "ingest", digits,
                      pages[1].read_text(encoding="utf-8")), digits
    pages[1].unlink()
    with pytest.raises(BL.BaselineError, match="page 2 is missing"):
        BL.read(root, "ingest")
    code, data = _the_openers_answer(root, tmp_path)
    assert code == 1 and data["error"].endswith(
        f"checkout -- cycles/_standing/units/{pages[1].name}"), data
    assert not any("٠" <= one <= "٩" or "０" <= one <= "９"
                   for one in data["error"]), data


def test_a_replace_drops_its_own_stale_pages_and_leaves_stray_ones(tmp_path):
    """The writer's drop (cell (3); co-final-product-101-r4-C1-2 case 4):
    a replace from three pages to two drops page 3 and the stale pages
    50, 500 and 1000 and leaves the files named 500 in other digits; the
    record reads."""
    from vsdd.gates import baseline as BL

    root = tmp_path / "project"
    units = root / ".factory" / "cycles" / "_standing" / "units"
    (root / ".factory").mkdir(parents=True)
    ids = [f"BC-9.{1 + n // 30:02d}.{1 + n % 30:03d}" for n in range(801)]
    BL.create(root, "release", head="a" * 40, contracts=ids)
    page = next(units.glob("*-001.json")).read_text(encoding="utf-8")
    for digits in ["50", "500", "1000", *(
            chr(ord(z) + 5) + z + z for z in _other_zeros())]:
        _stray(root, "release", digits, page)
    before = {one.name for one in units.glob("baseline-page.release-*")}
    BL.create(root, "release", head="a" * 40, contracts=ids[:401],
              replace=True)
    after = {one.name for one in units.glob("baseline-page.release-*")}
    assert before - after == {f"baseline-page.release-contracts-{gone}.json"
                              for gone in ("003", "50", "500", "1000")}
    assert len(after) > 2 and len(BL.read(root, "release").contracts) == 401


def test_the_filter_reads_no_number_from_other_digits():
    """``_of_the_writer`` answers False, and does not raise, for
    superscript digits, which pass ``isdigit`` and which ``int`` cannot
    read, and for Arabic-Indic digits, which ``int`` reads
    (co-final-product-101-r4-C1-2 case 2). Of that entry's cases 1 and 3
    no input's answer turns: the branch ``if not named:`` of
    ``_agreement_clause`` (``if not kept:`` below it gives the same
    words) and the conjuncts ``not part`` and ``not digits`` here (an
    empty part fails the part check, empty digits fail ``isdigit``)."""
    from vsdd.state.preconditions import _of_the_writer

    for digits in ("²²²", "٠٠٢"):
        assert _of_the_writer(
            f"baseline-page.ingest-contracts-{digits}.json", "ingest") is False


def test_an_editors_backup_of_a_page_is_no_page(tmp_path):
    """A damaged copy an editor left as ``<page 2>~`` beside three whole
    pages: the reader takes a name only where the pattern matches it
    whole, so it reads the three real pages and the opener goes on (the
    reviewer's first look at this repair)."""
    from vsdd.gates import baseline as BL

    root = _project(tmp_path)
    spp.open_brief_file(root)
    pages = _pages_of_the_ingest(root, 3)
    pages[1].with_name(pages[1].name + "~").write_text(
        "{ not json", encoding="utf-8")
    assert len(BL.read(root, "ingest").contracts) == 3
    code, data = _the_openers_answer(root, tmp_path)
    assert code == 0, data
    assert "the baseline cannot be judged" not in json.dumps(data), data
    assert "json~" not in json.dumps({**data, "error": ""}), data


def test_ninety_one_pages_are_read_and_a_replace_to_one_leaves_one(tmp_path):
    """Pages 001 to 091 written by the writer are read whole (every digit
    in the reader's last and middle place), and a replace to one page
    drops pages 002 to 091 (every digit of the drop's class): page 001
    alone stands and the record reads (the reviewer's first look)."""
    from vsdd.gates import baseline as BL

    root = tmp_path / "project"
    units = root / ".factory" / "cycles" / "_standing" / "units"
    (root / ".factory").mkdir(parents=True)
    ids = [f"BC-9.{1 + n // 30:02d}.{1 + n % 30:03d}" for n in range(36001)]
    BL.create(root, "release", head="a" * 40, contracts=ids)
    assert len(list(units.glob("baseline-page.release-*"))) == 91
    assert len(BL.read(root, "release").contracts) == 36001
    BL.create(root, "release", head="a" * 40, contracts=ids[:1], replace=True)
    assert [one.name for one in units.glob("baseline-page.release-*")] == [
        "baseline-page.release-contracts-001.json"]
    assert len(BL.read(root, "release").contracts) == 1
