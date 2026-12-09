"""ORCH-1467 (co-final-product-290): a story that depends on a story the
person descoped is admitted, and nothing of it is silent.

The world is the scout's, played through the real commands: a wave of three
stories, the second and the third each naming the first in ``depends_on``;
the first stopped (an open ``blocked`` decision, the red gate's stop shape);
the person's ``vsdd decide blocked.<s> descope`` typed at a terminal — the
real dispatcher with no caller marker, ``stdin_tty`` as the landed tests of
the decide command type one; the real wave survey follows.

Measured on the base c020e44f (2026-12-08): the row answered
``(False, 'waiting on S-9.01')`` for the dependent in the SAME survey and in
the next one, for ever, and the descope's answer was silent. The cells that
move are exactly the stories whose every unmet dependency is a descoped
story of the cycle (ruling D4); a dependency that is open, failed, not yet
delivered, of another cycle, or descoped without a settled decision still
holds its story back, as on the base.

A real ``gh`` and a real ``claude`` are never reached: the dispatcher runs
in this process and the fixtures stand in for the hosts.
"""

from __future__ import annotations

import io
import json

import pytest
from tests.unit import story_ready, wave_project
from tests.unit.gate_project import STORY
from tests.unit.test_fix_wave_descoped_pending import _age_locks
from vsdd.cli import dispatch
from vsdd.state import preconditions
from vsdd.state.cycles import closure_read, closure_update
from vsdd.state.decisions import BLOCKED_REASONS, decision_open

SECOND = "S-9.02"
THIRD = "S-9.03"
FOURTH = "S-9.04"
OUTER = "S-8.01"
FIFTH = "S-9.05"
CYCLE = wave_project.CYCLE
# ORCH-1609: the sentence says what is true in every world. At the settle
# (and on the typed road) it promises nothing a dependent's row may refuse:
# the named stories are told only that they no longer wait on the descoped
# one once the survey has taken it out — never that they are admitted. The
# survey's own answer, after the mark, says it outright.
MESSAGE = ("S-9.02 and S-9.03 name S-9.01 as a dependency: once the wave "
           "survey has taken S-9.01 out, they no longer wait on it.")
SURVEY_MESSAGE = ("S-9.02 and S-9.03 name S-9.01 as a dependency and no "
                  "longer wait on it.")
# The fixed sentence the typed road answers (the measure took its form: it
# reads no catalogue), a fault on the helper included: it names no story,
# and the record is written by then (co-final-product-290-C1-5).
FIXED_SENTENCE = ("the stories that named S-9.01 as a dependency no longer "
                  "wait on it once the wave survey has taken it out; that "
                  "survey names them.")


def _cli(ns, *argv, caller=None):
    """One real dispatch call in this process; the parsed JSON answer."""
    env = {"HOME": str(ns.root.parent)}
    if caller is not None:
        env["VSDD_CALLER"] = caller
    o, e = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(ns.root), *argv], stdout=o, stderr=e,
                         stdin_tty=True, environ=env)
    data = json.loads(o.getvalue()) if o.getvalue().strip() else {}
    return code, data, e.getvalue()


def _caller(ns) -> str:
    return story_ready.write_caller(ns.root)


def _survey(ns, *extra):
    _age_locks(ns)
    code, data, err = _cli(ns, "survey", "wave", "--json", *extra,
                           caller=_caller(ns))
    assert code == 0, (data, err)
    return data


def _person(ns, *argv):
    """The person's line typed at a terminal: no caller marker."""
    code, data, err = _cli(ns, *argv)
    return code, data, err


def _row(ns, story):
    rows = preconditions.check(ns.root, "story", subject=story, cycle=ns.cycle,
                               hooks_alive=None)
    row = next(one for one in rows if one["name"] == "dependencies_delivered")
    return row["met"], row["detail"]


def _world(tmp_path, name, stories=(STORY, SECOND, THIRD), deps=None):
    deps = deps if deps is not None else {SECOND: [STORY], THIRD: [STORY]}
    ns = wave_project.make(tmp_path / name, list(stories), deps=deps)
    decision_open(ns.root, cycle=ns.cycle, kind="blocked",
                  packet="# blocked\n\nStuck.\n", subject=STORY,
                  reason=BLOCKED_REASONS[0])
    return ns


def _descope_first(ns):
    code, data, err = _person(ns, "decide", f"blocked.{STORY}", "descope",
                              "--", "not wanted")
    assert code == 0, (data, err)
    return data


def _closure_of(ns, story):
    return closure_read(ns.root, ns.cycle, "story", story) or {}


