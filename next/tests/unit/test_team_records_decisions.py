"""The stored order of decisions and the settle checks (plan
widen/wave-5/team-records.md 3.1, 7; RR P1; findings D33-7, D33-8, D33-28).

The T-ORDER table by hand — every leg gives the records times that
contradict their places, and the place wins. The settle checks run in table
order through one private function, and a row that cannot be run refuses
``settle_check_broken``, nothing written.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from .state_fixtures import approve_spec, make_project, open_cycle, open_release
from vsdd.delivery.dependencies import _note_of_decisions, approved
from vsdd.state import decisions
from vsdd.state.store import (
    StoreRefused,
    read_record,
    write_record,
)

CYCLES = ("cy-a", "cy-b", "cy-c", "cy-d")


def _hand(root, cycle: str, *, kind: str = "spec", ident: str = "",
          follows=None, opened="2026-12-01T10:00:00Z",
          status="open", choice=""):
    """A decision record written by hand, with or without its place: what a
    fetched record of an older clone holds."""
    ident = ident or kind
    record = {
        "id": ident,
        "kind": kind,
        "status": status,
        "choice": choice,
        "values": {},
        "note": "",
        "digest": "",
        "opened": opened,
    }
    if status != "open":
        record["settled"] = opened
        record["settled_by"] = "terminal"
        record["settled_by_session"] = ""
    if follows is not None:
        record["follows"] = follows
    write_record(decisions._decision_path(root, cycle, ident), record,
                 cap=decisions.RECORD_CAP, schema="decision-record")


def _stored(root, ident: str) -> dict:
    cycle, bare = decisions.resolve_decision(root, ident)
    record = read_record(decisions._decision_path(root, cycle, bare), "decision-record")
    assert record is not None
    return record


def _cycles(root):
    for name in CYCLES:
        open_cycle(root, name)


def _merge(root, cycle: str, story: str, *, dependencies=(), now=None):
    """A ``merge.<story>`` decision opened through the store: it stores the
    link of the spec decision in force (D4)."""
    return decisions.decision_open(
        root, cycle=cycle, kind="merge", subject=story,
        packet=f"# Merge {story}\n", dependencies=list(dependencies), now=now,
    )


def test_table(tmp_path):
    """T-ORDER by hand: the place wins over the time, always."""
    root = make_project(tmp_path)
    _cycles(root)
    # spec@a: no key, opened 10:00. spec@b: follows 0, opened 09:00.
    _hand(root, "cy-a", follows=None, opened="2026-12-01T10:00:00Z")
    _hand(root, "cy-b", follows=0, opened="2026-12-01T09:00:00Z")
    assert decisions.latest_decision(root, "spec")[0] == "spec@cy-b"

    # b (0) and c (1, opened 08:00): c, the greater place.
    _hand(root, "cy-c", follows=1, opened="2026-12-01T08:00:00Z")
    assert decisions.latest_decision(root, "spec")[0] == "spec@cy-c"

    # b reopened: 1 + the greatest place (c holds 1), so latest b again,
    # though c is the newer opener by the clock.
    reopened = decisions.decision_open(
        root, cycle="cy-b", kind="spec", packet="# Spec b\n",
        now="2026-12-01T07:00:00Z",
    )
    assert reopened["follows"] == 2
    assert decisions.latest_decision(root, "spec")[0] == "spec@cy-b"

    # No follows anywhere: ordered by opened as written before.
    bare = make_project(tmp_path / "bare")
    open_cycle(bare, "cy-a")
    open_cycle(bare, "cy-b")
    _hand(bare, "cy-a", follows=None, opened="2026-12-01T10:00:00Z")
    _hand(bare, "cy-b", follows=None, opened="2026-12-01T09:00:00Z")
    assert decisions.latest_decision(bare, "spec")[0] == "spec@cy-a"
    assert decisions.order_problem(bare, "spec") == []


def test_two_heads(tmp_path):
    """c and d both at place 3: neither is the latest, the problem lists
    both, and the specification is not approved — whatever the times say."""
    root = make_project(tmp_path)
    _cycles(root)
    _hand(root, "cy-c", follows=3, opened="2026-12-01T09:00:00Z", status="approved",
          choice="approve")
    _hand(root, "cy-d", follows=3, opened="2026-12-01T08:00:00Z", status="approved",
          choice="approve")
    problem = decisions.order_problem(root, "spec")
    assert sorted(problem) == ["spec@cy-c", "spec@cy-d"]
    ok, detail = decisions.spec_approved(root)
    assert ok is False
    assert "spec@cy-c" in detail and "spec@cy-d" in detail


def test_spec_link_of_a_merge(tmp_path):
    """A ``merge`` record stores the link of the spec decision in force; the
    dependency note keeps a merge whose link is in force and skips one whose
    link a reopening superseded (C4, D4)."""
    root = make_project(tmp_path)
    _cycles(root)
    # The spec decision in force at place 0, approved.
    _hand(root, "cy-a", follows=0, opened="2026-12-01T09:00:00Z", status="approved",
          choice="approve")
    assert decisions.spec_in_force(root) == "spec@cy-a:0"
    # The merge carries that link, and a time that says the opposite.
    _merge(root, "cy-b", "S-1.01", dependencies=("npm:left-pad 1.0",),
           now="2026-12-01T10:00:00Z")
    decisions.settle_decision(root, "merge.S-1.01@cy-b", "approve", {}, "", "s",
                              now="2026-12-01T10:30:00Z")
    # A merge opened before the approval, no link: the time leg decides.
    opened_c = _merge(root, "cy-c", "S-1.02", dependencies=("npm:right-pad 2.0",),
                      now="2026-12-01T08:00:00Z")
    # An older clone's record: the link was never written into it.
    older = _stored_merge(root, opened_c["id"], "cy-c")
    older.pop("spec", None)
    write_record(decisions._decision_path(root, "cy-c", opened_c["id"]), older,
                 cap=decisions.RECORD_CAP, schema="decision-record")
    decisions.settle_decision(root, "merge.S-1.02@cy-c", "approve", {}, "", "s",
                              now="2026-12-01T11:30:00Z")
    entries: list = []
    versions: set = set()
    note = _note_of_decisions(root, entries, versions)
    assert note == ""
    names = sorted(entry.name for entry in entries)
    assert names == ["left-pad", "right-pad"], names

    # The spec decision reopened: its place moves, the link in force moves
    # with it, and the merge decided against the elder link is skipped. The
    # reopened record's settled stamp is set EARLIER than the merge's, so the
    # time leg of the note keeps the merge only when the link leg is lost —
    # the place and the time contradict each other (plan 7).
    _hand(root, "cy-a", follows=1, opened="2026-12-01T09:30:00Z", status="approved",
          choice="approve")
    assert decisions.spec_in_force(root) == "spec@cy-a:1"
    entries_again: list = []
    assert _note_of_decisions(root, entries_again, versions) == ""
    names = [entry.name for entry in entries_again]
    assert names == ["right-pad"], names


def test_empty_spec_link_is_a_link(tmp_path):
    """A ``merge`` opened while no spec decision is in force stores the
    empty link — the product's own value (3.1). It reads as a link, not as
    no key: unequal to the link in force once the spec is approved, the
    merge is not counted by its time alone; equal to no link in force, it
    is counted as the base read it (WR-team-records-C1-1)."""
    root = make_project(tmp_path)
    _cycles(root)
    # No spec decision approved yet: the merge stores ''.
    opened = _merge(root, "cy-b", "S-1.01", dependencies=("npm:early 1.0",),
                    now="2026-12-01T08:00:00Z")
    assert opened["spec"] == ""
    assert decisions.spec_in_force(root) == ""
    # The spec approved at 09:00, the merge approved later — the time leg
    # would count it; the unequal links exclude it.
    _hand(root, "cy-a", follows=0, opened="2026-12-01T09:00:00Z", status="approved",
          choice="approve")
    assert decisions.spec_in_force(root) == "spec@cy-a:0"
    decisions.settle_decision(root, "merge.S-1.01@cy-b", "approve", {}, "", "s",
                              now="2026-12-01T10:00:00Z")
    entries: list = []
    assert _note_of_decisions(root, entries, set()) == ""
    assert [entry.name for entry in entries] == [], entries
    # With no spec in force the empty link equals it: the merge is counted.
    plain = make_project(tmp_path / "plain")
    open_cycle(plain, "cy-b")
    _merge(plain, "cy-b", "S-1.02", dependencies=("npm:late 2.0",),
           now="2026-12-01T08:00:00Z")
    decisions.settle_decision(plain, "merge.S-1.02@cy-b", "approve", {}, "", "s",
                              now="2026-12-01T10:00:00Z")
    entries_plain: list = []
    assert _note_of_decisions(plain, entries_plain, set()) == ""
    assert [entry.name for entry in entries_plain] == ["late"], entries_plain


def test_odd(tmp_path):
    """A ``follows`` that is no integer and a malformed ``spec`` link in a
    fetched record: no key, ordered as written before, no crash (5.1); a
    record of another kind that does not read is no listing's undo
    (WR-team-records-1)."""
    root = make_project(tmp_path)
    _cycles(root)
    _hand(root, "cy-a", follows="three", opened="2026-12-01T10:00:00Z")
    _hand(root, "cy-b", follows=None, opened="2026-12-01T09:00:00Z")
    _hand(root, "cy-c", follows=True, opened="2026-12-01T08:00:00Z")
    merge = _merge(root, "cy-d", "S-1.01", dependencies=("npm:wedge 1.0",),
                   now="2026-12-01T07:00:00Z")
    stale = _stored_merge(root, merge["id"], "cy-d")
    stale["spec"] = "not a link"
    write_record(decisions._decision_path(root, "cy-d", merge["id"]), stale,
                 cap=decisions.RECORD_CAP, schema="decision-record")
    assert decisions.latest_decision(root, "spec")[0] == "spec@cy-a"
    assert decisions.order_problem(root, "spec") == []
    assert decisions.spec_in_force(root) == ""
    # The merge with the malformed link is settled approved: its link reads
    # as no key, the time leg decides, and its dependency is counted (5.1;
    # WR-team-records-5).
    decisions.settle_decision(root, "merge.S-1.01@cy-d", "approve", {}, "", "s",
                              now="2026-12-01T11:00:00Z")
    entries: list = []
    assert _note_of_decisions(root, entries, set()) == ""
    assert [entry.name for entry in entries] == ["wedge"]
    # A record of another kind that does not read is skipped by the kind's
    # filter before it is read; a kind-filtered open stands.
    wrecked = decisions._decision_path(root, "cy-d", "merge.uncommitted")
    wrecked.with_suffix(".json").write_text("{}", encoding="utf-8")
    opened = decisions.decision_open(root, cycle="cy-a", kind="spec",
                                     packet="# Spec again\n",
                                     now="2026-12-01T12:00:00Z")
    assert opened["follows"] == 0
    assert decisions.latest_decision(root, "spec")[0] == "spec@cy-a"


def test_unreadable_sibling_stops_no_opening(tmp_path):
    """A sibling of the kind whose record does not read is skipped for the
    place and named in the opening's answer: one unreadable record ends no
    opening of its kind (widen-team-records-r2-C1-1), the follows one past
    the greatest readable one, and the merge's link is measured over the
    readable spec records the same way."""
    root = make_project(tmp_path)
    _cycles(root)
    _hand(root, "cy-a", follows=0, opened="2026-12-01T09:00:00Z")
    _hand(root, "cy-b", follows=1, opened="2026-12-01T08:00:00Z")
    corrupt = decisions._decision_path(root, "cy-b", "spec.wrecked")
    corrupt.parent.mkdir(parents=True, exist_ok=True)
    corrupt.with_suffix(".json").write_text("{", encoding="utf-8")

    opened = decisions.decision_open(root, cycle="cy-c", kind="spec",
                                     packet="# again\n",
                                     now="2026-12-01T12:00:00Z")
    assert opened["follows"] == 2
    path = "cycles/cy-b/decisions/spec.wrecked.json"
    assert path in opened["unreadable_siblings"], opened
    # The stored record carries no such key: the answer's alone.
    assert "unreadable_siblings" not in _stored(root, "spec@cy-c")

    # A merge beside the unreadable spec sibling: the link in force is read
    # from the readable records — the open spec@cy-c stores no link — and
    # the skipped path is named here too.
    merged = decisions.decision_open(root, cycle="cy-d", kind="merge",
                                     subject="S-1.01", packet="# m\n",
                                     now="2026-12-01T12:30:00Z")
    assert merged["spec"] == ""
    assert path in merged["unreadable_siblings"], merged


def _stored_merge(root, ident: str, cycle: str) -> dict:
    record = read_record(decisions._decision_path(root, cycle, ident), "decision-record")
    assert record is not None
    return record


def _row_module(seen: list, row) -> object:
    def fake(name, *args):
        return SimpleNamespace(row=row)

    return fake


def test_checks(tmp_path, monkeypatch):
    """RR P1 (1): a row that passes is called once with the seven arguments,
    ``values`` the normalised dict; the record settles."""
    root = make_project(tmp_path)
    open_release(root)
    seen: list = []

    def row(project, cycle, record, choice, values, note, *, now):
        seen.append((cycle, dict(record), choice, dict(values), note, now))

    monkeypatch.setattr(decisions, "SETTLE_CHECKS", ("kept:row",))
    monkeypatch.setattr(decisions, "import_module", _row_module(seen, row))
    settled = decisions.settle_decision(root, "release", "approve", {}, "", "s",
                                        now="2026-12-01T09:00:00Z")
    assert settled["status"] == "approved"
    assert len(seen) == 1
    cycle, record, choice, values, note, now = seen[0]
    assert cycle == "product-1" and choice == "approve"
    assert record["status"] == "open" and record["id"] == "release"
    assert values == {} and note == "" and now == "2026-12-01T09:00:00Z"


def test_checks_refusal_leaves(tmp_path, monkeypatch):
    """RR P1 (2): a row raising ``StoreRefused`` refuses with its own code
    and text; the record's file is unchanged."""
    root = make_project(tmp_path)
    open_release(root)
    before = _stored(root, "release")

    def row(*_a, **_k):
        raise StoreRefused("x", "y")

    monkeypatch.setattr(decisions, "SETTLE_CHECKS", ("kept:row",))
    monkeypatch.setattr(decisions, "import_module", _row_module([], row))
    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(root, "release", "approve", {}, "", "s")
    assert exc.value.code == "x" and str(exc.value) == "y"
    assert _stored(root, "release") == before


