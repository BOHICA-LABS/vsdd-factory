"""The round co-final-product-325 (finding co-final-product-285-C1-4): a run
that holds the amendment stores the analysis it was given in the
``feature`` closure's ``delta``, whose one reader
(:func:`vsdd.gates.planlib.stored_delta`) is what the run's later stages,
each handed the closure's file, and the spec packet's analysis lines
(``surveys/packet.py::_delta_analysis``) read — and leaves ``cycle.json``
untouched (CL-R1). The store is a standard-route cycle's alone, the only
cycle a feature run holds the amendment in: a fast route's stored analysis —
its readiness with it — stays the opener's (finding
co-final-product-325-C1-1). And it is a single project's alone: at a hub the
call answers as before and stores nothing, so the feature checkpoint's
cross-repo hold follows the analysis the cycle was opened with, as on the
base (ORCH-1720).

Measured on the base 841177c3d (2026-12-08, through the shipped launcher in
a scratch project: the amendment run's ``vsdd feature route --run <id>
--delta-file <file>`` with ``contracts_added [BC-1.01.010]`` answered ok,
passed, route ``standard``, amendment true, and the closure's delta was byte
for byte the opener's before and after — the amendment's analysis reached
nowhere). On the mark the same call leaves the closure naming
``BC-1.01.010``: the amendment's analysis replaces the first request's, the
route's answer does not move, and ``cycle.json`` stays the opener's.

The rider's replaces-or-joins sentence, the command's page
(``commands/feature-route.md``, row "The run holds the amendment"): the
analysis given with ``--delta-file`` replaces the first request's stored
analysis — in a standard-route cycle of a single project, the only one a
feature run holds the amendment in; at a hub the call stores nothing; and
without the file the stored analysis is derived again, to the same bytes.
"""

from __future__ import annotations

import json

from . import gate_plan_project as gp
from . import hub_project as hb
from . import test_hub_gates as thg
from vsdd.gates import feature_route as FR
from vsdd.gates import planlib as PL

RUN_BEGIN_KWARGS = {
    "scope": "feature",
    "workflow": "feature",
    "subject": "",
    "session": gp.SESSION,
    "cycle": "c-feat-1",
}


def _amendment_run(root, opener: str) -> str:
    """End the opener's run and begin a second run of the cycle, request
    ``req-2``, holding the amendment — the state a real amendment run stands
    in (``tests/unit/test_fix_fast_route_story_contracts.py``'s dance)."""
    from vsdd.state.locks import lock_release, run_begin
    from vsdd.state.runs import run_end

    run_end(root, opener)
    lock_release(root, session=gp.SESSION, force=True)
    begun = run_begin(root, request="req-2", amendment=True, **RUN_BEGIN_KWARGS)
    assert begun.get("ok"), begun
    return str(begun["run"]["id"] if isinstance(begun["run"], dict) else begun["run"])


def test_the_amendments_analysis_replaces_the_stored_one(tmp_path):
    """The amendment run's feature route with a delta file naming
    ``contracts_added [BC-1.01.010]`` leaves the closure naming it: the
    stored analysis is the amendment's, the run's answer does not move, and
    ``cycle.json`` keeps the opener's route (CL-R1). The cycle is a
    standard-route cycle — the only one a feature run holds the amendment in
    — and the amendment run is a second run of it, so the stored record's
    run is the amendment's. Every list key of the file that a single project
    allows to differ differs from the seed's — ``critical_modules`` and
    ``cross_repo`` are empties on both sides there, a single project
    refusing a ``cross_repo`` and the seed naming no critical module — so a
    store that joins the analyses instead of replacing them answers red
    too. Red without the store, and red under the join (the round's break
    rows)."""
    from vsdd.state.cycles import closure_read, cycle_read

    root = gp.project(tmp_path)
    opener = gp.feature_run(root, "standard")
    cycle_before = cycle_read(root, "c-feat-1")
    run = _amendment_run(root, opener)
    # the seed holds contracts_changed [BC-1.01.001], modules [app] and the
    # opener's run: each list key here differs from it, and so does the run
    deltas = tmp_path / "deltas"
    deltas.mkdir()
    delta_path = gp.delta_file(deltas, contracts_changed=[], modules=["tools"],
                               contracts_added=["BC-1.01.010"])
    with gp.surveys_installed():
        out = FR.measure(root, "", run, delta_file=str(delta_path))

    assert out["ok"] is True and out["passed"] is True, out
    assert out["route"] == "standard" and out["amendment"] is True, out
    # cycle.json untouched, byte for byte (CL-R1)
    assert cycle_read(root, "c-feat-1") == cycle_before

    # the closure's delta names the amendment's analysis: what the run's
    # later stages, each handed the closure's file, and the spec packet's
    # analysis lines read (the one reader, planlib.stored_delta)
    stored = PL.stored_delta(root, "c-feat-1")
    assert stored.get("contracts_changed") == [], stored
    assert stored.get("modules") == ["tools"], stored
    assert stored.get("contracts_added") == ["BC-1.01.010"], stored
    # it replaces the first request's analysis wholesale: the record is the
    # amendment's derivation — its run, the amendment's standard route —
    # not the opener's payload with a key added
    assert stored.get("run") == run, stored
    assert stored.get("route") == "standard", stored
    assert stored.get("digest") and stored.get("digest") != "0123456789abcdef", stored
    # the whole record of the closure still holds the delta (the store's
    # write path), read back through the store's own reader
    assert closure_read(root, "c-feat-1", "feature", "")["delta"] == stored


