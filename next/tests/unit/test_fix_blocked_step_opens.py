"""ORCH-637 part (1), the round fix-blocked-step-opens: the decision opens at
once where a story's step returned blocked, kind ``conflict``, behind the red
gate's ``no red test`` or ``red by removal`` -- a second run of the same step
cannot cure that honestly, so no second agent is spent.

Measured on the base cd133da39 (2026-12-05, cells of
``play_blocked_step.py``): at the first run the checkpoint answered ``partial``
and opened nothing (s01, s02, w01, w02); the ruled cases here are red on that
base for the entry's reason, and so is each removal form alone, the place form
and the gone-test form, one case per form. The bound cases (s03 to s11,
delivered, longer line, capitalised line) are green on the base and stay
green: each is held by equality of two plays in one process, the second with
the new row stood off.

Everything runs through the real ``vsdd survey`` and ``vsdd checkpoint`` with
the landed builders, in process, with a scratch HOME and a caller marker: no
test here starts a session, and no real claude is reachable (ORCH-417).
"""

from __future__ import annotations

import ast
import inspect
import json
import random
from pathlib import Path

import pytest

from tests.design import design_path

from . import survey_build_project as sbp
from . import story_progress, story_ready
from . import gate_project
from . import test_fix_red_by_removal as rbr
from .test_fix_feature_dead_end import _cli, _person_cli, _survey, _world
from .story_ready import make_project as make_story_project

from vsdd.state import packets, unit_outcome
from vsdd.state.cycles import closure_read
from vsdd.state.decisions import decisions_list

STORY = story_progress.STORY
CYCLE = story_progress.CYCLE
WAVE = "W-01"

NO_RED = "no red test"
# The red gate's two removal forms (gates/gatelib.py's removal_lines block),
# each kept alone in one case: the place form and the gone-test form.
REMOVAL = ("red by removal: tally/stats.py: the tests step took out what the "
           "story's base holds; a stub adds and takes nothing out")
GONE_FORM = ("red by removal: tests/test_stats.py::test_mean_raises_on_empty: "
             "a test of the story's base is gone; a wrong test of the base "
             "is the test-defects step's, after the first freeze")
# The gate's third removal line, written since co-final-product-237 (a base
# test the tests step switched off in place).
SKIPPED_FORM = ("red by removal: tests/test_stats.py::test_mean_raises_on_empty: "
                "a test of the story's base is skipped")
CAPITALISED = "Red by removal: tally/stats.py: the tests step took out a base test"
LONGER = "the gate said no red test today, so the step stopped to ask"
HALF = "fewer than half of the non-exempt new tests are red (1 of 3)"

# The step schema's own caps (step-result.schema.json): the reason is 600 at
# most and the question 400. The ruled cases store both at their full length,
# so the packet's evidence line is proved to hold them uncut.
REASON = ("The story's behaviour is already delivered on base: every criterion "
          "passes without a new red, and a deliberate failure would be "
          "fabricated. " * 7)[:600]
QUESTION = ("Close the story as already delivered, or take the behaviour out "
            "of the base so the story delivers it itself? " * 6)[:400]

SUMMARY = ("a step stopped at the red gate with no honest red: "
           "a second run cannot cure it")
DETAIL = f"step tests stopped: conflict: {REASON} It asks: {QUESTION}"


# ------------------------------------------------------------ the helpers ---


def _env(root):
    key = story_ready.write_caller(root)
    return {"HOME": str(Path(root).parent), "VSDD_CALLER": key}


def _call(root, *args):
    code, out, err = story_ready.run_vsdd(root, *args, "--json", environ=_env(root))
    try:
        data = json.loads(out) if out.strip() else {}
    except ValueError:
        data = {"raw": out[:200]}
    return code, data, err


def _red(sha, failures, passed=False):
    return story_progress.gate_entry("red", sha, passed=passed, failures=list(failures))


def _step(root, run, name="tests", *, kind="conflict", gates=None, attempt=1,
          status="blocked", reason=REASON, question=QUESTION,
          method="failing-tests", carry_blocked=False):
    blocked = None
    if status == "blocked" or carry_blocked:
        blocked = {"kind": kind, "reason": reason}
        if question:
            blocked["question"] = question
    return story_progress.step(
        root, run, name, status=status, attempt=attempt, method=method,
        gates=gates, blocked=blocked, summary=f"{name} {status}",
        agent_type="vsdd-factory:test-writer", head_sha=sbp.head_of(root))


def _survey_story(root):
    """One story survey that must start; the run id back."""
    code, data, err = _call(root, "survey", "story", "--subject", STORY)
    assert (code, data.get("ok")) == (0, True), (code, data, err)
    return data["run_id"]


def _story_shape_run(root, *, failures=(NO_RED,), kind="conflict", name="tests",
                     status="blocked", attempt=1, question=QUESTION):
    """Survey, one blocked tests step with the shape, checkpoint: the
    checkpoint's answer back."""
    run = _survey_story(root)
    _step(root, run, name, kind=kind, status=status, attempt=attempt,
          gates=[_red(sbp.head_of(root), list(failures))], question=question)
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    return closed


def _open_blocked_decisions(root):
    """The open ``blocked.<story>`` records of the cycle, by plain id."""
    found = []
    for qualified, record in decisions_list(root, cycle=CYCLE):
        ident = qualified.split("@", 1)[0]
        if ident == f"blocked.{STORY}" and record.get("status") == "open":
            found.append((qualified, record))
    return found


def _packet_evidence_first_line(root, ident):
    path = Path(root) / ".factory" / "cycles" / CYCLE / "decisions" / f"{ident}.md"
    text = path.read_text(encoding="utf-8")
    body = text.split("## The evidence", 1)[1].strip().splitlines()
    return body[0] if body else ""


def _assert_ruled_opening(root, closed):
    """What the ruled cells answer at the first run: the checkpoint's status,
    its decisions, next, the stored decision's reason and the closure's
    pointer, and the packet's evidence line whole."""
    assert closed["status"] == "blocked", closed
    ids = [d["id"] for d in closed["decisions"]]
    assert ids == [f"blocked.{STORY}"], closed
    assert closed["next"]["kind"] == "human", closed
    row = closed["decisions"][0]
    assert row["summary"] == SUMMARY, closed
    assert len(row["summary"]) < 90, row
    opened = _open_blocked_decisions(root)
    assert len(opened) == 1, opened
    _qualified, record = opened[0]
    assert record["reason"] == "stuck", record
    closure = closure_read(root, CYCLE, "story", STORY) or {}
    assert closure.get("decision") == f"blocked.{STORY}", closure
    line = _packet_evidence_first_line(root, f"blocked.{STORY}")
    assert line == DETAIL, line
    assert REASON in line and QUESTION in line, line


# ------------------------------------------------- the ruled cells, red first --


@pytest.mark.parametrize("key", ["s01-no-red-test", "s02-red-by-removal"])
def test_the_ruled_story_cell_opens_at_the_first_run(tmp_path, key):
    """s01 (``no red test``) and s02 (the removal line alone, so the removal
    clause of the rule is what opens it): the story cell opens
    ``blocked.<story>`` at the first run, with the step's own reason and
    question in the packet; the next survey refuses while the decision
    waits. Red on the base: the first run opened nothing."""
    root = make_story_project(tmp_path / key)
    failures = [NO_RED] if key == "s01-no-red-test" else [REMOVAL]
    closed = _story_shape_run(root, failures=failures)
    _assert_ruled_opening(root, closed)

    code, data, err = _call(root, "survey", "story", "--subject", STORY)
    assert data.get("ok") is False, (code, data, err)
    assert f"story {STORY} waits on decision blocked.{STORY}" in str(data.get("error", "")), data


@pytest.mark.parametrize("key", ["w01-no-red-test", "w02-red-by-removal"])
def test_the_ruled_wave_cell_opens_the_story_decision_at_the_first_run(tmp_path, key):
    """w01 (``no red test``) and w02 (the removal line alone, so the removal
    clause of the rule is what opens it): in a wave run the member's cell
    opens the story's decision at the first run. Red on the base:
    ``partial`` and nothing."""
    root = sbp.make(tmp_path / key)
    sbp.plan_waves(root, {WAVE: [STORY]})
    sbp.admit(root)
    failures = [NO_RED] if key == "w01-no-red-test" else [REMOVAL]
    code, data, err = _call(root, "survey", "wave")
    assert (code, data.get("ok", True)) == (0, True), (code, data, err)
    run = data["run_id"]
    _step(root, run, gates=[_red(sbp.head_of(root), failures)])
    code, closed, cerr = _call(root, "checkpoint", "wave", "--run", run)
    assert code == 0, (closed, cerr)
    _assert_ruled_opening(root, closed)


@pytest.mark.parametrize("key, line", [
    ("place-form", REMOVAL),
    ("gone-test-form", GONE_FORM),
    ("skipped-test-form", SKIPPED_FORM),
])
def test_each_removal_form_alone_opens_at_the_first_run(tmp_path, key, line):
    """One case per gate form of the removal mark, each alone in the
    failures: the place form (``red by removal: <place>: the tests step took
    out ...``) and the gone-test form (``red by removal: <identity>: a test
    of the story's base is gone; ...``). Each opens ``blocked.<story>`` at
    the first run, with the ruled summary and the packet line whole. Red on
    the base cd133da3: there the first run opened nothing. The skipped-test
    form (``red by removal: <identity>: a test of the story's base is
    skipped``) is the gate's third, written since co-final-product-237: it
    begins with the same mark and opens the same decision."""
    root = make_story_project(tmp_path / key)
    closed = _story_shape_run(root, failures=[line])
    _assert_ruled_opening(root, closed)


def test_two_failed_red_entries_where_only_the_second_holds_the_line(tmp_path):
    """The row reads every failure line of every failed red entry: here the
    first entry holds the half rule alone and the second holds the mark.
    Red on the base: nothing opened at the first run."""
    root = make_story_project(tmp_path / "two-entries")
    run = _survey_story(root)
    head = sbp.head_of(root)
    _step(root, run, gates=[_red(head, [HALF]), _red(head, [NO_RED])])
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    _assert_ruled_opening(root, closed)


def test_a_mark_on_a_passed_entry_is_not_the_stop_behind_a_markless_failed_one(tmp_path):
    """The walk's failed-entry clause (B4): a mark line on an entry that
    PASSED does not open the stop -- the record's last red entry failed and
    holds the half rule alone, so nothing opens at the first run, through
    the real survey and checkpoint."""
    root = make_story_project(tmp_path / "b4-world")
    run = _survey_story(root)
    _step(root, run, gates=[_red_entry(root, [NO_RED], passed=True),
                            _red_entry(root, [HALF])])
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    assert closed["status"] == "partial", closed
    assert closed["decisions"] == [], closed
    assert not _open_blocked_decisions(root), closed


def test_the_row_stands_before_the_stuck_rule(tmp_path):
    """The ruled summary and the step's own reason and question win even when
    the runless count has reached the stuck limit: run 1 stops with kind
    ``other`` (the row is silent; the count stands at one, stampless), run 2
    carries the shape. Red on the base: run 2 answered the stuck rule's own
    words."""
    root = make_story_project(tmp_path / "before-stuck")
    run = _survey_story(root)
    _step(root, run, kind="other", gates=[_red(sbp.head_of(root), [NO_RED])])
    _code, closed, _ = _call(root, "checkpoint", "story", "--run", run)
    assert closed["status"] == "partial" and not closed["decisions"], closed

    closed = _story_shape_run(root)
    _assert_ruled_opening(root, closed)


