"""ORCH-605, ruled WAY (A): where the registry serves nothing of the
baseline the cycle names (``no_record``), the wave gate's suite row is
judged strict without the baseline — the exit and the failing cases decide,
word for word as with no baseline named — its metrics carry ``baseline``
'not applied' and ``baseline_error`` with the registry's sentence, and the
row adds no failure line of its own, as the lint row and the green gate
answer. A record that is served and cannot be applied (``corrupt``,
``unsafe_id``) and a reference that cannot be measured stay loud.

Every case runs the wave gate's real worker on the landed sample
(``tests/unit/wave_project.py``), the way tests/unit/test_gate_wave_cli.py
and tests/cross/test_baseline__gate_wave.py do. Measured on the base
2026-12-07 (commit a6f6267d): a green wave on a ``no_record`` baseline
failed solely by ``the baseline could not be applied``."""

import subprocess
import sys
import time
import types

from tests.unit import gate_project, wave_project
from tests.unit.gate_project import STORY
from vsdd.config import load
from vsdd.gates import gate_wave
from vsdd.state.cycles import STANDING, closure_path, cycle_read, cycle_write

KEYS = dict(test=f"{sys.executable} tools/junit_runner.py",
            test_report="junit:build/junit.xml")

SENTENCE_INGEST = "the cycle names ingest, and no record is there"
SENTENCE_RELEASE = "the cycle names release, and no record is there"

FAILING_TEST = '''import unittest


class TestBroken(unittest.TestCase):
    def test_breaks(self):
        self.fail("no")
'''


def _head(root) -> str:
    return subprocess.run(["git", "rev-parse", "develop"], cwd=root,
                          capture_output=True, text=True).stdout.strip()


def _base(ns) -> str:
    from vsdd.state.cycles import closure_read

    closure = closure_read(ns.root, ns.cycle, "story", STORY) or {}
    return (closure.get("delivery") or {}).get("base", "") or _head(ns.root)


def _work(ns, key="wave0000norecord0"):
    """One measure through the wave gate's real worker, the schedule stood
    in (test_gate_wave_cli._work's shape)."""
    from vsdd.gates.jobs import JobContext

    log = ns.root / ".factory" / "local" / "jobs" / f"{key}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.touch()
    ctx = JobContext(
        root=ns.root, key=key,
        args={"wave": ns.wave, "cycle": ns.cycle, "run": ns.run,
              "head": _head(ns.root), "base": _base(ns), "branch": "develop",
              "moved": []},
        config=load(ns.root / ".factory" / "factory.toml"),
        log=log, deadline=time.monotonic() + 3600.0, guard={"pgid": None},
        limit_seconds=3600,
    )
    schedule = types.SimpleNamespace(
        wave_scenarios=lambda *a, **k: [],
        move_stories=lambda *a, **k: "W-02",
    )
    saved = sys.modules.get("vsdd.gates.schedule")
    sys.modules["vsdd.gates.schedule"] = schedule
    try:
        return gate_wave.work(ctx)
    finally:
        if saved is not None:
            sys.modules["vsdd.gates.schedule"] = saved
        else:
            sys.modules.pop("vsdd.gates.schedule", None)


def _name_baseline(ns, name, kind=None):
    record = cycle_read(ns.root, ns.cycle)
    record["baseline"] = name
    if kind:
        record["kind"] = kind
    cycle_write(ns.root, record)


def _green_world(tmp_path, name, baseline=None, kind=None, lint=None):
    ns = wave_project.make(tmp_path / name, [STORY], name=name)
    wave_project.deliver(ns, STORY, {"tally/blade.py": gate_project.BLADE_FIXED})
    commands = dict(KEYS, build="", **({"lint": lint} if lint is not None else {"lint": ""}))
    wave_project.set_keys(ns.root, "commands", **commands)
    if baseline:
        _name_baseline(ns, baseline, kind=kind)
    return ns


def _commit_failing_test(ns):
    path = ns.root / "tests" / "test_broken.py"
    path.write_text(FAILING_TEST)
    subprocess.run(["git", "add", "-A"], cwd=ns.root, capture_output=True, check=True)
    subprocess.run(
        ["git", "-c", "user.email=factory@example.test",
         "-c", "user.name=Factory Test", "commit", "-qm", "a failing test"],
        cwd=ns.root, capture_output=True, check=True)


def test_w1_green_wave_on_ingest_without_record_passes(tmp_path):
    """W1: the cycle names ingest and no record stands, everything green —
    the gate passes, the suite row carries ``baseline`` 'not applied' and
    ``baseline_error`` with the registry's sentence, no line of its own."""
    ns = _green_world(tmp_path, "w1", baseline="ingest")
    out = _work(ns)
    assert out["passed"] is True, out["failures"]
    assert out["failures"] == []
    suite = out["metrics"]["checks"]["suite"]
    assert suite["baseline"] == "not applied"
    assert suite["baseline_error"] == SENTENCE_INGEST
    assert out["metrics"]["baseline"] == "not applied"


