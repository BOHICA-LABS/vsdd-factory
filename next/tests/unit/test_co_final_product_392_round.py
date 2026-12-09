"""The close-out's round co-final-product-392: the wave gate's lint row.

Two entries, one product round in ``gate_wave._lint_baseline``:

- co-final-product-314-C1-4 (the wave half): a failed wave record's lint
  row names the findings that are new against the baseline, the green
  rows' wording and byte bound (ORCH-1620's ``gatelib._bounded_row_items``),
  riding through ``treejob._judge_all``'s ``**dict(answer.metrics)``.
- ORCH-1918 (the words): the lint row's failure line never prints a truth
  value. Two sentences in the place of one: the count sentence ``lint
  fails on what the baseline does not list: <count> new finding(s)`` and,
  where the run is not excused, ``lint fails and the baseline does not
  excuse it: <the verdict's own note, or the command's exit line where the
  verdict carries none>``; both stand where both hold, the count first.

Every worker world here is ``test_gate_wave_job``'s (``delivered`` and
``_work``) with the baseline's stand-in carrying a real
``FindingVerdict``, so the product's own ``_lint_baseline`` runs whole.
Measured on the base 7d96772bb on 2026-12-09: the failed lint row carried
no ``new`` key, and the joint line read ``lint fails on what the baseline
does not list: 1 new, False failed``. A passing record gains nothing (its
row cannot hold ``new``: a verdict with new findings fails the row).
"""

import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.unit import wave_project
from tests.unit.test_gate_wave_job import FAILING_TEST, _work, delivered
from vsdd.gates.baseline import Finding, FindingVerdict
from vsdd.gates.treejob import Ran


def _name_baseline(ns):
    """The cycle names its baseline, so the wave gate applies it (P3)."""
    from vsdd.state.cycles import cycle_read, cycle_write

    record = cycle_read(ns.root, ns.cycle)
    record["baseline"] = "led"
    cycle_write(ns.root, record)


def _inherited(part, first, second=None, *, reference=None, own=frozenset()):
    """Every failed case inherited: the suite row passes."""
    return wave_project.Verdict(new=[], flaky=[], inherited=list(first))


def _stub_baseline(monkeypatch, *, failed, findings, note="", judge_tests=None):
    """The baseline stand-in at the real judge's contract: ``new`` carries
    identity strings, and the stand-in's SARIF reader answers the findings,
    so the row's spoken line is built the production way — by identity."""
    module = wave_project.baseline_stub(
        monkeypatch, judge_tests=judge_tests or _inherited,
        judge_findings=lambda part, *, exit_code, now=None: FindingVerdict(
            failed=failed, new=[one.identity for one in findings], note=note))
    module.ReportError = type("ReportError", (Exception,), {})
    module.read_sarif = lambda path, tree: list(findings)
    module.sarif_relative = lambda config, key: "build/lint.sarif"
    return module


def _suite_flaky(flaky):
    """The suite judge's stand-in: every failed case inherited, ``flaky``
    the given ids — the record's flaky list rides beside the rows."""
    def judge(part, first, second=None, *, reference=None, own=frozenset()):
        return wave_project.Verdict(new=[], flaky=list(flaky), inherited=list(first))
    return judge


def _flaky_ids(count, width=118):
    """Ids of about 165 characters, as the confirmation's world held them."""
    return [
        "tests/unit/test_flaky_under_load.py::"
        f"test_case_number_{one:02d}_" + "x" * width
        for one in range(count)
    ]


def _findings(failed, new, note=""):
    return lambda part, *, exit_code, now=None: FindingVerdict(
        failed=failed, new=list(new), note=note)