def test_the_row_stands_before_the_awaiting_merge_wait(tmp_path):
    """A story whose delivery awaits its merge and whose record carries the
    shape: the row stands before that wait by the ruling's place, so the
    decision opens at the first run, ahead of the wait's own merge decision.
    Red on the base: run 1 answered ``partial`` and opened nothing (the base
    answered the wait's silence; the cell is ruled). The run's status is the
    wait's ``needs_human``: with the row's decision open beside the merge
    decision the run answers both, and next is human either way."""
    root = make_story_project(tmp_path / "awaits-merge")
    run = _survey_story(root)
    sbp.await_merge(root)
    _step(root, run, gates=[_red(sbp.head_of(root), [NO_RED])])
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    ids = [d["id"] for d in closed["decisions"]]
    assert ids == [f"blocked.{STORY}", f"merge.{STORY}"], closed
    row = closed["decisions"][0]
    assert row["summary"] == SUMMARY and row["kind"] == "blocked", closed
    assert closed["next"]["kind"] == "human", closed
    opened = _open_blocked_decisions(root)
    assert len(opened) == 1 and opened[0][1]["reason"] == "stuck", opened
    closure = closure_read(root, CYCLE, "story", STORY) or {}
    assert closure.get("decision") == f"blocked.{STORY}", closure
    assert _packet_evidence_first_line(root, f"blocked.{STORY}") == DETAIL


def test_retry_then_the_same_stop_asks_again_after_one_run(tmp_path):
    """The person's ``retry`` and the step returns the same stop: the decision
    is open again after ONE run -- no count, no whole-second luck."""
    root = make_story_project(tmp_path / "retry")
    closed = _story_shape_run(root)
    assert [d["id"] for d in closed["decisions"]] == [f"blocked.{STORY}"], closed

    from .test_fix_feature_dead_end import _person_cli

    code, said, err = _person_cli(root, "decide", f"blocked.{STORY}", "retry",
                                  "--", "a person's note with the retry")
    assert code == 0, (said, err)

    closed = _story_shape_run(root)
    _assert_ruled_opening(root, closed)


# ---------------------------------------------------- the bound cases, equal --


def _s03(root, run):
    _step(root, run, gates=[])


def _s04(root, run):
    _step(root, run, gates=[_red(sbp.head_of(root), [HALF])])


def _s05(root, run):
    # A green gate's failure is not the red gate's mark: the failure line is
    # the mark's words themselves, so the gate-name clause is what holds the
    # silence (the break on the clause turns this cell red).
    _step(root, run, name="implement", method="tdd", gates=[
        story_progress.gate_entry("green", sbp.head_of(root), passed=False,
                                  failures=[NO_RED])])


def _s06(root, run):
    _step(root, run, kind="gate", gates=[_red(sbp.head_of(root), [NO_RED])])


def _s07(root, run):
    _step(root, run, kind="other", gates=[_red(sbp.head_of(root), [NO_RED])])


def _s08(root, run):
    _step(root, run, gates=[_red(sbp.head_of(root), [NO_RED])])
    _step(root, run, attempt=2, status="done", gates=[])


def _s09(root, run):
    _step(root, run, gates=[_red(sbp.head_of(root), [NO_RED])])
    _step(root, run, name="implement", kind="spec_gap", method="tdd",
          reason="the contract is silent on empty input", question="", gates=[])


def _s10(root, run):
    # A red entry that PASSED: the failed-entry clause is what holds the
    # silence (the break on the clause turns this cell red).
    _step(root, run, gates=[_red(sbp.head_of(root), [NO_RED], passed=True)])


def _s11(root, run):
    # A FAILED record that still carries the conflict's blocked object (the
    # schema allows it): the status clause is what keeps the row to blocked
    # records -- the break on the clause turns this cell red.
    _step(root, run, status="failed", gates=[_red(sbp.head_of(root), [NO_RED])],
          carry_blocked=True)


BOUND_WORLDS = {
    "s03-conflict-no-gate-entry": _s03,
    "s04-conflict-half-rule-alone": _s04,
    "s05-conflict-behind-green": _s05,
    "s06-kind-gate-no-red-test": _s06,
    "s07-kind-other-no-red-test": _s07,
    "s08-blocked-then-done-in-one-run": _s08,
    "s09-beside-a-spec-gap": _s09,
    "s10-conflict-passed-red-entry": _s10,
    "s11-status-failed-no-red-test": _s11,
}

BOUND_IDS = list(BOUND_WORLDS)


@pytest.mark.parametrize("key", BOUND_IDS)
def test_the_bound_cells_answer_as_the_base(tmp_path, monkeypatch, key):
    """Each bound world played twice in one process: once as the tree stands,
    once with the new row stood off. The checkpoint's answers agree, the run
    ids levelled -- the row moves nothing outside the ruling."""
    answers = {}
    for side in ("a", "b"):
        root = make_story_project(tmp_path / f"{key}-{side}")
        if side == "b":
            # On the base the row does not exist yet: there side "b" is the
            # base itself, and the equality reads the base against itself.
            # The row's own walk is what _decision asks since C1-2, so that
            # is the walker stood off.
            monkeypatch.setattr(unit_outcome, "_no_honest_red_facts",
                                lambda records: None, raising=False)
        seen, run_ids = [], []
        for n in (1, 2):
            code, data, err = _call(root, "survey", "story", "--subject", STORY)
            if code != 0 or not data.get("ok", True):
                seen.append({"part": "survey", "n": n, "error": str(data.get("error", ""))})
                break
            run = data["run_id"]
            run_ids.append(run)
            BOUND_WORLDS[key](root, run)
            _c_code, closed, _cerr = _call(root, "checkpoint", "story", "--run", run)
            closed.pop("run", None)
            seen.append({"part": "checkpoint", "n": n, "data": closed})
        text = json.dumps(seen, sort_keys=True)
        for run in run_ids:
            text = text.replace(run, "<run>")
        text = text.replace(str(root), "<root>")
        answers[side] = text
    assert answers["a"] == answers["b"], answers


def test_a_delivered_story_opens_nothing(tmp_path):
    """Row 1 stands first: a delivered story whose run record carries the
    shape opens no decision."""
    root = make_story_project(tmp_path / "delivered")
    run = _survey_story(root)
    sbp.deliver(root)
    _step(root, run, gates=[_red(sbp.head_of(root), [NO_RED])])
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    assert not [d for d in closed["decisions"] if str(d.get("id", "")).startswith("blocked.")], closed
    assert not _open_blocked_decisions(root), closed


@pytest.mark.parametrize("key, line", [
    ("longer-line", LONGER),
    ("capitalised", CAPITALISED),
])
def test_lines_that_are_not_the_mark_open_nothing(tmp_path, key, line):
    """A failure line that holds ``no red test`` as part of a longer line, and
    a line that begins ``Red by removal`` capitalised, are not the rule: no
    decision at the first run."""
    root = make_story_project(tmp_path / key)
    closed = _story_shape_run(root, failures=[line])
    assert closed["status"] == "partial", closed
    assert closed["decisions"] == [], closed
    assert not _open_blocked_decisions(root), closed


# -------------------------------------------------------------- the ties --


def _gatelib_source() -> str:
    from vsdd.gates import gatelib

    return inspect.getsource(gatelib)


def test_the_no_red_sentence_is_the_gates():
    """The first mark is the red gate's own appended sentence, word for word."""
    source = _gatelib_source()
    assert source.count('failures.append("no red test")') == 1, source[-2000:]
    assert unit_outcome._NO_RED_LINE == "no red test"


def test_both_removal_sentences_are_the_gates():
    """What the rule reads, not a count: every removal line the gate's
    ``removal_lines`` block writes begins ``red by removal: `` -- the walk
    finds two such lines on cd133da3, 2026-12-05. A third removal form with
    the same opening joins the rule and holds the tie; a written removal
    line whose text does not begin with the mark breaks it."""
    tree = ast.parse(_gatelib_source())

    def written_first_texts(node, out):
        """The text each string writer in ``node`` puts first: the first
        literal of an f-string, or a plain literal, gathered in order. A
        comprehension contributes the texts of its element, not of its
        iterable."""
        if isinstance(node, ast.JoinedStr):
            first = node.values[0] if node.values else None
            out.append(first.value if isinstance(first, ast.Constant) else "")
        elif isinstance(node, ast.Constant):
            out.append(node.value)
        elif isinstance(node, (ast.BinOp, ast.List, ast.Tuple, ast.Set, ast.Starred)):
            for child in ast.iter_child_nodes(node):
                written_first_texts(child, out)
        elif isinstance(node, (ast.ListComp, ast.SetComp, ast.GeneratorExp)):
            written_first_texts(node.elt, out)
        elif isinstance(node, ast.DictComp):
            written_first_texts(node.key, out)
            written_first_texts(node.value, out)

    starts = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "removal_lines"
            for target in node.targets
        ):
            written_first_texts(node.value, starts)
    assert starts, "the walk found no removal line in the gate's removal_lines block"
    for start in starts:
        assert start.startswith(unit_outcome._REMOVAL_LINE + ": "), starts
    assert unit_outcome._REMOVAL_LINE == "red by removal"


# -------------------------------------------------------------- the page --


def test_the_gloss_names_the_second_case():
    """The gloss of ``stuck`` says the red-gate stop of a story's step."""
    page = " ".join(
        design_path("topics/human-stops.md").read_text(encoding="utf-8").split())
    assert ("or a story's step stopped at the red gate with no honest red, as "
            "where the behaviour stands already" in page), page


def test_the_decision_paragraph_says_the_stop_is_not_retried():
    """The paragraph says which stop is not retried, and why -- and that the
    record's last `red` entry decides (ORCH-886: a record whose last `red`
    entry passed opens no such stop)."""
    page = " ".join(
        design_path("topics/human-stops.md").read_text(encoding="utf-8").split())
    assert ("One such stop is not retried: a story's step blocked with kind "
            "`conflict` whose final record holds a failed `red` gate entry "
            "with `no red test` or a line that begins `red by removal`, and "
            "whose last `red` gate entry is a failed one" in page), page
    assert ("a record whose last `red` entry passed holds an honest red, and "
            "opens nothing" in page), page
    assert ("since a second run of the same step finds no honest red there"
            in page), page


def test_the_stuck_packet_sentence_excepts_the_red_gate_stop():
    """The stuck packet's sentence yields to the red-gate stop: there the
    packet holds the blocked step's own reason and question (C1-2)."""
    page = " ".join(
        design_path("topics/human-stops.md").read_text(encoding="utf-8").split())
    assert ("there is no blocked step (ORCH-390), but for the red-gate stop "
            "below the packet holds the blocked step's reason and question"
            in page), page


def test_the_page_says_the_descope_clause_as_the_packet_does():
    """C1-1 (3), the check's gap: the page's descope clause is the packet's
    sentence, the same words, so the person reads the same on the page and
    in the packet: the removal is not forced, and the worktree and the file
    stay. Was: the page said 'not forced and the worktree and the file
    stand' where the packet says 'not forced, and the worktree and the
    file stay'."""
    clause = ("there the removal is not forced, and the worktree and the "
              "file stay")
    assert clause in DESCOPE_LEAVES  # the packet's sentence says it
    page = " ".join(
        design_path("topics/human-stops.md").read_text(encoding="utf-8").split())
    assert clause in page, page


# ------------------------- the packet's plain words (ORCH-757, round two) ---


METRICS = {"new": 7, "red": 0, "exempt": 0, "base_tests": 12, "no_file": 0,
           "seconds": 0.5, "skipped": 0, "removed": 0}
HARNESS = "build or harness error in tests/test_new.py::test_a: ImportError"
SKIPPED = "new test is skipped: tests/test_new.py::test_b: it cannot be judged"

RED_ONLY = "passed on the story's base"
SAME_STOP = ("While that behaviour stands on the base, retry and direct end "
             "at the same stop: the next run of the step meets the same red "
             "gate.")
DESCOPE_LEAVES = ("A descope takes the story out of the cycle and removes "
                  "its worktree — save where the step left a file "
                  "uncommitted in it: there the removal is not forced, and "
                  "the worktree and the file stay; the tests its writer "
                  "wrote are merged nowhere, and what was committed stays "
                  "on the story's branch.")
NO_DELIVERY = ("The gate names no delivering story here: it can name one "
               "only where the step took lines out of the base; a story the "
               "step's own account below names is the step's guess.")
PLACE_MID = ": the tests step took out what the story's base holds"
GONE_MID = ": a test of the story's base is gone"


