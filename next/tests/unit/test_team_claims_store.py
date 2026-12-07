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
from vsdd.state.decisions import decision_open, decision_read, settle_decision
from vsdd.state.store import StoreRefused, write_via_tmp
from vsdd.state.sync import sync as run_sync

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
        assert list(typed.not_paths) == list(row.get("not_paths") or []), scope_id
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
        ("holdout/evaluations/c1/story.S-1.01-1.json", ("story.<id>", "paths")),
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


def test_covering_of_an_evaluation_name_asks_the_writer_s_whole_form(project):
    # ORCH-800: the story scope's holdout cover asks the writer's whole
    # form story.<id>-<n>.json — <n> digits alone, <id> a story id by the
    # identifiers table's Story row. A name with no number
    # (story.S-1.01.json), one whose suffix is not the counter (-a, -x),
    # one whose counter is emptied (story.S-1.01-.json), and one whose id
    # is not a story id fall under the cycle's claim
    # with the folder's other files; the writer's forms, -1 as -12, are
    # the story's alone.
    others = ("story.S-1.01.json", "story.S-1.01-a.json",
              "story.S-1.01-x.json", "story.tsk-1.json",
              "Story.S-1.01-1.json", "story.S-1.01-.json")
    for name in others:
        found = claims.covering(f"holdout/evaluations/c1/{name}")
        pairs = {(scope, kind) for scope, _cycle, kind in found}
        assert ("cycle", "paths") in pairs, name
        assert ("story.<id>", "paths") not in pairs, name
    for name, story in (("story.S-1.01-1.json", "S-1.01"),
                        ("story.S-1.01-12.json", "S-1.01")):
        relative = f"holdout/evaluations/c1/{name}"
        found = claims.covering(relative)
        pairs = {(scope, kind) for scope, _cycle, kind in found}
        assert ("story.<id>", "paths") in pairs, name
        assert ("cycle", "paths") not in pairs, name
        assert claims.matched_story(relative, "paths") == story, name
    # a numberless name binds no story for the guard
    assert claims.matched_story(
        "holdout/evaluations/c1/story.S-1.01.json", "paths") == ""
    assert claims._guard_targets(
        "holdout/evaluations/c1/story.S-1.01.json") == [("cycle", "c1", "paths")]
    assert claims._guard_targets(
        "holdout/evaluations/c1/story.S-1.01-1.json") == [
        ("story.S-1.01", "c1", "paths")]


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


def test_guard_bound_story_run_writes_another_storys_unit(project):
    # case 2's other edge (WB-team-handoff-3): the bound story run's
    # refusal is tied to the story the path names. Another story's unit
    # record the run does not name is written where no claim stands on it;
    # with that other story's claim held elsewhere, case 1 keeps its
    # refusal. The broken reader fed story_of the whole units path, whose
    # prefix is never "story.", so the check never ran and every story
    # write of a bound run was refused (break wb3-guard-whole-path).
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
    claims_mod.bind(project, run["id"])
    minted = Path(project) / ".factory" / "cycles" / "c1" / "units" \
        / "story.S-0.01.json"
    try:
        # no claim stands on the minted story: the write is quiet
        write_via_tmp(minted, b"{}\n")
        # the same story's claim held elsewhere: case 1 refuses, as ever
        foreign = {
            "schema": 1, "scope": "story.S-0.01", "cycle": "c1",
            "workflow": "story", "subject": "S-0.01",
            "holder": {"name": "B", "email": "b@x.invalid",
                       "clone": "ffffffffffffffff"},
            "run": "r-2", "at": "2026-11-26T14:02:11Z", "plugin": "1.0.0",
        }
        claim_path = claims_mod.claim_path(project, "c1", "story.S-0.01")
        claim_path.parent.mkdir(parents=True, exist_ok=True)
        claim_path.write_text(json.dumps(foreign), encoding="utf-8")
        with pytest.raises(StoreRefused) as exc:
            write_via_tmp(minted, b"{}\n")
        assert exc.value.code == "claim_not_held"
        assert "belongs to story.S-0.01" in str(exc.value)
    finally:
        claims_mod.unbind(project)



