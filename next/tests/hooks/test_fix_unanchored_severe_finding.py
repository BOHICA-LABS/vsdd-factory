"""The once-per-step unanchored-severe-finding block and the mismatch sentence
of a gate result (ORCH-722 part (1), ORCH-725), through the real hook runner.

ORCH-722: a done result of a review method of the workflow's perimeter whose
findings carry a critical or high one with neither ``spec_ref`` nor ``repro``
is refused ONCE for the step, beside the grounding block, with the
once-per-step marker the ungrounded findings already use; the second return is
stored as it stands and the convergence rule judges it (point 2 of
topics/convergence.md: an unanchored severe finding is advisory, still).

ORCH-725: where the evidence lookup finds a record of the same gate and
subject under the returned id's first twelve characters and its commit is
another, the block names both ids whole.

Every case plays the landed fixtures (rule_projects, survey_plan_project) and
starts no session; the adapter is the landed ``call`` of test_step_results.py,
as the measure play of the preparing fork played it."""

from __future__ import annotations

import json

import pytest

from tests.hooks import rule_projects
from tests.hooks.runner_helpers import run_hook
from tests.hooks.test_runner import base_env
from tests.hooks.test_step_results import ROW, events
from tests.unit import survey_plan_project as spp
from vsdd.hooks.gitfs import head_sha
from vsdd.hooks.model import RuleEntry  # noqa: F401  (the row's type)

ANCHOR_FIX = (
    "Anchor each: `spec_ref` names the clause it breaks, or `repro` gives a "
    "command or the lines that show it; or lower its severity."
)
ADVISORY_LINE = (
    "a critical or high finding with no anchor is read as advisory: it "
    "blocks nothing and starts no fix."
)
ANCHORED_LINE = "carries neither `spec_ref` nor `repro`"
OLD_MISMATCH = (
    "has no matching record in the evidence store: a gate result is stored "
    "by the tool that ran it, and this one is not there."
)
NEW_MISMATCH = "is not the stored record's"
RETURNED_SHAPE = "which is not forty hexadecimal characters"


# --- the harness ------------------------------------------------------------


def hook(root, result, agent_type):
    """One PreToolUse StructuredOutput call through the real hook runner."""
    from tests.hooks.origin_steps import SHIPPED_ROW

    payload = {"hook_event_name": "PreToolUse", "tool_name": "StructuredOutput",
               "session_id": "sess-rules", "agent_type": agent_type,
               "agent_id": "agent-7", "cwd": str(root), "tool_input": result}
    code, out, err = run_hook(payload, "gate", entries=(SHIPPED_ROW, ROW),
                              env=base_env(root))
    rendered = json.loads(out) if out.strip() else None
    return code, err, rendered


def finding(key, severity, *, spec_ref="", repro="", quote="pub fn one() {}",
            path="src/main.rs", category="code", scope="unit",
            owner="implementer"):
    return {"key": key, "title": "The " + key, "severity": severity,
            "category": category, "scope": scope, "owner": owner,
            "location": {"path": path, "line_start": 1, "line_end": 1,
                         "quote": quote},
            "spec_ref": spec_ref, "repro": repro, "observed": "o",
            "expected": "e"}


def story_world(tmp):
    p = rule_projects.story_project(tmp)
    (p.worktree / "src").mkdir(parents=True, exist_ok=True)
    (p.worktree / "src" / "main.rs").write_text("pub fn one() {}\n",
                                                encoding="utf-8")
    return p


def review(p, findings, *, name="review-adversary-l1-p1",
           method="review-story-diff"):
    result = rule_projects.step_result(p)
    result["step"] = dict(result["step"], name=name, method=method, loop=1,
                          **{"pass": 1})
    result["data"] = {"reviewed_sha": head_sha(p.worktree),
                      "findings": findings, "claim_checks": [],
                      "coverage": []}
    return result


def stored(p, name="review-adversary-l1-p1"):
    from vsdd.state.steps import step_read

    return step_read(p.root, p.run, f"story/{p.story}/{name}.1")


def markers(p):
    directory = p.root / ".factory" / "local" / "hooks" / "steps"
    return sorted(x.name for x in directory.glob("*")) if directory.is_dir() else []


def verdict_of(p, subject=None, workflow="story", waivers_from=""):
    from pathlib import Path

    from vsdd.state import verdicts

    root = p if isinstance(p, Path) else p.root
    return verdicts.verdict(root, subject if subject is not None else p.story,
                            workflow=workflow, waivers_from=waivers_from)