def test_a_fast_route_cycles_closure_stands_under_the_amendments_file(tmp_path):
    """In a bugfix cycle whose closure holds a readiness need, the amendment
    call with ``--delta-file`` leaves the closure byte for byte — readiness
    and route among it — and the plan gate's P-CL-R3
    (``gate_plan._missing``) still names the need: the store is a
    standard-route cycle's alone (finding co-final-product-325-C1-1). Red
    when the guard drops the route condition (the round's break row)."""
    from vsdd.gates import gate_plan
    from vsdd.state.cycles import closure_read, closure_update, cycle_read

    root = gp.project(tmp_path)
    opener = gp.feature_run(root, "bugfix")

    def seed_need(record: dict) -> None:
        record["delta"]["readiness"] = [
            {"need": "ci", "kind": "chore", "method": "ci", "repo": "",
             "depends_on": []},
        ]

    closure_update(root, "c-feat-1", "feature", "", seed_need)
    cycle_before = cycle_read(root, "c-feat-1")
    closure_before = closure_read(root, "c-feat-1", "feature", "")
    run = _amendment_run(root, opener)
    deltas = tmp_path / "deltas"
    deltas.mkdir(exist_ok=True)
    delta_path = gp.delta_file(deltas, contracts_changed=[], modules=["tools"],
                               contracts_added=["BC-1.01.010"])
    with gp.surveys_installed():
        out = FR.measure(root, "", run, delta_file=str(delta_path))

    assert out["ok"] is True and out["passed"] is True, out
    assert out["route"] == "standard" and out["amendment"] is True, out
    assert closure_read(root, "c-feat-1", "feature", "") == closure_before
    assert cycle_read(root, "c-feat-1") == cycle_before
    assert gate_plan._missing(root, "c-feat-1") == ["ci"]


def test_the_amendment_call_without_a_file_repeats_to_the_same_bytes(tmp_path):
    """Without ``--delta-file`` the amendment run's route derives the stored
    analysis again to the same bytes: the answer does not move and the
    stored record is left as the opener's derivation left it."""
    from vsdd.state.cycles import closure_read, cycle_read

    root = gp.project(tmp_path)
    run = gp.feature_run(root, "standard", amendment=True)
    cycle_before = cycle_read(root, "c-feat-1")
    closure_before = closure_read(root, "c-feat-1", "feature", "")
    with gp.surveys_installed():
        out = FR.measure(root, "", run)

    assert out["ok"] is True and out["route"] == "standard", out
    assert out["amendment"] is True, out
    assert cycle_read(root, "c-feat-1") == cycle_before
    assert closure_read(root, "c-feat-1", "feature", "") == closure_before
    assert PL.stored_delta(root, "c-feat-1").get("contracts_added") == []


# --------------------------------------------------------------------------
# The second pass (ORCH-1721): the store's shape, pinned where the round's
# three tests stand beside it — the product cycle a brief opened, a file
# that changes a contract and adds none, an unrouted cycle and a maintenance
# cycle, a file that differs in every key a single project allows, and the
# opener's own second call.