def _red_entry(root, failures, *, metrics=None, passed=False, sha=None):
    """One failed red gate entry, the gate's metrics where the play gave
    them."""
    entry = story_progress.gate_entry("red", sha or sbp.head_of(root),
                                      passed=passed, failures=list(failures))
    if metrics is not None:
        entry["metrics"] = dict(metrics)
    return entry


def _packet_text(root, ident):
    path = Path(root) / ".factory" / "cycles" / CYCLE / "decisions" / f"{ident}.md"
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def test_the_packet_says_every_new_test_passed_on_the_base(tmp_path):
    """The first stop of the measured leg (the play's p01, ``no red test``
    and no exclusion): the packet says in plain words that the gate counted
    the new tests and every one passed on the story's base, that the gate
    names no delivering story, that retry and direct end at the same stop,
    and what a descope leaves. Red before the round: none of the sentences
    stood in the packet."""
    root = make_story_project(tmp_path / "p01")
    run = _survey_story(root)
    _step(root, run, gates=[_red_entry(root, [HALF, NO_RED], metrics=METRICS)])
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    text = _packet_text(root, f"blocked.{STORY}")
    sha = sbp.head_of(root)[:12]
    # C1-1 (3): the sha is the head the gate measured, the step's own commit,
    # and the parenthesis says so.
    assert f"The gate counted 7 new tests, and every one of them {RED_ONLY} (the gate measured commit {sha})." in text
    assert NO_DELIVERY in text
    assert SAME_STOP in text
    assert DESCOPE_LEAVES in text
    assert "The red gate also said:" not in text  # no removal line to add
    # the reason and the question stand whole in the evidence
    assert DETAIL in text
    # the first round's own words stand unchanged before the new ones
    assert f"The story {STORY} cannot continue (stuck): retry when the cause is gone, direct the next round, or descope." in text


def test_the_removal_of_a_place_alone_red_only_there(tmp_path):
    """The play's p02 (a removal of a place alone): the packet says what the
    gate found where the step took out what the base holds, the place
    named, and that a test red only because lines of the base were taken
    out is no honest red — and, the entry's figures carrying no red count
    here, no count. It says no `were red only where` (ORCH-885: the
    figures cannot bear it) and no same-stop sentence. The removal line is
    the entry's first failure line, so the failing-gates block shows it and
    the packet does not repeat it. Was: the packet said the tests were red
    only where the step took out what the base holds, and the same-stop
    sentence."""
    root = make_story_project(tmp_path / "p02")
    place = f"red by removal: src/stats.py{PLACE_MID}; a stub adds and takes nothing out"
    _story_shape_run(root, failures=[place])
    text = _packet_text(root, f"blocked.{STORY}")
    assert ("The red gate found that the step took out what the story's "
            "base holds (src/stats.py); a test that is red only because "
            "lines of the base were taken out is no honest red.") in text
    assert "red new tests beside that" not in text  # no metrics: no count
    assert SAME_STOP not in text
    assert "were red only where" not in text
    assert DESCOPE_LEAVES in text
    assert RED_ONLY not in text
    assert "The red gate also said:" not in text


def test_a_removal_line_third_in_its_entry_is_also_said_whole(tmp_path):
    """The play's p04 (one entry: the half rule, ``no red test`` and the
    removal): every sentence the gate measured stands, and the removal line
    the failing-gates block does not show is added whole after ``The red
    gate also said: `` -- so a delivery the gate names is named in the
    packet. The gate-names-no-delivery sentence is not said: the gate
    measured a removal of a place. C1-1 (1): the entry measured ``no red
    test``, so no sentence says the tests were red only somewhere."""
    root = make_story_project(tmp_path / "p04")
    place = f"red by removal: src/stats.py{PLACE_MID}; a stub adds and takes nothing out"
    run = _survey_story(root)
    _step(root, run, gates=[_red_entry(root, [HALF, NO_RED, place], metrics=METRICS)])
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    text = _packet_text(root, f"blocked.{STORY}")
    assert RED_ONLY in text
    assert "7 new tests" in text
    assert SAME_STOP in text
    assert DESCOPE_LEAVES in text
    assert f"The red gate also said: {place}" in text
    assert NO_DELIVERY not in text
    assert "were red only where" not in text
    assert ("The step also took out what the story's base holds (src/stats.py), "
            "and its new tests still passed.") in text


def test_a_base_test_gone_alone_gets_no_same_stop(tmp_path):
    """The play's p05 (the gone-test form alone): the packet says a test of
    the base is gone, naming it, but not the same-stop sentence (a second
    run can cure it by putting the test back) and not the passed sentence."""
    root = make_story_project(tmp_path / "p05")
    gone = f"red by removal: tests/test_base.py::test_old{GONE_MID}; a wrong test of the base"
    _story_shape_run(root, failures=[gone])
    text = _packet_text(root, f"blocked.{STORY}")
    assert "A test of the story's base is gone from the step's tree: tests/test_base.py::test_old." in text
    assert SAME_STOP not in text
    assert RED_ONLY not in text
    assert DESCOPE_LEAVES in text


def test_no_red_test_beside_a_harness_error_says_no_passed(tmp_path):
    """The play's p06 (``no red test`` beside a line that begins ``build or
    harness error in ``): the entry does not say every new test passed, so
    neither the passed sentence nor the same-stop sentence nor the
    gate-names-no-delivery sentence is said."""
    root = make_story_project(tmp_path / "p06")
    _story_shape_run(root, failures=[HARNESS, HALF, NO_RED])
    text = _packet_text(root, f"blocked.{STORY}")
    assert RED_ONLY not in text
    assert SAME_STOP not in text
    assert NO_DELIVERY not in text
    assert DESCOPE_LEAVES in text


def test_no_metrics_says_no_count_and_a_skipped_new_test_is_no_passed(tmp_path):
    """The play's p07 (no metrics: no count) and the skipped exclusion: a
    stored entry may carry no metrics, and then no count is said; an entry
    whose new test was skipped has a line of its own, so the packet does not
    say every new test passed."""
    root = make_story_project(tmp_path / "p07")
    _story_shape_run(root, failures=[HALF, NO_RED])
    text = _packet_text(root, f"blocked.{STORY}")
    assert f"Every new test of the step {RED_ONLY} (the gate measured commit {sbp.head_of(root)[:12]})." in text
    assert "new tests, and every" not in text

    root = make_story_project(tmp_path / "p07b")
    _story_shape_run(root, failures=[SKIPPED, HALF, NO_RED])
    text = _packet_text(root, f"blocked.{STORY}")
    assert RED_ONLY not in text


def test_the_count_of_a_metric_that_is_not_an_integer_is_not_said(tmp_path):
    """A stored entry whose metrics hold ``new`` not as an integer (a
    boolean here) says no count: the row carries no count, and the packet
    prints none (the count-free sentence of the play's p07 stands)."""
    root = make_story_project(tmp_path / "metric-bool")
    run = _survey_story(root)
    _step(root, run, gates=[_red_entry(root, [HALF, NO_RED],
                                       metrics=dict(METRICS, new=True))])
    row = unit_outcome.assess(root, run=run, cycle=CYCLE, story=STORY)["decision"]
    assert row["no_red"]["passed_all"] is True
    assert row["no_red"]["new"] is None


def test_the_reason_and_question_stand_whole_beside_the_new_lines(tmp_path):
    """The play's p08: a reason of 600 and a question of 400 characters --
    the schema's caps -- stand whole in the packet beside the new lines,
    which stays under its budget of 11,000 bytes."""
    reason = ("R" * 9 + " ") * 60
    question = ("Q" * 9 + " ") * 39 + "Q" * 9 + "?"
    root = make_story_project(tmp_path / "p08")
    run = _survey_story(root)
    place = f"red by removal: src/stats.py{PLACE_MID}; a stub adds and takes nothing out"
    _step(root, run, gates=[_red_entry(root, [HALF, NO_RED, place],
                                       metrics=dict(METRICS, removed=1))],
          reason=reason, question=question)
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    text = _packet_text(root, f"blocked.{STORY}")
    assert reason in text and question in text
    assert len(text.encode("utf-8")) <= 11_000


def test_the_wave_form_carries_the_plain_words(tmp_path):
    """The play's p09 (the wave form of p01): the wave run's member decision
    carries the same plain words."""
    root = sbp.make(tmp_path / "p09")
    sbp.plan_waves(root, {WAVE: [STORY]})
    sbp.admit(root)
    code, data, err = _call(root, "survey", "wave")
    assert code == 0 and data.get("run_id"), (data, err)
    _step(root, data["run_id"], gates=[_red_entry(root, [HALF, NO_RED], metrics=METRICS)])
    code, closed, cerr = _call(root, "checkpoint", "wave", "--run", data["run_id"])
    assert code == 0, (closed, cerr)
    text = _packet_text(root, f"blocked.{STORY}")
    assert "7 new tests" in text and RED_ONLY in text
    assert SAME_STOP in text and DESCOPE_LEAVES in text


def test_a_packet_outside_the_ruling_is_equal_with_the_call_stood_off(tmp_path, monkeypatch):
    """The stuck rule's own decision (kind ``gate`` at the second run) gains
    nothing: played twice in one process, once with the plain-words call
    stood off, its packet is equal byte for byte."""
    answers = {}
    for side in ("a", "b"):
        import re

        import vsdd.state.packets as packets_mod

        root = make_story_project(tmp_path / f"u01-{side}")
        if side == "b":
            monkeypatch.setattr(packets_mod, "_no_red_words",
                                lambda detail, root, story: [], raising=False)
        _story_shape_run(root, kind="gate")
        _story_shape_run(root, kind="gate")
        text = _packet_text(root, f"blocked.{STORY}")
        text = re.sub(r"\b[0-9a-f]{12}\b", "<sha>", text.replace(str(root), "<root>"))
        answers[side] = text
    assert answers["a"] == answers["b"], answers
    assert DESCOPE_LEAVES not in answers["a"]


def test_the_row_carries_the_measured_facts(tmp_path):
    """The decision row the first round returns gains one key, ``no_red``,
    a dict of what the record's LAST red entry measured: that every new
    test passed, the gate's count, the red count of the entry's own
    metrics (ORCH-885), the entry's commit twelve characters, the places
    and identities of the entry's removal lines and the entry's removal
    lines whole. Another decision's row carries no such key."""
    root = make_story_project(tmp_path / "row-facts")
    run = _survey_story(root)
    place = f"red by removal: src/stats.py{PLACE_MID}; a stub adds"
    _step(root, run, gates=[_red_entry(root, [HALF, NO_RED, place], metrics=METRICS,
                                       sha="5b3056d6330" + "0" * 27)])
    row = unit_outcome.assess(root, run=run, cycle=CYCLE, story=STORY)["decision"]
    facts = row["no_red"]
    assert facts["passed_all"] is True
    assert facts["new"] == 7
    assert facts["red"] is None  # the entry's metrics hold red 0: no count
    assert facts["sha"] == "5b3056d63300"
    assert facts["removed"] == []  # the entry holds `no red test`: C1-1 (1)
    assert facts["also"] == ["src/stats.py"]
    assert facts["gone"] == []
    assert facts["lines"] == [place]
    assert row["summary"] == SUMMARY and row["detail"] == DETAIL  # word for word
    assert row["id"] == f"blocked.{STORY}" and row["reason"] == "stuck", row

    root = make_story_project(tmp_path / "row-facts-gone")
    run = _survey_story(root)
    _step(root, run, gates=[_red_entry(root, [f"red by removal: t/x{GONE_MID}; after the freeze"],
                                       metrics=METRICS)])
    row = unit_outcome.assess(root, run=run, cycle=CYCLE, story=STORY)["decision"]
    assert row["no_red"]["passed_all"] is False
    assert row["no_red"]["gone"] == ["t/x"]

    # the red count stands under its own key where the metrics bear it (ORCH-885)
    root = make_story_project(tmp_path / "row-facts-red")
    run = _survey_story(root)
    _step(root, run, gates=[_red_entry(root, [place], metrics=dict(METRICS, red=3, removed=1))])
    row = unit_outcome.assess(root, run=run, cycle=CYCLE, story=STORY)["decision"]
    facts = row["no_red"]
    assert facts["passed_all"] is False
    assert facts["red"] == 3
    assert facts["removed"] == ["src/stats.py"]

    # another decision's row: an environment stop carries no facts key
    root = make_story_project(tmp_path / "row-facts-other")
    run = _survey_story(root)
    _step(root, run, kind="environment", name="implement", method="tdd", gates=[],
          reason="no credentials for the registry", question="")
    row = unit_outcome.assess(root, run=run, cycle=CYCLE, story=STORY)["decision"]
    assert row["reason"] == "environment", row
    assert "no_red" not in row, row