def test_failed_wave_record_lint_row_names_the_new_finding(tmp_path, monkeypatch):
    """co-final-product-314-C1-4, red first: with a named baseline and one
    new lint finding the failed wave record's lint row carries ``new`` —
    the spoken finding, the green rows' wording."""
    ns = delivered(tmp_path, failing=FAILING_TEST)
    _name_baseline(ns)
    one = Finding(tool="linty", rule="R9", path="src/mod.py", line=4, identity="i-9")
    _stub_baseline(monkeypatch, failed=False, findings=[one])
    output, _ctx = _work(ns)
    assert output["passed"] is False, output["failures"]
    assert output["failures"] == [
        "lint fails on what the baseline does not list: 1 new finding(s)"]
    record = json.loads(Path(output["evidence"]).read_text())
    row = record["checks"]["lint"]
    assert row["passed"] is False
    assert row["new"] == ["linty R9 src/mod.py:4"]
    assert record["checks"]["lint"]["baseline"] == "applied"


def test_the_wave_row_new_list_is_bounded(tmp_path, monkeypatch):
    """Many and long findings: the row's list keeps the green rows' bound —
    nineteen named entries of at most 200 UTF-8 bytes and one count line —
    and the record is kept whole, its verdict as the base keeps it."""
    ns = delivered(tmp_path, failing=FAILING_TEST)
    _name_baseline(ns)
    many = [
        Finding(tool="linty", rule=f"RULE{i:02d}",
                path="src/" + "deep/" * 40 + f"mod{i:02d}.py", line=i + 1,
                identity=f"i{i:02d}")
        for i in range(30)
    ]
    _stub_baseline(monkeypatch, failed=False, findings=many)
    output, _ctx = _work(ns)
    assert output["passed"] is False, output["failures"]
    evidence = Path(output["evidence"])
    assert evidence.is_file()  # the record is kept
    record = json.loads(evidence.read_text())
    assert record["passed"] is False
    row = record["checks"]["lint"]
    assert row["passed"] is False
    new = row["new"]
    assert len(new) <= 20
    assert all(len(one.encode("utf-8")) <= 200 for one in new)
    assert new[-1] == "and 11 more"
    assert new[-2].startswith("linty RULE18 src/")


def test_both_sentences_when_new_and_failed(tmp_path, monkeypatch):
    """Where both hold, both stand, the count first (ORCH-1918's ruling)."""
    ns = delivered(tmp_path, failing=FAILING_TEST)
    _name_baseline(ns)
    one = Finding(tool="linty", rule="R1", path="src/a.py", line=1, identity="i-1")
    _stub_baseline(monkeypatch, failed=True, findings=[one], note="the stub's own note")
    output, _ctx = _work(ns)
    assert output["passed"] is False, output["failures"]
    assert output["failures"] == [
        "lint fails on what the baseline does not list: 1 new finding(s)",
        "lint fails and the baseline does not excuse it: the stub's own note",
    ]


def test_the_excuse_sentence_carries_the_verdicts_note(tmp_path, monkeypatch):
    """ORCH-1918: where the run is not excused the line says it in words —
    the verdict's own note, never a truth value."""
    ns = delivered(tmp_path, failing=FAILING_TEST)
    _name_baseline(ns)
    wave_project.baseline_stub(
        monkeypatch, judge_tests=_inherited,
        judge_findings=_findings(True, [], note="no readable lint report now"))

    output, _ctx = _work(ns)
    assert output["passed"] is False, output["failures"]
    assert output["failures"] == [
        "lint fails and the baseline does not excuse it: "
        "no readable lint report now"]


def test_the_exit_line_stands_where_the_verdict_carries_none(tmp_path, monkeypatch):
    """ORCH-1918 (R4): with the verdict's note empty the command's exit line
    is owed — the words a person can act on."""
    ns = delivered(tmp_path, failing=FAILING_TEST)
    _name_baseline(ns)
    wave_project.set_keys(ns.root, "commands", lint="false")  # the command exits 1
    wave_project.baseline_stub(
        monkeypatch, judge_tests=_inherited, judge_findings=_findings(True, []))
    output, _ctx = _work(ns)
    assert output["passed"] is False, output["failures"]
    assert output["failures"] == [
        "lint fails and the baseline does not excuse it: "
        "commands.lint failed (exit 1)"]