def test_checks_broken(tmp_path, monkeypatch):
    """RR P1 (3), (4): a pointer that does not resolve, and a row raising a
    ``ValueError``, refuse ``settle_check_broken`` naming the pointer —
    each after the same input settled with the passing row."""
    root = make_project(tmp_path)
    seen: list = []

    def row(*_a, **_k):
        seen.append(1)

    def importer(name, *args):
        if name == "missing":
            raise ImportError(f"no module named {name!r}")
        return SimpleNamespace(row=row)

    for pointer, breaker in (("missing:nope", None), ("kept:row", ValueError("no path"))):
        open_release(root)
        # The passing row settles the same input first.
        monkeypatch.setattr(decisions, "SETTLE_CHECKS", ("kept:row",))
        monkeypatch.setattr(decisions, "import_module", importer)
        assert decisions.settle_decision(root, "release", "approve", {}, "", "s")["status"]

        def broken(*_a, _breaker=breaker, **_k):
            if _breaker is not None:
                raise _breaker

        open_release(root)
        monkeypatch.setattr(decisions, "SETTLE_CHECKS", (pointer,))
        monkeypatch.setattr(decisions, "import_module",
                            _row_module(seen, broken) if breaker is not None else importer)
        with pytest.raises(StoreRefused) as exc:
            decisions.settle_decision(root, "release", "approve", {}, "", "s")
        assert exc.value.code == "settle_check_broken", exc.value
        assert pointer in str(exc.value)
        assert _stored(root, "release")["status"] == "open"