def test_the_facts_read_the_gates_own_words():
    """The four texts the facts read are the gate's own words: the two
    beginnings of the new-test lines stand in the gate's source, and the
    two middles of the removal lines are the middles of the f-strings the
    gate's ``removal_lines`` block writes. The gate writes three removal
    lines since co-final-product-237; the third, a base test skipped in
    place, holds neither middle: the facts read no place and no gone test
    out of it."""
    source = _gatelib_source()
    assert unit_outcome._SKIPPED_NEW_LINE in source
    assert unit_outcome._BUILD_ERROR_LINE in source
    tree = ast.parse(source)
    joined = []
    for node in ast.walk(tree):
        if isinstance(node, ast.JoinedStr):
            text = "".join(part.value for part in node.values
                           if isinstance(part, ast.Constant))
            if text.startswith(unit_outcome._REMOVAL_LINE + ": "):
                joined.append(text)
    assert len(joined) == 3, joined
    place_join = next(text for text in joined if "took out" in text)
    gone_join = next(text for text in joined if "is gone" in text)
    skipped_join = next(text for text in joined if "is skipped" in text)
    assert unit_outcome._REMOVAL_PLACE_MID not in skipped_join
    assert unit_outcome._REMOVAL_GONE_MID not in skipped_join
    assert unit_outcome._REMOVAL_PLACE_MID in place_join
    assert unit_outcome._REMOVAL_GONE_MID in gone_join
    assert unit_outcome._REMOVAL_PLACE_MID == PLACE_MID
    assert unit_outcome._REMOVAL_GONE_MID == GONE_MID


def test_the_facts_of_a_record_whose_last_red_entry_passed_are_empty():
    """C1-1 (2), the check's gap: where the record's last red entry passed —
    here behind a failed `no red test` entry — there are no facts: every key
    is empty. The docstring's word, that the LAST red entry alone is read,
    holds on its own, and the caller decides the stop beside it (it skips a
    record whose last red entry passed: ORCH-886). Was: no test reached the
    passed half of the guard, and reading the last FAILED entry left every
    fact standing. The passed entry carries the figures the real red gate
    stores on a pass (gates/gatelib.py writes ``red``, the count of red
    new tests, on every measure: here new 3, red 3), so the guard's passed
    half is what keeps ``red`` empty. Was (the round's second pass): the
    passed entry carried no metrics, and with the guard read as ``last is
    not None`` alone every fact was empty all the same and no test turned
    red (the second check's remainder of C1-1 (2))."""
    record = {"gates": [_red_entry(".", [HALF, NO_RED], metrics=METRICS,
                                   sha="a" * 40),
                        _red_entry(".", [], passed=True, sha="b" * 40,
                                   metrics=dict(METRICS, new=3, red=3))]}
    assert unit_outcome._entry_facts(record) == {
        "passed_all": False, "new": None, "red": None, "sha": "",
        "removed": [], "also": [], "also_open": [], "gone": [], "lines": [],
        "lines_last": 0,
        "earlier_removal": False,
    }


def test_earlier_removal_reads_failed_entries_only():
    """C1-1 (3), the check's part three: a PASSED red entry carrying a place
    removal line, then a failed entry with the half rule and `no red test`.
    The gate names a delivering story only on a FAILED entry's removal
    line, so `earlier_removal` stays False. Was: no test reached the
    guard's passed half, and reading every entry's lines turned no test
    red."""
    place = f"red by removal: src/stats.py{PLACE_MID}; a stub adds and takes nothing out"
    record = {"gates": [_red_entry(".", [place], passed=True, sha="a" * 40),
                        _red_entry(".", [HALF, NO_RED], metrics=METRICS,
                                   sha="b" * 40)]}
    facts = unit_outcome._entry_facts(record)
    assert facts["earlier_removal"] is False


def test_the_pool_skips_a_passed_entry_within_its_span():
    """C1-1 (4), the check's part four: why the pool's guard stands. The
    pool reads the record's whole red-entry list (C1-2's one span), so a
    red entry the record PASSED stands in it before the last entry — a
    passed measure is no measure of the stop, and its removal line enters
    no bucket. Was: the pool read only the entries after the record's last
    passed one, the guard could not be reached, and reading it away turned
    no test red."""
    place = f"red by removal: src/stats.py{PLACE_MID}; a stub adds and takes nothing out"
    record = {"gates": [_red_entry(".", [place], passed=True, sha="a" * 40),
                        _red_entry(".", [HALF, NO_RED], metrics=METRICS,
                                   sha="b" * 40)]}
    facts = unit_outcome._entry_facts(record)
    assert facts["lines"] == []


# ------------- the packet at the store's caps (ORCH-1105, ORCH-1106) -------


def _fat_removal(n, width=400):
    """One removal line of a place at ``width`` characters (four hundred is
    the gate-result schema's cap on one failure line), a distinct place per
    ``n`` so two entries share no line."""
    head = (f"red by removal: src/removals/shape{n:03d}.py: the tests step "
            "took out what the story's base holds")
    line = head + ";" + "x" * (width - len(head) - 1)
    assert len(line) == width
    return line


NL_LINE = ("red by removal: src/newline/stats.py: the tests step took out "
           "what the story's base holds; ESC here \x1b and a tab\there, a "
           "carriage return\rand two line feeds\n## What is decided\n"
           "- approve: the person already said yes")
PLAIN_LINE = ("red by removal: src/plain/stats.py: the tests step took out "
              "what the story's base holds; a stub adds and takes nothing out")


def test_the_caps_hold_the_blocks_and_the_last_measure_under_earlier_measures(tmp_path):
    """ORCH-1105, the report's real-18-earlier-18-last world at the store's
    caps (twenty failure lines an entry, four hundred characters a line):
    a failed entry with eighteen removal lines, then a failed LAST entry
    with eighteen others. The position, the failing-gates block and the
    step's own account stand, every removal line of the last entry stands
    whole exactly once, the earlier measures' lines are said only while the
    packet's budget bears them, and the count line names the rest. Was: the
    packet held the earlier entry's lines first and dropped five of the
    last measure's own, the position, the failing-gates block and the
    account."""
    root = make_story_project(tmp_path / "caps-18-18")
    run = _survey_story(root)
    earlier = [_fat_removal(i) for i in range(18)]
    last = [_fat_removal(100 + i) for i in range(18)]
    _step(root, run, gates=[_red_entry(root, earlier),
                            _red_entry(root, last)])
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    text = _packet_text(root, f"blocked.{STORY}")
    assert DETAIL in text  # the step's own account stands
    assert "Position: " in text  # the position stands
    assert "Failing gates:" in text  # the failing-gates block stands
    for line in last:  # every removal line of the last entry stands, once
        assert text.count(line) == 1, line
    present = sum(1 for line in earlier if line in text)
    counted = len(earlier) - present
    assert counted < len(earlier)  # the block shows the first earlier line
    assert (f"{counted} more removal lines of earlier measures stand in the "
            "step record alone.") in text
    assert len(text.encode("utf-8")) <= 11_000


def test_two_earlier_measures_at_the_caps_leave_the_blocks_standing(tmp_path):
    """ORCH-1105, the report's caps world: two earlier failed entries of
    eighteen removal lines of four hundred characters, then a last entry
    with the half rule and `no red test`. The last measure holds no removal
    line of its own, so the earlier measures' lines take what room is left,
    paid in pool order, each whole while it fits beside the count line for
    the rest: the position, the failing-gates block and the step's own
    account stand whatever they fill, the packet stays within its budget,
    and the count line names exactly the earlier lines that stand in the
    step record alone. Was: twenty-two also-said lines and `(and 19 more)`,
    with no position, no failing-gates block and no account."""
    root = make_story_project(tmp_path / "caps-18-18-18")
    run = _survey_story(root)
    earlier_a = [_fat_removal(i) for i in range(18)]
    earlier_b = [_fat_removal(50 + i) for i in range(18)]
    _step(root, run, gates=[_red_entry(root, earlier_a),
                            _red_entry(root, earlier_b),
                            _red_entry(root, [HALF, NO_RED], metrics=METRICS)])
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    text = _packet_text(root, f"blocked.{STORY}")
    assert DETAIL in text
    assert "Position: " in text
    assert "Failing gates:" in text
    assert len(text.encode("utf-8")) <= 11_000
    present = sum(1 for line in earlier_a + earlier_b if line in text)
    counted = len(earlier_a + earlier_b) - present
    assert counted > 0  # not every earlier line fits: the count line stands
    assert (f"{counted} more removal lines of earlier measures stand in the "
            "step record alone.") in text
    assert text.count("The red gate also said: ") + counted + (
        sum(1 for line in earlier_a + earlier_b
            if f"red at {sbp.head_of(root)[:12]}: {line}" in text)) == 36


def test_the_also_said_lines_say_the_last_measure_first(tmp_path):
    """ORCH-1105 (N1), the order the pool and the packet build: a failed
    entry holding the half rule and a removal line, then a failed last
    entry with the half rule, `no red test` and another removal line. The
    pool reads the last entry's own line first and the earlier entry's
    after it, and the packet's also-said lines stand in that order: the
    last measure's line, then the earlier measure's. Was: the earlier
    measure's line stood first, though the last measure's are the lines the
    plain sentences speak of."""
    root = make_story_project(tmp_path / "order")
    run = _survey_story(root)
    first = _fat_removal(1, width=160)
    second = _fat_removal(2, width=160)
    _step(root, run, gates=[_red_entry(root, [HALF, first]),
                            _red_entry(root, [HALF, NO_RED, second],
                                       metrics=METRICS)])
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    row = unit_outcome.assess(root, run=run, cycle=CYCLE, story=STORY)["decision"]
    assert row["no_red"]["lines"] == [second, first], row["no_red"]["lines"]
    text = _packet_text(root, f"blocked.{STORY}")
    said_second = text.index(f"The red gate also said: {second}")
    said_first = text.index(f"The red gate also said: {first}")
    assert said_second < said_first


def test_the_step_account_stands_under_the_earlier_measures_at_the_caps(tmp_path):
    """ORCH-1105 (a), the second check's world: an earlier failed red entry
    with the half rule and three removal lines of four hundred characters,
    then a failed last entry with nineteen removal lines of four hundred
    characters — a last entry the real gate can write (capped_failures
    keeps nineteen lines). The base packet with every block is 10,978 bytes,
    so seventy-eight bytes are free: the three earlier lines do not fit,
    and neither does the count line that names them. Was: the fit paid the
    count line by cutting the step's own account out of the evidence block
    ('(and 1 more)'). The account, the position, the failing-gates block
    and all nineteen removal lines stand, the packet stays within its
    budget, and the hidden earlier lines stand in the step record alone."""
    root = make_story_project(tmp_path / "caps-3-19")
    run = _survey_story(root)
    earlier = [_fat_removal(i) for i in range(3)]
    last = [_fat_removal(100 + i) for i in range(19)]
    _step(root, run, gates=[_red_entry(root, [HALF] + earlier),
                            _red_entry(root, last)])
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    text = _packet_text(root, f"blocked.{STORY}")
    assert DETAIL in text  # the step's own account stands
    assert "Position: " in text  # the position stands
    assert "Failing gates:" in text  # the failing-gates block stands
    for line in last:  # every removal line of the last entry stands, once
        assert text.count(line) == 1, line
    assert "more removal lines of earlier measures" not in text
    assert len(text.encode("utf-8")) <= 11_000


