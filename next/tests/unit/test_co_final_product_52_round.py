"""The close-out round ``co-final-product-52``: the repair of finding
WB-story-rest-2, played through the real ``spike`` commands.

The finding: a story step at its spike limit opens a ``blocked`` decision
whose offered choice is ``open-spike name=<name>``, and the pages say the
step's re-ask is answered by the ledger's cache. It never was from a named
spike: a CLI named open runs against a spike run, so its entry's asker is
``spike``, while the step's unit is ``story/<subject>`` — the cache matched
by the asker's unit and missed every time. The repair answers the re-ask
from that spike's finding once it is closed, under the same walls as every
cached answer, and the second round rules the run the answer is read from
(the ruling on the run, P1): among the runs that began before the
decision's ``opened`` stamp, whatever their workflow, newest first, the
first that ended at or after that stamp — its ``ended`` neither empty nor
before it, so never the asker's own live run and never a run that ended
before the decision — that holds a step record of the asker's unit, and in
it the first final ``needs_spike``
record, the one ``unit_outcome._row_blocked_record`` opened the decision
from (``test_the_leg_picks_the_record_the_row_opens_from`` holds the pick
to that record over the round's worlds). The named leg never raises and
never answers on what it cannot read
(the ruling on the leg's readers, P3): one catch around the leg's whole
lookup, and a record that does not parse leaves the ask exactly as on the
base.

EVERY RE-ASK HERE COMES FROM A LATER RUN, the run that met the limit
ended: an ended run takes no step record and a run that holds one is never
entered again, so a re-ask of ordinary use is a later run's ask. The
worlds where the ask happens inside the limited run (the asker's own run
is live) are answered as on the base — the base opens — and
``test_the_ask_inside_the_limited_run_is_as_the_base`` and
``test_a_limited_run_never_ended_is_as_the_base`` hold them. (The round's
first arrangement asked inside the run that met the limit and expected
``cached`` there; the ruling on P1 turned those assertions over, and each
test below re-asks from a later run instead.)

The worlds compared here, each named by its test: the requested spike
answered (``test_reask_answers_from_the_requested_named_spike``); the
decision's own re-ask answered with another question than the person's
spike asked, and no other unit's spike and no unclosed spike answering
(``test_no_other_spike_answers``); only the re-ask answered — another step,
a later run, another unit of the same subject, and a refuted verdict worth
returning (``test_only_the_units_reask_is_answered``); a walled named spike
given to an asker whose every type may read ``holdout`` and refused to one
whose type may not (``test_walled_named_spike_answers_a_reader_only``); the
newest settled name and the newest entry of the name answering
(``test_newest_settled_name_and_newest_entry_answer``); a record of another
unit that does not parse stopping no fresh ask and no re-ask
(``test_a_corrupt_sibling_decision_stops_nothing``); the team mint's own
re-decision answering the re-ask from the fetched ledger
(``test_team_mint_answers_the_requested_spike_too``); the limit met under
a wave's or a maintain's run and re-asked in a later wave, maintain or
story run (``test_a_wave_run_holding_the_records_answers``,
``test_a_maintain_run_holding_the_records_answers``,
``test_a_waves_limit_reasked_from_a_story_run``); another story's run
between the limit and the decision
(``test_another_storys_run_between_limit_and_decision``); three attempts
with the decision opened from the third, and a later ask of the first
attempt's question, which opens
(``test_three_attempts_and_the_decision_from_the_third``); the asks inside
the limited run — its own, a later attempt stored there, a step whose name
sorts before stored there — each as the base
(``test_the_ask_inside_the_limited_run_is_as_the_base``); the refusal at
the ``per_run`` limit standing
(``test_at_the_per_run_limit_the_refusal_stands``); a limited run that
never ended as the base
(``test_a_limited_run_never_ended_is_as_the_base``); a run of the unit
that ended before the decision never standing in for the run that met the
limit, in one clone and between clones, and the limited question read
behind a newer run that holds only a record that does not parse
(``test_an_ended_before_the_decision_run_never_stands_in``,
``test_a_clone_runs_own_old_record_stands_down``); a run whose finals hold
no ``needs_spike`` record answering nothing, no older run taken in its
place (``test_no_final_needs_spike_answers_nothing``), and the one run of
the window that holds the unit's records and no final ``needs_spike``
giving no limited question, so that the superseded question opens
(``test_one_run_with_no_final_needs_spike_answers_nothing``);
a question of blanks
alone asked in a later run where the pick is empty — the limited run never
ended, no run of the unit began before its decision, the run read holds no
final ``needs_spike`` — opening as the base while the canonical re-ask
stays cached (``test_a_blank_question_where_the_pick_is_empty_opens``); a
run that ends in its decision's own second read by the window
(``test_a_run_ending_in_the_decisions_own_second_answers``); two runs of
the unit live across the decision's opening answering as the base
(``test_two_window_runs_live_across_the_opening_answer_as_the_base``);
the leg's pick tied
to the record ``unit_outcome.blocked_row`` opens the decision from, over
the round's worlds (``test_the_leg_picks_the_record_the_row_opens_from``);
and a record that
does not parse stopping nothing — the unit's own decision record, another
run's record, the limited run's own record, a sibling step record of the
unit — beside a fresh ask and beside the re-ask, each as its twin on the
base (``test_damaged_records_stop_nothing``). To the round's list the pass
co-final-product-145-r2 adds: a stamp of a run record changed by hand to a
form the store's reader takes but the store never writes keeping the run
out of the window under both readings, the text's and the epochs', in the
round's own world and in the world of a later run
(``test_a_stamp_the_store_never_writes_stays_out_of_the_window``,
``test_a_stamp_the_store_never_writes_stays_out_in_the_second_world``), a
``start`` that is no string at all doing the same in every zone
(``test_a_start_that_is_no_string_is_no_window_run``), and the number
20261207 kept in the ended-stamp loop as a cell the gate keeps out (the
gate itself is held by the TypeError the number 20261206 raises in every
zone with the gate's isinstance taken out). The pass's second entry takes
the base's own reading of the two stamps beside the window: where the
base — 51ab7404, the unit's base,
the tree that holds the named leg, not the round's cut f2ccd35e — takes a
run the window does not, and that run holds a step record of the asker's
unit, the leg answers ``""`` at once — two runs live across the opening
with one stamp of one run damaged by hand answer as the base
(``test_two_window_runs_with_one_damaged_still_open``), and the
differential ``test_the_leg_answers_as_its_base_or_opens`` holds every
answer of the leg to the answer of the base 51ab7404 or ``""``. The
close-out's round co-final-product-234 holds the bail-out's own four
conditions — the boundary of its ended guard, its steps condition, its
non-empty start check and the boundary of its start guard — each by a
world of its own (``test_the_bail_outs_own_conditions_hold``).

The runs and the decisions of a world carry explicit stamps (the second is
the finest stamp the records carry): the run that met the limit began a
whole minute before the decision it opened, and every later world's run
begins a minute after the decisions before it — the order the records then
bear is the order the worlds mean.

Measured on the base at 2026-12-06 (commit f2ccd35e, the round's cut): the
repair's scenario answered ``state: opened`` with a new entry ``SP-002``;
the named entry ``SP-001`` stood unanswered.
"""

from __future__ import annotations

import json

import pytest

from tests.unit import _repo
from tests.unit import test_registers_spikes_support as sup
from tests.unit import story_ready
from tests.unit.test_registers_spikes_support import promised_registry  # noqa: F401
from tests.unit.test_spike_walled_open import set_wall
from vsdd.state import spikes as spikes_state
from vsdd.state import unit_outcome
from vsdd.state.cycles import cycle_open
from vsdd.state.decisions import decision_open, settle_decision
from vsdd.state.steps import steps_list
from vsdd.state.store import parse_time

pytest_plugins = ["tests.unit.team_mint_fixtures"]

pytestmark = pytest.mark.usefixtures("promised_registry")

QUESTION = "Does the fold hold?"
CYCLE = "c-1"
PO = "vsdd-factory:product-owner"
IMPL = "vsdd-factory:implementer"
REVIEWER = "vsdd-factory:code-reviewer"


def _project(root) -> None:
    """The real project with one open cycle: the decision's holder."""
    cycle_open(root, kind="product", title="the cycle", request="brief", id=CYCLE)


def _settled_open_spike(root, name: str, subject: str = "S-9.01",
                        cycle: str = CYCLE, opened: str = "2026-12-06T06:00:00Z",
                        settled: str = "2026-12-06T06:00:01Z") -> None:
    """The ``blocked`` decision of ``subject``'s unit, settled with
    ``open-spike name=<name>`` through the store the ``decide`` command
    fronts, at stamps the round's runs stand clear of."""
    decision_open(
        root, cycle=cycle, kind="blocked", packet="# blocked: the spike limit\n",
        subject=subject, reason="spike_limit", now=opened,
    )
    settle_decision(
        root, f"blocked.{subject}@{cycle}", "open-spike", [("name", name)],
        "the step needs one more spike", story_ready.SESSION, now=settled,
    )


def _blocked_step(root, key: str, question: str = QUESTION,
                  agent_type: str = IMPL, start: str = "2026-12-06T05:00:00Z") -> str:
    """A story run begun at ``start`` whose step record asks for a spike:
    the hook-written ``needs_spike`` record, through the real step store."""
    from vsdd.state import runs as runs_store

    run = runs_store.run_open(
        root, workflow="story", cycle="", session=story_ready.SESSION,
        request="the story runs", now=start,
    )
    sup.needs_spike_step(root, run["id"], key, question, agent_type=agent_type)
    return run["id"]


def _end_run(root, run_id: str, when: str = "2026-12-06T06:05:00Z") -> None:
    """The run that met the limit ends, as a run is that a later run of its
    scope replaces: it takes no step record any more, and the leg reads it
    as it stood when it ended."""
    from vsdd.state import runs as runs_store

    runs_store.run_end(root, run_id, now=when)


def _later_reask(root, key: str = "story/S-9.01/implement.1", question: str = QUESTION,
                 start: str = "2026-12-06T07:00:00Z", agent_type: str = IMPL,
                 agent: str = "a-runner"):
    """The story resumed in a later run: the step asks again there, through
    the real command — the asker's own run, live, is never the run the leg
    reads."""
    later = _blocked_step(root, key, question=question, agent_type=agent_type,
                          start=start)
    return _reask(root, later, key, agent=agent)


def _named_spike_open(root, name: str, question: str = QUESTION) -> dict:
    """The person's named spike: opened against a spike run through the real
    command — the entry's asker is ``spike``, the gap the finding names —
    and left open for the caller to close or to ask against."""
    run = sup.open_run(root, workflow="spike", request=question)
    env = sup.marker_for(root, cwd=root)
    code, opened = sup.spike(
        root, "spike", "open", "--name", name, "--run", run["id"], "--json",
        environ=env,
    )
    assert code == 0, opened
    return opened


def _named_spike_closed(root, tmp_path, name: str, question: str = QUESTION,
                        verdict: str = "confirmed") -> dict:
    """The person's named spike: opened against a spike run through the real
    command and closed with a verdict worth returning."""
    opened = _named_spike_open(root, name, question)
    final = tmp_path / f"finding-{name}.json"
    final.write_text(json.dumps(sup.finding(
        opened["entry"]["question"], verdict=verdict,
        answer=f"the answer of {name}", ledger_id=opened["ledger_id"],
    )))
    code2, closed = sup.spike(
        root, "spike", "close", "--name", name, "--json-file", str(final),
        "--json", environ=sup.marker_for(root, cwd=root),
    )
    assert code2 == 0, closed
    return closed


def _reask(root, run_id: str, key: str, agent: str = "a-runner"):
    """The story resumed: the step asks its stored question again, through
    the real command."""
    env = sup.marker_for(root, agent_id=agent, cwd=root)
    return sup.spike(
        root, "spike", "open", "--run", run_id, "--step", key, "--json",
        environ=env,
    )


def test_reask_answers_from_the_requested_named_spike(tmp_path):
    """The repair: the story step's re-ask — asked in a later run, the run
    that met the limit ended — after the person closed the named spike its
    own unit's decision requested is answered from that spike's finding —
    ``cached``, the named entry's ledger id, no second entry."""
    root = _repo.make_project(tmp_path)
    _project(root)
    key = "story/S-9.01/implement.1"
    run_id = _blocked_step(root, key, start="2026-12-06T05:00:00Z")
    _settled_open_spike(root, "cache")
    closed = _named_spike_closed(root, tmp_path, "cache")
    _end_run(root, run_id)
    code, answered = _later_reask(root)
    assert code == 0, answered
    assert answered["state"] == "cached"
    assert answered["ledger_id"] == closed["entry"]["id"]
    assert answered["entry"] is None
    assert answered["finding"]["cached"] is True
    assert answered["finding"]["verdict"] == "confirmed"
    assert answered["finding"]["answer"] == "the answer of cache"