def test_descoped_dependency_admits_the_dependents_and_names_them(tmp_path):
    """The world: the person descopes the stopped first story at a terminal;
    the answer names both dependents, the survey's own answer repeats the
    sentence, the mark precedes the dependents in the same survey, and the
    rows admit both at that survey and at the next one — each mover
    counted, and the story whose dependency is still undelivered unmoved."""
    ns = _world(tmp_path, "world", stories=(STORY, SECOND, THIRD, FOURTH),
                deps={SECOND: [STORY], THIRD: [STORY], FOURTH: [SECOND]})
    # the base's answer, still: both dependents wait for ever
    assert _row(ns, SECOND) == (False, f"waiting on {STORY}")
    assert _row(ns, THIRD) == (False, f"waiting on {STORY}")

    # the person's line: the answer is not silent
    data = _descope_first(ns)
    assert (data.get("decision") or {}).get("status") == "rejected", data
    assert (data.get("decision") or {}).get("choice") == "descope", data
    assert data.get("message") == MESSAGE, data

    # a descope that is not yet the survey's mark admits nothing (D4)
    assert not _closure_of(ns, STORY).get("descoped")
    assert _row(ns, SECOND) == (False, f"waiting on {STORY}")

    # the wave survey that follows: the mark written at the first story's
    # turn, the dependents admitted in the same survey
    survey = _survey(ns)
    assert _closure_of(ns, STORY).get("descoped") == f"blocked.{STORY}@{CYCLE}"
    plan = closure_read(ns.root, ns.cycle, "plan", "") or {}
    listed = (plan.get("waves") or {})[ns.wave]
    assert listed.index(STORY) < listed.index(SECOND), listed
    ids = [one.get("id") for one in survey.get("units", [])]
    assert SECOND in ids and THIRD in ids, survey
    notes = (survey.get("config") or {}).get("notes") or []
    assert SURVEY_MESSAGE in notes, survey
    # the cells that moved, each counted: exactly the two dependents
    assert _row(ns, SECOND) == (True, "")
    assert _row(ns, THIRD) == (True, "")
    # the unmoved cell: a dependency still owed (undelivered, undescoped)
    assert _row(ns, FOURTH) == (False, f"waiting on {SECOND}")

    # the next survey answers the same
    survey2 = _survey(ns)
    ids2 = [one.get("id") for one in survey2.get("units", [])]
    assert SECOND in ids2 and THIRD in ids2, survey2
    assert _row(ns, SECOND) == (True, "")
    assert _row(ns, THIRD) == (True, "")


def test_unsettled_descope_and_open_decision_keep_waiting(tmp_path):
    """The bounds hold as on the base (D4): a rejected decision the survey
    has not applied yet, and an open decision of the dependency, both leave
    the dependent waiting."""
    ns = _world(tmp_path, "unsettled")
    assert _row(ns, SECOND) == (False, f"waiting on {STORY}")
    _descope_first(ns)
    assert _row(ns, SECOND) == (False, f"waiting on {STORY}")


def test_failed_dependency_keeps_waiting(tmp_path):
    """A dependency whose story failed — a stage's record stands, no
    delivery, no descope — holds the dependent back as on the base."""
    ns = _world(tmp_path, "failed")
    closure_update(ns.root, ns.cycle, "story", STORY,
                   lambda record: record.setdefault("stages", {}).update(
                       {"red": {"state": "failed", "sha": "a" * 40}}))
    assert _row(ns, SECOND) == (False, f"waiting on {STORY}")


def test_outside_cycle_descoped_dependency_answers_as_on_the_base(tmp_path):
    """A dependency whose story belongs to another cycle answers as on the
    base even where a person descoped it there (ruling D4)."""
    from tests.unit import survey_build_project as sbp

    ns = _world(tmp_path, "outside")
    hot = sbp.open_hotfix(ns.root)
    wave_project._story_file(ns.root, OUTER, cycle=hot)
    closure_update(ns.root, hot, "story", OUTER,
                   lambda record: record.update({"state": "closed",
                                                 "descoped": "blocked.@c-2",
                                                 "closed": "now"}))
    wave_project._story_file(ns.root, FIFTH, cycle=ns.cycle, deps=[OUTER])
    assert _row(ns, FIFTH) == (False, f"waiting on {OUTER}")


def test_merged_delivery_wins_over_the_descope_mark(tmp_path):
    """The one reader's own law (ORCH-921) holds on the row: a closure that
    carries the mark AND ``delivery.merged_sha`` is a delivered dependency."""
    ns = _world(tmp_path, "merged")
    closure_update(ns.root, ns.cycle, "story", STORY,
                   lambda record: (
                       record.update({"descoped": f"blocked.{STORY}@{CYCLE}"}),
                       record.setdefault("delivery", {}).update(
                           {"merged_sha": "b" * 40})))
    assert _row(ns, SECOND) == (True, "")


@pytest.mark.parametrize("kind,choice", [("finding", "descope"),
                                         ("spec-gap", "descope"),
                                         ("merge", "reject")])