def _bind_story_run(project, subject: str = "S-9.01"):
    """Team use on, a clone record, and a bound story run for ``subject``;
    answers the claims module the caller must unbind."""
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
                   subject=subject, stories=[subject])
    claims_mod.bind(project, run["id"])
    return claims_mod


def _foreign_story_claim(project, story: str) -> Path:
    """A claim on ``story`` held by another clone, in this clone's mount."""
    foreign = {
        "schema": 1, "scope": f"story.{story}", "cycle": "c1",
        "workflow": "story", "subject": story,
        "holder": {"name": "B", "email": "b@x.invalid",
                   "clone": "ffffffffffffffff"},
        "run": "r-2", "at": "2026-11-26T14:02:11Z", "plugin": "1.0.0",
    }
    claim_path = claims.claim_path(project, "c1", f"story.{story}")
    claim_path.parent.mkdir(parents=True, exist_ok=True)
    claim_path.write_text(json.dumps(foreign), encoding="utf-8")
    return claim_path


def _guard_free_matrix(project, kinds):
    """The D4 case 2 matrix over ``kinds`` of the story scope's covers
    paths (WB-team-handoff-3, widen-team-handoff-r2-C1-1): the bound
    run's own story is refused with no claim standing, another story is
    quiet with no claim and refused with its claim held elsewhere."""
    paths = {
        "units": ("cycles/c1/units/story.S-9.01.json",
                  "cycles/c1/units/story.S-0.02.json"),
        "red": ("cycles/c1/red/S-9.01.json",
                "cycles/c1/red/S-0.02.json"),
        "demo": ("demo/c1/S-9.01/page.md",
                 "demo/c1/S-0.02/page.md"),
        "holdout": ("holdout/evaluations/c1/story.S-9.01-1.json",
                    "holdout/evaluations/c1/story.S-0.02-1.json"),
        "decisions-json": ("cycles/c1/decisions/x.S-9.01.json",
                           "cycles/c1/decisions/x.S-0.02.json"),
        "decisions-md": ("cycles/c1/decisions/review.S-9.01.md",
                         "cycles/c1/decisions/review.S-0.02.md"),
        "decisions-spec-gap": (
            "cycles/c1/decisions/spec-gap.S-9.01.json",
            "cycles/c1/decisions/spec-gap.S-0.02.json"),
    }
    factory = Path(project) / ".factory"
    claims_mod = _bind_story_run(project)
    try:
        for kind in kinds:
            own, other = paths[kind]
            with pytest.raises(StoreRefused) as exc:
                write_via_tmp(factory / own, b"{}\n")
            assert exc.value.code == "claim_not_held", kind
            assert "held by no clone" in str(exc.value), kind
            write_via_tmp(factory / other, b"{}\n")
            # widen-team-handoff-r4 (ORCH-571): that write leaves the file
            # standing, and a standing covers_new file of the story scope
            # is anyone's to change — the foreign claim's refusal below is
            # a creation's, so the file is taken down before it is laid.
            (factory / other).unlink()
            claim_path = _foreign_story_claim(project, "S-0.02")
            with pytest.raises(StoreRefused) as exc:
                write_via_tmp(factory / other, b"{}\n")
            assert exc.value.code == "claim_not_held", kind
            assert "belongs to story.S-0.02" in str(exc.value), kind
            claim_path.unlink()
    finally:
        claims_mod.unbind(project)


def test_guard_bound_run_story_matrix_over_the_covers_paths(project):
    # WB-team-handoff-3: the story of case 2 is read from the covering
    # match, so the matrix holds over every covers path of the story
    # scope, not over the units file alone. The broken stem reader
    # answered '' for a red record, a demo page and a decision packet,
    # so another story's write under them was refused where no claim
    # stood.
    _guard_free_matrix(project, ("units", "red", "demo"))