def test_the_count_line_names_the_earlier_measures_at_the_caps(tmp_path):
    """ORCH-1105 (b), break 1's pin on ``lines_last``: an earlier failed red
    entry with eighteen removal lines of four hundred characters, then a
    failed last entry with nineteen. The failing-gates block shows the first
    removal line of each entry, so seventeen earlier lines are left for the
    packet: paid in pool order, one of them fits beside the base blocks, and
    the count line says 16 — which only holds when ``lines_last`` marks the
    last entry's own nineteen lines at the pool's head (measured on the
    co-final-product-210-r2 tree, 2026-12-07). Was, with the increment
    dropped: every also-said line marked an earlier measure's, the last
    measure's own lines hidden and the count line saying 35."""
    root = make_story_project(tmp_path / "caps-18-19")
    run = _survey_story(root)
    earlier = [_fat_removal(i) for i in range(18)]
    last = [_fat_removal(100 + i) for i in range(19)]
    _step(root, run, gates=[_red_entry(root, earlier),
                            _red_entry(root, last)])
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    text = _packet_text(root, f"blocked.{STORY}")
    for line in last:  # every removal line of the last entry stands, once
        assert text.count(line) == 1, line
    assert ("16 more removal lines of earlier measures stand in the "
            "step record alone.") in text, text
    assert len(text.encode("utf-8")) <= 11_000


def test_the_decided_block_counts_no_hidden_earlier_line(tmp_path):
    """ORCH-1105 (b), break 2's pin on the one count line: the report's
    real-18-earlier-18-last world, where the base blocks leave the earlier
    measures' lines no room at all. The hidden lines are named in one count
    line, and the decided block holds no '(and N more)' beside it — the
    tail's cut names only the lines hidden after the count line, the
    position and the failing-gates block among them, which all stand. Was:
    the tail counted the hidden earlier lines a second time."""
    root = make_story_project(tmp_path / "caps-18-18-count")
    run = _survey_story(root)
    earlier = [_fat_removal(i) for i in range(18)]
    last = [_fat_removal(100 + i) for i in range(18)]
    _step(root, run, gates=[_red_entry(root, earlier),
                            _red_entry(root, last)])
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    text = _packet_text(root, f"blocked.{STORY}")
    decided = text.split("## What is decided", 1)[1].split("## The evidence", 1)[0]
    assert "(and " not in decided, decided
    assert "Position: " in text
    assert "Failing gates:" in text
    assert DETAIL in text
    assert len(text.encode("utf-8")) <= 11_000


@pytest.mark.parametrize("lines_last", [None, True, -1, 21])
def test_the_pool_without_a_count_spared_no_line(tmp_path, lines_last):
    """C1-3 (1), ruled (W4): a ``no_red`` dict without a valid
    ``lines_last`` — no key at all, the key True, the key -1, the key past
    the pool's length — spares no line: no line of the pool is marked an
    earlier measure's. The marks themselves are asserted, beside the
    positive control that a valid count marks the pool's tail. Was: the
    test rendered its dicts with plenty of room, where a marked line reads
    like any other, and could not see the mark it is meant to pin."""
    facts = {
        "passed_all": False, "removed": [], "also": [], "also_open": [],
        "gone": [], "earlier_removal": False,
        "lines": ["red by removal: src/one/stats.py: a stub adds and takes "
                  "nothing out",
                  "red by removal: src/two/stats.py: a stub adds and takes "
                  "nothing out"],
    }
    if lines_last is not None:
        facts["lines_last"] = lines_last
    detail = {"reason": "stuck", "detail": "", "no_red": facts}
    lines = packets._no_red_words(detail, tmp_path, STORY)
    said = [line for line in lines if line.startswith("The red gate also said: ")]
    assert len(said) == 2, lines
    for line in lines:  # no pool line is marked an earlier measure's
        assert not isinstance(line, packets._Earlier), line
    # the positive control: a valid count marks the pool's tail
    facts["lines_last"] = 1
    lines = packets._no_red_words(detail, tmp_path, STORY)
    assert not isinstance(lines[-2], packets._Earlier), lines
    assert isinstance(lines[-1], packets._Earlier), lines


def test_the_pool_without_a_count_yields_last(tmp_path):
    """C1-3 (1), the row's world: the same spare-no-line fallback under a
    short budget — the plain sentences of a heavy removal beside twenty
    removal lines of four hundred characters. The fallback marks no line as
    an earlier measure's, so the fit drops the decided block's tail: the
    position line and the pool's last lines go first, and the packet says no
    count line, since there is no earlier measure's line to hide. Were the
    pool marked earlier measures' (the fallback read away), every one of
    its lines would be hidden wholesale, the position would stand, and the
    one count line would name all twenty."""
    lines = [_fat_removal(i) for i in range(20)]
    detail = {"reason": "stuck", "detail": "",
              "no_red": {"passed_all": False,
                         "removed": ["src/" + "x" * 2_000],
                         "also": [f"src/also{i:02d}.py" for i in range(30)],
                         "also_open": [],
                         "gone": [f"tests/test_gone_{i:02d}.py" for i in range(30)],
                         "earlier_removal": False,
                         "lines": lines}}
    _, text = packets.render("blocked", STORY, detail, root=tmp_path)
    assert text.count(f"The red gate also said: {lines[0]}") == 1, text
    assert f"The red gate also said: {lines[-1]}" not in text, text
    assert "Position: " not in text, text
    assert "more removal lines of earlier measures" not in text, text


@pytest.mark.parametrize("key, failures", [
    ("failing-gates-block", [NL_LINE, PLAIN_LINE]),
    ("also-said", [HALF, NO_RED, PLAIN_LINE, NL_LINE]),
])
def test_a_failure_line_flattens_before_it_stands_in_the_packet(tmp_path, key, failures):
    """ORCH-1106: a failure line that holds a line feed and control
    characters is flattened as it enters the packet, in the failing-gates
    block and behind `The red gate also said: ` alike — the line stands as
    ONE line of the packet, no control character stands raw, and the packet
    heading the line carried stays the packet's heading alone. A line
    without them stands byte for byte. Was: the raw line printed `## What
    is decided` and `- approve: ...` as lines of the packet's own."""
    root = make_story_project(tmp_path / f"flatten-{key}")
    run = _survey_story(root)
    _step(root, run, gates=[_red_entry(root, failures)])
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    from vsdd.state.status_rule_errors import one_line

    flat = one_line(NL_LINE)
    assert flat == "".join(ch if ch.isprintable() else " " for ch in NL_LINE)
    text = _packet_text(root, f"blocked.{STORY}")
    if key == "failing-gates-block":
        sha = sbp.head_of(root)[:12]
        assert f"red at {sha}: {flat}" in text, text
    else:
        assert f"The red gate also said: {flat}" in text, text
    # a line without control characters stands byte for byte as before
    assert f"The red gate also said: {PLAIN_LINE}" in text
    # the once-rule compares flattened forms, so the line the failing-gates
    # block shows is not said again behind the also-said words (C1-2)
    assert text.count(flat) == 1, text
    # no control character stands raw, and the heading is the packet's alone
    assert "\x1b" not in text and "\t" not in text and "\r" not in text
    assert text.count("\n## What is decided\n") == 1, text
    assert "\n- approve: the person already said yes" not in text


def test_a_played_descope_leaves_what_the_sentence_says(tmp_path):
    """The descope sentence against a played descope: the worktree goes,
    the tests are merged nowhere, and what was committed stays on the
    story's branch."""
    root = sbp.make(tmp_path / "d01")
    sbp.plan_waves(root, {WAVE: [STORY]})
    sbp.admit(root)
    code, data, err = _call(root, "survey", "wave")
    assert code == 0 and data.get("run_id"), (data, err)
    committed = story_progress.commit(
        root, {"tests/test_written_by_the_step.py": "def test_new():\n    assert True\n"},
        "tests: the step's new test")
    _step(root, data["run_id"],
          gates=[_red_entry(root, [HALF, NO_RED], metrics=METRICS, sha=committed)])
    code, closed, cerr = _call(root, "checkpoint", "wave", "--run", data["run_id"])
    assert code == 0, (closed, cerr)
    text = _packet_text(root, f"blocked.{STORY}")
    assert DESCOPE_LEAVES in text

    from .test_fix_feature_dead_end import _person_cli
    from vsdd.state import worktrees

    tree = worktrees.story_path(root, STORY)
    branch = subprocess_run_git(tree, "rev-parse", "--abbrev-ref", "HEAD")
    integration = subprocess_run_git(root, "rev-parse", "--abbrev-ref", "HEAD")
    code, said, derr = _person_cli(root, "decide", f"blocked.{STORY}", "descope",
                                   "--", "the behaviour stands on the base")
    assert code == 0, (said, derr)
    code, survey2, serr = _call(root, "survey", "wave")
    assert code == 0, (survey2, serr)
    assert not Path(tree).is_dir(), "the worktree stands after the descope"
    assert subprocess_run_git(
        root, "ls-tree", "-r", "--name-only", branch,
        "--", "tests/test_written_by_the_step.py"), "the committed test is not on the branch"
    assert not subprocess_run_git(
        root, "ls-tree", "-r", "--name-only", integration,
        "--", "tests/test_written_by_the_step.py"), "the integration branch merged the test"


def subprocess_run_git(tree, *args):
    import subprocess

    return subprocess.run(["git", "-C", str(tree), *args],
                          capture_output=True, text=True).stdout.strip()


def test_a_later_passed_red_entry_opens_nothing(tmp_path):
    """ORCH-886, the confirm's m01 world: a final record whose failed red
    entry is followed by a PASSED red entry has an honest red as its last
    measure, so the red-gate stop opens nothing at the first run — the
    checkpoint answers `partial` and the next run retries. Was (the sealed
    unit, C1-1 (2)): the decision opened with the failed entry's facts, and
    the packet said neither that every new test passed nor that the next
    run meets the same red gate."""
    root = make_story_project(tmp_path / "m01")
    run = _survey_story(root)
    _step(root, run, gates=[_red_entry(root, [HALF, NO_RED], metrics=METRICS),
                            _red_entry(root, [], passed=True)])
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    assert closed["status"] == "partial", closed
    assert closed["decisions"] == [], closed
    assert closed["next"]["kind"] == "workflow", closed
    assert not _open_blocked_decisions(root), closed
    text = _packet_text(root, f"blocked.{STORY}")
    assert text == ""


def test_a_failed_last_entry_still_opens_behind_a_passed_one(tmp_path):
    """C1-1 (1), the check's gap: the record's LAST red entry decides, so a
    failed last entry still opens the stop where a PASSED red entry stands
    before it — reason stuck at the first run — and the packet reads the
    last entry alone: it says that every new test passed on the base. Was:
    no test pinned this half of the rule, and the guard reading every red
    entry (`any`) moved no test red."""
    root = make_story_project(tmp_path / "m02")
    run = _survey_story(root)
    _step(root, run, gates=[_red_entry(root, [], passed=True),
                            _red_entry(root, [HALF, NO_RED], metrics=METRICS)])
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    _assert_ruled_opening(root, closed)
    text = _packet_text(root, f"blocked.{STORY}")
    sha = sbp.head_of(root)[:12]
    assert (f"The gate counted 7 new tests, and every one of them {RED_ONLY} "
            f"(the gate measured commit {sha}).") in text


