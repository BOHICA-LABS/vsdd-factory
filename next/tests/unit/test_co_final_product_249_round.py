"""The round of co-final-product-249: the close-out's last entries, made
and pinned.

fix-release-gate-baseline-C2-3 by the orchestrating session's word (W1,
way (a)): the command's own exit line stands in the wave gate's two judges
(_suite_judge's and _lint_judge's applied branches), the release gate asks
the judge alone, and gate_release._restore_exit_line and _sarif_now are
gone. The wave gate's cells that move are pinned through the wave gate's
worker in tests/unit/test_fix_release_gate_baseline.py, both gates' pages
say the one rule, and the rows of fix_release_gate_baseline_breaks.json are
anchored on the rule's new home.

ORCH-1440 rides the round: the stamp's record line carries every part of
the record that a row of the check reads and the digest of the cycle's own
red tests. Here stands the world of the line's digest being the multiset's
(and not the set's, and not the count of the identities'): the lint report
holds one identity twice and the record lists it twice; the record then
lists it once; unbroken the second call is measured again and fails —
under a set digest, and under the count alone, the stamp stands and the
stale pass is served (the round's table measures both mutants red).
"""

import pytest

from tests.unit import release_project as rp
from tests.unit import wave_project
from tests.unit.test_co_final_product_236_round import _part_row
from tests.unit.test_fix_release_gate_baseline import (
    LINT,
    _exit_part,
    _failing,
    _head_fixes_the_old_failure,
    _identity,
    _lint_project,
    _suite_project,
    _term_script,
    _wave_work,
    _work,
)


def test_the_line_counts_its_multiset(tmp_path):
    """The lint report holds one identity twice and the record lists it
    twice; the record then lists the identity once (its count, pages and
    digest following); the second call at the same head is measured again
    and fails on the identity the raised record holds once — the line's
    digest is the multiset's, so two records that differ only in how often
    an identity stands tell the check's stamp apart."""
    ns = _lint_project(tmp_path, "ms1", ["OLD1", "OLD1"])
    one = _identity(tmp_path, "OLD1")
    rp.baseline_with(ns, "ingest", parts={
        "lint": {"mode": "ids", "items": [one, one]}})
    rp.set_cycle_baseline(ns, "ingest")
    first = _work(ns, "job24900work000")
    assert first["passed"] is True, first["failures"]
    _part_row(ns, "lint", [one])
    second = _work(ns, "job24900work001")
    assert second["metrics"]["measured"] == ["baseline"], second["metrics"]
    assert second["passed"] is False, second["failures"]
    assert second["failures"] == [
        "lint fails on what the baseline does not list: 1 new, False failed"]


def test_negative_record_excuses_nothing_at_any_gate(tmp_path):
    """C1-7: the tests part in mode exit recorded at the negative exit -15
    (a lane ended by SIGTERM), every JUnit case passing at the head — a
    record that holds a negative value excuses nothing at any gate
    ([[record:baseline]]): the release gate's and the wave gate's workers
    both answer the row with the command's own exit line. This is the one
    cell that moves from passed to failed (W1's careful direction, named in
    the round's outcome): before it, the record's negative value met the
    excuse at the record's own status and both gates answered passed True."""
    import sys

    ns = _suite_project(tmp_path, "neg249", old_at_base=False)
    term = _term_script(tmp_path, "neg249")
    wave_project.set_keys(
        ns.root, "commands",
        test=f"{sys.executable} tools/junit_runner.py; "
             f"exec {sys.executable} {term}")
    rp.baseline_with(ns, "ingest", parts={"tests": {"mode": "exit"}})
    _exit_part(ns, "tests", -15)
    rp.set_cycle_baseline(ns, "ingest")
    served = _work(ns, "job24900neg000")
    assert served["passed"] is False, served["failures"]
    assert served["failures"] == ["commands.test failed (exit -15)"], served["failures"]
    waved = _wave_work(ns, "wave24900neg000")
    assert waved["passed"] is False, waved["failures"]
    assert waved["failures"] == ["commands.test failed (exit -15)"], waved["failures"]