def test_the_did_not_run_words_of_the_exit_line(monkeypatch):
    """ORCH-1918 (R4): where the lint did not run (the -1 sentinel) the
    sentence says so in words, never ``exit -1``. Narrow: the judge's own
    answer, the stand-in's record loaded, no worker round."""
    wave_project.baseline_stub(
        monkeypatch, judge_tests=_inherited, judge_findings=_findings(True, []))
    from vsdd.gates import gate_wave

    scope = SimpleNamespace(root="/x", cycle="c", repo="", config=None, tree=None)
    metrics: dict = {}
    state, failures, part, now = gate_wave._lint_baseline(
        scope, {"lint": Ran(-1, 0.0, "", "")}, metrics)
    assert state == "applied"
    assert failures == [
        "lint fails and the baseline does not excuse it: commands.lint did not run"]


def test_a_passing_wave_record_gains_no_new(tmp_path, monkeypatch):
    """The bound: a passing record keeps its shape — its lint row gains no
    ``new`` key (a verdict with new findings fails the row)."""
    ns = delivered(tmp_path)  # no failing test: the record passes
    _name_baseline(ns)
    wave_project.baseline_stub(monkeypatch, judge_tests=_inherited)
    output, _ctx = _work(ns)
    assert output["passed"] is True, output["failures"]
    record = json.loads(Path(output["evidence"]).read_text())
    assert record["passed"] is True
    assert "new" not in record["checks"]["lint"]


def test_a_record_near_the_cap_is_kept(tmp_path, monkeypatch):
    """co-final-product-314-C1-4's ruled bound (T1): a failed wave gate
    whose record stands near the store's cap keeps the record the way the
    base keeps it — named entries leave the longest ``new`` list first (the
    count line rewritten), then every row's ``new`` list, and nothing else
    of the record moves. Twenty flaky ids of about 165 characters ride
    beside thirty findings with long paths (the confirmed world)."""
    ns = delivered(tmp_path, failing=FAILING_TEST)
    _name_baseline(ns)
    many = [
        Finding(tool="linty", rule=f"RULE{i:02d}",
                path="src/" + "deep/" * 40 + f"mod{i:02d}.py", line=i + 1,
                identity=f"i{i:02d}")
        for i in range(30)
    ]
    _stub_baseline(monkeypatch, failed=False, findings=many,
                   judge_tests=_suite_flaky(_flaky_ids(20)))
    output, _ctx = _work(ns)
    assert output["ok"] is True  # the gate answers as its base answers
    assert output["passed"] is False, output["failures"]
    assert output["failures"] == [
        "lint fails on what the baseline does not list: 30 new finding(s)"]
    evidence = Path(output["evidence"])
    assert evidence.is_file()  # the record is kept, not refused
    assert evidence.stat().st_size <= 8000  # the store's own cap
    record = json.loads(evidence.read_text())
    assert record["passed"] is False
    assert len(record["flaky"]) == 20  # nothing else of the record moves
    new = record["checks"]["lint"]["new"]
    assert new[-1].startswith("and ") and new[-1].endswith(" more")


def test_over_cap_without_new_answers_as_the_base(tmp_path, monkeypatch):
    """A world over the cap even without a ``new`` list: nothing of the
    record is left to shed, and the gate answers the base's words."""
    ns = delivered(tmp_path, failing=FAILING_TEST)
    _name_baseline(ns)
    wave_project.baseline_stub(
        monkeypatch, judge_tests=_suite_flaky(_flaky_ids(60, width=200)),
        judge_findings=_findings(False, []))
    output, _ctx = _work(ns)
    assert output["ok"] is False
    assert output["failures"] == ["the evidence record was refused: over_cap"]
    assert not output.get("evidence")  # no record is kept