def test_guard_bound_run_holdout_evaluation_story_matches(project):
    # widen-team-handoff-r2-C1-1: the stem of
    # holdout/evaluations/c1/story.S-9.01-1.json reads as story
    # S-9.01-1 — neither the bound run's subject nor in its stories —
    # so the run's own evaluation escaped the case 2 refusal. Read from
    # the covering match, it is story S-9.01 and the refusal stands.
    # (ORCH-800: the cover asks the writer's whole form
    # story.<id>-<n>.json; the file's name is the writer's.)
    _guard_free_matrix(project, ("holdout",))


def test_guard_bound_run_story_matrix_over_the_decision_names(project):
    # widen-team-handoff-r2-C2-1: the story scope's decision globs read
    # their star as the decision's kind — one run without a dot and
    # without a slash — so <id> binds the whole dotted story id there as
    # it does on the other covers paths. The matrix holds over the
    # decision names too, and the covering match names story.S-1.01,
    # not the truncated id a greedy star bound past the story's dot.
    #
    # widen-team-handoff-r3-C1-1: the kind run keeps the hyphen. The
    # shipped kind spec-gap — settle.py writes blocked.<story> and
    # spec-gap.<story> — is the one shipped kind whose name carries a
    # hyphen, so the matrix runs over it, and the covering read is
    # asserted for the shipped kind names; a run that denied the
    # hyphen would leave a spec-gap decision of a held story covered by
    # no scope, the cycle scope's not_new *.S-* taking the name out.
    _guard_free_matrix(project, ("decisions-json", "decisions-md",
                                 "decisions-spec-gap"))
    assert claims._guard_targets(
        "cycles/c1/decisions/review.S-1.01.json") == [
        ("story.S-1.01", "c1", "new")]
    assert claims._guard_targets(
        "cycles/c1/decisions/review.S-1.01.md") == [
        ("story.S-1.01", "c1", "new")]
    assert claims._guard_targets(
        "cycles/c1/decisions/spec-gap.S-1.01.json") == [
        ("story.S-1.01", "c1", "new")]
    assert claims._guard_targets(
        "cycles/c1/decisions/spec-gap.S-1.01.md") == [
        ("story.S-1.01", "c1", "new")]
    assert claims._guard_targets(
        "cycles/c1/decisions/blocked.S-1.01.json") == [
        ("story.S-1.01", "c1", "new")]


def test_guard_nothing_bound_decision_of_a_held_story_refused(project):
    # widen-team-handoff-r2-C1-3, the matcher's own hole: with nothing
    # bound and story.S-0.01 held by another clone, a decision of that
    # story is case 1's refusal once the name binds the whole id; a
    # decision of the cycle scope beside it answers as before.
    from tests.unit._team_repo import set_keys

    set_keys(project, "team", enabled=True)
    from vsdd.state.clone import clone_new

    try:
        clone_new(project, how="joined", label="lab", remote_head="0" * 64)
    except StoreRefused as exc:
        if exc.code != "clone_exists":
            raise
    claim_path = _foreign_story_claim(project, "S-0.01")
    factory = Path(project) / ".factory"
    try:
        for name in ("review.S-0.01.json", "review.S-0.01.md"):
            with pytest.raises(StoreRefused) as exc:
                write_via_tmp(factory / "cycles" / "c1" / "decisions" / name,
                              b"{}\n")
            assert exc.value.code == "claim_not_held", name
            assert "belongs to story.S-0.01" in str(exc.value), name
        # a decision of the cycle scope beside it is this clone's to write
        write_via_tmp(factory / "cycles" / "c1" / "decisions" / "plan.json",
                      b"{}\n")
    finally:
        claim_path.unlink()


def _team_mount(project):
    """Team use on and this clone recorded (the report-taker's mount: a
    clone record, nothing bound)."""
    from tests.unit._team_repo import set_keys
    from vsdd.state.clone import clone_new

    set_keys(project, "team", enabled=True)
    try:
        clone_new(project, how="joined", label="lab", remote_head="0" * 64)
    except StoreRefused as exc:
        if exc.code != "clone_exists":
            raise