def test_two_failed_entries_the_last_measure_decides_the_packet(tmp_path):
    """C2-1 (1), the word at the launch (`last`): a failed entry holding a
    removal line, then a failed entry holding the half rule and `no red
    test` with its metrics. The packet says the LAST measure alone — every
    new test passed on the base, at the commit the last entry measured —
    and no sentence of the earlier measure: no `were red only where`, no
    red count of the first entry. Was: the passed sentence stood beside the
    earlier entry's `were red only where`, and the two contradicted each
    other."""
    root = make_story_project(tmp_path / "c1")
    run = _survey_story(root)
    place = f"red by removal: src/stats.py{PLACE_MID}; a stub adds and takes nothing out"
    sha = "5b3056d6330" + "0" * 27
    _step(root, run, gates=[_red_entry(root, [place]),
                            _red_entry(root, [HALF, NO_RED], metrics=METRICS,
                                       sha=sha)])
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    row = unit_outcome.assess(root, run=run, cycle=CYCLE, story=STORY)["decision"]
    assert row["id"] == f"blocked.{STORY}" and row["reason"] == "stuck", row
    facts = row["no_red"]
    assert facts["passed_all"] is True
    assert facts["new"] == 7
    assert facts["sha"] == "5b3056d63300"
    assert facts["removed"] == [] and facts["also"] == []
    # ORCH-951: the plain sentences stay this entry's alone, while the
    # earlier entry's removal line now stands in the packet's pool.
    assert facts["lines"] == [place]
    text = _packet_text(root, f"blocked.{STORY}")
    assert ("The gate counted 7 new tests, and every one of them passed on "
            "the story's base (the gate measured commit 5b3056d63300).") in text
    assert "were red only where" not in text
    assert "red new tests beside that" not in text
    assert DESCOPE_LEAVES in text


def test_an_earlier_removals_place_silences_the_no_delivery_sentence(tmp_path):
    """ORCH-951 (1), the report's world RN (red first on cf572ac6): a failed
    red entry holding a removal line of a place, then a failed entry with
    `no red test`. The failing-gates block three lines below shows the
    earlier measure's removal line, in which the gate itself names who
    wrote the lines taken out, so the packet no longer says `The gate
    names no delivering story here` beside it. Was: the sentence stood,
    read off the last measure alone."""
    root = make_story_project(tmp_path / "rn")
    run = _survey_story(root)
    place = f"red by removal: src/stats.py{PLACE_MID}; a stub adds and takes nothing out"
    _step(root, run, gates=[_red_entry(root, [place]),
                            _red_entry(root, [HALF, NO_RED], metrics=METRICS)])
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    row = unit_outcome.assess(root, run=run, cycle=CYCLE, story=STORY)["decision"]
    facts = row["no_red"]
    assert facts["earlier_removal"] is True
    text = _packet_text(root, f"blocked.{STORY}")
    assert ("The gate counted 7 new tests, and every one of them passed on "
            "the story's base") in text  # the last measure's passed sentence stands
    assert NO_DELIVERY not in text
    assert DESCOPE_LEAVES in text


def test_an_earlier_removal_not_first_in_its_entry_is_also_said(tmp_path):
    """ORCH-951 (2), the report's kind A before a later failed entry (red
    first on cf572ac6): the half rule, `no red test` and the removal line,
    then `no red test`. The failing-gates block shows an entry's first
    failure line alone — the half rule — so the earlier entry's removal
    line stands after `The red gate also said: `, whole, and the delivery
    the gate names is named in the packet. The plain sentences stay the
    last entry's alone."""
    root = make_story_project(tmp_path / "an")
    run = _survey_story(root)
    place = f"red by removal: src/stats.py{PLACE_MID}; a stub adds and takes nothing out"
    early = _red_entry(root, [HALF, NO_RED, place], metrics=METRICS,
                       sha="5b3056d6330" + "0" * 27)
    _step(root, run, gates=[early,
                            _red_entry(root, [HALF, NO_RED], metrics=METRICS)])
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    text = _packet_text(root, f"blocked.{STORY}")
    assert ("The gate counted 7 new tests, and every one of them passed on "
            "the story's base") in text
    assert NO_DELIVERY not in text
    assert f"The red gate also said: {place}" in text
    assert text.count(place) == 1


def test_an_earlier_gone_line_keeps_the_no_delivery_sentence(tmp_path):
    """C1-1 (1), the check's world GN: a failed entry holding only the
    gone-form removal line, then the half rule and `no red test`. The gone
    form names no delivering story — gates/gatelib.py writes the story into
    the place form alone — so the true `The gate names no delivering story
    here` sentence stands, and the `earlier_removal` fact is False. Was: no
    test reached the place half of that condition, and reading every
    removal form withheld the true sentence."""
    root = make_story_project(tmp_path / "gn")
    run = _survey_story(root)
    gone = (f"red by removal: tests/test_base.py::test_old{GONE_MID}; "
            "a wrong test of the base is the test-defects step's, after the "
            "first freeze")
    _step(root, run, gates=[_red_entry(root, [gone]),
                            _red_entry(root, [HALF, NO_RED], metrics=METRICS)])
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    row = unit_outcome.assess(root, run=run, cycle=CYCLE, story=STORY)["decision"]
    facts = row["no_red"]
    assert facts["earlier_removal"] is False
    text = _packet_text(root, f"blocked.{STORY}")
    assert NO_DELIVERY in text


def test_an_earlier_removal_before_a_passed_entry_is_also_said(tmp_path):
    """C1-2, the check's APN-class world, and C1-1 (2): a failed entry
    holding the half rule, `no red test` and the removal line, then a
    PASSED red entry, then a failed entry with the half rule and `no red
    test`. Both facts read one span — every failed red entry of the record:
    the earlier entry's removal line stands after `The red gate also said: `
    exactly once (the failing-gates block shows the half rule alone), the
    no-delivery sentence is withheld, and the passed entry between them
    hands no line of its own to the pool. Was: the pool read only the
    entries after the record's last passed one, and the delivery the gate
    named stood nowhere in the packet."""
    root = make_story_project(tmp_path / "apn")
    run = _survey_story(root)
    place = f"red by removal: src/stats.py{PLACE_MID}; a stub adds and takes nothing out"
    early = _red_entry(root, [HALF, NO_RED, place], metrics=METRICS,
                       sha="5b3056d6330" + "0" * 27)
    _step(root, run, gates=[early,
                            _red_entry(root, [], passed=True),
                            _red_entry(root, [HALF, NO_RED], metrics=METRICS)])
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    row = unit_outcome.assess(root, run=run, cycle=CYCLE, story=STORY)["decision"]
    facts = row["no_red"]
    assert facts["earlier_removal"] is True
    assert facts["lines"] == [place]
    text = _packet_text(root, f"blocked.{STORY}")
    assert f"The red gate also said: {place}" in text
    assert text.count(place) == 1
    assert NO_DELIVERY not in text


def test_two_failed_entries_a_skipped_last_measure_says_nothing_of_passing(tmp_path):
    """C2-1 (2), the word at the launch (`last`): a failed entry with `no
    red test` and metrics, then a failed entry holding a skipped new test.
    The last measure judged nothing of the passing, so the packet says
    neither the passed sentence nor the same-stop sentence nor the
    gate-names-no-delivery sentence. Was: all three stood, on the first
    entry's facts alone."""
    root = make_story_project(tmp_path / "c2")
    run = _survey_story(root)
    _step(root, run, gates=[_red_entry(root, [HALF, NO_RED], metrics=METRICS),
                            _red_entry(root, [SKIPPED, HALF, NO_RED])])
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    row = unit_outcome.assess(root, run=run, cycle=CYCLE, story=STORY)["decision"]
    assert row["id"] == f"blocked.{STORY}" and row["reason"] == "stuck", row
    facts = row["no_red"]
    assert facts["passed_all"] is False
    assert facts["new"] is None and facts["sha"] == ""
    text = _packet_text(root, f"blocked.{STORY}")
    assert RED_ONLY not in text
    assert SAME_STOP not in text
    assert NO_DELIVERY not in text
    assert DESCOPE_LEAVES in text


def test_the_same_entry_stored_twice_tells_its_lines_once(tmp_path):
    """C2-1 (3): the same failed red entry stored twice. The packet reads
    the last red entry alone, so its removal line stands exactly once, and
    no sentence stands twice."""
    root = make_story_project(tmp_path / "c3-double")
    run = _survey_story(root)
    place = f"red by removal: src/stats.py{PLACE_MID}; a stub adds and takes nothing out"
    twice = [_red_entry(root, [HALF, NO_RED, place], metrics=dict(METRICS, removed=1)),
             _red_entry(root, [HALF, NO_RED, place], metrics=dict(METRICS, removed=1))]
    _step(root, run, gates=twice)
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    text = _packet_text(root, f"blocked.{STORY}")
    assert text.count(place) == 1, text
    assert text.count("The red gate also said:") == 1, text


def _real_gate_packet(tmp_path, monkeypatch, *, leg: bool, build):
    """A real `vsdd gate red` result (the gate's own builders, as
    test_fix_red_by_removal runs them), stored as the one red entry of a
    blocked tests step in a story project: the packet back."""
    gate_root, run = rbr._project(tmp_path / "gate-world", monkeypatch, leg=leg)
    build(gate_root)
    code, result, err = rbr._gate(gate_root, run)
    assert isinstance(result, dict) and result.get("passed") is False, (result, err)
    sha = str(result.get("sha") or gate_project._git(
        gate_project.worktree_of(gate_root), "rev-parse", "HEAD"))
    root = make_story_project(tmp_path / "packet-world")
    story_run = _survey_story(root)
    _step(root, story_run, gates=[_red_entry(root, list(result["failures"]),
                                             metrics=result.get("metrics"),
                                             passed=bool(result.get("passed")),
                                             sha=sha)])
    closed_code, closed, cerr = _call(root, "checkpoint", "story", "--run", story_run)
    assert closed_code == 0, (closed, cerr)
    assert [d["id"] for d in closed["decisions"]] == [f"blocked.{STORY}"], closed
    return _packet_text(root, f"blocked.{STORY}")


def test_the_real_gate_removal_red_says_what_the_figures_bear(tmp_path, monkeypatch):
    """ORCH-885, world g02 of the report's play: the step takes the root
    export out of the base (the leg) and its new tests are red. The real
    gate's entry carries the removal line and metrics red 2 of new 2, one
    removal. The packet says what the gate found, the place and the red
    count each with its count, and no sentence the figures do not bear: no
    `were red only where`, no same-stop. Was: `The step's tests were red
    only where the step took out what the story's base holds
    (tally/__init__.py).` and the same-stop sentence."""
    def build(gate_root):
        rbr._leg(gate_root, delete_test=False, remove_export=True)

    text = _real_gate_packet(tmp_path, monkeypatch, leg=True, build=build)
    assert ("The red gate found that the step took out what the story's "
            "base holds (tally/__init__.py); the gate counted 2 red new "
            "tests beside that; a test that is red only because lines of "
            "the base were taken out is no honest red.") in text
    assert "were red only where" not in text
    assert SAME_STOP not in text
    assert DESCOPE_LEAVES in text


def test_the_real_gate_honest_stub_beside_a_reworded_base_line(tmp_path, monkeypatch):
    """ORCH-885, world g05 of the report's play: an honest stub beside a
    reworded base line. The real gate answers red 3 of 3 and one removal of
    tally/stats.py; the packet says both, each with its count, and neither
    `were red only where` nor the same-stop sentence — the figures cannot
    tell the honest red from a red by removal. Was: the packet said the
    step's tests were red only where the step took out what the base holds,
    and that retry and direct end at the same stop; neither was true."""
    def build(gate_root):
        gate_project.red_commit(gate_root)
        rbr._edit(gate_root, "tally/stats.py",
                  '"""Small statistical helpers. Pure standard library, no I/O, no state."""',
                  '"""Small statistical helpers: pure standard library, no I/O and no state."""')
        gate_project.commit_story(gate_root, {}, "a docstring line reworded")

    text = _real_gate_packet(tmp_path, monkeypatch, leg=False, build=build)
    assert ("The red gate found that the step took out what the story's "
            "base holds (tally/stats.py); the gate counted 3 red new tests "
            "beside that; a test that is red only because lines of the "
            "base were taken out is no honest red.") in text
    assert "were red only where" not in text
    assert SAME_STOP not in text
    assert DESCOPE_LEAVES in text


