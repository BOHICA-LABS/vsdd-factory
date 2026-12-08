"""co-final-product-236's round: the close-out's last entries, made and
pinned.

fix-release-gate-baseline-C1-5: the release gate's stamp takes the served
baseline record's line — the record's name and, for the two wave parts, the
summary's mode, exit and digest — so a check recorded as passed under one
record is not served after the record changes at the same head: the row is
measured again. The world measured on the mark (S4's project passes with the
tests part in mode exit; the part is raised to ids with an empty list; the
worker runs again at the same head: passed True, []) answers the fresh
verdict here, and the break row of co_final_product_236_breaks.json drops
the record's line and is measured red by the breaks tool.

The confirmation's C1-1 follow: the stamp's record line carries a token for
every state the wave gate's judge tells apart — ``none`` where nothing is
served, ``unreadable`` on a store fault, ``corrupt`` where the record stands
and does not parse, through the one reader _served_baseline — and the two
re-measure worlds of a pass recorded while no record stands stand here.
"""

from tests.unit import release_project as rp
from tests.unit.test_fix_release_gate_baseline import (
    _exit_part,
    _failing,
    _identity,
    _lint_project,
    _suite_project,
    _work,
)


def _raise_tests_part_to_ids(ns) -> None:
    """The record changes at one head: the tests part is raised from mode
    exit to mode ids with an empty list (its count, pages and digest already
    hold an empty list, so the summary stays consistent)."""
    from vsdd.state.cycles import closure_update

    closure_update(ns.root, "_standing", "ingest", "",
                   lambda r: r["baseline"]["parts"]["tests"].update(mode="ids"))


def test_served_repeat_after_the_record_changed(tmp_path):
    """fix-release-gate-baseline-C1-5: S4's project passes; the record's
    tests part is raised to ids with an empty list; the worker runs again at
    the same head — the recorded pass is NOT served (the stamp takes the
    record's line) and the fresh verdict answers: the suite fails on what
    the raised record does not list."""
    ns = _suite_project(tmp_path, "c15", old_at_base=False, new_at_head=True)
    rp.baseline_with(ns, "ingest", parts={"tests": {"mode": "exit"}})
    _exit_part(ns, "tests", 1)
    rp.set_cycle_baseline(ns, "ingest")
    first = _work(ns, "job00236work000")
    assert first["passed"] is True, first["failures"]
    _raise_tests_part_to_ids(ns)
    second = _work(ns, "job00236work001")  # the same head, the record changed
    assert second["passed"] is False, second["failures"]
    assert second["failures"] == [
        "the suite fails on what the baseline does not list: 1 new"]


def test_second_call_remeasures_when_the_closure_stops_parsing(tmp_path):
    """C1-1, the store-fault arm: a pass recorded while no record stands is
    not served after the record's closure stops parsing at the same head —
    the stamp answers 'unreadable' where the store cannot read the record
    (a token of its own beside 'none', the state the wave gate's judge
    answers loud), so the row is measured again."""
    ns = _suite_project(tmp_path, "c11b", old_at_base=False, new_at_head=False)
    rp.set_cycle_baseline(ns, "ingest")
    first = _work(ns, "job00236work002")
    assert first["passed"] is True, first["failures"]
    record_file = (ns.root / ".factory" / "cycles" / "_standing" / "units"
                   / "ingest.json")
    record_file.parent.mkdir(parents=True, exist_ok=True)
    record_file.write_text("{ not json", encoding="utf-8")
    second = _work(ns, "job00236work003")
    assert second["metrics"]["measured"] == ["baseline"], second["metrics"]
    assert second["passed"] is False, second["failures"]
    assert any(one.startswith("the baseline could not be applied: ")
               for one in second["failures"]), second["failures"]


def test_second_call_remeasures_when_the_summary_fails_its_shape(tmp_path):
    """C1-1, the corrupt arm: a pass recorded while no record stands is not
    served after a record stands whose summary fails its shape — the stamp
    answers 'corrupt' (its own token beside 'none'), so the row is measured
    again and the wave gate's judge answers loud."""
    ns = _suite_project(tmp_path, "c11c", old_at_base=False, new_at_head=False)
    rp.set_cycle_baseline(ns, "ingest")
    first = _work(ns, "job00236work004")
    assert first["passed"] is True, first["failures"]
    rp.baseline_with(ns, "ingest", parts={})
    from vsdd.state.cycles import closure_update

    closure_update(ns.root, "_standing", "ingest", "",
                   lambda record: record["baseline"].update(kind="page"))
    second = _work(ns, "job00236work005")
    assert second["metrics"]["measured"] == ["baseline"], second["metrics"]
    assert second["passed"] is False, second["failures"]
    assert any(one.startswith("the baseline could not be applied: ")
               for one in second["failures"]), second["failures"]


