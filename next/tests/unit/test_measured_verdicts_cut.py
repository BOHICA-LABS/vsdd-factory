"""The round on measured verdicts (ORCH-38, ORCH-39).

Three families:

- ORCH-38, the property: what a gate stores of a failed round's finding is
  judged as the gate raised it. One generated test over every check row of
  both gates' tables (read from the tables; no list is typed here) rates the
  finding a check raises and the finding the cut stores, and holds the two in
  the same bucket of ``convergence.judge`` at the gate's own perimeter.
- the bound the kept repro is cut to: one round entry of the most findings a
  round stores, every field at its cap, stands under the closure budget the
  trim works towards (P7's margin) — the measurement behind the chosen 512.
- the consequences, through the real gate jobs in scratch projects: a failed
  round blocks the rebuilt verdict and is served to new-fix as a source
  (ORCH-38); the measurement resolves a claim on a finding it raised once the
  next passed round does not raise it again, and a reviewer's finding stays
  with the reviewers (ORCH-39).
"""

from __future__ import annotations

import json
import types

import pytest

from tests.unit import release_project as rp
from tests.unit import story_ready, test_gate_release_rounds as rel_rounds
from tests.unit import test_gate_wave_job as wave_job
from tests.unit import wave_project
from vsdd.gates import gate_release, gate_wave, treejob
from vsdd.state import runs, verdicts
from vsdd.state.cycles import CLOSURE_CAP

BUDGET = CLOSURE_CAP - 512  # the budget gate_wave's trim works towards (P7)

#: Verdict-round tables: perimeter and the gates' own check rows, read from
#: the tables of the two modules (ORCH-38: no list of checks is typed twice).
WAVE_ROWS = [name for _name, name in gate_wave.CHECKS]
RELEASE_ROWS = [name for _check, name, _target in gate_release.ROWS]


# ---------------------------------------------------------------------------
# ORCH-38, the property: the cut keeps the bucket.


def _bucket(finding, perimeter):
    judged = convergence_buckets(finding, perimeter)
    for name, members in judged.items():
        if members:
            assert len(members) == 1, (name, members)
            return name
    raise AssertionError(f"no bucket holds the finding: {finding}")


def convergence_buckets(finding, perimeter):
    from vsdd.state.convergence import judge

    answer = judge([finding], perimeter, [])
    return {name: list(answer[name]) for name in ("blocking", "advisory", "deferred", "spec_gaps")}


def _variants(check, subject):
    """The findings ``check`` raises, from the gate's own finding builder:
    with a repro and without, with a spec_ref and without, at each severity —
    and one with every optional field absent."""
    scope = types.SimpleNamespace(subject=subject)
    for severity in ("critical", "high", "medium", "low"):
        for clause in ("", f"BC-1.{check}"):
            for repro in (f"the {check} command; run: vsdd", None):
                made = treejob.finding(
                    scope,
                    check,
                    title=f"{check} failed on the head",
                    observed="it failed",
                    repro=repro or "the command in the tree",
                    clause=clause,
                )
                made["severity"] = severity
                if repro is None:
                    made.pop("repro")  # a finding with no repro at all
                if not clause:
                    made.pop("spec_ref", None)
                yield made
    bare = treejob.finding(scope, check, title="t", observed="o", repro="r")
    bare["severity"] = "high"
    for key in ("spec_ref", "repro", "grounded"):
        bare.pop(key, None)  # every optional field absent
    yield bare


@pytest.mark.parametrize(
    "perimeter,check",
    [(perimeter, name)
     for perimeter, rows in (("wave", WAVE_ROWS), ("release", RELEASE_ROWS))
     for name in rows],
)
def test_check_row_cut_keeps_the_bucket(perimeter, check):
    """A failing check's finding, raised, cut and stored, is rated by
    ``convergence.judge`` in the same bucket as before the cut, at the gate's
    own perimeter. Breaks: the repro emptied in the cut (the rows with a
    repro and no spec_ref fail); the spec_ref emptied."""
    cut_of = gate_wave._cut_findings if perimeter == "wave" else gate_release._cut_findings
    for made in _variants(check, "W-01"):
        raised_bucket = _bucket(made, perimeter)
        stored, = cut_of([made])
        assert _bucket(stored, perimeter) == raised_bucket, (check, made, stored)


