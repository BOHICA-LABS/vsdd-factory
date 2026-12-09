"""ORCH-1472, round co-final-product-284: a hub's baseline is its members'.

On the base (73f77970, measured 2026-12-08 through the real commands of
this file's first test on a hub built as the brown-field proof's recipe
builds it, two members, each a repository of its own), a hub whose every
member was baselined and whose standing ``spec`` decision was approved
answered ``baseline_of`` ``""``, the walk and ``vsdd status`` answered
``ingest`` again after ``multi`` (``Next: /vsdd-factory:ingest``), and
``vsdd survey feature`` refused the proof's own request with
``baseline_exists: no baseline exists (a release, an ingest, or an
import)`` — ``state/surveys/feature.py::baseline_of`` read the hub-level
standing closure, which holds no baseline record at a hub; the members
hold theirs as ``ingest.<repo>``.

The cure asks the members: at a hub a baseline exists where every member
holds one — the member's standing ``ingest`` closure closed with its
record, or its ``import`` closure the same way — and the standing ``spec``
decision is approved. The hub-level record is never read.

The members are baselined here by the test's own hand — the record written
and the member's standing ingest closure closed — a stand-in for
ORCH-1442's cure (round co-final-product-278: the hub-level ingest's close
closes its members) and for nothing else.
"""

from __future__ import annotations

import json
from pathlib import Path

HEAD = "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0"

SUBSYSTEM = """\
---
id: {sid}
title: The {member} subsystem
status: active
depends_on: ""
repo: {member}
---

The {member} member's subsystem, active at the hub.
"""


