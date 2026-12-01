"""The acceptance tests of the round fix-spike-label (ORCH-54, part 3) and
the round's own surface, through the real hook entry — the whole registry, no
row narrowed — with journals laid out as the platform lays them out and
labels in the shipped form (``rewrite/spec/topics/prelude-run-spike.md``:
``spike <n> <run>: <step key or the question's first 48 characters>``).

The three cases of ``WR-registers-spikes-F1-1``, each refused
``asker_mismatch`` where the stack exited 0 before this round:

(a) a runner sent for a code-reviewer's step names the implementer's step;
(b) a runner of another run names this run's step;
(c) attempt 1 named while attempt 2 exists.

Beside them, the legitimate openings that must keep passing, the named spike,
the question label, and the loud label of a form the rule does not know
(``spike.label_unread``, part 5 of the ruling).
"""

from __future__ import annotations

import json
from pathlib import Path

from tests.hooks import test_spike_bounds_support as sup
from tests.hooks.test_spike_bounds_rule import blocked, read_session  # noqa: F401

RUN_ID = "r-20261130-0915-ab"
IMPLEMENTER_KEY = "story/S-1.01/implement.1"
REVIEWER_KEY = "story/S-1.01/review.2"
#: The label the shipped prelude's ``runSpike`` builds for a spike step of the
#: reviewer's (the run id is vsdd's own ``RUN.id``, the ``First run:`` line's
#: ``--run``).
STEP_LABEL = f"spike 3 {RUN_ID}: {REVIEWER_KEY}"


def session_folder(root: Path, *, agent_id: str = "a-runner", label: str = STEP_LABEL) -> str:
    """One session folder laid out as platform item 56 lays it out, the way
    ``test_spike_bounds_rule`` lays its own out: the main session's
    transcript ``<folder>.jsonl``, one run directory holding the step's
    transcript and the journal's ``started`` line. Returns the
    ``transcript_path`` the payload carries."""
    folder = root / "sess-fold" / "main-session"
    run_dir = folder / "subagents" / "workflows" / "wf_00fc7324-aa3"
    run_dir.mkdir(parents=True, exist_ok=True)
    (root / "sess-fold" / "main-session.jsonl").write_text("", encoding="utf-8")
    (run_dir / f"agent-{agent_id}.jsonl").write_text("", encoding="utf-8")
    (run_dir / "journal.jsonl").write_text(
        json.dumps({"type": "launched", "key": REVIEWER_KEY}) + "\n"
        + json.dumps(
            {"type": "started", "key": REVIEWER_KEY, "agentId": agent_id,
             "label": label, "phase": "P"}
        )
        + "\n",
        encoding="utf-8",
    )
    return str(root / "sess-fold" / "main-session.jsonl")


def opening(root, command: str, *, label: str = STEP_LABEL, agent_id: str = "a-runner"):
    """One ``spike open`` call of a runner whose journal's ``started`` line
    carries ``label`` in the shipped form."""
    value = sup.payload(root, "Bash", {"command": command}, agent_id=agent_id)
    value["transcript_path"] = session_folder(root, agent_id=agent_id, label=label)
    return value


# --- the three cases of WR-registers-spikes-F1-1 -------------------------------


def test_a_reviewer_runner_naming_the_implementers_step(tmp_path):
    """(a) A runner sent for a code-reviewer's step that names the
    implementer's ``needs_spike`` step: refused ``asker_mismatch``, where the
    stack before the round let it through with exit 0 (measured
    2026-11-30)."""
    root = sup.make_project(tmp_path)
    err = blocked(
        root,
        opening(root, f"vsdd spike open --run {RUN_ID} --step {IMPLEMENTER_KEY} --json"),
        "asker_mismatch",
    )
    assert REVIEWER_KEY in err and IMPLEMENTER_KEY in err, err
    # the admission that decides was recorded at the first sight
    record = read_session(root)
    assert record["admissions"][0]["step"] == REVIEWER_KEY
    assert record["admissions"][0]["run"] == RUN_ID


def test_b_another_runs_runner_naming_this_runs_step(tmp_path):
    """(b) A runner of another run that names this run's reviewer step: its
    ``--step`` agrees and its ``--run`` does not — refused
    ``asker_mismatch``."""
    root = sup.make_project(tmp_path)
    other = "r-20261130-1200-cd"
    err = blocked(
        root,
        opening(root, f"vsdd spike open --run {other} --step {REVIEWER_KEY} --json"),
        "asker_mismatch",
    )
    assert RUN_ID in err and other in err, err