def test_every_road_answers_the_dependents(tmp_path, kind, choice):
    """Every road to a descope settles silent-free: the answer names the
    dependents in the same one sentence."""
    ns = _world(tmp_path, f"road-{kind}")
    decision_open(ns.root, cycle=ns.cycle, kind=kind,
                  packet=f"# {kind} {STORY}\n", subject=STORY)
    code, data, err = _person(ns, "decide", f"{kind}.{STORY}", choice, "--",
                              "not wanted")
    assert code == 0, (data, err)
    assert data.get("message") == MESSAGE, data


@pytest.mark.parametrize("choice,note", [("retry", "go"), ("direct", "x")])
def test_non_descope_choices_answer_without_the_sentence(tmp_path, choice,
                                                         note):
    """The status guard (co-final-product-290-C1-1): a settle of the blocked
    decision that is NOT a descope — ``retry`` settles approved, ``direct``
    revises — answers without the dependents' sentence: nothing was
    descoped, and the words would lie."""
    ns = _world(tmp_path, f"guard-{choice}")
    code, data, err = _person(ns, "decide", f"blocked.{STORY}", choice,
                              "--", note)
    assert code == 0, (data, err)
    assert data.get("message") == "", data
    assert "no longer wait" not in json.dumps(data), data


def test_a_hotfix_story_of_another_cycle_is_not_named(tmp_path):
    """The cycle filter (co-final-product-290-C1-1): a story of another OPEN
    cycle — the hotfix's — that names S-9.01 as a dependency is named
    neither in the decide answer nor in the wave survey's notes, while the
    cycle's own dependents S-9.02 and S-9.03 are; the hotfix story waits on
    its dependency as on the base (ruling D4)."""
    from tests.unit import survey_build_project as sbp

    ns = _world(tmp_path, "hotfix-named", stories=(STORY, SECOND, THIRD))
    hot = sbp.open_hotfix(ns.root)
    wave_project._story_file(ns.root, OUTER, cycle=hot, deps=[STORY])

    data = _descope_first(ns)
    assert data.get("message") == MESSAGE, data

    survey = _survey(ns)
    notes = (survey.get("config") or {}).get("notes") or []
    assert SURVEY_MESSAGE in notes, survey
    assert not any(OUTER in note for note in notes), survey
    # the other direction of (D4), held (co-final-product-290-C2-3): the
    # hotfix story waits on its dependency as on the base, the mark written
    assert _closure_of(ns, STORY).get("descoped") == f"blocked.{STORY}@{CYCLE}"
    rows = preconditions.check(ns.root, "story", subject=OUTER, cycle=hot,
                               hooks_alive=None)
    row = next(one for one in rows if one["name"] == "dependencies_delivered")
    assert (row["met"], row["detail"]) == (False, f"waiting on {STORY}")


@pytest.mark.parametrize("deps", [[STORY, THIRD], [THIRD, STORY]])
def test_a_descoped_dependency_beside_an_open_one_admits_nothing(tmp_path, deps):
    """(D4), the forbidden direction: a story is never admitted while ANOTHER
    of its dependencies is still owed. The fourth story names the descoped
    first story and the open third: after the person's descope and the
    survey's mark the row waits on the third alone, in either order of the
    list, and the story's own survey opens no run; the second story, whose
    only dependency is the descoped one, is admitted."""
    ns = _world(tmp_path, "mixed", stories=(STORY, SECOND, THIRD, FOURTH),
                deps={SECOND: [STORY], FOURTH: deps})
    assert _row(ns, FOURTH)[0] is False
    _descope_first(ns)
    _survey(ns)
    assert _closure_of(ns, STORY).get("descoped") == f"blocked.{STORY}@{CYCLE}"
    assert _row(ns, SECOND) == (True, "")
    assert _row(ns, FOURTH) == (False, f"waiting on {THIRD}")
    _age_locks(ns)
    code, data, err = _cli(ns, "survey", "story", "--subject", FOURTH,
                           "--json", caller=_caller(ns))
    assert code == 1, (data, err)
    assert not data.get("run_id"), data
    unmet = [(one["name"], one["detail"])
             for one in data.get("preconditions") or [] if not one["met"]]
    assert unmet == [("dependencies_delivered", f"waiting on {THIRD}")], data