def test_the_suites_signal_line_stands_for_a_part_in_mode_ids_alone(tmp_path):
    """The report's repair (tests alone), re-ruled by ORCH-1596: the mode
    condition of the suite's signal arm had no guard — the arm made to
    answer in every mode left the round's files green. Through the wave
    gate's worker, the lane ended by SIGTERM after the runner wrote its
    report, one case failing at the base and at the head, in no red record
    of the cycle. Under a tests part in mode ids that lists the case the
    row keeps the command's own exit line (O7s at the wave gate). Under a
    tests part no take has measured (mode none) the row keeps the command's
    own exit line too, where it stood passed before the repair (ORCH-1596:
    a suite that a signal ended fails at the wave gate in every mode but
    exit, as at the release gate, whose worker refuses a part in mode none
    without the baseline). The break row suite-signal-arm-reaches-every-mode
    restores the arm's former mode condition, a part in mode ids alone, and
    is measured red against the second arm of this case."""
    import sys

    def world(name, parts):
        ns = _suite_project(tmp_path, name)
        ids = _failing(ns)
        term = _term_script(tmp_path, name)
        wave_project.set_keys(
            ns.root, "commands",
            test=f"{sys.executable} tools/junit_runner.py; "
                 f"exec {sys.executable} {term}")
        rp.baseline_with(ns, "ingest", parts=parts(ids))
        rp.set_cycle_baseline(ns, "ingest")
        return ns

    listed = world("sgi249", lambda ids: {
        "tests": {"mode": "ids", "items": list(ids)}})
    out = _wave_work(listed, "wave24900sgi000")
    assert out["passed"] is False, out["failures"]
    assert out["failures"] == ["commands.test failed (exit -15)"]

    unmeasured = world("sgn249", lambda ids: {})
    out = _wave_work(unmeasured, "wave24900sgn000")
    assert out["passed"] is False, out["failures"]
    assert out["failures"] == ["commands.test failed (exit -15)"]


def _killed_world(tmp_path, name, row, shape):
    """The sample whose `row` command (the suite's or the lint's) writes its
    report and is then ended by SIGKILL, under a record whose part stands in
    mode ids, exit or none; answers the sample and the part's name. The
    suite, `ids`: one case fails at the base and at the head, in no red
    record of the cycle, and the record lists it (O7s's shape). The suite,
    `exit`: every case passes; `exit-red`: one case fails at the head
    alone, in no red record (S4's project); the record holds exit 1. The
    suite, `none`: the same failing case as `ids`, and the record taken with
    parts={} — every part seeded in mode none, no take has measured (C1-3's
    suite-old-none-KILL). The lint: the SARIF names OLD1, and the record
    lists it (O7's shape) or holds exit 1."""
    import sys

    mode = shape.partition("-")[0]
    kill = tmp_path / f"{name}-kill.py"
    kill.write_text("import os, signal\nos.kill(os.getpid(), signal.SIGKILL)\n",
                    encoding="utf-8")
    ns = _suite_project(tmp_path, name,
                        old_at_base=row == "suite" and mode in ("ids", "none"),
                        new_at_head=shape == "exit-red")
    if row == "suite":
        part, items = "tests", (_failing(ns) if mode == "ids" else [])
        wave_project.set_keys(
            ns.root, "commands",
            test=f"{sys.executable} tools/junit_runner.py; exec {sys.executable} {kill}")
    else:
        part, items = "lint", ([_identity(tmp_path, "OLD1")] if mode == "ids" else [])
        script = tmp_path / f"{name}-lint.py"
        script.write_text(LINT, encoding="utf-8")
        wave_project.set_keys(
            ns.root, "commands",
            lint=f"{sys.executable} {script} OLD1; exec {sys.executable} {kill}",
            lint_report="sarif:build/lint.sarif")
    rp.baseline_with(ns, "ingest",
                     parts=({} if shape == "none"
                            else {part: {"mode": mode, "items": items}}))
    if mode == "exit":
        _exit_part(ns, part, 1)
    rp.set_cycle_baseline(ns, "ingest")
    return ns, part