def test_the_did_not_run_row_names_no_new(monkeypatch):
    """co-final-product-392-C1-1: a lint row whose failures say the lint did
    not run names no finding — the report an earlier round left in the tree
    is not this run's, so the row's metrics carry no ``new``."""
    one = Finding(tool="linty", rule="R9", path="src/mod.py", line=4, identity="i-9")
    _stub_baseline(monkeypatch, failed=False, findings=[one])
    from vsdd.gates import gate_wave

    scope = SimpleNamespace(root="/x", cycle="c", repo="", config=None,
                            tree="/x", baseline_name="led")
    outcome = gate_wave._lint_judge(scope, {"lint": Ran(-1, 0.0, "", "")})
    assert outcome.failures == ["lint did not run"]
    assert "new" not in outcome.metrics
    assert outcome.metrics["baseline"] == "applied"


# ------------------------------------------------------------------
# The bound's rider of this pass (co-final-product-392-C2-2): the stored
# record's own lint sentences give way last. The sweep plays the window one
# byte at a time; the break rows wave-short-forms-never-taken and
# wave-short-forms-before-the-lists are red by its own assertion.
# ------------------------------------------------------------------

_SIGNAL_NOTE_392 = ("lint was killed by signal 9 at this gate, and that is "
                    "not excused; configure commands.lint_report, which "
                    "compares findings by name")
_BASE_ONE_LINE = "lint fails on what the baseline does not list: {n} new, {failed} failed"
_EXCUSE_HEAD = "lint fails and the baseline does not excuse it"
_COUNT_HEAD = "lint fails on what the baseline does not list: "
_LINT_HEADS = (_EXCUSE_HEAD + ": ", _COUNT_HEAD)


def _sweep_ids(vary, count=20):
    """Twenty flaky ids: nineteen held at a fixed width and the last — under
    its own index, so no two ids of one walk ever collide — grown one byte
    a step, so the record grows one byte a step and every window of the
    duty holds cells — the short note's ten bytes included."""
    ids = _flaky_ids(count - 1, 100)
    ids.append(f"tests/unit/test_flaky_under_load.py::test_case_number_{count - 1:02d}_"
               + "x" * vary)
    return ids


def _thirty_findings():
    return [
        Finding(tool="linty", rule=f"RULE{i:02d}",
                path="src/" + "deep/" * 40 + f"mod{i:02d}.py", line=i + 1,
                identity=f"i{i:02d}")
        for i in range(30)
    ]


def _sweep_kinds():
    """The four kinds of failed lint row the sweep plays: not excused with a
    long note; not excused with a short note; new findings alone; both."""
    one = Finding(tool="linty", rule="R9", path="src/mod.py", line=4, identity="i-9")
    count = "lint fails on what the baseline does not list: 1 new finding(s)"
    count_thirty = "lint fails on what the baseline does not list: 30 new finding(s)"
    return {
        "long-note": dict(
            failed=True, findings=[], note=_SIGNAL_NOTE_392,
            whole=[f"{_EXCUSE_HEAD}: {_SIGNAL_NOTE_392}"]),
        "short-note": dict(
            failed=True, findings=[], note="no readable lint report now",
            whole=[f"{_EXCUSE_HEAD}: no readable lint report now"]),
        "new-alone": dict(failed=False, findings=[one], note="",
                          whole=[count]),
        "both": dict(failed=True, findings=_thirty_findings(),
                     note="the stub's own note",
                     whole=[count_thirty, f"{_EXCUSE_HEAD}: the stub's own note"]),
    }


def _stamp_spy(mp):
    """The store's stamp seam, watched: the first wave record the store is
    handed — the record before anything is shed — is kept, so the duty is
    weighed on the record this very cell wrote. Answers the list that
    holds it."""
    from vsdd.state import gate_evidence

    seen = []
    real = gate_evidence.write_record

    def spy(path, obj, **kwargs):
        if not seen and obj.get("gate") == "wave":
            seen.append(json.loads(json.dumps(obj)))
        return real(path, obj, **kwargs)

    mp.setattr(gate_evidence, "write_record", spy)
    return seen


def _since_form(record):
    """The record as ``since`` writes it once the bound's list steps are
    done: every row's ``new`` gone and the whole sentences kept."""
    form = json.loads(json.dumps(record))
    for row in form["checks"].values():
        row.pop("new", None)
    return form