def test_the_amendment_of_the_cycle_a_brief_opened_stores_its_analysis(tmp_path):
    """The amendment run of the product cycle a brief opened — kind product,
    route standard from the opening, no analysis stored before — stores the
    analysis it is given, and the spec packet's analysis lines name it, read
    through the packet's own reader
    (``surveys/packet.py::_delta_analysis``) in process. Red when the store
    is narrowed to a feature-kind cycle (the round's break row, the
    report's K7)."""
    from vsdd.state.cycles import closure_read, cycle_read
    from vsdd.state.locks import lock_release, run_begin
    from vsdd.state.surveys import packet

    root = gp.project(tmp_path)
    cycle_before = cycle_read(root, "c-1")
    lock_release(root, session=gp.SESSION, force=True)
    begun = run_begin(root, request="req-brief-2", amendment=True,
                      scope="feature", workflow="feature", subject="",
                      session=gp.SESSION, cycle="c-1")
    assert begun.get("ok"), begun
    run = str(begun["run"]["id"] if isinstance(begun["run"], dict) else begun["run"])
    deltas = tmp_path / "deltas"
    deltas.mkdir()
    delta_path = gp.delta_file(deltas, contracts_changed=[], modules=["tools"],
                               contracts_added=["BC-1.01.010"])
    with gp.surveys_installed():
        out = FR.measure(root, "", run, delta_file=str(delta_path))

    assert out["ok"] is True and out["passed"] is True, out
    assert out["route"] == "standard" and out["amendment"] is True, out
    assert cycle_read(root, "c-1") == cycle_before
    record = closure_read(root, "c-1", "feature", "") or {}
    stored = record.get("delta") or {}
    assert stored.get("contracts_added") == ["BC-1.01.010"], stored
    assert stored.get("run") == run, stored
    assert record["delta"] == stored
    lines = packet._delta_analysis(root, "c-1")
    assert lines, lines
    assert any("the standard route" in line for line in lines), lines
    assert any("BC-1.01.010" in line for line in lines), lines


def test_the_amendment_that_changes_a_contract_and_adds_none_is_stored(tmp_path):
    """The amendment run's file that changes a contract and adds none is
    stored: the store is not a file-that-adds-a-contract's alone. Red when
    the store is narrowed to a file that adds a contract (the round's break
    row, the report's K5)."""
    from vsdd.state.cycles import closure_read

    root = gp.project(tmp_path)
    opener = gp.feature_run(root, "standard")
    run = _amendment_run(root, opener)
    deltas = tmp_path / "deltas"
    deltas.mkdir()
    delta_path = gp.delta_file(deltas, contracts_changed=[gp.CONTRACT],
                               contracts_added=[], modules=["tools"])
    with gp.surveys_installed():
        out = FR.measure(root, "", run, delta_file=str(delta_path))

    assert out["ok"] is True and out["passed"] is True, out
    stored = closure_read(root, "c-feat-1", "feature", "")["delta"]
    assert stored.get("contracts_changed") == [gp.CONTRACT], stored
    assert stored.get("contracts_added") == [], stored
    assert stored.get("modules") == ["tools"], stored