def play(tmp_path, findings, *, second=None, agent="vsdd-factory:adversary",
         name="review-adversary-l1-p1", method="review-story-diff"):
    """Two returns of one step result: the tuple ((code, err, kept, marks), second-or-None)."""
    p = story_world(tmp_path)
    first = review(p, findings, name=name, method=method)
    code1, err1, _r = hook(p.root, first, agent)
    kept1 = stored(p, name) is not None
    marks1 = markers(p)
    if code1 == 0:
        return p, (code1, err1, kept1, marks1), None
    again = review(p, second if second is not None else findings,
                   name=name, method=method)
    code2, err2, _r = hook(p.root, again, agent)
    return p, (code1, err1, kept1, marks1), (code2, err2, stored(p, name), markers(p))


# --- ORCH-722: asked once, the second return stored as it stands ------------


def test_high_no_anchor_refused_once_then_stored(tmp_path):
    p, first, second = play(tmp_path, [finding("code:a", "high")])
    code1, err1, kept1, marks1 = first
    assert code1 == 10, err1
    assert "findings_unanchored" in err1
    assert "finding code:a (high) " + ANCHORED_LINE in err1
    assert ADVISORY_LINE in err1
    assert ANCHOR_FIX in err1
    assert kept1 is False  # nothing stored at the first return
    assert marks1  # the marker stands under the hooks steps folder
    code2, err2, rec, marks2 = second
    assert code2 == 0, err2
    assert rec is not None
    assert marks2 == []  # the marker is gone at the store
    assert [f.get("grounded") for f in rec["data"]["findings"]] == [None]
    v = verdict_of(p)
    assert [f["key"] for f in v["advisory"]] == ["code:a"]
    assert "code:a" not in [f["key"] for f in v["blocking"]]


def test_critical_no_anchor_refused_once_then_stored(tmp_path):
    p, first, second = play(tmp_path, [finding("code:a", "critical")])
    code1, err1, kept1, _marks1 = first
    assert code1 == 10, err1
    assert "finding code:a (critical) " + ANCHORED_LINE in err1
    assert kept1 is False
    code2, err2, rec, _marks2 = second
    assert code2 == 0, err2
    assert rec is not None
    v = verdict_of(p)
    assert [f["key"] for f in v["advisory"]] == ["code:a"]


def test_second_return_anchored_reads_blocking(tmp_path):
    p, first, second = play(tmp_path, [finding("code:a", "high")],
                            second=[finding("code:a", "high",
                                            spec_ref="BC-1.01.001")])
    code1, _err1, _kept1, _marks1 = first
    assert code1 == 10
    code2, err2, rec, _markers2 = second
    assert code2 == 0, err2
    assert rec is not None
    v = verdict_of(p)
    assert "code:a" in [f["key"] for f in v["blocking"]]
    assert v["advisory"] == []


def test_second_return_lowered_reads_advisory(tmp_path):
    p, first, second = play(tmp_path, [finding("code:a", "high")],
                            second=[finding("code:a", "medium")])
    assert first[0] == 10
    code2, err2, rec, _markers2 = second
    assert code2 == 0, err2
    assert rec is not None
    v = verdict_of(p)
    assert [f["key"] for f in v["advisory"]] == ["code:a"]
    assert "code:a" not in [f["key"] for f in v["blocking"]]


def test_block_names_only_unanchored(tmp_path):
    findings = [finding("code:a", "high", spec_ref="BC-1.01.001"),
                finding("code:b", "high")]
    _p, first, second = play(tmp_path, findings)
    code1, err1, _kept1, _marks1 = first
    assert code1 == 10, err1
    assert "finding code:b (high) " + ANCHORED_LINE in err1
    assert "finding code:a (high) " + ANCHORED_LINE not in err1
    assert second[0] == 0 and second[2] is not None


def test_scopes_outside_unit_are_asked_once(tmp_path):
    for scope, bucket in (("system", "deferred"), ("spec", "advisory")):
        home = tmp_path / f"scopes-{scope}"
        home.mkdir()
        p, first, second = play(home, [finding("code:a", "high", scope=scope)])
        assert first[0] == 10, first[1]
        assert second[0] == 0 and second[2] is not None
        v = verdict_of(p)
        if bucket == "advisory":
            assert [f["key"] for f in v["advisory"]] == ["code:a"]
        else:
            assert [f["key"] for f in v["deferred"]] == ["code:a"]