def test_a_dependent_still_owed_by_another_dependency_is_promised_nothing(
        tmp_path):
    """ORCH-1609, the diamond (the report's world a23): the fourth story
    names the descoped first story AND the open third, and its row keeps
    waiting on the third. The sentence names it among the dependents but
    promises nothing its row then refuses: the words say only that the named
    stories no longer wait on the descoped one once the wave survey has
    taken it out — never that they are admitted."""
    ns = _world(tmp_path, "diamond", stories=(STORY, SECOND, THIRD, FOURTH),
                deps={SECOND: [STORY], FOURTH: [STORY, THIRD]})
    assert _row(ns, FOURTH) == (False, f"waiting on {STORY}, {THIRD}")

    data = _descope_first(ns)
    assert data.get("message") == (
        f"{SECOND} and {FOURTH} name {STORY} as a dependency: once the wave "
        f"survey has taken {STORY} out, they no longer wait on it."), data
    assert "admitted" not in str(data.get("message")), data

    survey = _survey(ns)
    notes = (survey.get("config") or {}).get("notes") or []
    assert notes == [
        f"{SECOND} and {FOURTH} name {STORY} as a dependency and no longer "
        f"wait on it.",
    ], survey
    # the rows: the second admitted over the descoped first, the fourth
    # still waiting on the open third — the sentence never said otherwise
    assert _row(ns, SECOND) == (True, "")
    assert _row(ns, FOURTH) == (False, f"waiting on {THIRD}")


def test_a_delivered_and_a_descoped_dependent_are_named_nowhere(tmp_path):
    """ORCH-1609 (the report's world b3): a dependent that holds a merged
    delivery and one that carries the descoped mark itself are named in
    neither answer — only the unsettled dependents are."""
    ns = _world(tmp_path, "dependents-states",
                stories=(STORY, SECOND, THIRD, FOURTH),
                deps={SECOND: [STORY], THIRD: [STORY], FOURTH: [STORY]})
    closure_update(ns.root, ns.cycle, "story", SECOND,
                   lambda record: record.setdefault("delivery", {}).update(
                       {"merged_sha": "c" * 40}))
    closure_update(ns.root, ns.cycle, "story", THIRD, lambda record: (
        record.update({"state": "closed",
                       "descoped": f"blocked.{THIRD}@{CYCLE}",
                       "closed": "now"})))

    data = _descope_first(ns)
    assert data.get("message") == (
        f"{FOURTH} names {STORY} as a dependency: once the wave survey has "
        f"taken {STORY} out, it no longer waits on it."), data

    survey = _survey(ns)
    notes = (survey.get("config") or {}).get("notes") or []
    assert notes == [
        f"{FOURTH} names {STORY} as a dependency and no longer waits on it.",
    ], survey


def test_where_the_survey_keeps_the_story_the_settle_stays_true(tmp_path):
    """ORCH-1609 (the report's world kept): the terminal answers the settle
    before the survey has taken anything out; where the survey then KEEPS
    the story — its worktree stands on another branch — the settle's words
    stay true, the survey answers with its refusal alone, and nothing is
    taken out."""
    import os
    import subprocess

    from vsdd.state import worktrees

    ns = _world(tmp_path, "kept")
    tree = worktrees.story_path(ns.root, STORY)
    assert (tree / ".git").exists()
    env = dict(os.environ, GIT_CONFIG_GLOBAL=str(tmp_path / "gitconfig"),
               GIT_CONFIG_NOSYSTEM="1")
    subprocess.run(["git", "-C", str(tree), "checkout", "-q", "-b",
                    "play/another-branch"], check=True, capture_output=True,
                   env=env)

    data = _descope_first(ns)
    assert data.get("message") == MESSAGE, data

    survey = _survey(ns)
    notes = (survey.get("config") or {}).get("notes") or []
    assert not any("no longer wait" in note for note in notes), survey
    # nothing was taken out: no mark, and the dependent waits as before
    assert not _closure_of(ns, STORY).get("descoped")
    assert _row(ns, SECOND) == (False, f"waiting on {STORY}")


def _typed(rendered):
    """The additionalContext the decisions rule answers with."""
    return ((rendered or {}).get("hookSpecificOutput") or {}).get(
        "additionalContext", "")


def test_a_typed_descope_names_the_dependents(tmp_path):
    """co-final-product-290-C1-5: the road the packet's settle line names
    first — the decision typed in the session — is answered with the
    dependents' words too: the rule's context appends the fixed sentence
    behind the recorded sentence (through the hook entry in process, as the
    landed decisions test plays a typed decision). The form is the
    measure's: the hook's whole call with the helper's read, on a
    specification of two thousand stories with the catalogue's index cold,
    took 4.004, 4.004 and 4.007 s at the runner's own deadline, so the typed
    road composes no catalogue read and answers the fixed sentence, which
    names no story; the wave survey names them."""
    from tests.hooks.test_rules_order_decisions import call

    ns = _world(tmp_path, "typed-named")
    code, err, rendered = call(str(ns.root),
                               f"blocked.{STORY} descope -- not wanted")
    assert code == 0, err
    text = _typed(rendered)
    assert text.startswith(
        f"vsdd-factory: decision blocked.{STORY} is recorded: "
        f"descope -- not wanted."), text
    assert f". {FIXED_SENTENCE} next:" in text, text
    assert ((rendered or {}).get("systemMessage")
            == f"vsdd-factory: decision blocked.{STORY} recorded: descope")