def test_the_cut_keeps_grounded_where_carried():
    one = treejob.finding(types.SimpleNamespace(subject="W-01"), "suite",
                          title="t", observed="o", repro="r")
    one["grounded"] = True
    stored, = gate_wave._cut_findings([one])
    assert stored["grounded"] is True
    two = dict(one)
    two.pop("grounded")
    stored, = gate_wave._cut_findings([two])
    assert "grounded" not in stored


def test_the_cut_shortens_only_long_repros():
    one = treejob.finding(types.SimpleNamespace(subject="W-01"), "suite",
                          title="t", observed="o", repro="run it")
    stored, = gate_wave._cut_findings([one])
    assert stored["repro"] == "run it"
    long = treejob.finding(types.SimpleNamespace(subject="W-01"), "suite",
                           title="t", observed="o", repro="r" * (gate_wave.REPRO_KEPT + 50))
    stored, = gate_release._cut_findings([long])
    assert len(stored["repro"]) == gate_wave.REPRO_KEPT
    assert stored["repro"].endswith(f"stored at {gate_wave.REPRO_KEPT} characters]")


# ---------------------------------------------------------------------------
# ORCH-38, the measurement behind the kept length.


def _fat_finding(repro_len):
    return {
        "key": "k" * 190,
        "title": "t" * 80,
        "severity": "critical",
        "category": "c" * 20,
        "scope": "s" * 20,
        "owner": "o" * 32,
        "location": {"path": "p" * 190},
        "spec_ref": "C" * 190,
        "repro": "r" * repro_len,
        "observed": "o" * 600,
        "expected": "e" * 600,
        "grounded": True,
    }


@pytest.mark.parametrize("gate", ("wave", "release"))
def test_one_fat_round_entry_fits_the_budget(gate):
    """One round entry of the most findings a round stores, every field at
    its cap and the repro at the kept length, is under the closure cap less
    its margin — the bound the cut exists for. Eight hundred kept characters
    do not fit (the entry alone measured 15,683 bytes over the 15,488
    budget); 512 do."""
    cut_of = gate_wave._cut_findings if gate == "wave" else gate_release._cut_findings
    cut = cut_of([_fat_finding(gate_wave.REPRO_KEPT + 200)] * 8)
    assert len(cut) == 8
    assert all(len(one["repro"]) == gate_wave.REPRO_KEPT for one in cut)
    entry = {
        "state": "failed",
        "sha": "a" * 40,
        "at": "2026-11-30T00:00:00Z",
        "run": "r" * 40,
        "round": 1,
        "stories": ["S-9.%03d" % n for n in range(20)],
        "failed": ["f" * 80],  # the trim's floor for a failed list
        "needs": {"security": True, "ui": True},
        "findings": cut,
        "batches": 3,
        "holdout": {"seed": "s" * 16, "contracts": {"H-%03d" % n: [] for n in range(30)}},
        "proven": ["P" * 40],
    }
    size = len(json.dumps(entry, indent=2, ensure_ascii=False).encode("utf-8")) + 1
    assert size <= BUDGET, (gate, size, BUDGET)


# ---------------------------------------------------------------------------
# ORCH-38, the consequence through the real wave gate job.