def test_security_review_asked(tmp_path):
    _p, first, second = play(tmp_path, [finding("sec:a", "high")],
                             agent="vsdd-factory:security-reviewer",
                             name="review-security-l1-p1",
                             method="security-review")
    assert first[0] == 10
    assert "finding sec:a (high) " + ANCHORED_LINE in first[1]
    assert second[0] == 0 and second[2] is not None


def test_marker_shared_across_kinds(tmp_path):
    p = story_world(tmp_path)
    result = review(p, [finding("code:m", "medium",
                                quote="entirely absent text")])
    code1, err1, _r = hook(p.root, result, "vsdd-factory:adversary")
    assert code1 == 10, err1
    assert "findings_ungrounded" in err1
    assert "findings_unanchored" not in err1
    again = review(p, [finding("code:m", "medium"),
                       finding("code:a", "high")])
    code2, err2, _r = hook(p.root, again, "vsdd-factory:adversary")
    assert code2 == 0, err2  # stored: the marker stands for both kinds
    rec = stored(p)
    assert rec is not None
    assert [f.get("grounded") for f in rec["data"]["findings"]] == [None, None]


def test_retry_name_and_higher_attempt_are_asked_once_each(tmp_path):
    p = story_world(tmp_path)
    result = review(p, [finding("code:a", "high")])
    code1, err1, _r = hook(p.root, result, "vsdd-factory:adversary")
    assert code1 == 10, err1
    code2, err2, _r = hook(p.root, result, "vsdd-factory:adversary")
    assert code2 == 0, err2  # the same step's marker is spent
    retry = review(p, [finding("code:a", "high")],
                   name="review-adversary-l1-p1-retry1")
    code3, err3, _r = hook(p.root, retry, "vsdd-factory:adversary")
    assert code3 == 10, err3  # a retry's name is a new marker identity
    retry2 = review(p, [finding("code:a", "high")],
                    name="review-adversary-l1-p1-retry1")
    retry2["step"] = dict(retry2["step"], attempt=2)
    code4, err4, _r = hook(p.root, retry2, "vsdd-factory:adversary")
    assert code4 == 10, err4  # so is a higher attempt


def test_one_step_rejected_event_per_refused_call(tmp_path):
    p = story_world(tmp_path)
    result = review(p, [finding("code:a", "high")])
    hook(p.root, result, "vsdd-factory:adversary")
    refused = events(p, "step.rejected")
    assert len(refused) == 1
    assert refused[0].get("code") == "findings_unanchored"


# --- the equal cells: the base's answers hold -------------------------------


def test_high_with_spec_ref_stored(tmp_path):
    p, first, second = play(tmp_path,
                            [finding("code:a", "high", spec_ref="BC-1.01.001")])
    assert second is None
    code1, err1, _kept1, _marks1 = first
    assert code1 == 0, err1
    v = verdict_of(p)
    assert "code:a" in [f["key"] for f in v["blocking"]]


def test_high_with_repro_stored(tmp_path):
    p, first, second = play(tmp_path,
                            [finding("code:a", "high", repro="run the test")])
    assert second is None
    code1, err1, _kept1, _marks1 = first
    assert code1 == 0, err1
    v = verdict_of(p)
    assert "code:a" in [f["key"] for f in v["blocking"]]


def test_medium_and_low_not_asked(tmp_path):
    p, first, second = play(tmp_path, [finding("code:a", "medium"),
                                       finding("code:b", "low")])
    assert second is None
    code1, err1, _kept1, _marks1 = first
    assert code1 == 0, err1
    v = verdict_of(p)
    assert [f["key"] for f in v["advisory"]] == ["code:a", "code:b"]


def test_holdout_category_not_asked(tmp_path):
    p, first, second = play(
        tmp_path,
        [dict(finding("holdout:a", "high", category="holdout"),
              location={"path": ""})])
    assert second is None
    code1, err1, _kept1, _marks1 = first
    assert code1 == 0, err1
    v = verdict_of(p)
    assert "holdout:a" in [f["key"] for f in v["blocking"]]


@pytest.mark.parametrize("status", ["blocked", "failed", "needs_spike"])
def test_blocked_review_not_asked(tmp_path, status):
    """ORCH-722 ruling (5): only a done result is asked — a blocked review is
    judged by its stop, and a failed or needs-spike review is not a done
    result either: none of the three is asked for anchors. Parametrized over
    every not-done status, so narrowing the guard to one of them is red."""
    p = story_world(tmp_path)
    result = review(p, [finding("code:a", "high")])
    result["status"] = status
    if status == "blocked":
        result["blocked"] = {"kind": "other", "reason": "the brief is absent",
                             "question": "where is the brief"}
    code, err, _r = hook(p.root, result, "vsdd-factory:adversary")
    assert code == 0, err
    assert "findings_unanchored" not in err
    assert stored(p) is not None