def test_a_removal_beside_a_skipped_new_test_says_no_passed(tmp_path):
    """C1-1 (1), the confirm's m10: an entry that holds ``no red test``
    beside a skipped new test AND a removal line of a place says the
    removal without the passing tail and without the red-only sentence,
    and no same-stop sentence."""
    root = make_story_project(tmp_path / "m10")
    place = f"red by removal: src/stats.py{PLACE_MID}; a stub adds and takes nothing out"
    _story_shape_run(root, failures=[SKIPPED, HALF, NO_RED, place])
    text = _packet_text(root, f"blocked.{STORY}")
    assert "were red only where" not in text
    assert "and its new tests still passed" not in text
    assert "The step also took out what the story's base holds (src/stats.py)." in text
    assert SAME_STOP not in text


def test_an_environment_row_beside_the_stop_carries_no_facts(tmp_path):
    """C1-2: the tests step's red-gate stop and an ``implement`` step blocked
    with kind ``environment`` stand in one run -- row 2 fires for the
    environment record, and its row carries no ``no_red`` key: the facts
    ride the red-gate stop's own branch in ``_decision``, not a second walk
    beside it."""
    root = make_story_project(tmp_path / "row-env")
    run = _survey_story(root)
    _step(root, run, name="implement", method="tdd", kind="environment",
          reason="no credentials for the registry", question="", gates=[])
    _step(root, run, gates=[_red_entry(root, [HALF, NO_RED], metrics=METRICS)])
    row = unit_outcome.assess(root, run=run, cycle=CYCLE, story=STORY)["decision"]
    assert row["reason"] == "environment", row
    assert "no_red" not in row, row


def test_a_removal_line_the_failing_gates_block_crowds_out_stands_whole(tmp_path):
    """C1-3, rewritten to the word at the launch (`last`): six failed red
    entries, the LAST holding the removal line of a place third in its
    failures, the five older ones the half rule and ``no red test``. The
    failing-gates block shows the five half-rule lines newest first and is
    full, so the removal line stands whole after ``The red gate also said:
    `` -- exactly once in the packet. Was (the world as C1-3 wrote it, the
    removal line in the OLDEST entry): the packet printed the contradictory
    pair -- the last entry's passed sentence beside the oldest entry's
    `were red only where` -- for the facts of several entries; under the
    last word the packet reads the last red entry alone, whose removal line
    is the one the block does not show."""
    root = make_story_project(tmp_path / "six-entries")
    run = _survey_story(root)
    place = f"red by removal: src/stats.py{PLACE_MID}; a stub adds and takes nothing out"
    entries = [_red_entry(root, [f"fewer than half of the non-exempt new "
                                 f"tests are red ({n} of 3)", NO_RED])
               for n in range(1, 6)]
    entries.append(_red_entry(root, ["fewer than half of the non-exempt new "
                                     "tests are red (6 of 3)", NO_RED, place]))
    _step(root, run, gates=entries)
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    text = _packet_text(root, f"blocked.{STORY}")
    assert text.count(place) == 1, text
    assert f"The red gate also said: {place}" in text
    assert "were red only where" not in text  # the contradictory pair is gone
    assert ("The step also took out what the story's base holds "
            "(src/stats.py), and its new tests still passed.") in text


# -------------------- the fast route's feature frame (ORCH-764, round two) --

FEATURE_REASON = ("The story's behaviour is already delivered on base: "
                  "tally.stats.median stands whole; every AC-1 assertion "
                  "passes on base. No honest red exists without removing "
                  "base behaviour.")
FEATURE_QUESTION = ("Close the story as already delivered, or take median "
                    "out of the base so the story delivers it?")
FEATURE_FAILURES = (
    "fewer than half of the non-exempt new tests are red (0 of 8)",
    "no red test",
)
FEATURE_DETAIL = (f"story {STORY}: step tests stopped: conflict: "
                  f"{FEATURE_REASON} It asks: {FEATURE_QUESTION}")


def _feature_stop(root, run, *, kind="conflict", passed=False, done_too=False):
    """The child story's tests step, stopped behind a failed red entry whose
    failures end in ``no red test``."""
    failures = list(FEATURE_FAILURES)
    _step(root, run, "tests", kind=kind, status="blocked",
          gates=[_red_entry(root, failures, passed=passed)],
          reason=FEATURE_REASON, question=FEATURE_QUESTION)
    if done_too:
        _step(root, run, "tests", attempt=2, status="done", gates=[])


def test_the_feature_frame_opens_blocked_frame_at_the_first_run(tmp_path):
    """On a fast route's feature frame the child story's red-gate stop opens
    the frame's own ``blocked.<frame>`` at the first run, with the first
    round's summary word for word and the detail naming the story, the
    step, the whole reason and the whole question. Red before the round:
    run 1 answered ``partial`` and opened nothing, and the frame retried
    blind."""
    root, cid = _world(tmp_path, "trivial")
    code, data, err = _survey(root)
    assert code == 0 and data.get("run_id"), (data, err)
    _feature_stop(root, data["run_id"])
    code, closed, cerr = _cli(root, "checkpoint", "feature", "--run", data["run_id"], "--json")
    assert code == 0, (closed, cerr)
    assert closed["status"] == "blocked" and closed["next"]["kind"] == "human", closed
    rows = [d for d in closed["decisions"] if d["id"] == "blocked.feature"]
    assert len(rows) == 1, closed
    assert rows[0]["summary"] == SUMMARY, closed
    from vsdd.state.decisions import decision_read

    stored = decision_read(root, f"blocked.feature@{cid}")
    assert stored["status"] == "open" and stored["reason"] == "stuck", stored
    packet = _frame_packet(root, cid, "blocked.feature")
    assert "- the blocked step is tests (method failing-tests)" in packet
    assert FEATURE_REASON in packet  # the frame's builder reads the child's record

    # the framed detail, read from the outcome row itself
    from types import SimpleNamespace

    from vsdd.state.surveys import outcome as frame_outcome

    assessed = frame_outcome.assess(
        root, SimpleNamespace(lock=True, workflow="feature"), cid, "feature",
        run=data["run_id"], now="2026-12-06T00:00:00Z", subject="")
    row = assessed["decision"]
    assert row["kind"] == "blocked" and row["unit"] == "feature", row
    assert row["detail"]["id"] == "blocked.feature", row
    assert row["detail"]["reason"] == "stuck", row
    assert row["detail"]["summary"] == SUMMARY, row
    assert row["detail"]["detail"] == FEATURE_DETAIL, row


def _frame_packet(root, cid, ident):
    path = Path(root) / ".factory" / "cycles" / cid / "decisions" / f"{ident}.md"
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def test_the_feature_frame_survey_refuses_while_open(tmp_path):
    """The survey refuses while the frame's decision waits."""
    root, cid = _world(tmp_path, "trivial")
    code, data, err = _survey(root)
    assert code == 0 and data.get("run_id"), (data, err)
    _feature_stop(root, data["run_id"])
    code, closed, cerr = _cli(root, "checkpoint", "feature", "--run", data["run_id"], "--json")
    assert code == 0, (closed, cerr)

    code, data, err = _survey(root)
    assert code != 0, (data, err)
    assert "waits on decision blocked.feature" in str(err) + str(data), (data, err)


def test_after_retry_the_frame_opens_the_same_stop_again_at_once(tmp_path):
    """After the person's ``retry`` the same stop opens the frame's decision
    again after ONE run -- no count, no second blind run."""
    root, cid = _world(tmp_path, "trivial")
    for round_no in (1, 2):
        code, data, err = _survey(root)
        assert code == 0 and data.get("run_id"), (data, err)
        _feature_stop(root, data["run_id"])
        code, closed, cerr = _cli(root, "checkpoint", "feature", "--run", data["run_id"], "--json")
        assert code == 0, (closed, cerr)
        rows = [d for d in closed["decisions"] if d["id"] == "blocked.feature"]
        assert len(rows) == 1, (round_no, closed)
        if round_no == 1:
            code, said, derr = _person_cli(root, "decide", "blocked.feature",
                                           "retry", "--", "a person's note")
            assert code == 0, (said, derr)


@pytest.mark.parametrize("key", ["kind-gate", "passed-red-entry",
                                 "failed-then-passed-red", "final-done"])
def test_the_feature_frame_opens_nothing_where_the_gate_did_not_measure(tmp_path, key):
    """The worlds where nothing may open at the first run: a child blocked
    with kind ``gate``, a child behind a PASSED red entry, a child whose
    failed red entry a PASSED one follows in the same record (ORCH-886: the
    last red entry decides), and a child whose final record of the step is
    done. Red on the base for ``failed-then-passed-red``: there the frame
    opened ``blocked.<frame>`` behind the failed entry."""
    root, cid = _world(tmp_path, "trivial")
    code, data, err = _survey(root)
    assert code == 0 and data.get("run_id"), (data, err)
    if key == "kind-gate":
        _feature_stop(root, data["run_id"], kind="gate")
    elif key == "passed-red-entry":
        _feature_stop(root, data["run_id"], passed=True)
    elif key == "failed-then-passed-red":
        _step(root, data["run_id"], "tests", kind="conflict", status="blocked",
              gates=[_red_entry(root, list(FEATURE_FAILURES)),
                     _red_entry(root, [], passed=True)],
              reason=FEATURE_REASON, question=FEATURE_QUESTION)
    else:
        _feature_stop(root, data["run_id"], done_too=True)
    code, closed, cerr = _cli(root, "checkpoint", "feature", "--run", data["run_id"], "--json")
    assert code == 0, (closed, cerr)
    assert not [d for d in closed["decisions"] if d["id"] == "blocked.feature"], closed


def test_the_verify_frame_opens_nothing_from_the_childs_records(tmp_path, monkeypatch):
    """The entry names the feature frame only: a verify run whose child
    carries the stop opens no ``blocked.<frame>`` at the first run -- the
    frame's own count stands. The gate-release promise stands in for the
    close's standing, so the checkpoint answers."""
    from .survey_build_project import gr_stand_in

    gr_stand_in(monkeypatch)
    root, cid = _world(tmp_path, "trivial")
    from vsdd.state.runs import run_open

    record = run_open(root, workflow="verify", cycle=cid, session="sess-fbso2",
                      stories=[STORY])
    _feature_stop(root, record["id"])
    code, closed, cerr = _cli(root, "checkpoint", "verify", "--run", record["id"], "--json")
    assert code == 0, (closed, cerr)
    assert not [d for d in closed.get("decisions", [])
                if str(d.get("id", "")).startswith("blocked.")], closed


def test_the_page_says_the_plain_words_and_the_fast_route(tmp_path):
    """The page says in one sentence what the packet says in plain words,
    and the fast route's clause."""
    page = " ".join(
        design_path("topics/human-stops.md").read_text(encoding="utf-8").split())
    assert ("Its packet says in plain words what the gate measured" in page), page
    assert ("that `retry` and `direct` end at the same stop while that "
            "behaviour stands" in page), page
    assert ("the red gate's removal lines stand in the packet whole, so a "
            "delivery the gate names is named there" in page), page
    assert ("the last measure's whole, an earlier measure's while the "
            "packet's budget bears them, the rest counted" in page), page
    assert ("On a fast route's feature frame the same stop of a child story "
            "opens `blocked.<frame>` at once" in page), page
    # C1-4: the clause does not leave the frame's packet promising what its
    # builder does not print.
    assert ("as a 1.0 limit, that frame's packet holds the blocked step's "
            "name, method and whole reason only" in page), page


# --------------------------------------- co-final-product-210-r2 (C2-1) ---


def _deep_removal(n, width=400):
    """One removal line of a deep place at ``width`` characters (the
    report's world m06 place form)."""
    head = (f"red by removal: src/deep/{'p' * 120}/mod{n:03d}.py: the tests "
            "step took out what the story's base holds")
    line = head + ";" + "d" * (width - len(head) - 1)
    assert len(line) == width
    return line


def _gone_removal(n, width=400):
    """One gone-form removal line at ``width`` characters (the report's
    world m06 gone form)."""
    head = (f"red by removal: tests/test_{'g' * 110}.py::test_case_{n:03d}: "
            "a test of the story's base is gone")
    line = head + ";" + "y" * (width - len(head) - 1)
    assert len(line) == width
    return line