@pytest.mark.parametrize(
    "kind,typed,recorded",
    [("blocked", "retry -- go", "retry -- go."),
     ("blocked", "direct -- once more", "direct -- once more."),
     ("blocked", "open-spike name=spike-a", "open-spike name=spike-a."),
     ("finding", "direct -- go to the row", "direct -- go to the row."),
     ("spec-gap", "amend", "amend."),
     ("merge", "approve", "approve.")],
    ids=["blocked-retry", "blocked-direct", "blocked-open-spike",
         "finding-direct", "spec-gap-amend", "merge-approve"])
def test_a_typed_non_descope_names_no_dependent(tmp_path, kind, typed,
                                                recorded):
    """The typed road's status guard (co-final-product-290-C1-5): a settle
    that is no descope — a ``retry``, a ``direct``, an ``open-spike``, a
    finding's ``direct``, a spec-gap's ``amend``, a merge's ``approve`` —
    appends no dependents' words behind the recorded sentence, on the typed
    road either: nothing was descoped, and the words would lie. The fixed
    sentence carries no story id, so asserting its absence is what the
    dropped guard turns red (MESSAGE and S-9.02 stay absent either way)."""
    from tests.hooks.test_rules_order_decisions import call

    ns = _world(tmp_path, "typed-plain")
    decision_open(ns.root, cycle=ns.cycle, kind=kind,
                  packet=f"# {kind} {STORY}\n", subject=STORY,
                  reason=BLOCKED_REASONS[0] if kind == "blocked" else "")
    code, err, rendered = call(str(ns.root), f"{kind}.{STORY} {typed}")
    assert code == 0, err
    text = _typed(rendered)
    assert text.startswith(
        f"vsdd-factory: decision {kind}.{STORY} is recorded: {recorded}"), text
    assert FIXED_SENTENCE not in text, text
    assert "no longer wait" not in text, text


def test_a_typed_merge_maintain_names_no_dependent(tmp_path):
    """The typed road's story-grammar guard (co-final-product-290-C1-5):
    ``merge.maintain reject`` — the batch decision row_maintain.py really
    opens and a person really rejects — is settled ``rejected`` on the
    typed road, and its unit fits no story grammar: no dependents' words
    ride the recorded sentence."""
    from tests.hooks.test_rules_order_decisions import call

    ns = _world(tmp_path, "typed-maintain")
    decision_open(ns.root, cycle=ns.cycle, kind="merge",
                  packet="# merge maintain\n", subject="maintain")
    code, err, rendered = call(str(ns.root), "merge.maintain reject")
    assert code == 0, err
    text = _typed(rendered)
    assert text.startswith(
        "vsdd-factory: decision merge.maintain is recorded: reject."), text
    assert FIXED_SENTENCE not in text, text
    assert "no longer wait" not in text, text


def test_the_typed_words_ask_a_settle_road_and_a_resolved_cycle():
    """The typed road's kind guard and cycle guard, reached directly
    (co-final-product-290-C1-5, part 3): the words are composed only for a
    settled, rejected decision of a settle road — a ``brief`` or ``spec``
    decision's ``drop`` is a rejected settle of a kind that takes no
    dependents out — and only where the typed id's cycle was resolved."""
    from vsdd.rules.decisions import _dependents_sentence

    assert _dependents_sentence(
        {"status": "rejected", "id": f"brief.{STORY}"}, f"{STORY}@{CYCLE}") == ""
    assert _dependents_sentence(
        {"status": "rejected", "id": f"spec.{STORY}"}, f"{STORY}@{CYCLE}") == ""
    assert _dependents_sentence(
        {"status": "rejected", "id": f"blocked.{STORY}"}, "") == ""


def test_an_unreadable_dependent_is_named_and_the_settle_stands(tmp_path):
    """co-final-product-290-r2-C1-2: a dependent whose closure cannot be
    read counts as unsettled and is named — the settle answers its own
    sentence and never an internal error, the record standing by then
    (the store's fault would otherwise leave the descope recorded, the
    flush undone and the answer the internal error)."""
    ns = _world(tmp_path, "unreadable-closure")
    closure = (ns.root / ".factory" / "cycles" / ns.cycle / "units"
               / f"story.{SECOND}.json")
    closure.write_text("{ not json", encoding="utf-8")
    data = _descope_first(ns)
    assert (data.get("decision") or {}).get("status") == "rejected", data
    assert data.get("message") == MESSAGE, data