def _base_form(record, *, failed, n):
    """The record as the base writes it: every row's ``new`` gone — the
    base writes none — and the base's one line where the lint sentences
    stand."""
    form = _since_form(record)
    lines, spoken = [], False
    for one in record["failed"]:
        if any(one.startswith(head) for head in _LINT_HEADS):
            if not spoken:  # the base's one line stands where the sentences stand
                lines.append(_BASE_ONE_LINE.format(n=n, failed=failed))
                spoken = True
        else:
            lines.append(one)
    form["failed"] = lines
    return form


def _sweep_model(tmp_path, *, failed, findings, note, whole):
    """The sweep's measure for one kind of failed lint row: one probe
    project at a narrow width, and the two forms' bytes — the since form
    (every ``new`` gone, the whole sentences kept) and the base form (the
    base's one line in the place of the sentences) — both computed by the
    store's own encoder from the record the store itself was handed, never
    by a typed figure. Answers (the probe's width, the since form's bytes,
    the base form's bytes)."""
    from vsdd.state.store import _encoded

    ns = delivered(tmp_path, failing=FAILING_TEST)
    _name_baseline(ns)
    vary_probe = 100
    mp = pytest.MonkeyPatch()
    seen = _stamp_spy(mp)
    _stub_baseline(mp, failed=failed, findings=findings, note=note,
                   judge_tests=_suite_flaky(_sweep_ids(vary_probe)))
    try:
        output, _ctx = _work(ns, run="probe")
    finally:
        mp.undo()
    assert output["ok"] is True and output["passed"] is False, output["failures"]
    evidence = Path(output["evidence"])
    record = json.loads(evidence.read_text())
    assert seen[0]["failed"] == whole  # the probe's own record, unshed
    assert len(_encoded(record, compact=True)) == evidence.stat().st_size
    since_bytes = len(_encoded(_since_form(seen[0]), compact=True))
    base_bytes = len(_encoded(
        _base_form(seen[0], failed=failed, n=len(findings)), compact=True))
    return vary_probe, since_bytes, base_bytes


_ROW_KEYS = {
    "suite": {"passed", "seconds", "exit", "baseline", "baseline_note",
              "failed", "inherited", "tests"},
    "lint": {"passed", "seconds", "exit", "baseline", "baseline_note"},
    "build": {"passed", "seconds", "exit"},
}


def _assert_kept_as_ruled(output, record, *, ids_vary, whole):
    """The kept record's duties: the gate's answer as the base's — ``ok``
    and ``passed``, and the whole sentences in the answer at the call, the
    output's ``failures`` and ``error`` (bound (b)); the record's sha,
    passed and flaky as the base form's; every row's keys but ``new``
    whole; and a short form in ``failed`` only where no row's ``new``
    stands — the sentences give way last."""
    assert output["ok"] is True and output["passed"] is False, output["failures"]
    assert output["failures"] == whole, output["failures"]
    assert output["error"] == whole[0], output["error"]
    assert record["sha"] == output["sha"]
    assert record["passed"] is False
    assert record["flaky"] == sorted(ids_vary)
    assert set(record["checks"]) == {"suite", "lint", "build"}
    for name, row in record["checks"].items():
        assert set(row) - {"new"} == _ROW_KEYS[name], (name, sorted(row))
    assert record["checks"]["lint"]["baseline"] == "applied"
    for line in record["failed"]:
        # a whole sentence, or the excuse sentence's short form
        assert line.startswith(_LINT_HEADS) or line == _EXCUSE_HEAD, line
    if record["failed"] != whole:  # a short form stands: the lists are gone
        assert all("new" not in row for row in record["checks"].values())