def _laid_claim(project, cycle: str, scope: str, workflow: str,
                subject: str) -> Path:
    """A claim of ``scope`` held by another clone, laid on the disk by the
    caller (the report-taker's probes lay theirs the same way)."""
    record = {
        "schema": 1, "scope": scope, "cycle": cycle, "workflow": workflow,
        "subject": subject,
        "holder": {"name": "B", "email": "b@x.invalid",
                   "clone": "ffffffffffffffff"},
        "run": "r-2", "at": "2026-11-26T14:02:11Z", "plugin": "1.0.0",
    }
    claim_path = claims.claim_path(project, cycle, scope)
    claim_path.parent.mkdir(parents=True, exist_ok=True)
    claim_path.write_text(json.dumps(record), encoding="utf-8")
    return claim_path


def _standing_story_decision(project, name: str, story: str, body: bytes) -> Path:
    """A decision file of ``story`` that already stands, laid by the test."""
    target = Path(project) / ".factory" / "cycles" / "c1" / "decisions" / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(body)
    return target


def test_guard_standing_decision_of_a_held_story_written(project):
    # widen-team-handoff-r4 (ORCH-571) with ORCH-924: a covers_new match
    # judges a creation only, and the pass-over takes a decision's RECORD
    # alone (the state-relative path ends .json) — the cycle scope's own
    # narrowing made for the unit-held story scope. With nothing bound and
    # story.S-0.01 held by another clone, a decision record that stands is
    # written — "anyone may change them afterwards, which is how a
    # decision is opened by the holder and settled by any person" — the
    # standing packet is the holder's, refused with the base's words, and
    # one that does not stand is still the holder's to create (the r3
    # test above stays as it is).
    _team_mount(project)
    claim_path = _laid_claim(project, "c1", "story.S-0.01", "story", "S-0.01")
    try:
        for name in ("review.S-0.01.json",
                     "blocked.S-0.01.json", "spec-gap.S-0.01.json"):
            target = _standing_story_decision(project, name, "S-0.01", b"{}\n")
            write_via_tmp(target, b"changed\n")
            assert target.read_bytes() == b"changed\n", name
        standing_packet = _standing_story_decision(
            project, "review.S-0.01.md", "S-0.01", b"{}\n")
        with pytest.raises(StoreRefused) as packet_exc:
            write_via_tmp(standing_packet, b"changed\n")
        assert packet_exc.value.code == "claim_not_held"
        assert "belongs to story.S-0.01" in str(packet_exc.value)
        fresh = _standing_story_decision(project, "plan.S-0.01.json",
                                         "S-0.01", b"{}\n")
        fresh.unlink()
        with pytest.raises(StoreRefused) as exc:
            write_via_tmp(fresh, b"{}\n")
        assert exc.value.code == "claim_not_held"
        assert "belongs to story.S-0.01" in str(exc.value)
    finally:
        claim_path.unlink()


def test_guard_standing_decision_of_a_held_story_bound_run(project):
    # widen-team-handoff-r4 (ORCH-571) with ORCH-924, with the run bound: a
    # story run bound to another story changes a decision record of a held
    # story that stands, cannot create one that does not, and cannot write
    # the standing packet either.
    claims_mod = _bind_story_run(project, "S-9.01")
    claim_path = _laid_claim(project, "c1", "story.S-0.01", "story", "S-0.01")
    try:
        for name in ("review.S-0.01.json",
                     "blocked.S-0.01.json", "spec-gap.S-0.01.json"):
            target = _standing_story_decision(project, name, "S-0.01", b"{}\n")
            write_via_tmp(target, b"changed\n")
            assert target.read_bytes() == b"changed\n", name
        standing_packet = _standing_story_decision(
            project, "review.S-0.01.md", "S-0.01", b"{}\n")
        with pytest.raises(StoreRefused) as packet_exc:
            write_via_tmp(standing_packet, b"changed\n")
        assert packet_exc.value.code == "claim_not_held"
        fresh = _standing_story_decision(project, "plan.S-0.01.json",
                                         "S-0.01", b"{}\n")
        fresh.unlink()
        with pytest.raises(StoreRefused) as exc:
            write_via_tmp(fresh, b"{}\n")
        assert exc.value.code == "claim_not_held"
    finally:
        claim_path.unlink()
        claims_mod.unbind(project)