def test_w2_green_wave_on_a_release_tag_without_record_passes(tmp_path):
    """W2: the cycle's baseline is a release's name, as a hotfix opening
    writes it, and no release record stands — the same strict answer."""
    ns = _green_world(tmp_path, "w2", baseline="v1.0.0")
    out = _work(ns)
    assert out["passed"] is True, out["failures"]
    suite = out["metrics"]["checks"]["suite"]
    assert suite["baseline"] == "not applied"
    assert suite["baseline_error"] == SENTENCE_RELEASE


def test_failing_wave_fails_as_without_a_baseline(tmp_path):
    """A wave with one real failure on a no_record baseline fails by its
    real failure: the failures are exactly those of the same wave with no
    baseline named. WHAT FAILED ON THE BASE AND PASSES AFTER is exactly a
    green wave on a no_record baseline."""
    controlled = _green_world(tmp_path / "plain", "control")
    _commit_failing_test(controlled)
    baselined = _green_world(tmp_path / "named", "named", baseline="ingest")
    _commit_failing_test(baselined)
    plain = _work(controlled, key="wave0000norecord1")
    named = _work(baselined, key="wave0000norecord2")
    assert plain["passed"] is False and named["passed"] is False
    assert named["failures"] == plain["failures"], (named["failures"], plain["failures"])
    suite = named["metrics"]["checks"]["suite"]
    assert suite["baseline"] == "not applied"
    assert suite["baseline_error"] == SENTENCE_INGEST


def test_w4_lint_line_stands_alone(tmp_path):
    """W4: with a lint command that exits 1, the answer's line is the lint
    row's alone — the suite row adds no baseline line of its own."""
    ns = _green_world(tmp_path, "w4", baseline="ingest", lint="exit 1")
    out = _work(ns)
    assert out["passed"] is False
    assert out["failures"] == ["commands.lint failed (exit 1)"], out["failures"]
    lint_row = out["metrics"]["checks"]["lint"]
    assert lint_row["baseline"] == "not applied"
    assert lint_row["baseline_error"] == SENTENCE_INGEST


def test_hotfix_cut_from_another_line_passes(tmp_path):
    """A hotfix cut from another release line (a release record of another
    tag standing) answers the same: strict, the two metrics, no own line."""
    from vsdd.gates import baseline as bl

    ns = _green_world(tmp_path, "hotfix", baseline="v1.0.0", kind="hotfix")
    standing = bl.create(ns.root, "release", head=_head(ns.root),
                         release_tag="v2.0.0")
    assert standing["release_tag"] == "v2.0.0"
    out = _work(ns)
    assert out["passed"] is True, out["failures"]
    suite = out["metrics"]["checks"]["suite"]
    assert suite["baseline"] == "not applied"
    assert "the hotfix is cut from 'v1.0.0'" in suite["baseline_error"]
    assert "release baseline is of v2.0.0" in suite["baseline_error"]


def test_spoiled_record_still_fails_loud(tmp_path):
    """A record that is served and cannot be applied stays loud: the row
    fails with ``the baseline could not be applied`` (ORCH-605: corrupt is
    never read as no_record)."""
    from vsdd.gates import baseline as bl

    ns = _green_world(tmp_path, "corrupt", baseline="ingest")
    bl.create(ns.root, "ingest", head=_head(ns.root))
    summary = closure_path(ns.root, STANDING, "ingest")
    assert summary.exists()
    import json

    page = json.loads(summary.read_text())
    page["baseline"] = {"kind": "not-a-summary"}
    summary.write_text(json.dumps(page), encoding="utf-8")
    out = _work(ns)
    assert out["passed"] is False, out["failures"]
    suite = out["metrics"]["checks"]["suite"]
    assert suite["baseline"] == "not applied"
    assert suite["baseline_error"] == "the baseline summary is missing its kind"
    assert out["failures"] == [
        "the baseline could not be applied: the baseline summary is missing its kind"
    ], out["failures"]


def test_suite_baseline_serves_no_record_without_its_own_line():
    """The direct branch: a reference error of the code ``no_record`` is
    answered strict without the baseline and without a failure line."""
    scope = types.SimpleNamespace(
        reference_error=SENTENCE_INGEST, reference_code="no_record")
    metrics = {}
    state, failures, flaky = gate_wave._suite_baseline(scope, {}, {}, metrics)
    assert (state, failures, flaky) == ("error", [], [])
    assert metrics["baseline_error"] == SENTENCE_INGEST


def test_suite_baseline_own_load_answers_no_record(tmp_path):
    """The second arm (C1-1): the judge's own ``bl.load`` answers
    ``no_record`` when nothing was primed — a scope that was never primed,
    or a registry that changed between the two loads. The row is judged
    strict without the baseline, the metrics carry the registry's sentence,
    and no failure line of its own is added."""
    ns = wave_project.make(tmp_path / "late", [STORY], name="late")
    _name_baseline(ns, "ingest")
    scope = types.SimpleNamespace(
        root=ns.root, cycle=ns.cycle, reference_error="", reference_code="",
        own=frozenset(), run=None)
    metrics = {}
    state, failures, flaky = gate_wave._suite_baseline(scope, {}, {}, metrics)
    assert (state, failures, flaky) == ("error", [], [])
    assert metrics["baseline_error"] == SENTENCE_INGEST


