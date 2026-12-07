"""The round co-final-product-180: ORCH-597 part (2)'s closure-rounds
reading (ruled 2026-12-07 by the orchestrating session).

The survey half (fix-wave-frame-fix-stories) lists a wave's own fix story
only where the admitting run's record stands in this clone. The record is
local (``.factory/local/runs``, not tracked): in another clone of a team,
or after the local folder was cleaned, the story was not listed and a wave
run started there measured the gate and recorded a round again (the world
W9 of the trial of fix-wave-frame-fix-stories). The ruling builds the
tracked reading: where no run record stands for the admitting run's id, a
recorded round of this subject's wave closure (``stages.gate-r<n>.run``,
written by the wave gate's worker) that names that id counts as a run of
this wave; a run record that stands always rules.

Two clauses, a test for each and a break for each
(``co_final_product_180_breaks.json``):

- the closure-rounds reading: with no run record, the story is not listed
  until a recorded round of the wave's closure names the admitting run,
  then it is listed with its open blocking decision (the world W9a and W9b
  of the landed module's own builders, replayed);
- a run record that stands always rules: a standing record of another
  workflow whose id a recorded round of the wave's closure names is still
  not listed — the round stands in for no record;
- the bound's two negatives, one test and one break for each: a recorded
  round of the wave's closure that names ANOTHER run stands in for no
  record either, and a recorded round of ANOTHER wave's closure names the
  run to no survey of this wave — no story is listed that neither a
  standing run record of this wave nor a recorded round of this subject's
  closure names.

Measured on the base 36b89b3e, 2026-12-07: the first test is red without
the round's change (W9b answers the empty list), the second is green, and
the kept trial of fix-wave-frame-fix-stories answers on the round's tree
what it answers on the base in every world but W9b, which lists the story.
The bound's two guard tests are green unbroken on the base (the code holds
the bound) and each is red under its own break, measured by the breaks
tool the same day (4 of 4 held).
"""

from __future__ import annotations

from tests.unit.test_fix_wave_frame_fix_stories import (
    FIX,
    GHOST,
    MEMBER,
    _admitted,
    _ask,
    _fix_stories,
    _other_run,
    _project,
    _round,
    _unit,
    _waits,
    _wave_run,
    w9,
)


def test_no_run_record_a_recorded_round_of_the_waves_closure_names_the_run(
        tmp_path):
    """Clause 1, the worlds W9a and W9b: with no run record in this clone
    the story is not listed; once a recorded round of the wave's closure
    names the admitting run, it is listed with its open blocking
    decision."""
    (_, bare), (_, with_round) = w9(tmp_path)
    code, data, err = bare()
    assert code == 0, (data, err)
    assert _unit(data, FIX)["blocked"]["open"] is True
    assert _fix_stories(data) == []
    code, data, err = with_round()
    assert code == 0, (data, err)
    assert _fix_stories(data) == [{"id": FIX, "decision": f"blocked.{FIX}"}]
    assert _unit(data, FIX)["blocked"]["open"] is True


def test_a_standing_run_record_rules_over_a_round_that_names_it(tmp_path):
    """Clause 2: a run record that stands always rules. A story run's
    record (another workflow, the wave's own subject) stands and a
    recorded round of the wave's closure names the same id: the story is
    not listed, the record deciding and the round standing in for no
    record."""
    root = _project(tmp_path, "w20")
    other = _other_run(root, "story", MEMBER)
    _admitted(root, FIX, other)
    _waits(root, FIX)
    _round(root, other)
    code, data, err = _ask(root)
    assert code == 0, (data, err)
    assert _unit(data, FIX)["blocked"]["open"] is True
    assert _fix_stories(data) == []


def test_a_round_of_the_closure_that_names_another_run_lists_nothing(
        tmp_path):
    """The bound, first negative: a recorded round of the wave's closure
    that names ANOTHER run stands in for no record either. The admitting
    run has no record in this clone and the subject's closure does hold a
    recorded gate round — naming a run whose record stands, not this
    story's admitting run: no story is listed, the wave's own fix story
    waiting on its person all the while."""
    root = _project(tmp_path, "w21")
    run = _wave_run(root)
    _admitted(root, FIX, GHOST)
    _waits(root, FIX)
    _round(root, run)
    code, data, err = _ask(root)
    assert code == 0, (data, err)
    assert _unit(data, FIX)["blocked"]["open"] is True
    assert _fix_stories(data) == []


def test_a_round_of_another_waves_closure_lists_nothing(tmp_path):
    """The bound, second negative: the recorded round that names the
    admitting run stands in ANOTHER wave's closure (W-02's), the subject's
    own closure holding no stage that names it and no record standing: no
    story is listed. W-02 holds no plan wave of its own here; the closure
    is the point, and the survey's subject stays the plan's open wave."""
    root = _project(tmp_path, "w22")
    _wave_run(root)
    _admitted(root, FIX, GHOST)
    _waits(root, FIX)
    _round(root, GHOST, wave="W-02")
    code, data, err = _ask(root)
    assert code == 0, (data, err)
    assert _unit(data, FIX)["blocked"]["open"] is True
    assert _fix_stories(data) == []