def test_a_fault_on_the_helper_never_fails_the_hook_closed(tmp_path,
                                                           monkeypatch):
    """The record is written before the words are composed, and the typed
    road reads no catalogue since the measure: with a fault planted on the
    helper the hook still answers, the fixed sentence that names no story,
    and never fails closed for the sentence's sake."""
    import vsdd.state.surveys.units as units_module
    from tests.hooks.test_rules_order_decisions import call
    from vsdd.state.store import StoreError

    def planted(*args, **kwargs):
        raise StoreError("planted fault on the read")

    monkeypatch.setattr(units_module, "dependents_sentence", planted)
    ns = _world(tmp_path, "typed-fault")
    code, err, rendered = call(str(ns.root),
                               f"blocked.{STORY} descope -- not wanted")
    assert code == 0, err
    text = _typed(rendered)
    assert text.startswith(
        f"vsdd-factory: decision blocked.{STORY} is recorded: "
        f"descope -- not wanted."), text
    assert FIXED_SENTENCE in text, text
    assert SECOND not in text, text


def test_no_other_key_of_the_closure_is_the_descope_mark(tmp_path):
    """(D4), the forbidden direction, by the reader's own key: a stopped
    dependency whose closure carries every other thing a story's closure can
    carry, each key in the shape its writer gives it — the pointer to the
    open decision its stop opened (``state/checkpoint.py`` writes it as
    ``decision``); a position; a finished and a failed stage; a verdict;
    flaky tests; a stuck streak; who admitted it; the adoption conflict the
    team survey writes (``adoption``, the kind, its detail and its stamp);
    a delivery that waits for its merge, by its ``state`` and ``pushed``,
    with the pull request open (``pr``), the ``head`` and ``patch_id`` the
    delivery measured (the patch-id ``git patch-id`` gives, forty hex
    digits), a wait for a person (``needs_person``) and the ``detail`` of
    it, the unapproved dependency entries the wait lists (``dependencies``,
    one entry text ``<ecosystem>:<name> <spec>`` each, as
    ``dependencies.entry_text`` gives it), the hand commits brought in from
    outside (``hand_commits``, a commit and its author each) and the rebase
    record (``rebased``, from, to, base, onto and its built flag) — carries
    no descope mark and no merged delivery: the dependent waits, as on the
    base. A reader that took any one of those keys, in the shape its writer
    gives it, for the mark is held by this test's row assertions
    (ORCH-1775: the reviewer's n01 on ``adoption``, n03 on ``pr``, n04 on
    ``needs_person``, and every other key beside). THE KEYS NO TEST HOLDS,
    AND WHY: the story keys ``proven``, ``release``, ``baseline`` and
    ``waves`` no writer of a story's closure writes (the verify, release,
    plan and import closures carry them; the one reader reads story
    closures only, by ``closure_read(root, cycle, "story", ...)``), so a
    reader that took one of those for the mark fires on no product state;
    the delivery keys ``merged_by`` and ``landed`` are written only beside
    ``merged_sha`` (``deliver.py::_remember_merged`` takes them as the
    adoption's ``extra``, from ``adopt.by_tool`` and ``adopt.landed``, when
    the delivery merges) and the reader holds a merged delivery apart by
    its ``merged_sha``, so a reader that took either for the mark answers
    the same row on every product state; and the closed stamp
    rides this test's hand-closed step in the shape ``checkpoint.py`` gives
    it, ``state`` closed and ``closed`` stamped together — a closure stamped
    closed without its ``state`` closed is no product state."""
    stamp = "2026-12-08T13:13:00Z"
    ns = _world(tmp_path, "every-key")
    closure_update(ns.root, ns.cycle, "story", STORY, lambda record: (
        record.update({
            "decision": f"blocked.{STORY}", "position": "green",
            "verdict": {"outcome": "blocked"}, "flaky": ["tests/t.py::t"],
            "stuck": {"count": 2, "run": ns.run, "stages": "s",
                      "settled": "d"},
            "admitted_by": record.get("admitted_by") or "plan",
            "adoption": {"kind": "conflict",
                         "detail": "the arrival conflicts", "at": stamp},
            "delivery": {"state": "awaiting_merge", "pushed": "c" * 40,
                         "pr": "https://hosts.example.invalid/w/pulls/9",
                         "head": "c" * 40,
                         "patch_id": "8ba58ba58f0e7d1c2b9ac7d4e5f60718293a4b5c",
                         "needs_person": "protected_path",
                         "detail": "stopped for the protected path",
                         "dependencies": ["npm:left-pad ^1.3.0"],
                         "hand_commits": [{"commit": "d" * 40,
                                           "author": "Ada Lovelace "
                                                     "<ada@example.invalid>"}],
                         "rebased": {"from": "e" * 40, "to": "f" * 40,
                                     "base": "9" * 40, "onto": "7" * 40,
                                     "built": True}}}),
        record.setdefault("stages", {}).update({
            "red": {"state": "done", "sha": "a" * 40},
            "green": {"state": "failed", "sha": "b" * 40}})))
    record = _closure_of(ns, STORY)
    assert record.get("decision") == f"blocked.{STORY}", record
    assert record.get("adoption", {}).get("kind") == "conflict", record
    delivery = record.get("delivery") or {}
    assert delivery.get("pr") and delivery.get("needs_person"), record
    assert delivery.get("patch_id") == \
        "8ba58ba58f0e7d1c2b9ac7d4e5f60718293a4b5c", record
    assert delivery.get("dependencies") == ["npm:left-pad ^1.3.0"], record
    assert delivery.get("hand_commits")[0]["commit"] == "d" * 40, record
    assert (delivery.get("rebased") or {}).get("onto") == "7" * 40, record
    assert (delivery.get("rebased") or {}).get("built") is True, record
    assert not record.get("descoped"), record
    assert not delivery.get("merged_sha"), record
    assert _row(ns, SECOND) == (False, f"waiting on {STORY}")
    # Closed by hand with no mark and no merged delivery (a state no road
    # of the product writes), stamped closed as ``checkpoint.py`` stamps
    # its own closings: no descoped story either, and a reader that took
    # the closed stamp for the mark fails on this row assertion too.
    closure_update(ns.root, ns.cycle, "story", STORY,
                   lambda record: record.update({"state": "closed",
                                                 "closed": stamp}))
    assert _closure_of(ns, STORY).get("state") == "closed"
    assert _row(ns, SECOND) == (False, f"waiting on {STORY}")