def _clone_with_list(root, ids: list[str]) -> None:
    """A clone record of a project with team use on, its sync list holding
    ``ids``, written by the store."""
    from ._team_repo import set_keys
    from vsdd.state.clone import clone_new, clone_update

    set_keys(root, "team", enabled=True)
    clone_new(root, how="joined", label="test", remote_head="0" * 40)

    def mutate(record):
        record["sync"]["unpublished"] = list(ids)
        record["sync"]["state"] = "unpushed"

    clone_update(root, mutate)


def test_unpublished_views_and_refusal(tmp_path):
    """The two doors answer a listed settlement as it was open, marked
    ``unpublished``; settling it again refuses ``unpublished`` (D1, 5.2,
    D33-28)."""
    root = make_project(tmp_path)
    approve_spec(root)
    _clone_with_list(root, ["spec@product-1"])
    listed = decisions.decision_read(root, "spec")
    assert listed["status"] == "open" and listed["choice"] == ""
    assert listed["values"] == {} and listed["note"] == ""
    assert listed.get("unpublished") is True
    assert "settled" not in listed and "settled_by" not in listed
    assert "settled_by_person" not in listed and "settled_on" not in listed
    pairs = decisions.decisions_list(root, kind="spec")
    assert pairs and pairs[0][1]["status"] == "open"
    assert decisions.spec_approved(root)[0] is False
    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(root, "spec", "approve", {}, "", "s",
                                  person="A Person <a@example.test>", clone="0123456789abcdef")
    assert exc.value.code == "unpublished"
    assert "vsdd sync" in str(exc.value)
    # Nothing listed: the settlement reads as it was stored.
    plain = make_project(tmp_path / "plain")
    approve_spec(plain)
    assert decisions.decision_read(plain, "spec")["status"] == "approved"
    assert decisions.spec_approved(plain) == (True, "")