def test_wave_failed_round_blocks_and_serves_new_fix(tmp_path):
    ns = wave_job.delivered(tmp_path, failing=wave_job.FAILING_TEST)
    output, _ctx = wave_job._work(ns)
    assert output["passed"] is False, output["failures"]
    rounds = gate_wave.review_rounds(ns.root, ns.wave)
    assert rounds and rounds[0]["passed"] is False
    stored = rounds[0]["findings"]
    assert stored and all(one["repro"] for one in stored)

    rebuilt = verdicts.rebuilt(ns.root, ns.wave, workflow="wave")
    verdict = rebuilt["verdict"]
    blocking = {one["key"] for one in verdict["blocking"]}
    assert {one["key"] for one in stored} <= blocking, verdict
    assert verdict["outcome"] != "converged"

    # what `story new-fix --wave` calls: the run's blocking findings are the
    # failed round's, as sources of fix stories. The run is the wave
    # workflow's own (D8: the mode is the run the arguments name).
    from vsdd.delivery import newfix

    wave_run = runs.run_open(ns.root, workflow="wave", cycle=ns.cycle,
                             session="sess-newfix", subject=ns.wave)
    record = runs.run_require(ns.root, wave_run["id"])
    sources, lines = newfix._sources(ns.root, record, "wave")
    assert lines == []
    assert {one["key"] for one in sources} >= {one["key"] for one in stored}

    # the break, the bug as measured: with the old cut — what the judge reads
    # emptied — the same failed round replays converged and clean
    from vsdd.state.cycles import closure_read, closure_update

    def blank(record):
        for entry in (record.get("stages") or {}).values():
            if isinstance(entry, dict) and entry.get("findings"):
                for one in entry["findings"]:
                    one["spec_ref"] = ""
                    one["repro"] = ""

    closure_update(ns.root, ns.cycle, "wave", ns.wave, blank)
    assert closure_read(ns.root, ns.cycle, "wave", ns.wave) is not None
    rebuilt = verdicts.rebuilt(ns.root, ns.wave, workflow="wave")
    assert rebuilt["verdict"]["outcome"] == "converged", rebuilt["verdict"]
    assert rebuilt["verdict"]["blocking"] == []


# ---------------------------------------------------------------------------
# ORCH-38, the same through the real release gate job.


def test_release_failed_round_blocks_and_serves_new_fix(tmp_path):
    ns = rp.make(tmp_path, stories=None, commands=rel_rounds.MEAN_KEYS,
                 modules=[{"name": "core", "paths": ["tally/**"],
                           "criticality": "high"}],
                 changes={"S-9.01": {"tally/blade.py": "x = 1\n"}})
    output = rel_rounds._work(ns, only="baseline")
    assert output["passed"] is False
    # the real job stored the failed round, the failing row's default finding
    # riding it from the gate's own builder (ORCH-38) — no finding is
    # hand-written here, and no round is stored by hand. Break: drop the
    # default findings, and the stored round holds none, the verify verdict
    # replays converged, and new-fix is served nothing.
    rounds = gate_release.review_rounds(ns.root, "")
    assert rounds and rounds[0]["passed"] is False
    stored = rounds[0]["findings"]
    assert stored and all(one["repro"] for one in stored)
    assert any(one["title"] == "suite failed on the integration head"
               for one in stored), stored

    rebuilt = verdicts.rebuilt(ns.root, "", workflow="verify")
    verdict = rebuilt["verdict"]
    blocking = {one["key"] for one in verdict["blocking"]}
    assert {one["key"] for one in stored} <= blocking, verdict
    assert verdict["outcome"] != "converged"

    from vsdd.delivery import newfix

    verify_run = runs.run_open(ns.root, workflow="verify", cycle=ns.cycle,
                               session="sess-newfix", subject="")
    record = runs.run_require(ns.root, verify_run["id"])
    sources, lines = newfix._sources(ns.root, record, "verify")
    assert lines == []
    assert {one["key"] for one in sources} >= {one["key"] for one in stored}


# ---------------------------------------------------------------------------
# ORCH-39: the measurement resolves a measured claim at the next passed round.
# Through stored records in a scratch project, the rounds stood in at N1.


def _round(run, number, sha, passed, findings=(), batches=0, seed=""):
    return {
        "run": run, "round": number, "sha": sha, "passed": passed,
        "findings": list(findings), "needs": {"security": False, "ui": False},
        "batches": batches, "holdout": {"seed": seed, "contracts": {}},
    }


def _scores(root, run, head, pass_no, satisfaction):
    from vsdd.state import steps as steps_store

    steps_store.store_step(
        root,
        {
            "step": {"run": run, "workflow": "wave", "name": f"hs-eval-l1-p{pass_no}",
                     "subject": "W-01", "attempt": 1, "method": "holdout-eval",
                     "loop": 1, "pass": pass_no},
            "status": "done", "summary": "", "head": head,
            "data": {
                "scores": [{"scenario": "HS-001", "satisfaction": satisfaction,
                            "must_pass": True, "ran": True}],
                "symptoms": [{"scenario": "HS-001", "observed": "o", "expected": "e"}],
            },
        },
        "vsdd-factory:holdout-evaluator",
        head,
    )