def test_the_amendment_call_in_an_unrouted_and_a_maintenance_cycle_moves_nothing(tmp_path):
    """In a cycle whose route was never written and in a maintenance cycle
    the amendment call with ``--delta-file`` moves no closure byte: the
    store is a standard-route cycle's alone. Red when the store is widened
    to an unrouted cycle (the round's break row, the report's K6)."""
    from vsdd.state.cycles import closure_read, cycle_read, cycle_write
    from vsdd.state.locks import lock_release, run_begin

    root = gp.project(tmp_path)
    opener = gp.feature_run(root, "")  # the cycle's route was never written
    closure_before = closure_read(root, "c-feat-1", "feature", "")
    cycle_before = cycle_read(root, "c-feat-1")
    run = _amendment_run(root, opener)
    deltas = tmp_path / "deltas"
    deltas.mkdir()
    delta_path = gp.delta_file(deltas, contracts_changed=[], modules=["tools"],
                               contracts_added=["BC-1.01.010"])
    with gp.surveys_installed():
        out = FR.measure(root, "", run, delta_file=str(delta_path))

    assert out["ok"] is True and out["route"] == "standard", out
    assert out["amendment"] is True, out
    assert closure_read(root, "c-feat-1", "feature", "") == closure_before
    assert cycle_read(root, "c-feat-1") == cycle_before

    # a maintenance cycle: the same silence, no closure written beside it
    cycle_write(root, {"id": "c-maint-1", "kind": "maintenance",
                       "title": "Upkeep", "route": "",
                       "opened": "2026-11-25T08:00:00Z", "baseline": "",
                       "request": "req-m"})
    lock_release(root, session=gp.SESSION, force=True)
    begun = run_begin(root, request="req-m-2", amendment=True, scope="feature",
                      workflow="feature", subject="", session=gp.SESSION,
                      cycle="c-maint-1")
    assert begun.get("ok"), begun
    maint = str(begun["run"]["id"] if isinstance(begun["run"], dict) else begun["run"])
    with gp.surveys_installed():
        out = FR.measure(root, "", maint, delta_file=str(delta_path))

    assert out["ok"] is True and out["route"] == "standard", out
    assert closure_read(root, "c-maint-1", "feature", "") is None


def test_the_stored_analysis_is_the_amendments_own_key_for_key(tmp_path):
    """A file whose every key differs from the seed's as far as a single
    project allows is stored as given, key for key: the intent, the
    severity, ui, the files estimate, and the list keys — over a seed whose
    ``contracts_added`` and ``critical_modules`` are not empty, so a join
    shows on every list key a single project allows to be non-empty
    (``cross_repo`` is empty on both sides: a single project refuses it).
    The stored record's nine analysis keys are compared against the file's
    own as read back, so keeping or joining any key but ``cross_repo``
    answers red; of ``cross_repo`` the test holds only that the stored
    value is the file's empty list: dropping the key answers red, keeping
    the opener's or joining the two shows nothing. Red when the opener's
    scalars are kept and when ``contracts_added`` or ``critical_modules``
    is joined with the stored ones (the round's break rows, the report's
    K1 and K2, the confirm's co-final-product-325-r2-C1-1)."""
    from vsdd.state.cycles import closure_update

    def richer(record: dict) -> None:
        record["delta"]["contracts_added"] = ["BC-1.01.002"]
        record["delta"]["critical_modules"] = ["app"]

    root = gp.project(tmp_path)
    opener = gp.feature_run(root, "standard")
    closure_update(root, "c-feat-1", "feature", "", richer)
    run = _amendment_run(root, opener)
    deltas = tmp_path / "deltas"
    deltas.mkdir()
    delta_path = gp.delta_file(
        deltas, intent="enhancement", severity="high", ui=True,
        files_estimate=11, contracts_changed=[], modules=["tools"],
        critical_modules=["tools"], contracts_added=["BC-1.01.010"])
    with gp.surveys_installed():
        out = FR.measure(root, "", run, delta_file=str(delta_path))

    assert out["ok"] is True and out["passed"] is True, out
    stored = PL.stored_delta(root, "c-feat-1")
    # the file's own nine keys, stored key for key: keeping, joining or
    # dropping any one of them answers red here, cross_repo apart: a single
    # project holds it empty on both sides, so only dropping it answers red
    given = json.loads(delta_path.read_text(encoding="utf-8"))
    assert {k: stored.get(k) for k in given} == given, stored
    assert stored.get("run") == run and stored.get("route") == "standard", stored


def test_the_openers_own_second_call_stores_the_latest_file(tmp_path):
    """The run that opened a standard-route cycle holds the amendment after
    its first call, and its own second call with another file replaces the
    stored analysis: the answer and ``cycle.json`` do not move (the
    ruling's (N2), the page's row "The run holds the amendment"). Red when
    the store is kept from a run whose request opened the cycle (the
    round's break row)."""
    from vsdd.state.cycles import cycle_read

    root = gp.project(tmp_path)
    opener = gp.feature_run(root, "standard")
    cycle_before = cycle_read(root, "c-feat-1")
    first = tmp_path / "first"
    first.mkdir()
    one = gp.delta_file(first, contracts_changed=[], modules=["app"],
                        contracts_added=["BC-1.01.010"])
    second = tmp_path / "second"
    second.mkdir()
    two = gp.delta_file(second, contracts_changed=[], modules=["tools"],
                        contracts_added=["BC-1.01.010"])
    with gp.surveys_installed():
        answer = FR.measure(root, "", opener, delta_file=str(one))
        assert answer["route"] == "standard" and answer["amendment"] is True, answer
        answer = FR.measure(root, "", opener, delta_file=str(two))

    assert answer["ok"] is True and answer["passed"] is True, answer
    assert answer["route"] == "standard" and answer["amendment"] is True, answer
    stored = PL.stored_delta(root, "c-feat-1")
    assert stored.get("modules") == ["tools"], stored
    assert stored.get("run") == opener, stored
    assert cycle_read(root, "c-feat-1") == cycle_before