def test_c_attempt_one_named_while_attempt_two_exists(tmp_path):
    """(c) Attempt 1 named while attempt 2 exists (WR-registers-spikes-14
    case 3): the runner was sent for attempt 2, the attempt that exists — its
    journal's label names ``implement.2`` — and its opening names the
    superseded ``implement.1``; refused ``asker_mismatch``."""
    root = sup.make_project(tmp_path)
    attempt_one = "story/S-1.01/implement.1"
    attempt_two = "story/S-1.01/implement.2"
    value = opening(
        root,
        f"vsdd spike open --run {RUN_ID} --step {attempt_one} --json",
        label=f"spike 1 {RUN_ID}: {attempt_two}",
    )
    err = blocked(root, value, "asker_mismatch")
    assert attempt_one in err and attempt_two in err, err


def test_d_step_runner_opening_another_run_without_step(tmp_path):
    """(d) The run is compared whether or not the opening names a ``--step``
    (ORCH-54's ruling, part 2): a runner sent for review.2 of run
    ``r-20261130-0915-ab`` whose opening carries only the ``--run`` of
    another run — the run entrance — is refused ``asker_mismatch``, though
    the stack before the part let it through with exit 0."""
    root = sup.make_project(tmp_path)
    other = "r-20261130-1200-cd"
    err = blocked(
        root,
        opening(root, f"vsdd spike open --run {other} --json"),
        "asker_mismatch",
    )
    assert RUN_ID in err and other in err, err
    record = read_session(root)
    assert record["admissions"][0]["step"] == REVIEWER_KEY
    assert record["admissions"][0]["run"] == RUN_ID





# --- the legitimate openings that must keep passing ----------------------------


def test_legitimate_step_spike_passes(tmp_path):
    """No ordinary spike becomes a refusal: a runner that opens with the step
    and the run its prompt gives — the prelude puts the same ``RUN.id`` in
    the label and in the ``First run:`` line — passes, and its admission is
    recorded once."""
    root = sup.make_project(tmp_path)
    value = opening(root, f"vsdd spike open --run {RUN_ID} --step {REVIEWER_KEY} --json")
    code, _out, err = sup.fire(root, value)
    assert code == 0, err
    record = read_session(root)
    assert len(record["admissions"]) == 1
    assert record["admissions"][0]["step"] == REVIEWER_KEY
    assert record["admissions"][0]["run"] == RUN_ID
    # a second call records the same admission once more than never: the
    # store's dedupe holds the triple
    code, _out, err = sup.fire(root, value)
    assert code == 0, err
    assert len(read_session(root)["admissions"]) == 1


def test_second_spike_of_the_same_step_passes(tmp_path):
    """A second spike served for the same step (the per-step limit allows
    two) carries its own counter in the label and the same run and key: it
    passes, and the dedupe folds it into the one admission."""
    root = sup.make_project(tmp_path)
    first = opening(root, f"vsdd spike open --run {RUN_ID} --step {REVIEWER_KEY} --json",
                    label=f"spike 1 {RUN_ID}: {REVIEWER_KEY}")
    code, _out, err = sup.fire(root, first)
    assert code == 0, err
    second = opening(root, f"vsdd spike open --run {RUN_ID} --step {REVIEWER_KEY} --json",
                     label=f"spike 2 {RUN_ID}: {REVIEWER_KEY}")
    code, _out, err = sup.fire(root, second)
    assert code == 0, err
    assert len(read_session(root)["admissions"]) == 1


def test_named_spike_passes_without_a_step_admission(tmp_path):
    """The named form ``spike open <name>`` carries no run and no key in its
    label and no ``--step`` on its ``First run:`` line: it passes, and no
    step admission is recorded and no ``spike.label_unread`` is logged — the
    named form is a known label, not a drift."""
    root = sup.make_project(tmp_path)
    value = opening(
        root, f"vsdd spike open --name probe --run {RUN_ID} --json",
        label="spike open probe",
    )
    code, _out, err = sup.fire(root, value)
    assert code == 0, err
    assert read_session(root)["admissions"] == []
    assert "spike.label_unread" not in _events(root)


def test_run_entrance_without_step_passes(tmp_path):
    """A run-entrance opening (the ``spike`` workflow's own, ``--run``
    alone) still has its ``--run`` compared against the admission's run
    without a ``--step`` — and the ids agree, as the prelude's ``First
    run:`` line and label guarantee for a legitimate runner: it passes."""
    root = sup.make_project(tmp_path)
    value = opening(root, f"vsdd spike open --run {RUN_ID} --json")
    code, _out, err = sup.fire(root, value)
    assert code == 0, err


def test_question_label_records_no_admission_and_passes(tmp_path):
    """A question label (the question's first 48 characters, no key) is a
    known form: no admission, no event, the opening passes."""
    root = sup.make_project(tmp_path)
    label = f"spike 4 {RUN_ID}: why does the fold not hold under load"
    value = opening(
        root, f"vsdd spike open --run {RUN_ID} --step {IMPLEMENTER_KEY} --json",
        label=label,
    )
    code, _out, err = sup.fire(root, value)
    assert code == 0, err
    record = read_session(root)
    assert record["admissions"] == []
    assert "spike.label_unread" not in _events(root)


