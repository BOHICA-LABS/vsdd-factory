"""The round co-final-product-39's own tests (ORCH-800): the claims
tables read an evaluation file of the holdout by the writer's whole
form ``story.<id>-<n>.json`` — ``<n>`` digits alone, ``<id>`` a story id
by the identifiers table's Story row — and nothing shorter, so a name
no writer makes falls under the cycle's claim beside the folder's other
files."""

from __future__ import annotations

import re
import tomllib

from tests.design import design_path
from vsdd.policy import load as load_policy

from vsdd.state import claims

ROOT = "holdout/evaluations/1.0"


def test_the_numberless_evaluation_name_is_the_cycles():
    # the round's base measurement, held as a test: on the base,
    # claims.covering answered [('story.<id>', '1.0', 'paths')] and
    # matched_story 'S' for a name no writer makes (the claim of a
    # story S that no project has); the cycle's claim covers it beside
    # the folder's other files now.
    relative = f"{ROOT}/story.S-1.01.json"
    found = claims.covering(relative)
    assert ("cycle", "paths") in {(s, k) for s, _c, k in found}, found
    assert ("story.<id>", "paths") not in {(s, k) for s, _c, k in found}, found
    assert claims.matched_story(relative, "paths") == ""
    assert claims._guard_targets(relative) == [("cycle", "1.0", "paths")]


def test_the_writer_s_names_stay_the_story_s():
    # every name a writer makes answers as the base: evaluation_write
    # stems story.<id> and ends it with -<n>, one integer — -1 and -12
    # measured beside each other on the base — so the story's claim
    # still covers it and the cycle's is taken out by its not_paths.
    for name, story in (("story.S-1.01-1.json", "S-1.01"),
                        ("story.S-1.01-12.json", "S-1.01")):
        relative = f"{ROOT}/{name}"
        found = claims.covering(relative)
        assert ("story.<id>", "paths") in {(s, k) for s, _c, k in found}, name
        assert ("cycle", "paths") not in {(s, k) for s, _c, k in found}, name
        assert claims.matched_story(relative, "paths") == story, name
        assert claims._guard_targets(relative) == [
            (f"story.{story}", "1.0", "paths")], name
    # a suffix that is not the counter (-a and -x, measured on the
    # base), an id that is not a story id, and the capitalised spelling
    # a case-folding file system joins to the writer's, are the cycle's
    for name in ("story.S-1.01-a.json", "story.S-1.01-x.json",
                 "story.tsk-1.json", "Story.S-1.01-1.json"):
        relative = f"{ROOT}/{name}"
        found = claims.covering(relative)
        assert ("cycle", "paths") in {(s, k) for s, _c, k in found}, name
        assert ("story.<id>", "paths") not in {(s, k) for s, _c, k in found}, name
        assert claims.matched_story(relative, "paths") == "", name


def test_the_table_s_holdout_cells_ask_the_writer_s_whole_form():
    # the spec's table and its typed view move together (D1): the story
    # scope's holdout cover and the cycle scope's matching not_paths
    # entry name story.<sid>-<n>.json in both.
    with design_path("tables/work-claim-scopes.toml").open("rb") as handle:
        rows = {row["id"]: row for row in tomllib.load(handle)["scope"]}
    story_cell = "holdout/evaluations/<cycle>/story.<sid>-<n>.json"
    assert story_cell in rows["story.<id>"]["covers_paths"]
    assert story_cell in rows["cycle"]["not_paths"]
    assert story_cell in claims.parse_scope("story.<id>").covers_paths
    assert story_cell in claims.parse_scope("cycle").not_paths


def test_the_sid_literal_agrees_with_the_identifiers_row():
    # co-final-product-39-C1-1 (tie): the <sid> branch of
    # state/claims.py::_compile holds the literal ``S-[0-9]+\.[0-9]{2}``
    # beside the ``[story]`` row's ``id`` of
    # py/vsdd/policy/artifacts.toml, the single definition, read here
    # through the policy loader. Cover and row accept and refuse the
    # same sample ids, so a change to either goes red; the row of
    # co_final_product_39_breaks.json widens the literal to ``{2,}`` and
    # is red on S-1.001, which the row refuses.
    row = load_policy("artifacts")["story"]["id"]
    row = row.removeprefix("^").removesuffix("$")
    # co-final-product-39-C2-1 (ORCH-69): the cell is named and no whole
    # listing of a table field later rounds add to is asserted.
    cell = "holdout/evaluations/<cycle>/story.<sid>-<n>.json"
    assert cell in claims.parse_scope("story.<id>").covers_paths
    cover = claims._compile(cell)
    for sid, accept in (("S-1.01", True), ("S-12.34", True),
                        ("S-1.1", False), ("S-1.001", False),
                        ("s-1.01", False), ("S-1.01a", False)):
        by_row = re.fullmatch(row, sid) is not None
        by_cover = cover.fullmatch(f"{ROOT}/story.{sid}-1.json") is not None
        assert (by_row, by_cover) == (accept, accept), sid