def test_no_identity_before_any_write(tmp_path, monkeypatch):
    """T-WHO: with team use on, a settle with no identity git could stamp
    refuses ``no_identity`` before anything is written (D33-8)."""
    root = make_project(tmp_path)
    from ._team_repo import set_keys

    set_keys(root, "team", enabled=True)
    open_release(root)
    before = _stored(root, "release")

    def no_git(cwd, *args, **kwargs):
        raise AssertionError(f"who ran git {args}")

    monkeypatch.setattr("vsdd.state.preflight.git", no_git)
    with pytest.raises(StoreRefused) as exc:
        decisions.settle_decision(root, "release", "approve", {}, "", "s")
    assert exc.value.code == "no_identity"
    assert "git config user.name" in str(exc.value)
    assert _stored(root, "release") == before


def test_sites_order(tmp_path):
    """C3: the readers that order decisions order them by the places, each
    given times that contradict them."""
    root = make_project(tmp_path)
    _cycles(root)
    # The later place holds the earlier time: the place wins everywhere.
    _hand(root, "cy-a", follows=0, opened="2026-12-01T10:00:00Z", status="approved",
          choice="approve")
    _hand(root, "cy-b", follows=1, opened="2026-12-01T08:00:00Z")

    from vsdd.state.route import _latest_status
    from vsdd.state.surveys.routes import _stale_spec
    from vsdd.state.surveys.settle import _latest_spec
    from vsdd.state.surveys.spec import _latest_spec_stored_approved

    # route._latest_status: the newest decision of the kind.
    assert _latest_status(root, "spec") == ("open", "spec@cy-b")
    # surveys/routes._stale_spec: the latest is open, so no stale approval.
    assert _stale_spec(root) is None
    # surveys/settle._latest_spec, a cycle named: the cycle's own, by place.
    assert _latest_spec(root, "cy-a")[0] == "spec@cy-a"
    # surveys/spec._latest_spec_stored_approved: the latest is open.
    assert _latest_spec_stored_approved(root) is False

    # The route's kind module and the two survey modules share one key: a
    # second approval at a later place moves every reader at once.
    _hand(root, "cy-c", follows=2, opened="2026-12-01T07:00:00Z", status="approved",
          choice="approve")
    assert _latest_status(root, "spec") == ("approved", "spec@cy-c")
    assert _latest_spec_stored_approved(root) is True
    found = _latest_spec(root, "")
    assert found is not None and found[0] == "spec@cy-c"