def test_implement_step_not_asked(tmp_path):
    p = story_world(tmp_path)
    result = rule_projects.step_result(p)
    result["data"] = {"findings": [finding("code:a", "high")]}
    code, err, _r = hook(p.root, result, "vsdd-factory:implementer")
    assert code == 0, err
    assert stored(p, "implement") is not None


def test_no_findings_stored(tmp_path):
    p, first, second = play(tmp_path, [])
    assert second is None
    assert first[0] == 0


# --- ORCH-722 at the other frames: a real survey run each -------------------

def _frame_world(tmp_path, monkeypatch, workflow):
    from vsdd.state import gate_evidence

    root = spp.make(tmp_path)
    if workflow == "plan":
        spp.approve_spec(root)
    monkeypatch.setitem(
        gate_evidence._REGISTERED, "spec",
        lambda root, subject, run, wait=0, retry="": {
            "ok": True, "passed": True, "state": "ok", "error": ""})
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", workflow, "--json", key=key, tmp=tmp_path)
    assert code == 0, (out, err)
    return root, json.loads(out)["run_id"]


def _frame_result(root, run_id, workflow, method, findings):
    head = head_sha(root)
    return {
        "step": {"run": run_id, "name": "review-adversary-l1-p1",
                 "workflow": workflow, "subject": "", "method": method,
                 "loop": 1, "pass": 1, "attempt": 1},
        "status": "done", "summary": "", "head": head, "artifacts": [],
        "gates": [],
        "data": {"reviewed_sha": head, "findings": findings,
                 "claim_checks": [], "coverage": []},
    }


def _plan_finding(key, severity, **kw):
    f = finding(key, severity, scope="spec", owner="story-writer", **kw)
    f["location"] = {"path": ".factory/stories/E-4/S-4.01.md",
                     "line_start": 1, "line_end": 2}
    return f


def _spec_finding(key, severity, **kw):
    f = finding(key, severity, path=".factory/specs/product/prd.md",
                scope="spec", owner="product-owner", **kw)
    f["location"] = {"path": ".factory/specs/product/prd.md",
                     "line_start": 1, "line_end": 2}
    return f


def test_plan_review_asked(tmp_path, monkeypatch):
    root, run_id = _frame_world(tmp_path, monkeypatch, "plan")
    result = _frame_result(root, run_id, "plan", "review-stories",
                           [_plan_finding(
                               "traceability:.factory/stories/E-4/S-4.01.md"
                               ":depends_on", "high")])
    code1, err1, _r = hook(root, result, "vsdd-factory:adversary")
    assert code1 == 10, err1
    assert "findings_unanchored" in err1
    assert "depends_on" in err1
    code2, err2, _r = hook(root, result, "vsdd-factory:adversary")
    assert code2 == 0, err2


def test_spec_review_asked(tmp_path, monkeypatch):
    root, run_id = _frame_world(tmp_path, monkeypatch, "spec")
    result = _frame_result(root, run_id, "spec", "review-specs",
                           [_spec_finding("spec:rule-order", "high")])
    code1, err1, _r = hook(root, result, "vsdd-factory:adversary")
    assert code1 == 10, err1
    assert "finding spec:rule-order (high) " + ANCHORED_LINE in err1
    code2, err2, _r = hook(root, result, "vsdd-factory:adversary")
    assert code2 == 0, err2


def test_walled_finding_named_by_its_walled_key(tmp_path, monkeypatch):
    from vsdd.state.verdicts import walled_key

    root, run_id = _frame_world(tmp_path, monkeypatch, "spec")
    result = _frame_result(root, run_id, "spec", "review-scenarios",
                           [_spec_finding("scenario:hidden-one", "high")])
    code1, err1, _r = hook(root, result, "vsdd-factory:scenario-reviewer")
    assert code1 == 10, err1
    assert f"finding {walled_key('scenario:hidden-one')} (high) " + ANCHORED_LINE in err1
    assert "finding scenario:hidden-one" not in err1