# --------------------------------------------------------------------------
# ORCH-1720: at a hub the store is not asked. The worlds are the landed
# test_hub_gates.py::test_cross_hold's, with a contract changed in the file
# so that the route comes out standard, through the shipped launcher; the
# hub's cross-repo hold (``state/surveys/row_hub.py::hub_cross_hold``) reads
# the ``cross_repo`` of the closure the store would replace.

_HOLD = "the cross-repo story of web is not admitted"


def _hub_world(tmp_path, *, members=None, admit=True):
    """The hub world: the members api (its story admitted) and web (with no
    story), the cycle a feature cycle, the contract ``BC-1.00.001`` a real
    artifact. The builders are called, none changed. With ``members`` a
    different hub shape is built (one member for ORCH-1825's world), and
    with ``admit`` false the api story is left unadmitted, so the
    checkpoint prints the member's hold."""
    from vsdd.state.cycles import cycle_read, cycle_write

    if members is None:
        hub = hb.make_hub(tmp_path)
    else:
        hub = hb.make_hub(tmp_path, members=members)
    thg._config_set(hub, "commands.test", "echo '<testsuite/>' > report.xml")
    thg._config_set(hub, "commands.test_report", "junit:report.xml")
    subsystem = hub / ".factory" / "specs" / "architecture"
    subsystem.mkdir(parents=True, exist_ok=True)
    (subsystem / "SS-01.md").write_text(
        "---\nid: SS-01\ntitle: The one subsystem\nstatus: active\n---\n"
        "\n## Boundary\nEverything is here.\n")
    domain = hub / ".factory" / "specs" / "product" / "domain"
    domain.mkdir(parents=True, exist_ok=True)
    (domain / "core.md").write_text(
        "---\ntitle: The domain\n---\n"
        "\n## CAP-001: The capability\nThe capability the contract specifies.\n")
    contracts = hub / ".factory" / "specs" / "product" / "contracts" / "1.00"
    contracts.mkdir(parents=True, exist_ok=True)
    (contracts / "BC-1.00.001.md").write_text(
        "---\nid: BC-1.00.001\ntitle: The hub contract\nstatus: draft\n"
        "subsystem: SS-01\ncapability: CAP-001\norigin: new\n---\n"
        "\n## Behavior\nThe behaviour is specified.\n"
        "\n## Preconditions\nNone.\n"
        "\n## Postconditions\nThe behaviour holds.\n"
        "\n## Invariants\nIt stays true.\n"
        "\n## Edge cases\nThe empty case.\n"
        "\n## Test vectors\nOne vector.\n")
    hb.admitted_story(hub, tmp_path, story="S-1.01", repo="api")
    if not admit:
        from vsdd.state.cycles import closure_update

        closure_update(hub, "c-1", "story", "S-1.01",
                       lambda record: record.__setitem__("admitted_by", ""))
    record = cycle_read(hub, "c-1")
    record["kind"] = "feature"
    cycle_write(hub, record)
    return hub, record


def _hub_begin(hub, record, *, amendment=False, request=None):
    """A feature run of the hub's cycle, its request the cycle's unless one
    is given."""
    from vsdd.state import hub as SH
    from vsdd.state import locks

    site = SH.site(hub, "")
    kwargs: dict = {"scope": SH.scopes(hub, site)[0], "workflow": "feature",
                    "subject": "", "session": hb.SESSION, "cycle": "c-1",
                    "repository": "", "stories": []}
    if amendment:
        kwargs["amendment"] = True
    if request is not None:
        kwargs["request"] = request
    begun = locks.run_begin(hub, **kwargs)
    assert begun.get("ok"), begun
    run = begun["run"]
    return str(run["id"] if isinstance(run, dict) else run)