def test_team_off_stores_no_fields_or_list(tmp_path):
    """With team use off the settle stores neither the person nor the clone
    and lists nothing, whoever is named (3.1, WR-team-records-10)."""
    root = make_project(tmp_path)
    open_release(root)
    settled = decisions.settle_decision(
        root, "release", "approve", {}, "", "s",
        person="A Person <a@example.test>", clone="0123456789abcdef",
    )
    assert settled["status"] == "approved"
    assert "settled_by_person" not in settled
    assert "settled_on" not in settled
    assert decisions.unpublished_ids(root) == frozenset()


def test_sites(tmp_path):
    """C3, each reader by name (WR-team-records-6): every sort the unit
    changed, given times that contradict the places."""
    root = make_project(tmp_path)
    _cycles(root)
    # The later place holds the earlier time, everywhere.
    _hand(root, "cy-a", follows=0, opened="2026-12-01T10:00:00Z")
    _hand(root, "cy-b", follows=1, opened="2026-12-01T08:00:00Z")

    from types import SimpleNamespace

    from vsdd.state.surveys.routes import _brief_status, _ingest_decision_open, _stale_spec
    from vsdd.state.surveys.settle import _apply_selection, _latest_spec

    # routes._brief_status: the brief at the later place is open.
    _hand(root, "cy-c", kind="brief", follows=0, opened="2026-12-01T10:00:00Z",
          status="approved", choice="approve")
    _hand(root, "cy-d", kind="brief", follows=1, opened="2026-12-01T08:00:00Z")
    assert _brief_status(root) == "open"

    # routes._stale_spec (WR-team-records-6): the approved decision at the
    # LATER place is stale; the open record at the lesser place — and by
    # the opened times the later one — is no stale approval.
    _hand(root, "cy-b", ident="spec.stale", follows=2,
          opened="2026-12-01T07:00:00Z", status="approved", choice="approve")
    stale_record = _stored(root, "spec.stale@cy-b")
    stale_record["digest"] = "0" * 64
    write_record(decisions._decision_path(root, "cy-b", "spec.stale"), stale_record,
                 cap=decisions.RECORD_CAP, schema="decision-record")
    stale = _stale_spec(root)
    assert stale is not None and stale == ("spec.stale@cy-b",), stale

    # routes._ingest_decision_open: the standing spec at the later place.
    _hand(root, "_standing", ident="spec", follows=0,
          opened="2026-12-01T10:00:00Z")
    _hand(root, "_standing", ident="spec.extra", follows=1,
          opened="2026-12-01T08:00:00Z")
    assert _ingest_decision_open(root) == "spec@_standing"

    # settle._latest_spec with a cycle given: two records of one cycle.
    _hand(root, "cy-c", ident="spec", follows=0, opened="2026-12-01T10:00:00Z")
    _hand(root, "cy-c", ident="spec.later", follows=1,
          opened="2026-12-01T08:00:00Z", status="approved", choice="approve")
    assert _latest_spec(root, "cy-c")[0] == "spec.later@cy-c"

    # settle._apply_selection: the approved ideas decision at the later
    # place is the one applied.
    _hand(root, "cy-a", kind="ideas", ident="ideas", follows=0,
          opened="2026-12-01T10:00:00Z", status="approved", choice="select")
    first = _stored(root, "ideas@cy-a")
    first["values"] = {"pursue": "E-A"}
    write_record(decisions._decision_path(root, "cy-a", "ideas"), first,
                 cap=decisions.RECORD_CAP, schema="decision-record")
    _hand(root, "cy-b", kind="ideas", ident="ideas", follows=1,
          opened="2026-12-01T08:00:00Z", status="approved", choice="select")
    second = _stored(root, "ideas@cy-b")
    second["values"] = {"pursue": "E-B"}
    write_record(decisions._decision_path(root, "cy-b", "ideas"), second,
                 cap=decisions.RECORD_CAP, schema="decision-record")
    seen: list = []

    def apply_selection(root, values, decided, **kwargs):
        seen.append(dict(values))
        return {"code": ""}

    import vsdd.state.registers as registers

    saved = registers.apply_selection
    registers.apply_selection = apply_selection
    try:
        ctx = SimpleNamespace(root=root, errors=[])
        _apply_selection(ctx)
    finally:
        registers.apply_selection = saved
    assert seen == [{"pursue": "E-B"}], seen
    assert ctx.errors == []