def test_question_label_with_newline_logs_no_event(tmp_path):
    """A question whose first 48 characters hold a newline: the label is the
    step form over a question, a known shape (finding fix-spike-label-C1-3),
    so it records no admission and logs no ``spike.label_unread`` — the
    drift judge reads the label whole, across the newline."""
    root = sup.make_project(tmp_path)
    label = f"spike 4 {RUN_ID}: why does\nit fail"
    value = opening(
        root, f"vsdd spike open --run {RUN_ID} --step {IMPLEMENTER_KEY} --json",
        label=label,
    )
    code, _out, err = sup.fire(root, value)
    assert code == 0, err
    record = read_session(root)
    assert record["admissions"] == []
    assert "spike.label_unread" not in _events(root)


# --- part 5: a label the rule cannot read is loud ------------------------------


def _events(root) -> str:
    return "".join(
        p.read_text(encoding="utf-8") for p in (root / "events").glob("**/*.jsonl")
    )


def test_legacy_label_is_unread_but_not_refused(tmp_path):
    """The form the rule does not know — here the pre-round step form
    ``spike <n>: <key>`` — is not passed over in silence: ``spike.label_unread``
    is logged once, and the opening is not refused on it (a legitimate runner
    opens with the step and the run its prompt gives)."""
    root = sup.make_project(tmp_path)
    value = opening(
        root, f"vsdd spike open --run {RUN_ID} --step {REVIEWER_KEY} --json",
        label="spike 3: story/S-1.01/review.2",
    )
    code, _out, err = sup.fire(root, value)
    assert code == 0, err
    assert read_session(root)["admissions"] == []
    events = _events(root)
    assert events.count('"spike.label_unread"') == 1, events


def test_foreign_spike_prefixed_label_is_unread_too(tmp_path):
    """Any ``spike ``-prefixed label of an unknown shape speaks — the drift
    of a future form shows; a label that does not begin ``spike `` stays
    silent (the platform writes labels this rule does not judge). The second
    runner is its own agent's first sight, so the guard is measured and not
    passed over on a second sight."""
    root = sup.make_project(tmp_path)
    value = opening(
        root, f"vsdd spike open --run {RUN_ID} --step {REVIEWER_KEY} --json",
        label="spike two runs three",
    )
    code, _out, err = sup.fire(root, value)
    assert code == 0, err
    assert '"spike.label_unread"' in _events(root)
    other = opening(
        root, "vsdd spike open --run r-x --json",
        agent_id="a-second", label="story · build #1",
    )
    code, _out, err = sup.fire(root, other)
    assert code == 0, err
    assert _events(root).count('"spike.label_unread"') == 1


# --- C1-5: a repeated flag is read the way vsdd's argparse reads it ------------


def test_repeated_flags_are_read_last_wins(tmp_path):
    """A repeated ``--step`` or ``--run`` is read the way the argparse
    parser of ``vsdd spike open`` reads it — the last occurrence decides
    (finding fix-spike-label-C1-5). Both measured cases open with an
    agreeing first occurrence and a disagreeing last one; the rule that read
    the first occurrence let each through with exit 0, the rule that reads
    the last refuses each ``asker_mismatch``."""
    root = sup.make_project(tmp_path)
    late_step = opening(
        root,
        f"vsdd spike open --run {RUN_ID} --step {REVIEWER_KEY}"
        f" --step {IMPLEMENTER_KEY} --json",
    )
    err = blocked(root, late_step, "asker_mismatch")
    assert REVIEWER_KEY in err and IMPLEMENTER_KEY in err, err
    other = sup.make_project(tmp_path / "second")
    late_run = opening(
        other,
        f"vsdd spike open --run {RUN_ID} --run r-20261130-1400-ef"
        f" --step {REVIEWER_KEY} --json",
    )
    err = blocked(other, late_run, "asker_mismatch")
    assert RUN_ID in err and "r-20261130-1400-ef" in err, err


# --- C1-2: the store's dedupe key carries the run -------------------------------


def test_store_keeps_two_runs_of_one_step_apart(tmp_path):
    """The dedupe key of :func:`vsdd.hooks.admissions.step_admit` is agent,
    step and run: one runner's admission for one step in two runs is two
    admissions, so the rule's run comparison can refuse the second run's
    opening (finding fix-spike-label-C1-2)."""
    root = sup.make_project(tmp_path)
    from vsdd.hooks import admissions

    admissions.step_admit(root, sup.SESSION, "a-runner", REVIEWER_KEY, run=RUN_ID)
    admissions.step_admit(root, sup.SESSION, "a-runner", REVIEWER_KEY, run="r-other-1")
    admissions.step_admit(root, sup.SESSION, "a-runner", REVIEWER_KEY, run=RUN_ID)
    record = read_session(root)
    assert [(a["step"], a.get("run", "")) for a in record["admissions"]] == [
        (REVIEWER_KEY, RUN_ID),
        (REVIEWER_KEY, "r-other-1"),
    ]