def _asked_at_every_signal(monkeypatch, ns, key, row, part):
    """The wave gate's real worker, asked once; inside it the row's judge is
    asked again, in the worker's own scope and beside the report the lane
    wrote, with the command's status put to each status a signal can leave
    (-2 down to -(NSIG - 1); -1 is the did-not-run sentinel, h1 to h4's),
    three times over: while the record's part holds exit 0, exit 1, and
    that same negative status. Answers the worker's result and the judge's
    failure lines by (the record's exit, the status)."""
    import dataclasses
    import signal

    from vsdd.gates import gate_wave

    name = {"suite": "_SUITE", "lint": "_LINT"}[row]
    real = getattr(gate_wave, name)
    seen = {}

    def judge(scope, ran):
        answer = real.judge(scope, ran)
        for held in (0, 1, "the status"):
            for code in range(-2, -signal.NSIG, -1):
                _exit_part(ns, part, code if held == "the status" else held)
                played = dict(ran)
                played[row] = dataclasses.replace(ran[row], code=code)
                seen[held, code] = list(real.judge(scope, played).failures)
        return answer

    with monkeypatch.context() as patch:
        patch.setattr(gate_wave, name, dataclasses.replace(real, judge=judge))
        out = _wave_work(ns, key)
    return out, seen


@pytest.mark.parametrize("row,shape", [
    ("suite", "ids"), ("suite", "exit"), ("suite", "exit-red"),
    ("lint", "ids"), ("lint", "exit")])
def test_a_signal_fails_the_row_whatever_its_number(tmp_path, monkeypatch, row, shape):
    """The report's repair, its second form (tests alone): the signal's
    line was held at SIGTERM alone — an arm that answers for -15 and for no
    other status left every test green while a suite or a lint that SIGKILL
    ended passed both gates under a part in mode ids. Five worlds, the
    row's command ended by SIGKILL after it wrote its report: the release
    gate's worker and the wave gate's both fail the row with its line
    whole; and inside the wave gate's worker the row's judge fails the row
    at every status a signal can leave, whatever its number and whatever
    exit the record's part holds (0, 1, or that same negative value: a
    record that holds a negative value excuses nothing, C1-7's cell at
    every number). Mode ids (the report names only what the record lists):
    the command's own exit line. Mode exit: the suite whose every case
    passes keeps the exit line; the suite with a failing case that is not
    the cycle's own, and the lint, are refused by the wave gate's judge in
    its own sentence."""
    tag = f"k{row[0]}{shape[0]}{shape[-1]}"
    ns, part = _killed_world(tmp_path, f"{tag}249", row, shape)

    def line(code):
        if (row, shape) == ("lint", "exit"):
            return ["lint fails on what the baseline does not list: 0 new, True failed"]
        if shape == "exit-red":
            return ["the suite fails on what the baseline does not list: 1 new"]
        return [f"commands.{'test' if row == 'suite' else 'lint'} failed (exit {code})"]

    served = _work(ns, f"job24900{tag}000")
    waved, seen = _asked_at_every_signal(
        monkeypatch, ns, f"wave24900{tag}000", row, part)
    for out in (served, waved):
        assert out["passed"] is False, out["failures"]
        assert out["failures"] == line(-9)
    assert len(seen) >= 90
    assert {at: said for at, said in seen.items() if said != line(at[1])} == {}


def test_a_sigkill_ends_a_mode_none_suite_like_the_others(tmp_path, monkeypatch):
    """C1-3's worlds (suite-old-none-KILL and suite-new-none-KILL, one world
    here: the failing case stands at the base and at the head, in no red
    record of the cycle): the lane is ended by SIGKILL after the runner
    wrote its report, under a tests part no take has measured (mode none).
    The wave gate's worker answers the command's own exit line and no other
    (ORCH-1596: a suite that a signal ended fails at the wave gate in every
    mode but exit); the release gate's worker, which judges a part in mode
    none without the baseline, answers the exit line and names the failing
    case beside it; and inside the wave gate's worker the suite judge
    answers the command's own exit line at every status a signal can leave
    (-2 down to -(NSIG - 1)), the mode-none part's exit never set. The break
    row suite-signal-arm-none-at-sigterm-alone holds the arm at mode ids or
    at the SIGTERM number alone and is measured red against this case."""
    import dataclasses
    import signal

    from vsdd.gates import gate_wave

    ns, _part = _killed_world(tmp_path, "knn249", "suite", "none")
    case = _failing(ns)[0]

    served = _work(ns, "job24900knn000")
    assert served["passed"] is False, served["failures"]
    assert served["failures"] == ["commands.test failed (exit -9)",
                                  f"failed: {case}"]

    real = gate_wave._SUITE
    seen = {}

    def judge(scope, ran):
        answer = real.judge(scope, ran)
        for code in range(-2, -signal.NSIG, -1):
            played = dict(ran)
            played["suite"] = dataclasses.replace(ran["suite"], code=code)
            seen[code] = list(real.judge(scope, played).failures)
        return answer

    with monkeypatch.context() as patch:
        patch.setattr(gate_wave, "_SUITE", dataclasses.replace(real, judge=judge))
        waved = _wave_work(ns, "wave24900knn000")
    assert waved["passed"] is False, waved["failures"]
    assert waved["failures"] == ["commands.test failed (exit -9)"]
    assert len(seen) >= signal.NSIG - 2
    assert {code: said for code, said in seen.items()
            if said != [f"commands.test failed (exit {code})"]} == {}