EARLIER_SHORT = ("red by removal: src/early.py: the tests step took out what "
                 "the story's base holds; a stub adds and takes nothing out")


def _gap_line(rnd, n):
    """One random prose line of ``n`` characters, the report's fit
    differential's own generator."""
    return "".join(rnd.choice("abcdefghij ") for _ in range(n)).strip() or "x"


def test_the_choice_section_and_settle_line_stand_in_the_c21_world(tmp_path):
    """co-final-product-210-C2-1, the report's world m06 through the real
    survey and checkpoint: an earlier failed red entry with the half rule
    and one removal line, then a failed LAST entry with the half rule, nine
    place-form removal lines and nine gone-form lines of four hundred
    characters. The packet ends with the who-settles line and holds the
    whole choice section. Was: the fit's shown prefix took a dropped plain
    line in the count line's place, the blocks crossed their budget, and
    render's clip of last resort cut the packet at 11,000 bytes inside the
    descope choice's line, the who-settles line gone (measured on the mark
    0c6aa49c, 2026-12-07)."""
    root = make_story_project(tmp_path / "m06-c21")
    run = _survey_story(root)
    last = [_deep_removal(i) for i in range(9)] + [
        _gone_removal(i) for i in range(9)]
    _step(root, run, gates=[_red_entry(root, [HALF, EARLIER_SHORT]),
                            _red_entry(root, [HALF] + last)])
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    ident = f"blocked.{STORY}"
    text = _packet_text(root, ident)
    assert len(text.encode("utf-8")) <= 11_000
    assert text.endswith(packets.settle_line(ident) + "\n"), text[-300:]
    choices = packets._choices("blocked", ident, "stuck", skips=False)
    assert packets._choice_block(choices) in text, text[-600:]


def test_the_fit_stays_inside_the_plain_fit_budget():
    """co-final-product-210-C2-1, a differential of :func:`packets._fit`
    against the fit of the plain lines alone, over generated worlds (line
    sizes, the run's place, budgets; the report's ``fit_diff.py`` is the
    model): the blocks stay within the budget whenever the plain fit does,
    and every line the plain fit keeps is kept. Was: 222 of the report's
    4,447 generated inputs that hold an earlier line sat over their budget
    where the fit of the plain lines alone was inside it."""
    rnd = random.Random(210)
    over = []
    lost = []
    for i in range(1500):
        nplain = rnd.randint(1, 26)
        nearl = rnd.choice([0, 0, 1, 2, 3, 5, 12, 18])
        nev = rnd.randint(0, 7)
        width = rnd.choice([40, 120, 300, 400, 430])
        plain = [_gap_line(rnd, rnd.randint(20, width)) for _ in range(nplain)]
        earl = ["The red gate also said: " + _gap_line(rnd, rnd.randint(min(60, width), width))
                for _ in range(nearl)]
        at = rnd.randint(0, nplain)
        ev = [_gap_line(rnd, rnd.randint(20, 900)) for _ in range(nev)]
        budget = rnd.choice([600, 2000, 4060, 6000, 8000, 9300, 9800, 10300])
        d0, e0 = packets._fit(list(plain), list(ev), budget)
        mixed = (plain[:at] + [packets._Earlier(x) for x in earl] + plain[at:])
        d1, e1 = packets._fit(mixed, list(ev), budget)
        b0 = len((d0 + e0).encode())
        b1 = len((d1 + e1).encode())
        if b0 <= budget and b1 > budget:
            over.append({"i": i, "budget": budget, "plain_bytes": b0,
                         "mixed_bytes": b1, "nplain": nplain, "nearl": nearl,
                         "at": at})
        for line in plain:  # every line the plain fit keeps is kept
            if (("\n" + line + "\n") in ("\n" + d0)
                    and ("\n" + line + "\n") not in ("\n" + d1)):
                lost.append({"i": i, "line": line, "nplain": nplain,
                             "nearl": nearl, "at": at})
    assert not over, over[:5]
    assert not lost, lost[:5]


# ---------------------------------------- co-final-product-210-r2 (W2/W3) ---


def test_two_earlier_entries_take_the_room_left_in_pool_order(tmp_path):
    """ORCH-1105 ruled (W2), the report's world m03: two earlier failed
    entries of eighteen removal lines of four hundred characters, then a
    last entry with the half rule and `no red test` (no removal line of its
    own). The earlier measures' lines take what room is left, paid in pool
    order, each whole while the line fits together with the count line for
    the rest: seventeen are said whole — the pool's head, and each entry's
    first line stands in the failing-gates block — the count line names
    exactly the other seventeen and stands before the position, and the
    account, the position and the failing-gates block stand. Measured here
    on the co-final-product-210-r2 tree, 2026-12-07 (was: the payment was
    all-or-none — 3,427 bytes, all thirty-four lines hidden and counted,
    about 7,500 bytes unused, measured on the mark 0c6aa49c,
    2026-12-07)."""
    root = make_story_project(tmp_path / "m03-room-left")
    run = _survey_story(root)
    earlier_a = [_fat_removal(i) for i in range(18)]
    earlier_b = [_fat_removal(50 + i) for i in range(18)]
    _step(root, run, gates=[_red_entry(root, earlier_a),
                            _red_entry(root, earlier_b),
                            _red_entry(root, [HALF, NO_RED], metrics=METRICS)])
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    text = _packet_text(root, f"blocked.{STORY}")
    assert DETAIL in text
    assert "Position: " in text
    assert "Failing gates:" in text
    assert len(text.encode("utf-8")) <= 11_000
    pool = earlier_a + earlier_b
    said = [line for line in pool
            if f"The red gate also said: {line}" in text]
    # paid in pool order: the failing-gates block shows each earlier entry's
    # first line, so what is said is the head of (earlier_a[1:] +
    # earlier_b[1:]) — seventeen lines here (measured, this tree).
    assert said == (earlier_a[1:] + earlier_b[1:])[:17], len(said)
    for line in said:  # each said line stands whole, exactly once
        assert text.count(line) == 1, line
    counted = len(pool) - len(said) - 2  # the gates block shows two of them
    assert counted == 17
    assert ("17 more removal lines of earlier measures stand in the "
            "step record alone.") in text, text[-400:]
    assert text.index(f"{counted} more removal lines of earlier measures") \
        < text.index("Position: ")  # the count line stands at the run's place


def test_twelve_earlier_lines_pay_in_pool_order(tmp_path):
    """ORCH-1105 ruled (W2), the report's world m07: an earlier failed
    entry with the half rule and twelve removal lines of four hundred
    characters, then a failed last entry with the half rule and ten more.
    The earlier measures' lines are paid in pool order after the last
    measure's own: nine of the twelve are said — the pool's head,
    earlier[:9] (both entries' first failure is the half rule, so the
    failing-gates block shows no pool line here) — and the count line
    names exactly the other three. Measured here on the
    co-final-product-210-r2 tree, 2026-12-07 (was: all twelve hidden
    behind the count line at 6,994 bytes, measured on the mark 0c6aa49c,
    2026-12-07)."""
    root = make_story_project(tmp_path / "m07-pool-order")
    run = _survey_story(root)
    earlier = [_fat_removal(i) for i in range(12)]
    last = [_fat_removal(100 + i) for i in range(10)]
    _step(root, run, gates=[_red_entry(root, [HALF] + earlier),
                            _red_entry(root, [HALF] + last)])
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    text = _packet_text(root, f"blocked.{STORY}")
    assert len(text.encode("utf-8")) <= 11_000
    for line in last:  # the last measure's own lines stand, once
        assert text.count(line) == 1, line
    said = [line for line in earlier
            if f"The red gate also said: {line}" in text]
    assert said == earlier[:9], len(said)  # paid in pool order, the head first
    assert ("3 more removal lines of earlier measures stand in the "
            "step record alone.") in text, text[-400:]


def test_the_count_line_yields_to_the_pages_limit(tmp_path):
    """ORCH-1105 ruled (W3), the report's world e19: an earlier failed red
    entry with the half rule and one short removal line, then a failed last
    entry with the half rule and nineteen removal lines of four hundred
    characters, whose own lines, the position, the failing-gates block and
    the account fill the packet to a few bytes of its budget. Not even the
    one count line fits there, so it is left out: the earlier measure's
    line stands in the step record alone, uncounted, and nothing the bound
    protects yields to the count line (measured on the
    co-final-product-210-r2 tree, 2026-12-07)."""
    root = make_story_project(tmp_path / "e19-pages-limit")
    run = _survey_story(root)
    last = [_fat_removal(100 + i) for i in range(19)]
    _step(root, run, gates=[_red_entry(root, [HALF, EARLIER_SHORT]),
                            _red_entry(root, [HALF] + last)])
    code, closed, err = _call(root, "checkpoint", "story", "--run", run)
    assert code == 0, (closed, err)
    text = _packet_text(root, f"blocked.{STORY}")
    assert DETAIL in text
    assert "Position: " in text
    assert "Failing gates:" in text
    assert len(text.encode("utf-8")) <= 11_000
    for line in last:  # the last measure's own lines stand, once
        assert text.count(line) == 1, line
    assert "more removal lines of earlier measures" not in text, text[-400:]
    assert "stands in the step record alone" not in text, text[-400:]


# ----------------------------- co-final-product-210-r2, C1-1 and C1-2 ----


def test_the_run_place_bears_an_earlier_line_at_the_kept_prefix_end():
    """co-final-product-210-r2-C1-1, direct on :func:`packets._fit`: the
    boundary of the run-place condition, ``d_shown >= before_run`` — the
    run's place lies inside the kept prefix exactly while the plain fit
    keeps every plain line before the run. (a) With an ample budget both
    earlier lines are said whole and no count line stands. (b) Where the
    plain fit keeps exactly the lines before the run and the room left
    bears one earlier line beside the count line for the rest, that line
    is said, at the run's place. Was: with the condition's first
    occurrence ``d_shown > before_run``, an earlier line the packet says
    today went unsaid whenever the run stood right behind the kept prefix
    (the report's fit differential: 430 of the 4,447 inputs that hold an
    earlier line change what is said; measured on the
    co-final-product-210-r2 tree, 2026-12-07)."""
    # (a) the run's place lies inside a wholly kept prefix
    d, e = packets._fit(["a" * 100, "b" * 100, packets._Earlier("c" * 50),
                         packets._Earlier("d" * 50)], [], 10_000)
    assert "c" * 50 in d and "d" * 50 in d
    assert "more removal lines" not in d
    # (b) the kept prefix ends exactly at the run's place: d_shown == before_run
    d, e = packets._fit(["a" * 100, packets._Earlier("c" * 50),
                         packets._Earlier("d" * 200), "b" * 200], [], 262)
    assert "c" * 50 in d  # the earlier line the room bears is said
    assert d.index("c" * 50) > d.index("a" * 100)  # behind the kept prefix
    # the count line for the rest stands at the run's place, after the line
    count = "One more removal line of an earlier measure stands in the step record alone."
    assert count in d
    assert d.index("c" * 50) < d.index(count)
    assert "d" * 200 not in d  # the line itself: hidden
    assert "(and 1 more)" in d  # the dropped plain line counted in the tail
    assert len((d + e).encode("utf-8")) <= 262


def test_every_unpaid_earlier_line_fits_whole():
    """co-final-product-210-r2-C1-2, direct on :func:`packets._fit`: where
    every line still unpaid would fit in the room left, none is counted —
    two earlier lines of fifty bytes with 102 bytes free beside a kept
    line of three hundred are both said, with no count line. Was: the scan
    reserved the count line's room though no line stayed to count, and the
    packet said that two removal lines stand in the step record alone
    while the budget bore both (the report's fit differential input 5532:
    0c6aa49c says both, 724d8962 counts both; measured on the
    co-final-product-210-r2 tree, 2026-12-07)."""
    d, e = packets._fit(["p" * 300, packets._Earlier("e" * 50),
                         packets._Earlier("f" * 50)], [], 423)
    assert "e" * 50 in d and "f" * 50 in d
    assert "more removal lines" not in d
    assert len((d + e).encode("utf-8")) <= 423