def _hub_file(tmp_path, name, **overrides):
    """One change-analysis file of the hub's worlds under its own name, so
    two calls of one world name two files."""
    folder = tmp_path / "deltas"
    folder.mkdir(exist_ok=True)
    made = gp.delta_file(folder, **overrides)
    kept = folder / f"{name}.json"
    made.rename(kept)
    return kept


def _hub_route(hub, run, path):
    """One ``feature route`` call through the shipped launcher, its answer
    reduced to the keys the worlds judge."""
    import json as _json

    code, out, err = hb.vsdd(hub, "feature", "route", "--delta-file", str(path),
                             "--run", run, "--json", key=hb.caller(hub),
                             tmp=thg._home())
    try:
        answer = _json.loads(out)
    except ValueError:
        answer = {}
    return {"exit": code, "answer": answer, "out": out, "err": err}


def _hub_cross(hub):
    """The ``cross_repo`` of the cycle's stored feature closure."""
    from vsdd.state.cycles import closure_read

    closure = closure_read(hub, "c-1", "feature", "") or {}
    delta = closure.get("delta")
    return delta.get("cross_repo") if isinstance(delta, dict) else None


_WITH_WEB = dict(cross_repo=["web"], contracts_changed=["BC-1.00.001"],
                 files_estimate=4)
_WITHOUT = dict(cross_repo=[], contracts_changed=["BC-1.00.001"],
                files_estimate=4)


def test_at_a_hub_the_amendments_call_leaves_the_holds_analysis_alone(tmp_path):
    """At a hub the run that opened the cycle calls the route with a file
    that names web — the route comes out standard and the run is marked as
    holding the amendment — then calls it again with a file that names no
    member: the closure keeps the opener's ``cross_repo [web]`` and the
    feature checkpoint's cross-repo hold stands, as on the base; a second,
    amendment run of the cycle moves the closure no more. Red on the mark,
    whose second call stores the empty list and the hold's line is gone
    (ORCH-1720). The round's break row takes the hub's condition out. The
    whole closure is read before the second call and compared equal after
    it, and after the amendment run's call — read again from the
    checkpoint's own ``checks`` stage mark, the one write the checkpoint
    itself makes — ``at`` and ``digest`` among it: at a hub the call stores
    nothing, so the closure is the base's byte for byte (ORCH-1825) — red
    too when the file is stored with the stored ``cross_repo`` kept, whose
    rewrite moves ``at`` and ``run`` (the round's second break row). The
    second call's file differs from the stored analysis beside
    ``cross_repo`` as well (``files_estimate`` 7), so the store with the
    stored ``cross_repo`` kept is seen at this call already, not only at
    the amendment run's (co-final-product-370-C1-1)."""
    from vsdd.state import locks
    from vsdd.state.cycles import closure_read
    from vsdd.state.runs import run_end

    hub, record = _hub_world(tmp_path)
    run = _hub_begin(hub, record, request=str(record.get("request", "")))
    one = _hub_route(hub, run, _hub_file(tmp_path, "one", **_WITH_WEB))
    assert one["answer"].get("ok") is True, one
    assert one["answer"].get("route") == "standard", one
    assert one["answer"].get("amendment") is True, one
    assert _hub_cross(hub) == ["web"], one
    closure_before = closure_read(hub, "c-1", "feature", "")
    two = _hub_route(hub, run, _hub_file(
        tmp_path, "two", **dict(_WITHOUT, files_estimate=7)))
    assert two["answer"].get("ok") is True, two
    assert two["answer"].get("route") == "standard", two
    assert two["answer"].get("amendment") is True, two
    # the hold's analysis stands: at a hub the store is not asked
    assert _hub_cross(hub) == ["web"], two
    # the whole closure stands byte for byte, `at` and `digest` among it
    assert closure_read(hub, "c-1", "feature", "") == closure_before, two
    code, out, err = hb.vsdd(hub, "checkpoint", "feature", "--run", run,
                             "--json", key=hb.caller(hub), tmp=thg._home())
    assert _HOLD in out, (code, out, err)
    # a second run of the cycle that holds the amendment: the closure stands
    # (the checkpoint marks its own `checks` stage in the feature closure,
    # so the closure is read again here; the amendment run's call moves
    # nothing beside that mark)
    closure_before_three = closure_read(hub, "c-1", "feature", "")
    run_end(hub, run)
    locks.lock_release(hub, session=hb.SESSION, force=True)
    amend = _hub_begin(hub, record, amendment=True, request="req-2")
    three = _hub_route(hub, amend, _hub_file(tmp_path, "three", **_WITHOUT))
    assert three["answer"].get("ok") is True, three
    assert three["answer"].get("route") == "standard", three
    assert _hub_cross(hub) == ["web"], three
    assert closure_read(hub, "c-1", "feature", "") == closure_before_three, three