def test_product_settlement_of_a_held_storys_decision(project):
    # widen-team-handoff-r4 (ORCH-571) through the product: a decision the
    # holder opened is settled by a person on a clone that does not hold
    # the story's claim ("A decision's settlement is covered by no claim:
    # any person on any clone may settle any open decision"; T-HOLD), and
    # the record reads approved.
    from vsdd.state import decisions

    _team_mount(project)
    names = decisions._cycle_names(project)
    cycle = names[0] if names else "c1"
    decisions.decision_open(project, cycle=cycle, kind="blocked",
                            subject="S-0.01", packet="# blocked",
                            reason="environment")
    record_path = (Path(project) / ".factory" / "cycles" / cycle
                   / "decisions" / "blocked.S-0.01.json")
    assert record_path.is_file()
    claim_path = _laid_claim(project, cycle, "story.S-0.01", "story", "S-0.01")
    try:
        settled = decisions.settle_decision(
            project, "blocked.S-0.01", "retry", {}, "", "",
            person="A <a@x.invalid>", clone=claims.clone_id(project))
        assert settled["status"] == "approved"
        assert settled["choice"] == "retry"
        record = json.loads(record_path.read_text(encoding="utf-8"))
        assert record["status"] == "approved"
        assert record["choice"] == "retry"
    finally:
        claim_path.unlink()


def test_a_storys_settled_decision_is_not_opened_again_by_a_clone_without_the_claim(
        tmp_path):
    # ORCH-924, through the store's own door on a real pair of clones: the
    # story's claim is the origin's, its finding decision is settled there
    # and published; the other clone syncs it in and then calls
    # decision_open for it — the packet write is refused
    # ``claim_not_held`` (a settlement writes the record; the packet is
    # the holder's), the decision still reads approved on both clones
    # after their syncs, and the other clone's settlement of a standing
    # story decision that is still open is written: a settlement writes
    # the record, and the record alone is the pass-over's.
    from tests.unit._team_claims import CYCLE, stories, take
    from tests.unit.test_team_records_publish import _team_pair
    from vsdd.state.runs import run_open

    ns = _team_pair(tmp_path)
    story = stories(ns, 1)[0]
    # the holder's run is opened, so the claim survives the holder's full
    # sync (T-RELEASE: a claim whose run is not live, the story not begun,
    # is what a full sync removes)
    run = run_open(ns.origin, workflow="story", cycle=CYCLE, session="a1",
                   subject=story, stories=[story])
    taken = take(ns.origin, [(f"story.{story}", CYCLE)], run=run["id"],
                 workflow="story", subject=story)
    assert taken["ok"] is True, taken["error"]
    decision_open(ns.origin, cycle=CYCLE, kind="finding", subject=story,
                  packet="# waiver, by A\n")
    settled = settle_decision(ns.origin, f"finding.{story}@{CYCLE}", "waive",
                              [("key", "k1")], "the reason", "a-session")
    assert settled["status"] == "approved"
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    assert decision_read(ns.clone, f"finding.{story}@{CYCLE}")["status"] \
        == "approved"
    # The store's own door: decision_open of the settled story decision on
    # the clone that holds no claim is refused at the packet.
    with pytest.raises(StoreRefused) as exc:
        decision_open(ns.clone, cycle=CYCLE, kind="finding", subject=story,
                      packet="# waiver, opened again by B\n")
    assert exc.value.code == "claim_not_held"
    assert f"belongs to story.{story}" in str(exc.value)
    # The holder's settlement stands, on both clones, after the syncs.
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert decision_read(ns.origin, f"finding.{story}@{CYCLE}")["status"] \
        == "approved"
    assert decision_read(ns.clone, f"finding.{story}@{CYCLE}")["status"] \
        == "approved"
    # The record alone is the other clone's to settle: a standing story
    # decision that is still open is settled there, and the settlement
    # stands after the syncs.
    decision_open(ns.origin, cycle=CYCLE, kind="blocked", subject=story,
                  packet="# blocked\n", reason="environment")
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    answer = settle_decision(ns.clone, f"blocked.{story}@{CYCLE}", "retry",
                             {}, "", "b-session")
    assert answer["status"] == "approved"
    assert run_sync(ns.clone, "sync", budget=None)["ok"]
    assert run_sync(ns.origin, "sync", budget=None)["ok"]
    assert decision_read(ns.origin, f"blocked.{story}@{CYCLE}")["status"] \
        == "approved"