def _baseline_member(hub: Path, name: str, head: str) -> None:
    """One member's baseline, written by this test's hand — the stand-in
    for ORCH-1442's cure and for nothing else (the docstring at the head of
    this file)."""
    from vsdd.gates.baseline import create as bl_create
    from vsdd.state.cycles import STANDING, closure_update

    bl_create(hub, "ingest", head=head, repo=name)
    closure_update(hub, STANDING, "ingest", name,
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-12-07T23:00:00Z"}))


def _hub_world(tmp_path: Path, *, baselined: tuple[str, ...],
               spec_approved: bool = True,
               closed_without_record: tuple[str, ...] = ()) -> Path:
    """The hub after ``multi`` has done its stages: the hub's own ingest
    unit closed (no baseline summary in it — a hub never holds one), the
    members' baselines standing, the members owned by active subsystems so
    no stage of the DUE table is due, and the standing ``spec`` decision
    approved. ``spec_approved=False`` leaves the standing ``spec`` decision
    unapproved; ``closed_without_record`` closes the named members'
    standing ``ingest`` closure and writes no ``ingest.<name>`` record for
    them."""
    from tests.unit.hub_project import make_hub
    from tests.unit.state_fixtures import spec_file
    from vsdd.state import hub as SH
    from vsdd.state.cycles import STANDING, closure_update

    hub = make_hub(tmp_path)
    from tests.unit import survey_plan_project as spp

    code, out, err = spp.vsdd(hub, "config", "set", "branches.integration",
                              "main", key="", tmp=tmp_path)
    assert code == 0, (out, err)
    heads = SH.hub_heads(hub)
    for name in baselined:
        _baseline_member(hub, name, heads[name])
    for name in closed_without_record:
        closure_update(hub, STANDING, "ingest", name,
                       lambda record: record.update({"state": "closed",
                                                     "closed": "2026-12-07T23:00:00Z"}))
    closure_update(hub, STANDING, "ingest", "",
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-12-07T23:00:00Z"}))
    for sid, member in (("SS-01", "api"), ("SS-02", "web")):
        spec_file(hub, f".factory/specs/architecture/{sid}.md",
                  SUBSYSTEM.format(sid=sid, member=member))
    if spec_approved:
        spp.approve_spec(hub, standing=True)
    assert SH.hub_heads(hub)  # the members' integration heads are readable
    return hub


def _survey_feature(hub: Path, tmp_path: Path) -> tuple[int, dict]:
    """The real ``vsdd survey feature`` over the proof's own request."""
    from tests.unit import survey_plan_project as spp

    uri = spp.encode("Add the median to the summary")
    code, out, _err = spp.vsdd(hub, "survey", "feature", "--request-uri", uri,
                               "--intent", "feature", "--json",
                               key=spp.caller_key(hub), tmp=tmp_path)
    return code, json.loads(out)


def test_play_f_route_and_feature_survey_move(tmp_path):
    """(M4) The world after ``multi`` — the hub's own ingest unit closed,
    both members baselined by this test's hand, no stage of the DUE table
    due, the standing ``spec`` decision approved — through the real
    commands: the route answers what a single project's walk answers with a
    baseline standing, ``vsdd status`` names no ``ingest``, and the real
    ``vsdd survey feature`` passes the ``baseline_exists`` precondition it
    refused on the base."""
    hub = _hub_world(tmp_path, baselined=("api", "web"))
    from vsdd.state.route import next_step
    from vsdd.state.surveys.feature import baseline_of

    assert baseline_of(hub) == "ingest"
    answer = next_step(hub)
    assert answer["kind"] == "done" and answer["command"] == "", answer
    assert answer["command"] != "ingest"

    from tests.unit import survey_plan_project as spp

    code, out, _err = spp.vsdd(hub, "status", key="", tmp=tmp_path)
    assert code == 0, (out,)
    assert "Next: /vsdd-factory:ingest" not in out

    code, data = _survey_feature(hub, tmp_path)
    assert code == 0, data
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["baseline_exists"]["met"] is True, data
    from vsdd.state.cycles import cycle_read

    cycle = cycle_read(hub, data["cycle"]) or {}
    assert cycle.get("baseline", "") == "ingest", cycle


def test_a_member_without_its_baseline_still_refuses(tmp_path):
    """(M5, the forbidden direction) With one member lacking its baseline
    the answer is no: the walk answers ``ingest`` as the base does, and the
    real ``vsdd survey feature`` refuses ``baseline_exists`` — the feature
    is not admitted at a hub where one member has no baseline."""
    hub = _hub_world(tmp_path, baselined=("api",))
    from vsdd.state.route import next_step
    from vsdd.state.surveys.feature import baseline_of

    assert baseline_of(hub) == ""
    answer = next_step(hub)
    assert answer["kind"] == "workflow" and answer["command"] == "ingest", answer
    code, data = _survey_feature(hub, tmp_path)
    assert code == 1, data
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["baseline_exists"]["met"] is False, data
    assert "no baseline exists" in rows["baseline_exists"]["detail"]


def test_members_without_baseline_names_the_members(tmp_path):
    """(M2) The one reader's function that names the members that lack
    their baseline, in the entries' file order; empty at a single project
    and where every member holds one."""
    hub = _hub_world(tmp_path, baselined=("api",))
    from vsdd.state.surveys.feature import members_without_baseline

    assert members_without_baseline(hub) == ("web",)

    other = tmp_path / "both"
    other.mkdir()
    hub_both = _hub_world(other, baselined=("api", "web"))
    assert members_without_baseline(hub_both) == ()

    single = tmp_path / "single"
    single.mkdir()
    from tests.unit._repo import make_project
    from vsdd.gates.baseline import create as bl_create
    from vsdd.state.cycles import STANDING, closure_update
    from vsdd.state.surveys.feature import baseline_of

    project = make_project(single)
    from tests.unit import survey_plan_project as spp
    from tests.unit.state_fixtures import spec_file

    spec_file(project, ".factory/specs/architecture/SS-01.md",
              SUBSYSTEM.format(sid="SS-01", member="api"))
    spp.approve_spec(project, standing=True)
    bl_create(project, "ingest", head=HEAD)
    closure_update(project, STANDING, "ingest", "",
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-12-07T23:00:00Z"}))
    assert baseline_of(project) == "ingest"
    assert members_without_baseline(project) == ()


def test_a_single_projects_cells_stand(tmp_path):
    """(M5) No cell of a single project moves: the standing ingest is the
    baseline of record, answered from the hub-level closure the single
    project does hold, and the route answers done."""
    single = tmp_path / "single"
    single.mkdir()
    from tests.unit._repo import make_project
    from tests.unit import survey_plan_project as spp
    from tests.unit.state_fixtures import spec_file
    from vsdd.gates.baseline import create as bl_create
    from vsdd.state.cycles import STANDING, closure_update
    from vsdd.state.route import next_step
    from vsdd.state.surveys.feature import baseline_of

    project = make_project(single)
    spec_file(project, ".factory/specs/architecture/SS-01.md",
              SUBSYSTEM.format(sid="SS-01", member="api"))
    spp.approve_spec(project, standing=True)
    bl_create(project, "ingest", head=HEAD)
    closure_update(project, STANDING, "ingest", "",
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-12-07T23:00:00Z"}))
    assert baseline_of(project) == "ingest"
    answer = next_step(project)
    # the single project's route row is what the base answers here: no
    # ingest, and the answer is one the walk always gives (test_r_single's
    # looseness — a brief of the project may hold the middle rows)
    assert answer["command"] != "ingest", answer
    assert answer["kind"] in ("done", "human", "workflow"), answer


def test_unapproved_standing_spec_stands_between(tmp_path):
    """(C1-1, the spec guard) With every member baselined and the standing
    ``spec`` decision not approved the answer is still no: ``baseline_of``
    answers ``""`` and the real ``vsdd survey feature`` refuses
    ``baseline_exists``. The guard in ``_members_standing`` holds the
    decision before the members are asked; ``members_without_baseline``
    reads no decision, it stays empty here."""
    hub = _hub_world(tmp_path, baselined=("api", "web"), spec_approved=False)
    from vsdd.state.surveys.feature import baseline_of, members_without_baseline

    assert baseline_of(hub) == ""
    assert members_without_baseline(hub) == ()
    code, data = _survey_feature(hub, tmp_path)
    assert code == 1, data
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["baseline_exists"]["met"] is False, data


def test_a_closure_without_its_record_does_not_hold(tmp_path):
    """(C1-1, the record guard) A member whose standing ingest closure is
    closed without its ``ingest.<name>`` record holds no baseline: with
    ``api`` baselined and ``web``'s closure closed recordless,
    ``baseline_of`` answers ``""``, ``members_without_baseline`` names
    ``web``, and the real ``vsdd survey feature`` refuses — the forbidden
    direction of (M5), the record's own reader deciding, not the closure's
    state alone."""
    hub = _hub_world(tmp_path, baselined=("api",),
                     closed_without_record=("web",))
    from vsdd.state.surveys.feature import baseline_of, members_without_baseline

    assert baseline_of(hub) == ""
    assert members_without_baseline(hub) == ("web",)
    code, data = _survey_feature(hub, tmp_path)
    assert code == 1, data
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["baseline_exists"]["met"] is False, data


def test_an_import_baseline_holds_for_a_member(tmp_path):
    """(C1-1, the import alternative) What a single project's rule accepts
    in the ingest's place is asked of a member too: with ``api`` baselined
    by the ingest and ``web`` by an ``import`` record with its closure
    closed the hub answers ``baseline_of`` ``"ingest"`` with every member
    holding, and the real ``vsdd survey feature`` passes the
    ``baseline_exists`` precondition."""
    hub = _hub_world(tmp_path, baselined=("api",))
    from vsdd.gates.baseline import create as bl_create
    from vsdd.state import hub as SH
    from vsdd.state.cycles import STANDING, closure_update
    from vsdd.state.surveys.feature import baseline_of, members_without_baseline

    heads = SH.hub_heads(hub)
    bl_create(hub, "import", head=heads["web"], repo="web")
    closure_update(hub, STANDING, "import", "web",
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-12-07T23:00:00Z"}))
    assert baseline_of(hub) == "ingest"
    assert members_without_baseline(hub) == ()
    code, data = _survey_feature(hub, tmp_path)
    assert code == 0, data
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["baseline_exists"]["met"] is True, data


_CELLS = [(name, closure, record)
          for name in ("import", "ingest")
          for closure in ("absent", "open", "closed")
          for record in (False, True)]


def _stand(root, name: str, subject: str, closure: str, record: bool, head: str) -> None:
    """One cell of the standing rule at ``subject``: the baseline record
    written or not by the store's own writer, then the standing closure
    left as it is, opened or closed. The writer makes the closure ``open``
    where none stands, so the cell ``absent`` with a record is the twin of
    ``open`` with one: ten stores in twelve cells."""
    from vsdd.gates.baseline import create as bl_create
    from vsdd.state.cycles import STANDING, closure_update

    if record:
        if subject:
            bl_create(root, name, head=head, repo=subject)
        else:
            bl_create(root, name, head=head)
    if closure == "closed":
        closure_update(root, STANDING, name, subject,
                       lambda entry: entry.update({"state": "closed",
                                                   "closed": "2026-12-07T23:00:00Z"}))
    elif closure == "open":
        closure_update(root, STANDING, name, subject,
                       lambda entry: entry.update({"state": "open"}))


import pytest  # noqa: E402 - the one parametrized test of this file stands at its end


@pytest.mark.parametrize("member,beside", (("web", "api"), ("api", "web")))
@pytest.mark.parametrize("name,closure,record", _CELLS)
def test_a_member_stands_where_a_single_project_stands(tmp_path, member, beside, name,
                                                       closure, record):
    """(C2-1) One differential test in the place of more chosen cases: for
    every cell of the standing rule (``import`` or ``ingest``; the standing
    closure absent, open or closed; its record absent or present) a hub's
    member, beside the other member baselined, holds its baseline exactly
    where a single project in the same cell holds one, and
    ``members_without_baseline`` names it, and it alone, exactly where it
    does not. The cell stands at ``web`` beside ``api`` and at ``api``
    beside ``web``: the member that lacks its baseline is the second in
    the file's order and the first (the reviewer's second look).
    The single project holds one in two cells alone, the closure closed
    with its record: so a member whose record stands while its closure is
    not closed holds none ((M5), the forbidden direction; that the real
    ``vsdd survey feature`` refuses where the reader answers none is held
    by the tests around this one, which ask the survey itself)."""
    from tests.unit._repo import make_project
    from tests.unit import survey_plan_project as spp
    from tests.unit.state_fixtures import spec_file
    from vsdd.state import hub as SH
    from vsdd.state.surveys.feature import baseline_of, members_without_baseline

    single = tmp_path / "single"
    single.mkdir()
    project = make_project(single)
    spec_file(project, ".factory/specs/architecture/SS-01.md",
              SUBSYSTEM.format(sid="SS-01", member="api"))
    spp.approve_spec(project, standing=True)
    _stand(project, name, "", closure, record, HEAD)
    holds = closure == "closed" and record
    assert bool(baseline_of(project)) is holds, (name, closure, record)

    hub = _hub_world(tmp_path / "at-a-hub", baselined=(beside,))
    _stand(hub, name, member, closure, record, SH.hub_heads(hub)[member])
    assert bool(baseline_of(hub)) is holds, (member, name, closure, record)
    assert members_without_baseline(hub) == (() if holds else (member,)), (
        member, name, closure, record)


def _hub_of(tmp_path: Path, members: tuple, *, baselined: tuple[str, ...] = (),
            hub_level_record: bool = False) -> Path:
    """A hub of the given members (``(name, folder)`` pairs) after
    ``multi``, built as :func:`_hub_world` builds the hub of two: the named
    members baselined by this test's hand, the hub's own ingest unit
    closed, a subsystem active for each member and the standing ``spec``
    decision approved. ``hub_level_record`` writes a baseline record at the
    hub's own subject too, the store a single project that was ingested and
    then laid out as a hub holds."""
    from tests.unit.hub_project import make_hub
    from tests.unit import survey_plan_project as spp
    from tests.unit.state_fixtures import spec_file
    from vsdd.gates.baseline import create as bl_create
    from vsdd.state import hub as SH
    from vsdd.state.cycles import STANDING, closure_update

    hub = make_hub(tmp_path, members=members)
    code, out, err = spp.vsdd(hub, "config", "set", "branches.integration",
                              "main", key="", tmp=tmp_path)
    assert code == 0, (out, err)
    heads = SH.hub_heads(hub)
    for name in baselined:
        _baseline_member(hub, name, heads[name])
    if hub_level_record:
        bl_create(hub, "ingest", head=HEAD)
    closure_update(hub, STANDING, "ingest", "",
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-12-07T23:00:00Z"}))
    for number, (name, _folder) in enumerate(members, 1):
        spec_file(hub, f".factory/specs/architecture/SS-{number:02d}.md",
                  SUBSYSTEM.format(sid=f"SS-{number:02d}", member=name))
    spp.approve_spec(hub, standing=True)
    return hub


def _baseline_row(data: dict) -> dict:
    return {row["name"]: row for row in data["preconditions"]}["baseline_exists"]


def test_a_hub_of_one_member_asks_its_member(tmp_path):
    """(the reviewer's first gap) A hub of ONE member is a hub: its member
    is asked, through the real ``vsdd survey feature``. The member without
    its baseline, beside a baseline record at the hub's own subject with
    that closure closed, is refused; the member baselined, with no such
    record, is admitted. A reader that took a hub of one member for a
    single project would answer both the other way."""
    from vsdd.state.surveys.feature import baseline_of, members_without_baseline

    lone = (("api", "repos/api"),)
    without = _hub_of(tmp_path / "without", lone, hub_level_record=True)
    assert baseline_of(without) == ""
    assert members_without_baseline(without) == ("api",)
    code, data = _survey_feature(without, tmp_path / "without")
    assert code == 1, data
    assert _baseline_row(data)["met"] is False, data

    held = _hub_of(tmp_path / "held", lone, baselined=("api",))
    assert baseline_of(held) == "ingest"
    assert members_without_baseline(held) == ()
    code, data = _survey_feature(held, tmp_path / "held")
    assert code == 0, data
    assert _baseline_row(data)["met"] is True, data


@pytest.mark.parametrize("damage", ("record", "closure"))
def test_a_member_that_does_not_load_holds_no_baseline(tmp_path, damage):
    """(the reviewer's second gap) A member whose baseline record, or whose
    standing closure, does not load is never taken as baselined: with both
    members baselined and ``web``'s record damaged (its summary's parts
    misshaped) or its closure's file made unreadable as a record, the real
    ``vsdd survey feature`` exits 1 and ``baseline_exists`` is unmet with
    the sentence a single project gives its own damaged record, `the
    baseline cannot be judged`."""
    from vsdd.state.cycles import STANDING, closure_update

    hub = _hub_world(tmp_path, baselined=("api", "web"))
    if damage == "record":
        closure_update(hub, STANDING, "ingest", "web",
                       lambda record: record["baseline"].update({"parts": "damaged"}))
    else:
        files = sorted((hub / ".factory" / "cycles" / "_standing" / "units").glob("ingest.web*.json"))
        assert len(files) == 1, files
        files[0].write_text("{ not a record\n", encoding="utf-8")
    code, data = _survey_feature(hub, tmp_path)
    assert code == 1, data
    row = _baseline_row(data)
    assert row["met"] is False, data
    assert "the baseline cannot be judged" in row["detail"], row


def test_a_member_is_asked_by_its_name_not_by_its_folder(tmp_path):
    """(the reviewer's rider) A member is read at its NAME: ``web`` stands
    in a folder whose last part is another member's name (``other/api``)
    and holds no baseline, ``api`` is baselined: the hub holds none,
    ``members_without_baseline`` names ``web``, and the real ``vsdd survey
    feature`` refuses. A reader that asked a member by its folder would
    read ``api``'s record twice and admit the feature."""
    from vsdd.state.surveys.feature import baseline_of, members_without_baseline

    hub = _hub_of(tmp_path, (("api", "repos/api"), ("web", "other/api")),
                  baselined=("api",))
    assert baseline_of(hub) == ""
    assert members_without_baseline(hub) == ("web",)
    code, data = _survey_feature(hub, tmp_path)
    assert code == 1, data
    assert _baseline_row(data)["met"] is False, data


_POOL = (("api", "repos/api"), ("x-web", "repos/web é"), ("docs", "repos/documents"),
         ("docs-site", "repos/docs-site"), ("9-ops", "repos/9-ops"))
_PLACES = [(count, place) for count in (1, 2, 3, 4, 5) for place in range(count)] + [(5, None)]


@pytest.mark.parametrize("count,place", _PLACES)
def test_every_member_is_asked_wherever_it_stands(tmp_path, count, place):
    """(the reviewer's second and last looks) No member is left out of the
    walk: at a hub of one to five members, with the one member that holds
    no baseline standing in each place of the file's order and every other
    member baselined, the hub holds none: ``baseline_of`` answers ``""``,
    ``members_without_baseline`` names that member alone, and the real
    ``vsdd survey feature`` refuses. The five names reach a fourth and a
    fifth place, a name over four letters, a hyphen, a four-letter
    beginning shared with ``docs``, a digit first and a letter past ``w``.
    With all five baselined (``place`` none) the feature is admitted: the
    walk of five is not empty."""
    from vsdd.state.surveys.feature import baseline_of, members_without_baseline

    members = _POOL[:count]
    lacking = () if place is None else (members[place][0],)
    hub = _hub_of(tmp_path, members,
                  baselined=tuple(name for name, _folder in members if name not in lacking))
    assert baseline_of(hub) == ("" if lacking else "ingest"), (count, place)
    assert members_without_baseline(hub) == lacking, (count, place)
    code, data = _survey_feature(hub, tmp_path)
    assert code == (1 if lacking else 0), data
    assert _baseline_row(data)["met"] is (not lacking), data


@pytest.mark.parametrize("lacking", ("api", "apix"))
def test_a_member_whose_name_begins_anothers_is_asked_by_itself(tmp_path, lacking):
    """Two members whose names fold into one under a prefix (``api`` and
    ``apix``) are two members: whichever of them holds no baseline, beside
    the other baselined, the hub holds none, that member alone is named,
    and the real ``vsdd survey feature`` refuses."""
    from vsdd.state.surveys.feature import baseline_of, members_without_baseline

    members = (("api", "repos/api"), ("apix", "repos/apix"))
    hub = _hub_of(tmp_path, members,
                  baselined=tuple(name for name, _folder in members if name != lacking))
    assert baseline_of(hub) == ""
    assert members_without_baseline(hub) == (lacking,)
    code, data = _survey_feature(hub, tmp_path)
    assert code == 1, data
    assert _baseline_row(data)["met"] is False, data


def test_the_members_that_lack_one_are_named_in_the_files_order(tmp_path):
    """``members_without_baseline`` names the members in the order of the
    hub's file, which here is neither the names' order nor its reverse."""
    from vsdd.state.surveys.feature import baseline_of, members_without_baseline

    hub = _hub_of(tmp_path, (("web", "repos/web"), ("api", "repos/api"),
                             ("docs", "repos/documents")))
    assert baseline_of(hub) == ""
    assert members_without_baseline(hub) == ("web", "api", "docs")


_RESPECTS = ("subsystem", "story", "open-cycle-story", "record", "earlier-closure",
             "commits", "manifest", "head", "present", "started")
_STORY = """\
---
id: {sid}
title: A story of the member {member}
status: draft
cycle: {cycle}
kind: fix
priority: P1
criticality: medium
contracts: []
demo: false
repo: {member}
---

## Acceptance criteria

### AC-1

The member's story holds.
"""


def _commit_in(directory: Path, name: str, text: str) -> None:
    """One more commit in a member's repository, pushed to its seed."""
    import subprocess

    (directory / name).write_text(text, encoding="utf-8")
    for arguments in (("add", "-A"), ("commit", "-qm", f"add {name}"),
                      ("push", "-q", "origin", "HEAD:main")):
        subprocess.run(["git", "-c", "user.email=factory@example.test", "-c",
                        "user.name=Factory Test", *arguments],
                       cwd=directory, check=True, capture_output=True, text=True)


def _hub_apart(tmp_path: Path, odd: str, respect: str) -> Path:
    """The hub of the five members of ``_POOL`` in which ``odd`` holds no
    baseline AND is the one member apart in ``respect``; every other member
    holds its baseline and has the respect. Built as :func:`_hub_of` builds
    a hub, by the project's maker and the stores' own writers."""
    import shutil
    import subprocess

    from tests.unit.hub_project import make_hub
    from tests.unit import survey_plan_project as spp
    from tests.unit.state_fixtures import spec_file
    from vsdd.state import hub as SH
    from vsdd.state.cycles import STANDING, closure_update

    def close(record):
        record.update({"state": "closed", "closed": "2026-12-07T23:00:00Z"})

    hub = make_hub(tmp_path, members=_POOL)
    code, out, err = spp.vsdd(hub, "config", "set", "branches.integration",
                              "main", key="", tmp=tmp_path)
    assert code == 0, (out, err)
    folders = dict(_POOL)
    others = [name for name, _folder in _POOL if name != odd]
    for name in others:
        if respect == "commits":  # a commit beyond the member's first
            _commit_in(hub / folders[name], "later.py", "LATER = 1\n")
        if respect == "manifest":  # a manifest `vsdd repos scan` reads
            _commit_in(hub / folders[name], "pyproject.toml",
                       f'[project]\nname = "{name}"\nversion = "0.0.0"\n')
    heads = SH.hub_heads(hub)
    for name in others:
        _baseline_member(hub, name, heads[name])
    closure_update(hub, STANDING, "ingest", "", close)
    for number, (name, _folder) in enumerate(_POOL, 1):
        if respect == "subsystem" and name == odd:
            continue  # the odd member owns no subsystem of the specification
        spec_file(hub, f".factory/specs/architecture/SS-{number:02d}.md",
                  SUBSYSTEM.format(sid=f"SS-{number:02d}", member=name))
    if respect in ("story", "open-cycle-story"):
        cycle = "c-0"  # the stories of a plan whose cycle is not open
        if respect == "open-cycle-story":
            from tests.e2e.fixtures.load import make_ready

            cycle = "c-1"
            make_ready(hub, cycle=cycle, title="Hub cycle", session="hub-session", flush=False,
                       waves={"w1": [f"S-1.0{k}" for k in range(1, len(others) + 1)]})
        for k, name in enumerate(others, 1):
            path = hub / ".factory" / "stories" / "E-1" / f"S-1.0{k}.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(_STORY.format(sid=f"S-1.0{k}", member=name, cycle=cycle),
                            encoding="utf-8")
        from vsdd.state.commits import flush

        assert flush(hub, "the members' stories")["state"] in ("committed", "clean")
    if respect == "earlier-closure":  # a closed ingest closure of an earlier cycle
        for name in others:
            closure_update(hub, "c-0", "ingest", name, close)
    spp.approve_spec(hub, standing=True)
    if respect == "head":  # the odd member's integration head cannot be read
        subprocess.run(["git", "branch", "-m", "main", "elsewhere"], cwd=hub / folders[odd],
                       check=True, capture_output=True, text=True)
    if respect == "present":  # the odd member's folder is not on the disk
        shutil.rmtree(hub / folders[odd])
    return hub


@pytest.mark.parametrize("place", range(5))
@pytest.mark.parametrize("respect", _RESPECTS)
def test_the_member_without_its_baseline_is_the_odd_one_out(tmp_path, monkeypatch, respect,
                                                            place):
    """(the reviewer's look at the fourth form) The hub's members are the
    configuration's ``[[repo]]`` entries and nothing else: in a hub of five
    the one member that holds no baseline is also the one member apart in
    each respect by which a reader could pick or drop members, at each of
    the five places, and the hub holds none: ``baseline_of`` answers
    ``""``, ``members_without_baseline`` names that member alone, and the
    real ``vsdd survey feature`` exits 1 and admits nothing. The respects:
    the odd member owns no subsystem of the specification; no story names
    it (of a plan whose cycle is not open; of the open cycle); it holds no
    record of its own in the store; no earlier cycle holds a closed ingest
    closure of it; it has no commit beyond its first; it holds no manifest
    the scan reads; its integration head cannot be read; its folder is not
    on the disk; it is not the member the command is typed in. Where the
    survey reaches its preconditions ``baseline_exists`` is unmet; with a
    cycle open the survey queues the request, and with the member's folder
    gone it stops at the member, both before it asks the baseline: there
    the reader's two answers hold the case. ``--repo`` is refused by this
    survey at a hub, so `started` is the folder the command is typed in,
    and the test's process stands in that folder while it asks."""
    from tests.unit import survey_plan_project as spp
    from tests.unit.story_ready import run_vsdd
    from vsdd.state.surveys.feature import baseline_of, members_without_baseline

    odd = _POOL[place][0]
    hub = _hub_apart(tmp_path, odd, respect)
    where = hub
    if respect == "started":  # typed inside the folder of a member that holds its baseline
        where = hub / next(folder for name, folder in _POOL if name != odd)
        monkeypatch.chdir(where)
    assert baseline_of(hub) == "", (respect, odd)
    assert members_without_baseline(hub) == (odd,), (respect, odd)
    code, out, _err = run_vsdd(where, "survey", "feature", "--request-uri",
                               spp.encode("Add the median to the summary"),
                               "--intent", "feature", "--json",
                               environ={"HOME": str(tmp_path), "VSDD_CALLER": spp.caller_key(hub)})
    data = json.loads(out)
    assert code == 1 and not data.get("cycle"), (respect, odd, data)
    rows = {row["name"]: row for row in data.get("preconditions", [])}
    if respect in ("open-cycle-story", "present"):
        assert "baseline_exists" not in rows or rows["baseline_exists"]["met"] is False, data
    else:
        assert rows["baseline_exists"]["met"] is False, (respect, odd, data)


# ---------------------------------------------------------------------------
# The second pass (co-final-product-284-r2, the ruling of 2026-12-08): the
# class the entry names is held by two properties and not by a list of
# chosen cases. (R2): every member the hub's own manifest names is asked,
# once, and no other — a filter laid between the hub's lister and the ask is
# red whatever it filters by. (R3): what the judgement of one member may
# read is said and pinned — a judgement keyed to anything of a member but
# its records must read what the pin refuses. The product's lines stand:
# every line of this file's additions is read against the mark a2536a36.
# WHAT IS NOT HELD (co-final-product-284-C2-1, left open at the pass's end
# for a round of its own): a lister that itself drops a member by what the
# manifest holds, where it reads the manifest past the manifest pin (through
# another loader than the wrapped ``vsdd.config.load``, or by a read of an
# entry that is none of the seven recorded ones: ``len``, ``repr``, a
# comparison, an unbound ``dict`` method), leaves this file green.
# ---------------------------------------------------------------------------

#: The five functions of the reader that read while one ask stands
#: (feature.py on the mark): the reads of an ask happen under one of them
#: and under no other.
_READERS_OF_THE_ASK = frozenset((
    "_closed_newest", "_hub_member_names", "_standing_spec_approved",
    "_member_holds", "_baseline_record",
))

import os  # noqa: E402 - the pin's stand-ins and probes read them
import subprocess  # noqa: E402

class _OffThePin(AssertionError):
    """A read the pin refuses, by its name."""


class _Pin:
    """The pin's state over one ask: ``hub`` is the hub the ask reads,
    ``member`` the member whose judgement spans (empty outside one),
    ``refused`` the reads refused by name so far, ``entries_on`` whether the
    manifest pin refuses during the ask, ``entry_reads`` the reads of the
    manifest's entries the recording entries have seen (a record for the
    reader of a failure: no assertion of this file reads it; that a lawful
    ask reads an entry at ``name`` alone is held through the refusal)."""

    on = False
    busy = False
    member = ""
    hub = ""
    refused: list = []
    entries_on = False
    entry_reads: list = []


class _Entry(dict):
    """One ``[[repo]]`` entry of a loaded manifest, recording its reads —
    the manifest pin carried from the disk to the loaded configuration (the
    reader's lister is handed the configuration already loaded, so a lister
    or filter keyed to the manifest's own content reads no disk the disk pin
    would see). A get or an item at ``name`` is the lister's lawful read;
    any other read of the entry through one of the seven methods recorded
    here (an item, a get, a containment, ``keys``, ``items``, ``values``,
    an iteration) is refused by name while an ask of the reader stands, so
    a filter that reads an entry's other content through one of them is red
    without that content standing in any world. NOT SEEN, AND SO NOT HELD
    (co-final-product-284-C2-1): ``len``, ``repr``, ``str``, a comparison
    and an unbound ``dict`` method on an entry, and the entries of a
    manifest read through any loader but the wrapped ``vsdd.config.load``."""

    def _seen(self, how, key=None) -> None:
        text = how if key is None else f"{how} {key!r}"
        _Pin.entry_reads.append(text)
        if _Pin.entries_on and not (how in ("get", "__getitem__") and key == "name"):
            fault = f"a read of a manifest entry that is not its name ({text})"
            _Pin.refused.append(fault)
            raise _OffThePin(f"the judgement read off its list: {fault}")

    def __getitem__(self, key):
        self._seen("__getitem__", key)
        return super().__getitem__(key)

    def get(self, key, default=None):
        self._seen("get", key)
        return super().get(key, default)

    def __contains__(self, key):
        self._seen("__contains__", key)
        return super().__contains__(key)

    def keys(self):
        self._seen("keys")
        return super().keys()

    def items(self):
        self._seen("items")
        return super().items()

    def values(self):
        self._seen("values")
        return super().values()

    def __iter__(self):
        self._seen("__iter__")
        return super().__iter__()


def _the_innermost_reader() -> str:
    """The innermost function of the reader on the stand-in's stack, by
    name — the tell of where the ask's read was made."""
    import sys

    frame = sys._getframe(1)
    while frame is not None:
        code = frame.f_code
        if code.co_filename.endswith("/py/vsdd/state/surveys/feature.py"):
            return getattr(code, "co_qualname", "").split(".", 1)[0]
        frame = frame.f_back
    return ""


def _judge(kind, what) -> None:
    """The pin's rule, by kind and place around the whole ask (not by a
    list of paths): a child process, the process's working folder and the
    environment are refused by name — the ask makes none on the mark; every
    path opened, stat-ed or listed lies under the hub's state folder or is
    the plugin's policy table; inside the judgement of one member only that
    member's own records are read; every read is made under one of the
    five functions of the reader; under the lister the manifest alone."""
    import os

    if not _Pin.on or _Pin.busy:
        return
    _Pin.busy = True
    try:
        fault = ""
        if kind in ("child", "os.system"):
            fault = "a child process"
        elif kind in ("os.getcwd", "os.getcwdb"):
            fault = "the process's working folder"
        elif kind == "environ":
            fault = "the process's environment"
        elif not isinstance(what, int):     # a descriptor the reader opened
            path = os.fsdecode(what)
            state = _Pin.hub + "/.factory"
            units = state + "/cycles/_standing/units"
            reader = _the_innermost_reader()
            policy = "/py/vsdd/policy/classes.toml"
            if not os.path.isabs(path):
                fault = "a relative path (read through the process's working folder)"
            elif not (path.rstrip("/") == state
                      or path.rstrip("/").startswith(state + "/")
                      or path.endswith(policy)):
                fault = "a path outside the hub's state folder"
            elif _Pin.member and not (
                    path.rstrip("/") == units
                    or (os.path.dirname(path) == units
                        and os.path.basename(path).startswith(
                            (f"ingest.{_Pin.member}.", f"import.{_Pin.member}.")))):
                fault = (f"a path that is not the record of the member judged "
                         f"({_Pin.member})")
            elif reader not in _READERS_OF_THE_ASK:
                fault = f"a read between the lister and the ask (in ::{reader or 'none'})"
            elif reader == "_hub_member_names" and not (
                    kind == "open" and path == state + "/factory.toml"):
                fault = "a read of the lister that is not the manifest"
        else:
            return
        if fault:
            _Pin.refused.append(f"{kind} {what}: {fault}")
            raise _OffThePin(f"the judgement read off its list: {kind} {what}: {fault}")
    finally:
        _Pin.busy = False


def _stand_in(kind, real):
    """A stand-in that judges the read first and hands it on to the real
    call — a lawful read is never refused."""
    def made(*args, **kwargs):
        _judge(kind, args[0] if args else "")
        return real(*args, **kwargs)
    return made


def _manifest_members(hub: Path) -> tuple:
    """The hub's members as THE TEST reads them from the hub's manifest —
    the ``[[repo]]`` entries' names in the file's order, never through the
    product's lister."""
    import tomllib

    with open(hub / ".factory" / "factory.toml", "rb") as handle:
        rows = tomllib.load(handle).get("repo", [])
    return tuple(str(row["name"]) for row in rows)


@pytest.fixture()
def pinned(monkeypatch):
    """The pin around one ask, and the recording wrapper around the one
    function that judges a member: the real ``_member_holds`` is still
    called and its answer handed on, the ask's members recorded. Around
    every ask the manifest pin stands too: the reader's lister imports
    ``vsdd.config.load`` at call time, so the fixture wraps it — the real
    configuration comes back with each ``[[repo]]`` entry a recording
    :class:`_Entry`. The yielded ask takes the reader's name and the hub,
    answers it, and returns the answer with ``(member, held)`` pairs in the
    ask's order; ``refuse=False`` lays the pin and the stand-ins without
    letting them refuse (the recording alone)."""
    import builtins
    import io
    import subprocess as sp

    import os

    from vsdd import config as vsdd_config
    from vsdd.state.surveys import feature as F

    for name in ("stat", "lstat", "open", "scandir", "listdir", "readlink",
                 "access", "getcwd", "getcwdb", "system"):
        monkeypatch.setattr(os, name,
                            _stand_in("os." + name, getattr(os, name)))
    opened = _stand_in("open", builtins.open)
    monkeypatch.setattr(builtins, "open", opened)
    monkeypatch.setattr(io, "open", opened)
    real_load = vsdd_config.load

    def recording_load(path):
        config = real_load(path)
        rows = config.data.get("repo")
        if isinstance(rows, list):
            config.data["repo"] = [_Entry(row) if isinstance(row, dict) else row
                                   for row in rows]
        return config

    monkeypatch.setattr(vsdd_config, "load", recording_load)
    real_popen = sp.Popen

    class _Child(real_popen):
        def __init__(self, args, *more, **kwargs):
            text = args if isinstance(args, str) else " ".join(map(str, args))
            _judge("child", f"<child> {text}")
            super().__init__(args, *more, **kwargs)

    monkeypatch.setattr(sp, "Popen", _Child)
    real_get, real_iter = os._Environ.__getitem__, os._Environ.__iter__

    def keyed(self, key):
        _judge("environ", f"<environ> {key}")
        return real_get(self, key)

    def walked(self):
        _judge("environ", "<environ> every variable")
        return real_iter(self)

    monkeypatch.setattr(os._Environ, "__getitem__", keyed)
    monkeypatch.setattr(os._Environ, "__iter__", walked)

    real = F._member_holds
    asked: list = []

    def wrapper(root, member):
        before, _Pin.member = _Pin.member, member
        try:
            answer = real(root, member)
        finally:
            _Pin.member = before
        asked.append((member, bool(answer)))
        return answer

    monkeypatch.setattr(F, "_member_holds", wrapper)

    def ask(reader, hub, refuse=True):
        del asked[:]
        del _Pin.entry_reads[:]
        _Pin.hub, _Pin.refused, _Pin.on = str(hub), [], refuse
        _Pin.entries_on = refuse
        try:
            answer = getattr(F, reader)(hub)
        finally:
            _Pin.on = False
            _Pin.entries_on = False
        return answer, list(asked)

    yield ask
    _Pin.on = False
    _Pin.member = ""


_R2_WORLDS = [(count, place) for count in (2, 3, 5)
              for place in [None] + list(range(count))]


@pytest.mark.parametrize("refusing", (True, False),
                         ids=("the-pin-refuses", "the-pin-records"))
@pytest.mark.parametrize("count,place", _R2_WORLDS)
def test_every_member_of_the_manifest_is_asked_once_and_no_other(tmp_path, monkeypatch,
                                                                 pinned, count, place,
                                                                 refusing):
    """(R2) At hubs of two, three and five members, at the hub and with the
    process standing in each member's folder, one ask of ``baseline_of``
    asks the manifest's members in the file's order up to the first that
    holds no baseline, each once, and all of them where every member holds
    one; every recorded answer but the last is true; and the answer is the
    empty baseline exactly where the last recorded answer is false.
    ``members_without_baseline``, the second reader of the same judgement,
    asks every member of the manifest once, in the file's order, in every
    world, and names exactly those whose recorded answer is false. The
    members are the hub's own manifest as THE TEST reads it, never the
    product's lister; no read is refused in any lawful world, of the disk
    or of the loaded manifest's entries (whose only lawful read is the one
    at ``name``). The test runs in two halves of its own parameter: the pin
    refusing, and the pin laid but not refusing — a filter keyed to the
    process's own state (where the command is typed) is red in the first
    half by the pin's named refusal and in the second by the names
    assertion alone, reached now without a lever of the environment."""
    from vsdd.state.surveys import feature as F

    members = _POOL[:count]
    lacking = () if place is None else (members[place][0],)
    hub = _hub_of(tmp_path, members,
                  baselined=tuple(name for name, _f in members if name not in lacking))
    F.baseline_of(hub), F.members_without_baseline(hub)     # the lazy imports warm
    named = _manifest_members(hub)
    assert named == tuple(name for name, _f in members), (count, place)
    for where in [hub] + [hub / folder for _name, folder in members]:
        with monkeypatch.context() as standing:
            standing.chdir(where)
            answer, asked = pinned("baseline_of", hub, refuse=refusing)
            upto = len(named) if place is None else place + 1
            assert [name for name, _held in asked] == list(named[:upto]), (
                count, place, str(where))
            assert all(held for _name, held in asked[:-1]), (count, place)
            assert answer == ("" if not asked[-1][1] else "ingest"), (count, place)
            assert _Pin.refused == [], (count, place, _Pin.refused)
            without, asked = pinned("members_without_baseline", hub, refuse=refusing)
            assert [name for name, _held in asked] == list(named), (count, place)
            assert without == tuple(name for name in named if name in lacking), (
                count, place)
            assert _Pin.refused == [], (count, place, _Pin.refused)


def _raw_rows(hub: Path) -> list:
    """The manifest's ``[[repo]]`` entries as the manifest's own text holds
    them, read by the test alone."""
    import tomllib

    with open(hub / ".factory" / "factory.toml", "rb") as handle:
        return tomllib.load(handle).get("repo", [])


def _inline_table(value: dict) -> str:
    """One mapping as an inline TOML table of strings — the shape an
    override table needs here (the loader seeds every override with its
    section's defaults, so an empty table is a valid one)."""
    import json

    if not value:
        return "{ }"
    return ("{ " + ", ".join(f"{key} = {json.dumps(item)}"
                             for key, item in value.items()) + " }")


def _lay_override(hub: Path, member: str, table: str, text: str) -> None:
    """One override table of the loader laid into ``member``'s ``[[repo]]``
    entry alone, on the manifest's text ``text``: ``release`` carries the
    per-member release settings, every other table an empty one. The laid
    manifest is a valid configuration — :func:`vsdd.config.load` is asked
    to say so."""
    from vsdd.config import load

    value = {"tag_format": "member-v{version}"} if table == "release" else {}
    path = hub / ".factory" / "factory.toml"
    lines = text.splitlines()
    starts = [i for i, line in enumerate(lines) if line.strip() == "[[repo]]"]
    assert starts, lines
    for k, start in enumerate(starts):
        block = lines[start:(starts[k + 1] if k + 1 < len(starts) else len(lines))]
        heads = [j for j, line in enumerate(block)
                 if line.strip() == f'name = "{member}"']
        if heads:
            at = start + heads[0] + 1
            lines[at:at] = [f"{table} = {_inline_table(value)}"]
            break
    else:
        raise AssertionError(f"no [[repo]] block names {member}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    load(path)  # the laid manifest is a valid configuration


def _tables_init_leaves_off(hub: Path) -> tuple:
    """The loader's override tables that ``vsdd init --hub`` writes no
    member's entry with, read from the loader so a later table joins."""
    from vsdd.config import _REPO_OVERRIDES

    written: set = set()
    for row in _raw_rows(hub):
        written |= set(row) & set(_REPO_OVERRIDES)
    return tuple(table for table in _REPO_OVERRIDES if table not in written)


@pytest.mark.parametrize("count,place", [(2, 0), (2, 1), (5, 0), (5, 1),
                                         (5, 2), (5, 3), (5, 4)])
def test_the_member_carrying_an_override_table_alone_is_still_asked(tmp_path, pinned,
                                                                    count, place):
    """(the manifest's own content is no ground to drop a member) The
    member that holds no baseline carries one override table of the loader
    in its ``[[repo]]`` entry alone — ``release`` with its
    ``tag_format``, or ``commands``, the tables ``vsdd init --hub`` writes
    no entry with, read from the loader so a later table joins; a valid
    configuration. At a hub of two and of the five members of ``_POOL``,
    with that member at each place of the file's order, the real ``vsdd
    survey feature`` still exits 1 with ``baseline_exists`` unmet in the
    world of each table laid alone, and one ask under the pin, made in the
    world of the LAST of these tables laid alone (each laying starts from
    the manifest as built, so no world of this test holds two tables),
    records the manifest's names as the test reads them: a lister that
    drops the entries carrying such a table (the row
    ``orch-1472-lister-keyed-to-an-entrys-content``) is red here by the
    test's own assertion, and in the recording test by the manifest pin's
    refusal of the read it makes of an entry. A lister keyed to other
    content of the manifest, or one that reads it past the manifest pin,
    is not held here (co-final-product-284-C2-1, left open)."""
    from vsdd.state.surveys.feature import baseline_of

    members = _POOL[:count]
    lacking = members[place][0]
    hub = _hub_of(tmp_path, members,
                  baselined=tuple(name for name, _f in members if name != lacking))
    tables = _tables_init_leaves_off(hub)
    assert tables, "the loader's override tables that init does not write"
    named = _manifest_members(hub)
    keep = (hub / ".factory" / "factory.toml").read_text(encoding="utf-8")
    for table in tables:            # each table's world on its own: laid alone
        _lay_override(hub, lacking, table, keep)
        assert baseline_of(hub) == "", (count, place, table)
        code, data = _survey_feature(hub, tmp_path)
        assert code == 1, (count, place, table, data)
        assert _baseline_row(data)["met"] is False, (count, place, table, data)
    for table in tables:            # the last table laid alone again: the ask under the pin
        _lay_override(hub, lacking, table, keep)
    without, asked = pinned("members_without_baseline", hub)
    assert [name for name, _held in asked] == list(named), (count, place, asked)
    assert without == (lacking,), (count, place, without)
    assert _Pin.refused == [], (count, place, _Pin.refused)


@pytest.mark.parametrize("respect", _RESPECTS)
def test_the_judgement_reads_its_own_list_in_the_units_worlds(tmp_path, pinned, respect):
    """(R3, the pin's other half) In every world of the unit's own test of
    the ten respects — the odd member the second in the file's order — no
    lawful read is refused: one ask of ``baseline_of`` and of
    ``members_without_baseline`` stands under the pin and reads its list
    whole. A read the reader lawfully makes in a world of the unit that
    turns here is a fault of the pin's list, named by this test."""
    from vsdd.state.surveys import feature as F

    odd = _POOL[1][0]
    hub = _hub_apart(tmp_path, odd, respect)
    F.baseline_of(hub), F.members_without_baseline(hub)     # the lazy imports warm
    answer, _asked = pinned("baseline_of", hub)
    assert answer == "", (respect, _Pin.refused)
    assert _Pin.refused == [], (respect, _Pin.refused)
    without, _asked = pinned("members_without_baseline", hub)
    assert without == (odd,), (respect, _Pin.refused)
    assert _Pin.refused == [], (respect, _Pin.refused)


_PROBES = (
    # (the kind the pin refuses, the read made inside api's judgement)
    ("a stat of a file of the member's folder",
     "a path outside the hub's state folder",
     lambda hub, folder: (folder / "readme.md").is_file()),
    ("an open of a file of the member's folder",
     "a path outside the hub's state folder",
     lambda hub, folder: (folder / "readme.md").read_text(encoding="utf-8")),
    ("a listing of the member's folder",
     "a path outside the hub's state folder",
     lambda hub, folder: list(folder.iterdir())),
    ("a git child in the member's folder",
     "a child process",
     lambda hub, folder: subprocess.run(["git", "-C", str(folder), "status",
                                         "--porcelain"], capture_output=True,
                                        text=True)),
    ("the process's working folder", "the process's working folder",
     lambda hub, folder: os.getcwd()),
    ("a relative path", "a relative path",
     lambda hub, folder: Path("readme.md").exists()),
    ("an environment variable", "the process's environment",
     lambda hub, folder: os.environ.get("HOME")),
    ("another member's record",
     "a path that is not the record of the member judged",
     lambda hub, folder: (hub / ".factory" / "cycles" / "_standing" / "units"
                          / "ingest.x-web.json").read_text(encoding="utf-8")),
    ("a page of the specification",
     "a path that is not the record of the member judged",
     lambda hub, folder: (hub / ".factory" / "specs" / "architecture" / "SS-01.md"
                          ).read_text(encoding="utf-8")),
)


@pytest.mark.parametrize("kind,wanted,probe", _PROBES, ids=[row[0] for row in _PROBES])
def test_the_pin_refuses_each_kind_of_read_by_its_name(tmp_path, monkeypatch, pinned,
                                                       kind, wanted, probe):
    """(R3, the pin's own sight) Each kind of read the pin refuses, made
    once from inside the judgement of the member ``api`` through the test's
    own wrapper, is refused by its name. A kind the stand-ins do not see
    turns this test red."""
    from vsdd.state.surveys import feature as F

    members = _POOL[:3]
    hub = _hub_of(tmp_path, members, baselined=tuple(name for name, _f in members))
    F.baseline_of(hub)                                  # the lazy imports warm
    judged = F._member_holds        # the recording wrapper of the fixture

    def judged_with_a_probe(root, member):
        answer = judged(root, member)
        if member == "api":
            before, _Pin.member = _Pin.member, member
            try:
                probe(hub, hub / "repos" / "api")
            finally:
                _Pin.member = before
        return answer

    monkeypatch.setattr(F, "_member_holds", judged_with_a_probe)
    with pytest.raises(_OffThePin, match=wanted):
        pinned("baseline_of", hub)
    assert _Pin.refused and wanted in _Pin.refused[-1], _Pin.refused


def test_the_manifest_pin_refuses_an_entry_read_beyond_the_name(tmp_path, monkeypatch,
                                                                pinned):
    """(the manifest pin's own sight) A read of a loaded manifest entry
    beyond its name, made from inside the judgement of the member ``api``
    while an ask stands, is refused by its name: the judgement of a member
    may read the manifest's names and nothing else of the manifest. The
    entry the probe reads was loaded outside any ask — the judgement's own
    span opens no manifest. ONE of the seven recorded kinds is probed (an
    item at ``path``); that each of the other six is recorded is held by
    no test (co-final-product-284-C2-1's third part, left open)."""
    from vsdd.state.surveys import feature as F

    members = _POOL[:3]
    hub = _hub_of(tmp_path, members, baselined=tuple(name for name, _f in members))
    F.baseline_of(hub)                                  # the lazy imports warm
    real = F._member_holds      # the recording wrapper of the fixture
    held = _Entry(_raw_rows(hub)[0])    # api's entry, read outside any ask

    def judged_then_reads_an_entry(root, member):
        before, _Pin.member = _Pin.member, member
        try:
            answer = real(root, member)
            if member == "api":
                held["path"]            # the read beyond the name, under the ask
            return answer
        finally:
            _Pin.member = before

    monkeypatch.setattr(F, "_member_holds", judged_then_reads_an_entry)
    with pytest.raises(_OffThePin,
                       match="a read of a manifest entry that is not its name"):
        pinned("baseline_of", hub)
    assert _Pin.refused and "not its name" in _Pin.refused[-1], _Pin.refused


@pytest.mark.parametrize("place", range(5))
def test_the_survey_standing_in_the_members_own_folder_still_refuses(tmp_path,
                                                                     monkeypatch, place):
    """(R1)(a) The tenth respect was built one way round: typed inside a
    baselined member's folder alone. Here the survey is typed inside the
    folder of the member that holds NO baseline, the process standing
    there, at each of the five places of the pool — and the real ``vsdd
    survey feature`` still exits 1 with ``baseline_exists`` unmet: the
    member the process stands in is asked with the others."""
    from tests.unit import survey_plan_project as spp
    from tests.unit.story_ready import run_vsdd

    members = _POOL
    lacking = members[place][0]
    hub = _hub_of(tmp_path, members,
                  baselined=tuple(name for name, _f in members if name != lacking))
    where = hub / dict(members)[lacking]
    monkeypatch.chdir(where)
    code, out, _err = run_vsdd(where, "survey", "feature", "--request-uri",
                               spp.encode("Add the median to the summary"),
                               "--intent", "feature", "--json",
                               environ={"HOME": str(tmp_path),
                                        "VSDD_CALLER": spp.caller_key(hub)})
    data = json.loads(out)
    assert code == 1 and not data.get("cycle"), (place, data)
    assert _baseline_row(data)["met"] is False, (place, data)


@pytest.mark.parametrize("place", range(5))
def test_the_member_with_work_in_its_tree_is_still_asked(tmp_path, monkeypatch, place):
    """(R1)(b) The member without a baseline holds one uncommitted file in
    its working tree while every other member's is clean, at the hub, at
    each of the five places of the pool: the real ``vsdd survey feature``
    exits 1 with ``baseline_exists`` unmet — a member's working-tree state
    is no ground to drop it from the walk, and the member with work in its
    tree still stands between the feature and the hub."""
    import subprocess

    from tests.unit import survey_plan_project as spp
    from tests.unit.story_ready import run_vsdd

    members = _POOL
    lacking = members[place][0]
    hub = _hub_of(tmp_path, members,
                  baselined=tuple(name for name, _f in members if name != lacking))
    for name, folder in members:            # the walk's ground: the others clean
        if name == lacking:
            continue
        done = subprocess.run(["git", "status", "--porcelain"],
                              cwd=hub / folder, capture_output=True, text=True)
        assert done.returncode == 0 and not done.stdout.strip(), (name, done.stdout)
    (hub / dict(members)[lacking] / "uncommitted.py").write_text("X = 1\n",
                                                                 encoding="utf-8")
    monkeypatch.chdir(hub)
    code, out, _err = run_vsdd(hub, "survey", "feature", "--request-uri",
                               spp.encode("Add the median to the summary"),
                               "--intent", "feature", "--json",
                               environ={"HOME": str(tmp_path),
                                        "VSDD_CALLER": spp.caller_key(hub)})
    data = json.loads(out)
    assert code == 1 and not data.get("cycle"), (place, data)
    assert _baseline_row(data)["met"] is False, (place, data)