def test_at_a_hub_the_amendments_call_names_no_member_over_the_openers(tmp_path):
    """The reverse at a hub: the opener's file names no member and the
    amendment call's names web — the closure keeps the opener's empty
    ``cross_repo`` and the checkpoint prints no hold, as on the base. Red
    on the mark, which stores ``[web]`` and holds (ORCH-1720). The round's
    break row takes the hub's condition out. The whole closure is read
    before the second call and compared equal after it, ``at`` and
    ``digest`` among it (ORCH-1825). The second call's file differs from
    the stored analysis beside ``cross_repo`` as well (``files_estimate``
    7), so the store asked with the stored ``cross_repo`` kept — only
    where nothing is stored, the stored list staying empty — is seen here
    (co-final-product-370-C1-1)."""
    from vsdd.state.cycles import closure_read

    hub, record = _hub_world(tmp_path)
    run = _hub_begin(hub, record, request=str(record.get("request", "")))
    one = _hub_route(hub, run, _hub_file(tmp_path, "one", **_WITHOUT))
    assert one["answer"].get("ok") is True, one
    assert one["answer"].get("route") == "standard", one
    assert one["answer"].get("amendment") is True, one
    assert _hub_cross(hub) == [], one
    closure_before = closure_read(hub, "c-1", "feature", "")
    two = _hub_route(hub, run, _hub_file(
        tmp_path, "two", **dict(_WITH_WEB, files_estimate=7)))
    assert two["answer"].get("ok") is True, two
    assert two["answer"].get("route") == "standard", two
    # the opener's empty list stands: at a hub the store is not asked
    assert _hub_cross(hub) == [], two
    # the whole closure stands byte for byte, `at` and `digest` among it
    assert closure_read(hub, "c-1", "feature", "") == closure_before, two
    code, out, err = hb.vsdd(hub, "checkpoint", "feature", "--run", run,
                             "--json", key=hb.caller(hub), tmp=thg._home())
    assert _HOLD not in out, (code, out, err)


# --------------------------------------------------------------------------
# ORCH-1825 and ORCH-1827, the close-out's last round: the hub's condition
# is held for a hub of one member too (the hub is told by the layout, never
# by the count of ``[[repo]]`` entries), and the amendment call replaces a
# stored analysis only while none of it names a repository — a stored
# ``cross_repo`` is never replaced, whatever the layout reads at the call.

_HOLD_API = "the cross-repo story of api is not admitted"