def test_guard_standing_kind_paths_of_a_held_story_still_refused(project):
    # widen-team-handoff-r4 (ORCH-571): the pass-over reads the story
    # scope's covers_new alone. A unit record, a red record, a demo page
    # and a holdout evaluation of the held story are covers_paths: standing
    # or not, they are the holder's.
    _team_mount(project)
    claim_path = _laid_claim(project, "c1", "story.S-0.01", "story", "S-0.01")
    standing = ("cycles/c1/units/story.S-0.01.json",
                "cycles/c1/red/S-0.01.json",
                "demo/c1/S-0.01/page.md",
                "holdout/evaluations/c1/story.S-0.01-1.json")
    factory = Path(project) / ".factory"
    try:
        for rel in standing:
            target = factory / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b"{}\n")
            with pytest.raises(StoreRefused) as exc:
                write_via_tmp(target, b"changed\n")
            assert exc.value.code == "claim_not_held", rel
    finally:
        claim_path.unlink()


def test_guard_standing_cycle_decisions_of_a_held_cycle_written(project):
    # widen-team-handoff-r4-C1-1 with ORCH-923: a covers_new match judges
    # a creation only, and the run-held pass-over takes a decision's
    # RECORD alone. The decisions of the cycle scope that stand
    # (spec.json, release.json, blocked.W-02.json) are written while
    # another clone holds the cycle's claim — "A decision's settlement is
    # covered by no claim: any person on any clone may settle any open
    # decision" — and a decision that does not stand is still the
    # holder's to create. The packet spec.md beside them is judged as on
    # the base: a settlement writes the record, and the packet is the
    # holder's to write, refused with the base's words.
    _team_mount(project)
    claim_path = _laid_claim(project, "c1", "cycle", "wave", "W-01")
    factory = Path(project) / ".factory"
    try:
        for name in ("spec.json", "release.json", "blocked.W-02.json"):
            target = factory / "cycles" / "c1" / "decisions" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b"{}\n")
            write_via_tmp(target, b"changed\n")
            assert target.read_bytes() == b"changed\n", name
        standing_packet = factory / "cycles" / "c1" / "decisions" / "spec.md"
        standing_packet.write_bytes(b"{}\n")
        with pytest.raises(StoreRefused) as exc:
            write_via_tmp(standing_packet, b"changed\n")
        assert exc.value.code == "claim_not_held"
        assert "belongs to cycle, held by ffffffffffffffff" in str(exc.value)
        fresh = factory / "cycles" / "c1" / "decisions" / "plan.json"
        with pytest.raises(StoreRefused) as exc:
            write_via_tmp(fresh, b"{}\n")
        assert exc.value.code == "claim_not_held"
        assert "belongs to cycle" in str(exc.value)
        fresh_packet = factory / "cycles" / "c1" / "decisions" / "plan.md"
        with pytest.raises(StoreRefused) as exc:
            write_via_tmp(fresh_packet, b"# plan\n")
        assert exc.value.code == "claim_not_held"
        assert "belongs to cycle" in str(exc.value)
        # A covers_paths match judges every write as before: the cycle's
        # own record stands refused while another clone holds the cycle.
        record = factory / "cycles" / "c1" / "cycle.json"
        record.write_bytes(b"{}\n")
        with pytest.raises(StoreRefused) as exc:
            write_via_tmp(record, b"changed\n")
        assert exc.value.code == "claim_not_held"
        assert "belongs to cycle" in str(exc.value)
    finally:
        claim_path.unlink()