#: The sentinel of the row whose record carries no ``spec`` key at all:
#: the key removed, not a key holding the value null (the rider's check).
_KEY_REMOVED = object()

#: The rows of the C2-2 differential: one stored value a row, each with its
#: expected answer as a literal, written from C4 and 5.1 against the rows'
#: own times — the spec approved at 09:00 (link in force spec@cy-a:0), the
#: merge settled at 11:00. A value the grammar refuses (the superscript
#: digit, the trailing text, the missing cycle, the part match) and every
#: non-str value is no key: the time leg decides, and the merge settled
#: later is counted. The str '' alone is the empty link, unequal to the
#: link in force; so is the place-less form. Equality with the link in
#: force counts the merge. The expectations stand beside the rows, no call
#: of the reader under test agreeing with itself (the rider's check).
_STORED_SPEC_VALUES = (
    ("the value null", None, ["early"]),
    ("the integer 0", 0, ["early"]),
    ("false", False, ["early"]),
    ("an empty list", [], ["early"]),
    ("an empty object", {}, ["early"]),
    ("the empty link", "", []),
    ("the canonical link", "spec@cy-a:0", ["early"]),
    ("the link without the place", "spec@cy-a-", []),
    ("a zero-padded place", "spec@cy-a:00", ["early"]),
    ("a superscript digit", "spec@cy-a:\u00b3", ["early"]),
    ("trailing text", "spec@cy-a:0 trailing", ["early"]),
    ("a missing cycle", "spec@:0", ["early"]),
    ("a str that matches in part", "not a link", ["early"]),
    ("no key at all", _KEY_REMOVED, ["early"]),
)