@pytest.mark.parametrize("kind", ["long-note", "short-note", "new-alone", "both"])
def test_the_bound_sweep_keeps_a_record_wherever_the_base_line_fits(kind, tmp_path):
    """The sweep of the bound's rider (co-final-product-392-C2-2): for the
    four kinds of failed lint row, the flaky ids beside the record grown one
    byte at a time from sixty bytes under the first refusal on ``since`` —
    the record with every ``new`` gone and the whole sentences kept — to
    twenty over the base's own edge. The duty is weighed per cell, by the
    store's own encoder on the record the store itself was handed, never by
    a typed figure: the mark keeps a record wherever the record with the
    base's one line (``lint fails on what the baseline does not list: <n>
    new, <True|False> failed``, and no ``new`` in any row) fits the store's
    own measure, and the walk holds at least one cell where the whole
    record is refused and the base form fits. Where the base form does not
    fit and the gate keeps no record, the refusal is answered in the base's
    words. Every cell plays in a project of its own (the closure gathers a
    stage a run, so one project serves one cell)."""
    spec = _sweep_kinds()[kind]
    vary_probe, since_bytes, base_bytes = _sweep_model(
        tmp_path, failed=spec["failed"], findings=spec["findings"],
        note=spec["note"], whole=spec["whole"])
    from vsdd.state.gate_evidence import EVIDENCE_CAP
    from vsdd.state.store import _encoded

    first_refusal = vary_probe + (EVIDENCE_CAP + 1 - since_bytes)
    base_last = vary_probe + (EVIDENCE_CAP - base_bytes)
    duty_cells = 0
    for vary in range(first_refusal - 60, base_last + 21):
        cell = delivered(tmp_path / f"cell{vary:05d}", failing=FAILING_TEST)
        _name_baseline(cell)
        mp = pytest.MonkeyPatch()
        seen = _stamp_spy(mp)
        _stub_baseline(mp, failed=spec["failed"], findings=spec["findings"],
                       note=spec["note"], judge_tests=_suite_flaky(_sweep_ids(vary)))
        try:
            output, _ctx = _work(cell, run="sw")
        finally:
            mp.undo()
        kept = bool(output.get("evidence")) and Path(output["evidence"]).is_file()
        record = json.loads(Path(output["evidence"]).read_text()) if kept else None
        base_record = _base_form(seen[0], failed=spec["failed"],
                                 n=len(spec["findings"]))
        base_fits = len(_encoded(base_record, compact=True)) <= EVIDENCE_CAP
        whole_refused = len(_encoded(seen[0], compact=True)) > EVIDENCE_CAP
        if base_fits:
            duty_cells += whole_refused
            assert kept, (vary, output["failures"])  # the duty of the window
            _assert_kept_as_ruled(output, record, ids_vary=_sweep_ids(vary),
                                  whole=spec["whole"])
        elif kept:
            _assert_kept_as_ruled(output, record, ids_vary=_sweep_ids(vary),
                                  whole=spec["whole"])
        else:
            assert output["ok"] is False, output["failures"]
            assert output["failures"] == [
                "the evidence record was refused: over_cap"]
    assert duty_cells, (kind, first_refusal, base_last)  # the window is walked


@pytest.mark.parametrize("kind", ["long-note", "both"])
def test_the_round_stage_keeps_the_whole_sentences(kind, tmp_path):
    """The rider of co-final-product-392-r2-C1-1: the bound's shedding moves
    the stored record's ``failed`` list alone. In a window cell whose kept
    record holds a short form, the cycle closure's round entry
    ``stages.gate-r<n>.failed`` still carries the whole sentences — the
    same whole sentences the gate answers at the call."""
    spec = _sweep_kinds()[kind]
    vary_probe, since_bytes, base_bytes = _sweep_model(
        tmp_path, failed=spec["failed"], findings=spec["findings"],
        note=spec["note"], whole=spec["whole"])
    from vsdd.state.cycles import closure_read
    from vsdd.state.gate_evidence import EVIDENCE_CAP

    first_refusal = vary_probe + (EVIDENCE_CAP + 1 - since_bytes)
    base_last = vary_probe + (EVIDENCE_CAP - base_bytes)
    assert first_refusal < base_last, (kind, first_refusal, base_last)
    middle = (first_refusal + base_last) // 2
    cell = delivered(tmp_path / f"cell{middle:05d}", failing=FAILING_TEST)
    _name_baseline(cell)
    mp = pytest.MonkeyPatch()
    _stub_baseline(mp, failed=spec["failed"], findings=spec["findings"],
                   note=spec["note"], judge_tests=_suite_flaky(_sweep_ids(middle)))
    try:
        output, _ctx = _work(cell, run="mid")
    finally:
        mp.undo()
    assert output["ok"] is True and output["passed"] is False, output["failures"]
    record = json.loads(Path(output["evidence"]).read_text())
    assert record["failed"] != spec["whole"]  # a short form stands in the record
    assert all("new" not in row for row in record["checks"].values())
    closure = closure_read(cell.root, cell.cycle, "wave", cell.wave)
    stages = closure["stages"]
    newest = sorted((one for one in stages if one.startswith("gate-r")),
                    key=lambda one: int(one[len("gate-r"):]))[-1]
    assert stages[newest]["failed"] == spec["whole"], stages[newest]["failed"]
    assert stages[newest]["failed"] == output["failures"]