def test_guard_standing_cycle_record_under_an_unreadable_open_claim(project):
    # widen-team-handoff-r4-C2-1: the pass-over reads the unit- and
    # run-held scopes alone — the act-held open scopes keep judging a
    # standing file, an unreadable claim among it. An unreadable claim of
    # an open scope refuses a change of a standing cycles/c1/cycle.json
    # ("a guard that cannot read a claim refuses"; no sentence of the
    # claims table names a cycle record's change) and a new cycle record
    # with it; an unreadable cycle claim's standing decision record is
    # the settled cell the pass-over writes, its packet refused as on the
    # base (ORCH-923).
    _team_mount(project)
    factory = Path(project) / ".factory"
    standing = factory / "cycles" / "c1" / "cycle.json"
    standing.parent.mkdir(parents=True, exist_ok=True)
    standing.write_bytes(b"{}\n")
    fresh = factory / "cycles" / "c2" / "cycle.json"
    try:
        for scope in ("open", "open.hotfix"):
            # The open scopes' claim file names the standing cycle: the
            # guard reads it for a cycle record of any cycle's folder.
            claim_path = claims.claim_path(project, "c1", scope)
            claim_path.parent.mkdir(parents=True, exist_ok=True)
            claim_path.write_text("{not json", encoding="utf-8")
            try:
                with pytest.raises(StoreRefused) as exc:
                    write_via_tmp(standing, b"changed\n")
                assert exc.value.code == "claim_not_held"
                assert "belongs to " + scope in str(exc.value)
                assert "an unreadable claim" in str(exc.value)
                with pytest.raises(StoreRefused) as exc:
                    write_via_tmp(fresh, b"{}\n")
                assert exc.value.code == "claim_not_held"
                assert "an unreadable claim" in str(exc.value)
            finally:
                claim_path.unlink()
        # An unreadable cycle claim keeps a fresh decision refused and
        # lets the standing decision record be written: the cell the
        # pass-over moves, the table's "covered by no claim". The packet
        # spec.md beside it is judged as on the base, refused at an
        # unreadable claim (ORCH-923).
        claim_path = claims.claim_path(project, "c1", "cycle")
        claim_path.parent.mkdir(parents=True, exist_ok=True)
        claim_path.write_text("{not json", encoding="utf-8")
        decision = factory / "cycles" / "c1" / "decisions" / "spec.json"
        decision.parent.mkdir(parents=True, exist_ok=True)
        decision.write_bytes(b"{}\n")
        write_via_tmp(decision, b"settled\n")
        assert decision.read_bytes() == b"settled\n"
        packet = factory / "cycles" / "c1" / "decisions" / "spec.md"
        packet.write_bytes(b"# spec\n")
        with pytest.raises(StoreRefused) as exc:
            write_via_tmp(packet, b"settled\n")
        assert exc.value.code == "claim_not_held"
        assert "an unreadable claim" in str(exc.value)
        with pytest.raises(StoreRefused) as exc:
            write_via_tmp(factory / "cycles" / "c1" / "decisions" / "plan.json",
                          b"{}\n")
        assert exc.value.code == "claim_not_held"
        assert "an unreadable claim" in str(exc.value)
    finally:
        for path in (standing, fresh):
            Path(path).unlink(missing_ok=True)