def test_no_other_spike_answers(tmp_path):
    """The bound: an unclosed spike answers nothing; a named spike another
    unit's decision requested answers that unit's step and not ours; and the
    re-ask is answered only while it carries the question the unit's own
    ``needs_spike`` record carried when the limit met — the person's spike
    itself may have asked something else. Each world asks its own question
    in a later run, so a world's fresh entry never stands in the next
    world's way."""
    root = _repo.make_project(tmp_path)
    _project(root)
    # World 1: our unit's own decision requests an unclosed spike, opened
    # and left without a verdict — no finding stands, so nothing answers
    # and the re-ask opens a new entry.
    our_key = "story/S-9.01/implement.1"
    our_run = _blocked_step(root, our_key, question="Question one?",
                            start="2026-12-06T05:00:00Z")
    _settled_open_spike(root, "unfinished")
    _named_spike_open(root, "unfinished")
    _end_run(root, our_run)
    code, waiting = _later_reask(root, question="Question one?")
    assert code == 0 and waiting["state"] == "opened", waiting
    assert waiting["entry"]["name"] == ""
    # World 2: another unit's decision requested "theirs". Their step's
    # re-ask is answered by it; ours is not, ours requests nothing.
    _settled_open_spike(root, "theirs", subject="S-9.02",
                        opened="2026-12-06T07:00:00Z",
                        settled="2026-12-06T07:00:01Z")
    _named_spike_closed(root, tmp_path, "theirs", question="What breaks at scale?")
    their_key = "story/S-9.02/verify.1"
    their_run = _blocked_step(root, their_key, question="What breaks at scale?",
                              start="2026-12-06T06:30:00Z")
    _end_run(root, their_run, when="2026-12-06T07:05:00Z")
    code2, theirs = _later_reask(root, key=their_key, question="What breaks at scale?",
                                 start="2026-12-06T07:30:00Z")
    assert code2 == 0 and theirs["state"] == "cached", theirs
    assert theirs["finding"]["answer"] == "the answer of theirs"
    our_other_key = "story/S-9.01/verify.1"
    our_other_run = _blocked_step(root, our_other_key, question="Question two?",
                                  start="2026-12-06T08:00:00Z")
    _end_run(root, our_other_run, when="2026-12-06T08:05:00Z")
    code3, ours = _later_reask(root, key=our_other_key, question="Question two?",
                               start="2026-12-06T08:30:00Z")
    assert code3 == 0 and ours["state"] == "opened", ours
    assert ours["entry"]["name"] == ""
    assert ours["ledger_id"] != theirs["ledger_id"]
    # World 3: the re-ask carries the question the unit's ``needs_spike``
    # record carried when the limit met — audit.1 asks its own question, so
    # the decision's spike does not answer it and the base answers by
    # opening. The person's spike's own question is no part of the link:
    # it was closed with "A different question entirely".
    _settled_open_spike(root, "ours", opened="2026-12-06T09:00:00Z",
                        settled="2026-12-06T09:00:01Z")
    _named_spike_closed(root, tmp_path, "ours", question="A different question entirely")
    our_third_key = "story/S-9.01/audit.1"
    our_third_run = _blocked_step(root, our_third_key, question="Question three?",
                                  start="2026-12-06T10:00:00Z")
    _end_run(root, our_third_run, when="2026-12-06T10:05:00Z")
    code4, answered = _later_reask(root, key=our_third_key, question="Question three?",
                                   start="2026-12-06T10:30:00Z")
    assert code4 == 0 and answered["state"] == "opened", answered
    assert answered["entry"]["name"] == ""
    # World 4: two settled decisions name two spikes, the newest-settled one
    # open and the older one closed: the closed one answers, because the
    # open one is passed by — the leg's walk does not stop at the entry
    # whose finding does not stand yet.
    from tests.unit.state_fixtures import open_cycle as open_second_cycle

    our_fourth_key = "story/S-9.01/check.1"
    our_fourth_run = _blocked_step(root, our_fourth_key, question=QUESTION,
                                   agent_type=PO, start="2026-12-06T11:00:00Z")
    _settled_open_spike(root, "older-closed", cycle=CYCLE,
                        opened="2026-12-06T11:30:00Z",
                        settled="2026-12-06T11:30:01Z")
    _named_spike_closed(root, tmp_path, "older-closed", question=QUESTION,
                        verdict="answered")
    _end_run(root, our_fourth_run, when="2026-12-06T11:35:00Z")
    open_second_cycle(root, "c-2")
    fifth_run = _blocked_step(root, our_fourth_key, question=QUESTION,
                              agent_type=PO, start="2026-12-06T12:00:00Z")
    _settled_open_spike(root, "newest-open", cycle="c-2",
                        opened="2026-12-06T12:30:00Z",
                        settled="2026-12-06T12:30:01Z")
    _named_spike_open(root, "newest-open")
    _end_run(root, fifth_run, when="2026-12-06T12:35:00Z")
    code5, fourth = _later_reask(root, key=our_fourth_key, question=QUESTION,
                                 agent_type=PO, start="2026-12-06T13:00:00Z")
    assert code5 == 0 and fourth["state"] == "cached", fourth
    assert fourth["finding"]["answer"] == "the answer of older-closed"
    assert fourth["finding"]["verdict"] == "answered"


def test_only_the_units_reask_is_answered(tmp_path):
    """The ruling's bound: only the re-ask — a step of the unit asking the
    question the unit's ``needs_spike`` record carried when the limit met —
    is answered from the named spike. Another step with another question, a
    later run with another question, and a step of another unit sharing the
    subject open a fresh experiment, as on the base; another step of the
    unit asking the same question in a later run is answered (the cache is
    by unit and by the question's hash, the step's name no part of it); a
    refuted verdict of the requested spike is one worth returning."""
    root = _repo.make_project(tmp_path)
    _project(root)
    key = "story/S-9.01/implement.1"
    first_run = _blocked_step(root, key, question=QUESTION,
                              start="2026-12-06T05:00:00Z")
    _settled_open_spike(root, "fold")
    confirmed = _named_spike_closed(root, tmp_path, "fold", question=QUESTION)
    _end_run(root, first_run)
    # the re-ask itself: the same step, the recorded question, a later run
    code, answered = _later_reask(root, question=QUESTION)
    assert code == 0 and answered["state"] == "cached", answered
    assert answered["ledger_id"] == confirmed["entry"]["id"]
    # another step of the unit, another question
    other_key = "story/S-9.01/verify.1"
    other_run = _blocked_step(root, other_key, question="Does the index survive a restart?",
                              start="2026-12-06T07:00:00Z")
    _end_run(root, other_run, when="2026-12-06T07:05:00Z")
    code2, opened2 = _later_reask(root, key=other_key,
                                  question="Does the index survive a restart?",
                                  start="2026-12-06T07:30:00Z")
    assert code2 == 0 and opened2["state"] == "opened", opened2
    assert opened2["entry"]["name"] == ""
    # a later run of the same step, another question
    later_run = _blocked_step(root, key, question="Is the migration reversible?",
                              start="2026-12-06T08:00:00Z")
    _end_run(root, later_run, when="2026-12-06T08:05:00Z")
    code3, opened3 = _later_reask(root, question="Is the migration reversible?",
                                  start="2026-12-06T08:30:00Z")
    assert code3 == 0 and opened3["state"] == "opened", opened3
    # a step of another unit by unit_of, same subject, the recorded
    # question: the decision id carries no workflow, the run records do
    other_unit_key = "feature/S-9.01/implement.1"
    other_unit_run = _blocked_step(root, other_unit_key, question=QUESTION,
                                   start="2026-12-06T09:00:00Z")
    _end_run(root, other_unit_run, when="2026-12-06T09:05:00Z")
    code4, opened4 = _later_reask(root, key=other_unit_key, question=QUESTION,
                                  start="2026-12-06T09:30:00Z")
    assert code4 == 0 and opened4["state"] == "opened", opened4
    # another step of the unit, the same question, a later run: answered,
    # for the cache is by unit and by the question's hash, the step's name
    # no part of it
    same_key = "story/S-9.01/verify.1"
    same_run = _blocked_step(root, same_key, question=QUESTION,
                             start="2026-12-06T09:40:00Z")
    _end_run(root, same_run, when="2026-12-06T09:45:00Z")
    code4b, same_q = _later_reask(root, key=same_key, question=QUESTION,
                                  start="2026-12-06T09:50:00Z")
    assert code4b == 0 and same_q["state"] == "cached", same_q
    assert same_q["ledger_id"] == confirmed["entry"]["id"]
    assert same_q["finding"]["answer"] == "the answer of fold"
    # a refuted verdict is one worth returning: the unit's newest ended run
    # before the second decision carries the recorded question again, and
    # the step's re-ask carries the refusal.
    from tests.unit.state_fixtures import open_cycle as open_second_cycle

    open_second_cycle(root, "c-2")
    tenth_run = _blocked_step(root, key, question=QUESTION,
                              start="2026-12-06T10:00:00Z")
    _settled_open_spike(root, "fold-two", cycle="c-2",
                        opened="2026-12-06T11:00:00Z",
                        settled="2026-12-06T11:00:01Z")
    _named_spike_closed(root, tmp_path, "fold-two", question=QUESTION,
                        verdict="refuted")
    _end_run(root, tenth_run, when="2026-12-06T11:05:00Z")
    code5, refuted = _later_reask(root, question=QUESTION,
                                  start="2026-12-06T12:30:00Z")
    assert code5 == 0 and refuted["state"] == "cached", refuted
    assert refuted["finding"]["verdict"] == "refuted"
    assert refuted["finding"]["answer"] == "the answer of fold-two"


def test_walled_named_spike_answers_a_reader_only(tmp_path):
    """The same walls as every cached answer: a walled named spike's finding
    reaches a re-asking step only when every type of the step may read
    ``holdout``. Each re-ask comes from a later run."""
    root = _repo.make_project(tmp_path)
    _project(root)
    set_wall(root, False)  # the arrangement test_spike_walled_open measures:
    # the named entry lands at the walled place, whichever wall key lays it
    key = "story/S-9.01/check.1"
    reader_run = _blocked_step(root, key, agent_type=PO,
                               start="2026-12-06T05:00:00Z")
    _settled_open_spike(root, "walled-one")
    closed = _named_spike_closed(root, tmp_path, "walled-one")
    assert closed["entry"]["path"].startswith(".factory/holdout/")
    _end_run(root, reader_run)
    code, answered = _later_reask(root, key=key, agent_type=PO)
    assert code == 0 and answered["state"] == "cached", answered
    assert answered["finding"]["answer"] == "the answer of walled-one"
    # The implementer's type may not read holdout: the walled finding is not
    # given, a fresh public experiment opens instead.
    other = "What does the walled probe miss?"
    impl_key = "story/S-9.01/implement.1"
    impl_run = _blocked_step(root, impl_key, question=other, agent_type=IMPL,
                             start="2026-12-06T07:00:00Z")
    _settled_open_spike(root, "walled-two", opened="2026-12-06T08:00:00Z",
                        settled="2026-12-06T08:00:01Z")
    _named_spike_closed(root, tmp_path, "walled-two", question=other)
    _end_run(root, impl_run, when="2026-12-06T08:05:00Z")
    code2, public = _later_reask(root, key=impl_key, question=other,
                                 start="2026-12-06T08:30:00Z")
    assert code2 == 0 and public["state"] == "opened", public
    assert public["entry"]["path"].startswith(".factory/spikes/")
    # The code-reviewer's row denies classes the named entry's read_deny
    # does not hold: with the wall on, the named spike opens public and the
    # walled check passes the entry on, so the covers rule is the guard that
    # refuses it — a fresh experiment opens. Its own round's decision
    # carries the link, so the base loop — no recorded entry of the
    # question stands — never answers before the named leg does.
    reviewer_key = "story/S-9.01/check.1"
    reviewer_question = "Who reviews the wall?"
    reviewer_run = _blocked_step(root, reviewer_key, question=reviewer_question,
                                 agent_type=REVIEWER,
                                 start="2026-12-06T09:00:00Z")
    set_wall(root, True)
    _settled_open_spike(root, "public-one", opened="2026-12-06T10:00:00Z",
                        settled="2026-12-06T10:00:01Z")
    opened_public = _named_spike_closed(root, tmp_path, "public-one",
                                        question=reviewer_question)
    assert opened_public["entry"]["path"].startswith(".factory/spikes/")
    _end_run(root, reviewer_run, when="2026-12-06T10:05:00Z")
    code3, covered = _later_reask(root, key=reviewer_key, question=reviewer_question,
                                  agent_type=REVIEWER, start="2026-12-06T10:30:00Z")
    assert code3 == 0 and covered["state"] == "opened", covered
    assert covered["entry"]["name"] == ""


def test_newest_settled_name_and_newest_entry_answer(tmp_path):
    """Two settled rounds of the unit's decision id in two cycles, two
    closed entries of the newest name: the newest-settled name's newest
    entry answers the re-ask from the later run."""
    root = _repo.make_project(tmp_path)
    _project(root)
    key = "story/S-9.01/implement.1"
    run_id = _blocked_step(root, key, question=QUESTION,
                           start="2026-12-06T05:00:00Z")
    _settled_open_spike(root, "first")
    _named_spike_closed(root, tmp_path, "first", question=QUESTION)
    from tests.unit.state_fixtures import open_cycle as open_second_cycle

    open_second_cycle(root, "c-2")
    _settled_open_spike(root, "second", cycle="c-2",
                        opened="2026-12-06T07:00:00Z",
                        settled="2026-12-06T07:00:01Z")
    _named_spike_closed(root, tmp_path, "second", question=QUESTION)
    newest = _named_spike_closed(root, tmp_path, "second", question=QUESTION)
    _end_run(root, run_id, when="2026-12-06T07:05:00Z")
    code, answered = _later_reask(root, start="2026-12-06T08:00:00Z")
    assert code == 0 and answered["state"] == "cached", answered
    assert answered["ledger_id"] == newest["entry"]["id"]


