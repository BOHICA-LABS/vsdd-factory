"""co-final-product-501, narrow second pass (r2): one clause behind the
close's no-version refusal (ORCH-2547).

On an open cycle that is not dropped, outside the window between a
person's descope and the next feature survey, ``vsdd cycle close --cycle
<id>`` typed with no version refuses with today's sentence — which keeps
every byte — and one clause behind it, joined by ``; ``:

    <id> is open; give the released version: vsdd cycle close --cycle <id>
    --version <version>; as the cycle stands, a close with a version is
    refused too unless its release decision is approved: the release
    checkpoint is the authority

The clause is the same on every kind and every route, keyed on nothing,
and the path with no version reads the store as the base reads it — no
release decision among it. Measured on base 1aab24a1 (2026-12-12, the
unit's first pass): in every world below, the close typed with a version
answers the second refusal while no release decision is stored approved,
and goes through where one is — every word of the clause is true wherever
the refusal prints it. The clause states a condition that is needed, not
one that is enough: a version is taken with no approved release decision
where the cycle's brief or spec decision is settled ``drop`` (world D in
:func:`test_the_path_on_which_a_version_is_taken_with_no_approved_release`).
"""

from __future__ import annotations

import json

import pytest

from tests.unit.story_ready import run_vsdd

#: The clause, word for word as the refusal prints it behind ``; `` —
#: written here as words, never read from the product's own constant.
CLAUSE = (
    "as the cycle stands, a close with a version is refused too unless "
    "its release decision is approved: the release checkpoint is the "
    "authority"
)


def _sentence(cycle: str) -> str:
    """Today's refusal sentence, word for word as the base prints it: the
    first ``<id>`` is the cycle's id, every other place keeps the letters
    the remedy prints today."""
    return (
        f"{cycle} is open; give the released version: "
        "vsdd cycle close --cycle <id> --version <version>"
    )


def _second_refusal(cycle: str) -> str:
    """The second refusal's words, word for word (the close with a version)."""
    return (
        f"no approved release decision for {cycle}; "
        "the release checkpoint is the authority"
    )


def _close(root, cycle: str, *extra: str):
    """The close, typed as the landed close tests type it, with ``--json``."""
    argv = ["cycle", "close", "--cycle", cycle, *extra, "--json"]
    code, out, err = run_vsdd(root, *argv, environ={"HOME": str(root.parent)})
    body = json.loads(out) if out.strip() else {}
    return code, body, err


def _assert_clause(root, cycle: str):
    """The no-version refusal answers today's sentence, whole, with the
    clause behind it: exit 2, the JSON body and the standard-error line."""
    want = f"{_sentence(cycle)}; {CLAUSE}"
    code, body, err = _close(root, cycle)
    assert code == 2, (code, body, err)
    assert body == {"ok": False, "error": want}, (body, err)
    assert err == f"vsdd cycle close: {want}\n", err


def _assert_second_refusal(root, cycle: str, version: str = "1.0.0"):
    """Typed with a version where no release decision is stored approved:
    exit 1, state ``refused``, the second refusal's words compared whole,
    the record still open with no version stored."""
    from vsdd.state.cycles import cycle_read

    code, body, err = _close(root, cycle, "--version", version)
    assert code == 1, (code, body, err)
    assert body.get("state") == "refused", (body, err)
    assert body.get("error") == _second_refusal(cycle), (body, err)
    record = cycle_read(root, cycle) or {}
    assert record.get("closed", "") == "", record
    assert record.get("version", "") == "", record


# ------------------------------------------------------------ the worlds ---
# Every world is laid by landed builders alone, as the landed close tests
# and the kept cells of the round's measure lay them.