def _review(root, run, head, pass_no, findings=(), checks=(), name=None):
    from tests.unit import verdicts_rest_fixtures as support

    support.store_pass(
        root, run, head, "W-01", workflow="wave", method="review-wave",
        agent_type="vsdd-factory:adversary", pass_=pass_no,
        name=name or f"review-a-l1-p{pass_no}", findings=list(findings),
        checks=list(checks),
    )


def test_holdout_claim_resolved_when_the_next_round_passes(tmp_path, monkeypatch):
    """A wave whose must-pass scenario failed in round 1 (the holdout under
    its floor), a fix, round 2 passed: the verdict converges at the head of
    round 2 and the finding is resolved — the pair's resolved half, the shape
    the conformance cases carry."""
    from tests.unit import verdicts_rest_fixtures as support

    root = story_ready.make_project(tmp_path)
    run = runs.run_open(root, workflow="wave", cycle="c-1", session="sess-39",
                        subject="W-01")
    rounds = [
        _round(run["id"], 1, "aaa000000011", True, batches=1, seed="s1"),
        _round(run["id"], 2, "bbb000000022", True, batches=1, seed="s1"),
    ]
    support.use_rounds(monkeypatch, rounds)
    _review(root, run["id"], "aaa000000011", 1)
    _scores(root, run["id"], "aaa000000011", 1, 0.25)
    _review(root, run["id"], "bbb000000022", 2)
    _scores(root, run["id"], "bbb000000022", 2, 1.0)

    rebuilt = verdicts.rebuilt(root, "W-01", workflow="wave")
    verdict = rebuilt["verdict"]
    assert verdict["outcome"] == "converged", verdict
    assert verdict["blocking"] == []
    checked = rebuilt["loops"][0]["input"]["passes"][1]["review"]["claim_checks"]
    assert {"key": "holdout:HS-001", "outcome": "resolved"} in checked


def test_suite_claim_resolved_after_a_failed_round(tmp_path, monkeypatch):
    """The same over a failed round's stored finding: round 1 failed on the
    suite, round 2 passed and does not raise the key — resolved."""
    from tests.unit import verdicts_rest_fixtures as support

    root = story_ready.make_project(tmp_path)
    run = runs.run_open(root, workflow="wave", cycle="c-1", session="sess-39",
                        subject="W-01")
    stored = gate_wave._cut_findings([
        {
            "key": "integration:tests/test_broken.py:W-01/suite",
            "title": "suite failed", "severity": "high", "category": "integration",
            "scope": "integration", "owner": "implementer",
            "location": {"path": "tests/test_broken.py"},
            "spec_ref": "", "repro": "the suite; run: vsdd gate wave",
            "observed": "", "expected": "",
        }
    ])
    rounds = [
        _round(run["id"], 1, "aaa000000011", False, findings=stored),
        _round(run["id"], 2, "bbb000000022", True),
    ]
    support.use_rounds(monkeypatch, rounds)
    _review(root, run["id"], "bbb000000022", 2)

    rebuilt = verdicts.rebuilt(root, "W-01", workflow="wave")
    verdict = rebuilt["verdict"]
    assert verdict["outcome"] == "converged", verdict
    assert verdict["blocking"] == []
    checked = rebuilt["loops"][0]["input"]["passes"][1]["review"]["claim_checks"]
    assert {"key": stored[0]["key"], "outcome": "resolved"} in checked