def test_signal_rule_reaches_mode_ids_only():
    """fix-release-gate-baseline-r2-C2-2: the restore's signal rule is the
    wave gate's helper, not a second lint rule — where the wave gate's judge
    has passed the row (its failures empty) and the part stands in mode
    exit, the judge's answer stands unchanged; the command's own exit line
    returns for a part in mode ids alone. The break row
    signal-rule-reaches-mode-exit widens the rule's condition to every
    measured mode and is measured red against the first arm of this case."""
    from collections import Counter
    from types import SimpleNamespace

    from vsdd.gates import baseline as bl
    from vsdd.gates import gate_release as gr
    from vsdd.gates import treejob

    check = treejob.load([("lint", gr._WAVE["lint"])])[0]
    assert check.name == "lint"
    outcome = treejob.Outcome(failures=(), metrics={"baseline": "applied"})
    exit_scope = SimpleNamespace(
        baseline_parts={"lint": bl.Part(name="lint", mode="exit", at="",
                                        exit=1, count=0, ids=Counter())})
    restored = gr._restore_exit_line(check, exit_scope,
                                     {"lint": SimpleNamespace(code=-15)},
                                     outcome)
    assert list(restored.failures) == [], restored.failures

    ids_scope = SimpleNamespace(
        baseline_parts={"lint": bl.Part(name="lint", mode="ids", at="",
                                        exit=0, count=0, ids=Counter())})
    restored = gr._restore_exit_line(check, ids_scope,
                                     {"lint": SimpleNamespace(code=-15)},
                                     outcome)
    assert list(restored.failures) == ["commands.lint failed (exit -15)"]


def _part_row(ns, part: str, items) -> None:
    """The report's repair (tests alone: the mode is held by the round's
    own world, the digest, the exit and the lint part by the three below).
    One part's list rewritten at one head: its pages, count and digest
    follow the items, so the summary stays consistent."""
    from vsdd.gates import baseline as bl
    from vsdd.state.cycles import closure_update

    items = sorted(bl.ident(one) for one in items)
    pages = bl._write_pages(ns.root, "ingest", part, items)
    closure_update(ns.root, "_standing", "ingest", "",
                   lambda r: r["baseline"]["parts"][part].update(
                       count=len(items), pages=pages,
                       digest=bl.digest_of(items)))


def _twice(ns, number: int, change) -> dict:
    """The worker's second answer at one head: a first call that passes,
    the change, the call again — never served, the row measured again."""
    first = _work(ns, f"job{number:05d}work000")
    assert first["passed"] is True, first["failures"]
    change()
    second = _work(ns, f"job{number:05d}work001")
    assert second["metrics"]["measured"] == ["baseline"], second["metrics"]
    return second


def test_the_line_carries_the_parts_digest(tmp_path):
    """S1's record lists the one inherited failure; the list is emptied at
    the same head, mode and exit as they were — the suite row fails."""
    ns = _suite_project(tmp_path, "d1")
    rp.baseline_with(ns, "ingest", parts={
        "tests": {"mode": "ids", "items": list(_failing(ns))}})
    rp.set_cycle_baseline(ns, "ingest")
    second = _twice(ns, 23610, lambda: _part_row(ns, "tests", []))
    assert second["failures"] == [
        "the suite fails on what the baseline does not list: 1 new"]


def test_the_line_carries_the_parts_exit(tmp_path):
    """S4's record excuses the suite at its own status, 1; the recorded
    status becomes 2 at the same head — the excuse is gone."""
    ns = _suite_project(tmp_path, "e1", old_at_base=False, new_at_head=True)
    rp.baseline_with(ns, "ingest", parts={"tests": {"mode": "exit"}})
    _exit_part(ns, "tests", 1)
    rp.set_cycle_baseline(ns, "ingest")
    second = _twice(ns, 23611, lambda: _exit_part(ns, "tests", 2))
    assert second["failures"] == [
        "the suite fails on what the baseline does not list: 1 new"]


def test_the_line_carries_the_lint_part(tmp_path):
    """L1's record lists the one inherited lint finding; the list is
    emptied at the same head — the lint row fails."""
    ns = _lint_project(tmp_path, "p1", ["OLD1"])
    rp.baseline_with(ns, "ingest", parts={
        "lint": {"mode": "ids", "items": [_identity(tmp_path, "OLD1")]}})
    rp.set_cycle_baseline(ns, "ingest")
    second = _twice(ns, 23612, lambda: _part_row(ns, "lint", []))
    assert second["failures"] == [
        "lint fails on what the baseline does not list: 1 new, False failed"]

