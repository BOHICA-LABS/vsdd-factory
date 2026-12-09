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

ORCH-1440 rides the round of co-final-product-249: the served pass stood for
three inputs of the check's verdict the line did not carry — the record's
scan part, its mutation part and the cycle's own red tests — and the name
and the member's read had no test. The worlds stand here, red first through
the worker: a part's change at one head re-measures where the base served.
"""

import json
import sys

from tests.unit import release_project as rp
from tests.unit.test_fix_release_gate_baseline import (
    _exit_part,
    _failing,
    _identity,
    _lint_project,
    _lint_world,
    _red_record,
    _suite_project,
    _term_script,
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


def test_signal_rule_reaches_mode_ids_only(tmp_path):
    """fix-release-gate-baseline-r2-C2-2, re-anchored: since the round of
    co-final-product-249 (W1, way (a)) the signal rule is the wave gate's
    lint judge's own, and the release gate asks the judge alone. Through the
    worker: a part in mode ids whose lane a signal other than the
    did-not-run sentinel ended keeps the command's own exit line, and a part
    in mode exit at the same signal is answered by the wave gate's judge
    alone — the judge's own refusal line, no exit line beside it. (The
    landed break row signal-rule-reaches-mode-exit went with its anchor:
    where the judge has passed the row and the part stands in mode exit, no
    world answers differently under the widened condition — at a signal the
    lint judge fails a mode-exit part itself, and the suite's excuse branch
    answers the same line.)"""
    term = _term_script(tmp_path, "sig")
    ns = _lint_world(tmp_path, "sig-ids", ["OLD1"],
                     f"exec {sys.executable} {term}", report=True)
    rp.baseline_with(ns, "ingest", parts={
        "lint": {"mode": "ids", "items": [_identity(tmp_path, "OLD1")]}})
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00236work020")
    assert out["passed"] is False
    assert out["failures"] == ["commands.lint failed (exit -15)"]

    other = _lint_world(tmp_path, "sig-exit", ["OLD1"],
                        f"exec {sys.executable} {term}", report=True)
    rp.baseline_with(other, "ingest", parts={"lint": {"mode": "exit"}})
    _exit_part(other, "lint", 1)
    rp.set_cycle_baseline(other, "ingest")
    answered = _work(other, "job00236work021")
    assert answered["passed"] is False
    assert answered["failures"] == [
        "lint fails and the baseline does not excuse it: "
        "lint was killed by signal 15 at this gate, and that is not excused; "
        "configure commands.lint_report, which compares findings by name"]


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
        "lint fails on what the baseline does not list: 1 new finding(s)"]


# -------------------------------------------------------------------------
# ORCH-1440: the served pass stands for three inputs of the check's verdict
# the line did not carry — the record's scan part, its mutation part and the
# cycle's own red tests — and the name and the member's read had no test.
# Each world: a first call that passes, the record's change at one head, a
# second call measured again, never served (red first: on the tree before
# the cure the second call is served).


def test_served_repeat_after_the_scan_part_changed(tmp_path):
    """t18 (the report's world): the scan command writes one severe result
    and exits 0; the record's scan part lists it — the row passes; the
    part's list is emptied at the same head; the second call is measured
    again (never served) and the fresh verdict fails the row on the severe
    result the raised record does not list."""
    from vsdd.gates import baseline as bl

    ns = _lint_project(tmp_path, "t18", [])
    sarif = json.dumps({"version": "2.1.0", "runs": [
        {"tool": {"driver": {"name": "semgrep"}},
         "results": [{"ruleId": "R1", "level": "error"}]}]})
    wave_project_set_keys(ns, scan="mkdir -p build && printf '%s' '" + sarif
                          + "' > build/scan.sarif",
                          scan_report="sarif:build/scan.sarif")
    probe = tmp_path / "probe-scan.sarif"
    probe.write_text(sarif, encoding="utf-8")
    ident = bl.read_sarif(probe, tmp_path)[0].identity
    rp.baseline_with(ns, "ingest", parts={"scan": {"mode": "ids", "items": [ident]}})
    rp.set_cycle_baseline(ns, "ingest")
    first = _work(ns, "job00236work022")
    assert first["passed"] is True, first["failures"]
    _part_row(ns, "scan", [])
    second = _work(ns, "job00236work023")
    assert second["metrics"]["measured"] == ["baseline"], second["metrics"]
    assert second["passed"] is False, second["failures"]
    assert "scan: semgrep reports R1 at critical or high" in second["failures"]


def test_served_repeat_after_the_mutation_part_changed(tmp_path):
    """The record's mutation part is read by
    checks/release_rows.py::_mutation_judge in the same way (read, not
    played): S4's project passes; the part's list changes at the same head;
    the second call is measured again, never served, and passes on the
    fresh measure — the part still excuses the failing module."""
    ns = _suite_project(tmp_path, "mu1", old_at_base=False, new_at_head=True)
    rp.baseline_with(ns, "ingest", parts={"tests": {"mode": "exit"}})
    _exit_part(ns, "tests", 1)
    rp.set_cycle_baseline(ns, "ingest")
    first = _work(ns, "job00236work024")
    assert first["passed"] is True, first["failures"]
    _part_row(ns, "mutation", ["core 1/2"])
    second = _work(ns, "job00236work025")
    assert second["metrics"]["measured"] == ["baseline"], second["metrics"]
    assert second["passed"] is True, second["failures"]


def test_served_repeat_after_own_red_record_written(tmp_path):
    """t12 (the report's world): S4's project passes; a red record of the
    delivered story that names the failing test is written at the same
    head; the second call is measured again (never served) and fails — the
    test is the cycle's own, whatever the baseline excuses."""
    ns = _suite_project(tmp_path, "ow1", old_at_base=False, new_at_head=True)
    rp.baseline_with(ns, "ingest", parts={"tests": {"mode": "exit"}})
    _exit_part(ns, "tests", 1)
    rp.set_cycle_baseline(ns, "ingest")
    first = _work(ns, "job00236work026")
    assert first["passed"] is True, first["failures"]
    _red_record(ns, [one for one in _failing(ns) if "new" in one])
    second = _work(ns, "job00236work027")
    assert second["metrics"]["measured"] == ["baseline"], second["metrics"]
    assert second["passed"] is False, second["failures"]
    assert second["failures"] == [
        "the suite fails on what the baseline does not list: 1 new"]


def test_served_repeat_after_the_records_name_changed(tmp_path):
    """The name line, tests alone (a record of another name with equal parts
    is judged alike — no verdict differs, the page's word 'its name' is
    pinned): a pass under `ingest` is not served after the cycle names
    `import`, an equal record, at the same head."""
    ns = _suite_project(tmp_path, "nm1", old_at_base=False, new_at_head=True)
    rp.baseline_with(ns, "ingest", parts={"tests": {"mode": "exit"}})
    _exit_part(ns, "tests", 1)
    rp.set_cycle_baseline(ns, "ingest")
    first = _work(ns, "job00236work028")
    assert first["passed"] is True, first["failures"]
    rp.baseline_with(ns, "import", parts={"tests": {"mode": "exit"}})
    from vsdd.state.cycles import closure_update

    closure_update(ns.root, "_standing", "import", "",
                   lambda r: r["baseline"]["parts"]["tests"].update(exit=1))
    rp.set_cycle_baseline(ns, "import")
    second = _work(ns, "job00236work029")
    assert second["metrics"]["measured"] == ["baseline"], second["metrics"]
    assert second["passed"] is True, second["failures"]


def test_member_served_repeat_after_the_members_record_changed(tmp_path):
    """h00 (the report's world), through the real command line at a hub
    member: a pass under the member's own record is not served after the
    member's record changes at the same head — the second call is measured
    again and fails on the raised record. The member's line
    (`_served_baseline`'s repo read) is the one the stamp takes."""
    from tests.unit.hub_project import SESSION, admitted_story, caller, make_hub, vsdd
    from vsdd.gates import baseline as BL
    from vsdd.state import hub as SH
    from vsdd.state import locks
    from vsdd.state.cycles import STANDING, closure_update, cycle_read, cycle_write

    hub = make_hub(tmp_path)
    key = caller(hub)
    sarif = json.dumps({"version": "2.1.0", "runs": [
        {"tool": {"driver": {"name": "lint"}},
         "results": [{"ruleId": "OLD1"}]}]})
    for key_, value in (
            ("commands.lint", "mkdir -p build && printf '%s' '" + sarif
             + "' > build/lint.sarif && exit 1"),
            ("commands.lint_report", "sarif:build/lint.sarif")):
        code, out, err = vsdd(hub, "config", "set", key_, value, tmp=tmp_path)
        assert code == 0, (out, err)
    member_head = _git_at(hub / "repos/api", "rev-parse", "HEAD")
    BL.create(hub, "ingest", head=member_head, release_tag="", repo="api")
    items = sorted([BL.ident(_identity(tmp_path, "OLD1"))])
    pages = BL._write_pages(hub, "ingest", "lint", items, repo="api")

    def hold_lint(record) -> None:
        row = record["baseline"]["parts"].setdefault("lint", {})
        row.update({"mode": "ids", "count": len(items), "pages": pages,
                    "digest": BL.digest_of(items), "sample": items[:5]})
        row.setdefault("at", "")
        row.setdefault("exit", 0)
        row.setdefault("reason", "")

    closure_update(hub, STANDING, "ingest", "api", hold_lint)
    admitted_story(hub, tmp_path, story="S-1.01", repo="api")
    record = cycle_read(hub, "c-1")
    record["baseline"] = "ingest"
    cycle_write(hub, record)
    closure_update(hub, "c-1", "story", "S-1.01",
                   lambda r: r.setdefault("delivery", {}).update(
                       merged_sha=member_head))
    code, out, err = vsdd(hub, "lock", "release", "--json", key=key,
                          tmp=tmp_path)
    assert code in (0, 1), (out, err)

    def gate_call():
        verify_run = locks.run_begin(
            hub, scope=SH.scopes(hub, SH.site(hub, "api"))[0], workflow="verify",
            subject="", session=SESSION, cycle="c-1", repository="api",
            stories=["S-1.01"],
        )["run"]["id"]
        return vsdd(hub, "gate", "release", "--run", verify_run,
                    "--repo", "api", "--only", "baseline", "--wait", "180",
                    "--json", key=key, tmp=tmp_path)

    code, out, err = gate_call()
    assert code == 0, (out, err)
    answer = json.loads(out)
    assert answer.get("passed") is True, answer.get("failures")
    # the member's own record changes at the same head: its lint part's
    # list is emptied, pages, count and digest following
    closure_update(hub, STANDING, "ingest", "api",
                   lambda r: r["baseline"]["parts"]["lint"].update(
                       mode="ids", count=0, pages=0,
                       digest=BL.digest_of([]), sample=[]))
    code, out, err = gate_call()
    assert code == 1, (out, err)
    answer = json.loads(out)
    assert answer.get("passed") is False, answer.get("failures")
    assert answer.get("failures") == [
        "lint fails on what the baseline does not list: 1 new finding(s)"]


def _git_at(root, *args):
    import subprocess

    done = subprocess.run(["git", *args], cwd=root, capture_output=True,
                          text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def wave_project_set_keys(ns, **keys):
    from tests.unit import wave_project

    wave_project.set_keys(ns.root, "commands", **keys)