def test_three_gates_answer_w1_side_by_side(tmp_path):
    """The green gate's, the wave gate's and the release gate's answers to
    W1 side by side: the same state, the same sentence, each in its own
    home."""
    from vsdd.gates import gatelib, gate_release

    ns = _green_world(tmp_path, "side", baseline="ingest")
    out = _work(ns, key="wave0000norecord3")
    assert out["passed"] is True
    suite = out["metrics"]["checks"]["suite"]
    assert suite["baseline_error"] == SENTENCE_INGEST

    metrics = {}
    record = gatelib._baseline_prepare(
        types.SimpleNamespace(root=ns.root), {"cycle": ns.cycle, "repo": ""},
        metrics)
    assert record is None
    assert metrics["baseline_error"] == SENTENCE_INGEST

    scope = types.SimpleNamespace(root=ns.root, cycle=ns.cycle, repo="",
                                  baseline_name="ingest")
    gate_release._prime_cycle_baseline(types.SimpleNamespace(root=ns.root), scope)
    assert scope.baseline_name == ""  # the release gate judges as today
    assert scope.baseline_refused == SENTENCE_INGEST


def test_another_raisers_no_record_code_stays_loud(tmp_path, monkeypatch):
    """C1-1, the narrowing of ``_prime_baseline``: the code kept beside the
    reference's error is a BaselineError's alone. A store refusal that
    carries the code ``no_record`` and rises from the reference's runner
    while the record is served is no answer of the registry: through the
    real worker the wave fails loud with ``the baseline could not be
    applied``, and the scope keeps no code. With the guard read for any
    raiser's code the same wave passes (measured, 2026-12-07)."""
    from vsdd.gates import baseline as bl
    from vsdd.state.store import StoreRefused

    ns = _green_world(tmp_path, "storecode", baseline="ingest")
    bl.create(ns.root, "ingest", head=_head(ns.root))

    def refusing(ctx, scope):
        raise StoreRefused("no_record", "a store file is not there")

    monkeypatch.setattr(gate_wave, "_reference_of", refusing)
    out = _work(ns, key="wave0000norecord4")
    assert out["passed"] is False, out["failures"]
    assert out["failures"] == [
        "the baseline could not be applied: a store file is not there"
    ], out["failures"]
    suite = out["metrics"]["checks"]["suite"]
    assert suite["baseline"] == "not applied"
    assert suite["baseline_error"] == "a store file is not there"

    scope = types.SimpleNamespace(root=ns.root, cycle=ns.cycle, repo="",
                                  stories=[], run=None)
    gate_wave._prime_baseline(None, scope)
    assert scope.reference_error == "a store file is not there"
    assert scope.reference_code == ""


def test_a_record_spoiled_between_the_two_loads_stays_loud(tmp_path, monkeypatch):
    """C1-1, the judge's own arm (the ``except`` of ``_suite_baseline``):
    of a BaselineError's codes ``no_record`` alone is judged strict without
    a line. A constructed world, a record changed between the two loads:
    the record is whole at the prime's load; the stand-in for
    ``_reference_of`` measures the real reference and then rewrites the
    record's summary to a wrong kind, which the judge's own load answers
    ``corrupt``. Through the real worker the wave fails loud with ``the
    baseline could not be applied``; with the arm read for any
    BaselineError's code the same wave passes (measured, 2026-12-07). The
    arm asked directly on an unprimed scope over the spoiled record answers
    the same line."""
    import json

    from vsdd.gates import baseline as bl

    ns = _green_world(tmp_path, "between", baseline="ingest")
    bl.create(ns.root, "ingest", head=_head(ns.root))
    summary = closure_path(ns.root, STANDING, "ingest")
    measured = gate_wave._reference_of
    spoiled = []

    def spoiling(ctx, scope):
        reference = measured(ctx, scope)
        page = json.loads(summary.read_text())
        page["baseline"] = {"kind": "not-a-summary"}
        summary.write_text(json.dumps(page), encoding="utf-8")
        spoiled.append(True)
        return reference

    monkeypatch.setattr(gate_wave, "_reference_of", spoiling)
    out = _work(ns, key="wave0000norecord5")
    loud = "the baseline could not be applied: the baseline summary is missing its kind"
    assert spoiled == [True]  # the prime's load was whole, the reference measured once
    assert out["passed"] is False, out["failures"]
    assert out["failures"] == [loud], out["failures"]
    suite = out["metrics"]["checks"]["suite"]
    assert suite["baseline"] == "not applied"
    assert suite["baseline_error"] == "the baseline summary is missing its kind"

    scope = types.SimpleNamespace(
        root=ns.root, cycle=ns.cycle, reference_error="", reference_code="",
        own=frozenset(), run=None)
    assert gate_wave._suite_baseline(scope, {}, {}, {}) == ("error", [loud], [])
