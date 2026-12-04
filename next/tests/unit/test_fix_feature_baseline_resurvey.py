"""The resurvey of a feature cycle on a standing baseline (ORCH-198).

The blocker, measured on the real leg of 2026-12-03: a feature cycle on a
project whose baseline is an ingest or an import makes ``spec@_standing``
read ``stale`` by its own evolve steps, ``baseline_of`` then answers ``""``,
the precondition ``baseline_exists`` refuses every later survey of the
workflow, and ``vsdd status`` went on naming that workflow as next. The
ruling: a survey of the feature frame that finds its own feature cycle open
asks ``cycle_open`` and takes the baseline the cycle stored at its opening;
the status row reads with the reach of the survey ``next`` names; the
verify frame's reads take the picked cycle's stored baseline.

Everything here goes through the real ``vsdd survey feature`` /
``vsdd checkpoint feature`` and the real stores, with a specification file
really changed (a new contract file and an edited one) — the measurement
the round stands on is asserted wherever the evolve happens. The breaks
that guard each clause live in ``fix_feature_baseline_breaks.json`` beside
this file.
"""

from __future__ import annotations

import json

import pytest

from tests.unit import survey_build_project as sbp
from tests.unit import survey_plan_project as spp
from tests.unit.story_ready import run_vsdd  # noqa: F401  (the real cli)

EVOLVE_STAGES = (
    "delta",
    "evolve",
    "evolve-architecture",
    "evolve-scenarios",
    "evolve-properties",
    "evolve-clones",
    "evolve-port",
)
REQUEST_TEXT = "Add median to tally.stats"

#: The seeded contract and the one the evolve adds, both in the shape the
#: spec gate validates (the sample the e2e story-ready fixture ships: the
#: measured leg's own contract). The evolve edits the seeded file's
#: Behavior section and adds a new file, so the specification set differs
#: from the digest ``spec@_standing`` approved.
CONTRACT_SEED = """\
---
id: BC-1.01.001
title: The median of a list of numbers
status: draft
subsystem: SS-01
capability: CAP-001
origin: new
---

## Behavior

`tally.stats.median(values)` returns the median of the given values. It is
exported from `tally` beside `mean` and `variance` and listed in `__all__`.

## Preconditions

`values` is any iterable of `int` or `float`, read once.

## Postconditions

A list passed in is unchanged. Every returned value is `int` or `float`.

## Invariants

Calling `median` has no effect outside its return value.

## Edge cases

One value returns that value. A generator is accepted and consumed.

## Test vectors

`[3, 1, 2]` gives `2`; `[]` raises `ValueError`.
"""
SUBSYSTEM_FILE = """\
---
id: SS-01
title: Statistics
status: active
depends_on: ""
repo: ""
---

The statistics subsystem is the `tally` package: pure numeric helpers over
plain sequences, with no I/O and no state.
"""
CAPABILITIES_FILE = """\
---
title: Capabilities
---

# Domain: capabilities

## CAP-001: Order statistics

The package answers questions of order — mean, variance, median — over any
finite sequence of numbers.
"""
CONTRACT_EVOLVED = """\
---
id: BC-1.01.009
title: The median of a stream sample
status: draft
subsystem: SS-01
capability: CAP-001
origin: new
---

## Behavior

`tally.stats.median_sample(values)` returns the median of a sampled window.

## Preconditions

`values` is a non-empty sequence of `int` or `float`.

## Postconditions

The sequence passed in is unchanged.

## Invariants

No global state is read or written.

## Edge cases

One value returns that value.

## Test vectors

`[3, 1, 2]` gives `2`.
"""


# ------------------------------------------------------------- builders ----