def _t16_world(tmp_path, decision: str):
    """World (T): ``test_cycles_cmd.py::test_t16_remedy_messages``'s
    builder: the product cycle closed at the store, a hotfix cycle opened
    by ``cycles.cycle_open`` with a change request of its own; its release
    decision none, opened (``approved_release``, stored status ``open``)
    or stored ``approved`` (``test_cycles_cmd._approve``)."""
    from tests.unit.state_fixtures import CYCLE, make_project
    from tests.unit.test_cycles_cmd import _approve
    from tests.unit.test_cycles_support import approved_release
    from vsdd.state import cycles, requests

    root = make_project(tmp_path)
    cycles.cycle_close(root, CYCLE, version="0.9.0")
    hot = cycles.cycle_open(
        root, kind="hotfix", title="H",
        request=requests.request_new(root, title="h", body="h")["id"],
    )
    if decision == "open":
        approved_release(root, hot["id"])
    elif decision == "approved":
        _approve(root, hot["id"])
    return root, hot["id"]


def _framed_world(tmp_path, monkeypatch, kind: str = "", route=None,
                  decision: str = "none"):
    """World (F): the 428 round's hotfix cell's builder, the kind flipped
    by ``r418._flip_kind`` and the route by ``r418._flip_route`` (``None``
    leaves the route as built; ``""`` unwrites it), the release decision
    none, opened (``test_cycles_support.approved_release``, which opens
    the decision: its stored status is ``open``) or stored approved
    (``test_cycles_cmd._approve``)."""
    from tests.unit import test_co_final_product_299_round as r299
    from tests.unit import test_co_final_product_418_round as r418
    from tests.unit.test_cycles_cmd import _approve
    from tests.unit.test_cycles_support import approved_release

    root = r299._prepare(tmp_path, monkeypatch)
    r299._ended_verify_run(root)
    r299._write_fix_story(root)
    if kind:
        r418._flip_kind(root, kind)
    if route is not None:
        r418._flip_route(root, route)
    if decision == "open":
        approved_release(root, r299.CYCLE)
    elif decision == "approved":
        _approve(root, r299.CYCLE)
    return root, r299.CYCLE


def _real_hotfix_world(tmp_path):
    """World (H), first shape: the 492 round's real hotfix cycle — the
    upkeep project, the critical request, the story admitted, the route
    written through ``cycles.cycle_write`` as that round's file writes it."""
    from tests.unit import survey_build_project as sbp
    from tests.unit import survey_upkeep_project as sup
    from tests.unit import test_co_final_product_41_round as r41
    from vsdd.state.cycles import cycle_read, cycle_write

    root = sup.make(tmp_path)
    code, out, err = r41._critical(root, "the sign endpoint leaks memory")
    assert code == 0, (out, err)
    hot = str(json.loads(out)["cycle"])
    sbp.admit(root, hot, "S-9.01")
    record = dict(cycle_read(root, hot) or {})
    record["route"] = "hotfix"
    cycle_write(root, record)
    return root, hot


def _real_hotfix_derived(tmp_path):
    """World (H), second shape: the frame's run typed and the story's
    delta launched, so the cycle's route is derived again to ``standard``
    (the 492 round's file's ``_resume`` and the contracts' launcher)."""
    from tests.unit import test_co_final_product_41_round as r41
    from tests.unit import test_fix_fast_route_story_contracts as contracts
    from vsdd.state.cycles import cycle_read
    from vsdd.state.runs import runs_list

    root, hot = _real_hotfix_world(tmp_path)
    code, out, err = r41._resume(root, "the sign endpoint leaks memory")
    assert code == 0, (out, err)
    runs = [one for one in runs_list(root, workflow="feature")
            if str(one.get("cycle", "")) == hot]
    assert runs, runs
    run = str(runs[0].get("id", ""))
    code, answer = contracts.launched_analysis(
        root, run, tmp_path / "deltas", contracts_added=["BC-1.01.010"])
    assert code == 0, answer
    assert str((cycle_read(root, hot) or {}).get("route", "")) == "standard"
    return root, hot