def test_a_corrupt_sibling_decision_stops_nothing(tmp_path):
    """A record of another unit that does not parse is no stop for a fresh
    ask: only the asker's own unit's decision record is read, the ask opens
    as on the base — and the unit's own re-ask is still answered from the
    requested spike beside that damaged neighbour."""
    root = _repo.make_project(tmp_path)
    _project(root)
    key = "story/S-9.01/implement.1"
    run_id = _blocked_step(root, key, question=QUESTION)
    corrupt = root / ".factory" / "cycles" / CYCLE / "decisions" / "blocked.S-7.01.json"
    corrupt.parent.mkdir(parents=True, exist_ok=True)
    corrupt.write_text("{ not json")
    code, opened = _reask(root, run_id, key, agent="a-first")
    assert code == 0 and opened["state"] == "opened", opened
    assert opened["entry"]["name"] == ""
    # And with the unit's own decision settled and the spike closed, the
    # re-ask from a later run is answered from it: the sibling's damaged
    # record stands beside it unread.
    _settled_open_spike(root, "cache", opened="2026-12-06T06:00:00Z",
                        settled="2026-12-06T06:00:01Z")
    _named_spike_closed(root, tmp_path, "cache", question=QUESTION)
    _end_run(root, run_id)
    code2, answered = _later_reask(root, start="2026-12-06T07:00:00Z")
    assert code2 == 0 and answered["state"] == "cached", answered
    assert answered["finding"]["answer"] == "the answer of cache"


def test_team_mint_answers_the_requested_spike_too(mint_pair, tmp_path):
    """Team use: the named spike a person closed on clone A is pushed, and
    clone B's step's re-ask — B's ledger still behind, its decision record
    already synced — is answered from it by the mint's own re-decision,
    which consults the cache on a create row as the locked block does. The
    clone's limited run ends, and the re-ask runs from a later run of the
    clone."""
    ns = mint_pair
    root = ns.origin
    _settled_open_spike(root, "remote", opened="2030-01-01T06:00:00Z",
                        settled="2030-01-01T06:00:01Z")
    from vsdd.state.sync import sync as run_sync

    assert run_sync(root, "sync")["state"] == "synced"
    assert run_sync(ns.clone, "sync")["state"] == "synced"
    _named_spike_closed(root, tmp_path, "remote", question=QUESTION)
    assert run_sync(root, "sync")["state"] == "synced"
    # Clone B's ledger is behind by the closed entry: the limited run ends,
    # and the re-ask runs through the mint from a later run, where the
    # mint's fetch is where the named spike's finding answers.
    clone_run = _blocked_step(ns.clone, "story/S-9.01/implement.1",
                              question=QUESTION, start="2029-12-31T05:00:00Z")
    _end_run(ns.clone, clone_run, when="2030-01-01T06:05:00Z")
    later = _blocked_step(ns.clone, "story/S-9.01/implement.1", question=QUESTION,
                          start="2030-01-02T05:00:00Z")
    code, answered = _reask(ns.clone, later, "story/S-9.01/implement.1")
    assert code == 0 and answered["state"] == "cached", answered
    assert answered["finding"]["answer"] == "the answer of remote"
    assert answered["finding"]["verdict"] == "confirmed"


# ------------------------------------------------------- the run the leg reads


def test_a_wave_run_holding_the_records_answers(tmp_path):
    """The limit met under a WAVE's run — the story is a child, its step
    records stand under the parent's run, whose record reads workflow
    ``wave`` — and the re-ask asked in a later wave run: answered from the
    requested spike. The run record's workflow is no part of the pick."""
    root = _repo.make_project(tmp_path)
    _project(root)
    key = "story/S-9.01/implement.1"
    from vsdd.state import runs as runs_store

    wave = runs_store.run_open(
        root, workflow="wave", cycle="", session=story_ready.SESSION,
        request="the wave runs", stories=["S-9.01", "S-9.02"],
        now="2026-12-06T05:00:00Z",
    )["id"]
    sup.needs_spike_step(root, wave, key, QUESTION)
    _settled_open_spike(root, "fold")
    closed = _named_spike_closed(root, tmp_path, "fold", question=QUESTION)
    _end_run(root, wave)
    later = runs_store.run_open(
        root, workflow="wave", cycle="", session=story_ready.SESSION,
        request="the wave runs again", stories=["S-9.01", "S-9.02"],
        now="2026-12-06T07:00:00Z",
    )["id"]
    sup.needs_spike_step(root, later, key, QUESTION)
    code, answered = _reask(root, later, key)
    assert code == 0 and answered["state"] == "cached", answered
    assert answered["ledger_id"] == closed["entry"]["id"]
    assert answered["finding"]["answer"] == "the answer of fold"


def test_a_maintain_run_holding_the_records_answers(tmp_path):
    """The limit met under a MAINTAIN run's fix story, the re-ask asked in a
    later maintain run: answered from the requested spike."""
    root = _repo.make_project(tmp_path)
    _project(root)
    key = "story/S-9.01/implement.1"
    from vsdd.state import runs as runs_store

    first = runs_store.run_open(
        root, workflow="maintain", cycle="", session=story_ready.SESSION,
        request="the maintain run", now="2026-12-06T05:00:00Z",
    )["id"]
    sup.needs_spike_step(root, first, key, QUESTION)
    _settled_open_spike(root, "fold")
    closed = _named_spike_closed(root, tmp_path, "fold", question=QUESTION)
    _end_run(root, first)
    later = runs_store.run_open(
        root, workflow="maintain", cycle="", session=story_ready.SESSION,
        request="the maintain run again", now="2026-12-06T07:00:00Z",
    )["id"]
    sup.needs_spike_step(root, later, key, QUESTION)
    code, answered = _reask(root, later, key)
    assert code == 0 and answered["state"] == "cached", answered
    assert answered["ledger_id"] == closed["entry"]["id"]
    assert answered["finding"]["answer"] == "the answer of fold"


def test_a_waves_limit_reasked_from_a_story_run(tmp_path):
    """The limit met under a wave's run, the re-ask asked from a STORY run
    (the workflow of the asker's step key picks the records, the workflow
    of the run record that holds them does not): answered."""
    root = _repo.make_project(tmp_path)
    _project(root)
    key = "story/S-9.01/implement.1"
    from vsdd.state import runs as runs_store

    wave = runs_store.run_open(
        root, workflow="wave", cycle="", session=story_ready.SESSION,
        request="the wave runs", stories=["S-9.01"],
        now="2026-12-06T05:00:00Z",
    )["id"]
    sup.needs_spike_step(root, wave, key, QUESTION)
    _settled_open_spike(root, "fold")
    closed = _named_spike_closed(root, tmp_path, "fold", question=QUESTION)
    _end_run(root, wave)
    code, answered = _later_reask(root)
    assert code == 0 and answered["state"] == "cached", answered
    assert answered["ledger_id"] == closed["entry"]["id"]
    assert answered["finding"]["answer"] == "the answer of fold"


def test_another_storys_run_between_limit_and_decision(tmp_path):
    """Another story's run that began after the limit and before the
    decision hides nothing: the walk takes the newest ended run that holds
    a record of the ASKER's unit, not the newest run of any subject. The
    other story's run ended inside the window — at or after the decision's
    ``opened`` stamp — and holds no record of the asker's unit, so the walk
    passes over it and reads the run that met the limit."""
    root = _repo.make_project(tmp_path)
    _project(root)
    key = "story/S-9.01/implement.1"
    first = _blocked_step(root, key, question=QUESTION,
                          start="2026-12-06T05:00:00Z")
    other = _blocked_step(root, "story/S-9.02/implement.1",
                          question="Another story's question?",
                          start="2026-12-06T05:30:00Z")
    _settled_open_spike(root, "fold")
    closed = _named_spike_closed(root, tmp_path, "fold", question=QUESTION)
    _end_run(root, other, when="2026-12-06T06:06:00Z")
    _end_run(root, first, when="2026-12-06T06:05:00Z")
    code, answered = _later_reask(root)
    assert code == 0 and answered["state"] == "cached", answered
    assert answered["ledger_id"] == closed["entry"]["id"]
    assert answered["finding"]["answer"] == "the answer of fold"


def test_three_attempts_and_the_decision_from_the_third(tmp_path):
    """Ordinary use, ``per_step`` 2: the step that meets the limit stores
    ``needs_spike`` at attempts 1, 2 and 3, and the decision is opened from
    the third. The finals filter keeps the highest attempt of each step
    name, so the re-ask of attempt 3's question in a later run is answered;
    a later ask of attempt 1's question, which the record carried when the
    limit did not meet, is not — it opens as on the base."""
    root = _repo.make_project(tmp_path)
    _project(root)
    from vsdd.state import runs as runs_store

    run_id = runs_store.run_open(
        root, workflow="story", cycle="", session=story_ready.SESSION,
        request="the story runs", now="2026-12-06T05:00:00Z",
    )["id"]
    sup.needs_spike_step(root, run_id, "story/S-9.01/implement.1", "First question?")
    sup.needs_spike_step(root, run_id, "story/S-9.01/implement.2", "Second question?")
    sup.needs_spike_step(root, run_id, "story/S-9.01/implement.3", QUESTION)
    _settled_open_spike(root, "fold")
    closed = _named_spike_closed(root, tmp_path, "fold", question=QUESTION)
    _end_run(root, run_id)
    code, answered = _later_reask(root, question=QUESTION)
    assert code == 0 and answered["state"] == "cached", answered
    assert answered["ledger_id"] == closed["entry"]["id"]
    assert answered["finding"]["answer"] == "the answer of fold"
    # a later ask of attempt 1's question: no record of the unit carried it
    # when the limit met, so the base answers by opening
    code2, opened2 = _later_reask(root, question="First question?",
                                  start="2026-12-06T08:00:00Z")
    assert code2 == 0 and opened2["state"] == "opened", opened2
    assert opened2["entry"]["name"] == ""


# ------------------------------------------- the asks inside the limited run


def test_the_ask_inside_the_limited_run_is_as_the_base(tmp_path):
    """The asker's own run is live and is never the run the leg reads: an
    ask inside the very run that met the limit, a later attempt stored
    there after the decision, and a step whose name sorts before stored
    there, are each answered as on the base — a fresh entry opens."""
    root = _repo.make_project(tmp_path)
    _project(root)
    key = "story/S-9.01/implement.1"
    run_id = _blocked_step(root, key, start="2026-12-06T05:00:00Z")
    _settled_open_spike(root, "cache")
    _named_spike_closed(root, tmp_path, "cache")
    # the limited run's own ask (the asker's own run)
    code, own = _reask(root, run_id, key)
    assert code == 0 and own["state"] == "opened", own
    assert own["entry"]["name"] == ""
    # a later attempt stored in the limited run after the decision, another
    # question: the record stored there later answers no other question
    sup.needs_spike_step(root, run_id, "story/S-9.01/implement.2",
                         "A brand new question?")
    code2, later = _reask(root, run_id, "story/S-9.01/implement.2")
    assert code2 == 0 and later["state"] == "opened", later
    assert later["entry"]["name"] == ""
    # a step whose name sorts before, stored there after the decision
    sup.needs_spike_step(root, run_id, "story/S-9.01/audit.1",
                         "A brand new question?")
    code3, audit = _reask(root, run_id, "story/S-9.01/audit.1")
    assert code3 == 0 and audit["state"] == "opened", audit
    assert audit["entry"]["name"] == ""


def test_at_the_per_run_limit_the_refusal_stands(tmp_path):
    """At the ``per_run`` limit another question in the limited run meets
    the refusal the base sells: the limit refuses ``spike_limit`` where a
    wider cache would answer from the named spike."""
    root = _repo.make_project(tmp_path)
    _project(root)
    _repo.set_keys(root, "spikes", per_run=1)
    from vsdd.state import runs as runs_store

    run_id = runs_store.run_open(
        root, workflow="story", cycle="", session=story_ready.SESSION,
        request="the story runs", now="2026-12-06T05:00:00Z",
    )["id"]
    sup.needs_spike_step(root, run_id, "story/S-9.01/implement.1", "Warm up?")
    code, first = _reask(root, run_id, "story/S-9.01/implement.1")
    assert code == 0, first  # the one entry the limit admits
    sup.needs_spike_step(root, run_id, "story/S-9.01/implement.2", QUESTION)
    _settled_open_spike(root, "fold")
    _named_spike_closed(root, tmp_path, "fold", question=QUESTION)
    sup.needs_spike_step(root, run_id, "story/S-9.01/implement.3",
                         "Another question at the limit?")
    code2, refused = _reask(root, run_id, "story/S-9.01/implement.3")
    assert code2 == 1 and refused["reason"] == "spike_limit", refused
    assert refused["state"] == "refused"


def test_a_limited_run_never_ended_is_as_the_base(tmp_path):
    """A unit whose limited run never ended is answered as on the base: the
    leg reads only runs that have ended, so the re-ask in a later run opens
    a fresh entry."""
    root = _repo.make_project(tmp_path)
    _project(root)
    _blocked_step(root, "story/S-9.01/implement.1",
                  start="2026-12-06T05:00:00Z")
    _settled_open_spike(root, "cache")
    _named_spike_closed(root, tmp_path, "cache")
    code, answered = _later_reask(root)
    assert code == 0 and answered["state"] == "opened", answered
    assert answered["entry"]["name"] == ""


# ------------------------------------------------- records that do not parse