def _store_pass(root, run_id, workflow, method, findings, coverage):
    from vsdd.state import steps as steps_store

    head = head_sha(root)
    steps_store.store_step(root, {
        "step": {"run": run_id, "name": "review-adversary-l1-p1",
                 "workflow": workflow, "subject": "", "method": method,
                 "loop": 1, "pass": 1, "attempt": 1},
        "status": "done", "summary": "", "head": head, "artifacts": [],
        "gates": [],
        "data": {"reviewed_sha": head, "findings": findings,
                 "claim_checks": [], "coverage": coverage}},
        "vsdd-factory:adversary", head)


def test_leg_shape_through_real_plan(tmp_path, monkeypatch):
    """README-48: the leg's two high findings, no anchor: the first return
    is refused and names both keys; a second return that anchors one reads
    that one blocking and the other advisory."""
    from vsdd.gates import gate_plan

    root, run_id = _frame_world(tmp_path, monkeypatch, "plan")
    # The findings' paths ground against the project root in the plan frame:
    # the cited story files stand, so a return is stored with no grounding mark.
    for path in (".factory/stories/E-4/S-4.01.md",
                 ".factory/stories/E-2/S-2.01.md"):
        file = root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("pub fn one() {}\nsecond\n", encoding="utf-8")
    spp.step_record(root, run_id, "schedule", workflow="plan", subject="")
    # The plan's loop-1 items exist to be accounted; the hook path stores the
    # review's own coverage list, so the reader's items read is what counts.
    gate_plan.items(root, "plan", "")
    keys = ("traceability:.factory/stories/E-4/S-4.01.md:depends_on",
            "traceability:.factory/stories/E-2/S-2.01.md:wave-order-stats-module")
    findings = [_plan_finding(keys[0], "high"), _plan_finding(keys[1], "high")]
    result = _frame_result(root, run_id, "plan", "review-stories", findings)
    code1, err1, _r = hook(root, result, "vsdd-factory:adversary")
    assert code1 == 10, err1
    assert "findings_unanchored" in err1
    assert "depends_on" in err1 and "wave-order-stats-module" in err1
    second_findings = [_plan_finding(keys[0], "high", repro="S-4.01 depends_on [S-0.02]"),
                       _plan_finding(keys[1], "high")]
    result2 = _frame_result(root, run_id, "plan", "review-stories",
                            second_findings)
    code2, err2, _r = hook(root, result2, "vsdd-factory:adversary")
    assert code2 == 0, err2
    # The verdict reads the run the cycle's closure names, as the close does.
    key = spp.caller_key(root)
    spp.vsdd(root, "checkpoint", "plan", "--run", run_id, "--json", key=key,
             tmp=tmp_path)
    v = verdict_of(root, "", workflow="plan", waivers_from="plan")
    from vsdd.state.steps import step_read
    from vsdd.state.verdicts import rebuilt

    rb = rebuilt(root, "", workflow="plan")
    rec = step_read(root, run_id, "plan//review-adversary-l1-p1.1")
    assert keys[0] in [f["key"] for f in v["blocking"]], (
        json.dumps(v, default=str)[:1500],
        json.dumps(rb.get("skipped"), default=str)[:1500],
        json.dumps(rb.get("problems"), default=str)[:1500],
        json.dumps((rec or {}).get("data", {}).get("findings"), default=str)[:1500])
    assert keys[1] in [f["key"] for f in v["advisory"]]


# --- the tie with the convergence rule --------------------------------------


def test_reader_ties_with_convergence_judge(tmp_path):
    """The reader names a finding exactly where the convergence rule reads
    that finding advisory for a reach its scope is in, and reads the same
    finding with `spec_ref` set as blocking."""
    from vsdd.rules.step_results import _unanchored
    from vsdd.state import convergence

    def assembled(f):
        step = {"workflow": "story", "method": "review-story-diff"}
        result = {"status": "done", "data": {"findings": [f]}}
        return step, result

    def named(f, agent="vsdd-factory:adversary"):
        step, result = assembled(f)
        return [key for key, _sev in _unanchored(step, result, agent)]

    table = []
    for severity in ("critical", "high", "medium", "low"):
        for category in ("code", "holdout"):
            for label, kw in (("neither", {}),
                              ("spec_ref", {"spec_ref": "BC-1.01.001"}),
                              ("repro", {"repro": "run the test"}),
                              ("blank spec_ref", {"spec_ref": "   "}),
                              ("repro 0", {"repro": 0}),
                              ("repro list", {"repro": []})):
                f = finding("code:a", severity, category=category, **kw)
                if category == "holdout":
                    f = dict(f, location={"path": ""})
                table.append(f)
    for f in table:
        j = convergence.judge([f], "story", [])
        flagged = "code:a" in named(f)
        blocked = "code:a" in [x["key"] for x in j["blocking"]]
        hard = f["severity"] in convergence.HARD
        plain = f["category"] != "holdout"
        anchored = bool(f.get("spec_ref") or f.get("repro"))
        if hard and plain:
            # the reader speaks exactly where the anchor flips the verdict
            assert flagged == (not anchored), (f, flagged, anchored)
            if not anchored:
                assert "code:a" in [x["key"] for x in j["advisory"]]
                assert not blocked
            j2 = convergence.judge([{**f, "spec_ref": "BC-1.01.001"}], "story", [])
            assert "code:a" in [x["key"] for x in j2["blocking"]]
        else:
            assert not flagged, f  # holdout, or a severity below the reader's