def test_at_a_hub_of_one_member_the_amendments_call_stores_nothing(tmp_path):
    """At a hub of ONE member (api, its story not admitted) the run that
    opened the cycle calls the route with a file that names no member —
    route standard, the contract changed — then again with a file that
    names api: the stored ``cross_repo`` stays ``[]``, the closure stands
    byte for byte, and the checkpoint prints no hold, as on the base. The
    hub is told by the layout: told by the count of ``[[repo]]`` entries
    (the forbidden spelling), the one-member hub is read as a single
    project, the second call stores the file that names api, and the
    member's hold is printed where the base shows none (ORCH-1720's own
    fault, in a hub of one member). The opener's first call stores an
    analysis that names no repository, so the guard's stored-analysis
    condition answers and the hub's condition alone decides the second
    call (ORCH-1825). Red under the round's break row, which tells the hub
    by the count of entries in the place of the layout, the stored-analysis
    and route conditions kept."""
    from vsdd.state.cycles import closure_read

    hub, record = _hub_world(tmp_path, members=(("api", "repos/api"),),
                             admit=False)
    run = _hub_begin(hub, record, request=str(record.get("request", "")))
    one = _hub_route(hub, run, _hub_file(tmp_path, "one", **_WITHOUT))
    assert one["answer"].get("ok") is True, one
    assert one["answer"].get("route") == "standard", one
    assert one["answer"].get("amendment") is True, one
    assert _hub_cross(hub) == [], one
    closure_before = closure_read(hub, "c-1", "feature", "")
    two = _hub_route(hub, run, _hub_file(
        tmp_path, "two", **dict(_WITHOUT, cross_repo=["api"],
                                files_estimate=7)))
    assert two["answer"].get("ok") is True, two
    assert two["answer"].get("route") == "standard", two
    # nothing is stored at a hub, a hub of one member included: the stored
    # cross_repo stays empty and the closure stands byte for byte
    assert _hub_cross(hub) == [], two
    assert closure_read(hub, "c-1", "feature", "") == closure_before, two
    code, out, err = hb.vsdd(hub, "checkpoint", "feature", "--run", run,
                             "--json", key=hb.caller(hub), tmp=thg._home())
    assert _HOLD_API not in out, (code, out, err)


def test_a_hub_rewritten_as_a_single_project_keeps_its_cross_repo_hold(tmp_path):
    """At a hub whose configuration a person rewrites by hand as a single
    project's in the middle of the feature cycle (``layout = "single"``,
    every ``[[repo]]`` entry taken out), the run that opened the cycle calls
    the route with a file that names web — stored ``cross_repo [web]``,
    route standard, the run holding the amendment — then again with a file
    that names no member: the store is asked only where the stored analysis
    names no repository, so the stored analysis is never replaced, whatever
    the layout now reads (ORCH-1827). ``cross_repo`` stays ``[web]`` and
    the feature checkpoint prints the hold, as on the base; the call's own
    answer does not move. Red when the guard drops the stored-analysis
    condition (the round's break row). The whole closure is read before the
    second call and compared equal after it, and the second call's file
    differs from the stored analysis beside ``cross_repo`` as well
    (``files_estimate`` 7): the store asked while the stored analysis names
    a repository — with the stored ``cross_repo`` kept, so the hold and the
    ``cross_repo`` comparisons pass — is seen here
    (co-final-product-370-C1-1)."""
    from vsdd.state.cycles import closure_read

    hub, record = _hub_world(tmp_path)
    run = _hub_begin(hub, record, request=str(record.get("request", "")))
    one = _hub_route(hub, run, _hub_file(tmp_path, "one", **_WITH_WEB))
    assert one["answer"].get("ok") is True, one
    assert one["answer"].get("route") == "standard", one
    assert one["answer"].get("amendment") is True, one
    assert _hub_cross(hub) == ["web"], one
    # the hub's configuration rewritten by hand as a single project's:
    # `layout = "single"`, every [[repo]] entry out
    config_path = hub / ".factory" / "factory.toml"
    kept: list[str] = []
    in_repo = False
    for line in config_path.read_text(encoding="utf-8").splitlines(keepends=True):
        head = line.strip()
        if head.startswith("[[repo]]"):
            in_repo = True
            continue
        if in_repo:
            if head.startswith("["):
                in_repo = False
            else:
                continue
        if head.startswith("layout"):
            kept.append('layout = "single"\n')
            continue
        kept.append(line)
    config_path.write_text("".join(kept), encoding="utf-8")
    closure_before = closure_read(hub, "c-1", "feature", "")
    two = _hub_route(hub, run, _hub_file(
        tmp_path, "two", **dict(_WITHOUT, files_estimate=7)))
    assert two["answer"].get("ok") is True, two
    assert two["answer"].get("route") == "standard", two
    assert two["answer"].get("amendment") is True, two
    # the stored analysis names web: never replaced by this call
    assert _hub_cross(hub) == ["web"], two
    # the whole closure stands byte for byte, `at` and `digest` among it,
    # though the second file differs beside `cross_repo`
    assert closure_read(hub, "c-1", "feature", "") == closure_before, two
    code, out, err = hb.vsdd(hub, "checkpoint", "feature", "--run", run,
                             "--json", key=hb.caller(hub), tmp=thg._home())
    assert _HOLD in out, (code, out, err)