def test_damaged_records_stop_nothing(tmp_path):
    """The named leg never raises and never answers on what it cannot read:
    for each reader of the leg one damaged record beside a fresh ask and
    beside the re-ask, each answering as its twin on the base — the unit's
    own decision record, another run's record, the limited run's own
    record, a sibling step record of the unit in the limited run."""
    # the unit's OWN decision record: a fresh ask opens as on the base
    root = _repo.make_project(tmp_path / "own-fresh")
    _project(root)
    own = _blocked_step(root, "story/S-9.01/implement.1")
    decision = root / ".factory" / "cycles" / CYCLE / "decisions" / "blocked.S-9.01.json"
    decision.parent.mkdir(parents=True, exist_ok=True)
    decision.write_text("{ not json")
    code, fresh = _reask(root, own, "story/S-9.01/implement.1", agent="a-first")
    assert code == 0 and fresh["state"] == "opened", fresh
    assert fresh["entry"]["name"] == ""
    # ... and beside the re-ask: the leg answers nothing, the ask opens
    root = _repo.make_project(tmp_path / "own-reask")
    _project(root)
    own2 = _blocked_step(root, "story/S-9.01/implement.1")
    _settled_open_spike(root, "cache")
    _named_spike_closed(root, tmp_path, "cache")
    _end_run(root, own2)
    decision2 = root / ".factory" / "cycles" / CYCLE / "decisions" / "blocked.S-9.01.json"
    decision2.write_text("{ not json")
    code2, reasked = _later_reask(root, start="2026-12-06T07:00:00Z")
    assert code2 == 0 and reasked["state"] == "opened", reasked
    assert reasked["entry"]["name"] == ""

    # another run's record: the re-ask and another question both open
    root = _repo.make_project(tmp_path / "other-run")
    _project(root)
    limited = _blocked_step(root, "story/S-9.01/implement.1")
    _settled_open_spike(root, "cache")
    _named_spike_closed(root, tmp_path, "cache")
    _end_run(root, limited)
    broken = root / ".factory" / "local" / "runs" / "R-zz-broken"
    broken.mkdir(parents=True, exist_ok=True)
    (broken / "run.json").write_text("{ not json")
    code3, reasked2 = _later_reask(root, start="2026-12-06T07:00:00Z")
    assert code3 == 0 and reasked2["state"] == "opened", reasked2
    assert reasked2["entry"]["name"] == ""
    code4, other = _later_reask(root, question="Another question entirely?",
                                start="2026-12-06T08:00:00Z")
    assert code4 == 0 and other["state"] == "opened", other
    assert other["entry"]["name"] == ""

    # the limited run's own record: the re-ask in a later run opens
    root = _repo.make_project(tmp_path / "limited-run")
    _project(root)
    limited2 = _blocked_step(root, "story/S-9.01/implement.1")
    _settled_open_spike(root, "cache")
    _named_spike_closed(root, tmp_path, "cache")
    (root / ".factory" / "local" / "runs" / limited2 / "run.json").write_text(
        "{ not json"
    )
    code5, reasked3 = _later_reask(root, start="2026-12-06T07:00:00Z")
    assert code5 == 0 and reasked3["state"] == "opened", reasked3
    assert reasked3["entry"]["name"] == ""

    # a sibling step record of the unit in the limited run: the re-ask and
    # another question in a later run both open
    root = _repo.make_project(tmp_path / "sibling-step")
    _project(root)
    limited3 = _blocked_step(root, "story/S-9.01/implement.1")
    _settled_open_spike(root, "cache")
    _named_spike_closed(root, tmp_path, "cache")
    _end_run(root, limited3)
    sibling = list((root / ".factory" / "local" / "runs" / limited3).rglob(
        "implement.1*.json"
    ))[0].parent / "verify.1.json"
    sibling.write_text("{ not json")
    code6, reasked4 = _later_reask(root, start="2026-12-06T07:00:00Z")
    assert code6 == 0 and reasked4["state"] == "opened", reasked4
    assert reasked4["entry"]["name"] == ""
    later_run = _blocked_step(root, "story/S-9.01/audit.1",
                              question="Another question entirely?",
                              start="2026-12-06T08:00:00Z")
    code7, other2 = _reask(root, later_run, "story/S-9.01/audit.1")
    assert code7 == 0 and other2["state"] == "opened", other2
    assert other2["entry"]["name"] == ""


def test_two_decisions_name_two_spikes(tmp_path):
    """Two decisions of the unit in two cycles name two spikes: each
    question the unit's records carried when its limit met is answered from
    its own named spike in a later run."""
    root = _repo.make_project(tmp_path)
    _project(root)
    key = "story/S-9.01/implement.1"
    one = _blocked_step(root, key, question="Question one?",
                        start="2026-12-06T05:00:00Z")
    _settled_open_spike(root, "first")
    _named_spike_closed(root, tmp_path, "first", question="Question one?")
    _end_run(root, one)
    from tests.unit.state_fixtures import open_cycle as open_second_cycle

    open_second_cycle(root, "c-2")
    two = _blocked_step(root, key, question="Question two?",
                        start="2026-12-06T06:30:00Z")
    _settled_open_spike(root, "second", cycle="c-2",
                        opened="2026-12-06T07:00:00Z",
                        settled="2026-12-06T07:00:01Z")
    _named_spike_closed(root, tmp_path, "second", question="Question two?")
    _end_run(root, two, when="2026-12-06T07:05:00Z")
    code, first = _later_reask(root, question="Question one?",
                               start="2026-12-06T08:00:00Z")
    assert code == 0 and first["state"] == "cached", first
    assert first["finding"]["answer"] == "the answer of first"
    code2, second = _later_reask(root, question="Question two?",
                                 start="2026-12-06T09:00:00Z")
    assert code2 == 0 and second["state"] == "cached", second
    assert second["finding"]["answer"] == "the answer of second"


def test_a_later_run_of_the_unit_does_not_move_the_pick(tmp_path):
    """A run of the unit that began AFTER the decision, held a different
    question and ended does not stand in for the run that met the limit:
    the walk reads only runs that began before the decision's ``opened``
    stamp, so the limited question is still answered, and the later
    record's own question is not the limited question — it opens."""
    root = _repo.make_project(tmp_path)
    _project(root)
    key = "story/S-9.01/implement.1"
    limited = _blocked_step(root, key, question=QUESTION,
                            start="2026-12-06T05:00:00Z")
    _settled_open_spike(root, "fold")
    closed = _named_spike_closed(root, tmp_path, "fold", question=QUESTION)
    _end_run(root, limited)
    # the story resumes, meets the limit again, and that run ends too
    later = _blocked_step(root, key, question="Is the migration reversible?",
                          start="2026-12-06T07:00:00Z")
    _end_run(root, later, when="2026-12-06T07:05:00Z")
    # the limited question is still the decision's: answered
    code, answered = _later_reask(root, question=QUESTION,
                                  start="2026-12-06T08:00:00Z")
    assert code == 0 and answered["state"] == "cached", answered
    assert answered["ledger_id"] == closed["entry"]["id"]
    assert answered["finding"]["answer"] == "the answer of fold"
    # the later record's own question was no record of the unit when the
    # limit met: it opens, as on the base
    code2, opened2 = _later_reask(root, question="Is the migration reversible?",
                                  start="2026-12-06T09:00:00Z")
    assert code2 == 0 and opened2["state"] == "opened", opened2
    assert opened2["entry"]["name"] == ""


def test_an_ended_before_the_decision_run_never_stands_in(tmp_path):
    """The window of the run the leg reads is the run that met the limit's
    own: the decision is opened inside that run, and the run is ended at or
    after the decision's ``opened`` stamp. A run of the unit that ended
    before the stamp — an older one whose own decision was settled retry,
    one with no decision of its own, a feature run of the same subject —
    never stands in for it, so a question only such a run's record carried
    opens as on the base; and behind a newer run that holds only a record
    that does not parse, the record that opened the decision is read."""
    # an older ended run held 'Question zero?', whose own decision was
    # settled retry; the run that met the limit never ends; the decision is
    # opened again and settled open-spike: 'Question zero?' opens
    root = _repo.make_project(tmp_path / "retry-then-fold")
    _project(root)
    first = _blocked_step(root, "story/S-9.01/implement.1",
                          question="Question zero?", start="2026-12-06T04:00:00Z")
    decision_open(root, cycle=CYCLE, kind="blocked",
                  packet="# blocked: the spike limit\n", subject="S-9.01",
                  reason="spike_limit", now="2026-12-06T04:20:00Z")
    settle_decision(root, f"blocked.S-9.01@{CYCLE}", "retry", [], "try again",
                    story_ready.SESSION, now="2026-12-06T04:25:00Z")
    _end_run(root, first, when="2026-12-06T04:30:00Z")
    _blocked_step(root, "story/S-9.01/implement.1", start="2026-12-06T05:00:00Z")
    _settled_open_spike(root, "fold")
    _named_spike_closed(root, tmp_path, "fold")
    code, opened = _later_reask(root, question="Question zero?",
                                start="2026-12-06T07:00:00Z")
    assert code == 0 and opened["state"] == "opened", opened
    assert opened["entry"]["name"] == ""
    # the same world without the first decision: the older ended run stands
    # down all the same
    root = _repo.make_project(tmp_path / "no-first-decision")
    _project(root)
    first = _blocked_step(root, "story/S-9.01/implement.1",
                          question="Question zero?", start="2026-12-06T04:00:00Z")
    _end_run(root, first, when="2026-12-06T04:30:00Z")
    _blocked_step(root, "story/S-9.01/implement.1", start="2026-12-06T05:00:00Z")
    _settled_open_spike(root, "fold")
    _named_spike_closed(root, tmp_path, "fold")
    code2, opened2 = _later_reask(root, question="Question zero?",
                                  start="2026-12-06T07:00:00Z")
    assert code2 == 0 and opened2["state"] == "opened", opened2
    assert opened2["entry"]["name"] == ""
    # a feature run of the same subject, ended before the decision, carried
    # the question too: the feature asker is answered as on the base — the
    # leg reads story records only, and the feature run is outside the
    # window besides
    root = _repo.make_project(tmp_path / "feature-run")
    _project(root)
    story = _blocked_step(root, "story/S-9.01/implement.1",
                          start="2026-12-06T05:00:00Z")
    feature = _blocked_step(root, "feature/S-9.01/implement.1",
                            start="2026-12-06T05:30:00Z")
    _end_run(root, feature, when="2026-12-06T05:45:00Z")
    _end_run(root, story, when="2026-12-06T06:05:00Z")
    _settled_open_spike(root, "fold")
    _named_spike_closed(root, tmp_path, "fold")
    code3, feature_ask = _later_reask(root, key="feature/S-9.01/implement.1",
                                      start="2026-12-06T07:00:00Z")
    assert code3 == 0 and feature_ask["state"] == "opened", feature_ask
    assert feature_ask["entry"]["name"] == ""
    # a newer run that ended before the decision and holds only a step
    # record that does not parse never shadows the limited run: behind it
    # the record that opened the decision is read, and the re-ask of its
    # question is answered from the named spike
    root = _repo.make_project(tmp_path / "newer-unreadable")
    _project(root)
    limited = _blocked_step(root, "story/S-9.01/implement.1",
                            start="2026-12-06T05:00:00Z")
    _settled_open_spike(root, "fold")
    closed = _named_spike_closed(root, tmp_path, "fold")
    _end_run(root, limited, when="2026-12-06T06:05:00Z")
    from vsdd.state import runs as runs_store

    newer = runs_store.run_open(
        root, workflow="story", cycle="", session=story_ready.SESSION,
        request="the newer run", now="2026-12-06T05:30:00Z",
    )["id"]
    corrupt = (root / ".factory" / "local" / "runs" / newer / "steps" / "story"
               / "S-9.01")
    corrupt.mkdir(parents=True, exist_ok=True)
    (corrupt / "verify.1.json").write_text("{ not json")
    _end_run(root, newer, when="2026-12-06T05:45:00Z")
    code4, answered = _later_reask(root, start="2026-12-06T07:00:00Z")
    assert code4 == 0 and answered["state"] == "cached", answered
    assert answered["ledger_id"] == closed["entry"]["id"]
    assert answered["finding"]["answer"] == "the answer of fold"


def test_a_clone_runs_own_old_record_stands_down(mint_pair, tmp_path):
    """Team use, the clone's own older run: the limit is met on the origin,
    the decision settled there and the closed named spike synced, and the
    clone's own run from the day before — ended long before the decision's
    ``opened`` stamp — carried another question. Run records are
    clone-local, so the clone reads no run of the origin, and its own old
    run is outside the window: the other question opens as on the base."""
    ns = mint_pair
    root = ns.origin
    origin_run = _blocked_step(root, "story/S-9.01/implement.1",
                               question=QUESTION, start="2030-01-01T05:00:00Z")
    _end_run(root, origin_run, when="2030-01-01T06:05:00Z")
    _settled_open_spike(root, "fold", opened="2030-01-01T06:00:00Z",
                        settled="2030-01-01T06:00:01Z")
    _named_spike_closed(root, tmp_path, "fold")
    from vsdd.state.sync import sync as run_sync

    assert run_sync(root, "sync")["state"] == "synced"
    assert run_sync(ns.clone, "sync")["state"] == "synced"
    old = _blocked_step(ns.clone, "story/S-9.01/implement.1",
                        question="Question zero?", start="2029-12-31T04:00:00Z")
    _end_run(ns.clone, old, when="2029-12-31T04:30:00Z")
    code, opened = _later_reask(ns.clone, question="Question zero?",
                                start="2030-01-02T05:00:00Z")
    assert code == 0 and opened["state"] == "opened", opened
    assert opened["entry"]["name"] == ""


