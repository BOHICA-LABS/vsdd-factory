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
"""

from __future__ import annotations

import json

from tests.unit import survey_plan_project as spp
from tests.unit.test_fix_feature_baseline_resurvey import (
    _evolve_specification,
    _project,
)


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
    assert result["error"] == (
        "the baseline cannot be judged: the baseline summary: $: value "
        "matches 0 of the 2 oneOf branches; exactly one must match"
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
    run = gf.make_run(root, workflow="maintain", cycle="maint-1")
    gf.store_sweep_step(root, run, "sweep-a", "audit",
                        [gf.finding("audit:1", owner="devops")], ["audit:1"])
    code, out, _err = spp.vsdd(root, "story", "new-fix", "--maintain",
                               "--run", run, "--json",
                               key=spp.caller_key(root, session="sess-cfp44"),
                               tmp=tmp_path)
    assert code == 1, out
    data = json.loads(out)
    assert data["ok"] is False, data
    assert data["error"] == (
        "the baseline cannot be judged: the baseline summary: $: value "
        "matches 0 of the 2 oneOf branches; exactly one must match"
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