SIXTH = "S-9.06"


@pytest.mark.parametrize("deps", [[STORY, SECOND, THIRD],
                                  [THIRD, STORY, SECOND],
                                  [STORY, THIRD, SECOND],
                                  [STORY, SECOND, SIXTH, THIRD],
                                  [THIRD, SIXTH, STORY, SECOND]])
def test_descoped_dependencies_beside_one_still_owed_admit_nothing(
        tmp_path, deps):
    """(D4), the forbidden direction with more than two dependencies: the
    fourth story names two or three stories the person descoped and the
    open third. With two or with three of its dependencies descoped, the
    one that is still owed holds it back: the row waits on the third alone.
    The third stands first, in the middle and last in the lists of three,
    and first and last alone in the lists of four."""
    gone = [one for one in deps if one != THIRD]
    ns = _world(tmp_path, "many", stories=(*gone, THIRD, FOURTH),
                deps={FOURTH: deps})
    _descope_first(ns)
    for one in (each for each in gone if each != STORY):
        decision_open(ns.root, cycle=ns.cycle, kind="blocked",
                      packet="# blocked\n\nStuck.\n", subject=one,
                      reason=BLOCKED_REASONS[0])
        code, data, err = _person(ns, "decide", f"blocked.{one}", "descope",
                                  "--", "not wanted")
        assert code == 0, (data, err)
    _survey(ns)
    for one in gone:
        assert _closure_of(ns, one).get("descoped") == (
            f"blocked.{one}@{CYCLE}")
    assert _row(ns, FOURTH) == (False, f"waiting on {THIRD}")


@pytest.mark.parametrize("owed", ["absent", "unadmitted"])
def test_a_dependency_with_no_file_or_no_closure_is_still_owed(tmp_path,
                                                                owed):
    """(D4), the forbidden direction at the row's second read: the fourth
    story names the descoped first story and a fifth that has no story file
    (``absent``), or a story file of this cycle and no closure
    (``unadmitted``). Neither is a descoped story: the row waits on the
    fifth alone, while the second story, whose only dependency is the
    descoped one, is admitted."""
    ns = _world(tmp_path, f"owed-{owed}", stories=(STORY, SECOND, FOURTH),
                deps={SECOND: [STORY], FOURTH: [STORY, FIFTH]})
    if owed == "unadmitted":
        wave_project._story_file(ns.root, FIFTH, cycle=ns.cycle)
    _descope_first(ns)
    _survey(ns)
    assert _closure_of(ns, STORY).get("descoped") == f"blocked.{STORY}@{CYCLE}"
    assert _closure_of(ns, FIFTH) == {}
    assert _row(ns, SECOND) == (True, "")
    assert _row(ns, FOURTH) == (False, f"waiting on {FIFTH}")