def test_no_final_needs_spike_answers_nothing(tmp_path):
    """Two runs of the unit stand in the window — a world the count of the
    window's runs answers before the finals are read — and the leg answers
    nothing there: it does not move on to an older run of the unit, whose
    question would be served where the base opens. (The newer run's own
    finals hold no ``needs_spike`` either — the attempt that met the limit
    superseded by a ``done`` record at the higher attempt; the one-run
    world is ``test_one_run_with_no_final_needs_spike_answers_nothing``.)"""
    root = _repo.make_project(tmp_path)
    _project(root)
    from vsdd.state import runs as runs_store
    from vsdd.state import steps as steps_store

    newer = runs_store.run_open(
        root, workflow="story", cycle="", session=story_ready.SESSION,
        request="the story runs", now="2026-12-06T05:00:00Z",
    )["id"]
    sup.needs_spike_step(root, newer, "story/S-9.01/implement.1",
                         "Question zero?")
    steps_store.store_step(root, {
        "step": {
            "run": newer, "workflow": "story", "subject": "S-9.01",
            "name": "implement", "attempt": 2, "method": "implement",
        },
        "status": "done",
        "summary": "went fine",
        "head": "",
        "data": {},
    }, IMPL, "")
    _end_run(root, newer, when="2026-12-06T06:05:00Z")
    older = _blocked_step(root, "story/S-9.01/implement.1",
                          question="Question zero?", start="2026-12-06T04:00:00Z")
    _end_run(root, older, when="2026-12-06T06:10:00Z")
    _settled_open_spike(root, "fold")
    _named_spike_closed(root, tmp_path, "fold")
    code, opened = _later_reask(root, question="Question zero?",
                                start="2026-12-06T07:00:00Z")
    assert code == 0 and opened["state"] == "opened", opened
    assert opened["entry"]["name"] == ""


@pytest.mark.parametrize("late_status", ["done", "failed", "blocked"])
def test_one_run_with_no_final_needs_spike_answers_nothing(tmp_path, late_status):
    """The same rule where the pick reads ONE run (co-final-product-52-r3-C2-1):
    the only run of the window that holds the unit's records holds no final
    ``needs_spike`` — the attempt that asked superseded at the higher attempt
    by a record whose status is each of ``done``, ``failed`` and ``blocked``
    — so the leg finds no limited question, and the superseded question asked
    in a later run opens as on the base: a ``needs_spike`` record that is not
    final never gives the limited question, whichever of the three statuses
    the later attempt carries. (``test_no_final_needs_spike_answers_nothing``
    holds two runs of the unit in the window, a world the count of the
    window's runs answers before the finals are read.)"""
    root = _repo.make_project(tmp_path)
    _project(root)
    from vsdd.state import runs as runs_store
    from vsdd.state import steps as steps_store

    key = "story/S-9.01/implement.1"
    only = runs_store.run_open(
        root, workflow="story", cycle="", session=story_ready.SESSION,
        request="the story runs", now="2026-12-06T05:00:00Z",
    )["id"]
    sup.needs_spike_step(root, only, key, "Question zero?")
    steps_store.store_step(root, {
        "step": {
            "run": only, "workflow": "story", "subject": "S-9.01",
            "name": "implement", "attempt": 2, "method": "implement",
        },
        "status": late_status,
        "summary": "went fine",
        "head": "",
        "data": {},
    }, IMPL, "")
    _end_run(root, only, when="2026-12-06T06:05:00Z")
    _settled_open_spike(root, "fold")
    _named_spike_closed(root, tmp_path, "fold")
    # the pick itself: one run of the window holds the unit's records, and
    # its finals hold no needs_spike record
    assert spikes_state._limited_question(root, key, "2026-12-06T06:00:00Z") == ""
    code, opened = _later_reask(root, question="Question zero?",
                                start="2026-12-06T07:00:00Z")
    assert code == 0 and opened["state"] == "opened", opened
    assert opened["entry"]["name"] == ""


def test_an_ended_that_is_no_stamp_is_no_window_run(tmp_path):
    """ORCH-974: the window takes a run only where its ``ended`` is a string
    the store's own stamp reader takes, and both the text and the epochs of
    the stamps are compared. An ``ended`` that is a number or ``true`` — a run record
    damaged by hand; the run store hands it back — is no stamp: ``5`` and
    ``True`` parse to nothing, and the numbers ``20261206``, ``20261205``
    and ``20261207`` are no string at all, so the run stands outside the
    window whichever
    way the reader would take them. A string in the ISO basic form —
    ``20261206T055000Z``, ``20261205`` — the reader takes, but its text
    sorts after every dashed stamp, so the epochs decide: 05:50 is before
    the decision's 06:00, and the day 2026-12-05 is before it a day earlier
    — each stands outside the window where a string compare stood it in.
    With the gate's ``isinstance`` taken out the number 20261206 passes
    parse_time and raises TypeError at the window's text compare in every
    zone, so that cell holds the gate; 20261207, local midnight of
    2026-12-07 and after the opening in every zone from UTC-12 to UTC+14,
    stays in the loop as a cell the gate keeps out.
    The limited question's own re-ask then opens, as on the base. (An
    ``ended`` far in the future still parses: the window takes it, as the
    grid's cell keeps answering.)"""
    for number, damaged_ended in enumerate(
        (5, True, 20261206, 20261205, "20261206T055000Z", "20261205", 20261207)
    ):
        root = _repo.make_project(tmp_path / f"ended-{number}-{damaged_ended}")
        _project(root)
        key = "story/S-9.01/implement.1"
        only = _blocked_step(root, key, question="Question zero?",
                             start="2026-12-06T05:00:00Z")
        _end_run(root, only, when="2026-12-06T06:05:00Z")
        record_path = (root / ".factory" / "local" / "runs" / only / "run.json")
        record = json.loads(record_path.read_text())
        record["ended"] = damaged_ended
        record_path.write_text(json.dumps(record))
        _settled_open_spike(root, "fold")
        _named_spike_closed(root, tmp_path, "fold")
        assert spikes_state._limited_question(
            root, key, "2026-12-06T06:00:00Z"
        ) == ""
        code, opened = _later_reask(root, question="Question zero?",
                                    start="2026-12-06T07:00:00Z")
        assert code == 0 and opened["state"] == "opened", opened
        assert opened["entry"]["name"] == ""


def test_a_start_that_is_no_stamp_is_no_window_run(tmp_path):
    """ORCH-974, the window's other stamp: the same rule for ``start``. The
    limited run never ended, and a later run of the unit — begun 06:30,
    after the decision's 06:00, ended 06:40 — asks ``Question one?``; with
    that run's ``start`` damaged to the string ``1999`` (no stamp the
    store's reader takes) the run is no run of the window, and the re-ask of
    ``Question one?`` in a still later run opens as on the base, entry name
    "". Read as a string, ``1999`` sorts before every dashed stamp, and the
    damaged run stood in the window to answer a question that is not the
    limited one — the walk answers nothing unless both stamps are strings
    the reader takes and both the text and the epochs of the stamps are
    compared."""
    root = _repo.make_project(tmp_path)
    _project(root)
    key = "story/S-9.01/implement.1"
    # the limited run: begun 05:00, never ended
    _blocked_step(root, key, question="Question zero?",
                  start="2026-12-06T05:00:00Z")
    _settled_open_spike(root, "fold")
    _named_spike_closed(root, tmp_path, "fold")
    # a later run of the unit, begun 06:30 and ended 06:40, that asks
    # 'Question one?' — its start damaged by hand
    damaged = _blocked_step(root, key, question="Question one?",
                            start="2026-12-06T06:30:00Z")
    _end_run(root, damaged, when="2026-12-06T06:40:00Z")
    record_path = (root / ".factory" / "local" / "runs" / damaged / "run.json")
    record = json.loads(record_path.read_text())
    record["start"] = "1999"
    record_path.write_text(json.dumps(record))
    assert spikes_state._limited_question(root, key, "2026-12-06T06:00:00Z") == ""
    code, opened = _later_reask(root, question="Question one?",
                                start="2026-12-06T07:00:00Z")
    assert code == 0 and opened["state"] == "opened", opened
    assert opened["entry"]["name"] == ""


def test_a_start_that_is_no_string_is_no_window_run(tmp_path):
    """ORCH-974, the start gate's ``isinstance``, held in every zone: a run
    record whose ``start`` is the JSON number ``20261205`` — the reader
    takes the number, for it reads as the basic date 2026-12-05 00:00 local,
    a whole day before the decision's opening — is no run of the window: the
    gate demands a string. The limited run is the only run of the project;
    with the number start ``_limited_question`` answers ``""``, and with the
    canonical start — the control — it answers ``Question zero?``."""
    for number, damaged in enumerate((20261205, "2026-12-06T05:00:00Z")):
        root = _repo.make_project(tmp_path / f"start-{number}-{damaged}")
        _project(root)
        key = "story/S-9.01/implement.1"
        only = _blocked_step(root, key, question="Question zero?",
                             start="2026-12-06T05:00:00Z")
        _end_run(root, only, when="2026-12-06T06:05:00Z")
        record_path = (root / ".factory" / "local" / "runs" / only / "run.json")
        record = json.loads(record_path.read_text())
        record["start"] = damaged
        record_path.write_text(json.dumps(record))
        _settled_open_spike(root, "fold")
        asked = spikes_state._limited_question(
            root, key, "2026-12-06T06:00:00Z")
        if isinstance(damaged, str):
            assert asked == "Question zero?", asked
        else:
            assert asked == "", asked


def test_a_stamp_the_store_never_writes_stays_out_of_the_window(tmp_path):
    """co-final-product-145-C2-1, the ruling's way (A): the window takes a
    run only where both readings put it there — the stamps as text, as the
    base read them, and their epochs. A stamp of a run record changed by
    hand to a form the store's reader takes but the store never writes —
    another offset than ``Z``, a fraction of a second, a blank for the
    ``T``, the basic form, a date alone — is read into the window by its
    epoch where the base's reading of the text kept it out, and a cache is
    never served more widely than its base. Seven such cells of the round's
    canonical world — the limited run 05:00 to 06:05 asks ``Question
    zero?``, the decision is opened 06:00 and settled ``open-spike fold``,
    fold closed, the re-ask comes 07:00 — each opened on the base, and each
    was answered from the named spike while the epochs decided alone. Each
    cell: ``_limited_question`` answers ``""`` and the re-ask opens, entry
    name ""."""
    for number, (field, stamp) in enumerate((
        ("ended", "2026-12-06T05:30:00-02:00"),
        ("ended", "2026-12-06T04:05:00-02:00"),
        ("ended", "2026-12-06T06:00:00.5Z"),
        ("ended", "2026-12-06 06:05:00Z"),
        ("ended", "2026-12-06"),
        ("start", "20261206T050000Z"),
        ("start", "2026-12-06T07:00:00+02:00"),
    )):
        root = _repo.make_project(tmp_path / f"one-{field}-{number}")
        _project(root)
        key = "story/S-9.01/implement.1"
        only = _blocked_step(root, key, question="Question zero?",
                             start="2026-12-06T05:00:00Z")
        _end_run(root, only, when="2026-12-06T06:05:00Z")
        record_path = (root / ".factory" / "local" / "runs" / only / "run.json")
        record = json.loads(record_path.read_text())
        record[field] = stamp
        record_path.write_text(json.dumps(record))
        _settled_open_spike(root, "fold")
        _named_spike_closed(root, tmp_path, "fold")
        assert spikes_state._limited_question(
            root, key, "2026-12-06T06:00:00Z"
        ) == ""
        code, opened = _later_reask(root, question="Question zero?",
                                    start="2026-12-06T07:00:00Z")
        assert code == 0 and opened["state"] == "opened", opened
        assert opened["entry"]["name"] == ""


def test_a_stamp_the_store_never_writes_stays_out_in_the_second_world(tmp_path):
    """co-final-product-145-C2-1, way (A), the report's second world: the
    limited run never ended, and a later run of the unit — begun 06:30,
    ended 06:40 — asks ``Question one?``. With that run's ``start`` changed
    by hand to a stamp the store's reader takes but the store never writes
    (the basic form; an offset of ``+02:00``), its epoch stood in the window
    where the base's reading of the text kept it out, and the re-ask of
    ``Question one?`` — the damaged run's own question, not the limited
    one's — was answered from the named spike. Way (A) keeps it out: each
    cell reads ``_limited_question`` ``""`` and opens the re-ask, entry
    name ""."""
    for number, stamp in enumerate(("20261206T050000Z",
                                    "2026-12-06T07:30:00+02:00")):
        root = _repo.make_project(tmp_path / f"second-{number}")
        _project(root)
        key = "story/S-9.01/implement.1"
        _blocked_step(root, key, question="Question zero?",
                      start="2026-12-06T05:00:00Z")
        _settled_open_spike(root, "fold")
        _named_spike_closed(root, tmp_path, "fold")
        damaged = _blocked_step(root, key, question="Question one?",
                                start="2026-12-06T06:30:00Z")
        _end_run(root, damaged, when="2026-12-06T06:40:00Z")
        record_path = (root / ".factory" / "local" / "runs" / damaged
                       / "run.json")
        record = json.loads(record_path.read_text())
        record["start"] = stamp
        record_path.write_text(json.dumps(record))
        assert spikes_state._limited_question(
            root, key, "2026-12-06T06:00:00Z"
        ) == ""
        code, opened = _later_reask(root, question="Question one?",
                                    start="2026-12-06T07:00:00Z")
        assert code == 0 and opened["state"] == "opened", opened
        assert opened["entry"]["name"] == ""


def _damage_run_record(root, run_id: str, field: str, value) -> None:
    """One stamp of a run record changed by hand — a value the store never
    writes; the record store hands it back as it stands."""
    record_path = root / ".factory" / "local" / "runs" / run_id / "run.json"
    record = json.loads(record_path.read_text())
    record[field] = value
    record_path.write_text(json.dumps(record))