def _walk_to_lists_step(tmp_path):
    """The world in which the named entries' leaving is not enough and the
    lists' leaving is: the walk measures the record's weights at a probe
    width and lands the width at which only the lists' leaving keeps the
    record. Answers (output, record)."""
    from vsdd.state.gate_evidence import EVIDENCE_CAP
    from vsdd.state.store import _encoded

    spec = _sweep_kinds()["both"]

    def ids(w):
        return ([f"tests/unit/test_flaky_under_load.py::test_fixed_{one:02d}_"
                 + "x" * 250 for one in range(5)]
                + [f"tests/unit/test_flaky_under_load.py::test_walk_{one:02d}_"
                   + "y" * w for one in range(10)])

    def run(w, name):
        mp = pytest.MonkeyPatch()
        _stub_baseline(mp, failed=True, findings=_thirty_findings(),
                       note="the stub's own note", judge_tests=_suite_flaky(ids(w)))
        try:
            return _work(ns, run=name)
        finally:
            mp.undo()

    def fresh(name, w):
        shutil.rmtree(Path(ns.root) / ".factory" / "local" / "evidence")
        output, _ctx = run(w, name)
        kept = bool(output.get("evidence")) and Path(output["evidence"]).is_file()
        assert kept, (name, w, output["failures"])
        return output, json.loads(Path(output["evidence"]).read_text())

    ns = delivered(tmp_path, failing=FAILING_TEST)
    _name_baseline(ns)
    output, record = fresh("walkprobe", 100)
    assert record["checks"]["lint"]["new"][-1].startswith("and ")  # the list stands whole
    probe_size = Path(output["evidence"]).stat().st_size
    pruned = json.loads(json.dumps(record))
    for row in pruned["checks"].values():
        row.pop("new", None)
    list_bytes = probe_size - len(_encoded(pruned, compact=True))
    # the first width whose record the lists' leaving keeps: the record's
    # whole weight grows ten bytes a step (ten varying ids)
    start = 100 - -(EVIDENCE_CAP + list_bytes - probe_size) // 10
    for w in range(start - 1, start + 3):
        output, record = fresh(f"walk{w}", w)
        if "new" in record["checks"]["lint"]:
            assert record["failed"] == spec["whole"]
            continue  # the named entries' leaving still kept it
        assert record["failed"] == spec["whole"], record["failed"]
        return output, record
    raise AssertionError("no width of the walk kept the record by the lists alone")


def test_the_shed_order_lists_before_the_sentences():
    """The bound's order, stepped directly: while the store refuses the
    record, a call sheds the named entries, then the lists, and the
    sentences stand whole; the short forms come only when no list is left.
    The break wave-short-forms-before-the-lists reads red here."""
    from vsdd.gates import gate_wave

    checks = {"lint": {"passed": False, "seconds": 0.0, "exit": 1,
                       "new": ["linty R1 src/a.py:1", "linty R2 src/b.py:2"]},
              "suite": {"passed": True, "seconds": 0.0, "exit": 0}}
    whole = ["lint fails on what the baseline does not list: 2 new finding(s)",
             "lint fails and the baseline does not excuse it: the note"]
    failed = list(whole)
    lists_gone_first = None
    while gate_wave._shed_new_lists(checks, failed):
        if lists_gone_first is None and "new" not in checks["lint"]:
            lists_gone_first = list(failed)  # the lists leave, the sentences stand
    assert lists_gone_first is not None, (checks, failed)
    assert lists_gone_first == whole
    assert failed == ["lint fails on what the baseline does not list: 2 new finding(s)"]