def test_claim_raised_again_stays_open_to_the_cap(tmp_path, monkeypatch):
    """A claim on a key the round raises again gets none: the finding stays
    open, and at the cap the outcome is the cap's — round 2 spends the
    arbitration, round 3 is blocked on the cap."""
    from tests.unit import verdicts_rest_fixtures as support

    root = story_ready.make_project(tmp_path)
    wave_project.set_keys(root, "convergence", rounds=2)  # the cap is the round cap
    run = runs.run_open(root, workflow="wave", cycle="c-1", session="sess-39",
                        subject="W-01")
    stored = gate_wave._cut_findings([
        {
            "key": "integration:tests/test_broken.py:W-01/suite",
            "title": "suite failed", "severity": "high", "category": "integration",
            "scope": "integration", "owner": "implementer",
            "location": {"path": "tests/test_broken.py"},
            "spec_ref": "", "repro": "the suite; run: vsdd gate wave",
            "observed": "", "expected": "",
        }
    ])
    key = stored[0]["key"]
    rounds = [
        _round(run["id"], 1, "aaa000000011", False, findings=stored),
        _round(run["id"], 2, "bbb000000022", True),
        _round(run["id"], 3, "ccc000000033", True),
    ]
    support.use_rounds(monkeypatch, rounds)
    # rounds 2 and 3 raise the same key again, on the reviewer's list
    _review(root, run["id"], "bbb000000022", 2, findings=[dict(stored[0])])
    _review(root, run["id"], "ccc000000033", 3, findings=[dict(stored[0])])

    rebuilt = verdicts.rebuilt(root, "W-01", workflow="wave")
    verdict = rebuilt["verdict"]
    assert [one["key"] for one in verdict["blocking"]] == [key], verdict
    checked = rebuilt["loops"][0]["input"]["passes"][1]["review"]["claim_checks"]
    assert key not in {one["key"] for one in checked if one["outcome"] == "resolved"}
    assert verdict["outcome"] == "blocked" and verdict["reason"] == "cap", verdict


def test_a_reviewers_finding_is_resolved_by_a_reviewer_alone(tmp_path, monkeypatch):
    """A claim on a reviewer's finding is untouched: with no reviewer record
    resolving it, the finding stays open whatever the measurement says."""
    from tests.unit import verdicts_rest_fixtures as support

    root = story_ready.make_project(tmp_path)
    run = runs.run_open(root, workflow="wave", cycle="c-1", session="sess-39",
                        subject="W-01")
    reviewer_finding = {
        "key": "code:reviewer", "title": "t", "severity": "high",
        "category": "code", "scope": "integration", "owner": "implementer",
        "location": {"path": "src/a.py", "line_start": 1, "line_end": 2},
        "spec_ref": "BC-1", "repro": "r", "observed": "o", "expected": "e",
    }
    rounds = [
        _round(run["id"], 1, "aaa000000011", True),
        _round(run["id"], 2, "bbb000000022", True),
    ]
    support.use_rounds(monkeypatch, rounds)
    _review(root, run["id"], "aaa000000011", 1, findings=[reviewer_finding])
    _review(root, run["id"], "bbb000000022", 2)  # checks no claim

    rebuilt = verdicts.rebuilt(root, "W-01", workflow="wave")
    verdict = rebuilt["verdict"]
    assert [one["key"] for one in verdict["blocking"]] == ["code:reviewer"], verdict
    assert verdict["outcome"] == "failed" and verdict["reason"] == "no_result"
    checked = rebuilt["loops"][0]["input"]["passes"][1]["review"]["claim_checks"]
    assert "code:reviewer" not in {one["key"] for one in checked}


# ---------------------------------------------------------------------------
# ORCH-48: a passed round resolves a claim on a holdout key only when that
# round scored holdout — its entry's batches at least one — and the key's
# scenario is among what it scored.


def _holdout_finding():
    stored = gate_wave._cut_findings([
        {
            "key": "holdout:HS-001", "title": "Hidden scenario HS-001 scored 0.25",
            "severity": "high", "category": "holdout", "scope": "integration",
            "owner": "product-owner", "location": {"path": ""},
            "spec_ref": "", "repro": "HS-001", "observed": "", "expected": "",
        }
    ])
    return stored