def test_no_count_of_descoped_dependencies_outweighs_one_still_owed(tmp_path):
    """(D4), the forbidden direction by the count, FROM ONE TO TWELVE AND NO
    FURTHER: the person descoped twelve stories of the cycle. For every
    count from one to twelve a story names that many of them and the open
    third, which stands first, in the middle or last of its list (for a
    count of one the middle list is the first list again). Not one of the
    thirty-six is admitted: each waits on the third alone. The test's name
    says more than the test holds and is left as it is, because a row of
    the round's table names it: a count of thirteen or more descoped
    dependencies beside one still owed, and a cap on how many unmet
    dependencies are judged, are held by no test of this file."""
    gone = [STORY, *(f"S-9.{number}" for number in range(11, 22))]
    waiting = {}
    for count in range(1, len(gone) + 1):
        for place, at in (("first", 0), ("middle", count // 2),
                          ("last", count)):
            named = gone[:count]
            waiting[f"S-7.{len(waiting) + 1:02d}"] = (
                place, [*named[:at], THIRD, *named[at:]])
    ns = _world(tmp_path, "count", stories=(*gone, THIRD, *waiting),
                deps={story: deps for story, (_, deps) in waiting.items()})
    _descope_first(ns)
    for one in gone[1:]:
        decision_open(ns.root, cycle=ns.cycle, kind="blocked",
                      packet="# blocked\n\nStuck.\n", subject=one,
                      reason=BLOCKED_REASONS[0])
        code, data, err = _person(ns, "decide", f"blocked.{one}", "descope",
                                  "--", "not wanted")
        assert code == 0, (data, err)
    _survey(ns)
    for one in gone:
        assert _closure_of(ns, one).get("descoped") == (
            f"blocked.{one}@{CYCLE}")
    wrong = [(len(deps) - 1, place, _row(ns, story))
             for story, (place, deps) in waiting.items()
             if _row(ns, story) != (False, f"waiting on {THIRD}")]
    assert not wrong, wrong


HUNDRED = [*(f"S-5.{number:02d}" for number in range(1, 51)),
           *(f"S-6.{number:02d}" for number in range(1, 51))]
MARK_STAMP = "2026-12-08T14:56:00Z"


@pytest.mark.parametrize("at", [0, 50, 100], ids=["first", "middle", "last"])
def test_a_hundred_descoped_dependencies_beside_one_still_owed_wait_on_it(
        tmp_path, at):
    """(D4), the forbidden direction at a far count (ORCH-1775): one case of
    a hundred descoped stories of the cycle beside the open third, with the
    owed one FIRST, IN THE MIDDLE and LAST of the fourth story's
    ``depends_on``; the marks are written exactly as the survey writes them
    (``state`` closed, the closed stamp, ``descoped`` naming the story's own
    blocked decision), over ids S-5.01 to S-6.50, the grammar's two digits
    after the dot. The row waits on the third in every place. The case turns
    the maker's thirteenth red in all three places, and with it the
    reviewer's n06 (only the first sixteen unmet dependencies judged: the
    owed third stands past the cap in the middle and last), n07 (only the
    first sixty-four judged: red with the owed third LAST alone), n08 (admit
    when more than sixteen are unmet) and n09 (the same admission at the
    larger cap of sixty-four). WHAT NO TEST OF THE ROUND HOLDS: a threshold
    above the case's size — the reviewer's n10, admitting when more than a
    hundred are unmet, stays green here too: no finite case closes the
    family, and one case at a hundred closes thirteen and every round-number
    cap below a hundred."""
    deps = [*HUNDRED[:at], THIRD, *HUNDRED[at:]]
    ns = _world(tmp_path, f"hundred-{at}", stories=(*HUNDRED, THIRD, FOURTH),
                deps={FOURTH: deps})
    for one in HUNDRED:
        closure_update(ns.root, ns.cycle, "story", one,
                       lambda record, mark=one: record.update(
                           {"state": "closed", "closed": MARK_STAMP,
                            "descoped": f"blocked.{mark}@{ns.cycle}"}))
    assert _row(ns, FOURTH) == (False, f"waiting on {THIRD}")


def test_a_marked_closure_of_the_same_id_in_another_cycle_is_not_the_mark(
        tmp_path):
    """(D4), the reviewer's n05 (ORCH-1775): the hotfix cycle's closure of
    the same story id carries the survey's descope mark while this cycle's
    closure of the id carries none: the dependent waits, as on the base. The
    one reader reads the closure in the cycle the story file's frontmatter
    names, this cycle's; a reader that took the mark from another cycle's
    closure of the id fails on the row assertion."""
    from tests.unit import survey_build_project as sbp

    ns = _world(tmp_path, "other-cycle", stories=(STORY, SECOND, THIRD))
    hot = sbp.open_hotfix(ns.root)
    closure_update(ns.root, hot, "story", STORY, lambda record: record.update(
        {"state": "closed", "closed": MARK_STAMP,
         "descoped": f"blocked.{STORY}@{hot}"}))
    hot_record = closure_read(ns.root, hot, "story", STORY) or {}
    assert hot_record.get("descoped") == f"blocked.{STORY}@{hot}", hot_record
    assert not _closure_of(ns, STORY).get("descoped")
    assert _row(ns, SECOND) == (False, f"waiting on {STORY}")