def test_the_lists_leave_before_the_sentences(tmp_path):
    """The open part of co-final-product-314-C1-4, 'then the list': a world
    in which the named entries' leaving is not enough and the lists' leaving
    is — the record is kept with no ``new`` in any row and every other key
    whole, the sentences still whole (the lists give way before the
    sentences do)."""
    output, record = _walk_to_lists_step(tmp_path)
    assert output["ok"] is True, output["failures"]
    assert output["passed"] is False, output["failures"]
    assert set(record["checks"]) == {"suite", "lint", "build"}
    for name, row in record["checks"].items():
        assert "new" not in row, (name, sorted(row))


def test_the_checks_map_stands_key_for_key(tmp_path):
    """The open part of co-final-product-314-C1-4, 'nothing else of the
    record moves': in a record that gave way the checks map stands whole,
    asserted key for key — every row keeps its ``passed``, ``seconds`` and
    ``exit``, and the lint row its ``baseline`` and ``baseline_note``."""
    output, record = _walk_to_lists_step(tmp_path)
    assert set(record["checks"]) == {"suite", "lint", "build"}
    for name, row in record["checks"].items():
        assert set(row) == _ROW_KEYS[name], (name, sorted(row))
    assert record["checks"]["lint"]["passed"] is False
    assert record["checks"]["lint"]["baseline"] == "applied"
    assert record["checks"]["suite"]["passed"] is True
    assert record["checks"]["build"]["passed"] is True


def test_over_cap_without_new_refuses_in_the_bases_words(tmp_path, monkeypatch):
    """A world over the cap without a ``new`` list whose record would fit
    without its checks map is refused in the base's words: the checks map is
    not the wave gate's to shed. The width is measured, not typed: the probe
    weighs the record and its map, and the width lands the record about
    forty bytes over the store's cap."""
    from vsdd.state.gate_evidence import EVIDENCE_CAP
    from vsdd.state.store import _encoded

    def ids(w):
        return [f"tests/unit/test_flaky_under_load.py::test_case_number_{one:02d}_"
                + "x" * w for one in range(24)]

    ns = delivered(tmp_path, failing=FAILING_TEST)
    _name_baseline(ns)
    wave_project.baseline_stub(
        monkeypatch, judge_tests=_suite_flaky(ids(200)),
        judge_findings=_findings(False, [], note="m" * 300))
    output, _ctx = _work(ns, run="fatprobe")
    evidence = Path(output["evidence"])
    probe_size = evidence.stat().st_size  # kept: under the cap
    record = json.loads(evidence.read_text())
    assert record["passed"] is True
    trimmed = json.loads(json.dumps(record))
    del trimmed["checks"]
    map_bytes = probe_size - len(_encoded(trimmed, compact=True))
    assert map_bytes > 200  # the map stands heavy enough to weigh
    w = 200 - -(EVIDENCE_CAP + 40 - probe_size) // 24
    assert probe_size + 24 * (w - 200) - map_bytes <= EVIDENCE_CAP
    shutil.rmtree(Path(ns.root) / ".factory" / "local" / "evidence")
    wave_project.baseline_stub(
        monkeypatch, judge_tests=_suite_flaky(ids(w)),
        judge_findings=_findings(False, [], note="m" * 300))
    output, _ctx = _work(ns, run="fat")
    assert output["ok"] is False
    assert output["failures"] == ["the evidence record was refused: over_cap"]
    assert not output.get("evidence")  # no record is kept