def _base_limited_question_oracle(project, records, opened, workflow, subject):
    """The base's own ``_limited_question`` (51ab7404): the six loop lines
    and the walk that follows them, copied word for word — the oracle the
    differential test below holds the leg against. Beside the answer it
    says whether the base takes a run the window keeps out while that run
    holds a step record of the asker's unit — the bail-out the pass of
    co-final-product-145-r2 added beside the window: where it does, the
    leg's own answer must be ``""``, not the base's answer."""
    begun = []
    for record in records:
        start = str(record.get("start", "") or "")
        if not (start and start < opened):
            continue
        ended = str(record.get("ended", "") or "")
        if ended == "" or ended < opened:
            continue
        begun.append((start, str(record.get("id", "") or "")))
    opened_epoch = parse_time(opened)
    bail = False
    for record in records:
        raw_start = record.get("start", "")
        raw_ended = record.get("ended", "")
        in_window = False
        if (
            isinstance(raw_start, str) and parse_time(raw_start)
            and isinstance(raw_ended, str) and parse_time(raw_ended)
        ):
            if (
                raw_start < opened <= raw_ended
                and parse_time(raw_start) < opened_epoch <= parse_time(raw_ended)
            ):
                in_window = True
        if in_window:
            continue
        base_start, base_ended = str(raw_start or ""), str(raw_ended or "")
        if (
            base_start and base_start < opened
            and base_ended != "" and base_ended >= opened
        ):
            if steps_list(project, str(record.get("id", "") or ""),
                          workflow=workflow, subject=subject):
                bail = True
    holding = []
    for _start, run_id in sorted(begun, reverse=True):
        found = steps_list(project, run_id, workflow=workflow, subject=subject)
        if found:
            holding.append(found)
    if len(holding) != 1:
        return "", bail
    records = holding[0]
    finals: dict[str, dict] = {}
    for record in records:
        name = str((record.get("step") or {}).get("name", "") or "")
        attempt = (record.get("step") or {}).get("attempt", 0)
        held = finals.get(name)
        if held is None or attempt >= (held.get("step") or {}).get("attempt", 0):
            finals[name] = record
    final = [
        record
        for record in records
        if any(record is held for held in finals.values())
    ]
    for record in final:
        if str(record.get("status", "")) == "needs_spike":
            request = record.get("spike_request") or {}
            return str(request.get("question", "") or ""), bail
    return "", bail


def test_two_window_runs_with_one_damaged_still_open(tmp_path):
    """co-final-product-145-r2-C1-1, the class closed where two runs of the
    unit stand across the decision's opening: a story run 05:00 to 06:05
    asking ``Question zero?`` at ``story/S-9.01/implement.1``, and a wave
    run of S-9.01 05:30 to 06:10 asking ``Question M?`` at
    ``story/S-9.01/verify.1`` — the base reads both into the window, the
    count guard answers ``""``, and every re-ask opens. With one stamp of
    one of the two runs changed by hand to a form the base's text reading
    keeps in but the window keeps out — out by a gate (the JSON number
    20261206, a trailing blank, a lower-case form, an ordinal date, a
    ``start`` parse_time reads as 0.0, blanks around the start), or out by
    the epoch half (a basic-form ended, an ended and a start with an
    offset, a naive start) — the other run stood alone in the window, the
    count guard saw one run, and the re-ask was answered from the named
    spike. The base's own reading of the two stamps, taken beside the
    window, answers ``""`` for it: each cell reads ``_limited_question``
    ``""`` and opens the re-ask, entry name "". Twenty-two cells at the
    worker's zone; at TZ=UTC the two naive-start cells are taken into the
    window by themselves, and twenty cells read."""
    from vsdd.state import runs as runs_store

    stamps = (
        ("ended", 20261206),
        ("ended", "2026-12-06T06:05:00Z "),
        ("ended", "2026-12-06t06:05:00z"),
        ("ended", "2026-340T06:05:00Z"),
        ("start", "19700101T000000Z"),
        ("start", " 2026-12-06T05:00:00Z"),
        ("start", "2026-12-06T05:00:00Z "),
        ("ended", "20261206T055000Z"),
        ("ended", "2026-12-06T06:05:00+02:00"),
        ("start", "2026-12-06T05:00:00-02:00"),
        ("start", "2026-12-06T05:00:00"),
    )
    for number, (field, stamp) in enumerate(stamps):
        for damaged in ("story", "wave"):
            root = _repo.make_project(
                tmp_path / f"two-{number}-{field}-{damaged}")
            _project(root)
            story = runs_store.run_open(
                root, workflow="story", cycle="", session=story_ready.SESSION,
                request="the story runs", now="2026-12-06T05:00:00Z",
            )["id"]
            sup.needs_spike_step(root, story, "story/S-9.01/implement.1",
                                 "Question zero?")
            wave = runs_store.run_open(
                root, workflow="wave", cycle="", session=story_ready.SESSION,
                request="the wave runs", stories=["S-9.01"],
                now="2026-12-06T05:30:00Z",
            )["id"]
            sup.needs_spike_step(root, wave, "story/S-9.01/verify.1",
                                 "Question M?")
            _settled_open_spike(root, "fold")
            _named_spike_closed(root, tmp_path, "fold")
            _end_run(root, story, when="2026-12-06T06:05:00Z")
            _end_run(root, wave, when="2026-12-06T06:10:00Z")
            _damage_run_record(root, story if damaged == "story" else wave,
                               field, stamp)
            asked_key = ("story/S-9.01/verify.1" if damaged == "story"
                         else "story/S-9.01/implement.1")
            asked_question = ("Question M?" if damaged == "story"
                              else "Question zero?")
            assert spikes_state._limited_question(
                root, asked_key, "2026-12-06T06:00:00Z") == ""
            code, opened = _later_reask(root, key=asked_key,
                                        question=asked_question,
                                        start="2026-12-06T07:00:00Z")
            assert code == 0 and opened["state"] == "opened", opened
            assert opened["entry"]["name"] == ""


def test_the_leg_answers_as_its_base_or_opens(tmp_path):
    """co-final-product-145-r2-C1-1, the differential bound: over the
    round's two worlds and the world of two live runs, a control cell
    beside every damaged stamp, the leg's answer — the read of
    ``_limited_question``, the read the command's ask is answered from —
    equals the answer of the base's own leg (51ab7404: the base's six loop
    lines and its walk, copied into the oracle), and where the base takes a
    run the window keeps out while that run holds a step record of the
    asker's unit — the bail-out beside the window, which the oracle reports
    — it is exactly ``""``, the answer that opens a spike; every control
    cell holds ``actual == expected``. The stamps span the forms the gates
    and the two halves keep out: numbers, ``true``, blanks, a lower-case
    form, an ordinal date, the basic form, offsets, a fraction of a second,
    a blank for the ``T``, a date alone, a naive stamp, and the string
    ``1999``; the pair stamps damage a ``start`` beside an ``ended`` at the
    decision's own second — in the canonical one-run world they hold the
    bail-out's answer ``""``, the window there being empty whether or not
    its ended guard takes the run, and not the guard's boundary; the
    boundary is held where the pair stamps are played in the world of two
    live runs too, the damaged run beside an undamaged one."""
    from vsdd.state.runs import runs_list

    opened = "2026-12-06T06:00:00Z"
    key = "story/S-9.01/implement.1"
    stamps = (
        ("ended", 5), ("ended", True), ("ended", 20261206),
        ("ended", 20261205), ("ended", "2026-12-06T05:30:00-02:00"),
        ("ended", "2026-12-06T04:05:00-02:00"),
        ("ended", "2026-12-06T06:00:00.5Z"), ("ended", "2026-12-06 06:05:00Z"),
        ("ended", "2026-12-06"), ("ended", "20261206T055000Z"),
        ("ended", "2026-12-06T06:05:00+02:00"), ("ended", "2026-12-06T06:05:00Z "),
        ("ended", "2026-12-06t06:05:00z"), ("ended", "2026-340T06:05:00Z"),
        ("start", "20261206T050000Z"), ("start", "2026-12-06T07:00:00+02:00"),
        ("start", "19700101T000000Z"), ("start", " 2026-12-06T05:00:00Z"),
        ("start", "2026-12-06T05:00:00Z "), ("start", "2026-12-06T05:00:00-02:00"),
        ("start", "2026-12-06T05:00:00"), ("start", "1999"), ("start", "true"),
    )

    def answers(root):
        actual = spikes_state._limited_question(root, key, opened)
        expected, bail = _base_limited_question_oracle(
            root, runs_list(root), opened, "story", "S-9.01")
        if bail:
            assert actual == "", (actual, expected)
        else:
            assert actual == expected, (actual, expected)

    # the round's canonical world, the limited run's own stamp damaged
    for number, (field, stamp) in enumerate(stamps):
        root = _repo.make_project(tmp_path / f"diff-one-{number}-{field}")
        _project(root)
        only = _blocked_step(root, key, question="Question zero?",
                             start="2026-12-06T05:00:00Z")
        _end_run(root, only, when="2026-12-06T06:05:00Z")
        _settled_open_spike(root, "fold")
        _named_spike_closed(root, tmp_path, "fold")
        _damage_run_record(root, only, field, stamp)
        answers(root)
    # the control cell of the canonical world: the answers equal
    root = _repo.make_project(tmp_path / "diff-one-control")
    _project(root)
    only = _blocked_step(root, key, question="Question zero?",
                         start="2026-12-06T05:00:00Z")
    _end_run(root, only, when="2026-12-06T06:05:00Z")
    _settled_open_spike(root, "fold")
    _named_spike_closed(root, tmp_path, "fold")
    answers(root)
    # the pair stamps: a damaged start beside an ended at the decision's
    # own second — the window keeps the run out and the base takes it, the
    # run holds the asker unit's records, so the leg's answer is ""
    for number, damaged_start in enumerate((
            "19700101T000000Z", "2026-12-06T05:59:00-01:00")):
        root = _repo.make_project(tmp_path / f"diff-pair-{number}")
        _project(root)
        only = _blocked_step(root, key, question="Question zero?",
                             start="2026-12-06T05:00:00Z")
        _end_run(root, only, when="2026-12-06T06:05:00Z")
        _settled_open_spike(root, "fold")
        _named_spike_closed(root, tmp_path, "fold")
        _damage_run_record(root, only, "start", damaged_start)
        _damage_run_record(root, only, "ended", opened)
        answers(root)
    # the round's second world: the limited run never ended, and a later
    # run of the unit, 06:30 to 06:40, asks Question one?
    for number, (field, stamp) in enumerate((
            ("start", "20261206T050000Z"),
            ("start", "2026-12-06T07:30:00+02:00"))):
        root = _repo.make_project(tmp_path / f"diff-two-{number}")
        _project(root)
        _blocked_step(root, key, question="Question zero?",
                      start="2026-12-06T05:00:00Z")
        _settled_open_spike(root, "fold")
        _named_spike_closed(root, tmp_path, "fold")
        damaged = _blocked_step(root, key, question="Question one?",
                                start="2026-12-06T06:30:00Z")
        _end_run(root, damaged, when="2026-12-06T06:40:00Z")
        _damage_run_record(root, damaged, field, stamp)
        answers(root)
    root = _repo.make_project(tmp_path / "diff-two-control")
    _project(root)
    _blocked_step(root, key, question="Question zero?",
                  start="2026-12-06T05:00:00Z")
    _settled_open_spike(root, "fold")
    _named_spike_closed(root, tmp_path, "fold")
    damaged = _blocked_step(root, key, question="Question one?",
                            start="2026-12-06T06:30:00Z")
    _end_run(root, damaged, when="2026-12-06T06:40:00Z")
    answers(root)
    # the world of two live runs, one stamp of one run damaged at a time
    from vsdd.state import runs as runs_store

    for number, (field, stamp) in enumerate(stamps):
        for hurt in ("story", "wave"):
            root = _repo.make_project(
                tmp_path / f"diff-three-{number}-{hurt}")
            _project(root)
            story = runs_store.run_open(
                root, workflow="story", cycle="",
                session=story_ready.SESSION,
                request="the story runs", now="2026-12-06T05:00:00Z",
            )["id"]
            sup.needs_spike_step(root, story, "story/S-9.01/implement.1",
                                 "Question zero?")
            wave = runs_store.run_open(
                root, workflow="wave", cycle="",
                session=story_ready.SESSION,
                request="the wave runs", stories=["S-9.01"],
                now="2026-12-06T05:30:00Z",
            )["id"]
            sup.needs_spike_step(root, wave, "story/S-9.01/verify.1",
                                 "Question M?")
            _settled_open_spike(root, "fold")
            _named_spike_closed(root, tmp_path, "fold")
            _end_run(root, story, when="2026-12-06T06:05:00Z")
            _end_run(root, wave, when="2026-12-06T06:10:00Z")
            _damage_run_record(
                root, story if hurt == "story" else wave, field, stamp)
            answers(root)
    # the pair stamps in this world too: a damaged start beside an ended at
    # the decision's own second, on each of the two runs in turn — the
    # window keeps the damaged run out and the base takes it while the
    # other run stands live in the window, so these are the cells that stand
    # on the bail-out's ended boundary: under the row
    # wb52-base-ended-boundary (>= made >) the damaged run escapes the
    # bail-out and the leg answers the other run's question from the window
    for number, damaged_start in enumerate((
            "19700101T000000Z", "2026-12-06T05:59:00-01:00")):
        for hurt in ("story", "wave"):
            root = _repo.make_project(
                tmp_path / f"diff-three-pair-{number}-{hurt}")
            _project(root)
            story = runs_store.run_open(
                root, workflow="story", cycle="",
                session=story_ready.SESSION,
                request="the story runs", now="2026-12-06T05:00:00Z",
            )["id"]
            sup.needs_spike_step(root, story, "story/S-9.01/implement.1",
                                 "Question zero?")
            wave = runs_store.run_open(
                root, workflow="wave", cycle="",
                session=story_ready.SESSION,
                request="the wave runs", stories=["S-9.01"],
                now="2026-12-06T05:30:00Z",
            )["id"]
            sup.needs_spike_step(root, wave, "story/S-9.01/verify.1",
                                 "Question M?")
            _settled_open_spike(root, "fold")
            _named_spike_closed(root, tmp_path, "fold")
            _end_run(root, story, when="2026-12-06T06:05:00Z")
            _end_run(root, wave, when="2026-12-06T06:10:00Z")
            hurt_run = story if hurt == "story" else wave
            _damage_run_record(root, hurt_run, "start", damaged_start)
            _damage_run_record(root, hurt_run, "ended", opened)
            answers(root)
    root = _repo.make_project(tmp_path / "diff-three-control")
    _project(root)
    story = runs_store.run_open(
        root, workflow="story", cycle="", session=story_ready.SESSION,
        request="the story runs", now="2026-12-06T05:00:00Z",
    )["id"]
    sup.needs_spike_step(root, story, "story/S-9.01/implement.1",
                         "Question zero?")
    wave = runs_store.run_open(
        root, workflow="wave", cycle="", session=story_ready.SESSION,
        request="the wave runs", stories=["S-9.01"],
        now="2026-12-06T05:30:00Z",
    )["id"]
    sup.needs_spike_step(root, wave, "story/S-9.01/verify.1", "Question M?")
    _settled_open_spike(root, "fold")
    _named_spike_closed(root, tmp_path, "fold")
    _end_run(root, story, when="2026-12-06T06:05:00Z")
    _end_run(root, wave, when="2026-12-06T06:10:00Z")
    answers(root)