def test_truthiness_matches_the_judges_test(tmp_path):
    """A `spec_ref` of blanks is an anchor by the convergence rule's own bool
    test, so the hook does not ask for it; a `repro` of 0 or an empty list is
    no anchor (the reader tie below holds it, the schema being the store's)."""
    home = tmp_path / "truthy"
    home.mkdir()
    p, first, second = play(home, [finding("code:a", "high", spec_ref="   ")])
    assert second is None
    code1, err1, _kept1, _marks1 = first
    assert code1 == 0, err1
    assert "findings_unanchored" not in err1
    v = verdict_of(p)
    assert "code:a" in [f["key"] for f in v["blocking"]]


# --- ORCH-725: the mismatch sentence names both ids where a record stands ---


def _gate_result(p, sha):
    result = rule_projects.step_result(p)
    result["gates"] = [{"ok": True, "gate": "green", "subject": p.story,
                        "sha": sha, "passed": True,
                        "evidence": ".factory/local/evidence/x.json",
                        "failures": []}]
    return result


def test_mismatch_names_both_ids(tmp_path):
    p = story_world(tmp_path)
    rule_projects.green(p)
    whole = head_sha(p.worktree)
    mangled = whole[:16] + whole[24:]
    result = _gate_result(p, mangled)
    code, err, _r = hook(p.root, result, "vsdd-factory:implementer")
    assert code == 10, err
    assert "gate_result_mismatch" in err
    assert whole in err  # the stored record's id, whole
    assert mangled in err  # the returned id, whole
    assert f"({len(mangled)} characters: {mangled}" in err
    assert RETURNED_SHAPE in err
    assert NEW_MISMATCH in err
    assert "Return the gate's output unchanged." in err
    assert stored(p, "implement") is None


def test_mismatch_other_commit_keeps_old_sentence(tmp_path):
    p = story_world(tmp_path)
    rule_projects.green(p)
    result = _gate_result(p, "a" * 40)
    code, err, _r = hook(p.root, result, "vsdd-factory:implementer")
    assert code == 10, err
    assert OLD_MISMATCH in err
    assert "the gate result green/aaaaaaaaaaaa" in err
    assert NEW_MISMATCH not in err


def test_mismatch_no_record_keeps_old_sentence(tmp_path):
    p = story_world(tmp_path)
    whole = head_sha(p.worktree)
    result = _gate_result(p, whole)
    code, err, _r = hook(p.root, result, "vsdd-factory:implementer")
    assert code == 10, err
    assert OLD_MISMATCH in err
    assert f"the gate result green/{whole[:12]}" in err
    assert NEW_MISMATCH not in err


def test_mismatch_record_not_passed_keeps_old_sentence(tmp_path):
    """Ruling (c3): a record that did not pass keeps today's sentence — the
    both-ids shape is only for a record whose commit differs. An entry with
    the stored record's own sha and `passed: true` against a `passed: false`
    record is refused by the old words alone."""
    p = story_world(tmp_path)
    rule_projects.evidence(p, "green", False)
    whole = head_sha(p.worktree)
    result = _gate_result(p, whole)
    code, err, _r = hook(p.root, result, "vsdd-factory:implementer")
    assert code == 10, err
    assert OLD_MISMATCH in err
    assert f"the gate result green/{whole[:12]}" in err
    assert NEW_MISMATCH not in err
    assert "characters: " not in err  # not the both-ids shape
    assert stored(p, "implement") is None


def test_mismatch_matching_stored(tmp_path):
    p = story_world(tmp_path)
    rule_projects.green(p)
    result = _gate_result(p, head_sha(p.worktree))
    code, err, _r = hook(p.root, result, "vsdd-factory:implementer")
    assert code == 0, err
    assert stored(p, "implement") is not None