def test_guard_standing_cycle_decision_bound_run_no_claim_written(project):
    # co-final-product-61-C1-1, D4's case 2 with no claim standing and a
    # team-era spec run bound: a decision record of the cycle that stands
    # (spec.json, blocked.W-02.json) is written — the pass-over's cell,
    # refused 'held by no clone' on the tree's base — and a decision that
    # does not stand, record or packet, is still refused 'held by no
    # clone': the standing packet spec.md too, judged as on the base
    # (ORCH-923).
    from vsdd.state.runs import run_open

    _team_mount(project)
    run = run_open(project, workflow="spec", cycle="c1", session="s1")
    claims.bind(project, run["id"])
    factory = Path(project) / ".factory"
    try:
        for name in ("spec.json", "blocked.W-02.json"):
            target = factory / "cycles" / "c1" / "decisions" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b"{}\n")
            write_via_tmp(target, b"changed\n")
            assert target.read_bytes() == b"changed\n", name
        standing_packet = factory / "cycles" / "c1" / "decisions" / "spec.md"
        standing_packet.write_bytes(b"{}\n")
        with pytest.raises(StoreRefused) as exc:
            write_via_tmp(standing_packet, b"changed\n")
        assert exc.value.code == "claim_not_held"
        assert "held by no clone" in str(exc.value)
        fresh = factory / "cycles" / "c1" / "decisions" / "release.json"
        with pytest.raises(StoreRefused) as exc:
            write_via_tmp(fresh, b"{}\n")
        assert exc.value.code == "claim_not_held"
        assert "held by no clone" in str(exc.value)
    finally:
        claims.unbind(project)


def test_guard_numberless_evaluation_name_is_the_cycles(project):
    # ORCH-800: a numberless evaluation name (story.S-1.01.json — no
    # writer makes it) is judged under the cycle's claim, not under a
    # story S's: while another clone holds the cycle its write is case
    # 1's refusal, with the cycle free it is this clone's to write.
    _team_mount(project)
    claim_path = _laid_claim(project, "c1", "cycle", "wave", "W-01")
    factory = Path(project) / ".factory"
    target = factory / "holdout" / "evaluations" / "c1" / "story.S-1.01.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        with pytest.raises(StoreRefused) as exc:
            write_via_tmp(target, b"{}\n")
        assert exc.value.code == "claim_not_held"
        assert "belongs to cycle" in str(exc.value)
        claim_path.unlink()
        write_via_tmp(target, b"{}\n")
        assert target.read_bytes() == b"{}\n"
    finally:
        claim_path.unlink(missing_ok=True)
        target.unlink(missing_ok=True)


def test_guard_letter_suffix_evaluation_name_is_the_cycles(project):
    # ORCH-800's letter-suffix cells (the rider of the close-out's last
    # pass, the fourth gap): a name whose base reading was a real story
    # (story.S-1.01-a.json) is judged under the cycle's claim alone. With
    # another clone's claim laid for the story and the cycle free the
    # write passes; with another clone's claim laid for the cycle it is
    # refused claim_not_held with the cycle's words, whoever holds the
    # story.
    _team_mount(project)
    factory = Path(project) / ".factory"
    target = factory / "holdout" / "evaluations" / "c1" / "story.S-1.01-a.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    story_claim = _laid_claim(project, "c1", "story.S-1.01", "story", "S-1.01")
    try:
        write_via_tmp(target, b"{}\n")
        assert target.read_bytes() == b"{}\n"
        cycle_claim = _laid_claim(project, "c1", "cycle", "wave", "W-01")
        try:
            with pytest.raises(StoreRefused) as exc:
                write_via_tmp(target, b"changed\n")
            assert exc.value.code == "claim_not_held"
            assert "belongs to cycle" in str(exc.value)
            story_claim.unlink()  # and with the story's claim gone as well
            with pytest.raises(StoreRefused) as exc:
                write_via_tmp(target, b"changed\n")
            assert exc.value.code == "claim_not_held"
            assert "belongs to cycle" in str(exc.value)
        finally:
            cycle_claim.unlink(missing_ok=True)
    finally:
        story_claim.unlink(missing_ok=True)
        target.unlink(missing_ok=True)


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