def test_holdout_claim_stays_open_when_the_passed_round_scored_none(tmp_path, monkeypatch):
    """Round 1 failed with holdout:HS-001 under its floor; round 2 passed
    with batches 0 — it scored no scenario, so the claim stays blocking
    (ORCH-48). Break: the batches condition dropped."""
    from tests.unit import verdicts_rest_fixtures as support

    root = story_ready.make_project(tmp_path)
    run = runs.run_open(root, workflow="wave", cycle="c-1", session="sess-48",
                        subject="W-01")
    stored = _holdout_finding()
    rounds = [
        _round(run["id"], 1, "aaa000000011", False, findings=stored),
        _round(run["id"], 2, "bbb000000022", True, batches=0),
    ]
    support.use_rounds(monkeypatch, rounds)
    _review(root, run["id"], "bbb000000022", 2)

    rebuilt = verdicts.rebuilt(root, "W-01", workflow="wave")
    verdict = rebuilt["verdict"]
    assert [one["key"] for one in verdict["blocking"]] == ["holdout:HS-001"], verdict
    checked = rebuilt["loops"][0]["input"]["passes"][1]["review"]["claim_checks"]
    assert "holdout:HS-001" not in {one["key"] for one in checked}


def test_holdout_claim_resolved_when_the_round_scored_the_scenario(tmp_path, monkeypatch):
    """The same round passing with HS-001 scored at or over its floor
    (batches 1): the claim is resolved by that measurement (ORCH-48)."""
    from tests.unit import verdicts_rest_fixtures as support

    root = story_ready.make_project(tmp_path)
    run = runs.run_open(root, workflow="wave", cycle="c-1", session="sess-48",
                        subject="W-01")
    stored = _holdout_finding()
    rounds = [
        _round(run["id"], 1, "aaa000000011", False, findings=stored),
        _round(run["id"], 2, "bbb000000022", True, batches=1, seed="s1"),
    ]
    support.use_rounds(monkeypatch, rounds)
    _review(root, run["id"], "bbb000000022", 2)
    _scores(root, run["id"], "bbb000000022", 2, 1.0)

    rebuilt = verdicts.rebuilt(root, "W-01", workflow="wave")
    verdict = rebuilt["verdict"]
    assert verdict["outcome"] == "converged", verdict
    assert verdict["blocking"] == []
    checked = rebuilt["loops"][0]["input"]["passes"][1]["review"]["claim_checks"]
    assert {"key": "holdout:HS-001", "outcome": "resolved"} in checked


def _score_rows(root, run, head, pass_no, rows):
    """The evaluation's record of one pass, its ``scores`` given as raw rows
    — the shape ``holdout_findings`` reads, ``ran`` included or not."""
    from vsdd.state import steps as steps_store

    steps_store.store_step(
        root,
        {
            "step": {"run": run, "workflow": "wave", "name": f"hs-eval-l1-p{pass_no}",
                     "subject": "W-01", "attempt": 1, "method": "holdout-eval",
                     "loop": 1, "pass": pass_no},
            "status": "done", "summary": "", "head": head,
            "data": {"scores": list(rows), "symptoms": []},
        },
        "vsdd-factory:holdout-evaluator",
        head,
    )


def _whole_sample_stored():
    stored = gate_wave._cut_findings([
        {
            "key": "holdout:W-01:mean",
            "title": "Mean hidden-scenario satisfaction 0.25, under its threshold",
            "severity": "high", "category": "holdout", "scope": "integration",
            "owner": "product-owner", "location": {"path": ""},
            "spec_ref": "", "repro": "1 scenarios", "observed": "", "expected": "",
        }
    ])
    return stored