def test_the_bail_outs_own_conditions_hold(tmp_path):
    """co-final-product-145-r2-C2-1: four conditions of the bail-out beside
    the window — the base's own reading of the two stamps — each held by a
    world of its own, the leg's answer read directly from
    ``_limited_question`` and the re-ask played through the real command, a
    control cell beside every damaged world. No product line moves here:
    the code answers in every cell as the worlds below assert — each
    assertion is what the condition's break row (``wb52-base-ended-boundary``,
    ``wb52-bail-steps-check-out``, ``wb52-base-start-nonempty-out``,
    ``wb52-base-start-boundary``) makes fail.

    (a) the boundary of the ended guard: a run whose ``ended`` is the
    decision's own second and whose ``start`` the window's gate refuses
    (the epoch 0 of ``19700101T000000Z``) is taken by the base and bailed
    — the leg answers ``""`` and the re-ask of the other run's question
    opens; with the wave's ``start`` damaged to ``" 2026-12-06T05:30:00Z"``
    beside the same ended, the wave run is the bailed one. (b) the steps
    condition: the canonical limited run beside a run of ANOTHER unit
    (story/S-9.02) whose ``ended`` is the JSON number 20261206 — the
    other unit's run holds no step record of the asker's unit, the walk
    answers ``Question zero?`` and the re-ask is served from the cache.
    (c) the non-empty start check: with a run's ``start`` the empty string
    the base keeps the ``and`` out, the other run answers, and the re-ask
    is served from the cache; the twin damages the wave's ``start``. (d)
    the boundary of the start guard: a wave run of the unit begun at the
    decision's stamp exactly is no run the base takes, so the limited
    question answers and the re-ask is served from the cache."""
    from vsdd.state import runs as runs_store

    opened = "2026-12-06T06:00:00Z"
    key_i = "story/S-9.01/implement.1"
    key_v = "story/S-9.01/verify.1"

    def two_run_world(name):
        root = _repo.make_project(tmp_path / name)
        _project(root)
        story = runs_store.run_open(
            root, workflow="story", cycle="", session=story_ready.SESSION,
            request="the story runs", now="2026-12-06T05:00:00Z",
        )["id"]
        sup.needs_spike_step(root, story, key_i, "Question zero?")
        wave = runs_store.run_open(
            root, workflow="wave", cycle="", session=story_ready.SESSION,
            request="the wave runs", stories=["S-9.01"],
            now="2026-12-06T05:30:00Z",
        )["id"]
        sup.needs_spike_step(root, wave, key_v, "Question M?")
        _settled_open_spike(root, "fold")
        _named_spike_closed(root, tmp_path, "fold")
        _end_run(root, story, when="2026-12-06T06:05:00Z")
        _end_run(root, wave, when="2026-12-06T06:10:00Z")
        return root, story, wave

    # (a) the ended boundary: the story run's start refuses the window's
    # gate and its ended is the decision's own second — the base takes it
    root, story, wave = two_run_world("bail-ended-boundary")
    _damage_run_record(root, story, "start", "19700101T000000Z")
    _damage_run_record(root, story, "ended", opened)
    assert spikes_state._limited_question(root, key_v, opened) == ""
    code, answered = _later_reask(root, key=key_v, question="Question M?",
                                  start="2026-12-06T07:00:00Z")
    assert code == 0 and answered["state"] == "opened", answered
    assert answered["entry"]["name"] == ""
    # (a) the wave's twin
    root, story, wave = two_run_world("bail-ended-boundary-wave")
    _damage_run_record(root, wave, "start", " 2026-12-06T05:30:00Z")
    _damage_run_record(root, wave, "ended", opened)
    assert spikes_state._limited_question(root, key_i, opened) == ""
    code, answered = _later_reask(root, key=key_i, question="Question zero?",
                                  start="2026-12-06T07:00:00Z")
    assert code == 0 and answered["state"] == "opened", answered
    assert answered["entry"]["name"] == ""
    # (a) the control: the canonical two-run world answers "" as the count
    # guard does, and the re-asks open
    root, story, wave = two_run_world("bail-ended-boundary-control")
    assert spikes_state._limited_question(root, key_v, opened) == ""
    code, answered = _later_reask(root, key=key_v, question="Question M?",
                                  start="2026-12-06T07:00:00Z")
    assert code == 0 and answered["state"] == "opened", answered
    assert answered["entry"]["name"] == ""

    # (b) the steps condition: a run of another unit whose ended is the
    # number 20261206 holds no record of the asker's unit
    root = _repo.make_project(tmp_path / "bail-steps-check")
    _project(root)
    only = _blocked_step(root, key_i, question="Question zero?",
                         start="2026-12-06T05:00:00Z")
    _end_run(root, only, when="2026-12-06T06:05:00Z")
    other = _blocked_step(root, "story/S-9.02/implement.1",
                          question="Question X?",
                          start="2026-12-06T05:10:00Z")
    _end_run(root, other, when="2026-12-06T06:20:00Z")
    _damage_run_record(root, other, "ended", 20261206)
    _settled_open_spike(root, "fold")
    _named_spike_closed(root, tmp_path, "fold")
    assert spikes_state._limited_question(
        root, key_i, opened) == "Question zero?"
    code, answered = _later_reask(root, question="Question zero?",
                                  start="2026-12-06T07:00:00Z")
    assert code == 0 and answered["state"] == "cached", answered
    assert answered["finding"]["answer"] == "the answer of fold"
    # (b) the control: the other run's ended canonical — its run stands in
    # the window and holds no record of the asker's unit besides
    root = _repo.make_project(tmp_path / "bail-steps-check-control")
    _project(root)
    only = _blocked_step(root, key_i, question="Question zero?",
                         start="2026-12-06T05:00:00Z")
    _end_run(root, only, when="2026-12-06T06:05:00Z")
    other = _blocked_step(root, "story/S-9.02/implement.1",
                          question="Question X?",
                          start="2026-12-06T05:10:00Z")
    _end_run(root, other, when="2026-12-06T06:20:00Z")
    _settled_open_spike(root, "fold")
    _named_spike_closed(root, tmp_path, "fold")
    assert spikes_state._limited_question(
        root, key_i, opened) == "Question zero?"
    code, answered = _later_reask(root, question="Question zero?",
                                  start="2026-12-06T07:00:00Z")
    assert code == 0 and answered["state"] == "cached", answered
    assert answered["finding"]["answer"] == "the answer of fold"

    # (c) the non-empty start check: the story run's start is ""
    root, story, wave = two_run_world("bail-start-nonempty")
    _damage_run_record(root, story, "start", "")
    assert spikes_state._limited_question(root, key_v, opened) == "Question M?"
    code, answered = _later_reask(root, key=key_v, question="Question M?",
                                  start="2026-12-06T07:00:00Z")
    assert code == 0 and answered["state"] == "cached", answered
    assert answered["finding"]["answer"] == "the answer of fold"
    # (c) the twin: the wave run's start is ""
    root, story, wave = two_run_world("bail-start-nonempty-wave")
    _damage_run_record(root, wave, "start", "")
    assert spikes_state._limited_question(
        root, key_i, opened) == "Question zero?"
    code, answered = _later_reask(root, key=key_i, question="Question zero?",
                                  start="2026-12-06T07:00:00Z")
    assert code == 0 and answered["state"] == "cached", answered
    assert answered["finding"]["answer"] == "the answer of fold"
    # (c) the control: the damaged start on a run that holds no step record
    # of the asker's unit — the bail-out's own steps condition keeps the
    # guard out and the walk answers the wave run's question
    root = _repo.make_project(tmp_path / "bail-start-nonempty-control")
    _project(root)
    bare = runs_store.run_open(
        root, workflow="story", cycle="", session=story_ready.SESSION,
        request="the story runs", now="2026-12-06T05:00:00Z",
    )["id"]
    _end_run(root, bare, when="2026-12-06T06:05:00Z")
    _damage_run_record(root, bare, "start", "")
    wave = runs_store.run_open(
        root, workflow="wave", cycle="", session=story_ready.SESSION,
        request="the wave runs", stories=["S-9.01"],
        now="2026-12-06T05:30:00Z",
    )["id"]
    sup.needs_spike_step(root, wave, key_v, "Question M?")
    _settled_open_spike(root, "fold")
    _named_spike_closed(root, tmp_path, "fold")
    _end_run(root, wave, when="2026-12-06T06:10:00Z")
    assert spikes_state._limited_question(root, key_v, opened) == "Question M?"
    code, answered = _later_reask(root, key=key_v, question="Question M?",
                                  start="2026-12-06T07:00:00Z")
    assert code == 0 and answered["state"] == "cached", answered
    assert answered["finding"]["answer"] == "the answer of fold"

    # (d) the start boundary: a wave run of the unit begun at the
    # decision's stamp exactly, canonical stamps
    root = _repo.make_project(tmp_path / "bail-start-boundary")
    _project(root)
    only = _blocked_step(root, key_i, question="Question zero?",
                         start="2026-12-06T05:00:00Z")
    _end_run(root, only, when="2026-12-06T06:05:00Z")
    wave = runs_store.run_open(
        root, workflow="wave", cycle="", session=story_ready.SESSION,
        request="the wave runs", stories=["S-9.01"], now=opened,
    )["id"]
    sup.needs_spike_step(root, wave, key_v, "Question M?")
    _settled_open_spike(root, "fold")
    _named_spike_closed(root, tmp_path, "fold")
    _end_run(root, wave, when="2026-12-06T06:10:00Z")
    assert spikes_state._limited_question(
        root, key_i, opened) == "Question zero?"
    code, answered = _later_reask(root, question="Question zero?",
                                  start="2026-12-06T07:00:00Z")
    assert code == 0 and answered["state"] == "cached", answered
    assert answered["finding"]["answer"] == "the answer of fold"
    # (d) the control: the same wave run whose step is another unit's — the
    # bail-out's steps condition holds nothing to bail on
    root = _repo.make_project(tmp_path / "bail-start-boundary-control")
    _project(root)
    only = _blocked_step(root, key_i, question="Question zero?",
                         start="2026-12-06T05:00:00Z")
    _end_run(root, only, when="2026-12-06T06:05:00Z")
    wave = runs_store.run_open(
        root, workflow="wave", cycle="", session=story_ready.SESSION,
        request="the wave runs", stories=["S-9.01"], now=opened,
    )["id"]
    sup.needs_spike_step(root, wave, "story/S-9.02/verify.1", "Question X?")
    _settled_open_spike(root, "fold")
    _named_spike_closed(root, tmp_path, "fold")
    _end_run(root, wave, when="2026-12-06T06:10:00Z")
    assert spikes_state._limited_question(
        root, key_i, opened) == "Question zero?"
    code, answered = _later_reask(root, question="Question zero?",
                                  start="2026-12-06T07:00:00Z")
    assert code == 0 and answered["state"] == "cached", answered
    assert answered["finding"]["answer"] == "the answer of fold"


def test_the_legs_own_empty_pick_guard_answers_nothing(tmp_path):
    """ORCH-972's guard in the leg itself, read directly (the second holder
    of the row wb52-empty-pick-guard-out): where the pick is empty the leg
    answers nothing even to a question whose hash is the empty string's.
    Through the command such an ask is refused ``no_asker`` at the entrance
    since ORCH-973's way (a) — a blank question never reaches the leg — so
    the guard the leg keeps is held on the reader the command fronts. (Under
    the row's break, with the guard taken out, this ask is answered from the
    named spike.)"""
    root = _repo.make_project(tmp_path)
    _project(root)
    key = "story/S-9.01/implement.1"
    # the limited run never ended: the pick answers "" (no run qualifies)
    _blocked_step(root, key, start="2026-12-06T05:00:00Z")
    _settled_open_spike(root, "cache")
    _named_spike_closed(root, tmp_path, "cache")
    assert spikes_state._limited_question(root, key, "2026-12-06T06:00:00Z") == ""
    answered = spikes_state._cached_finding(root, "", key, [])
    assert answered is None, answered