_FORCE = "spec@cy-a:0"
_SPEC_SETTLED = "2026-12-01T09:00:00Z"
_MERGE_SETTLED = "2026-12-01T11:00:00Z"


@pytest.mark.parametrize(
    "label, value, expected", _STORED_SPEC_VALUES,
    ids=[one[0] for one in _STORED_SPEC_VALUES])
def test_what_approved_reads_of_a_stored_spec(tmp_path, label, value, expected):
    """The differential of WR-team-records-C2-2: one row a stored value,
    its answer the row's own literal, and no value raises (5.1)."""
    root = make_project(tmp_path)
    _cycles(root)
    _hand(root, "cy-a", follows=0, opened=_SPEC_SETTLED, status="approved",
          choice="approve")
    assert decisions.spec_in_force(root) == _FORCE
    opened = _merge(root, "cy-b", "S-1.01", dependencies=("npm:early 1.0",),
                    now="2026-12-01T10:30:00Z")
    record = _stored_merge(root, opened["id"], "cy-b")
    if value is _KEY_REMOVED:
        record.pop("spec", None)
    else:
        record["spec"] = value
    write_record(decisions._decision_path(root, "cy-b", opened["id"]), record,
                 cap=decisions.RECORD_CAP, schema="decision-record")
    decisions.settle_decision(root, "merge.S-1.01@cy-b", "approve", {}, "", "s",
                              now=_MERGE_SETTLED)

    answer = approved(root)
    assert [entry.name for entry in answer.entries] == expected, (label, value)
