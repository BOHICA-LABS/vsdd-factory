"""co-final-product-290-C1-6: the packet of a story admitted over a descoped
dependency says so in one line (ruling D2 of the 290 join).

The world is the 290 round's own, played through the real commands: the
person's ``vsdd decide blocked.S-9.01 descope`` typed at a terminal, then the
real wave survey — the unit the survey hands the story script carries one
line naming the descoped dependency, and a unit whose dependency is
delivered, open or outside the cycle carries none. The rejected-merge road
is played in the fast-route feature world of the merge decision's tests:
the checkpoint answers that road as on the base — ok, no error — and the
dependent's unit carries the line.
"""

from __future__ import annotations

from tests.unit import survey_build_project as sbp
from tests.unit import wave_project
from tests.unit.gate_project import STORY
from tests.unit.test_co_final_product_290_round import (
    FOURTH,
    SECOND,
    THIRD,
    _descope_first,
    _survey,
    _world,
)
from tests.unit.test_fix_feature_dead_end import STORY as FF_STORY
from tests.unit.test_fix_feature_dead_end import _world as ff_world
from tests.unit.test_fix_fast_route_child_stories import _round as ff_round
from vsdd.state import story_unit
from vsdd.state.cycles import closure_read, closure_update
from vsdd.state.decisions import settle_decision

DEPENDENT = "S-9.02"  # the fast-route world's second story, naming the first


def _line(story: str) -> str:
    """The one line of the ruling, word for word."""
    return (
        f"admitted over a descoped dependency: {story} was descoped by the "
        "person's settled decision, and this story stands by its own gates."
    )


def test_the_dependents_unit_carries_the_line(tmp_path):
    """On the 290 world after the descope and the wave survey, the unit of
    each dependent carries the one line naming the descoped story, and the
    story whose dependency is not descoped carries none."""
    ns = _world(tmp_path, "c1-6", stories=(STORY, SECOND, THIRD, FOURTH),
                deps={SECOND: [STORY], THIRD: [STORY], FOURTH: [SECOND]})
    _descope_first(ns)
    survey = _survey(ns)
    units = {one.get("id"): one for one in survey.get("units", [])}
    assert SECOND in units and THIRD in units, survey
    assert units[SECOND].get("descope_notes") == [_line(STORY)], units[SECOND]
    assert units[THIRD].get("descope_notes") == [_line(STORY)], units[THIRD]
    # the twin: a story whose dependency is admitted, not descoped, lays
    # no line (the dependency's own closure holds no mark)
    twin = story_unit.build(ns.root, ns.cycle, FOURTH)
    assert twin["descope_notes"] == [], twin


def test_an_open_dependency_lays_no_line_before_the_mark(tmp_path):
    """The decision is settled at a terminal, the survey's mark is not
    written: the dependent's unit lays no line (the line's reader is the
    mark's own, the one the descope's roads write through)."""
    ns = _world(tmp_path, "c1-6-open")
    _descope_first(ns)
    assert not (closure_read(ns.root, ns.cycle, "story", STORY) or {}).get("descoped")
    unit = story_unit.build(ns.root, ns.cycle, SECOND)
    assert unit["descope_notes"] == [], unit


def test_a_delivered_dependency_lays_no_line(tmp_path):
    """A dependency a merge delivered wins over the mark (ORCH-921): the
    dependent's unit lays no line."""
    ns = _world(tmp_path, "c1-6-delivered")
    closure_update(ns.root, ns.cycle, "story", STORY,
                   lambda record: (
                       record.update({"descoped": f"blocked.{STORY}@{ns.cycle}"}),
                       record.setdefault("delivery", {}).update(
                           {"merged_sha": "b" * 40})))
    unit = story_unit.build(ns.root, ns.cycle, SECOND)
    assert unit["descope_notes"] == [], unit


def test_an_outside_cycle_descoped_dependency_lays_no_line(tmp_path):
    """A dependency descoped in another cycle lays no line (ruling D4's
    bound, the line's reader being the row's own)."""
    ns = _world(tmp_path, "c1-6-outside")
    hot = sbp.open_hotfix(ns.root)
    wave_project._story_file(ns.root, "S-8.01", cycle=hot)
    closure_update(ns.root, hot, "story", "S-8.01",
                   lambda record: record.update({"state": "closed",
                                                 "descoped": "blocked.S-8.01@c-2",
                                                 "closed": "now"}))
    wave_project._story_file(ns.root, "S-9.05", cycle=ns.cycle, deps=["S-8.01"])
    unit = story_unit.build(ns.root, ns.cycle, "S-9.05")
    assert unit["descope_notes"] == [], unit


def test_the_rejected_merge_road_answers_ok_and_the_dependent_carries_the_line(tmp_path):
    """Played through the real checkpoint of the fast-route feature frame
    (the world of the merge decision's tests): a rejected ``merge`` decision
    the checkpoint takes out is answered as on the base — exit 0, ok true,
    the error empty, ``status`` ``blocked``, and no key ``notes`` — so a
    close that carried out the person's decision never says it failed; and
    the dependent's unit carries the one line naming the descoped story."""
    root, cid = ff_world(tmp_path, "bugfix")
    # The descoped story's own file says the feature cycle, laid before the
    # dependent is laid: the line's reader is the dependency row's own, and
    # reads the closure of the cycle the dependency's file names.
    wave_project._story_file(root, FF_STORY, cycle=cid)
    wave_project._story_file(root, DEPENDENT, cycle=cid, deps=[FF_STORY])
    sbp.admit(root, cid, DEPENDENT)
    sbp.await_merge(root, cid, FF_STORY)
    _run, code, out, err = ff_round(root, cid)
    assert code == 0, (out, err)
    assert out["status"] == "needs_human", out
    settle_decision(root, f"merge.{FF_STORY}@{cid}", "reject", [], "",
                    "person-c16")
    _run, code, out, err = ff_round(root, cid)
    closure = closure_read(root, cid, "story", FF_STORY) or {}
    assert closure.get("descoped") == f"merge.{FF_STORY}@{cid}", (closure, out)
    assert (code, out.get("ok"), out.get("status")) == (0, True, "blocked"), out
    assert not out.get("error"), out
    assert "notes" not in out, out
    unit = story_unit.build(root, cid, DEPENDENT)
    assert unit["descope_notes"] == [_line(FF_STORY)], unit