def _real_hotfix_descoped(tmp_path):
    """World (H), third shape: the frame's decision opened, the person's
    descope typed by the standing decision's own id, the next feature
    survey typed — the cycle stays open (the kept cell's shape)."""
    from tests.unit import test_co_final_product_41_round as r41
    from vsdd.state.surveys.packet import open_unit_decision

    root, hot = _real_hotfix_derived(tmp_path)
    open_unit_decision(root, cycle=hot, kind="blocked", unit="feature",
                       detail=dict(r41.BLOCK_DETAIL), run="")
    answered, out, aerr = run_vsdd(root, "decide", "blocked.feature",
                                   "descope", "--json",
                                   environ={"HOME": str(root.parent)})
    assert answered == 0, (out, aerr)
    code, out, err = r41._resume(root, "the sign endpoint leaks memory")
    assert code == 0, (out, err)
    return root, hot


# ----------------------------------------------------------------- tests ---


@pytest.mark.parametrize("decision", ["none", "open", "approved"])
def test_the_refusal_holds_the_clause_in_the_t16_world(tmp_path, decision):
    """(T1) the hotfix kind of world (T), the release decision none, open
    and approved: the close typed with no version answers today's sentence
    with the clause behind it, by equality. Red on ``since`` by the
    equality: the base prints the sentence with nothing behind it."""
    root, hot = _t16_world(tmp_path, decision)
    _assert_clause(root, hot)


@pytest.mark.parametrize("cell", [
    ("feature", None), ("maintenance", None),
    ("hotfix", None), ("hotfix", "hotfix"), ("hotfix", "bugfix"),
    ("hotfix", ""),
])
def test_the_refusal_holds_the_clause_in_the_framed_world(
        tmp_path, monkeypatch, cell):
    """(T1) world (F): the feature and the maintenance kind, and the
    hotfix kind on the route as built, hotfix, bugfix and unwritten — the
    clause by equality, keyed on nothing."""
    kind, route = cell
    root, cycle = _framed_world(tmp_path, monkeypatch, kind=kind, route=route)
    _assert_clause(root, cycle)


def test_the_refusal_holds_the_clause_in_the_product_world(tmp_path):
    """(T1) world (P): the product kind — make_project's own cycle."""
    from tests.unit.state_fixtures import CYCLE, make_project

    root = make_project(tmp_path)
    _assert_clause(root, CYCLE)


def test_the_refusal_holds_the_clause_on_the_real_hotfix_cycle(tmp_path):
    """(T1) world (H) on the 492 round's real hotfix cycle: the route
    written hotfix, the route derived again, and the same behind the
    person's descope and the next feature survey — the clause by equality
    in all three shapes."""
    root, hot = _real_hotfix_world(tmp_path / "h-hotfix")
    _assert_clause(root, hot)

    root, hot = _real_hotfix_derived(tmp_path / "h-derived")
    _assert_clause(root, hot)

    root, hot = _real_hotfix_descoped(tmp_path / "h-descoped")
    _assert_clause(root, hot)


def test_the_close_with_a_version_refuses_while_none_is_approved(tmp_path):
    """(T2, green on ``since``) in world (T) with the decision none, and in
    world (P): the close typed with a version is refused with the second
    refusal's words, compared whole — the words the clause warns of."""
    from tests.unit.state_fixtures import CYCLE, make_project

    root = make_project(tmp_path)
    _assert_second_refusal(root, CYCLE)

    root, hot = _t16_world(tmp_path / "world-t", decision="none")
    _assert_second_refusal(root, hot)


@pytest.mark.parametrize("cell", ["framed-hotfix", "framed-feature", "t16"])
def test_the_open_release_holds_the_same_refusal(tmp_path, monkeypatch, cell):
    """(T2, green on ``since``) a release decision that is OPENED and not
    approved. What the test lays: the landed builder
    ``test_cycles_support.approved_release`` opens the cycle's release
    decision, and the store then holds it with the status ``open``; the
    test reads that stored status back, as the close's release row reads
    it, before it types the close. The cells: the hotfix kind and the
    feature kind of world (F), and world (T) — the world of the landed
    remedy test ``test_cycles_cmd.py::test_t16_remedy_messages`` — with
    the decision open. In each the close typed with a version answers the
    same second refusal, compared whole, the record open and no version
    stored. Held by the row ``cofp501-release-row-true-for-an-open-status``:
    a release row that answers true for a stored ``open`` status lets
    these closes through."""
    from vsdd.state.decisions import decision_read

    if cell == "t16":
        root, cycle = _t16_world(tmp_path, decision="open")
    else:
        root, cycle = _framed_world(tmp_path, monkeypatch,
                                    kind=cell.split("-")[1], decision="open")
    stored = decision_read(root, f"release@{cycle}")
    assert stored.get("status", "") == "open", stored
    _assert_second_refusal(root, cycle)


