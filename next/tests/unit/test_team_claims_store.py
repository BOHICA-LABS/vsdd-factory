"""The claim store's own tests: the typed scopes held to the spec's
table (D1), the never-raising read (5.4), the record against the schema,
the flush row, and the write-path guard's cases (D4). Plan
widen/wave-4/team-claims.md section 7, the ``s`` row."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

import pytest

from tests.design import design_path
from tests.unit.story_ready import make_project
from vsdd.state import claims
from vsdd.state.store import StoreRefused, write_via_tmp

NEXT = Path(__file__).resolve().parents[2]


@pytest.fixture()
def project(tmp_path):
    return make_project(tmp_path)


def _spec_rows() -> dict:
    with design_path("tables/work-claim-scopes.toml").open("rb") as handle:
        rows = tomllib.load(handle)
    return {row["id"]: row for row in rows.get("scope", [])}


def test_table_tie_scopes_are_the_spec_table(project):
    # D1: SCOPES is the typed view of the spec's table, held to it here.
    rows = _spec_rows()
    assert set(rows) == set(claims.SCOPE_IDS)
    for scope_id, row in rows.items():
        typed = claims.parse_scope(scope_id)
        assert typed.held == row["held"], scope_id
        assert typed.workflows == tuple(row.get("workflows") or ()), scope_id
        assert list(typed.covers_paths) == list(row.get("covers_paths") or []), scope_id
        assert list(typed.covers_new) == list(row.get("covers_new") or []), scope_id
        assert typed.file == row["file"], scope_id


def test_table_tie_story_template_names_the_group_fields():
    typed = claims.parse_scope("story.<id>")
    assert "<id>" in typed.file and "<cycle>" in typed.file
    assert typed.held == "unit"


def test_covering_twelve_paths_by_hand(project):
    # Twelve paths over the four covers fields, new and existing, and
    # local/: each answers the scopes whose covers take it.
    cases = [
        ("cycles/c1/units/story.S-1.01.json", ("story.<id>", "paths")),
        ("cycles/c1/units/story.S-9.99.json", ("story.<id>", "paths")),
        ("cycles/c1/red/S-1.01.json", ("story.<id>", "paths")),
        ("demo/c1/S-1.01/demo.md", ("story.<id>", "paths")),
        ("holdout/evaluations/c1/story.S-1.01-a.json", ("story.<id>", "paths")),
        ("cycles/c1/decisions/rule.S-1.01.json", ("story.<id>", "new")),
        ("cycles/c1/decisions/rule.S-1.01.md", ("story.<id>", "new")),
        ("cycles/c1/cycle.json", ("cycle", "paths")),
        ("cycles/c1/units/spike-x.json", None),
        ("specs/product/keep.md", ("spec", "paths")),
        ("cycles/c2/cycle.json", ("open", "new")),
        ("local/notes/whatever.json", None),
    ]
    for relative, expected in cases:
        found = {(scope, kind) for scope, _cycle, kind in claims.covering(relative)}
        if expected is None:
            assert not found, (relative, found)
            continue
        assert expected in found, (relative, found)


def test_covering_star_stays_in_a_segment():
    # the cycle scope's * never crosses a slash: a nested path is not a
    # unit record of the cycle
    found = [c for c in claims.covering("cycles/c1/units/deep/x.json")
             if c[0] == "cycle"]
    assert not found
    whole = [c for c in claims.covering("cycles/c1/units/x.json")
             if c[0] == "cycle"]
    assert whole, "the unbroken star still covers one segment"


def test_read_answers_none_for_absence(project):
    assert claims.read(project, "c1", "cycle") is None
    assert claims.read(project, "c1", "story.S-9.01") is None


def test_read_holds_the_record_whole(project):
    record = {
        "schema": 1, "scope": "cycle", "cycle": "c1", "workflow": "wave",
        "subject": "W-01",
        "holder": {"name": "Ada", "email": "a@example.invalid",
                   "clone": "5f0c2a9d81b3e746", "label": "ada"},
        "run": "r-1", "at": "2026-11-26T14:02:11Z", "plugin": "1.0.0",
    }
    claims_py = claims.claim_path(project, "c1", "cycle")
    claims_py.parent.mkdir(parents=True, exist_ok=True)
    claims_py.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    assert claims.read(project, "c1", "cycle")["holder"]["clone"] == "5f0c2a9d81b3e746"


def test_read_never_raises_on_a_corrupt_file(project):
    path = claims.claim_path(project, "c1", "cycle")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{not json", encoding="utf-8")
    answer = claims.read(project, "c1", "cycle")
    assert answer["unreadable"] and answer["holder"] == {}
    assert answer["scope"] == "cycle"


def test_read_flags_over_cap_and_schema(project):
    path = claims.claim_path(project, "c1", "cycle")
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "schema": 1, "scope": "cycle", "cycle": "c1", "workflow": "wave",
        "subject": "W-01", "holder": {"name": "A", "email": "e@x.invalid",
                                      "clone": "5f0c2a9d81b3e746"},
        "run": "r-1", "at": "2026-11-26T14:02:11Z", "plugin": "1.0.0",
    }
    # over the cap: padding through an open object the schema allows
    padded = dict(record, subject="x" * (claims.CLAIM_CAP + 1))
    path.write_text(json.dumps(padded), encoding="utf-8")
    assert "cap" in claims.read(project, "c1", "cycle")["unreadable"]
    # failing the schema: no holder at all
    broken = dict(record, holder={})
    path.write_text(json.dumps(broken), encoding="utf-8")
    assert claims.read(project, "c1", "cycle")["unreadable"]
    # misnamed: a story stem that is not the record's scope
    story_path = claims.claim_path(project, "c1", "story.S-9.01")
    story_path.write_text(json.dumps(record), encoding="utf-8")
    assert claims.read(project, "c1", "story.S-9.01")["unreadable"]


def test_spec_reader_against_the_record_page(project):
    # 5.4 (1)'s second checker: the grammar of a claim is the schema, the
    # stem and the folder; all else is held by somebody else. Written from
    # records/work-claim.md and run against read over generated files.
    base = Path(project) / ".factory"
    good = {
        "schema": 1, "scope": "story.S-7.03", "cycle": "auth", "workflow": "story",
        "subject": "S-7.03",
        "holder": {"name": "A", "email": "a@x.invalid", "clone": "5f0c2a9d81b3e746"},
        "run": "r-1", "at": "2026-11-26T14:02:11Z", "plugin": "1.0.0",
    }
    base.joinpath("cycles/auth/claims/story.S-7.03.json").parent.mkdir(parents=True)
    base.joinpath("cycles/auth/claims/story.S-7.03.json").write_text(json.dumps(good))
    assert claims.read(project, "auth", "story.S-7.03")["scope"] == "story.S-7.03"
    # a claim out of the claims folder is no claim file at all
    assert not claims.is_claim("cycles/auth/units/story.S-7.03.json")
    # a stem whose story disagrees with the record's scope is unreadable,
    # not free: the file is held by somebody else
    base.joinpath("cycles/auth/claims/story.S-2.99.json").write_text(json.dumps(good))
    answer = claims.read(project, "auth", "story.S-2.99")
    assert answer["unreadable"] and answer["scope"] == "story.S-2.99"


def test_parse_scope_paths(project):
    assert claims.parse_scope("cycle").id == "cycle"
    assert claims.parse_scope("open.hotfix").id == "open.hotfix"
    bound = claims.parse_scope("story.S-1.01")
    assert bound.rel("c1") == "cycles/c1/claims/story.S-1.01.json"
    for bad in ("story.../x", "story.S 1", "story.é", "*", "story.", "nope"):
        with pytest.raises(claims.ClaimError):
            claims.parse_scope(bad)


def test_state_of_answers_the_four_states(project):
    from tests.unit._team_repo import set_keys

    assert claims.state_of(project, "c1", "S-9.01") == "none"
    set_keys(project, "team", enabled=True)
    assert claims.state_of(project, "c1", "S-9.01") == "free"
    from vsdd.state.claims import clone_id

    record = {
        "schema": 1, "scope": "story.S-9.01", "cycle": "c1", "workflow": "story",
        "subject": "S-9.01",
        "holder": {"name": "A", "email": "e@x.invalid", "clone": clone_id(project)},
        "run": "r-1", "at": "2026-11-26T14:02:11Z", "plugin": "1.0.0",
    }
    path = claims.claim_path(project, "c1", "story.S-9.01")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record), encoding="utf-8")
    assert claims.state_of(project, "c1", "S-9.01") == "here"
    other = dict(record)
    other["holder"] = {"name": "B", "email": "b@x.invalid", "clone": "ffffffffffffffff"}
    path.write_text(json.dumps(other), encoding="utf-8")
    assert claims.state_of(project, "c1", "S-9.01") == "elsewhere"


def test_guard_case_one_foreign_claim_on_the_path(project):
    from vsdd.state.claims import clone_id
    from tests.unit._team_repo import set_keys

    set_keys(project, "team", enabled=True)  # a check runs while team use is on
    record = {
        "schema": 1, "scope": "cycle", "cycle": "c1", "workflow": "wave",
        "subject": "W-01",
        "holder": {"name": "B", "email": "b@x.invalid", "clone": "ffffffffffffffff"},
        "run": "r-2", "at": "2026-11-26T14:02:11Z", "plugin": "1.0.0",
    }
    path = claims.claim_path(project, "c1", "cycle")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record), encoding="utf-8")
    target = Path(project) / ".factory" / "cycles" / "c1" / "cycle.json"
    with pytest.raises(StoreRefused) as exc:
        write_via_tmp(target, b"{}")
    assert exc.value.code == "claim_not_held"
    assert "belongs to cycle" in str(exc.value)
    _ = clone_id


def test_guard_quiet_for_own_claim_and_unclaimed_paths(project):
    from vsdd.state.claims import clone_id

    record = {
        "schema": 1, "scope": "cycle", "cycle": "c1", "workflow": "wave",
        "subject": "W-01",
        "holder": {"name": "A", "email": "a@x.invalid", "clone": clone_id(project)},
        "run": "r-1", "at": "2026-11-26T14:02:11Z", "plugin": "1.0.0",
    }
    path = claims.claim_path(project, "c1", "cycle")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record), encoding="utf-8")
    target = Path(project) / ".factory" / "cycles" / "c1" / "cycle.json"
    write_via_tmp(target, b"{}\n")  # this clone's claim: quiet
    stranger = Path(project) / ".factory" / "docs" / "elsewhere.md"
    write_via_tmp(stranger, b"hi\n")  # nothing covers it: quiet
    local = Path(project) / ".factory" / "local" / "notes" / "x.json"
    write_via_tmp(local, b"{}\n")  # local/: never tracked, never guarded


def test_guard_case_one_stays_quiet_with_team_use_off(project):
    # finding WR-team-claims-8 (s:guard_off): the head of the checks table
    # reads "a check runs only while team use is on". With team use off a
    # foreign claim on the path is not this store's business: the write
    # stands, and vsdd claim take would refuse and claim release is not
    # built — the unit must be writable (break tc-guard-off-fires).
    from tests.unit._team_repo import set_keys

    set_keys(project, "team", enabled=False)
    record = {
        "schema": 1, "scope": "cycle", "cycle": "c1", "workflow": "wave",
        "subject": "W-01",
        "holder": {"name": "B", "email": "b@x.invalid",
                   "clone": "ffffffffffffffff"},
        "run": "r-2", "at": "2026-11-26T14:02:11Z", "plugin": "1.0.0",
    }
    path = claims.claim_path(project, "c1", "cycle")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record), encoding="utf-8")
    target = Path(project) / ".factory" / "cycles" / "c1" / "cycle.json"
    write_via_tmp(target, b"{}\n")  # quiet: team use is off


def test_guard_case_two_bound_run_of_this_process(project):
    # D4 case 2: no claim, a workflow that takes the scope, a run bound in
    # this process whose start is not before the clone record's created.
    from tests.unit._team_repo import set_keys
    from vsdd.state import claims as claims_mod
    from vsdd.state.runs import run_open

    set_keys(project, "team", enabled=True)
    from vsdd.state.clone import clone_new

    try:
        clone_new(project, how="joined", label="lab", remote_head="0" * 64)
    except StoreRefused as exc:
        if exc.code != "clone_exists":
            raise
    run = run_open(project, workflow="story", cycle="c1", session="s1",
                   subject="S-9.01", stories=["S-9.01"])
    claims_mod.unbind(project)
    target = Path(project) / ".factory" / "cycles" / "c1" / "units" / "story.S-9.01.json"
    # nothing bound: quiet (a person's or another process's write)
    write_via_tmp(target, b"{}\n")
    claims_mod.bind(project, run["id"])
    try:
        with pytest.raises(StoreRefused) as exc:
            write_via_tmp(target, b"{}\n")
        assert exc.value.code == "claim_not_held"
        assert "no clone" in str(exc.value)
    finally:
        claims_mod.unbind(project)
    # a run whose workflow takes no claim for the path is quiet
    other = run_open(project, workflow="discover", cycle="c1", session="s2")
    claims_mod.bind(project, other["id"])
    try:
        write_via_tmp(target, b"{}\n")
    finally:
        claims_mod.unbind(project)


def test_flush_row_round_trip_and_ten_losses(project):
    from vsdd.state.claims_sync import flush_row, write_flush_row

    assert flush_row(project) == {"in_flight": "", "lost": []}
    write_flush_row(project, lambda record: record.update({"in_flight": "claimed"}))
    for index in range(12):
        def mutate(record: dict, index=index) -> None:
            record["lost"].insert(0, {"scope": f"story.S-1.{index:02d}",
                                      "cycle": "c1", "commit": "0" * 40,
                                      "by": "Ada", "holder": "f" * 16, "at": ""})
        write_flush_row(project, mutate)
    row = flush_row(project)
    assert row["in_flight"] == "claimed"
    assert len(row["lost"]) == 10  # ten entries, the oldest leave
    assert row["lost"][0]["scope"] == "story.S-1.11"


def test_schemas_fixtures_carry_the_work_claim_schema():
    fixtures = NEXT / "tests" / "unit" / "fixtures" / "schemas" / "work-claim"
    assert (fixtures / "valid_story.json").is_file()
    assert list((fixtures / "valid_story.json").parent.glob("invalid_*.json"))
    from vsdd.schema import load_registry, validate

    registry = load_registry(NEXT / "plugins" / "vsdd-factory" / "schemas")
    schema = registry["work-claim.schema.json"]
    record = json.loads((fixtures / "valid_story.json").read_text())
    assert validate(record, schema, registry) == []


def test_record_kinds_claim_the_claim_files():
    # the flush row (T-PUBLISH's record row): every claim file is claimed
    # by the kind, and nothing beside the claim files of the claims
    # folder is
    from vsdd.state.commits import record_kinds

    rows = [row for row in record_kinds() if row["kind"] == "work-claim"]
    assert len(rows) == 1
    row = rows[0]
    assert row["claim"]("cycles/c1/claims/story.S-9.01.json")
    assert row["claim"]("cycles/_standing/claims/spec.json")
    assert row["cap"] == claims.CLAIM_CAP
    assert row["schema"] == "work-claim"
    assert not row["claim"]("cycles/c1/units/story.S-9.01.json")
    assert not row["claim"]("cycles/c1/claims/x.txt")


def test_scopes_is_the_typed_view_in_table_order():
    # finding WR-team-claims-12: SCOPES is the typed view, held to the
    # spec's table (D1) — one row per table scope, in its order. The read
    # is the design read's (tests.design.design_path), so it holds on the
    # staging layout and on the promoted one (CI-F2).
    import vsdd.state.claims as claims_module

    table = design_path("tables/work-claim-scopes.toml")
    ids = [line.split("id = ", 1)[1].strip().strip('"')
           for line in table.read_text(encoding="utf-8").splitlines()
           if line.startswith("id = ")]
    assert [s.id for s in claims_module.SCOPES] == ids
    assert claims_module.SCOPES[0].covers_paths, "the rows are the typed rows"