def _seed_specification(root) -> None:
    """The committed specification set: one contract and the subsystem and
    capability files its references need, the shape the spec gate
    validates (the sample the e2e story-ready fixture ships)."""
    from .state_fixtures import spec_file

    spec_file(root, ".factory/specs/product/contracts/1.01/BC-1.01.001.md",
              CONTRACT_SEED)
    spec_file(root, ".factory/specs/architecture/SS-01.md", SUBSYSTEM_FILE)
    spec_file(root, ".factory/specs/product/domain/capabilities.md",
              CAPABILITIES_FILE)


def _standing_ingest(root) -> None:
    """A standing ingest baseline: the record written, the closure closed,
    the standing ``spec`` decision approved over the set as it stands —
    the form tests/cross/test_baseline__survey_plan.py builds for the
    import."""
    from vsdd.config import load
    from vsdd.gates.baseline import create as bl_create
    from vsdd.state.cycles import STANDING, closure_update
    from vsdd.state.worktrees import target_head

    # F-CHOICE's D2 (the spec gate's choice row): after an ingest the
    # project's toolchain file carries the ``[flags]`` table with ``detected``,
    # which the ingest's architect writes from the analyses
    # (methods/architecture.md: ``flags.detected``). The standing ingest here
    # stands for that architect, so the table arrives before the decision.
    from tests.unit.flags_plan_project import TOOLCHAIN_REL
    from .state_fixtures import spec_file

    spec_file(root, TOOLCHAIN_REL, "[flags]\ndetected = false\n")

    spp.approve_spec(root, standing=True)
    config = load(root / ".factory" / "factory.toml")
    _branch, head = target_head(root, config)
    bl_create(root, "ingest", head=head)
    closure_update(root, STANDING, "ingest", "",
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-11-20T08:00:00Z"}))


def _evolve_specification(root) -> None:
    """The cycle's own evolve: a new contract file and an edited one, so
    ``spec@_standing`` reads ``stale``. The measurement the round stands
    on, asserted here."""
    from tests.unit.state_fixtures import spec_file

    from vsdd.state.decisions import decision_status

    seeded = (root / ".factory" / "specs" / "product" / "contracts" / "1.01"
              / "BC-1.01.001.md")
    text = seeded.read_text(encoding="utf-8")
    text = text.replace("`tally.stats.median(values)` returns",
                        "`tally.stats.median(values)` and `median_sample` return")
    spec_file(root, ".factory/specs/product/contracts/1.01/BC-1.01.001.md", text)
    spec_file(root, ".factory/specs/product/contracts/1.01/BC-1.01.009.md",
              CONTRACT_EVOLVED)
    assert decision_status(root, "spec@_standing") == "stale", (
        "the cycle's own evolve must leave the standing spec decision stale"
    )


def _age_lock(root) -> None:
    """The dead run's lock: ``seen`` older than ``state.lock_stale_minutes``
    (the kill of the measured leg, twenty minutes gone)."""
    from vsdd.state.locks import lock_entries
    from vsdd.state.store import write_record

    entries = lock_entries(root)
    assert entries, "the first survey took the lock"
    for entry in entries:
        entry["seen"] = "2026-11-01T00:00:00Z"
        entry["taken"] = "2026-11-01T00:00:00Z"
    write_record(root / ".factory" / "local" / "lock.json",
                 {"locks": entries}, cap=None, schema="lock")


def _project(tmp_path, *, standing: bool = True, release: bool = False):
    """A project whose baseline is a standing ingest with no cycle open, or
    — ``release`` — whose baseline is a released cycle."""
    root = spp.make(tmp_path, brief=False, with_cycle=False)
    _seed_specification(root)
    if release:
        spp.release_baseline(root)
        return root
    if standing:
        _standing_ingest(root)
    return root


def _survey_feature(root, tmp_path, *, key, text=REQUEST_TEXT):
    args = ["survey", "feature", "--json"]
    if text is not None:
        args += ["--request-uri", spp.encode(text)]
    code, out, _err = spp.vsdd(root, *args, key=key, tmp=tmp_path)
    return code, json.loads(out)


def _open_feature_cycle(tmp_path, *, release: bool = False):
    """The first survey of the round's shape: the survey answers ok with
    ``baseline_exists`` met and opens the cycle, which stores the
    baseline."""
    root = _project(tmp_path, standing=not release, release=release)
    key_a = spp.caller_key(root)
    code, data = _survey_feature(root, tmp_path, key=key_a)
    assert code == 0, data
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["baseline_exists"]["met"] is True
    from vsdd.state.cycles import cycle_read

    cycle = cycle_read(root, data["cycle"]) or {}
    assert cycle.get("baseline", ""), data
    return root, key_a, data, cycle


def _store_evolve_steps(root, run_id: str) -> None:
    """The dead run's step records, as the workflow stores them."""
    for name in EVOLVE_STAGES:
        spp.step_record(root, run_id, name, workflow="feature", subject="")


def _status(root, tmp_path):
    code, out, _err = run_vsdd(
        root, "status", "--json", environ={"HOME": str(tmp_path)},
    )
    assert code == 0, out
    return json.loads(out)


@pytest.fixture(autouse=True)
def plan_review_ok_local(monkeypatch):
    """Module-local twin of survey_plan_project.plan_review_ok
    (WR-survey-build-4): the close is the verdict's; the checkpoint here
    stands the feature review verdict in converged so the close mechanics
    are what the test exercises. "scenarios" keeps the real verdict."""

    import vsdd.state as state_pkg
    from vsdd.state import verdicts as _verdicts

    real = _verdicts.verdict
    converged = {"outcome": "converged", "reason": "clean", "head": "h0",
                 "blocking": [], "advisory": [], "deferred": [],
                 "dismissed": [], "coverage_missing": []}

    def fake(project, subject, workflow="story", **_waivers):
        if workflow in ("plan", "spec", "ingest", "feature") and subject != "scenarios":
            return dict(converged, subject=subject)
        return real(project, subject, workflow=workflow)

    _verdicts.verdict = fake
    yield
    _verdicts.verdict = real
    # ORCH-263: a read of ``vsdd.state.verdict`` while the fake stood
    # materialized the flat name from the module; the fake is lifted here, so
    # the cached flat name goes with it and the next read in this process
    # resolves the real function again — nothing of the fake outlives the
    # test on the package.
    state_pkg.__dict__.pop("verdict", None)


# --------------------------------------------------------- the tests ------


def test_the_measurement_standing_decision_goes_stale(tmp_path):
    """The measurement the round stands on: the standing decision approves,
    the cycle's evolve makes it stale, and ``baseline_of`` falls to ``""``
    while the cycle keeps the baseline it stored."""
    from vsdd.state.cycles import cycle_read
    from vsdd.state.decisions import decision_status
    from vsdd.state.surveys.feature import baseline_of

    root = _project(tmp_path)
    assert decision_status(root, "spec@_standing") == "approved"
    assert baseline_of(root) == "ingest"
    _evolve_specification(root)
    assert decision_status(root, "spec@_standing") == "stale"
    assert baseline_of(root) == ""

    root, _key_a, data, _cycle = _open_feature_cycle(tmp_path / "cycle")
    assert cycle_read(root, data["cycle"])["baseline"] == "ingest"


def test_a_resumed_survey_after_a_kill_asks_cycle_open(tmp_path):
    """(a) After the kill: the lock stale, the specification evolved — the
    survey of another session answers ok, takes the lock over, resumes the
    same cycle with the dead run's stages done, and its preconditions ask
    ``cycle_open``, no ``baseline_exists`` row."""
    root, _key_a, first, _cycle = _open_feature_cycle(tmp_path)
    run_dead = first["run_id"]
    cyc = first["cycle"]
    _store_evolve_steps(root, run_dead)
    _evolve_specification(root)
    _age_lock(root)

    key_b = spp.caller_key(root, session="sess-b-resurvey")
    code, data = _survey_feature(root, tmp_path, key=key_b, text=None)
    assert code == 0, data
    assert data["ok"] is True
    assert data["cycle"] == cyc
    assert data["run_id"] not in ("", run_dead)
    from vsdd.state.runs import run_read

    assert run_read(root, run_dead)["ended"], "the takeover ended the dead run"
    assert run_read(root, data["run_id"])["cycle"] == cyc
    assert set(EVOLVE_STAGES) <= set(data["done"]), data["done"]
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["cycle_open"]["met"] is True
    assert "baseline_exists" not in rows
    assert data["config"]["frame"]["baseline"] == "ingest"


def test_survey_after_the_cycle_spec_decision_is_approved(tmp_path):
    """(b) With the cycle's own ``spec`` decision opened by the real
    checkpoint over the evolved set and settled approved, the next survey
    answers ok — it is the survey that drafts the stories."""
    from vsdd.state.decisions import decision_status, settle_decision

    root, key_a, first, _cycle = _open_feature_cycle(tmp_path)
    run_a = first["run_id"]
    cyc = first["cycle"]
    _store_evolve_steps(root, run_a)
    spp.step_record(root, run_a, "review", workflow="feature", subject="")
    _evolve_specification(root)

    # the checkpoint is a run command: the call carries the caller key the
    # cycle was opened with (O-RUN; ORCH-279), as the file's other calls do.
    code, out, _err = spp.vsdd(root, "checkpoint", "feature", "--run", run_a,
                               "--json", key=key_a, tmp=tmp_path)
    data = json.loads(out)
    assert code == 0, data
    assert decision_status(root, f"spec@{cyc}") == "open"
    settle_decision(root, f"spec@{cyc}", "approve", [], "", "sess-b-resurvey")
    assert decision_status(root, f"spec@{cyc}") == "approved"

    key_b = spp.caller_key(root, session="sess-b-resurvey")
    code, data = _survey_feature(root, tmp_path, key=key_b, text=None)
    assert code == 0, data
    assert data["ok"] is True
    assert data["cycle"] == cyc
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["cycle_open"]["met"] is True
    assert "baseline_exists" not in rows


def test_released_baseline_keeps_baseline_exists_for_the_first_survey(tmp_path):
    """(c) On a released baseline the first survey asks ``baseline_exists``,
    met by the version; the survey of the open cycle answers as before in
    every field but the precondition's name."""
    root, _key_a, first, _cycle = _open_feature_cycle(tmp_path, release=True)
    assert first["config"]["frame"]["baseline"] == "v1.2.0"
    _age_lock(root)

    key_b = spp.caller_key(root, session="sess-b-resurvey")
    code, data = _survey_feature(root, tmp_path, key=key_b, text=None)
    assert code == 0, data
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["cycle_open"]["met"] is True
    assert "baseline_exists" not in rows
    assert data["config"]["frame"]["baseline"] == "v1.2.0"


def test_no_cycle_open_still_asks_baseline_exists(tmp_path):
    """(d) The control, no cycle open: no baseline at all refuses
    ``baseline_exists``; a hand edit of the approved specification refuses
    it too, and status names `spec_stale` with the project's fix while
    `next` names `ingest`. Nothing of the design's case moved."""
    from vsdd.state.cycles import cycles_open
    from vsdd.state.requests import requests_list

    # no baseline at all
    root = _project(tmp_path / "bare", standing=False)
    code, data = _survey_feature(root, tmp_path, key=spp.caller_key(root))
    assert code == 1, data
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["baseline_exists"]["met"] is False
    assert requests_list(root, kind="change", status="queued"), "the request is written"
    assert cycles_open(root) == []

    # the hand edit: the standing decision approved, then made stale
    root = _project(tmp_path / "edited", standing=True)
    _evolve_specification(root)
    code, data = _survey_feature(root, tmp_path, key=spp.caller_key(root))
    assert code == 1, data
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["baseline_exists"]["met"] is False
    assert cycles_open(root) == []

    obj = _status(root, tmp_path)
    told = [p for p in obj["problems"] if p["code"] == "spec_stale"]
    assert len(told) == 1, obj["problems"]
    assert told[0]["fix"] == "vsdd survey spec"
    assert obj["next"]["command"] == "ingest", obj["next"]


def test_status_inside_open_feature_cycle(tmp_path):
    """(e) Under an open feature cycle the standing decision going stale by
    the cycle's own evolve raises no `spec_stale` at all; the cycle's own
    approved decision made stale by an edit is told under the cycle, the
    fix naming the feature survey."""
    root, _key_a, first, _cycle = _open_feature_cycle(tmp_path)
    cyc = first["cycle"]
    _evolve_specification(root)
    _age_lock(root)  # the live lock hides `next` behind the wait line

    obj = _status(root, tmp_path)
    assert obj["next"]["command"] == "feature", obj["next"]
    assert [p for p in obj["problems"] if p["code"] == "spec_stale"] == [], obj["problems"]

    # the cycle's own decision, opened over the evolved set and approved
    from vsdd.state.decisions import decision_open, decision_status, settle_decision
    from vsdd.state.digests import spec_digest
    from tests.unit.state_fixtures import spec_file

    digest, files = spec_digest(root)
    decision_open(root, cycle=cyc, kind="spec", packet="# the specification",
                  digest=digest, files=files)
    settle_decision(root, f"spec@{cyc}", "approve", [], "", "sess-b-resurvey")
    assert decision_status(root, f"spec@{cyc}") == "approved"

    # a hand edit makes the cycle's own decision stale
    seeded = (root / ".factory" / "specs" / "product" / "contracts" / "1.01"
              / "BC-1.01.001.md")
    text = seeded.read_text(encoding="utf-8").replace(
        "## Preconditions",
        "A hand edit after the approval.\n\n## Preconditions",
    )
    spec_file(root, ".factory/specs/product/contracts/1.01/BC-1.01.001.md", text)
    assert decision_status(root, f"spec@{cyc}") == "stale"

    obj = _status(root, tmp_path)
    told = [p for p in obj["problems"] if p["code"] == "spec_stale"]
    assert len(told) == 1, obj["problems"]
    assert f"spec@{cyc}" in told[0]["text"], told[0]
    assert told[0]["fix"] == "vsdd survey feature", told[0]
    assert obj["next"]["command"] == "feature", obj["next"]


def test_verify_inside_open_feature_cycle_after_the_evolve(tmp_path):
    """(f) The verify survey inside the open feature cycle on a standing
    baseline after the evolve: `first_release` false and scope `delta` —
    the picked cycle's stored baseline read, not the standing decision."""
    root, _key_a, first, _cycle = _open_feature_cycle(tmp_path)
    cyc = first["cycle"]
    from vsdd.state.cycles import closure_update, cycle_write, cycle_read

    cycle_write(root, dict(cycle_read(root, cyc), route="standard"))
    closure_update(root, cyc, "plan", "",
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-11-25T08:00:00Z"}))
    _evolve_specification(root)
    _age_lock(root)

    key_b = spp.caller_key(root, session="sess-b-resurvey")
    code, out, _err = spp.vsdd(root, "survey", "verify", "--json", key=key_b,
                               tmp=tmp_path)
    data = json.loads(out)
    assert code == 0, data
    assert data["cycle"] == cyc
    assert data["config"]["frame"]["first_release"] is False, data["config"]["frame"]
    assert data["scope"] == "delta"


def test_verify_of_a_maintenance_cycle_after_a_release(tmp_path):
    """(g) A maintenance cycle on a released baseline — opened the way
    delivery/newfix.py opens it, a change request and no baseline of its
    own — with one story admitted and delivered, verifies against the
    release: scope ``delta`` and ``first_release`` false, not a first
    release. The cycle's stored baseline being empty is not a first
    release on its own."""
    from vsdd.state import cycles, requests

    root = _project(tmp_path, release=True)
    title = "Maintenance fixes of run r-1"
    queued = requests.request_new(root, title=title,
                                  body="The findings the sweeps left fixable.")
    record = cycles.cycle_open(root, kind="maintenance", title=title,
                               request=str(queued.get("id", "")))
    cyc = str(record.get("id", ""))
    sbp.admit(root, cycle=cyc)
    sbp.deliver(root, cycle=cyc)

    key = spp.caller_key(root)
    code, out, _err = spp.vsdd(root, "survey", "verify", "--json", key=key,
                               tmp=tmp_path)
    data = json.loads(out)
    assert code == 0, data
    assert data["cycle"] == cyc
    assert data["config"]["frame"]["first_release"] is False, data["config"]["frame"]
    assert data["scope"] == "delta"


def test_a_survey_that_names_no_cycle_asks_baseline_exists(tmp_path):
    """(h) The survey's own rule is strict: with one open feature cycle but
    a context that names no cycle of its own — ``survey_request`` returned
    before it set ``feature_cycle`` — the rows answer ``baseline_exists``,
    not ``cycle_open``."""
    from types import SimpleNamespace

    from vsdd.state.surveys.feature import precondition_rows

    root, _key_a, _first, _cycle = _open_feature_cycle(tmp_path)
    ctx = SimpleNamespace(root=root, texts={}, feature_cycle="")
    assert precondition_rows(ctx) == ("baseline_exists",)


def test_an_open_product_cycle_is_not_the_surveys_own(tmp_path):
    """(i) The kind arm holds: one open product cycle, the context naming
    it, answers ``baseline_exists`` — only a feature cycle is the feature
    survey's own."""
    from types import SimpleNamespace

    from vsdd.state.cycles import cycles_open
    from vsdd.state.surveys.feature import precondition_rows

    root = spp.make(tmp_path)
    open_id = str(cycles_open(root)[0].get("id", ""))
    ctx = SimpleNamespace(root=root, texts={}, feature_cycle=open_id)
    assert precondition_rows(ctx) == ("baseline_exists",)


def test_status_with_two_open_cycles_reads_project_wide(tmp_path):
    """(j) More cycles than one open — the hotfix of
    ``survey_build_project.open_hotfix`` beside a product cycle: the status
    row reads the project's latest decision, so the product cycle's
    approved ``spec`` decision made stale by an edit is told with
    `vsdd survey spec`, though the hotfix holds no ``spec`` decision at
    all."""
    from tests.unit.state_fixtures import spec_file
    from vsdd.state.cycles import cycle_open
    from vsdd.state.decisions import decision_status

    root = spp.make(tmp_path, brief=False, with_cycle=False)
    _seed_specification(root)
    sbp.open_hotfix(root)  # opened now: the earlier of the two
    opened = cycle_open(root, kind="product", title="a product cycle",
                        request="brief", id="product-2",
                        now="2030-01-01T08:00:00Z")
    prod = str(opened.get("id", ""))
    spp.approve_spec(root, cycle=prod)
    seeded = (root / ".factory" / "specs" / "product" / "contracts" / "1.01"
              / "BC-1.01.001.md")
    text = seeded.read_text(encoding="utf-8").replace(
        "## Preconditions",
        "A hand edit after the approval.\n\n## Preconditions",
    )
    spec_file(root, ".factory/specs/product/contracts/1.01/BC-1.01.001.md", text)
    assert decision_status(root, f"spec@{prod}") == "stale"

    obj = _status(root, tmp_path)
    told = [p for p in obj["problems"] if p["code"] == "spec_stale"]
    assert len(told) == 1, obj["problems"]
    assert f"spec@{prod}" in told[0]["text"], told[0]
    assert told[0]["fix"] == "vsdd survey spec", told[0]