def test_the_newest_window_without_the_units_records_leaves_the_older(tmp_path):
    """ORCH-1044, the count guard's zero: two settled open-spike decisions
    of the unit in two cycles — the first settled with the unit's limited
    run of 2026-12-05 in its window, the second settled later with a window
    that holds another story's run alone, and none of the unit's records —
    and the older decision's limited question asked in a later run is
    answered from the older decision's named spike: ``cached``, the first
    spike's ledger id. (With the guard's ``!= 1`` made ``> 1`` the empty
    list of that window reaches ``holding[0]``, the leg's one catch answers
    nothing for the whole walk, and the ask opens.)"""
    root = _repo.make_project(tmp_path)
    from tests.unit.state_fixtures import open_cycle

    _project(root)
    open_cycle(root, "c-0")
    key = "story/S-9.01/implement.1"
    first = _blocked_step(root, key, start="2026-12-05T05:00:00Z")
    _settled_open_spike(root, "first", cycle="c-0",
                        opened="2026-12-05T06:00:00Z",
                        settled="2026-12-05T06:00:01Z")
    closed = _named_spike_closed(root, tmp_path, "first")
    _end_run(root, first, when="2026-12-05T06:05:00Z")
    other = _blocked_step(root, "story/S-9.02/implement.1",
                          question="Question of another story?",
                          start="2026-12-06T05:00:00Z")
    _settled_open_spike(root, "second")
    _named_spike_closed(root, tmp_path, "second", question="Another question?")
    _end_run(root, other, when="2026-12-06T06:05:00Z")
    code, answered = _later_reask(root, start="2026-12-06T07:00:00Z")
    assert code == 0 and answered["state"] == "cached", answered
    assert answered["ledger_id"] == closed["entry"]["id"]
    assert answered["finding"]["answer"] == "the answer of first"


def test_a_blank_question_where_the_pick_is_empty_opens(tmp_path):
    """ORCH-972, as the later ruling of ORCH-973 reshapes it (way (a): a
    question of blanks alone is no question): where the leg would find no
    limited question at all — the limited run never ended; no run of the
    unit began before its decision; the run the leg reads holds no final
    ``needs_spike`` record — a step that asks a question of blanks alone is
    refused ``no_asker`` at the entrance, exactly as the empty string is,
    and no ledger entry stands for the ask. (On the unit as sealed a
    question of blanks hashed as the empty pick and the named spike's
    finding was handed to it; on the base the ask opened — the old
    assertion read ``code == 0 and opened["state"] == "opened"``.) The
    control: the limited question's own re-ask in the round's canonical
    world is answered from the named spike — the guard answers nothing
    only where the pick is empty."""
    blank = "   "
    # world 1: the limited run never ended
    root = _repo.make_project(tmp_path / "never-ended")
    _project(root)
    _blocked_step(root, "story/S-9.01/implement.1", start="2026-12-06T05:00:00Z")
    _settled_open_spike(root, "cache")
    _named_spike_closed(root, tmp_path, "cache")
    code, opened = _later_reask(root, question=blank, start="2026-12-06T07:00:00Z")
    assert code == 1 and opened["state"] == "refused", opened
    assert opened["reason"] == "no_asker", opened
    assert len(spikes_state.spikes_list(root)) == 1, opened
    # world 2: no run of the unit began before its decision
    root = _repo.make_project(tmp_path / "no-run-before")
    _project(root)
    _settled_open_spike(root, "cache")
    _named_spike_closed(root, tmp_path, "cache")
    code2, opened2 = _later_reask(root, question=blank, start="2026-12-06T07:00:00Z")
    assert code2 == 1 and opened2["state"] == "refused", opened2
    assert opened2["reason"] == "no_asker", opened2
    assert len(spikes_state.spikes_list(root)) == 1, opened2
    # world 3: the run the leg reads holds no final needs_spike record
    root = _repo.make_project(tmp_path / "no-final")
    _project(root)
    from vsdd.state import runs as runs_store
    from vsdd.state import steps as steps_store

    newer = runs_store.run_open(
        root, workflow="story", cycle="", session=story_ready.SESSION,
        request="the story runs", now="2026-12-06T05:00:00Z",
    )["id"]
    sup.needs_spike_step(root, newer, "story/S-9.01/implement.1", "Question zero?")
    steps_store.store_step(root, {
        "step": {
            "run": newer, "workflow": "story", "subject": "S-9.01",
            "name": "implement", "attempt": 2, "method": "implement",
        },
        "status": "done",
        "summary": "went fine",
        "head": "",
        "data": {},
    }, IMPL, "")
    _end_run(root, newer, when="2026-12-06T06:05:00Z")
    _settled_open_spike(root, "cache")
    _named_spike_closed(root, tmp_path, "cache")
    code3, opened3 = _later_reask(root, question=blank, start="2026-12-06T07:00:00Z")
    assert code3 == 1 and opened3["state"] == "refused", opened3
    assert opened3["reason"] == "no_asker", opened3
    assert len(spikes_state.spikes_list(root)) == 1, opened3
    # the control: the canonical world's re-ask is still answered from the
    # named spike
    root = _repo.make_project(tmp_path / "control")
    _project(root)
    run_id = _blocked_step(root, "story/S-9.01/implement.1",
                           start="2026-12-06T05:00:00Z")
    _settled_open_spike(root, "cache")
    closed = _named_spike_closed(root, tmp_path, "cache")
    _end_run(root, run_id)
    code4, answered = _later_reask(root, start="2026-12-06T07:00:00Z")
    assert code4 == 0 and answered["state"] == "cached", answered
    assert answered["ledger_id"] == closed["entry"]["id"]
    assert answered["finding"]["answer"] == "the answer of cache"


def test_a_run_ending_in_the_decisions_own_second_answers(tmp_path):
    """The window's boundary, the ordinary case (the second round's
    narrowing): the run that met the limit ends in the decision's own
    second — its ``ended`` stamp EQUALS the decision's ``opened``, both
    whole seconds, the decision opened and the run ended in one command —
    and the leg reads it: the re-ask in a later run is answered from the
    named spike."""
    root = _repo.make_project(tmp_path)
    _project(root)
    key = "story/S-9.01/implement.1"
    run_id = _blocked_step(root, key, start="2026-12-06T05:00:00Z")
    _settled_open_spike(root, "fold", opened="2026-12-06T06:00:00Z",
                        settled="2026-12-06T06:00:01Z")
    closed = _named_spike_closed(root, tmp_path, "fold", question=QUESTION)
    _end_run(root, run_id, when="2026-12-06T06:00:00Z")
    code, answered = _later_reask(root, start="2026-12-06T07:00:00Z")
    assert code == 0 and answered["state"] == "cached", answered
    assert answered["ledger_id"] == closed["entry"]["id"]
    assert answered["finding"]["answer"] == "the answer of fold"


def test_two_window_runs_live_across_the_opening_answer_as_the_base(tmp_path):
    """One clone, two runs of the unit's records live across the decision's
    opening (the one-clone world of co-final-product-52-r2-C2-2): a story
    run that met the limit and a wave run of the same story, both begun
    before the decision and ended after it. The pick answers nothing there
    — which of the two opened the decision is not worked out — so the
    other run's question asked in a later run opens as on the base, where
    the unit as sealed handed it the named spike's finding; the limited
    question's own re-ask opens too, on both trees."""
    root = _repo.make_project(tmp_path)
    _project(root)
    key = "story/S-9.01/implement.1"
    from vsdd.state import runs as runs_store

    story = runs_store.run_open(
        root, workflow="story", cycle="", session=story_ready.SESSION,
        request="the story runs", now="2026-12-06T05:00:00Z",
    )["id"]
    sup.needs_spike_step(root, story, key, QUESTION)
    wave = runs_store.run_open(
        root, workflow="wave", cycle="", session=story_ready.SESSION,
        request="the wave runs", stories=["S-9.01"],
        now="2026-12-06T05:30:00Z",
    )["id"]
    sup.needs_spike_step(root, wave, "story/S-9.01/verify.1", "Question M?")
    _settled_open_spike(root, "fold")
    _named_spike_closed(root, tmp_path, "fold", question=QUESTION)
    _end_run(root, story, when="2026-12-06T06:05:00Z")
    _end_run(root, wave, when="2026-12-06T06:10:00Z")
    # the other run's question asked in a later run: as the base — opened
    code, opened = _later_reask(
        root, key="story/S-9.01/verify.1", question="Question M?",
        start="2026-12-06T07:00:00Z",
    )
    assert code == 0 and opened["state"] == "opened", opened
    assert opened["entry"]["name"] == ""
    # the limited question's own re-ask in that world: opened (so on the
    # sealed tree too, where the wave's question was the pick)
    code2, opened2 = _later_reask(root, question=QUESTION,
                                  start="2026-12-06T08:00:00Z")
    assert code2 == 0 and opened2["state"] == "opened", opened2
    assert opened2["entry"]["name"] == ""


def _needs_spike(root, run_id: str, key: str, question: str) -> None:
    """A ``needs_spike`` record of a tie world with the question for its
    summary: the tie names the record the row opens from by the summary
    alone, so each ``needs_spike`` record of the world carries its own."""
    from vsdd.state import steps as steps_store

    workflow, subject, rest = key.split("/", 2)
    name, _, attempt = rest.rpartition(".")
    steps_store.store_step(root, {
        "step": {
            "run": run_id, "workflow": workflow, "subject": subject,
            "name": name, "attempt": int(attempt), "method": "implement",
        },
        "status": "needs_spike",
        "summary": question,
        "head": "",
        "data": {},
        "spike_request": sup.spike_request(question),
    }, IMPL, "")


def _tie(root, key: str, limited: str, opened: str) -> None:
    """The tie of one world: the leg's limited question is the question of
    the record ``unit_outcome.blocked_row`` opens the decision from. The
    record is named by the summary alone — every ``needs_spike`` record of
    a tie world carries its own question as its summary, so exactly one
    record's summary equals the row's — and the leg is held to it: its
    limited question is that record's question."""
    workflow, subject, _rest = key.split("/", 2)
    records = steps_list(root, limited, workflow=workflow, subject=subject)
    row = unit_outcome.blocked_row(records)
    assert row is not None and row[1] == "spike_limit", row
    picked = [
        record
        for record in records
        if record.get("status") == "needs_spike"
        and record.get("summary") == row[2]
    ]
    assert len(picked) == 1, (len(picked), row)
    assert str((picked[0].get("step") or {}).get("name", "")) in str(row[3]), row
    asked = spikes_state._limited_question(root, key, opened)
    assert asked == picked[0]["spike_request"]["question"], (asked, row)


def test_the_leg_picks_the_record_the_row_opens_from(tmp_path):
    """The ruling's tie over the round's worlds: in each world where a
    decision is opened, the limited question the leg computes is the
    question of the record ``unit_outcome.blocked_row`` opens the decision
    from. The shapes: the one record, the wave's records under a run whose
    record reads another workflow, three attempts with the decision opened
    from the third, and two step names whose first by path carries the
    row. Each ``needs_spike`` record of a tie world carries its own
    question as its summary, so the record the row opens from is named by
    the summary alone."""
    key = "story/S-9.01/implement.1"
    from vsdd.state import runs as runs_store

    root = _repo.make_project(tmp_path / "one")
    _project(root)
    one = runs_store.run_open(
        root, workflow="story", cycle="", session=story_ready.SESSION,
        request="the story runs", now="2026-12-06T05:00:00Z",
    )["id"]
    _needs_spike(root, one, key, QUESTION)
    _settled_open_spike(root, "fold")
    _end_run(root, one, when="2026-12-06T06:05:00Z")
    _tie(root, key, one, "2026-12-06T06:00:00Z")
    # the wave's records: the workflow of the run record is no part of the
    # pick
    root = _repo.make_project(tmp_path / "wave")
    _project(root)
    wave = runs_store.run_open(
        root, workflow="wave", cycle="", session=story_ready.SESSION,
        request="the wave runs", stories=["S-9.01"],
        now="2026-12-06T05:00:00Z",
    )["id"]
    _needs_spike(root, wave, key, QUESTION)
    _settled_open_spike(root, "fold")
    _end_run(root, wave, when="2026-12-06T06:05:00Z")
    _tie(root, key, wave, "2026-12-06T06:00:00Z")
    # three attempts, the decision opened from the third
    root = _repo.make_project(tmp_path / "attempts")
    _project(root)
    three = runs_store.run_open(
        root, workflow="story", cycle="", session=story_ready.SESSION,
        request="the story runs", now="2026-12-06T05:00:00Z",
    )["id"]
    _needs_spike(root, three, "story/S-9.01/implement.1", "First question?")
    _needs_spike(root, three, "story/S-9.01/implement.2", "Second question?")
    _needs_spike(root, three, "story/S-9.01/implement.3", QUESTION)
    _settled_open_spike(root, "fold")
    _end_run(root, three, when="2026-12-06T06:05:00Z")
    _tie(root, key, three, "2026-12-06T06:00:00Z")
    # two step names: the first final by path carries the row
    root = _repo.make_project(tmp_path / "two-names")
    _project(root)
    two = runs_store.run_open(
        root, workflow="story", cycle="", session=story_ready.SESSION,
        request="the story runs", now="2026-12-06T05:00:00Z",
    )["id"]
    _needs_spike(root, two, "story/S-9.01/implement.1", "First question?")
    _needs_spike(root, two, "story/S-9.01/verify.1", QUESTION)
    _settled_open_spike(root, "fold")
    _end_run(root, two, when="2026-12-06T06:05:00Z")
    _tie(root, key, two, "2026-12-06T06:00:00Z")