@pytest.mark.parametrize(
    "rows", ([],  # a batch whose record lists no scenario
             [{"scenario": "HS-002", "satisfaction": 0.9, "must_pass": False,
               "ran": False}]),  # one listed, and not run
    ids=["no-score-rows", "listed-not-ran"],
)
def test_whole_sample_claim_stays_open_until_a_scenario_ran(tmp_path, monkeypatch, rows):
    """Round 1 failed with holdout:W-01:mean stored; round 2 passed with
    batches 1 and a scores record that ran nothing — none listed, or one
    listed without running. holdout_findings computes no mean from an empty
    ran set, so the claim stays blocking (ORCH-48, the whole-sample key)."""
    from tests.unit import verdicts_rest_fixtures as support

    root = story_ready.make_project(tmp_path)
    run = runs.run_open(root, workflow="wave", cycle="c-1", session="sess-48",
                        subject="W-01")
    rounds = [
        _round(run["id"], 1, "aaa000000011", False, findings=_whole_sample_stored()),
        _round(run["id"], 2, "bbb000000022", True, batches=1, seed="s1"),
    ]
    support.use_rounds(monkeypatch, rounds)
    _review(root, run["id"], "bbb000000022", 2)
    _score_rows(root, run["id"], "bbb000000022", 2, rows)

    rebuilt = verdicts.rebuilt(root, "W-01", workflow="wave")
    verdict = rebuilt["verdict"]
    assert [one["key"] for one in verdict["blocking"]] == ["holdout:W-01:mean"], verdict
    checked = rebuilt["loops"][0]["input"]["passes"][1]["review"]["claim_checks"]
    assert "holdout:W-01:mean" not in {one["key"] for one in checked}


def test_scenario_claim_stays_open_when_its_scenario_is_absent(tmp_path, monkeypatch):
    """Round 1 failed with holdout:HS-001 stored; round 2 passed with
    batches 1, HS-002 ran at its floor and HS-001 absent from the scores:
    the membership rule keeps the claim open — a round that ran other
    scenarios measured nothing of HS-001 (ORCH-48)."""
    from tests.unit import verdicts_rest_fixtures as support

    root = story_ready.make_project(tmp_path)
    run = runs.run_open(root, workflow="wave", cycle="c-1", session="sess-48",
                        subject="W-01")
    rounds = [
        _round(run["id"], 1, "aaa000000011", False, findings=_holdout_finding()),
        _round(run["id"], 2, "bbb000000022", True, batches=1, seed="s1"),
    ]
    support.use_rounds(monkeypatch, rounds)
    _review(root, run["id"], "bbb000000022", 2)
    _score_rows(root, run["id"], "bbb000000022", 2,
                [{"scenario": "HS-002", "satisfaction": 1.0, "must_pass": True,
                  "ran": True}])

    rebuilt = verdicts.rebuilt(root, "W-01", workflow="wave")
    verdict = rebuilt["verdict"]
    assert [one["key"] for one in verdict["blocking"]] == ["holdout:HS-001"], verdict
    checked = rebuilt["loops"][0]["input"]["passes"][1]["review"]["claim_checks"]
    assert "holdout:HS-001" not in {one["key"] for one in checked}


def test_scenario_claim_stays_open_when_the_round_lists_it_without_running(
        tmp_path, monkeypatch):
    """Round 1 failed with holdout:HS-001 stored; round 2 passed with
    batches 1, listing HS-001 with ``ran`` false (its must-pass moved between
    rounds) beside HS-002 ran at its floor. A listing that ran nothing
    measures nothing of HS-001: the claim stays blocking (ORCH-48)."""
    from tests.unit import verdicts_rest_fixtures as support

    root = story_ready.make_project(tmp_path)
    run = runs.run_open(root, workflow="wave", cycle="c-1", session="sess-48",
                        subject="W-01")
    rounds = [
        _round(run["id"], 1, "aaa000000011", False, findings=_holdout_finding()),
        _round(run["id"], 2, "bbb000000022", True, batches=1, seed="s1"),
    ]
    support.use_rounds(monkeypatch, rounds)
    _review(root, run["id"], "bbb000000022", 2)
    _score_rows(root, run["id"], "bbb000000022", 2,
                [{"scenario": "HS-001", "satisfaction": 0.9, "must_pass": False,
                  "ran": False},
                 {"scenario": "HS-002", "satisfaction": 1.0, "must_pass": True,
                  "ran": True}])

    rebuilt = verdicts.rebuilt(root, "W-01", workflow="wave")
    verdict = rebuilt["verdict"]
    assert [one["key"] for one in verdict["blocking"]] == ["holdout:HS-001"], verdict
    checked = rebuilt["loops"][0]["input"]["passes"][1]["review"]["claim_checks"]
    assert "holdout:HS-001" not in {one["key"] for one in checked}