@pytest.mark.parametrize("fault", ["summary", "closure"])
def test_a_pass_with_no_baseline_named_is_not_served_over_a_broken_record(tmp_path, fault):
    """The second form: a pass recorded while the cycle names NO baseline is
    not served after the cycle names a record that cannot be applied, at
    the same head — a record whose summary fails its shape, or one whose
    closure does not parse. The reader's arm for a cycle that names no
    baseline answers `none`, a token of its own beside `corrupt` and
    `unreadable`: the second call is measured again and the wave gate's
    judge answers loud. (Round 236's two worlds start from a cycle that
    names a record that is not there, the reader's `no_record` arm, and
    stay green when the arm for no name at all answers either other
    token.)"""
    ns = _suite_project(tmp_path, f"nb{fault[0]}249", old_at_base=False)
    first = _work(ns, f"job24900nb{fault[0]}000")
    assert first["passed"] is True, first["failures"]
    if fault == "summary":
        from vsdd.state.cycles import closure_update

        rp.baseline_with(ns, "ingest", parts={})
        closure_update(ns.root, "_standing", "ingest", "",
                       lambda record: record["baseline"].update(kind="page"))
    else:
        unit = ns.root / ".factory" / "cycles" / "_standing" / "units" / "ingest.json"
        unit.parent.mkdir(parents=True, exist_ok=True)
        unit.write_text("{ not json", encoding="utf-8")
    rp.set_cycle_baseline(ns, "ingest")
    second = _work(ns, f"job24900nb{fault[0]}001")
    assert second["metrics"]["measured"] == ["baseline"], second["metrics"]
    assert second["passed"] is False, second["failures"]
    loud = second["failures"][0]
    if fault == "summary":
        assert second["failures"] == [
            "the baseline could not be applied: the baseline summary is missing its kind"]
    else:
        assert loud.startswith("the baseline could not be applied: "), second["failures"]
        assert "ingest.json: does not parse" in loud, second["failures"]


def test_an_ids_part_that_holds_an_exit_excuses_nothing(tmp_path):
    """The second form, the one cell beside the signals' that the walk of
    the excuse's lines found unheld: the excuse at the record's own status
    is a part in mode exit's alone (a part that failed at the baseline and
    has NO report). XS1 with the record a take writes at a red base — the
    tests part in mode ids, its list the base's failing case, its exit 1;
    the head has fixed the case, every JUnit case passes and the command
    exits 1 — fails at both gates with the command's own exit line: the
    report accounts for the exit by nothing. (XS1's own record holds exit
    0, and stays green when the excuse reaches a part in mode ids.)"""
    ns, ids = _head_fixes_the_old_failure(tmp_path, "xse249")
    rp.baseline_with(ns, "ingest", parts={
        "tests": {"mode": "ids", "items": list(ids)}})
    _exit_part(ns, "tests", 1)
    rp.set_cycle_baseline(ns, "ingest")
    for out in (_work(ns, "job24900xse000"), _wave_work(ns, "wave24900xse000")):
        assert out["passed"] is False, out["failures"]
        assert out["failures"] == ["commands.test failed (exit 1)"]