def test_the_clause_is_true_where_a_decision_is_approved(
        tmp_path, monkeypatch):
    """(T3) the hotfix kind of world (T) and of world (F), the release
    decision stored approved: the refusal with no version holds the clause
    (exit 2), and the close then typed with a version answers exit 0,
    state ``closed``, the version stored — the clause is true in both."""
    from vsdd.state.cycles import cycle_read

    root, hot = _t16_world(tmp_path, "approved")
    _assert_clause(root, hot)
    code, body, err = _close(root, hot, "--version", "1.0.0")
    assert code == 0, (code, body, err)
    assert body.get("state") == "closed", (body, err)
    assert body.get("version") == "1.0.0", (body, err)
    record = cycle_read(root, hot) or {}
    assert record.get("closed", ""), record

    root2, cycle2 = _framed_world(tmp_path / "world-f", monkeypatch,
                                  kind="hotfix", decision="approved")
    _assert_clause(root2, cycle2)
    code, body, err = _close(root2, cycle2, "--version", "1.0.0")
    assert code == 0, (code, body, err)
    assert body.get("state") == "closed", (body, err)
    assert body.get("version") == "1.0.0", (body, err)


def test_the_window_and_the_second_refusal_hold_no_word_of_the_clause(
        tmp_path):
    """(T4, green on ``since``) one cell of the survey's window, laid by
    the landed builders of ``test_fix_feature_dead_end.py``: the refusal
    names the feature survey with the change request and holds neither
    today's version remedy nor the clause; the second refusal of (T2) is
    compared whole in its own test."""
    from tests.unit import test_fix_feature_dead_end as fde

    root, cid = fde._world(tmp_path)
    fde._block(root, cid, choice="descope")

    code, body, err = _close(root, cid)
    assert code == 2, (code, body, err)
    error = str(body.get("error", ""))
    assert ("the descope is settled; the feature survey takes the stories "
            "out and closes the cycle" in error), (body, err)
    request = str((fde.cycle_read(root, cid) or {}).get("request", ""))
    assert request in error, (body, err)
    assert "give the released version" not in error, (body, err)
    assert CLAUSE not in error, (body, err)
    assert CLAUSE not in err, err


def test_the_path_on_which_a_version_is_taken_with_no_approved_release(
        tmp_path):
    """(T5) world (D), prod-five as ``test_t14_command_rows`` lays it:
    while the release decision stands open the refusal with no version
    holds the clause and the close with a version is refused; the same
    cycle, its spec decision then settled ``drop``, closes with a typed
    version, exit 0, the version stored — as on the base."""
    from tests.unit.state_fixtures import CYCLE, make_project
    from tests.unit.test_cycles_support import approved_release
    from vsdd.state import cycles, decisions, digests

    root = make_project(tmp_path)
    cycles.cycle_close(root, CYCLE, version="0.9.0")
    held = cycles.cycle_open(root, kind="product", title="P5",
                             request="brief", id="prod-five")
    approved_release(root, held["id"])  # opened, stored status open

    _assert_clause(root, held["id"])
    _assert_second_refusal(root, held["id"], version="5.0")

    digest, files = digests.spec_digest(root)
    decisions.decision_open(root, cycle="prod-five", kind="spec",
                            packet="The spec.", digest=digest, files=files)
    decisions.settle_decision(root, "spec@prod-five", "drop", [], "", None)
    code, body, err = _close(root, held["id"], "--version", "5.0")
    assert code == 0, (code, body, err)
    assert body.get("state") == "closed", (body, err)
    assert body.get("version") == "5.0", (body, err)
